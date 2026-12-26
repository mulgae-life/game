import { weighted } from '../../rng';
import type { MobId, MobSkillId, Unit } from '../../types';
import { again, foeAct, takeStance, windUp } from '../foes';
import { clearStatus, living, ratio, spend, summon, BAD } from '../state';
import { brew, casts, intend, type BossRule } from './rule';

const CUBS: MobId[] = ['fox', 'firefox'];

/** 본모습은 여우불을 모으거나 터뜨리는 턴이 아니면 두 번 움직인다 */
const twofold = (u: Unit): number[] => (u.form === 1 && u.plan?.kind !== 'charge' && !(u.plan?.kind === 'skill' && u.plan.skill === 'foxstorm') ? [0.8] : []);

/** 구미호. 홀리고 여우를 부르다가, 본모습이 되면 두 번 움직이고 여우불을 모은다 */
export const gumiho: BossRule = {
  plan(b, _ev, u) {
    takeStance(b, u);
    if (u.charging) {
      intend(u, u.charging.skill, undefined, { text: '여우불 난무', tone: 'warn' });
      return;
    }
    if (u.form === 1) {
      if (b.round % 4 === 0) brew(u, 'foxstorm', undefined, '꼬리에 불이 맺힌다');
      else intend(u, weighted<MobSkillId>(b.rng, { scratch: 3, sweep: 4, liver: 3, charm: 1 }));
      return;
    }
    if (b.round % 5 === 3 && living(b, 'enemy').length === 1) {
      intend(u, 'callfox', undefined, { text: '여우를 부른다', tone: 'info' });
      return;
    }
    const skill = weighted<MobSkillId>(b.rng, { scratch: 5, charm: b.round % 2 === 0 ? 3 : 0, wisp: 3 });
    intend(u, skill, undefined, skill === 'charm' ? { text: '홀리려 한다', tone: 'info' } : null);
  },

  brings: (u) => (casts(u, 'callfox') ? CUBS : []),

  act(b, ev, u) {
    const plan = u.plan;
    if (plan?.kind === 'charge') {
      ev.push({ t: 'act', uid: u.uid });
      windUp(ev, u, plan.skill, '구미호의 꼬리마다 푸른 불이 맺힌다. 다음 턴이 위험하다!');
      return;
    }
    if (casts(u, 'callfox')) {
      ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: 'callfox', targets: [] });
      summon(b, ev, CUBS);
      return;
    }
    foeAct(b, ev, u);
    again(b, ev, u, twofold(u));
  },

  again: twofold,

  after(b, ev, u) {
    if (u.hp <= 0 || ratio(u) > 0.55 || !spend(u, 'beast')) return;
    u.form = 1;
    u.charging = null;
    u.plan = { kind: 'idle' };
    u.tell = null;
    u.atk = Math.round(u.atk * 1.15);
    for (const s of BAD) clearStatus(b, ev, u, s);
    ev.push({ t: 'form', uid: u.uid, form: 1 }, { t: 'log', text: '구미호가 본모습을 드러냈다! 아홉 꼬리가 펼쳐진다', tone: 'bad' });
  },
};
