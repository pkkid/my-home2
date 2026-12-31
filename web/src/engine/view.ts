// What is drawn: the rooms and things that can be seen from where the visitor stands, through doors and windows, in mirrors, and by the sun.
import * as THREE from 'three/webgpu';
import { toThree } from './coords';
import { slab, hides, type Spot, Sight, type View } from './sight';
import { Echoes } from './mirrors';
import { type Glance } from './materials';
import { ease } from './openings';
import { type SceneConfig } from './scene';
import { type World, type Chunk } from './world';

const at = new THREE.Vector3();
const SPOTS = [0.5, 0.06, 0.94, 0.28, 0.72];

export class Seen {
  constructor(readonly world: World) {}
  /** What stands in a piece of furniture with doors, by the name of the piece. */
  insides = new Map<string, THREE.Mesh[]>();
  /** Where the visitor is, and the rooms that can be seen from there. */
  zone = '';
  seen = new Set<Chunk>();

  /** What stands in a closed cabinet or fridge is not drawn, unless the door is glass. Closets are rooms: `paint` skips them behind shut doors. Never hide their meshes here, because the floor, the ceiling, and the door belong to the closet, too. */
  hide() {
    for (const [piece, meshes] of this.insides) {
      const doors = this.world.openings.filter(o => o.cfg.id.startsWith(`${piece}/`));
      const shown = !doors.length || doors.some(o => o.t > 0 || o.clear);
      for (const m of meshes) m.visible = shown;
    }
    this.world.carry?.shut(id => {
      const o = this.world.openings.find(o => o.cfg.id === id);
      return !o || o.t > 0 || !!o.clear;
    });
  }

  /** Windows on the front of the house mirror the street, those at the back the yard. */
  private face(p: THREE.Vector3) {
    const { eyes } = this.world.cfg.zones[this.world.plan.outside.name];
    if (!eyes) return;
    const far = eyes.map(e => toThree(e).distanceTo(p));
    const next = far.indexOf(Math.min(...far));
    if (next === this.facing || (this.facing >= 0 && far[this.facing] - far[next] < 1.5)) return;
    this.facing = next;
    this.world.plan.outside.probe.move(toThree(eyes[next]));
    this.world.light.stale.set(this.world.plan.outside.probe, { turns: 2, since: this.world.light.frame - 60 });
  }
  private facing = -1;

  /** Works out which rooms can be seen from a place, and shows only those. */
  look(p: THREE.Vector3, force = false) {
    this.face(p);
    const zone = this.world.plan.zoneAt(p) || this.world.plan.outside.name;
    if (zone === this.zone && !force) return;
    for (const z of [zone, this.zone])
      if (this.world.cfg.zones[z]?.closet)
        for (const c of this.world.chunks.values()) if (c.zones.includes(z)) c.late = true; // the light in closets is worked out for whoever is in there
    this.zone = zone;
    const seen = new Set(
      [...this.world.chunks.values()].filter(c => c.state === 'here' && this.world.loading.rank(c) === 0),
    );
    for (const c of seen)
      if (!this.seen.has(c))
        for (const m of c.mirrored)
          if (!this.world.light.stale.has(m))
            this.world.light.stale.set(m, { turns: 2, since: this.world.light.frame });
    if (seen.size !== this.seen.size || [...seen].some(c => !this.seen.has(c))) this.world.sky?.shadows.touch();
    this.seen = seen;
    this.show(seen);
    this.world.light.brighten();
  }

  show(seen: Set<Chunk>) {
    for (const c of this.world.chunks.values())
      c.group.visible = seen.has(c) || (c.state === 'here' && c.zones.includes(this.world.plan.outside.name));
  }
  yard: { mesh: THREE.Object3D; box: THREE.Box3 }[] = [];
  private walls3: THREE.Box3[] = [];
  from = new THREE.Vector3(1e9, 0, 0);

  /** Skips what stands behind the house, as seen from the yard. The house is a few solid boxes, a little smaller than it really is. */
  cover(eye: THREE.Vector3) {
    if (!this.world.cfg.solid || eye.distanceToSquared(this.from) < 0.04) return;
    this.from.copy(eye);
    if (!this.walls3.length) this.walls3 = this.world.cfg.solid.map(slab);
    const inside = !!this.world.plan.zoneAt(eye) || this.walls3.some(w => w.distanceToPoint(eye) < 0.3);
    const behind = (b: THREE.Box3) => !inside && this.walls3.some(w => hides(w, eye, b));
    for (const { mesh, box } of this.yard) mesh.visible = !behind(box);
    this.world.plants?.cover(behind);
  }
  echoes = new Echoes();
  mirrors: { mesh: THREE.Mesh; out: THREE.Vector3; since: number; idle: number; spot: number }[] = [];

