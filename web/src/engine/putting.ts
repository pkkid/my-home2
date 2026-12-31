// Where what is in the hand may go: the spot under the outline, its own place, and how things come back that landed out of reach.
import { Landing, Outline, type Spot as Landed, type Search, finish } from './landing';
import * as THREE from 'three/webgpu';
import { type Thing, upright } from './carry';
import { eyesOf } from './stature';
import { TOOLS } from '../../server/left';
import { toThree } from './coords';
import { type Spot } from './sight';
import { reshape } from './flat';
import { type World } from './world';
import { GROUND, within } from './plan';

/** Nobody puts a drink down on these, inside or out. */
const DOWNWARD = new THREE.Vector3(0, -1, 0);
const ROOFED = /^(roof|shingle|gutter)/;
/** How far an arm and a small step reach, in meters. */
const HANDY = 1.95;
/** How many milliseconds of a frame looking for a free place may take. */
const SLICE = 1.2;
const Y = new THREE.Vector3(0, 1, 0);
/** Whether something is a part of this. */
function beneath(o: THREE.Object3D | null, top: THREE.Object3D | null) {
  for (; o && top; o = o.parent) if (o === top) return true;
  return false;
}

export class Putting {
  constructor(readonly world: World) {}
  // ------------------------------------------------ putting things down

  landing!: Landing;
  readonly outline = new Outline();
  private lands: {
    eye: THREE.Vector3;
    way: THREE.Vector3;
    thing: Thing | null;
    at: number;
    spot: Landed | null;
    cup: boolean;
    /** still looking, and for what */
    search: Search | null;
    goal: Thing | null;
    /** no answer yet since it was picked up */
    first: boolean;
    /** where the visitor stood and looked for the answer that shows now */
    from: THREE.Vector3;
    to: THREE.Vector3;
  } = {
    eye: new THREE.Vector3(),
    way: new THREE.Vector3(),
    thing: null,
    at: -99,
    spot: null,
    cup: false,
    search: null,
    goal: null,
    first: false,
    from: new THREE.Vector3(),
    to: new THREE.Vector3(),
  };
  /** The rooms of what the visitor holds: always the one they are in. */
  hand = ['outside'];

  /** What holds the things at a place, so that they are shown and hidden with the room. */
  holder(p: THREE.Vector3) {
    return (
      this.world.chunks.get(
        this.world.cfg.zones[this.world.plan.zoneAt(p) || this.world.plan.outside.name]?.chunk ?? '',
      )?.group ?? null
    );
  }

  /** Whether things can lie on this: everything that stands still, but no roof and no flower bed. */
  bears(o: THREE.Object3D, p: THREE.Vector3) {
    const id = ((o as THREE.Mesh).material as THREE.Material).userData?.id ?? '';
    return (
      !/^(roof|shingle|leaf-|soil|wood-chips)/.test(id) &&
      !this.swallowed(p) &&
      !(this.world.plan.floor(id, p) && this.passage(p))
    );
  }

  /** Inside the boiler, where a tool would be gone as soon as somebody closes the cover. */
  private swallowed(p: THREE.Vector3) {
    const c = this.world.boiler?.cfg as { at: number[]; size: number[] } | undefined;
    return (
      !!c &&
      Math.abs(p.x - c.at[0]) < c.size[0] / 2 &&
      Math.abs(-p.z - c.at[1]) < c.size[1] / 2 &&
      p.y > c.at[2] + 0.03 &&
      p.y < c.at[2] + 0.85
    );
  }

  /** Whether a spot on the floor is in a doorway or beside a step, where nothing may lie. */
  passage(p: THREE.Vector3) {
    const now = performance.now();
    if (now - this.known.since > 3000) {
      this.known.since = now;
      this.known.at.clear();
    }
    const key = `${Math.round(p.x * 25)} ${Math.round(p.y * 50)} ${Math.round(p.z * 25)}`;
    let is = this.known.at.get(key);
    if (is === undefined) this.known.at.set(key, (is = this.passes(p)));
    return is;
  }
  /** What was found out in the last seconds, in squares of 4 cm. */
  private known = {
    since: 0,
    at: new Map<string, boolean>(),
  };

