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

    def start_patrol(self, x, ground_y, direction):
        self.x, self.ground_y = self.walkable.project(x, ground_y, self.boundary_padding)
        self.previous_x, self.previous_ground_y = self.x, self.ground_y
        self.patrol_bounds = self.x - self.patrol_half_width, self.x + self.patrol_half_width
        self.facing = self.patrol_direction = direction
        self.patrol_role = "patrol"
        self.melee_sequence = cycle(("punch", "kick", "stab"))

    @property
    def using_rifle(self):
        return self.patrol_role == "ranged"

    @property
    def uses_melee_slots(self):
        return self.patrol_role == "melee"

    @property
    def aim_line(self):
        if self.state != "AIM":
            return None
        x, lane, height, _ = self.shot_origin
        target_x, target_lane = self.volley_target
        return x, lane + height, target_x, target_lane + height

    def interrupt_rifle(self):
        if self.using_rifle:
            self.patrol_role = "melee"
        super().interrupt_rifle()

    def take_projectile(self):
        shot = super().take_projectile()
        if isinstance(shot, RifleBullet):
            x, lane, _, _ = self.shot_origin
            dx, dy = self.volley_target[0] - x, self.volley_target[1] - lane
            distance = hypot(dx, dy)
            if distance:
                shot.flight_x = shot.speed * abs(dx) / distance
                shot.depth_speed = shot.speed * dy / distance
                shot.straight_range = max(shot.straight_range, distance)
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
        if (self.patrol_role not in ("patrol", "alerted") or not self.alive or not player.alive
                or self.state not in ("IDLE", "WALK", "RUN")):
            super()._update_ai(dt, player)
            return
        if self.patrol_role == "alerted" or player.active_move is not None or player.state == "SHOOT":
            self.patrol_role = "ranged"
            self.volley_target = player.x, player.ground_y
            self._aim_at(player)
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


def alert_patrol_on_pass(stage, player):
    """Check the resolved movement of both actors so a blocked approach is not a pass."""
    leader = stage.boss_patrol_leader
    if leader is None or not same_floor(player, leader):
        return
    before = player.previous_x - leader.previous_x
    after = player.x - leader.x
    passed_right = player.x > player.previous_x and before <= 0 < after
    passed_left = player.x < player.previous_x and before >= 0 > after
    if passed_right or passed_left:
        for guard in stage.enemies:
            if isinstance(guard, DemoBossGuard) and guard.patrol_role == "patrol":
                guard.patrol_role = "alerted"
        stage.boss_patrol_leader = None


def spawn_boss_patrol(world):
    guards = world.spawner.spawn(4, world.elapsed, enemy_type=FinalBoss, variant=DemoBossGuard)

    left, bottom, right, top = world.stage.walkable.bounds
    for index, guard in enumerate(guards):
        x = left + (index + 0.5) * (right - left) / len(guards)
        lane = 0.38 if index % 2 == 0 else 0.62
        guard.start_patrol(x, bottom + lane * (top - bottom), 1 if index % 2 == 0 else -1)
        guard.encounter_member = True
    player = world.player
    nearest = min(guards, key=lambda guard: hypot(guard.x - player.x, guard.ground_y - player.ground_y))
    nearest.patrol_role = "melee"
    world.stage.boss_patrol_leader = nearest
    return guards
