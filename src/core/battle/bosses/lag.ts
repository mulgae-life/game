import type { Lag } from '../../../data/kings';
import { josa } from '../../korean';
import { weighted } from '../../rng';
import type { Battle, Unit } from '../../types';
import { foeAct, foeTarget, shape } from '../foes';
import { ratio, reachable, seatOf, seated } from '../state';
import { gauge, getsUp, intend, lieDown, pounce, slump, type BossRule } from './rule';

/** 하려는 일. 겨눈 사람이 있으면 그 자리 번호까지 적는다. 번호는 1부터 센다 */
interface Deed {
  act: number;
  who: number;
}
/** 이번 턴에 하는 일과, 다음 턴과 그다음 턴에 할 일. 0이면 아직 없다 */
const noted = ({ mem }: Unit, when: 'now' | 'next' | 'far'): Deed => ({ act: mem[when] ?? 0, who: mem[`${when}Who`] ?? 0 });
const jot = (u: Unit, when: 'now' | 'next' | 'far', { act, who }: Deed): void => void Object.assign(u.mem, { [when]: act, [`${when}Who`]: who });
const NONE: Deed = { act: 0, who: 0 };

/** 이번 턴에 실제로 하는 일 */
export const doing = (u: Unit, d: Lag): Lag['acts'][number] | undefined => d.acts[noted(u, 'now').act - 1];
/** 머리 위에 띄우는 말. 아직 하지 않은 일이다 */
const says = (b: Battle, d: Lag, { act, who }: Deed): string => `${seated(b, who)?.name ?? ''}${d.acts[act - 1]!.says}`;

/** 한 박자 늦는 왕. 머리 위에는 다음에 할 일이 뜨고, 이번 턴에는 전에 뜬 대로 움직인다. 겨눈 사람이 수비로 받아 내면 오류가 쌓이고, 다 쌓이면 멎는다 */
export const lag = (d: Lag): BossRule => ({
  begin(_b, u) {
    u.mem.gauge = 0;
  },

  plan(b, ev, u) {
    delete u.mem.soft;
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    // 전에 띄운 것이 없으면 하던 일을 되풀이한다
    const due = noted(u, 'next');
    if (due.act > 0) jot(u, 'now', due);
    const open = reachable(b, u, 'any').length > 0;
    const act = Number(weighted(b.rng, Object.fromEntries(d.acts.map((a, i) => [i + 1, a.aims && !open ? 0 : a.weight]))));
    const to = d.acts[act - 1]!.aims ? foeTarget(b, u, 'any') : null;
    const fresh: Deed = { act, who: to ? seatOf(b, to) : 0 };
    const slow = ratio(u) < d.late;
    jot(u, 'next', slow ? noted(u, 'far') : fresh);
    jot(u, 'far', slow ? fresh : NONE);
    const now = doing(u, d);
    shape(ev, u, now?.form ?? 0);
    if (now?.takes) u.mem.soft = now.takes;
    u.stance = 'normal';
    u.plan = { kind: 'idle' };
    if (now?.skill) intend(u, now.skill, seated(b, noted(u, 'now').who)?.uid);
    u.tell = { text: says(b, d, fresh), tone: 'warn' };
  },

  act(b, ev, u) {
    if (u.mem.down) return;
    const now = doing(u, d);
    if (!now) ev.push({ t: 'log', text: `${u.name}, ${d.hint}이다`, tone: 'plain' });
    if (!now?.aims || u.plan?.kind !== 'skill') {
      foeAct(b, ev, u);
      return;
    }
    ev.push({ t: 'act', uid: u.uid });
    const got = pounce(b, ev, u, now.skill!, { want: u.plan.target });
    if (!got?.braced || u.hp <= 0) return;
    gauge(ev, u, u.mem.gauge! + 1);
    ev.push({ t: 'log', text: `${josa(got.to.name, '이', '가')} 받아 내자 오류가 하나 쌓였다`, tone: 'good' });
    if (u.mem.gauge! < d.errors) return;
    if (got.to.hp > 0) got.hit.note = 'stuck';
    slump(ev, u, d.hangs.form, d.hangs.turns, `${josa(u.name, '이', '가')} 응답하지 않는다!`, true);
  },

  end(_b, ev, u) {
    if (!u.mem.down || !getsUp(ev, u, `${josa(u.name, '이', '가')} 정신을 차렸다`)) return;
    gauge(ev, u, 0);
    for (const when of ['now', 'next', 'far'] as const) jot(u, when, NONE);
  },
});
