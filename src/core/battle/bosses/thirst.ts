import type { Thirst } from '../../../data/kings';
import { josa } from '../../korean';
import type { Battle, Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { canAct, held, unitOf } from '../state';
import { gauge, getsUp, improvise, lieDown, slump, smite, type BossRule } from './rule';

/** 이 사람이 이번 턴에 쓴 마력 */
export const spentBy = (b: Battle, x: Unit): number => (x.mem.paidAt === b.round ? (x.mem.paid ?? 0) : 0);
/** 이번 턴에 마력을 가장 많이 써서 덮칠 사람. 같으면 나중에 움직인 사람이다 */
export const scented = (b: Battle): Unit | undefined =>
  b.line.map((uid) => unitOf(b, uid)).filter((x) => x.hp > 0 && !held(x) && spentBy(b, x) > 0).reduce<Unit | undefined>((a, x) => (a && spentBy(b, a) > spentBy(b, x) ? a : x), undefined);

/** 마력의 냄새를 맡는 왕. 턴이 끝나면 그 턴에 마력을 가장 많이 쓴 사람을 덮친다. 아무도 쓰지 않은 턴이 이어지면 냄새를 놓쳐 떠오른다 */
export const thirst = (d: Thirst): BossRule => ({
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
    u.tell = { text: d.says, tone: 'warn' };
  },

  act: foeAct,

  dusk(b, ev, u) {
    if (u.mem.down) return;
    const to = scented(b);
    // 굳어 있으면 냄새를 맡지도 덮치지도 못한다
    if (to && !canAct(u)) return;
    if (to) {
      gauge(ev, u, 0);
      ev.push({ t: 'act', uid: u.uid }, { t: 'log', text: `${josa(u.name, '이', '가')} ${to.name}에게서 물 냄새를 맡았다!`, tone: 'bad' }, { t: 'mobskill', uid: u.uid, skill: d.gulp, targets: [to.uid] });
      smite(b, ev, u, to, d.gulp);
      return;
    }
    // 마력을 쓴 사람이 쓰러졌어도 냄새는 남는다
    if (b.units.some((x) => x.side === 'ally' && spentBy(b, x) > 0)) return;
    gauge(ev, u, u.mem.gauge! + 1);
    if (u.mem.gauge! < d.dry) ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 물 냄새를 놓치고 두리번거린다`, tone: 'good' });
    else slump(ev, u, 1, d.beached, `${josa(u.name, '이', '가')} 냄새를 놓치고 모래 위로 떠올랐다!`, true);
  },

  end(_b, ev, u) {
    if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 다시 모래 속으로 잠겼다`)) gauge(ev, u, 0);
  },
});
