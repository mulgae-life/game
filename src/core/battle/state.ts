import { DIFFICULTIES } from '../../data/difficulty';
import { curveAt } from '../../data/curve';
import { charmOf, wears } from '../../data/gear';
import { LOOP_EASE, LOOP_LEVELS, LOOP_LORD, MOBS, isBoss, numbTo } from '../../data/mobs';
import { MOB_SKILLS, SKILL_IDS } from '../../data/skills';
import { statusOf } from '../../data/status';
import { MIRROR, TRAITS, type Trait } from '../../data/traits';
import { josa } from '../korean';
import { int } from '../rng';
import type { Battle, BattleEvent, Command, ItemId, MobId, SkillId, StanceId, StatusId, Unit } from '../types';

// 전투 상태를 들여다보고 상태 이상과 자리를 다루는 바탕 함수들

export const MAX_FOES = 5;

export const other = (side: Unit['side']): Unit['side'] => (side === 'ally' ? 'enemy' : 'ally');
export const living = (b: Battle, side: Unit['side']): Unit[] => b.units.filter((u) => u.side === side && u.hp > 0 && !u.gone);
export const fallen = (b: Battle, side: Unit['side']): Unit[] => b.units.filter((u) => u.side === side && u.hp <= 0 && !u.gone);

/** 삼켜지거나 실에 감기거나 물속에 눌려, 움직이지 못하고 누구의 손도 닿지 않는 사람인지 */
export const held = (u: Unit): boolean => has(u, 'gulped') || has(u, 'wrapped') || has(u, 'pinned');
/** 손이 닿는 같은 편. 붙들린 사람은 뺀다 */
export const around = (b: Battle, side: Unit['side']): Unit[] => living(b, side).filter((u) => !held(u));
/** 이 사람 곁에 선 같은 편 */
export const besides = (b: Battle, u: Unit): Unit[] => around(b, u.side).filter((x) => x.uid !== u.uid);

export function unitOf(b: Battle, uid: string): Unit {
  const u = b.units.find((x) => x.uid === uid);
  if (!u) throw new Error(`전투에 없는 대상입니다: ${uid}`);
  return u;
}

/** 누구였는지 mem에 적어 둘 때 쓰는 번호. 1부터 센다 */
export const seatOf = (b: Battle, u: Unit): number => b.units.findIndex((x) => x.uid === u.uid) + 1;
/** 그 번호의 사람이나 적 */
export const seated = (b: Battle, n = 0): Unit | undefined => b.units[n - 1];

export const bossUnit = (b: Battle): Unit | null => b.units.find((u) => u.mob !== undefined && u.mob === b.boss) ?? null;

