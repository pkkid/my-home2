// A room comes in: every thing in it gets its material, its place, and what can be done with it. One step for each kind of thing, in the order of run().
import * as THREE from 'three/webgpu';
import { CLASH, on } from '../house';
import { type SceneConfig, type TvConfig, type SeatConfig, type DoesConfig } from './scene';
import { type OpeningConfig, Opening } from './openings';
import { Tv } from './tv';
import { type Glance, type Pane, type Room } from './materials';
import { treeLater } from './picker';
import { part } from './swings';
import { toThree } from './coords';
import { ClockFace, type FaceStyle } from './clock';
import { MIRROR_LAYER } from './camera-layers';
import { type Echo } from './mirrors';
import { type Spot } from './sight';
import { solidLater, type Seat, solid } from './player';
import { Shoal } from './fish';
import { Cover } from './covers';
import { LOCKED } from './lock';
import { Motor } from './motor';
import { Tap } from './water';
import { Halo } from './halo';
import { Bed } from './bed';
import { Bar } from './bar';
import { type Tool, Vacuum } from './tools';
import { Washer } from './washer';
import { ChessTable } from './chess-table';
import { type FireConfig, Fire } from './fire';
import { type Foot } from './landing';
import { Mower } from './mower';
import { Corn } from './corn';
import { Ladder } from './ladder';
import { reshape } from './flat';
import { isPool, shore } from './pool';
import { tsl } from './tsl';
import {
  type World,
  type Usable,
  type Finder,
  type Lever,
  type Chair,
  type Screen,
  type Chunk,
  BENCH,
  ring,
  walls,
  plain,
} from './world';

const { output, vec4, positionLocal, texture, uv, vec2 } = tsl;
/** Displays that show the time, by material. A thermostat keeps its own picture. */
const DIALS: Record<string, FaceStyle | undefined> = {
  'screen-lcd-gray': 'lcd',
  'display-black-glass': 'led',
  'display-clock-gray': 'drum',
};
const DIAL_GLOW = 0.013; // about 180 candela per square meter
const swims = /^fish-/;
const slides = (o: Opening) => !!o.cfg.door && o.parts.every(p => p.slides); // two sliding panels share the space, so one closes as the other opens
function fence(beds: number[][][]) {
  return plain(walls(beds, -3, 2));
}
/** From 0 to 1 over the front of a flat object, whatever its own texture coordinates are. */
function across(mesh: THREE.Mesh) {
  mesh.geometry.computeBoundingBox();
  const b = mesh.geometry.boundingBox!;
  const size = b.getSize(new THREE.Vector3());
  return vec2(positionLocal.x.sub(b.min.x).div(size.x), positionLocal.y.sub(b.min.y).div(size.y));
}

export class Arrival {
  private readonly mine = <T extends { chunk?: string }>(list: T[]) => list.filter(q => q.chunk === this.c.id);
  private sways!: NonNullable<SceneConfig['movers']>;
  private readonly meshes: { mesh: THREE.Mesh; u: any }[] = [];
  private readonly loose = new Set<THREE.Object3D>();
  private readonly own = new Map<string, THREE.Object3D>();
  private readonly find = (n: string) => {
    const o = this.own.get(n);
    if (!o) throw new Error(`"${n}" is missing from ${this.c.id}`);
    return o;
  };
  private readonly place = (n: string) =>
    this.world.rooms.get(n) ?? [...this.world.rooms].find(([k]) => this.cfg.zones[k].atlases?.includes(n))?.[1];
  private readonly under = (o: THREE.Object3D | null, top: THREE.Object3D) => {
    for (; o; o = o.parent) if (o === top) return true;
    return false;
  };
  private opens!: OpeningConfig[];
  private swings!: THREE.Object3D[];
  private tvs!: { cfg: TvConfig; tv: Tv; mesh: THREE.Mesh }[];
  private carried!: THREE.Object3D[];
  private rides!: THREE.Object3D[];
  private readonly driven: THREE.Mesh[] = [];
  private lifts!: THREE.Object3D[];
  private sacks!: THREE.Object3D[];
  // A shade can hang behind a curtain, on the same side of the window
  private readonly hangs = (e: OpeningConfig) => this.find(e.cover!.parts[0]).getWorldPosition(new THREE.Vector3());
  private readonly behind = (e: OpeningConfig) =>
    e.cover!.kind === 'drop'
      ? undefined
      : this.opens
          .filter(
            q =>
              q.cover?.kind === 'drop' &&
              q.cover.group === e.cover!.group &&
              this.hangs(q).setY(0).distanceTo(this.hangs(e).setY(0)) < 1.2,
          )
          .sort((a, b) => this.hangs(a).distanceTo(this.hangs(e)) - this.hangs(b).distanceTo(this.hangs(e)))[0];
  private flies!: THREE.Object3D[];
  private bends!: THREE.Object3D[];
  private veils!: Map<THREE.Object3D, Pane>;
  private readonly inner: THREE.Mesh[] = [];
  private readonly fixed: THREE.Mesh[] = [];
  private readonly still: THREE.Mesh[] = [];
  private readonly moving: THREE.Mesh[] = [];
  private readonly panes: THREE.Mesh[] = [];
  private indoors!: Room;
  private found!: Awaited<ReturnType<typeof treeLater>> | null;
  private shades!: THREE.Mesh[];
  private readonly channel = (s: Screen) => (s.next ? { label: 'Next channel', use: s.next } : null);
  private get cfg() {
    return this.world.cfg;
  }
  constructor(
    private readonly world: World,
    private readonly c: Chunk,
    private readonly root: THREE.Object3D,
  ) {}

  async run() {
    this.collect();
    if (this.c.id === 'hands') {
      const { carry, arms } = this.world;
      await carry.show(this.root);
      await arms.dress(carry.light!, carry.skinned()!);
      return;
    }
    this.loosen();
    this.kinds();
    await this.dress();
    await this.join();
    this.fish();
    this.openings();
    this.water();
    this.switches();
    this.lamps();
    this.beds();
    this.seats();
    this.does();
    this.carry();
    await this.big();
    this.finish();
  }

