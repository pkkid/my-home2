// No tool for a chore can be lost. An open tray with two more wrenches stands on the workbench in the garage, and a tool nobody holds or stands beside goes home after a few minutes.
// The service does that for the whole house (web/server/left.ts). Without it, this page does.
import * as THREE from 'three/webgpu';
import { SOON, TOOLS } from '../../server/left.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import type { World } from '../engine/world';
import type { Work } from '../housework/index';
import { at, below, box, carried, settle, Shapes, turned } from '../yard/shapes';

const SPOT = [-2.13, 3.8, 0.95];
const LONG = 0.34;
const WIDE = 0.15;
const HIGH = 0.058;
const NEAR = 9; // where the tray stands on the workbench, how large it is, and how close to a tool one has to be for it to stay
const BACK = -Math.PI / 2;

export class Toolbox implements Work {
  private alone = new Map<string, number>();
  private since = 0;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    const first = world.carry.things.find(t => t.cfg.item === 'garage-wrench');
    if (!first) return;
    const y = below(world, SPOT[0], SPOT[1], SPOT[2], 0.6)?.point.y ?? 0.76;
    const R = 'plastic-red-gloss';
    const s = new Shapes();
    s.add(R, box(WIDE, 0.003, LONG), at(0, 0.0015, 0));
    for (const k of [-1, 1])
      s.add(R, box(0.003, HIGH, LONG), at((k * WIDE) / 2, HIGH / 2, 0))
        .add(R, box(0.007, 0.004, LONG), at((k * WIDE) / 2, HIGH, 0))
        .add(R, box(WIDE, HIGH, 0.003), at(0, HIGH / 2, (k * LONG) / 2))
        .add(R, box(0.034, 0.125, 0.003), at(0, 0.0625, (k * LONG) / 2));
    s.add(
      'steel-brushed',
      turned(
        [
          [0, 0],
          [0.008, 0],
          [0.008, LONG + 0.014],
          [0, LONG + 0.014],
        ],
        20,
      ),
      at(0, 0.112, -(LONG + 0.014) / 2, Math.PI / 2),
    );
    const g = s.group('garage-tool-tray');
    g.position.set(SPOT[0], y, -SPOT[1]);
    g.rotation.y = 0.05;
    settle(world, g, world.plan.roomOf('garage'));
    // Their shape is that of the wrench on the wall, around its own origin
    const back = first.root.matrixWorld.clone().invert();
    const shape = () => {
      const w = new Shapes();
      for (const m of first.meshes) {
        m.updateWorldMatrix(true, false);
        w.add(
          m.userData.material ?? 'steel-brushed',
          m.geometry.clone(),
          new THREE.Matrix4().multiplyMatrices(back, m.matrixWorld),
        );
      }
      return w;
    };
    [
      [-0.035, 0.12],
      [0.034, -0.09],
    ].forEach(([x, turn], i) => {
      const item = `spare-wrench-${i + 1}`;
      const t = carried(
        world,
        {
          item,
          kind: 'wrench',
          say: 'wrench',
          room: 'garage',
          at: [SPOT[0] + x, SPOT[1], y + 0.24],
          turn: 0,
          height: 0.24,
          grip: [...(first.cfg.grip ?? [0, -0.017, -0.12])],
          parts: undefined,
        } as any,
        [shape().group(item)],
      );
      t.home.turn.setFromEuler(new THREE.Euler(BACK, turn, 0, 'YXZ'));
      t.home.at.set(SPOT[0] + x, y + 0.0215, -SPOT[1] - 0.105);
      world.carry.home(t);
    });
    // A wrench is thin. Put down on its end it could hardly be seen, so it lies down
    for (const t of world.carry.things) if (t.cfg.kind === 'wrench') lies(t);
  }
  tick(dt: number) {
    if ((this.since += dt) < 5) return;
    const gone = this.since;
    this.since = 0;
    const { world, alone } = this;
    if (this.chores.link || this.chores.tour) {
      alone.clear();
      return;
    }
    const eye = world.eyes.position;
    const p = new THREE.Vector3();
    const wait = (name: string, away: boolean, o: THREE.Object3D, home: () => void) => {
      if (!away || o.getWorldPosition(p).distanceTo(eye) < NEAR) {
        alone.delete(name);
        return;
      }
      const t = (alone.get(name) ?? 0) + gone;
      if (t * 1000 >= SOON) {
        alone.delete(name);
        home();
      } else alone.set(name, t);
    };
    for (const t of world.carry.things) {
      const name = `thing:${t.cfg.item}`;
      if (TOOLS.test(name)) wait(name, t !== world.carry.held && !!t.put, t.root, () => world.home.send(name));
    }
    for (const t of world.tools)
      if (TOOLS.test(`tool:${t.cfg.kind}`)) wait(t.cfg.kind, !t.mine && t.away, t.meshes[0], () => t.homeward());
  }
}
/** It lies flat when it is put down. */
function lies(t: Thing) {
  const { foot: f } = t;
  t.lies = {
    x: f.x,
    z: -(f.low + f.high / 2),
    wide: f.wide,
    deep: f.high,
    high: f.deep,
    low: f.z - f.deep / 2,
    round: false,
  };
}
