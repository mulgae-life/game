import type { CharmId, ClassId, KingId, StoryRegion } from '../core/types';

// 호랑이굴. 결말 이튿날부터 있다. 층마다 굴이 삼킨 사냥터가 하나씩 나오고, 길 셋 가운데 하나를 골라 내려간다

export const CAVE = {
  name: '호랑이굴',
  /** 열쇠를 물고 있는 왕. 한 번이라도 이기면 열린다 */
  key: 'clocktiger',
  /** 이만큼 내려갈 때마다 호랑이가 기다린다. 이긴 호랑이의 아래층에서 다시 시작한다 */
  stretch: 10,
  /** 묶음마다 싸우지 않고 숨을 돌리는 층. 여기까지 내려간 뒤에는 여기서도 다시 시작한다 */
  rest: 5,
  /** 첫 층의 레벨과 한 층마다 오르는 레벨 */
  level: { first: 30, step: 0.6 },
  /**
   * 적이 같은 레벨의 바깥 적보다 센 배율. 첫 층에서 at이고 한 층마다 up만큼 곱으로 오른다.
   * 레벨만 올리면 장비와 노리개도 함께 좋아져서 내려갈수록 쉬워진다. 체력은 싸움이 길어지지 않게 조금만 올린다
   */
  might: {
    pack: { hp: { at: 1, up: 0.005 }, atk: { at: 1.3, up: 0.027 } },
    boss: { hp: { at: 0.8, up: 0.005 }, atk: { at: 1, up: 0.025 } },
  },
  /** 굴에만 있는 사냥터가 처음 나오는 묶음에서, 그곳이 나오는 층들 */
  haunts: [1, 4, 7],
  /** 미끄럼틀이 내려가는 층수 */
  slide: 3,
  /** 묶음마다 한 사람이 다는 노리개의 수. 더 내려가면 마지막 수를 따른다 */
  charms: [2, 3, 4, 5],
  /** 여기부터 가장 센 무리에, 그다음 무리에 다른 사냥터의 몹이 하나씩 낀다 */
  mixed: [6, 21, 41],
  /** 호랑이를 이기면 이 가운데 하나를 고른다 */
  picks: 3,
} as const;

/** 묶음마다 기다리는 호랑이. 끝까지 가면 처음부터 다시 나온다 */
export const TIGERS: KingId[] = ['flametiger', 'cursetiger', 'clocktiger', 'papertiger', 'sangun'];

/** 묶음마다 굴이 삼킨 땅. 더 내려가면 모든 땅이 나온다 */
export const SWALLOWED: StoryRegion[][] = [['meadow', 'ratden', 'foxden'], ['foxden', 'goblin', 'haunt'], ['haunt', 'lake', 'void']];

/** 노리개를 알아서 달 때 직업마다 먼저 고르는 것. 여기에 없는 것은 얻은 차례로 단다 */
export const SUITS: Record<ClassId, readonly CharmId[]> = {
  warrior: ['ironscale', 'dragonscale', 'cranesleeve', 'feeler', 'roachhorn', 'twofacefan', 'tusk', 'snowscarf', 'snailhouse', 'burrthorn', 'pupbell', 'drumstick', 'beetlehorn', 'strawshoes', 'wellpail'],
  rogue: ['lagtusk', 'owleye', 'storkclog', 'hyenafang', 'millwheel', 'mantisscythe', 'tigerclaw', 'twofacefan', 'pollen', 'gamtu', 'moltskin', 'tagflag', 'strawshoes', 'sporebag'],
  mage: ['foxbead', 'starchart', 'strawtube', 'tigerember', 'patchnote', 'mainspring', 'beads', 'eaglefeather', 'toadbelly', 'spool', 'dragonscale', 'sporebag', 'drycanteen'],
  taoist: ['deathcoin', 'gat', 'redstring', 'inkstone', 'blossom', 'croaksac', 'pearl', 'beads', 'toadbelly', 'croctear', 'moltskin', 'torntalisman', 'stonebuddha', 'honeypot', 'oldroot'],
};

export type PrizeId = 'cairn' | 'peddler' | 'spring' | 'chest' | 'slide' | 'king';
/** 길 끝에 있는 것. share는 섞이는 몫, says는 그 길 앞에 서면 보이는 말이다. 뒤에 적힌 것일수록 센 무리가 앞을 지킨다 */
export const PRIZES: Record<PrizeId, { share: number; says: string }> = {
  cairn: { share: 2, says: '길 끝의 돌탑에서 소원을 빈다' },
  peddler: { share: 1.5, says: '길 끝에 떠돌이 장수가 있다' },
  spring: { share: 2.5, says: '길 끝의 샘에서 기운을 채운다' },
  chest: { share: 5, says: '길 끝의 상자에 장비가 들어 있다' },
  slide: { share: 1, says: `혀를 타면 ${CAVE.slide}층을 내려간다` },
  king: { share: 1.3, says: '이기면 왕과 상자가 장비를 하나씩 준다' },
};
export const TIGER_SAYS = '이기면 장비 셋 가운데 하나를 고른다';

export const caveName = (floor: number): string => `${CAVE.name} ${floor}층`;
/** 몇 번째 묶음인지. 0부터 */
export const stretchOf = (floor: number): number => Math.floor((floor - 1) / CAVE.stretch);
/** 묶음의 몇 번째 층인지. 1부터 */
export const stepIn = (floor: number): number => ((floor - 1) % CAVE.stretch) + 1;
/** 이 층의 적이 서는 레벨 */
export const caveLevel = (floor: number): number => Math.round(CAVE.level.first + CAVE.level.step * (floor - 1));
/** 이 층의 무리와 왕이 같은 레벨의 바깥 적보다 센 배율 */
export function caveMight(floor: number): Record<'pack' | 'boss', { hp: number; atk: number }> {
  const rise = ({ at, up }: { at: number; up: number }): number => at * (1 + up) ** (floor - 1);
  const { pack, boss } = CAVE.might;
  return { pack: { hp: rise(pack.hp), atk: rise(pack.atk) }, boss: { hp: rise(boss.hp), atk: rise(boss.atk) } };
}
/** 이 층에서 한 사람이 다는 노리개의 수 */
export const charmsAt = (floor: number): number => CAVE.charms[Math.min(stretchOf(floor), CAVE.charms.length - 1)]!;
/** 이 층에 다른 사냥터의 몹이 끼는 무리의 수 */
export const mixedAt = (floor: number): number => CAVE.mixed.filter((from) => floor >= from).length;
/** 이 층을 지키는 호랑이 */
export const tigerAt = (floor: number): KingId => TIGERS[stretchOf(floor) % TIGERS.length]!;
/** 길 셋이 갈라지는 방, 쉬는 방, 호랑이가 있는 방 */
export const hallOf = (floor: number): 'roads' | 'rest' | 'tiger' => (stepIn(floor) === CAVE.stretch ? 'tiger' : stepIn(floor) === CAVE.rest ? 'rest' : 'roads');
