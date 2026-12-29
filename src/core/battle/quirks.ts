import { isBoss } from '../../data/mobs';
import { MOB_SKILLS, SKILLS } from '../../data/skills';
import { TRAITS } from '../../data/traits';
import { josa } from '../korean';
import { pick } from '../rng';
import type { Battle, BattleEvent, Command, SkillId, StanceId, TraitId, Unit } from '../types';
import { fall, hurt, lose, shovers, tipped, topplers } from './damage';
import { shape } from './foes';
import { stun } from './heroes';
import { buried, canAct, clearStatus, has, hitters, living, poised, reachable, rests, seatOf, seated, setStatus, skillNo, traitOf, unitOf } from './state';

// 한 사람이 할 일을 다 마친 뒤와 턴이 끝날 때, 맞은 자리에서 벌어지는 성질들. 동료의 판단도 이 함수들로 앞날을 그려 본다

/** 제 뜻대로 움직일 수 있는 적인지 */
const minds = (x: Unit): boolean => canAct(x) && !has(x, 'charm');
/** 이번 턴에 할 일이 남아 있는 적인지 */
export const pends = (b: Battle, x: Unit): boolean => minds(x) && x.mem.acted !== b.round && x.plan !== null && x.plan.kind !== 'idle';
const mates = (b: Battle, u: Unit): Unit[] => living(b, u.side).filter((x) => x.uid !== u.uid && !buried(x));
/** 곁의 적 가운데 남은 체력이 가장 많은 것. 왕은 빼고 본다 */
export const stoutest = (list: readonly Unit[]): Unit | undefined => list.filter((x) => !isBoss(x.mob)).reduce<Unit | undefined>((a, x) => (a && a.hp >= x.hp ? a : x), undefined);
const quirk = (ev: BattleEvent[], u: Unit, trait: TraitId, text?: string, tone: 'good' | 'bad' | 'plain' = 'good'): void => {
  ev.push({ t: 'quirk', uid: u.uid, trait });
  if (text) ev.push({ t: 'log', text, tone });
};

// ───────── 누가 움직인 뒤 ─────────

/** before번째 타격 뒤로 이 적을 때린 사람들. 늦게 떨어진 별처럼 덤으로 들어간 것은 세지 않는다 */
const strikers = (b: Battle, x: Unit, before: number): Unit[] => [...new Set(b.landed.slice(before).filter((l) => l.to === x.uid && !l.bonus).map((l) => l.by))].map((uid) => unitOf(b, uid));

/** 한 사람이나 적이 움직이는 동안 맞은 것들이 저마다의 버릇을 부린다 */
export function aftermath(b: Battle, ev: BattleEvent[], u: Unit, before: number): void {
  for (const x of living(b, 'enemy')) {
    const by = strikers(b, x, before);
    if (by.length > 0 && x.hp > 0) prod(b, ev, x, by, u);
  }
  // 썩은 줄은 그 한 번에 쓰러져도 매달린 것을 떨어뜨린다
  for (const x of b.units) if (x.side === 'enemy' && x.hp <= 0 && traitOf(x)?.id === 'hoist' && strikers(b, x, before).length > 0) drop(b, ev, x);
  if (u.side === 'enemy') lunged(b, ev, u, before);
  tidy(b, ev);
}

/** 맞은 것 하나가 부리는 버릇 */
function prod(b: Battle, ev: BattleEvent[], x: Unit, by: readonly Unit[], actor: Unit): void {
  switch (traitOf(x)?.id) {
    case 'whirl':
      return spin(b, x);
    case 'savory':
      return x.mem.smells === b.round ? feast(b, ev, x) : undefined;
    case 'leaky':
      return leak(b, ev, x, by);
    case 'scoop':
      return actor.side === 'ally' ? scoop(b, ev, x, actor) : undefined;
    case 'clatter':
      return ring(b, ev, x, by[0]!);
    case 'dough':
      return sever(b, ev, x);
    case 'hoist':
      return drop(b, ev, x);
    case 'tipover':
      return topple(b, ev, x);
  }
}

