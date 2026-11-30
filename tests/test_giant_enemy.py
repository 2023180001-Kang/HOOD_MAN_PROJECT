import unittest

import config
from combat import STRONG_MOVES
from giant_enemy import GiantEnemy
from player import Player


class GiantEnemyTests(unittest.TestCase):
    def test_fourth_row_melee_attack_hits_once_for_eighty(self):
        for side in (-1, 1):
            with self.subTest(side=side):
                player = Player()
                giant = GiantEnemy(player.x + side * 80, -side, ground_y=player.ground_y)
                self.assertEqual((giant.hp, giant.max_hp), (500, 500))
                hp = player.hp
                giant.update(config.FIXED_DT, player)
                self.assertEqual((giant.state, giant.animation.row), ("ATTACK", 4))
                self.assertFalse(giant.try_hit(player))
                for _ in range(90):
                    giant.update(config.FIXED_DT, player)
                    giant.try_hit(player)
                    if giant.state != "ATTACK":
                        break
                self.assertEqual(player.hp, hp - 80)
                self.assertTrue(giant.has_hit)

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
