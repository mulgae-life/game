import Phaser from 'phaser';
import { BACKDROP, bossSheet } from '../assets';
import { BUDDY, called, has, posture, veiled } from '../core/battle';
import { dressIn } from '../core/party';
import type { Battle, BattleEvent, Dress, StatusId, Unit } from '../core/types';
import { ALL_FLOORS } from '../data/floors';
import { MOB_SKILLS, STANCES } from '../data/skills';
import type { Emote, Speaker } from '../data/story/step';
import { stack } from '../fonts';
import type { Plate } from '../scale';
import { flairOf, MOB_ACTS } from './battle/acts';
import { Effects, SWAY } from './battle/Effects';
import { Crowd } from './battle/Crowd';
import { Rival } from './battle/Rival';
import { bodyOf, Fighter, type Body, type Pose, type Spot } from './battle/Fighter';
import { Replay, type PlayHooks } from './battle/Replay';
import { FRONT, beside, lead, stand, throne, yardOf, type Ground } from './battle/stand';
import { arrowOf, tagsOf, type Sky } from './battle/tags';
import { glide } from './glide';
import { LOOKS } from './ground';
import type { Cue } from './Stage';

interface Picking {
  uids: string[];
  done: (uid: string) => void;
  refuse: (uid: string) => string | null;
  hover: (uid: string) => void;
  wide: boolean;
}
const FONT = stack('Galmuri11');
/** 배경 위쪽을 어둡게 덮는 겹 */
const SHADES = 5;
/** 배경 그림에서 땅이 시작하는 높이 */
const HORIZON = 104;
/** 하늘을 올려다볼 때 빈자리가 보이지 않게 배경 위로 더 늘여 두는 높이 */
const LOOKUP = 100;
/** 이보다 잦게 두드리면 재생을 재촉하던 손으로 본다(밀리초) */
const MASH = 350;
/** 새로 물은 뒤 누름을 흘려보내는 시간(밀리초). one은 두 번 누르기의 둘째 누름, mash는 재촉하던 손을 거른다 */
const GUARD = { one: 220, mash: 900 };
/** 머리 위에 뜨는 글자의 흔한 너비(도트) */
const WORD = 56;
/** 맨 앞사람의 발밑에 비워 두는 높이(도트). 체력 막대와 상태 그림이 들어간다 */
const HEEL = 16;
/** 머리 위의 세모가 다 보이는 높이(도트) */
const ARROW = 16;
/** 두 사람을 잇는 실이 매인 높이와, 가운데가 처지는 깊이(도트) */
const THREAD = { waist: 20, sag: 9 };
/** 두 사람을 잇는 상태와 실의 빛깔. 왕이 묶은 것은 붉은 실, 뜨개실이 엮은 것은 털실이다 */
const THREADS: readonly (readonly [StatusId, number])[] = [['tied', 0xc83c2c], ['snagged', 0xe8c878]];

