import Phaser from 'phaser';
import { stack } from '../fonts';

export interface Look {
  sheet: string;
  frame: number;
  /** 바닥선의 자리. 그림 칸에 견준 비율 */
  ox?: number;
  oy: number;
  /** 그림자의 폭. 0이면 그리지 않는다 */
  shadow?: number;
}

/** 지도 위에 서 있는 것 하나. 그림과 그림자, 이름표를 함께 옮긴다 */
export class Actor {
  readonly sprite: Phaser.GameObjects.Sprite;
  private readonly shadow: Phaser.GameObjects.Ellipse;
  private tag: Phaser.GameObjects.Text | null = null;
  private hopping = false;
  /** 이름표와 말풍선이 뜨는 높이 */
  tall = 42;

  constructor(
    private readonly scene: Phaser.Scene,
    private readonly look: Look,
  ) {
    const w = look.shadow ?? 18;
    this.shadow = scene.add.ellipse(0, 0, Math.max(1, w), Math.max(1, Math.round(w / 3)), 0x181010, 0.35).setVisible(w > 0);
    this.sprite = scene.add.sprite(0, 0, look.sheet, look.frame).setOrigin(look.ox ?? 0.5, look.oy);
  }

  get x(): number {
    return this.sprite.x;
  }
  get y(): number {
    return this.sprite.y;
  }

  /** order가 클수록 같은 줄에서 뒤에 그린다 */
  put(x: number, y: number, order = 0): void {
    this.sprite.setPosition(x, y).setDepth(y + 0.5 - order * 0.01);
    this.follow();
  }

  /** 그림을 따라 그림자와 이름표를 옮긴다 */
  private follow(): void {
    const { x, y } = this.sprite;
    this.shadow.setPosition(x, y).setDepth(y - 0.5);
    this.tag?.setPosition(Math.round(x), Math.round(y - this.tall));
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

  name(text: string, color = '#f0e8d8'): void {
    this.tag?.destroy();
    this.tag = this.scene.add.text(0, 0, text, { fontFamily: stack('Galmuri9'), fontSize: '10px', color, stroke: '#181010', strokeThickness: 3 }).setOrigin(0.5, 1).setDepth(8900);
    this.follow();
  }

  show(on: boolean): void {
    this.sprite.setVisible(on);
    this.shadow.setVisible(on);
    this.tag?.setVisible(on);
  }

  still(): void {
    this.scene.tweens.killTweensOf(this.sprite);
  }

  destroy(): void {
    this.still();
    this.sprite.destroy();
    this.shadow.destroy();
    this.tag?.destroy();
  }
}
