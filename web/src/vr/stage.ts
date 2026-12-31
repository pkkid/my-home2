// Draws Block Party. Every frame the game says what is there (blocks, lines of light, letters), and `show` puts it on the screen.
import * as S from './shaders';
import font from '../fonts/text.woff2';

export type V3 = [number, number, number];
export type Quat = [number, number, number, number];
export const add = (a: V3, b: V3, k = 1): V3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k],
  sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  mul = (a: V3, k: number): V3 => [a[0] * k, a[1] * k, a[2] * k],
  mix3 = (a: V3, b: V3, k: number): V3 => [
    a[0] + (b[0] - a[0]) * k,
    a[1] + (b[1] - a[1]) * k,
    a[2] + (b[2] - a[2]) * k,
  ];
export const long = (a: V3) => Math.hypot(...a),
  unit = (a: V3): V3 => {
    const l = long(a) || 1;
    return [a[0] / l, a[1] / l, a[2] / l];
  },
  cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const spin = (axis: V3, a: number): Quat => {
  const s = Math.sin(a / 2);
  const u = unit(axis);
  return [u[0] * s, u[1] * s, u[2] * s, Math.cos(a / 2)];
};
export const times = (a: Quat, b: Quat): Quat => [
  a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
  a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
  a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2],
];
export const turned = (q: Quat, v: V3): V3 => {
  const u: V3 = [q[0], q[1], q[2]];
  const c = cross(u, add(cross(u, v), v, q[3]));
  return add(v, c, 2);
};
const NONE: Quat = [0, 0, 0, 1];
const WHOLE = [0, 0, 0, 9];
/** The colors of a song: both hands, the sky from low to high, and the sun from top to bottom. */
export interface Look {
  left: V3;
  right: V3;
  low: V3;
  high: V3;
  sunA: V3;
  sunB: V3;
}
export interface Moment {
  time: number;
  beat: number;
  power: number;
  scroll: number;
  open: number;
  hurt: number;
  gray: number;
  eye: V3;
  yaw: number;
  pitch: number;
  roll: number;
  look: Look;
  flash: [number, number, number, number];
  flashColor: V3;
}

/** A list of numbers for the graphics card that grows when it has to. */
class Heap {
  a: Float32Array<ArrayBuffer>;
  n = 0;
  constructor(
    readonly size: number,
    room: number,
  ) {
    this.a = new Float32Array(size * room);
  }
  push(...v: number[]) {
    if (this.n + v.length > this.a.length) {
      const b = new Float32Array(this.a.length * 2);
      b.set(this.a);
      this.a = b;
    }
    this.a.set(v, this.n);
    this.n += v.length;
  }
  get count() {
    return this.n / this.size;
  }
}
interface Shape {
  from: number;
  count: number;
}
const PX = 104;
const WIDE = 2048;
const HIGH = 1024;
const SIGNS = Array.from({ length: 95 }, (_, i) => String.fromCharCode(32 + i)).join('') + '·×';

export class Stage {
  readonly gl: WebGL2RenderingContext;
  /** Width by height of the picture. */
  aspect = 16 / 9;
  /** How much is seen from the middle to the top and to the side, one meter away. */
  half = 0.76;
  get across() {
    return this.half * this.aspect;
  }
  private programs: Record<string, { p: WebGLProgram; at: Map<string, WebGLUniformLocation | null> }> = {};
  private vaos: Record<string, { vao: WebGLVertexArrayObject; buffer: WebGLBuffer }> = {};
  private shapes: Record<'block' | 'house' | 'box', Shape>;
  private solids: Record<'block' | 'house' | 'box', Heap> = {
    block: new Heap(20, 128),
    house: new Heap(20, 32),
    box: new Heap(20, 64),
  };
  private lines = new Heap(12, 1500);
  private trails = new Heap(7, 600);
  private flats = new Heap(21, 700);
  private front = new Heap(21, 300);
  private targets: { fb: WebGLFramebuffer; tex: WebGLTexture; w: number; h: number }[] = [];
  private many: { fb: WebGLFramebuffer; color: WebGLRenderbuffer; depth: WebGLRenderbuffer } | null = null;
  private hdr = true;
  private size = '';
  private letters: WebGLTexture;
  private marks = new Map<string, { u0: number; v0: number; u1: number; v1: number; wide: number }>();
  view = new Float32Array(16);
  private back = new Float32Array(16);

