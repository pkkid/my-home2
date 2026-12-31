# What visitors can do in the house

Read the part about the thing you change. The rules of games are in `docs/games.md`, those of chores in `docs/chores.md`.

Same prompt and controls as doors. Everything starts off, closed, or tucked in.

## Sitting and lying down

- Visitors can sit on every sofa, armchair, bench, bar stool, office and gaming chair, table chair,
  and the outdoor seats, and lie on the beds. The view eases to the real eye height for that seat,
  they can look around freely, and any walking key stands them up in a clear spot.
- On a swing, W on the way ahead and S on the way back make it go higher (a tap on phones), and only Q gets off (owner). `pendulum.ts` has the physics and limits, `swings.ts` moves
  seat, chains, and riders. A seat with `hung` always gives its place at rest.
- Chairs at tables, desks, and the bar slide out before the visitor sits and back in after they leave.
  Each is a moving part with its own travel, so it is lit by probes, not light maps.
- On the chaise the body follows its bends (`bed` in `people.ts`), and its two pillows lie on the floor meanwhile (`web/src/upkeep/pillows.ts`). The massage chair shakes the picture hard (owner), but not with reduced motion.
- Each seat asset lists its seats in `asset.json`: position, direction, eye height, and where to stand up.

## TVs

- `living`, `primary-bedroom`, and `bedroom-a` have a TV with a remote. Use the remote where it lies,
  or press the prompt while sitting or lying in view of the TV.
- Each TV plays videos of the last year from the channels of its room (`web/server/channels.ts`), and F goes to the next channel.
  A list of video ids ships with the site, and the service refreshes it once a week.
- While a visitor is in the room, a TV that is on plays them in YouTube's own embedded
  player. It lies behind the 3D picture, which has a hole exactly where the screen shows, so furniture passes in front of it.
  YouTube's rules do not allow anything in front of its player; the owner knows this and chose it anyway.
- **Screensaver** (owner): a few seconds after the visitor leaves the room, the video pauses and the screen shows landscape photos
  that fade into each other, without sound. Back in the room, the video goes on where it stopped. The landscapes also
  show until the player has started.
- Nothing is downloaded, copied, or stored in this project. YouTube is contacted only after a visitor turns a TV on. If the player
  is blocked, offline, or not allowed, our own short looping animation plays instead.
- A TV lights the room. Bake one light layer per TV, like a lamp. Its color and brightness follow the picture. Our animation keeps
  running unseen behind a YouTube video, because a page cannot read the pixels of those.
- Only one TV plays at a time. Sound starts with the TV, gets quieter with distance, and can be muted.

## The PCs

- `family-room`, `office`, `bedroom-a`, and `bedroom-b` have a PC. Sit at the desk and E switches it on. Q goes back one step, Esc works as everywhere. Others see only that it is on.
- `engine/desks.ts` cuts the screen out of the monitor's glass. The desktop and games are in `web/src/pc/`, each loaded when started. Each game has a list of the ten best,
  shared by all and kept by the service. `web/server/scores.ts` has the limits of each game, `names.ts` which names are allowed (never import it into the page), and `ranks.ts` what both
  share. `web/tools/scores.mjs` takes a name away.
- The 3D printer in the office prints four things (`upkeep/printer.ts`, shapes in `prints.ts`). After changing its asset, check the measures there and run the test `upkeep`.
- After moving anything outdoors, run `node tools/yard-map.mjs` in `web/`.

## The VR headset

- E at the TV console in `living` puts it on, and Q in its menu takes it off. W, A, S, D slice the blocks, and timing decides the points
  (`party-rules.ts`). The house rests meanwhile. Others see it on the player's head and the controllers in the hands (`visor.ts`).

## The piano

- Sit on the bench: F turns to the next song, E plays or stops, and getting up stops it. Keys, hands, pages, and sound come from the
  same notes in `media/piano`. It loads only when somebody sits there, and everybody hears it.

