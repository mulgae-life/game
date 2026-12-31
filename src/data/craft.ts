import type { ClassId, DenId, Gear, HabitId, Habits, MobId, SlotId, Unit } from '../core/types';
import { fill } from './fill';
import type { AffixId } from './gear';
import { MOBS } from './mobs';

// 결말 뒤에 재료를 모아 만드는 장비. 몹의 버릇이 장비로 옮겨 온다

/** 버릇의 세기. 다 키우면 셋째다 */
export type Grade = 1 | 2 | 3;
export const GRADES: readonly Grade[] = [1, 2, 3];

export interface HabitDef {
  id: HabitId;
  /** 저장본의 장비 번호에 남으므로 바꾸지 않는다 */
  no: number;
  mob: MobId;
  den: DenId;
  slot: SlotId;
  /** 몹의 몸에서 나오는 것 */
  mat: string;
  icon: string;
  /** 세기마다 드는 재료. 첫째가 처음 만들 때의 것이다 */
  cost: readonly [number, number, number];
  /** 다 키운 것을 날이 바뀐 뒤 다시 맞출 때 드는 재료 */
  renew: number;
  /** 달아나면서도 하나를 떨어뜨리는지. 잡기 전에 달아나는 몹이다 */
  sheds?: true;
  /** 세기마다의 값 */
  by: readonly [number, number, number];
  /** 몹의 버릇이 옮겨 온 까닭과, 입었을 때 듣는 것 */
  lore: string;
  desc: string;
  /** 세기를 나타내는 숫자만 짧게 */
  dose: string;
}

/** 말벌의 버릇이 다 오르는 체력의 몫. 설명의 '절반'이 이것이다 */
export const STING_FULL = 0.5;
/** 미꾸라지의 버릇이 적의 기술에도 듣는 몫. 설명의 '절반'이 이것이다 */
export const SLICK_SKILL = 0.5;

type Raw = Omit<HabitDef, 'id' | 'icon'>;
const H: Record<HabitId, Raw> = {
  sting: {
    no: 1, mob: 'wasp', den: 'beehill', slot: 'weapon', mat: '침', cost: [8, 8, 12], renew: 3, by: [0.4, 0.5, 0.6],
    lore: '말벌은 다칠수록 사나워진다', desc: '체력이 줄수록 더 아프게 때린다. 절반이면 {by%} 세진다.', dose: '{by%}',
  },
  steal: {
    no: 2, mob: 'magpie', den: 'ricefield', slot: 'weapon', mat: '깃', cost: [6, 6, 9], renew: 2, sheds: true, by: [1, 2, 3],
    lore: '까치는 반짝이는 것을 두고 가지 못한다', desc: '이 무기로 쓰러뜨린 몹은 재료를 {by}개 더 준다.', dose: '{by}개',
  },
  halve: {
    no: 3, mob: 'worm', den: 'molehill', slot: 'weapon', mat: '토막', cost: [8, 8, 12], renew: 3, by: [0.3, 0.4, 0.5],
    lore: '지렁이는 끊어져도 둘이 되어 꿈틀댄다', desc: '하나만 친 피해의 {by%}가 가장 약해진 다른 적에게도 간다.', dose: '{by%}',
  },
  slick: {
    no: 4, mob: 'mudfish', den: 'ricefield', slot: 'armor', mat: '수염', cost: [8, 8, 12], renew: 3, by: [0.3, 0.4, 0.5],
    lore: '미꾸라지는 잡았다 싶을 때 빠져나간다', desc: '적의 기본 공격이 {by%} 더 자주 미끄러진다. 기술도 그 절반만큼 미끄러진다.', dose: '{by%}',
  },
  mend: {
    no: 5, mob: 'leech', den: 'ricefield', slot: 'armor', mat: '빨판', cost: [8, 8, 12], renew: 3, by: [0.05, 0.06, 0.1],
    lore: '거머리는 다쳐도 금세 아문다', desc: '턴이 끝날 때마다 체력 {by%}가 아문다.', dose: '{by%}',
  },
  husk: {
    no: 6, mob: 'beetle', den: 'molehill', slot: 'armor', mat: '겉날개', cost: [8, 8, 12], renew: 3, by: [5, 4, 3],
    lore: '풍뎅이는 껍데기부터 내민다', desc: '껍데기를 두르고 싸움을 시작한다. {by}턴마다 새로 돋는다.', dose: '{by}턴',
  },
};
export const HABITS = Object.fromEntries((Object.keys(H) as HabitId[]).map((id) => [id, { id, icon: `mat_${id}`, ...H[id] }])) as Record<HabitId, HabitDef>;
export const HABIT_IDS = Object.keys(HABITS) as HabitId[];

