import { beaten, knownRegions, placeOf, ringAt } from '../../core/run';
import type { Dress, RegionId } from '../../core/types';
import { CLASSES } from '../../data/classes';
import { RING_IDS } from '../../data/dens';
import { REGION_IDS, landOf, ringOf } from '../../data/floors';
import { PLACES } from '../../data/town';
import type { Room } from '../../scale';
import { button, el, icon, thing } from '../dom';
import { dotIn, textSize } from '../dress';
import { Minimap } from '../Minimap';
import { noteLine, type Note } from '../skillText';
import { SEAT, face, heroSprite, npcFigure, portrait, walker } from '../sprite';
import { ended } from '../words';
import { SHEET, worldMap } from '../worldMap';
import type { Block, Entry, Pic, Reader } from './block';

// 설명서의 덩이를 화면으로 옮긴다

/** 덩이가 창에 시키는 일 */
export interface Turn {
  reader: Reader;
  /** 다른 쪽을 편다 */
  go(to: string): void;
  /** 큰 지도에서 사냥터를 고른다 */
  pick(region: RegionId): void;
}

/** 사냥터에 놓인 것에 내주는 자리(도트). 집은 커서 줄여 그린다 */
const THING: Room = { w: 82, h: 76 };

function picture(p: Pic): HTMLElement {
  if ('icon' in p) return icon(p.icon);
  if ('faces' in p) return el('span', 'pair', ...p.faces.map((c) => face(c)));
  if ('mob' in p) return portrait(p.mob, p.known, SEAT.entry);
  if ('thing' in p) return thing(p.thing, THING);
  if ('npc' in p) return npcFigure(p.npc);
  const { color, size, rim, cross } = p.mark;
  return el('i', { class: cross ? 'mark cross' : 'mark', attrs: { 'aria-hidden': 'true' }, style: { '--c': color, '--n': String(size), '--rim': rim ?? 'transparent' } });
}

/** 자료의 한 문장짜리 설명에는 끝의 마침표가 없다. 설명서에서는 문장마다 찍는다 */
const closed = (n: Note): Note => (n.tone === 'cost' || n.tone === 'link' ? n : { ...n, text: ended(n.text) });

const entry = (e: Entry): HTMLElement =>
  el('li', '',
    el('span', 'entry-pic', picture(e.pic)),
    el('div', 'entry-text', el('p', 'entry-top', el('b', '', e.name), e.tag && el('span', 'info-note', e.tag)), ...e.notes.map((n) => noteLine(closed(n)))));

/** 한 쪽이 whole만큼 넓으면 지도 옆에 글을 놓고, 글에는 text만큼을 남긴다. frame은 위아래로 창틀과 단추가 덮는 높이다. 모두 본문 글자 수 */
const BESIDE = { whole: 30, text: 15, frame: 6.5 };

/** 지도와 그 풀이. 쪽의 너비를 재서 나란히 놓을지 정하고, 남는 자리에 맞춰 지도를 그린다. size는 지도 그림의 크기(도트) */
function besideMap(map: HTMLElement, size: Room, fit: (room: Room) => void, text: HTMLElement[]): HTMLElement {
  // 지도의 크기가 바뀌어도 너비가 그대로인 것을 재야 재는 일이 꼬리를 물지 않는다
  const ruler = el('i', 'ruler');
  const box = el('div', 'beside', ruler, map, el('div', 'stack page', ...text));
  new ResizeObserver(() => {
    const em = textSize('--fs');
    const w = ruler.clientWidth;
    const h = window.innerHeight - BESIDE.frame * em;
    // 좁은 쪽이라도 낮은 화면이라 지도가 작아졌으면 그 옆에 글이 들어간다
    const side = w >= Math.min(BESIDE.whole * em, dotIn(size.w, size.h, { w, h }) * size.w + BESIDE.text * em);
    box.classList.toggle('side', side);
    fit({ w: side ? w - BESIDE.text * em : w, h });
  }).observe(ruler);
  return box;
}

