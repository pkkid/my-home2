// The visitor's own character, for mirrors and shadows, and everybody else in the house.
import * as THREE from 'three/webgpu';
import { PEOPLE } from './engine/people';
import type { Player } from './engine/player';
import { pose, state, type Share } from './engine/share';
import type { Together } from './engine/together';
import type { World } from './engine/world';
import type { Signs } from './signs';
import type { VoiceChat } from './voice';
import type { Woes } from './woes';

interface Parts {
  world: World;
  player: Player;
  signs: Signs | null;
  link: Together | null;
  share: Share | null;
  voice: VoiceChat | null;
  woes: Woes | null;
}

export class Company {
  constructor(private parts: Parts) {}

  greet() {
    const { world, player, link } = this.parts;
    const { me } = world.crowd;
    if (!me || me.greeting.on || player.posture || world.carry.paired) return;
    world.crowd.greet();
    link?.wave();
  }

  /** What others see in the hand. */
  private get holds() {
    const { world } = this.parts;
    if (world.dartroom.darts?.state === 'out') return 'dart';
    if (this.bag) return 'bag';
    if (world.tool) return world.tool.cfg.kind;
    return world.ladder?.mine ? 'ladder' : (world.carry.held?.cfg.kind ?? '');
  }
  private get bag() {
    const { world } = this.parts;
    return !world.carry.held && !!world.corn?.game?.holding;
  }

  /** acts: whether this visitor just used something. */
  tick(dt: number, camera: THREE.Camera, acts: boolean) {
    const { world, player, signs, link, share, voice, woes } = this.parts;
    const { held } = world.carry;
    const me = pose(world, player, this.holds, held?.kind.portions ? world.carry.sipping : acts, woes?.shown);
    const way = player.seatNow?.way;
    share?.update(dt, me);
    voice?.tick(dt, camera.position);
    const others = this.others();
    const own = {
      ...state(world, me, way && Math.atan2(-way.x, -way.z)),
      sign: (link && signs?.sign(link.who)) ?? null,
      work: world.carry.pose,
      vr: world.headset.on,
      uke: world.recital.ukulele?.pose(world.who),
    };
    const roots = world.crowd.everybody().map(({ root }) => root);
    const seated = [...others, [world.who, own] as const].flatMap(([who, s]) => {
      const root = roots.find(r => r.name === PEOPLE[who]);
      return root ? [{ root, state: s }] : [];
    });
    world.swings.carry(seated, false);
    world.crowd.update(dt, own, held?.root ?? (this.bag ? world.corn!.sample(world.who) : null), others);
    world.swings.carry(seated, true);
  }

  private others() {
    const { link } = this.parts;
    const now = performance.now() / 1000;
    const all = new Map<number, ReturnType<typeof this.other>>();
    for (const [who, o] of link?.others ?? []) {
      const p = o.now(now);
      if (p) all.set(who, this.other(who, p));
    }
    return all;
  }
  private other(who: number, p: Parameters<typeof state>[1]) {
    const { world, signs, share } = this.parts;
    return {
      ...state(world, p),
      sign: signs?.sign(who) ?? null,
      uke: world.recital.ukulele?.pose(who),
      vr: share?.seatOf(who) === 'vr-headset',
    };
  }
}
