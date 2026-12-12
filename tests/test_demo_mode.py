import unittest

import config
from axe_enemy import AxeEnemy
from combat import STRONG_MOVES
from enemy import Enemy
from final_boss import FinalBoss
from giant_enemy import GiantEnemy
from hammer_enemy import HammerEnemy
from researcher import Researcher
from sniper import Sniper
from stage import Stage
from sword_enemy import SwordEnemy
from tests.helpers import advance, tap
from world import World


class DemoModeTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.world.cleared_stages.update((0, 1))
        self.world.demo = True
        self.world.reset()

    def test_numeric_summons_alternate_map_edges_across_batches_and_enemy_types(self):
        world = self.world
        for index in range(len(world.stages)):
            with self.subTest(stage=index):
                world.select_stage(index)
                next_side = -1
                for count, prefix in ((1, None), (1, None), (9, None), (3, "hammer_spawn"), (4, None)):
                    before = len(world.enemies)
                    if prefix:
                        tap(world.controls, prefix)
                    tap(world.controls, f"spawn_{count}")
                    if prefix:
                        world.controls.release(prefix)
                    world.update(config.FIXED_DT)
                    spawned = world.enemies[before:]
                    self.assertEqual(len(spawned), count)
                    for enemy in spawned:
                        self.assertEqual(enemy.spawn_source, ("edge", next_side))
                        self.assertGreater((enemy.x - config.WORLD_WIDTH / 2) * next_side, 0)
                        next_side = -next_side

    def test_strong_attacks_can_repeat_without_waiting_for_a_cooldown(self):
        world = self.world
        world.player.invincible = True
        for key, move in STRONG_MOVES.items():
            with self.subTest(key=key):
                for _ in range(2):
                    tap(world.controls, key)
                    world.update(config.FIXED_DT)
                    self.assertIs(world.player.active_move, move)
                    if key == "combat_w":
                        advance(world, 0.5)
                        tap(world.controls, key)
                    advance(world, 1)
                    self.assertIsNone(world.player.active_move)
                    self.assertEqual(world.player.strong_cooldowns[move.key], 0)

    def test_defenses_last_until_released_or_toggled_and_can_restart_immediately(self):
        world = self.world
        world.player.invincible = True
        for weapon, state in (("sword", "SWORD_PARRY"), ("shield_item", "GUARD")):
            with self.subTest(weapon=weapon):
                world.player.equip_weapon(weapon)
                tap(world.controls, "combat_s")
                advance(world, 6)
                self.assertEqual(world.player.state, state)
                if weapon == "sword":
                    world.controls.release("combat_s")
                else:
                    tap(world.controls, "combat_s")
                world.update(config.FIXED_DT)
                self.assertEqual(world.player.state, "IDLE")
                tap(world.controls, "combat_s")
                world.update(config.FIXED_DT)
                self.assertEqual(world.player.state, state)

    def test_demo_route_spawns_three_per_edge_except_for_the_boss_room(self):
        world = self.world
        world.player.max_hp = 725
        world.player.invincible = True
        self.assertEqual(len(world.stages), 6)
        lineup = ((0, Enemy), (2, SwordEnemy), (4, AxeEnemy), (6, Researcher),
                  (8, HammerEnemy), (10, FinalBoss))
        for index, (source_index, enemy_type) in enumerate(lineup):
            with self.subTest(source_index=source_index):
                stage = world.stage
                native = Stage(source_index)
                self.assertEqual(stage.image_name, native.image_name)
                self.assertEqual(stage.walkable.bounds, native.walkable.bounds)
                self.assertEqual(stage.initial_drop_kinds, native.initial_drop_kinds)
                self.assertEqual(len(stage.drop_items), 15)
                self.assertTrue(all(item.kind in native.initial_drop_kinds for item in stage.drop_items))
                expected_x = stage.width / 2 if index == 0 else config.STAGE_ENTRY_MARGIN
                self.assertEqual(world.player.x, expected_x)
                if enemy_type is FinalBoss:
                    self.assertEqual([g.state for g in world.enemies], ["AIM"] * 3)
                    advance(world, 1)
                advance(world, 1 - config.FIXED_DT, fps=120)
                self.assertEqual(len(world.enemies), 3 if enemy_type is FinalBoss else 0)
                self.assertTrue(stage.forward_exit_locked)
                tap(world.controls, "stage_exits")
                world.step(config.FIXED_DT)
                self.assertEqual(stage.spawner.spawned_count, 6)
                if enemy_type is not FinalBoss:
                    self.assertEqual([enemy.spawn_source for enemy in world.enemies],
                                     [("edge", -1), ("edge", 1)] * 3)
                for enemy in world.enemies:
                    self.assertIsInstance(enemy, enemy_type)
                    self.assertTrue(enemy.encounter_member)
                    if enemy_type is not FinalBoss:
                        self.assertGreater((enemy.x - stage.width / 2) * enemy.spawn_source[1], 0)
                self.assertNotIn(1, stage.arrow_sides)

                tap(world.controls, "spawn_2")
                world.step(config.FIXED_DT)
                for enemy in world.enemies[:7]:
                    enemy.take_damage(enemy.hp)
                tap(world.controls, "spawn_1")
                world.step(config.FIXED_DT)
                self.assertEqual([type(enemy) for enemy in world.enemies[6:]], [enemy_type] * 3)
                world.enemies[-2].take_damage(world.enemies[-2].hp)
                world.step(config.FIXED_DT)
                self.assertNotIn(1, stage.arrow_sides)
                world.enemies[-1].take_damage(world.enemies[-1].hp)
                world.step(config.FIXED_DT)
                self.assertEqual(stage.defeated_count, 9)
                if index == 5:
                    self.assertIsNone(stage.destination(1))
                    break
                self.assertEqual(1 in stage.arrow_sides, stage.factory_gate is None)
                world.player.x = config.WORLD_WIDTH - config.STAGE_EXIT_MARGIN
                world.controls.press("right")
                # A fresh summon at the edge must be defeated before proceeding.
                tap(world.controls, "spawn_1")
                world.update(config.FIXED_DT)
                self.assertFalse(world.stage_loading)
                self.assertNotIn(1, stage.arrow_sides)
                world.player.hp = 73
                world.enemies[-1].take_damage(world.enemies[-1].hp)
                world.update(config.FIXED_DT)
                if stage.factory_gate is not None:
                    self.assertTrue(world.opening_factory_exit)
                    tap(world.controls, "stage_exits")
                    advance(world, config.FACTORY_GATE_DURATION + config.FIXED_DT, fps=120)
                    self.assertTrue(stage.factory_gate.finished)
                    self.assertEqual(stage.arrow_sides, (-1,))
                    self.assertFalse(world.stage_loading)
                    world.player.x, world.player.ground_y = stage.factory_doorway(world.player.x)
                world.update(config.FIXED_DT)
                world.controls.release("right")
                self.assertEqual(world.stage_loading_remaining, 0.5)
                self.assertFalse(world.entering_factory_gate)
                world.update(0.49)
                self.assertIs(world.stage, stage)
                self.assertEqual(world.player.hp, 73)
                world.update(0.01)
                self.assertEqual(world.stage_index, index + 1)
                self.assertEqual(world.player.hp, 725)
        self.assertEqual(world.cleared_stages, {0, 1})

    def test_early_manual_summons_and_m_do_not_replace_or_unlock_the_scheduled_encounter(self):
        world = self.world
        for index, native in ((1, SwordEnemy), (2, AxeEnemy)):
            with self.subTest(index=index):
                world.select_stage(index)
                tap(world.controls, "cycle_spawn_enemy")
                tap(world.controls, "spawn_1")
                world.step(config.FIXED_DT)
                manual, = world.enemies
                self.assertIs(type(manual), Enemy)
                manual.take_damage(manual.hp)
                advance(world, 1 - 2 * config.FIXED_DT, fps=120)
                self.assertTrue(world.stage.forward_exit_locked)
                self.assertFalse(world.opening_factory_exit)
                self.assertEqual(world.spawner.spawned_count, 1)
                world.step(config.FIXED_DT)
                self.assertEqual([type(e) for e in world.enemies[1:]], [native] * 6)
                self.assertEqual([e.spawn_source for e in world.enemies[1:]],
                                 [("edge", 1), ("edge", -1)] * 3)
                tap(world.controls, "spawn_1")
                world.step(config.FIXED_DT)
                self.assertIs(type(world.enemies[-1]), Enemy)
                self.assertEqual(world.enemies[-1].spawn_source, ("edge", 1))
                self.assertEqual(world.stage.defeats_required, 8)

    def test_factory_gate_relocks_and_allows_entry_as_soon_as_it_starts_to_open(self):
        world = self.world
        world.select_stage(2)
        stage = world.stage
        self.assertIsNotNone(stage.factory_gate)
        advance(world, 1)
        for enemy in world.enemies:
            enemy.take_damage(enemy.hp)
        world.update(config.FIXED_DT)
        advance(world, config.FACTORY_GATE_DURATION + config.FIXED_DT, fps=120)
        self.assertTrue(stage.factory_gate.finished)

        world.player.x, world.player.ground_y = stage.factory_doorway(world.player.x)
        tap(world.controls, "spawn_1")
        world.update(config.FIXED_DT)
        self.assertEqual(stage.factory_gate.state, "CLOSED")
        self.assertFalse(world.stage_loading)
        world.controls.press("up")
        world.enemies[-1].take_damage(world.enemies[-1].hp)
        world.update(config.FIXED_DT)
        self.assertTrue(world.opening_factory_exit)
        advance(world, 1 / config.FACTORY_GATE_FPS - config.FIXED_DT, fps=120)
        self.assertEqual(stage.factory_gate.frame, 0)
        self.assertFalse(world.stage_loading)
        advance(world, 3 * config.FIXED_DT, fps=120)
        self.assertEqual(stage.factory_gate.frame, 1)
        self.assertTrue(world.stage_loading)
        self.assertFalse(world.entering_factory_gate)
        world.player.hp = 64
        world.update(0.5)
        self.assertEqual(world.stage.image_name, config.FACTORY_INSIDE_IMAGES[0])
        self.assertEqual(world.player.hp, world.player.max_hp)

    def test_special_summons_and_m_override_the_demo_default_and_retry_restores_it(self):
        world = self.world
        for index, default in ((1, SwordEnemy), (4, HammerEnemy), (5, FinalBoss)):
            with self.subTest(index=index):
                world.select_stage(index)
                for key, kind in (("sword_spawn", SwordEnemy), ("sniper_spawn", Sniper),
                                  ("boss_spawn", FinalBoss), ("hammer_spawn", HammerEnemy),
                                  ("giant_spawn", GiantEnemy)):
                    before = len(world.enemies)
                    tap(world.controls, key)
                    tap(world.controls, "spawn_2")
                    world.controls.release(key)
                    world.update(config.FIXED_DT)
                    allowed = kind is not Sniper or world.sniper_stage
                    self.assertEqual([type(e) for e in world.enemies[before:]], [kind] * (2 if allowed else 0))
                tap(world.controls, "spawn_1")
                world.update(config.FIXED_DT)
                self.assertIs(type(world.enemies[-1]), default)
                tap(world.controls, "cycle_spawn_enemy")
                tap(world.controls, "spawn_1")
                world.update(config.FIXED_DT)
                self.assertIs(type(world.enemies[-1]), Enemy)
                world.retry_current_map()
                tap(world.controls, "spawn_1")
                world.update(config.FIXED_DT)
                self.assertIs(type(world.enemies[-1]), default)

    def test_retry_and_restart_schedule_fresh_groups_and_keep_campaign_progress(self):
        world = self.world
        world.select_stage(4)
        world.spawn_enemies(3)
        world.retry_current_map()
        self.assertTrue(world.player.unlimited_skills)
        self.assertEqual(world.stage.image_name, config.LAB_STAGE_IMAGES[0])
        self.assertEqual(world.player.x, config.STAGE_ENTRY_MARGIN)
        self.assertFalse(world.enemies or world.stage.arrow_sides)
        advance(world, 1)
        self.assertEqual([type(e) for e in world.enemies], [HammerEnemy] * 6)
        tap(world.controls, "restart")
        world.update(config.FIXED_DT)
        self.assertEqual(world.stage.image_name, config.STAGE_IMAGE)
        self.assertEqual(world.player.x, world.stage.width / 2)
        self.assertTrue(world.player.unlimited_skills)
        self.assertEqual(len(world.stages), 6)
        self.assertFalse(world.enemies or world.stage.arrow_sides)
        advance(world, 1)
        self.assertEqual([type(e) for e in world.enemies], [Enemy] * 6)
        self.assertEqual(world.cleared_stages, {0, 1})