/** 돌던 것이 다음 자리의 사람에게로 넘어간다 */
function spin(b: Battle, x: Unit): void {
  if (!pends(b, x) || x.plan?.kind !== 'skill') return;
  const line = reachable(b, x, 'any');
  const next = line[(line.findIndex((m) => m.uid === (x.plan as { target?: string }).target) + 1) % line.length];
  if (!next) return;
  x.plan.target = next.uid;
  if (x.tell) x.tell = { ...x.tell, target: next.uid };
}

/** 구수한 냄새에 달려들 것들. 저희끼리는 뜯지 않는다 */
export const gluttons = (b: Battle, x: Unit): Unit[] => mates(b, x).filter((m) => pends(b, m) && !isBoss(m.mob) && traitOf(m)?.id !== 'savory');
function feast(b: Battle, ev: BattleEvent[], x: Unit): void {
  const list = gluttons(b, x);
  if (list.length === 0) return;
  quirk(ev, x, 'savory', `구수한 냄새가 퍼졌다! 곁의 적이 ${josa(x.name, '을', '를')} 뜯어 먹는다.`);
  for (const m of list) {
    Object.assign(m, { stance: 'normal', charging: null, plan: { kind: 'idle' }, tell: { text: '뜯어 먹는다', tone: 'info' } });
    if (x.hp > 0) lose(b, ev, x, x.maxHp * TRAITS.savory.by);
  }
}

/** 사람마다 한 턴에 하나씩 구멍이 난다. 다 새면 쓰러진다. 되받아친 사람은 제 차례에 또 칠 수 있어, 이번 턴에 이미 낸 사람은 뺀다 */
function leak(b: Battle, ev: BattleEvent[], x: Unit, by: readonly Unit[]): void {
  const fresh = by.map((m) => `poked:${seatOf(b, m)}`).filter((key) => x.mem[key] !== b.round);
  if (fresh.length === 0) return;
  for (const key of fresh) x.mem[key] = b.round;
  x.mem.holes = Math.min(TRAITS.leaky.hits, (x.mem.holes ?? 0) + fresh.length);
  quirk(ev, x, 'leaky');
  if (x.mem.holes < TRAITS.leaky.hits) {
    shape(ev, x, x.mem.holes);
    return;
  }
  ev.push({ t: 'log', text: `${x.name}, 쌀이 다 새어 푹 꺼졌다!`, tone: 'good' });
  fall(b, ev, x);
}

/** 이 기술이 담겨 있는 소쿠리의 자리 */
export const keptIn = (u: Unit, id: SkillId): number | undefined => u.mem[`${KEPT}${id}`];
const KEPT = 'kept:';
/** 맞힌 기술을 담는다. 기다림이 없는 것은 담지 않는다 */
function scoop(b: Battle, ev: BattleEvent[], x: Unit, by: Unit): void {
  const id = skillNo(by.mem.move ?? 0);
  if (!id || SKILLS[id].wait === 0 || keptIn(by, id)) return;
  by.mem[`${KEPT}${id}`] = seatOf(b, x);
  quirk(ev, x, 'scoop', `${josa(x.name, '이', '가')} ${by.name}의 ${josa(SKILLS[id].name, '을', '를')} 주워 담았다`, 'bad');
  shape(ev, x, 1);
}

/** 담겨 있던 기술을 모두 꺼낸다 */
export function unscoop(u: Unit): void {
  for (const key of Object.keys(u.mem)) if (key.startsWith(KEPT)) delete u.mem[key];
}

