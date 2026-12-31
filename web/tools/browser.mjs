// Launches real Chrome with full WebGPU on an invisible virtual screen, so checks never
// open windows on the desktop. Headless Chrome has no usable WebGPU adapter on this machine.
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import { existsSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';

// Tests run one way only, so that they wait their turn, watch the memory, and stay few: node web/tools/test.mjs
if (/-(test|walk)\.mjs$/.test(process.argv[1] ?? '') && process.env.TEST_RUN !== 'yes') {
  console.log(
    'Start tests with: node web/tools/test.mjs <name>. Without a name it lists them. Read "Testing" in AGENTS.md first.',
  );
  process.exit(2);
}
// Every browser that is opened counts, also for pictures, speed, and scripts of your own. The owner set this limit after tests had taken 20 of 22 hours.
const DAY = 180;
const MINE = 30;
const root = resolve(import.meta.dirname, '../..');
const book = (() => {
  try {
    return join(dirname(realpathSync(join(root, 'build/browser.lock'))), 'browser-time.json');
  } catch {
    return '';
  }
})(); // minutes a day: everybody together, and one worktree
const today = () => new Date().toLocaleDateString('sv');
const spent = () => {
  try {
    const b = JSON.parse(readFileSync(book, 'utf8'));
    if (b.day === today()) return b;
  } catch {
    /* the first one today */
  }
  return { day: today(), used: {} };
};
/** What is left today, in minutes. */
export const budget = () => {
  const { used } = spent();
  const all = Object.values(used).reduce((a, b) => a + b, 0) / 60;
  const mine = (used[root] ?? 0) / 60;
  return { all, mine, left: Math.min(DAY - all, MINE - mine) };
};
let screens = 0; // a test may open several browsers, each on a screen of its own
export async function launch({
  width = 1920,
  height = 1080,
  webgpu = true,
  args = [],
  phone = false,
  rush = process.env.TEST_RUN === 'yes',
  haste = 1,
} = {}) {
  const time = budget();
  const began = Date.now();
  if (time.left <= 0 && process.env.OWNER_ALLOWED !== 'yes') {
    console.log(
      `No browser time left today: ${time.mine.toFixed(0)} of ${MINE} minutes used here, ${time.all.toFixed(0)} of ${DAY} by everybody. Go on without testing, and tell the owner what was not tested. Only the owner may allow more.`,
    );
    process.exit(3);
  }
  const display = `my-home-${process.pid}-${screens++}`;
  const socket = `${process.env.XDG_RUNTIME_DIR}/${display}`;
  const screen = spawn(
    'dbus-run-session',
    ['--', 'mutter', '--headless', '--no-x11', '--wayland-display', display, '--virtual-monitor', `${width}x${height}`],
    { stdio: 'ignore', detached: true },
  );
  const stop = () => {
    try {
      process.kill(-screen.pid);
    } catch {}
  };
  process.once('exit', () => {
    stop();
    if (book && process.env.OWNER_ALLOWED !== 'yes') {
      const b = spent();
      b.used[root] = Math.round((b.used[root] ?? 0) + (Date.now() - began) / 1000);
      writeFileSync(book, JSON.stringify(b));
    }
  });
  if (process.env.TEST_RUN && !process.listenerCount('SIGTERM')) process.once('SIGTERM', () => process.exit(143)); // so that nothing is left behind
  for (let i = 0; i < 100 && !existsSync(socket); i++) await new Promise(r => setTimeout(r, 100));
  if (!existsSync(socket)) {
    stop();
    throw new Error('virtual screen did not start');
  }
  const browser = await chromium.launch({
    channel: 'chrome',
    headless: false,
    env: { ...process.env, WAYLAND_DISPLAY: display, DISPLAY: '', DBUS_SESSION_BUS_ADDRESS: 'disabled:' }, // with a bus, Chrome moves itself out of the group that caps its memory
    args: [
      '--ozone-platform=wayland',
      '--ignore-gpu-blocklist',
      '--hide-scrollbars',
      '--force-color-profile=srgb',
      ...(webgpu ? ['--enable-unsafe-webgpu', '--enable-features=Vulkan'] : []),
      ...args,
    ],
  });
  const context = await browser.newContext({
    viewport: { width, height },
    deviceScaleFactor: phone ? 3 : 1,
    ...(phone && { isMobile: true, hasTouch: true }),
  });
  await context.addInitScript(() => {
    window.halt = !location.search.includes('passes');
  }); // the day stands still at its first hour
  if (rush)
    await context.addInitScript(() => {
      window.rush = true;
    });
  if (haste > 1)
    await context.addInitScript(h => {
      window.haste = h;
    }, haste); // the house runs so many times faster than life      // without the rehearsal the house is there in half the time. Tests that compare pictures say rush: false
  const page = await context.newPage();
  const close = async () => {
    await browser.close().catch(() => {});
    stop();
  };
  return { browser, context, page, close };
}
