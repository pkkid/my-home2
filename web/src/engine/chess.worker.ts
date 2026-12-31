// Thinks about chess beside the picture, so that nothing stops meanwhile.
import { HABITS, settles, STRENGTHS, think } from './chess-mind';
interface Question {
  moves: number[];
  /** Only whether it wants a draw. */
  draw?: boolean;
  /** How strong it plays. */
  level?: number;
}
onmessage = (e: MessageEvent<Question>) => {
  const { moves, draw, level } = e.data;
  const t = think(moves, Math.random, STRENGTHS[level ?? 0] ?? HABITS);
  postMessage({ n: moves.length, draw, yes: !!t && settles(moves, t.score), move: t?.move ?? null });
};
