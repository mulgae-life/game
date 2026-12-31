import { ACORN_PRICE, PEDDLER_MARKUP, buy, forge, forgeLimit, forgePrice, forgeTop, keptAcorns, restAtInn, roomPrice, sellAcorns } from '../core/market';
import { crafting } from '../core/craft';
import { derive, dressOf, titleOf } from '../core/party';
import { bundleLeft, bundlePrice, buyBundle, type Run } from '../core/run';
import type { Hero, ItemId, SlotId } from '../core/types';
import { ITEMS, ITEM_IDS } from '../data/items';
import { questOf } from '../data/quests';
import { about, button, el, icon, keepFocus, tab, uiSound } from './dom';
import { face } from './sprite';
import { wallFirst, wallPage } from './wallWindow';
import { BARE, GEAR_ICON, gearIcon, jeon } from './words';
import { openWindow } from './window';

/** 돈이 오가는 창이 함께 쓰는 것 */
interface Trade {
  /** 돈이나 체력이 바뀌었을 때 */
  onChange(): void;
  /** 짧은 곡을 튼다 */
  jingle(name: string): void;
}

const purse = (run: Run, cls = ''): HTMLElement => el('p', `purse ${cls}`, icon('it_coin'), `가진 돈 ${jeon(run.coins)}`);

function goods(pic: string, name: string, desc: string, count: number | null, label: string, can: boolean, act: () => void): HTMLElement {
  const b = about(name, button(label, act));
  b.disabled = !can;
  b.dataset.sound = 'none';
  return el('div', 'goods', icon(pic), el('div', '', el('p', '', name, count !== null && el('span', 'goods-count', ` ${count}개`)), el('p', 'gear-sub', desc)), b);
}

const buyRow = (run: Run, id: ItemId, markup: number, done: () => void): HTMLElement => {
  const price = Math.round(ITEMS[id].price * markup);
  return goods(ITEMS[id].icon, ITEMS[id].name, ITEMS[id].desc, run.bag[id], `${jeon(price)}에 산다`, run.coins >= price, () => {
    if (buy(run, id, markup)) uiSound('buy');
    done();
  });
};

/** 파는 물건을 싼 것부터 늘어놓는다 */
const shelf = (run: Run, markup: number, done: () => void): HTMLElement[] =>
  [...ITEM_IDS].sort((a, b) => ITEMS[a].price - ITEMS[b].price).map((id) => buyRow(run, id, markup, done));

