import type { AffixId } from '../data/gear';
import type { ClassId, Gear } from '../core/types';

export { josa, subject } from '../core/korean';

export const GEAR_ICON: Record<ClassId, { weapon: string; armor: string }> = {
  warrior: { weapon: 'it_sword', armor: 'it_armor' },
  rogue: { weapon: 'it_dagger', armor: 'it_robe' },
  mage: { weapon: 'it_staff', armor: 'it_robe' },
  taoist: { weapon: 'it_whisk', armor: 'it_robe' },
};

const STAT_LABEL: Record<AffixId | 'def', [string, string]> = {
  atk: ['공격', ''], def: ['방어', ''], hp: ['체력', ''], mp: ['마력', ''], crit: ['치명타', '%'], leech: ['흡혈', '%'], power: ['기술 위력', '%'],
};

export function gearStats(g: Gear): string {
  return (Object.keys(STAT_LABEL) as (AffixId | 'def')[])
    .filter((k) => g[k] > 0)
    .map((k) => `${STAT_LABEL[k][0]} ${g[k]}${STAT_LABEL[k][1]}`)
    .join(', ');
}
