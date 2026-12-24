import { HELP_LINES } from '../../../data/lines';
import { pick, weighted } from '../../rng';
import type { Battle, BattleEvent, MobSkillId } from '../../types';
import { mend, raise, refill, rouse } from '../damage';
import { foeAct, strike, takeStance, windUp } from '../foes';
import { fallen, living, ratio, spend } from '../state';
import { brew, intend, tick, type BossRule } from './rule';

/** 고치기 전에는 체력에 0이 하나 더 붙어 있다 */
const EXTRA_ZERO = 10;
/** 운영자가 말을 거는 턴과 고치는 턴 */
const CONFESS = 2;
const FIXED = 5;
/** 턴이 끝날 때마다 끼어드는 장면. 고백, 이름 부르기, 주인들의 도착 */
const TALK: Partial<Record<number, string>> = { [CONFESS]: 'void-confess', 3: 'void-names', 4: 'void-lords' };

/** 돌아온 이용자들이 뒤에서 거든다. 많이 모았을수록 든든하다 */
function help(b: Battle, ev: BattleEvent[], heal: number, momentum: number): void {
  const more = 1 + Math.min(1, b.helpers / 21);
  ev.push({ t: 'log', text: pick(b.rng, HELP_LINES), tone: 'chat' });
  for (const x of fallen(b, 'ally')) raise(ev, x, 0.5);
  for (const x of living(b, 'ally')) {
    mend(ev, x, x.maxHp * heal * more);
    if (x.mp < x.maxMp) refill(ev, x, x.maxMp * heal * 0.6 * more);
  }
  rouse(b, momentum * more);
}

/**
 * 불가살이. 두 판으로 싸운다.
 * 첫 판은 상처가 턴마다 아물어 이길 수 없고, 운영자가 고친 뒤에 진짜 싸움이 시작된다.
 */
export const bulgasari: BossRule = {
  begin(_b, u) {
    if (u.form > 0) return;
    u.maxHp *= EXTRA_ZERO;
    u.hp = u.maxHp;
  },

  plan(b, _ev, u) {
    takeStance(b, u);
    if (u.charging) {
      intend(u, 'inferno', undefined, { text: '달궈진 숨', tone: 'warn' });
      return;
    }
    if (u.form === 0) {
      intend(u, weighted<MobSkillId>(b.rng, { trample: 4, needles: 3, devour: 3 }));
      return;
    }
    if (tick(u) >= (u.mem.last ? 3 : 4)) {
      u.mem.clock = 0;
      brew(u, 'inferno', undefined, '몸이 달아오른다');
      return;
    }
    const skill = weighted<MobSkillId>(b.rng, { trample: 4, needles: 3, devour: 2 });
    intend(u, skill, undefined, skill === 'devour' ? { text: '쇠 냄새를 맡는다', tone: 'info' } : null);
  },

  act(b, ev, u) {
    const plan = u.plan;
    if (plan?.kind === 'charge') {
      ev.push({ t: 'act', uid: u.uid });
      windUp(ev, u, 'inferno', '불가살이의 쇠가죽이 붉게 달아오른다. 다음 턴에 숨을 내뿜는다!');
      u.form = 2;
      ev.push({ t: 'form', uid: u.uid, form: 2 });
      return;
    }
    const breath = plan?.kind === 'skill' && plan.skill === 'inferno';
    foeAct(b, ev, u);
    if (u.hp <= 0) return;
    if (breath && !u.mem.last) {
      u.form = 1;
      ev.push({ t: 'form', uid: u.uid, form: 1 });
    }
    if (u.mem.last && !breath && living(b, 'ally').length > 0) strike(b, ev, u, 0.55);
  },

  after(_b, ev, u) {
    // 달아오르던 것이 끊기면 식은 모습으로 돌아간다
    if (u.form === 2 && !u.charging && !u.mem.last && u.hp > 0) {
      u.form = 1;
      ev.push({ t: 'form', uid: u.uid, form: 1 });
    }
    if (u.form === 0 || u.hp <= 0 || ratio(u) > 0.25 || !spend(u, 'last')) return;
    u.mem.last = 1;
    u.form = 2;
    ev.push({ t: 'form', uid: u.uid, form: 2 }, { t: 'log', text: '불가살이가 온몸을 떨며 울부짖는다', tone: 'bad' }, { t: 'scene', id: 'void-last' });
  },

  end(b, ev, u) {
    if (u.hp <= 0) return;
    if (u.form > 0) {
      rouse(b, 12);
      if (b.round % 3 === 0) help(b, ev, 0.1, 5);
      return;
    }
    if (u.hp < u.maxHp) {
      const amount = u.maxHp - u.hp;
      u.hp = u.maxHp;
      ev.push({ t: 'log', text: '불가살이가 부러진 칼을 삼킨다. 상처가 모두 아물었다', tone: 'bad' }, { t: 'heal', uid: u.uid, amount, hp: u.hp });
    }
    const scene = TALK[b.round];
    if (scene) ev.push({ t: 'scene', id: scene });
    if (b.round >= CONFESS) help(b, ev, 0.22, 9);
    if (b.round < FIXED) return;
    ev.push({ t: 'scene', id: 'void-fixed' });
    u.maxHp /= EXTRA_ZERO;
    u.hp = u.maxHp;
    u.form = 1;
    u.charging = null;
    ev.push({ t: 'maxhp', uid: u.uid, hp: u.hp, maxHp: u.maxHp }, { t: 'form', uid: u.uid, form: 1 });
    ev.push({ t: 'log', text: '불가살이의 체력에서 0 하나가 지워졌다', tone: 'server' }, { t: 'scene', id: 'void-go' });
  },

  save(b, ev, u) {
    if (u.form > 0) return false;
    ev.push({ t: 'log', text: '돌아온 도사들이 한꺼번에 기원을 외운다', tone: 'chat' });
    for (const x of fallen(b, 'ally')) raise(ev, x, 0.6);
    return true;
  },
};
