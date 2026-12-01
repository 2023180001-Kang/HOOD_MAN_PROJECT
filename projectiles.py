"""Ranged rounds with continuous collision and per-weapon flight/render profiles."""

from dataclasses import dataclass, field
from math import hypot, sqrt
from operator import itemgetter

import config
from collision import same_floor


@dataclass
class ResearcherBullet:
    x: float
    ground_y: float
    height: float
    facing: int
    floor: int = 0
    elapsed: float = 0.0
    spent: bool = False
    shooter: object = field(default=None, kw_only=True, repr=False, compare=False)
    impact_target: object = field(default=None, init=False, repr=False)
    impact_damage: int = field(default=0, init=False)
    deflected: bool = field(default=False, init=False)

    image_name = config.RESEARCHER_BULLET_IMAGE
    damage = config.RESEARCHER_DAMAGE
    half_width = config.RESEARCHER_BULLET_HALF_WIDTH
    half_height = config.RESEARCHER_BULLET_HALF_HEIGHT
    speed = config.RESEARCHER_BULLET_SPEED
    fps = config.RESEARCHER_BULLET_FPS
    straight_range = config.RESEARCHER_BULLET_STRAIGHT_RANGE
    gravity = config.RESEARCHER_BULLET_GRAVITY
    scale = config.RESEARCHER_BULLET_SCALE
    anchor_y = config.RESEARCHER_BULLET_ANCHOR_Y
    range_limited = False
    flight_x = None  # Straight rounds use their full speed along the facing direction.
    depth_speed = 0.0
    flight_height = 0.0
    hit_depth = config.ATTACK_DEPTH_TOLERANCE
    world_width = config.WORLD_WIDTH
    hit_targets = None  # Piercing projectiles remember targets for their entire flight.
    deflectable = True
    shakes_camera_on_impact = True
    staggers_player = False
    ricochet_peak_time = 0.04
    ricochet_shrink_time = 0.12
    ricochet_magnification = 2.5

    @property
    def display_scale(self):
        if not self.deflected:
            return self.scale
        if self.elapsed < self.ricochet_peak_time:
            highlight = self.elapsed / self.ricochet_peak_time
        else:
            time_after_peak = self.elapsed - self.ricochet_peak_time
            highlight = max(0.0, 1.0 - time_after_peak / self.ricochet_shrink_time)
        return self.scale * (1.0 + (self.ricochet_magnification - 1.0) * highlight)

    @property
    def y(self):
        return self.ground_y + self.height

    @property
    def frame(self):
        return int(self.elapsed * self.fps + 1e-9) % 8

    @property
    def impact_x(self):
        return self.x + self.facing * self.half_width

    @property
    def straight_duration(self):
        return self.straight_range / self.speed

    @property
    def falling(self):
        return not self.range_limited and self.elapsed + 1e-12 >= self.straight_duration

    @property
    def horizontal_speed(self):
        return self.speed if self.flight_x is None else self.flight_x

    @property
    def vy(self):
        if not self.falling:
            return self.flight_height
        return -self.gravity * max(0.0, self.elapsed - self.straight_duration)

    @property
    def horizontal_limits(self):
        return -self.half_width, self.world_width + self.half_width

    @property
    def finished(self):
        left, right = self.horizontal_limits
        return (self.spent or self.height <= self.half_height
                or self.x < left or self.x > right
                or (self.range_limited and self.elapsed + 1e-12 >= self.straight_duration))

    def _start_return_flight(self):
        # Facing supplies the horizontal sign. Reverse depth and height at contact too.
        vx, depth, vy = self.horizontal_speed, self.depth_speed, self.vy
        scale = self.speed / hypot(vx, depth, vy)
        self.flight_x = vx * scale
        self.depth_speed = -depth * scale
        self.flight_height = -vy * scale
        self.range_limited = True
        self.deflected = True

    def update(self, dt, targets, *, return_targets=(), on_impact=None, on_deflect=None,
               stop_at=float("inf"), on_travel=None):
        if self.finished:
            return False
        dt = max(0.0, dt)
        offset = 0.0
        dealt_damage = False
        while True:
            gravity = self.gravity if self.falling else 0.0
            vy = self.vy
            step = dt - offset
            range_time = float("inf")
            if not self.falling:
                # Split exactly at the range boundary, including a large update.
                step = min(step, self.straight_duration - self.elapsed)
                if self.range_limited:
                    range_time = self.straight_duration - self.elapsed
            ground_time = float("inf")
            if gravity:
                clearance = self.height - self.half_height
                impact_speed = sqrt(vy * vy + 2 * gravity * clearance)
                ground_time = ((impact_speed + vy) / gravity if vy > 0
                               else 2 * clearance / (impact_speed - vy))
                step = min(step, ground_time)
            elif vy < 0:
                ground_time = (self.height - self.half_height) / -vy
                step = min(step, ground_time)
            left, right = self.horizontal_limits
            edge_gap = right - self.x if self.facing > 0 else self.x - left
            speed_x = self.facing * self.horizontal_speed
            edge_time = edge_gap / abs(speed_x) if speed_x else float("inf")
            stop_time = min(ground_time, edge_time, range_time, stop_at - offset)
            step = min(step, stop_time)
            terminal = stop_time <= step + 1e-12
            travel = step
            parried = False
            candidates = self._flight_targets(targets, return_targets)
            for contact, target in self._contacts(candidates, step, offset, dt, gravity):
                # Ground/world contact wins a simultaneous tie.
                if terminal and contact >= step - 1e-12:
                    break
                if self.deflectable and not self.deflected and target.state == "SWORD_PARRY":
                    travel = contact
                    parried = True
                    break
                if self._apply_hit(target):
                    dealt_damage = dealt_damage or self.impact_damage > 0
                    if on_impact is not None:
                        x = self.impact_x + speed_x * contact
                        y = self.y + (vy + self.depth_speed) * contact - gravity * contact * contact / 2
                        on_impact(self, x, y)
                if self.spent:
                    travel = contact
                    break
            if on_travel is not None and (travel > 0 or not parried):
                on_travel(self, offset, travel, speed_x, vy, gravity)
            self.x += speed_x * travel
            self.ground_y += self.depth_speed * travel
            self.height += vy * travel - gravity * travel * travel / 2
            self.elapsed += travel
            if parried:
                self.facing *= -1
                self._start_return_flight()
                self.elapsed = 0.0
                if on_deflect is not None:
                    on_deflect(self)
                offset += travel
                continue
            if self.spent:
                return dealt_damage
            if terminal:
                if ground_time <= step + 1e-12:
                    self.height = self.half_height
                self.spent = True
                return dealt_damage
            offset += step
            if offset >= dt:
                return dealt_damage

    def _apply_hit(self, target):
        if self.hit_targets is None:
            self.spent = True
        else:
            self.hit_targets.add(target)
        registered = self._hit_target(target)
        self.impact_target = target
        self.impact_damage = target.last_hit_damage if registered else 0
        return registered

    def _hit_target(self, target):
        if self.deflected:
            return target.take_damage(self.damage)
        return target.receive_enemy_hit(self.damage, attacker=self.shooter, stagger=self.staggers_player)

    def _flight_targets(self, player, return_targets):
        if self.deflected:
            return return_targets
        return (player,) if player is not None else ()

    def _contacts(self, targets, duration, offset, tick_duration, gravity):
        contacts = []
        for target in targets:
            if self.hit_targets is not None and target in self.hit_targets:
                continue
            contact = self._contact_time(target, duration, offset, tick_duration, gravity)
            if contact is not None:
                contacts.append((contact, target))
        contacts.sort(key=itemgetter(0))
        return contacts

    def _contact_time(self, player, duration, offset, tick_duration, gravity):
        if not player.alive or not same_floor(self, player):
            return None
        # A just-emitted bullet exists at the end of this simulation tick only.
        # Never sweep the player through a projectile that did not exist yet.
        if tick_duration == 0:
            px, py, height = player.x, player.ground_y, player.jump_height
            vx = ground_vy = jump_vy = 0.0
        else:
            vx = (player.x - player.previous_x) / tick_duration
            ground_vy = (player.ground_y - player.previous_ground_y) / tick_duration
            jump_vy = (player.jump_height - player.previous_jump_height) / tick_duration
            px = player.previous_x + vx * offset
            py = player.previous_ground_y + ground_vy * offset
            height = player.previous_jump_height + jump_vy * offset
        half_width = (player.body.right - player.body.left) / 2 + self.half_width
        half_height = self.half_height
        axes = (
            (self.x - px, self.facing * self.horizontal_speed - vx, -half_width, half_width),
            (self.ground_y - py, self.depth_speed - ground_vy,
              -self.hit_depth, self.hit_depth),
        )
        enter, leave = 0.0, duration
        for start, velocity, low, high in axes:
            if abs(velocity) < 1e-12:
                if not low <= start <= high:
                    return None
                continue
            first, last = sorted(((low - start) / velocity, (high - start) / velocity))
            enter, leave = max(enter, first), min(leave, last)
            if enter > leave:
                return None
        # Height is quadratic during the fall. A straight endpoint sweep could
        # miss a real mid-arc hit or report contact on the chord, off the arc.
        relative_height, relative_vy = self.height - height, self.vy - jump_vy
        low, high = -half_height, player.body.top - player.body.bottom + half_height
        candidates = [enter]
        for boundary in (low, high):
            difference = relative_height - boundary
            if gravity == 0:
                if abs(relative_vy) > 1e-12:
                    candidates.append(-difference / relative_vy)
            else:
                discriminant = relative_vy * relative_vy + 2 * gravity * difference
                if discriminant >= -1e-12:
                    root = sqrt(max(0.0, discriminant))
                    candidates.extend(((relative_vy - root) / gravity,
                                       (relative_vy + root) / gravity))
        for candidate in sorted(candidates):
            if enter - 1e-12 <= candidate <= leave + 1e-12:
                time = min(leave, max(enter, candidate))
                value = relative_height + relative_vy * time - gravity * time * time / 2
                if low - 1e-9 <= value <= high + 1e-9:
                    return time
        return None


