"""The four guards stationed in the demonstration boss room."""

from itertools import cycle
from math import hypot

import config
from collision import same_floor
from final_boss import FinalBoss
from physics import approach
from projectiles import RifleBullet


class DemoBossGuard(FinalBoss):
    sight_radius = 300.0
    patrol_half_width = 160.0
    animations = {**FinalBoss.animations, "RIFLE_RECOIL": FinalBoss.animations["FIRE"]}

    def start_patrol(self, x, ground_y, direction, alert_patrol):
        self.x, self.ground_y = self.walkable.project(x, ground_y, self.boundary_padding)
        self.previous_x, self.previous_ground_y = self.x, self.ground_y
        self.patrol_bounds = self.x - self.patrol_half_width, self.x + self.patrol_half_width
        self.facing = self.patrol_direction = direction
        self.patrol_role = "patrol"
        self.alert_patrol = alert_patrol
        self.melee_sequence = cycle(("punch", "kick", "stab"))

    @property
    def using_rifle(self):
        return self.patrol_role == "ranged"

    @property
    def uses_melee_slots(self):
        return self.patrol_role == "melee"

    def take_damage(self, damage):
        applied = super().take_damage(damage)
        if applied and self.patrol_role == "patrol":
            self.alert_patrol(self)
        return applied

    def take_projectile(self):
        shot = super().take_projectile()
        if isinstance(shot, RifleBullet):
            elapsed = self.animation.elapsed
            self.animation.set_state("RIFLE_RECOIL")
            self.animation.elapsed = elapsed
            self.patrol_role = "melee"
        return shot

    def _update_ai(self, dt, player):
        if self.state == "RIFLE_RECOIL" and self.alive and player.alive:
            self.animation.update(dt)
            if self.animation.finished:
                self.stop()
            return
        if (self.patrol_role != "patrol" or not self.alive or not player.alive
                or self.state not in ("IDLE", "WALK", "RUN")):
            super()._update_ai(dt, player)
            return
        dx = player.x - self.x
        if same_floor(self, player) and hypot(dx, player.ground_y - self.ground_y) <= self.sight_radius:
            self.stop()
            if dx:
                self.facing = 1 if dx > 0 else -1
        else:
            self.facing = self.patrol_direction
            end = self.patrol_bounds[1 if self.facing > 0 else 0]
            self.vx = self.facing * config.ENEMY_SPEED
            self.x = approach(self.x, end, config.ENEMY_SPEED * dt)
            if self.x == end:
                self.patrol_direction *= -1
            self.animation.set_state("WALK")
        self.animation.update(dt)


def spawn_boss_patrol(world):
    guards = world.spawner.spawn(4, world.elapsed, enemy_type=FinalBoss, variant=DemoBossGuard)

    def alert_patrol(target):
        # Use the current player even if another map was retried between visits.
        player = world.player
        distances = {guard: hypot(guard.x - player.x, guard.ground_y - player.ground_y)
                     for guard in guards if guard.alive or guard is target}
        nearest = min(distances, key=distances.get)
        for guard, distance in distances.items():
            close = guard is nearest or distance <= config.ENEMY_FORMATION_DISTANCE
            guard.patrol_role = "melee" if close else "ranged"

    left, bottom, right, top = world.stage.walkable.bounds
    for index, guard in enumerate(guards):
        x = left + (index + 0.5) * (right - left) / len(guards)
        lane = 0.38 if index % 2 == 0 else 0.62
        guard.start_patrol(x, bottom + lane * (top - bottom), 1 if index % 2 == 0 else -1, alert_patrol)
        guard.encounter_member = True
    return guards
