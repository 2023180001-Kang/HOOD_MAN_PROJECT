"""Short-lived, world-space combat effects; no display or actor references."""

from dataclasses import dataclass
from math import sqrt

import config


@dataclass
class SpriteAfterimage:
    image_name: str
    row: int
    frame: int
    x: float
    ground_y: float
    jump_height: float
    facing: int
    elapsed: float = 0.0

    @classmethod
    def from_player(cls, player):
        return cls(player.sprite_image, player.sprite_row, player.animation.frame,
                   player.x, player.ground_y, player.jump_height, player.facing)

    @property
    def y(self):
        return self.ground_y + self.jump_height

    def update(self, dt):
        self.elapsed += dt

    @property
    def opacity(self):
        return config.WEAPON_DIVE_AFTERIMAGE_OPACITY * max(
            0.0, 1 - self.elapsed / config.WEAPON_DIVE_AFTERIMAGE_DURATION)

    @property
    def finished(self):
        return self.elapsed + 1e-9 >= config.WEAPON_DIVE_AFTERIMAGE_DURATION


@dataclass
class HitEffect:
    x: float
    y: float
    facing: int
    elapsed: float = 0.0
    image_name: str = config.PUNCH_KICK_HIT_IMAGE
    size: float = config.HIT_EFFECT_SIZE
    on_shield: bool = False

    @classmethod
    def at_contact(cls, attack, body, facing, *, depth=0.0, image_name=config.PUNCH_KICK_HIT_IMAGE,
                   on_shield=False):
        return cls((max(attack.left, body.left) + min(attack.right, body.right)) / 2,
                   (max(attack.bottom, body.bottom) + min(attack.top, body.top)) / 2 + depth,
                   facing, image_name=image_name, on_shield=on_shield)

    def update(self, dt):
        self.elapsed += dt

    @property
    def frame(self):
        count = config.HIT_EFFECT_COLUMNS * config.HIT_EFFECT_ROWS
        return min(count - 1, int(self.elapsed * config.HIT_EFFECT_FPS + 1e-9))

    @property
    def finished(self):
        count = config.HIT_EFFECT_COLUMNS * config.HIT_EFFECT_ROWS
        return self.elapsed + 1e-9 >= count / config.HIT_EFFECT_FPS


def position_shield_impacts(effects, player):
    """Place all active block flashes just above the rim as the shield moves."""
    impacts = [effect for effect in effects if effect.on_shield]
    if not impacts:
        return
    if player.state != "GUARD":
        for effect in impacts:
            effect.on_shield = False
        return

    frame = min(player.animation.frame, config.SHIELD_GUARD_HOLD_FRAME)
    forward, above_feet = config.SHIELD_GUARD_TOP_CENTERS[frame]
    scale = config.SPRITE_SCALE
    center_x = player.x + forward * scale * player.facing
    bottom_y = player.y + above_feet * scale + 2  # Two screen pixels of clearance.
    width, height = config.SHIELD_IMPACT_AREA_SIZE
    count = len(impacts)
    rows = max(1, round(sqrt(count * height / width)))
    columns = (count + rows - 1) // rows
    size = min(width / columns, height / rows) * scale
    for i, effect in enumerate(impacts):
        row, col = divmod(i, columns)
        row_length = min(columns, count - row * columns)
        effect.x = center_x + (col - (row_length - 1) / 2) * size * player.facing
        effect.y = bottom_y + (row + 0.5) * size
        effect.size = size


@dataclass
class DamageNumber:
    x: float
    y: float
    damage: int
    elapsed: float = 0.0
    on_player: bool = False

    @classmethod
    def above_body(cls, body, damage, *, depth=0.0, on_player=False):
        return cls((body.left + body.right) / 2,
                   body.top + config.ENEMY_HP_BAR_GAP + config.ENEMY_HP_BAR_HEIGHT
                   + config.DAMAGE_NUMBER_GAP + depth, damage, on_player=on_player)

    def update(self, dt):
        self.elapsed += dt

    @property
    def display_y(self):
        progress = min(1.0, self.elapsed / config.DAMAGE_NUMBER_DURATION)
        return self.y + config.DAMAGE_NUMBER_RISE * progress

    @property
    def finished(self):
        return self.elapsed + 1e-9 >= config.DAMAGE_NUMBER_DURATION
