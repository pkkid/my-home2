# Building an asset

Read AGENTS.md first (sections 4, 5, 8, and 12 matter most), then this page. `assets/piano-bench-black/` is a small finished example.

## The files

```text
assets/<id>/asset.json     what it is
assets/<id>/build.py       defines build(), which makes it with code
materials/<id>/            shared materials, see below
build/assets/<id>/         made by the builder: asset.blend, asset.glb, sheet.png. Never commit
```

`pipeline/run.sh asset <id>` builds it, checks it, and writes `build/assets/<id>/sheet.png` with six views. Options:
`--no-photos` for quick checks, `--only-views --view close=0.5,-0.9,0.8>0,0,0.4@30` for a close look
(eye > target @ field of view), `--samples 256` for a cleaner picture. It takes the GPU lock by itself. "0 problems" means only
that the file is sound. Whether it looks real is your job.

## asset.json

| Field | Meaning |
|---|---|
| `id`, `name` | `name` is plain words |
| `size` | Real width (x), depth (y), height (z) in meters, from the layout. The builder checks it to about 1 cm |
| `source` | `build.py`, or `blend` for hand-edited ones |
| `license` | `made for this project`, or the license of what it is made from |
| `budget.triangles` | The most it may use. Spend them on outlines and folds people see, not on flat faces |
| `origin` | `floor` (default): center of the underside at 0,0,0. `wall`: center of the back, which touches the wall at y=0, with the asset in y<0. `ceiling`: where it meets the ceiling, asset below z=0. `custom`: anywhere else, such as a hinge; the builder does not check it |
| `size_tolerance` | Only for soft things |
| `seen`, `estimated` | Video times used, and what is a guess |
| `moving` | `[{ "object", "type": "hinge" or "slide" or "spin", "axis": [x,y,z], "travel": degrees or meters, "default": 0 }]`. The object's own origin is the pivot |
| `seats` | `[{ "position": [x,y,z], "facing": degrees, "eye": 1.1, "stand": [x,y] }]`. Position is on top of the seat, `eye` the eye height above the floor, `facing` 0 looks to the front (-Y), counterclockwise. `"kind": "lie"` for lying |
| `status` | `draft`, then `done` when you would show it to the owner |

The front faces -Y. Meters. Objects are at rest in their starting position.

## Geometry

Helpers that more than one asset uses are in `assets/kit/`, and `bl.common` puts them on the path: `from famkit import *` is enough. `shapes.py` has the parts that most kits share,
`cushionkit.py` cushions and upholstery, `clothkit.py` and `drape.py` cloth, `lampkit.py` lamps, `bathkit.py` baths, `garagekit.py` the garage, `kidkit.py` the kids' rooms, `famkit.py` the craft room, `porchkit.py`
the deck. Never copy a helper from one asset into another: move it there. A name must not exist in `pipeline/` or `rooms/` already.

Use the helpers in `pipeline/bl/common.py` (`from bl.common import *`): `box`, `lathe`, `tube`, `pillow_box`, `cut`, `apply`, `join`,
`smooth`, `harden`, `world_uv`, `apply_transform`, `add`. Anything else in Blender's Python is fine too: subdivision, cloth simulation, sculpt-like
noise, curves. Apply modifiers. The result must not depend on chance, so use fixed seeds.

- Join parts that never move into few objects: a table is one or two objects. Each thing that moves is its own object.
- Custom properties: `role` is `shell` for everything that stays put and is larger than about 0.25 m. Use `dynamic` for small things
  and moving parts, `glass` for clear glass, `mirror` for mirrors, `light` for bulbs (material `bulb-warm`). `add`, `box`, and so on take `role="dynamic"`.
- Lampshades and frosted bowls are `shell`, with a real bulb inside. The light comes from the bulb and passes through the shade.
- Every edge a person can see up close has a bevel. Flat faces stay flat: use `harden`.
- No faces inside each other at the same place (they flicker), no gaps where parts meet, no open backs that a visitor could see. Leave out
  faces that can never be seen, such as the underside of a sofa.
- Texture coordinates: `uv0` counts in repeats of the material's `size_m`, so multiplied by it they are meters. `world_uv(o)` does this by box
  projection. Wood must run along each board and differ from board to board: shift each board's coordinates before joining. Cloth follows the
  cushion. The builder gives coordinates to any object that has none.
- Pictures printed on something use their own coordinates from 0 to 1 and a material with `size_m` set to the printed size.

## Materials

Look in `materials/` first. A `material.json` has `color` (multiplied with the texture), `roughness`, `metallic`, `size_m`, and `files`: `color`, `normal`
(OpenGL style), `roughness`. Also `roughness_range`, `normal_strength`, `sheen` (0 to 1, for velvet and fuzzy cloth) with `sheen_color` and
`sheen_roughness`, `translucency` (0 to 1, thin cloth and shades), and `turn` (texture runs along v instead of u). `kind` can be `standard`, `glass`, `emissive`, or `mirror`.
Name new ones by what they are (`wood-plank-rustic`), so that other rooms can use them. Always fill in `source` and `license`.

