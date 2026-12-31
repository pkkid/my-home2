// The music of Block Party and the sounds of the sabers. The music is also the clock: the blocks go by what the visitor hears right now.
export interface Out {
  ctx: AudioContext;
  out: AudioNode;
}
const LOUD = 0.62;
const OPEN = 19000;

export class PartySound {
  private music: AudioBufferSourceNode | null = null;
  private gain: GainNode;
  private tone: BiquadFilterNode;
  private ear: AnalyserNode;
  private bands = new Uint8Array(256);
  private hiss: AudioBuffer;
  private from = 0;
  private drift: number | null = null;
  private buffers = new Map<string, Promise<{ b: AudioBuffer; skip: number }>>();
  private turn = 0;
  private voices = 0;
  constructor(private o: Out) {
    const { ctx, out } = o;
    this.gain = ctx.createGain();
    this.tone = ctx.createBiquadFilter();
    this.ear = ctx.createAnalyser();
    this.ear.fftSize = 512;
    this.ear.smoothingTimeConstant = 0.6;
    this.tone.type = 'lowpass';
    this.tone.frequency.value = OPEN;
    this.tone.Q.value = 0.6;
    this.tone.connect(this.gain).connect(out);
    this.tone.connect(this.ear);
    this.hiss = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const a = this.hiss.getChannelData(0);
    for (let i = 0; i < a.length; i++) a[i] = Math.random() * 2 - 1;
  }
  /** skip: some browsers leave a little silence in front of an MP3. The first beat tells how much. */
  load(url: string, lead: number) {
    let p = this.buffers.get(url);
    if (!p) {
      p = fetch(url)
        .then(r => {
          if (!r.ok) throw new Error(`${r.status}`);
          return r.arrayBuffer();
        })
        .then(a => this.o.ctx.decodeAudioData(a))
        .then(b => {
          const a = b.getChannelData(0);
          const n = Math.min(a.length, b.sampleRate);
          let i = 0;
          while (i < n && Math.abs(a[i]) < 0.03) i++;
          const skip = i / b.sampleRate - lead;
          return { b, skip: Math.abs(skip) < 0.12 ? skip : 0 };
        });
      this.buffers.set(url, p);
      p.catch(() => this.buffers.delete(url));
    }
    return p;
  }
  /** Starts a song at a moment of its own time, which may lie before its beginning. */
  play({ b, skip }: { b: AudioBuffer; skip: number }, at: number) {
    this.stop(0.03);
    const { ctx } = this.o;
    const t = ctx.currentTime + 0.06;
    const s = this.source(b);
    this.gain.gain.cancelScheduledValues(t);
    this.gain.gain.setValueAtTime(0, t);
    this.gain.gain.linearRampToValueAtTime(LOUD, t + (at > 0 ? 0.4 : 0.01));
    this.clear();
    if (at < 0) s.start(t - at, Math.max(0, skip));
    else s.start(t, at + skip);
    this.from = t - at + (at < 0 ? Math.min(0, skip) : 0);
  }
  private source(b: AudioBuffer) {
    const s = this.o.ctx.createBufferSource();
    s.buffer = b;
    s.connect(this.tone);
    this.music = s;
    return s;
  }
  private clear() {
    const { tone } = this;
    const t = this.o.ctx.currentTime;
    tone.frequency.cancelScheduledValues(t);
    tone.frequency.setValueAtTime(OPEN, t);
  }
  /** A quiet round of the best part, as if from the house next door. */
  async preview(song: Promise<{ b: AudioBuffer; skip: number }>, from: number, to: number) {
    const turn = ++this.turn;
    const { b, skip } = await song;
    if (turn !== this.turn) return;
    this.stop(0.25);
    this.turn = turn;
    const { ctx } = this.o;
    const t = ctx.currentTime;
    const s = this.source(b);
    s.loop = true;
    s.loopStart = from + skip;
    s.loopEnd = to + skip;
    this.gain.gain.cancelScheduledValues(t);
    this.gain.gain.setValueAtTime(0, t);
    this.gain.gain.linearRampToValueAtTime(LOUD * 0.5, t + 0.8);
    this.tone.frequency.cancelScheduledValues(t);
    this.tone.frequency.setValueAtTime(1100, t);
    s.start(t, from + skip);
    this.from = t - from;
  }
  stop(fade = 0.2) {
    this.turn++;
    const { music } = this;
    if (!music) return;
    this.music = null;
    const { ctx } = this.o;
    const t = ctx.currentTime;
    const g = this.gain.gain;
    const old = music;
    g.cancelScheduledValues(t);
    g.setTargetAtTime(0, t, fade / 4);
    old.stop(t + fade);
    old.onended = () => old.disconnect();
  }
  /** The record runs down. */
  fail() {
    const { music } = this;
    const { ctx } = this.o;
    const t = ctx.currentTime;
    if (!music) return;
    music.playbackRate.setValueAtTime(1, t);
    music.playbackRate.linearRampToValueAtTime(0.25, t + 1.4);
    this.tone.frequency.cancelScheduledValues(t);
    this.tone.frequency.setValueAtTime(6000, t);
    this.tone.frequency.exponentialRampToValueAtTime(220, t + 1.4);
    this.gain.gain.setTargetAtTime(0, t + 0.8, 0.25);
  }
  /** A miss: for a moment the music sounds as if from under a pillow. */
  dull() {
    const f = this.tone.frequency;
    const t = this.o.ctx.currentTime;
    f.cancelScheduledValues(t);
    f.setValueAtTime(700, t);
    f.setValueAtTime(700, t + 0.12);
    f.exponentialRampToValueAtTime(OPEN, t + 0.5);
  }

