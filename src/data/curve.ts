/**
 * 레벨마다 몹이 대체로 지니는 체력과 공격. [레벨, 체력, 공격]
 * 바퀴가 돌면 같은 몹이 이 곡선을 따라 세진다. 배율을 하나로 정하면 첫 사냥터의 약한 몹은 상대가 되지 않는다.
 */
export const CURVE: [number, number, number][] = [
  [5, 95, 29], [8.5, 645, 108], [12.3, 1870, 159], [15.3, 3600, 306], [18.3, 5040, 390], [21.3, 7000, 460], [24.7, 8700, 523], [30, 11400, 628],
];

/** 이 레벨의 몹이 대체로 지니는 체력과 공격. 표 사이는 잇고, 표를 벗어난 레벨은 마지막 두 점의 기울기로 잇는다 */
export function curveAt(level: number): { hp: number; atk: number } {
  const i = Math.max(1, CURVE.findIndex(([lv]) => lv >= level));
  const at = level > CURVE[CURVE.length - 1]![0] ? CURVE.length - 1 : i;
  const [a, c] = [CURVE[at - 1]!, CURVE[at]!];
  const t = (level - a[0]) / (c[0] - a[0]);
  return { hp: a[1] + (c[1] - a[1]) * t, atk: a[2] + (c[2] - a[2]) * t };
}
