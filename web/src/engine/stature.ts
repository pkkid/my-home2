// How tall the four characters are. The eyes of a visitor are as high as those of the character, and what counts from the eyes goes along.

/** The height that seats, cameras, and jumps to a place were made for. */
export const USUAL = 1.65;
/** The eyes above the floor, in meters, by the number of the character, as in the files of the people (`eye`). */
const EYES = [1.71, 1.47, 1.67, 1.39];
export const eyesOf = (who: number) => EYES[who] ?? USUAL;
/** How far the eyes are above a seat, for the usual height. */
const SITTING = 0.72;
/** How much higher or lower somebody sees while sitting. */
export const sits = (high: number) => SITTING * (high / USUAL - 1);