/** 요란하게 울려, 아직 움직이지 않은 곁의 적이 모두 울린 사람에게 덤빈다. 잠든 것도 깨고, 나동그라진 것은 그대로다 */
export const roused = (b: Battle, x: Unit): Unit[] => mates(b, x).filter((m) => minds(m) && m.mem.acted !== b.round && !isBoss(m.mob) && !m.charging && traitOf(m)?.id !== 'clatter' && !has(m, 'broken'));
function ring(b: Battle, ev: BattleEvent[], x: Unit, by: Unit): void {
  rouseCrew(b, ev, x);
  const list = roused(b, x);
  if (list.length === 0) return;
  quirk(ev, x, 'clatter', `${josa(x.name, '이', '가')} 딸랑딸랑 울렸다! 모두 ${by.name}에게 덤빈다.`, 'bad');
  for (const m of living(b, 'ally')) if (m !== by && m.mem.rang === b.round) clearStatus(b, ev, m, 'marked');
  by.mem.rang = b.round;
  setStatus(ev, by, 'marked', 0);
  for (const m of list) {
    delete m.mem.rests;
    Object.assign(m, { stance: m.stance === 'counter' ? 'normal' : m.stance, plan: { kind: 'attack', target: by.uid }, tell: { text: '소리 난 쪽으로 간다', tone: 'warn', target: by.uid } });
  }
}

/** 졸던 우리도 깬다. 이번 턴에 막거나 쉬었어도 잠들지 않는다 */
function rouseCrew(b: Battle, ev: BattleEvent[], x: Unit): void {
  const list = living(b, 'ally').filter((m) => has(m, 'drowsy'));
  if (list.length === 0) return;
  for (const m of list) {
    clearStatus(b, ev, m, 'drowsy');
    Object.assign(m.mem, { dozy: 0, lulled: 0 });
  }
  ev.push({ t: 'log', text: `${x.name} 소리에 졸음이 달아났다`, tone: 'good' });
}

/** 가까이와 멀리서 함께 맞아 끊어진다. 턴마다 한 번이다 */
function sever(b: Battle, ev: BattleEvent[], x: Unit): void {
  if (tugged(b, x) !== BOTH || x.mem.cut === b.round) return;
  x.mem.cut = b.round;
  shape(ev, x, 0);
  quirk(ev, x, 'dough', `${josa(x.name, '이', '가')} 뚝 끊어졌다!`);
  lose(b, ev, x, x.maxHp * TRAITS.dough.by);
}
/** 가까이서(1) 맞았는지, 멀리서(2) 맞았는지, 둘 다인지 */
export const tugged = (b: Battle, x: Unit): number => (x.mem.tugAt === b.round ? x.mem.tug! : 0);
const BOTH = 3;

/** 이 동아줄에 매달린 것 */
export const hungBy = (b: Battle, rope: Unit): Unit | undefined => living(b, rope.side).find((x) => x.mem.hung === seatOf(b, rope));
/** 썩은 줄이 끊어져 매달린 것이 떨어진다 */
function drop(b: Battle, ev: BattleEvent[], rope: Unit): void {
  const to = rope.form === 1 ? hungBy(b, rope) : undefined;
  if (!to) return;
  delete to.mem.hung;
  clearStatus(b, ev, to, 'aloft');
  quirk(ev, rope, 'hoist', `썩은 줄이 끊어졌다! ${josa(to.name, '이', '가')} 떨어져 무너졌다.`);
  lose(b, ev, to, to.maxHp * TRAITS.hoist.by);
  if (to.hp > 0) setStatus(ev, to, 'broken', 0);
}

/** 맹공으로 함께 밀쳐져 엎어진다 */
function topple(b: Battle, ev: BattleEvent[], x: Unit): void {
  if (tipped(b, x) || shovers(b, x).length < topplers(b)) return;
  x.mem.tipped = b.round + TRAITS.tipover.turns;
  sit(b, x, TRAITS.tipover.turns);
  shape(ev, x, 1);
  quirk(ev, x, 'tipover', `${josa(x.name, '이', '가')} 쿵 엎어졌다!`);
}

/** 하려던 일을 잊고 이만큼의 턴이 지날 때까지 쉰다 */
function sit(b: Battle, x: Unit, turns: number): void {
  Object.assign(x, { stance: 'normal', charging: null, plan: { kind: 'idle' }, tell: null });
  x.mem.rests = b.round + turns;
}

