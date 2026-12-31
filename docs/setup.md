# Tools and setup

`pipeline/setup-tools.sh` installs everything except Git LFS.

## Why Three.js

The owner left the choice open. Checked in December 2026:

- **Unreal in the browser** (5.9) is experimental and uses Unreal's mobile renderer. Epic
  lists Nanite, virtual shadow maps, and hardware ray tracing as unsupported there, and its
  web notes do not mention Lumen.
- **Unreal streamed from a server** has Lumen, but needs a rented GPU for every visitor at
  the same time, adds input lag, and cannot be a static site.
- **Unity on the web** supports baked global illumination only.
- **Browsers have no hardware ray tracing.** It is still a proposal for WebGPU.
- **Three.js** has WebGPU, light maps, light probes, and live bounce light (`SSGINode`,
  `VXGINode`), with full control over how they are combined.

A bake traced offline is more accurate than live bounce light, and this house mostly stands
still. Phase 0 tested both against Cycles in the same room. Baked layers were about 4 to 6 times
closer to the path-traced picture, and live voxel light also leaked at wall joints. The choice is
settled. The experiment is in `web/lab/`.

## Known tool problems

- **Do not use `/usr/bin/blender` for baking or rendering.** The Fedora package has
  no Cycles GPU kernels, no OptiX, and no denoiser. A test bake printed errors but
  still reported success. Use the official build from blender.org, set through
  `BLENDER_BIN`, and confirm it lists an OptiX device before trusting it.
- Always inspect bake output. An exit code of 0 does not mean the bake worked.
- `texturecraft-cli` and `materialcraft-cli` exist only inside their AppImages in
  `~/Sources/appimages/`. Extract with `--appimage-extract` into `.tools/` and run
  `squashfs-root/usr/bin/<name>-cli`.
- Before writing SolidCraft scripts, run `solidcraft-cli skill solidcraft-modeling`.
  SolidCraft works in millimeters and exports GLB in meters.
- KTX2 compression needs the `ktx` command from KTX-Software 4.4 or newer. Its own quality
  readout (`--compare-psnr`) reports nonsense for UASTC. Decode the file and compare instead.
- Headless Chrome has no WebGPU here. `web/tools/browser.mjs` runs real Chrome on an invisible
  screen. Capturing the mouse crashes it there, so tests replace that one call.

## Phase 0 setup checklist

- [x] `.gitignore` covering `reference/`, `.tools/`, `build/`, `node_modules/`
- [x] Official Blender 5.3 build with OptiX working (`BLENDER_BIN`)
- [x] KTX-Software (`ktx`)
- [x] Git LFS, configured before the first binary is committed
- [x] TextureCraft and MaterialCraft CLIs extracted

`pipeline/setup-tools.sh` installs everything except Git LFS. Ask the owner before installing system packages.
