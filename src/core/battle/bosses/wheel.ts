import type { Wheel } from '../../../data/kings';
import { josa } from '../../korean';
import type { Unit } from '../../types';
import { foeAct, foeSkill, takeStance } from '../foes';
import { canAct, hitters } from '../state';
import { gauge, getsUp, improvise, lieDown, slump, type BossRule } from './rule';

/** 이만큼의 사람이 왕을 때리면 물레가 멈추는 칸 */
export const turned = (u: Unit, d: Wheel, hits: number): number => ((u.mem.gauge ?? 0) + hits) % d.slots.length;
/** 굴러떨어지는 칸까지 남은 칸 */
export const blankIn = (u: Unit, d: Wheel): number => d.slots.findIndex((s) => !s.skill) - (u.mem.gauge ?? 0);

/** 물레를 탄 왕. 턴이 끝날 때 나서서 왕을 때린 사람의 수만큼 물레가 돌아, 멈춘 칸의 일을 한다. 빈칸이면 굴러떨어진다 */
export const wheel = (d: Wheel): BossRule => ({
  begin(_b, u) {
    u.mem.gauge = 0;
  },

  plan(b, _ev, u) {
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    takeStance(b, u);
    improvise(b, u, d.moves);
    u.tell = { text: `빈칸까지 ${blankIn(u, d)}칸`, tone: 'info' };
  },

  act: foeAct,

  dusk(b, ev, u) {
    if (u.mem.down) return;
    const hits = hitters(b, u, true).length;
    const slot = turned(u, d, hits);
    const { name, skill } = d.slots[slot]!;
    gauge(ev, u, slot);
    ev.push({ t: 'log', text: hits > 0 ? `물레가 ${hits}칸 돌아 ${name}에 멈췄다` : `물레가 ${name}에 그대로 서 있다`, tone: 'plain' });
    if (!skill) slump(ev, u, 0, d.falls, `${josa(u.name, '이', '가')} 빈칸을 밟고 굴러떨어졌다!`, true);
    // 굳어 있으면 물레만 돌고 일은 벌어지지 않는다
    else if (canAct(u)) {
      ev.push({ t: 'act', uid: u.uid });
      foeSkill(b, ev, u, skill);
    }
  },

  end(_b, ev, u) {
    if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 물레에 다시 올라탔다`)) gauge(ev, u, 0);
  },
});
