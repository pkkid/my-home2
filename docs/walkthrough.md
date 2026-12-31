# Walking, doors, lights, and the time of day

How visitors move and what they can open and switch. `docs/features.md` has everything else they can do.

**Parts of this page are switched off for now** (`web/src/house.ts`, see `docs/code.md`): needs, chores, games, hiding poses, breakers, closets with outfits, the shed lock, the mower, and the car.
Where the text names a room or thing that is not in `docs/house.md`, it describes the sister house.

- First-person walking at the character's own eye height (1.71, 1.47, 1.67, and 1.39 m, `stature.ts`). Cameras and places are given for 1.65 m. Walking is 2.4 m/s and hurrying (Shift) 4.3 m/s:
  faster than life, because the owner found a natural pace slow. A subtle head bob follows the
  steps and is off with reduced motion.
- Keyboard and mouse on desktop; touch controls on phones. The game holds the mouse as shooters do:
  moving it looks around with no button pressed, Esc frees it, and a click takes it back. Esc also brings back the first screen, which
  lists all keys (owner). E uses things, N moves to the next time of day, and T shows the to-do list. Tab shows the needs, and held it gives a pointer. In development only, F1 sends a note to the agents
  (`docs/dev-notes.md`), and B turns moving furniture on and off. See "Moving furniture" below.
  V waves (a Wave button on phones). E at the button beside the front door rings, and everybody hears it.
  A tap on C ducks (a Duck button on phones). Held 0.4 s it goes lower, and held 1 s it lies down to crawl. C again stands up from any of them. Under low
  furniture visitors go lower by themselves, and they bow the head under a rail that only the eyes would meet (`BOW` in `player.ts`). X goes through the poses for
  hiding (a Hide button on phones while ducking). `POSTURES` in `engine/player.ts` holds them. H asks for hide and seek, joins, or stops.
  F does the second thing on offer: take a remote, or pull the mower free. Q puts down what is held, then gets up from a seat or bed. PCs, chess, and the telescope step back first. M mutes.
  Everything said about keys stands in `#words`, at the bottom center. New hints go in there, never at a place of their own.
  The only exceptions are a finished chore, which shows on a strip of paper in the middle, and the note with its stamp after the last one (owner). `praise.ts` has both.
- The bar in the upper right corner (`#bar`, `panel.ts`) holds the five needs (Tab), the to-do note (T), and the sound (M). The owner does not want rooms or times of day there.
  Holding Tab shows a pointer for it while the game keeps the mouse. It steps aside for hide and seek, the PCs, chess, and the telescope. Phones have no N key,
  so they get a small "Time of day" button beside Jump. They have no Esc either, so a small Menu button (`#rest`) shares
  the place of Wave and opens the same screen, with buttons for a finger instead of the keys.
- **On phones the view turns toward the finger** (owner): drag right to look right, drag up to look up. It does not pull the picture along like a map.
- Visitors cannot pass through walls or furniture. Stairs work smoothly in both
  directions. They step up at most 26 cm, so low tables and bed frames stop them. The deck is higher
  than that, so it has invisible steps along every edge without a railing.
- **Space jumps** (owner), about half a meter high; phones get a button. That gets over garden beds, borders, and low furniture, but
  not over a railing. Heads stay under ceilings, and nobody can land in a gap too narrow for a body. `LEAP` and
  `REACH` in `engine/player.ts` set the height. After changing them, run the test `walk`: it tries to jump out of every room.
- Ducking has two heights, `CROUCH` and `LOW` in `engine/player.ts`. Others see it through the eye height that is sent anyway, and `fold()` in `people.ts` makes
  the pose. After changing it, run the tests `walk` and `poses`.
- Start on the front walkway facing the house (`start` in the scene config).
- The menu after Esc has a list of places by floor, behind the button Places. A click jumps there once the room is loaded. The list is `places` in the scene config, the floors are `FLOORS` in
  `house.ts`. The bar in the upper right corner never shows rooms. Tests jump with `lab.world.loading.visit` and `lab.player.place`. Show loading progress and basic controls.
- **Visitors open things themselves.** See the next heading.
- Nobody walks into the pool: an invisible wall runs along the edge of the water, high enough that a jump does not help.
- The yard, deck, driveway, and front lawn are walkable. Invisible boundaries stop
  visitors at the property line and in the woods. `stops` in the scene config holds them, with the tree trunks and the steps to the deck. They come from the blockout.
- The yards of both neighbors can be walked too, up to the fences and hedges on their far sides, and so can the road and the front yards across it, up to the fronts of the houses (owner). Their houses, sheds, and garages stay
  closed. `plan.beside` in `house/layout/street.json` holds the limits and beds.
- Neighboring houses and the street are simple, believable background. No detail that
  identifies a neighbor.
- Now and then a cloud passes, a robin lands on the lawn, or a car drives by, and there are a few yellowish green fireflies at night. Keep them sparse. None come with
  reduced motion, and phones have no bird or car.
- Respect reduced-motion settings and offer a still-image fallback for devices that
  cannot run 3D.
- The build output is a static site. The only server code is the small service that lets visitors see each other
  (phase 9). Cloudflare allows at most 25 MiB per file, so the build stops if one is larger.

## Doors, closets, and appliances

