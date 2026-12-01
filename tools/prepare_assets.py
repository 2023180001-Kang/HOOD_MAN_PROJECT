"""Generate clip metadata from the original transparent PNGs (development only)."""

import json
from pathlib import Path
import sys

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from tools.prepare_boss_rifle_fire import prepare as prepare_boss_rifle_fire


SHEETS = {
    config.PLAYER_IMAGE: 6,
    config.PLAYER_PISTOL_IMAGE: 12,
    config.PLAYER_RIFLE_IMAGE: 12,
    config.PLAYER_BOSS_RIFLE_IMAGE: 14,
    config.PLAYER_BOSS_RIFLE_FIRE_IMAGE: 4 * len(config.BOSS_RIFLE_RECOIL_STEPS),
    config.PLAYER_STEEL_CLUB_IMAGE: 8,
    config.PLAYER_SWORD_IMAGE: 10,
    config.PLAYER_SHIELD_IMAGE: 10,
    config.PLAYER_AXE_IMAGE: 8,
    config.PLAYER_HAMMER_IMAGE: 8,
    config.ENEMY_IMAGE: 6,
    config.AXE_ENEMY_IMAGE: 7,
    config.HAMMER_ENEMY_IMAGE: 7,
    config.GIANT_ENEMY_IMAGE: 5,
    config.AXE_ENEMY_UNARMED_IMAGE: 7,
    config.RESEARCHER_IMAGE: 11,
    config.SHIELD_SOLDIER_IMAGE: 7,
    config.RESEARCHER_BULLET_IMAGE: 1,
    config.ENEMY02_IMAGE: 7,
    config.SWORD_ENEMY_IMAGE: 7,
    config.COMBAT_IMAGE: 4,
    config.STRONG_ATTACK_IMAGE: 3,
    config.STRONG_HIT_IMAGE: 5,
    # Keep legacy vehicle clips reproducible without preloading their textures.
    **dict.fromkeys(config.ARCHIVED_CAR_HIT_IMAGES, 1),
    **{name: config.WEAPON_SHEET_ROWS[kind] for kind, name in config.WEAPON_POSE_IMAGES.items()},
    config.AR_SOLDIER_IMAGE: 7,
    config.RIFLE_BULLET_IMAGE: 1,
    config.SNIPER_IMAGE: 7,
    config.FINAL_BOSS_IMAGE: 12,
}
AIRBORNE_WEAPON_ROWS = {config.WEAPON_POSE_IMAGES[kind]: row
                        for kind, row in config.WEAPON_AIRBORNE_ROWS.items()}
CELL_SIZES = {config.ENEMY02_IMAGE: 384, config.GIANT_ENEMY_IMAGE: 405}


def main():
    prepare_boss_rifle_fire()
    metadata = {}
    for name, row_count in SHEETS.items():
        with Image.open(ROOT / name) as image:
            cell_size = CELL_SIZES.get(name, 256)
            expected_size = (config.PLAYER_BOSS_RIFLE_SHEET_SIZE if name == config.PLAYER_BOSS_RIFLE_IMAGE
                             else (8 * cell_size, row_count * cell_size))
            if name == config.PLAYER_BOSS_RIFLE_FIRE_IMAGE:
                expected_size = config.PLAYER_BOSS_RIFLE_SHEET_SIZE[0], row_count * config.BOSS_RIFLE_FIRE_CELL_HEIGHT
            if image.size != expected_size:
                raise ValueError(f"Unexpected sprite grid: {name} {image.size}")
            # Round each grid edge separately so a resized sheet keeps its full last cell.
            columns = [round(col * image.width / 8) for col in range(9)]
            row_edges = [round(row * image.height / row_count) for row in range(row_count + 1)]
            rows = []
            for row, (row_top, row_bottom) in enumerate(zip(row_edges, row_edges[1:])):
                frames = []
                bounds = [image.crop((x0, row_top, x1, row_bottom)).getbbox()
                          for x0, x1 in zip(columns, columns[1:])]
                # Each sword-enemy row starts with grounded feet. Sparks and
                # the fallen blade can extend below them in later frames.
                ground_anchor = (bounds[0][3] if name == config.SWORD_ENEMY_IMAGE
                                 else max(box[3] for box in bounds))
                for col, (left, top, right, bottom) in enumerate(bounds):
                    # Use the same horizontal sampling grid for the body throughout
                    # recoil, even when the muzzle flash widens the visible pixels.
                    if (name == config.PLAYER_BOSS_RIFLE_FIRE_IMAGE
                            or (name == config.PLAYER_BOSS_RIFLE_IMAGE and row < 4)):
                        left, right = 0, columns[col + 1] - columns[col]
                    frame = {
                        "clip": [columns[col] + left, image.height - row_top - bottom,
                                 right - left, bottom - top],
                        "offset_x": columns[col] + (left + right) / 2 - (col + 0.5) * image.width / 8,
                    }
                    if name == config.PLAYER_BOSS_RIFLE_FIRE_IMAGE:
                        steps = config.BOSS_RIFLE_BODY_RECOIL_STEPS
                        frame["offset_x"] -= steps[row % len(steps)]
                    if ((name in (config.ENEMY02_IMAGE, config.SWORD_ENEMY_IMAGE) and row == 4)
                            or row + 1 == AIRBORNE_WEAPON_ROWS.get(name)):
                        # The leap controller supplies the lift. Only pixels
                        # below the feet need a drawing offset on landing.
                        frame["jump_height"] = max(0, ground_anchor - bottom)
                        if bottom > ground_anchor:
                            frame["offset_y"] = ground_anchor - bottom
                    elif (name in (config.ENEMY02_IMAGE, config.SWORD_ENEMY_IMAGE,
                                   config.STRONG_ATTACK_IMAGE, config.STRONG_HIT_IMAGE,
                                   config.PLAYER_CAR_HIT_IMAGE, config.ENEMY_CAR_HIT_IMAGE)
                          or (name == config.PLAYER_SWORD_IMAGE and row + 1 in config.SWORD_PARRY_MOVING_ROWS.values())):
                        # Keep the source lift of the feet when cropping each frame.
                        frame["offset_y"] = ground_anchor - bottom
                    frames.append(frame)
                rows.append(frames)
            metadata[name] = rows
    destination = ROOT / "assets"
    destination.mkdir(exist_ok=True)
    (destination / "frames.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Prepared sprite clips: {len(SHEETS)} sheets, {sum(SHEETS.values()) * 8} frames; "
          "source PNGs unchanged.")


if __name__ == "__main__":
    main()
