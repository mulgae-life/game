import Phaser from 'phaser';
import { ATLAS, bossSheet, costume, HERO_ROW, MOB_POSE, MOB_POSES, mobSheet, POSE } from '../../assets';
import type { MobId, Rank, StanceId, StatusId, Unit } from '../../core/types';
import { MOBS, isBoss } from '../../data/mobs';
import { statusOf } from '../../data/status';
import { stack } from '../../fonts';
import { flairOf } from './acts';

export type Pose = 'idle' | 'breathe' | 'ready' | 'strike' | 'cast' | 'hurt' | 'stun' | 'down' | 'win' | 'lean' | 'back' | 'fall' | 'tail' | 'eat' | 'fly' | 'spit' | 'crash';

export interface Spot {
  x: number;
  y: number;
}

/** 몸 그림 한 벌. 서생원이 얼굴을 훔치거나 구미호가 본모습이 되면 바뀐다 */
export interface Body {
  sheet: string;
  /** 자세 이름을 칸 번호로 */
  frame(p: Pose): number;
  ox: number;
  oy: number;
  flip: boolean;
  tall: number;
  /** 발 가운데에서 몸 그림의 왼쪽 끝과 오른쪽 끝까지 */
  wide: [number, number];
  shadow: number;
  tint: number | null;
  /** 땅에서 떠 있는 높이. 그림자가 그만큼 아래에 진다 */
  hover: number;
  /** 아래쪽을 잘라 내는 높이. 갈라진 반쪽은 윗몸만 땅 위로 나와 있다 */
  cut?: number;
}

const FONT = stack('Galmuri11');
/** 고를 수 없는 적에게 입히는 빛깔 */
const FAR = 0x7c7c94;
/** 떠 있는 동안 날갯짓으로 오르내리는 폭 */
const FLAP = 3;
/** 체력 막대의 너비와, 발에서 막대까지 */
const BAR = { w: 28, down: 3 };
/** 껍데기 한 겹을 나타내는 네모의 너비와, 다음 네모까지 */
const PLATE = { w: 5, gap: 7 };
/** 갈라진 반쪽이 땅 위로 내놓는 몸의 몫 */
const HALF = 0.62;
/** 그 자세가 없는 그림이 대신 쓰는 자세 */
const INSTEAD: Partial<Record<Pose, Pose>> = { stun: 'hurt', down: 'hurt', win: 'idle', lean: 'ready', back: 'ready', fall: 'hurt', tail: 'strike', eat: 'strike', spit: 'strike', strike: 'cast', cast: 'ready', fly: 'idle', crash: 'hurt' };

const wideOf = ([x, , w]: [number, number, number, number], ox: number): [number, number] => [ox - x, x + w - ox];

function heroBody(cls: keyof typeof HERO_ROW, rank: Rank, mimic: boolean): Body {
  const base = HERO_ROW[cls] * 8;
  return {
    sheet: costume('heroes_battle', rank), ox: 0.5, oy: 61 / 64, flip: mimic, tall: 52, wide: [14, 14], shadow: 26, tint: mimic ? 0xd8b8e8 : null, hover: 0,
    frame: (p) => base + (p in POSE ? POSE[p as keyof typeof POSE] : POSE[(INSTEAD[p] ?? 'idle') as keyof typeof POSE] ?? 0),
  };
}

function bossBody(scene: Phaser.Scene, id: MobId, form: number): Body {
  const b = bossSheet(id);
  const { sheet } = b;
  const { hover = 0 } = MOBS[id];
  const cols = Math.floor(scene.textures.get(sheet).source[0]!.width / b.fw);
  const r = Math.min(flairOf({ mob: id }).row?.(form) ?? form, b.rows.length - 1);
  const row = b.rows[r]!;
  const at = (p: Pose): number => {
    // 여의주는 자세 대신 빛이 찬 만큼 그림이 바뀐다
    if (row.crack !== undefined) return p === 'hurt' || p === 'down' ? row.crack : (row[`glow${Math.min(4, form)}`] ?? 0);
    const own = (row as Partial<Record<Pose, number>>)[p];
    return own ?? (INSTEAD[p] ? at(INSTEAD[p]!) : (row.idle ?? 0));
  };
  return { sheet, ox: b.ox / b.fw, oy: b.oy / b.fh, flip: false, tall: b.tall, wide: wideOf(b.box, b.ox), shadow: hover > 0 ? 18 : Math.round(b.fw * 0.6), tint: null, hover, frame: (p) => r * cols + at(p) };
}

