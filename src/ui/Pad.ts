import type { Dir } from '../core/types';
import { el } from './dom';

const ARMS: Dir[] = ['up', 'left', 'right', 'down'];

/** 엄지로 누른 채 미끄러뜨려 방향을 바꾸는 방향판 */
export class Pad {
  readonly root = el('div', { class: 'pad', attrs: { role: 'group', 'aria-label': '방향판' } }, ...ARMS.map((d) => el('i', `arm arm-${d}`)));
  private dir: Dir | null = null;

  constructor(private readonly onHold: (dir: Dir | null) => void) {
    this.root.addEventListener('pointerdown', (e) => {
      this.root.setPointerCapture(e.pointerId);
      this.track(e);
    });
    this.root.addEventListener('pointermove', (e) => {
      if (this.root.hasPointerCapture(e.pointerId)) this.track(e);
    });
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) this.root.addEventListener(type, () => this.set(null));
    this.root.addEventListener('contextmenu', (e) => e.preventDefault());
  }

  /** 지금 누르고 있는 쪽 */
  get held(): Dir | null {
    return this.dir;
  }

  private track(e: PointerEvent): void {
    const r = this.root.getBoundingClientRect();
    const dx = e.clientX - (r.left + r.width / 2);
    const dy = e.clientY - (r.top + r.height / 2);
    if (Math.hypot(dx, dy) < r.width * 0.09) return;
    this.set(Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'right' : 'left') : dy > 0 ? 'down' : 'up');
  }

  private set(dir: Dir | null): void {
    if (dir === this.dir) return;
    this.dir = dir;
    if (dir) this.root.dataset.dir = dir;
    else delete this.root.dataset.dir;
    this.onHold(dir);
  }
}
