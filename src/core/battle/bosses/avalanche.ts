import type { Avalanche } from '../../../data/kings';
import { josa } from '../../korean';
import type { BattleEvent, Command, Unit } from '../../types';
import { lose } from '../damage';
import { foeAct, takeStance } from '../foes';
import { elemOf } from '../skills';
import { held, living } from '../state';
import { blows, casts, gauge, getsUp, improvise, lieDown, slump, smite, type BossRule } from './rule';

/** 무너지기까지 더 쌓일 눈 */
export const snowLeft = (u: Unit, d: Avalanche): number => d.top - (u.mem.gauge ?? 0);
/** 이 일로 왕을 때리면 쌓이는 눈 */
export const snowBy = (d: Avalanche, cmd: Command | null): number => (cmd && elemOf(cmd) === 'fire' ? d.melts : d.packs);

/** 때릴수록 산에 눈이 쌓이는 왕. 넘치면 턴이 끝날 때 무너져 우리도 왕도 덮치고, 왕은 파묻힌다 */
export const avalanche = (d: Avalanche): BossRule => {
  const pile = (ev: BattleEvent[], u: Unit, n: number): void => gauge(ev, u, Math.min(d.top, u.mem.gauge! + n));
  return {
    begin(_b, u) {
      u.mem.gauge = 0;
    },

    plan(b, _ev, u) {
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      takeStance(b, u);
      improvise(b, u, d.moves);
      if (casts(u, d.stomp)) u.tell = { text: '발을 구르려 한다', tone: 'warn' };
    },

    act(b, ev, u) {
      const stomps = casts(u, d.stomp);
      foeAct(b, ev, u);
      if (stomps && u.hp > 0) pile(ev, u, d.heaps);
    },

    after(b, ev, u, _actor, cmd) {
      const fresh = blows(b, u);
      if (u.hp <= 0 || u.mem.down) return;
      for (const x of fresh) {
        // 되받아친 뒤에 불로 때리면 모자란 만큼만 더 쌓는다
        const was = x.mem.snowed === b.round ? x.mem.heaped! : 0;
        const n = Math.max(was, snowBy(d, cmd));
        Object.assign(x.mem, { snowed: b.round, heaped: n });
        if (n > was) pile(ev, u, n - was);
      }
    },

    dusk(b, ev, u) {
      if (u.mem.down || snowLeft(u, d) > 0) return;
      const all = living(b, 'ally').filter((x) => !held(x));
      ev.push({ t: 'act', uid: u.uid }, { t: 'log', text: '산에 쌓인 눈이 한꺼번에 무너져 내린다!', tone: 'bad' }, { t: 'mobskill', uid: u.uid, skill: d.slide, targets: all.map((x) => x.uid) });
      // 수비로 받으면 버틴다는 약속이 운에 깨지지 않게 한다
      for (const x of all) smite(b, ev, u, x, d.slide, { crit: false });
      lose(b, ev, u, u.maxHp * d.crash);
      if (u.hp > 0) slump(ev, u, 0, d.buried, `${josa(u.name, '이', '가')} 눈에 파묻혔다!`, true);
    },

    end(_b, ev, u) {
      if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 눈을 털고 일어났다`)) gauge(ev, u, 0);
    },
  };
};