function mobBody(u: Unit): Body {
  const m = mobSheet(u.mob!);
  // 싸우면서 자라면 다음 줄의 그림을 쓴다
  const grown = m.grown?.[u.form - 1];
  const { tall, box } = grown ?? m;
  const { sunk, hover = 0 } = MOBS[u.mob!];
  const cut = u.mem.half ? Math.round(tall * (1 - HALF)) : 0;
  const base = (m.row + (grown ? u.form : 0)) * MOB_POSES;
  const pose = { ...MOB_POSE, ready: MOB_POSE.move, cast: MOB_POSE.move } as Partial<Record<Pose, number>>;
  const at = (p: Pose): number => pose[p] ?? (INSTEAD[p] ? at(INSTEAD[p]!) : 0);
  return { sheet: m.sheet, ox: 0.5, oy: (m.oy - cut) / m.fh, flip: false, tall: tall - cut, wide: wideOf(box, m.fw / 2), shadow: sunk ? 0 : 26, tint: null, hover, cut, frame: (p) => base + at(p) };
}

export function bodyOf(scene: Phaser.Scene, u: Unit, rankOf: (cls: keyof typeof HERO_ROW) => Rank): Body {
  if (u.cls) return heroBody(u.cls, u.arts.length as Rank, false);
  if (u.look) return heroBody(u.look, rankOf(u.look), true);
  return u.mob! in ATLAS.bosses ? bossBody(scene, u.mob!, u.form) : mobBody(u);
}

/** 전투에 서 있는 하나 */
export class Fighter {
  readonly uid: string;
  readonly side: Unit['side'];
  mob: Unit['mob'];
  readonly cls: Unit['cls'];
  readonly boss: boolean;
  row: 0 | 1;
  lane: number;
  form: number;
  /** 껍데기가 막아 줄 남은 수 */
  shell: number;
  /** 훔쳐 쓴 얼굴 */
  look: Unit['look'];
  body: Body;
  readonly sprite: Phaser.GameObjects.Sprite;
  readonly shadow: Phaser.GameObjects.Ellipse;
  home: Spot = { x: 0, y: 0 };
  hp: number;
  maxHp: number;
  readonly maxMp: number;
  readonly bar: Phaser.GameObjects.Graphics | null;
  readonly tag: Phaser.GameObjects.Text;
  readonly tagIcon: Phaser.GameObjects.Image;
  private marks: Phaser.GameObjects.Image[] = [];
  /** 숨어 있는 자리를 알리는 그림 */
  private trace: Phaser.GameObjects.Sprite | null = null;
  status: StatusId[] = [];
  busy = false;
  down = false;
  /** 물속이나 땅속에 숨었거나 삼켜져 보이지 않는 동안 */
  hidden = false;
  /** 숨어 있으면 옅게 그린다 */
  shade = 1;
  /** 가만히 있을 때의 자세. 기를 모으거나 굳었으면 달라진다 */
  rest: Pose = 'idle';
  /** 지금 움직임을 멈추고 기다리던 쪽을 풀어 준다 */
  stop: (() => void) | null = null;
  /** 새 동작을 시작할 때마다 커진다. 예약해 둔 되돌아가기가 새 동작을 끊지 않게 한다 */
  act = 0;
  /** 옆 사람의 글이나 몸과 겹치지 않게 머리 위 글을 올리고 옆으로 민 정도 */
  lift = 0;
  nudge = 0;
  /** 글을 펼 자리가 없어 자세를 그림만으로 알린다 */
  terse = false;
  /** 때리러 나가 제자리를 비운 동안. 빈자리에 체력 막대가 남지 않게 한다 */
  away = false;
  private lit = false;
  private hot = false;
  private far = false;
  private dye: number | null = null;

  constructor(
    private readonly scene: Phaser.Scene,
    u: Unit,
    body: Body,
    /** 가로로 from부터 to까지 놓이는 글자가 올라갈 수 있는 가장 높은 자리 */
    private readonly ceiling: (from: number, to: number) => number,
  ) {
    this.uid = u.uid;
    this.side = u.side;
    this.mob = u.mob;
    this.cls = u.cls;
    this.boss = isBoss(u.mob);
    this.row = u.row;
    this.lane = u.lane;
    this.form = u.form;
    this.shell = u.mem.shell ?? 0;
    this.look = u.look;
    this.hp = u.hp;
    this.maxHp = u.maxHp;
    this.maxMp = u.maxMp;
    this.body = body;
    this.shadow = scene.add.ellipse(0, 0, 10, 4, 0x181010, 0.4);
    this.sprite = scene.add.sprite(0, 0, body.sheet, body.frame('idle'));
    this.tag = scene.add.text(0, 0, '', { fontFamily: FONT, fontSize: '12px', color: '#fff', stroke: '#181010', strokeThickness: 3 }).setOrigin(0.5, 1).setDepth(9000);
    this.tagIcon = scene.add.image(0, 0, sheetOfIcon('tell_assault'), 'tell_assault').setDepth(9000).setVisible(false);
    // 주인의 체력은 화면 위쪽의 큰 막대에 나온다
    this.bar = u.side === 'enemy' && !this.boss ? scene.add.graphics().setDepth(8000) : null;
    this.wear(body);
  }

