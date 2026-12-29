import type { LordId, Pt } from '../core/types';
import type { PropKind } from './floors';

// 버들골의 지도. 사냥터와 달리 손으로 놓는다

export type PlaceId = 'gate' | 'willow' | 'inn' | 'smithy' | 'school' | 'board' | 'stele' | 'well';
export type NpcId = 'guard' | 'jumo' | 'smith' | 'teacher';

/** # 성벽, . 풀밭, p 흙길, s 돌마당, w 못 */
export const TOWN_ROWS = [
  '..............................',
  '..............................',
  '##############################',
  '##############################',
  '##############################',
  '.............pppp.............',
  '.............pppp.............',
  '...pppp......pppp.......pppp..',
  '..ppppppppppppppppppppppppppp.',
  '...pppppppppppppppppppppppppp.',
  '...ppp....ssssssssss....ppp...',
  '....pp...ssssssssssss....pp...',
  '....pp..ssssssssssssss...pp...',
  '....pp..ssssssssssssss...pp...',
  '...ppppppsssssssssssssppppppp.',
  '...ppppppssssssssssssspppppp..',
  '..ppp...ssssssssssssss..pp....',
  '...pp...sssssssssssss..ppp....',
  '...ppp....sssssssss....pp.....',
  '..pppppppppppppp......wwwww...',
  '..ppppppppppppp....wwwwwwwww..',
  '...pppp.....ppp...wwwwwwwwww..',
  '............ppp....wwwwwwww...',
  '............ppp...............',
];

export const TOWN_W = TOWN_ROWS[0]!.length;
export const TOWN_H = TOWN_ROWS.length;

/** 마을에 들어설 때 서는 자리. 버드나무를 비켜 서서 위로 걸으면 곧장 성문에 닿는다 */
export const TOWN_START: Pt = { x: 17, y: 16 };

export interface TownProp extends Pt {
  kind: PropKind;
  /** 막는 칸. 왼쪽 위와 크기 */
  solid: [x: number, y: number, w: number, h: number] | null;
}

/** 자리는 그림 아래 가운데가 놓이는 칸이다. 집과 나무의 어울림을 맞추느라 소수로 놓은 것도 있다 */
const P = (kind: PropKind, x: number, y: number, solid: TownProp['solid'] = null): TownProp => ({ kind, x, y, solid });
const one = (kind: PropKind, x: number, y: number): TownProp => P(kind, x, y, [Math.round(x), Math.round(y), 1, 1]);

const WALLS: PropKind[] = ['wall1', 'wall', 'wall2', 'wall', 'wall2', 'wall2', 'wall'];

export const TOWN_PROPS: TownProp[] = [
  P('gate', 15, 5, [13, 4, 5, 2]),
  P('inn', 5, 8, [3, 7, 5, 2]),
  P('smithy', 25, 8, [23, 7, 5, 2]),
  P('willow', 15, 14, [14, 14, 3, 1]),
  P('school', 5, 14, [3, 13, 5, 2]),
  P('house0', 26, 14, [24, 13, 5, 2]),
  P('house1', 6, 22, [4, 21, 5, 2]),
  P('board', 11, 8, [10, 8, 3, 1]),
  P('stele', 20, 9, [19, 9, 2, 1]),
  P('well', 22, 17.4, [21, 17, 2, 1]),
  P('jars', 10.4, 21.4, [9, 21, 3, 1]),
  one('lamp', 12, 6), one('lamp', 18, 6), one('lamp', 8, 10), one('lamp', 19, 18.2),
  one('sotdae', 7, 17.6), one('sotdae', 23, 11.8),
  P('table', 17, 17.6, [16, 18, 3, 1]), P('table', 26, 9.6, [25, 10, 3, 1]),
  one('haystack', 28, 17), one('haystack', 1.4, 21),
  P('lily0', 24, 20.6), P('lily1', 21, 21.4), P('lily1', 25, 21.8),
  P('reeds', 18.3, 22, [18, 22, 1, 1]), P('reeds', 27.8, 20, [28, 20, 1, 1]),
  // 성벽 너머의 숲
  P('tree0', 0.75, 1.9), P('tree1', 3.2, 1.75), P('tree0', 5.75, 1.6), P('tree0', 9.1, 2), P('tree0', 20.3, 1.75), P('tree0', 24.1, 2.1), P('tree1', 26.2, 1.5), P('tree0', 28.25, 1.65),
  one('tree0', 0.8, 7.75), one('tree1', 28, 19), one('bush0', 2, 18.6), one('bush0', 16.2, 22.2), one('bush0', 7.8, 11.2), one('bush0', 22.8, 15.7),
  // 아래 담과 양옆 담
  ...Array.from({ length: 30 }, (_, i) => i).filter((i) => i < 12 || i > 14).map((i) => P(WALLS[i % WALLS.length]!, i, 23, [i, 23, 1, 1])),
  ...[0, 29].flatMap((x) => Array.from({ length: 18 }, (_, i) => P('wallv', x, 4.8 + i, [x, 5 + i, 1, 1]))),
];

/** 돌아온 사람이 늘면 하나씩 서는 노점 */
export const TOWN_STALLS: (TownProp & { need: number })[] = [
  { ...P('stall0', 10, 12.6, [9, 12, 3, 1]), need: 6 },
  { ...P('stall1', 20, 13.6, [19, 13, 3, 1]), need: 12 },
  { ...P('stall2', 10.4, 17, [9, 17, 3, 1]), need: 18 },
];