- `python3 pipeline/fetch_polyhaven.py material <our-id> <polyhaven-id> 2k` gets a free one (CC0) from Poly Haven. Then
  `uv run -q --with pillow --with numpy pipeline/fetch_polyhaven.py dye <our-id> "#rrggbb"` gives it the right average color.
- ambientCG (CC0) is allowed too. Nothing else without asking.
- 2k at most, 1k is enough for small things. Real surfaces are never one flat color: use a texture, or at least a roughness texture, on anything
  larger than a hand. Colors: white paper is about `#e8e8e4`, black lacquer about `#070708`. Nothing is pure white or pure black.
- Take colors from the video by comparing with white trim in the same frame, over several frames.
- No shadows, highlights, or lighting in a color texture.

## Privacy and brands

No brand names or logos, not even in texture files or their names. No readable names or dates. Never copy a video frame into a tracked file, except a
wall picture cropped to the picture alone. Never write down an address.

## Before you call it done

1. Extract the sharpest frames of the piece from the video (`-map_metadata -1`, into `build/frames/<room>/`), from every angle there is.
2. Put your picture beside the frame, seen from the same side, and write down the differences. Fix them. Do this at least twice.
3. Look at it from close by, as a visitor would who stands beside it: seams, edges, wood direction, thickness of cloth.
4. Ask: would I take this for a photo of a real product? Typical giveaways: cushions like inflated plastic, everything perfectly straight and
   even, textures at the wrong scale, edges too sharp or too round, wood that runs across a board, legs that look stuck on.

## Things that open, run, or light up

The web app reads these from `asset.json`, so they must be right. Names in them are object names of the asset.

- **Opening.** Every door, drawer, or lid that visitors can use (AGENTS.md section 10) is its own object, listed in `moving`, with its origin on the
  real hinge line. Then say what one press does: `"opens": [{ "say": "fridge", "parts": ["door-left"] }]`. Parts in one entry move together. Closed is `default` 0.
  The hinge must allow the full travel without the door cutting through its own frame, a neighbor cabinet, or a wall.
- **Inside.** Anything that opens is fully modeled inside: liner, shelves, racks, door bins, gaskets, screws. An inside light is a bulb with
  `role="light"` and `o["lamp"] = "inside"`. Cabinets and drawers that stay closed in the first version need fronts and gaps, but no inside.
- **Shelves.** For everything that carries other things: `"shelves": [{ "name": "top", "z": 1.2, "min": [x, y], "max": [x, y], "clear": 0.3, "on": "door-left" }]`.
  `z` is the top of the shelf, `clear` the free height over it, `on` the moving part it belongs to, if any.
- **Water.** Faucets, showers, and tubs: `"water": [{ "say": "faucet", "lever": "lever", "from": [x, y, z], "way": [0, 0, -1], "radius": 0.006, "kind": "stream" }]`, or
  `"spray"` for shower heads. `from` is the middle of the outlet. Levers are in `moving`, with the travel from off to on. The basin, tub, and shower pan
  have a real drain. Toilets: `"kind": "flush"`, with lid, seat, and lever in `moving`, and the water in the bowl as its own object `water` (role `glass`).
- **Mirrors** are one flat face with role `mirror` and the material `mirror-silver`, separate from the frame.
- **Lamps.** The bulb has role `light` and the material `bulb-warm`. Shades and frosted glass are `shell` or `glass` around it. The bulb must light the room:
  never enclose it in something opaque. Ceiling lights have the origin where they meet the ceiling, wall lights where they meet the wall. A ceiling fan has all
  turning parts in one object `spin`, see `assets/fan-nickel-5blade/`.
- **Screens** and clock displays are their own object, named `screen` or `display`, uv from 0 to 1.

## Working beside other helpers

- Edit only the assets you were given and new folders in `materials/`. Leave `pipeline/`, `house/`, `docs/`, `web/`, `rooms/`, and `AGENTS.md` alone. If a helper
  function lacks something, write it in your own `build.py` and say so in your report. Look at what other assets already do well (`ls assets`) and import nothing from them.
- Never change or overwrite an existing material. Scripts that make a material must write its whole `material.json`, with every setting it has.
- Memory is tight. Run every Blender job through `pipeline/capped.sh 6 pipeline/run.sh asset <id>`, one at a time. Never open more than a few large pictures at once.
- The GPU is shared. The builder waits for its turn by itself. If a light bake is running, that can take 25 minutes: model, study frames, and use `--no-photos` meanwhile.
- Frames from the videos are private: they stay in `build/frames/<room>/`, are never committed, never sent anywhere, never part of a texture. Holiday decor in them is left out.
- Do not commit or push. Start no subagents. Stop only processes you started. No em dashes. No brand names.
- Triangles, roughly: small things 500 to 3000, furniture 4000 to 15000, things people stare at up to 30000. Plants up to 40000. Reuse mesh data for equal parts.
- **Done** means 0 problems from the builder, compared with the reference at least twice per piece with the differences fixed, and `status` set to `done`.
- Report briefly: size and triangles of each piece, what is estimated, what still differs, new materials, and what is needed to place it.

