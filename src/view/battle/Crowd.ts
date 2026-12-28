import type Phaser from 'phaser';
import { ATLAS, bossSheet } from '../../assets';
import { isBoss } from '../../data/mobs';
import type { BossId } from '../../core/types';
import { stack } from '../../fonts';
import { glide } from '../glide';
import { lordLook, userLook, type Guise } from '../looks';
import type { Spot } from './Fighter';

/** 이름이 불려 온 네 사람. 맨 앞줄에 띄엄띄엄 선다 */
const FRONT = 4;
/** 뒤에 설 수 있는 사람 수와 그 사이(도트) */
const MOST = 26;
const GAP = 15;
/** 사람들이 늘어서는 너비. 화면이 이보다 좁으면 화면만큼만 쓴다 */
const SPAN = 250;
/** 맨 뒷사람 너머로 더 보여 주는 너비 */
const BEYOND = 37;
/** 땅이 시작하는 줄 아래로 보여 줄 높이 */
const FLOOR = 30;
/** 용이 떠 있는 높이. 주인들의 머리 위 */
const ALOFT = 74;

/** 주인마다 서는 자리(오른쪽 끝에서 잰 비율, 지평선에서 내려온 거리, 겹치는 차례)와 나타나는 방식 */
interface Post {
  at: number;
  down: number;
  depth: number;
  way: 'smoke' | 'rush' | 'drop' | 'rise';
}
const LORDS: Partial<Record<BossId, Post>> = {
  reaper: { at: 0.15, down: 3, depth: -0.82, way: 'smoke' },
  gumiho: { at: 0.46, down: 9, depth: -0.65, way: 'smoke' },
  dokkaebi: { at: 0.63, down: 1, depth: -0.84, way: 'drop' },
  ratlord: { at: 0.27, down: 4, depth: -0.79, way: 'rise' },
  tusk: { at: 0.84, down: 4, depth: -0.79, way: 'rush' },
  imugi: { at: 0.5, down: -4, depth: -0.86, way: 'rise' },
};

interface Stander {
  id: string;
  sprite: Phaser.GameObjects.Sprite;
  frame: number;
  breath: number;
}

/** 전투 화면이 빌려주는 것 */
export interface Ground {
  /** 땅이 시작하는 높이 */
  y(): number;
  /** 우리 편 맨 뒷사람이 선 자리 */
  back(): number;
  strip(name: string, x: number, y: number, depth: number): void;
  shake(ms: number, strength: number): void;
}

const lordly = (id: string): id is BossId => isBoss(id as BossId);

/** 마지막 싸움에 와 준 사람들. 우리 편 뒤, 땅이 시작하는 줄을 따라 늘어선다 */
export class Crowd {
  private list: Stander[] = [];
  /** 얼굴이 보이지 않게 멀리 선 사람들. 사람이 몰려올 때마다 한 줄씩 는다 */
  private far: Phaser.GameObjects.Sprite[][] = [];
  private dragon: Phaser.GameObjects.Sprite | null = null;
  private beat: Phaser.Time.TimerEvent | null = null;

  constructor(private readonly scene: Phaser.Scene, private readonly land: Ground) {}

  /** 장면을 새로 열 때. 그림은 전투 화면이 치운다 */
  reset(): void {
    this.list = [];
    this.far = [];
    this.dragon = null;
    this.beat = null;
  }

  get empty(): boolean {
    return this.list.length === 0;
  }

  has(id: string): boolean {
    return this.list.some((s) => s.id === id);
  }

  // ───────── 자리 ─────────

  private get span(): number {
    return Math.min(this.scene.scale.width, SPAN);
  }

  /** 사람들이 늘어선 줄의 오른쪽 끝 */
  private get right(): number {
    return this.land.back() + BEYOND;
  }

  /** 모두가 보이도록 카메라가 옮겨 갈 자리. hidden은 대화 상자가 덮는 높이(도트), up이면 하늘의 용까지 올려다본다 */
  lookout(hidden: number, up: boolean): Spot {
    const { width, height } = this.scene.scale;
    const x = this.right - width + (width - this.span) / 2;
    const stand = Math.min(0, this.land.y() - (height - hidden - FLOOR));
    const sky = this.land.y() - ALOFT - bossSheet('dragon').tall + 6;
    return { x: Math.round(Math.min(0, x)), y: Math.round(up ? Math.min(stand, sky) : stand) };
  }

