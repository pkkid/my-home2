# Games and entertainment

## Agreed lineup

These are the activities to include. The rules and controls below are
proposals. Keep scores within each game and let visitors play to relax.

- TVs in the living room, primary bedroom, and bedroom A
- Garage darts, solo or with a friend
- Living room chess, against a friend or an easy computer opponent
- Cornhole on the lawn, with the set stored in the shed
- Nine small games across four PCs
- Playable upright piano in the living room
- Stargazing through the living room telescope
- Rock, paper, scissors
- Hide and seek throughout the house and yard

## Darts

Take three darts and stand behind blue painter's tape on the garage floor,
2.37 m from the board. Enter throwing mode, aim, hold to draw back, and
release to throw. An early release goes low, a late one goes high, and
holding too long makes the hand shake. Keep a little natural variation.

Try automatic scoring with a manual step. Walk up to collect the darts
and use the chalkboard inside the cabinet door to chalk up the calculated
total. Possible modes include practice, 301, Around the Clock, Cricket,
and a five-round high score game.

**Built:** practice, 301, Around the Clock, High score, and Cricket, alone or for
two. **F** at the open board changes the game, and another visitor at the board
joins with **E**. The score is chalked up by itself, and walking up to collect
the darts is the manual step. The way of throwing has not changed.

Cricket has the usual rules: 15 to 20 and the bull, and three marks close a
number. A double makes two marks, a triple three, and the red middle two. What
is closed scores as long as the other player has it open. Whoever has closed
everything with at least as many points wins. The slate has the numbers in the
middle, with a stroke, a cross, and a circled cross on both sides. A number
that nobody can score on any more is crossed out.

- A game for two ends after 12
  rounds (`LAST` in `match.ts`), and the points decide, then the marks.
- Alone there are no points and no limit. The slate counts the darts, and
  around 75 are usual.

## Chess

Play on the coffee table using the existing set. Highlight legal moves and
put captured pieces beside the board. Let players use the chess clock if
they want a timed game. Aim for a forgiving computer opponent, roughly
800 to 1000 Elo as a playtesting target.

**Built:** stand or sit at the coffee table and press **E**. White is the side
nearest to you. Choose a piece with the mouse or a finger, and the squares it
can go to are marked. The mouse moves an arrow over the table, and the chosen
piece hangs at it until it is put down. During a game, **F** offers a draw or
gives up, and **Q** puts a piece down again or looks up from the board.

The clock beside the board is set by aiming at it, or by pointing at it before
the first move. **E** goes through the time for each side: off, 3, 5, 10, or 15
minutes. **F** goes through the strength of the computer: 600, 800, 1000, 1200,
or 1500 Elo. Its display shows both. Phones get two buttons for it. After the
first move nothing can be changed, and against another visitor the strength
means nothing. **F** at the board before a game sets the time, too.

- You begin against the computer. Another visitor at the table takes its place
  with **E**, also in the middle of a game.
- Everybody in the house sees the pieces move. A player who leaves keeps the
  place for 3 minutes. After 20 seconds somebody else can go on for them.
- The pieces go back 90 seconds after a game, or as soon as somebody asks.
- The rules are our own (`web/server/chess.ts`), checked with the well-known
  numbers of positions. The service refuses every move that is not allowed.
- The computer (`web/src/engine/chess-mind.ts`) looks two moves ahead and
  overlooks things, most of all from far away. At 1500 it looks three moves
  ahead. 1000 was measured against another program, not against people, and the
  other levels against that one, by letting them play each other. 600 is an
  estimate between two measured settings (`STRENGTHS`).

## Cornhole

Bring two boards and eight bags out of the shed. Practice alone or take
turns throwing four bags each with a friend. Try the dart controls with
an underhand swing. Bags can slide or knock other bags into the hole.
Score one on the board and three in the hole. Only the difference counts
each round. First to 21 wins.

**Built:** the set stands in the shed. **E** at the boards or the crate brings it
out to the lawn behind the house, and **F** beside a board puts it away. The
boards are 27 feet apart, as the rules say.

- Go beside the board where the bags lie, aim, hold **E**, the mouse button, or
  the button on a phone, and let go. The bar shows the strength and goes back
  down after the top. A little over two thirds reaches the other board.
