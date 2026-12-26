import type { Trio } from '../../../data/kings';
import { foeAct, takeStance } from '../foes';
import { ratio, summon } from '../state';
import { improvise, type BossRule } from './rule';

/** 껍데기에 셋이 들어 있는 왕. 껍데기가 다 깨지거나 독과 화상으로 많이 다치면 형제들이 나온다. 하나라도 서 있으면 쓰러진 형제가 다시 일어나는 것은 몹의 성질(kin)이다 */
export const trio = (d: Trio): BossRule => ({
  begin(_b, u) {
    u.mem.shell = d.hits;
  },

  plan(b, _ev, u) {
    takeStance(b, u);
    improvise(b, u, u.form === 0 ? d.moves : d.out);
  },

  act: foeAct,

  after(b, ev, u) {
    if (u.hp <= 0 || u.form !== 0 || (u.mem.shell && ratio(u) >= d.at)) return;
    if (u.mem.shell) ev.push({ t: 'shell', uid: u.uid, left: 0 });
    u.mem.shell = 0;
    u.form = 1;
    u.name = d.first;
    Object.assign(u, { plan: { kind: 'idle' }, tell: null });
    ev.push({ t: 'form', uid: u.uid, form: 1 }, { t: 'log', text: d.opens, tone: 'gold' });
    summon(b, ev, d.brothers, true);
  },
});
