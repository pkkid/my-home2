// A small side quest at the telescope: things to find in the night sky, on the black beside the round view. It is no chore, nobody counts it, and it never shows on the to-do note (owner).
// Whoever keeps something in the middle for a moment has found it. Its name and a word about it show on the other side, and the lines of a constellation stay in the sky. The browser remembers what was found.
import type { Heaven } from './heaven';
import './finds.css';

/** name: as in names.json. clue: what the list says until it is found. fact: one short sentence, or two. close: how large a part of the sky the view may show at most, in degrees, for what is seen only up close. */
interface Find {
  name: string;
  clue: string;
  fact: string;
  close?: number;
}
const FINDS: Find[] = [
  {
    name: 'The Moon',
    clue: 'The brightest thing up there',
    fact: 'Its dark patches are seas of lava that froze billions of years ago.',
    close: 12,
  },
  {
    name: 'The Big Dipper',
    clue: 'Seven stars that make a ladle, very high up',
    fact: 'The two stars at the front of the ladle point to the North Star.',
  },
  {
    name: 'Polaris, the North Star',
    clue: 'The star that the front of the ladle points to',
    fact: 'All night long, the whole sky turns around this one.',
  },
  {
    name: 'Arcturus',
    clue: "Follow the curve of the ladle's handle to a bright orange star",
    fact: 'A giant, 25 times as wide as the Sun.',
  },
  {
    name: 'Spica',
    clue: 'Stay on that curve until you reach a blue white one',
    fact: 'Two stars, so close that they circle each other in four days.',
  },
  {
    name: 'Saturn',
    clue: 'Just above it, a planet with rings',
    fact: 'The rings are nearly pure ice, and in most places only some ten meters thick.',
    close: 2.5,
  },
  {
    name: 'Leo, the Lion',
    clue: 'A lion. Its head is a question mark, the wrong way round',
    fact: 'The bright star at his feet is Regulus, the little king.',
  },
  {
    name: 'Jupiter and its moons',
    clue: 'Below the lion, a planet with four moons in a row',
    fact: 'Galileo saw those four in 1610, with a smaller telescope than this one.',
    close: 3,
  },
  {
    name: 'Alcor',
    clue: "A star in the ladle's handle that is really two",
    fact: 'Alcor and Mizar. Armies are said to have tested eyes with them.',
    close: 4,
  },
  {
    name: 'Boötes, the Herdsman',
    clue: 'A kite, with the orange star at its tail',
    fact: 'He has been chasing the bear around the pole for some 3,000 years.',
  },
  {
    name: 'The Northern Crown',
    clue: 'A small half circle of stars beside the kite',
    fact: 'A wedding present, the Greeks said.',
  },
  {
    name: 'Vega',
    clue: 'A brilliant white star, low over the trees',
    fact: 'In 12,000 years, this will be the North Star.',
  },
  {
    name: 'The Ring Nebula',
    clue: "A tiny smoke ring, between the two stars at the far end of Vega's small harp",
    fact: 'Gas that a dying star blew off. Our Sun will do that, too, in some five billion years.',
    close: 1.2,
  },
  {
    name: 'Hercules',
    clue: 'Between the crown and Vega, a hero with a square belly',
    fact: 'He stands on his head. Nobody knows why.',
  },
  {
    name: 'The Hercules Cluster',
    clue: 'A fuzzy spot on the side of that square',
    fact: 'Some 300,000 stars in one ball. Their light left before there were cities.',
    close: 4,
  },
  {
    name: 'Corvus, the Crow',
    clue: 'Four stars in a crooked box, to the right of Spica',
    fact: 'He was sent for water, came late, and blamed a snake.',
  },
  {
    name: 'The Beehive, a star cluster',
    clue: 'A swarm of faint stars between the lion and the twins',
    fact: 'About a thousand stars that were born together.',
    close: 10,
  },
  {
    name: 'Gemini, the Twins',
    clue: 'Two bright stars side by side, on their way down',
    fact: 'Castor looks like one star. It is six.',
  },
  {
    name: 'The Little Dipper',
    clue: 'A small ladle that hangs from the North Star',
    fact: 'Most of it is too faint to be seen from a city.',
  },
  {
    name: 'Draco, the Dragon',
    clue: 'A long dragon that winds around the small ladle',
    fact: 'One star in its tail was the North Star when the pyramids were built.',
  },
];
const SHOWN = 4;
const HOLD = 1.1;
const STAYS = 9;
const STUCK = 40;
const KEY = 'stars-found';
const SVG = 'http://www.w3.org/2000/svg'; // SHOWN: clues at a time. HOLD: how long something has to stay in the middle, STAYS how long the word about it shows, and STUCK after how long the rim begins to glow on the side where the first clue leads, all in seconds

