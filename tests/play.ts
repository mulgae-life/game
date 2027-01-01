import { autoOrders, chooseOrders, type Orders } from '../src/core/ai';
import { blockedBy, called, canAct, forecast, has, living, questioned, ratio, reachable, ready, resolveRound, skillTargets } from '../src/core/battle';
import { plainDamage } from '../src/core/battle/damage';
import { tallyBattle, tallyRound } from '../src/core/deeds';
import type { MobGroup } from '../src/core/field';
import { gearGain, rollGear } from '../src/core/loot';
import { buy, canRank, forge, rankUp, restAtInn, sellAcorns } from '../src/core/market';
import { equip, makeHero, statsOf } from '../src/core/party';
import { closeBattle, drinkSpring, goTown, joinMate, newRun, openBattle, openChest, pickNote, pray, raiseFlag, replyNote, revive, stackCairn, stepRegen, takeLoot, wakeMimic, wearCharm, wearer, type Run } from '../src/core/run';
import type { Battle, ClassId, Command, Difficulty, MobId, Order, SkillId, Unit } from '../src/core/types';
import { CLASS_IDS } from '../src/data/classes';
import { isBoss } from '../src/data/mobs';
import { comboOf, MOB_SKILLS, SKILLS } from '../src/data/skills';
import { foreseen, packed, spurned, urge } from '../src/ui/advice';

// 여러 테스트가 함께 쓰는 놀이꾼. 화면 대신 규칙을 차례로 부른다

export const copy = (run: Run): Run => JSON.parse(JSON.stringify(run)) as Run;

export type Choose = (b: Battle, u: Unit) => Order;
/** 화면의 자동 전투. 주인과 왕 앞에서는 난이도에 따라 합격기와 가방을 남겨 둔다 */
export const autoNow = (b: Battle): Orders => {
  const team = living(b, 'ally');
  const able = team.filter((u) => canAct(u) && !has(u, 'charm'));
  return { ...Object.fromEntries(team.map((u) => [u.uid, { stance: 'normal' as const, cmd: { kind: 'rest' as const } }])), ...autoOrders(b, able) };
};
/** 가장 잘 싸우는 길. 모두 함께 정하고 맨 앞사람이 가방과 합격기까지 맡는다 */
export const autoAll = (b: Battle): Orders => ((mates) => chooseOrders(b, mates, {}, mates[0]))(living(b, 'ally'));
export const auto: Choose = (b, u) => autoAll(b)[u.uid]!;

