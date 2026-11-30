import unittest

import pico2d

import config
from hammer_enemy import HammerEnemy
from player import Player
from tests.test_main_menu import process_menu_events
from tests.test_menu_return import key_event, scene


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
