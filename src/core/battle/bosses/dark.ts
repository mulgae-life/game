import type { Dark } from '../../../data/kings';
import { josa } from '../../korean';
import type { BattleEvent, Tone, Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { setStatus } from '../state';
import { casts, improvise, intend, tick, type BossRule } from './rule';

/** 다시 밝아진다 */
function clear(ev: BattleEvent[], u: Unit, text: string, tone: Tone): void {
  u.form = 0;
  delete u.mem.gloom;
  ev.push({ t: 'form', uid: u.uid, form: 0 }, { t: 'log', text, tone });
}

/** 어둡게 덮어 자세와 하려는 일을 감추는 왕. 어두운 동안 불을 맞으면 밝아져 비틀거린다 */
export const dark = (d: Dark): BossRule => ({
  plan(b, ev, u) {
    if (u.form === 1) {
      u.mem.left = (u.mem.left ?? 0) - 1;
      if (u.mem.left < 0) clear(ev, u, d.clears, 'plain');
    }
    takeStance(b, u);
    if (u.form === 1) improvise(b, u, d.night);
    else if (tick(u) % d.every === 0) intend(u, d.lid, undefined, { text: d.hint, tone: 'info' });
    else improvise(b, u, d.moves);
  },

  act(b, ev, u) {
    if (!casts(u, d.lid)) {
      foeAct(b, ev, u);
      return;
    }
    u.form = 1;
    Object.assign(u.mem, { gloom: 1, left: d.turns });
    // 덮기 전에 맞은 불은 이미 꺼졌다
    delete u.mem.scorched;
    ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: d.lid, targets: [u.uid] }, { t: 'form', uid: u.uid, form: 1 }, { t: 'log', text: d.covers, tone: 'bad' });
  },

  topples: (u, _amount, burns, wait) => u.form === 1 && burns && (u.mem.left ?? 0) >= wait,

  after(b, ev, u) {
    if (u.hp <= 0 || u.form !== 1 || u.mem.scorched !== b.round) return;
    clear(ev, u, `${josa(u.name, '이', '가')} 불빛에 눈이 부셔 비틀거린다!`, 'gold');
    Object.assign(u, { plan: { kind: 'idle' }, tell: null });
    setStatus(ev, u, 'broken', 1);
  },
});
