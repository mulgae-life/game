/** 시드가 있는 난수. 상태가 숫자 하나라 저장하고 그대로 재현할 수 있다 */
export interface Rng {
  s: number;
}

export const makeRng = (seed: number): Rng => ({ s: seed >>> 0 });

/** 0 이상 1 미만 (mulberry32) */
export function next(r: Rng): number {
  r.s = (r.s + 0x6d2b79f5) >>> 0;
  let t = r.s;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}

export const int = (r: Rng, lo: number, hi: number): number => lo + Math.floor(next(r) * (hi - lo + 1));

export const chance = (r: Rng, p: number): boolean => next(r) < p;

export function pick<T>(r: Rng, list: readonly T[]): T {
  if (list.length === 0) throw new Error('빈 목록에서는 고를 수 없습니다');
  return list[Math.floor(next(r) * list.length)] as T;
}

export function weighted<T extends string>(r: Rng, table: Partial<Record<T, number>>): T {
  const entries = Object.entries(table) as [T, number][];
  const total = entries.reduce((sum, [, w]) => sum + w, 0);
  if (total <= 0) throw new Error('가중치 합이 0입니다');
  let roll = next(r) * total;
  for (const [key, w] of entries) {
    roll -= w;
    if (roll < 0) return key;
  }
  return entries[entries.length - 1]![0];
}

export function shuffle<T>(r: Rng, list: T[]): T[] {
  for (let i = list.length - 1; i > 0; i--) {
    const j = Math.floor(next(r) * (i + 1));
    [list[i], list[j]] = [list[j] as T, list[i] as T];
  }
  return list;
}
