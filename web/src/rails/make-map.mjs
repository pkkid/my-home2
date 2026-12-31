// Makes the map of the train game: our own choice of cities, joined to their neighbors by a rule, with lengths from the real distances. Tickets are worth the shortest way between their two cities.
// Everything follows from the places below and the seed, so change those and run it again. It writes web/server/rails-map.ts.
//   node web/src/rails/make-map.mjs [picture.svg]
import { writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const CITIES = [['Seattle', 47.6, -122.3], ['Spokane', 47.7, -117.4], ['Eugene', 44.05, -123.1], ['Boise', 43.6, -116.2], ['Reno', 39.5, -119.8], ['Sacramento', 38.6, -121.5], ['Los Angeles', 34.05, -118.25], ['San Diego', 32.7, -117.1], ['Tucson', 32.2, -110.9], ['Flagstaff', 35.2, -111.6], ['Provo', 40.2, -111.7], ['Billings', 45.8, -108.5], ['Bismarck', 46.8, -100.8], ['Cheyenne', 41.1, -104.8], ['Pueblo', 38.25, -104.6], ['Albuquerque', 35.1, -106.6], ['Amarillo', 35.2, -101.8], ['San Antonio', 29.4, -98.5], ['Houston', 29.8, -95.4], ['Wichita', 37.7, -97.3], ['Sioux Falls', 43.5, -96.7], ['Minneapolis', 45, -93.3], ['Des Moines', 41.6, -93.6], ['Marquette', 46.5, -87.4], ['Milwaukee', 43, -87.9], ['St. Louis', 38.6, -90.2], ['Memphis', 35.1, -90], ['Shreveport', 32.5, -93.7], ['Mobile', 30.7, -88], ['Birmingham', 33.5, -86.8], ['Louisville', 38.25, -85.8], ['Detroit', 42.3, -83], ['Knoxville', 36, -83.9], ['Tampa', 27.95, -82.5], ['Savannah', 32.1, -81.1], ['Richmond', 37.5, -77.4], ['Baltimore', 39.3, -76.6], ['Buffalo', 42.9, -78.9], ['Albany', 42.65, -73.75], ['Portland', 43.7, -70.3]];
const RAD = Math.PI / 180, DAYS = 47;
/** Albers' map of the country, as atlases use it: x and y from 0 to 1 and 0 to TALL. */
const n = (Math.sin(29.5 * RAD) + Math.sin(45.5 * RAD)) / 2, C = Math.cos(29.5 * RAD) ** 2 + 2 * n * Math.sin(29.5 * RAD), rho = f => Math.sqrt(C - 2 * n * Math.sin(f * RAD)) / n;
const flat = (lat, lon) => { const a = n * (lon + 96) * RAD, r = rho(lat); return [r * Math.sin(a), r * Math.cos(a) - rho(37.5)]; };
const raw = CITIES.map(([, a, b]) => flat(a, b)), N = CITIES.length, far = (a, b) => Math.hypot(raw[a][0] - raw[b][0], raw[a][1] - raw[b][1]);
let seed = DAYS; const dice = () => (seed = seed * 48271 % 2147483647) / 2147483647;
// Two cities are neighbors if no third one lies in the circle between them, made a bit smaller so that there is more than one way around. Lines that would run too close beside each other are left out
const all = []; for (let a = 0; a < N; a++) for (let b = a + 1; b < N; b++) { const d = far(a, b); if (d > 0.225) continue; const free = raw.every((p, i) => i === a || i === b || Math.hypot(p[0] - (raw[a][0] + raw[b][0]) / 2, p[1] - (raw[a][1] + raw[b][1]) / 2) > d * 0.43); if (free) all.push({ a, b, d }); }
all.sort((p, q) => p.d - q.d); const cross = (p, q) => { if ([q.a, q.b].includes(p.a) || [q.a, q.b].includes(p.b)) return false; const s = (i, j, k) => Math.sign((raw[j][0] - raw[i][0]) * (raw[k][1] - raw[i][1]) - (raw[j][1] - raw[i][1]) * (raw[k][0] - raw[i][0])); return s(p.a, p.b, q.a) !== s(p.a, p.b, q.b) && s(q.a, q.b, p.a) !== s(q.a, q.b, p.b); };
const angle = (o, i) => Math.atan2(raw[i][1] - raw[o][1], raw[i][0] - raw[o][0]), narrow = (p, q) => { for (const o of [p.a, p.b]) if (o === q.a || o === q.b) { const d = Math.abs(angle(o, p.a + p.b - o) - angle(o, q.a + q.b - o)); if (Math.min(d, 2 * Math.PI - d) < 0.5) return true; } return false; };
const lines = []; for (const e of all) if (!lines.some(l => cross(e, l) || narrow(e, l))) lines.push(e);
for (const l of lines) l.long = Math.max(1, Math.min(6, Math.round(l.d / 0.0265)));
// Double lines: where the most shortest ways pass, but not the longest ones
const ways = from => { const d = Array(N).fill(Infinity), via = Array(N).fill(-1), left = new Set(d.keys()); d[from] = 0; while (left.size) { const u = [...left].reduce((x, y) => d[y] < d[x] ? y : x); left.delete(u); lines.forEach((l, i) => { const v = l.a === u ? l.b : l.b === u ? l.a : -1; if (v >= 0 && d[u] + l.long < d[v]) { d[v] = d[u] + l.long; via[v] = i; } }); } return { d, via }; };
const tree = CITIES.map((_, i) => ways(i)); if (tree.some(t => t.d.some(v => v === Infinity))) throw Error('a city has no line'); lines.forEach(l => { l.busy = 0; }); for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) for (let at = j; at !== i;) { const l = lines[tree[i].via[at]]; l.busy++; at = l.a === at ? l.b : l.a; }
const ends = i => lines.filter(l => l.a === i || l.b === i).length, twice = new Set([...lines].sort((p, q) => q.busy - p.busy).slice(0, 18)); for (const l of lines) if (ends(l.a) < 2 || ends(l.b) < 2) twice.add(l);      // nobody can shut a city in at the end of a line
const routes = lines.flatMap(l => twice.has(l) ? [{ ...l, pair: 1 }, { ...l, pair: 2 }] : [{ ...l, pair: 0 }]);
// Colors: every color gets about the same number of cars, no two of the same color side by side or at one city if it can be helped. The rest is gray, mostly short
const cars = Array(8).fill(0), order = [...routes].sort((p, q) => q.long - p.long || dice() - 0.5), GRAY = 0.4; let gray = Math.round(routes.length * GRAY); for (const r of [...order].reverse()) { r.color = -1; if (r.long <= 3 && gray > 0 && dice() < 0.72) { r.color = 8; gray--; } }
for (const r of order) if (r.color < 0) { const near = c => routes.filter(q => q !== r && q.color === c && [q.a, q.b].some(v => v === r.a || v === r.b)).length; r.color = [...cars.keys()].sort((p, q) => cars[p] + near(p) * 5 - cars[q] - near(q) * 5)[0]; cars[r.color] += r.long; }
// Tickets: 30 pairs, a few long ones across the country and most of middle length, and every city at least once
const pairs = []; for (let i = 0; i < N; i++) for (let j = i + 1; j < N; j++) pairs.push({ a: i, b: j, worth: tree[i].d[j] }); const uses = Array(N).fill(0), tickets = [];
for (const [from, to, many] of [[19, 26, 6], [13, 18, 8], [9, 12, 9], [5, 8, 7]]) for (let k = 0; k < many; k++) { const fit = pairs.filter(p => p.worth >= from && p.worth <= to && !tickets.includes(p) && !tickets.some(q => [q.a, q.b].includes(p.a) && [q.a, q.b].includes(p.b))).map(p => ({ p, cost: uses[p.a] + uses[p.b] + dice() * 0.9 })).sort((x, y) => x.cost - y.cost); const { p } = fit[0]; tickets.push(p); uses[p.a]++; uses[p.b]++; }
const xs = raw.map(p => p[0]), ys = raw.map(p => p[1]), x0 = Math.min(...xs), wide = Math.max(...xs) - x0, y0 = Math.min(...ys), place = ([x, y]) => [+((x - x0) / wide).toFixed(4), +((y - y0) / wide).toFixed(4)];
const out = `// Made by web/src/rails/make-map.mjs. Change that and run it again, never this file.
/** Where a place in degrees is on this map, in the same measure as CITIES. */
export function project(lat: number, lon: number): [number, number] { const a = ${n} * (lon + 96) * Math.PI / 180, r = Math.sqrt(${C} - ${2 * n} * Math.sin(lat * Math.PI / 180)) / ${n}; return [(r * Math.sin(a) - ${x0}) / ${wide}, (r * Math.cos(a) - ${rho(37.5)} - ${y0}) / ${wide}]; }
/** Where it is on the map: 0 is the city farthest west and farthest north, and 1 the one farthest east. */
export const CITIES: readonly (readonly [name: string, x: number, y: number])[] = [
${CITIES.map(([name], i) => `  ['${name}', ${place(raw[i]).join(', ')}],`).join('\n')}
];
/** From city, to city, how many cars, which color (8: any), and 1 or 2 for the two lines of a double one. */
export const ROUTES: readonly (readonly [a: number, b: number, long: number, color: number, pair: number])[] = [
${routes.map(r => `  [${r.a}, ${r.b}, ${r.long}, ${r.color}, ${r.pair}],`).join('\n')}
];
/** From city, to city, and the points. */
export const TICKETS: readonly (readonly [a: number, b: number, points: number])[] = [
${tickets.map(q => `  [${q.a}, ${q.b}, ${q.worth}],`).join('\n')}
];
`; writeFileSync(join(dirname(fileURLToPath(import.meta.url)), '../../server/rails-map.ts'), out);
console.log(`${N} cities, ${lines.length} lines, ${routes.length} routes, cars by color ${cars}, gray ${routes.filter(r => r.color === 8).length}, lengths ${[1, 2, 3, 4, 5, 6].map(k => routes.filter(r => r.long === k).length)}, all cars ${routes.reduce((s, r) => s + r.long, 0)}, fewest lines at a city ${Math.min(...CITIES.map((_, i) => lines.filter(l => l.a === i || l.b === i).length))}`);
if (process.argv[2]) { const P = raw.map(p => place(p).map(v => 40 + v * 1200)), INK = ['#b3261e', '#d9701e', '#d8b400', '#2e8b3d', '#2166b5', '#7b3fa0', '#222', '#fff', '#999']; writeFileSync(process.argv[2], `<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="860"><rect width="1280" height="860" fill="#d8cfb4"/>${routes.map(r => { const [x, y] = P[r.a], [u, v] = P[r.b], d = Math.hypot(u - x, v - y), s = r.pair ? (r.pair * 2 - 3) * 5 : 0, nx = -(v - y) / d * s, ny = (u - x) / d * s; return `<path d="M${x + nx} ${y + ny}L${u + nx} ${v + ny}" stroke="${INK[r.color]}" stroke-width="8"/><text x="${(x + u) / 2 + 8}" y="${(y + v) / 2}" font-size="14">${r.long}</text>`; }).join('')}${P.map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="8" fill="#fff" stroke="#000"/><text x="${x + 9}" y="${y - 9}" font-size="16" font-weight="bold">${CITIES[i][0]}</text>`).join('')}</svg>`); }
