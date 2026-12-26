import { assetUrl, ATLAS } from '../assets';
import { el } from './dom';

/** 그림의 크기 */
const W = 640;
const H = 440;
const [LOGO_W, LOGO_H] = ATLAS.logo;
/** 달의 위쪽 끝과 왼쪽 끝. 로고가 넘어가면 달을 가린다 */
const MOON = { top: 170, left: 244 };
/** 네 사람이 앉은 자리의 아래쪽 끝. 단추가 이 위로 올라오면 그림을 들어 올린다 */
const SEAT = 376;
/** 글씨 아래의 한 줄이 차지하는 높이와, 구석에 둘 때 화면 가장자리에서 떼는 폭(px) */
const NOTE = 34;
const EDGE = 20;
/** 멀리서 가까이. 뒤의 수는 손을 따라 움직이는 정도다 */
const LAYERS = [['title_sky', 0], ['title_far', 0.3], ['title_mid', 0.6], ['title_near', 1]] as const;
const SWAY = 7;

export interface TitleLayout {
  /** 도트 하나의 기기 픽셀 수와 화면에 보이는 도트 수 */
  k: number;
  w: number;
  h: number;
  /** 그림을 들어 올린 도트 수 */
  lift: number;
  logo: { x: number; y: number; w: number; h: number; corner: boolean };
  /** 글씨 아래의 글이 쓰는 폭(px). 구석에 두면 달에 닿기 전까지다 */
  room: number;
}

/** 그림 전체가 되도록 보이면서 도트가 뭉개지지 않는 크기를 고른다. 모자라는 가장자리는 뒤집어 잇는다. foot는 아래쪽에서 단추가 덮는 높이(px) */
export function layoutTitle(cw: number, ch: number, dpr: number, foot: number): TitleLayout {
  const dw = Math.max(1, cw * dpr);
  const dh = Math.max(1, ch * dpr);
  let k = 1;
  while (dw / k > W * 1.25 || dh / k > H * 1.06) k += 1;
  const w = Math.ceil(dw / k);
  const h = Math.ceil(dh / k);
  const lift = Math.max(0, Math.ceil((foot * dpr) / k) - (H - SEAT));
  const gap = ((MOON.top - (H - h) - lift) * k) / dpr;
  const size = (m: number): { w: number; h: number } => ({ w: (LOGO_W * m) / dpr, h: (LOGO_H * m) / dpr });
  const beside = ((Math.round((w - W) / 2) + MOON.left) * k) / dpr;
  /** 이 조건에 맞는 가장 큰 배율. 없으면 0 */
  const most = (fits: (m: number) => boolean): number => {
    let m = Math.max(1, Math.min(k, Math.floor((dw * 0.92) / LOGO_W)));
    while (m > 0 && !((m === 1 || size(m).h <= ch * 0.3) && fits(m))) m -= 1;
    return m;
  };
  // 달의 위쪽 가운데와 왼쪽 가운데 글씨가 더 크게 들어가는 쪽에 둔다
  const above = most((m) => size(m).h + NOTE <= gap);
  const aside = Math.max(1, most((m) => size(m).w + EDGE <= beside));
  const s = size(Math.max(above, aside));
  if (above < aside) return { k, w, h, lift, logo: { ...s, x: EDGE, y: 16, corner: true }, room: Math.max(s.w, beside - EDGE) };
  return { k, w, h, lift, logo: { ...s, x: (cw - s.w) / 2, y: Math.max(14, (gap - s.h) * 0.44), corner: false }, room: cw };
}

interface Star {
  x: number;
  y: number;
  t: number;
  slow: number;
}
interface Fly {
  x: number;
  y: number;
  a: number;
  b: number;
  c: number;
}

const LAMPS: [x: number, y: number, r: number, color: string][] = [
  [344, 265, 13, '232,120,72'], [367, 279, 13, '240,216,112'], [410, 273, 13, '120,208,128'], [435, 293, 13, '232,120,72'], [292, 303, 17, '240,160,72'], [190, 230, 22, '120,216,232'],
];

