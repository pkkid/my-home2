// The connections for voices, from browser to browser (WebRTC), one for every other visitor who takes part. The service only passes on what sets them up.
// On the real site they go through a relay, so that nobody learns the address of anybody else. Without the relay there are no voices there.
import { HEARS, SPEAKS, talks, type Voiced } from '../../server/voice';

/** What two pages tell each other. page: from and to, so that nothing meant for an earlier page is taken for ours. n: which attempt it belongs to. */
interface Word {
  page: [string, string];
  n: number;
  say?: { type: 'offer' | 'answer'; sdp: string };
  ways?: RTCIceCandidateInit[];
  again?: boolean;
}
export interface Access {
  servers: RTCIceServer[] | null;
  seconds: number;
}

const PATIENCE = 15_000;
const SHUT = 5 * 60_000;
const SLOW = 12_000; // milliseconds: until an attempt counts as failed, how long nobody asks again after a no, and how long the service may take to answer
/** Quiet moments are hardly sent, and a voice needs little. Whoever receives says so. */
const thrifty = (sdp: string) => {
  const type = /a=rtpmap:(\d+) opus/i.exec(sdp)?.[1];
  return type ? sdp.replace(new RegExp(`(a=fmtp:${type} [^\\r\\n]*)`), '$1;usedtx=1;maxaveragebitrate=32000') : sdp;
};
/** One sound and nothing else, whatever the other page tries. */
const plain = (sdp: unknown): sdp is string =>
  typeof sdp === 'string' && sdp.match(/^m=/gm)?.length === 1 && /^m=audio /m.test(sdp);

class Call {
  private pc: RTCPeerConnection | null = null;
  private sender: RTCRtpSender | null = null;
  private work: Promise<unknown> = Promise.resolve();
  private ways: RTCIceCandidateInit[] = [];
  private timer = 0;
  private n = 0;
  private began = 0;
  private tries = 0;
  private over = false;
  who: number;
  constructor(
    private all: Calls,
    who: number,
    readonly page: string,
  ) {
    this.who = who;
    if (this.leads) this.start();
  }
  /** One of the two always begins, so they never talk at the same time. */
  private get leads() {
    return this.all.page < this.page;
  }
  get on() {
    return this.pc?.connectionState === 'connected';
  }

  private then(job: () => Promise<unknown>) {
    this.work = this.work
      .then(() => (this.over ? undefined : job()))
      .catch(e => {
        if (!this.over) console.warn('Voice:', (e as Error).message);
      });
  }
  private send(w: Omit<Word, 'page' | 'n'>) {
    if (!this.over) this.all.send(this.who, { page: [this.all.page, this.page], n: this.n, ...w });
  }

  /** A new attempt. */
  private start() {
    this.n++;
    this.began = performance.now();
    this.then(async () => {
      if (!(await this.open())) return;
      await this.offer();
    });
  }
  private async open() {
    this.close();
    const config = await this.all.config();
    if (!config || this.over) return false;
    const pc = (this.pc = new RTCPeerConnection(config));
    pc.onicecandidate = e => {
      if (!e.candidate?.candidate) return;
      this.ways.push(e.candidate.toJSON());
      this.timer ||= window.setTimeout(() => {
        this.timer = 0;
        const ways = this.ways.splice(0);
        if (this.pc === pc) this.send({ ways });
      }, 80);
    };
    pc.ontrack = e => {
      if (this.pc === pc) this.all.heard(this.page, e.track);
    };
    pc.onconnectionstatechange = () => {
      if (this.pc !== pc) return;
      if (pc.connectionState === 'connected') this.tries = 0;
      else if (pc.connectionState === 'failed') this.renew();
    };
    return true;
  }
  private async offer(restart = false) {
    const pc = this.pc;
    if (!pc) return;
    if (!pc.getTransceivers().length) {
      const t = pc.addTransceiver('audio', { direction: 'sendrecv' });
      const opus = RTCRtpReceiver.getCapabilities?.('audio')?.codecs.filter(c => /opus/i.test(c.mimeType));
      this.sender = t.sender;
      if (opus?.length) t.setCodecPreferences?.(opus);
      await this.sender.replaceTrack(this.all.track);
    }
    await pc.setLocalDescription(await pc.createOffer({ iceRestart: restart }));
    this.send({ say: { type: 'offer', sdp: thrifty(pc.localDescription!.sdp) } });
  }
  hear(w: Word) {
    if (w.again && this.leads) {
      this.renew();
      return;
    }
    if (w.say && w.say.type === (this.leads ? 'answer' : 'offer') && plain(w.say.sdp)) {
      const { say, n } = w;
      if (this.leads) {
        if (n === this.n)
          this.then(async () => {
            if (n === this.n && this.pc?.signalingState === 'have-local-offer') await this.pc.setRemoteDescription(say);
          });
        return;
      }
      this.then(async () => {
        if (n !== this.n || !this.pc) {
          this.n = n;
          this.began = performance.now();
          if (!(await this.open())) return;
        }
        const pc = this.pc!;
        await pc.setRemoteDescription(say);
        const [t] = pc.getTransceivers();
        if (t.direction !== 'sendrecv') t.direction = 'sendrecv';
        this.sender = t.sender;
        await this.sender.replaceTrack(this.all.track);
        await pc.setLocalDescription(await pc.createAnswer());
        this.send({ say: { type: 'answer', sdp: thrifty(pc.localDescription!.sdp) } });
      });
    }
    if (Array.isArray(w.ways))
      for (const way of w.ways.slice(0, 30))
        this.then(async () => {
          if (w.n === this.n && this.pc?.remoteDescription) await this.pc.addIceCandidate(way).catch(() => {});
        });
  }
  speak(track: MediaStreamTrack | null) {
    this.then(async () => {
      await this.sender?.replaceTrack(track);
    });
  }
  /** The access to the relay is a new one, or the way broke: find another way, without a break if possible. */
  renew(config?: RTCConfiguration) {
    if (config)
      try {
        this.pc?.setConfiguration(config);
      } catch {
        /* the next attempt has it */
      }
    if (!this.leads) {
      this.send({ again: true });
      return;
    }
    this.then(async () => {
      if (this.pc?.signalingState === 'stable') await this.offer(true);
    });
  }
  /** Now and then: an attempt that leads nowhere starts anew, more and more slowly. */
  check() {
    if (this.on || !this.leads) {
      if (this.on) this.began = performance.now();
      return;
    }
    if (performance.now() - this.began > PATIENCE * 2 ** Math.min(3, this.tries)) {
      this.tries++;
      this.start();
    }
  }
  private close() {
    clearTimeout(this.timer);
    this.timer = 0;
    this.ways = [];
    const { pc } = this;
    this.pc = this.sender = null;
    if (pc) {
      pc.onicecandidate = pc.ontrack = pc.onconnectionstatechange = null;
      pc.close();
      this.all.heard(this.page, null);
    }
  }
  end() {
    this.close();
    this.over = true;
  }
}

