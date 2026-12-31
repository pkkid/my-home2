// Loading the house: rooms, their light, the skies, and sharper pictures, the nearest and most needed first.
import { Arrival } from './arrival';
import { bytes, later } from './files';
import { readLight, LightTexture, readProbes } from './lightcodec';
import { reshape, shapes } from './flat';
import * as THREE from 'three/webgpu';
import { type Spot } from './sight';
import { type Glance } from './materials';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { readRoom } from './shapes';
import { type World, type Chunk } from './world';

const pause = (ms: number) => new Promise<void>(r => setTimeout(r, ms));
/** The shapes of a room. */
const geometry = async (url: string) =>
  (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(await readRoom(url), '')).scene;

export class Loading {
  constructor(readonly world: World) {}
  private skies = new Map<string, Promise<void>>();
  ready = new Set<string>();

  /**
   * Draws everything there is once, where nobody can see it: every room, what stands behind closed doors, the inside of a mirror, the reflections of
   * all rooms, and the sun's maps. That is when the browser builds shaders and moves shapes to the graphics card. Done now, it cannot interrupt the walk.
   */
  async rehearse(draw: () => void, progress: (share: number) => void) {
    const { shaders } = this.world;
    const { share } = shaders;
    let most = 1;
    for (const c of this.world.chunks.values()) if (c.state === 'here') this.world.light.compose(c);
    for (const t = performance.now(); performance.now() - t < 60000; ) {
      const left = this.once(draw);
      if (!left) break;
      most = Math.max(most, left);
      progress(0.8 * (1 - left / most));
      await pause(4);
    }
    // The reflections of every room, so that the first look into it is right already. They need the sun's maps, which the rehearsal left empty.
    const rooms = [...new Set([...this.world.chunks.values()].flatMap(c => c.mirrored))];
    let k = 0;
    shaders.patient = true;
    this.world.place();
    this.world.sky.shadows.touch();
    this.world.sky.shadows.update(this.world.scene, this.world.camera, true);
    for (const p of rooms) {
      this.world.light.reflect(p, true);
      this.world.light.stale.delete(p);
      progress(0.8 + (0.2 * ++k) / rooms.length);
      await pause(0);
    }
    shaders.patient = false;
    this.world.view.look(this.world.camera.position, true);
    shaders.share = share;
    this.world.sky.shadows.touch();
  }

  /** Draws what was never drawn before, for a moment. Returns how much is left. */
  once(draw: () => void) {
    const { shaders } = this.world;
    const { share } = shaders;
    const hidden: THREE.Object3D[] = [];
    const culled: THREE.Object3D[] = [];
    const mirror =
      this.world.view.mirrors[0] &&
      ((this.world.view.mirrors[0].mesh.material as THREE.Material).userData.eyes as Glance);
    const probe = [...this.world.rooms.values()][0].probe;
    const away = new Set(
      [...this.world.chunks.values()]
        .filter(c => !this.world.kept.has(c.id) && c.state !== 'here')
        .map(c => c.group as THREE.Object3D),
    );
    const show = (o: THREE.Object3D) => {
      if (away.has(o)) return;
      if (!o.visible) {
        hidden.push(o);
        o.visible = true;
      }
      if (o.frustumCulled) {
        o.frustumCulled = false;
        culled.push(o);
      }
      for (const c of o.children) show(c);
    };
    for (const c of this.world.scene.children) show(c);
    shaders.share = 40;
    shaders.once = this.world.view.whole = true;
    if (mirror) mirror.open = true;
    shaders.begin();
    this.world.place();
    this.world.sky.shadows.touch();
    this.world.sky.shadows.update(this.world.scene, this.world.camera, true);
    probe.step(this.world.renderer, this.world.scene, () => false);
    draw();
    const left = shaders.missed + shaders.pending;
    shaders.once = this.world.view.whole = false;
    shaders.share = share;
    for (const o of hidden) o.visible = false;
    for (const o of culled) o.frustumCulled = true;
    reshape();
    if (mirror) mirror.open = false;
    this.world.view.from.set(1e9, 0, 0);
    return left;
  }
  dir = '';
  get = (f: string) => bytes(`${this.dir}/${f}`);

