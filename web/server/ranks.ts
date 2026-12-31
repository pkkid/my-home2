// What the page and the service both have to know about the lists of the best. The rest is in scores.ts, which stays out of the page.

/** How many are on a list, and how long a name may be. */
export const TEN = 10,
  LONG = 12;
export type Row = [string, number];
/** Whether a result belongs on a list, and where: from 0, or -1. Whoever was first stays before somebody with the same. */
export function placeOf(rows: Row[], value: number, less: boolean) {
  let i = rows.length;
  while (i > 0 && (less ? value < rows[i - 1][1] : value > rows[i - 1][1])) i--;
  return i < TEN ? i : -1;
}
