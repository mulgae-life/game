import type { Moon } from '../../../data/kings';
import { josa } from '../../korean';
import type { Battle, BattleEvent, Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { held, setStatus } from '../state';
import { improvise, tick, type BossRule } from './rule';

/** 다음에 달빛이 비출 사람. 줄을 선 차례대로이고, 쓰러진 사람은 건너뛴다 */
export function nextLit(b: Battle, u: Unit): Unit | null {
  const list = b.units.filter((x) => x.side === 'ally');
  const order = list.map((_, i) => list[((u.mem.lit ?? -1) + 1 + i) % list.length]!);
  return order.find((x) => x.hp > 0 && !held(x)) ?? null;
}

/** 하늘이 바뀌면 모습도 바뀐다 */
function shade(ev: BattleEvent[], u: Unit, form: number): void {
  if (u.form === form) return;
  u.form = form;
  ev.push({ t: 'form', uid: u.uid, form });
}

/** 달빛이 비춘 사람을 노리는 왕. 비친 사람만 왕을 또렷이 보고 친다. 몇 턴마다 구름이 달을 가리면 아무도 비치지 않는다 */
export const moon = (d: Moon): BossRule => ({
  plan(b, ev, u) {
    takeStance(b, u);
    const cloudy = tick(u) % d.every === 0;
    const to = cloudy ? null : nextLit(b, u);
    Object.assign(u.mem, { dim: to ? d.dim : 0, bright: d.bright });
    shade(ev, u, to ? 0 : 1);
    if (!to) {
      improvise(b, u, d.moves);
      u.tell = { text: d.hint, tone: 'info' };
      ev.push({ t: 'log', text: d.clouds, tone: 'plain' });
      return;
    }
    u.mem.lit = b.units.filter((x) => x.side === 'ally').indexOf(to);
    // 턴을 시작하며 거는 것이라 0이면 이번 턴 동안 이어진다
    setStatus(ev, to, 'moonlit', 0);
    ev.push({ t: 'log', text: `달빛이 ${josa(to.name, '을', '를')} 비춘다`, tone: 'plain' });
    improvise(b, u, d.swoops);
    if (u.stance === 'counter') u.stance = 'normal';
    if (u.plan?.kind === 'skill' || u.plan?.kind === 'attack') u.plan.target = to.uid;
    u.tell = { text: '달빛을 따라간다', tone: 'warn', target: to.uid };
  },

  act: foeAct,
});
