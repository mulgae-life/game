import type { Feast } from '../../../data/kings';
import { josa } from '../../korean';
import { mend } from '../damage';
import { foeAct, takeStance } from '../foes';
import { living, remains, setStatus, summon } from '../state';
import { casts, gauge, improvise, intend, type BossRule } from './rule';

/** 배가 이만큼 부르면 모습이 바뀐다 */
const PLUMP = 2;

/** 쓰러진 것을 먹으러 가는 왕. 먹는 턴에는 빈틈투성이고, 먹고 나면 아물고 세진다. 먹기 전에 크게 맞으면 뱉는다. 곁이 비면 웃어서 다시 부른다 */
export const feast = (d: Feast): BossRule => ({
  begin(_b, u) {
    u.mem.gauge = 0;
  },

  plan(b, ev, u) {
    u.mem.struck = 0;
    takeStance(b, u);
    if (remains(b).length > 0) {
      u.stance = 'normal';
      intend(u, d.eat, undefined, { text: d.hint, tone: 'info' });
      // 턴을 시작하며 거는 것이라 0이면 이번 턴 동안 이어진다
      setStatus(ev, u, 'broken', 0);
    } else if (living(b, 'enemy').length === 1 && (u.mem.called ?? 0) < d.calls) intend(u, d.call, undefined, { text: d.calling, tone: 'info' });
    else improvise(b, u, d.moves);
  },

  brings: (u) => (casts(u, d.call) ? d.escort! : []),

  act(b, ev, u) {
    const [meal] = remains(b);
    if (casts(u, d.call)) {
      ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: d.call, targets: [] });
      summon(b, ev, d.escort!, true);
      u.mem.called = (u.mem.called ?? 0) + 1;
      return;
    }
    if (!casts(u, d.eat) || !meal) {
      foeAct(b, ev, u);
      return;
    }
    meal.mem.used = 1;
    ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: d.eat, targets: [u.uid] });
    if ((u.mem.struck ?? 0) >= u.maxHp * d.spits) {
      ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 얻어맞고 사레들려 도로 뱉었다!`, tone: 'gold' });
      return;
    }
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 쓰러진 ${josa(meal.name, '을', '를')} 먹고 배를 두드린다`, tone: 'bad' });
    mend(ev, u, u.maxHp * d.heals);
    gauge(ev, u, Math.min(d.most, u.mem.gauge! + 1));
    u.mem.louder = 1 + d.fattens * u.mem.gauge!;
    if (u.form === 1 || u.mem.gauge! < PLUMP) return;
    u.form = 1;
    ev.push({ t: 'form', uid: u.uid, form: 1 });
  },
});
