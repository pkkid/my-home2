// The light in the rooms: blending the baked layers, opening and closing doors and shades, the exposure, and the reflection probes.
import { ease } from './openings';
import * as THREE from 'three/webgpu';
import { type Weights, Atlas, ProbeVolume } from './layers';
import { DoorShade } from './doorshade';
import { type Shade, shades } from './covers';
import { ReflectionProbe } from './reflections';
import { LightTexture } from './lightcodec';
import { type World, type Chunk } from './world';

/** How much brighter embers glow than the flames above them, which spread their light over a larger space. */
const EMBERS = 8;

export class Lighting {
  constructor(readonly world: World) {}
  atlases = new Map<string, Atlas>();
  volumes = new Map<string, ProbeVolume>();
  stale = new Map<ReflectionProbe, { turns: number; since: number }>();
  frame = 0;
  private pictured = 0;

  /** New light for one light map, in place of what it had. */
  relight(atlas: string, layer: string, map: LightTexture) {
    this.atlases.get(atlas)?.add(layer, map);
    this.world.dirty = true;
  }

  /** How much moonlight takes the color away: only at night, not in a room that is dark by day. */
  get moon() {
    return (
      THREE.MathUtils.lerp(
        ...([this.world.day.time.from, this.world.day.time.to].map(n => +!!this.world.cfg.times[n].stars) as [
          number,
          number,
        ]),
        ease(this.world.day.time.k),
      ) *
      (1 - 0.85 * Math.max(0, ...[...this.world.halos.values()].map(h => h.near(this.world.camera.position))))
    );
  }
  /** How much of the light that is drawn is of the new time of day. It moves in steps. */
  mixed = 1;
  falls = 1;

  /** Day is hundreds of times brighter than night. Going down in even steps, its last bit would still outshine the night and then be gone at once, so the light falls by the same factor in every moment. */
  mix() {
    const k = ease(this.world.day.time.k);
    const r = this.falls;
    return Math.abs(r - 1) < 0.01 ? k : (1 - r ** k) / (1 - r);
  }
  /** How much the exposure changed with the time of day since somebody asked. This part comes at once, because the light does too. */
  shift = 1;

  shifted() {
    const s = this.shift;
    this.shift = 1;
    return s;
  }

  /** Exposure for a camera position, easing between indoors and outdoors is the caller's job. */
  exposureAt(p: THREE.Vector3) {
    const t = this.world.cfg.times;
    const inside = !!this.world.plan.roomAt(p);
    const k = this.mixed;
    // The light of two times is added, so while one goes over into the other the exposure follows their sum
    const blend = (of: (n: string) => number) =>
      THREE.MathUtils.lerp(of(this.world.day.time.from), of(this.world.day.time.to), k);
    const set = 1 / blend(n => 1 / t[n].exposure[inside ? 'in' : 'out']);
    const light = (this.world.plan.roomAt(p)?.volume.level ?? 0) + this.missed(this.world.plan.zoneAt(p));
    const usual = (n: string) => t[n].level;
    // The exposure is set for the living room. Eyes get most of the way used to a room that is darker or brighter, and less so in the dark.
    if (!light || !usual(this.world.day.time.from) || !usual(this.world.day.time.to)) return set;
    const dim = blend(n => usual(n)!) / light;
    const room = set * THREE.MathUtils.clamp(Math.min(dim, 10) ** 0.7 * Math.max(dim / 10, 1) ** 0.45, 0.25, 30);
    const { airy } = this.world.cfg.zones[this.world.plan.zoneAt(p)!];
    if (!airy) return room;
    return Math.exp(THREE.MathUtils.lerp(Math.log(room), -Math.log(blend(n => 1 / t[n].exposure.out)), airy)); // half outdoors, like the shed: the yard behind its door should not turn white
  }

  /** Eyes get used to a room with closed shades only in part, or it would look as bright as before. This much of the daylight that is kept out still counts for them. */
  private missed(zone: string) {
    const s = this.shaded.find(q => q.zone === zone && q.shut > 0);
    const volume = this.volumes.get(zone);
    if (!s || !volume) return 0;
    const left = this.world.cfg.covers?.[s.name]?.left?.[zone];
    let all = 0;
    for (const [layer, w] of this.current) if (layer.startsWith('day-')) all += volume.mean(layer) * w[1];
    return all * s.shut * (1 - (left?.[1] ?? 1)) * 0.6;
  }

