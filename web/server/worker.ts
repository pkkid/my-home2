// The only code that runs on a server. It lets visitors see each other: one Durable Object holds the one shared house. And once a week it asks YouTube what is new
// for the TVs, which another one keeps. Everything else on the site is a plain file.
import { DurableObject } from 'cloudflare:workers';
import { gather, listing, type Listing } from './channels';
import { Keeper } from './keeper';
import { Relay, type Book, type Keys } from './relay';
import { Visitors, type Link, type Saved } from './visitors';

const LATER = 25_000;
const PART = 'condition/'; // the condition of the house is written down this long after it changed, in milliseconds, and under these names
const BOOK = 'logbook/';
const page = (n: number) => BOOK + String(n).padStart(8, '0'); // the pages of the log book, one by one. Nothing ever deletes these
const AGAIN = 6 * 36e5;
const TIMES = 8; // channels that gave no answer are asked again after so long, and so often
interface Env extends Keys {
  /** 'local' only for trying voices on this computer without a relay: `wrangler dev --var VOICES:local`. A released page connects nobody without the relay anyway. */
  VOICES?: string;
  HOUSE: DurableObjectNamespace<House>;
  CHANNELS: DurableObjectNamespace<Channels>;
  ASSETS?: Fetcher;
  /** Optional, a Cloudflare secret for YouTube's Data API. Without it the public feeds have to do. */
  YOUTUBE_KEY?: string;
  /** Only there while web/tools/scores.mjs runs. */
  OWNER_KEY?: string;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname === '/channels') {
      const list = await env.CHANNELS.getByName('all').list();
      return Response.json(list, {
        headers: { 'Cache-Control': 'public, max-age=3600', 'X-Content-Type-Options': 'nosniff' },
      });
    } // null as long as there is none
    if (
      url.pathname === '/scores' &&
      env.OWNER_KEY &&
      env.OWNER_KEY.length >= 32 &&
      (await same(request.headers.get('Authorization') ?? '', `Bearer ${env.OWNER_KEY}`))
    )
      return env.HOUSE.get(env.HOUSE.idFromName('house')).owner(
        request.method === 'POST' ? await request.json() : null,
      ); // for anybody else this address does not exist
    if (url.pathname === '/logbook') {
      const n = Number(url.searchParams.get('page'));
      return Response.json(await env.HOUSE.get(env.HOUSE.idFromName('house')).read(Number.isInteger(n) ? n : 0), {
        headers: { 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' },
      });
    } // anybody may read the log book in the shed, also without a place in the house
    if (url.pathname !== '/together') {
      const file = await env.ASSETS?.fetch(request);
      return file && file.status !== 404
        ? file
        : new Response('Not found', { status: 404, headers: { 'Cache-Control': 'no-store' } }); // while a new version arrives, a file can be missing for a moment. Browsers must not remember that
    }
    if (request.headers.get('Upgrade') !== 'websocket')
      return new Response('This address is for the walkthrough itself.', { status: 426 });
    const from = request.headers.get('Origin');
    if (!from || new URL(from).hostname !== url.hostname) return new Response('Not from here', { status: 403 }); // other sites cannot join in
    return env.HOUSE.get(env.HOUSE.idFromName('house')).fetch(request);
  },
  async scheduled(_: ScheduledController, env: Env) {
    await env.CHANNELS.getByName('all').refresh(0);
  },
};

/** Whether two texts are the same, without telling by the time it takes how much of them is. */
async function same(a: string, b: string) {
  const [p, q] = await Promise.all(
    [a, b].map(async s => new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)))),
  );
  return p.reduce((d, v, i) => d | (v ^ q[i]), 0) === 0;
}

