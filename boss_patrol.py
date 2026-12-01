"""The four guards stationed in the demonstration boss room."""

from math import hypot

import config
from collision import same_floor
from final_boss import FinalBoss
from physics import approach


class DemoBossGuard(FinalBoss):
    sight_radius = 300.0
    patrol_half_width = 160.0

    def start_patrol(self, x, ground_y, direction):
        self.x, self.ground_y = self.walkable.project(x, ground_y, self.boundary_padding)
        self.previous_x, self.previous_ground_y = self.x, self.ground_y
        self.patrol_bounds = self.x - self.patrol_half_width, self.x + self.patrol_half_width
        self.facing = self.patrol_direction = direction
        self.patrol_role = "patrol"

    def _update_ai(self, dt, player):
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


def spawn_boss_patrol(spawner, elapsed):
    guards = spawner.spawn(4, elapsed, enemy_type=FinalBoss, variant=DemoBossGuard)
    left, bottom, right, top = spawner.walkable.bounds
    for index, guard in enumerate(guards):
        x = left + (index + 0.5) * (right - left) / len(guards)
        lane = 0.38 if index % 2 == 0 else 0.62
        guard.start_patrol(x, bottom + lane * (top - bottom), 1 if index % 2 == 0 else -1)
        guard.encounter_member = True
    return guards
