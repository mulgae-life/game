import type { Lure } from '../../../data/kings';
import { COMBOS, SKILLS } from '../../../data/skills';
import { josa } from '../../korean';
import type { Battle, Command, Unit } from '../../types';
import { lose } from '../damage';
import { foeAct, foeTarget, takeStance } from '../foes';
import { around, canAct, clearStatus, has, living, setStatus } from '../state';
import { casts, getsUp, improvise, intend, letGo, lieDown, slump, tick, type BossRule } from './rule';

/** 울음에 꾀여 물가로 가는 사람 */
export const wooed = (b: Battle): Unit | undefined => living(b, 'ally').find((x) => has(x, 'beckoned'));
/** 이 일이 꾀인 사람을 붙잡는지. 곁에서 쉬며 붙들거나, 고치거나 북돋거나, 물건을 쓰거나, 함께 나서면 붙잡는다. 모두를 고치고 북돋는 합격기도 그렇다 */
export function holdsOn(u: Unit, cmd: Command, who: Unit): boolean {
  if (cmd.kind === 'combo') return u.uid === who.uid || cmd.mate === who.uid || COMBOS[cmd.combo].target === 'allies';
  if (u.uid === who.uid) return false;
  if (cmd.kind === 'item') return cmd.target === who.uid;
  if (cmd.kind !== 'skill') return cmd.kind === 'rest';
  const { target } = SKILLS[cmd.skill];
  return target === 'allies' || (target === 'ally' && cmd.target === who.uid);
}

/** 울어서 한 사람을 꾀는 왕. 그 턴에 다른 사람이 붙잡지 않으면 물속으로 끌고 가 누르고, 붙잡으면 헛물어 나뒹군다. 누르는 동안 크게 맞으면 놓친다 */
export const lure = (d: Lure): BossRule => {
  const under = (b: Battle): Unit | undefined => living(b, 'ally').find((x) => has(x, 'pinned'));
  return {
    plan(b, ev, u) {
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      takeStance(b, u);
      if (u.form === 1) {
        improvise(b, u, { [d.press]: 0.6 });
        u.tell = { text: d.says, tone: 'info' };
        return;
      }
      const target = tick(u) >= d.every && around(b, 'ally').length > 1 ? foeTarget(b, u, 'any') : null;
      if (!target) {
        improvise(b, u, d.moves);
        return;
      }
      Object.assign(u.mem, { clock: 0, saved: 0 });
      intend(u, d.weep, undefined, { text: d.hint, tone: 'warn', target: target.uid });
      setStatus(ev, target, 'beckoned', Infinity);
    },

    act(b, ev, u) {
      if (casts(u, d.weep)) u.mem.wept = b.round;
      foeAct(b, ev, u);
    },

    after(b, ev, u, actor, cmd) {
      const who = wooed(b);
      if (who && cmd && actor.side === 'ally' && holdsOn(actor, cmd, who)) {
        clearStatus(b, ev, who, 'beckoned');
        u.mem.saved = b.round;
        const by = actor.uid === who.uid && cmd.kind === 'combo' ? b.units.find((x) => x.uid === cmd.mate)! : actor;
        ev.push({ t: 'log', text: `${by.name}, ${josa(who.name, '을', '를')} 꼭 붙잡았다!`, tone: 'good' });
      }
      if (u.form !== 1) return;
      // 고치면 다시 그만큼 더 때려야 한다
      u.mem.belly = Math.max(u.mem.belly ?? u.hp, u.hp);
      const alone = around(b, 'ally').length === 0;
      if (u.hp <= 0 || alone || u.mem.belly - u.hp >= u.maxHp * d.spill) letGo(b, ev, u, 'pinned', '놓쳤다', u.hp > 0 && !alone ? '물을 먹고 비틀거린다!' : null);
    },

    dusk(b, ev, u) {
      if (u.mem.down) return;
      if (u.form === 1) {
        const prey = under(b);
        if (prey && prey.status.pinned! > 1) lose(b, ev, prey, prey.maxHp * d.squeeze, 'hit', false);
        // 오래 누르고 있으면 저도 숨이 차서 놓는다
        else letGo(b, ev, u, 'pinned', '놓아주었다', null);
        return;
      }
      const who = wooed(b);
      if (who) clearStatus(b, ev, who, 'beckoned');
      // 울지 못했거나 굳었으면 끌고 가지 못한다
      if (u.mem.wept !== b.round || !canAct(u)) return;
      delete u.mem.wept;
      if (u.mem.saved === b.round) {
        slump(ev, u, 0, d.gagged, `${josa(u.name, '이', '가')} 덥석 물었는데 빈 물이다! 이가 얼얼해 나뒹군다`, true);
        return;
      }
      if (!who || around(b, 'ally').length < 2) return;
      ev.push({ t: 'mobskill', uid: u.uid, skill: d.drag, targets: [who.uid] });
      if (has(who, 'vajra') || has(who, 'hide')) {
        ev.push({ t: 'block', uid: who.uid }, { t: 'log', text: `${who.name}, ${has(who, 'hide') ? '그 자리에 없었다' : '꿈쩍도 하지 않는다'}`, tone: 'good' });
        return;
      }
      u.form = 1;
      u.mem.belly = u.hp;
      ev.push({ t: 'form', uid: u.uid, form: 1 });
      setStatus(ev, who, 'pinned', d.turns);
      ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${josa(who.name, '을', '를')} 물속으로 끌고 갔다. 세게 때려야 놓는다!`, tone: 'bad' });
      lose(b, ev, who, who.maxHp * d.squeeze, 'hit', false);
    },

    end(_b, ev, u) {
      if (u.mem.down) getsUp(ev, u, `${josa(u.name, '이', '가')} 이를 문지르고 일어났다`);
    },
  };
};