export class Calls {
  /** A word that is new with every page. */
  readonly page = [...crypto.getRandomValues(new Uint8Array(9))].map(b => b.toString(36).padStart(2, '0')).join('');
  private calls = new Map<string, Call>();
  private access: Promise<RTCConfiguration | null> | null = null;
  private answer: ((a: Access) => void) | null = null;
  private shut = 0;
  private timer = 0;
  private direct = false;
  /** The own voice, or null while there is none. */
  track: MediaStreamTrack | null = null;
  /** ask: asks the service for the relay. heard: a voice arrived, or ended. */
  constructor(
    readonly send: (who: number, what: Word) => void,
    private ask: () => void,
    readonly heard: (page: string, track: MediaStreamTrack | null) => void,
  ) {}

  /** Who takes part now, without this visitor. does: what this visitor does, SPEAKS and HEARS added up. */
  set(others: Voiced[], does: number) {
    const now = new Set<string>();
    for (const [who, d, page] of others) {
      if (!talks(does, d)) continue;
      now.add(page);
      const c = this.calls.get(page);
      if (c) c.who = who;
      else this.calls.set(page, new Call(this, who, page));
    }
    for (const [page, c] of this.calls)
      if (!now.has(page)) {
        this.calls.delete(page);
        c.end();
      }
    if (!this.calls.size) this.leave();
  }
  hear(who: number, w: Word) {
    if (!w || !Array.isArray(w.page) || w.page[1] !== this.page || !Number.isInteger(w.n)) return;
    const c = this.calls.get(w.page[0]);
    if (c && c.who === who) c.hear(w);
  }
  speak(track: MediaStreamTrack | null) {
    if (track === this.track) return;
    this.track = track;
    for (const c of this.calls.values()) c.speak(track);
  }
  check() {
    for (const c of this.calls.values()) c.check();
  }
  /** How many are connected. */
  get on() {
    return [...this.calls.values()].filter(c => c.on).length;
  }

  /** Through the relay and no other way. While developing, straight from page to page if this computer has no relay. */
  config(): Promise<RTCConfiguration | null> {
    if (this.access) return this.access;
    if (performance.now() < this.shut) return Promise.resolve(null);
    const mine = (this.access = new Promise<Access>(ok => {
      this.answer = ok;
      this.ask();
      setTimeout(() => ok({ servers: null, seconds: 0 }), SLOW);
    }).then(({ servers, seconds }) => {
      if (this.access !== mine) return null;
      this.direct = !servers && import.meta.env.DEV;
      if (this.direct) return { iceServers: [] };
      if (!servers) {
        this.access = null;
        this.shut = performance.now() + SHUT;
        return null;
      }
      clearTimeout(this.timer);
      this.timer = window.setTimeout(() => void this.renew(), seconds * 900);
      return { iceServers: servers, iceTransportPolicy: 'relay' as const };
    }));
    return mine;
  }
  relay(a: Access) {
    this.answer?.(a);
    this.answer = null;
  }
  private async renew() {
    this.access = null;
    const c = await this.config();
    if (c) for (const q of this.calls.values()) q.renew(c);
  }
  /** Nobody is left to talk to. The service takes the access away by itself when this visitor leaves. */
  private leave() {
    clearTimeout(this.timer);
    if (!this.direct) this.access = null;
  }
}
export { HEARS, SPEAKS };
