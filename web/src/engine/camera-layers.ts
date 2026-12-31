/** Blades of grass. Only the visitor's own camera draws them. Mirrors and reflections make do with the texture. */
export const NEAR_LAYER = 1;
/** Mirrors. Reflection probes leave them out, because each mirror draws the whole scene again. */
export const MIRROR_LAYER = 2;
/** Things only the sun sees: simple stand-ins that throw the shadows of plants. */
export const SHADE_LAYER = 3;
/** The visitor's own character. Mirrors and the sun see it, the visitor's own camera does not. */
export const PERSON_LAYER = 4;
/** Things whose shadow is part of a joined shape (casters.ts). Every camera sees them except the sun's. */
export const STILL_LAYER = 5;
/** Joined shadow shapes: every detail for the sun's sharpest map, and rougher versions for the wider ones (casters.ts). */
export const SHADE_LAYERS = [6, 7, 8, 9];
/** Everybody in the house, for reflections that show people alone (ghost.ts). */
export const PEOPLE_LAYER = 10;
