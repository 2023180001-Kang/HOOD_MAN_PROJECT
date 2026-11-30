"""Single-screen practice room with weapons placed on the supplied table."""

from dataclasses import dataclass

import config
from ar_soldier import ARSoldier
from axe_enemy import AxeEnemy
from combat import STRONG_MOVES, moves_for_weapon
from drop_items import DropItem
from effects import DamageNumber
from enemy import Enemy
from enemy02 import Enemy02
from final_boss import FinalBoss
from giant_enemy import GiantEnemy
from hammer_enemy import HammerEnemy
from physics import clamp
from player import Player
from projectiles import PlayerProjectile
from researcher import Researcher
from shield_soldier import ShieldSoldier
from sniper import Sniper
from stage import Stage
from sword_enemy import SwordEnemy
from walkable import WalkableArea


@dataclass(frozen=True)
class PracticeOpponent:
    name: str
    enemy_type: type[Enemy]
    training_type: type[Enemy]
    attack_labels: tuple[tuple[str, str], ...]


class TrainingAttacks:
    selected_attack = None

    def load_attack_settings(self, applied):
        self.applied_damage = applied
        self.damage_overrides.update(applied)

    def edit_attack(self, action):
        choices = list(self.attack_choices)
        key = self.selected_attack if self.selected_attack in choices else choices[0]
        if action in ("previous", "next"):
            step = 1 if action == "next" else -1
            self.selected_attack = choices[(choices.index(key) + step) % len(choices)]
        elif action == "reset":
            self.damage_overrides.pop(key, None)
        elif action == "apply":
            if self.damage_for(key) == self.base_damage_for(key):
                self.applied_damage.pop(key, None)
            else:
                self.applied_damage[key] = self.damage_for(key)
        else:
            self.damage_overrides[key] = max(1, self.damage_for(key) + action)


class TrainingPlayer(TrainingAttacks, Player):
    unlimited_magazines = True

    @property
    def attack_choices(self):
        choices = {}
        if self.weapon in config.FIREARM_MAGAZINE_SIZES:
            choices[self.weapon] = f"A {config.WEAPON_NAMES[self.weapon]} 사격"
        for key, move in moves_for_weapon(self.weapon).items():
            if key == "combat_s" and self.weapon in ("pistol", "ar_rifle"):
                continue  # S toggles facing with a firearm equipped.
            choices[move] = f"{move.key.upper()} {move.name}"
        dive = moves_for_weapon(self.weapon, double_jump=True)["combat_d"]
        if dive.jump_attack:
            choices[dive] = f"D {dive.name}"
        for move in STRONG_MOVES.values():
            choices[move] = f"{move.key.upper()} {move.name}"
        return choices

    def __init__(self, room):
        super().__init__()
        self.room = room

    def _apply_damage(self, damage):
        self.last_hit_damage = damage
        self.hp = max(1, self.hp - damage)
        self.room.damage_numbers.append(DamageNumber.above_body(
            self.body, damage, depth=self.ground_y - config.GROUND_Y, on_player=True))

    def adjust_hp(self, delta):
        if delta > 0:
            self.max_hp += delta
        self.hp = clamp(self.hp + delta, 1, self.max_hp)

    def restore_hp(self):
        self.hp = self.max_hp


class TrainingTarget(TrainingAttacks, Enemy):
    """Keep each opponent in place and use its native close-range attack."""

    uses_melee_slots = False
    uses_ranged_spacing = False
    blocks_movement = False
    practice_reach = config.ENEMY_ATTACK_REACH + config.PLAYER_HALF_WIDTH

    @property
    def attack_choices(self):
        return dict(self.opponent.attack_labels)

    def __init__(self, opponent, x, facing, ground_y):
        self.opponent = opponent
        super().__init__(x, facing, ground_y=ground_y)

    def adjust_hp(self, delta):
        new_max = max(1, self.max_hp + delta)
        self.hp = max(1, self.hp + new_max - self.max_hp)
        self.max_hp = new_max

    def restore_hp(self):
        self.max_hp = self.opponent.enemy_type.max_hp
        self.hp = self.max_hp

    def take_damage(self, damage):
        self.last_hit_damage = damage
        self.hp = max(1, self.hp - damage)
        self.animation.set_state("HIT")
        self.animation.elapsed = 0.0
        return True

    def take_strong_hit(self, move, direction):
        self.take_damage(move.damage)
        self.animation.set_state("HIT")
        return True

    def _update_ai(self, dt, player):
        dx = player.x - self.x
        nearby = (abs(dx) < self.practice_reach
                  and abs(player.ground_y - self.ground_y) <= config.ATTACK_DEPTH_TOLERANCE)
        if self.state == "ATTACK" and (not nearby or dx * self.facing < 0):
            self.stop()
        if self.state != "IDLE":
            super()._update_ai(dt, player)
            return
        self.cooldown = max(0.0, self.cooldown - dt)
        if nearby and self.cooldown == 0:
            if dx:
                self.facing = 1 if dx > 0 else -1
            self.start_attack()
        else:
            self.animation.update(dt)


