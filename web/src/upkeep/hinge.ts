// A door that creaks whenever it moves, a different one each time. The oil can stands on the workbench in the garage. A drop on each hinge, and it is quiet.
import * as THREE from 'three/webgpu';
import { FINISHED } from '../../server/chores.ts';
import { HINGES } from '../../server/upkeep.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { smooth, type Steps } from '../engine/hands';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { at, below, carried, Shapes, turned, wire } from '../yard/shapes';

const BENCH = [-2.22, 2.98, 0.76, 60];
const TIP = new THREE.Vector3(0, 0.168, -0.118); // where the can stands, and the end of its spout

export class Hinge implements Work {
  private can: Thing;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    const s = new Shapes()
      .add(
        'metal-green-dark',
        turned(
          [
            [0, 0],
            [0.036, 0],
            [0.038, 0.003],
            [0.038, 0.008],
            [0.036, 0.011],
            [0.036, 0.056],
            [0.034, 0.064],
            [0.024, 0.078],
            [0.012, 0.086],
            [0.0105, 0.09],
          ],
          32,
        ),
      )
      .add(
        'metal-brass',
        turned(
          [
            [0.0125, 0.086],
            [0.0135, 0.088],
            [0.0135, 0.1],
            [0.0115, 0.103],
            [0.004, 0.107],
            [0, 0.107],
          ],
          20,
        ),
      )
      .add(
        'metal-brass',
        wire([[0, 0.1, 0], [0, 0.122, -0.012], [0, 0.146, -0.06], [0, 0.163, -0.104], TIP.toArray()], 0.0026, 10),
      )
      .add(
        'metal-black',
        wire(
          [
            [0, 0.02, 0.036],
            [0, 0.03, 0.058],
            [0, 0.055, 0.062],
            [0, 0.078, 0.046],
            [0, 0.092, 0.013],
          ],
          0.0026,
          8,
        ),
      )
      .add(
        'metal-brass',
        turned(
          [
            [0.0015, 0],
            [0.0036, 0.001],
            [0.0036, 0.004],
          ],
          12,
        ),
        at(0, 0.146, -0.06, -0.95),
      );
    const on = below(world, BENCH[0], BENCH[1], BENCH[2] + 0.1, 0.3)?.point.y ?? BENCH[2];
    this.can = carried(
      world,
      {
        item: 'oil-can',
        kind: 'oil',
        say: 'oil can',
        room: 'garage',
        at: [BENCH[0], BENCH[1], on],
        turn: BENCH[3],
        height: 0.1,
        grip: [0, 0, 0.04],
      },
      [s.group('oil-can')],
    );
    world.offers.push(o => this.offer(o));
    world.foley.creaks = name => name === this.name;
    world.carry.hints.set('oil', () =>
      this.name && !world.carry.busy ? 'One door in the house creaks. Open and close them to find it' : '',
    );
  }
  /** The doorway of the door that creaks now, or nothing. */
  get name() {
    const s = this.chores.state('hinge');
    return s && !this.chores.tour && s[1] !== FINISHED ? HINGES[s[2]] : '';
  }

  private offer(o: THREE.Object3D | null): Usable | null {
    const { world, can, name } = this;
    const { carry } = world;
    if (!o || carry.held !== can || carry.busy || !name) return null;
    const door = world.openings.find(d => d.cfg.door && !d.cfg.cover && d.owns(o));
    if (!door || door.parts[0]?.slides || !HINGES.includes(door.name)) return null;
    const swing = () => ({
      label: door.target ? 'Close the door' : 'Open the door',
      use: () => {
        door.target = 1 - door.target;
      },
    });
    return door.name === name
      ? { label: () => 'Oil the hinges', reach: 2.2, use: () => this.oil(door), also: swing }
      : {
          label: () => `${swing().label}<small>The hinges of this one look fine</small>`,
          reach: 2.2,
          use: () => swing().use(),
        };
  }
  private oil(door: World['openings'][number]) {
    const { world, can, chores } = this;
    const hands = world.doing;
    const { sounds } = world;
    const leaf = door.parts[0].object;
    const box = new THREE.Box3().setFromObject(leaf);
    const pin = leaf.getWorldPosition(new THREE.Vector3());
    const eye = hands.eye;
    const near = new THREE.Vector3(eye.x - pin.x, 0, eye.z - pin.z).normalize();
    const p = new THREE.Vector3();
    const tall = box.max.y - box.min.y;
    const spots = [0.52, 0.13].map(k =>
      pin
        .clone()
        .setY(box.min.y + tall * k)
        .addScaledVector(near, 0.03),
    );
    const turn = hands.level.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.25, 0, 0)));
    const low = hands.level.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.85, 0, 0)));
    const hold = (spot: THREE.Vector3, back: number, q: THREE.Quaternion, k: number) =>
      hands.hold(
        p.copy(spot).addScaledVector(near, back).sub(TIP.clone().sub(can.grip).applyQuaternion(q)).clone(),
        q,
        k,
      );
    let seen = 0;
    let was = -1;
    const look = (at: THREE.Vector3, k: number) => {
      const s = smooth(k);
      if (!k || s < seen) seen = 0;
      if (seen < 1) world.gaze(at, (s - seen) / (1 - seen));
      seen = s;
    };
    hands.run(
      (function* (): Steps {
        const q = new THREE.Quaternion();
        const mid = new THREE.Vector3();
        yield* hands.over(0.6, k => {
          look(spots[0], k);
          hold(spots[0], 0.1 * (1 - smooth(k)), turn, smooth(k));
        });
        for (let n = 0; n < 2; n++) {
          const now = n ? low : turn;
          if (n)
            yield* hands.over(0.7, k => {
              look(spots[1], k);
              mid.lerpVectors(spots[0], spots[1], smooth(k));
              q.slerpQuaternions(turn, low, smooth(k));
              hold(mid, 0.09 * Math.sin(Math.PI * k), q, 1);
            });
          for (let d = 0; d < 2; d++) {
            sounds.play('squirt', spots[n], 1.35, 0.7);
            yield* hands.over(0.45, k => hold(spots[n], -0.004 * Math.sin(Math.PI * k), now, 1));
          }
        }
        chores.work('hinge', 1 - chores.state('hinge')![0]);
        yield* hands.over(0.35, k => hold(spots[1], 0.1 * smooth(k), low, 1 - smooth(k)));
        hands.carry.pose = null;
        was = door.target;
        door.target = was ? 0.72 : 0.28;
        yield* hands.over(0.55);
        door.target = was; // and it swings without a sound
      })(),
      pin.clone().setY(eye.y),
      () => {
        if (was >= 0) door.target = was;
      },
    );
  }
  tick() {}
}