/** 많이 다쳤다고 보고 살리기 시작하는 체력 */
const HURT = 0.45;
/** 예고를 읽지 않는 초보의 명령. 늘 보통 자세다. duo는 이번 턴에 아직 합격기를 고르지 않았는지다. 많이 다친 사람을 고치고, 기세가 차면 합격기를, 아니면 가장 세게 때리는 기술을 약한 적에게 쓴다 */
function blunt(b: Battle, u: Unit, duo = true): Command {
  const low = living(b, 'ally').reduce((a, c) => (ratio(c) < ratio(a) ? c : a));
  const usable = u.slots.filter((id) => blockedBy(b, u, id) === null);
  const weak = (list: Unit[]): Unit => list.reduce((a, c) => (c.hp < a.hp ? c : a));
  const foes = reachable(b, u, 'any');
  // 이름이 불리면 화면이 쉬기를 골라 두므로 그대로 누른다
  if (called(b, u) || foes.length === 0) return { kind: 'rest' };
  const cure = usable.find((id) => SKILLS[id].mend);
  if (cure && ratio(low) < HURT) return { kind: 'skill', skill: cure, target: low.uid };
  const mate = duo ? living(b, 'ally').find((m) => ready(b, u, m) && !called(b, m)) : undefined;
  if (mate) return { kind: 'combo', combo: comboOf(u.cls!, mate.cls!).id, mate: mate.uid, target: weak(foes).uid };
  const near = reachable(b, u, 'near');
  const hits: Command[] = [
    ...(near.length > 0 ? [{ kind: 'attack', target: weak(near).uid } as const] : []),
    ...usable.filter((id) => SKILLS[id].blow && skillTargets(b, u, id).length > 0).map((id) => ({ kind: 'skill', skill: id, target: weak(skillTargets(b, u, id)).uid }) as const),
  ];
  const worth = (cmd: Command): number => forecast(b, u, { stance: 'normal', cmd }) ?? 0;
  return hits.length > 0 ? hits.reduce((a, c) => (worth(c) > worth(a) ? c : a)) : { kind: 'rest' };
}
/** 주인공은 초보가 몰고 동료는 스스로 싸운다. 화면처럼 맨 앞사람과, 지휘를 꺼 두었어도 물어볼 사람의 명령을 초보가 고른다 */
export function noviceAll(b: Battle): Orders {
  const team = living(b, 'ally');
  const held = questioned(b, 'me');
  const given: Orders = {};
  let partner: string | null = null;
  for (const u of team.filter((x) => canAct(x) && !has(x, 'charm'))) {
    if (u.uid === partner || (Object.keys(given).length > 0 && !held.includes(u.uid))) continue;
    const cmd = blunt(b, u, partner === null);
    given[u.uid] = { stance: 'normal', cmd };
    if (cmd.kind === 'combo') partner = cmd.mate;
  }
  return { ...chooseOrders(b, team.filter((u) => !given[u.uid]), given), ...given };
}

/** 네 사람을 모두 초보가 몬다. 지휘를 켠 채 예고를 읽지 않는 사람이다 */
export function crewAll(b: Battle): Orders {
  const team = living(b, 'ally');
  const given: Orders = {};
  let partner: string | null = null;
  for (const u of team.filter((x) => canAct(x) && !has(x, 'charm') && x.uid !== partner)) {
    if (u.uid === partner) continue;
    const cmd = blunt(b, u, partner === null);
    given[u.uid] = { stance: 'normal', cmd };
    if (cmd.kind === 'combo') partner = cmd.mate;
  }
  if (partner) given[partner] = { stance: 'normal', cmd: { kind: 'rest' } };
  return { ...Object.fromEntries(team.filter((u) => !given[u.uid]).map((u) => [u.uid, { stance: 'normal' as const, cmd: { kind: 'rest' as const } }])), ...given };
}

