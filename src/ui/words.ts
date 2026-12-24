import type { AffixId } from '../data/gear';
import type { ClassId, Gear } from '../core/types';

/** 앞말의 받침에 맞는 조사를 붙인다 */
export function josa(word: string, withFinal: string, without: string): string {
  const last = word.charCodeAt(word.length - 1);
  const final = last >= 0xac00 && last <= 0xd7a3 ? (last - 0xac00) % 28 : 0;
  // ㄹ 받침 뒤에는 '으로'가 아니라 '로'가 온다
  const bare = final === 0 || (withFinal === '으로' && final === 8);
  return word + (bare ? without : withFinal);
}

/** 주어. 주인공의 이름이 '나'라서 '나가'가 아니라 '내가'가 된다 */
export const subject = (name: string): string => (name === '나' ? '내가' : josa(name, '이', '가'));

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
