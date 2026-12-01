import unittest
from unittest.mock import Mock, call, patch

import pico2d
from PIL import Image
from sdl2 import SDL_BUTTON_RIGHT

import config
from tests.helpers import advance
from tests.test_main_menu import mouse_event, process_menu_events
from tests.test_menu_return import click_event, key_event, scene


# Label centers on the supplied artwork and the map each label promises.
REGIONS = (
    ("WHO", 129, config.STAGE_IMAGE, config.FIRST_STAGE_INTRO),
    ("WHEN", 336, config.CITY_STAGE_IMAGES[0], config.DARK_CITY_INTRO),
    ("WHERE", 540, config.FACTORY_EXTERIOR_IMAGE, config.FACTORY_EXTERIOR_INTRO),
    ("WHAT", 745, config.FACTORY_INSIDE_IMAGES[0], config.FACTORY_INTERIOR_INTRO),
    ("HOW", 950, config.LAB_STAGE_IMAGES[0], config.LAB_INTRO),
    ("WHY", 1157, config.BOSS_STAGE_IMAGES[0], config.BOSS_INTRO),
)


class StageProgressTests(unittest.TestCase):
    def test_only_who_starts_open_and_p_temporarily_opens_the_other_five(self):
        game = scene()
        menu = game.menu
        p = pico2d.SDLK_p
        progress = click_event(menu.main_button("stage_progress"))
        assets = Mock()
        assets.images = {name: Mock(w=32, h=24) for name in
                         (*config.STAGE_STATUS_IMAGES.values(), "stage_status_locked.png",
                          "stage_status_complete.png", config.STAGE_PROGRESS_IMAGE, config.BAG_BUTTON_IMAGE)}
        process_menu_events(game, key_event(p), key_event(p, down=False), progress)
        for unlocked in (False, True, False):
            with self.subTest(unlocked=unlocked):
                self.assertEqual(menu.stages_unlocked, unlocked)
                for image in assets.images.values():
                    image.reset_mock()
                menu.draw(assets)
                for status, name in config.STAGE_STATUS_IMAGES.items():
                    panel_draws = [c for c in assets.images[name].draw.call_args_list if c.args[1] == 320]
                    expected = [call(x, 320) for label, x, _, _ in REGIONS
                                if status == ("in_progress" if unlocked or label == "WHO" else "locked")]
                    self.assertEqual(panel_draws, expected)
                for legend_text in ("stage_status_locked.png", "stage_status_complete.png"):
                    assets.images[legend_text].draw.assert_called_once()
                for label, x, _, _ in REGIONS:
                    click = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, x, 360)
                    self.assertEqual(process_menu_events(game, click), unlocked or label == "WHO")
                process_menu_events(game, key_event(p), key_event(p, repeat=True), key_event(p, down=False))
        self.assertFalse(game.world.controls.held or game.world.controls.pressed)
        self.assertFalse(game.world.player.invincible)

    def test_clearing_both_maps_checks_each_region_and_opens_its_successor(self):
        game = scene()
        world, menu = game.world, game.menu
        menu.screen = "stage_progress"
        for first, (_, x, _, _) in zip(config.STAGE_PROGRESS_PANELS, REGIONS):
            self.assertEqual(menu.region_status(first), "in_progress")
            self.assertTrue(menu.click(x, 360))
            for index in (first, first + 1):
                world.select_stage(index)
                advance(world, 1)
                advance(world, sum(world.stage.reinforcement_schedule))
                for enemy in world.enemies[:-1]:
                    enemy.take_damage(enemy.max_hp * 2)
                world.step(config.FIXED_DT)
                self.assertEqual(menu.region_status(first), "in_progress")
                self.assertNotIn(index, world.cleared_stages)
                world.enemies[-1].take_damage(world.enemies[-1].max_hp * 2)
                world.step(config.FIXED_DT)
                self.assertIn(index, world.cleared_stages)
                if index == first and first + 2 in config.STAGE_PROGRESS_PANELS:
                    self.assertEqual(menu.region_status(first + 2), "locked")
            self.assertEqual(menu.region_status(first), "complete")
            self.assertTrue(menu.click(x, 360))
            world.controls.press("restart")
            world.update(config.FIXED_DT)
            world.controls.release("restart")
            self.assertEqual(menu.region_status(first), "complete")
        self.assertEqual(world.cleared_stages, set(range(12)))

    def test_shortcuts_do_not_award_clears_and_relocking_preserves_earned_access(self):
        game = scene()
        world, menu = game.world, game.menu
        world.controls.press("stage_exits")
        world.step(config.FIXED_DT)
        self.assertEqual(world.stage.arrow_sides, ())
        self.assertFalse(world.cleared_stages)
        for index in (1, 0):
            world.select_stage(index)
            advance(world, 2.5)
            for enemy in world.enemies:
                enemy.take_damage(enemy.hp)
            world.step(config.FIXED_DT)
            if index == 1:
                self.assertEqual(menu.region_status(2), "locked")
        menu.screen = "stage_progress"
        for expected in (["complete"] + ["in_progress"] * 5,
                         ["complete", "in_progress"] + ["locked"] * 4):
            process_menu_events(game, key_event(pico2d.SDLK_p), key_event(pico2d.SDLK_p, down=False))
            self.assertEqual([menu.region_status(i) for i in config.STAGE_PROGRESS_PANELS], expected)
        self.assertEqual(world.cleared_stages, {0, 1})

    def test_each_panel_starts_a_fresh_campaign_directly_in_its_region(self):
        game = scene()
        game.menu.equipped_weapon = "sword"
        for label, x, image, art in REGIONS:
            with self.subTest(region=label):
                events = [click_event(game.menu.main_button("stage_progress"))]
                if not game.menu.stages_unlocked:
                    events.extend([key_event(pico2d.SDLK_p), key_event(pico2d.SDLK_p, down=False)])
                events.append(mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, x, 360))

                def choose_region(*, menu_screen):
                    self.assertTrue(process_menu_events(game, *events, menu_screen=menu_screen))
                    return True

                with patch.object(game, "draw_main_menu"), patch.object(game, "handle_events", choose_region):
                    game.show_main_menu()
                world = game.world
                self.assertEqual((world.stage.image_name, world.player.weapon), (image, "sword"))
                self.assertEqual(game.intro_elapsed, 0.0)
                self.assertEqual(len(world.enemies), 4)
                self.assertTrue(all(not stage.encounter_started for stage in world.stages if stage is not world.stage))
                self.assert_panel_intro(game, art)
        process_menu_events(game, key_event(pico2d.SDLK_p), menu_screen=False)
        world.step(config.FIXED_DT)
        self.assertTrue(world.player.invincible)
        world.controls.press("restart")
        world.update(config.FIXED_DT)
        self.assertEqual(world.stage_index, 0)

    def assert_panel_intro(self, game, art):
        background = Mock()
        with Image.open(config.ROOT / art.title) as sheet:
            title = Mock(w=sheet.width, h=sheet.height)
        game.assets = Mock(images={art.background: background, art.title: title})
        with patch("game.pico2d.clear_canvas"), patch("game.draw_black_overlay") as overlay:
            for frame in range(8):
                game.draw(present=False)
                column, row = frame % 4, frame // 4
                left, right = column * title.w // 4, (column + 1) * title.w // 4
                top, bottom = row * title.h // 2, (row + 1) * title.h // 2
                title.clip_draw.assert_called_with(left, title.h - bottom, right - left, bottom - top,
                                                   640, 360 + art.title_offset_y)
                background.draw.assert_called_with(640, 360, 1280, 720)
                game.update(2.5 / 8)
            game.draw(present=False)
            overlay.assert_not_called()
            process_menu_events(game, key_event(pico2d.SDLK_SPACE), menu_screen=False)
            game.update(1)
            game.draw(present=False)
            overlay.assert_called_once_with(128)
            game.update(1)
            game.draw(present=False)
            overlay.assert_called_with(255)
        self.assertEqual(game.world.elapsed, 0)
        game.update(config.FIXED_DT)
        self.assertIsNone(game.intro_elapsed)
        self.assertAlmostEqual(game.world.elapsed, config.FIXED_DT)
        self.assertEqual(game.world.player.jump_count, 0)

    def test_gaps_wrong_mouse_button_relock_and_back_cannot_launch_a_region(self):
        game = scene()
        menu = game.menu
        p = pico2d.SDLK_p
        progress = click_event(menu.main_button("stage_progress"))
        back = click_event(menu.bag_back_button)
        city = mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, 336, 360)
        self.assertFalse(process_menu_events(game, progress, key_event(p), key_event(p, down=False)))
        for x, y in ((230, 360), (336, 410), (336, 285)):
            self.assertFalse(process_menu_events(game, mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, x, y)))
        self.assertFalse(process_menu_events(game, mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, 336, 360, SDL_BUTTON_RIGHT)))
        self.assertFalse(process_menu_events(game, city, key_event(p), key_event(p, down=False), city))
        self.assertFalse(process_menu_events(game, key_event(p), key_event(p, down=False), city, back))
        self.assertTrue(process_menu_events(game, click_event(menu.main_button("game_start"))))
        self.assertEqual((menu.launch_action, menu.launch_stage), ("game_start", 0))


