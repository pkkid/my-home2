// What the graphics card does for Block Party. Everything is plain WebGL 2, so the house's own renderer is not involved.
const HEAD = `#version 300 es
precision highp float; precision highp int;
uniform mat4 uView; uniform vec3 uEye; uniform float uTime, uBeat, uPower, uScroll; uniform vec3 uLeft, uRight, uLow, uHigh, uSunA, uSunB;
const float GROUND = -1.6;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + 1.), f.x), f.y); }
`;
const SKY = `
vec3 sky(vec3 d, float blur) {
  float h = max(d.y, 0.); vec3 c = mix(uLow * .55, uHigh * .5, smoothstep(0., .42, h)) + uLow * .9 * exp(-h * 8.);
  vec3 s = normalize(vec3(0, .2, -1)); float a = acos(clamp(dot(d, s), -1., 1.)), y = (d.y / max(-d.z, .01) - .2) / .23;
  float slit = mix(1., smoothstep(-blur - .06, blur + .06, abs(fract(y * 4.5 + .1) - .5) - .5 * smoothstep(.35, -1.1, y)), step(y, .35)), disc = smoothstep(.215 + blur * .2, .21 - blur * .2, a);
  vec3 sun = mix(uSunB, uSunA, smoothstep(-1., 1., y)); c += (disc * slit * .62 + .10 * exp(-a * 4.5) * (1. + .7 * uBeat * uPower)) * sun;
  if (blur < .1) { vec2 q = vec2(atan(d.x, -d.z), d.y) * 90., i = floor(q); float r = hash(i); c += step(.985, r) * smoothstep(.2, .0, length(fract(q) - .5)) * (.5 + .5 * sin(uTime * (1. + r * 3.) + r * 90.)) * smoothstep(.05, .3, h) * 1.4 * (1. - disc); }
  return c;
}
/** Trees and roofs far away, in front of the sky. */
vec3 far(vec3 d, vec3 c) { float a = atan(d.x, -d.z), r = .035 + .022 * noise(vec2(a * 14., 1.)) + .02 * noise(vec2(a * 47., 5.)) - .02 * exp(-a * a * 60.); return mix(c, uLow * .16, smoothstep(.003, -.003, d.y - r)); }
`;
const FOG = `vec3 fog(vec3 c, float dist) { return mix(uLow * .30, c, exp(-dist * .021)); }\n`;

export const SKY_V = `${HEAD}uniform mat4 uBack; out vec3 vWay; void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4. - 1.; vec4 a = uBack * vec4(p, 1, 1); vWay = a.xyz / a.w - uEye; gl_Position = vec4(p, 1, 1); }`;
export const SKY_F = `${HEAD}${SKY}in vec3 vWay; out vec4 o; void main() { vec3 d = normalize(vWay); o = vec4(far(d, sky(d, .004)), 1); }`;

export const GROUND_V = `${HEAD}out vec3 vAt; void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1); vAt = vec3(mix(-90., 90., p.x), GROUND, mix(6., -180., p.y)); gl_Position = uView * vec4(vAt, 1); }`;
export const GROUND_F = `${HEAD}${SKY}${FOG}uniform vec4 uFlash; uniform vec3 uFlashColor; in vec3 vAt; out vec4 o;
void main() {
  vec2 p = vec2(vAt.x, vAt.z - uScroll); float dist = length(vAt - uEye), side = abs(p.x), road = smoothstep(3.75, 3.7, side), far = exp(-dist * .05); vec3 d = normalize(vAt - uEye);
  float g = noise(p * 9.) * .5 + noise(p * 31.) * .5, wet = smoothstep(.35, .75, noise(p * vec2(.55, .3)));
  vec3 up = normalize(vec3((noise(p * 6.) - .5) * .1 * far, 1, (noise(p * 6. + 9.) - .5) * .16 * far)), r = reflect(d, up); r.y = abs(r.y); float f = .05 + .95 * pow(1. - max(dot(-d, up), 0.), 5.);
  vec3 c = mix(vec3(.004, .012, .009), vec3(.006, .006, .010) * (.6 + g * .8), road);
  vec2 q = abs(fract(p / 1.5) - .5) * 1.5; float grid = max(smoothstep(.03 + dist * .002, .0, .75 - q.x), smoothstep(.03 + dist * .002, 0., .75 - q.y)); c += (1. - road) * grid * mix(uLeft, uRight, step(0., p.x)) * (.10 + .22 * uBeat * uPower) * far;
  c += sky(r, .12) * f * mix(.08, mix(.35, .95, wet), road);
  float aw = .004 + dist * .0015, dash = smoothstep(.055 + aw, .055, side) * smoothstep(.5, .46, abs(fract(p.y / 4.) - .5) * 1.6); c = mix(c, vec3(.75, .6, .28) * .22, dash * .8);
  vec3 edge = mix(uLeft, uRight, step(0., p.x)); float e = abs(side - 3.7); c += edge * (exp(-e * 2.6) * .16 + exp(-e * 14.) * .3) * (.6 + .9 * uBeat * uPower) * mix(.5, 1., road);
  vec2 b = vAt.xz - uFlash.xz; c += uFlashColor * uFlash.w * .5 / (1. + dot(b, b) * .9);
  o = vec4(fog(c, dist), 1);
}`;

