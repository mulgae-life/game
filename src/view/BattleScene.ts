import Phaser from 'phaser';
import { ATLAS, BACKDROP } from '../assets';
import { called } from '../core/battle';
import type { Battle, BattleEvent, BossId, MobSkillId, Rank, StatusId, Unit } from '../core/types';
import { FLOORS } from '../data/floors';
import { MOBS } from '../data/mobs';
import { MASTERY_NAMES, MOB_SKILLS, SKILLS, STANCES } from '../data/skills';
import type { Emote, Speaker } from '../data/story/step';
import { COMBO_ACTS, GROUNDED, HERO_ACTS, MOB_ACTS, STATUS_TEXT, strikeOf, type Act } from './battle/acts';
import { bodyOf, Fighter, type Pose } from './battle/Fighter';

export interface PlayHooks {
  onEvent(e: BattleEvent): void;
  onBanner(text: string, sub: string): void;
  /** 합격기의 두 얼굴이 지나가는 동안 기다린다 */
  onCombo(e: Extract<BattleEvent, { t: 'combo' }>): Promise<void>;
  /** 싸움 도중에 끼어드는 이야기 */
  onScene(id: string): Promise<void>;
}

interface Picking {
  uids: string[];
  done: (uid: string) => void;
  refuse: (uid: string) => string | null;
  wide: boolean;
}
interface Spot {
  x: number;
  y: number;
}

const FONT = 'Galmuri11, sans-serif';
/** 몸집이 커서 다가가지 않고 제자리에서 몸을 내미는 주인 */
const HUGE: (string | undefined)[] = ['imugi', 'bulgasari'];
/** 배경 위쪽을 어둡게 덮는 겹 */
const SHADES = 5;
/** 위에서 떨어지거나 가운데가 정해진 효과라 뒤집지 않는다 */
const UPRIGHT = new Set(['meteor', 'combo_flame', 'combo_cross', 'combo_life', 'combo_ward', 'combo_storm']);

export class BattleScene extends Phaser.Scene {
  private battle!: Battle;
  private views = new Map<string, Fighter>();
  private bg: Phaser.GameObjects.Image[] = [];
  /** 배경보다 키가 큰 화면의 위쪽. 배경의 윗줄을 위로 늘이고 위로 갈수록 어둡게 덮는다 */
  private topping: Phaser.GameObjects.Image[] = [];
  private shades: Phaser.GameObjects.Rectangle[] = [];
  private cursor!: Phaser.GameObjects.Text;
  private more: Phaser.GameObjects.Text[] = [];
  private leaderMark!: Phaser.GameObjects.Text;
  private warnings: Phaser.GameObjects.Text[] = [];
  private picking: Picking | null = null;
  private playing = false;
  private rush = false;
  private ranks: Partial<Record<string, Rank>> = {};
  /** 불꽃놀이처럼 맞을 때마다 터지는 효과 */
  private spark: string | null = null;
  /** 머리 위에 떠 있는 숫자들이 차지한 자리. 다음 숫자는 빈 자리에 띄운다 */
  private readonly floats = new Set<Phaser.Geom.Rectangle>();
  /** 전투 배속 */
  speed = 1;
  calm = false;
  /** 캔버스 왼쪽 위에 얹힌 표시판의 오른쪽 아래 모서리(CSS 픽셀)를 알려 준다. 글자가 그 밑에 숨지 않게 한다 */
  plate: () => Spot = () => ({ x: 0, y: 0 });

  constructor(private readonly sfx: (name: string, rate?: number, volume?: number) => void) {
    super('battle');
  }

