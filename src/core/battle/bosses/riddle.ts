import type { Riddle, RiddleId } from '../../../data/kings';
import { MOBS } from '../../../data/mobs';
import { SKILLS } from '../../../data/skills';
import { josa } from '../../korean';
import { pick } from '../../rng';
import type { Battle, Deed, SkillId, StanceId, Unit } from '../../types';
import { again, foeAct, takeStance } from '../foes';
import { assailants } from '../deeds';
import { blockedBy, elemOf, skillTargets } from '../skills';
import { bossUnit, canAct, has, living, poised } from '../state';
import { gauge, getsUp, improvise, lieDown, slump, type BossRule } from './rule';

/** 지금 낸 문제. 굳거나 무너져 내지 못했으면 없다 */
export const riddleOf = (b: Battle, u: Unit, d: Riddle): (Riddle['quiz'][number] & { ask: string; again: boolean }) | null => {
  if (u.mem.down || u.mem.asked !== b.round) return null;
  const q = d.quiz[u.mem.riddle!]!;
  return { ...q, ask: q.asks[u.mem.phrase!]!, again: u.mem.again === 1 };
};

/** 이렇게 나서고 이 자세들을 잡으면 맞힌 것인지. poses는 서 있는 사람 모두의 자세다 */
export function solves(id: RiddleId, went: readonly Deed[], poses: readonly StanceId[]): boolean {
  switch (id) {
    case 'rest':
      return went.some(({ cmd }) => cmd.kind === 'rest');
    case 'guard':
    case 'counter':
    case 'first':
      return poses.includes(id);
    case 'heal':
      return went.some(({ cmd }) => cmd.kind === 'skill' && SKILLS[cmd.skill].mend !== undefined);
    case 'solo':
      return assailants(went).length === 1;
    case 'alike':
      return poses.length > 1 && poses.every((s) => s === poses[0]);
    default:
      return went.some(({ cmd }) => elemOf(cmd) === id);
  }
}

/** 혼자서는 답할 수 없는 문제인지 */
export const together = (id: RiddleId): boolean => id === 'solo' || id === 'alike';

/** 지금 이 문제에 답할 수 있는 사람들. 모두가 함께 답하는 문제는 그럴 수 있을 때만 모두다 */
export function answerers(b: Battle, id: RiddleId): Unit[] {
  const here = living(b, 'ally');
  const able = here.filter((x) => canAct(x) && !has(x, 'charm'));
  const casters = (want: (skill: SkillId) => boolean): Unit[] => able.filter((x) => x.slots.some((s) => want(s) && blockedBy(b, x, s) === null && skillTargets(b, x, s).length > 0));
  switch (id) {
    case 'rest':
      return able;
    case 'guard':
    case 'counter':
    case 'first':
      return here.filter(poised);
    case 'heal':
      return casters((s) => SKILLS[s].mend !== undefined);
    case 'solo':
      return here.length > 1 ? able : [];
    case 'alike':
      return here.length > 1 && here.every(poised) ? here : [];
    default:
      return casters((s) => elemOf({ kind: 'skill', skill: s }) === id);
  }
}

/** 이끄는 사람 혼자서는 답할 수 없는 문제면, 지휘를 꺼 두었어도 이번 턴에 물어볼 사람들 */
export function consulted(b: Battle, lead: string): string[] {
  const boss = bossUnit(b);
  const rule = boss && MOBS[boss.mob!].rule;
  const q = rule?.kind === 'riddle' ? riddleOf(b, boss!, rule) : null;
  if (!q) return [];
  const who = answerers(b, q.id).map((x) => x.uid);
  return together(q.id) || !who.includes(lead) ? who : [];
}

const bites = (u: Unit): number[] => (u.mem.cross ? [1] : []);

/** 턴마다 수수께끼를 내는 왕. 답은 이번 턴에 하는 일이다. 맞힐 때마다 동그라미가 하나 늘고, 다 모이면 답을 찾느라 정신이 없다 */
export const riddle = (d: Riddle): BossRule => ({
  // 못 맞힌 다음 턴에는 한 번 더 문다
  again: bites,

  begin(_b, u) {
    u.mem.gauge = 0;
  },

  plan(b, _ev, u) {
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    takeStance(b, u);
    improvise(b, u, d.moves);
    const open = d.quiz.map((_, i) => i).filter((i) => answerers(b, d.quiz[i]!.id).length > 0);
    // 못 맞힌 문제는 한 번 더 낸다. 그새 답할 사람이 없어졌으면 새로 낸다
    const again = u.mem.missed === 1 && open.includes(u.mem.riddle!);
    // 아무도 답할 수 없으면 묻지 않는다
    if (open.length === 0) {
      if (u.mem.cross) u.tell = { text: d.says.bites, tone: 'warn' };
      return;
    }
    const fresh = open.filter((i) => i !== u.mem.riddle);
    const next = again ? u.mem.riddle! : pick(b.rng, fresh.length > 0 ? fresh : open);
    Object.assign(u.mem, { riddle: next, asked: b.round, again: again ? 1 : 0, phrase: again ? u.mem.phrase! : pick(b.rng, d.quiz[next]!.asks.map((_, i) => i)) });
    u.tell = { text: d.says[u.mem.cross ? (again ? 'both' : 'bites') : again ? 'again' : 'fresh'], tone: u.mem.cross ? 'warn' : 'info' };
  },

  act(b, ev, u) {
    foeAct(b, ev, u);
    again(b, ev, u, bites(u));
  },

  dusk(b, ev, u) {
    const q = riddleOf(b, u, d);
    const here = living(b, 'ally');
    if (here.length === 0) return;
    delete u.mem.soft;
    if (!q) {
      u.mem.cross = 0;
      return;
    }
    // 턴 도중에 일으킨 사람은 고른 자세가 없다. 이번 턴에 쓰러졌던 사람도 그렇다
    if (!solves(q.id, b.went, here.filter((x) => b.line.includes(x.uid) && x.mem.felled !== b.round).map((x) => x.stance))) {
      // 두 번 못 맞히면 새 문제로 넘어간다
      Object.assign(u.mem, { missed: q.again ? 0 : 1, cross: 1 });
      ev.push({ t: 'log', text: `답이 아니다. ${josa(u.name, '이', '가')} 혀를 날름거린다.`, tone: 'bad' });
      return;
    }
    Object.assign(u.mem, { missed: 0, cross: 0 });
    ev.push({ t: 'mobskill', uid: u.uid, skill: d.seal, targets: here.map((x) => x.uid) });
    gauge(ev, u, u.mem.gauge! + 1);
    if (u.mem.gauge! >= d.marks) slump(ev, u, 1, d.falls, `다 맞혔다! ${josa(u.name, '이', '가')} 답 적은 데를 찾아 허물을 뒤진다`, true);
    else {
      u.mem.soft = d.soft;
      ev.push({ t: 'log', text: `맞혔다! ${josa(u.name, '이', '가')} 말문이 막혔다`, tone: 'good' });
    }
  },

  end(_b, ev, u) {
    if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 새 문제를 떠올렸다`)) gauge(ev, u, 0);
  },
});
