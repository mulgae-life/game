import { ARTS } from '../../data/classes';
import { charmOf } from '../../data/gear';
import type { LinkDef } from '../../data/links';
import { SKILLS, MASTERY_NAMES, givenTurns, masteryBoost, raisedAt, type SkillDef } from '../../data/skills';
import { STATUSES, lendable } from '../../data/status';
import { HEAL_THANKS } from '../../data/lines';
import { ITEMS } from '../../data/items';
import { MOBS, isBoss } from '../../data/mobs';
import { josa } from '../korean';
import { chance, pick } from '../rng';
import type { Battle, BattleEvent, Command, ItemId, SkillId, Unit } from '../types';
import { burning, cudOf, dawned, glimmers, gusted, hurt, lasting, lose, mend, novelty, raise, refill, rouse, wager, whiff, gustNo, airyFirst, steadily } from './damage';
import { linksOn, timesOf } from './links';
import { behind, blockedBy, borrowed, burstOf, catches, counterBlows, elemOf, emberTick, evades, extrasOf, fangOnce, fangTick, feasted, force, healPower, inkCost, inksOn, itemTargets, karmaTo, lent, laden, mpCost, mpSpend, nextPrey, poisonTick, portions, poured, roves, skillTargets, stake, talisman, swings, waitOf } from './skills';
import { aimable, around, bearer, besides, bossUnit, buried, canAct, clearStatus, cleanse, has, letBe, living, moveNo, ratio, reachable, seatOf, setStatus, spares, spend, sting, stockOf, traitOf, unearth, weakest } from './state';

// 아군이 하는 일

/** 쉴 때와, 기본 공격이 한 번 들어갈 때마다 돌아오는 마력의 비율 */
export const REST_GAIN = 0.16;
export const SWING_GAIN = 0.04;

/** 실제로 한 일을 돌려준다. 맞을 때까지 기다리기로 했으면 null이다 */
export function heroAct(b: Battle, ev: BattleEvent[], u: Unit, cmd: Exclude<Command, { kind: 'combo' }>): Command | null {
  if (u.stance === 'counter' && cmd.kind === 'attack') return null;
  ev.push({ t: 'act', uid: u.uid });
  const { downs } = b;
  const done = steadily(u, () => perform(b, ev, u, cmd));
  relish(b, ev, u, downs);
  return done;
}

/** 하려던 것을 못 하게 된 사람이 대신 하는 일 */
export const alone = (b: Battle, target?: string): Command => ({ kind: 'attack', target: target ?? living(b, 'enemy')[0]!.uid });
/** 하려던 것을 못 하게 되어 그냥 친다. 수를 읽는 적도 이것을 이번 턴의 수로 본다. 반격 자세라도 나서서 친 것이라 되받아친 수가 아니다 */
export function instead(b: Battle, ev: BattleEvent[], u: Unit, target?: string): Command {
  const cmd = alone(b, target);
  u.mem.move = moveNo(cmd, 'normal');
  attack(b, ev, u, target);
  return cmd;
}

/** 적을 쓰러뜨린 사람에게 벌어지는 일. 감쪽같이를 익힌 도적은 다시 숨고, 남은 적에게 독을 뿌리거나 겁을 주는 노리개가 있다. before는 치기 전까지 쓰러뜨린 수다 */
export function relish(b: Battle, ev: BattleEvent[], u: Unit, before: number): void {
  if (b.downs <= before || u.hp <= 0) return;
  const { gives } = ARTS.vanish.adds;
  if (u.arts.includes('vanish')) setStatus(ev, u, gives.status, gives.turns);
  const { spores, scares } = charmOf(u) ?? {};
  for (const x of living(b, 'enemy').filter((f) => !buried(f))) {
    if (spores) sting(ev, bearer(b, x), 'poison', spores.turns, lasting(u, force(u, spores.blow)));
    if (scares) setStatus(ev, bearer(b, x), scares.status, scares.turns);
  }
}

