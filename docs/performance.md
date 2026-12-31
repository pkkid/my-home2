# Performance and optimization

A plan for when the owner asks for more speed. Start by reducing
polygon counts where visitors will barely see the difference. Preserve the
house's dimensions, silhouettes, materials, and working parts. Keep the
original detailed models editable.

## Where to start

An earlier build contained 3.72 million triangles across 16 packed meshes,
down from 5.60 million before packing. That count excludes separately grown
vegetation and grass. Only part of the house is visible at once, and mirrors
and shadows can draw the same geometry again.

These counts group triangles by material within a room. Use them to choose
experiments, then measure the release build again.

| First candidates | Packed triangles | Detail to preserve |
|---|---:|---|
| Craft room brick models | 105,760 | Recognizable shapes and visible studs |
| Living room peony petals | 87,288 | Layered edges and the bouquet's outline |
| Kitchen can ends | 50,984 | The rim and pull tab on a can in hand |

Try cutting 40–60% of the triangles in the selected details first. Even
halving all three would save about 122,000 triangles, roughly 3.3% of that
whole pack. The benefit in a particular view depends on what gets drawn.

## First experiment

1. **Measure the released house.** Walk from the foyer past the living room
   flowers and into the craft room. Check the kitchen with the beverage
   fridge closed, open, and a can in hand. Include a mirror and a yard view.
   Record the build, device, renderer, resolution, quality, lighting, and
   camera positions so the same walk can be repeated.
2. **Try the peonies first.** Simplify the curves of the inner petals while
   keeping the outer edges smooth. Compare one lighter model with the
   original before adding distance-based levels of detail. If the close
   view suffers, try switching detail according to the size on screen.
3. **Check the result in motion.** Walk up to the flowers, circle them, and
   back away. Compare matching views at arm's length, across the room, and
   in reflections. Check for popping, gaps, shimmer, and changes in highlights
   or baked light in morning, daylight, and night views.
4. **Decide what to repeat.** Keep changes that measurably improve frame
   time, loading, or memory with little visible loss. If the slow frames
   barely change, check CPU time, draw calls, shadows, and reflections
   before simplifying more models.

## How to judge the result

Run the same route several times on WebGPU and WebGL 2. Compare the slowest
1% of frames and the worst stalls as well as typical frame time. Record
triangles drawn, draw calls, GPU time, download size, and time to first walk.
Extra detail levels can increase downloads and draw calls. Check a real
phone for speed, since simulated touch controls only test the interface.

Use the existing [performance budgets](../AGENTS.md#9-lighting-export-and-performance)
and the tools in `web/tools/`. Start with `measure.mjs`, `fps.mjs`,
`walk-speed.mjs`, `start-speed.mjs`, and matching
`shots.mjs` views. Aim for 60 fps at 1080p on a mid-range desktop and
30 fps on a phone. Keep the original and optimized pictures together
with the timings so the owner can judge any visible tradeoff.

## What loads before the walk

Measured December 24, 2026 with `first-bytes.mjs --webgl --list <file>`, in MB as the files lie on disk. The limit is 70.

| What | Before | Now | How |
|---|---:|---:|---|
| Shapes of all rooms and the yard, 17 files | 25.9 | 17.1 | Points, normals, and picture coordinates are guessed from their neighbors, only the mistakes are stored (`meshcodec.ts`), and LZMA packs those (`lzma.ts`). Every number comes out exactly as before |
| Light maps, 55 files: daylight 7.7, lamps that are on 6.9, open doors and shades 0.6 | 15.1 | 15.1 | Untouched |
| Plants, 58 | 9.2 | 7.0 | The same packing. Twigs are counted from the middle of their branch (`plantcodec.ts`). No number is off by more than the rounding there was before |
| Descriptions of plants | 1.2 | 0.04 | Went into the plant files |
| Far trees and leaf pictures | 2.7 | 2.7 | |
| Small copies of pictures | 8.7 | 9.7 | 78 more pictures have one now |
| Pictures without a small copy | 3.9 | 1.0 | Pictures of 256 pixels that are finely packed now start as a rough copy of the same size, and turn sharp nearby like the large ones |
| Description of the house and materials | 1.2 | 1.2 | The host packs these on the way, to about 0.4 |
| Light probes, lawn, colors, people | 1.5 | 1.5 | |
| **All data** | **69.4** | **55.3** | |

The code comes on top: 2.0 MB, about 0.65 packed.

Unpacking takes about 4 seconds of processor time for the whole house, spread over up to four helpers. On an
imitated half-speed computer with a line of 100 Mbit the house was loaded after 15.0 instead of 16.6 seconds. The whole
wait stayed the same, 36 seconds, because the rehearsal takes most of it there. Slower lines gain more: 14 MB are 5.6
seconds at 20 Mbit.

A few light maps for open doors and shades (0.6) are asked for just before the walk begins and are counted here, although nobody waits for them.

**Tried without success:** rounding leaves, soil, and food to a quarter of a millimeter. It saved nothing, because
normals and simplification then work worse. **Left alone:** light maps, which would need coarser light,
smaller first copies of pictures, which could be seen, and fewer triangles. The toy brick models are 8% of all points in the
house and would be the next thing to look at.

## Tried and dropped

**Joined, simpler shapes for rooms seen from far away** (`perf/yard-view`, December 2026).
They saved up to 40% of the draws in the yard and looked the same, but only about 5%
of the processor time per frame, and the long frames did not get fewer. They cost
9.7 MB and a rule for every new thing that moves. The tighter packing of shapes
that came out of it is in `pack.py`.
