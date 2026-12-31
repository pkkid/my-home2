// The other way round through the picture table (output.ts): how much light it takes to see a certain color. For screens in the house, which have to look
// like the picture on them, whatever the camera does to the light.

export const SIDE = 17;
/** For SIDE x SIDE x SIDE colors, red first: where in the table each one is found, from 0 to 1. Colors the camera never shows get the closest one it does. Takes a few hundredths of a second. */
export function undevelop(lut: ArrayBuffer) {
  const n = new Float32Array(lut, 0, 1)[0];
  const T = new Uint8Array(lut, 16);
  const out = new Float32Array(SIDE ** 3 * 4);
  const see = [0, 0, 0];
  const t = [0, 0, 0];
  const best = [0, 0, 0];
  const look = () => {
    const i = [0, 0, 0];
    const f = [0, 0, 0];
    for (let a = 0; a < 3; a++) {
      const v = t[a] * (n - 1);
      i[a] = Math.min(n - 2, Math.floor(v));
      f[a] = v - i[a];
    }
    see[0] = see[1] = see[2] = 0;
    for (let c = 0; c < 8; c++) {
      const x = c & 1;
      const y = (c >> 1) & 1;
      const z = c >> 2;
      const w = (x ? f[0] : 1 - f[0]) * (y ? f[1] : 1 - f[1]) * (z ? f[2] : 1 - f[2]);
      if (!w) continue;
      const at = (((i[2] + z) * n + i[1] + y) * n + i[0] + x) * 4;
      for (let a = 0; a < 3; a++) see[a] += (T[at + a] * w) / 255;
    }
  };
  for (let k = 0, o = 0; k < SIDE; k++)
    for (let j = 0; j < SIDE; j++)
      for (let i = 0; i < SIDE; i++, o += 4) {
        const want = [i, j, k].map(v => (v / (SIDE - 1)) * 0.985);
        let least = Infinity;
        t[0] = t[1] = t[2] = 0.5;
        for (let r = 0; r < 60; r++) {
          look();
          let off = 0;
          for (let a = 0; a < 3; a++) off += (want[a] - see[a]) ** 2;
          if (off < least) {
            least = off;
            best[0] = t[0];
            best[1] = t[1];
            best[2] = t[2];
            if (off < 4e-6) break;
          }
          const step = r < 25 ? 0.35 : 0.12;
          for (let a = 0; a < 3; a++) t[a] = Math.min(1, Math.max(0, t[a] + (want[a] - see[a]) * step));
        }
        out[o] = best[0];
        out[o + 1] = best[1];
        out[o + 2] = best[2];
        out[o + 3] = Math.sqrt(least);
      }
  return out;
}
