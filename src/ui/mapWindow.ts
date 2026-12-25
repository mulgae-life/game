import { adviseOf } from '../core/market';
import { beaten, openRegions, type Run } from '../core/run';
import type { RegionId } from '../core/types';
import { FLOORS, REGIONS, firstFloor } from '../data/floors';
import { MOBS } from '../data/mobs';
import { NOTES } from '../data/story/notes';
import type { Room } from '../scale';
import { button, el } from './dom';
import { dots } from './dress';
import { closeFoot, openWindow } from './window';
import { josa } from './words';
import { worldMap, type WorldMap } from './worldMap';

/** 지도 둘레에서 창이 쓰는 자리. edge는 화면 가장자리에 비우는 폭(px), w와 h는 창틀과 여백(도트), side는 옆에 세운 글과 그 사이(도트). town.css의 .map-wide와 맞춘다 */
const FRAME = { edge: 16, w: 30, h: 76, side: 164 };
/** 지도를 글 위에 두면 화면의 높이에서 이만큼을 쓴다 */
const SHARE = 0.62;
/** 지도가 이보다 작으면(px) 옆의 사냥터를 잘못 짚는다. 낮은 화면에서 넘치면 굴려서 본다 */
const LEAST: Room = { w: 160, h: 232 };

/** 지도가 쓸 자리(px). 넓은 화면에서는 글을 옆에 세우되, 지도에 남는 폭이 모자라면 아래에 둔다 */
function roomFor({ innerWidth: w, innerHeight: h }: Window): { wide: boolean; room: Room } {
  const across = w - FRAME.edge - dots(FRAME.w);
  const left = across - dots(FRAME.side);
  const wide = w > h && left >= LEAST.w;
  return { wide, room: { w: wide ? left : across, h: Math.max(LEAST.h, wide ? h - dots(FRAME.h) : h * SHARE) } };
}

/** 성문을 나서며 펼치는 지도. 갈 층의 번호를 돌려준다. 그냥 닫으면 null */
export function mapWindow(run: Run): Promise<number | null> {
  const open = openRegions(run);
  let map: WorldMap | null = null;
  const fit = (): void => {
    if (!map) return;
    const { wide, room } = roomFor(window);
    map.root.closest('.map-window')?.classList.toggle('map-wide', wide);
    map.fit(room);
  };
  // 펴 둔 채로 휴대폰을 돌려도 지도가 화면에 맞는다
  window.addEventListener('resize', fit);
  return openWindow<number | null>({
    title: '어디로 갈까',
    cls: 'map-window',
    sound: 'page',
    escape: { value: null },
    fill: (close) => {
      // 아직 주인을 잡지 않은 곳 가운데 가장 먼저 열린 곳을 권한다
      let at: RegionId = open.find((r) => !beaten(run, r)) ?? open.at(-1)!;
      const info = el('div', 'stack');
      const sheet = worldMap({
        open, done: (id) => beaten(run, id),
        pick: (id) => {
          at = id;
          draw();
        },
      });

      const draw = (): void => {
        sheet.mark(at);
        const r = REGIONS[at];
        const first = firstFloor(at);
        const floors = FLOORS.filter((f) => f.region === at).map((f) => FLOORS.indexOf(f));
        const notes = NOTES.filter((n) => n.region === at);
        const got = notes.filter((n) => run.notes.includes(n.id)).length;
        const roads = floors.filter((d) => d <= run.reached).map((d) => {
          const f = FLOORS[d]!;
          const name = floors.length === 1 ? `${josa(r.name, '으로', '로')} 들어간다` : `${f.stage + 1}층으로`;
          const b = button([el('span', '', name), f.last && !beaten(run, at) && el('small', '', '주인이 있다')], () => close(d), d === (floors.filter((x) => x <= run.reached).at(-1) ?? first) ? 'btn main' : 'btn');
          b.dataset.sound = 'gate';
          return b;
        });
        info.replaceChildren(
          el('p', 'map-name', el('b', '', r.name), el('span', '', `권장 ${adviseOf(run, at)}레벨`)),
          el('p', 'gear-sub', `${beaten(run, at) ? `${josa(MOBS[r.boss].name, '은', '는')} 물러났다` : `주인 ${MOBS[r.boss].name}`}. 쪽지 ${got}/${notes.length}`),
          el('div', 'roads', ...roads),
        );
      };
      draw();
      map = sheet;
      // 창에 들어간 뒤, 그려지기 전에 맞춘다
      queueMicrotask(fit);
      return [sheet.root, info, closeFoot(() => close(null), '마을에 남는다', false)];
    },
  }).finally(() => window.removeEventListener('resize', fit));
}
