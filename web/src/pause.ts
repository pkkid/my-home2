// Esc stops for a moment: the first page again, with all the keys. Some of them work there too, also with a click.
import { chores } from './chores';
import { touch, type Controls } from './engine/controls';
import { PEOPLE } from './engine/people';
import type { SceneConfig } from './engine/scene';
import type { World } from './engine/world';
import type { Entrance } from './entrance';
import { FLOORS, on } from './house';
import { talk } from './lines';
import type { Panel } from './panel';
import type { VoiceChat } from './voice';

/** The keys on the first screen. Those with an act are buttons after Esc. */
export type Key = [key: string, what: string, code?: string, act?: () => void];
const KEYS: Key[] = [
  ['W A S D', 'Walk'],
  ['Mouse', 'Look around'],
  ['E', 'Open, switch, sit'],
  ['F', 'Take a remote'],
  ['Q', 'Put down, get up'],
  ['Shift', 'Hurry'],
  ['Space', 'Jump'],
  ['C', 'Duck, hold: lower, lie'],
  ...(on.games ? [['X', 'Hiding poses'] as Key] : []),
  ...(on.needs ? [['Tab', 'Needs, hold: pointer'] as Key] : []),
  ...(on.chores ? [['T', 'To do'] as Key] : []),
];
const WAVE: Key = ['V', 'Wave'];
const FINGERS: Key[] = [
  ['Drag', 'Look around'],
  ['Stick', 'Walk'],
  ['Tap', 'Open, switch, sit'],
];
const NAMES: Record<string, string> = { early: 'Early morning', day: 'Daytime', night: 'Night' };

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
/** Whether the first page is there because of Esc. */
const again = () => $('start').classList.contains('again');

function list(all: Key[]) {
  $('keys').replaceChildren(
    ...all.map(([keys, what, code, act]) => {
      const row = document.createElement(act ? 'button' : 'span');
      const text = document.createElement('span');
      text.textContent = what;
      for (const k of keys.split(' ')) {
        const b = document.createElement('kbd');
        b.textContent = k;
        row.append(b);
      }
      row.append(text);
      if (act) {
        row.onclick = () => {
          if (again()) act();
        };
        row.dataset.key = code;
      }
      return row;
    }),
  );
}

/** Before the house is there. guests: others may be in it. */
export function firstKeys(guests: boolean) {
  const more: Key[] = [
    ...(guests ? [WAVE] : []),
    ...(guests && on.games ? [['H', 'Hide and seek'] as Key] : []),
    ['N', 'Time of day'],
    ['M', 'Sound'],
  ];
  list(touch ? FINGERS : [...KEYS, ...more]);
}

interface Parts {
  world: World;
  controls: Controls;
  panel: Panel;
  door: Entrance | null;
  voice: VoiceChat | null;
  /** The log book is open, and Esc closes only that. */
  reads: () => boolean;
  shut: () => boolean;
  /** What the buttons there do, besides walking on. */
  acts: {
    hide: (() => void) | null;
    time: () => void;
    sound: () => void;
    quiet: () => boolean;
    /** Moving the furniture, in development only. */
    furniture: () => { on: boolean; toggle: () => void } | null;
    /** Jumps to one of the places, and settles once everything there is loaded. */
    visit: (camera: string) => Promise<void>;
  };
}

export class Pause {
  on = false;
  private since = 0;
  constructor(private parts: Parts) {
    const { controls, voice } = parts;
    const mine = $<HTMLImageElement>('mine');
    mine.onload = () => {
      mine.hidden = false;
    };
    mine.onerror = () => {
      mine.hidden = true;
    };
    $('esc').onclick = () => {
      if (again()) this.end();
    };
    controls.freed = () => {
      if (!parts.reads()) this.begin();
    };
    this.places(parts.world.cfg.places ?? []);
    addEventListener('keydown', e => this.key(e));
    const go = () => (this.on ? this.end() : controls.enter());
    $('enter').onclick = () => (voice && !chores.tour ? voice.before(go) : go());
    if (voice)
      voice.changed = () => {
        if (again()) this.rows();
      };
  }