/** Blocks, houses, and everything else that is solid. */
export const SOLID_V = `${HEAD}layout(location=0) in vec3 aAt; layout(location=1) in vec4 aOut;
layout(location=2) in vec3 iAt; layout(location=3) in vec4 iTurn; layout(location=4) in vec3 iSize; layout(location=5) in vec4 iColor; layout(location=6) in vec4 iClip; layout(location=7) in vec2 iKind;
out vec3 vAt, vOut, vHere; flat out vec4 vColor, vClip; flat out vec2 vKind; flat out float vPart;
vec3 turn(vec4 q, vec3 v) { return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
void main() { vHere = aAt; vAt = iAt + turn(iTurn, aAt * iSize); vOut = turn(iTurn, normalize(aOut.xyz / iSize)); vColor = iColor; vClip = iClip; vKind = iKind; vPart = aOut.w; gl_Position = uView * vec4(vAt, 1); }`;
export const SOLID_F = `${HEAD}${FOG}in vec3 vAt, vOut, vHere; flat in vec4 vColor, vClip; flat in vec2 vKind; flat in float vPart; out vec4 o;
vec3 room(vec3 r) { float up = smoothstep(-.4, .9, r.y); vec3 c = mix(uLow * .5, uHigh * 2. + uLow * .5, up); c += uLeft * smoothstep(.55, .95, -r.x) * smoothstep(.5, .1, abs(r.y - .15)) * 1.6 + uRight * smoothstep(.55, .95, r.x) * smoothstep(.5, .1, abs(r.y - .15)) * 1.6; c += vec3(1.4) * smoothstep(.10, .04, abs(r.y - .62)) * step(0., r.z); return c; }
void main() {
  float cut = dot(vHere, vClip.xyz) + vClip.w; if (vClip.w < 5. && cut < 0.) discard;
  vec3 n = normalize(vOut), d = normalize(vAt - uEye), c = vColor.rgb; float dist = length(vAt - uEye);
  if (!gl_FrontFacing) { if (vKind.x > .5) { o = vec4(fog(uLow * .1, dist), 1); return; } o = vec4(c * 2.6 + .25, 1); return; }
  float f = .04 + .96 * pow(1. - max(dot(-d, n), 0.), 5.); vec3 r = reflect(d, n), e = room(r);
  if (vKind.x < .5) {                                         // a block: colored lacquer with a bright arrow
    vec3 a = abs(vHere) * 2.; float mid = a.x + a.y + a.z - max(a.x, max(a.y, a.z)) - min(a.x, min(a.y, a.z)), rim = smoothstep(.80, .97, mid);
    c = c * (.16 + .30 * max(dot(n, normalize(vec3(-.3, .8, .7))), 0.) + .22 * max(n.z, 0.)) + e * (f * .8 + .05) * mix(vec3(1), vColor.rgb, .4) + vColor.rgb * rim * .9;
    if (vHere.z > .3) { vec2 p = vHere.xy * 2.; float w = fwidth(p.y) * 1.2, s = abs(p.y - (.30 - abs(p.x) * .72)) - .17, k = smoothstep(w, -w, max(s, abs(p.x) - .60)), halo = exp(-max(max(s, abs(p.x) - .6), 0.) * 7.); c = mix(c * (1. - .35 * halo) + vColor.rgb * halo * .5, mix(vec3(1), vColor.rgb, .12) * 2.4 * vColor.a, k); }
    if (vClip.w < 5.) c += (vColor.rgb * 2. + .5) * smoothstep(.07, .0, cut);
    c *= vKind.y;
  } else if (vKind.x < 1.5) {                                 // a house
    float z = fract(vKind.y * 7.31 + vPart * .37); vec3 side = vAt.x < 0. ? uLeft : uRight;
    if (vPart < .5) c = c * (.009 + .012 * max(n.z, 0.)) * (.7 + .3 * step(.12, fract(vHere.y * 14.))) + side * (.004 + .012 * uBeat * uPower) + e * f * .03;
    else if (vPart < 1.5) c = c * .006 + e * f * .04; else if (vPart < 2.5) c = mix(vec3(1., .62, .28), vec3(.45, .75, 1.), step(.72, z)) * (z > .4 ? .38 + .3 * uBeat * uPower : .01); else c = side * .10;
  } else c = c * (.12 + .3 * max(n.y, 0.)) + e * (f * .5 + .012);      // the board under the visitor, the grips of the sabers
  o = vec4(vKind.x < .5 ? mix(fog(c, dist), c, .5) : fog(c, dist), 1);
}`;

