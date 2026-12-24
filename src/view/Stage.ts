import Phaser from 'phaser';
import type { Atlas } from '../assets';
import { fit, type Fit } from '../scale';
import { BattleScene } from './BattleScene';
import { BootScene } from './BootScene';
import { FieldScene } from './FieldScene';

/** 지도와 전투를 그리는 캔버스 하나를 맡는다 */
export class Stage {
  readonly field: FieldScene;
  readonly battle: BattleScene;
  readonly ready: Promise<void>;
  private readonly game: Phaser.Game;
  /** 넓은 화면에서 가로로 보일 칸 수. 사냥터는 넓게, 전투는 인물이 크게 보이게 한다 */
  private wide = 15;

  constructor(
    private readonly box: HTMLElement,
    atlas: Atlas,
  ) {
    this.field = new FieldScene(atlas);
    this.battle = new BattleScene(atlas);
    let boot!: BootScene;
    const loaded = new Promise<void>((ok, fail) => (boot = new BootScene(atlas, ok, fail)));
    this.game = new Phaser.Game({
      type: Phaser.AUTO,
      pixelArt: true,
      backgroundColor: '#181010',
      banner: false,
      audio: { noAudio: true },
      input: { keyboard: false, gamepad: false },
      scale: { parent: box, mode: Phaser.Scale.NONE, ...this.measure() },
      scene: [boot],
    });
    this.ready = loaded
      .then(() => Promise.all([this.enter('field', this.field), this.enter('battle', this.battle)]))
      .then(() => {
        this.show('none');
        new ResizeObserver(() => this.resize()).observe(box);
      });
  }

  show(which: 'field' | 'battle' | 'none'): void {
    for (const key of ['field', 'battle'] as const) {
      const asleep = this.game.scene.isSleeping(key);
      if (key === which && asleep) this.game.scene.wake(key);
      if (key !== which && !asleep) this.game.scene.sleep(key);
    }
    this.wide = which === 'battle' ? 12 : 15;
    this.resize();
  }

  private enter(key: string, scene: Phaser.Scene): Promise<void> {
    return new Promise((ok) => {
      this.game.scene.add(key, scene, true);
      if (scene.sys.settings.status >= Phaser.Scenes.RUNNING) ok();
      else scene.events.once(Phaser.Scenes.Events.CREATE, () => ok());
    });
  }

  private measure(): Fit {
    return fit(Math.max(1, this.box.clientWidth), Math.max(1, this.box.clientHeight), window.devicePixelRatio || 1, this.wide);
  }

  private resize(): void {
    const { width, height, zoom } = this.measure();
    const s = this.game.scale;
    if (s.width === width && s.height === height && s.zoom === zoom) return;
    s.resize(width, height);
    // 배율이 1이면 resize가 캔버스의 CSS 크기를 옛 값 그대로 둔다. setZoom은 언제나 다시 맞춘다
    s.setZoom(zoom);
  }
}