## Sleep

- E in a bed goes to sleep, and tired visitors who lie still drop off by themselves. It takes 30 seconds in all: the eyes close, the screen is black after 5 and says "Sleeping", and then they open again (owner).
  Sleepers sink down flat and look at the ceiling. `WOES.sleep` in `needs.ts` has the numbers, `woes.ts` the rest. The two young characters sleep only in their own rooms (`OWN` there), adults in any bed.

## The adjustable bed

- The bed in `primary-bedroom` raises and lowers with its own remote on the nightstand. A visitor lying
  down tilts with it, then can pick up the TV remote. Mattress, sheets, and pillows bend with the base.
  It rises half of what the scene config says (`HALF` in `bed.ts`).

## Water

- Every faucet, the tub, both showers, and the toilets work. Water runs until it is turned off. Streams,
  splashes, and wet surfaces look real, sinks drain, and showers fog the glass a little.
- Flushing takes about 8 seconds, in time with the recording in `web/src/sounds` (sources in its README): the lever dips, the water swirls
  down, and the bowl refills. The lid lifts first.
- What has a valve is worked only there. The hall bath tub's lever runs the tub, and the knob on its spout (`knob` in `asset.json`) sends the water to the shower.
- Washing takes soap and water (`housework/washing.ts`). `soap` in `asset.json` marks soap and its pump, `wash` the area where the feet stand in a tub or
  shower. `bathing.now` says that this visitor is showering, and where.
- Whoever showers or runs the tub wears swimwear until the water stops (`housework/bathwear.ts`), and everybody sees it: `person-a` trunks, `person-b` a sporty two-piece, `person-c` and `person-d` a swim shirt and shorts.
  Plain, opaque, and modest. It is the ninth outfit, `"for": "shower"`, never offered in closets. Build it with `outfits.py --only 8`. `swim.py` cuts it from the body.

## Carrying things

- A visitor can hold one thing at a time in the right hand: a drink or a remote. It shows low in the
  view, held by a hand, and sways a little with each step.
- The kitchen beverage fridge opens. Its top shelf holds cans of green citrus soda, the owner's usual.
  Take one, open it (crack and fizz), and drink: the view tips back slightly and the can gets lighter
  until it is empty. All 20 cans in the fridge can be taken. They are full again after the 5 hours or the main breaker, not on reload.
- Apples, oranges, and bananas can be taken out of their bowls and eaten (`housework/fruit.ts`). What is eaten is gone until the house is reset. Materials that only the web app uses must be listed in `MADE` in `pack.py`.
- Glasses are filled at faucets or with milk and juice. Cereal is in the pantry: cereal first, then milk, then a spoon. Used dishes are rinsed at the
  kitchen sink and go into the dishwasher, which runs once it is closed. `tableware.ts` lists their states.
- **Snacks** (`web/src/upkeep/snacks.ts`): toast, popcorn, a small pizza, and fries, each from its own appliance in the kitchen, in 8 to 20 seconds. `MAKERS` has where the food lies in each and how long it takes. All shapes are made by
  code. The popsicles in the garage freezer come back once all are eaten and its door is shut.
- **Books** (`reader.ts`): any book in the hand can be read. The texts are openings of old books that belong to everybody (`books.py` cuts them from Project Gutenberg). A new kind of book needs a line in `TITLES`.
- `playthings.ts` has the globe, the piggy bank, the plush toys, and the water dispenser in the nook. After changing those assets, check the measures there.
- **The garden hose** (`web/src/yard/hose.ts`) comes from the coil beside the raised beds. It waters them, wets friends (drops on their screen), and never comes indoors.
- Own arms are in `arms.ts`. Code that makes a new hand calls `arms.watch()`, and sleeves are marked with `tag()`.
- Holding something never blocks walking, stairs, sitting, lying down, doors, switches, or water,
  which use the free hand. Phones get a button for putting down.
