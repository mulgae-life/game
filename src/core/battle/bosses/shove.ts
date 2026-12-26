import type { Shove } from '../../../data/kings';
import { josa } from '../../korean';
import type { Battle, Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { living } from '../state';
import { casts, gauge, getsUp, improvise, intend, lieDown, slump, type BossRule } from './rule';

/** 이번 턴에 왕을 민 힘. 버티는 힘을 1로 친다. 준 피해에, 수비하며 버틴 사람들이 보탠다 */
export const pushed = (b: Battle, u: Unit, d: Shove): number =>
  (u.mem.struck ?? 0) / (u.maxHp * d.hold) + living(b, 'ally').filter((x) => x.stance === 'guard').length * d.brace;

/** 모래판에서 밀고 밀리는 왕. 한 턴에 버티는 힘보다 세게 밀면 물러나고, 모자라면 다가온다. 끝까지 밀리면 뒤집히고, 끝까지 다가오면 모두를 내던진다 */
export const shove = (d: Shove): BossRule => ({
  begin(_b, u) {
    u.mem.gauge = 0;
  },

  plan(b, _ev, u) {
    u.mem.struck = 0;
    if (u.form === 1) {
      lieDown(u, d.down);
      return;
    }
    if (u.mem.gauge! >= d.steps) {
      u.stance = 'normal';
      intend(u, d.toss, undefined, { text: d.hint, tone: 'warn' });
      return;
    }
    takeStance(b, u);
    improvise(b, u, d.moves);
  },

  act(b, ev, u) {
    u.mem.moved = b.round;
    foeAct(b, ev, u);
  },

  end(b, ev, u) {
    if (u.form === 1) {
      if (getsUp(ev, u, `${josa(u.name, '이', '가')} 몸을 뒤집고 일어났다`)) gauge(ev, u, 0);
      return;
    }
    if (casts(u, d.toss)) {
      const threw = ev.some((e) => e.t === 'mobskill' && e.uid === u.uid && e.skill === d.toss);
      if (!threw) ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 던지지 못하고 힘이 풀려 물러났다`, tone: 'good' });
      gauge(ev, u, 0);
      return;
    }
    const back = pushed(b, u, d) >= 1;
    // 굳어 있던 턴에는 밀리기만 하고 다가오지 못한다
    if (!back && u.mem.moved !== b.round) return;
    gauge(ev, u, u.mem.gauge! + (back ? -1 : 1));
    const [text, tone] = back ? ['한 걸음 밀려났다', 'good' as const] : ['한 걸음 다가왔다', 'bad' as const];
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${text}`, tone });
    if (u.mem.gauge! > -d.steps) return;
    slump(ev, u, 1, d.flat, `${josa(u.name, '이', '가')} 모래판 밖으로 밀려나 벌렁 뒤집혔다!`);
  },
});
