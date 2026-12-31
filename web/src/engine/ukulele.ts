// The ukulele that hangs in a kids' room. Whoever has it in the hand plays a whole short song with E, or strums chords with 1 to 4. Song and sound are in ukulele-song.ts, and how it is held is in duet.ts.
// There is only one, so only one visitor can play. Everybody else hears it from where that visitor is.
import * as THREE from 'three/webgpu';
import { UKULELE } from './duet';
import { CHORDS, handAt, pluck, SCORE, SONG, strummed } from './ukulele-song';
import type { World } from './world';

const SAY = 5;
const AHEAD = 0.18;
const SOON = 0.1; // seconds between two words about a song that goes on, how far ahead notes are given to the sound card, and how often others hear about strums at most
const LINGERS = 3; // so long after a strum it still counts as playing

/** The strings, the wooden body around them, and the place they are at. */
class Voice {
  private strings = new Map<number, AudioBuffer>();
  private into: GainNode;
  private hush: GainNode;
  private at: PannerNode;
  private going = new Set<AudioBufferSourceNode>();
  constructor(
    readonly ctx: AudioContext,
    out: AudioNode,
  ) {
    this.into = ctx.createGain();
    this.into.gain.value = 0.42;
    this.hush = ctx.createGain();
    this.hush.connect(this.into);
    const p = (this.at = ctx.createPanner());
    p.panningModel = 'equalpower';
    p.distanceModel = 'inverse';
    p.refDistance = 1.1;
    p.rolloffFactor = 1.15;
    let last: AudioNode = this.into;
    for (const [hz, q, db] of [
      [270, 1.6, 5],
      [560, 2.2, 4],
      [1150, 1.4, 2],
    ]) {
      const f = ctx.createBiquadFilter();
      f.type = 'peaking';
      f.frequency.value = hz;
      f.Q.value = q;
      f.gain.value = db;
      last.connect(f);
      last = f;
    }
    const dull = ctx.createBiquadFilter();
    dull.type = 'lowpass';
    dull.frequency.value = 6200;
    dull.Q.value = 0.4;
    last.connect(dull).connect(p).connect(out);
  }
  /** Makes one more string ready. Returns false once all are. */
  ready() {
    for (const { midi } of SCORE)
      if (!this.strings.has(midi)) {
        this.string(midi);
        return true;
      }
    for (const [n] of CHORDS)
      for (const { midi } of strummed({ t: 0, chord: n, down: true, loud: 1 }))
        if (!this.strings.has(midi)) {
          this.string(midi);
          return true;
        }
    return false;
  }
  private string(midi: number) {
    let b = this.strings.get(midi);
    if (!b) {
      const data = pluck(midi, this.ctx.sampleRate);
      b = this.ctx.createBuffer(1, data.length, this.ctx.sampleRate);
      b.copyToChannel(data, 0);
      this.strings.set(midi, b);
    }
    return b;
  }
  /** when: in the time of the sound card. */
  play(midi: number, loud: number, when: number) {
    const { ctx } = this;
    const s = ctx.createBufferSource();
    const g = ctx.createGain();
    s.buffer = this.string(midi);
    s.playbackRate.value = 1 + (Math.random() - 0.5) * 0.002;
    g.gain.value = loud ** 1.3;
    s.connect(g).connect(this.hush);
    s.start(Math.max(when, ctx.currentTime));
    this.going.add(s);
    s.onended = () => {
      this.going.delete(s);
      g.disconnect();
    };
  }
  /** A hand on all strings. */
  stop() {
    const t = this.ctx.currentTime;
    this.hush.gain.setTargetAtTime(0, t, 0.05);
    for (const s of this.going) s.stop(t + 0.4);
    this.hush = this.ctx.createGain();
    this.hush.connect(this.into);
  }
  move(p: THREE.Vector3) {
    const { at } = this;
    const t = this.ctx.currentTime;
    for (const [a, v] of [
      [at.positionX, p.x],
      [at.positionY, p.y],
      [at.positionZ, p.z],
    ] as const)
      a.setTargetAtTime(v, t, 0.03);
  }
}

export class Ukulele {
  playing = false;
  private time = 0;
  private next = 0;
  private strums = 0;
  private chord = 0;
  private since = LINGERS + 1;
  private down = false;
  private said = 0;
  private told: number[] = [0, 0, 0, 0];
  private who = -1;
  private had = false;
  private voice: Voice | null = null;
  private t0 = 0;
  private readonly at = new THREE.Vector3();
  private readonly keys: HTMLElement | null = null;
  constructor(
    private world: World,
    touch: boolean,
  ) {
    world.shared.set('ukulele', { start: '0,0,0,0', news: () => this.news(), hear: v => this.hear(v) });
    if (touch) {
      const box = (this.keys = document.createElement('div'));
      box.id = 'chords';
      box.hidden = true;
      box.append(
        ...CHORDS.map(([n], i) => {
          const b = document.createElement('button');
          b.textContent = n;
          b.onpointerdown = e => {
            e.preventDefault();
            this.strum(i);
          };
          return b;
        }),
      );
      document.body.append(box);
    }
  }
  private get thing() {
    const { carry } = this.world;
    return carry.held && UKULELE.test(carry.held.cfg.item)
      ? carry.held
      : (carry.things.find(t => t.holder >= 0 && UKULELE.test(t.cfg.item)) ?? null);
  }
  /** This visitor has it in the hands. */
  get mine() {
    const { held } = this.world.carry;
    return !!held && UKULELE.test(held.cfg.item);
  }
  /** For the needs: whether there is music. */
  get busy() {
    return this.mine && (this.playing || this.since < LINGERS);
  }
  /** What E does. */
  readonly action = () =>
    this.mine
      ? {
          label: this.playing ? 'Stop playing' : `Play ${SONG.title}`,
          use: () => {
            if (this.playing) this.stop();
            else this.start(0);
          },
        }
      : null;
  get hint() {
    return !this.mine || this.playing || this.keys
      ? ''
      : `${CHORDS.map((_, i) => `<kbd>${i + 1}</kbd>`).join('')}strum`;
  }
  key(code: string) {
    const n = /^(?:Digit|Numpad)([1-4])$/.exec(code);
    if (!n || !this.mine || !this.world.carry.paired) return false;
    this.strum(+n[1] - 1);
    return true;
  }

