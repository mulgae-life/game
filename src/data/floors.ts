import type { BossId, DenId, FloorId, MobId, RegionId, RingId, StoryRegion } from '../core/types';
import { ALL_DENS, DEN_IDS, denFloor, denOf, denProp, type DenDef, type DenPropKind, type ShapeId } from './dens';
import { LOOP_LEVELS } from './mobs';

/** 소품 이름. 끝의 0·1은 모양이 다른 것, 끝에 숫자가 없으면 움직이는 것 */
export type PropKind =
  | 'tree0' | 'tree1' | 'bush0' | 'rock0' | 'rock1' | 'stump0' | 'stalag0' | 'bones0' | 'torch' | 'gate0' | 'shrine0' | 'sign0' | 'altar0' | 'wisp' | 'web0'
  | 'jangseung0' | 'jangseung1' | 'pinenight0' | 'pinenight1' | 'reed0' | 'reed1' | 'mooncart0' | 'dokfire'
  | 'statue0' | 'bell0' | 'talisman0' | 'lantern' | 'coffin0' | 'drum0' | 'web1'
  | 'lotus0' | 'lotus1' | 'coral0' | 'shell0' | 'wreck0' | 'pillar0' | 'bubble'
  | 'gatepiece0' | 'floating0' | 'floating1' | 'lostsign0' | 'cursor' | 'savestone0'
  | 'willow' | 'inn' | 'smithy' | 'school' | 'board' | 'gate' | 'stele' | 'well' | 'house0' | 'house1' | 'jars' | 'lamp' | 'sotdae' | 'stall0' | 'stall1' | 'stall2' | 'table' | 'haystack'
  | 'cushion' | 'wall' | 'wall1' | 'wall2' | 'wallv' | 'lily0' | 'lily1' | 'reeds'
  | 'maw0' | 'maw1' | 'maw2' | 'rope0' | 'rubble0'
  | DenPropKind;

export interface RegionDef {
  id: RegionId;
  /** 사냥터의 순서. 0부터. 곁 사냥터는 딸린 큰 사냥터와 그다음 사이의 값이다 */
  tier: number;
  /** 곁 사냥터가 딸려 있는 큰 사냥터. 그곳의 주인을 이기면 열린다 */
  land?: StoryRegion;
  /** 처음 생기는 바퀴. 없으면 처음부터 있다 */
  since?: number;
  /** 이 주인이나 왕을 한 번이라도 이겨야 생긴다 */
  after?: BossId;
  /** 땅의 둘레가 아니라 따로 묶어 보이는 곳 */
  ring?: RingId;
  /** 호랑이굴에만 있는 곳이 처음 나오는 굴의 층 */
  deep?: number;
  /** 굴의 방마다 꼭 하나 두는 소품 */
  sign?: PropKind;
  name: string;
  /** 팻말에 적힌 권장 레벨 */
  advise: number;
  boss: BossId;
  /** 주인이 나타날 때 이름 아래에 적는 말 */
  bossTitle: string;
  /** 이야기가 끝난 뒤 다시 만날 때 적는 말. 없으면 처음과 같다 */
  bossAgain?: string;
  shape: ShapeId;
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
  /** 왕의 자리가 양옆으로 차지하는 칸과, 왕이 그 자리에서 몇 칸 앞에 서는지. 없으면 제단 한 칸이고 바로 앞에 선다 */
  seat?: { side: number; back: number };
}

/** 곁 사냥터의 순서. 나중에 생긴 곳은 그 바퀴에서 권장 레벨이 비슷한 큰 사냥터를 따른다 */
function tierOf({ land, advise, since = 0 }: DenDef): number {
  const lands = Object.keys(STORY).length;
  return since === 0 ? STORY[land].tier + 0.5 : ((advise - since * LOOP_LEVELS - STORY.meadow.advise) * lands) / LOOP_LEVELS;
}

function den(id: DenId): RegionDef {
  const { land, since, after, ring, deep, sign, name, advise, king, lord, shape, props, scatter, seat } = denOf(id);
  return {
    id, tier: tierOf(denOf(id)), land, since, after, ring, deep, sign: sign ? denProp(id, sign) : undefined, name, advise, boss: king, bossTitle: lord.title, shape, hostile: true,
    props: Object.entries(props).flatMap(([prop, { count = 1 }]) => new Array<PropKind>(count).fill(denProp(id, prop))), scatter, altar: denProp(id, 'seat'), seat: { side: seat.shade[0], back: seat.back },
  };
}

