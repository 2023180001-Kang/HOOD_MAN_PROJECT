import unittest
from unittest.mock import Mock, patch

import pico2d

import config
from assets import Assets
from combat import MOVES, STRONG_MOVES
from hammer_enemy import (
    DASH_CHARGE_TIME, DASH_DISTANCE, DASH_DURATION, DASH_HIT_DELAY, DASH_WARNING, HammerEnemy,
)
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

    def test_all_hammers_charge_from_their_own_spawn_and_repeat_without_a_melee_swing(self):
        world = ManualSpawnWorld()
        player = world.player
        player.x, player.invincible = 2400, True
        # Keep the group outside melee range throughout the longer first charge.
        world.enemies = [HammerEnemy(100 + 160 * i, ground_y=100, run_speed=config.ENEMY_SPEED)
                         for i in range(3)]
        first = list(world.enemies)
        self.assertTrue(all(e.dash_charge == 0 for e in first))
        advance(world, 1)
        later = HammerEnemy(200, ground_y=100, run_speed=config.ENEMY_SPEED)
        world.enemies.append(later)
        advance(world, 1)
        for enemy in first:
            self.assertAlmostEqual(enemy.dash_charge, 2 / DASH_CHARGE_TIME)
        self.assertAlmostEqual(later.dash_charge, 1 / DASH_CHARGE_TIME)
        advance(world, 3)
        self.assertAlmostEqual(first[0].dash_charge, 5 / 7)
        self.assertFalse(first[0].dash_warning_active)
        advance(world, DASH_CHARGE_TIME - 5 - config.FIXED_DT, fps=120)
        self.assertTrue(all(e.dash_warning_active and e.dash_charge < 1 for e in first))
        world.update(config.FIXED_DT)
        self.assertTrue(all(e.state == "DASH" and e.dash_charge == 1 for e in first))
        self.assertGreater(player.x - later.x, DASH_DISTANCE)
        self.assertTrue(later.dash_warning_active)
        advance(world, 1)
        self.assertEqual(later.state, "DASH")
        for enemy in first:
            self.assertAlmostEqual(enemy.dash_charge, (1 - DASH_DURATION) / DASH_CHARGE_TIME)
        advance(world, DASH_CHARGE_TIME + DASH_DURATION - 1)
        self.assertTrue(all(e.state == "DASH" for e in first))

    def test_each_hit_pauses_charge_until_the_delay_since_the_last_hit_expires(self):
        for training in (False, True):
            with self.subTest(training=training):
                player = Player()
                x = player.x + 50
                if training:
                    hammer = HAMMER_OPPONENT.training_type(HAMMER_OPPONENT, x, -1, player.ground_y)
                else:
                    hammer = HammerEnemy(x, ground_y=player.ground_y)
                hammer.charge_elapsed = 2.0
                for move in (MOVES["combat_a"], STRONG_MOVES["combat_q"]):
                    player.start_move(move, 1)
                    player.animation.elapsed = (move.active_frames[0] + 0.5) / move.fps
                    self.assertTrue(player.try_hit(hammer))
                    hammer.update(DASH_HIT_DELAY / 2, player)
                    self.assertAlmostEqual(hammer.charge_elapsed, 2.0)
                    self.assertFalse(player.try_hit(hammer))
                hammer.update(DASH_HIT_DELAY / 2 + config.FIXED_DT, player)
                self.assertAlmostEqual(hammer.charge_elapsed, 2.0 + config.FIXED_DT)

    def test_full_charge_dashes_even_at_melee_range_or_outside_the_damage_lane(self):
        for gap, depth, damage in ((80, 0, 60), (-800, 0, 0), (220, 60, 0)):
            with self.subTest(gap=gap, depth=depth):
                world = ManualSpawnWorld()
                player = world.player
                player.x, player.ground_y = 1200, 160
                hammer = HammerEnemy(player.x - gap, ground_y=player.ground_y - depth)
                world.enemies = [hammer]
                hammer.charge_elapsed = DASH_CHARGE_TIME - config.FIXED_DT
                world.update(config.FIXED_DT)
                self.assertEqual((hammer.state, hammer.facing), ("DASH", 1 if gap > 0 else -1))
                advance(world, DASH_DURATION, fps=120)
                self.assertEqual(player.hp, player.max_hp - damage)

    def test_swing_continues_across_warning_and_another_swing_can_start_before_full_charge(self):
        world = ManualSpawnWorld()
        player = world.player
        hammer = HammerEnemy(player.x - 88, ground_y=player.ground_y)
        world.enemies = [hammer]
        hammer.charge_elapsed = DASH_CHARGE_TIME - DASH_WARNING - config.FIXED_DT
        hammer.start_attack()
        hammer.animation.elapsed = hammer.attack_active_frames[0] / hammer.attack_fps - config.FIXED_DT / 2
        hammer.cooldown -= hammer.animation.elapsed
        hp = player.hp
        world.update(config.FIXED_DT)
        self.assertTrue(hammer.dash_warning_active)
        self.assertEqual((hammer.state, hammer.animation.row, player.hp), ("ATTACK", 4, hp - 50))
        advance(world, DASH_WARNING - 2 * config.FIXED_DT, fps=120)
        self.assertEqual(player.hp, hp - 100)
        self.assertEqual(hammer.state, "ATTACK")
        world.update(config.FIXED_DT)
        self.assertEqual(hammer.state, "ATTACK")
        world.update(config.FIXED_DT)
        self.assertEqual((hammer.state, hammer.dash_charge), ("DASH", 1))
        advance(world, DASH_DURATION, fps=120)
        self.assertEqual(player.hp, hp - 160)

    def test_dash_warns_while_chasing_then_locks_the_lane_and_hits_once(self):
        for facing in (-1, 1):
            with self.subTest(facing=facing):
                world = ManualSpawnWorld()
                player = world.player
                player.x = 1200
                start = player.x - facing * 700
                hammer = HammerEnemy(start, ground_y=player.ground_y)
                hammer.charge_elapsed = DASH_CHARGE_TIME - DASH_WARNING - config.FIXED_DT
                world.enemies = [hammer]
                world.update(config.FIXED_DT)
                self.assertTrue(hammer.dash_warning_active)
                self.assertIn(hammer.state, ("WALK", "RUN"))
                self.assertGreater((hammer.x - start) * facing, 0)
                hp = player.hp
                advance(world, 0.75, fps=120)
                self.assertAlmostEqual(hammer.dash_warning_progress, 0.5)
                self.assertAlmostEqual(hammer.dash_charge, (DASH_CHARGE_TIME - 0.75) / DASH_CHARGE_TIME)
                advance(world, 0.75 - config.FIXED_DT, fps=120)
                launch_x = hammer.x
                self.assertGreater((launch_x - start) * facing, 0)
                self.assertTrue(hammer.dash_warning_active)
                world.update(config.FIXED_DT)
                self.assertEqual((hammer.state, hammer.animation.row, hammer.x), ("DASH", 5, launch_x))
                advance(world, DASH_DURATION, fps=120)
                self.assertAlmostEqual(hammer.x, launch_x + facing * DASH_DISTANCE)
                self.assertEqual((player.hp, hammer.dash_charge), (hp - 60, 1))
                world.update(config.FIXED_DT)
                self.assertAlmostEqual(hammer.dash_charge, config.FIXED_DT / DASH_CHARGE_TIME)

    def test_stepping_out_of_the_warning_evades_a_wall_clipped_dash(self):
        world = ManualSpawnWorld()
        player = world.player
        player.x, player.ground_y = 2400, 100
        hammer = HammerEnemy(2230, ground_y=100)
        hammer.charge_elapsed = DASH_CHARGE_TIME - 2 * config.FIXED_DT
        world.enemies = [hammer]
        world.update(config.FIXED_DT)
        _, lane = hammer.dash_path_toward(player.x)
        right_limit = world.stage.walkable.x_limits(100, hammer.boundary_padding)[1]
        self.assertEqual(lane.right, right_limit)
        player.ground_y = lane.top + 1
        advance(world, config.FIXED_DT + DASH_DURATION, fps=120)
        self.assertAlmostEqual(hammer.x, right_limit)
        self.assertEqual(player.hp, player.max_hp)

    def test_warning_draws_all_eight_arrows_in_the_projected_lane_in_both_directions(self):
        world = ManualSpawnWorld()
        assets = Assets.__new__(Assets)
        texture = Mock()
        assets.images = {config.HAMMER_DASH_AREA_IMAGE: texture}
        for start, target in ((2230, 2400), (330, 130)):
            player = world.player
            player.x, player.ground_y = target, 100
            hammer = HammerEnemy(start, ground_y=100)
            hammer.charge_elapsed = DASH_CHARGE_TIME - DASH_WARNING - config.FIXED_DT
            world.enemies = [hammer]
            world.update(config.FIXED_DT)
            _, lane = hammer.dash_path_toward(target)
            self.assertLess(lane.right - lane.left, DASH_DISTANCE)
            for frame in range(8):
                hammer.charge_elapsed = DASH_CHARGE_TIME - DASH_WARNING + (frame + 0.5) * DASH_WARNING / 8
                assets.draw_dash_warning(hammer, target, 120, 15)
                texture.clip_composite_draw.assert_called_with(
                    frame * 512 + 16, 28, 480, 72, 0, "h" if target < start else "",
                    (lane.left + lane.right) / 2 - 120, (lane.bottom + lane.top) / 2 - 15,
                    lane.right - lane.left, lane.top - lane.bottom)

    def test_interrupted_windup_clears_the_lane_and_requires_a_fresh_charge(self):
        for training in (False, True):
            for strong in (False, True):
                with self.subTest(training=training, strong=strong):
                    world = ManualSpawnWorld()
                    world.training = training
                    world.reset()
                    world.controls.press("hammer_spawn")
                    world.controls.press("spawn_1")
                    world.update(config.FIXED_DT)
                    hammer, = world.enemies
                    player = world.player
                    hammer.x, hammer.ground_y = player.x + 240, player.ground_y
                    hammer.charge_elapsed = DASH_CHARGE_TIME - DASH_WARNING - config.FIXED_DT
                    world.update(config.FIXED_DT)
                    advance(world, DASH_WARNING - 2 * config.FIXED_DT, fps=120)
                    self.assertTrue(hammer.dash_warning_active)
                    if strong:
                        hammer.take_strong_hit(STRONG_MOVES["combat_q"], 1)
                    else:
                        hammer.take_damage(10)
                    self.assertIn(hammer.state, ("HIT", "STRONG_HIT"))
                    self.assertEqual((hammer.animation.row, hammer.dash_charge, hammer.dash_lane), (6, 0, None))

                    advance(world, DASH_HIT_DELAY, fps=120)
                    self.assertAlmostEqual(hammer.dash_charge, 0)
                    advance(world, DASH_CHARGE_TIME - config.FIXED_DT, fps=120)
                    self.assertTrue(hammer.dash_warning_active)
                    # Cross the hammer before launch, then dodge after the lane is locked.
                    player.x = hammer.x + 150 if hammer.facing < 0 else hammer.x - 150
                    direction = -hammer.facing
                    world.update(config.FIXED_DT)
                    self.assertEqual((hammer.state, hammer.facing, hammer.dash_charge), ("DASH", direction, 1))
                    player.x = hammer.x - direction * 150
                    world.update(config.FIXED_DT)
                    self.assertEqual(hammer.facing, direction)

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
        self.assertEqual(target.attack_choices["dash"], "대시")
        hp = world.player.hp
        for _ in range(360):
            game.update(config.FIXED_DT)
            self.assertNotEqual(target.state, "DASH")
            if world.player.hp != hp:
                break
        self.assertEqual(world.player.hp, hp - 50)
        target.edit_attack("next")
        target.edit_attack(1)
        advance(world, DASH_CHARGE_TIME - target.charge_elapsed - 2 * config.FIXED_DT, fps=120)
        world.player.x = target.x - 250
        hp = world.player.hp
        for _ in range(360):
            game.update(config.FIXED_DT)
            if world.player.hp != hp:
                break
        self.assertEqual(world.player.hp, hp - 61)

    def test_dash_gauge_sits_below_hp_and_fills_before_the_warning_in_both_modes(self):
        game = scene()
        world = ManualSpawnWorld()
        for training in (False, True):
            with self.subTest(training=training):
                world.training = training
                world.reset()
                hammer = HammerEnemy(world.player.x + 220, ground_y=world.player.ground_y)
                world.enemies = [hammer]
                advance(world, DASH_CHARGE_TIME / 2, fps=120)
                self.assertFalse(hammer.dash_warning_active)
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
