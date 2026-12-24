import Phaser from 'phaser';
import { CLASSES } from '../data/classes';
import { MOBS } from '../data/mobs';
import { at, DIRS, dist, pathTo, stepMobs, walkable, type MobGroup } from '../core/field';
import { floorOf, stepRegen, type Run } from '../core/run';
import type { Dir, FloorId, Pt } from '../core/types';
import { fieldFrame, MOB_POSE, MOB_ROW, TILE, type Atlas } from '../assets';

export interface FieldHooks {
  onStep(): void;
  /** 몹들이 한 걸음 움직인 뒤 */
  onTick(): void;
  onTouch(g: MobGroup, ambush: boolean): void;
  onMate(): void;
  onExit(): void;
  onChest(i: number): void;
  onShrine(): void;
}

interface Walker {
  sprite: Phaser.GameObjects.Sprite;
  shadow: Phaser.GameObjects.Ellipse;
}
interface Pack {
  group: MobGroup;
  members: Walker[];
}
/** 한 걸음 동안 일행 하나가 지나가는 길 */
interface Leg {
  who: Walker;
  from: Pt;
  to: Pt;
  order: number;
}

const STEP_MS = 165;
const SETS: Record<FloorId, { top: string[]; face: string[]; base: string[]; floor: string[]; extra: string[]; backdrop: string }> = {
  meadow: { top: ['cliffTop0', 'cliffTop1'], face: ['cliffFace0', 'cliffFace1', 'cliffFace2'], base: ['cliffBase0', 'cliffBase1'], floor: ['grass0', 'grass1', 'grass2', 'grass3', 'grass4', 'grass5'], extra: ['flower0', 'flower1'], backdrop: '#2c3a1c' },
  ratden: { top: ['ctop0', 'ctop1'], face: ['cface0', 'cface1', 'cface2'], base: ['cbase0', 'cbase1', 'cbase2'], floor: ['cfloor0', 'cfloor1', 'cfloor2', 'cfloor3', 'cfloor4', 'cfloor5'], extra: [], backdrop: '#181010' },
  foxden: { top: ['dtop0', 'dtop1'], face: ['dface0', 'dface1', 'dface2'], base: ['dbase0', 'dbase1', 'dbase2'], floor: ['dfloor0', 'dfloor1', 'dfloor2', 'dfloor3', 'dfloor4', 'dfloor5'], extra: [], backdrop: '#181010' },
};
/** 무리가 뭉쳐 다니는 것처럼 보이게 하는 자리 어긋남 */
const HUDDLE = [{ x: 0, y: 0 }, { x: -10, y: -6 }, { x: 10, y: -5 }, { x: 0, y: -11 }];

const hash = (x: number, y: number): number => {
  const n = Math.imul(x * 374761393 + y * 668265263, 1274126177);
  return ((n ^ (n >>> 15)) >>> 0) / 4294967296;
};
const cx = (x: number): number => x * TILE + TILE / 2;
const feet = (y: number): number => y * TILE + TILE - 3;

export class FieldScene extends Phaser.Scene {
  private run!: Run;
  private hooks!: FieldHooks;
  private map: Phaser.GameObjects.Image | null = null;
  private mapSerial = 0;
  private stuff: Phaser.GameObjects.GameObject[] = [];
  private heroes: Walker[] = [];
  private packs: Pack[] = [];
  private chests: Phaser.GameObjects.Image[] = [];
  private mate: Walker | null = null;
  private mateMark: Phaser.GameObjects.Text | null = null;
  private marker!: Phaser.GameObjects.Graphics;
  private trail: Pt[] = [];
  private queue: Dir[] = [];
  private chase: MobGroup | null = null;
  private held: Dir | null = null;
  /** 걷는 중인 한 걸음. t는 0에서 1까지 */
  private stride: { t: number; legs: Leg[] } | null = null;
  private foot: 1 | 2 = 1;
  private frozen = true;
  private pressing = false;
  private lastAim = 0;

