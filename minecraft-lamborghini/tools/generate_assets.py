#!/usr/bin/env python3
"""Generate the Lamborghini Diablo SV model geometry and textures.

Everything this add-on ships as binary/generated data is produced here so the
model can be tweaked in one place and regenerated:

    python3 tools/generate_assets.py

Outputs (all committed to the repo so the pack works without running this):
    addon/resource_packs/lambo_rp/models/entity/diablo_sv.geo.json
    addon/resource_packs/lambo_rp/textures/entity/diablo_sv.png
    addon/resource_packs/lambo_rp/textures/items/nitro_canister.png

The pack icons and the preview renders come from tools/preview_model.py, which
rasterises the geometry this script writes.

The car texture is a 128x128 palette of 16x16 swatches. Every cube face points
at one swatch with a per-face UV, so faces are flat-shaded from the palette
regardless of their size, and the shading (lighter tops, darker undersides) is
baked into the palette rather than into a hand painted skin.
"""

import json
import os
import struct
import zlib

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "addon")
RP = os.path.join(ROOT, "resource_packs", "lambo_rp")

TEX_W = TEX_H = 128
SWATCH = 16  # 8x8 grid of swatches


# --------------------------------------------------------------------------- png

def write_png(path, width, height, pixels):
    """pixels: list of rows, each row a list of (r, g, b, a) tuples."""
    raw = b"".join(
        b"\x00" + bytes(channel for px in row for channel in px) for row in pixels
    )

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as fh:
        fh.write(png)


def rgb(value):
    return ((value >> 16) & 0xFF, (value >> 8) & 0xFF, value & 0xFF)


def shade(color, factor):
    return tuple(max(0, min(255, int(c * factor))) for c in color)


# ----------------------------------------------------------------------- palette
# name -> (column, row, base colour, top-to-bottom gradient strength)
PALETTE = {
    "yellow_top":   (0, 0, 0xFFD21A, 0.06),
    "yellow_side":  (1, 0, 0xEFC000, 0.16),
    "yellow_dark":  (2, 0, 0xC79A00, 0.10),
    "yellow_deep":  (3, 0, 0x8F6E00, 0.06),
    "tire":         (0, 1, 0x141416, 0.18),
    "tire_side":    (1, 1, 0x1C1C20, 0.22),
    "rim":          (2, 1, 0xC6CBD2, 0.28),
    "carbon":       (3, 1, 0x2A2A2D, 0.20),
    "glass":        (0, 2, 0x1B222B, 0.45),
    "glass_side":   (1, 2, 0x151A21, 0.35),
    "glass_top":    (2, 2, 0x232C38, 0.25),
    "grille":       (3, 2, 0x121214, 0.30),
    "headlight":    (0, 3, 0xEAF2FF, 0.22),
    "taillight":    (1, 3, 0xCC1B2E, 0.30),
    "exhaust":      (3, 3, 0x55585C, 0.30),
    "gold":         (0, 4, 0xD8A11A, 0.25),
    "shadow":       (1, 4, 0x0B0B0C, 0.10),
}


def uv_of(name):
    col, row, _, _ = PALETTE[name]
    return [col * SWATCH, row * SWATCH]


def build_car_texture():
    pixels = [[(0, 0, 0, 0)] * TEX_W for _ in range(TEX_H)]
    for _name, (col, row, color, grad) in PALETTE.items():
        base = rgb(color)
        x0, y0 = col * SWATCH, row * SWATCH
        for y in range(SWATCH):
            # vertical gradient: brighter at the top of the swatch, darker at the
            # bottom, which reads as a soft top-down light on the stretched face.
            factor = (1.0 + grad) - (2.0 * grad) * (y / (SWATCH - 1))
            line = shade(base, factor) + (255,)
            for x in range(SWATCH):
                pixels[y0 + y][x0 + x] = line
    return pixels


# ---------------------------------------------------------------------- geometry
# Model space: +Y up, -Z is the front of the car, +X is the driver (left) side.
# 16 units = 1 block. The car is 68 long x 30 wide x 22 tall = 4.25 x 1.9 x 1.4 blocks.