- Q puts a thing back only near its own place, and otherwise right where the visitor aims, also on floors and the lawn. An outline shows the spot, and `land()` looks for it
  in small steps, `SLICE` milliseconds per frame, because on stairs it goes through thousands of places. Everybody sees
  what is held and put down. Kinds of things are listed in `KINDS` in `carry.ts`, and `hold` in an `asset.json` (`kind`, `say`), with `loose`, lets visitors take any small thing.
  It stays joined with its room until somebody takes it (`small.ts`). How to add something that has a state and a way home is in `docs/chores.md`.
- Holding Q throws what is in the hand, and a tap puts it down. `throws.ts` says what can be thrown, how far, and how it sounds. `src/throwing.ts` has the key and the phone button. `world.glazing`
  holds the window glass that stops thrown things. What lands out of reach comes back.
- What takes two hands (bowl, plate, ukulele) is in `duet.ts`, for the own view, others, and mirrors. After changing a grip there, run `node web/tools/grips.test.mjs`.
- Ukulele: E plays the song, 1 to 4 strum. Notes, chords, and sound are in `ukulele-song.ts`, and it is shared like the piano.
- Skin deep inside long sleeves is thinner and not drawn (`cover()` in `limb.ts`), or it comes through the cuff when a wrist bends.
- **The drink comes along on the mower.** The visitor steers with one hand and can still sip.
- The green soda cans carry the owner's real brand, by their decision (`materials/label-food-fridge/retro.py`). All other food and bottles have made-up labels.
- A drink has 10 sips and can be put down half full. An empty can can be thrown: it bounces, clatters, and stays where it lands.
  Glasses are not thrown. A baseball and an orange frisbee lie on the garage shelf and can be thrown at any time.

## Bar, fires, and grill

- The dining room bar makes three drinks, without alcohol for the two young characters.
- The family room fireplace and the deck fire pit start off and have their own prompt. No wall switch controls them. They are lights with
  `kind: "fire"` in `house/lights.json`, each with its own baked layer that flickers live.
- The seats at the fire pit need their cushions first: `cushions.ts` in `web/src/yard/`, part of the chore of making s'mores.
- From the seats at the fire pit, visitors toast marshmallows. At the grill they make a burger with buns from the pantry and meat and cheese
  from the fridge. One tray holds all three. Food refills on reload.
- Fires, grill, and food are shared by all visitors.

## Darts

- Open the dart board in the garage, take the three darts, step back to the line, and throw with E, a click, or a tap. The
  line is 2.37 m away and shows only during play. The view leans in a little, unless reduced motion is on.
- The sight drifts, and a dart lands exactly where the dot was at the moment of the throw, from any side (owner). `DRIFT` in `engine/darts.ts` sets
  how far it wanders. Never add chance to it again.
- Darts stick in the board, cabinet, and cloth, and drop off anything else. The score shows after each throw. Walk up to
  collect them. Q puts them back in the rack.

- F at the open board changes the game: free practice, 301, Around the Clock, High score, Cricket (`LAST` rounds for two). Another visitor joins with E. `match.ts` has the rules, `contest.ts`
  the turns and what others see, and `chalk.ts` writes the score on the slate.
- E at the foyer chalkboard, or at the dart slate while nobody plays, writes with chalk (`boards.ts`). Only the writer sees it, and nothing is sent. It goes with
  the 5 hours or the breaker.
- A match ends when a player leaves the house or the garage, or puts the darts back in the middle of a turn.

## Chess, cornhole, and rock, paper, scissors

- Games for the whole house implement `Play` (`web/server/play.ts`) and are listed under `plays` in `visitors.ts`. The service decides everything.
- **Games on a table are played with the mouse alone** (owner). Everything a key does is also a button: `choices.ts` puts them in the lower left corner. Never write a key into the line at the bottom of such a game.
- The games at the dining table share `src/dining/` (`Box`, `Board`) and `server/seats.ts` (`Table`): hold and drag moves the table, the wheel zooms to the pointer, and `Story` says in the middle what the others did (owner). A button on paper reacts when the mouse
  goes down, and the table when it comes up. `PACE` in each table and `think()` in `tiles/game.ts` keep the computers slow enough to follow.
