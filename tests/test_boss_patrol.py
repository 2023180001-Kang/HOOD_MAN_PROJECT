import unittest

import config
from final_boss import FinalBoss
from projectiles import RifleBullet
from tests.helpers import advance, tap
from world import World


def demo_boss_room():
    world = World()
    world.demo = True
    world.reset(stage_index=config.DEMO_STAGE_IMAGES.index(config.BOSS_STAGE_IMAGES[0]))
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
        positions = [g.x for g in reinforcements]
        world.player.invincible = True
        advance(world, 0.25)
        for guard, start in zip(reinforcements, positions):
            self.assertTrue(world.player.x < guard.x < start)
        melee_attackers = set()
        for _ in range(3 * 60):
            world.update(1 / 60)
            melee_attackers.update(g for g in reinforcements if g.state == "ATTACK" and g.attack_kind != "throw")
        self.assertEqual(sum(isinstance(shot, RifleBullet) for shot in shots), 3)
        self.assertEqual(melee_attackers, set(reinforcements))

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
        for guard in world.enemies[-3:]:
            guard.take_damage(guard.hp)
        world.step(config.FIXED_DT)
        self.assertFalse(world.stage.forward_exit_locked)
        tap(world.controls, "spawn_1")
        world.step(config.FIXED_DT)
        self.assertEqual(world.enemies[-1].spawn_source, ("edge", 1))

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
