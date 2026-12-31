import Phaser from 'phaser';
import { RISE_SHEETS, bodySheet, bossSheet, denSheets } from '../assets';
import type { BossId, MobId, RegionId } from '../core/types';
import { isDen } from '../data/floors';
import { fitBattle, fitField, type Fit } from '../scale';
import { BattleScene } from './BattleScene';
import { BootScene } from './BootScene';
import { FieldScene } from './FieldScene';

/** 효과음을 내는 법 */
export interface Cue {
  rate?: number;
  volume?: number;
  /** 지금부터 이만큼(초) 뒤에 가장 크게 울려야 한다 */
  hit?: number;
  /** 빠르게 넘기는 중이라 꼬리를 줄인다 */
  brief?: boolean;
}

export interface StageOptions {
  sfx(name: string, o?: Cue): void;
  /** 그림을 받는 정도(0~1). cut이면 연결이 끊겨 이어지기를 기다리는 중이다 */
  onProgress(share: number, cut: boolean): void;
  /** 기기가 그리던 것을 잃고 되찾지 못했다 */
  onLost(): void;
  /** 캔버스에 쓸 글꼴. 글자를 만든 뒤에 오면 다른 글꼴로 굳는다 */
  fonts: Promise<unknown>;
}

/** 지도와 전투를 그리는 캔버스 하나를 맡는다 */
export class Stage {
  readonly field: FieldScene;
  readonly battle: BattleScene;
  readonly ready: Promise<void>;
  private readonly boot: BootScene;
  private readonly game: Phaser.Game;
  /** 지금 보이는 화면에 맞는 배율. 지도는 넓게, 전투는 인물이 크게 보이게 한다 */
  private fit: (w: number, h: number, dpr: number) => Fit = fitField;

  constructor(
    private readonly box: HTMLElement,
    o: StageOptions,
  ) {
    this.field = new FieldScene(o.sfx);
    this.battle = new BattleScene(o.sfx);
    let boot!: BootScene;
    const loaded = new Promise<void>((ok, fail) => (boot = new BootScene(o.onProgress, ok, fail)));
    this.boot = boot;
    this.game = new Phaser.Game({
      type: Phaser.AUTO,
      pixelArt: true,
      backgroundColor: '#181010',
      banner: false,
      audio: { noAudio: true },
      // 한꺼번에 부탁해 두어야 뒤이어 받는 소리가 앞을 막지 않는다
      loader: { maxParallelDownloads: 100, timeout: 60_000 },
      input: { keyboard: false, gamepad: false },
      // 엔진은 화면이 돌아온 뒤 120장 동안 시간을 1/60초씩만 센다. 느리게 그리는 기기에서는 기다림만 늘어진다
      fps: { panicMax: 0 },
      scale: { parent: box, mode: Phaser.Scale.NONE, ...this.measure() },
      scene: [boot],
    });
    this.ready = Promise.all([loaded, o.fonts])
      .then(() => Promise.all([this.enter('field', this.field), this.enter('battle', this.battle)]))
      .then(() => {
        this.show('none');
        // 캔버스는 크기를 바꾸는 순간 지워진다. 상자의 크기가 달라진 것은 다 그린 뒤에야 알게 되므로, 다음 장면을 그리기 바로 앞에서 바꾼다
        new ResizeObserver(() => this.game.events.once(Phaser.Core.Events.PRE_STEP, this.resize, this)).observe(box);
        this.watchLoss(o.onLost);
      });
  }

  /** 다른 앱을 쓰다 오면 기기가 그림 자료를 거둬 갈 때가 있다. 대개 곧 돌려주지만 그러지 않으면 지도가 검게 남는다 */
  private watchLoss(lost: () => void): void {
    let timer = 0;
    const { canvas } = this.game;
    canvas.addEventListener('webglcontextlost', () => {
      clearTimeout(timer);
      timer = window.setTimeout(lost, 4000);
    });
    canvas.addEventListener('webglcontextrestored', () => clearTimeout(timer));
  }

  /** 그 사냥터들과 서 있기만 하는 몹(sitters)을 그릴 그림이 모두 올 때까지 기다린다. 이야기에만 나오는 왕(cast)의 그림은 받아 보고, 오지 않으면 없이 간다 */
  async prepare(regions: readonly RegionId[], cast: readonly BossId[] = [], sitters: readonly MobId[] = [], dawned = false): Promise<void> {
    await this.ready;
    await this.boot.bring([...regions.filter(isDen).flatMap(denSheets), ...sitters.map(bodySheet), ...(dawned ? RISE_SHEETS : [])]);
    await this.boot.bring(cast.map((id) => bossSheet(id).sheet), true);
  }

  set calm(on: boolean) {
    this.field.calm = on;
    this.battle.fx.calm = on;
  }

  set buzz(on: boolean) {
    this.field.buzz = on;
    this.battle.fx.buzz = on;
  }

  show(which: 'field' | 'battle' | 'none'): void {
    for (const key of ['field', 'battle'] as const) {
      const asleep = this.game.scene.isSleeping(key);
      if (key === which && asleep) this.game.scene.wake(key);
      if (key !== which && !asleep) this.game.scene.sleep(key);
    }
    this.fit = which === 'battle' ? (w, h, dpr) => fitBattle(w, h, dpr, this.battle.foot()) : (w, h, dpr) => fitField(w, h, dpr, this.field.sight);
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
    return this.fit(Math.max(1, this.box.clientWidth), Math.max(1, this.box.clientHeight), window.devicePixelRatio || 1);
  }

  /** 상자의 크기와 화소 밀도에 맞춘다 */
  resize(): void {
    const { width, height, zoom } = this.measure();
    const s = this.game.scale;
    if (s.width === width && s.height === height && s.zoom === zoom) return;
    s.resize(width, height);
    // 배율이 1이면 resize가 캔버스의 CSS 크기를 옛 값 그대로 둔다. setZoom은 언제나 다시 맞춘다
    s.setZoom(zoom);
  }
}