- Alone it is practice, with all eight bags and your best round. With two,
  **E** joins, and each has four bags, red and blue. Only the difference counts.
- The bags are soft. The service works out every throw with the same code as the
  page (`web/server/bags.ts`), so they lie in the same place for everybody.
- Walk over and pick up the bags for the next round, which goes back the other
  way. The mower goes around the boards, and nobody can set them up on top of it.
- A player who leaves keeps the place for 90 seconds. The boards stay out
  until somebody puts them away or the last visitor leaves.

## Timed run on the mower

**Built:** sit on the mower and press **F**, or the button on a phone. The clock
starts with the first grass, so the driver can look for a good spot first. Then
there are 90 seconds to mow as much ground as possible.

- **Every piece of ground counts once in a run, however short its grass is.** So
  the second driver has the same chances as the first, and a freshly mown lawn is
  no worse than a long one. Driving over one's own stripes again adds nothing.
  Only our own lawn counts.
- During a run the mower goes at full speed by itself. A phone has no Shift key
  and would be slower otherwise.
- There is one mower, so visitors take turns. The corner shows the time, the
  ground so far, how far ahead of the best run or behind it that is, and the best
  run of everybody in the house, by the pictures of their characters. Alone, that
  is the own best.
- Whoever stands within 20 m sees the list for a moment when a run ends. Nobody
  else notices anything.
- It is ordinary mowing: the grass is cut, the percentage goes up, and the small
  celebration comes as always. Getting off, or a round of hide and seek, ends the
  run without a result.
- A run goes with whoever leaves or changes character, and the main breaker clears
  the list. Nothing is kept once the house is empty.

The rules and the counting are in `web/server/race.ts`, the corner in
`web/src/race.ts`. The page measures its own ground. The service checks the time,
that somebody really sits on the mower, and that so much is possible at all.

## Hide and seek

The owner wants visitors to be able to duck and make themselves small enough
to hide. Try this with two to four players anywhere in the house or yard.

Built, with these rules:

1. **H** (a small button on phones) asks who plays. Everybody else sees one
   line for 20 seconds and joins with the same key. It starts early when
   everybody is in. Whoever does not join sees nothing more of the round.
2. One player seeks. The others have 30 seconds to hide while the seeker
   sees only a countdown on a dark screen and can't move.
3. Hiders can duck behind a sofa, tuck into a closet and close the door,
   or slip into the shed. They can change spots during the search.
4. To tag someone, the seeker gets within 2.2 m, looks directly at a visible
   part of the player, and presses E or taps. A closed door blocks the tag.
   A shoe sticking out from behind the sofa is fair game.
5. The last person found wins. After 5 minutes, everyone still hidden wins.
6. In the next round, whoever was found first seeks.
7. If the seeker leaves, the round ends without a winner. If a hider leaves,
   it goes on with the rest. Nobody can jump to a room during the search.

The service decides who seeks, when time is up, and who was found
(`web/server/game.ts`). The page shows it (`web/src/hide.ts`).

### Ducking

**C** on a keyboard and a **Duck** button on phones. A tap ducks, and the height
stays. Held for 0.4 seconds it goes lower, and after a second it lies down on the
tummy, to crawl under a bed. Pressed again, it stands up from any of them, or as
high as there is room, and fully as soon as there is. Space only gets up.

Ducking, the eyes are at 0.92 m and walking is slow. Low means hands and knees with
the eyes at 0.58 m, which fits under a desk. Under low furniture visitors go lower by
themselves, and come back to the height they chose behind it. Everyone sees the
same pose, also in mirrors. With reduced motion the view does not move on the way.

**X** goes through the poses for hiding: hugging the knees, curled up on the side, on the
back, on the tummy, back against a wall, peeking round a corner, and playing a tree. See `docs/characters.md`.

## Telescope

Use the living room telescope at night to explore a starry sky. Aim with
the mouse or a finger and zoom in for a closer look. Keep the same stars
in the same places so a visitor can find a favorite constellation again.

**Built:** `web/src/engine/telescope.ts` and `web/src/stars`. By day it shows
the yard and the woods. The sources of the sky are in `web/src/stars/README.md`.

## Rock, paper, scissors

