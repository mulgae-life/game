import Phaser from 'phaser';
import { ATLAS, bossSheet, costume, fieldFrame, MOB_POSE, TILE } from '../assets';
import { at, covered, detour, DIRS, dist, endOf, pathTo, pursue, stepMobs, walkable, type Field, type MobGroup, type Prop } from '../core/field';
import { cleared, folkOf, lastNight, regionOf, stepRegen, type Run } from '../core/run';
import { nightOf } from '../core/story';
import { placeAt, type Folk } from '../core/town';
import type { BossId, Dir, MobId, Pt } from '../core/types';
import { CLASSES } from '../data/classes';
import { MOBS } from '../data/mobs';
import type { Emote, Speaker } from '../data/story/step';
import { PLACES, type Place } from '../data/town';
import { stack } from '../fonts';
import { Actor } from './Actor';
import { Air } from './Air';
import { bossTexture, LIVING } from './BootScene';
import { breathOf, folkLook, mobLook, NAME_COLOR } from './looks';
import { Rift } from './Rift';
import type { Cue } from './Stage';
import { thump } from './thump';
import { fieldTile, hash, LOOKS, roadOf, TOWN_BACKDROP, townTile, type Tile } from './ground';

export interface FieldHooks {
  onStep(): void;
  /** 몹들이 한 걸음 움직인 뒤 */
  onTick(): void;
  onTouch(g: MobGroup, ambush: boolean): void;
  onMate(): void;
  onExit(): void;
  /** 만나야 할 사람을 두고 다음 층으로 가려 할 때 */
  onLocked(): void;
  onChest(i: number): void;
  onShrine(): void;
  /** 샘, 돌탑, 쪽지, 떠돌이 장수 */
  onSpot(i: number): void;
  onPlace(p: Place): void;
  onFolk(f: Folk): void;
  /** 가까이 있는 마을의 장소. 없으면 null */
  onNear(p: Place | null): void;
}

interface Pack {
  group: MobGroup;
  members: Actor[];
}
/** 한 걸음 동안 일행 하나가 지나가는 길 */
interface Leg {
  who: Actor;
  from: Pt;
  to: Pt;
  order: number;
}
/** 앞을 가리는 키 큰 소품. 뒤에 사람이 서면 옅어진다 */
interface Tall {
  sprite: Phaser.GameObjects.Sprite;
  left: number;
  right: number;
  top: number;
  foot: number;
}
type Guest = BossId | 'dragon' | 'small';

const STEP_MS = 165;
/** 무리가 뭉쳐 다니되 저마다 무엇인지 보이게 하는 자리 어긋남. 두 마리면 좌우로 나눈다 */
const HUDDLE = [{ x: 0, y: 0 }, { x: -16, y: -7 }, { x: 16, y: -6 }, { x: 0, y: -15 }];
const PAIR = [{ x: -8, y: 0 }, { x: 9, y: -5 }];
const huddle = (g: MobGroup, i: number): Pt => (g.mobs.length === 2 && !g.boss ? PAIR : HUDDLE)[i]!;
/** 한 칸 옮길 때 뛰는 높이. 적지 않은 것은 2, 떠다니는 것은 0 */
const BOUNCE: Partial<Record<MobId, number>> = { squirrel: 5, rabbit: 5, xsquirrel: 5, onefoot: 6, broom: 5, pheasant: 3, bat: 0, xbat: 0, dokbul: 0, snake: 0, maiden: 0, egg: 0, shade: 0, drowned: 0, crab: 1, turtle: 0 };
/** 물 위에 뜨거나 바닥에 깔려 사람보다 아래에 그리는 소품 */
const FLAT = new Set(['lily0', 'lily1', 'lotus0', 'lotus1', 'bubble']);
/** 불빛이 번지는 소품과 그 높이 */
const LIT: Record<string, number> = { torch: 36, lamp: 36, lantern: 32, dokfire: 14, wisp: 14, cursor: 0 };

const cx = (x: number): number => x * TILE + TILE / 2;
const feet = (y: number): number => y * TILE + TILE - 3;
const same = (a: Pt | null, b: Pt): boolean => a !== null && a.x === b.x && a.y === b.y;

export class FieldScene extends Phaser.Scene {
  private run!: Run;
  private hooks!: FieldHooks;
  private map: Phaser.GameObjects.Image[] = [];
  private mapSerial = 0;
  private stuff: Phaser.GameObjects.GameObject[] = [];
  private heroes: Actor[] = [];
  private pet: Actor | null = null;
  private packs: Pack[] = [];
  private chests: Phaser.GameObjects.Image[] = [];
  private spots: (Phaser.GameObjects.Sprite | null)[] = [];
  private folk: { who: Folk; actor: Actor; base: number }[] = [];
  private mate: Actor | null = null;
  /** 이야기 장면 동안 잠깐 서 있는 것 */
  private guest: { id: Guest; actor: Actor } | null = null;
  private talls: Tall[] = [];
  private marker!: Phaser.GameObjects.Graphics;
  private air!: Air;
  private tint!: Phaser.GameObjects.Rectangle;
  private trail: Pt[] = [];
  private queue: Dir[] = [];
  /** 눌러 둔 칸. thing은 다 가서 부딪힐 것 */
  private aimed: { to: Pt; thing: Pt | null } | null = null;
  private chase: MobGroup | null = null;
  /** 눌러 둔 마을의 장소. 다 걸어가면 들른다 */
  private goal: Place | null = null;
  private held: Dir | null = null;
  /** 걷는 중인 한 걸음. t는 0에서 1까지 */
  private stride: { t: number; legs: Leg[] } | null = null;
  private foot: 1 | 2 = 1;
  private frozen = true;
  private pressing = false;
  private lastAim = 0;
  /** 말하는 사람을 비추느라 화면이 주인공을 떠나 있는지 */
  private strayed = false;
  /** 대화 상자가 덮은 높이만큼 지도를 올린 정도와 올리려는 정도 */
  private raised = 0;
  private liftTo = 0;
  private lifting: Phaser.Tweens.Tween | null = null;
  /** 불빛. 자정이 다가오면 하나씩 꺼진다 */
  private lamps: Phaser.GameObjects.Image[] = [];
  /** 마을의 바탕 빛깔 */
  private hue = 0xffffff;
  /** 북쪽 하늘에 열린 하늘문 */
  private rift: Rift | null = null;
  /** 머리 위에 떠 있는 잡담. 한 번에 하나만 띄운다 */
  private bubble: Phaser.GameObjects.GameObject[] = [];
  calm = false;
  buzz = false;

