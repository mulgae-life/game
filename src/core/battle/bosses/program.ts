import type { Program } from '../../../data/kings';
import { MOB_SKILLS } from '../../../data/skills';
import { josa } from '../../korean';
import { int, shuffle } from '../../rng';
import type { Battle, BattleEvent, Unit } from '../../types';
import { foeAct, foeTarget, takeStance } from '../foes';
import { elemOf } from '../skills';
import { hitters } from '../state';
import { getsUp, intend, lieDown, slump, type BossRule } from './rule';

/** 눈금 하나에 차례표를 통째로 적는다. 칸마다 한 자리씩이고, 맨 윗자리가 지금 하고 있는 칸이다 */
const BASE = 8;
/** 칸마다 적힌 것. 0이면 빠진 칸이고, 아니면 parts의 몇 번째인지를 1부터 센 것이다 */
export const sheetOf = (u: Pick<Unit, 'mem'>, d: Program): number[] => Array.from({ length: d.slots }, (_, i) => Math.floor((u.mem.gauge ?? 0) / BASE ** i) % BASE);
/** 지금 하고 있는 칸 */
export const stepOf = (u: Pick<Unit, 'mem'>, d: Program): number => Math.floor((u.mem.gauge ?? 0) / BASE ** d.slots);
const write = (sheet: readonly number[], step: number): number => sheet.reduce((n, x, i) => n + x * BASE ** i, step * BASE ** sheet.length);
/** 이 칸에서 할 일. 빠진 칸이면 없다 */
export const partAt = (u: Pick<Unit, 'mem'>, d: Program, step: number): Program['parts'][number] | undefined => d.parts[(sheetOf(u, d)[step] ?? 0) - 1];

/** 차례표를 고쳐 적는다. up은 다음 칸으로 넘어갔거나 새로 내건 것이고, 아니면 칸이 빠진 것이다 */
function post(ev: BattleEvent[], u: Unit, sheet: readonly number[], step: number, up: boolean): void {
  u.mem.gauge = write(sheet, step);
  ev.push({ t: 'gauge', uid: u.uid, now: u.mem.gauge, up });
}

/** 새 차례표. 가장 아픈 것은 첫 칸이 아닌 곳에 꼭 하나 들어간다 */
function deal(b: Battle, d: Program): number[] {
  const worst = d.parts.findIndex((p) => p.skill === d.worst) + 1;
  const sheet = shuffle(b.rng, d.parts.map((_, i) => i + 1).filter((n) => n !== worst)).slice(0, d.slots - 1);
  sheet.splice(int(b.rng, 1, d.slots - 1), 0, worst);
  return sheet;
}

/** 차례표를 보여 주고 그대로 움직이는 왕. 다 하면 태엽이 풀려 멎는다. 한 턴에 크게 맞으면 다음 칸이 빠지고, 번개를 맞으면 이번 칸을 건너뛴다 */
export const program = (d: Program): BossRule => ({
  begin(b, u) {
    u.mem.gauge = write(deal(b, d), 0);
  },

  plan(b, _ev, u) {
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    takeStance(b, u);
    const part = partAt(u, d, stepOf(u, d));
    if (!part) {
      Object.assign(u, { plan: { kind: 'idle' }, tell: { text: d.empty, tone: 'info' } });
      return;
    }
    const { reach } = MOB_SKILLS[part.skill];
    const target = reach === 'near' || reach === 'any' ? foeTarget(b, u, reach)?.uid : undefined;
    intend(u, part.skill, target, { text: part.name, tone: part.skill === d.worst ? 'warn' : 'info', target });
  },

  act: foeAct,

  after(b, ev, u, actor, cmd) {
    if (u.hp <= 0 || u.mem.down) return;
    const step = stepOf(u, d);
    const now = partAt(u, d, step);
    if (now && cmd && elemOf(cmd) === 'bolt' && u.plan?.kind === 'skill' && u.mem.acted !== b.round && hitters(b, u, true).includes(actor.uid)) {
      Object.assign(u, { plan: { kind: 'idle' }, tell: null });
      ev.push({ t: 'log', text: `번개에 태엽이 튀어 이번 칸의 ${josa(now.name, '을', '를')} 건너뛴다!`, tone: 'good' });
    }
    const next = partAt(u, d, step + 1);
    if (!next || u.mem.popped === b.round || (u.mem.struck ?? 0) < u.maxHp * d.pops) return;
    u.mem.popped = b.round;
    post(ev, u, sheetOf(u, d).map((n, i) => (i === step + 1 ? 0 : n)), step, false);
    ev.push({ t: 'log', text: `나사가 튕겨 나가 다음 칸의 ${josa(next.name, '이', '가')} 빠졌다!`, tone: 'good' });
  },

  dusk(_b, ev, u) {
    // 한 턴에 맞은 것만 센다
    u.mem.struck = 0;
    if (u.mem.down) return;
    const step = stepOf(u, d) + 1;
    if (step < d.slots) post(ev, u, sheetOf(u, d), step, true);
    else slump(ev, u, 0, d.winds, `${u.name}의 태엽이 다 풀렸다!`, true);
  },

  end(b, ev, u) {
    if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 태엽을 감고 새 차례표를 내걸었다`)) post(ev, u, deal(b, d), 0, true);
  },
});
