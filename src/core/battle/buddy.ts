import { BOND, FEED, LUNGE, NURSE, blowOf, everyOf, followable, helpsOf } from '../../data/buddies';
import { ITEMS } from '../../data/items';
import { MOBS, isBoss } from '../../data/mobs';
import { MOB_SKILLS, type MobSkillDef } from '../../data/skills';
import { SHARED } from '../../data/status';
import { jeon, josa } from '../korean';
import { chance, pick } from '../rng';
import type { Battle, BattleEvent, Buddy, MobId, MobSkillId, Unit } from '../types';
import { airyFirst, enwrap, hurt, mend, part, raise, refill, rouse, spoil } from './damage';
import { inflict } from './foes';
import { wash } from './heroes';
import { tainted } from './skills';
import { BAD, aimable, around, bearer, buried, canAct, dozes, fallen, has, living, ratio, setStatus, traitOf, unmasked, weakest, nested } from './state';

// 길동무가 하는 일과, 떡을 건네 데려오는 일

/** 거드는 길동무의 번호. 겨눠지지도 다치지도 않는다 */
export const BUDDY = 'buddy';

/** 몇 턴 뒤에 나서는지. 0이면 이번 턴 끝이다 */
export function dueIn(b: Battle): number | null {
  if (!b.buddy) return null;
  const every = everyOf(b.buddy.mob, b.buddy.stage);
  return (every - ((b.round - 1) % every)) % every;
}

/** 이번 턴 끝에 길동무가 이 적을 굳힐 수도 있는지. 턴 끝에 판정하는 왕의 규칙보다 먼저 나선다 */
export const mayNumb = (b: Battle, to: Unit): boolean => dueIn(b) === 0 && canAct(to) && !has(to, 'steady') && helpsOf(b.buddy!.mob).some((id) => MOB_SKILLS[id].gives?.status === 'stun');

/** 싸우는 적과 이름이 같을 때가 많아 누구인지 밝힌다 */
export const buddyName = (mob: MobId): string => `길동무 ${MOBS[mob].name}`;

/** 거드는 몸. 힘은 일행과 같아서, 약한 땅에서 만난 것도 끝까지 함께 다닌다 */
function helper(b: Battle, { mob, stage }: Buddy): Unit {
  const mates = b.units.filter((u) => u.side === 'ally');
  const mean = mates.reduce((n, u) => n + u.atk, 0) / mates.length;
  return {
    uid: BUDDY, side: 'ally', name: buddyName(mob), form: 0, look: null, level: Math.max(...mates.map((u) => u.level)), exp: 0, hp: 1, maxHp: 1, mp: 0, maxMp: 0,
    atk: Math.round(mean * BOND[stage - 1]!.force), def: 0, spd: 0, crit: 5, leech: 0, power: 0, evade: 0, row: 0, lane: 0, stance: 'normal', status: {}, sting: {}, slots: [], cooldown: {}, mastery: {},
    arts: [], charm: null, spent: [], counters: 0, plan: null, tell: null, charging: null, mem: {}, gone: false,
  };
}

/** 건드려도 되는 적. 자는 것은 깨우지 않고, 산삼 잎은 어느 것을 캘지 사람이 고른다 */
const fair = (x: Unit): boolean => !dozes(x) && traitOf(x)?.id !== 'bait';

/** 칠 만한 적. 떡을 먹인 것은 사귀려는 것이라, 다른 적이 있는 동안에는 건드리지 않는다 */
function preyIn(list: readonly Unit[]): Unit[] {
  const foes = list.filter(fair);
  const others = foes.filter((x) => !x.mem.treated);
  return others.length > 0 ? others : foes;
}

/** 이 기술로 겨눌 적. 왕은 홀리지 않으므로, 홀리기만 하는 기술은 왕을 뺀다 */
const quarry = ({ power, gives }: MobSkillDef, prey: readonly Unit[]): readonly Unit[] => (power === 0 && gives?.status === 'charm' ? prey.filter((x) => !isBoss(x.mob)) : prey);

/** 적에게 쓰는 기술인지 */
const strikes = ({ power, gives, reach }: MobSkillDef): boolean => power > 0 || (gives !== undefined && reach !== 'mates');

/** 지금 쓰면 보람이 있는 기술인지 */
function worthwhile(b: Battle, id: MobSkillId, prey: readonly Unit[]): boolean {
  const s = MOB_SKILLS[id];
  const mates = around(b, 'ally');
  if (s.uses !== undefined && (b.buddy!.used ?? 0) >= s.uses) return false;
  if (s.raises) return fallen(b, 'ally').length > 0;
  if (s.wraps) return mates.some((x) => !x.mem.shell);
  if (s.rouses) return b.momentum < 100;
  if (s.coins || s.brings) return true;
  if (strikes(s)) return quarry(s, prey).length > 0;
  return mates.some((x) => (s.refills && x.mp < x.maxMp) || (s.heal && x.hp < x.maxHp) || (s.washes && tainted(x)) || (s.gives && !has(x, s.gives.status)));
}

