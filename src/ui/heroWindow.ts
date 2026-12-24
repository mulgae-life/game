import { statsOf } from '../core/party';
import { useOnField, type Run } from '../core/run';
import type { Gear, Hero, ItemId } from '../core/types';
import { CLASSES } from '../data/classes';
import { MASTERY_NAMES, SKILLS } from '../data/skills';
import { button, el, icon, keepFocus } from './dom';
import { face } from './PartyBar';
import { GEAR_ICON, gearStats } from './words';
import { openWindow } from './window';

function gearLine(h: Hero, slot: 'weapon' | 'armor'): HTMLElement {
  const g: Gear | null = h[slot];
  return el('div', 'gear', icon(GEAR_ICON[h.cls][slot]), el('div', '', el('p', g ? `gear-name r${g.rarity}` : 'gear-name', g ? g.name : slot === 'weapon' ? '맨손' : '맨몸'), g && el('p', 'gear-sub', gearStats(g))));
}

/** 인물 창. 능력치, 장비, 기술을 보고 고기와 동동주를 먹인다 */
export function heroWindow(run: Run, first: string, onChange: () => void): Promise<void> {
  return openWindow<void>({
    title: '인물',
    cls: 'hero-window',
    escape: { value: undefined },
    fill: (close) => {
      let uid = first;
      const body = el('div', 'hero-body');
      const tabs = el('div', { class: 'tabs', attrs: { role: 'tablist' } });
      const draw = (): void => {
        const h = run.party.find((x) => x.uid === uid) ?? run.party[0]!;
        const s = statsOf(h);
        tabs.replaceChildren(
          ...run.party.map((x) => {
            const t = button([face(x.cls)], () => { uid = x.uid; keepFocus(draw); }, 'tab');
            t.setAttribute('role', 'tab');
            t.setAttribute('aria-label', x.name);
            t.setAttribute('aria-selected', String(x === h));
            return t;
          }),
        );
        const stat = (name: string, value: string): HTMLElement => el('li', '', el('span', '', name), el('b', '', value));
        const feed = (id: ItemId, pic: string, name: string): HTMLElement => {
          const b = button([icon(pic), `${name} ${run.bag[id]}개`], () => {
            if (useOnField(run, id, h.uid)) onChange();
            keepFocus(draw);
          });
          b.disabled = run.bag[id] === 0 || (id === 'meat' ? h.hp >= s.maxHp : h.mp >= s.maxMp);
          return b;
        };
        body.replaceChildren(
          el('p', 'hero-name', el('b', '', h.name), `${CLASSES[h.cls].name} ${h.level}레벨, 다음 레벨까지 ${100 - h.exp}`),
          el('ul', 'stats', stat('체력', `${h.hp}/${s.maxHp}`), stat('마력', `${h.mp}/${s.maxMp}`), stat('공격', String(s.atk)), stat('방어', String(s.def)), stat('빠르기', String(s.spd)), stat('치명타', `${s.crit}%`)),
          el('div', 'hero-gear', gearLine(h, 'weapon'), gearLine(h, 'armor')),
          el('ul', 'skills', ...CLASSES[h.cls].skills.map((id) => {
            const k = SKILLS[id];
            const known = k.learn <= h.level;
            const lv = h.mastery[id]?.lv ?? 1;
            return el('li', known ? '' : 'locked', icon(k.icon), el('div', '', el('p', '', el('b', '', k.name), known ? MASTERY_NAMES[lv as 1 | 2 | 3 | 4] && el('span', 'info-note', MASTERY_NAMES[lv as 1 | 2 | 3 | 4]) : el('span', 'info-note', `${k.learn}레벨에 배운다`)), el('p', 'gear-sub', k.desc)));
          })),
          el('div', 'window-foot', feed('meat', 'it_meat', '고기'), feed('wine', 'it_wine', '동동주')),
        );
      };
      draw();
      return [tabs, body, el('div', 'window-foot', button('닫는다', () => close(undefined), 'btn main'))];
    },
  });
}
