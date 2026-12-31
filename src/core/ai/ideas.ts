import { ARTS } from '../../data/classes';
import { habitOf } from '../../data/craft';
import { charmOf } from '../../data/gear';
import { ITEMS, ITEM_IDS, type ItemDef } from '../../data/items';
import { LINKS, LINK_IDS, type LinkDef } from '../../data/links';
import { MOBS, numbTo } from '../../data/mobs';
import { MOB_SKILLS, SKILLS, comboOf, givenTurns, masteryBoost, raisedAt, type ComboDef } from '../../data/skills';
import { STATUSES, statusOf } from '../../data/status';
import { TRAITS } from '../../data/traits';
import {
  BAD, aimable, around, assails, otherOf, avengers, backOf, backWith, bearer, blockedBy, blowsOf, brimming, burning, burstBy, burstOf, called, callersOf, canAct, casts, comboHeal, comboSear, counterPower, critMean, dazesOn, delves, dive, dodges, ducks, elemOf, evades, extrasOf, fallen, fangOf, fangOnce, feasted, forecast, has, healPower, hpSpend, itemTargets, karmaTo, lasts, leftover, linksOn, living, loaded, masteryLv, mended, missOf, mpNeed, mpSpend, pierced, plainDamage, poisonTick, portions, poured, pressed, proof, rackets, ratio, reachable,
  readerOf, ready, rinses, scorches, searOf, seen, sings, skillTargets, slips, smart, soaks, spares, spentOn, springy, rung, stake, startled, stockOf, swings, tainted, tickOf, tiedTo, traitOf, unitOf, wastesHide, watched, weakest,
  FULL, REST_GAIN, SCORCH, SMITE, SURE, SWING_GAIN, force, slickOf, routeOf, roves,
} from '../battle';
import type { Battle, Command, Order, SkillId, StanceId, StatusId, Unit } from '../types';
import { karma } from './foresee';
import { addTricks } from './tricks';
import { W, ails, ambush, atTurn, awaits, bite, bloom, danger, fillWorth, hazy, wiped, wishWorth, finds, halted, harmWorth, hpWorth, hush, incoming, isCaster, lifeWorth, loosed, menace, mpWorth, output, peril, rateOf, type View } from './view';

// 지금 고를 수 있는 일과 저마다의 값어치. 기술의 이름이 아니라 자료에 적힌 힘과 상태로 셈하므로 무엇을 끼워도 통한다

export interface Idea {
  cmd: Command;
  /** 때리는 적과 보통 자세로 들어가는 피해. burst는 연계로 함께 터지는 독이나 곁에서 터진 불쏘시개라 자세를 타지 않고 체력으로 되찾지도 못한다. burns는 불로 때리는 것이고, last는 한 번 버티는 적에게 헛되이 쓰일 마지막 한 대, top은 흉내 내는 적에게 들어갈 가장 센 한 대, split은 다른 적에게서 갈라져 온 몫이다. 갈라져 온 것은 직접 친 것이 아니라 n에 넣지 않는다 */
  hits: { to: Unit; n: number; burst?: number; burns?: boolean; last?: number; top?: number; split?: number }[];
  /** 피해 말고 얻는 것에서 치르는 값을 뺀 것 */
  gain: number;
  /** 그 사람보다 먼저 움직여야 얻는 것. plan은 그 사람이 이미 정한 일이라, 그 일의 차례와 견준다. halts는 그 적이 이번 턴에 때리지 못하게 되는지다 */
  haste: { than: Unit; worth: number; plan?: Order; halts?: boolean }[];
  /** 거는 체력 */
  paid: number;
  /** 이 일 때문에 내가 더 맞게 되는 피해 */
  draws: number;
  /** 준 피해에서 되찾는 몫 */
  back: number;
  /** 모으던 기를 끊는다 */
  cut: boolean;
  /** 턴이 끝날 때에야 떨어진다 */
  later: boolean;
  /** 적의 눈길을 끌어온다 */
  pulls: boolean;
  /** 적이 움직이기 전에 숨는다 */
  hides: boolean;
  /** 쉬거나 물건을 쓴다. 이런 턴에 덜 다치는 노리개가 있다 */
  still: boolean;
  /** 다가가서 때린다 */
  near: boolean;
}
const idea = (cmd: Command, gain = 0): Idea => ({ cmd, hits: [], gain, haste: [], paid: 0, draws: 0, back: 0, cut: false, later: false, pulls: false, hides: false, still: cmd.kind === 'rest' || cmd.kind === 'item', near: cmd.kind === 'attack' || (cmd.kind === 'skill' && SKILLS[cmd.skill].reach === 'near') });

/** 한 번 버티는 적을 치는 마지막 한 대. 그 적은 앞의 타격들만으로 쓰러질 만큼 맞아야 쓰러진다 */
function lastOf(v: View, cmd: Command, to: Unit, n: number): number {
  if (!lasts(v.b, to, elemOf(cmd))) return 0;
  // 등불 곁의 적은 몇 대를 때려도 쓰러지지 않는다
  if (watched(v.b, to) || (cmd.kind !== 'attack' && cmd.kind !== 'skill' && cmd.kind !== 'combo')) return n;
  const each = blowsOf(v.turn, v.me, { ...cmd, target: to.uid }, 'normal');
  return each.length > 1 ? (n * each[each.length - 1]!) / each.reduce((sum, x) => sum + x, 0) : n;
}

/** 흉내 내는 적이 되갚을 가장 센 한 대 */
const topOf = (v: View, cmd: Idea['cmd'], to: Unit): number =>
  traitOf(to)?.id === 'parrot' && (cmd.kind === 'attack' || cmd.kind === 'skill' || cmd.kind === 'combo') ? Math.max(0, ...blowsOf(v.turn, v.me, { ...cmd, target: to.uid }, 'normal')) : 0;