/** 이보다 다친 사람이 있으면 고치는 것부터 한다 */
const URGENT = 0.5;

/** 길동무가 뛰어들어 한 번 거들고 물러난다. 이번 턴에 나서서 친 것이 아니라 덤이므로, 왕의 규칙은 때린 사람으로 세지 않는다 */
export function pitchIn(b: Battle, ev: BattleEvent[]): void {
  if (!b.buddy || dueIn(b) !== 0) return;
  const me = helper(b, b.buddy);
  const prey = preyIn(aimable(b, me, 'any'));
  const helps = helpsOf(b.buddy.mob).filter((id) => worthwhile(b, id, prey));
  if (helps.length === 0 && prey.length === 0) return;
  // 앞줄과 뒷줄 가운데 누가 더 쳤는지 세는 왕은 길동무를 세지 않는다
  const counted = living(b, 'enemy').map((x) => [x, x.mem.fore] as const);
  ev.push({ t: 'buddy', unit: { ...me, mob: b.buddy.mob } }, { t: 'log', text: `${josa(me.name, '이', '가')} 뛰어들었다`, tone: 'good' });
  const low = weakest(around(b, 'ally'));
  const urgent = low && ratio(low) < URGENT ? helps.find((id) => MOB_SKILLS[id].heal) : undefined;
  if (helps.length > 0) lend(b, ev, me, urgent ?? pick(b.rng, helps), prey);
  else {
    const to = weakest(prey)!;
    ev.push({ t: 'melee', uid: me.uid, target: to.uid });
    hurt(b, ev, me, to, me.atk * LUNGE, { kind: 'skill', sure: true, wide: true, bonus: true });
  }
  for (const [x, fore] of counted) if (x.mem.favor && fore !== undefined) x.mem.fore = fore;
  ev.push({ t: 'leave', uid: me.uid });
}

function lend(b: Battle, ev: BattleEvent[], me: Unit, id: MobSkillId, prey: readonly Unit[]): void {
  const s = MOB_SKILLS[id];
  const mates = around(b, 'ally');
  if (s.uses !== undefined) b.buddy!.used = (b.buddy!.used ?? 0) + 1;
  if (strikes(s)) {
    const all = preyIn(living(b, 'enemy').filter((x) => !buried(x)));
    const front = all.filter((x) => x.row === 0);
    const targets = s.reach === 'all' ? all : s.reach === 'front' ? (front.length > 0 ? front : all) : [weakest(quarry(s, prey))!];
    ev.push({ t: 'mobskill', uid: me.uid, skill: id, targets: targets.map((x) => x.uid) });
    for (const x of airyFirst(targets)) strikeWith(b, ev, me, id, x);
    return;
  }
  const bare = s.wraps ? weakest(mates.filter((x) => !x.mem.shell)) : null;
  const down = s.raises ? fallen(b, 'ally')[0]! : null;
  const targets = bare ? [bare] : down ? [down] : s.reach === 'self' ? [me] : mates;
  ev.push({ t: 'mobskill', uid: me.uid, skill: id, targets: targets.map((x) => x.uid) });
  if (down) raise(ev, down, s.raises!);
  if (bare) enwrap(ev, bare, 'silk', s.wraps!);
  if (s.rouses) {
    rouse(b, s.rouses);
    ev.push({ t: 'momentum', value: Math.floor(b.momentum) });
  }
  if (s.coins && !b.yard) {
    const found = me.level * s.coins;
    b.coins += found;
    ev.push({ t: 'log', text: `${josa(me.name, '이', '가')} 엽전 ${jeon(found)}을 물어 왔다`, tone: 'gold' });
  }
  if (s.brings && !b.yard) {
    b.bag[s.brings] += 1;
    ev.push({ t: 'log', text: `${josa(me.name, '이', '가')} ${ITEMS[s.brings].name} 하나를 집어 왔다`, tone: 'gold' });
  }
  if (bare || down) return;
  for (const x of targets) {
    if (s.washes) wash(b, ev, x);
    if (s.heal) mend(ev, x, x.maxHp * s.heal * NURSE * BOND[b.buddy!.stage - 1]!.force, { by: me.uid });
    if (s.refills) refill(ev, x, x.maxMp * s.refills);
    if (s.gives) setStatus(ev, x, s.gives.status, s.gives.turns);
  }
}

