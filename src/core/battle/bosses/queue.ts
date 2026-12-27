import type { Queue } from '../../../data/kings';
import { MOB_SKILLS } from '../../../data/skills';
import { josa } from '../../korean';
import type { BattleEvent } from '../../types';
import { hurt } from '../damage';
import { foeAct, lost, takeStance } from '../foes';
import { has, placed } from '../state';
import { casts, getsUp, improvise, lieDown, slump, type BossRule } from './rule';

/** 줄을 세워 맨 먼저 움직인 사람과 맨 나중에 움직인 사람을 번갈아 들이받는 왕. 숨거나 무적인 사람이 그 자리에 서 있으면 뿔이 박힌다 */
export const queue = (d: Queue): BossRule => ({
  begin(_b, u) {
    // 첫 턴에는 맨 앞을 받는다
    u.mem.back = 1;
  },

  plan(b, _ev, u) {
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    takeStance(b, u);
    improvise(b, u, d.moves);
    if (!casts(u, d.charge)) return;
    u.mem.back = u.mem.back === 1 ? 0 : 1;
    u.tell = { text: d.says[u.mem.back]!, tone: 'warn' };
  },

  act(b, ev, u) {
    if (!casts(u, d.charge)) {
      foeAct(b, ev, u);
      return;
    }
    ev.push({ t: 'act', uid: u.uid });
    const to = placed(b, u);
    if (!to) {
      lost(ev, u);
      return;
    }
    const hit: Extract<BattleEvent, { t: 'mobskill' }> = { t: 'mobskill', uid: u.uid, skill: d.charge, targets: [to.uid] };
    ev.push(hit);
    if (!has(to, 'hide') && !has(to, 'vajra')) {
      hurt(b, ev, u, to, u.atk * MOB_SKILLS[d.charge].power, { kind: 'skill' });
      return;
    }
    hit.note = 'stuck';
    slump(ev, u, 0, d.stuck, `${to.name}, ${has(to, 'hide') ? '그 자리에 없었다' : '꿈쩍도 하지 않는다'}! ${u.name}의 뿔이 돌탑에 박혔다`, true);
  },

  end(_b, ev, u) {
    if (u.mem.down) getsUp(ev, u, `${josa(u.name, '이', '가')} 뿔을 뽑고 줄을 다시 세운다`);
  },
});
