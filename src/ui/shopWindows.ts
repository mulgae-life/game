import { ACORN_PRICE, buy, forge, forgeLimit, forgePrice, keptAcorns, restAtInn, roomPrice, sellAcorns } from '../core/market';
import { derive, titleOf } from '../core/party';
import type { Run } from '../core/run';
import type { Hero, ItemId, SlotId } from '../core/types';
import { FORGE_MAX } from '../data/gear';
import { ITEMS } from '../data/items';
import { button, el, icon, keepFocus, uiSound } from './dom';
import { face } from './sprite';
import { GEAR_ICON } from './words';
import { closeFoot, openWindow } from './window';

/** 돈이 오가는 창이 함께 쓰는 것 */
interface Trade {
  /** 돈이나 체력이 바뀌었을 때 */
  onChange(): void;
  /** 짧은 곡을 튼다 */
  jingle(name: string): void;
}

const purse = (run: Run): HTMLElement => el('p', 'purse', icon('it_coin'), `가진 돈 ${run.coins}전`);

function goods(pic: string, name: string, desc: string, count: number, label: string, can: boolean, act: () => void): HTMLElement {
  const b = button(label, act);
  b.disabled = !can;
  b.dataset.sound = 'none';
  return el('div', 'goods', icon(pic), el('div', '', el('p', '', name, el('span', 'goods-count', ` ${count}개`)), el('p', 'gear-sub', desc)), b);
}

const buyRow = (run: Run, id: ItemId, markup: number, done: () => void): HTMLElement => {
  const price = Math.round(ITEMS[id].price * markup);
  return goods(ITEMS[id].icon, ITEMS[id].name, ITEMS[id].desc, run.bag[id], `${price}전에 산다`, run.coins >= price, () => {
    if (buy(run, id, markup)) uiSound('buy');
    done();
  });
};

/** 주막. 쉬고, 도토리를 팔고, 먹을 것을 산다 */
export function innWindow(run: Run, greeting: string, t: Trade): Promise<void> {
  return openWindow<void>({
    title: '주막',
    escape: { value: undefined },
    fill: (close) => {
      const say = el('p', 'npc-say', `“${greeting}”`);
      const body = el('div', 'stack');
      const draw = (): void => {
        const price = Math.min(run.coins, roomPrice(run));
        const tired = run.party.some((h) => h.hp < derive(h, h.level).maxHp || h.mp < derive(h, h.level).maxMp);
        const bed = button([el('span', '', tired ? '푹 쉰다' : '모두 기운이 넘친다'), el('small', '', price > 0 ? `방값 ${price}전` : '오늘은 그냥 쉬어 간다')], () => {
          restAtInn(run);
          t.jingle('rest');
          say.textContent = '모두 뜨끈한 방에서 푹 쉬었다. 체력과 마력이 가득 찼다.';
          redraw();
        }, 'btn road');
        bed.disabled = !tired;
        bed.dataset.sound = 'none';
        const kept = keptAcorns(run);
        const n = run.bag.acorn - kept;
        body.replaceChildren(
          bed,
          purse(run),
          goods('it_acorn', '도토리', kept > 0 ? `부탁받은 ${kept}개는 남겨 둔다` : '다람쥐가 떨어뜨린다', run.bag.acorn, n > 0 ? `${n * ACORN_PRICE}전에 ${kept > 0 ? '나머지를' : '모두'} 판다` : '팔 것이 없다', n > 0, () => {
            say.textContent = `“도토리 값 ${sellAcorns(run)}전이에요. 묵 쑤면 한 그릇 줄게요.”`;
            uiSound('coin');
            redraw();
          }),
          buyRow(run, 'meat', 1, redraw), buyRow(run, 'wine', 1, redraw), buyRow(run, 'talisman', 1, redraw), buyRow(run, 'ginseng', 1, redraw),
        );
      };
      const redraw = (): void => {
        t.onChange();
        keepFocus(draw);
      };
      draw();
      return [say, body, closeFoot(() => close(undefined))];
    },
  });
}

/** 사냥터를 떠도는 장수. 비싸지만 마을까지 가지 않아도 된다 */
export function peddlerWindow(run: Run, t: Trade): Promise<void> {
  const MARKUP = 1.5;
  return openWindow<void>({
    title: '떠돌이 장수',
    escape: { value: undefined },
    fill: (close) => {
      const body = el('div', 'stack');
      const draw = (): void => {
        const redraw = (): void => {
          t.onChange();
          keepFocus(draw);
        };
        body.replaceChildren(purse(run), ...(['meat', 'wine', 'talisman', 'ginseng'] as const).map((id) => buyRow(run, id, MARKUP, redraw)));
      };
      draw();
      return [el('p', 'npc-say', '“여기까지 온 값이 붙었소. 그래도 죽는 것보다 싸지.”'), body, closeFoot(() => close(undefined))];
    },
  });
}

/** 대장간. 사람마다 무기와 옷 자리를 한 단계씩 벼린다. 장비를 바꿔도 벼린 단계는 남는다 */
export function smithyWindow(run: Run, greeting: string, t: Trade): Promise<void> {
  return openWindow<void>({
    title: '대장간',
    cls: 'smithy',
    escape: { value: undefined },
    fill: (close) => {
      const say = el('p', 'npc-say', `“${greeting}”`);
      const body = el('div', 'stack');
      const row = (h: Hero, slot: SlotId): HTMLElement => {
        const lv = h.forge[slot];
        const price = forgePrice(h, slot);
        const limit = forgeLimit(run);
        const now = derive(h, h.level);
        const then = derive({ ...h, forge: { ...h.forge, [slot]: lv + 1 } }, h.level);
        const gain = slot === 'weapon' ? `공격 +${then.atk - now.atk}, 마력 +${then.maxMp - now.maxMp}` : `체력 +${then.maxHp - now.maxHp}, 방어 +${then.def - now.def}`;
        const full = lv >= FORGE_MAX || price === null;
        const b = button(full ? '다 벼렸다' : lv >= limit ? '다음 사냥터부터' : `${price}전`, () => {
          if (!forge(run, h, slot)) return;
          uiSound('forge_ok');
          say.textContent = lv + 1 >= FORGE_MAX ? '“더는 손댈 데가 없다. 내 평생 제일 잘된 놈이다.”' : `“${h.name}, ${lv + 1}단이다. 조심해서 다뤄라.”`;
          t.onChange();
          keepFocus(draw);
        });
        b.disabled = full || lv >= limit || run.coins < (price ?? 0);
        b.dataset.sound = 'none';
        return el('div', 'goods', icon(GEAR_ICON[h.cls][slot]), el('div', '', el('p', '', h[slot]?.name ?? (slot === 'weapon' ? '맨손' : '맨몸')), el('p', 'pips', ...Array.from({ length: FORGE_MAX }, (_, i) => el('i', i < lv ? 'on' : ''))), el('p', 'gear-sub', full ? '끝까지 벼렸다' : gain)), b);
      };
      const draw = (): void =>
        body.replaceChildren(purse(run), el('p', 'gear-sub', '벼린 단계는 장비를 바꿔도 그 자리에 남는다.'), ...run.party.map((h) => el('section', 'person', el('h3', '', face(h.cls, h.rank), el('span', '', h.name), el('small', '', titleOf(h))), row(h, 'weapon'), row(h, 'armor'))));
      draw();
      return [say, body, closeFoot(() => close(undefined))];
    },
  });
}