/** 적 하나를 친다. 빨아먹은 만큼은 가장 다친 사람에게 나눠 준다 */
function strikeWith(b: Battle, ev: BattleEvent[], me: Unit, id: MobSkillId, to: Unit): void {
  const { elem, drain, gives, reach } = MOB_SKILLS[id];
  const power = blowOf(id);
  const dealt = power > 0 ? hurt(b, ev, me, to, me.atk * power, { kind: 'skill', sure: true, wide: true, sweep: reach === 'all', bonus: true, elem }) : 0;
  if (power > 0 && dealt === 0) return;
  const low = drain ? weakest(around(b, 'ally')) : null;
  if (low) mend(ev, low, dealt * drain! * NURSE, { by: me.uid });
  if (!gives || !SHARED.includes(gives.status) || to.hp <= 0 || !chance(b.rng, gives.chance)) return;
  const x = bearer(b, to);
  // 왕은 홀리지 않는다
  if (gives.status !== 'charm' || !isBoss(x.mob)) inflict(ev, me, x, gives.status, gives.turns);
}

// ───────── 떡 건네기 ─────────

/** 떡을 받아먹을 수 있는 적. 불려 나온 것과 숨은 것은 받지 않는다 */
export const feedable = (b: Battle): Unit[] => (b.feeds ? unmasked(living(b, 'enemy').filter((x) => !buried(x) && !nested(b, x))).filter((x) => followable(x.mob!) && !x.mem.hollow) : []);

/** 떡을 건네면 따라올 확률. 다쳤을수록, 나쁜 상태에 걸렸을수록, 앞선 턴에 얻어먹었을수록 마음을 연다. 한 턴에 여럿이 건네도 고를 때 적힌 그대로다 */
export function oddsOf(b: Battle, u: Unit): number {
  const treated = (u.mem.treated ?? 0) - (u.mem.treatAt === b.round ? 1 : 0);
  return Math.min(FEED.most, FEED.base + (1 - ratio(u)) * FEED.hurt + BAD.filter((s) => has(u, s)).length * FEED.ill + treated * FEED.fed);
}

/** 떡을 건네면 하려던 일을 잊는지. 처음 한 번뿐이고, 기를 모으는 중이면 받아먹고도 멈추지 않는다 */
export const distracted = (b: Battle, u: Unit): boolean => !u.mem.treated && !u.charging && canAct(u) && u.mem.acted !== b.round;

/** 떡만 받아먹은 것으로 적는다. 처음이면 하려던 일을 잊는다. 잊었는지를 돌려준다 */
export function munch(b: Battle, to: Unit): boolean {
  const stops = distracted(b, to);
  if (to.mem.treatAt !== b.round) Object.assign(to.mem, { treated: (to.mem.treated ?? 0) + 1, treatAt: b.round });
  if (stops) Object.assign(to, { plan: { kind: 'idle' }, stance: 'normal', tell: { text: `${josa(ITEMS[FEED.item].name, '을', '를')} 먹는다`, tone: 'info' } });
  return stops;
}

export function feed(b: Battle, ev: BattleEvent[], u: Unit, target: string): void {
  const { name } = ITEMS[FEED.item];
  if (b.bag[FEED.item] <= 0) {
    ev.push({ t: 'log', text: '남은 것이 없다', tone: 'plain' });
    return;
  }
  // 고른 적이 앞사람을 따라 이미 떠났으면 아낀다
  const to = feedable(b).find((x) => x.uid === target);
  if (!to) {
    ev.push({ t: 'log', text: `${u.name}, 건네려던 ${josa(name, '을', '를')} 도로 넣었다`, tone: 'plain' });
    return;
  }
  b.bag[FEED.item] -= 1;
  const joins = chance(b.rng, oddsOf(b, to));
  ev.push({ t: 'feed', uid: u.uid, target: to.uid, joins });
  if (joins) {
    ev.push({ t: 'log', text: `${josa(to.name, '이', '가')} ${josa(name, '을', '를')} 받아먹고 따라나선다!`, tone: 'gold' }, { t: 'leave', uid: to.uid });
    to.gone = true;
    b.tamed.push(to.mob!);
    part(b, ev, to);
    spoil(b, ev, to);
    return;
  }
  if (munch(b, to)) ev.push({ t: 'log', text: `${to.name}, ${josa(name, '을', '를')} 먹느라 하려던 일을 잊었다`, tone: 'good' });
  else ev.push({ t: 'log', text: `${to.name}, ${name}만 받아먹었다`, tone: 'plain' });
}
