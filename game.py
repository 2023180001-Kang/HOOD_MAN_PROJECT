"""Main game loop and shared-resource lifetime."""

import ctypes
from time import perf_counter, sleep

import pico2d
from pico2d import pico2d as backend
from sdl2 import (
    SDL_BUTTON_LEFT, SDL_Event, SDL_PollEvent,
    SDL_WINDOWEVENT, SDL_WINDOWEVENT_FOCUS_LOST, SDL_WINDOWEVENT_LEAVE,
)

import config
from controls import SPAWN_PREFIXES
from physics import clamp
from assets import Assets
from axe_enemy import AxeEnemy
from death_screen import draw_black_overlay
from drop_items import DropItem
from effects import SpriteAfterimage
from final_boss import FinalBoss
from hammer_enemy import HammerEnemy
from main_menu import MainMenu
from projectiles import ResearcherBullet
from researcher import Researcher
from sniper import Sniper
from ui import UI
from world import World


KEYS = {
    pico2d.SDLK_LEFT: "left",
    pico2d.SDLK_RIGHT: "right",
    pico2d.SDLK_UP: "up",
    pico2d.SDLK_DOWN: "down",
    pico2d.SDLK_LSHIFT: "left_shift",
    pico2d.SDLK_RSHIFT: "right_shift",
    pico2d.SDLK_SPACE: "jump",
    pico2d.SDLK_F5: "restart",
    pico2d.SDLK_n: "stage_exits",
    pico2d.SDLK_p: "invincibility",
    pico2d.SDLK_F3: "toggle_doors",
    pico2d.SDLK_F4: "toggle_floor_bounds",
    pico2d.SDLK_u: "toggle_details",
    pico2d.SDLK_g: "weapon_interact",
    pico2d.SDLK_r: "combat_r",
    pico2d.SDLK_m: "cycle_spawn_enemy",
    pico2d.SDLK_c: "sword_spawn",
    pico2d.SDLK_v: "sniper_spawn",
    pico2d.SDLK_b: "boss_spawn",
    pico2d.SDLK_h: "hammer_spawn",
    pico2d.SDLK_j: "giant_spawn",
    pico2d.SDLK_PLUS: "training_target",
    pico2d.SDLK_KP_PLUS: "training_target",
}
KEYS.update({getattr(pico2d, f"SDLK_{key}"): f"combat_{key}"
             for key, *_ in config.COMBAT_MOVE_SPECS})
KEYS.update({getattr(pico2d, f"SDLK_{key}"): f"combat_{key}"
             for key, *_ in config.STRONG_MOVE_SPECS})
KEYS.update({getattr(pico2d, f"SDLK_{prefix}{count}"): f"spawn_{count}"
             for count in config.SPAWN_COUNTS for prefix in ("", "KP_")})


