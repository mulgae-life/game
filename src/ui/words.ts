import { CLASSES, RISE } from '../data/classes';
import { GEAR_STATS, STAT, type StatId } from '../data/gear';
import { ITEMS } from '../data/items';
import { COMBOS, SKILLS } from '../data/skills';
import type { ClassId, Gear, SlotId } from '../core/types';

export { digits, either, ended, jeon, josa, listed, subject, tidy } from '../core/korean';

/** 게임의 이름. index.html과 매니페스트에도 같은 이름이 있다 */
export const TITLE = '금수강산';

export const GEAR_ICON: Record<ClassId, { weapon: string; armor: string }> = {
  warrior: { weapon: 'it_sword', armor: 'it_armor' },
  rogue: { weapon: 'it_dagger', armor: 'it_garb' },
  mage: { weapon: 'it_staff', armor: 'it_robe' },
  taoist: { weapon: 'it_whisk', armor: 'it_robe' },
};

/** 아직 얻은 것이 없는 자리에 적는 이름. 그림에는 처음부터 들고 입은 것이 있다 */
export const BARE: Record<SlotId, string> = { weapon: '빌린 무기', armor: '빌린 옷' };

/** 나쁜 상태를 씻는 기술과 합격기, 물건의 이름 */
export const WASHERS = [SKILLS, COMBOS, ITEMS].flatMap((all) => Object.values<{ name: string; washes?: boolean }>(all)).filter((x) => x.washes).map((x) => x.name).join(', ');

export const percent = (n: number): string => `${Math.round(n * 100)}%`;

/** 결말 뒤에 승급하면 느는 것 */
export const riseGains = (cls: ClassId): string =>
  `체력, 마력, 공격${CLASSES[cls].skills.some((id) => SKILLS[id].mend) ? ', 고치는 힘' : ''}이 ${percent(RISE.by)} 늘고 기술 자리가 ${RISE.slots}개 더 생긴다`;

export const statText = (id: StatId, n: number): string => `${n}${STAT[id].unit}`;

export const gearStats = (g: Gear): string => GEAR_STATS.filter((k) => g[k] > 0).map((k) => `${STAT[k].label}\u00a0${statText(k, g[k])}`).join(', ');
