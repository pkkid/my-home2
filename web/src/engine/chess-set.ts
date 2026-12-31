// The pieces on the chess board, one by one. In the house they are joined into two shapes, so they are cut apart when somebody begins to play, and joined again when the pieces are back.
// Also what is drawn on the board, the soft shadows below the pieces, and the display of the chess clock.
import * as THREE from 'three/webgpu';
import { KING, KNIGHT, PAWN, from, Position, to } from '../../server/chess';
import { surfacePoint, toHouse } from './coords';
import { moved, touch } from './still';
import { reshape } from './flat';
import { tsl } from './tsl';
import type { World } from './world';

/** Of assets/chess-set-wood: how thick the board is, how wide a square, and the radius of every kind of piece, in meters. */
const THICK = 0.02;
const SQ = 0.0525;
const WIDE = [0, 0.0136, 0.0156, 0.0156, 0.0158, 0.0176, 0.0184];
const BESIDE = 0.273;
const GAP = 0.003;
const FACE = 0.0006;
const PIXELS = 64;
const BOARD = new THREE.Plane(new THREE.Vector3(0, 1, 0), -THICK);
const SOFT = 1.75; // how far the shadow below a piece reaches, in its own radius

/** Where every piece is after some moves. at: a square, or -1 - n for the nth one beside the board. The two last numbers in kinds may be queens that a pawn became. */
export interface Lay {
  at: number[];
  kinds: number[];
}
export function lay(moves: number[]): Lay {
  const p = new Position();
  const at: number[] = [];
  const kinds: number[] = [];
  const on: number[] = Array(64).fill(-1);
  const out: [number, number] = [0, 0];
  for (let s = 0; s < 64; s++)
    if (p.board[s]) {
      on[s] = at.length;
      at.push(s);
      kinds.push(p.board[s]);
    }
  const beside = (id: number) => {
    const c = kinds[id] > 0 ? 0 : 1;
    at[id] = -1 - out[c]++;
  };
  for (const m of moves) {
    const a = from(m);
    const b = to(m);
    const id = on[a];
    const kind = Math.abs(kinds[id]);
    const side = Math.sign(kinds[id]);
    const taken = on[b] >= 0 ? b : kind === PAWN && (a ^ b) & 7 ? b - 8 * side : -1;
    if (taken >= 0) {
      beside(on[taken]);
      on[taken] = -1;
    }
    on[a] = -1;
    on[b] = id;
    at[id] = b;
    if (kind === KING && Math.abs(a - b) === 2) {
      const rook = b > a ? b + 1 : b - 2;
      const mid = (a + b) / 2;
      on[mid] = on[rook];
      at[on[mid]] = mid;
      on[rook] = -1;
    }
    if (m >> 12) {
      const like = side * (m >> 12);
      let q = kinds.findIndex((k, i) => k === like && at[i] < 0);
      beside(id);
      if (q < 0) {
        q = kinds.length;
        kinds.push(like);
        at.push(0);
      } else {
        const c = side > 0 ? 0 : 1;
        const gone = at[q];
        out[c]--;
        at.forEach((v, i) => {
          if (v < gone && Math.sign(kinds[i]) === side) at[i]++;
        });
      }
      at[q] = b;
      on[b] = q;
    }
  }
  return { at, kinds };
}

interface Piece {
  mesh: THREE.Mesh;
  kind: number;
  at: number;
  from: THREE.Vector3;
  to: THREE.Vector3;
  t: number;
  wait: number;
  long: number;
  high: number;
  lift: number;
  /** How far it hangs beside its place, at the pointer. */
  off: THREE.Vector3;
}
interface Look {
  cursor: number;
  chosen: number;
  goals: number[];
  last: number;
  check: number;
}

export class ChessSet {
  /** 1: nothing moves. */
  still = true;
  readonly root = new THREE.Group();
  private pieces: Piece[] = [];
  private cut: { mesh: THREE.Mesh; whole: THREE.BufferAttribute; rest: THREE.BufferAttribute }[] = [];
  private shapes = new Map<number, THREE.BufferGeometry>();
  private out = false;
  private canvas = document.createElement('canvas');
  private g: CanvasRenderingContext2D;
  private marks: THREE.Mesh;
  private picture: THREE.CanvasTexture;
  private drawn = '';
  private soft: THREE.Mesh;
  private turned = false;
  private digits: { g: CanvasRenderingContext2D; picture: THREE.CanvasTexture; mesh: THREE.Mesh; said: string } | null =
    null;
  private rocker: { o: THREE.Object3D; rest: THREE.Quaternion; t: number } | null = null;

