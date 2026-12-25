import { chance, pick } from '../../rng';
import type { Battle, BattleEvent, ClassId, MobSkillId, Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { living, ratio, setStatus, spend, summon } from '../state';
import { intend, tick, type BossRule } from './rule';

/** 도사의 얼굴로 상처를 고치는 횟수. 끝이 없으면 혼자 남은 도사와의 싸움이 끝나지 않는다 */
const HEALS = 3;
const MIMIC: Record<ClassId, MobSkillId> = { warrior: 'ratblow', rogue: 'ratstep', mage: 'ratfire', taoist: 'ratheal' };

/** 일행 가운데 한 사람의 얼굴을 훔친다 */
function wear(b: Battle, ev: BattleEvent[], u: Unit): void {
  const faces = living(b, 'ally').filter((x) => x.cls && x.cls !== u.look);
  const who = faces.length > 0 ? pick(b.rng, faces) : null;
  ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: 'nail', targets: [u.uid] });
  if (!who) return;
  u.look = who.cls!;
  u.mem.clock = 0;
  ev.push({ t: 'look', uid: u.uid, look: u.look }, { t: 'log', text: `서생원이 ${who.name}의 얼굴이 되었다. 본인이 때리면 크게 휘청인다.`, tone: 'bad' });
}

/** 서생원. 손톱을 먹고 일행의 모습이 되어 그 사람의 기술을 쓴다 */
export const ratlord: BossRule = {
  plan(b, _ev, u) {
    takeStance(b, u);
    if (u.form === 1) {
      if (chance(b.rng, 0.5)) intend(u, 'gnaw');
      else u.plan = { kind: 'attack' };
      return;
    }
    const due = u.look ? tick(u) > 3 : ratio(u) <= 0.72;
    if (due && living(b, 'ally').some((x) => x.cls !== u.look)) {
      intend(u, 'nail', undefined, { text: '손톱을 꺼냈다', tone: 'info' });
      return;
    }
    // 도사의 얼굴로는 한 턴 걸러 한 번만 고친다
    const spent = u.look === 'taoist' && ((u.mem.clock ?? 0) % 2 === 0 || (u.mem.healed ?? 0) >= HEALS);
    if (u.look && !spent) intend(u, MIMIC[u.look], undefined, { text: '흉내 낸다', tone: 'info' });
    else if (chance(b.rng, 0.4)) intend(u, 'gnaw');
    else u.plan = { kind: 'attack' };
  },

  act(b, ev, u) {
    if (u.plan?.kind === 'skill' && u.plan.skill === 'nail') {
      wear(b, ev, u);
      return;
    }
    if (u.plan?.kind === 'skill' && u.plan.skill === 'ratheal') u.mem.healed = (u.mem.healed ?? 0) + 1;
    foeAct(b, ev, u);
  },

  after(b, ev, u) {
    if (u.hp <= 0 || ratio(u) > 0.32 || !spend(u, 'bare')) return;
    if (u.look) ev.push({ t: 'look', uid: u.uid, look: null });
    u.look = null;
    u.form = 1;
    u.plan = { kind: 'idle' };
    u.tell = null;
    u.atk = Math.round(u.atk * 1.2);
    ev.push({ t: 'form', uid: u.uid, form: 1 }, { t: 'log', text: '둔갑이 풀렸다! 갓이 벗겨진 서생원이 새끼들을 부른다', tone: 'bad' });
    setStatus(ev, u, 'broken', 0);
    ev.push({ t: 'mobskill', uid: u.uid, skill: 'callrat', targets: [] });
    summon(b, ev, ['rat', 'rat']);
  },
};