  /** Finds everything by its name. */
  private collect() {
    this.sways = this.mine(this.cfg.movers ?? []).filter(m => /\/swing-/.test(m.object));
    if (this.sways.length) {
      const gliders: THREE.Object3D[] = [];
      this.root.traverse(o => {
        if (/\/swing-glider$/.test(o.userData.name ?? o.name)) gliders.push(o);
      });
      gliders.forEach(part);
    }
    this.c.group.add(this.root);
    this.root.updateMatrixWorld(true);
    this.root.traverse(o => {
      const n = o.userData.name ?? o.name;
      this.own.set(n, o);
      this.world.objects.set(n, o);
      if ((o as any).isMesh)
        this.meshes.push({ mesh: o as THREE.Mesh, u: o.userData.role ? o.userData : o.parent!.userData });
    });
  }

  /** What moves by itself or by hand, and so stays out of the joined shapes. */
  private loosen() {
    this.opens = this.mine(this.cfg.opens);
    this.swings = this.opens.flatMap(e => e.parts.map(p => this.find(p.object)));
    this.tvs = this.mine(this.cfg.tvs).map(t => ({
      cfg: t,
      tv: new Tv(`${this.world.base}/tv`),
      mesh: null as any as THREE.Mesh,
    }));
    for (const w of this.mine(this.cfg.switches))
      for (const s of w.levers)
        if (s.fan && !this.world.day.fans.has(s.fan)) {
          const object = this.find(s.fan);
          this.world.day.fans.set(s.fan, {
            room: w.room,
            object,
            rest: object.quaternion.clone(),
            on: false,
            speed: 0,
            angle: 0,
          });
          this.loose.add(object);
        }
    for (const o of this.own.values())
      if (/^hand-(hour|minute)$/.test(o.userData.part ?? '')) {
        this.world.hands.push({ object: o, rest: o.quaternion.clone(), hour: o.userData.part === 'hand-hour' });
        this.loose.add(o);
      }
    for (const [n, o] of this.own)
      if (o.userData.part === 'fan') {
        this.world.coolers.push({
          object: o,
          rest: o.quaternion.clone(),
          at: o.getWorldPosition(new THREE.Vector3()),
          id: n,
          angle: this.world.coolers.length * 1.3,
        });
        this.loose.add(o);
      }
    for (const [n, o] of this.own) if (/^(passing-car|garbage-truck|doorbell|vr-[a-z-]+)\//.test(n)) this.loose.add(o);
    for (const s of this.mine(this.cfg.seats)) if (s.slide) for (const n of s.parts) this.loose.add(this.find(n));
    for (const m of this.sways) this.loose.add(this.find(m.object)); // or they would be drawn, and throw their shadows, where they hang at rest
    for (const l of this.mine(this.cfg.switches).flatMap(w => w.levers)) if (l.part) this.loose.add(this.find(l.part));
    for (const s of this.mine(this.cfg.soaps ?? [])) if (s.pump) this.loose.add(this.find(s.pump.object));
    for (const d of this.mine(this.cfg.does ?? []))
      if (/^(panel|boiler|lock|note|snack)$/.test(d.what)) for (const n of d.parts) this.loose.add(this.find(n));
    for (const w of this.mine(this.cfg.water)) {
      for (const l of w.levers) this.loose.add(this.find(l.object));
      if (w.knob) this.loose.add(this.find(w.knob.object));
      if (w.surface) this.loose.add(this.find(w.surface));
    }
  }

  /** What belongs to the mower, the ladder, the cloth at the windows, and other things that need care of their own. */
  private kinds() {
    this.carried = this.mine(this.cfg.carry).flatMap(t => t.parts.map(this.find));
    this.rides = this.cfg.mower?.chunk === this.c.id ? Object.values(this.cfg.mower.parts).map(this.find) : [];
    this.lifts = [
      ...(this.cfg.ladder?.chunk === this.c.id ? Object.values(this.cfg.ladder.parts) : []),
      ...this.mine(this.cfg.tools).flatMap(t => Object.values(t.parts).flat()),
    ].map(this.find);
    this.sacks =
      this.cfg.corn?.chunk === this.c.id
        ? [...this.cfg.corn.boards, ...this.cfg.corn.bags, this.cfg.corn.crate].flatMap(p => p.parts.map(this.find))
        : [];
    this.flies = this.mine(this.cfg.darts).flatMap(d => d.darts.map(this.find));
    this.bends = this.mine(this.cfg.beds).flatMap(b => b.parts.map(this.find));
    this.veils = new Map(
      this.opens.flatMap(e =>
        (e.cover?.group ? e.cover.parts : []).map(
          n =>
            [
              this.find(n),
              this.world.plan.pane(
                e.room,
                e.cover!.way,
                this.find(n).getWorldPosition(new THREE.Vector3()),
                this.behind(e)?.id,
              ),
            ] as const,
        ),
      ),
    );
    for (const e of this.opens)
      if (e.cover?.group && e.cover.kind === 'slide')
        for (const n of e.cover.parts) this.world.drapes.line(this.veils.get(this.find(n))!);
  }

  /** Gives every shape its material, its shadow, and its place among what can be seen. */
  private async dress() {
    this.indoors = this.world.rooms.get(this.c.zones[0])!;
    await Promise.all(this.meshes.map(({ mesh, u }) => this.shape(mesh, u)));
  }

  private readonly among = (mesh: THREE.Mesh, tops: Iterable<THREE.Object3D>) =>
    [...tops].some(o => this.under(mesh, o));

  private async shape(mesh: THREE.Mesh, u: any) {
    const { world, c } = this;
    const role: string = u.role;
    if (role === 'blocker') {
      this.block(mesh, u);
      return;
    }
    const rides = this.among(mesh, this.rides);
    if (rides || this.among(mesh, this.lifts) || this.among(mesh, this.sacks)) {
      this.drive(mesh, u, rides);
      return;
    }
    const swing = this.among(mesh, this.swings);
    const fish = swims.test(u.part ?? '');
    const carried = this.among(mesh, this.carried);
    const flies = this.among(mesh, this.flies);
    const bends = this.among(mesh, this.bends);
    const veil = [...this.veils].find(([o]) => this.under(mesh, o))?.[1];
    const moves = swing || !!veil || !!u.tend || this.among(mesh, this.loose);
    const known = this.place(u.zone ?? u.atlas);
    const screen = this.tvs.find(t => t.cfg.lamp === u.lamp);
    const dial =
      world.clock && (u.part === 'display' || u.part === 'temperature')
        ? DIALS[(mesh.material as THREE.Material).name]
        : undefined;
    const { name } = mesh.material as THREE.Material;
    mesh.material = await this.material(mesh, u, { known, swing, veil, screen, dial });
    const doors = swing
      ? this.opens.filter(e => e.parts.some(p => this.under(mesh, this.find(p.object)))).map(e => e.door ?? e.id)
      : [];
    world.view.locate(mesh, c, u, doors, moves || carried || flies || fish ? 0.12 : bends ? 0.7 : 0);
    if (screen || dial || carried || flies || fish) mesh.userData.lively = true;
    if (!carried && (role === 'glass' ? name === 'glass-clear' : /^screen-black/.test(name))) {
      mesh.updateWorldMatrix(true, false);
      world.ghost.learn(mesh, role === 'glass');
    }
    if (screen) {
      screen.mesh = mesh;
      const m = mesh.material as any;
      const open = screen.tv.hole;
      m.emissiveNode = m.emissiveNode.mul(open.oneMinus());
      m.outputNode = vec4(output.rgb, open.oneMinus());
    }
    if (dial) this.display(mesh, u, dial, known);
    if (carried) {
      mesh.castShadow = mesh.receiveShadow = role !== 'glass';
      return;
    }
    if (role === 'glass' && !swing) this.panes.push(mesh);
    if ((role !== 'glass' || swing) && !flies) (moves || bends ? this.moving : this.still).push(mesh);
    if (role === 'mirror') mesh.layers.set(MIRROR_LAYER);
    if ((mesh.material as THREE.Material).userData.over) this.flood(mesh, u);
    if (this.cfg.solid && !moves && c.zones.includes(world.plan.outside.name)) {
      mesh.geometry.computeBoundingBox();
      world.view.yard.push({ mesh, box: mesh.geometry.boundingBox!.clone().applyMatrix4(mesh.matrixWorld) });
    }
    mesh.castShadow = role !== 'glass' && role !== 'light' && u.part !== 'fan' && !fish;
    mesh.receiveShadow = role !== 'glass' && role !== 'mirror';
    if ((mesh.material as any).userData.reflector) this.mirror(mesh, u);
    if (role !== 'light' && !u.soft && !moves) this.fixed.push(mesh);
    const { insides } = world.view;
    const inside = (key: string) => insides.set(key, [...(insides.get(key) ?? []), mesh]);
    if (u.within) inside(`in ${u.within}`);
    if (this.cfg.zones[u.zone]?.closet && !((mesh.userData.spot as Spot | undefined)?.size! > 1.1)) inside(u.zone);
  }

  /** Never seen, only stops sunlight inside walls. */
  private block(mesh: THREE.Mesh, u: any) {
    const m = new THREE.MeshBasicNodeMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide });
    (m as any).shadowSide = THREE.DoubleSide;
    mesh.material = m;
    mesh.castShadow = true;
    mesh.renderOrder = -1;
    this.world.view.locate(mesh, this.c, u, [], 0);
    this.inner.push(mesh);
  }

  /** Part of the mower (rides), the ladder, or the bags. They get their materials themselves. */
  private drive(mesh: THREE.Mesh, u: any, rides: boolean) {
    mesh.castShadow = mesh.receiveShadow = !rides || u.role !== 'glass';
    this.driven.push(mesh);
    mesh.userData.lively = true;
    this.world.view.locate(mesh, this.c, u, [], 0.12);
    if (rides && mesh.userData.spot) mesh.userData.spot.zones = this.world.plan.garage;
  }

  private material(
    mesh: THREE.Mesh,
    u: any,
    is: { known?: Room; swing: boolean; veil?: Pane; screen?: { tv: Tv }; dial?: FaceStyle },
  ) {
    const { known, swing, veil, screen, dial } = is;
    const role: string = u.role;
    const atlas = u.atlas ? this.world.light.atlases.get(u.atlas)! : null;
    const hung = swing ? this.opens.find(e => e.parts.some(p => this.under(mesh, this.find(p.object)))) : undefined;
    const gap =
      hung && !u.between
        ? this.cfg.gaps?.find(
            g =>
              g.id === (hung.door ?? hung.id) &&
              g.b !== this.world.plan.outside.name &&
              g.a !== this.world.plan.outside.name,
          )
        : undefined;
    const other = this.world.rooms.get(u.between || (gap ? (gap.a === known?.name ? gap.b : gap.a) : ''));
    const { name } = mesh.material as THREE.Material;
    return this.world.materials.get(name, {
      atlas,
      room: known ?? this.indoors,
      mixed: !atlas && (!known || !!u.both || !!other),
      even: hung?.parts[0].frames ? 0.3 : undefined,
      other,
      doorway:
        gap && other
          ? {
              id: gap.id,
              at: toThree(gap.corners[0]),
              way: toThree(gap.way).multiplyScalar(gap.a === known?.name ? 1 : -1),
            }
          : undefined,
      lamp: u.lamp,
      tag: u.tend ? (u.item ?? mesh.uuid) : undefined,
      dull: [...this.world.day.fans.values()].some(f => this.under(mesh, f.object)),
      cloth: veil,
      pool: role === 'glass' && this.pooled(mesh, name, known),
      own: role === 'mirror' || dial || swims.test(u.part ?? '') ? mesh.uuid : '',
      picture: screen ? screen.tv.picture(across(mesh)) : undefined,
      pane: role === 'glass' && /-pane-/.test(mesh.name),
      rim: !!atlas && this.world.plan.juts(mesh, known),
      beside: atlas && known ? this.world.plan.onward((mesh.material as THREE.Material).name, known.name) : undefined,
      wind: mesh.geometry.getAttribute('_sway') && !known?.indoor ? this.world.wind : undefined,
    });
  }

  /** Whether this is the water of a pool, and not of a glass. */
  private pooled(mesh: THREE.Mesh, name: string, room?: Room) {
    if (!/water/.test(name)) return false;
    const size = new THREE.Box3().setFromObject(mesh).getSize(new THREE.Vector3());
    return isPool(name, (room ?? this.indoors).indoor, size);
  }
  /** The surface of the pool, with what it mirrors: a second copy of the water, right after the first. Both come before other glass, which can only be in front of them. A wall nobody sees keeps visitors out of it. */
  private flood(mesh: THREE.Mesh, u: any) {
    const top = new THREE.Mesh(mesh.geometry, (mesh.material as THREE.Material).userData.over);
    top.name = 'pool-surface';
    mesh.add(top);
    top.updateMatrixWorld(true);
    mesh.renderOrder = -0.6;
    top.renderOrder = -0.5;
    this.world.view.locate(top, this.c, u, [], 0);
    this.world.solids.push(plain(shore(mesh)));
    reshape();
  }

  /** A display that shows the time. */
  private display(mesh: THREE.Mesh, u: any, dial: FaceStyle, known?: Room) {
    mesh.geometry.computeBoundingBox();
    const wide = mesh.geometry.boundingBox!.getSize(new THREE.Vector3());
    const size = Math.max(wide.y, wide.z) > 0.04 ? 0.36 : 0.62;
    const still = u.part === 'temperature';
    const key = `${dial}-${size}|${dial === 'lcd' ? '' : (u.zone ?? known?.name ?? '')}|${still}`;
    if (!this.world.faces.has(key)) {
      const f = new ClockFace(dial, size);
      if (still) f.show('38');
      this.world.faces.set(key, f);
    }
    const m = mesh.material as any;
    const light = texture(this.world.faces.get(key)!.texture, vec2(uv().x, uv().y.oneMinus())).rgb;
    if (dial === 'lcd') m.colorNode = light;
    else m.emissiveNode = light.mul(DIAL_GLOW);
  }

  private mirror(mesh: THREE.Mesh, u: any) {
    const mirror = (mesh.material as any).userData.reflector;
    // the reflection plane faces the way the mirror does
    mesh.geometry.computeBoundingBox();
    const mid = mesh.geometry.boundingBox!.getCenter(new THREE.Vector3());
    const n = new THREE.Vector3().fromBufferAttribute(mesh.geometry.getAttribute('normal') as any, 0);
    mirror.target.position.copy(mid);
    mirror.target.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), n);
    mesh.add(mirror.target);
    this.world.view.mirrors.push({ mesh, out: n, since: 1, idle: 99, spot: -1 });
    const { eyes: g, echo } = (mesh.material as THREE.Material).userData as { eyes: Glance; echo: Echo };
    if (this.world.quality.probe > 200)
      /* on the level Best alone: it costs a slow computer a fifth of its frames */ this.world.view.echoes.add(
        u.zone ?? this.c.zones[0],
        echo,
        mesh,
        n,
      );
    else echo.hang(mesh, n);
    g.zone = (mesh.userData.spot as Spot | undefined)?.zones[0];
    g.ring = ring(mesh);
  }

  /** What stops visitors, what they can look at, and the shadows of all that stands still. */
  private async join() {
    const trees = await Promise.all([
      this.fixed.length ? solidLater(this.fixed) : null,
      this.still.length ? treeLater(this.still) : null,
    ]);
    const firm = trees[0];
    this.found = trees[1];
    this.world.small.learn(
      this.mine(this.cfg.small),
      this.meshes.map(m => m.mesh),
    );
    this.shades = this.cfg.gaps ? this.world.shade([...this.inner, ...this.still]) : [];
    if (this.shades.length) this.c.group.add(...this.shades);
    if (firm) this.world.solids.push(firm);
    this.world.kept.set(this.c.id, {
      group: this.c.group,
      root: this.root,
      meshes: this.meshes.map(m => m.mesh),
      inner: this.inner,
      fixed: this.fixed,
      still: this.still,
      firm,
      shades: this.shades,
    });
  }

  /** The aquariums and the screens. */
  private fish() {
    const tanks = new Map<string, THREE.Object3D[]>();
    for (const o of this.own.values())
      if (swims.test(o.userData.part ?? '')) tanks.set(o.userData.item, [...(tanks.get(o.userData.item) ?? []), o]);
    for (const [item, fish] of tanks) {
      const box = (n: string) => new THREE.Box3().setFromObject(this.find(`${item}/${n}`));
      const water = box('water');
      water.min.y = box('gravel').max.y;
      this.world.shoals.push({
        item,
        chunk: this.c.id,
        at: water.getCenter(new THREE.Vector3()),
        shoal: new Shoal(
          fish,
          water,
          [...this.own.keys()]
            .filter(n => n.startsWith(`${item}/driftwood`))
            .map(n => new THREE.Box3().setFromObject(this.own.get(n)!)),
        ),
      });
    }
    this.world.day.screens.push(...this.tvs.filter(t => t.mesh));
  }

  /** Doors, drawers, lids, shades, and curtains. */
  private openings() {
    for (const e of this.opens) {
      if (e.cover) {
        // a shade or a curtain. All of it can be used, the part that stays as well
        const cloth = e.cover.parts.map(this.find);
        const cover = new Cover(
          e,
          this.meshes.map(m => m.mesh).filter(m => cloth.some(o => this.under(m, o))),
          this.world.picker,
          this.veils.get(cloth[0])?.line,
        );
        const it: Usable = {
          quick: true,
          label: () => cover.label,
          use: () => {
            cover.target = 1 - cover.target;
          },
          reach: 2.4,
        };
        this.world.openings.push(cover);
        if (!e.cover.fixed)
          for (const [n, o] of this.own)
            if (n.startsWith(`${e.id.slice(0, e.id.lastIndexOf('/'))}/`)) this.world.uses.set(o, () => it);
        continue;
      }
      const o = new Opening(e, this.find);
      const it: Usable = {
        quick: true,
        label: () => `${o.target ? 'Close' : 'Open'} the ${e.say}`,
        use: () => {
          o.target = 1 - o.target;
          o.hasty = !e.seconds && this.world.slams();
          if (o.target && slides(o))
            for (const q of this.world.openings) if (q !== o && q.cfg.door === e.door && slides(q)) q.target = 0;
        },
      };
      this.world.openings.push(o);
      if (e.start && e.unlit && !e.outdoors) this.world.light.ajar.add(o, p => this.world.plan.zoneAt(p));
      if (!e.free) this.world.solids.push(...o.solids);
      const foe = CLASH[e.id];
      if (foe) {
        // one would swing right through the other
        const { use, label } = it;
        const [id, name] = foe;
        const stuck = () => {
          if (o.target) return false;
          const q = this.world.openings.find(q => q.cfg.id === id);
          return !!q && (q.target > 0 || q.t > 0.02);
        };
        it.label = () => (stuck() ? `Close the ${name} first` : label());
        it.use = () => {
          if (!stuck()) use();
        };
      }
      if (/^shed-door/.test(e.id)) {
        const { use, label } = it;
        it.label = () => (!o.target && this.world.lock.bars ? LOCKED : label());
        it.use = () => {
          if (!o.target && this.world.lock.bars) this.world.lock.enter();
          else use();
        };
      }
      const { use } = it;
      if (e.by) {
        this.world.runs.push(new Motor(o, this.world.sounds));
        it.use = () => {
          this.snap(e.by![0]);
          if (this.world.power.try(e.room)) use();
        };
      } // worked by buttons on the wall
      for (const p of (e.by ?? e.parts.map(p => p.object)).map(this.find)) this.world.uses.set(p, () => it);
    }
    for (const e of this.opens)
      if (e.cover?.group) {
        const q = this.behind(e);
        const shade = q && this.world.openings.find(o => o.cfg.id === q.id);
        if (shade instanceof Cover)
          for (const n of e.cover.parts)
            shade.veil(
              this.veils.get(this.find(n))!,
              this.meshes.map(m => m.mesh).filter(m => this.under(m, this.find(n))),
            );
      }
  }

  /** Faucets, showers, and toilets. */
  private water() {
    for (const w of this.mine(this.cfg.water)) {
      const tap: Tap = new Tap(
        w,
        this.world.rooms.get(this.cfg.zone_of?.[w.room] ?? w.room) ?? this.indoors,
        this.c.group,
        this.find,
        (ray, far) => this.world.picker.aim(ray, far),
        this.world.sounds,
        () => {
          const lid = this.world.openings.find(o => o.cfg.id === w.lid);
          if (!lid || lid.target) return false;
          lid.target = 1;
          return true;
        },
      );
      this.world.taps.push(tap);
    }
    for (const tap of this.world.taps.filter(t => t.cfg.chunk === this.c.id)) {
      // What has a valve is worked there and nowhere else. A tub and its shower share one: it runs the tub, and the knob on the spout sends the water up.
      const { cfg: w } = tap;
      const shares = (t: Tap) => t !== tap && t.cfg.levers.some(l => w.levers.some(k => k.object === l.object));
      if (this.world.taps.some(t => t.cfg.knob && shares(t))) continue;
      const it: Usable = { quick: true, label: () => tap.label(), use: () => tap.use() };
      for (const n of w.valve.length ? w.valve : w.parts) this.world.uses.set(this.find(n), () => it);
      if (!w.knob) continue;
      const shower = this.world.taps.find(shares);
      const knob: Usable = {
        quick: true,
        label: () => (tap.up ? 'Push down for the tub' : 'Pull up for the shower'),
        use: () => tap.pull(),
      };
      if (!shower) continue;
      tap.feeds = shower;
      shower.fed = true;
      for (const n of w.parts) this.world.uses.set(this.find(n), () => (tap.on ? knob : null));
    }
  }

  /** A wall switch works like one wired to the lights and the outlets: it turns everything in the room on or off. A lamp also has its own switch, which works whatever the wall switch says. */
  private switches() {
    // A wall switch works like one wired to the lights and the outlets: it turns everything in the room on or off.
    // A lamp also has its own switch, which works whatever the wall switch says.
    for (const w of this.mine(this.cfg.switches)) {
      const middle = (o: THREE.Object3D) => new THREE.Box3().setFromObject(o).getCenter(new THREE.Vector3());
      const all = w.levers.map(l => {
        const lever = l.part ? this.find(l.part) : null;
        const off = THREE.MathUtils.degToRad(l.tilt ?? 0);
        const down = THREE.MathUtils.degToRad(-(l.tilt ?? l.press)) || -0.1;
        const fan = l.fan ? this.world.day.fans.get(l.fan)! : null;
        const item: Lever = {
          lever,
          rest: lever?.quaternion.clone() ?? new THREE.Quaternion(),
          off,
          down,
          at: 0,
          on: l.lamps.some(n => this.world.day.lamps.get(n)?.on),
          lamps: l.lamps,
          fan,
        };
        item.at = item.on ? down : off;
        this.world.day.switches.push(item);
        const it: Usable = fan
          ? {
              quick: true,
              label: () => `Turn ${fan.on ? 'off' : 'on'} the ceiling fan`,
              use: () => {
                fan.on = !fan.on;
                this.snap(w.parts[0]);
              },
            }
          : {
              quick: true,
              label: () => `Turn ${item.on ? 'off' : 'on'} the ${l.say}`,
              use: () => {
                const on = !item.on;
                for (const n of l.lamps) this.world.day.choose(n, on);
                this.snap(w.parts[0]);
              },
            };
        return {
          it,
          spot: middle(
            lever ?? this.find(w.parts.find(p => !/plate$/.test(p) && !w.levers.some(k => k.part === p)) ?? w.parts[0]),
          ),
        };
      });
      // On a plate with several levers the closest one counts, so nobody has to aim at a tiny button.
      for (const t of w.parts)
        this.world.uses.set(
          this.find(t),
          at => all.reduce((a, b) => (b.spot.distanceTo(at) < a.spot.distanceTo(at) ? b : a)).it,
        );
    }
  }

  /** Lamps, fires, and TVs, where they can be touched. */
  private lamps() {
    for (const [name, l] of Object.entries(this.cfg.lamps)) {
      if (l.halo && !this.world.halos.has(name)) {
        const lit = this.meshes.filter(m => m.u.lamp === name).map(m => m.mesh);
        if (lit.length) {
          const h = new Halo(name, lit, l.halo);
          this.world.halos.set(name, h);
          this.c.group.add(h.mesh);
          this.world.view.locate(h.mesh, this.c, { zone: this.cfg.zone_of?.[l.room ?? ''] ?? l.room }, [], 0);
          this.world.dirty = true;
        }
      }
      const tv = l.tv && this.tvs.find(t => t.cfg.lamp === name);
      const touch = [...(l.touch ?? []), ...(tv ? (tv.cfg.remote ?? []) : [])].filter(t => this.own.has(t));
      if (!touch.length) continue;
      if (l.fire) {
        this.kindle(name, l.fire, touch.map(this.find), this.c);
        continue;
      }
      const lamp = this.world.day.lamps.get(name)!;
      const what = l.tv ? 'TV' : 'lamp';
      const it: Usable = {
        quick: true,
        label: () => `Turn ${lamp.on ? 'off' : 'on'} the ${what}`,
        use: () => {
          this.world.day.choose(name, !lamp.on);
          if (!l.tv) this.snap(touch[0]);
        },
        reach: l.tv ? 6 : undefined,
        also: tv ? () => (lamp.on ? this.channel(tv) : null) : undefined,
      };
      for (const t of touch)
        this.world.uses.set(this.find(t), () =>
          l.tv && t === l.touch?.[0] && !this.world.seated() ? { ...it, reach: undefined } : it,
        );
      if (tv && lamp.on) tv.tv.turn(true);
    }
  }

  /** The adjustable bed, and the swings. */
  private beds() {
    for (const b of this.mine(this.cfg.beds)) {
      const parts = b.parts.map(this.find);
      const bed = new Bed(
        b,
        this.meshes.map(m => m.mesh).filter(m => parts.some(o => this.under(m, o))),
        this.world.picker,
        this.world.sounds,
      );
      this.world.beds.push({ bed, eyes: [] });
      const it: Usable = { label: () => bed.label, use: () => bed.press() };
      for (const n of b.remote) this.world.uses.set(this.find(n), () => it);
    }
    for (const m of this.sways) {
      const o = this.find(m.object);
      this.world.swings.hang(
        o,
        m.axis,
        m.travel,
        this.meshes.map(q => q.mesh).filter(q => this.under(q, o)),
      );
    }
  }

  /** Every seat of a sofa is its own place. The one nearest to where the visitor looks is taken. */
  private seats() {
    // Every seat of a sofa is its own place. The one nearest to where the visitor looks is taken.
    const items = new Map<string, SeatConfig[]>();
    for (const s of this.mine(this.cfg.seats)) items.set(s.item, [...(items.get(s.item) ?? []), s]);
    for (const seats of items.values()) {
      const all = seats.map(
        (s, k) =>
          ({
            id: `${s.item}#${k}`,
            eye: toThree(s.eye),
            way: toThree([...s.way, 0]),
            stand: toThree(s.stand),
            lying: s.lying,
            kneads: /^massage-chair/.test(s.item),
          }) as Seat,
      );
      this.world.anchors.push({
        item: seats[0].item,
        points: all.flatMap(s => [s.eye, s.stand]),
        ways: all.map(s => s.way),
      });
      const name = seats[0].name;
      const bed = this.world.beds.find(b => b.bed.cfg.parts.some(n => seats[0].parts.includes(n)));
      if (bed) for (const s of all) bed.eyes.push({ rest: s.eye.clone(), eye: s.eye });
      if (seats[0].swing) this.world.swings.seat(this.find(seats[0].swing), all);
      // A chair pushed in at a table slides out for whoever sits down, and back in once they are up.
      const far = seats[0].slide ?? 0;
      const parts = far ? seats[0].parts.map(this.find) : [];
      const chair: Chair | null = far
        ? {
            item: seats[0].item,
            parts,
            rest: parts.map(o => o.position.clone()),
            way: seats[0].pull ? toThree([...seats[0].pull, 0]) : all[0].way.clone().multiplyScalar(-far),
            t: 0,
            out: false,
          }
        : null;
      if (chair) {
        this.world.chairs.push(chair);
        this.world.solids.push(
          solid(
            this.meshes.map(m => m.mesh).filter(m => parts.some(o => this.under(m, o))),
            parts[0],
          ),
        );
      }
      const sit: Finder = at => {
        if (this.world.seated()) return bed ? { label: () => bed.bed.label, use: () => bed.bed.press() } : null;
        const free = all.filter(s => !this.world.taken(s.id!));
        if (!free.length) return null;
        const seat = free.reduce((a, b) => (a.eye.distanceTo(at) < b.eye.distanceTo(at) ? a : b));
        return {
          label: () => `${seat.lying ? 'Lie down on' : 'Sit on'} the ${name}`,
          use: () => {
            press(seat, true);
            this.world.sit(seat, () => press(seat, false));
          },
        };
      };
      let sitting = 0;
      const hold = (on: boolean) => {
        sitting = Math.max(0, sitting + (on ? 1 : -1));
        if (chair) chair.out = sitting > 0;
        if (seats[0].item === BENCH) this.world.recital.music(sitting > 0);
      };
      const press = (s: Seat, on: boolean) => {
        hold(on);
        this.world.cushions.press(s, on);
      };
      for (const s of all) this.world.holds.set(s.id!, on => press(s, on));
      if (!far) {
        const own = seats[0].parts.map(this.find);
        this.world.cushions.add(
          seats[0].item,
          all,
          this.meshes.map(m => m.mesh).filter(m => own.some(o => this.under(m, o))),
          this.shades,
        );
      }
      for (const t of seats[0].parts) this.world.uses.set(this.find(t), sit);
      if (!bed && /-bed$/.test(seats[0].item)) {
        const box = new THREE.Box3();
        for (const s of all)
          for (const [far, side] of [
            [-0.3, 0.42],
            [-0.3, -0.42],
            [1.65, 0.42],
            [1.65, -0.42],
          ])
            box.expandByPoint(
              s.eye
                .clone()
                .addScaledVector(s.way, far)
                .add(new THREE.Vector3(-s.way.z, 0, s.way.x).multiplyScalar(side))
                .setY(s.stand.y + (far < 0 ? 0.2 : 1.1)),
            );
        this.world.blankets.push({ box, sit });
      }
      if (bed)
        for (const t of bed.bed.cfg.parts)
          if (!this.world.uses.has(this.find(t))) this.world.uses.set(this.find(t), sit); // the covers and the pillows are the bed too
    }
  }

  /** The breakers, the boiler, the lock, the bar, and the grill. */
  private does() {
    for (const d of this.mine(this.cfg.does ?? [])) {
      if (d.what === 'panel') {
        this.world.power.build(d.parts, d.at, this.find);
        this.world.power.changed(() => this.world.day.cut());
      }
      if (d.what === 'network') this.world.power.board(d.points, d.turn, this.c.group);
      if (d.what === 'boiler') this.world.boiler = { cfg: d, find: this.find };
      if (d.what === 'lock') this.world.lock.build(d.parts, this.find, d.at);
      if (d.what === 'note') void this.world.lock.note.build(this.find(d.parts[0]));
      const parts = d.parts.map(this.find);
      if (d.what === 'bar') {
        this.world.bar = new Bar(
          this.world.hands_,
          d,
          () => this.world.who > 1,
          foot => this.free(foot, d),
        );
        for (const o of parts) this.world.uses.set(o, () => this.world.bar!.offer());
      }
      if (d.what === 'grill') {
        this.world.cook.grill(d, this.c.group);
        for (const o of parts) {
          const old = this.world.uses.get(o);
          this.world.uses.set(o, at => this.world.cook.offer(old?.(at) ?? null));
        }
      }
    }
  }

  /** What can be picked up, and the soft shadows below it. */
  private carry() {
    for (const t of this.mine(this.cfg.carry)) {
      this.world.carry.add(t, this.find, this.c.group);
      const bed = this.world.beds.find(b => b.bed.cfg.remote.some(n => t.parts.includes(n)))?.bed;
      const screen = this.tvs.find(s => s.cfg.remote?.some(n => t.parts.includes(n)));
      const tv = screen?.cfg;
      if (bed)
        this.world.carry.works.set(t.item, () =>
          this.world.camera.position.distanceTo(bed.middle) < 5 ? { label: bed.label, use: () => bed.press() } : null,
        );
      if (tv)
        this.world.carry.works.set(t.item, () => {
          const on = this.world.day.lamps.get(tv.lamp)!.on;
          return this.world.camera.position.distanceTo(toThree(tv.center)) < 7
            ? {
                label: `Turn ${on ? 'off' : 'on'} the TV`,
                use: () => this.world.day.choose(tv.lamp, !on),
                also: () => (on ? this.channel(screen!) : null),
              }
            : null;
        });
      const thing = this.world.carry.things.at(-1)!;
      const take: Usable = {
        label: () => `Take ${/^[A-Z][a-z]/.test(t.say) ? '' : 'the '}${t.say}`,
        use: () => this.world.carry.take(thing),
      };
      if (thing.kind.prop) {
        if (t.kind === 'bottle')
          for (const n of t.parts) this.world.uses.set(this.find(n), () => this.world.bar?.offer() ?? null);
        continue;
      }
      for (const n of t.parts) {
        const o = this.find(n);
        const old = this.world.uses.get(o);
        this.world.uses.set(o, at => {
          const q = old?.(at);
          return q && t.kind === 'remote' && this.world.carry.works.get(t.item)?.()
            ? { ...q, take: thing }
            : t.kind === 'skewer'
              ? null
              : t.kind === 'glass' && (!thing.state || this.world.carry.held)
                ? (this.world.bar?.offer() ?? (thing.state ? take : null))
                : (this.world.carry.offer(thing) ?? take);
        });
      }
    }
    for (const { mesh, cfg: q } of this.world.contacts.add(
      this.mine(this.cfg.contacts ?? []),
      new Set(this.mine(this.cfg.carry).map(t => t.item)),
      (m, q) => this.world.view.locate(m, this.c, { zone: q.zone }, [], 0),
    )) {
      this.c.group.add(mesh);
      for (const k of [q.within ? `in ${q.within}` : '', this.cfg.zones[q.zone]?.closet ? q.zone : ''])
        if (k && !mesh.name.endsWith('held'))
          this.world.view.insides.set(k, [...(this.world.view.insides.get(k) ?? []), mesh]);
    }
  }

  /** The bean bags, the ladder, the vacuum, the pressure washer, and the mower. */
  private async big() {
    if (this.sacks.length) await this.court(this.find, this.c.group);
    if (this.cfg.ladder?.chunk === this.c.id)
      await this.lean(
        this.c,
        this.find,
        this.driven.filter(m => this.lifts.some(o => this.under(m, o))),
      );
    for (const t of this.mine(this.cfg.tools)) {
      const tool: Tool =
        t.kind === 'vacuum' ? new Vacuum(t, this.find, this.world) : new Washer(t, this.find, this.world);
      await tool.dress();
      this.world.tools.push(tool);
      this.world.shared.set(`tool:${t.kind}`, { start: '0', news: () => tool.news(), hear: v => tool.hear(v) });
    }
    if (this.rides.length) {
      this.moving.push(
        ...this.driven.filter(m => !this.lifts.some(o => this.under(m, o)) && !this.sacks.some(o => this.under(m, o))),
      );
      await this.park(this.c, this.find);
    }
  }

  /** What rooms have of their own, and then the visitor may look at all of it. */
  private finish() {
    if (on.pcs)
      this.world.desks.furnish(
        this.c.id,
        this.c.group,
        this.meshes.map(m => m.mesh),
        (m, zone) => this.world.view.locate(m, this.c, { zone }, [], 0),
        this.world.shared,
      );
    const set = on.chess && this.stands('chess-set');
    if (set) this.world.chess = new ChessTable(this.world, set, this.c.id);
    if (on.headset && this.stands('vr-headset'))
      this.world.headset.furnish(this.own, this.world.uses, this.cfg.placed?.['tv-console']?.[2] ?? 0);
    if (on.boards && this.stands('foyer-wall-organizer')) this.slate(this.c);
    this.world.picker.add(this.c.group, this.still, this.moving, this.found);
    if (this.panes.length) this.world.glazing.add(this.c.group, [], this.panes);
    this.world.view.hide();
    for (const d of this.mine(this.cfg.darts)) this.world.dartroom.playable(d, this.find);
  }

  /** Where an item of this part of the house stands. */
  private stands(item: string) {
    return [...this.own.keys()].some(n => n.startsWith(`${item}/`)) ? this.cfg.placed?.[item] : undefined;
  }
  private snap(part: string) {
    const o = this.world.objects.get(part);
    if (o) this.world.sounds.play('click', o.getWorldPosition(new THREE.Vector3()));
  }

  /** Sets up a fire, which works like a lamp with flames. */
  private kindle(name: string, cfg: FireConfig, touch: THREE.Object3D[], c: Chunk) {
    const f = new Fire(name, cfg, this.world.sounds);
    const lamp = this.world.day.lamps.get(name)!;
    this.world.fires.set(name, f);
    c.group.add(f.mesh);
    this.world.view.locate(
      f.mesh,
      c,
      { zone: this.world.cfg.zone_of?.[this.world.cfg.lamps[name].room ?? ''] ?? this.world.cfg.lamps[name].room },
      [],
      0,
    );
    this.world.shared.set(`fire:${name}`, {
      start: '0',
      news: () => [lamp.on ? 1 : 0],
      hear: v => {
        if (!!v[0] !== lamp.on) this.world.day.choose(name, !!v[0]);
      },
    });
    const it: Usable = {
      label: () => `${lamp.on ? 'Turn off' : 'Light'} the ${cfg.say}`,
      use: () => this.world.day.choose(name, !lamp.on),
    };
    for (const o of touch)
      this.world.uses.set(o, () => {
        const dry = this.world.dry(name);
        if (dry) return { label: () => dry, use: () => {} };
        const s = this.world.cook.toast() ?? this.world.cook.held();
        return s ? { ...s, also: () => ({ label: it.label(), use: it.use }) } : it;
      });
  }

  /** A clear spot for something on a table: where the visitor looks, or else anywhere on it within reach. */
  private free(foot: Foot, d: DoesConfig) {
    const eye = this.world.camera.getWorldPosition(new THREE.Vector3());
    const way = this.world.camera.getWorldDirection(new THREE.Vector3());
    const yaw = Math.atan2(-way.x, -way.z);
    const top = toThree(d.at);
    const a = -THREE.MathUtils.degToRad(d.turn);
    const spots: THREE.Vector3[] = [];
    for (let i = -7; i <= 7; i++)
      for (const k of [0, -0.12, 0.12]) {
        const x = k;
        const y = (i / 16) * d.size[1];
        spots.push(
          new THREE.Vector3(
            top.x + x * Math.cos(a) + y * Math.sin(a),
            top.y + d.size[2],
            top.z - (y * Math.cos(a) - x * Math.sin(a)),
          ),
        );
      }
    const ahead = eye.clone().addScaledVector(way, 0.75);
    spots.sort((p, q) => p.distanceTo(ahead) - q.distanceTo(ahead));
    for (const far of [1.25, 1.75])
      for (const p of spots) {
        if (p.distanceTo(eye) > far) continue;
        const s = this.world.putting.landing.find(new THREE.Ray(eye, p.clone().sub(eye).normalize()), yaw, foot, 1.9);
        if (s && Math.abs(s.point.y + foot.low - top.y - d.size[2]) < 0.02)
          return { point: s.point, parent: this.world.putting.holder(s.point)! };
      }
    return null;
  }

  /** The mower: a visitor can get on, drive it out, and mow the lawn. */
  private async park(c: Chunk, find: (n: string) => THREE.Object3D) {
    const { cfg } = this.world;
    const { outside } = this.world.plan;
    const get = this.world;
    const mower = new Mower(cfg.mower!, find, c.group, {
      solids: this.world.solids,
      get grass() {
        return get.grass;
      },
      cut: this.world.materials.cut,
      sky: this.world.sky,
      room: p => this.world.plan.roomAt(p) ?? outside,
      outside,
      sounds: this.world.sounds,
      renderer: this.world.renderer,
      calm: () => this.world.calm,
    });
    if (cfg.stops?.beds) mower.fences.push(fence(cfg.stops.beds));
    await mower.dress(this.world.materials);
    this.world.solids.push(mower.solid);
    this.world.mower = mower;
    this.world.holds.set(cfg.mower!.item, on => {
      mower.driven = on;
    });
    const on: Usable = {
      label: () => 'Get on the mower',
      use: () => {
        mower.mount();
        this.world.sit(mower.seat, () => {
          if (this.world.perch() !== mower.seat) mower.dismount();
        });
      },
      also: () =>
        this.world.plan.garage.length > 1 && !mower.towed && mower.snug
          ? { label: 'Pull it free', use: () => mower.pull() }
          : null,
    };
    this.world.uses.set(mower.root, () => (mower.riding || mower.driven ? null : on));
  }

  /** Cornhole: the boards and bags in the shed, which visitors set up on the lawn. */
  private async court(find: (n: string) => THREE.Object3D, parent: THREE.Group) {
    const corn = new Corn(this.world, this.world.cfg.corn!, find, parent);
    const use = () => corn.offer();
    await corn.dress();
    this.world.corn = corn;
    for (const o of [...corn.boards.map(b => b.root), corn.crate]) {
      const aim = o.children.find(m => m.name === 'corn-aim') as THREE.Mesh | undefined;
      if (aim) this.world.picker.add(o, [], [aim]);
      this.world.uses.set(o, use);
    }
  }

  /** The ladder: a visitor can carry it, lean it against an eave, and climb onto the roof. */
  private async lean(c: Chunk, find: (n: string) => THREE.Object3D, meshes: THREE.Mesh[]) {
    const ladder = new Ladder(this.world.cfg.ladder!, find, c.group, {
      solids: this.world.solids,
      room: p => this.world.plan.roomAt(p) ?? this.world.plan.outside,
      zone: p => this.world.plan.zoneAt(p),
      sounds: this.world.sounds,
      calm: () => this.world.calm,
      moved: () => this.world.sky.shadows.touch(),
      sit: (s, left) => this.world.sit(s, left),
      hands: this.world.carry.climber,
      empty: climbs => this.world.empty(climbs),
      full: () => !!this.world.carry.held || !!this.world.carry.pose,
    });
    await ladder.dress(this.world.materials);
    for (const m of meshes) if (m.userData.spot) m.userData.spot.zones = ladder.zones;
    this.world.solids.push(ladder.solid);
    this.world.ladder = ladder;
    this.world.picker.add(ladder.root, [], [ladder.proxy]);
    this.world.holds.set(ladder.cfg.item, on => {
      ladder.busy = on;
    });
    this.world.uses.set(ladder.root, () => {
      const a = ladder.usable();
      return a && { label: () => a.label, use: a.use, also: a.also, reach: 2.1 };
    });
  }

  /** The chalkboard of the organizer in the foyer. Its place on it is from assets/wall-organizer-chalkboard/build.py. */
  private slate(c: Chunk) {
    const p = this.world.cfg.placed?.['foyer-wall-organizer'];
    if (!p) return;
    const a = THREE.MathUtils.degToRad(p[3]);
    const out = 0.0116;
    const wide = 0.254;
    const low = 0.757;
    const high = 0.139;
    const at = toThree([p[0] + out * Math.sin(a), p[1] - out * Math.cos(a), p[2] + low + high / 2]);
    const mesh = this.world.boards.add({
      id: 'foyer',
      say: 'chalkboard',
      wide,
      high,
      at,
      turn: new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), a),
      room: this.world.plan.roomAt(at) ?? this.world.plan.outside,
      scale: 4600,
    });
    c.group.add(mesh);
    mesh.updateMatrixWorld(true);
    this.world.view.locate(mesh, c, { zone: this.world.plan.zoneAt(at) }, [], 0);
    reshape();
  }
}
