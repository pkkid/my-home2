// The mail: it waits in the box at the end of the driveway, whose door hangs open a little. Somebody carries the stack to any table, counter, or bar and sorts it there (sort.ts). What is worth keeping goes into
// the upper wire basket in the foyer, and the rest into the waste basket under the kitchen sink. Where every piece is, is kept with the chore, see web/server/mail.ts. The stack itself is a thing like any other.
import * as THREE from 'three/webgpu';
import { FINISHED } from '../../server/chores.ts';
import {
  delivery,
  IN,
  JUNK,
  KEEP,
  MANY,
  NEW,
  OOPS,
  OUT,
  PART,
  places,
  seedOf,
  share,
  type Piece,
} from '../../server/mail.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { toHouse3, toThree } from '../engine/coords';
import { reshape } from '../engine/flat';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { eyesOf } from '../engine/stature';
import { carried, show } from '../yard/shapes';
import { Sheet, Stack } from './sheet';
import { Sorting, type Desk } from './sort';

const CHORE = 'mail';
const BOX = 'mailbox-post';
const FLOOR = 1.0078;
const FRONT = 0.586;
const AJAR = 0.52;
const WIDE = 1.42;
const SEEN = 14;
const TELLS = 5; // of the mailbox: its floor, how far its door is from the post, and how far that turns, waiting and in use. Then from how near the mail is painted, and seconds for a remark
/** The upper basket of the organizer in the foyer: its middle, bottom, and what is behind it. The waste basket: its middle, its bottom, and where things lie on top of it. In the axes of the house. */
const RACK = [-1.404, 1.48, 1.2935];
const BIN = [3.811, 5.79, 0.165, 0.395];
const ANYWHERE = 'Any table, counter, or bar will do';
const NO =
  /^(floor|concrete|tile-floor|tile-mosaic|rug|mat|carpet|fabric|cloth|linen|leather|suede|velvet|plush|fleece|knit|vinyl|cooktop|glass|mirror|screen|decking|ground|pavers?|asphalt|stone|granite-hearth|brick|soil|gravel|timber|lumber|roof|shingle|metal|steel|porcelain|lacquer|plastic|paint-(trim|ceiling|wall|deck|car|tractor))\b/;
const STEP = 0.05;
const NEED = [0.6, 0.3];
const EVEN = 0.007; // of what nobody sorts mail on. Then how the top of a table is felt out: every so many meters, how much must be free, and how even
const UP = new THREE.Vector3(0, 1, 0);
const DOWN = new THREE.Vector3(0, -1, 0);
const turned = (x: number, y: number, z: number, order: THREE.EulerOrder = 'YXZ') =>
  new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, order));
const basis = (x: THREE.Vector3, y: THREE.Vector3) =>
  new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, x.clone().cross(y)));
const askew = (k: number) => {
  const v = Math.sin(k * 91.7 + 1.3) * 43758.5;
  return (v - Math.floor(v) - 0.5) * 2;
};
const say = (text: string): Usable => ({ label: () => text, use: () => {}, note: true });