- Chess is on the coffee table: E plays or joins, F offers a draw, Q looks up. The clock beside the board sets the time (E) and the strength of the computer (F)
  until the first move. `CLOCKS` and `LEVELS` are in `table.ts`, `STRENGTHS` in `chess-mind.ts`. The computer thinks in a worker.
- Cornhole stands in the shed: E there sets it up on the lawn. Hold E to swing, let go to throw. The service works out each throw with `bags.ts`, and `COURT` there
  says where it is played. `corn-score.ts` shows the score in the upper left corner.
- **Field and Steeple** (our own name, owner: never show the name of the real game on the site) is in the closet left of the front door and is played at the dining table. `steeple.ts` has the real rules and the owner's house rule: no tile over the edge of the table (`REACH`). Meeples are plain
  stained wood without outlines and must clearly stand on a road, in a city, or lie in the grass (`STANDS`, `LIES` in `paint.ts`). Cities are sandy with only a few large buildings. Never copy the published art.
  After changes run the test `steeple`.
- **Sealed with Wax** is a red velvet pouch in the same closet and is played at the dining table, like all board games except chess (owner). Its cards and rules are those of the classic Love Letter (owner), its title, words, and art are our own: never show the real name on the site. `letters.ts` has the rules, `letters-table.ts` the table. A red cross on the table marks who is out (owner). Every card shows a painting (`web/src/letters/art/`, made by an image model after our own descriptions: Renaissance portraits, the person bright, the background dim) and one short rule from `CARDS`. A game with private hands gives its `Play` a `secret(who)`, which only that visitor
  gets. Computers that know a secret think in the service. After changes run the test `letters`.
- **Cross Ties** (our own name: never show the name of the real game on the site) is a box in the same closet and is played at the dining table, which holds one game at a time (`SHARED` in `visitors.ts`). The rules
  are those of the real game, the map, cards, and art are our own: never copy the published board's network, tickets, or art. After changes run the tests `rails` and `tables-phone`.
- Look at a visitor within 3 m and press E for rock, paper, scissors. 1, 2, 3 choose, and nobody is told a choice before both are in.

## The telescope

- E in the living room looks through it. The mouse or a finger aims, the wheel or a pinch zooms, and E or a walking key steps back.
- At night it shows real stars (`web/src/stars`, sources in its README) for a generic 40 degrees north, never the real place. The house is not drawn meanwhile.
  By day it shows the yard, never the sun or a neighbor's windows.
- On the black beside the night sky stands a quiet list of things to find (`stars/finds.ts`, owner): a side quest, no chore, and never on the to-do note. What stays in the middle for a second is found,
  and the lines of a constellation stay in the sky. After a while without a find, the rim glows on the side of the first clue. The browser remembers it (`stars-found`).

## The mower

- It is bright green with a yellow seat, rims, and side stripe, without a brand. It stands in the shed with its nose to the doors. E gets on; W, A, S, D drive and steer, and the mouse looks around. Q gets off, as it ends
  everything else (owner). With a drink in the hand, E sips and Q first puts it into the cup holder.
- The blades come down by themselves on the lawn. Mown grass is shorter and shows stripes by the way the mower went (`cut.ts`).
  The service keeps the cut grass between visits. Our grass is long and wild again after 14 days, with dandelions and violets (owner), and counts as mown for 5 (`DAYS`,
  `COUNTS`, `LOW`, and `HIGH` in `web/server/lawn.ts`). The neighbors' lawns are always short and never cut.
