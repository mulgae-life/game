import type { Regrow } from '../../../data/kings';
import { josa } from '../../korean';
import type { Battle, MobId, Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { MAX_FOES, living, summon } from '../state';
import { casts, improvise, intend, tick, type BossRule } from './rule';

const seedOf = (mob: MobId): string => `seed:${mob}`;

/** 쓰러진 것을 몇 턴마다 다시 돋게 하는 왕. 불에 타서 쓰러진 것은 돋지 않는다. 곁에 선 것만큼 아무는 몫은 몹의 자료(feeds)에 있다 */
export const regrow = (d: Regrow): BossRule => {
  const kinds = [...new Set(d.escort)];
  /** 다시 돋을 것 */
  const due = (u: Unit): MobId[] => kinds.flatMap((mob) => Array.from({ length: u.mem[seedOf(mob)] ?? 0 }, () => mob));
  const room = (b: Battle): number => MAX_FOES - living(b, 'enemy').length;
  return {
    plan(b, _ev, u) {
      takeStance(b, u);
      if (tick(u) % d.every === 0 && due(u).length > 0 && room(b) > 0 && (u.mem.called ?? 0) < d.calls) intend(u, d.sow, undefined, { text: d.hint, tone: 'info' });
      else improvise(b, u, d.moves);
    },

    brings: (u) => (casts(u, d.sow) ? due(u) : []),

    act(b, ev, u) {
      const out = casts(u, d.sow) ? due(u).slice(0, room(b)) : [];
      if (out.length === 0) {
        // 그새 자리가 찼으면 심지 않고 그냥 때린다
        if (casts(u, d.sow)) u.plan = { kind: 'attack' };
        foeAct(b, ev, u);
        return;
      }
      ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: d.sow, targets: [] });
      summon(b, ev, out, true, d.frail);
      for (const mob of out) u.mem[seedOf(mob)]! -= 1;
      u.mem.called = (u.mem.called ?? 0) + 1;
      if (u.mem.called === d.calls) ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${d.spent}`, tone: 'good' });
    },

    after(b, _ev, u) {
      for (const x of b.units) {
        // 갈라진 반쪽은 처음 쓰러졌을 때 이미 세었다
        if (x.hp > 0 || x.gone || !x.mob || !kinds.includes(x.mob) || x.mem.half || x.mem.counted) continue;
        x.mem.counted = 1;
        if (x.mem.scorched !== b.round) u.mem[seedOf(x.mob)] = (u.mem[seedOf(x.mob)] ?? 0) + 1;
      }
    },
  };
};
