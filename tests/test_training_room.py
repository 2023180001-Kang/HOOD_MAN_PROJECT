import unittest
from unittest.mock import Mock, patch

import pico2d
from sdl2 import SDL_BUTTON_RIGHT

import config
from ar_soldier import ARSoldier
from combat import AXE_THROW, MOVES, STRONG_MOVES
from enemy import Enemy
from enemy02 import Enemy02
from projectiles import PlayerPistolBullet, SteelClubProjectile
from shield_soldier import ShieldSoldier
from sword_enemy import SwordEnemy
from tests.helpers import advance, tap
from tests.test_main_menu import mouse_event, process_menu_events
from tests.test_menu_return import click_event, key_event, scene
from training_room import HAMMER_OPPONENT, OPPONENTS


class TrainingRoomTests(unittest.TestCase):
    def setUp(self):
        self.game = scene()
        self.world = self.game.world
        self.launch("controls")

    def launch(self, action):
        button = next(b for b in self.game.menu.main_buttons if b.action == action)
        with patch.object(self.game, "draw_main_menu"), patch.object(
            self.game, "handle_events", side_effect=lambda **kw: process_menu_events(self.game, click_event(button))
        ):
            self.game.show_main_menu()

    def press(self, key):
        tap(self.world.controls, key)
        self.world.update(config.FIXED_DT)

    def click_control(self, x, y):
        event = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, x, y)
        process_menu_events(self.game, event, menu_screen=False)

    def test_player_edits_preview_one_move_and_apply_only_the_selected_move(self):
        player = self.world.player
        jab, straight = MOVES["combat_a"], MOVES["combat_s"]
        self.click_control(340, 28)  # Jab +1, preview only.
        self.press("training_target")
        self.press("combat_a")
        advance(self.world, 0.15)
        self.assertEqual(self.world.stage.target.last_hit_damage, 11)
        self.click_control(173, 28)  # Next move: straight.
        self.click_control(340, 28)
        self.click_control(560, 28)
        self.assertEqual((player.damage_for(jab), player.damage_for(straight)), (11, 16))
        self.assertEqual(self.world.player_starting_damage, {straight: 16})
        self.launch("game_start")
        self.press("restart")
        self.assertEqual((self.world.player.damage_for(jab), self.world.player.damage_for(straight)), (10, 16))
        self.launch("controls")
        self.click_control(173, 28)
        self.click_control(432, 28)  # Reset this move to its default.
        self.click_control(560, 28)
        self.assertFalse(self.world.player_starting_damage)
        for _ in range(20):
            self.click_control(264, 28)
        self.assertEqual((self.world.player.damage_for(straight), self.world.player.damage_for(jab)), (1, 10))

    def test_weapon_shots_throws_and_strong_hits_use_their_own_edits(self):
        player = self.world.player
        player.equip_weapon("pistol")
        self.click_control(340, 28)
        self.press("training_target")
        self.press("combat_a")
        advance(self.world, 0.4)
        self.assertEqual(self.world.stage.target.last_hit_damage, 71)
        self.assertEqual(player.damage_for("ar_rifle"), config.PLAYER_RIFLE_DAMAGE)

        player.equip_weapon("axe")
        self.click_control(173, 28)  # Axe throw.
        self.click_control(264, 28)
        player.start_move(AXE_THROW, 1)
        player.animation.elapsed = 0.5
        self.assertEqual(player.take_projectile().damage, AXE_THROW.damage - 1)
        self.assertEqual(player.damage_for(MOVES["combat_s"]), MOVES["combat_s"].damage)
        player.cancel_combat()
        self.press("training_target")
        for _ in range(4):  # Unarmed A/S/D/F precede Q.
            self.click_control(173, 28)
        self.click_control(340, 28)
        self.press("combat_q")
        advance(self.world, 0.24)
        self.assertEqual(self.world.stage.target.last_hit_damage, 36)
        self.assertEqual(STRONG_MOVES["combat_q"].damage, 35)

    def test_applied_enemy_attack_survives_resummon_and_campaign_retry(self):
        self.press("spawn_7")
        self.press("training_target")
        self.click_control(974, 28)
        self.click_control(1193, 28)  # Apply rifle shot only.
        self.click_control(808, 28)
        self.click_control(900, 28)  # Preview punch only.
        self.assertEqual(self.world.stage.target.damage_for("punch"), 39)
        self.press("training_target")
        boss = self.world.stage.target
        self.assertEqual((boss.damage_for("shot"), boss.damage_for("punch")), (11, 40))
        advance(self.world, 1.07)
        self.assertEqual(self.world.player.last_hit_damage, 11)
        self.press("spawn_8")
        self.press("training_target")
        self.assertEqual(self.world.stage.target.attack_damage, config.SNIPER_DAMAGE)
        self.click_control(900, 28)
        self.click_control(1193, 28)
        advance(self.world, 2)
        self.assertEqual(self.world.player.last_hit_damage, config.SNIPER_DAMAGE - 1)
        self.launch("game_start")
        self.world.reset(stage_index=config.STAGE_IMAGES.index(config.BOSS_STAGE_IMAGES[-1]))
        self.world.retry_current_map()
        self.assertCountEqual([e.attack_damage for e in self.world.enemies], [11, 11, 89, 89])

    def test_demo_spawns_use_each_opponents_hp_and_each_edited_attack_without_apply(self):
        for number, opponent in OPPONENTS.items():
            self.press(f"spawn_{number}")
            self.press("training_target")
            self.world.stage.target.take_damage(number)
            self.click_control(1190, 410)  # HP +10.
            for index, _ in enumerate(opponent.attack_labels):
                self.click_control(974 if index % 2 == 0 else 900, 28)
                self.click_control(808, 28)  # Select the next attack.

        self.launch("demo_start")
        for stage, number, prefix in ((0, 1, None), (1, 2, None), (2, 3, None), (3, 4, None),
                                      (4, 6, None), (5, 7, None), (0, 5, "giant_spawn"), (0, 8, "sniper_spawn")):
            with self.subTest(opponent=number):
                self.world.select_stage(stage)
                if prefix:
                    self.press(prefix)
                self.press("spawn_2")
                opponent = OPPONENTS[number]
                for enemy in self.world.enemies[-2:]:
                    self.assertIs(type(enemy), opponent.enemy_type)
                    max_hp = opponent.enemy_type.max_hp + 10
                    self.assertEqual((enemy.hp, enemy.max_hp), (max_hp - number, max_hp))
                    for index, (attack, _) in enumerate(opponent.attack_labels):
                        delta = 1 if index % 2 == 0 else -1
                        self.assertEqual(enemy.damage_for(attack), enemy.base_damage_for(attack) + delta)

    def test_demo_retries_use_latest_edits_and_restore_independently_of_campaign(self):
        self.press("training_target")
        self.click_control(1190, 410)  # Apply 210 HP and 21 damage to the campaign.
        self.click_control(1190, 368)
        self.click_control(974, 28)
        self.click_control(1193, 28)
        self.click_control(1190, 410)  # Demo now uses 220 HP and 22 damage.
        self.click_control(974, 28)
        self.world.stage.target.take_damage(30)  # Practice combat is not a settings edit.
        self.launch("demo_start")
        for restart in (False, True):
            if restart:
                self.press("restart")
            self.world.retry_current_map()
            self.press("spawn_1")
            enemy, = self.world.enemies
            self.assertEqual((enemy.hp, enemy.max_hp), (220, 220))
            player = self.world.player
            enemy.x, enemy.ground_y, enemy.facing = player.x + 75, player.ground_y, -1
            old_hp = player.hp
            for _ in range(240):
                self.world.update(config.FIXED_DT)
                if player.hp < old_hp:
                    break
            self.assertEqual(old_hp - player.hp, 22)

        self.launch("controls")
        self.press("training_target")
        self.click_control(1100, 368)  # Restore default HP.
        self.click_control(1080, 28)  # Restore default damage.
        self.launch("demo_start")
        self.press("spawn_1")
        enemy, = self.world.enemies
        self.assertEqual((enemy.hp, enemy.max_hp, enemy.attack_damage), (200, 200, 20))
        self.launch("game_start")
        for enemy in self.world.enemies:
            self.assertEqual((enemy.hp, enemy.max_hp, enemy.attack_damage), (210, 210, 21))

    def test_back_arrow_requests_menu_only_on_left_click_in_training(self):
        back = self.game.menu.bag_back_button
        move = mouse_event(pico2d.SDL_MOUSEMOTION, back.x, back.y)
        right_click = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, back.x, back.y, SDL_BUTTON_RIGHT)
        outside = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, back.x + back.width, back.y)
        process_menu_events(self.game, move, right_click, menu_screen=False)
        self.assertIs(self.game.menu.hovered_button, back)
        process_menu_events(self.game, outside, menu_screen=False)
        self.assertIsNone(self.game.menu.hovered_button)
        self.assertFalse(self.game._menu_requested)
        self.world.controls.press("right")
        process_menu_events(self.game, click_event(back), key_event(pico2d.SDLK_a), menu_screen=False)
        self.assertTrue(self.game._menu_requested)
        self.assertFalse(self.world.controls.held or self.world.controls.pressed)
        self.launch("game_start")
        process_menu_events(self.game, click_event(back), menu_screen=False)
        self.assertFalse(self.game._menu_requested)

    def test_whole_floor_in_fixed_view_and_campaign_starts_separately(self):
        stage, player = self.world.stage, self.world.player
        self.assertEqual(stage.image_name, config.TRAINING_ROOM_IMAGE)
        self.assertEqual(stage.walkable.bounds, (0, 0, 1280, 300))
        for x in (-300, 1800):
            for y in (-100, 450):
                player.x, player.ground_y = x, y
                self.world.update(config.FIXED_DT)
                self.assertEqual(player.ground_y, 0 if y < 0 else 300)
                self.assertEqual(player.x, player.boundary_padding if x < 0 else 1280 - player.boundary_padding)
                self.assertEqual((self.world.camera.render_x, self.world.camera.render_y), (0, 0))
        for key in ("stage_exits", "cycle_spawn_enemy", "spawn_9"):
            self.press(key)
        self.assertFalse(stage.arrow_sides or stage.enemies)
        self.press("restart")
        self.assertTrue(self.world.training)
        self.assertEqual(len(self.world.stage.drop_items), 8)
        process_menu_events(self.game, key_event(), menu_screen=False)
        self.assertTrue(self.game._menu_requested)
        self.launch("game_start")
        self.press("training_target")
        self.assertFalse(self.world.training)
        self.assertEqual(len(self.world.enemies), 4)
        self.assertEqual(self.world.stage.image_name, config.STAGE_IMAGE)
        self.assertEqual(len(self.world.stages), len(config.STAGE_IMAGES))

    def test_table_items_are_visible_at_table_height_and_reachable_from_the_floor(self):
        items = list(self.world.stage.drop_items)
        self.assertEqual([item.kind for item in sorted(items, key=lambda item: item.x)],
                         ["steel_pipe", "combat_knife", "steel_club", "axe",
                          "pistol", "boss_rifle", "hammer", "sword"])
        for item in items:
            self.assertTrue(item.grounded)
            self.assertLess(376, item.surface_y)
            self.assertLess(item.surface_y, 399)
            self.world.player.x, self.world.player.ground_y = item.x, item.ground_y - 10
            self.assertIs(self.world.pickup_item, item)
            self.press("weapon_interact")
            self.assertEqual(self.world.player.weapon, item.kind)
            self.assertNotIn(item, self.world.stage.drop_items)
        self.assertEqual({item.kind: (item.x, item.surface_y) for item in self.world.stage.drop_items},
                         {item.kind: (item.x, item.surface_y) for item in items[:-1]})

    def test_g_returns_each_weapon_to_its_display_slot_and_can_pick_it_up_again(self):
        player = self.world.player
        for item in list(self.world.stage.drop_items):
            with self.subTest(kind=item.kind):
                player.x, player.ground_y = item.x + 35, item.ground_y - 10
                self.press("weapon_interact")
                self.assertEqual(player.weapon, item.kind)
                if item.kind in config.FIREARM_MAGAZINE_SIZES:
                    self.assertEqual(player.firearm_ammo, config.FIREARM_MAGAZINE_SIZES[item.kind])
                    self.press("combat_a")
                    self.world.controls.release("combat_a")
                    advance(self.world, 0.5)
                    self.press("combat_r")
                    advance(self.world, 1)
                    self.press("combat_a")
                    self.world.controls.release("combat_a")
                    advance(self.world, 0.5)
                self.press("weapon_interact")
                self.assertIsNone(player.weapon)
                returned = self.world.pickup_item
                self.assertIsNotNone(returned)
                self.assertEqual((returned.kind, returned.x, returned.ground_y, returned.surface_y),
                                 (item.kind, item.x, item.ground_y, item.surface_y))
                self.press("weapon_interact")
                self.assertEqual(player.weapon, item.kind)
                if item.kind in config.FIREARM_MAGAZINE_SIZES:
                    self.assertEqual(player.firearm_ammo, config.FIREARM_MAGAZINE_SIZES[item.kind] - 1)
                    self.assertTrue(player.can_reload_firearm)
                self.press("weapon_interact")
                self.assertEqual(len(self.world.stage.drop_items), 8)

    def test_practice_guns_can_reload_five_empty_magazines_without_spares(self):
        player = self.world.player
        for kind, size in (("pistol", 7), ("boss_rifle", 20)):
            with self.subTest(kind=kind):
                item = next(drop for drop in self.world.stage.drop_items if drop.kind == kind)
                item.reserve_magazines = 0
                player.x, player.ground_y = item.x, item.ground_y
                self.press("weapon_interact")
                shots = []
                self.world.on_projectile_fired = shots.append
                for magazine in range(1, 6):
                    self.assertEqual(player.firearm_ammo, size)
                    if kind == "pistol":
                        for _ in range(size):
                            self.press("combat_a")
                            self.world.controls.release("combat_a")
                            advance(self.world, 0.6)
                    else:
                        self.world.controls.press("combat_a")
                        advance(self.world, 2.2)
                        self.world.controls.release("combat_a")
                        self.assertEqual(player.state, "IDLE")
                        self.press("combat_r")
                    self.assertEqual(len(shots), magazine * size)
                    self.assertEqual((player.state, player.firearm_ammo), ("RELOAD", 0))
                    advance(self.world, 1)
                self.assertEqual(player.firearm_ammo, size)
                self.press("weapon_interact")

    def test_g_away_from_the_table_still_drops_the_weapon_onto_the_floor(self):
        for kind, x, y in (("steel_pipe", 200, 135), ("axe", 606, 135),
                           ("boss_rifle", 1120, config.TRAINING_TABLE_APPROACH_Y)):
            with self.subTest(kind=kind, x=x, y=y):
                self.press("restart")
                player = self.world.player
                item = next(drop for drop in self.world.stage.drop_items if drop.kind == kind)
                player.x, player.ground_y = item.x, item.ground_y
                self.press("weapon_interact")
                player.x, player.ground_y = x, y
                self.press("weapon_interact")
                dropped, = [drop for drop in self.world.stage.drop_items if drop.kind == item.kind]
                self.assertIsNone(player.weapon)
                self.assertEqual((dropped.x, dropped.support_height), (x, 0))
                self.assertFalse(dropped.grounded)
                advance(self.world, 1)
                self.assertTrue(dropped.grounded)
                self.press("weapon_interact")
                self.assertEqual(player.weapon, kind)

    def test_main_keyboard_and_keypad_plus_summon_one_nearby_thug(self):
        player = self.world.player
        for key, modifier, x, facing in ((pico2d.SDLK_EQUALS, 0, 300, 1),
                                         (pico2d.SDLK_EQUALS, pico2d.KMOD_SHIFT, 1200, 1),
                                         (pico2d.SDLK_KP_PLUS, 0, 70, -1),
                                         (pico2d.SDLK_PLUS, 0, 640, -1)):
            player.x, player.facing = x, facing
            event = key_event(key)
            event.key.keysym.mod = modifier
            process_menu_events(self.game, event, key_event(key, down=False), menu_screen=False)
            self.world.update(config.FIXED_DT)
            if key == pico2d.SDLK_EQUALS and not modifier:
                self.assertFalse(self.world.enemies)
                continue
            target, = self.world.enemies
            self.assertIsInstance(target, Enemy)
            self.assertEqual(target.sprite_image, config.ENEMY_IMAGE)
            self.assertAlmostEqual(abs(target.x - x), 92)
            self.assertEqual(target.ground_y, player.ground_y)
        position = target.x, target.y
        player.x = target.x - 350
        advance(self.world, 3)
        self.assertEqual((target.x, target.y, target.state), (*position, "IDLE"))
        self.assertEqual(player.hp, config.MAX_HP)

    def test_number_then_plus_summons_each_stationary_opponent_and_it_attacks_only_nearby(self):
        cases = {
            1: (config.ENEMY_IMAGE, 20, 200, 5),
            2: (config.SWORD_ENEMY_IMAGE, 30, 200, 6),
            3: (config.AXE_ENEMY_IMAGE, 40, 400, 5),
            4: (config.RESEARCHER_IMAGE, 40, 200, 6),
        }
        for number, (image, damage, hp, hit_row) in cases.items():
            with self.subTest(number=number):
                self.press("restart")
                player = self.world.player
                previous = self.world.stage.target
                prefix = "KP_" if number % 2 == 0 else ""
                key = getattr(pico2d, f"SDLK_{prefix}{number}")
                process_menu_events(self.game, key_event(key), key_event(key, down=False), menu_screen=False)
                self.world.update(config.FIXED_DT)
                self.assertIs(self.world.stage.target, previous)
                self.press("training_target")
                target, = self.world.enemies
                self.assertEqual((target.sprite_image, target.attack_damage, target.hp, target.max_hp),
                                 (image, damage, hp, hp))
                position = target.x, target.y
                player.x = target.x - 350
                advance(self.world, 3)
                self.assertEqual((target.x, target.y, target.state), (*position, "IDLE"))
                self.assertEqual(self.world.player.hp, config.MAX_HP)
                self.assertFalse(self.world.projectiles)
                player.x = target.x + 85
                player.ground_y = target.ground_y + 50
                advance(self.world, 1)
                self.assertEqual(player.hp, config.MAX_HP)
                player.ground_y = target.ground_y
                for _ in range(240):
                    self.world.step(config.FIXED_DT)
                    if player.hp < config.MAX_HP:
                        break
                self.assertEqual((player.hp, target.facing), (config.MAX_HP - damage, 1))
                self.assertEqual((target.x, target.y), position)
                number_hit, = self.world.damage_numbers
                self.assertTrue(number_hit.on_player)
                self.assertEqual((number_hit.damage, number_hit.x), (damage, player.x))
                player.x = target.x - 350
                bullet = PlayerPistolBullet(target.x, target.ground_y, 60, 1)
                self.world.projectiles.append(bullet)
                self.world.update_projectiles(0)
                self.assertEqual((self.world.damage_numbers[-1].damage, target.hp), (70, hp - 70))
                self.assertEqual((target.sprite_image, target.animation.row), (image, hit_row))
                target.take_damage(hp * 2)
                self.assertEqual((target.hp, target.last_hit_damage), (1, hp * 2))
                player.ground_y = target.ground_y - config.ATTACK_DEPTH_TOLERANCE - 1
                advance(self.world, 2)
                self.assertEqual(target.state, "IDLE")

    def test_practice_researcher_uses_melee_reach_and_separate_punch_damage(self):
        self.press("spawn_4")
        self.press("training_target")
        enemy = self.world.stage.target
        player = self.world.player
        enemy.ammo, enemy.reserve_magazines = 1, 0
        player.x = enemy.x - 180
        advance(self.world, 2)
        self.assertEqual((player.hp, enemy.state, enemy.animation.row), (player.max_hp - 40, "IDLE", 9))
        self.assertEqual((enemy.damage_for("shot"), enemy.damage_for("punch")), (40, 15))
        enemy.edit_attack("next")
        enemy.edit_attack(1)
        player.x = enemy.x - 85
        advance(self.world, 0.6)
        self.assertEqual((player.hp, enemy.damage_for("shot")), (player.max_hp - 40 - 16, 40))

    def test_sixth_opponent_is_a_hammer_fighter_and_survives_a_strong_hit_in_training(self):
        self.press("spawn_6")
        self.press("training_target")
        target = self.world.stage.target
        self.assertEqual((target.sprite_image, target.hp, target.max_hp), (config.HAMMER_ENEMY_IMAGE, 300, 300))
        target.hp = 2
        player = self.world.player
        player.x, player.ground_y, player.facing = target.x - 80, target.ground_y, 1
        self.press("combat_q")
        advance(self.world, 0.25)
        self.assertEqual((target.hp, target.last_hit_damage, target.state), (1, 35, "HIT"))

    def test_six_selects_the_hammer_and_plus_summons_it_on_both_keyboards(self):
        for digit, plus in ((pico2d.SDLK_6, pico2d.SDLK_EQUALS),
                            (pico2d.SDLK_KP_6, pico2d.SDLK_KP_PLUS)):
            with self.subTest(digit=digit):
                self.press("restart")
                self.press("training_target")
                self.world.controls.release("training_target")
                previous = self.world.stage.target
                process_menu_events(self.game, key_event(digit), key_event(digit, down=False), menu_screen=False)
                self.world.update(config.FIXED_DT)
                self.assertIs(self.world.stage.selected_opponent, HAMMER_OPPONENT)
                self.assertIs(self.world.stage.target, previous)

                event = key_event(plus)
                if plus == pico2d.SDLK_EQUALS:
                    event.key.keysym.mod = pico2d.KMOD_SHIFT
                process_menu_events(self.game, event, key_event(plus, down=False), menu_screen=False)
                self.world.update(config.FIXED_DT)
                target, = self.world.enemies
                self.assertIs(target.opponent, HAMMER_OPPONENT)
                assets = Mock()
                with patch("pico2d.draw_rectangle"):
                    self.game.ui.draw(assets, self.world)
                labels = [call.args[2] for call in assets.font.draw.call_args_list]
                self.assertIn("6  망치", labels)
                self.assertIn("소환된 적  ·  망치", labels)
                self.assertIn("공격력   휘두르기 50 / 대시 60", labels)

    def test_hitting_practice_axe_during_windup_cancels_the_throw(self):
        self.press("spawn_3")
        self.press("training_target")
        enemy = self.world.stage.target
        advance(self.world, 0.55)
        self.world.player.x = enemy.x - 350
        advance(self.world, 0.8)
        self.assertTrue(enemy.preparing_throw)
        enemy.take_strong_hit(STRONG_MOVES["combat_q"], 1)
        advance(self.world, 2)
        self.assertTrue(enemy.armed)
        self.assertFalse(self.world.projectiles)
        self.assertEqual(enemy.state, "IDLE")

    def test_practice_axe_throws_after_retreat_and_shows_unarmed_damage_until_recovery(self):
        self.press("spawn_3")
        self.press("training_target")
        enemy = self.world.stage.target
        player = self.world.player
        advance(self.world, 0.55)
        self.assertEqual(player.hp, config.MAX_HP - 40)
        player.x = enemy.x - 350
        advance(self.world, 1.2)
        self.assertFalse(enemy.armed)
        assets = Mock()
        with patch("pico2d.draw_rectangle"):
            self.game.ui.draw(assets, self.world)
        labels = [call.args[2] for call in assets.font.draw.call_args_list]
        self.assertIn("공격력   주먹 15 / 발차기 20", labels)
        advance(self.world, 0.4)
        self.assertEqual(player.hp, config.MAX_HP - 90)
        advance(self.world, 4)
        self.assertTrue(enemy.armed)
        self.assertEqual(enemy.sprite_image, config.AXE_ENEMY_IMAGE)
        self.assertFalse(any(item.axe_owner is enemy for item in self.world.stage.drop_items))

    def test_training_strong_attacks_can_repeat_after_each_move_finishes(self):
        player = self.world.player
        for action, move in STRONG_MOVES.items():
            for use in range(2):
                with self.subTest(action=action, use=use):
                    self.press(action)
                    self.assertIs(player.active_move, move)
                    if action == "combat_w":
                        advance(self.world, 0.5)
                        self.assertEqual(player.air_kick_phase, "WAIT")
                        self.press(action)
                    advance(self.world, 1)
                    self.assertIsNone(player.active_move)
                    self.assertEqual(player.strong_cooldowns[move.key], 0)

    def test_practice_parry_lasts_until_release_and_can_restart_immediately(self):
        player = self.world.player
        player.equip_weapon("sword")
        self.press("combat_s")
        advance(self.world, config.SWORD_PARRY_DURATION + 1)
        self.assertEqual(player.state, "SWORD_PARRY")
        self.world.controls.release("combat_s")
        self.world.update(config.FIXED_DT)
        self.assertEqual(player.state, "IDLE")
        self.press("combat_s")
        self.assertEqual(player.state, "SWORD_PARRY")
        player.equip_weapon(None)
        self.assertEqual(player.state, "IDLE")
        player.equip_weapon("sword")
        self.press("combat_s")
        self.assertEqual(player.state, "SWORD_PARRY")

    def test_practice_guard_and_exit_immunity_prevent_damage_and_damage_numbers(self):
        player = self.world.player
        player.hp = 2
        player.equip_weapon("shield_item")
        self.press("combat_s")
        self.press("spawn_4")
        self.press("training_target")
        advance(self.world, 2)
        self.assertEqual((player.hp, player.state), (2, "GUARD"))
        self.assertFalse(any(n.on_player for n in self.world.damage_numbers))
        advance(self.world, 3.5)
        self.assertEqual(player.state, "GUARD")
        self.press("combat_s")
        self.assertEqual(player.state, "IDLE")
        self.assertTrue(player.shield_exit_immune)
        self.assertFalse(player.take_damage(50))
        self.assertFalse(any(n.on_player for n in self.world.damage_numbers))
        self.press("combat_s")
        self.assertEqual(player.state, "GUARD")
        self.press("combat_s")
        advance(self.world, config.SHIELD_GUARD_EXIT_IMMUNITY)
        self.assertFalse(player.shield_exit_immune)
        self.assertTrue(player.take_damage(50))
        self.assertEqual(player.hp, 1)
        self.launch("game_start")
        self.assertTrue(self.world.player.take_damage(config.MAX_HP))
        self.assertEqual(self.world.player.state, "DYING")

    def test_selection_and_summon_follow_event_order_in_one_batch(self):
        for key in (pico2d.SDLK_2, pico2d.SDLK_PLUS, pico2d.SDLK_6, pico2d.SDLK_PLUS,
                    pico2d.SDLK_KP_5, pico2d.SDLK_KP_PLUS, pico2d.SDLK_2):
            process_menu_events(self.game, key_event(key), key_event(key, down=False), menu_screen=False)
        self.world.update(config.FIXED_DT)
        target, = self.world.enemies
        self.assertEqual(target.sprite_image, config.GIANT_ENEMY_IMAGE)
        self.press("training_target")
        self.assertEqual(self.world.stage.target.sprite_image, config.SWORD_ENEMY_IMAGE)
        self.press("restart")
        self.assertIsNone(self.world.stage.target)
        self.press("training_target")
        self.assertEqual(self.world.stage.target.sprite_image, config.ENEMY_IMAGE)

    def test_training_numbers_select_the_listed_sprite_before_plus_summons_one(self):
        roster = (
            ("쇠몽둥이", config.ENEMY_IMAGE), ("검병", config.SWORD_ENEMY_IMAGE),
            ("도끼", config.AXE_ENEMY_IMAGE), ("연구원", config.RESEARCHER_IMAGE),
            ("자이언트", config.GIANT_ENEMY_IMAGE), ("망치", config.HAMMER_ENEMY_IMAGE),
            ("최종 인간 병기", config.FINAL_BOSS_IMAGE), ("저격수", config.SNIPER_IMAGE),
        )
        for prefix, plus in (("", pico2d.SDLK_PLUS), ("KP_", pico2d.SDLK_KP_PLUS)):
            for number, (name, sprite) in enumerate(roster, 1):
                with self.subTest(keyboard=prefix, number=number):
                    previous = self.world.stage.target
                    digit = getattr(pico2d, f"SDLK_{prefix}{number}")
                    process_menu_events(self.game, key_event(digit), key_event(digit, down=False), menu_screen=False)
                    self.world.update(config.FIXED_DT)
                    self.assertEqual(self.world.stage.selected_opponent.name, name)
                    self.assertIs(self.world.stage.target, previous)
                    process_menu_events(self.game, key_event(plus), key_event(plus, down=False), menu_screen=False)
                    self.world.update(config.FIXED_DT)
                    target, = self.world.enemies
                    self.assertEqual(target.sprite_image, sprite)

    def test_nine_on_either_keyboard_leaves_the_training_selection_alone(self):
        self.press("spawn_2")
        for key in (pico2d.SDLK_9, pico2d.SDLK_KP_9):
            process_menu_events(self.game, key_event(key), key_event(key, down=False), menu_screen=False)
            self.world.update(config.FIXED_DT)
            self.assertIs(self.world.stage.selected_opponent, OPPONENTS[2])
            self.assertIsNone(self.world.stage.target)
        self.press("training_target")
        self.assertEqual(self.world.stage.target.sprite_image, config.SWORD_ENEMY_IMAGE)

    def test_repeated_melee_and_projectile_hits_show_full_damage_and_never_kill(self):
        self.press("training_target")
        target, = self.world.enemies
        position = target.x, target.y
        for move in [MOVES["combat_f"]] * 5 + [STRONG_MOVES["combat_e"]]:
            self.world.player.start_move(move, 1)
            self.world.player.animation.elapsed = min(move.active_frames) / move.fps
            self.world.update(config.FIXED_DT)
            self.assertEqual(self.world.damage_numbers[-1].damage, move.damage)
            self.assertEqual((target.state, target.sprite_image), ("HIT", config.ENEMY_IMAGE))
            advance(self.world, 0.8)
        for projectile, damage in ((PlayerPistolBullet, 70), (SteelClubProjectile, 50)):
            bullet = projectile(target.x, target.ground_y, 60, 1)
            self.world.projectiles.append(bullet)
            self.world.update_projectiles(0)
            self.assertEqual(self.world.damage_numbers[-1].damage, damage)
            self.assertEqual(target.state, "HIT")
        self.assertEqual((target.hp, target.x, target.y), (1, *position))
        self.assertTrue(target.alive)

    def test_held_w_hits_once_without_carrying_or_displacing_the_target(self):
        self.press("training_target")
        target, = self.world.enemies
        position = target.x, target.y
        self.press("combat_w")
        advance(self.world, 0.4)
        self.assertEqual([n.damage for n in self.world.damage_numbers], [STRONG_MOVES["combat_w"].damage])
        advance(self.world, 0.8)
        self.assertEqual(self.world.player.air_kick_phase, "WAIT")
        self.assertEqual((target.x, target.y, target.jump_height), (*position, 0))

    def test_training_guide_hp_and_damage_stay_visible_with_campaign_details_hidden(self):
        self.game.ui.details_visible = False
        assets = Mock()
        assets.images = {}  # Accessing the campaign HP texture would fail.
        self.press("training_target")
        self.world.projectiles.append(PlayerPistolBullet(self.world.enemies[0].x,
                                                        self.world.player.ground_y, 60, 1))
        self.world.update_projectiles(0)
        with patch("pico2d.draw_rectangle"):
            self.game.ui.draw_enemy_health(assets, self.world, 0, 0)
            self.game.ui.draw(assets, self.world)
        self.assertEqual(assets.damage_font.draw.call_args.args[2], "-70")
        texts = " ".join(call.args[2] for call in assets.font.draw.call_args_list)
        self.assertNotIn("쌍몽둥이", texts)
        for word in ("조작법 익히기", "1~8 선택", "2  검병", "5  자이언트", "6  망치", "7  최종 인간 병기", "8  저격수",
                     "이단 점프", "G", "+", "Esc", "왼손 잽", "주인공 HP  800 / 800",
                     "소환된 적  ·  쇠몽둥이", "공격력   20", "현재 HP  130", "최대 HP  200", "-10", "+10",
                     "HP 전체 복구", "적용", "시작 HP  800 / 800"):
            self.assertIn(word, texts)

    def test_left_hp_controls_are_independent_and_full_restore_works_without_a_target(self):
        def click(x, button=pico2d.SDL_BUTTON_LEFT):
            event = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, x, 465, button)
            process_menu_events(self.game, event, menu_screen=False)

        player = self.world.player
        click(400)
        self.assertEqual((player.hp, player.max_hp), (790, 800))
        click(480)
        click(480)
        self.assertEqual((player.hp, player.max_hp), (810, 820))
        assets = Mock()
        with patch("pico2d.draw_rectangle"):
            self.game.ui.draw(assets, self.world)
        self.assertIn("주인공 HP  810 / 820", [call.args[2] for call in assets.font.draw.call_args_list])
        player.hp = 6
        click(400)
        self.assertEqual(player.hp, 1)
        click(480)
        self.assertEqual(player.hp, 11)
        click(600, SDL_BUTTON_RIGHT)
        self.assertEqual(player.hp, 11)
        click(600)
        self.assertEqual((player.hp, player.max_hp), (830, 830))
        self.press("training_target")
        enemy = self.world.stage.target
        enemy.take_damage(50)
        click(400)
        self.assertEqual((enemy.hp, enemy.max_hp, player.hp), (150, 200, 820))
        click(600)
        self.assertEqual((enemy.hp, player.hp), (150, 830))
        self.assertFalse(self.world.damage_numbers)
        self.press("restart")
        self.assertEqual((self.world.player.hp, self.world.player.max_hp), (800, 800))
        click(480)
        self.assertEqual((self.world.player.hp, self.world.player.max_hp), (810, 810))
        self.launch("game_start")
        self.assertEqual((self.world.player.hp, self.world.player.max_hp), (800, 800))

    def test_apply_sets_current_and_max_campaign_hp_until_applied_again(self):
        def click(x, button=pico2d.SDL_BUTTON_LEFT):
            event = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, x, 465, button)
            process_menu_events(self.game, event, menu_screen=False)

        click(480)
        click(480)
        click(400)
        click(726, SDL_BUTTON_RIGHT)
        self.assertEqual((self.world.starting_hp, self.world.starting_max_hp), (800, 800))
        click(726)
        click(480)
        assets = Mock()
        with patch("pico2d.draw_rectangle"):
            self.game.ui.draw(assets, self.world)
        labels = [call.args[2] for call in assets.font.draw.call_args_list]
        self.assertIn("주인공 HP  820 / 830", labels)
        self.assertIn("시작 HP  810 / 820", labels)

        self.launch("game_start")
        player = self.world.player
        self.assertEqual((player.hp, player.max_hp), (810, 820))
        self.assertTrue(player.take_damage(20))
        self.world.select_stage(1)
        self.assertEqual((player.hp, player.max_hp), (790, 820))
        self.press("restart")
        self.assertEqual((self.world.player.hp, self.world.player.max_hp), (810, 820))

        self.launch("controls")
        click(726)
        self.launch("game_start")
        self.assertEqual((self.world.player.hp, self.world.player.max_hp), (800, 800))

    def test_applied_enemy_hp_follows_each_type_through_campaign_spawns_and_restart(self):
        plus = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, 1190, 410)
        apply = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, 1190, 368)
        expected = {kind: (kind.max_hp, kind.max_hp) for kind in (Enemy02, ARSoldier, ShieldSoldier)}
        for number in OPPONENTS:
            self.press(f"spawn_{number}")
            self.press("training_target")
            target = self.world.stage.target
            base = target.max_hp
            target.take_damage(number)
            self.press("spawn_2" if number == 1 else "spawn_1")  # Only the next summon changes.
            process_menu_events(self.game, *([plus] * number), apply, plus, menu_screen=False)
            expected[target.opponent.enemy_type] = (base + 9 * number, base + 10 * number)

        self.press("hammer_spawn")
        self.press("spawn_1")
        hammer = self.world.stage.target
        self.assertEqual((hammer.hp, hammer.max_hp), expected[hammer.opponent.enemy_type])

        self.launch("game_start")
        self.assertEqual((self.world.player.hp, self.world.player.max_hp), (800, 800))
        for index in range(6):
            self.world.select_stage(index * 2)
            advance(self.world, 1)
            initial_count = len(self.world.enemies)
            self.press("spawn_2")
            self.assertEqual(len(self.world.enemies), initial_count + 2)
            for enemy in self.world.enemies:
                self.assertEqual((enemy.hp, enemy.max_hp), expected[type(enemy)])

        self.press("cycle_spawn_enemy")  # Summon the first map's thug on the first boss map.
        self.press("spawn_1")
        thug = self.world.enemies[-1]
        self.assertEqual((thug.hp, thug.max_hp), expected[Enemy])
        self.press("sword_spawn")
        self.press("spawn_2")
        self.assertEqual([(e.hp, e.max_hp) for e in self.world.enemies[-2:]], [expected[SwordEnemy]] * 2)
        thug.take_damage(30)
        self.press("restart")
        self.press("spawn_1")
        fresh = self.world.enemies[-1]
        self.assertEqual((fresh.hp, fresh.max_hp), expected[Enemy])

    def test_enemy_hp_apply_is_explicit_and_restore_can_revert_the_campaign_setting(self):
        def click(x, y, button=pico2d.SDL_BUTTON_LEFT):
            event = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, x, y, button)
            process_menu_events(self.game, event, menu_screen=False)

        click(1190, 368)  # No summoned target.
        self.press("training_target")
        click(1100, 410)
        click(1190, 368, SDL_BUTTON_RIGHT)
        self.launch("game_start")
        self.press("spawn_1")
        self.assertEqual(self.world.enemies[0].hp, 200)

        self.launch("controls")
        self.press("training_target")
        click(1100, 410)
        self.world.stage.target.take_damage(25)
        click(1190, 368)
        click(1190, 410)
        assets = Mock()
        with patch("pico2d.draw_rectangle"):
            self.game.ui.draw(assets, self.world)
        labels = [call.args[2] for call in assets.font.draw.call_args_list]
        self.assertIn("적 시작 HP  165 / 190", labels)
        self.assertIn("현재 HP  175     최대 HP  200", labels)

        self.press("restart")
        self.press("training_target")
        target = self.world.stage.target
        self.assertEqual((target.hp, target.max_hp), (165, 190))
        click(1100, 368)
        click(1190, 368)
        self.launch("game_start")
        self.press("spawn_1")
        fresh = self.world.enemies[-1]
        self.assertEqual((fresh.hp, fresh.max_hp), (200, 200))

    def test_left_attack_values_follow_weapon_pickup_and_return(self):
        assets = Mock()
        player = self.world.player

        def attack_text():
            assets.font.draw.reset_mock()
            with patch("pico2d.draw_rectangle"):
                self.game.ui.draw(assets, self.world)
            return " ".join(call.args[2] for call in assets.font.draw.call_args_list
                            if call.args[0] < config.SCREEN_WIDTH / 2)

        self.assertIn("A  왼손 잽  10", attack_text())
        for item in list(self.world.stage.drop_items):
            with self.subTest(weapon=item.kind):
                player.x, player.ground_y = item.x, item.ground_y
                self.press("weapon_interact")
                text = attack_text()
                self.assertIn(f"주인공 공격력  ·  {config.WEAPON_NAMES[item.kind]}", text)
                if item.kind == "pistol":
                    self.assertIn(f"{config.PLAYER_PISTOL_DAMAGE} / 발", text)
                    self.assertIn("S 방향 고정", text)
                    self.assertIn("7 / 7 · 예비 탄창 무제한", text)
                elif item.kind == "boss_rifle":
                    self.assertIn("A 유지 연사  40 / 발", text)
                    self.assertIn("S 소총 던지기 (20)", text)
                    self.assertIn("20 / 20 · 예비 탄창 무제한", text)
                else:
                    for move in player.moves.values():
                        self.assertIn(f"{move.key.upper()}  {move.name}  {move.damage}", text)
                if item.kind == "axe":
                    self.assertIn("D 내려찍기  40", text)
                self.press("weapon_interact")
                self.assertIn("주인공 공격력  ·  맨손", attack_text())

    def test_incoming_damage_is_drawn_over_the_player_and_blocked_hits_show_no_number(self):
        player = self.world.player
        player.hp = 1
        player.invincible = True
        self.press("training_target")
        advance(self.world, 1)
        self.assertFalse(self.world.damage_numbers)
        player.invincible = False
        for _ in range(240):
            self.world.step(config.FIXED_DT)
            if self.world.damage_numbers:
                break
        assets = Mock()
        self.game.ui.draw_enemy_health(assets, self.world, 0, 0)
        x, y, label, color = assets.damage_font.draw.call_args.args
        self.assertEqual((label, color, player.hp), ("-20", (255, 143, 143), 1))
        self.assertLess(abs(x - player.x), 20)
        self.assertGreater(y, player.body.top)

    def test_restore_button_recovers_the_summoned_enemy_in_place(self):
        click = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, 1100, 368)
        process_menu_events(self.game, click, menu_screen=False)
        self.assertIsNone(self.world.stage.target)
        for number in OPPONENTS:
            with self.subTest(number=number):
                self.press(f"spawn_{number}")
                self.press("training_target")
                target, = self.world.enemies
                original_hp = target.max_hp
                adjust_x = 1190 if number % 2 else 1100
                process_menu_events(self.game, mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, adjust_x, 410),
                                    menu_screen=False)
                self.assertNotEqual(target.max_hp, original_hp)
                target.take_damage(original_hp * 2)
                self.press("spawn_2" if number == 1 else "spawn_1")
                process_menu_events(self.game, mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, 1100, 368, SDL_BUTTON_RIGHT),
                                    menu_screen=False)
                self.assertEqual(target.hp, 1)
                process_menu_events(self.game, click, click, menu_screen=False)
                self.assertEqual(self.world.enemies, [target])
                self.assertEqual((target.hp, target.max_hp), (original_hp, original_hp))

    def test_hp_buttons_adjust_only_the_displayed_target_and_never_kill(self):
        plus = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, 1190, 410)
        minus = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, 1100, 410)
        process_menu_events(self.game, plus, menu_screen=False)
        self.assertIsNone(self.world.stage.target)
        self.press("spawn_2")
        self.press("training_target")
        target = self.world.stage.target
        target.take_damage(30)
        self.press("spawn_4")
        process_menu_events(self.game, plus, plus, minus, menu_screen=False)
        self.assertEqual((target.hp, target.max_hp), (180, 210))
        for event in (mouse_event(pico2d.SDL_MOUSEMOTION, 1190, 410),
                      mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, 1190, 410, SDL_BUTTON_RIGHT),
                      mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, 1190, 450)):
            process_menu_events(self.game, event, menu_screen=False)
        self.assertEqual((target.hp, target.max_hp), (180, 210))
        assets = Mock()
        with patch("pico2d.draw_rectangle"):
            self.game.ui.draw(assets, self.world)
        texts = [call.args[2] for call in assets.font.draw.call_args_list]
        self.assertIn("소환된 적  ·  검병", texts)
        self.assertIn("공격력   베기 30   /   내려찍기 40", texts)
        self.assertIn("현재 HP  180     최대 HP  210", texts)
        process_menu_events(self.game, *([minus] * 25), menu_screen=False)
        self.assertEqual((target.hp, target.max_hp), (1, 1))
        projectile = SteelClubProjectile(target.x, target.ground_y, 60, 1)
        self.world.projectiles.append(projectile)
        self.world.update_projectiles(0)
        self.assertEqual((target.hp, self.world.damage_numbers[-1].damage), (1, 50))
        process_menu_events(self.game, plus, menu_screen=False)
        self.assertEqual((target.hp, target.max_hp), (11, 11))
        advance(self.world, 2)  # Let the piercing club fly past the summon point.
        self.press("training_target")
        target = self.world.stage.target
        self.assertEqual((target.opponent.name, target.hp, target.max_hp), ("연구원", 200, 200))
