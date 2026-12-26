import type { Crowd } from '../../../data/kings';
import { josa } from '../../korean';
import { foeAct, takeStance } from '../foes';
import { MAX_FOES, has, living, setStatus, summon } from '../state';
import { improvise, type BossRule } from './rule';

/** 맞을 때마다 품에서 새끼가 튀어나오는 왕. 한 번에 크게 맞으면 뒤집히고, 뒤집혀 있는 동안에는 새끼도 나오지 못한다. 독과 화상은 맞은 것으로 치지 않는다 */
export const crowd = (d: Crowd): BossRule => ({
  plan(b, _ev, u) {
    takeStance(b, u);
    improvise(b, u, d.moves);
  },

  act: foeAct,

  topples: (u, amount) => !has(u, 'broken') && amount >= u.maxHp * d.flip,

  after(b, ev, u) {
    const { struck = 0 } = u.mem;
    delete u.mem.struck;
    if (u.hp <= 0 || struck === 0 || has(u, 'broken')) return;
    if (struck >= u.maxHp * d.flip) {
      ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 뒤집혔다! 배가 훤히 드러났다`, tone: 'gold' });
      Object.assign(u, { plan: { kind: 'idle' }, tell: null });
      setStatus(ev, u, 'broken', 1);
      return;
    }
    if ((u.mem.out ?? 0) >= d.pups || living(b, 'enemy').length >= MAX_FOES) return;
    u.mem.out = (u.mem.out ?? 0) + 1;
    ev.push({ t: 'log', text: `${u.name}의 품에서 새끼가 튀어나왔다!`, tone: 'bad' });
    summon(b, ev, [d.pup], true);
  },
});
