import type { Climb } from '../../../data/kings';
import { josa } from '../../korean';
import type { Battle, BattleEvent, Unit } from '../../types';
import { lose } from '../damage';
import { foeAct, takeStance } from '../foes';
import { canAct, clearStatus, has, setStatus } from '../state';
import { gauge, getsUp, improvise, lieDown, slump, type BossRule } from './rule';

/** 떨어뜨리는 데 모자란 피해. 바닥에 있거나 뒤집혔거나 용이 되었으면 떨어뜨릴 수 없어 null이다 */
export const footing = (u: Unit, d: Climb): number | null => (u.mem.down || u.mem.reign || !u.mem.gauge ? null : Math.max(0, u.maxHp * d.hold - (u.mem.struck ?? 0)));

/** 턴마다 폭포를 한 칸씩 오르는 왕. 한 턴에 크게 맞으면 떨어지고, 높은 데서 떨어질수록 크게 다친다. 끝까지 오르면 용이 되어 날뛰다가 지쳐 떨어진다 */
export const climb = (d: Climb): BossRule => {
  /** 오른 칸에 맞춰 눈금과 모습과 떠 있는지를 맞춘다 */
  const stand = (b: Battle, ev: BattleEvent[], u: Unit, step: number): void => {
    gauge(ev, u, step);
    const high = step >= d.clear && step < d.top;
    if (high && !has(u, 'aloft')) setStatus(ev, u, 'aloft', Infinity);
    else if (!high) clearStatus(b, ev, u, 'aloft');
    const form = step >= d.top ? 3 : step === d.top - 1 ? 2 : high ? 1 : 0;
    if (u.form === form) return;
    u.form = form;
    ev.push({ t: 'form', uid: u.uid, form });
  };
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
      improvise(b, u, u.mem.reign ? d.storms : d.moves);
      u.tell = u.mem.reign ? { text: `용으로 ${u.mem.reign}턴 남았다`, tone: 'warn' } : { text: u.mem.gauge ? `${u.mem.gauge}칸 올랐다` : '폭포를 오르려 한다', tone: u.mem.gauge === d.top - 1 ? 'warn' : 'info' };
    },

    act: foeAct,

    after(b, ev, u) {
      if (u.hp <= 0 || footing(u, d) !== 0) return;
      const step = u.mem.gauge!;
      u.mem.fell = b.round;
      stand(b, ev, u, 0);
      ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${step}칸을 미끄러져 떨어졌다!`, tone: 'gold' });
      lose(b, ev, u, u.maxHp * d.crash * step);
      const turns = d.flips[step]!;
      // 낮은 데서는 미끄러지기만 하고 하려던 일을 그대로 한다
      if (u.hp > 0 && turns > 0) slump(ev, u, 0, turns, `${josa(u.name, '이', '가')} 배를 뒤집고 버둥거린다`, true);
    },

    dusk(b, ev, u) {
      // 한 턴에 맞은 것만 센다
      u.mem.struck = 0;
      if (u.mem.down) return;
      if (u.mem.reign) {
        u.mem.reign -= 1;
        if (u.mem.reign > 0) return;
        delete u.mem.louder;
        stand(b, ev, u, 0);
        slump(ev, u, 0, d.spent, `${josa(u.name, '이', '가')} 용 노릇에 지쳐 떨어졌다!`, true);
        return;
      }
      // 굳었거나 막 떨어진 턴에는 오르지 못한다
      if (!canAct(u) || u.mem.fell === b.round) return;
      const step = u.mem.gauge! + 1;
      stand(b, ev, u, step);
      if (step < d.top) {
        ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 폭포를 한 칸 올랐다${step === d.clear ? '. 이제 가까운 공격이 닿지 않는다.' : ''}`, tone: 'bad' });
        return;
      }
      Object.assign(u.mem, { reign: d.reign, louder: 1 + d.fattens });
      ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 폭포를 다 올라 용이 되었다!`, tone: 'bad' });
    },

    end(_b, ev, u) {
      if (u.mem.down) getsUp(ev, u, `${josa(u.name, '이', '가')} 다시 폭포 밑에 섰다`);
    },
  };
};
