import type { Swallow } from '../../../data/kings';
import { josa } from '../../korean';
import type { Battle, BattleEvent, Unit } from '../../types';
import { lose } from '../damage';
import { foeAct, foeTarget, reaim, takeStance, windUp } from '../foes';
import { around, clearStatus, has, living, setStatus, unitOf } from '../state';
import { brew, improvise, intend, pounce, tick, type BossRule } from './rule';

const prey = (b: Battle): Unit | undefined => living(b, 'ally').find((x) => has(x, 'gulped'));

/** 뱉는다. 억지로 뱉으면 비틀거린다 */
function spit(b: Battle, ev: BattleEvent[], u: Unit, forced: boolean): void {
  const who = prey(b);
  if (who) clearStatus(b, ev, who, 'gulped');
  u.form = 0;
  if (u.hp > 0) ev.push({ t: 'form', uid: u.uid, form: 0 });
  if (who) ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${josa(who.name, '을', '를')} 뱉었다${forced ? '. 속이 뒤집혀 비틀거린다!' : ''}`, tone: forced ? 'gold' : 'plain' });
  if (!forced) return;
  Object.assign(u, { plan: { kind: 'idle' }, tell: null });
  setStatus(ev, u, 'broken', 1);
}

/** 한 사람을 산 채로 삼키는 왕. 수비로 버티면 삼키지 못하고, 삼킨 뒤에는 배를 세게 맞으면 뱉는다. 홀린 사람은 제 발로 들어가므로 벼르지 않고 바로 삼킨다 */
export const swallow = (d: Swallow): BossRule => ({
  plan(b, _ev, u) {
    takeStance(b, u);
    if (u.form === 1) {
      improvise(b, u, { [d.full]: 0.6 });
      u.tell = { text: d.says.full, tone: 'info' };
      return;
    }
    if (u.charging) {
      const target = reaim(b, u, 'any');
      intend(u, d.gulp, target, { text: '삼키려 한다', tone: 'warn', target });
      return;
    }
    // 혼자 남은 사람을 삼키면 뱉게 할 사람이 없다
    const many = living(b, 'ally').length > 1;
    const dazed = many && d.lures ? around(b, 'ally').find((x) => has(x, d.lures!)) : undefined;
    if (dazed) {
      intend(u, d.gulp, dazed.uid, { text: '제 발로 들어온다', tone: 'warn', target: dazed.uid });
      return;
    }
    if (tick(u) >= d.every && many) {
      u.mem.clock = 0;
      brew(u, d.gulp, foeTarget(b, u, 'any')?.uid, d.says.ready);
      return;
    }
    improvise(b, u, d.moves);
  },

  act(b, ev, u) {
    const { plan } = u;
    if (plan?.kind === 'charge') {
      windUp(ev, u, d.gulp, `${josa(u.name, '이', '가')} ${d.says.readies}`, plan.target);
      return;
    }
    if (plan?.kind !== 'skill' || plan.skill !== d.gulp) {
      foeAct(b, ev, u);
      return;
    }
    // 벼르지 않았으면 홀린 사람을 기다리던 것이다. 그새 정신을 차렸으면 헛물을 켠다
    if (!u.charging && plan.target && !has(unitOf(b, plan.target), d.lures!)) {
      ev.push({ t: 'log', text: `${unitOf(b, plan.target).name}, 정신을 차리고 물러섰다`, tone: 'good' });
      return;
    }
    ev.push({ t: 'act', uid: u.uid });
    const got = pounce(b, ev, u, d.gulp, { want: plan.target, sure: true });
    if (!got || u.hp <= 0) return;
    const { to, braced, dealt, hit } = got;
    if (braced) {
      if (to.hp > 0) hit.note = 'held';
      ev.push({ t: 'log', text: `${to.name}, ${to.hp > 0 ? '버텼다' : '쓰러지면서도 입을 붙들었다'}! ${josa(u.name, '이', '가')} 턱이 빠져 비틀거린다`, tone: 'gold' });
      setStatus(ev, u, 'broken', 1);
      return;
    }
    if (dealt === 0 || to.hp <= 0 || living(b, 'ally').length < 2) return;
    setStatus(ev, to, 'gulped', d.turns);
    u.form = 1;
    u.mem.belly = u.hp;
    ev.push({ t: 'form', uid: u.uid, form: 1 }, { t: 'log', text: `${josa(u.name, '이', '가')} ${josa(to.name, '을', '를')} 꿀꺽 삼켰다. ${josa(d.maw.at, '을', '를')} 세게 때려야 뱉는다!`, tone: 'bad' });
  },

  after(b, ev, u) {
    if (u.form !== 1) return;
    // 고치면 다시 그만큼 더 때려야 한다
    u.mem.belly = Math.max(u.mem.belly ?? u.hp, u.hp);
    const alone = living(b, 'ally').every((x) => has(x, 'gulped'));
    if (u.hp <= 0 || alone || u.mem.belly - u.hp >= u.maxHp * d.spill) spit(b, ev, u, u.hp > 0 && !alone);
  },

  end(b, ev, u) {
    if (u.form !== 1) return;
    const who = prey(b);
    // 삼킨 지 오래되면 저절로 뱉는다
    if (!who) spit(b, ev, u, false);
    else lose(b, ev, who, who.maxHp * d.digest, 'hit', false);
  },
});
