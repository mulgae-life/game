import { SKILLS, STANCES } from '../../data/skills';
import type { Battle, Command, Order, StanceId, Unit } from '../types';
import { has, living } from './state';

// 한 턴 안에서 움직이는 차례

/** 차례를 가르는 한 단. 자세가 벌리는 폭보다 넓어, 단이 다르면 무슨 자세를 잡아도 뒤집히지 않는다 */
const TIER = 4000;
/** 떡이 가장 먼저라, 사귀려던 적이 먼저 베여 쓰러지지 않는다. 먼저 걸리는 기술과 합격기는 느려진 사람이 써도 먼저 나간다. 훔친 것을 든 도둑은 무거워 맨 나중에 달아나고, 그림자를 두른 왕은 모두 지켜본 뒤에 움직인다. 줄지어 다니는 것은 앞의 것부터 차례로 문다 */
const RUSH = { feed: 4 * TIER, swift: 3 * TIER, combo: 2 * TIER, quickfoot: TIER, frost: -TIER, laden: -TIER, looms: -2 * TIER, behind: -8 };

function rush(b: Battle, u: Unit, cmd: Command | undefined): number {
  if (cmd?.kind === 'feed') return RUSH.feed;
  if (cmd?.kind === 'skill' && SKILLS[cmd.skill].swift && !has(u, 'stun')) return RUSH.swift;
  if (cmd?.kind === 'combo') return RUSH.combo;
  if (u.mem.looms) return RUSH.looms;
  if (has(u, 'frost')) return RUSH.frost;
  if (u.mem.loot || u.mem.took) return RUSH.laden;
  if (u.mem.place) return RUSH.behind * u.mem.place;
  return b.round === 1 && u.arts.includes('quickfoot') ? RUSH.quickfoot : 0;
}

/** 이번 턴에 움직이는 차례. 클수록 먼저다. 운에 따라 흔들리는 폭은 뺀 값이다. 느린 사람이 먼저 움직이게 바뀌었으면 거꾸로 센다 */
export function turnOf(b: Battle, u: Unit, stance: StanceId, cmd?: Command): number {
  const n = u.spd + STANCES[stance].order + rush(b, u, cmd);
  return b.law?.id === 'slow' ? -n : n;
}

/** 이 명령대로면 우리가 움직일 차례. 명령을 정하지 않은 사람은 보통 자세로 친다 */
export const lineOf = (b: Battle, orders: Record<string, Order>): string[] => {
  const speed = (u: Unit): number => turnOf(b, u, orders[u.uid]?.stance ?? 'normal', orders[u.uid]?.cmd);
  return living(b, 'ally').sort((a, c) => speed(c) - speed(a)).map((u) => u.uid);
};
