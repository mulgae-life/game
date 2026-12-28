import type { Hands } from '../../../data/kings';
import { josa } from '../../korean';
import { chance, int } from '../../rng';
import type { Battle, StanceId } from '../../types';
import { beats, handNo, handOf } from '../damage';
import { foeAct, shape } from '../foes';
import { poised, unitOf } from '../state';
import { casts, gauge, getsUp, intend, lieDown, slump, type BossRule } from './rule';

/** 져서 돌아앉은 모습. 그 앞의 셋은 손의 차례와 같다 */
const SULK = 3;

/** 이번 턴에 자세를 고를 수 있던 사람 수와, 나선 차례대로 낸 자세. 나서고 쓰러진 사람의 것도 센다 */
function shown(b: Battle): { crew: number; given: StanceId[] } {
  const crew = b.line.filter((uid) => unitOf(b, uid).mem.posed === b.round);
  return { crew: crew.length, given: b.went.filter(({ uid }) => crew.includes(uid)).map(({ uid }) => unitOf(b, uid).stance) };
}

/** 자세가 이대로면 누가 한 판을 따는지. 우리면 1, 왕이면 -1, 아무도 crew의 절반을 넘기지 못하면 0이다 */
export function takes(d: Hands, at: number, given: readonly StanceId[], crew = given.length): 1 | 0 | -1 {
  const [won, lost] = [1, -1].map((want) => given.filter((s) => beats(d, handNo(d, s), at) === want).length);
  return won! * 2 > crew ? 1 : lost! * 2 > crew ? -1 : 0;
}

/** 자세가 이대로면 왕이 다음 턴에 낼 손. 가장 많이 나온 손이고, 같으면 나중에 움직인 사람의 손이다. 아무도 내지 않았으면 -1이라 운에 맡긴다 */
export function echoed(d: Hands, given: readonly StanceId[]): number {
  const hands = given.map((s) => handNo(d, s)).filter((n) => n >= 0);
  const count = (n: number): number => hands.filter((x) => x === n).length;
  return hands.reduce((best, n) => (best < 0 || count(n) >= count(best) ? n : best), -1);
}

/** 가위바위보를 하는 왕. 자세가 곧 손이고, 지난 턴에 우리가 가장 많이 낸 손을 그대로 낸다 */
export const hands = (d: Hands): BossRule => ({
  begin(_b, u) {
    Object.assign(u.mem, { gauge: 0, lost: 0 });
  },

  plan(b, ev, u) {
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    u.stance = 'normal';
    if (u.mem.gloats) {
      shape(ev, u, 0);
      intend(u, d.gloat, undefined, { text: d.hint, tone: 'warn' });
      return;
    }
    const at = u.mem.next ? u.mem.next - 1 : int(b.rng, 0, d.hands.length - 1);
    delete u.mem.next;
    const { pose, name, skill } = d.hands[at]!;
    Object.assign(u.mem, { hand: at, handAt: b.round });
    shape(ev, u, at);
    if (poised(u)) u.stance = pose;
    u.tell = { text: `${josa(name, '을', '를')} 낸다`, tone: 'info' };
    if (chance(b.rng, d.often)) intend(u, skill, undefined, u.tell);
    else u.plan = { kind: 'attack' };
  },

  act(b, ev, u) {
    // 굳어서 덮치지 못했으면 다음 턴으로 미룬다
    if (casts(u, d.gloat)) delete u.mem.gloats;
    foeAct(b, ev, u);
  },

  dusk(b, ev, u) {
    const at = handOf(b, u);
    if (at < 0) return;
    const { crew, given } = shown(b);
    const next = echoed(d, given);
    if (next >= 0) u.mem.next = next + 1;
    const out = takes(d, at, given, crew);
    if (out === 0) return;
    const [mine, theirs] = [u.mem.gauge! + Number(out > 0), u.mem.lost! + Number(out < 0)];
    const over = mine >= d.rounds || theirs >= d.rounds;
    u.mem.lost = over ? 0 : theirs;
    ev.push({ t: 'log', text: out > 0 ? `우리가 한 판을 땄다. ${mine} 대 ${theirs}.` : `${josa(u.name, '이', '가')} 한 판을 땄다. ${mine} 대 ${theirs}.`, tone: out > 0 ? 'good' : 'bad' });
    if (over) delete u.mem.next;
    if (mine >= d.rounds) slump(ev, u, SULK, d.falls, `${josa(u.name, '이', '가')} 졌다! 삐쳐서 돌아앉는다.`, true);
    else if (theirs >= d.rounds) u.mem.gloats = 1;
    gauge(ev, u, over ? 0 : mine);
  },

  end(_b, ev, u) {
    if (u.mem.down) getsUp(ev, u, `${josa(u.name, '이', '가')} 한 번 더 하자며 돌아앉았다`);
  },
});

/** 이 손을 이기는 자세 */
export const beater = (d: Hands, at: number): StanceId => d.hands[(at + d.hands.length - 1) % d.hands.length]!.pose;