export const has = (u: Unit, s: StatusId): boolean => (u.status[s] ?? 0) > 0;
/** 나동그라지거나 날려 가거나 잠들어 이번 턴을 쉬는 적인지 */
export const rests = (b: Battle, u: Unit): boolean => (u.mem.rests ?? 0) >= b.round;
export const canAct = (u: Unit): boolean => u.hp > 0 && !u.gone && !has(u, 'stun') && !has(u, 'sprawled') && !held(u);
/** 몹이 지닌 성질. 아직 정해지지 않은 몹은 턴마다 다른 것을 빌려 지닌다 */
export function traitOf(u: Unit): Trait | undefined {
  const trait = u.mob ? MOBS[u.mob].trait : undefined;
  return trait?.id === 'todo' ? trait.draws[u.mem.guise ?? 0] : trait;
}
/** 건드리기 전에는 아무것도 하지 않는 적이 아직 쉬고 있는지. 우렁이는 건드려도 덤비지 않는다 */
export const dozes = (u: Unit): boolean => ((traitOf(u)?.id === 'lazy' || traitOf(u)?.id === 'aloof') && !u.mem.stirred) || traitOf(u)?.id === 'cook';
/** 고르지 않았으면 대신 치지도 않을 적. 느긋한 적과, 이번 턴에 떡을 받아먹은 적이다 */
export const letBe = (b: Battle, x: Unit): boolean => dozes(x) || x.mem.treatAt === b.round;
/** 소리를 내고 있는지. 굳거나 겁을 먹거나 홀리면 입을 다문다 */
export const sings = (u: Unit): boolean => canAct(u) && !has(u, 'fear') && !has(u, 'charm');
/** 수마다 매긴 번호. 반격은 기본 공격과 다른 수로 친다. 합격기와, 치지 않는 것은 0이라 읽히지 않는다 */
export const moveNo = (cmd: Command, stance: StanceId): number => (cmd.kind === 'attack' ? (stance === 'counter' ? 1 : 2) : cmd.kind === 'skill' ? 3 + SKILL_IDS.indexOf(cmd.skill) : 0);
/** 그 번호의 수로 쓴 기술. 기본 공격과 반격이면 없다 */
export const skillNo = (n: number): SkillId | undefined => SKILL_IDS[n - 3];
/** 지난 턴과 같은 수라서 적이 읽고 흘려 내는지 */
export const foretold = (u: Unit, to: Unit, move = 0): boolean => to.mem.reads === 1 && move > 0 && move === u.mem.last && canAct(to) && !has(to, 'broken');
/** 뒤를 잡힌 적들이 쉬는 첫 턴인지 */
export const caught = (b: Battle): boolean => b.ambush && b.round === 1;
/** 맹공과 수비를 맞바꾼 동안, 이 자세가 실제로 주고받는 만큼을 읽을 자세 */
export const readAs = (b: Battle, pose: StanceId): StanceId => (b.law?.id !== 'swap' ? pose : pose === 'assault' ? 'guard' : pose === 'guard' ? 'assault' : pose);
/** 자세를 골라 잡을 수 있는지 */
export const poised = (u: Unit): boolean => !(Object.keys(u.status) as StatusId[]).some((s) => has(u, s) && statusOf(s).pose);
/** 얼굴을 가렸거나 어둠에 숨어, 자세와 하려는 일이 화면에 보이지 않는 적 */
export const veiled = (u: Unit): boolean => u.mob !== undefined && (MOBS[u.mob].faceless === true || u.mem.gloom === 1) && u.mem.bared !== 1 && !has(u, 'stun');
/** 머리 위에 주황 예고를 띄웠는지 */
export const warns = (u: Unit): boolean => u.tell?.tone === 'warn' && !veiled(u);
/** 화면에 보이는 대로의 모습. 보이지 않는 자세는 보통으로 친다 */
export const seen = (u: Unit): Unit => (veiled(u) && u.stance !== 'normal' ? { ...u, stance: 'normal' } : u);
/** 머리 위에 내건 자세. 거꾸로 움직이는 적은 반대로 내건다. 예상 피해는 이 말에 속지 않는다 */
export const posture = (u: Unit): StanceId => (traitOf(u)?.id === 'bluff' ? MIRROR[u.stance] : seen(u).stance);
export const ratio = (u: Unit): number => u.hp / u.maxHp;
/** 체력이 가장 온전한 이들. 같은 비율이면 여럿이다 */
export const soundest = (list: readonly Unit[]): Unit[] => list.filter((x) => list.every((y) => ratio(y) <= ratio(x)));
/** 체력이 가장 적은 비율로 남은 쪽 */
export const weakest = (list: readonly Unit[]): Unit | null => list.reduce<Unit | null>((a, x) => (a === null || ratio(x) < ratio(a) ? x : a), null);
/** 붙잡은 사람과 자세로 겨루려는 적인지 */
export const dueling = (f: Unit): boolean => f.plan?.kind === 'skill' && MOB_SKILLS[f.plan.skill].duel === true;
/** 높이 매달려 있어 가까이서 치는 공격이 닿지 않는 적인지. 떨어지면 모습이 바뀐다 */
export const hangs = (u: Unit): boolean => traitOf(u)?.id === 'cling' && u.form === 0;
/** 모은 기를 끊을 만한 적인지 */
export const loaded = (f: Unit): boolean => f.charging !== null && !has(f, 'grit') && !dueling(f);

