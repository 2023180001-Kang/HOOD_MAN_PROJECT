"""Requested enemy batches at map edges/open doors, independent of the camera."""

import random
from dataclasses import dataclass
from itertools import count

import config
from enemy import Enemy
from walkable import WalkableArea, default_area


@dataclass(frozen=True)
class SpawnPoint:
    x: float
    ground_y: float
    floor: int
    walkable: WalkableArea
    source: tuple


def attack_speed_for_spawn(index):
    """Binary radical-inverse order spreads unique rates across a bounded range."""
    ordinal = index + 1
    fraction, weight = 0.0, 0.5
    while ordinal:
        fraction += (ordinal & 1) * weight
        ordinal >>= 1
        weight *= 0.5
    low, high = config.ENEMY_ATTACK_SPEED_RANGE
    return low + (high - low) * fraction


class SpawnManager:
    def __init__(self, *, rng=None, walkable=None, attack_sequence=None, spawn_area=None,
                 enemy_type=Enemy, extra_sources=None, starting_hp=None, starting_damage=None):
        self.rng = random.Random() if rng is None else rng
        self.spawned_count = 0
        self.next_edge = -1
        self.walkable = default_area() if walkable is None else walkable
        self.spawn_area = self.walkable if spawn_area is None else spawn_area
        self.attack_sequence = count() if attack_sequence is None else attack_sequence
        self.enemy_type = enemy_type
        self.extra_sources = extra_sources
        self.starting_hp = {} if starting_hp is None else starting_hp
        self.starting_damage = {} if starting_damage is None else starting_damage

    def starting_health_for(self, enemy_type):
        return self.starting_hp.get(enemy_type, (enemy_type.max_hp, enemy_type.max_hp))

    def starting_damage_for(self, kind, enemy_type=None):
        enemy_type = self.enemy_type if enemy_type is None else enemy_type
        return self.starting_damage.get(enemy_type, {}).get(kind, enemy_type.base_damage_for(kind))

    def spawn(self, count, elapsed, *, enemy_type=None, variant=None, alternate_edges=False):
        if enemy_type is None:
            enemy_type = self.enemy_type
        actor_type = variant or enemy_type  # Variants share their base fighter's training settings.
        enemies = []
        sources = ()
        if not alternate_edges and self.extra_sources is not None:
            sources = tuple(self.extra_sources())
        for _ in range(count):
            # Two edge entries plus each fully opened, in-world door instance.
            point = self.rng.choice((None, None, *sources)) if sources else None
            if point is None:
                if alternate_edges:
                    # Continue across key presses, including repeated single summons.
                    side = self.next_edge
                    self.next_edge = -side
                else:
                    side = self.rng.choice((-1, 1))
                x = (config.ENEMY_HALF_WIDTH if side < 0
                     else config.WORLD_WIDTH - config.ENEMY_HALF_WIDTH)
                _, bottom, _, top = self.spawn_area.bounds
                ground_y = self.rng.uniform(bottom, top)
                x, ground_y = self.spawn_area.project(x, ground_y, enemy_type.boundary_padding)
                floor, area, source = 0, self.walkable, ("edge", side)
                facing = -side
            else:
                x, ground_y = point.walkable.project(point.x, point.ground_y,
                                                     enemy_type.boundary_padding)
                floor, area, source = point.floor, point.walkable, point.source
                facing = 1 if x < config.WORLD_WIDTH / 2 else -1
            run_speed = config.ENEMY_RUN_SPEEDS[self.spawned_count % len(config.ENEMY_RUN_SPEEDS)]
            attack_speed = attack_speed_for_spawn(next(self.attack_sequence))
            # Copy, rather than share or advance, the spawn RNG. Combat draws
            # must not change later spawn sides/depths or another enemy's moves.
            enemy_rng = random.Random()
            enemy_rng.setstate(self.rng.getstate())
            enemy = actor_type(x, facing=facing, spawned_at=elapsed, run_speed=run_speed,
                               ground_y=ground_y, attack_speed=attack_speed, rng=enemy_rng)
            enemy.hp, enemy.max_hp = self.starting_health_for(enemy_type)
            enemy.damage_overrides.update(self.starting_damage.get(enemy_type, {}))
            enemy.floor, enemy.walkable, enemy.spawn_source = floor, area, source
            if enemy.formation_ground_min is not None:
                # City pavement height belongs to this map, not the old y=100 line.
                enemy.formation_ground_min = self.spawn_area.bounds[1]
            enemies.append(enemy)
            self.spawned_count += 1
        return enemies