  /** How far eyes open. In deep shade by day, such as the porch, more than in a dim room or at night, which should stay dark. */
  widest(p: THREE.Vector3) {
    return this.world.plan.roomAt(p) || this.world.cfg.times[this.world.day.time.to].stars ? 2 : 3.4;
  }

  /** White balance for a camera position. Outdoors a camera corrects only a little: night stays blue. */
  whiteAt(p: THREE.Vector3, to = new THREE.Vector3()) {
    const inside = !!this.world.plan.roomAt(p);
    const at = (n: string) =>
      new THREE.Vector3(
        ...(((inside ? this.world.cfg.times[n].white : this.world.cfg.times[n].white_out) ?? [1, 1, 1]) as [
          number,
          number,
          number,
        ]),
      );
    return to.copy(at(this.world.day.time.from)).lerp(at(this.world.day.time.to), ease(this.world.day.time.k));
  }

  /** How bright every light layer is, before doors are counted. */
  private weights() {
    const w: Weights = new Map();
    const k = (this.mixed = this.mix());
    const day = (n: string, s: number) => {
      if (s > 0) {
        const q = w.get(`day-${n}`);
        const v = (q?.[0] ?? 0) + s;
        w.set(`day-${n}`, [v, v, v]);
      }
    };
    day(this.world.day.time.from, 1 - k);
    day(this.world.day.time.to, k);
    for (const [n, l] of this.world.day.lamps) {
      const tv = this.world.cfg.lamps[n].tv ? this.world.day.screens.find(s => s.cfg.lamp === n)?.tv : null;
      const fire = this.world.fires.get(n);
      const c = l.color;
      const v = l.level * l.level * (fire?.flicker ?? 1);
      const e = this.world.cfg.lamps[n].radiance * v * (fire ? EMBERS : 1);
      if (v > 0)
        w.set(`lamp-${n}`, tv ? [tv.color.x * v, tv.color.y * v, tv.color.z * v] : [c.r * v, c.g * v, c.b * v]);
      if (tv) this.world.materials.glow(n, e, e, e);
      else this.world.materials.glow(n, c.r * e, c.g * e, c.b * e);
      this.world.halos.get(n)?.shine(c.r * v, c.g * v, c.b * v);
    }
    return w;
  }

  /** The same for one room: an open outside door adds its daylight, and light from another room fades as the door between them closes. Closets get
   * their daylight through their doors as well. inside: this is the light map of the insides, where the lamp of a closet shines whether its door is open or not. */
  private through(w: Weights, zone: string, has: (layer: string) => boolean, c: Chunk, inside = false) {
    const out: Weights = new Map();
    const dim = this.world.cfg.zones[zone].closet ? this.daylightIn(zone) : 1;
    const via = this.world.cfg.via?.[zone];
    const open = !this.world.cfg.zones[zone].indoor;
    for (const [layer, v] of w) {
      let name = layer;
      let k = 1;
      const day = layer.startsWith('day-');
      if (day && open) k = this.world.cfg.times[layer.slice(4)].natural ?? 1; // rooms keep theirs: it is so little that less would drown in the steps of the numbers
      if (day && !has(layer)) {
        const other = [...c.have][0];
        if (!other) continue;
        name = `day-${other}`;
      } // this time of day is still on its way
      if (day) k *= dim;
      const from = day ? '' : (this.world.cfg.zone_of?.[this.world.cfg.lamps[layer.slice(5)].room ?? ''] ?? '');
      if (!day && via && !(inside && this.world.cfg.zones[from]?.closet && c.zones.includes(from))) {
        for (const d of new Set(
          (via[from] ?? []).map(id => this.world.openings.find(o => o.cfg.id === id)?.name ?? id),
        ))
          k *= this.world.plan.gap(d);
      }
      if (!day && zone === this.world.plan.outside.name) {
        for (const s of this.shaded) if (s.zone === from && this.world.cfg.covers?.[s.name]?.all) k *= 1 - s.shut * 0.9;
      } // a lamp shines out through the windows
      let rest = k;
      const v0: [number, number, number] = [0, 0, 0];
      const put = (n: string, s: number, by = v) => {
        if (s) {
          const q = out.get(n) ?? [0, 0, 0];
          out.set(n, [q[0] + by[0] * s, q[1] + by[1] * s, q[2] + by[2] * s]);
        }
      };
      for (const d of this.doors)
        if (d.open > 0 && has(`${name}+${d.name}`)) {
          put(`${name}+${d.name}`, d.open * k);
          rest -= d.open * k;
        }
      const tone = [1, 1, 1];
      if (day)
        for (const s of this.shaded)
          if (s.shut > 0) {
            const c = this.world.cfg.covers?.[s.name];
            const l = `${name}+${s.name}`;
            if (has(l)) {
              put(l, s.shut * k * (zone === s.zone ? this.leak(c?.doors) : 1));
              rest -= s.shut * k;
              continue;
            }
            const left =
              c?.left?.[zone] ?? (this.world.cfg.zones[zone]?.mirror === s.zone ? c?.left?.[s.zone] : undefined);
            if (left)
              tone.forEach((_, i) => {
                tone[i] *= 1 - s.shut * (1 - left[i]);
              }); // no light for closed shades here, or not yet
          }
      v.forEach((_, i) => {
        v0[i] = v[i] * tone[i];
      });
      put(name, rest, v0);
    }
    return out;
  }
  doors: { name: string; open: number }[] = [];
  /** The shadows of room doors that stand open. */
  ajar = new DoorShade();
  /** The rooms with shades and curtains, and how far those are closed. */
  shaded: Shade[] = [];

