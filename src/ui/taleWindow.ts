import type { Lead } from '../core/tales';
import type { Place } from '../data/town';
import { button, el, icon } from './dom';
import { openWindow } from './window';

/** 들을 곁 이야기가 있는 마을의 장소에서, 이야기를 들을지 늘 하던 일을 할지 고른다. 그냥 닫으면 null */
export function taleWindow(place: Place, leads: readonly Lead[]): Promise<Lead | 'usual' | null> {
  return openWindow<Lead | 'usual' | null>({
    title: place.name,
    escape: { value: null },
    fill: (close) => {
      const tales = leads.map((l, i) => {
        const b = button([icon('ui_tale'), el('span', '', l.tale.name)], () => close(l), i === 0 ? 'btn main told' : 'btn told');
        b.autofocus = i === 0;
        b.dataset.sound = 'page';
        return b;
      });
      return [el('p', 'gear-sub', '들을 이야기가 있다'), el('div', 'roads', ...tales, button(place.act, () => close('usual'), 'btn'))];
    },
  });
}
