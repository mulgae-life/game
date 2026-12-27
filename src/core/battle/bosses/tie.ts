import type { Tie } from '../../../data/kings';
import { STATUSES, STATUS_IDS, lendable } from '../../../data/status';
import { josa } from '../../korean';
import { pick } from '../../rng';
import type { Battle, BattleEvent, StatusId, Unit } from '../../types';
import { lose, mend } from '../damage';
import { foeAct, foeTarget, takeStance } from '../foes';
import { around, clearStatus, has, hitters, living, setStatus } from '../state';
import { casts, getsUp, improvise, intend, lieDown, pounce, slump, tick, type BossRule } from './rule';

/** 한 실에 묶인 두 사람 */
export const knotted = (b: Battle): Unit[] => living(b, 'ally').filter((x) => has(x, 'tied'));
/** 이 사람과 한 실에 묶인 사람 */
export const tiedTo = (b: Battle, u: Unit): Unit | undefined => (has(u, 'tied') ? knotted(b).find((x) => x.uid !== u.uid) : undefined);
const LENT = STATUS_IDS.filter(lendable);
/** 달라진 것을 재려고 지금의 체력과 좋은 상태를 적어 둔다 */
const note = (list: readonly Unit[]): void => {
  for (const x of list) Object.assign(x.mem, { knot: x.hp, blessed: LENT.reduce((n, s, i) => n | (has(x, s) ? 1 << i : 0), 0) });
};
/** 적어 둔 뒤로 달라진 체력과 새로 얻은 좋은 상태 */
const news = (x: Unit): { from: Unit; n: number; gains: StatusId[] } => ({ from: x, n: x.hp - x.mem.knot!, gains: LENT.filter((s, i) => has(x, s) && !(x.mem.blessed! & (1 << i))) });

/** 한 사람에게 벌어진 일을 다른 사람도 겪는다. 나눠 다치는 것만으로 쓰러지지는 않는다 */
function share(b: Battle, ev: BattleEvent[], [a, c]: [Unit, Unit]): void {
  // 먼저 둘 다 재고 나서 나눈다. 나눠 받은 것을 다시 나누지 않는다
  const [mine, yours] = [news(a), news(c)];
  for (const [x, { from, n, gains }] of [[a, yours], [c, mine]] as const) {
    if (n < 0 && !has(x, 'vajra')) lose(b, ev, x, -n * STATUSES.tied.by, 'hit', false);
    else if (n > 0) mend(ev, x, n, { by: from.uid });
    for (const s of gains) if (!has(x, s)) setStatus(ev, x, s, from.status[s]! - 1);
  }
  note([a, c]);
}

/** 두 사람을 한 실로 묶는 왕. 묶인 동안에는 한 사람이 다치거나 낫거나 북돋우면 다른 사람도 함께 겪는다. 묶인 둘이 한 턴에 함께 때리면 실이 끊겨 왕이 엉킨다 */
export const tie = (d: Tie): BossRule => {
  const untie = (b: Battle, ev: BattleEvent[], u: Unit): void => {
    for (const x of knotted(b)) clearStatus(b, ev, x, 'tied');
    u.mem.knots = 0;
  };
  return {
    plan(b, _ev, u) {
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      takeStance(b, u);
      // 굳어서 던지지 못했으면 다음 턴에 다시 던진다
      if (tick(u) >= d.every && around(b, 'ally').length > 1) {
        u.stance = 'normal';
        const target = foeTarget(b, u, 'any')?.uid;
        intend(u, d.knot, target, { text: d.hint, tone: 'warn', target });
        return;
      }
      improvise(b, u, d.moves);
    },

    act(b, ev, u) {
      const { plan } = u;
      if (!casts(u, d.knot)) {
        foeAct(b, ev, u);
        return;
      }
      ev.push({ t: 'act', uid: u.uid });
      u.mem.clock = 0;
      const got = pounce(b, ev, u, d.knot, { want: plan?.kind === 'skill' ? plan.target : undefined, sure: true });
      if (!got || got.erased) return;
      const { to } = got;
      const others = around(b, 'ally').filter((x) => x.uid !== to.uid);
      if (to.hp <= 0 || u.hp <= 0 || others.length === 0) return;
      const two = [to, pick(b.rng, others)];
      // 앞의 실이 남아 있으면 누가 누구와 묶였는지 알 수 없다
      untie(b, ev, u);
      for (const x of two) setStatus(ev, x, 'tied', d.turns);
      note(two);
      u.mem.knots = 1;
      // 묶기 전에 때린 것은 치지 않는다
      b.landed = b.landed.filter((x) => x.to !== u.uid);
      ev.push({ t: 'log', text: `${josa(two[0]!.name, '과', '와')} ${josa(two[1]!.name, '이', '가')} 붉은 실로 묶였다`, tone: 'bad' });
    },

    after(b, ev, u) {
      if (!u.mem.knots) return;
      const [a, c] = knotted(b);
      if (!a || !c) {
        untie(b, ev, u);
        return;
      }
      share(b, ev, [a, c]);
      if (u.hp <= 0 || ![a, c].every((x) => x.hp > 0 && hitters(b, u).includes(x.uid))) return;
      untie(b, ev, u);
      slump(ev, u, 0, d.tangled, `실이 툭 끊어져 ${josa(u.name, '이', '가')} 제 실에 엉켰다!`, true);
    },

    end(_b, ev, u) {
      if (u.mem.down) getsUp(ev, u, `${josa(u.name, '이', '가')} 엉킨 실을 풀고 일어났다`);
    },
  };
};
