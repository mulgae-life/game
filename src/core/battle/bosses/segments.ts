import type { Segments } from '../../../data/kings';
import { MOB_SKILLS } from '../../../data/skills';
import type { Unit } from '../../types';
import { again, foeAct, takeStance } from '../foes';
import { has, ratio, setStatus } from '../state';
import { improvise, type BossRule } from './rule';

/** 마디마다 발이 달려 여러 번 때리는 왕. 다칠 때마다 마디가 떨어져 때리는 수가 줄고, 마지막 마디만 남으면 성을 낸다 */
export const segments = (d: Segments): BossRule => {
  /** 느려졌거나, 모두를 밟거나, 되받아치려고 기다리는 턴에는 이어 때리지 않는다 */
  const rest = (u: Unit): number[] => {
    const p = u.plan;
    const single = p?.kind === 'attack' ? u.stance !== 'counter' : p?.kind === 'skill' && MOB_SKILLS[p.skill].reach !== 'all';
    return single && !has(u, 'frost') ? (d.more[u.form] ?? []) : [];
  };
  return {
    plan(b, _ev, u) {
      takeStance(b, u);
      improvise(b, u, d.moves);
      const more = rest(u).length;
      if (more > 0) u.tell = { text: `${more + 1}번 때린다`, tone: 'warn' };
    },

    act(b, ev, u) {
      foeAct(b, ev, u);
      again(b, ev, u, rest(u));
    },

    again: rest,

    after(_b, ev, u) {
      const form = d.at.filter((share) => ratio(u) <= share).length;
      if (u.hp <= 0 || form <= u.form) return;
      u.form = form;
      ev.push({ t: 'form', uid: u.uid, form }, { t: 'log', text: `${u.name}의 마디가 떨어졌다. 발이 엉켜 비틀거린다!`, tone: 'gold' });
      // 이번 턴에 이어 때리려던 수도 준다
      if (u.tell) u.tell = rest(u).length > 0 ? { text: `${rest(u).length + 1}번 때린다`, tone: 'warn' } : null;
      setStatus(ev, u, 'broken', 1);
      if (form < d.at.length) return;
      setStatus(ev, u, 'rage', Infinity);
      ev.push({ t: 'log', text: `${u.name}, 남은 발을 세어 보고 성이 났다!`, tone: 'bad' });
    },
  };
};
