// Mirrors that see each other. A mirror seen in another one shows a real picture too: one bounce, half the size, at most every second frame. After that comes the shine of the room, and on the lower levels right away.
//
// The second picture is drawn right after the first mirror and shows up in it one frame later. It is laid onto the glass the way it was seen then, so it does not swim while the visitor moves.
import * as THREE from 'three/webgpu';
import * as TSL from 'three/tsl';
import { pressing, spread } from './edges';
import type { Glance } from './materials';

const { positionWorld, uniform, vec2, vec3, vec4, mix, step } = TSL as any;
interface Picture {
  texture: THREE.Texture;
  at: THREE.Matrix4;
  pressed: number;
  frame: number;
}

export class Echo {
  private seen = new WeakMap<THREE.Camera, Picture>();
  private blank = new THREE.RenderTarget(1, 1, { type: THREE.HalfFloatType }).texture;
  private picture = (TSL as any).texture(this.blank);
  private at = uniform(new THREE.Matrix4());
  private drawn = uniform(0);
  private there = uniform(0);
  private second = uniform(0);
  mesh!: THREE.Mesh;
  out!: THREE.Vector3;
  constructor(
    private base: any,
    private draw: (f: any) => any,
    readonly eyes: Glance,
  ) {}

  /** What the mirror shows: its own picture, or while another mirror is being drawn, the second one. shine: the reflection of the room, where there is none. */
  color(first: any, shine: any) {
    const p = this.at.mul(vec4(positionWorld, 1)).toVar();
    const uv = vec2(p.x.div(p.w).mul(-0.5).add(0.5), p.y.div(p.w).mul(-0.5).add(0.5)); // counted from the top left, and the other way round, as every mirror picture
    return mix(
      first,
      mix(shine, spread(vec3(this.picture.sample(uv).rgb), this.drawn), this.there.mul(step(0, p.w))),
      this.second,
    );
  }

  hang(mesh: THREE.Mesh, out: THREE.Vector3) {
    this.mesh = mesh;
    this.out = out;
    mesh.onBeforeRender = (_r, _s, camera) => {
      const other = !!camera.userData.mirror;
      const p = other ? this.seen.get(camera) : undefined;
      this.second.value = other ? 1 : 0;
      this.there.value = p ? 1 : 0;
      if (p) {
        this.picture.value = p.texture;
        this.at.value.copy(p.at);
        this.drawn.value = p.pressed;
      }
    };
  }

  /** Draws what this mirror shows to somebody who looks at it by way of another one. */
  look(f: any, from: THREE.Camera, frame: number) {
    const { base } = this;
    const was = base.textureNode.value;
    const scale = base.resolutionScale;
    const had = base.hasOutput;
    let p = this.seen.get(from);
    if (!p) this.seen.set(from, (p = { texture: this.blank, at: new THREE.Matrix4(), pressed: 0, frame: 0 }));
    base.resolutionScale = 0.5;
    const pressed = pressing();
    this.draw({ scene: f.scene, camera: from, renderer: f.renderer, material: this.mesh.material });
    if (base.hasOutput) {
      p.texture = base.textureNode.value;
      p.at.multiplyMatrices(from.projectionMatrix, from.matrixWorldInverse);
      p.pressed = pressed;
      p.frame = frame;
    }
    base.textureNode.value = was;
    base.resolutionScale = scale;
    base.hasOutput = had;
  }
  /** How long ago that was. */
  age(from: THREE.Camera, frame: number) {
    return frame - (this.seen.get(from)?.frame ?? -1e6);
  }
  forget(from: THREE.Camera) {
    this.seen.delete(from);
  }
}

const frustum = new THREE.Frustum();
const m4 = new THREE.Matrix4();
const box = new THREE.Box3();
const eye = new THREE.Vector3();
const mid = new THREE.Vector3();
/** All mirrors that can see each other, room by room. */
export class Echoes {
  private rooms = new Map<string, Echo[]>();
  private frame = 0;
  private last = 0;
  add(zone: string, e: Echo, mesh: THREE.Mesh, out: THREE.Vector3) {
    e.hang(mesh, out);
    const all = this.rooms.get(zone) ?? [];
    all.push(e);
    this.rooms.set(zone, all);
    e.eyes.after = (f, camera) => this.after(zone, e, f, camera);
  }
  tick() {
    this.frame++;
  }
  /** A mirror was just drawn. The mirror in it that waited longest gets its turn. */
  private after(zone: string, e: Echo, f: any, camera: THREE.Camera) {
    if (this.frame - this.last < 2) return;
    let best: Echo | null = null;
    let longest = 0;
    frustum.setFromProjectionMatrix(
      m4.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse),
      camera.coordinateSystem,
    );
    eye.setFromMatrixPosition(camera.matrixWorld);
    for (const o of this.rooms.get(zone)!) {
      if (o === e) continue;
      const b = o.mesh.geometry.boundingBox!;
      const front = o.mesh.worldToLocal(mid.copy(eye)).sub(b.getCenter(new THREE.Vector3())).dot(o.out) > 0;
      if (!front || !frustum.intersectsBox(box.copy(b).applyMatrix4(o.mesh.matrixWorld))) {
        o.forget(camera);
        continue;
      }
      const age = o.age(camera, this.frame);
      if (age > longest) {
        longest = age;
        best = o;
      }
    }
    if (best) {
      this.last = this.frame;
      best.look(f, camera, this.frame);
    }
  }
}
