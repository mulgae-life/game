import type { Turncoat } from '../../../data/kings';
import { josa } from '../../korean';
import { foeAct, takeStance } from '../foes';
import { gauge, getsUp, improvise, lieDown, slump, type BossRule } from './rule';

/** 더 아프게 때린 줄의 편이 되는 왕. 다음 턴에는 그 줄의 공격이 덜 듣는다. 이어서 편을 바꾸면 갈팡질팡하다가 고꾸라진다. 덜 듣는 몫은 피해를 셈하는 곳(dulled)이 본다 */
export const turncoat = (d: Turncoat): BossRule => ({
  begin(_b, u) {
    Object.assign(u.mem, { gauge: 0, favor: d.favors });
  },

  plan(b, _ev, u) {
    Object.assign(u.mem, { fore: 0, rear: 0 });
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    takeStance(b, u);
    const { friend } = u.mem;
    improvise(b, u, friend === undefined ? d.moves : d.sides[friend]!);
    u.tell = { text: friend === undefined ? '눈치를 본다' : d.says[friend]!, tone: 'info' };
  },

  act: foeAct,

  end(_b, ev, u) {
    if (u.mem.down) {
      if (getsUp(ev, u, `${josa(u.name, '이', '가')} 탈을 고쳐 쓰고 일어났다`)) gauge(ev, u, 0);
      return;
    }
    const { fore = 0, rear = 0, friend } = u.mem;
    // 아무도 때리지 않았으면 눈치만 본다
    if (fore === rear) return;
    const side = fore > rear ? 0 : 1;
    if (side === friend) {
      gauge(ev, u, 0);
      return;
    }
    u.mem.friend = side;
    u.form = side === 0 ? 1 : 0;
    ev.push({ t: 'form', uid: u.uid, form: u.form }, { t: 'log', text: `${josa(u.name, '이', '가')} 탈을 바꿔 쓰고 ${side === 0 ? '앞줄' : '뒷줄'} 편에 붙었다`, tone: 'bad' });
    if (friend === undefined) return;
    gauge(ev, u, u.mem.gauge! + 1);
    if (u.mem.gauge! < d.flips) return;
    delete u.mem.friend;
    slump(ev, u, 1, d.dizzy, `${josa(u.name, '이', '가')} 갈팡질팡하다가 두 탈이 엉켜 고꾸라졌다!`);
  },
});
