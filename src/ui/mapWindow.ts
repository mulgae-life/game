import { caveOpen, gatesOf } from '../core/cave';
import { adviseOf, lordAdvise } from '../core/market';
import { LAST_CAVE, beaten, count, densAt, flagged, leader, openDens, openRegions, ringAt, unlocked, type Run } from '../core/run';
import { hunting } from '../core/craft';
import { nextStop } from '../core/story';
import { talesOn } from '../core/tales';
import type { DenId, RegionId, RingId } from '../core/types';
import { CAVE, caveLevel } from '../data/cave';
import { RINGS, RING_IDS } from '../data/dens';
import { HABITS, matName } from '../data/craft';
import { ALL_FLOORS, REGIONS, REGION_IDS, firstFloor, floorsOf, landOf, ringOf } from '../data/floors';
import { MOBS } from '../data/mobs';
import { NOTES } from '../data/story/notes';
import type { Room } from '../scale';
import { button, el, icon } from './dom';
import { dots } from './dress';
import { closeFoot, openWindow } from './window';
import { josa } from './words';
import { worldMap, type WorldMap } from './worldMap';

/** 지도 둘레에서 창이 쓰는 자리. edge는 화면 가장자리에 비우는 폭(px), w와 h는 창틀과 여백(도트), side는 옆에 세운 글과 그 사이, foot는 맨 아래의 단추, fade는 그 위의 흐린 띠(도트). town.css의 .map-wide, window.css의 .more와 맞춘다 */
const FRAME = { edge: 16, w: 30, h: 76, side: 164, foot: 44, fade: 16 };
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

/** 지도를 펴면 처음에 고르는 곳. 할 일이 이끄는 곳이 있는 땅이나 묶음이다 */
export function firstSpot(run: Run): RegionId | RingId | 'cave' {
  const to = nextStop(run);
  if (to === null) return flagged(run, LAST_CAVE) ? 'cave' : openRegions(run).at(-1)!;
  return to === 'cave' ? to : (ringOf(to) ?? landOf(to));
}

/** 권장 레벨이 주인공보다 이만큼 넘게 높으면 붉게 적는다 */
const STEEP = 5;
export const steep = (run: Run, level: number): boolean => level > leader(run).level + STEEP;

