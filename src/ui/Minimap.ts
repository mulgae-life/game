import type { Run } from '../core/run';
import { at } from '../core/field';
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
    g.fillStyle = '#d8c09088';
    for (let y = 0; y < f.h; y++) for (let x = 0; x < f.w; x++) if (!f.wall[at(f, x, y)]) g.fillRect(x, y, 1, 1);
    const dot = (x: number, y: number, color: string, size = 1): void => {
      g.fillStyle = color;
      g.fillRect(x - Math.floor(size / 2), y - Math.floor(size / 2), size, size);
    };
    dot(f.start.x, f.start.y - 1, '#98d0b8', 2);
    if (f.exit) dot(f.exit.x, f.exit.y, '#181010', 3);
    for (const c of f.chests) if (!c.open) dot(c.x, c.y, '#f0d870', 2);
    for (const m of f.groups) dot(m.x, m.y, '#c83c2c', m.boss ? 4 : 2);
    if (f.mate) dot(f.mate.x, f.mate.y, '#60ccd8', 2);
    dot(run.pos.x, run.pos.y, '#ffffff', 2);
  }
}
