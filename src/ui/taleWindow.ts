import type { Lead } from '../core/tales';
import type { Place } from '../data/town';
import { button, el, icon } from './dom';
import { openWindow } from './window';

/** 들을 곁 이야기가 있는 마을의 장소에서, 이야기를 들을지 늘 하던 일을 할지 고른다. errand는 지금 여기서 할 일의 글이고, 있으면 그것을 먼저 권한다. 그냥 닫으면 null */
export function taleWindow(place: Place, leads: readonly Lead[], errand: string | null): Promise<Lead | 'usual' | null> {
  return openWindow<Lead | 'usual' | null>({
    title: place.name,
    escape: { value: null },
    fill: (close) => {
      const tales = leads.map((l, i) => {
        const first = i === 0 && errand === null;
        const b = button([icon('ui_tale'), el('span', '', l.tale.name)], () => close(l), first ? 'btn main told' : 'btn told');
        b.autofocus = first;
        b.dataset.sound = 'page';
        return b;
      });
      const usual = button(errand ?? place.act, () => close('usual'), errand === null ? 'btn' : 'btn main');
      usual.autofocus = errand !== null;
      return [el('p', 'gear-sub', '들을 이야기가 있다'), el('div', 'roads', ...tales, usual)];
    },
  });
}
