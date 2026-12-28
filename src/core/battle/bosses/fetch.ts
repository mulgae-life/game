import type { Fetch } from '../../../data/kings';
import { josa } from '../../korean';
import { foeAct, shape, takeStance } from '../foes';
import { has } from '../state';
import { blows, casts, gauge, getsUp, improvise, intend, lieDown, slump, type BossRule } from './rule';

/** 지쳐 뻗은 모습 */
const SPENT = 2;

/** 공을 물어 오는 왕. 먼저 던진 기술 하나를 받아 물고, 다음 턴에 돌아와 첫 공격에 크게 다친다. 받아 무는 일은 기술을 쓰는 쪽에서 벌어진다 */
export const fetch = (d: Fetch): BossRule => ({
  begin(_b, u) {
    Object.assign(u.mem, { gauge: 0, bored: 0 });
  },

  plan(b, _ev, u) {
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    takeStance(b, u);
    improvise(b, u, d.moves);
    if (u.mem.back === b.round) {
      u.tell = { text: d.back, tone: 'info' };
      return;
    }
    u.mem.waits = b.round;
    if (u.mem.bored! >= d.bored) intend(u, d.bites, undefined, { text: d.hint, tone: 'warn' });
    else u.tell = { text: d.waits, tone: 'info' };
  },

  act(b, ev, u) {
    if (casts(u, d.bites)) u.mem.nipped = b.round;
    foeAct(b, ev, u);
  },

  after(b, _ev, u, actor, cmd) {
    // 빗나가거나 되받아친 것은 첫 공격으로 치지 않는다
    const struck = blows(b, u).length > 0;
    if (struck && actor.side === 'ally' && cmd && u.mem.back === b.round) u.mem.petted = b.round;
  },

  dusk(b, ev, u) {
    if (u.mem.down) return;
    if (u.mem.ball === b.round) {
      u.mem.bored = 0;
      gauge(ev, u, u.mem.gauge! + 1);
      if (u.mem.gauge! >= d.tires) slump(ev, u, SPENT, d.falls, `${josa(u.name, '이', '가')} 실컷 물어 오고 지쳐 뻗었다!`, true);
      else u.mem.back = b.round + 1;
      return;
    }
    if (u.mem.back === b.round) {
      shape(ev, u, 0);
      return;
    }
    // 굳어서 받을 수 없던 턴은 세지 않는다
    if (u.mem.waits === b.round && !has(u, 'stun')) u.mem.bored = u.mem.nipped === b.round ? 0 : u.mem.bored! + 1;
  },

  end(_b, ev, u) {
    if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 벌떡 일어나 또 던져 달라고 한다`)) gauge(ev, u, 0);
  },
});
