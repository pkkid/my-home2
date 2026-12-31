// Checks how the videos for the TVs are gathered, with a made-up YouTube. Run: node web/server/channels.test.mjs
import assert from 'node:assert/strict';
import { CHANNELS, feed, gather, listing, merge, ROOMS } from './channels.ts';
const now = Date.parse('2026-12-23T12:00:00Z');
const id = n => `video-${String(n).padStart(5, '0')}`;
const pause = async () => {};
const names = Object.keys(CHANNELS);
for (const r of Object.values(ROOMS)) for (const c of r) assert.ok(CHANNELS[c], c);
for (const c of names) assert.match(CHANNELS[c], /^[\w-]{22}$/);
const entry = (v, day, short) =>
  `<entry><yt:videoId>${v}</yt:videoId><link rel="alternate" href="https://www.youtube.com/${short ? `shorts/${v}` : `watch?v=${v}`}"/><published>${day}T10:00:00+00:00</published></entry>`;
const xml = (...e) => `<?xml version="1.0"?><feed>${e.join('')}</feed>`;
assert.deepEqual(feed(xml(entry(id(1), '2026-12-01'), entry(id(2), '2026-12-02', true))), {
  long: [[id(1), '2026-12-01']],
  shorts: [id(2)],
});
// Without a key: no Shorts, nothing older than a year, nothing that may not be shown elsewhere, and a channel that fails first is asked again
const calls = [];
let failed = false;
let web = async u => {
  calls.push(u);
  if (u.includes('oembed')) return new Response('', { status: u.includes(id(3)) ? 401 : 200 });
  if (u.includes('playlist_id')) return new Response('busy', { status: 503 });
  if (u.includes(CHANNELS.taskmaster) && !failed) {
    failed = true;
    return new Response('busy', { status: 503 });
  }
  if (u.includes(CHANNELS.mrbeast)) return new Response('<html>', { status: 200 });
  const k = names.findIndex(c => u.includes(CHANNELS[c])) * 100;
  return new Response(
    xml(
      entry(id(k + 1), '2026-12-01'),
      entry(id(k + 2), '2026-12-02', true),
      entry(id(3), '2026-11-02'),
      entry(id(k + 4), '2025-12-01'),
    ),
  );
};
const old = {
  made: '2026-12-16',
  channels: {
    mrbeast: [
      [id(900), '2026-10-01'],
      [id(901), '2025-12-01'],
    ],
    tested: [
      [id(902), '2026-09-01'],
      [id(202), '2026-12-02'],
    ],
  },
};
let { list, missed } = await gather(old, { get: web, pause, now });
assert.deepEqual(missed, ['mrbeast']);
assert.deepEqual(list.channels.mrbeast, [[id(900), '2026-10-01']]);
assert.deepEqual(list.channels.tested, [
  [id(201), '2026-12-01'],
  [id(902), '2026-09-01'],
]);
assert.equal(list.channels.taskmaster.length, 1);
assert.ok(calls.length <= 45, `${calls.length} requests`);
assert.equal(list.made, '2026-12-23');
// Nobody answers: everything stays as it was
({ list, missed } = await gather(old, {
  get: async () => {
    throw new Error('offline');
  },
  pause,
  now,
}));
assert.equal(missed.length, names.length);
assert.equal(list.made, old.made);
assert.equal(list.channels.tested.length, 2);
// With a key: long, public, embeddable videos only, and never more requests than allowed
const api = [];
web = async u => {
  api.push(u);
  assert.ok(u.startsWith('https://www.googleapis.com/youtube/v3/'));
  const q = new URL(u).searchParams;
  assert.equal(q.get('key'), 'made-up');
  if (u.includes('playlistItems')) {
    const k = names.findIndex(c => q.get('playlistId') === `UULF${CHANNELS[c]}`) * 100;
    const late = q.get('pageToken') ? 10 : 0;
    return Response.json({
      nextPageToken: 'more',
      items: [1, 2, 3, 4].map(n => ({
        contentDetails: {
          videoId: id(k + n + late),
          videoPublishedAt: `${late && n > 2 ? 2024 : 2026}-06-0${n}T00:00:00Z`,
        },
      })),
    });
  }
  return Response.json({
    items: q
      .get('id')
      .split(',')
      .map(v => ({
        id: v,
        status: { embeddable: !v.endsWith('2'), privacyStatus: 'public' },
        snippet: { liveBroadcastContent: 'none' },
        contentDetails: { duration: v.endsWith('3') ? 'PT58S' : 'PT1H2M' },
      })),
  });
};
({ list, missed } = await gather(null, { get: web, key: 'made-up', pause, now }));
assert.deepEqual(missed, []);
assert.deepEqual(list.channels.mrbeast.map(v => v[0]).sort(), [id(1), id(4), id(11)]);
assert.equal(api.length, names.length * 4);
// Nonsense from the network is dropped
assert.equal(listing({ made: 'x' }), null);
assert.deepEqual(
  listing({
    made: '2026-12-01',
    channels: {
      tested: [
        ['"><script>', '2026-01-01'],
        [id(5), '2026-01-01', 'more'],
      ],
      other: [],
    },
  }).channels,
  { tested: [[id(5), '2026-01-01']] },
);
assert.equal(merge(null, null, now).made, '');
console.log('ok');