/** Keeps the list of videos for the TVs. Nothing about visitors is in here. */
export class Channels extends DurableObject<Env> {
  async list() {
    return listing(await this.ctx.storage.get<Listing>('list'));
  }
  async refresh(times: number) {
    const { list, missed } = await gather(await this.list(), { get: (u, o) => fetch(u, o), key: this.env.YOUTUBE_KEY });
    await this.ctx.storage.put({ list, times });
    if (missed.length) console.log('No answer for', missed.join(', '));
    if (missed.length && times < TIMES) await this.ctx.storage.setAlarm(Date.now() + AGAIN);
    else await this.ctx.storage.deleteAlarm();
  }
  async alarm() {
    await this.refresh(((await this.ctx.storage.get<number>('times')) ?? 0) + 1);
  }
}

export class House extends DurableObject<Env> {
  private visitors = new Visitors();
  private keeper!: Keeper;
  private links = new Map<WebSocket, Link>();

  private relay!: Relay;
  /** Lets a visitor use the relay for their voice. Without its keys there is none, and the page then connects nobody. */
  private async admit(link: Link, key: string) {
    const a = await this.relay.access().catch(e => String(e));
    if (typeof a === 'string') console.log('No relay:', a);
    const ok = typeof a !== 'string' && this.visitors.relayed(key, a.user);
    link.send(
      JSON.stringify(['relay', ok ? { servers: a.servers, seconds: a.seconds } : { servers: null, seconds: 0 }]),
    );
    await this.keep();
  }

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    this.visitors.wants = (link, key) => ctx.waitUntil(this.admit(link, key));
    this.visitors.ends = user => ctx.waitUntil(this.relay.end(user));
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('.', '.')); // a sign of life every now and then does not wake the house
    ctx.blockConcurrencyWhile(async () => {
      this.relay = new Relay(env, await ctx.storage.get<Book>('relay'), b => ctx.storage.put('relay', b));
      this.visitors.speaking = this.relay.ready || env.VOICES === 'local';
      const { condition } = this.visitors;
      for (const n of condition.names) {
        const e = await ctx.storage.get(PART + n);
        if (e !== undefined && !condition.load(n, e)) {
          console.log('Starting afresh:', n);
          condition.again(n);
        }
      }
      await this.unshelve();
      const s = await ctx.storage.get<Saved>('house');
      const { storage } = ctx;
      this.keeper = new Keeper(
        this.visitors,
        {
          put: s => storage.put('house', s),
          clear: async () => void (await storage.delete('house')),
          alarm: t => storage.setAlarm(t),
          silence: () => storage.deleteAlarm(),
          now: Date.now,
          timer: (act, ms) =>
            setTimeout(() => {
              act();
              void this.keep(); // time may have changed a chore, too
            }, ms),
          stop: t => clearTimeout(t as ReturnType<typeof setTimeout>),
        },
        (await storage.getAlarm()) ?? 0,
        !!s,
      );
      if (!s) return;
      try {
        this.visitors.load(s);
      } catch {
        console.log('The list of visitors was damaged');
      }
      for (const ws of ctx.getWebSockets()) {
        const key = ws.deserializeAttachment() as string | null;
        const link = this.link(ws);
        if (key && !this.visitors.again(link, key)) {
          this.links.delete(ws);
          link.close('again');
        }
      } // the page then connects anew
    });
  }

  async fetch(): Promise<Response> {
    const { 0: theirs, 1: ours } = new WebSocketPair();
    this.ctx.acceptWebSocket(ours);
    return new Response(null, { status: 101, webSocket: theirs });
  }

  private link(ws: WebSocket): Link {
    let l = this.links.get(ws);
    if (!l)
      this.links.set(
        ws,
        (l = {
          send: t => {
            try {
              ws.send(t);
            } catch {
              /* it is gone, and webSocketClose will say so */
            }
          },
          close: r => {
            try {
              ws.close(1000, r);
            } catch {
              /* the same */
            }
          },
        }),
      );
    return l;
  }
  async webSocketMessage(ws: WebSocket, message: string | ArrayBuffer) {
    if (typeof message !== 'string') return;
    const link = this.link(ws);
    if (!ws.deserializeAttachment()) {
      let m: unknown;
      try {
        m = JSON.parse(message);
      } catch {
        m = null;
      }
      if (!Array.isArray(m) || m[0] !== 'hi') {
        ws.close(1008, 'wrong');
        return;
      }
      if (this.visitors.hello(link, m[1])) ws.serializeAttachment(m[1]);
    } else this.visitors.hear(link, message);
    await this.keep();
  }
  async webSocketClose(ws: WebSocket) {
    this.visitors.lost(this.link(ws));
    this.links.delete(ws);
    await this.keep();
    if (!this.links.size) await this.store();
  } // nobody is connected any more
  async webSocketError(ws: WebSocket) {
    await this.webSocketClose(ws);
  }
  async alarm() {
    await this.keeper.rang();
    await this.keep();
  }

  /** Finds the last page of the log book. If that fails, nobody writes into the book until it works, and the rest of the house goes on. */
  private async unshelve() {
    const { book } = this.visitors;
    if (book.open) return;
    try {
      const [last] = await this.ctx.storage.list({ prefix: BOOK, reverse: true, limit: 1 });
      if (!last) {
        book.begin(0);
        return;
      }
      const n = Number(last[0].slice(BOOK.length));
      if (!(Number.isInteger(n) && n > 0)) throw new Error(last[0]);
      book.begin(n, last[1]);
      if (!book.read(n) || book.read(n)!.worn) console.log('A page of the log book is damaged, and stays as it is:', n);
    } catch (e) {
      console.log('The log book did not open:', String(e));
    }
  }
  private async fetched(n: number) {
    await this.unshelve();
    const { book } = this.visitors;
    if (book.misses(n)) book.load(n, await this.ctx.storage.get(page(n)));
  }
  /** One page of the log book, or the last one for 0. Null while the book cannot be read. */
  async read(n: number) {
    await this.fetched(n);
    const { book } = this.visitors;
    if (!book.open) return null;
    const p = book.read(n || book.last) ?? { page: 0, last: book.last, lines: [] };
    book.tidy();
    return p;
  }
  /** Writes down what is new in the log book, at once. */
  private async bind() {
    const { book } = this.visitors;
    for (const [n, kept] of book.save())
      try {
        await this.ctx.storage.put(page(n), kept);
      } catch (e) {
        console.log('Could not write down page', n, String(e));
        book.again(n);
      }
  }

  /** The lists of the best and the log book, and one line less if the owner says which. */
  async owner(what: { game?: unknown; page?: unknown; place?: unknown; name?: unknown } | null) {
    if (what?.game === 'book') {
      const n = Number(what.page);
      await this.fetched(n);
      const gone = this.visitors.erase(n, Number(what.place), String(what.name));
      if (gone) await this.bind();
      return Response.json({ gone, page: this.visitors.book.read(n) }, { headers: { 'Cache-Control': 'no-store' } });
    }
    const gone = !!what && this.visitors.strike(String(what.game), Number(what.place), String(what.name));
    if (gone) await this.store();
    return Response.json({ gone, lists: this.visitors.best }, { headers: { 'Cache-Control': 'no-store' } });
  }

  private timer?: ReturnType<typeof setTimeout>;
  /** Writes down the condition of the house, as far as it changed. */
  private async store() {
    clearTimeout(this.timer);
    this.timer = undefined;
    const { condition } = this.visitors;
    for (const [name, entry] of condition.save())
      try {
        if (entry) await this.ctx.storage.put(PART + name, entry);
        else await this.ctx.storage.delete(PART + name);
      } catch (e) {
        console.log('Could not write down:', name, String(e));
        condition.again(name);
      } // the next change tries again
  }

  /** Writes down what must survive sleep, and sets the clock for the next thing to do. */
  private async keep() {
    const v = this.visitors;
    if (v.book.dirty) await this.bind();
    if (v.condition.dirty || v.book.dirty)
      this.timer ||= setTimeout(() => {
        this.timer = undefined;
        void this.store();
        void this.bind();
      }, LATER); // a timer also keeps the house awake. Asleep, it would forget what is not written down
    await this.keeper.keep(!this.links.size);
  }
}
