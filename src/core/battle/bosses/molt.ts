import type { Molt } from '../../../data/kings';
import { josa } from '../../korean';
import { foeAct, takeStance } from '../foes';
import { cleanse, has, living, setStatus, summon } from '../state';
import { casts, improvise, intend, tick, type BossRule } from './rule';

/** 허물을 벗는 왕. 걸린 것을 모두 씻고 벗은 허물을 앞에 세우지만, 새살이 굳을 때까지 무너진 것처럼 아프게 맞는다. 허물이 남아 있으면 또 벗지 않는다 */
export const molt = (d: Molt): BossRule => ({
  plan(b, _ev, u) {
    takeStance(b, u);
    if (tick(u) % d.every === 0 && living(b, 'enemy').every((x) => x.mob !== d.husk)) intend(u, d.shed, undefined, { text: d.hint, tone: 'info' });
    else improvise(b, u, d.moves);
  },

  brings: (u) => (casts(u, d.shed) ? [d.husk] : []),
  rinses: (u) => casts(u, d.shed),

  act(b, ev, u) {
    if (!casts(u, d.shed)) {
      foeAct(b, ev, u);
      return;
    }
    ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: d.shed, targets: [u.uid] });
    cleanse(b, ev, u);
    u.form = 1;
    ev.push({ t: 'form', uid: u.uid, form: 1 });
    summon(b, ev, [d.husk], true);
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 허물을 벗었다. 걸린 것이 모두 씻겼지만 속살이 여리다!`, tone: 'gold' });
    setStatus(ev, u, 'broken', d.tender);
  },

  end(_b, ev, u) {
    if (u.form !== 1 || has(u, 'broken')) return;
    u.form = 0;
    ev.push({ t: 'form', uid: u.uid, form: 0 }, { t: 'log', text: `${u.name}의 새살이 굳었다`, tone: 'plain' });
  },
});