/** 전투마다 한 번뿐인 것을 쓴다. 이미 썼으면 false */
export function spend(u: Unit, key: string): boolean {
  if (u.spent.includes(key)) return false;
  u.spent.push(key);
  return true;
}

/** 이번 턴에 이 적을 때린 사람들. own이면 나서서 친 사람만 센다 */
export const hitters = (b: Battle, to: Unit, own = false): string[] => [...new Set(b.landed.filter((x) => x.to === to.uid && !(own && x.bonus)).map((x) => x.by))];
/** 이 사람이 나서서 때린 적들. 이번 턴의 after번째 타격 뒤부터 본다 */
export const hitBy = (b: Battle, u: Unit, after: number): string[] => [...new Set(b.landed.slice(after).filter((x) => x.by === u.uid && !x.bonus).map((x) => x.to))];

/** 물속이나 땅속에 숨었거나 뻗어 있어 아무것도 닿지 않는 적인지 */
export const buried = (u: Unit): boolean => has(u, 'under') || has(u, 'sprawled');
/** 앞질러 무는 적보다 먼저 움직여 이미 비켜 선 사람인지 */
const outran = (b: Battle, from: Unit, u: Unit): boolean => traitOf(from)?.id === 'dart' && u.mem.acted === b.round;
/** 숨거나 붙들리거나 비켜 서서 아무것도 닿지 않는 사람과 적을 뺀 상대편 */
const open = (b: Battle, from: Unit): Unit[] => living(b, other(from.side)).filter((u) => (!has(u, 'hide') || has(u, 'moonlit') || traitOf(from)?.id === 'seer') && !has(u, 'sprawled') && !held(u) && !outran(b, from, u));
const inFront = (list: Unit[]): Unit[] => list.filter((u) => u.row === 0);
/** 덤불인 척 숨어 있어 따로 겨눌 수 없는 것을 뺀 나머지. 그것만 남았으면 그대로다 */
export const unmasked = (list: Unit[]): Unit[] => {
  const plain = list.filter((u) => !u.mem.lurk);
  return plain.length > 0 ? plain : list;
};

/** 말미잘의 촉수 속에 숨어 있어 따로 겨눌 수 없는 적인지. 말미잘이 쓰러지거나 굳으면 드러난다 */
export function nested(b: Battle, u: Unit): boolean {
  const by = seated(b, u.mem.nest);
  return by !== undefined && traitOf(by)?.id === 'harbor' && !by.gone && canAct(by);
}
/** 숨겨진 것을 뺀 나머지. 그것만 남았으면 그대로다 */
const bared = (b: Battle, list: Unit[]): Unit[] => {
  const plain = unmasked(list).filter((u) => !nested(b, u));
  return plain.length > 0 ? plain : unmasked(list);
};

/** 앞줄이 살아 있으면 근접 공격은 뒷줄에 닿지 않는다. 앞줄을 넘어 닿게 하는 노리개도 있다. 떠 있거나 매달린 적에게는 닿지 않는다 */
export function reachable(b: Battle, from: Unit, reach: 'near' | 'any'): Unit[] {
  const foes = open(b, from).filter((u) => !has(u, 'under'));
  if (reach === 'any') return foes;
  const low = bared(b, foes.filter((u) => !has(u, 'aloft') && !hangs(u)));
  const front = inFront(low);
  return front.length > 0 && !charmOf(from)?.spans ? front : low;
}

/** 이 사람을 물고 있는 적. 쓰러지거나 떠나면 저절로 풀린다 */
export const biterOf = (b: Battle, u: Unit): Unit | undefined => (has(u, 'bitten') ? living(b, 'enemy').find((x) => x.uid === `e${u.mem.biter}`) : undefined);

