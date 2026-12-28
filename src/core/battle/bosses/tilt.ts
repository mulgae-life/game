import type { Tilt } from '../../../data/kings';
import { SKILLS } from '../../../data/skills';
import { josa } from '../../korean';
import type { Battle, Command, Order, StanceId, Unit } from '../../types';
import { foeAct, shape, takeStance } from '../foes';
import { assails, blockedBy } from '../skills';
import { canAct, has, living } from '../state';
import { marchOf } from '../turn';
import { gauge, getsUp, improvise, lieDown, slump, smite, type BossRule } from './rule';

/** 앞으로 기운 모습, 뒤로 기운 모습, 넘어진 모습 */
const FORMS = { fore: 1, hind: 2, down: 3 };

/** 이 일이 왕을 미는 쪽. 멀리서 치면 앞(1)으로, 가까이서 치면 뒤(-1)로 민다. 나서서 치는 것이 아니거나 둘이 함께 쓰는 것이면 0이다 */
export function pushes(cmd: Command | null): 1 | 0 | -1 {
  if (!cmd || cmd.kind === 'combo' || !assails(cmd)) return 0;
  if (cmd.kind !== 'skill') return -1;
  const { reach, follows, later } = SKILLS[cmd.skill];
  return later ? 0 : follows || reach === 'near' ? -1 : 1;
}
/** 이 사람이 지금 왕을 그쪽으로 밀 수 있는지. 가까이서 치는 것은 누구나 한다 */
export const canPush = (b: Battle, u: Unit, way: number): boolean =>
  canAct(u) && !has(u, 'charm') && (way < 0 || u.slots.some((skill) => pushes({ kind: 'skill', skill }) === way && blockedBy(b, u, skill) === null));

/** 이번 턴에 왕이 버티고 있는 쪽. 버티지 않으면 0이다 */
export const braced = (b: Battle, u: Unit): number => (u.mem.braceAt === b.round ? (u.mem.brace ?? 0) : 0);
/** 한 턴 동안 왕이 버티는 쪽과, 그동안 밀린 칸 */
export interface Footing {
  held: number;
  push: number;
}
/** 한 사람이 이쪽으로 n칸 민 뒤. 버티는 쪽으로는 밀리지 않고, 반대쪽에서 친 첫 사람은 밀지 못하고 버팀만 푼다 */
export const nudge = ({ held, push }: Footing, way: number, n: number): Footing => (held === 0 ? { held, push: push + way * n } : { held: held === way ? held : 0, push });
/** at에 서 있던 왕이 이만큼 밀린 자리. 한 턴에 밀리는 칸에는 끝이 있다 */
export const shifted = (d: Tilt, at: number, push: number): number => at + Math.max(-d.most, Math.min(d.most, push));

/** 한 다리로 선 왕. 한쪽으로 몰아 밀어야 넘어진다. 크게 기울면 그쪽 발로 버티고, 반대쪽에서 한 번 치면 풀린다 */
export const tilt = (d: Tilt): BossRule => {
  const lean = (ev: Parameters<typeof gauge>[0], u: Unit, to: number): void => {
    gauge(ev, u, to);
    shape(ev, u, to >= d.hops ? FORMS.fore : to <= -d.hops ? FORMS.hind : 0);
  };
  return {
    // 버팀을 푸는 사람과 미는 사람의 차례를 운이 뒤바꾸지 않게 한다
    steady: true,

    begin(_b, u) {
      u.mem.gauge = 0;
    },

    plan(b, _ev, u) {
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      const at = u.mem.gauge!;
      u.mem.louder = 1 + d.leans * at;
      takeStance(b, u);
      improvise(b, u, d.moves);
      const crew = living(b, 'ally').filter((x) => canPush(b, x, -1));
      const holds = Math.abs(at) >= d.braces && crew.length >= d.crew && crew.some((x) => canPush(b, x, -Math.sign(at)));
      if (holds) Object.assign(u.mem, { brace: Math.sign(at), braceAt: b.round });
      u.tell = holds ? { text: at > 0 ? '앞으로 버틴다' : '뒤로 버틴다', tone: 'warn' } : at === 0 ? { text: '한 발로 섰다', tone: 'info' } : { text: `껑충 ${hopOf(d, b)}칸`, tone: 'info' };
    },

    act: foeAct,

    after(b, ev, u, actor, cmd) {
      const way = actor.side === 'ally' && actor.mem.spared !== b.round ? pushes(cmd) : 0;
      if (way === 0 || u.mem.down || u.hp <= 0) return;
      if (u.mem.pushAt !== b.round) Object.assign(u.mem, { pushAt: b.round, push: 0, base: u.mem.gauge! });
      const held = braced(b, u);
      const next = nudge({ held, push: u.mem.push! }, way, strides(d, actor.stance));
      Object.assign(u.mem, { brace: next.held, push: next.push });
      if (held !== next.held) ev.push({ t: 'log', text: `${actor.name}, 버티던 발을 풀었다! 이제 밀린다.`, tone: 'good' });
      lean(ev, u, shifted(d, u.mem.base!, next.push));
    },

    dusk(b, ev, u) {
      if (u.mem.down || living(b, 'ally').length === 0) return;
      const at = settled(b, u, d, u.mem.gauge!);
      lean(ev, u, at);
      if (Math.abs(at) < d.edge) return;
      const fore = at > 0;
      slump(ev, u, FORMS.down, fore ? d.falls.front : d.falls.back, `${josa(u.name, '이', '가')} ${fore ? '앞으로 엎어졌다' : '뒤로 벌렁 넘어졌다'}!`, true);
      if (!fore) return;
      const under = beneath(living(b, 'ally'));
      ev.push({ t: 'mobskill', uid: u.uid, skill: d.crush, targets: under.map((x) => x.uid) });
      for (const x of under) smite(b, ev, u, x, d.crush);
    },

    end(_b, ev, u) {
      if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 다시 한 발로 섰다`)) gauge(ev, u, 0);
    },
  };
};

/** 앞으로 엎어질 때 깔리는 사람들. 앞줄이 비었으면 남은 사람 모두다 */
export function beneath(crew: readonly Unit[]): readonly Unit[] {
  const front = crew.filter((x) => x.row === 0);
  return front.length > 0 ? front : crew;
}
/** 이 자세로 칠 때 미는 칸 */
export const strides = (d: Tilt, pose: StanceId): number => (pose === 'assault' ? d.shoves : 1);
/** 이 명령들까지 나가면 버티는 쪽과 밀린 칸 */
export const heaves = (b: Battle, u: Unit, d: Tilt, orders: Record<string, Order>): Footing =>
  marchOf(b, orders).reduce((f, { uid, cmd }) => ((way) => (way === 0 ? f : nudge(f, way, strides(d, orders[uid]?.stance ?? 'normal'))))(pushes(cmd)), { held: braced(b, u), push: 0 });
/** 턴이 끝날 때 가운데로 돌아오는 칸. 한 사람만 남으면 덜 돌아온다 */
export const hopOf = (d: Tilt, b: Battle): number => (living(b, 'ally').length === 1 ? d.lone : d.hops);
/** 턴이 끝날 때 가운데로 뛰어 돌아온 자리. 굳으면 뛰지 못한다 */
export const settled = (b: Battle, u: Unit, d: Tilt, at: number, numb = has(u, 'stun')): number => (numb ? at : Math.sign(at) * Math.max(0, Math.abs(at) - hopOf(d, b)));