/** 주막. 쉬고, 도토리를 팔고, 먹을 것을 산다 */
export function innWindow(run: Run, greeting: string, t: Trade): Promise<void> {
  return openWindow<void>({
    title: '주막',
    cls: 'sides',
    escape: { value: undefined },
    fill: () => {
      const say = el('p', 'npc-say', `“${greeting}”`);
      const body = el('div', 'stack duo');
      const draw = (): void => {
        const price = Math.min(run.coins, roomPrice(run));
        const tired = run.party.some((h) => h.hp < derive(h, h.level).maxHp || h.mp < derive(h, h.level).maxMp);
        const bed = button([el('span', '', tired ? '푹 쉰다' : '모두 기운이 넘친다'), el('small', '', price > 0 ? `방값 ${jeon(price)}` : '오늘은 그냥 쉬어 간다')], () => {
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
          goods('it_acorn', '도토리', kept > 0 ? `부탁받은 ${kept}개는 남겨 둔다` : run.quests.acorn ? '다람쥐가 떨어뜨린다' : `게시판에서 ${questOf('acorn').need.n}개를 찾는다`, run.bag.acorn, n > 0 ? `${jeon(n * ACORN_PRICE)}에 판다` : '팔 것이 없다', n > 0, () => {
            say.textContent = `“도토리 값 ${jeon(sellAcorns(run))}이에요. 묵 쑤면 한 그릇 줄게요.”`;
            uiSound('coin');
            redraw();
          }),
          ...shelf(run, 1, redraw),
        );
      };
      const redraw = (): void => {
        t.onChange();
        keepFocus(draw);
      };
      draw();
      return [say, body];
    },
  });
}

/** 사냥터를 떠도는 장수. 비싸지만 마을까지 가지 않아도 된다 */
/** 떠돌이 장수. at은 지도에 놓인 것 가운데 몇 번째인지다. 보따리를 사면 창을 닫고 풀어 본다 */
export function peddlerWindow(run: Run, at: number, t: Trade): Promise<void> {
  return openWindow<void>({
    title: '떠돌이 장수',
    cls: 'sides',
    escape: { value: undefined },
    fill: (close) => {
      const body = el('div', 'stack duo');
      const bundle = (): HTMLElement => {
        const price = bundlePrice(run);
        const row = goods('cmd_item', '보따리', '귀한 장비 한 점이 들어 있다. 누구의 것인지는 풀어 보아야 안다.', null, `${jeon(price)}에 산다`, run.coins >= price, () => {
          if (!buyBundle(run, at)) return;
          uiSound('buy');
          t.onChange();
          close();
        });
        row.classList.add('full');
        return row;
      };
      const draw = (): void => {
        const redraw = (): void => {
          t.onChange();
          keepFocus(draw);
        };
        body.replaceChildren(purse(run, 'full'), ...(bundleLeft(run, at) ? [bundle()] : []), ...shelf(run, PEDDLER_MARKUP, redraw));
      };
      draw();
      return [el('p', 'npc-say', '“여기까지 온 값이 붙었소. 그래도 죽는 것보다 싸지.”'), body];
    },
  });
}

/** 대장간. 사람마다 무기와 옷 자리를 한 단계씩 벼린다. 장비를 바꿔도 벼린 단계는 남는다. 결말 뒤에는 벽에 만들 장비의 그림이 걸린다. first는 먼저 펼 쪽이다 */
export function smithyWindow(run: Run, greeting: string, t: Trade, first?: 'forge'): Promise<void> {
  return openWindow<void>({
    title: '대장간',
    cls: 'smithy broad paged',
    escape: { value: undefined },
    fill: () => {
      const say = el('p', 'npc-say', `“${greeting}”`);
      const pages = el('div', { class: 'tabs text', attrs: { role: 'tablist', 'aria-label': '쪽' } });
      const body = el('div');
      let onWall = wallFirst(run, first);
      const wall = crafting(run) ? wallPage(run, () => (t.onChange(), draw()), t.jingle) : null;
      const row = (h: Hero, slot: SlotId): HTMLElement => {
        const lv = h.forge[slot];
        const limit = forgeLimit(run, slot);
        const top = forgeTop(run, slot);
        const price = forgePrice(h, slot, top);
        const now = derive(h, h.level);
        const then = derive({ ...h, forge: { ...h.forge, [slot]: lv + 1 } }, h.level);
        // 방어는 조금씩 올라 오르지 않는 단도 있다. 오르는 것만 적는다
        const up = slot === 'weapon' ? { 공격: then.atk - now.atk, 마력: then.maxMp - now.maxMp } : { 체력: then.maxHp - now.maxHp, 방어: then.def - now.def };
        const gain = `벼리면 ${Object.entries(up).filter(([, n]) => n > 0).map(([name, n]) => `${name} +${n}`).join(', ')}`;
        const full = lv >= top || price === null;
        const b = about(`${h.name}의 ${slot === 'weapon' ? '무기' : '옷'}`, button(full ? '다 벼렸다' : lv >= limit ? '다음 사냥터부터' : `${jeon(price)}에 벼린다`, () => {
          if (!forge(run, h, slot)) return;
          uiSound('forge_ok');
          say.textContent = lv + 1 >= top ? '“더는 손댈 데가 없다. 내 평생 제일 잘된 놈이다.”' : `“${h.name}, ${lv + 1}단이다. 조심해서 다뤄라.”`;
          t.onChange();
          keepFocus(draw);
        }));
        b.disabled = full || lv >= limit || run.coins < (price ?? 0);
        b.dataset.sound = 'none';
        const g = h[slot];
        return el('div', 'goods', icon(g ? gearIcon(g) : GEAR_ICON[h.cls][slot]), el('div', '', el('p', '', g?.name ?? BARE[slot]), el('p', 'pips', ...Array.from({ length: top }, (_, i) => el('i', i < lv ? 'on' : ''))), el('p', 'gear-sub', full ? '끝까지 벼렸다' : gain)), b);
      };
      const benches = (): HTMLElement[] =>
        [purse(run), el('p', 'gear-sub', '벼린 단계는 장비를 바꿔도 그 자리에 남는다.'), ...run.party.map((h) => el('section', 'person', el('h3', '', face(h.cls, dressOf(h)), el('span', '', h.name), el('small', '', titleOf(h, run.flags))), row(h, 'weapon'), row(h, 'armor')))];
      const turn = (to: boolean) => (): void => {
        onWall = to;
        keepFocus(draw);
      };
      const draw = (): void => {
        if (wall) pages.replaceChildren(tab('벽의 그림', onWall, turn(true)), tab('벼리기', !onWall, turn(false)));
        say.hidden = onWall;
        body.className = onWall ? 'wall' : 'stack duo';
        body.replaceChildren(...(onWall && wall ? wall() : benches()));
      };
      draw();
      return [say, wall && pages, body];
    },
  });
}