/** 만든 장비의 번호는 여기서 아래로 내려간다. 그 위의 0보다 작은 번호는 곁 이야기에서 받은 하나뿐인 장비다 */
const BASE = -1000;
export const craftNo = (id: HabitId, grade: Grade): number => BASE - HABITS[id].no * 10 - grade;
/** 만든 장비면 무슨 버릇이 얼마나 깃들었는지 */
export function habitIn(g: Pick<Gear, 'id'> | null): { id: HabitId; grade: Grade } | null {
  if (!g || g.id >= BASE) return null;
  const n = BASE - g.id;
  const id = HABIT_IDS.find((x) => HABITS[x].no === Math.floor(n / 10));
  if (!id) throw new Error(`모르는 장비 번호입니다: ${g.id}`);
  return { id, grade: (n % 10) as Grade };
}
/** 저장본에서 읽은 번호가 이 판에 있는 것인지 */
export const knownNo = (no: number): boolean => no >= BASE || (HABIT_IDS.some((x) => HABITS[x].no === Math.floor((BASE - no) / 10)) && GRADES.includes(((BASE - no) % 10) as Grade));

export const strengthOf = (id: HabitId, grade: Grade): number => HABITS[id].by[grade - 1]!;
/** 입고 있는 장비에 깃든 버릇 */
export const habitsIn = (h: { weapon: Gear | null; armor: Gear | null }): Habits =>
  Object.fromEntries([h.weapon, h.armor].flatMap((g) => {
    const x = habitIn(g);
    return x ? [[x.id, strengthOf(x.id, x.grade)]] : [];
  }));
/** 싸우는 사람에게 듣는 버릇의 세기. 없으면 0이다 */
export const habitOf = (u: Pick<Unit, 'habits'>, id: HabitId): number => u.habits?.[id] ?? 0;

export const habitText = (id: HabitId, grade: Grade): string => fill(HABITS[id].desc, { by: strengthOf(id, grade) });
export const doseText = (id: HabitId, grade: Grade): string => fill(HABITS[id].dose, { by: strengthOf(id, grade) });
export const matName = (id: HabitId): string => `${MOBS[HABITS[id].mob].name} ${HABITS[id].mat}`;

const THINGS: Record<ClassId, Record<SlotId, string>> = {
  warrior: { weapon: '칼', armor: '갑옷' }, rogue: { weapon: '비수', armor: '옷' }, mage: { weapon: '지팡이', armor: '도포' }, taoist: { weapon: '불진', armor: '도포' },
};
export const craftName = (id: HabitId, cls: ClassId): string => `${MOBS[HABITS[id].mob].name} ${THINGS[cls][HABITS[id].slot]}`;
const SHAPES: Record<ClassId, Record<SlotId, string>> = {
  warrior: { weapon: 'sword', armor: 'armor' }, rogue: { weapon: 'dagger', armor: 'garb' }, mage: { weapon: 'staff', armor: 'robe' }, taoist: { weapon: 'whisk', armor: 'robe' },
};
export const craftIcon = (id: HabitId, cls: ClassId): string => `cr_${id}_${SHAPES[cls][HABITS[id].slot]}`;

/** 붙는 능력은 버릇과 상관없이 직업마다 같다. 숫자가 아니라 버릇으로 고르게 한다 */
export const CRAFT_AFFIXES: Record<ClassId, Record<SlotId, AffixId[]>> = {
  warrior: { weapon: ['atk', 'crit', 'leech'], armor: ['hp', 'atk', 'power'] },
  rogue: { weapon: ['atk', 'crit', 'leech'], armor: ['hp', 'atk', 'power'] },
  mage: { weapon: ['power', 'atk', 'mp'], armor: ['hp', 'power', 'mp'] },
  taoist: { weapon: ['power', 'mp', 'hp'], armor: ['hp', 'mp', 'power'] },
};

/** 만든 장비의 바탕은 그날 한가운데의 사냥터에서 나오는 신령한 것과 같다 */
export const CRAFT_TIER = 3;
/** 귀한 흰 몹. 재료를 주는 몹이 사는 층에 들어설 때 이만큼의 확률로 하나가 섞이고, 이기면 재료를 더 준다 */
export const ODD = { chance: 0.35, more: 2 };
export const oddName = (mob: MobId): string => `흰 ${MOBS[mob].name}`;
