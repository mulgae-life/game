import type { Loan } from '../../../data/kings';
import { josa } from '../../korean';
import type { Battle, BattleEvent, Unit } from '../../types';
import { lose, mend } from '../damage';
import { blotted, foeAct, takeStance } from '../foes';
import { around, clearStatus, has, living, setStatus } from '../state';
import { casts, gauge, getsUp, improvise, intend, lieDown, slump, tick, type BossRule } from './rule';

/** 빚을 진 사람들 */
export const debtors = (b: Battle): Unit[] => living(b, 'ally').filter((x) => has(x, 'owing'));
/** 장부가 흔들린 몫. 1이면 떨어뜨린다 */
export const rattled = (u: Unit, d: Loan): number => (u.mem.struck ?? 0) / (u.maxHp * d.drop);

/** 다친 사람을 모두 고쳐 주고 장부에 적어 두었다가, 기한이 되면 이자를 얹어 거두는 왕. 그 전에 크게 맞으면 장부를 떨어뜨려 빚이 모두 없던 일이 된다 */
export const loan = (d: Loan): BossRule => {
  /** 장부에서 이름을 지우고 꾼 만큼을 돌려준다 */
  const settle = (b: Battle, ev: BattleEvent[], x: Unit): number => {
    const owed = x.mem.debt ?? 0;
    delete x.mem.debt;
    clearStatus(b, ev, x, 'owing');
    return owed;
  };
  /** 거둘 때마다 살이 올라 세진다 */
  const fatten = (ev: BattleEvent[], u: Unit, n: number): void => {
    Object.assign(u.mem, { fat: n, louder: 1 + d.fattens * n });
    const form = n > 0 ? 1 : 0;
    if (u.form === form) return;
    u.form = form;
    ev.push({ t: 'form', uid: u.uid, form });
  };
  return {
    begin(_b, u) {
      Object.assign(u.mem, { gauge: 0, fat: 0 });
    },

    plan(b, _ev, u) {
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      takeStance(b, u);
      if (debtors(b).length > 0) {
        u.mem.term! -= 1;
        if (u.mem.term! > 0) {
          improvise(b, u, d.moves);
          return;
        }
        u.stance = 'normal';
        intend(u, d.collect, undefined, { text: d.calling, tone: 'warn' });
        return;
      }
      if (tick(u) >= d.every && around(b, 'ally').some((x) => x.hp < x.maxHp)) intend(u, d.lend, undefined, { text: d.hint, tone: 'info' });
      else improvise(b, u, d.moves);
    },

    act(b, ev, u) {
      const lends = casts(u, d.lend);
      if (!lends && !casts(u, d.collect)) {
        foeAct(b, ev, u);
        return;
      }
      ev.push({ t: 'act', uid: u.uid });
      const list = lends ? around(b, 'ally').filter((x) => x.hp < x.maxHp) : debtors(b);
      if (list.length === 0) return;
      ev.push({ t: 'mobskill', uid: u.uid, skill: lends ? d.lend : d.collect, targets: list.map((x) => x.uid) });
      if (lends) {
        Object.assign(u.mem, { clock: 0, term: d.due, struck: 0 });
        for (const x of list) {
          const was = x.hp;
          mend(ev, x, x.maxHp * d.heals, { by: u.uid });
          x.mem.debt = x.hp - was;
          setStatus(ev, x, 'owing', Infinity);
        }
        return;
      }
      let got = 0;
      for (const x of list) {
        const [owed, was] = [settle(b, ev, x) * d.interest, x.hp];
        if (has(x, 'vajra')) ev.push({ t: 'block', uid: x.uid });
        else if (!blotted(ev, u, x, d.collect)) lose(b, ev, x, owed, 'hit', false);
        got += was - x.hp;
      }
      if (got === 0) {
        ev.push({ t: 'log', text: `${u.name}, 한 방울도 거두지 못했다`, tone: 'good' });
        return;
      }
      fatten(ev, u, Math.min(d.most, u.mem.fat! + 1));
      ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 이자를 거두고 살이 올랐다`, tone: 'bad' });
    },

    after(b, ev, u) {
      if (u.hp <= 0 || u.mem.down) return;
      // 빚진 사람이 모두 쓰러졌으면 장부에 남은 것이 없다
      if (debtors(b).length === 0) {
        gauge(ev, u, 0);
        return;
      }
      gauge(ev, u, Math.min(d.cells, Math.floor(rattled(u, d) * d.cells)));
      if (rattled(u, d) < 1) return;
      for (const x of debtors(b)) settle(b, ev, x);
      fatten(ev, u, 0);
      slump(ev, u, 0, d.gathers, `${josa(u.name, '이', '가')} 장부를 떨어뜨렸다! 빚이 모두 없던 일이 되었다`, true);
    },

    end(_b, ev, u) {
      if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 장부를 주워 들고 일어났다`)) gauge(ev, u, 0);
    },
  };
};