- It trims along edges, may roll up to 0.4 m over the rim of a bed, and backs out of a corner by itself while W is held.
- C on the seat shows the mower from behind, and C again goes back (`chase.ts`; a View button on phones). It starts from the seat (owner). Only the picture moves, never the eyes that the game counts with. `shadows.follows` keeps the closest sun map on the mower meanwhile.
- F on the seat starts a timed run of 90 seconds. Ground counts once per run, however short the grass is. `web/server/race.ts` has the rules, `web/src/race.ts` the corner.
- On the mower, a corner shows how much of our own lawn is mown. 95% really mown counts as 100%, and then what was missed fades away for everybody (floors, driveway, and deck do the same), and then there is a small celebration,
  without confetti under reduced motion. Only grass the mower can reach counts (`reach.ts`, `lawn.ts`; `own` and `shed_front` in `backyard.json`).
- It slides along what it touches. If it cannot move, F pulls it into the open yard, from the seat or beside it.
- It follows the ground with all four wheels, climbs edges up to 13 cm, and stays out of the planting beds, the play area, trunks, and everything solid. It stays where it is left.

## The shed's lock and the boiler

- The shed starts with a number lock. The code is on a yellow note in one of seven places (`HIDINGS`), never in the kitchen silverware drawer (owner), and both change with a reset. From inside the doors always open. It is
  only a game and says nothing about the real shed. `web/server/lock.ts`, `engine/lock.ts`.
- Cleaning the boiler has 13 steps and needs the wrench from the garage and the flue brush. Left half done, it starts over. `boiler.ts`.

## The ladder

- An extension ladder hangs on the back wall of the shed. E takes it. Both hands are full while carrying it. A drink, the tar can, the ball, or the frisbee can come along when climbing. It also
  reaches the roofs of both neighbors. Where an outline shows at an eave, E leans it
  there. Q lays it down. It stays outdoors.
- W and S climb. All roofs can be walked. The nook is steep, so walking there is slow. Balls roll off every roof, and only the frisbee stays. The porch roof cannot be reached because of the evergreens.
- Falls do no harm. Nobody can take the ladder while another visitor is on a roof. If it is gone, there is a way down at the low eaves.
- `ladder.ts` holds all of it. The eaves and slopes come from `house/house.json` through `slopes()` in `rooms/outside/room.py`. After changing a
  roof, run the tests `ladder` and `sight-yard`.

## Vacuum and pressure washer

- The vacuum stands in the primary bedroom, the washer in the shed (owner). E takes one, Q puts it back. The washer is wheeled to the driveway: E sets it up there and then
  turns the water on and off, and aiming at the machine offers to move it on. It also washes the deck, and stays out of the house. With a tool in hand, visitors cannot duck or use darts, PCs, the VR headset, or closets.
- `tools.ts` holds what both share, `washer.ts` the lance, water, and hose, `grime.ts` how dust and pollen look. `web/server/floors.ts` has the areas and all numbers.
- Only floor that the vacuum's head really gets to counts. `sweep.ts` has the one rule for the tool and the count.
- A new dusty room needs a line in `AREAS` and one in `FLOOR_CHORES`. Its floor material must start with `floor-` or `rug-`.
- A `tool` entry in `asset.json` names the parts and points of a held tool.

## Sound

- Water, TV, can, and switch sounds are original or CC0, and there is one mute control in the toolbar (M).
- The fans of both outdoor units always turn and hum quietly, slower with reduced motion.
- Steps, doors, chairs, birds, crickets, and close-up machines are CC0 recordings cut by `web/src/sounds/make.py`. Other sounds are made by code in `noises.ts`,
  in a worker. `LOUD` in `sound.ts` sets how loud each one is.
- `thing()` in `foley.ts` picks the sound of everything that opens and is not a door.
- `foley.ts` picks the step from the material under the foot. A new floor material needs a line in `FLOORS`.
- `hearing.ts` carries sound through the real doorways. `outdoors.ts` holds birds, crickets, and the breeze.
- Nothing sounds before the first key or click.