/** 날쌘 적이 이 한 대를 피하느라 숨이 차는 값어치. 뒤이어 치는 사람과 다음 턴의 내가 덕을 본다. 망보기가 알려 준 것이면 다음 턴에는 또 피한다. 신기루를 친 것은 피한 것도 알려 준 것도 아니다 */
function addFeint(v: View, i: Idea, f: Unit): void {
  if (hazy(v, f)) return;
  const gain = (u: Unit): number => harmWorth(v, Math.min(f.hp, rateOf(v, u)));
  const mates = v.mates.filter((m) => m.uid !== v.me.uid && acts(v, m));
  if (slips(v.turn, atTurn(v, f))) i.gain += gain(v.me) * 0.5;
  for (const m of mates) i.haste.push({ than: m, worth: (gain(m) * 0.6) / mates.length });
}
/** 옻이 오르거나 불이 옮거나 저리는 적을 가까이서 치는 값 */
function touchCost(v: View, i: Idea, f: Unit): number {
  if (!i.near || has(v.me, 'vajra')) return 0;
  const numb = traitOf(f)?.id === 'battery' && f.form === 1 && !has(v.me, 'steady') ? harmWorth(v, rateOf(v, v.me)) * TRAITS.battery.turns : 0;
  const itch = traitOf(f)?.id === 'rash' && !has(v.me, 'curse') ? ails(v, v.me, 'curse', Math.min(TRAITS.rash.turns, v.long)) : 0;
  // 졸리면 다음 턴에 쉬거나 막지 못한다
  const doze = traitOf(f)?.id === 'cozy' ? ails(v, v.me, 'drowsy', TRAITS.cozy.turns) : 0;
  const scorch = scorches(f) && !has(v.me, 'burn') ? smart(v.me, 'burn', f.atk * SCORCH) * Math.min(TRAITS.ignite.turns + 1, v.long) : 0;
  return numb + itch + doze + hpWorth(v, v.me, v.me.hp - scorch, v.me.hp);
}
/** 번개를 삼킨 것은 다치지 않고 불이 켜져 세진다 */
function addSpark(v: View, i: Idea, targets: readonly Unit[]): void {
  for (const to of targets) if (soaks(to, elemOf(i.cmd)) && to.form === 0) i.gain -= danger(v, to) * TRAITS.battery.by * Math.min(3, v.long);
}
/** 요란한 일을 하면 놀라 모두를 들이받는 적이 있다. 이 한 번에 쓰러질 것은 들이받지 못한다 */
function addStartle(v: View, i: Idea): void {
  if (!rackets(i.cmd)) return;
  for (const { by, skill } of startled(v.turn)) {
    if (i.hits.some((h) => h.to.uid === by.uid && h.n * SURE + (h.burst ?? 0) >= by.hp)) continue;
    for (const m of v.mates) {
      if (wiped(m)) continue;
      const n = plainDamage(v.turn, by, m, by.atk * MOB_SKILLS[skill].power, { kind: 'skill' });
      if (m.uid === v.me.uid) i.draws += n;
      else i.gain -= hpWorth(v, m, m.hp - n, m.hp);
    }
  }
}
/** 하나를 쓰러뜨리고 남은 피해가 다음 것에게 넘어간다. 여럿을 함께 때리는 것은 저마다 맞으므로 넣지 않는다 */
function addSpill(v: View, i: Idea): void {
  if (i.hits.filter((h) => h.n > 0 || !h.split).length !== 1 && !(i.cmd.kind === 'skill' && roves(i.cmd.skill))) return;
  const line = v.foes.filter((f) => traitOf(f)?.id === 'domino').map((f) => ({ f, own: i.hits.find((h) => h.to === f) }));
  let rest = line.reduce((n, { f, own }) => n + Math.max(0, (own?.n ?? 0) - f.hp), 0);
  for (const { f, own } of line) {
    if (rest <= 0) return;
    const room = f.hp - (own?.n ?? 0);
    if (room <= 0) continue;
    if (own) own.n += rest;
    else i.hits.push({ to: f, n: rest });
    rest -= room;
  }
}
/** 한 대마다 갈라지는 버릇. 갈라진 몫은 가장 약해진 다른 적이 받는다 */
function addCleave(v: View, i: Idea): void {
  const by = habitOf(v.me, 'halve');
  const { cmd } = i;
  if (by === 0 || i.later || (cmd.kind === 'skill' ? !(SKILLS[cmd.skill].blow ?? SKILLS[cmd.skill].follows) || SKILLS[cmd.skill].target === 'foes' : cmd.kind !== 'attack')) return;
  for (const { to, n } of [...i.hits]) {
    const next = n > 0 ? otherOf(v.turn, v.me, to) : null;
    const f = next && v.foes.find((x) => x.uid === next.uid);
    if (!f) continue;
    const own = i.hits.find((h) => h.to === f);
    if (own) own.split = (own.split ?? 0) + n * by;
    else i.hits.push({ to: f, n: 0, split: n * by });
  }
}
/** 칠 때마다 접히는 작은 학. 다 접으면 적들이 되찾을 것을 모두 치르고, 그 전에는 한 대마다 그만큼 가까워진다. 이 한 번에 쓰러질 것은 접지 못한다 */
function addFolds(v: View, i: Idea): void {
  const crane = v.foes.find((f) => traitOf(f)?.id === 'wish' && canAct(atTurn(v, f)));
  const { cmd } = i;
  if (!crane || i.later || (cmd.kind !== 'attack' && cmd.kind !== 'skill' && cmd.kind !== 'combo') || i.hits.some((h) => h.to === crane && h.n * SURE >= atTurn(v, crane).hp)) return;
  const { hits, by } = TRAITS.wish;
  const n = cmd.kind === 'skill' && roves(cmd.skill) ? routeOf(v.turn, v.me, cmd.skill, cmd.target!, 'normal').filter((r) => r.n > 0).length : i.hits.reduce((sum, h) => sum + (h.n > 0 ? Math.max(1, blowsOf(v.turn, v.me, { ...cmd, target: h.to.uid }, 'normal').length) : 0), 0);
  const full = (atTurn(v, crane).mem.folds ?? 0) + n >= hits;
  // 아직 다 접지 못했으면, 다 접을 때쯤 적들이 반쯤 다쳐 있을 것으로 본다
  i.gain -= full ? wishWorth(v, (f) => i.hits.find((h) => h.to === f)?.n ?? 0) : (n / hits) * harmWorth(v, v.foes.reduce((sum, f) => sum + f.maxHp, 0) * by * 0.5);
}
/** 꽹과리를 친 피해가 곁의 적에게 울린다 */
function addRing(v: View, i: Idea): void {
  if (i.later) return;
  for (const h of [...i.hits]) for (const { to, n } of h.n > 0 ? rung(v.b, h.to, Math.min(h.n, h.to.hp)) : []) {
    const x = i.hits.find((y) => y.to.uid === to.uid);
    if (x) x.n += n;
    else i.hits.push({ to, n });
  }
}
/** 불에 한쪽씩 익는 것. 다 익히면 바로 쓰러지고 모두 기운을 차린다. 한쪽만 익혀도 그만큼 가까워진다 */
function addGrill(v: View, i: Idea): void {
  if (i.later) return;
  for (const h of i.hits) {
    if (!h.burns || h.n <= 0 || traitOf(h.to)?.id !== 'fry') continue;
    if ((atTurn(v, h.to).mem.cooked ?? 0) + 1 >= TRAITS.fry.hits) {
      Object.assign(h, { burst: Infinity, last: 0 });
      for (const m of v.mates) mendWorth(v, i, m, m.maxHp * TRAITS.fry.by);
    } else i.gain += harmWorth(v, Math.max(0, h.to.hp - h.n)) / TRAITS.fry.hits;
  }
}
/** 불이나 번개로 그늘을 비추면 뒤이어 치는 사람들의 공격이 온전히 듣는다 */
function addLight(v: View, i: Idea): void {
  const elem = elemOf(i.cmd);
  if (i.later || i.hits.length === 0 || (elem !== 'fire' && elem !== 'bolt')) return;
  const dark = v.foes.filter((f) => traitOf(f)?.id === 'dusky' && atTurn(v, f).mem.lit !== v.b.round);
  if (dark.length === 0) return;
  for (const m of v.mates) {
    if (m.uid === v.me.uid || !acts(v, m)) continue;
    const plan = v.given[m.uid];
    const lost = plan ? shaded(v, m, plan, dark) : (rateOf(v, m) * (1 / TRAITS.dusky.by - 1) * dark.length) / v.foes.length;
    i.haste.push({ than: m, worth: harmWorth(v, lost), plan });
  }
}
/** 이 사람이 정한 일이 그늘에 가려 덜 들어가는 피해 */
function shaded(v: View, m: Unit, { stance, cmd }: Order, dark: readonly Unit[]): number {
  if ((cmd.kind !== 'attack' && cmd.kind !== 'skill') || (cmd.kind === 'attack' && stance === 'counter') || (cmd.kind === 'skill' && SKILLS[cmd.skill].later)) return 0;
  const elem = elemOf(cmd);
  if (elem === 'fire' || elem === 'bolt') return 0;
  const me = unitOf(v.now, m.uid);
  const aimed = cmd.kind === 'skill' && SKILLS[cmd.skill].target === 'foes' ? skillTargets(v.now, me, cmd.skill) : [unitOf(v.now, cmd.target ?? m.uid)];
  return aimed.filter((f) => dark.some((x) => x.uid === f.uid)).reduce((n, f) => {
    const dealt = forecast(v.now, me, { stance, cmd: { ...cmd, target: f.uid } }, true) ?? 0;
    return n + Math.max(0, Math.min(f.hp, dealt / TRAITS.dusky.by) - dealt);
  }, 0);
}
/** 끝장을 보려는 것을 먼저 치면, 이번 턴에 남을 노리던 것까지 나에게 온다 */
function addVow(v: View, i: Idea): void {
  if (i.later) return;
  for (const h of i.hits) {
    if (traitOf(h.to)?.id !== 'sworn' || h.n <= 0 || h.n * SURE >= h.to.hp) continue;
    for (const t of v.threats) {
      const m = t.from === h.to.uid && !t.wide && t.to !== v.me.uid ? v.mates.find((x) => x.uid === t.to) : undefined;
      if (!m) continue;
      const mine = plainDamage(v.b, h.to, v.me, (t.blow / Math.max(1, plainDamage(v.b, h.to, m, 1, { kind: 'hit' }))), { kind: 'hit' }) * t.odds;
      i.haste.push({ than: h.to, worth: hpWorth(v, m, m.hp - t.amount, m.hp) - hpWorth(v, v.me, v.me.hp - mine, v.me.hp) - lifeWorth(v, 0.3) * falling(mine / v.me.hp) });
    }
  }
}
/** 던져진 원반은 그 뒤에 맞히면 돌아오지 못한다. 그래서 늦게 칠수록 뒷줄이 덜 맞는다 */
function addDrop(v: View, i: Idea): void {
  if (i.later) return;
  for (const h of i.hits) {
    const f = h.n > 0 && h.n * SURE < h.to.hp && traitOf(h.to)?.id === 'boomerang' ? v.acting.find((x) => x.uid === h.to.uid) : undefined;
    if (!f) continue;
    const worth = v.threats.filter((t) => t.from === f.uid).reduce((n, t) => {
      const m = v.mates.find((x) => x.uid === t.to && x.row === 1);
      return m ? n + hpWorth(v, m, m.hp - t.amount, m.hp) : n;
    }, 0);
    i.gain += worth;
    i.haste.push({ than: f, worth: -worth });
  }
}
/** 때리는 일에 새 성질들이 보태는 것 */
function addQuirks(v: View, i: Idea): void {
  addRing(v, i);
  addGrill(v, i);
  addLight(v, i);
  addVow(v, i);
  addDrop(v, i);
  addTricks(v, i);
}
/** 남은 체력에 견준 몫이 이만한 한 대에, 운까지 따져 쓰러질 확률 */
const falling = (share: number): number => Math.max(0, Math.min(1, (share - SURE) / (2 * (1 - SURE))));
/** 가까이서 누른 것이 튕겨 올라 뒷줄을 덮친다. 이 한 번에 쓰러질 것은 튀지 못한다. 누르자마자 튀므로, 뒷사람이 마저 쓰러뜨릴 것이어도 튄다 */
function addBounce(v: View, i: Idea): void {
  if (!i.near || i.later) return;
  for (const h of i.hits) {
    const [f, trait] = [atTurn(v, h.to), traitOf(h.to)];
    if (trait?.id !== 'spring' || h.n <= 0 || h.n * SURE >= f.hp || !springy(v.b, f)) continue;
    // 할 일을 마친 뒤의 나를 보고 고른다
    const to = pressed({ ...v.turn, units: v.turn.units.map((x) => (x.uid === v.me.uid ? spentOn(v.turn, x, i.cmd, f, h.n) : x)) }, f);
    if (!to || wiped(to)) continue;
    const n = plainDamage(v.turn, f, to, f.atk * MOB_SKILLS[trait.skill].power, { kind: 'skill' });
    if (to.uid === v.me.uid) i.draws += n;
    // 이겨서 얻을 만큼 크게 쳐서, 동료를 쓰러뜨릴 일은 하지 않게 한다
    else i.gain -= hpWorth(v, to, to.hp - n, to.hp) + falling(n / to.hp) * W.win;
  }
}
/** 이름이 불린 사람은 나서서 치지 않는다. 치면 홀려서 다음 턴에 넋을 놓거나 동료를 친다. 부른 것을 이 한 번에 쓰러뜨리면 대답할 데가 없다 */
function addAnswer(v: View, i: Idea, who: readonly Unit[] = [v.me]): void {
  if (!assails(i.cmd)) return;
  for (const u of who) {
    const callers = callersOf(v.turn, u).filter((f) => !i.hits.some((h) => h.to.uid === f.uid && h.n * SURE >= f.hp));
    if (callers.length > 0 && !proof(u, 'charm')) i.gain -= W.win;
  }
}
/** 이 일을 하면 곧바로 되물 적. 이 한 번에 함께 쓰러질 것은 되물지 못한다 */
export const biters = (v: View, i: Idea): Unit[] =>
  i.later ? [] : avengers(v.turn, unitOf(v.turn, v.me.uid), i.hits.filter((h) => h.n > 0).map((h) => h.to.uid)).filter((f) => !i.hits.some((h) => h.to.uid === f.uid && h.n * SURE >= f.hp));
