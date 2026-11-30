import hashlib
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

from PIL import Image
import pico2d

import config
from assets import Assets
from game import Game
from main_menu import MainMenu
from player import Player
from tests.test_bag_drag import slot_center
from tests.test_main_menu import mouse_event, process_menu_events
from ui import UI
from world import World


class PistolEquipmentTests(unittest.TestCase):
    def bag(self):
        menu = MainMenu()
        button = menu.main_buttons[-1]
        menu.press_pointer(button.x, button.y)
        return menu

    def equip(self, menu):
        slot = next(index for index, item in enumerate(menu.bag_items) if item[0] == "pistol")
        menu.press_pointer(*slot_center(slot))
        menu.release_pointer(config.BAG_PLAYER_X, config.BAG_PLAYER_FEET_Y + 100)

    def test_previous_sheet_is_archived_and_all_96_new_clips_match_the_source(self):
        path = config.ROOT / config.PLAYER_PISTOL_IMAGE
        archived = config.ROOT / "before_sheets" / "HoodMan_Pistol_Gait_Headfix_2048x2560.png"
        self.assertFalse((config.ROOT / archived.name).exists())
        self.assertEqual(hashlib.sha256(archived.read_bytes()).hexdigest(),
                         "f5fdf89acb334e49b5f75718a9132a1e80746a07dae79dd205dbd8bc179a93c4")
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "5a7272340a7799db39dc00d50658313f22cfa9d5b3944a8360a94f49344a0c9b")
        with (config.ROOT / "assets" / "frames.json").open(encoding="utf-8") as file:
            rows = json.load(file)[config.PLAYER_PISTOL_IMAGE]
        with Image.open(path) as image:
            self.assertEqual((image.size, image.mode), ((2048, 3072), "RGBA"))
            self.assertEqual(len(rows), 12)
            for row, frames in enumerate(rows):
                self.assertEqual(len(frames), 8)
                for col, tile in enumerate(frames):
                    box = image.crop((col * 256, row * 256, (col + 1) * 256,
                                      (row + 1) * 256)).getbbox()
                    left, top, right, bottom = box
                    self.assertEqual(tile["clip"], [col * 256 + left,
                                                   image.height - row * 256 - bottom,
                                                   right - left, bottom - top])
                    self.assertEqual(tile["offset_x"], (left + right) / 2 - 128)

    def test_combat_sounds_are_not_loaded_by_default(self):
        with patch("assets.pico2d.load_image"), patch("assets.pico2d.load_font", return_value=None), \
                patch("assets.backend.audio_on", True), patch("assets.pico2d.load_wav") as load_wav, \
                patch("assets.backend.Mix_PlayChannel") as play:
            assets = Assets()
            assets.play_sword_swing()
            load_wav.assert_not_called()
            play.assert_not_called()
            assets.release()

    def test_pistol_texture_and_enabled_combat_sounds_are_shared_and_loaded_once(self):
        sounds = {
            "pistol_shot": config.PISTOL_SHOT_SOUND,
            "pistol_reload": config.PISTOL_RELOAD_SOUND,
            "sword_bullet_parry": config.SWORD_BULLET_PARRY_SOUND,
            "sword_swing": config.SWORD_SWING_SOUND,
            "rifle_shot": config.RIFLE_SHOT_SOUND,
            "rifle_reload": config.RIFLE_RELOAD_SOUND,
            "steel_pipe_swing": config.STEEL_PIPE_SWING_SOUND,
            "steel_club_swing": config.STEEL_CLUB_SWING_SOUND,
            "final_boss_punch": config.FINAL_BOSS_PUNCH_SOUND,
        }
        samples = {str(config.ROOT / name): Mock() for name in sounds.values()}
        with patch("assets.pico2d.load_image", side_effect=lambda path: Mock()) as load, \
                patch("assets.pico2d.load_font", return_value=None), \
                patch.object(config, "SOUND_EFFECTS_ENABLED", True), \
                patch("assets.backend.audio_on", True), \
                patch("assets.pico2d.load_wav", side_effect=samples.__getitem__) as load_wav:
            assets = Assets()
        self.assertIn(config.PLAYER_PISTOL_IMAGE, assets.images)
        self.assertEqual([call.args[0] for call in load.call_args_list].count(
            str(config.ROOT / config.PLAYER_PISTOL_IMAGE)), 1)
        self.assertCountEqual(load_wav.call_args_list, [call(path) for path in samples])
        for attr, name in sounds.items():
            self.assertIs(getattr(assets, attr), samples[str(config.ROOT / name)])
        assets.release()
        for attr in sounds:
            self.assertIsNone(getattr(assets, attr))

    def test_pistol_pose_rows_and_return_to_base_equipment(self):
        player = Player()
        player.equip_weapon("pistol")
        for state, row in (("IDLE", 1), ("WALK", 2), ("RUN", 3), ("JUMP", 4),
                           ("SHOOT", 5), ("RELOAD", 6), ("HIT", 7),
                           ("DYING", 8), ("DEAD", 8)):
            player.animation.set_state(state)
            self.assertEqual((player.sprite_image, player.sprite_row),
                             (config.PLAYER_PISTOL_IMAGE, row))
        player.equip_weapon(None)
        player.animation.set_state("IDLE")
        self.assertEqual(player.sprite_image, config.PLAYER_IMAGE)
        self.assertEqual(player.animation.definitions["HIT"], config.PLAYER_ANIMATIONS["HIT"])

    def test_pistol_drop_equips_preview_without_removing_or_reordering_items(self):
        menu = self.bag()
        original = menu.bag_items[:]
        self.equip(menu)
        self.assertEqual(menu.equipped_weapon, "pistol")
        self.assertEqual(menu.bag_items, original)
        self.assertIsNone(menu.dragged_slot)
        assets = SimpleNamespace(draw_sprite=Mock())
        menu.draw_bag_player(assets)
        assets.draw_sprite.assert_called_once_with(
            config.PLAYER_PISTOL_IMAGE, 1, 0, 640, 320, scale=1.7)
        menu.update(1 / 7)
        menu.draw_bag_player(assets)
        self.assertEqual(assets.draw_sprite.call_args.args[:3],
                         (config.PLAYER_PISTOL_IMAGE, 1, 1))

    def test_pistol_equips_from_its_rearranged_slot_and_survives_reopening(self):
        menu = self.bag()
        menu.press_pointer(*slot_center(3))
        menu.release_pointer(*slot_center(0))
        self.equip(menu)
        menu.show_main()
        button = menu.main_buttons[-1]
        menu.press_pointer(button.x, button.y)
        self.assertEqual(menu.equipped_weapon, "pistol")
        self.assertEqual(menu.bag_items[0][0], "pistol")
        self.assertEqual(menu.bag_player_animation.frame, 0)

    def test_outside_drops_and_cancelled_pistol_drags_do_not_equip(self):
        menu = self.bag()
        for point in ((0, 0), (640, 300), (800, 420)):
            menu.press_pointer(*slot_center(3))
            menu.release_pointer(*point)
            self.assertIsNone(menu.equipped_weapon)
        menu.press_pointer(*slot_center(3))
        menu.move_pointer(640, 420)
        menu.cancel_drag()
        menu.release_pointer(640, 420)
        self.assertIsNone(menu.equipped_weapon)

    def test_sdl_drop_then_start_applies_loadout_without_updating_the_waiting_world(self):
        game = Game.__new__(Game)
        game.menu, game.world, game.ui = self.bag(), World(), UI()
        game.running, game._menu_requested, game._escape_held = True, False, False
        player = game.world.player
        process_menu_events(
            game, mouse_event(pico2d.SDL_MOUSEBUTTONDOWN, *slot_center(3)),
            mouse_event(pico2d.SDL_MOUSEMOTION, 640, 420),
            mouse_event(pico2d.SDL_MOUSEBUTTONUP, 640, 420),
        )
        self.assertIs(game.world.player, player)
        self.assertIsNone(player.weapon)
        self.assertEqual(game.world.elapsed, 0)
        with patch.object(game, "draw_main_menu"), \
                patch.object(game, "handle_events", return_value=True):
            game.show_main_menu()
        self.assertIsNot(game.world.player, player)
        self.assertEqual((game.world.player.weapon, game.world.player.state), ("pistol", "IDLE"))
        self.assertEqual(game.world.player.sprite_image, config.PLAYER_PISTOL_IMAGE)
        self.assertFalse(game.world.controls.held)
        self.assertFalse(game.world.controls.pressed)

    def test_restart_restores_selected_loadout_and_g_drops_a_collectible_pistol(self):
        world = World()
        world.starting_weapon = "pistol"
        world.reset()
        world.stage.drop_items.clear()
        self.assertTrue(world.interact_weapon())
        self.assertIsNone(world.player.weapon)
        self.assertEqual([item.kind for item in world.stage.drop_items], ["pistol"])
        self.assertEqual(world.stage.drop_items[0].pistol_ammo, 7)
        world.reset()
        self.assertEqual(world.player.weapon, "pistol")
        item = world.stage.drop_items[0]
        world.player.x, world.player.ground_y = item.x, item.ground_y
        self.assertTrue(world.interact_weapon())
        self.assertEqual(world.player.weapon, item.kind)
        self.assertEqual(len(world.stage.drop_items), 15)
        self.assertEqual(world.stage.drop_items[-1].kind, "pistol")
        world.reset()
        self.assertEqual(world.player.weapon, "pistol")
        self.assertEqual(len(world.stage.drop_items), 15)


if __name__ == "__main__":
    unittest.main()
