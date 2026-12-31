import { canFill, fillCharms, gatesOf, wornIn } from '../core/cave';
import { compareGear, gearGain } from '../core/loot';
import { dressOf } from '../core/party';
import { count, donned, wearer, type Run } from '../core/run';
import type { Hero } from '../core/types';
import { CAVE, caveLevel, charmsAt, hallOf } from '../data/cave';
import { CHARMS, GEAR_STATS, STAT } from '../data/gear';
import { button, el, icon, keepFocus, uiSound } from './dom';
import { heroWindow, rack } from './heroWindow';
import { face } from './sprite';
import { BARE, GEAR_ICON, statText } from './words';
import { openWindow } from './window';

/** 고르게 보여 주는 층의 수. 훨씬 얕은 층에서는 얻는 것이 거의 없어 깊은 쪽만 보인다 */
const DOORS = 4;
/** 한 사람이 다는 수가 이보다 많은 층에서는 노리개의 이름을 적지 않는다 */
const NAMED = 3;

/** 호랑이굴에 들어가기 전의 채비. 들어갈 층을 돌려준다. 그만두면 null */
export function caveWindow(run: Run, onChange: () => void): Promise<number | null> {
  const gates = gatesOf(run).slice(-DOORS);
  let floor = gates.at(-1)!;
  return openWindow<number | null>({
    title: CAVE.name,
    cls: 'cave twofold',
    sound: 'page',
    escape: { value: null },
    fill: (close) => {
      const body = el('div', 'stack');
      const redraw = (): void => keepFocus(draw);

      const who = (h: Hero): HTMLElement => {
        const worn = wornIn(run, h.uid, floor);
        const b = button([
          face(h.cls, dressOf(h)),
          // 여럿을 달면 이름을 다 적을 자리가 없다. 그림이 옆에 있다
          el('span', '', el('span', '', h.name), charmsAt(floor) <= NAMED && el('small', '', worn.map((id) => CHARMS[id].name).join(', ') || '노리개가 없다')),
          rack(worn, charmsAt(floor)),
        ], () => {
          void heroWindow(run, h.uid, onChange, 'charm', floor).then(() => {
            redraw();
            if (!(document.activeElement instanceof HTMLButtonElement)) (fill.disabled ? go : fill).focus({ preventScroll: true });
          });
        }, 'btn wearer');
        b.dataset.sound = 'open';
        return b;
      };

      const draw = (): void => {
        const best = count(run, 'cave:best');
        const lacks = canFill(run, floor);
        fill.disabled = !lacks;
        fill.classList.toggle('main', lacks);
        go.classList.toggle('main', !lacks);
        body.replaceChildren(
          el('div', 'stack',
            best > 0 && el('p', '', `${best}층까지 내려가 보았다.`),
            gates.length > 1 && el('div', 'set-row',
              el('p', '', '들어갈 층'),
              el('div', { class: 'choice', attrs: { role: 'group', 'aria-label': '들어갈 층' } }, ...gates.map((g) => {
                const b = button(`${g}층`, () => {
                  floor = g;
                  redraw();
                }, 'tab');
                b.dataset.sound = 'move';
                b.setAttribute('aria-pressed', String(g === floor));
                return b;
              }))),
            el('div', 'gear-sub tip',
              el('p', '', `${hallOf(floor) === 'rest' ? `${floor}층은 쉬는 층이다. 그 아래의 적은 ${caveLevel(floor + 1)}레벨이다.` : `${floor}층의 적은 ${caveLevel(floor)}레벨이다.`} 노리개는 한 사람에 ${charmsAt(floor)}개까지 단다.`),
              ...(best > 0 ? [] : [
                el('p', '', `길 셋 가운데 하나를 골라 내려간다. ${CAVE.stretch}층마다 호랑이가 지킨다.`),
                el('p', '', '굴에서는 걸어도 기운이 돌아오지 않는다. 동아줄을 잡으면 언제든 올라온다.'),
              ]))),
          el('div', 'racks', ...run.party.map(who)),
        );
      };
      const stay = button('그만둔다', () => close(null));
      stay.dataset.sound = 'close';
      const go = button('내려간다', () => close(floor));
      go.dataset.sound = 'gate';
      const fill = button('알아서 단다', () => {
        fillCharms(run, floor);
        uiSound('equip');
        onChange();
        redraw();
        go.focus({ preventScroll: true });
      });
      fill.dataset.sound = 'none';
      draw();
      return [body, el('div', 'window-foot', stay, fill, go)];
    },
  });
}

/** 호랑이가 지키던 장비 가운데 하나를 고른다. 되돌릴 수 없으므로 고른 뒤에 한 번 더 누르게 한다 */
export function pickWindow(run: Run): Promise<number> {
  const three = run.loot.slice(-CAVE.picks);
  return openWindow<number>({
    title: '호랑이의 보물',
    cls: 'picks',
    sound: 'learn',
    fill: (close) => {
      let at = -1;
      const take = button('하나를 고른다', () => close(at), 'btn main');
      take.dataset.sound = 'equip';
      take.disabled = true;
      const cards = three.map((g, i) => {
        const h = wearer(run, g);
        const diff = compareGear(h, g);
        const b = button([
          icon(GEAR_ICON[g.cls][g.slot]),
          el('b', `gear-name r${g.rarity}`, g.name),
          el('small', '', `${h.name}, 지금은 ${h[g.slot]?.name ?? BARE[g.slot]}`),
          el('span', 'diff', ...GEAR_STATS.filter((k) => diff[k] !== 0).map((k) => el('span', diff[k] > 0 ? 'up' : 'down', STAT[k].label, el('b', '', `${diff[k] > 0 ? '+' : ''}${statText(k, diff[k])}`)))),
        ], () => {
          at = i;
          cards.forEach((c, n) => c.setAttribute('aria-pressed', String(n === i)));
          take.disabled = false;
          take.textContent = donned(run, g) ? '갈아입는다' : '이것을 갖는다';
        }, 'way treasure');
        b.dataset.sound = 'move';
        b.setAttribute('aria-pressed', 'false');
        return b;
      });
      return [el('p', 'gear-sub', `하나만 갖는다. 지금 것보다 나으면 바로 갈아입고, 쓰던 것은 판다.${three.some((g) => gearGain(wearer(run, g), g) > 0 && !donned(run, g)) ? ' 만든 것이나 하나뿐인 것을 쓰고 있으면, 넣어 둔 것보다 나을 때만 바꿀지 묻는다.' : ''}`), el('div', 'treasures', ...cards), el('div', 'window-foot', take)];
    },
  });
}