  private passes(p: THREE.Vector3) {
    for (const g of this.world.cfg.gaps ?? [])
      if (g.door || this.world.openings.some(o => o.name === g.id)) {
        const x = g.corners.map(c => c[0]);
        const y = g.corners.map(c => c[1]);
        const low = Math.min(...g.corners.map(c => c[2]));
        if (Math.abs(low - p.y) > 0.4) continue;
        if (
          Math.hypot(
            Math.max(Math.min(...x) - p.x, 0, p.x - Math.max(...x)),
            Math.max(Math.min(...y) + p.z, 0, -p.z - Math.max(...y)),
          ) < 0.55
        )
          return true;
      }
    return [
      [0.4, 0],
      [-0.4, 0],
      [0, 0.4],
      [0, -0.4],
    ].some(([x, z]) => {
      const s = this.world.picker.aim(
        new THREE.Ray(new THREE.Vector3(p.x + x, p.y + 0.24, p.z + z), new THREE.Vector3(0, -1, 0)),
        1.5,
      );
      return (
        !!s &&
        (s.point.y < p.y - 0.1 ||
          (s.point.y > p.y + 0.1 &&
            GROUND.test(((s.object as THREE.Mesh).material as THREE.Material).userData?.id ?? '')))
      );
    });
  }

  /** The place of the thing in the hand, if it is close by, in sight, and free. */
  private homely(t: Thing, eye: THREE.Vector3): Landed | null {
    const { home, foot } = t;
    const at = home.parent.localToWorld(home.at.clone());
    const mid = new THREE.Vector3(at.x, at.y + foot.low, at.z);
    if (at.distanceTo(eye) > 2.6 || Math.hypot(at.x - eye.x, at.z - eye.z) > 2) return null;
    if (
      this.world.carry.things.some(
        o =>
          o !== t &&
          !home.parent.children.includes(o.root) &&
          o.root.getWorldPosition(new THREE.Vector3()).distanceTo(at) < 0.03,
      ) ||
      !this.landing.shows(eye, mid, foot, 2.6)
    )
      return null;
    return { point: at, yaw: new THREE.Euler().setFromQuaternion(home.turn, 'YXZ').y, home: true };
  }

  /** A free spot on the floor or a surface close to the visitor, first where they look. */
  private nearby(t: Thing, eye: THREE.Vector3, yaw: number, ways: number[]) {
    return finish(this.close(t, eye, yaw, ways));
  }

  private *close(t: Thing, eye: THREE.Vector3, yaw: number, ways: number[]): Search {
    const s = this.world.picker.aim(new THREE.Ray(eye, new THREE.Vector3(0, -1, 0)), 3.5);
    const low = s ? s.point.y : eye.y - eyesOf(this.world.who);
    for (const by of ways)
      for (const far of [0.75, 1.15]) {
        const to = new THREE.Vector3(eye.x - Math.sin(yaw + by) * far, low, eye.z - Math.cos(yaw + by) * far)
          .sub(eye)
          .normalize();
        const spot = yield* this.landing.search(new THREE.Ray(eye, to), yaw, t.lies ?? t.foot, 2.6);
        if (spot) return spot;
      }
    return null;
  }

  /** Lays the thing in the hand down close by, because its holder needs both hands: at home if that is near, or else wherever there is room. */
  aside() {
    const { held } = this.world.carry;
    if (!held) return;
    const eye = this.world.camera.getWorldPosition(new THREE.Vector3());
    const way = this.world.camera.getWorldDirection(new THREE.Vector3());
    const yaw = Math.atan2(-way.x, -way.z);
    const { kind } = held;
    const spot =
      kind.prop || kind.resets || this.homely(held, eye)
        ? null
        : this.nearby(held, eye, yaw, [0, 0.8, -0.8, 1.6, -1.6, 2.4, -2.4, Math.PI]);
    const parent = spot && this.holder(spot.point);
    this.world.carry.put(spot && parent ? { ...spot, parent } : null);
    this.outline.show(null);
    this.lands.thing = this.lands.search = null;
  }

