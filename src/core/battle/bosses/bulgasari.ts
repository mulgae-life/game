import { CHEERS, HELP_LINES } from '../../../data/lines';
import { guestOf } from '../../../data/story/guests';
import { AID_FROM, NOTES, noteOf } from '../../../data/story/notes';
import { MOB_SKILLS } from '../../../data/skills';
import { CLERK } from '../../../data/town';
import { int, pick, weighted } from '../../rng';
import type { Battle, BattleEvent, MobSkillId, Unit } from '../../types';
import { lose, mend, raise, refill, rouse } from '../damage';
import { again, foeAct, foeTarget, takeStance, windUp } from '../foes';
import { cleanse, fallen, has, living, ratio, spend } from '../state';
import { brew, intend, tick, type BossRule } from './rule';

/** 쇠껍질이 떨어져 나가기 전의 체력은 이만큼 곱절이다 */
const LAYERS = 10;
/** 귀를 덮은 쇠에 금이 가는 턴, 몸을 달구는 턴, 껍질이 떨어져 나가는 턴 */
const CONFESS = 2;
const HEAT = 4;
const FIXED = 5;
/** 턴이 끝날 때마다 끼어드는 장면. 고백, 이름 부르기, 주인들의 도착 */
const TALK: Partial<Record<number, string>> = { [CONFESS]: 'void-confess', 3: 'void-names', 4: 'void-lords' };
/** 버티는 턴이 끝날 때 쇠껍질이 깨진 만큼과, 제대로 받아 냈을 때 서기가 하는 말 */
const MENDED: Partial<Record<number, number>> = { [CONFESS]: 0.05, 3: 0.33, 4: 0.67, [FIXED]: 0.99 };
const PRAISE: Record<number, string> = { 3: '방금 그거 좋았어요! 금이 더 갔어요!', 4: '끊었다! 껍질이 식으면서 갈라져요!', 5: '다 받아 냈어요……! 이제 떨어져요!' };
/** 제대로 받아 내면 오르는 기세 */
const NERVE = 15;

/** 이름이 불려 온 네 사람. 답장하지 않았어도 온다 */
const CALLED = ['f1', 'r2', 'son', 'dad'];
/** 답장한 사람들이 거드는 크기. 화살비와 모두의 한 방은 불가살이의 체력, 축원은 일어나는 사람의 체력에 견준 몫 */
const SHARE = { arrows: 0.02, rise: 0.6, together: 0.08 };

/** 쇠껍질이 떨어져 나간 뒤의 진짜 싸움인지 */
const mended = (u: Unit): boolean => u.mem.fixed === 1;
/** 식었을 때의 모습 */
const cool = (u: Unit): number => (mended(u) ? 1 : 0);

/** 숨을 뿜는 턴인지 */
const breathing = (u: Unit): boolean => u.plan?.kind === 'skill' && u.plan.skill === 'inferno';
/** 마지막에는 숨을 모으거나 뿜는 턴이 아니면 한 번 더 때린다 */
const frenzy = (u: Unit): number[] => (u.mem.last && u.plan?.kind !== 'charge' && !breathing(u) ? [0.55] : []);

const nameOf = (id: string): string => guestOf(id)?.name ?? noteOf(id).who;

/** 뒤에 선 사람 n명이 저마다 한마디씩 외친다. 같은 사람이 두 번 외치지 않는다 */
function voices(b: Battle, ev: BattleEvent[], u: Unit, n: number): void {
  // 고백을 듣는 동안에는 아직 아무 이름도 불리지 않았다
  const left = b.round > CONFESS || mended(u) ? [...new Set([...CALLED, ...b.friends])].filter((id) => CHEERS[id] && !u.spent.includes(`cheer:${id}`)) : [];
  for (let i = 0; i < n; i++) {
    if (left.length === 0) {
      const [name, text] = pick(b.rng, HELP_LINES);
      ev.push({ t: 'cheer', name, text });
      return;
    }
    const [id] = left.splice(int(b.rng, 0, left.length - 1), 1);
    spend(u, `cheer:${id}`);
    ev.push({ t: 'cheer', name: nameOf(id!), text: CHEERS[id!]! });
  }
}

/** 돌아온 이웃들이 뒤에서 거든다. 많이 모았을수록 든든하다. 결말 뒤에는 쓰러진 사람까지 거저 일으키지 않는다 */
function help(b: Battle, ev: BattleEvent[], u: Unit, heal: number, momentum: number): void {
  const more = 1 + Math.min(1, b.helpers / NOTES.length);
  voices(b, ev, u, 2);
  if (b.loop === 0) for (const x of fallen(b, 'ally')) raise(ev, x, 0.5);
  for (const x of living(b, 'ally')) {
    mend(ev, x, x.maxHp * heal * more);
    if (x.mp < x.maxMp) refill(ev, x, x.maxMp * heal * 0.6 * more);
  }
  rouse(b, momentum * more);
  if (!mended(u) || b.helpers < AID_FROM.arrows) return;
  ev.push({ t: 'aid', kind: 'arrows' });
  // 마지막 한 방은 싸우는 사람에게 남긴다
  lose(b, ev, u, u.maxHp * SHARE.arrows, 'hit', false);
}