/** 남은 체력에서 이만큼 넘게 깎일 것 같으면 막는다. 한두 번 맞아 본 사람이 아는 만큼이다 */
const HEAVY = 0.45;
/** 머리 위의 예고를 보고, 이번 턴에 이 사람에게 올 큰 한 방이 있는지 */
const heavyOn = (b: Battle, u: Unit): boolean => living(b, 'enemy').some((f) => {
  const p = f.plan;
  // 화면에 뜨지 않은 일은 모른다
  if (!canAct(f) || p?.kind !== 'skill' || f.tell === null) return false;
  const m = MOB_SKILLS[p.skill];
  return m.power !== undefined && (m.reach === 'all' || p.target === u.uid) && plainDamage(b, f, { ...u, stance: 'normal' }, f.atk * m.power, { kind: 'skill' }) > u.hp * HEAVY;
});
/** 때리지 않는 기술 가운데 지금 걸 만한 것. 주인 앞에서는 누구나 쓰고, 무리 앞에서는 때리는 힘이 약한 도사만 쓴다 */
function backing(b: Battle, now: Battle, u: Unit, usable: readonly SkillId[], given: Orders, heavy: boolean): Command | null {
  if (!b.boss && u.cls !== 'taoist') return null;
  const lord = living(now, 'enemy').find((f) => f.mob === b.boss);
  if (lord && has(lord, 'broken') && u.cls !== 'taoist') return null;
  for (const id of usable) {
    const s = SKILLS[id];
    if (s.blow || s.raise || s.pours || !s.gives || s.gives.status === 'vajra') continue;
    const on = s.gives.status;
    // 앞으로 나서는 기술은 다른 사람이 큰 한 방을 맞게 생겼고 내가 튼튼할 때 쓴다
    if (on === 'taunt' && (heavy || ratio(u) < 0.6 || !living(b, 'ally').some((x) => x.uid !== u.uid && heavyOn(b, x)))) continue;
    const pool = skillTargets(b, u, id).filter((x) => !has(now.units.find((n) => n.uid === x.uid)!, on));
    const to = s.target === 'enemy' ? (pool.find((x) => x.uid === lord?.uid) ?? pool.reduce<Unit | undefined>((a, c) => (!a || c.hp > a.hp ? c : a), undefined))
      : pool.filter(() => !Object.values(given).some((o) => o.cmd.kind === 'skill' && o.cmd.skill === id)).reduce<Unit | undefined>((a, c) => (!a || c.atk > a.atk ? c : a), undefined);
    if (to) return { kind: 'skill', skill: id, target: to.uid };
  }
  return null;
}
/** 화면의 귀띔과 예고를 따르는 사람의 명령. 반짝이는 기술을 쓰고, 큰 한 방은 수비로 받고, 필살기는 틈이 났을 때 쓴다 */
function heed(b: Battle, u: Unit, given: Orders, duo: boolean): Order {
  const { soon: { b: now, turn }, links } = foreseen(b, u, given, 'normal');
  if (called(b, u) || packed(turn, u, given)) return { stance: 'normal', cmd: { kind: 'rest' } };
  const heavy = heavyOn(b, u);
  const lord = living(now, 'enemy').find((f) => f.mob === b.boss && has(f, 'broken'));
  const stance = heavy ? 'guard' : lord ? 'assault' : 'normal';
  const usable = u.slots.filter((id) => blockedBy(b, u, id) === null);
  const low = living(now, 'ally').reduce((a, c) => (ratio(c) < ratio(a) ? c : a));
  const down = b.units.find((x) => x.side === 'ally' && x.hp <= 0 && !x.gone && !Object.values(given).some((o) => 'target' in o.cmd && o.cmd.target === x.uid));
  if (down) {
    const raise = usable.find((id) => SKILLS[id].raise);
    if (raise) return { stance, cmd: { kind: 'skill', skill: raise, target: down.uid } };
    if (b.boss && b.bag.ginseng > Object.values(given).filter((o) => o.cmd.kind === 'item' && o.cmd.item === 'ginseng').length) return { stance, cmd: { kind: 'item', item: 'ginseng', target: down.uid } };
  }
  const tip = urge(now, u, given, turn);
  if (tip && usable.includes(tip)) {
    const s = SKILLS[tip];
    const pool = skillTargets(b, u, tip);
    const to = s.mend ? pool.find((x) => x.uid === low.uid) : (s.cuts && pool.find((x) => x.charging !== null)) || (lord && pool.find((x) => x.uid === lord.uid)) || pool[0];
    // 모은 기는 적보다 먼저 움직여야 끊긴다
    if (to) return { stance: s.cuts && to.charging !== null && to.side === 'enemy' ? 'first' : stance, cmd: { kind: 'skill', skill: tip, target: to.uid } };
  }
  if (spurned(now, u, turn)) return { stance, cmd: { kind: 'rest' } };
  const shield = usable.find((id) => SKILLS[id].gives?.status === 'vajra');
  const all = living(b, 'ally');
  if (shield && all.length > 1 && all.filter((x) => heavyOn(b, x)).length === all.length) return { stance, cmd: { kind: 'skill', skill: shield, target: u.uid } };
  const alive = (x: Unit): boolean => now.units.some((n) => n.uid === x.uid && n.hp > 0);
  const weak = (list: Unit[]): Unit => ((left) => (left.find((x) => x.uid === lord?.uid) ?? left.reduce((a, c) => (c.hp < a.hp ? c : a))))(list.some(alive) ? list.filter(alive) : list);
  const foes = reachable(b, u, 'any');
  if (foes.length === 0) return { stance, cmd: { kind: 'rest' } };
  const mate = duo && !heavy ? all.find((m) => !given[m.uid] && ready(b, u, m) && !called(b, m) && !heavyOn(b, m)) : undefined;
  if (mate) return { stance, cmd: { kind: 'combo', combo: comboOf(u.cls!, mate.cls!).id, mate: mate.uid, target: weak(foes).uid } };
  // 화면이 알려 주는 연계는 바로 터뜨린다
  const tied = links.find((l) => usable.includes(l.skill) && !(SKILLS[l.skill].finisher && heavy));
  if (tied) {
    const pool = skillTargets(b, u, tied.skill);
    const to = pool.find((x) => tied.link.on === 'foe' && x.uid === tied.to.uid) ?? (pool.length > 0 ? weak(pool) : undefined);
    if (to) return { stance, cmd: { kind: 'skill', skill: tied.skill, target: to.uid } };
  }
  const aid = backing(b, now, u, usable, given, heavy);
  if (aid) return { stance, cmd: aid };
  const fill = usable.find((id) => SKILLS[id].refills);
  if (fill && u.mp / u.maxMp < 0.4) return { stance, cmd: { kind: 'skill', skill: fill, target: weak(skillTargets(b, u, fill)).uid } };
  const near = reachable(b, u, 'near');
  const worth = (cmd: Command): number => forecast(b, u, { stance, cmd }) ?? 0;
  const hits: Command[] = [
    ...(near.length > 0 ? [{ kind: 'attack', target: weak(near).uid } as const] : []),
    ...usable.filter((id) => SKILLS[id].blow && skillTargets(b, u, id).length > 0).map((id) => ({ kind: 'skill', skill: id, target: weak(skillTargets(b, u, id)).uid }) as const)
      // 체력을 거는 필살기는 맞을 일이 없거나 이 한 번에 쓰러질 때 쓴다
      .filter((cmd) => !SKILLS[cmd.skill].finisher || !heavy || worth(cmd) >= now.units.find((x) => x.uid === cmd.target)!.hp),
  ];
  return { stance, cmd: hits.length > 0 ? hits.reduce((a, c) => (worth(c) > worth(a) ? c : a)) : { kind: 'rest' } };
}
/** 네 사람을 모두, 화면의 귀띔과 예고를 따르는 사람이 몬다 */
export function heedAll(b: Battle): Orders {
  const team = living(b, 'ally');
  const given: Orders = {};
  let partner: string | null = null;
  for (const u of team.filter((x) => canAct(x) && !has(x, 'charm'))) {
    if (u.uid === partner) continue;
    const order = heed(b, u, given, partner === null);
    given[u.uid] = order;
    if (order.cmd.kind === 'combo') partner = order.cmd.mate;
  }
  return { ...Object.fromEntries(team.filter((u) => !given[u.uid]).map((u) => [u.uid, { stance: 'normal' as const, cmd: { kind: 'rest' as const } }])), ...given };
}

