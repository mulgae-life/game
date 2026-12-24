import { SKILLS, MASTERY_NAMES } from '../../data/skills';
import { HEAL_THANKS } from '../../data/lines';
import { ITEMS } from '../../data/items';
import { isBoss } from '../../data/mobs';
import { chance, pick } from '../rng';
import type { Battle, BattleEvent, Command, ItemId, SkillId, Unit } from '../types';
import { hurt, mend, raise, refill, rouse } from './damage';
import { COUNTER_POWER, blockedBy, emberTick, healPower, masteryBoost, meteorPower, mpCost, poisonTick, skillPower, skillTargets, thrift } from './skills';
import { canAct, clearStatus, cleanse, fallen, has, living, reachable, setStatus, sting } from './state';

// 아군이 하는 일

const REST_GAIN = 0.16;
/** 분신이 따라 하는 힘 */
const ECHO = 0.5;

export function heroAct(b: Battle, ev: BattleEvent[], u: Unit, cmd: Exclude<Command, { kind: 'combo' }>): void {
  if (u.stance === 'counter' && cmd.kind === 'attack') return; // 맞을 때까지 기다린다
  ev.push({ t: 'act', uid: u.uid });
  switch (cmd.kind) {
    case 'attack':
      attack(b, ev, u, cmd.target);
      return;
    case 'skill':
      cast(b, ev, u, cmd.skill, cmd.target);
      return;
    case 'item':
      useItem(b, ev, u, cmd.item, cmd.target);
      return;
    case 'rest':
      refill(ev, u, u.maxMp * REST_GAIN);
      ev.push({ t: 'log', text: `${u.name}, 숨을 고른다`, tone: 'plain' });
      return;
  }
}

/** 고른 상대가 이미 쓰러졌으면 닿는 상대 가운데 하나로 바꾼다 */
export function aim(b: Battle, target: string | undefined, pool: Unit[]): Unit | null {
  return pool.find((x) => x.uid === target) ?? (pool.length > 0 ? pick(b.rng, pool) : null);
}

export function attack(b: Battle, ev: BattleEvent[], u: Unit, target?: string): void {
  const hits = [1, ...(has(u, 'double') ? [1] : []), ...(has(u, 'echo') ? [ECHO] : [])];
  const hidden = has(u, 'hide');
  hits.forEach((share, i) => {
    const to = aim(b, target, reachable(b, u, 'near'));
    if (!to || u.hp <= 0) return;
    ev.push({ t: 'melee', uid: u.uid, target: to.uid });
    const dealt = hurt(b, ev, u, to, u.atk * share * (hidden && i === 0 ? 3 : 1), { kind: 'hit' });
    if (dealt > 0) coat(ev, u, to);
    if (hidden && i === 0) clearStatus(b, ev, u, 'hide');
    countered(b, ev, u, to);
  });
}

/** 독칼을 바른 칼에 맞으면 독이 퍼진다 */
function coat(ev: BattleEvent[], u: Unit, to: Unit): void {
  if (has(u, 'venom') && to.hp > 0) sting(ev, to, 'poison', 3, poisonTick(u));
}

/** 반격 자세인 상대를 가까이서 때리면 되받아 맞는다 */
export function countered(b: Battle, ev: BattleEvent[], from: Unit, to: Unit): void {
  if (to.stance !== 'counter' || !canAct(to) || to.counters >= 2 || from.hp <= 0) return;
  to.counters += 1;
  ev.push({ t: 'melee', uid: to.uid, target: from.uid, counter: true });
  hurt(b, ev, to, from, to.atk * COUNTER_POWER, { kind: 'hit' });
  if (to.side === 'ally') rouse(b, 2);
}

function practice(b: Battle, ev: BattleEvent[], u: Unit, id: SkillId): { lv: number; up: boolean } {
  const m = (u.mastery[id] ??= { lv: 1, tries: 0 });
  // 극의는 끝까지 갈고닦은 끝에 오른다. 앞의 두 단계는 금세 맛본다
  if (m.lv < 4 && chance(b.rng, m.lv === 3 ? 0.04 + 0.02 * m.tries : 0.12 + 0.07 * m.tries)) {
    m.lv += 1;
    m.tries = 0;
    rouse(b, 5);
    ev.push({ t: 'mastery', uid: u.uid, skill: id, lv: m.lv }, { t: 'log', text: `${SKILLS[id].name}, '${MASTERY_NAMES[m.lv]}' 경지에 올랐다!`, tone: 'gold' });
    return { lv: m.lv, up: true };
  }
  m.tries += 1;
  return { lv: m.lv, up: false };
}

/** 기술 하나를 쓰는 동안 함께 보는 것 */
interface Cast {
  b: Battle;
  ev: BattleEvent[];
  u: Unit;
  id: SkillId;
  to: Unit;
  targets: Unit[];
  lv: number;
  boost: number;
  /** 값을 치르기 전의 체력 */
  hp: number;
}

