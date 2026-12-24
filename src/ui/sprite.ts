import { HERO_ROW, POSE } from '../assets';
import type { ClassId } from '../core/types';
import { el } from './dom';

/** 전투 그림을 창 안에 세운다 */
export function heroSprite(cls: ClassId, pose: keyof typeof POSE): HTMLElement {
  return el('i', { class: 'hero-sprite', style: { '--row': String(HERO_ROW[cls]), '--col': String(POSE[pose]) }, attrs: { 'aria-hidden': 'true' } });
}
