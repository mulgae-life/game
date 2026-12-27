import type { Redlight } from '../../../data/kings';
import { josa } from '../../korean';
import { int } from '../../rng';
import type { Battle, BattleEvent, Unit } from '../../types';
import { foeAct, shape, takeStance } from '../foes';
import { canAct, has, held, hitters, living, unitOf } from '../state';
import { gauge, getsUp, improvise, lieDown, slump, smite, type BossRule } from './rule';

/** 술래가 돌아보기까지 더 움직여도 되는 사람 수. 넘어져 있거나 굳어 있으면 아무도 들키지 않아 null이다 */
export const looksIn = (u: Unit): number | null => (u.mem.down || !canAct(u) ? null : Math.max(0, (u.mem.quota ?? 0) - (u.mem.moved ?? 0)));

/** 술래가 된 왕. 정한 수만큼 우리가 움직이는 동안 등을 보이고, 그 뒤에 움직인 사람을 문다. 들키지 않고 때린 턴이 이어지면 잡힌다 */
export const redlight = (d: Redlight): BossRule => {
  /** 움직인 사람 하나를 센다. 다 세면 돌아보고, 그 뒤에 움직인 사람은 문다 */
  const count = (b: Battle, ev: BattleEvent[], u: Unit, x: Unit): void => {
    if (x.mem.went === b.round) return;
    x.mem.went = b.round;
    u.mem.moved = (u.mem.moved ?? 0) + 1;
    if (u.mem.moved === u.mem.quota) {
      shape(ev, u, 1);
      delete u.mem.soft;
      ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 휙 돌아본다!`, tone: 'bad' });
    }
    if (u.mem.moved <= u.mem.quota!) return;
    u.mem.saw = b.round;
    if (x.hp <= 0 || held(x)) return;
    ev.push({ t: 'act', uid: u.uid }, { t: 'log', text: `${x.name}, 움직이다 들켰다!`, tone: 'bad' }, { t: 'mobskill', uid: u.uid, skill: d.bite, targets: [x.uid] });
    smite(b, ev, u, x, d.bite);
  };
  return {
    begin(_b, u) {
      u.mem.gauge = 0;
    },

    plan(b, ev, u) {
      delete u.mem.soft;
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      takeStance(b, u);
      improvise(b, u, d.moves);
      const able = living(b, 'ally').filter((x) => canAct(x) && !has(x, 'charm')).length;
      Object.assign(u.mem, { quota: int(b.rng, 1, Math.max(1, Math.min(d.counts.length, able))), moved: 0, soft: d.open });
      shape(ev, u, 0);
      u.tell = { text: d.counts[u.mem.quota! - 1]!, tone: 'warn' };
    },

    act: foeAct,

    after(b, ev, u, actor, cmd) {
      if (u.hp <= 0 || looksIn(u) === null || actor.side !== 'ally' || !cmd || cmd.kind === 'rest') return;
      for (const x of cmd.kind === 'combo' ? [actor, unitOf(b, cmd.mate)] : [actor]) count(b, ev, u, x);
    },

    dusk(b, ev, u) {
      if (u.mem.down) return;
      if (u.mem.saw === b.round) {
        gauge(ev, u, 0);
        return;
      }
      if (hitters(b, u, true).length === 0) return;
      gauge(ev, u, u.mem.gauge! + 1);
      if (u.mem.gauge! < d.streak) return;
      delete u.mem.soft;
      slump(ev, u, 1, d.falls, `아무도 들키지 않았다! 술래가 잡혀 ${josa(u.name, '이', '가')} 벌렁 넘어졌다`, true);
    },

    end(_b, ev, u) {
      if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 벌떡 일어나 다시 눈을 가렸다`)) gauge(ev, u, 0);
    },
  };
};
