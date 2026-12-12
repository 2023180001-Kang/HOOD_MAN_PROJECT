"""Final boss with a limited rifle supply, a recoverable knife and a leaping strike."""

from itertools import cycle
from math import hypot

import config
from collision import same_floor
from enemy import Enemy
from enemy02 import Enemy02
from enemy_spacing import weapon_pickup_waypoint
from projectiles import EnemyKnifeProjectile, RifleBullet


class FinalBoss(Enemy02):
    max_hp = 400
    image_name = config.FINAL_BOSS_IMAGE
    boundary_padding = 96
    peer_spacing_depth = config.AR_SOLDIER_SPACING_DEPTH
    formation_ground_min = None
    animations = {
        **config.ENEMY_ANIMATIONS,
        "AIM": (6, 8, False), "FIRE": (6, 10, False), "RELOAD": (7, 8, False),
        "HIT": (11, 12, False), "KNOCKBACK": (11, 12, False),
        "DYING": (12, 10, False), "DEAD": (12, 10, False), "CAR_HIT": (12, 10, False),
    }
    basic_attack = "punch"
    attack_fps_by_kind = {"throw": config.ENEMY_RANGED_ATTACK_FPS}
    attacks = {
        "punch": (4, 40, (4, 5)), "kick": (5, 50, (4, 5)),
        "stab": (8, 30, (4, 5)), "throw": (9, EnemyKnifeProjectile.damage, ()),
        "slam": (10, 60, (6,)), "air_slam": (10, 60, (5,)),
    }
    airborne_frames = (2, 3, 4, 5)
    leap_min_distance = 0
    aim_duration = 1.0
    warn_knife_throw = True
    base_damage = 10  # Rifle shot. Melee and knife damage come from attacks.

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ammo = config.FIREARM_MAGAZINE_SIZES["boss_rifle"]
        self.reserve_magazines = config.FIREARM_MAGAZINE_COUNTS["boss_rifle"] - 1
        self.reload_elapsed = 0.0
        self.fire_remaining = 0.0
        self.aim_remaining = 0.0
        self.shot_origin = None
        self.rifle_interrupted = False
        self.has_knife = True
        self.knife_role = None
        self.melee_sequence = cycle(("punch", "kick", "stab", "throw"))

    @property
    def has_rifle_ammo(self):
        return self.ammo > 0 or self.reserve_magazines > 0

    @property
    def using_rifle(self):
        return not self.rifle_interrupted and (self.has_rifle_ammo or self.state == "FIRE")

    @property
    def uses_melee_slots(self):
        return not self.using_rifle

    @property
    def death_drop_kinds(self):
        return ("boss_rifle", "combat_knife") if self.has_knife else ("boss_rifle",)

    @property
    def attack_damage(self):
        if self.using_rifle and self.state != "ATTACK":
            return self.damage_for("shot")
        return super().attack_damage

    @property
    def swing_sound(self):
        # Start the motor wind-up two poses before the fist can connect.
        if (self.state == "ATTACK" and self.attack_kind == "punch"
                and self.staircase is None and not self.falling_from_upper
                and self.animation.frame >= self.attack_active_frames[0] - 2):
            return "final_boss_punch"
        return None

    @property
    def aim_line(self):
        if self.state != "AIM":
            return None
        x, lane, height, facing = self.shot_origin
        end = x + facing * RifleBullet.straight_range
        left, _, right, _ = self.walkable.bounds
        return x, lane + height, min(right, max(left, end)), lane + height

    def _aim_at(self, player):
        gap = player.x - self.x
        if gap:
            self.facing = 1 if gap > 0 else -1
        muzzle = min(65.0, abs(gap))
        self.shot_origin = (self.x + self.facing * muzzle, self.ground_y, 92.0, self.facing)
        self.vx = self.ground_vy = 0.0
        self.running = False
        self.aim_remaining = self.aim_duration
        self.animation.set_state("AIM")

    def interrupt_rifle(self):
        if self.state in ("AIM", "FIRE", "RELOAD"):
            self.rifle_interrupted = True
            self.shot_origin = None
            self.aim_remaining = self.fire_remaining = 0.0

    def take_damage(self, damage):
        self.interrupt_rifle()
        return super().take_damage(damage)

    def _update_rifle(self, dt, player):
        if self.state == "AIM":
            # Hold the fourth cell with the rifle raised. The muzzle flash starts at cell five.
            ready_pose = 3 / self.animations["AIM"][1]
            self.animation.elapsed = min(ready_pose, self.animation.elapsed + dt)
            self.aim_remaining -= dt
            if self.aim_remaining <= 1e-9:
                self.fire_remaining = self.aim_remaining
                self.animation.set_state("FIRE")
            return
        if self.state == "FIRE":
            self.fire_remaining -= dt
            if self.ammo or self.fire_remaining > 1e-9:
                return
            self.animation.set_state("IDLE")
        if self.ammo == 0:
            if self.reserve_magazines:
                self.animation.set_state("RELOAD")
                self.reload_elapsed += dt
                # Resume the same reload after hit stun.
                self.animation.elapsed = self.reload_elapsed
                if self.animation.finished:
                    self.reserve_magazines -= 1
                    self.ammo = config.FIREARM_MAGAZINE_SIZES["boss_rifle"]
                    self.reload_elapsed = 0.0
                    self.animation.set_state("IDLE")
            return
        if (same_floor(self, player) and abs(player.x - self.x) <= config.AR_SOLDIER_SHOOT_RANGE
                and abs(player.ground_y - self.ground_y) <= config.ATTACK_DEPTH_TOLERANCE):
            self._aim_at(player)
        else:
            Enemy._update_ai(self, dt, player)

    def _start_move(self, kind, *, air_contact=False):
        self.attack_kind = kind
        self.air_contact_attack = self.air_contact_pending = air_contact
        speed = 1.5 if kind in ("punch", "kick") else 1.0
        fps = self.attack_fps * speed
        if kind == "throw" and self.warn_knife_throw:
            fps = EnemyKnifeProjectile.release_frame / config.FINAL_BOSS_KNIFE_THROW_WARNING
        self.animation.definitions["ATTACK"] = (self.attacks[kind][0], fps, False)
        self.vx = self.ground_vy = 0.0
        Enemy.start_attack(self)
        self.cooldown /= speed

    def start_attack(self, *, air_contact=False):
        if air_contact:
            self._start_move("air_slam", air_contact=True)
            return
        if self.has_knife:
            self._start_move(next(self.melee_sequence))
        elif self.attack_kind == "kick" and self.leap_cooldown <= 0 and self.jump_height == 0:
            self._begin_leap()
        else:
            self._start_move("kick" if self.attack_kind == "punch" else "punch")

    def start_leap(self, player):
        if self.navigation_target is not None:
            return False
        gap = hypot(player.x - self.x, player.ground_y - self.ground_y)
        if gap < config.ENEMY02_LEAP_MIN_DISTANCE and self.attack_kind != "throw":
            return False
        return super().start_leap(player)

    def _update_ai(self, dt, player):
        ready = (self.alive and player.alive and not self.knockback_started
                 and not self.falling_from_upper and self.navigation_target is None)
        if ready and self.state in ("IDLE", "WALK", "RUN", "AIM", "FIRE", "RELOAD"):
            if (self.rifle_interrupted and self.has_rifle_ammo and same_floor(self, player)
                    and hypot(player.x - self.x, player.ground_y - self.ground_y) > config.ENEMY_FORMATION_DISTANCE):
                self.rifle_interrupted = False
            if self.using_rifle:
                self._update_rifle(dt, player)
                return
        if (ready and self.has_knife and not self.has_rifle_ammo
                and self.state in ("IDLE", "WALK", "RUN") and self.cooldown <= 0
                and same_floor(self, player) and abs(player.ground_y - self.ground_y) <= config.ATTACK_DEPTH_TOLERANCE
                and config.ENEMY_ATTACK_REACH + config.PLAYER_HALF_WIDTH <= abs(player.x - self.x)
                < config.ENEMY02_LEAP_MIN_DISTANCE):
            self.facing = 1 if player.x > self.x else -1
            self._start_move("throw")
            return
        was_preparing = self.preparing_knife_throw
        super()._update_ai(dt, player)
        if self.warn_knife_throw and not was_preparing and self.preparing_knife_throw:
            # Melee combo entry advances its first frame immediately. Start its
            # warning clock on the first visible frame, just like a ranged throw.
            self.animation.elapsed = 0.0

    @property
    def preparing_knife_throw(self):
        return self.alive and self.has_knife and self.state == "ATTACK" and self.attack_kind == "throw"

    def throw_warning_points(self, world_width):
        if self.warn_knife_throw and self.preparing_knife_throw:
            yield from EnemyKnifeProjectile.warning_points(self, world_width)

    def take_projectile(self):
        if not self.alive:
            return None
        if self.state == "FIRE" and self.ammo and self.fire_remaining <= 1e-9:
            x, lane, height, facing = self.shot_origin
            bullet = RifleBullet(x + facing * RifleBullet.half_width, lane, height, facing, self.floor, shooter=self)
            bullet.damage = self.damage_for("shot")
            bullet.range_limited = False  # Use the shared gravity arc after the rifle's straight range.
            shots_fired = config.FIREARM_MAGAZINE_SIZES["boss_rifle"] - self.ammo
            self.animation.elapsed = (4 + shots_fired % 4 + 1e-9) / self.animations["FIRE"][1]
            self.ammo -= 1
            self.fire_remaining += config.AR_SOLDIER_FIRE_INTERVAL
            return bullet
        if self.preparing_knife_throw:
            knife = self.release_thrown_weapon(EnemyKnifeProjectile)
            if knife is not None:
                self.has_knife = False
            return knife
        return None