Challenge another visitor anywhere. Each player secretly picks a hand sign.
Once both have picked, count down together and show both characters' hands
at the same time. Replay a tie.

**Built:** look at a visitor within about 3 m and press **E** to ask. They answer
with **E** or **F**. Both choose with **1**, **2**, **3** or a button. The service
tells only that somebody has chosen, and sends both signs together. Then both
pages count to four and the hands open. A tie is played again, and the score
goes on as long as the same two keep playing.

Whoever drives, climbs, sits at a PC, or looks for others is not asked. The
rules are in `web/server/signs.ts`, the hands in `web/src/engine/sign-pose.ts`.

## PC games

Keep Mow My Lawn on the office PC, Solitaire on the craft room PC,
and a Galaga-style arcade shooter in one bedroom.

| Computer | Game | What you do |
|---|---|---|
| Craft room (`family-room`) | Solitaire | Play a hand of Klondike with one-card draw. |
| Craft room (`family-room`) | Snake | Collect food and steer clear of your growing tail. |
| Bedroom B | Orbital Defense | Move left and right, fire, and dodge enemies that peel off from the formation and dive at you. |
| Bedroom B | Snack Attack | Grab snacks in a maze while avoiding pursuers. |
| Bedroom B | Hot Laps | Race three neighbors on eight small tracks seen from above. Mind the oil, collect wrenches, and buy better parts. |
| Bedroom A | Minefield | Uncover a lawn without setting off a mine. Thinking is always enough, so nobody has to guess. |
| Bedroom A | Epoch 95 | Fly over a tilted table of platforms. The guns fire by themselves. Dodge formations and asteroids, collect weapons, and beat a guardian at the end of each of five levels. |
| Office | Mow My Lawn | Drive a pixel mower around a top-down version of this very yard. |
| Office | Off My Lawn | Tower defense against garden gnomes. They follow a path through one of three gardens, and you build beside it. In Infinite there is an open lawn and no end. |

In Mow My Lawn, steer around the house, shed, and garden beds. Each pass
leaves a stripe in the grass. Clear all the reachable grass to finish.
The pixel lawn is separate from the shared yard outside.

Off My Lawn begins with a choice (owner: an empty field as the only way to play was boring). In the three gardens (Garden Path, Round the Pond,
Two Gates) the gnomes keep to a path and the visitor builds on the grass beside it, for 30 waves that get tougher sooner. In Infinite there
is no path: the towers are the maze, gnomes come in on the left and leave on the right, the way can never be closed, and the waves go on until the lawn is lost,
with a bonus after 50. The gardens share one list of the best (`path`), and Infinite has its own (`gnomes`, the one from before there were gardens). Four things to build, each with three levels: a garden hose (cheap and quick, weak against metal), a mud
slinger (slows, but not what flies), a potato gun (hits groups, reaches far), and a bug zapper (strong, close by). There is
a big gnome every tenth wave, 20 lives, three speeds, and a pause in which building still works. After the last wave of a garden the visitor stops or
goes on until the lawn is lost. The game waits when somebody looks up, as long as the page is open. The idea of an open field comes
from classic phone games. Name, pictures, sounds, and numbers are our own. All numbers are in `gnomes-rules.ts`, and
`node tools/pc-rules.test.mjs` plays whole games well and badly in every garden and on the open lawn, so run it after changing any.

Hot Laps is our own take on the single-screen racing games of the eighties: the whole track is on the screen. A race has four laps, and
the first two go on. Everybody else loses one of three tries. Sliding through a bend fills the turbo, and so does driving close behind somebody. Three wrenches
buy one step of better tires, engine, or turbo in the garage between two races. Oil and a small whirlwind spin a car around, puddles slow it down, and there are
cones, coins, ramps, a bridge to drive over and under, a shortcut with a gate, ducks that always get away, rain, and night with headlights. After eight tracks
they come the other way around. The neighbors get faster with every race that was won. When all of them are through, they wait 12 seconds. On phones the stick
points where to drive. All numbers are in `laps-rules.ts`. `node tools/pc-rules.test.mjs` drives every track and also plays like somebody at a keyboard, so run
it after changing any.