  /** The sky of one time of day. */
  air(time: string) {
    let p = this.skies.get(time);
    if (!p) {
      const t = this.world.cfg.times[time];
      this.skies.set(
        time,
        (p = this.world.materials
          .spec(t.sky)
          .then(s => this.world.sky.load(`${this.world.base}/materials`, time, t, s))),
      );
    }
    return p;
  }

  /** The light of some layers in one room. */
  private light(c: Chunk, want: (layer: string) => boolean) {
    const { baked } = this.world.cfg;
    const jobs: Promise<unknown>[] = [];
    for (const a of c.atlases)
      for (const [layer, file] of Object.entries(baked.atlases[a] ?? {}))
        if (want(layer))
          jobs.push(
            later(() => readLight(`${this.dir}/${file}`)).then(i =>
              this.world.light.atlases.get(a)!.add(layer, new LightTexture(i)),
            ),
          );
    for (const z of c.zones.flatMap(z => [z, `${z}-open`]))
      for (const [layer, file] of Object.entries(baked.probes[z] ?? {}))
        if (want(layer))
          jobs.push(
            later(() => this.get(file))
              .then(readProbes)
              .then(b => this.world.light.volumes.get(z)!.add(layer, b)),
          );
    return jobs;
  }

  /** doors: also what comes in when an outside door opens. Right at the start that can wait until the visitor walks. */
  private daylight(c: Chunk, time: string, doors = true) {
    const day = `day-${time}`;
    return Promise.all(this.light(c, l => l === day || (doors && l.startsWith(`${day}+`)))).then(() => {
      c.have.add(time);
      if (doors) c.have.add(`${time}+`);
      if (time === this.world.day.time.from || time === this.world.day.time.to) c.late = true;
    });
  }

  /** Shapes and the present daylight of one room. */
  fetch(c: Chunk) {
    c.state = 'coming';
    const times = new Set([this.world.day.time.from, this.world.day.time.to, this.world.day.time.next].filter(Boolean));
    const jobs = [
      geometry(`${this.dir}/${c.mesh ?? `${c.id}.mesh`}`).then(g => new Arrival(this.world, c, g).run()),
      ...[...times].map(t => this.daylight(c, t, false)),
    ];
    Promise.all(jobs)
      .then(() => {
        c.state = 'here';
        reshape();
      })
      .catch(() => {
        c.state = 'away';
      });
    return jobs;
  }

  /** 0: can be seen from here. 1: can be seen from a room that can be seen. 2: far away. */
  rank(c: Chunk, zone = this.world.view.zone) {
    if (!c.zones.length) return 0;
    const see = this.world.cfg.see[zone] ?? {};
    if (c.zones.some(z => z === zone || z in see)) return 0;
    return Object.keys(see).some(
      q => this.world.cfg.zones[q]?.indoor && c.zones.some(z => (this.world.cfg.see[q] ?? {})[z] !== undefined),
    )
      ? 1
      : 2;
  }
  /** Where a visitor is about to jump to. */
  private heading: { eye: THREE.Vector3; zone: string } | null = null;

  /** How soon a room matters. 0: at once, with all its light. 1: next. 2: only its shapes and the light that is on now. From the yard every window can be seen, but only rooms close by can be entered. */
  urgency(c: Chunk) {
    const { eye, zone } = this.heading ?? { eye: this.world.camera.position, zone: this.world.view.zone };
    const rank = this.rank(c, zone);
    const out = !this.world.cfg.zones[zone]?.indoor && Object.keys(this.world.cfg.chunks).length > 1;
    const far = c.zones.length ? c.box.distanceToPoint(eye) : 0;
    const own = !c.zones.length || c.zones.includes(zone);
    return { tier: out ? (own ? 0 : far < 8 ? 1 : 2) : rank, far };
  }

