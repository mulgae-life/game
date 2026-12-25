import { BASICS } from './basics';
import { BEASTS } from './beasts';
import type { Chapter } from './block';
import { FIGHTING } from './fighting';
import { GOODS } from './goods';
import { LANDS } from './lands';
import { TRADES } from './skills';

/** 설명서의 차례 */
export const CHAPTERS: Chapter[] = [BASICS, FIGHTING, TRADES, GOODS, LANDS, BEASTS];
