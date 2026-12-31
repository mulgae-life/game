import { ATLAS, bossSheet, costume, fieldFrame, MOB_POSE, MOB_POSES, mobSheet } from '../assets';
import type { BossId, ClassId, Dir, Dress, MobId } from '../core/types';
import type { Folk } from '../core/town';
import { FIRST } from '../data/buddies';
import { MOBS, isBoss } from '../data/mobs';
import { guestOf } from '../data/story/guests';
import { NOTE_LOOK } from '../data/story/notes';
import type { Look } from './Actor';

// 지도와 전투의 뒤쪽에 서 있는 사람과 몹의 생김새

export const NAME_COLOR = { user: '#f0e8d8', npc: '#f0d870', me: '#98d0b8', lord: '#e87848' };

/** 생김새와 키, 이름표의 빛깔 */
export type Guise = [Look, tall: number, color: string];

/** 사람과 작은 불가살이 그림의 바닥선 */
const FOOT = 45 / 48;
const TALL = 44;

/** 사냥터용 영웅 그림. 숨 쉬거나 말하는 칸이 없다 */
export const heroLook = (cls: ClassId, dir: Dir = 'down', rank: Dress = 0): Look => ({ sheet: costume('heroes_field', rank), frame: fieldFrame(cls, dir, 0), oy: FOOT });
/** 마을 사람과 돌아온 이웃. 선 자세, 숨 쉬는 자세, 말하는 자세가 잇달아 있다 */
const personLook = (sheet: 'npcs' | 'users', row: number): Look => ({ sheet, frame: row * 3, oy: FOOT, breath: 1, talk: 2 });
export const miniLook = (shadow?: number): Look => ({ sheet: 'mini', frame: 0, oy: FOOT, breath: 1, stride: [2, 3], shadow });

/** 주인과 용, 여의주. spread는 그림 칸에 견준 그림자의 폭, row는 몇째 줄의 모습인지 */
export function beastLook(id: BossId | 'orb' | 'dragon', spread = 0.5, row = 0): Look {
  const { sheet, fw, fh, ox, oy, rows } = bossSheet(id);
  const { idle = 0, breathe = idle } = rows[row]!;
  // 시트의 폭은 칸이 가장 많은 줄이 정한다
  const cols = 1 + Math.max(...rows.flatMap((r) => Object.values(r).map((c) => c ?? 0)));
  return { sheet, frame: row * cols + idle, ox: ox / fw, oy: oy / fh, shadow: Math.round(fw * spread), breath: breathe - idle };
}

/** 지고 나서 그 자리에 앉아 말할 때의 줄. 싸우다 바뀐 모습이 진 뒤의 말과 맞는 왕만 적는다 */
export const BEATEN: Partial<Record<BossId | 'dragon', number>> = {
  ratlord: 1, snailking: 1, housesnake: 1, centking: 2, flowerstag: 1, weaselking: 1, mantisking: 1, flametiger: 2, laughing: 1, cursetiger: 2, tyrant: 1, sandwhale: 1, papertiger: 2, sangun: 1, yarnsheep: 2, dawncock: 3, balldog: 2, lotpig: 1, dashrat: 2, deafox: 2, tolltiger: 2, moonhare: 1,
};
export function beatenLook(id: BossId | 'dragon'): { look: Look; tall: number } {
  const { tall, talls } = bossSheet(id);
  const row = BEATEN[id] ?? 0;
  return { look: beastLook(id, undefined, row), tall: talls?.[row] ?? tall };
}

/** 돌아온 이웃. id는 쪽지 번호나 손님 이름 */
export function userLook(id: string): Guise {
  const look = NOTE_LOOK[id] ?? guestOf(id)?.look;
  if (!look) throw new Error(`생김새가 정해지지 않은 사람입니다: ${id}`);
  return neighborLook(look);
}
/** 마을 사람의 그림. 직업의 이름이면 그 직업의 그림이다 */
export function neighborLook(look: string): Guise {
  const row = ATLAS.users[look];
  return [row === undefined ? heroLook(look as ClassId) : personLook('users', row), TALL, NAME_COLOR.user];
}

/** 놀러 온 사냥터의 주인 */
export const lordLook = (id: BossId | 'dragon'): Guise => (id === 'bulgasari' ? [miniLook(), 34, NAME_COLOR.lord] : [beastLook(id, 0.45), bossSheet(id).tall, NAME_COLOR.lord]);

/** 길동무. 작은 불가살이는 걷는 그림이 따로 있다 */
export const buddyLook = (mob: MobId): { look: Look; tall: number } => (mob === FIRST.mob ? { look: miniLook(14), tall: 34 } : mobLook(mob));

/** 한 칸짜리 소품 그림으로 서 있는 이 */
export function pieceLook(name: string): Guise {
  const piece = ATLAS.props[name];
  if (!piece) throw new Error(`소품 그림이 없습니다: ${name}`);
  return [{ sheet: piece.sheet, frame: 0, piece: name, oy: 1 }, piece.h, NAME_COLOR.user];
}

export function folkLook(f: Folk): Guise {
  if (f.kind === 'settler') return pieceLook(f.look);
  if (f.kind === 'npc' || f.kind === 'clerk') return [personLook('npcs', ATLAS.npcs[f.id]!), TALL, NAME_COLOR.npc];
  if (f.kind === 'buddy') {
    const { look, tall } = buddyLook(f.id);
    return [look, tall, NAME_COLOR.user];
  }
  if (f.kind === 'honor') {
    if (isBoss(f.id)) return lordLook(f.id);
    const { look, tall } = buddyLook(f.id);
    return [look, tall, NAME_COLOR.user];
  }
  return f.kind === 'lord' ? lordLook(f.id) : userLook(f.id);
}

export function mobLook(mob: MobId): { look: Look; tall: number } {
  if (mob in ATLAS.bosses) return { look: beastLook(mob as BossId | 'orb'), tall: bossSheet(mob).tall };
  const m = mobSheet(mob);
  return { look: { sheet: m.sheet, frame: m.row * MOB_POSES, oy: m.oy / m.fh, shadow: MOBS[mob].sunk ? 0 : 18, breath: MOB_POSE.breathe, stride: [MOB_POSE.move, MOB_POSE.idle] }, tall: m.tall };
}