## Rules for every asset, and the layout file

**Every piece of furniture, fixture, and decoration is its own asset.** Never join
furniture to a room or to other furniture. Things that move separately in real life
are separate assets: a lamp is not part of its table, and pillows are not part of
their sofa.

**Anything that opens is built to open.** Doors, drawers, and lids are separate nodes
with their pivot on the real hinge or track, and the inside is fully modeled: liner,
shelves, racks, door bins, gaskets. Door thickness, edges, hinges, and both faces are
visible, so model them. List each moving part in `asset.json` with its type (hinge or
slide), axis, travel, and default position. Contents such as food and clothes are
separate assets placed by the layout file, attached to the shelf or door that carries
them.

**Placement lives only in the layout file**, never in the asset or the web code:

```json
{ "id": "sofa-1", "asset": "sofa-gray-3seat", "position": [2.4, 5.1, 0.76], "rotation": 90 }
```

Positions are Blender house coordinates in meters and rotation is degrees around the vertical axis. The height is
the underside of the item, also for things that hang. It counts from the main floor indoors, and from the deck or
ground outdoors. `size` is the real size the asset must have. No scaling here: if the size is wrong, fix the asset.
`tilt` leans an item back around its own width and `roll` sideways, like a pillow on a sloped back. `slide` is how far a chair moves out before somebody sits.
Things on a shelf name it in `on`. They must fit inside it and move with it.
`mount` is the exact spot of the asset's origin, for things whose origin is not under their middle.
`inside` lists what stands in a fridge, a rack, or on shelves: `{id, asset, in, shelf, at, rotation}`, with `in` naming the container, whose
`asset.json` says where its `shelves`, `cells`, and `hang` places are. Food on a door shelf moves with the door, and nothing behind a closed door is
drawn unless the door is glass. `take: true` lets a visitor pick it up.
`tend` marks what a chore looks after. A plant with `tend` must have no leaves in the light map; the build stops otherwise. `"free": true` beside `opens` is for
low doors that neither wait for a visitor nor stop one.
`apart: true` keeps an item out of the joined shapes, so that code can take it away or move it. With `"loose": true` beside it, it leaves no baked shadow behind.
In `asset.json`, `"loose": true` marks things a visitor can pick up. They stay out of the light maps and bring their own soft contact shadow, as chairs
that slide do (`contacts.py`, `contacts.ts`). `"unlit": true` on a moving part takes it away while baking, for lids and doors that hide something.

`thin` in `material.json` lets sunlight glow through cloth. Moving parts can also be `unfold` (umbrella cloth and ribs), `loosen` (its strap), and
`stay` (does not move, but can be aimed at).
Never give a counter over a cabinet `"solid": false`: visitors can jump into it. In `covers`, `"fixed": true` is for a curtain that never closes, in the closed-shade light too.
Cloth that opens and closes (`covers` in `asset.json`) has every point twice, open and closed (`pipeline/bl/covers.py`, `covers.ts`). `"window": false` is for
a cover without a window, such as the shower curtain. No daylight depends on it.
`run.sh asset <id> --shut` shows it closed, and `--ajar` shows doors and drawers open. `translucency` and `through` in `material.json` say how much light comes through and in which color.

**`build.py` is the source of truth** so changes can be reviewed and repeated. If the
owner or an agent edits a `.blend` by hand, set `"source": "blend"` in `asset.json`
and never regenerate over it.

Making it look real:

- Match real dimensions within 1 cm where known. Look up the manufacturer's size if a
  product is recognizable.
- Bevel edges. Perfectly sharp edges are the fastest way to look fake.
- Model silhouette and depth (cushion sag, seams, panel depth). Use normal maps
  only for fine detail.
- Use PBR metallic-roughness materials with true-to-life base colors and roughness
  variation. No baked shadows or highlights in base color.
- Keep texel density consistent: about 512 px/m for general surfaces, 1024 px/m for
  things seen up close.
- Avoid visible tiling on large floors, walls, siding, and lawn. The lawn map covers `LAWN` in `rooms/outside/room.py`: enlarge it and the outdoor
  probes together with the limits of the yard. On open ground, `untile` in `material.json` (the size of a patch in meters)
  mixes shifted copies of the texture.
- Before changing an asset, look for every room that uses it: `grep -rl <asset-id> house/layout`. If only one of them should change, make a new asset (the half bath once got the long vanity of the hall bath).
- Reuse shared materials. The same oak floor must look the same in every room.
- Provide a lightmap UV set with no overlaps, and LODs for heavy assets.

Third-party models and textures are allowed only as CC0 or with a license that
permits public web use, such as Poly Haven and ambientCG. Record source and license
in `asset.json`. They must match the real item, not merely fill its spot.

Paid AI generation needs the owner's approval and a spending limit first.

**An asset is done when** it has correct size and origin, clean UVs, materials checked
under neutral light, a turntable render compared with reference frames, a GLB that
loads in Three.js without warnings, and a complete `asset.json`.
