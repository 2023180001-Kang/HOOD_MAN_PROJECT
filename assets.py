"""Load shared pico2d resources once, independent of the working directory."""

import ctypes
import json
import os
from math import atan2, cos, hypot, radians, sin, tau
from pathlib import Path

import pico2d
from pico2d import pico2d as backend
from sdl2 import SDL_BLENDMODE_BLEND, SDL_GetRenderDrawBlendMode, SDL_SetRenderDrawBlendMode

import config
from final_boss import FinalBoss
from player import Player
from projectiles import (PlayerPistolBullet, PlayerRifleBullet, ResearcherBullet, RifleBullet,
                         SniperBullet, ThrownWeaponProjectile)
from researcher import Researcher


def _load_sound(filename):
    if config.SOUND_EFFECTS_ENABLED and backend.audio_on:
        return pico2d.load_wav(str(config.ROOT / filename))
    return None


def draw_translucent_rectangle(left, bottom, right, top, color):
    previous_mode = ctypes.c_int()
    SDL_GetRenderDrawBlendMode(backend.renderer, ctypes.byref(previous_mode))
    SDL_SetRenderDrawBlendMode(backend.renderer, SDL_BLENDMODE_BLEND)
    try:
        pico2d.draw_rectangle(left, bottom, right, top, *color, filled=True)
    finally:
        SDL_SetRenderDrawBlendMode(backend.renderer, previous_mode.value)