class PlayerProjectile(ResearcherBullet):
    """Resolve eligible enemy contacts in flight order, including coincident hits."""

    deflectable = False

    def _hit_target(self, enemy):
        return enemy.take_damage(self.damage)

    def _flight_targets(self, enemies, return_targets):
        return enemies


@dataclass
class PlayerPistolBullet(PlayerProjectile):
    damage = config.PLAYER_PISTOL_DAMAGE
    hit_targets: set = field(default_factory=set, init=False, repr=False, compare=False)


@dataclass
class ThrownWeaponProjectile(ResearcherBullet):
    """A thrown weapon that drops in its own lane when flight ends."""

    deflectable = False

    hit_targets: set = field(default_factory=set, init=False, repr=False, compare=False)

    speed = 840.0
    release_frame = config.THROWN_WEAPON_RELEASE_FRAME
    straight_range = 720.0
    gravity = 1200.0
    half_width = half_height = 20.0

    @classmethod
    def from_enemy(cls, enemy):
        forward, height = cls.release_offset
        return cls(enemy.x + enemy.facing * forward * config.SPRITE_SCALE, enemy.ground_y,
                   enemy.jump_height + height * config.SPRITE_SCALE, enemy.facing, enemy.floor,
                   shooter=enemy)

    @classmethod
    def warning_points(cls, enemy, world_width):
        preview = cls.from_enemy(enemy)
        preview.world_width = world_width
        interval = config.RESEARCHER_AIM_DOT_SPACING / preview.speed
        while not preview.finished:
            yield preview.x, preview.y
            preview.update(interval, None)

    @property
    def horizontal_limits(self):
        return config.DROP_ITEM_HALF_WIDTH, self.world_width - config.DROP_ITEM_HALF_WIDTH


