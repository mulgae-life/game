import Phaser from 'phaser';
import { FLOORS } from '../data/floors';
import { MASTERY_NAMES, MOB_SKILLS, SKILLS, STANCES } from '../data/skills';
import type { Battle, BattleEvent, MobSkillId, SkillId, StanceId, StatusId, Unit } from '../core/types';
import { BOSS_POSE, HERO_ROW, MOB_POSE, MOB_ROW, POSE, type Atlas } from '../assets';

interface View {
  uid: string;
  side: Unit['side'];
  boss: boolean;
  sheet: string;
  base: number;
  sprite: Phaser.GameObjects.Sprite;
  shadow: Phaser.GameObjects.Ellipse;
  home: { x: number; y: number };
  /** 몸의 대략적인 높이. 숫자와 효과를 띄울 자리를 정한다 */
  tall: number;
  hp: number;
  maxHp: number;
  bar: Phaser.GameObjects.Graphics | null;
  /** 쇠약에 걸린 적의 막대 옆에 붙는 표시 */
  curse: Phaser.GameObjects.Image | null;
  tag: Phaser.GameObjects.Text;
  busy: boolean;
  down: boolean;
  /** 숨어 있으면 옅게 그린다 */
  shade: number;
  /** 지금 움직임을 멈추고 기다리던 쪽을 풀어 준다 */
  stop: (() => void) | null;
  /** 새 동작을 시작할 때마다 커진다. 예약해 둔 되돌아가기가 새 동작을 끊지 않게 한다 */
  act: number;
  /** 머리 위에 떠 있는 숫자들의 높이. 다음 숫자는 그 위에 띄운다 */
  stack: number;
}

export interface PlayHooks {
  onEvent(e: BattleEvent): void;
  onBanner(text: string, sub: string): void;
}

const FONT = 'Galmuri11, sans-serif';
const STANCE_COLOR: Record<StanceId, string> = { normal: '#ccc4b4', assault: '#e87848', guard: '#90b4e8', first: '#f0d870', counter: '#e0c0f0' };
const STATUS_TEXT: Record<StatusId, string> = { double: '이중공격', hide: '투명', curse: '쇠약', stun: '마비', poison: '중독', vajra: '무적', charm: '홀림', steady: '' };
/** 가까이 다가가서 쓰는 기술 */
const CLOSE: SkillId[] = ['taegeuk', 'pierce', 'last', 'dance'];
/** 발밑을 기준으로 놓는 효과 */
const GROUNDED = new Set(['hellfire', 'heal', 'mpup', 'levelup', 'vajra', 'shock', 'curse']);
/** 화면 흔들림과 번쩍임을 줄여 달라고 한 기기 */
const CALM = window.matchMedia('(prefers-reduced-motion: reduce)');

export class BattleScene extends Phaser.Scene {
  private battle!: Battle;
  private views = new Map<string, View>();
  private bg: Phaser.GameObjects.Image | null = null;
  private sky: Phaser.GameObjects.Rectangle | null = null;
  private cursor!: Phaser.GameObjects.Text;
  private leaderMark!: Phaser.GameObjects.Text;
  private picking: { uids: string[]; done: (uid: string) => void; refuse: (uid: string) => string | null } | null = null;
  private playing = false;
  private rush = false;
  /** 전투 배속 */
  speed = 1;
  /** 캔버스 왼쪽 위에 얹힌 턴 표시판의 오른쪽 아래 모서리(CSS 픽셀). 글자가 그 밑에 숨지 않게 한다 */
  plate = { x: 0, y: 0 };

  constructor(private readonly atlas: Atlas) {
    super('battle');
  }

