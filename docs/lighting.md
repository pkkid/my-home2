# Lighting, baking, and mirrors

Read this before changing lamps, materials, baking, moving furniture, or mirrors.

Realism on the web comes mostly from **lighting path traced offline in Blender Cycles**.
Live effects add what a bake cannot: things that move, open, or reflect.

## Light in layers

Light adds up, so each source is baked alone and the browser adds together the ones that
are on. Turning off a lamp removes its layer, and the result is as accurate as the bake.

- **Daylight layers:** one each for `early` (golden light just after sunrise), `day` (about 2 pm), and `night` (moon and
  sky glow), chosen by the owner. A clear mid-May day in all three. The two older scenes, `living` and `calibration`, still have the first four.
- **Lamp layers:** one for each group of lights that switches together, baked at full
  brightness in neutral white. Color and dimming are applied live.
- A layer covers every room its light reaches. Light through a doorway fades as that door
  closes. Do not bake combinations of lights.
- `day-<time>+shades-<room>` is the light with all covers of a room closed, for early and day only. It fades in by the covered window area. At
  night, or until it has loaded, `covers` in `rooms/house/scene.json` says how much light is left (`left`), and `pack.py` measures it. A curtain
  gets no light from behind where a shade hangs. Covers count per window: a curtain in front of a closed blackout shade changes nothing.
- Light with closed shades or an open outside door is packed as its change to the usual light (`change.py`). After changing `Smoother`, delete `build/pack/house/*.light`.
- Direct sun is live, with four layered shadow maps of our own (`shadows.ts`), so leaf shadows
  and doors move correctly and soften with distance like real ones. The bake holds only the sky
  and the sun's bounced light, so nothing is counted twice.
- Changing the time of day cross-fades the layers while the live sun moves, over about 3
  seconds. The light falls by the same factor in every moment and the exposure follows it (`mix()` in `lighting.ts`).
- Take the sun direction from the house's real orientation. The videos suggest the front
  faces roughly north, within 20 degrees. Use a rounded, generic northern latitude, never the
  real coordinates.
- Load only the layers in use first, then the rest in the background. A switch must respond
  at once, so a room's lamp layers load before the visitor can reach its switch.

**Live effects on top**

- No live bounce light. Phase 0 showed the layers are closer to a path trace.
- Polished surfaces show screen-space reflections of the last frame (`gloss.ts`) where they find something, and the room's reflection
  probe elsewhere. A material asks for them with `"screen_reflections": true`. They swap light, never add it, and a dull floor never shows a window as a bright shard, which looked like white splotches (owner). Off on phones.
- `"shine": 0.4` in a `material.json` weakens what a surface mirrors. The brown wood floors need it: without it the window beside the primary bed covers the floor in pale green, with a jagged edge where the
  bed hides it. Path traced it is a soft gray sheen.
- Each time of day has a set exposure and white balance in the scene config, for indoors. `daylight_color` is how much of the color cast of
  daylight indoors is kept, because the full green of the trees looks wrong on gray fabric. That is for the living room. `daylight_color_out` does the same
  for outdoors. Each other room starts from its
  own light: `exposureAt` in `lighting.ts` goes most of the way from the living room's brightness (`level` in the scene config) to the room's. Around that, the
  picture adapts gently to bright and dim corners, like an eye (`pupil.ts`). Comparison pictures switch the adapting off.
- **Quality: Best, Balanced, Fast** (owner), one row on the first screen and no settings menu. Balanced is the default (owner), Fast on weak graphics cards. `quality.ts` remembers a choice, and says what each
  level leaves out. Changing it starts the page again where the visitor was. If a walk stays slow, the page suggests the next lower level. All levels have switches and all three times of day.
- Optional, after launch quality is reached: a photo mode that path traces the view while
  the visitor stands still.

## Baking rules

- Rooms are baked with **the walls as lamps** (`pipeline/bl/walls.py`): first the light on all surfaces is measured roughly, then every wall gives off that light while the finer round
  runs. `soft.py` makes the light maps from points and texels. Raise `METHOD` in `walls.py` after changing either. The yard still uses the loop in `bake.py`. Light maps are finished in
  batches, and an interrupted bake repeats only the last one with `--resume`. `RAW=1` keeps the texels as `.fine`, to try changes to `soft.py` without a new bake.