/** 하나만 골라 칠 때 겨눌 수 있는 적. 물렸으면 문 것뿐이고, 대신 맞는 허물이 있으면 그것뿐이고, 가까이서는 자석에 끌리고, 앞을 막아선 것이 있으면 뒷줄을 따로 겨누지 못한다 */
export function aimable(b: Battle, from: Unit, reach: 'near' | 'any'): Unit[] {
  const foes = bared(b, reachable(b, from, reach));
  const biter = biterOf(b, from);
  if (biter && foes.includes(biter)) return [biter];
  const husks = foes.filter((u) => traitOf(u)?.id === 'decoy');
  if (husks.length > 0) return husks;
  const irons = reach === 'near' ? foes.filter((u) => traitOf(u)?.id === 'magnet' && canAct(u)) : [];
  if (irons.length > 0) return irons;
  const front = inFront(foes);
  return front.some((u) => traitOf(u)?.id === 'guard' && canAct(u)) ? front : foes;
}

/** 이번 턴에 줄의 어느 끝을 노리는지. 0이면 맨 앞, −1이면 맨 뒤이고, 줄을 보지 않는 적이면 없다 */
function endOf(f: Unit): 0 | -1 | undefined {
  const [trait, rule] = [traitOf(f), f.mob && MOBS[f.mob].rule];
  if (trait?.id === 'queue') return trait.last ? -1 : 0;
  if (!rule || rule.kind !== 'queue' || f.plan?.kind !== 'skill' || f.plan.skill !== rule.charge) return undefined;
  return f.mem.back === 1 ? -1 : 0;
}
/** 우리가 움직이는 차례에 따라 맞을 사람이 달라지는 적인지. 줄의 맨 앞이나 맨 뒤를 노리는 것과, 아직 움직이지 않은 사람만 무는 것이 있다 */
export const queues = (f: Unit): boolean => endOf(f) !== undefined || traitOf(f)?.id === 'dart';
/** 그런 적이면, 이번 턴에 그 자리에 선 사람 */
export function placed(b: Battle, f: Unit): Unit | undefined {
  const end = endOf(f);
  return end === undefined ? undefined : b.line.map((uid) => unitOf(b, uid)).filter((x) => x.hp > 0).at(end);
}

/** 한 줄만 보는 적이 이번 턴에 보고 있는 줄의 사람들 */
export const watchedRow = (u: Unit, list: Unit[]): Unit[] => list.filter((x) => x.row === u.mem.side);

/** 적의 버릇이 닿는 쪽. 앞을 못 보는 적은 숨은 사람도 제 편도 가리지 않고 가까이 있는 것을 문다. 뛰어넘는 적은 뒷줄부터 노리고, 이름을 부르는 적은 뒷줄에 있어도 찾아간다. 달빛을 따라가는 왕과 한 사람하고만 겨루는 왕, 흉이던 사람을 노리는 왕, 말을 건 사람을 들이받는 왕, 떡을 달라고 짚은 사람을 덮치는 왕, 끝장을 보려는 적, 가장 온전한 사람을 무는 적은 그 사람이 뒷줄에 있어도 가서 친다. 바람개비는 보고 있는 줄만 친다 */
export function rangeOf(b: Battle, u: Unit, reach: 'near' | 'any'): Unit[] {
  const trait = traitOf(u)?.id;
  const rule = u.mob && MOBS[u.mob].rule?.kind;
  if (rule === 'moon' || rule === 'bout' || rule === 'oracle' || rule === 'deaf' || rule === 'toll' || trait === 'sworn') {
    const want = trait === 'sworn' ? u.mem.sworn : rule === 'oracle' ? u.mem.aims : rule === 'deaf' ? u.mem.heard : rule === 'toll' ? u.mem.pawed : u.mem.rival;
    const mark = reachable(b, u, 'any').filter((x) => (rule === 'moon' ? has(x, 'moonlit') : seatOf(b, x) === want));
    if (mark.length > 0) return mark;
  }
  if (trait === 'vane') return watchedRow(u, reachable(b, u, 'any'));
  if (trait === 'leap') {
    const back = reachable(b, u, 'any').filter((x) => x.row === 1);
    if (back.length > 0) return back;
  }
  if (trait !== 'blind') return reachable(b, u, trait === 'namecall' || trait === 'sidelong' || trait === 'moonpick' ? 'any' : reach);
  const heroes = around(b, other(u.side));
  const front = inFront(heroes);
  return [...(front.length > 0 ? front : heroes), ...living(b, u.side).filter((x) => x.uid !== u.uid && !buried(x) && !has(x, 'aloft'))];
}
/** 그 가운데 적이 고를 만한 쪽. 눈물을 단 사람이 크게 다쳤으면 다른 사람부터 노린다. 앞을 못 보는 적은 그것도 보지 못한다. 빈틈을 찾는 적은 보통 자세인 사람만 고른다 */
export function quarry(b: Battle, u: Unit, reach: 'near' | 'any'): Unit[] {
  const list = rangeOf(b, u, reach);
  if (traitOf(u)?.id === 'probe') return list.filter((x) => x.stance === 'normal');
  const rest = traitOf(u)?.id === 'blind' ? list : list.filter((x) => ratio(x) >= (charmOf(x)?.shies ?? 0));
  return rest.length > 0 ? rest : list;
}

