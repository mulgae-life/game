import type { Yarn } from '../../../data/kings';
import { STANCE_IDS } from '../../../data/skills';
import { josa } from '../../korean';
import { pick } from '../../rng';
import type { Battle, StanceId, Unit } from '../../types';
import { foeAct, shape, takeStance } from '../foes';
import { canAct, has, living, poised, seatOf, seated } from '../state';
import { turnOf } from '../turn';
import { gauge, getsUp, improvise, lieDown, slump, type BossRule } from './rule';

/** 털이 조금 풀린 모습과 다 풀린 모습 */
const WORN = 1;
const BARE = 2;

/** 이번 턴에 차례대로 짚은 두 사람. 짚지 않았으면 없다 */
export const threaded = (b: Battle, u: Unit): [Unit, Unit] | null => (u.mem.down || u.mem.asked !== b.round ? null : [seated(b, u.mem.first)!, seated(b, u.mem.second)!]);
/** 나선 차례에서 두 사람이 이 차례로 잇달아 있는지 */
export const adjoins = (order: readonly string[], [a, c]: readonly [Unit, Unit]): boolean => order.includes(a.uid) && order[order.indexOf(a.uid) + 1] === c.uid;

/** 자세만 바꿔서 잇달아 설 수 있는 짝 모두. 앞사람과 뒷사람의 번호다 */
export function pairsOf(b: Battle): [number, number][] {
  const crew = living(b, 'ally').filter((x) => canAct(x) && !has(x, 'charm'));
  const found = new Set<string>();
  /** 되받아치려고 기다리면 나선 것이 아니라 뺀다 */
  const poses = (x: Unit): readonly StanceId[] => (poised(x) ? STANCE_IDS.filter((s) => s !== 'counter') : ['normal']);
  const walk = (i: number, turns: { seat: number; at: number }[]): void => {
    const x = crew[i];
    if (x) {
      for (const s of poses(x)) walk(i + 1, [...turns, { seat: seatOf(b, x), at: turnOf(b, x, s) }]);
      return;
    }
    const line = [...turns].sort((a, c) => c.at - a.at);
    for (let n = 1; n < line.length; n++) found.add(`${line[n - 1]!.seat} ${line[n]!.seat}`);
  };
  walk(0, []);
  return [...found].sort().map((key) => key.split(' ').map(Number) as [number, number]);
}

/** 털실을 뜨는 왕. 짚은 두 사람이 그 차례로 잇달아 움직이면 털이 한 겹 풀린다. 다 풀리면 오들오들 떨다가 다시 뜬다 */
export const yarn = (d: Yarn): BossRule => {
  /** 털이 이만큼 남았을 때 덜 다치는 몫 */
  const wear = (u: Unit, coats: number): void => {
    if (coats > 0) u.mem.padded = (1 - d.wool) ** coats;
    else delete u.mem.padded;
  };
  return {
    // 짚은 차례를 운이 흔들지 않게 한다
    steady: true,

    begin(_b, u) {
      u.mem.gauge = d.coats;
      wear(u, d.coats);
    },

    plan(b, _ev, u) {
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      takeStance(b, u);
      improvise(b, u, d.moves);
      const all = pairsOf(b);
      const fresh = all.filter(([a, c]) => a !== u.mem.first || c !== u.mem.second);
      if (all.length === 0) return;
      const [first, second] = pick(b.rng, fresh.length > 0 ? fresh : all);
      Object.assign(u.mem, { first, second, asked: b.round });
      u.tell = { text: `${seated(b, first)!.name} 다음 ${seated(b, second)!.name}`, tone: 'info' };
    },

    act: foeAct,

    dusk(b, ev, u) {
      const pair = threaded(b, u);
      // 쓰러졌다가 일어난 사람도 실을 놓쳤다
      if (!pair || pair.some((x) => x.hp <= 0 || x.mem.felled === b.round) || living(b, 'ally').length === 0) return;
      if (!adjoins(b.went.map(({ uid }) => uid), pair)) {
        ev.push({ t: 'log', text: '차례가 어긋나 실이 이어지지 않았다', tone: 'plain' });
        return;
      }
      ev.push({ t: 'mobskill', uid: u.uid, skill: d.link, targets: pair.map((x) => x.uid) });
      gauge(ev, u, u.mem.gauge! - 1);
      wear(u, u.mem.gauge!);
      if (u.mem.gauge! > 0) {
        shape(ev, u, WORN);
        ev.push({ t: 'log', text: `실이 이어져 털이 한 겹 풀렸다. ${u.mem.gauge}겹 남았다.`, tone: 'good' });
      } else slump(ev, u, BARE, d.falls, `털이 다 풀렸다! ${josa(u.name, '이', '가')} 오들오들 떤다`, true);
    },

    end(_b, ev, u) {
      if (!u.mem.down || !getsUp(ev, u, `${josa(u.name, '이', '가')} 털을 새로 떠 입었다`)) return;
      gauge(ev, u, d.coats);
      wear(u, d.coats);
    },
  };
};
