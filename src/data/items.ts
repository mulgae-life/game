import type { ItemId } from '../core/types';

export interface ItemDef {
  id: ItemId;
  name: string;
  icon: string;
  desc: string;
  price: number;
  /** 최대치에 견준 회복 비율 */
  amount: number;
}

export const ITEMS: Record<ItemId, ItemDef> = {
  meat: { id: 'meat', name: '고기', icon: 'it_meat', desc: '체력을 40% 채운다', price: 18, amount: 0.4 },
  wine: { id: 'wine', name: '동동주', icon: 'it_wine', desc: '마력을 50% 채운다', price: 22, amount: 0.5 },
  ginseng: { id: 'ginseng', name: '산삼', icon: 'ginseng', desc: '쓰러진 사람을 체력 60%로 일으킨다', price: 90, amount: 0.6 },
  talisman: { id: 'talisman', name: '부적', icon: 'talisman', desc: '나쁜 상태를 모두 씻고 체력을 15% 채운다', price: 40, amount: 0.15 },
};

export const ITEM_IDS: ItemId[] = ['meat', 'wine', 'ginseng', 'talisman'];
