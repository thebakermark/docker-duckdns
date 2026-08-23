# Yellow '98 Lamborghini — Minecraft Bedrock Add-On

A drivable 1998 Lamborghini Diablo SV for **Minecraft: Bedrock Edition**, in the
colour it should be: Giallo yellow. Two seats, spinning wheels, a rear wing, a
nitro boost, and iron-ingot bodywork repair.

![Three-quarter view of the model](docs/preview.png)

![Side profile](docs/preview-side.png)

*(Renders — and the pack icons — come from `tools/preview_model.py`, which
rasterises the actual geometry file, so they can't go stale.)*

## What's in it

| | |
|---|---|
| **Entity** | `lambo:diablo_sv` — 80 HP, 2 seats, drives on land, floats rather than sinking |
| **Item** | `lambo:nitro_canister` — 8 uses of boost |
| **Spawn egg** | `lambo:diablo_sv_spawn_egg` — craftable, or from the creative menu |
| **Model** | 40 boxes, 4.25 × 1.9 × 1.4 blocks, per-face UVs onto a palette texture |
| **Animation** | Wheels spin with distance travelled; body squats/pitches and idles with a faint engine shake |

## Install

**Easiest — the packaged add-on**

1. Build it: `./tools/build_mcaddon.sh` → `dist/YellowLamborghini1998.mcaddon`.
2. Open it with Minecraft (double-click on Windows/Android/iOS, or *Share → Minecraft*).
   Both packs import together.
3. In your world: **Settings → Resource Packs** and **Behaviour Packs** → activate
   *Yellow '98 Lamborghini*. Activating the behaviour pack pulls the resource pack
   in automatically — it's listed as a dependency.

**Manual — for a dedicated / Bedrock server**

Copy the two pack folders into the world:

```
worlds/<world>/behavior_packs/lambo_bp/     <- addon/behavior_packs/lambo_bp
worlds/<world>/resource_packs/lambo_rp/     <- addon/resource_packs/lambo_rp
```

then add their UUID + version to the world's `world_behavior_packs.json` and
`world_resource_packs.json`.

No experimental toggles are required. Minimum game version: **1.21.0**.

## Driving it

| Action | How |
|---|---|
| Get the car | Craft the spawn egg (below), or `/summon lambo:diablo_sv` |
| Get in | Tap / right-click the car — seat 0 drives, seat 1 rides along |
| Steer | Normal movement controls; you steer where you look |
| Boost | Hold a **Nitro Canister** and use it while driving — 2.35× speed for 4s |
| Get out | Sneak |
| Repair | Right-click with an iron ingot (+10 HP) or an iron block (full) |
| Name it | Name tag, like any other entity |

Top speed is `0.38` movement × `1.45` mount multiplier, roughly three times
sprint speed, and about seven times that on nitro. To make it tamer or wilder,
edit `minecraft:movement` and `minecraft:boostable` in
`addon/behavior_packs/lambo_bp/entities/diablo_sv.json`.

It has no fall, drowning or suffocation damage, ignores knockback, can't be
pushed, and is persistent, so it won't despawn while you're away. Destroying it
drops iron, redstone and coal (occasionally a diamond).

## Crafting

**The car** (crafting table) — yields one spawn egg:

```
yellow concrete | glass          | yellow concrete
iron block      | diamond block  | iron block
coal block      | redstone block | coal block
```

**Nitro Canister** (crafting table):

```
     | redstone     |
blaze powder | glass bottle | blaze powder
     | iron ingot   |
```

## Repo layout

```
addon/
  behavior_packs/lambo_bp/    entity, item, recipes, loot table, texts
  resource_packs/lambo_rp/    client entity, geometry, animation, textures, sounds
tools/
  generate_assets.py          builds the geometry, car texture and item icon
  preview_model.py            renders docs/preview*.png and both pack icons
  validate_addon.py           pre-flight checks on the two packs
  build_mcaddon.sh            validates, then zips dist/*.mcaddon
docs/                         generated preview renders
```

## Working on the model

The geometry and textures are generated, not hand-edited — change
`tools/generate_assets.py` and re-run it:

```bash
python3 tools/generate_assets.py     # geometry + textures
python3 tools/preview_model.py       # preview renders + pack icons
python3 tools/validate_addon.py      # cross-reference the packs
./tools/build_mcaddon.sh             # validate + package
```

Everything is stdlib Python 3 — the PNG writer and the preview renderer are in
the repo, so there is nothing to install.

Two conventions worth knowing before you move boxes around:

- **Model space**: `-Z` is the nose, `+X` is the driver's side, `+Y` is up, and
  16 units = 1 block. Wheel bones (`wheel_front_left`, …) pivot on their axle so
  the spin animation works.
- **Texture**: `textures/entity/diablo_sv.png` is a 128×128 grid of 16×16 flat
  swatches. Cubes use per-face UVs pointing at a swatch with a `uv_size` of
  16×16, so a face is flat-shaded whatever its size — pick a swatch per face
  (`yellow_top`, `glass`, `carbon`, …) instead of unwrapping a skin. The
  top-lit look comes from a gradient baked into each swatch.

`validate_addon.py` will catch a UV that leaves the texture, an animation
pointed at a bone that no longer exists, a texture that isn't shipped, a
render controller that isn't defined, and duplicate manifest UUIDs.

## Notes and caveats

- Bedrock has no real vehicle physics: this is a rideable mob wearing a car
  model. It walks up half-blocks, follows terrain, and can be hurt.
- The engine note is vanilla `sounds/minecart/base` pitched down, so no audio
  files ship with the pack.
- Spawn-egg crafting is unusual; if your game version rejects the recipe, the
  egg is still in the creative inventory and `/summon` always works.
- Unofficial fan work. Not affiliated with, endorsed by, or licensed by
  Automobili Lamborghini S.p.A. or Mojang.
