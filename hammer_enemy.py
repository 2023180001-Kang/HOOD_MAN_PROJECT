"""Hammer fighters with a timed charge and a telegraphed dash."""

import config
from enemy import Enemy
from hammer_dash import DASH_DISTANCE, DASH_DURATION, DashLane
from physics import clamp


DASH_CHARGE_TIME = 7.0
DASH_WARNING = 1.5
DASH_HIT_DELAY = 0.25


class HammerEnemy(Enemy):
    image_name = config.HAMMER_ENEMY_IMAGE
    max_hp = 300
    death_drop_kind = "hammer"
    attacks = {"swing": (4, 50), "dash": (5, 60)}
    animations = {
        **config.BASE_ENEMY_ANIMATIONS,
        "DASH": (attacks["dash"][0], 8 / DASH_DURATION, False),
        "HIT": (6, 12.0, False),
        "KNOCKBACK": (6, 12.0, False),
        "DYING": (7, 10.0, False),
        "DEAD": (7, 10.0, False),
        "CAR_HIT": (7, config.CAR_HIT_FPS, False),
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.reset_dash_charge()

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
        return None if self.has_hit else self.dash_lane.swept_box(self)

    def dash_path_toward(self, target_x):
        facing = self.facing
        if target_x != self.x:
            facing = 1 if target_x > self.x else -1
        return facing, DashLane.for_actor(self, facing)

    def _update_ai(self, dt, player):
        if not self.alive or not player.alive:
            self.reset_dash_charge()
            super()._update_ai(dt, player)
            return
        if self.state == "DASH":
            if self.animation.elapsed + 1e-9 < DASH_DURATION:
                self.animation.update(dt)
                self.x = self.dash_lane.x_at(self.facing, self.animation.elapsed)
                return
            self.stop()
            self.reset_dash_charge()

        paused = min(dt, self.charge_delay_remaining)
        self.charge_delay_remaining -= paused
        self.charge_elapsed = min(DASH_CHARGE_TIME, self.charge_elapsed + (dt - paused))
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
        self.charge_delay_remaining = 0.0
        self.dash_lane = None

    def interrupt_dash(self):
        if not self.alive:
            return
        if self.dash_warning_active or self.state == "DASH":
            self.reset_dash_charge()
        self.charge_delay_remaining = DASH_HIT_DELAY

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
