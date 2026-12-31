// Puts everything together: the page, the renderer, the house, the visitor, and what happens in every frame.
import * as THREE from 'three/webgpu';
import { AREAS } from '../server/floors';
import { activities } from './activities';
import { Aim } from './aim';
import { chores } from './chores';
import { Clean } from './clean';
import { Closet } from './closet';
import { Company } from './company';
import type { Furniture } from './dev/furniture';
import { MIRROR_LAYER, NEAR_LAYER, STILL_LAYER } from './engine/camera-layers';
import { Chase } from './engine/chase';
import { toThree } from './engine/coords';
import { calm, Controls, takers, touch } from './engine/controls';
import { develop } from './engine/desks';
import { bytes, MissingFile } from './engine/files';
import { Lender } from './engine/lend';
import { Output } from './engine/output';
import { Pace } from './engine/pace';
import { PEOPLE } from './engine/people';
import { Player } from './engine/player';
import { Pupil } from './engine/pupil';
import { Share } from './engine/share';
import { eyesOf } from './engine/stature';
import { stir } from './engine/still';
import { Together } from './engine/together';
import { Ukulele } from './engine/ukulele';
import { BENCH, World } from './engine/world';
import { Entrance } from './entrance';
import { Hide } from './hide';
import { Housework } from './housework';
import { on } from './house';
import { hooks } from './lab';
import { Lawn } from './lawn';
import { Lens } from './lens';
import { CardTable } from './letters/table';
import { progress as wait, talk } from './lines';
import { Living } from './living';
import { LogBook } from './logbook';
import { Mile } from './mile';
import { needs } from './needs';
import { Panel } from './panel';
import { firstKeys, Pause } from './pause';
import { Praise } from './praise';
import { back, level, lower, row, settings } from './quality';
import { Race } from './race';
import { RailTable } from './rails/table';
import { scores } from './scores';
import { Signs } from './signs';
import { Throwing } from './throwing';
import { Thumbs } from './thumbs';
import { TileTable } from './tiles/table';
import { training } from './upkeep/elliptical';
import { VoiceChat } from './voice';
import { Watching } from './watching';
import { Woes } from './woes';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const query = new URLSearchParams(location.search);
if (import.meta.env.DEV && query.has('alone')) Lender.alone = true;
/** Visitors see the whole house. The lighting test room is kept to check the engine, in development only. */
const asked = query.get('scene') ?? '';
const place = import.meta.env.DEV && asked === 'calibration' ? asked : 'house';

// Developer notes (F1) exist only in development. The build drops this line and the whole module with it.
const notes = import.meta.env.DEV && on.notes ? import('./dev/notes') : null;
// So does moving the furniture (B).
const furniture = import.meta.env.DEV && on.furniture && place === 'house' ? import('./dev/furniture') : null;

/** Visitors see each other. While developing, `?together` connects to the service on this computer (web/server). */
const guests = on.together && place === 'house' && (!import.meta.env.DEV || query.has('together'));
/** Which character a visitor without that service is. While developing, a click on the first screen changes it in the address. */
const person = Number(query.get('person') ?? 0);
if (import.meta.env.DEV && place === 'house' && !guests) void import('./dev/cast').then(c => c.cast(person));

/** Where the visitor was before the page started again, for another quality. */
interface Whereabouts {
  feet: number[];
  yaw: number;
  pitch: number;
  time: string;
  ahead?: number;
}

