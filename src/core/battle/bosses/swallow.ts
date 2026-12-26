import type { Swallow } from '../../../data/kings';
import { MOB_SKILLS } from '../../../data/skills';
import { josa } from '../../korean';
import type { Battle, BattleEvent, Unit } from '../../types';
import { hurt, lose } from '../damage';
import { foeAct, foeTarget, lost, reaim, takeStance, unleash, windUp } from '../foes';
import { clearStatus, has, living, setStatus } from '../state';
import { brew, improvise, intend, tick, type BossRule } from './rule';

const prey = (b: Battle): Unit | undefined => living(b, 'ally').find((x) => has(x, 'gulped'));

/** 뱉는다. 억지로 뱉으면 비틀거린다 */
function spit(b: Battle, ev: BattleEvent[], u: Unit, forced: boolean): void {
  const who = prey(b);
  if (who) clearStatus(b, ev, who, 'gulped');
  u.form = 0;
  ev.push({ t: 'form', uid: u.uid, form: 0 });
  if (who) ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${josa(who.name, '을', '를')} 뱉었다${forced ? '. 속이 뒤집혀 비틀거린다!' : ''}`, tone: forced ? 'gold' : 'plain' });
  if (!forced) return;
  Object.assign(u, { plan: { kind: 'idle' }, tell: null });
  setStatus(ev, u, 'broken', 1);
}

/** 한 사람을 산 채로 삼키는 왕. 수비로 버티면 삼키지 못하고, 삼킨 뒤에는 배를 세게 맞으면 뱉는다 */
export const swallow = (d: Swallow): BossRule => ({
  plan(b, _ev, u) {
    takeStance(b, u);
    if (u.form === 1) {
      improvise(b, u, { [d.full]: 0.6 });
      u.tell = { text: '배가 불룩하다', tone: 'info' };
      return;
    }
    if (u.charging) {
      const target = reaim(b, u, 'any');
      intend(u, d.gulp, target, { text: '삼키려 한다', tone: 'warn', target });
      return;
    }
    // 혼자 남은 사람을 삼키면 뱉게 할 사람이 없다
    if (tick(u) >= d.every && living(b, 'ally').length > 1) {
      u.mem.clock = 0;
      brew(u, d.gulp, foeTarget(b, u, 'any')?.uid, '볼을 부풀린다');
      return;
    }
    improvise(b, u, d.moves);
  },

  act(b, ev, u) {
    const { plan } = u;
    if (plan?.kind === 'charge') {
      windUp(ev, u, d.gulp, `${josa(u.name, '이', '가')} 볼을 잔뜩 부풀린다. 다음 턴에 삼킨다!`, plan.target);
      return;
    }
    if (plan?.kind !== 'skill' || plan.skill !== d.gulp) {
      foeAct(b, ev, u);
      return;
    }
    ev.push({ t: 'act', uid: u.uid });
    const to = foeTarget(b, u, 'any', plan.target);
    if (!to) return lost(ev, u);
    unleash(b, ev, u);
    const held = to.stance === 'guard' || has(to, 'vajra');
    const hit: Extract<BattleEvent, { t: 'mobskill' }> = { t: 'mobskill', uid: u.uid, skill: d.gulp, targets: [to.uid] };
    ev.push(hit);
    const dealt = hurt(b, ev, u, to, u.atk * MOB_SKILLS[d.gulp].power, { kind: 'skill', sure: true });
    if (u.hp <= 0) return;
    if (held) {
      if (to.hp > 0) hit.note = 'held';
      ev.push({ t: 'log', text: `${to.name}, ${to.hp > 0 ? '버텼다' : '쓰러지면서도 입을 붙들었다'}! ${josa(u.name, '이', '가')} 턱이 빠져 비틀거린다`, tone: 'gold' });
      setStatus(ev, u, 'broken', 1);
      return;
    }
    if (dealt === 0 || to.hp <= 0 || living(b, 'ally').length < 2) return;
    setStatus(ev, to, 'gulped', d.turns);
    u.form = 1;
    u.mem.belly = u.hp;
    ev.push({ t: 'form', uid: u.uid, form: 1 }, { t: 'log', text: `${josa(u.name, '이', '가')} ${josa(to.name, '을', '를')} 꿀꺽 삼켰다. 배를 세게 때려야 뱉는다!`, tone: 'bad' });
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
