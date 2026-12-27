import type { Stars } from '../../../data/kings';
import { COMBOS, COMBO_IDS, SKILLS } from '../../../data/skills';
import { josa } from '../../korean';
import type { Battle, BattleEvent, Command, StanceId, Unit } from '../../types';
import { lose } from '../damage';
import { foeAct, takeStance } from '../foes';
import { canAct, moveNo } from '../state';
import { blows, gauge, getsUp, improvise, lieDown, slump, type BossRule } from './rule';

/** 합격기에는 기술과 겹치지 않는 번호를 매긴다 */
const COMBO_NO = 900;
/** 이 일로 왕을 때릴 때 켜지는 별의 번호. 때리는 일이 아니면 0이다 */
export function starOf(cmd: Command, stance: StanceId): number {
  if (cmd.kind === 'combo') return COMBOS[cmd.combo].blow ? COMBO_NO + COMBO_IDS.indexOf(cmd.combo) : 0;
  if (cmd.kind === 'skill') {
    const { blow, follows, feasts, later } = SKILLS[cmd.skill];
    if ((!blow && !follows && !feasts) || later) return 0;
  }
  return moveNo(cmd, stance);
}
/** 이미 켜진 별인지 */
export const shines = (u: Unit, no: number): boolean => (u.mem[`star${no}`] ?? 0) > 0;

/** 별을 세는 왕. 아직 쓰지 않은 수로 때릴 때마다 별이 하나씩 켜지고, 켜질수록 세진다. 다 켜지면 별이 쏟아져 주저앉는다. 새 별이 없는 턴에는 구름이 나중에 켜진 것부터 가린다 */
export const stars = (d: Stars): BossRule => {
  /** 켜진 별의 수를 바꾼다 */
  const glow = (ev: BattleEvent[], u: Unit, n: number): void => {
    for (const key of Object.keys(u.mem)) if (key.startsWith('star') && u.mem[key]! > n) delete u.mem[key];
    u.mem.louder = 1 + d.fattens * n;
    gauge(ev, u, n);
  };
  const shower = (b: Battle, ev: BattleEvent[], u: Unit): void => {
    ev.push({ t: 'act', uid: u.uid }, { t: 'log', text: '별이 모두 켜졌다! 하늘에서 별이 쏟아진다!', tone: 'gold' }, { t: 'mobskill', uid: u.uid, skill: d.rain, targets: [u.uid] });
    lose(b, ev, u, u.maxHp * d.crash);
    if (u.hp <= 0) return;
    slump(ev, u, 0, d.dazed, `${josa(u.name, '이', '가')} 별에 맞아 주저앉았다!`, true);
    glow(ev, u, 0);
  };
  return {
    begin(_b, u) {
      Object.assign(u.mem, { gauge: 0, louder: 1 });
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

    after(b, ev, u, _actor, cmd) {
      const fresh = blows(b, u);
      if (u.hp <= 0 || u.mem.down || fresh.length === 0) return;
      // 되받아친 것도 하나의 수다. 제 차례에 나서서 친 것은 어느 자세로 쳐도 되받아친 것이 아니다
      const no = cmd ? starOf(cmd, 'normal') : moveNo({ kind: 'attack', target: u.uid }, 'counter');
      if (no === 0 || shines(u, no)) return;
      u.mem[`star${no}`] = u.mem.gauge! + 1;
      u.mem.fresh = b.round;
      glow(ev, u, u.mem.gauge! + 1);
      if (u.mem.gauge! >= d.top) shower(b, ev, u);
    },

    dusk(b, ev, u) {
      if (u.mem.down || !canAct(u) || u.mem.fresh === b.round || !u.mem.gauge) return;
      const left = Math.max(0, u.mem.gauge - d.veils);
      ev.push({ t: 'log', text: `새 별이 켜지지 않아 구름이 별 ${u.mem.gauge - left}개를 가렸다`, tone: 'bad' });
      glow(ev, u, left);
    },

    end(_b, ev, u) {
      if (u.mem.down) getsUp(ev, u, `${josa(u.name, '이', '가')} 일어나 처음부터 다시 센다`);
    },
  };
};