/** 숨을 때 물속이 아니라 땅속에 숨는 적인지 */
export const delves = (u: Unit): boolean => traitOf(u)?.id === 'burrow' || (u.mob !== undefined && MOBS[u.mob].rule?.kind === 'shuffle');
/** 땅을 흔들면 닿는 적. 땅속에 숨은 것까지 닿고, 떠 있는 것에는 닿지 않는다 */
export const shaken = (b: Battle, from: Unit): Unit[] => open(b, from).filter((u) => !has(u, 'aloft') && (!has(u, 'under') || delves(u)));

// ───────── 상태 ─────────

/** 정화와 부적으로 씻기는 것 */
export const BAD: StatusId[] = ['curse', 'stun', 'poison', 'charm', 'burn', 'frost', 'fear', 'dragged', 'eaten', 'broken', 'marked', 'cracked', 'sooty', 'doomed', 'mites', 'sealed', 'hexed', 'bitten', 'drowsy', 'dizzy', 'chilled'];

/** 이 적에게 걸릴 나쁜 것을 실제로 받는 쪽. 액막이가 서 있으면 그것이 대신 받는다 */
export const bearer = (b: Battle, to: Unit): Unit => (to.side === 'enemy' && living(b, 'enemy').find((x) => traitOf(x)?.id === 'scapegoat')) || to;

/** 허물을 단 사람은 전투마다 한 번, 처음 걸리는 나쁜 것을 벗어 버린다 */
function molts(ev: BattleEvent[], u: Unit, s: StatusId): boolean {
  if (!charmOf(u)?.molts || !BAD.includes(s) || !spend(u, 'molt')) return false;
  ev.push({ t: 'log', text: `${u.name}, 허물을 벗어 던지고 빠져나왔다`, tone: 'good' });
  return true;
}

/** 봇짐과 따로 지닌 물건이 남았는지. 전투마다 하나다 */
export const spares = (u: Unit, item: ItemId): boolean => charmOf(u)?.saves === item && !u.spent.includes('saves');
/** 이 사람이 꺼낼 수 있는 수. 봇짐은 함께 쓰고, 따로 지닌 것은 저만 쓴다 */
export const stockOf = (b: Battle, u: Unit, item: ItemId): number => b.bag[item] + (spares(u, item) ? 1 : 0);

/** 이 상태가 걸리지 않는 쪽. 무적이면 나쁜 것이 모두, 여우구슬을 지녔으면 홀림이, 겁 없는 노리개를 달았으면 겁먹음이, 기계면 살아 있는 것에게나 듣는 것이 걸리지 않는다 */
export const proof = (u: Unit, s: StatusId): boolean => has(u, 'vajra') || (s === 'charm' && wears(u, 'foxbead')) || (s === 'fear' && charmOf(u)?.bold !== undefined) || numbTo(u.mob, s);

