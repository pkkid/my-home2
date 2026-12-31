# Commands

Run from the main folder unless the command says otherwise.

| Command | What it does |
|---|---|
| `uv run --with shapely pipeline/house.py check` | Checks that rooms, openings, lights, and furniture fit together, and refuses plants on anything paved |
| `uv run --with shapely pipeline/house.py draw <dir>` | Draws the floor plans from `house/` |
| `uv run --with shapely pipeline/plan_page.py` | Makes the plan review page, `build/review/plan.html` |
| `uv run --with shapely --with numpy --with scipy --with manifold3d pipeline/blockout.py` | Builds the plain-shape house from `house/` and checks that every room and seat can be reached |
| `cd web && node tools/blockout-page.mjs` | Packs the blockout into one page, `build/review/blockout.html`, that opens without a server |
| `node web/tools/test.mjs` | Lists all tests. With up to 3 names it runs them, `--full` runs the whole set. **Read "Testing" in section 13 first** |
| `node web/tools/blockout-shots.mjs` | Pictures of the blockout from any spot |
| `node web/tools/channels.mjs`, `piano-hands.mjs worst` | Adds new videos to the list that ships for the TVs. Shows how far the piano player's fingers are from their keys |
| `node web/tools/devnotes.mjs next` | Takes the oldest note the owner sent with F1. Read `docs/dev-notes.md` first |
| `pipeline/run.sh asset <id>` | Builds one asset, checks size, triangles, and materials, and takes its pictures. The brief is `docs/assets.md` |
| `pipeline/run.sh room <chunk>`, then `pipeline/run.sh whole` | Builds one part of the house from `house/`, `rooms/<chunk>/`, and the finished assets, then puts the list of all parts together. Where nothing moved more than 3.5 cm, a light map keeps its layout and its light. It says which ones need a new bake. The parts are in `rooms/house/scene.json` |
| `pipeline/run.sh house bake --survey` | Measures how far each lamp's light reaches, so that light nobody could see is not baked. After moving a lamp or a wall |
| `pipeline/run.sh house bake --rooms hall,kitchen --samples 1024` | Bakes those parts of the house. It lets others use the GPU between two lights. `--resume` skips light that is already baked, still fits, and was made with today's `METHOD`, so an interrupted bake goes on where it was. `--alone` loads only those rooms, for daylight in the yard. `--maps a,b` bakes only those light maps and no probes, `--maps probes` only probes. In the yard, `RAW=1` keeps the light as traced |
| `pipeline/run.sh quick <chunk>` | New light for furniture that moved, in a minute or two instead of a full bake. See "Moving furniture" in docs/speed.md |
| `pipeline/run.sh house reference kitchen-2:day:off ...` | Path-traced pictures of the house. Every room has cameras `<room>-1` to `-4`, one per corner |
| `pipeline/run.sh <scene> build` | Builds the Blender scene from code. `living` or `calibration` |
| `pipeline/run.sh <scene> facing [chunk ...]` | Looks for surfaces built inside out, seen from where people walk. Browsers hide them, and their baked light is black. Closed shapes are turned by themselves (`outward()` in `pipeline/bl/common.py`) |
| `pipeline/run.sh standing <chunk> ...` | Lists things that float or hang over the edge of what they stand on. Every room build prints the same list. Build the room's assets first |
| `pipeline/run.sh rest <room> [pillow ...]` | Lets pillows fall against the sofa or bed they belong to and writes where they come to rest into the layout. Never stand a pillow upright by hand |
| `pipeline/review_room.py <room>` | Makes the room's review page from `rooms/<room>/review.json`. With `shots` it lists the browser pictures it needs |
| `pipeline/run.sh cards woods` | Photographs grown trees for the flat cards in the far woods |
| `assets/people/outfits.py`, `node web/tools/outfit-pictures.mjs`, then `pipeline/people.py` | Builds the other outfits of the characters, takes their small pictures, and packs them |
| `pipeline/people.py`, then `node web/tools/portraits.mjs` | Packs the four characters into `build/pack/people/`, and takes their pictures for the first screen. `web/lab/people.html` shows them alone. A `toon` part in `assets/people/person-*.json` gives a character the cartoon style: `toon.py` holds what all share, `locks.py` the hair. After changing the face, run the `cut` step too |
| `media/tv-loop/make.sh` | Renders the TV picture. It can be stopped and goes on where it was |
| `pipeline/run.sh <scene> bake --samples 1024 [--only layer,layer]` | Bakes light layers. Takes the GPU lock |
| `pipeline/run.sh <scene> reference camera:time:lamps[:open] ...` | Path-traced pictures to compare with |
| `pipeline/capped.sh 10 ./pipeline/pack.py <scene>` | Collects and compresses what the browser needs into `build/pack/`. Light that was not baked again is kept. Small copies of all textures load first `PACK=<folder>` writes somewhere else |
| `pipeline/grow.py`, `grow_trees.py`, `grow_shrubs.py`, `grow_flowers.py` | Grow the plants. The beds follow the ground, so grow the shrubs again after changing it. `leaves.py` paints the leaf pictures |
| `pipeline/woods.py` | Decides which tree stands where in the woods, near ones as plants and far ones as cards |
| `cd web && pnpm dev` | Opens the app at `localhost:5190`. It shows the whole house; `?scene=living` and `?scene=calibration` show the two older scenes, and `?person=2` picks a character, which a click on the first screen does too (`src/dev/cast.ts`) |
| `node web/tools/shots.mjs`, `film.mjs` | Pictures, breeze |
| `<print the private words> \| node web/tools/publish.mjs [host name]` | Builds the last commit into `build/online` with the packed house and the service for visitors, runs the privacy check, and with a host name puts it online. Without one, try the result with wrangler, see the end of the script. Only when the owner asks |
| `cd web && npx wrangler@4.177.0 dev --config server/wrangler.json --port 8790` | Runs the service on this computer. Then open `localhost:5190/?scene=house&together` in two windows |
| `node web/tools/start-speed.mjs [--webgl] [--tour] [--settled camera:time]` | Frames in every second after opening the page, the longest frame, and what the time went into. Run it after any change to shaders or loading |
| `node web/tools/walk-speed.mjs [--webgl] [--slow 2] [--events] [--start --net 100]` | Walks through every room and the yard right after the start and lists the frames that took too long, and why. `--start`: how long a visitor waits, `--net` with a line of so many Mbit. `--events`: doors, lamps, times of day, and jumps instead. Run it after any change to the engine |
| `node web/tools/outside-cost.mjs [--webgl]` | What draws and triangles outdoors go to. `walk-speed.mjs --route a,b` walks only between these places |
| `cd web && node tools/triangles.mjs [--top 40] [--rooms a,b]` | Triangles per room and per asset in the packed house, and which light maps each asset is in. Needs no browser |
| `node web/tools/fps.mjs`, `measure.mjs`, `first-bytes.mjs` | Real frames per second without the screen limit, draw calls and triangles, and what must download before a visitor can walk. `first-bytes.mjs --list <file>` writes every file that loads before the walk, with its size, and skips the tour |
| `node web/tools/shots.mjs --eyes <dir> $(pipeline/review_house.py shots)`, then `pipeline/review_house.py <dir>` | Pictures of every room at all three times of day, and one page with all of them, `build/review/house.html`. A camera can also be a spot and what it looks at, `x,y,z/x,y,z`. In `camera:time:lamps`, the word `start` means the lamps that are on at that time. `--eyes` uses the exposure a visitor gets, not the one for comparing with path-traced pictures |
| `pipeline/compare.py <scene>` | Browser pictures beside the path-traced ones, with the difference |
