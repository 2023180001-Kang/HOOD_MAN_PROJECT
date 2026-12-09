from copy import copy
import unittest
from unittest.mock import Mock, patch

import pico2d

import config
from assets import Assets
from drop_items import DropItem
from enemy import Enemy
from enemy02 import leap_height
from final_boss import FinalBoss
from projectiles import EnemyKnifeProjectile, RifleBullet
from tests.helpers import ManualSpawnWorld, advance, tap
from tests.test_main_menu import process_menu_events
from tests.test_menu_return import key_event, scene


def arena(gap=300, *, stage_image=config.BOSS_STAGE_IMAGES[0]):
    world = ManualSpawnWorld()
    world.select_stage(config.STAGE_IMAGES.index(stage_image))
    world.stage.drop_items.clear()
    world.player.x = world.player.previous_x = 1200
    world.spawn_enemies(1, FinalBoss)
    boss, = world.enemies
    boss.x = boss.previous_x = 1200 - gap
    boss.ground_y = boss.previous_ground_y = world.player.ground_y
    boss.facing = 1 if gap >= 0 else -1
    return world, boss


class FinalBossTests(unittest.TestCase):
    def test_b_then_number_spawns_on_every_campaign_map_and_training_has_its_own_selection(self):
        game = scene()
        world = game.world

        def press(key):
            process_menu_events(game, key_event(key), key_event(key, down=False), menu_screen=False)
            world.step(config.FIXED_DT)

        for index, stage in enumerate(config.STAGE_IMAGES):
            world.reset(stage_index=index)
            for key, count in ((pico2d.SDLK_2, 2), (pico2d.SDLK_KP_3, 3)):
                with self.subTest(stage=stage, key=key):
                    before = len(world.enemies)
                    press(pico2d.SDLK_b)
                    press(key)
                    spawned = world.enemies[before:]
                    self.assertEqual([type(e) for e in spawned], [FinalBoss] * count)
                    self.assertTrue(all(e.hp == e.max_hp == 400 for e in spawned))
        world.training = True
        world.reset()
        press(pico2d.SDLK_KP_7)
        press(pico2d.SDLK_KP_PLUS)
        boss = world.stage.target
        self.assertIsInstance(boss, FinalBoss)
        self.assertEqual((boss.animation.row, boss.hp), (6, 400))
        advance(world, 11)
        self.assertEqual((world.player.hp, boss.ammo, boss.reserve_magazines), (config.MAX_HP - 600, 0, 0))

    def test_three_magazines_fire_in_locked_lanes_with_two_full_reloads_then_melee(self):
        for facing in (-1, 1):
            world, boss = arena(360 * facing)
            player = world.player
            world.step(config.FIXED_DT)
            for magazine in range(3):
                direction = facing if magazine % 2 == 0 else -facing
                if magazine:
                    player.x, player.ground_y = boss.x + 360 * direction, boss.ground_y
                    for reload_ticks in range(1, 122):
                        world.step(config.FIXED_DT)
                        if boss.state != "RELOAD":
                            break
                        self.assertEqual(boss.ammo, 0)
                    self.assertAlmostEqual(reload_ticks * config.FIXED_DT, 1, delta=config.FIXED_DT + 1e-9)
                    self.assertEqual((boss.state, boss.reserve_magazines), ("IDLE", 2 - magazine))
                    world.step(config.FIXED_DT)
                line = boss.aim_line
                self.assertIsNotNone(line)
                self.assertEqual((boss.animation.row, boss.ammo, boss.facing), (6, 20, direction))
                # Leave the depth lane and cross behind the shooter during the warning.
                player.ground_y -= 80
                player.x = boss.x - 300 * direction
                for tick in range(1, 120):
                    world.step(config.FIXED_DT)
                    self.assertEqual(boss.aim_line, line)
                    self.assertEqual(boss.ammo, 20)
                    if tick in (16, 31, 46, 119):
                        self.assertEqual(boss.animation.frame, min(3, tick // 15))
                for round_number in range(20):
                    world.step(config.FIXED_DT)
                    bullet = world.projectiles[-1]
                    self.assertIs(type(bullet), RifleBullet)
                    self.assertEqual((bullet.y, bullet.facing, bullet.damage, bullet.image_name),
                                     (line[1], direction, 10, config.RIFLE_BULLET_IMAGE))
                    self.assertEqual(bullet.x, line[0] + direction * bullet.half_width)
                    self.assertEqual(boss.ammo, 19 - round_number)
                    self.assertIsNone(boss.aim_line)
                    for _ in range(11):
                        world.step(config.FIXED_DT)
                        self.assertEqual(boss.ammo, 19 - round_number)
                world.step(config.FIXED_DT)
                self.assertEqual((boss.state, boss.animation.row),
                                 ("RELOAD", 7) if magazine < 2 else ("IDLE", 1))
            self.assertEqual((boss.reserve_magazines, player.hp), (0, config.MAX_HP))
            player.x, player.ground_y = boss.x + 85, boss.ground_y
            advance(world, 0.3)
            self.assertEqual((boss.animation.row, player.hp), (4, config.MAX_HP - 40))

    def test_missed_rifle_round_falls_after_its_straight_range_and_disappears_on_landing(self):
        for facing in (-1, 1):
            with self.subTest(facing=facing):
                world, boss = arena()
                boss.x = 256 if facing == 1 else config.WORLD_WIDTH - 256
                world.player.x = world.player.previous_x = boss.x + facing * 300
                world.step(config.FIXED_DT)
                world.player.ground_y += 80  # Dodge the locked firing lane.
                advance(world, boss.aim_duration)
                bullet, = world.projectiles
                start_x, start_height = bullet.x, bullet.height

                advance(world, bullet.straight_duration)
                self.assertIn(bullet, world.projectiles)
                self.assertAlmostEqual((bullet.x - start_x) * facing, config.RIFLE_BULLET_RANGE)
                self.assertAlmostEqual(bullet.height, start_height)
                advance(world, 0.2)
                self.assertIn(bullet, world.projectiles)
                self.assertGreater((bullet.x - start_x) * facing, config.RIFLE_BULLET_RANGE)
                self.assertLess(bullet.height, start_height)
                advance(world, 0.3)
                self.assertEqual(bullet.height, bullet.half_height)
                self.assertNotIn(bullet, world.projectiles)
                self.assertFalse(world.stage.drop_items)

    def test_hit_stun_resumes_the_same_reload_without_extra_ammo(self):
        world, boss = arena()
        advance(world, 3.5)
        self.assertEqual((boss.state, boss.ammo, boss.reserve_magazines), ("RELOAD", 0, 2))
        reload_frame = boss.animation.frame
        boss.take_damage(10)
        self.assertEqual((boss.animation.row, boss.hp), (11, 390))
        for _ in range(120):
            world.step(config.FIXED_DT)
            if boss.state == "RELOAD":
                break
        self.assertEqual((boss.state, boss.animation.frame), ("RELOAD", reload_frame))
        advance(world, 0.6)
        self.assertEqual((boss.state, boss.ammo, boss.reserve_magazines), ("AIM", 20, 1))
        boss.take_damage(400)
        advance(world, 1)
        self.assertEqual((boss.state, boss.animation.row, boss.ammo), ("DEAD", 12, 20))

    def test_summoned_boss_breaks_its_burst_to_counterattack_then_reaims(self):
        game = scene()
        game.world = world = ManualSpawnWorld()
        player = world.player
        player.invincible = True
        for key in (pico2d.SDLK_b, pico2d.SDLK_KP_1):
            process_menu_events(game, key_event(key), key_event(key, down=False), menu_screen=False)
            world.step(config.FIXED_DT)
        boss, = world.enemies
        boss.x, boss.ground_y = player.x + 90, player.ground_y
        advance(world, 1.25)
        self.assertEqual(boss.state, "FIRE")
        process_menu_events(game, key_event(pico2d.SDLK_a), menu_screen=False)
        advance(world, 0.2)
        self.assertEqual(boss.state, "HIT")
        ammo = boss.ammo
        self.assertTrue(0 < ammo < 20)
        self.assertIsNone(boss.aim_line)
        self.assertTrue(boss.uses_melee_slots)

        player.invincible = False
        for _ in range(240):
            world.step(config.FIXED_DT)
            self.assertEqual(boss.ammo, ammo)
            if player.hp < player.max_hp:
                break
        self.assertEqual((boss.attack_kind, player.hp), ("punch", player.max_hp - 40))
        # Retreat to the opposite side. The old aim line must not be reused.
        player.x = boss.x + 300
        for _ in range(180):
            world.step(config.FIXED_DT)
            if boss.aim_line is not None:
                break
        self.assertIsNotNone(boss.aim_line)
        self.assertEqual((boss.facing, boss.ammo, boss.reserve_magazines), (1, ammo, 2))
        for _ in range(119):
            world.step(config.FIXED_DT)
            self.assertEqual(boss.ammo, ammo)
        world.step(config.FIXED_DT)
        self.assertEqual(boss.ammo, ammo - 1)

    def test_interrupted_reload_waits_for_distance_and_an_empty_boss_stays_in_melee(self):
        world, boss = arena(300)
        player = world.player
        player.invincible = True
        advance(world, 3.5)
        self.assertEqual((boss.state, boss.ammo, boss.reserve_magazines), ("RELOAD", 0, 2))
        progress = boss.reload_elapsed
        player.x = boss.x + 240
        boss.take_damage(10)
        advance(world, 1.5)
        self.assertIsNone(boss.aim_line)
        self.assertTrue(boss.uses_melee_slots)
        self.assertEqual((boss.ammo, boss.reserve_magazines, boss.reload_elapsed), (0, 2, progress))
        player.x = boss.x + 350
        advance(world, 9)
        self.assertEqual((boss.ammo, boss.reserve_magazines), (0, 0))
        player.x = boss.x - 400
        for _ in range(360):
            world.step(config.FIXED_DT)
            self.assertTrue(boss.uses_melee_slots)
            self.assertNotIn(boss.state, ("AIM", "FIRE", "RELOAD"))

    def test_strong_hit_interrupts_the_training_boss_before_the_first_shot(self):
        world = ManualSpawnWorld()
        punch_sound = world.on_final_boss_punch = Mock()
        world.training = True
        world.reset()
        tap(world.controls, "spawn_7")
        tap(world.controls, "training_target")
        world.step(config.FIXED_DT)
        boss = world.stage.target
        self.assertIsNotNone(boss.aim_line)
        tap(world.controls, "combat_q")
        advance(world, 0.3)
        self.assertEqual((boss.state, boss.hp, boss.ammo), ("HIT", 365, 20))
        punch_sound.assert_not_called()
        self.assertIsNone(boss.aim_line)
        for _ in range(240):
            world.step(config.FIXED_DT)
            if world.player.hp < world.player.max_hp:
                break
        self.assertEqual((world.player.hp, boss.ammo), (world.player.max_hp - 40, 20))
        punch_sound.assert_called_once_with()
        self.assertFalse(world.projectiles)

    def test_fifth_throw_frame_emits_one_knife_that_hits_falls_and_can_be_reused(self):
        for direction, stage_image in zip((1, -1), config.BOSS_STAGE_IMAGES):
            world, boss = arena(180 * direction, stage_image=stage_image)
            boss.ammo = boss.reserve_magazines = 0
            world.step(config.FIXED_DT)
            points = list(boss.throw_warning_points(world.stage.width))
            self.assertGreater(len(points), 1)
            self.assertLess(points[-1][1], points[0][1])
            advance(world, 1 - config.FIXED_DT, fps=120)
            self.assertFalse(world.projectiles)
            self.assertTrue(boss.has_knife)
            self.assertEqual(list(boss.throw_warning_points(world.stage.width)), points)
            world.step(config.FIXED_DT)
            knife, = world.projectiles
            self.assertIsInstance(knife, EnemyKnifeProjectile)
            self.assertEqual((boss.animation.frame, knife.facing, knife.image_name),
                             (4, direction, config.KNIFE_PROJECTILE_IMAGE))
            self.assertFalse(boss.has_knife)
            self.assertFalse(list(boss.throw_warning_points(world.stage.width)))
            self.assertIsNone(boss.take_projectile())
            with self.subTest(trajectory=direction):
                flight = copy(knife)
                for x, y in points:
                    self.assertAlmostEqual(flight.x, x)
                    self.assertAlmostEqual(flight.y, y)
                    flight.update(config.RESEARCHER_AIM_DOT_SPACING / flight.speed, None)
                self.assertTrue(flight.finished)
            advance(world, knife.straight_duration)
            self.assertEqual(world.player.hp, config.MAX_HP - 40)
            self.assertTrue(knife.falling)
            self.assertEqual(knife.height, knife.release_offset[1] * config.SPRITE_SCALE)
            advance(world, 0.5)
            item, = world.stage.drop_items
            self.assertTrue(item.grounded)
            self.assertEqual((item.kind, item.floor), ("combat_knife", boss.floor))
            if direction == 1:
                world.player.x, world.player.ground_y = item.x, item.ground_y
                tap(world.controls, "weapon_interact")
                world.step(config.FIXED_DT)
                self.assertEqual(world.player.weapon, "combat_knife")
                self.assertFalse(boss.has_knife)
            else:
                world.player.x = boss.x - 800 * direction
                for _ in range(720):
                    world.step(config.FIXED_DT)
                    if boss.has_knife:
                        break
                self.assertTrue(boss.has_knife)
                self.assertEqual(boss.death_drop_kinds, ("boss_rifle", "combat_knife"))
                rows = []
                for _ in range(4):
                    boss.start_attack()
                    rows.append(boss.animation.row)
                self.assertEqual(set(rows), {4, 5, 8, 9})
            self.assertNotIn(item, world.stage.drop_items)

    def test_sword_parry_returns_the_knife_through_the_boss_and_another_enemy(self):
        for direction in (-1, 1):
            with self.subTest(direction=direction):
                world, boss = arena(180 * direction)
                boss.ammo = boss.reserve_magazines = 0
                player = world.player
                player.equip_weapon("sword")
                world.controls.press("combat_s")
                world.step(config.FIXED_DT)
                advance(world, config.FINAL_BOSS_KNIFE_THROW_WARNING, fps=120)
                knife, = world.projectiles
                self.assertIs(knife.shooter, boss)
                self.assertEqual(knife.facing, direction)

                other = Enemy(boss.x - 150 * direction, ground_y=boss.ground_y)
                world.enemies.append(other)
                advance(world, 0.4, fps=120)
                self.assertTrue(knife.deflected)
                self.assertEqual(knife.facing, -direction)
                self.assertLess((knife.x - other.x) * direction, 0)
                self.assertEqual(player.hp, player.max_hp)
                self.assertEqual((boss.hp, other.hp), (boss.max_hp - 40, other.max_hp - 40))

                advance(world, 0.8, fps=120)
                self.assertNotIn(knife, world.projectiles)
                drop, = world.stage.drop_items
                self.assertEqual((drop.kind, drop.grounded), ("combat_knife", True))

    def test_melee_throw_draws_red_dots_until_interrupted(self):
        world, boss = arena(80)
        boss.ammo = boss.reserve_magazines = 0
        boss.melee_sequence = iter(("throw",))
        world.step(config.FIXED_DT)
        advance(world, 1 - config.FIXED_DT, fps=120)
        self.assertTrue(boss.preparing_knife_throw)
        self.assertFalse(world.projectiles)

        game = scene()
        game.world = world
        game.ui = Mock()
        game.assets = Mock(spec=Assets)
        game.assets.draw_throw_warning.side_effect = Assets.__new__(Assets).draw_throw_warning
        camera_x, camera_y = boss.x - 100, 25
        points = list(boss.throw_warning_points(world.stage.width))
        with patch.object(world.stage, "draw"), patch("pico2d.draw_circle") as dot:
            game.draw_world(camera_x, camera_y)
            first_x, first_y = points[0]
            dot.assert_any_call(first_x - camera_x, first_y - camera_y, config.RESEARCHER_AIM_DOT_RADIUS,
                                *config.RESEARCHER_AIM_COLOR, filled=True)
            boss.take_damage(10)
            dot.reset_mock()
            game.draw_world(camera_x, camera_y)
            dot.assert_not_called()
        world.step(config.FIXED_DT)
        self.assertTrue(boss.has_knife)
        self.assertFalse(world.projectiles)

    def test_b_summons_warn_for_a_full_second_before_throwing_on_every_nonboss_map(self):
        game = scene()
        game.world = world = ManualSpawnWorld()
        for index, image in enumerate(config.STAGE_IMAGES):
            if image in config.BOSS_STAGE_IMAGES:
                continue
            for digit in (pico2d.SDLK_1, pico2d.SDLK_KP_1):
                with self.subTest(stage=image, digit=digit):
                    world.reset(stage_index=index)
                    for key in (pico2d.SDLK_b, digit):
                        process_menu_events(game, key_event(key), key_event(key, down=False), menu_screen=False)
                        world.step(config.FIXED_DT)
                    boss, = world.enemies
                    boss.ammo = boss.reserve_magazines = 0
                    boss.x = boss.previous_x = world.player.x - 180
                    boss.ground_y = boss.previous_ground_y = world.player.ground_y
                    world.step(config.FIXED_DT)
                    path = list(boss.throw_warning_points(world.stage.width))
                    self.assertGreater(len(path), 1)
                    advance(world, 1 - config.FIXED_DT, fps=120)
                    self.assertFalse(world.projectiles)
                    self.assertEqual(list(boss.throw_warning_points(world.stage.width)), path)
                    world.step(config.FIXED_DT)
                    knife, = world.projectiles
                    self.assertIsInstance(knife, EnemyKnifeProjectile)
                    self.assertEqual((knife.x, knife.y), path[0])
                    self.assertFalse(list(boss.throw_warning_points(world.stage.width)))

    def test_unarmed_boss_stays_in_melee_even_with_a_knife_underfoot(self):
        world, boss = arena(90)
        world.player.invincible = True
        boss.ammo = boss.reserve_magazines = 0
        nearby_knife = DropItem("combat_knife", boss.x, boss.ground_y)
        world.stage.drop_items.append(nearby_knife)
        for _ in range(600):
            world.step(config.FIXED_DT)
            if not boss.has_knife:
                break
        self.assertFalse(boss.has_knife)
        self.assertEqual((boss.animation.row, boss.animation.frame), (9, 4))

        # Let the original throw finish, then observe complete unarmed attack cycles.
        advance(world, 0.4)
        rows = []
        for _ in range(1200):
            world.step(config.FIXED_DT)
            self.assertFalse(boss.has_knife)
            self.assertIn(nearby_knife, world.stage.drop_items)
            if boss.state == "ATTACK" and (not rows or rows[-1] != boss.animation.row):
                rows.append(boss.animation.row)
        self.assertEqual(set(rows), {4, 5, 10})
        self.assertGreaterEqual(rows.count(10), 2)

    def test_disarmed_boss_ignores_other_weapons_even_when_closer_than_a_knife(self):
        world, boss = arena(800)
        boss.has_knife = False
        boss.ammo = boss.reserve_magazines = 0
        other_weapons = [DropItem(kind, boss.x, boss.ground_y) for kind in config.WEAPON_NAMES
                         if kind != "combat_knife"]
        world.stage.drop_items.extend(other_weapons)
        world.step(config.FIXED_DT)
        self.assertEqual(world.stage.drop_items, other_weapons)
        self.assertIsNone(boss.navigation_target)
        self.assertFalse(boss.has_knife)

        knife = DropItem("combat_knife", boss.x + config.WEAPON_PICKUP_RANGE / 2, boss.ground_y)
        world.stage.drop_items.append(knife)
        world.step(config.FIXED_DT)
        self.assertTrue(boss.has_knife)
        self.assertEqual(world.stage.drop_items, other_weapons)
        self.assertFalse(boss.has_rifle_ammo)

    def test_distant_bosses_split_pursuit_and_recovery_until_player_returns(self):
        splits = set()
        for seed in range(6):
            world, first = arena(800)
            world.stage.route_rng.seed(seed)
            for i in range(3):
                world.enemies.append(FinalBoss(first.x + (i + 1) * 32, ground_y=first.ground_y))
            for boss in world.enemies:
                boss.has_knife = False
                boss.ammo = boss.reserve_magazines = 0
                world.stage.drop_items.append(DropItem("combat_knife", boss.x - 220, boss.ground_y))
            origins = [boss.x for boss in world.enemies]
            world.step(config.FIXED_DT)
            seekers = tuple(i for i, boss in enumerate(world.enemies) if boss.x < origins[i])
            pursuers = [boss for i, boss in enumerate(world.enemies) if i not in seekers]
            self.assertTrue(seekers and pursuers)
            splits.add(seekers)
            goals = [world.enemies[i].navigation_target for i in seekers]
            self.assertEqual(len(set(goals)), len(goals))
            for _ in range(12):
                world.step(config.FIXED_DT)
                for i in seekers:
                    self.assertLess(world.enemies[i].vx, 0)
                for boss in pursuers:
                    self.assertGreater(boss.vx, 0)
                    self.assertIsNone(boss.navigation_target)
            seeker = world.enemies[seekers[0]]
            world.player.x, world.player.ground_y = seeker.x + 100, seeker.ground_y
            world.step(config.FIXED_DT)
            self.assertIsNone(seeker.navigation_target)
            self.assertFalse(seeker.has_knife)
        self.assertGreater(len(splits), 1)

    def test_punch_sound_plays_once_during_the_swing_on_a_hit_or_miss(self):
        for gap in (85, 300):
            with self.subTest(gap=gap):
                world, boss = arena(gap)
                boss.ammo = boss.reserve_magazines = 0
                heard = []
                world.on_final_boss_punch = lambda: heard.append((boss.attack_kind, boss.animation.frame))
                for kind in ("punch", "kick", "stab", "throw"):
                    boss.start_attack()
                    self.assertEqual(boss.attack_kind, kind)
                    for _ in range(240):
                        world.step(config.FIXED_DT)
                        if boss.state != "ATTACK":
                            break
                    self.assertNotEqual(boss.state, "ATTACK")
                    self.assertEqual(heard, [("punch", 2)])
                    if kind == "punch":
                        self.assertEqual(world.player.max_hp - world.player.hp, 40 if gap == 85 else 0)

    def test_punch_interrupted_before_the_swing_is_silent(self):
        world, boss = arena(85)
        sound = world.on_final_boss_punch = Mock()
        boss.start_attack()
        world.step(config.FIXED_DT)
        self.assertEqual((boss.attack_kind, boss.animation.frame), ("punch", 0))
        boss.take_damage(1)
        advance(world, 0.4)
        sound.assert_not_called()

    def test_melee_hits_once_per_move_and_slam_matches_double_jump_apex(self):
        world, boss = arena(90)
        boss.ammo = boss.reserve_magazines = 0
        player = world.player
        for row, damage, speed in ((4, 40, 1.5), (5, 50, 1.5), (8, 30, 1.0)):
            boss.start_attack()
            self.assertEqual((boss.animation.row, boss.attack_damage), (row, damage))
            self.assertAlmostEqual(boss.animation.definitions["ATTACK"][1], 9.6 * boss.attack_speed * speed)
            self.assertAlmostEqual(boss.cooldown, boss.attack_interval / speed)
            boss.animation.update(4 / (boss.attack_fps * speed) - config.FIXED_DT)
            self.assertFalse(boss.try_hit(player))
            boss.animation.update(config.FIXED_DT + 1e-9)
            hp = player.hp
            self.assertTrue(boss.try_hit(player))
            self.assertFalse(boss.try_hit(player))
            self.assertEqual(player.hp, hp - damage)
        world, boss = arena(420)
        boss.ammo = boss.reserve_magazines = 0
        peak, active_rows = 0, set()
        for _ in range(240):
            world.step(config.FIXED_DT)
            if boss.state == "ATTACK":
                active_rows.add(boss.animation.row)
            peak = max(peak, boss.jump_height)
            if peak and boss.state == "IDLE":
                break
        self.assertEqual(active_rows, {10})
        self.assertAlmostEqual(peak, leap_height(), delta=0.1)
        self.assertEqual(world.player.hp, config.MAX_HP - 60)
