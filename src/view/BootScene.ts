import Phaser from 'phaser';
import { ATLAS, assetUrl, BACKDROP, type Piece } from '../assets';

/** 소품 가운데 움직이는 것. 프레임 차례와 초당 장수 */
export const LIVING: Record<string, { order: number[]; fps: number; rest?: number }> = {
  torch: { order: [0, 1, 2], fps: 7 }, wisp: { order: [0, 1, 2], fps: 7 }, dokfire: { order: [0, 1, 2], fps: 7 }, lantern: { order: [0, 0, 1, 0, 0, 2, 1], fps: 5 }, lamp: { order: [0, 1], fps: 2.4 },
  bubble: { order: [0, 1, 2], fps: 4.5, rest: 1600 }, cursor: { order: [0, 1, 2], fps: 2.5 }, spring: { order: [0, 1, 2], fps: 4 }, note: { order: [0, 1], fps: 2 },
};

/** 주인 그림의 이름. 구미호는 먼저 그린 그림이라 이름이 다르다 */
export const bossTexture = (id: string): string => (id === 'gumiho' ? 'gumiho' : `boss_${id}`);

const sheetsOf = (kind: 'tiles' | 'props' | 'icons' | 'fx'): string[] => [...new Set(Object.values(ATLAS[kind]).map((p: Piece) => p.sheet))];

/** 그림을 한 번에 불러오고 프레임과 애니메이션을 등록한다 */
export class BootScene extends Phaser.Scene {
  constructor(
    private readonly onProgress: (share: number) => void,
    private readonly ready: () => void,
    private readonly fail: (e: Error) => void,
  ) {
    super('boot');
  }

  preload(): void {
    this.load.on(Phaser.Loader.Events.FILE_LOAD_ERROR, (file: { key: string }) => this.fail(new Error(`그림을 불러오지 못했습니다: ${file.key}`)));
    this.load.on(Phaser.Loader.Events.PROGRESS, (v: number) => this.onProgress(v));
    for (const kind of ['tiles', 'props', 'icons', 'fx'] as const) for (const n of sheetsOf(kind)) this.load.image(n, assetUrl(`${n}.png`));
    for (const n of [...Object.values(BACKDROP), 'bg_town']) this.load.image(n, assetUrl(`${n}.png`));
    const sheet = (n: string, frameWidth: number, frameHeight: number): void => void this.load.spritesheet(n, assetUrl(`${n}.png`), { frameWidth, frameHeight });
    for (const tail of ['', '2', '3']) {
      sheet(`heroes_field${tail}`, 48, 48);
      sheet(`heroes_battle${tail}`, 64, 64);
    }
    for (const n of ['npcs', 'users', 'mini']) sheet(n, 48, 48);
    // 먼저 그린 몹 일곱은 한 장에 모여 있어 한 번만 받는다
    for (const m of new Map(Object.values(ATLAS.mobs).map((x) => [x.sheet, x])).values()) sheet(m.sheet, m.fw, m.fh);
    for (const [id, b] of Object.entries(ATLAS.bosses)) sheet(bossTexture(id), b.fw, b.fh);
  }

  create(): void {
    for (const kind of ['props', 'icons'] as const) for (const [name, r] of Object.entries(ATLAS[kind])) this.textures.get(r.sheet).add(name, 0, r.x, r.y, r.w, r.h);
    for (const [name, r] of Object.entries(ATLAS.fx)) {
      const t = this.textures.get(r.sheet);
      const frames = Array.from({ length: r.frames }, (_, i) => {
        t.add(`${name}:${i}`, 0, r.x + r.w * i, r.y, r.w, r.h);
        return { key: r.sheet, frame: `${name}:${i}` };
      });
      this.anims.create({ key: `fx:${name}`, frames, frameRate: r.fps });
    }
    for (const [name, a] of Object.entries(LIVING)) {
      const first = ATLAS.props[`${name}0`];
      if (!first) throw new Error(`움직이는 소품의 그림이 없습니다: ${name}`);
      this.anims.create({ key: name, frames: a.order.map((i) => ({ key: first.sheet, frame: `${name}${i}` })), frameRate: a.fps, repeat: -1, repeatDelay: a.rest ?? 0 });
    }
    this.glow();
    this.ready();
  }

  /** 등불과 불빛이 번지는 동그라미. 도트답게 세 겹으로 나눈다 */
  private glow(): void {
    const t = this.textures.createCanvas('glow', 96, 96);
    if (!t) throw new Error('불빛 그림을 만들지 못했습니다');
    const g = t.context;
    for (const [r, a] of [[46, 0.1], [32, 0.13], [18, 0.18]] as const) {
      g.fillStyle = `rgba(255,190,96,${a})`;
      for (let y = -r; y <= r; y += 2) {
        const half = Math.floor(Math.sqrt(r * r - y * y) / 2) * 2;
        g.fillRect(48 - half, 48 + y, half * 2, 2);
      }
    }
    t.refresh();
  }
}
