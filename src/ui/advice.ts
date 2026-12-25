import { FULL, HUSH_MAX, LEANS, ORB_FULL, blockedBy, bossUnit, called, has, living, ratio, ready, skillTargets } from '../core/battle';
import type { Battle, ClassId, SkillId, StanceId, Unit } from '../core/types';
import { MOBS } from '../data/mobs';
import { COMBOS, SKILLS, STANCES, comboOf } from '../data/skills';
import { josa, subject } from './words';

// 적의 예고를 풀어 쓴 도움말. 명령을 고르는 동안 설명 칸에 나온다

export const COWED = '겁을 먹어 자세를 바꾸지 못한다. 정화나 부적으로 씻는다';

/** 겨눈 적의 자세가 무슨 뜻이고 어떻게 맞서는지 */
const FACING: Partial<Record<StanceId, string>> = {
  assault: '맹공 자세다. 세게 때리고 저도 아프게 맞는다',
  guard: '수비 자세다. 반만 들어간다. 다른 적부터 친다',
  first: '선공 자세다. 먼저 움직이지만 빈틈이 있다',
  counter: '반격 자세다. 가까이 가서 때리면 되받아친다. 기술로 친다',
};

export function readStance(f: Unit): string | null {
  return f.side === 'enemy' && !(f.mob && MOBS[f.mob].faceless) ? (FACING[f.stance] ?? null) : null;
}

/** 이 사람이 지금 쓸 수 있는 첫 기술 */
const usable = (b: Battle, u: Unit, ids: SkillId[]): SkillId | null => ids.find((id) => u.slots.includes(id) && blockedBy(b, u, id) === null) ?? null;

/** 무너진 주인에게 쏟을 기술 */
const FINISHER: Record<ClassId, SkillId[]> = { warrior: ['taegeuk', 'skysplit', 'pierce'], rogue: ['dance', 'backstab'], mage: ['hell', 'fire', 'thunder'], taoist: ['curse', 'judge'] };
/** 여의주를 깨는 기술. 전사는 앞의 이무기를 꿰뚫어 뒤의 여의주까지 친다 */
const SHATTER: Record<ClassId, SkillId[]> = { warrior: ['pierce'], rogue: ['vital', 'backstab'], mage: ['hell', 'fire', 'thunder'], taoist: ['judge'] };
/** 빛이 이만큼 찬 여의주부터 깨러 간다 */
const LIT = 2;
/** 빛이 차오르는 여의주와 거기에 쓸 기술. 다음 턴이면 다 차는 여의주는 깨기보다 마비로 멎게 한다 */
export function shatter(b: Battle, u: Unit): { orb: Unit; skill: SkillId | null } | null {
  const orb = living(b, 'enemy').find((f) => f.mob === 'orb' && (f.mem.light ?? 0) >= LIT);
  if (!orb || !u.cls) return null;
  const stay = (orb.mem.light ?? 0) >= ORB_FULL - 1 && !has(orb, 'steady') ? usable(b, u, ['shock']) : null;
  return { orb, skill: stay ?? usable(b, u, SHATTER[u.cls].filter((id) => id === 'pierce' || skillTargets(b, u, id).includes(orb))) };
}

/** 불가살이를 고치기 전 세 턴 동안의 말. 상처가 아무는 것은 보고 나서야 안다 */
const HOPELESS = ['26년 동안 아무도 이기지 못했다. 있는 힘껏 친다', '상처가 모두 아물었다. 뭔가 이상하다', '상처가 턴마다 아문다. 지금은 버틴다'];

/** 체력이 이만큼 남은 동료부터 살린다 */
const FAINT = 0.45;
const faint = (b: Battle): Unit | null => {
  const low = living(b, 'ally').reduce((a, c) => (ratio(c) < ratio(a) ? c : a));
  return ratio(low) < FAINT ? low : null;
};