  /** 화면 크기가 바뀌면 다시 세운다 */
  place(): void {
    const y = this.land.y();
    const { right, span } = this;
    const front = this.land.back() - 24;
    const wide = Math.max(1, Math.floor((span - 12) / GAP));
    this.people.forEach((s, i) => {
      if (i < FRONT) return void s.sprite.setPosition(Math.round(front - i * Math.min(30, (span - 80) / FRONT)), y + 23).setDepth(-0.4);
      const n = i - FRONT;
      const lower = n % 2 === 1;
      s.sprite.setPosition(Math.round(right - 8 - ((n >> 1) % wide) * GAP - (lower ? GAP / 2 : 0)), y + (lower ? 13 : 5)).setDepth(lower ? -0.5 : -0.6);
    });
    for (const s of this.list) {
      const p = lordly(s.id) ? LORDS[s.id] : undefined;
      if (p) s.sprite.setPosition(Math.round(right - span * p.at), y + p.down).setDepth(p.depth);
    }
    this.dragon?.setPosition(Math.round(right - span * 0.52), y - ALOFT);
    this.far.forEach((row, r) => row.forEach((s, i) => s.setPosition(Math.round(right + 4 - i * 11 - (r % 2) * 5), y - 1 - r * 5).setDepth(-0.7 - r * 0.02)));
  }

  private get people(): Stander[] {
    return this.list.filter((s) => !lordly(s.id));
  }

  // ───────── 나타나기 ─────────

  /** 누가 와서 선다. name을 주면 머리 위에 잠깐 띄운다. quiet이면 소란 없이 세워만 둔다 */
  async add(id: string, name = '', quiet = false): Promise<void> {
    if (this.has(id) || (!lordly(id) && this.people.length >= MOST)) return;
    const [look, tall, color]: Guise = lordly(id) ? lordLook(id) : userLook(id);
    const sprite = this.scene.add.sprite(0, 0, look.sheet, look.frame).setOrigin(look.ox ?? 0.5, look.oy);
    // 멀리 있는 것으로 보이게 배경 빛깔을 조금 입힌다
    sprite.setTint(lordly(id) ? 0xb8a8d0 : 0xe4dcf0);
    this.list.push({ id, sprite, frame: look.frame, breath: look.breath ?? 0 });
    this.place();
    this.beat ??= this.scene.time.addEvent({ delay: 460, loop: true, callback: () => this.nod() });
    if (quiet) return;
    if (name) this.label(name, color, sprite.x, sprite.y - tall);
    const p = lordly(id) ? LORDS[id] : undefined;
    if (p) await this.enter(sprite, p, tall);
    else {
      this.land.strip('poof', sprite.x, sprite.y - tall / 2, sprite.depth + 0.01);
      await glide(this.scene, { targets: sprite, y: sprite.y - 9, duration: 110, yoyo: true, ease: 'Quad.easeOut' });
    }
  }

  /** 주인은 저마다 다르게 온다 */
  private async enter(s: Phaser.GameObjects.Sprite, { way }: Post, tall: number): Promise<void> {
    const { x, y, depth } = s;
    const thud = (): void => {
      this.land.shake(320, 0.012);
      this.land.strip('smoke', x - 26, y, depth + 0.01);
      this.land.strip('smoke', x + 26, y, depth + 0.01);
      this.hop();
    };
    switch (way) {
      case 'smoke':
        s.setAlpha(0);
        this.land.strip('smokescreen', x, y, depth + 0.01);
        return glide(this.scene, { targets: s, alpha: 1, delay: 160, duration: 420 });
      case 'rise':
        s.setAlpha(0).setY(y + 30);
        this.land.strip('smokescreen', x, y, depth + 0.01);
        s.setAlpha(1);
        await glide(this.scene, { targets: s, y, duration: 320, ease: 'Back.easeOut' });
        return this.hop();
      case 'rush': {
        s.setX(x - this.span);
        for (let i = 1; i <= 4; i++) this.scene.time.delayedCall(i * 90, () => this.land.strip('smoke', s.x - 20, y, depth + 0.01));
        await glide(this.scene, { targets: s, x, duration: 460, ease: 'Cubic.easeIn' });
        return thud();
      }
      case 'drop':
        s.setY(y - tall - this.scene.scale.height);
        await glide(this.scene, { targets: s, y, duration: 420, ease: 'Quad.easeIn' });
        return thud();
    }
  }

  private label(name: string, color: string, x: number, y: number): void {
    const { scrollX, scrollY } = this.scene.cameras.main;
    const t = this.scene.add.text(0, 0, name, { fontFamily: stack('Galmuri11'), fontSize: '12px', color, stroke: '#181010', strokeThickness: 3 }).setOrigin(0.5, 1).setDepth(9450);
    const left = scrollX + t.width / 2 + 2;
    t.setPosition(Math.round(Math.min(scrollX + this.scene.scale.width - t.width / 2 - 2, Math.max(left, x))), Math.round(Math.max(scrollY + t.height + 4, y - 2)));
    this.scene.tweens.add({ targets: t, alpha: 0, delay: 1900, duration: 300, onComplete: () => t.destroy() });
  }

