#!/usr/bin/env python3
"""Render a PNG preview of the car model straight from the geometry file.

Orthographic ray/box renderer - no dependencies, no game needed. Handy for
checking a model tweak before loading Minecraft:

    python3 tools/preview_model.py    # docs/preview*.png + both pack_icon.png
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_assets as ga  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GEO = os.path.join(HERE, "..", "addon", "resource_packs", "lambo_rp",
                   "models", "entity", "diablo_sv.geo.json")
OUT = os.path.join(HERE, "..", "docs", "preview.png")

WIDTH, HEIGHT = 720, 420
BG = (0x0E, 0x10, 0x14)
GROUND = (0x1A, 0x1D, 0x22)

# face normal -> how much light it catches
LIGHT = {
    (0, 1, 0): 1.00, (0, -1, 0): 0.42,
    (0, 0, -1): 0.86, (0, 0, 1): 0.66,
    (1, 0, 0): 0.78, (-1, 0, 0): 0.58,
}
FACE_BY_NORMAL = {
    (0, 1, 0): "up", (0, -1, 0): "down",
    (0, 0, -1): "north", (0, 0, 1): "south",
    (1, 0, 0): "east", (-1, 0, 0): "west",
}

UV_TO_COLOR = {
    (col * ga.SWATCH, row * ga.SWATCH): ga.rgb(color)
    for (col, row, color, _grad) in ga.PALETTE.values()
}


def load_boxes():
    data = json.load(open(GEO))
    boxes = []
    for bone in data["minecraft:geometry"][0]["bones"]:
        for c in bone.get("cubes", []):
            o, s = c["origin"], c["size"]
            faces = {
                face: UV_TO_COLOR[tuple(spec["uv"])]
                for face, spec in c["uv"].items()
            }
            boxes.append(((o[0], o[1], o[2]),
                          (o[0] + s[0], o[1] + s[1], o[2] + s[2]),
                          faces))
    return boxes


def normalize(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def render(yaw_deg=35.0, pitch_deg=22.0, span=96.0, bg_fn=None, ground=True,
           width=None, height=None):
    boxes = load_boxes()
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    # camera sits in front-left of the car (-Z is the nose) and looks back at it
    forward = normalize((-math.sin(yaw) * math.cos(pitch),
                         -math.sin(pitch),
                         math.cos(yaw) * math.cos(pitch)))
    right = normalize(cross(forward, (0, 1, 0)))
    up = cross(right, forward)

    target = (0.0, 9.0, -2.0)
    eye = tuple(target[i] - forward[i] * 400 for i in range(3))
    half_w = span
    half_h = span * HEIGHT / WIDTH

    width = width or WIDTH
    height = height or HEIGHT
    half_h = half_w * height / width

    rows = []
    for py in range(height):
        sy = (1 - 2 * (py + 0.5) / height) * half_h
        row = []
        for px in range(width):
            sx = (2 * (px + 0.5) / width - 1) * half_w
            origin = tuple(eye[i] + right[i] * sx + up[i] * sy for i in range(3))
            hit_t, hit_color = None, None

            for lo, hi, faces in boxes:
                t0, t1 = -1e9, 1e9
                normal = None
                ok = True
                for axis in range(3):
                    d = forward[axis]
                    if abs(d) < 1e-9:
                        if origin[axis] < lo[axis] or origin[axis] > hi[axis]:
                            ok = False
                            break
                        continue
                    ta = (lo[axis] - origin[axis]) / d
                    tb = (hi[axis] - origin[axis]) / d
                    sign = -1 if ta < tb else 1
                    if ta > tb:
                        ta, tb = tb, ta
                    if ta > t0:
                        t0 = ta
                        n = [0, 0, 0]
                        n[axis] = sign
                        normal = tuple(n)
                    t1 = min(t1, tb)
                    if t0 > t1:
                        ok = False
                        break
                if ok and t0 > 0 and (hit_t is None or t0 < hit_t):
                    hit_t = t0
                    base = faces[FACE_BY_NORMAL[normal]]
                    k = LIGHT[normal]
                    hit_color = tuple(min(255, int(c * k)) for c in base)

            if hit_color:
                row.append(hit_color + (255,))
                continue
            # ground plane at y = 0 for a bit of context
            if ground and forward[1] < -1e-9:
                tg = (0 - origin[1]) / forward[1]
                gx = origin[0] + forward[0] * tg
                gz = origin[2] + forward[2] * tg
                if tg > 0 and abs(gx) < 70 and abs(gz) < 90:
                    row.append(GROUND + (255,))
                    continue
            row.append(bg_fn(px, py) if bg_fn else BG + (255,))
        rows.append(row)
    return rows


PACK_ICONS = (
    os.path.join(HERE, "..", "addon", "resource_packs", "lambo_rp", "pack_icon.png"),
    os.path.join(HERE, "..", "addon", "behavior_packs", "lambo_bp", "pack_icon.png"),
)


def icon_background(x, y):
    """Diagonal speed stripes behind the car on the 128x128 pack icon."""
    return ((0x24, 0x26, 0x2C, 255) if ((x + y) // 14) % 2 == 0
            else (0x15, 0x16, 0x1A, 255))


def write_pack_icons():
    pixels = render(38.0, 24.0, 39.0, bg_fn=icon_background, ground=False,
                    width=128, height=128)
    for path in PACK_ICONS:
        ga.write_png(path, 128, 128, pixels)
        print("wrote", os.path.relpath(path, os.getcwd()))


VIEWS = {
    "preview": (35.0, 22.0, 96.0),        # three-quarter hero shot
    "preview-side": (90.0, 2.0, 52.0),    # profile, for checking the wedge
}


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    for name, (yaw, pitch, span) in VIEWS.items():
        path = os.path.join(os.path.dirname(OUT), name + ".png")
        ga.write_png(path, WIDTH, HEIGHT, render(yaw, pitch, span))
        print("wrote", os.path.relpath(path, os.getcwd()))
    write_pack_icons()


if __name__ == "__main__":
    main()
