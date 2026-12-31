// The blockout: the whole house and yard as plain shapes, to check sizes, positions, and doors on foot.
import * as THREE from 'three/webgpu';
import { calm, Controls, touch } from '../engine/controls';
import { toThree } from '../engine/coords';
import { Darts, score } from '../engine/darts';
import { Player } from '../engine/player';
import { House, type Aimed, type Data } from './house';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const query = new URLSearchParams(location.search);
const feet = (m: number) => {
  const inch = Math.round(m / 0.0254);
  return inch < 24 ? `${inch}"` : `${Math.floor(inch / 12)}'${inch % 12}"`;
};
const sized = (s?: number[]) => (s ? `${feet(s[0])} wide, ${feet(s[1])} deep, ${feet(s[2])} high` : '');

/** The house data, either packed into the page or next to it. */
async function read(): Promise<[Data, Float32Array]> {
  const packed = document.getElementById('house-data')?.textContent?.trim();
  if (!packed) {
    const [a, b] = await Promise.all([fetch('blockout/blockout.json'), fetch('blockout/shell.bin')]);
    return [await a.json(), new Float32Array(await b.arrayBuffer())];
  }
  const bytes = Uint8Array.from(atob(packed), c => c.charCodeAt(0));
  const all = await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const n = new DataView(all).getUint32(0, true);
  return [JSON.parse(new TextDecoder().decode(new Uint8Array(all, 4, n))), new Float32Array(all.slice(4 + n))];
}

// Developer notes (F1) exist only in development. The build drops this line and the whole module with it.
const notes = import.meta.env.DEV ? import('../dev/notes') : null;

