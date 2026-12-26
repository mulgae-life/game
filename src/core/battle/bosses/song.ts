import type { Song } from '../../../data/kings';
import { STANCES } from '../../../data/skills';
import { josa } from '../../korean';
import type { Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { around } from '../state';
import { gauge, getsUp, improvise, lieDown, slump, tick, type BossRule } from './rule';

/** 지금 울리는 박자가 몇 번째인지 */
const nthOf = (u: Unit, d: Song): number => ((u.mem.clock ?? 1) - 1) % d.beats.length;
/** 지금 울리는 박자. 흥에 겨운 동안에는 없다 */
export const beatOf = (u: Unit, d: Song): Song['beats'][number] | null => (u.form === 1 ? null : d.beats[nthOf(u, d)]!);

/** 장단을 되풀이하는 왕. 모두가 박자에 맞는 자세를 잡으면 흥이 오르고, 다 차면 넋을 놓고 춤춘다. 아무도 맞추지 않으면 목청이 커진다 */
export const song = (d: Song): BossRule => ({
  begin(_b, u) {
    Object.assign(u.mem, { gauge: 0, louder: 1 });
  },

  plan(b, ev, u) {
    if (u.form === 1) {
      lieDown(u, d.down);
      return;
    }
    tick(u);
    ev.push({ t: 'beat', uid: u.uid, nth: nthOf(u, d) });
    const beat = beatOf(u, d)!;
    takeStance(b, u);
    improvise(b, u, beat.moves);
    u.tell = { text: `${beat.word}! ${STANCES[beat.stance].name}`, tone: 'warn' };
  },

  act: foeAct,

  end(b, ev, u) {
    if (u.form === 1) {
      if (getsUp(ev, u, `${josa(u.name, '이', '가')} 갓을 고쳐 쓰고 목청을 가다듬는다`)) gauge(ev, u, 0);
      return;
    }
    const { stance } = beatOf(u, d)!;
    // 이번 턴에 일어난 사람은 자세를 고르지 못했으므로 세지 않는다
    const band = around(b, 'ally').filter((x) => !ev.some((e) => e.t === 'revive' && e.uid === x.uid));
    const kept = band.filter((x) => x.stance === stance).length;
    if (kept === 0) {
      const most = 1 + d.louder * d.most;
      if (u.mem.louder! < most) ev.push({ t: 'log', text: `아무도 장단을 맞추지 않는다. ${josa(u.name, '이', '가')} 목청을 높인다.`, tone: 'bad' });
      u.mem.louder = Math.min(most, u.mem.louder! + d.louder);
      return;
    }
    if (kept < band.length) return;
    gauge(ev, u, u.mem.gauge! + 1);
    ev.push({ t: 'log', text: '모두 장단을 맞췄다! 흥이 한 칸 오른다', tone: 'good' });
    if (u.mem.gauge! < d.joy) return;
    u.mem.louder = 1;
    slump(ev, u, 1, d.trance, `${josa(u.name, '이', '가')} 흥에 겨워 넋을 놓고 춤춘다!`);
  },
});