/** 되받아 맞을 때, 미꾸라지의 버릇이 흘려 내고 남는 몫 */
export const grazed = (u: Unit): number => 1 - slickOf(u);
/** 곁의 적을 때리면 곧바로 되무는 적이 있다 */
function addRevenge(v: View, i: Idea): Idea {
  for (const f of biters(v, i)) i.draws += plainDamage(v.turn, f, v.me, f.atk * TRAITS.avenge.by, { kind: 'hit' }) * grazed(v.me);
  return i;
}
/** 불에 맞은 불쏘시개가 터지면 다른 불쏘시개로 옮아 모두 터진다. 곁의 적이 함께 다치는 몫을 더한다 */
function addBlast(v: View, i: Idea): void {
  const dry = v.foes.filter((f) => traitOf(f)?.id === 'tinder');
  if (!i.hits.some((h) => h.burns && h.n > 0 && dry.includes(h.to))) return;
  const all = dry.reduce((n, f) => n + f.maxHp * TRAITS.tinder.by, 0);
  for (const f of v.foes) {
    const burst = dry.includes(f) ? Infinity : all;
    const h = i.hits.find((x) => x.to === f);
    if (h) Object.assign(h, { burst: (h.burst ?? 0) + burst, last: 0 });
    else i.hits.push({ to: f, n: 0, burst });
  }
}

/** 불을 본 불나방은 그 자리에서 불을 쓴 사람에게 몸을 던지고 진다 */
function addFlutter(v: View, i: Idea): void {
  if (elemOf(i.cmd) !== 'fire') return;
  for (const f of v.foes) {
    const d = dive(v.b, f, v.me);
    const h = i.hits.find((x) => x.to === f);
    // 그 불에 먼저 쓰러질 것은 달려들지 못한다
    if (!d || (h && !i.later && h.n * SURE >= atTurn(v, f).hp)) continue;
    const { to, n } = d;
    if (to.uid === v.me.uid) i.draws += n;
    else i.gain -= hpWorth(v, to, to.hp - n, to.hp);
    if (h) Object.assign(h, { burst: Infinity, last: 0 });
    else i.hits.push({ to: f, n: 0, burst: Infinity });
  }
}

/** 이번 턴에 고른 대로 나서는 사람인지. 명령은 턴이 시작될 때 정하므로 지금의 모습으로 가린다. 홀렸거나 이름이 불린 사람은 나서지 못한다 */
function acts({ now }: View, u: Unit): boolean {
  const x = unitOf(now, u.uid);
  return canAct(x) && !has(x, 'charm') && !called(now, x);
}

/** 더 걸리는 턴. 이미 걸려 있으면 늘어나는 만큼만 친다. 이번 턴에 씻어 낼 적에게는 걸어 봐야 남지 않는다 */
function longer(v: View, to: Unit, s: StatusId, turns: number): number {
  if (rinses(to)) return 0;
  const now = Math.max(0, (to.status[s] ?? 0) - 1);
  return Math.max(0, Math.min(turns, v.long) - Math.min(now, v.long));
}

/** 주인이나 왕과 싸울 때 곁에 선 적은 덜 친다 */
const minor = (v: View, f: Unit): number => (v.b.boss && f.mob !== v.b.boss ? 0.3 : 1);
/** 앞으로 이만큼의 턴 동안 그 적이 맞을 피해 */
const doom = (v: View, f: Unit, turns: number): number => minor(v, f) * Math.min(f.hp, v.pace * turns);

