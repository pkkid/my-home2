# Chores and everyday life

The plan is for everyone to maintain one shared house across visits. The
activities and needs below are design ideas, including some already in the game.

Visitors can look around, do a job, or spend the afternoon playing darts while
somebody else vacuums. The fun is in how much of an ordinary task you can do
yourself. A clean stripe through the driveway is its own reward. Skip the points,
coins, and confetti.

## Five needs to try

Give each visitor their own five bars. A full bar always means you're doing well.
These are suggested labels and ways to fill them.

| Bar | What brings it down | What brings it back up |
|---|---|---|
| Fullness | Hunger builds between meals. | Eat a snack or cook and eat a meal. |
| Hydration | Thirst builds throughout the day, faster during sweaty work. | Drink water, also from the dispenser in the nook, or grab a soda from the beverage fridge. |
| Cleanliness | Plan on a daily shower. Dirty or sweaty jobs can make another one worthwhile. | Shower or take a bath, with soap. Water alone only relaxes. Washing your hands with soap helps a little after a dirty job. |
| Energy | Sleepiness builds while awake and comes on faster at night. | Sleep once a day. A nap helps for a while. |
| Relaxation | Restlessness or anxiousness builds after a long stretch without a break. | Watch TV, play a PC game, listen to music, play the piano, or throw darts. |

### What happens when nobody cares for them

Mild and silly, never a dead end, and gone as soon as the need is met. `web/src/woes.ts` shows it, and all numbers are in `web/src/needs.ts` (`WOES`, `BLADDER`).
A need that nobody cares for is low after 20 to 26 minutes and empty about 8 minutes later.

| Need | Low | Empty |
|---|---|---|
| Fed | The stomach growls | No hurrying and no jumping. The third try within 5 seconds jumps anyway |
| Hydrated | A dry cough | Hurrying lasts 3 seconds, then 5 seconds out of breath |
| Clean | Smudges on hands, arms, and clothes. Below 15%: a greenish smell and footprints indoors | Flies with a quiet buzz |
| Rested | Yawning | Heavy lids, slower walking, and nodding off for a moment on a sofa or bed |
| Relaxed | A grumbling line now and then | A slightly shaky hand, and doors that slam |

- None of it happens on the ladder, a roof, or the mower, in any game, at the PCs, the telescope, or in the VR headset, and none at all on the tour. Smudges stay.
- Others are told one small number: how dirty somebody is, and whether the hands are clean.
- **The bathroom** is no sixth bar. A small icon appears beside the five, at most once in 25 minutes, and pulses after 4 more. Then steps are short and slow until the visitor
  has sat on a toilet for 4 seconds. A dry line reminds whoever does not flush. Clothes never change.

### How the needs could fit a visit

- Start visitors comfortable enough to tour the house. Let people keep exploring
  even with an empty bar.
- Keep needs personal. One visitor can go to bed while
  another stays up to finish the laundry.
- Decide how long a day lasts before tuning the bars. Visitors can already
  switch freely between morning, afternoon, and night. One option is to count
  time spent playing and let nighttime increase sleepiness only while it lasts.
  Switching to the night view would never instantly cost a day's energy.

### The panel on the screen (approved by the owner, December 2026)

- **A small bar in the upper right corner:** five icons with a ring around each that
  shows how full the need is, a to do button with the number of open chores, and the
  sound button. A low need turns orange.
- **Tab** opens the larger bars, which are named Fed, Hydrated, Clean, Rested, and Relaxed.
  A low one says what helps.
- **T** shows or hides the **fridge note**, a paper note with the 5 most worthwhile chores.
  **More** opens all of them on a larger sheet, sorted by place.
- **Hold Tab a little longer for a pointer** to click any of it. The view stops turning meanwhile. The game
  draws the pointer itself and keeps the mouse. Phones just tap, and the note starts hidden there.
- Panels fade in and out. The note slides down when the needs open above it, and never jumps.
- **Order of the note:** half-finished jobs and what is close by first, then what needs
  doing most. A chore leaves the list when it is done, for everybody.
- It steps aside for hide and seek, the PC games, and the telescope.

### How activities affect more than one need

- Mowing makes you sweaty, thirsty, and tired. You can sip a soda as you mow.
- Soda restores hydration. If we try bladder comfort, it drops a while later.
- Listening to music while cooking improves relaxation as you make dinner.
- Exercising on the elliptical leaves you tired, hungry, thirsty, and sweaty.
- Watching TV in bed when you're sleepy might lead to dozing off.
- Coffee gives you a temporary energy boost but makes it harder to fall asleep.

