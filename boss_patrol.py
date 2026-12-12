"""Opening volley and melee reinforcements in the demonstration boss room."""

from math import hypot

import config
from collision import same_floor
from final_boss import FinalBoss
from projectiles import EnemyKnifeProjectile, RifleBullet


class DemoBossGuard(FinalBoss):
    animations = {**FinalBoss.animations, "RIFLE_RECOIL": FinalBoss.animations["FIRE"]}

    def deploy(self, x, ground_y, player, *, scout):
        self.x, self.ground_y = self.walkable.project(x, ground_y, self.boundary_padding)
        self.previous_x, self.previous_ground_y = self.x, self.ground_y
        self.encounter_member = True
        self.facing = 1 if player.x > self.x else -1
        if scout:
            self.volley_target = player.x, player.ground_y
            self._aim_at(player)

    @property
    def using_rifle(self):
        # Only scouts enter AIM, once at deployment. After firing or interruption
        # both groups use the normal boss melee AI.
        return self.state in ("AIM", "FIRE")

    @property
    def aim_line(self):
        if self.state != "AIM":
            return None
        x, lane, height, _ = self.shot_origin
        target_x, target_lane = self.volley_target
        return x, lane + height, target_x, target_lane + height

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
        return shot

    def _update_ai(self, dt, player):
        if self.state == "RIFLE_RECOIL" and self.alive and player.alive:
            self.animation.update(dt)
            if self.animation.finished:
                self.stop()
                # A scout with a clear lane can throw before closing for melee.
                ahead = (player.x - self.x) * self.facing
                if (self.has_knife and same_floor(self, player)
                        and abs(player.ground_y - self.ground_y) <= EnemyKnifeProjectile.hit_depth
                        and config.ENEMY_ATTACK_REACH + config.PLAYER_HALF_WIDTH <= ahead
                        <= EnemyKnifeProjectile.straight_range):
                    self._start_move("throw")
            return
        super()._update_ai(dt, player)


def spawn_boss_patrol(world, *, scouts):
    guards = world.spawner.spawn(config.DEMO_BOSS_GROUP_SIZE, world.elapsed,
                                 enemy_type=FinalBoss, variant=DemoBossGuard)
    _, bottom, right, top = world.stage.walkable.bounds
    for index, guard in enumerate(guards):
        # Stagger scouts near the entrance. Reinforcements run in from the map boundary.
        x = config.STAGE_ENTRY_MARGIN + 340 + index * 120 if scouts else right
        lane = (index + 1) / (len(guards) + 1)
        guard.spawn_source = ("scout" if scouts else "reinforcement", index)
        guard.deploy(x, bottom + lane * (top - bottom), world.player, scout=scouts)
    return guards
