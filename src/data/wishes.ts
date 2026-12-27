import type { WishKind } from '../core/types';
import { fill } from './fill';

/** 돌탑의 소원이 보태는 힘과, 이어지는 싸움 수 */
export const WISH = { by: 0.15, fights: 3 };

export interface WishDef {
  kind: WishKind;
  name: string;
  icon: string;
  desc: string;
}
const W = (kind: WishKind, name: string, icon: string, desc: string): WishDef => ({ kind, name, icon, desc: fill(desc, WISH) });

export const wishDef = (kind: WishKind): WishDef => WISHES.find((w) => w.kind === kind)!;

export const WISHES: WishDef[] = [
  W('atk', '세지게 해 주세요', 'st_assault', '공격이 {by%} 오른다'),
  W('def', '덜 아프게 해 주세요', 'st_guard', '받는 피해가 {by%} 줄어든다'),
  W('exp', '많이 배우게 해 주세요', 'book', '경험치를 {by%} 더 얻는다'),
];
