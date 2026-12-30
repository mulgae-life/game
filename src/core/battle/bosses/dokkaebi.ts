import { MOB_SKILLS } from '../../../data/skills';
import { int, weighted } from '../../rng';
import type { MobId, MobSkillId, StanceId } from '../../types';
import { rouse } from '../damage';
import { foeAct, foeTarget, lost, reaim, takeStance, unleash, windUp } from '../foes';
import { ratio, setStatus, spend, summon } from '../state';
import { brew, casts, intend, smite, tick, type BossRule } from './rule';

const FIRES: MobId[] = ['dokbul', 'dokbul'];

/** 대장의 몸이 쏠린 쪽과 그때 이기는 자세 */
export const LEANS: { text: string; beat: StanceId }[] = [
  { text: '앞으로 쏠렸다', beat: 'first' },
  { text: '버티고 섰다', beat: 'assault' },
  { text: '몸을 뒤로 뺐다', beat: 'guard' },
];

/** 반달 장사. 샅바를 잡고 한 사람과 씨름한다. 몸이 쏠린 쪽을 읽고 맞는 자세를 고르면 넘어간다 */
export const dokkaebi: BossRule = {
  plan(b, _ev, u) {
    takeStance(b, u);
    if (u.charging) {
      u.mem.lean = int(b.rng, 0, 2);
      const target = reaim(b, u, 'any');
      intend(u, 'wrestle', target, { text: LEANS[u.mem.lean]!.text, tone: 'warn', target });
      return;
    }
    delete u.mem.lean;
    if (ratio(u) <= 0.5 && !u.spent.includes('fires')) {
      intend(u, 'calldokbul', undefined, { text: '불을 부른다', tone: 'info' });
      return;
    }
    if (tick(u) >= 3) {
      u.mem.clock = 0;
      brew(u, 'wrestle', foeTarget(b, u, 'any')?.uid, '샅바를 잡으러 온다');
      return;
    }
    const skill = weighted<MobSkillId>(b.rng, { club: 5, gold: 3 });
    intend(u, skill, undefined, skill === 'gold' ? { text: MOB_SKILLS.gold.name, tone: 'warn' } : null);
  },

  brings: (u) => (casts(u, 'calldokbul') ? FIRES : []),

  act(b, ev, u) {
    const plan = u.plan;
    if (plan?.kind === 'charge') {
      ev.push({ t: 'act', uid: u.uid });
      windUp(ev, u, 'wrestle', '반달 장사가 샅바를 움켜쥔다. 몸이 쏠리는 쪽을 봐야 한다!', plan.target);
      return;
    }
    if (casts(u, 'calldokbul')) {
      spend(u, 'fires');
      ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: 'calldokbul', targets: [] });
      summon(b, ev, FIRES);
      return;
    }
    if (plan?.kind !== 'skill' || plan.skill !== 'wrestle') {
      foeAct(b, ev, u);
      if (plan?.kind === 'skill' && plan.skill === 'gold') b.coins += int(b.rng, 20, 40);
      return;
    }
    ev.push({ t: 'act', uid: u.uid });
    const to = foeTarget(b, u, 'any', plan.target);
    if (!to) return lost(b, ev, u);
    unleash(b, ev, u);
    const won = to.stance === LEANS[u.mem.lean ?? 1]!.beat;
    ev.push({ t: 'mobskill', uid: u.uid, skill: 'wrestle', targets: [to.uid], note: won ? 'win' : 'lose' });
    if (won) {
      ev.push({ t: 'log', text: `${to.name}, 되치기! 반달 장사가 엉덩방아를 찧었다`, tone: 'gold' });
      rouse(b, 10);
      setStatus(ev, u, 'stun', 1);
      setStatus(ev, u, 'broken', 1);
      return;
    }
    const dealt = smite(b, ev, u, to, 'wrestle', { sure: true });
    if (dealt > 0 && to.hp > 0) setStatus(ev, to, 'stun', 0);
  },
};
