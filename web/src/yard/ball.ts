// A baseball or a frisbee that lies in a front yard next door or across the street. The frisbee is now and then on the front slope of a roof next door, where the ladder reaches. Somebody brings it home, or throws it over, and it counts as soon as it is back in our yard.
// At home both lie on the shelf in the garage, where everybody can take them and play.
import * as THREE from 'three/webgpu';
import { FINISHED } from '../../server/chores.ts';
import { inside } from '../../server/floors.ts';
import { lost as place } from '../../server/yard.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import type { World } from '../engine/world';
import type { Work } from '../housework/index';
import { Glint } from './marks';
import { below, carried, Shapes, turned, wire } from './shapes';

const R = 0.0368;
const SHELF = [
  [-2.0, 0.3, 1.31],
  [-2.29, 0.3, 1.31],
];
const PATIENCE = 5; // the ball, where both lie in the garage, and how long one that is lost may still lie in our own yard
/** The roofs next door that one can get onto, and the eaves for the ladder. */
const EAVES = [
  { id: 'next-white-back', from: [-31.2, 8.05], to: [-18.6, 8.05], z: 1.975, out: [0, 1] },
  { id: 'next-white-front', from: [-31.2, -2.05], to: [-18.6, -2.05], z: 1.975, out: [0, -1] },
  { id: 'next-cream-back', from: [30.5, 10.8], to: [38.3, 10.8], z: 2.17, out: [0, 1] },
  { id: 'next-cream-front', from: [28.9, -2.85], to: [39.1, -2.85], z: 2.385, out: [0, -1] },
];
const ROOFS = [
  { id: 'next-white-back', plan: [-31.5, 3, -18.3, 8.05], at: [0, 3, 3.793], fall: [0, -0.36] },
  { id: 'next-white-front', plan: [-31.5, -2.05, -18.3, 3], at: [0, 3, 3.793], fall: [0, 0.36] },
  { id: 'next-cream-low', plan: [30.2, 6.3, 38.6, 10.8], at: [0, 10.8, 2.17], fall: [0, -0.2] },
  { id: 'next-cream-back', plan: [28.8, 1.9, 39.2, 6.6], at: [0, 1.9, 5.9], fall: [0, -0.74] },
  { id: 'next-cream-front', plan: [28.8, -2.85, 39.2, 1.9], at: [0, 1.9, 5.9], fall: [0, 0.74] },
];

/** Leather with the red seam all around it. */
function baseball() {
  const s = new Shapes().add('leather-white-shoe', new THREE.SphereGeometry(R, 32, 20));
  const a = 0.44;
  const line = Array.from({ length: 48 }, (_, i) => {
    const t = (i / 48) * Math.PI * 2;
    const u = Math.PI / 2 - (Math.PI / 2 - a) * Math.cos(t);
    const v = t / 2 + a * Math.sin(2 * t);
    return new THREE.Vector3(Math.sin(u) * Math.cos(v), Math.sin(u) * Math.sin(v), Math.cos(u));
  });
  const all = [...line, ...line.map(p => new THREE.Vector3(-p.x, -p.y, p.z))].map(p =>
    p.multiplyScalar(R * 1.004).toArray(),
  );
  s.add('cloth-duck-red', wire(all, 0.0011, 5, true));
  for (let i = 0; i < all.length; i++) {
    const p = new THREE.Vector3(...all[i]);
    const q = new THREE.Vector3(...all[(i + 1) % all.length]);
    const way = q.sub(p).normalize();
    const side = p.clone().cross(way).normalize();
    for (const k of [1, -1])
      s.add(
        'cloth-duck-red',
        wire(
          [
            p.toArray(),
            p
              .clone()
              .addScaledVector(side, 0.0038 * k)
              .addScaledVector(way, 0.002)
              .setLength(R * 1.006)
              .toArray(),
          ],
          0.0005,
          3,
        ),
      );
  }
  return s.group('baseball');
}
const ring = () =>
  new Shapes()
    .add(
      'plastic-safety-orange',
      turned(
        [
          [0.088, 0.002],
          [0.1, 0],
          [0.125, 0.0005],
          [0.1345, 0.004],
          [0.135, 0.0085],
          [0.131, 0.0125],
          [0.12, 0.0145],
          [0.1, 0.0125],
          [0.089, 0.0085],
          [0.0868, 0.005],
          [0.088, 0.002],
        ],
        64,
      ),
    )
    .group('flying-ring'); // its old name, which the service still knows

