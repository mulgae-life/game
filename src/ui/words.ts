import { GEAR_STATS, STAT, type StatId } from '../data/gear';
import type { ClassId, Gear } from '../core/types';

export { digits, ended, jeon, josa, listed, subject, tidy } from '../core/korean';

export const GEAR_ICON: Record<ClassId, { weapon: string; armor: string }> = {
  warrior: { weapon: 'it_sword', armor: 'it_armor' },
  rogue: { weapon: 'it_dagger', armor: 'it_robe' },
  mage: { weapon: 'it_staff', armor: 'it_robe' },
  taoist: { weapon: 'it_whisk', armor: 'it_robe' },
};

export const statText = (id: StatId, n: number): string => `${n}${STAT[id].unit}`;

export const gearStats = (g: Gear): string => GEAR_STATS.filter((k) => g[k] > 0).map((k) => `${STAT[k].label}\u00a0${statText(k, g[k])}`).join(', ');