async function start() {
  const canvas = $<HTMLCanvasElement>('view');
  const renderer = new THREE.WebGPURenderer({ canvas, antialias: true, forceWebGL: query.has('webgl') } as any);
  const [[data, shell]] = await Promise.all([read(), renderer.init()]);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const lost = renderer.onDeviceLost;
  renderer.onDeviceLost = (i: any) => {
    lost.call(renderer, i);
    stop('The 3D view stopped. Reload the page to continue.');
  };
  const camera = new THREE.PerspectiveCamera(70, 1, 0.05, 160);
  const player = new Player(camera, calm);
  const house = new House(data, shell, player);
  player.solids = house.solids;
  const resize = () => {
    renderer.setPixelRatio(Math.min(devicePixelRatio, touch ? 1.5 : 2));
    renderer.setSize(innerWidth, innerHeight, false);
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
  };
  addEventListener('resize', resize);
  resize();

  const board = data.items.find(i => i.darts);
  const doors = !board ? [] : [...house.movers.values()].filter(m => m.item === board.id);
  const turn90 = THREE.MathUtils.degToRad(board?.turn ?? 0);
  const darts = !board
    ? ({
        state: 'rest',
        holding: false,
        left: 0,
        aim: () => undefined,
        sight: () => [0, 0],
        rest() {},
        update() {},
      } as unknown as Darts) // a house without a dart board
    : new Darts(
        house.scene,
        camera,
        {
          face: toThree([board.at[0], board.at[1], board.at[2] + board.size[2] / 2]).add(
            new THREE.Vector3(Math.sin(turn90), 0, Math.cos(turn90)).multiplyScalar(0.0145),
          ),
          turn: turn90,
          floor: data.rooms.find(r => r.id === board.room)!.z,
          items: [board.id, ...doors.map(m => m.id)],
          rack: doors.at(-1)!.group,
          isOpen: () => doors.every(m => m.t > 0.4),
          hit: (ray, far) => house.aim(ray, far),
        },
        calm,
      );
  const putBack = () => {
    if (darts.state === 'out') darts.rest();
  };
  $('drop').onclick = () => {
    putBack();
    canvas.focus();
  };

  // Places to jump to
  const go = (id: string) => {
    const p = data.places.find(p => p.id === id)!;
    player.place(toThree([p.at[0], p.at[1], p.at[2] + 1.65]), toThree(p.look));
  };
  for (const floor of ['Outside', 'Main floor', 'Upstairs', 'Basement']) {
    const h = document.createElement('h2');
    const list = document.createElement('div');
    h.textContent = floor;
    list.className = 'places';
    for (const p of data.places.filter(p => p.floor === floor)) {
      const b = document.createElement('button');
      b.textContent = p.name;
      b.dataset.place = p.id;
      b.onclick = () => {
        go(p.id);
        menu(false);
        controls.enter();
      };
      list.append(b);
    }
    $('rooms').append(h, list);
  }
  const menu = (open = $('rooms').hidden) => {
    $('rooms').hidden = !open;
    $('menu').setAttribute('aria-expanded', String(open));
    if (open) {
      document.exitPointerLock?.();
      controls.keys.clear();
      ($('rooms').querySelector('button') as HTMLElement).focus();
    }
  };
  $('menu').onclick = () => menu();
  addEventListener('keydown', e => {
    if (e.code === 'Escape' && !$('rooms').hidden) {
      menu(false);
      $('menu').focus();
    }
  });

  // Names on the furniture
  let named = true;
  const nameButton = $('names');
  const toggle = () => {
    named = !named;
    nameButton.setAttribute('aria-pressed', String(named));
    if (!named) for (const t of tags) t.el.hidden = true;
  };
  nameButton.onclick = () => {
    toggle();
    canvas.focus();
  };
  const tags = [
    ...data.items
      .filter(i => !i.on && Math.max(...i.size) > 0.28 && !/outlet|vent/i.test(i.label))
      .map(i => ({
        text: i.label,
        room: i.room,
        at: toThree([i.at[0], i.at[1], i.at[2] + i.size[2] + 0.07]),
        size: Math.max(...i.size),
      })),
    ...data.labels.map(l => ({ text: l.text, room: l.room, at: toThree([l.at[0], l.at[1], l.at[2]]), size: 0.3 })),
  ].map(t => {
    const el = document.createElement('span');
    el.textContent = t.text;
    el.hidden = true;
    $('tags').append(el);
    return { ...t, el, w: 0, seen: false, tried: 0 };
  });
  for (const t of tags) {
    t.el.hidden = false;
    t.w = t.el.offsetWidth;
    t.el.hidden = true;
  }
  const v = new THREE.Vector3();
  let turn = 0;
  let playing = false;
  const tag = (room: string | null) => {
    if (playing !== darts.holding) {
      playing = darts.holding;
      if (playing) for (const t of tags) t.el.hidden = true;
    } // names would cover the board
    if (!named || playing) return;
    turn++;
    const used: number[][] = [[innerWidth / 2 - 130, innerHeight / 2 - 14, innerWidth / 2 + 130, innerHeight / 2 + 90]];
    const near = tags
      .map((t, k) => ({ t, k, d: t.at.distanceTo(camera.position) }))
      .sort((a, b) => a.d / (0.5 + Math.min(2, a.t.size)) - b.d / (0.5 + Math.min(2, b.t.size)));
    for (const { t, k, d } of near) {
      let show =
        d < (room ? 9 : 14) &&
        d > 0.5 &&
        (room
          ? t.room === room ||
            !!data.rooms.find(
              r =>
                r.id === t.room &&
                r.z === 0 &&
                ['kitchen', 'dining', 'nook'].includes(r.id) &&
                ['kitchen', 'dining', 'nook'].includes(room),
            )
          : !data.rooms.some(r => r.id === t.room));
      if (show) {
        v.copy(t.at).project(camera);
        show = v.z < 1 && Math.abs(v.x) < 0.97 && Math.abs(v.y) < 0.95;
      }
      if (show) {
        if (t.tried === 0 || (turn + k) % 6 === 0) {
          t.seen = house.sees(camera.position, t.at);
          t.tried = 1;
        }
        show = t.seen;
      } else t.tried = 0;
      if (show) {
        const x = ((v.x + 1) / 2) * innerWidth;
        const y = ((1 - v.y) / 2) * innerHeight;
        const b = [x - t.w / 2 - 3, y - 20, x + t.w / 2 + 3, y + 2];
        show = !used.some(u => b[0] < u[2] && b[2] > u[0] && b[1] < u[3] && b[3] > u[1]);
        if (show) {
          used.push(b);
          t.el.style.transform = `translate(${(x - t.w / 2).toFixed(1)}px, ${(y - 18).toFixed(1)}px)`;
        }
      }
      if (t.el.hidden === show) t.el.hidden = !show;
    }
  };

  // Looking at things
  const controls = new Controls(
    canvas,
    player,
    () => {
      if (target?.use && (target.far || target.distance < 2.1)) target.use();
    },
    code => {
      if (code === 'KeyL') toggle();
      if (code === 'KeyQ') putBack();
      if (code === 'KeyM') {
        menu();
        if ($('rooms').hidden) controls.enter();
      }
    },
  );
  $('enter').onclick = () => controls.enter();
  let target: (Aimed & { distance: number }) | null = null;
  let said = '';
  let place = '';
  const ray = new THREE.Ray();
  const look = () => {
    camera.updateMatrixWorld();
    ray.origin.setFromMatrixPosition(camera.matrixWorld);
    ray.direction.set(0, 0, -1).transformDirection(camera.matrixWorld);
    target = controls.entered ? house.aim(ray, 6) : null;
    const game = darts.aim(target);
    target = game ?? target;
    const use = target?.use && (target.far || target.distance < 2.1);
    const aiming = !!target?.lean && darts.left > 0;
    const [sx, sy] = aiming ? darts.sight() : [0, 0];
    const px = innerHeight / 2 / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    $('dot').classList.toggle('aim', aiming);
    $('dot').style.transform = aiming
      ? `translate(${(Math.tan(sx) * px).toFixed(1)}px, ${(-Math.tan(sy) * px).toFixed(1)}px)`
      : '';
    $('drop').hidden = !touch || darts.state === 'rest';
    const text = use
      ? `${touch ? '' : '<kbd>E</kbd>'}${target!.action}`
      : player.seated
        ? touch
          ? 'Push the stick to stand up'
          : 'Walk to stand up'
        : (target?.name ?? '');
    const small = target?.note ?? sized(target?.size);
    const say =
      text && `<b>${text}</b>${small ? `<small>${target?.note || !(use || player.seated) ? small : ''}</small>` : ''}`;
    $('dot').classList.toggle('on', !!use);
    $('prompt').classList.toggle('on', !!say);
    if (say !== said) {
      said = say;
      if (say) $('prompt').innerHTML = say;
    }
    const p = player.feet;
    const eye = camera.position;
    const r = house.room(eye.x, -eye.z, player.seated ? eye.y - 1 : p.y);
    const now = r
      ? `<b>${r.name || 'Stairs'}</b>${r.size ? ` ${r.size[0]} deep, ${r.size[1]} wide` : ''}`
      : '<b>Outside</b>';
    if (now !== place) {
      place = now;
      $('here').innerHTML = now;
    }
    tag(r?.id ?? null);
  };

  let last = performance.now();
  let paused = false;
  const frame = (dt: number) => {
    controls.steer();
    player.update(dt);
    house.update(dt);
    darts.update(dt);
    look();
    const lean = target?.lean && !calm ? 42 : 70;
    const f = camera.fov;
    if (f !== lean) {
      camera.fov = Math.abs(f - lean) < 0.05 ? lean : f + (lean - f) * (1 - Math.exp(-dt * 6));
      camera.updateProjectionMatrix();
    }
    renderer.render(house.scene, camera);
  };
  go('front');
  renderer.setAnimationLoop(now => {
    const dt = Math.max(0, Math.min(0.05, (now - last) / 1000));
    last = now;
    if (!paused) frame(dt);
  });

  $('progress').hidden = true;
  $('enter').hidden = false;
  $('keys').hidden = false;
  $('keys').innerHTML = touch
    ? 'Drag to look. Use the stick to walk. Tap to open doors and sit down.'
    : [
        '<kbd>W A S D</kbd> walk',
        '<kbd>Mouse</kbd> look',
        '<kbd>E</kbd> open, sit, lie down',
        '<kbd>Shift</kbd> hurry',
        '<kbd>Space</kbd> jump',
        '<kbd>C</kbd> duck',
        '<kbd>Q</kbd> put down',
        '<kbd>M</kbd> rooms',
        '<kbd>L</kbd> names',
        '<kbd>Esc</kbd> free the mouse',
      ]
        .map(k => `<span>${k}</span>`)
        .join('');
  if (import.meta.env.DEV)
    (await notes!).start({
      scene: 'blockout',
      canvas,
      renderer,
      controls,
      player,
      draw: () => renderer.render(house.scene, camera),
      pause: on => {
        paused = on;
      },
      describe: () => ({
        room:
          house.room(camera.position.x, -camera.position.z, player.seated ? camera.position.y - 1 : player.feet.y)
            ?.id ?? 'outside',
        pointingAt: target && { name: target.name, item: target.item ?? null, distance: +target.distance.toFixed(2) },
        seated: player.seated,
        renderer: (renderer.backend as any).isWebGPUBackend ? 'WebGPU' : 'WebGL',
      }),
      keep: () => [...house.movers.values()].filter(m => m.target).map(m => m.id),
      restore: (open: string[]) => {
        for (const m of house.movers.values()) {
          m.t = m.target = open.includes(m.id) ? 1 : 0;
          m.set(m.t);
        }
      },
    });
  (window as any).lab = {
    ready: true,
    renderer,
    house,
    player,
    darts,
    score,
    camera,
    data,
    go,
    frame,
    controls,
    THREE,
    toThree,
    get target() {
      return target;
    },
    pause(on: boolean) {
      paused = on;
    },
    names(on: boolean) {
      if (named !== on) toggle();
    },
  };
}
function stop(message: string) {
  $('start').classList.remove('gone');
  $('progress').hidden = false;
  $('progress').textContent = message;
  $('enter').hidden = $('keys').hidden = true;
}
start().catch(e => {
  console.error(e);
  stop('This browser could not start the 3D view.');
  (window as any).labError = String(e?.stack ?? e);
});
