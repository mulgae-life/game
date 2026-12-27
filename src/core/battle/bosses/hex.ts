import type { Hex } from '../../../data/kings';
import { STATUSES } from '../../../data/status';
import { josa } from '../../korean';
import type { BattleEvent, Unit } from '../../types';
import { lose } from '../damage';
import { foeAct, takeStance } from '../foes';
import { clearStatus, has, hitters, living, proof, setStatus } from '../state';
import { gauge, getsUp, improvise, lieDown, slump, type BossRule } from './rule';

/** 이 사람이 진 저주의 겹 */
export const borne = (x: Unit): number => (has(x, 'hexed') ? (x.mem.hexed ?? 1) : 0);

/** 저주를 여러 겹 진 왕. 때린 사람에게 한 겹씩 옮고, 겹마다 왕은 세지고 진 사람은 더 다친다. 쉬거나 씻으면 되돌아가며 왕을 다치게 하고, 하나도 남지 않으면 제정신이 들어 주저앉는다 */
export const hex = (d: Hex): BossRule => {
  /** 왕이 진 겹을 바꾼다. 절반 아래로 줄면 모습이 바뀐다 */
  const load = (ev: BattleEvent[], u: Unit, n: number): void => {
    gauge(ev, u, n);
    u.mem.louder = 1 + d.heavier * n;
    const form = n * 2 < d.layers ? 1 : 0;
    if (u.form === form) return;
    u.form = form;
    ev.push({ t: 'form', uid: u.uid, form });
  };
  return {
    begin(_b, u) {
      Object.assign(u.mem, { gauge: d.layers, louder: 1 + d.heavier * d.layers });
    },

    plan(b, _ev, u) {
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      takeStance(b, u);
      improvise(b, u, d.moves);
    },

    act: foeAct,

    after(b, ev, u, actor, cmd) {
      if (u.hp <= 0 || u.mem.down) return;
      const people = living(b, 'ally');
      if (cmd?.kind === 'rest') clearStatus(b, ev, actor, 'hexed');
      // 털어 내거나 씻은 저주와, 쓰러진 사람이 지고 있던 저주가 되돌아온다
      const back = d.layers - u.mem.gauge! - people.reduce((n, x) => n + borne(x), 0);
      if (back > 0) {
        load(ev, u, u.mem.gauge! + back);
        ev.push({ t: 'log', text: `저주 ${back}겹이 되돌아가 ${josa(u.name, '을', '를')} 할퀸다`, tone: 'good' });
        lose(b, ev, u, u.maxHp * d.backlash * back);
      }
      // 이번 턴에 왕을 때린 사람마다 한 번씩 옮는다
      for (const x of people) {
        if (u.hp <= 0 || u.mem.gauge === 0 || x.mem.tainted === b.round || !hitters(b, u).includes(x.uid)) continue;
        x.mem.tainted = b.round;
        setStatus(ev, x, 'hexed', Infinity);
        load(ev, u, u.mem.gauge! - 1);
        // 마지막 한 겹까지 덜었으면 다 못 지는 사람은 없다
        if (borne(x) < STATUSES.hexed.stacks || u.mem.gauge === 0) continue;
        // 다 못 지고 홀리면 지고 있던 것이 모두 왕에게 되돌아간다
        clearStatus(b, ev, x, 'hexed');
        load(ev, u, u.mem.gauge! + STATUSES.hexed.stacks);
        ev.push({ t: 'log', text: `${x.name}, 저주를 이기지 못했다!`, tone: 'bad' });
        if (!proof(x, 'charm')) setStatus(ev, x, 'charm', 1);
      }
      if (u.hp <= 0 || u.mem.gauge! > 0) return;
      for (const x of people) clearStatus(b, ev, x, 'hexed');
      slump(ev, u, 2, d.sane, `${josa(u.name, '이', '가')} 저주를 모두 덜고 제정신이 들었다!`, true);
    },

    end(_b, ev, u) {
      if (u.mem.down && getsUp(ev, u, `저주가 모두 되돌아와 ${josa(u.name, '을', '를')} 덮었다`)) load(ev, u, d.layers);
    },
  };
};