/** 앞에 선 한 사람을 골라 밟겠다고 알린다. 숨은 사람은 노리지 못하고, 호령하는 사람이 있으면 그쪽으로 쏠린다 */
function aim(b: Battle, u: Unit): void {
  const open = living(b, 'ally').filter((x) => !has(x, 'hide'));
  const all = open.length > 0 ? open : living(b, 'ally');
  const front = all.filter((x) => x.row === 0);
  const to = open.find((x) => has(x, 'taunt')) ?? pick(b.rng, front.length > 0 ? front : all);
  intend(u, 'trample', to.uid, { text: '짓밟기', tone: 'warn', target: to.uid });
}

/** 예고를 보고 제대로 받아 냈는지 */
function answered(b: Battle, u: Unit): boolean {
  const p = u.plan;
  if (p?.kind !== 'skill') return false;
  const braced = (x: Unit): boolean => x.stance === 'guard' || has(x, 'vajra');
  const all = living(b, 'ally');
  // 숨을 받을 때 한 사람은 남을 살리느라 자세를 못 잡아도 된다
  if (p.skill === 'inferno') return all.filter(braced).length >= Math.max(1, all.length - 1);
  return all.some((x) => x.uid === p.target && braced(x));
}

/** 여느 턴에 할 일. 모두에게 쏟아지는 바늘은 미리 보여 막을 틈을 준다 */
const foretell = (u: Unit, skill: MobSkillId): void =>
  intend(u, skill, undefined, skill === 'devour' ? { text: '쇠 냄새를 맡는다', tone: 'info' } : skill === 'needles' ? { text: MOB_SKILLS.needles.name, tone: 'warn' } : null);

/**
 * 불가살이. 두 판으로 싸운다.
 * 첫 판은 상처가 턴마다 아물어 이길 수 없고, 쇠껍질이 떨어져 나간 뒤에 진짜 싸움이 시작된다.
 * 그때까지는 짓밟기, 달구기, 숨을 차례로 예고해 둘째 판에서 할 대답을 미리 익히게 한다.
 */