  /** How far the song is for the ear of the visitor, at a time of the page (performance.now). The clock of the sound card moves in steps, so it is only followed slowly. */
  heard(ms: number) {
    const { ctx } = this.o;
    const now = performance.now() / 1000;
    const is = ctx.currentTime - now;
    if (this.drift === null || Math.abs(is - this.drift) > 0.04) this.drift = is;
    else this.drift += (is - this.drift) * 0.04;
    return ms / 1000 + this.drift - this.from - this.lag;
  }
  /** How long a sound takes from here to the ear. */
  get lag() {
    const { ctx } = this.o;
    const l = ctx.outputLatency || ctx.baseLatency || 0;
    return l < 0.5 ? l : 0;
  }
  /** How loud the music is from low to high, from 0 to 1. */
  level(k: number) {
    return this.bands[Math.floor(1 + 90 * k ** 1.7)] / 255;
  }
  listen() {
    this.ear.getByteFrequencyData(this.bands);
  }

  // ------------------------------------------------ sabers

  private rush(
    last: number,
    from: number,
    to: number,
    loud: number,
    q: number,
    side: number,
    kind: BiquadFilterType = 'bandpass',
  ) {
    if (this.voices > 14) return;
    const { ctx, out } = this.o;
    const t = ctx.currentTime;
    const s = ctx.createBufferSource();
    const f = ctx.createBiquadFilter();
    const g = ctx.createGain();
    const p = ctx.createStereoPanner();
    s.buffer = this.hiss;
    f.type = kind;
    f.Q.value = q;
    f.frequency.setValueAtTime(from, t);
    f.frequency.exponentialRampToValueAtTime(to, t + last);
    g.gain.setValueAtTime(loud, t);
    g.gain.exponentialRampToValueAtTime(1e-4, t + last);
    p.pan.value = side * 0.45;
    s.connect(f).connect(g).connect(p).connect(out);
    s.start(t, Math.random() * 0.6);
    s.stop(t + last);
    this.voices++;
    s.onended = () => {
      this.voices--;
      p.disconnect();
    };
  }
  tone1(hz: number, last: number, loud: number, side = 0, wait = 0, to = hz, shape: OscillatorType = 'sine') {
    if (this.voices > 14) return;
    const { ctx, out } = this.o;
    const t = ctx.currentTime + wait;
    const s = ctx.createOscillator();
    const g = ctx.createGain();
    const p = ctx.createStereoPanner();
    s.type = shape;
    s.frequency.setValueAtTime(hz, t);
    if (to !== hz) s.frequency.exponentialRampToValueAtTime(to, t + last);
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(loud, t + 0.002);
    g.gain.exponentialRampToValueAtTime(1e-4, t + last);
    p.pan.value = side * 0.45;
    s.connect(g).connect(p).connect(out);
    s.start(t);
    s.stop(t + last + 0.02);
    this.voices++;
    s.onended = () => {
      this.voices--;
      p.disconnect();
    };
  }
  cut(points: number, side: number) {
    const k = points / 100;
    this.rush(0.16, 7500, 1400, 0.5 * (0.6 + 0.4 * k), 0.9, side);
    this.tone1(210, 0.09, 0.22, side, 0, 70);
    if (points >= 95) this.tone1(3136, 0.16, 0.035, side);
  }
  swish(side: number) {
    this.rush(0.14, 900, 2600, 0.11, 1.2, side);
  }
  miss() {
    this.tone1(130, 0.2, 0.28, 0, 0, 55, 'triangle');
    this.dull();
  }
  tick(high: boolean) {
    this.tone1(high ? 1320 : 880, 0.07, 0.12);
  }
  pick(k = 0) {
    this.tone1(620 + k * 90, 0.06, 0.07, 0, 0, 760 + k * 90, 'triangle');
  }
  tune(notes: number[], each = 0.09) {
    notes.forEach((n, i) => this.tone1(440 * 2 ** ((n - 69) / 12), each * 3, 0.1, 0, i * each, undefined, 'triangle'));
  }
  end() {
    this.stop(0.3);
    setTimeout(() => {
      this.gain.disconnect();
      this.tone.disconnect();
    }, 500);
  }
}
