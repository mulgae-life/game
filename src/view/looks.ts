import { ATLAS, bossSheet, HERO_ROW, MOB_POSE, mobSheet } from '../assets';
import type { BossId, ClassId, MobId } from '../core/types';
import type { Folk } from '../core/town';
import { isBoss } from '../data/mobs';
import { guestOf } from '../data/story/guests';
import { NOTE_LOOK } from '../data/story/notes';
import type { Look } from './Actor';
import { bossTexture } from './BootScene';

// 지도와 전투의 뒤쪽에 서 있는 사람과 몹의 생김새

export const NAME_COLOR = { user: '#f0e8d8', npc: '#f0d870', me: '#98d0b8', lord: '#e87848' };

/** 생김새와 키, 이름표의 빛깔 */
export type Guise = [Look, tall: number, color: string];

/** 선 자세에서 숨 쉬는 자세까지의 칸 차이. 사냥터용 영웅 그림에는 숨 쉬는 칸이 없다 */
export const breathOf = (l: Look): number => (l.sheet.startsWith('heroes_field') ? 0 : 1);

/** 돌아온 이용자. id는 쪽지 번호나 손님 이름, 마을에 남은 사람이면 직업 */
export function userLook(id: string): Guise {
  if (id in HERO_ROW) return [{ sheet: 'heroes_field', frame: HERO_ROW[id as ClassId] * 9, oy: 45 / 48 }, 44, NAME_COLOR.user];
  const look = NOTE_LOOK[id] ?? guestOf(id)?.look;
  if (!look) throw new Error(`생김새가 정해지지 않은 사람입니다: ${id}`);
  if (look === 'gm') return [{ sheet: 'npcs', frame: ATLAS.npcs.gm! * 3, oy: 45 / 48 }, 44, NAME_COLOR.npc];
  const row = ATLAS.users[look];
  return [row === undefined ? { sheet: 'heroes_field', frame: HERO_ROW[look as ClassId] * 9, oy: 45 / 48 } : { sheet: 'users', frame: row * 3, oy: 45 / 48 }, 44, NAME_COLOR.user];
}

/** 놀러 온 사냥터의 주인 */
export function lordLook(id: BossId | 'dragon'): Guise {
  if (id === 'bulgasari') return [{ sheet: 'mini', frame: 0, oy: 45 / 48 }, 34, NAME_COLOR.lord];
  const b = bossSheet(id);
  return [{ sheet: bossTexture(id), frame: b.rows[0]!.idle ?? 0, ox: b.ox / b.fw, oy: b.oy / b.fh, shadow: Math.round(b.fw * 0.45) }, b.tall, NAME_COLOR.lord];
}

export function folkLook(f: Folk): Guise {
  if (f.kind === 'npc') return [{ sheet: 'npcs', frame: ATLAS.npcs[f.id]! * 3, oy: 45 / 48 }, 44, NAME_COLOR.npc];
  return f.kind === 'lord' ? lordLook(f.id) : userLook(f.id);
}

export function mobLook(mob: MobId): { look: Look; tall: number; breathe: number } {
  if (isBoss(mob) || mob === 'orb') {
    const b = bossSheet(mob);
    const row = b.rows[0]!;
    return { look: { sheet: bossTexture(mob), frame: row.idle ?? 0, ox: b.ox / b.fw, oy: b.oy / b.fh, shadow: Math.round(b.fw * 0.5) }, tall: b.tall, breathe: (row.breathe ?? 0) - (row.idle ?? 0) };
  }
  const m = mobSheet(mob);
  const perRow = 5;
  return { look: { sheet: m.sheet, frame: m.row * perRow, oy: m.oy / m.fh, shadow: mob === 'drowned' ? 0 : 18 }, tall: m.tall, breathe: MOB_POSE.breathe };
}