/** 원하는 무리를 지금 층에 세운다 */
export function place(run: Run, mobs: MobId[]): MobGroup {
  const boss = mobs.some(isBoss);
  const g: MobGroup = { id: 5000 + run.field.groups.length, x: run.pos.x, y: run.pos.y, mobs, boss, dir: 'down', chasing: false, calm: 0 };
  run.field.groups.push(g);
  return g;
}

/** 한 싸움을 끝까지 치르고 결과를 반영한다 */
export function fight(run: Run, g: MobGroup, choose: Choose = auto): Battle {
  const b = openBattle(run, g, false);
  while (!b.over) {
    if (b.round > 200) throw new Error(`싸움이 끝나지 않는다: ${g.mobs.join(', ')}`);
    const ev = resolveRound(b, choose === auto ? autoAll(b) : Object.fromEntries(living(b, 'ally').map((u) => [u.uid, choose(b, u)])));
    tallyRound(run, b, ev);
    for (const e of ev) if (e.t === 'scene') raiseFlag(run, e.id);
  }
  tallyBattle(run, b);
  closeBattle(run, b, g);
  return b;
}

/** 싸우지 않고 이긴 것으로 친다 */
export function win(run: Run, g: MobGroup): void {
  const b = openBattle(run, g, false);
  b.over = 'win';
  b.slain = [...g.mobs];
  closeBattle(run, b, g);
}