  unlit(c: Chunk, all: boolean) {
    const { baked } = this.world.cfg;
    const wanted = new Set<string>();
    for (const l of [
      ...c.atlases.map(a => baked.atlases[a]),
      ...c.zones.flatMap(z => [baked.probes[z], baked.probes[`${z}-open`]]),
    ])
      for (const k of Object.keys(l ?? {}))
        if (k.startsWith('lamp-') && !c.lamps.has(k) && (all || this.world.day.lamps.get(k.slice(5))?.on))
          wanted.add(k);
    return wanted;
  }

  /** Loads the light of some lamps in one room. */
  async glow(c: Chunk, names: Set<string>) {
    await Promise.all(this.light(c, l => names.has(l)));
    for (const n of names) c.lamps.add(n);
    if ([...names].some(n => this.world.day.lamps.get(n.slice(5))?.level)) c.late = this.world.dirty = true;
  }

  /** What to load next: what is around the visitor first, then its lamps, so that a switch answers at once, then the other times of day. */
  private next(): { cost: number; run: () => Promise<unknown> } | null {
    let best: { cost: number; run: () => Promise<unknown> } | null = null;
    const offer = (cost: number, run: () => Promise<unknown>) => {
      if (!best || cost < best.cost) best = { cost, run };
    };
    const times = Object.keys(this.world.cfg.times);
    const at = times.indexOf(this.world.day.time.to);
    const order = [...times.slice(at), ...times.slice(0, at)];
    for (const c of this.world.chunks.values()) {
      if (c.busy || c.state === 'coming') continue;
      const { tier, far } = this.urgency(c);
      const r = tier * 4 + far / 100;
      const own = <T>(p: Promise<T>) => {
        c.busy = true;
        return p.finally(() => {
          c.busy = false;
        });
      };
      const lamps = (cost: number, all: boolean) => {
        const names = this.unlit(c, all);
        if (names.size) offer(cost, () => own(this.glow(c, names)));
      };
      if (c.state === 'away') {
        offer(r, () =>
          own(
            Promise.all(this.fetch(c)).then(() => {
              this.world.dirty = true;
              this.world.view.look(this.world.camera.position, true);
            }),
          ),
        );
        continue;
      }
      order.forEach((t, k) => {
        if (!c.have.has(t) && (tier < 2 || !k))
          offer(t === this.world.day.time.next && tier < 1 ? -1 : k ? r + 3 + k * 0.2 : r + 0.5, () =>
            own(
              Promise.all([this.air(t), this.daylight(c, t)]).then(() => {
                this.settled(t);
                if (t === this.world.day.time.from || t === this.world.day.time.to) this.world.dirty = true;
              }),
            ),
          );
      });
      for (const t of [this.world.day.time.to, this.world.day.time.next])
        if (c.have.has(t) && !c.have.has(`${t}+`))
          offer(r + 0.4, () =>
            own(
              Promise.all(this.light(c, l => l.startsWith(`day-${t}+`))).then(() => {
                c.have.add(`${t}+`);
                if (this.world.light.doors.some(d => d.open > 0) || this.world.light.shaded.some(s => s.shut > 0))
                  c.late = true;
              }),
            ),
          );
      lamps(r + 0.6, false);
      if (tier < 2) lamps(r + 1, true);
    }
    return best;
  }

  private settled(time: string) {
    if (this.around.every(c => c.have.has(time))) this.ready.add(time);
  }

  /** Rooms whose light has to be right before the time of day changes. */
  get around() {
    return [...this.world.chunks.values()].filter(c => c.state === 'here' && this.urgency(c).tier < 1);
  }

