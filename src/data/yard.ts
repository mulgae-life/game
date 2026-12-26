import type { FloorId, MobId } from '../core/types';

/** 서당 연습장에 세우는 허수아비. 이긴 적이 있는 주인은 core/yard.ts가 덧붙인다 */
export interface DummyDef {
  id: string;
  name: string;
  desc: string;
  mob: MobId;
  /** 하나마다 서는 줄. 0 앞줄, 1 뒷줄 */
  rows: (0 | 1)[];
  /** 자료에 적힌 체력에 곱하는 배율 */
  tough: number;
  /** 주인을 대신해 선다. 주인처럼 흡기공이 통하지 않고, 기세가 빨리 찬다 */
  lordly?: boolean;
}

export const DUMMIES: DummyDef[] = [
  { id: 'one', name: '허수아비 하나', desc: '주인을 대신해 선다. 한 적을 얼마나 빨리 쓰러뜨리는지 본다.', mob: 'straw', rows: [0], tough: 0.9, lordly: true },
  { id: 'many', name: '허수아비 셋', desc: '앞에 둘, 뒤에 하나가 선다. 여럿을 치는 기술을 본다.', mob: 'straw', rows: [0, 0, 1], tough: 0.38 },
];

/** 허수아비가 선 풀밭 */
export const YARD_FLOOR: FloorId = 'meadow1';
