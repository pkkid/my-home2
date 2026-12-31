// The lists of the best on the PCs, through the real service on this computer: a list before the game, a name after it, what somebody else sees, and the owner's address. The rules alone are in server/scores.test.mjs.
//   node tools/scores-test.mjs [--webgl] [folder for pictures]     or SHOTS=<folder> node tools/test.mjs scores
import { address, args, browse, check, nap, run, service, until } from './stage.mjs';
const PORT = 8811;
const KEY = 'only-for-this-test-'.repeat(3);
const quit = await service(PORT, { vars: { OWNER_KEY: KEY } });
const { page } = await browse();
const shot = async n => {
  if (args.dir) await page.screenshot({ path: `${args.dir}/${n}.png` });
};
const key = async k => {
  await page.keyboard.press(k);
  await nap(150);
};
const pc = f => page.evaluate(f);
const lists = () => pc(() => lab.scores.lists);
const owner = (o, k = KEY) =>
  fetch(`http://localhost:${PORT}/scores`, { headers: { Authorization: `Bearer ${k}` }, ...o });

await run(async () => {
  await page.goto(await address('&together'));
  await page.waitForSelector('#people:not([hidden])');
  await page.click('#people button:nth-child(1)');
  await page.waitForFunction(() => window.lab || window.labError);
  await page.waitForSelector('#enter:not([hidden])');
  await pc(() => {
    HTMLCanvasElement.prototype.requestPointerLock = async () => {};
    lab.world.day.setTime('day', true);
  });
  await page.click('#enter');
  const sit = item =>
    page.evaluate(async item => {
      const w = lab.world;
      const s = w.cfg.seats.find(s => s.item === item);
      lab.player.place(
        new lab.THREE.Vector3(s.stand[0], s.stand[2] + 1.65, -s.stand[1]),
        new lab.THREE.Vector3(0, 1, 0),
      );
      await w.loading.visit(new lab.THREE.Vector3(s.stand[0], s.stand[2], -s.stand[1]));
      const T = p => new lab.THREE.Vector3(p[0], p[2], -p[1]);
      w.sit({ id: `${item}#0`, eye: T(s.eye), way: T([...s.way, 0]), stand: T(s.stand), lying: false });
    }, item);
  await sit('family-office-chair');
  await until(() => pc(() => lab.player.settled));
  await nap(300);
  await key('KeyE');
  await until(
    () =>
      pc(() => {
        const p = lab.world.desks.busy?.pc;
        return p && p.booting < 0;
      }),
    12,
  );
  await key('ArrowRight');
  await key('KeyE');
  await until(() => pc(() => !!lab.world.desks.busy.pc.running));
  await nap(300);
  check('the list comes before the game', await pc(() => !!lab.world.desks.busy.pc.list));
  await shot('before');
  await key('ArrowUp');
  check(
    'one key begins the game',
    await pc(() => !lab.world.desks.busy.pc.list && lab.world.desks.busy.pc.running.started),
  );
  const lose = n =>
    page.evaluate(n => {
      const g = lab.world.desks.busy.pc.running;
      g.score = n;
      g.body[0].y = 0;
    }, n);
  await lose(5);
  check('asks for a name', await until(() => pc(() => !!document.getElementById('myname')), 8));
  await nap(200);
  await shot('name');
  await page.keyboard.type('www.x.y');
  await key('Enter');
  check(
    'not every name',
    await until(() => pc(() => /another name/.test(document.querySelector('#myname .no').textContent))),
  );
  await page.keyboard.type('Mower Queen');
  await key('Enter');
  check(
    'the name is on the list, with the place',
    await until(
      async () =>
        JSON.stringify((await lists()).snake) === '[["Mower Queen",5]]' &&
        pc(() => lab.world.desks.busy.pc.list?.place === 0),
    ),
    await lists(),
  );
  check(
    'the letters did nothing in the house',
    await pc(() => lab.world.desks.busy?.cfg.id === 'family-room' && !document.getElementById('myname')),
  );
  await nap(300);
  await shot('after');
  await nap(300);
  await key('KeyE');
  await key('KeyE');
  check(
    'and on to the next round',
    await until(() => pc(() => !lab.world.desks.busy.pc.list && !lab.world.desks.busy.pc.running.over)),
  );
  await key('ArrowUp');
  await lose(1);
  await until(() => pc(() => !!document.getElementById('myname')), 8);
  await nap(100);
  check('remembers the name', await pc(() => document.getElementById('nameline').value === 'Mower Queen'));
  await page.click('#myname button[type=button]');
  check('nobody has to', await until(() => pc(() => lab.world.desks.busy.pc.list?.place === -1)));
  await nap(200);
  await shot('skipped');
  if (args.dir) {
    await page.evaluate(() => {
      const p = lab.world.desks.busy.pc;
      lab.scores.lists.snake = [
        'Mower Queen',
        'Uncle Bob',
        'Zoë',
        'Jean-Luc',
        'Ann',
        'Max 99',
        'Wwwwwwwwwwww',
        'Ida',
      ].map((n, i) => [n, 96 - i * 7]);
      p.list = { place: 2, pass: false, said: '', since: 0 };
      p.changed = true;
    });
    await nap(200);
    await shot('full');
    await page.setViewportSize({ width: 390, height: 844 });
    await nap(300);
    await shot('full-upright');
    await pc(() => lab.scores.ask('snake', 5, '5 points. That is place 3 in Snake!', () => {}));
    await nap(300);
    await shot('name-upright');
    await page.setViewportSize({ width: 844, height: 390 });
    await nap(300);
    await shot('name-wide');
    await pc(() => lab.scores.shut());
  }
  // The owner
  check(
    'nobody else gets in',
    (await owner({}, 'x'.repeat(57))).status === 404 && (await fetch(`http://localhost:${PORT}/scores`)).status === 404,
  );
  check(
    'the owner sees the lists',
    JSON.stringify(await (await owner()).json()) === '{"gone":false,"lists":{"snake":[["Mower Queen",5]]}}',
  );
  const strike = name =>
    owner({ method: 'POST', body: JSON.stringify({ game: 'snake', place: 1, name }) }).then(r => r.json());
  check('and takes only the right one away', !(await strike('Ann')).gone && (await strike('Mower Queen')).gone);
  check('everybody sees that', await until(async () => !(await lists()).snake?.length), await lists());
  // Without the service nobody is asked
  await quit();
  await until(() => pc(() => !lab.scores.link), 15);
  await pc(() => {
    const p = lab.world.desks.busy.pc;
    p.quit();
  });
  await key('KeyE');
  await until(() => pc(() => !!lab.world.desks.busy.pc.running));
  check('alone it is as before', await pc(() => !lab.world.desks.busy.pc.list && !lab.scores.link));
});
