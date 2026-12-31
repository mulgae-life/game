import type Phaser from 'phaser';
import { bossSheet } from '../../assets';
import type { ClassId, Dress } from '../../core/types';
import { glide } from '../glide';
import { heroBody, type Body, type Spot } from './Fighter';

/** 전투 화면이 빌려주는 것 */
interface Ground {
  /** 우리 편과 불가살이 사이의 빈 땅. head는 발끝에서 머리끝까지 */
  gap(head: number): Spot;
  /** 주인공의 직업과 승급 */
  me(): { cls: ClassId; rank: Dress };
  strip(name: string, x: number, y: number, depth: number): void;
  shake(ms: number, strength: number): void;
  /** 응원하던 반달 장사를 데려온다 */
  lend(): void;
  calm(): boolean;
}

/** 와 준 사람들보다 앞, 싸우는 사람들보다 뒤 */
const DEPTH = -0.3;
/** 웅크리고 이를 드러낸 산군의 키 */
const HEAD = 102;

/** 마지막 싸움에 끼어드는 산군. 주인공의 얼굴로 걸어 나왔다가 벗겨지고, 반달 장사에게 붙들려 나간다 */
export class Rival {
  private sprite: Phaser.GameObjects.Sprite | null = null;

  constructor(private readonly scene: Phaser.Scene, private readonly land: Ground) {}

  /** 서 있던 것을 치운다 */
  reset(): void {
    this.sprite?.destroy();
    this.sprite = null;
  }

  /** 화면 크기가 바뀌면 다시 세운다. 걸어 나오던 중이면 옛 자리로 마저 가지 않게 멈춘다 */
  place(): void {
    const s = this.sprite;
    if (!s) return;
    this.scene.tweens.killTweensOf(s);
    const { x, y } = this.land.gap(HEAD);
    s.setPosition(x, y).setAlpha(1).setScale(1);
  }

  private stand(sheet: string, frame: number, ox: number, oy: number): Phaser.GameObjects.Sprite {
    this.sprite?.destroy();
    this.sprite = this.scene.add.sprite(0, 0, sheet, frame).setOrigin(ox, oy).setDepth(DEPTH);
    this.place();
    return this.sprite;
  }

  async come(quick: boolean): Promise<void> {
    const { cls, rank } = this.land.me();
    const b: Body = heroBody(cls, rank, true);
    const s = this.stand(b.sheet, b.frame('idle'), b.ox, b.oy).setFlipX(b.flip).setTint(b.tint!);
    if (quick || this.land.calm()) return;
    const { x, y } = s;
    this.land.strip('smokescreen', x + 20, y, DEPTH + 0.01);
    await glide(this.scene, { targets: s.setAlpha(0).setX(x + 34), x, alpha: 1, duration: 800, ease: 'Sine.easeOut' });
  }

  /** 얼굴이 벗겨지고 흰 호랑이가 이를 드러낸다. 호랑이의 그림을 받지 못했으면 연기만 남는다 */
  async bare(quick: boolean): Promise<void> {
    if (!this.sprite) return;
    const { sheet, fw, fh, ox, oy, rows } = bossSheet('sangun');
    if (!this.scene.textures.exists(sheet)) {
      const { x, y } = this.sprite;
      this.reset();
      this.land.strip('smokescreen', x, y, DEPTH + 0.01);
      return;
    }
    const s = this.stand(sheet, rows[0]!.ready!, ox / fw, oy / fh);
    if (quick) return;
    this.land.strip('smokescreen', s.x, s.y, DEPTH + 0.01);
    this.land.shake(420, 0.012);
    await glide(this.scene, { targets: s, scaleX: { from: 0.6, to: 1 }, scaleY: { from: 0.6, to: 1 }, duration: this.land.calm() ? 1 : 260, ease: 'Back.easeOut' });
  }

  /** 반달 장사가 뛰어내려 산군을 붙들고 안개 너머로 밀고 간다 */
  async leave(quick: boolean): Promise<void> {
    this.land.lend();
    const s = this.sprite;
    if (!s) return;
    this.sprite = null;
    if (quick) return s.destroy();
    const { sheet, fw, fh, ox, oy, rows } = bossSheet('dokkaebi');
    const { x, y } = s;
    const bear = this.scene.add.sprite(x - 62, y, sheet, rows[0]!.strike).setOrigin(1 - ox / fw, oy / fh).setFlipX(true).setDepth(DEPTH + 0.01);
    const far = this.scene.scale.width - x + fw;
    if (!this.land.calm()) await glide(this.scene, { targets: bear.setY(y - this.scene.scale.height), y, duration: 380, ease: 'Quad.easeIn' });
    this.land.shake(320, 0.012);
    this.land.strip('smoke', bear.x, y, DEPTH + 0.02);
    s.setFrame(bossSheet('sangun').rows[0]!.hurt!);
    await glide(this.scene, { targets: [bear, s], x: `+=${far}`, duration: this.land.calm() ? 400 : 1000, ease: 'Cubic.easeIn' });
    bear.destroy();
    s.destroy();
  }

  /** 말할 때 가볍게 뛴다 */
  bob(): void {
    const s = this.sprite;
    if (s) this.scene.tweens.add({ targets: s, y: this.land.gap(HEAD).y - 5, duration: 90, yoyo: true });
  }
}
