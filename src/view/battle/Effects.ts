import Phaser from 'phaser';
import { ATLAS } from '../../assets';
import { stack } from '../../fonts';
import type { Plate } from '../../scale';
import { thump } from '../thump';
import { GROUNDED } from './acts';

const FONT = stack('Galmuri11');

/** 떠오르는 글자의 크기. 1은 큰 기술과 치명타, 2는 합격기와 주인의 마지막 */
export type Size = 0 | 1 | 2;
/** 글꼴 크기, 테두리 굵기, 실제로 칠해지는 높이, 떠오르는 거리, 처음 튀어나올 때의 배율 */
const SIZES = [
  { px: 12, stroke: 3, tall: 14, rise: 16, burst: 1 },
  { px: 24, stroke: 5, tall: 27, rise: 22, burst: 1.5 },
  { px: 36, stroke: 6, tall: 40, rise: 28, burst: 1.3 },
] as const;

/** 화면이 흔들려도 덮은 어둠의 끝이 드러나지 않게, 화면 밖으로 더 덮는 너비(도트) */
export const SWAY = 24;
/** 아무리 빨리 돌려도 느껴져야 하는 길이(ms) */
const LEAST = { freeze: 30, shake: 140, flash: 90, hold: 330, fade: 200 };

/** 비켜 뜬 말풍선도 말하는 사람의 머리 위에 이만큼은 걸친다(도트) */
const TAIL = 8;

export type Rgb = [number, number, number];
interface Anchor {
  home: { x: number; y: number };
  tall: number;
}

/** 전투 화면의 효과. 그림, 떠오르는 글자, 흔들림과 번쩍임, 맞는 순간의 멈춤, 큰 기술 앞의 어둠 */
export class Effects {
  /** 전투 배속 */
  speed = 1;
  /** 화면을 두드려 넘기는 동안 */
  rush = false;
  calm = false;
  /** 화면이 흔들릴 때 휴대폰도 떤다 */
  buzz = false;
  /** 머리 위에 떠 있는 숫자들이 차지한 자리와 그것을 거두는 일. 다음 숫자는 빈 자리에 띄운다 */
  private readonly floats = new Map<Phaser.Geom.Rectangle, () => void>();
  /** 떠 있는 말풍선의 자리와 그것을 치우는 일 */
  private readonly bubbles = new Map<Phaser.Geom.Rectangle, () => void>();
  private veil: Phaser.GameObjects.Rectangle | null = null;
  /** 빛이 사라진 동안 늘 덮고 있는 어둠의 짙기 */
  private gloom = 0;
  /** 아직 풀리지 않은 멈춤의 수. 타이머와 time.now는 시계가 달라 때를 견주면 영영 풀리지 않기도 한다 */
  private stills = 0;

  constructor(
    private readonly scene: Phaser.Scene,
    /** 왼쪽 끝이 x인 글자가 올라갈 수 있는 가장 높은 자리 */
    private readonly ceiling: (x: number) => number,
    /** 말풍선이 그 밑에 숨으면 안 되는 위쪽의 판들. 자리는 캔버스의 도트로 잰다 */
    private readonly signs: () => readonly Plate[],
  ) {}

  get rate(): number {
    return this.speed * (this.rush ? 2.6 : 1);
  }

  ms(base: number): number {
    return base / this.rate;
  }

  wait(ms: number): Promise<void> {
    return new Promise((ok) => this.scene.time.delayedCall(this.ms(ms), ok));
  }

  /** 장면을 새로 열 때 */
  reset(): void {
    this.resume();
    this.scene.cameras.main.resetFX();
    this.floats.clear();
    this.bubbles.clear();
    this.veil = null;
    this.gloom = 0;
  }

  // ───────── 화면 ─────────

  shake(ms: number, strength: number): void {
    if (this.calm) return;
    this.scene.cameras.main.shake(Math.max(Math.min(ms, LEAST.shake), this.ms(ms)), strength, true);
    if (this.buzz) thump(strength);
  }

  /** strength는 처음의 짙기. 맞는 순간에는 그림이 비쳐 보이게 옅게 건다 */
  flash(ms: number, [r, g, b]: Rgb = [240, 232, 216], strength = 1): void {
    if (this.calm) return;
    const camera = this.scene.cameras.main;
    camera.flashEffect.alpha = strength;
    camera.flash(Math.max(Math.min(ms, LEAST.flash), this.ms(ms)), r, g, b, true);
  }

