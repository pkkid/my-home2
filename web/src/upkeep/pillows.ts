// The two pillows on the chaise lie on the floor beside it while somebody is on it, or they would go right through the body. Everybody sees the same, because everybody knows which seats are taken.
import * as THREE from 'three/webgpu';
import { upright, type Thing } from '../engine/carry';
import { toThree } from '../engine/coords';
import { reshape } from '../engine/flat';
import type { World } from '../engine/world';
import type { Work } from '../housework/index';

const SEAT = 'chaise#0';
const PILLOWS = ['chaise-pillow-floral', 'chaise-pillow-navy'];
const SPOT = [-3.98, 6.52, 0.812];
const TURNS = [0.35, -0.5]; // the one below first

export class Pillows implements Work {
  private aside = false;
  private piles: THREE.Object3D[] = [];
  constructor(private world: World) {
    const { carry } = world;
    const was = carry.absent;
    carry.absent = t => was(t) || (this.aside && PILLOWS.includes(t.cfg.item));
  }
  tick() {
    const { world } = this;
    const on = world.perch()?.id === SEAT || world.taken(SEAT);
    if (on === this.aside || !world.kept.has('living')) return;
    this.aside = on;
    for (const p of this.piles) p.removeFromParent();
    this.piles = [];
    if (on) {
      let y = SPOT[2];
      for (const [i, item] of PILLOWS.entries()) {
        const t = world.small.cut(item);
        if (!t || !world.carry.athome(t)) continue;
        y = this.lay(t, y, TURNS[i]);
      }
    }
    world.carry.shut();
    reshape();
    world.sky.shadows.touch();
  }
  /** A copy of a pillow, flat on the floor or on the one below it. Returns how high its top is. */
  private lay(t: Thing, y: number, turn: number) {
    const cfg = this.world.cfg.small!.find(q => q.item === t.cfg.item)!;
    const home = new THREE.Matrix4().compose(toThree(cfg.at), upright(cfg), new THREE.Vector3(1, 1, 1)).invert();
    const flat = new THREE.Matrix4()
      .makeRotationFromEuler(new THREE.Euler(-Math.PI / 2, turn, 0, 'YXZ'))
      .multiply(home);
    const g = new THREE.Group();
    g.name = `${t.cfg.item}-aside`;
    t.root.updateMatrixWorld(true);
    t.root.traverse(o => {
      const m = o as THREE.Mesh;
      if (!m.isMesh || !(m.material as THREE.Material).userData?.id) return;
      const c = new THREE.Mesh(m.geometry, m.material);
      c.name = g.name;
      c.userData = { lively: true, material: m.userData.material };
      flat.clone().multiply(m.matrixWorld).decompose(c.position, c.quaternion, c.scale);
      c.castShadow = c.receiveShadow = true;
      g.add(c);
    });
    const b = new THREE.Box3().setFromObject(g, true);
    const mid = b.getCenter(new THREE.Vector3());
    const to = toThree([SPOT[0], SPOT[1], y - 0.012]);
    g.position.set(to.x - mid.x, to.y - b.min.y, to.z - mid.z);
    this.world.scene.add(g);
    this.piles.push(g);
    return g.position.y + b.max.y;
  }
}