  create(): void {
    const arrow = (color: string, depth: number): Phaser.GameObjects.Text => this.add.text(0, 0, '▼', { fontFamily: FONT, fontSize: '12px', color, stroke: '#181010', strokeThickness: 3 }).setOrigin(0.5, 1).setDepth(depth).setVisible(false);
    this.cursor = arrow('#f0d870', 9500);
    this.more = Array.from({ length: 5 }, () => arrow('#f0d870', 9500));
    this.leaderMark = arrow('#98d0b8', 9400);
    this.warnings = Array.from({ length: 4 }, () => this.add.text(0, 0, '!', { fontFamily: FONT, fontSize: '12px', color: '#fff', backgroundColor: '#c83c2c', padding: { x: 4, y: 0 } }).setOrigin(0.5, 1).setDepth(9300).setVisible(false));
    this.input.on(Phaser.Input.Events.POINTER_DOWN, (p: Phaser.Input.Pointer) => this.tap(p));
    this.scale.on(Phaser.Scale.Events.RESIZE, this.relayout, this);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.scale.off(Phaser.Scale.Events.RESIZE, this.relayout, this));
  }

  // ───────── 열고 닫기 ─────────

  async open(b: Battle): Promise<void> {
    this.clear();
    this.battle = b;
    this.ranks = Object.fromEntries(b.units.filter((u) => u.cls).map((u) => [u.cls!, u.arts.length as Rank]));
    const { region } = FLOORS.find((f) => f.id === b.floor)!;
    const key = BACKDROP[region];
    // 옆으로 아주 넓은 화면에서는 뒤집은 그림을 양옆에 잇는다
    this.bg = [0, -1, 1].map((side) => this.add.image(0, 0, key).setOrigin(0.5, 1).setDepth(-1).setFlipX(side !== 0));
    this.topping = this.bg.map((b) => this.add.image(0, 0, key).setOrigin(0.5, 0).setDepth(-3).setFlipX(b.flipX).setCrop(0, 1, b.width, 1));
    // 풀밭의 하늘은 한 빛깔이라 덮지 않는다
    this.shades = region === 'meadow' ? [] : Array.from({ length: SHADES }, () => this.add.rectangle(0, 0, 1, 1, 0x08060c, 0.2).setOrigin(0).setDepth(-2));
    for (const u of b.units) this.addView(u);
    this.relayout();
    this.refreshIntents();
    this.time.addEvent({ delay: 460, loop: true, callback: () => this.views.forEach((v) => v.breathe()) });
    this.flash(220);
    // 양쪽에서 미끄러져 들어온다
    for (const v of this.views.values()) {
      const from = v.side === 'ally' ? -60 : 60;
      v.sprite.x += from;
      v.shadow.x += from;
      this.tweens.add({ targets: [v.sprite, v.shadow], x: v.home.x, duration: 260, ease: 'Cubic.easeOut' });
    }
    await this.wait(300);
  }

  /** 지난 전투의 그림, 예약, 화면 효과를 모두 치운다 */
  private clear(): void {
    this.cancelPick();
    this.mark(null);
    this.tweens.killAll();
    this.time.removeAllEvents();
    this.cameras.main.resetFX();
    this.views.clear();
    this.bg = [];
    this.topping = [];
    this.shades = [];
    this.spark = null;
    this.floats.clear();
    this.warnings.forEach((w) => w.setVisible(false));
    const keep = new Set<Phaser.GameObjects.GameObject>([this.cursor, this.leaderMark, ...this.more, ...this.warnings]);
    for (const o of [...this.children.list]) if (!keep.has(o)) o.destroy();
  }

  private shake(ms: number, strength: number): void {
    if (!this.calm) this.cameras.main.shake(this.ms(ms), strength);
  }

  private flash(ms: number, r = 240, g = 232, b = 216): void {
    if (!this.calm) this.cameras.main.flash(this.ms(ms), r, g, b);
  }

  private addView(u: Unit): Fighter {
    const v = new Fighter(this, u, bodyOf(this, u, (cls) => this.ranks[cls] ?? 0), (x) => this.ceiling(x));
    this.views.set(u.uid, v);
    v.setStatus(Object.keys(u.status) as StatusId[]);
    if (u.hp <= 0) v.down = true;
    if ((u.status.hide ?? 0) > 0) this.dim(v, true);
    return v;
  }

  private dim(v: Fighter, on: boolean): void {
    v.shade = on ? 0.45 : 1;
    v.sprite.setAlpha(v.shade);
  }

  // ───────── 자리 ─────────

  private relayout(): void {
    if (!this.battle || this.bg.length === 0) return;
    const { width: w, height: h } = this.scale;
    const side = this.bg[0]!.width;
    const above = h - this.bg[0]!.height;
    this.bg.forEach((b, i) => {
      b.setPosition(Math.floor(w / 2) + (i === 0 ? 0 : i === 1 ? -side : side), h);
      // 맨 윗줄에는 별이 있어 둘째 줄을 늘인다
      this.topping[i]!.setPosition(b.x, -above).setScale(1, Math.max(1, above)).setVisible(above > 0);
    });
    // 겹칠수록 어두워지게 위에서부터 길이를 다르게 깐다
    this.shades.forEach((s, i) => s.setSize(w, Math.round((above * (i + 1)) / (SHADES + 1))).setVisible(above > 0));
    for (const v of this.views.values()) this.rehome(v);
    this.spreadTags();
    this.placeMarks();
    this.placeWarnings();
  }

  private rehome(v: Fighter): void {
    v.home = this.slot(v);
    if (!v.busy) v.settle();
  }

  private slot(v: Fighter): Spot {
    const { width: w, height: h } = this.scale;
    // 뒷줄이 화면 끝에 잘릴 만큼 좁으면 앞뒤 사이를 좁힌다
    const spread = w < 232 ? w / 232 : Math.min(1.25, Math.max(1, w / 260));
    const mid = w / 2;
    // 윗줄의 머리가 주인의 체력 막대 뒤로 들어가지 않는 데까지 올린다
    const top = Math.max(h - Math.min(116, h * 0.56), this.ceiling(0) + 44);
    // 맨 아랫줄의 체력 막대와 상태 그림이 기세 막대에 가리지 않게 띄운다
    const bottom = h - 26;
    const at = (x: number, y: number): Spot => ({ x: Math.round(x), y: Math.round(y) });
    if (v.boss) {
      const reach = v.sprite.width * (1 - v.sprite.originX);
      // 몸이 큰 주인은 화면 오른쪽 끝에 조금 걸치게 세운다
      return at(Math.min(mid + 58 * spread, w - reach + v.sprite.width * 0.12), h - (HUGE.includes(v.mob) ? 24 : 32));
    }
    const lord = this.battle.boss !== null && v.side === 'enemy' ? [...this.views.values()].find((x) => x.boss) : undefined;
    if (lord) {
      const c = this.slot(lord);
      if (v.mob === 'orb') return at(c.x - 58 * Math.min(1.1, spread), c.y - 66);
      // 곁의 졸개는 주인의 앞과 뒤에 비켜 선다
      if (v.row === 0) return at(mid + (v.lane <= 1 ? 14 : 2) * spread, v.lane <= 1 ? bottom : top + 26);
      return at(Math.min(w - 20, mid + (v.lane <= 1 ? 100 : 108) * spread), v.lane <= 1 ? top + 2 : bottom - 4);
    }
    const lanes = Math.max(...[...this.views.values()].filter((x) => x.side === v.side && x.row === v.row && (!x.down || x.side === 'ally')).map((x) => x.lane), v.lane) + 1;
    const t = lanes === 1 ? (v.row === 0 ? 0.62 : 0.3) : v.lane / (lanes - 1);
    const dx = (v.row === 0 ? 34 : 86) * spread + (lanes > 1 ? (t - 0.5) * -10 : 0);
    const y = top + (bottom - top) * (lanes === 1 ? t : 0.12 + t * 0.88) - (v.row === 1 ? 10 : 0);
    return at(mid + (v.side === 'ally' ? -dx : dx), y);
  }

  /** 적이 이번 턴에 하려는 일을 머리 위에 보여 준다 */
  refreshIntents(): void {
    for (const u of this.battle.units) {
      const v = this.views.get(u.uid);
      if (!v) continue;
      v.rest = this.restOf(u);
      if (!v.busy && !v.down) v.pose(v.rest);
      if (v.side !== 'enemy') continue;
      const faceless = u.mob !== undefined && MOBS[u.mob].faceless === true;
      if (u.hp <= 0 || u.gone) v.tell('');
      else if (faceless && u.status.stun === undefined) v.tell('?', '#b084c8');
      else {
        const icon = u.stance !== 'normal' ? STANCES[u.stance].icon : null;
        const text = u.tell?.text ?? (icon ? STANCES[u.stance].name : '');
        v.tell(text, u.tell?.tone === 'warn' ? '#f0a048' : u.tell ? '#98d0b8' : '#ccc4b4', icon);
      }
    }
    this.spreadTags();
    this.placeMarks();
    this.placeWarnings();
  }

  /** 나란히 선 적의 머리 위 글이 겹치면 뒤엣것을 한 줄씩 올린다 */
  private spreadTags(): void {
    const set: Phaser.Geom.Rectangle[] = [];
    const list = [...this.views.values()].filter((v) => v.side === 'enemy' && !v.down && v.tag.text !== '').sort((a, b) => b.home.y - a.home.y);
    for (const v of list) {
      for (v.lift = 0; v.lift < 45; v.lift += 15) {
        v.placeTag();
        if (!set.some((r) => Phaser.Geom.Intersects.RectangleToRectangle(r, v.tagBox))) break;
      }
      set.push(v.tagBox);
    }
  }

  /** 가만히 있을 때의 자세. 예고가 몸으로도 보이게 한다 */
  private restOf(u: Unit): Pose {
    if ((u.status.stun ?? 0) > 0 && u.side === 'enemy') return u.mob === 'dokkaebi' ? 'fall' : 'stun';
    const p = u.plan;
    if (p?.kind === 'skill' && p.skill === 'wrestle') return (['ready', 'lean', 'back'] as const)[u.mem.lean ?? 1] ?? 'lean';
    if (p?.kind === 'skill' && p.skill === 'rush') return 'ready';
    if (u.charging) return u.mob === 'onefoot' ? 'ready' : 'cast';
    return 'idle';
  }

  /** 노려지는 사람과 이름이 불린 사람의 머리 위에 붉은 표시를 단다 */
  private placeWarnings(): void {
    const marked = new Set<string>();
    for (const u of this.battle.units) {
      if (u.side === 'enemy' && u.hp > 0 && !u.gone && u.tell?.target && u.tell.tone === 'warn') marked.add(u.tell.target);
      if (u.side === 'ally' && u.hp > 0 && called(this.battle, u)) marked.add(u.uid);
    }
    const list = [...marked].flatMap((id) => this.views.get(id) ?? []).filter((v) => v.side === 'ally' && !v.down);
    this.warnings.forEach((w, i) => {
      const v = list[i];
      w.setVisible(v !== undefined && !this.playing);
      if (v) w.setPosition(v.home.x + 14, Math.max(this.ceiling(v.home.x + 6) + w.height, v.home.y - v.tall + 6));
    });
  }

  // ───────── 대상 고르기 ─────────

  mark(uid: string | null): void {
    this.leaderMark?.setData('uid', uid).setVisible(uid !== null);
    this.placeMarks();
  }

  private placeMarks(): void {
    const uid = this.leaderMark?.getData('uid') as string | null;
    const v = uid ? this.views.get(uid) : undefined;
    if (v) this.leaderMark.setPosition(v.home.x, Math.max(this.ceiling(v.home.x - 6) + 12, v.home.y - v.tall - 3));
    if (this.picking) this.pointAt(this.picking.uids[0]!);
  }

  /** 왼쪽 끝이 x인 글자가 올라갈 수 있는 가장 높은 자리 */
  private ceiling(x: number): number {
    const { zoom } = this.scale;
    const plate = this.plate();
    return x < plate.x / zoom ? plate.y / zoom : 0;
  }

  /** 누를 수 있는 대상을 밝히고 첫 대상을 가리킨다. 고를 수 없는 적을 누르면 refuse가 알려 준 까닭을 띄운다 */
  pick(uids: string[], done: (uid: string) => void, refuse: (uid: string) => string | null, wide: boolean): void {
    this.cancelPick();
    if (uids.length === 0) return;
    this.picking = { uids: [...uids], done, refuse, wide };
    // 같은 편인데 닿지 않는 대상만 흐리게 한다
    const side = this.views.get(uids[0]!)?.side;
    for (const [id, v] of this.views) if (!v.down && !v.hidden && v.side === side && !uids.includes(id)) v.sprite.setAlpha(v.shade * 0.55);
    this.cursor.setVisible(true);
    this.pointAt(uids[0]!);
  }

  /** 가리키는 대상만 바꾼다 */
  aimAt(uid: string): void {
    if (!this.picking?.uids.includes(uid)) return;
    this.picking.uids = [uid, ...this.picking.uids.filter((x) => x !== uid)];
    this.pointAt(uid);
  }

  cancelPick(): void {
    this.picking = null;
    for (const c of [this.cursor, ...this.more]) {
      c?.setVisible(false);
      if (c) this.tweens.killTweensOf(c);
    }
    for (const v of this.views.values()) if (!v.down && !v.hidden) v.sprite.setAlpha(v.shade);
  }

  private pointAt(uid: string): void {
    const p = this.picking;
    if (!p) return;
    const list = p.wide ? p.uids : [uid];
    [this.cursor, ...this.more].forEach((c, i) => {
      const v = list[i] ? this.views.get(list[i]) : undefined;
      this.tweens.killTweensOf(c);
      c.setVisible(v !== undefined);
      if (!v) return;
      const y = v.tag.text ? v.tag.y - 16 : v.home.y - Math.min(v.tall, 128) - 4;
      const roof = this.ceiling(v.home.x - 6) + 16;
      // 머리 위가 막혀 있으면 예고 글 아래에서 가리킨다
      c.setPosition(v.home.x, y >= roof ? y : v.tag.text ? v.tag.y + 18 : roof);
      this.tweens.add({ targets: c, y: '-=4', duration: 280, yoyo: true, repeat: -1 });
    });
  }

  private finishPick(uid: string): void {
    const p = this.picking;
    this.cancelPick();
    p?.done(uid);
  }

  private tap(p: Phaser.Input.Pointer): void {
    if (this.playing) {
      this.rush = true;
      return;
    }
    if (!this.picking) return;
    const { uids, refuse } = this.picking;
    const best = this.nearest(p, uids);
    if (best) {
      this.finishPick(best.uid);
      return;
    }
    const other = this.nearest(p, [...this.views.values()].filter((v) => v.side === 'enemy' && !v.down).map((v) => v.uid));
    const why = other && refuse(other.uid);
    if (why) this.pop(other, why, '#ccc4b4', false, other.tag.text ? -14 : 0);
  }

  /** 누른 자리에서 가장 가까운 대상. 너무 멀면 null */
  private nearest(p: Phaser.Input.Pointer, uids: string[]): Fighter | null {
    let best: Fighter | null = null;
    let near = Infinity;
    for (const uid of uids) {
      const v = this.views.get(uid);
      if (!v) continue;
      // 몸집이 큰 주인은 몸 어디를 눌러도 되게 한다
      const rx = Math.max(0, Math.abs(p.x - v.home.x) - (v.boss ? v.sprite.width * 0.22 : 0));
      const ry = Math.max(0, Math.abs(p.y - (v.home.y - v.tall / 2)) - (v.boss ? v.tall * 0.3 : 0));
      const d = Math.hypot(rx, ry);
      if (d < near && d < 44) {
        near = d;
        best = v;
      }
    }
    return best;
  }

  // ───────── 이야기 연출 ─────────

  private find(who: Speaker): Fighter | null {
    for (const v of this.views.values()) if (v.mob === who || (v.cls === who && v.uid !== 'me') || (who === 'me' && v.uid === 'me')) return v;
    return null;
  }

  hop(who: Speaker | null): void {
    const v = who ? this.find(who) : null;
    if (!v || v.busy || v.down) return;
    this.tweens.add({ targets: v.sprite, y: v.home.y - 5, duration: 90, yoyo: true, onComplete: () => !v.busy && v.settle() });
  }

  emote(who: Speaker, kind: Emote): void {
    const v = this.find(who);
    if (v) void this.fx(kind, v.home.x, v.home.y - v.tall - 14);
  }

  quake(): void {
    this.shake(500, 0.01);
  }

  burst(): void {
    this.flash(420);
  }

  // ───────── 재생 ─────────

  private ms(base: number): number {
    return base / (this.speed * (this.rush ? 2.6 : 1));
  }

  private wait(ms: number): Promise<void> {
    return new Promise((ok) => this.time.delayedCall(this.ms(ms), ok));
  }

  private move(v: Fighter, x: number, y: number, ms: number, ease = 'Cubic.easeOut'): Promise<void> {
    v.stop?.();
    return new Promise((ok) => {
      const tween = this.tweens.add({ targets: v.sprite, x, y, duration: this.ms(ms), ease, onUpdate: () => v.shadow.setPosition(v.sprite.x, v.mob === 'orb' ? v.sprite.y + 40 : v.sprite.y), onComplete: () => v.stop?.() });
      v.stop = () => {
        v.stop = null;
        tween.stop();
        ok();
      };
    });
  }

  /** 그사이 새 동작을 시작하지 않았을 때만 실행한다 */
  private later(v: Fighter, ms: number, fn: () => void): void {
    const act = ++v.act;
    this.time.delayedCall(this.ms(ms), () => {
      if (v.act === act && !v.down) fn();
    });
  }

  private fx(name: string, x: number, y: number, o: { flip?: boolean; depth?: number; scale?: number } = {}): Promise<void> {
    const strip = ATLAS.fx[name];
    if (!strip) throw new Error(`효과가 없습니다: ${name}`);
    return new Promise((ok) => {
      const s = this.add.sprite(Math.round(x), Math.round(y), strip.sheet, `${name}:0`).setOrigin(0.5, name in GROUNDED ? 1 : 0.5).setDepth(o.depth ?? 9100).setFlipX(o.flip ?? false).setScale(o.scale ?? 1);
      s.play(`fx:${name}`);
      s.anims.timeScale = this.speed * (this.rush ? 2.6 : 1);
      s.once(Phaser.Animations.Events.ANIMATION_COMPLETE, () => {
        s.destroy();
        ok();
      });
    });
  }

  private length(name: string): number {
    const s = ATLAS.fx[name]!;
    return (s.frames / s.fps) * 1000;
  }

  private body(v: Fighter): Spot {
    return { x: v.home.x, y: v.home.y - Math.round(Math.min(v.tall, 110) * 0.5) };
  }

  /** 바닥에 닿는 효과의 아래 끝. 바닥과 상관없으면 null */
  private level(name: string, foot: number): number | null {
    const sink = GROUNDED[name];
    return sink === undefined ? null : Math.min(this.scale.height, foot + sink);
  }

  private fxOn(name: string, v: Fighter, scale = 1): Promise<void> {
    const c = this.body(v);
    return this.fx(name, c.x, this.level(name, v.home.y) ?? c.y, { flip: v.side === 'ally' && !UPRIGHT.has(name), scale });
  }

  /** 여러 대상의 한가운데 */
  private midst(list: Fighter[]): Spot {
    const xs = list.map((v) => v.home.x);
    const ys = list.map((v) => v.home.y);
    return { x: (Math.min(...xs) + Math.max(...xs)) / 2, y: (Math.min(...ys) + Math.max(...ys)) / 2 };
  }

  private fxAmid(name: string, list: Fighter[]): Promise<void> {
    const c = this.midst(list);
    const floor = Math.max(...list.map((v) => v.home.y));
    return this.fx(name, c.x, this.level(name, floor) ?? c.y - 26, { flip: list[0]!.side === 'ally' && !UPRIGHT.has(name) });
  }

  private pop(v: Fighter, text: string, color: string, big = false, dy = 0): void {
    const t = this.add
      .text(v.home.x + Phaser.Math.Between(-5, 5), 0, text, { fontFamily: FONT, fontSize: big ? '24px' : '12px', color, stroke: '#181010', strokeThickness: big ? 5 : 3 })
      .setOrigin(0.5, 1)
      .setDepth(9600);
    const half = t.width / 2;
    // 글자가 실제로 칠해지는 높이
    const tall = big ? 27 : 14;
    const rise = big ? 22 : 16;
    t.x = Phaser.Math.Clamp(t.x, half + 1, this.scale.width - half - 1);
    const roof = this.ceiling(t.x - half) + tall + 4;
    const free = (y: number): boolean => ![...this.floats].some((f) => t.x + half > f.left && t.x - half < f.right && y > f.top && y - tall < f.bottom);
    // 보통은 위로 쌓고, 위쪽이 막혀 있으면 막힌 곳부터 아래로 쌓는다. 큰 주인은 몸 위에 겹쳐 띄운다
    const want = v.home.y - Math.min(v.tall, 84) + 6 + dy - rise;
    let end = want;
    while (end >= roof && !free(end)) end -= 2;
    if (end < roof) for (end = Math.max(want, roof); !free(end); ) end += 2;
    t.y = end + rise;
    const place = new Phaser.Geom.Rectangle(t.x - half, end - tall, t.width, tall);
    this.floats.add(place);
    this.tweens.add({ targets: t, y: end, duration: this.ms(420), ease: 'Cubic.easeOut' });
    this.tweens.add({
      targets: t, alpha: 0, delay: this.ms(560), duration: this.ms(240),
      onComplete: () => {
        this.floats.delete(place);
        t.destroy();
      },
    });
  }

  private bubble(v: Fighter, text: string): void {
    const t = this.add.text(0, 0, text, { fontFamily: FONT, fontSize: '12px', color: '#f0e8d8', wordWrap: { width: 110, useAdvancedWrap: true } }).setDepth(9701);
    const w = t.width + 10;
    const h = t.height + 6;
    const x = Phaser.Math.Clamp(Math.round(v.home.x - w / 2), 2, this.scale.width - w - 2);
    const y = Math.round(Math.max(this.ceiling(x) + 2, v.home.y - v.tall - h - 8));
    const g = this.add.graphics().setDepth(9700);
    g.fillStyle(0x181010, 0.82).fillRoundedRect(x, y, w, h, 4);
    g.lineStyle(1, 0xf0e8d8).strokeRoundedRect(x + 0.5, y + 0.5, w - 1, h - 1, 4);
    t.setPosition(x + 5, y + 3);
    this.time.delayedCall(this.ms(1500), () => {
      t.destroy();
      g.destroy();
    });
  }

  async play(events: BattleEvent[], hooks: PlayHooks): Promise<void> {
    this.playing = true;
    this.rush = false;
    this.mark(null);
    this.placeWarnings();
    for (const v of this.views.values()) if (v.side === 'enemy') v.tell('');
    try {
      for (let i = 0; i < events.length; i++) {
        const e = events[i]!;
        hooks.onEvent(e);
        // 한 사람이 연달아 오르면 마지막 레벨만 크게 띄운다
        if (e.t === 'level' && events.slice(i + 1).some((x) => x.t === 'level' && x.uid === e.uid)) continue;
        await this.show(e, hooks, events[i + 1]);
      }
      await this.gather();
    } finally {
      this.playing = false;
      this.spark = null;
      for (const v of this.views.values()) {
        // 이긴 자세는 전투 화면이 닫힐 때까지 둔다
        if (v.down || (this.battle.over === 'win' && v.side === 'ally')) continue;
        v.busy = false;
        v.pose(v.rest);
        v.settle();
      }
    }
  }

  /** 때리고 돌아오던 사람이 제자리에 설 때까지 기다린다 */
  private async gather(): Promise<void> {
    const away = (v: Fighter): boolean => !v.down && Math.hypot(v.sprite.x - v.home.x, v.sprite.y - v.home.y) > 2;
    for (let i = 0; i < 12 && [...this.views.values()].some(away); i++) await this.wait(40);
  }

  private async show(e: BattleEvent, hooks: PlayHooks, next?: BattleEvent): Promise<void> {
    const v = 'uid' in e ? this.views.get(e.uid) : undefined;
    // 여럿이 한꺼번에 맞거나 나으면 숫자를 거의 함께 띄운다
    const together = next !== undefined && next.t === e.t && 'uid' in next && 'uid' in e && next.uid !== e.uid;
    if (e.t !== 'damage' && e.t !== 'down' && e.t !== 'status' && e.t !== 'momentum') this.spark = null;
    switch (e.t) {
      case 'melee':
        return this.showMelee(e);
      case 'skill':
        return this.showSkill(e, hooks);
      case 'combo':
        return this.showCombo(e, hooks);
      case 'mobskill':
        return this.showMobSkill(e, hooks);
      case 'damage':
        return this.showDamage(e, together);
      case 'heal':
        if (v) {
          v.hp = e.hp;
          v.drawBar();
          this.pop(v, `+${e.amount}`, '#78d080');
          this.sfx('heal', 1.1, 0.6);
          await this.wait(together ? 40 : 110);
        }
        return;
      case 'mp':
        // 턴 끝에 조금씩 차는 마력까지 보여 주면 흐름이 끊긴다
        if (v && e.gain > v.maxMp * 0.08) {
          void this.fxOn('mpup', v);
          this.pop(v, `마력 +${e.gain}`, '#90b4e8');
          await this.wait(together ? 40 : 160);
        }
        return;
      case 'item':
        return v ? this.showItem(v, e) : undefined;
      case 'block':
        if (v) this.pop(v, '막음', '#f0d870');
        this.sfx('block');
        return this.wait(90);
      case 'miss':
        if (v) this.pop(v, '빗나감', '#ccc4b4');
        this.sfx('miss');
        return this.wait(120);
      case 'status':
        return v ? this.showStatus(v, e.status, e.on, together) : undefined;
      case 'row':
        if (v) await this.showRow(v, e.row, e.lane);
        return;
      case 'down':
        return v ? this.showDown(v) : undefined;
      case 'revive':
        if (v) {
          v.down = false;
          v.hp = e.hp;
          v.sprite.setAlpha(1);
          this.sfx('revive');
          void this.fxOn('revive', v);
          await this.wait(260);
          v.pose('idle');
          v.settle();
          this.pop(v, '일어섰다', '#f0d870');
        }
        return this.wait(200);
      case 'leave':
        if (v) await this.showLeave(v);
        return;
      case 'mastery':
        if (v) this.pop(v, `${MASTERY_NAMES[e.lv]}!`, '#f0d870', true, -8);
        this.sfx('mastery');
        return this.wait(320);
      case 'level':
        if (v) {
          v.hp = e.hp;
          v.maxHp = e.maxHp;
          void this.fxOn('levelup', v);
          this.pop(v, `레벨 ${e.level}`, '#f0d870', true);
        }
        this.sfx('levelup');
        return this.wait(together ? 180 : 300);
      case 'learn':
        hooks.onBanner(SKILLS[e.skill].name, '새 기술을 배웠다');
        this.sfx('learn');
        return this.wait(620);
      case 'charge':
        return v ? this.showCharge(v, e.skill, hooks) : undefined;
      case 'interrupt':
        if (v) {
          v.rest = 'idle';
          v.tell('');
          this.pop(v, '끊었다!', '#f0d870', true, -8);
          void this.fxOn('vital', v);
        }
        this.sfx('interrupt');
        this.shake(200, 0.008);
        return this.wait(320);
      case 'form':
        return v ? this.showForm(v, e.form, hooks) : undefined;
      case 'look':
        return v ? this.showLook(v, e.look) : undefined;
      case 'named':
        if (v) {
          void this.fx('ledger', v.home.x, v.home.y - v.tall - 14);
          this.sfx('name');
          if (e.count > 0) this.pop(v, `${e.count}획`, '#c83c2c', true);
        }
        return this.wait(420);
      case 'maxhp':
        if (v) {
          v.hp = e.hp;
          v.maxHp = e.maxHp;
        }
        return;
      case 'join': {
        const n = this.addView(e.unit);
        for (const x of this.views.values()) if (x.side === n.side && !x.busy) x.home = this.slot(x);
        this.rehome(n);
        void this.fxOn('poof', n);
        this.sfx('smoke');
        return this.wait(260);
      }
      case 'say':
        if (v) this.bubble(v, e.text);
        return this.wait(60);
      case 'scene':
        await this.gather();
        await hooks.onScene(e.id);
        return;
      case 'over':
        if (e.result !== 'win') return this.wait(300);
        await this.gather();
        for (const x of this.views.values()) if (x.side === 'ally' && !x.down) {
          x.busy = true;
          x.pose('win');
        }
        return this.wait(520);
      default:
        return;
    }
  }

  private home(v: Fighter): void {
    if (v.down) return;
    v.busy = true;
    v.pose(v.rest);
    void this.move(v, v.home.x, v.home.y, 130).then(() => {
      v.busy = false;
      if (v.down) return;
      v.away = false;
      v.drawBar();
      v.sprite.setDepth(v.home.y);
    });
  }

  private async dash(v: Fighter, to: Fighter, behind = false): Promise<void> {
    const dir = v.side === 'ally' ? 1 : -1;
    v.act += 1;
    v.busy = true;
    v.away = true;
    v.drawBar();
    if (HUGE.includes(v.mob)) {
      v.pose('ready');
      await this.move(v, v.home.x + dir * 22, v.home.y, 150, 'Quad.easeIn');
      return;
    }
    const reach = to.boss ? to.sprite.width * 0.4 : 30;
    const gap = Math.max(reach, v.boss ? v.sprite.width * 0.42 : 0) * (behind ? -1 : 1);
    v.sprite.setDepth(to.home.y + 1);
    const y = to.mob === 'orb' ? to.home.y + 24 : to.home.y;
    if (behind) {
      v.stop?.();
      void this.fx('smoke', v.sprite.x, v.sprite.y - 24);
      v.sprite.setAlpha(0);
      await this.wait(110);
      const x = Phaser.Math.Clamp(to.home.x - dir * gap, 20, this.scale.width - 20);
      v.sprite.setPosition(x, y).setFlipX(!v.body.flip).setAlpha(v.shade);
      v.shadow.setPosition(v.sprite.x, v.sprite.y);
      return;
    }
    v.pose('ready');
    await this.move(v, to.home.x - dir * gap, y, 130, 'Quad.easeIn');
  }

  private async showMelee(e: Extract<BattleEvent, { t: 'melee' }>): Promise<void> {
    const v = this.views.get(e.uid);
    const to = this.views.get(e.target);
    if (!v || !to || v.down) return;
    if (e.counter) {
      this.pop(v, '반격!', '#e0c0f0');
      this.sfx('counter');
    }
    await this.dash(v, to, e.behind);
    v.pose('strike');
    const c = this.body(to);
    const s = strikeOf(v.mob, v.cls);
    this.sfx(e.behind ? 'stab' : s.sfx, 0.94 + Math.random() * 0.12);
    void this.fx(s.fx, c.x, this.level(s.fx, to.home.y) ?? c.y, { flip: v.side === 'enemy' || e.behind === true });
    await this.wait(70);
    this.later(v, 170, () => {
      v.sprite.setFlipX(v.body.flip);
      this.home(v);
    });
  }

  private views2(ids: string[]): Fighter[] {
    return ids.flatMap((id) => this.views.get(id) ?? []);
  }

  private async showSkill(e: Extract<BattleEvent, { t: 'skill' }>, hooks: PlayHooks): Promise<void> {
    const v = this.views.get(e.uid);
    if (!v) return;
    const s = SKILLS[e.skill];
    const act = HERO_ACTS[e.skill];
    const targets = this.views2(e.targets);
    const lead = targets[0];
    // 한 턴 뒤에 떨어지는 별은 부를 때와 떨어질 때가 다르다
    if (e.skill === 'meteor' && !e.echo) {
      hooks.onBanner(s.name, '다음 턴 끝에 떨어진다');
      v.busy = true;
      v.pose('cast');
      this.sfx('buff');
      void this.fxOn('might', v);
      await this.wait(460);
      this.home(v);
      return;
    }
    if (!e.echo) {
      hooks.onBanner(s.name, MASTERY_NAMES[e.lv as 1 | 2 | 3 | 4] ?? '');
      v.act += 1;
      v.busy = true;
      v.pose('cast');
      await this.wait(230);
    }
    if (e.skill === 'backstab' && !e.echo) return; // 이어지는 근접 연출이 보여 준다
    if (!lead) return;
    if (act.how === 'close') {
      if (!e.echo) await this.dash(v, lead);
      v.pose('strike');
      this.hit(act);
      const c = this.body(lead);
      if (e.skill === 'pierce') void this.fx('bigslash', c.x + 24, c.y);
      else void this.fxOn(s.fx, lead);
      if (e.lv >= 3) this.time.delayedCall(this.ms(110), () => void this.fx('slash', c.x, c.y));
      await this.wait(Math.min(330, this.length(s.fx) * 0.45));
      this.later(v, 240, () => this.home(v));
      return;
    }
    await this.strew(act, s.fx, v, targets, e.skill === 'fire');
    if (e.skill === 'hell' && e.lv >= 3) for (const dx of [-34, 34]) this.time.delayedCall(this.ms(120), () => void this.fx('hellfire', lead.home.x + dx, lead.home.y + 2, { depth: 9050 }));
    await this.wait(Math.min(420, this.length(s.fx) * 0.5));
    if (!e.echo) this.home(v);
  }

  /** 소리와 흔들림, 번쩍임 */
  private hit(a: Pick<Act, 'sfx' | 'shake' | 'flash'>): void {
    this.sfx(a.sfx);
    if (a.shake) this.shake(...a.shake);
    if (a.flash) this.flash(260, ...a.flash);
  }

  /** 다가가지 않는 기술의 효과를 뿌린다 */
  private async strew(act: Act, fx: string, v: Fighter, targets: Fighter[], fromHand = false): Promise<void> {
    if (targets.length === 0) return;
    if (act.how === 'bolt') {
      const c = this.body(targets[0]!);
      const dir = v.side === 'ally' ? 1 : -1;
      this.sfx(act.sfx);
      const orb = this.add.sprite(v.sprite.x + dir * 22, v.sprite.y - Math.min(v.tall, 60) * (fromHand ? 0.75 : 0.6), ATLAS.fx[fx]!.sheet, `${fx}:0`).setDepth(9100).setFlipX(dir < 0);
      await new Promise<void>((ok) => this.tweens.add({ targets: orb, x: c.x, y: c.y, duration: this.ms(170), onComplete: () => ok() }));
      orb.destroy();
      void this.fxOn(fx, targets[0]!);
      return;
    }
    this.hit(act);
    if (act.how === 'wide' && targets.length > 0) void this.fxAmid(fx, targets);
    else if (act.how === 'self') void this.fxOn(fx, v);
    else for (const t of targets) void this.fxOn(fx, t);
  }

  private async showCombo(e: Extract<BattleEvent, { t: 'combo' }>, hooks: PlayHooks): Promise<void> {
    const pair = this.views2(e.uids);
    const targets = this.views2(e.targets);
    const act = COMBO_ACTS[e.combo];
    for (const v of pair) {
      v.act += 1;
      v.busy = true;
      v.pose('cast');
    }
    this.sfx('combo');
    await hooks.onCombo(e);
    if (act.at === 'target' && targets[0]) {
      const [a, b] = pair;
      if (a) void this.dash(a, targets[0]);
      if (b) await this.dash(b, targets[0], true);
      pair.forEach((v) => v.pose('strike'));
    } else pair.forEach((v) => v.pose(act.at === 'allies' ? 'win' : 'strike'));
    this.hit(act);
    if (act.at === 'none') this.spark = act.fx;
    else if (act.at === 'target' && targets[0]) void this.fxOn(act.fx, targets[0]);
    else if (targets.length > 0) void this.fxAmid(act.fx, targets);
    if (e.combo === 'stormcall') targets.forEach((t, i) => this.time.delayedCall(this.ms(140 + i * 110), () => void this.fxOn('thunder', t)));
    await this.wait(act.at === 'none' ? 120 : 480);
    for (const v of pair) this.later(v, 420, () => {
      v.sprite.setFlipX(v.body.flip);
      this.home(v);
    });
  }

  private async showMobSkill(e: Extract<BattleEvent, { t: 'mobskill' }>, hooks: PlayHooks): Promise<void> {
    const v = this.views.get(e.uid);
    if (!v) return;
    const s = MOB_SKILLS[e.skill];
    const act = MOB_ACTS[e.skill];
    const targets = this.views2(e.targets);
    const lead = targets[0];
    hooks.onBanner(s.name, '');
    v.tell('');
    v.rest = 'idle';
    v.act += 1;
    v.busy = true;
    v.pose(act.pose ?? (act.how === 'close' ? 'ready' : 'cast'));
    if (e.skill === 'surge') this.surface(v);
    await this.wait(v.boss ? 240 : 120);
    if (act.how === 'close' && lead) {
      await this.dash(v, lead);
      v.pose('strike');
      this.hit(act);
      void this.fxOn(s.fx, lead);
      await this.wait(Math.min(260, this.length(s.fx) * 0.35));
      if (e.note) await this.showNote(v, lead, e.note);
    } else {
      if (act.how !== 'self' && !act.pose) v.pose(v.boss ? 'cast' : 'strike');
      await this.strew(act, s.fx, v, act.how === 'self' ? [v] : targets);
      if (e.skill === 'dive') this.submerge(v);
      if (e.skill === 'foxstorm' && lead) this.time.delayedCall(this.ms(160), () => void this.fxAmid('foxstorm', targets));
      await this.wait(act.how === 'wide' ? Math.min(560, this.length(s.fx) * 0.5) : Math.min(260, this.length(s.fx) * 0.45));
    }
    this.later(v, 220, () => this.home(v));
  }

  /** 돌진을 받아 냈거나 씨름에서 이기고 졌을 때 */
  private async showNote(v: Fighter, to: Fighter, note: 'win' | 'lose' | 'stuck'): Promise<void> {
    if (note === 'lose') {
      this.pop(to, '넘어갔다', '#e87848', true);
      return this.wait(160);
    }
    this.pop(to, note === 'win' ? '되치기!' : '버텼다!', '#f0d870', true);
    this.sfx('interrupt');
    v.rest = note === 'win' ? 'fall' : 'stun';
    v.pose(v.rest);
    this.shake(300, 0.012);
    await this.wait(420);
  }

  private submerge(v: Fighter): void {
    v.hidden = true;
    v.rest = 'idle';
    this.tweens.add({ targets: v.sprite, alpha: 0, y: v.home.y + 40, duration: this.ms(320) });
    v.shadow.setVisible(false);
  }

  private surface(v: Fighter): void {
    v.hidden = false;
    v.stop?.();
    v.sprite.setPosition(v.home.x, v.home.y).setAlpha(1);
    v.shadow.setVisible(true);
    void this.fxOn('splash', v);
  }

  private async showDamage(e: Extract<BattleEvent, { t: 'damage' }>, together: boolean): Promise<void> {
    const v = this.views.get(e.uid);
    if (!v) return;
    v.hp = e.hp;
    v.drawBar();
    if (e.kind === 'cost') {
      this.pop(v, `-${e.amount}`, '#c83c2c', false, 14);
      return this.wait(90);
    }
    if (e.kind === 'poison' || e.kind === 'burn') {
      this.pop(v, `${e.amount}`, e.kind === 'burn' ? '#f0a048' : '#8ca850');
      this.sfx('status', 1, 0.5);
      return this.wait(together ? 40 : 120);
    }
    if (this.spark) {
      void this.fxOn(this.spark, v);
      this.sfx('fire', 0.9 + Math.random() * 0.4);
    }
    const heavy = e.kind === 'skill' && e.amount >= v.maxHp * (v.boss ? 0.06 : 0.35);
    this.pop(v, `${e.amount}`, e.crit ? '#fcc038' : v.side === 'ally' ? '#e87848' : '#ffffff', heavy || e.crit === true);
    if (e.crit) this.sfx('crit');
    else this.sfx('hurt', v.side === 'ally' ? 0.9 : 1.15, v.side === 'ally' ? 0.8 : 0.45);
    v.sprite.setTint(0xffffff).setTintMode(Phaser.TintModes.FILL);
    this.time.delayedCall(this.ms(60), () => {
      v.sprite.setTintMode(Phaser.TintModes.MULTIPLY);
      if (v.body.tint === null) v.sprite.clearTint();
      else v.sprite.setTint(v.body.tint);
    });
    if (heavy || e.crit) this.shake(170, heavy ? 0.011 : 0.006);
    if (!v.busy && !v.down && !v.hidden) {
      v.busy = true;
      v.pose('hurt');
      v.sprite.x = v.home.x + (v.side === 'ally' ? -5 : HUGE.includes(v.mob) ? 2 : 5);
      this.later(v, 210, () => this.home(v));
    }
    await this.wait(together ? 45 : heavy ? 230 : 150);
  }

  private async showStatus(v: Fighter, s: StatusId, on: boolean, together: boolean): Promise<void> {
    v.setStatus(on ? [...v.status.filter((x) => x !== s), s] : v.status.filter((x) => x !== s));
    if (s === 'hide') this.dim(v, on);
    if (s === 'under') {
      if (!on && v.hidden) this.surface(v);
      return;
    }
    const t = STATUS_TEXT[s];
    if (!on || !t) return;
    this.pop(v, t.text, t.good ? '#98d0b8' : '#b084c8', s === 'broken', -10);
    this.sfx(t.good ? 'buff' : 'debuff', 1, 0.6);
    await this.wait(together ? 40 : 140);
  }

  private async showRow(v: Fighter, row: 0 | 1, lane: number): Promise<void> {
    v.row = row;
    v.lane = lane;
    for (const x of this.views.values()) if (x.side === v.side) x.home = this.slot(x);
    v.busy = true;
    await this.move(v, v.home.x, v.home.y, 220);
    v.busy = false;
    for (const x of this.views.values()) if (x.side === v.side && !x.busy && !x.down) x.settle();
  }

  private async showItem(v: Fighter, e: Extract<BattleEvent, { t: 'item' }>): Promise<void> {
    v.pose('cast');
    v.busy = true;
    const to = this.views.get(e.target);
    this.sfx(e.item === 'wine' ? 'drink' : e.item === 'talisman' ? 'page' : 'eat');
    if (to) void this.fxOn(e.item === 'meat' ? 'heal' : e.item === 'wine' ? 'mpup' : e.item === 'ginseng' ? 'heal' : 'purify', to);
    await this.wait(320);
    this.home(v);
  }

  private async showLeave(v: Fighter): Promise<void> {
    v.down = true;
    v.tell('');
    v.sprite.setFlipX(!v.body.flip);
    v.pose('ready');
    v.drawBar();
    this.sfx('flee');
    await this.move(v, this.scale.width + 50, v.home.y, 320, 'Linear');
    // 화면 크기가 바뀌면 모두 제자리로 옮기므로 달아난 적은 아예 숨긴다
    v.sprite.setVisible(false);
    v.shadow.setVisible(false);
  }

  private async showDown(v: Fighter): Promise<void> {
    v.down = true;
    v.tell('');
    v.setStatus([]);
    v.drawBar();
    v.stop?.();
    // 맞고 물러나던 중에 쓰러져도 화면 크기가 바뀌면 제자리로 옮긴다
    v.busy = false;
    if (v.side === 'ally') {
      this.dim(v, false);
      v.sprite.setPosition(v.home.x, v.home.y);
      v.pose('down');
      this.sfx('ko_ally');
      return this.wait(260);
    }
    v.shadow.setVisible(false);
    if (v.boss) return this.showBossDown(v);
    this.sfx(v.mob === 'orb' ? 'orb_break' : 'ko');
    // 지워지는 것들은 네모난 조각으로 흩어진다
    const broken = v.mob !== undefined && (v.mob.startsWith('x') || v.mob.startsWith('lost'));
    void this.fxOn(broken ? 'delete' : 'poof', v);
    if (v.mob === 'orb') this.shake(360, 0.012);
    // 조각이 몸을 다 덮은 뒤에 감춘다
    if (broken) this.time.delayedCall(this.ms(250), () => v.sprite.setAlpha(0));
    else this.tweens.add({ targets: v.sprite, alpha: 0, duration: this.ms(200) });
    await this.wait(130);
  }

  private async showBossDown(v: Fighter): Promise<void> {
    v.pose('hurt');
    this.sfx('ko');
    this.shake(900, 0.014);
    this.flash(500);
    const spark = v.mob === 'gumiho' ? 'foxfire' : v.mob === 'bulgasari' ? 'coins' : 'poof';
    for (let i = 0; i < 6; i++) this.time.delayedCall(this.ms(130 * i), () => {
      void this.fx(spark, v.home.x + Phaser.Math.Between(-34, 34), v.home.y - Phaser.Math.Between(6, 70));
      this.sfx('blunt', 0.8 + i * 0.06, 0.6);
    });
    this.tweens.add({ targets: v.sprite, alpha: 0, delay: this.ms(300), duration: this.ms(700) });
    await this.wait(1100);
  }

  private async showCharge(v: Fighter, skill: MobSkillId, hooks: PlayHooks): Promise<void> {
    v.busy = true;
    v.rest = skill === 'rush' || skill === 'stomp' ? 'ready' : 'cast';
    v.pose(v.rest);
    const c = this.body(v);
    const spark = v.mob === 'gumiho' ? 'foxfire' : v.mob === 'bulgasari' ? 'ember' : 'alert';
    if (spark === 'alert') void this.fx('alert', c.x, v.home.y - v.tall - 12);
    else for (const [dx, dy] of [[-26, -10], [20, -26], [0, 12]] as const) void this.fx(spark, c.x + dx, c.y + dy);
    hooks.onBanner(MOB_SKILLS[skill].name, '다음 턴!');
    this.sfx(v.mob === 'tusk' ? 'snort' : 'charge');
    this.shake(400, 0.006);
    await this.wait(v.boss ? 640 : 380);
    v.busy = false;
  }

  private async showLook(v: Fighter, look: Unit['look']): Promise<void> {
    void this.fxOn('poof', v);
    this.sfx('smoke');
    await this.wait(160);
    const u = this.battle.units.find((x) => x.uid === v.uid)!;
    v.wear(bodyOf(this, { ...u, look, form: v.form }, (cls) => this.ranks[cls] ?? 0));
    v.home = this.slot(v);
    v.settle();
    await this.wait(260);
  }

  /** 모습이 바뀐다. 무엇이 바뀌는지에 따라 크게도 작게도 보여 준다 */
  private async showForm(v: Fighter, form: number, hooks: PlayHooks): Promise<void> {
    const u = this.battle.units.find((x) => x.uid === v.uid)!;
    const next = bodyOf(this, { ...u, look: null, form }, () => 0);
    const from = v.form;
    v.form = form;
    if (v.mob === 'orb') {
      v.wear(next);
      if (form > from) {
        void this.fxOn('orbglow', v);
        this.sfx('orb', 0.8 + form * 0.12);
      }
      return this.wait(180);
    }
    if (v.mob === 'shade') {
      v.wear(next);
      this.sfx('shadow');
      void this.fxOn('smoke', v);
      return this.wait(220);
    }
    if (v.mob === 'bulgasari') {
      v.wear(next);
      if (form === 2) {
        void this.fxOn('ember', v);
        this.flash(260, 240, 120, 40);
      }
      this.sfx(form === 2 ? 'bigfire' : 'iron');
      return this.wait(200);
    }
    // 구미호와 서생원은 본모습을 드러낸다
    const lord = v.mob as BossId;
    hooks.onBanner(MOBS[lord].name, lord === 'gumiho' ? '본모습' : '둔갑이 풀렸다');
    v.act += 1;
    v.busy = true;
    this.sfx(lord === 'gumiho' ? 'foxcry' : 'squeak');
    this.shake(700, 0.01);
    const old = v.body;
    for (let i = 0; i < 5; i++) {
      v.wear(i % 2 ? old : next);
      v.pose('cast');
      await this.wait(90);
    }
    v.wear(next);
    this.flash(380, 200, 248, 240);
    void this.fxOn('poof', v);
    v.pose('strike');
    await this.wait(620);
    this.home(v);
  }
}
