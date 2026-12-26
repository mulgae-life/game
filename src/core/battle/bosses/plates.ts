import type { Plates } from '../../../data/kings';
import { josa } from '../../korean';
import { foeAct, takeStance } from '../foes';
import { improvise, intend, type BossRule } from './rule';

/** 껍데기를 여러 겹 두른 왕. 다 깨지면 맨몸으로 버티다가 더 얇은 것을 다시 두른다 */
export const plates = (d: Plates): BossRule => ({
  begin(_b, u) {
    Object.assign(u.mem, { shell: d.hits[0]!, coat: 0 });
  },

  plan(b, _ev, u) {
    takeStance(b, u);
    if (u.form === 0) {
      improvise(b, u, d.moves);
      return;
    }
    u.mem.bare = Math.max(0, (u.mem.bare ?? 0) - 1);
    if (u.mem.bare === 0) intend(u, d.rebuild, undefined, { text: d.hint, tone: 'info' });
    else improvise(b, u, d.naked);
  },

  act(b, ev, u) {
    if (u.plan?.kind !== 'skill' || u.plan.skill !== d.rebuild) {
      foeAct(b, ev, u);
      return;
    }
    const before = u.mem.coat ?? 0;
    u.mem.coat = Math.min(before + 1, d.hits.length - 1);
    u.mem.shell = d.hits[u.mem.coat]!;
    u.form = 0;
    ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: d.rebuild, targets: [u.uid] }, { t: 'form', uid: u.uid, form: 0 }, { t: 'shell', uid: u.uid, left: u.mem.shell });
    ev.push({ t: 'log', text: `${u.name}의 껍데기가 다시 생겼다${u.mem.coat > before ? '. 전보다 얇다.' : ''}`, tone: 'bad' });
  },

  after(_b, ev, u) {
    if (u.hp <= 0 || u.form !== 0 || u.mem.shell) return;
    u.form = 1;
    u.mem.bare = d.bare;
    ev.push({ t: 'form', uid: u.uid, form: 1 }, { t: 'log', text: `${josa(u.name, '이', '가')} 맨몸이 되었다. 지금 몰아친다!`, tone: 'gold' });
  },
});
