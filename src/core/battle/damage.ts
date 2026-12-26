import { HURT_LINES } from '../../data/lines';
import { CHARMS } from '../../data/gear';
import { MOBS, isBoss } from '../../data/mobs';
import { ARTS, SLOTS, type ArtDef } from '../../data/classes';
import { SKILLS, STANCES } from '../../data/skills';
import { STATUSES, statusOf } from '../../data/status';
import { WISH } from '../../data/wishes';
import { derive, knownSkills } from '../party';
import { chance, int, next, pick } from '../rng';
import type { Battle, BattleEvent, Edge, StanceId, StatusId, Unit } from '../types';
import { clearStatus, has, living, spend, sting } from './state';

// 피해와 회복, 쓰러짐과 성장

export const EXP_PER_LEVEL = 100;
/** 기세가 차는 양. 주인과 싸울 때는 더 빨리 끓어오른다 */
const ROUSE = { hit: 1.6, hurt: 1.8, brace: 1.6, kill: 4, boss: 1.8 };

export interface Hit {
  kind: 'hit' | 'skill';
  /** 방어도를 적용하지 않는다 */
  raw?: boolean;
  sure?: boolean;
  /** 반드시 치명타 */
  crit?: boolean;
  /** 상대의 자세를 적용하지 않는다 */
  pure?: boolean;
  fire?: boolean;
  /** 남은 체력을 모두 빼앗는다 */
  drain?: boolean;
}

export const wishedAtk = (b: Battle, atk: number): number => (b.wish === 'atk' ? Math.round(atk * (1 + WISH.by)) : atk);

/** 쇠를 먹는 짐승은 불에 약하다 */
const kindling = (u: Unit): number => (u.mob === 'bulgasari' && u.form > 0 ? 1.5 : 1);

/** 일행이 함께 쌓는 기세 */
export function rouse(b: Battle, amount: number): void {
  const pearl = living(b, 'ally').some((u) => u.charm === 'pearl') ? CHARMS.pearl.by : 1;
  b.momentum = Math.max(0, Math.min(100, b.momentum + amount * pearl * (b.boss || b.yard?.lordly ? ROUSE.boss : 1)));
}

const CRIT = 1.5;
export const critRate = (u: Unit): number => (u.arts.includes('keeneye') ? ARTS.keeneye.by : CRIT);
/** 치명타가 보태는 몫까지 넣은 평균 배율 */
export const critMean = (u: Unit): number => 1 + (u.crit / 100) * (critRate(u) - 1);

/** 맞지 않고 피할 확률 */
export const evadeOf = (u: Unit): number => (has(u, 'stun') || has(u, 'frost') ? 0 : u.evade + (has(u, 'dodge') ? STATUSES.dodge.by : 0));

/** 이 자세로 맞을 때의 배율. 몸에 밴 재주가 더 막아 준다 */
export const braceOf = (to: Unit, pose: StanceId): number =>
  to.arts.reduce((take, a) => {
    const { eases }: ArtDef = ARTS[a];
    return eases?.stance === pose ? take - eases.by : take;
  }, STANCES[pose].take);

/** 방어도가 막아 내고 남는 비율. 때리는 쪽의 레벨이 높을수록 같은 방어도의 값어치가 준다 */
const pierceThrough = (from: Unit, def: number): number => {
  const k = 20 + 4 * from.level;
  return k / (k + Math.max(0, def));
};

/** 얼굴을 빼앗긴 본인이 때리면 가짜가 크게 휘청인다 */
const unmasks = (from: Unit, to: Unit): boolean => to.look !== null && from.cls === to.look;

function edgeOf(from: Unit, to: Unit, h: Hit): Edge | undefined {
  if (has(to, 'broken')) return 'broken';
  if ((h.fire && kindling(to) > 1) || unmasks(from, to)) return 'weak';
  return to.stance === 'guard' && !h.pure ? 'guard' : undefined;
}

/** 걸린 상태들이 바꾸는 배율. 주는 피해와 받는 피해 */
const statusesOf = (u: Unit): StatusId[] => Object.keys(u.status) as StatusId[];
const dealsOf = (u: Unit): number => statusesOf(u).reduce((n, s) => n * (statusOf(s).deals ?? 1), 1);
const takesOf = (u: Unit): number => statusesOf(u).reduce((n, s) => n * (statusOf(s).takes ?? 1), 1);

/** 턴마다 입히는 피해. 거는 사람의 힘은 걸 때 굳고, 맞는 쪽의 형편은 다칠 때마다 본다 */
export const lasting = (from: Unit, base: number): number => base * (1 + from.power / 100) * dealsOf(from);
export const smart = (to: Unit, s: 'burn' | 'poison', amount: number): number => amount * takesOf(to) * (s === 'burn' ? kindling(to) : 1);