Keep the effects mild. Getting distracted while pressure washing the driveway
should never end a visit because a bar ran out.

## Activities

### Yard and outside

- Mow the lawn and leave stripes that follow the mower's path.
- Trim grass around trees and garden beds with a string trimmer.
- Water the vegetable garden, pull weeds, and harvest vegetables.
- Pressure wash the driveway and deck, revealing a clean strip with each pass.
- Clean the grill and sweep the porch.
- Take the garbage to the curb.
- Refill the bird feeder and clean the gutters.

### Kitchen

- Make coffee and breakfast.
- Cook dinner from ingredients in the fridge, following the steps of a recipe.
- Load, run, and unload the dishwasher, or wash dishes by hand.
- Wipe down the counters and clean the microwave.
- Take out the trash and replace the paper towel roll.
- Restock the beverage fridge.

### Cleaning and laundry

- Vacuum up debris and leave directional lines in the rugs. Empty the vacuum.
- Mop the floors and dust the furniture.
- Clean windows and mirrors so the view gets clearer with each pass.
- Scrub the toilets and make the beds.
- Wash, dry, fold, and put away laundry. Clean the dryer lint trap.

### Home maintenance

- Change the HVAC filters and replace the refrigerator water filter.
- Change light bulbs and replace batteries in smoke detectors and TV remotes.
- Unclog a drain, tighten a loose cabinet handle, and oil a squeaky hinge.
- Clean the ceiling fan blades.
- Reset a tripped circuit breaker.

### Fish and houseplants

- Feed the fish and watch them come up for food.
- Clean the aquarium glass and do a partial water change.
- Water the houseplants, trim dead leaves, and watch thirsty plants recover.

### Personal routines

- Shower, brush your teeth, use the toilet, wash your hands, and get dressed.
- Exercise on the elliptical.
- Take a nap or go to bed for the night.

### Left out of the small chores for now

- Empty the vacuum: there is no trash can indoors, and the vacuum stays inside.
- Mop and dust: too close to the vacuum to be fun again.
- Microwave, toilets, and paper towels: one click each without a new and good hand movement.
- Bird feeder: there is none in the yard, so the owner has to want one first.
- Batteries, a clogged drain, a loose handle: nobody can see what is wrong before or what is better after.
- Fan blades: need the ladder indoors.
- Dead leaves: belongs to watering the plants, and needs leaves that can be taken off one by one.

## How much detail makes a chore fun?

Consider changing an air filter. This example assumes a filter behind a return
grille and spares in the garage. Confirm the real setup before modeling it.

1. Find a replacement filter in the garage.
2. Carry it to the return vent.
3. Open the grille.
4. Pull out the old filter.
5. Check the airflow arrow on the replacement.
6. Slide the new filter in facing the right way.
7. Close the grille.
8. Throw the old filter away.

The visitor can walk away halfway through. With shared chores, somebody else
could come along and finish the job.

## One shared house across visits

Chore progress should survive a reload and an empty house. If someone mows
half the lawn and leaves, tomorrow's visitor can see where the stripes end
and finish the other half. Save the condition of the house without recording
who did the work. Each visitor's needs end with their visit.

Jobs return gradually as real time passes, even when nobody is home. Grass
grows, dust settles, laundry piles up, and filters get dirty. Changing the
view from morning to night or taking a nap shouldn't advance chores for everyone.

**Built so far: the lawn, the needs, watering the houseplants, feeding the fish, clean aquariums, the dishes, the laundry, clean windows and mirrors, wiped counters,
made beds, dinner, the yard, and the small chores.** The service keeps the cut grass with its stripes. Mown
grass is overgrown (20 cm, with dandelions and violets) after 14 days without a cut and counts as mown for 5 days.
All these numbers are at the top of `web/server/lawn.ts`. All numbers of the needs
are at the top of `web/src/needs.ts`.