  /** 멈춤이 실제로 이어지는 길이 */
  still(ms: number): number {
    return ms === 0 ? 0 : Math.max(LEAST.freeze, this.ms(ms));
  }

  /** 맞는 순간 그림을 잠깐 붙든다. 흔들림은 그대로 간다 */
  freeze(ms: number): Promise<void> {
    const { time, tweens, anims } = this.scene;
    const real = this.still(ms);
    if (real === 0) return Promise.resolve();
    this.stills += 1;
    tweens.timeScale = 0;
    anims.globalTimeScale = 0;
    return new Promise((ok) => {
      time.delayedCall(real, () => {
        this.stills -= 1;
        if (this.stills <= 0) this.resume();
        ok();
      });
    });
  }

  /** 그림의 빠르기는 다른 화면과 함께 쓰므로 전투 화면이 멎을 때도 풀어 준다 */
  resume(): void {
    this.scene.tweens.timeScale = 1;
    this.scene.anims.globalTimeScale = 1;
    this.stills = 0;
  }

  /** 큰 기술을 쓰는 동안 배경을 어둡게 해서 쓰는 사람에게 눈이 가게 한다 */
  dusk(on: boolean, ms: number): void {
    if (!on && !this.veil) return;
    this.veil ??= this.scene.add.rectangle(0, 0, 1, 1, 0x08060c).setOrigin(0).setDepth(0.5).setAlpha(0);
    this.fit();
    this.scene.tweens.killTweensOf(this.veil);
    this.scene.tweens.add({ targets: this.veil, alpha: Math.max(on ? 0.45 : 0, this.gloom), duration: this.ms(ms) });
  }

  /** 빛이 사라진 싸움터. 큰 기술이 끝나도 다시 밝아지지 않는다 */
  night(on: boolean): void {
    this.gloom = on ? 0.72 : 0;
    this.dusk(on, 260);
  }

  /** 화면 크기가 바뀌면 어둠도 맞춘다 */
  fit(): void {
    this.veil?.setPosition(-SWAY, -SWAY).setSize(this.scene.scale.width + SWAY * 2, this.scene.scale.height + SWAY * 2);
  }

  // ───────── 그림과 글자 ─────────

  strip(name: string, x: number, y: number, o: { flip?: boolean; upend?: boolean; depth?: number; scale?: number; tint?: number } = {}): Promise<void> {
    const at = ATLAS.fx[name];
    if (!at) throw new Error(`효과가 없습니다: ${name}`);
    return new Promise((ok) => {
      const s = this.scene.add.sprite(Math.round(x), Math.round(y), at.sheet, `${name}:0`).setOrigin(0.5, name in GROUNDED ? 1 : 0.5).setDepth(o.depth ?? 9100).setFlip(o.flip ?? false, o.upend ?? false).setScale(o.scale ?? 1);
      if (o.tint !== undefined) s.setTint(o.tint);
      s.play(`fx:${name}`);
      s.anims.timeScale = this.rate;
      s.once(Phaser.Animations.Events.ANIMATION_COMPLETE, () => {
        s.destroy();
        ok();
      });
    });
  }

