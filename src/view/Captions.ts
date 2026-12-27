import Phaser from 'phaser';

/** 캔버스의 왼쪽 위에서 잰 네모(CSS 픽셀) */
export interface Box {
  left: number;
  right: number;
  top: number;
  bottom: number;
}

/** 지도의 한 자리에 붙은 글자 */
export interface Caption {
  /** 아래쪽 가운데가 놓일 자리(지도의 도트) */
  put(x: number, y: number): void;
  show(on: boolean): void;
  /** 글자의 높이(지도의 도트) */
  readonly tall: number;
  destroy(): void;
}

export interface NameStyle {
  shy?: boolean;
  plate?: boolean;
}

/** 말풍선과 화면 가장자리 사이(px) */
const EDGE = 6;

/** 한 번에 한 가지만 고친다. 그대로면 화면을 다시 그리지 않는다 */
function slide(el: HTMLElement, x: number, y: number): void {
  const to = `${x}px ${y}px`;
  if (el.style.translate !== to) el.style.translate = to;
}

class Note implements Caption {
  x = 0;
  y = 0;
  /** 아직 재지 못했으면 null */
  size: { w: number; h: number } | null = null;
  private ducked = false;

  constructor(
    readonly el: HTMLElement,
    /** 말풍선이면 화면 밖으로 나가지 않게 옆으로 민다 */
    readonly bubble: boolean,
    /** 다른 것에 걸리면 숨는 이름인지 */
    readonly shy: boolean,
    private readonly owner: { zoom: number; drop(n: Note): void },
  ) {}

  get tall(): number {
    return (this.size?.h ?? this.el.offsetHeight) / this.owner.zoom;
  }

  put(x: number, y: number): void {
    this.x = x;
    this.y = y;
  }

  show(on: boolean): void {
    this.el.hidden = !on;
  }

  duck(on: boolean): void {
    if (on === this.ducked) return;
    this.ducked = on;
    this.el.classList.toggle('ducked', on);
  }

  destroy(): void {
    this.owner.drop(this);
  }
}

/**
 * 캔버스 위에 겹친 글자층. 지도의 이름과 말을 창과 같은 글꼴로 쓴다.
 * 캔버스의 글자는 지도의 도트보다 작아질 수 없어서, 큰 화면에서는 창의 글자보다 몇 배나 커진다.
 */
export class Captions {
  private readonly root = document.createElement('div');
  private readonly notes = new Map<Element, Note>();
  /** 글자 크기가 바뀌거나 글꼴이 늦게 와도 다시 잰다 */
  private readonly sizes = new ResizeObserver((list) => {
    for (const { target, borderBoxSize } of list) {
      const n = this.notes.get(target);
      if (n && borderBoxSize[0]) n.size = { w: borderBoxSize[0].inlineSize, h: borderBoxSize[0].blockSize };
    }
    this.follow();
  });

  /** 이름이 가리지 말아야 할 자리. 떠 있는 판에 비치거나 일행의 얼굴을 가로지르는 이름은 잠시 숨긴다 */
  avoid: () => Box[] = () => [];

  constructor(private readonly scene: Phaser.Scene) {
    this.root.className = 'captions';
    this.root.setAttribute('aria-hidden', 'true');
    scene.game.canvas.after(this.root);
    const { SLEEP, WAKE, RENDER } = Phaser.Scenes.Events;
    scene.events.on(RENDER, () => this.follow()).on(SLEEP, () => this.hide()).on(WAKE, () => (this.root.hidden = false));
  }

  get zoom(): number {
    return this.scene.scale.zoom;
  }

  /** 다시 깨어날 때까지 모두 감춘다 */
  hide(): void {
    this.root.hidden = true;
  }

  /** shy가 아니면 무엇에 걸려도 숨지 않는다. plate는 뒤에 까는 짙은 판이다. 소품이 빽빽한 자리에서도 읽힌다 */
  name(text: string, color: string, { shy = true, plate = false }: NameStyle = {}): Caption {
    const n = this.add(text, false, shy);
    n.el.style.color = color;
    n.el.classList.toggle('plated', plate);
    return n;
  }