  private start(at: number) {
    this.playing = true;
    this.time = at;
    this.next = SCORE.findIndex(n => n.t >= at - 0.03);
    if (this.next < 0) this.next = SCORE.length;
    this.said = SAY;
    const v = this.tune();
    this.t0 = v ? v.ctx.currentTime - at : 0;
  }
  private stop() {
    this.playing = false;
    this.since = LINGERS + 1;
    this.voice?.stop();
  }
  private strum(i: number) {
    if (this.playing) this.stop();
    this.strums = (this.strums % 1000) + 1;
    this.sound(i);
  }
  private sound(i: number) {
    this.chord = i;
    this.since = 0;
    this.down = !this.down;
    const v = this.tune();
    if (v)
      for (const p of strummed({ t: 0.02, chord: CHORDS[i][0], down: this.down, loud: 0.85 }))
        v.play(p.midi, p.loud * 0.8, v.ctx.currentTime + p.t);
  }
  private tune() {
    if (this.voice) return this.voice;
    const m = this.world.sounds.music;
    return m ? (this.voice = new Voice(m.ctx, m.out)) : null;
  }

  /** What the others have to know. Whoever only listens says what they heard last, so they never talk over the player. */
  private news() {
    if (!this.mine) return this.told;
    const [on, , n] = this.told;
    const now = this.playing ? 1 : 0;
    if (now !== on || (n !== this.strums && this.said >= SOON) || (this.playing && this.said >= SAY)) {
      this.said = 0;
      this.told = [now, Math.round(this.time * 100) / 100, this.strums, this.chord];
    }
    return this.told;
  }
  private hear(v: number[]) {
    if (this.mine) return;
    const [on, time, strums, chord] = v;
    const before = this.told;
    this.told = [...v];
    if (!this.thing) {
      if (this.playing) this.stop();
      return;
    }
    if (on) {
      if (!this.playing || Math.abs(this.time - time) > 0.6) {
        if (this.playing) this.voice?.stop();
        this.start(time);
      }
    } else {
      if (this.playing) this.stop();
      if (strums && strums !== before[2] && CHORDS[chord]) this.sound(chord);
    }
  }

  /** How the hands of somebody are on it. */
  pose(who: number) {
    const t = this.thing;
    if (!t || (t === this.world.carry.held ? this.world.who : t.holder) !== who) return null;
    return { chord: this.fingers, swing: this.swing };
  }
  private get fingers(): string {
    if (this.playing) {
      const s = SONG.strokes;
      const i = s.findIndex(q => q.t > this.time + 0.06);
      return s[i < 0 ? s.length - 1 : Math.max(0, i - 1)].chord;
    }
    return this.since < 60 ? CHORDS[this.chord][0] : 'open';
  }
  private get swing() {
    if (this.playing) return handAt(this.time);
    const side = this.down ? 1 : -1;
    const t = this.since;
    if (t > 2) return -0.6;
    const k = Math.min(1, t / 0.09);
    const back = THREE.MathUtils.smoothstep(t, 0.5, 1.1);
    return THREE.MathUtils.lerp(side * (2 * k - 1), -0.6, back);
  }

  tick(dt: number, eye: THREE.Vector3) {
    const { world } = this;
    const t = this.thing;
    const mine = this.mine;
    const who = !t ? -1 : mine ? world.who : t.holder;
    if (mine !== this.had) {
      this.had = mine;
      if (mine) {
        this.strums = this.told[2];
        world.carry.works.set(t!.cfg.item, this.action);
      } else this.told = [0, 0, this.strums, this.chord];
    }
    if (who !== this.who) {
      if (this.playing) this.stop();
      this.who = who;
      this.since = LINGERS + 61;
    }
    if (this.keys && this.keys.hidden === mine) this.keys.hidden = !mine;
    if (!t) return;
    this.said += dt;
    this.since += dt;
    if (mine) {
      this.at.copy(eye);
      this.at.y -= 0.3;
      this.tune()?.ready();
    } else {
      const p = world.dartroom.spot(who);
      if (p) this.at.copy(p.at).setY(p.at.y + 1.1);
    }
    this.voice?.move(this.at);
    if (this.playing) {
      const v = this.tune();
      this.time += dt;
      if (v && v.ctx.state === 'running') {
        const real = v.ctx.currentTime - this.t0;
        if (Math.abs(real - this.time) > 0.5) this.t0 += real - this.time;
        else this.time += (real - this.time) * Math.min(1, dt * 6);
      }
      while (this.next < SCORE.length && SCORE[this.next].t < this.time + AHEAD) {
        const n = SCORE[this.next++];
        v?.play(n.midi, n.loud, this.t0 + n.t);
      }
      if (this.time >= SONG.length) this.stop();
    }
    if (mine) {
      world.carry.swing = this.swing;
      world.crowd.me?.press(this.fingers, dt);
    }
  }
}
