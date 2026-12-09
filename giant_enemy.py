"""Armored giant with a single close-range attack."""

import config
from enemy import Enemy


class GiantEnemy(Enemy):
    image_name = config.GIANT_ENEMY_IMAGE
    can_run = False
    max_hp = 500
    base_damage = 80
    death_drop_kind = None
    animations = {
        **config.ENEMY_ANIMATIONS,
        "RUN": (2, 13.0, True),
        "ATTACK": (3, config.ENEMY_MELEE_ATTACK_FPS, False),
        "HIT": (4, 12.0, False),
        "KNOCKBACK": (4, 12.0, False),
        "DYING": (5, 10.0, False),
        "DEAD": (5, 10.0, False),
        "CAR_HIT": (5, config.CAR_HIT_FPS, False),
    }

    @property
    def sprite_image(self):
        return self.image_name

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
