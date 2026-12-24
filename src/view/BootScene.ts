import Phaser from 'phaser';
import { assetUrl, type Atlas } from '../assets';

/** 그림을 한 번에 불러오고 프레임과 애니메이션을 등록한다 */
export class BootScene extends Phaser.Scene {
  constructor(
    private readonly atlas: Atlas,
    private readonly ready: () => void,
    private readonly fail: (e: Error) => void,
  ) {
    super('boot');
  }

  preload(): void {
    this.load.on(Phaser.Loader.Events.FILE_LOAD_ERROR, (file: { key: string }) => this.fail(new Error(`그림을 불러오지 못했습니다: ${file.key}`)));
    for (const n of ['tiles', 'props', 'fx', 'icons', 'bg_field', 'bg_cave', 'bg_den']) this.load.image(n, assetUrl(`${n}.png`));
    this.load.spritesheet('heroes_field', assetUrl('heroes_field.png'), { frameWidth: 48, frameHeight: 48 });
    this.load.spritesheet('heroes_battle', assetUrl('heroes_battle.png'), { frameWidth: 64, frameHeight: 64 });
    this.load.spritesheet('mobs', assetUrl('mobs.png'), { frameWidth: 48, frameHeight: 48 });
    this.load.spritesheet('gumiho', assetUrl('gumiho.png'), { frameWidth: 96, frameHeight: 96 });
  }

  create(): void {
    for (const sheet of ['props', 'icons'] as const) {
      const t = this.textures.get(sheet);
      for (const [name, r] of Object.entries(this.atlas[sheet])) t.add(name, 0, r.x, r.y, r.w, r.h);
    }
    const fx = this.textures.get('fx');
    for (const [name, r] of Object.entries(this.atlas.fx)) {
      const frames = Array.from({ length: r.frames }, (_, i) => {
        fx.add(`${name}:${i}`, 0, r.x + r.w * i, r.y, r.w, r.h);
        return { key: 'fx', frame: `${name}:${i}` };
      });
      this.anims.create({ key: `fx:${name}`, frames, frameRate: r.fps });
    }
    for (const name of ['torch', 'wisp']) {
      this.anims.create({ key: name, frames: [0, 1, 2].map((i) => ({ key: 'props', frame: `${name}${i}` })), frameRate: 7, repeat: -1 });
    }
    this.ready();
  }
}
