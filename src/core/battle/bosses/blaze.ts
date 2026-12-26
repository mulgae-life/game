import type { Blaze } from '../../../data/kings';
import { SKILLS } from '../../../data/skills';
import { josa } from '../../korean';
import type { BattleEvent, Command, Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { casts, gauge, getsUp, improvise, intend, lieDown, slump, type BossRule } from './rule';

/** 이 일이 끄는 불길의 칸. 얼음 기술과, 쉬면서 끼얹는 흙이 있다. 한 턴에 꺼지는 칸에는 끝이 있다 */
export const quenches = (d: Blaze, u: Unit, cmd: Command | null): number =>
  Math.min(d.most - (u.mem.doused ?? 0), cmd?.kind === 'rest' ? d.dirt : cmd?.kind === 'skill' && SKILLS[cmd.skill].blow?.elem === 'ice' ? d.ice : 0);
/** 불길을 이만큼 끄고 남는 칸 */
export function quell(u: Unit, cool: number): number {
  u.mem.doused = (u.mem.doused ?? 0) + cool;
  return Math.max(0, (u.mem.gauge ?? 0) - cool);
}

/** 턴마다 불길이 커지는 왕. 커지면 가까이서 친 사람에게 불이 옮고, 다 커지면 모두를 덮친다. 다 끄면 식어서 늘어졌다가, 큰 불로 다시 일어난다 */
export const blaze = (d: Blaze): BossRule => {
  /** 불길을 이만큼으로 바꾼다. 커지면 모습도 바뀐다 */
  const burn = (ev: BattleEvent[], u: Unit, heat: number): void => {
    gauge(ev, u, Math.max(0, Math.min(d.bursts, heat)));
    u.mem.ablaze = u.mem.gauge! >= d.sears ? 1 : 0;
    const form = u.mem.ablaze;
    if (u.form === form) return;
    u.form = form;
    ev.push({ t: 'form', uid: u.uid, form });
  };
  return {
    begin(_b, u) {
      // 처음에는 한 칸 약한 불로 시작해, 끄는 법을 알아챌 틈을 준다
      u.mem.gauge = d.rests - 1;
    },

    plan(b, ev, u) {
      u.mem.doused = 0;
      if (u.form === 2) {
        lieDown(u, d.down);
        return;
      }
      burn(ev, u, u.mem.gauge! + 1);
      if (u.mem.gauge! >= d.bursts) {
        u.stance = 'normal';
        intend(u, d.inferno, undefined, { text: d.hint, tone: 'warn' });
        return;
      }
      takeStance(b, u);
      improvise(b, u, d.moves);
    },

    act(b, ev, u) {
      const bursts = casts(u, d.inferno);
      foeAct(b, ev, u);
      if (!bursts || u.hp <= 0) return;
      u.plan = { kind: 'idle' };
      burn(ev, u, d.rests);
    },

    after(_b, ev, u, actor, cmd) {
      const cool = actor.side === 'ally' && u.hp > 0 && u.form !== 2 ? quenches(d, u, cmd) : 0;
      if (cool === 0) return;
      // 쉬었다는 말과 따로 적으면 한 사람이 두 줄을 쓴다
      const line = cmd!.kind === 'rest' ? ev.findLast((e) => e.t === 'log') : undefined;
      if (line) Object.assign(line, { text: `${actor.name}, 숨을 고르며 흙을 끼얹었다`, tone: 'good' });
      burn(ev, u, quell(u, cool));
      if (u.mem.gauge! <= 0) {
        u.mem.ablaze = 0;
        slump(ev, u, 2, d.ash, `${josa(u.name, '이', '가')} 불이 꺼져 축 늘어졌다!`, true);
      } else if (casts(u, d.inferno) && u.mem.gauge! <= d.bursts - d.most) {
        Object.assign(u, { plan: { kind: 'attack' }, tell: null });
        ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 큰 불을 일으키지 못하고 캑캑거린다`, tone: 'good' });
      }
    },

    end(_b, ev, u) {
      if (u.form === 2 && getsUp(ev, u, `${josa(u.name, '이', '가')} 다시 불을 피워 올렸다`)) burn(ev, u, d.bursts);
    },
  };
};
