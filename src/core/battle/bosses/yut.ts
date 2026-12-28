import type { Yut } from '../../../data/kings';
import { josa } from '../../korean';
import { weighted } from '../../rng';
import type { Battle, Deed, Unit } from '../../types';
import { mend, rouse } from '../damage';
import { assailants } from '../deeds';
import { foeAct, takeStance } from '../foes';
import { has, living } from '../state';
import { casts, gauge, getsUp, improvise, intend, lieDown, slump, type BossRule } from './rule';

/** 두 말이 있는 칸. 눈금 하나에 함께 적어 둔다 */
export interface Board {
  ours: number;
  theirs: number;
}
export const boardOf = ({ mem }: Pick<Unit, 'mem'>, d: Yut): Board => ({ ours: (mem.gauge ?? 0) % d.cells, theirs: Math.floor((mem.gauge ?? 0) / d.cells) });
const packed = ({ ours, theirs }: Board, d: Yut): number => ours + theirs * d.cells;

/** 이번 턴에 왕의 말이 갈 칸. 굳으면 윷을 놓쳐 0이다. 무너졌거나 밟는 턴이면 놀이를 쉬어 없다 */
export const thrownBy = (b: Battle, u: Unit): number | null => (u.mem.down || u.mem.threw !== b.round ? null : has(u, 'stun') ? 0 : u.mem.cast!);
/** 이렇게 나서면 우리가 낼 끗. 아무도 치러 나서지 않으면 모가 나온다 */
export const throwOf = (went: readonly Deed[], d: Yut): number => assailants(went).length || d.names.length;

/** 우리가 ours칸, 이어서 왕이 theirs칸 간 뒤의 판. caught는 잡힌 쪽이고, 우리가 잡으면 왕의 말은 가지 않는다. laps는 한 바퀴를 돌아 난 쪽들이다 */
export function played(d: Yut, from: Board, ours: number, theirs: number): Board & { caught: 'ours' | 'theirs' | null; laps: { ours: boolean; theirs: boolean } } {
  const at = (from.ours + ours) % d.cells;
  const caught = ours > 0 && at === from.theirs ? 'theirs' : (from.theirs + theirs) % d.cells === at ? 'ours' : null;
  const next = { ours: caught === 'ours' ? 0 : at, theirs: caught === 'theirs' ? 0 : (from.theirs + theirs) % d.cells };
  // 두 말이 한 칸에서 시작하지 않게 한다
  if (next.ours === next.theirs) next.theirs = d.start;
  return { ...next, caught, laps: { ours: caught !== 'ours' && from.ours + ours >= d.cells, theirs: caught !== 'theirs' && from.theirs + theirs >= d.cells } };
}

/** 윷을 두는 왕. 우리가 나선 수만큼 우리 말이 먼저 가고, 예고한 만큼 왕의 말이 간다 */
export const yut = (d: Yut): BossRule => ({
  begin(_b, u) {
    u.mem.gauge = packed({ ours: 0, theirs: d.start }, d);
  },

  plan(b, _ev, u) {
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    if (u.mem.tread) {
      u.stance = 'normal';
      intend(u, d.trample, undefined, { text: d.hint, tone: 'warn' });
      return;
    }
    takeStance(b, u);
    improvise(b, u, d.moves);
    const cast = Number(weighted(b.rng, Object.fromEntries(d.odds.map((n, i) => [i + 1, n]))));
    Object.assign(u.mem, { cast, threw: b.round });
    u.tell = { text: `${d.names[cast - 1]} ${cast}칸${u.mem.louder ? ', 더 세게 친다' : ''}`, tone: u.mem.louder ? 'warn' : 'info' };
  },

  act(b, ev, u) {
    const treads = casts(u, d.trample);
    foeAct(b, ev, u);
    if (treads) u.mem.tread = 0;
  },

  dusk(b, ev, u) {
    const theirs = thrownBy(b, u);
    const here = living(b, 'ally');
    delete u.mem.louder;
    if (theirs === null || here.length === 0) return;
    // 모두 굳거나 홀려 차례를 갖지 못했으면 윷도 던지지 못한 것이다
    const ours = b.went.length > 0 || here.some((x) => x.mem.acted === b.round && !has(x, 'charm')) ? throwOf(b.went, d) : 0;
    const got = played(d, boardOf(u, d), ours, theirs);
    const name = (n: number): string => d.names[n - 1]!;
    ev.push({ t: 'mobskill', uid: u.uid, skill: d.throws, targets: [u.uid] });
    if (ours > 0) ev.push({ t: 'log', text: `${josa(name(ours), '이다', '다')}! 우리 말이 ${ours}칸 간다`, tone: 'plain' });
    if (theirs === 0) ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 굳어 윷을 놓쳤다. 신의 말은 그대로 선다.`, tone: 'good' });
    gauge(ev, u, packed(got, d));
    if (got.laps.ours) {
      ev.push({ t: 'log', text: '우리 말이 한 바퀴를 돌아 났다! 모두 기운을 차린다.', tone: 'good' });
      for (const x of here) mend(ev, x, x.maxHp * d.home.heal);
      rouse(b, d.home.momentum);
    }
    if (got.laps.theirs) {
      u.mem.louder = d.laps;
      ev.push({ t: 'log', text: '신의 말이 한 바퀴를 돌아 났다! 다음 턴에 더 세게 때린다.', tone: 'bad' });
    }
    if (got.caught === 'theirs') slump(ev, u, 1, d.falls, `잡았다! ${josa(u.name, '이', '가')} 멍석에 걸려 넘어진다`, true);
    if (got.caught !== 'ours') return;
    u.mem.tread = 1;
    ev.push({ t: 'log', text: `${name(theirs)}! 우리 말이 잡혔다. 곧 밟으러 온다.`, tone: 'bad' });
  },

  end(_b, ev, u) {
    if (u.mem.down) getsUp(ev, u, `${josa(u.name, '이', '가')} 갈기를 털고 일어났다`);
  },
});