  /** How much of the light in a room with closed shades is there now. Most of it comes through open doors. */
  private leak(doors: Record<string, number> = {}) {
    let k = 1;
    for (const [d, share] of Object.entries(doors)) k -= share * (1 - this.world.plan.gap(d));
    return k;
  }
  /** How much daylight gets into a closet: hardly any once all its doors are shut. */
  private daylightIn(closet: string) {
    const ways = (this.world.cfg.gaps ?? []).filter(g => g.a === closet || g.b === closet);
    const open = Math.max(0, ...ways.map(g => (g.door ? this.world.plan.gap(g.door) : 1)));
    return ways.length ? 0.02 + 0.98 * open : 1;
  }
  private current: Weights = new Map();

  compose(c: Chunk) {
    c.late = false;
    for (const a of c.atlases) {
      const atlas = this.atlases.get(a)!;
      const inside = !this.world.cfg.zones[a];
      const { zone: own } = this.world.view;
      const shut = inside && this.world.cfg.zones[own]?.closet && c.zones.includes(own); // who stands in a closet sees nothing else of this light map once the door is shut
      const zone = inside ? (shut ? own : c.zones[0]) : a;
      atlas.compose(
        this.world.renderer,
        this.through(this.current, zone, atlas.has, c, inside),
        a === zone
          ? {
              key: this.ajar.key(zone),
              draw: light =>
                this.ajar.draw(this.world.renderer, zone, light, () =>
                  (this.world.kept.get(c.id)?.meshes ?? []).filter(
                    m => (m.userData.atlas ?? m.parent?.userData.atlas) === a,
                  ),
                ),
            }
          : undefined,
      );
    }
    for (const z of c.zones)
      for (const v of [this.volumes.get(z)!, this.volumes.get(`${z}-open`)])
        if (v) v.compose(this.world.renderer, this.through(this.current, z, v.has, c));
  }

  /** Brings rooms up to date after the light changed: the visitor's own first, then what can be seen, then the rest, a little in every frame. */
  brighten(all = false) {
    if (!this.current.size) return;
    let left = all ? 99 : 1;
    const own = (c: Chunk) => c.zones.includes(this.world.view.zone);
    for (const c of this.world.chunks.values()) if (c.late && c.state === 'here' && own(c)) this.compose(c);
    for (const c of this.world.view.seen) if (c.late && left-- > 0) this.compose(c);
    if (!all && left > 0)
      for (const c of this.world.chunks.values())
        if (c.late && c.state === 'here') {
          this.compose(c);
          return;
        }
  }
  beat = 0;

  lagging() {
    for (const c of this.world.chunks.values()) if (c.late && c.state === 'here') return true;
    return false;
  }