  constructor(
    private world: World,
    at: number[],
    private chunk: string,
  ) {
    const { root } = this;
    const kept = world.kept.get(chunk)!;
    const room = world.plan.roomAt(new THREE.Vector3(at[0], at[2] + 0.3, -at[1])) ?? world.plan.outside;
    root.position.set(at[0], at[2], -at[1]);
    root.rotation.y = THREE.MathUtils.degToRad(at[3]);
    root.name = 'chess';
    kept.group.add(root);
    root.updateMatrixWorld(true);
    this.split(kept.meshes, kept.shades);
    const flat = (wide: number, high: number, name: string, color: any, opacity: any) => {
      const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
      m.name = name;
      m.toneMapped = false;
      m.colorNode = color;
      m.opacityNode = opacity;
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(wide, high), m);
      mesh.name = name;
      mesh.userData.lively = true;
      return mesh;
    };
    const light = room.volume.irradiance(toHouse(surfacePoint), toHouse(tsl.normalWorldGeometry)).div(Math.PI);
    this.canvas.width = this.canvas.height = 8 * PIXELS;
    this.g = this.canvas.getContext('2d', { willReadFrequently: true })!;
    this.picture = new THREE.CanvasTexture(this.canvas);
    this.picture.colorSpace = THREE.SRGBColorSpace;
    this.picture.anisotropy = 8;
    const shown = tsl.texture(this.picture);
    this.marks = flat(8 * SQ, 8 * SQ, 'chess-marks', shown.rgb.mul(light), shown.a);
    this.marks.rotation.x = -Math.PI / 2;
    this.marks.position.y = THICK + FACE;
    this.marks.visible = false;
    root.add(this.marks);
    const n = 40;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 12), 3));
    g.setAttribute(
      'uv',
      new THREE.BufferAttribute(new Float32Array(Array.from({ length: n }, () => [0, 0, 1, 0, 1, 1, 0, 1]).flat()), 2),
    );
    g.setIndex(Array.from({ length: n }, (_, i) => [0, 2, 1, 0, 3, 2].map(q => q + i * 4)).flat());
    g.boundingBox = new THREE.Box3(new THREE.Vector3(-0.32, 0, -0.32), new THREE.Vector3(0.32, 0.05, 0.32));
    g.computeBoundingBox = () => {};
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 0.5);
    this.soft = flat(
      1,
      1,
      'chess-soft',
      tsl.vec3(0),
      tsl.smoothstep(1, (1 / SOFT) * 0.7, tsl.uv().sub(0.5).length().mul(2)).mul(0.42),
    );
    this.soft.geometry = g;
    this.soft.visible = false;
    root.add(this.soft);
    this.adopt(this.marks);
    this.adopt(this.soft);
    this.clock(flat, light);
    reshape();
  }
  private adopt(m: THREE.Mesh) {
    m.updateMatrixWorld(true);
    this.world.view.include(this.chunk, m);
  }

  /** Cuts the two joined shapes into 32 pieces, by the square every triangle stands on, and takes them out of the joined shadows of the room, too. */
  private split(meshes: THREE.Mesh[], shades: THREE.Mesh[]) {
    const back = this.root.matrixWorld.clone().invert();
    const v = new THREE.Vector3();
    const start = lay([]);
    const byId = new Map<number, THREE.Mesh>();
    const over = (g: THREE.BufferGeometry, m: THREE.Matrix4, i: number) => {
      v.fromBufferAttribute(g.getAttribute('position') as any, i).applyMatrix4(m);
      return v.y > THICK - 0.004 && v.y < 0.14 && Math.abs(v.x) < 4 * SQ && Math.abs(v.z) < 4 * SQ
        ? Math.floor(v.x / SQ + 4) + 8 * Math.floor(4 - v.z / SQ)
        : -1;
    };
    for (const mesh of [...meshes]) {
      const id = (mesh.material as THREE.Material).userData?.id;
      if (id !== 'wood-boxwood' && id !== 'wood-ebony') continue;
      const g = mesh.geometry;
      const ix = g.index!.array;
      const m = back.clone().multiply(mesh.matrixWorld);
      const sorted = new Map<number, number[]>();
      const rest: number[] = [];
      for (let i = 0; i < ix.length; i += 3) {
        const s = over(g, m, ix[i]);
        if (s < 0) rest.push(ix[i], ix[i + 1], ix[i + 2]);
        else {
          let l = sorted.get(s);
          if (!l) sorted.set(s, (l = []));
          l.push(ix[i], ix[i + 1], ix[i + 2]);
        }
      }
      if (!sorted.size) continue;
      const turn = new THREE.Matrix3().getNormalMatrix(m);
      for (const [s, list] of sorted) {
        const n = start.at.indexOf(s);
        if (n < 0) continue;
        const names = new Map<number, number>();
        const index = list.map(q => {
          let k = names.get(q);
          if (k === undefined) names.set(q, (k = names.size));
          return k;
        });
        const small = new THREE.BufferGeometry();
        const mid = [((s & 7) - 3.5) * SQ, THICK, (3.5 - (s >> 3)) * SQ];
        for (const [name, a] of Object.entries(g.attributes) as [string, THREE.BufferAttribute][]) {
          const size = a.itemSize;
          const data = new Float32Array(names.size * size);
          let k = 0;
          for (const q of names.keys()) {
            if (size === 3) {
              v.fromBufferAttribute(a, q);
              if (name === 'position') v.applyMatrix4(m);
              else if (name === 'normal') v.applyMatrix3(turn).normalize();
              data.set(name === 'position' ? [v.x - mid[0], v.y - mid[1], v.z - mid[2]] : [v.x, v.y, v.z], k);
            } else for (let c = 0; c < size; c++) data[k + c] = a.getComponent(q, c);
            k += size;
          }
          small.setAttribute(name, new THREE.BufferAttribute(data, size));
        }
        small.setIndex(new THREE.Uint16BufferAttribute(index, 1));
        small.computeBoundingBox();
        small.computeBoundingSphere();
        const one = new THREE.Mesh(small, mesh.material);
        one.name = `chess-${n}`;
        one.userData = { ...mesh.userData, name: one.name, lively: true };
        one.castShadow = one.receiveShadow = true;
        one.renderOrder = mesh.renderOrder;
        byId.set(n, one);
        this.shapes.set(start.kinds[n], small);
      }
      this.cut.push({
        mesh,
        whole: g.index!,
        rest: new (g.index!.constructor as any)(new (ix.constructor as any)(rest.length ? rest : [0, 0, 0]), 1),
      });
    }
    for (const mesh of shades) {
      const g = mesh.geometry;
      const box = g.boundingBox;
      if (!g.index || (box && !box.distanceToPoint(this.root.position))) {
        if (!g.index) continue;
      } else if (box && box.distanceToPoint(this.root.position) > 0.3) continue;
      const ix = g.index.array;
      const rest: number[] = [];
      for (let i = 0; i < ix.length; i += 3)
        if (over(g, back, ix[i]) < 0 || over(g, back, ix[i + 1]) < 0 || v.y < THICK + 0.001)
          rest.push(ix[i], ix[i + 1], ix[i + 2]);
      if (rest.length < ix.length)
        this.cut.push({
          mesh,
          whole: g.index,
          rest: new THREE.BufferAttribute(new (ix.constructor as any)(rest.length ? rest : [0, 0, 0]), 1),
        });
    }
    start.kinds.forEach((kind, i) => {
      const mesh = byId.get(i);
      if (!mesh) {
        console.warn('A chess piece is missing', i);
        return;
      }
      this.root.add(mesh);
      mesh.visible = false;
      this.adopt(mesh);
      mesh.userData.spot.pad = 0.03;
      const p = this.place(start.at[i], kind, start, i);
      mesh.position.copy(p);
      this.pieces.push({
        mesh,
        kind,
        at: start.at[i],
        from: p,
        to: p.clone(),
        t: 1,
        wait: 0,
        long: 1,
        high: 0,
        lift: 0,
        off: new THREE.Vector3(),
      });
    });
  }
  /** Shows the pieces one by one, or the joined ones. */
  private apart(on: boolean) {
    if (on === this.out) return;
    this.out = on;
    for (const { mesh, whole, rest } of this.cut) {
      mesh.geometry.setIndex(on ? rest : whole);
      moved(mesh);
    }
    for (const p of this.pieces) p.mesh.visible = on;
    this.soft.visible = on;
    this.world.sky.shadows.touch();
    reshape();
  }

  /** Where a piece stands, seen from white: x to the right, z toward white. */
  private place(at: number, kind: number, l: Lay, id: number) {
    const s = this.turned ? -1 : 1;
    if (at >= 0) return new THREE.Vector3(((at & 7) - 3.5) * SQ * s, THICK, (3.5 - (at >> 3)) * SQ * s);
    let along = -4.55 * SQ + WIDE[Math.abs(kind)];
    l.at.forEach((v, i) => {
      if (v < 0 && v > at && Math.sign(l.kinds[i]) === Math.sign(kind) && i !== id)
        along += 2 * WIDE[Math.abs(l.kinds[i])] + GAP;
    });
    const c = Math.sign(kind) * s;
    return new THREE.Vector3(BESIDE * c, 0.0004, along * c);
  }

  /** Puts everything where it belongs after these moves. quick: without showing how it got there. Null: back into the box, so to say. */
  show(moves: number[] | null, turned: boolean, quick: boolean) {
    const l = lay(moves ?? []);
    if (!moves && !this.out) return;
    this.apart(true);
    const spins = turned !== this.turned && !quick;
    this.turned = turned;
    for (let i = this.pieces.length; i < l.kinds.length; i++) {
      const like = this.pieces.find(p => p.kind === l.kinds[i])!;
      const mesh = new THREE.Mesh(this.shapes.get(l.kinds[i]), like.mesh.material);
      mesh.name = `chess-${i}`;
      mesh.userData = { ...like.mesh.userData, name: mesh.name, spot: undefined };
      mesh.castShadow = mesh.receiveShadow = true;
      this.root.add(mesh);
      const p = this.place(l.at[i], l.kinds[i], l, i);
      mesh.position.copy(p);
      this.adopt(mesh);
      mesh.userData.spot.pad = 0.03;
      this.pieces.push({
        mesh,
        kind: l.kinds[i],
        at: l.at[i],
        from: p,
        to: p.clone(),
        t: 1,
        wait: 0,
        long: 1,
        high: 0,
        lift: 0,
        off: new THREE.Vector3(),
      });
      reshape();
    }
    while (this.pieces.length > l.kinds.length) {
      this.pieces.pop()!.mesh.removeFromParent();
      reshape();
    }
    this.pieces.forEach((p, i) => {
      const goal = this.place(l.at[i], p.kind, l, i);
      const taken = l.at[i] < 0;
      p.at = l.at[i];
      p.mesh.rotation.y = turned ? Math.PI : 0;
      if (p.to.distanceTo(goal) < 1e-4 && !quick) return;
      p.from.copy(quick ? goal : p.mesh.position);
      p.to.copy(goal);
      if (quick) {
        p.t = 1;
        p.lift = 0;
        p.mesh.position.copy(goal);
        p.off.set(0, 0, 0);
        return;
      }
      p.off.set(0, 0, 0);
      const far = p.from.distanceTo(goal);
      const small = far < SQ * 0.9 && taken;
      p.t = 0;
      p.high = small ? 0.012 : taken || p.kind === KNIGHT || p.kind === -KNIGHT ? 0.105 : 0.035 + far * 0.12;
      p.long = 0.38 + far * 0.75;
      p.wait = spins ? 0 : taken || !moves ? 0 : 0.16;
      if (spins || !moves) {
        p.high = 0.03 + (i % 5) * 0.012;
        p.long = 0.9;
      }
    });
    this.still = quick;
    if (quick) this.settle();
    if (!moves && quick) this.apart(false);
  }
  /** Lifts a piece that somebody has chosen, and a little the one that a click would take. */
  lift(square: number, near = -1) {
    for (const p of this.pieces) p.lift = p.at < 0 ? 0 : p.at === square ? 1 : p.at === near ? 0.35 : 0;
    if (square < 0) this.hangs = null;
  }
  /** Where the chosen piece hangs, in the axes of the board, or null: above its place. */
  hang(at: THREE.Vector3 | null) {
    this.hangs = at;
  }
  private hangs: THREE.Vector3 | null = null;
  private up = new Map<Piece, number>();

  /** Moves what moves. Returns whether anything did. landed: called for every piece that comes down. */
  tick(dt: number, calm: boolean, landed: (at: THREE.Vector3, light: boolean) => void) {
    if (!this.out) return false;
    let any = false;
    for (const p of this.pieces) {
      const to = p.lift === 1 && p.t >= 1 ? this.hangs : null;
      const x = to ? to.x - p.to.x : 0;
      const z = to ? to.z - p.to.z : 0;
      const away = Math.hypot(x - p.off.x, z - p.off.z) > 2e-4;
      if (away) {
        const k = calm ? 1 : 1 - Math.exp(-dt * 22);
        p.off.x += (x - p.off.x) * k;
        p.off.z += (z - p.off.z) * k;
      } else if (!to) p.off.set(0, 0, 0);
      const was = this.up.get(p) ?? 0;
      const up = Math.abs(p.lift - was) < 0.01 ? p.lift : was + (p.lift - was) * (1 - Math.exp(-dt * 14));
      if (p.t >= 1 && up === was && !away) continue;
      any = true;
      this.up.set(p, up);
      if (p.t < 1) {
        if ((p.wait -= dt) <= 0) p.t = Math.min(1, p.t + dt / (calm ? 0.12 : p.long));
      }
      const k = p.t * p.t * (3 - 2 * p.t);
      p.mesh.position.lerpVectors(p.from, p.to, k);
      p.mesh.position.y += p.high * 4 * k * (1 - k) + 0.014 * up + Math.min(0.03, Math.hypot(p.off.x, p.off.z));
      p.mesh.position.x += p.off.x;
      p.mesh.position.z += p.off.z;
      p.mesh.updateMatrixWorld(true);
      if (p.t === 1 && p.from.distanceTo(p.to) > 1e-4) {
        p.from.copy(p.to);
        landed(p.mesh.getWorldPosition(new THREE.Vector3()), Math.abs(p.kind) === PAWN);
      }
    }
    if (any) {
      this.shadow();
      this.world.sky.shadows.touch();
    }
    this.still = !any;
    return any;
  }
  private settle() {
    for (const p of this.pieces) p.mesh.updateMatrixWorld(true);
    this.shadow();
    this.world.sky.shadows.touch();
  }
  /** After everything went back to where it always stands. */
  join() {
    this.apart(false);
    this.look(null);
  }
  private shadow() {
    const at = this.soft.geometry.getAttribute('position') as THREE.BufferAttribute;
    for (let i = 0; i < 40; i++) {
      const p = this.pieces[i];
      const { x, y, z } = p?.mesh.position ?? { x: 0, y: 0, z: 0 };
      const low = Math.abs(x) < 0.25 ? THICK : 0;
      const off = Math.max(0, y - low);
      const r = p && off < 0.02 ? WIDE[Math.abs(p.kind)] * SOFT * (1 - off * 20) : 0;
      [
        [-r, r],
        [r, r],
        [r, -r],
        [-r, -r],
      ].forEach(([a, b], k) => at.setXYZ(i * 4 + k, x + a, low + FACE * 1.5, z + b));
    }
    at.needsUpdate = true;
  }

  // ---------------------------------------------- what is drawn on the board

  look(l: Look | null) {
    const key = JSON.stringify([l, this.turned]);
    if (key === this.drawn) return;
    this.drawn = key;
    this.marks.visible = !!l;
    if (!l) return;
    const { g } = this;
    const P = PIXELS;
    g.clearRect(0, 0, 8 * P, 8 * P);
    const at = (s: number): [number, number] => {
      const q = this.turned ? 63 - s : s;
      return [(q & 7) * P, (7 - (q >> 3)) * P];
    };
    const fill = (s: number, c: string) => {
      if (s < 0) return;
      g.fillStyle = c;
      g.fillRect(...at(s), P, P);
    };
    if (l.last >= 0) for (const s of [from(l.last), to(l.last)]) fill(s, 'rgb(226 178 74 / 34%)');
    fill(l.check, 'rgb(205 52 30 / 55%)');
    fill(l.chosen, 'rgb(120 176 84 / 62%)');
    for (const s of l.goals) {
      const [x, y] = at(s);
      const taken = this.pieces.some(p => p.at === s);
      g.beginPath();
      if (taken) {
        g.strokeStyle = 'rgb(120 186 84 / 85%)';
        g.lineWidth = 6;
        g.arc(x + P / 2, y + P / 2, P * 0.42, 0, 7);
        g.stroke();
      } else {
        g.fillStyle = 'rgb(120 186 84 / 80%)';
        g.arc(x + P / 2, y + P / 2, P * 0.15, 0, 7);
        g.fill();
      }
    }
    if (l.cursor >= 0) {
      const [x, y] = at(l.cursor);
      g.strokeStyle = 'rgb(20 14 6 / 70%)';
      g.lineWidth = 9;
      g.strokeRect(x + 5, y + 5, P - 10, P - 10);
      g.strokeStyle = 'rgb(255 250 235)';
      g.lineWidth = 5;
      g.strokeRect(x + 5, y + 5, P - 10, P - 10);
    }
    this.picture.needsUpdate = true;
    touch(this.marks.material as THREE.Material);
  }

  // ---------------------------------------------- the clock

  private clock(flat: (w: number, h: number, name: string, color: any, opacity: any) => THREE.Mesh, light: any) {
    const o = this.world.objects.get('chess-clock/display');
    const r = this.world.objects.get('chess-clock/rocker');
    if (r) this.rocker = { o: r, rest: r.quaternion.clone(), t: 0 };
    if (!o) return;
    const c = document.createElement('canvas');
    c.width = 512;
    c.height = 112;
    const g = c.getContext('2d', { willReadFrequently: true })!;
    const picture = new THREE.CanvasTexture(c);
    picture.colorSpace = THREE.SRGBColorSpace;
    picture.anisotropy = 8;
    const shown = tsl.texture(picture);
    const mesh = flat(0.111, 0.0241, 'chess-time', shown.rgb.mul(light), shown.a);
    let face: THREE.Mesh | null = null;
    o.traverse(m => {
      if ((m as THREE.Mesh).isMesh) face ??= m as THREE.Mesh;
    });
    if (!face) return;
    const q = (face as THREE.Mesh).geometry;
    const p = q.getAttribute('position');
    const n = new THREE.Vector3();
    const mid = new THREE.Vector3();
    const v = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) mid.add(v.fromBufferAttribute(p as any, i));
    mid.divideScalar(p.count);
    n.fromBufferAttribute(q.getAttribute('normal') as any, 0).normalize();
    const right = new THREE.Vector3(1, 0, 0);
    const up = n.clone().cross(right).normalize();
    mesh.matrixAutoUpdate = false;
    mesh.matrix.makeBasis(right, up, n).setPosition(mid.addScaledVector(n, 0.0005));
    (face as THREE.Mesh).add(mesh);
    mesh.visible = false;
    this.adopt(mesh);
    this.digits = { g, picture, mesh, said: '' };
  }
  /** left: seconds of white and black, or null when nobody plays against the clock. runs: whose clock runs. set: what it shows instead while somebody sets it. */
  time(left: [number, number] | null, runs: number, dt: number, set: [string, string] | null = null) {
    const { digits: d, rocker: r } = this;
    if (r) {
      const goal = left && runs === 0 ? 1 : 0;
      if (r.t !== goal) {
        r.t += Math.sign(goal - r.t) * Math.min(Math.abs(goal - r.t), dt / 0.12);
        r.o.quaternion
          .copy(r.rest)
          .multiply(
            new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, -1), THREE.MathUtils.degToRad(-3.2) * r.t),
          );
        r.o.updateMatrixWorld(true);
        r.o.traverse(m => {
          if ((m as THREE.Mesh).isMesh) moved(m);
        });
      }
    }
    if (!d) return;
    const [a, b] = set ?? (left ? (this.turned ? [left[1], left[0]] : left).map(clockTime) : ['', '']);
    const said = a && `${a} ${b}`;
    if (said === d.said) return;
    d.said = said;
    d.mesh.visible = !!said;
    if (!said) return;
    const { g } = d;
    g.fillStyle = '#9aa391';
    g.fillRect(0, 0, 512, 112);
    g.fillStyle = '#1c211c';
    g.font = `600 ${set ? 60 : 78}px "DejaVu Sans Mono", ui-monospace, monospace`;
    g.textBaseline = 'middle';
    g.textAlign = 'center';
    g.fillText(a, 128, 60);
    g.fillText(b, 384, 60);
    g.fillRect(254, 14, 4, 84);
    d.picture.needsUpdate = true;
    touch(d.mesh.material as THREE.Material);
  }

  /** The square of the board that a ray points at, or -1. Pieces do not count: a tall one in front never takes the place of the square behind it. */
  square(ray: THREE.Ray) {
    const p = ray
      .clone()
      .applyMatrix4(this.root.matrixWorld.clone().invert())
      .intersectPlane(BOARD, new THREE.Vector3());
    return p ? this.at(p.x, p.z) : -1;
  }
  /** The square below a point of the board, or -1. */
  at(x: number, z: number) {
    const s = this.turned ? -1 : 1;
    const f = Math.floor((x * s) / SQ + 4);
    const r = Math.floor(4 - (z * s) / SQ);
    return f < 0 || f > 7 || r < 0 || r > 7 ? -1 : r * 8 + f;
  }
  middle(s: number) {
    const k = this.turned ? -1 : 1;
    return [((s & 7) - 3.5) * SQ * k, (3.5 - (s >> 3)) * SQ * k];
  }
}
export const clockTime = (s: number) => {
  const t = Math.max(0, Math.ceil(s));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`;
};
