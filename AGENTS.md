# House 2: photorealistic web walkthrough

Build a photorealistic 3D version of the owner's second real house that people can walk
through in a browser, inside and out. Assets are made in Blender and displayed with
Three.js. It should feel like a professionally staged home for sale: the real
house, with its real furniture in its real places, on its best day.

It is the sister of the project Mild Suburbia (`~/Projects/my-home`, read only, never change it) and uses the same engine, rules, and processes. **For now there are no
games, chores, or needs** (owner): first a house to walk around in, add-ons later. Their code is still here, switched off by `web/src/house.ts`. Documents about them
(`docs/chores.md`, `docs/games.md`, most of `docs/features.md`) describe the sister and may name rooms that do not exist here.

Read this whole file before starting any task. It holds what every task needs. The details are in the documents below: **read the ones that
match your task before you start.** If a request from the owner
conflicts with it, the owner wins; update this file to match.

| Before you change | Read |
|---|---|
| Anything in a room, or where something stands | `docs/house.md`, `docs/rooms/<room-id>.md`, `docs/open-questions.md` |
| An asset, a material, or a layout file | `docs/assets.md` |
| Pictures on the walls | `docs/wall-art.md` |
| Lamps, baking, mirrors, moving furniture | `docs/lighting.md` |
| Plants, lawn, wind | `docs/plants.md` |
| The engine, shaders, or what loads when | `docs/speed.md` |
| Any code in `web/` | `docs/code.md` |
| Walking, keys, doors, switches, time of day | `docs/walkthrough.md` |
| Seats, TVs, PCs, water, food, things to carry, mower, ladder, sound | `docs/features.md` |
| Games | `docs/games.md` |
| Needs and chores | `docs/chores.md` |
| The service, the first screen, voices, anything others see | `docs/together.md` |
| The owner's F1 notes | `docs/dev-notes.md` |
| Which command does what | `docs/commands.md` |

When you learn or decide something, write it into the document it belongs to, not here, unless every task needs it.

## 1. What matters most

In order. When two goals conflict, the higher one wins.

1. **It is this house.** Room shapes, dimensions, openings, and furniture positions
   match the real ones.
2. **It looks real.** Judge every result against a photograph, not against other
   web 3D.
3. **It runs in a normal browser** within the budgets in section 9.
4. **Everything stays editable.** Any piece of furniture or decor can be moved,
   swapped, or removed later without rebuilding the room by hand.

## 2. Reference material

