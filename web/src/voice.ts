// Talking with the others in the house: the choices in the menu, the microphone, and the signs for who is heard. The connections are in engine/calls.ts, the sound in engine/voices.ts.
import type { Vector3 } from 'three/webgpu';
import { HEARS, SPEAKS, type Voiced } from '../server/voice';
import { Calls } from './engine/calls';
import { touch } from './engine/controls';
import type { Together } from './engine/together';
import { Meter, Voices } from './engine/voices';
import type { World } from './engine/world';
import './voice.css';

type Mode = 'on' | 'press' | 'off';
const MODES: [Mode, string][] = [
  ['on', 'Always on'],
  ['press', touch ? 'Hold to talk' : 'Press to talk'],
  ['off', 'Off'],
];
const KEY = 'KeyZ';
const EVERY = 0.1;
const AGAIN = 10_000; // seconds between two looks at everything, and milliseconds until a microphone that failed is tried again
const read = (k: string) => {
  try {
    return localStorage.getItem(k);
  } catch {
    return null;
  }
};
const write = (k: string, v: string | null) => {
  try {
    if (v === null) localStorage.removeItem(k);
    else localStorage.setItem(k, v);
  } catch {
    /* private windows may refuse */
  }
};
const MIC =
  '<svg viewBox="0 0 24 24"><path d="M12 3.5a3 3 0 0 1 3 3V12a3 3 0 0 1-6 0V6.5a3 3 0 0 1 3-3zM5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3M8.5 21h7"/></svg>';
const make = (tag: string, id: string) => {
  const e = document.createElement(tag);
  e.id = id;
  return e;
};
const face = (who: number) => `data/people/person-${'abcd'[who] ?? 'a'}.webp`;

export class VoiceChat {
  private mode: Mode = MODES.find(m => m[0] === read('voice'))?.[0] ?? 'on';
  private deaf = read('voice-mute') === '1';
  /** The visitor said no to the browser. They are not asked again until they choose a mode anew. */
  private refused = read('voice-refused') === '1';
  /** The service has a relay. Without one nothing here shows, and nobody is asked for a microphone. */
  private can = false;
  private others: Voiced[] = [];
  private quiet = new Set<number>();
  private told = '';
  private inside = false;
  private walking = () => false;
  private since = 0;
  private checked = 0;
  private stream: MediaStream | null = null;
  private track: MediaStreamTrack | null = null;
  private meter: Meter | null = null;
  private asking: Promise<void> | null = null;
  private failed = -Infinity;
  private state: PermissionState | '' = '';
  private pressed = false;
  private world: World | null = null;
  private voices: Voices | null = null;
  private early = new Map<string, MediaStreamTrack>();
  private calls: Calls;
  private row = make('div', 'voicerow');
  private sign = make('div', 'voice');
  private hint = make('div', 'voicehint');
  private hold = make('button', 'talk');
  private drawn = '';
  /** The page shows other keys now. */
  changed = () => {};

  constructor(private link: Together) {
    this.calls = new Calls(
      (who, what) => link.ask('call', who, what),
      () => link.ask('relay'),
      (page, track) => {
        if (this.voices) this.voices.hear(page, track);
        else if (track) this.early.set(page, track);
        else this.early.delete(page);
      },
    );
    link.talk = (kind, a, b) => {
      if (kind === 'you') {
        this.told = '';
        this.tell();
      } else if (kind === 'voices') this.set(a);
      else if (kind === 'call') this.calls.hear(a, b);
      else if (kind === 'relay') this.calls.relay(a);
    };
    void navigator.permissions
      ?.query({ name: 'microphone' as PermissionName })
      .then(p => {
        const now = () => {
          this.state = p.state;
          if (p.state !== 'prompt') this.refuse(p.state === 'denied');
          this.look();
        };
        p.onchange = now;
        now();
      })
      .catch(() => {}); // some browsers do not tell
    addEventListener('keydown', e => {
      if (e.code === KEY && !e.repeat && !e.ctrlKey && !e.metaKey && !e.altKey) this.press(true);
    });
    addEventListener('keyup', e => {
      if (e.code === KEY) this.press(false);
    });
    addEventListener('blur', () => this.press(false));
    document.addEventListener('visibilitychange', () => {
      this.press(false);
      this.look();
    });
    addEventListener('pagehide', () => this.shut());
    this.hold.textContent = 'Talk';
    this.hold.onpointerdown = e => {
      e.preventDefault();
      this.hold.setPointerCapture(e.pointerId);
      this.press(true);
    };
    this.hold.onpointerup = this.hold.onpointercancel = () => this.press(false);
    this.hold.oncontextmenu = e => e.preventDefault();
    this.hold.hidden = this.sign.hidden = this.hint.hidden = true;
    this.hint.setAttribute('role', 'status');
    document.getElementById('words')!.append(this.hint);
    document.body.append(this.sign);
    if (touch) document.body.append(this.hold);
    this.row.setAttribute('role', 'group');
    this.row.setAttribute('aria-label', 'Voice');
    document.getElementById('esc')!.before(this.row);
    this.draw();
  }
  /** The house is there. walking: whether the visitor has walked in. */
  join(world: World, walking: () => boolean) {
    this.world = world;
    this.walking = walking;
    this.voices = new Voices(world);
    for (const [p, t] of this.early) this.voices.hear(p, t);
    this.early.clear();
  }

