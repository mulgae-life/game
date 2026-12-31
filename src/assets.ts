import raw from './atlas.json';
import type { ClassId, DenId, Dir, Dress, MobId, RegionId, RingId, StoryRegion } from './core/types';
import { ALL_DENS, denOf } from './data/dens';

/** 그림의 주소와 규격. 지도·전투(Phaser)와 창(DOM)이 함께 쓴다. 좌표는 tools/art/pack.py가 묶는다 */
export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}
export interface Piece extends Rect {
  sheet: string;
}
export interface FxStrip extends Piece {
  frames: number;
  fps: number;
}
/** 전투에 서는 것의 규격. oy는 바닥선, tall은 바닥선에서 잰 키, box는 서 있을 때 몸이 차지하는 네모(왼쪽, 위, 너비, 높이) */
export interface MobSheet {
  sheet: string;
  fw: number;
  fh: number;
  row: number;
  oy: number;
  tall: number;
  box: [number, number, number, number];
  /** 싸우면서 자라는 몹의 다음 줄마다의 키와 몸 */
  grown?: Pick<MobSheet, 'tall' | 'box'>[];
}
export type BossPose = 'idle' | 'breathe' | 'ready' | 'strike' | 'cast' | 'hurt' | 'stun' | 'lean' | 'back' | 'fall' | 'tail' | 'eat' | 'fly' | 'spit' | 'crash' | 'hide' | 'pulled' | 'dark' | 'parry' | 'trance' | 'burst' | 'tangled' | 'dizzy' | 'stuck' | 'drop' | 'gag' | 'stamp' | 'tea' | 'bow' | 'hang' | 'buried' | 'fix' | 'crack' | `glow${number}`;
export interface BossSheet {
  sheet: string;
  fw: number;
  fh: number;
  ox: number;
  oy: number;
  tall: number;
  /** 모습마다 키가 다를 때, 줄마다의 키 */
  talls?: number[];
  box: [number, number, number, number];
  /** 변신 단계마다 한 줄. 자세 이름과 칸 번호 */
  rows: Partial<Record<BossPose, number>>[];
}

export interface Atlas {
  tiles: Record<string, Piece>;
  props: Record<string, Piece>;
  icons: Record<string, Piece>;
  fx: Record<string, FxStrip>;
  mobs: Record<string, MobSheet>;
  bosses: Record<string, BossSheet>;
  /** 얼굴마다 표정의 차례 */
  faces: Record<string, string[]>;
  npcs: Record<string, number>;
  /** 돌아온 사람의 생김새. 줄 번호 */
  users: Record<string, number>;
  worldmap: Record<string, [number, number]>;
  /** 제목 글씨의 크기 */
  logo: [w: number, h: number];
  /** 아이콘과 소품 그림 전체의 폭 */
  sheetWidth: Record<string, number>;
}

export const ATLAS = raw as unknown as Atlas;
export const TILE = 24;
/** 파일마다 내용에서 뽑은 표. 빌드할 때 vite.config.ts가 끼운다. 개발할 때는 비어 있다 */
declare const __STAMPS__: Record<string, string>;
export function assetUrl(name: string): string {
  const v = __STAMPS__[name];
  return `${import.meta.env.BASE_URL}assets/${name}${v ? `?v=${v}` : ''}`;
}

export const HERO_ROW: Record<ClassId, number> = { warrior: 0, rogue: 1, mage: 2, taoist: 3 };
export const POSE = { idle: 0, breathe: 1, ready: 2, strike: 3, cast: 4, hurt: 5, down: 6, win: 7 } as const;
export const MOB_POSE = { idle: 0, breathe: 1, move: 2, strike: 3, hurt: 4 } as const;
/** 몹 그림 한 줄의 칸 수 */
export const MOB_POSES = Object.keys(MOB_POSE).length;

/** 승급하면 옷이 바뀐다 */
export const costume = (sheet: 'heroes_battle' | 'heroes_field', dress: Dress): string => (dress === 0 ? sheet : `${sheet}${dress + 1}`);

/** 결말 뒤에 승급한 주인공만 쓰는 그림. 새해가 오면 받는다 */
export const RISE_SHEETS = [costume('heroes_battle', 3), costume('heroes_field', 3), 'fx19'];

/** 전투 배경. 앞의 세 사냥터는 먼저 그린 그림을 쓴다 */
export const BACKDROP: Record<RegionId, string> = {
  meadow: 'bg_field', ratden: 'bg_cave', foxden: 'bg_den', goblin: 'bg_goblin', haunt: 'bg_haunt', lake: 'bg_lake', void: 'bg_void',
  ...(Object.fromEntries(ALL_DENS.map((id) => [id, `bg_${id}`])) as Record<DenId, string>),
};

/** 그 땅에 딸린 사냥터의 기술과 왕만 쓰는 효과 그림 */
export const LAND_FX: Partial<Record<StoryRegion, string>> = { foxden: 'fx7', goblin: 'fx8', haunt: 'fx9', lake: 'fx10', void: 'fx11' };
/** 따로 묶은 사냥터가 쓰는 효과 그림. 묶음 안에서도 함께 지은 마당끼리 나눠 쓴다 */
const [KITES, FAIRS, LANES] = [['fx13'], ['fx14', 'fx15'], ['fx17', 'fx18']];
export const RING_FX: Record<RingId, Partial<Record<DenId, string[]>>> = {
  zodiac: { kitehill: KITES, longporch: KITES, yutfield: KITES, yarnyard: KITES, trickfair: FAIRS, roostyard: FAIRS, ballalley: FAIRS, fortuneyard: FAIRS, dashlane: LANES, bellhill: LANES, ricepass: LANES, moonmill: LANES },
};
/** 호랑이굴에만 있는 사냥터가 쓰는 효과 그림 */
export const DEEP_FX = 'fx12';
/** 곁 사냥터에서만 쓰는 그림. 처음에 모두 받으면 오래 걸리므로 들어설 때 받는다 */
export const denSheets = (id: DenId): string[] => {
  const { king, land, deep, ring } = denOf(id);
  const fx = deep ? [DEEP_FX] : ring ? RING_FX[ring][id] : [LAND_FX[land]];
  return [`tiles_${id}`, `props_${id}`, BACKDROP[id], `mobs_${id}`, `boss_${king}`, ...(fx ?? []).filter((x) => x !== undefined)];
};

export function mobSheet(mob: MobId): MobSheet {
  const m = ATLAS.mobs[mob];
  if (!m) throw new Error(`몹 그림이 없습니다: ${mob}`);
  return m;
}

/** 이 몹의 몸이 그려진 그림 */
export const bodySheet = (mob: MobId): string => (mob in ATLAS.bosses ? bossSheet(mob).sheet : mobSheet(mob).sheet);

export function bossSheet(id: string): BossSheet {
  const b = ATLAS.bosses[id];
  if (!b) throw new Error(`주인 그림이 없습니다: ${id}`);
  return b;
}

/** 사냥터 캐릭터의 프레임 번호. 왼쪽은 오른쪽 그림을 뒤집어 쓴다 */
export function fieldFrame(cls: ClassId, dir: Dir, step: 0 | 1 | 2): number {
  const row = HERO_ROW[cls] * 3 + (dir === 'down' ? 0 : dir === 'up' ? 1 : 2);
  return row * 3 + step;
}