/** 지금 권하는 기술. 단추를 반짝이고, 도사에게는 처음부터 골라 둔다 */
export function urge(b: Battle, u: Unit): SkillId | null {
  if (!u.cls || called(b, u)) return null;
  if (u.cls === 'taoist' && faint(b)) return usable(b, u, ['heal', 'healall']);
  const foes = living(b, 'enemy');
  if (foes.some((f) => f.charging !== null && !(f.plan?.kind === 'skill' && f.plan.skill === 'wrestle'))) {
    const cut = usable(b, u, ['shock', 'vital']);
    if (cut) return cut;
  }
  const lord = foes.find((f) => f.mob === b.boss && has(f, 'broken'));
  if (lord) return usable(b, u, FINISHER[u.cls].filter((id) => id !== 'curse' || !has(lord, 'curse')));
  return shatter(b, u)?.skill ?? null;
}

/** 여의주의 빛이 차오를 때. 닿지 않는 사람에게는 닿는 길을 알려 준다 */
function light(b: Battle, u: Unit): string | null {
  const found = shatter(b, u);
  if (!found) return null;
  const { orb, skill } = found;
  const now = `여의주에 빛이 찬다(${orb.mem.light}/${ORB_FULL})`;
  if (skill === 'shock') return `${now}. 여의주에 마비를 걸면 빛이 한 턴 멎는다`;
  if (skill === 'pierce') return `${now}. ${josa(SKILLS.pierce.name, '으로', '로')} 이무기를 치면 뒤의 여의주까지 꿰뚫는다`;
  if (skill) return `${now}. 다 차기 전에 ${josa(SKILLS[skill].name, '으로', '로')} 깨뜨린다`;
  const rogue = u.cls === 'warrior' && living(b, 'ally').find((x) => x.cls === 'rogue' && ready(b, u, x));
  return `${now}. ${rogue ? `${josa(rogue.name, '과', '와')} ${josa(COMBOS.cross.name, '을', '를')} 쓰면 여의주에도 닿는다` : '여의주는 동료에게 맡기고 이무기를 친다'}`;
}

/** 고친 뒤의 불가살이. 불이 약점이고, 기세가 빨리 차는 싸움이다 */
function rally(b: Battle, u: Unit, lord: Unit): string | null {
  const weak = '쇠를 먹는 짐승이라 불에 약하다';
  const mage = living(b, 'ally').find((x) => x.cls === 'mage');
  if (b.momentum >= FULL && mage && (u.cls === 'warrior' || u.cls === 'rogue') && ready(b, u, mage)) return `기세가 가득 찼다. ${josa(mage.name, '과', '와')} ${josa(comboOf(u.cls, 'mage').name, '을', '를')} 쓴다. 불에 약하다`;
  // 불을 쓰지 못하는 사람에게 내내 같은 말을 하지 않는다
  return u.cls === 'mage' || b.round - (lord.mem.since ?? 0) <= 2 ? weak : null;
}

