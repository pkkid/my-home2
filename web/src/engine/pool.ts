// The water of the pool in the yard. It is drawn twice: first as colored glass that dims what lies below by how far the light goes through the water, with a net of light from the
// ripples, and then as a surface with the sky, the house, and the sun in it. The ripples are waves that are worked out here, so nothing repeats and nothing has to load.
import * as THREE from 'three/webgpu';
import { POOL } from '../house';
import { surfacePoint, toHouse } from './coords';
import type { Room, Spec } from './materials';
import type { Sky } from './sky';
import { tsl } from './tsl';
import type { Wind } from './wind';
const {
  Fn,
  cameraPosition,
  clamp,
  dot,
  exp,
  float,
  fwidth,
  length,
  max,
  mix,
  normalize,
  reflect,
  sin,
  smoothstep,
  vec2,
  vec3,
} = tsl;

/** The waves: how long in meters, how steep, and which way they run, in turns from the way of the wind. Short ones are slower, as in real water. */
const WAVES = [
  [2.3, 0.011, 0.05],
  [1.37, 0.013, -0.09],
  [0.83, 0.015, 0.14],
  [0.61, 0.014, -0.21],
  [0.41, 0.015, 0.27],
  [0.29, 0.014, -0.04],
  [0.19, 0.012, 0.36],
];
const G = 9.81;
const BEND = 1 / 1.33; // how much light turns on its way into water
const SHINE = 0.02; // what water mirrors when one looks straight down
const TAU = Math.PI * 2;
/** How much of the light is swallowed in one meter, for each color, unless the material says it. */
const CLEAR = [0.42, 0.09, 0.05];
/** What small things in the water send back of the light that gets in. */
const MILK = [0.004, 0.034, 0.042];

/** Whether something made of this material and as large as this is a pool. size: in house axes. */
export const isPool = (material: string, indoor: boolean, size: THREE.Vector3) =>
  !indoor && (material === 'water-pool' || material === 'liquid-water') && size.x > 2 && size.z > 2 && size.y < 0.3;

/** The depth of the water at a place, as in rooms/outside/outground.py: a level shallow end, a slope, and a level deep end. */
const deep = (at: any) => {
  const [ax, ay, a] = POOL.shallow;
  const [bx, by, b] = POOL.deep;
  const way = new THREE.Vector2(bx - ax, by - ay);
  const along = dot(at.sub(vec2(ax, ay)), vec2(way.x, way.y)).div(way.lengthSq());
  return mix(float(a), float(b), smoothstep(0.3, 0.82, along));
};

/** Its time stands still for visitors who asked for less motion. */
const flows = (wind: Wind) => wind.time.mul(tsl.step(0.5, wind.amount));

/** The slope of the water in x and y, and how much of it is too fine to be drawn from here. */
const ripples = (at: any, wind: Wind) => {
  const time = flows(wind);
  const gust = wind.strength(vec2(at.x, at.y.negate())).mul(0.7).add(0.55);
  const pixel = length(fwidth(at)).toVar();
  const first = Math.atan2(-wind.dir.value.y, wind.dir.value.x);
  // The waves bend a little around each other, or they would stand in straight rows.
  const bent = at
    .add(vec2(sin(at.y.mul(1.1).add(time.mul(0.23))), sin(at.x.mul(0.9).sub(time.mul(0.19)))).mul(0.16))
    .toVar();
  let slope: any = vec2(0);
  let lost: any = float(0);
  WAVES.forEach(([long, steep, turn], i) => {
    const a = first + turn * TAU;
    const k = TAU / long;
    const way = vec2(Math.cos(a), Math.sin(a));
    const shown = smoothstep(0.45, 0.12, pixel.div(long));
    slope = slope.add(
      way.mul(
        sin(
          dot(bent, way)
            .mul(k)
            .sub(time.mul(Math.sqrt(G * k)))
            .add(i * 2.4),
        )
          .mul(steep)
          .mul(shown),
      ),
    );
    lost = lost.add(shown.oneMinus().mul(steep));
  });
  return { slope: slope.mul(gust).toVar(), lost: lost.mul(gust).toVar() };
};

/** The net of light on the floor of a pool, about 1 on average: a well known pattern of bent waves whose bright lines are where they meet. It repeats every 2 m, which nobody sees through ripples. */
const net = Fn(([at, time]: any[]) => {
  const p = at.div(2).fract().mul(TAU).sub(250).toVar();
  const q = p.toVar();
  const sum = float(0).toVar();
  for (let n = 1; n <= 4; n++) {
    const t = time
      .mul(0.6)
      .add(23)
      .mul(1 - 3.5 / n)
      .toVar();
    q.assign(p.add(vec2(t.sub(q.x).cos().add(t.add(q.y).sin()), t.sub(q.y).sin().add(t.add(q.x).cos()))));
    sum.addAssign(
      float(1).div(length(vec2(p.x.mul(0.005).div(q.x.add(t).sin()), p.y.mul(0.005).div(q.y.add(t).cos())))),
    );
  }
  return float(1.17).sub(sum.div(4).pow(1.4)).abs().pow(8).min(1.6).mul(1.1).add(0.72);
});

