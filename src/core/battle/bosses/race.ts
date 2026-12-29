import type { Race } from '../../../data/kings';
import { josa } from '../../korean';
import { chance } from '../../rng';
import type { Battle, Unit } from '../../types';
import { stepped } from '../deeds';
import { foeAct, shape, takeStance } from '../foes';
import { has, living } from '../state';
import { turnOf } from '../turn';
import { casts, gauge, getsUp, improvise, intend, lieDown, slump, type BossRule } from './rule';

/** 숨을 고르는 모습과 뻗은 모습 */
const FORMS = { rest: 1, down: 2 };
/** 같은 걸음은 이만큼의 턴까지만 이어진다 */
const STRIDE = 2;

/** 먼저 뛰는 왕. 뒤에 있던 사람이 먼저 움직여 제쳐야 따라잡는다. 앞에 나선 사람은 한 번 뒤처져야 다시 제칠 수 있다 */
export const race = (d: Race): BossRule => ({
  // 앞뒤를 운이 가르지 않게 한다
  steady: true,

  begin(_b, u) {
    u.mem.gauge = d.starts;
  },

  // 누가 도중에 얼려도 이번 턴의 차례는 그대로다. 예상 피해가 그것을 읽는다
  opens(b, u) {
    Object.assign(u.mem, { setOff: turnOf(b, u, u.stance), setOffAt: b.round });
  },

  plan(b, ev, u) {
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    const laps = u.mem.gauge! >= d.far;
    const { sprint = 0, strides = 0 } = u.mem;
    // 첫 턴과 한 바퀴 도는 턴에는 앞의 걸음과 상관없이 내달린다
    const dashes = laps || b.round === 1 || strides === 0 || (strides >= STRIDE ? sprint === 0 : chance(b.rng, 0.5));
    Object.assign(u.mem, { sprint: Number(dashes), strides: Number(dashes) === sprint && strides > 0 ? strides + 1 : 1, pace: dashes ? d.dash : d.rest, paceAt: b.round });
    takeStance(b, u);
    shape(ev, u, dashes ? 0 : FORMS.rest);
    if (laps) {
      intend(u, d.laps, undefined, { text: d.says.laps, tone: 'warn' });
      return;
    }
    improvise(b, u, d.moves);
    u.tell = { text: dashes ? d.says.dash : d.says.rest, tone: dashes ? 'warn' : 'info' };
  },

  act(b, ev, u) {
    if (casts(u, d.laps) && passersOf(b, u).length > 0) {
      ev.push({ t: 'act', uid: u.uid }, { t: 'log', text: `${josa(u.name, '이', '가')} 제친 사람을 보고 헛돌았다!`, tone: 'good' });
      return;
    }
    foeAct(b, ev, u);
  },

  after(b, ev, u, actor, cmd) {
    if (u.mem.down || actor.side !== 'ally' || has(actor, 'charm')) return;
    const who = cmd?.kind === 'combo' ? living(b, 'ally').filter((x) => x === actor || x.uid === cmd.mate) : [actor];
    if (u.mem.passed === b.round) return;
    for (const x of who) x.mem.led = b.round;
    const past = who.filter((x) => x.mem.fore !== 1);
    if (past.length > 0) ev.push({ t: 'log', text: `${past.map((x) => x.name).join(', ')}, ${josa(u.name, '을', '를')} 제쳤다!`, tone: 'good' });
  },

  dusk(b, ev, u) {
    if (u.mem.down) return;
    const [crew, past] = [crewOf(b), passersOf(b, u).length];
    const back = crew.length === 1 && crew[0]!.mem.fore === 1 && crew[0]!.mem.led !== b.round;
    for (const x of living(b, 'ally')) x.mem.fore = Number(x.mem.led === b.round);
    if (crew.length === 0) return;
    const lapped = casts(u, d.laps);
    const at = lapped ? d.starts : u.mem.gauge! + strideOf(d, past, crew.length, back);
    gauge(ev, u, Math.max(0, Math.min(d.far, at)));
    if (lapped || u.mem.gauge! > 0) return;
    slump(ev, u, FORMS.down, d.falls, `다 따라잡았다! ${josa(u.name, '이', '가')} 숨이 차서 뻗었다.`, true);
  },

  end(b, ev, u) {
    if (!u.mem.down || !getsUp(ev, u, `${josa(u.name, '이', '가')} 벌떡 일어나 다시 앞서 달린다`)) return;
    gauge(ev, u, d.starts);
    for (const x of living(b, 'ally')) x.mem.fore = 0;
  },
});

/** 이번 턴에 함께 뛴 사람들. 굳어 있던 사람은 뛰지 않은 것이다 */
const crewOf = (b: Battle): Unit[] => living(b, 'ally').filter((x) => stepped(b, x));
/** 이번 턴에 왕을 제친 사람들. 뒤에 있다가 먼저 움직인 사람이다 */
export const passersOf = (b: Battle, u: Unit): Unit[] => (u.mem.down ? [] : living(b, 'ally').filter((x) => x.mem.led === b.round && x.mem.fore !== 1));
/** 이만큼 제쳤을 때 거리가 달라지는 칸. 혼자 뛰는 사람이 다시 제치려고 뒤로 빠진(back) 턴에는 벌어지지 않는다 */
export const strideOf = (d: Race, past: number, crew: number, back = false): -1 | 0 | 1 => (past === 0 ? (back ? 0 : 1) : past >= Math.ceil(crew * d.crew) ? -1 : 0);