/** 네 사람이 다 모인 일행 */
export function squad(cls: ClassId, level: number, seed = 7, difficulty: Difficulty = 'normal'): Run {
  const run = newRun(cls, seed, '나', difficulty);
  run.party = [makeHero(cls, 'me', level, '나'), ...CLASS_IDS.filter((c) => c !== cls).map((c) => makeHero(c, `mate-${c}`, level))];
  return run;
}

/** 그 사냥터까지 온 일행답게 장비, 벼린 단계, 승급을 갖춘다 */
export function outfit(run: Run, tier: number): Run {
  for (const h of run.party) {
    while (canRank(h)) rankUp(run, h);
    h.forge = { weapon: tier, armor: tier };
    while (!h.weapon || !h.armor) equip(h, rollGear(run.rng, { tier, loop: 0, classes: [h.cls] }));
    const s = statsOf(h);
    Object.assign(h, { hp: s.maxHp, mp: s.maxMp });
  }
  return run;
}

export function sortLoot(run: Run): void {
  while (run.loot.length > 0) takeLoot(run, gearGain(wearer(run, run.loot[0]!), run.loot[0]!) > 0);
}

/** 마을에서 하는 일. 쉬고, 승급하고, 벼리고, 장을 본다 */
export function errands(run: Run): void {
  goTown(run);
  restAtInn(run);
  sellAcorns(run);
  for (const h of run.party) while (canRank(h)) rankUp(run, h);
  while (run.bag.meat < 5 && run.coins > 60 && buy(run, 'meat'));
  while (run.bag.wine < 3 && run.coins > 120 && buy(run, 'wine'));
  for (let again = true; again; ) {
    again = false;
    for (const h of run.party) for (const slot of ['weapon', 'armor'] as const) again = forge(run, h, slot) || again;
  }
  run.charms.slice(-run.party.length).forEach((c, i) => wearCharm(run, run.party[i]!.uid, c));
}

const walk = (run: Run, steps: number): void => {
  for (let i = 0; i < steps; i++) stepRegen(run);
};

/** 이길 때까지 되살아나 다시 싸운다. 몇 번 쓰러졌는지 돌려준다 */
function insist(run: Run, g: MobGroup): number {
  for (let falls = 0; falls < 20; falls++) {
    const b = fight(run, g);
    sortLoot(run);
    if (b.over === 'win') return falls;
    revive(run);
  }
  throw new Error(`스무 번 싸워도 이기지 못했다: ${g.mobs.join(', ')}`);
}

/** 들어선 층을 남김없이 치운다. 주인은 마지막에 만난다 */
export function clearFloor(run: Run): number {
  joinMate(run);
  let falls = 0;
  run.field.chests.forEach((c, i) => {
    if (c.mimic) falls += insist(run, wakeMimic(run, i));
    openChest(run, i);
  });
  sortLoot(run);
  run.field.spots.forEach((s, i) => {
    if (s.kind === 'cairn') stackCairn(run, i, 'exp');
    const id = pickNote(run, i);
    if (id) replyNote(run, id);
  });
  for (const g of run.field.groups.filter((x) => !x.boss)) {
    walk(run, 14);
    falls += insist(run, g);
  }
  run.field.spots.forEach((_, i) => drinkSpring(run, i));
  pray(run);
  const lord = run.field.groups.find((g) => g.boss);
  return lord ? falls + insist(run, lord) : falls;
}
