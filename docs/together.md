# Visitors together

Read this before changing the service, the first screen, voices, or anything that others see.

Phase 9, but build doors, seats, and characters so that another visitor can use them too.

- One shared house. No private rooms or invite links.
- **At most 4 visitors at a time.** Anyone else waits outside on a friendly page that shows their place in line,
  and gets in by themselves when someone leaves.
- **"Just looking"** on the first screen is always possible, also from the line (owner): a walk alone through the clean house, with every chore done and the lawn mown.
  It leaves the service, takes no place, and changes nothing for others. "Join the others" after Esc loads the page again. `chores.tour` says that it is on.
- **Every visitor is a different character.** One that somebody already is cannot be chosen. The choice is free
  again when that visitor leaves. The service decides, so two people can never get the same one.
- After Esc a visitor can become another free character, unless a game, a ride, or something in the hand keeps them busy (`become` in `activities.ts`).
  A new activity has to be added there.
- A place is freed when the page closes, after 20 seconds without a connection (a reload keeps place and
  character), and after 10 minutes without a key, a click, or a mouse that really moves, with a warning a minute before (owner). Then the page starts anew
  at the first screen with nobody chosen, and takes no place until somebody touches it. Only `here` and `be` count for the service, because pages say much by themselves (`IDLE` in
  `visitors.ts` and `entrance.ts`, `presence.ts`). Games, films, and hiding make no difference. Without the service and while just looking, the page counts by itself.
- Shared: position, walking, sitting, lying down, what someone holds, doors, taken seats, the piano, the ladder, the mower and the cut
  grass. Each visitor's own: time of day, lights, water, TV, and sound.
- Visitors walk through each other, so nobody can block a door. They appear in mirrors and cast shadows.
- **Voices** (owner) are off until the relay has its keys: then nothing about them shows, and nobody is asked for a microphone. They need all four Cloudflare secrets `TURN_KEY_ID`, `TURN_KEY_SECRET`,
  `USAGE_TOKEN`, and `ACCOUNT_ID` (`web/server/relay.ts`, which also holds the monthly limit). Set them with `npx wrangler@4.177.0 secret put <name>`, never in a file. To try voices on this computer without a
  relay, add `--var VOICES:local` to `wrangler dev`. Browsers connect to each other only through the relay, so that nobody learns an address, and the service never hears or stores anything. A voice fades
  with distance and is gone at 15 m. `voice.ts` has the menu and the microphone, `engine/calls.ts` the connections, `engine/voices.ts` the sound. After changes run the test `voice`.
- No written chat. The only names are those that visitors type for the lists of the best on the PCs and into the log book (owner). The service stores nothing about visitors and forgets them when they leave,
  except a name and a result on those lists, without who or when, and the log book in the shed: a name and the day, forever (owner). It also keeps the condition of the house (`condition.ts`), without who or when. Each chore adds its own part there.
- Send only while something changes, at most 10 times a second. Movement is smoothed in between.
- If the service cannot be reached, visitors can still walk through the house alone.
- **Mowing the lawn ends with the mower back in the shed** (owner). The number in the corner and the note say so once all is mown, and only then come the celebration and the log book (`MOWN` and `PARKED` in `server/lawn.ts`).
- **The log book** lies on a shelf in the shed. Whoever mowed the lawn signs it after the celebration (`web/server/logbook.ts` has the rules, `web/src/logbook.ts` shows it). It is no part
  of `condition.ts` and stays forever: nothing may reset it. `web/tools/scores.mjs <host name> book` lists it and takes names away. A new activity that keeps the visitor busy
  gets a line in `activities.ts`, so that the book does not open in the middle of it.
- `entrance.ts` is the first screen: characters, the line, and the way back after being away. It and the screen after Esc are the same page:
  `index.html`, `menu.css`, and `lines.ts` with everything it says. Sizes count in `--u`, one pixel of a 1440 x 810 drawing. `KEYS` and `acts()` in `pause.ts` are the one
  list of keys. A sign that is not plain Latin must be added in `web/src/fonts/make.py`. `engine/together.ts` talks to the service, and
  `engine/share.ts` connects it to doors, seats, the mower, and the lawn.
- **Writing things down is not telling others.** Everything goes to the other visitors at once, from memory. The service writes to its storage only for the case that it starts anew, and Cloudflare
  allows 100,000 writes a day, alarms included. So `web/server/keeper.ts` writes at once only when somebody comes, goes, or chooses a character, and everything else once a minute.
  In `visitors.ts`, `dirty` means at once and `loose` means within the minute: use `loose` unless a visitor would lose their place. `keeper.test.mjs` counts the writes of an hour.