  /** 응원하던 사람이 싸움판으로 나간다. 다시 부르면(add) 돌아와 선다 */
  leave(id: string): void {
    this.list.find((s) => s.id === id)?.sprite.destroy();
    this.list = this.list.filter((s) => s.id !== id);
  }

  /** 멀리 선 사람들이 rows줄이 될 때까지 오른쪽부터 차례로 늘어선다 */
  gather(rows: number, quiet: boolean): void {
    const looks = Object.values(ATLAS.users);
    while (this.far.length < rows) {
      const r = this.far.length;
      const row = Array.from({ length: Math.ceil((this.span + 30) / 11) }, (_, i) => this.scene.add.sprite(0, 0, 'users', looks[(i * 5 + r * 3) % looks.length]! * 3).setOrigin(0.5, 45 / 48).setTint(r === 0 ? 0x6c5c84 : r === 1 ? 0x4c4068 : 0x382e54));
      this.far.push(row);
      this.place();
      if (quiet) continue;
      row.forEach((s, i) => {
        s.setAlpha(0);
        const { y } = s;
        this.scene.tweens.add({ targets: s, alpha: { from: 0, to: 1 }, y: { from: y + 12, to: y }, delay: r * 120 + i * 26, duration: 180, ease: 'Quad.easeOut' });
      });
    }
  }

  // ───────── 움직임 ─────────

  /** 번갈아 까딱인다 */
  private nod(): void {
    this.list.forEach((s, i) => {
      if (s.breath > 0 && (i + Math.floor(this.scene.time.now / 460)) % 2 === 0) s.sprite.setFrame(Number(s.sprite.frame.name) === s.frame ? s.frame + s.breath : s.frame);
    });
  }

  /** 모두 들썩인다. times만큼 뛰어오른다 */
  hop(times = 1): void {
    const all = [...this.people.map((s) => s.sprite), ...this.far.flat()];
    this.scene.tweens.killTweensOf(all);
    this.place();
    all.forEach((s, i) => {
      s.setAlpha(1);
      this.scene.tweens.add({ targets: s, y: s.y - 4 - (i % 3) * 2, delay: (i * 37) % 130, duration: 120, yoyo: true, repeat: times - 1, repeatDelay: 60 + ((i * 53) % 90), ease: 'Quad.easeOut' });
    });
  }

  /** 말하는 사람이 가볍게 뛴다 */
  bob(id: string): void {
    const s = this.list.find((x) => x.id === id)?.sprite;
    if (s) this.scene.tweens.add({ targets: s, y: s.y - 5, duration: 90, yoyo: true });
  }

  /** 용이 싸움터 위를 왼쪽에서 오른쪽으로 가로지른다 */
  async pass(ms: number): Promise<void> {
    const b = bossSheet('dragon');
    const [look] = lordLook('dragon');
    const { width } = this.scene.scale;
    const s = this.scene.add.sprite(-b.fw, this.land.y() + 40, look.sheet, b.rows[0]!.fly ?? look.frame).setOrigin(0.5, look.oy).setFlipX(true).setDepth(9000);
    await glide(this.scene, { targets: s, x: width + b.fw, y: s.y - 34, duration: ms, ease: 'Sine.easeInOut' });
    s.destroy();
  }

  /** 용이 날아와 사람들 머리 위에 뜬다. quiet이면 처음부터 떠 있다 */
  async soar(quiet: boolean): Promise<void> {
    if (this.dragon) return;
    const b = bossSheet('dragon');
    const [look] = lordLook('dragon');
    const s = this.scene.add.sprite(0, 0, look.sheet, b.rows[0]!.fly ?? look.frame).setOrigin(0.5, look.oy).setDepth(-0.88);
    this.dragon = s;
    this.place();
    const { x, y } = s;
    if (!quiet) {
      s.setPosition(x + this.scene.scale.width, y - 40);
      this.hop(2);
      await glide(this.scene, { targets: s, x, y, duration: 1300, ease: 'Cubic.easeOut' });
    }
    // 화면을 돌려도 새 높이에서 까딱이게 땅에서부터 잰다
    this.scene.tweens.addCounter({ from: 0, to: 5, duration: 1500, yoyo: true, repeat: -1, ease: 'Sine.easeInOut', onUpdate: (t) => s.active && s.setY(this.land.y() - ALOFT - (t.getValue() ?? 0)) });
  }
}
