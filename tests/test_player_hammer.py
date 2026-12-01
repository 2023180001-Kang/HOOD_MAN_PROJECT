import unittest
from unittest.mock import Mock, patch

import config
from assets import Assets
from hammer_dash import DASH_CHARGE_TIME, DASH_DISTANCE, DASH_DURATION
from tests.helpers import advance, tap
from tests.test_weapon_combat import double_jump, equipped_world, target
from ui import UI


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

    def test_dash_waits_for_fresh_s_then_sweeps_the_marked_lane_in_both_directions(self):
        for side in (-1, 1):
            with self.subTest(side=side):
                world = equipped_world("hammer")
                player = world.player
                player.facing = side
                start = player.x
                world.controls.press("combat_s")
                advance(world, DASH_CHARGE_TIME / 2)
                self.assertAlmostEqual(player.hammer_charge, DASH_CHARGE_TIME / 2 + config.FIXED_DT)
                self.assertIsNone(player.hammer_dash_range)
                advance(world, DASH_CHARGE_TIME / 2)
                self.assertEqual((player.x, player.state), (start, "IDLE"))
                lane = player.hammer_dash_range
                self.assertEqual((lane.left, lane.right), tuple(sorted((start, start + side * DASH_DISTANCE))))
                victims = [target(world, side=side) for _ in range(2)]
                victims[1].x = start + side * 330
                outside = target(world, side=side)
                outside.ground_y += config.ATTACK_DEPTH_TOLERANCE + 1
                world.controls.press("left" if side == 1 else "right")
                tap(world.controls, "combat_s")
                world.step(config.FIXED_DT)
                self.assertEqual((player.sprite_row, player.facing, player.hammer_dash_range), (6, side, lane))
                self.assertEqual(player.hammer_charge, 0)
                advance(world, DASH_DURATION - config.FIXED_DT, fps=120)
                self.assertAlmostEqual(player.x, start + side * DASH_DISTANCE)
                self.assertEqual([enemy.max_hp - enemy.hp for enemy in victims], [90, 90])
                self.assertEqual(outside.hp, outside.max_hp)
                advance(world, 1)
                self.assertIsNone(player.hammer_dash_range)
                self.assertAlmostEqual(player.hammer_charge, 1 - config.FIXED_DT)

    def test_dash_at_wall_uses_clipped_range_and_g_clears_charge_and_movement(self):
        world = equipped_world("hammer")
        player = world.player
        advance(world, DASH_CHARGE_TIME)
        right = player.walkable.x_limits(player.ground_y, player.boundary_padding)[1]
        player.x = right - 100
        self.assertEqual(player.hammer_dash_range.right, right)
        tap(world.controls, "combat_s")
        world.step(config.FIXED_DT)
        stopped = player.x
        tap(world.controls, "weapon_interact")
        advance(world, 1)
        self.assertEqual((player.weapon, player.x, player.hammer_charge), (None, stopped, 0))
        self.assertIsNone(player.hammer_dash_range)

    def test_blue_charge_tracks_the_sprite_and_red_range_tracks_the_camera(self):
        world = equipped_world("hammer")
        player = world.player
        ui = UI()
        tile = {"clip": (0, 0, 140, 180)}
        assets = Mock(frames={config.PLAYER_HAMMER_IMAGE: [[tile] * 8 for _ in range(8)]}, damage_font=None)
        advance(world, DASH_CHARGE_TIME / 2 - config.FIXED_DT, fps=120)
        with patch("pico2d.draw_rectangle") as draw:
            ui.draw_hammer_charge(assets, player, 110, 20)
        left, bottom, right, _, *color = draw.call_args.args
        self.assertEqual(color, [48, 151, 255])
        self.assertEqual(left, player.x - 110 - config.ENEMY_HP_BAR_WIDTH / 2)
        self.assertEqual(bottom, player.y - 20 + 180 * config.SPRITE_SCALE + config.ENEMY_HP_BAR_GAP)
        self.assertAlmostEqual(right - left + 1, config.ENEMY_HP_BAR_WIDTH / 2)
        advance(world, DASH_CHARGE_TIME / 2)
        lane = player.hammer_dash_range
        with patch("assets.draw_translucent_rectangle") as fill, patch("pico2d.draw_rectangle") as outline:
            Assets.draw_player_dash_range(lane, 110, 20)
        coords = (lane.left - 110, lane.bottom - 20, lane.right - 110, lane.top - 20)
        fill.assert_called_once_with(*coords, (230, 34, 42, 78))
        outline.assert_called_once_with(*coords, 244, 57, 62)
