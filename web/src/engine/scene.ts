// What a packed scene says about itself, and how small test scenes are read as if they were a house with one room.
import type { TimeOfDay } from './sky';
import type { VolumeConfig } from './layers';
import type { Slope } from './reflections';
import type { Placement } from './plants';
import type { CardConfig } from './cards';
import type { LawnConfig } from './grass';
import type { OpeningConfig } from './openings';
import type { Lever, WaterConfig } from './water';
import type { BedConfig } from './bed';
import type { DartConfig } from './darts';
import type { CarryConfig } from './carry';
import type { FireConfig } from './fire';
import type { ContactConfig } from './contacts';
import type { CornConfig } from './corn';
import type { LadderConfig } from './ladder';
import type { SmallConfig } from './small';
import type { ToolConfig } from './tools';
import type { MowerConfig } from './mower';
import type { Gap } from './sight';

export interface Zone {
  indoor?: boolean;
  airy?: number;
  eye: number[];
  /** Outdoors: the places reflections are taken from. The one nearest to the visitor is used. */
  eyes?: number[][];
  bounds?: number[][];
  slope?: Slope;
  atlases?: string[];
  chunk?: string;
  closet?: boolean;
  mirror?: string;
  floors?: { plan: number[][]; low: number; high: number }[];
}
export interface Lamp {
  lumens: number;
  color: string;
  touch?: string[];
  radiance: number;
  on_at?: string[];
  /** Clear bulbs with a soft shimmer around them: how far it reaches, in meters. */
  halo?: number;
  tv?: boolean;
  room?: string;
  inside?: string;
  /** Comes on for so many seconds whenever this door starts to move. */
  with?: { door: string; seconds: number };
  /** It is a fire: where its flames are. */
  fire?: FireConfig;
}
/** Something where a visitor can make things: the bar, the grill. parts: what to look at for it. points: places on it, by name. */
export interface DoesConfig {
  what: string;
  item: string;
  room: string;
  at: number[];
  turn: number;
  size: number[];
  parts: string[];
  points: Record<string, number[]>;
  chunk?: string;
}
/** A houseplant to water. at: the middle of its underside. parts: its green, which droops. n: its number among the chore's own numbers. */
export interface TendConfig {
  item: string;
  n: number;
  room: string;
  at: number[];
  size: number[];
  parts: string[];
  chunk?: string;
}
/** Soap to wash with. at: its top. pump: what goes down when somebody takes some. */
export interface SoapConfig {
  item: string;
  room: string;
  at: number[];
  parts: string[];
  pump: Lever | null;
  chunk?: string;
}
/** Where the feet stand under a shower or in a tub, as a box. */
export interface BathConfig {
  item: string;
  room: string;
  low: number[];
  high: number[];
  chunk?: string;
}
/** One plate with its levers. part: the lever that tips, press: by how many degrees. It runs lamps or a ceiling fan. */
export interface Switch {
  id: string;
  room: string;
  parts: string[];
  levers: { part: string | null; press: number; tilt?: number; lamps: string[]; fan?: string | null; say: string }[];
  chunk?: string;
}
export interface SeatConfig {
  item: string;
  name: string;
  eye: number[];
  way: number[];
  stand: number[];
  lying: boolean;
  swing?: string;
  slide?: number;
  pull?: number[] | null;
  parts: string[];
  chunk?: string;
}
export interface TvConfig {
  screen: string;
  lamp: string;
  center: number[];
  way: number[];
  remote?: string[];
  chunk?: string;
  room?: string;
}
/** A part of the house that is loaded and drawn by itself. */
export interface ChunkConfig {
  zones: string[];
  atlases: string[];
  mesh?: string;
}

