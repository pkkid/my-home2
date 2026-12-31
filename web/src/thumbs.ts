// The small buttons that phones get for keys they do not have. The ones for F and Q are in aim.ts.
export interface Acts {
  time: () => void;
  wave: () => void;
  menu: () => void;
  alight: () => void;
}

export class Thumbs {
  private off = this.button('getoff', 'Get off');
  constructor(acts: Acts) {
    const { off } = this;
    const clock = this.button('daytime', 'Time of day');
    const hello = this.button('wave', 'Wave');
    const stop = this.button('rest', 'Menu');
    off.hidden = true;
    for (const [b, act] of [
      [off, acts.alight],
      [clock, acts.time],
      [hello, acts.wave],
    ] as const)
      b.onpointerdown = e => {
        e.preventDefault();
        act();
      };
    stop.onclick = acts.menu; // a click comes after the finger is up, so it cannot land on the screen that opens
    document.body.append(off, clock, hello, stop);
  }

  private button(id: string, text: string) {
    const b = document.createElement('button');
    b.id = id;
    b.textContent = text;
    return b;
  }

  /** On the mower, one button gets off and the one for ducking changes the view. */
  ride(on: boolean) {
    if (this.off.hidden === !on) return;
    this.off.hidden = !on;
    const low = document.getElementById('duck');
    if (low) low.textContent = on ? 'View' : 'Duck';
  }
}