/** 피해 말고 기술마다 다른 일 */
const EFFECTS: Partial<Record<SkillId, (c: Cast) => void>> = {
  pierce: ({ b, ev, u, to, boost, hp }) => {
    for (const x of living(b, 'enemy').filter((f) => f.row === 1 && f.uid !== to.uid)) hurt(b, ev, u, x, hp * 0.4 * boost, { kind: 'skill', raw: true, sure: true });
  },
  double: ({ ev, u, lv }) => setStatus(ev, u, 'double', 3 + lv),
  roar: ({ ev, u, lv }) => setStatus(ev, u, 'taunt', lv >= 3 ? 2 : 1),
  oath: ({ ev, u, lv }) => setStatus(ev, u, 'vamp', lv >= 3 ? 5 : 4),
  hide: ({ ev, u }) => setStatus(ev, u, 'hide', 3),
  drain: ({ b, ev, u, to }) => {
    const taken = to.hp;
    hurt(b, ev, u, to, taken, { kind: 'skill', raw: true, sure: true, drain: true });
    if (to.hp > 0) return;
    const full = Math.round(Math.min(u.maxHp * 2, u.hp + u.maxHp + taken));
    ev.push({ t: 'heal', uid: u.uid, amount: full - u.hp, hp: full, from: to.uid });
    u.hp = full;
  },
  venom: ({ ev, u, lv }) => setStatus(ev, u, 'venom', lv >= 3 ? 5 : 4),
  smoke: ({ ev, targets, lv }) => targets.forEach((x) => setStatus(ev, x, 'dodge', lv >= 3 ? 2 : 1)),
  shadow: ({ ev, u, lv }) => setStatus(ev, u, 'echo', lv >= 3 ? 4 : 3),
  shock: ({ ev, to, lv }) => stun(ev, to, lv >= 3 ? 2 : 1),
  mana: ({ ev, u }) => refill(ev, u, u.maxMp),
  frost: ({ ev, to, lv }) => {
    if (to.hp > 0) setStatus(ev, to, 'frost', lv >= 3 ? 3 : 2);
  },
  ember: ({ ev, u, to, boost }) => sting(ev, to, 'burn', 3, emberTick(u) * boost),
  meteor: ({ b, ev, u, id, boost }) => {
    b.pending.push({ from: u.uid, skill: id, round: b.round + 1, base: meteorPower(u) * boost });
    ev.push({ t: 'log', text: '하늘 끝에서 별 하나가 기울었다', tone: 'good' });
  },
  heal: ({ b, ev, u, to, boost }) => {
    const low = to.hp < to.maxHp * 0.3;
    mend(ev, to, healPower(u, 'heal') * boost);
    if (low && to.uid !== u.uid && chance(b.rng, 0.4)) ev.push({ t: 'say', uid: to.uid, text: pick(b.rng, HEAL_THANKS) });
  },
  healall: ({ ev, u, targets, boost }) => targets.forEach((x) => mend(ev, x, healPower(u, 'healall') * boost)),
  curse: ({ ev, to, lv }) => setStatus(ev, to, 'curse', 4 + lv),
  vajra: ({ ev, targets }) => targets.forEach((x) => setStatus(ev, x, 'vajra', 0)),
  purify: ({ b, ev, u, to, boost }) => {
    cleanse(b, ev, to);
    unname(ev, to);
    mend(ev, to, healPower(u, 'heal') * 0.7 * boost);
  },
  revive: ({ ev, to, boost }) => raise(ev, to, Math.min(0.8, 0.4 * boost)),
  might: ({ ev, to, lv }) => setStatus(ev, to, 'might', lv >= 3 ? 4 : 3),
  vital: ({ b, ev, u, to }) => {
    if (to.hp > 0) interrupt(ev, to);
    clearStatus(b, ev, u, 'hide');
  },
  judge: ({ ev, to }) => {
    if (to.hp <= 0) return;
    to.stance = 'normal';
    setStatus(ev, to, 'broken', 1);
  },
};

/** 저승 명부에 적힌 이름을 하나 지운다 */
export function unname(ev: BattleEvent[], u: Unit): void {
  if (!u.mem.named) return;
  u.mem.named -= 1;
  ev.push({ t: 'named', uid: u.uid, count: u.mem.named });
}