export const bulgasari: BossRule = {
  begin(_b, u) {
    if (u.form > 0) {
      Object.assign(u.mem, { fixed: 1, since: 0 });
      return;
    }
    u.maxHp *= LAYERS;
    u.hp = u.maxHp;
  },

  plan(b, _ev, u) {
    takeStance(b, u);
    u.mem.moved = 0;
    if (u.charging) {
      intend(u, 'inferno', undefined, { text: '달궈진 숨', tone: 'warn' });
      return;
    }
    if (!mended(u)) {
      if (b.round === HEAT) brew(u, 'inferno', undefined, '몸이 달아오른다');
      else if (b.round > CONFESS) aim(b, u);
      else foretell(u, weighted<MobSkillId>(b.rng, { trample: 4, needles: 3, devour: 3 }));
      return;
    }
    if (tick(u) >= (u.mem.last ? 3 : 4)) {
      u.mem.clock = 0;
      brew(u, 'inferno', undefined, '몸이 달아오른다');
      return;
    }
    const skill = weighted<MobSkillId>(b.rng, { trample: 4, needles: 3, devour: 2 });
    if (skill === 'trample') aim(b, u);
    else foretell(u, skill);
  },

  act(b, ev, u) {
    const plan = u.plan;
    // 예고한 뒤에 누가 호령했거나 숨었으면 실제로 밟히는 사람을 본다
    if (plan?.kind === 'skill' && plan.skill === 'trample') plan.target = foeTarget(b, u, 'near', plan.target)?.uid;
    // 숨을 뿜기 전에 기를 끊은 것도 받아 낸 것이다
    u.mem.moved = answered(b, u) || plan?.kind === 'idle' ? 2 : 1;
    if (plan?.kind === 'charge') {
      ev.push({ t: 'act', uid: u.uid });
      windUp(ev, u, 'inferno', '불가살이의 온몸이 붉게 달아오른다. 다음 턴에 숨을 내뿜는다!');
      u.form = 2;
      ev.push({ t: 'form', uid: u.uid, form: 2 });
      return;
    }
    foeAct(b, ev, u);
    if (u.hp <= 0) return;
    if (breathing(u) && !u.mem.last) {
      u.form = cool(u);
      ev.push({ t: 'form', uid: u.uid, form: u.form });
    }
    again(b, ev, u, frenzy(u));
  },

  again: frenzy,

  after(b, ev, u, _actor, cmd) {
    if (mended(u) && u.hp > 0) {
      // 용이 처음 달아오른 몸을 한 번 식혀 준다
      if (u.charging && b.dragon && spend(u, 'rain')) {
        u.charging = null;
        ev.push({ t: 'aid', kind: 'rain' }, { t: 'interrupt', uid: u.uid }, { t: 'log', text: '용이 비를 뿌려 달아오른 몸을 식혔다', tone: 'good' });
      }
      if (cmd?.kind === 'combo' && b.helpers >= AID_FROM.together && spend(u, 'together')) {
        ev.push({ t: 'aid', kind: 'all' });
        lose(b, ev, u, u.maxHp * SHARE.together);
      }
    }
    // 달아오르던 것이 끊기면 식은 모습으로 돌아간다
    if (u.form === 2 && !u.charging && !u.mem.last && u.hp > 0) {
      u.form = cool(u);
      ev.push({ t: 'form', uid: u.uid, form: u.form });
    }
    if (!mended(u) || u.hp <= 0 || ratio(u) > 0.25 || !spend(u, 'last')) return;
    u.mem.last = 1;
    u.form = 2;
    ev.push({ t: 'form', uid: u.uid, form: 2 }, { t: 'log', text: '불가살이가 온몸을 떨며 울부짖는다', tone: 'bad' }, { t: 'scene', id: 'void-last' });
  },

  end(b, ev, u) {
    if (u.hp <= 0) return;
    if (mended(u)) {
      rouse(b, 12);
      if (b.round % 3 === 0) help(b, ev, u, 0.1, 5);
      return;
    }
    if (u.hp < u.maxHp) {
      const amount = u.maxHp - u.hp;
      u.hp = u.maxHp;
      ev.push({ t: 'log', text: '불가살이가 부러진 칼을 삼킨다. 껍질이 도로 붙었다.', tone: 'bad' }, { t: 'heal', uid: u.uid, amount, hp: u.hp });
    }
    // 움직이지 못하게 막았거나 달구던 것을 끊었어도 받아 낸 것이다
    const good = b.round === HEAT ? u.charging === null : u.mem.moved !== 1;
    if (b.round > CONFESS && good) {
      u.mem.good = (u.mem.good ?? 0) + 1;
      rouse(b, NERVE);
      ev.push({ t: 'cheer', name: CLERK, text: PRAISE[b.round]! });
    }
    const scene = TALK[b.round];
    if (scene) ev.push({ t: 'scene', id: scene });
    if (b.round >= CONFESS) help(b, ev, u, 0.22, 9);
    const share = MENDED[b.round];
    if (share) ev.push({ t: 'mend', share });
    if (b.round < FIXED) return;
    ev.push({ t: 'scene', id: 'void-fixed' });
    u.maxHp /= LAYERS;
    u.hp = u.maxHp;
    u.form = 1;
    Object.assign(u.mem, { fixed: 1, since: b.round });
    u.charging = null;
    // 예고를 둘 넘게 받아 냈으면 곧바로 합격기를 쓸 수 있다
    if ((u.mem.good ?? 0) >= 2) rouse(b, 100);
    ev.push({ t: 'maxhp', uid: u.uid, hp: u.hp, maxHp: u.maxHp }, { t: 'form', uid: u.uid, form: 1 });
    ev.push({ t: 'log', text: '쇠껍질 열 겹 가운데 아홉 겹이 떨어져 나갔다', tone: 'server' }, { t: 'scene', id: 'void-go' });
    // 여기서부터가 진짜 첫 판이다. 모두 온전한 몸으로 시작한다
    ev.push({ t: 'aid', kind: 'rise' }, { t: 'log', text: '뒤에 선 사람들이 한꺼번에 축원을 외운다', tone: 'good' });
    for (const x of fallen(b, 'ally')) raise(ev, x, 1);
    for (const x of living(b, 'ally')) {
      cleanse(b, ev, x);
      mend(ev, x, x.maxHp);
      if (x.mp < x.maxMp) refill(ev, x, x.maxMp);
    }
  },

  save(b, ev, u) {
    // 진짜 싸움에서는 많이 모았을 때만, 그것도 한 번만 일으켜 준다
    if (mended(u) && (b.helpers < AID_FROM.rise || !spend(u, 'rise'))) return false;
    ev.push({ t: 'aid', kind: 'rise' }, { t: 'log', text: '돌아온 사람들이 한꺼번에 축원을 외운다', tone: 'chat' });
    for (const x of fallen(b, 'ally')) raise(ev, x, SHARE.rise);
    return true;
  },
};