  /** Where the thing in the hand would land if the visitor put it down now, or null where there is no room. The outline shows it.
   *  gently: only for the outline, a little in every frame. The answer then comes some frames later, and until then the last one stands. */
  land(ray: THREE.Ray, yaw: number, gently = false) {
    const {
      carry: { held },
      mower,
    } = this.world;
    const { lands: l } = this;
    if (!held || !ray.direction.lengthSq()) {
      this.outline.show(null);
      l.thing = l.search = null;
      return null;
    }
    const busy = this.absorbed.some(f => f());
    if ((l.cup = !!mower?.riding && /^(drink|glass)$/.test(held.cfg.kind))) {
      this.outline.show(null);
      l.thing = l.search = null;
      return (l.spot = { point: mower!.cup, yaw: 0 });
    }
    if (
      l.thing === held &&
      !l.search &&
      this.world.view.drawn - l.at < 20 &&
      l.eye.distanceToSquared(ray.origin) < 1e-6 &&
      l.way.distanceToSquared(ray.direction) < 1e-7
    ) {
      if (busy) this.outline.show(null);
      return l.spot;
    }
    if (gently && l.search && l.goal !== held) l.search = null;
    if (!gently || !l.search) {
      this.landing.wary = TOOLS.test(`thing:${held.cfg.item}`);
      l.search = this.landings(held, ray.clone(), yaw);
      l.goal = held;
      l.eye.copy(ray.origin);
      l.way.copy(ray.direction);
      if (l.thing !== held) {
        l.spot = null;
        l.thing = held;
        l.first = true;
        this.outline.show(null);
      }
    }
    for (const end = performance.now() + SLICE; ; ) {
      const q = l.search.next();
      if (q.done) {
        l.search = null;
        l.first = false;
        l.at = this.world.view.drawn;
        l.from.copy(l.eye);
        l.to.copy(l.way);
        l.spot = q.value;
        this.outline.show(busy ? null : l.spot, l.spot?.home ? held.foot : (held.lies ?? held.foot));
        break;
      }
      if (gently && performance.now() > end) break;
    }
    return l.spot;
  }

  /** Still looking for the first time since something was taken. */
  get looking() {
    return this.lands.first && !!this.lands.search;
  }

  private *landings(held: Thing, ray: THREE.Ray, yaw: number): Search {
    const reach = HANDY + (this.world.seated() ? 0.25 : 0);
    const lies = held.lies ?? held.foot;
    let spot = yield* this.landing.search(ray, yaw, lies, reach);
    // Close to where it came from, it goes back there exactly, unless the visitor points somewhere else.
    const home = this.homely(held, ray.origin);
    const aims = spot?.point ?? this.world.picker.aim(ray, reach)?.point;
    if (home && (!spot || aims!.distanceTo(home.point) < 0.5)) spot = home;
    return (
      spot ??
      (yield* this.landing.search(ray, yaw, lies, 2.7)) ??
      (yield* this.close(held, ray.origin, yaw, [0, 0.45, -0.45]))
    );
  }

  /** Whether what is in the hand would go into the cup holder. */
  get cupped() {
    return this.lands.cup;
  }

