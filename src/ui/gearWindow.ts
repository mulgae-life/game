import { compareGear, gearGain } from '../core/loot';
import { takeLoot, wearer, type Run } from '../core/run';
import { CLASSES } from '../data/classes';
import { RARITY } from '../data/gear';
import { button, el, icon } from './dom';
import { face } from './PartyBar';
import { GEAR_ICON, gearStats } from './words';
import { openWindow } from './window';

const LABEL = { atk: '공격', def: '방어', maxHp: '체력', maxMp: '마력', crit: '치명타', leech: '흡혈', power: '기술 위력' } as const;

/** 주운 장비를 하나씩 끼거나 판다 */
export async function gearWindow(run: Run): Promise<void> {
  while (run.loot.length > 0) {
    const g = run.loot[0]!;
    const h = wearer(run, g);
    const gain = gearGain(h, g);
    const diff = compareGear(h, g);
    const old = h[g.slot];
    const changes = (Object.keys(LABEL) as (keyof typeof LABEL)[]).filter((k) => diff[k] !== 0);
    const use = await openWindow<boolean>({
      title: '전리품',
      fill: (close) => [
        el('div', 'gear', icon(GEAR_ICON[g.cls][g.slot], 'big'), el('div', '', el('p', `gear-name r${g.rarity}`, g.name), el('p', 'gear-sub', `${RARITY[g.rarity].name} ${CLASSES[g.cls].name} ${g.slot === 'weapon' ? '무기' : '옷'}`), el('p', 'gear-sub', gearStats(g)))),
        el('div', 'gear-who', face(h.cls), el('div', '', el('p', '', `${h.name}, 지금은 ${old?.name ?? (g.slot === 'weapon' ? '맨손' : '맨몸')}`), old && el('p', 'gear-sub', `바꾸면 쓰던 것은 ${old.price}전에 판다`))),
        el('ul', 'diff', ...changes.map((k) => el('li', diff[k] > 0 ? 'up' : 'down', el('span', '', LABEL[k]), el('b', '', `${diff[k] > 0 ? '+' : ''}${diff[k]}${k === 'crit' || k === 'leech' || k === 'power' ? '%' : ''}`)))),
        el('div', 'window-foot', button(`${g.price}전에 판다`, () => close(false), gain > 0 ? 'btn' : 'btn main'), button(g.slot === 'weapon' ? '바꿔 든다' : '갈아입힌다', () => close(true), gain > 0 ? 'btn main' : 'btn')),
      ],
    });
    takeLoot(run, use);
  }
}