/** 적이 제 기술로 사람을 친 뒤. 맹공인 사람을 받은 이마가 깨지고, 막아 낸 떡메가 튕긴다 */
function lunged(b: Battle, ev: BattleEvent[], u: Unit, before: number): void {
  const trait = traitOf(u);
  if (u.hp <= 0 || (trait?.id !== 'ram' && trait?.id !== 'pound') || u.plan?.kind !== 'skill' || u.plan.skill !== trait.skill) return;
  if (trait.id === 'pound') shape(ev, u, 0);
  const to = b.landed.slice(before).filter((l) => l.by === u.uid).map((l) => unitOf(b, l.to)).at(-1);
  if (!to) return;
  if (trait.id === 'ram' && to.stance === 'assault') {
    sit(b, u, TRAITS.ram.turns);
    shape(ev, u, 1);
    quirk(ev, u, 'ram', `${josa(u.name, '이', '가')} 이마를 찧고 나동그라졌다!`);
    setStatus(ev, u, 'broken', TRAITS.ram.turns);
  }
  if (trait.id === 'pound' && to.stance === 'guard') {
    const next = stoutest(mates(b, u)) ?? u;
    quirk(ev, next, 'pound', next === u ? `${josa(u.name, '이', '가')} 튕겨 나가 바닥에 처박혔다!` : `${josa(u.name, '이', '가')} 튕겨 나가 ${josa(next.name, '을', '를')} 찧었다!`);
    lose(b, ev, next, next.maxHp * TRAITS.pound.at);
  }
}

// ───────── 먼저 덤빈 것을 무는 덫 ─────────

/** 이 일이 다가가서 덤비는 것인지. 되받아치려고 기다리는 것과 둘이 함께 쓰는 것은 아니다 */
export const lunges = (cmd: Command | null): boolean => cmd !== null && (cmd.kind === 'attack' || (cmd.kind === 'skill' && SKILLS[cmd.skill].reach === 'near' && (SKILLS[cmd.skill].blow !== undefined || SKILLS[cmd.skill].follows !== undefined)));
/** 이번 턴에 다가가서 덤비려는 적인지 */
export const pounces = (f: Unit): boolean => (f.plan?.kind === 'attack' && f.stance !== 'counter') || (f.plan?.kind === 'skill' && MOB_SKILLS[f.plan.skill].reach === 'near' && MOB_SKILLS[f.plan.skill].power > 0);
/** at번째 사건부터 이 적이 다가가서 덤볐는지 */
const pounced = (ev: readonly BattleEvent[], at: number, u: Unit): boolean =>
  ev.slice(at).some((e) => (e.t === 'melee' && !e.counter && e.uid === u.uid) || (e.t === 'mobskill' && e.uid === u.uid && MOB_SKILLS[e.skill].reach === 'near' && MOB_SKILLS[e.skill].power > 0));
/** 이번 턴에 덤비는 첫 번째를 기다리는 덫 */
export const trapFor = (b: Battle, u: Unit): Unit | undefined => (isBoss(u.mob) || traitOf(u)?.id === 'snap' ? undefined : living(b, 'enemy').find((x) => traitOf(x)?.id === 'snap' && x.mem.bit !== b.round && minds(x) && !buried(x)));
/** 막 덤빈 것이 덫에 물린다 */
export function trapped(b: Battle, ev: BattleEvent[], u: Unit, at: number, cmd: Command | null): void {
  if (u.hp <= 0 || u.gone || !(u.side === 'ally' ? lunges(cmd) : pounced(ev, at, u))) return;
  const trap = trapFor(b, u);
  const trait = trap && traitOf(trap);
  if (!trap || trait?.id !== 'snap') return;
  trap.mem.bit = b.round;
  shape(ev, trap, 1);
  quirk(ev, trap, 'snap', `${josa(trap.name, '이', '가')} ${josa(u.name, '을', '를')} 덥석 물었다!`, u.side === 'ally' ? 'bad' : 'good');
  ev.push({ t: 'mobskill', uid: trap.uid, skill: trait.skill, targets: [u.uid] });
  if (u.side === 'ally') hurt(b, ev, trap, u, trap.atk * MOB_SKILLS[trait.skill].power, { kind: 'skill' });
  else lose(b, ev, u, u.maxHp * TRAITS.snap.at);
}

