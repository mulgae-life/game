import type { Hoard } from '../../../data/kings';
import { MOB_SKILLS } from '../../../data/skills';
import { josa } from '../../korean';
import type { BattleEvent, Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { casts, gauge, getsUp, improvise, intend, lieDown, slump, tick, type BossRule } from './rule';

/** 배가 찬 몫. 1이면 터진다 */
export const filled = (u: Unit, d: Hoard): number => (u.mem.struck ?? 0) / (u.maxHp * d.holds);
/** 배가 이만큼 찼을 때 게워 내는 힘에 곱하는 배율 */
export const surgeOf = (d: Hoard, share: number): number => 1 + (d.full * Math.min(1, share)) / MOB_SKILLS[d.belch].power;

/** 맞은 것을 배에 담았다가 몇 턴마다 모두에게 게워 내는 왕. 담을 수 있는 것보다 많이 맞으면 터져 비틀거린다. 독과 화상은 배에 담기지 않는다 */
export const hoard = (d: Hoard): BossRule => {
  /** 배가 찬 만큼 눈금과 모습과 게워 내는 힘을 맞춘다 */
  const swell = (ev: BattleEvent[], u: Unit): void => {
    const share = filled(u, d);
    gauge(ev, u, Math.min(d.cells, Math.floor(share * d.cells)));
    u.mem.surge = surgeOf(d, share);
    const form = share >= 0.5 ? 1 : 0;
    if (u.form === form) return;
    u.form = form;
    ev.push({ t: 'form', uid: u.uid, form });
  };
  const empty = (u: Unit): void => void Object.assign(u.mem, { struck: 0, clock: 0 });
  return {
    begin(_b, u) {
      Object.assign(u.mem, { gauge: 0, surge: 1 });
    },

    plan(b, _ev, u) {
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      takeStance(b, u);
      if (tick(u) >= d.every) {
        u.stance = 'normal';
        intend(u, d.belch, undefined, { text: d.hint, tone: 'warn' });
      } else improvise(b, u, d.moves);
    },

    act(b, ev, u) {
      const belches = casts(u, d.belch);
      // 부푼 배가 꺼지면서 쏟아진다. 힘은 이미 셈해 두었다
      if (belches && u.form !== 0) {
        u.form = 0;
        ev.push({ t: 'form', uid: u.uid, form: 0 });
      }
      foeAct(b, ev, u);
      if (!belches || u.hp <= 0) return;
      u.plan = { kind: 'idle' };
      empty(u);
      swell(ev, u);
    },

    after(_b, ev, u) {
      if (u.hp <= 0 || u.mem.down) return;
      swell(ev, u);
      if (filled(u, d) < 1) return;
      empty(u);
      slump(ev, u, 1, d.bursts, `${josa(u.name, '이', '가')} 더 담지 못하고 배가 터졌다!`, true);
    },

    end(_b, ev, u) {
      if (!u.mem.down) return;
      // 누워서 맞은 것은 담지 못한다
      if (getsUp(ev, u, `${josa(u.name, '이', '가')} 숨을 고르고 다시 지붕을 받친다`)) empty(u);
      if (!u.mem.down) swell(ev, u);
    },
  };
};