/** 첫 화면의 밤 풍경. 별이 깜박이고 등불이 흔들리고 반딧불이 난다 */
export class TitleArt {
  readonly root = el('canvas', { class: 'title-art', attrs: { 'aria-hidden': 'true' } });
  private readonly g: CanvasRenderingContext2D;
  private readonly images = LAYERS.map(([name]) => {
    const img = new Image();
    img.src = assetUrl(`${name}.png`);
    return img;
  });
  private lay: TitleLayout | null = null;
  private frame = 0;
  private gone = false;
  private last = 0;
  private clock = 0;
  private pull = { x: 0, to: 0 };
  private shot: { x: number; y: number; t: number } | null = null;
  private nextShot = 4;
  private readonly stars: Star[] = Array.from({ length: 46 }, () => ({ x: Math.floor(Math.random() * W), y: Math.floor(Math.random() * 190), t: Math.random() * 9, slow: 2 + Math.random() * 5 }));
  private readonly flies: Fly[] = Array.from({ length: 15 }, () => ({ x: 120 + Math.random() * 400, y: 322 + Math.random() * 70, a: Math.random() * 6.3, b: 0.3 + Math.random() * 0.6, c: Math.random() * 5 }));
  private readonly onMove = (e: PointerEvent): void => {
    if (e.pointerType === 'mouse') this.pull.to = (e.clientX / Math.max(1, window.innerWidth) - 0.5) * -2;
  };

  constructor(private readonly calm: boolean) {
    const g = this.root.getContext('2d');
    if (!g) throw new Error('첫 화면을 그릴 수 없습니다');
    this.g = g;
  }

  /** 상자 크기에 맞춘다. 로고를 놓을 자리를 돌려준다 */
  fit(cw: number, ch: number, foot = 0): TitleLayout {
    const dpr = window.devicePixelRatio || 1;
    this.lay = layoutTitle(cw, ch, dpr, foot);
    this.root.width = this.lay.w;
    this.root.height = this.lay.h;
    this.root.style.width = `${(this.lay.w * this.lay.k) / dpr}px`;
    this.root.style.height = `${(this.lay.h * this.lay.k) / dpr}px`;
    if (this.last > 0) this.draw();
    return this.lay;
  }

  start(): void {
    window.addEventListener('pointermove', this.onMove);
    const loop = (now: number): void => {
      this.frame = requestAnimationFrame(loop);
      // 도트 그림이라 초당 스무 번이면 넉넉하다
      if (now - this.last < 50) return;
      this.clock += this.last > 0 ? Math.min(0.2, (now - this.last) / 1000) : 0;
      this.last = now;
      this.draw();
    };
    // 되도록 네 겹을 함께 띄우되, 오지 않는 그림 때문에 비워 두지는 않는다
    const seen = Promise.all(this.images.map((i) => i.decode().catch((e: unknown) => console.warn(`첫 화면 그림을 받지 못했습니다: ${i.src}`, e))));
    void Promise.race([seen, new Promise((ok) => setTimeout(ok, 2500))]).then(() => {
      if (!this.gone) this.frame = requestAnimationFrame(loop);
    });
  }

  stop(): void {
    this.gone = true;
    cancelAnimationFrame(this.frame);
    window.removeEventListener('pointermove', this.onMove);
  }

  private draw(): void {
    const { g, lay } = this;
    if (!lay) return;
    const t = this.clock;
    // 손을 대지 않아도 아주 천천히 흔들린다
    this.pull.x += (this.pull.to + (this.calm ? 0 : Math.sin(t * 0.21) * 0.45) - this.pull.x) * 0.08;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.imageSmoothingEnabled = false;
    // 세로로 긴 화면에서는 네 사람과 나무가 가운데에 오게 한다
    const ox = Math.round((lay.w - W) / 2);
    const oy = lay.h - H - lay.lift;
    const dx = LAYERS.map(([, share]) => (this.calm ? 0 : Math.round(this.pull.x * SWAY * share)));
    this.layer(0, ox + dx[0]!, oy);
    this.sky(ox, oy, t);
    this.layer(1, ox + dx[1]!, oy);
    this.layer(2, ox + dx[2]!, oy);
    this.layer(3, ox + dx[3]!, oy);
    this.lamps(ox, oy, dx, t);
    this.fireflies(ox + dx[3]!, oy, t);
  }