function perform(b: Battle, ev: BattleEvent[], u: Unit, cmd: Exclude<Command, { kind: 'combo' }>): Command {
  switch (cmd.kind) {
    case 'attack':
      attack(b, ev, u, cmd.target);
      break;
    case 'skill':
      // 고른 뒤 상황이 바뀌어 못 쓰게 됐으면 기본 공격으로 대신한다
      if (blockedBy(b, u, cmd.skill)) return instead(b, ev, u, cmd.target);
      cast(b, ev, u, cmd.skill, cmd.target);
      break;
    case 'item':
      useItem(b, ev, u, cmd.item, cmd.target);
      break;
    case 'rest':
      refill(ev, u, u.maxMp * REST_GAIN);
      ev.push({ t: 'log', text: `${u.name}, 숨을 고른다`, tone: 'plain' });
      // 숨을 고르는 김에 이마의 부적을 떼어 낸다
      clearStatus(b, ev, u, 'sealed');
      share(b, ev, u);
      ruminate(b, ev, u);
      break;
  }
  return cmd;
}

/** 쉬는 김에 모두와 나눠 먹는 노리개 */
function share(b: Battle, ev: BattleEvent[], u: Unit): void {
  const { resting } = charmOf(u) ?? {};
  if (resting) for (const x of around(b, u.side)) mend(ev, x, x.maxHp * resting, { by: u.uid });
}

/** 지난 턴에 기술로 때려 둔 것을 되새긴다 */
function ruminate(b: Battle, ev: BattleEvent[], u: Unit): void {
  const list = u.arts.includes('cudchew') ? cudOf(b, u) : [];
  if (list.length === 0) return;
  ev.push({ t: 'art', uid: u.uid, art: 'cudchew' }, { t: 'log', text: `${u.name}, 지난 턴의 주문을 되새긴다`, tone: 'good' });
  for (const { to, n } of list) lose(b, ev, to, n, 'hit', true, u);
}

/** 쉬거나 불을 다룬 사람은 몸에 밴 한기가 녹는다 */
export function thaw(b: Battle, ev: BattleEvent[], who: readonly Unit[], cmd: Command): void {
  if (cmd.kind === 'rest' || elemOf(cmd) === 'fire') for (const u of who) clearStatus(b, ev, u, 'chilled');
}

/** 붙들린 사람이 저를 가둔 것을 안에서 때린다. 왕의 배 속이거나 실뭉치거나 물속이다 */
export function struggle(b: Battle, ev: BattleEvent[], u: Unit): void {
  const wound = has(u, 'wrapped');
  const cage = wound ? living(b, 'enemy').find((x) => traitOf(x)?.id === 'wrap') : bossUnit(b);
  if (!cage) return;
  const { rule } = MOBS[cage.mob!];
  ev.push({ t: 'act', uid: u.uid }, { t: 'log', text: `${u.name}, ${rule?.kind === 'swallow' ? rule.maw.inside : wound ? '실뭉치 속' : '물속'}에서 발버둥 친다`, tone: 'plain' });
  hurt(b, ev, u, cage, u.atk, { kind: 'hit', sure: true });
}

/** 고른 상대가 이미 쓰러졌거나, 어지러워서 적을 가려 치지 못하면 닿는 상대 가운데 하나로 바꾼다. 건드리지 않은 느긋한 적을 대신 깨우지는 않는다 */
export function aim(b: Battle, u: Unit, target: string | undefined, pool: Unit[]): Unit | null {
  const others = pool.filter((x) => !letBe(b, x));
  const to = pool.find((x) => x.uid === target && !(has(u, 'dizzy') && x.side !== u.side));
  return to ?? (others.length > 0 ? pick(b.rng, others) : null);
}
/** 칠 것이 없다. 아끼느라 치지 않는 것인지, 닿지 않는 것인지 알린다 */
function spare(b: Battle, ev: BattleEvent[], u: Unit): void {
  u.mem.spared = b.round;
  ev.push({ t: 'log', text: `${u.name}, ${living(b, 'enemy').every((x) => letBe(b, x)) ? '더 칠' : '닿는'} 적이 없다`, tone: 'plain' });
}

