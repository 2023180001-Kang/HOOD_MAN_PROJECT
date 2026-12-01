import unittest

import config
from final_boss import FinalBoss
from tests.helpers import advance
from world import World


def demo_boss_room():
    world = World()
    world.demo = True
    world.reset()
    world.select_stage(config.DEMO_STAGE_IMAGES.index(config.BOSS_STAGE_IMAGES[0]))
    return world


class BossPatrolTests(unittest.TestCase):
    def test_demo_first_entry_revisit_and_retry(self):
        world = demo_boss_room()
        guards = world.enemies.copy()
        self.assertEqual(len(guards), 4)
        self.assertTrue(all(isinstance(g, FinalBoss) and g.patrol_role == "patrol" for g in guards))
        self.assertEqual(len({g.patrol_bounds for g in guards}), 4)
        index = world.stage_index
        world.select_stage(index - 1)
        advance(world, 0.25)
        world.select_stage(index)
        self.assertEqual(world.enemies, guards)
        world.retry_current_map()
        self.assertEqual(len(world.enemies), 4)
        self.assertTrue(set(guards).isdisjoint(world.enemies))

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

    def test_patrol_turns_at_both_limits_and_watches_the_player_inside_sight(self):
        world = demo_boss_room()
        guard = world.enemies[0]
        left, right = guard.patrol_bounds
        visited = []
        for _ in range(1200):
            world.step(config.FIXED_DT)
            visited.append(guard.x)
        self.assertEqual((min(visited), max(visited)), (left, right))
        world.player.x = guard.x + guard.sight_radius
        world.player.ground_y = guard.ground_y
        start = guard.x
        advance(world, 1.5)
        self.assertEqual((guard.x, guard.facing, guard.state), (start, 1, "IDLE"))
        self.assertFalse(world.projectiles)
        world.player.x = start + guard.sight_radius + 10
        world.step(config.FIXED_DT)
        self.assertEqual(guard.state, "WALK")
        self.assertNotEqual(guard.x, start)
