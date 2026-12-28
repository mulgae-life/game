import type { Guises, RuleDef } from '../../../data/kings';
import { MOBS } from '../../../data/mobs';
import { josa } from '../../korean';
import type { Battle, BattleEvent, Command, Unit } from '../../types';
import { foeAct, foeTarget, shape } from '../foes';
import { elemOf } from '../skills';
import { clearStatus, has, hitters, living, seatOf, seated, setStatus } from '../state';
import { quenches } from './blaze';
import { cowed } from './boast';
import { gauge, getsUp, improvise, intend, lieDown, slump, type BossRule } from './rule';

/** 그림자를 두르지 않은 모습과 주저앉은 모습 뒤로, 그림자마다 모습이 하나씩 있다 */
const BARE = 2;
/** 지금 두른 그림자가 몇 번째인지. 벗었으면 −1 */
export const cloakOf = (u: Unit): number => Math.max(-1, u.form - BARE);
/** 아직 벗기지 못한 그림자들 */
export const cloaksOf = (u: Unit, d: Guises): number[] => d.masks.map((_, i) => i).filter((i) => ((u.mem.cloaks ?? 0) >> i) % 2 === 1);
/** stage번째 모습에서 다음 모습으로 바뀌는 체력. 모습마다 똑같은 몫을 갖는다 */
export const brinkOf = (u: Unit, d: Guises, stage: number): number => Math.ceil(u.maxHp * (1 - stage / (d.masks.length + 1)));
/** 그 그림자의 주인이 따르던 규칙. 벗기는 법도 여기서 나온다 */
export const ruleUnder = (d: Guises, i: number): RuleDef => MOBS[d.masks[i]!.id].rule!;

/** 둔갑을 모두 푼 왕. 턴마다 남은 그림자를 하나씩 두르고 맨 나중에 움직인다. 그 그림자의 주인을 이기던 법으로 벗기면 그 턴은 쉬고 다음 턴에 제 기술로 치며, 다 벗기면 주저앉는다 */
export const guises = (d: Guises): BossRule => {
  const all = 2 ** d.masks.length - 1;
  /** 두르고 있던 그림자가 벗겨진다 */
  const shed = (ev: BattleEvent[], u: Unit): void => {
    const i = cloakOf(u);
    u.mem.cloaks! -= 2 ** i;
    gauge(ev, u, u.mem.gauge! - 1);
    const off = `${josa(d.masks[i]!.says, '이', '가')} 벗겨졌다!`;
    if (u.mem.gauge === 0) {
      ev.push({ t: 'log', text: off, tone: 'good' });
      slump(ev, u, 1, d.sits, `${josa(u.name, '이', '가')} 그림자를 모두 잃고 주저앉았다!`, true);
      return;
    }
    ev.push({ t: 'log', text: `${off} ${josa(u.name, '이', '가')} 주춤한다.`, tone: 'good' });
    shape(ev, u, 0);
    u.mem.stripped = 1;
    Object.assign(u, { plan: { kind: 'idle' }, tell: null });
  };
  /** 이번 턴에 이 그림자를 벗겼는지. 종이 그림자는 모두 움직인 뒤에야 가릴 수 있다 */
  const torn = (b: Battle, u: Unit, actor: Unit, cmd: Command | null): boolean => {
    const rule = ruleUnder(d, cloakOf(u));
    if (rule.kind === 'blaze') {
      u.mem.doused = (u.mem.doused ?? 0) + (actor.side === 'ally' ? quenches(rule, u, cmd) : 0);
      return u.mem.doused >= d.douse;
    }
    if (rule.kind === 'hex') {
      const who = seated(b, u.mem.victim);
      return who !== undefined && !has(who, 'hexed');
    }
    return rule.kind === 'program' && ((u.mem.struck ?? 0) >= u.maxHp * d.jams || (cmd !== null && elemOf(cmd) === 'bolt' && hitters(b, u, true).includes(actor.uid)));
  };
  /** 종이 그림자를 두르고 있는데 아무도 겁내지 않는지 */
  const unmoved = (b: Battle, u: Unit): boolean => cloakOf(u) >= 0 && ruleUnder(d, cloakOf(u)).kind === 'boast' && cowed(b).length === 0;
  return {
    begin(_b, u) {
      // 첫 한 방이 아무리 세도 첫 모습을 건너뛰지 않게 문턱 바로 위에서 멈춘다
      Object.assign(u.mem, { cloaks: all, gauge: d.masks.length, brink: brinkOf(u, d, 1) + 1 });
    },

    plan(b, ev, u) {
      // 아직 아무 모습도 빌리지 않은 첫 턴에는 내려다보기만 한다
      if (!u.mem.stage || u.mem.down) {
        lieDown(u, u.mem.down ? d.down : d.gaze);
        return;
      }
      u.stance = 'normal';
      if (u.mem.stripped) {
        Object.assign(u.mem, { stripped: 0, looms: 0 });
        shape(ev, u, 0);
        improvise(b, u, d.moves);
        return;
      }
      const left = cloaksOf(u, d);
      const i = left.find((n) => n >= (u.mem.next ?? 0)) ?? left[0]!;
      const { skill, says } = d.masks[i]!;
      Object.assign(u.mem, { next: i + 1, looms: 1, victim: 0 });
      shape(ev, u, BARE + i);
      // 모두 숨었어도 저주는 걸린다
      const prey = ruleUnder(d, i).kind === 'hex' ? (foeTarget(b, u, 'any') ?? living(b, 'ally')[0]!) : null;
      if (prey) {
        u.mem.victim = seatOf(b, prey);
        setStatus(ev, prey, 'hexed', Infinity);
      }
      intend(u, skill, undefined, { text: says, tone: 'warn', target: prey?.uid });
    },

    act(b, ev, u) {
      if (unmoved(b, u)) shed(ev, u);
      foeAct(b, ev, u);
    },

    dusk(b, ev, u) {
      // 묶여서 제 차례를 거른 턴에도 가린다
      if (u.mem.acted !== b.round && unmoved(b, u)) shed(ev, u);
    },

    after(b, ev, u, actor, cmd) {
      if (cmd?.kind === 'rest') {
        actor.mem.cowed = b.round;
        clearStatus(b, ev, actor, 'hexed');
      }
      // 이미 움직인 뒤에는 벗겨도 늦다
      if (u.hp > 0 && cloakOf(u) >= 0 && u.mem.acted !== b.round && torn(b, u, actor, cmd)) shed(ev, u);
    },

    end(b, ev, u) {
      Object.assign(u.mem, { doused: 0, struck: 0 });
      for (const x of living(b, 'ally')) clearStatus(b, ev, x, 'hexed');
      if (!u.mem.down || !getsUp(ev, u, `${josa(u.name, '이', '가')} 천천히 일어나 그림자를 다시 두른다`)) return;
      u.mem.cloaks = all;
      gauge(ev, u, d.masks.length);
    },
  };
};