/** follows는 연타처럼 기본 공격을 잇는 기술로 치는 것인지다 */
export function attack(b: Battle, ev: BattleEvent[], u: Unit, target?: string, follows = false): void {
  // 노리던 적이 먼저 숨거나 날아오를 수 있다
  if (aimable(b, u, 'near').every((x) => letBe(b, x) && x.uid !== target)) return spare(b, ev, u);
  const hidden = has(u, 'hide');
  // 흉내 낸 속성은 기본 공격에만 실린다
  const copied = follows ? undefined : borrowed(b, u);
  let landed = 0;
  const bitten = new Set<string>();
  const { extra = 0 } = charmOf(u) ?? {};
  // 짚신을 단 사람은 가끔 한 발 더 나간다. 달지 않은 사람은 운을 쓰지 않는다
  const more = extra > 0 && chance(b.rng, extra) ? [1] : [];
  [...swings(u), ...more].forEach((share, i) => {
    const to = aim(b, u, target, aimable(b, u, 'near'));
    if (!to || u.hp <= 0) return;
    ev.push({ t: 'melee', uid: u.uid, target: to.uid });
    const dealt = hurt(b, ev, u, to, u.atk * share * lent(copied), { kind: 'hit', follows, elem: copied });
    if (dealt > 0) {
      landed += 1;
      if (!bitten.has(to.uid)) envenom(b, ev, u, to);
      bitten.add(to.uid);
      if (to.hp > 0) coat(ev, u, bearer(b, to));
    }
    if (hidden && i === 0) clearStatus(b, ev, u, 'hide');
    countered(b, ev, u, to);
  });
  if (landed > 0 && u.hp > 0 && u.mp < u.maxMp) refill(ev, u, u.maxMp * SWING_GAIN * landed);
}

/** 뱀의 기운을 받은 사람이 치면 중독된다. 더 센 독이 묻어 있으면 그 독이 이어진다. first면 이 명령으로 처음 맞힌 것이라, 맹공 자세일 때 전부터 묻어 있던 독이 한 번 더 듣는다 */
export function envenom(b: Battle, ev: BattleEvent[], u: Unit, to: Unit, first = true): void {
  if (!u.arts.includes('snakebite') || to.hp <= 0) return;
  const host = bearer(b, to);
  const again = first ? fangOnce(b, u, to, u.stance) : 0;
  if (again > 0) lose(b, ev, host, again, 'poison', true, u);
  sting(ev, host, 'poison', ARTS.snakebite.turns, fangTick(u));
}

/** 독을 바른 칼에 맞으면 중독된다. 번지는 독을 익혔으면 겹겹이 쌓인다 */
export function coat(ev: BattleEvent[], u: Unit, to: Unit): void {
  if (!has(u, 'venom') || to.hp <= 0) return;
  const { status, turns } = SKILLS.venom.coat!;
  const tick = poisonTick(u);
  sting(ev, to, status, turns, u.arts.includes('contagion') ? Math.min(tick * ARTS.contagion.by, tick + (to.sting.poison ?? 0)) : tick);
}

/** 불씨를 익힌 사람의 불은 화상을 남긴다 */
export function kindle(ev: BattleEvent[], u: Unit, to: Unit): void {
  const { adds, by } = ARTS.ember;
  if (u.arts.includes('ember') && to.hp > 0) sting(ev, to, adds.gives.status, burning(u, adds.gives.turns), emberTick(u) * by);
}

/** 기술 한 대가 맞은 적에게 묻히는 독과 불 */
export function smear(ev: BattleEvent[], u: Unit, id: SkillId, to: Unit): void {
  if (SKILLS[id].coats) coat(ev, u, to);
  if (SKILLS[id].blow?.elem === 'fire') kindle(ev, u, to);
}

/** 한 턴에 되받아치는 수. 되갚기를 익히면 는다 */
export const COUNTERS = 3;
export const countersOf = (u: Unit): number => (u.arts.includes('riposte') ? ARTS.riposte.by : COUNTERS);
/** from을 되받아칠 때 맞는 적. 되갚기를 익힌 전사는 앞줄을 한꺼번에 벤다 */
export const struckBack = (b: Battle, u: Unit, from: Unit): Unit[] => [from, ...(u.arts.includes('riposte') ? reachable(b, u, 'near').filter((x) => x.uid !== from.uid) : [])];

