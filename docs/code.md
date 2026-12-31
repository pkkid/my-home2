# The web app, file by file

Every file starts with a line that says what it does. This page says where to look first.

| Folder | What is in it |
|---|---|
| `web/src/` | What a visitor does and sees around the house: the first screen, the panel, chores, games. `main.ts` puts everything together and runs every frame |
| `web/src/engine/` | The house itself: loading, light, materials, people, doors, sound, and everything one can use |
| `web/src/dining/` | What the games at the dining table share: `box.ts` the box (`Box`), `board.ts` the eyes, pointer, and keys (`Board`), `guests.ts` who sits where |
| `web/src/tiles/`, `letters/`, `rails/` | Field and Steeple, Sealed with Wax, Cross Ties. `rails/make-map.mjs` writes `server/rails-map.ts`, never edit that by hand |
| `web/src/housework/`, `upkeep/`, `yard/`, `mail/` | Chores indoors, small chores, the yard, and the mail |
| `web/src/pc/`, `vr/`, `stars/`, `piano/` | Games on the PCs, Block Party in the headset, the night sky, the piano |
| `web/src/paper/make.py` | Makes the paper of the panel: squares of 13 px, every row two of them, or three with a bar |
| `web/src/dev/` | Development only. Must never be in a release build, and the build stops if it is |
| `web/server/` | The service for visitors together. `visitors.ts` has the rules, `worker.ts` connects them to Cloudflare, `keeper.ts` decides when something is written down, `play.ts` is what every game implements, `seats.ts` the places at the dining table |
| `web/tools/` | Checks, pictures, and the way online. `stage.mjs` is what browser tests share, `tables/` has one file for each game at the dining table |
| `web/lab/` | Pages that show one thing alone: people, fire |

## What belongs to this house only

`src/house.ts` is the one place for it: the title, the switches (`on`), which rooms have which floors, echo, and first lamps, the pool, and doors that hit each other. All other names of
rooms and things come from the packed scene (`rooms/house/scene.json`, `house/`). Never write one into the engine.

**Switching something on:** set it to `true` in `on`, give it what the table says, and take `off(...)` away from its test in `web/tools/tests.mjs`. Whatever is off is never built, its key is
not listed, and `engine/switched.ts` drops its entries from the scene, so its things stand there as ordinary pieces. A thing that is missing never stops the page, even with its switch on.

| Switch | What it needs besides `true` |
|---|---|
| `chores` | The things the chores name (`src/housework/`, `upkeep/`, `yard/`, `mail/` still name those of the sister house), beds and lawn in the layouts |
| `needs`, `woes` | Food and drinks to carry. `woes` needs `needs` |
| `breakers` | A panel in the layout, and the circuits of this house in `server/power.ts` |
| `carry`, `cooking` | `carry` entries in the layouts. Remotes work without the switch |
| `closets` | Which closet belongs to whom: `CLOSETS` in `src/closet.ts` |
| `boards`, `mower`, `ladder`, `lock` | Their things in the layouts. `mower` needs a place to park it |
| `games` | Hide and seek and the finger game need nothing. The games at the table need their boxes and seats |
| `corn`, `darts`, `chess`, `telescope`, `headset` | Their thing in a layout. The engine finds them by their asset |
| `pcs` | The desks in `DESKS`, `engine/desks.ts` |
| `piano` | The piano in a layout. This house has one, so this is the easiest to switch on |
| `car` | Its lane in `engine/car.ts`, which is still that of the sister's street |
| `tvs` | On. A TV in a layout with its remote (`carry` kind `remote`), and the room in `ROOMS`, `server/channels.ts` |
| `together`, `voices` | On, and used only if the service answers. Without it everybody is alone |

**The pool** (`engine/pool.ts`): flat water outdoors, larger than 2 m, with the material `water-pool` or `liquid-water`. It reflects the sky, has ripples and a net of light on its floor, and gets
darker with depth (`absorb_per_m` of the material, floor from `POOL` in `house.ts`). `shore()` puts an invisible wall along its edge, so nobody walks in. Ripples stand still with reduced motion.

**Trying it with other files:** `HOUSE_FILES=<folder>` makes the dev server and the tests use that folder instead of `web/public`.

## main.ts and its parts

| File | What it does |
|---|---|
| `aim.ts` | What the visitor looks at, what E, F, and Q do with it, and the line at the bottom that says so |
| `activities.ts` | **The one list of what keeps a visitor busy.** A new game, ride, or close-up job gets a line there |
| `pause.ts` | The page after Esc, and the one list of keys (`KEYS`, `acts()`) |
| `lens.ts` | How much is in view and how bright it looks |
| `company.ts` | The visitor's own character and everybody else |
| `watching.ts` | The videos on the TVs |
| `thumbs.ts` | Small buttons for phones |
| `lab.ts` | `window.lab`, the hooks for tests |

## world.ts and its parts

`World` holds what the parts share. Each part is a class with the world as its only argument.

| In code | File | What it does |
|---|---|---|
| `world.loading` | `loading.ts` | Which rooms and light are in, what comes next, and the rehearsal before the walk |
| | `arrival.ts` | Gives a room that arrived its materials, doors, lamps, seats, and things (`Arrival`, one step after another in `run()`) |
| `world.plan` | `plan.ts` | Which room a point is in, walls, doorways |
| `world.view` | `view.ts` | What can be seen and has to be drawn, mirrors |
| `world.light` | `lighting.ts` | Light maps, probes, exposure |
| `world.day` | `day.ts` | Time of day, lamps, switches, fans, TVs |
| `world.putting` | `putting.ts` | Where a thing in the hand can go |
| `world.dartroom` | `dartroom.ts` | The darts |
| `world.recital` | `recital.ts` | Piano and ukulele |

More of the engine: `picker.ts` what is aimed at, `carry.ts` the thing in the hand, `duet.ts` things for two hands, `arms.ts` own arms,
`people.ts` characters, `stature.ts` how tall they are, `hands.ts` hand movements, `bar.ts` drinks, `cooking.ts` s'mores and burgers, `fire.ts` flames, `toss.ts`
throwing, `life.ts` small signs of life (`clouds.ts`, `bird.ts`, `fireflies.ts`, `car.ts`), `weeds.ts` dandelions and violets, `trim.ts` cutting along edges,
`halo.ts` the shimmer around small bulbs, `cushions.ts` soft seats, `drapes.ts` curtains in moving air, `beds.ts` dry vegetable beds, `visor.ts` the headset on others,
`boards.ts` chalk.

## Style

- Biome formats the code and finds unused parts: `pnpm tidy` in `web/` does it, `pnpm check` only looks, and the test `rules` fails if it was forgotten.
  Commits that only changed the format are listed in `.git-blame-ignore-revs`.
- One subject for each file. Split a file when it covers two, and a function when it no longer fits on a screen.
- Before writing a helper, look whether one exists.
