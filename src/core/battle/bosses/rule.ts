import type { Moves } from '../../../data/kings';
import { next } from '../../rng';
import type { Battle, BattleEvent, Command, MobId, MobSkillId, Tell, Unit } from '../../types';

/** 사냥터의 주인마다 다른 규칙. 턴 진행이 정해진 때에 부른다 */
export interface BossRule {
  /** 싸움이 시작될 때 */
  begin?(b: Battle, u: Unit): void;
  /** 명령을 고르기 전에 자세와 행동을 정하고 예고한다 */
  plan(b: Battle, ev: BattleEvent[], u: Unit): void;
  /** 차례가 왔을 때 */
  act(b: Battle, ev: BattleEvent[], u: Unit): void;
  /** 제 차례에 뒤이어 더 때리는 힘을 차례대로 */
  again?(u: Unit): number[];
  /** 이번 턴에 부르려는 것. 다음 턴을 내다볼 때 본다 */
  brings?(u: Unit): MobId[];
  /** 이번 턴에 제 몸에 걸린 나쁜 것을 씻으려는지 */
  rinses?(u: Unit): boolean;
  /** 한 사람이 이만큼 때리면 하려던 일을 잊고 비틀거리는지. burns는 불로 때리는 것이고, wait는 닿을 때까지의 턴이다 */
  topples?(u: Unit, amount: number, burns: boolean, wait: number): boolean;
  /** 누군가 움직인 뒤마다. 아군이 움직였으면 무엇을 했는지 함께 받는다 */
  after?(b: Battle, ev: BattleEvent[], u: Unit, actor: Unit, cmd: Command | null): void;
  /** 한 턴이 끝날 때 */
  end?(b: Battle, ev: BattleEvent[], u: Unit): void;
  /** 일행이 모두 쓰러졌을 때. 다시 일으켜 싸움을 이으면 true */
  save?(b: Battle, ev: BattleEvent[], u: Unit): boolean;
}

/** 다음에 쓸 기술을 정한다 */
export function intend(u: Unit, skill: MobSkillId, target?: string, tell: Tell | null = null): void {
  u.plan = { kind: 'skill', skill, target };
  // 기술을 쓰는 동안에는 반격 자세를 잡지 못한다
  if (u.stance === 'counter') u.stance = 'normal';
  u.tell = tell;
}

/** 여느 턴에 할 일. 적힌 확률대로 기술을 쓰고, 남은 몫은 그냥 때린다 */
export function improvise(b: Battle, u: Unit, moves: Moves): void {
  let roll = next(b.rng);
  for (const [skill, p] of Object.entries(moves) as [MobSkillId, number][]) {
    if (roll < p) {
      intend(u, skill);
      return;
    }
    roll -= p;
  }
  u.plan = { kind: 'attack' };
}

/** 이번 턴에 이 기술을 쓰기로 했는지 */
export const casts = (u: Unit, skill: MobSkillId): boolean => u.plan?.kind === 'skill' && u.plan.skill === skill;

/** 이번 턴에 기를 모으고 다음 턴에 터뜨린다 */
export function brew(u: Unit, skill: MobSkillId, target: string | undefined, text: string): void {
  u.plan = { kind: 'charge', skill, target };
  u.stance = 'normal';
  u.tell = { text, tone: 'info', target };
}

/** 몇 번째 턴인지 세는 시계. 기절해 있는 동안에는 가지 않는다 */
export function tick(u: Unit): number {
  u.mem.clock = (u.mem.clock ?? 0) + 1;
  return u.mem.clock;
}