/** 실로 이어져, 이것에게 건 나쁜 상태가 옮아 갈 다른 적들 */
const wiredTo = (v: View, to: Unit): Unit[] => (traitOf(to)?.id === 'wired' ? v.foes.filter((x) => x.uid !== to.uid && !has(x, 'under')) : []);
/** 건 것이 저에게 도로 꽂혀 잃을 몫. 굳거나 홀리면 그동안 아무것도 못 한다 */
function backfire(v: View, s: StatusId, turns: number): number {
  if (proof(v.me, s) || (s === 'stun' && has(v.me, 'steady'))) return 0;
  if (s === 'stun' || s === 'charm') return harmWorth(v, rateOf(v, v.me)) * Math.min(turns, v.long);
  const tick = s === 'burn' ? v.foes[0]!.atk * SCORCH : s === 'poison' ? v.me.maxHp * 0.06 : 0;
  return ails(v, v.me, s, Math.min(turns, v.long)) + hpWorth(v, v.me, v.me.hp - tick * Math.min(turns, v.long), v.me.hp);
}
/** 상태 하나가 하는 일의 값어치. 실 나팔에 건 것은 곁의 적에게 건 값까지 더한다 */
function addStatus(v: View, i: Idea, who: Unit, s: StatusId, turns: number, echoed = false): void {
  // 견줄 피해(rates)가 모두 끝낸 싸움의 것이라, 제 몸에 걸 때도 그 싸움의 나로 셈한다. 액막이가 서 있으면 적에게 거는 것은 그것이 받는다
  const to = bearer(v.b, unitOf(v.b, who.uid));
  if (traitOf(to)?.id === 'refute' && BAD.includes(s)) {
    i.gain -= backfire(v, s, turns);
    return;
  }
  if (!echoed && !statusOf(s).good) for (const x of wiredTo(v, to)) addStatus(v, i, x, s, turns, true);
  if (numbTo(to.mob, s)) return;
  const d = statusOf(s);
  const more = longer(v, to, s, turns);
  const mates = v.mates.filter((m) => m.uid !== v.me.uid && acts(v, m));
  if (to.side === 'enemy') {
    if (s === 'stun') return addStun(v, i, to, turns);
    if (sings(to) && !sings({ ...to, status: { ...to.status, [s]: 1 } })) i.gain += hush(v, to, more);
    if (d.takes) {
      i.gain += harmWorth(v, doom(v, to, more) * (d.takes - 1));
      if (!has(to, s)) for (const m of mates) i.haste.push({ than: m, worth: harmWorth(v, Math.min(to.hp, rateOf(v, m)) * (d.takes - 1)) });
    }
    if (d.deals) {
      i.gain += (1 - d.deals) * danger(v, to) * more;
      if (!has(to, s)) i.haste.push({ than: to, worth: (1 - d.deals) * menace(v, to) });
    }
    if (s === 'frost') {
      i.gain += harmWorth(v, doom(v, to, more) * to.evade * 0.5) + 0.05 * danger(v, to) * more;
      if (!has(to, s)) addHalt(v, i, to);
    }
    addLinks(v, i, to, s);
    return;
  }
  // 제 몸에 걸면 이번 턴을 쓰므로 다음 턴부터 셈한다
  const after = to.uid === v.me.uid ? Math.max(0, Math.min(more, v.long - 0.5)) : more;
  if (d.deals || d.hits || s === 'echo') {
    const lift = has(to, s) ? 0 : output(v.b, { ...to, status: { ...to.status, [s]: 1 } }) - rateOf(v, to);
    i.gain += harmWorth(v, lift * after);
    if (lift > 0 && to.uid !== v.me.uid && acts(v, to)) i.haste.push({ than: to, worth: harmWorth(v, lift) });
  }
  const own = rateOf(v, v.me);
  if (s === 'venom') i.gain += harmWorth(v, poisonTick(v.me) * (after > 0 ? Math.min(after + 2, v.long) : 0) * (v.me.arts.includes('contagion') ? ARTS.contagion.by : 1));
  else if (s === 'vamp') i.gain += hpWorth(v, v.me, v.me.maxHp * 0.6, Math.min(v.me.maxHp * 1.1, v.me.maxHp * 0.6 + own * STATUSES.vamp.by * after));
  else if (s === 'hide') i.gain += (has(to, 'hide') ? 0 : harmWorth(v, ambush(v.me)) * (v.long > 1 ? 1 : 0.3));
  else if (s === 'taunt') addTaunt(v, i, more);
  addShelter(v, i, to, s, more);
  addLinks(v, i, to, s);
}

/** 맞지 않게 해 주는 상태들. 그 상태가 막아 주는 비율 */
const SHELTER: Partial<Record<StatusId, number>> = { vajra: 1, dodge: STATUSES.dodge.by, ward: 1 - STATUSES.ward.takes, hide: 0.5 };
function addShelter(v: View, i: Idea, to: Unit, s: StatusId, more: number): void {
  const part = SHELTER[s];
  if (!part || has(to, s)) return;
  // 숨어도 찾아내는 적의 것은 그대로 맞는다
  const bare = (from: string): boolean => s === 'hide' && v.foes.some((f) => f.uid === from && finds(f, to));
  const blow = incoming(v, to.uid, (t) => (bare(t.from) ? 0 : 1));
  // 덜 맞게 하는 것은 버텨 낼 때만, 피하게 하는 것은 그만한 확률로 목숨을 살린다
  const rest = peril(v, to.uid, to.hp, statusOf(s).takes ? { take: () => 1 - part } : { keep: (t) => (bare(t.from) ? 1 : 1 - part) });
  const saved = hpWorth(v, to, to.hp - blow, to.hp) * part + lifeWorth(v, 0.2) * (peril(v, to.uid, to.hp) - rest);
  // 느린 사람이 먼저 움직이는 동안에는 먼저 걸리던 것도 맨 나중에 걸린다
  if (s === 'hide' || v.b.law?.id === 'slow') i.haste.push(...foesOn(v, to).map((f) => ({ than: f, worth: saved / Math.max(1, foesOn(v, to).length) })));
  else i.gain += saved;
  // 다음 턴부터 덜 몫. 숨어도 찾아내는 적의 것은 덜지 못한다
  const later = v.foes.reduce((n, f) => n + (bare(f.uid) ? 0 : danger(v, f)), 0) / v.mates.length;
  i.gain += later * part * Math.max(0, Math.min(more - 1, v.long - 1));
}
/** 얼거나 굳으면 피지 못하는 꽃봉오리를 멈춘다 */
function addHalt(v: View, i: Idea, to: Unit): void {
  if (traitOf(to)?.id === 'bloom') i.haste.push({ than: to, worth: bloom(v, to) * 0.6 });
}
/** 치명타로 홀리는 노리개. 여러 번 때릴수록 홀리기 쉽고, 쓰러질 적은 홀려 봐야 소용없다 */
function addDaze(v: View, i: Idea, sure = false): Idea {
  const { cmd } = i;
  if (i.later || (cmd.kind !== 'attack' && cmd.kind !== 'skill' && cmd.kind !== 'combo')) return i;
  for (const { to, n } of i.hits) {
    const dazes = dazesOn(v.me, to);
    if (!dazes || n <= 0 || n >= to.hp || numbTo(to.mob, dazes.status)) continue;
    const odds = sure ? 1 : 1 - (1 - v.me.crit / 100) ** blowsOf(v.turn, v.me, { ...cmd, target: to.uid }, 'normal').length;
    i.haste.push({ than: to, worth: menace(v, to) * odds });
    i.gain += danger(v, to) * Math.min(dazes.turns, v.long) * odds;
  }
  return i;
}
const foesOn = (v: View, to: Unit): Unit[] => v.foes.filter((f) => v.threats.some((t) => t.from === f.uid && t.to === to.uid));

