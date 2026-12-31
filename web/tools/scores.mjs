// The owner's way to the lists of the best on the PCs: shows them, or takes a line away. There is no page for it.
//   node web/tools/scores.mjs <host name>                          shows all lists
//   node web/tools/scores.mjs <host name> snake 3 "the name"       takes away number 3 of Snake, if that name stands there
//   node web/tools/scores.mjs <host name> book                     shows all pages of the log book in the shed
//   node web/tools/scores.mjs <host name> book 2 7 "the name"      takes away line 7 of page 2 of the log book, if that name stands there. The lines below it move up
// Needs the same Cloudflare sign-in as publish.mjs. It gives the service a random key for a minute, asks with it, and takes the key away again. Without a key the address does not exist.
// Both changes of the key start the service anew, so visitors are connected again for a moment and keep their places.
import { spawnSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';

const [host, game, ...more] = process.argv.slice(2);
const book = game === 'book';
const page = book ? Number(more.shift() ?? 0) : 0;
const [place, ...rest] = more;
const name = rest.join(' ');
const WRANGLER = 'wrangler@4.177.0';
const WORKER = 'my-home-walkthrough';
if (
  !host ||
  !/^[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(host) ||
  (game && !(book && !page && !more.length) && !(Number(place) > 0 && name && (!book || page > 0)))
) {
  console.log('node web/tools/scores.mjs <host name> [game place "name" | book [page line "name"]]');
  process.exit(1);
}
const wrangler = (args, input) => {
  const r = spawnSync('npx', ['--yes', WRANGLER, 'secret', ...args, '--name', WORKER], {
    input,
    encoding: 'utf8',
    env: { ...process.env, WRANGLER_SEND_METRICS: 'false', WRANGLER_HIDE_BANNER: 'true' },
  });
  if (r.status) throw new Error((r.stderr || r.stdout).trim().slice(-600));
};
const key = randomBytes(32).toString('hex');
const ask = what =>
  fetch(`https://${host}/scores`, {
    method: what ? 'POST' : 'GET',
    headers: { Authorization: `Bearer ${key}` },
    body: what && JSON.stringify(what),
  });
const show = lists => {
  for (const [g, rows] of Object.entries(lists)) {
    console.log(`\n${g}`);
    rows.forEach(([n, v], i) => console.log(`  ${String(i + 1).padStart(2)}  ${n.padEnd(14)} ${v}`));
  }
  if (!Object.keys(lists).length) console.log('All lists are empty.');
};

const write = p => {
  console.log(`\nPage ${p.page} of ${p.last}${p.worn ? ', a part of it is lost' : ''}`);
  p.lines.forEach(([n, d], i) =>
    console.log(`  ${String(i + 1).padStart(2)}  ${n.padEnd(14)} ${new Date(d * 864e5).toISOString().slice(0, 10)}`),
  );
  if (!p.lines.length) console.log('  Empty.');
};
if (book && !page) {
  // everybody may read it, so this needs no key
  const get = async n => {
    const r = await fetch(`https://${host}/logbook?page=${n}`);
    const p = r.ok ? await r.json() : null;
    if (!p) throw new Error('The log book did not open.');
    return p;
  };
  try {
    const { last } = await get(0);
    if (!last) console.log('Nobody signed yet.');
    for (let n = 1; n <= last; n++) write(await get(n));
    process.exit(0);
  } catch (e) {
    console.log(e.message);
    process.exit(1);
  }
}
let bad = false;
try {
  wrangler(['put', 'OWNER_KEY'], key);
  let r;
  for (let i = 0; i < 30; i++) {
    r = await ask();
    if (r.ok) break;
    await new Promise(f => setTimeout(f, 2000));
  }
  if (!r.ok) throw new Error('The service did not take the key.');
  if (book) {
    const { gone, page: now } = await (await ask({ game, page, place: Number(place), name })).json();
    console.log(gone ? `Gone: ${name}` : 'Nothing was taken away. Another name stands there.');
    bad = !gone;
    if (now) write(now);
  } else if (game) {
    const { gone, lists } = await (await ask({ game, place: Number(place), name })).json();
    console.log(gone ? `Gone: ${name}` : 'Nothing was taken away. Another name stands there.');
    bad = !gone;
    show(lists);
  } else show((await r.json()).lists);
} catch (e) {
  bad = true;
  console.log(e.message);
} finally {
  try {
    wrangler(['delete', 'OWNER_KEY']);
    let open = true;
    for (let i = 0; i < 20 && open; i++) {
      open = (await ask()).ok;
      if (open) await new Promise(f => setTimeout(f, 2000));
    }
    if (open) throw new Error('The address still answers.');
  } catch (e) {
    bad = true;
    console.log(
      `THE KEY IS STILL THERE. Take it away: npx ${WRANGLER} secret delete OWNER_KEY --name ${WORKER}\n${e.message}`,
    );
  }
}
process.exit(bad ? 1 : 0);