**The small chores** are in `web/src/upkeep/`, one file each, and their days and numbers in `web/server/upkeep.ts`: sweep the porch (7 days), fill the
drinks fridge (8), clean the lint screen of the dryer (9), clean the grill (12), change a light bulb (25), and oil a squeaky door (30). Which lamp and which door it is, the lot
decides anew each time. The lamp really stays dark and the door really creaks, for everybody. The broom is in the right foyer closet, the wire brush hangs
on the grill, the new cans are in printed 12-packs piled up beside the freezer in the garage (owner; the box is drawn by `carton.py` in `materials/label-food-fridge`), the bulbs on the corner shelf of the garage, and the oil can on its workbench. Everything is made by code, so nothing needs a build or a bake.

**Scrubbing with the eyes close** is `web/src/upkeep/scrub.ts`: the grate of the grill and the soot in the boiler. The mouse or a finger moves the brush, dirt goes only where it was, stubborn
spots take more passes, and below a tenth the last bits fade. A new one needs a `Surface`: where it is, where the eyes go, how the hand holds the brush, and `wear()`, which shows what is left in every square.

**Watering is done after any 5 of the 8 houseplants** (owner). `enough` on a chore in `web/server/housework.ts` says how many of its numbers must be at 0, and the note then counts them ("3 of 5"). Only whoever holds the can sees the blue
drops over thirsty plants.

**When a floor, the lawn, the driveway, or the deck counts as done, what was missed fades away**, for everybody, and the service keeps that part as done (`finish()` in `web/server/strips.ts` and `cut.ts`). The lawn needs 95%, and the chore ends when the mower stands in the shed again.

**Cleaning the aquariums** (7 days) is `aquarium.ts` and `tank.ts` in `web/src/housework/`, with its numbers and rules in `web/server/aquarium.ts`. The front glass of both tanks is wiped with a magnet: the eyes
go close, and the mouse or a finger moves it. The page keeps a fine picture of what is wiped and shares it as coarse squares. The large tank also gets new water. The white bucket with the hose stands in the left foyer closet:
let a quarter run into it, empty and fill it at the kitchen sink or the tub in the hall bath, and pour it back. The surface, the bright line on the glass, and the fish (`Shoal.lower`) move by code, so the assets stay as they are.
After changing `aquarium-planted-75gal` or `aquarium-planted-small`, check `PLACES` in `aquarium.ts` and run the test `upkeep`. The parts it looks for are `glass-front`, `glass-edges`, `water`, and `lid-front-right`.

**For the visitor only,** in `web/src/upkeep/`: coffee from the machine (energy), brushing teeth at both bathroom mirrors, and the elliptical in the craft room, which makes
tired, sweaty, thirsty, and relaxed. A and D are its steps. `elliptical.ts` cuts the moving parts out of the joined room while somebody trains. After changing that asset, check the measures at its top and run the test `upkeep`.

**Try one in the dev server:** `lab.chores.work('grill', -1)` in the console puts it on the list.

### Things that stay as they were left

Doors, shades, fires, tools, the mower, games, and everything somebody carried away stay as they are when the last visitor leaves. After five hours with nobody in the house, all of it goes home.
While people are there, a thing that nobody touched for five hours goes home by itself once nobody is near it. The main breaker does the same at once, at most every ten minutes. It leaves alone what is
in a hand, a game or ride that is going on, mown grass, and chores. Only when every chore is done do they all start over with it, and then it works without the ten minutes. Lights, TVs, and water belong to each visitor and start fresh. The rules are in `web/server/left.ts`, and going home is in `web/src/engine/home.ts`.

How to add something with a state and a way home:

- **Something fixed**, such as a lever or a box that opens: `world.shared.set('fuse-box', { start: '0', news: () => [+open], hear: v => { ... } })`. `start` is what it says at home, and the breaker
  calls `hear` with exactly that. Nothing else is needed.
- **A door or lid** in `opens` works by itself.
- **A thing to carry** in `carry`, or one with `hold` in its `asset.json`, works by itself too, under the name `thing:<item>`.
- **A tool** extends `Tool` in `tools.ts` and says in `spot()` and `lie()` how it lies on the floor.
- **Something new that one can hold** and that is none of these: add a line to `HELD` in `left.ts`, so that it goes home when its holder leaves the house.
- **Something the service itself decides**, such as the numbers of a lock: give its part of `condition.ts` a `renew()`. It runs at every reset. A part of the page that a reset brings back also needs `away()`,
  or the empty house does not wait for it. An undo in `hands.run` must also handle a thing that is still held, because `carry.home` ignores it.
