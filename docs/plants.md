# Plants and wind

Read this before changing anything that grows or sways.

The outdoors must look alive. Nothing that grows is ever completely still, and it must
look like a real plant before it moves. Wind does not rescue a bad tree.

**The breeze**

- A very light breeze, always on. Leaves flutter and thin branches drift; trunks look
  still. If a visitor notices the wind before the yard, it is too strong.
- One shared wind drives everything: one direction, one strength, and slow soft gusts
  that travel across the yard, so neighboring plants react one after another. Calmer
  moments between gusts are part of the look.
- Motion must never look like a loop, a wobble, or the whole yard moving in step. Vary
  timing and stiffness per plant from its position.

| What | How it moves |
|---|---|
| Large trees | Trunk almost still, branches sway slowly, leaves flutter on their own |
| Blue spruce and other evergreens | Stiff, slow, only the branch tips |
| Shrubs, hydrangeas | Small sway of whole stems, heads nod slightly |
| Flowers, garden bed plants | Bend from the base, the most visible movement |
| Lawn | Faint ripple in nearby blades, none in the distance |
| Woods | Gentle canopy movement, simplified with distance |
| Red umbrella edge, swings | Barely moves. A ridden swing follows `pendulum.ts` |
| Flowers in pots, vegetables | Part of the yard's shapes. Their points carry `_SWAY`: how free, flutter, phase |

**Building plants**

- Real branching, individual leaves, and the right species for the reference. No crossed
  flat cards, blobs, or cloned trees within view of the paths. Vary shape, size,
  rotation, and leaf color. Far trees may use simplified versions if the change is not
  visible.
- Leaves let sunlight glow through them and have soft, clean edges with no shimmer.
- Each plant asset stores how much every part may move: zero at the roots, more toward
  the tips, plus a separate value for leaf flutter. Confirm this data survives export
  and optimization.
- Plants stay rooted. Stems do not stretch, and nothing sways through walls, railings,
  or windows. `against_walls.py`, part of `run.sh whole`, bends twigs that would reach into the house back in front of the wall, for bakes and browser alike.

**Running it**

- Move plants on the GPU in a shared vertex shader, on both renderers. No per-plant
  animation in JavaScript and no physics.
- Shadows move with the leaves. Use a live sun shadow for plants near the visitor and
  leave those plants out of the ground's baked sun shadow, so nothing is shadowed
  twice. Distant plants may use baked shadows.
- The same movement shows through windows, open doors, and mirrors.
- Phones get fewer leaves and simpler motion, never a frozen yard. With reduced motion
  turned on, plants are still.