  /** The key for the list in the menu. */
  get keys(): [string, string][] {
    return this.can && this.mode === 'press' ? [['Z', 'Hold to talk']] : [];
  }
  /** Somebody is here who would hear this visitor. */
  private get company() {
    return this.others.some(o => o[1] & HEARS);
  }
  private get wanted() {
    return this.inside && this.link.on && this.mode !== 'off' && !this.refused && this.company;
  }

  // ------------------------------------------------ the microphone

  /** Before the house takes the mouse: if the browser is about to ask for the microphone, it asks first. A second click does not wait. */
  before(go: () => void) {
    if (this.link.on) this.inside = true;
    this.tell();
    this.look();
    if (!this.asking || this.state === 'granted' || this.waits) {
      this.waits = null;
      go();
      return;
    }
    const mine = (this.waits = {});
    void this.asking.then(() => {
      if (this.waits === mine) {
        this.waits = null;
        go();
      }
    });
  }
  private waits: object | null = null;
  private open() {
    if (this.asking) return this.asking;
    if (!navigator.mediaDevices?.getUserMedia) {
      this.failed = Infinity;
      return Promise.resolve();
    }
    return (this.asking = navigator.mediaDevices
      .getUserMedia({
        audio: {
          echoCancellation: 'all' as unknown as boolean,
          noiseSuppression: true,
          autoGainControl: true,
          channelCount: 1,
        },
      }) // all: also what the house plays. Browsers that only know yes and no take it for a yes
      .then(s => {
        this.stream = s;
        const [t] = s.getAudioTracks();
        t.enabled = false;
        t.onended = () => {
          this.failed = performance.now();
          this.shut();
        };
        this.track = t;
        this.refuse(false);
      })
      .catch(e => {
        if (e?.name === 'NotAllowedError') this.refuse(true);
        else this.failed = performance.now();
      })
      .finally(() => {
        this.asking = null;
        this.look();
      }));
  }
  private refuse(yes: boolean) {
    if (yes === this.refused) return;
    this.refused = yes;
    write('voice-refused', yes ? '1' : null);
    this.tell();
  }
  private shut() {
    for (const t of this.stream?.getTracks() ?? []) {
      t.onended = null;
      t.stop();
    }
    this.stream = this.track = this.meter = null;
    this.calls.speak(null);
  }
  private press(on: boolean) {
    if (on === this.pressed || (on && this.mode !== 'press')) return;
    this.pressed = on;
    this.look();
  }
  /** Whether the others hear this visitor right now. */
  get live() {
    return !!this.track?.enabled;
  }
  /** Takes the microphone when it is needed, and gives it back when it is not. */
  private look() {
    if (!this.wanted) {
      if (this.track) this.shut();
    } else if (
      !this.track &&
      !this.asking &&
      this.state !== 'denied' &&
      performance.now() - this.failed > AGAIN &&
      !document.hidden
    )
      void this.open();
    if (this.track) {
      this.track.enabled = !document.hidden && (this.mode === 'on' || this.pressed);
      this.calls.speak(this.track);
    }
    this.draw();
  }

  // ------------------------------------------------ the others

  private get does() {
    return this.inside && this.can ? (this.mode !== 'off' && !this.refused ? SPEAKS : 0) + (this.deaf ? 0 : HEARS) : 0;
  }
  private tell() {
    const { does } = this;
    const now = `${does}`;
    if (this.link.who < 0 || !this.link.on || now === this.told || (!does && !this.told)) return;
    this.told = now;
    this.link.ask('voice', does, this.calls.page);
    this.calls.set(this.others, does);
    this.look();
  }
  private set(list: Voiced[] | null) {
    const was = this.can;
    const all = list ?? [];
    this.can = !!list;
    if (was !== this.can) this.changed();
    this.others = all.filter(o => o[2] !== this.calls.page);
    for (const v of this.quiet) if (!this.others.some(o => o[3] === v)) this.quiet.delete(v);
    this.calls.set(this.others, this.does);
    if (!was && this.can) this.tell();
    this.look();
  }