/** 지금 가장 먼저 알아야 할 것. 특별한 것이 없으면 null. command는 동료에게도 직접 명령하는지 */
export function advice(b: Battle, u: Unit, command: boolean): string | null {
  if (called(b, u)) {
    const last = (bossUnit(b)?.mem.hush ?? 0) >= HUSH_MAX - 1;
    return `이름이 불렸다. ${last ? '이번에도 대답이 없으면 저승사자가 붓을 놓는다' : '공격하거나 기술을 쓰면 대답한 것이 된다'}. 쉬거나 반격 자세로 기다린다`;
  }
  if (has(u, 'fear')) return COWED;
  const other = living(b, 'ally').find((x) => called(b, x));
  if (other) return `${other.name}의 이름이 불렸다. ${command ? '그 차례에는 쉬게 한다' : '대답하지 않고 넘길 것이다'}. ${b.momentum >= FULL && ready(b, u, other) ? '둘이 합격기만 쓰지 않으면 된다' : '나는 쳐도 된다'}`;
  const best = urge(b, u);
  const foes = living(b, 'enemy');
  const who = (uid: string | undefined): string => (uid === u.uid ? '나' : (b.units.find((x) => x.uid === uid)?.name ?? '누군가'));
  for (const f of foes) {
    const p = f.plan;
    const skill = p?.kind === 'skill' ? p.skill : null;
    const to = p && 'target' in p ? p.target : undefined;
    if (skill === 'wrestle' && to === u.uid) {
      const lean = LEANS[f.mem.lean ?? 1]!;
      return `대장이 ${lean.text}. ${STANCES[lean.beat].name} 자세로 맞붙으면 이긴다`;
    }
    if (skill === 'wrestle') return `${who(to)}의 샅바를 잡았다. 대장이 ${LEANS[f.mem.lean ?? 1]!.text}. 맞설 자세는 이어서 고른다`;
    if (skill === 'rush' && best === 'shock') return `${who(to)}에게 돌진한다. 선공 자세로 마비를 걸면 끊긴다`;
    if (skill === 'rush') return to === u.uid ? '돌진이 온다. 수비로 받으면 엄니가 땅에 박힌다' : `${who(to)}에게 돌진한다. 수비로 받으면 엄니가 박힌다`;
    if (p?.kind === 'charge' && p.skill === 'rush') return `땅을 긁는다. 다음 턴에 ${who(to)}에게 돌진한다${u.cls === 'mage' ? '. 마비를 아껴 두었다가 그때 건다' : ''}`;
    if (p?.kind === 'charge' && p.skill === 'wrestle') return `샅바를 잡으러 온다. 다음 턴에 ${subject(who(to))} 씨름을 한다. 몸이 쏠리는 쪽을 본다`;
    if (skill === 'tidal') return '해일이 온다. 여의주를 깨거나, 수비와 금강불괴로 버틴다';
    if (skill === 'trample' && f.tell?.target) return f.tell.target === u.uid ? '나를 밟으려 한다. 수비로 받아 낸다' : `${josa(who(to), '을', '를')} 밟으려 한다. 그 사람은 수비로 받는다`;
    if (p?.kind === 'charge' && p.skill === 'inferno') {
      if (!usable(b, u, ['shock'])) return '몸을 달군다. 다음 턴에 숨을 내뿜으면 모두 수비로 받는다';
      return has(f, 'steady') ? '몸을 달군다. 지금은 마비를 버틴다. 아껴 두었다가 다음 턴에 기를 끊는다' : '몸을 달군다. 움직이기 전에 마비를 걸면 멎는다';
    }
    if (skill === 'surge') return '물속에서 솟구친다. 수비로 받는다';
    if (skill === 'inferno') return best === 'shock' ? '달궈진 숨이 온다. 선공 자세로 마비를 걸면 끊긴다' : '달궈진 숨이 온다. 수비나 금강불괴로 버틴다';
    if (f.charging && skill) return `${subject(f.name)} 기를 모았다. 마비로 끊거나 수비로 버틴다`;
  }
  const low = u.cls === 'taoist' && (best === 'heal' || best === 'healall') ? faint(b) : null;
  if (low) return low.uid === u.uid ? `내가 위험하다. ${josa(SKILLS[best!].name, '으로', '로')} 살린다` : `${subject(low.name)} 위험하다. ${josa(SKILLS[best!].name, '으로', '로')} 살린다`;
  const lord = foes.find((f) => f.mob === b.boss);
  if (!lord) return null;
  if (lord.look !== null) {
    const real = living(b, 'ally').find((x) => x.cls === lord.look);
    if (real) return real.uid === u.uid ? '가짜가 내 얼굴을 하고 있다. 내가 때리면 크게 휘청인다' : `${real.name}의 얼굴이다. 본인이 때리면 크게 휘청인다`;
  }
  const orb = light(b, u);
  if (orb) return orb;
  if (has(lord, 'broken')) return `${subject(lord.name)} ${lord.mob === 'reaper' ? '붓을 놓았다. 아무도 부르지 않는다' : '무너졌다'}. ${best === 'curse' ? '쇠약부를 걸면 모두의 한 방이 커진다' : best ? `맹공 자세로 ${josa(SKILLS[best].name, '을', '를')} 먹인다` : '맹공 자세로 크게 때린다'}`;
  if (lord.mob === 'bulgasari') return lord.mem.fixed ? rally(b, u, lord) : HOPELESS[Math.min(b.round, HOPELESS.length) - 1]!;
  return null;
}

/** 기를 모으는 적이 있을 때 끊는 기술의 설명을 바꿔 준다 */
export function breaks(b: Battle): string | null {
  const f = living(b, 'enemy').find((x) => x.charging !== null);
  return f ? `지금 쓰면 ${josa(f.name, '이', '가')} 모은 기를 끊는다` : null;
}
