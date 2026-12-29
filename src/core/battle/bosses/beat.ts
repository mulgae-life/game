import type { Beat } from '../../../data/kings';
import { counted, josa } from '../../korean';
import { next, pick } from '../../rng';
import type { Battle, Command, Order, Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { canAct, has, living, unitOf } from '../state';
import { assailants, stepped } from '../deeds';
import { lineup } from '../turn';
import { gauge, getsUp, improvise, lieDown, slump, smite, type BossRule } from './rule';

/** 주저앉아 떡을 먹는 모습 */
const DOWN = 1;

/** 떡을 찧는 왕. 나선 차례대로 박자가 하나씩 돌아온다. 쿵에는 치고 떡에는 치지 않아야 맞는다 */
export const beat = (d: Beat): BossRule => ({
  // 누가 몇째 박자인지를 운이 가르지 않게 한다
  steady: true,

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
    const n = living(b, 'ally').filter(minds).length;
    if (n === 0) return;
    Object.assign(u.mem, { score: score(b, u, d, n), beats: n, beatAt: b.round });
    u.tell = { text: beatsOf(b, u).map((hit) => (hit ? d.names.hit : d.names.rest)).join(' '), tone: 'warn' };
  },

  opens(b, u, orders) {
    // 쓰러진 사람도 이번 턴에 일어날 수 있어, 앞 턴의 박자를 함께 지운다
    for (const x of b.units) if (x.side === 'ally') x.mem.beat = 0;
    if (beatsOf(b, u).length === 0) return;
    drummers(b, orders).forEach((uid, i) => (unitOf(b, uid).mem.beat = i + 1));
  },

  act: foeAct,

  after(b, ev, u, actor, cmd) {
    if (actor.side !== 'ally') return;
    const beats = beatsOf(b, u);
    /** 이 일이 맡은 마지막 박자. 합격기는 짝의 것까지 맡는다 */
    const last = cmd?.kind === 'combo' ? unitOf(b, cmd.mate) : actor;
    const at = last.mem.beat ?? 0;
    // 떡을 맞췄으면 바로 다음 사람의 쿵에 힘이 실린다. 되받아치려고 기다리는 것도 떡이다
    if (at === 0 || beats[at - 1] !== false || (cmd && !keeps(actor, cmd, false))) return;
    const heir = beats[at] ? living(b, 'ally').find((x) => x.mem.beat === at + 1) : undefined;
    if (!heir) return;
    heir.mem.lift = b.round;
    ev.push({ t: 'log', text: `${last.name}, 떡을 맞췄다! 다음 쿵에 힘이 실린다.`, tone: 'good' });
  },

  dusk(b, ev, u) {
    const beats = beatsOf(b, u);
    if (beats.length === 0) return;
    const off = strayers(b, beats);
    if (off.length === 0) {
      gauge(ev, u, u.mem.gauge! + 1);
      if (u.mem.gauge! >= d.rounds) slump(ev, u, DOWN, d.falls, `쿵, 떡! ${counted(d.rounds)} 판을 맞췄다. ${josa(u.name, '이', '가')} 주저앉아 떡을 먹는다.`, true);
      else ev.push({ t: 'log', text: '쿵, 떡! 박자가 딱 맞았다.', tone: 'good' });
      return;
    }
    if (has(u, 'stun')) return;
    ev.push({ t: 'mobskill', uid: u.uid, skill: d.misses, targets: off.map((x) => x.uid) });
    for (const x of off) smite(b, ev, u, x, d.misses);
  },

  end(_b, ev, u) {
    if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 떡을 삼키고 떡메를 다시 들었다`)) gauge(ev, u, 0);
  },
});

/** 제 뜻대로 박자를 맡을 수 있는 사람인지 */
const minds = (x: Unit): boolean => canAct(x) && !has(x, 'charm');
/** 이번 턴에 부른 박자. 쿵이면 참이다 */
export const beatsOf = (b: Battle, u: Unit): boolean[] => (u.mem.beatAt === b.round && !u.mem.down ? Array.from({ length: u.mem.beats! }, (_, i) => (u.mem.score! & (1 << i)) !== 0) : []);

/** 박자를 짠다. 떡은 많아야 절반이고, 바로 앞의 박자와 같지 않다 */
function score(b: Battle, u: Unit, d: Beat, n: number): number {
  const full = (1 << n) - 1;
  const most = Math.max(1, Math.floor(n / 2));
  const seats = Array.from({ length: n }, (_, i) => i);
  const picks = (k: number): number[][] => (k === 0 ? [[]] : picks(k - 1).flatMap((had) => seats.filter((i) => i > (had.at(-1) ?? -1)).map((i) => [...had, i])));
  const roll = next(b.rng) * d.rests.reduce((a, x) => a + x, 0);
  let [k, sum] = [0, 0];
  while (k < d.rests.length - 1 && roll >= (sum += d.rests[k]!)) k++;
  const all = picks(Math.min(k, most)).map((list) => list.reduce((s, i) => s & ~(1 << i), full));
  const fresh = all.filter((s) => s !== u.mem.score || n !== u.mem.beats);
  // 고른 수로는 같은 박자밖에 없으면 떡을 하나 넣거나 뺀다
  return fresh.length > 0 ? pick(b.rng, fresh) : u.mem.score === full ? full & ~(1 << pick(b.rng, seats)) : full;
}

/** 이 명령들이면 박자를 맡을 차례. 되받아치려고 기다리는 사람도 한 박자를 맡고, 합격기는 두 사람이 잇달아 맡는다 */
export const drummers = (b: Battle, orders: Record<string, Order>): string[] => lineup(b, orders).filter((uid) => minds(unitOf(b, uid)));
/** 이 사람이 이 일을 하면 그 박자가 맞는지. 떡이면 치지 않아야 한다 */
export const keeps = (x: Unit, cmd: Command, hit: boolean): boolean => (assailants([{ uid: x.uid, cmd }]).length > 0 && !(cmd.kind === 'attack' && x.stance === 'counter')) === hit;
/** 제 박자를 틀린 사람들. 그새 굳어 나서지 못한 사람은 뺀다 */
function strayers(b: Battle, beats: readonly boolean[]): Unit[] {
  const hits = assailants(b.went);
  return living(b, 'ally').filter((x) => x.mem.beat && stepped(b, x) && beats[x.mem.beat - 1] !== undefined && hits.includes(x.uid) !== beats[x.mem.beat - 1]);
}