export class BattleScene extends Phaser.Scene {
  battle!: Battle;
  readonly views = new Map<string, Fighter>();
  private bg: Phaser.GameObjects.Image[] = [];
  /** 배경보다 키가 큰 화면의 위쪽. 배경의 윗줄을 위로 늘이고 위로 갈수록 어둡게 덮는다 */
  private topping: Phaser.GameObjects.Image[] = [];
  private shades: Phaser.GameObjects.Rectangle[] = [];
  /** 양옆에 이은 배경을 덮는 어둠 */
  private sides: Phaser.GameObjects.Graphics | null = null;
  /** 하늘문의 배경 위로 이어지는 별. 다른 곳에서는 null */
  private stars: Phaser.GameObjects.Graphics | null = null;
  /** 한 실에 묶인 두 사람을 잇는 붉은 실 */
  private thread: Phaser.GameObjects.Graphics | null = null;
  private cursor!: Phaser.GameObjects.Text;
  private more: Phaser.GameObjects.Text[] = [];
  private leaderMark!: Phaser.GameObjects.Text;
  private warnings: Phaser.GameObjects.Text[] = [];
  private picking: Picking | null = null;
  private playing = false;
  /** 재생을 재촉하며 두드리는 중인지 */
  private mashing = false;
  private lastTap = 0;
  private askedAt = 0;
  private ranks: Partial<Record<string, Dress>> = {};
  readonly fx = new Effects(this, (x) => this.ceiling(x), () => this.signs().map((p) => ({ left: p.left / this.scale.zoom, right: p.right / this.scale.zoom, bottom: p.bottom / this.scale.zoom })));
  private readonly replay: Replay;
  private readonly crowd = new Crowd(this, {
    y: () => this.bg[0]!.y - this.bg[0]!.height + HORIZON,
    back: () => Math.min(...[...this.views.values()].filter((v) => v.side === 'ally').map((v) => v.home.x)),
    strip: (name, x, y, depth) => void this.fx.strip(name, x, y, { depth }),
    shake: (ms, strength) => this.fx.shake(ms, strength),
  });
  readonly rival = new Rival(this, {
    gap: (head) => {
      const [mine, foes] = (['ally', 'enemy'] as const).map((side) => [...this.views.values()].filter((v) => v.side === side));
      const [left, right] = [Math.max(...mine!.map((v) => v.home.x)), Math.min(...foes!.map((v) => v.home.x - v.body.wide[0]))];
      // 위쪽 판에 머리가 가려지지 않게 내려서되, 불가살이보다 앞으로 나오지는 않는다
      const lid = Math.max(0, ...this.plates().map((p) => p.bottom)) / this.scale.zoom;
      const ground = this.bg[0]!.y - this.bg[0]!.height + HORIZON + 30;
      return { x: Math.round((left + right) / 2), y: Math.round(Math.max(ground, Math.min(lid + head, ...foes!.map((v) => v.home.y)))) };
    },
    me: () => {
      const { cls } = [...this.views.values()].find((v) => v.uid === 'me')!;
      return { cls: cls!, rank: this.ranks[cls!] ?? 0 };
    },
    strip: (name, x, y, depth) => void this.fx.strip(name, x, y, { depth }),
    shake: (ms, strength) => this.fx.shake(ms, strength),
    lend: () => this.crowd.leave('dokkaebi'),
    calm: () => this.fx.calm,
  });
  /** 와 준 사람들을 보는 중이면 대화 상자가 덮는 높이(도트). 싸움판을 보고 있으면 null */
  private watching: number | null = null;
  /** 하늘에 뜬 용을 올려다보는 중 */
  private skyward = false;

  /** 캔버스 위쪽에 얹힌 판들을 왼쪽 것부터 알려 준다. 글자가 그 밑에 숨지 않게 한다 */
  plates: () => Plate[] = () => [];

  /** 그 판들과, 잠깐 떴다 사라지는 기술 이름 띠. 띠는 자주 바뀌어 사람들의 자리는 정하지 않고 말풍선만 비켜 간다 */
  signs: () => Plate[] = () => [];

  /** 캔버스 아래쪽에서 단추가 덮는 높이(CSS 픽셀)를 알려 준다. 사람이 그 위에 선다 */
  foot: () => number = () => 0;

  /** 휴대폰을 눕혔을 때 왼쪽에서 카메라 구멍이 파고든 폭(CSS 픽셀)을 알려 준다. 뒷줄이 그 밑에 서지 않게 한다 */
  notch: () => number = () => 0;

  constructor(sfx: (name: string, o?: Cue) => void) {
    super('battle');
    this.replay = new Replay(this, sfx);
  }

