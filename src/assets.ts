import type { ClassId, Dir, MobId } from './core/types';

/** 그림의 주소와 규격. 지도·전투(Phaser)와 창(DOM)이 함께 쓴다 */
export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}
export interface FxStrip extends Rect {
  frames: number;
  fps: number;
}
export interface Atlas {
  tiles: Record<string, Rect>;
  props: Record<string, Rect>;
  icons: Record<string, Rect>;
  fx: Record<string, FxStrip>;
}

export const TILE = 24;
export const assetUrl = (name: string): string => `${import.meta.env.BASE_URL}assets/${name}`;

async function json<T>(name: string): Promise<T> {
  const res = await fetch(assetUrl(name), { signal: AbortSignal.timeout(20_000) });
  if (!res.ok) throw new Error(`그림 정보를 불러오지 못했습니다: ${name} (${res.status})`);
  return (await res.json()) as T;
}

export async function loadAtlas(): Promise<Atlas> {
  const [tiles, props, icons, fx] = await Promise.all([
    json<Atlas['tiles']>('tiles.json'), json<Atlas['props']>('props.json'), json<Atlas['icons']>('icons.json'), json<Atlas['fx']>('fx.json'),
  ]);
  return { tiles, props, icons, fx };
}

export const HERO_ROW: Record<ClassId, number> = { warrior: 0, rogue: 1, mage: 2, taoist: 3 };
export const MOB_ROW: Record<Exclude<MobId, 'gumiho'>, number> = { squirrel: 0, rabbit: 1, rat: 2, bat: 3, snake: 4, fox: 5, firefox: 6 };
export const POSE = { idle: 0, breathe: 1, ready: 2, strike: 3, cast: 4, hurt: 5, down: 6, win: 7 } as const;
export const MOB_POSE = { idle: 0, breathe: 1, move: 2, strike: 3, hurt: 4 } as const;
export const BOSS_POSE = { idle: 0, breathe: 1, cast: 2, strike: 3, hurt: 4 } as const;

/** 사냥터 캐릭터의 프레임 번호. 왼쪽은 오른쪽 그림을 뒤집어 쓴다 */
export function fieldFrame(cls: ClassId, dir: Dir, step: 0 | 1 | 2): number {
  const row = HERO_ROW[cls] * 3 + (dir === 'down' ? 0 : dir === 'up' ? 1 : 2);
  return row * 3 + step;
}
