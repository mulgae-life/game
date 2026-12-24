import { shuffle, weighted } from '../../rng';
import type { Battle, BattleEvent, Command, MobSkillId, Unit } from '../../types';
import { fall } from '../damage';
import { foeAct, takeStance } from '../foes';
import { has, living, ratio } from '../state';
import { intend, type BossRule } from './rule';

export const NAMED_MAX = 3;

/** 이번 턴에 이름이 불렸는지 */
export const called = (b: Battle, u: Unit): boolean => u.mem.called === b.round;

/** 대답한 것이 되는 행동인지. 숨거나 기다리거나 물건을 쓰면 대답하지 않은 것이다 */
function answered(u: Unit, cmd: Command): boolean {
  if (has(u, 'hide') || has(u, 'vajra')) return false;
  if (cmd.kind === 'attack') return u.stance !== 'counter';
  return cmd.kind === 'skill' || cmd.kind === 'combo';
}

/** 명부에 한 획을 긋는다 */
function write(b: Battle, ev: BattleEvent[], boss: Unit, u: Unit): void {
  const count = (u.mem.named ?? 0) + 1;
  u.mem.named = count;
  if (u.uid === 'me') boss.mem.mine = 1;
  ev.push({ t: 'named', uid: u.uid, count });
  if (count < NAMED_MAX) {
    ev.push({ t: 'log', text: `${u.name}, 대답하고 말았다. 명부에 ${count}획이 그어진다`, tone: 'bad' });
    return;
  }
  u.mem.named = 0;
  ev.push({ t: 'log', text: `${u.name}, 이름이 다 적혔다. 저승길로 끌려간다`, tone: 'bad' });
  fall(b, ev, u);
}

/** 저승사자. 턴마다 이름을 부른다. 불린 사람이 움직이면 명부에 한 획이 그어지고 세 획이면 끌려간다 */
export const reaper: BossRule = {
  plan(b, _ev, u) {
    takeStance(b, u);
    const names = ratio(u) <= 0.4 ? 2 : 1;
    // 같은 사람을 거듭 부르지 않게 한다
    const fresh = living(b, 'ally').filter((x) => x.mem.called !== b.round - 1);
    const pool = shuffle(b.rng, fresh.length > 0 ? fresh : living(b, 'ally')).slice(0, names);
    for (const x of pool) x.mem.called = b.round;
    const skill = weighted<MobSkillId>(b.rng, { rope: 5, deathwind: 3 });
    intend(u, skill, undefined, pool.length > 0 ? { text: `"${pool.map((x) => x.name).join(', ')}"`, tone: 'warn', target: pool[0]!.uid } : null);
  },

  act: foeAct,

  after(b, ev, u, actor, cmd) {
    if (u.hp <= 0 || !cmd || actor.side !== 'ally' || actor.hp <= 0) return;
    const movers = cmd.kind === 'combo' ? [actor, ...living(b, 'ally').filter((x) => x.uid === cmd.mate)] : [actor];
    for (const x of movers) if (called(b, x) && answered(x, cmd)) write(b, ev, u, x);
  },
};
