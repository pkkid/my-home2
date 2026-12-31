// What the page and the service both have to know about the log book in the shed. The rest is in logbook.ts, which stays out of the page.

/** How many names fit on a page. */
export const LINES = 10;
/** A name, and the day in days since 1970. */
export type Entry = [string, number];
/** One page. last: the number of the last one. worn: a part of it cannot be read any more. */
export interface PageTold {
  page: number;
  last: number;
  lines: Entry[];
  worn?: true;
}
