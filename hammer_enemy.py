"""Hammer fighter summoned with H and a number."""

import config
from enemy import Enemy


class HammerEnemy(Enemy):
    image_name = config.HAMMER_ENEMY_IMAGE
    max_hp = 300
    death_drop_kind = None
    attack_kind = "swing"
    attacks = {"swing": (4, 50)}
    animations = {
        **config.ENEMY_ANIMATIONS,
        "DYING": (7, 10.0, False),
        "DEAD": (7, 10.0, False),
        "CAR_HIT": (7, config.CAR_HIT_FPS, False),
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
