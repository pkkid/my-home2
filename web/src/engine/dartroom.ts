// The dart board in the garage: its doors, the line, the games on its slate, and what the prompt offers there.
import { Darts, type DartConfig, type DartSpot } from './darts';
import * as THREE from 'three/webgpu';
import { toThree } from './coords';
import { Chalk, HIGH as SLATE, WIDE as BROAD } from './chalk';
import { reshape } from './flat';
import { Contest } from './contest';
import { type World } from './world';

const Y = new THREE.Vector3(0, 1, 0);

export class DartRoom {
  constructor(readonly world: World) {}
  /** The dart board, once its room is loaded. */
  darts: Darts | null = null;
  dartboard: {
    cfg: DartConfig;
    sheet: THREE.Object3D[];
    parts: THREE.Object3D[];
    doors: THREE.Object3D[];
    darts: THREE.Object3D[];
  } | null = null;

  /** Sets up the dart game. */
  playable(cfg: DartConfig, find: (n: string) => THREE.Object3D) {
    const sheet = cfg.sheet.map(find);
    const parts = cfg.parts.map(find);
    const all = [...sheet, ...parts];
    const leaves = this.world.openings
      .filter(o => o.cfg.id.startsWith(`${cfg.item}/`))
      .flatMap(o => o.cfg.parts.map(p => find(p.object)));
    const darts = cfg.darts.map(n => {
      const d = find(n);
      const g = new THREE.Group();
      d.parent!.add(g);
      g.position.copy(d.position);
      g.quaternion.copy(d.quaternion).multiply(new THREE.Quaternion().setFromAxisAngle(Y, Math.PI));
      g.updateWorldMatrix(true, true);
      g.attach(d);
      return g;
    });
    this.dartboard = { cfg, sheet, parts, doors: leaves, darts };
    const doors = this.world.openings.filter(o => o.cfg.id.startsWith(`${cfg.item}/`));
    const way = toThree([...cfg.way.slice(0, 2), 0]);
    this.darts = new Darts(
      this.world.scene,
      this.world.camera as THREE.PerspectiveCamera,
      {
        face: toThree(cfg.face),
        turn: Math.atan2(way.x, way.z),
        floor: cfg.floor,
        items: ['sheet', 'board'],
        rack: darts[0].parent!,
        isOpen: () => doors.every(o => o.target === 1 && o.t > 0.4),
        darts,
        hand: this.world.carry.fist,
        hit: (ray, far) => {
          const s = this.world.picker.aim(ray, far);
          return (
            s && {
              distance: s.distance,
              item: all.some(o => {
                for (let q: THREE.Object3D | null = s.object; q; q = q.parent) if (q === o) return true;
                return false;
              })
                ? 'sheet'
                : undefined,
            }
          );
        },
        landed: (at, stuck) => this.world.sounds.play(stuck ? 'thud' : 'clink', at),
      },
      this.world.calm,
    );
    this.games(cfg, find);
  }
  /** Where another visitor is and what they hold, or null. Set by Share. */
  spot: (who: number) => { at: THREE.Vector3; held: string; yaw: number; pitch: number } | null = () => null;

  /** Games at the dart board, with the score in chalk on the slate inside its left door. */
  private games(cfg: DartConfig, find: (n: string) => THREE.Object3D) {
    const at = this.world.cfg.placed?.[cfg.item];
    const o = this.world.openings.find(o => o.cfg.id.startsWith(`${cfg.item}/`));
    if (!at || !o) return;
    const door = find(`${cfg.item}/door-left`);
    const room = this.world.plan.roomAt(toThree(cfg.face)) ?? this.world.plan.outside;
    const chalk = new Chalk(room);
    const { mesh } = chalk;
    const was = o.t;
    // The slate as the closed door carries it: 24.6 mm in front of the middle of the cabinet, writing side to the board. See assets/dart-cabinet-dark-wood/build.py.
    const turn = THREE.MathUtils.degToRad(at[3]);
    const x = -0.1235;
    const y = -0.0243;
    const z = 0.096 + SLATE / 2;
    mesh.position.copy(
      toThree([
        at[0] + x * Math.cos(turn) - y * Math.sin(turn),
        at[1] + x * Math.sin(turn) + y * Math.cos(turn),
        at[2] + z,
      ]),
    );
    mesh.rotation.y = turn + Math.PI;
    o.t = 0;
    o.place();
    door.updateWorldMatrix(true, true);
    mesh.updateMatrixWorld();
    door.attach(mesh);
    o.t = was;
    o.place();
    door.updateWorldMatrix(true, true);
    reshape();
    const contest = new Contest(this.darts!, chalk, {
      me: () => this.world.who,
      shared: this.world.shared,
      isOpen: () => o.target === 1 && o.t > 0.4,
      inside: p => this.world.plan.roomAt(p) === room,
      stuck: p => this.world.sounds.play('thud', p),
      hit: (ray, far) => this.world.picker.aim(ray, far),
      other: who => {
        const p = this.spot(who);
        return p && { at: p.at, darts: p.held === 'dart' };
      },
    });
    const drawing = this.world.boards.add({
      id: 'darts',
      say: 'slate',
      wide: BROAD,
      high: SLATE,
      at: mesh.position.clone(),
      turn: mesh.quaternion.clone(),
      room,
      scale: 3000,
      open: () => o.target === 1 && o.t > 0.95,
      score: { shown: () => mesh.visible, contest },
      also: at => {
        for (let q: THREE.Object3D | null = door; q; q = q.parent) {
          const f = this.world.uses.get(q);
          if (f) return f(at);
        }
        return null;
      },
    });
    mesh.parent!.add(drawing);
    reshape();
  }

  /** What the dart game has to say about the thing in the middle of the view. */
  dart(seen: { object: THREE.Object3D; distance: number } | null): DartSpot | null {
    if (!this.darts || !this.dartboard || !seen) return null;
    const has = (list: THREE.Object3D[]) => {
      for (let o: THREE.Object3D | null = seen.object; o; o = o.parent) if (list.includes(o)) return true;
      return false;
    };
    if (this.darts.state === 'rest' && has(this.dartboard.doors) && !has(this.dartboard.darts)) return null; // its doors open and close like all others
    const item = has(this.dartboard.parts) ? 'board' : has(this.dartboard.sheet) ? 'sheet' : '';
    return item ? this.darts.aim({ name: 'Dart board', item, distance: seen.distance }) : null;
  }

  putDartsBack() {
    const { darts } = this;
    if (darts?.state === 'out') {
      if (darts.contest) darts.contest.put();
      else darts.rest();
      return true;
    }
    return false;
  }

  tick(dt: number, camera: THREE.PerspectiveCamera) {
    const eye = camera.position;
    if (this.darts) {
      this.darts.camera = camera;
      this.darts.update(dt);
      this.darts.contest?.update(dt);
      if (
        this.darts.state === 'out' &&
        this.world.plan.roomAt(eye) !== this.world.plan.roomAt(toThree(this.dartboard!.cfg.face))
      )
        this.putDartsBack();
    }
  }
}