For Orbital Defense, let enemies sweep in along curved paths, settle into
rows, then dive solo or in pairs. Use original ships, attack patterns, and
sounds. A single screen and a few repeating waves are enough.

Keep the games quick to start, with simple controls and low-resolution
graphics. Load each game when someone starts it. Playing helps the visitor
relax, as described in [Chores and everyday life](chores.md).

Epoch 95 is a homemade, 16-color take on EPOCH, a game by a friend of the owner.
Its ideas are borrowed, and its name and the names of some guardians are used with
the friend's permission. Code, models, and sounds are our own, and no files of the
original are in this repo. Its rules are in `epoch-rules.ts`.
To play it without the house, open `/lab/epoch.html` on the dev server, or run
`node tools/epoch-page.mjs` in `web/` for a single file that opens anywhere.

All nine are built. Each game is one file in `web/src/pc/` and one entry in
`games.ts`. `engine/desks.ts` says which PC has which games. The yard of Mow My
Lawn comes from `house/`: run `node tools/yard-map.mjs` in `web/` after moving
anything outdoors.

A first-person shooter (Warehouse 97) and a 3D block sandbox (Blockyard) were
planned too. The owner dropped both, because each is a whole game of its own.

### The lists of the best

Every PC game has one list of the ten best, shared by all visitors and kept by the service between visits. Points: highest first. Times (Solitaire, Minefield, and
Mow My Lawn, `less` in `games.ts`): fastest first. The list shows before a game and after each round, on all four PCs.

- Whoever gets onto a list may type a name, and nobody has to. The form says that everybody can read it and that a first name or a nickname is best. The page remembers the name until it is closed.
- **Names:** at most 12 signs, letters, numbers, spaces, and `. ' -` only, and no swear words. `web/server/names.ts` decides. Its word lists are written so that nobody reads them by accident, and
  they stay on the service.
- **Fair play:** the service hears when a round starts and accepts a result only if that game can give it in the time that passed, only from a visitor who sits at a PC with that game, at most one in
  6 seconds and 20 an hour. The limits for each game are `RULES` in `web/server/scores.ts`.
- **What is kept:** the name, the result, and nothing else: no date, no character, no address. Neither the 5 hours nor the main breaker clears the lists.
- Without the service, and when "Just looking", there is no list and nothing is asked.
- **To take a name away** (owner): `node web/tools/scores.mjs <host name>` shows all lists, and `node web/tools/scores.mjs <host name> snake 3 "the name"` removes number 3 of Snake. It needs the same
  Cloudflare sign-in as `publish.mjs`. It sets a random key for a minute and removes it again. Without a key the address answers like a page that does not exist.

## Block Party

A VR headset on the shelf in the living room. E puts it on, and inside is a game of music: blocks fly down the street on the beat, and a saber slices
them. W is above, A left, S below, D right. The right saber takes W and D, the left one A and S. Only the key and its moment count, wherever exactly the block is.

- **Points are for timing:** up to 100 for a slice, from how many milliseconds it is off the beat. Slices in a row multiply them by 2, 4, and 8. A miss or the wrong
  key costs energy and the multiplier, and a round ends when the energy is gone. The rules are in `web/src/vr/party-rules.ts`.
- **Three songs.** Block Party (126 beats a minute) and Sprinkler Season (160) are our own: `media/block-party/make.py` writes the music and the blocks from the same
  notes. Cioreh (128) is by r3currsion, a friend of the owner, who said yes to using it here. `cioreh.py` cuts it from 5:24 to about 2:30 and finds the blocks by
  listening. The song stays theirs: the owner has their word (December 2026) that it may be used in this game and on this site. It is not free for others to use. Easy, Normal, and Hard have more and more blocks.
- F on the results moves the beat for speakers that are late, such as Bluetooth ones.
- `web/src/vr/party.ts` is the game, `wear.ts` how the headset gets on the head. It draws with its own small WebGL layer, so it adds no shaders to the house.
- To play it without the house, run `node tools/party-lab.mjs` in `web/` once, then open `/lab/party.html` on the dev server. `?game` skips the shelf.

**In the house:** the headset and its controllers stand on the middle shelf of the TV console (`apart` in the layout keeps them from being joined with the room).
`web/src/engine/headset.ts` puts it on and hands the keys to the game, which is loaded only then. Meanwhile the house rests, the TV is silent, and Esc stops the song.
While one visitor wears it, it is gone from the shelf for the others. A round starts in `Party.begin()` and ends in `Party.finish()` or `back()`.

