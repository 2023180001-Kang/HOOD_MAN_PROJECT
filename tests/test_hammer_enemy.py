import unittest
from unittest.mock import Mock, patch

import pico2d

import config
from hammer_enemy import DASH_DISTANCE, DASH_DURATION, HammerEnemy
from player import Player
from tests.helpers import ManualSpawnWorld, advance
from tests.test_main_menu import process_menu_events
from tests.test_menu_return import key_event, scene
from training_room import HAMMER_OPPONENT


class HammerEnemyTests(unittest.TestCase):
    def test_h_then_number_spawns_that_many_hammers_on_every_map(self):
        game = scene()
        for index in range(len(game.world.stages)):
            with self.subTest(index=index):
                game.world.select_stage(index)
                before = len(game.world.enemies)
                number = pico2d.SDLK_KP_3 if index % 2 else pico2d.SDLK_3
                for key in (pico2d.SDLK_h, number):
                    process_menu_events(game, key_event(key), key_event(key, repeat=True),
                                        key_event(key, down=False), menu_screen=False)
                    game.update(config.FIXED_DT)
                spawned = game.world.enemies[before:]
                self.assertEqual(len(spawned), 3)
                self.assertTrue(all(isinstance(e, HammerEnemy) and e.hp == e.max_hp == 300
                                    for e in spawned))

    def test_swing_hits_once_for_fifty_on_row_four(self):
        player = Player()
        hammer = HammerEnemy(player.x - 80, ground_y=player.ground_y)
        hammer.start_attack()
        self.assertEqual((hammer.sprite_image, hammer.animation.row), (config.HAMMER_ENEMY_IMAGE, 4))
        hp = player.hp
        hammer.animation.elapsed = 4 / hammer.attack_fps
        self.assertTrue(hammer.try_hit(player))
        self.assertFalse(hammer.try_hit(player))
        self.assertEqual(player.hp, hp - 50)

    def test_dash_locks_its_lane_for_one_and_a_half_seconds_then_hits_once(self):
        for facing in (-1, 1):
            with self.subTest(facing=facing):
                world = ManualSpawnWorld()
                player = world.player
                player.x = 1200
                start = player.x - facing * 260
                hammer = HammerEnemy(start, ground_y=player.ground_y)
                world.enemies = [hammer]
                world.update(config.FIXED_DT)
                self.assertEqual((hammer.state, hammer.animation.row), ("DASH_READY", 6))
                self.assertEqual((hammer.dash_lane.left, hammer.dash_lane.right),
                                 tuple(sorted((start, start + facing * DASH_DISTANCE))))
                hp = player.hp
                advance(world, 0.75, fps=120)
                self.assertAlmostEqual(hammer.dash_charge, 0.5)
                advance(world, 0.75 - config.FIXED_DT, fps=120)
                self.assertEqual((hammer.state, hammer.x, player.hp), ("DASH_READY", start, hp))
                world.update(config.FIXED_DT)
                self.assertEqual((hammer.state, hammer.animation.row, hammer.x), ("DASH", 5, start))
                advance(world, DASH_DURATION, fps=120)
                self.assertAlmostEqual(hammer.x, start + facing * DASH_DISTANCE)
                self.assertEqual((player.hp, hammer.dash_charge), (hp - 60, 0))

    def test_stepping_out_of_the_warning_evades_a_wall_clipped_dash(self):
        world = ManualSpawnWorld()
        player = world.player
        player.x, player.ground_y = 2400, 100
        hammer = HammerEnemy(2230, ground_y=100)
        world.enemies = [hammer]
        world.update(config.FIXED_DT)
        lane = hammer.dash_lane
        right_limit = world.stage.walkable.x_limits(100, hammer.boundary_padding)[1]
        self.assertEqual(lane.right, right_limit)
        player.ground_y = lane.top + 1
        advance(world, 1.5 + DASH_DURATION, fps=120)
        self.assertAlmostEqual(hammer.x, right_limit)
        self.assertEqual(player.hp, player.max_hp)

    def test_hitting_a_charging_hammer_cancels_the_dash(self):
        world = ManualSpawnWorld()
        player = world.player
        hammer = HammerEnemy(player.x + 240, ground_y=player.ground_y)
        world.enemies = [hammer]
        world.update(config.FIXED_DT)
        self.assertEqual(hammer.state, "DASH_READY")
        hammer.take_damage(10)
        self.assertEqual((hammer.state, hammer.animation.row, hammer.dash_charge), ("HIT", 6, 0))
        advance(world, 1.5)
        self.assertNotIn(hammer.state, ("DASH_READY", "DASH"))
        self.assertEqual(player.hp, player.max_hp)

    def test_training_h_and_number_summon_a_batch_with_native_attacks_and_editable_damage(self):
        game = scene()
        world = game.world
        world.training = True
        world.reset()
        for key in (pico2d.SDLK_h, pico2d.SDLK_KP_9):
            process_menu_events(game, key_event(key), key_event(key, down=False), menu_screen=False)
        game.update(config.FIXED_DT)
        self.assertEqual(world.stage.selected_opponent, HAMMER_OPPONENT)
        self.assertEqual(len({e.x for e in world.enemies}), 9)
        self.assertTrue(all(isinstance(e, HammerEnemy) and e.hp == 300 for e in world.enemies))
        world.controls.press("training_target")
        game.update(config.FIXED_DT)
        target, = world.enemies
        self.assertEqual((target.state, target.attack_choices["dash"]), ("DASH_READY", "대시"))
        target.edit_attack("next")
        target.edit_attack(1)
        hp = world.player.hp
        advance(world, 1.5 + DASH_DURATION, fps=120)
        self.assertEqual(world.player.hp, hp - 61)
        advance(world, 2.0)
        self.assertEqual(world.player.last_hit_damage, 50)

    def test_dash_gauge_sits_below_hp_and_tracks_the_windup_in_both_modes(self):
        game = scene()
        for training in (False, True):
            with self.subTest(training=training):
                world = game.world
                world.training = training
                world.reset()
                hammer = HammerEnemy(world.player.x + 220, ground_y=world.player.ground_y)
                world.enemies = [hammer]
                world.update(config.FIXED_DT)
                advance(world, 0.75, fps=120)
                hammer.hp = 75
                tile = {"clip": (0, 0, 120, 160)}
                assets = Mock(frames={hammer.image_name: [[tile] * 8 for _ in range(7)]},
                              damage_font=None)
                with patch("pico2d.draw_rectangle") as draw:
                    game.ui.draw_enemy_health(assets, world, camera_x=120, camera_y=15)
                charge, hp = [item.args for item in draw.call_args_list
                              if item.args[4:] in ((48, 151, 255), (215, 38, 45))]
                self.assertEqual(hp[0], charge[0])
                self.assertGreater(hp[1], charge[3])
                self.assertAlmostEqual(charge[2] - charge[0] + 1, config.ENEMY_HP_BAR_WIDTH / 2)
                self.assertEqual(hp[2] - hp[0] + 1, config.ENEMY_HP_BAR_WIDTH / 4)
