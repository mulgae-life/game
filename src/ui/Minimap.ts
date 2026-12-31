import { caveOf, folkOf, type Run } from '../core/run';
import { at, isFord } from '../core/field';
import { errandOf, gathering } from '../core/story';
import { talesAt, taleWith } from '../core/tales';
import type { Pt } from '../core/types';
import { HABITS } from '../data/craft';
import { PLACES } from '../data/town';
import { el } from './dom';

/** 지도에 찍는 점. 설명서의 풀이도 이 표를 읽는다 */
export const MARKS = {
  me: { name: '나', color: '#ffffff', size: 2 },
  goal: { name: '다음에 갈 곳', color: '#ffd040', size: 3, rim: '#181010' },
  mob: { name: '몹', color: '#c83c2c', size: 2 },
  lord: { name: '사냥터의 주인이나 왕', color: '#c83c2c', size: 4 },
  chest: { name: '상자', color: '#f0d870', size: 2 },
  note: { name: '쪽지', color: '#f8a8e0', size: 1 },
  shrine: { name: '서낭당', color: '#98d0b8', size: 2 },
  spot: { name: '옹달샘, 돌탑, 떠돌이 장수', color: '#98d0b8', size: 1 },
  mate: { name: '함께 갈 사람', color: '#60ccd8', size: 2 },
  place: { name: '마을에서 들르는 곳', color: '#c8a058', size: 2 },
  tale: { name: '곁 이야기', color: '#f8f0d0', size: 3, rim: '#a02c2c', cross: true },
} satisfies Record<string, Mark>;
export interface Mark {
  name: string;
  color: string;
  size: number;
  /** 다른 점과 가르려고 두르는 테 */
  rim?: string;
  /** 네모가 아니라 열십자로 찍는다 */
  cross?: true;
}

/** 한 칸을 점 하나로 줄인 지도 */
export class Minimap {
  readonly root = el('canvas', { class: 'minimap', attrs: { role: 'img', 'aria-label': '작은 지도' } });

  draw(run: Run): void {
    const f = run.field;
    if (this.root.width !== f.w || this.root.height !== f.h) {
      this.root.width = f.w;
      this.root.height = f.h;
      this.root.style.setProperty('--mw', String(f.w));
      this.root.style.setProperty('--mh', String(f.h));
    }
    const g = this.root.getContext('2d');
    if (!g) throw new Error('작은 지도를 그릴 수 없습니다');
    g.clearRect(0, 0, f.w, f.h);
    const town = run.place === 'town';
    for (let y = 0; y < f.h; y++) {
      for (let x = 0; x < f.w; x++) {
        const i = at(f, x, y);
        if (f.wall[i]) continue;
        // 마을의 집은 어둡게 칠한다. 사냥터에서는 나무 한 그루까지 찍혀 어수선하므로 땅으로 둔다
        g.fillStyle = isFord(f, x, y) ? '#b8c890b0' : f.water[i] ? '#4878a8c0' : town && f.block[i] ? '#50382888' : '#d8c09088';
        g.fillRect(x, y, 1, 1);
      }
    }
    const square = (x: number, y: number, color: string, size: number): void => {
      g.fillStyle = color;
      g.fillRect(x - Math.floor(size / 2), y - Math.floor(size / 2), size, size);
    };
    // 굴의 방은 작아서 넓은 지도에 맞춘 점이 옆 칸까지 덮는다
    const fine = caveOf(run) > 0;
    const dot = (p: Pt, { color, size, rim, cross }: Mark): void => {
      if (rim && !fine) square(p.x, p.y, rim, size + 2);
      square(p.x, p.y, color, fine ? 1 : size);
      if (!cross || !rim) return;
      const r = Math.floor(size / 2);
      for (const [dx, dy] of [[-r, -r], [r, -r], [-r, r], [r, r]] as const) square(p.x + dx, p.y + dy, rim, 1);
    };
    const above = (p: Pt): Pt => ({ x: p.x, y: p.y - 1 });
    for (const p of f.props) if (p.kind === 'shrine0') dot(p, MARKS.shrine);
    if (f.exit) dot(f.exit, MARKS.goal);
    if (town) {
      const errand = errandOf(run);
      for (const p of PLACES) dot(above(p.stand), MARKS.place);
      for (const p of PLACES) if (talesAt(run, p.id).length > 0) dot(above(p.stand), MARKS.tale);
      for (const f of folkOf(run)) if (f.kind !== 'npc' && taleWith(run, f.id)) dot(f, MARKS.tale);
      const p = PLACES.find((x) => x.id === errand?.at);
      if (p) dot(above(p.stand), MARKS.goal);
    }
    for (const c of f.chests) if (!c.open) dot(c, MARKS.chest);
    for (const s of f.spots) if (!s.used || s.kind === 'peddler') dot(s, s.kind === 'note' ? MARKS.note : s.kind === 'tale' ? MARKS.tale : MARKS.spot);
    const wish = gathering(run);
    for (const m of f.groups) dot(m, m.boss ? MARKS.lord : wish && m.mobs.includes(HABITS[wish].mob) ? MARKS.goal : MARKS.mob);
    if (f.mate) dot(f.mate, MARKS.mate);
    dot(run.pos, MARKS.me);
  }
}