  get tall(): number {
    return this.body.tall;
  }

  /** 다가가지 않고 제자리에서 몸을 내미는지 */
  get rooted(): boolean {
    return this.mob !== undefined && MOBS[this.mob].rooted === true;
  }

  /** 알이나 애벌레가 깨어나 다른 것이 된다 */
  turnInto(u: Unit, body: Body): void {
    Object.assign(this, { mob: u.mob, form: u.form, shell: u.mem.shell ?? 0, hp: u.hp, maxHp: u.maxHp, rest: 'idle' });
    this.setStatus([]);
    this.wear(body);
  }

  /** 몸 그림을 바꾼다 */
  wear(body: Body): void {
    this.body = body;
    this.sprite.setTexture(body.sheet, body.frame(this.rest)).setOrigin(body.ox, body.oy).setFlipX(body.flip);
    const { width, height } = this.sprite.frame;
    if (body.cut) this.sprite.setCrop(0, 0, width, Math.round(height * body.oy));
    else this.sprite.setCrop();
    this.paint();
    this.shadow.setSize(Math.max(1, body.shadow), Math.max(1, Math.round(body.shadow * 0.28))).setVisible(body.shadow > 0 && !this.hidden && !this.down);
  }

  /** 맞는 순간 하얗게 번쩍인다 */
  light(on: boolean): void {
    this.lit = on;
    this.paint();
  }

  /** 잠깐 한 빛깔로 밝아진다. null이면 걷힌다 */
  wash(color: number | null): void {
    this.dye = color;
    this.paint();
  }

  /** 고를 수 없는 동안 한 걸음 물러난 듯 어둡게 그린다. 옅게 하면 뒤가 비쳐 사라지는 것처럼 보인다 */
  recede(on: boolean): void {
    if (on === this.far) return;
    this.far = on;
    this.paint();
  }

  private paint(): void {
    const { sprite } = this;
    sprite.setTintMode(this.lit ? Phaser.TintModes.FILL : this.dye !== null ? Phaser.TintModes.SCREEN : Phaser.TintModes.MULTIPLY);
    const tint = this.lit ? 0xffffff : (this.dye ?? (this.far ? FAR : this.hot ? 0xffb098 : this.body.tint));
    if (tint === null) sprite.clearTint();
    else sprite.setTint(tint);
  }

  pose(p: Pose): void {
    this.sprite.setFrame(this.body.frame(p));
  }

  breathe(): void {
    // 무너진 동안에는 붉게 달아올랐다 식기를 되풀이한다
    const hot = !this.down && !this.hot && this.status.includes('broken');
    if (hot !== this.hot) {
      this.hot = hot;
      this.paint();
    }
    if (this.busy || this.down) return;
    if (this.rest === 'fly') this.sprite.setY(this.home.y - (this.sprite.y < this.home.y ? 0 : FLAP));
    if (this.rest !== 'idle') return;
    this.pose(Number(this.sprite.frame.name) === this.body.frame('idle') ? 'breathe' : 'idle');
  }

  /** 제자리를 벗어나 있는지. 삼켜진 사람은 돌아오지 않고, 날갯짓으로 오르내리는 만큼은 제자리로 친다 */
  get astray(): boolean {
    return !this.down && !this.hidden && Math.hypot(this.sprite.x - this.home.x, this.sprite.y - this.home.y) > FLAP;
  }

  /** 움직이던 것을 멈추고 제자리에 세운다 */
  settle(): void {
    this.stop?.();
    this.away = false;
    this.sprite.setPosition(this.home.x, this.home.y).setDepth(this.home.y);
    this.shadow.setPosition(this.home.x, this.home.y + this.body.hover).setDepth(this.home.y - 1);
    this.placeTrace();
    this.drawBar();
    this.placeTag();
  }

  /** 숨은 자리에 그림을 되풀이해서 튼다. null이면 걷는다 */
  leaveTrace(name: string | null): void {
    this.trace?.destroy();
    this.trace = name === null ? null : this.scene.add.sprite(0, 0, ATLAS.fx[name]!.sheet, `${name}:0`).setOrigin(0.5, 1).play({ key: `fx:${name}`, repeat: -1 });
    this.placeTrace();
  }