class TrainingThug(TrainingTarget):
    pass


class TrainingDualClub(TrainingTarget, Enemy02):
    pass


class TrainingSwordEnemy(TrainingTarget, SwordEnemy):
    pass


class TrainingAxe(TrainingTarget, AxeEnemy):
    def take_damage(self, damage):
        self.interrupt_throw_windup()
        self.abandon_axe_recovery()
        return super().take_damage(damage)

    def _update_ai(self, dt, player):
        if (self.navigation_target is not None
                or (self.state == "ATTACK" and self.attack_kind == "throw")):
            AxeEnemy._update_ai(self, dt, player)
        else:
            if self.state in ("WALK", "RUN"):
                self.stop()
            if self.state == "IDLE" and self.try_start_throw(player):
                return
            super()._update_ai(dt, player)


class TrainingShield(ShieldSoldier, TrainingTarget):
    pass


class TrainingGunner(TrainingTarget):
    practice_reach = 200

    def _update_ai(self, dt, player):
        # Keep a point-blank shot from starting on the far side of the player.
        gap = abs(player.x - self.x)
        self.muzzle_x = min(type(self).muzzle_x, max(0, gap - self.projectile_type.half_width))
        super()._update_ai(dt, player)


class TrainingResearcher(TrainingGunner, Researcher):
    @property
    def practice_reach(self):
        return TrainingTarget.practice_reach if self.attack_kind == "punch" else TrainingGunner.practice_reach


class TrainingARSoldier(TrainingGunner, ARSoldier):
    pass


class TrainingFinalBoss(TrainingTarget, FinalBoss):
    warn_knife_throw = False
    # Exercise the full encounter while keeping the room's HP controls.
    _update_ai = FinalBoss._update_ai

    def take_damage(self, damage):
        self.interrupt_rifle()
        return super().take_damage(damage)


class TrainingSniper(TrainingTarget, Sniper):
    _update_ai = Sniper._update_ai


class TrainingHammer(TrainingTarget, HammerEnemy):
    _update_ai = HammerEnemy._update_ai

    def take_damage(self, damage):
        self.interrupt_dash_windup()
        return super().take_damage(damage)


class TrainingGiant(TrainingTarget, GiantEnemy):
    _update_ai = GiantEnemy._update_ai


HAMMER_OPPONENT = PracticeOpponent("망치", HammerEnemy, TrainingHammer,
                                   (("swing", "망치 휘두르기"), ("dash", "대시")))
GIANT_OPPONENT = PracticeOpponent("자이언트", GiantEnemy, TrainingGiant, (("basic", "근접 공격"),))
GROUP_SUMMONS = {f"spawn_{kind}_{n}": (opponent, n)
                 for kind, opponent in (("hammer", HAMMER_OPPONENT), ("giant", GIANT_OPPONENT))
                 for n in config.SPAWN_COUNTS}
