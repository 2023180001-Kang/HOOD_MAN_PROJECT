"""Shared tuning values. Distances are world pixels; times are seconds."""

from pathlib import Path
from typing import NamedTuple


ROOT = Path(__file__).resolve().parent
SOUND_EFFECTS_ENABLED = False
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
TARGET_FPS = 60
FIXED_DT = 1 / 120
MAX_FRAME_DT = 0.1
WORLD_WIDTH = 2560.0
GROUND_Y = 100.0
SPRITE_SCALE = 0.75
START_X = WORLD_WIDTH / 2
MAX_HP = 800
CROWD_ESCAPE_ATTACKERS = 4
CROWD_ESCAPE_KEYS = ("left", "right")
CROWD_ESCAPE_HIT_WINDOW = 1.0
CROWD_ESCAPE_PRESSES = 4
CROWD_ESCAPE_INPUT_WINDOW = 0.6
CROWD_ESCAPE_DURATION = 1.0
STAGGER_ESCAPE_DURATION = 0.5
PLAYER_HALF_WIDTH = 29.0
PLAYER_BOUNDARY_PADDING = 68.0
PLAYER_HEIGHT = 146.0
BODY_DEPTH_TOLERANCE = 12.0
ATTACK_DEPTH_TOLERANCE = 32.0
WALK_SPEED = 300.0
RUN_SPEED = 720.0
ACCELERATION = 2400.0
FRICTION = 8000.0
GRAVITY = 1800.0
JUMP_SPEED = 650.0
DOUBLE_JUMP_SPEED = 850.0
RUN_DOUBLE_JUMP_SPEED = 1000.0
ENEMY_HALF_WIDTH = 32.0
ENEMY_BOUNDARY_PADDING = 88.0  # Occupied sprite envelope reaches 86.25px from the feet.
ENEMY_HEIGHT = 145.0
ENEMY_MAX_HP = 200
ENEMY_CORPSE_DELAY = 3.0
ENEMY_FADE_DURATION = 1.0
ENEMY_HP_BAR_WIDTH = 48
ENEMY_HP_BAR_HEIGHT = 5
ENEMY_HP_BAR_GAP = 10
DAMAGE_NUMBER_DURATION = 0.45
DAMAGE_NUMBER_RISE = 18.0
DAMAGE_NUMBER_GAP = 24.0
DAMAGE_NUMBER_FONT_SIZE = 16
ENEMY_SPEED = 120.0
ENEMY_RUN_SPEEDS = (360.0, 420.0, 480.0, 540.0)
ENEMY_RUN_START_DISTANCE = 360.0
ENEMY_RUN_STOP_DISTANCE = 220.0
ENEMY_ATTACK_DISTANCE = 88.0
ENEMY_DAMAGE = 20
ENEMY_ATTACK_CYCLE_FRAMES = 12  # Eight swing frames followed by four frames of recovery.
ENEMY_MELEE_ATTACK_FPS = 9.6
ENEMY_RANGED_ATTACK_FPS = 12.0
ENEMY_ATTACK_SPEED_RANGE = (0.8, 1.4)
ENEMY_ATTACK_REACH = 106.0
ENEMY_ACTIVE_FRAMES = (4, 5)  # zero-based columns of source row 4
ENEMY_FORMATION_DISTANCE = 240.0
ENEMY_FORMATION_RELEASE_DISTANCE = 320.0
ENEMY_FORMATION_LANES = 4
ENEMY_SPACING_MARGIN = 4.0
ENEMY_SPACING_TOLERANCE = 1.0
ENEMY_DEPTH_STEP = 32.0
ENEMY_ATTACK_SEPARATION_SPEED = 18.0
ENEMY_ATTACK_SEPARATION_SLOP = 8.0
ENEMY_SEPARATION_RATE = 10.0
SHAKE_DURATION = 0.2
SHAKE_STRENGTH = 8.0
BOSS_RIFLE_RECOIL_DURATION = 0.08
BOSS_RIFLE_RECOIL_STEPS = (0, 2, 4, 6)  # Source pixels, from settled to full recoil.
BOSS_RIFLE_BODY_RECOIL_STEPS = tuple(shift / 2 for shift in BOSS_RIFLE_RECOIL_STEPS)
PLAYER_HIT_SHAKE_STRENGTH = 16.0
WEAPON_DIVE_SHAKE_STRENGTH = 16.0  # Successful double-jump D landing hits only.
CAMERA_PLAYER_HEIGHT = 192.0  # Covers every current player/weapon/attack sprite.
CAMERA_TOP_MARGIN = 100.0
CAMERA_BOTTOM_MARGIN = 80.0
UI_SCALE = 0.25
UI_MARGIN = 20
# Source PNG coordinates, converted from top-left (420, 145)-(1989, 234).
HP_FILL = (420, 170, 1569, 89)
HP_DAMAGE_HOLD = 0.12
HP_DAMAGE_DURATION = 0.3
HP_DAMAGE_COLOR = (225, 50, 60)
KNOCKBACK_SPEED = 450.0
KNOCKBACK_FRICTION = 900.0
KNOCKBACK_RADIUS = 160.0
SPAWN_COUNTS = tuple(range(1, 10))
STAGE_ENCOUNTER_SIZE = 4
DEMO_STAGE_ENCOUNTER_SIZE = 6
DEMO_BOSS_GROUP_SIZE = 3
DEMO_BOSS_REINFORCEMENT_DELAY = 1.0
STAGE_ENCOUNTER_DELAY = 1.0
REINFORCEMENT_DELAYS = (1.0, 0.5)  # Seconds after the preceding wave.

ARCHIVED_TITLE_IMAGE = "before_sheets/HOOD_MAN_TITLE_SCREEN_1280x720.png"
MAIN_MENU_IMAGE = "HOOD_MAN_main_menu_background_1280x720.png"
MISSION_COMPLETE_IMAGE = "mission_complete.png"
MISSION_FADE_DURATION = 1.0
RETURN_TO_TITLE_IMAGE = "return_to_title.png"


class StageIntroArt(NamedTuple):
    background: str
    title: str
    title_offset_y: int = 0


