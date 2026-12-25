import type { Dir } from '../core/types';
import { el } from './dom';

interface Hooks {
  hold(dir: Dir | null): void;
  /** 끌지 않고 뗀 자리. area의 왼쪽 위에서 잰 CSS 픽셀 */
  tap(x: number, y: number): void;
  /** 지금 걸을 수 있는지. 전투나 대화 중에는 받지 않는다 */
  ready(): boolean;
}

/** 이만큼(px) 끌어야 스틱으로 본다. 그 전에 떼면 그 자리를 누른 것이다 */
const SLOP = 9;
/** 바탕 그림의 크기에 견준 값. 손잡이가 움직이는 반지름과, 방향이 정해지지 않는 가운데 */
const REACH = 0.32;
const DEAD = 0.1;
/** 대각선 언저리에서 방향이 떨리지 않게 다른 축이 이만큼 커져야 바꾼다 */
const STICKY = 1.3;

/**
 * 반투명하게 떠 있는 방향 스틱. 지도 어디든 누른 채 끌면 그 자리로 옮겨 온다.
 * 끌지 않고 떼면 지도를 누른 것으로 친다. 마우스는 받지 않는다.
 */
export class Stick {
  private readonly knob = el('i', 'stick-knob');
  readonly root = el('div', { class: 'stick', attrs: { 'aria-hidden': 'true' } }, el('i', 'stick-base'), this.knob);
  private finger: number | null = null;
  /** 스틱으로 쓰기 시작했는지. 아직이면 누르려는 것일 수도 있다 */
  private live = false;
  private origin = { x: 0, y: 0 };
  /** 쉬는 자리의 가운데와 바탕 그림의 크기 */
  private home = { x: 0, y: 0, size: 1 };
  private dir: Dir | null = null;

  constructor(
    private readonly area: HTMLElement,
    private readonly on: Hooks,
  ) {
    area.addEventListener('pointerdown', (e) => this.down(e));
    area.addEventListener('pointermove', (e) => this.move(e));
    area.addEventListener('pointerup', (e) => this.up(e, true));
    area.addEventListener('pointercancel', (e) => this.up(e, false));
    area.addEventListener('contextmenu', (e) => e.preventDefault());
  }

  /** 지금 밀고 있는 쪽 */
  get held(): Dir | null {
    return this.dir;
  }

  private down(e: PointerEvent): void {
    if (e.pointerType === 'mouse' || this.finger !== null || !this.on.ready()) return;
    this.finger = e.pointerId;
    this.area.setPointerCapture(e.pointerId);
    const r = this.root.getBoundingClientRect();
    this.home = { x: r.left + r.width / 2, y: r.top + r.height / 2, size: Math.max(1, r.width) };
    // 쉬고 있는 스틱을 바로 눌렀으면 끌지 않아도 그쪽으로 걷는다
    if (Math.hypot(e.clientX - this.home.x, e.clientY - this.home.y) <= this.home.size / 2) this.begin(this.home.x, this.home.y, e);
    else this.origin = { x: e.clientX, y: e.clientY };
  }

  private move(e: PointerEvent): void {
    if (e.pointerId !== this.finger) return;
    if (this.live) this.track(e);
    else if (Math.hypot(e.clientX - this.origin.x, e.clientY - this.origin.y) > SLOP) this.begin(this.origin.x, this.origin.y, e);
  }

  private up(e: PointerEvent, lifted: boolean): void {
    if (e.pointerId !== this.finger) return;
    this.finger = null;
    if (!this.live && lifted) {
      const box = this.area.getBoundingClientRect();
      this.on.tap(e.clientX - box.left, e.clientY - box.top);
    }
    this.live = false;
    this.root.classList.remove('on');
    this.root.style.translate = '';
    this.knob.style.translate = '';
    this.set(null);
  }

  private begin(x: number, y: number, e: PointerEvent): void {
    this.live = true;
    this.origin = { x, y };
    this.root.classList.add('on');
    this.track(e);
  }

  private track(e: PointerEvent): void {
    const reach = this.home.size * REACH;
    let dx = e.clientX - this.origin.x;
    let dy = e.clientY - this.origin.y;
    const far = Math.hypot(dx, dy);
    if (far > reach) {
      // 손가락이 멀리 가면 바탕이 따라온다. 되돌아설 때 먼 길을 되짚지 않는다
      this.origin.x += dx * (1 - reach / far);
      this.origin.y += dy * (1 - reach / far);
      dx *= reach / far;
      dy *= reach / far;
    }
    this.root.style.translate = `${this.origin.x - this.home.x}px ${this.origin.y - this.home.y}px`;
    this.knob.style.translate = `${dx}px ${dy}px`;
    this.set(far < this.home.size * DEAD ? null : this.lean(dx, dy));
  }

  private lean(dx: number, dy: number): Dir {
    const bias = this.dir === null ? 1 : this.dir === 'left' || this.dir === 'right' ? STICKY : 1 / STICKY;
    return Math.abs(dx) * bias > Math.abs(dy) ? (dx > 0 ? 'right' : 'left') : dy > 0 ? 'down' : 'up';
  }

  private set(dir: Dir | null): void {
    if (dir === this.dir) return;
    this.dir = dir;
    if (dir) this.root.dataset.dir = dir;
    else delete this.root.dataset.dir;
    this.on.hold(dir);
  }
}