export function setStatus(ev: BattleEvent[], u: Unit, s: StatusId, turns: number): void {
  // 뻗어 있는 것에는 아무것도 닿지 않는다
  if ((has(u, 'sprawled') && BAD.includes(s)) || numbTo(u.mob, s) || molts(ev, u, s)) return;
  const { stacks } = statusOf(s);
  if (stacks) u.mem[s] = has(u, s) ? Math.min(stacks, (u.mem[s] ?? 1) + 1) : 1;
  // 거는 턴의 끝에서 1이 줄어들므로 하나 더해 둔다
  u.status[s] = Math.max(u.status[s] ?? 0, turns + 1);
  if (statusOf(s).pose === 'drop') u.stance = 'normal';
  // 실로 이어진 것은 걸린 것을 적어 두었다가, 한 사람의 일이 끝나면 곁으로 옮긴다
  if (traitOf(u)?.id === 'wired' && BAD.includes(s)) u.mem[`wire:${s}`] = turns;
  // 도로 꽂는 것도 적어 두었다가, 건 사람의 일이 끝나면 그 사람에게 옮긴다
  if (traitOf(u)?.id === 'refute' && BAD.includes(s)) u.mem[`back:${s}`] = turns;
  ev.push({ t: 'status', uid: u.uid, status: s, on: true, ...(stacks ? { n: u.mem[s] } : {}) });
}

export function clearStatus(b: Battle, ev: BattleEvent[], u: Unit, s: StatusId): void {
  if (!has(u, s)) return;
  delete u.status[s];
  if (s === 'poison' || s === 'burn') delete u.sting[s];
  if (s === 'dragged') goHome(b, ev, u);
  // 버티는 중인지는 화면에 보이지 않는다
  if (s !== 'steady') ev.push({ t: 'status', uid: u.uid, status: s, on: false });
}

export function cleanse(b: Battle, ev: BattleEvent[], u: Unit): boolean {
  const bad = BAD.filter((s) => has(u, s));
  for (const s of bad) clearStatus(b, ev, u, s);
  return bad.length > 0;
}

/** 턴마다 피해를 주는 상태. 더 센 쪽이 남는다 */
export function sting(ev: BattleEvent[], u: Unit, s: 'burn' | 'poison', turns: number, amount: number): void {
  if (has(u, 'vajra') || has(u, 'sprawled') || u.hp <= 0 || numbTo(u.mob, s) || molts(ev, u, s)) return;
  u.sting[s] = Math.max(u.sting[s] ?? 0, Math.max(1, Math.round(amount)));
  setStatus(ev, u, s, turns);
}

// ───────── 자리 ─────────

/** 한 줄에 설 수 있는 자리. 우리는 뒷줄 둘이 끌려 나오면 앞줄에 넷이 서고, 적은 모두 한 줄에 설 수도 있다 */
const LANES = { ally: 4, enemy: MAX_FOES };

/** 같은 줄에서 from부터 찾은 빈자리. 쓰러진 아군은 다시 일어날 수 있어 자리를 비운 것으로 치지 않는다 */
export function freeLane(b: Battle, side: Unit['side'], row: 0 | 1, from = 0): number {
  const used = new Set(b.units.filter((u) => u.side === side && u.row === row && !u.gone && (u.hp > 0 || side === 'ally')).map((u) => u.lane));
  for (let i = from; i < LANES[side]; i++) if (!used.has(i)) return i;
  return LANES[side] - 1;
}

/** 적이 새로 설 자리. 앞줄의 첫 자리는 주인의 것이라 비켜 선다 */
const berth = (b: Battle, row: 0 | 1): number => freeLane(b, 'enemy', row, b.boss && row === 0 ? 1 : 0);

/** 활강하는 적은 맞고 나면 앞줄과 뒷줄을 오간다. 얼거나 굳으면 옮겨 가지 못한다 */
export function flit(b: Battle, ev: BattleEvent[]): void {
  for (const u of living(b, 'enemy')) {
    if (!u.mem.glided) continue;
    delete u.mem.glided;
    if (has(u, 'stun') || has(u, 'frost')) continue;
    const row = u.row === 0 ? 1 : 0;
    Object.assign(u, { row, lane: berth(b, row) });
    ev.push({ t: 'row', uid: u.uid, row, lane: u.lane });
  }
}