Everything about the real house lives in `reference/` (links to `resources/`, the owner's originals). Treat it as read-only. Git ignores both.

| File | Covers | Length |
|---|---|---|
| `reference/video-main.mp4` | Main floor | 4:45 |
| `reference/video-upstairs.mp4` | Stairs, hall, bedrooms, baths | 3:49 |
| `reference/video-basement.mp4` | Basement | 4:53 |
| `reference/video-outside.mp4` | Front, sides, pool, deck, garage | 2:55 |
| `reference/plan-first-floor.png`, `plan-second-floor.png`, `plan-basement.png` | Photos of the architect's plans | |
| `reference/photos/aerial.png` | Aerial photo, map label blurred. `build/georef.py` fits it to the house within 0.4 m | |

Frames of all videos, 2 per second, are in `build/frames/<main|upstairs|outside|basement>/NNNN.jpg`: second t is frame 2t + 1.
`build/sheet.sh <video> <from> <to> <step> <out.jpg> [columns]` puts them on one sheet with their seconds.

When sources disagree, trust them in this order: the owner's word, the videos, the aerial photo, the plans. The house was built a little differently from the plans, mostly in the basement.

Working with the videos:

- 1080p, handheld, wide-angle, with motion blur. Use the sharpest frame around a moment. Do not measure near the frame edge.
- White balance shifts from shot to shot. Pick colors by comparing against white trim in the same frame, across several frames.
- Check every angle of an object before modeling it. Most rooms are shown more than once.
- To estimate a missing dimension, scale from known sizes in the same frame (doors 2.03 m tall, counters 0.91 m, outlet covers 11.5 cm). Record it as an estimate.
- They were filmed in December with snow, Christmas decor, a guest bed in the dining room, a covered pool, and people. We show spring, no decor, no guests, an open pool.

**Do not guess silently.** Anything not visible in the references or given by the
owner goes in `docs/open-questions.md` with the assumption used in the meantime.

## 3. The house

Seen from the street: two-car garage on the left, bay window of the dining room and covered entry in the middle, study on the right. The front faces **west**, the back
east, and the right side (+X) south. Behind the study lies the great room with a vault, behind the dining room the kitchen with its dinette and a small bay toward the deck,
behind the garage the entry from the garage, the half bath, and the laundry. Upstairs: bedroom 2 back right, bedroom 3 front, the primary bedroom back left over the garage side, two baths.
The basement opens to a terrace at the back, one floor below the front lawn, with a pool. "Left" and "right" are always as seen from the street.

Numbers in `house/` win over every document. `house/house.json` is written by `house/from_plan.py`: change it there. `docs/house.md` lists every room with its video times. Room ids:

- Main floor: `foyer`, `stairs`, `great-room`, `study`, `dining`, `kitchen` (with the dinette), `entry`, `laundry`, `half-bath`, `garage`
- Upstairs: `hall`, `bedroom-2`, `bedroom-3`, `hall-bath`, `primary-bedroom`, `primary-bath`
- Basement: `basement-hall`, `storage`, `rec-room`, `basement-bath`, `guest-room`
- Closets: `closet-coats`, `pantry`, `closet-entry`, `closet-shoes`, `closet-linen`, `closet-bedroom-2`, `closet-bedroom-3`, `closet-primary`, `closet-bath`, `closet-basement`, `closet-guest`, `closet-utility`
- Outside: `exterior`, `front`, `deck`, `patio`, `pool`, `backyard`, `side-yard`, `street`. The ground, paving, pool, fence, and trees are measured in `house/yard.json`

## 4. Staging rules

The owner wants the house as it is, cleaned up. Not a redesign. The test for every room:
**lived in, but not cluttered or messy.**

**Keep** all main furniture, appliances, fixtures, fans, lights, curtains, rugs, wall
colors, wall art positions, and working items such as computers, lamps, the piano, and
aquariums. Use the same design or a close match in shape, color, and pattern.

**Remove** clutter: dishes, mail, laundry, boxes, storage bins, bags, shoes, cables,
toiletries, cleaning bottles, stacks of paper, fridge notes, loose toys, trash and
recycling bins.

**On counters, desks, dressers, and tables, only the major things stay.** Then add at most
one or two small lived-in touches per surface, such as a book, a plant, or a bowl of fruit.
Most of the surface should be clear. If in doubt, leave it out.

| Where | Stays | Goes |
|---|---|---|
| Kitchen counters and bar | Real appliances: coffee makers, toaster oven, and the like. A plant | Dishes, food packages, cups, utensils |
| Dining, dinette, and side tables | One centerpiece or bowl of fruit, lamps | Everything else |
| Bedrooms | Lamps, remote, computer, monitor, keyboard, a book or two | Piles of clothes, toys, cups, papers, chargers |
| Bathrooms | Soap, a folded towel, a plant | Toiletries, cleaning products, toothbrushes |
| Basement, garage | Furniture, tools on their rails, shelves with a few tidy things | Boxes, bags, loose parts, cars |

- Wall shelves and bookcases keep their books and a few favorite objects with space around
  them, so the rooms still feel like theirs.
- Lived in comes from small, natural touches: a book left on a nightstand, a controller
  on a desk, a throw over a sofa arm. Not from mess.
- **Chairs and stools nobody sits on are pushed in** as far as the table, desk, or bar allows, squared up, so there is room to
  walk (owner). They come out only when a visitor sits down.
- Floors are clear except for furniture, rugs, and plants.
- Each room spec lists exactly what stays on each surface.

**Pictures on the walls are the real ones.** `docs/wall-art.md` lists them by room.

- Use the actual picture, at its real size, in its real frame and place. That includes
  prints, posters, canvases, and the kids' artwork.
- Best source first: the owner's original file, then a straight-on photo of the picture
  saved in `reference/artwork/`, then the sharpest video frame. Strip location data from
  phone photos as soon as they arrive.
- Pictures from the owner's photos are cut out and cleaned by `assets/art-kit/photos.py`.
- Flatten the perspective, crop to the picture only, and remove glare, reflections, and
  room lighting. Repair and sharpen carefully, but do not invent detail or let an AI tool
  repaint it.
- If no source is good enough, use a close stand-in with the same subject and colors, and
  list it as a photo to ask for.
- Pictures of people follow the rule in section 5.

**Fix whatever is worn.** Nothing is broken, stained, faded, dirty, or mossy. This
includes siding, roof, deck, shed, swing set, driveway, and pavers. "New and clean"
still needs realistic material variation: wood grain, slight roughness changes, soft
fabric folds. Do not add dirt or damage, and do not make things look like plastic.

**Set it in spring.**

- Trees in full leaf, green lawn, flowers in the existing beds, garden beds planted.
- Keep landscaping where it is. Clean it up, do not redesign it.
- Plants move in a very light breeze. See "Plants and wind" in section 9.
- Remove all holiday decor: tree, stockings, wreath, banners, figurines, poinsettias.
- Remove leaf litter, brush piles, spare lumber, plastic sheeting, and green netting.

**Windows and screens.**

- Blinds and shades are fully or mostly raised and curtains are pulled back.
  Window sashes stay closed.
- All TVs, monitors, and other screens start off.
- All lamps start off. At night only the porch, garage, and path lights are on. Visitors can switch the lights. Whoever arrives at night finds a few lights on.
- Beds made and toilet lids down.
- Starting positions: exterior doors, closets, pantry, cabinets, and appliances closed.
  Doors between rooms open. Section 10 covers what visitors can open.

**Small position changes** to improve staging are allowed (squaring a chair,
centering a rug). Moving, adding, or removing a main piece needs the owner's approval.

**Insides count too.** Anything a visitor can open is staged like the rest of the house:
tidy, believable, and not packed full. The fridge has fresh vegetables, fruit, milk,
juice, eggs, and a few containers. The oven is empty and spotless, with its racks in.
Food packaging uses made-up labels, not real brands.

## 5. Privacy

The finished site is public and this is a real family's home.

- Do not show recognizable people unless the owner approves that specific photo. Until
  then, put a neutral landscape or botanical in the same frame. Never include people from
  outside the family. Watch for people in mirrors and reflections.
- The characters visitors play are still those of the sister project, stylized. The owner has not decided on others.
- Leave out names, documents, calendars, awards, readable screens, license plates,
  and the house number.
- Leave out security details: cameras, keypads, alarm hardware.
- **Never write the owner's address anywhere in this repo or the finished site.** That
  covers the street, house number, town, ZIP code, listing link, and GPS coordinates,
  in any file (including ignored ones), file name, texture, metadata, commit message,
  or page. If a task needs the location, ask the owner and do not save the answer.
- The videos show the house number and carry GPS tags. Strip metadata from every frame
  or file made from them (`-map_metadata -1` in ffmpeg, `-strip` in ImageMagick).
- Before each commit and release, check files, image metadata, and the built site for
  the address without writing the search terms into a script.
- `resources/` is never committed (owner). Never publish `reference/` or any frame from it, and keep it out of git. The one
  exception is a wall picture cropped so that nothing else from the room is visible.
- Check every picture for names, dates, places, and signatures of family members before it
  becomes a texture.
- Do not send reference frames to any outside service without the owner's approval.
- Wall pictures use the real image, by the owner's decision. For other branded items, such
  as character bedding and toys, use original designs of the same size, palette, and mood. 
- Do not offer wall art as a download or publish it larger than the walkthrough needs.

## 6. Technology

| Job | Tool |
|---|---|
| Modeling, UVs, scene assembly, lighting, baking | Blender 5.3, headless with Python |
| Precise hard-surface parts | SolidCraft (`solidcraft-cli`) |
| Procedural tileable materials | MaterialCraft (`materialcraft-cli`) |
| Texture painting and mesh map baking | TextureCraft (`texturecraft-cli`) |
| Image editing and artwork | PhotoCraft, ImageMagick |
| Asset optimization | `pipeline/pack.py`: KTX2 textures (colors ETC1S, bumps UASTC at half size, printed pictures UASTC at full size; no difference from 60 cm away), our own light map format, packed plants. Shapes and plants in our own lossless format (`meshcodec.ts`, `plantcodec.ts`), packed with LZMA |
| Web app | Three.js, TypeScript, Vite, pnpm. No UI framework unless the UI outgrows plain DOM |
| Renderer | Three.js `WebGPURenderer`. WebGPU is the target; WebGL 2 is a simpler fallback. Test both |
| Light | Path-traced layers from Cycles, blended live, plus live sun, shadows, and reflections |
| Collision | `three-mesh-bvh` with a capsule and simplified collision meshes |
| Hosting | Cloudflare Workers with static files, public and without a login (owner). Search engines are asked to stay away while the house is unfinished. Visitors see each other through WebSockets and one Durable Object (phase 9). A second one keeps the list of videos for the TVs |
| Automated checks | Playwright driving real Chrome on an invisible screen, see "Testing" in section 13 |

Pin exact versions. Three.js and Blender both change between releases, so **look up
current docs before using an API**; do not rely on memory.

### This computer

RTX 4090 (24 GB), i7-13700K, 32 GB RAM, Fedora 45, Node 25, pnpm, ffmpeg, uv.

Tool problems, setup, and why Three.js: `docs/setup.md`. Two that bite everybody:

- **Do not use `/usr/bin/blender` for baking or rendering.** It has no OptiX and still reports success. `pipeline/run.sh` uses the right one.
- Always inspect bake output. An exit code of 0 does not mean the bake worked. Ask the owner before installing system packages.

## 7. Repository layout

```text
AGENTS.md                  What every task needs
docs/                      The details by topic, see the list at the top. roadmap.md says what comes next
reference/                 Owner's videos, floor plan, listing. Private, never committed
house/                     The measured house. Run `pipeline/house.py check` after every change
  house.json               Levels, rooms, openings, stairs, railings, heaters, roofs, outside walls
  yard.json                Paving, beds, pool, deck, fence, trees, woods: traced from the aerial photo
  lights/<chunk>.json      Every light, its switch, brightness, color, starting states. Merged into lights.json
  plants.json              Where every grown plant stands
  layout/<room-id>.json    What is in each room and where, wall art, surfaces, colors, clocks
materials/<material-id>/   Shared materials: paint, floors, trim, siding, fabric, skies
plants/<plant-id>.json     How each plant grows and moves. Grown by code, no plant models
calibration/               The test room. Rebuild it to check any change to lighting or engine
rooms/<room-id>/           How a finished room is put together: scene.json, build.py, wall art, railings
media/                     TV picture, piano songs, screensaver landscapes, songs of Block Party. All with their sources
assets/<asset-id>/         One piece each: asset.json (size, source, license, budget, status), build.py (makes it in Blender), textures/
assets/kit/                Blender helpers that more than one asset uses. `bl.common` puts them on the path
assets/*-kit/              Larger families with their own helpers and scripts: closets, bricks, yard, street, art, bar, cookout
pipeline/                  Build, bake, export, and check scripts. run.sh starts most of them
web/                       Three.js app and the service for visitors together (web/server/). See docs/code.md
.devnotes/                 The owner's F1 notes and screenshots. Private, never committed
build/                     Generated files. Never edit, never commit
```

The commands used most (all others are in `docs/commands.md`):

| Command | What it does |
|---|---|
| `cd web && pnpm dev` | Opens the app at `localhost:5190`. Never stop the one that the owner runs |
| `cd web && npx tsc --noEmit -p . && pnpm tidy` | Checks types, formats |
| `node web/tools/test.mjs` | Lists all tests. Read "Testing" in section 13 first |
| `uv run --with shapely pipeline/house.py check` | Checks that rooms, openings, lights, and furniture fit together |
| `pipeline/run.sh asset <id>` | Builds one asset and checks it |
| `pipeline/room.sh <chunk>` | After changing a layout or lights: merges lights, checks, blockout, builds that part. Then `pipeline/run.sh whole` for the browser |
| `pipeline/run.sh look <chunk> "x,y,z>x,y,z"` | A quick path traced picture in seconds, see `pipeline/bl/look.py`. Corners have names: `kitchen-1` to `kitchen-4` |
| `pipeline/run.sh quick <chunk>` | New light for furniture that moved |
| `node web/tools/publish.mjs` | Puts the site online. Only when the owner asks |

### Units and axes

- Meters everywhere, 1 unit = 1 m. Convert the plan's feet and inches once, in
  `house.json`, and keep the original value beside it.
- Blender: Z up. Origin is the center of the front door threshold at finished floor
  height. +X is to the right when facing the house from the street. +Y runs through
  the house toward the backyard.
- Three.js after export: Y up, so the backyard is -Z. Let the glTF exporter convert.
  Never add manual axis fixes.
- Asset origins sit at floor center (or the mounting point for wall and ceiling
  items). The front of the asset faces -Y in Blender. Apply all transforms. `origin: wall` means the middle of the back. If it is
  anywhere else, use `custom` and give `mount` in the layout. The asset builder checks this.

### Names

Lowercase with hyphens, describing the object: `dining-chair-dark`, `sofa-gray-3seat`.
Repeated objects are one asset with many placements.

## 8. Building assets

The brief is `docs/assets.md`. The rules that never bend:

- **Every piece of furniture, fixture, and decoration is its own asset.** Things that move separately in real life are separate assets.
- **Anything that opens is built to open,** with its pivot on the real hinge or track and its inside modeled.
- **Placement lives only in the layout file,** never in the asset or the web code. No scaling there: if the size is wrong, fix the asset.
- **`build.py` is the source of truth.** With `"source": "blend"` in `asset.json`, never regenerate over the `.blend`.
- Match real dimensions within 1 cm where known. Bevel edges. No baked shadows or highlights in base color.
- Reuse shared materials, and helpers from `assets/kit/`. Never copy a helper from one asset into another: move it there.
- Third-party models and textures only as CC0 or with a license that permits public web use. Record source and license in `asset.json`.
- Paid AI generation needs the owner's approval and a spending limit first.

## 9. Lighting, export, and performance

- Realism comes from **light that is path traced offline in Blender Cycles**, in layers that the browser adds up: one for each time of day (`early`, `day`,
  `night`) and one for each group of lamps. Direct sun, its shadows, reflections, and mirrors are live. There is no live bounce light. Details: `docs/lighting.md`.
- The path-traced picture is the judge. Fix the cause of a difference, not its look.
- After moving furniture, `run.sh quick <chunk>` is close but not perfect. Before publishing, bake what is marked as old.
- Every mirror is a working mirror. Everything that grows moves a little, never in step (`docs/plants.md`).
- **Nobody walks into a half-finished house** (owner). No wall, shed, or plant may ever pop in.
- **Smooth beats perfect** (owner). Judge the walk by its longest frames. One large job per frame.
- Numbers that differ between things go into shaders as numbers from `tsl.ts`, never written into the code, or every thing gets a shader of its own.
- Code that adds or removes things in the scene calls `reshape()`, code that moves one calls `moved()`, and code that changes a number or picture of a material calls `touch()`.
  Details: `docs/speed.md`.
- **Check with `--webgl` too.** The owner's browser has no WebGPU.

Budgets. Measure, then adjust with the owner:

| | Desktop | Phone |
|---|---|---|
| Frame rate | 60 fps at 1080p on a mid-range GPU | 30 fps |
| Download before walking, whole house included | 70 MB (52 used, December 2026) | 70 MB, not reduced yet |
| Everything after a tour of the house | 200 MB | 200 MB, not reduced yet |
| Visible triangles | 1.5 million | 400 thousand |
| Draw calls | 300 | 150 |
| GPU texture memory | 1 GB | 350 MB |

## 10. The walkthrough

How it all works is in `docs/walkthrough.md`, `docs/features.md`, `docs/games.md`, `docs/chores.md`, and `docs/together.md`. What holds everywhere:

- First-person walking at the character's own eye height. E uses things, F does the second thing on offer, Q puts down what is held and then gets up or off, Esc opens the menu.
  Q ends everything.
- Everything said about keys stands in `#words`, at the bottom center. New hints go in there, never at a place of their own.
- Whatever works with a key works on a phone, too. Games on a table are played with the mouse alone.
- Prompts are short and dry. The note gives nothing away that is fun to find out.
- Closed doors block visitors, and open ones never trap them. Nothing opens on its own. No visitor can pass through walls or furniture, or get out of the property.
- With reduced motion, plants are still, and nothing shakes, bobs, or flashes.
- All visitors share one house, at most 4 at a time, each a different character. What is shared and what is each visitor's own is in `docs/together.md`. The service decides everything
  that matters in games, chores, and places.
- A new activity that keeps the visitor busy gets a line in `web/src/activities.ts`.
- Our games have our own names. Never show the real name of a board game on the site, and never copy its art, texts, or board.
- Before posing a hand or arm, look up how people really hold that thing, and check it from the own eyes and from outside (owner).
- Nothing is sent anywhere before a visitor asks for it: YouTube only once a TV is on, microphones only once voices are wanted.

## 11. Order of work

The phases are done, and the site is live. `docs/roadmap.md` says what comes next and how the house was built.

Work in this order when something new comes in: the owner's word, then what is broken, then the roadmap. Do not start something large without the owner's go.
After any change in `house/`, run `pipeline/house.py check`, rebuild the blockout, and run the test `walk`, because it finds blocked doors and bad heights in seconds.

## 12. Working in parallel

- A worktree is ready for work after `./pipeline/worktree.sh`: own copy of `build/` at no cost, shared tools and locks. Room builds, `whole`, and `pack.py` there run under
  `flock build/heavy.lock`, browser pictures and speed measurements under `flock build/browser.lock` (tests take their own place). Afterwards the coordinating agent merges and builds the touched rooms again in the main folder.
- `docs/fix-plan.md` explains the numbers of finished fixes that code and commits name.
- One agent owns a room or a set of assets at a time. Say in the task exactly which
  folders it may edit.
- `.blend` files cannot be merged. Never have two agents editing the same one.
- `house.json`, `materials/`, `pipeline/`, and this file are shared. Only the
  coordinating agent changes them; others propose changes.
- Before creating an asset or material, check whether one already exists.
- **Only one GPU render or bake at a time.** Take the lock with
  `flock build/gpu.lock <command>`, but never around `run.sh asset`, `run.sh house bake`, or `family.py`: they take it themselves and would wait for each other forever. RAM is limited to 32 GB, so also keep heavy
  headless Blender jobs to two at once.
- **Only one bake may be loaded at a time**, because each takes 4 to 10 GB: `flock <main folder>/build/bake.lock ./pipeline/run.sh house bake ...`
- **Cap the memory of every heavy job:** `pipeline/capped.sh <GB> <command>`. It stops the job, not the computer. Never open many large
  photos at once: 66 of them in one ImageMagick call used up all memory. Shrink them one at a time first.
- A task brief includes the room or asset id, reference timestamps, dimensions, files
  it may edit, and the "done" list from section 8.
- Report what was finished, what was checked, what is estimated, and what is not done.

## 13. Checking the work

- Look at your own renders. Compare each with reference frames from the same angle
  and list the differences before calling it finished.
- Check assembled rooms **in the browser**, not only in Blender. After a jump, draw a few more pictures before taking one, because on
  WebGPU the first ones can still show old brightness.
- The owner looks at results in the dev server, so do not make review pages or picture tours for them (owner). Say what is ready and what to
  look at. Use pictures beside reference frames only where they help to find or check a problem. They contain private frames, so they stay in
  `build/` and are never published.
- Watch for the usual giveaways: floating objects, wrong scale, repeating textures,
  light leaking at wall corners, missing contact shadows, overly shiny or perfectly
  uniform surfaces, blurry lightmaps.
- The four checks below are for a **new or rebuilt** room or yard, once, not for every change:
- Open what opens there, and look at the inside and the light in both positions. The test `walk` covers collision.
- Compare the room with a Cycles render in three states: daytime with lights off, night with lights on, night with one lamp.
- Look into its mirrors from two angles, once with a door open.
- Judge outdoor movement from a screen recording of at least 30 seconds, not a still.
  Watch for plants moving in step, visible loops, sliding roots, shimmering leaves, and
  shadows that do not follow.
- Measure speed only when a change can make the house slower, once at the end, and with nothing else running.

### Testing

**Do not overdo it** (owner). The tests once kept the computer busy for 20 of 22 hours, mostly waiting for each other, and found almost nothing.
Every test needs a good reason. If in doubt, leave it out.

- **Testing gets a tenth of the time, not more.** Limits are built into `web/tools/browser.mjs`: 30 minutes of open browser a day for one worktree and 3 hours for
  everybody together, pictures, speed measurements, and scripts of your own included. When they are used up, go on without testing and tell the owner what was not tested. Only the
  owner may allow more (`OWNER_ALLOWED=yes`). Never set it, raise a limit, or start Chrome some other way on your own.
- **While working:** run only what the change can really break, usually one test and never more than 3, once, when the change is finished. A change of
  words, colors, sizes, or documents needs no test. A type check is enough for small code changes.
- **The whole set runs only when the owner asks for it**, normally right before a deployment. They may also say to skip it. Never run it on your own, not
  after a merge either, and never pick names until everything has run. It stops after 15 minutes. If it gets that far, cut tests.
- `node web/tools/test.mjs` is the only way to start tests. It lists them, and takes up to 3 names or `--full`. After a failure, `--failed` repeats
  only what failed.
- **No second run** of a test that passed, no loops to see whether it passes again, and no run on the other renderer. `--webgpu` is only for new drawing code.
- **No queues.** Each worktree has one run at a time, and a second one is refused. Do not work around that with locks, loops, or scripts of your own. Go
  on with other work until it is done.
- Do not write private check scripts or measure before and after without a reason. A look in the browser often says more.
- When a test fails, read its log in `build/tmp/tests/` first. If the test is wrong, fix or delete it. Never repeat it and hope.
- **A new test** goes into `web/tools/tests.mjs`. It must be able to catch a bug that a visitor would notice, check nothing that another test already
  checks, and take under a minute. Add a line to an existing test instead of a new file: loading the house costs more than most checks. Rules that need
  no browser go into a `*.test.mjs`, which runs in a moment. Mark it `rare` if only a change to its own part can break it.
- Browser tests share `web/tools/stage.mjs`: the page, the service, visitors, and checks. Do not write those again.
- One of each kind is enough. Nobody needs to sit on all 51 seats.
- **Tests do not wait in real time.** `lab.step(seconds)` skips game time without drawing it. Where keys, fingers, or the service need a running page, `haste: 4` in
  `launch` runs the game four times faster. Wait for a condition, not for a number of seconds. For long waits of the service, start a copy of it with shorter ones, as
  `together-test.mjs` does. When a loop calls `world.update` many times, set `shadows.idle` for all but the last, because redrawing the sun's shadows is most of the work.
- `house` is `doors` and `seats` in one page, for the whole set. While working, run only the part you changed.
- One page of the house takes 5 GB of memory. The runner waits until there is room for it. More places side by side (`PLACES=2`) only while nothing is
  baked or built.

**A room is done when** its layout matches the reference, staging and privacy rules
pass, it is within budget on both renderers, collision works, everything that should open
does, mirrors are correct, and the owner has approved it.

## 14. Git and writing

- Commit as often as useful. Small commits, one
  room or system each. The repo on GitHub is public. **Push nothing until the owner has said how** (section 15). Run the address and privacy check in section 5 before every push. Push branches only, never `refs/t3`.
- Commits that start with "Dev note:" are fixes the owner has not looked at yet. If `git log origin/main..` shows
  any, ask the owner before pushing.
- Binary sources go through Git LFS. Never commit `reference/`, `build/`, or secrets.
- Keep this file current. When a decision changes, edit the rule instead of adding a
  note below it.
- No em dashes in docs, page text, or commit messages.

## 15. Waiting on the owner

Defaults apply until answered. Questions that came out of measuring are in `docs/open-questions.md`.

| Question | Default |
|---|---|
| Put the site online at house2.pkarma.com? | Not before the owner says so |
| The GitHub repo is public. Make it private before the first push? | Nothing is pushed until answered |
| What is the site called? | House 2 |
| Other characters than those of the sister project? | The same four |
| Pool open in summer dress, or covered as filmed? | Open |
| Family photos on the walls | Same frame, neutral landscape |
| Straight-on photos of the wall art, saved to `reference/artwork/` | Video frames, stand-ins where they are too poor |
| Cars in the garage or driveway? | No |
