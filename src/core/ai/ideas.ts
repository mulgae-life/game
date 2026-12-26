import { ARTS } from '../../data/classes';
import { charmOf } from '../../data/gear';
import { ITEMS, ITEM_IDS, type ItemDef } from '../../data/items';
import { LINKS, LINK_IDS, type LinkDef } from '../../data/links';
import { SKILLS, comboOf, givenTurns, masteryBoost, raisedAt, type ComboDef } from '../../data/skills';
import { STATUSES, statusOf } from '../../data/status';
import { TRAITS } from '../../data/traits';
import {
  BAD, aimable, backOf, blockedBy, blowsOf, brimming, burstBy, burstOf, called, canAct, comboHeal, comboSear, counterPower, critMean, evadeOf, extrasOf, fallen, feasted, forecast, has, healPower, hpSpend, itemTargets, karmaTo, linksOn, living, loaded, masteryLv, mpCost, mpSpend, pierced, plainDamage, poisonTick, ratio, reachable,
  ready, rinses, searOf, seen, skillTargets, smart, stake, stands, swings, tainted, tickOf, unitOf, wastesHide, weakest,
  REST_GAIN, SWING_GAIN,
} from '../battle';
import type { Battle, Command, SkillId, StatusId, Unit } from '../types';
import { karma } from './foresee';
import { W, ambush, danger, harmWorth, hpWorth, incoming, isCaster, lifeWorth, menace, mpWorth, output, peril, rateOf, type View } from './view';

// 지금 고를 수 있는 일과 저마다의 값어치. 기술의 이름이 아니라 자료에 적힌 힘과 상태로 셈하므로 무엇을 끼워도 통한다