  constructor(private readonly atlas: Atlas) {
    super('field');
  }

  create(): void {
    this.marker = this.add.graphics().setDepth(5).setVisible(false);
    this.marker.lineStyle(1, 0xf0d870).strokeRect(2, 2, TILE - 4, TILE - 4);
    this.input.on(Phaser.Input.Events.POINTER_DOWN, (p: Phaser.Input.Pointer) => {
      this.pressing = true;
      this.aim(p, true);
    });
    this.input.on(Phaser.Input.Events.POINTER_MOVE, (p: Phaser.Input.Pointer) => {
      if (this.pressing && p.isDown && this.time.now - this.lastAim > 110) this.aim(p, false);
    });
    this.input.on(Phaser.Input.Events.POINTER_UP, () => (this.pressing = false));
    this.input.on(Phaser.Input.Events.GAME_OUT, () => (this.pressing = false));
    this.scale.on(Phaser.Scale.Events.RESIZE, this.frame, this);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.scale.off(Phaser.Scale.Events.RESIZE, this.frame, this));
  }

  // ───────── 밖에서 부르는 것 ─────────

  show(run: Run, hooks: FieldHooks): void {
    this.run = run;
    this.hooks = hooks;
    this.build();
    this.freeze(false);
  }

  freeze(on: boolean): void {
    this.frozen = on;
    this.halt();
    // 출구 칸에서 싸움이 난 경우 싸움이 끝난 뒤에 나간다
    if (!on) this.tryExit();
  }

  hold(dir: Dir | null): void {
    // 새로 누른 방향은 한 걸음만 기억해 둔다. 그림이 한 장 그려지기 전에 떼거나 걷는 도중에 쳐도 사라지지 않는다
    if (dir && dir !== this.held) {
      this.queue = [dir];
      this.chase = null;
      this.marker.setVisible(false);
    }
    this.held = dir;
  }

  /** 전투나 창이 끝난 뒤 바뀐 상태를 그림에 맞춘다 */
  sync(): void {
    const f = this.run.field;
    this.packs = this.packs.filter((p) => {
      const alive = f.groups.includes(p.group);
      if (!alive) p.members.forEach((m) => this.drop(m));
      return alive;
    });
    f.chests.forEach((c, i) => this.chests[i]?.setFrame(c.open ? 'chest1' : 'chest0'));
    if (!f.mate && this.mate) {
      this.drop(this.mate);
      this.mateMark?.destroy();
      this.mate = this.mateMark = null;
    }
    while (this.heroes.length < this.run.party.length) this.addHero(this.heroes.length);
    this.place();
  }

  /** 일행을 지금 칸에 맞춰 세운다. 성황당에서 되살아나면 모두 한 칸에 모인다 */
  private place(): void {
    this.stride = null;
    if (this.trail[0]?.x !== this.run.pos.x || this.trail[0]?.y !== this.run.pos.y) this.trail = [];
    if (this.trail.length === 0) this.trail = Array.from({ length: 5 }, () => ({ ...this.run.pos }));
    this.heroes.forEach((h, i) => this.stand(h, this.trail[i] ?? this.run.pos, i));
    this.faceAll();
  }

  // ───────── 그리기 ─────────

  private build(): void {
    this.stuff.forEach((o) => o.destroy());
    this.stuff = [];
    this.heroes = [];
    this.packs = [];
    this.chests = [];
    this.mate = this.mateMark = null;
    this.trail = [];
    this.queue = [];
    this.tweens.killAll();
    this.time.removeAllEvents();
    this.paintMap();
    const f = this.run.field;

    for (const p of f.props) {
      const animated = p.kind === 'torch' || p.kind === 'wisp';
      const o = this.add.sprite(cx(p.x), feet(p.y) + 1, 'props', animated ? `${p.kind}0` : p.kind).setOrigin(0.5, 1).setDepth(feet(p.y));
      if (animated) o.play({ key: p.kind, startFrame: Math.floor(hash(p.x, p.y) * 3) });
      if (p.kind === 'wisp') this.tweens.add({ targets: o, y: '-=5', duration: 1300, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
      this.stuff.push(o);
    }
    for (const c of f.chests) {
      const o = this.add.image(cx(c.x), feet(c.y), 'props', c.open ? 'chest1' : 'chest0').setOrigin(0.5, 1).setDepth(feet(c.y));
      this.stuff.push(o);
      this.chests.push(o);
    }
    for (const g of f.groups) this.addPack(g);
    if (f.mate) {
      this.mate = this.walker('heroes_field', fieldFrame(f.mate.cls, 'down', 0), 45 / 48);
      this.stand(this.mate, f.mate, 0);
      this.mateMark = this.add.text(cx(f.mate.x), feet(f.mate.y) - 44, CLASSES[f.mate.cls].name, { fontFamily: 'Galmuri11', fontSize: '12px', color: '#f0d870', stroke: '#181010', strokeThickness: 3 }).setOrigin(0.5, 1).setDepth(9000);
      this.stuff.push(this.mateMark);
      this.tweens.add({ targets: this.mateMark, y: '-=3', duration: 500, yoyo: true, repeat: -1 });
    }
    this.run.party.forEach((_, i) => this.addHero(i));
    this.place();

    const lead = this.heroes[0]!.sprite;
    this.cameras.main.setBackgroundColor(SETS[floorOf(this.run).id].backdrop);
    this.cameras.main.startFollow(lead, true, 1, 1, 0, 14);
    this.frame();
    this.cameras.main.fadeIn(260, 24, 16, 16);

    this.time.addEvent({ delay: floorOf(this.run).hostile ? 430 : 620, loop: true, callback: () => this.mobTick() });
  }

  /** 지도가 화면보다 작으면 가운데에 두고, 크면 밖이 보이지 않게 막는다 */
  private frame(): void {
    if (!this.run) return;
    const cam = this.cameras.main;
    const w = this.run.field.w * TILE;
    const h = this.run.field.h * TILE;
    const px = Math.max(0, Math.floor((cam.width - w) / 2));
    const py = Math.max(0, Math.floor((cam.height - h) / 2));
    cam.setBounds(-px, -py, Math.max(w, cam.width), Math.max(h, cam.height));
  }

  private paintMap(): void {
    const f = this.run.field;
    const set = SETS[floorOf(this.run).id];
    const old = this.map?.texture.key;
    this.map?.destroy();
    if (old) this.textures.remove(old);
    const key = `map-${++this.mapSerial}`;
    const tex = this.textures.createCanvas(key, f.w * TILE, f.h * TILE);
    if (!tex) throw new Error('지도 그림을 만들지 못했습니다');
    const g = tex.context;
    const src = this.textures.get('tiles').getSourceImage() as HTMLImageElement;
    const draw = (name: string, x: number, y: number): void => {
      const r = this.atlas.tiles[name];
      if (!r) throw new Error(`타일이 없습니다: ${name}`);
      g.drawImage(src, r.x, r.y, r.w, r.h, x * TILE, y * TILE, TILE, TILE);
    };
    const choose = (list: string[], x: number, y: number): string => list[Math.floor(hash(x, y) * list.length)]!;
    const wall = (x: number, y: number): boolean => y >= f.h || x < 0 || x >= f.w || y < 0 || f.wall[at(f, x, y)] === 1;

    const road = new Set<number>();
    if (floorOf(this.run).id === 'meadow' && f.exit) {
      let p = { ...f.start };
      const lay = (q: Pt): void => {
        for (const [i, j] of [[0, 0], [1, 0]] as const) if (!wall(q.x + i, q.y + j)) road.add(at(f, q.x + i, q.y + j));
      };
      lay(p);
      for (const k of pathTo(f, p, f.exit)) {
        p = { x: p.x + DIRS[k].x, y: p.y + DIRS[k].y };
        lay(p);
      }
    }
    for (let y = 0; y < f.h; y++) {
      for (let x = 0; x < f.w; x++) {
        if (wall(x, y)) {
          // 아래가 트인 벽은 두 칸 높이의 앞면을 보여 준다
          const kind = !wall(x, y + 1) ? 'base' : !wall(x, y + 2) ? 'face' : 'top';
          draw(choose(set[kind], x, y), x, y);
          continue;
        }
        if (road.has(at(f, x, y))) draw(`path${Math.floor(hash(x, y) * 4)}`, x, y);
        else if (set.extra.length > 0 && hash(y, x) < 0.07) draw(choose(set.extra, x, y), x, y);
        else draw(choose(set.floor, x, y), x, y);
        g.fillStyle = 'rgba(24,16,16,0.32)';
        if (wall(x, y - 1)) g.fillRect(x * TILE, y * TILE, TILE, 5);
        if (wall(x - 1, y)) g.fillRect(x * TILE, y * TILE, 2, TILE);
      }
    }
    tex.refresh();
    this.map = this.add.image(0, 0, key).setOrigin(0).setDepth(0);
  }

  private walker(sheet: string, frame: number, originY: number, originX = 0.5): Walker {
    const shadow = this.add.ellipse(0, 0, 18, 6, 0x181010, 0.35);
    const sprite = this.add.sprite(0, 0, sheet, frame).setOrigin(originX, originY);
    this.stuff.push(shadow, sprite);
    return { sprite, shadow };
  }

  private drop(w: Walker): void {
    this.tweens.killTweensOf([w.sprite, w.shadow]);
    w.sprite.destroy();
    w.shadow.destroy();
  }

  private stand(w: Walker, p: Pt, order: number, off: Pt = { x: 0, y: 0 }): void {
    const x = cx(p.x) + off.x;
    const y = feet(p.y) + off.y;
    this.tweens.killTweensOf([w.sprite, w.shadow]);
    this.putAt(w, x, y, order);
  }

  private putAt(w: Walker, x: number, y: number, order: number): void {
    w.sprite.setPosition(x, y).setDepth(y + 0.5 - order * 0.01);
    w.shadow.setPosition(x, y).setDepth(y - 0.5);
  }

  /** 몹이 한 칸 미끄러져 간다. 일행의 걸음은 update가 직접 옮긴다 */
  private glide(w: Walker, p: Pt, ms: number, order: number, off: Pt = { x: 0, y: 0 }): void {
    const x = cx(p.x) + off.x;
    const y = feet(p.y) + off.y;
    this.tweens.add({ targets: w.sprite, x, y, duration: ms, onUpdate: () => w.sprite.setDepth(w.sprite.y + 0.5 - order * 0.01) });
    this.tweens.add({ targets: w.shadow, x, y, duration: ms, onUpdate: () => w.shadow.setDepth(w.shadow.y - 0.5) });
  }

  private addHero(i: number): void {
    const h = this.run.party[i]!;
    this.heroes.push(this.walker('heroes_field', fieldFrame(h.cls, 'down', 0), 45 / 48));
  }

  private addPack(g: MobGroup): void {
    const members = g.mobs.map((mob, i) => {
      const w = mob === 'gumiho' ? this.walker('gumiho', 0, 91 / 96, 52 / 96) : this.walker('mobs', MOB_ROW[mob] * 5, 45 / 48);
      if (mob === 'gumiho') w.shadow.setSize(48, 12);
      this.stand(w, g, i, HUDDLE[i]);
      const base = mob === 'gumiho' ? 0 : MOB_ROW[mob] * 5;
      const breathe = (): void => {
        if (w.sprite.active && !this.tweens.isTweening(w.sprite)) w.sprite.setFrame(Number(w.sprite.frame.name) === base ? base + MOB_POSE.breathe : base);
      };
      this.time.addEvent({ delay: 420 + Math.floor(hash(g.id, i) * 260), loop: true, callback: breathe });
      return w;
    });
    if (g.boss) {
      const tag = this.add.text(cx(g.x), feet(g.y) - 76, MOBS[g.mobs[0]!].name, { fontFamily: 'Galmuri11', fontSize: '12px', color: '#e87848', stroke: '#181010', strokeThickness: 3 }).setOrigin(0.5, 1).setDepth(9000);
      this.stuff.push(tag);
    }
    this.packs.push({ group: g, members });
  }

  // ───────── 움직이기 ─────────

  private aim(p: Phaser.Input.Pointer, fresh: boolean): void {
    if (this.frozen || !this.run) return;
    this.lastAim = this.time.now;
    const w = this.cameras.main.getWorldPoint(p.x, p.y);
    const to = { x: Math.floor(w.x / TILE), y: Math.floor(w.y / TILE) };
    const f = this.run.field;
    // 캐릭터 그림은 위 칸까지 올라오므로 한 칸 아래에 있는 몹을 눌러도 알아듣게 한다
    const hit = fresh ? f.groups.find((g) => (g.x === to.x && (g.y === to.y || g.y === to.y + 1)) || (g.boss && Math.abs(g.x - to.x) <= 1 && to.y <= g.y && to.y >= g.y - 2)) : undefined;
    this.held = null;
    if (hit) {
      this.chase = hit;
      this.queue = [];
      this.mark(hit);
      return;
    }
    this.chase = null;
    const path = pathTo(f, this.run.pos, to);
    let end = { ...this.run.pos };
    for (const k of path) end = { x: end.x + DIRS[k].x, y: end.y + DIRS[k].y };
    const thing = [...f.chests.filter((c) => !c.open), ...f.props.filter((q) => q.kind === 'shrine0')].find((q) => q.x === to.x && (q.y === to.y || q.y === to.y + 1));
    if (thing && dist(end, thing) === 1) {
      const k = (Object.keys(DIRS) as Dir[]).find((d) => end.x + DIRS[d].x === thing.x && end.y + DIRS[d].y === thing.y);
      if (k) path.push(k);
    }
    this.queue = path;
    this.mark(end);
  }

  private mark(p: Pt): void {
    this.marker.setPosition(p.x * TILE, p.y * TILE).setVisible(true).setAlpha(1);
    this.tweens.killTweensOf(this.marker);
    this.tweens.add({ targets: this.marker, alpha: 0, duration: 700, onComplete: () => this.marker.setVisible(false) });
  }

  private halt(): void {
    this.queue = [];
    this.chase = null;
    this.held = null;
    this.pressing = false;
  }

  override update(_time: number, delta: number): void {
    if (!this.run || this.frozen) return;
    let spare = 0;
    if (this.stride) {
      this.stride.t += delta / STEP_MS;
      this.drawStride();
      if (this.stride.t < 1) return;
      // 남은 시간을 다음 걸음에 넘겨 걸음 사이가 끊기지 않게 한다
      spare = Math.min(0.9, this.stride.t - 1);
      this.stride = null;
      stepRegen(this.run);
      this.hooks.onStep();
      this.tryExit();
      if (this.frozen) return;
    }
    if (this.chase) this.queue = this.run.field.groups.includes(this.chase) ? pathTo(this.run.field, this.run.pos, this.chase) : [];
    if (this.held) this.queue = [];
    const dir = this.held ?? this.queue.shift();
    if (!dir) {
      this.faceAll();
      return;
    }
    this.step(dir, spare);
  }

  private drawStride(): void {
    if (!this.stride) return;
    const t = Math.min(1, this.stride.t);
    for (const l of this.stride.legs) {
      this.putAt(l.who, l.from.x + (l.to.x - l.from.x) * t, l.from.y + (l.to.y - l.from.y) * t, l.order);
      if (t > 0.55) this.pose(l.order, null, 0);
    }
  }

  private tryExit(): void {
    const { exit } = this.run.field;
    if (!exit || exit.x !== this.run.pos.x || exit.y !== this.run.pos.y) return;
    this.halt();
    this.hooks.onExit();
  }

  private step(dir: Dir, spare: number): void {
    const run = this.run;
    const f = run.field;
    const to = { x: run.pos.x + DIRS[dir].x, y: run.pos.y + DIRS[dir].y };
    run.facing = dir;
    this.pose(0, dir, 0);
    const same = (p: Pt | null): boolean => p !== null && p.x === to.x && p.y === to.y;

    const chest = f.chests.findIndex((c) => same(c));
    if (chest >= 0) {
      this.halt();
      if (!f.chests[chest]!.open) this.hooks.onChest(chest);
      return;
    }
    if (same(f.mate)) {
      this.halt();
      this.hooks.onMate();
      return;
    }
    const g = f.groups.find((o) => same(o));
    if (g) {
      this.halt();
      this.hooks.onTouch(g, !g.boss && !g.chasing && g.dir === dir);
      return;
    }
    if (!walkable(f, to.x, to.y)) {
      const held = this.held;
      this.queue = [];
      if (f.props.some((p) => p.kind === 'shrine0' && same(p))) {
        this.halt();
        this.hooks.onShrine();
      } else this.held = held;
      return;
    }

    run.pos = to;
    this.trail.unshift({ ...to });
    this.trail.length = Math.min(this.trail.length, 6);
    this.foot = this.foot === 1 ? 2 : 1;
    const legs: Leg[] = [];
    this.heroes.forEach((who, i) => {
      const p = this.trail[i] ?? to;
      const prev = this.trail[i + 1] ?? p;
      if (i > 0 && p.x === prev.x && p.y === prev.y) return;
      const d = i === 0 ? dir : ((Object.keys(DIRS) as Dir[]).find((k) => prev.x + DIRS[k].x === p.x && prev.y + DIRS[k].y === p.y) ?? dir);
      this.pose(i, d, this.foot);
      legs.push({ who, from: { x: cx(prev.x), y: feet(prev.y) }, to: { x: cx(p.x), y: feet(p.y) }, order: i });
    });
    this.stride = { t: spare, legs };
    this.drawStride();
  }

  private pose(i: number, dir: Dir | null, step: 0 | 1 | 2): void {
    const h = this.run.party[i];
    const s = this.heroes[i]?.sprite;
    if (!h || !s) return;
    const d = dir ?? (s.getData('dir') as Dir | undefined) ?? 'down';
    s.setData('dir', d).setFrame(fieldFrame(h.cls, d, step)).setFlipX(d === 'left');
  }

  private faceAll(): void {
    this.heroes.forEach((_, i) => this.pose(i, i === 0 ? this.run.facing : null, 0));
  }

  private mobTick(): void {
    if (this.frozen || !this.run) return;
    const before = new Map(this.packs.map((p) => [p, { x: p.group.x, y: p.group.y }]));
    const hostile = floorOf(this.run).hostile;
    const hit = stepMobs(this.run.rng, this.run.field, this.run.pos, hostile);
    for (const p of this.packs) {
      const was = before.get(p)!;
      const g = p.group;
      if (was.x === g.x && was.y === g.y) continue;
      p.members.forEach((m, i) => {
        const mob = g.mobs[i]!;
        if (mob !== 'gumiho') m.sprite.setFrame(MOB_ROW[mob] * 5 + MOB_POSE.move);
        if (g.x !== was.x) m.sprite.setFlipX(g.x > was.x);
        this.glide(m, g, hostile ? 300 : 380, i, HUDDLE[i]);
      });
    }
    this.hooks.onTick();
    if (hit) {
      this.halt();
      this.hooks.onTouch(hit, false);
    }
  }
}
