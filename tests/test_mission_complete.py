import unittest
from unittest.mock import Mock, patch

import pico2d
from sdl2 import SDL_BUTTON_RIGHT, SDL_Event, SDL_WINDOWEVENT, SDL_WINDOWEVENT_FOCUS_LOST, SDL_WINDOWEVENT_LEAVE

import config
from projectiles import RifleBullet
from tests.helpers import advance, tap
from tests.test_main_menu import mouse_event, process_menu_events
from tests.test_menu_return import click_event, key_event, scene


def defeat_all(world):
    for enemy in world.enemies:
        if enemy.alive:
            enemy.take_damage(enemy.hp)
    world.step(config.FIXED_DT)


class MissionCompleteTests(unittest.TestCase):
    def setUp(self):
        self.game = scene()
        self.world = self.game.world
        self.world.demo = True
        self.world.reset(stage_index=len(config.DEMO_STAGE_IMAGES) - 1)
        self.background = Mock()
        self.button = self.game.menu.return_to_title_button
        self.sheet = Mock(w=1536, h=104)
        self.game.assets = Mock(images={
            config.MISSION_COMPLETE_IMAGE: self.background,
            config.RETURN_TO_TITLE_IMAGE: self.sheet,
        })

    def events(self, *events):
        process_menu_events(self.game, *events, menu_screen=False)

    def finish_fade(self):
        self.game.update(1.0)
        self.assertFalse(self.world.mission_screen_visible)
        self.game.update(0)
        self.assertTrue(self.world.mission_screen_visible)

    def assert_button_frame(self, left):
        self.sheet.clip_draw.reset_mock()
        with patch("game.pico2d.clear_canvas"):
            self.game.draw(present=False)
        self.sheet.clip_draw.assert_called_once_with(left, 0, 384, 104, 640, 116, 384, 104)

    def test_waits_for_reinforcements_and_manual_summons_before_replacing_combat(self):
        world = self.world
        defeat_all(world)
        self.assertFalse(world.mission_complete)
        advance(world, 1)
        self.assertEqual(sum(g.alive for g in world.enemies), 3)
        tap(world.controls, "spawn_1")
        world.step(config.FIXED_DT)
        for guard in world.enemies:
            if guard.encounter_member and guard.alive:
                guard.take_damage(guard.hp)
        world.step(config.FIXED_DT)
        self.assertFalse(world.mission_complete)
        world.controls.press("right")
        world.enemies[-1].take_damage(world.enemies[-1].hp)
        self.game.update(1 / 60)
        self.assertTrue(world.mission_complete)
        self.assertFalse(world.cleared_stages)
        self.assertFalse(world.controls.held)
        self.assertEqual(world.mission_fade_remaining, 1.0)
        self.finish_fade()
        with patch("game.pico2d.clear_canvas"), patch.object(self.game, "draw_world") as draw_world:
            self.game.draw(present=False)
        draw_world.assert_not_called()
        self.background.draw.assert_called_once_with(640, 360, 1280, 720)

    def test_fade_covers_the_entire_hud_for_one_second_before_the_completion_screen(self):
        advance(self.world, 2)
        defeat_all(self.world)
        self.assertFalse(self.world.stage.arrow_sides)
        for dt, alpha in ((0, 0), (0.25, 64), (0.25, 128), (0.25, 191), (0.25, 255)):
            self.game.update(dt)
            self.assertFalse(self.world.mission_screen_visible)
            layers = Mock()
            with patch("game.pico2d.clear_canvas"), patch.object(self.game, "draw_world", layers.world), \
                    patch.object(self.game, "ui", layers.ui), patch("game.draw_black_overlay", layers.fade):
                self.game.draw(present=False)
            self.assertEqual([call[0] for call in layers.mock_calls],
                             ["world", "ui.draw", "ui.draw_hammer_charge", "fade"])
            layers.fade.assert_called_once_with(alpha)
            self.background.draw.assert_not_called()
            self.sheet.clip_draw.assert_not_called()
            self.events(mouse_event(pico2d.SDL_MOUSEMOTION, self.button.x, self.button.y), click_event(self.button))
            self.assertFalse(self.game._menu_requested)
            self.assertIsNone(self.game.menu.hovered_button)
        self.game.update(1 / 60)
        self.assert_button_frame(0)
        self.background.draw.assert_called_once()

    def test_last_enemy_falls_and_drops_settle_without_further_damage_during_fade(self):
        world = self.world
        advance(world, 2)
        player = world.player
        hp = player.hp
        world.spawn_projectile(RifleBullet(player.x + 180, player.ground_y, 92, -1))
        defeat_all(world)
        last = world.enemies[-1]
        drop = world.stage.drop_items[-1]
        self.assertEqual(last.state, "DYING")
        self.assertFalse(drop.grounded)
        advance(world, 0.5)
        self.assertGreater(last.animation.frame, 0)
        self.assertTrue(drop.grounded)
        self.assertAlmostEqual(world.mission_fade_remaining, 0.5)
        advance(world, 0.5)
        self.assertEqual(last.state, "DEAD")
        self.assertEqual(player.hp, hp)
        self.assertEqual(world.mission_fade_remaining, 0)
        self.assertFalse(world.mission_screen_visible)
        world.update(1 / 60)
        self.assertTrue(world.mission_screen_visible)

    def test_button_starts_dark_and_glows_only_while_hovered(self):
        advance(self.world, 2)
        defeat_all(self.world)
        self.finish_fade()
        button = self.button
        self.assert_button_frame(0)
        self.events(mouse_event(pico2d.SDL_MOUSEMOTION, button.x, button.y))
        self.assert_button_frame(384)
        self.events(mouse_event(pico2d.SDL_MOUSEMOTION, button.x + button.width / 2, button.y))
        self.assert_button_frame(0)
        for kind in (SDL_WINDOWEVENT_LEAVE, SDL_WINDOWEVENT_FOCUS_LOST):
            event = SDL_Event()
            event.type, event.window.event = SDL_WINDOWEVENT, kind
            self.events(mouse_event(pico2d.SDL_MOUSEMOTION, button.x, button.y), event)
            self.assert_button_frame(0)

    def test_only_left_click_on_the_visible_button_requests_the_title(self):
        button = self.button
        self.events(click_event(button))
        self.assertFalse(self.game._menu_requested)
        advance(self.world, 2)
        defeat_all(self.world)
        self.finish_fade()
        self.events(mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, button.x, button.y, SDL_BUTTON_RIGHT),
                    mouse_event(pico2d.SDL_MOUSEBUTTONUP, button.x, button.y),
                    mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, button.x, button.y + button.height))
        self.assertFalse(self.game._menu_requested)
        self.events(click_event(button), key_event(pico2d.SDLK_5))
        self.assertTrue(self.game._menu_requested)
        self.assertFalse(self.world.controls.pressed)

    def test_combat_freezes_and_f5_restarts_the_demo(self):
        world = self.world
        advance(world, 2)
        defeat_all(world)
        elapsed = world.elapsed
        self.events(key_event(pico2d.SDLK_3), key_event(pico2d.SDLK_RIGHT))
        self.game.update(0.5)
        self.assertEqual(world.elapsed, elapsed)
        self.assertFalse(world.controls.held)
        self.assertEqual(world.spawner.spawned_count, 6)
        self.events(mouse_event(pico2d.SDL_MOUSEMOTION, self.button.x, self.button.y), key_event(pico2d.SDLK_F5))
        self.game.update(0)
        self.assertFalse(world.mission_complete)
        self.assertIsNone(world.mission_fade_remaining)
        self.assertIsNone(self.game.menu.hovered_button)
        self.assertTrue(world.demo)
        self.assertEqual(world.stage_index, 0)

    def test_death_takes_priority_and_other_maps_do_not_show_the_demo_ending(self):
        world = self.world
        advance(world, 2)
        world.player.take_damage(world.player.hp)
        defeat_all(world)
        self.assertFalse(world.mission_complete)
        self.assertIsNone(world.mission_fade_remaining)
        world.reset()
        advance(world, 1)
        defeat_all(world)
        self.assertFalse(world.mission_complete)
        world.demo = False
        world.reset(stage_index=config.STAGE_IMAGES.index(config.BOSS_STAGE_IMAGES[0]))
        defeat_all(world)
        self.assertFalse(world.mission_complete)
        self.assertIsNone(world.mission_fade_remaining)