- **A game** says in `playing()`, `stays()`, and `rest()` what is left of it, see `play.ts`.
- The breaker panel calls `world.home.reset()`. `world.home.told.push((by, dark) => ...)` hears of it in every page, `dark` being the milliseconds without light and sound, and
  `world.home.refused.push(seconds => ...)` hears that it is too early.

- **The tools of the chores** go home much sooner: after 5 minutes with nobody within 9 m of them. `TOOLS` in `left.ts` lists them, so a new tool needs its name there. Without the service, `web/src/upkeep/toolbox.ts` does it.
  They are also only put down where they can be seen from several sides (`wary` in `landing.ts`), not behind boxes on a shelf. Two spare wrenches lie in the red tray on the workbench in the garage.

### Everything done, and everything again

- One hour after the last chore of all, every chore starts over, also with nobody there. They come back over about a minute, with two or three of the rare ones (`RARE`), never the same set twice in a row.
  While something is left to do, every chore keeps its own days. `web/server/round.ts` has the rules, and the note says when it will be.
- A finished chore shows on a strip of paper in the middle of the picture. What somebody else finished shows smaller at the left edge. After the last one the note gets a stamp, there are fireworks over the woods, and a sign
  stands on the front lawn until everything starts over. `web/src/praise.ts` runs all of it. A new chore needs nothing for that. `OWN` there has lines for one chore only, and `web/src/lines.ts` the others.
- **Try it in the dev server:** `lab.chores.finished({ id: 'dishes', name: 'Do the dishes', mine: true })` and `lab.chores.party()`. The sign needs `lab.chores.turn({ left: 3000, back: false })` too.

### The log book in the shed

A ringed notebook lies on a small shelf between the doors and the front window of the shed (item 209). When the lawn is done and
all of the celebration is over, it opens by itself and asks for a name. It waits while the visitor drives, plays, or writes
somewhere else. "Not now" is fine: the right to sign stays until the visit ends or the lawn is due again, at the book in the shed.

- **Who may sign:** whoever mowed the last piece and at least 5 m of the lawn in this visit, and everybody else in the house who
  mowed at least a tenth of it. There must be at least 300 m of stripes on the lawn. Once per finished mowing. These numbers are at the top of
  `web/server/logbook.ts`.
- **What is kept:** the typed name and the day it was mown, nothing else. A day begins at 06:00 UTC, so that an evening in
  America counts as one day. Names follow the rules of the lists of the best (`names.ts`).
- **It stays forever.** It is not part of the condition of the house, so neither the five empty hours, the main breaker, a new round, nor a new
  release touches it. Each page has 10 lines and is stored by itself under `logbook/`. A page that cannot be read is never overwritten: the
  book goes on with a new one.
- **Reading:** E at the book. A and D, the arrow keys, clicks, and swipes turn pages. The page gets them one by one from
  `/logbook?page=3`, which answers everybody, so "Just looking" can read, too. Page 0 is the last one.
- **To take a name away** (owner): `node web/tools/scores.mjs <host name> book` shows all pages, and
  `node web/tools/scores.mjs <host name> book 2 7 "the name"` removes line 7 of page 2, if that name stands there. The lines below it move up. It
  needs the same Cloudflare sign-in as the lists of the best.
- `web/src/logbook.ts` shows the book, `web/src/paper/book.py` draws its paper and the cover of `assets/log-book-ringed`. In
  development, `lab.book.hear({ may: true, now: true })` in the console shows how it asks.

### Small things anybody can take

`"hold": { "kind": "thing", "say": "frog" }` in `asset.json`, together with `"loose": true`, lets visitors take it. Kinds: `thing`, `book` (flat), `armful` (both hands), `soft` (pillows), and `lying` (pictures and
the like, which lie on their back elsewhere). Build and bake the room again afterwards. Nothing that carries something else can be taken. In the packed room these things stay joined, and `small.ts` cuts one out when somebody takes it.

### How to add a chore

1. **Describe it** in `CHORES` in `web/server/chores.ts`: `id`, `name`, perhaps a `short`
   name for the fridge note, `group`, `place`, and `needs`, which is what the whole job
   does to whoever does it. `place` is an id from the `places` of the house (`kitchen`, `foyer`,
   `deck`, `front`) or `yard` for all of the outdoors. The note, the sheet, and the number in the
   bar then show it by themselves, so add it only when it can really be done.
