import type { Pack } from '../../../data/kings';
import { josa } from '../../korean';
import { foeAct, foeTarget, takeStance } from '../foes';
import { living, setStatus } from '../state';
import { improvise, tick, type BossRule } from './rule';

/** 부하와 함께 사냥하는 왕. 몇 턴마다 한 사람을 표적으로 짚고, 그 턴에는 모두가 그 사람을 덮친다. 부하를 잃을 때마다 사나워지는 몫은 몹의 자료(mourns)에 있다 */
export const pack = (d: Pack): BossRule => ({
  plan(b, ev, u) {
    takeStance(b, u);
    const to = tick(u) % d.every === 0 && living(b, 'enemy').length > 1 ? foeTarget(b, u, 'any') : null;
    if (!to) {
      improvise(b, u, d.moves);
      return;
    }
    // 턴을 시작하며 거는 것이라 0이면 이번 턴 동안 이어진다
    setStatus(ev, to, 'marked', 0);
    if (u.stance === 'counter') u.stance = 'normal';
    u.plan = { kind: 'attack', target: to.uid };
    u.tell = { text: d.hint, tone: 'warn', target: to.uid };
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${josa(to.name, '을', '를')} 가리켰다. 모두 달려든다!`, tone: 'bad' });
  },

  act: foeAct,

  after(b, ev, u) {
    const lost = b.units.filter((x) => x.side === 'enemy' && x.uid !== u.uid && x.hp <= 0 && !x.gone).length;
    if (u.hp <= 0 || lost <= (u.mem.mourned ?? 0)) return;
    u.mem.mourned = lost;
    if (u.form === 0) {
      u.form = 1;
      ev.push({ t: 'form', uid: u.uid, form: 1 });
    }
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${d.grieves}`, tone: 'bad' });
  },
});
