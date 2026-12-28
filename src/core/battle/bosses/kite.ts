import type { Kite } from '../../../data/kings';
import { josa, subject } from '../../korean';
import { pick } from '../../rng';
import type { Battle, StanceId, Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { stun } from '../heroes';
import { canAct, has, living, poised, unitOf } from '../state';
import { casts, gauge, getsUp, improvise, intend, lieDown, slump, type BossRule } from './rule';

/** 이번 턴에 부는 바람. 왕이 굳거나 무너졌거나 바람이 멎었으면 없다 */
export const windOf = (b: Battle, u: Unit, d: Kite): Kite['winds'][number] | null => (u.mem.down || !canAct(u) || u.mem.blown !== b.round ? null : d.winds[u.mem.wind!]!);
/** 이 자세들이 당기는 칸 */
export const pullOf = (poses: readonly StanceId[]): number => poses.reduce((n, s) => n + (s === 'assault' ? 1 : s === 'guard' ? -1 : 0), 0);
/** 줄이 이 칸에 오면 벌어지는 일 */
export const fateOf = (d: Kite, at: number): 'snap' | 'reel' | 'sweet' | null => (at >= d.top ? 'snap' : at <= 0 ? 'reel' : at >= d.sweet[0] && at <= d.sweet[1] ? 'sweet' : null);

const signed = (n: number): string => (n > 0 ? `+${n}` : `${n}`);

/** 연을 날리는 왕. 바람과 자세를 더해 줄이 당겨지고 늦춰진다. 가운데를 이어서 지키면 제 줄에 감긴다 */
export const kite = (d: Kite): BossRule => {
  /** 자세를 고를 수 있는 사람들이 이 바람을 받아 가운데로 갈 수 있는지 */
  const reaches = (at: number, able: number): boolean => at + able >= d.sweet[0] && at - able <= d.sweet[1];
  const loosen = (u: Unit): void => {
    u.mem.held = 0;
    delete u.mem.soft;
  };
  return {
    begin(_b, u) {
      u.mem.gauge = d.start;
    },

    plan(b, _ev, u) {
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      if (u.mem.snapped) {
        u.stance = 'normal';
        intend(u, d.snap, undefined, { text: d.hint, tone: 'warn' });
        return;
      }
      takeStance(b, u);
      improvise(b, u, d.moves);
      const able = living(b, 'ally').filter(poised).length;
      const winds = d.winds.map((_, i) => i).filter((i) => (b.round > 1 || Math.abs(d.winds[i]!.by) < 2) && reaches(u.mem.gauge! + d.winds[i]!.by, able));
      if (able === 0 || winds.length === 0) {
        u.tell = { text: '바람이 멎었다', tone: 'info' };
        return;
      }
      Object.assign(u.mem, { wind: pick(b.rng, winds), blown: b.round });
      const { by, name } = d.winds[u.mem.wind!]!;
      u.tell = { text: by === 0 ? name : `${signed(by)} ${name}`, tone: Math.abs(by) > 1 ? 'warn' : 'info' };
    },

    act(b, ev, u) {
      const falls = casts(u, d.snap);
      foeAct(b, ev, u);
      if (falls) u.mem.snapped = 0;
    },

    dusk(b, ev, u) {
      const wind = windOf(b, u, d);
      const here = living(b, 'ally');
      // 바람이 멎었거나 왕이 굳은 턴에는 줄도, 이어서 지킨 수도 그대로다
      if (!wind || here.length === 0) return;
      const at = u.mem.gauge! + wind.by + pullOf(here.map((x) => x.stance));
      const fate = fateOf(d, at);
      if (fate === 'sweet') {
        gauge(ev, u, at);
        u.mem.held = (u.mem.held ?? 0) + 1;
        if (u.mem.held < d.holds) {
          u.mem.soft = d.soft;
          ev.push({ t: 'log', text: `줄이 팽팽하다. ${u.mem.held}턴째 버텼다.`, tone: 'good' });
          return;
        }
        loosen(u);
        slump(ev, u, 1, d.falls, `${josa(u.name, '이', '가')} 제 줄에 칭칭 감겼다!`, true);
        return;
      }
      loosen(u);
      gauge(ev, u, fate ? d.start : at);
      if (fate === 'snap') {
        u.mem.snapped = 1;
        ev.push({ t: 'log', text: '너무 당겨 줄이 끊겼다! 곧 내리꽂힌다', tone: 'bad' });
      }
      if (fate !== 'reel') return;
      const last = b.went.map(({ uid }) => unitOf(b, uid)).filter((x) => x.hp > 0).at(-1);
      ev.push({ t: 'log', text: `너무 늦춰 줄이 감겼다${last ? `! ${subject(last.name)} 휘감긴다` : ''}`, tone: 'bad' });
      if (!last) return;
      ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: d.reeled, targets: [last.uid] });
      if (has(last, 'vajra')) ev.push({ t: 'block', uid: last.uid });
      else stun(ev, last, 1);
    },

    end(_b, ev, u) {
      if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 줄을 풀고 다시 떠올랐다`)) gauge(ev, u, d.start);
    },
  };
};