/** The two materials: what the mesh wears, and in userData.over what a copy of it wears right above. */
export function poolWater(s: Spec, room: Room, sky: Sky, wind: Wind) {
  const p = toHouse(surfacePoint);
  const view = normalize(toHouse(cameraPosition).sub(p)); // toward the eye
  const absorb = vec3(...((s.absorb_per_m ?? CLEAR) as [number, number, number]));
  const L = toHouse(sky.shadows.uDir);
  const sunny = () => sky.light.mul(sky.shadows.visibility(vec3(0, 1, 0), 0.01));
  /** How far a look goes through the water: down to the floor and at an angle, less than it seems from above. */
  const through = (V: any) => {
    const side = V.xy.mul(-BEND).toVar();
    const down = float(1).sub(dot(side, side)).max(0.1).sqrt().toVar();
    const spot = p.xy.add(side.div(down).mul(deep(p.xy))).toVar();
    const d = deep(spot).toVar();
    return { spot, d, path: d.div(down) };
  };

  const under: any = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
  under.isTint = true;
  under.blending = THREE.CustomBlending;
  under.blendSrc = THREE.DstColorFactor;
  under.blendDst = THREE.ZeroFactor;
  under.blendSrcAlpha = THREE.ZeroFactor;
  under.blendDstAlpha = THREE.OneFactor;
  under.colorNode = Fn(() => {
    const V = view.toVar();
    const { slope } = ripples(p.xy, wind);
    const { spot, d, path } = through(normalize(V.add(vec3(slope.mul(1.6), 0))));
    const left = exp(absorb.mul(path.add(d.mul(1.1))).negate());
    // Only the sun throws the net, and the deeper the floor, the softer it gets.
    const up = max(L.z, 0);
    const sun = dot(sunny(), vec3(0.2126, 0.7152, 0.0722))
      .mul(up)
      .toVar();
    const soft = dot(room.volume.irradiance(p, vec3(0, 0, 1)), vec3(0.2126, 0.7152, 0.0722));
    const share = sun.div(sun.add(soft).max(1e-6));
    const time = flows(wind);
    const fine = smoothstep(0.5, 0.08, length(fwidth(spot)));
    const light = mix(
      1,
      clamp(net(spot, time), 0.35, 2.4),
      share
        .mul(fine)
        .mul(exp(d.mul(-0.28)))
        .mul(0.7),
    );
    return left.mul(light).mul(1 - SHINE);
  })();
  under.opacityNode = float(1);

  const over: any = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
  over.isGlass = true;
  over.name = 'pool-surface';
  const seen = Fn(() => {
    const V = view.toVar();
    const { slope, lost } = ripples(p.xy, wind);
    const N = normalize(vec3(slope.negate(), 1)).toVar();
    const nv = clamp(dot(N, V), 0.02, 1).toVar();
    const shine = float(SHINE)
      .add(float(1 - SHINE).mul(float(1).sub(nv).pow(5)))
      .mul(mix(1, 0.8, smoothstep(0, 0.06, lost)))
      .toVar(); // far away the waves turn toward the eye, and mirror less than a flat surface
    const r = reflect(V.negate(), N).toVar();
    const way = vec3(r.x, r.z.abs().max(0.015), r.y.negate());
    const rough = clamp(lost.mul(2.4).add(0.03), 0, 0.35).toVar();
    const mirrored = room.probe.radiance(rough, way).rgb;
    // The sun, or the moon, as many small flashes on the ripples
    const sun = sunny().toVar();
    const H = normalize(L.add(V));
    const sharp = mix(1500, 90, smoothstep(0, 0.07, lost)).toVar();
    const flash = max(dot(N, H), 0)
      .pow(sharp)
      .mul(sharp.add(2).div(TAU))
      .mul(max(L.z, 0))
      .mul(SHINE + 0.03)
      .div(nv.mul(4))
      .min(6);
    const { path } = through(V);
    const inside = room.volume.irradiance(p, vec3(0, 0, 1)).add(sun.mul(max(L.z, 0)));
    const milk = vec3(...(MILK as [number, number, number]))
      .mul(inside)
      .mul(exp(path.mul(-0.7)).oneMinus());
    const light = mirrored.mul(shine).add(sun.mul(flash)).add(milk.mul(shine.oneMinus()));
    return tsl.vec4(light.div(shine), shine);
  })();
  over.colorNode = seen.rgb;
  over.opacityNode = seen.a;
  under.userData.over = over;
  return under as THREE.Material;
}

const LOW = 1;
const HIGH = 2.6; // how far the invisible wall around the pool goes below and above the water, in meters

/** The edge of the water as a wall nobody sees, in house coordinates, three corners after another: nobody walks into the pool. The edge is where a side belongs to one triangle alone. */
export function shore(mesh: THREE.Mesh) {
  const { geometry: g, matrixWorld } = mesh;
  const at = g.getAttribute('position');
  const corner = (i: number) => {
    const q = new THREE.Vector3().fromBufferAttribute(at, g.index ? g.index.getX(i) : i).applyMatrix4(matrixWorld);
    return [q.x, -q.z, q.y];
  };
  const name = (c: number[]) => c.map(v => Math.round(v * 1000)).join();
  const sides = new Map<string, { a: number[]; b: number[]; n: number }>();
  for (let i = 0; i + 2 < (g.index ?? at).count; i += 3) {
    const t = [corner(i), corner(i + 1), corner(i + 2)];
    t.forEach((a, k) => {
      const b = t[(k + 1) % 3];
      const key = [name(a), name(b)].sort().join('|');
      const s = sides.get(key);
      if (s) s.n++;
      else sides.set(key, { a, b, n: 1 });
    });
  }
  return [...sides.values()]
    .filter(s => s.n === 1)
    .flatMap(({ a, b }) => {
      const p = (c: number[], up: number) => [c[0], c[1], c[2] + up];
      return [p(a, -LOW), p(b, -LOW), p(b, HIGH), p(a, -LOW), p(b, HIGH), p(a, HIGH)].flat();
    });
}
