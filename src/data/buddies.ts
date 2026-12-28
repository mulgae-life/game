import type { MobId, MobSkillId } from '../core/types';
import { BESTIARY } from './bestiary';
import { HELPS } from './helps';
import { MOBS, isBoss, keeperOf, planted } from './mobs';
import { MOB_SKILLS } from './skills';
import { SHARED } from './status';

// 길동무. 떡을 받아먹고 따라온 몹이 몇 턴마다 뛰어들어 한 번 거든다

/** 건네는 것과, 따라올 확률. 다친 몫, 걸린 나쁜 상태, 앞서 먹인 턴의 수만큼 오른다. again은 이미 사귄 것을 또 먹였을 때 드는 정 */
export const FEED = { item: 'meat', base: 0.1, hurt: 0.6, ill: 0.12, fed: 0.1, most: 0.95, again: 3 } as const;

/** 결말 뒤에 함께 사는 작은 불가살이가 첫 길동무다. treat는 사귀는 법을 알게 될 때 봇짐에 드는 떡 */
export const FIRST: { mob: MobId; treat: number } = { mob: 'mini', treat: 3 };

/** 정이 든 단계. 함께 이긴 수가 at이 되면 그 단계가 되어, every턴마다 한 번, force의 힘으로 거든다 */
export const BOND = [
  { at: 1, every: 4, force: 1 },
  { at: 6, every: 4, force: 1.2 },
  { at: 16, every: 3, force: 1.2 },
  { at: 31, every: 3, force: 1.4 },
  { at: 51, every: 2, force: 1.4 },
] as const;
export const bondStage = (n: number): number => BOND.filter((x) => n >= x.at).length;

/** 기술이 없는 것이 달려들어 칠 때의 힘 */
export const LUNGE = 3.2;
/** 치기만 하는 기술에 곱한다. 몹에게는 턴마다 쓰는 세기지만 길동무는 몇 턴에 한 번 나선다 */
const MIGHT = 2.5;
/** 길동무가 이 기술로 치는 힘. 적에게 상태를 남기거나 빨아먹는 것은 그것이 제 몫이라 세기를 더하지 않는다 */
export function blowOf(id: MobSkillId): number {
  const { power, gives, drain } = MOB_SKILLS[id];
  return power * (drain || (gives && SHARED.includes(gives.status)) ? 1 : MIGHT);
}
/** 고쳐 주는 양에 곱한다. 몹에게 알맞은 양은 우리에게는 많다 */
export const NURSE = 0.75;

/** 떡을 받아먹고 따라올 수 있는지. 왕과 그 곁의 것, 제자리를 떠나지 못하는 것, 지워지기 전에 사람이던 것은 따라오지 않는다 */
export const followable = (id: MobId): boolean => id in BESTIARY && !isBoss(id) && !planted(id) && !MOBS[id].was && !keeperOf(id);

/** 거들 때 쓸 만한 기술인지. 저만 숨거나 곁의 것을 부리는 것은 우리에게 소용이 없다 */
function serves(id: MobSkillId): boolean {
  const { reach, power, heal, gives } = MOB_SKILLS[id];
  return power > 0 || heal !== undefined || (gives !== undefined && (reach === 'mates' || SHARED.includes(gives.status)));
}

/** 길동무가 되어 거들 때 쓰는 기술. 없으면 달려들어 친다 */
export function helpsOf(mob: MobId): MobSkillId[] {
  const own = HELPS[mob];
  if (own) return [own];
  const { skills, windup } = MOBS[mob];
  return [...(Object.keys(skills) as MobSkillId[]), ...(windup ? [windup.skill] : [])].filter(serves);
}

/** 몇 턴마다 나서는지. 기를 모아 크게 치는 것은 한 턴 더 뜸을 들인다 */
export const everyOf = (mob: MobId, stage: number): number => BOND[stage - 1]!.every + (helpsOf(mob).some((id) => MOB_SKILLS[id].brace) ? 1 : 0);