const STORY: Record<StoryRegion, RegionDef> = {
  meadow: { id: 'meadow', tier: 0, name: '성 밖 풀밭', advise: 5, boss: 'tusk', bossTitle: '풀밭의 터줏대감', shape: 'open', hostile: false, props: ['tree0', 'tree1', 'tree0', 'bush0', 'rock0', 'rock1', 'stump0'], scatter: 30 },
  ratden: { id: 'ratden', tier: 1, name: '쥐굴', advise: 8, boss: 'ratlord', bossTitle: '손톱 먹은 쥐', bossAgain: '스스로 말하길 서 선비', shape: 'cave', hostile: true, props: ['stalag0', 'rock0', 'bones0', 'web0', 'torch'], scatter: 14 },
  foxden: { id: 'foxden', tier: 2, name: '여우굴', advise: 11, boss: 'gumiho', bossTitle: '구백구십구 일을 기다린 여우', bossAgain: '천 일을 채운 여우', shape: 'cave', hostile: true, props: ['stalag0', 'rock0', 'bones0', 'wisp'], scatter: 14 },
  goblin: { id: 'goblin', tier: 3, name: '반달 고개', advise: 14, boss: 'dokkaebi', bossTitle: '심심해서 못 견디는', shape: 'open', hostile: true, props: ['pinenight0', 'pinenight1', 'reed0', 'reed1', 'reed0', 'jangseung0', 'jangseung1', 'dokfire', 'mooncart0'], scatter: 32, mimic: { odds: 0.35, mobs: ['broom', 'dokbul'] } },
  haunt: { id: 'haunt', tier: 4, name: '달 없는 절', advise: 17, boss: 'reaper', bossTitle: '마감이 끝나지 않는', bossAgain: '오늘은 출석만', shape: 'cave', hostile: true, props: ['statue0', 'bell0', 'talisman0', 'lantern', 'coffin0', 'drum0', 'web1', 'talisman0'], scatter: 15 },
  lake: { id: 'lake', tier: 5, name: '이무기 늪', advise: 20, boss: 'imugi', bossTitle: '천 년째 용이 되지 못한', bossAgain: '오늘은 몸만 푸는', shape: 'cave', hostile: true, props: ['lotus0', 'lotus1', 'coral0', 'shell0', 'wreck0', 'pillar0', 'bubble'], scatter: 16, pools: 5 },
  void: { id: 'void', tier: 6, name: '하늘문', advise: 23, boss: 'bulgasari', bossTitle: '새해를 삼킨 것', bossAgain: '못을 다 주워 먹고 온 것', shape: 'cave', hostile: true, props: ['gatepiece0', 'floating0', 'floating1', 'lostsign0', 'cursor', 'savestone0'], scatter: 14, altar: 'gatepiece0' },
};
export const REGIONS: Record<RegionId, RegionDef> = { ...STORY, ...(Object.fromEntries(ALL_DENS.map((id) => [id, den(id)])) as Record<DenId, RegionDef>) };

/** 이야기가 흐르는 사냥터. 곁 사냥터는 DEN_IDS에, 호랑이굴에만 있는 곳은 DEEP_DENS에 있다 */
export const REGION_IDS: StoryRegion[] = ['meadow', 'ratden', 'foxden', 'goblin', 'haunt', 'lake', 'void'];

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

/** 이야기를 따라가는 층. 처음부터 끝까지 이 차례로 열린다 */
export const FLOORS: FloorDef[] = [
  F('meadow', 0, false, 24, 22, 4, 1, [['squirrel'], ['hopper'], ['squirrel', 'squirrel'], ['squirrel', 'hopper']]),
  F('meadow', 1, true, 26, 24, 5, 1, [['hopper', 'hopper'], ['squirrel', 'pheasant'], ['hopper', 'pheasant'], ['squirrel', 'squirrel', 'hopper'], ['hopper', 'squirrel', 'pheasant']]),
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

/** 곁 사냥터까지 모든 층. run.depth가 이 배열의 번호이고 저장본에 남으므로, 있던 층의 차례를 바꾸지 않는다 */
export const ALL_FLOORS: FloorDef[] = [...FLOORS, ...ALL_DENS.map((id): FloorDef => ({ id: denFloor(id), region: id, stage: 0, last: true, ...denOf(id).floor }))];

/** 이 사냥터의 층들 */
export const floorsOf = (r: RegionId): FloorDef[] => ALL_FLOORS.filter((f) => f.region === r);
/** 이 사냥터에 사는 몹. 먼저 만나는 차례대로 */
export const dwellers = (r: RegionId): MobId[] => [...new Set(floorsOf(r).flatMap((f) => f.groups.flat()))];

/** 사냥터의 첫 층 번호 */
export const firstFloor = (r: RegionId): number => ALL_FLOORS.findIndex((f) => f.region === r);
/** 이 큰 사냥터의 둘레에 있는 곁 사냥터. 호랑이굴에만 있는 곳과 따로 묶은 곳은 어디에도 딸리지 않는다 */
export const densIn = (r: RegionId): DenId[] => DEN_IDS.filter((id) => denOf(id).land === r && !denOf(id).ring);
/** 이야기 밖의 사냥터인지. 곁 사냥터와 호랑이굴에만 있는 곳이다 */
export const isDen = (r: RegionId): r is DenId => (ALL_DENS as RegionId[]).includes(r);
/** 이 사냥터를 묶은 것. 땅에 딸린 곳이면 없다 */
export const ringOf = (r: RegionId): RingId | undefined => (isDen(r) ? denOf(r).ring : undefined);
/** 곁 사냥터면 딸린 큰 사냥터, 아니면 그대로 */
export const landOf = (r: RegionId): StoryRegion => (isDen(r) ? denOf(r).land : r);
