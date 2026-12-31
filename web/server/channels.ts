// What the TVs show: which channels each room has, and how to find out which long videos they posted within the last year.
// Used by the page, by the weekly job of the service (worker.ts), and by web/tools/channels.mjs, which writes the list that ships with the site.
// Only the numbers YouTube gives its videos are kept, and the day they came out. No titles, no pictures, no videos.

/** YouTube's own number of each channel, without the "UC" in front. */
export const CHANNELS: Record<string, string> = {
  mrbeast: 'X6OQ3DkcsbYNE6H8uQQuVA',
  'ryan-trahan': 'nmGIkw-KdI0W5siakKPKog',
  tested: 'iDJtJKMICpb9B1qf7qjEOA',
  hacksmith: 'jgpFI5dU-D1-kh9H1muoxQ',
  'unprofessional-idiots': 'gHmrSp9S_cvbs_iD9xcq3w',
  taskmaster: 'T5C7yaO3RVuOgwP8JVAujQ',
  'stuff-made-here': 'j1VqrHhDte54oLgPG4xpuQ',
  'rudan-brothers': 'YKM1RwsI6nhQrWPbP5MKCA',
};
const USUAL = ['mrbeast', 'ryan-trahan', 'tested', 'hacksmith'];
export const ROOMS: Record<string, string[]> = {
  usual: USUAL,
  'great-room': USUAL,
  'bedroom-2': USUAL,
  'primary-bedroom': ['unprofessional-idiots', 'taskmaster', 'stuff-made-here', 'rudan-brothers'],
};

/** A video and the day it came out, like 2026-12-20. */
export type Video = [id: string, day: string];
export interface Listing {
  made: string;
  channels: Record<string, Video[]>;
}

const YEAR = 365 * 864e5;
const KEEP = 60;
const SHORT = 181; // at most this many videos per channel. YouTube calls everything up to three minutes a Short if it stands upright
/** YouTube's own list of the long videos of a channel, newest first. */
export const longOnes = (channel: string) => `UULF${CHANNELS[channel]}`;
export const recent = (videos: Video[] | undefined, now = Date.now()) =>
  (videos ?? []).filter(([, day]) => now - Date.parse(day) < YEAR);
/** Lists come from the network, so nothing in them is taken on trust. */
export function listing(x: any): Listing | null {
  if (
    !x ||
    typeof x.made !== 'string' ||
    !Number.isFinite(Date.parse(x.made)) ||
    typeof x.channels !== 'object' ||
    !x.channels
  )
    return null;
  const channels: Listing['channels'] = {};
  for (const c in CHANNELS)
    if (Array.isArray(x.channels[c]))
      channels[c] = x.channels[c]
        .filter((v: any) => Array.isArray(v) && /^[\w-]{11}$/.test(v[0]) && /^\d{4}-\d\d-\d\d$/.test(v[1]))
        .map((v: any) => [v[0], v[1]]);
  return { made: x.made, channels };
}
/** Everything two lists know, without what is older than a year. */
export function merge(a: Listing | null, b: Listing | null, now = Date.now()): Listing {
  const channels: Listing['channels'] = {};
  for (const c in CHANNELS) {
    const all = new Map([...(a?.channels[c] ?? []), ...(b?.channels[c] ?? [])]);
    if (all.size)
      channels[c] = recent([...all], now)
        .sort((p, q) => q[1].localeCompare(p[1]))
        .slice(0, KEEP);
  }
  return { made: [a?.made ?? '', b?.made ?? ''].sort()[1], channels };
}

