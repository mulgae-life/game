import type { Shuffle } from '../../../data/kings';
import { josa } from '../../korean';
import { pick } from '../../rng';
import type { Battle, BattleEvent, Unit } from '../../types';
import { itch, lose, mend } from '../damage';
import { foeAct, foeSkill, takeStance, wither } from '../foes';
import { clearStatus, has, setStatus, summon } from '../state';
import { casts, improvise, intend, type BossRule } from './rule';

/** 크게 다칠 때마다 땅속에 숨고 똑같은 잎을 내는 왕. 잎 하나만 진짜라 떨고 있다. 진짜를 건드리면 끌려 나오고, 가짜를 건드리면 옻이 오른다 */
export const shuffle = (d: Shuffle): BossRule => {
  const leaves = (b: Battle): Unit[] => b.units.filter((x) => x.mob === d.leaf && !x.gone);
  /** 땅 위로 나온다. 돋았던 잎은 모두 진다 */
  const emerge = (b: Battle, ev: BattleEvent[], u: Unit): void => {
    for (const x of leaves(b)) if (x.hp > 0) wither(ev, x);
    clearStatus(b, ev, u, 'under');
    u.form = 0;
    u.mem.mark = u.hp;
    ev.push({ t: 'form', uid: u.uid, form: 0 });
  };
  return {
    begin(_b, u) {
      u.mem.mark = u.hp;
    },

    plan(b, _ev, u) {
      takeStance(b, u);
      if (u.form === 0) {
        if (u.mem.sinks) intend(u, d.dig, undefined, { text: d.hint, tone: 'info' });
        else improvise(b, u, d.moves);
        return;
      }
      improvise(b, u, d.below);
      // 숨은 동안에는 다가가 때리지 않는다
      if (u.plan?.kind === 'attack') u.plan = { kind: 'idle' };
      u.stance = 'normal';
      u.tell = u.plan?.kind === 'skill' ? { text: '땅이 꿈틀거린다', tone: 'warn' } : { text: '숨을 죽인다', tone: 'info' };
      for (const x of leaves(b)) {
        x.stance = x.mem.real ? 'guard' : 'normal';
        x.tell = x.mem.real ? { text: '떨고 있다', tone: 'warn' } : { text: '살랑거린다', tone: 'info' };
      }
    },

    act(b, ev, u) {
      if (casts(u, d.dig)) {
        delete u.mem.sinks;
        u.form = 1;
        ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: d.dig, targets: [u.uid] }, { t: 'form', uid: u.uid, form: 1 });
        setStatus(ev, u, 'under', d.turns);
        summon(b, ev, Array.from({ length: d.leaves }, () => d.leaf), true);
        const real = pick(b.rng, leaves(b).filter((x) => x.hp > 0));
        real.stance = 'guard';
        real.mem.real = 1;
        ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 땅속으로 숨고, 똑같은 잎이 돋았다. 떨고 있는 것이 진짜다!`, tone: 'bad' });
        return;
      }
      if (u.form === 0) foeAct(b, ev, u);
      else if (u.plan?.kind === 'skill') {
        ev.push({ t: 'act', uid: u.uid });
        foeSkill(b, ev, u, u.plan.skill, u.plan.target);
      }
    },

    prize: (u, bait) => (bait.mem.real ? u.maxHp * d.pull : 0),

    after(b, ev, u, actor) {
      if (u.hp <= 0) return;
      if (u.form === 0) {
        if ((u.mem.mark ?? u.hp) - u.hp >= u.maxHp * d.each) u.mem.sinks = 1;
        return;
      }
      if (!has(u, 'under')) {
        // 땅을 흔들면 잎을 가릴 것도 없이 튀어나온다
        if (actor.uid === u.uid) ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 슬그머니 땅 위로 나왔다`, tone: 'plain' });
        emerge(b, ev, u);
        return;
      }
      const touched = leaves(b).filter((x) => x.hp < x.maxHp && !x.mem.spent);
      for (const x of touched) {
        x.mem.spent = 1;
        if (x.mem.real) continue;
        if (x.hp > 0) {
          ev.push({ t: 'mobskill', uid: x.uid, skill: d.puff, targets: actor.side === 'ally' ? [actor.uid] : [] });
          wither(ev, x);
        }
        if (actor.side === 'ally') itch(ev, actor);
      }
      if (!touched.some((x) => x.mem.real)) return;
      emerge(b, ev, u);
      ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 머리채를 잡혀 끌려 나왔다!`, tone: 'gold' });
      Object.assign(u, { plan: { kind: 'idle' }, tell: null });
      setStatus(ev, u, 'broken', 1);
      lose(b, ev, u, u.maxHp * d.pull);
      u.mem.mark = u.hp;
    },

    end(_b, ev, u) {
      if (u.form === 1) mend(ev, u, u.maxHp * d.heals, { by: u.uid });
    },
  };
};
