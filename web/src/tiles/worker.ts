// Thinks about tiles beside the picture, so that nothing stops meanwhile.
import { replay } from '../../server/steeple-table';
import { think } from './mind';
export interface Question {
  players: number;
  first: number;
  laid: number[][];
  hand: number;
  rest: number[];
  level: number;
}
onmessage = (e: MessageEvent<Question>) => {
  const { players, first, laid, hand, rest, level } = e.data;
  const t = think(
    replay(players, first, laid),
    (first + laid.length) % players,
    hand,
    rest,
    level,
    Math.random,
    performance.now() + 2500,
  );
  postMessage({ n: laid.length, move: t?.move ?? null });
};
