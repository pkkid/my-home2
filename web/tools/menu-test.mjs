// The first screen in all its states, in the real house and through the real service on this computer: loading, choosing, ready, after Esc, the line, and every way it can end.
//   node tools/menu-test.mjs [--webgl] [--phone [--upright]] [picture folder]
import { address, args, browse, check, nap as pause, run, service, stranger, until } from './stage.mjs';
const { webgl, phone, upright } = args;
const nap = ms => pause(ms > 200 ? ms * 0.6 : ms);
const [width, height] = !phone ? [1440, 810] : upright ? [390, 844] : [844, 390];
const mark = `${phone ? (upright ? 'up-' : 'side-') : ''}${webgl ? 'gl-' : ''}`;
await service(8799);
const { page, context } = await browse('menu', { width, height, phone });
const url = await address('&together');
const strangers = new Set();
context.on('request', r => {
  const u = new URL(r.url());
  if (/^(http|ws)/.test(u.protocol) && u.hostname !== 'localhost') strangers.add(u.hostname);
});
const shot = async (n, p = page) => {
  if (args.dir) await p.screenshot({ path: `${args.dir}/menu-${mark}${n}.png`, scale: 'css', timeout: 60000 });
};
const press = s => (phone ? page.locator(s).tap() : page.click(s));
/** What a visitor sees on this screen, and whether all of it lies on the screen. */
const see = (p = page) =>
  p.evaluate(() => {
    const s = document.getElementById('start');
    const ids = ['hello', 'line', 'people', 'mine', 'progress', 'pick', 'enter', 'keys', 'quality', 'esc', 'trouble'];
    const shown = ids.filter(i => document.getElementById(i)?.offsetParent);
    const boxes = [...s.querySelectorAll('h1, p, button, img, #quality, #progress')]
      .filter(e => e.offsetParent)
      .map(e => [e.id || e.textContent.slice(0, 20), e.getBoundingClientRect()]);
    return {
      open: !s.classList.contains('gone'),
      shown: shown.join(' '),
      over: s.scrollHeight - s.clientHeight,
      off: boxes
        .filter(([, r]) => r.left < -1 || r.right > innerWidth + 20 || r.top < -1 || r.bottom > innerHeight + 1)
        .map(([n]) => n)
        .join(', '),
      text: s.innerText.replace(/\s+/g, ' '),
      line: document.querySelector('#hello .on').textContent,
      go: [...document.querySelectorAll('#go button')]
        .filter(b => b.offsetParent && b.id !== 'tour')
        .map(b => b.textContent)
        .join(),
      keys: Object.fromEntries(
        [...document.querySelectorAll('#keys button')].map(b => [b.dataset.key, b.lastChild.textContent]),
      ),
    };
  });