  /** Finds out which mirrors the visitor can really see. Each one draws the whole house again, so the others rest. */
  glances(camera: THREE.PerspectiveCamera, dt: number) {
    const eye = camera.position;
    const v = this.sight && this.eyeOf(camera);
    this.sights.setFromProjectionMatrix(
      this.m4.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse),
      camera.coordinateSystem,
    );
    this.mirrors.forEach((m, i) => {
      m.since += dt;
      m.idle++;
      const { mesh, out } = m;
      const { eyes } = (mesh.material as THREE.Material).userData;
      const s = mesh.userData.spot as Spot | undefined;
      const close = () => {
        eyes.open = m.since < 0.4 || m.idle < 14;
      };
      if ((this.drawn + i) % 3) {
        close();
        return;
      }
      const b = mesh.geometry.boundingBox!;
      const size = b.getSize(new THREE.Vector3());
      const p = new THREE.Vector3();
      const way = new THREE.Vector3();
      let seen = false;
      let tries =
        s && v && v.own === 'outside' && s.size * v.sharp < 26 * this.boxOf(mesh, s).distanceToPoint(eye) ? 99 : 0; // from the yard, a mirror deep in a room is a few pixels
      const wide = Math.abs(out.x) > 0.7 ? 'z' : 'x';
      const front = p.copy(eye);
      mesh.worldToLocal(front);
      const box = s && v ? this.boxOf(mesh, s) : null;
      if (
        front.sub(b.getCenter(way)).dot(out) > 0 &&
        (!box || (this.sights.intersectsBox(box) && s!.zones.some(z => v!.view.sees(z, box))))
      )
        while (!seen && tries++ < 9) {
          // a few spots at a time, a different few every time
          const k = (m.spot = (m.spot + 1) % 25);
          b.getCenter(p);
          p.y = b.min.y + size.y * SPOTS[k % 5];
          p[wide] = b.min[wide] + size[wide] * SPOTS[Math.floor(k / 5)];
          mesh.localToWorld(p);
          way.copy(p).sub(eye);
          const far = way.length();
          const hit = this.world.picker.aim(new THREE.Ray(eye, way.divideScalar(far)), far + 0.05);
          if (!hit || hit.object === mesh || hit.distance > far - 0.03) seen = true;
        }
      if (seen) {
        m.since = m.idle = 0;
        m.spot--;
      }
      close();
    });
  }
  private sights = new THREE.Frustum();
  private m4 = new THREE.Matrix4();
  // ------------------------------------------------ what is worth drawing

  private sight: Sight | null = null;
  private views = new WeakMap<
    THREE.Camera,
    { frame: number; eye: THREE.Vector3; view: View; own: string; sharp: number }
  >();
  private sunny: { key: string; view: View } | null = null;
  drawn = 0;
  spare = 0;
  private warm = new WeakSet<THREE.Material>();
  /** Everything there is, without skipping what cannot be seen. To check the skipping. */
  whole = false;

  locate(mesh: THREE.Mesh, c: Chunk, u: any, doors: string[], pad: number) {
    if (!this.world.cfg.gaps) return;
    const { zones, zone_of } = this.world.cfg;
    const home = (n?: string) =>
      n && (zones[n] ? n : (zone_of?.[n] ?? Object.keys(zones).find(k => zones[k].atlases?.includes(n))));
    const all = new Set<string>();
    for (const n of [u.zone ?? u.atlas, u.between]) {
      const z = home(n);
      if (z) all.add(z);
    }
    if (u.both) all.add('outside');
    if (!all.size) for (const z of c.zones) all.add(home(z)!);
    for (const g of this.world.cfg.gaps)
      if (doors.includes(g.id)) {
        all.add(g.a);
        all.add(g.b);
      }
    mesh.geometry.computeBoundingBox();
    const box = mesh.geometry.boundingBox!.clone().applyMatrix4(mesh.matrixWorld);
    mesh.userData.spot = {
      zones: [...all],
      box,
      size: box.getSize(new THREE.Vector3()).length() / 2,
      pad,
    } satisfies Spot;
  }

  /** Something new in a room that was not built with it. */
  include(zone: string, mesh: THREE.Mesh) {
    const c = this.world.chunks.get(this.world.cfg.zones[zone]?.chunk ?? zone);
    if (c) this.locate(mesh, c, { zone }, [], 0);
  }

  /** Whether the mower stands in the shed, all of it. */
  get shedded() {
    if (!this.world.mower || !this.world.cfg.zones.shed) return false;
    const [lo, hi] = this.world.plan.walls('shed');
    const p = this.world.mower.at;
    return p.x > lo[0] + 0.6 && p.x < hi[0] - 0.6 && -p.z > lo[1] + 0.6 && -p.z < hi[1] - 0.6;
  }

  private boxOf(o: THREE.Mesh, s: Spot) {
    if (s.pad && !o.geometry.boundingBox) o.geometry.computeBoundingBox();
    return s.pad ? s.box.copy(o.geometry.boundingBox!).applyMatrix4(o.matrixWorld).expandByScalar(s.pad) : s.box;
  }

  /** The six cameras of a reflection probe look with a field of view of -90 degrees, so the sign means nothing. */
  private eyeOf(camera: THREE.Camera) {
    let v = this.views.get(camera);
    const eye = at.setFromMatrixPosition(camera.matrixWorld);
    if (v && v.frame === this.drawn && v.eye.equals(eye)) return v;
    const mirror: Glance | undefined = camera.userData.mirror;
    const zone = mirror ? mirror.zone! : this.world.plan.zoneAt(eye) || 'outside';
    const own = zone;
    const view = this.sight!.view(eye.clone(), own, mirror?.ring);
    const high = this.world.renderer.getRenderTarget()?.height ?? this.world.renderer.domElement.height;
    v = {
      frame: this.drawn,
      eye: eye.clone(),
      view,
      own,
      sharp: (Math.abs(camera.projectionMatrix.elements[5]) * high) / 2,
    };
    this.views.set(camera, v);
    return v;
  }
  /** Draws a thing only if it can be seen: through the doorways and windows between, and larger than a speck. */
  private paint = (o: THREE.Object3D, scene: THREE.Scene, camera: THREE.Camera, ...rest: any[]) => {
    const s: Spot | undefined = o.userData.spot;
    if (s && !this.whole && !(camera as any).isOrthographicCamera) {
      const v = this.eyeOf(camera);
      const box = this.boxOf(o as THREE.Mesh, s);
      const far = Math.max(0.1, box.distanceToPoint(v.eye));
      const speck = camera.userData.mirror
        ? 1.5
        : s.zones.includes(v.own)
          ? 0.6
          : v.own === 'outside'
            ? this.dusk
            : 1.2;
      if (s.size * v.sharp < speck * far || !s.zones.some(z => v.view.sees(z, box))) {
        if (
          camera !== this.world.camera ||
          this.spare <= 0 ||
          this.warm.has((o as THREE.Mesh).material as THREE.Material)
        )
          return;
        this.spare--;
      } // a new material is drawn once unseen, so that the first look into a room does not stutter
      if (camera === this.world.camera) this.warm.add((o as THREE.Mesh).material as THREE.Material);
    }
    this.plain(o, scene, camera, ...rest);
  };

  /** How large things in rooms have to be to be drawn for somebody in the yard, in pixels. By day the glass is bright and the rooms behind it are dark. */
  private get dusk() {
    return THREE.MathUtils.lerp(
      ...([this.world.day.time.from, this.world.day.time.to].map(n => (this.world.cfg.times[n].stars ? 4 : 7)) as [
        number,
        number,
      ]),
      ease(this.world.day.time.k),
    );
  }
  private plain: (...all: any[]) => void = () => {};
  /** Whether sunlight can fall on a thing. */
  private sunlit = (o: THREE.Object3D) => {
    const s: Spot | undefined = o.userData.spot;
    if (!s || s.wall || this.whole || !this.sunny || s.zones.includes('outside')) return true; // the walls of a room that shows also stop the sun behind them, which may shine through the window of a room that does not show
    const b = this.boxOf(o as THREE.Mesh, s);
    return s.zones.some(z => this.sunny!.view.sees(z, b));
  };

  watch(cfg: SceneConfig) {
    if (!cfg.gaps) return;
    const shut = (d: string) => this.world.plan.gap(d) > 0;
    this.sight = new Sight(cfg.gaps, shut, (cfg.slabs ?? []).map(slab));
    const r = this.world.renderer as any;
    this.plain = r.renderObject.bind(r);
    r.renderObject = this.paint; // in place of three's own, because mirrors and probes reset the usual hook
    const doors = [...new Set(cfg.gaps.flatMap(g => g.door ?? []))];
    this.world.sky.shadows.reaches = this.sunlit;
    this.lightOf = () => {
      const d = this.world.sky.shadows.uDir.value as THREE.Vector3;
      const key = [d.x, d.y, d.z].map(v => v.toFixed(3)).join() + doors.map(n => +shut(n)).join('');
      if (this.sunny?.key !== key)
        this.sunny = { key, view: this.sight!.view(d.clone().multiplyScalar(600), 'outside') };
    };
  }
  lightOf = () => {};
}
