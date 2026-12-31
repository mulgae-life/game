import { WALL, closetOf, costOf, craft, craftedOf, growable, madeOf, matsOf, ousted, pin, pinned, ready } from '../core/craft';
import { gearGain } from '../core/loot';
import { leader, raiseFlag, wearGear, type Run } from '../core/run';
import type { Gear, HabitId, Hero, SlotId } from '../core/types';
import { GRADES, HABITS, HABIT_IDS, craftIcon, craftName, doseText, habitIn, habitText, matName, type Grade } from '../data/craft';
import { REGIONS } from '../data/floors';
import { MOBS } from '../data/mobs';
import { about, button, el, icon, keepFocus, uiSound } from './dom';
import { openWindow } from './window';
import { BARE, gearDiff, gearIcon, gearName, habitLine, jeon, josa } from './words';

/** 버릇의 세기를 나타내는 칸 */
const pips = (grade: number): HTMLElement => el('span', { class: 'pips', attrs: { role: 'img', 'aria-label': `버릇의 세기 ${grade}/${GRADES.length}` } }, ...GRADES.map((g) => el('i', g <= grade ? 'on' : '')));

/** 대장간의 벽. 만들 수 있는 장비의 그림이 걸려 있다. 하나를 골라 찜하고, 재료가 차면 만들거나 키운다 */
export function wallPage(run: Run, changed: () => void): () => HTMLElement[] {
  const me = leader(run);
  raiseFlag(run, WALL);
  let at: HabitId = pinned(run) ?? HABIT_IDS.find((id) => ready(run, id)) ?? HABIT_IDS[0]!;
  const redraw = (): void => keepFocus(changed);

  const frame = (id: HabitId): HTMLElement => {
    const name = craftName(id, me.cls);
    const [made, able] = [madeOf(run, id), ready(run, id)];
    const b = button([icon(craftIcon(id, me.cls), 'big'), el('span', '', name), pinned(run) === id && icon('ui_star', 'frame-pin')], () => {
      at = id;
      redraw();
    }, `frame ${made ? '' : 'unmade'} ${able ? 'able' : ''}`);
    b.dataset.sound = 'move';
    b.setAttribute('aria-pressed', String(at === id));
    b.setAttribute('aria-label', `${name}, ${able ? '재료가 다 모였다' : made ? '만들었다' : '아직 만들지 않았다'}${pinned(run) === id ? ', 찜했다' : ''}`);
    return b;
  };

  const act = (label: string, does: () => void, main: boolean, off = false): HTMLButtonElement => {
    const b = button(label, does, main ? 'btn main' : 'btn');
    b.dataset.sound = 'none';
    b.disabled = off;
    return b;
  };

  const sheet = (): HTMLElement => {
    const id = at;
    const h = HABITS[id];
    const made = madeOf(run, id);
    const worn = habitIn(me[h.slot])?.id === id;
    const [has, cost, able, more] = [matsOf(run, id), costOf(run, id), ready(run, id), growable(run, id)];
    const next = Math.min(GRADES.length, made ? made.grade + 1 : 1) as Grade;
    const grown = made && made.grade < GRADES.length ? `키우면 버릇이 짙어진다. ${doseText(id, made.grade)}에서 ${josa(doseText(id, next), '으로', '로')}.` : made && more ? '키우면 숫자가 오늘 것이 된다.' : null;
    const star = pinned(run) === id;
    return el('div', 'stack',
      el('div', 'gear', icon(craftIcon(id, me.cls), 'big'), el('div', '',
        el('p', 'gear-name crafted', craftName(id, me.cls), made && pips(made.grade), worn && el('small', '', PUT[h.slot].on)),
        el('p', 'gear-sub', `${h.lore}.`))),
      el('p', '', habitText(id, made?.grade ?? 1)),
      more && el('div', 'mats', icon(h.icon), el('div', '',
        el('p', '', matName(id), el('b', '', ` ${Math.min(has, cost)}/${cost}`)),
        el('i', { class: 'mat-bar', style: { '--full': String(Math.min(1, has / cost)) }, attrs: { 'aria-hidden': 'true' } }),
        el('p', 'gear-sub', `${REGIONS[h.den].name}의 ${josa(MOBS[h.mob].name, '이', '가')} 하나씩 준다`))),
      grown && el('p', 'gear-sub', grown),
      !more && el('p', 'gear-sub', '다 키웠다. 하루가 지나면 또 키운다.'),
      made && !worn && parting(run, me, craftedOf(run, id)!),
      el('div', 'wall-acts',
        !able && more && act(star ? '찜을 푼다' : '찜한다', () => {
          pin(run, star ? null : id);
          uiSound(star ? 'close' : 'ok');
          redraw();
        }, !star && !made),
        made && !worn && act(PUT[h.slot].put, () => {
          wearGear(run, me, craftedOf(run, id)!);
          uiSound('equip');
          redraw();
        }, !able),
        able && act(made ? '키운다' : '만든다', () => {
          craft(run, id);
          uiSound('forge_ok');
          redraw();
        }, true)));
  };
  return () => [el('div', { class: 'frames', attrs: { role: 'group', 'aria-label': '벽에 걸린 그림' } }, ...HABIT_IDS.map(frame)), sheet()];
}

/** 무기는 들고 옷은 입는다 */
const PUT: Record<SlotId, { put: string; when: string; on: string }> = { weapon: { put: '든다', when: '들면', on: '들고 있다' }, armor: { put: '입는다', when: '입으면', on: '입고 있다' } };

/** 이것을 입으면 말없이 팔릴 것이 있을 때 미리 알리는 줄 */
function parting(run: Run, h: Hero, g: Gear): HTMLElement | null {
  const sold = ousted(run, h, g);
  return sold && el('p', 'gear-sub', `${PUT[g.slot].when} ${josa(sold.name, '을', '를')} ${jeon(sold.price)}에 판다`);
}

/** 넣어 둔 장비를 꺼내 갈아입는다. 갈아입었으면 참이다 */
export function closetWindow(run: Run, h: Hero, slot: SlotId): Promise<boolean> {
  return openWindow<boolean>({
    title: slot === 'weapon' ? '무기를 바꾼다' : '옷을 갈아입는다',
    cls: 'broad',
    escape: { value: false },
    // 거듭 눌러 방금 입은 것을 또 고르지 않게 한다
    firm: true,
    fill: (close) => {
      const old = h[slot];
      const row = (g: Gear): HTMLElement => {
        const b = about(g.name, button(PUT[slot].put, () => {
          wearGear(run, h, g);
          close(true);
        }, gearGain(h, g) > 0 ? 'btn main' : 'btn'));
        b.dataset.sound = 'equip';
        return el('div', 'goods', icon(gearIcon(g)), el('div', '', el('p', gearName(g), g.name), habitLine(g) && el('p', '', habitLine(g)), el('p', 'gear-sub', gearDiff(h, g)), parting(run, h, g)), b);
      };
      const list = closetOf(run, h, slot).map(row);
      return [
        el('p', 'gear-sub', `지금은 ${old?.name ?? BARE[slot]}. ${habitLine(old) ?? ''}`),
        el('div', list.length > 1 ? 'stack duo' : 'stack', ...list),
      ];
    },
  });
}