const state = async (name, want, p = page) => {
  const v = await see(p);
  check(`${name}: shows ${want}`, v.open && v.shown === want, v.shown === want ? '' : v.shown);
  check(`${name}: all of it on the screen`, !v.off && v.over <= 0, `${v.off} ${v.over} px to scroll`);
  await shot(name.replace(/ /g, '-'), p);
  return v;
};
const esc = phone ? '' : ' esc';
await run(async () => {
  const a = await stranger();
  a.say('be', 0);
  a.say('at', 0, 0, -300, 0, 0, 0, 0, 0, 82, 0, 0);
  await page.goto(url);
  await page.waitForSelector('#people:not([hidden])', { timeout: 60000 });
  await page.waitForSelector('#quality', { timeout: 60000 });
  await until(() => page.evaluate(() => document.querySelector('#people button').disabled));
  await page.evaluate(() => document.fonts.ready);
  let v = await state('loading', `hello line people progress keys quality${esc}`);
  check('says how far it is', /[A-Z][a-z ]+ \d+%/.test(v.text));
  check('named House Two', /^house two/i.test(v.text) && (await page.title()) === 'House Two');
  check(
    'its own fonts are used',
    await page.evaluate(() => [...document.fonts].filter(f => f.status === 'loaded').length === 2),
  );
  await page.waitForFunction(() => window.lab || window.labError, null, { timeout: 180000 });
  const failed = await page.evaluate(() => window.labError);
  if (failed) throw new Error(failed);
  await nap(1500);
  await state('nobody chosen', `hello line people pick keys quality${esc}`);
  await press('#people button:nth-child(2)');
  await until(() => page.evaluate(() => !document.getElementById('enter').hidden));
  v = await state('ready', `hello line people enter keys quality${esc}`);
  check('the button', v.go === 'Come in', v.go);
  check('no key is a button yet', !Object.keys(v.keys).length);
  await page.evaluate(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
  });
  await press('#enter');
  await nap(900);
  check('the button leads in', !(await see()).open);
  if (!phone) {
    const rest = async () => {
      await page.keyboard.press('Escape');
      await nap(700);
      return see();
    };
    await page.keyboard.press('Escape');
    await nap(700);
    v = await state('after Esc', 'hello mine enter keys quality esc');
    check('another line and another button', v.go === 'Walk on' && /Taking five/.test(v.line), v.line);
    check(
      'shows who the visitor is',
      await page.evaluate(
        () => /person-b/.test(document.getElementById('mine').src) && document.getElementById('mine').naturalWidth > 0,
      ),
    );
    check(
      'N and M are buttons',
      ['KeyN', 'KeyM'].every(k => v.keys[k]),
      JSON.stringify(v.keys),
    );
    const { KeyN: t, KeyM: m } = v.keys;
    await page.click('[data-key=KeyN]');
    await page.click('[data-key=KeyM]');
    v = await see();
    check(
      'N and M say what is on now',
      v.keys.KeyN === 'Daytime' && t === 'Early morning' && m === 'Sound on' && v.keys.KeyM === 'Sound off',
      `${v.keys.KeyN}, ${v.keys.KeyM}`,
    );
    await page.keyboard.press('KeyM');
    check('also with the key', (await see()).keys.KeyM === 'Sound on');
    await page.click('#enter');
    await nap(300);
    {
      const s = await page.evaluate(() => +getComputedStyle(document.querySelector('#start > div')).opacity);
      await nap(700);
      check('Walk on leads back', !(await see()).open, `half way ${s.toFixed(2)}`);
    }
    v = await rest();
    check('Esc brings a new line', v.open && !/Taking five/.test(v.line), v.line);
    await page.click('#where');
    await nap(200);
    v = await see();
    check(
      'Places lists the rooms',
      /Main floor/.test(v.text) && !v.off && v.over <= 0,
      `${v.off} ${v.over} px to scroll`,
    );
    await shot('places');
    await page.keyboard.press('Escape');
    check('Esc goes back to the keys', /Walk/.test((await see()).text));
    await page.click('#where');
    await page.click('#places button >> nth=2');
    check('a click on a place leads there', await until(async () => !(await see()).open, 20));
    v = await rest();
    await page.click('#esc');
    await nap(600);
    check('Esc in the corner leads back', v.open && !(await see()).open);
    await rest();
    await page.keyboard.press('Escape');
    await nap(600);
    check('and so does the key', !(await see()).open);
  }
  // Somebody took the character while the connection was gone
  await page.evaluate(() => lab.door.in([0, 1], -1));
  await nap(700);
  v = await state('somebody else took it', `hello line people pick keys quality${esc}`);
  check('back to the lines for coming in', !/Taking five|short break/.test(v.line), v.line);
  check('nothing to click before choosing', !v.go, v.go);
  await page.evaluate(() => lab.door.alone());
  await nap(200);
  v = await state('no connection', `hello line people pick keys quality${esc}`);
  check('asks again who it is', /Who are you today/.test(v.text));
  await press('#people button:nth-child(1)');
  await nap(200);
  check('anybody can be chosen then', (await see()).go === 'Come in');
  await page.evaluate(() => lab.door.line(3));
  await nap(200);
  v = await state('in line', `hello line quality${esc}`);
  check('says the place', /number 3 in line/.test(v.text));
  await page.evaluate(() => lab.door.line(1));
  check('and who is next', /You're next/.test((await see()).text));
  for (const [why, text] of [
    ['elsewhere', /another tab/],
    ['busy', /very busy/],
  ]) {
    await page.evaluate(w => lab.door.out(w), why);
    await nap(200);
    v = await state(why, 'line');
    check(`${why}: says why`, text.test(v.text));
    check('a way back in', v.go === 'Come back in', v.go);
    await page.evaluate(() => document.querySelector('#go button:last-child').remove());
  }
  // Idle for long: the first screen again with nobody chosen, and no place is taken before somebody is there
  await page.evaluate(() => {
    window.old = true;
    lab.door.out('idle');
  });
  await page.waitForFunction(() => !window.old && window.lab, null, { timeout: 60000 });
  v = await state('away too long', `hello line people pick keys quality${esc}`);
  check('says what happened, with nobody chosen', /nodded off/.test(v.text) && !v.go, v.text.slice(0, 200));
  check('takes no place yet', await page.evaluate(() => !lab.link.on && lab.link.who < 0));
  await press('#people button:nth-child(2)');
  check('and is let in with the first click', await until(() => page.evaluate(() => lab.link.who === 1)));
  // Part of the house does not load, for somebody who asked for less motion
  const poor = await context.newPage();
  await poor.emulateMedia({ reducedMotion: 'reduce' });
  await poor.route('**/data/house/scene.json', r => r.fulfill({ status: 404, body: '' }));
  await poor.goto(url);
  await poor.waitForFunction(() => window.labError, null, { timeout: 60000 });
  await nap(300);
  v = await state('did not load', 'trouble', poor);
  check('says so, and offers to try again', /did not load/.test(v.text) && v.go === 'Try again', v.go);
  check('nothing comes from anywhere else', !strangers.size, [...strangers].join(', '));
});
