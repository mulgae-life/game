import Phaser from 'phaser';
import { ATLAS, assetUrl, BACKDROP, costume, denSheets, RISE_SHEETS, type Piece } from '../assets';
import { ALL_DENS } from '../data/dens';
import { PROP_LOOKS } from './props';

const sheetsOf = (kind: 'tiles' | 'props' | 'icons' | 'fx'): string[] => [...new Set(Object.values(ATLAS[kind]).map((p: Piece) => p.sheet))];

/** 받지 못한 그림을 다시 부탁하기까지 쉬는 시간(ms). 연결이 돌아오면 바로 부탁한다 */
const RETRY_MS = 3000;
/** 없어도 되는 그림은 대답을 이만큼(ms) 기다리고, 한 번만 더 부탁해 보고 그만둔다 */
const SPARE = { timeout: 4000, retries: 1 };

/** 그림을 받아 프레임과 애니메이션을 등록한다. 다 받은 뒤에도 남아 있다가 곁 사냥터의 그림을 받아 온다 */
export class BootScene extends Phaser.Scene {
  /** 그림마다 그것을 부탁하는 일 */
  private readonly asks = new Map<string, () => void>();
  /** 지금 받는 묶음 */
  private batch: string[] = [];
  /** 맨 나중에 부탁한 묶음. 한 묶음을 다 받아야 다음 것을 받는다 */
  private last: Promise<void> = Promise.resolve();

  constructor(
    private readonly onProgress: (share: number, cut: boolean) => void,
    private readonly ready: () => void,
    private readonly fail: (e: unknown) => void,
  ) {
    super('boot');
  }

  create(): void {
    this.load.on(Phaser.Loader.Events.FILE_COMPLETE, () => this.tell(false));
    this.list();
    const later = new Set([...RISE_SHEETS, ...ALL_DENS.flatMap(denSheets)]);
    this.bring([...this.asks.keys()].filter((n) => !later.has(n))).then(() => {
      this.glow();
      this.ready();
    }).catch(this.fail);
  }

  /** 받을 수 있는 그림을 모두 적어 둔다 */
  private list(): void {
    const image = (n: string): unknown => this.asks.set(n, () => this.load.image(n, assetUrl(`${n}.png`)));
    for (const kind of ['tiles', 'props', 'icons', 'fx'] as const) for (const n of sheetsOf(kind)) image(n);
    for (const n of [...Object.values(BACKDROP), 'bg_town']) image(n);
    const sheet = (n: string, frameWidth: number, frameHeight: number): unknown => this.asks.set(n, () => this.load.spritesheet(n, assetUrl(`${n}.png`), { frameWidth, frameHeight }));
    for (const dress of [0, 1, 2, 3] as const) {
      sheet(costume('heroes_field', dress), 48, 48);
      sheet(costume('heroes_battle', dress), 64, 64);
    }
    for (const n of ['npcs', 'users', 'mini']) sheet(n, 48, 48);
    // 먼저 그린 몹 일곱은 한 장에 모여 있어 한 번만 받는다
    for (const m of new Map(Object.values(ATLAS.mobs).map((x) => [x.sheet, x])).values()) sheet(m.sheet, m.fw, m.fh);
    for (const b of Object.values(ATLAS.bosses)) sheet(b.sheet, b.fw, b.fh);
  }

  /** 이 그림들을 받는다. 이미 받았으면 곧바로 끝난다. spare는 없어도 이어 갈 수 있는 그림이라 오지 않으면 그만둔다 */
  bring(names: string[], spare = false): Promise<void> {
    const job = this.last.then(() => this.fill(names, spare));
    this.last = job.catch(() => undefined);
    return job;
  }

  private missing(): string[] {
    return this.batch.filter((n) => !this.textures.exists(n));
  }

  private tell(cut: boolean): void {
    this.onProgress(1 - this.missing().length / this.batch.length, cut);
  }

  /** 지하철처럼 잠깐 끊긴 회선에서 멈추지 않게, 빠진 그림이 없을 때까지 다시 받는다 */
  private async fill(names: string[], spare: boolean): Promise<void> {
    this.batch = names.filter((n) => !this.textures.exists(n));
    if (this.batch.length === 0) return;
    const { maxRetries } = this.load;
    if (spare) {
      this.load.xhr.timeout = SPARE.timeout;
      this.load.maxRetries = SPARE.retries;
    }
    for (let left = this.batch; left.length > 0; ) {
      this.tell(false);
      await new Promise<void>((ok) => {
        this.load.once(Phaser.Loader.Events.COMPLETE, () => ok());
        for (const n of left) this.asks.get(n)!();
        this.load.start();
      });
      left = this.missing();
      if (left.length === 0 || spare) break;
      this.tell(true);
      await new Promise<void>((ok) => {
        const timer = setTimeout(ok, RETRY_MS);
        window.addEventListener('online', () => {
          clearTimeout(timer);
          ok();
        }, { once: true });
      });
    }
    this.load.xhr.timeout = 0;
    this.load.maxRetries = maxRetries;
    this.register(new Set(this.batch.filter((n) => this.textures.exists(n))));
  }

  /** 새로 받은 그림에서 오려 쓸 자리와 움직임을 적어 둔다 */
  private register(fresh: ReadonlySet<string>): void {
    for (const kind of ['props', 'icons'] as const) for (const [name, r] of Object.entries(ATLAS[kind])) if (fresh.has(r.sheet)) this.textures.get(r.sheet).add(name, 0, r.x, r.y, r.w, r.h);
    for (const [name, r] of Object.entries(ATLAS.fx)) {
      if (!fresh.has(r.sheet)) continue;
      const t = this.textures.get(r.sheet);
      const frames = Array.from({ length: r.frames }, (_, i) => {
        t.add(`${name}:${i}`, 0, r.x + r.w * i, r.y, r.w, r.h);
        return { key: r.sheet, frame: `${name}:${i}` };
      });
      this.anims.create({ key: `fx:${name}`, frames, frameRate: r.fps });
    }
    for (const [name, look] of Object.entries(PROP_LOOKS)) {
      const moves = look?.moves;
      if (!moves) continue;
      const first = ATLAS.props[`${name}0`];
      if (!first) throw new Error(`움직이는 소품의 그림이 없습니다: ${name}`);
      if (!fresh.has(first.sheet)) continue;
      this.anims.create({ key: name, frames: moves.order.map((i) => ({ key: first.sheet, frame: `${name}${i}` })), frameRate: moves.fps, repeat: -1, repeatDelay: moves.rest ?? 0 });
    }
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
