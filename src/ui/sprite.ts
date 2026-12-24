import { ATLAS, assetUrl, bossSheet, costume, HERO_ROW, POSE } from '../assets';
import type { BossId, ClassId, Rank } from '../core/types';
import { CLASS_IDS } from '../data/classes';
import { guestOf } from '../data/story/guests';
import { NOTE_LOOK } from '../data/story/notes';
import type { Speaker } from '../data/story/step';
import { el } from './dom';

/** 전투 그림을 창 안에 세운다 */
export function heroSprite(cls: ClassId, pose: keyof typeof POSE, rank: Rank = 0): HTMLElement {
  return el('i', { class: 'hero-sprite', style: { '--row': String(HERO_ROW[cls]), '--col': String(POSE[pose]), 'background-image': `url(${assetUrl(`${costume('heroes_battle', rank)}.png`)})` }, attrs: { 'aria-hidden': 'true' } });
}

/** 파티 칸에 넣는 작은 얼굴 */
export function face(cls: ClassId, rank: Rank = 0): HTMLElement {
  return el('i', { class: 'face', style: { '--row': String(HERO_ROW[cls]), 'background-image': `url(${assetUrl(`${costume('heroes_field', rank)}.png`)})` }, attrs: { 'aria-hidden': 'true' } });
}

/** 그림 한 장에서 한 칸을 오려 세운다. wide는 그림 전체의 너비 */
const figure = (file: string, wide: number, w: number, h: number, col: number, row: number): HTMLElement =>
  el('i', { class: 'figure', style: { '--wide': String(wide), '--w': String(w), '--h': String(h), '--col': String(col), '--row': String(row), 'background-image': `url(${assetUrl(`${file}.png`)})` }, attrs: { 'aria-hidden': 'true' } });

export const npcFigure = (id: string): HTMLElement => figure('npcs', 144, 48, 48, 0, ATLAS.npcs[id]!);

/** 돌아온 이용자. 따로 그린 모습이 없으면 직업의 옷을 입는다 */
export function userFigure(id: string): HTMLElement {
  const look = NOTE_LOOK[id] ?? guestOf(id)!.look;
  const row = ATLAS.users[look];
  return row === undefined ? figure('heroes_field', 144, 48, 48, 0, HERO_ROW[look as ClassId] * 3) : figure('users', 144, 48, 48, 0, row);
}

export function lordFigure(id: BossId | 'dragon'): HTMLElement {
  if (id === 'bulgasari') return figure('mini', 240, 48, 48, 0, 0);
  const b = bossSheet(id);
  const cols = Math.max(...b.rows.flatMap((r) => Object.values(r) as number[])) + 1;
  return figure(id === 'gumiho' ? id : `boss_${id}`, cols * b.fw, b.fw, b.fh, 0, 0);
}

/** 네 직업의 큰 얼굴은 승급한 옷마다 한 장씩 있다 */
const bustUrl = (who: Exclude<Speaker, 'me'>, rank: Rank): string => assetUrl(`face_${who}${rank > 0 ? rank + 1 : ''}.png`);

/** 창과 대화에서 처음 쓰는 그림이 빈 칸으로 보이지 않게 미리 받아 붙들어 둔다 */
const kept: HTMLImageElement[] = [];
export function warmPictures(): void {
  const dressed = CLASS_IDS.flatMap((c) => ([1, 2] as const).map((rank) => bustUrl(c, rank)));
  const faces = Object.keys(ATLAS.faces).map((who) => assetUrl(`face_${who}.png`));
  for (const url of [...faces, ...dressed, assetUrl('worldmap.png')]) {
    const img = new Image();
    img.src = url;
    kept.push(img);
  }
}

/** 대화에 나오는 큰 얼굴. 없는 표정이면 첫 표정을 쓴다 */
export function bust(who: Exclude<Speaker, 'me'>, mood = '', rank: Rank = 0): HTMLElement {
  const moods = ATLAS.faces[who];
  if (!moods) throw new Error(`얼굴 그림이 없습니다: ${who}`);
  const col = Math.max(0, moods.indexOf(mood));
  return el('i', { class: 'bust', style: { '--col': String(col), '--cols': String(moods.length), 'background-image': `url(${bustUrl(who, rank)})` }, attrs: { 'aria-hidden': 'true' } });
}