  private key(e: KeyboardEvent) {
    if (e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
    const { controls, panel, shut } = this.parts;
    const esc = e.code === 'Escape';
    if (this.on) {
      if (!again()) return;
      if (!esc) this.acts().find(a => a[2] === e.code)?.[3]!();
      else if (!$('places').hidden) this.look(false);
      else if (performance.now() - this.since > 250) this.end(false); // the browser gives no mouse for Esc, so the first step or click takes it
    } else if (esc && !shut()) {
      if (panel.shut()) $('view').focus();
      else if (controls.entered && !controls.held) this.begin();
    }
  }

  begin() {
    if (this.on) return;
    this.on = true;
    this.look(false);
    this.parts.controls.hold(true);
    this.since = performance.now();
    document.exitPointerLock?.();
    talk('rest');
    this.face();
    this.parts.door?.rest();
    $<HTMLButtonElement>('esc').disabled = false;
    $('enter').textContent = 'Walk on';
    this.rows();
    $('start').classList.add('again');
    $('start').classList.remove('gone');
    $('enter').focus();
  }

  /** grab: take the mouse again right away. */
  end(grab = true) {
    if (!this.on) return;
    this.on = false;
    this.look(false);
    const { controls } = this.parts;
    controls.hold(false);
    if (grab) controls.enter();
    else controls.resume();
  }

  /** All places of the house by floor. A click on one jumps there. */
  private places(all: NonNullable<SceneConfig['places']>) {
    const { world, acts } = this.parts;
    const there = all.filter(p => world.cfg.cameras[p.camera]);
    const floor = (p: (typeof all)[number]) => p.floor ?? '';
    const floors = [...new Set([...FLOORS, ...there.map(floor)])].filter(f => there.some(p => floor(p) === f));
    $('where').hidden = !there.length;
    $('where').onclick = () => {
      if (again()) this.look(!!$('places').hidden);
    };
    let busy = false;
    $('places').replaceChildren(
      ...floors.map(f => {
        const group = document.createElement('section');
        const head = document.createElement('h2');
        head.textContent = f;
        group.append(
          head,
          ...there
            .filter(p => floor(p) === f)
            .map(p => {
              const b = document.createElement('button');
              b.textContent = p.name;
              b.dataset.camera = p.camera;
              b.onclick = async () => {
                if (busy || !again()) return;
                busy = true;
                b.classList.add('going');
                await acts.visit(p.camera).finally(() => {
                  busy = false;
                  b.classList.remove('going');
                });
                this.end();
              };
              return b;
            }),
        );
        return group;
      }),
    );
  }
  /** Shows the places instead of the keys, or the keys again. */
  private look(on: boolean) {
    $('places').hidden = !on;
    $('start').classList.toggle('places', on);
    $('where').textContent = on ? 'Back' : 'Places';
    if (on) $('places').querySelector('button')?.focus();
  }

  /** The picture of the visitor's character. */
  face() {
    $<HTMLImageElement>('mine').src = `data/people/${PEOPLE[this.parts.world.who] ?? PEOPLE[0]}.webp`;
  }

  private acts(): Key[] {
    const { world, acts } = this.parts;
    const { hide } = acts;
    const mover = import.meta.env.DEV ? acts.furniture() : null;
    /** Does it and shows what is different now. */
    const and = (act: () => void) => () => {
      act();
      this.rows();
    };
    const all: Key[] = [];
    if (hide && !chores.tour)
      all.push([
        'H',
        'Hide and seek',
        'KeyH',
        () => {
          this.end();
          hide();
        },
      ]);
    all.push(['N', NAMES[world.day.timeName] ?? world.day.timeName, 'KeyN', and(acts.time)]);
    all.push(['M', `Sound ${acts.quiet() ? 'off' : 'on'}`, 'KeyM', and(acts.sound)]);
    if (mover) all.push(['B', `move furniture: ${mover.on ? 'on' : 'off'}`, 'KeyB', and(() => mover.toggle())]);
    return all;
  }

  private rows() {
    const { voice } = this.parts;
    const at = (document.activeElement as HTMLElement)?.dataset?.key;
    const { tour } = chores;
    if (touch) list(this.acts().filter(a => a[2] !== 'KeyB'));
    else
      list([
        ...KEYS.filter(k => k[0] !== 'T' || !tour),
        ...(this.parts.door ? [WAVE] : []),
        ...(voice && !tour ? voice.keys : []),
        ...this.acts(),
        ...(import.meta.env.DEV ? [['F1', 'Note to the developers'] as Key] : []),
      ]);
    if (at) $('keys').querySelector<HTMLElement>(`[data-key=${at}]`)?.focus();
  }
}
