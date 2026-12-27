import type { Bout } from '../../../data/kings';
import { MOB_SKILLS } from '../../../data/skills';
import { josa } from '../../korean';
import type { Battle, Unit } from '../../types';
import { plainDamage } from '../damage';
import { foeAct, takeStance } from '../foes';
import { canAct, living, seated } from '../state';
import { gauge, getsUp, improvise, lieDown, slump, smite, type BossRule } from './rule';

/** 끼어든 사람이 되갚음을 당해 입을 피해 */
export const flowOf = (b: Battle, u: Unit, d: Bout, to: Unit): number => plainDamage(b, u, to, u.atk * MOB_SKILLS[d.flow].power, { kind: 'skill' });

/** 한 턴에 한 사람하고만 겨루는 왕. 맞수를 가리고 끼어든 것을 흘려 내는 일은 피해를 셈하는 곳(spurns, honorOf)이 한다. 한 사람하고만 겨룬 턴이 다 쌓이면 절하고 물러난다 */
export const bout = (d: Bout): BossRule => ({
  begin(_b, u) {
    u.mem.gauge = 0;
  },

  plan(b, _ev, u) {
    u.mem.cut = 0;
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    takeStance(b, u);
    improvise(b, u, d.moves);
    const past = living(b, 'ally').length > 1 ? seated(b, u.mem.past) : undefined;
    u.tell = { text: past && past.hp > 0 ? `${past.name} 말고 한 분` : '한 분만 나오십시오', tone: 'info' };
  },

  act: foeAct,

  after(b, ev, u, actor) {
    if (u.hp <= 0 || !u.mem.parried) return;
    delete u.mem.parried;
    const mine = actor.side === 'ally';
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${mine ? `끼어든 ${actor.name}의 공격을` : '되받아치는 공격을'} 소매로 흘려 냈다`, tone: 'bad' });
    if (!mine) return;
    u.mem.cut = 1;
    if (actor.hp <= 0) return;
    ev.push({ t: 'mobskill', uid: u.uid, skill: d.flow, targets: [actor.uid] });
    smite(b, ev, u, actor, d.flow);
  },

  dusk(_b, ev, u) {
    if (u.mem.down) return;
    const { rival = 0, cut } = u.mem;
    u.mem.past = rival;
    delete u.mem.rival;
    // 굳어 있던 턴은 판으로 치지 않는다
    if (!canAct(u)) return;
    if (cut) gauge(ev, u, 0);
    else if (rival) gauge(ev, u, u.mem.gauge! + 1);
    if (u.mem.gauge! < d.bouts) return;
    delete u.mem.past;
    slump(ev, u, 0, d.bows, `${josa(u.name, '이', '가')} 좋은 판이었다며 깊이 절한다!`, true);
  },

  end(_b, ev, u) {
    if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 허리를 펴고 다시 자세를 잡았다`)) gauge(ev, u, 0);
  },
});
