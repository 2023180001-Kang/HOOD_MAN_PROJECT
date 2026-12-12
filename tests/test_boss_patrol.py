from random import Random
import unittest

import config
from drop_items import DropItem
from final_boss import FinalBoss
from projectiles import EnemyKnifeProjectile, RifleBullet
from tests.helpers import advance, tap
from world import World


def demo_boss_room():
    world = World(rng=Random(27))
    world.demo = True
    world.reset(stage_index=config.DEMO_STAGE_IMAGES.index(config.BOSS_STAGE_IMAGES[0]))
    return world


def disarmed_guards(*positions):
    world = demo_boss_room()
    world.player.invincible = True
    world.enemies[:] = world.enemies[:len(positions)]
    world.stage.drop_items.clear()
    for guard, x in zip(world.enemies, positions):
        guard.stop()
        guard.has_knife = False
        guard.x, guard.ground_y = x, world.player.ground_y
    return world


class BossPatrolTests(unittest.TestCase):
    def test_first_entry_from_previous_map_places_three_scouts_facing_the_entrance(self):
        world = World()
        world.demo = True
        world.reset(stage_index=len(config.DEMO_STAGE_IMAGES) - 2)
        advance(world, 1)
        for enemy in world.enemies:
            enemy.take_damage(enemy.hp)
        world.step(config.FIXED_DT)
        world.player.x = config.WORLD_WIDTH - config.STAGE_EXIT_MARGIN
        world.controls.press("right")
        self.assertTrue(world.try_stage_transition())
        world.controls.release("right")
        world.update(config.DEMO_STAGE_LOADING_DURATION)

        player = world.player
        self.assertEqual(player.x, config.STAGE_ENTRY_MARGIN)
        self.assertEqual(world.stage.defeats_required, 6)
        self.assertEqual(len(world.enemies), 3)
        self.assertEqual(len({g.ground_y for g in world.enemies}), 3)
        for scout in world.enemies:
            self.assertIsInstance(scout, FinalBoss)
            self.assertTrue(player.x + config.ENEMY_ATTACK_REACH < scout.x < config.SCREEN_WIDTH)
            self.assertEqual(scout.facing, -1)
            self.assertEqual(scout.state, "AIM")
            self.assertEqual(scout.aim_line[2:], (player.x, player.ground_y + scout.shot_origin[2]))

    def test_one_shot_each_then_melee_reinforcements_one_second_after_firing(self):
        world = demo_boss_room()
        shots = []
        world.on_projectile_fired = shots.append
        scouts = world.enemies.copy()
        advance(world, 1 - config.FIXED_DT, fps=120)
        self.assertFalse(shots)
        world.step(config.FIXED_DT)
        self.assertCountEqual([shot.shooter for shot in shots if isinstance(shot, RifleBullet)], scouts)
        self.assertTrue(all(g.state == "RIFLE_RECOIL" for g in scouts))
        hp = world.player.hp
        advance(world, 1 - config.FIXED_DT, fps=120)
        self.assertEqual(world.enemies, scouts)
        self.assertLess(world.player.hp, hp)
        world.step(config.FIXED_DT)
        reinforcements = world.enemies[3:]
        self.assertEqual(len(reinforcements), 3)
        self.assertTrue(all(g.encounter_member and g.uses_melee_slots for g in world.enemies))
        self.assertEqual(len({g.previous_ground_y for g in reinforcements}), 3)
        for guard in reinforcements:
            # The first pursuit step runs in the same tick as deployment.
            self.assertEqual(guard.previous_x, world.stage.width - guard.boundary_padding)
            self.assertGreater(guard.x, world.camera.x + config.SCREEN_WIDTH)
            self.assertLess(guard.x, guard.previous_x)
        positions = [g.x for g in reinforcements]
        world.player.invincible = True
        advance(world, 0.25)
        for guard, start in zip(reinforcements, positions):
            self.assertTrue(world.player.x < guard.x < start)
        melee_attackers = set()
        for _ in range(7 * 60):
            world.update(1 / 60)
            melee_attackers.update(g for g in reinforcements if g.state == "ATTACK" and g.attack_kind != "throw")
        self.assertEqual(sum(isinstance(shot, RifleBullet) for shot in shots), 3)
        self.assertEqual(melee_attackers, set(reinforcements))

    def test_reinforcements_turn_toward_the_players_new_position(self):
        world = demo_boss_room()
        world.player.invincible = True
        advance(world, 4)
        guards = world.enemies[3:]
        self.assertEqual(len(guards), 3)
        self.assertTrue(all(g.vx < 0 for g in guards))
        world.player.x = world.stage.width - config.STAGE_ENTRY_MARGIN
        world.step(config.FIXED_DT)
        for guard in guards:
            self.assertEqual(guard.facing, 1)
            self.assertTrue(guard.previous_x < guard.x < world.player.x)

    def test_moving_out_of_aim_and_interrupting_a_scout(self):
        world = demo_boss_room()
        shots = []
        world.on_projectile_fired = shots.append
        world.enemies[0].take_damage(1)
        world.player.ground_y = world.stage.walkable.bounds[3]
        hp = world.player.hp
        advance(world, 1.8)
        self.assertCountEqual([shot.shooter for shot in shots], world.enemies[1:])
        self.assertEqual(world.player.hp, hp)
        advance(world, 0.2)
        self.assertEqual(len(world.enemies), 6)

    def test_eliminating_all_scouts_before_the_volley_still_brings_reinforcements(self):
        world = demo_boss_room()
        for scout in world.enemies:
            scout.take_damage(scout.hp)
        tap(world.controls, "spawn_1")
        world.step(config.FIXED_DT)
        manual = world.enemies[-1]
        self.assertEqual(manual.spawn_source, ("edge", -1))
        self.assertEqual(world.stage.defeats_required, 7)
        manual.take_damage(manual.hp)
        advance(world, 1 - 2 * config.FIXED_DT, fps=120)
        self.assertTrue(world.stage.forward_exit_locked)
        self.assertEqual(world.spawner.spawned_count, 4)
        world.step(config.FIXED_DT)
        self.assertEqual(world.spawner.spawned_count, 7)
        tap(world.controls, "spawn_1")
        world.step(config.FIXED_DT)
        self.assertEqual(world.enemies[-1].spawn_source, ("edge", 1))
        for guard in world.enemies[-4:]:
            guard.take_damage(guard.hp)
        world.step(config.FIXED_DT)
        self.assertFalse(world.stage.forward_exit_locked)
        self.assertTrue(world.mission_complete)

    def test_revisit_resumes_pending_wave_and_retry_starts_a_new_volley(self):
        world = demo_boss_room()
        world.player.invincible = True
        scouts = world.enemies.copy()
        index = world.stage_index
        advance(world, 1.5)
        world.select_stage(index - 1)
        advance(world, 0.75)
        world.select_stage(index)
        advance(world, 0.5 - config.FIXED_DT, fps=120)
        self.assertEqual(world.enemies, scouts)
        world.step(config.FIXED_DT)
        guards = world.enemies.copy()
        self.assertEqual(len(guards), 6)
        world.select_stage(index - 1)
        world.select_stage(index)
        advance(world, 2)
        self.assertEqual(world.enemies, guards)
        world.retry_current_map()
        self.assertEqual(world.player.x, config.STAGE_ENTRY_MARGIN)
        self.assertTrue(set(guards).isdisjoint(world.enemies))
        self.assertEqual([g.state for g in world.enemies], ["AIM"] * 3)

    def test_scout_throws_down_the_open_lane_after_the_volley(self):
        world = demo_boss_room()
        shots = []
        world.on_projectile_fired = shots.append
        advance(world, 2)
        scout, = (guard for guard in world.enemies if guard.preparing_knife_throw)
        self.assertIn(scout, world.enemies[:3])
        self.assertTrue(list(scout.throw_warning_points(world.stage.width)))
        advance(world, 0.5)
        knife, = (shot for shot in shots if isinstance(shot, EnemyKnifeProjectile))
        self.assertIs(knife.shooter, scout)
        self.assertFalse(scout.has_knife)
        self.assertLess(knife.x, scout.x)
        self.assertGreater(knife.x, world.player.x)

    def test_both_groups_throw_keep_fighting_unarmed_then_retrieve_and_throw_again(self):
        world = demo_boss_room()
        world.player.invincible = True
        shots = []
        world.on_projectile_fired = shots.append
        # Allow the rear group to cross the entire room and finish its first combo.
        advance(world, 14)
        self.assertCountEqual([s.shooter for s in shots if isinstance(s, EnemyKnifeProjectile)], world.enemies)
        self.assertEqual(sum(item.kind == "combat_knife" for item in world.stage.drop_items), 6)
        unarmed = set()
        for _ in range(120):
            world.update(1 / 60)
            for guard in world.enemies:
                self.assertFalse(guard.has_knife)
                if guard.state == "ATTACK":
                    self.assertIn(guard.attack_kind, ("punch", "kick", "slam"))
                    unarmed.add(guard)
        self.assertEqual(unarmed, set(world.enemies))
        world.player.x = 900
        advance(world, 2)
        self.assertTrue(all(guard.has_knife for guard in world.enemies))
        self.assertFalse(any(item.kind == "combat_knife" for item in world.stage.drop_items))
        shots.clear()
        advance(world, 7)
        self.assertCountEqual([s.shooter for s in shots if isinstance(s, EnemyKnifeProjectile)], world.enemies)

    def test_recovery_stops_when_player_becomes_closer_and_resumes_when_player_leaves(self):
        world = disarmed_guards(600)
        guard, = world.enemies
        knife = DropItem("combat_knife", 760, guard.ground_y)
        world.stage.drop_items.append(knife)
        world.player.x = 400
        world.step(config.FIXED_DT)
        self.assertGreater(guard.vx, 0)
        self.assertIsNotNone(guard.navigation_target)
        world.player.x = guard.x - 145
        world.step(config.FIXED_DT)
        self.assertIsNone(guard.navigation_target)
        self.assertLess(guard.vx, 0)
        world.player.x = 400
        advance(world, 0.4)
        self.assertTrue(guard.has_knife)
        self.assertNotIn(knife, world.stage.drop_items)

    def test_equal_or_greater_floor_distance_keeps_the_player_as_target(self):
        for dx, dy in ((300, 0), (301, 0), (295, 60)):
            with self.subTest(dx=dx, dy=dy):
                world = disarmed_guards(600)
                world.player.x = 300
                guard, = world.enemies
                world.stage.drop_items.extend((
                    DropItem("combat_knife", guard.x + dx, guard.ground_y + dy),
                    DropItem("combat_knife", guard.x, guard.ground_y, jump_height=50),
                    DropItem("combat_knife", guard.x, guard.ground_y, floor=1),
                    DropItem("sword", guard.x, guard.ground_y),
                ))
                world.step(config.FIXED_DT)
                self.assertIsNone(guard.navigation_target)
                self.assertFalse(guard.has_knife)
                self.assertLess(guard.vx, 0)

    def test_nearest_guard_claims_a_shared_knife_only_once(self):
        world = disarmed_guards(600, 740)
        first, closer = world.enemies
        world.stage.drop_items.append(DropItem("combat_knife", 750, closer.ground_y))
        world.step(config.FIXED_DT)
        self.assertTrue(closer.has_knife)
        self.assertFalse(first.has_knife)
        self.assertIsNone(first.navigation_target)
        self.assertFalse(world.stage.drop_items)

    def test_campaign_boss_room_keeps_delayed_wave_and_rifle_burst(self):
        world = World()
        world.select_stage(config.STAGE_IMAGES.index(config.BOSS_STAGE_IMAGES[0]))
        self.assertEqual(world.enemies, [])
        advance(world, config.STAGE_ENCOUNTER_DELAY)
        self.assertEqual([type(e) for e in world.enemies], [FinalBoss] * 4)
        boss = world.enemies[0]
        world.player.invincible = True
        boss.x, boss.ground_y = world.player.x + 350, world.player.ground_y
        advance(world, 1.5)
        self.assertLess(boss.ammo, config.FIREARM_MAGAZINE_SIZES["boss_rifle"] - 1)
