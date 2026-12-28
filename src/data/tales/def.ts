import type { BossId, ClassId, FloorId, MobId, Pt, SlotId, TaleCharmId, TaleId } from '../../core/types';
import type { AffixId } from '../gear';
import type { PlaceId } from '../town';
import type { Step } from '../story/step';

// 곁 이야기 하나를 적는 틀. 여는 때, 들를 곳, 장면, 보상이 한곳에 모인다

/** 들를 곳에 서 있는 것의 생김새. user는 쪽지의 번호, look은 마을 사람 그림의 이름, props는 나란히 놓을 소품 그림의 이름이다 */
export type Stand = { user: string } | { name: string; look: string } | { mob: MobId } | { lord: BossId } | { props: string[] };

/** 들를 곳. folk는 마을에 선 사람의 번호, town은 장소로 치지 않는 마을의 한 칸이다 */
export type Where = { place: PlaceId } | { folk: string } | { town: Pt; stand?: Stand } | { floor: FloorId; stand: Stand };

export interface Stage {
  /** 저장본에 남는다. 이름을 바꾸거나 다른 뜻으로 다시 쓰지 않는다 */
  id: string;
  at: Where;
  /** 먼저 한 번 이겨야 하는 왕 */
  beat?: BossId;
  /** 떡을 건네 사귄 길동무가 있어야 한다 */
  buddy?: true;
  /** 일지에 적는 할 일 */
  todo: string;
  steps: Step[];
}

export type Gift = { charm: TaleCharmId } | { gear: HeirloomId } | { forge: SlotId };

export interface Tale {
  id: TaleId;
  name: string;
  /** 여는 때. mates는 만난 동료의 수, lords는 주인을 이만큼 이긴 뒤의 마을 장면을 본 다음이고, newyear는 새해 이튿날의 소식을 들은 다음이다 */
  opens: { mates: number } | { lords: number } | { newyear: true };
  stages: Stage[];
  /** 고른 답의 깃발마다 받는 것. 깃발이 없으면 누구나 받는다 */
  gifts: { on?: string; gift: Gift }[];
}

/** 세상에 하나뿐인 장비 */
export interface Heirloom {
  /** 장비의 번호. 주운 장비는 1부터라서 0보다 작은 수로 가른다. 저장본에 남는다 */
  no: number;
  cls: ClassId;
  slot: SlotId;
  name: string;
  affixes: AffixId[];
}

export type HeirloomId = 'ringknife' | 'sillcoat' | 'farwhisk' | 'quiltrobe' | 'lampstaff' | 'rainstaff' | 'sashblade' | 'finalmail';

/** 고른 답을 적는 깃발 */
export const answer = (id: TaleId, key: string): string => `tale:${id}:${key}`;
