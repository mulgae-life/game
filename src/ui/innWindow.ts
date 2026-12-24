import { ACORN_PRICE, buy, PRICES, sellAcorns, type Run } from '../core/run';
import type { ItemId } from '../core/types';
import { FLOORS } from '../data/floors';
import { button, el, icon, keepFocus } from './dom';
import { openWindow } from './window';

/** 주막. 쉬고, 팔고, 사고, 다음에 갈 사냥터를 고른다. 고른 사냥터의 깊이를 돌려준다 */
export function innWindow(run: Run): Promise<number> {
  return openWindow<number>({
    title: '주막',
    cls: 'inn',
    fill: (close) => {
      const body = el('div', 'inn-goods');
      const say = el('p', 'inn-say', '“어서 와요. 국밥 한 그릇 하고 푹 쉬어요.”');
      const row = (pic: string, name: string, count: number, label: string, can: boolean, act: () => string): HTMLElement => {
        const b = button(label, () => {
          say.textContent = act();
          keepFocus(draw);
        });
        b.disabled = !can;
        return el('div', 'goods', icon(pic), el('span', 'goods-name', name), el('span', 'goods-count', `${count}개`), b);
      };
      const shop = (id: ItemId, pic: string, name: string, thanks: string): HTMLElement =>
        row(pic, name, run.bag[id], `${PRICES[id]}전에 산다`, run.coins >= PRICES[id], () => (buy(run, id) ? thanks : '“돈이 모자라는데요.”'));
      const draw = (): void => {
        body.replaceChildren(
          el('p', 'purse', icon('it_coin'), `가진 돈 ${run.coins}전`),
          row('it_acorn', '도토리', run.bag.acorn, run.bag.acorn > 0 ? `${run.bag.acorn * ACORN_PRICE}전에 다 판다` : '팔 것이 없다', run.bag.acorn > 0, () => `“도토리 값 ${sellAcorns(run)}전이요.”`),
          shop('meat', 'it_meat', '고기', '“갓 구운 고기예요.”'),
          shop('wine', 'it_wine', '동동주', '“한 병 잘 익었어요.”'),
        );
      };
      draw();
      const roads = FLOORS.slice(0, run.reached + 1).map((f, i) =>
        button([el('span', '', f.name), el('small', '', `권장 ${f.advise + run.loop * 6}레벨`)], () => close(i), i === run.reached ? 'btn main road' : 'btn road'),
      );
      return [say, body, el('p', 'inn-ask', '어디로 갈까?'), el('div', 'roads', ...roads.reverse())];
    },
  });
}