  /** 말풍선 */
  say(text: string): Caption {
    return this.add(text, true, false);
  }

  /** 다른 지도로 넘어갈 때 남은 글자를 모두 걷는다 */
  clear(): void {
    for (const n of [...this.notes.values()]) this.drop(n);
  }

  drop(n: Note): void {
    this.sizes.unobserve(n.el);
    this.notes.delete(n.el);
    n.el.remove();
  }

  /** 지도의 도트로 적은 네모가 지금 화면의 어디인지 */
  box(x: number, y: number, w: number, h: number): Box {
    const { tx, ty } = this.scene.cameras.main.matrixCombined;
    const { zoom } = this;
    return { left: (x + tx) * zoom, right: (x + w + tx) * zoom, top: (y + ty) * zoom, bottom: (y + h + ty) * zoom };
  }

  private add(text: string, bubble: boolean, shy: boolean): Note {
    const el = document.createElement('div');
    el.className = bubble ? 'say' : 'name';
    // 말풍선은 꼬리까지 한 칸이라 글 상자를 따로 둔다
    el.append(Object.assign(document.createElement('span'), { textContent: text }));
    const n = new Note(el, bubble, shy, this);
    this.notes.set(el, n);
    this.root.append(el);
    this.sizes.observe(el);
    return n;
  }

  /** 카메라를 따라 옮긴다. 캔버스와 똑같이 지도의 도트에 맞춰 움직여야 이름이 사람 위에서 떨리지 않는다 */
  private follow(): void {
    const { zoom } = this;
    const { matrixCombined, fadeEffect: fade, flashEffect: flash, width } = this.scene.cameras.main;
    // 흔들림까지 들어 있다
    const { tx, ty } = matrixCombined;
    const [left, top] = [Math.round(tx), Math.round(ty)];
    slide(this.root, left * zoom, top * zoom);
    const dark = fade.isRunning || fade.isComplete ? (fade.direction ? fade.progress : 1 - fade.progress) : 0;
    const clear = String(Math.round((1 - Math.max(dark, flash.isRunning ? flash.alpha : 0)) * 20) / 20);
    if (this.root.style.opacity !== clear) this.root.style.opacity = clear;
    const px = 1 / (window.devicePixelRatio || 1);
    const snap = (v: number): number => Math.round(v / px) * px;
    const kept = this.avoid();
    // 숨지 않는 이름도 자리를 차지한다. 거기에 걸리는 이름이 숨는다
    for (const { el, bubble, shy, x, y, size } of this.notes.values()) {
      if (shy || bubble || !size || el.hidden) continue;
      const [mid, foot] = [Math.round(x + tx) * zoom, Math.round(y + ty) * zoom];
      kept.push({ left: mid - size.w / 2, right: mid + size.w / 2, top: foot - size.h, bottom: foot });
    }
    for (const n of this.notes.values()) {
      const { el, bubble, x, y, size } = n;
      if (!size) continue;
      const mid = (Math.round(x + tx) - left) * zoom;
      let from = mid - size.w / 2;
      if (bubble) {
        from = Phaser.Math.Clamp(from, EDGE - left * zoom, Math.max(EDGE, width * zoom - EDGE - size.w) - left * zoom);
        const tip = `${snap(mid - from)}px`;
        if (el.style.getPropertyValue('--tip') !== tip) el.style.setProperty('--tip', tip);
      }
      const high = (Math.round(y + ty) - top) * zoom - size.h;
      slide(el, snap(from), snap(high));
      if (!n.shy) continue;
      const [l, t] = [from + left * zoom, high + top * zoom];
      n.duck(kept.some((b) => l < b.right && l + size.w > b.left && t < b.bottom && t + size.h > b.top));
    }
  }
}