/** 턴이 끝날 때 화상이나 독으로 입는 피해 */
export const tickOf = (u: Unit, s: 'burn' | 'poison'): number => smart(u, s, u.sting[s] ?? 0);
/** 준 피해에서 체력으로 되찾는 몫. given은 막 걸려는 상태다 */
export const backOf = (u: Unit, given?: StatusId): number => u.leech / 100 + (given === 'vamp' || has(u, 'vamp') ? STATUSES.vamp.by : 0);

/** 운(±7%)과 치명타를 뺀 피해량. pose는 아직 잡지 않은 자세로 미리 셈할 때 준다 */
export function plainDamage(from: Unit, to: Unit, base: number, h: Hit, pose: StanceId = from.stance): number {
  let amount = base * STANCES[pose].deal * (h.pure ? 1 : braceOf(to, to.stance));
  if (!h.raw) amount *= pierceThrough(from, to.def);
  if (h.kind === 'skill') amount *= 1 + from.power / 100;
  amount *= dealsOf(from) * takesOf(to);
  if (to.charm === 'ironscale') amount *= 1 - CHARMS.ironscale.by;
  if (to.mem.shelter) amount *= 1 - WISH.by;
  if (unmasks(from, to)) amount *= 1.5;
  return h.fire ? amount * kindling(to) : amount;
}

export function hurt(b: Battle, ev: BattleEvent[], from: Unit, to: Unit, base: number, h: Hit): number {
  if (to.hp <= 0 || to.gone || has(to, 'under')) return 0;
  if (has(to, 'vajra')) {
    ev.push({ t: 'block', uid: to.uid });
    return 0;
  }
  if (!h.sure && chance(b.rng, evadeOf(to))) {
    ev.push({ t: 'miss', uid: to.uid });
    return 0;
  }
  const crit = h.crit === true || chance(b.rng, from.crit / 100);
  const luck = 0.93 + 0.14 * next(b.rng);
  const sharp = crit ? critRate(from) : 1;
  let dealt = h.drain ? to.hp : Math.max(1, Math.round(plainDamage(from, to, base, h) * luck * sharp));
  const edge = h.drain ? undefined : edgeOf(from, to, h);
  if (dealt >= to.hp) {
    if (to.charm === 'gat' && spend(to, 'gat')) {
      ev.push({ t: 'miss', uid: to.uid }, { t: 'log', text: `${to.name}, 갓이 대신 맞고 벗겨졌다`, tone: 'good' });
      return 0;
    }
    if (to.arts.includes('unyield') && spend(to, 'unyield')) {
      dealt = Math.max(0, to.hp - 1);
      ev.push({ t: 'log', text: `${to.name}, 이를 악물고 버틴다!`, tone: 'gold' });
    }
  }
  to.hp = Math.max(0, to.hp - dealt);
  ev.push({ t: 'damage', uid: to.uid, amount: dealt, hp: to.hp, crit, kind: h.kind, ...(edge ? { edge } : {}) });
  if (unmasks(from, to)) to.mem.faced = (to.mem.faced ?? 0) + 1;
  if (from.side !== to.side) {
    rouse(b, from.side === 'ally' ? ROUSE.hit : ROUSE.hurt + (to.stance === 'guard' ? ROUSE.brace : 0));
  }
  const back = backOf(from);
  if (back > 0 && from.hp > 0) mend(ev, from, dealt * back, { from: to.uid });
  if (to.hp === 0) fall(b, ev, to);
  else if (to.cls && to.side === 'ally' && to.hp < to.maxHp * 0.3 && chance(b.rng, 0.3)) ev.push({ t: 'say', uid: to.uid, text: pick(b.rng, HURT_LINES[to.cls]) });
  // 부러진 엄니는 자세를 잡고 받아 낸 만큼 되돌려 준다
  if (to.charm === 'tusk' && (to.stance === 'guard' || to.stance === 'counter') && to.hp > 0 && from.side !== to.side && from.hp > 0) lose(b, ev, from, Math.round(dealt * CHARMS.tusk.by));
  return dealt;
}

/** 막거나 피할 수 없는 피해 */
export function lose(b: Battle, ev: BattleEvent[], to: Unit, amount: number, kind: 'hit' | 'poison' | 'burn' = 'hit', deadly = true): void {
  if (to.hp <= 0 || to.gone || amount <= 0) return;
  const dealt = Math.min(deadly ? to.hp : to.hp - 1, Math.round(amount));
  to.hp -= dealt;
  ev.push({ t: 'damage', uid: to.uid, amount: Math.round(amount), hp: to.hp, kind });
  if (to.hp === 0) fall(b, ev, to);
}