Not built: other visitors do not see the headset on the wearer's head.

## Chalkboards

E at the board of the foyer organizer, or at the slate in the dart cabinet while nobody plays, moves the eyes close. The mouse or a finger holds the chalk: press and
drag to write. F takes the eraser, C the next color, X wipes the board, and Q, E, or a walking key steps back. Phones have buttons for these.

- Only the writer sees it. Nothing is sent. The strokes stay in that browser until 5 hours after the last visit, or until the main breaker is used.
- A game of darts wipes the slate and writes its score there.
- `web/src/engine/boards.ts` holds all of it. A new board needs one `boards.add()` with its place and size.

## Sealed with Wax at the dining table

Built. The red velvet pouch is on the shelf of the closet left of the front door, between the tile game and the hat. Take it with E, carry it to the dining table, and E empties it. The table holds one game at a time, and the centerpiece makes room.

- **Cards and rules** are those of the classic edition of Love Letter, by the owner's wish: 16 cards from Guard to Princess, for 2 to 4 players. The title, the words on the cards, and all pictures are our own. Never show the name of the real game on the site, and never copy its texts or art.
- **Rules:** everybody holds one card, draws one, and plays one of the two. When the pile is empty, the highest card wins the round, then whoever has the higher sum of played cards. A red cube for the winner. Seven cubes win with two players, five with three, four with four.
  With two players, three cards lie open. `web/server/letters.ts` has all of it.
- **Private hands:** the service keeps all cards. `told` is what everybody hears, and `secret(who)` in `play.ts` reaches one visitor alone, as `mine`.
- **Players:** visitors and computers in any mix. The computers think in the service (`letters-mind.ts`, about 7 ms), so no page ever learns what they hold, and they know only what a player in their place would know. `letters.test.mjs --pair 3,1` lets two levels play each other.
- **Nobody holds up a game**, as with Field and Steeple: 20 seconds after somebody left, a computer plays for them, and after 60 seconds of thinking the others can let it play one card. The next round starts by itself after 14 seconds.
- **Without the service** the game goes on in the page. The round is dealt anew, because only the service knew the cards, and the cubes stay.
- **Controls:** the mouse or a finger does everything. The keys still work, without being shown: 1 and 2 choose a card or an answer, E takes the main button, Q goes back or leaves, F explains the rules. The wheel zooms, and a card on the page grows below the pointer.
- **Pictures:** `web/src/letters/paint.ts` draws every card by code. The pouch is made twice, for the closet (`assets/game-pouch-velvet`) and for the table (`pieces.ts`), so change both.

## Field and Steeple at the dining table

Built. The box is on the shelf of the closet left of the front door. Take it with E, carry it to the dining table, and E sets it up. The centerpiece makes room while the game is out, and comes back when it is packed up.

- **Rules:** the real base game of Carcassonne in its current edition, for 2 to 4 players: the 72 tiles in the real numbers with the real start tile, seven meeples each and one more for the score, farms included. No river, no abbot, no
  expansions. The kinds and counts of the tiles were checked against the list in the printed rules and against the tile list of JCloisterZone. `web/server/steeple.ts` has all of it, `steeple.test.mjs` checks it.
- **House rule (owner):** the table ends at its edge. A tile that would not lie fully on it cannot be laid there, and what would have to go on there stays unfinished. Tiles keep their real size of 4.5 cm. 14 fit to each side of the first one, up to the
  score board and the bag, and 10 to the front and back (`REACH` in `steeple.ts`). The computers know it.