2. **Say how it is kept** with `keep`. `days` is how long a finished chore stays off the
   list. The mess grows slowly, and after twice as long it is as bad as it ever gets. That is also
   how a fresh house looks. `most` holds up to 16 numbers of its own, such as `[6]`
   for six dirty plates. They start at that number and grow back to it. The service does the rest:
   saving, time, limits, and damaged data. `clean: true` is for a chore that a fresh house has already
   done, such as made beds: its numbers start at 0 and grow from there.
   `spare` is how many numbers visitors change that do not grow, and with `tidy: true` they go back to 0 when the chore is due again.
   `later: true` lets a fresh house start somewhere between a quarter done and finished, so that a new chore does not crowd the note. `picks: [8]` is a number that
   the lot decides anew each time, such as which lamp burned out. `step(state)` gives a chore another name while it is under way: what is to be done next, and a short form of
   at most 32 characters, or null for the usual name. Use it where a chore has several parts in different places. A finished chore always has its usual name. If the place is not to be given away, `place: 'house'` only says that it is indoors.
3. **Do it:** `chores.work('dishes', 0.1)` from `web/src/chores.ts` whenever the visitor
   finished another tenth. It may be called in every frame. A changed number of its own goes along:
   `chores.work('dishes', 1 / 6, [[0, plates - 1]])`. Everybody sees it at once, and the
   needs follow. Without the service it works alone.
4. **Show it:** `chores.state('dishes')` is `[done, stage, ...own numbers]`, with stage 0 for waiting, 1
   for begun, and 2 for finished. Read it when it can have
   changed, about twice a second, and never keep a second copy. It also changes by the hand
   of others and with time. While somebody is on the tour of the clean house it always says that all is done.
5. Something that helps a need without being a chore calls `needs.did('sip')`, or adds a line to
   `doing()` in `web/src/living.ts`. New kinds go into the tables at the top of `needs.ts`.
   `needs.give('fed', 0.1)` does the same for a single number.
6. Run `node web/tools/test.mjs rules`. It checks every entry in `CHORES`.

A chore that cannot be told in a few numbers, like the stripes of the lawn, brings a class of its own
(`web/server/condition.ts`), has no `keep`, and says how far it is with `chores.measure(id, share)`.

### The chores indoors

Plants, fish, dishes, laundry, glass, counters, beds, and dinner are in `web/src/housework/`, one file each, and all their numbers
are at the top of `web/server/housework.ts`. What helps to build another one:

- `Several` in `task.ts` is for a chore made of several things, one number for each: `need(i)` and `done(i)`.
- `world.offers` asks each chore what it offers where the visitor looks. It gets the point, so a
  spot in the sink or in a drum works too. `world.carry.hints` says what to do with the thing in the hand.
- `world.doing` is the visitor's hand (`engine/hands.ts`). `carry.stow` puts a thing into a rack or a drum.
- **Plants:** `"tend": 1` to `8` in a layout marks a plant that droops. Its green must not be in the light
  map, and the build says so if it is.
- **Laundry:** one number counts the steps from the basket to the folded stack. The machines run `CYCLE`
  seconds in everybody's house. If whoever started one is gone, somebody else's page ends it.
- `"free": true` beside `opens` in `asset.json` is for low doors in narrow places. They never wait for a visitor.

**Dishes and food.** What `state` of a glass, bowl, or pan says is in `web/src/engine/tableware.ts`. Everything a visitor eats or drinks from becomes dirty (`SPARE` in `housework.ts`: numbers that start
at 0 and grow only by use), is rinsed at the sink, washed in the dishwasher once it is closed, and put away. `Dishes` has the places in the rack and the cupboards, `Meals` pours and serves.
A chore that cooks can take the steel pan and the pots from the cupboard under the counter (kind `pan`), and calls `soil` for what it used.

**Windows, mirrors, and counters** (every 8, 5, and 2 days). One number for each room with windows, each mirror, and each stretch of counter. `film.ts` lays a thin sheet in front of the glass or the stone while
it is dirty, and takes it away when it is clean. E wipes once, from side to side and down, and the film goes where the cloth has been. One pass is always enough, and all panes of one window are cleaned together (owner). `PANES` in `wiping.ts` lists the panes.
Windows are cleaned from inside only. Glass is reached from 2.35 m, with nothing in the hand.