export class Finds {
  private el = document.createElement('div');
  private list = document.createElement('section');
  private told = document.createElement('section');
  private rim = document.createElement('b');
  private sky = document.createElementNS(SVG, 'svg');
  private found = new Set<string>();
  private paths = new Map<string, SVGPathElement>();
  private held = 0;
  private holds = '';
  private left = 0;
  private since = 0;
  private view = '';
  private drawn = '';
  /** hears: something was found. */
  constructor(
    home: HTMLElement,
    private calm: boolean,
    private hears: () => void,
  ) {
    try {
      for (const n of JSON.parse(localStorage.getItem(KEY) ?? '[]'))
        if (FINDS.some(f => f.name === n)) this.found.add(n);
    } catch {
      /* then it begins anew */
    }
    this.el.id = 'finds';
    this.el.hidden = true;
    this.told.setAttribute('role', 'status');
    this.told.className = 'told';
    this.el.append(this.sky, this.rim, this.list, this.told);
    home.append(this.el);
    this.write();
  }
  private get open() {
    return FINDS.filter(f => !this.found.has(f.name));
  }
  private write() {
    const { open } = this;
    const p = (c: string, text: string) => {
      const e = document.createElement('p');
      e.className = c;
      e.textContent = text;
      return e;
    };
    const h = document.createElement('h2');
    h.textContent = open.length ? 'Can you find' : 'You found it all';
    const dots = document.createElement('div');
    dots.className = 'dots';
    dots.setAttribute('aria-label', `${this.found.size} of ${FINDS.length} found`);
    dots.append(
      ...FINDS.map((_, i) => {
        const d = document.createElement('i');
        if (i < this.found.size) d.className = 'on';
        return d;
      }),
    );
    this.list.replaceChildren(
      h,
      ...(open.length ? open.slice(0, SHOWN).map(f => p('', f.clue)) : [p('', 'The sky stays open anyway.')]),
      dots,
    );
  }
  /** Once a frame. on: the night sky shows. */
  tick(dt: number, heaven: Heaven | null, on: boolean) {
    if (this.el.hidden === on) {
      this.el.hidden = !on;
      this.view = '';
      this.since = this.held = 0;
    }
    if (!on || !heaven) return;
    const { open } = this;
    // Any of them counts, not only those on the list
    const now = open.find(f => heaven.aims(f.name, f.close));
    if (now?.name !== this.holds) {
      this.holds = now?.name ?? '';
      this.held = 0;
    }
    if (now && (this.held += dt) > HOLD) {
      this.find(now);
      return;
    }
    if (this.left > 0 && (this.left -= dt) <= 0) this.told.classList.remove('on');
    this.since += dt;
    const goal = open[0];
    const way = goal && this.since > STUCK ? heaven.toward(goal.name) : null;
    const glow = way
      ? Math.min(1, (this.since - STUCK) / 4) * Math.min(1, Math.max(0, (way.off / (heaven.fov / 2) - 0.75) * 2))
      : 0;
    this.rim.style.opacity = (glow * 0.6).toFixed(2);
    if (way && glow) this.rim.style.rotate = `${(-way.angle).toFixed(1)}deg`;
    this.lines(heaven);
  }
  private find(f: Find) {
    this.found.add(f.name);
    try {
      localStorage.setItem(KEY, JSON.stringify([...this.found]));
    } catch {
      /* then only until the page closes */
    }
    this.held = this.since = 0;
    this.holds = this.view = '';
    this.left = STAYS;
    const h = document.createElement('h2');
    const p = document.createElement('p');
    h.textContent = f.name;
    p.textContent = f.fact;
    this.told.replaceChildren(h, p);
    this.told.classList.add('on');
    this.write();
    this.hears();
  }
  /** The figures that were found, as thin lines from star to star. */
  private lines(heaven: Heaven) {
    const view = [heaven.alt.toFixed(3), heaven.az.toFixed(3), heaven.fov.toFixed(3), innerWidth, innerHeight].join();
    if (view === this.view) return;
    this.view = view;
    if (this.drawn !== `${innerWidth} ${innerHeight}`) {
      this.drawn = `${innerWidth} ${innerHeight}`;
      this.sky.setAttribute('viewBox', `0 0 ${innerWidth} ${innerHeight}`);
    }
    for (const [name, parts] of Object.entries(heaven.figures)) {
      if (!this.found.has(name)) continue;
      let path = this.paths.get(name);
      if (!path) {
        path = document.createElementNS(SVG, 'path');
        this.sky.append(path);
        this.paths.set(name, path);
        if (!this.calm) path.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 1600 });
      }
      let d = '';
      for (const row of parts)
        for (let i = 1; i < row.length; i++) {
          const a = heaven.onScreen(row[i - 1]);
          const b = heaven.onScreen(row[i]);
          if (!a || !b) continue;
          const x = b[0] - a[0];
          const y = b[1] - a[1];
          const long = Math.hypot(x, y);
          const k = Math.min(0.3, 9 / long);
          if (long > 1)
            d += `M${(a[0] + x * k).toFixed(1)} ${(a[1] + y * k).toFixed(1)}L${(b[0] - x * k).toFixed(1)} ${(b[1] - y * k).toFixed(1)}`;
        } // a little room around every star
      path.setAttribute('d', d);
    }
  }
}
