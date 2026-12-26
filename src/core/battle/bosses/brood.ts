import type { Brood } from '../../../data/kings';
import { josa } from '../../korean';
import { foeAct, takeStance } from '../foes';
import { living, summon } from '../state';
import { casts, improvise, intend, tick, type BossRule } from './rule';

/** 몇 턴마다 부하를 부르는 왕. 끝없이 불러 싸움이 끝나지 않는 일이 없게 부르는 수가 정해져 있다. 부하가 서 있는 동안 덜 다치는 몫은 몹의 자료(cover)에 있다 */
export const brood = (d: Brood): BossRule => ({
  plan(b, ev, u) {
    takeStance(b, u);
    const left = (u.mem.called ?? 0) < d.calls;
    const turn = tick(u) % d.every;
    if (d.regains && u.form === 1 && left && turn === d.every - 1) {
      u.form = 0;
      ev.push({ t: 'form', uid: u.uid, form: 0 }, { t: 'log', text: `${josa(u.name, '이', '가')} ${d.regains}`, tone: 'bad' });
    }
    if (turn === 0 && left && living(b, 'enemy').length <= d.most) intend(u, d.call, undefined, { text: d.hint, tone: 'info' });
    else improvise(b, u, d.moves);
  },

  brings: (u) => (casts(u, d.call) ? d.young : []),

  act(b, ev, u) {
    if (!casts(u, d.call)) {
      foeAct(b, ev, u);
      return;
    }
    ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: d.call, targets: [] });
    summon(b, ev, d.young, true);
    if (d.regains) {
      u.form = 1;
      ev.push({ t: 'form', uid: u.uid, form: 1 });
    }
    u.mem.called = (u.mem.called ?? 0) + 1;
    if (u.mem.called === d.calls) ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${d.spent}`, tone: 'good' });
  },
});
