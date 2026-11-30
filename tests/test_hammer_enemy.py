import random
import unittest
from unittest.mock import Mock, patch

import pico2d

import config
from assets import Assets
from combat import STRONG_MOVES
from hammer_enemy import DASH_COOLDOWN, DASH_DISTANCE, DASH_DURATION, DASH_WARNING, HammerEnemy
from player import Player
from tests.helpers import ManualSpawnWorld, advance
from tests.test_main_menu import process_menu_events
from tests.test_menu_return import key_event, scene
from training_room import HAMMER_OPPONENT
from world import World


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

    def test_lab_hammers_swing_first_and_half_dash_when_player_retreats(self):
        for stage_index in (8, 9):
            with self.subTest(stage=stage_index):
                world = World(rng=random.Random(8))
                world.reset(stage_index=stage_index)
                player = world.player
                player.x, player.ground_y, player.invincible = 1000, 100, True
                swung = set()
                for _ in range(1200):
                    world.update(config.FIXED_DT)
                    for hammer in world.enemies:
                        if hammer.state == "ATTACK" and hammer.animation.frame in hammer.attack_active_frames:
                            swung.add(hammer)
                        if hammer not in swung:
                            self.assertNotIn(hammer.state, ("DASH_READY", "DASH"))
                    count = len(world.enemies)
                    self.assertEqual(sum(e.dash_role for e in world.enemies), count // 2)
                    if len(swung) == 12:
                        break
                self.assertEqual(len(swung), 12)
                dashers = {e for e in world.enemies if e.dash_role}
                for key in ("right", "left_shift", "jump"):
                    world.controls.press(key)
                dashed, melee = set(), set()
                for tick in range(400):
                    if tick == 14:
                        world.controls.release("jump")
                        world.controls.press("jump")
                    if tick == 85:
                        world.controls.release("right")
                    world.update(config.FIXED_DT)
                    dashed.update(e for e in world.enemies if e.state == "DASH")
                    melee.update(e for e in world.enemies if e.state == "ATTACK" and not e.dash_role)
                self.assertEqual(dashed, dashers)
                self.assertEqual(melee, swung - dashers)

    def test_survivors_share_dash_roles_after_casualties_and_the_last_can_dash(self):
        world = ManualSpawnWorld()
        world.spawn_enemies(4, HammerEnemy)
        for count, expected in ((4, 2), (3, 1), (2, 1), (1, 1)):
            world.update(config.FIXED_DT)
            living = [e for e in world.enemies if e.alive]
            self.assertEqual(len(living), count)
            dashers = [e for e in living if e.dash_role]
            self.assertEqual(len(dashers), expected)
            dashers[0].take_damage(300)

    def test_dash_locks_its_lane_for_one_and_a_half_seconds_then_hits_once(self):
        for facing in (-1, 1):
            with self.subTest(facing=facing):
                world = ManualSpawnWorld()
                player = world.player
                player.x = 1200
                start = player.x - facing * 260
                hammer = HammerEnemy(start, ground_y=player.ground_y)
                hammer.has_swung = True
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
        hammer.has_swung = True
        world.enemies = [hammer]
        world.update(config.FIXED_DT)
        lane = hammer.dash_lane
        right_limit = world.stage.walkable.x_limits(100, hammer.boundary_padding)[1]
        self.assertEqual(lane.right, right_limit)
        player.ground_y = lane.top + 1
        advance(world, 1.5 + DASH_DURATION, fps=120)
        self.assertAlmostEqual(hammer.x, right_limit)
        self.assertEqual(player.hp, player.max_hp)

    def test_warning_draws_all_eight_arrows_in_the_locked_lane_in_both_directions(self):
        world = ManualSpawnWorld()
        assets = Assets.__new__(Assets)
        texture = Mock()
        assets.images = {config.HAMMER_DASH_AREA_IMAGE: texture}
        for start, target in ((2230, 2400), (330, 130)):
            player = world.player
            player.x, player.ground_y = target, 100
            hammer = HammerEnemy(start, ground_y=100)
            hammer.has_swung = True
            world.enemies = [hammer]
            world.update(config.FIXED_DT)
            lane = hammer.dash_lane
            self.assertLess(lane.right - lane.left, DASH_DISTANCE)
            for frame in range(8):
                hammer.animation.elapsed = (frame + 0.5) * DASH_WARNING / 8
                assets.draw_dash_warning(hammer, 120, 15)
                texture.clip_composite_draw.assert_called_with(
                    frame * 512 + 16, 28, 480, 72, 0, "h" if target < start else "",
                    (lane.left + lane.right) / 2 - 120, (lane.bottom + lane.top) / 2 - 15,
                    lane.right - lane.left, lane.top - lane.bottom)

    def test_interrupted_windup_requires_a_melee_swing_before_the_next_dash(self):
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
                    hammer.has_swung = True
                    world.update(config.FIXED_DT)
                    advance(world, DASH_WARNING - 2 * config.FIXED_DT, fps=120)
                    self.assertEqual(hammer.state, "DASH_READY")
                    if strong:
                        hammer.take_strong_hit(STRONG_MOVES["combat_q"], 1)
                    else:
                        hammer.take_damage(10)
                    self.assertIn(hammer.state, ("HIT", "STRONG_HIT"))
                    self.assertEqual((hammer.animation.row, hammer.dash_charge, hammer.dash_lane), (6, 0, None))

                    # Keep the hammer staggered until the cooldown has fully elapsed.
                    for _ in range(int(DASH_COOLDOWN / 0.5) + 1):
                        advance(world, 0.5, fps=120)
                        hammer.take_damage(1)
                    self.assertEqual(hammer.dash_cooldown, 0)
                    hp = player.hp
                    for _ in range(600):
                        world.update(config.FIXED_DT)
                        self.assertNotIn(hammer.state, ("DASH_READY", "DASH"))
                        if player.hp < hp:
                            break
                    self.assertEqual((hammer.state, hammer.animation.row, hp - player.hp), ("ATTACK", 4, 50))
                    player.x = hammer.x - 240
                    for _ in range(240):
                        world.update(config.FIXED_DT)
                        if hammer.state == "DASH_READY":
                            break
                    self.assertEqual(hammer.state, "DASH_READY")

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
            self.assertNotIn(target.state, ("DASH_READY", "DASH"))
            if world.player.hp != hp:
                break
        self.assertEqual(world.player.hp, hp - 50)
        target.edit_attack("next")
        target.edit_attack(1)
        world.player.x = target.x - 250
        hp = world.player.hp
        for _ in range(360):
            game.update(config.FIXED_DT)
            if world.player.hp != hp:
                break
        self.assertEqual(world.player.hp, hp - 61)

    def test_dash_gauge_sits_below_hp_and_tracks_the_windup_in_both_modes(self):
        game = scene()
        for training in (False, True):
            with self.subTest(training=training):
                world = game.world
                world.training = training
                world.reset()
                hammer = HammerEnemy(world.player.x + 220, ground_y=world.player.ground_y)
                hammer.has_swung = True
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
