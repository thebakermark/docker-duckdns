#!/usr/bin/env python3
"""Sanity-check the add-on before packaging.

Catches the mistakes that only show up as a silent "pack didn't load" in game:
malformed JSON, duplicate/missing UUIDs, a behaviour pack pointing at a
resource pack that isn't there, textures referenced but not shipped, and
geometry UVs that fall outside the texture.
"""

import json
import os
import struct
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "addon")
BP = os.path.join(ROOT, "behavior_packs", "lambo_bp")
RP = os.path.join(ROOT, "resource_packs", "lambo_rp")

errors = []
checked = 0


def fail(msg):
    errors.append(msg)


def load(path):
    global checked
    try:
        with open(path) as fh:
            data = json.load(fh)
        checked += 1
        return data
    except (OSError, ValueError) as exc:
        fail(f"{os.path.relpath(path, ROOT)}: {exc}")
        return None


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    return struct.unpack(">II", head[16:24])


def main():
    # every json file parses
    packs = []
    for pack in (BP, RP):
        for dirpath, _dirs, files in os.walk(pack):
            for name in files:
                if name.endswith(".json"):
                    packs.append(os.path.join(dirpath, name))
    for path in sorted(packs):
        load(path)

    bp_manifest = load(os.path.join(BP, "manifest.json"))
    rp_manifest = load(os.path.join(RP, "manifest.json"))
    if not bp_manifest or not rp_manifest:
        return report()

    uuids = [bp_manifest["header"]["uuid"], rp_manifest["header"]["uuid"]]
    uuids += [m["uuid"] for m in bp_manifest["modules"] + rp_manifest["modules"]]
    if len(set(uuids)) != len(uuids):
        fail("duplicate UUIDs across manifests - each pack and module needs its own")

    deps = [d["uuid"] for d in bp_manifest.get("dependencies", [])]
    if rp_manifest["header"]["uuid"] not in deps:
        fail("behaviour pack does not depend on the resource pack UUID")

    for pack in (BP, RP):
        icon = os.path.join(pack, "pack_icon.png")
        if not os.path.exists(icon):
            fail(f"{os.path.relpath(pack, ROOT)}: missing pack_icon.png")

    # client entity -> geometry / texture / render controller all resolve
    client = load(os.path.join(RP, "entity", "diablo_sv.entity.json"))
    geo_file = os.path.join(RP, "models", "entity", "diablo_sv.geo.json")
    geo = load(geo_file)
    if client and geo:
        desc = client["minecraft:client_entity"]["description"]
        wanted_geo = desc["geometry"]["default"]
        have = {g["description"]["identifier"] for g in geo["minecraft:geometry"]}
        if wanted_geo not in have:
            fail(f"client entity wants {wanted_geo}, geometry file has {sorted(have)}")

        for tex in desc["textures"].values():
            path = os.path.join(RP, tex + ".png")
            if not os.path.exists(path):
                fail(f"missing texture {tex}.png")

        controllers = load(os.path.join(
            RP, "render_controllers", "diablo_sv.render_controllers.json"))
        if controllers:
            defined = set(controllers["render_controllers"])
            for rc in desc["render_controllers"]:
                if rc not in defined:
                    fail(f"render controller {rc} is referenced but not defined")

        anims = load(os.path.join(RP, "animations", "diablo_sv.animation.json"))
        if anims:
            defined = set(anims["animations"])
            bones = {b["name"] for b in geo["minecraft:geometry"][0]["bones"]}
            for short, full in desc["animations"].items():
                if full not in defined:
                    fail(f"animation {short} -> {full} is not defined")
            for anim in anims["animations"].values():
                for bone in anim.get("bones", {}):
                    if bone not in bones:
                        fail(f"animation targets unknown bone '{bone}'")

    # geometry UVs stay inside the texture
    if geo:
        for g in geo["minecraft:geometry"]:
            tw = g["description"]["texture_width"]
            th = g["description"]["texture_height"]
            for bone in g["bones"]:
                for cube in bone.get("cubes", []):
                    uv = cube["uv"]
                    if not isinstance(uv, dict):
                        continue
                    for face, spec in uv.items():
                        (u, v), (du, dv) = spec["uv"], spec["uv_size"]
                        if u < 0 or v < 0 or u + du > tw or v + dv > th:
                            fail(f"{bone['name']} {face} UV {u},{v} leaves the "
                                 f"{tw}x{th} texture")

    # item icon is registered in the atlas and exists on disk
    atlas = load(os.path.join(RP, "textures", "item_texture.json"))
    item = load(os.path.join(BP, "items", "nitro_canister.json"))
    if atlas and item:
        icon = item["minecraft:item"]["components"]["minecraft:icon"]
        if isinstance(icon, dict):
            icon = icon.get("textures", {}).get("default")
        if icon not in atlas["texture_data"]:
            fail(f"item icon '{icon}' is not in item_texture.json")
        else:
            rel = atlas["texture_data"][icon]["textures"]
            if not os.path.exists(os.path.join(RP, rel + ".png")):
                fail(f"item icon file {rel}.png is missing")

    # png files are real pngs with sane dimensions
    for pack in (BP, RP):
        for dirpath, _dirs, files in os.walk(pack):
            for name in files:
                if not name.endswith(".png"):
                    continue
                path = os.path.join(dirpath, name)
                try:
                    w, h = png_size(path)
                except (OSError, ValueError) as exc:
                    fail(f"{os.path.relpath(path, ROOT)}: {exc}")
                    continue
                if name == "pack_icon.png" and (w, h) != (128, 128):
                    fail(f"{os.path.relpath(path, ROOT)}: pack icons should be 128x128")

    return report()


def report():
    if errors:
        print(f"validation FAILED ({len(errors)} problem(s)):")
        for e in errors:
            print("  -", e)
        return 1
    print(f"validation ok - {checked} json files, packs cross-reference cleanly")
    return 0


if __name__ == "__main__":
    sys.exit(main())
