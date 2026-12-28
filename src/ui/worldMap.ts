import { ATLAS, assetUrl } from '../assets';
import type { RegionId } from '../core/types';
import { CAVE } from '../data/cave';
import { REGIONS, REGION_IDS } from '../data/floors';
import type { Room } from '../scale';
import { button, cutOut, el, icon } from './dom';
import { dotIn, textSize } from './dress';

/** 그림 한 장의 크기(도트) */
export const SHEET: Room = { w: 288, h: 300 };
/** 도트 하나에 글자가 이보다 크면 이름들이 서로 덮는다 */
const LABEL = 13;

export interface WorldMap {
  readonly root: HTMLElement;
  /** 고른 곳을 표시한다 */
  mark(at: RegionId | 'cave'): void;
  /** 자리(px)에 들어가는 가장 큰 크기로 그린다. 도트는 뭉개지지 않는다 */
  fit(room: Room): void;
}

/** 사냥터가 모두 그려진 지도. cave는 버들골 뒷산에 생긴 굴을 골랐을 때 부른다. 아직 생기지 않았으면 적지 않는다 */
export function worldMap(o: { open: readonly RegionId[]; done(r: RegionId): boolean; tale?(r: RegionId): boolean; pick(r: RegionId): void; cave?: () => void }): WorldMap {
  const spots = REGION_IDS.map((id) => {
    const [x, y] = ATLAS.worldmap[id]!;
    const known = o.open.includes(id);
    const done = o.done(id);
    const b = button([known ? el('span', '', REGIONS[id].name) : icon('ui_lock'), done && icon('ui_check', 'map-done'), o.tale?.(id) && icon('ui_tale', 'map-tale')], () => o.pick(id), `map-spot ${done ? 'done' : ''}`);
    b.dataset.sound = 'move';
    b.style.setProperty('--x', String(x));
    b.style.setProperty('--y', String(y));
    b.disabled = !known;
    b.setAttribute('aria-label', known ? `${REGIONS[id].name}${done ? ', 주인을 이겼다' : ''}${o.tale?.(id) ? ', 곁 이야기가 있다' : ''}` : '아직 모르는 곳');
    b.setAttribute('role', 'radio');
    return b;
  });
  const hole = o.cave && button([cutOut(ATLAS.props.mapcave!, ATLAS.sheetWidth.props_cave!, 'map-hole'), el('span', '', CAVE.name)], o.cave, 'map-spot');
  if (hole) {
    const [x, y] = ATLAS.worldmap.cave!;
    hole.dataset.sound = 'move';
    hole.style.setProperty('--x', String(x));
    hole.style.setProperty('--y', String(y));
    hole.setAttribute('role', 'radio');
  }
  const [tx, ty] = ATLAS.worldmap.town!;
  const root = el(
    'div', { class: 'worldmap', attrs: { role: 'radiogroup', 'aria-label': '사냥터' }, style: { 'background-image': `url(${assetUrl('worldmap.png')})` } },
    el('span', { class: 'map-spot home', style: { '--x': String(tx), '--y': String(ty) } }, el('span', '', '버들골')), ...spots, hole,
  );
  return {
    root,
    mark: (at) => {
      spots.forEach((s, i) => s.setAttribute('aria-checked', String(REGION_IDS[i] === at)));
      hole?.setAttribute('aria-checked', String(at === 'cave'));
    },
    fit: (room) => {
      const dot = dotIn(SHEET.w, SHEET.h, room);
      root.style.setProperty('--m', `${dot}px`);
      root.classList.toggle('small', textSize('--fs-s') > dot * LABEL);
    },
  };
}