// ───────── 쓰러지거나 굳으면 풀리는 것 ─────────

/** 붙들고 있던 것이 쓰러지거나 굳으면 놓는다. 깨뜨린 사람은 조각을 줍는다 */
export function tidy(b: Battle, ev: BattleEvent[]): void {
  if (b.units.some((x) => traitOf(x)?.id === 'scoop')) for (const u of living(b, 'ally')) for (const key of Object.keys(u.mem)) {
    if (!key.startsWith(KEPT)) continue;
    const by = seated(b, u.mem[key]);
    if (by && by.hp > 0 && !by.gone) continue;
    const id = key.slice(KEPT.length) as SkillId;
    delete u.mem[key];
    delete u.cooldown[id];
    ev.push({ t: 'log', text: `${u.name}의 ${josa(SKILLS[id].name, '이', '가')} 돌아왔다!`, tone: 'good' });
  }
  for (const x of living(b, 'enemy')) {
    const rope = seated(b, x.mem.hung);
    if (rope && (rope.hp <= 0 || rope.gone || !minds(rope))) {
      delete x.mem.hung;
      clearStatus(b, ev, x, 'aloft');
      if (pends(b, x)) x.tell = null;
    }
  }
  slacken(b, ev);
  gatherUp(b, ev);
  flutterBack(b, ev);
}

/** 자세를 들던 것이 쓰러지거나 굳으면 따라 하던 것들이 흐트러진다 */
function slacken(b: Battle, ev: BattleEvent[]): void {
  const list = living(b, 'enemy').filter((x) => x.mem.drilled === b.round);
  if (list.length === 0 || living(b, 'enemy').some((x) => traitOf(x)?.id === 'drill' && minds(x))) return;
  for (const x of list) {
    delete x.mem.drilled;
    if (!minds(x) || x.mem.acted === b.round) continue;
    x.stance = 'normal';
  }
  ev.push({ t: 'log', text: '따라 하던 자세가 흐트러졌다', tone: 'good' });
}

/** 깨뜨린 사람이 조각을 줍는다. 다음 턴까지다. 제 차례 전에 되받아쳐 깨뜨렸으면 이번 턴의 일은 마치고 줍는다 */
function gatherUp(b: Battle, ev: BattleEvent[]): void {
  if (living(b, 'enemy').length === 0) return;
  for (const x of b.units) {
    const who = seated(b, x.mem.broke);
    if (!who || who.mem.passed !== b.round) continue;
    delete x.mem.broke;
    if (who.hp <= 0 || has(who, 'vajra') || has(who, 'steady')) continue;
    who.mem.sweeps = b.round;
    quirk(ev, who, 'shards', `${who.name}, 조각을 주워야 한다. 다음 턴에는 나서지 못한다.`, 'bad');
    stun(ev, who, TRAITS.shards.turns);
  }
}

/** 날려 간 것만 남으면 싸울 것이 없으므로 곧바로 돌아온다 */
function flutterBack(b: Battle, ev: BattleEvent[]): void {
  const all = living(b, 'enemy');
  if (all.length === 0 || !all.every((x) => traitOf(x)?.id === 'waft' && has(x, 'under'))) return;
  for (const x of all) {
    delete x.mem.rests;
    clearStatus(b, ev, x, 'under');
  }
}

// ───────── 모두 할 일을 정한 뒤 ─────────

/** 모범생이 드는 자세 */
const POSES: StanceId[] = ['assault', 'first', 'counter'];
const CALLS: Partial<Record<StanceId, string>> = { assault: '모두 맹공!', first: '모두 선공!', counter: '모두 반격!' };