  constructor(
    readonly canvas: HTMLCanvasElement,
    private lite: boolean,
  ) {
    const gl = canvas.getContext('webgl2', {
      antialias: false,
      alpha: false,
      depth: false,
      powerPreference: 'high-performance',
    });
    if (!gl) throw new Error('no WebGL 2');
    this.gl = gl;
    this.hdr = !!gl.getExtension('EXT_color_buffer_float') || !!gl.getExtension('EXT_color_buffer_half_float');
    gl.getExtension('OES_texture_float_linear');
    const all: [string, string, string][] = [
      ['sky', S.SKY_V, S.SKY_F],
      ['ground', S.GROUND_V, S.GROUND_F],
      ['solid', S.SOLID_V, S.SOLID_F],
      ['line', S.LINE_V, S.LINE_F],
      ['trail', S.TRAIL_V, S.TRAIL_F],
      ['flat', S.FLAT_V, S.FLAT_F],
      ['down', S.FULL_V, S.DOWN_F],
      ['up', S.FULL_V, S.UP_F],
      ['last', S.FULL_V, S.LAST_F],
    ];
    const made = all.map(([name, v, f]) => {
      const p = gl.createProgram()!;
      for (const [kind, text] of [
        [gl.VERTEX_SHADER, v],
        [gl.FRAGMENT_SHADER, f],
      ] as const) {
        const s = gl.createShader(kind)!;
        gl.shaderSource(s, text);
        gl.compileShader(s);
        gl.attachShader(p, s);
      }
      gl.linkProgram(p);
      return [name, p] as const;
    }); // all at once, so that the browser can build them side by side
    for (const [name, p] of made) {
      if (!gl.getProgramParameter(p, gl.LINK_STATUS))
        throw new Error(
          `${name}: ${gl
            .getAttachedShaders(p)!
            .map(s => gl.getShaderInfoLog(s))
            .join(' ')} ${gl.getProgramInfoLog(p)}`,
        );
      this.programs[name] = { p, at: new Map() };
    }
    const { points, shapes } = models();
    this.shapes = shapes;
    const mesh = gl.createBuffer()!;
    gl.bindBuffer(gl.ARRAY_BUFFER, mesh);
    gl.bufferData(gl.ARRAY_BUFFER, points, gl.STATIC_DRAW);
    this.vaos.solid = this.layout([3, 4, 3, 4, 4, 2], 2, 1, () => {
      gl.bindBuffer(gl.ARRAY_BUFFER, mesh);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0);
      gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 28, 12);
    });
    this.vaos.line = this.layout([3, 3, 4, 2], 0, 1);
    this.vaos.trail = this.layout([3, 4], 0, 0);
    this.vaos.flat = this.layout([3, 3, 3, 4, 4, 4], 0, 1);
    this.vaos.none = { vao: gl.createVertexArray()!, buffer: mesh };
    this.letters = gl.createTexture()!;
  }
  private layout(parts: number[], first: number, step: number, more?: () => void) {
    const { gl } = this;
    const vao = gl.createVertexArray()!;
    const buffer = gl.createBuffer()!;
    gl.bindVertexArray(vao);
    more?.();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    const stride = parts.reduce((a, b) => a + b) * 4;
    let at = 0;
    parts.forEach((n, i) => {
      gl.enableVertexAttribArray(first + i);
      gl.vertexAttribPointer(first + i, n, gl.FLOAT, false, stride, at);
      gl.vertexAttribDivisor(first + i, step);
      at += n * 4;
    });
    gl.bindVertexArray(null);
    return { vao, buffer };
  }
  /** Paints all letters once. */
  async write() {
    const name = 'Party Text';
    const f = new FontFace(name, `url(${font})`, { weight: '500 600' });
    try {
      await f.load();
      document.fonts.add(f);
    } catch {
      /* the plain font does it too */
    }
    const c = document.createElement('canvas');
    c.width = WIDE;
    c.height = HIGH;
    const g = c.getContext('2d')!;
    g.fillStyle = '#000';
    g.fillRect(0, 0, WIDE, HIGH);
    g.fillStyle = '#fff';
    g.font = `600 ${PX}px "${name}", system-ui, sans-serif`;
    g.textBaseline = 'alphabetic';
    let x = 6;
    let y = 0;
    const row = PX * 1.3;
    const pad = 6;
    for (const s of SIGNS) {
      const w = g.measureText(s).width;
      if (x + w + pad * 2 > WIDE) {
        x = 6;
        y += row;
      }
      g.fillText(s, x + pad, y + PX);
      this.marks.set(s, { u0: x / WIDE, v0: y / HIGH, u1: (x + w + pad * 2) / WIDE, v1: (y + row) / HIGH, wide: w });
      x += w + pad * 2 + 4;
    }
    const { gl } = this;
    gl.bindTexture(gl.TEXTURE_2D, this.letters);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const e = gl.getExtension('EXT_texture_filter_anisotropic');
    if (e) gl.texParameterf(gl.TEXTURE_2D, e.TEXTURE_MAX_ANISOTROPY_EXT, 4);
  }

  // ------------------------------------------------ what is there

  solid(
    shape: 'block' | 'house' | 'box',
    at: V3,
    turn: Quat = NONE,
    size: V3 = [1, 1, 1],
    color: V3 = [1, 1, 1],
    {
      glow = 1,
      clip = WHOLE,
      kind = shape === 'block' ? 0 : shape === 'house' ? 1 : 2,
      more = 1,
    }: { glow?: number; clip?: number[]; kind?: number; more?: number } = {},
  ) {
    this.solids[shape].push(...at, ...turn, ...size, ...color, glow, ...clip, kind, more);
  }
  /** core: 1 has a white middle, like a saber. */
  line(a: V3, b: V3, wide: number, color: V3, bright = 1, core = 0) {
    this.lines.push(...a, ...b, ...color, bright, wide, core);
  }
  /** A sheet of light between two edges. */
  sheet(rows: { a: V3; b: V3; color: V3; k: number }[]) {
    for (let i = 1; i < rows.length; i++) {
      const p = rows[i - 1];
      const q = rows[i];
      const v = (at: V3, r: typeof p, k: number) => this.trails.push(...at, ...r.color, r.k * k);
      v(p.a, p, 0.05);
      v(p.b, p, 1);
      v(q.b, q, 1);
      v(p.a, p, 0.05);
      v(q.b, q, 1);
      v(q.a, q, 0.05);
    }
  }
  /** side, up: half the width and half the height. solid: 1 covers what is behind it, 0 only adds light. */
  flat(
    kind: 'panel' | 'frame' | 'ring' | 'spot',
    at: V3,
    side: V3,
    up: V3,
    color: V3,
    alpha: number,
    { round = 0, thick = 0.01, solid = 1, top = false } = {},
  ) {
    (top ? this.front : this.flats).push(
      ...at,
      ...side,
      ...up,
      0,
      0,
      1,
      1,
      ...color,
      alpha,
      { panel: 1, frame: 2, ring: 3, spot: 4 }[kind],
      round,
      thick,
      solid,
    );
  }
  /** How wide a line of letters is, for letters one meter high. */
  measure(text: string) {
    let w = 0;
    for (const c of text) w += this.marks.get(c)?.wide ?? 0;
    return w / PX;
  }
  /** side, up: directions. tall: the height of the letters in meters. */
  text(
    text: string,
    at: V3,
    tall: number,
    color: V3,
    alpha = 1,
    {
      place = 'middle',
      side = [1, 0, 0],
      up = [0, 1, 0],
      top = false,
      solid = 1,
    }: { place?: 'left' | 'middle' | 'right'; side?: V3; up?: V3; top?: boolean; solid?: number } = {},
  ) {
    const k = tall / PX;
    let x = place === 'left' ? 0 : -this.measure(text) * tall * (place === 'middle' ? 0.5 : 1);
    const to = top ? this.front : this.flats;
    for (const c of text) {
      const m = this.marks.get(c);
      if (!m) continue;
      const w = (m.u1 - m.u0) * WIDE * k;
      const h = (m.v1 - m.v0) * HIGH * k;
      if (c !== ' ')
        to.push(
          ...add(at, side, x + (m.wide * k) / 2),
          ...mul(side, w / 2),
          ...mul(up, h / 2),
          m.u0,
          m.v0,
          m.u1,
          m.v1,
          ...color,
          alpha,
          0,
          0,
          0,
          solid,
        );
      x += m.wide * k;
    }
  }

  // ------------------------------------------------ the picture

  private fit() {
    const { gl, canvas } = this;
    const k = Math.min(devicePixelRatio || 1, this.lite ? 1 : 1.5);
    const most = this.lite ? 1280 : 2560;
    const w0 = Math.max(2, Math.round(canvas.clientWidth * k));
    const h0 = Math.max(2, Math.round(canvas.clientHeight * k));
    const s = Math.min(1, most / Math.max(w0, h0));
    const w = Math.round(w0 * s);
    const h = Math.round(h0 * s);
    if (this.size === `${w}x${h}`) return;
    this.size = `${w}x${h}`;
    canvas.width = w;
    canvas.height = h;
    this.aspect = w / h;
    for (const t of this.targets) {
      gl.deleteFramebuffer(t.fb);
      gl.deleteTexture(t.tex);
    }
    if (this.many) {
      gl.deleteFramebuffer(this.many.fb);
      gl.deleteRenderbuffer(this.many.color);
      gl.deleteRenderbuffer(this.many.depth);
    }
    const inside = this.hdr ? gl.RGBA16F : gl.RGBA8;
    const kind = this.hdr ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE;
    this.targets = [];
    for (let i = 0; i < 7; i++) {
      const tw = Math.max(1, w >> i);
      const th = Math.max(1, h >> i);
      const tex = gl.createTexture()!;
      const fb = gl.createFramebuffer()!;
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texImage2D(gl.TEXTURE_2D, 0, inside, tw, th, 0, gl.RGBA, kind, null);
      for (const [n, v] of [
        [gl.TEXTURE_MIN_FILTER, gl.LINEAR],
        [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
        [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
        [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
      ])
        gl.texParameteri(gl.TEXTURE_2D, n, v);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
      this.targets.push({ fb, tex, w: tw, h: th });
    }
    const fb = gl.createFramebuffer()!;
    const color = gl.createRenderbuffer()!;
    const depth = gl.createRenderbuffer()!;
    const samples = Math.min(this.lite ? 2 : 4, gl.getParameter(gl.MAX_SAMPLES));
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.bindRenderbuffer(gl.RENDERBUFFER, color);
    gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, inside, w, h);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, color);
    gl.bindRenderbuffer(gl.RENDERBUFFER, depth);
    gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, gl.DEPTH_COMPONENT24, w, h);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, depth);
    this.many = { fb, color, depth };
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE && this.hdr) {
      this.hdr = false;
      this.size = '';
      this.fit();
    }
  }
  /** Where the visitor looks from. At least 1.45 m to each side must fit where the blocks are cut. */
  aim(m: Moment) {
    this.fit();
    this.half = Math.max(0.76, 0.93 / this.aspect);
    const n = 0.08;
    const f = 260;
    const h = this.half;
    const a = this.aspect;
    const q = times(times(spin([0, 1, 0], m.yaw), spin([1, 0, 0], m.pitch)), spin([0, 0, 1], m.roll));
    const x = turned(q, [1, 0, 0]);
    const y = turned(q, [0, 1, 0]);
    const z = turned(q, [0, 0, 1]);
    const e = m.eye;
    const t = (v: V3) => -(v[0] * e[0] + v[1] * e[1] + v[2] * e[2]);
    const sx = 1 / (h * a);
    const sy = 1 / h;
    const c = (f + n) / (n - f);
    const d = (2 * f * n) / (n - f);
    for (let i = 0; i < 3; i++) {
      this.view[i * 4] = x[i] * sx;
      this.view[i * 4 + 1] = y[i] * sy;
      this.view[i * 4 + 2] = z[i] * c;
      this.view[i * 4 + 3] = -z[i];
    }
    this.view.set([t(x) * sx, t(y) * sy, t(z) * c + d, -t(z)], 12);
    const at = (px: number, py: number): V3 => add(add(add(e, z, -1), x, px * h * a), y, py * h);
    const o = at(0, 0);
    const X = sub(at(1, 0), o);
    const Y = sub(at(0, 1), o);
    this.back.set([...X, 0, ...Y, 0, 0, 0, 0, 0, ...o, 1]); // from the screen back to a direction
  }
  /** Where a place is on the screen, from -1 to 1, or null behind the visitor. */
  spot(p: V3): [number, number] | null {
    const v = this.view;
    const w = v[3] * p[0] + v[7] * p[1] + v[11] * p[2] + v[15];
    return w <= 0.01
      ? null
      : [(v[0] * p[0] + v[4] * p[1] + v[8] * p[2] + v[12]) / w, (v[1] * p[0] + v[5] * p[1] + v[9] * p[2] + v[13]) / w];
  }
  private use(name: string, values: Record<string, number | readonly number[] | Float32Array> = {}) {
    const { gl } = this;
    const { p, at } = this.programs[name];
    gl.useProgram(p);
    for (const [k, v] of Object.entries(values)) {
      let u = at.get(k);
      if (u === undefined) at.set(k, (u = gl.getUniformLocation(p, k)));
      if (!u) continue;
      if (typeof v === 'number') gl.uniform1f(u, v);
      else if (v.length === 16) gl.uniformMatrix4fv(u, false, v);
      else if (v.length === 2) gl.uniform2fv(u, v);
      else if (v.length === 3) gl.uniform3fv(u, v);
      else gl.uniform4fv(u, v);
    }
  }
  private pour(name: string, h: Heap) {
    const { gl } = this;
    const v = this.vaos[name];
    gl.bindVertexArray(v.vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, v.buffer);
    gl.bufferData(gl.ARRAY_BUFFER, h.a.subarray(0, h.n), gl.DYNAMIC_DRAW);
    const n = h.count;
    h.n = 0;
    return n;
  }
  show(m: Moment) {
    const { gl } = this;
    const main = this.targets[0];
    const l = m.look;
    const world = {
      uView: this.view,
      uBack: this.back,
      uEye: m.eye,
      uTime: m.time,
      uBeat: m.beat,
      uPower: m.power,
      uScroll: m.scroll,
      uLeft: l.left,
      uRight: l.right,
      uLow: l.low,
      uHigh: l.high,
      uSunA: l.sunA,
      uSunB: l.sunB,
    };
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.many!.fb);
    gl.viewport(0, 0, main.w, main.h);
    gl.depthMask(true);
    gl.clearDepth(1);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.BLEND);
    gl.disable(gl.CULL_FACE);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    this.use('solid', world);
    for (const k of ['block', 'house', 'box'] as const) {
      const n = this.pour('solid', this.solids[k]);
      const s = this.shapes[k];
      if (n) gl.drawArraysInstanced(gl.TRIANGLES, s.from, s.count, n);
    }
    gl.bindVertexArray(this.vaos.none.vao);
    this.use('ground', { ...world, uFlash: m.flash, uFlashColor: m.flashColor });
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.depthMask(false);
    this.use('sky', world);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    let n = this.pour('line', this.lines);
    this.use('line', world);
    if (n) gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
    n = this.pour('trail', this.trails);
    this.use('trail', world);
    if (n) gl.drawArrays(gl.TRIANGLES, 0, n);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.letters);
    this.use('flat', world);
    n = this.pour('flat', this.flats);
    if (n) gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
    gl.disable(gl.DEPTH_TEST);
    n = this.pour('flat', this.front);
    if (n) gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.many!.fb);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, main.fb);
    gl.blitFramebuffer(0, 0, main.w, main.h, 0, 0, main.w, main.h, gl.COLOR_BUFFER_BIT, gl.NEAREST);
    gl.bindVertexArray(this.vaos.none.vao);
    gl.disable(gl.BLEND);
    const pass = (name: string, from: typeof main, to: typeof main, more: Record<string, number>) => {
      gl.bindFramebuffer(gl.FRAMEBUFFER, to.fb);
      gl.viewport(0, 0, to.w, to.h);
      gl.bindTexture(gl.TEXTURE_2D, from.tex);
      this.use(name, { uTexel: [1 / from.w, 1 / from.h], ...more });
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    const T = this.targets;
    for (let i = 1; i < T.length; i++) pass('down', T[i - 1], T[i], { uFirst: +(i === 1) });
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);
    for (let i = T.length - 1; i > 1; i--) pass('up', T[i], T[i - 1], { uGain: 0.62 });
    gl.disable(gl.BLEND);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, main.w, main.h);
    this.use('last', {
      uOpen: m.open,
      uHurt: m.hurt,
      uAspect: this.aspect,
      uTime: m.time % 10,
      uTint: [1, 0.08, 0.12],
      uGray: m.gray,
    });
    const { p } = this.programs.last;
    gl.uniform1i(gl.getUniformLocation(p, 'uScene'), 0);
    gl.uniform1i(gl.getUniformLocation(p, 'uGlow'), 1);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, main.tex);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, T[1].tex);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.activeTexture(gl.TEXTURE0);
  }
  close() {
    this.gl.getExtension('WEBGL_lose_context')?.loseContext();
  }
}

