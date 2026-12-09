"""Screen-fixed controls/HP and world-space enemy health/damage feedback."""

from math import ceil, floor, hypot

import config
from combat import STRONG_MOVES, SWORD_PARRY_STRIKE, moves_for_weapon
from death_screen import DeathScreen
from final_boss import FinalBoss
from hammer_enemy import HammerEnemy
from hammer_dash import DASH_CHARGE_TIME
from physics import clamp
from sword_enemy import SwordEnemy
from training_room import OPPONENTS


PLAYER_BOUNDS_COLOR = (80, 220, 255)
ENEMY_BOUNDS_COLOR = (255, 185, 70)
STAIR_BOUNDS_COLOR = (180, 255, 150)
SHIELD_GUARD_HELP = (f"S 방어 {config.SHIELD_GUARD_DURATION:g}초 · 재입력 해제 · "
                     f"대기 {config.SHIELD_GUARD_COOLDOWN:g}초")
# Button actions and screen-space bounds.
ENEMY_HP_BUTTONS = ((-10, (1064, 394, 1138, 427)), (10, (1148, 394, 1230, 427)),
                    ("restore", (986, 352, 1140, 385)), ("apply", (1148, 352, 1230, 385)))
PLAYER_HP_BUTTONS = ((-10, (364, 449, 437, 482)), (10, (447, 449, 520, 482)),
                     ("restore", (530, 449, 680, 482)), ("apply", (690, 449, 762, 482)))
HP_BUTTON_LABELS = {-10: ("-10", 15), 10: ("+10", 15),
                    "restore": ("HP 전체 복구", 45), "apply": ("적용", 15)}
ATTACK_BUTTONS = (("previous", "◀ 이전", 12, 106), ("next", "다음 ▶", 114, 208),
                  (-1, "-1", 220, 286), (1, "+1", 294, 360),
                  ("reset", "기본값", 374, 480), ("apply", "적용", 488, 606))
PLAYER_EDITOR_X, ENEMY_EDITOR_X = 12, 646
OPPONENT_SLOT_EDGES = (207, 312, 391, 467, 559, 668, 733, 876, 958)


def firearm_ammo_label(player):
    reserves = "무제한" if player.unlimited_magazines else f"{player.reserve_magazines}개"
    return (f"{player.firearm_ammo} / {config.FIREARM_MAGAZINE_SIZES[player.weapon]}"
            f" · 예비 탄창 {reserves}")


def firearm_controls(player):
    if player.weapon == "boss_rifle":
        return "A 유지 연사", f"S 소총 던지기 ({player.damage_for(player.moves['combat_s'])})"
    fire = "A 유지 연사" if player.weapon == "ar_rifle" else "A 사격"
    turn = "S 방향 고정 해제" if player.firearm_facing_locked else "S 방향 고정"
    return fire, turn


