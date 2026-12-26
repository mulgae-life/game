import type { Sky } from '../../../data/kings';
import { MOB_SKILLS } from '../../../data/skills';
import { josa } from '../../korean';
import type { Battle, BattleEvent, Unit } from '../../types';
import { hurt } from '../damage';
import { foeAct, foeTarget, lost, reaim, takeStance, unleash, windUp } from '../foes';
import { clearStatus, has, setStatus } from '../state';
import { improvise, intend, tick, type BossRule } from './rule';

/** 땅에 처박힌다 */
function crash(b: Battle, ev: BattleEvent[], u: Unit, text: string): void {
  clearStatus(b, ev, u, 'aloft');
  Object.assign(u, { charging: null, plan: { kind: 'idle' }, tell: null });
  ev.push({ t: 'log', text, tone: 'gold' });
  setStatus(ev, u, 'broken', 1);
}

/** 날아올라 가까운 공격을 피하다가 한 사람에게 내리꽂는 왕. 떠 있을 때 세게 맞거나 기를 끊기면 떨어지고, 수비로 받으면 처박힌다 */
export const sky = (d: Sky): BossRule => ({
  plan(b, _ev, u) {
    takeStance(b, u);
    if (u.charging) {
      const target = reaim(b, u, 'any');
      intend(u, d.plunge, target, { text: '내리꽂는다', tone: 'warn', target });
      return;
    }
    if (tick(u) < d.every) {
      improvise(b, u, d.moves);
      return;
    }
    u.mem.clock = 0;
    intend(u, d.soar, undefined, { text: d.hint, tone: 'info' });
  },

  act(b, ev, u) {
    const { plan } = u;
    if (plan?.kind !== 'skill' || (plan.skill !== d.soar && plan.skill !== d.plunge)) {
      foeAct(b, ev, u);
      return;
    }
    ev.push({ t: 'act', uid: u.uid });
    if (plan.skill === d.soar) {
      ev.push({ t: 'mobskill', uid: u.uid, skill: d.soar, targets: [u.uid] });
      setStatus(ev, u, 'aloft', 1);
      u.mem.height = u.hp;
      windUp(ev, u, d.plunge, `${josa(u.name, '이', '가')} 날아올랐다. 다음 턴에 내리꽂는다!`, foeTarget(b, u, 'any')?.uid);
      return;
    }
    clearStatus(b, ev, u, 'aloft');
    const to = foeTarget(b, u, 'any', plan.target);
    if (!to) return lost(ev, u);
    unleash(b, ev, u);
    const held = to.stance === 'guard' || has(to, 'vajra');
    const hit: Extract<BattleEvent, { t: 'mobskill' }> = { t: 'mobskill', uid: u.uid, skill: d.plunge, targets: [to.uid] };
    ev.push(hit);
    hurt(b, ev, u, to, u.atk * MOB_SKILLS[d.plunge].power, { kind: 'skill' });
    if (!held || u.hp <= 0) return;
    if (to.hp > 0) hit.note = 'stuck';
    crash(b, ev, u, `${to.name}, ${to.hp > 0 ? '받아 냈다' : '쓰러지면서도 받아 냈다'}! ${u.name}의 부리가 땅에 박혔다`);
  },

  after(b, ev, u) {
    if (u.hp <= 0 || !has(u, 'aloft')) return;
    if (!u.charging) crash(b, ev, u, `${josa(u.name, '이', '가')} 날갯짓을 놓치고 떨어졌다!`);
    else if ((u.mem.height ?? u.hp) - u.hp >= u.maxHp * d.crash) crash(b, ev, u, `${josa(u.name, '이', '가')} 얻어맞고 떨어졌다!`);
  },
});
