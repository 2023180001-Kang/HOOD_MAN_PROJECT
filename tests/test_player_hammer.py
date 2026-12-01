import unittest

import config
from tests.helpers import advance, tap
from tests.test_weapon_combat import double_jump, equipped_world, target


class PlayerHammerTests(unittest.TestCase):
    def test_swing_plays_row_five_and_deals_eighty_once(self):
        for side in (-1, 1):
            with self.subTest(side=side):
                world = equipped_world("hammer")
                player = world.player
                player.facing = side
                enemy = target(world, side=side)
                tap(world.controls, "combat_a")
                world.step(config.FIXED_DT)
                self.assertEqual((player.sprite_image, player.sprite_row), (config.PLAYER_HAMMER_IMAGE, 5))
                advance(world, 0.6)
                self.assertEqual((enemy.max_hp - enemy.hp, player.state), (80, "IDLE"))

    def test_second_d_releases_aim_and_hits_once_with_hammer_afterimages(self):
        world = equipped_world("hammer")
        player = world.player
        double_jump(world)
        advance(world, 0.23)
        enemy = target(world)
        enemy.x = player.x + 165
        world.controls.press("combat_d")
        advance(world, 0.2)
        self.assertEqual((player.weapon_leap_phase, world.time_scale), ("AIM", 0.2))
        self.assertIsNone(player.attack_box)
        self.assertFalse(world.afterimages)
        world.controls.release("combat_d")
        tap(world.controls, "combat_d")
        for _ in range(60):
            world.step(config.FIXED_DT)
            if enemy.hp < enemy.max_hp:
                break
        self.assertEqual((player.weapon_leap_phase, enemy.max_hp - enemy.hp), ("DIVE", 100))
        self.assertGreaterEqual(len(world.afterimages), 2)
        self.assertTrue(all(image.image_name == config.PLAYER_HAMMER_IMAGE and image.row == 5
                            for image in world.afterimages))
        advance(world, 0.7)
        self.assertEqual((player.state, world.time_scale, enemy.max_hp - enemy.hp), ("IDLE", 1, 100))
        self.assertFalse(world.afterimages)
