import type { Duel } from '../../../data/kings';
import { josa } from '../../korean';
import { hurt } from '../damage';
import { foeAct, takeStance } from '../foes';
import { canAct } from '../state';
import { gauge, getsUp, improvise, lieDown, slump, type BossRule } from './rule';

/** 지난 턴과 같은 수를 읽고 되받아치는 왕. 흘려 내는 것은 피해를 셈하는 곳(hurt)이 한다. 새 수로만 맞은 턴마다 칼끝이 흔들리고, 다 흔들리면 무릎을 꿇는다 */
export const duel = (d: Duel): BossRule => ({
  begin(_b, u) {
    Object.assign(u.mem, { reads: 1, gauge: 0 });
  },

  plan(b, _ev, u) {
    Object.assign(u.mem, { struck: 0, caught: 0 });
    if (u.form === 1) {
      lieDown(u, d.down);
      return;
    }
    takeStance(b, u);
    improvise(b, u, d.moves);
  },

  act: foeAct,

  after(b, ev, u, actor) {
    if (u.hp <= 0 || !u.mem.parried) return;
    delete u.mem.parried;
    u.mem.caught = 1;
    const mine = actor.side === 'ally';
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${mine ? `${actor.name}의 수를` : '되받아치는 수를'} 읽고 흘려 냈다!`, tone: 'bad' });
    if (!mine || actor.hp <= 0 || !canAct(u)) return;
    ev.push({ t: 'melee', uid: u.uid, target: actor.uid, counter: true });
    hurt(b, ev, u, actor, u.atk * d.riposte, { kind: 'hit' });
  },

  end(_b, ev, u) {
    if (u.form === 1) {
      if (getsUp(ev, u, `${josa(u.name, '이', '가')} 칼을 짚고 일어섰다`)) gauge(ev, u, 0);
      return;
    }
    if (u.mem.caught) gauge(ev, u, 0);
    else if ((u.mem.struck ?? 0) > 0) gauge(ev, u, (u.mem.gauge ?? 0) + 1);
    if ((u.mem.gauge ?? 0) < d.sways) return;
    slump(ev, u, 1, d.kneels, `${josa(u.name, '이', '가')} 끝내 읽지 못하고 무릎을 꿇었다!`);
  },
});
