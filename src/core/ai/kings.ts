import type { Blaze, Robber, Shove, Song } from '../../data/kings';
import { MOBS } from '../../data/mobs';
import { SKILLS } from '../../data/skills';
import { around, beatOf, blockedBy, casts, coolOf, eyed, holding, poised, pushed, unitOf } from '../battle';
import type { Command, Order, SkillId, Unit } from '../types';
import { castWorth, danger, dazeWorth, harmWorth, menace, rateOf, sooner, type View } from './view';

// 저마다 다른 것을 겨루는 왕들. 때려서 깎는 값어치 말고, 왕의 규칙이 이 일에 매기는 값을 셈한다

/** 왕이 이만큼의 턴 동안 무너져 있는 값어치. 더 아프게 맞고, 그동안 때리지도 못한다 */
const slumpWorth = (v: View, boss: Unit, turns: number): number => dazeWorth(v, turns) + danger(v, boss) * Math.min(turns, v.long);

/** 넘어서야 할 것에 견준 몫이 이만할 때, 운까지 따져 넘어설 확률 */
const over = (share: number): number => Math.max(0, Math.min(1, (share - 0.9) / 0.2));
/** 여럿이 함께 채우는 것에 내 몫이 더해져 넘어설 확률이 느는 만큼 */
const tips = (rest: number, mine: number): number => over(rest + mine) - over(rest);

/** 빼앗긴 기술을 되찾기까지의 턴 */
const AWAY = 3;
/** 기술 하나를 빼앗기는 값. 왕이 제 것으로 한 번 쓰고, 나는 되찾을 때까지 쓰지 못한다. 기다려야 하는 기술은 빼앗겨도 덜 아쉽다 */
function lossOf(v: View, boss: Unit, d: Robber, id: SkillId): number {
  const { mend, blow, wait } = SKILLS[id];
  const idle = Math.max(0, AWAY - wait) / AWAY;
  return castWorth(v, boss, mend ? d.copies.mend : blow ? d.copies.blow : d.copies.other) + harmWorth(v, rateOf(v, v.me)) * idle;
}
/** 엿보이는 동안 이 기술을 보이는 값. 무엇이든 보일 때까지 눈을 떼지 않으므로, 가장 하찮은 것보다 더 아까운 만큼만 친다 */
const bareWorth = (v: View, boss: Unit, d: Robber, id: SkillId): number => lossOf(v, boss, d, id) - Math.min(...v.me.slots.filter((x) => x === id || blockedBy(v.b, v.me, x) === null).map((x) => lossOf(v, boss, d, x)));
/** 훔치는 왕. 눈여겨보이는 동안 쓴 기술은 다음 턴에 빼앗기고, 한 턴에 크게 때리면 훔친 것을 떨어뜨린다 */
function robber(v: View, boss: Unit, d: Robber, { stance, cmd }: Order, dealt: number): number {
  const lost = cmd.kind === 'skill' && eyed(v.b, boss)?.uid === v.me.uid ? bareWorth(v, boss, d, cmd.skill) : 0;
  if (!holding(boss)) return -lost;
  const need = boss.maxHp * d.drop;
  return tips((boss.mem.struck ?? 0) / need, dealt / need) * (slumpWorth(v, boss, 1) + menace(v, boss) * sooner(v, stance, cmd, boss)) - lost;
}

/** 모래판에서 밀고 밀리는 왕. 모두가 준 피해와 버틴 힘이 버티는 힘을 넘어야 밀려난다 */
function shove(v: View, boss: Unit, d: Shove, { stance }: Order, dealt: number): number {
  if (boss.form === 1 || casts(boss, d.toss)) return 0;
  const mine = dealt / (boss.maxHp * d.hold) + (stance === 'guard' ? d.brace : 0);
  // 밀리지 않으면 다가오므로, 밀고 못 밀고는 두 걸음 차이다
  return (tips(pushed(v.b, boss, d), mine) * (slumpWorth(v, boss, d.flat) + castWorth(v, boss, d.toss))) / d.steps;
}