/** 성문을 나서며 펼치는 지도. 갈 층의 번호나, 호랑이굴이면 cave를 돌려준다. 그냥 닫으면 null */
export function mapWindow(run: Run): Promise<number | 'cave' | null> {
  const open = openRegions(run);
  const free = openDens(run);
  /** 큰 사냥터의 둘레에 열린 곳 */
  const densOf = (r: RegionId): DenId[] => densAt(run, r).filter((id) => free.includes(id));
  /** 어느 땅에도 딸리지 않은 묶음. 지금은 하나뿐이다 */
  const ring = RING_IDS.find((id) => ringAt(run, id).length > 0);
  const courts = ring ? ringAt(run, ring) : [];
  /** 이 사냥터에 가서 할 곁 이야기가 있는지 */
  const told = (r: RegionId): boolean => floorsOf(r).some((f) => talesOn(run, f.id).length > 0);
  let map: WorldMap | null = null;
  /** 권하는 단추가 가려 있으면 보이는 데까지만 굴린다. 맨 아래에 붙은 단추 줄과 그 위의 흐린 띠가 덮고 있으면 그 높이만큼 더 굴린다 */
  const reveal = (): void => {
    const body = map?.root.closest('.window-body');
    const go = body?.querySelector<HTMLElement>('.stack .btn.main');
    if (!body || !go) return;
    const [foot, at] = [body.querySelector('.window-foot')!, go].map((e) => e.getBoundingClientRect());
    const covers = foot!.right > at!.left && foot!.top < body.getBoundingClientRect().bottom;
    go.style.scrollMarginBottom = `${covers ? foot!.height + dots(FRAME.fade) : 0}px`;
    go.scrollIntoView({ block: 'nearest' });
  };
  const fit = (): void => {
    if (!map) return;
    const { wide, room } = roomFor(window);
    const box = map.root.closest('.map-window');
    box?.classList.toggle('map-wide', wide);
    map.fit(room);
    // 지도 아래에 자리가 남으면 단추를 그리로 내려 옆의 글을 한눈에 보인다
    box?.classList.toggle('map-short', wide && map.root.offsetHeight + dots(FRAME.foot) <= room.h);
  };
  // 펴 둔 채로 휴대폰을 돌려도 지도가 화면에 맞고, 갈 곳의 단추가 보인다
  const turned = (): void => {
    fit();
    reveal();
  };
  window.addEventListener('resize', turned);
  return openWindow<number | 'cave' | null>({
    title: '어디로 갈까',
    cls: 'map-window',
    sound: 'page',
    escape: { value: null },
    fill: (close) => {
      const wish = hunting(run);
      const lair = wish && HABITS[wish].den;
      /** 마을에서 알려 주는 할 일이 이끄는 곳 */
      const bound = nextStop(run);
      let at = firstSpot(run);
      const info = el('div', 'stack');
      const go = (to: typeof at): void => {
        at = to;
        draw();
        reveal();
      };
      const sheet = worldMap({
        open, done: (id) => beaten(run, id), tale: (id) => told(id) || densOf(id).some(told),
        pick: go,
        ...(ring && {
          ring: {
            id: ring,
            tale: courts.some(told),
            pick: () => go(ring),
          },
        }),
        ...(caveOpen(run) && {
          cave: () => go('cave'),
        }),
      });

      const levelText = (level: number, text = `${level}레벨`): HTMLElement => el('span', steep(run, level) ? 'steep' : '', text);
      const advise = (level: number): HTMLElement => levelText(level, `권장 ${level}레벨`);

      /** 버들골 뒷산에 저절로 생긴 굴 */
      const cave = (): HTMLElement[] => {
        const best = count(run, 'cave:best');
        const b = button('채비를 한다', () => close('cave'), 'btn main');
        b.dataset.sound = 'page';
        return [
          el('p', 'map-name', el('b', '', CAVE.name), advise(caveLevel(gatesOf(run).at(-1)!))),
          el('p', 'gear-sub', best > 0 ? `${best}층까지 내려가 보았다` : '바닥이 보이지 않는다'),
          el('div', 'roads', b),
          el('p', 'gear-sub', '굴이 삼킨 사냥터가 층층이 쌓여 있다. 노리개를 여러 개 달고 내려간다.'),
        ];
      };

      const den = (id: DenId): HTMLElement => {
        const { name, boss } = REGIONS[id];
        const done = beaten(run, id);
        const level = adviseOf(run, id);
        const b = button([el('span', '', name), el('small', '', levelText(level), `, ${MOBS[boss].name}`), done && icon('ui_check', 'map-done'), told(id) && icon('ui_tale', 'map-tale'), id === lair && icon('ui_star', 'map-tale')], () => close(firstFloor(id)), 'btn den');
        b.classList.toggle('main', id === bound);
        b.setAttribute('aria-label', `${name}, 권장 ${level}레벨, ${done ? `${josa(MOBS[boss].name, '을', '를')} 이겼다` : `${ringOf(id) ? '신' : '왕'} ${MOBS[boss].name}`}${told(id) ? ', 곁 이야기가 있다' : ''}${id === lair ? `, ${josa(matName(wish!), '이', '가')} 나온다` : ''}`);
        b.dataset.sound = 'gate';
        return b;
      };

      /** 띠의 신들이 지키는 마당. 하나를 이길 때마다 다음 마당이 열린다 */
      const yards = (id: RingId): HTMLElement[] => [
        el('p', 'map-name', el('b', '', RINGS[id].name), advise(adviseOf(run, courts.at(-1)!))),
        el('p', 'gear-sub', '띠의 신들이 저마다 마당을 지킨다. 이기면 책력에 도장을 찍어 주고, 다음 마당이 열린다.'),
        el('h3', 'sub-title', '신들의 마당', el('small', '', `이긴 신 ${downs(courts)}`)),
        el('div', 'dens', ...courts.map(den)),
      ];

      const downs = (ids: DenId[]): string => `${ids.filter((id) => beaten(run, id)).length}/${ids.length}`;

      const draw = (): void => {
        sheet.mark(at);
        if (at === 'cave') return info.replaceChildren(...cave());
        if (at === ring) return info.replaceChildren(...yards(ring));
        const here = at as RegionId;
        const r = REGIONS[here];
        const all = floorsOf(here);
        const floors = all.map((f) => ALL_FLOORS.indexOf(f)).filter((d) => unlocked(run, d));
        const notes = NOTES.filter((n) => n.region === here);
        const got = notes.filter((n) => run.notes.includes(n.id)).length;
        const dens = densOf(here);
        const roads = floors.map((d) => {
          const f = ALL_FLOORS[d]!;
          const name = all.length === 1 ? `${josa(r.name, '으로', '로')} 들어간다` : `${f.stage + 1}층으로`;
          const b = button([el('span', '', name), f.last && !beaten(run, here) && el('small', '', '주인이 있다'), talesOn(run, f.id).length > 0 && el('small', 'told', icon('ui_tale'), '곁 이야기')], () => close(d), d === floors.at(-1) && !dens.some((id) => id === bound) ? 'btn main' : 'btn');
          b.dataset.sound = 'gate';
          return b;
        });
        const around = densAt(run, here);
        // 다른 큰 사냥터의 둘레에 왕이 남아 있으면 그리로 건너가게 한다
        const wild = open.filter((id) => id !== here && densOf(id).some((d) => !beaten(run, d)));
        info.replaceChildren(
          el('p', 'map-name', el('b', '', r.name), advise(adviseOf(run, here))),
          el('p', 'gear-sub', `${beaten(run, here) ? `${josa(MOBS[r.boss].name, '은', '는')} 물러났다` : `주인 ${josa(MOBS[r.boss].name, '은', '는')} ${lordAdvise(run, here)}레벨에 맞설 만하다`}. 쪽지 ${got}/${notes.length}`),
          ...(here === REGION_IDS.at(-1) && run.loop > 0 ? [el('p', 'gear-sub', '주인을 이기면 하루가 지나고 온 사냥터가 세진다.')] : []),
          el('div', 'roads', ...roads),
          ...(dens.length > 0
            ? [el('h3', 'sub-title', '둘레의 사냥터', el('small', '', `이긴 왕 ${downs(dens)}`)), el('div', 'dens', ...dens.map(den))]
            : around.length > 0 ? [el('p', 'gear-sub', `주인을 이기면 둘레의 사냥터 ${around.length}곳이 열린다.`)] : []),
          ...(wild.length > 0 ? [el('div', 'wild', el('span', 'gear-sub', '둘레에 왕이 남은 곳'), ...wild.map((id) => button([REGIONS[id].name, el('small', '', downs(densOf(id)))], () => {
            go(id);
            // 누른 단추가 사라지므로 새로 고른 땅으로 초점을 옮긴다
            sheet.root.querySelector<HTMLElement>('[aria-checked=true]')?.focus({ preventScroll: true });
          }, 'leaf')))] : []),
        );
      };
      draw();
      map = sheet;
      // 창에 들어간 뒤, 그려지기 전에 맞춘다
      queueMicrotask(() => {
        fit();
        reveal();
      });
      return [sheet.root, info, closeFoot(() => close(null), '마을에 남는다', false)];
    },
  }).finally(() => window.removeEventListener('resize', turned));
}