export interface Idea {
  cmd: Command;
  /** 때리는 적과 보통 자세로 들어가는 피해. burst는 연계로 함께 터지는 독이라 자세를 타지 않고 체력으로 되찾지도 못한다. burns는 불로 때리는 것이고, last는 한 번 버티는 적에게 헛되이 쓰일 마지막 한 대다 */
  hits: { to: Unit; n: number; burst?: number; burns?: boolean; last?: number }[];
  /** 피해 말고 얻는 것에서 치르는 값을 뺀 것 */
  gain: number;
  /** 그 사람보다 먼저 움직여야 얻는 것 */
  haste: { than: Unit; worth: number }[];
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
  if (!stands(to)) return 0;
  if (cmd.kind !== 'attack' && cmd.kind !== 'skill' && cmd.kind !== 'combo') return n;
  const each = blowsOf(v.b, v.me, { ...cmd, target: to.uid }, 'normal');
  return each.length > 1 ? (n * each[each.length - 1]!) / each.reduce((sum, x) => sum + x, 0) : n;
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

/** 앞으로 이만큼의 턴 동안 그 적이 맞을 피해 */
const doom = (v: View, f: Unit, turns: number): number => (v.b.boss && f.mob !== v.b.boss ? 0.3 : 1) * Math.min(f.hp, v.pace * turns);

/** 상태 하나가 하는 일의 값어치 */
function addStatus(v: View, i: Idea, who: Unit, s: StatusId, turns: number): void {
  // 견줄 피해(rates)가 모두 끝낸 싸움의 것이라, 제 몸에 걸 때도 그 싸움의 나로 셈한다
  const to = unitOf(v.b, who.uid);
  const d = statusOf(s);
  const more = longer(v, to, s, turns);
  const mates = v.mates.filter((m) => m.uid !== v.me.uid && acts(v, m));
  if (to.side === 'enemy') {
    if (s === 'stun') return addStun(v, i, to, turns);
    if (d.takes) {
      i.gain += harmWorth(v, doom(v, to, more) * (d.takes - 1));
      if (!has(to, s)) for (const m of mates) i.haste.push({ than: m, worth: harmWorth(v, Math.min(to.hp, rateOf(v, m)) * (d.takes - 1)) });
    }
    if (d.deals) {
      i.gain += (1 - d.deals) * danger(v, to) * more;
      if (!has(to, s)) i.haste.push({ than: to, worth: (1 - d.deals) * menace(v, to) });
    }
    if (s === 'frost') i.gain += harmWorth(v, doom(v, to, more) * to.evade * 0.5) + 0.05 * danger(v, to) * more;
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
  const blow = incoming(v, to.uid);
  // 덜 맞게 하는 것은 버텨 낼 때만, 피하게 하는 것은 그만한 확률로 목숨을 살린다
  const rest = peril(v, to.uid, to.hp, statusOf(s).takes ? { take: 1 - part } : { keep: () => 1 - part });
  const saved = hpWorth(v, to, to.hp - blow, to.hp) * part + lifeWorth(v, 0.2) * (peril(v, to.uid, to.hp) - rest);
  if (s === 'hide') i.haste.push(...foesOn(v, to).map((f) => ({ than: f, worth: saved / Math.max(1, foesOn(v, to).length) })));
  else i.gain += saved;
  i.gain += (v.foes.reduce((n, f) => n + danger(v, f), 0) / v.mates.length) * part * Math.max(0, Math.min(more - 1, v.long - 1));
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
  i.haste.push({ than: to, worth: menace(v, to) + (brimming(to) ? 0.35 : 0) });
  // 주인은 이번 턴만 묶인다
  if (!boss) i.gain += danger(v, to) * Math.min(turns, v.long);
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
    const best = Math.max(0, ...l.by.filter((id) => mate.slots.includes(id) && (mate.cooldown[id] ?? 0) <= 1 && unitOf(v.now, mate.uid).mp >= mpCost(mate, id)).map((id) => linkWorth(v, l, mate, id, l.on === 'foe' ? to : prey)));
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
  const n = forecast(v.b, by, { stance: 'normal', cmd: { kind: 'skill', skill: id, target: to.uid } }) ?? 0;
  if (l.rate) return harmWorth(v, Math.min(to.hp, n) * (l.rate - 1));
  if (l.share) {
    const low = weakest(v.mates)!;
    return hpWorth(v, low, low.hp, Math.min(low.maxHp, low.hp + n * l.share));
  }
  return 0;
}

/** 이만큼 고치는 값어치. 맞은 뒤에 고치면 이번 턴에 맞을 것까지 채운다 */
function mendWorth(v: View, i: Idea, x: Unit, amount: number): void {
  const filled = (hp: number): number => hpWorth(v, x, hp, Math.min(x.maxHp, hp + amount));
  const later = filled(x.hp - Math.min(x.hp - 1, incoming(v, x.uid) * 0.7));
  i.gain += later;
  // 그냥 두면 이번 턴에 쓰러질 사람은 맞기 전에 고쳐야 산다
  const saves = lifeWorth(v, 0.2) * (peril(v, x.uid, x.hp) - peril(v, x.uid, Math.min(x.maxHp, x.hp + amount)));
  const by = foesOn(v, x);
  for (const f of by) i.haste.push({ than: f, worth: (filled(x.hp) - later + saves) / by.length });
}

/** 씻어 내는 값어치. 상태마다 앞으로 끼칠 해로 셈한다 */
function washWorth(v: View, x: Unit): number {
  if (!tainted(x)) return 0;
  const rate = rateOf(v, x);
  const bad = BAD.filter((s) => has(x, s)).reduce((n, s) => {
    const turns = Math.min(x.status[s] ?? 0, v.long);
    const d = statusOf(s);
    if (s === 'stun' || s === 'charm') return n + harmWorth(v, rate) * Math.min(turns, 1.5) + 0.05;
    const sting = s === 'burn' || s === 'poison' ? hpWorth(v, x, x.hp - tickOf(x, s) * turns, x.hp) : 0;
    return n + sting + (d.deals ? harmWorth(v, rate * (1 - d.deals) * turns) : 0) + (d.takes ? (v.foes.reduce((m, f) => m + danger(v, f), 0) / v.mates.length) * (d.takes - 1) * turns : 0);
  }, 0);
  // 명부에 획이 찰수록 급하다
  return bad + 0.08 * (x.mem.named ?? 0) ** 2;
}

/** 쓰러진 사람을 일으키는 값어치 */
const raiseWorth = (v: View, x: Unit, share: number): number => lifeWorth(v, share) + harmWorth(v, (isCaster(x) ? x.maxMp * 0.3 : x.atk) * Math.min(3, v.long));

/** 내 차례가 왔을 때 서 있을 사람인지 */
const up = (v: View, x: Unit): boolean => unitOf(v.turn, x.uid).hp > 0;

/** 턴 끝에 터지는 기술은 그사이에 적이 쓰러질 수 있어 조금 깎아 본다 */
const LATER = 0.85;
/** 모은 기를 끊는 것. 덜 맞는 몫에 더한다 */
const CUT = 0.15;
function addCut(v: View, i: Idea, f: Unit): void {
  if (!loaded(f)) return;
  i.cut = true;
  i.haste.push({ than: f, worth: CUT + menace(v, f) });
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
    i.back = backOf(me, s.own === 'first' ? s.gives?.status : undefined);
    i.later = s.later === true;
    i.hides = s.swift === true && s.gives?.status === 'hide';
    for (const x of targets) {
      const blow = s.blow || s.follows ? (forecast(b, me, { stance: 'normal', cmd: { kind: 'skill', skill: id, target: x.uid } }) ?? 0) : 0;
      const sear = searOf(me, id, x);
      if (s.follows) {
        const n = (blow + extraOf(v, x)) * sharp(me) * dodged(x);
        i.hits.push({ to: x, n, last: lastOf(v, i.cmd, x, n) });
        i.draws += reprisal(v, x, swings(me, s.gives?.status).length);
      } else if (s.blow) {
        const links = linksOn(b, me, id, x);
        const burst = burstBy(links, x);
        // 턴마다 탈 몫은 아래에서 따로 셈한다
        const n = (blow - sear.all - burst) * sharp(me, s.blow.crit) * (s.later ? LATER : 1);
        // 버틴 뒤에 터지는 독은 견디지 못한다
        i.hits.push({ to: x, n, burst, burns: s.blow.elem === 'fire', last: burst > 0 ? 0 : lastOf(v, i.cmd, x, n) });
        for (const l of links) if (l.share || l.longer || l.burst) i.gain += linkWorth(v, l, me, id, x);
      }
      if (s.sting) {
        i.gain += harmWorth(v, Math.min(x.hp, sear.tick * longer(v, x, s.sting.status, s.sting.turns + 1)));
        addLinks(v, i, x, s.sting.status);
      }
      if (s.coats || s.follows) i.gain += coatWorth(v, x, s.gives?.status);
      if (s.follows) i.gain += swingMp(v, s.gives?.status);
      if (s.mend) mendWorth(v, i, x, healPower(me, id) * boost);
      if (s.raise) i.gain += raiseWorth(v, x, raisedAt(s, lv));
      if (s.washes) i.gain += washWorth(v, x);
      if (s.gives) addStatus(v, i, s.own ? me : x, s.gives.status, givenTurns(s.gives, lv));
      for (const { status, turns } of extrasOf(me, id, x)) addStatus(v, i, x, status, turns);
      if (s.cuts) addCut(v, i, x);
      if (s.shakes && has(x, 'under')) i.haste.push({ than: x, worth: menace(v, x) });
      if (s.blow || s.follows) i.gain += crackWorth(v, x, i.cmd);
      if (s.feasts) {
        // 자세와 상관없이 남은 체력을 모두 빼앗는다. 한 번 버티는 적에게서는 빼앗지 못한다
        i.hits.push(stands(x) ? { to: x, n: x.hp - 1, last: x.hp - 1 } : { to: x, n: Infinity });
        if (!stands(x)) i.gain += hpWorth(v, me, me.hp, feasted(me, s.feasts, x.hp));
      }
    }
    for (const h of pierced(b, me, id, to, 'normal')) i.hits.push({ to: h.to, n: h.n * sharp(me), last: stands(h.to) ? h.n * sharp(me) : 0 });
    if (s.refills) i.gain += mpWorth(v, me, me.maxMp * s.refills - me.mp) * (mpRatio(me) < 0.3 ? 2.2 : 1);
    const f = s.mend ? karmaTo(b, me) : null;
    if (f) {
      const n = karma(b, me, f, targets.reduce((sum, x) => sum + Math.max(0, Math.min(x.maxHp - x.hp, healPower(me, id) * boost)), 0), 'normal') * sharp(me);
      i.hits.push({ to: f, n, last: stands(f) ? n : 0 });
    }
    return i;
  });
}
/** 껍데기를 깎는 값어치. 한 겹마다 다음 한 대가 제대로 들어간다 */
function crackWorth(v: View, f: Unit, cmd: Command): number {
  const { shell = 0 } = f.mem;
  if (shell === 0 || (cmd.kind !== 'attack' && cmd.kind !== 'skill' && cmd.kind !== 'combo')) return 0;
  const hits = blowsOf(v.b, v.me, { ...cmd, target: f.uid }, 'normal').length;
  return harmWorth(v, (v.pace / v.mates.length) * (1 - TRAITS.shell.by) * CRACK * Math.min(hits, shell));
}
/** 껍데기 한 겹을 한 사람의 한 턴에 견준 몫. 다 깨졌을 때 무너지는 덕까지 어림한다 */
const CRACK = 0.6;