  constructor(private readonly sfx: (name: string, o?: Cue) => void) {
    super('field');
  }

  create(): void {
    this.marker = this.add.graphics().setDepth(5).setVisible(false);
    this.marker.lineStyle(1, 0xf0d870).strokeRect(2, 2, TILE - 4, TILE - 4);
    this.tint = this.add.rectangle(0, 0, 10, 10, 0xffffff).setOrigin(0).setScrollFactor(0).setDepth(8000).setBlendMode(Phaser.BlendModes.MULTIPLY).setVisible(false);
    this.air = new Air(this.add.graphics().setScrollFactor(0).setDepth(8500), () => ({ w: this.scale.width, h: this.scale.height }));
    this.input.on(Phaser.Input.Events.POINTER_DOWN, (p: Phaser.Input.Pointer) => {
      this.pressing = true;
      this.aim(p, true);
    });
    this.input.on(Phaser.Input.Events.POINTER_MOVE, (p: Phaser.Input.Pointer) => {
      if (this.pressing && p.isDown && this.time.now - this.lastAim > 110) this.aim(p, false);
      if (!p.wasTouch) this.point(!this.frozen && this.touchable(p));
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
    // 들어서는 장면이 끝난 뒤에 부르는 쪽이 풀어 준다
    this.freeze(true);
  }

  freeze(on: boolean): void {
    this.frozen = on;
    this.halt();
    if (on) return this.point(false);
    this.lookAround();
    // 출구 칸에서 싸움이 난 경우 싸움이 끝난 뒤에 나간다
    this.tryExit();
  }

  hold(dir: Dir | null): void {
    // 새로 누른 방향은 한 걸음만 기억해 둔다. 그림이 한 장 그려지기 전에 떼거나 걷는 도중에 쳐도 사라지지 않는다
    if (dir && dir !== this.held) {
      this.queue = [dir];
      this.chase = this.goal = this.aimed = null;
      this.marker.setVisible(false);
    }
    this.held = dir;
  }

  /** 전투나 창이 끝난 뒤 바뀐 상태를 그림에 맞춘다 */
  sync(): void {
    const f = this.run.field;
    this.packs = this.packs.filter((p) => {
      const alive = f.groups.includes(p.group);
      if (!alive) p.members.forEach((m) => m.destroy());
      return alive;
    });
    // 상자에서 나온 무리에게서 달아났으면 상자 앞에 서 있다
    for (const g of f.groups) if (!this.packs.some((p) => p.group === g)) this.addPack(g);
    f.chests.forEach((c, i) => this.chests[i]?.setFrame(c.open ? 'chest1' : 'chest0'));
    f.spots.forEach((s, i) => {
      const o = this.spots[i];
      if (!o || !s.used) return;
      if (s.kind === 'note') {
        o.destroy();
        this.spots[i] = null;
      } else if (s.kind === 'cairn') o.setFrame('cairn1');
      else if (s.kind === 'spring') o.stop().setFrame('spring0').setTint(0x9090a8);
    });
    if (!f.mate && this.mate) {
      this.mate.destroy();
      this.mate = null;
    }
    while (this.heroes.length < this.run.party.length) this.addHero(this.heroes.length);
    this.place();
  }

  /** 그 사람이 지금 지도에 서 있는 그림 */
  private find(who: Speaker): Actor | null {
    if (who === 'me') return this.heroes[0] ?? null;
    if (this.guest?.id === who) return this.guest.actor;
    const i = this.run.party.findIndex((h, n) => n > 0 && h.cls === who);
    if (i > 0) return this.heroes[i] ?? null;
    if (this.mate && this.run.field.mate?.cls === who) return this.mate;
    const f = this.folk.find((x) => x.who.id === who || (who === 'gm' && x.who.id === 'v3'));
    if (f) return f.actor;
    return this.packs.find((p) => p.group.boss && p.group.mobs[0] === who)?.members[0] ?? null;
  }

  /** 말하는 사람을 돋보이게 한다. 화면 밖에 있으면 그쪽을 비추고, null이면 주인공에게 돌아온다 */
  hop(who: Speaker | null): void {
    const cam = this.cameras.main;
    const a = who ? this.find(who) : null;
    if (a) {
      a.hop();
      const v = cam.worldView;
      if (a.x > v.x + 24 && a.x < v.right - 24 && a.y > v.y + 40 && a.y < v.bottom - 12 - this.raised) return;
      cam.stopFollow().pan(a.x, a.y - this.sink, 320, 'Sine.easeInOut', true);
      this.strayed = true;
    } else if (!who && this.strayed) {
      this.strayed = false;
      const me = this.heroes[0]!;
      // 돌아오는 동안 걸어도 끝나는 순간에 튀지 않게 닿을 곳을 주인공에게 맞춰 옮긴다
      cam.pan(me.x, me.y - this.sink, 260, 'Sine.easeInOut', true, (_c: unknown, done: number) => (done === 1 ? this.track() : cam.panEffect.destination.set(me.x, me.y - this.sink)));
    }
  }

  /** 크게 보여 줄 것을 화면 한가운데에 놓는다. 장면이 끝나면 주인공에게 돌아온다 */
  private async lookAt(x: number, y: number, ms: number): Promise<void> {
    this.strayed = true;
    this.cameras.main.stopFollow().pan(x, y + Math.floor(this.raised / 2), ms, 'Sine.easeInOut', true);
    await this.wait(ms + 30);
  }

  private track(): void {
    this.cameras.main.startFollow(this.heroes[0]!.sprite, true, 1, 1, 0, this.sink);
  }

  /** 발끝에서 화면 가운데까지의 높이. 아래쪽이 가려지면 남은 자리의 가운데로 올린다 */
  private get sink(): number {
    return 14 - Math.floor(this.raised / 2);
  }

  /** 대화 상자가 아래쪽을 덮으면 그만큼 지도를 올려 사람이 가리지 않게 한다. px는 CSS 픽셀 */
  lift(px: number): void {
    const to = Math.round(px / this.scale.zoom);
    if (to === this.liftTo) return;
    this.liftTo = to;
    this.lifting?.stop();
    this.lifting = this.tweens.addCounter({
      from: this.raised, to, duration: 220, ease: 'Sine.easeInOut',
      onUpdate: (t) => {
        this.raised = Math.round(t.getValue() ?? to);
        this.frame();
        this.cameras.main.setFollowOffset(0, this.sink);
      },
    });
  }

  emote(who: Speaker, kind: Emote): void {
    const a = this.find(who);
    if (!a) return;
    this.sfx(kind === 'heart' ? 'heal' : 'ok', { rate: kind === 'alert' ? 1.4 : 1 });
    this.fx(kind, a.x, a.y - a.tall - 8);
  }

  /** 머리 위에 떠오르는 말. 마을에서 이용자들이 떠든다 */
  chatter(id: string, text: string): boolean {
    const f = this.folk.find((x) => x.who.id === id);
    if (!f || !this.cameras.main.worldView.contains(f.actor.x, f.actor.y - 20)) return false;
    this.hushed();
    f.actor.sprite.setFrame(f.base + (f.actor.sprite.texture.key === 'users' || f.actor.sprite.texture.key === 'npcs' ? 2 : 0));
    this.bubble = this.speech(f.actor, text);
    const mine = this.bubble;
    this.time.delayedCall(2600, () => this.bubble === mine && this.hushed());
    return true;
  }

  /** 한 사람이 폴짝 뛰며 외친다 */
  shoutOut(who: Speaker, text: string, ms = 900): void {
    const a = this.find(who);
    if (a) this.cry(a, text, ms);
  }

  /** 화면에 보이는 사람 가운데 n명이 함께 외친다 */
  chorus(text: string, n: number): void {
    const view = this.cameras.main.worldView;
    const near = this.folk.filter((f) => f.who.kind !== 'npc' && view.contains(f.actor.x, f.actor.y - f.actor.tall));
    for (const f of Phaser.Utils.Array.Shuffle(near).slice(0, n)) this.cry(f.actor, text, 860);
  }

  private cry(a: Actor, text: string, ms: number): void {
    a.hop();
    const drawn = this.speech(a, text);
    this.time.delayedCall(ms, () => drawn.forEach((o) => o.destroy()));
  }

  private speech(a: Actor, text: string): Phaser.GameObjects.GameObject[] {
    const t = this.add.text(0, 0, text, { fontFamily: stack('Galmuri9'), fontSize: '10px', color: '#181010' }).setDepth(9101);
    const w = t.width + 8;
    const h = t.height + 4;
    const view = this.cameras.main.worldView;
    const tip = Math.round(a.x);
    const x = Math.round(Phaser.Math.Clamp(a.x - w / 2, view.x + 3, Math.max(view.x + 3, view.right - w - 3)));
    const y = Math.round(a.y - a.tall - h - 14);
    const g = this.add.graphics().setDepth(9100);
    g.fillStyle(0x181010).fillRect(x - 1, y, w + 2, h).fillRect(x, y - 1, w, h + 2).fillTriangle(tip - 4, y + h, tip + 4, y + h, tip, y + h + 5);
    g.fillStyle(0xf0e8d8).fillRect(x, y, w, h).fillTriangle(tip - 2, y + h - 1, tip + 2, y + h - 1, tip, y + h + 2);
    t.setPosition(x + 4, y + 2);
    return [g, t];
  }

  private hushed(): void {
    this.bubble.forEach((o) => o.destroy());
    this.bubble = [];
  }

  /** 이야기에 나오는 주인을 잠깐 세운다 */
  invite(id: Guest, p: Pt): void {
    this.dismiss();
    if (id === 'small') this.guest = { id, actor: new Actor(this, { sheet: 'mini', frame: 0, oy: 45 / 48, shadow: 18 }) };
    else {
      const b = bossSheet(id);
      this.guest = { id, actor: new Actor(this, { sheet: bossTexture(id), frame: b.rows[0]!.idle ?? 0, ox: b.ox / b.fw, oy: b.oy / b.fh, shadow: Math.round(b.fw * 0.5) }) };
      this.guest.actor.tall = b.tall;
    }
    this.guest.actor.put(cx(p.x), feet(p.y));
  }

  dismiss(poof = false): void {
    if (!this.guest) return;
    if (poof) this.fx('poof', this.guest.actor.x, this.guest.actor.y - 16);
    this.guest.actor.destroy();
    this.guest = null;
  }

  /** 이무기가 용의 모습을 드러낸다 */
  async rise(): Promise<void> {
    if (!this.guest) return;
    const { x, y, tall } = this.guest.actor;
    await this.lookAt(x, y - tall / 2, 420);
    // 늪의 물이 거꾸로 솟는다
    this.air.reverse(this.calm ? 0 : 5200);
    for (let i = 0; i < 6; i++) this.time.delayedCall(i * 120, () => this.fx('splash', x + (i % 2 ? 1 : -1) * (14 + i * 9), y - 24));
    this.shake(700, 0.008);
    await this.wait(this.calm ? 200 : 760);
    this.flash(620);
    this.invite('dragon', { x: Math.round((x - TILE / 2) / TILE), y: Math.round((y - TILE + 3) / TILE) });
    await this.wait(1100);
  }

  /** 용이 구름 위로 날아오른다. 처음 잠깐은 눈으로 좇는다 */
  async fly(): Promise<void> {
    if (!this.guest) return;
    const { sprite } = this.guest.actor;
    sprite.setFrame(bossSheet('dragon').rows[0]!.fly ?? 0);
    this.shake(600, 0.01);
    this.cameras.main.stopFollow().pan(sprite.x - 20, sprite.y - this.scale.height * 0.7, this.calm ? 0 : 1300, 'Quad.easeIn', true);
    this.strayed = true;
    await new Promise<void>((ok) => this.tweens.add({ targets: sprite, y: sprite.y - this.scale.height * 1.5 - 80, x: sprite.x - 70, duration: this.calm ? 600 : 1900, ease: 'Quad.easeIn', onComplete: () => ok() }));
    this.dismiss();
    this.flash(260);
  }

  /** 모인 사람들을 훑어본다. 나무 꼭대기에서 광장을 가로질러 간다 */
  async sweep(): Promise<void> {
    if (this.calm) return;
    const tree = PLACES.find((p) => p.id === 'willow')!.stand;
    const y = feet(tree.y);
    await this.lookAt(cx(tree.x), y - TILE * 6, 700);
    await this.lookAt(cx(tree.x - 9), y - TILE, 1000);
    await this.lookAt(cx(tree.x + 8), y - TILE, 1700);
    await this.wait(250);
  }

  /** 불빛을 하나씩 끄고 그만큼 어둡게 한다. share는 꺼진 정도(0~1) */
  dim(share: number): void {
    this.lamps.forEach((g, i) => {
      if (i >= this.lamps.length * share || !g.active) return;
      this.tweens.killTweensOf(g);
      this.tweens.add({ targets: g, alpha: 0, duration: 260 });
    });
    const at = (shift: number, low: number): number => Math.round(((this.hue >> shift) & 255) * (1 - share) + low * share);
    this.tint.setFillStyle(Phaser.Display.Color.GetColor(at(16, 74), at(8, 78), at(0, 128))).setVisible(true);
  }

  /** 북쪽 하늘이 네모난 칸으로 갈라진다 */
  async tear(): Promise<void> {
    const gate = PLACES.find((p) => p.id === 'gate')!.stand;
    await this.lookAt(cx(gate.x), feet(gate.y) - TILE * 4, 520);
    const rift = this.addRift(0);
    this.shake(1500, 0.006);
    await new Promise<void>((ok) => this.tweens.addCounter({ from: 0, to: 1, duration: this.calm ? 300 : 1700, ease: 'Quad.easeIn', onUpdate: (t) => rift.widen(t.getValue() ?? 1), onComplete: () => ok() }));
    this.flash(300);
    await this.wait(500);
  }

  private addRift(open: number): Rift {
    const gate = PLACES.find((p) => p.id === 'gate')!.stand;
    // 성벽과 숲은 떨어져 나가고 성문은 그 앞에 남는다
    const g = this.add.graphics().setDepth(feet(gate.y - 1) - 4);
    this.stuff.push(g);
    this.rift = new Rift(g, cx(gate.x) - 4, feet(gate.y - 1) - TILE * 3, open);
    return this.rift;
  }

  /** 불가살이가 쇠붙이를 다 뱉고 작아진다 */
  async shrink(): Promise<void> {
    if (!this.guest) return;
    const p = { x: Math.round((this.guest.actor.x - TILE / 2) / TILE), y: Math.round((this.guest.actor.y - TILE + 3) / TILE) };
    await this.lookAt(this.guest.actor.x, this.guest.actor.y - 40, 420);
    for (let i = 0; i < 5; i++) this.time.delayedCall(i * 90, () => this.fx('coins', cx(p.x) + (i - 2) * 16, feet(p.y) - 20));
    this.sfx('iron');
    await this.wait(500);
    this.flash(300);
    this.invite('small', p);
    this.fx('poof', cx(p.x), feet(p.y) - 14);
    this.guest.actor.sprite.setFrame(4);
    await this.wait(400);
  }

  shake(ms: number, strength: number): void {
    if (this.calm) return;
    this.cameras.main.shake(ms, strength);
    if (this.buzz) thump(strength);
  }

  flash(ms: number): void {
    if (!this.calm) this.cameras.main.flash(ms, 240, 232, 216);
  }

  private wait(ms: number): Promise<void> {
    return new Promise((ok) => this.time.delayedCall(ms, ok));
  }

  fx(name: string, x: number, y: number): void {
    const strip = ATLAS.fx[name];
    if (!strip) throw new Error(`효과가 없습니다: ${name}`);
    const s = this.add.sprite(x, y, strip.sheet, `${name}:0`).setDepth(9200);
    s.play(`fx:${name}`).once(Phaser.Animations.Events.ANIMATION_COMPLETE, () => s.destroy());
  }

  /** 일행 모두에게 효과를 띄운다. 샘과 성황당에서 쓴다 */
  bless(name: string): void {
    for (const h of this.heroes) this.fx(name, h.x, h.y - 28);
  }

  // ───────── 그리기 ─────────

  private get town(): boolean {
    return this.run.place === 'town';
  }

  private build(): void {
    this.stuff.forEach((o) => o.destroy());
    for (const a of [...this.heroes, ...this.packs.flatMap((p) => p.members), ...this.folk.map((f) => f.actor), this.mate, this.pet]) a?.destroy();
    this.dismiss();
    this.hushed();
    this.stuff = [];
    this.lamps = [];
    this.rift = null;
    this.heroes = [];
    this.packs = [];
    this.chests = [];
    this.spots = [];
    this.folk = [];
    this.talls = [];
    this.mate = this.pet = null;
    this.trail = [];
    this.queue = [];
    this.stride = null;
    this.goal = this.aimed = null;
    this.tweens.killAll();
    this.time.removeAllEvents();
    this.marker.setVisible(false);
    // 지도를 올리거나 내리던 중이었으면 다 옮긴 것으로 친다
    this.lifting = null;
    this.raised = this.liftTo;
    const f = this.run.field;
    const region = regionOf(this.run).id;
    this.paintMap(f);
    for (const p of f.props) this.addProp(p);
    for (const c of f.chests) this.chests.push(this.thing(c.open ? 'chest1' : 'chest0', c));
    for (const s of f.spots) this.spots.push(this.addSpot(s.kind, s, s.used));
    for (const g of f.groups) this.addPack(g);
    if (this.town) for (const who of folkOf(this.run)) this.addFolk(who);
    if (f.mate) {
      this.mate = new Actor(this, { sheet: 'heroes_field', frame: fieldFrame(f.mate.cls, 'down', 0), oy: 45 / 48 });
      this.mate.put(cx(f.mate.x), feet(f.mate.y));
      this.mate.name(CLASSES[f.mate.cls].nick, NAME_COLOR.npc);
      this.time.addEvent({ delay: 2600, startAt: 1800, loop: true, callback: () => this.mate && !this.frozen && this.fx('alert', this.mate.x, this.mate.y - 58) });
    }
    this.run.party.forEach((_, i) => this.addHero(i));
    if (this.run.loop > 0 || cleared(this.run)) this.pet = new Actor(this, { sheet: 'mini', frame: 0, oy: 45 / 48, shadow: 14 });
    this.place();
    this.light();
    if (this.town && lastNight(this.run) && !cleared(this.run)) this.addRift(1);
    this.air.set(this.town ? (nightOf(this.run) > 0.2 ? 'night' : 'day') : region, this.calm);

    const cam = this.cameras.main;
    cam.setBackgroundColor(this.town ? TOWN_BACKDROP : LOOKS[region].backdrop);
    cam.panEffect.reset();
    this.strayed = false;
    this.track();
    this.frame();
    cam.fadeIn(260, 24, 16, 16);

    if (f.groups.length > 0) this.time.addEvent({ delay: regionOf(this.run).hostile ? 430 : 620, loop: true, callback: () => this.mobTick() });
  }

  /** 해 질 녘과 밤의 빛깔. 마을은 이야기가 나아갈수록 어두워지고 등불이 밝아진다 */
  private light(): void {
    const { run } = this;
    const night = this.town ? nightOf(run) : -1;
    let color = 0xffffff;
    if (this.town && night >= 0) color = Phaser.Display.Color.GetColor(...(night < 0.3 ? ([255, 226, 190] as const) : ([Math.round(214 - 84 * night), Math.round(206 - 66 * night), Math.round(226 - 26 * night)] as const)));
    else if (!this.town && run.loop === 0 && regionOf(run).id === 'meadow') color = 0xffe0b8;
    this.hue = color;
    this.tint.setFillStyle(color).setVisible(color !== 0xffffff);
    const glow = this.town ? Math.max(0, night) : ['ratden', 'foxden', 'goblin', 'haunt'].includes(regionOf(run).id) ? 0.8 : 0;
    if (glow < 0.2) return;
    for (const p of run.field.props) {
      const kind = p.kind.replace(/\d$/, '');
      const up = LIT[kind];
      if (up === undefined || up === 0) continue;
      const g = this.add.image(Math.round(p.x * TILE + TILE / 2), feet(p.y) - up, 'glow').setBlendMode(Phaser.BlendModes.ADD).setDepth(8100).setAlpha(glow);
      if (kind === 'dokfire' || kind === 'wisp') g.setTint(0x70b0e0);
      this.stuff.push(g);
      this.lamps.push(g);
      if (!this.calm) this.tweens.add({ targets: g, alpha: glow * 0.75, duration: 700 + Math.floor(hash(Math.round(p.x), Math.round(p.y)) * 500), yoyo: true, repeat: -1 });
    }
    if (!this.town) return;
    // 창호지에 비치는 불빛
    for (const [x, y] of [[5, 7], [25, 7.4], [5, 13], [26, 13]] as const) {
      const g = this.add.image(x * TILE + 12, y * TILE + 8, 'glow').setBlendMode(Phaser.BlendModes.ADD).setDepth(8100).setAlpha(glow * 0.8);
      this.stuff.push(g);
      this.lamps.push(g);
    }
  }

  /** 지도가 화면보다 작으면 가운데에 두고, 크면 밖이 보이지 않게 막는다 */
  private frame(): void {
    if (!this.run) return;
    const cam = this.cameras.main;
    this.tint.setSize(cam.width, cam.height);
    const w = this.run.field.w * TILE;
    const h = this.run.field.h * TILE;
    const px = Math.max(0, Math.floor((cam.width - w) / 2));
    const py = Math.max(0, Math.floor((cam.height - h) / 2));
    cam.setBounds(-px, -py, Math.max(w, cam.width), Math.max(h, cam.height) + this.raised);
  }

  private paintMap(f: Field): void {
    for (const m of this.map) {
      const { key } = m.texture;
      m.destroy();
      this.textures.remove(key);
    }
    const region = regionOf(this.run).id;
    const boss = f.groups.find((g) => g.boss);
    const road = this.town ? new Set<number>() : roadOf(f, region, f.exit ?? boss ?? null);
    const tiles: { t: Tile; x: number; y: number }[] = [];
    for (let y = 0; y < f.h; y++) for (let x = 0; x < f.w; x++) tiles.push({ t: this.town ? townTile(x, y) : fieldTile(f, region, road, x, y), x, y });

    const sheet = (paint: (put: (name: string, x: number, y: number) => void, g: CanvasRenderingContext2D) => void, depth: number): Phaser.GameObjects.Image => {
      const key = `map-${++this.mapSerial}`;
      const tex = this.textures.createCanvas(key, f.w * TILE, f.h * TILE);
      if (!tex) throw new Error('지도 그림을 만들지 못했습니다');
      const g = tex.context;
      paint((name, x, y) => {
        const r = ATLAS.tiles[name];
        if (!r) throw new Error(`타일이 없습니다: ${name}`);
        g.drawImage(this.textures.get(r.sheet).getSourceImage() as HTMLImageElement, r.x, r.y, r.w, r.h, x * TILE, y * TILE, TILE, TILE);
      }, g);
      tex.refresh();
      return this.add.image(0, 0, key).setOrigin(0).setDepth(depth);
    };
    this.map = [
      sheet((put, g) => {
        for (const { t, x, y } of tiles) {
          put(t.name, x, y);
          g.fillStyle = 'rgba(24,16,16,0.32)';
          if (t.shadeTop) g.fillRect(x * TILE, y * TILE, TILE, 5);
          if (t.shadeLeft) g.fillRect(x * TILE, y * TILE, 2, TILE);
        }
      }, 0),
    ];
    const waves = tiles.filter((c) => c.t.next);
    if (waves.length === 0) return;
    // 물결은 그림 두 장을 번갈아 보여 준다
    const second = sheet((put) => waves.forEach((c) => put(c.t.next!, c.x, c.y)), 1).setVisible(false);
    this.map.push(second);
    this.time.addEvent({ delay: 760, loop: true, callback: () => second.setVisible(!second.visible) });
  }

  private addProp(p: Prop): void {
    const live = LIVING[p.kind];
    // 햇빛을 받는 곳은 마을과 성 밖 풀밭뿐이다
    const key = live ? `${p.kind}0` : p.kind === 'shrine0' && !this.town && regionOf(this.run).id !== 'meadow' ? 'shrinenight0' : p.kind;
    const piece = ATLAS.props[key];
    if (!piece) throw new Error(`소품 그림이 없습니다: ${key}`);
    const x = Math.round(p.x * TILE + TILE / 2);
    const foot = this.town ? Math.round((p.y + 1) * TILE) + 1 : feet(p.y) + 1;
    const o = this.add.sprite(x, foot, piece.sheet, key).setOrigin(0.5, 1).setDepth(FLAT.has(p.kind) ? 2 : p.y * TILE + TILE - 3);
    if (live) o.play({ key: p.kind, startFrame: Math.floor(hash(Math.round(p.x), Math.round(p.y)) * live.order.length) });
    if (!this.calm && ['wisp', 'dokfire', 'floating0', 'floating1'].includes(p.kind)) this.tweens.add({ targets: o, y: '-=5', duration: p.kind.startsWith('floating') ? 2400 : 1300, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
    this.stuff.push(o);
    if (piece.h >= 60 && !p.kind.startsWith('wall')) this.talls.push({ sprite: o, left: x - piece.w / 2 + 6, right: x + piece.w / 2 - 6, top: foot - piece.h, foot: p.y * TILE + TILE - 3 });
  }

  private thing(name: string, p: Pt): Phaser.GameObjects.Sprite {
    const piece = ATLAS.props[name];
    if (!piece) throw new Error(`소품 그림이 없습니다: ${name}`);
    const o = this.add.sprite(cx(p.x), feet(p.y), piece.sheet, name).setOrigin(0.5, 1).setDepth(feet(p.y));
    this.stuff.push(o);
    return o;
  }

  private addSpot(kind: 'note' | 'spring' | 'cairn' | 'peddler', p: Pt, used: boolean): Phaser.GameObjects.Sprite | null {
    if (kind === 'peddler') {
      const o = this.add.sprite(cx(p.x), feet(p.y), 'npcs', ATLAS.npcs.peddler! * 3).setOrigin(0.5, 45 / 48).setDepth(feet(p.y));
      this.stuff.push(o);
      return o;
    }
    if (kind === 'note' && used) return null;
    if (kind === 'cairn') return this.thing(used ? 'cairn1' : 'cairn0', p);
    const o = this.thing(`${kind}0`, p);
    if (used) o.setTint(0x9090a8);
    else o.play(kind);
    return o;
  }

  private addFolk(who: Folk): void {
    const [look, tall, color] = folkLook(who);
    const actor = new Actor(this, look);
    actor.tall = tall;
    actor.put(cx(who.x), feet(who.y));
    actor.name(who.name, color);
    if (who.kind !== 'npc' && who.x < 14 && look.sheet !== 'users') actor.sprite.setFlipX(who.kind === 'lord');
    this.folk.push({ who, actor, base: look.frame });
    this.time.addEvent({ delay: 480 + Math.floor(hash(who.x, who.y) * 320), loop: true, callback: () => actor.sprite.active && actor.sprite.setFrame(Number(actor.sprite.frame.name) === look.frame ? look.frame + breathOf(look) : look.frame) });
  }

  private addHero(i: number): void {
    const h = this.run.party[i]!;
    const a = new Actor(this, { sheet: costume('heroes_field', h.rank), frame: fieldFrame(h.cls, 'down', 0), oy: 45 / 48 });
    // 뒤따르는 동료의 이름까지 띄우면 모인 사람들의 이름과 겹쳐 읽을 수 없다
    if (this.town && i === 0) a.name(h.name, NAME_COLOR.me);
    this.heroes.push(a);
  }

  private addPack(g: MobGroup): void {
    const list = g.boss ? g.mobs.slice(0, 1) : g.mobs;
    const members = list.map((mob, i) => {
      const { look, tall, breathe } = mobLook(mob);
      const a = new Actor(this, look);
      a.tall = tall;
      a.put(cx(g.x) + huddle(g, i).x, feet(g.y) + huddle(g, i).y, i);
      this.time.addEvent({
        delay: 420 + Math.floor(hash(g.id, i) * 260), loop: true,
        callback: () => a.sprite.active && !this.tweens.isTweening(a.sprite) && a.sprite.setFrame(Number(a.sprite.frame.name) === look.frame ? look.frame + breathe : look.frame),
      });
      return a;
    });
    if (g.boss) members[0]!.name(MOBS[g.mobs[0]!].name, NAME_COLOR.lord);
    this.packs.push({ group: g, members });
  }

  /** 일행을 지금 칸에 맞춰 세운다. 성황당에서 되살아나면 모두 한 칸에 모인다 */
  private place(): void {
    this.stride = null;
    if (!same(this.trail[0] ?? null, this.run.pos)) this.trail = [];
    if (this.trail.length === 0) this.trail = this.lineUp();
    this.heroes.forEach((h, i) => {
      const p = this.trail[i] ?? this.run.pos;
      h.put(cx(p.x), feet(p.y), i);
      const rank = costume('heroes_field', this.run.party[i]!.rank);
      if (h.sprite.texture.key !== rank) h.sprite.setTexture(rank);
    });
    const last = this.trail[this.heroes.length] ?? this.run.pos;
    this.pet?.put(cx(last.x), feet(last.y), 5);
    this.faceAll();
    this.fade(true);
  }

  /** 막 들어섰을 때 일행이 겹치지 않게 늘어설 자리. 세로로 서면 뒷사람이 가리므로 옆부터 찾고, 설 데가 없으면 앞사람과 같은 칸에 선다 */
  private lineUp(): Pt[] {
    const f = this.run.field;
    const taken = [...f.groups, ...f.chests, ...f.spots, ...this.folk.map((x) => x.who), ...(f.mate ? [f.mate] : []), ...(f.exit ? [f.exit] : [])];
    const line: Pt[] = [{ ...this.run.pos }];
    while (line.length < 6) {
      const last = line.at(-1)!;
      const free = (['left', 'right', 'down', 'up'] as const).map((k) => ({ x: last.x + DIRS[k].x, y: last.y + DIRS[k].y })).filter((p) => walkable(f, p.x, p.y) && !line.some((q) => same(q, p)) && !taken.some((q) => same(q, p)));
      // 나무나 성황당 뒤에 서면 보이지 않는다
      const next = free.find((p) => !covered(f, p)) ?? free[0];
      line.push(next ?? { ...last });
    }
    return line;
  }

  // ───────── 움직이기 ─────────

  /** 화면의 한 점이 가리키는 칸과 거기에 있는 것 */
  private under(p: Phaser.Input.Pointer): { to: Pt; foe: MobGroup | undefined; someone: Pt | undefined; place: Place | null; thing: Pt | undefined } {
    const w = this.cameras.main.getWorldPoint(p.x, p.y);
    const to = { x: Math.floor(w.x / TILE), y: Math.floor(w.y / TILE) };
    const f = this.run.field;
    // 캐릭터 그림은 위 칸까지 올라오므로 한 칸 아래에 있는 것도 알아듣는다
    const over = (q: Pt): boolean => q.x === to.x && (q.y === to.y || q.y === to.y + 1);
    const someone = this.folk.find((x) => x.who.kind !== 'npc' && over(x.who))?.who;
    const things: Pt[] = [...(someone ? [someone] : []), ...f.chests.filter((c) => !c.open), ...f.spots.filter((s) => !s.used || s.kind === 'peddler'), ...f.props.filter((q) => q.kind === 'shrine0'), ...(f.mate ? [f.mate] : [])];
    return {
      to, someone,
      foe: f.groups.find((g) => over(g) || (g.boss && Math.abs(g.x - to.x) <= 1 && to.y <= g.y && to.y >= g.y - 3)),
      place: this.town && !someone ? placeAt(to) : null,
      thing: things.find(over),
    };
  }

  /** 누르면 쫓아가거나 들르거나 말을 거는 것이 있는지 */
  private touchable(p: Phaser.Input.Pointer): boolean {
    const { foe, place, thing } = this.under(p);
    return Boolean(foe ?? place ?? thing);
  }

  private point(on: boolean): void {
    this.game.canvas.style.cursor = on ? 'pointer' : '';
  }

  private aim(p: Phaser.Input.Pointer, fresh: boolean): void {
    if (this.frozen || !this.run) return;
    this.lastAim = this.time.now;
    const { to, foe, someone, place, thing = null } = this.under(p);
    this.held = null;
    this.goal = this.aimed = null;
    const hit = fresh ? foe : undefined;
    if (hit) {
      this.chase = hit;
      this.queue = [];
      // 누른 손이 조금 흔들려도 쫓아가기를 놓지 않는다
      this.pressing = false;
      this.mark(hit);
      return;
    }
    this.chase = null;
    if (place && fresh) return this.visit(place);
    this.aimed = { to: someone ?? to, thing };
    this.queue = this.route(this.aimed);
    this.mark(thing ?? endOf(this.run.pos, this.queue));
  }

  /** 마을의 장소까지 걸어가 들른다 */
  visit(place: Place): void {
    if (this.frozen) return;
    this.halt();
    this.goal = place;
    this.queue = pathTo(this.run.field, this.run.pos, place.stand);
    this.mark(place.stand);
  }

  /** 그 무리를 쫓아가 싸움을 건다 */
  hunt(g: MobGroup): void {
    if (this.frozen) return;
    this.halt();
    this.chase = g;
    this.mark(g);
  }

  /** 다음 할 일이 있는 쪽으로 걸어간다. meet이면 말을 걸 때까지, 아니면 앞에서 멈춘다 */
  head(to: Pt, meet: boolean): void {
    if (this.frozen) return;
    this.halt();
    this.aimed = { to: { x: to.x, y: to.y }, thing: meet ? { x: to.x, y: to.y } : null };
    this.queue = this.route(this.aimed);
    // 주인 앞에서는 한 걸음 떨어져 멈춘다. 싸울지는 스스로 정한다
    if (this.run.field.groups.some((g) => g.boss && same(g, to))) this.queue = this.queue.slice(0, -2);
    this.mark(to);
  }

  /** 눌러 둔 칸까지의 길. 상자나 사람처럼 부딪혀야 하는 것이면 한 걸음 더 내디딘다 */
  private route({ to, thing }: { to: Pt; thing: Pt | null }): Dir[] {
    const path = detour(this.run.field, this.run.pos, to);
    const end = endOf(this.run.pos, path);
    const last = thing && (Object.keys(DIRS) as Dir[]).find((d) => same(thing, endOf(end, [d])));
    return last ? [...path, last] : path;
  }

  /** 길의 다음 걸음. 그사이 몹이 앞을 막아섰으면 길을 다시 찾는다 */
  private next(): Dir | undefined {
    const dir = this.queue[0];
    if (dir && this.aimed) {
      const to = endOf(this.run.pos, [dir]);
      if (this.run.field.groups.some((g) => same(g, to))) this.queue = this.route(this.aimed);
    }
    return this.queue.shift();
  }

  private mark(p: Pt): void {
    this.marker.setPosition(Math.round(p.x) * TILE, Math.round(p.y) * TILE).setVisible(true).setAlpha(1);
    this.tweens.killTweensOf(this.marker);
    this.tweens.add({ targets: this.marker, alpha: 0, duration: 700, onComplete: () => this.marker.setVisible(false) });
  }

  /** 곁에 들를 곳이 있는지 알린다 */
  private lookAround(): void {
    if (this.town) this.hooks.onNear(PLACES.find((p) => dist(p.stand, this.run.pos) <= 1) ?? null);
  }

  private halt(): void {
    this.queue = [];
    this.chase = null;
    this.goal = this.aimed = null;
    this.held = null;
    this.pressing = false;
  }

  override update(_time: number, delta: number): void {
    if (!this.run) return;
    this.air.update(delta);
    this.rift?.update(delta);
    this.fade();
    if (this.frozen) return;
    let spare = 0;
    if (this.stride) {
      this.stride.t += delta / STEP_MS;
      this.drawStride();
      if (this.stride.t < 1) return;
      // 남은 시간을 다음 걸음에 넘겨 걸음 사이가 끊기지 않게 한다
      spare = Math.min(0.9, this.stride.t - 1);
      this.stride = null;
      if (!this.town) stepRegen(this.run);
      this.hooks.onStep();
      this.lookAround();
      this.tryExit();
      if (this.frozen) return;
    }
    if (this.chase) this.queue = this.run.field.groups.includes(this.chase) ? pursue(this.run.field, this.run.pos, this.chase) : [];
    if (this.held) this.queue = [];
    const dir = this.held ?? this.next();
    if (dir) {
      this.step(dir, spare);
      return;
    }
    this.faceAll();
    const { goal } = this;
    if (goal && same(goal.stand, this.run.pos)) {
      this.halt();
      this.run.facing = 'up';
      this.faceAll();
      this.hooks.onPlace(goal);
    }
  }

  private drawStride(): void {
    if (!this.stride) return;
    const t = Math.min(1, this.stride.t);
    for (const l of this.stride.legs) {
      l.who.put(l.from.x + (l.to.x - l.from.x) * t, l.from.y + (l.to.y - l.from.y) * t, l.order);
      if (t > 0.55 && l.who !== this.pet) this.pose(l.order, null, 0);
    }
  }

  private tryExit(): void {
    const { exit } = this.run.field;
    if (!same(exit, this.run.pos)) return;
    this.halt();
    this.hooks.onExit();
  }

  /** 앞 칸에 있는 것에 부딪혔으면 그 일을 부르고 true */
  private bump(to: Pt): boolean {
    const f = this.run.field;
    const stop = (act: () => void): true => {
      this.halt();
      act();
      return true;
    };
    if (f.mate && same(f.exit, to)) return stop(() => this.hooks.onLocked());
    const chest = f.chests.findIndex((c) => same(c, to));
    if (chest >= 0) return stop(() => f.chests[chest]!.open || this.hooks.onChest(chest));
    const spot = f.spots.findIndex((s) => same(s, to) && !(s.kind === 'note' && s.used));
    if (spot >= 0) return stop(() => (!f.spots[spot]!.used || f.spots[spot]!.kind === 'peddler') && this.hooks.onSpot(spot));
    if (same(f.mate, to)) return stop(() => this.hooks.onMate());
    const g = f.groups.find((o) => same(o, to));
    if (g) return stop(() => this.hooks.onTouch(g, !g.boss && !g.chasing && g.dir === this.run.facing));
    if (walkable(f, to.x, to.y)) return false;
    if (f.props.some((p) => p.kind === 'shrine0' && same(p, to))) return stop(() => this.hooks.onShrine());
    if (this.town) {
      const who = this.folk.find((x) => same(x.who, to))?.who;
      if (who && who.kind !== 'npc') return stop(() => this.hooks.onFolk(who));
      const place = placeAt(to);
      if (place && (who || Math.abs(to.x - place.stand.x) <= 1)) return stop(() => this.hooks.onPlace(place));
    }
    this.queue = [];
    return true;
  }

  private step(dir: Dir, spare: number): void {
    const run = this.run;
    const to = { x: run.pos.x + DIRS[dir].x, y: run.pos.y + DIRS[dir].y };
    run.facing = dir;
    this.pose(0, dir, 0);
    if (this.bump(to)) return;

    run.pos = to;
    this.trail.unshift({ ...to });
    this.trail.length = Math.min(this.trail.length, 7);
    this.foot = this.foot === 1 ? 2 : 1;
    if (this.foot === 1) this.sfx(this.footfall(to), { rate: 0.94 + Math.random() * 0.12, volume: 0.5 });
    const legs: Leg[] = [];
    [...this.heroes, ...(this.pet ? [this.pet] : [])].forEach((who, i) => {
      const p = this.trail[i] ?? to;
      const prev = this.trail[i + 1] ?? p;
      if (i > 0 && same(p, prev)) return;
      const d = i === 0 ? dir : ((Object.keys(DIRS) as Dir[]).find((k) => prev.x + DIRS[k].x === p.x && prev.y + DIRS[k].y === p.y) ?? dir);
      if (who === this.pet) {
        who.sprite.setFrame(1 + this.foot);
        if (d === 'left' || d === 'right') who.sprite.setFlipX(d === 'right');
      } else this.pose(i, d, this.foot);
      legs.push({ who, from: { x: cx(prev.x), y: feet(prev.y) }, to: { x: cx(p.x), y: feet(p.y) }, order: i });
    });
    this.stride = { t: spare, legs };
    this.drawStride();
  }

  private footfall(p: Pt): string {
    if (this.town) return townTile(p.x, p.y).name.startsWith('tgrass') ? 'step_grass' : 'step_stone';
    const { id } = regionOf(this.run);
    if (id === 'haunt') return 'step_wood';
    if (id === 'lake') return this.run.field.water[at(this.run.field, p.x, p.y + 1)] ? 'step_water' : 'step_grass';
    return id === 'meadow' || id === 'goblin' ? 'step_grass' : 'step_stone';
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
    if (this.pet && !this.stride) this.pet.sprite.setFrame(0);
  }

  /** 키 큰 소품 뒤로 들어가면 소품을 옅게 한다 */
  private fade(now = false): void {
    const me = this.heroes[0];
    if (!me) return;
    for (const t of this.talls) {
      const behind = me.x > t.left && me.x < t.right && me.y < t.foot && me.y - 14 > t.top;
      const want = behind ? 0.5 : 1;
      const a = t.sprite.alpha;
      if (a !== want) t.sprite.setAlpha(now || Math.abs(a - want) < 0.04 ? want : a + (want - a) * 0.18);
    }
  }

  private mobTick(): void {
    if (this.frozen || !this.run) return;
    const before = new Map(this.packs.map((p) => [p, { x: p.group.x, y: p.group.y, chasing: p.group.chasing }]));
    const { hostile } = regionOf(this.run);
    const hit = stepMobs(this.run.rng, this.run.field, this.run.pos, hostile);
    for (const p of this.packs) {
      const was = before.get(p)!;
      const g = p.group;
      if (g.chasing && !was.chasing) this.fx('alert', cx(g.x), feet(g.y) - p.members[0]!.tall - 12);
      if (same(g, was)) continue;
      p.members.forEach((m, i) => {
        const { look } = mobLook(g.mobs[i]!);
        m.sprite.setFrame(look.frame + MOB_POSE.move);
        if (g.x !== was.x) m.sprite.setFlipX(g.x > was.x);
        m.glide(cx(g.x) + huddle(g, i).x, feet(g.y) + huddle(g, i).y, hostile ? 300 : 380, i, this.calm ? 0 : (BOUNCE[g.mobs[i]!] ?? 2), () => m.sprite.setFrame(look.frame));
      });
    }
    this.hooks.onTick();
    if (hit) {
      this.halt();
      this.hooks.onTouch(hit, false);
    }
  }

  /** 싸움으로 넘어갈 때 줄무늬가 화면을 덮는다 */
  async swallow(): Promise<void> {
    this.sfx('encounter');
    if (this.calm) return;
    const { width: w, height: h } = this.scale;
    const n = 9;
    const bars = Array.from({ length: n }, (_, i) => {
      const y0 = Math.floor((h * i) / n);
      return this.add.rectangle(i % 2 ? w : -w, y0, w, Math.floor((h * (i + 1)) / n) - y0, 0x181010).setOrigin(0).setScrollFactor(0).setDepth(9999);
    });
    await new Promise<void>((ok) => this.tweens.add({ targets: bars, x: 0, duration: 260, ease: 'Quad.easeIn', onComplete: () => ok() }));
    // 전투 화면으로 넘어간 뒤에 걷는다
    this.time.delayedCall(60, () => bars.forEach((b) => b.destroy()));
  }
}
