import unittest

import pico2d

import config
from combat import STRONG_MOVES
from giant_enemy import GiantEnemy
from player import Player
from tests.helpers import ManualSpawnWorld
from tests.test_main_menu import process_menu_events
from tests.test_menu_return import key_event, scene


class GiantEnemyTests(unittest.TestCase):
    def test_giant_keeps_walking_when_player_sprints_away(self):
        for training in (False, True):
            with self.subTest(training=training):
                world = ManualSpawnWorld()
                world.training = training
                world.reset()
                world.controls.press("giant_spawn")
                world.controls.press("spawn_1")
                world.step(config.FIXED_DT)
                giant, = world.enemies
                player = world.player
                start_x = giant.x = player.x - 260
                giant.ground_y = player.ground_y
                world.controls.press("right")
                world.controls.press("left_shift")
                for _ in range(60):
                    world.step(config.FIXED_DT)
                    self.assertEqual(giant.state, "WALK")
                    self.assertFalse(giant.running)
                    self.assertAlmostEqual(giant.vx, config.ENEMY_SPEED)
                self.assertEqual(player.state, "RUN")
                self.assertGreater(player.x - giant.x, config.ENEMY_RUN_START_DISTANCE)
                self.assertAlmostEqual(giant.x - start_x, 60 * config.FIXED_DT * config.ENEMY_SPEED)

    def test_j_then_number_spawns_the_requested_count_on_every_map(self):
        game = scene()
        for index in range(len(game.world.stages)):
            with self.subTest(map=index):
                game.world.select_stage(index)
                before = len(game.world.enemies)
                count = index % 9 + 1
                keypad = "KP_" if index % 2 else ""
                number = getattr(pico2d, f"SDLK_{keypad}{count}")
                process_menu_events(game, key_event(pico2d.SDLK_j), key_event(pico2d.SDLK_j, down=False),
                                    menu_screen=False)
                game.update(config.FIXED_DT)
                self.assertEqual(len(game.world.enemies), before)
                process_menu_events(game, key_event(number), key_event(number, repeat=True),
                                    key_event(number, down=False), menu_screen=False)
                game.update(config.FIXED_DT)
                group = game.world.enemies[before:]
                self.assertEqual(len(group), count)
                self.assertTrue(all(type(e) is GiantEnemy and e.hp == 500 and not e.encounter_member
                                    for e in group))

    def test_training_summons_nine_giants_and_can_recall_one_to_test_damage(self):
        game = scene()
        world = game.world
        world.training = True
        world.reset()
        world.player.x = world.stage.walkable.x_limits(world.player.ground_y, world.player.boundary_padding)[0]
        for key in (pico2d.SDLK_j, pico2d.SDLK_KP_9):
            process_menu_events(game, key_event(key), key_event(key, down=False), menu_screen=False)
        game.update(config.FIXED_DT)
        self.assertEqual(len({e.x for e in world.enemies}), 9)
        self.assertTrue(all(isinstance(e, GiantEnemy) and e.hp == 500 for e in world.enemies))
        process_menu_events(game, key_event(pico2d.SDLK_KP_PLUS), menu_screen=False)
        hp = world.player.hp
        for _ in range(120):
            game.update(config.FIXED_DT)
            if world.player.hp < hp:
                break
        giant, = world.enemies
        self.assertEqual((giant.sprite_image, giant.state, giant.animation.row),
                         (config.GIANT_ENEMY_IMAGE, "ATTACK", 3))
        self.assertEqual(world.player.hp, hp - 80)

    def test_third_row_melee_attack_hits_once_for_eighty(self):
        for side in (-1, 1):
            with self.subTest(side=side):
                player = Player()
                giant = GiantEnemy(player.x + side * 80, -side, ground_y=player.ground_y)
                self.assertEqual((giant.hp, giant.max_hp), (500, 500))
                hp = player.hp
                giant.update(config.FIXED_DT, player)
                self.assertEqual((giant.state, giant.animation.row), ("ATTACK", 3))
                self.assertFalse(giant.try_hit(player))
                for _ in range(90):
                    giant.update(config.FIXED_DT, player)
                    giant.try_hit(player)
                    if giant.state != "ATTACK":
                        break
                self.assertEqual(player.hp, hp - 80)
                self.assertTrue(giant.has_hit)

    def test_getting_hit_interrupts_the_attack_with_the_fourth_row(self):
        giant = GiantEnemy(500)
        giant.start_attack()
        giant.take_damage(10)
        self.assertEqual((giant.state, giant.animation.row), ("HIT", 4))
        self.assertIsNone(giant.attack_box)

    def test_damage_and_vehicle_deaths_use_the_giants_own_final_row(self):
        for vehicle in (False, True):
            with self.subTest(vehicle=vehicle):
                player = Player()
                giant = GiantEnemy(player.x + 80)
                if vehicle:
                    giant.hit_by_car(1)
                else:
                    giant.take_strong_hit(next(iter(STRONG_MOVES.values())), 1)
                    self.assertEqual((giant.sprite_image, giant.animation.row), (config.GIANT_ENEMY_IMAGE, 4))
                    giant.take_damage(giant.hp)
                self.assertEqual((giant.hp, giant.animation.row), (0, 5))
                for _ in range(120):
                    giant.update(config.FIXED_DT, player)
                self.assertEqual((giant.state, giant.sprite_image, giant.animation.row, giant.animation.frame),
                                 ("DEAD", config.GIANT_ENEMY_IMAGE, 5, 7))
