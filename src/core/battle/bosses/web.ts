import type { Web } from '../../../data/kings';
import { josa } from '../../korean';
import type { Battle, Unit } from '../../types';
import { lose } from '../damage';
import { foeAct, foeTarget, reaim, takeStance, windUp, wither } from '../foes';
import { MAX_FOES, around, clearStatus, has, living, setStatus, summon } from '../state';
import { brew, improvise, intend, pounce, tick, type BossRule } from './rule';

const caged = (b: Battle): Unit | undefined => living(b, 'ally').find((x) => has(x, 'wrapped'));

/** 한 사람을 실로 감는 왕. 수비로 버티면 실이 끊어지고, 감긴 사람은 앞에 선 실뭉치를 깨뜨려야 풀려난다 */
export const web = (d: Web): BossRule => ({
  plan(b, _ev, u) {
    takeStance(b, u);
    if (u.charging) {
      const target = reaim(b, u, 'any');
      intend(u, d.bind, target, { text: '실로 감으려 한다', tone: 'warn', target });
      return;
    }
    // 혼자 남은 사람을 감으면 풀어 줄 사람이 없다
    if (tick(u) >= d.every && around(b, 'ally').length > 1 && !caged(b)) {
      u.mem.clock = 0;
      brew(u, d.bind, foeTarget(b, u, 'any')?.uid, d.says.ready);
      return;
    }
    improvise(b, u, d.moves);
  },

  act(b, ev, u) {
    const { plan } = u;
    if (plan?.kind === 'charge') {
      windUp(ev, u, d.bind, `${josa(u.name, '이', '가')} ${d.says.readies}`, plan.target);
      return;
    }
    if (plan?.kind !== 'skill' || plan.skill !== d.bind) {
      foeAct(b, ev, u);
      return;
    }
    ev.push({ t: 'act', uid: u.uid });
    const got = pounce(b, ev, u, d.bind, { want: plan.target, sure: true });
    if (!got || u.hp <= 0) return;
    const { to, braced, dealt, hit } = got;
    if (braced) {
      if (to.hp > 0) hit.note = 'held';
      ev.push({ t: 'log', text: `${to.name}, ${to.hp > 0 ? '버텼다' : '쓰러지면서도 실을 붙들었다'}! 실이 툭 끊어졌다`, tone: 'gold' });
      return;
    }
    if (dealt === 0 || to.hp <= 0 || around(b, 'ally').length < 2 || living(b, 'enemy').length >= MAX_FOES) return;
    summon(b, ev, [d.cocoon], true);
    setStatus(ev, to, 'wrapped', d.turns);
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${josa(to.name, '을', '를')} 둘둘 감았다. 실뭉치를 깨뜨려야 풀려난다!`, tone: 'bad' });
  },

  after(b, ev, u) {
    const knot = living(b, 'enemy').find((x) => x.mob === d.cocoon);
    const who = caged(b);
    // 감긴 사람만 남으면 풀어 준다
    if (who && (!knot || u.hp <= 0 || around(b, 'ally').length === 0)) {
      clearStatus(b, ev, who, 'wrapped');
      ev.push({ t: 'log', text: `${who.name}, 실을 뜯고 나왔다!`, tone: 'good' });
    }
    if (knot && !caged(b)) wither(ev, knot);
  },

  end(b, ev) {
    const who = caged(b);
    if (who) lose(b, ev, who, who.maxHp * d.squeeze, 'hit', false);
  },
});