def cube(origin, size, up, down, north, south, east, west, inflate=None):
    """One box with a per-face UV so each face samples a flat palette swatch."""
    faces = {
        "up": up, "down": down,
        "north": north, "south": south,
        "east": east, "west": west,
    }
    box = {
        "origin": list(origin),
        "size": list(size),
        "uv": {
            face: {"uv": uv_of(name), "uv_size": [SWATCH, SWATCH]}
            for face, name in faces.items()
        },
    }
    if inflate:
        box["inflate"] = inflate
    return box


def body_panel(origin, size):
    """Painted bodywork: bright top, mid sides, dark underside."""
    return cube(origin, size,
                up="yellow_top", down="yellow_deep",
                north="yellow_side", south="yellow_dark",
                east="yellow_side", west="yellow_side")


def trim(origin, size, name):
    """A single-material detail part."""
    return cube(origin, size, name, name, name, name, name, name)


def glass_panel(origin, size):
    return cube(origin, size,
                up="glass_top", down="shadow",
                north="glass", south="glass",
                east="glass_side", west="glass_side")


def wheel(name, side, axle_z, width):
    """side: +1 driver side, -1 passenger side."""
    outer = 15 + width          # outermost x face
    x0 = 15 if side > 0 else -outer
    rim_x = outer if side > 0 else -outer - 1
    return {
        "name": name,
        "parent": "body",
        "pivot": [side * (15 + width / 2.0), 7, axle_z],
        "cubes": [
            # tyre
            cube([x0, 0, axle_z - 7], [width, 14, 14],
                 up="tire", down="tire", north="tire", south="tire",
                 east="tire_side", west="tire_side"),
            # dished rim on the outer face, with a darker hub in the middle
            cube([rim_x, 3.5, axle_z - 3.5], [1, 7, 7],
                 up="rim", down="rim", north="rim", south="rim",
                 east="rim", west="rim"),
            cube([rim_x + 0.5, 5.5, axle_z - 1.5], [1, 3, 3],
                 up="carbon", down="carbon", north="carbon", south="carbon",
                 east="carbon", west="carbon"),
        ],
    }


def build_geometry():
    body = []

    # --- front end -------------------------------------------------------
    body.append(trim([-14, 1, -40], [28, 1, 7], "carbon"))        # front splitter
    body.append(body_panel([-15, 3, -38], [30, 4, 4]))            # front bumper
    body.append(trim([-12, 4, -39], [24, 3, 1], "grille"))        # front intake
    body.append(body_panel([-14, 7, -38], [28, 2, 6]))            # nose deck
    body.append(trim([4, 9, -37], [9, 1, 5], "headlight"))        # pop-up light L
    body.append(trim([-13, 9, -37], [9, 1, 5], "headlight"))      # pop-up light R

    # --- main tub --------------------------------------------------------
    body.append(body_panel([-15, 3, -34], [30, 6, 68]))           # sills / floor
    body.append(body_panel([-14, 9, -32], [28, 2, 8]))            # hood
    body.append(body_panel([-14, 9, -24], [28, 4, 54]))           # waistline
    body.append(trim([-2, 11, -30], [4, 1, 1], "gold"))           # bonnet badge
    body.append(trim([15, 5, 0], [1, 5, 12], "grille"))           # side scoop L
    body.append(trim([-16, 5, 0], [1, 5, 12], "grille"))          # side scoop R

    # --- greenhouse ------------------------------------------------------
    body.append(glass_panel([-12, 13, -13], [24, 4, 21]))
    body.append(body_panel([-12, 17, -13], [24, 2, 19]))          # roof
    # pillars overlap the glass by half a unit so there is no z-fighting seam
    body.append(body_panel([11.5, 13, -13], [2.5, 4, 3]))         # A-pillar L
    body.append(body_panel([-14, 13, -13], [2.5, 4, 3]))          # A-pillar R
    body.append(body_panel([11.5, 13, 3], [2.5, 4, 5]))           # C-pillar L
    body.append(body_panel([-14, 13, 3], [2.5, 4, 5]))            # C-pillar R
    body.append(trim([14, 13, -13], [4, 2, 2], "carbon"))         # mirror L
    body.append(trim([-18, 13, -13], [4, 2, 2], "carbon"))        # mirror R

    # --- rear end --------------------------------------------------------
    body.append(body_panel([-13, 13, 8], [26, 2, 16]))            # engine deck
    body.append(trim([-10, 15, 10], [20, 1, 12], "carbon"))       # engine louvres
    body.append(trim([9, 13, 25], [2, 8, 3], "carbon"))           # wing pylon L
    body.append(trim([-11, 13, 25], [2, 8, 3], "carbon"))         # wing pylon R
    body.append(trim([-14, 21, 22], [28, 1, 8], "carbon"))        # wing blade
    body.append(trim([-14, 9, 33], [28, 2, 2], "taillight"))      # tail light bar
    body.append(trim([-13, 4, 33], [26, 4, 2], "carbon"))         # rear valance
    body.append(trim([-13, 2, 30], [26, 2, 6], "carbon"))         # diffuser
    body.append(trim([2, 4, 34], [4, 3, 3], "exhaust"))           # exhaust L
    body.append(trim([-6, 4, 34], [4, 3, 3], "exhaust"))          # exhaust R

    bones = [
        {"name": "body", "pivot": [0, 0, 0], "cubes": body},
        wheel("wheel_front_left", 1, -22, 4),
        wheel("wheel_front_right", -1, -22, 4),
        wheel("wheel_rear_left", 1, 20, 5),
        wheel("wheel_rear_right", -1, 20, 5),
    ]

    return {
        "format_version": "1.16.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.diablo_sv",
                    "texture_width": TEX_W,
                    "texture_height": TEX_H,
                    "visible_bounds_width": 6,
                    "visible_bounds_height": 3,
                    "visible_bounds_offset": [0, 1.2, 0],
                },
                "bones": bones,
            }
        ],
    }