- The room shell and large furniture use HDR lightmaps. Small and moving objects use light
  probes. Both are layered as above.
- Rooms are baked without the doors that start open. `doorshade.ts` adds their shadow live. Outlets, switch plates, and other flat things on walls (`FLAT` in
  `house.py`) take their light from probes and bring a contact shadow.
- Bake **lighting only**, without surface color, so textures stay sharp and reusable.
- Each room has a reflection probe for general shine on floors, metal, and glass. Refresh it
  when a light, a door, or the time of day changes.
  Outdoors has four spots (`eyes` in `rooms/outside/room.py`) and uses the one nearest to the visitor, so front windows mirror the street.
- **Every mirror is a working mirror** with a true live reflection that shows open
  doors and moved objects correctly. See "Mirrors" below.
- Use the AgX view transform with the "Medium High Contrast" look in both. The browser reads a
  table exported from Blender, not Three.js's own version. One light unit is 13,500 lux.
- Light maps ship in our own format (`lightcodec`): about 1.4 MB for a time of day in the test
  room, with no error a visitor could see.
- Before baking real rooms, build a calibration room with gray, white, and chrome
  test objects and get the browser to match the Cycles render. This settles lightmap
  scale, color space, and exposure once.

Learned in phase 0, so the house avoids it:

- Split any piece that runs from outdoors to indoors, such as a door frame, where the two meet.
  Outdoors is a hundred times brighter and bleeds through the light map.
- The solid house is hollow, and its foundation ends at the lawn. `lid()` in `pipeline/bl/whole.py` puts a black tray around the basement, or light from under the lawn comes up inside the
  walls and glows along the edges of dark rooms. The browser never gets it.
- `seal()` in `pipeline/bl/house.py` gives every edge of a wall the points of its neighbors. Without it the sky shines through the corners as a dotted line.
- Built-in pieces (tubs, counters, trim over tile) end 3 to 4 mm before the wall, never on it or in it. Where they touch, the wall catches light from a bright room behind it, a glowing line
  along the edge (hall bath, 2026-12-31).
- Give exterior doors black weatherstripping. Without it, light shows in the gap.
- Give beveled boxes `harden()` normals (`box()` does). Plain smooth shading bends light across flat
  faces, and doors look curved.
- Light maps are too coarse for thin overlaps like siding. Those get their shadow line from
  `laps` in `material.json`.
- `FRESH=half-bath pipeline/run.sh room laundry` lays a light map out anew when its old layout is bad. Then bake it again.
- `pack.py` refuses light baked for an earlier build, because it lands on the wrong surfaces. Every build counts as new, so do not build
  again between a bake and its pack.
- Light beside an edge is averaged along it before denoising and put back afterwards (`beside.py`, and `refill()` and `clear()` in `bake.py`), or corners
  and trims get dirty blotches. Raise `METHOD` in `bake.py` (and in `walls.py`) after changing any of it.
- `courses` in a roof's `material.json` fades its rows when they get thinner than a few pixels.
- Parts finer than a light map texel (ribs, sewn edges) get `role: dynamic`, or are laid out as one flat piece with `unroll()`.
- Probes inside closed cabinets and fridges are black and darken what stands nearby. `shut_in()` in `bake.py` leaves them out.
- Clear stained glass (`milky` under 0.3) multiplies the picture behind it (`through()` in `edges.ts`).
- Light probes never go lower than real light can (`possible()` in `bake.py`).
- Bake without normal maps. They turn into blotches in the light map.
- Metal takes its light from probes, never from a light map (`materials.ts` does this). A light map holds diffuse light only, so metal in one turns black.
- Reflections are scaled by the light that really arrives from that side (`reflect()` in `materials.ts`). Without that, floor behind a sofa mirrors
  the bright window through the sofa and looks bleached.
- Two texture slots in one material must not start with the same texture. Three.js merges them, and later changes to one are lost.
- The path-traced picture is the judge. Fix the cause of a difference, not its look. Crinkled patterns in a reference with few samples come from its denoiser: use 2048.

**Moving furniture** (owner: this must be quick)