  /** 발이 화면 아래로 내려선 큰 주인도 숨은 자리는 보이게 한다 */
  private placeTrace(): void {
    this.trace?.setPosition(this.home.x, Math.min(this.home.y + 4, this.scene.scale.height - 6)).setDepth(this.home.y - 0.5);
  }

  /** 머리 위의 글을 놓고, 위쪽 판에 막혀 내려온 만큼을 돌려준다 */
  placeTag(): number {
    this.tag.setVisible(!this.terse);
    const [icon, w] = this.tagWide;
    const left = Phaser.Math.Clamp(this.home.x - (icon + w) / 2 + this.nudge, 2, this.scene.scale.width - w - icon - 2);
    // 숨어 있으면 흙더미나 물결 바로 위에 놓는다
    const head = this.trace ? this.trace.y - this.trace.height : this.home.y - this.tall;
    const want = head - 4 - this.lift;
    const y = Math.max(this.ceiling(left, left + icon + w) + this.tag.height, want);
    this.tagIcon.setPosition(Math.round(left + 6), Math.round(y - 7));
    this.tag.setPosition(Math.round(left + icon + w / 2), Math.round(y));
    return y - want;
  }

  /** 머리 위의 자세 그림과 글이 저마다 차지하는 너비 */
  private get tagWide(): [number, number] {
    return [this.tagIcon.visible ? 14 : 0, this.tag.visible ? this.tag.width : 0];
  }

  /** 머리 위 글이 차지한 자리 */
  get tagBox(): Phaser.Geom.Rectangle {
    const [icon, w] = this.tagWide;
    return new Phaser.Geom.Rectangle(this.tag.x - w / 2 - icon, this.tag.y - 15, icon + w, 14);
  }

  /** 몸과 체력 막대가 차지한 자리. 옆 사람의 글이 바짝 붙지 않게 양옆을 조금 넓혀 잡는다 */
  get bulk(): Phaser.Geom.Rectangle[] {
    const { x, y } = this.home;
    const [l, r] = this.body.wide;
    const gap = 3;
    const body = new Phaser.Geom.Rectangle(x - l - gap, y - this.tall, l + r + gap * 2, this.tall);
    return this.bar ? [body, new Phaser.Geom.Rectangle(x - BAR.w / 2 - gap, y, BAR.w + gap * 2, BAR.down + 6)] : [body];
  }

  /** 머리 위에 예고를 띄운다. stance를 주면 그 자세의 작은 그림을 앞에 붙인다 */
  tell(text: string, color = '#ccc4b4', stance: Exclude<StanceId, 'normal'> | null = null): void {
    this.terse = false;
    this.tag.setText(text).setColor(color);
    this.tagIcon.setVisible(stance !== null);
    if (stance) this.tagIcon.setFrame(`tell_${stance}`);
    this.placeTag();
  }

  drawBar(): void {
    if (!this.bar) return;
    this.bar.clear();
    const seen = !this.down && !this.hidden && !this.away;
    for (const m of this.marks) m.setVisible(seen);
    if (!seen) return;
    const { w } = BAR;
    const x = this.home.x - w / 2;
    const y = this.home.y + (this.body.hover > 0 ? 6 : BAR.down);
    this.bar.fillStyle(0x181010).fillRect(x - 1, y - 1, w + 2, 5);
    this.bar.fillStyle(0x601818).fillRect(x, y, w, 3);
    this.bar.fillStyle(0xc83c2c).fillRect(x, y, Math.max(this.hp > 0 ? 1 : 0, Math.round((w * this.hp) / this.maxHp)), 3);
    // 껍데기는 막대 위에 남은 수만큼 놓는다
    for (let i = 0; i < this.shell; i++) {
      const at = x + i * PLATE.gap;
      this.bar.fillStyle(0x181010).fillRect(at - 1, y - 6, PLATE.w + 2, 5);
      this.bar.fillStyle(0xe0c890).fillRect(at, y - 5, PLATE.w, 3);
    }
    this.marks.forEach((m, i) => m.setPosition(x + 5 + i * 11, y + 10));
  }

  /** 걸린 상태를 막대 아래에 작은 그림으로 늘어놓는다 */
  setStatus(list: StatusId[]): void {
    this.status = list;
    if (!this.bar) return;
    this.marks.forEach((m) => m.destroy());
    this.marks = list.flatMap((s) => statusOf(s).icon ?? []).slice(0, 4).map((name) => this.scene.add.image(0, 0, sheetOfIcon(name), name).setDepth(8001));
    this.drawBar();
  }
}

/** 아이콘은 여러 장에 나뉘어 있다 */
function sheetOfIcon(name: string): string {
  const at = ATLAS.icons[name];
  if (!at) throw new Error(`아이콘이 없습니다: ${name}`);
  return at.sheet;
}
