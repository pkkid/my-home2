// The way into Cloudflare's relay, through which voices go so that visitors never learn each other's address. The relay costs money above 1,000 GB a month, so this file
// is careful: access for an hour at most, one at a time for each visitor, none left when they go, a limit for each day, and none at all once much was used this month or nobody can say how much.

/** Cloudflare secrets. TURN_KEY_ID and TURN_KEY_SECRET belong to the relay. USAGE_TOKEN may only read what was used (Account Analytics), and ACCOUNT_ID says where. */
export interface Keys {
  TURN_KEY_ID?: string;
  TURN_KEY_SECRET?: string;
  USAGE_TOKEN?: string;
  ACCOUNT_ID?: string;
}
/** What has to be remembered: the day and how often access was given on it, and what the month had used when somebody last looked. */
export interface Book {
  day: string;
  given: number;
  looked: number;
  used: number;
}
export type Server = { urls: string[]; username?: string; credential?: string };
export interface Access {
  servers: Server[];
  user: string;
  seconds: number;
}

export const SECONDS = 3600,
  DAILY = 300,
  MONTHLY = 600e9,
  LOOK = 10 * 60_000; // how long access lasts, how often it is given in a day, bytes in a month (the first 1,000 GB are free), and milliseconds between two looks at what was used
const RELAY = 'https://rtc.live.cloudflare.com/v1/turn/keys';
const USAGE = 'https://api.cloudflare.com/client/v4/graphql';
const QUERY =
  'query ($account: string!, $from: Date!, $to: Date!) { viewer { accounts(filter: { accountTag: $account }) { callsTurnUsageAdaptiveGroups(limit: 1, filter: { date_geq: $from, date_leq: $to }) { sum { egressBytes } } } } }';

export class Relay {
  private looking: Promise<void> | null = null;
  private keys: Keys;
  private book: Book | undefined;
  private keep: (b: Book) => unknown;
  private ask: typeof fetch;
  private now: () => number;
  constructor(
    keys: Keys,
    book: Book | undefined,
    keep: (b: Book) => unknown,
    ask: typeof fetch = (...a) => fetch(...a),
    now: () => number = Date.now,
  ) {
    this.keys = keys;
    this.book = book;
    this.keep = keep;
    this.ask = ask;
    this.now = now;
  }

  /** Whether it has all its keys. Without them there are no voices at all, and pages show nothing about them. */
  get ready() {
    const { TURN_KEY_ID: a, TURN_KEY_SECRET: b, USAGE_TOKEN: c, ACCOUNT_ID: d } = this.keys;
    return !!(a && b && c && d);
  }
  /** Access for one visitor, or why there is none. */
  async access(): Promise<Access | string> {
    const { keys } = this;
    if (!keys.TURN_KEY_ID || !keys.TURN_KEY_SECRET) return 'none';
    if (!keys.USAGE_TOKEN || !keys.ACCOUNT_ID) return 'blind';
    const t = this.now();
    const day = new Date(t).toISOString().slice(0, 10);
    let b = (this.book ??= { day, given: 0, looked: 0, used: 0 });
    if (b.day !== day)
      Object.assign(b, { given: 0, day, ...(b.day.slice(0, 7) !== day.slice(0, 7) && { looked: 0, used: 0 }) });
    if (b.given >= DAILY) return 'day';
    if (t - b.looked >= LOOK) {
      this.looking ??= this.look(day).finally(() => {
        this.looking = null;
      });
      try {
        await this.looking;
      } catch (e) {
        console.log('Nobody can say what the relay has used:', String(e));
        return 'blind';
      }
    }
    b = this.book;
    if (b.used >= MONTHLY) return 'month';
    if (b.given >= DAILY) return 'day';
    b.given++;
    this.keep(b);
    const r = await this.ask(`${RELAY}/${keys.TURN_KEY_ID}/credentials/generate-ice-servers`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${keys.TURN_KEY_SECRET}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ ttl: SECONDS }),
    });
    if (!r.ok) return `relay ${r.status}`;
    const { iceServers } = (await r.json()) as { iceServers: Server[] };
    const servers = [iceServers]
      .flat()
      .filter(s => s?.username && s.credential)
      .map(({ urls, username, credential }) => ({ urls: [urls].flat(), username, credential }));
    if (!servers.length) return 'relay empty';
    return { servers, user: servers[0].username!, seconds: SECONDS };
  }
  /** Takes access away again. It ends by itself within the hour if this fails. */
  async end(user: string) {
    const { TURN_KEY_ID: id, TURN_KEY_SECRET: secret } = this.keys;
    if (id && secret)
      await this.ask(`${RELAY}/${id}/credentials/${encodeURIComponent(user)}/revoke`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${secret}` },
      }).catch(() => {});
  }

  /** Asks Cloudflare what the whole account sent through the relay this month. */
  private async look(day: string) {
    const r = await this.ask(USAGE, {
      method: 'POST',
      headers: { Authorization: `Bearer ${this.keys.USAGE_TOKEN}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({
        query: QUERY,
        variables: { account: this.keys.ACCOUNT_ID, from: `${day.slice(0, 7)}-01`, to: day },
      }),
    });
    if (!r.ok) throw new Error(String(r.status));
    const { data, errors } = (await r.json()) as any;
    const groups = data?.viewer?.accounts?.[0]?.callsTurnUsageAdaptiveGroups;
    if (errors?.length || !Array.isArray(groups)) throw new Error(errors?.[0]?.message ?? 'no answer');
    const used = groups.length ? groups[0]?.sum?.egressBytes : 0;
    if (typeof used !== 'number') throw new Error('no number');
    this.book!.used = used;
    this.book!.looked = this.now();
    this.keep(this.book!);
  }
}
