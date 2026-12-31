import Phaser from 'phaser';
import { ATLAS } from '../assets';
import type { Caption, Captions, NameStyle } from './Captions';

export interface Look {
  sheet: string;
  frame: number;
  /** 여러 그림을 모은 장에서 오려 쓰는 한 칸짜리 그림의 이름. 있으면 frame 대신 쓰고 자세를 바꾸지 않는다 */
  piece?: string;
  /** 바닥선의 자리. 그림 칸에 견준 비율 */
  ox?: number;
  oy: number;
  /** 그림자의 폭. 0이면 그리지 않는다 */
  shadow?: number;
  /** 선 자세에서 숨 쉬는 자세와 말하는 자세까지의 칸 차이. 없으면 그 자세의 그림이 없다 */
  breath?: number;
  talk?: number;
  /** 걸을 때 번갈아 쓰는 두 칸까지의 차이 */
  stride?: readonly [number, number];
}

/** 사람이 서는 지도. 이름은 그림 위에 겹친 글자층에 쓴다 */
export interface Ground extends Phaser.Scene {
  readonly captions: Captions;
}

/** 발치에 단 이름표가 바닥선 아래로 내려오는 높이(도트) */
const SOLE = 4;

/** 지도 위에 서 있는 것 하나. 그림과 그림자, 이름표를 함께 옮긴다 */
export class Actor {
  readonly sprite: Phaser.GameObjects.Sprite;
  private readonly shadow: Phaser.GameObjects.Ellipse;
  private tag: Caption | null = null;
  /** 머리 위에 뜨는 작은 표시 */
  private sign: Phaser.GameObjects.Image | null = null;
  /** 이름표를 머리 위가 아니라 발치에 단다 */
  private low = false;
  private hopping = false;
  /** 발끝에서 머리끝까지. 이름표가 그 위에 뜬다 */
  tall = 42;

  constructor(
    private readonly scene: Ground,
    private readonly look: Look,
  ) {
    const w = look.shadow ?? 18;
    this.shadow = scene.add.ellipse(0, 0, Math.max(1, w), Math.max(1, Math.round(w / 3)), 0x181010, 0.35).setVisible(w > 0);
    this.sprite = scene.add.sprite(0, 0, look.sheet, look.piece ?? look.frame).setOrigin(look.ox ?? 0.5, look.oy);
  }

  get x(): number {
    return this.sprite.x;
  }
  get y(): number {
    return this.sprite.y;
  }
  /** 이름표까지 더한 높이. 말풍선과 느낌표가 그 위에 뜬다 */
  get top(): number {
    return this.tall + (this.low ? 0 : (this.tag?.tall ?? 0));
  }

  /** order가 클수록 같은 줄에서 뒤에 그린다 */
  put(x: number, y: number, order = 0): void {
    this.sprite.setPosition(x, y).setDepth(y + 0.5 - order * 0.01);
    this.follow();
  }

  /** 선 자세와 숨 쉬는 자세를 오간다 */
  breathe(): void {
    const { frame, breath = 0 } = this.look;
    if (this.sprite.active) this.pose(Number(this.sprite.frame.name) === frame ? breath : 0);
  }

  private pose(off: number): void {
    const { frame, piece } = this.look;
    if (!piece) this.sprite.setFrame(frame + off);
  }

  /** 걷는 자세를 한다. foot은 내딛는 발이고, 0이면 선다 */
  tread(foot: 0 | 1 | 2): void {
    const { stride } = this.look;
    this.pose(foot > 0 && stride ? stride[foot - 1]! : 0);
  }

  /** 말하는 자세를 한다. 다음 숨을 쉴 때 돌아온다 */
  speak(): void {
    this.pose(this.look.talk ?? 0);
  }

  /** 그림을 따라 그림자와 이름표를 옮긴다 */
  private follow(): void {
    const { x, y } = this.sprite;
    this.shadow.setPosition(x, y).setDepth(y - 0.5);
    this.tag?.put(x, this.low ? y + SOLE : y - this.tall);
    this.sign?.setPosition(x, y - this.top - SOLE);
  }

  /** 한 칸을 옮겨 간다. up만큼 폴짝 뛰어서 간다 */
  glide(x: number, y: number, ms: number, order: number, up: number, done: () => void): void {
    this.scene.tweens.add({
      targets: this.sprite, x, y, duration: ms,
      onUpdate: (t) => {
        this.put(this.sprite.x, this.sprite.y, order);
        this.lift(Math.sin(t.progress * Math.PI) * up);
      },
      onComplete: () => {
        this.lift(0);
        done();
      },
    });
  }

  /** 그림자는 바닥에 두고 그림만 띄운다 */
  private lift(px: number): void {
    const { sprite: s } = this;
    if (s.active) s.setOrigin(s.originX, this.look.oy + px / s.height);
  }

  /** 제자리에서 폴짝 뛴다. 말을 시작할 때 쓴다 */
  hop(): void {
    if (this.hopping) return;
    this.hopping = true;
    this.scene.tweens.addCounter({
      from: 0, to: 1, duration: 200,
      onUpdate: (t) => this.lift(Math.sin((t.getValue() ?? 0) * Math.PI) * 5),
      onComplete: () => {
        this.hopping = false;
        this.lift(0);
      },
    });
  }

  name(text: string, color = '#f0e8d8', style?: NameStyle & { low?: boolean }): void {
    this.tag?.destroy();
    this.low = style?.low ?? false;
    this.tag = this.scene.captions.name(text, color, style);
    this.follow();
  }

  /** 머리 위에 작은 표시를 띄운다. null이면 지운다 */
  badge(name: string | null): void {
    if (this.sign?.frame.name === name) return;
    this.sign?.destroy();
    this.sign = name ? this.scene.add.image(0, 0, ATLAS.icons[name]!.sheet, name).setOrigin(0.5, 1).setDepth(8120) : null;
    this.follow();
  }

  show(on: boolean): void {
    this.sprite.setVisible(on);
    this.shadow.setVisible(on);
    this.tag?.show(on);
    this.sign?.setVisible(on);
  }

  still(): void {
    this.scene.tweens.killTweensOf(this.sprite);
  }

  destroy(): void {
    this.still();
    this.sprite.destroy();
    this.shadow.destroy();
    this.tag?.destroy();
    this.sign?.destroy();
  }
}