/** 반격 자세인 상대를 가까이서 때리면 되받아 맞는다 */
export function countered(b: Battle, ev: BattleEvent[], from: Unit, to: Unit): void {
  if (to.stance !== 'counter' || !canAct(to) || to.counters >= countersOf(to) || from.hp <= 0) return;
  to.counters += 1;
  ev.push({ t: 'melee', uid: to.uid, target: from.uid, counter: true });
  const { downs } = b;
  const back = struckBack(b, to, from);
  steadily(to, () => {
    for (const x of back) for (const power of counterBlows(to)) hurt(b, ev, to, x, power, { kind: 'hit', swath: back.length > 1, move: moveNo({ kind: 'attack', target: x.uid }, 'counter') });
  });
  relish(b, ev, to, downs);
  if (to.side === 'ally') rouse(b, 2);
}

/** 새 기술은 이만큼 쓰면 첫 경지에 꼭 오른다. 갓 배운 것이 옛 기술보다 약해 도로 빼는 일을 줄인다 */
const SURE_AT = 3;

function practice(b: Battle, ev: BattleEvent[], u: Unit, id: SkillId): { lv: number; up: boolean } {
  const m = (u.mastery[id] ??= { lv: 1, tries: 0 });
  if (b.yard) return { lv: m.lv, up: false };
  // 극의는 끝까지 갈고닦은 끝에 오른다. 앞의 두 단계는 금세 맛본다
  const sure = m.lv === 1 && m.tries >= SURE_AT - 1;
  if (m.lv < 4 && (sure || chance(b.rng, m.lv === 3 ? 0.04 + 0.02 * m.tries : 0.12 + 0.07 * m.tries))) {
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
  s: SkillDef;
  /** 처음 겨눈 대상 */
  to: Unit;
  targets: Unit[];
  lv: number;
  boost: number;
  /** 값을 치르기 전의 체력 */
  hp: number;
  /** 대상 하나에게 주는 힘. 숨어 있던 덕은 드러난 뒤에도 남는다 */
  base: number;
  /** 연계 덕에 거는 상태가 더 가는 턴 */
  longer: number;
  /** 이 한 대를 피하거나 흘려 내, 묻는 것도 걸리는 것도 없는 적들 */
  dodged: Unit[];
  /** 이미 한 대 맞힌 적들 */
  struck: Set<string>;
}

/** 공을 기다리던 왕이 던진 기술을 받아 문다. 하려던 일은 잊는다 */
export function snatch(b: Battle, ev: BattleEvent[], u: Unit, id: SkillId, to: Unit): void {
  const { rule } = MOBS[to.mob!];
  if (rule?.kind !== 'fetch') throw new Error(`공을 물지 않는 왕입니다: ${to.name}`);
  // 아직 움직이지 않았을 때 물면 덤비려던 것을 잊는다
  const spared = to.mem.acted !== b.round && to.plan?.kind !== 'idle' && canAct(to);
  Object.assign(to.mem, { ball: b.round, thrower: seatOf(b, u) });
  Object.assign(to, { form: 1, plan: { kind: 'idle' }, tell: null });
  ev.push({ t: 'mobskill', uid: to.uid, skill: rule.catches, targets: [to.uid] }, { t: 'form', uid: to.uid, form: 1 }, { t: 'log', text: `${josa(to.name, '이', '가')} ${josa(SKILLS[id].name, '을', '를')} 덥석 받아 물었다!${spared ? ' 덤비려던 것을 잊었다.' : ''}`, tone: 'good' });
}

/** 저승 명부에 적힌 이름을 하나 지운다 */
function unname(ev: BattleEvent[], u: Unit): void {
  if (!u.mem.named) return;
  u.mem.named -= 1;
  ev.push({ t: 'named', uid: u.uid, count: u.mem.named });
}

function cast(b: Battle, ev: BattleEvent[], u: Unit, id: SkillId, target?: string): void {
  const s = SKILLS[id];
  const pool = skillTargets(b, u, id);
  const wide = s.target === 'allies' || s.target === 'foes';
  const to = s.target === 'self' ? u : wide ? pool[0] : aim(b, u, target, pool);
  if (!to) return spare(b, ev, u);
  const targets = wide ? pool : [to];
  const { lv, up } = practice(b, ev, u, id);
  const c: Cast = { b, ev, u, id, s, to, targets, lv, boost: masteryBoost(lv), hp: u.hp, base: s.blow ? force(u, s.blow) : 0, longer: 0, struck: new Set(), dodged: targets.filter((x) => evades(b, u, id, x) || (s.target === 'enemy' && glimmers(u, x))) };
  const eased = pay(c, up);
  const wait = waitOf(u, id);
  if (wait > 0) u.cooldown[id] = wait + 1;
  /** 던진 것을 받아 문 왕. 맞기 전에 물었으므로 이 명령은 통째로 듣지 않는다 */
  const catcher = targets.find((x) => catches(b, u, id, x));
  ev.push({ t: 'skill', uid: u.uid, skill: id, targets: s.follows ? [u.uid] : targets.map((x) => x.uid), lv });
  if (catcher) snatch(b, ev, u, id, catcher);
  for (const l of eased) ev.push({ t: 'link', link: l.id, by: u.uid, uid: u.uid });
  // 때리지 않는 기술은 빗나갔다고 알릴 데가 따로 없다
  if (!s.blow && !s.follows && !s.feasts) for (const x of c.dodged) whiff(ev, u, x);

  if (s.own === 'first') bestow(ev, u, id, lv, u);
  if (s.shakes) for (const x of targets) unearth(b, ev, x);
  if (s.coats) ev.push({ t: 'melee', uid: u.uid, target: to.uid, behind: true });
  let struck = targets;
  if (s.later) {
    b.pending.push({ from: u.uid, skill: id, round: b.round + 1, base: c.base * c.boost * novelty(u, moveNo({ kind: 'skill', skill: id }, 'normal')) * gusted(u, s.blow?.elem) * dawned(u) });
    ev.push({ t: 'log', text: '하늘 끝에서 별 하나가 기울었다', tone: 'good' });
  } else if (s.blow) struck = strike(c);
  if (s.shows) clearStatus(b, ev, u, 'hide');
  if (s.feasts) feast(c, s.feasts);
  if (s.refills) refill(ev, u, u.maxMp * s.refills);
  if (s.washes) for (const x of targets) wash(b, ev, x);
  if (s.mend) nurse(c);
  for (const x of poured(u, id, targets)) refill(ev, x, x.maxMp * s.pours!);
  if (s.raise) raise(ev, to, raisedAt(s, lv));
  const met = targets.filter((x) => !c.dodged.includes(x));
  if (s.sting && met.includes(to) && to.hp > 0) sting(ev, bearer(b, to), s.sting.status, burning(u, s.sting.turns), lasting(u, force(u, s.sting.blow)) * c.boost);
  if (s.own !== 'first') for (const x of s.own ? [u] : met) if (x.hp > 0) bestow(ev, u, id, lv, bearer(b, x), c.longer);
  if (s.smites) for (const x of met) Object.assign(x.mem, talisman(b, u, id));
  lend(b, ev, id, s.own ? [u] : targets);
  if (s.cuts && s.gives?.status !== 'stun') for (const x of met) if (x.hp > 0) interrupt(ev, x);
  if (s.follows) attack(b, ev, u, to.uid, true);
  const left = struck.filter((x) => x.hp > 0);
  // 치다가 쓰러지거나 저려서 굳으면 분신도 이어 치는 것도 그친다
  if (s.blow && !s.later && has(u, 'echo') && canAct(u) && left[0]) {
    const again = roves(id) ? [left[0]] : left;
    ev.push({ t: 'skill', uid: u.uid, skill: id, targets: again.map((x) => x.uid), lv, echo: true });
    strike({ ...c, to: again[0]!, targets: again }, STATUSES.echo.by);
  }
  if (s.blow) u.mem.gust = gustNo(s.blow.elem);
}

/** 마력과 체력을 낸다. 체력을 덜 내게 해 준 연계를 돌려준다 */
function pay({ b, ev, u, id, s, to }: Cast, up: boolean): LinkDef[] {
  const cost = mpCost(u, id);
  const [before, full] = [u.hp, u.mp];
  // 숙련이 오른 그 한 번은 마력을 쓰지 않는다. 남은 마력을 태우는 기술은 예외다
  if (s.mpShare) u.mp -= mpSpend(u, id);
  else if (!up) {
    wager(u, inkCost(u, id) ?? 0);
    u.mp = Math.max(0, u.mp - cost);
  }
  if (cost > 0) ev.push({ t: 'mp', uid: u.uid, mp: u.mp, gain: 0 });
  // 마력의 냄새를 맡는 왕이 있다
  Object.assign(u.mem, { paid: full - u.mp, paidAt: b.round });
  const links = linksOn(b, u, id, to).filter((l) => l.thrift);
  wager(u, stake(u, id, timesOf(links, 'thrift')));
  if (u.hp < before || s.hpCost) ev.push({ t: 'damage', uid: u.uid, amount: before - u.hp, hp: u.hp, kind: 'cost' });
  return links;
}

/** 자료에 적힌 힘으로 때리고, 친 적들을 돌려준다. share는 분신이 따라 하는 몫이다 */
function strike(c: Cast, share = 1): Unit[] {
  const { b, ev, u, id, s, to, targets, boost } = c;
  const { raw, elem, crit } = s.blow!;
  /** 치기 전에 걸려 있던 것만 터뜨린다. 앞의 적이 쓰러지며 옮긴 독은 그대로 남는다 */
  const inks = new Map(targets.map((x) => [x.uid, inksOn(x, id)]));
  const hit = (x: Unit, base: number, wide: boolean): void => {
    if (x.hp <= 0) return;
    const links = c.dodged.includes(x) ? [] : linksOn(b, u, id, x).filter((l) => !l.thrift);
    const extras = links.map((l) => (l.burst ? burstOf(x, l.burst) : 0));
    const at = ev.length;
    const ink = inks.get(x.uid) ?? [];
    const dealt = hurt(b, ev, u, x, base * boost * share * laden(id, ink) * timesOf(links, 'rate'), { kind: 'skill', raw, sure: true, elem, crit, near: s.reach === 'near', wide, sweep: s.target === 'foes', finisher: s.finisher });
    // 튕겨서 들어가지 않은 공격은 걸어 둔 것을 터뜨리지 못한다. 묻은 독은 몸속에 있어 그래도 탄다
    const lit = links.flatMap((l, i) => (dealt > 0 || l.burst ? [{ l, extra: extras[i]! }] : []));
    if (share === 1) ev.splice(at, 0, ...lit.map(({ l }): BattleEvent => ({ t: 'link', link: l.id, by: u.uid, uid: x.uid })));
    for (const { l, extra } of lit) release(c, l, x, dealt, extra);
    if (dealt === 0 || x.hp <= 0) return;
    for (const st of ink) clearStatus(b, ev, x, st);
    envenom(b, ev, u, x, !c.struck.has(x.uid));
    c.struck.add(x.uid);
    smear(ev, u, id, bearer(b, x));
  };
  // 겨눈 적이 갈라지며 새로 나온 것까지 베지는 않는다
  const back = s.through && share === 1 ? behind(b, to) : [];
  for (const x of airyFirst(targets)) hit(x, c.base, s.target === 'foes');
  for (const x of back) hit(x, force(u, s.through!, c.hp), true);
  if (!roves(id)) return targets;
  const struck = [to];
  for (let x = nextPrey(b, u, id, struck); x && canAct(u); x = nextPrey(b, u, id, struck)) {
    ev.push({ t: 'skill', uid: u.uid, skill: id, targets: [x.uid], lv: c.lv, echo: true });
    if (catches(b, u, id, x)) snatch(b, ev, u, id, x);
    hit(x, c.base, false);
    struck.push(x);
  }
  return struck;
}

/** 연계가 터진 뒤의 일. 걸어 둔 것이 풀리며 저마다 다른 덤을 남긴다 */
function release(c: Cast, link: LinkDef, x: Unit, dealt: number, extra: number): void {
  const { b, ev, u } = c;
  if (extra > 0) lose(b, ev, x, extra, 'hit', true, u);
  const low = link.share && dealt > 0 ? weakest(besides(b, u)) : null;
  if (low) mend(ev, low, dealt * link.share!);
  if (link.longer) c.longer = link.longer;
  if (link.spent && x.hp > 0) clearStatus(b, ev, x, link.mark);
}

/** 남은 체력을 모두 빼앗아 제 것으로 삼는다 */
function feast({ b, ev, u, to }: Cast, most: number): void {
  const taken = to.hp;
  hurt(b, ev, u, to, taken, { kind: 'skill', raw: true, sure: true, drain: true });
  if (to.hp > 0) return;
  const full = feasted(u, most, taken);
  ev.push({ t: 'heal', uid: u.uid, amount: full - u.hp, hp: full, from: to.uid });
  u.hp = full;
}

/** 나쁜 상태와 명부에 그어진 획을 씻는다 */
export function wash(b: Battle, ev: BattleEvent[], to: Unit): void {
  cleanse(b, ev, to);
  unname(ev, to);
}

/** 체력을 채운다 */
function nurse({ b, ev, u, id, s, targets, boost }: Cast): void {
  const amount = healPower(u, id) * boost;
  let healed = 0;
  for (const x of targets) {
    const [before, low] = [x.hp, ratio(x) < 0.3];
    mend(ev, x, amount);
    healed += x.hp - before;
    if (low && s.target === 'ally' && x.uid !== u.uid && chance(b.rng, 0.4)) ev.push({ t: 'say', uid: x.uid, text: pick(b.rng, HEAL_THANKS) });
  }
  const { spills } = charmOf(u) ?? {};
  if (spills && s.target === 'ally') for (const x of around(b, u.side)) if (!targets.includes(x)) mend(ev, x, amount * spills, { by: u.uid });
  const foe = karmaTo(b, u);
  if (healed > 0 && foe) hurt(b, ev, u, foe, healed * ARTS.karma.by, { kind: 'skill', raw: true, sure: true, bonus: true });
}

/** 기술이 한 사람에게 거는 상태. longer는 연계 덕에 더 가는 턴이다 */
export function bestow(ev: BattleEvent[], u: Unit, id: SkillId, lv: number, x: Unit, longer = 0): void {
  if (x.hp <= 0) return;
  const { gives } = SKILLS[id];
  const extras = extrasOf(u, id, x);
  if (gives?.status === 'stun') stun(ev, x, givenTurns(gives, lv));
  else if (gives) setStatus(ev, x, gives.status, givenTurns(gives, lv) + longer);
  for (const { status, turns } of extras) setStatus(ev, x, status, turns);
}

/** 붉은 실을 단 사람이 이 기술로 얻은 좋은 상태를, 가장 약해진 동료도 잠깐 얻는다 */
export function lend(b: Battle, ev: BattleEvent[], id: SkillId, targets: readonly Unit[]): void {
  const status = SKILLS[id].gives?.status;
  if (!status || !lendable(status)) return;
  for (const x of targets) {
    const { binds } = charmOf(x) ?? {};
    const to = binds && x.hp > 0 ? weakest(around(b, x.side).filter((m) => m.uid !== x.uid && !targets.includes(m))) : null;
    if (to && !has(to, status)) setStatus(ev, to, status, binds!);
  }
}

/** 한 번 끊긴 적이 부리는 오기. 다음에 기를 터뜨리면 풀리므로 넉넉하게 준다 */
const GRIT = 9;

/** 모으던 기를 흩는다. 한 번 끊긴 적은 오기가 생겨 다음 한 번은 버틴다. 모으고 있지 않았으면 null */
export function interrupt(ev: BattleEvent[], to: Unit): 'broke' | 'held' | null {
  if (!to.charging) return null;
  if (has(to, 'grit')) {
    ev.push({ t: 'block', uid: to.uid }, { t: 'log', text: `${to.name}, 이를 악물고 기를 놓지 않는다`, tone: 'bad' });
    return 'held';
  }
  to.charging = null;
  to.plan = { kind: 'idle' };
  to.tell = null;
  ev.push({ t: 'interrupt', uid: to.uid }, { t: 'log', text: `${to.name}, 모으던 기가 흩어졌다!`, tone: 'good' });
  setStatus(ev, to, 'grit', GRIT);
  return 'broke';
}

export function stun(ev: BattleEvent[], to: Unit, turns: number): void {
  const boss = isBoss(to.mob);
  const cut = interrupt(ev, to);
  if (cut === 'held') return;
  if (!cut && has(to, 'steady')) {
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
  if (stockOf(b, u, item) <= 0) {
    ev.push({ t: 'log', text: '남은 것이 없다', tone: 'plain' });
    return;
  }
  const d = ITEMS[item];
  const pool = itemTargets(b, u, item);
  const to = pool.find((x) => x.uid === target) ?? (d.raise ? pool[0] : u);
  if (!to) {
    ev.push({ t: 'log', text: '쓰러진 사람이 없다', tone: 'plain' });
    return;
  }
  if (spares(u, item) && spend(u, 'saves')) ev.push({ t: 'log', text: `${u.name}, 따로 챙겨 둔 ${josa(d.name, '을', '를')} 꺼냈다`, tone: 'good' });
  else b.bag[item] -= 1;
  ev.push({ t: 'item', uid: u.uid, item, target: to.uid });
  if (d.raise) {
    raise(ev, to, d.raise);
    const { broth } = charmOf(u) ?? {};
    if (broth) for (const x of around(b, u.side)) if (x.uid !== to.uid) mend(ev, x, x.maxHp * broth, { by: u.uid });
  }
  if (d.washes) wash(b, ev, to);
  for (const { to: x, share } of portions(b, u, item, to)) {
    if (d.hp) mend(ev, x, x.maxHp * d.hp * share);
    if (d.mp) refill(ev, x, x.maxMp * d.mp * share);
  }
  ogle(b, ev);
}

/** 먹을 것을 꺼낸 것을 보고, 아직 움직이지 않은 누렁이가 하려던 일을 잊는다. sees는 이 적이 제때 볼 수 있는지다 */
export function ogle(b: Battle, ev: BattleEvent[], sees: (x: Unit) => boolean = () => true): void {
  for (const x of living(b, 'enemy')) {
    if (traitOf(x)?.id !== 'beg' || x.mem.acted === b.round || !canAct(x) || has(x, 'charm') || x.form === 1 || !sees(x)) continue;
    Object.assign(x, { form: 1, stance: 'normal', plan: { kind: 'idle' }, tell: { text: '먹을 것만 쳐다본다', tone: 'info' } });
    ev.push({ t: 'form', uid: x.uid, form: 1 }, { t: 'log', text: `${josa(x.name, '이', '가')} 먹을 것만 쳐다본다`, tone: 'good' });
  }
}

/** 홀리면 넋을 놓거나 제 편을 친다 */
export function charmed(b: Battle, ev: BattleEvent[], u: Unit): void {
  const mates = around(b, u.side).filter((x) => x.uid !== u.uid && !buried(x));
  const tone = u.side === 'ally' ? 'bad' : 'good';
  ev.push({ t: 'act', uid: u.uid });
  if (mates.length === 0 || chance(b.rng, 0.4)) {
    ev.push({ t: 'log', text: `${u.name}, 넋을 놓고 서 있다`, tone });
    return;
  }
  const to = pick(b.rng, mates);
  ev.push({ t: 'log', text: `${u.name}, 홀려서 ${u.side === 'ally' ? '동료를' : '제 편을'} 친다`, tone }, { t: 'melee', uid: u.uid, target: to.uid });
  hurt(b, ev, u, to, u.atk * 0.7, { kind: 'hit' });
}
