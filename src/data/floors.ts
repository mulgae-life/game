import type { FloorId, MobId } from '../core/types';

export interface FloorDef {
  id: FloorId;
  name: string;
  /** 굴 입구 팻말에 적힌 권장 레벨 */
  advise: number;
  shape: 'open' | 'cave';
  w: number;
  h: number;
  groups: MobId[][];
  count: number;
  chests: number;
  /** 가까이 가면 쫓아오는지 */
  hostile: boolean;
  boss?: MobId[];
  bg: string;
}

export const FLOORS: FloorDef[] = [
  {
    id: 'meadow', name: '성 밖 풀밭', advise: 5, shape: 'open', w: 26, h: 24,
    groups: [['squirrel'], ['rabbit'], ['squirrel', 'squirrel'], ['squirrel', 'rabbit'], ['rabbit', 'rabbit'], ['squirrel', 'squirrel', 'rabbit']],
    count: 6, chests: 1, hostile: false, bg: 'bg_field',
  },
  {
    id: 'ratden', name: '쥐굴', advise: 7, shape: 'cave', w: 32, h: 28,
    groups: [['rat', 'rat'], ['rat', 'bat'], ['snake', 'rat'], ['rat', 'rat', 'bat'], ['snake', 'bat', 'bat'], ['snake', 'snake', 'bat']],
    count: 7, chests: 2, hostile: true, bg: 'bg_cave',
  },
  {
    id: 'foxden', name: '여우굴', advise: 9, shape: 'cave', w: 32, h: 30,
    groups: [['fox', 'fox'], ['fox', 'firefox'], ['fox', 'fox', 'firefox'], ['fox', 'firefox', 'firefox']],
    count: 6, chests: 2, hostile: true, boss: ['gumiho'], bg: 'bg_den',
  },
];
