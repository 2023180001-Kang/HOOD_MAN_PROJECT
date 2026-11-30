"""Laboratory hammer fighters and their shared dash roles."""

import config
from collision import Rect, same_floor
from enemy import Enemy
from physics import clamp


DASH_WARNING = 1.5
DASH_DISTANCE = 420.0
DASH_DURATION = 0.4
DASH_COOLDOWN = 4.0


class HammerEnemy(Enemy):
    image_name = config.HAMMER_ENEMY_IMAGE
    max_hp = 300
    death_drop_kind = None
    attacks = {"swing": (4, 50), "dash": (5, 60)}
    animations = {
        **config.ENEMY_ANIMATIONS,
        "DASH_READY": (6, 0.0, True),  # Hold the first pose throughout the warning.
        "DASH": (attacks["dash"][0], 8 / DASH_DURATION, False),
        "HIT": (6, 12.0, False),
        "KNOCKBACK": (6, 12.0, False),
        "DYING": (7, 10.0, False),
        "DEAD": (7, 10.0, False),
        "CAR_HIT": (7, config.CAR_HIT_FPS, False),
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dash_cooldown = 0.0
        self.dash_lane = None
        self.has_swung = False
        self.dash_role = True  # A lone hammer can use both attacks.

    @property
    def sprite_image(self):
        return self.image_name

    @property
    def attack_kind(self):
        return "dash" if self.state in ("DASH_READY", "DASH") else "swing"

    @property
    def blocks_movement(self):
        # Body separation must not move the attacker off its advertised path.
        return self.attack_kind != "dash" and super().blocks_movement

    @property
    def dash_charge(self):
        if self.state == "DASH_READY":
            return min(1.0, self.animation.elapsed / DASH_WARNING)
        return 0.0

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

    def try_start_dash(self, player):
        dx = player.x - self.x
        if (not self.has_swung or not self.dash_role or self.dash_cooldown > 0
                or self.knockback_started or not player.alive
                or self.navigation_target is not None or self.falling_from_upper
                or not same_floor(self, player) or abs(player.ground_y - self.ground_y) > config.ATTACK_DEPTH_TOLERANCE
                or not config.ENEMY_ATTACK_REACH + config.PLAYER_HALF_WIDTH < abs(dx) <= DASH_DISTANCE):
            return False
        self.facing = 1 if dx > 0 else -1
        limits = self.walkable.x_limits(self.ground_y, self.boundary_padding)
        end = clamp(self.x + self.facing * DASH_DISTANCE, *limits)
        left, right = sorted((self.x, end))
        _, bottom, _, top = self.walkable.bounds
        self.dash_lane = Rect(left, max(bottom, self.ground_y - config.ATTACK_DEPTH_TOLERANCE),
                              right, min(top, self.ground_y + config.ATTACK_DEPTH_TOLERANCE))
        self.vx = self.ground_vy = 0.0
        self.running = False
        self.has_hit = False
        self.dash_cooldown = DASH_COOLDOWN
        self.animation.set_state("DASH_READY")
        return True

    def _update_ai(self, dt, player):
        if self.attack_kind == "dash":
            if not player.alive or self.navigation_target is not None or self.falling_from_upper:
                self.stop()
            elif self.state == "DASH_READY":
                self.animation.update(dt)
                if self.animation.elapsed + 1e-9 >= DASH_WARNING:
                    self.animation.set_state("DASH")
                return
            elif self.animation.elapsed + 1e-9 < DASH_DURATION:
                self.animation.update(dt)
                fraction = min(1.0, self.animation.elapsed / DASH_DURATION)
                start, end = self.dash_lane.left, self.dash_lane.right
                if self.facing < 0:
                    start, end = end, start
                self.x = start + (end - start) * fraction
                return
            else:
                self.stop()
        self.dash_cooldown = max(0.0, self.dash_cooldown - dt)
        if self.state in ("IDLE", "WALK", "RUN") and self.try_start_dash(player):
            return
        super()._update_ai(dt, player)
        if self.state == "ATTACK" and self.animation.frame >= self.attack_active_frames[0]:
            self.has_swung = True

    def interrupt_dash_windup(self):
        if self.state == "DASH_READY":
            self.dash_lane = None
            self.has_swung = False  # Earn the next dash by swinging again after recovery.

    def take_damage(self, damage):
        self.interrupt_dash_windup()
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


def assign_hammer_dash_roles(enemies):
    hammers = [enemy for enemy in enemies if isinstance(enemy, HammerEnemy) and enemy.alive]
    # Alternate roles by spawn order. Reserve a slot for a dash already announced
    # so that reinforcements or deaths do not interrupt its warning or movement.
    dash_order = hammers[1::2] + hammers[::2]
    dash_order.sort(key=lambda hammer: hammer.attack_kind != "dash")
    dash_slots = max(1, len(hammers) // 2)
    for index, hammer in enumerate(dash_order):
        hammer.dash_role = index < dash_slots