/** 체력을 채운다. from은 체력을 빼앗긴 쪽, by는 움직이지 않고도 고쳐 준 사람 */
export function mend(ev: BattleEvent[], u: Unit, amount: number, whose: { from?: string; by?: string } = {}): void {
  if (u.hp <= 0 || u.hp >= u.maxHp) return;
  const gain = Math.max(1, Math.min(u.maxHp - u.hp, Math.round(amount)));
  u.hp += gain;
  ev.push({ t: 'heal', uid: u.uid, amount: gain, hp: u.hp, ...whose });
}

export function refill(ev: BattleEvent[], u: Unit, amount: number): void {
  const gain = Math.max(0, Math.min(u.maxMp - u.mp, Math.round(amount)));
  u.mp += gain;
  ev.push({ t: 'mp', uid: u.uid, mp: u.mp, gain });
}

export function raise(ev: BattleEvent[], u: Unit, share: number): void {
  if (u.hp > 0 || u.gone) return;
  u.hp = Math.max(1, Math.round(u.maxHp * share));
  // 쓰러지기 전에 잡은 자세로 맞거나 되받아치지 않는다
  Object.assign(u, { stance: 'normal', counters: 0 });
  delete u.mem.named;
  ev.push({ t: 'revive', uid: u.uid, hp: u.hp });
}

/** 번지는 독을 익힌 도적이 있으면, 중독된 적이 쓰러질 때 남은 독이 다른 적에게 옮는다 */
export function spread(b: Battle, ev: BattleEvent[], u: Unit): void {
  const { poison } = u.sting;
  if (u.side !== 'enemy' || !poison || !living(b, 'ally').some((x) => x.arts.includes('contagion'))) return;
  for (const x of living(b, 'enemy')) if (x.uid !== u.uid && !has(x, 'under')) sting(ev, x, 'poison', ARTS.contagion.turns, poison);
}

export function fall(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (has(u, 'dragged')) clearStatus(b, ev, u, 'dragged');
  spread(b, ev, u);
  u.hp = 0;
  u.status = {};
  u.sting = {};
  u.charging = null;
  u.tell = null;
  ev.push({ t: 'down', uid: u.uid });
  if (u.side !== 'enemy' || !u.mob) return;
  const m = MOBS[u.mob];
  b.slain.push(u.mob);
  rouse(b, ROUSE.kill);
  if (b.yard) return;
  b.coins += int(b.rng, m.coins[0], m.coins[1]) * (1 + b.loop);
  if (m.exp > 0) gainExp(b, ev, u, m.exp * (b.wish === 'exp' ? 1 + WISH.by : 1));
}

/** 적을 쓰러뜨린 즉시 경험치가 들어온다. 레벨이 오르면 체력과 마력이 가득 찬다. 주인을 이긴 경험은 쓰러져 있던 사람도 얻는다 */
function gainExp(b: Battle, ev: BattleEvent[], from: Unit, base: number): void {
  for (const u of isBoss(from.mob) ? b.units.filter((x) => x.side === 'ally') : living(b, 'ally')) {
    const gap = from.level - u.level;
    const gain = Math.max(1, Math.round(base * Math.max(0.2, Math.min(1.6, 1 + gap * (gap >= 0 ? 0.12 : 0.16)))));
    u.exp += gain;
    while (u.exp >= EXP_PER_LEVEL) {
      u.exp -= EXP_PER_LEVEL;
      const known = knownSkills(u.cls!, u.level);
      u.level += 1;
      const g = b.growth[u.uid];
      if (!g) throw new Error(`성장에 필요한 정보가 없습니다: ${u.uid}`);
      const s = derive(g, u.level);
      Object.assign(u, { maxHp: s.maxHp, maxMp: s.maxMp, atk: wishedAtk(b, s.atk), def: s.def, spd: s.spd, hp: u.hp > 0 ? Math.max(u.hp, s.maxHp) : 0, mp: s.maxMp });
      ev.push({ t: 'level', uid: u.uid, level: u.level, hp: u.hp, maxHp: u.maxHp, mp: u.mp, maxMp: u.maxMp });
      ev.push({ t: 'log', text: `${u.name}, ${u.level}레벨이 되었다${u.hp > 0 ? '. 체력과 마력이 가득 찼다.' : ''}`, tone: 'gold' });
      for (const id of knownSkills(u.cls!, u.level)) {
        if (known.includes(id)) continue;
        if (u.slots.length < SLOTS) u.slots.push(id);
        ev.push({ t: 'learn', uid: u.uid, skill: id }, { t: 'log', text: `${u.name}, 새 기술을 배웠다: ${SKILLS[id].name}`, tone: 'gold' });
      }
    }
    ev.push({ t: 'exp', uid: u.uid, exp: u.exp, gain });
  }
}
