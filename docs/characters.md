# Cartoon family characters

Second priority after the 77 fixes, immediately after [performance and
optimization](performance.md). Improve the four existing playable characters
while keeping the house photorealistic.

## Art direction

Use the front and side photos and the private styling notes in
`reference/people/character-references/` to create friendly cartoon
versions of the family. Keep faces deliberately stylized. Aim for a
resemblance through the shape of the hair, broad facial features, proportions,
and clothing. Let the house lighting and shadows make each character feel
present in the room.

## Private references

Follow the [project privacy rules](../AGENTS.md#5-privacy). Strip metadata on
arrival and keep photos in the ignored local `reference/people/` folder.
Photos stay on this computer. Never send them to an outside service, commit
them, or use them as textures. Render the character selection portraits
from the finished models. Keep family names out of files and the site.

## Proposed approach

1. Try the style on one character first. Review the portrait, full figure,
   and a mirror view in the house with the owner before adapting the others.
2. Check the existing animations and how each character fits the furniture.
   Look for feet sliding, hands missing objects, and bodies clipping through
   chairs or the mower.
3. Check all four together in multiplayer, including shadows and mirrors.
   Compare frame times and download size with the results from the performance
   work on both WebGPU and WebGL 2.

## Wardrobes (owner)

Every character has eight outfits, listed under `outfits` in `assets/people/person-*.json`. The first is the one everybody arrives in. Opening a
closet in the character's own bedroom and standing in front of it shows that character's outfits, and nobody else's: 1 to 8 chooses one, F takes the
next, and phones tap a picture. Everybody in the house sees what is worn, and it stays on until the house is empty. Only the outfit somebody wears is
downloaded, about 1.3 MB.

- `assets/people/outfits.py` builds all but the first outfit, `web/tools/outfit-pictures.mjs` takes the small pictures, and `pipeline/people.py` packs both.
- `web/src/closet.ts` shows the row of pictures. `People.wear()` puts other clothes on the same skeleton and materials, so no shader is built.
- To the service it is the shared value `wear:<character>`, apart from the choice of the character.

There is a ninth outfit, `"for": "shower"`: a loose T-shirt and swim shorts down to the knee, the same plain cut for all four, and bare feet. No closet offers it.
`web/src/housework/bathwear.ts` puts it on while the water of a shower or tub runs over the visitor, and the old clothes come back right after. Everybody sees it.
`outfits.py --only 8` builds just that one.

Closets: `person-a` has the front one in `primary-bedroom`, `person-b` the back one there, `person-c` in `bedroom-a` (back), `person-d` in `bedroom-b` (front corner over the garage).

Lesson from the first design: all four share the same round, level eyes. Changing their size must not change their shape. Exaggerate nobody's features.

## Poses for hide and seek (owner)

`HIDING` in `people.ts` lists them, and the clips are at the same names in `assets/people/clips.py`: on the tummy, flat on the back, curled up on the side,
hugging the knees, back against a wall, peeking round a corner, playing a tree, and counting for the seeker. Ducking and hands and knees were there before.

- They need no seat. The lowest spot of body and clothes comes to rest on the floor, so every size and outfit fits.
- `node web/tools/people-mockups.mjs <folder> person-a hide` takes their pictures and prints how high each part of the body is above the floor.
- Keys: C ducks, holding C goes lower and then lies down on the tummy, C again stands up, and W crawls on from there. X goes to the next pose there is room for. A step or Space gets up. Phones
  have a Hide button while ducking. The seeker counts at the nearest wall by themselves.
- `POSTURES` in `engine/player.ts` holds the height of the eyes and the room each pose needs. A wall or a corner to peek round has to be close by.
- Under a bed there are only 14 to 24 cm. The view goes down to `PRESSED` there by itself, and the head with it. Nobody gets up before there is room.
- `node web/tools/test.mjs poses` tries all of it with real keys.