export interface SceneConfig {
  id: string;
  start?: string;
  atlases: Record<string, number>;
  times: Record<string, TimeOfDay>;
  zones: Record<string, Zone>;
  probes: Record<string, VolumeConfig>;
  lamps: Record<string, Lamp>;
  chunks: Record<string, ChunkConfig>;
  /** For every zone, the zones that can be seen from it, and how much of the view they fill. */
  see: Record<string, Record<string, number>>;
  /** Doors on the way from one zone to another. */
  via?: Record<string, Record<string, string[]>>;
  zone_of?: Record<string, string>;
  /** Where every thing stands: x, y, height, and turn. */
  placed?: Record<string, number[]>;
  switches: Switch[];
  seats: SeatConfig[];
  opens: OpeningConfig[];
  water: WaterConfig[];
  carry: CarryConfig[];
  /** Things of the house that anybody can take. */
  small: SmallConfig[];
  /** The dark patches under loose things, and their pictures by name. */
  contacts?: ContactConfig[];
  pictures?: Record<string, string>;
  beds: BedConfig[];
  darts: DartConfig[];
  does: DoesConfig[];
  tend?: TendConfig[];
  soaps?: SoapConfig[];
  baths?: BathConfig[];
  tvs: TvConfig[];
  movers?: { object: string; axis: number[]; travel: number; chunk?: string }[];
  tv?: TvConfig;
  /** For the shades of a room, by the name of their light: how much daylight is left in every room once they are closed, how much of its color is kept (as in daylight_color), whether they cover all windows, so that no lamp shines out, and through which doors light still comes in, as shares of what is left. */
  covers?: Record<
    string,
    { left?: Record<string, number[]>; color?: number; all?: boolean; doors?: Record<string, number> }
  >;
  /** The holes between rooms, and between rooms and the yard. */
  gaps?: Gap[];
  /** The floors between the levels as boxes, for what can be seen indoors. */
  slabs?: number[][];
  /** The solid part of the house as boxes: x0, y0, z0, x1, y1, z1. What stands behind them is not drawn. */
  solid?: number[][];
  places?: { name: string; camera: string; floor?: string }[];
  daylight_color?: number;
  daylight_color_out?: number;
  clock?: Record<string, string>;
  /** What stops visitors unseen, in house coordinates: how far the yard goes, trunks as x, y, ground, and radius, loose triangles of steps, and beds that only the mower keeps out of. */
  stops?: {
    edge: number[][];
    trunks: number[][];
    steps: number[];
    beds?: number[][][];
    /** The edge of our own lot, and a place in front of the shed. */
    own?: number[][];
    out?: number[];
  };
  mower?: MowerConfig;
  ladder?: LadderConfig;
  corn?: CornConfig;
  /** The vacuum and the pressure washer. */
  tools: ToolConfig[];
  plants?: Placement[];
  woods?: CardConfig | CardConfig[];
  lawn?: LawnConfig;
  door?: { object: string; open_deg: number };
  cameras: Record<string, { eye: number[]; target: number[]; fov: number; out?: boolean }>;
  baked: { atlases: Record<string, Record<string, string>>; probes: Record<string, Record<string, string>> };
}

export function normal(c: any): SceneConfig {
  c.switches ??= [];
  c.seats ??= [];
  c.opens ??= [];
  c.water ??= [];
  c.carry ??= [];
  c.small ??= [];
  c.beds ??= [];
  c.darts ??= [];
  c.tools ??= [];
  c.tvs ??= c.tv ? [c.tv] : [];
  c.tv = c.tvs[0];
  for (const w of c.switches)
    if (!w.levers) {
      w.levers = [
        {
          part: w.lever,
          press: w.press ?? 0,
          tilt: w.press ? 0 : (w.tilt ?? 22),
          lamps: w.lamps,
          say: w.lamps.length > 1 ? 'lights' : 'light',
        },
      ];
      if (w.fan) w.levers.push({ part: w.fan_part ?? null, press: 0, lamps: [], fan: w.fan, say: '' });
    }
  if (c.chunks) return c;
  const all = Object.keys(c.zones);
  c.chunks = { [c.id]: { zones: all, atlases: Object.keys(c.atlases), mesh: 'scene.mesh' } };
  c.see = Object.fromEntries(all.map(z => [z, Object.fromEntries(all.map(q => [q, 1]))]));
  if (c.door)
    c.opens.push({
      id: 'open',
      say: 'door',
      room: '',
      start: 0,
      outdoors: true,
      parts: [{ object: c.door.object, type: 'hinge', axis: [0, 0, 1], travel: c.door.open_deg }],
    });
  for (const k of ['switches', 'seats', 'opens', 'tvs']) for (const q of c[k]) q.chunk = c.id;
  for (const z of all) c.zones[z].chunk = c.id;
  return c;
}