# ------------------------------------------------------------------- item icon

def build_nitro_icon():
    """16x16 nitrous bottle: blue cylinder, grey neck, yellow 'N'."""
    transparent = (0, 0, 0, 0)
    px = [[transparent] * 16 for _ in range(16)]

    def put(x, y, color):
        if 0 <= x < 16 and 0 <= y < 16:
            px[y][x] = color + (255,)

    body_lo, body_hi = 0x1B58C4, 0x3E8BEE
    outline = (0x0A, 0x1E, 0x3C)
    steel, steel_hi = (0x8A, 0x92, 0x9C), (0xC4, 0xCB, 0xD3)
    label = (0xFF, 0xD2, 0x1A)

    # bottle body (x 4..11, y 5..15)
    for y in range(5, 16):
        for x in range(4, 12):
            t = (x - 4) / 7.0
            color = tuple(
                int(a + (b - a) * max(0.0, 1.0 - abs(t - 0.35) * 1.6))
                for a, b in zip(rgb(body_lo), rgb(body_hi))
            )
            put(x, y, color)
    for y in range(5, 16):          # outline
        put(3, y, outline)
        put(12, y, outline)
    for x in range(4, 12):
        put(x, 4, outline)
        put(x, 15, outline)

    # neck + valve
    for y in range(1, 5):
        for x in range(6, 10):
            put(x, y, steel if y > 2 else steel_hi)
    put(5, 2, outline)
    put(10, 2, outline)
    put(10, 1, steel_hi)

    # yellow "N" label
    for y in range(8, 13):
        put(5, y, label)
        put(9, y, label)
    put(6, 9, label)
    put(7, 10, label)
    put(8, 11, label)
    return px


# ------------------------------------------------------------------------ main

def main():
    geo_path = os.path.join(RP, "models", "entity", "diablo_sv.geo.json")
    with open(geo_path, "w") as fh:
        json.dump(build_geometry(), fh, indent=2)
        fh.write("\n")

    write_png(os.path.join(RP, "textures", "entity", "diablo_sv.png"),
              TEX_W, TEX_H, build_car_texture())
    write_png(os.path.join(RP, "textures", "items", "nitro_canister.png"),
              16, 16, build_nitro_icon())

    print("wrote", os.path.relpath(geo_path, os.getcwd()))
    print("wrote the car texture and the item icon")
    print("run tools/preview_model.py to refresh the previews and pack icons")


if __name__ == "__main__":
    main()
