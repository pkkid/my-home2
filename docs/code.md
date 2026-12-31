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
