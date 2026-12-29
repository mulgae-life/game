import type { Toll } from '../../../data/kings';
import { josa } from '../../korean';
import { pick } from '../../rng';
import type { Battle, Deed, Unit } from '../../types';
import { foeAct, shape, takeStance } from '../foes';
import { canAct, living, reachable, seatOf, seated } from '../state';
import { gauge, getsUp, improvise, lieDown, pounce, slump, type BossRule } from './rule';

/** 떡을 물고 있는 모습과 주저앉은 모습 */
const FORMS = { full: 1, down: 2 };

/** 떡을 찾는 왕. 맨 나중에 움직여 부른 만큼 받아먹고, 받아먹을수록 다음에 더 부른다. 모자라면 짚은 사람을 덮친 뒤 받아먹은 수만큼의 턴 동안 주저앉는다 */
export const toll = (d: Toll): BossRule => ({
  begin(_b, u) {
    Object.assign(u.mem, { gauge: 0, looms: 1 });
  },

  plan(b, ev, u) {
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    takeStance(b, u);
    shape(ev, u, u.mem.gauge! > 0 ? FORMS.full : 0);
    improvise(b, u, d.moves);
    const crew = living(b, 'ally').filter(canAct);
    const open = reachable(b, u, 'any');
    const fresh = open.filter((x) => seatOf(b, x) !== u.mem.pawed);
    const to = open.length > 0 ? pick(b.rng, fresh.length > 0 ? fresh : open) : undefined;
    // 줄 사람이 짚인 사람뿐이면 그 사람의 떡도 받는다
    const givers = crew.filter((x) => x !== to).length;
    const calls = Math.min(d.most, Math.max(1, givers), u.mem.gauge! + 1);
    Object.assign(u.mem, { pawed: to ? seatOf(b, to) : 0, own: Number(givers === 0), calls, callAt: to ? b.round : 0 });
    if (to && (u.plan?.kind === 'attack' || u.plan?.kind === 'skill')) u.plan.target = to.uid;
    if (to) u.tell = { text: `떡 ${COUNTS[calls]} 개!`, tone: 'warn', target: to.uid };
  },

  // 굳은 턴에는 움직이지 못해, 받지도 덮치지도 않고 받아먹은 수가 그대로 남는다
  act(b, ev, u) {
    const calls = callOf(b, u);
    if (!calls) {
      foeAct(b, ev, u);
      return;
    }
    if (givenTo(b, u, b.went).length >= calls) {
      gauge(ev, u, Math.min(d.most, u.mem.gauge! + 1));
      shape(ev, u, FORMS.full);
      ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 떡 ${COUNTS[calls]} 개를 받아먹었다`, tone: 'good' });
      foeAct(b, ev, u);
      return;
    }
    ev.push({ t: 'log', text: '떡이 모자란다. 어흥!', tone: 'bad' });
    pounce(b, ev, u, d.pounce, { want: seated(b, u.mem.pawed)?.uid });
    const turns = u.mem.gauge!;
    if (turns > 0 && u.hp > 0) slump(ev, u, FORMS.down, turns, `${josa(u.name, '이', '가')} 떡이 얹혀 무릎이 풀렸다!`, true);
  },

  end(_b, ev, u) {
    if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 무릎을 털고 일어나 또 떡을 찾는다`)) gauge(ev, u, 0);
  },
});

/** 떡을 세는 말 */
export const COUNTS = ['', '한', '두', '세'];
/** 이번 턴에 부른 떡의 수. 부르지 않았으면 0이다 */
export const callOf = (b: Battle, u: Unit): number => (u.mem.callAt === b.round && !u.mem.down ? u.mem.calls! : 0);
/** 이 일들 가운데 떡이 되는 것을 한 사람들. 짚인 사람 말고, 쉬거나 물건을 쓴 사람이다. 줄 사람이 짚인 사람뿐이었으면 그 사람도 준다 */
export function givenTo(b: Battle, u: Unit, went: readonly Deed[]): string[] {
  const paw = seated(b, u.mem.pawed)?.uid;
  return went.filter(({ uid, cmd }) => (cmd.kind === 'rest' || cmd.kind === 'item') && (u.mem.own === 1 || uid !== paw)).map(({ uid }) => uid);
}
