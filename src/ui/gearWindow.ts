import { wornIn } from '../core/cave';
import { ousted, spareOf } from '../core/craft';
import { compareGear, gearGain, isHeirloom } from '../core/loot';
import { dressOf, heededOf } from '../core/party';
import { caveOf, takeLoot, wearer, type Run } from '../core/run';
import type { CharmId, Gear, Hero, SpiritId } from '../core/types';
import { charmsAt } from '../data/cave';
import { CLASSES, SPIRITS } from '../data/classes';
import { habitIn } from '../data/craft';
import { CHARMS, GEAR_STATS, RARITY, STAT } from '../data/gear';
import { button, el, icon } from './dom';
import { face } from './sprite';
import { BARE, GEAR_ICON, gearStats, habitLine, jeon, josa, statText } from './words';
import { closeFoot, openWindow } from './window';

/** 되찾을 길이 없는 물건을 파는 단추는 두 번 눌러야 듣는다. 대사를 넘기던 손이 잘못 팔지 않게 한다 */
function twice(label: string, warn: string, does: () => void, cls: string, sound: string): HTMLButtonElement {
  let sure = false;
  const b = button(label, () => {
    if (sure) return does();
    sure = true;
    b.textContent = warn;
    b.dataset.sound = sound;
  }, cls);
  b.dataset.sound = 'move';
  // 누르고 있는 Enter는 저절로 여러 번 눌린다. 두 번째는 손을 떼고 다시 눌러야 듣는다
  b.addEventListener('keydown', (e) => {
    if (e.repeat && e.key === 'Enter') e.preventDefault();
  });
  return b;
}

/** 벗으면 팔지 않고 넣어 두는 것인지. 만든 것과 하나뿐인 것이다 */
const dear = (g: Gear | null): boolean => g !== null && (isHeirloom(g) || habitIn(g) !== null);
/** 지금 것보다 나을 것이 없는 장비인지. 신령한 것은 언제나 직접 고르게 한다. 버릇이 깃든 것을 입고 있으면, 숫자가 그보다 높고 넣어 둔 것보다도 나은 것만 묻는다 */
function dull(run: Run, g: Gear): boolean {
  const h = wearer(run, g);
  const old = h[g.slot];
  if (!old || isHeirloom(g)) return false;
  if (!dear(old)) return g.rarity < 3 && gearGain(h, g) <= 0;
  const spare = spareOf(run, h, g.slot);
  return gearGain(h, g) <= 0 || (spare !== undefined && gearGain({ ...h, [g.slot]: spare }, g) <= 0);
}

/** 주운 장비를 하나씩 끼거나 판다. 나아지지 않는 것은 묻지 않고 팔아 sold로 알린다 */
export async function gearWindow(run: Run, on: { sold(g: Gear): void; change(): void }): Promise<void> {
  while (run.loot.length > 0) {
    const g = run.loot[0]!;
    if (dull(run, g)) {
      takeLoot(run, false);
      on.sold(g);
      on.change();
      continue;
    }
    const h = wearer(run, g);
    const gain = gearGain(h, g);
    const diff = compareGear(h, g);
    const old = h[g.slot];
    const changes = GEAR_STATS.filter((k) => diff[k] !== 0);
    const spare = spareOf(run, h, g.slot);
    const use = await openWindow<boolean | 'keep'>({
      title: '전리품',
      cls: `loot sides r${g.rarity}`,
      sound: g.rarity >= 2 ? 'learn' : 'open',
      fill: (close) => {
        const forged = h.forge[g.slot];
        const only = isHeirloom(g);
        /** 바꿔 입지 않고 넣어 둘 수도 있는지 */
        const saves = dear(old) || (only && old !== null);
        const sold = ousted(run, h, g);
        const [price, cls] = [`${jeon(g.price)}에 판다`, gain > 0 ? 'btn' : 'btn main'];
        const sell = gain > 0 || only ? twice(price, only ? '다시 얻지 못한다. 그래도 판다' : '한 번 더 누르면 판다', () => close(false), cls, 'coin') : button(price, () => close(false), cls);
        const wear = button(g.slot === 'weapon' ? '바꿔 든다' : '갈아입힌다', () => close(true), gain > 0 && !dear(old) ? 'btn main' : 'btn');
        const keep = saves && button('넣어 둔다', () => close('keep'), dear(old) ? 'btn main' : 'btn');
        if (gain <= 0 && !only) sell.dataset.sound = 'coin';
        wear.dataset.sound = 'equip';
        if (keep) keep.dataset.sound = 'page';
        return [
          el(
            'div', 'stack',
            el('div', 'gear', icon(GEAR_ICON[g.cls][g.slot], 'big'), el('div', '', el('p', `gear-name r${g.rarity}`, g.name), el('p', 'gear-sub', `${only ? '하나뿐인' : RARITY[g.rarity].name} ${CLASSES[g.cls].name} ${g.slot === 'weapon' ? '무기' : '옷'}`), el('p', 'gear-sub', gearStats(g)))),
            el('div', 'gear-who', face(h.cls, dressOf(h)), el('div', '', el('p', '', `${h.name}, 지금은 ${old?.name ?? BARE[g.slot]}`), old && el('p', 'gear-sub', sold === old ? `바꾸면 쓰던 것은 ${jeon(old.price)}에 판다` : `바꾸면 쓰던 것은 넣어 둔다${sold ? `. 전에 넣어 둔 ${josa(sold.name, '은', '는')} 판다` : ''}`))),
          ),
          el(
            'div', 'stack',
            el('ul', 'diff', ...changes.map((k) => el('li', diff[k] > 0 ? 'up' : 'down', el('span', '', STAT[k].label), el('b', '', `${diff[k] > 0 ? '+' : ''}${statText(k, diff[k])}`)))),
            forged > 0 && el('p', 'gear-sub', `벼린 ${forged}단의 힘까지 셈한 차이다`),
            habitIn(old) && el('p', 'gear-sub', `바꾸면 이 버릇은 듣지 않는다: ${habitLine(old)}`),
            saves && el('p', 'gear-sub', `넣어 두면 인물 창에서 언제든 꺼내 입는다${spare && !only ? `. 전에 넣어 둔 ${josa(spare.name, '은', '는')} 판다` : ''}`),
          ),
          el('div', 'window-foot', sell, keep, wear),
        ];
      },
    });
    takeLoot(run, use);
    on.change();
  }
}