| What | Starts | Can be opened |
|---|---|---|
| Front double doors, nook door to the deck, family room sliding doors | Closed | Yes |
| Doors between rooms, including foyer to garage | Open, except foyer to garage | Yes |
| All closets and the pantry | Closed | Yes. An open closet in the character's own bedroom offers that character's eight outfits (`closet.ts`). Everybody sees them. In the primary bedroom the front closet is `person-a`'s and the back one `person-b`'s |
| Kitchen fridge (fridge and freezer), beverage fridge, and oven | Closed | Yes |
| Garage fridge (fridge and freezer) and upright freezer | Closed | Yes. The upright freezer holds the popsicles |
| Microwave, toaster oven, and air fryer | Closed | Yes, for the snacks |
| Dart board cabinet in the garage, both doors together | Closed | Yes |
| Shed doors, both leaves | Closed and locked | Yes, once the number lock is open. Bare 2x4 studs and the parked mower inside |
| Shower doors and the tub curtain | Closed, curtain drawn back | Yes |
| Door to the basement (under the stairs, with the pet flap) | Closed | Yes. It opens into the passage |
| Overhead garage doors | Closed | Yes, with the two boxes beside the door to the foyer: right for the near door, left for the far one. 7 seconds. They go back up above a visitor or the mower |
| Shades, blinds, and curtains | Open | Yes, one at a time with E. Shared like doors. The side curtains in `bedroom-b` and `primary-bedroom` are fixed: only their blackout shades move |
| Patio umbrella | Closed | Yes. Aim at the pole to close it. Shared like doors |
| Dishwasher, washer, and dryer | Closed | Yes, for the chores |
| Kitchen glass, plate, and pot cupboards, and the top drawer right of the sink (silverware), and the right door under the sink, with the waste basket | Closed | Yes |
| All other cabinets, drawers, and appliances | Closed | Not in the first version |

- Within about 1.5 m and looking at something that opens, show a small prompt. Press E,
  click, or tap to open, and again to close. Nothing opens on its own.
- Two doors that would swing into each other never stand open together: the front doors and the foyer closets (`CLASH` in `house.ts`).
- The visitor starts outside, so the front door is the first thing they open. It must
  work perfectly and the foyer must already be loaded.
- Motion takes about 0.6 to 1 second, eases in and out, and follows the real hinge or
  track. Each double door leaf opens on its own.
- Swing direction follows the floor plan. Fridge and oven doors follow the real model.
- Closed doors block the visitor and open ones do not trap them: a door that would hit
  the visitor stops until they step back.
- Load the contents as the visitor approaches, before the prompt appears.
- Everything stays as it was left until the house has been empty for 5 hours or somebody uses the main breaker in the basement (`left.ts`, `home.ts`).

## Light switches and time of day

- Every wall switch seen in the videos is modeled where it really is and works.
- **A room's switch turns every light in the room on or off,** floor and table lamps included, as
  if they were plugged into switched outlets. If a room has several switches, they all do the same.
  Lights outside the room (porch, path, stairs, closets) get their own lever.
- **In every room with a ceiling fan, the main switch plate has a second lever for the fan** (owner). Fans start off, spin
  slowly, about 50 turns a minute, and coast to a stop. The light on the fan follows the light lever.
- Each lamp can also be turned on or off at the lamp, whatever the wall switch says. The next use
  of the wall switch sets every light again.
- The light on a garage door motor comes on for 30 seconds when its door starts to move (`with` in `lights.json`). The strip in the dart
  cabinet is on while it is open. The garage lantern has its own switch at the light.
- The panel in the basement has a breaker for each room. A room without power has no lamps until its breaker is on again. The main breaker resets the house. Rules in
  `web/server/power.ts`, picture in `breakers.ts`.
- Which lights belong to which switch is listed under `switches` in the scene config.
- Same prompt and controls as doors. The switch visibly flips, with a soft click if the site
  has sound. Bulbs warm up and fade over about 0.1 to 0.2 seconds.
- A light that is off looks off: dark bulb, unlit shade, no leftover glow on the wall.
- **A day in the house takes one real hour** (owner). The real clock says where in it we are, so everybody who comes at the same moment finds the same time of day, 24 days for each real one. `clock.ts` has the hours at
  which each time of day begins. The light then changes within 45 seconds (`DUSK` in `day.ts`), slowly enough that nobody sees it happen.
- N goes on to the next time of day right away, from Early morning to Daytime, Night, and around again, and moves the visitor's own clock along. Chores keep their real days.
- In tests and pictures the day stands still at 7:00 (`halt` in `web/tools/browser.mjs`), unless the address has `passes` in it.
- Each time has its own starting lights (`on_at` in `house/lights.json`; after a change run `run.sh whole` and pack, no baking). Once a visitor uses a switch, that light keeps
  their choice when the time changes.
- The sky, sun, windows, yard, and background houses all follow the time of day.
- At night the sky is shown darker than the light it throws (`shown` and `stars` in the scene config), and what only the moon lights loses
  most of its color (`moon` in `output.ts`), as for a real eye. `natural` is the share of sky and moon light left outdoors, and `moon` the color of direct
  moonlight, both live. Rooms keep all of theirs. To make the night darker, change these and `shown`, not the exposure, or the lamps get dim too.
  Lamps light nothing past the outdoor probes.
- At night, lit windows glow from outside and reflect the lit room from inside, and the yard is really dark away from lamps, only just readable. Someone who turns off every light
  can still find their way.
- **Clocks tell the simulated time.** Every clock in the house, with hands or digits, shows the same
  time, including the displays on appliances. Each time of day starts at a set hour that suits its
  sun height: Early morning 7:00, Daytime 2:00, Night 10:00. That is where N takes them. Otherwise they
  run 24 times as fast as a real clock, with the day. After N, the hands sweep forward to the new time during the fade.
  The start hours live with the times of day in the scene config. The hour never depends on where the visitor lives.
- TVs and computer monitors start off. Visitors can turn on TVs (see below).
