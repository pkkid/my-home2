// Tests with a real mouse lock that the game takes the mouse and gives it back.   node tools/mouse-test.mjs
// Uses headless Chrome (WebGL only, and without --use-angle it draws on the processor, much slower): on the invisible screen of browser.mjs, taking the mouse crashes Chrome.
import { chromium } from 'playwright';
import { createServer } from 'vite';
let bad = 0;
const server = await createServer({ server: { port: 0 }, logLevel: 'error' });
await server.listen();
const base = `http://localhost:${server.httpServer.address().port}`;
// Each page gets its own browser, because only one page at a time can hold the mouse.
await Promise.all(
  ['/blockout.html', '/'].map(async path => {
    const said = [`-- ${path}`];
    const check = (name, ok, info = '') => {
      if (!ok) bad++;
      said.push(`${ok ? 'ok  ' : 'FAIL'} ${name} ${info}`);
    };
    const browser = await chromium.launch({
      channel: 'chrome',
      headless: true,
      args: ['--ignore-gpu-blocklist', '--use-angle=vulkan'],
    });
    try {
      const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
      page.setDefaultTimeout(8000);
      page.on('pageerror', e => check('page error', false, String(e)));
      const wait = ms => page.waitForTimeout(ms);
      const locked = () => page.evaluate(() => document.pointerLockElement?.id === 'view');
      const yaw = () => page.evaluate(() => lab.player.yaw);
      const hint = () =>
        page.evaluate(() => {
          const e = document.getElementById('grab');
          return e && e.offsetWidth ? e.textContent : '';
        });
      const moves = async () => {
        const a = await yaw();
        await page.mouse.move(500, 300);
        await page.mouse.move(700, 300, { steps: 5 });
        await wait(150);
        return Math.abs((await yaw()) - a) > 0.05;
      };
      await page.goto(`${base}${path}?webgl`);
      await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 240000 });
      check('no hint on the start screen', (await hint()) === '', await hint());
      const gone = await page.evaluate(() => {
        if (!lab.world) return []; // the plain house
        const { openings, objects } = lab.world;
        const hidden = o => {
          let k = false;
          o?.traverse(m => {
            k ||= m.isMesh && !m.visible;
          });
          return k;
        };
        return openings
          .filter(o => o.cfg.door && o.cfg.parts.some(p => hidden(objects.get(p.object))))
          .map(o => o.cfg.id);
      });
      check('all shut doors are there', !gone.length, gone.join());
      await page.click('#enter');
      await wait(400);
      check('entering takes the mouse', (await locked()) && (await hint()) === '');
      check('moving looks around, no button pressed', await moves());
      if (path === '/' && (await page.isVisible('#needsbutton'))) {
        const a = await yaw();
        const big = () => page.evaluate(() => document.getElementById('needs').classList.contains('up'));
        await page.keyboard.press('Tab');
        const tap = await big();
        await page.keyboard.press('Tab');
        check('Tab shows the needs and hides them', tap && !(await big()));
        await page.keyboard.down('Tab');
        await wait(350);
        await page.mouse.move(640, 300, { steps: 4 });
        await wait(150);
        const same = (await yaw()) === a;
        await page.evaluate(() => {
          const p = lab.panel;
          const r = document.getElementById('needsbutton').getBoundingClientRect();
          p.slide(r.left + 20 - p.x, r.top + 10 - p.y);
        });
        await page.mouse.down();
        await page.mouse.up();
        await wait(100);
        check(
          'Tab, held, gives a pointer: the view stays, the mouse is kept, and a click opens the needs',
          same && (await locked()) && (await big()),
        );
        await page.keyboard.up('Tab');
        check('and lets go of it', (await moves()) && (await locked()));
      }
      // Playwright's Esc goes to the page and skips the browser's own handling, so the lock is ended the way the browser does it.
      const house = path === '/';
      const page2 = () =>
        page.evaluate(() => {
          const s = document.getElementById('start');
          return !s.classList.contains('gone') && s.innerText.replace(/\s+/g, ' ');
        });
      await page.evaluate(() => document.exitPointerLock());
      await wait(200);
      if (house) {
        check(
          'freed: the first screen is back and lists the keys',
          !(await locked()) && !(await moves()) && /Walk/i.test(await page2()) && (await hint()) === '',
          String(await page2()).slice(0, 90),
        );
        await page.keyboard.press('KeyW');
        await wait(200);
        check('walking does not take a freed mouse', !(await locked()));
        await page.click('#enter');
        await wait(400);
        check('its button goes back to the game', (await locked()) && !(await page2()));
        await page.evaluate(() => document.exitPointerLock());
        await wait(500);
        await page.keyboard.press('Escape');
        await wait(400);
        check('so does Esc', !(await page2()));
        if (!(await locked())) await page.mouse.click(640, 360);
        await wait(200);
        await page.evaluate(() => {
          lab.controls.hold(true);
          document.exitPointerLock();
        });
        await wait(200);
        await page.evaluate(() => {
          lab.controls.hold(false);
          lab.controls.resume();
        });
        await wait(100);
      } else {
        check(
          'freed: the mouse no longer looks around, and a hint says how',
          !(await locked()) && !(await moves()) && /Click/.test(await hint()),
          await hint(),
        );
        await page.keyboard.press('KeyW');
        await wait(200);
        check('walking does not take a freed mouse', !(await locked()));
      }
      await page.mouse.move(400, 400);
      await page.mouse.down();
      await page.mouse.move(520, 400, { steps: 4 });
      await wait(200);
      check('pressing takes it at once, also when dragging', await locked());
      await page.mouse.up();
      check('and it stays after letting go', (await locked()) && (await moves()));
      await page.keyboard.press('F1');
      await page.waitForSelector('#devnotes');
      check('a note frees the mouse', !(await locked()) && (await hint()) === '');
      await page.click('#devnotes button[type=button]');
      await wait(400);
      check('closing it takes the mouse back', await locked());
      if (path !== '/') {
        await page.keyboard.press('KeyM');
        await wait(200);
        check('the room menu frees the mouse', !(await locked()));
        await page.keyboard.press('KeyM');
        await wait(300);
        check('closing it takes the mouse back', await locked());
        await page.keyboard.press('KeyM');
        await wait(200);
        await page.click('[data-place=kitchen]');
        await wait(300);
        check('so does choosing a room', await locked());
      }
      await page.evaluate(() => {
        lab.controls.hold(true);
        document.exitPointerLock();
      });
      await wait(200);
      await page.evaluate(() => {
        lab.controls.hold(false);
        lab.controls.resume();
      });
      await wait(200);
      check('after a reload the mouse is free', !(await locked()));
      await page.keyboard.press('KeyW');
      await wait(300);
      check('and the first step takes it', await locked());
      await page.evaluate(() => {
        lab.controls.hold(true);
        document.exitPointerLock();
        setTimeout(() => {
          lab.controls.hold(false);
          lab.controls.resume();
        }, 50);
        HTMLCanvasElement.prototype.requestPointerLock = () => {
          document.dispatchEvent(new Event('pointerlockerror'));
          return Promise.reject(new Error('refused'));
        };
      });
      await wait(200);
      const a = await yaw();
      await page.mouse.move(400, 400);
      await page.mouse.down();
      await page.mouse.move(600, 400, { steps: 5 });
      await page.mouse.up();
      await wait(1700);
      check(
        'a browser that refuses still looks around by dragging',
        Math.abs((await yaw()) - a) > 0.05 && /Drag/.test(await hint()),
        await hint(),
      );
      if (process.env.KEEP)
        await page.screenshot({ path: `${process.env.KEEP}/mouse${path === '/' ? '' : '-blockout'}.png` });
    } catch (e) {
      check('finished', false, String(e).slice(0, 500));
    }
    await browser.close();
    console.log(said.join('\n'));
  }),
);
await server.close();
console.log(bad ? `${bad} problems` : 'all good');
process.exit(bad ? 1 : 0);