/** 남쪽 길 끝. 아직 지워진 채라 나가지 못한다 */
export const TOWN_VOID: Pt[] = [{ x: 12, y: 23 }, { x: 13, y: 23 }, { x: 14, y: 23 }];

export interface Place {
  id: PlaceId;
  name: string;
  /** 가까이 갔을 때 단추에 적는 말 */
  act: string;
  /** 설명서에 적는 말 */
  desc: string;
  /** 눌렀을 때 이곳으로 치는 범위 */
  zone: { x: number; y: number; w: number; h: number };
  /** 걸어가 서는 자리 */
  stand: Pt;
  /** 걸어 들어가면 열리는 곳. 나머지는 지나가다 스쳐도 열리지 않는다 */
  door?: boolean;
}

export const PLACES: Place[] = [
  { id: 'gate', name: '성문', act: '사냥터로 나간다', desc: '지도를 펴고 사냥터로 나간다. 한 번 다다른 층은 다음부터 곧장 간다.', zone: { x: 13, y: 1, w: 5, h: 5 }, door: true, stand: { x: 15, y: 6 } },
  { id: 'inn', name: '주막', act: '주막에 들른다', door: true, desc: '돈을 내고 쉬면 모두의 체력과 마력이 가득 찬다. 먹을 것을 사고 도토리를 판다.', zone: { x: 3, y: 5, w: 5, h: 4 }, stand: { x: 5, y: 9 } },
  { id: 'smithy', name: '대장간', act: '장비를 벼린다', door: true, desc: '돈을 주고 무기와 옷을 벼린다. 장비를 바꿔도 벼린 힘은 남는다.', zone: { x: 23, y: 5, w: 5, h: 4 }, stand: { x: 24, y: 9 } },
  { id: 'school', name: '서당', act: '훈장을 만난다', door: true, desc: '레벨이 차면 승급한다. 연습장에서는 잃는 것 없이 겨루어 본다.', zone: { x: 3, y: 11, w: 5, h: 4 }, stand: { x: 5, y: 15 } },
  { id: 'board', name: '게시판', act: '게시판을 읽는다', desc: '마을 사람들의 부탁이 붙어 있다. 들어주면 돈과 물건을 받는다.', zone: { x: 10, y: 7, w: 3, h: 2 }, stand: { x: 11, y: 9 } },
  { id: 'stele', name: '비석', act: '비석을 읽는다', desc: '이룬 기록이 새겨진다.', zone: { x: 19, y: 7, w: 2, h: 3 }, stand: { x: 20, y: 10 } },
  { id: 'willow', name: '버드나무', act: '버드나무 아래에 선다', desc: '주운 쪽지에 답장을 매단다. 답장을 읽은 사람이 마을로 돌아온다.', zone: { x: 13, y: 9, w: 5, h: 6 }, stand: { x: 15, y: 15 } },
  { id: 'well', name: '우물', act: '우물을 들여다본다', desc: '엽전을 던지면 점괘가 떠오른다.', zone: { x: 21, y: 16, w: 2, h: 2 }, stand: { x: 21, y: 18 } },
];

export const NPCS: Record<NpcId, Pt & { name: string; place: PlaceId }> = {
  guard: { x: 17, y: 6, name: '문지기', place: 'gate' },
  jumo: { x: 8, y: 8, name: '주모', place: 'inn' },
  smith: { x: 22, y: 8, name: '대장장이', place: 'smithy' },
  teacher: { x: 8, y: 14, name: '훈장', place: 'school' },
};

/** 버드나무 옆에 서 있는 하늘문 서기의 이름 */
export const CLERK = '하늘문 서기';

/** 일행이 아닌 이웃이 서 있는 자리. 맨 앞은 서기의 자리고, 나머지는 돌아온 차례대로 채운다. 나무와 집에 몸이 가리는 칸과, 버드나무 앞에 늘어선 일행의 바로 아래는 비운다 */
export const BENCH: Pt[] = [
  { x: 18, y: 15 }, { x: 12, y: 15 }, { x: 18, y: 19 }, { x: 22, y: 14 }, { x: 12, y: 18 }, { x: 21, y: 19 }, { x: 11, y: 10 }, { x: 18, y: 10 },
  { x: 20, y: 16 }, { x: 13, y: 20 }, { x: 9, y: 15 }, { x: 21, y: 11 }, { x: 15, y: 19 }, { x: 5, y: 17 }, { x: 25, y: 11 }, { x: 14, y: 8 },
  { x: 7, y: 19 }, { x: 15, y: 21 }, { x: 24, y: 16 }, { x: 3, y: 10 }, { x: 10, y: 19 }, { x: 26, y: 17 }, { x: 4, y: 19 }, { x: 22, y: 10 },
];

/** 데려온 길동무들이 노는 자리. 많으면 정이 깊은 것부터 나와 있다 */
export const TOWN_YARD: Pt[] = [{ x: 9, y: 20 }, { x: 17, y: 21 }, { x: 3, y: 16 }, { x: 2, y: 12 }, { x: 27, y: 11 }];

/** 책력의 열셋째 칸에 이름을 적고 나면 놓이는 방석 */
export const TOWN_CUSHION: Pt = { x: 13, y: 16 };

/** 결말 뒤에 놀러 온 주인들이 서는 자리 */
export const TOWN_LORDS: Record<LordId, Pt> = {
  tusk: { x: 25, y: 17 }, ratlord: { x: 13, y: 9 }, gumiho: { x: 20, y: 18 }, dokkaebi: { x: 7, y: 10 }, reaper: { x: 22, y: 12 }, imugi: { x: 24, y: 19 }, bulgasari: { x: 21, y: 9 },
};
