import unittest

import config
from ar_soldier import ARSoldier
from final_boss import FinalBoss
from researcher import Researcher
from tests.helpers import ManualSpawnWorld, advance, tap
from tests.test_researcher import until


class FirearmSupplyTests(unittest.TestCase):
    def test_starting_guns_fire_only_their_allotted_rounds(self):
        for gun, size, magazines in (("pistol", 7, 4), ("ar_rifle", 20, 3), ("boss_rifle", 20, 3)):
            with self.subTest(gun=gun):
                shots, reloads = [], []
                world = ManualSpawnWorld(on_projectile_fired=shots.append, on_reload_started=reloads.append)
                world.starting_weapon = gun
                world.reset()
                player = world.player
                for index in range(magazines):
                    self.assertEqual((player.firearm_ammo, player.reserve_magazines), (size, magazines - index - 1))
                    if gun == "pistol":
                        for _ in range(size):
                            tap(world.controls, "combat_a")
                            advance(world, 0.6)
                    else:
                        world.controls.press("combat_a")
                        advance(world, 2.2)
                        world.controls.release("combat_a")
                        tap(world.controls, "combat_r")
                    self.assertEqual(len(shots), size * (index + 1))
                    advance(world, 1.1)

                for key in ("combat_r", "combat_a", "combat_r"):
                    tap(world.controls, key)
                    advance(world, 1.1)
                self.assertEqual((player.state, player.firearm_ammo, player.reserve_magazines), ("IDLE", 0, 0))
                self.assertEqual((len(shots), len(reloads)), (size * magazines, magazines - 1))

    def test_loot_after_enemy_fire_reload_and_exhaustion(self):
        for actor, gun, size, magazines in ((Researcher, "pistol", 7, 4), (ARSoldier, "ar_rifle", 20, 3),
                                           (FinalBoss, "boss_rifle", 20, 3)):
            for spent in (size, size + 2, size * magazines):
                with self.subTest(gun=gun, spent=spent):
                    shots = []
                    world = ManualSpawnWorld(on_projectile_fired=shots.append)
                    player = world.player
                    player.invincible = True
                    world.stage.drop_items.clear()
                    enemy = actor(player.x + 280, -1, ground_y=player.ground_y)
                    world.enemies = [enemy]
                    until(world, lambda: len(shots) == spent, steps=12000)
                    if spent == size:
                        until(world, lambda: enemy.state == "RELOAD")
                        advance(world, 0.25)
                        expected = (0, magazines - 1)
                    elif spent == size + 2:
                        expected = (size - 2, magazines - 2)
                    else:
                        if actor is Researcher:
                            until(world, lambda: enemy.state == "ATTACK" and enemy.animation.row == 8)
                            self.assertEqual((len(shots), shots[-1].damage, enemy.attack_damage), (28, 40, 15))
                        elif actor is ARSoldier:
                            advance(world, 2)
                            self.assertEqual((len(shots), enemy.state), (spent, "IDLE"))
                        expected = (0, 0)
                    enemy.take_damage(enemy.hp)
                    advance(world, 1)
                    item = next(drop for drop in world.stage.drop_items if drop.kind == gun)
                    self.assertEqual((item.firearm_ammo, item.reserve_magazines), expected)
                    player.x, player.ground_y = item.x, item.ground_y
                    self.assertTrue(world.interact_weapon())
                    self.assertEqual((player.firearm_ammo, player.reserve_magazines), expected)
                    tap(world.controls, "combat_r")
                    advance(world, 1.1)
                    after_reload = (size, expected[1] - 1) if expected[1] else expected
                    self.assertEqual((player.firearm_ammo, player.reserve_magazines), after_reload)