  create(): void {
    const arrow = (color: string, depth: number): Phaser.GameObjects.Text => this.add.text(0, 0, '▼', { fontFamily: FONT, fontSize: '12px', color, stroke: '#181010', strokeThickness: 3 }).setOrigin(0.5, 1).setDepth(depth).setVisible(false);
    this.cursor = arrow('#f0d870', 9500);
    this.more = Array.from({ length: 5 }, () => arrow('#f0d870', 9500));
    // 적의 머리 위 글과 겹치면 글이 읽혀야 한다
    this.leaderMark = arrow('#98d0b8', 8900);
    this.warnings = Array.from({ length: 4 }, () => this.add.text(0, 0, '!', { fontFamily: FONT, fontSize: '12px', color: '#fff', backgroundColor: '#c83c2c', padding: { x: 4, y: 0 } }).setOrigin(0.5, 1).setDepth(9300).setVisible(false));
    this.input.on(Phaser.Input.Events.POINTER_DOWN, (p: Phaser.Input.Pointer) => this.tap(p));
    this.input.on(Phaser.Input.Events.POINTER_MOVE, (p: Phaser.Input.Pointer) => this.hover(p));
    this.scale.on(Phaser.Scale.Events.RESIZE, this.relayout, this);
    this.events.on(Phaser.Scenes.Events.SLEEP, () => this.fx.resume());
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.scale.off(Phaser.Scale.Events.RESIZE, this.relayout, this));
  }

  /** 묶인 두 사람은 움직이는 동안에도 실로 이어져 있다 */
  update(): void {
    this.thread?.clear();
    for (const [mark, color] of THREADS) {
      const [a, c] = [...this.views.values()].filter((v) => v.status.includes(mark) && !v.down && !v.hidden);
      if (a && c) this.tether(a, c, color);
    }
  }

  /** 허리께에서 허리께로 늘어진 실을 도트로 찍는다 */
  private tether({ sprite: a }: Fighter, { sprite: c }: Fighter, thread: number): void {
    const g = this.thread!.setDepth(Math.max(a.depth, c.depth) + 0.5);
    const steps = Math.ceil(Math.max(Math.abs(c.x - a.x), Math.abs(c.y - a.y))) || 1;
    const dots = Array.from({ length: steps + 1 }, (_, i) => {
      const k = i / steps;
      return [Math.round(a.x + (c.x - a.x) * k), Math.round(a.y + (c.y - a.y) * k - THREAD.waist + Math.sin(Math.PI * k) * THREAD.sag)] as const;
    });
    for (const [color, grow] of [[0x181010, 1], [thread, 0]] as const) {
      g.fillStyle(color);
      for (const [x, y] of dots) g.fillRect(x - grow, y - grow, 1 + grow * 2, 1 + grow * 2);
      // 두 끝에 맨 매듭
      for (const [x, y] of [dots[0]!, dots.at(-1)!]) g.fillRect(x - 1 - grow, y - 1 - grow, 3 + grow * 2, 3 + grow * 2);
    }
  }

  // ───────── 열고 닫기 ─────────

  /** ready는 모두 자리에 선 뒤, 아직 화면이 밝아지기 전에 부른다 */
  async open(b: Battle, ready: () => void = () => undefined): Promise<void> {
    this.clear();
    this.battle = b;
    this.ranks = Object.fromEntries(b.units.filter((u) => u.cls).map((u) => [u.cls!, dressIn(u)]));
    const { region } = ALL_FLOORS.find((f) => f.id === b.floor)!;
    const key = BACKDROP[region];
    // 옆으로 아주 넓은 화면에서는 뒤집은 그림을 양옆에 잇는다
    this.bg = [0, -1, 1].map((side) => this.add.image(0, 0, key).setOrigin(0.5, 1).setDepth(-1).setFlipX(side !== 0));
    this.topping = this.bg.map((b) => this.add.image(0, 0, key).setOrigin(0.5, 0).setDepth(-3).setFlipX(b.flipX).setCrop(0, 1, b.width, 1));
    // 햇빛을 받는 곳의 하늘은 한 빛깔이라 덮지 않는다
    this.shades = LOOKS[region].sunlit ? [] : Array.from({ length: SHADES }, () => this.add.rectangle(0, 0, 1, 1, 0x08060c, 0.2).setOrigin(0).setDepth(-2));
    this.sides = this.add.graphics().setDepth(-0.9);
    this.stars = LOOKS[region].stars ? this.add.graphics().setDepth(-1.5) : null;
    this.thread = this.add.graphics();
    for (const u of b.units) this.addView(u);
    this.relayout();
    this.refreshIntents();
    ready();
    this.fx.flash(220);
    // 양쪽에서 미끄러져 들어온다. 그사이에 화면 크기가 바뀌어도 새 자리에 서도록 제자리에서 떨어진 만큼을 줄여 간다
    for (const v of this.views.values()) {
      const from = v.side === 'ally' ? -60 : 60;
      const slide = (dx: number): void => [v.sprite, v.shadow].forEach((o) => o.setX(v.home.x + dx));
      slide(from);
      this.tweens.addCounter({ from, to: 0, duration: 260, ease: 'Cubic.easeOut', onUpdate: (t) => slide(t.getValue() ?? 0) });
    }
    await this.fx.wait(300);
  }

  /** 지난 전투의 그림, 예약, 화면 효과를 모두 치운다 */
  private clear(): void {
    this.cancelPick();
    this.mark(null);
    this.tweens.killAll();
    this.time.removeAllEvents();
    this.fx.reset();
    this.replay.reset();
    this.fx.rush = false;
    this.crowd.reset();
    this.rival.reset();
    this.watching = null;
    this.skyward = false;
    this.cameras.main.setScroll(0, 0);
    this.views.clear();
    this.bg = [];
    this.topping = [];
    this.shades = [];
    this.sides = null;
    this.stars = null;
    this.thread = null;
    this.warnings.forEach((w) => w.setVisible(false));
    const keep = new Set<Phaser.GameObjects.GameObject>([this.cursor, this.leaderMark, ...this.more, ...this.warnings]);
    for (const o of [...this.children.list]) if (!keep.has(o)) o.destroy();
  }

  addView(u: Unit): Fighter {
    const v = new Fighter(this, u, this.bodyOf(u));
    // 저마다 다른 때에, 큰 몸은 더 천천히 숨 쉰다
    const nth = this.views.size;
    const delay = v.boss ? 760 : 430 + ((nth * 97) % 170);
    this.time.addEvent({ delay, startAt: (nth * 211) % delay, loop: true, callback: () => v.breathe() });
    this.views.set(u.uid, v);
    v.setStatus(Object.keys(u.status) as StatusId[]);
    if (u.hp <= 0) v.down = true;
    if ((u.status.hide ?? 0) > 0) this.dim(v, true);
    return v;
  }

  /** 길동무가 잠깐 뛰어든다. 숨 쉴 틈 없이 거들고 나가므로 가만히 선 모습은 없다 */
  visit(u: Unit): Fighter {
    const v = new Fighter(this, u, this.bodyOf(u));
    this.views.set(u.uid, v);
    v.home = this.slot(v);
    v.settle();
    return v;
  }

  dismiss(v: Fighter): void {
    this.views.delete(v.uid);
    v.destroy();
  }

  /** 몸 그림. 얼굴을 훔친 적은 그 직업이 승급한 옷까지 따라 입는다 */
  bodyOf(u: Unit): Body {
    return bodyOf(this, u, (cls) => this.ranks[cls] ?? 0);
  }

  dim(v: Fighter, on: boolean): void {
    v.shade = on ? 0.45 : 1;
    if (!v.hidden) v.sprite.setAlpha(v.shade);
  }

  // ───────── 자리 ─────────

  private relayout(): void {
    if (!this.battle || this.bg.length === 0) return;
    const { width: w, height: h } = this.scale;
    const side = this.bg[0]!.width;
    const above = h - this.bg[0]!.height;
    // 낮은 화면에서는 볼거리가 있는 위쪽이 보이게 배경을 내린다. 맨 뒷사람의 발은 땅 위에 남긴다
    const back = Math.min(...[...this.views.values()].filter((v) => v.body.hover === 0).map((v) => this.slot(v).y));
    const drop = Phaser.Math.Clamp(back - 6 - (above + HORIZON), 0, Math.max(0, -above));
    const over = Math.max(0, above + drop) + LOOKUP;
    this.bg.forEach((b, i) => {
      b.setPosition(Math.floor(w / 2) + (i === 0 ? 0 : i === 1 ? -side : side), h + drop);
      // 맨 윗줄에는 별이 있어 둘째 줄을 늘인다
      this.topping[i]!.setPosition(b.x, above + drop - over * 2).setScale(1, over);
    });
    // 겹칠수록 어두워지게 위에서부터 길이를 다르게 깐다. 와 준 사람들을 돌아보고 올려다볼 때 보이는 데까지 덮는다
    this.shades.forEach((s, i) => s.setPosition(-w, -LOOKUP).setSize(w * 2 + SWAY, LOOKUP + Math.round((above * (i + 1)) / (SHADES + 1))).setVisible(above > 0));
    this.shadeSides();
    this.sprinkle(above + drop);
    this.fx.fit();
    for (const v of this.views.values()) this.rehome(v);
    this.crowd.place();
    this.rival.place();
    if (this.watching !== null) {
      const at = this.crowd.lookout(this.watching, this.skyward);
      this.cameras.main.setScroll(at.x, at.y);
    }
    this.placeWarnings();
    this.spreadTags();
    this.placeMarks();
  }

  /** 뒤집어 이은 양옆은 바깥으로 갈수록 어둡게 덮는다. 같은 나룻배와 기둥이 마주 보는 것이 눈에 띄지 않게 한다 */
  private shadeSides(): void {
    const g = this.sides?.clear();
    const { width, height } = this.scale;
    const w = Math.floor(width / 2) - this.bg[0]!.width / 2;
    if (!g || w <= 0) return;
    const [ink, dark, tall] = [0x08060c, 0.72, height + LOOKUP + SWAY];
    g.fillGradientStyle(ink, ink, ink, ink, dark, 0, dark, 0).fillRect(0, -LOOKUP, w, tall);
    g.fillGradientStyle(ink, ink, ink, ink, 0, dark, 0, dark).fillRect(width - w, -LOOKUP, w, tall);
    // 와 준 사람들 쪽을 돌아볼 때 보이는 왼쪽까지 잇고, 화면이 흔들릴 때 드러나는 오른쪽 끝도 덮는다
    g.fillStyle(ink, dark).fillRect(-width, -LOOKUP, width, tall).fillRect(width, -LOOKUP, SWAY, tall);
  }

  /** 배경 그림의 위쪽 끝(top)보다 높은 하늘에 별을 뿌린다. 와 준 사람들을 올려다볼 때 보이는 왼쪽까지 덮는다 */
  private sprinkle(top: number): void {
    const g = this.stars?.clear();
    if (!g) return;
    const { width } = this.scale;
    const roll = (n: number): number => (n * 7919 + 13) % 997 / 997;
    const tall = Math.max(0, top) + LOOKUP;
    const many = Math.round((width * 2 * tall) / 520);
    for (let i = 0; i < many; i++) {
      const size = roll(i * 5 + 3) > 0.94 ? 2 : 1;
      g.fillStyle([0xf0e8d8, 0x8ca8e0, 0x6a5c9c, 0x4c4478][Math.floor(roll(i * 3 + 1) * 4)]!, 0.9).fillRect(Math.round(width * (1 - 2 * roll(i))), Math.round(top - 4 - roll(i * 11 + 7) * tall), size, size);
    }
  }

  rehome(v: Fighter): void {
    const from = v.home;
    v.home = this.slot(v);
    if (!v.busy) return v.settle();
    // 움직이는 중이면 다음 되돌아가기가 새 자리로 데려간다
    if (v.stop) return;
    // 이긴 자세나 기술을 쓰는 중이면 자세는 두고 자리만 함께 옮긴다
    const [dx, dy] = [v.home.x - from.x, v.home.y - from.y];
    for (const o of [v.sprite, v.shadow]) o.setPosition(o.x + dx, o.y + dy).setDepth(o.depth + dy);
  }

  slot(v: Fighter): Spot {
    const { width: w } = this.scale;
    const floor = this.scale.height - Math.round(this.foot() / this.scale.zoom);
    const ground: Ground = { left: Math.round(this.notch() / this.scale.zoom), right: w, height: Math.min(this.scale.height, floor + FRONT - HEEL), floor, roof: (from, to) => this.roof(from, to) };
    const yard = yardOf(v.side, ground);
    if (v.uid === BUDDY) {
      // 단추가 걷힌 재생 중에만 나오므로 화면의 아래 끝까지 내려서 앞줄과 떨어진다
      const p = lead(yard);
      return { ...p, y: Math.max(p.y, this.scale.height - FRONT) };
    }
    if (v.boss) {
      // 모습에 따라 키가 달라져도 발은 그 자리에 둔다
      const seat = throne(yard, ground, { wide: v.body.wide, tall: bossSheet(v.mob!).tall, rooted: v.rooted });
      return { ...seat, x: seat.x - v.near };
    }
    const lord = this.battle.boss !== null && v.side === 'enemy' ? [...this.views.values()].find((x) => x.boss) : undefined;
    if (lord) {
      const c = this.slot(lord);
      if (v.body.hover > 0) return { x: Math.round(c.x - 58 * Math.min(1.1, yard.spread)), y: c.y - 66 };
      const alone = ![...this.views.values()].some((x) => x.side === 'enemy' && x.row === 1 && !x.down);
      return beside(yard, w, { x: c.x, wide: lord.body.wide }, v.row, v.lane, { half: v.body.wide[1], alone });
    }
    /** 이 편의 한 줄에 몇이 서는지 */
    const lanes = (row: 0 | 1): number => Math.max(0, ...[...this.views.values()].filter((x) => x === v || (x.side === v.side && (!x.down || x.side === 'ally'))).filter((x) => x.row === row).map((x) => x.lane + 1));
    return stand(yard, v.row, v.lane, [lanes(0), lanes(1)]);
  }

  /** 적이 이번 턴에 하려는 일을 머리 위에 보여 준다 */
  refreshIntents(): void {
    for (const u of this.battle.units) {
      const v = this.views.get(u.uid);
      if (!v) continue;
      v.rest = this.restOf(u);
      if (!v.busy && !v.down) v.pose(v.rest);
      if (v.side !== 'enemy') continue;
      if (u.hp <= 0 || u.gone) v.tell('');
      else if (veiled(u)) v.tell('?', '#b084c8');
      else {
        const shown = posture(u);
        const stance = shown !== 'normal' ? shown : null;
        const text = u.tell?.text ?? (stance ? STANCES[stance].name : '');
        v.tell(text, u.tell?.tone === 'warn' ? '#f0a048' : u.tell ? '#98d0b8' : '#ccc4b4', stance, !u.tell);
      }
    }
    this.placeWarnings();
    this.spreadTags();
    this.placeMarks();
  }

  /** 머리 위의 글을 놓을 하늘 */
  private get sky(): Sky {
    const marks = this.warnings.filter((w) => w.visible).map((w) => ({ x: w.x - w.width / 2, y: w.y - w.height, w: w.width, h: w.height }));
    return { right: this.scale.width, roof: (from, to) => this.roof(from, to), marks };
  }

  /** 적의 머리 위 글이 서로 겹치거나 옆 적의 것으로 보이지 않게 놓는다 */
  private spreadTags(): void {
    const list = [...this.views.values()].filter((v) => !v.down && (v.side === 'enemy' || !v.hidden));
    const at = tagsOf(list.map((v) => v.stood), this.sky);
    list.forEach((v, i) => v.putTag(at[i]!));
  }

  /** 가만히 있을 때의 자세. 예고가 몸으로도 보이게 한다 */
  private restOf(u: Unit): Pose {
    if (has(u, 'sprawled')) return 'down';
    if (has(u, 'broken') && u.side === 'enemy') return flairOf(u).broken?.pose ?? 'stun';
    if (has(u, 'stun') && u.side === 'enemy') return 'stun';
    const p = u.plan;
    if (p?.kind === 'skill' && MOB_SKILLS[p.skill].duel) return (['ready', 'lean', 'back'] as const)[u.mem.lean ?? 1] ?? 'lean';
    const eager = p?.kind === 'skill' ? MOB_ACTS[p.skill].eager : undefined;
    if (eager) return eager;
    return u.charging ? (MOB_ACTS[u.charging.skill].brew ?? 'cast') : 'idle';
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
    if (uid !== null) this.askedAt = performance.now();
    this.leaderMark?.setData('uid', uid).setVisible(uid !== null);
    this.placeMarks();
  }

  private placeMarks(): void {
    const uid = this.leaderMark?.getData('uid') as string | null;
    const v = uid ? this.views.get(uid) : undefined;
    if (v) this.leaderMark.setPosition(v.home.x, Math.max(this.ceiling(v.home.x - 6) + ARROW, v.home.y - v.tall - 3));
    if (this.picking) this.pointAt(this.picking.uids[0]!);
  }

  /** 가로로 from부터 to까지를 덮은 위쪽 판의 아래 끝 */
  private roof(from: number, to: number): number {
    const { zoom } = this.scale;
    return Math.max(0, ...this.plates().filter((p) => p.right / zoom > from && p.left / zoom < to).map((p) => p.bottom / zoom));
  }
  /** 왼쪽 끝이 x인 글자가 올라갈 수 있는 가장 높은 자리 */
  private ceiling(x: number): number {
    return this.roof(x, x + WORD);
  }

  /** 누를 수 있는 대상을 밝히고 첫 대상을 가리킨다. 고를 수 없는 적을 누르면 refuse가 알려 준 까닭을 띄운다 */
  pick(uids: string[], on: Omit<Picking, 'uids' | 'wide'>, wide: boolean): void {
    this.cancelPick();
    if (uids.length === 0) return;
    this.picking = { uids: [...uids], ...on, wide };
    // 같은 편인데 닿지 않는 대상만 물러나 보이게 한다
    const side = this.views.get(uids[0]!)?.side;
    for (const [id, v] of this.views) v.recede(v.side === side && !uids.includes(id));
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
    this.game.canvas.style.cursor = '';
    for (const c of [this.cursor, ...this.more]) {
      c?.setVisible(false);
      if (c) this.tweens.killTweensOf(c);
    }
    for (const v of this.views.values()) v.recede(false);
  }

  private pointAt(uid: string): void {
    const p = this.picking;
    if (!p) return;
    const list = p.wide ? p.uids : [uid];
    const all = [...this.views.values()];
    const tags = all.flatMap((v) => v.tagAt ?? []);
    [this.cursor, ...this.more].forEach((c, i) => {
      const v = list[i] ? this.views.get(list[i]) : undefined;
      this.tweens.killTweensOf(c);
      c.setVisible(v !== undefined);
      if (!v) return;
      c.setPosition(v.home.x, arrowOf(v.head, v.tagAt, tags, all.flatMap((o) => (o === v || o.down || o.hidden ? [] : o.box)), this.sky));
      this.tweens.add({ targets: c, y: '-=4', duration: 280, yoyo: true, repeat: -1 });
    });
  }

  private finishPick(uid: string): void {
    const p = this.picking;
    this.cancelPick();
    p?.done(uid);
  }

  private tap(p: Phaser.Input.Pointer): void {
    const now = performance.now();
    const often = now - this.lastTap < MASH;
    this.lastTap = now;
    if (this.playing) {
      // 대화를 넘기느라 싸움터를 누르는 것은 재촉이 아니다
      this.fx.rush = !this.replay.telling;
      this.mashing = true;
      return;
    }
    this.mashing &&= often;
    if (!this.picking || now - this.askedAt < (this.mashing ? GUARD.mash : GUARD.one)) return;
    const { uids, refuse } = this.picking;
    const best = this.nearest(p, uids);
    if (best) {
      this.finishPick(best.uid);
      return;
    }
    const other = this.nearest(p, [...this.views.values()].filter((v) => v.side === 'enemy' && !v.down).map((v) => v.uid));
    const why = other && refuse(other.uid);
    if (why) this.fx.pop(other, why, '#ccc4b4', 0, other.tagAt ? -14 : 0);
  }

  /** 마우스를 올린 대상을 겨눈다 */
  private hover(p: Phaser.Input.Pointer): void {
    if (p.wasTouch) return;
    const v = this.picking && this.nearest(p, this.picking.uids);
    this.game.canvas.style.cursor = v ? 'pointer' : '';
    if (v) this.picking!.hover(v.uid);
  }

  /** 누른 자리에서 가장 가까운 대상. 너무 멀면 null. 주인의 몸 앞에 그려진 적을 눌렀으면 주인이 아니라 그 적이다 */
  private nearest(p: Phaser.Input.Pointer, uids: string[]): Fighter | null {
    const list = uids.flatMap((uid) => this.views.get(uid) ?? []);
    const lord = list.find((v) => v.boss);
    const over = lord ? list.filter((v) => v.depth > lord.depth && v.covers(p.x, p.y)) : [];
    let best: Fighter | null = null;
    let near = Infinity;
    for (const v of over.length > 0 ? over : list) {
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
    if (who === 'mirror' || who === 'sangun') this.rival.bob();
    else if (who && !v) this.crowd.bob(who);
    if (!v || v.busy || v.down) return;
    this.tweens.add({ targets: v.sprite, y: v.home.y - 5, duration: 90, yoyo: true, onComplete: () => !v.busy && v.settle() });
  }

  /** 머리 위에 말을 띄운다 */
  shoutOut(who: Speaker, text: string): void {
    const v = this.find(who);
    if (v) this.fx.bubble(v, text);
  }

  emote(who: Speaker, kind: Emote): void {
    const v = this.find(who);
    if (v) void this.fx.strip(kind, v.home.x, v.home.y - v.tall - 14);
  }

  /** 마지막 싸움에 누가 와서 뒤에 선다. quick이면 소란 없이 세워만 둔다 */
  async arrive(who: string, name: string, quick: boolean): Promise<void> {
    if (who === 'dragon') {
      const come = this.crowd.soar(quick || this.fx.calm);
      if (quick) return;
      this.skyward = true;
      await Promise.all([come, this.pan(600)]);
      return;
    }
    const done = this.crowd.add(who, name, quick || this.fx.calm);
    if (quick) return;
    await done;
    await this.fx.wait(260);
  }

  /** 용이 싸움터 위를 가로지른다 */
  flyby(): Promise<void> {
    return this.fx.calm ? this.fx.wait(300) : this.crowd.pass(this.fx.ms(1150));
  }

  /** 멀리 선 사람들을 rows줄까지 늘린다 */
  gather(rows: number, quick: boolean): void {
    this.crowd.gather(rows, quick || this.fx.calm);
  }

  /** 와 준 사람들이 times번 뛰어오른다 */
  cheer(times = 4): void {
    if (!this.fx.calm) this.crowd.hop(times);
  }

  /** 와 준 사람들 쪽을 올려다보거나 싸움판으로 돌아온다. hidden은 대화 상자가 덮는 높이(CSS 픽셀) */
  async watch(on: boolean, hidden: number, ms: number): Promise<void> {
    if (on === (this.watching !== null) && !this.skyward) return;
    this.watching = on ? hidden / this.scale.zoom : null;
    this.skyward = false;
    await this.pan(ms);
  }

  /** 사람들을 보는 동안 대화 상자가 덮는 높이가 달라졌다 */
  shade(hidden: number): void {
    const next = hidden / this.scale.zoom;
    if (this.watching === null || this.watching === next) return;
    this.watching = next;
    void this.pan(250);
  }

  private async pan(ms: number): Promise<void> {
    const to = this.watching === null ? { x: 0, y: 0 } : this.crowd.lookout(this.watching, this.skyward);
    const camera = this.cameras.main;
    this.tweens.killTweensOf(camera);
    if (ms === 0 || this.fx.calm) return void camera.setScroll(to.x, to.y);
    await glide(this, { targets: camera, scrollX: to.x, scrollY: to.y, duration: ms, ease: 'Sine.easeInOut', onUpdate: () => camera.setScroll(Math.round(camera.scrollX), Math.round(camera.scrollY)) });
  }

  /** 몸 가운데 위쪽의 자리. 캔버스 왼쪽 위에서 잰 CSS 픽셀 */
  headOf(who: Speaker): Spot {
    const v = this.find(who);
    if (!v) throw new Error(`싸움터에 없습니다: ${who}`);
    const { zoom } = this.scale;
    return { x: v.home.x * zoom, y: (v.home.y - v.tall * 0.72) * zoom };
  }

  quake(): void {
    this.fx.shake(500, 0.01);
  }

  burst(): void {
    this.fx.flash(420);
  }

  /** 한 턴의 사건을 보여 준다. 그동안 화면을 두드리면 더 빨리 넘어간다 */
  async play(events: BattleEvent[], hooks: PlayHooks): Promise<void> {
    this.playing = true;
    this.fx.rush = false;
    this.mark(null);
    this.placeWarnings();
    for (const v of this.views.values()) if (v.side === 'enemy') v.tell('');
    try {
      await this.replay.run(events, hooks);
    } finally {
      this.playing = false;
    }
  }
}
