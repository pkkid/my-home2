// The songs of Block Party. media/block-party/make.py makes our own two, sound and blocks together. cioreh.py cuts the one by a friend.
import party from './songs/block-party.json';
import partyUrl from './songs/block-party.mp3';
import sprinkler from './songs/sprinkler-season.json';
import sprinklerUrl from './songs/sprinkler-season.mp3';
import cioreh from './songs/cioreh.json';
import ciorehUrl from './songs/cioreh.mp3';
import type { Song } from './party-rules';
import type { Look } from './stage';

export interface Record {
  id: string;
  song: Song;
  url: string;
  look: Look;
  /** The part to hear while choosing. */
  best: string;
  tune: number[];
}
export const RECORDS: Record[] = [
  {
    id: 'block-party',
    song: party as unknown as Song,
    url: partyUrl,
    best: 'drop',
    tune: [69, 73, 76, 81],
    look: {
      left: [1, 0.09, 0.42],
      right: [0.05, 0.62, 1],
      low: [0.2, 0.035, 0.22],
      high: [0.012, 0.01, 0.05],
      sunA: [1, 0.55, 0.18],
      sunB: [1, 0.08, 0.42],
    },
  },
  {
    id: 'sprinkler-season',
    song: sprinkler as unknown as Song,
    url: sprinklerUrl,
    best: 'chorus',
    tune: [74, 78, 81, 86],
    look: {
      left: [1, 0.26, 0.02],
      right: [0.08, 0.95, 0.42],
      low: [0.03, 0.12, 0.17],
      high: [0.006, 0.012, 0.045],
      sunA: [0.75, 1, 0.45],
      sunB: [0.05, 0.75, 0.7],
    },
  },
  {
    id: 'cioreh',
    song: cioreh as unknown as Song,
    url: ciorehUrl,
    best: 'chorus',
    tune: [69, 72, 76, 81],
    look: {
      left: [1, 0.55, 0.03],
      right: [0.42, 0.16, 1],
      low: [0.1, 0.03, 0.26],
      high: [0.01, 0.006, 0.045],
      sunA: [0.75, 0.85, 1],
      sunB: [0.3, 0.12, 1],
    },
  },
];
