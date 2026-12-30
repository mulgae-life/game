import { MOB_SKILLS } from '../../../data/skills';
import { shuffle, weighted } from '../../rng';
import type { Battle, BattleEvent, Command, MobSkillId, StatusId, Unit } from '../../types';
import { fall, rouse } from '../damage';
import { foeAct, takeStance } from '../foes';
import { has, living, ratio, setStatus } from '../state';
import { intend, type BossRule } from './rule';

export const NAMED_MAX = 3;
/** 이만큼 이어서 대답이 없으면 붓을 놓는다 */
export const HUSH_MAX = 2;
/** 한 번 조용히 넘길 때마다 일행이 얻는 기세 */
const HUSH_ROUSE = 6;

/** 이번 턴에 이름이 불렸는지 */
export const called = (b: Battle, u: Unit): boolean => u.mem.called === b.round;

/** 움직이고 나서 이 상태면 대답하지 않은 것이다 */
export const SILENT: readonly StatusId[] = ['hide', 'vajra'];

/** 대답한 것이 되는 행동인지. 숨거나 기다리거나 물건을 쓰면 대답하지 않은 것이다 */
function answered(u: Unit, cmd: Command): boolean {
  return !SILENT.some((s) => has(u, s)) && (cmd.kind === 'attack' || cmd.kind === 'skill' || cmd.kind === 'combo');
}

/** 명부에 한 획을 긋는다 */
function write(b: Battle, ev: BattleEvent[], boss: Unit, u: Unit): void {
  const count = (u.mem.named ?? 0) + 1;
  u.mem.named = count;
  boss.mem.heard = b.round;
  if (u.uid === 'me') boss.mem.mine = 1;
  ev.push({ t: 'named', uid: u.uid, count });
  if (count < NAMED_MAX) {
    ev.push({ t: 'log', text: `${u.name}, 대답하고 말았다. 명부에 ${count}획이 그어진다.`, tone: 'bad' });
    return;
  }
  u.mem.named = 0;
  ev.push({ t: 'log', text: `${u.name}, 이름이 다 적혔다. 저승길로 끌려간다.`, tone: 'bad' });
  fall(b, ev, u);
}

/** 저승 까마귀. 턴마다 이름을 부른다. 불린 사람이 움직이면 명부에 한 획이 그어지고 세 획이면 끌려간다. 두 번 이어서 조용하면 붓을 놓는다 */
export const reaper: BossRule = {
  plan(b, _ev, u) {
    takeStance(b, u);
    // 붓을 놓은 동안에는 아무것도 하지 않는다. 두 번 참은 값이다
    if (has(u, 'broken')) {
      Object.assign(u, { plan: { kind: 'idle' }, tell: { text: '붓을 놓았다', tone: 'info' } });
      return;
    }
    const skill = weighted<MobSkillId>(b.rng, { rope: 5, deathwind: 3 });
    const names = ratio(u) <= 0.4 ? 2 : 1;
    // 같은 사람을 거듭 부르지 않는다. 혼자 남았으면 한 턴 걸러 부른다
    const pool = shuffle(b.rng, living(b, 'ally').filter((x) => x.mem.called !== b.round - 1)).slice(0, names);
    for (const x of pool) x.mem.called = b.round;
    intend(u, skill, undefined, pool.length > 0 ? { text: `"${pool.map((x) => x.name).join(', ')}" ${MOB_SKILLS[skill].name}`, tone: 'warn' } : { text: MOB_SKILLS[skill].name, tone: 'warn' });
  },

  act: foeAct,

  after(b, ev, u, actor, cmd) {
    if (u.hp <= 0 || !cmd || actor.side !== 'ally' || actor.hp <= 0) return;
    const movers = cmd.kind === 'combo' ? [actor, ...living(b, 'ally').filter((x) => x.uid === cmd.mate)] : [actor];
    for (const x of movers) if (called(b, x) && answered(x, cmd)) write(b, ev, u, x);
  },

  /** 불린 사람이 모두 대답하지 않고 턴이 끝났는지 본다 */
  end(b, ev, u) {
    if (!b.units.some((x) => x.side === 'ally' && called(b, x))) return;
    if (u.mem.heard === b.round) {
      u.mem.hush = 0;
      return;
    }
    u.mem.hush = (u.mem.hush ?? 0) + 1;
    rouse(b, HUSH_ROUSE);
    if (u.mem.hush < HUSH_MAX) {
      ev.push({ t: 'log', text: '대답이 없다. 저승 까마귀가 명부를 뒤적인다.', tone: 'good' });
      return;
    }
    u.mem.hush = 0;
    ev.push({ t: 'say', uid: u.uid, text: '……부재중이시군요.' }, { t: 'log', text: '저승 까마귀가 붓을 놓았다. 이번 턴에는 아무도 부르지 않는다!', tone: 'gold' });
    // 턴이 끝난 뒤에 거는 것이라 0이면 다음 한 턴 동안 이어진다
    setStatus(ev, u, 'broken', 0);
  },
};
