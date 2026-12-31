// Rock, paper, scissors in the real house: one visitor with keys and one with a finger, through the real service on this computer. The rules alone are in server/signs.test.mjs.
//   node tools/signs-test.mjs [--webgl] [folder for pictures]
import { check, nap, run, service, until, visitor as open } from './stage.mjs';

/** Two places on the lawn, and the eyes of somebody who stands there. */
const LEFT = [-1.6, 1.2, -16];
const RIGHT = [0.1, 1.2, -16];
/** The house in a browser of its own, and what this test does there. */
async function visitor(name, how) {
  const v = await open(name, how);
  const { page, phone } = v;
  const own = {
    duel: () => page.evaluate(() => lab.signs.mine),
    secret: () => page.evaluate(() => JSON.stringify(lab.signs.all)),
    phase: (want, s = 8) => until(async () => (await v.duel())?.phase === want, s),
    choose: async n => {
      if (phone) {
        const b = page.locator(`#signs button:nth-child(${n + 1})`);
        await b.waitFor({ state: 'visible' });
        await b.dispatchEvent('pointerdown', { pointerId: 1, bubbles: true, cancelable: true });
      } else await page.keyboard.press(`Digit${n + 1}`);
      await nap(150);
    },
    yes: async () => {
      if (phone) await page.touchscreen.tap(195, 300);
      else await page.keyboard.press('KeyE');
      await nap(150);
    },
  };
  return Object.assign(v, own);
}
/** Both look at each other. */
const face = async (a, b) => {
  await a.place(LEFT, [0.1, 0.95, -16]);
  await b.place(RIGHT, [-1.6, 0.95, -16]);
  await nap(900);
};
/** One game with these choices. */
const round = async (a, b, x, y) => {
  await a.choose(x);
  await b.choose(y);
};
async function play() {
  const [a, b] = await Promise.all([
    visitor('finger', { together: true, person: 3, phone: true }),
    visitor('keys', { together: true, person: 4 }),
  ]);
  await face(a, b);
  check('a phone can ask somebody smaller', ...(await a.says(/Play rock, paper, scissors/)));
  await a.yes();
  check('the other one is asked', ...(await b.says(/Play rock, paper, scissors.*Not now/)));
  await b.yes();
  check('both can choose', (await a.phase('choose')) && (await b.phase('choose')));
  check(
    'four buttons, and none lies on another',
    await until(() =>
      a.page.evaluate(() => {
        const on = [...document.querySelectorAll('#signs button')].map(b => b.getBoundingClientRect());
        const all = [...document.querySelectorAll('#signs button, #jump, #duck, #more, #daytime, #prompt, #stick')]
          .filter(b => !b.hidden && getComputedStyle(b).display !== 'none' && b.offsetWidth)
          .map(b => b.getBoundingClientRect());
        return (
          on.length === 4 &&
          on.every(r => r.width > 44 && r.height > 40 && r.left >= 0 && r.right <= innerWidth) &&
          all.every((a, i) =>
            all.every(
              (b, k) => i === k || a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top,
            ),
          )
        );
      }),
    ),
  );
  await b.choose(2);
  check('that one has chosen is told', ...(await a.says(/They have chosen/)));
  {
    const s = await a.secret();
    check('but not what', /"picks":null/.test(s) && !/chosen/.test(s), s);
  }
  await a.choose(2);
  check(
    'both hands open at the same moment',
    (await until(() => a.page.evaluate(() => lab.signs.sign(2)?.open === 1 && lab.signs.sign(3)?.open === 1), 6)) &&
      (await b.page.evaluate(() => lab.signs.sign(2)?.open === 1)),
  );
  check('the same twice', ...(await b.says(/Both took scissors. Once more/)));
  await b.shot('scissors');
  check('and again', (await a.phase('choose')) && (await a.duel()).try === 1);
  await round(a, b, 1, 0);
  check('paper covers rock', ...(await a.says(/Paper covers rock. You win/)));
  await a.shot('paper');
  check('the score', ...(await b.says(/They win. You 0, they 1/)));
  await b.says(/Play again/);
  await b.yes();
  await a.says(/scissors/);
  await a.page.locator('#more').dispatchEvent('pointerdown', { bubbles: true, cancelable: true });
  check('a finger can say no', ...(await b.says(/Not right now/)));
}

await service(8805);
await run(play);