/** 하나를 매달아 올리고, 모두에게 같은 자세를 잡게 한다 */
export function connive(b: Battle, ev: BattleEvent[]): void {
  const foes = living(b, 'enemy');
  for (const x of foes) delete x.mem.hung;
  for (const rope of foes.filter((x) => traitOf(x)?.id === 'hoist' && minds(x))) {
    rope.mem.rotten = rope.mem.rotten ? 0 : 1;
    shape(ev, rope, rope.mem.rotten);
    rope.tell = { ...rope.tell, ...(rope.mem.rotten ? { text: '썩은 줄이다', tone: 'warn' } : { text: '튼튼한 줄이다', tone: 'info' }) };
    const to = stoutest(mates(b, rope).filter((x) => traitOf(x)?.id !== 'hoist' && !has(x, 'aloft')));
    if (!to) continue;
    to.mem.hung = seatOf(b, rope);
    setStatus(ev, to, 'aloft', 0);
    to.tell = { ...to.tell, text: '줄에 끌려 올라갔다', tone: 'info' };
  }
  const head = foes.find((x) => traitOf(x)?.id === 'drill' && minds(x));
  if (!head) return;
  const pose = pick(b.rng, POSES.filter((p) => POSES.indexOf(p) !== head.mem.held));
  head.mem.held = POSES.indexOf(pose);
  for (const x of foes) {
    if (!minds(x) || !poised(x) || isBoss(x.mob) || x.charging || !x.plan || x.plan.kind === 'idle' || x.plan.kind === 'charge' || x.plan.kind === 'flee') continue;
    x.mem.drilled = b.round;
    x.stance = pose;
    // 기다렸다 되받아치는 동안에는 기술을 쓰지 못한다. 줄을 알리는 말은 남긴다
    if (pose === 'counter' && x.plan.kind === 'skill') Object.assign(x, { plan: { kind: 'attack' }, tell: x.tell && (x.mem.hung || traitOf(x)?.id === 'hoist') ? { text: x.tell.text, tone: x.tell.tone } : null });
  }
  head.tell = { text: CALLS[pose]!, tone: 'warn' };
}

// ───────── 턴이 끝날 때 ─────────

/** 모두 움직인 뒤. 아무도 물지 못한 덫이 제 발을 물고, 한쪽으로만 당겨진 떡이 늘어나고, 글 읽는 소리에 잠이 든다 */
export function windDown(b: Battle, ev: BattleEvent[]): void {
  for (const x of living(b, 'enemy')) {
    const id = traitOf(x)?.id;
    if (id === 'snap' && x.mem.bit !== b.round && minds(x) && !buried(x)) {
      shape(ev, x, 1);
      quirk(ev, x, 'snap', `${josa(x.name, '이', '가')} 제 발을 물었다`);
      lose(b, ev, x, x.maxHp * TRAITS.snap.at);
    }
    if (id === 'dough') {
      // 늦게 떨어진 별이나 길동무가 마저 당겼을 수 있다
      sever(b, ev, x);
      if (x.hp <= 0) continue;
      x.mem.taut = Number(tugged(b, x) > 0 && tugged(b, x) !== BOTH && canAct(x));
      shape(ev, x, x.mem.taut);
    }
  }
  if (living(b, 'enemy').some((x) => traitOf(x)?.id === 'lull' && minds(x))) recite(b, ev);
  tidy(b, ev);
}

/** 글 읽는 소리에 재워지는 곁의 적과, 졸리는 우리 */
export const sleepy = (b: Battle): { foes: Unit[]; crew: Unit[] } => ({
  foes: living(b, 'enemy').filter((x) => traitOf(x)?.id !== 'lull' && !isBoss(x.mob) && minds(x) && !buried(x) && hitters(b, x).length === 0 && !rests(b, x)),
  crew: living(b, 'ally').filter((x) => canAct(x) && !has(x, 'vajra') && !b.landed.some((l) => l.by === x.uid && !l.bonus)),
});
function recite(b: Battle, ev: BattleEvent[]): void {
  const { foes, crew } = sleepy(b);
  if (foes.length + crew.length === 0) return;
  quirk(ev, living(b, 'enemy').find((x) => traitOf(x)?.id === 'lull' && minds(x))!, 'lull', '글 읽는 소리에 졸음이 쏟아진다', 'plain');
  for (const x of foes) x.mem.rests = b.round + TRAITS.lull.turns;
  for (const x of crew) setStatus(ev, x, 'drowsy', TRAITS.lull.turns);
}

