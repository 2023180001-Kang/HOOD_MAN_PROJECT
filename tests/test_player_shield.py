import unittest

import config
from ar_soldier import ARSoldier
from main_menu import MainMenu
from projectiles import EnemyKnifeProjectile, RifleBullet, ShieldProjectile
from researcher import Researcher
from tests.helpers import advance, tap
from tests.test_bag_drag import slot_center
from tests.test_combat import attacking_enemy
from tests.test_crowd_escape import fire_at_player, melee_group, tick
from tests.test_weapon_combat import double_jump, equipped_world, target
from world import World


class PlayerShieldTests(unittest.TestCase):
    def test_bag_equips_returns_and_starts_with_shield_from_rearranged_slot(self):
        menu = MainMenu()
        menu.screen = "backpack"
        menu.press_pointer(*slot_center(4))
        menu.release_pointer(640, 420)
        self.assertEqual(menu.equipped_weapon, "shield_item")
        menu.press_pointer(640, 420)
        menu.release_pointer(*slot_center(2))
        self.assertIsNone(menu.equipped_weapon)
        self.assertEqual(menu.bag_items[2][0], "shield_item")
        self.assertCountEqual(menu.bag_items, config.BAG_ITEM_SPECS)
        menu.press_pointer(*slot_center(2))
        menu.release_pointer(640, 420)
        world = World()
        world.starting_weapon = menu.equipped_weapon
        world.reset()
        self.assertEqual((world.player.weapon, world.player.sprite_image, world.player.sprite_row),
                         ("shield_item", config.PLAYER_SHIELD_IMAGE, 1))

    def test_bash_uses_row_five_and_hits_once_per_press(self):
        for facing in (-1, 1):
            world = equipped_world("shield_item")
            world.player.facing = facing
            enemy = target(world, side=facing)
            world.controls.press("combat_a")
            tick(world)
            self.assertEqual((world.player.sprite_image, world.player.sprite_row), (config.PLAYER_SHIELD_IMAGE, 5))
            advance(world, 0.7)
            self.assertEqual(enemy.max_hp - enemy.hp, 40)
            self.assertEqual(world.player.state, "IDLE")

    def test_tapped_guard_blocks_melee_bullets_and_vehicle_damage(self):
        world = equipped_world("shield_item")
        player = world.player
        player.invincible = False
        world.controls.press("combat_s")
        world.controls.release("combat_s")
        tick(world)
        self.assertEqual((player.state, player.sprite_row), ("GUARD", 6))
        melee_group(world, 2)
        self.assertEqual(player.hp, config.MAX_HP)
        rounds = [fire_at_player(world, Researcher(player.x - 230, 1)),
                  fire_at_player(world, ARSoldier(player.x + 230, -1))]
        advance(world, 0.45)
        self.assertTrue(all(bullet.impact_target is player for bullet in rounds))
        self.assertEqual([bullet.impact_damage for bullet in rounds], [0, 0])
        self.assertFalse(player.hit_by_car(-1))
        self.assertEqual(player.hp, config.MAX_HP)
        self.assertFalse(player.crowd_escape.last_hits)
        world.enemies.clear()
        advance(world, 1)
        self.assertEqual((player.sprite_row, player.animation.frame), (6, config.SHIELD_GUARD_HOLD_FRAME))
        self.assertIsNone(player.attack_box)

    def test_guard_lasts_five_seconds_then_requires_fifteen_seconds_and_a_new_press(self):
        world = equipped_world("shield_item")
        player = world.player
        player.invincible = False
        world.controls.press("combat_s")
        tick(world, 599)
        self.assertEqual(player.state, "GUARD")
        self.assertFalse(player.take_damage(100))
        tick(world)
        self.assertEqual(player.state, "IDLE")
        self.assertAlmostEqual(player.shield_guard_timer, 15)
        tick(world, 119)
        self.assertFalse(attacking_enemy(player.x - 80).try_hit(player))
        self.assertFalse(player.hit_by_car(-1))
        tick(world)
        self.assertTrue(attacking_enemy(player.x - 80).try_hit(player))
        self.assertEqual((player.last_hit_damage, player.sprite_row), (20, 9))
        tick(world, 1679)
        tap(world.controls, "combat_s")
        tick(world)
        self.assertEqual((player.state, player.shield_guard_timer), ("IDLE", 0))
        tick(world)
        self.assertEqual(player.state, "IDLE")
        tap(world.controls, "combat_s")
        tick(world)
        self.assertEqual(player.state, "GUARD")

    def test_removing_the_shield_grants_exit_immunity_and_keeps_the_cooldown(self):
        world = equipped_world("shield_item")
        player = world.player
        player.invincible = False
        tap(world.controls, "combat_s")
        tick(world)
        player.equip_weapon("axe")
        self.assertEqual(player.state, "IDLE")
        player.equip_weapon("shield_item")
        tap(world.controls, "combat_s")
        tick(world)
        self.assertAlmostEqual(player.shield_guard_timer, 15 - config.FIXED_DT)
        player.hp = 2
        self.assertFalse(player.take_damage(5))
        tick(world, 119)
        self.assertTrue(player.take_damage(5))
        self.assertEqual((player.hp, player.last_hit_damage, player.state, player.sprite_row), (0, 2, "DYING", 10))

    def test_each_melee_or_projectile_block_shows_one_impact_and_pushes_back_in_guard_pose(self):
        for facing in (-1, 1):
            for attack in ("melee", RifleBullet, EnemyKnifeProjectile):
                with self.subTest(facing=facing, attack=attack):
                    world = equipped_world("shield_item")
                    player = world.player
                    player.invincible = False
                    player.facing = facing
                    start_x = player.x
                    tap(world.controls, "combat_s")
                    tick(world, 36)
                    if attack == "melee":
                        world.enemies.append(attacking_enemy(start_x + facing * 80, -facing))
                    else:
                        world.projectiles.append(attack(start_x, player.ground_y, 75, -facing))
                    tick(world)
                    effect, = world.effects
                    self.assertEqual(effect.image_name, config.CLUB_HIT_IMAGE)
                    tick(world, 10)
                    self.assertEqual(world.effects, [effect])
                    self.assertGreater((start_x - player.x) * facing, 0)
                    self.assertEqual((player.state, player.sprite_row, player.facing), ("GUARD", 6, facing))
                    self.assertEqual((player.hp, player.last_hit_damage), (player.max_hp, 0))

    def test_second_press_ends_guard_immediately_and_grants_one_second_to_act(self):
        for same_tick in (False, True):
            with self.subTest(same_tick=same_tick):
                world = equipped_world("shield_item")
                player = world.player
                player.invincible = False
                tap(world.controls, "combat_s")
                if not same_tick:
                    tick(world, 30)
                    self.assertEqual(player.state, "GUARD")
                tap(world.controls, "combat_s")
                tick(world)
                self.assertEqual(player.state, "IDLE")
                self.assertTrue(player.shield_exit_immune)
                self.assertAlmostEqual(player.shield_guard_timer, 15 - config.FIXED_DT)
                tap(world.controls, "combat_a")
                world.projectiles.append(RifleBullet(player.x, player.ground_y, 75, -1))
                tick(world)
                self.assertEqual((player.sprite_row, player.hp), (5, player.max_hp))
                self.assertFalse(world.effects)
                tick(world, 117)
                self.assertFalse(player.take_damage(10))
                tick(world)
                self.assertTrue(player.take_damage(10))

    def test_double_jump_d_aims_then_a_second_d_dives_with_shield_afterimages_and_deals_sixty(self):
        for facing in (-1, 1):
            with self.subTest(facing=facing):
                world = equipped_world("shield_item")
                player = world.player
                double_jump(world)
                tap(world.controls, "combat_d")
                advance(world, 0.6)
                self.assertEqual((player.sprite_row, player.weapon_leap_phase, world.time_scale), (7, "AIM", 0.2))
                self.assertFalse(world.afterimages or world.projectiles)
                enemy = target(world, side=facing)
                enemy.x = player.x + facing * 155
                world.controls.press("right" if facing > 0 else "left")
                tap(world.controls, "combat_d")
                tick(world)
                self.assertEqual(player.weapon_leap_phase, "DIVE")
                echo = world.afterimages[0]
                self.assertEqual((echo.image_name, echo.row, echo.facing), (config.PLAYER_SHIELD_IMAGE, 7, facing))
                self.assertGreater((player.x - echo.x) * facing, 0)
                while player.weapon_leap_phase == "DIVE" and world.elapsed < 2:
                    self.assertEqual(enemy.hp, enemy.max_hp)
                    tick(world)
                self.assertEqual(player.weapon_leap_phase, "LANDING")
                advance(world, 0.6)
                self.assertEqual((enemy.max_hp - enemy.hp, player.weapon), (60, "shield_item"))
                self.assertFalse(world.projectiles or world.stage.drop_items)

    def test_d_releases_one_shield_on_fifth_cell_then_g_recovers_drops_and_recovers(self):
        for facing in (-1, 1):
            world = equipped_world("shield_item")
            player = world.player
            player.facing = facing
            world.controls.press("combat_d")
            tick(world, 29)
            self.assertEqual((player.sprite_row, player.animation.frame, player.weapon), (8, 3, "shield_item"))
            self.assertFalse(world.projectiles)
            tick(world)
            shield, = world.projectiles
            self.assertIsInstance(shield, ShieldProjectile)
            self.assertEqual((player.sprite_row, player.animation.frame, player.weapon), (8, 4, None))
            self.assertEqual((shield.facing, shield.image_name, shield.damage), (facing, config.SHIELD_PROJECTILE_IMAGE, 70))
            tap(world.controls, "combat_d")
            advance(world, 0.1)
            self.assertEqual(world.projectiles, [shield])
            self.assertGreater((shield.x - player.x) * facing, 0)
            advance(world, 1.6)
            item, = world.stage.drop_items
            self.assertEqual((item.kind, item.grounded), ("shield_item", True))
            player.x, player.ground_y = item.x, item.ground_y
            tap(world.controls, "weapon_interact")
            tick(world)
            self.assertEqual(player.weapon, "shield_item")
            world.controls.press("combat_s")
            tick(world)
            tap(world.controls, "weapon_interact")
            tick(world)
            self.assertEqual((player.weapon, player.state), (None, "IDLE"))
            dropped, = world.stage.drop_items
            self.assertFalse(dropped.grounded)
            advance(world, 1)
            tap(world.controls, "weapon_interact")
            tick(world)
            self.assertEqual((player.weapon, player.state), ("shield_item", "IDLE"))
            self.assertFalse(world.stage.drop_items)

    def test_interrupted_windup_keeps_shield_without_emitting_it(self):
        world = equipped_world("shield_item")
        world.player.invincible = False
        world.controls.press("combat_d")
        tick(world, 29)
        world.player.take_damage(20)
        advance(world, 1)
        self.assertEqual(world.player.weapon, "shield_item")
        self.assertFalse(world.projectiles or world.stage.drop_items)