def assign_knife_roles(distant, rng):
    roles = {boss.knife_role for boss in distant}
    if len(distant) < 2 or roles == {"pursue", "recover"}:
        return
    deciding = [boss for boss in distant if boss.knife_role is None]
    if not deciding:
        # The remaining group lost everyone in one role.
        deciding = distant
        roles.clear()
    # Existing assignments survive later throwers joining the same retreat.
    minimum = int("recover" not in roles)
    maximum = len(deciding) - int("pursue" not in roles)
    recovering = set(rng.sample(deciding, rng.randint(minimum, maximum)))
    for boss in deciding:
        boss.knife_role = "recover" if boss in recovering else "pursue"


def _group_knife_seekers(bosses, player, rng):
    """In regular encounters, split distant bosses between pursuit and recovery."""
    distant = []
    for boss in bosses:
        gap = hypot(player.x - boss.x, player.ground_y - boss.ground_y)
        if boss.has_knife or gap <= config.ENEMY_FORMATION_DISTANCE:
            boss.knife_role = None
        else:
            distant.append(boss)
    if not distant:
        return []
    if len(bosses) == 1:
        distant[0].knife_role = None
    else:
        assign_knife_roles(distant, rng)
    return [boss for boss in distant if boss.knife_role != "pursue"]


def _nearer_knife_targets(seekers, knives, player):
    # Resolve competing claims nearest first, reconsidering both distances each tick.
    choices = []
    for boss in seekers:
        gap = hypot(player.x - boss.x, player.ground_y - boss.ground_y)
        for index, knife in enumerate(knives):
            distance = hypot(knife.x - boss.x, knife.ground_y - boss.ground_y)
            if distance < gap:
                choices.append((distance, boss, index))
    assigned, claimed = set(), set()
    for _, boss, index in sorted(choices, key=lambda choice: choice[0]):
        if boss not in assigned and index not in claimed:
            assigned.add(boss)
            claimed.add(index)
            yield boss, knives[index]


