import type { BanId, Lesson } from '../../../data/kings';
import { STANCE_IDS } from '../../../data/skills';
import { josa } from '../../korean';
import { pick } from '../../rng';
import type { Command, StanceId, Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { canAct, living } from '../state';
import { gauge, getsUp, improvise, lieDown, slump, smite, type BossRule } from './rule';

/** 지금 하지 말라는 것. 아직 말하지 않았거나 차를 마시고 있으면 없다 */
export const bannedBy = (u: Unit, d: Lesson): BanId | null => (u.mem.down || u.mem.ban === undefined ? null : d.bans[u.mem.ban]!.id);
/** 이 자세로 이 일을 하면 선생의 말을 어기는지. taken은 다른 사람들이 잡은 자세다 */
export const flouts = (ban: BanId, pose: StanceId, cmd: Command, taken: readonly StanceId[]): boolean => {
  switch (ban) {
    case 'craft':
      return cmd.kind === 'skill' || cmd.kind === 'combo';
    case 'idle':
      return cmd.kind === 'rest' || pose === 'guard';
    case 'rash':
      return pose === 'assault' || pose === 'first';
    case 'alike':
      return taken.includes(pose);
  }
};

/** 턴마다 하지 말라는 것을 하나씩 말하는 왕. 어긴 사람만 회초리를 맞고, 모두 지키면 도장을 찍어 준다. 도장이 다 모이면 흐뭇해서 차를 마신다 */
export const lesson = (d: Lesson): BossRule => ({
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
    // 같은 말을 이어서 하지는 않는다
    u.mem.ban = pick(b.rng, d.bans.map((_, i) => i).filter((i) => i !== u.mem.ban));
    u.mem.said = b.round;
    u.tell = { text: d.bans[u.mem.ban]!.says, tone: 'warn' };
  },

  act: foeAct,

  after(b, _ev, u, actor, cmd) {
    const ban = bannedBy(u, d);
    // 반격 자세로 기다리는 사람은 한 일이 없어도 가만히 있는 것이 아니다
    const did = cmd ?? (actor.stance === 'counter' ? ({ kind: 'attack', target: u.uid } as const) : null);
    if (!ban || !did || actor.side !== 'ally') return;
    const both = did.kind === 'combo' ? [actor, ...living(b, 'ally').filter((x) => x.uid === did.mate)] : [actor];
    // 쓰러졌다 일어나면 자세가 바뀌므로, 움직일 때의 자세를 적어 둔다
    for (const x of both) Object.assign(x.mem, { heard: b.round, flouted: flouts(ban, x.stance, did, []) ? 1 : 0, manner: STANCE_IDS.indexOf(x.stance) });
  },

  dusk(b, ev, u) {
    const ban = bannedBy(u, d);
    // 이번 턴에 무엇이든 한 사람들. 굳거나 홀린 사람은 세지 않지만, 하고 나서 쓰러진 사람은 센다
    const all = b.units.filter((x) => x.side === 'ally' && x.mem.heard === b.round);
    const here = (list: Unit[]): Unit[] => list.filter((x) => x.hp > 0);
    // 굳어 있던 턴에는 가르치지 못한다
    if (!ban || u.mem.said !== b.round || !canAct(u) || here(all).length === 0) return;
    const broke = all.filter((x) => (ban === 'alike' ? all.some((y) => y.uid !== x.uid && y.mem.manner === x.mem.manner) : x.mem.flouted === 1));
    if (broke.length > 0) {
      const caught = here(broke);
      if (caught.length === 0) return;
      ev.push({ t: 'mobskill', uid: u.uid, skill: d.cane, targets: caught.map((x) => x.uid) });
      for (const x of caught) smite(b, ev, u, x, d.cane);
      return;
    }
    ev.push({ t: 'mobskill', uid: u.uid, skill: d.stamp, targets: here(all).map((x) => x.uid) });
    gauge(ev, u, u.mem.gauge! + 1);
    if (u.mem.gauge! < d.marks) return;
    slump(ev, u, 0, d.rests, `도장이 다 모였다! ${josa(u.name, '이', '가')} 흐뭇해서 차를 따른다`, true);
  },

  end(_b, ev, u) {
    if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 찻잔을 내려놓고 책을 폈다`)) gauge(ev, u, 0);
  },
});
