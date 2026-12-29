import { SKILLS, STANCES } from '../../data/skills';
import type { Battle, Command, Deed, Order, StanceId, Unit } from '../types';
import { canAct, has, living, poised, traitOf, unitOf } from './state';

// 한 턴 안에서 움직이는 차례

/** 차례를 가르는 한 단. 자세가 벌리는 폭보다 넓어, 단이 다르면 무슨 자세를 잡아도 뒤집히지 않는다 */
const TIER = 4000;
/** 떡이 가장 먼저라, 사귀려던 적이 먼저 베여 쓰러지지 않는다. 먼저 걸리는 기술과 합격기는 느려진 사람이 써도 먼저 나간다. 훔친 것을 든 도둑은 무거워 맨 나중에 달아나고, 얼레에 끌린 것은 자세와 빠르기보다 앞선다. 그림자를 두른 왕은 모두 지켜본 뒤에 움직인다. 줄지어 다니는 것은 앞의 것부터 차례로 문다 */
const RUSH = { feed: 4 * TIER, swift: 3 * TIER, combo: 2 * TIER, quickfoot: TIER, frost: -TIER, laden: -TIER, looms: -2 * TIER, behind: -8, hauled: TIER / 2 };

function rush(b: Battle, u: Unit, cmd: Command | undefined): number {
  if (cmd?.kind === 'feed') return RUSH.feed;
  if (cmd?.kind === 'skill' && SKILLS[cmd.skill].swift && !has(u, 'stun')) return RUSH.swift;
  if (cmd?.kind === 'combo') return RUSH.combo;
  if (u.mem.looms) return RUSH.looms;
  if (has(u, 'frost')) return RUSH.frost;
  if (u.mem.paceAt === b.round) return u.mem.pace!;
  if (u.mem.loot || u.mem.took) return RUSH.laden;
  if (u.mem.place) return RUSH.behind * u.mem.place;
  if (u.mem.hauled === b.round) return RUSH.hauled;
  return b.round === 1 && u.arts.includes('quickfoot') ? RUSH.quickfoot : 0;
}

/** 고삐를 쥔 적이 서 있어, 우리가 선공 자세로도 앞서 나가지 못하는지 */
export const hitched = (b: Battle): boolean => living(b, 'enemy').some((x) => traitOf(x)?.id === 'hitch' && canAct(x));

/** 이번 턴에 움직이는 차례. 클수록 먼저다. 운에 따라 흔들리는 폭은 뺀 값이다. 느린 사람이 먼저 움직이게 바뀌었으면 거꾸로 센다 */
export function turnOf(b: Battle, u: Unit, stance: StanceId, cmd?: Command): number {
  /** 얼레가 끌었거나 고삐에 매여 자세가 차례를 바꾸지 못하는지 */
  const tied = u.mem.hauled === b.round || (stance === 'first' && u.side === 'ally' && hitched(b));
  const order = tied ? 0 : STANCES[stance].order;
  const n = u.spd + order + rush(b, u, cmd);
  return b.law?.id === 'slow' ? -n : n;
}

/** 이 사람이 맡은 일. 합격기의 짝은 고른 사람과 함께 나선다 */
export const taskOf = (orders: Record<string, Order>, uid: string): Order | undefined => Object.values(orders).find(({ cmd }) => cmd.kind === 'combo' && cmd.mate === uid) ?? orders[uid];
/** 맡은 일에 나설 때의 빠르기 */
export const paceOf = (b: Battle, orders: Record<string, Order>, uid: string): number => ((o) => turnOf(b, unitOf(b, uid), o?.stance ?? 'normal', o?.cmd))(taskOf(orders, uid));

/** 이 명령대로 움직이는 차례. 명령을 정하지 않은 사람은 보통 자세로 친다 */
const speedOf = (b: Battle, orders: Record<string, Order>, u: Unit): number => turnOf(b, u, (poised(u) && orders[u.uid]?.stance) || 'normal', orders[u.uid]?.cmd);
/** 이 명령대로면 우리가 움직일 차례 */
export const lineOf = (b: Battle, orders: Record<string, Order>): string[] => {
  const speed = (u: Unit): number => speedOf(b, orders, u);
  return living(b, 'ally').sort((a, c) => speed(c) - speed(a)).map((u) => u.uid);
};

/** 이 명령대로면 저마다 나서는 차례. 합격기의 짝은 고른 사람 바로 뒤에 선다 */
export function lineup(b: Battle, orders: Record<string, Order>): string[] {
  const mates = Object.values(orders).flatMap(({ cmd }) => (cmd.kind === 'combo' ? [cmd.mate] : []));
  return lineOf(b, orders).filter((uid) => !mates.includes(uid)).flatMap((uid) => ((cmd) => (cmd?.kind === 'combo' ? [uid, cmd.mate] : [uid]))(orders[uid]?.cmd));
}

/** 이 명령대로면 우리가 나설 일을 나설 차례대로. 운이 흔드는 폭은 뺀 것이다. 아직 정하지 않은 사람과 되받아치려고 기다리는 사람은 없다 */
export function marchOf(b: Battle, orders: Record<string, Order>): Deed[] {
  const partner = Object.values(orders).flatMap(({ cmd }) => (cmd.kind === 'combo' ? [cmd.mate] : []));
  return lineOf(b, orders).flatMap((uid): Deed[] => {
    const [u, o] = [unitOf(b, uid), orders[uid]];
    if (!o || partner.includes(uid) || !canAct(u) || has(u, 'charm')) return [];
    const { cmd } = o;
    if (cmd.kind === 'attack' && o.stance === 'counter' && poised(u)) return [];
    return cmd.kind === 'combo' ? [{ uid, cmd }, { uid: cmd.mate, cmd }] : [{ uid, cmd }];
  });
}
/** 이 명령대로면 이 적보다 먼저 나설 일. 빠르기가 같으면 우리가 먼저다 */
export const marchBefore = (b: Battle, orders: Record<string, Order>, f: Unit): Deed[] => marchOf(b, orders).filter(({ uid }) => speedOf(b, orders, unitOf(b, uid)) >= turnOf(b, f, f.stance));
