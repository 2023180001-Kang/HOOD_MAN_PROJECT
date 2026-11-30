"""Build weapon-only recoil poses from the supplied rifle sheet (development only)."""

from math import atan, cos, sin

from PIL import Image, ImageChops, ImageDraw

import config


# Rifle outline on the first idle pose, relative to its muzzle. The notches
# below the receiver leave the trigger hand and support hand on the body.
RIFLE_OUTLINE = (
    (-65, 0), (-51, 2), (-51, -4), (-25, -6), (-21, -5), (-20, -2),
    (-8, -3), (-7, -6), (2, -6), (2, 6), (-7, 6), (-8, 3),
    (-21, 4), (-27, 6), (-27, 17), (-38, 18), (-40, 12), (-40, 8),
    (-48, 8), (-52, 10), (-65, 10),
)


def source_tile(sheet, row, col):
    return sheet.crop((round(col * sheet.width / 8), round(row * sheet.height / 14),
                       round((col + 1) * sheet.width / 8), round((row + 1) * sheet.height / 14)))


def barrel_center(alpha, x, near_y):
    ys = [y for y in range(near_y - 8, near_y + 9) if alpha.getpixel((x, y)) > 128]
    return (ys[0] + ys[-1]) / 2


def rifle_layers(pose, muzzle):
    x, y = muzzle
    alpha = pose.getchannel("A")
    slope = (barrel_center(alpha, x - 4, y) - barrel_center(alpha, x - 15, y)) / 11
    angle = atan(slope) - atan(-0.08)  # The reference pose already tilts up slightly.
    corners = [(round(x + dx * cos(angle) - dy * sin(angle)),
                round(y + dx * sin(angle) + dy * cos(angle))) for dx, dy in RIFLE_OUTLINE]
    mask = Image.new("L", pose.size)
    outline = ImageDraw.Draw(mask)
    outline.polygon(corners, fill=255)
    outline.rectangle((x - 13, y - 9, x + 3, y + 9), fill=255)
    # Keep the painted fingers in front of the gun, including their dark outline.
    skin = Image.new("L", pose.size)
    fingers = ImageDraw.Draw(skin)
    for px in range(x - 55, x - 14):
        for py in range(y - 8, y + 24):
            red, _, blue, opacity = pose.getpixel((px, py))
            if opacity > 128 and red > 145 and red - blue > 40:
                fingers.ellipse((px - 1, py - 1, px + 1, py + 1), fill=255)
    # Fill the metal hidden by the fingers from the adjacent barrel pixels,
    # so moving the rifle backwards does not duplicate the painted hands.
    metal = pose.copy()
    for py in range(y - 8, y + 24):
        for px in range(x - 56, x - 13):
            if skin.getpixel((px, py)):
                sample = px + 1
                while skin.getpixel((sample, py)):
                    sample += 1
                metal.putpixel((px, py), pose.getpixel((sample, py)))
    return metal, ImageChops.subtract(mask, skin)


def recoil_pose(pose, metal, mask, shift):
    if not shift:
        return pose
    return Image.composite(ImageChops.offset(metal, -shift, 0), pose, mask)


def prepare():
    steps = config.BOSS_RIFLE_RECOIL_STEPS
    height = config.BOSS_RIFLE_FIRE_CELL_HEIGHT
    with Image.open(config.ROOT / config.PLAYER_BOSS_RIFLE_IMAGE) as sheet:
        atlas = Image.new("RGBA", (sheet.width, 4 * len(steps) * height))
        shot = source_tile(sheet, 4, 1)
        shot = shot.crop(shot.getbbox())
        flash = shot.crop((87, 50, shot.width, 61))
        for y in range(flash.height):
            for x in range(flash.width):
                r, _, b, _ = flash.getpixel((x, y))
                if r - b < 40:
                    flash.putpixel((x, y), (0, 0, 0, 0))
        muzzles = config.PLAYER_RIFLES["boss_rifle"].muzzle_offsets
        for gait, offsets in muzzles.items():
            row = config.PLAYER_ANIMATIONS[gait][0] - 1
            for col, (forward, up) in enumerate(offsets):
                tile = source_tile(sheet, row, col)
                feet = tile.getbbox()[3]
                muzzle = (round(tile.width / 2 + forward) - 1, feet - up)
                metal, mask = rifle_layers(tile, muzzle)
                for phase, shift in enumerate(steps):
                    pose = recoil_pose(tile, metal, mask, shift)
                    if phase == len(steps) - 1:
                        pose.alpha_composite(flash, (muzzle[0] + 1 - shift, muzzle[1] - flash.height // 2))
                    baseline = (row * len(steps) + phase + 1) * height
                    box = pose.getbbox()
                    atlas.paste(pose.crop(box), (round(col * sheet.width / 8) + box[0],
                                                 baseline - feet + box[1]))
        atlas.save(config.ROOT / config.PLAYER_BOSS_RIFLE_FIRE_IMAGE)
