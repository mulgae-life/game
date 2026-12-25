import type { BossId, FloorId, MobId, RegionId } from '../core/types';

/** 소품 이름. 끝의 0·1은 모양이 다른 것, 끝에 숫자가 없으면 움직이는 것 */
export type PropKind =
  | 'tree0' | 'tree1' | 'bush0' | 'rock0' | 'rock1' | 'stump0' | 'stalag0' | 'bones0' | 'torch' | 'gate0' | 'shrine0' | 'sign0' | 'altar0' | 'wisp' | 'web0'
  | 'jangseung0' | 'jangseung1' | 'pinenight0' | 'pinenight1' | 'reed0' | 'reed1' | 'mooncart0' | 'dokfire'
  | 'statue0' | 'bell0' | 'talisman0' | 'lantern' | 'coffin0' | 'drum0' | 'web1'
  | 'lotus0' | 'lotus1' | 'coral0' | 'shell0' | 'wreck0' | 'pillar0' | 'bubble'
  | 'gatepiece0' | 'floating0' | 'floating1' | 'lostsign0' | 'cursor' | 'savestone0'
  | 'willow' | 'inn' | 'smithy' | 'school' | 'board' | 'gate' | 'stele' | 'well' | 'house0' | 'house1' | 'jars' | 'lamp' | 'sotdae' | 'stall0' | 'stall1' | 'stall2' | 'table' | 'haystack'
  | 'wall' | 'wall1' | 'wall2' | 'wallv' | 'lily0' | 'lily1' | 'reeds';

export interface RegionDef {
  id: RegionId;
  /** 사냥터의 순서. 0부터 */
  tier: number;
  name: string;
  /** 팻말에 적힌 권장 레벨 */
  advise: number;
  boss: BossId;
  /** 주인이 나타날 때 이름 아래에 적는 말 */
  bossTitle: string;
  /** 이야기가 끝난 뒤 다시 만날 때 적는 말. 없으면 처음과 같다 */
  bossAgain?: string;
  /** 이야기 속 시각 */
  clock: string;
  shape: 'open' | 'cave';
  /** 가까이 가면 쫓아오는지 */
  hostile: boolean;
  props: PropKind[];
  scatter: number;
  /** 상자가 덤벼드는 확률과 그때 나오는 무리 */
  mimic?: { odds: number; mobs: MobId[] };
  /** 바닥에 고인 물웅덩이의 수 */
  pools?: number;
  /** 주인이 기다리는 제단. 없으면 altar0 */
  altar?: PropKind;
}

export const REGIONS: Record<RegionId, RegionDef> = {
  meadow: { id: 'meadow', tier: 0, name: '성 밖 풀밭', advise: 5, boss: 'tusk', bossTitle: '풀밭의 터줏대감', clock: '18:40', shape: 'open', hostile: false, props: ['tree0', 'tree1', 'tree0', 'bush0', 'rock0', 'rock1', 'stump0'], scatter: 30 },
  ratden: { id: 'ratden', tier: 1, name: '쥐굴', advise: 8, boss: 'ratlord', bossTitle: '손톱 먹은 쥐', bossAgain: '스스로 말하길 진짜사람1', clock: '19:30', shape: 'cave', hostile: true, props: ['stalag0', 'rock0', 'bones0', 'web0', 'torch'], scatter: 14 },
  foxden: { id: 'foxden', tier: 2, name: '여우굴', advise: 11, boss: 'gumiho', bossTitle: '구백구십구 일을 기다린 여우', bossAgain: '천 일을 채운 여우', clock: '20:20', shape: 'cave', hostile: true, props: ['stalag0', 'rock0', 'bones0', 'wisp'], scatter: 14 },
  goblin: { id: 'goblin', tier: 3, name: '도깨비 고개', advise: 14, boss: 'dokkaebi', bossTitle: '심심해서 못 견디는', clock: '21:10', shape: 'open', hostile: true, props: ['pinenight0', 'pinenight1', 'reed0', 'reed1', 'reed0', 'jangseung0', 'jangseung1', 'dokfire', 'mooncart0'], scatter: 32, mimic: { odds: 0.35, mobs: ['broom', 'dokbul'] } },
  haunt: { id: 'haunt', tier: 4, name: '달 없는 절', advise: 17, boss: 'reaper', bossTitle: '마지막 야근', bossAgain: '오늘은 출석만', clock: '22:00', shape: 'cave', hostile: true, props: ['statue0', 'bell0', 'talisman0', 'lantern', 'coffin0', 'drum0', 'web1', 'talisman0'], scatter: 15 },
  lake: { id: 'lake', tier: 5, name: '이무기 늪', advise: 20, boss: 'imugi', bossTitle: '천 년째 용이 되지 못한', bossAgain: '오늘은 몸만 푸는', clock: '22:50', shape: 'cave', hostile: true, props: ['lotus0', 'lotus1', 'coral0', 'shell0', 'wreck0', 'pillar0', 'bubble'], scatter: 16, pools: 5 },
  void: { id: 'void', tier: 6, name: '하늘문', advise: 23, boss: 'bulgasari', bossTitle: '아무도 이기지 못한 것', bossAgain: '못을 다 주워 먹고 온 것', clock: '23:30', shape: 'cave', hostile: true, props: ['gatepiece0', 'floating0', 'floating1', 'lostsign0', 'cursor', 'savestone0'], scatter: 14, altar: 'gatepiece0' },
};