  /** Puts down what the visitor holds: at home if that is close by, or else where the outline is. Without any room it stays in the hand. */
  drop(ray: THREE.Ray, yaw: number) {
    // What the outline shows is what happens, even if the visitor moved a little since.
    const { mower } = this.world;
    const { lands } = this;
    const shown =
      lands.spot &&
      !lands.cup &&
      !mower?.riding &&
      lands.thing === this.world.carry.held &&
      this.world.view.drawn - lands.at < 20 &&
      lands.from.distanceTo(ray.origin) < 0.25 &&
      lands.to.angleTo(ray.direction) < 0.12;
    const spot = shown ? lands.spot : this.land(ray, yaw);
    if (!spot && this.world.carry.held) return;
    const parent = spot && (lands.cup ? mower!.root : this.holder(spot.point));
    this.world.carry.put(spot && parent && !spot.home ? { ...spot, parent, rides: lands.cup } : null);
    this.outline.show(null);
    lands.thing = lands.search = null;
  }
  /** While the visitor cooks or a hand works by itself, no outline shows where the thing in it would go. Q works all the same. */
  readonly absorbed: (() => boolean)[] = [() => this.world.cook.absorbed, () => !!this.world.carry.pose];
  /** Whether a visitor could stand here, and how high the floor is. Set by the page. */
  stands: (p: THREE.Vector3) => number | null = p => p.y;
  /** What was thrown last, until it is known whether anybody can get to it. */
  stray: {
    t: Thing;
    search: Search;
  } | null = null;
  /** Until when it says that something came back. */
  private returned = 0;

  get back() {
    return performance.now() < this.returned;
  }

  /** Looks a little in every frame whether what was thrown can be taken again, and brings it back if not. */
  fetches() {
    const { stray } = this;
    const { carry } = this.world;
    if (!stray) return;
    const { t, search } = stray;
    if (t === carry.held || t.holder >= 0) {
      this.stray = null;
      return;
    }
    const { skip } = this.world.picker;
    const had = skip.has(t.root);
    skip.add(t.root);
    for (const end = performance.now() + SLICE; ; ) {
      const q = search.next();
      if (q.done) {
        this.stray = null;
        const parent = q.value && this.holder(q.value.point);
        if (parent) {
          carry.move(t, { ...q.value!, parent });
          this.returned = performance.now() + 5000;
        }
        break;
      }
      if (performance.now() > end) break;
    }
    if (!had) skip.delete(t.root);
  }

  /** A place close to whoever threw it, or null if it can stay where it is. On a roof, in the woods, and inside of furniture nobody could take it. */
  *retrieve(t: Thing, lost: boolean): Search {
    if (!lost) {
      const f = this.world.carry.resting(t);
      const mid = new THREE.Vector3(t.foot.x, t.foot.low + t.foot.high / 2, t.foot.z).applyMatrix4(t.root.matrixWorld);
      const on = this.world.picker.aim(new THREE.Ray(mid, DOWNWARD), f.high + 0.3);
      const { edge } = this.world.cfg.stops ?? {};
      const high = eyesOf(this.world.who);
      const eye = new THREE.Vector3();
      const fine =
        !!on &&
        !ROOFED.test(((on.object as THREE.Mesh).material as THREE.Material).userData?.id ?? '') &&
        !this.world.openings.some(o => o.parts.some(p => beneath(on.object, p.object))) &&
        !beneath(on.object, this.world.mower?.root ?? null);
      if (fine)
        for (const far of [0.5, 0.85, 1.2, 0.25])
          for (let k = 0; k < 12; k++) {
            yield;
            const x = mid.x + Math.cos((k * Math.PI) / 6) * far;
            const z = mid.z + Math.sin((k * Math.PI) / 6) * far;
            if (edge && !within(edge, x, -z)) continue;
            const s = this.world.picker.aim(new THREE.Ray(eye.set(x, mid.y + 0.35, z), DOWNWARD), 2.6);
            if (!s || ROOFED.test(((s.object as THREE.Mesh).material as THREE.Material).userData?.id ?? '')) continue;
            const y = this.stands(s.point);
            if (
              y !== null &&
              [1, 0.62].some(k =>
                this.landing.shows(
                  eye.set(x, y + high * k, z),
                  new THREE.Vector3(mid.x, mid.y - f.high / 2, mid.z),
                  f,
                  1.7,
                ),
              )
            )
              return null;
          }
    }
    const { eye, yaw } = this.world.carry.threw;
    const spot = yield* this.close(t, eye.clone(), yaw, [0, 0.8, -0.8, 1.6, -1.6, 2.4, -2.4, Math.PI]);
    if (!spot && !lost) this.world.carry.home(t);
    return spot;
  }