export class Ball implements Work {
  private toys: Thing[];
  private known = '';
  private wait = 0;
  /** This visitor had it on the other side. */
  private away = false;
  private glint: Glint;
  private lay = '';
  private mine = false;
  private p = new THREE.Vector3();
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    const { ladder } = world;
    if (ladder) {
      ladder.cfg.eaves.push(...EAVES);
      ladder.cfg.roofs.push(...ROOFS);
      world.carry.roof = p => ladder.downhill(p);
    }
    this.glint = new Glint(world);
    const place = (i: number) => {
      const [x, y, z] = SHELF[i];
      return [x, y, below(world, x, y, z + 0.12, 0.3)?.point.y ?? z];
    };
    const [a, b] = [place(0), place(1)];
    const ball = baseball();
    ball.position.y = R;
    const g = new THREE.Group();
    g.name = 'baseball';
    g.add(ball);
    this.toys = [
      carried(
        world,
        {
          item: 'toy-baseball',
          kind: 'ball',
          say: 'baseball',
          room: 'garage',
          at: a,
          turn: 25,
          height: R * 2,
          grip: [0, 0, R],
        },
        [g],
      ),
      carried(
        world,
        {
          item: 'toy-flying-ring',
          kind: 'ring',
          say: 'frisbee',
          room: 'garage',
          at: b,
          turn: 0,
          height: 0.0145,
          grip: [0.125, 0, 0.006],
        },
        [ring()],
      ),
    ];
  }
  private home(t: Thing, [x, y, z]: number[]) {
    t.home.at.set(x, z, -y);
    if (!t.put && t.holder < 0 && t !== this.world.carry.held) this.world.carry.home(t);
  }
  /** On a slope the frisbee lies flat on the roof, and a ball that was laid down there rolls off. */
  private settle() {
    const {
      world,
      toys: [ball, ring],
    } = this;
    const { carry } = world;
    const held = carry.held === ball;
    if (this.mine && !held && ball.put && !carry.flying && world.ladder?.downhill(ball.root.position))
      carry.release(ball);
    this.mine = held || (this.mine && carry.flying);
    if (ring === carry.held || ring.holder >= 0 || ring.drift || carry.flying) {
      this.lay = '';
      return;
    }
    const { root } = ring;
    const key =
      root.position
        .toArray()
        .map(v => v.toFixed(2))
        .join() + root.parent!.id;
    if (key === this.lay) return;
    this.lay = key;
    const down = world.ladder?.downhill(root.position);
    if (!down) return;
    // Three points around it say how the shingles lie, so that a rough course under one of them does not matter much.
    const { picker } = world;
    const p = root.position;
    const on = [0, 2.1, 4.2].map(a => {
      const x = p.x + 0.12 * Math.cos(a);
      const z = p.z + 0.12 * Math.sin(a);
      picker.skip.add(root);
      const h = below(world, x, -z, p.y + 0.35, 0.8);
      picker.skip.delete(root);
      return h?.point;
    });
    if (on.some(q => !q)) return;
    const [a, b, c] = on as THREE.Vector3[];
    const n = c.clone().sub(a).cross(b.clone().sub(a)).normalize();
    if (n.y < 0) n.negate();
    if (n.y < 0.6) return;
    root.position.y = (a.y + b.y + c.y) / 3 + 0.004;
    root.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), n);
    root.updateMatrixWorld(true);
    this.lay =
      root.position
        .toArray()
        .map(v => v.toFixed(2))
        .join() + root.parent!.id;
    world.sky.shadows.touch();
  }
  tick(dt: number) {
    this.settle();
    const { world, chores, toys } = this;
    const s = chores.state('ball');
    if (!s) return;
    const open = !chores.tour && s[1] !== FINISHED;
    const key = open ? `${s[2]},${s[3]}` : 'home';
    if (key !== this.known) {
      const lost = open ? place(s[2], s[3]).at : null;
      if (lost) {
        const on = below(world, lost[0], lost[1], 7, 12);
        if (!on) return;
        this.home(toys[s[2]], [lost[0], lost[1], on.point.y]);
      }
      toys.forEach((t, i) => {
        if (!lost || i !== s[2]) {
          const [x, y, z] = SHELF[i];
          const on = below(world, x, y, z + 0.12, 0.3);
          this.home(t, [x, y, on && on.point.y > z - 0.05 ? on.point.y : z]);
        }
      });
      this.known = key;
      this.away = false;
      this.wait = 0;
    }
    if (!open) {
      this.glint.tick(dt, null);
      return;
    }
    const t = toys[s[2]];
    const held = t === world.carry.held;
    const p = t.root.getWorldPosition(new THREE.Vector3());
    const at = held ? world.doing.eye : p;
    const ours = inside(world.cfg.stops?.own ?? [], at.x, -at.z);
    this.glint.tick(
      dt,
      held || ours || t.holder >= 0 || t.drift || world.carry.flying ? null : this.p.copy(p).setY(p.y + 0.04),
    );
    if (held && !ours) this.away = true;
    if (t.holder >= 0) this.away = false;
    if (!ours || t.drift || world.carry.flying || t.holder >= 0) {
      this.wait = 0;
      return;
    }
    if (this.away) {
      this.away = false;
      chores.work('ball', 1 - s[0]);
      world.sounds.play('chime', at, 1.5, 0.35);
      return;
    }
    if (!held && t.put && (this.wait += dt) > PATIENCE) {
      this.wait = 0;
      world.carry.home(t);
    } // it was lost anew while it still lay here
  }
}
