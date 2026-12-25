import type { ItemId } from '../core/types';
import { fill } from './fill';

export interface ItemDef {
  id: ItemId;
  name: string;
  icon: string;
  /** 쓸 때의 소리 */
  sfx: string;
  desc: string;
  price: number;
  /** 최대치에 견주어 채우는 몫 */
  hp?: number;
  mp?: number;
  /** 쓰러진 사람을 이만큼의 체력으로 일으킨다. 서 있는 사람에게는 쓰지 못한다 */
  raise?: number;
  /** 나쁜 상태를 모두 씻는다 */
  washes?: true;
}

const I = (d: ItemDef): ItemDef => ({ ...d, desc: fill(d.desc, d) });

export const ITEMS: Record<ItemId, ItemDef> = {
  meat: I({ id: 'meat', name: '고기', icon: 'it_meat', sfx: 'eat', desc: '체력을 {hp%} 채운다', price: 18, hp: 0.4 }),
  wine: I({ id: 'wine', name: '식혜', icon: 'it_wine', sfx: 'drink', desc: '마력을 {mp%} 채운다', price: 22, mp: 0.5 }),
  ginseng: I({ id: 'ginseng', name: '산삼', icon: 'ginseng', sfx: 'eat', desc: '쓰러진 사람을 체력 {raise%}로 일으킨다', price: 90, raise: 0.6 }),
  talisman: I({ id: 'talisman', name: '부적', icon: 'talisman', sfx: 'page', desc: '나쁜 상태를 모두 씻고 체력을 {hp%} 채운다', price: 40, hp: 0.15, washes: true }),
};

export const ITEM_IDS: ItemId[] = ['meat', 'wine', 'ginseng', 'talisman'];
/** 싸우지 않을 때도 쓸 데가 있는 것 */
export const FIELD_ITEMS: ItemId[] = ITEM_IDS.filter((id) => !ITEMS[id].raise && !ITEMS[id].washes);
