// What every game has in common that visitors play together somewhere in the house. visitors.ts knows nothing more about them than this: it passes on what somebody asks for,
// lets the time go by, and tells everybody how the game stands after every change. The pages run the same games by themselves when there is no service.

/** What a game may know about the house. */
export interface Around {
  /** Everybody in the house. */
  here: number[];
  /** Where somebody is, as in ["at", ...], or null. */
  at(who: number): number[] | null;
}

export interface Play {
  /** What everybody is told, or null while nobody plays. Must not hold a secret. */
  told(t: number): object | null;
  /** What only this visitor may know, such as the cards in their hand. It reaches them as `mine`, and nobody else. */
  secret?(who: number): unknown;
  /** Somebody asks for something. key: the random word of their tab, by which they are known again after a while away. Returns whether anything changed. */
  ask(who: number, key: string, m: unknown[], t: number, around: Around): boolean;
  /** Goes on by itself. Returns whether anything changed. */
  tick(t: number): boolean;
  /** When `tick` has something to do next, or null. */
  readonly due: number | null;
  /** Somebody left the house, or is another character now. */
  leave(who: number, t: number): boolean;
  /** Somebody came in. */
  back(who: number, key: string, t: number): boolean;
  /** Whether somebody plays right now. The main breaker leaves such a game alone. */
  playing(): boolean;
  /** Whether anything is different from a fresh house. */
  stays(): boolean;
  /** The last visitor left the house. What is on the board stays, but nobody plays any more. */
  rest(t: number): void;
  /** load(null): as in a fresh house. */
  save(): unknown;
  load(s: unknown): void;
}