export function draw(b: Block, t: Turn): HTMLElement {
  const { run } = t.reader;
  switch (b.kind) {
    case 'say':
      return el('p', '', b.text);
    case 'head':
      return el('h3', 'sub-title', b.text, b.note && el('small', '', b.note));
    case 'list':
      return el('ul', 'entries', ...b.of.map(entry));
    case 'terms':
      return el('dl', 'keys', ...b.of.flatMap(([name, text]) => [el('dt', '', name), el('dd', '', text)]));
    case 'table':
      return el('table', 'sheet', el('thead', '', el('tr', '', ...b.head.map((x) => el('th', '', x)))), el('tbody', '', ...b.rows.map((row, i) => el('tr', '', ...row.map((x, k) => el('td', k === 0 && b.rarity ? `r${b.rarity[i]}` : '', x))))));
    case 'ranks': {
      const side = (cls: string, name: string, ...who: HTMLElement[]): HTMLElement => el('div', `rank ${cls}`, el('div', 'rank-who', ...who), el('small', '', name));
      const [back, front] = b.ours.map((row) => row.map((c) => walker(c)));
      const [ahead, behind] = b.foes.map((m) => portrait(m, true));
      return el('div', 'rank-view', side('', '뒷줄', ...back!), side('', '앞줄', ...front!), side('foe', '앞줄', ahead!), side('foe', '뒷줄', behind!), el('p', 'reach near', '가까이서 치는 공격'), el('p', 'reach far', '뒷줄까지 닿는 기술'));
    }
    case 'dress': {
      const c = CLASSES[b.cls];
      // 이름 하나는 가운데에서 꺾이지 않는다
      const names = [c.name, ...c.ranks.map((pair) => pair.map((w) => w.name.replaceAll(' ', '\u00a0')).join(', ')), ...(b.late ? [c.rise.name] : [])];
      return el('div', 'dress', ...names.map((name, rank) => el('figure', '', heroSprite(b.cls, 'idle', rank as Dress), el('figcaption', '', name))));
    }
    case 'map': {
      const text = b.beside.map((x) => draw(x, t));
      if (b.of === 'here') {
        const map = new Minimap();
        map.draw(run!);
        const { width, height } = map.root;
        // 마을에서는 점마다 어디인지 적는다. 사냥터의 점은 옆의 풀이로 안다
        const names = run!.place === 'town' ? PLACES.map((p) => el('span', { class: 'here-name', style: { left: `${(p.stand.x / width) * 100}%`, top: `${(p.stand.y / height) * 100}%` } }, p.name)) : [];
        return besideMap(el('figure', 'here', el('div', 'here-map', map.root, ...names), el('figcaption', '', placeOf(run!))), { w: width, h: height }, (room) => map.root.style.setProperty('--cell', `${dotIn(width, height, room)}px`), text);
      }
      const ring = run && RING_IDS.find((id) => ringAt(run, id).length > 0);
      const map = worldMap({
        open: run ? knownRegions(run) : REGION_IDS.slice(0, 1), done: (r) => run !== null && beaten(run, r), pick: t.pick,
        ...(ring && { ring: { id: ring, pick: () => t.pick(ringAt(run, ring)[0]!) } }),
      });
      map.mark(ringOf(t.reader.region) ?? landOf(t.reader.region));
      return besideMap(map.root, SHEET, map.fit, text);
    }
    case 'crowd': {
      const go = button([...b.mobs.map((m) => el('span', 'beast', portrait(m.id, m.known, SEAT.cell))), el('small', '', b.text)], () => t.go(b.to), 'crowd');
      go.dataset.sound = 'page';
      return go;
    }
    case 'link':
      return el('p', 'gear-sub', `${b.text} `, el('a', { attrs: { href: `${import.meta.env.BASE_URL}${b.href}`, target: '_blank', rel: 'noopener' } }, b.label));
  }
}
