import { HURT_LINES } from '../../data/lines';
import { MOBS, isBoss } from '../../data/mobs';
import { SLOTS } from '../../data/classes';
import { SKILLS, STANCES } from '../../data/skills';
import { derive, knownSkills } from '../party';
import { chance, int, next, pick } from '../rng';
import type { Battle, BattleEvent, Edge, Unit } from '../types';
import { clearStatus, has, living, spend } from './state';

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

/** 돌탑의 소원이 보태는 힘. 공격과 경험치는 이만큼 늘고, 받는 피해는 같은 비율로 준다 */
const WISH = 0.15;
export const wishedAtk = (b: Battle, atk: number): number => (b.wish === 'atk' ? Math.round(atk * (1 + WISH)) : atk);

/** 쇠를 먹는 짐승은 불에 약하다 */
export const kindling = (u: Unit): number => (u.mob === 'bulgasari' && u.form > 0 ? 1.5 : 1);

/** 일행이 함께 쌓는 기세 */
export function rouse(b: Battle, amount: number): void {
  const pearl = living(b, 'ally').some((u) => u.charm === 'pearl') ? 1.4 : 1;
  b.momentum = Math.max(0, Math.min(100, b.momentum + amount * pearl * (b.boss ? ROUSE.boss : 1)));
}

const evadeOf = (u: Unit): number => (has(u, 'stun') || has(u, 'frost') ? 0 : u.evade + (has(u, 'dodge') ? 0.45 : 0));

/** 자세에 따라 받는 피해의 배율 */
function brace(to: Unit): number {
  const take = STANCES[to.stance].take;
  return to.stance === 'guard' && to.arts.includes('callus') ? take - 0.1 : take;
}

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

/** 운(±7%)과 치명타를 뺀 피해량 */
export function plainDamage(from: Unit, to: Unit, base: number, h: Hit): number {
  let amount = base * STANCES[from.stance].deal * (h.pure ? 1 : brace(to));
  if (!h.raw) amount *= pierceThrough(from, to.def);
  if (h.kind === 'skill') amount *= 1 + from.power / 100;
  if (has(from, 'might')) amount *= 1.4;
  if (has(from, 'fear')) amount *= 0.7;
  if (has(from, 'eaten')) amount *= 0.5;
  if (has(to, 'curse')) amount *= 1.3;
  if (has(to, 'broken')) amount *= 1.5;
  if (has(to, 'ward')) amount *= 0.5;
  if (has(to, 'taunt')) amount *= 0.65;
  if (to.charm === 'ironscale') amount *= 0.85;
  if (to.mem.shelter) amount *= 1 - WISH;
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
  const sharp = crit ? (from.arts.includes('keeneye') ? 2 : 1.5) : 1;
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
  const back = from.leech / 100 + (has(from, 'vamp') ? 0.35 : 0);
  if (back > 0 && from.hp > 0) mend(ev, from, dealt * back, to);
  if (to.hp === 0) fall(b, ev, to);
  else if (to.cls && to.side === 'ally' && to.hp < to.maxHp * 0.3 && chance(b.rng, 0.3)) ev.push({ t: 'say', uid: to.uid, text: pick(b.rng, HURT_LINES[to.cls]) });
  // 부러진 엄니는 자세를 잡고 받아 낸 만큼 되돌려 준다
  if (to.charm === 'tusk' && (to.stance === 'guard' || to.stance === 'counter') && to.hp > 0 && from.side !== to.side && from.hp > 0) lose(b, ev, from, Math.round(dealt * 0.8));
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

/** 체력을 채운다. 빼앗아 온 것이면 from에 빼앗긴 쪽을 적는다 */
export function mend(ev: BattleEvent[], u: Unit, amount: number, from?: Unit): void {
  if (u.hp <= 0 || u.hp >= u.maxHp) return;
  const gain = Math.max(1, Math.min(u.maxHp - u.hp, Math.round(amount)));
  u.hp += gain;
  ev.push({ t: 'heal', uid: u.uid, amount: gain, hp: u.hp, ...(from && { from: from.uid }) });
}

export function refill(ev: BattleEvent[], u: Unit, amount: number): void {
  const gain = Math.max(0, Math.min(u.maxMp - u.mp, Math.round(amount)));
  u.mp += gain;
  ev.push({ t: 'mp', uid: u.uid, mp: u.mp, gain });
}

export function raise(ev: BattleEvent[], u: Unit, share: number): void {
  if (u.hp > 0 || u.gone) return;
  u.hp = Math.max(1, Math.round(u.maxHp * share));
  delete u.mem.named;
  ev.push({ t: 'revive', uid: u.uid, hp: u.hp });
}

export function fall(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (has(u, 'dragged')) clearStatus(b, ev, u, 'dragged');
  u.hp = 0;
  u.status = {};
  u.sting = {};
  u.charging = null;
  u.tell = null;
  ev.push({ t: 'down', uid: u.uid });
  if (u.side !== 'enemy' || !u.mob) return;
  const m = MOBS[u.mob];
  b.slain.push(u.mob);
  b.coins += int(b.rng, m.coins[0], m.coins[1]) * (1 + b.loop);
  rouse(b, ROUSE.kill);
  if (m.exp > 0) gainExp(b, ev, u, m.exp * (b.wish === 'exp' ? 1 + WISH : 1));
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
      ev.push({ t: 'log', text: `${u.name}, ${u.level}레벨이 되었다${u.hp > 0 ? '. 체력과 마력이 가득 찼다' : ''}`, tone: 'gold' });
      for (const id of knownSkills(u.cls!, u.level)) {
        if (known.includes(id)) continue;
        if (u.slots.length < SLOTS) u.slots.push(id);
        ev.push({ t: 'learn', uid: u.uid, skill: id }, { t: 'log', text: `${u.name}, 새 기술을 배웠다: ${SKILLS[id].name}`, tone: 'gold' });
      }
    }
    ev.push({ t: 'exp', uid: u.uid, exp: u.exp, gain });
  }
}
