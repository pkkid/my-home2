// Notes sent from the game with F1, and what the agent does with them. See docs/dev-notes.md.
//   node web/tools/devnotes.mjs list
//   node web/tools/devnotes.mjs next [--resume <name>]                 take the oldest new note
//   node web/tools/devnotes.mjs done <name> --summary "..." [--public "..."] <changed file> ...
//   node web/tools/devnotes.mjs close <name> --summary "..."           nothing had to change
//   node web/tools/devnotes.mjs ask <name> --question "..."            waiting for the owner
//   node web/tools/devnotes.mjs send                                   pass waiting notes to T3 Code again
import { execFile, execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import {
  closeSync,
  existsSync,
  mkdirSync,
  openSync,
  readdirSync,
  readFileSync,
  renameSync,
  unlinkSync,
  writeFileSync,
} from 'node:fs';
import { homedir } from 'node:os';
import { join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = resolve(fileURLToPath(import.meta.url), '../../..'),
  DIR = process.env.DEVNOTES_DIR ?? join(ROOT, '.devnotes'); // the test uses its own folder
const NAME = /^\d{4}-\d\d-\d\dT\d\d-\d\d-\d\d-\d{3}$/;
const PNG = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const file = (name, end) => {
  if (!NAME.test(name)) throw new Error(`"${name}" is not a note`);
  return join(DIR, name + end);
};
const read = name => JSON.parse(readFileSync(file(name, '.json'), 'utf8'));
const write = (name, note) => {
  const to = file(name, '.json');
  writeFileSync(to + '.part', JSON.stringify(note, null, 2) + '\n');
  renameSync(to + '.part', to);
}; // never half a file
const all = () =>
  existsSync(DIR)
    ? readdirSync(DIR)
        .filter(f => f.endsWith('.json') && NAME.test(f.slice(0, -5)))
        .map(f => f.slice(0, -5))
        .sort()
    : [];
const git = (...a) => execFileSync('git', a, { cwd: ROOT, encoding: 'utf8', maxBuffer: 1 << 26 });

/** Saves a note and its screenshot under one name. The picture goes first, so a note never points at a missing file. */
export function save({ note, png, ...context }) {
  const text = String(note ?? '').trim();
  const picture = Buffer.from(String(png ?? '').replace(/^data:image\/png;base64,/, ''), 'base64');
  if (!text) throw new Error('The note is empty');
  if (!picture.subarray(0, 8).equals(PNG)) throw new Error('The screenshot is not a PNG');
  mkdirSync(DIR, { recursive: true });
  let at = Date.now();
  let name;
  do {
    const d = new Date(at++);
    const p = (v, n = 2) => String(v).padStart(n, '0');
    name = `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}-${p(d.getMinutes())}-${p(d.getSeconds())}-${p(d.getMilliseconds(), 3)}`;
  } while (existsSync(file(name, '.json')));
  writeFileSync(file(name, '.png'), picture);
  write(name, { note: text, status: 'new', created: new Date().toISOString(), screenshot: `${name}.png`, ...context });
  return name;
}

const t3 = (...a) =>
  new Promise((ok, no) =>
    execFile('t3', a, { cwd: ROOT, timeout: 30000, maxBuffer: 1 << 26 }, (e, out, err) =>
      e ? no(new Error((err || e.message).trim().slice(-400))) : ok(out),
    ),
  );

/** Tells the "Dev notes" thread about a note. Returns "sent", or "waiting" if the thread has a question open: a message would be taken as the answer.
 * While the agent is busy with other notes it gets no message: it takes every new note by itself, and would only read this one again later. */
export async function send(name, again = false) {
  const n = read(name);
  const at = join(DIR, 'thread.json');
  const id = existsSync(at) ? JSON.parse(readFileSync(at, 'utf8')).threadId : '';
  const message = `New dev note ${name}, sent from the game:\n\n${n.note.replace(/^/gm, '> ')}\n\nScreenshot: ${file(name, '.png')}\n\nFollow docs/dev-notes.md. Start with: node web/tools/devnotes.mjs next`;
  const thread = JSON.parse(await t3('thread', 'list', '--json'));
  const mine = (Array.isArray(thread) ? thread : thread.threads).find(t => t.threadId === id);
  if (mine?.waitingForInput) return 'waiting';
  if (
    !again &&
    mine?.status === 'running' &&
    all().some(o => o !== name && ['new', 'working'].includes(read(o).status))
  )
    return 'sent';
  if (mine) await t3('thread', 'send', id, message);
  else {
    const made = JSON.parse(await t3('thread', 'start', ROOT, message, '--title', 'Dev notes', '--json'));
    writeFileSync(at, JSON.stringify({ threadId: made.threadId ?? made.id }) + '\n');
  }
  return 'sent';
}

/** Files with changes that are not committed, and what is in them. */
function unsaved() {
  const out = {};
  const parts = git('status', '--porcelain', '-z', '-uall', '--no-renames').split('\0').filter(Boolean);
  for (const p of parts) {
    const f = p.slice(3);
    const at = join(ROOT, f);
    out[f] = existsSync(at) ? createHash('sha1').update(readFileSync(at)).digest('hex') : 'deleted';
  }
  return out;
}

const finish = (name, more) => {
  write(name, { ...read(name), ...more });
  const c = file(name, '.claim');
  if (existsSync(c)) unlinkSync(c);
};
const committed = name => git('log', '--format=%h', `--grep=^Dev-Note: ${name}$`, '-1').trim();

/** Words that must never be public. They live outside the project, and without them nothing is committed. */
function secrets() {
  const at = join(homedir(), '.claude/projects', ROOT.replace(/[^A-Za-z0-9]/g, '-'), 'memory/privacy-terms.py');
  if (!existsSync(at))
    throw new Error(`The private word list is missing (${at}). Nothing was committed. Ask the owner.`);
  return execFileSync('python3', [at], { encoding: 'utf8' });
}

function done(name, { summary, public: open }, files) {
  const n = read(name);
  if (n.status !== 'working') throw new Error(`${name} is ${n.status}, not being worked on`);
  if (!summary) throw new Error('Say what changed with --summary');
  if (!files.length) throw new Error('Name the files you changed, or use "close" if nothing had to change');
  const paths = files.map(f => relative(ROOT, resolve(f)));
  const before = JSON.parse(readFileSync(file(name, '.claim'), 'utf8')).unsaved;
  const now = unsaved();
  const theirs = paths.filter(p => p in before);
  const same = paths.filter(p => !(p in now));
  if (theirs.length)
    throw new Error(
      `These files already had unfinished changes from other work, so a commit would mix both: ${theirs.join(', ')}. Use "ask" and tell the owner.`,
    );
  if (same.length) throw new Error(`No changes in: ${same.join(', ')}`);
  const terms = secrets();
  const words = terms
    .split('\n')
    .map(t => t.trim().toLowerCase())
    .filter(t => t.length > 3);
  const said = open ?? n.note;
  const first = said.split('\n')[0];
  const message = `Dev note: ${first.length > 60 ? first.slice(0, 59).trimEnd() + '...' : first}\n\nNote: ${said}\n\n${summary}\n\nDev-Note: ${name}\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\n`;
  if (words.some(w => message.toLowerCase().includes(w)))
    throw new Error(
      'The commit message contains something private. Give a neutral version of the note with --public "..." and check the summary.',
    );
  try {
    execFileSync('python3', ['pipeline/privacy_check.py'], { cwd: ROOT, input: terms, encoding: 'utf8' });
  } catch (e) {
    throw new Error(`Privacy check failed, nothing was committed:\n${e.stdout}`);
  }
  git('add', '--', ...paths);
  git('commit', '-q', '-m', message, '--', ...paths);
  const commit = committed(name);
  finish(name, { status: 'processed', summary, commit, processed: new Date().toISOString() });
  console.log(`Committed ${commit}. Not pushed.`);
}

function next(resume) {
  if (resume) {
    const n = read(resume);
    if (n.status === 'processed') throw new Error(`${resume} is already processed`);
    const commit = committed(resume);
    if (commit) {
      finish(resume, {
        status: 'processed',
        summary: n.summary ?? 'See the commit.',
        commit,
        processed: new Date().toISOString(),
      });
      console.log(`${resume} was already committed as ${commit}. Marked as processed.`);
      return;
    }
    if (n.status !== 'working') take(resume);
    show(resume);
    return;
  }
  const busy = all().filter(n => read(n).status === 'working');
  if (busy.length) {
    console.log(`Still being worked on: ${busy.join(', ')}. If that was you, run: next --resume <name>`);
    return;
  }
  const name = all().find(n => read(n).status === 'new');
  if (!name) {
    console.log('No new notes.');
    return;
  }
  take(name);
  show(name);
}
/** Only one agent can take a note: creating the claim file fails if it is already there. */
function take(name) {
  const claim = openSync(file(name, '.claim'), 'wx');
  writeFileSync(claim, JSON.stringify({ unsaved: unsaved() }));
  closeSync(claim);
  write(name, { ...read(name), status: 'working' });
}
const show = name => {
  const { note, ...rest } = read(name);
  console.log(`${name}\n\nNote: ${note}\n\nScreenshot: ${file(name, '.png')}\n\n${JSON.stringify(rest, null, 2)}`);
};

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [what, ...rest] = process.argv.slice(2);
  const flags = {};
  const names = [];
  for (let i = 0; i < rest.length; i++)
    if (rest[i].startsWith('--')) flags[rest[i].slice(2)] = rest[++i];
    else names.push(rest[i]);
  try {
    if (what === 'list')
      for (const n of all()) {
        const q = read(n);
        console.log(
          `${n}  ${q.status.padEnd(9)}  ${q.note.split('\n')[0].slice(0, 90)}${q.commit ? `  [${q.commit}]` : ''}`,
        );
      }
    else if (what === 'next') next(flags.resume);
    else if (what === 'done') done(names[0], flags, names.slice(1));
    else if (what === 'close') {
      if (!flags.summary) throw new Error('Say why with --summary');
      if (read(names[0]).status !== 'working') throw new Error('Take the note first with "next"');
      finish(names[0], { status: 'processed', summary: flags.summary, processed: new Date().toISOString() });
    } else if (what === 'ask') {
      if (!flags.question) throw new Error('Add --question');
      if (read(names[0]).status !== 'working') throw new Error('Take the note first with "next"');
      finish(names[0], { status: 'asked', question: flags.question });
    } else if (what === 'send') {
      const waiting = all().filter(n => read(n).status === 'new');
      if (!waiting.length) console.log('No new notes.');
      else console.log(`${waiting.length} new. T3 Code: ${await send(waiting[0], true)}`);
    } // the agent goes through the rest by itself
    else {
      console.log('list, next, done, close, ask, or send. See docs/dev-notes.md');
      process.exitCode = 1;
    }
  } catch (e) {
    console.error(e.message);
    process.exitCode = 1;
  }
}
