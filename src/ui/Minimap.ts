import type { Run } from '../core/run';
import { at } from '../core/field';
import { errandOf } from '../core/story';
import { PLACES } from '../data/town';
import { el } from './dom';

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
        g.fillStyle = f.water[i] ? '#4878a8c0' : town && f.block[i] ? '#50382888' : '#d8c09088';
        g.fillRect(x, y, 1, 1);
      }
    }
    const dot = (x: number, y: number, color: string, size = 1): void => {
      g.fillStyle = color;
      g.fillRect(x - Math.floor(size / 2), y - Math.floor(size / 2), size, size);
    };
    if (!town) dot(f.start.x, f.start.y - 1, '#98d0b8', 2);
    /** 지금 가야 할 곳. 검은 테를 둘러 다른 점과 가른다 */
    const beacon = (x: number, y: number): void => {
      dot(x, y, '#181010', 5);
      dot(x, y, '#ffd040', 3);
    };
    if (f.exit) beacon(f.exit.x, f.exit.y);
    if (town) {
      const errand = errandOf(run);
      for (const p of PLACES) dot(p.stand.x, p.stand.y - 1, '#c8a058', 2);
      const p = PLACES.find((x) => x.id === errand?.at);
      if (p) beacon(p.stand.x, p.stand.y - 1);
    }
    for (const c of f.chests) if (!c.open) dot(c.x, c.y, '#f0d870', 2);
    for (const s of f.spots) if (!s.used || s.kind === 'peddler') dot(s.x, s.y, s.kind === 'note' ? '#ffffff' : '#98d0b8', 1);
    for (const m of f.groups) dot(m.x, m.y, '#c83c2c', m.boss ? 4 : 2);
    if (f.mate) dot(f.mate.x, f.mate.y, '#60ccd8', 2);
    dot(run.pos.x, run.pos.y, '#ffffff', 2);
  }
}