class Game:
    intro_elapsed: float | None = None

    def __init__(self):
        self.assets = Assets()
        self.ui = UI()
        self.world = World(on_projectile_fired=self.assets.play_shot_sound,
                           on_reload_started=self.assets.play_reload_sound,
                           on_projectile_deflected=self.assets.play_deflection_sound,
                           on_steel_pipe_swing=self.assets.play_steel_pipe_swing,
                           on_steel_club_swing=self.assets.play_steel_club_swing,
                           on_final_boss_punch=self.assets.play_final_boss_punch,
                           on_sword_swing=self.assets.play_sword_swing)
        self.menu = MainMenu(cleared_stages=self.world.cleared_stages)
        self.running = True
        self._menu_requested = False
        self._escape_held = False
        pico2d.SDL_SetWindowTitle(backend.window, b"HOOD_MAN_PROJECT")

    def request_main_menu(self):
        self._menu_requested = True
        self.world.controls.held.clear()
        self.world.controls.pressed.clear()

    def handle_events(self, *, menu_screen=False):
        # pico2d.get_events filters out focus events, so poll its SDL event queue
        # directly to prevent stuck keys after Alt+Tab or clicking another window.
        event = SDL_Event()
        start_requested = False
        retry_requested = False
        while SDL_PollEvent(ctypes.byref(event)):
            if event.type == pico2d.SDL_QUIT:
                self.running = False
                self.menu.cancel_drag()
            elif event.type == SDL_WINDOWEVENT and event.window.event == SDL_WINDOWEVENT_FOCUS_LOST:
                self.world.controls.held.clear()
                self.world.controls.pressed.clear()
                self.menu.cancel_drag()
                self.menu.clear_hover()
                if not menu_screen and not self.world.player.alive:
                    self.ui.death_screen.pointer = None
                self._escape_held = False
                start_requested = False
                retry_requested = False
            elif event.type == SDL_WINDOWEVENT and event.window.event == SDL_WINDOWEVENT_LEAVE:
                self.menu.cancel_drag()
                self.menu.clear_hover()
                if not menu_screen and not self.world.player.alive:
                    self.ui.death_screen.pointer = None
            elif (event.type in (pico2d.SDL_KEYDOWN, pico2d.SDL_KEYUP)
                  and event.key.keysym.sym == pico2d.SDLK_ESCAPE):
                if event.type == pico2d.SDL_KEYUP:
                    self._escape_held = False
                elif not event.key.repeat and not self._escape_held:
                    self._escape_held = True
                    if not menu_screen:
                        self.request_main_menu()
            elif menu_screen:
                if (self.menu.screen == "stage_progress" and event.type == pico2d.SDL_KEYDOWN
                        and event.key.keysym.sym == pico2d.SDLK_p and not event.key.repeat):
                    self.menu.stages_unlocked = not self.menu.stages_unlocked
                    start_requested = False
                elif event.type == pico2d.SDL_MOUSEMOTION:
                    self.menu.move_pointer(
                        event.motion.x, config.SCREEN_HEIGHT - 1 - event.motion.y,
                    )
                elif event.type == pico2d.SDL_MOUSEBUTTONDOWN and event.button.button == SDL_BUTTON_LEFT:
                    previous_screen = self.menu.screen
                    start_requested |= self.menu.press_pointer(
                        event.button.x, config.SCREEN_HEIGHT - 1 - event.button.y,
                    )
                    if self.menu.screen != previous_screen:
                        # Navigation cancels an earlier start click in this batch.
                        start_requested = False
                elif event.type == pico2d.SDL_MOUSEBUTTONUP and event.button.button == SDL_BUTTON_LEFT:
                    self.menu.release_pointer(
                        event.button.x, config.SCREEN_HEIGHT - 1 - event.button.y,
                    )
            elif self.intro_elapsed is not None:
                continue
            elif not self.world.player.alive and event.type in (pico2d.SDL_MOUSEMOTION, pico2d.SDL_MOUSEBUTTONDOWN):
                pointer = event.motion if event.type == pico2d.SDL_MOUSEMOTION else event.button
                screen = self.ui.death_screen
                screen.pointer = (pointer.x, config.SCREEN_HEIGHT - 1 - pointer.y)
                if (event.type == pico2d.SDL_MOUSEBUTTONDOWN and event.button.button == SDL_BUTTON_LEFT
                        and not self._menu_requested and not retry_requested):
                    button = screen.button_at(*screen.pointer)
                    if button is not None:
                        if button.action == "retry":
                            retry_requested = True
                        else:
                            self.request_main_menu()
            elif ((self.world.training or self.world.mission_screen_visible)
                  and event.type in (pico2d.SDL_MOUSEMOTION, pico2d.SDL_MOUSEBUTTONDOWN)):
                pointer = event.motion if event.type == pico2d.SDL_MOUSEMOTION else event.button
                back = self.menu.return_to_title_button if self.world.mission_complete else self.menu.bag_back_button
                x, y = pointer.x, config.SCREEN_HEIGHT - 1 - pointer.y
                if back.contains(x, y):
                    self.menu.hovered_button = back
                    if event.type == pico2d.SDL_MOUSEBUTTONDOWN and event.button.button == SDL_BUTTON_LEFT:
                        self.request_main_menu()
                else:
                    self.menu.clear_hover()
                    if (self.world.training and not self._menu_requested and event.type == pico2d.SDL_MOUSEBUTTONDOWN
                            and event.button.button == SDL_BUTTON_LEFT):
                        self.ui.click_training_controls(self.world, x, y)
            elif not self._menu_requested and event.type in (pico2d.SDL_KEYDOWN, pico2d.SDL_KEYUP):
                key = KEYS.get(event.key.keysym.sym)
                if self.world.mission_complete:
                    if key != "restart":
                        continue
                    self.menu.clear_hover()
                if (event.key.keysym.sym == pico2d.SDLK_EQUALS
                        and (event.key.keysym.mod & pico2d.KMOD_SHIFT or event.type == pico2d.SDL_KEYUP)):
                    key = "training_target"
                if key is not None:
                    if event.type == pico2d.SDL_KEYDOWN and not event.key.repeat:
                        if key in SPAWN_PREFIXES and (
                                self.world.stage_loading or not self.world.player.alive
                                or (self.world.training and key not in ("hammer_spawn", "giant_spawn"))):
                            continue
                        if key == "sniper_spawn" and not self.world.sniper_stage:
                            continue
                        self.world.controls.press(key)
                    elif event.type == pico2d.SDL_KEYUP:
                        self.world.controls.release(key)
        # Drain the entire menu batch so click/keyboard input cannot leak into play.
        # A quit in the same batch must win over a game-start click.
        if retry_requested and self.running and not self._menu_requested:
            self.world.retry_current_map()
            self.ui.update(0, self.world.player)
        return start_requested and self.running

    def draw_main_menu(self, present=True):
        pico2d.clear_canvas()
        self.menu.draw(self.assets)
        if present:
            pico2d.update_canvas()

    def show_main_menu(self):
        if not self.running:
            return
        self._menu_requested = False
        self.intro_elapsed = None
        self.menu.show_main()
        self.world.controls.held.clear()
        self.world.controls.pressed.clear()
        self.draw_main_menu()
        previous = perf_counter()
        while self.running:
            now = perf_counter()
            self.menu.update(now - previous)
            previous = now
            if self.handle_events(menu_screen=True):
                self.world.training = self.menu.launch_action == "controls"
                self.world.demo = self.menu.launch_action == "demo_start"
                self.world.starting_weapon = self.menu.equipped_weapon
                self.world.reset(stage_index=self.menu.launch_stage)
                self.ui.update(0, self.world.player)
                if self.menu.launch_action in ("game_start", "demo_start"):
                    self.ui.details_visible = False
                elif self.menu.launch_action == "stage_progress":
                    self.intro_elapsed = 0.0
                return
            if self.running:
                self.draw_main_menu()
                sleep(1 / config.TARGET_FPS)

    def update(self, dt):
        if self.intro_elapsed is not None:
            if self.intro_elapsed < config.STAGE_INTRO_DURATION:
                self.intro_elapsed = min(config.STAGE_INTRO_DURATION, self.intro_elapsed + dt)
                return
            # The preceding frame presented the fully black screen.
            self.intro_elapsed = None
        # Presentation remains toggleable while gameplay is loading or dead.
        if self.world.controls.take_press("toggle_details") and not self.world.training:
            self.ui.details_visible = not self.ui.details_visible
        if self.world.controls.take_press("toggle_floor_bounds"):
            self.ui.floor_bounds_visible = not self.ui.floor_bounds_visible
        # Snapshot HP before simulation so a first-frame hit also leaves a trail.
        self.ui.update(0, self.world.player)
        self.world.update(dt)
        self.ui.update(dt, self.world.player)

    def draw_stage_loading_screen(self, present=True):
        pico2d.clear_canvas()
        self.assets.images[config.STAGE_LOADING_IMAGE].draw(
            config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2,
            config.SCREEN_WIDTH, config.SCREEN_HEIGHT,
        )
        if present:
            pico2d.update_canvas()

    def draw_stage_intro(self, art, elapsed, present=True):
        pico2d.clear_canvas()
        width, height = config.SCREEN_WIDTH, config.SCREEN_HEIGHT
        x, y = width / 2, height / 2
        self.assets.images[art.background].draw(x, y, width, height)
        title = self.assets.images[art.title]
        frame = min(7, int(8 * elapsed / config.STAGE_INTRO_HOLD))
        row, column = divmod(frame, 4)
        left, right = column * title.w // 4, (column + 1) * title.w // 4
        top, bottom = row * title.h // 2, (row + 1) * title.h // 2
        title.clip_draw(left, title.h - bottom, right - left, bottom - top, x, y + art.title_offset_y)
        if elapsed > config.STAGE_INTRO_HOLD:
            fade = (elapsed - config.STAGE_INTRO_HOLD) / config.STAGE_INTRO_FADE
            draw_black_overlay(round(255 * fade))
        if present:
            pico2d.update_canvas()

    def draw(self, present=True):
        if self.intro_elapsed is not None:
            art = config.STAGE_PROGRESS_INTROS[self.world.stage_index]
            self.draw_stage_intro(art, self.intro_elapsed, present)
            return
        if self.world.mission_screen_visible:
            pico2d.clear_canvas()
            self.assets.images[config.MISSION_COMPLETE_IMAGE].draw(
                config.SCREEN_WIDTH / 2, config.SCREEN_HEIGHT / 2, config.SCREEN_WIDTH, config.SCREEN_HEIGHT,
            )
            self.menu.draw_button(self.assets, self.menu.return_to_title_button)
            if present:
                pico2d.update_canvas()
            return
        entering = self.world.entering_factory_gate
        if self.world.stage_loading and not entering:
            self.draw_stage_loading_screen(present)
            return
        pico2d.clear_canvas()
        camera_x = self.world.camera.render_x
        if self.world.opening_factory_exit:
            # Show the opening gate while keeping the moving player in view.
            width = config.SCREEN_WIDTH
            player_x = self.world.player.x
            target = clamp(self.world.stage.opening_gate_x - width / 2,
                           player_x - 3 * width / 4, player_x - width / 4)
            elapsed = self.world.stage.factory_gate.elapsed
            pan = min(1.0, elapsed / 0.75, (config.FACTORY_GATE_DURATION - elapsed) / 0.75)
            pan = pan * pan * (3 - 2 * pan)
            camera_x += (clamp(target, 0, self.world.camera.max_x) - camera_x) * pan
        self.draw_world(camera_x, self.world.camera.render_y)
        self.ui.draw(self.assets, self.world)
        self.ui.draw_hammer_charge(self.assets, self.world.player, camera_x, self.world.camera.render_y)
        if self.world.training:
            self.menu.draw_button(self.assets, self.menu.bag_back_button)
        if entering and self.world.stage_loading_remaining < config.FACTORY_FADE_DURATION:
            alpha = round(255 * (1 - self.world.stage_loading_remaining / config.FACTORY_FADE_DURATION))
            draw_black_overlay(alpha)
        if not self.world.player.alive:
            self.ui.death_screen.draw(self.assets)
        if self.world.mission_fade_remaining is not None:
            alpha = round(255 * (1 - self.world.mission_fade_remaining / config.MISSION_FADE_DURATION))
            draw_black_overlay(alpha)
        if present:
            pico2d.update_canvas()

    def draw_world(self, camera_x, camera_y):
        self.world.stage.draw(self.assets, camera_x, camera_y, elapsed=self.world.elapsed)
        self.ui.draw_floor_bounds(self.world, camera_x, camera_y)
        player = self.world.player
        if player.weapon == "pistol":
            self.assets.draw_researcher_aim(player, camera_x, camera_y)
        dash_range = player.hammer_dash_range
        if dash_range is not None:
            self.assets.draw_player_dash_range(dash_range, camera_x, camera_y)
        for enemy in self.world.enemies:
            if isinstance(enemy, HammerEnemy) and enemy.dash_warning_active and player.alive:
                self.assets.draw_dash_warning(enemy, player.x, camera_x, camera_y)
            if isinstance(enemy, (Researcher, FinalBoss)) and not isinstance(enemy, Sniper):
                self.assets.draw_researcher_aim(enemy, camera_x, camera_y)
            if isinstance(enemy, (AxeEnemy, FinalBoss)):
                self.assets.draw_throw_warning(enemy, camera_x, camera_y, self.world.stage.width)
        # Stable depth sorting puts older echoes behind newer ones and the
        # live actors on the same floor, without sorting by airborne height.
        sprites = [(image.ground_y, image, image.image_name, image.opacity)
                   for image in self.world.afterimages]
        sprites.extend((enemy.ground_y, enemy, enemy.sprite_image, enemy.opacity)
                       for enemy in self.world.enemies)
        sprites.append((player.ground_y, player, player.sprite_image, 1.0))
        sprites.extend((bullet.ground_y, bullet, bullet.image_name, 1.0)
                       for bullet in self.world.projectiles)
        sprites.extend((item.ground_y, item, item.image_name, 1.0)
                       for item in self.world.stage.drop_items if not item.grounded)
        traffic = self.world.stage.traffic
        if traffic is not None and traffic.car is not None:
            sprites.append((traffic.car.ground_y, traffic.car, config.CAR_IMAGE, 1.0))
        for _, actor, image, opacity in sorted(sprites, key=lambda entry: entry[0], reverse=True):
            if image == config.CAR_IMAGE:
                self.assets.draw_car(actor, camera_x, camera_y)
            elif isinstance(actor, ResearcherBullet):
                self.assets.draw_projectile(actor, camera_x, camera_y)
            elif isinstance(actor, DropItem):
                self.assets.draw_drop_item(actor, camera_x, camera_y)
            else:
                if isinstance(actor, SpriteAfterimage):
                    row, frame = actor.row, actor.frame
                else:
                    row = player.sprite_row if actor is player else actor.animation.row
                    frame = actor.animation.frame
                self.assets.draw_sprite(image, row, frame,
                                        actor.x - camera_x, actor.y - camera_y, actor.facing,
                                        opacity=opacity)
        for enemy in self.world.enemies:
            if isinstance(enemy, Sniper) and enemy.visible_target is not None:
                self.assets.draw_sniper_target(enemy, camera_x, camera_y)
        for effect in self.world.effects:
            self.assets.draw_hit_effect(effect, camera_x, camera_y)
        self.ui.draw_enemy_health(self.assets, self.world, camera_x, camera_y)
        self.ui.draw_pickup_prompt(self.assets, self.world, camera_x, camera_y)

    def run(self, max_frames=None):
        previous = perf_counter()
        deadline = previous
        frames = 0
        while self.running and (max_frames is None or frames < max_frames):
            start = perf_counter()
            dt = start - previous
            previous = start
            self.handle_events()
            if not self.running:
                break
            if self._menu_requested:
                self._menu_requested = False
                self.show_main_menu()
                # Menu waiting must not become gameplay dt or a late FPS deadline.
                previous = deadline = perf_counter()
                continue
            was_loading = self.world.stage_loading
            self.update(dt)
            self.draw()
            if self.world.stage_loading and not was_loading:
                # Time the transition from its first presented frame.
                previous = perf_counter()
            frames += 1
            # Absolute deadlines avoid accumulating Windows sleep overshoot.
            deadline += 1 / config.TARGET_FPS
            remaining = deadline - perf_counter()
            if remaining > 0:
                sleep(remaining)
            elif remaining < -config.MAX_FRAME_DT:
                deadline = perf_counter()
        return frames

    def close(self):
        self.assets.release()