/** 뒷줄에 선 사람을 앞줄로 끌어낸다 */
export function dragOut(b: Battle, ev: BattleEvent[], u: Unit, turns: number): void {
  if (u.row === 0 || has(u, 'vajra') || molts(ev, u, 'dragged')) return;
  u.mem.homeLane = u.lane;
  u.lane = freeLane(b, u.side, 0);
  u.row = 0;
  setStatus(ev, u, 'dragged', turns);
  ev.push({ t: 'row', uid: u.uid, row: u.row, lane: u.lane });
}

function goHome(b: Battle, ev: BattleEvent[], u: Unit): void {
  const taken = b.units.some((x) => x.side === u.side && x.uid !== u.uid && !x.gone && x.row === 1 && x.lane === u.mem.homeLane);
  u.lane = taken ? freeLane(b, u.side, 1) : (u.mem.homeLane ?? 0);
  u.row = 1;
  ev.push({ t: 'row', uid: u.uid, row: u.row, lane: u.lane });
}

// ───────── 쓰러진 것 ─────────

/** 쓰러진 채 남아 있어 먹거나 일으킬 수 있는 것. 불에 탄 것과 이미 손댄 것은 없다 */
export const remains = (b: Battle): Unit[] => fallen(b, 'enemy').filter((u) => !u.mem.ashes && !u.mem.used);

// ───────── 적 만들기 ─────────

/** 성질마다 싸움에 들어설 때 기억해 두는 것 */
function primed(b: Battle, trait: Trait | undefined): Record<string, number> {
  if (trait?.id === 'hatch') return { hatch: trait.turns };
  if (trait?.id === 'shell' || trait?.id === 'rehome') return { shell: trait.hits };
  if (trait?.id === 'arms') return { arms: TRAITS.arms.hits };
  if (trait?.id === 'runner' || trait?.id === 'bloom' || trait?.id === 'mayfly' || trait?.id === 'cuckoo') return { left: trait.turns };
  if (trait?.id === 'aloof') return { left: TRAITS.aloof.turns };
  if (trait?.id === 'mellow') return { left: TRAITS.mellow.turns };
  if (trait?.id === 'peel') return { shell: TRAITS.peel.hits };
  if (trait?.id === 'hiccup') return { clock: int(b.rng, 0, 1) };
  if (trait?.id === 'lurk') return { lurk: 1 };
  // 여럿이 한꺼번에 숨지 않게 저마다 다른 때에 시작한다
  if (trait?.id === 'burrow') return { clock: int(b.rng, 0, 1) };
  if (trait?.id === 'vane') return { side: int(b.rng, 0, 1) };
  if (trait?.id === 'hoist') return { rotten: int(b.rng, 0, 1) };
  if (trait?.id === 'todo') return { guise: int(b.rng, 0, trait.draws.length - 1) };
  return {};
}