def _group_knife_targets(seekers, knives):
    for boss in seekers:
        if not knives:
            return
        nearest = min(knives, key=lambda item: hypot(item.x - boss.x, item.ground_y - boss.ground_y))
        knives.remove(nearest)
        yield boss, nearest


def update_knife_recovery(enemies, items, player, rng, *, by_distance=False):
    if not player.alive:
        return
    bosses = [e for e in enemies if isinstance(e, FinalBoss) and e.alive and same_floor(e, player)]
    if by_distance:
        candidates = [boss for boss in bosses if not boss.using_rifle and not boss.has_knife]
    else:
        candidates = _group_knife_seekers([boss for boss in bosses if not boss.has_rifle_ammo], player, rng)
    seekers = [boss for boss in candidates if not boss.knockback_started and not boss.falling_from_upper
               and boss.navigation_target is None and boss.state in ("IDLE", "WALK", "RUN")]
    if not seekers:
        return

    knives = [item for item in items if item.kind == "combat_knife" and item.grounded
              and not item.support_height and same_floor(item, player)]
    targets = (_nearer_knife_targets(seekers, knives, player) if by_distance
               else _group_knife_targets(seekers, knives))
    for boss, nearest in targets:
        if (abs(nearest.x - boss.x) <= config.WEAPON_PICKUP_RANGE
                and abs(nearest.ground_y - boss.ground_y) <= config.WEAPON_PICKUP_DEPTH):
            items.remove(nearest)
            boss.has_knife = True
            boss.knife_role = None
        else:
            boss.navigation_target = weapon_pickup_waypoint(boss, nearest, player)
