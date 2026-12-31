import { buildOf, outfit, type Flags } from '../core/party';
import type { Hero, SkillId } from '../core/types';
import { MASTERY_NAMES, SKILLS } from '../data/skills';
import { button, el, icon } from './dom';
import { skillLines } from './skillText';
import { closeFoot, openWindow } from './window';

const card = (id: SkillId): HTMLElement => el('div', 'gear', icon(SKILLS[id].icon, 'big'), el('div', '', el('p', 'gear-name r2', SKILLS[id].name), ...skillLines(id)));

/** 빈 자리에 저절로 끼워진 새 기술을 알린다 */
export function learnedWindow(id: SkillId): Promise<void> {
  return openWindow<void>({
    title: '새 기술',
    cls: 'new-skill',
    sound: 'learn',
    escape: { value: undefined },
    fill: (close) => [card(id), el('p', 'gear-sub', '다음 싸움부터 명령판에 나온다.'), closeFoot(() => close(undefined), '써 보자')],
  });
}

/** 주인공이 새 기술을 배웠을 때. 그 자리에서 끼울 자리를 고른다. 나중으로 미루면 null */
export function skillWindow(h: Hero, id: SkillId, flags: Flags): Promise<number | null> {
  const best = outfit(h, buildOf(h.cls, flags));
  const spare = best.includes(id) ? h.slots.findIndex((s) => !best.includes(s)) : -1;
  return openWindow<number | null>({
    title: '새 기술',
    cls: 'new-skill sides',
    sound: 'learn',
    escape: { value: null },
    fill: (close) => {
      const slots = h.slots.map((s, i) => {
        const note = i === spare ? '권하는 자리' : MASTERY_NAMES[(h.mastery[s]?.lv ?? 1) as 1 | 2 | 3 | 4];
        const b = button([icon(SKILLS[s].icon), el('span', '', el('span', '', SKILLS[s].name), note && el('small', '', note))], () => close(i), i === spare ? 'btn main wearer' : 'btn wearer');
        b.dataset.sound = 'equip';
        b.autofocus = i === Math.max(0, spare);
        return b;
      });
      const later = button('나중에 끼운다', () => close(null));
      later.dataset.sound = 'close';
      return [
        card(id),
        el('div', 'stack', el('p', 'gear-sub', '어느 기술과 바꿀까? 뺀 기술은 인물 창에서 언제든 다시 끼운다.'), el('div', 'wearers', ...slots)),
        el('div', 'window-foot', later),
      ];
    },
  });
}
