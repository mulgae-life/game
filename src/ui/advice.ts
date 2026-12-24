import { LEANS, ORB_FULL, blockedBy, called, has, living, ratio } from '../core/battle';
import type { Battle, ClassId, SkillId, StanceId, Unit } from '../core/types';
import { MOBS } from '../data/mobs';
import { SKILLS, STANCES } from '../data/skills';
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
  return lord ? usable(b, u, FINISHER[u.cls].filter((id) => id !== 'curse' || !has(lord, 'curse'))) : null;
}

/** 지금 가장 먼저 알아야 할 것. 특별한 것이 없으면 null. command는 동료에게도 직접 명령하는지 */
export function advice(b: Battle, u: Unit, command: boolean): string | null {
  if (called(b, u)) return '이름이 불렸다. 공격하거나 기술을 쓰면 명부에 적힌다. 쉬거나 물건을 쓰면 괜찮다';
  if (has(u, 'fear')) return COWED;
  const other = living(b, 'ally').find((x) => called(b, x));
  if (other) return `${other.name}의 이름이 불렸다. 움직이면 명부에 적힌다. ${command ? '그 차례에는 쉬게 한다' : '지휘를 켜면 쉬게 할 수 있다'}`;
  const best = urge(b, u);
  const foes = living(b, 'enemy');
  const who = (uid: string | undefined): string => (uid === u.uid ? '나' : (b.units.find((x) => x.uid === uid)?.name ?? '누군가'));
  for (const f of foes) {
    const p = f.plan;
    const skill = p?.kind === 'skill' ? p.skill : null;
    const to = p && 'target' in p ? p.target : undefined;
    if (skill === 'wrestle' && to === u.uid) {
      const lean = LEANS[f.mem.lean ?? 1]!;
      return `대장의 몸이 ${lean.text}. ${STANCES[lean.beat].name} 자세로 맞붙으면 이긴다`;
    }
    if (skill === 'wrestle') return `${who(to)}의 샅바를 잡았다. 몸이 ${LEANS[f.mem.lean ?? 1]!.text}. 맞설 자세는 이어서 고른다`;
    if (skill === 'rush' && best === 'shock') return `${who(to)}에게 돌진한다. 선공 자세로 마비를 걸면 끊긴다`;
    if (skill === 'rush') return to === u.uid ? '돌진이 온다. 수비로 받으면 엄니가 땅에 박힌다' : `${who(to)}에게 돌진한다. 수비로 받으면 엄니가 박힌다`;
    if (p?.kind === 'charge' && p.skill === 'rush') return `땅을 긁는다. 다음 턴에 ${who(to)}에게 돌진한다${u.cls === 'mage' ? '. 마비를 아껴 두었다가 그때 건다' : ''}`;
    if (p?.kind === 'charge' && p.skill === 'wrestle') return `샅바를 잡으러 온다. 다음 턴에 ${subject(who(to))} 씨름을 한다. 몸이 쏠리는 쪽을 본다`;
    if (skill === 'tidal') return '해일이 온다. 여의주를 깨거나, 수비와 금강불괴로 버틴다';
    if (skill === 'trample' && f.tell?.target) return f.tell.target === u.uid ? '나를 밟으려 한다. 수비로 받아 낸다' : `${josa(who(to), '을', '를')} 밟으려 한다. 그 사람은 수비로 받는다`;
    if (p?.kind === 'charge' && p.skill === 'inferno') return usable(b, u, ['shock']) ? '몸을 달군다. 움직이기 전에 마비를 걸면 멎는다' : '몸을 달군다. 다음 턴에 숨을 내뿜으면 모두 수비로 받는다';
    if (skill === 'surge') return '물속에서 솟구친다. 수비로 받는다';
    if (skill === 'inferno') return '달궈진 숨이 온다. 수비나 금강불괴로 버틴다';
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
  const orb = foes.find((f) => f.mob === 'orb');
  if (orb && (orb.mem.light ?? 0) >= 2) return `여의주에 빛이 찬다(${orb.mem.light}/${ORB_FULL}). 다 차기 전에 깨뜨린다`;
  if (has(lord, 'broken')) return `${subject(lord.name)} 무너졌다. ${best === 'curse' ? '쇠약부를 걸면 모두의 한 방이 커진다' : best ? `맹공 자세로 ${josa(SKILLS[best].name, '을', '를')} 먹인다` : '맹공 자세로 크게 때린다'}`;
  if (lord.mob === 'bulgasari') return lord.mem.fixed ? '쇠를 먹는 짐승이라 불에 약하다' : '상처가 턴마다 아문다. 지금은 버틴다';
  return null;
}

/** 기를 모으는 적이 있을 때 끊는 기술의 설명을 바꿔 준다 */
export function breaks(b: Battle): string | null {
  const f = living(b, 'enemy').find((x) => x.charging !== null);
  return f ? `지금 쓰면 ${josa(f.name, '이', '가')} 모은 기를 끊는다` : null;
}