**Beds** (every 3 days, or as soon as somebody lay in one). `beds.ts` only moves the points of the cover that is there, so its light stays valid. How the cover is pushed down and where its folds run is worked out from `LAYS`, which also
says what lies on the bed and must stay where it is. If a plush or pillow moves in the layout, change its rectangle in `calm`. E makes the bed, and F lies down on it instead.

**Dinner** has no entry on the note, because nobody has to cook. It fills Fed and Relaxed. The steel pan from the cupboard goes on the stove, then three eggs from the fridge, then the peppers. It sets by itself after about
25 seconds, sooner if somebody shakes the pan, and never burns. Cheese is extra. A clean plate in the hand is filled at the stove, twice per pan, and eaten in six bites. Pan and plates are dirty then and belong to the dishes.
The code is in `dinner.ts`, and what each `state` looks like in `assets/pan-saute-steel` and `assets/plate-dinner-white`.

### Resetting a breaker, and brushing out the boiler

- About every 14 days one breaker trips by itself, never where somebody is and never during hide and seek. Its
  room has no power until somebody goes down to the panel, moves the breaker off, and then on. `web/server/power.ts` has the rules.
- Every breaker has its number beside it. The list on the door is level with them (`TOP`, `ROW`, and `COLUMN` in `breakers.ts` must fit `assets/electric-panel-gray/build.py`) and marks the line of the one that is aimed at.
- The big breaker is `world.home.reset()`, see "Things that stay as they were left". It also switches every breaker on and gives the
  shed lock its next code. A boiler that lies half open is closed again, and that chore starts over.
- **Boiler:** one number counts 13 steps: off, four nuts loose, cover open, brushing, cover shut, four nuts tight, on again. It is due
  every 30 days. The wrench hangs on the garage pegboard, two more lie in the red tray on the workbench, and the brush hangs beside the boiler.
- The shed has a lock with three numbers. The code is on a yellow note somewhere in the house, and both change with
  every reset. Mowing the lawn and washing the driveway need the shed. From inside, the doors always open.

### The 3D printer in the office

E prints, F goes through what it can make: a whistle, a spinning top, a robin, and a flower pot, all in the purple of the spool beside it. After a minute E takes it out.

- `web/src/upkeep/prints.ts` holds the four shapes, as lines around a middle for every height, so they can be shown layer by layer. A new one is one more line in `prints()`.
- `web/src/upkeep/printer.ts` runs the machine. It cuts the bed, frame, head, and door out of the joined room while it works, as with the elliptical. After changing the asset `printer-3d-enclosed`, check
  its measures (`BED`, `NOZZLE`, `HINGE`, `what()`) and run the test `upkeep`.
- The frame with the head comes down by 8.5 cm to print. At its real height, the window's edge would hide the thing. The lamp in the printer lights only what is inside it.
- **At most 6 things** (`POOL`). For the next one, the thing printed longest ago disappears, unless somebody holds it. All of them go with the 5 hours or the main breaker.
- Everybody sees it print, and whoever is there finishes what somebody else began. Without power in the office it waits.
- E blows the whistle, and others hear it. E sets the top spinning on whatever is in front of the visitor, for 13 seconds.

### Washing the driveway

The pressure washer is kept in the shed, and its hose is about 20 m long, so the visitor brings the machine along.

- E in the shed takes it by the handle, and both shed doors open. It is wheeled like a hand truck, leaning on its two wheels.
  Things in its way stand it up and then stop the visitor. It stays out of the house.
- On the driveway, E sets it down there and the lance comes into the hand. E turns the water on and off. Whoever
  aims at the machine can take it by the handle again and move it on.
- Q puts it back only close to its place in the shed. Anywhere else it stays standing right there, also after a jump to another room. When its holder leaves the house, it goes home.
- Its place on the driveway is part of what the service passes on, so somebody who joins later sees it there too.
- The code is in `web/src/engine/washer.ts`, and what it shares with the vacuum in `tools.ts`.

### Washing the deck

- The same pressure washer, set up on the deck or on the grass around it. The boards carry a greenish film that comes off in strips.
- `AREAS` in `web/server/floors.ts` holds the area, `deck` in `grime.ts` the look, and only what the water reaches counts (`wets()` in `washer.ts`).

### The chores in the yard

`web/server/yard.ts` has every place, how often each comes back, and what its numbers mean. How they look and work is in `web/src/yard/`. Their things are made by code from
materials that are there anyway, so they add nothing to the download and lie in no light map. During the tour nothing of them shows.