  /** 머리 위로 떠오르는 글자 */
  pop(v: Anchor, text: string, color: string, size: Size = 0, dy = 0): void {
    const { px, stroke, tall, rise, burst } = SIZES[size];
    const { width, height } = this.scene.scale;
    const t = this.scene.add
      .text(v.home.x + Phaser.Math.Between(-5, 5), 0, text, { fontFamily: FONT, fontSize: `${px}px`, color, stroke: '#181010', strokeThickness: stroke })
      .setOrigin(0.5, 1)
      .setDepth(9600 + size);
    // 긴 이름은 좁은 화면을 넘지 않을 만큼만 키운다
    const most = (width - 2) / t.width;
    const [big, rest] = [Math.min(burst, most), Math.min(1, most)];
    const half = (t.width * rest) / 2;
    const reach = (t.width * big) / 2 + 1;
    t.x = Phaser.Math.Clamp(t.x, reach, width - reach);
    // 장소 이름과 같은 줄 가운데에 기술 이름 띠가 뜨므로 어디서든 그 줄 아래에 멈춘다
    const roof = this.ceiling(0) + tall + 4;
    const free = (y: number): boolean => ![...this.floats.keys()].some((f) => t.x + half > f.left && t.x - half < f.right && y > f.top && y - tall < f.bottom);
    // 보통은 위로 쌓고, 위쪽이 막혀 있으면 막힌 곳부터 화면 아래 끝까지 쌓는다. 큰 주인은 몸 위에 겹쳐 띄운다
    const want = v.home.y - Math.min(v.tall, 84) + 6 + dy - rise;
    let end = want;
    while (end >= roof && !free(end)) end -= 2;
    if (end < roof) for (end = Math.max(want, roof); !free(end) && end < height - 2; ) end += 2;
    t.y = end + rise;
    const place = new Phaser.Geom.Rectangle(t.x - half, end - tall, half * 2, tall);
    const { tweens } = this.scene;
    this.floats.set(place, () => {
      this.floats.delete(place);
      tweens.killTweensOf(t);
      tweens.add({ targets: t, alpha: 0, duration: this.ms(90), onComplete: () => t.destroy() });
    });
    t.setScale(big);
    if (big > rest) tweens.add({ targets: t, scale: rest, duration: this.ms(90), ease: 'Back.easeOut' });
    tweens.add({ targets: t, y: end, duration: this.ms(420), ease: 'Cubic.easeOut' });
    tweens.add({
      targets: t, alpha: 0, delay: Math.max(LEAST.hold, this.ms(560 + size * 140)), duration: Math.max(LEAST.fade, this.ms(240)),
      onComplete: () => {
        this.floats.delete(place);
        t.destroy();
      },
    });
  }

  /** 이 사람 위에 떠 있던 글자를 거둔다. 뒤이어 띄울 말이 쌓인 숫자에 밀려 발밑으로 내려가지 않게 한다 */
  sweep(v: Anchor): void {
    for (const [f, drop] of this.floats) if (Math.abs(f.centerX - v.home.x) < f.width / 2) drop();
  }

  /** 말풍선의 자리. 위쪽 판에 눌려 내려가면 얼굴을 덮으므로, 판을 비켜 가장 높이 뜰 수 있는 곳을 고른다. 말하는 사람 위는 벗어나지 않는다 */
  private bubbleSpot(v: Anchor, w: number, h: number): { x: number; y: number } {
    const inside = (x: number): number => Phaser.Math.Clamp(Math.round(x), 2, this.scene.scale.width - w - 2);
    const signs = this.signs();
    const mid = inside(v.home.x - w / 2);
    const spots = [mid, ...signs.flatMap((p) => [inside(p.left - w - 2), inside(p.right + 2)])].filter((x) => x === mid || Math.abs(x + w / 2 - v.home.x) < w / 2 - TAIL).map((x) => {
      const under = signs.filter((p) => p.right > x && p.left < x + w).map((p) => p.bottom + 2);
      return { x, y: Math.round(Math.max(2, v.home.y - v.tall - h - 8, ...under)) };
    });
    return spots.reduce((a, s) => (s.y < a.y || (s.y === a.y && Math.abs(s.x - mid) < Math.abs(a.x - mid)) ? s : a));
  }

  bubble(v: Anchor, text: string): void {
    const { scene } = this;
    const t = scene.add.text(0, 0, text, { fontFamily: FONT, fontSize: '12px', color: '#f0e8d8', wordWrap: { width: 132, useAdvancedWrap: true } }).setDepth(9701);
    const w = t.width + 10;
    const h = t.height + 6;
    const { x, y } = this.bubbleSpot(v, w, h);
    const box = new Phaser.Geom.Rectangle(x, y, w, h);
    // 새 말이 덮는 옛 말은 치운다
    for (const [old, drop] of this.bubbles) if (Phaser.Geom.Intersects.RectangleToRectangle(old, box)) drop();
    const g = scene.add.graphics().setDepth(9700);
    g.fillStyle(0x181010, 0.82).fillRoundedRect(x, y, w, h, 4);
    g.lineStyle(1, 0xf0e8d8).strokeRoundedRect(x + 0.5, y + 0.5, w - 1, h - 1, 4);
    t.setPosition(x + 5, y + 3);
    const drop = (): void => {
      if (!this.bubbles.delete(box)) return;
      t.destroy();
      g.destroy();
    };
    this.bubbles.set(box, drop);
    scene.time.delayedCall(this.ms(1500), drop);
  }
}
