"""Shared world-space path for the hammer's warning, movement and contact."""

import config
from collision import Rect
from physics import clamp


DASH_DISTANCE = 560.0
DASH_DURATION = 0.4
DASH_CHARGE_TIME = 5.0


class DashLane(Rect):
    @classmethod
    def for_actor(cls, actor, facing):
        limits = actor.walkable.x_limits(actor.ground_y, actor.boundary_padding)
        end = clamp(actor.x + facing * DASH_DISTANCE, *limits)
        left, right = sorted((actor.x, end))
        _, bottom, _, top = actor.walkable.bounds
        return cls(left, max(bottom, actor.ground_y - config.ATTACK_DEPTH_TOLERANCE),
                   right, min(top, actor.ground_y + config.ATTACK_DEPTH_TOLERANCE))

    def x_at(self, facing, elapsed):
        start, end = (self.left, self.right) if facing > 0 else (self.right, self.left)
        return start + (end - start) * min(1.0, elapsed / DASH_DURATION)

    def swept_box(self, actor):
        if actor.previous_x == actor.x:
            return None
        body = actor.body
        half_width = (body.right - body.left) / 2
        return Rect(max(self.left, min(actor.previous_x, actor.x) - half_width), body.bottom,
                    min(self.right, max(actor.previous_x, actor.x) + half_width), body.top)