/** 적의 눈길을 끌어온다. 다른 사람이 덜 맞고 내가 더 맞는다 */
function addTaunt(v: View, i: Idea, more: number): void {
  if (has(v.me, 'taunt')) return;
  i.pulls = true;
  for (const m of v.mates) {
    if (m.uid === v.me.uid) continue;
    const n = v.threats.reduce((sum, t) => sum + (t.to === m.uid && !t.wide ? t.amount : 0), 0);
    const all = incoming(v, m.uid);
    i.gain += hpWorth(v, m, m.hp - all, m.hp - all + n) + lifeWorth(v, 0.2) * (peril(v, m.uid, m.hp) - peril(v, m.uid, m.hp, { keep: (t) => (t.wide ? 1 : 0) }));
    i.draws += n * STATUSES.taunt.takes;
  }
  i.draws -= incoming(v, v.me.uid) * (1 - STATUSES.taunt.takes);
  // 저희끼리 물려던 것까지 나에게 온다
  for (const t of v.threats) {
    const own = v.foes.some((f) => f.uid === t.to) && v.threats.find((x) => x.from === t.from && x.to === v.me.uid);
    if (own) i.draws += t.odds * own.lands * own.blow * STATUSES.taunt.takes;
  }
  // 다음 턴부터는 막는 자세로 받아 내는 몫을 어림한다
  i.gain += v.foes.reduce((n, f) => n + danger(v, f), 0) * 0.4 * Math.max(0, Math.min(more - 1, v.long - 1)) * Math.min(1, ratio(v.me) * 1.5);
}

function addStun(v: View, i: Idea, to: Unit, turns: number): void {
  if (to.charging) return;
  if (has(to, 'steady') || has(to, 'stun')) return;
  const boss = to.mob === v.b.boss;
  i.haste.push({ than: to, worth: halted(v, to) + (brimming(to) ? 0.35 : 0) }, ...loosed(v, to));
  i.gain += hush(v, to, turns);
  // 주인은 이번 턴만 묶인다
  if (!boss) i.gain += danger(v, to) * Math.min(turns, v.long);
  addHalt(v, i, to);
}

/** 이 상태를 걸어 두면 동료가 터뜨릴 연계의 값어치. 이미 걸려 있으면 더 얻을 것이 없다 */
function addLinks(v: View, i: Idea, to: Unit, s: StatusId): void {
  const prey = v.foes.find((f) => f.mob === v.b.boss) ?? v.foes[0];
  if (has(to, s) || !prey) return;
  for (const key of LINK_IDS) {
    const l = LINKS[key];
    if (l.mark !== s || l.pair[0] !== v.me.cls) continue;
    const mate = v.mates.find((m) => m.cls === l.pair[1] && canAct(m));
    if (!mate || (l.on === 'taker' && mate.uid !== to.uid)) continue;
    const best = Math.max(0, ...l.by.filter((id) => mate.slots.includes(id) && (mate.cooldown[id] ?? 0) <= 1 && unitOf(v.now, mate.uid).mp >= mpNeed(mate, id)).map((id) => linkWorth(v, l, mate, id, l.on === 'foe' ? to : prey)));
    // 바로 이어서 치면 온전히, 다음 턴이면 그사이 어긋날 수 있어 덜 친다
    i.gain += best * 0.5;
    if (acts(v, mate)) i.haste.push({ than: mate, worth: best * 0.3 });
  }
}
/** 연계 하나가 더해 주는 것 */
function linkWorth(v: View, l: LinkDef, by: Unit, id: SkillId, to: Unit): number {
  if (l.thrift) return hpWorth(v, by, by.hp - stake(by, id), by.hp - stake(by, id, l.thrift));
  if (l.longer) return harmWorth(v, doom(v, to, l.longer) * (STATUSES.broken.takes - 1));
  // 터지는 피해는 예상치에 이미 들어 있다. 터진 독은 사라지므로 두었으면 마저 입혔을 만큼을 뺀다
  if (l.burst) return -harmWorth(v, Math.min(to.hp, burstOf(to, Math.min(1, v.long / Math.max(1, to.status.poison ?? 0)))));
  const n = forecast(v.b, by, { stance: 'normal', cmd: { kind: 'skill', skill: id, target: to.uid } }, true) ?? 0;
  if (l.rate) return harmWorth(v, Math.min(to.hp, n) * (l.rate - 1));
  if (l.share) {
    const low = weakest(v.mates.filter((m) => m.uid !== by.uid));
    return !low ? 0 : hpWorth(v, low, low.hp, Math.min(low.maxHp, low.hp + n * l.share));
  }
  return 0;
}

/** 이번 턴에 피를 꾸어 주려는 왕과, 이 사람을 채워 줄 양 */
function lending(v: View, x: Unit): { boss: Unit; lent: number; interest: number } | null {
  const boss = v.acting.find((f) => f.mob === v.b.boss);
  const rule = boss && MOBS[boss.mob!].rule;
  return rule?.kind === 'loan' && casts(boss!, rule.lend) ? { boss: boss!, lent: Math.min(x.maxHp - x.hp, x.maxHp * rule.heals), interest: rule.interest } : null;
}
/** 이만큼 되찾으면 복조리가 걸러 가장 다친 적을 고칠 몫 */
function siftedWorth(v: View, amount: number): number {
  const low = weakest(v.foes);
  const sieves = v.foes.filter((f) => traitOf(f)?.id === 'sieve' && canAct(f)).length;
  return low && sieves > 0 ? harmWorth(v, Math.min(low.maxHp - low.hp, amount * TRAITS.sieve.by * sieves)) : 0;
}
/** 이만큼 고치는 값어치. 맞은 뒤에 고치면 이번 턴에 맞을 것까지 채운다. 한 실에 묶인 사람은 함께 낫는다 */
function mendWorth(v: View, i: Idea, x: Unit, heal: number, shared = false): void {
  const amount = mended(x, heal);
  const knot = shared ? undefined : tiedTo(v.b, x);
  if (knot) mendWorth(v, i, knot, Math.min(x.maxHp - x.hp, amount), true);
  const filled = (hp: number): number => hpWorth(v, x, hp, Math.min(x.maxHp, hp + amount));
  // 왕이 먼저 채워 준 몫은 고칠 것이 없다. 왕보다 먼저 고치면 그만큼 빚을 덜 지고, 이자도 덜 뜯긴다
  const loan = lending(v, x);
  if (loan) {
    const saved = (loan.lent - Math.min(loan.lent, Math.max(0, x.maxHp - x.hp - amount))) * loan.interest;
    i.haste.push({ than: loan.boss, worth: hpWorth(v, x, x.maxHp - saved, x.maxHp) });
  }
  const later = filled(x.hp + (loan?.lent ?? 0) - Math.min(x.hp - 1, incoming(v, x.uid) * 0.7));
  i.gain += later - siftedWorth(v, Math.min(x.maxHp - x.hp, amount));
  // 그냥 두면 이번 턴에 쓰러질 사람은 맞기 전에 고쳐야 산다
  const saves = lifeWorth(v, 0.2) * (peril(v, x.uid, x.hp) - peril(v, x.uid, Math.min(x.maxHp, x.hp + amount)));
  const by = foesOn(v, x);
  for (const f of by) i.haste.push({ than: f, worth: (filled(x.hp) - later + saves) / by.length });
}

/** 씻어 내는 값어치. 상태마다 앞으로 끼칠 해로 셈한다 */
function washWorth(v: View, x: Unit): number {
  if (!tainted(x)) return 0;
  const bad = BAD.filter((s) => has(x, s)).reduce((n, s) => {
    const turns = Math.min(x.status[s] ?? 0, v.long);
    if (s === 'stun' || s === 'charm') return n + harmWorth(v, rateOf(v, x)) * Math.min(turns, 1.5) + 0.05;
    const sting = s === 'burn' || s === 'poison' ? hpWorth(v, x, x.hp - tickOf(x, s) * turns, x.hp) : 0;
    return n + sting + ails(v, x, s, turns);
  }, 0);
  // 명부에 획이 찰수록 급하다
  return bad + 0.08 * (x.mem.named ?? 0) ** 2;
}

/** 홀린 사람을 삼키려고 기다리는 왕보다 먼저 정신을 차리게 한다. 삼켜지면 뱉을 때까지 한 사람이 빠진다 */
function addWake(v: View, i: Idea, x: Unit): void {
  const maw = v.acting.find((f) => awaits(f, x));
  if (maw) i.haste.push({ than: maw, worth: harmWorth(v, rateOf(v, x) * Math.min(2, v.long)) });
}