- In the dev server, B turns the furniture mode on and off. It is off by default. Click a piece to pick it up and click again to put it down, turn it with
  the wheel, nudge it by 1 cm with the arrow keys (1 mm with Shift), Ctrl+Z takes the last move back. R or the wheel turns, Shift makes the mouse finer. Playing never changes the layout. What stands on a piece goes along. Built-in things and everything outdoors stay.
- Every move is written into `house/layout/` or `house/lights.json` at once, and the light of the room is baked again while the owner looks on:
  `pipeline/bl/live.py` bakes it roughly before and after the move, and adds only the difference to the good light. The lights that are on come first.
- After editing a layout by hand, `run.sh quick <chunk>` does the same for all lights of that room.
- Quick light is close, not perfect, and it covers only the room the furniture is in. Before publishing: `run.sh room <chunk>` takes the new places and the quick light over
  and marks the rest as old, `run.sh whole`, `run.sh house bake --rooms <chunk> --resume` bakes only what is marked, and then pack. Do it once for many moves.
- For this, every point of a joined shape knows its piece (`_PIECE`, see `tidy()` in `pipeline/bl/house.py`). `squeeze.mjs` keeps that out of what visitors load
  and writes it to `pieces.json`.

**Things that open** cannot rely on one bake:

- Bake rooms with everything in its starting position. Moving parts use light probes,
  not lightmaps, so they look right at any angle.
- Bake closet, pantry, fridge, and oven interiors separately, lit as if open. The doors of closets are taken away for it (`into`, `arrange()` in `bake.py`). So
  the walls, floor, and ceiling of a closet belong into the light map of the insides (`<chunk>-in`), never into that of the room, or they are black.
- What stands in a closed cabinet or fridge is hidden. Closets are not: their doors and floors would go, too (they did, 2026-12-31). The engine skips
  them anyway behind a shut door. In a shut closet, `through()` in `lighting.ts` takes the daylight away and keeps its own lamp on.
- The fridge and oven have an interior light that comes on with the door.
- Opening an exterior door lets daylight in. Bake that as an extra daylight layer for the
  foyer, for each time of day, and fade it in as the front door swings. Do the same for
  another door only if the difference is obvious.
- Parts that follow a track get their path from `sectional.py`. Light that a lamp throws out through a garage door is a layer of its own
  (`spills`). `by`, `seconds`, and `returns` on an opening name its buttons, its time, and that it goes back up. `motor.ts` runs the motors.
- Moving parts need a soft contact shadow so they do not look pasted on.

**Mirrors:**

- Mirrors are in `foyer`, `half-bath`, `hall-bath`, `primary-bedroom` (dresser),
  `primary-bath`, and `bedroom-a` and `bedroom-b` (dresser and closet doors in each).
- Use Three.js planar reflections (`reflector()` with `WebGPURenderer`). Each visible
  mirror draws the scene again, so render only mirrors on screen, clip to what they
  can see, and lower their resolution with distance.
- The kids' rooms have mirrors that can face each other. One bounce between mirrors, on the level Best only (`mirrors.ts`). Other levels
  show the room's reflection probe there.
- Mirrored closet doors must reflect correctly while sliding.
- The visitor's character appears in every mirror and casts a shadow. Windows and black screens show people too (`ghost.ts`): only the people are drawn once more, for the nearest pane. Not on
  Fast and phones.
- **Visitors see their own body** when they look down (`self.ts`), without its head. Arms never stretch: the shoulder is the real one, and the visitor leans or steps closer to what the hands do (`strain`
  in `arms.ts`, `reach()` in `player.ts`). `wrists.ts` makes the wrists of all characters thicker.
  The arms are one piece from the fingertips to the shoulder (`limb.ts`, `assets/people/arm`) and replace those of the body. Without sleeves, the skin of the body runs on over their start (`shoulders()`).
  The own arms copy their thickness from the character's body in its clothes (`girths()`). Before posing a hand or arm, look up how people really hold that thing: which way palms and thumbs face, and where the elbow is. Then check it
  from the own eyes and from outside, in long and short sleeves, for an adult and a child (owner).
  How each thing is held is in one table for the own view, others, and mirrors: `grasp.ts`. Nothing may be upside down in a mirror.
- On phones, a mirror may use lower resolution and update less often, but it must still
  show a correct reflection.
