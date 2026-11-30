"""Sword fighter that slashes on midair contact or strikes on landing."""

import config
from enemy02 import Enemy02


class SwordEnemy(Enemy02):
    death_drop_kind = "sword"
    image_name = config.SWORD_ENEMY_IMAGE
    attacks = config.SWORD_ENEMY_ATTACKS
    basic_attack = "slash"
    airborne_frames = (2, 3, 4, 5)
    boundary_padding = 96.0  # Includes the blade at full extension.
    formation_ground_min = None

    @property
    def swing_sound(self):
        if self.state != "ATTACK" or self.staircase is not None or self.falling_from_upper:
            return None
        if self.attack_kind == "slam" and self.leap_phase != "LANDING":
            return None
        if self.animation.frame >= self.attack_active_frames[0] - 1:
            return "sword"
        return None
