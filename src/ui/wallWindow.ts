import { WALL, closetOf, costOf, craft, craftedOf, crafting, growable, hunting, madeOf, matsOf, ousted, pin, pinned, ready, type Made } from '../core/craft';
import { crafted, gearGain } from '../core/loot';
import { forgeTop } from '../core/market';
import { flagged, leader, raiseFlag, wearGear, type Run } from '../core/run';
import type { Gear, HabitId, Hero, SlotId } from '../core/types';
import { GRADES, HABITS, HABIT_IDS, craftIcon, craftName, doseText, habitIn, habitText, matName, type Grade } from '../data/craft';
import { REGIONS } from '../data/floors';
import { MOBS } from '../data/mobs';
import { about, button, el, icon, keepFocus, uiSound } from './dom';
import { openWindow } from './window';
import { BARE, gearDiff, gearIcon, gearName, habitLine, jeon, josa } from './words';

/** 버릇의 세기를 나타내는 칸. lit이면 끝 칸에 막 불이 들어온다 */
const pips = (grade: number, lit = false): HTMLElement => el('span', { class: 'pips', attrs: { role: 'img', 'aria-label': `버릇의 세기 ${grade}/${GRADES.length}` } }, ...GRADES.map((g) => el('i', g > grade ? '' : lit && g === grade ? 'on lit' : 'on')));

/** 만들거나 한 번 키우면 되는 세기 */
const nextGrade = (made: Made | null): Grade => Math.min(GRADES.length, (made?.grade ?? 0) + 1) as Grade;

/** 이 그림의 것을 만들거나 키우거나 입으면 지금 입은 것과 무엇이 달라지는지. 입고 있는데 숫자가 달라질 것이 없으면 null */
export function changeText(run: Run, id: HabitId): string | null {
  const me = leader(run);
  const { slot } = HABITS[id];
  const made = madeOf(run, id);
  const worn = habitIn(me[slot])?.id === id;
  // 재료가 모자라면 지금 할 수 있는 것은 입는 것뿐이다
  if (made && !worn && !ready(run, id)) return `${PUT[slot].when} ${gearDiff(me, craftedOf(run, id)!)}`;
  // 숫자는 날에만 달렸다. 같은 날 키우면 버릇만 짙어진다
  if (worn && made?.day === run.loop) return null;
  return `${worn ? '키우면' : `${made ? '키워' : '만들어'} ${PUT[slot].when}`} ${gearDiff(me, crafted(id, me.cls, run.loop, nextGrade(made)))}`;
}

/** 대장간에서 벽부터 펼지. 처음에는 언제나 벽이다. 벼리러 왔거나, 벽에 할 일이 없고 벼릴 것이 남았으면 벼리기부터 편다 */
export function wallFirst(run: Run, first?: 'forge'): boolean {
  if (!crafting(run)) return false;
  if (!flagged(run, WALL)) return true;
  if (first === 'forge') return false;
  // 찜한 것의 재료를 모으는 동안에는 벽에서 새로 고를 것이 없다
  if (HABIT_IDS.some((id) => ready(run, id)) || (!hunting(run) && HABIT_IDS.some((id) => growable(run, id)))) return true;
  return run.party.every((h) => h.forge.weapon >= forgeTop(run, 'weapon') && h.forge.armor >= forgeTop(run, 'armor'));
}

/** 대장간의 벽. 만들 수 있는 장비의 그림이 걸려 있다. 하나를 골라 찜하고, 재료가 차면 만들거나 키운다 */
export function wallPage(run: Run, changed: () => void, jingle: (name: string) => void): () => HTMLElement[] {
  const me = leader(run);
  raiseFlag(run, WALL);
  const wish = pinned(run);
  const due = HABIT_IDS.filter((id) => ready(run, id));
  let at: HabitId = due.find((id) => id === wish) ?? due[0] ?? wish ?? HABIT_IDS[0]!;
  /** 방금 키운 것 */
  let grew: HabitId | null = null;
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
    const change = changeText(run, id);
    const lit = grew === id;
    grew = null;
    const grown = made && made.grade < GRADES.length ? `키우면 버릇이 짙어진다. ${doseText(id, made.grade)}에서 ${josa(doseText(id, nextGrade(made)), '으로', '로')}.` : made && more && !worn ? '키우면 숫자가 오늘 것이 된다.' : null;
    const star = pinned(run) === id;
    return el('div', 'stack',
      el('div', 'gear', icon(craftIcon(id, me.cls), 'big'), el('div', '',
        el('p', 'gear-name crafted', craftName(id, me.cls), made && pips(made.grade, lit), worn && el('small', '', PUT[h.slot].on)),
        el('p', 'gear-sub', `${h.lore}.`))),
      el('p', '', habitText(id, made?.grade ?? 1)),
      change && el('p', 'gear-sub', change),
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
          const g = craft(run, id);
          uiSound('forge_ok');
          if (made) grew = id;
          redraw();
          if (made) return;
          jingle('item');
          void unveil(run, me, g).then((yes) => {
            if (yes) wearGear(run, me, g);
            redraw();
            // 미루고 돌아오면 이제 권하는 단추가 드는 쪽이다
            if (document.activeElement instanceof HTMLButtonElement) document.querySelector<HTMLElement>('.wall-acts .main')?.focus();
          });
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

/** 처음 만든 순간. 새 장비를 크게 보이고 그 자리에서 입을지 묻는다. 입겠다고 하면 참이다 */
function unveil(run: Run, h: Hero, g: Gear): Promise<boolean> {
  return openWindow<boolean>({
    title: '새 장비',
    cls: 'promote sides',
    sound: null,
    escape: { value: false },
    fill: (close) => {
      const later = button('나중에', () => close(false));
      later.dataset.sound = 'close';
      const now = button(`바로 ${PUT[g.slot].put}`, () => close(true), 'btn main');
      now.dataset.sound = 'equip';
      return [
        el('div', 'promote-hero', el('i', 'rays'), icon(gearIcon(g), 'big')),
        el('div', 'stack', el('p', 'promote-name crafted', `${josa(g.name, '을', '를')} 만들었다`), el('p', 'center', habitLine(g)), el('p', 'gear-sub center', `${PUT[g.slot].when} ${gearDiff(h, g)}`), parting(run, h, g)),
        el('div', 'window-foot', later, now),
      ];
    },
  });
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
