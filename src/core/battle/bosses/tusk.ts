import { MOB_SKILLS } from '../../../data/skills';
import { chance } from '../../rng';
import { hurt } from '../damage';
import { foeAct, foeTarget, lost, reaim, takeStance, unleash, windUp } from '../foes';
import { countered } from '../heroes';
import { has, ratio, setStatus, spend } from '../state';
import type { BattleEvent } from '../../types';
import { brew, intend, tick, type BossRule } from './rule';

/** 외엄니. 땅을 긁었다가 한 사람에게 돌진한다. 수비로 받아 내면 엄니가 박혀 버둥댄다 */
export const tusk: BossRule = {
  plan(b, _ev, u) {
    takeStance(b, u);
    if (u.charging) {
      const target = reaim(b, u, 'near');
      intend(u, 'rush', target, { text: '돌진한다', tone: 'warn', target });
      return;
    }
    if (tick(u) >= (u.mem.wild ? 1 : 2)) {
      u.mem.clock = 0;
      brew(u, 'rush', foeTarget(b, u, 'near')?.uid, '땅을 긁는다');
      return;
    }
    if (chance(b.rng, 0.55)) intend(u, 'gore');
    else u.plan = { kind: 'attack' };
  },

  act(b, ev, u) {
    const plan = u.plan;
    if (plan?.kind === 'charge') {
      windUp(ev, u, 'rush', '외엄니가 땅을 긁으며 노려본다. 다음 턴에 돌진한다!', plan.target);
      return;
    }
    if (plan?.kind !== 'skill' || plan.skill !== 'rush') {
      foeAct(b, ev, u);
      return;
    }
    ev.push({ t: 'act', uid: u.uid });
    const to = foeTarget(b, u, 'near', plan.target);
    if (!to) return lost(ev, u);
    unleash(b, ev, u);
    const held = to.stance === 'guard';
    const hit: Extract<BattleEvent, { t: 'mobskill' }> = { t: 'mobskill', uid: u.uid, skill: 'rush', targets: [to.uid] };
    ev.push(hit);
    const dealt = hurt(b, ev, u, to, u.atk * MOB_SKILLS.rush.power, { kind: 'skill', near: true });
    if (!held) {
      if (dealt > 0) countered(b, ev, u, to);
      return;
    }
    if (u.hp <= 0) return;
    if (to.hp > 0) hit.note = 'stuck';
    ev.push({ t: 'log', text: to.hp > 0 ? `${to.name}, 버텼다! 외엄니의 엄니가 땅에 박혔다` : `${to.name}, 쓰러지면서도 엄니를 붙들었다! 외엄니가 버둥댄다`, tone: 'gold' });
    setStatus(ev, u, 'stun', 1);
    setStatus(ev, u, 'broken', 1);
  },

  after(_b, ev, u) {
    if (u.hp <= 0 || ratio(u) > 0.4 || !spend(u, 'wild')) return;
    u.mem.wild = 1;
    if (!has(u, 'stun')) ev.push({ t: 'say', uid: u.uid, text: '꾸에에엑!' });
    ev.push({ t: 'log', text: '외엄니가 눈을 부릅떴다. 이제 쉬지 않고 돌진한다.', tone: 'bad' });
  },
};
