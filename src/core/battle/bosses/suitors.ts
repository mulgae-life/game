import type { Suitors } from '../../../data/kings';
import { josa } from '../../korean';
import { foeAct } from '../foes';
import { poised, setStatus } from '../state';
import { improvise, type BossRule } from './rule';

/** 정해진 차례로 다른 것이 되는 왕. 모습마다 자세와 약점이 다르고, 다 돌아 제 모습이 되면 어지러워 비틀거린다. 약점은 몹의 자료(bane)에 모습 차례대로 있다 */
export const suitors = (d: Suitors): BossRule => ({
  begin(_b, u) {
    u.mem.own = u.evade;
    u.mem.left = 1;
  },

  plan(b, ev, u) {
    if ((u.mem.left ?? 0) > 0) u.mem.left! -= 1;
    else {
      u.form = (u.form + 1) % (d.guises.length + 1);
      u.mem.left = u.form === 0 ? 0 : d.turns - 1;
      const next = d.guises[u.form - 1];
      u.evade = next?.evade ?? u.mem.own ?? 0;
      u.mem.shell = next?.shell ?? 0;
      ev.push({ t: 'mobskill', uid: u.uid, skill: d.disguise, targets: [u.uid] }, { t: 'form', uid: u.uid, form: u.form }, { t: 'shell', uid: u.uid, left: u.mem.shell });
      ev.push({ t: 'log', text: next ? `${josa(u.name, '이', '가')} ${josa(next.name, '으로', '로')} 둔갑했다` : `${josa(u.name, '이', '가')} 제 모습으로 돌아왔다. 어지러워 비틀거린다!`, tone: next ? 'bad' : 'gold' });
      if (!next) {
        // 턴을 시작하며 거는 것이라 0이면 이번 턴 동안 이어진다
        setStatus(ev, u, 'broken', 0);
        Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text: '어지럽다', tone: 'info' } });
        return;
      }
    }
    const guise = d.guises[u.form - 1];
    u.stance = guise && poised(u) ? guise.stance : 'normal';
    improvise(b, u, guise ? { [guise.skill]: 0.55 } : d.moves);
    if (guise) u.tell = { text: `${guise.name} 모습`, tone: 'info' };
  },

  act: foeAct,
});