/** 기본 공격이 빗나가지 않는 몫 */
const dodged = (f: Unit): number => 1 - evadeOf(f);
const mpRatio = (u: Unit): number => u.mp / u.maxMp;
/** 치명타가 보태는 평균 */
const sharp = (u: Unit, sure = false): number => (sure ? 1 : critMean(u));

/** 기본 공격이 가끔 한 번 더 나가는 노리개가 보태는 평균 */
const extraOf = (v: View, f: Unit): number => (charmOf(v.me)?.extra ?? 0) * plainDamage(v.b, v.me, f, v.me.atk, { kind: 'hit' }, 'normal');

/** 반격 자세인 적을 가까이서 때리면 되받아 맞는 피해. 나보다 늦게 마비를 걸 사람이 있어도 그때는 아직 되받아친다 */
function reprisal(v: View, foe: Unit, times: number): number {
  const f = unitOf(v.turn, foe.uid);
  return seen(f).stance === 'counter' && canAct(f) ? plainDamage(v.b, f, v.me, counterPower(f), { kind: 'hit' }) * times : 0;
}

/** 칼에 바른 독이 묻는 값어치. given은 막 바르려는 것이다 */
const coatWorth = (v: View, f: Unit, given?: StatusId): number => (has(v.me, 'venom') || given === 'venom' ? harmWorth(v, Math.min(f.hp, smart(f, 'poison', poisonTick(v.me)) * longer(v, f, 'poison', SKILLS.venom.coat!.turns + 1))) : 0);
/** 기본 공격으로 되찾는 마력의 값어치 */
const swingMp = (v: View, given?: StatusId): number => mpWorth(v, v.me, Math.min(v.me.maxMp - v.me.mp, v.me.maxMp * SWING_GAIN * swings(v.me, given).length));