function cast(b: Battle, ev: BattleEvent[], u: Unit, id: SkillId, target?: string): void {
  const s = SKILLS[id];
  if (blockedBy(b, u, id)) {
    // 고른 뒤 상황이 바뀌어 못 쓰게 됐으면 기본 공격으로 대신한다
    attack(b, ev, u, target);
    return;
  }
  const pool = skillTargets(b, u, id);
  const wide = s.target === 'allies' || s.target === 'foes';
  const to = s.target === 'self' ? u : wide ? pool[0] : aim(b, target, pool);
  if (!to) return;
  const targets = wide ? pool : [to];
  const cost = mpCost(u, id);
  const { lv, up } = practice(b, ev, u, id);
  const hp = u.hp;
  const power = skillPower(u, id, u.hp, u.mp);

  // 숙련이 오른 그 한 번은 마력을 쓰지 않는다. 마력을 모두 태우는 기술은 예외다
  if (s.allMp) u.mp = 0;
  else if (!up) u.mp -= cost;
  if (cost > 0) ev.push({ t: 'mp', uid: u.uid, mp: u.mp, gain: 0 });
  if (s.hpCost) {
    // 마력이 들지 않는 기술은 숙련의 보람이 없으므로 체력을 덜 쓰게 한다
    const share = s.hpCost * (s.mp === 0 ? thrift(lv) : 1);
    u.hp = id === 'last' ? Math.min(u.hp, 10) : Math.max(1, Math.round(u.hp * (1 - share)));
    ev.push({ t: 'damage', uid: u.uid, amount: hp - u.hp, hp: u.hp, kind: 'cost' });
  }
  if (s.wait > 0) u.cooldown[id] = s.wait + 1;
  ev.push({ t: 'skill', uid: u.uid, skill: id, targets: targets.map((x) => x.uid), lv });

  const c: Cast = { b, ev, u, id, to, targets, lv, boost: masteryBoost(lv), hp };
  const hits = (share: number): void => {
    if (!power) return;
    for (const x of targets) {
      if (x.hp <= 0) continue;
      const dealt = hurt(b, ev, u, x, power.base * c.boost * share, { kind: 'skill', raw: power.raw, sure: true, fire: power.fire, crit: power.crit });
      if (dealt === 0 || x.hp <= 0) continue;
      if (id === 'backstab') coat(ev, u, x);
      if (power.fire && u.arts.includes('ember')) sting(ev, x, 'burn', 2, emberTick(u) * 0.5);
    }
  };
  if (id === 'backstab') ev.push({ t: 'melee', uid: u.uid, target: to.uid, behind: true });
  hits(1);
  if (id === 'dance' || id === 'backstab') clearStatus(b, ev, u, 'hide');
  EFFECTS[id]?.(c);
  if (power && has(u, 'echo') && targets.some((x) => x.hp > 0)) {
    ev.push({ t: 'skill', uid: u.uid, skill: id, targets: targets.filter((x) => x.hp > 0).map((x) => x.uid), lv, echo: true });
    hits(ECHO);
  }
}

/** 모으던 기를 흩는다. 모으고 있지 않았으면 false */
export function interrupt(ev: BattleEvent[], to: Unit): boolean {
  if (!to.charging) return false;
  to.charging = null;
  to.plan = { kind: 'idle' };
  to.tell = null;
  ev.push({ t: 'interrupt', uid: to.uid }, { t: 'log', text: `${to.name}, 모으던 기가 흩어졌다!`, tone: 'good' });
  return true;
}

export function stun(ev: BattleEvent[], to: Unit, turns: number): void {
  const boss = isBoss(to.mob);
  if (!interrupt(ev, to) && has(to, 'steady')) {
    ev.push({ t: 'block', uid: to.uid }, { t: 'log', text: `${to.name}, 버텨 냈다`, tone: 'plain' });
    return;
  }
  // 주인은 이번 턴만 묶인다
  const held = boss ? 0 : turns;
  setStatus(ev, to, 'stun', held);
  // 같은 적을 계속 묶어 두지 못하게 한동안 버틴다
  to.status.steady = held + (boss ? 6 : 4);
}

function useItem(b: Battle, ev: BattleEvent[], u: Unit, item: ItemId, target: string): void {
  if (b.bag[item] <= 0) {
    ev.push({ t: 'log', text: '남은 것이 없다', tone: 'plain' });
    return;
  }
  const pool = item === 'ginseng' ? fallen(b, u.side) : living(b, u.side);
  const to = pool.find((x) => x.uid === target) ?? (item === 'ginseng' ? pool[0] : u);
  if (!to) {
    ev.push({ t: 'log', text: '쓰러진 사람이 없다', tone: 'plain' });
    return;
  }
  b.bag[item] -= 1;
  ev.push({ t: 'item', uid: u.uid, item, target: to.uid });
  if (item === 'meat') mend(ev, to, to.maxHp * ITEMS.meat.amount);
  else if (item === 'wine') refill(ev, to, to.maxMp * ITEMS.wine.amount);
  else if (item === 'ginseng') raise(ev, to, ITEMS.ginseng.amount);
  else {
    cleanse(b, ev, to);
    unname(ev, to);
    mend(ev, to, to.maxHp * ITEMS.talisman.amount);
  }
}

/** 홀리면 넋을 놓거나 동료를 친다 */
export function charmed(b: Battle, ev: BattleEvent[], u: Unit): void {
  const mates = living(b, 'ally').filter((x) => x.uid !== u.uid);
  ev.push({ t: 'act', uid: u.uid });
  if (mates.length === 0 || chance(b.rng, 0.4)) {
    ev.push({ t: 'log', text: `${u.name}, 넋을 놓고 서 있다`, tone: 'bad' });
    return;
  }
  const to = pick(b.rng, mates);
  ev.push({ t: 'log', text: `${u.name}, 홀려서 동료를 친다`, tone: 'bad' }, { t: 'melee', uid: u.uid, target: to.uid });
  hurt(b, ev, u, to, u.atk * 0.7, { kind: 'hit' });
}