  /** The dark patch of a thing that was taken or put down. */
  ground(t: Thing) {
    const { home, root } = t;
    const table =
      root.parent !== this.world.mower?.root &&
      t !== this.world.carry.held &&
      t.holder < 0 &&
      !t.on &&
      root.visible &&
      !root.userData.stowed;
    if (!table) {
      this.world.contacts.move(t.cfg.item, null);
      return;
    }
    root.updateWorldMatrix(true, false);
    home.parent.updateWorldMatrix(true, false);
    const first = t.cfg.built ?? t.cfg;
    const built = new THREE.Matrix4().compose(toThree(first.at), upright(first), new THREE.Vector3(1, 1, 1));
    const now = root.matrixWorld.clone();
    const lain = this.world.carry.resting(t);
    const tipped = lain !== t.foot && lain !== t.lies;
    if (t.put?.[0] === 1 && (t.lies || t.cfg.lean || tipped)) {
      built.compose(
        toThree(first.at),
        new THREE.Quaternion().setFromAxisAngle(Y, THREE.MathUtils.degToRad(first.turn)),
        new THREE.Vector3(1, 1, 1),
      );
      const f = lain;
      now.compose(
        new THREE.Vector3(t.put[1], t.put[2] + f.low, t.put[3]),
        new THREE.Quaternion().setFromAxisAngle(Y, t.put[4]),
        new THREE.Vector3(
          tipped ? f.wide / Math.max(0.02, t.foot.wide) : 1,
          1,
          lain !== t.foot ? f.deep / Math.max(0.02, t.foot.deep) : 1,
        ),
      );
      if (tipped)
        now.multiply(
          new THREE.Matrix4().makeTranslation(
            (f.x * t.foot.wide) / f.wide - t.foot.x,
            0,
            (f.z * t.foot.deep) / f.deep - t.foot.z,
          ),
        );
    }
    if (t.state && t.kind.tossed) {
      const p = new THREE.Vector3(0, t.foot.low + t.foot.high / 2, 0).applyMatrix4(now);
      now.compose(p.setY(p.y - t.foot.wide / 2 - t.foot.low), new THREE.Quaternion(), new THREE.Vector3(1, 1, 1));
    } // a can on its side
    const by = now.clone().multiply(built.invert());
    const level = t.put?.[0] === 1 && lain !== t.foot ? t.put[2] + lain.low : now.elements[13] + t.foot.low;
    const there = root.position.equals(home.at) && root.parent === home.parent;
    const down = new THREE.Vector3(0, -1, 0);
    this.world.picker.skip.add(root);
    const mesh = this.world.contacts.move(
      t.cfg.item,
      by,
      there
        ? undefined
        : (from, way, most) => {
            let far = 0;
            for (let k = 1; k <= 8; k++) {
              const s = this.world.picker.aim(
                new THREE.Ray(
                  from
                    .clone()
                    .addScaledVector(way, (most * k) / 8)
                    .setY(level + 0.05),
                  down,
                ),
                0.1,
              );
              if (!s || Math.abs(s.point.y - level) > 0.006) break;
              far = (most * k) / 8;
            }
            return far;
          },
    );
    this.world.picker.skip.delete(root);
    const zone = this.world.plan.zoneAt(root.getWorldPosition(new THREE.Vector3())) || this.world.plan.outside.name;
    const s = mesh?.userData.spot as Spot | undefined;
    if (mesh && s) {
      if (!s.zones.includes(zone)) s.zones.push(zone);
      mesh.geometry.computeBoundingBox();
      s.box.copy(mesh.geometry.boundingBox!);
      s.size = s.box.getSize(new THREE.Vector3()).length() / 2;
      reshape();
    }
  }
}