export class Mail implements Work {
  private sheet: Sheet;
  private bundle: Thing | null = null;
  private hand: Stack;
  private post: Stack;
  private rack: Stack;
  private bin: Stack;
  private groups = new Map<Stack, THREE.Group>();
  private wears = new Map<Stack, THREE.Material>();
  private sorting: Sorting;
  private door: THREE.Object3D | null;
  private rest = new THREE.Quaternion();
  private box = new THREE.Vector3();
  private open = 0;
  private wants = false;
  private closes = 0;
  private written = '';
  private remark = '';
  private since = 0;
  private table: { at: THREE.Vector3; yaw: number; desk: Desk | null; t: number } | null = null;
  private wearing = false;
  private dressing = false;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    this.sheet = new Sheet(world);
    this.door = world.objects.get(`${BOX}/door`) ?? null;
    if (this.door) {
      this.door.updateWorldMatrix(true, false);
      this.door.getWorldPosition(this.box).sub(new THREE.Vector3(0, FLOOR - 0.0088, FRONT));
    }
    const home = toHouse3(this.box).toArray();
    const all = (x: number, y: number, z: number) =>
      new THREE.Box3(new THREE.Vector3(-x, -y, -z), new THREE.Vector3(x, y, z));
    this.hand = new Stack(this.sheet, 'mail-stack', all(0.18, 0.06, 0.18));
    this.post = new Stack(this.sheet, 'mail-post', all(0.3, 1.4, 0.8));
    this.rack = new Stack(this.sheet, 'mail-rack', all(0.3, 0.5, 0.3));
    this.bin = new Stack(this.sheet, 'mail-bin', all(0.3, 0.6, 0.3));
    for (const [s, at] of [
      [this.post, this.box],
      [this.rack, toThree(RACK)],
      [this.bin, toThree([BIN[0], BIN[1], 0])],
    ] as [Stack, THREE.Vector3][]) {
      const g = new THREE.Group();
      g.name = s.mesh.name;
      g.position.copy(at);
      g.add(s.mesh);
      g.visible = false;
      world.scene.add(g);
      this.groups.set(s, g);
    }
    this.stack([...Array(MANY).keys()]);
    const g = new THREE.Group();
    g.name = 'mail';
    g.add(this.hand.mesh);
    this.bundle = carried(
      world,
      {
        item: 'mail-bundle',
        kind: 'mail',
        say: 'mail',
        room: 'front',
        at: [home[0], home[1] - 0.35, home[2] + FLOOR],
        turn: 0,
        height: 0.02,
        grip: [0.11, 0, 0.004],
      },
      [g],
    );
    if (this.door) {
      this.rest.copy(this.door.quaternion);
      this.door.traverse(o => {
        o.userData.lively = true;
      });
    }
    this.sorting = new Sorting(world, this.sheet, (i, side) => {
      this.set([[i, side < 0 ? NEW : side ? JUNK : KEEP]]);
    });
    world.offers.unshift((o, p) => this.offer(o, p));
    world.carry.hints.set('mail', () => (world.carry.busy || this.sorting.busy ? '' : this.hint));
    world.putting.absorbed.push(() => this.sorting.busy);
  }

  private get state() {
    return this.chores.tour ? null : this.chores.state(CHORE);
  }
  private get at() {
    const s = this.state;
    return s ? places(s) : [];
  }
  private known: Piece[] = [];
  private seed = -1;
  private get pieces() {
    const s = this.state;
    const seed = s ? seedOf(s) : -1;
    if (seed !== this.seed) {
      this.seed = seed;
      this.known = seed < 0 ? [] : delivery(seed);
    }
    return this.known;
  }
  /** The pieces that are still in the stack. */
  private get left() {
    const { state: s, at } = this;
    return !s || s[1] === FINISHED ? [] : at.flatMap((v, i) => (v < IN ? [i] : []));
  }
  private some(what: number) {
    return this.at.flatMap((v, i) => (v === what ? [i] : []));
  }
  /** Says where pieces are now. With the last one the chore is done. */
  private set(now: [number, number][]) {
    const s = this.state;
    if (!s || s[1] === FINISHED) return;
    const was = places(s);
    const at = [...was];
    for (const [i, v] of now) at[i] = v;
    const all = share(at);
    this.chores.work(
      CHORE,
      all >= 1 ? 1 - s[0] : Math.max(-s[0], all - share(was)),
      now.map(([i, v]) => [i, v * PART]),
    );
  }

  // ---------------------------------------------- how it lies there

  /** The stack in the hand: the largest pieces below, each a little askew. */
  private stack(all: number[]) {
    const order = [...all].sort((a, b) => this.area(b) - this.area(a));
    let y = 0;
    for (let i = 0; i < MANY; i++) if (!all.includes(i)) this.hand.put(i, null);
    order.forEach((i, k) => {
      this.hand.put(i, {
        at: new THREE.Vector3(askew(i + k) * 0.007, y, askew(i * 3 + k) * 0.007),
        turn: turned(0, askew(i + 4) * 0.09, 0),
      });
      y += this.sheet.size(i)[2] + 0.0006;
    });
  }
  private area(i: number) {
    const [w, h] = this.sheet.size(i);
    return w * h;
  }
  /** In the mailbox: some lie flat, and the others lean forward, so that they look out over the door. */
  private inBox(all: number[]) {
    let y = FLOOR;
    const order = [...all].sort((a, b) => this.area(b) - this.area(a));
    order.forEach((i, k) => {
      const [w, h, t] = this.sheet.size(i);
      const wide = Math.min(w, h) > 0.19;
      const long = wide ? h : w;
      const up = k < 2 ? 0 : 0.36 + 0.055 * (k - 2);
      const out = k < 2 ? -0.05 : 0.03 + 0.012 * askew(i + 2);
      const z = FRONT + out - (Math.cos(up) * long) / 2;
      this.post.put(
        i,
        {
          at: new THREE.Vector3(askew(i) * (wide ? 0.001 : 0.022), y + (Math.sin(up) * long) / 2, z),
          turn: turned(-up, 0, 0).multiply(turned(0, wide ? 0 : Math.PI / 2 + askew(i + 7) * 0.05, 0)),
        },
        wide ? 0.188 / w : 1,
      );
      y += t + 0.001;
    });
  }
  /** Upright in the wire basket, facing the room, the highest at the wall. */
  private inRack(all: number[]) {
    const order = [...all].sort((a, b) => this.sheet.size(b)[1] - this.sheet.size(a)[1]);
    let z = 0;
    order.forEach((i, k) => {
      const [w, h, t] = this.sheet.size(i);
      const lean = 0.05;
      const y = new THREE.Vector3(0, Math.sin(lean), -Math.cos(lean));
      this.rack.put(i, {
        at: new THREE.Vector3(askew(i) * Math.max(0, 0.145 - w / 2), h / 2, -z),
        turn: basis(new THREE.Vector3(-1, 0, 0), y),
      });
      z += t + 0.0035 + 0.001 * k;
    });
  }
  /** Junk stands in the waste basket on its long side. What does not belong there lies on top. */
  private inBin(junk: number[], wrong: number[]) {
    const n = junk.length;
    junk.forEach((i, k) => {
      const [w, h] = this.sheet.size(i);
      const tall = h > w;
      const up = (tall ? w : h) / 2;
      const lean = 0.1 + 0.12 * askew(i + 6);
      const side = -0.056 + (n > 1 ? k / (n - 1) : 0.4) * 0.1;
      const normal = new THREE.Vector3(Math.cos(lean), Math.sin(lean), 0);
      const along = new THREE.Vector3(0, 0, -1);
      const high = new THREE.Vector3(-Math.sin(lean), Math.cos(lean), 0);
      this.bin.put(i, {
        at: new THREE.Vector3(side - Math.sin(lean) * up, BIN[2] + Math.cos(lean) * up, askew(i + 3) * 0.006),
        turn: tall ? basis(high.clone().negate(), normal) : basis(along, normal),
      });
    });
    wrong.forEach((i, k) =>
      this.bin.put(i, {
        at: new THREE.Vector3(0.006 * askew(i), BIN[3] + 0.012 * k, 0.004 * askew(i + 1)),
        turn: turned(0.16 + 0.05 * k, Math.PI / 2 + 0.12 * askew(i + 2), 0.12, 'YXZ'),
      }),
    );
  }
  /** Draws all of them where they are now. */
  private write() {
    const s = this.state;
    const { world } = this;
    const home = !!this.bundle && world.carry.athome(this.bundle);
    const { left, at } = this;
    const now = `${seedOf(s ?? [])}/${at.join('')}/${home}/${left.length}/${this.sheet.ready(seedOf(s ?? []))}/${s?.[1] ?? ''}`;
    if (now === this.written) return;
    this.written = now;
    const ready = !!s && this.sheet.ready(seedOf(s));
    const clear = (k: Stack) => {
      for (let i = 0; i < MANY; i++) k.put(i, null);
    };
    for (const k of [this.post, this.rack, this.bin]) clear(k);
    if (!ready) return;
    const kept = this.some(IN);
    const junk = this.some(OUT);
    const wrong = this.some(OOPS);
    if (left.length) this.stack(left);
    if (home) this.inBox(left);
    this.inRack(kept);
    this.inBin(junk, wrong);
    for (const [k, on] of [
      [this.post, home && !!left.length],
      [this.rack, !!kept.length],
      [this.bin, !!junk.length || !!wrong.length],
    ] as [Stack, boolean][]) {
      show(world, this.groups.get(k)!, on);
      k.touch();
    }
    this.hand.touch();
    world.sky.shadows.touch();
  }
  /** The picture, once it is there, on all of them. */
  private async wear() {
    if (this.wearing || !this.bundle || !this.sheet.painted) return;
    this.wearing = true;
    const { world } = this;
    for (const [k, room] of [
      [this.post, world.plan.outside],
      [this.rack, world.plan.roomOf('foyer')],
      [this.bin, world.plan.roomOf('kitchen')],
    ] as const)
      k.mesh.material = await this.sheet.wear(room, k.mesh.name);
    reshape();
    this.written = '';
  }

  // ---------------------------------------------- what there is to do

  private get hint() {
    return this.some(NEW).length
      ? `Sort the mail first. ${ANYWHERE}`
      : this.some(KEEP).length
        ? 'The good mail goes into the wire basket in the foyer'
        : this.some(JUNK).length
          ? 'Junk goes into the waste basket under the kitchen sink'
          : '';
  }
  private tell(text: string) {
    this.remark = text;
    this.since = performance.now();
  }
  private get talks() {
    return this.remark && performance.now() - this.since < TELLS * 1000 ? say(this.remark) : null;
  }

  private offer(o: THREE.Object3D | null, p: THREE.Vector3): Usable | null {
    const { world, bundle } = this;
    const { carry } = world;
    if (!o || !bundle || carry.busy || this.sorting.busy) return null;
    const x = p.x;
    const y = -p.z;
    const z = p.y;
    const mine = carry.held === bundle;
    if (Math.abs(x - BIN[0]) < 0.15 && Math.abs(y - BIN[1]) < 0.2 && z > 0.09 && z < 0.6) return this.atBin(mine);
    if (Math.abs(x - RACK[0]) < 0.22 && y > 1.44 && y < 1.66 && z > 0.96 && z < 1.5) return this.atRack(mine);
    for (let q: THREE.Object3D | null = o; q; q = q.parent)
      if (q === this.door || q === world.objects.get(`${BOX}/box`) || q === world.objects.get(`${BOX}/post`))
        return this.atBox(mine, p);
    if (!mine || !this.left.length || (world.seated() && !world.perch())) return null;
    const desk = this.free(o, p);
    if (!desk) return null;
    const fresh = this.some(NEW).length;
    return {
      label: () => (fresh ? 'Sort the mail here' : 'Go through the mail again'),
      reach: 2.1,
      use: () => {
        if (!fresh) this.set(this.left.map(i => [i, NEW]));
        void this.sorting.open(desk, this.at);
      },
    };
  }
  private atBox(mine: boolean, p: THREE.Vector3): Usable | null {
    if (p.y - this.box.y < 0.9 || !this.state) return null;
    if (this.wants) return say('One moment');
    if (mine)
      return {
        label: () => 'Put the mail back',
        reach: 2.2,
        use: () => {
          this.closes = 1.2;
          this.world.carry.put(null);
        },
      };
    const { carry } = this.world;
    if (this.left.length && carry.athome(this.bundle!))
      return {
        label: () => 'Get the mail',
        reach: 2.2,
        use: () => {
          this.wants = true;
          this.world.sounds.play('creak', this.box.clone().setY(this.box.y + 1.1), 1.7, 0.5);
        },
      };
    return this.open > 0.6
      ? say('Empty. Peace and quiet')
      : {
          label: () => 'Look into the mailbox',
          reach: 2.2,
          use: () => {
            this.closes = 3;
            this.world.sounds.play('creak', this.box.clone().setY(this.box.y + 1.1), 1.7, 0.5);
          },
        };
  }
  private atRack(mine: boolean): Usable | null {
    const { talks } = this;
    if (!mine) return talks;
    const good = this.some(KEEP);
    if (!good.length)
      return (
        talks ??
        (this.some(NEW).length
          ? say(`Sort the mail first. ${ANYWHERE}`)
          : say('Only junk left. That goes under the kitchen sink'))
      );
    return (
      talks ?? {
        label: () => `Put the good mail into the basket`,
        reach: 2.2,
        use: () => {
          const wrong = good.filter(i => this.pieces[i]?.junk);
          this.set(good.map(i => [i, wrong.includes(i) ? JUNK : IN]));
          if (wrong.length) this.tell(this.pieces[wrong[0]].wrong);
          if (wrong.length < good.length) this.world.sounds.play('rug', toThree(RACK), 1.7, 0.7);
          this.settle();
        },
      }
    );
  }
  private atBin(mine: boolean): Usable | null {
    const { talks, world } = this;
    const junk = mine ? this.some(JUNK) : [];
    const wrong = this.some(OOPS);
    const free = mine || !world.carry.held;
    if (talks) return talks;
    if (junk.length)
      return {
        label: () => 'Throw the junk away',
        reach: 2.4,
        use: () => {
          const oops = junk.filter(i => !this.pieces[i]?.junk);
          this.set(junk.map(i => [i, oops.includes(i) ? OOPS : OUT]));
          if (oops.length) this.tell(this.pieces[oops[0]].wrong);
          this.world.sounds.play('rug', toThree(BIN), 1.3, 0.8);
          this.settle();
        },
      };
    if (wrong.length && free) {
      const i = wrong.at(-1)!;
      return {
        label: () => `Fish out the ${this.pieces[i]?.say ?? 'letter'}`,
        reach: 2.4,
        use: () => {
          this.set([[i, KEEP]]);
          this.world.sounds.play('rug', toThree(BIN), 1.8, 0.7);
          if (!mine && world.carry.athome(this.bundle!)) this.take(toThree([BIN[0], BIN[1], BIN[3]]));
        },
      };
    }
    return mine
      ? this.some(NEW).length
        ? say(`Sort the mail first. ${ANYWHERE}`)
        : this.some(KEEP).length
          ? say('That is the good mail. It goes into the wire basket in the foyer')
          : null
      : null;
  }
  private take(from: THREE.Vector3) {
    const { carry } = this.world;
    const t = this.bundle!;
    this.written = '';
    this.stack(this.left);
    this.hand.touch();
    t.root.position.copy(t.root.parent!.worldToLocal(from.clone()));
    t.root.updateMatrixWorld(true);
    carry.take(t);
    t.state = 1;
    carry.look(t);
    this.write();
  }
  /** Nothing is left in the hand. */
  private settle() {
    const { carry } = this.world;
    if (this.bundle && carry.held === this.bundle && !this.left.length) carry.put(null);
    this.write();
  }

  /** Where on the table there is room for two piles, close to where the visitor looks. */
  private free(o: THREE.Object3D, p: THREE.Vector3): Desk | null {
    const { world } = this;
    const eye = world.eyes.position;
    const low = eye.y - eyesOf(world.who);
    const high = p.y - low;
    if (high < 0.36 || high > 1.2) return null;
    const t = this.table;
    const now = performance.now();
    const first = (Math.round(Math.atan2(eye.x - p.x, eye.z - p.z) / (Math.PI / 2)) * Math.PI) / 2;
    if (t && (now - t.t < 150 || (now - t.t < 2500 && t.at.distanceTo(p) < 0.04 && t.yaw === first)))
      return t.desk && t.at.distanceTo(p) < 0.25 ? t.desk : null;
    const keep = (desk: Desk | null) => {
      this.table = { at: p.clone(), yaw: first, desk, t: now };
      return desk;
    };
    if (NO.test(o.userData.material ?? ((o as THREE.Mesh).material as THREE.Material | undefined)?.name ?? ''))
      return keep(null);
    // From the visitor's side, and if there is no room that way, from the others
    for (const more of [0, 1, -1, 2]) {
      const way = first + (more * Math.PI) / 2;
      const spot = this.fits(p, way);
      if (spot) return keep({ at: spot, yaw: way });
    }
    return keep(null);
  }
  private fits(p: THREE.Vector3, way: number): THREE.Vector3 | null {
    const { world } = this;
    const nx = 21;
    const nz = 15;
    const x = new THREE.Vector3(1, 0, 0).applyAxisAngle(UP, way);
    const z = new THREE.Vector3(0, 0, 1).applyAxisAngle(UP, way);
    const at = (i: number, k: number) =>
      p
        .clone()
        .addScaledVector(x, (i - (nx - 1) / 2) * STEP)
        .addScaledVector(z, (k - (nz - 1) / 2) * STEP);
    const near = world.picker.near(
      new THREE.Box3()
        .setFromPoints([at(0, 0), at(nx - 1, nz - 1), at(0, nz - 1), at(nx - 1, 0)])
        .expandByVector(new THREE.Vector3(0.02, 0.45, 0.02)),
    );
    const ok: boolean[] = [];
    const from = new THREE.Vector3();
    for (let k = 0; k < nz; k++)
      for (let i = 0; i < nx; i++) {
        from.copy(at(i, k)).setY(p.y + 0.42);
        const h = near.aim(from, DOWN, 0.5);
        ok.push(!!h && Math.abs(h.point.y - p.y) < EVEN);
      }
    const w = Math.round(NEED[0] / STEP) + 1;
    const d = Math.round(NEED[1] / STEP) + 1;
    let best = Infinity;
    let spot: THREE.Vector3 | null = null;
    for (let k = 0; k + d <= nz; k++)
      for (let i = 0; i + w <= nx; i++) {
        const c = at(i + (w - 1) / 2, k + (d - 1) / 2);
        const far = c.distanceTo(p);
        if (far >= best) continue;
        let good = true;
        for (let b = k; good && b < k + d; b++)
          for (let a = i; a < i + w; a++)
            if (!ok[b * nx + a]) {
              good = false;
              break;
            }
        if (good) {
          best = far;
          spot = c.setY(p.y);
        }
      }
    return spot;
  }

  tick(dt: number, eye: { x: number; y: number; z: number }) {
    const { world, bundle, box } = this;
    const s = this.state;
    if (!bundle) return;
    const { carry } = world;
    const home = carry.athome(bundle);
    const waits = home && this.left.length > 0;
    if (
      s &&
      !this.sheet.ready(seedOf(s)) &&
      !this.sorting.busy &&
      (!home ||
        at(eye, box) < SEEN ||
        (at(eye, toThree(RACK)) < SEEN * 0.7 && this.some(IN).length) ||
        (at(eye, toThree(BIN)) < SEEN * 0.7 && this.some(OUT).length + this.some(OOPS).length))
    )
      void this.sheet.paint(seedOf(s), delivery(seedOf(s))).then(() => this.wear());
    const own = this.wears.get(this.hand);
    if (!own && !this.dressing && bundle.light && this.sheet.ready(seedOf(s ?? []))) {
      this.dressing = true;
      void this.sheet.wear(bundle.light as any, 'mail-hand').then(m => this.wears.set(this.hand, m));
    }
    if (own && this.hand.mesh.material !== own) {
      this.hand.mesh.material = own;
      reshape();
    }
    this.write();
    if (
      (carry.held === bundle && !this.left.length) ||
      (!home && bundle.holder < 0 && carry.held !== bundle && !this.left.length)
    ) {
      if (carry.held === bundle) carry.put(null);
      else carry.home(bundle);
    }
    if (this.closes > 0) this.closes -= dt;
    const to = this.wants || this.closes > 0 ? 1 : waits ? AJAR / WIDE : 0;
    if (Math.abs(this.open - to) > 1e-3) {
      const was = this.open;
      this.open = to > was ? Math.min(to, was + dt * 1.9) : Math.max(to, was - dt * 1.7);
      if (this.open === 0) world.sounds.play('clink', box.clone().setY(box.y + 1.1), 0.7, 0.6);
      if (this.door) {
        this.door.quaternion.copy(this.rest).multiply(turned(this.open * WIDE, 0, 0));
        this.door.updateMatrixWorld(true);
        world.sky.shadows.touch();
      }
    }
    if (this.wants && this.open > 0.97) {
      this.wants = false;
      this.closes = 0.9;
      if (home && this.left.length) this.take(box.clone().add(new THREE.Vector3(0, FLOOR + 0.05, FRONT)));
    }
    this.sorting.tick(dt);
  }
}
const at = (a: { x: number; y: number; z: number }, b: THREE.Vector3) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
