import { ATLAS, assetUrl, bossSheet, costume, HERO_ROW, MOB_POSES, mobSheet, POSE } from '../assets';
import type { BossId, ClassId, Dress, MobId } from '../core/types';
import { CLASS_IDS } from '../data/classes';
import { KING_IDS } from '../data/mobs';
import { guestOf } from '../data/story/guests';
import { NOTE_LOOK } from '../data/story/notes';
import type { Speaker } from '../data/story/step';
import type { Room } from '../scale';
import { cutOut, el } from './dom';

/** 전투 그림을 창 안에 세운다 */
export function heroSprite(cls: ClassId, pose: keyof typeof POSE, rank: Dress = 0): HTMLElement {
  return el('i', { class: 'hero-sprite', style: { '--row': String(HERO_ROW[cls]), '--col': String(POSE[pose]), 'background-image': `url(${assetUrl(`${costume('heroes_battle', rank)}.png`)})` }, attrs: { 'aria-hidden': 'true' } });
}

/** 파티 칸에 넣는 작은 얼굴 */
export function face(cls: ClassId, rank: Dress = 0): HTMLElement {
  return el('i', { class: 'face', style: { '--row': String(HERO_ROW[cls]), 'background-image': `url(${assetUrl(`${costume('heroes_field', rank)}.png`)})` }, attrs: { 'aria-hidden': 'true' } });
}

/** 그림 한 장에서 한 칸을 오려 세운다. wide는 그림 전체의 너비 */
const figure = (file: string, wide: number, w: number, h: number, col: number, row: number): HTMLElement =>
  el('i', { class: 'figure', style: { '--wide': String(wide), '--w': String(w), '--h': String(h), '--col': String(col), '--row': String(row), 'background-image': `url(${assetUrl(`${file}.png`)})` }, attrs: { 'aria-hidden': 'true' } });

export const npcFigure = (id: string): HTMLElement => figure('npcs', 144, 48, 48, 0, ATLAS.npcs[id]!);
/** 오른쪽을 보고 선 사람 */
export const walker = (cls: ClassId): HTMLElement => figure('heroes_field', 144, 48, 48, 0, HERO_ROW[cls] * 3 + 2);

/** 돌아온 사람. 따로 그린 모습이 없으면 직업의 옷을 입는다 */
export function userFigure(id: string): HTMLElement {
  const look = NOTE_LOOK[id] ?? guestOf(id)!.look;
  const row = ATLAS.users[look];
  return row === undefined ? figure('heroes_field', 144, 48, 48, 0, HERO_ROW[look as ClassId] * 3) : figure('users', 144, 48, 48, 0, row);
}

export function lordFigure(id: BossId | 'dragon'): HTMLElement {
  if (id === 'bulgasari') return figure('mini', 240, 48, 48, 0, 0);
  const b = bossSheet(id);
  const cols = Math.max(...b.rows.flatMap((r) => Object.values(r) as number[])) + 1;
  return figure(b.sheet, cols * b.fw, b.fw, b.fh, 0, 0);
}

/** 몹 그림에 내주는 자리(도트). 바둑판의 칸, 네 칸을 쓰는 주인, 한 줄에 하나씩 놓은 목록, 풀어 쓴 글의 옆 */
export const SEAT = { cell: { w: 48, h: 60 }, lord: { w: 100, h: 124 }, row: { w: 42, h: 34 }, entry: { w: 108, h: 96 }, tile: { w: 30, h: 28 } } as const;

/** 몹과 주인의 서 있는 몸. 아직 못 만난 것은 그림자로 보인다. 자리(도트)를 주면 창틀의 도트로 그리되 자리보다 크면 줄이고, 주지 않으면 옆에 선 사람과 같은 도트로 그린다 */
export function portrait(mob: MobId, known: boolean, room?: Room): HTMLElement {
  const lord = ATLAS.bosses[mob];
  const { sheet, fw, fh, box: [x, y, w, h] } = lord ?? mobSheet(mob);
  const row = lord ? 0 : mobSheet(mob).row;
  // 그림 한 줄에 자세가 몇 칸 있는지
  const cols = lord ? Math.max(...lord.rows.flatMap((r) => Object.values(r).filter((n) => n !== undefined))) + 1 : MOB_POSES;
  return cutOut({ sheet, x, y: row * fh + y, w, h }, cols * fw, `portrait ${known ? '' : 'unknown'}`, room);
}

/** 네 직업의 큰 얼굴은 승급한 옷마다 한 장씩 있다 */
const bustUrl = (who: Exclude<Speaker, 'me'>, rank: Dress): string => assetUrl(`face_${who}${rank > 0 ? rank + 1 : ''}.png`);

/** 창과 대화에서 처음 쓰는 그림이 빈 칸으로 보이지 않게 미리 받아 붙들어 둔다 */
const kept = new Map<string, HTMLImageElement>();
function keep(...urls: string[]): void {
  for (const url of urls) {
    if (kept.has(url)) continue;
    const img = new Image();
    img.src = url;
    kept.set(url, img);
  }
}
/** 왕의 얼굴은 그 사냥터에 들어설 때, 설빔을 입은 얼굴은 결말 뒤에 받는다 */
export const warmBust = (who: Exclude<Speaker, 'me'>, rank: Dress = 0): void => keep(bustUrl(who, rank));
export function warmPictures(): void {
  const kings = new Set<string>(KING_IDS);
  const dressed = CLASS_IDS.flatMap((c) => ([1, 2] as const).map((rank) => bustUrl(c, rank)));
  keep(...Object.keys(ATLAS.faces).flatMap((who) => (kings.has(who) ? [] : [assetUrl(`face_${who}.png`)])), ...dressed, assetUrl('worldmap.png'));
}

/** 대화에 나오는 큰 얼굴. 없는 표정이면 첫 표정을 쓴다 */
export function bust(who: Exclude<Speaker, 'me'>, mood = '', rank: Dress = 0): HTMLElement {
  const moods = ATLAS.faces[who];
  if (!moods) throw new Error(`얼굴 그림이 없습니다: ${who}`);
  const col = Math.max(0, moods.indexOf(mood));
  return el('i', { class: 'bust', style: { '--col': String(col), '--cols': String(moods.length), 'background-image': `url(${bustUrl(who, rank)})` }, attrs: { 'aria-hidden': 'true' } });
}
