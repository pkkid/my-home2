# Loading, speed, and budgets

Read this before changing the engine, shaders, or what loads when. `docs/performance.md` is the plan for making it faster still.

**Nobody walks into a half-finished house** (owner: "I want everything to feel solid"). Before "Hop to it" appears, the page loads every room's shapes, the light
that is on at the first time of day, all plants, the woods, and small copies of all pictures. Then `rehearse()` in `loading.ts` draws everything once where nobody sees
it, closed closets, a mirror, the sun's maps, and every room's reflections included, because that is when browsers build shaders and fill the graphics card. No wall, shed, or
plant may ever pop in. After that only things nobody notices arrive: sharper pictures of what is close, the other times of day, and the lamps that are off, nearest rooms first
(`urgency()` in `loading.ts`). Sharp pictures go again when graphics memory runs short (`sharpen()` in `materials.ts`). Until the house is there, the first page shows `web/src/front.webp`, a picture of it.
Take a new one with `shots.mjs --eyes` when the front changes.

**Smooth edges.** `edges.ts` squeezes bright light before the samples of an edge are averaged, and looks once more at the finished picture on the level Best. An edge pixel may be
shaded at a point beside the surface, so what decides its light (position, light map coordinates) uses `centroid`, and nothing may depend on the normal of a rounded edge seen as a
sliver. Otherwise bright dots line the trims (`faces` in `materials.ts`).

**Smooth beats perfect** (owner). Judge the walk by its longest frames, not by the average: `walk-speed.mjs --webgl --slow 2` imitates a computer half as fast as this one. The rules that got it there:

- One large job per frame. The sun's four maps are drawn one at a time (`shadows.ts`; until a map is right again, the next wider one stands in), reflections only in frames
  without one, and changed light reaches the visitor's own room first and one more room per frame (`brighten()` in `lighting.ts`).
- Changing light, a lamp, a door, or a picture must not set up all things again. `stir()` does that and is slow. Use `touch(material)` from `still.ts` for a material
  that got another number or picture. After changes there, run the test `still`.

Only what can be seen is drawn. `sight.ts` looks through the real doorways, windows, and skylights (`gaps` in the scene, made from `house/`), for the visitor,
every mirror, and the sun. A mirror rests while no part of it can be seen (`glances()` in `view.ts`), and still things throw their shadows as a few joined
shapes, simpler ones for the sun's wider maps (`casters.ts`). The walls of a shown room always cast shadows, or the sun shines in through a hidden neighbor. Materials made by `materials.ts` count as resting (`still.ts`): three.js sets a still thing up once and then leaves it alone. `flat.ts` keeps a flat list of
the house instead of walking through its tree in every frame. So code that adds or removes things there calls `reshape()`, code that moves one calls `moved()` on it, and things that change all the time get `userData.lively`. Numbers for
shaders come from the `uniform` in `tsl.ts`, which all things share, and code that changes a number or a picture of a material calls `touch()` on it. After changing an opening, a door, or this code, run the test `sight`: it draws views with and without skipping and compares them.

Starting budgets. Measure, then adjust with the owner:

| | Desktop | Phone |
|---|---|---|
| Frame rate | 60 fps at 1080p on a mid-range GPU | 30 fps |
| Download before walking, whole house included | 70 MB (45 used, December 2026) | 70 MB, not reduced yet |
| Everything after a tour of the house | 200 MB | 200 MB, not reduced yet |
| Visible triangles | 1.5 million | 400 thousand |
| Draw calls | 300 | 150 |
| GPU texture memory | 1 GB | 350 MB |

House 2 on 2026-12-31 (RTX 4090, WebGL): 44.5 MB before walking. The front of the house is the heaviest view, with 1,467 draws and 3.6 million triangles, shadows included, on Best (9.6 ms of
graphics time) and 1,186 draws and 2.5 million on Fast (4.9 ms). That is far over the budget, and nobody has tried it on a mid-range computer or a phone yet.

**Shaders are the slowest thing to load.** The house once had over 1,200 of them and ran at 1 frame per second for its first half minute. So:

- A number that differs between things (roughness, height, sway, probe counts) goes into the shader as a number from `tsl.ts`, never written into
  the code. Otherwise every thing gets a shader of its own. Use `own` for what belongs to one material and `uniform` for what the whole picture or a room
  shares. A `uniform` made anew for every material costs time in every frame, because the shared numbers are then no longer shared.
- Materials of the same kind share one shader (`lend.ts`). It is written with blanks, which are filled with the numbers and pictures of the thing that is being drawn. Get
  values in `materials.ts` from its `Lender`, and never make a blank after `settle()`. After changing how materials are built, run the test `shaders`.
- All twigs of a grown plant are one draw (`bunch()` in `plants.ts`). Adding more draws costs more than adding triangles: the page is limited by the processor.
- `warm.ts` builds shaders in the background, a few milliseconds per frame, and a thing appears when its shader is ready. The rehearsal before the walk builds nearly all of them.
  Tests set `shaders.patient`, which waits for everything.
- `warm.ts` also remembers what three.js prepared for each still thing. `search.worker.ts` builds the search trees of a new room beside the picture.
- **Check speed with `--webgl` too.** The owner's browser has no WebGPU, and neither do others on Linux.
- Reflection probes are redrawn one side per frame, and only when light in the room really changed.

If a room is over budget, use instancing, LODs, and smaller textures on things people
do not get close to. Do not lower quality across the board.
