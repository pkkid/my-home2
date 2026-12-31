// A small party for something big that is done, such as a whole mile: a strip of paper with a dry line, and paper bits unless the visitor wants less motion.
import { calm } from './engine/controls';

const COLORS = ['#e2574c', '#f2b63c', '#5fa463', '#4a86c5', '#f4f1ea', '#d987b5'];
/** Set by praise.ts, which has the strip. */
export const stage: { show: (title: string, line: string) => void } = { show: () => {} };

export function party(title: string, line: string) {
  stage.show(title, line);
  if (!calm) confetti();
}

/** Paper that falls through the picture for a few seconds. few: only a small burst from one place, over in a moment. */
export function confetti(few?: { x: number; y: number; color: string }) {
  const lasts = few ? 1.6 : 5.5;
  const thin = few ? 0.5 : 0.8;
  const c = document.createElement('canvas');
  const g = c.getContext('2d');
  if (!g) return;
  c.id = 'confetti';
  c.width = innerWidth;
  c.height = innerHeight;
  document.body.append(c);
  const r = (a: number, b: number) => a + Math.random() * (b - a);
  const big = Math.max(5, innerHeight / 130);
  const all = Array.from({ length: 170 }, (_, i) => {
    const s = i % 2 ? 1 : -1;
    return {
      x: innerWidth * (s > 0 ? -0.02 : 1.02),
      y: innerHeight * r(0.55, 0.8),
      u: s * innerWidth * r(0.12, 0.75),
      v: -innerHeight * r(0.55, 1.35),
      a: r(0, 6.3),
      w: r(-9, 9),
      f: r(0, 6.3),
      k: r(5, 11),
      wait: r(0, 0.35),
      wide: big * r(0.8, 1.4),
      long: big * r(1.2, 2.2),
      color: COLORS[i % COLORS.length],
    };
  });
  if (few) {
    all.length = 26;
    all.forEach((p, i) => {
      Object.assign(p, {
        x: few.x + r(-0.09, 0.09) * innerWidth,
        y: few.y,
        u: innerWidth * r(-0.42, 0.42),
        v: -innerHeight * r(0.15, 0.85),
        wait: 0,
      });
      if (i % 2) p.color = few.color;
    });
  }
  let last = performance.now();
  let age = 0;
  const step = (now: number) => {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    age += dt;
    g.clearRect(0, 0, c.width, c.height);
    if (age > lasts) {
      c.remove();
      return;
    }
    g.globalAlpha = Math.min(1, (lasts - age) / thin);
    for (const p of all) {
      if (age < p.wait) continue;
      p.u *= Math.exp(-1.7 * dt);
      p.v = p.v * Math.exp(-1.7 * dt) + innerHeight * 0.62 * dt;
      p.x += (p.u + Math.sin(age * 2.4 + p.f) * big * 5) * dt;
      p.y += p.v * dt;
      p.a += p.w * dt * 0.4;
      g.save();
      g.translate(p.x, p.y);
      g.rotate(p.a);
      g.scale(1, Math.cos(age * p.k + p.f));
      g.fillStyle = p.color;
      g.fillRect(-p.wide / 2, -p.long / 2, p.wide, p.long);
      g.restore();
    }
    requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