  /** 한 겹을 그리고, 모자라는 양옆과 위는 뒤집어 잇는다 */
  private layer(i: number, x: number, y: number): void {
    const img = this.images[i]!;
    const { g, lay } = this;
    // 아직 오지 않았거나 받지 못한 겹은 건너뛴다
    if (!img.complete || img.naturalWidth === 0) return;
    g.drawImage(img, x, y);
    const flip = (sx: number, sy: number, tx: number, ty: number): void => {
      g.save();
      g.translate(tx, ty);
      g.scale(sx, sy);
      g.drawImage(img, 0, 0);
      g.restore();
    };
    if (x > 0) flip(-1, 1, x, y);
    if (x + W < lay!.w) flip(-1, 1, x + W * 2, y);
    // 맨 뒤의 하늘은 위로, 맨 앞의 풀밭은 아래로 잇는다
    const edge = y > 0 && i === 0 ? y : y + H < lay!.h && i === LAYERS.length - 1 ? y + H * 2 : null;
    if (edge === null) return;
    flip(1, -1, x, edge);
    if (x > 0) flip(-1, -1, x, edge);
    if (x + W < lay!.w) flip(-1, -1, x + W * 2, edge);
  }

  private sky(ox: number, oy: number, t: number): void {
    const { g } = this;
    for (const s of this.stars) {
      // 달 둘레의 별은 달무리에 묻힌다
      if (Math.hypot(s.x - 276, s.y - 212) < 74) continue;
      const beat = this.calm ? 0.5 : Math.sin((t + s.t) * s.slow);
      if (beat < 0.1) continue;
      g.fillStyle = beat > 0.75 ? '#f0e8d8' : '#90b4e8';
      g.fillRect(ox + s.x, oy + s.y, 1, 1);
      if (beat > 0.94) {
        g.fillStyle = '#5878c8';
        g.fillRect(ox + s.x - 1, oy + s.y, 3, 1);
        g.fillRect(ox + s.x, oy + s.y - 1, 1, 3);
        g.fillStyle = '#f0e8d8';
        g.fillRect(ox + s.x, oy + s.y, 1, 1);
      }
    }
    if (this.calm) return;
    if (!this.shot && t > this.nextShot) this.shot = { x: 60 + Math.random() * 460, y: 20 + Math.random() * 70, t };
    if (!this.shot) return;
    const age = (t - this.shot.t) / 0.7;
    if (age > 1) {
      this.shot = null;
      this.nextShot = t + 7 + Math.random() * 11;
      return;
    }
    for (let i = 0; i < 16; i++) {
      const at = age * 90 - i * 2;
      if (at < 0) continue;
      g.fillStyle = i < 3 ? '#f0e8d8' : i < 8 ? '#90b4e8' : '#38549c';
      g.fillRect(Math.round(ox + this.shot.x - at), Math.round(oy + this.shot.y + at * 0.45), 1, 1);
    }
  }

  private lamps(ox: number, oy: number, dx: number[], t: number): void {
    const { g } = this;
    g.globalCompositeOperation = 'lighter';
    LAMPS.forEach(([x, y, r, color], i) => {
      const sway = i === 5 ? dx[1]! : dx[3]!;
      const beat = this.calm ? 0.8 : 0.72 + 0.16 * Math.sin(t * (2.1 + i * 0.7) + i) + 0.12 * Math.sin(t * (7.3 + i));
      // 둥글게 번지는 빛을 네 단으로 끊어 도트답게 한다
      for (let s = 4; s >= 1; s--) {
        g.fillStyle = `rgba(${color},${(0.07 * beat).toFixed(3)})`;
        disc(g, ox + x + sway, oy + y, Math.round((r * s) / 4));
      }
    });
    g.globalCompositeOperation = 'source-over';
  }

  private fireflies(ox: number, oy: number, t: number): void {
    const { g } = this;
    for (const f of this.flies) {
      const beat = Math.sin(t * 1.7 + f.c * 3);
      if (beat < 0) continue;
      const x = Math.round(ox + f.x + Math.sin(t * f.b + f.a) * 16);
      const y = Math.round(oy + f.y + Math.cos(t * f.b * 1.4 + f.a) * 9);
      g.fillStyle = beat > 0.6 ? '#e8f098' : '#8ca850';
      g.fillRect(x, y, 1, 1);
      if (beat > 0.8) {
        g.fillStyle = 'rgba(200,216,88,0.25)';
        g.fillRect(x - 1, y - 1, 3, 3);
      }
    }
  }
}

function disc(g: CanvasRenderingContext2D, x: number, y: number, r: number): void {
  for (let i = -r; i <= r; i++) {
    const half = Math.round(Math.sqrt(r * r - i * i));
    g.fillRect(x - half, y + i, half * 2 + 1, 1);
  }
}
