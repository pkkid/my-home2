// New things need shaders, and the browser takes a while to build each one. three.js waits for them, which stops the picture for seconds when a
// room comes into view. Here they are built in the background, a few per frame, and a thing shows up as soon as its shader is there.
import type * as THREE from 'three/webgpu';
import { changed, first, isStill, rests, steps } from './still';

/** What three.js has prepared for one thing in one kind of picture. */
interface Ready {
  it: any;
  changes: number;
  context: object;
  material: object;
  lights: object;
  target: unknown;
  pass: unknown;
  share: number;
  skip: number;
  steps: number;
  index: unknown;
  /** What it is made of, when all things get one material, as in the maps of the sun. */
  source: unknown;
  line: { pipeline?: object };
  gone: boolean;
  /** What it shares with others: the block of numbers of the picture. */
  block: object;
}

export class Warm {
  /** Shaders on their way. */
  pending = 0;
  /** Things left out since the last call of `begin`. */
  missed = 0;
  /** Waits for every shader, as three.js does. For tests and pictures. */
  patient = false;
  /** Milliseconds per frame for things that are drawn for the first time. */
  share = 6;
  /** Draws a thing only until it is ready. For the rehearsal. */
  once = false;
  private spent = 0;
  private arrived: (() => void)[] = [];
  private ready = new WeakMap<object, Ready[]>();

  /** scene: the house. Everything else, such as the picture on the screen, is drawn as usual. */
  constructor(renderer: THREE.WebGPURenderer, scene: THREE.Scene) {
    const r = renderer as any;
    const lines = r._pipelines;
    const direct = r._renderObjectDirect;
    let later = false;
    let fresh = false;
    const jobs: any = {
      push: (p: Promise<void>) => {
        this.pending++;
        void p.finally(() => {
          if (!--this.pending) for (const f of this.arrived.splice(0)) f();
        });
      },
    };
    lines.updateForRender = (o: any) => {
      if (lines.get(o).pipeline === undefined) fresh = true;
      lines.getForRender(o, later ? jobs : null);
      if (later && !lines.isReady(o)) this.missed++;
    };
    r._handleObjectFunction = r._renderObjectDirect = (...a: any[]) => {
      if (a[2] === scene && this.again(r, a)) return;
      if (a[2] !== scene || this.patient) {
        later = false;
        direct.apply(r, a);
        if (a[2] === scene) this.keep(r, a);
        return;
      }
      if (this.spent > this.share) {
        const o = r._objects.get(a[0], a[1], a[2], a[3], a[4], r._currentRenderContext, a[6], a[7]);
        if (lines.get(o).pipeline === undefined) {
          this.missed++;
          return;
        }
      }
      const t = performance.now();
      fresh = false;
      later = true;
      direct.apply(r, a);
      later = false;
      if (fresh) this.spent += performance.now() - t;
      this.keep(r, a);
    };
  }
  /** Three finds out for every thing in every picture what it prepared for it, and checks whether that still holds. For things that stand still the answer is kept. */
  private keep(r: any, a: any[]) {
    const [object, material, scene, camera, lights, , clipping, pass] = a;
    const context = r._currentRenderContext;
    if (r._currentRenderBundle || !rests(object) || !isStill(material)) return;
    let list = this.ready.get(object);
    if (!list) this.ready.set(object, (list = []));
    const target = r.getRenderTarget();
    const u = object.userData;
    let q = list.find(
      q =>
        q.context === context &&
        q.material === material &&
        q.source === r._currentSourceMaterial &&
        q.pass === pass &&
        q.lights === lights &&
        !q.gone,
    );
    if (!q) {
      const it = r._objects.get(object, material, scene, camera, lights, context, clipping, pass);
      if (!r._pipelines.isReady(it)) return;
      q = {
        it,
        context,
        material,
        source: r._currentSourceMaterial,
        lights,
        pass,
        line: r._pipelines.get(it),
        gone: false,
        block: this.block(it),
      } as Ready;
      const mine = q;
      const dispose = it.onDispose;
      it.onDispose = () => {
        mine.gone = true;
        dispose();
      };
      list = list.filter(o => !o.gone);
      list.push(q);
      this.ready.set(object, list);
    }
    q.changes = changed(material);
    q.target = target;
    q.share = u.share?.value ?? 1;
    q.skip = u.skip ?? 0;
    q.steps = steps(object);
    q.index = object.geometry.index;
  }
  /** Things with the same block need it set only once per picture, unless their shader does something first, like drawing a mirror. */
  private block(it: any) {
    const state = it.getNodeBuilderState();
    const own = it.getBindings().filter((g: any) => g.bindings[0]?.groupNode?.shared);
    return own.length === 1 && !state.updateBeforeNodes.length && !state.updateAfterNodes.length ? own[0] : state;
  }
  /** Only what belongs to the picture. The numbers of single things were set when something last changed. */
  private common(r: any, it: any) {
    const state = it.getNodeBuilderState();
    let list = this.numbers.get(state);
    if (!list) this.numbers.set(state, (list = state.updateNodes.filter((n: any) => n.getUpdateType() !== 'object')));
    const frame = r._nodes.getNodeFrameForRender(it);
    for (const n of list!) frame.updateNode(n);
  }
  private numbers = new WeakMap<object, any[]>();
  private again(r: any, a: any[]) {
    const object = a[0];
    const list = this.ready.get(object);
    if (!list || r._currentRenderBundle) return false;
    const material = a[1];
    const context = r._currentRenderContext;
    const u = object.userData;
    for (const q of list) {
      if (
        q.context !== context ||
        q.material !== material ||
        q.source !== r._currentSourceMaterial ||
        q.pass !== a[7] ||
        q.lights !== a[4] ||
        q.gone
      )
        continue;
      const { it } = q;
      if (
        q.changes !== changed(material) ||
        q.target !== r.getRenderTarget() ||
        q.share !== (u.share?.value ?? 1) ||
        q.skip !== (u.skip ?? 0) ||
        q.steps !== steps(object) ||
        q.index !== object.geometry.index ||
        it.geometry !== object.geometry ||
        it.version !== material.version ||
        it.clippingContext !== a[6] ||
        !q.line.pipeline ||
        !rests(object)
      )
        return false;
      if (this.once) return true;
      it.camera = a[3];
      it.drawRange = object.geometry.drawRange;
      it.group = a[5];
      if (first(q.block, r._nodes.nodeFrame.renderId)) {
        r._nodes.updateBefore(it);
        this.common(r, it);
        r._bindings.updateSharedForRender(it);
        r.backend.draw(it, r.info);
        r._nodes.updateAfter(it);
      } else r.backend.draw(it, r.info);
      return true;
    }
    return false;
  }
  /** Before every frame. */
  begin() {
    this.missed = this.spent = 0;
  }
  /** Calls back once all shaders that are on their way have arrived. */
  then(f: () => void) {
    if (this.pending) this.arrived.push(f);
    else f();
  }
}