- **Points:** road 1 a tile. City 2 a tile and 2 a shield when finished, 1 and 1 at the end. A finished city of two tiles is worth 4. Monastery 9, or 1 for each tile there at the end. Farm 3 for each finished city it touches. A tie pays everybody in full.
- **Players:** visitors and computers in any mix. A computer is easy, medium, or hard (`STRENGTHS` in `web/src/tiles/mind.ts`), and thinks in a worker of the page of the first player who is there. `steeple-mind.test.mjs --pair 2,3` lets two strengths play each other.
- **Nobody holds up a game.** A computer lays for somebody who left or walked away after 20 seconds, and they get their place back when they return. When somebody thinks for longer than 90 seconds, the others can let the computer lay that one tile.
- **The service decides.** It keeps the bag and tells only the tile in the hand (`web/server/steeple-table.ts`). One message is one whole turn, so taking a move back happens only on the own page. Without the service the same table runs in the page.
- **Controls:** the mouse or a finger does everything, with buttons in the lower left corner. The keys still work: mouse or finger chooses the place, R or the right button turns, a click on a pale spot sends a meeple there, E confirms, Q takes it back or looks up, F explains the rules, the wheel or a pinch zooms.
- **Name:** our own (owner), because the name of the real game is a trademark and the site is public. Never show that name on the site. `NAME` in `steeple.ts`. After changing it, draw the box again with `materials/print-game-steeple/make.mjs`. Files and ids say `steeple` or `tiles`, so they can stay.
- **Pictures:** all our own, painted by code in `web/src/tiles/paint.ts` in the manner of a Renaissance map. The tiles are muted, with green grass and sand yellow cities behind gray walls, with only a few large buildings, and the meeples bright, so that the pieces stand out (owner). The
  meeples are stained wood with visible grain and no outline. They stand on a road, on a square inside a city, or in the courtyard of a monastery, and lie in the grass (owner). `STANDS` and `LIES` in `paint.ts` say where. A small gap shows the table between the thick tiles (owner). Never use the art, the logo, or the box of the published game.

## Cross Ties at the dining table

Built. The box stands on the shelf of the closet left of the front door, beside Field and Steeple. Take it with E, carry it to the dining table, and E sets it up. Only one game lies on that table at a time: the service decides (`SHARED` in `visitors.ts`), a game nobody plays makes
room for the next one, and a running one stays. `web/src/dining/guests.ts` has what both games share: the centerpiece, the box, and taking it out.

- **Rules:** those of the well-known train game this one follows, for 2 to 4 players, without any expansion. 45 cars each, 110 cards in eight colors with 14 engines that stand for any color, five of them open. A turn is two cards, or one line, or three new tickets of which one stays. An open
  engine is a whole turn. Three open engines are swapped. With two or three players, only one line of a double one can be built. Lines pay 1, 2, 4, 7, 10, and 15 points for 1 to 6 cars, the longest line 10, and tickets
  count at the end, for or against. When somebody has two cars or fewer left, everybody has one more turn. `web/server/rails.ts` has all of it, `rails.test.mjs` checks it.
- **Map:** our own, of the United States: 40 towns, 100 lines, and 30 tickets. `web/src/rails/make-map.mjs` works it out from real places and distances and writes `web/server/rails-map.ts`. Change the first file, never the second. Never copy the towns with their lines, lengths, and tickets
  from the board of the published game, nor its cards, art, logo, or box: the rules are free to use, but those are the work of its makers, and the site is public.
- **Name:** our own, because the name of the real game is a trademark. Never show that name on the site. `NAME` in `rails.ts`. After changing it, draw the box again with `materials/print-game-rails/make.mjs`.
- **Hands are secret.** The service sends each visitor only their own cards and tickets (`secret` in `Play`). So the computers think in the service too (`rails-mind.ts`), about 1 ms a move. Easy, medium, and hard are in `STRENGTHS`. `rails.test.mjs --pair 1,3 --games 400` lets two of them play each other.
- **Nobody holds up a game,** as in Field and Steeple: a computer plays for somebody who left, and a slow turn can be handed to it. Without the service the same table (`rails-table.ts`) runs in the page.
- **Colors need not be told apart:** every color carries its own load, such as apples, corn, or coal, on the cards and on the lines.
- **Controls:** the mouse or a finger does everything, with buttons in the lower left corner. The keys still work: a click takes a card or chooses a line, E builds it, R or the right button pays another way, 1 to 5 take an open card and 6 one from the pile, F explains the rules, Q looks up, and the wheel or a pinch zooms.
- **Phones:** held upright, the whole map fits between the list and the cards. The eyes stay below the lamp over the table, so the view gets wider there instead of higher (`look()` in `web/src/rails/game.ts`).