class UI:
    def __init__(self):
        self.death_screen = DeathScreen()
        self.details_visible = True
        self.floor_bounds_visible = False
        self._hp_player = None
        self._hp = config.MAX_HP
        self.damage_hp = float(config.MAX_HP)
        self._damage_start_hp = self.damage_hp
        self._damage_elapsed = 0.0

    def update(self, dt, player):
        """Keep the blue fill immediate while a red damage trail catches up."""
        self.death_screen.update(dt, player.alive)
        hp = clamp(player.hp, 0, player.max_hp)
        if player is not self._hp_player or hp > self._hp:
            # A new player (F5) or healing must not retain an old damage trail.
            self._hp_player = player
            self._hp = hp
            self.damage_hp = self._damage_start_hp = float(hp)
            self._damage_elapsed = 0.0
            return
        if hp < self._hp:
            # Consecutive hits extend the red segment without jumping its end.
            self.damage_hp = self._damage_start_hp = max(self.damage_hp, self._hp)
            self._hp = hp
            self._damage_elapsed = 0.0
            return
        if self.damage_hp <= hp:
            return
        self._damage_elapsed += max(0.0, dt)
        if self._damage_elapsed + 1e-9 >= config.HP_DAMAGE_HOLD + config.HP_DAMAGE_DURATION:
            self.damage_hp = float(hp)
            return
        progress = clamp((self._damage_elapsed - config.HP_DAMAGE_HOLD)
                         / config.HP_DAMAGE_DURATION, 0.0, 1.0)
        self.damage_hp = hp + (self._damage_start_hp - hp) * (1 - progress) ** 2

    def draw_floor_bounds(self, world, camera_x, camera_y):
        """Outline actual foot limits on the floor, independently of jump height."""
        if not self.floor_bounds_visible:
            return
        import pico2d

        outlines = (
            (world.player.boundary_padding, PLAYER_BOUNDS_COLOR, False),
            (world.stage.spawner.enemy_type.boundary_padding, ENEMY_BOUNDS_COLOR, True),
        )
        for area in world.stage.floor_areas:
            for padding, color, dashed in outlines:
                self._draw_floor_outline(area.inset(padding), color, dashed, camera_x, camera_y)
        for stair in world.stage.stairs:
            for (ax, ay), (bx, by) in zip(stair.path, stair.path[1:]):
                pico2d.draw_line(ax - camera_x, ay - camera_y, bx - camera_x, by - camera_y,
                                 *STAIR_BOUNDS_COLOR)

    @staticmethod
    def _draw_floor_outline(vertices, color, dashed, camera_x, camera_y):
        import pico2d

        for index, (ax, ay) in enumerate(vertices):
            bx, by = vertices[(index + 1) % len(vertices)]
            if not dashed:
                pico2d.draw_line(ax - camera_x, ay - camera_y,
                                 bx - camera_x, by - camera_y, *color)
                continue
            # Shared limits stay readable as cyan between orange dashes.
            dx, dy = bx - ax, by - ay
            length = hypot(dx, dy)
            if length < 1e-9:
                continue
            for offset in range(0, ceil(length), 24):
                start, end = offset / length, min(offset + 12, length) / length
                pico2d.draw_line(ax + dx * start - camera_x, ay + dy * start - camera_y,
                                 ax + dx * end - camera_x, ay + dy * end - camera_y, *color)

    @staticmethod
    def draw_skill_cooldowns(font, player):
        import pico2d

        size, gap = 48, 8
        tiles = [(key, player.strong_cooldowns[key], duration)
                 for key, duration in config.STRONG_ATTACK_COOLDOWNS.items()]
        defending = player.state in ("SWORD_PARRY", "GUARD")
        if player.weapon == "sword":
            duration = config.SWORD_PARRY_DURATION if defending else config.SWORD_PARRY_COOLDOWN
            tiles.append(("s", player.sword_parry_timer, duration))
        elif player.weapon == "shield_item":
            duration = config.SHIELD_GUARD_DURATION if defending else config.SHIELD_GUARD_COOLDOWN
            tiles.append(("s", player.shield_guard_timer, duration))
        right = config.SCREEN_WIDTH - config.UI_MARGIN
        top = config.SCREEN_HEIGHT - config.UI_MARGIN
        left = right - len(tiles) * size - (len(tiles) - 1) * gap
        bottom = top - size
        for key, remaining, duration in tiles:
            if player.unlimited_skills:
                remaining = 0
            border = (229, 174, 96) if remaining else (146, 206, 218)
            fill = (117, 77, 40)
            if key == "s" and defending:
                border, fill = (133, 231, 203), (42, 107, 91)
            pico2d.draw_rectangle(left, bottom, left + size - 1, top - 1, *border, filled=True)
            pico2d.draw_rectangle(left + 2, bottom + 2, left + size - 3, top - 3,
                                  21, 32, 43, filled=True)
            label = key.upper()
            if remaining:
                height = ceil((size - 4) * remaining / duration - 1e-9)
                pico2d.draw_rectangle(left + 2, bottom + 2, left + size - 3, bottom + 1 + height,
                                      *fill, filled=True)
                label = str(ceil(remaining - 1e-9))
            font.draw(left + size / 2 - 5 * len(label), bottom + size / 2, label, (246, 247, 240))
            left += size + gap

    def draw_attack_help(self, assets, player):
        import pico2d

        pico2d.draw_rectangle(688, 616, config.SCREEN_WIDTH - 20, 704,
                              12, 21, 33, filled=True)
        title = (f"{config.WEAPON_NAMES[player.weapon]} 장착 · 조작"
                 if player.weapon in config.FIREARM_MAGAZINE_SIZES else
                 f"{config.WEAPON_NAMES[player.weapon]} 공격 · 피해량"
                 if player.weapon in config.WEAPON_NAMES else "기본 공격 · 피해량")
        assets.font.draw(704, 686, title, (244, 204, 66))
        labels = [f"{move.key.upper()} {move.name} ({player.damage_for(move)})" for move in player.moves.values()]
        if player.weapon == "boss_rifle":
            labels[:1] = firearm_controls(player)
        elif player.weapon in config.FIREARM_MAGAZINE_SIZES:
            labels[:2] = firearm_controls(player)
        elif player.weapon == "shield_item":
            labels.insert(1, "S 방어 무제한 · 다시 눌러 해제" if player.unlimited_skills else SHIELD_GUARD_HELP)
        elif player.weapon == "sword":
            duration = ("무제한" if player.unlimited_skills else
                        f"최대 {config.SWORD_PARRY_DURATION:g}초 / 대기 {config.SWORD_PARRY_COOLDOWN:g}초")
            labels.insert(1, f"S 튕기기 ({player.damage_for(SWORD_PARRY_STRIKE)}) · {duration}")
        for index, label in enumerate(labels):
            x = 704 + index % 2 * 270
            y = 659 - index // 2 * 24
            assets.font.draw(x, y, label, (218, 228, 240))
        pico2d.draw_rectangle(688, 436, config.SCREEN_WIDTH - 20, 610,
                             12, 21, 33, filled=True)
        assets.font.draw(704, 590, "강화 기본 공격 · 피해량", (126, 218, 255))
        for index, move in enumerate(STRONG_MOVES.values()):
            x = 704 + index % 2 * 270
            y = 565 - index // 2 * 23
            assets.font.draw(x, y, f"{move.key.upper()} {move.name} ({player.damage_for(move)})",
                             (218, 228, 240))
        kick_help = ("슬로 대기 중: ←/→ 전환 · W 두 번째 발차기 (1/2)"
                     if player.air_kick_phase == "WAIT" else
                     "W: ←/→ 공중 방향 전환 · 최대 2회 후 복귀")
        assets.font.draw(704, 493, kick_help, (126, 218, 255))
        if player.weapon in config.FIREARM_MAGAZINE_SIZES:
            assets.font.draw(704, 470, f"R {config.WEAPON_NAMES[player.weapon]} 재장전 · 점프 중에도 사용 가능",
                             (126, 218, 255))

    @staticmethod
    def overhead_bar_position(assets, actor, row, camera_x, camera_y):
        tile = assets.frames[actor.sprite_image][row - 1][actor.animation.frame]
        scale = config.SPRITE_IMAGE_SCALES.get(actor.sprite_image, config.SPRITE_SCALE)
        height = (tile["clip"][3] + tile.get("offset_y", 0)) * scale
        return (actor.x - camera_x - config.ENEMY_HP_BAR_WIDTH / 2,
                actor.y - camera_y + height + config.ENEMY_HP_BAR_GAP)

    def draw_hammer_charge(self, assets, player, camera_x, camera_y):
        if player.alive and player.weapon == "hammer":
            left, bottom = self.overhead_bar_position(assets, player, player.sprite_row, camera_x, camera_y)
            self.draw_enemy_bar(left, bottom, player.hammer_charge / DASH_CHARGE_TIME, (20, 44, 86), (48, 151, 255))

    def draw_enemy_health(self, assets, world, camera_x, camera_y):
        for enemy in world.enemies:
            hammer = isinstance(enemy, HammerEnemy)
            if not enemy.alive or (world.training and not hammer):
                continue
            left, bottom = self.overhead_bar_position(assets, enemy, enemy.animation.row, camera_x, camera_y)
            if hammer:
                self.draw_enemy_bar(left, bottom, enemy.dash_charge, (20, 44, 86), (48, 151, 255))
                bottom += config.ENEMY_HP_BAR_HEIGHT + 3
            self.draw_enemy_bar(left, bottom, clamp(enemy.hp / enemy.max_hp, 0.0, 1.0),
                                (50, 15, 20), (215, 38, 45))
        if assets.damage_font is not None:
            for number in world.damage_numbers:
                text = f"-{number.damage:g}"
                x = number.x - camera_x - len(text) * config.DAMAGE_NUMBER_FONT_SIZE / 4
                y = number.display_y - camera_y
                assets.damage_font.draw(x + 1, y - 1, text, (12, 15, 20))
                color = (255, 143, 143) if number.on_player else (255, 224, 110)
                assets.damage_font.draw(x, y, text, color)

    @staticmethod
    def draw_enemy_bar(left, bottom, ratio, background, fill):
        import pico2d

        right = left + config.ENEMY_HP_BAR_WIDTH
        top = bottom + config.ENEMY_HP_BAR_HEIGHT
        pico2d.draw_rectangle(left - 1, bottom - 1, right, top, 12, 12, 16, filled=True)
        pico2d.draw_rectangle(left, bottom, right - 1, top - 1, *background, filled=True)
        if ratio > 0:
            pico2d.draw_rectangle(left, bottom, left + config.ENEMY_HP_BAR_WIDTH * ratio - 1,
                                  top - 1, *fill, filled=True)

    def draw_pickup_prompt(self, assets, world, camera_x, camera_y):
        if assets.font is None:
            return
        item = world.pickup_item
        if item is None:
            return
        x = item.x - camera_x - 5
        y = (item.surface_y - camera_y
             + item.display_height
             + config.WEAPON_PROMPT_GAP)
        label = f"G  {config.WEAPON_NAMES[item.kind]}" if world.training else "G"
        assets.font.draw(x + 1, y - 1, label, (12, 15, 20))
        assets.font.draw(x, y, label, (255, 224, 110))

    @staticmethod
    def draw_training_help(assets, world):
        import pico2d

        if assets.font is None:
            return
        player = world.player
        panel_left = config.BAG_BACK_BUTTON_LEFT + config.BAG_BACK_BUTTON_SIZE[0] + 12
        text_left = panel_left + 22
        pico2d.draw_rectangle(panel_left, 542, 1250, 698, 17, 22, 29, filled=True)
        font = assets.font
        heading, body = (255, 218, 130), (230, 234, 239)
        help_x = 740
        font.draw(help_x, 671, "조작법 익히기", heading)
        font.draw(help_x, 637, "방향키  이동     Shift + 방향키  달리기", body)
        font.draw(help_x, 609, "Space  점프 · 두 번 눌러 이단 점프", body)
        font.draw(help_x, 581, "G  무기 줍기 · 교체 · 내려놓기 (책상 앞에서 반납)", body)
        font.draw(help_x, 555, "1~8 선택  + 소환  H→1~9 망치  J→1~9 자이언트  Esc 메뉴", body)
        weapon = config.WEAPON_NAMES.get(player.weapon, "맨손")
        font.draw(text_left, 671, f"주인공 공격력  ·  {weapon}", heading)
        moves = moves_for_weapon(player.weapon)
        labels = {key: f"{move.key.upper()}  {move.name}  {player.damage_for(move)}" for key, move in moves.items()}
        firearm = player.weapon in config.FIREARM_MAGAZINE_SIZES
        if firearm:
            fire, turn = firearm_controls(player)
            damage = player.damage_for(player.weapon)
            labels["combat_a"] = f"{fire}  {damage} / 발"
            labels["combat_s"] = turn
        elif player.weapon == "shield_item":
            labels["combat_s"] = "S 방어 무제한 · 다시 눌러 해제"
        elif player.weapon == "hammer":
            labels["combat_s"] += f"  ·  {DASH_CHARGE_TIME:g}초 충전"
        elif player.weapon == "sword":
            labels["combat_s"] = f"S 총알·도끼·단검 무제한 튕기기 · 타격 {player.damage_for(SWORD_PARRY_STRIKE)}"
        for i, key in enumerate(("combat_a", "combat_s", "combat_d", "combat_f")):
            font.draw(text_left + (i % 2) * 280, 637 - (i // 2) * 28, labels[key], body)
        strong = " · ".join(f"{move.key.upper()} {move.name} {player.damage_for(move)}" for move in STRONG_MOVES.values())
        font.draw(text_left, 581, f"{strong}  ·  즉시 재사용", body)
        dive = moves_for_weapon(player.weapon, double_jump=True)["combat_d"]
        if dive.jump_attack:
            strike = dive.name if dive.strike_during_dive else "내려찍기"
            font.draw(text_left, 555, f"이단 점프 후 D 조준 → D {strike}  {player.damage_for(dive)}", body)
        elif firearm:
            font.draw(text_left, 555, f"R 재장전     탄약  {firearm_ammo_label(player)}", body)
        pico2d.draw_rectangle(panel_left, 496, 958, 534, 17, 22, 29, filled=True)
        font.draw(text_left, 515, "다음 소환", heading)
        for index, (number, opponent) in enumerate(OPPONENTS.items()):
            selected = opponent == world.stage.selected_opponent
            left, right = OPPONENT_SLOT_EDGES[index:index + 2]
            if selected:
                pico2d.draw_rectangle(left, 502, right - 1, 528, 56, 74, 86, filled=True)
            font.draw(left + 2, 515, f"{number}  {opponent.name}", heading if selected else body)

        pico2d.draw_rectangle(panel_left, 443, 958, 489, 17, 22, 29, filled=True)
        font.draw(text_left, 465, f"주인공 HP  {player.hp:g} / {player.max_hp}", heading)
        UI.draw_training_hp_buttons(font, PLAYER_HP_BUTTONS, body)
        font.draw(774, 465, f"시작 HP  {world.starting_hp:g} / {world.starting_max_hp}", body)
        UI.draw_training_attack_editor(font, player, "주인공 공격력", PLAYER_EDITOR_X)
        target = world.stage.target
        if target is None:
            return
        UI.draw_training_attack_editor(font, target, f"{target.opponent.name} 공격력", ENEMY_EDITOR_X)
        pico2d.draw_rectangle(970, 277, 1250, 534, 17, 22, 29, filled=True)
        font.draw(986, 513, f"소환된 적  ·  {target.opponent.name}", heading)
        damage = f"{target.attack_damage}"
        if isinstance(target, HammerEnemy):
            damage = f"휘두르기 {target.damage_for('swing')} / 대시 {target.damage_for('dash')}"
        elif isinstance(target, SwordEnemy):
            damage = f"베기 {target.damage_for('slash')}   /   내려찍기 {target.damage_for('slam')}"
        elif target.image_name == config.AXE_ENEMY_IMAGE:
            if target.armed:
                damage = f"휘두르기 {target.damage_for('swing')} / 투척 {target.damage_for('throw')}"
            else:
                damage = f"주먹 {target.damage_for('punch')} / 발차기 {target.damage_for('kick')}"
        font.draw(986, 483, f"공격력   {damage}", body)
        font.draw(986, 454, f"현재 HP  {target.hp:g}     최대 HP  {target.max_hp:g}", body)
        font.draw(986, 410, "HP 조절", body)
        UI.draw_training_hp_buttons(font, ENEMY_HP_BUTTONS, body)
        hp, max_hp = world.spawner.starting_health_for(target.opponent.enemy_type)
        font.draw(986, 328, f"적 시작 HP  {hp:g} / {max_hp:g}", body)
        font.draw(986, 299, "시연 자동 반영 · 본게임은 적용", body)

    @staticmethod
    def draw_training_attack_editor(font, actor, title, x):
        import pico2d

        choices = actor.attack_choices
        key = actor.selected_attack if actor.selected_attack in choices else next(iter(choices))
        color = (230, 234, 239)
        pico2d.draw_rectangle(x, 5, x + 620, 79, 17, 22, 29, filled=True)
        font.draw(x + 12, 60, title, (255, 218, 130))
        font.draw(x + 220, 60, f"{choices[key]}  {actor.damage_for(key)}", color)
        saved = actor.applied_damage.get(key, actor.base_damage_for(key))
        font.draw(x + 488, 60, f"적용값  {saved}", color)
        for _, label, left, right in ATTACK_BUTTONS:
            pico2d.draw_rectangle(x + left, 12, x + right, 44, 56, 74, 86, filled=True)
            half_width = sum(8 if ord(c) > 127 else 5 for c in label)
            font.draw(x + (left + right) / 2 - half_width, 28, label, color)

    @staticmethod
    def draw_training_hp_buttons(font, buttons, color):
        import pico2d

        for action, (left, bottom, right, top) in buttons:
            pico2d.draw_rectangle(left, bottom, right, top, 56, 74, 86, filled=True)
            label, offset = HP_BUTTON_LABELS[action]
            font.draw((left + right) / 2 - offset, (bottom + top) / 2, label, color)

    @staticmethod
    def click_training_controls(world, x, y):
        for actor, origin in ((world.player, PLAYER_EDITOR_X), (world.stage.target, ENEMY_EDITOR_X)):
            if actor is not None and 12 <= y < 44:
                for action, _, left, right in ATTACK_BUTTONS:
                    if origin + left <= x < origin + right:
                        attack = actor.edit_attack(action)
                        if actor is not world.player and attack is not None:
                            edits = world.demo_enemy_damage.setdefault(actor.opponent.enemy_type, {})
                            edits[attack] = actor.damage_for(attack)
                        return
        for actor, buttons in ((world.player, PLAYER_HP_BUTTONS), (world.stage.target, ENEMY_HP_BUTTONS)):
            if actor is None:
                continue
            for action, (left, bottom, right, top) in buttons:
                if left <= x < right and bottom <= y < top:
                    if action == "apply":
                        if actor is world.player:
                            world.starting_hp, world.starting_max_hp = actor.hp, actor.max_hp
                        else:
                            world.enemy_starting_hp[actor.opponent.enemy_type] = actor.hp, actor.max_hp
                    elif action == "restore":
                        actor.restore_hp()
                    else:
                        actor.adjust_hp(action)
                    if actor is not world.player:
                        world.demo_enemy_hp[actor.opponent.enemy_type] = actor.hp, actor.max_hp
                    return

    def draw(self, assets, world):
        import pico2d

        if world.training:
            self.draw_training_help(assets, world)
            return
        image = assets.images[config.HP_IMAGE]
        scale = config.UI_SCALE
        x = config.UI_MARGIN
        y = config.SCREEN_HEIGHT - config.UI_MARGIN - image.h * scale
        image.draw_to_origin(x, y, image.w * scale, image.h * scale)
        left, bottom, width, height = config.HP_FILL
        ratio = clamp(world.player.hp / world.player.max_hp, 0.0, 1.0)
        if ratio < 1:
            # Cover whole pixels: SDL truncates fractional rectangle sizes,
            # otherwise leaving blue slivers along the bottom and right edges.
            mask_left = floor(x + (left + width * ratio) * scale)
            mask_bottom = floor(y + bottom * scale)
            mask_right = ceil(x + (left + width) * scale)
            mask_top = ceil(y + (bottom + height) * scale)
            pico2d.draw_rectangle(
                mask_left, mask_bottom, mask_right - 1, mask_top - 1,
                8, 15, 24, filled=True,
            )
            if self._hp_player is world.player and self._hp == world.player.hp:
                damage_ratio = clamp(self.damage_hp / world.player.max_hp, ratio, 1.0)
                if damage_ratio > ratio:
                    damage_right = ceil(x + (left + width * damage_ratio) * scale)
                    pico2d.draw_rectangle(
                        mask_left, mask_bottom, damage_right - 1, mask_top - 1,
                        *config.HP_DAMAGE_COLOR, filled=True,
                    )
        if assets.font is not None:
            status_x = x + image.w * scale + 16
            assets.font.draw(status_x, y + 56,
                             f"{world.player.hp:g} / {world.player.max_hp}", (218, 228, 240))
            mode = "ON" if world.player.invincible else "OFF"
            color = (126, 238, 164) if world.player.invincible else (218, 228, 240)
            assets.font.draw(status_x, y + 32, f"P 무적 {mode}", color)
            if world.player.shield_exit_immune:
                assets.font.draw(status_x + 120, y + 32, "방어 후 무적", (126, 238, 164))
            if world.player.weapon in config.FIREARM_MAGAZINE_SIZES:
                gun = world.player.weapon
                assets.font.draw(status_x, y + 8,
                                 f"{config.WEAPON_NAMES[gun]} {firearm_ammo_label(world.player)}",
                                 (255, 224, 110))
            if world.player.alive and not world.player.invincible:
                escape = world.player.crowd_escape
                if escape.active:
                    assets.font.draw(250, y - 22, "탈출 무적", (126, 238, 164))
                elif escape.ready:
                    assets.font.draw(250, y - 22, "좌우 방향키 번갈아 연타", (255, 224, 110))
                elif escape.stagger_escape_active:
                    assets.font.draw(250, y - 22, "경직 탈출 중", (126, 238, 164))
                elif world.player.state == "HIT" and escape.stagger_escape_ready:
                    assets.font.draw(250, y - 22, "방향키를 눌러 경직 탈출", (255, 224, 110))
            if not self.details_visible:
                if world.player.alive:
                    self.draw_skill_cooldowns(assets.font, world.player)
                return
            # Help is screen-fixed UI, independent of the world camera.
            self.draw_attack_help(assets, world.player)
            floor_mode = "ON" if self.floor_bounds_visible else "OFF"
            assets.font.draw(22, y - 22, f"F4 바닥 이동 범위: {floor_mode}", (205, 218, 231))
            if self.floor_bounds_visible:
                assets.font.draw(22, y - 46, "주인공: 하늘색 실선", PLAYER_BOUNDS_COLOR)
                assets.font.draw(250, y - 46, "적: 주황색 점선", ENEMY_BOUNDS_COLOR)
            if world.stage.doors:
                assets.font.draw(22, y - 70, "F3 문 / 창고문 열기·닫기", (205, 218, 231))
            if world.stage.stairs:
                floor_label = ("계단 정지 중" if world.player.staircase and world.player.state == "IDLE" else
                               "계단 이동 중" if world.player.staircase else
                               "1층으로 낙하 중" if world.player.falling_from_upper else
                               f"{world.player.floor + 1}층")
                assets.font.draw(22, y - 94, f"{floor_label} · 계단 ↑/↓ 이동·반전 / 키 놓기: 정지",
                                 (180, 255, 150))
                assets.font.draw(22, y - 118, "점프로 계단 진입 · Space/←/→: 이탈 · 이단 점프 후 ↑: 2층 착지",
                                 (180, 255, 150))
            if world.player.weapon == "pistol":
                action = "재장전 중" if world.player.state == "RELOAD" else "A키 사격"
                damage = world.player.damage_for("pistol")
                assets.font.draw(22, 132, f"권총 {action} · 피해 {damage} · 7발 후 자동 재장전",
                                 (126, 218, 255))
            elif world.player.weapon in config.PLAYER_RIFLES:
                damage = world.player.damage_for(world.player.weapon)
                name = config.WEAPON_NAMES[world.player.weapon]
                assets.font.draw(22, 132, f"{name} · A 유지 연사 · 피해 {damage} · R 재장전",
                                 (126, 218, 255))
            elif world.player.weapon in config.WEAPON_NAMES:
                phase = world.player.weapon_leap_phase
                strike = "급강하 베기" if world.player.weapon == "sword" else "내려찍기"
                if phase == "AIM":
                    help_text = f"슬로 모션: 방향키로 공중 조준 / D 다시 눌러 {strike}"
                elif phase in ("DIVE", "LANDING"):
                    help_text = f"시간 가속: 선택한 방향으로 {strike}!"
                elif world.player.weapon == "combat_knife":
                    help_text = "A 단검 찌르기 · S 단검 던지기 · G 회수"
                elif world.player.weapon == "steel_club":
                    help_text = "A 휘두르기 · S 던지기 · G 회수 · 이단 점프 중 D 조준 → D 내려찍기"
                elif world.player.weapon == "axe":
                    help_text = "A 도끼 휘두르기 · S 도끼 던지기 · G 회수 · 이단 점프 중 D 조준 → D 내려찍기"
                elif world.player.weapon == "hammer":
                    help_text = "A 망치 휘두르기 · 파란 게이지 완충 후 S 대시 · 이단 점프 중 D 조준 → D 내려찍기"
                elif world.player.weapon == "shield_item":
                    help_text = (f"A 밀치기 · S 방어 종료 후 {config.SHIELD_GUARD_EXIT_IMMUNITY:g}초 무적 · "
                                 "D 투척 · 이단 점프 중 D → D 내려찍기")
                elif world.player.weapon == "sword":
                    if world.player.state == "SWORD_PARRY":
                        help_text = "S 유지로 총알·투척 도끼·투척 단검 튕기기 · 방향키 걷기 · Shift + 방향키 달리기 · 근접 공격에는 피격"
                    else:
                        help_text = "A 검 베기 · S 유지로 총알·투척 도끼·투척 단검 튕기기 · 이단 점프 중 D 조준 → D 급강하 베기"
                else:
                    help_text = "A 쇠파이프 내려치기 · S 관통 투척 · 이단 점프 중 D 조준 → D 내려찍기"
                assets.font.draw(22, 132, help_text, (126, 218, 255))
            source_index = world.stage.spawn_enemy_stage_index
            source_image = config.STAGE_IMAGES[source_index]
            spawn_damage = world.spawner.starting_damage_for
            spawn_type = world.spawner.enemy_type
            hp, max_hp = world.spawner.starting_health_for(spawn_type)
            spawn_hp = f"{hp:g}" if hp == max_hp else f"{hp:g} / {max_hp:g}"
            if spawn_type is SwordEnemy:
                enemy_name = "검병"
                enemy_help = f"적 공격: 베기 {spawn_damage('slash')} / 착지 {spawn_damage('slam')}"
            elif spawn_type is HammerEnemy:
                enemy_name = "망치 적"
                enemy_help = f"적 공격: 휘두르기 {spawn_damage('swing')} / 대시 {spawn_damage('dash')}"
            elif spawn_type is FinalBoss:
                enemy_name = "최종 인간 병기"
                enemy_help = f"적 공격: 소총 {spawn_damage('shot')} / 단검 투척 {spawn_damage('throw')}"
            elif source_image in config.ENEMY02_STAGE_IMAGES:
                enemy_name = "도시 적"
                clubs, slam = spawn_damage("clubs"), spawn_damage("slam")
                enemy_help = f"적 공격: 몽둥이 {clubs} / 착지 {slam}"
            elif source_image in config.AXE_ENEMY_STAGE_IMAGES:
                enemy_name = "도끼 적"
                enemy_help = (f"적 공격: 도끼 {spawn_damage('swing')} / 투척 {spawn_damage('throw')}"
                              f" / 주먹 {spawn_damage('punch')} / 발차기 {spawn_damage('kick')}")
            elif source_image in config.FACTORY_INSIDE_IMAGES:
                enemy_name = "연구원"
                enemy_help = (f"적 권총 {spawn_damage('shot')} · "
                              f"{config.RESEARCHER_MAGAZINE_SIZE}발 후 재장전 · 탄약 소진 후 주먹 {spawn_damage('punch')}")
            elif source_image in config.LAB_STAGE_IMAGES:
                enemy_name = "방패 병사 · 연구원" if world.stage.mixes_numeric_summons else "방패 병사"
                enemy_help = (f"적 공격: 방패 {spawn_damage('basic')} · "
                               f"HP {spawn_hp} · 방어 중 받는 피해 50%")
            elif source_image in config.BOSS_STAGE_IMAGES:
                enemy_name = "AR 병사 · 저격수" if world.stage.mixes_numeric_summons else "AR 병사"
                enemy_help = (f"적 공격: 소총 연사 {spawn_damage('shot')} · "
                              f"HP {spawn_hp} · "
                              f"{config.AR_SOLDIER_MAGAZINE_SIZE}발 후 재장전")
            else:
                enemy_name = "기본 적"
                enemy_help = f"적 공격 피해: {spawn_damage('basic')}"
            assets.font.draw(22, 48, enemy_help, (205, 218, 231))
            if world.demo and world.stage.spawn_cycle_index is None:
                spawn_label = f"기본 소환: {enemy_name} · M으로 변경"
            else:
                spawn_label = f"M 소환 적 순환: {source_index + 1}번 맵 · {enemy_name}"
            assets.font.draw(740, 72, spawn_label, (205, 218, 231))
            slash = spawn_damage("slash", SwordEnemy)
            landing = spawn_damage("slam", SwordEnemy)
            assets.font.draw(740, 96, f"C → 1~9: 검병 소환 · 베기 {slash} / 착지 {landing}",
                             (205, 218, 231))
            if world.sniper_stage:
                assets.font.draw(740, 120, "V → 1~9  스나이퍼 소환", (205, 218, 231))
            assets.font.draw(990, 120, "B → 1~9  최종 인간 병기 소환", (205, 218, 231))
            assets.font.draw(1030, 96, "H → 1~9  망치 적 소환", (205, 218, 231))
            assets.font.draw(1030, 72, "J → 1~9  자이언트 소환", (205, 218, 231))
            sources = "좌우/열린 문 무작위" if world.stage.doors else "좌우 무작위"
            assets.font.draw(740, 48, f"1~9: 해당 수만큼 적 소환 ({sources})", (205, 218, 231))
            assets.font.draw(22, 25,
                             "← → ↑ ↓ 이동   Shift 달리기   Space 이단 점프   G 획득/버리기   F5 재시작",
                             (205, 218, 231))
            assets.font.draw(740, 25, f"N 이동 화살표   P 무적: {mode}   U 설명 숨김/표시",
                             (205, 218, 231))
            if world.stage.traffic is not None:
                assets.font.draw(22, 107, "도로 주의! 차량에 부딪히면 즉사합니다.", (255, 183, 100))