  /** ear: where this visitor's head is. */
  tick(dt: number, ear: Vector3) {
    if ((this.since += dt) < EVERY) return;
    const { since } = this;
    this.since = 0;
    if (!this.inside && this.walking() && this.link.on) this.inside = true;
    if (this.inside && !this.told) this.tell();
    this.voices?.tick(since, ear, page => {
      const o = this.others.find(q => q[2] === page);
      if (!o || this.deaf || this.quiet.has(o[3])) return null;
      const p = this.link.others.get(o[0])?.now(performance.now() / 1000);
      return p ? { x: p.x, y: p.y + p.eye, z: p.z } : null;
    });
    if (this.stream && !this.meter && this.world?.sounds.awake) {
      const { ctx } = this.world.sounds.music!;
      this.meter = new Meter(ctx, ctx.createMediaStreamSource(this.stream));
    }
    this.meter?.tick(since);
    if ((this.checked += since) > 2) {
      this.checked = 0;
      this.calls.check();
      this.look();
    } else this.draw();
  }

  // ------------------------------------------------ what one sees

  private draw() {
    const { mode, deaf, live } = this;
    const loud = live && !!this.meter?.talks;
    const talk = this.others.filter(o => this.voices?.talks(o[2])).map(o => o[0]);
    const here = this.others.filter(o => o[1] & SPEAKS);
    const ready = mode === 'press' && !!this.track;
    const asks = !!this.asking && this.state !== 'granted' && this.state !== 'denied';
    const now = [
      this.can,
      mode,
      deaf,
      live,
      loud,
      talk,
      here.map(o => `${o[0]}.${o[3]}`),
      [...this.quiet],
      ready,
      asks,
    ].join('|');
    if (now === this.drawn) return;
    this.drawn = now;
    this.row.hidden = !this.can;
    this.sign.hidden = !live && !ready && !talk.length;
    this.sign.innerHTML = `${live || ready ? `<span class="mic${live ? ' live' : ''}${loud ? ' loud' : ''}" role="img" aria-label="${live ? 'Your microphone is on' : 'Your microphone waits'}">${MIC}${live || touch ? '' : '<kbd>Z</kbd>'}</span>` : ''}${talk.map(w => `<img src="${face(w)}" alt="Character ${w + 1} is talking">`).join('')}`;
    this.hold.hidden = !ready;
    this.hold.classList.toggle('on', live);
    this.hint.hidden = !asks;
    this.hint.textContent = asks
      ? `Somebody is here. Allow the microphone to talk with them${document.pointerLockElement ? '. Esc frees the mouse' : ''}`
      : '';
    const at = this.row.contains(document.activeElement) ? (document.activeElement as HTMLElement).dataset.id : '';
    const button = (id: string, text: string, on: boolean, say: string, act: () => void) => {
      const b = document.createElement('button');
      b.dataset.id = id;
      b.textContent = text;
      b.title = say;
      b.setAttribute('aria-pressed', String(on));
      b.onclick = act;
      return b;
    };
    const label = document.createElement('span');
    label.className = live ? 'live' : '';
    label.textContent = 'Voice';
    this.row.replaceChildren(
      label,
      ...MODES.map(([m, name]) =>
        button(
          m,
          name,
          m === mode,
          m === 'on'
            ? 'Whoever is close hears you'
            : m === 'off'
              ? 'Nobody hears you'
              : 'Only while you hold the ' + (touch ? 'button' : 'key Z'),
          () => this.pick(m),
        ),
      ),
      button('mute', 'Mute others', deaf, 'You hear nobody', () => {
        this.deaf = !deaf;
        write('voice-mute', this.deaf ? '1' : null);
        this.tell();
        this.draw();
      }),
      ...(deaf
        ? []
        : here.map(([who, , , visit]) => {
            const off = this.quiet.has(visit);
            const b = button(`v${visit}`, '', off, off ? 'Hear this one again' : 'Mute this one', () => {
              if (off) this.quiet.delete(visit);
              else this.quiet.add(visit);
              this.draw();
            });
            const i = new Image();
            i.src = face(who);
            i.alt = '';
            b.className = 'one';
            b.setAttribute('aria-label', `Mute character ${who + 1}`);
            b.append(i);
            return b;
          })),
    );
    if (at) this.row.querySelector<HTMLElement>(`[data-id="${at}"]`)?.focus();
  }
  private pick(m: Mode) {
    this.mode = m;
    this.pressed = false;
    write('voice', m);
    if (m !== 'off') {
      this.failed = -Infinity;
      if (this.state !== 'denied') this.refuse(false);
    }
    this.tell();
    this.look();
    this.changed();
  }
  /** For tests. */
  get facts() {
    return {
      can: this.can,
      mode: this.mode,
      live: this.live,
      mic: !!this.track,
      asking: !!this.asking,
      connected: this.calls.on,
      others: this.others.length,
      heard: this.voices?.told ?? [],
      does: this.does,
    };
  }
}
