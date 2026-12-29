import { DEN_PROPS } from '../data/dens';
import type { PropKind } from '../data/floors';

// 지도에 놓인 것 가운데 그냥 서 있는 그림이 아닌 것

/** 움직이는 그림. 칸의 차례, 초당 장수, 한 바퀴 뒤에 쉬는 시간(ms) */
interface Motion {
  order: number[];
  fps: number;
  rest?: number;
}

interface PropLook {
  moves?: Motion;
  /** 물 위에 뜨거나 바닥에 깔려 사람보다 아래에 그린다 */
  flat?: boolean;
  /** 어두운 곳에서 번지는 불빛. 발치에서 잰 높이와 빛깔 */
  light?: { up: number; tint?: number };
  /** 공중에서 오르내리는 데 걸리는 시간(ms) */
  floats?: number;
  /** 햇빛이 없는 곳에서 쓰는 그림 */
  dark?: string;
  /** 이어진 담이라 키가 커도 뒤에 선 사람에게 비켜 주지 않는다 */
  wall?: boolean;
  /** 그림 어디를 눌러도 찾아가는 것. here는 이 소품에게, exit는 다음 층으로 나가는 칸으로 간다 */
  leads?: 'here' | 'exit';
}

const FLAME: Motion = { order: [0, 1, 2], fps: 7 };
const BLUE = 0x70b0e0;

export const PROP_LOOKS: Partial<Record<PropKind | 'spring' | 'note' | 'tale' | 'glint', PropLook>> = {
  torch: { moves: FLAME, light: { up: 36 } },
  wisp: { moves: FLAME, light: { up: 14, tint: BLUE }, floats: 1300 },
  dokfire: { moves: FLAME, light: { up: 14, tint: BLUE }, floats: 1300 },
  lantern: { moves: { order: [0, 0, 1, 0, 0, 2, 1], fps: 5 }, light: { up: 32 } },
  lamp: { moves: { order: [0, 1], fps: 2.4 }, light: { up: 36 } },
  bubble: { moves: { order: [0, 1, 2], fps: 4.5, rest: 1600 }, flat: true },
  cursor: { moves: { order: [0, 1, 2], fps: 2.5 } },
  spring: { moves: { order: [0, 1, 2], fps: 4 } },
  note: { moves: { order: [0, 1], fps: 2 } },
  tale: { moves: { order: [0, 1], fps: 2 } },
  glint: { moves: { order: [0, 1, 2, 1], fps: 6, rest: 900 } },
  cushion: { flat: true },
  lily0: { flat: true },
  lily1: { flat: true },
  lotus0: { flat: true },
  lotus1: { flat: true },
  floating0: { floats: 2400 },
  floating1: { floats: 2400 },
  shrine0: { dark: 'shrinenight0', leads: 'here' },
  gate0: { leads: 'exit' },
  maw0: { leads: 'here' },
  maw1: { leads: 'here' },
  maw2: { leads: 'here' },
  rope0: { light: { up: 60 }, leads: 'here' },
  wall: { wall: true },
  wall1: { wall: true },
  wall2: { wall: true },
  wallv: { wall: true },
  // 곁 사냥터의 것은 그곳의 자료에 함께 적혀 있다
  ...Object.fromEntries(Object.entries(DEN_PROPS).map(([name, d]) => [name, { moves: d!.moves, light: d!.light, flat: d!.wet !== undefined }])),
};