/** 쓰러진 사람을 일으키는 값어치 */
const raiseWorth = (v: View, x: Unit, share: number): number => lifeWorth(v, share) + harmWorth(v, (isCaster(x) ? x.maxMp * 0.3 : x.atk) * Math.min(3, v.long)) - siftedWorth(v, x.maxHp * share);

/** 내 차례가 왔을 때 서 있을 사람인지 */
const up = (v: View, x: Unit): boolean => unitOf(v.turn, x.uid).hp > 0;

/** 턴 끝에 터지는 기술은 그사이에 적이 쓰러질 수 있어 조금 깎아 본다 */
const LATER = 0.85;
/** 모은 기를 끊는 것. 덜 맞는 몫에 더한다 */
const CUT = 0.15;
function addCut(v: View, i: Idea, f: Unit): void {
  if (!loaded(f)) return;
  i.cut = true;
  i.haste.push({ than: f, worth: CUT + menace(v, f), halts: true });
}

/** 이어 치거나 옮겨 다니는 기술에 맞는 적들. 겨눈 적이 첫 대를 피해도 그다음 것은 맞는다 */
function addRoute(v: View, i: Idea, id: SkillId, first: Unit): void {
  const route = routeOf(v.turn, v.me, id, first.uid, 'normal');
  for (const x of v.foes) {
    const blows = route.filter((r) => r.to.uid === x.uid && r.n > 0).map((r) => r.n * sharp(v.me));
    if (blows.length === 0) continue;
    i.hits.push({ to: x, n: blows.reduce((n, y) => n + y, 0), last: lasts(v.b, x) ? blows.at(-1)! : 0, top: Math.max(...blows) });
    i.gain += crackWorth(v, x, i.cmd, blows.length) - touchCost(v, i, x);
  }
}
/** 걸린 것을 터뜨리면 잃는, 그것들이 마저 해 주었을 일 */
const shedWorth = (v: View, x: Unit, of: readonly StatusId[]): number =>
  of.filter((s) => has(x, s)).reduce((sum, s) => {
    const left = Math.min(x.status[s] ?? 0, v.long);
    if (s === 'burn' || s === 'poison') return sum + harmWorth(v, Math.min(x.hp, tickOf(x, s) * left));
    const { takes } = statusOf(s);
    return sum + (takes ? harmWorth(v, doom(v, x, Math.max(0, left - 1)) * (takes - 1)) : 0.05 * danger(v, x) * left);
  }, 0);
/** 부적을 붙인 사람이 맞을 때마다 떨어질 벼락의 값어치. 다음 턴부터도 비슷하게 맞을 것으로 보고, 이미 붙어 있으면 늘어나는 턴만 센다 */
function smiteWorth(v: View, id: SkillId, x: Unit, turns: number): number {
  const power = force(v.me, SKILLS[id].smites!) * masteryBoost(masteryLv(v.me, id));
  const once = v.threats.filter((t) => t.to === x.uid).reduce((sum, t) => {
    const f = v.foes.find((y) => y.uid === t.from);
    return !f || soaks(f, SMITE.elem) ? sum : sum + t.odds * t.lands * Math.min(f.hp, plainDamage(v.b, v.me, f, power, SMITE));
  }, 0);
  const span = (n: number): number => (n <= 0 ? 0 : 1 + LATER * (Math.min(n, v.long) - 1));
  return harmWorth(v, once * Math.max(0, span(turns) - span(x.status.favor ?? 0)));
}

function skillIdeas(v: View, id: SkillId): Idea[] {
  const { b, me } = v;
  if (blockedBy(b, me, id) !== null) return [];
  const s = SKILLS[id];
  const lv = masteryLv(me, id);
  const boost = masteryBoost(lv);
  const wide = s.target === 'foes' || s.target === 'allies';
  // 내 차례에 아직 쓰러져 있는 사람은 고칠 수 없고, 아직 약해지지 않은 적은 빨아들일 수 없다
  const pool = skillTargets(b, me, id).filter((x) => (s.target !== 'ally' || up(v, x)) && (!s.prey || v.onTurn.get(x.uid)! <= x.maxHp * s.prey));
  return (wide || s.target === 'self' ? [pool] : pool.map((x) => [x])).map((targets) => {
    const to = targets[0]!;
    const i = idea(wide || s.target === 'self' ? { kind: 'skill', skill: id } : { kind: 'skill', skill: id, target: to.uid });
    i.paid = hpSpend(b, me, id, to);
    i.gain -= mpWorth(v, me, mpSpend(me, id)) + hpWorth(v, me, me.hp - i.paid, me.hp);
    i.back = backWith(me, id);
    i.later = s.later === true;
    i.hides = s.swift === true && s.gives?.status === 'hide';
    for (const x of targets) {
      const now = atTurn(v, x);
      const blow = s.blow || s.follows ? (forecast(v.turn, me, { stance: 'normal', cmd: { kind: 'skill', skill: id, target: x.uid } }, true) ?? 0) : 0;
      // 액막이가 서 있으면 불씨와 독은 그것이 받는다
      const host = bearer(b, x);
      const sear = searOf(me, id, host);
      const missed = evades(v.turn, me, id, now);
      // 옮겨 다니는 기술에 맞는 것은 한꺼번에 센다
      const strikes = s.blow !== undefined && !missed && !roves(id);
      if (dodges(v.turn, me, id, now) || (s.follows && ducks(v.turn, me, now))) addFeint(v, i, x);
      if (strikes || s.follows) i.gain -= touchCost(v, i, x);
      if (s.follows) {
        const n = (blow + extraOf(v, x)) * sharp(me) * lands(me, now);
        i.hits.push({ to: x, n, last: lastOf(v, i.cmd, x, n), top: topOf(v, i.cmd, x) });
        i.draws += reprisal(v, x, swings(me, s.gives?.status).length);
      } else if (s.blow && strikes) {
        const links = linksOn(b, me, id, x);
        const burst = burstBy(links, x);
        // 턴마다 탈 몫은 아래에서 따로 셈한다
        const n = (blow - (bearer(v.turn, now) === now ? sear.all : 0) - burst) * sharp(me, s.blow.crit) * (s.later ? LATER : 1);
        // 버틴 뒤에 터지는 독은 견디지 못한다
        i.hits.push({ to: x, n, burst, burns: s.blow.elem === 'fire', last: burst > 0 ? 0 : lastOf(v, i.cmd, x, n), top: topOf(v, i.cmd, x) });
        for (const l of links) if (l.share || l.longer || l.burst) i.gain += linkWorth(v, l, me, id, x);
        if (s.bursts) i.gain -= shedWorth(v, now, s.bursts.of);
      }
      if (s.sting && !missed && traitOf(host)?.id === 'refute') i.gain -= backfire(v, s.sting.status, burning(me, s.sting.turns));
      else if (s.sting && !missed) {
        for (const y of [host, ...wiredTo(v, host)]) {
          i.gain += harmWorth(v, Math.min(y.hp, searOf(me, id, y).tick * longer(v, y, s.sting.status, burning(me, s.sting.turns) + 1)));
          addLinks(v, i, y, s.sting.status);
        }
      }
      if (s.coats && !missed) i.gain += coatWorth(v, x, s.gives?.status);
      if (s.follows) i.gain += swingWorth(v, x, s.gives?.status);
      if (s.mend) mendWorth(v, i, x, healPower(me, id) * boost);
      if (s.raise) i.gain += raiseWorth(v, x, raisedAt(s, lv));
      if (s.washes) {
        i.gain += washWorth(v, x);
        addWake(v, i, x);
      }
      if (s.gives && (s.own || !missed)) addStatus(v, i, s.own ? me : x, s.gives.status, givenTurns(s.gives, lv));
      if (s.smites && s.gives) i.gain += smiteWorth(v, id, x, givenTurns(s.gives, lv) + 1);
      if (!missed) for (const { status, turns } of extrasOf(me, id, x)) addStatus(v, i, x, status, turns);
      if (s.cuts && !missed) addCut(v, i, x);
      if (s.shakes && has(x, 'under')) {
        i.haste.push({ than: x, worth: menace(v, x) });
        // 숨은 왕을 끌어내면 나머지 사람이 왕을 칠 수 있다
        if (x.mob === b.boss) i.gain += harmWorth(v, v.pace * 0.5);
      }
      if (strikes || s.follows) i.gain += crackWorth(v, x, i.cmd);
      if (s.feasts && !missed) {
        // 자세와 상관없이 남은 체력을 모두 빼앗는다. 한 번 버티는 적에게서는 빼앗지 못한다
        i.hits.push(lasts(b, x) ? { to: x, n: x.hp - 1, last: x.hp - 1 } : { to: x, n: Infinity });
        if (!lasts(b, x)) i.gain += hpWorth(v, me, me.hp, feasted(me, s.feasts, x.hp));
      }
    }
    if (roves(id)) addRoute(v, i, id, to);
    // 뒤로 베인 적의 몫은 갈라지지 않는다
    addCleave(v, i);
    for (const h of pierced(b, me, id, to, 'normal')) {
      const n = h.n * sharp(me);
      const hit = { to: h.to, n, last: lasts(b, h.to, s.blow?.elem) ? n : 0, top: h.n };
      const own = i.hits.find((x) => x.to.uid === h.to.uid);
      if (own) Object.assign(own, hit, { n: n + own.n });
      else i.hits.push(hit);
    }
    addSpill(v, i);
    addBlast(v, i);
    addFlutter(v, i);
    addSpark(v, i, targets);
    addStartle(v, i);
    addFolds(v, i);
    addQuirks(v, i);
    addBounce(v, i);
    addAnswer(v, i);
    addRevenge(v, i);
    // 한 사람을 고치면 곁의 사람도 함께 낫는 노리개가 있다
    const { spills } = charmOf(me) ?? {};
    if (s.mend && spills && s.target === 'ally') for (const x of around(b, 'ally')) if (x.uid !== to.uid) mendWorth(v, i, x, healPower(me, id) * boost * spills);
    if (s.refills) i.gain += fillWorth(v, me, Math.min(me.maxMp - me.mp, me.maxMp * s.refills)) * (mpRatio(me) < 0.3 ? 2.2 : 1);
    for (const x of poured(me, id, targets)) i.gain += fillWorth(v, x, Math.min(x.maxMp - x.mp, x.maxMp * s.pours!));
    const f = s.mend ? karmaTo(b, me) : null;
    if (f && !hazy(v, f)) {
      const n = karma(b, me, f, targets.reduce((sum, x) => sum + Math.max(0, Math.min(x.maxHp - x.hp, healPower(me, id) * boost)), 0), { stance: 'normal', cmd: i.cmd }) * sharp(me);
      i.hits.push({ to: f, n, last: lasts(b, f) ? n : 0 });
    }
    return addDaze(v, i, s.blow?.crit);
  });
}
/** 껍데기를 깎거나 다리를 떨어뜨리는 값어치. 한 겹마다 다음 한 대가 제대로 들어가고, 다리 하나마다 한 대씩 덜 맞는다 */
function crackWorth(v: View, f: Unit, cmd: Command, times?: number): number {
  const { shell = 0, arms = 1 } = f.mem;
  if ((shell === 0 && arms === 1) || (cmd.kind !== 'attack' && cmd.kind !== 'skill' && cmd.kind !== 'combo')) return 0;
  const hits = times ?? blowsOf(v.turn, v.me, { ...cmd, target: f.uid }, 'normal').length;
  if (shell === 0) return bite(v, f.atk * TRAITS.arms.by) * Math.min(hits, arms - 1);
  return harmWorth(v, (v.pace / v.mates.length) * (1 - TRAITS.shell.by) * CRACK * Math.min(hits, shell));
}
/** 껍데기 한 겹을 한 사람의 한 턴에 견준 몫. 다 깨졌을 때 무너지는 덕까지 어림한다 */
const CRACK = 0.6;