async function start() {
  if (import.meta.env.DEV) performance.setResourceTimingBufferSize(6000); // for tools/first-bytes.mjs
  let ctl: Controls | null = null;
  const door = guests ? new Entrance(() => ctl) : null;
  const link =
    door &&
    new Together(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/together`, door, door.asleep);
  if (door)
    door.ask(
      who => link!.be(who),
      () => link!.here(),
    );
  const voice = link && on.voices ? new VoiceChat(link) : null;
  talk('in');
  firstKeys(!!link);

  // ------------------------------------------------ the picture and the house

  const canvas = $<HTMLCanvasElement>('view');
  canvas.classList.add('early');
  const renderer = new THREE.WebGPURenderer({ canvas, antialias: false, forceWebGL: query.has('webgl') } as any); // browsers without WebGPU fall back by themselves
  await renderer.init();
  const now = level(renderer.backend, query.get('quality'));
  const quality = settings(now, !(renderer.backend as any).isWebGPUBackend);
  if (query.has('nogloss')) quality.gloss = false;
  let whereabouts: () => Whereabouts | null = () => null;
  row(now, () => whereabouts());
  const lost = renderer.onDeviceLost;
  renderer.onDeviceLost = (i: any) => {
    lost.call(renderer, i);
    stop('The 3D view stopped. Reload the page to continue.');
  };
  const camera = new THREE.PerspectiveCamera(65, 1, 0.04, 400);
  const player = new Player(camera, calm);
  const world = new World(renderer, 'data', quality);
  world.putting.stands = p => player.room(p);
  camera.layers.enable(NEAR_LAYER);
  camera.layers.enable(MIRROR_LAYER);
  camera.layers.enable(STILL_LAYER);
  if (calm) world.still();
  renderer.setPixelRatio(quality.scale);
  renderer.setSize(innerWidth, innerHeight, false);
  const lut = await bytes('data/agx.lut');
  const output = new Output(renderer, world.scene, camera, lut, quality.samples, quality.edges);
  world.gloss.watch(output.scenePass);
  develop(lut);
  const pupil = new Pupil(output.scenePass);
  const chase = new Chase(world, player, camera, calm);
  const draw = () => {
    chase.step(true);
    world.place();
    world.mirrored(camera);
    output.render();
    world.gloss.remember(renderer, camera);
    chase.step(false);
  };
  await world.load(place, draw, s => wait(s * 0.8));
  performance.mark('walk');
  if (on.carry) world.recital.ukulele = new Ukulele(world, touch);
  world.sit = (seat, left) => player.sit(seat, left);
  world.seated = () => player.seated;
  world.perch = () => player.seatNow;
  world.swings.touch = touch;
  player.lets = () => {
    world.swings.land(p => player.room(p));
    return world.lift();
  };
  player.trod = (speed, left) => {
    if (left === null) world.foley.land(player.feet, player.yaw, speed);
    else world.foley.step(player.feet, player.yaw, speed, left);
  };
  player.solids = world.solids;
  world.blocked = s => player.touches(s, -0.01) || !!world.mower?.touches(s);

  const lens = new Lens(world, player, camera, output, pupil);
  const pace = new Pace(
    () => resize(),
    () => {
      world.sky.shadows.rest = 2;
      const easier = lower(now);
      if (easier) aim.hint(`Is it slow? ${touch ? 'Open the menu' : 'Press Esc'} and choose ${easier}`);
    },
  );
  const resize = () => {
    stir(8);
    renderer.setPixelRatio(quality.scale * pace.share);
    renderer.setSize(innerWidth, innerHeight, false);
    lens.fit();
  };
  addEventListener('resize', resize);
  resize();
  lens.view(world.start);
  world.day.setTime(world.day.timeName, true);
  const again = back<Whereabouts>();
  if (again) {
    player.arrive(again.feet, again.yaw, again.pitch);
    if (world.cfg.times[again.time]) {
      await world.loading.prepare(again.time);
      world.day.setTime(again.time, true);
      if (world.clock?.runs && again.ahead !== undefined) world.clock.join(again.ahead);
    }
  }
  whereabouts = () => ({
    feet: player.feet.toArray(),
    yaw: player.yaw,
    pitch: player.pitch,
    time: world.day.timeName,
    ahead: world.clock?.ahead,
  });

  // ------------------------------------------------ what the visitor can do

  const nextTime = () => {
    const all = Object.keys(world.cfg.times);
    world.day.setTime(all[(all.indexOf(world.day.timeName) + 1) % all.length]);
  };
  let quiet = false;
  const switchSound = () => {
    quiet = !quiet;
    world.sounds.mute = quiet;
    for (const s of world.day.screens) s.tv.mute = quiet;
    panel.sound(!quiet);
  };
  const panel = new Panel();
  panel.sounds = switchSound;
  panel.done = () => {
    if (controls.entered) canvas.focus();
  };

  const watching = new Watching(world, player, output, !query.has('nostream'));
  let mover: Furniture | null = null;
  // What house.ts has switched off is not there at all.
  const tiles = on.games ? new TileTable(world) : null;
  const cards = on.games ? new CardTable(world) : null;
  const rails = on.games ? new RailTable(world) : null;
  const hide = on.games ? new Hide(world, player, link) : null;
  const closet = on.closets ? new Closet(world, player, link) : null;
  const race = on.mower ? new Race(world, player, link) : null;
  const mile = on.chores ? new Mile(world, player, link) : null;
  const book = on.chores ? new LogBook(world) : null;
  const signs = on.games ? new Signs(world, player, link, () => walks() && !busy('signs')) : null;
  const busy = activities({ world, player, hide, signs, race, book, mover: () => mover });
  const throwing = on.carry
    ? new Throwing(
        world,
        () => walks() && !aim.game && !busy('throw'),
        () => aim.down(),
      )
    : null;
  const controls = new Controls(
    canvas,
    player,
    clicked => {
      if (touch && world.scope.on) return;
      if (!hide?.blind && !mover?.use(clicked)) aim.use();
    },
    (code, e) => {
      if (
        signs?.key(code) ||
        closet?.key(code) ||
        panel.key(code) ||
        (!hide?.blind && world.recital.ukulele?.key(code))
      )
        return;
      if (code === 'KeyH' && hide) {
        hide.press();
        return;
      }
      if ((hide?.blind && /^Key[QFG]$/.test(code)) || mover?.key(code, e)) return;
      if (code === 'KeyQ') {
        if (!throwing?.press()) aim.down();
      } else if (code === 'KeyF') aim.also();
      else if (code === 'KeyN') nextTime();
      else if (code === 'KeyM') switchSound();
      else if (code === 'KeyV') company.greet();
    },
  );
  /** Walks around, instead of standing before the first page. */
  const walks = () => controls.entered && !controls.held;
  controls.view = () => chase.press();
  controls.pointer = panel;
  controls.taker = takers(
    () => world.headset,
    () => world.desks,
    () => world.chess,
    () => world.boards,
    () => world.closeup,
    () => world.lock,
    () => book,
  );
  ctl = controls;
  const aim = new Aim({
    world,
    player,
    camera,
    controls,
    chase,
    hide,
    signs,
    closet,
    race,
    book,
    throwing,
    mover: () => mover,
  });
  const share = link && new Share(world, player, link);
  for (const e of ['keydown', 'pointerdown']) addEventListener(e, () => world.sounds.wake());

  const pause = new Pause({
    world,
    controls,
    panel,
    door,
    voice,
    reads: () => !!book?.busy,
    shut: () => !!book?.shut(),
    acts: {
      hide: link && hide && (() => hide.press()),
      time: nextTime,
      sound: switchSound,
      quiet: () => quiet,
      furniture: () => mover,
      visit: async name => {
        const { eye } = world.cfg.cameras[name];
        await world.loading.visit(toThree(eye));
        if (world.mower?.riding || world.ladder?.mine || world.tool) aim.down();
        lens.view(name);
        lens.open();
      },
    },
  });
  const thumbs = touch
    ? new Thumbs({
        time: nextTime,
        wave: () => company.greet(),
        menu: () => {
          if (walks()) pause.begin();
        },
        alight: () => aim.alight(),
      })
    : null;
  voice?.join(world, () => controls.entered && !chores.tour);

  // The log book gets a real pointer, and the game takes the mouse again afterwards. After Esc the browser gives it only with the next click.
  if (book) {
    book.taken = on => {
      controls.keys.clear();
      player.halt();
      if (on) document.exitPointerLock?.();
      else if (walks()) controls.enter();
    };
    book.quiet = since =>
      walks() &&
      !controls.keys.size &&
      player.move.lengthSq() === 0 &&
      !document.hidden &&
      world.fairly() &&
      !busy('book') &&
      !race?.on &&
      !training.on &&
      !scores.asks &&
      !!praise?.quiet &&
      (since > 20 || !(chores.done && chores.left === null && chores.claim)); // after the very last chore, the fireworks take a moment to begin
  }

  if (!door) {
    // alone, without the choice at the entrance
    world.who = person;
    player.grow(eyesOf(person));
    world.crowd.be(PEOPLE[person] ?? null).catch(e => console.error(e));
  }
  world.gaze = (to, k) => {
    const d = to.clone().sub(player.camera.position);
    const yaw = Math.atan2(-d.x, -d.z) - player.yaw;
    player.yaw += Math.atan2(Math.sin(yaw), Math.cos(yaw)) * k;
    player.pitch += (Math.atan2(d.y, Math.hypot(d.x, d.z)) - player.pitch) * k;
  };
  world.striding = () => (controls.held ? 0 : player.move.x);
  world.fairly = () => (!hide || hide.idle) && !chores.tour;

  // ------------------------------------------------ chores and needs

  const lawn = race ? new Lawn(world, race) : null;
  const clean = on.chores ? new Clean(world, chores) : null;
  const living = on.chores && place === 'house' ? new Living(world, player, chores) : null;
  const housework = living ? new Housework(world, chores) : null;
  const woes =
    living && on.woes
      ? new Woes(
          world,
          player,
          () => chores.tour,
          () => (link?.on && link.who >= 0 ? link.who : world.who),
        )
      : null;
  if (woes) woes.excused = () => busy('woes');
  if (on.needs) {
    needs.load(sessionStorage);
    addEventListener('pagehide', () => needs.save(sessionStorage));
  }
  if (link && on.chores) chores.link = (id, add, set) => link.ask('chore', id, add, set);
  /** Something else fills the whole picture. */
  const elsewhere = () => (!!hide && !hide.idle) || world.desks.busy !== null || world.scope.on || world.headset.on;
  const praise = living && new Praise(world, chores, panel, elsewhere);
  chores.worn = id => {
    if (id === 'lawn') world.materials.cut?.start(renderer);
    else {
      const job = AREAS.find(a => a.id === id)?.job;
      if (job) world.grime?.set(job, { cut: [], old: [] });
    }
  };
  world.home.chores = () => chores.left !== null;
  if (on.chores) chores.measure('breaker', () => world.power.share);
  world.power.mended = () => on.chores && chores.work('breaker', 1);
  world.home.told.push((_by, dark) => {
    world.power.reset(dark);
    if (!world.power.link && on.chores) {
      world.lock.start();
      chores.renew();
      chores.hurry();
    }
  });
  world.home.refused.push(s => world.power.refused(s));
  panel.name = p => living?.name(p) ?? '';
  panel.here = p => !!living?.here(p);
  panel.aside = () => elsewhere() || !!world.lock.busy || !!book?.busy || !!world.chess?.busy;
  const company = new Company({ world, player, signs, link, share, voice, woes });

  // Just looking: a walk through the clean house, with every chore done and nothing to do. Always alone, so it needs none of the four places.
  $('tour').onclick = () => {
    if (chores.tour) {
      location.reload();
      return;
    }
    chores.tour = true;
    if (book) book.tour = true;
    link?.leave();
    scores.lost();
    tiles?.tidy();
    cards?.tidy();
    rails?.tidy();
    if (door?.look()) world.home.now(world.who, 0, () => false);
    if (world.grime) world.grime.shown.value = 0;
    world.materials.cut?.tidy(renderer);
    $('start').classList.add('tour');
    $('tour').textContent = 'Join the others';
    $('enter').click();
  };

  // ------------------------------------------------ every frame

  // Who sits at the piano looks at the book, and at the keys while playing, until they look elsewhere themselves.
  let gazed: number | null = null;
  const gaze = (dt: number) => {
    const { piano } = world.recital;
    if (!piano) return;
    piano.mine = on.piano && player.settled && player.seatNow?.id === `${BENCH}#0`;
    const { gaze: to } = piano;
    if (to === null || !piano.mine || calm) {
      gazed = null;
      return;
    }
    if (gazed !== null && Math.abs(player.pitch - gazed) > 0.002) {
      piano.gaze = gazed = null;
      return;
    }
    player.pitch += (to - player.pitch) * Math.min(1, dt * 2.8);
    gazed = player.pitch;
    if (Math.abs(to - player.pitch) < 0.004) piano.gaze = gazed = null;
  };

  /** Somebody else sat down first. */
  let shoo = false;
  const ride = (dt: number) => {
    const { mower } = world;
    if (shoo && player.settled) {
      shoo = false;
      if (mower?.riding) aim.alight();
      else player.leave();
    }
    if (mower) {
      if (mower.riding) mower.drive(player.move, player.fast || !!race?.on);
      const turned = mower.update(dt);
      if (mower.riding) player.yaw += turned;
    }
    thumbs?.ride(!!mower?.riding);
  };

  /** What cannot be at the same time: darts, a tool, the ladder, ducking, and something in the hand. Whoever counts in hide and seek gets up from everything. */
  const settle = () => {
    const { dartroom, carry, ladder } = world;
    if (carry.held && dartroom.darts?.state === 'out') dartroom.putDartsBack();
    if (world.tool && (carry.held || ladder?.mine || dartroom.darts?.state === 'out')) world.tool.drop();
    if (ladder?.mine || world.tool) {
      player.ducks = false;
      if (player.posture) player.jump();
    }
    if (hide?.blind) {
      world.desks.leave();
      world.chess?.leave();
      world.boards.leave();
      world.closeup?.leave();
      world.lock.leave();
      if ((world.scope.on || world.headset.on) && player.settled) player.leave();
    }
    if (hide && !hide.idle) book?.close();
  };

  /** Turns the head to what the eyes are close to, before the player moves. */
  const closeups = (dt: number) => {
    const { desks, chess, boards, closeup, lock } = world;
    player.watch(world.doing.gaze, dt);
    for (const c of [desks, chess, boards, closeup, lock])
      if (c) {
        c.paused = controls.held;
        c.aim(player, dt);
      }
  };
  /** How wide the view is there, or null. */
  const near = (dt: number) => {
    const { desks, chess, boards, closeup, lock } = world;
    const { usual } = lens;
    return (
      desks.look(player, camera, usual, dt) ??
      chess?.look(player, camera, usual, dt) ??
      boards.look(camera, usual, dt) ??
      closeup?.look(camera, usual, dt) ??
      lock.look(player, camera, usual, dt) ??
      null
    );
  };

  let odd = false;
  const tick = (dt: number) => {
    controls.steer();
    hide?.tick(dt);
    signs?.tick(dt, camera);
    closet?.tick(controls.entered && !hide?.blind && !world.tool);
    if (hide?.blind) player.move.set(0, 0);
    ride(dt);
    race?.tick(dt);
    mile?.tick(dt);
    tiles?.tick(dt, camera.position);
    cards?.tick(dt, camera.position);
    rails?.tick(dt, camera.position);
    lawn?.tick(dt);
    if (!lawn) world.materials.cut?.tick(renderer, dt);
    clean?.tick(dt);
    praise?.tick(dt);
    living?.tick(dt, walks());
    housework?.tick(dt, camera.position);
    panel.tick(dt, walks());
    player.load = world.tool?.load ?? 1;
    woes?.tick(dt, walks());
    settle();
    book?.tick(dt);
    closeups(dt);
    world.swings.tick(dt, player, calm);
    player.strain = world.arms.strain;
    player.update(dt);
    const close = near(dt);
    const scope = world.scope.tick(dt, player, camera, lens.usual);
    world.headset.tick(dt, player, camera, controls.held);
    document.body.classList.toggle('scope', world.scope.on);
    if (world.ladder) {
      if (world.ladder.mine && (world.carry.held || world.dartroom.darts?.state === 'out')) world.ladder.drop();
      world.ladder.update(dt, player);
    }
    for (const t of world.tools) t.update(dt, player);
    world.small.tick(dt);
    world.grime?.tick(dt);
    player.tip = world.carry.update(dt, camera);
    gaze(dt);
    throwing?.tick(dt);
    chase.tick(dt);
    document.body.classList.toggle('behind', chase.on);
    if (!world.closeup?.busy && !world.chess?.busy) document.body.classList.remove('wiping', 'board'); // whatever ended it, the dot comes back
    if (!world.scope.dark && !world.headset.dark) {
      chase.step(true);
      world.update(dt, camera);
      chase.step(false);
    }
    company.tick(dt, camera, (aim.acted -= dt) > 0);
    mover?.tick(dt, aim.ray);
    aim.tick(dt);
    if ((odd = !odd) || aim.game) aim.look();
    watching.tick(dt, camera, quiet);
    lens.zoom(dt, scope, close, aim.lean);
    lens.adapt(dt);
  };
  const frame = (dt: number) => {
    world.shaders.begin();
    tick(dt);
    if (world.scope.dark) {
      world.scope.draw(dt);
      return;
    }
    if (world.headset.dark) {
      world.headset.draw();
      return;
    }
    draw();
    world.scope.back(camera);
    world.after();
    pupil.look(renderer, dt);
  };

  // ------------------------------------------------ the first view

  let loading = true;
  void world.loading.arrived().then(() => {
    loading = false;
  });
  lens.open();
  // Nobody walks into a half-finished house: everything is drawn once unseen, then the first view until nothing is missing from it.
  performance.mark('loaded');
  world.sounds.open();
  world.update(0.0001, camera);
  if (!import.meta.env.DEV || !(window as any).rush) await world.loading.rehearse(draw, s => wait(0.8 + 0.18 * s)); // tools/browser.mjs sets rush for tests, which need no rehearsal
  performance.mark('rehearsed');
  const calmly = world.shaders.share;
  world.shaders.share = 400;
  for (const t0 = performance.now(); performance.now() - t0 < 25000; ) {
    world.shaders.begin();
    world.loading.survey();
    tick(0.0001);
    const other = world.shaders.missed;
    draw();
    world.after();
    const left = world.shaders.missed - other;
    if (!left && (!world.materials.blurred || performance.now() - t0 > 6000)) break;
    await new Promise(r => setTimeout(r, 8));
  }
  performance.mark('first view');
  world.shaders.share = calmly;
  canvas.classList.remove('early');
  const run = { paused: false };
  let last = performance.now();
  renderer.setAnimationLoop(now => {
    const real = (now - last) / 1000;
    const dt = Math.max(0, Math.min(0.05, real)); // on a busy computer the first frame can be dated before this code ran, and time running backward blows up the exposure
    last = now;
    if (run.paused) return;
    if (!query.has('sharp')) pace.tick(real, loading || !controls.entered);
    if (import.meta.env.DEV)
      for (let k = 1; k < ((window as any).haste ?? 1); k++) {
        // tests: several moments for every picture
        world.sky.shadows.idle = true;
        tick(dt);
        world.sky.shadows.idle = false;
      }
    frame(dt);
  });

  // ------------------------------------------------ the others

  // The games that the service keeps, by the name of their messages. Without the service they run in this page.
  const tables = {
    get all() {
      return { chess: world.chess, corn: world.corn, steeple: tiles, letters: cards, rails } as Record<
        string,
        { link: any; hear(told: any): void; lost(): void } | null
      >;
    },
    hear(name: string, told: any) {
      const t = this.all[name];
      if (t) {
        t.link = (...m: any[]) => link!.ask(name, ...m);
        t.hear(told);
      } else if (name === 'rps') signs?.hear(told);
      else if (name === 'race') race?.hear(told);
      else if (name === 'mile') mile?.hear(told);
      else if (name === 'chores') {
        if (on.chores) chores.hear(told);
      } else if (name === 'scores') {
        if (!on.games && !on.chores) return;
        scores.link ??= (...m) => link!.ask('scores', ...m);
        scores.hear(told);
      } else if (name === 'book' && book) {
        book.link ??= (...m) => link!.ask('book', ...m);
        book.hear(told);
      } else if (name === 'round' && on.chores) {
        chores.claim ??= () => link!.ask('round');
        chores.turn(told);
      }
    },
    lost() {
      for (const t of Object.values(this.all)) t?.lost();
      for (const t of [on.chores ? chores : null, signs, race, mile, scores, world.power, world.lock]) t?.lost();
      book?.forget();
    },
  };
  if (door && share)
    door.open({
      house: h => share.house(h),
      set: (n, v) => share.set(n, v),
      reset: r => share.reset(r),
      home: names => share.home(names),
      wait: s => world.home.wait(s),
      sit: (w, s) => share.sit(w, s),
      mow: n => on.mower && share.mow(n),
      lawn: l => on.mower && share.lawn(l),
      strip: (j, n) => share.strip(j, n),
      strips: (j, all) => share.strips(j, all),
      whole: (j, part) => share.whole(j, part),
      game: r => hide?.hear(r),
      table: (n, told) => tables.hear(n, told),
      gone: w => share.gone(w),
      ring: () => world.bell?.hear(),
      wave: w => world.crowd.greet(w),
      free: () => !busy('become'), // nobody becomes somebody else in the middle of a game, on the mower or the ladder, or with something in the hand
      be: who => {
        world.who = who;
        player.grow(eyesOf(who));
        pause.face();
        world.crowd.be(PEOPLE[who] ?? null).catch(e => console.error(e));
      },
      again: () => {
        share.alone();
        hide?.alone();
        tables.lost();
      },
      power: s => {
        world.power.link ??= i => link!.ask('power', i);
        world.power.hear(s);
      },
      lock: l => {
        world.lock.link ??= code => link!.ask('unlock', code);
        world.lock.hear(l);
      },
      refused: () => {
        shoo = true;
      },
    });
  else {
    $('progress').hidden = true;
    $('enter').hidden = false;
    $('tour').hidden = !on.chores;
  }

  // ------------------------------------------------ development and tests

  if (import.meta.env.DEV && notes)
    (await notes).start({
      scene: place,
      canvas,
      renderer,
      controls,
      player,
      draw,
      pause: on => {
        run.paused = on;
      },
      describe: () => ({
        time: world.day.timeName,
        pointingAt: aim.target?.label() ?? null,
        lampsOn: world.day.lit,
        renderer: (renderer.backend as any).isWebGPUBackend ? 'WebGPU' : 'WebGL',
      }),
      keep: () => ({ time: world.day.timeName, lit: world.day.lit }),
      restore: k => {
        world.day.setTime(k.time, true);
        for (const l of Object.keys(world.cfg.lamps)) world.day.setLamp(l, k.lit.includes(l), true);
      },
    });

  if (import.meta.env.DEV && furniture)
    mover = await (await furniture).start({ world, player, controls, camera }).catch(e => {
      console.error(e);
      return null;
    });

  const lab = hooks({ world, player, camera, output, pupil, lens, run, draw, tick });
  Object.assign(lab, { THREE, renderer, pace, frame, controls, link, share, door, voice, chase, aim });
  Object.assign(lab, { tiles, cards, rails, hide, signs, race, mile, scores, book, mover });
  Object.assign(lab, { needs, woes, chores, housework, praise, panel });
  (window as any).lab = lab;
}

function stop(message: string) {
  if (document.getElementById('trouble')) return;
  const say = document.createElement('p');
  const b = document.createElement('button');
  say.id = 'trouble';
  say.setAttribute('role', 'alert');
  say.textContent = message;
  b.textContent = 'Try again';
  b.onclick = () => location.reload();
  document.exitPointerLock?.();
  $('start').classList.remove('gone', 'again');
  $('start').classList.add('over', 'broken');
  $('who').append(say);
  $('go').append(b);
}
start().catch(e => {
  console.error(e);
  stop(
    e instanceof MissingFile
      ? 'Part of the house did not load. Check the connection and reload the page.'
      : 'This browser could not start the 3D view.',
  );
  (window as any).labError = String(e?.stack ?? e);
});
