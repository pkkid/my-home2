// How far a voice carries. Plain numbers, so that they can be tested without a browser. Rooms and doors come from hearing.ts.

const NEAR = 2;
const GONE = 15; // meters up to which a voice is as loud as beside you, and where it is gone
/** How much a room answers. Bare walls and high ceilings do most. */
const ROOMY: Record<string, number> = {
  outside: 0.05,
  basement: 0.5,
  garage: 0.5,
  living: 0.35,
  hall: 0.35,
  'hall-bath': 0.42,
  'primary-bath': 0.42,
  'half-bath': 0.36,
  shed: 0.28,
  nook: 0.24,
};
const USUAL = 0.16;

/** loud and clear, from 0 to 1, and how much comes back from the walls. */
export interface Carried {
  loud: number;
  clear: number;
  echo: number;
}
/** far: meters between two heads. way: what is left on the way through doors and walls, and how long that way is. zone: where the speaker is. */
export function carries(far: number, way: { loud: number; clear: number; far?: number }, zone: string): Carried {
  const k = Math.min(1, Math.max(0, (Math.max(far, way.far ?? 0) - NEAR) / (GONE - NEAR)));
  const near = (1 - k) ** 1.7;
  const loud = near * way.loud;
  if (loud < 0.004) return { loud: 0, clear: 0, echo: 0 };
  return {
    loud,
    clear: way.clear * (1 - 0.45 * k),
    echo: Math.sqrt(near) * way.loud * (ROOMY[zone] ?? USUAL) * (0.35 + 0.65 * Math.min(1, k * 2.5)),
  };
}