/** 기본 공격이 빗나가지 않는 몫 */
const lands = (u: Unit, f: Unit): number => 1 - missOf(u, f);
const mpRatio = (u: Unit): number => u.mp / u.maxMp;
/** 치명타가 보태는 평균 */
const sharp = (u: Unit, sure = false): number => (sure ? 1 : critMean(u));

/** 기본 공격이 가끔 한 번 더 나가는 노리개가 보태는 평균 */
const extraOf = (v: View, f: Unit): number => (charmOf(v.me)?.extra ?? 0) * plainDamage(v.b, v.me, f, v.me.atk, { kind: 'hit' }, 'normal');

/** 반격 자세인 적을 가까이서 때리면 되받아 맞는 피해. 나보다 늦게 마비를 걸 사람이 있어도 그때는 아직 되받아친다 */
function reprisal(v: View, foe: Unit, times: number): number {
  const f = unitOf(v.turn, foe.uid);
  return seen(f).stance === 'counter' && canAct(f) ? plainDamage(v.b, f, v.me, counterPower(f), { kind: 'hit' }) * times * grazed(v.me) : 0;
}

/** 칼에 바른 독이 묻는 값어치. given은 막 바르려는 것이다 */
const coatWorth = (v: View, f: Unit, given?: StatusId): number =>
  traitOf(f)?.id === 'refute' ? (has(v.me, 'venom') || given === 'venom' ? -backfire(v, 'poison', SKILLS.venom.coat!.turns) : 0) : has(v.me, 'venom') || given === 'venom' ? [f, ...wiredTo(v, f)].reduce((n, x) => n + harmWorth(v, Math.min(x.hp, smart(x, 'poison', poisonTick(v.me)) * longer(v, x, 'poison', SKILLS.venom.coat!.turns + 1))), 0) : 0;
/** 뱀의 기운이 이 일로 맞은 적에게 독으로 더 주는 값어치. 칼에 바른 독이 함께 묻으면 그쪽에서 이미 세므로, 한 번 더 듣는 것만 본다 */
export function fangWorth(v: View, i: Idea, stance: StanceId): number {
  if (i.later || (i.cmd.kind !== 'attack' && i.cmd.kind !== 'skill') || !v.me.arts.includes('snakebite')) return 0;
  const s = i.cmd.kind === 'skill' ? SKILLS[i.cmd.skill] : null;
  const coated = s?.coat !== undefined || (has(v.me, 'venom') && (!s || s.coats === true));
  return i.hits.reduce((n, h) => {
    const f = atTurn(v, h.to);
    const left = f.hp - h.n;
    if (h.n <= 0 || left <= 0) return n;
    if (traitOf(f)?.id === 'refute') return coated ? n : n - backfire(v, 'poison', ARTS.snakebite.turns);
    const more = coated ? fangOnce(v.turn, v.me, f, stance) : fangOf(v.turn, v.me, f, stance, v.long);
    return n + minor(v, f) * harmWorth(v, Math.min(left, more));
  }, 0);
}
/** 기본 공격이 맞을 때마다 얻는 것의 값어치. 되찾는 마력과 칼에서 묻는 독이다. 날쌘 적은 첫 대를 피한다 */
function swingWorth(v: View, f: Unit, given?: StatusId): number {
  const n = swings(v.me, given).length - (ducks(v.turn, v.me, atTurn(v, f)) ? 1 : 0);
  return n > 0 ? mpWorth(v, v.me, Math.min(v.me.maxMp - v.me.mp, v.me.maxMp * SWING_GAIN * n)) + coatWorth(v, f, given) : 0;
}

function attackIdeas(v: View): Idea[] {
  const { b, me } = v;
  return aimable(b, me, 'near').map((f) => {
    const now = atTurn(v, f);
    const i = idea({ kind: 'attack', target: f.uid });
    // 읽힌 수로는 한 대도 맞히지 못한다
    if (readerOf(v.turn, me, { stance: 'normal', cmd: i.cmd })) return i;
    const n = ((forecast(v.turn, me, { stance: 'normal', cmd: i.cmd }, true) ?? 0) + extraOf(v, f)) * sharp(me) * lands(me, now);
    i.hits.push({ to: f, n, last: lastOf(v, i.cmd, f, n), top: topOf(v, i.cmd, f) });
    i.back = backOf(me);
    if (ducks(v.turn, me, now)) addFeint(v, i, f);
    i.gain += swingWorth(v, f) + crackWorth(v, f, i.cmd) - touchCost(v, i, f);
    i.draws += reprisal(v, f, swings(me).length);
    addCleave(v, i);
    addSpill(v, i);
    addFolds(v, i);
    addQuirks(v, i);
    addBounce(v, i);
    addAnswer(v, i);
    return addDaze(v, addRevenge(v, i));
  });
}

