import type { Boast } from '../../../data/kings';
import { MOB_SKILLS } from '../../../data/skills';
import { josa } from '../../korean';
import { chance, pick } from '../../rng';
import type { Battle, BattleEvent, Unit } from '../../types';
import { foeAct, foeTarget, shape } from '../foes';
import { living } from '../state';
import { gauge, getsUp, improvise, intend, lieDown, slump, type BossRule } from './rule';

/** 이번 턴에 무서운 척만 하는지 */
export const bluffing = (b: Battle, u: Unit): boolean => u.mem.bluff === b.round;
/** 이번 턴에 겁을 낸 사람. 수비 자세를 잡았거나 쉬었다 */
export const cowed = (b: Battle): Unit[] => living(b, 'ally').filter((x) => x.stance === 'guard' || x.mem.cowed === b.round);

/** 정말 덮치는 턴과 무서운 척만 하는 턴이 섞이는 왕. 척하는 턴에 겁을 낸 사람이 있으면 그만큼 빳빳해지고, 아무도 속지 않으면 풀이 죽는다. 빳빳할수록 아프게 때리고, 풀이 다 죽으면 구겨진다 */
export const boast = (d: Boast): BossRule => {
  const starch = (u: Unit, n: number): void => void Object.assign(u.mem, { louder: 1 + d.firmer * n });
  /** 빳빳함이 바뀐다. 하나도 남지 않으면 구겨진다 */
  const change = (ev: BattleEvent[], u: Unit, by: number): void => {
    const now = Math.max(0, Math.min(d.most, u.mem.gauge! + by));
    gauge(ev, u, now);
    starch(u, now);
    if (now === 0) slump(ev, u, 2, d.flat, `${josa(u.name, '이', '가')} 풀이 다 죽어 구겨졌다!`, true);
  };
  /** 척만 할지 고른다. 같은 것이 세 번 이어지지는 않는다. feint는 이어진 수이고, 척이면 0보다 크다 */
  const feints = (b: Battle, u: Unit): boolean => {
    const { feint = 0 } = u.mem;
    const sham = feint >= 2 ? false : feint <= -2 ? true : chance(b.rng, 0.5);
    u.mem.feint = sham ? Math.max(1, feint + 1) : Math.min(-1, feint - 1);
    return sham;
  };
  return {
    begin(_b, u) {
      u.mem.gauge = d.rests;
    },

    plan(b, ev, u) {
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      // 산군이 둔갑한 것은 다른 칸에서 시작하므로 턴마다 맞춘다
      starch(u, u.mem.gauge!);
      const sham = feints(b, u);
      u.stance = 'normal';
      shape(ev, u, sham ? 1 : 0);
      // 척하는 턴에도 똑같이 누군가를 노려본다. 말과 몸짓으로만 가려낼 수 있다
      improvise(b, u, d.moves);
      const skill = u.plan?.kind === 'skill' ? u.plan.skill : d.pounce;
      const target = MOB_SKILLS[skill].reach === 'all' ? undefined : foeTarget(b, u, 'any')?.uid;
      intend(u, skill, target, { text: pick(b.rng, sham ? d.bluffs : d.real), tone: 'warn', target });
      if (!sham) return;
      u.plan = { kind: 'idle' };
      Object.assign(u.mem, { bluff: b.round, soft: d.open });
    },

    act: foeAct,

    after(b, ev, u, actor, cmd) {
      if (cmd?.kind === 'rest') actor.mem.cowed = b.round;
      if (u.hp <= 0 || u.mem.down || u.mem.scorched !== b.round || u.mem.charred === b.round) return;
      u.mem.charred = b.round;
      ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 불에 그슬려 오그라든다`, tone: 'good' });
      change(ev, u, -d.chars);
    },

    dusk(b, ev, u) {
      if (u.mem.down || !bluffing(b, u)) return;
      const scared = cowed(b).length;
      ev.push({ t: 'log', text: scared > 0 ? `${scared}명이 수비하거나 쉬었다. ${josa(u.name, '이', '가')} ${u.mem.gauge! < d.most ? '빳빳해진다' : '으스댄다'}.` : `아무도 겁내지 않는다. ${josa(u.name, '이', '가')} 풀이 죽는다.`, tone: scared > 0 ? 'bad' : 'good' });
      change(ev, u, scared > 0 ? scared : -d.droops);
    },

    end(_b, ev, u) {
      delete u.mem.soft;
      if (!u.mem.down || !getsUp(ev, u, `${josa(u.name, '이', '가')} 다시 펴져 어흥 하고 운다`)) return;
      gauge(ev, u, d.rests);
    },
  };
};
