import { ATLAS, assetUrl } from '../assets';
import { adviseOf } from '../core/market';
import { beaten, openRegions, type Run } from '../core/run';
import type { RegionId } from '../core/types';
import { FLOORS, REGIONS, REGION_IDS, firstFloor } from '../data/floors';
import { MOBS } from '../data/mobs';
import { NOTES } from '../data/story/notes';
import { button, el, icon } from './dom';
import { closeFoot, openWindow } from './window';
import { josa } from './words';

/** 지도 도트 하나의 크기(CSS 픽셀). 화면에 맞으면서 뭉개지지 않는 가장 큰 것을 고른다 */
function mapDot(): number {
  const { innerWidth: w, innerHeight: h, devicePixelRatio } = window;
  const dpr = devicePixelRatio || 1;
  const room = w > h ? { w: w * 0.6, h: h - 74 } : { w: w - 68, h: h * 0.62 };
  return Math.max(1, Math.floor(Math.min((room.w * dpr) / 288, (room.h * dpr) / 300))) / dpr;
}

/** 성문을 나서며 펼치는 지도. 갈 층의 번호를 돌려준다. 그냥 닫으면 null */
export function mapWindow(run: Run): Promise<number | null> {
  const open = openRegions(run);
  return openWindow<number | null>({
    title: '어디로 갈까',
    cls: 'map-window',
    sound: 'page',
    escape: { value: null },
    fill: (close) => {
      // 아직 주인을 잡지 않은 곳 가운데 가장 먼저 열린 곳을 권한다
      let at: RegionId = open.find((r) => !beaten(run, r)) ?? open.at(-1)!;
      const dot = mapDot();
      const sheet = el('div', { class: `worldmap${dot < 1 ? ' small' : ''}`, attrs: { role: 'radiogroup', 'aria-label': '사냥터' }, style: { '--m': `${dot}px`, 'background-image': `url(${assetUrl('worldmap.png')})` } });
      const info = el('div', 'stack');
      const spots = REGION_IDS.map((id) => {
        const [x, y] = ATLAS.worldmap[id]!;
        const known = open.includes(id);
        const b = button([known ? el('span', '', REGIONS[id].name) : icon('ui_lock'), beaten(run, id) && icon('ui_check')], () => {
          at = id;
          draw();
        }, 'map-spot');
        b.dataset.sound = 'move';
        b.style.setProperty('--x', String(x));
        b.style.setProperty('--y', String(y));
        b.disabled = !known;
        b.setAttribute('aria-label', known ? REGIONS[id].name : '아직 모르는 곳');
        b.setAttribute('role', 'radio');
        return b;
      });
      const [tx, ty] = ATLAS.worldmap.town!;
      sheet.append(el('span', { class: 'map-spot home', style: { '--x': String(tx), '--y': String(ty) } }, el('span', '', '버들골')), ...spots);

      const draw = (): void => {
        spots.forEach((s, i) => s.setAttribute('aria-checked', String(REGION_IDS[i] === at)));
        const r = REGIONS[at];
        const first = firstFloor(at);
        const floors = FLOORS.filter((f) => f.region === at).map((f) => FLOORS.indexOf(f));
        const notes = NOTES.filter((n) => n.region === at);
        const got = notes.filter((n) => run.notes.includes(n.id)).length;
        const roads = floors.filter((d) => d <= run.reached).map((d) => {
          const f = FLOORS[d]!;
          const name = floors.length === 1 ? `${r.name}으로 들어간다` : `${f.stage + 1}층으로`;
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
      return [sheet, info, closeFoot(() => close(null), '마을에 더 있는다')];
    },
  });
}