  /** Adds the light up again. picture: only the TV changed, so reflections can follow at their leisure. */
  refresh(picture = false) {
    if (!picture) this.world.dirty = false;
    const names = new Set(this.world.openings.filter(o => o.cfg.outdoors).map(o => o.name));
    this.doors = [...names].map(name => ({ name, open: this.world.plan.gap(name) }));
    this.shaded = shades(this.world.openings, this.world.cfg.zone_of);
    this.current = this.weights();
    if (!picture) {
      this.world.sky.set(this.world.day.time.from, this.world.day.time.to, ease(this.world.day.time.k), this.mixed);
      if (this.world.sky.shadows.turned) this.world.sky.shadows.update(this.world.scene, this.world.camera);
    }
    for (const c of this.world.chunks.values()) c.late = true;
    this.brighten(this.world.shaders.patient);
    if (picture) {
      if (++this.pictured % 6 === 0) {
        const r = this.world.plan.roomAt(this.world.camera.position);
        if (r && !this.stale.has(r.probe)) this.stale.set(r.probe, { turns: 1, since: this.frame });
      }
      return;
    }
    if (this.world.day.time.k < 1 && this.beat % (this.world.day.slow ? 18 : 30)) return; // reflections follow more slowly while the day goes by
    for (const c of this.world.chunks.values())
      if (c.state === 'here')
        for (const p of c.mirrored)
          this.stale.set(p, {
            turns: this.world.loading.urgency(c).tier < 1 ? 3 : 1,
            since: this.stale.get(p)?.since ?? this.frame,
          }); // light bounces from shine to shine, so it takes three turns to settle. Far away nobody sees that
  }
  /** Takes the most outdated reflection picture in view again. One of its six sides per frame, and the visitor's own room comes first. */
  private taking: ReflectionProbe | null = null;
  /** How long frames take, in seconds. */
  lag = 0;
  pause = 0;

  capture() {
    this.frame++;
    if (!this.stale.size) return false;
    const inside = this.world.plan.roomAt(this.world.camera.position)?.probe;
    const here =
      inside ??
      this.world.plan.outside
        .probe /* in the yard, all windows show its picture, and while it gets dark an old one is far too bright */;
    const near = new Set([...this.world.view.seen].flatMap(c => c.mirrored));
    let best = this.taking && near.has(this.taking) && this.stale.has(this.taking) ? this.taking : null;
    let most = -1;
    if (!best)
      for (const [p, q] of this.stale) {
        if (!near.has(p)) continue;
        const age = (this.frame - q.since + 1) * (p === here ? (inside ? 3 : 15) : 1);
        if (age > most) {
          most = age;
          best = p;
        }
      }
    if (!best) return false;
    if (!this.world.shaders.patient && this.lag > 1 / 54 && this.frame % 4)
      return true; /* a smooth walk matters more than a fresh reflection */
    const q = this.stale.get(best)!;
    const done = this.reflect(best, this.world.shaders.patient);
    this.taking = done ? null : best;
    if (done) {
      q.since = this.frame;
      if (--q.turns <= 0) this.stale.delete(best);
    }
    return true;
  }

  /** Takes the reflection picture of one room, or one of its sides. Returns whether it is complete. */
  reflect(probe: ReflectionProbe, all: boolean) {
    const holes = this.world.day.screens.map(s => s.tv.hole);
    const was = holes.map(h => h.value);
    const { shaders } = this.world;
    const before = shaders.missed;
    // The picture is taken from the middle of that room, which sees other rooms than the visitor does.
    const see = this.world.cfg.see[probe.name] ?? {};
    const there = new Set(
      [...this.world.chunks.values()].filter(
        c => c.state === 'here' && c.zones.some(z => z === probe.name || z in see),
      ),
    );
    for (const c of there) if (c.late) this.compose(c);
    this.world.view.show(there);
    this.world.sky.disc.value = 0;
    for (const h of holes) h.value = 0;
    let done = true;
    shaders.missed = 0;
    this.world.gloss.without(() => {
      if (all) probe.update(this.world.renderer, this.world.scene);
      else done = probe.step(this.world.renderer, this.world.scene, () => !shaders.missed);
    });
    shaders.missed += before;
    this.world.sky.disc.value = 1;
    holes.forEach((h, i) => {
      h.value = was[i];
    });
    this.world.view.show(this.world.view.seen);
    return done;
  }

  dimming() {
    return this.world.camera && this.world.plan.roomAt(this.world.camera.position) ? 0.5 : 0;
  }

  /** Brings every reflection in view up to date at once. */
  settle() {
    const { shaders: warm } = this.world;
    const was = warm.patient;
    warm.patient = true;
    this.world.materials.shade.value = this.dimming();
    while (this.capture());
    warm.patient = was;
  }
}