class ThrownKnife(ThrownWeaponProjectile):
    weapon_kind = "combat_knife"
    image_name = config.KNIFE_PROJECTILE_IMAGE
    speed = 1200.0
    release_offset = (90, 118)
    half_width = config.KNIFE_PROJECTILE_CLIP[2] * config.KNIFE_PROJECTILE_SCALE / 2
    half_height = config.DROP_ITEM_BODY_HEIGHTS[weapon_kind] * config.DROP_ITEM_SCALE / 2


class KnifeProjectile(ThrownKnife, PlayerProjectile):
    damage = config.KNIFE_THROW_DAMAGE


class EnemyKnifeProjectile(ThrownKnife):
    deflectable = True
    damage = 40
    release_offset = (100, 112)


class SteelPipeProjectile(ThrownWeaponProjectile, PlayerProjectile):
    weapon_kind = "steel_pipe"
    image_name = config.PIPE_PROJECTILE_IMAGE
    damage = config.PIPE_THROW_DAMAGE
    release_offset = (108, 104)  # Grip at the outstretched hand in row six, cell five.
    half_width = config.PIPE_PROJECTILE_CLIP[2] * config.PIPE_PROJECTILE_SCALE / 2
    half_height = config.DROP_ITEM_BODY_HEIGHTS[weapon_kind] * config.DROP_ITEM_SCALE / 2