  /** Loads a place before a visitor jumps there. */
  async visit(eye: THREE.Vector3) {
    this.heading = { eye, zone: this.world.plan.zoneAt(eye) || this.world.plan.outside.name };
    const t = performance.now();
    const missing = () =>
      [...this.world.chunks.values()].some(
        c =>
          this.urgency(c).tier < 1 &&
          (c.state !== 'here' || !c.have.has(this.world.day.time.to) || this.unlit(c, false).size),
      );
    try {
      while (missing() && performance.now() - t < 10000) await pause(50);
    } finally {
      this.heading = null;
    }
  }

  /** Loads what is missing around the visitor, for as long as the page is open. Three things at a time, and pictures beside them. */
  background() {
    const work = async (job: () => { run: () => Promise<unknown> | null } | null) => {
      for (;;) {
        const run = job()?.run();
        if (run)
          await run.catch(e => {
            console.error('Part of the house did not load', e);
            return pause(5000);
          });
        else await pause(80);
      }
    };
    for (let i = 0; i < 3; i++) void work(() => this.next());
    for (let i = 0; i < 3; i++)
      void work(() => ({ run: () => this.world.materials.sharpen(this.world.quality.textures) }));
  }

  /** Everything that can be noticed from here has arrived. */
  get complete() {
    this.survey();
    return (
      !this.next() &&
      !this.world.day.time.next &&
      ![...this.world.chunks.values()].some(c => c.busy || c.state !== 'here') &&
      !this.world.materials.blurred &&
      !this.world.shaders.pending
    );
  }

  /** Waits for the light of a time of day in the rooms around. */
  async prepare(time: string) {
    do {
      this.world.day.time.next = time; // again and again, because the day may start its change in between and forget it
      await pause(50);
    } while (!this.world.day.lit_by(time));
    this.world.day.time.next = '';
  }

  /** Waits until everything around the visitor has arrived. */
  async arrived() {
    while (!this.complete) await pause(50);
  }
  since = 1;

  /** Finds out how close the visitor is to every material. */
  survey() {
    if (!this.world.materials) return;
    const eye = this.world.camera.position;
    const near = new Map<string, number>();
    if (this.listed !== shapes()) this.list();
    for (const { group, chunk, items } of this.sharpened) {
      const rank = chunk ? this.rank(chunk) : 0;
      if (rank > 1 || (!group.visible && !chunk)) continue;
      const more = chunk && chunk.zones.length && !chunk.zones.includes(this.world.view.zone) ? 3 : 0; // things in another room are seen through a door, from farther away than they are
      for (const { id, box, reach } of items) {
        const known = near.get(id) ?? Infinity;
        if (known <= more) continue;
        const d = box.distanceToPoint(eye) + more;
        if (d < known && d < reach * 2) near.set(id, d);
      }
    }
    this.world.materials.distances(near);
  }
  /** Everything with a picture that comes in a small and a sharp copy, and where it is. */
  private sharpened: {
    group: THREE.Object3D;
    chunk: Chunk | null;
    items: { id: string; box: THREE.Box3; reach: number }[];
  }[] = [];
  private listed = -1;

  private list() {
    this.listed = shapes();
    this.sharpened = this.world.scene.children
      .map(group => {
        const items: { id: string; box: THREE.Box3; reach: number }[] = [];
        group.traverse(o => {
          const m = o as THREE.Mesh;
          const id: string | undefined = m.isMesh ? (m.material as THREE.Material).userData?.id : undefined;
          const reach = id ? this.world.materials.reach(id) : 0;
          if (!id || !reach) return;
          let box = (m.userData.spot as Spot | undefined)?.box;
          if (!box) {
            if (!m.geometry.boundingBox) m.geometry.computeBoundingBox();
            box = m.geometry.boundingBox!.clone().applyMatrix4(m.matrixWorld);
          }
          items.push({ id, box, reach });
        });
        return { group, chunk: this.world.chunks.get(group.name) ?? null, items };
      })
      .filter(g => g.items.length);
  }
}