/** Light with a direction: sabers, neon tubes, sparks. It always faces the visitor. */
export const LINE_V = `${HEAD}layout(location=0) in vec3 iA; layout(location=1) in vec3 iB; layout(location=2) in vec4 iColor; layout(location=3) in vec2 iWide; out vec2 vP; flat out float vLong; flat out vec4 vColor; flat out float vCore;
void main() {
  vec2 k = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.; vec3 mid = (iA + iB) * .5, l = iB - iA; float len = length(l), dist = length(mid - uEye), w = max(iWide.x, dist * .0022), dim = iWide.x / w; vec3 to = normalize(uEye - mid), ax = len > 1e-4 ? l / len : normalize(cross(vec3(0, 1, 0), to));
  vec3 s = cross(ax, normalize(uEye - (k.x < 0. ? iA : iB))); s = normalize(s + 1e-5); vec3 p = (k.x < 0. ? iA : iB) + ax * k.x * w + s * k.y * w; vP = vec2(k.x * (len * .5 / w + 1.), k.y); vLong = len * .5 / w; vColor = vec4(iColor.rgb * iColor.a * dim * exp(-dist * .012), 1); vCore = iWide.y; gl_Position = uView * vec4(p, 1);
}`;
export const LINE_F = `${HEAD}in vec2 vP; flat in float vLong; flat in vec4 vColor; flat in float vCore; out vec4 o;
void main() { float d = length(vec2(max(abs(vP.x) - vLong, 0.), vP.y)); if (d > 1.) discard; float soft = pow(1. - d, 2.2); vec3 c = vColor.rgb * soft; c = mix(c, vColor.rgb * smoothstep(.55, .25, d) * 1.3 + vec3(1.8) * smoothstep(.26, .10, d) + vColor.rgb * soft * .7, vCore); o = vec4(c, 0); }`;

export const TRAIL_V = `${HEAD}layout(location=0) in vec3 aAt; layout(location=1) in vec4 aColor; out vec4 vColor; void main() { vColor = aColor; gl_Position = uView * vec4(aAt, 1); }`;
export const TRAIL_F = `${HEAD}in vec4 vColor; out vec4 o; void main() { o = vec4(vColor.rgb * vColor.a, 0); }`;