/** 장단을 되풀이하는 왕. 모두가 박자에 맞는 자세를 잡아야 흥이 오른다 */
function song(v: View, boss: Unit, d: Song, { stance }: Order): number {
  const beat = beatOf(boss, d);
  if (!beat || stance !== beat.stance) return 0;
  const others = around(v.b, 'ally').filter((x) => x.uid !== v.me.uid);
  // 아직 정하지 않은 사람은 함께 맞출 것으로 본다
  const kept = others.filter((x) => poised(unitOf(v.now, x.uid)) && (v.given[x.uid]?.stance ?? beat.stance) === beat.stance).length;
  if (kept === others.length) return slumpWorth(v, boss, d.trance) / d.joy;
  // 한 사람이라도 맞추면 목청을 높이지 않는다
  return kept === 0 && (boss.mem.louder ?? 1) < 1 + d.louder * d.most ? danger(v, boss) * d.louder * Math.min(v.long, 5) : 0;
}

/** 불길이 커지는 왕. 턴마다 한 칸씩 커지므로, 한 턴에 끌 수 있는 만큼을 함께 꺼야 늘어지는 데에 가까워진다 */
function blaze(v: View, boss: Unit, d: Blaze, { stance, cmd }: Order): number {
  const { gauge = 0, doused = 0 } = boss.mem;
  const cool = coolOf(v.b, cmd);
  if (cool <= 0 || gauge <= 0) return 0;
  const delay = (cool * castWorth(v, boss, d.inferno)) / d.bursts;
  // 큰 불을 내고 나면 불길이 조금만 남는다. 왕보다 늦게 움직이는 만큼만 그 남은 것을 끈다
  const bursts = casts(boss, d.inferno);
  const heat = bursts ? d.rests : gauge + doused;
  const share = bursts ? 1 - sooner(v, stance, cmd, boss) : 1;
  /** 이대로 되풀이하면 다 꺼질 때까지의 턴. 그동안 커지는 칸도 함께 꺼야 한다 */
  const turns = Math.max(1, Math.ceil((heat - 1) / (d.most - 1)));
  // 늘어지는 턴은 불이 꺼진 그 턴까지 친다
  return share * (enough(v, d, doused + cool, heat) && turns < v.long ? delay + (cool / (heat + turns - 1)) * slumpWorth(v, boss, d.ash + 1) : delay);
}
/** 이번 턴에 끌 수 있는 만큼을 다 끄는지. 아직 정하지 않은 사람은 함께 끌 것으로 본다 */
const enough = (v: View, d: Blaze, cool: number, heat: number): boolean => around(v.b, 'ally').some((x) => x.uid !== v.me.uid && !v.given[x.uid]) || cool >= Math.min(d.most, heat);
/** 큰 불을 일으키려는 왕의 불길을 끄는 일이면 그 왕. 끌 수 있는 만큼을 왕보다 먼저 꺼야 큰 불이 일지 않는다 */
export function dousedBy(v: View, cmd: Command): Unit | undefined {
  const boss = v.acting.find((f) => f.mob === v.b.boss);
  const rule = boss && MOBS[boss.mob!].rule;
  if (rule?.kind !== 'blaze' || !casts(boss!, rule.inferno)) return undefined;
  const cool = coolOf(v.b, cmd);
  return cool > 0 && enough(v, rule, (boss!.mem.doused ?? 0) + cool, rule.bursts) ? boss : undefined;
}

/** 왕의 규칙이 이 명령에 매기는 값. dealt는 왕에게 주는 피해다 */
export function courtWorth(v: View, order: Order, dealt: number): number {
  const boss = v.foes.find((f) => f.mob === v.b.boss);
  const rule = boss && MOBS[boss.mob!].rule;
  switch (rule?.kind) {
    case 'robber':
      return robber(v, boss!, rule, order, dealt);
    case 'shove':
      return shove(v, boss!, rule, order, dealt);
    case 'song':
      return song(v, boss!, rule, order);
    case 'blaze':
      return blaze(v, boss!, rule, order);
    default:
      return 0;
  }
}