class Assets:
    def __init__(self):
        door_images = {config.DOOR_IMAGES[kind] for stage in config.STAGE_IMAGES
                       for kind, _ in config.STAGE_DOOR_SPECS.get(stage, ())}
        item_images = {image for _, image, _ in config.BAG_ITEM_SPECS}
        item_images.update(sprite.image for sprite in config.STATIC_DROP_SPRITES.values())
        self.images = {
            name: pico2d.load_image(str(config.ROOT / name))
            for name in (config.MAIN_MENU_IMAGE, config.STAGE_PROGRESS_IMAGE,
                         config.MISSION_COMPLETE_IMAGE, config.RETURN_TO_TITLE_IMAGE,
                         *(image for art in config.STAGE_PROGRESS_INTROS.values()
                           for image in (art.background, art.title)),
                         config.DEATH_TITLE_IMAGE, config.DEATH_BUTTONS_IMAGE,
                         *config.STAGE_STATUS_IMAGES.values(),
                         *(label for _, label, _ in config.STAGE_PROGRESS_LEGEND),
                         config.STAGE_LOADING_IMAGE, config.FACTORY_GATE_IMAGE, config.TRAINING_ROOM_IMAGE,
                         *(image for _, image in config.MAIN_MENU_BUTTONS),
                         config.BAG_UI_IMAGE, config.BAG_BUTTON_IMAGE, *item_images,
                         config.PLAYER_IMAGE, *config.PLAYER_EQUIPPED_SHEETS.values(), config.COMBAT_IMAGE,
                         config.BOSS_RIFLE_THROW_IMAGE, config.PLAYER_BOSS_RIFLE_FIRE_IMAGE,
                         *(name for name, _, _ in config.CLIPPED_THROW_SPRITES.values()),
                         *(sprite.image for sprite in config.THROWN_WEAPON_SPRITES.values()),
                         config.STRONG_ATTACK_IMAGE, config.STRONG_HIT_IMAGE,
                         config.ENEMY_IMAGE, config.ENEMY02_IMAGE, config.AXE_ENEMY_IMAGE,
                         config.AXE_ENEMY_UNARMED_IMAGE, config.HAMMER_ENEMY_IMAGE, config.GIANT_ENEMY_IMAGE,
                         config.HAMMER_DASH_AREA_IMAGE,
                         config.RESEARCHER_IMAGE, config.RESEARCHER_BULLET_IMAGE,
                         config.AR_SOLDIER_IMAGE, config.FINAL_BOSS_IMAGE, config.RIFLE_BULLET_IMAGE,
                         config.SNIPER_IMAGE, config.SNIPER_BULLET_IMAGE,
                         config.SNIPER_TARGET_IMAGE, config.SNIPER_LOCKED_IMAGE,
                         config.SHIELD_SOLDIER_IMAGE, config.SWORD_ENEMY_IMAGE,
                         config.HP_IMAGE,
                         *config.HIT_EFFECT_IMAGES,
                         *config.DROP_ITEM_IMAGES.values(),
                         *config.WEAPON_POSE_IMAGES.values(),
                         *door_images,
                         *config.STAGE_IMAGES, *config.STAGE_ARROW_IMAGES.values())
        }
        # Archived car-hit clips remain for opt-in diagnostics, without textures.
        with (config.ROOT / "assets" / "frames.json").open(encoding="utf-8") as file:
            self.frames = json.load(file)
        font_path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "malgun.ttf"
        self.font = pico2d.load_font(str(font_path), 17) if font_path.is_file() else None
        self.damage_font = (pico2d.load_font(str(font_path), config.DAMAGE_NUMBER_FONT_SIZE)
                            if font_path.is_file() else None)
        self.pistol_shot = _load_sound(config.PISTOL_SHOT_SOUND)
        self.pistol_reload = _load_sound(config.PISTOL_RELOAD_SOUND)
        self.sword_bullet_parry = _load_sound(config.SWORD_BULLET_PARRY_SOUND)
        self.sword_swing = _load_sound(config.SWORD_SWING_SOUND)
        self.rifle_shot = _load_sound(config.RIFLE_SHOT_SOUND)
        self.rifle_reload = _load_sound(config.RIFLE_RELOAD_SOUND)
        self.steel_pipe_swing = _load_sound(config.STEEL_PIPE_SWING_SOUND)
        self.steel_club_swing = _load_sound(config.STEEL_CLUB_SWING_SOUND)
        self.final_boss_punch = _load_sound(config.FINAL_BOSS_PUNCH_SOUND)

    def play_steel_pipe_swing(self):
        self._play_sound(self.steel_pipe_swing)

    def play_steel_club_swing(self):
        self._play_sound(self.steel_club_swing)

    def play_sword_swing(self):
        self._play_sound(self.sword_swing)

    def play_final_boss_punch(self):
        self._play_sound(self.final_boss_punch)

    def play_shot_sound(self, projectile):
        # Rifles and thrown weapons also inherit ResearcherBullet's flight physics.
        if type(projectile) in (PlayerPistolBullet, ResearcherBullet):
            self._play_sound(self.pistol_shot)
        elif (isinstance(projectile, PlayerRifleBullet) or
              (type(projectile) is RifleBullet and isinstance(projectile.shooter, FinalBoss))):
            self._play_sound(self.rifle_shot)

    def play_reload_sound(self, actor):
        if ((isinstance(actor, Player) and actor.weapon == "pistol") or
                (isinstance(actor, Researcher) and actor.projectile_type is ResearcherBullet)):
            self._play_sound(self.pistol_reload)
        elif isinstance(actor, FinalBoss) or (isinstance(actor, Player) and actor.weapon in config.PLAYER_RIFLES):
            self._play_sound(self.rifle_reload)

    def play_deflection_sound(self, projectile):
        if not isinstance(projectile, ThrownWeaponProjectile):
            self._play_sound(self.sword_bullet_parry)

    @staticmethod
    def _play_sound(sound):
        if sound is None:
            return
        channel = backend.Mix_GroupAvailable(-1)
        if channel < 0:
            channel = backend.Mix_GroupOldest(-1)
        backend.Mix_PlayChannel(channel, sound.wav, 0)

    def draw_sprite(self, name, row, frame, x, feet_y, facing=1, opacity=1.0, *, scale=None):
        tile = self.frames[name][row - 1][frame]
        left, bottom, width, height = tile["clip"]
        if scale is None:
            scale = config.SPRITE_IMAGE_SCALES.get(name, config.SPRITE_SCALE)
        image = self.images[name]
        fading = opacity < 1.0
        if fading:
            image.opacify(opacity)
        try:
            image.clip_composite_draw(
                left, bottom, width, height, 0, "h" if facing < 0 else "",
                x + tile["offset_x"] * scale * facing,
                feet_y + (height / 2 + tile.get("offset_y", 0)) * scale,
                width * scale, height * scale,
            )
        finally:
            if fading:
                # Actors and afterimages share textures; never dim the next sprite.
                image.opacify(1.0)

    def release(self):
        # Destroy textures before pico2d destroys the renderer.
        self.images.clear()
        self.pistol_shot = self.pistol_reload = self.sword_bullet_parry = None
        self.rifle_shot = self.rifle_reload = None
        self.steel_pipe_swing = self.steel_club_swing = self.sword_swing = None
        self.final_boss_punch = None
        for font in (self.font, self.damage_font):
            if font is not None:
                pico2d.TTF_CloseFont(font.font)
        self.font = self.damage_font = None

    def draw_car(self, car, camera_x, camera_y):
        image = self.images[config.CAR_IMAGE]
        width, height = image.w // 4, image.h // 2
        column, row = car.animation.frame % 4, car.animation.frame // 4
        scale = config.CAR_SCALE
        image.clip_composite_draw(
            column * width, image.h - (row + 1) * height, width, height,
            0, "h" if car.facing < 0 else "",
            car.x - camera_x,
            car.ground_y - camera_y + (config.CAR_GROUND_ANCHOR - height / 2) * scale,
            width * scale, height * scale,
        )

    def draw_projectile(self, bullet, camera_x, camera_y):
        if isinstance(bullet, ThrownWeaponProjectile):
            self.draw_thrown_weapon(bullet.weapon_kind, bullet.x - camera_x, bullet.y - camera_y,
                                   bullet.facing, bullet.elapsed)
            return
        image = self.images[bullet.image_name]
        if isinstance(bullet, SniperBullet):
            angle = bullet.facing * atan2(bullet.vy + bullet.depth_speed, bullet.horizontal_speed)
            _, _, width, height = bullet.clip
            image.clip_composite_draw(*bullet.clip, angle, "h" if bullet.facing < 0 else "",
                                      bullet.x - camera_x, bullet.y - camera_y,
                                      width * bullet.display_scale, height * bullet.display_scale)
            return
        tile = self.frames[bullet.image_name][0][bullet.frame]
        left, bottom, width, height = tile["clip"]
        scale = bullet.display_scale
        # Keep the copper nose on the physics body while the animated trail
        # changes length, scale and direction.
        dx = bullet.facing * (bullet.half_width - width * scale / 2)
        dy = (bottom + height / 2 - image.h + bullet.anchor_y) * scale
        angle = 0.0
        if bullet.deflected or bullet.depth_speed:
            angle = bullet.facing * atan2(bullet.vy + bullet.depth_speed, bullet.horizontal_speed)
            c, s = cos(angle), sin(angle)
            dx, dy = dx * c - dy * s, dx * s + dy * c
        image.clip_composite_draw(
            left, bottom, width, height, angle,
            "h" if bullet.facing < 0 else "",
            bullet.x - camera_x + dx, bullet.y - camera_y + dy,
            width * scale, height * scale,
        )

    def draw_sniper_target(self, sniper, camera_x, camera_y):
        x, y = sniper.visible_target
        name = config.SNIPER_LOCKED_IMAGE if sniper.state == "ATTACK" else config.SNIPER_TARGET_IMAGE
        # Both reticles are centered on pixel (627, 627) in the original PNGs.
        self.images[name].clip_draw(377, 377, 500, 500, x - camera_x, y - camera_y, 144, 144)

    def draw_researcher_aim(self, researcher, camera_x, camera_y):
        line = researcher.aim_line
        if line is None:
            return
        start_x, start_y, end_x, end_y = line
        radius = config.RESEARCHER_AIM_DOT_RADIUS
        dx, dy = end_x - start_x, end_y - start_y
        distance = hypot(dx, dy)
        step = config.RESEARCHER_AIM_DOT_SPACING / distance if distance else 0.0
        for index in range(int(distance / config.RESEARCHER_AIM_DOT_SPACING) + 1):
            x = start_x - camera_x + index * (dx * step)
            y = start_y - camera_y + index * (dy * step)
            if -radius <= x < config.SCREEN_WIDTH + radius and -radius <= y < config.SCREEN_HEIGHT + radius:
                pico2d.draw_circle(x, y, radius, *config.RESEARCHER_AIM_COLOR, filled=True)

    def draw_throw_warning(self, enemy, camera_x, camera_y, world_width):
        radius = config.RESEARCHER_AIM_DOT_RADIUS
        for world_x, world_y in enemy.throw_warning_points(world_width):
            x, y = world_x - camera_x, world_y - camera_y
            if (-radius <= x < config.SCREEN_WIDTH + radius
                    and -radius <= y < config.SCREEN_HEIGHT + radius):
                pico2d.draw_circle(x, y, radius, *config.RESEARCHER_AIM_COLOR, filled=True)

    def draw_dash_warning(self, hammer, target_x, camera_x, camera_y):
        facing, lane = hammer.dash_path_toward(target_x)
        rect = lane.translated(-camera_x, -camera_y)
        image = self.images[config.HAMMER_DASH_AREA_IMAGE]
        frame = min(7, int(hammer.dash_warning_progress * 8))
        # Fit the visible arrow to the lane, excluding the padding in each 512 x 128 cell.
        image.clip_composite_draw(frame * 512 + 16, 28, 480, 72, 0, "h" if facing < 0 else "",
                                  (rect.left + rect.right) / 2, (rect.bottom + rect.top) / 2,
                                  rect.right - rect.left, rect.top - rect.bottom)

    @staticmethod
    def draw_player_dash_range(lane, camera_x, camera_y):
        rect = lane.translated(-camera_x, -camera_y)
        if rect.right <= rect.left:
            return
        draw_translucent_rectangle(rect.left, rect.bottom, rect.right, rect.top, (230, 34, 42, 78))
        pico2d.draw_rectangle(rect.left, rect.bottom, rect.right, rect.top, 244, 57, 62)

    def draw_stage_door(self, door, background, tile_x, bottom, scale, *, mirrored=False):
        image = self.images[door.image_name]
        cell = config.DOOR_CELL_SIZE
        left, top, width, height = door.source_rect
        anchor_x, anchor_y, closed_width, closed_height = config.DOOR_CLOSED_BOUNDS[door.kind]
        scale_x, scale_y = width / closed_width, height / closed_height
        center_x = left + (cell / 2 - anchor_x) * scale_x
        center_y = top + (cell / 2 - anchor_y) * scale_y
        if mirrored:
            center_x = background.w - center_x
        image.clip_composite_draw(
            door.frame * cell, image.h - door.row * cell, cell, cell,
            0, "h" if mirrored else "",
            tile_x + center_x * scale, bottom + (background.h - center_y) * scale,
            cell * scale_x * scale, cell * scale_y * scale,
        )

    def draw_thrown_weapon(self, kind, x, y, facing, elapsed, *, grounded=False):
        if kind == "boss_rifle":
            image = self.images[config.BOSS_RIFLE_THROW_IMAGE]
            width = image.w // 8
            frame = int(elapsed * config.THROWN_WEAPON_TURNS_PER_SECOND * 8) % 8
            image.clip_composite_draw(frame * width, 0, width, image.h, 0, "h" if facing < 0 else "",
                                      x, y, width * config.SPRITE_SCALE, image.h * config.SPRITE_SCALE)
            return
        spin = -facing * tau * config.THROWN_WEAPON_TURNS_PER_SECOND * elapsed
        if kind in config.CLIPPED_THROW_SPRITES:
            name, (left, bottom, width, height), scale = config.CLIPPED_THROW_SPRITES[kind]
            self.images[name].clip_composite_draw(
                left, bottom, width, height, spin if kind == "steel_pipe" else 0, "h" if facing < 0 else "", x, y,
                width * scale, height * scale)
            return
        sprite = config.THROWN_WEAPON_SPRITES[kind]
        image = self.images[sprite.image]
        angle = facing * radians(sprite.rest_angle) if grounded else spin
        image.clip_composite_draw(0, 0, image.w, image.h, angle,
                                  "h" if facing < 0 else "", x, y,
                                  image.w * sprite.scale, image.h * sprite.scale)

    def draw_drop_item(self, item, camera_x, camera_y):
        x, ground_y = item.x - camera_x, item.surface_y - camera_y
        if item.kind in config.THROWN_WEAPON_SPRITES or (item.was_thrown and not item.grounded):
            self.draw_thrown_weapon(item.kind, x, ground_y + item.jump_height + item.display_height / 2,
                                   item.facing, item.elapsed, grounded=item.grounded)
            return
        image = self.images[item.image_name]
        if item.kind in config.STATIC_DROP_SPRITES:
            sprite = config.STATIC_DROP_SPRITES[item.kind]
            angle = item.facing * radians(sprite.rest_angle) if item.grounded else 0
            image.clip_composite_draw(
                *sprite.clip, angle, "h" if item.facing < 0 else "",
                x, ground_y + item.jump_height + item.display_height / 2,
                *sprite.display_size(grounded=False),
            )
            return
        width = image.w // config.DROP_ITEM_FRAMES
        left = item.frame * width
        scale = config.DROP_ITEM_SCALE
        flip = "h" if item.facing < 0 else ""
        # The source shadow stays still while the weapon hovers above it. Keep
        # the shadow on the floor, then pin every weapon frame's bottom to it.
        shadow_height = config.DROP_ITEM_SHADOW_HEIGHT
        image.clip_composite_draw(
            left, image.h - config.DROP_ITEM_SHADOW_TOP - shadow_height, width, shadow_height,
            0, flip, x, ground_y, width * scale, shadow_height * scale,
        )
        height = config.DROP_ITEM_BODY_HEIGHTS[item.kind]
        top = config.DROP_ITEM_BODY_TOPS[item.kind][item.frame]
        image.clip_composite_draw(
            left, image.h - top - height, width, height,
            0, flip, x, ground_y + item.jump_height + height * scale / 2,
            width * scale, height * scale,
        )

    def draw_hit_effect(self, effect, camera_x, camera_y):
        image = self.images[effect.image_name]
        width = image.w // config.HIT_EFFECT_COLUMNS
        height = image.h // config.HIT_EFFECT_ROWS
        column = effect.frame % config.HIT_EFFECT_COLUMNS
        row = effect.frame // config.HIT_EFFECT_COLUMNS
        scale = effect.size / width
        image.clip_composite_draw(
            column * width, image.h - (row + 1) * height, width, height,
            0, "h" if effect.facing < 0 else "",
            effect.x - camera_x, effect.y - camera_y,
            width * scale, height * scale,
        )
