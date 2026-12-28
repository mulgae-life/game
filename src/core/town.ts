import { BENCH, NPCS, PLACES, TOWN_H, TOWN_LORDS, TOWN_PROPS, TOWN_ROWS, TOWN_STALLS, TOWN_START, TOWN_VOID, TOWN_W, TOWN_YARD, type NpcId, type Place } from '../data/town';
import type { Field } from './field';
import type { ClassId, LordId, MobId, Pt } from './types';

export { TOWN_START };

/** 마을에 서 있는 사람. 부딪히거나 누르면 말을 한다 */
export type Folk = Pt & { name: string } & (
  | { kind: 'npc'; id: NpcId }
  /** 주인공과 직업이 같아 남은 이용자 */
  | { kind: 'stay'; id: ClassId }
  /** 쪽지에 답장을 받고 돌아온 이용자. id는 쪽지 번호 */
  | { kind: 'user'; id: string }
  /** 놀러 온 사냥터의 주인 */
  | { kind: 'lord'; id: LordId | 'dragon' }
  /** 마을에 두고 다니는 길동무 */
  | { kind: 'buddy'; id: MobId }
);

/** 마을에 누가 있는지를 정하는 것 */
export interface Crowd {
  stay: { cls: ClassId; name: string } | null;
  /** 돌아온 차례대로. 쪽지 번호와 별명 */
  users: { id: string; name: string }[];
  /** 주인들이 놀러 와 있는지. 용이 되었으면 이무기 대신 용이 온다 */
  lords: { id: LordId | 'dragon'; name: string }[];
  /** 두고 다니는 길동무. 앞의 것부터 나와 있다 */
  buddies: { id: MobId; name: string }[];
}

export const NOBODY: Crowd = { stay: null, users: [], lords: [], buddies: [] };

export function townFolk(c: Crowd): Folk[] {
  const out: Folk[] = (Object.keys(NPCS) as NpcId[]).map((id) => ({ kind: 'npc', id, name: NPCS[id].name, x: NPCS[id].x, y: NPCS[id].y }));
  // 버드나무 바로 옆이 남은 사람의 자리다
  if (c.stay) out.push({ kind: 'stay', id: c.stay.cls, name: c.stay.name, ...BENCH[0]! });
  c.users.slice(0, BENCH.length - 1).forEach((u, i) => out.push({ kind: 'user', id: u.id, name: u.name, ...BENCH[i + 1]! }));
  for (const l of c.lords) out.push({ kind: 'lord', id: l.id, name: l.name, ...TOWN_LORDS[l.id === 'dragon' ? 'imugi' : l.id] });
  c.buddies.slice(0, TOWN_YARD.length).forEach((u, i) => out.push({ kind: 'buddy', id: u.id, name: u.name, ...TOWN_YARD[i]! }));
  return out;
}

/** 마을을 사냥터와 같은 지도로 만든다. 걷기와 그리기를 함께 쓴다 */
export function townField(crowd: Crowd = NOBODY): Field {
  const returned = crowd.users.length;
  const f: Field = {
    w: TOWN_W, h: TOWN_H, wall: [], block: [], water: [], start: { ...TOWN_START }, exit: null, props: [], chests: [], spots: [], groups: [], mate: null,
  };
  TOWN_ROWS.forEach((row, y) => {
    for (const c of row) {
      f.wall.push(c === '#' ? 1 : 0);
      f.water.push(c === 'w' ? 1 : 0);
      // 성벽 너머의 숲에는 가지 못한다
      f.block.push(c === 'w' || y < 2 ? 1 : 0);
    }
  });
  const shut = (x: number, y: number): void => void (f.block[y * f.w + x] = 1);
  for (const p of [...TOWN_PROPS, ...TOWN_STALLS.filter((s) => s.need <= returned)]) {
    f.props.push({ kind: p.kind, x: p.x, y: p.y });
    if (!p.solid) continue;
    const [x0, y0, w, h] = p.solid;
    for (let y = y0; y < y0 + h; y++) for (let x = x0; x < x0 + w; x++) shut(x, y);
  }
  for (const p of [...TOWN_VOID, ...townFolk(crowd)]) shut(p.x, p.y);
  return f;
}

/** 누른 칸이 속한 곳. 사람을 눌러도 그 사람이 지키는 곳으로 친다 */
export function placeAt(p: Pt): Place | null {
  const npc = Object.values(NPCS).find((n) => n.x === p.x && (n.y === p.y || n.y - 1 === p.y));
  if (npc) return PLACES.find((o) => o.id === npc.place)!;
  return PLACES.find((o) => p.x >= o.zone.x && p.y >= o.zone.y && p.x < o.zone.x + o.zone.w && p.y < o.zone.y + o.zone.h) ?? null;
}