/** same은 싸움의 형편과 상관없이 맞출 레벨이다 */
export function mobUnit(b: Battle, mob: MobId, row: 0 | 1, lane: number, same?: number): Unit {
  const m = MOBS[mob];
  /** 가려진 예고를 꿰뚫어 보는 노리개를 단 사람이 있는지 */
  const bared = living(b, 'ally').some((x) => charmOf(x)?.trues) || living(b, 'enemy').some((x) => x.mem.bared);
  const lift = same !== undefined ? same - m.level : b.deep ? b.deep.level - m.level : b.yard ? Math.max(0, b.yard.level - m.level) : b.loop * LOOP_LEVELS;
  const level = m.level + lift;
  /** 오른 레벨을 바퀴 수로 친 것 */
  const loops = lift / LOOP_LEVELS;
  const [now, then] = [curveAt(m.level), curveAt(level)];
  const hard = DIFFICULTIES[b.difficulty];
  // 여의주는 정해진 턴 안에 깨야 하는 것이라 더 단단하게 하지 않는다
  const lord = b.loop > 0 && isBoss(mob) ? { hp: LOOP_LORD.hp, atk: LOOP_LORD.atk * (LOOP_EASE[mob] ?? 1) } : { hp: 1, atk: 1 };
  const fresh = isBoss(mob) ? 1 - b.tired : 1;
  const might = b.deep?.might[isBoss(mob) ? 'boss' : 'pack'] ?? { hp: 1, atk: 1 };
  const hp = Math.max(1, Math.round(m.hp * (then.hp / now.hp) * hard.hp * lord.hp * fresh * might.hp * (b.yard?.tough ?? 1)));
  const uid = `e${b.nextUid++}`;
  const mem: Record<string, number> = { ...primed(b, m.trait), ...(bared ? { bared: 1 } : {}) };
  return {
    // 기습한 턴에는 예고 없이 시작하므로, 바람개비가 보는 쪽은 처음부터 모습에 맞춘다
    uid, side: 'enemy', name: m.name, mob, form: m.trait?.id === 'vane' ? mem.side! : 0, look: null, level, exp: 0,
    hp, maxHp: hp, mp: 0, maxMp: 0, atk: Math.round(m.atk * (then.atk / now.atk) * hard.atk * lord.atk * fresh * might.atk), def: Math.round(m.def * (1 + 0.4 * loops)), spd: Math.round(m.spd + loops * 12),
    crit: 5, leech: 0, power: 0, evade: m.evade ?? 0.03, row, lane, stance: 'normal', status: {}, sting: {}, slots: [], cooldown: {}, mastery: {},
    arts: [], charm: null, spent: [], counters: 0, plan: null, tell: null, charging: null, mem, gone: false,
  };
}

/** 싸움에 끼어든다. 자리가 없으면 false */
export function joins(b: Battle, ev: BattleEvent[], u: Unit): boolean {
  if (living(b, 'enemy').length >= MAX_FOES) return false;
  b.units.push(u);
  ev.push({ t: 'join', unit: structuredClone(u) });
  return true;
}

/** 싸움 도중에 적을 더 부른다. 자리가 없으면 부르지 못한다. hollow면 쓰러뜨려도 얻을 것이 없다. 끝없이 불려 오는 것을 잡아 자라는 일을 막는다. frail은 체력에 곱하는 몫이다 */
export function summon(b: Battle, ev: BattleEvent[], mobs: readonly MobId[], hollow = false, frail = 1): void {
  for (const mob of mobs) {
    const row = MOBS[mob].row;
    const u = mobUnit(b, mob, row, berth(b, row));
    if (hollow) u.mem.hollow = 1;
    // 불려 온 턴은 세지 않는다
    if (u.mem.hatch) u.mem.hatch += 1;
    if (frail < 1) u.hp = u.maxHp = Math.max(1, Math.round(u.maxHp * frail));
    if (!joins(b, ev, u)) return;
  }
}

/** 다른 것의 몸으로 바뀐다. 자리와 다친 만큼은 그대로다. same이면 레벨도 지킨다 */
export function renew(b: Battle, u: Unit, into: MobId, same = false): void {
  const { hollow } = u.mem;
  const n = mobUnit(b, into, u.row, u.lane, same ? u.level : undefined);
  Object.assign(u, n, { uid: u.uid, hp: Math.max(1, Math.round(n.maxHp * ratio(u))), mem: { ...n.mem, ...(hollow ? { hollow } : {}) } });
}
/** 알이나 애벌레가 깨어나 다른 것이 된다 */
export function become(b: Battle, ev: BattleEvent[], u: Unit, into: MobId): void {
  const was = u.name;
  renew(b, u, into);
  ev.push({ t: 'become', uid: u.uid, unit: structuredClone(u) }, { t: 'log', text: `${josa(was, '이', '가')} 깨어나 ${josa(u.name, '이', '가')} 되었다`, tone: 'bad' });
}

/** 땅속에 숨은 적을 끌어낸다. 놀라서 이번 턴을 쉰다 */
export function unearth(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (!has(u, 'under')) return;
  clearStatus(b, ev, u, 'under');
  Object.assign(u, { plan: { kind: 'idle' }, tell: null });
  ev.push({ t: 'log', text: `${u.name}, 땅 위로 튀어나왔다!`, tone: 'good' });
}
