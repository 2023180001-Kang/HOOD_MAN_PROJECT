"""Hammer fighters with a timed charge and a telegraphed dash."""

import config
from collision import Rect
from enemy import Enemy
from physics import clamp


DASH_WARNING = 1.5
DASH_DISTANCE = 560.0
DASH_DURATION = 0.4
DASH_CHARGE_TIME = 5.0


class HammerEnemy(Enemy):
    image_name = config.HAMMER_ENEMY_IMAGE
    max_hp = 300
    death_drop_kind = "hammer"
    attacks = {"swing": (4, 50), "dash": (5, 60)}
    animations = {
        **config.ENEMY_ANIMATIONS,
        "DASH": (attacks["dash"][0], 8 / DASH_DURATION, False),
        "HIT": (6, 12.0, False),
        "KNOCKBACK": (6, 12.0, False),
        "DYING": (7, 10.0, False),
        "DEAD": (7, 10.0, False),
        "CAR_HIT": (7, config.CAR_HIT_FPS, False),
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.charge_elapsed = 0.0
        self.dash_lane = None

    @property
    def sprite_image(self):
        return self.image_name

    @property
    def attack_kind(self):
        return "dash" if self.state == "DASH" else "swing"

    @property
    def blocks_movement(self):
        # Body separation must not move the attacker off its advertised path.
        return self.attack_kind != "dash" and super().blocks_movement

    @property
    def dash_charge(self):
        return self.charge_elapsed / DASH_CHARGE_TIME

    @property
    def dash_warning_active(self):
        return (self.alive and self.state != "DASH"
                and self.charge_elapsed + 1e-9 >= DASH_CHARGE_TIME - DASH_WARNING)

    @property
    def dash_warning_progress(self):
        return clamp(1 - (DASH_CHARGE_TIME - self.charge_elapsed) / DASH_WARNING, 0.0, 1.0)

    @property
    def attack_box(self):
        if self.state != "DASH":
            return super().attack_box
        if self.has_hit or self.previous_x == self.x:
            return None
        # Only the part swept this step can hit, with both ends inside the marked lane.
        left = max(self.dash_lane.left, min(self.previous_x, self.x) - config.ENEMY_HALF_WIDTH)
        right = min(self.dash_lane.right, max(self.previous_x, self.x) + config.ENEMY_HALF_WIDTH)
        return Rect(left, config.GROUND_Y, right, config.GROUND_Y + config.ENEMY_HEIGHT)

    def dash_path_toward(self, target_x):
        facing = self.facing
        if target_x != self.x:
            facing = 1 if target_x > self.x else -1
        limits = self.walkable.x_limits(self.ground_y, self.boundary_padding)
        end = clamp(self.x + facing * DASH_DISTANCE, *limits)
        left, right = sorted((self.x, end))
        _, bottom, _, top = self.walkable.bounds
        return facing, Rect(left, max(bottom, self.ground_y - config.ATTACK_DEPTH_TOLERANCE),
                            right, min(top, self.ground_y + config.ATTACK_DEPTH_TOLERANCE))

    def _update_ai(self, dt, player):
        if not self.alive or not player.alive:
            self.reset_dash_charge()
            super()._update_ai(dt, player)
            return
        if self.state == "DASH":
            if self.animation.elapsed + 1e-9 < DASH_DURATION:
                self.animation.update(dt)
                fraction = min(1.0, self.animation.elapsed / DASH_DURATION)
                start, end = self.dash_lane.left, self.dash_lane.right
                if self.facing < 0:
                    start, end = end, start
                self.x = start + (end - start) * fraction
                return
            self.stop()
            self.reset_dash_charge()

        self.charge_elapsed = min(DASH_CHARGE_TIME, self.charge_elapsed + dt)
        if self.charge_elapsed + 1e-9 < DASH_CHARGE_TIME:
            super()._update_ai(dt, player)
            return

        self.charge_elapsed = DASH_CHARGE_TIME
        self.facing, self.dash_lane = self.dash_path_toward(player.x)
        self.vx = self.ground_vy = 0.0
        self.running = False
        self.has_hit = False
        self.animation.set_state("DASH")

    def reset_dash_charge(self):
        self.charge_elapsed = 0.0
        self.dash_lane = None

    def interrupt_dash(self):
        if self.dash_warning_active or self.state == "DASH":
            self.reset_dash_charge()

    def take_damage(self, damage):
        self.interrupt_dash()
        return super().take_damage(damage)

    def take_strong_hit(self, move, direction):
        if not super().take_strong_hit(move, direction):
            return False
        self.animation.definitions["STRONG_HIT"] = self.animations["HIT"]
        return True

    def hit_by_car(self, direction):
        if not super().hit_by_car(direction):
            return False
        self.animation.definitions["DEAD"] = self.animations["CAR_HIT"]
        return True