class StageClearHealthTests(unittest.TestCase):
    def clear_current_map(self, world):
        world.player.invincible = True
        if not world.stage.encounter_started:
            advance(world, config.STAGE_ENCOUNTER_DELAY)
        self.assertEqual(len(world.enemies), config.STAGE_ENCOUNTER_SIZE)
        advance(world, sum(world.stage.reinforcement_schedule))
        self.assertEqual(len(world.enemies), world.stage.defeats_required)
        for enemy in world.enemies:
            enemy.take_damage(enemy.max_hp * 2)  # Also lethal to a guarding shield soldier.
        world.step(config.FIXED_DT)
        self.assertIn(world.stage_index, world.cleared_stages)

    def take_arrow(self, world, direction=1):
        world.player.x = (world.stage.width - config.STAGE_EXIT_MARGIN
                          if direction > 0 else config.STAGE_EXIT_MARGIN)
        world.player.vx = direction * config.WALK_SPEED
        self.assertTrue(world.try_stage_transition())

    def test_each_cleared_region_heals_on_arrival_with_current_max_hp(self):
        game = scene()
        world = game.world
        for first in list(config.STAGE_PROGRESS_PANELS)[:-1]:
            with self.subTest(first=first):
                world.reset(stage_index=first)
                player = world.player
                player.hp, player.max_hp = 73, 725
                player.equip_weapon("pistol")
                player.pistol_ammo = 3
                self.clear_current_map(world)
                if world.stage.factory_gate is not None:
                    advance(world, config.FACTORY_GATE_DURATION + config.FIXED_DT, fps=120)
                    player.x, player.ground_y = world.stage.factory_doorway(player.x)
                    self.assertTrue(world.try_stage_transition())
                    world.update(config.FACTORY_FADE_DURATION)
                    world.update(0)
                else:
                    self.take_arrow(world)
                self.assertEqual((world.stage_index, player.hp), (first + 1, 73))
                self.clear_current_map(world)
                self.take_arrow(world)
                self.assertEqual(world.stage_loading_remaining, 1.0)
                loading_image = Mock()
                game.assets = Mock(images={config.STAGE_LOADING_IMAGE: loading_image})
                with patch("game.pico2d.clear_canvas"):
                    game.draw(present=False)
                loading_image.draw.assert_called_once_with(640, 360, 1280, 720)
                game.update(world.stage_loading_remaining - 0.25)
                self.assertEqual((world.stage_index, player.hp), (first + 1, 73))
                game.update(0.25)
                self.assertEqual((world.stage_index, player.hp, game.ui.damage_hp), (first + 2, 725, 725))
                self.assertEqual((player.weapon, player.pistol_ammo), ("pistol", 3))

    def test_revisits_and_shortcuts_after_restart_do_not_grant_a_clear_heal(self):
        world = scene().world
        self.clear_current_map(world)
        self.take_arrow(world)
        self.clear_current_map(world)
        self.take_arrow(world)
        world.update(config.STAGE_LOADING_DURATION)

        world.player.hp = 65
        world.controls.press("stage_exits")
        world.step(config.FIXED_DT)
        self.take_arrow(world, -1)
        world.update(config.STAGE_LOADING_DURATION)
        self.assertEqual((world.stage_index, world.player.hp), (1, 65))
        self.take_arrow(world)
        world.update(config.STAGE_LOADING_DURATION)
        self.assertEqual((world.stage_index, world.player.hp), (2, 65))

        world.reset()
        world.player.hp = 35
        world.controls.press("stage_exits")
        world.step(config.FIXED_DT)
        self.assertIsNone(world.stage.destination(1))
        world.select_stage(1)
        self.clear_current_map(world)
        self.take_arrow(world)
        world.update(config.STAGE_LOADING_DURATION)
        self.assertEqual((world.stage_index, world.player.hp), (2, 35))