OPPONENTS = (
    PracticeOpponent("쇠몽둥이", Enemy, TrainingThug, (("basic", "몽둥이 타격"),)),
    PracticeOpponent("쌍몽둥이", Enemy02, TrainingDualClub, (("clubs", "타격"), ("slam", "내려찍기"))),
    PracticeOpponent("도끼", AxeEnemy, TrainingAxe, (("swing", "휘두르기"), ("throw", "투척"),
                                                   ("punch", "주먹"), ("kick", "발차기"))),
    PracticeOpponent("권총", Researcher, TrainingResearcher, (("shot", "권총 사격"), ("punch", "맨주먹"))),
    PracticeOpponent("방패", ShieldSoldier, TrainingShield, (("basic", "방패 타격"),)),
    PracticeOpponent("AR 소총", ARSoldier, TrainingARSoldier, (("shot", "소총 사격"),)),
    PracticeOpponent("검병", SwordEnemy, TrainingSwordEnemy, (("slash", "베기"), ("slam", "내려찍기"))),
    PracticeOpponent("최종 인간 병기", FinalBoss, TrainingFinalBoss,
                     (("shot", "소총 사격"), ("punch", "주먹"), ("kick", "발차기"), ("stab", "단검 찌르기"),
                      ("throw", "단검 투척"), ("slam", "도약 내려찍기"), ("air_slam", "공중 타격"))),
    PracticeOpponent("저격수", Sniper, TrainingSniper, (("shot", "저격"),)),
)
SELECTION_KEYS = {f"spawn_{i}": opponent for i, opponent in enumerate(OPPONENTS, 1)}


class TrainingRoom(Stage):
    image_name = config.TRAINING_ROOM_IMAGE
    width = config.SCREEN_WIDTH
    camera_y_bounds = (0, 0)
    arrow_sides = ()
    table_slots = dict(config.TRAINING_TABLE_ITEMS)

    def __init__(self, *, enemy_starting_hp=None, enemy_starting_damage=None):
        super().__init__(walkable=WalkableArea.rectangle(*config.TRAINING_FLOOR), drop_items=[],
                         enemy_starting_hp=enemy_starting_hp, enemy_starting_damage=enemy_starting_damage)
        self.selected_opponent = OPPONENTS[0]
        for kind in self.table_slots:
            self.place_on_table(kind)

    def can_return_to_table(self, player, kind):
        left, right = config.TRAINING_TABLE_X_BOUNDS
        return (kind in self.table_slots and player.grounded and left <= player.x <= right
                and abs(player.ground_y - config.TRAINING_TABLE_APPROACH_Y) <= config.WEAPON_PICKUP_DEPTH)

    def place_on_table(self, kind, pistol_ammo=None, rifle_ammo=None, reserve_magazines=None):
        approach = config.TRAINING_TABLE_APPROACH_Y
        item = DropItem(kind, self.table_slots[kind], approach, pistol_ammo=pistol_ammo, rifle_ammo=rifle_ammo,
                        support_height=config.TRAINING_TABLE_SURFACE_Y - approach, reserve_magazines=reserve_magazines)
        self.drop_items.append(item)
        return item

    @property
    def target(self):
        return self.enemies[0] if self.enemies else None

    def handle_target_input(self, controls, player):
        for key in controls.take_presses((*SELECTION_KEYS, *GROUP_SUMMONS, "training_target")):
            if key == "training_target":
                if player.alive:
                    self.summon_target(player)
            elif key in GROUP_SUMMONS:
                if player.alive:
                    self.selected_opponent, count = GROUP_SUMMONS[key]
                    self.summon_target(player, count)
            else:
                self.selected_opponent = SELECTION_KEYS[key]

    def summon_target(self, player, count=1):
        opponent = self.selected_opponent
        left, right = self.walkable.x_limits(player.ground_y, opponent.training_type.boundary_padding)
        # Keep ordinary targets within reach. Give hammers room to demonstrate the dash.
        first_distance = 220 if opponent is HAMMER_OPPONENT else 92
        distances = range(first_distance, self.width, 70)
        positions = ((player.x + side * distance, -side) for distance in distances
                     for side in (player.facing, -player.facing))
        targets = []
        for x, facing in positions:
            if not left <= x <= right:
                continue
            target = opponent.training_type(opponent, x, facing, player.ground_y)
            target.hp, target.max_hp = self.spawner.starting_health_for(opponent.enemy_type)
            target.load_attack_settings(self.spawner.starting_damage.setdefault(opponent.enemy_type, {}))
            targets.append(target)
            if len(targets) == count:
                break
        self.projectiles[:] = [shot for shot in self.projectiles if isinstance(shot, PlayerProjectile)]
        self.enemies[:] = targets