/** Three shapes: a block with round edges, a small house, and a plain box. Each point has a place, a direction, and which part it belongs to. */
function models() {
  const out: number[] = [];
  const shapes = {} as Record<'block' | 'house' | 'box', Shape>;
  const tri = (part: number, ...p: [V3, V3][]) => {
    for (const [at, n] of p) out.push(...at, ...n, part);
  };
  const quad = (part: number, a: [V3, V3], b: [V3, V3], c: [V3, V3], d: [V3, V3]) => {
    tri(part, a, b, c);
    tri(part, a, c, d);
  };
  const make = (name: keyof typeof shapes, f: () => void) => {
    const from = out.length / 7;
    f();
    shapes[name] = { from, count: out.length / 7 - from };
  };
  const rounded = (r: number) => {
    const steps = [-1, -1 + r * 0.25, -1 + r * 0.6, -1 + r, 1 - r, 1 - r * 0.6, 1 - r * 0.25, 1];
    for (let f = 0; f < 6; f++) {
      const a = f >> 1;
      const s = f & 1 ? 1 : -1;
      const point = (u: number, v: number): [V3, V3] => {
        const p = [0, 0, 0] as V3;
        p[a] = s;
        p[(a + 1) % 3] = u * s;
        p[(a + 2) % 3] = v;
        const c = p.map(x => Math.max(r - 1, Math.min(1 - r, x))) as V3;
        const n = unit(sub(p, c));
        return [mul(add(c, n, r), 0.5), n];
      };
      for (let i = 0; i < 7; i++)
        for (let j = 0; j < 7; j++)
          quad(
            0,
            point(steps[i], steps[j]),
            point(steps[i + 1], steps[j]),
            point(steps[i + 1], steps[j + 1]),
            point(steps[i], steps[j + 1]),
          );
    }
  };
  make('block', () => rounded(0.16));
  make('box', () => rounded(0.03));
  make('house', () => {
    // 7 wide, 6 deep, the front looks along +Z, the ground at 0
    const face = (part: number, ...p: V3[]) => {
      const n = unit(cross(sub(p[1], p[0]), sub(p[2], p[0])));
      for (let i = 2; i < p.length; i++) tri(part, [p[0], n], [p[i - 1], n], [p[i], n]);
    };
    const W = 3.5;
    const D = 3;
    const H = 3;
    const P = 5.2;
    const O = 0.35;
    face(0, [-W, 0, D], [W, 0, D], [W, H, D], [0, P, D], [-W, H, D]);
    face(0, [W, 0, -D], [-W, 0, -D], [-W, H, -D], [0, P, -D], [W, H, -D]);
    face(0, [W, 0, D], [W, 0, -D], [W, H, -D], [W, H, D]);
    face(0, [-W, 0, -D], [-W, 0, D], [-W, H, D], [-W, H, -D]);
    const k = (O * (P - H)) / W;
    face(1, [W + O, H - k, D + O], [W + O, H - k, -D - O], [0, P + 0.12, -D - O], [0, P + 0.12, D + O]);
    face(1, [-W - O, H - k, -D - O], [-W - O, H - k, D + O], [0, P + 0.12, D + O], [0, P + 0.12, -D - O]);
    const pane = (part: number, x: number, y: number, w: number, h: number) =>
      face(
        part,
        [x - w, y - h, D + 0.03],
        [x + w, y - h, D + 0.03],
        [x + w, y + h, D + 0.03],
        [x - w, y + h, D + 0.03],
      );
    pane(2, -2.1, 1.6, 0.6, 0.65);
    pane(2, 2.1, 1.6, 0.6, 0.65);
    pane(2, 0, 3.6, 0.5, 0.45);
    pane(3, 0, 1.05, 0.48, 1.05);
  });
  return { points: new Float32Array(out), shapes };
}