  create(): void {
    this.cursor = this.add.text(0, 0, '▼', { fontFamily: FONT, fontSize: '12px', color: '#f0d870', stroke: '#181010', strokeThickness: 3 }).setOrigin(0.5, 1).setDepth(9500).setVisible(false);
    this.leaderMark = this.add.text(0, 0, '▼', { fontFamily: FONT, fontSize: '12px', color: '#98d0b8', stroke: '#181010', strokeThickness: 3 }).setOrigin(0.5, 1).setDepth(9400).setVisible(false);
    this.input.on(Phaser.Input.Events.POINTER_DOWN, (p: Phaser.Input.Pointer) => this.tap(p));
    this.scale.on(Phaser.Scale.Events.RESIZE, this.relayout, this);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.scale.off(Phaser.Scale.Events.RESIZE, this.relayout, this));
  }

  // ───────── 열고 닫기 ─────────

  async open(b: Battle): Promise<void> {
    this.clear();
    this.battle = b;
    const def = FLOORS.find((f) => f.id === b.floor)!;
    this.sky = this.add.rectangle(0, 0, 10, 10, def.id === 'meadow' ? 0xacbcc4 : 0x181010).setOrigin(0).setDepth(-2);
    this.bg = this.add.image(0, 0, def.bg).setOrigin(0.5, 1).setDepth(-1);
    for (const u of b.units) this.addView(u);
    this.relayout();
    this.refreshIntents();
    this.time.addEvent({ delay: 460, loop: true, callback: () => this.breathe() });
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
    this.bg = this.sky = null;
    for (const o of [...this.children.list]) if (o !== this.cursor && o !== this.leaderMark) o.destroy();
  }

  private shake(ms: number, strength: number): void {
    if (!CALM.matches) this.cameras.main.shake(this.ms(ms), strength);
  }

  private flash(ms: number, r = 240, g = 232, b = 216): void {
    if (!CALM.matches) this.cameras.main.flash(this.ms(ms), r, g, b);
  }

  private addView(u: Unit): View {
    const boss = u.mob === 'gumiho';
    const sheet = u.cls ? 'heroes_battle' : boss ? 'gumiho' : 'mobs';
    const base = u.cls ? HERO_ROW[u.cls] * 8 : boss ? u.form * 5 : MOB_ROW[u.mob as keyof typeof MOB_ROW] * 5;
    const sprite = this.add.sprite(0, 0, sheet, base).setOrigin(boss ? 52 / 96 : 0.5, u.cls ? 61 / 64 : boss ? 91 / 96 : 45 / 48);
    const shadow = this.add.ellipse(0, 0, boss ? 62 : 26, boss ? 14 : 8, 0x181010, 0.4);
    const tag = this.add.text(0, 0, '', { fontFamily: FONT, fontSize: '12px', color: '#fff', stroke: '#181010', strokeThickness: 3 }).setOrigin(0.5, 1).setDepth(9000);
    const foe = u.side === 'enemy';
    const v: View = {
      uid: u.uid, side: u.side, boss, sheet, base, sprite, shadow, home: { x: 0, y: 0 },
      tall: u.cls ? 52 : boss ? 74 : u.mob === 'bat' ? 34 : 30, hp: u.hp, maxHp: u.maxHp,
      bar: foe ? this.add.graphics().setDepth(8000) : null, curse: foe ? this.add.image(0, 0, 'icons', 's_curse').setDepth(8000).setVisible(false) : null,
      tag, busy: false, down: false, shade: 1, stop: null, act: 0, stack: 0,
    };
    this.views.set(u.uid, v);
    return v;
  }

  // ───────── 자리 ─────────

  private relayout(): void {
    if (!this.battle || !this.bg || !this.sky) return;
    const { width: w, height: h } = this.scale;
    this.bg.setPosition(Math.floor(w / 2), h);
    this.sky.setSize(w, Math.max(0, h - 238)).setVisible(h > 240);
    for (const u of this.battle.units) {
      const v = this.views.get(u.uid);
      if (!v) continue;
      v.home = this.slot(u);
      if (!v.busy) this.settle(v);
    }
    this.placeMarks();
  }

  private slot(u: Unit): { x: number; y: number } {
    const { width: w, height: h } = this.scale;
    const spread = Math.min(1.25, Math.max(1, w / 260));
    const mid = w / 2;
    const top = h - Math.min(112, h * 0.5);
    const bottom = h - 14;
    const row = this.battle.units.filter((x) => x.side === u.side && x.row === u.row);
    if (u.mob === 'gumiho') return { x: Math.round(mid + 56 * spread), y: Math.round(h - 34) };
    if (this.battle.boss && u.side === 'enemy') return { x: Math.round(mid + (u.row === 0 ? 20 : 88) * spread), y: Math.round(u.row === 0 ? bottom - 2 : top - 4) };
    const lanes = Math.max(...row.map((x) => x.lane)) + 1;
    const t = lanes === 1 ? (u.row === 0 ? 0.62 : 0.3) : u.lane / (lanes - 1);
    const dx = (u.row === 0 ? 34 : 86) * spread + (lanes > 1 ? (t - 0.5) * -10 : 0);
    const y = top + (bottom - top) * (lanes === 1 ? t : 0.12 + t * 0.88) - (u.row === 1 ? 10 : 0);
    return { x: Math.round(mid + (u.side === 'ally' ? -dx : dx)), y: Math.round(y) };
  }

  private settle(v: View): void {
    v.sprite.setPosition(v.home.x, v.home.y).setDepth(v.home.y);
    v.shadow.setPosition(v.home.x, v.home.y).setDepth(v.home.y - 1);
    this.drawBar(v);
    v.tag.setPosition(v.home.x, v.home.y - v.tall - 4);
  }

  private drawBar(v: View): void {
    if (!v.bar) return;
    const w = v.boss ? 64 : 26;
    const x = v.home.x - w / 2;
    const y = v.home.y + 3;
    v.bar.clear();
    v.curse?.setPosition(x - 8, y + 1);
    if (v.down) {
      v.curse?.setVisible(false);
      return;
    }
    v.bar.fillStyle(0x181010).fillRect(x - 1, y - 1, w + 2, 5);
    v.bar.fillStyle(0x601818).fillRect(x, y, w, 3);
    v.bar.fillStyle(0xc83c2c).fillRect(x, y, Math.max(v.hp > 0 ? 1 : 0, Math.round((w * v.hp) / v.maxHp)), 3);
  }

  /** 적이 이번 턴에 취할 자세를 머리 위에 보여 준다 */
  refreshIntents(): void {
    for (const u of this.battle.units) {
      const v = this.views.get(u.uid);
      if (!v || v.side !== 'enemy') continue;
      const stunned = (u.status.stun ?? 0) > 0;
      if (u.hp <= 0 || u.gone) v.tag.setText('');
      else if (stunned) v.tag.setText('마비').setColor('#f0d870');
      else if (u.charging) v.tag.setText('기 모음!').setColor('#60ccd8');
      else if (u.stance !== 'normal') v.tag.setText(STANCES[u.stance].name).setColor(STANCE_COLOR[u.stance]);
      else v.tag.setText('');
    }
  }

  private breathe(): void {
    for (const v of this.views.values()) {
      if (v.busy || v.down) continue;
      const cur = Number(v.sprite.frame.name) - v.base;
      v.sprite.setFrame(v.base + (cur === 0 ? 1 : 0));
    }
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
    return x < this.plate.x / zoom ? this.plate.y / zoom : 0;
  }

  /** 누를 수 있는 대상을 밝히고 첫 대상을 가리킨다. 고를 수 없는 적을 누르면 refuse가 알려 준 까닭을 띄운다 */
  pick(uids: string[], done: (uid: string) => void, refuse: (uid: string) => string | null): void {
    this.cancelPick();
    if (uids.length === 0) return;
    this.picking = { uids: [...uids], done, refuse };
    // 같은 편인데 닿지 않는 대상만 흐리게 한다
    const side = this.views.get(uids[0]!)?.side;
    for (const [id, v] of this.views) if (!v.down && v.side === side && !uids.includes(id)) v.sprite.setAlpha(v.shade * 0.55);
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
    this.cursor?.setVisible(false);
    this.tweens.killTweensOf(this.cursor);
    for (const v of this.views.values()) if (!v.down) v.sprite.setAlpha(v.shade);
  }

  private pointAt(uid: string): void {
    const v = this.views.get(uid);
    if (!v) return;
    this.tweens.killTweensOf(this.cursor);
    this.cursor.setPosition(v.home.x, v.home.y - v.tall - (v.tag.text ? 16 : 4));
    this.tweens.add({ targets: this.cursor, y: '-=4', duration: 280, yoyo: true, repeat: -1 });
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
  private nearest(p: Phaser.Input.Pointer, uids: string[]): View | null {
    let best: View | null = null;
    let near = 44;
    for (const uid of uids) {
      const v = this.views.get(uid);
      if (!v) continue;
      const d = Phaser.Math.Distance.Between(p.x, p.y, v.home.x, v.home.y - v.tall / 2);
      if (d < near) {
        near = d;
        best = v;
      }
    }
    return best;
  }

  // ───────── 재생 ─────────

  private ms(base: number): number {
    return base / (this.speed * (this.rush ? 2.6 : 1));
  }

  private wait(ms: number): Promise<void> {
    return new Promise((ok) => this.time.delayedCall(this.ms(ms), ok));
  }

  private move(v: View, x: number, y: number, ms: number, ease = 'Cubic.easeOut'): Promise<void> {
    v.stop?.();
    return new Promise((ok) => {
      const tween = this.tweens.add({ targets: v.sprite, x, y, duration: this.ms(ms), ease, onUpdate: () => v.shadow.setPosition(v.sprite.x, v.sprite.y), onComplete: () => v.stop?.() });
      v.stop = () => {
        v.stop = null;
        tween.stop();
        ok();
      };
    });
  }

  /** 그사이 새 동작을 시작하지 않았을 때만 실행한다 */
  private later(v: View, ms: number, fn: () => void): void {
    const act = ++v.act;
    this.time.delayedCall(this.ms(ms), () => {
      if (v.act === act && !v.down) fn();
    });
  }

  private fx(name: string, x: number, y: number, o: { flip?: boolean; depth?: number; scale?: number } = {}): Promise<void> {
    const strip = this.atlas.fx[name];
    if (!strip) throw new Error(`효과가 없습니다: ${name}`);
    return new Promise((ok) => {
      const s = this.add.sprite(x, y, 'fx', `${name}:0`).setOrigin(0.5, GROUNDED.has(name) ? 1 : 0.5).setDepth(o.depth ?? 9100).setFlipX(o.flip ?? false).setScale(o.scale ?? 1);
      s.play(`fx:${name}`);
      s.anims.timeScale = this.speed * (this.rush ? 2.6 : 1);
      s.once(Phaser.Animations.Events.ANIMATION_COMPLETE, () => {
        s.destroy();
        ok();
      });
    });
  }

  private length(name: string): number {
    const s = this.atlas.fx[name]!;
    return (s.frames / s.fps) * 1000;
  }

  private body(v: View): { x: number; y: number } {
    return { x: v.home.x, y: v.home.y - Math.round(v.tall * 0.5) };
  }

  private fxOn(name: string, v: View, scale = 1): Promise<void> {
    const c = this.body(v);
    return this.fx(name, c.x, GROUNDED.has(name) ? v.home.y + 4 : c.y, { flip: v.side === 'ally', scale });
  }

  private pop(v: View, text: string, color: string, big = false, dy = 0): void {
    const t = this.add
      .text(v.home.x + Phaser.Math.Between(-5, 5), 0, text, { fontFamily: FONT, fontSize: big ? '24px' : '12px', color, stroke: '#181010', strokeThickness: big ? 5 : 3 })
      .setOrigin(0.5, 1)
      .setDepth(9600);
    const half = t.width / 2;
    const room = big ? 20 : 12;
    const rise = big ? 22 : 16;
    t.x = Phaser.Math.Clamp(t.x, half + 1, this.scale.width - half - 1);
    // 보통은 위로 쌓고, 위쪽이 막혀 있으면 막힌 곳부터 아래로 쌓는다
    const end = Math.max(this.ceiling(t.x - half) + t.height + v.stack, v.home.y - v.tall + 6 + dy - v.stack - rise);
    t.y = end + rise;
    v.stack += room;
    this.tweens.add({ targets: t, y: end, duration: this.ms(420), ease: 'Cubic.easeOut' });
    this.tweens.add({
      targets: t, alpha: 0, delay: this.ms(560), duration: this.ms(240),
      onComplete: () => {
        v.stack -= room;
        t.destroy();
      },
    });
  }

  private bubble(v: View, text: string): void {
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

  private pose(v: View, frame: number): void {
    v.sprite.setFrame(v.base + frame);
  }

  private strikePose(v: View): number {
    return v.sheet === 'heroes_battle' ? POSE.strike : v.boss ? BOSS_POSE.strike : MOB_POSE.strike;
  }

  async play(events: BattleEvent[], hooks: PlayHooks): Promise<void> {
    this.playing = true;
    this.rush = false;
    this.mark(null);
    for (const v of this.views.values()) if (v.side === 'enemy' && v.tag.text !== '기 모음!') v.tag.setText('');
    try {
      for (let i = 0; i < events.length; i++) {
        const e = events[i]!;
        hooks.onEvent(e);
        // 한 사람이 연달아 오르면 마지막 레벨만 크게 띄운다
        if (e.t === 'level' && events.slice(i + 1).some((x) => x.t === 'level' && x.uid === e.uid)) continue;
        await this.show(e, hooks);
      }
      await this.calm();
    } finally {
      this.playing = false;
      for (const v of this.views.values()) {
        if (v.down) continue;
        v.busy = false;
        this.pose(v, 0);
        this.settle(v);
      }
    }
  }

  /** 때리고 돌아오던 사람이 제자리에 설 때까지 기다린다 */
  private async calm(): Promise<void> {
    const away = (v: View): boolean => !v.down && Math.hypot(v.sprite.x - v.home.x, v.sprite.y - v.home.y) > 2;
    for (let i = 0; i < 12 && [...this.views.values()].some(away); i++) await this.wait(40);
  }

  private async show(e: BattleEvent, hooks: PlayHooks): Promise<void> {
    const v = 'uid' in e ? this.views.get(e.uid) : undefined;
    switch (e.t) {
      case 'melee':
        return this.showMelee(e);
      case 'skill':
        return this.showSkill(e, hooks);
      case 'mobskill':
        return this.showMobSkill(e, hooks);
      case 'damage':
        return this.showDamage(e);
      case 'heal':
        if (v) {
          v.hp = e.hp;
          this.drawBar(v);
          this.pop(v, `+${e.amount}`, '#78d080');
          await this.wait(110);
        }
        return;
      case 'mp':
        if (v && e.gain > 0) {
          void this.fxOn('mpup', v);
          this.pop(v, `마력 +${e.gain}`, '#90b4e8');
          await this.wait(260);
        }
        return;
      case 'item':
        if (v) {
          this.pose(v, POSE.cast);
          v.busy = true;
          const to = this.views.get(e.target);
          if (to) void this.fxOn(e.item === 'meat' ? 'heal' : 'mpup', to);
          await this.wait(320);
          this.home(v);
        }
        return;
      case 'block':
        if (v) this.pop(v, '막음', '#f0d870');
        return this.wait(90);
      case 'miss':
        if (v) this.pop(v, '빗나감', '#ccc4b4');
        return this.wait(120);
      case 'status':
        if (v && e.on && STATUS_TEXT[e.status]) {
          const good = e.status === 'double' || e.status === 'hide' || e.status === 'vajra';
          this.pop(v, STATUS_TEXT[e.status], good ? '#98d0b8' : '#b084c8', false, -10);
          await this.wait(140);
        }
        if (v && e.status === 'hide') {
          v.shade = e.on ? 0.45 : 1;
          v.sprite.setAlpha(v.shade);
        }
        if (v && e.status === 'curse') v.curse?.setVisible(e.on);
        return;
      case 'down':
        return v ? this.showDown(v) : undefined;
      case 'leave':
        if (v) {
          v.down = true;
          v.tag.setText('');
          v.sprite.setFlipX(true);
          this.pose(v, MOB_POSE.move);
          this.drawBar(v);
          await this.move(v, this.scale.width + 50, v.home.y, 320, 'Linear');
          // 화면 크기가 바뀌면 모두 제자리로 옮기므로 달아난 적은 아예 숨긴다
          v.sprite.setVisible(false);
          v.shadow.setVisible(false);
        }
        return;
      case 'mastery':
        if (v) this.pop(v, `${MASTERY_NAMES[e.lv]}!`, '#f0d870', true, -8);
        return this.wait(320);
      case 'level':
        if (v) {
          v.hp = e.hp;
          v.maxHp = e.maxHp;
          void this.fxOn('levelup', v);
          this.pop(v, `레벨 ${e.level}`, '#f0d870', true);
        }
        return this.wait(300);
      case 'learn':
        hooks.onBanner(SKILLS[e.skill].name, '새 기술을 배웠다');
        return this.wait(620);
      case 'charge':
        if (v) {
          v.busy = true;
          this.pose(v, BOSS_POSE.cast);
          const c = this.body(v);
          for (const [dx, dy] of [[-26, -10], [20, -26], [0, 12]] as const) void this.fx('foxfire', c.x + dx, c.y + dy);
          hooks.onBanner(MOB_SKILLS[e.skill].name, '다음 턴!');
          this.shake(400, 0.006);
          v.tag.setText('기 모음!').setColor('#60ccd8');
        }
        return this.wait(720);
      case 'form':
        return v ? this.showForm(v, e.form, hooks) : undefined;
      case 'join': {
        const n = this.addView(e.unit);
        n.home = this.slot(e.unit);
        this.settle(n);
        void this.fxOn('poof', n);
        return this.wait(260);
      }
      case 'say':
        if (v) this.bubble(v, e.text);
        return;
      case 'over':
        if (e.result !== 'win') return this.wait(300);
        await this.calm();
        for (const x of this.views.values()) if (x.side === 'ally' && !x.down) {
          x.busy = true;
          this.pose(x, POSE.win);
        }
        return this.wait(520);
      default:
        return;
    }
  }

  private home(v: View): void {
    if (v.down) return;
    v.busy = true;
    this.pose(v, 0);
    void this.move(v, v.home.x, v.home.y, 130).then(() => {
      v.busy = false;
      if (!v.down) v.sprite.setDepth(v.home.y);
    });
  }

  private async dash(v: View, to: View, behind = false): Promise<void> {
    const dir = v.side === 'ally' ? 1 : -1;
    const gap = (to.boss ? 44 : 30) * (behind ? -1 : 1);
    v.act += 1;
    v.busy = true;
    v.sprite.setDepth(to.home.y + 1);
    if (behind) {
      v.stop?.();
      void this.fx('smoke', v.sprite.x, v.sprite.y - 24);
      v.sprite.setAlpha(0);
      await this.wait(110);
      v.sprite.setPosition(to.home.x - dir * gap, to.home.y).setFlipX(true).setAlpha(v.shade);
      v.shadow.setPosition(v.sprite.x, v.sprite.y);
      return;
    }
    if (v.sheet === 'heroes_battle') this.pose(v, POSE.ready);
    else if (!v.boss) this.pose(v, MOB_POSE.move);
    await this.move(v, to.home.x - dir * gap, to.home.y, 130, 'Quad.easeIn');
  }

  private async showMelee(e: Extract<BattleEvent, { t: 'melee' }>): Promise<void> {
    const v = this.views.get(e.uid);
    const to = this.views.get(e.target);
    if (!v || !to || v.down) return;
    if (e.counter) this.pop(v, '반격!', '#e0c0f0');
    await this.dash(v, to, e.behind);
    this.pose(v, this.strikePose(v));
    const c = this.body(to);
    void this.fx(v.side === 'ally' ? 'slash' : v.boss ? 'claw' : 'bite', c.x, c.y, { flip: v.side === 'enemy' || e.behind === true });
    await this.wait(70);
    this.later(v, 170, () => {
      v.sprite.setFlipX(false);
      this.home(v);
    });
  }

  private async showSkill(e: Extract<BattleEvent, { t: 'skill' }>, hooks: PlayHooks): Promise<void> {
    const v = this.views.get(e.uid);
    if (!v) return;
    const s = SKILLS[e.skill];
    const targets = e.targets.map((id) => this.views.get(id)).filter((x): x is View => x !== undefined);
    hooks.onBanner(s.name, MASTERY_NAMES[e.lv as 1 | 2 | 3 | 4] ?? '');
    v.act += 1;
    v.busy = true;
    this.pose(v, POSE.cast);
    await this.wait(230);
    if (e.skill === 'backstab') return; // 이어지는 근접 연출이 보여 준다
    const lead = targets[0];
    if (!lead) return;
    if (CLOSE.includes(e.skill)) {
      await this.dash(v, lead);
      this.pose(v, POSE.strike);
      const c = this.body(lead);
      if (e.skill === 'pierce') void this.fx('bigslash', c.x + 24, c.y, { scale: 1 });
      else void this.fx(s.fx, c.x, c.y);
      if (e.lv >= 3) this.time.delayedCall(this.ms(110), () => void this.fx('slash', c.x, c.y));
      await this.wait(Math.min(330, this.length(s.fx) * 0.5));
      this.later(v, 240, () => this.home(v));
      return;
    }
    if (e.skill === 'fire' || e.skill === 'drain') {
      if (e.skill === 'fire') {
        const from = { x: v.sprite.x + 22, y: v.sprite.y - 40 };
        const c = this.body(lead);
        const orb = this.add.sprite(from.x, from.y, 'fx', 'firebolt:0').setDepth(9100);
        await new Promise<void>((ok) => this.tweens.add({ targets: orb, x: c.x, y: c.y, duration: this.ms(150), onComplete: () => ok() }));
        orb.destroy();
      }
      void this.fxOn(s.fx, lead);
    } else {
      for (const t of targets) void this.fxOn(s.fx, t);
      if (e.skill === 'hell') {
        if (e.lv >= 3) for (const dx of [-34, 34]) this.time.delayedCall(this.ms(120), () => void this.fx('hellfire', lead.home.x + dx, lead.home.y + 2, { depth: 9050 }));
        this.shake(420, 0.008);
      }
    }
    await this.wait(Math.min(420, this.length(s.fx) * 0.55));
    this.home(v);
  }

  private async showMobSkill(e: Extract<BattleEvent, { t: 'mobskill' }>, hooks: PlayHooks): Promise<void> {
    const v = this.views.get(e.uid);
    if (!v) return;
    const s = MOB_SKILLS[e.skill];
    const targets = e.targets.map((id) => this.views.get(id)).filter((x): x is View => x !== undefined);
    hooks.onBanner(s.name, '');
    v.tag.setText('');
    v.act += 1;
    v.busy = true;
    if (v.boss) this.pose(v, BOSS_POSE.cast);
    await this.wait(v.boss ? 240 : 120);
    const near: MobSkillId[] = ['kick', 'venom', 'scratch', 'leech', 'sweep', 'liver'];
    if (near.includes(e.skill) && targets[0]) {
      await this.dash(v, targets[0]);
      this.pose(v, this.strikePose(v));
    } else if (!v.boss) this.pose(v, MOB_POSE.strike);
    if (e.skill === 'foxstorm') {
      const xs = targets.map((t) => t.home.x);
      const ys = targets.map((t) => t.home.y);
      const mid = { x: (Math.min(...xs) + Math.max(...xs)) / 2, y: (Math.min(...ys) + Math.max(...ys)) / 2 - 24 };
      void this.fx('foxstorm', mid.x, mid.y);
      this.time.delayedCall(this.ms(160), () => void this.fx('foxstorm', mid.x + 12, mid.y - 14, { flip: true }));
      this.shake(620, 0.012);
      await this.wait(430);
    } else {
      for (const t of targets) void this.fxOn(s.fx, t);
      if (e.skill === 'callfox') void this.fxOn('poof', v);
      await this.wait(Math.min(260, this.length(s.fx) * 0.45));
    }
    this.later(v, 200, () => this.home(v));
  }

  private async showDamage(e: Extract<BattleEvent, { t: 'damage' }>): Promise<void> {
    const v = this.views.get(e.uid);
    if (!v) return;
    v.hp = e.hp;
    this.drawBar(v);
    if (e.kind === 'cost') {
      this.pop(v, `-${e.amount}`, '#c83c2c', false, 14);
      return this.wait(90);
    }
    if (e.kind === 'poison') {
      this.pop(v, `${e.amount}`, '#8ca850');
      return this.wait(120);
    }
    const heavy = e.kind === 'skill' && e.amount >= v.maxHp * (v.boss ? 0.06 : 0.35);
    this.pop(v, `${e.amount}`, e.crit ? '#fcc038' : v.side === 'ally' ? '#e87848' : '#ffffff', heavy || e.crit === true);
    v.sprite.setTint(0xffffff).setTintMode(Phaser.TintModes.FILL);
    this.time.delayedCall(this.ms(60), () => v.sprite.clearTint().setTintMode(Phaser.TintModes.MULTIPLY));
    if (heavy || e.crit) this.shake(170, heavy ? 0.011 : 0.006);
    if (!v.busy && !v.down) {
      v.busy = true;
      this.pose(v, v.sheet === 'heroes_battle' ? POSE.hurt : v.boss ? BOSS_POSE.hurt : MOB_POSE.hurt);
      const back = v.side === 'ally' ? -5 : 5;
      v.sprite.x = v.home.x + back;
      this.later(v, 210, () => this.home(v));
    }
    await this.wait(heavy ? 230 : 150);
  }

  private async showDown(v: View): Promise<void> {
    v.down = true;
    v.tag.setText('');
    this.drawBar(v);
    v.stop?.();
    if (v.side === 'ally') {
      v.sprite.setPosition(v.home.x, v.home.y).setAlpha(1);
      this.pose(v, POSE.down);
      return this.wait(220);
    }
    void this.fxOn('poof', v);
    v.shadow.setVisible(false);
    if (v.boss) {
      this.shake(900, 0.014);
      this.flash(500);
      for (let i = 0; i < 6; i++) this.time.delayedCall(this.ms(120 * i), () => void this.fx('foxfire', v.home.x + Phaser.Math.Between(-34, 34), v.home.y - Phaser.Math.Between(6, 70)));
      this.tweens.add({ targets: v.sprite, alpha: 0, duration: this.ms(900) });
      return this.wait(1000);
    }
    this.tweens.add({ targets: v.sprite, alpha: 0, duration: this.ms(200) });
    await this.wait(130);
  }

  private async showForm(v: View, form: number, hooks: PlayHooks): Promise<void> {
    hooks.onBanner('구미호', '본모습');
    v.act += 1;
    v.busy = true;
    // 본모습을 드러내면 걸려 있던 상태가 모두 풀린다
    v.curse?.setVisible(false);
    this.shake(700, 0.01);
    for (let i = 0; i < 5; i++) {
      v.base = (i % 2 ? 0 : form) * 5;
      this.pose(v, BOSS_POSE.cast);
      await this.wait(90);
    }
    v.base = form * 5;
    this.flash(380, 200, 248, 240);
    this.pose(v, BOSS_POSE.strike);
    await this.wait(620);
    this.home(v);
  }
}
