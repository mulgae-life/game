import type { Oracle } from '../../../data/kings';
import { MOB_SKILLS } from '../../../data/skills';
import { STATUSES } from '../../../data/status';
import { josa } from '../../korean';
import { pick } from '../../rng';
import type { Battle, BattleEvent, Unit } from '../../types';
import { lose } from '../damage';
import { foeAct, takeStance } from '../foes';
import { assails } from '../skills';
import { canAct, has, living, reachable, seatOf, seated, setStatus, unitOf } from '../state';
import { gauge, getsUp, improvise, lieDown, slump, type BossRule } from './rule';

/** 배를 드러내고 누운 모습 */
const BELLY = 1;

/** 이번 턴에 이 사람이 뽑은 점괘가 나쁜지. 쉬어야 액땜이 된다 */
export const cursed = (b: Battle, u: Unit, x: Unit): boolean => u.mem.drawn === b.round && u.mem.bad === seatOf(b, x);

/** 점을 보는 왕. 한 사람은 대길, 한 사람은 흉이다. 흉인 사람이 쉬면 왕이 흉을 하나 삼키고, 그 사람이 다음 턴에 대길을 받는다 */
export const oracle = (d: Oracle): BossRule => {
  /** 점괘를 뽑아 준다. 한 사람뿐이면 줄 것이 없다 */
  const deal = (b: Battle, ev: BattleEvent[], u: Unit): void => {
    const pool = living(b, 'ally').filter((x) => canAct(x) && !has(x, 'charm'));
    if (pool.length < 2) return;
    const owed = pool.find((x) => seatOf(b, x) === u.mem.owed);
    // 굳어서 받지 못한 대길은 풀릴 때까지 미룬다. 그동안 흉을 새로 뽑으면 그 약속이 밀려난다
    const waits = !owed && (seated(b, u.mem.owed)?.hp ?? 0) > 0;
    if (!waits) delete u.mem.owed;
    // 같은 사람이 잇달아 흉을 뽑지는 않는다
    const unlucky = waits ? [] : pool.filter((x) => x !== owed && seatOf(b, x) !== u.mem.bad);
    const bad = unlucky.length > 0 ? pick(b.rng, unlucky) : undefined;
    const good = owed ?? pick(b.rng, pool.filter((x) => x !== bad));
    Object.assign(u.mem, { bad: bad ? seatOf(b, bad) : 0, drawn: b.round });
    ev.push({ t: 'mobskill', uid: u.uid, skill: d.draws, targets: [u.uid] });
    setStatus(ev, good, 'blessed', 0);
    if (bad) setStatus(ev, bad, 'jinxed', 0);
  };
  return {
    begin(_b, u) {
      u.mem.gauge = 0;
    },

    plan(b, ev, u) {
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      takeStance(b, u);
      improvise(b, u, d.moves);
      deal(b, ev, u);
      const to = reachable(b, u, 'any').find((x) => seatOf(b, x) === u.mem.aims);
      if (!to) {
        u.tell = { text: u.mem.drawn === b.round ? d.says.fresh : d.says.plain, tone: 'info' };
        return;
      }
      // 줄을 통째로 덮치는 것으로는 한 사람을 노릴 수 없다
      u.plan = u.plan?.kind === 'skill' && MOB_SKILLS[u.plan.skill].reach !== 'front' ? { ...u.plan, target: to.uid } : { kind: 'attack', target: to.uid };
      u.tell = { text: d.says.aims, tone: 'warn', target: to.uid };
    },

    act: foeAct,

    after(b, ev, u, actor, cmd) {
      if (actor.side !== 'ally' || !cmd || !assails(cmd) || u.hp <= 0) return;
      for (const x of cmd.kind === 'combo' ? [actor, unitOf(b, cmd.mate)] : [actor]) {
        if (!has(x, 'jinxed') || x.hp <= 0) continue;
        if (has(x, 'vajra')) ev.push({ t: 'block', uid: x.uid });
        else lose(b, ev, x, x.maxHp * STATUSES.jinxed.by, 'hit', false);
      }
    },

    dusk(b, ev, u) {
      if (u.mem.down) return;
      u.mem.aims = 0;
      const bad = u.mem.drawn === b.round ? seated(b, u.mem.bad) : undefined;
      if (!bad) return;
      if (!b.went.some(({ uid, cmd }) => uid === bad.uid && cmd.kind === 'rest')) {
        // 굳거나 붙들려 쉴 수도 없던 사람은 탓하지 않는다
        if (bad.hp > 0 && canAct(bad)) u.mem.aims = seatOf(b, bad);
        return;
      }
      u.mem.owed = seatOf(b, bad);
      gauge(ev, u, u.mem.gauge! + 1);
      ev.push({ t: 'log', text: `${bad.name}, 액땜했다. ${josa(u.name, '이', '가')} 흉을 하나 삼킨다.`, tone: 'good' });
      if (u.mem.gauge! >= d.bags) slump(ev, u, BELLY, d.falls, `${josa(u.name, '이', '가')} 배가 불러 벌렁 누웠다!`, true);
    },

    end(_b, ev, u) {
      if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 끙 하고 일어나 점괘통을 들었다`)) gauge(ev, u, 0);
    },
  };
};