- **Leaky roof** (about every 6 weeks): water drips into a bucket in one of seven rooms, below a damp spot. Shingles stand up on the roof right above. Lean the ladder there, bring the can of
  roof tar from the shed or the workbench in the garage, and spread it. The tar stays until the next leak. What the lot decides, here the room and the place of the can, is `picks` in `Keep`.
- **Gutters** (about every 3 weeks): the front eave of the garage and the back eave of the nook. A hand scoops them out from the ladder or from either roof, about a meter to each side. The nook is steep, but whoever steps onto it stays there.
- **Lost toy** (about every 10 days): a baseball or an orange frisbee lies in plain sight in a front yard next door or across the street. A frisbee may also lie on the front slope of a roof next door, where the
  ladder reaches it. Balls never stay on a roof, thrown ones roll off, too. The note says which toy it is and where, and it glints now and then for whoever is within 9 m (`marks.ts`). It counts when whoever fetched it has it back in
  our yard, carried or thrown. At home both lie on the shelf in the garage and can be thrown for fun at any time (`flies` in `carry.ts`, `toss.ts`).
- **Vegetable beds** (about every 3 days): dry beds droop (`beds.ts`) and want the watering can, which can also be filled at the tap behind the house. Weeds are pulled by hand. What is ripe goes
  into the basket from the deck, and it counts when that stands in the kitchen.
- **Garbage bin** (about every 6 days): it stands behind the garage. Wheel it to the curb beside the driveway. A glowing square on the ground shows whoever holds it where it goes, there
  and back. About 20 to 25 seconds later a garbage truck drives up, tips it with its arm, and leaves. Then it has to come back. The bin is a `Tool` like the vacuum. `truck.ts` drives the truck: the visitor with the lowest number
  leads, the others follow. It stops for people, the mower, and the ladder, and the arm waits while somebody stands in its way. If the bin is taken away before, it drives on.
- **Propane** (about every 24 days, or when it is used up): the small tank of the grill or of the fire pit runs out, and that one does not light until the tank is changed. Two full ones stand beside the large white
  tank at the corner of the house. Seven steps, told on the note: shut the valve, take the hose off, change the tanks, hose on, valve open, and bring the empty one back. At the fire pit the box over the tank comes
  off first. A tank lasts 45 minutes of fire or 12 burgers. `propane.ts`, and the numbers with all others in `yard.ts`.
- **S'mores** (about every 5 days): it counts when somebody at the fire pit has a finished s'more in the hand. Nobody can sit there before the cushions are out: four trips with two each from the pile in the craft
  room, a tenth of the chore per pair. The note does not say so. When it is due again, the cushions are back on the pile. `cushions.ts`.
- **The mail** (about every 2 days): the mailbox door hangs open a little and mail looks out. E takes the whole stack, eight pieces, three to five of them real. It is sorted at any table, counter, or bar with room for two
  piles: left to keep, right for junk. The good mail goes into the upper wire basket in the foyer and the junk into the waste basket under the kitchen sink. Junk is refused at the wire basket, and real mail lies on top
  of the waste until somebody fishes it out. Other visitors see the stack in the hand, but not the pieces on the table. `web/src/mail/`, rules in `server/mail.ts`, test `mail.test.mjs`.
- A drink, the tar can, the ball, and the frisbee stay in the hand on the ladder (`climbs` in `KINDS`).

### Vacuuming

- Only floor that the head can really get to counts. The head in the hand and the count use the same rule, `web/src/engine/sweep.ts`: a clear way from where somebody can stand, and a tube that touches nothing.
  Under a bed or a dresser on legs, the tube comes down lower.
- `ENOUGH` in `web/server/floors.ts` of that counts as all of it. From 70% on, the dust that is left shimmers a little for whoever holds the vacuum.

**The tour of the clean house** is "Just looking" on the first screen, also for somebody who waits outside
a full house. They walk alone, every chore is done, the lawn is mown in stripes, and nothing they do is told
to anybody. A new chore has to show its clean state while `chores.tour` is on.

### Used until the owner says otherwise

- Most jobs come back after 2 to 3 days, the lawn after 5.
- The house gets only lightly messy, however long nobody visits.
- The first screen offers the clean, staged house to somebody who only wants a tour.
  That never resets anyone's work.
- First jobs: vacuuming, dishes, laundry, watering plants, feeding the fish, and
  pressure washing the driveway.

## Rules for needs and chores