FIRST_STAGE_INTRO = StageIntroArt("FirstStage-WHO-BackGround.png", "FirstStage-WHO.png")
# Vertical offsets center the lettering within the 384x512 source cells.
DARK_CITY_INTRO = StageIntroArt("DarkCity_BackGround.png", "WHEN_pico2d_aligned_8frames.png", 17)
FACTORY_EXTERIOR_INTRO = StageIntroArt(
    "Factory_Exterior_1280x720_pico2d.png", "DarkCity-Where_pico2d_aligned.png", 21,
)
FACTORY_INTERIOR_INTRO = StageIntroArt("HoodMan_Factory_Interior_1280x720.png", "what.png", 18)
LAB_INTRO = StageIntroArt("HoodMan_Human_Experiment_Lab_1280x720.png", "how.png", 17)
BOSS_INTRO = StageIntroArt("Bosroom_background.png", "why.png", 16)
STAGE_INTRO_HOLD = 2.5
STAGE_INTRO_FADE = 2.0
STAGE_INTRO_DURATION = STAGE_INTRO_HOLD + STAGE_INTRO_FADE
DEATH_TITLE_IMAGE = "HoodMan_YOU_DIED_sprite_8frames.png"
DEATH_BUTTONS_IMAGE = "HoodMan_Retry_MainMenu_8x2.png"
STAGE_PROGRESS_IMAGE = "stage_progress_background_1280x720.png"
STAGE_LOCK_IMAGE = "stage_lock.png"
STAGE_STATUS_IMAGES = {
    "locked": STAGE_LOCK_IMAGE,
    "in_progress": "stage_status_in_progress.png",
    "complete": "stage_check.png",
}
# Each legend entry groups the status icon and its Korean label about this center.
STAGE_PROGRESS_LEGEND = (
    ("locked", "stage_status_locked.png", 540),
    ("complete", "stage_status_complete.png", 740),
)
STAGE_LEGEND_Y = 165
# First map of each region and its panel bounds on the 1280×720 menu artwork (top-left origin).
STAGE_PROGRESS_PANELS = {
    0: (36, 312, 223, 427),      # WHO — dark alley
    2: (243, 312, 430, 427),     # WHEN — dark city
    4: (448, 312, 633, 427),     # WHERE — factory exterior
    6: (652, 312, 838, 427),     # WHAT — factory interior
    8: (857, 312, 1044, 427),    # HOW — laboratory
    10: (1064, 312, 1250, 427),  # WHY — boss room
}
STAGE_PROGRESS_INTROS = {
    0: FIRST_STAGE_INTRO,
    2: DARK_CITY_INTRO,
    4: FACTORY_EXTERIOR_INTRO,
    6: FACTORY_INTERIOR_INTRO,
    8: LAB_INTRO,
    10: BOSS_INTRO,
}
STAGE_LOCK_CENTERS_X = tuple((left + right) // 2 for left, _, right, _ in STAGE_PROGRESS_PANELS.values())
STAGE_LOCK_Y = SCREEN_HEIGHT - 400
MAIN_MENU_BUTTONS = (
    ("demo_start", "Demonstration_game_start_pico2d.png"),
    ("game_start", "menu_game_start.png"),
    ("stage_progress", "menu_stage_progress.png"),
    ("controls", "menu_controls.png"),
    ("backpack", "menu_backpack.png"),
)
TRAINING_ROOM_IMAGE = "training_room_1280x720_v2.png"
# Source y=420 is the wall/floor seam; the tabletop spans source y=322..344.
TRAINING_FLOOR = (0, 0, 1280, 300)
TRAINING_TABLE_X_BOUNDS = (90, 972)
TRAINING_TABLE_ITEMS = (("steel_pipe", 150), ("combat_knife", 270), ("steel_club", 375),
                        ("axe", 485), ("pistol", 588), ("boss_rifle", 692),
                        ("hammer", 798), ("sword", 916))
TRAINING_TABLE_APPROACH_Y = 280
TRAINING_TABLE_SURFACE_Y = 383
MAIN_MENU_BUTTON_SIZE = (580, 110)  # Preserve each 928x176 source frame's aspect ratio.
MAIN_MENU_RIGHT_MARGIN = 48
MAIN_MENU_TOP_MARGIN = 10
MAIN_MENU_BUTTON_GAP = 24
ARCHIVED_BAG_UI_IMAGE = "before_sheets/bag_UI_1280x720.png"
BAG_UI_IMAGE = "bag_UI_new.png"
BAG_BUTTON_IMAGE = "bagButtons.png"
BAG_BACK_BUTTON_SIZE = (62, 58)
BAG_BACK_BUTTON_LEFT = 32
BAG_BACK_BUTTON_TOP = 24
BAG_PLAYER_X = SCREEN_WIDTH / 2
BAG_PLAYER_FEET_Y = 320
BAG_PLAYER_SCALE = 1.7
BAG_PLAYER_RECT = (528, 24, 752, 410)  # Screen top-left coordinates, including the pistol IDLE.
BAG_EQUIPPED_PISTOL_RECT = (640, 196, 752, 262)  # Grab the pistol/hand, not the entire character.
BAG_EQUIPPED_RECTS = {
    "pistol": BAG_EQUIPPED_PISTOL_RECT,
    "sword": (528, 24, 766, 410),  # Include the blade to the right of the preview.
    "hammer": (620, 60, 828, 330),  # Handle to head across all eight idle poses.
    "steel_club": (642, 162, 784, 276),
    "axe": (687, 150, 833, 292),
    "boss_rifle": (604, 164, 790, 280),  # Stock to muzzle across the eight idle poses.
}
PISTOL_ITEM_IMAGE = "pistol_item_256.png"
PISTOL_ITEM_CLIP = (22, 49, 212, 158)
RIFLE_ITEM_IMAGE = "ar_rifle_item_256.png"
RIFLE_ITEM_CLIP = (15, 86, 226, 84)
BOSS_RIFLE_ITEM_IMAGE = "HoodMan_Rifle_Drop_256x128.png"
BOSS_RIFLE_ITEM_CLIP = (12, 29, 232, 70)
BOSS_RIFLE_THROW_IMAGE = "HoodMan_Rifle_Throw_8x1.png"
SWORD_ITEM_IMAGE = "HoodMan_Sword_Item_256x256.png"
SWORD_ITEM_CLIP = (100, 61, 56, 134)
# Grip to muzzle (pistol) and stock to muzzle (rifle), measured on the player's 256px cells.
PISTOL_DROP_SCALE = 57 * SPRITE_SCALE / PISTOL_ITEM_CLIP[2]
RIFLE_DROP_SCALE = 136 * SPRITE_SCALE / RIFLE_ITEM_CLIP[2]


class StaticDropSprite(NamedTuple):
    image: str
    clip: tuple[int, int, int, int]
    scale: float
    rest_angle: float = 0.0  # Degrees counterclockwise when facing right.
    rest_size: tuple[int, int] | None = None  # Visible source pixels after rotation.

    def display_size(self, *, grounded):
        width, height = self.rest_size if grounded and self.rest_size else self.clip[2:]
        return width * self.scale, height * self.scale


STATIC_DROP_SPRITES = {
    "pistol": StaticDropSprite(PISTOL_ITEM_IMAGE, PISTOL_ITEM_CLIP, PISTOL_DROP_SCALE),
    "ar_rifle": StaticDropSprite(RIFLE_ITEM_IMAGE, RIFLE_ITEM_CLIP, RIFLE_DROP_SCALE),
    "boss_rifle": StaticDropSprite(BOSS_RIFLE_ITEM_IMAGE, BOSS_RIFLE_ITEM_CLIP, 108 * SPRITE_SCALE / 232),
    "sword": StaticDropSprite(SWORD_ITEM_IMAGE, SWORD_ITEM_CLIP, SPRITE_SCALE,
                              rest_angle=-69, rest_size=(142, 20)),
    # The eight hammer cells contain the same pixels at different heights.
    # Center the rotated head and handle so their lowest pixel touches the support.
    "hammer": StaticDropSprite("hammer_drop_pico2d.png", (8, 4, 228, 228),
                               162 * SPRITE_SCALE / 266, rest_angle=-45, rest_size=(266, 96)),
}
# Item order and visible source clips (pico2d bottom-left coordinates).
# Alpha > 8 ignores almost-invisible stray pixels in the club/axe originals.
BAG_ITEM_SPECS = (
    ("steel_club", "steel_club.png", (501, 87, 1174, 530)),
    ("sword", SWORD_ITEM_IMAGE, SWORD_ITEM_CLIP),
    ("axe", "axe_weapon.png", (393, 273, 496, 730)),
    ("pistol", PISTOL_ITEM_IMAGE, PISTOL_ITEM_CLIP),
    ("hammer", STATIC_DROP_SPRITES["hammer"].image, (27, 18, 201, 208)),  # First drop frame.
    ("boss_rifle", BOSS_RIFLE_ITEM_IMAGE, BOSS_RIFLE_ITEM_CLIP),
)
# Screen-space slot frames after fitting the new 1672x941 background to 1280x720.
BAG_ITEM_SLOT_RECTS = (
    (83, 484, 260, 660),
    (274, 484, 450, 660),
    (464, 484, 634, 660),
    (648, 484, 814, 660),
    (827, 484, 998, 660),
    (1014, 484, 1208, 660),
)
BAG_ITEM_SLOT_PADDING = 18
PLAYER_IMAGE = "HoodMan_Sprite.png"
PLAYER_PISTOL_IMAGE = "HoodMan_Pistol_MovingReload_2048x3072.png"
PLAYER_RIFLE_IMAGE = "HoodMan_AR_2048x3072.png"
PLAYER_BOSS_RIFLE_IMAGE = "HoodMan_Rifle_8x14.png"
PLAYER_BOSS_RIFLE_SHEET_SIZE = (1365, 2389)
PLAYER_BOSS_RIFLE_FIRE_IMAGE = "assets/boss_rifle_fire.png"
BOSS_RIFLE_FIRE_CELL_HEIGHT = 160
BOSS_RIFLE_SCALE = SPRITE_SCALE * 2048 / PLAYER_BOSS_RIFLE_SHEET_SIZE[0]
PLAYER_STEEL_CLUB_IMAGE = "HoodMan_SteelClub_newChanged_version_8x8.png"
PLAYER_HAMMER_IMAGE = "HoodMan_Hammer_8x8.png"
PLAYER_SWORD_IMAGE = "HoodMan_Sword_Spin_Walk_Run_8x10_2048x2560.png"
SWORD_PARRY_FPS = 24.0
SWORD_BULLET_PARRY_SOUND = "hoodman_sword_block_combo.wav"
SWORD_SWING_SOUND = "metal_blade_slice_pico2d.wav"
SWORD_PARRY_DURATION = 5.0
SWORD_PARRY_COOLDOWN = 10.0
SWORD_PARRY_MOVING_ROWS = {"WALK": 9, "RUN": 10}
PLAYER_SHIELD_IMAGE = "HoodMan_Shield_8x10_256.png"
SHIELD_PROJECTILE_IMAGE = "HoodMan_Shield_Projectile_256x256.png"
SHIELD_THROW_DAMAGE = 70
SHIELD_GUARD_DURATION = 5.0
SHIELD_GUARD_COOLDOWN = 15.0
SHIELD_GUARD_EXIT_IMMUNITY = 1.0
SHIELD_BLOCK_PUSH_SPEED = 240.0
SHIELD_GUARD_HOLD_FRAME = 3  # Fourth cell of row six: shield fully braced.
# Top rim of the shield relative to the actor's feet in each guard pose (source pixels).
SHIELD_GUARD_TOP_CENTERS = ((62, 149), (50, 162), (40, 185), (35, 191))
SHIELD_IMPACT_AREA_SIZE = (72, 36)  # Source pixels, directly above the rim.
PLAYER_AXE_IMAGE = "HoodMan_Axe_2048x2048.png"
AXE_PROJECTILE_IMAGE = "HoodMan_Axe_Projectile_256.png"
STEEL_CLUB_PROJECTILE_IMAGE = "HoodMan_SteelClub_Projectile_256.png"
STEEL_CLUB_SWING_SOUND = "steel_club_heavy_hit_pico2d.wav"
STEEL_CLUB_THROW_DAMAGE = 50
KNIFE_THROW_DAMAGE = 40
KNIFE_PROJECTILE_IMAGE = "hoodman_throw_combat_knife.png"
# Opaque blade and grip within the right-facing 256px projectile sprite.
KNIFE_PROJECTILE_CLIP = (58, 114, 139, 40)
KNIFE_PROJECTILE_SCALE = 56 * SPRITE_SCALE / KNIFE_PROJECTILE_CLIP[2]
PIPE_THROW_DAMAGE = 50
STEEL_PIPE_SWING_SOUND = "floraphonic_metal_whoosh_hit for steel pipe_pico2d .wav"
PIPE_PROJECTILE_IMAGE = "HoodMan_SteelPipe_Projectile.png"
# Crop the pipe from its padded 1254px canvas and match the held pipe's length.
PIPE_PROJECTILE_CLIP = (159, 491, 934, 254)
PIPE_PROJECTILE_SCALE = 88 * SPRITE_SCALE / PIPE_PROJECTILE_CLIP[2]
CLIPPED_THROW_SPRITES = {
    "combat_knife": (KNIFE_PROJECTILE_IMAGE, KNIFE_PROJECTILE_CLIP, KNIFE_PROJECTILE_SCALE),
    "steel_pipe": (PIPE_PROJECTILE_IMAGE, PIPE_PROJECTILE_CLIP, PIPE_PROJECTILE_SCALE),
}
AXE_THROW_DAMAGE = 60
THROWN_WEAPON_RELEASE_FRAME = 4  # Fifth cell of the throw animation, counted from zero.
THROWN_WEAPON_TURNS_PER_SECOND = 8.0
# The held club spans about 108 source pixels end to end. The loose sprite,
# rotated into its resting pose, occupies only 93 x 25 of its transparent canvas.
STEEL_CLUB_DRAW_SCALE = 108 * SPRITE_SCALE / 93


class ThrownWeaponSprite(NamedTuple):
    image: str
    scale: float
    rest_angle: float  # Degrees counterclockwise when facing right.
    rest_height: float


THROWN_WEAPON_SPRITES = {
    # The upright shield is 90 px wide, so it rests 90 px tall on its side.
    "shield_item": ThrownWeaponSprite(SHIELD_PROJECTILE_IMAGE, SPRITE_SCALE, 90.0, 90 * SPRITE_SCALE),
    "steel_club": ThrownWeaponSprite(STEEL_CLUB_PROJECTILE_IMAGE, STEEL_CLUB_DRAW_SCALE,
                                     63.4, 25 * STEEL_CLUB_DRAW_SCALE),
    # Both axe images use the same source size. At 90 degrees the loose blade is 64 px tall.
    "axe": ThrownWeaponSprite(AXE_PROJECTILE_IMAGE, SPRITE_SCALE, 90.0, 64 * SPRITE_SCALE),
}
PLAYER_EQUIPPED_SHEETS = {"pistol": PLAYER_PISTOL_IMAGE, "ar_rifle": PLAYER_RIFLE_IMAGE,
                          "boss_rifle": PLAYER_BOSS_RIFLE_IMAGE,
                          "steel_club": PLAYER_STEEL_CLUB_IMAGE, "axe": PLAYER_AXE_IMAGE,
                          "shield_item": PLAYER_SHIELD_IMAGE, "sword": PLAYER_SWORD_IMAGE,
                          "hammer": PLAYER_HAMMER_IMAGE}
PISTOL_SHOT_SOUND = "hoodman_single_gunshot.wav"
PISTOL_RELOAD_SOUND = "hoodman_pistol_reload.wav"
RIFLE_SHOT_SOUND = "assets/hoodman_ak47_single_shot.wav"
RIFLE_RELOAD_SOUND = "HoodMan_Rifle_Reload_pico2d.wav"
PLAYER_PISTOL_DAMAGE = 70
PLAYER_PISTOL_MAGAZINE_SIZE = 7
PLAYER_RIFLE_DAMAGE = 20
PLAYER_RIFLE_MAGAZINE_SIZE = 20
PLAYER_RIFLE_FIRE_INTERVAL = 0.1
BOSS_RIFLE_THROW_DAMAGE = 20
# Muzzle positions in source pixels relative to the feet, on flash columns 2 and 5.
PLAYER_RIFLE_FLASH_OFFSETS = {
    "SHOOT": ((83, 126), (84, 125)),
    "WALK_SHOOT": ((83, 135), (85, 132)),
    "RUN_SHOOT": ((86, 132), (88, 133)),
}


class RifleFire(NamedTuple):
    damage: int
    flash_frames: tuple[int, ...]
    muzzle_offsets: dict[str, tuple[tuple[int, int], ...]]


PLAYER_RIFLES = {
    "ar_rifle": RifleFire(PLAYER_RIFLE_DAMAGE, (1, 4), PLAYER_RIFLE_FLASH_OFFSETS),
    # Native muzzle positions from the feet in each locomotion frame, before recoil.
    "boss_rifle": RifleFire(40, (), {
        "IDLE": ((57, 73), (56, 68), (56, 64), (56, 72), (55, 79), (56, 81), (55, 74), (56, 73)),
        "WALK": ((55, 72), (56, 70), (55, 69), (53, 70), (53, 73), (54, 75), (55, 71), (54, 72)),
        "RUN":  ((53, 65), (54, 63), (55, 64), (56, 68), (52, 70), (54, 69), (53, 60), (50, 63)),
        "JUMP": ((54, 42), (54, 61), (52, 64), (51, 72), (50, 74), (52, 70), (52, 53), (52, 51)),
    }),
}
FIREARM_MAGAZINE_SIZES = {"pistol": PLAYER_PISTOL_MAGAZINE_SIZE,
                          **dict.fromkeys(PLAYER_RIFLES, PLAYER_RIFLE_MAGAZINE_SIZE)}
# Includes the magazine already in the gun.
FIREARM_MAGAZINE_COUNTS = {"pistol": 4, **dict.fromkeys(PLAYER_RIFLES, 3)}
PLAYER_PISTOL_RANGE = 480.0
PLAYER_PISTOL_SHOOT_FRAME = 2  # First muzzle flash, zero-based column in each shooting row.
# Barrel tip in source pixels (right of cell center, above cropped feet), by frame.
PLAYER_PISTOL_MUZZLE_OFFSETS = {
    "IDLE": ((58, 106), (58, 104), (57, 98), (60, 103), (58, 103), (59, 104), (60, 98), (57, 104)),
    "WALK": ((65, 123), (65, 121), (65, 119), (65, 119), (65, 121), (65, 119), (65, 119), (65, 119)),
    "RUN": ((80, 120), (81, 117), (81, 115), (84, 119), (83, 122), (82, 121), (79, 116), (78, 121)),
    "WALK_SHOOT": ((65, 123), (65, 121), (59, 127), (65, 119), (65, 121), (65, 119), (59, 126), (65, 119)),
    "RUN_SHOOT": ((80, 120), (81, 117), (78, 121), (84, 119), (83, 122), (82, 121), (76, 121), (78, 121)),
    "JUMP": ((78, 114), (73, 113), (74, 106), (75, 101), (73, 98), (75, 100), (72, 110), (68, 111)),
    "SHOOT": ((77, 118), (76, 120), (68, 131), (72, 132), (72, 130), (75, 118), (73, 118), (71, 120)),
}
WEAPON_POSE_IMAGES = {
    "combat_knife": "HoodMan_CombatKnife_changed_version_8x8.png",
    "steel_pipe": "HoodMan_CompactPipe_8x9_2048x2304.png",
}
WEAPON_POSE_SCALE = SPRITE_SCALE
WEAPON_SHEET_ROWS = {"combat_knife": 8, "steel_pipe": 9}
WEAPON_POSE_ROWS = {
    "combat_knife": {"IDLE": 1, "WALK": 2, "RUN": 3, "JUMP": 4,
                     "HIT": 7, "DYING": 8, "DEAD": 8},
    "steel_pipe": {"IDLE": 1, "WALK": 2, "RUN": 3, "JUMP": 4,
                   "HIT": 8, "DYING": 9, "DEAD": 9},
}
WEAPON_AIRBORNE_ROWS = {"steel_pipe": 7}
WEAPON_AIM_TIME_SCALE = 0.2
WEAPON_DIVE_TIME_SCALE = 2.0
WEAPON_DIVE_SPEED = 720.0
WEAPON_DIVE_FALL_SPEED = 1000.0
WEAPON_DIVE_AFTERIMAGE_INTERVAL = 0.04
WEAPON_DIVE_AFTERIMAGE_DURATION = 0.32
WEAPON_DIVE_AFTERIMAGE_OPACITY = 0.5
WEAPON_HIT_FPS = 40.0  # Brief 8-frame flinch, then equipped IDLE after 0.2 seconds.
COMBAT_IMAGE = "HoodMan_BasicAttack_4Moves_8Frames_2048x1024.png"
STRONG_ATTACK_IMAGE = "HoodMan_StrongAttacks_Rows_1_3_5_2048x768.png"
STRONG_HIT_IMAGE = "HoodMan_Enemy_StrongHit_2048x1280.png"
STRONG_ATTACK_FPS = 16.0
STRONG_ATTACK_COOLDOWNS = {"q": 5.0, "w": 10.0, "e": 5.0}
STRONG_HIT_FPS = 16.0
AIR_KICK_TIME_SCALE = 0.2
AIR_KICK_STRIKE_FRAMES = (3, 5)
AIR_KICK_HOLD_FRAME = 4
AIR_KICK_MAX_COUNT = 2
# The new artwork occupies less of each cell; match the existing actor heights.
SPRITE_IMAGE_SCALES = {
    **dict.fromkeys(WEAPON_POSE_IMAGES.values(), WEAPON_POSE_SCALE),
    # The resized eight-column rifle sheet uses the same in-game proportions as 256px cells.
    PLAYER_BOSS_RIFLE_IMAGE: BOSS_RIFLE_SCALE,
    PLAYER_BOSS_RIFLE_FIRE_IMAGE: BOSS_RIFLE_SCALE,
    STRONG_ATTACK_IMAGE: 1.0,
    STRONG_HIT_IMAGE: 1.0,
}
# Key, name, player row, damage, enemy hit row, reach, height, active frames.
STRONG_MOVE_SPECS = (
    ("q", "양주먹 내지르기", 1, 35, 1, 140.0, 146.0, (3, 4, 5)),
    ("w", "공중 연속 발차기", 2, 45, 4, 140.0, 170.0, AIR_KICK_STRIKE_FRAMES),
    ("e", "어퍼컷", 3, 25, 3, 120.0, 190.0, (3, 4)),
)
COMBAT_JAB_FPS = 32.0
COMBAT_STRAIGHT_FPS = 20.0
COMBAT_KICK_FPS = 14.0
STEEL_PIPE_ATTACK_FPS = 20.0
PLAYER_ACTIVE_FRAMES = (3, 4)
CLUB_HIT_IMAGE = "club_hit_effect_4x2.png"
PUNCH_KICK_HIT_IMAGE = "punch_kick_hit_effect_4x2.png"
HIT_EFFECT_IMAGES = (CLUB_HIT_IMAGE, PUNCH_KICK_HIT_IMAGE)
HIT_EFFECT_FPS = 20.0
HIT_EFFECT_COLUMNS = 4
HIT_EFFECT_ROWS = 2
HIT_EFFECT_SIZE = 128.0  # Display cell width; both 512px source cells use 0.25 scale.
# Key, name, one-based source row, damage, horizontal reach, attack height, FPS.
COMBAT_MOVE_SPECS = (
    ("a", "왼손 잽", 3, 10, 95.0, 146.0, COMBAT_JAB_FPS),
    ("s", "오른손 스트레이트", 4, 15, 105.0, 146.0, COMBAT_STRAIGHT_FPS),
    ("d", "왼발 차기", 1, 20, 115.0, 146.0, COMBAT_KICK_FPS),
    ("f", "오른발 차기", 2, 25, 130.0, 146.0, COMBAT_KICK_FPS),
)
WEAPON_NAMES = {"combat_knife": "단검", "steel_pipe": "쇠파이프", "pistol": "권총",
                "steel_club": "쇠몽둥이", "axe": "도끼", "ar_rifle": "AR 소총",
                "shield_item": "방패", "sword": "검", "boss_rifle": "최종 병기 소총", "hammer": "망치"}
WEAPON_HIT_IMAGES = {"combat_knife": PUNCH_KICK_HIT_IMAGE, "steel_pipe": CLUB_HIT_IMAGE}
# Impact windows follow the source strike poses; jump attacks hit on their downswing.
WEAPON_MOVE_SPECS = {
    "combat_knife": (
        ("a", "단검 찌르기", 5, 10, 120.0, 146.0, COMBAT_JAB_FPS, (3, 4)),
    ),
    "steel_pipe": (
        ("a", "쇠파이프 내려치기", 5, 40, 128.0, 146.0, STEEL_PIPE_ATTACK_FPS, (4, 5)),
        ("d", "쇠파이프 도약 내려찍기", 7, 60, 136.0, 146.0, 17.5, (5, 6)),
    ),
}
# Retired H/J/K/L art is preserved but never loaded by normal gameplay.
ARCHIVED_COUNTER_IMAGES = (
    "before_sheets/HoodMan_Counter_Player_2048x1024.png",
    "before_sheets/HoodMan_Counter_Enemy_2048x1024.png",
)
ENEMY_IMAGE = "HoodMan_StreetThug_FINAL_2048x1536.png"
AXE_ENEMY_IMAGE = "HoodMan_AxeEnemy_8x7.png"
HAMMER_ENEMY_IMAGE = "HoodMan_HammerEnemy_8x7.png"
HAMMER_DASH_AREA_IMAGE = "HoodMan_HammerDashArea_8x1.png"
GIANT_ENEMY_IMAGE = "HoodMan_Brute_8x5_ScreenHeight405.png"
AXE_ENEMY_UNARMED_IMAGE = "HoodMan_AxeEnemy_Unarmed_HitFallFix_8x7.png"
ARCHIVED_AXE_ENEMY_IMAGE = "before_sheets/axe_enemy_pico2d_256x256.png"
AXE_ENEMY_MAX_HP = 400
AXE_ENEMY_DAMAGE = 40
AXE_ENEMY_THROW_DAMAGE = 50
AXE_RETURN_RANGE = 576.0
# A returning axe sweeps across the melee lanes on either side of the player's depth.
AXE_RETURN_HIT_DEPTH = 2 * ATTACK_DEPTH_TOLERANCE
AXE_ENEMY_PUNCH_DAMAGE = 15
AXE_ENEMY_KICK_DAMAGE = 20
AXE_ENEMY_THROW_MIN_DISTANCE = 180.0
AXE_ENEMY_THROW_WARNING = 1.0
SHIELD_SOLDIER_IMAGE = "hoodman_shield_soldier.png"
SHIELD_SOLDIER_MAX_HP = 400
SHIELD_SOLDIER_DAMAGE = 40
SHIELD_SOLDIER_ACTIVE_FRAMES = (3, 4)  # Fifth-row shield swing, zero-based columns.
SHIELD_SOLDIER_GUARD_DAMAGE_SCALE = 0.5
RESEARCHER_IMAGE = "hoodman_researcher_changed_version.png"
RESEARCHER_MAX_HP = 200
RESEARCHER_DAMAGE = 40
RESEARCHER_PUNCH_DAMAGE = 15
RESEARCHER_MAGAZINE_SIZE = PLAYER_PISTOL_MAGAZINE_SIZE
RESEARCHER_SHOOT_RANGE = 480.0
RESEARCHER_SHOOT_FRAME = 3  # Muzzle flash in the fourth row, zero-based column.
RESEARCHER_AIM_DURATION = 0.5  # Game-time warning, independent of attack-speed rolls.
RESEARCHER_AIM_DOT_SPACING = 12.0
RESEARCHER_AIM_DOT_RADIUS = 2
RESEARCHER_AIM_COLOR = (255, 45, 55)
RESEARCHER_RELOAD_FPS = 8.0
# Source firing pose: cell center x=128, barrel exit (190, 120), feet y=231.
RESEARCHER_MUZZLE_X = 46.5
RESEARCHER_MUZZLE_HEIGHT = 83.25
RESEARCHER_BULLET_IMAGE = "bullet_for_researcher.png"
RESEARCHER_BULLET_SCALE = 0.125  # Copper body about 10x5px; trail grows backward.
RESEARCHER_BULLET_ANCHOR_Y = 127.5
RESEARCHER_BULLET_HALF_WIDTH = 5.0
RESEARCHER_BULLET_HALF_HEIGHT = 2.5
RESEARCHER_BULLET_SPEED = 900.0
RESEARCHER_BULLET_FPS = 16.0
RESEARCHER_BULLET_STRAIGHT_RANGE = 1125.0  # Preserve the former 1.25s straight flight.
RESEARCHER_BULLET_GRAVITY = 900.0  # After the straight range, in world px/s².
AR_SOLDIER_IMAGE = "AR_soldier_pico2d_reload_fixed_2048x1792.png"
FINAL_BOSS_IMAGE = "HoodMan_FinalBoss_8x12_MuzzleFlash_Pico2D.png"
FINAL_BOSS_PUNCH_SOUND = "metal_punch_whoosh_soft_electric_motor_pico2d (1).wav"
FINAL_BOSS_KNIFE_THROW_WARNING = 1.0
ARCHIVED_AR_SOLDIER_IMAGES = (
    "before_sheets/AR_soldier.png",
    "before_sheets/AR_soldier_pico2d_2048x1792.png",
)
AR_SOLDIER_MAX_HP = 300
AR_SOLDIER_DAMAGE = 50
AR_SOLDIER_MAGAZINE_SIZE = PLAYER_RIFLE_MAGAZINE_SIZE
AR_SOLDIER_RELOAD_FPS = 8.0
AR_SOLDIER_FIRE_INTERVAL = 0.1  # Ten rounds/second on the shared gameplay clock.
AR_SOLDIER_FIRE_FRAMES = (2, 3, 4, 5)  # Row-4 muzzle-flash/recoil loop, zero-based.
AR_SOLDIER_SHOOT_RANGE = 600.0
AR_SOLDIER_SHOOT_FRAME = 2  # First muzzle flash in source row 4, zero-based column.
AR_SOLDIER_AIM_DURATION = 0.5
AR_SOLDIER_AIM_CANCEL_DELAY = 0.5  # Vertical-dodge reaction only; pursuit speed is unchanged.
AR_SOLDIER_SPACING_DEPTH = 192.0  # Full sprite-height lanes, not compressed melee depth.
# New planted firing pose: center x=128, barrel exit near (208, 143), feet y=248.
AR_SOLDIER_MUZZLE_X = 60.0
AR_SOLDIER_MUZZLE_HEIGHT = 78.75
RIFLE_BULLET_IMAGE = "rifle_bullet_flying_8frames_pico2d.png"
RIFLE_BULLET_SCALE = 0.0625  # Visible round/trail about 14x5px, not a full-size sprite.
RIFLE_BULLET_ANCHOR_Y = 127.5
RIFLE_BULLET_HALF_WIDTH = 7.5
RIFLE_BULLET_HALF_HEIGHT = 2.5
RIFLE_BULLET_SPEED = 1200.0
RIFLE_BULLET_FPS = 16.0
RIFLE_BULLET_RANGE = 1200.0  # Straight flight only, then expire; no landed ammunition.
SNIPER_IMAGE = "HoodMan_Sniper_8x7.png"
SNIPER_BULLET_IMAGE = "Sniper_bullet.png"
SNIPER_TARGET_IMAGE = "Sniper_Target.png"
SNIPER_LOCKED_IMAGE = "Sniper_Red_Target.png"
SNIPER_MAX_HP = 250
SNIPER_DAMAGE = 90
SNIPER_MAGAZINE_SIZE = 4
SNIPER_RECOVERY = 1.5
SNIPER_RELOAD_TIME = 2.0
SNIPER_TRACK_SPEED = 480.0  # Base reticle speed against a stationary player.
SNIPER_LOCK_FLASH = 0.22
ENEMY02_IMAGE = "HOOD_MAN_enemy02.png"
SWORD_ENEMY_IMAGE = "HoodMan_SwordEnemy_TwoHand_8x7.png"
CITY_STAGE_IMAGES = ("cityStage1_ground_300px_1672x941.png", "cityStage2_ground_300px_1672x941.png")
ARCHIVED_CITY_STAGE_IMAGES = ("before_sheets/cityStage-1.png", "before_sheets/cityStage-2.png")
ENEMY02_STAGE_IMAGES = CITY_STAGE_IMAGES
ENEMY02_BOUNDARY_PADDING = 128.0  # Living attack/effect envelope reaches 126.75px.
# Attack name: (one-based source row, damage for the whole motion, active frames).
ENEMY02_ATTACKS = {
    "clubs": (4, 30, (3, 4, 5)),
    "slam": (5, 50, (5, 6)),
}
SWORD_ENEMY_ATTACKS = {
    "slash": (4, 30, (4, 5, 6)),
    "slam": (5, 40, (6,)),
}
ENEMY02_LEAP_MIN_DISTANCE = 320.0
ENEMY02_LEAP_MAX_DISTANCE = 640.0
ENEMY02_LEAP_COOLDOWN = 2.0  # From landing/interruption until the next leap.
CAR_IMAGE = "before_sheets/HOOD_MAN_car_attached_wheels_8f_pico2d.png"  # Legacy diagnostics only.
PLAYER_CAR_HIT_IMAGE = "before_sheets/hoodman_car_hit_8frames_2048x256.png"
ENEMY_CAR_HIT_IMAGE = "before_sheets/street_thug_car_hit_8frames_2048x256.png"
ARCHIVED_CAR_HIT_IMAGES = (PLAYER_CAR_HIT_IMAGE, ENEMY_CAR_HIT_IMAGE)  # Legacy diagnostics only.
CAR_SCALE = 0.75
CAR_FPS = 16.0
CAR_GROUND_Y = 64.0
CAR_GROUND_ANCHOR = 198.0  # Wheel contact measured from the top of a 512x256 cell.
CAR_HALF_WIDTH = 164.0  # Solid body only; exclude the exhaust trail.
CAR_HEIGHT = 90.0
CAR_DEPTH_TOLERANCE = 24.0
CAR_SPEED_RANGE = (1120.0, 1680.0)
CAR_INITIAL_DELAY = 0.35
CAR_PASS_DELAY = (0.4, 1.0)
CAR_SPAWN_MARGIN = 220.0
CAR_HIT_FPS = 12.0
CAR_HIT_SPEED = 360.0
CAR_HIT_FRICTION = 600.0
DROP_ITEM_IMAGES = {
    "combat_knife": "hoodman_drop_combat_knife_8f.png",
    "steel_pipe": "hoodman_drop_steel_pipe_8f.png",
}
DROP_ITEM_COUNT_RANGE = (15, 15)  # Fixed total per stage; kinds and positions stay random.
DROP_ITEM_FRAMES = 8
DROP_ITEM_FPS = 8.0
DROP_ITEM_SCALE = 0.5
# Source weapons bob above a separate shadow. Clip them independently so each
# frame's weapon bottom and the fixed shadow center share the same ground_y.
DROP_ITEM_BODY_TOPS = {
    "combat_knife": (102, 101, 100, 99, 100, 101, 102, 103),
    "steel_pipe": (96, 95, 94, 93, 94, 95, 96, 97),
}
DROP_ITEM_BODY_HEIGHTS = {"combat_knife": 40, "steel_pipe": 53}
DROP_ITEM_SHADOW_TOP = 155
DROP_ITEM_SHADOW_HEIGHT = 9
DROP_ITEM_HALF_WIDTH = 48.0
DROP_ITEM_HEIGHT = max(DROP_ITEM_BODY_HEIGHTS.values()) * DROP_ITEM_SCALE
DROP_ITEM_SHADOW_HALF_DEPTH = DROP_ITEM_SHADOW_HEIGHT / 2 * DROP_ITEM_SCALE
DROP_ITEM_EXIT_GAP = 24.0
WEAPON_PICKUP_RANGE = 72.0
WEAPON_PICKUP_DEPTH = 32.0
WEAPON_DROP_HAND_HEIGHT = 70.0
WEAPON_PROMPT_GAP = 14.0
HP_IMAGE = "HoodMan_HP_pico2d.png"
STAGE_IMAGE = "changed_first_map.png"
ARCHIVED_FIRST_STAGE_IMAGE = "before_sheets/changed_first_map_no_door.png"
SECOND_STAGE_IMAGE = "newStage-2_floor300_1672x941.png"
ARCHIVED_SECOND_STAGE_IMAGE = "before_sheets/newStage-2.png"
ARCHIVED_TWO_FLOOR_IMAGE = "before_sheets/HoodMan_2F_Map_1672x941.png"
ARCHIVED_TWO_FLOOR_WALKABLE_BOUNDS = (0.0, 56.0, WORLD_WIDTH, 136.0)
DOOR_IMAGES = {
    "door": "before_sheets/HoodMan_Door_pico2d.png",
    "warehouse_shutter": "before_sheets/HoodMan_Warehouse_Shutter_pico2d.png",
}
DOOR_CELL_SIZE = 256
DOOR_FRAMES = 8
DOOR_FPS = 12.0
# Closed artwork bounds within a cell: left, top, width, height. Keep the hinge
# and shutter header fixed while the full transparent cell changes pose.
DOOR_CLOSED_BOUNDS = {
    "door": (69, 11, 110, 210),
    "warehouse_shutter": (17, 11, 219, 215),
}
# Opening rectangles measured in the background's top-left source coordinates.
STAGE_DOOR_SPECS = {
    ARCHIVED_FIRST_STAGE_IMAGE: (
        ("door", (250, 400, 83, 173)),
        ("warehouse_shutter", (1333, 417, 211, 202)),
    ),
    ARCHIVED_TWO_FLOOR_IMAGE: (
        ("door", (182, 567, 83, 137)),
        ("door", (412, 253, 83, 137)),
        ("door", (1366, 253, 85, 137)),
        ("warehouse_shutter", (1334, 544, 214, 201)),
    ),
}
STAGE_DOOR_FLOORS = {ARCHIVED_FIRST_STAGE_IMAGE: (0, 0), ARCHIVED_TWO_FLOOR_IMAGE: (0, 1, 1, 0)}
STAGE_DOOR_MAP_SIZE = (1672, 941)
# Source-background foreground props that must stay in front of animated doors.
# Preserve the warehouse air conditioner, its lower edge and mounting shadow.
STAGE_DOOR_FOREGROUND_RECTS = {ARCHIVED_FIRST_STAGE_IMAGE: ((1482, 375, 78, 60),)}
# Archived map only: source rows 395..445, above the metal fascia.
STAGE_UPPER_FLOOR_BOUNDS = {ARCHIVED_TWO_FLOOR_IMAGE: (0.0, 452.0, WORLD_WIDTH, 502.0)}
UPPER_PLATFORM_JUMP_CLEARANCE = 24.0
# Feet follow the steps, not a vertical teleport. Both endpoints are on a floor.
STAGE_STAIR_PATHS = {
    ARCHIVED_TWO_FLOOR_IMAGE: (((238.0, 136.0), (252.0, 168.0),
                               (484.0, 454.0), (500.0, 476.0)),),
}
STAIR_SPEED = 240.0
STAIR_FOLLOW_DISTANCE = 100.0  # Enemy spacing along the steps, not on the waiting floor.
STAIR_ENTRY_RADIUS = 40.0
STAIR_QUEUE_RADIUS = 200.0
STAIR_QUEUE_GAP = 100.0
STAIR_JUMP_CATCH_RADIUS = 28.0
STAIR_JUMP_CATCH_MIN_HEIGHT = 16.0
STAIR_REGRAB_DELAY = 0.2
ENEMY_DROP_DELAY_RANGE = (0.0, 0.35)
FACTORY_OUTSIDE_IMAGE = "factory_loading_dock_no_stairs_1672x941.png"
ARCHIVED_FACTORY_OUTSIDE_IMAGE = "before_sheets/hood_man_factory_loading_dock_1672x941.png"
FACTORY_EXTERIOR_IMAGE = "factoryOutside_no_door.png"
FACTORY_GATE_IMAGE = "factory_gate_8x2_compatible.png"
# Opening in the background (left, top, width, height), in source pixels.
FACTORY_GATE_RECT = (532, 222, 606, 434)
FACTORY_GATE_FPS = 3.0
FACTORY_GATE_DURATION = DOOR_FRAMES / FACTORY_GATE_FPS
FACTORY_GATE_ENTRY_DEPTH = 24.0
FACTORY_FADE_DURATION = 1.0
ARCHIVED_FACTORY_EXTERIOR_IMAGE = "before_sheets/HOOD_MAN_Factory_Exterior_1672x941.png"
AXE_ENEMY_STAGE_IMAGES = (FACTORY_OUTSIDE_IMAGE, FACTORY_EXTERIOR_IMAGE)
FACTORY_INSIDE_IMAGES = ("factoryInside-1.png", "factoryStage-2.png")
LAB_STAGE_IMAGES = ("labStage-1_floor300_1672x941.png", "labStage-2_floor300_1672x941.png")
ARCHIVED_LAB_STAGE_IMAGES = ("before_sheets/labStage-1_new_1672x941.png",
                            "before_sheets/labStage-2_new_1672x941.png")
BOSS_STAGE_IMAGES = ("bossStage_floor300_1672x941.png", "bossStage-2_floor300_1672x941.png")
ARCHIVED_BOSS_STAGE_IMAGES = ("before_sheets/bossStage-1.png", "before_sheets/bossStage-2.png")
STAGE_IMAGES = (STAGE_IMAGE, SECOND_STAGE_IMAGE, *CITY_STAGE_IMAGES,
                FACTORY_EXTERIOR_IMAGE, FACTORY_OUTSIDE_IMAGE, *FACTORY_INSIDE_IMAGES,
                *LAB_STAGE_IMAGES, *BOSS_STAGE_IMAGES)
DEMO_STAGE_IMAGES = (STAGE_IMAGE, CITY_STAGE_IMAGES[0], FACTORY_EXTERIOR_IMAGE,
                     FACTORY_INSIDE_IMAGES[0], LAB_STAGE_IMAGES[0], BOSS_STAGE_IMAGES[0])
STAGE_REINFORCEMENTS = {
    **dict.fromkeys((STAGE_IMAGE, SECOND_STAGE_IMAGE, *CITY_STAGE_IMAGES, *LAB_STAGE_IMAGES),
                    REINFORCEMENT_DELAYS),
    **dict.fromkeys(AXE_ENEMY_STAGE_IMAGES, (1.0,)),
}
STAGE_LOADING_IMAGE = "HOOD_MAN_STAGE_LOADING_1280x720.png"
STAGE_LOADING_DURATION = 1.0
DEMO_STAGE_LOADING_DURATION = 0.5
STAGE_LOADING_TRANSITIONS = ((1, 2), (2, 1), (3, 4), (4, 3), (5, 6), (6, 5),
                             (7, 8), (8, 7), (9, 10), (10, 9))
STAGE_ARROW_IMAGES = {-1: "arrow_left_yellow.png", 1: "arrow_right_yellow.png"}
STAGE_ARROW_WIDTH = 96.0
STAGE_ARROW_Y = GROUND_Y
STAGE_ARROW_SWAY_AMPLITUDE = 6.0
STAGE_ARROW_SWAY_PERIOD = 1.6
STAGE_EXIT_MARGIN = 80.0
STAGE_ENTRY_MARGIN = 128.0
STAGE_SCALE = 1.0
STAGE_IMAGE_HEIGHT = 941.0
# Walking line measured upward from the source image's bottom edge (941 - 797).
STAGE_GROUND_Y = 144.0
STAGE_GROUND_ANCHORS = {
    TRAINING_ROOM_IMAGE: GROUND_Y,
    FACTORY_OUTSIDE_IMAGE: 100.0,
    FACTORY_EXTERIOR_IMAGE: 100.0,
    # Keep feet on the raised lab walkway, above the foreground machinery.
    **dict.fromkeys(LAB_STAGE_IMAGES, 280.0),
}
# World-space foot regions, below the buildings/props and above the foreground.
# Optional convex polygons override a stage's rectangle (counterclockwise vertices).
STAGE_WALKABLE_BOUNDS = (
    # Flat first map: the full paved floor, source rows 620..900.
    # World y = 100 - 144 + 941 - source_y; stop before the foreground curb/drain.
    (0.0, -3.0, WORLD_WIDTH, 277.0),
    # Expanded second alley: source rows 658..941, below the entrance step bases.
    # The floor reaches the source bottom edge; pictured steps are background only.
    (0.0, -44.0, WORLD_WIDTH, 239.0),
    # New cities: the complete sidewalk and road, down to the source bottom edge.
    # World y = 100 - 144 + 941 - source_y; building feet are at rows 650 / 618.
    (0.0, -44.0, WORLD_WIDTH, 247.0),
    (0.0, -44.0, WORLD_WIDTH, 279.0),
    # Expanded factory exterior: source rows 657..941, below wall/prop bases.
    # Keep the original 100px ground anchor: world y = 941 - source_y.
    (0.0, 0.0, WORLD_WIDTH, 284.0),
    # Stair-free loading dock: full concrete floor, source rows 683..896.
    # The raised loading platform/fascia and foreground drainage grate are not floor.
    (0.0, 45.0, WORLD_WIDTH, 258.0),
    # factoryInside-1: full tiled floor below equipment/chair feet, before the front fascia.
    # Keep the 144px ground anchor: world y = 897 - source_y; source rows 725..900.
    (0.0, -3.0, WORLD_WIDTH, 172.0),
    # factoryStage-2: source rows 697..881, below equipment and inside the viewport.
    (0.0, 16.0, WORLD_WIDTH, 200.0),
    # New lab floors: below equipment/platform bases, before foreground metal grates.
    # Keep anchor 280: world y = 761 - source_y; source rows 583..870 / 522..809.
    (0.0, -109.0, WORLD_WIDTH, 178.0),
    (0.0, -48.0, WORLD_WIDTH, 239.0),
    # Expanded boss floors: below equipment/furniture, through the front tile lip.
    # Keep anchor 144: world y = 897 - source_y; source rows 650..925 / 655..917.
    (0.0, -28.0, WORLD_WIDTH, 247.0),
    (0.0, -20.0, WORLD_WIDTH, 242.0),
)
STAGE_WALKABLE_POLYGONS = {}
# Spawn on the sidewalk, while pursuit can still use the full city floor.
STAGE_ENEMY_SPAWN_BOUNDS = {
    CITY_STAGE_IMAGES[0]: (0.0, 200.0, WORLD_WIDTH, 247.0),
    CITY_STAGE_IMAGES[1]: (0.0, 208.0, WORLD_WIDTH, 279.0),
}

# State: (one-based source row, frames per second, loop).
PLAYER_ANIMATIONS = {
    "IDLE": (1, 7.0, True),
    "WALK": (2, 10.0, True),
    "RUN": (3, 13.0, True),
    "JUMP": (4, 10.0, False),
    "HIT": (6, 12.0, False),
    "CAR_HIT": (1, CAR_HIT_FPS, False),
    "DYING": (5, 10.0, False),
    "DEAD": (5, 10.0, False),
}
ARMED_PLAYER_POSES = {
    **PLAYER_ANIMATIONS,
    "HIT": (7, 12.0, False),
    "DYING": (8, 10.0, False),
    "DEAD": (8, 10.0, False),
}
PLAYER_PISTOL_ANIMATIONS = {
    **ARMED_PLAYER_POSES,
    "SHOOT": (5, 16.0, False),
    "RELOAD": (6, 8.0, False),
    "WALK_SHOOT": (9, 16.0, False),
    "RUN_SHOOT": (10, 16.0, False),
    "WALK_RELOAD": (11, 8.0, False),
    "RUN_RELOAD": (12, 8.0, False),
}
PLAYER_RIFLE_ANIMATIONS = {
    **PLAYER_ANIMATIONS,
    "SHOOT": (5, 30.0, False),
    "RELOAD": (6, 8.0, False),
    "WALK_SHOOT": (7, 30.0, False), "RUN_SHOOT": (8, 30.0, False),
    "WALK_RELOAD": (9, 8.0, False), "RUN_RELOAD": (10, 8.0, False),
    "HIT": (11, 12.0, False), "DYING": (12, 10.0, False), "DEAD": (12, 10.0, False),
}
PLAYER_BOSS_RIFLE_ANIMATIONS = {
    **PLAYER_RIFLE_ANIMATIONS,
    "SHOOT": PLAYER_ANIMATIONS["IDLE"],  # Firing follows the player's current gait.
    "RELOAD": (10, 8.0, False), "WALK_RELOAD": (13, 8.0, False), "RUN_RELOAD": (14, 8.0, False),
}
EQUIPPED_ANIMATIONS = {"steel_club": ARMED_PLAYER_POSES, "axe": ARMED_PLAYER_POSES,
                       "hammer": ARMED_PLAYER_POSES,
                       "sword": {**ARMED_PLAYER_POSES, "SWORD_PARRY": (6, SWORD_PARRY_FPS, True)},
                       "shield_item": {**PLAYER_ANIMATIONS, "GUARD": (6, 12.0, False),
                                       "HIT": (9, 12.0, False), "DYING": (10, 10.0, False),
                                       "DEAD": (10, 10.0, False)},
                       "pistol": PLAYER_PISTOL_ANIMATIONS, "ar_rifle": PLAYER_RIFLE_ANIMATIONS,
                       "boss_rifle": PLAYER_BOSS_RIFLE_ANIMATIONS}
ENEMY_ANIMATIONS = {
    "IDLE": (1, 7.0, True),
    "WALK": (2, 10.0, True),
    "RUN": (3, 13.0, True),
    "ATTACK": (4, ENEMY_MELEE_ATTACK_FPS, False),
    "HIT": (5, 12.0, False),
    "CAR_HIT": (1, CAR_HIT_FPS, False),
    "KNOCKBACK": (5, 12.0, False),
    "DYING": (6, 10.0, False),
    "DEAD": (6, 10.0, False),
}
RANGED_ENEMY_ANIMATIONS = {**ENEMY_ANIMATIONS, "ATTACK": (4, ENEMY_RANGED_ATTACK_FPS, False)}
AXE_ENEMY_ANIMATIONS = {
    **ENEMY_ANIMATIONS,
    "CAR_HIT": (6, CAR_HIT_FPS, False),
}
AXE_ENEMY_UNARMED_ANIMATIONS = {
    **AXE_ENEMY_ANIMATIONS,
    "HIT": (6, 12.0, False), "KNOCKBACK": (6, 12.0, False),
    "DYING": (7, 10.0, False), "DEAD": (7, 10.0, False),
    "CAR_HIT": (7, CAR_HIT_FPS, False),
}
RESEARCHER_ANIMATIONS = {
    **RANGED_ENEMY_ANIMATIONS,
    "RELOAD": (5, RESEARCHER_RELOAD_FPS, False),
    "HIT": (6, 12.0, False),
    "KNOCKBACK": (6, 12.0, False),
    "DYING": (7, 10.0, False),
    "DEAD": (7, 10.0, False),
    "CAR_HIT": (7, CAR_HIT_FPS, False),
}
RESEARCHER_UNARMED_MOVEMENT = {
    "IDLE": (9, 7.0, True), "WALK": (10, 10.0, True), "RUN": (11, 13.0, True),
}
AR_SOLDIER_ANIMATIONS = {
    **RANGED_ENEMY_ANIMATIONS,
    "RELOAD": (6, AR_SOLDIER_RELOAD_FPS, False),
    "HIT": (5, 12.0, False),
    "KNOCKBACK": (5, 12.0, False),
    "DYING": (7, 10.0, False),
    "DEAD": (7, 10.0, False),
    "CAR_HIT": (7, CAR_HIT_FPS, False),
}
SNIPER_ANIMATIONS = {**RESEARCHER_ANIMATIONS, "RELOAD": (5, 8 / SNIPER_RELOAD_TIME, False)}
SHIELD_SOLDIER_ANIMATIONS = {
    **ENEMY_ANIMATIONS,
    "GUARD": (4, 12.0, False),
    "ATTACK": (5, ENEMY_MELEE_ATTACK_FPS, False),
    "HIT": (6, 12.0, False),
    "KNOCKBACK": (6, 12.0, False),
    "DYING": (7, 10.0, False),
    "DEAD": (7, 10.0, False),
    "CAR_HIT": (7, CAR_HIT_FPS, False),
}
ENEMY02_ANIMATIONS = {
    **ENEMY_ANIMATIONS,
    "HIT": (6, 12.0, False),
    "KNOCKBACK": (6, 12.0, False),
    "DYING": (7, 10.0, False),
    "DEAD": (7, 10.0, False),
    "CAR_HIT": (7, CAR_HIT_FPS, False),
}