/** 띠의 신이 나눠 준 기운을 보인다. 그 직업의 몸에 배고, 먼저 받은 것이 있으면 어느 것이 들을지 고른다. 새것을 고르면 참이다 */
export function spiritWindow(run: Run, id: SpiritId): Promise<boolean> {
  const s = SPIRITS[id];
  const old = heededOf(s.cls, run.flags);
  const whose = `${run.party.find((h) => h.cls === s.cls)?.name ?? CLASSES[s.cls].name}의`;
  const row = (x: SpiritId, note?: string): HTMLElement => el('div', 'gear', icon(SPIRITS[x].icon, 'big'), el('div', '', el('p', 'gear-name r3', SPIRITS[x].name, note && el('small', '', ` ${note}`)), el('p', 'gear-sub', SPIRITS[x].desc)));
  return openWindow<boolean>({
    title: '띠 신의 기운',
    cls: old && old !== id ? 'sides' : undefined,
    sound: null,
    escape: { value: false },
    fill: (close) => {
      if (!old || old === id) return [row(id), el('p', 'gear-sub', `${whose} 몸에 밴다. 달지 않아도 늘 듣고, 인물 창에서 다시 본다.`), closeFoot(() => close(false), '받는다')];
      const swap = button(`${josa(s.name, '으로', '로')} 바꾼다`, () => close(true), 'btn main');
      swap.dataset.sound = 'equip';
      return [
        row(old, '지금 듣는다'), row(id, '새로 받았다'),
        el('p', 'gear-sub', `${whose} 몸에는 기운이 하나만 듣는다. 인물 창에서 언제든 바꾼다.`),
        el('div', 'window-foot', button('그대로 둔다', () => close(false)), swap),
      ];
    },
  });
}

/** 노리개를 새로 얻었을 때. 그 자리에서 달 사람을 고른다. 나중으로 미루면 null */
export function charmWindow(run: Run, id: CharmId): Promise<string | null> {
  const c = CHARMS[id];
  return openWindow<string | null>({
    title: '노리개',
    cls: 'sides charm-gift',
    sound: null,
    escape: { value: null },
    fill: (close) => {
      const floor = caveOf(run);
      const most = floor > 0 ? charmsAt(floor) : 1;
      const worn = (h: Hero): CharmId[] => (floor > 0 ? wornIn(run, h.uid, floor) : h.charm ? [h.charm] : []);
      const first = run.party.find((h) => worn(h).length < most) ?? run.party[0]!;
      /** 달면 이것과 바뀐다 */
      const loses = (h: Hero) => (worn(h).length >= most ? CHARMS[worn(h).at(-1)!] : null);
      const who = run.party.map((h) => {
        const old = loses(h);
        const b = button([face(h.cls, dressOf(h)), el('span', '', el('span', '', h.name), el('small', '', old?.name ?? (most > 1 ? `${most - worn(h).length}자리가 비었다` : '노리개가 없다'))), old && el('small', 'wearer-has', old.desc)], () => close(h.uid), 'btn wearer');
        b.dataset.sound = 'equip';
        b.autofocus = h === first;
        return b;
      });
      const later = button('나중에 단다', () => close(null));
      later.dataset.sound = 'close';
      return [
        el(
          'div', 'stack',
          el('div', 'gear', icon(c.icon, 'big'), el('div', '', el('p', 'gear-name r3', c.name), el('p', 'gear-sub', c.desc))),
          el('p', 'gear-sub', `${floor > 0 ? `${floor}층에서는 한 사람에 ${most}개까지` : '한 사람에 하나씩'} 단다.${run.party.some(loses) ? ` 이미 ${most > 1 ? '다 달았으면 맨 뒤의 것과' : '단 것이 있으면 그것과'} 바꾼다.` : ''} 인물 창에서 언제든 바꾼다.`),
        ),
        el('div', 'wearers', ...who),
        el('div', 'window-foot', later),
      ];
    },
  });
}