export const REGION_IDS: RegionId[] = ['meadow', 'ratden', 'foxden', 'goblin', 'haunt', 'lake', 'void'];

export interface FloorDef {
  id: FloorId;
  region: RegionId;
  /** 사냥터 안에서 몇 번째 층인지. 0부터 */
  stage: number;
  /** 이 사냥터의 마지막 층. 끝에서 주인이 기다린다 */
  last: boolean;
  w: number;
  h: number;
  /** 약한 무리부터 적는다. 앞쪽 절반이 입구 가까이에 놓인다 */
  groups: MobId[][];
  count: number;
  chests: number;
}

const F = (region: RegionId, stage: number, last: boolean, w: number, h: number, count: number, chests: number, groups: MobId[][]): FloorDef => ({
  id: `${region}${stage + 1}` as FloorId, region, stage, last, w, h, groups, count, chests,
});

/** 처음부터 끝까지의 층. run.depth가 이 배열의 번호다 */
export const FLOORS: FloorDef[] = [
  F('meadow', 0, false, 24, 22, 4, 1, [['squirrel'], ['rabbit'], ['squirrel', 'squirrel'], ['squirrel', 'rabbit']]),
  F('meadow', 1, true, 26, 24, 5, 1, [['rabbit', 'rabbit'], ['squirrel', 'pheasant'], ['rabbit', 'pheasant'], ['squirrel', 'squirrel', 'rabbit'], ['rabbit', 'squirrel', 'pheasant']]),
  F('ratden', 0, false, 30, 26, 5, 1, [['rat', 'rat'], ['rat', 'bat'], ['snake', 'rat'], ['rat', 'bat', 'bat']]),
  F('ratden', 1, true, 32, 28, 5, 2, [['rat', 'rat', 'bat'], ['snake', 'bat', 'bat'], ['snake', 'snake'], ['snake', 'rat', 'bat'], ['snake', 'snake', 'bat']]),
  F('foxden', 0, false, 30, 26, 5, 1, [['fox', 'fox'], ['fox', 'firefox'], ['fox', 'whitefox'], ['fox', 'fox', 'firefox']]),
  F('foxden', 1, true, 32, 30, 5, 2, [['fox', 'firefox', 'whitefox'], ['fox', 'fox', 'whitefox'], ['fox', 'firefox', 'firefox'], ['fox', 'fox', 'firefox']]),
  F('goblin', 0, false, 28, 26, 5, 1, [['broom', 'dokbul'], ['onefoot', 'dokbul'], ['broom', 'broom'], ['broom', 'dokbul', 'dokbul']]),
  F('goblin', 1, true, 30, 28, 5, 2, [['onefoot', 'broom'], ['onefoot', 'dokbul', 'dokbul'], ['broom', 'broom', 'dokbul'], ['onefoot', 'broom', 'dokbul'], ['onefoot', 'onefoot']]),
  F('haunt', 0, false, 30, 26, 5, 1, [['egg', 'egg'], ['egg', 'maiden'], ['shade', 'egg'], ['shade', 'maiden']]),
  F('haunt', 1, true, 32, 28, 5, 2, [['egg', 'egg', 'maiden'], ['shade', 'egg', 'maiden'], ['shade', 'shade'], ['egg', 'maiden', 'maiden'], ['shade', 'shade', 'maiden']]),
  F('lake', 0, false, 30, 26, 5, 1, [['drowned', 'crab'], ['turtle', 'drowned'], ['crab', 'crab'], ['drowned', 'drowned']]),
  F('lake', 1, true, 32, 30, 5, 2, [['drowned', 'crab', 'crab'], ['turtle', 'drowned', 'drowned'], ['crab', 'turtle', 'drowned'], ['turtle', 'turtle', 'crab']]),
  F('void', 0, true, 34, 30, 7, 2, [['xsquirrel', 'xsquirrel', 'xbat'], ['xfox', 'xbat', 'xbat'], ['lostwarrior', 'losttaoist'], ['lostrogue', 'lostmage'], ['xfox', 'xfox', 'losttaoist'], ['lostwarrior', 'lostrogue', 'lostmage'], ['lostwarrior', 'lostmage', 'losttaoist']]),
];

/** 이 사냥터에 사는 몹. 먼저 만나는 차례대로 */
export const dwellers = (r: RegionId): MobId[] => [...new Set(FLOORS.filter((f) => f.region === r).flatMap((f) => f.groups.flat()))];

/** 사냥터의 첫 층 번호 */
export const firstFloor = (r: RegionId): number => FLOORS.findIndex((f) => f.region === r);