Needs are personal and never sent. `needs.ts` has all their numbers, and `living.ts` watches what the visitor does. `woes.ts` shows what low needs do, with its numbers in `WOES` and `BLADDER`. With nothing left of food, drink,
or sleep for two minutes, visitors faint for a few seconds. A new game, ride, or close-up job
must be added to the list in `activities.ts`, but only while the visitor is really at it: a kept seat at a table does not count. `engine/smudge.ts` and `stink.ts` show dirt, footprints, and flies, and others get only one number for it. Run the test `woes` after changes there. Toilets are seats
made by code: E sits, F or the lever flushes, and characters stay dressed. Chores are shared and kept by the service
(`web/server/chores.ts`, `web/src/chores.ts`). Show only chores that really work, and let the note give nothing away that is fun to find out, such as the locked shed or which roof the frisbee is on (owner). One hour after all of them are done, all start over (`web/server/round.ts`), or at once with the main breaker, which leaves chores alone while any is left to do (owner). Tools for chores go home after 5 minutes alone
(`TOOLS` in `left.ts`): a new tool needs its name there. What the lot decides about a chore is `picks` in `Keep`. `step` in a chore of `CHORES` changes a chore's name while it is under way. The garbage bin is a tool of kind `bin`, and
`web/src/yard/truck.ts` lets the garbage truck (`garbage-truck` in `street.json`, parked unseen behind the bend like the passing car) empty it. See "How to add a chore" above.

The owner wants shared chores to persist between visits. Save the condition of the house, including partially mown grass,
even when the last visitor leaves. Keep needs personal to each visit. See `docs/chores.md` for ideas and open questions.

The indoor chores (plants, fish, dishes, laundry) are in `web/src/housework/`, and all their numbers are in `web/server/housework.ts`. The washer and dryer run on
when the visitor walks away. `carry.stow` puts a carried thing into a rack or drum, and `world.offers` adds something to do with E.
Windows, mirrors, and counters get a thin film (`film.ts`, `wiping.ts`): one pass always cleans it, and all panes of one window count as one (owner), beds move the points of their cover (`beds.ts`), and dinner is cooked in the steel pan
(`dinner.ts`). `clean: true` in `Keep` is for chores that a fresh house has already done.
Scrubbing with the eyes close is `upkeep/scrub.ts`; a new one needs a `Surface`. `enough` on a chore says how many of its parts must be done, and `world.putting.absorbed` lists the moments without a
put-down outline.
The small chores (porch, grill, drinks fridge, lint, light bulb, squeaky door), coffee, brushing teeth, and the elliptical are in `web/src/upkeep/`, with their numbers in
`web/server/upkeep.ts`. All of it is made by code. `later` in `Keep` spreads the chores of a fresh house. On the walker, A and D are steps in turn, and it wants to be brought up to speed slowly (owner). `stride.ts` has the rules, and its display shows speed and distance. `elliptical.ts` cuts its moving parts out of the room, so check its
measures and run the test `upkeep` after changing that asset.
A whole mile there gives a golden crown and golden shoes until the visit ends. `web/server/mile.ts` has the rules, `web/src/mile.ts` the cheers and the list of the fastest, and
`engine/crown.ts` the crown, fitted to each head. `plates` in `PersonState` puts feet flat on something that moves. `party()` in `party.ts` shows one line and paper bits. A canvas that becomes a
texture needs `willReadFrequently`, or it can stay black. In `scores.ts`, `later` in a rule lets a name be sent after getting up.
Cleaning the aquariums is `aquarium.ts` and `tank.ts` in `web/src/housework/`, with its rules in `web/server/aquarium.ts`. The water line, its bright edge, and the fish move by code.
After changing an aquarium asset, check `PLACES` in `aquarium.ts` and run the test `upkeep`. A chore that needs the eyes close to something and the mouse for itself sets
`world.closeup` (`Closeup` in `controls.ts`), once when it is made: the one that is busy gets the controls.
**The mail** is in `web/src/mail/`, its rules and all pieces are in `web/server/mail.ts`. It is sorted at the dining table, the nook table, the bar, and the counters, not at the coffee table (owner). There are 69 pieces, dealt like a deck of cards, so that nothing comes twice
in seven deliveries (`paint.ts`, `more.ts`, drawn with `ink.ts`). Senders are made up, and
no piece shows a real name or address. `note: true` on something to do with E means that it only says something.