/** The entries of a feed. YouTube links to Shorts as /shorts/, which is the only mark they have there. */
export function feed(xml: string) {
  const long: Video[] = [];
  const shorts: string[] = [];
  for (const [, e] of xml.matchAll(/<entry>([\s\S]*?)<\/entry>/g)) {
    const id = /<yt:videoId>([\w-]{11})</.exec(e)?.[1];
    const day = /<published>(\d{4}-\d\d-\d\d)T/.exec(e)?.[1];
    if (!id || !day) continue;
    if (/<link[^>]*\/shorts\//.test(e)) shorts.push(id);
    else long.push([id, day]);
  }
  return { long, shorts };
}
const seconds = (iso: string) => {
  const m = /^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$/.exec(iso);
  return m ? (+(m[1] ?? 0) * 24 + +(m[2] ?? 0)) * 3600 + +(m[3] ?? 0) * 60 + +(m[4] ?? 0) : 0;
};

export interface Means {
  get: typeof fetch;
  key?: string;
  /** Cloudflare allows 50 requests in one go. */
  requests?: number;
  pause?: (ms: number) => Promise<unknown>;
  now?: number;
}
/** Asks YouTube what is new and adds it to the old list. missed: channels that gave no answer, which keep what they had. */
export async function gather(
  old: Listing | null,
  { get, key, requests = 45, pause = ms => new Promise(r => setTimeout(r, ms)), now = Date.now() }: Means,
): Promise<{ list: Listing; missed: string[] }> {
  let left = requests;
  const missed: string[] = [];
  const found: Listing = { made: new Date(now).toISOString().slice(0, 10), channels: {} };
  const gone = new Set<string>();
  const ask = async (url: string) => {
    if (left-- <= 0) return null;
    try {
      return await get(url, { signal: AbortSignal.timeout(10000) });
    } catch {
      return null;
    }
  };
  const api = async (what: string, q: Record<string, string>) => {
    const r = await ask(`https://www.googleapis.com/youtube/v3/${what}?${new URLSearchParams({ ...q, key: key! })}`);
    if (!r?.ok) return null;
    return (await r.json()) as any;
  };

  const byKey = async (c: string): Promise<Video[] | null> => {
    const all: Video[] = [];
    let page = '';
    for (let i = 0; i < 2; i++) {
      const list = await api('playlistItems', {
        part: 'contentDetails',
        playlistId: longOnes(c),
        maxResults: '50',
        ...(page && { pageToken: page }),
      });
      if (!list?.items) return i ? all : null;
      const days = new Map<string, string>(
        list.items.map((v: any) => [
          v.contentDetails.videoId,
          String(v.contentDetails.videoPublishedAt ?? '').slice(0, 10),
        ]),
      );
      if (!days.size) break;
      const more = await api('videos', {
        part: 'contentDetails,status,snippet',
        id: [...days.keys()].join(),
        maxResults: '50',
      });
      if (!more?.items) return i ? all : null;
      for (const v of more.items)
        if (
          v.status?.embeddable &&
          v.status.privacyStatus === 'public' &&
          v.snippet?.liveBroadcastContent === 'none' &&
          seconds(v.contentDetails?.duration ?? '') > SHORT
        )
          all.push([v.id, days.get(v.id)!]);
        else gone.add(v.id);
      page = list.nextPageToken ?? '';
      if (!page || recent([...days] as Video[], now).length < days.size) break;
    }
    return all;
  };
  const byFeed = async (c: string): Promise<Video[] | null> => {
    const read = async (q: string) => {
      const r = await ask(`https://www.youtube.com/feeds/videos.xml?${q}`);
      const t = r?.ok ? await r.text() : '';
      return t.includes('<feed') ? feed(t) : null;
    };
    const [a, b] = [await read(`channel_id=UC${CHANNELS[c]}`), await read(`playlist_id=${longOnes(c)}`)];
    for (const f of [a, b]) for (const id of f?.shorts ?? []) gone.add(id);
    return a || b ? [...(a?.long ?? []), ...(b?.long ?? [])] : null;
  };

  // The feeds often answer with an error and work a moment later, so whoever gave nothing is asked once more.
  let open = Object.keys(CHANNELS);
  for (let round = 0; round < 2 && open.length; round++) {
    if (round) await pause(4000);
    const got = await Promise.all(
      open.map(async c => [c, (key ? await byKey(c) : null) ?? (await byFeed(c))] as const),
    );
    open = [];
    for (const [c, v] of got)
      if (v) found.channels[c] = v;
      else open.push(c);
  }
  missed.push(...open);
  // Without a key, only asking for each new video tells whether other sites may show it. What stays unasked, the player finds out and skips.
  if (!key) {
    const known = new Set(
      Object.values(old?.channels ?? {})
        .flat()
        .map(v => v[0]),
    );
    const fresh = Object.values(found.channels)
      .flatMap(v => recent(v, now))
      .map(v => v[0])
      .filter(id => !known.has(id))
      .slice(0, Math.max(0, left));
    await Promise.all(
      fresh.map(async id => {
        const r = await ask(
          `https://www.youtube.com/oembed?format=json&url=${encodeURIComponent(`https://www.youtube.com/watch?v=${id}`)}`,
        );
        if (r && [401, 403, 404].includes(r.status)) gone.add(id);
        await r?.body?.cancel();
      }),
    );
  }
  const list = merge(old, found, now);
  if (missed.length === Object.keys(CHANNELS).length && old) list.made = old.made;
  for (const c in list.channels) list.channels[c] = list.channels[c].filter(v => !gone.has(v[0]));
  return { list, missed };
}