function attackIdeas(v: View): Idea[] {
  const { b, me } = v;
  return aimable(b, me, 'near').map((f) => {
    const i = idea({ kind: 'attack', target: f.uid });
    const n = ((forecast(b, me, { stance: 'normal', cmd: i.cmd }) ?? 0) + extraOf(v, f)) * sharp(me) * dodged(f);
    i.hits.push({ to: f, n, last: lastOf(v, i.cmd, f, n) });
    i.back = backOf(me);
    i.gain += coatWorth(v, f) + swingMp(v) + crackWorth(v, f, i.cmd);
    i.draws += reprisal(v, f, swings(me).length);
    return i;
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
  // 기세를 모두 쓰고, 짝도 이번 턴을 함께 쓴다
  i.gain -= W.momentum + harmWorth(v, rateOf(v, mate)) * 0.8;
  for (const x of targets) {
    if (c.blow) {
      const n = forecast(v.b, v.me, { stance: 'normal', cmd: { kind: 'combo', combo: c.id, mate: mate.uid, target: x.uid } }) ?? 0;
      i.hits.push({ to: x, n, burns: c.blow.elem === 'fire', last: lastOf(v, i.cmd, x, n) });
      i.gain += crackWorth(v, x, i.cmd);
    }
    if (c.heals) mendWorth(v, i, x, comboHeal(v.me, mate, c.id, x));
    if (c.washes) i.gain += washWorth(v, x);
    if (c.gives) addStatus(v, i, x, c.gives.status, c.gives.turns);
    if (c.cuts) addCut(v, i, x);
    if (c.sears) i.gain += harmWorth(v, Math.min(x.hp, smart(x, 'burn', comboSear(v.me, mate, c.id)) * longer(v, x, 'burn', c.sears.turns + 1)));
  }
  if (c.raise) for (const x of fallen(v.b, 'ally')) i.gain += raiseWorth(v, x, c.raise);
  return i;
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
  return d.mp ? isCaster(x) && mpRatio(x) < 0.3 && v.long > 2 : ratio(x) < 0.5;
}

const itemIdeas = (v: View): Idea[] =>
  ITEM_IDS.filter((id) => v.b.bag[id] > 0).flatMap((id) => {
    const d = ITEMS[id];
    return itemTargets(v.b, v.me, id).filter((x) => apt(v, d, x)).map((x) => {
      const i = idea({ kind: 'item', item: id, target: x.uid }, -costWorth(d));
      if (d.raise) i.gain += raiseWorth(v, x, d.raise);
      if (d.washes) i.gain += washWorth(v, x);
      if (d.hp) mendWorth(v, i, x, x.maxHp * d.hp);
      if (d.mp) i.gain += mpWorth(v, x, x.maxMp * d.mp) * 2.2;
      return i;
    });
  });

export function restIdea(v: View): Idea {
  const i = idea({ kind: 'rest' }, mpWorth(v, v.me, Math.min(v.me.maxMp - v.me.mp, v.me.maxMp * REST_GAIN)));
  const { resting } = charmOf(v.me) ?? {};
  if (resting) for (const x of v.mates) mendWorth(v, i, x, x.maxHp * resting);
  return i;
}

/** 혼자 할 수 있는 일 모두. lead는 가방까지 맡는다 */
export function ideasOf(v: View, lead: boolean): Idea[] {
  const { me } = v;
  const skills = me.slots.filter((id) => !wastesHide(me, id)).flatMap((id) => skillIdeas(v, id));
  return [restIdea(v), ...attackIdeas(v), ...skills, ...(lead ? itemIdeas(v) : [])];
}
