import unittest
from unittest.mock import Mock, call, patch

import config
from assets import Assets
from enemy import Enemy
from projectiles import BossRifleProjectile, PlayerRifleBullet
from tests.helpers import advance, tap
from tests.test_final_boss import arena


class BossRifleTests(unittest.TestCase):
    def test_player_and_final_boss_sound_once_per_rifle_round_and_reload(self):
        for weapon in config.PLAYER_RIFLES:
            with self.subTest(weapon=weapon):
                world, boss = arena()
                player = world.player
                player.invincible = True
                player.equip_weapon(weapon)
                player.rifle_ammo = boss.ammo = 2
                assets = Assets.__new__(Assets)
                assets.rifle_shot = Mock()
                assets.rifle_reload = Mock()
                world.on_projectile_fired = assets.play_shot_sound
                world.on_reload_started = assets.play_reload_sound
                with patch.object(assets, "_play_sound") as play:
                    world.step(config.FIXED_DT)
                    advance(world, boss.aim_duration - config.FIXED_DT, fps=120)
                    play.assert_not_called()
                    tap(world.controls, "combat_a")
                    for rounds_left, shots_fired in ((1, 2), (0, 4)):
                        world.step(config.FIXED_DT)
                        self.assertEqual((player.rifle_ammo, boss.ammo), (rounds_left, rounds_left))
                        expected = [call(assets.rifle_shot)] * shots_fired
                        self.assertEqual(play.call_args_list, expected)
                        advance(world, config.PLAYER_RIFLE_FIRE_INTERVAL - config.FIXED_DT, fps=120)
                        self.assertEqual(play.call_args_list, expected)
                    world.controls.release("combat_a")
                    tap(world.controls, "combat_r")
                    world.step(config.FIXED_DT)
                    self.assertEqual((player.state, boss.state), ("RELOAD", "RELOAD"))
                    expected += [call(assets.rifle_reload)] * 2
                    self.assertEqual(play.call_args_list, expected)
                    for key in ("right", "left_shift", "combat_r"):
                        tap(world.controls, key)
                        advance(world, 0.1)
                    advance(world, 0.7)
                    self.assertEqual((player.rifle_ammo, boss.ammo), (20, 20))
                    tap(world.controls, "combat_r")
                    world.step(config.FIXED_DT)
                    self.assertEqual(play.call_args_list, expected)

    def loot_rifle(self, *, rounds=20, knife=True):
        world, boss = arena()
        boss.ammo = rounds
        boss.has_knife = knife
        boss.take_damage(boss.hp)
        advance(world, 1)
        items = world.stage.drop_items
        self.assertCountEqual([item.kind for item in items], ["boss_rifle", "combat_knife"] if knife else ["boss_rifle"])
        rifle = next(item for item in items if item.kind == "boss_rifle")
        self.assertEqual((rifle.image_name, rifle.rifle_ammo), (config.BOSS_RIFLE_ITEM_IMAGE, rounds))
        if knife:
            self.assertNotEqual(items[0].x, items[1].x)
        player = world.player
        player.x, player.ground_y = rifle.x, rifle.ground_y
        tap(world.controls, "weapon_interact")
        world.step(config.FIXED_DT)
        self.assertEqual((player.sprite_image, player.firearm_ammo), (config.PLAYER_BOSS_RIFLE_IMAGE, rounds))
        return world

    def test_fire_uses_ar_rounds_at_tenth_second_intervals_and_stops_after_twenty(self):
        world = self.loot_rifle()
        player = world.player
        target = Enemy(player.x + 245, -1, ground_y=player.ground_y)
        world.enemies.append(target)
        world.controls.press("combat_a")
        shot_ticks = []
        for tick in range(260):
            before = player.firearm_ammo
            world.step(config.FIXED_DT)
            if before != player.firearm_ammo:
                shot_ticks.append(tick)
                shot = world.projectiles[-1]
                self.assertIsInstance(shot, PlayerRifleBullet)
                self.assertEqual((shot.damage, shot.image_name), (40, config.RIFLE_BULLET_IMAGE))
        self.assertEqual(shot_ticks, list(range(0, 240, 12)))
        self.assertEqual((player.firearm_ammo, target.hp), (0, 0))
        world.controls.release("combat_a")
        tap(world.controls, "combat_r")
        world.step(config.FIXED_DT)
        self.assertEqual(player.sprite_row, 10)
        advance(world, 1)
        self.assertEqual(player.firearm_ammo, 20)

    def test_reloading_while_walking_or_running_keeps_progress_across_gaits(self):
        for direction in ("left", "right"):
            for start_running in (False, True):
                with self.subTest(direction=direction, start_running=start_running):
                    world = self.loot_rifle(rounds=3)
                    player, controls = world.player, world.controls
                    controls.press(direction)
                    if start_running:
                        controls.press("left_shift")
                    advance(world, 0.05)
                    start_x = player.x
                    tap(controls, "combat_r")
                    advance(world, 0.3)
                    self.assertEqual((player.sprite_row, player.animation.frame), (14 if start_running else 13, 2))
                    if start_running:
                        controls.release("left_shift")
                    else:
                        controls.press("left_shift")
                    advance(world, 0.25)
                    self.assertEqual((player.sprite_row, player.animation.frame), (13 if start_running else 14, 4))
                    self.assertGreater((player.x - start_x) * player.facing, 0)
                    controls.release(direction)
                    advance(world, 0.25)
                    self.assertEqual((player.sprite_row, player.animation.frame), (10, 6))
                    self.assertEqual(player.firearm_ammo, 3)
                    advance(world, 0.2)
                    self.assertEqual((player.state, player.firearm_ammo), ("IDLE", 20))

    def test_camera_kicks_opposite_each_round_and_recovers_before_the_next(self):
        for facing in (-1, 1):
            with self.subTest(facing=facing):
                world = self.loot_rifle(rounds=2)
                player, camera = world.player, world.camera
                player.facing = facing
                center, height = camera.x, camera.y
                world.controls.press("combat_a")
                for rounds_left in (1, 0):
                    world.step(config.FIXED_DT)
                    self.assertEqual(player.firearm_ammo, rounds_left)
                    distance = (center - camera.render_x) * facing
                    self.assertGreater(distance, 0)
                    self.assertEqual((camera.x, camera.render_y), (center, height))
                    for _ in range(11):
                        world.step(config.FIXED_DT)
                        current = (center - camera.render_x) * facing
                        self.assertTrue(0 <= current <= distance)
                        distance = current
                    self.assertEqual(camera.render_x, center)
                world.step(config.FIXED_DT)  # A is still held with an empty magazine.
                self.assertEqual(camera.render_x, center)
                player.equip_weapon("ar_rifle")
                player.firearm_ammo = 1
                world.step(config.FIXED_DT)
                self.assertEqual((player.firearm_ammo, camera.render_x), (0, center))

    def test_point_blank_hit_does_not_replace_the_firing_recoil(self):
        world = self.loot_rifle()
        player, camera = world.player, world.camera
        player.facing = 1
        enemy = Enemy(player.x + 84, -1, ground_y=player.ground_y)
        world.enemies.append(enemy)
        tap(world.controls, "combat_a")
        world.step(config.FIXED_DT)
        self.assertEqual(enemy.max_hp - enemy.hp, 40)
        self.assertGreater(camera.shake_remaining, 0)
        self.assertLess(camera.render_x, camera.x)

    def test_throw_releases_once_on_cell_five_and_recovered_gun_keeps_its_magazine(self):
        for side in (-1, 1):
            with self.subTest(side=side):
                world = self.loot_rifle(rounds=7, knife=False)
                player = world.player
                player.reserve_magazines = 1
                player.x = player.previous_x = 1280
                player.facing = side
                world.controls.press("combat_a")
                world.step(config.FIXED_DT)
                self.assertEqual(player.firearm_ammo, 6)
                world.controls.release("combat_a")
                target = Enemy(player.x + side * 240, -side, ground_y=player.ground_y)
                world.enemies = [target]
                world.projectiles.clear()
                tap(world.controls, "combat_s")
                for _ in range(29):
                    world.step(config.FIXED_DT)
                self.assertEqual((player.sprite_row, player.animation.frame, player.weapon), (9, 3, "boss_rifle"))
                self.assertFalse(world.projectiles)
                world.step(config.FIXED_DT)
                rifle, = world.projectiles
                self.assertIsInstance(rifle, BossRifleProjectile)
                self.assertEqual(world.camera.recoil_x, 0)
                self.assertEqual((player.animation.frame, player.weapon, rifle.facing, rifle.damage), (4, None, side, 20))
                self.assertEqual(rifle.image_name, config.BOSS_RIFLE_THROW_IMAGE)
                x, height = rifle.x, rifle.height
                tap(world.controls, "combat_s")
                advance(world, 0.5)
                self.assertAlmostEqual(rifle.x - x, side * rifle.speed * 0.5)
                self.assertEqual((rifle.height, target.hp), (height, target.max_hp - 20))
                advance(world, 0.45)
                self.assertLess(rifle.height, height)
                advance(world, 1)
                item, = world.stage.drop_items
                self.assertEqual((item.grounded, item.image_name, item.rifle_ammo), (True, config.BOSS_RIFLE_ITEM_IMAGE, 6))
                player.x, player.ground_y = item.x, item.ground_y
                tap(world.controls, "weapon_interact")
                world.step(config.FIXED_DT)
                self.assertEqual((player.weapon, player.firearm_ammo, player.reserve_magazines), ("boss_rifle", 6, 1))
                self.assertFalse(world.stage.drop_items or world.projectiles)

    def test_throw_sheet_cycles_all_eight_rotated_poses_in_each_direction(self):
        texture = Mock(w=2048, h=256)
        assets = Assets.__new__(Assets)
        assets.images = {config.BOSS_RIFLE_THROW_IMAGE: texture}
        for side in (-1, 1):
            rifle = BossRifleProjectile(500, 100, 85, side)
            for i in range(9):
                rifle.elapsed = i / (8 * config.THROWN_WEAPON_TURNS_PER_SECOND)
                assets.draw_projectile(rifle, 0, 0)
                args = texture.clip_composite_draw.call_args.args
                self.assertEqual(args[:6], ((i % 8) * 256, 0, 256, 256, 0, "h" if side < 0 else ""))