@dataclass
class BossRifleProjectile(ThrownWeaponProjectile, PlayerProjectile):
    weapon_kind = "boss_rifle"
    image_name = config.BOSS_RIFLE_THROW_IMAGE
    damage = config.BOSS_RIFLE_THROW_DAMAGE
    release_offset = (70, 111)
    half_width = 54 * config.SPRITE_SCALE
    half_height = config.STATIC_DROP_SPRITES[weapon_kind].display_size(grounded=True)[1] / 2
    rifle_ammo: int = field(default=0, kw_only=True)
    reserve_magazines: int = field(default=0, kw_only=True)


class SteelClubProjectile(ThrownWeaponProjectile, PlayerProjectile):
    weapon_kind = "steel_club"
    image_name = config.STEEL_CLUB_PROJECTILE_IMAGE
    damage = config.STEEL_CLUB_THROW_DAMAGE
    release_offset = (76, 103)


class ShieldProjectile(ThrownWeaponProjectile, PlayerProjectile):
    weapon_kind = "shield_item"
    image_name = config.SHIELD_PROJECTILE_IMAGE
    damage = config.SHIELD_THROW_DAMAGE
    release_offset = (70, 110)  # Outstretched hand in row eight, column five.
    half_width = 65 * config.SPRITE_SCALE
    half_height = config.THROWN_WEAPON_SPRITES[weapon_kind].rest_height / 2


class ThrownAxe(ThrownWeaponProjectile):
    weapon_kind = "axe"
    image_name = config.AXE_PROJECTILE_IMAGE
    half_height = config.THROWN_WEAPON_SPRITES["axe"].rest_height / 2


class AxeProjectile(ThrownAxe, PlayerProjectile):
    damage = config.AXE_THROW_DAMAGE
    release_offset = (56, 133)  # Put the grip at the extended hand in row 6, cell 5.


class EnemyAxeProjectile(ThrownAxe):
    deflectable = True
    staggers_player = True
    ricochet_speed = 480.0
    damage = config.AXE_ENEMY_THROW_DAMAGE
    release_offset = (108, 123)  # Extended hand in row seven, cell five.

    def _start_return_flight(self):
        self.deflected = True
        self.speed = self.ricochet_speed
        self.straight_range = config.AXE_RETURN_RANGE
        self.hit_depth = config.AXE_RETURN_HIT_DEPTH
        self.range_limited = True


class RifleBullet(ResearcherBullet):
    """AR round: level, range-limited flight; shared swept collision, no floor drop."""

    image_name = config.RIFLE_BULLET_IMAGE
    damage = config.AR_SOLDIER_DAMAGE
    half_width = config.RIFLE_BULLET_HALF_WIDTH
    half_height = config.RIFLE_BULLET_HALF_HEIGHT
    speed = config.RIFLE_BULLET_SPEED
    fps = config.RIFLE_BULLET_FPS
    straight_range = config.RIFLE_BULLET_RANGE
    scale = config.RIFLE_BULLET_SCALE
    anchor_y = config.RIFLE_BULLET_ANCHOR_Y
    range_limited = True


class PlayerRifleBullet(PlayerProjectile, RifleBullet):
    damage = config.PLAYER_RIFLE_DAMAGE


class SniperBullet(RifleBullet):
    image_name = config.SNIPER_BULLET_IMAGE
    damage = config.SNIPER_DAMAGE
    speed = 1500.0
    straight_range = 1800.0
    half_width, half_height = 15.0, 2.7
    scale = 0.02
    # Single supplied sprite; exclude transparent padding around the round.
    clip = (331, 218, 1510, 272)

    def aim_at(self, x, ground_y, height):
        dx, depth, rise = x - self.x, ground_y - self.ground_y, height - self.height
        length = hypot(dx, depth, rise)
        if length:
            self.flight_x = self.speed * abs(dx) / length
            self.depth_speed = self.speed * depth / length
            self.flight_height = self.speed * rise / length
            if dx:
                self.facing = 1 if dx > 0 else -1
