import { ATLAS, assetUrl, costume, HERO_ROW, POSE } from '../assets';
import type { ClassId, Rank } from '../core/types';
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

/** 대화에 나오는 큰 얼굴. 없는 표정이면 첫 표정을 쓴다 */
export function bust(who: Exclude<Speaker, 'me'>, mood = ''): HTMLElement {
  const moods = ATLAS.faces[who];
  if (!moods) throw new Error(`얼굴 그림이 없습니다: ${who}`);
  const col = Math.max(0, moods.indexOf(mood));
  return el('i', { class: 'bust', style: { '--col': String(col), '--cols': String(moods.length), 'background-image': `url(${assetUrl(`face_${who}.png`)})` }, attrs: { 'aria-hidden': 'true' } });
}