/** 지금 합격기에 데려갈 수 있는 사람들. 이름이 불린 사람은 나서면 대답한 것이 되므로 두고 간다 */
export const partners = (b: Battle, u: Unit): Unit[] => living(b, 'ally').filter((x) => ready(b, u, x) && !called(b, x));

/** 이 사람과 쓸 수 있는 합격기 */
export function comboIdeas(v: View, mate: Unit): Idea[] {
  const { b, me } = v;
  const c = comboOf(me.cls!, mate.cls!);
  const pool = c.target === 'allies' ? v.mates : c.target === 'enemy' ? aimable(b, me, 'any') : reachable(b, me, 'any');
  if (pool.length === 0) return [];
  return (c.target === 'enemy' ? pool.map((x) => [x]) : [pool]).map((targets) => comboIdea(v, c, unitOf(b, mate.uid), targets));
}
function comboIdea(v: View, c: ComboDef, mate: Unit, targets: Unit[]): Idea {
  const i = idea({ kind: 'combo', combo: c.id, mate: mate.uid, ...(c.target === 'enemy' ? { target: targets[0]!.uid } : {}) });
  // 기세를 쓰고, 짝도 이번 턴을 함께 쓴다
  i.gain -= W.momentum * (1 - leftover(v.me, mate) / FULL) + harmWorth(v, rateOf(v, mate)) * 0.8;
  for (const x of targets) {
    if (c.blow) {
      const n = forecast(v.turn, v.me, { stance: 'normal', cmd: { kind: 'combo', combo: c.id, mate: mate.uid, target: x.uid } }) ?? 0;
      i.hits.push({ to: x, n, burns: c.blow.elem === 'fire', last: lastOf(v, i.cmd, x, n), top: topOf(v, i.cmd, x) });
      i.gain += crackWorth(v, x, i.cmd);
    }
    if (c.heals) mendWorth(v, i, x, comboHeal(v.me, mate, c.id, x));
    if (c.washes) i.gain += washWorth(v, x);
    if (c.gives) addStatus(v, i, x, c.gives.status, c.gives.turns);
    if (c.cuts) addCut(v, i, x);
    if (c.sears) i.gain += harmWorth(v, Math.min(x.hp, smart(x, 'burn', comboSear(v.me, mate, c.id)) * longer(v, x, 'burn', c.sears.turns + 1)));
  }
  addSpill(v, i);
  addBlast(v, i);
  addFlutter(v, i);
  addSpark(v, i, targets);
  addStartle(v, i);
  addFolds(v, i);
  addQuirks(v, i);
  addAnswer(v, i, [v.me, mate]);
  addRevenge(v, i);
  if (c.raise) for (const x of fallen(v.b, 'ally')) i.gain += raiseWorth(v, x, c.raise);
  return addDaze(v, i);
}

/** 가방의 물건은 돈으로 다시 살 수 있어 값을 조금만 친다 */
const costWorth = (d: ItemDef): number => 0.02 + d.price / 1500;

/** 이번 턴에 쓰러진 사람을 일으키는 기술을 쓸 수 있는지 */
const raises = (v: View, u: Unit): boolean => acts(v, u) && u.slots.some((id) => SKILLS[id].raise && blockedBy(v.now, u, id) === null);

/** 꺼낼 만한 때인지. 조금 모자란다고 헤프게 쓰지 않는다 */
function apt(v: View, d: ItemDef, x: Unit): boolean {
  if (d.raise) return fallen(v.now, 'ally').length > living(v.now, 'ally').filter((u) => raises(v, u)).length;
  if (!up(v, x)) return false;
  if (d.washes) return tainted(x);
  return d.mp ? isCaster(x) && mpRatio(x) < 0.3 && v.long > 2 : ratio(x) < (begging(v).length > 0 ? PECKISH : 0.5);
}
/** 먹을 것을 보면 하려던 일을 잊을 적들 */
const begging = (v: View): Unit[] => v.acting.filter((f) => traitOf(f)?.id === 'beg' && f.plan?.kind !== 'idle');
/** 먹을 것으로 적을 멈출 수 있으면, 이만큼만 다쳤어도 꺼낸다 */
const PECKISH = 0.85;

const itemIdeas = (v: View): Idea[] =>
  ITEM_IDS.filter((id) => stockOf(v.b, v.me, id) > 0).flatMap((id) => {
    const d = ITEMS[id];
    return itemTargets(v.b, v.me, id).filter((x) => apt(v, d, x)).map((x) => {
      const i = idea({ kind: 'item', item: id, target: x.uid }, spares(v.me, id) ? 0 : -costWorth(d));
      const { broth } = charmOf(v.me) ?? {};
      if (d.raise) i.gain += raiseWorth(v, x, d.raise);
      if (d.raise && broth) for (const m of v.mates) if (m.uid !== x.uid) mendWorth(v, i, m, m.maxHp * broth);
      if (d.washes) {
        i.gain += washWorth(v, x);
        addWake(v, i, x);
      }
      for (const { to, share } of portions(v.b, v.me, id, x)) {
        if (d.hp) mendWorth(v, i, to, to.maxHp * d.hp * share);
        if (d.mp) i.gain += mpWorth(v, to, Math.min(to.uid === x.uid ? Infinity : to.maxMp - to.mp, to.maxMp * d.mp * share)) * 2.2;
      }
      for (const f of begging(v)) i.haste.push({ than: f, worth: menace(v, f) });
      return i;
    });
  });

export function restIdea(v: View): Idea {
  const i = idea({ kind: 'rest' }, mpWorth(v, v.me, Math.min(v.me.maxMp - v.me.mp, v.me.maxMp * REST_GAIN)));
  const { resting } = charmOf(v.me) ?? {};
  if (resting) for (const x of v.mates) mendWorth(v, i, x, x.maxHp * resting);
  return i;
}

/** 이 적이 이번 턴에 몸을 숨기고 나면 이 일이 닿지 않는지. 떠 있는 적에게는 다가가는 것과 땅을 흔드는 것이, 땅속의 적에게는 땅을 흔드는 것 말고는 닿지 않는다 */
export function eludes({ cmd, near, later }: Idea, f: Unit): boolean {
  if (later || f.plan?.kind !== 'skill') return false;
  const { buries, hides } = MOB_SKILLS[f.plan.skill];
  const shakes = cmd.kind === 'skill' && SKILLS[cmd.skill].shakes === true;
  if (hides === 'aloft') return near || shakes;
  return (buries || hides === 'under') && !(shakes && delves(f));
}

/** 같은 일을 다른 전망에서 다시 셈한다. 거기서는 할 수 없으면 undefined */
export function again(v: View, { cmd }: Idea): Idea | undefined {
  const list = cmd.kind === 'attack' ? attackIdeas(v) : cmd.kind === 'skill' ? skillIdeas(v, cmd.skill) : cmd.kind === 'item' ? itemIdeas(v) : cmd.kind === 'rest' ? [restIdea(v)] : [];
  return list.find((i) => !('target' in cmd) || ('target' in i.cmd && i.cmd.target === cmd.target));
}

/** 혼자 할 수 있는 일 모두. bag은 가방을 맡았는지다 */
export function ideasOf(v: View, bag: boolean): Idea[] {
  const { me } = v;
  const skills = me.slots.filter((id) => !wastesHide(me, id)).flatMap((id) => skillIdeas(v, id));
  return [restIdea(v), ...attackIdeas(v), ...skills, ...(bag ? itemIdeas(v) : [])];
}