/** Flat things: letters, panels, rings, and soft spots. */
export const FLAT_V = `${HEAD}layout(location=0) in vec3 iAt; layout(location=1) in vec3 iSide; layout(location=2) in vec3 iUp; layout(location=3) in vec4 iUv; layout(location=4) in vec4 iColor; layout(location=5) in vec4 iKind; out vec2 vUv, vP; flat out vec4 vColor, vKind; flat out vec2 vSize;
void main() { vec2 k = vec2(gl_VertexID & 1, gl_VertexID >> 1); vP = k * 2. - 1.; vUv = mix(iUv.xy, iUv.zw, vec2(k.x, 1. - k.y)); vColor = iColor; vKind = iKind; vSize = vec2(length(iSide), length(iUp)); gl_Position = uView * vec4(iAt + iSide * vP.x + iUp * vP.y, 1); }`;
export const FLAT_F = `${HEAD}uniform sampler2D uLetters; in vec2 vUv, vP; flat in vec4 vColor, vKind; flat in vec2 vSize; out vec4 o;
void main() {
  float a = 0.; vec3 c = vColor.rgb;
  if (vKind.x < .5) a = smoothstep(.12, .88, texture(uLetters, vUv).r);
  else if (vKind.x < 2.5) { vec2 q = abs(vP * vSize) - vSize + vKind.y; float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.) - vKind.y, w = fwidth(d); a = vKind.x < 1.5 ? smoothstep(w, -w, d) : smoothstep(w, -w, abs(d + vKind.z) - vKind.z) + .22 * exp(-abs(d + vKind.z) / vKind.z * .22) * step(d, 0.); }      // a panel, or only its frame
  else if (vKind.x < 3.5) { float r = length(vP), w = fwidth(r), t = atan(vP.x, vP.y) / 6.2832 + .5; t = fract(t + .5); a = smoothstep(w, -w, abs(r - .86) - .10) * (t < vKind.y ? 1. : .16); }      // a ring that fills up
  else { a = pow(max(0., 1. - length(vP)), 2.); }
  a *= vColor.a; if (a < .003) discard; o = vec4(c * a, a * vKind.w);
}`;

export const FULL_V = `#version 300 es
out vec2 vUv; void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.; vUv = p; gl_Position = vec4(p * 2. - 1., 0, 1); }`;
export const DOWN_F = `#version 300 es
precision highp float; uniform sampler2D uFrom; uniform vec2 uTexel; uniform float uFirst; in vec2 vUv; out vec4 o; vec3 t(float x, float y) { vec3 c = texture(uFrom, vUv + vec2(x, y) * uTexel).rgb; return uFirst > .5 ? min(c, 12.) / (1. + .25 * max(c.r, max(c.g, c.b))) : c; }
void main() { vec3 c = t(0., 0.) * .125 + (t(-1., -1.) + t(1., -1.) + t(-1., 1.) + t(1., 1.)) * .125 + (t(-2., -2.) + t(2., -2.) + t(-2., 2.) + t(2., 2.)) * .03125 + (t(-2., 0.) + t(2., 0.) + t(0., -2.) + t(0., 2.)) * .0625; o = vec4(c, 1); }`;
export const UP_F = `#version 300 es
precision highp float; uniform sampler2D uFrom; uniform vec2 uTexel; uniform float uGain; in vec2 vUv; out vec4 o; vec3 t(float x, float y) { return texture(uFrom, vUv + vec2(x, y) * uTexel).rgb; }
void main() { o = vec4((t(0., 0.) * 4. + (t(-1., 0.) + t(1., 0.) + t(0., -1.) + t(0., 1.)) * 2. + t(-1., -1.) + t(1., -1.) + t(-1., 1.) + t(1., 1.)) / 16. * uGain, 1); }`;
/** The picture as the lenses show it: glow, a darker rim, and an iris that opens when the headset is on. */
export const LAST_F = `#version 300 es
precision highp float; uniform sampler2D uScene, uGlow; uniform float uOpen, uHurt, uAspect, uTime, uGray; uniform vec3 uTint; in vec2 vUv; out vec4 o;
vec3 film(vec3 x) { x *= .78; return clamp(x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14), 0., 1.); }
void main() {
  vec2 p = vUv * 2. - 1.; float r2 = dot(p, p); vec2 s = p * r2 * .0011; vec3 c = vec3(texture(uScene, vUv + s).r, texture(uScene, vUv).g, texture(uScene, vUv - s).b), g = texture(uGlow, vUv).rgb; c += g * .30;
  c = mix(c, vec3(dot(c, vec3(.3, .5, .2))) * vec3(.7, .75, 1.), uGray); c = film(c); c += uTint * uHurt * smoothstep(.5, 1.7, r2) * .6; vec2 q = pow(abs(p) * vec2(.965, .95), vec2(7.)); float rim = pow(q.x + q.y, 1. / 7.); c *= smoothstep(1.03, .86, rim) * .35 + .65; c *= smoothstep(1.02, .985, rim);
  vec2 w = p * vec2(uAspect, 1.); float iris = length(w) / max(uAspect, 1.); c *= smoothstep(uOpen * 1.6, uOpen * 1.6 - .25, iris); c = pow(c, vec3(1. / 2.2)); c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.99, 78.23)) + uTime) * 43758.5) - .5) / 255.; o = vec4(c, 1);
}`;
