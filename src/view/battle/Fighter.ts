import Phaser from 'phaser';
import { ATLAS, bossSheet, costume, HERO_ROW, MOB_POSE, MOB_POSES, mobSheet, POSE } from '../../assets';
import { hangs } from '../../core/battle';
import { dressIn } from '../../core/party';
import type { Dress, MobId, StanceId, StatusId, Unit } from '../../core/types';
import { MOBS, isBoss } from '../../data/mobs';
import { statusOf } from '../../data/status';
import { stack } from '../../fonts';
import { flairOf, type Dip } from './acts';
import { SWAY } from './Effects';
import { whiten } from '../whiten';
import { formsOf, inked, shared, type Box, type Head, type Stood, type Tag } from './tags';

export type Pose = 'idle' | 'breathe' | 'ready' | 'strike' | 'cast' | 'hurt' | 'stun' | 'down' | 'win' | 'lean' | 'back' | 'fall' | 'tail' | 'eat' | 'fly' | 'spit' | 'crash' | 'hide' | 'pulled' | 'dark' | 'parry' | 'trance' | 'burst' | 'tangled' | 'dizzy' | 'stuck' | 'drop' | 'gag' | 'stamp' | 'tea' | 'gulp' | 'bow' | 'hang' | 'buried' | 'fix' | 'hush' | 'upset';

export interface Spot {
  x: number;
  y: number;
  /** 겹칠 때 견주는 높이. 없으면 발의 높이로 견준다 */
  z?: number;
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
  /** 모습에 따라 몸에 위에서 아래로 번지는 두 빛깔 */
  dip?: Dip;
  /** 땅에서 떠 있는 높이. 그림자가 그만큼 아래에 진다 */
  hover: number;
  /** 막대나 줄에 매달려 바닥에서 떨어진 높이. 서는 자리는 바닥 그대로고 그림만 올라간다 */
  lift: number;
  /** 남의 줄에 끌려 올라가 있는지 */
  hauled?: boolean;
  /** 아래쪽을 잘라 내는 높이. 갈라진 반쪽은 윗몸만 땅 위로 나와 있다 */
  cut?: number;
}

const FONT = stack('Galmuri11');
/** 고를 수 없는 적에게 입히는 빛깔 */
const FAR = 0x7c7c94;
/** 떠 있는 동안 날갯짓으로 오르내리는 폭 */
const FLAP = 3;
/** 체력 막대의 너비와, 발에서 막대까지. 떠 있는 것의 막대는 float만큼 내려온다 */
const BAR = { w: 28, down: 3, float: 6 };
/** 껍데기 한 겹을 나타내는 네모의 너비와, 다음 네모까지. 막대보다 up만큼 위에 놓인다 */
const PLATE = { w: 5, gap: 7, up: 6 };
/** 막대 아래에 놓이는 상태 그림의 아래 끝. 막대에서 잰다 */
const MARKS = 16;
/** 머리 위의 글 앞에 붙는 자세 그림의 너비 */
const TELL = 14;
/** 매달린 것이 떨어진 높이와, 바닥에서 막대의 아래 끝까지. 막대의 너비와 굵기, 줄을 맨 자리에서 막대 끝까지 */
const PERCH = { lift: 18, up: 56, w: 30, h: 5, end: 4 };
/** 줄에 끌려 올라간 높이와, 몸을 감은 줄의 굵기 */
const HAUL = { lift: 26, w: 4 };
/** 갈라진 반쪽이 땅 위로 내놓는 몸의 몫 */
const HALF = 0.62;
/** 그 자세가 없는 그림이 대신 쓰는 자세 */
const INSTEAD: Partial<Record<Pose, Pose>> = { stun: 'hurt', down: 'hurt', win: 'idle', lean: 'ready', back: 'ready', fall: 'hurt', tail: 'strike', eat: 'strike', spit: 'strike', strike: 'cast', cast: 'ready', fly: 'idle', crash: 'hurt', hide: 'ready', pulled: 'hurt', dark: 'idle', parry: 'ready', trance: 'idle', burst: 'hurt', tangled: 'hurt', dizzy: 'hurt', stuck: 'hurt', drop: 'hurt', gag: 'hurt', stamp: 'cast', tea: 'idle', bow: 'ready', hang: 'hurt', buried: 'hurt', fix: 'hurt', hush: 'hurt', upset: 'hurt' };

const wideOf = ([x, , w]: [number, number, number, number], ox: number): [number, number] => [ox - x, x + w - ox];

export function heroBody(cls: keyof typeof HERO_ROW, rank: Dress, mimic: boolean): Body {
  const base = HERO_ROW[cls] * 8;
  return {
    sheet: costume('heroes_battle', rank), ox: 0.5, oy: 61 / 64, flip: mimic, tall: 52, wide: [14, 14], shadow: 26, tint: mimic ? 0xd8b8e8 : null, hover: 0, lift: 0,
    frame: (p) => base + (p in POSE ? POSE[p as keyof typeof POSE] : POSE[(INSTEAD[p] ?? 'idle') as keyof typeof POSE] ?? 0),
  };
}

function bossBody(scene: Phaser.Scene, id: MobId, form: number): Body {
  const b = bossSheet(id);
  const { sheet } = b;
  const { hover = 0, sunk } = MOBS[id];
  const cols = Math.floor(scene.textures.get(sheet).source[0]!.width / b.fw);
  const flair = flairOf({ mob: id });
  const r = Math.min(flair.row?.(form) ?? form, b.rows.length - 1);
  const row = b.rows[r]!;
  const still = flair.still?.[form];
  const at = (p: Pose): number => {
    // 여의주는 자세 대신 빛이 찬 만큼 그림이 바뀐다
    if (row.crack !== undefined) return p === 'hurt' || p === 'down' ? row.crack : (row[`glow${Math.min(4, form)}`] ?? 0);
    if (still && p === 'idle') return at(still[0]);
    if (still && p === 'breathe') return at(still[1]);
    const own = (row as Partial<Record<Pose, number>>)[p];
    return own ?? (INSTEAD[p] ? at(INSTEAD[p]!) : (row.idle ?? 0));
  };
  return { sheet, ox: b.ox / b.fw, oy: b.oy / b.fh, flip: false, tall: b.talls?.[r] ?? b.tall, wide: wideOf(b.box, b.ox), shadow: sunk ? 0 : hover > 0 ? 18 : Math.round(b.fw * 0.6), tint: null, dip: flair.dip?.(form), hover, lift: 0, frame: (p) => r * cols + at(p) };
}

function mobBody(scene: Phaser.Scene, u: Unit): Body {
  const m = mobSheet(u.mob!);
  // 싸우면서 자라면 다음 줄의 그림을 쓴다
  const grown = m.grown?.[u.form - 1];
  const { tall, box } = grown ?? m;
  const { sunk, hover = 0 } = MOBS[u.mob!];
  const cut = u.mem.half ? Math.round(tall * (1 - HALF)) : 0;
  const hauled = !!u.mem.hung;
  const lift = hangs(u) ? PERCH.lift : hauled ? HAUL.lift : 0;
  const base = (m.row + (grown ? u.form : 0)) * MOB_POSES;
  const pose = { ...MOB_POSE, ready: MOB_POSE.move, cast: MOB_POSE.move } as Partial<Record<Pose, number>>;
  const at = (p: Pose): number => pose[p] ?? (INSTEAD[p] ? at(INSTEAD[p]!) : 0);
  return { sheet: u.mem.odd ? whiten(scene, m.sheet) : m.sheet, ox: 0.5, oy: (m.oy - cut + lift) / m.fh, flip: false, tall: tall - cut + lift, wide: wideOf(box, m.fw / 2), shadow: sunk ? 0 : lift ? 18 : 26, tint: null, hover, lift, hauled, cut, frame: (p) => base + at(p) };
}

export function bodyOf(scene: Phaser.Scene, u: Unit, rankBy: (cls: keyof typeof HERO_ROW) => Dress): Body {
  if (u.cls) return heroBody(u.cls, dressIn(u), false);
  if (u.look) return heroBody(u.look, rankBy(u.look), true);
  const body = u.mob! in ATLAS.bosses ? bossBody(scene, u.mob!, u.form) : mobBody(scene, u);
  // 몹의 그림은 왼쪽을 본다. 거들러 온 길동무는 적을 보게 뒤집는다
  return u.side === 'enemy' ? body : { ...body, flip: true, wide: [body.wide[1], body.wide[0]] };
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
  /** 제자리보다 앞으로 다가온 거리. 밀려나면 0보다 작다 */
  near = 0;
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
  /** 매달리는 것이 붙잡는 막대와 줄. 내려와 있는 동안에도 남아, 다시 오를 것을 알린다 */
  private perch: Phaser.GameObjects.Graphics | null;
  /** 숨어 있는 자리를 알리는 그림 */
  private trace: Phaser.GameObjects.Sprite | null = null;
  status: StatusId[] = [];
  busy = false;
  down = false;
  /** 숨었거나 붙들려 보이지 않는 동안 */
  hidden = false;
  /** 뻗어서 옆으로 누운 동안 */
  private laid = false;
  /** 숨어 있으면 옅게 그린다 */
  shade = 1;
  /** 가만히 있을 때의 자세. 기를 모으거나 굳었으면 달라진다 */
  rest: Pose = 'idle';
  /** 지금 움직임을 멈추고 기다리던 쪽을 풀어 준다 */
  stop: (() => void) | null = null;
  /** 새 동작을 시작할 때마다 커진다. 예약해 둔 되돌아가기가 새 동작을 끊지 않게 한다 */
  act = 0;
  /** 머리 위에 띄울 글의 꼴. 긴 것부터 적는다 */
  private forms: string[] = [];
  /** 글을 놓은 자리. 띄운 글이 없으면 null */
  tagAt: Tag | null = null;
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
    this.perch = u.mob && MOBS[u.mob].trait?.id === 'cling' ? scene.add.graphics() : null;
    this.sprite = scene.add.sprite(0, 0, body.sheet, body.frame('idle'));
    this.tag = scene.add.text(0, 0, '', { fontFamily: FONT, fontSize: '12px', color: '#fff', stroke: '#181010', strokeThickness: 3 }).setOrigin(0.5, 1).setDepth(9000);
    this.tagIcon = scene.add.image(0, 0, sheetOfIcon('tell_assault'), 'tell_assault').setDepth(9000).setVisible(false);
    // 주인의 체력은 화면 위쪽의 큰 막대에 나온다
    this.bar = u.side === 'enemy' && !this.boss ? scene.add.graphics().setDepth(8000) : null;
    this.wear(body);
  }

  get tall(): number {
    const { tall, wide } = this.body;
    return this.laid ? wide[0] + wide[1] : tall;
  }

  /** 화면에서 아주 걷어 낸다 */
  destroy(): void {
    this.stop?.();
    this.leaveTrace(null);
    this.setStatus([]);
    for (const o of [this.sprite, this.shadow, this.tag, this.tagIcon, this.bar, this.perch]) o?.destroy();
  }

  /** 옆으로 눕거나 일어선다 */
  lay(on: boolean): void {
    this.laid = on;
    this.rest = on ? 'down' : 'idle';
    this.wear(this.body);
  }

  /** 아랫몸이 물에 잠기거나 바닥에 박혀 있는지 */
  get rooted(): boolean {
    return this.mob !== undefined && MOBS[this.mob].rooted === true;
  }

  /** 다가가지 않고 제자리에서 몸을 내미는지 */
  get stays(): boolean {
    return this.rooted || flairOf(this).stays?.(this.form) === true;
  }

  /** 날개를 편 자세가 따로 그려져 있는지 */
  get flies(): boolean {
    return this.body.frame('fly') !== this.body.frame('idle');
  }

  /** 알이나 애벌레가 깨어나 다른 것이 된다 */
  turnInto(u: Unit, body: Body): void {
    Object.assign(this, { mob: u.mob, form: u.form, shell: u.mem.shell ?? 0, hp: u.hp, maxHp: u.maxHp, rest: 'idle' });
    this.setStatus([]);
    this.wear(body);
  }

  /** 줄에 끌려 올라가거나 내려온다. 서는 자리는 그대로고 그림만 올라간다 */
  haul(on: boolean): void {
    if (on === !!this.body.hauled) return;
    const { oy, tall, lift } = this.body;
    const up = (on ? 1 : -1) * HAUL.lift;
    this.wear({ ...this.body, oy: oy + up / this.sprite.frame.height, tall: tall + up, lift: lift + up, hauled: on });
    this.drawBar();
  }

  /** 몸 그림을 바꾼다 */
  wear(body: Body): void {
    this.body = body;
    this.sprite.setTexture(body.sheet, body.frame(this.rest)).setFlipX(body.flip);
    const { width, height } = this.sprite.frame;
    // 누우면 오른쪽 옆구리가 바닥에 닿는다
    if (this.laid) this.sprite.setOrigin(body.ox + body.wide[1] / width, body.oy - body.tall / 2 / height).setAngle(90);
    else this.sprite.setOrigin(body.ox, body.oy).setAngle(0);
    if (body.hauled) this.perch ??= this.scene.add.graphics();
    this.drawPerch();
    if (body.cut) this.sprite.setCrop(0, 0, width, Math.round(height * body.oy));
    else this.sprite.setCrop();
    this.paint();
    const shadow = this.laid ? Math.round(body.tall * 0.8) : body.shadow;
    this.shadow.setSize(Math.max(1, shadow), Math.max(1, Math.round(shadow * 0.28))).setVisible(shadow > 0 && !this.hidden && !this.down);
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
    const { dip } = this.body;
    if (tint !== null) sprite.setTint(tint);
    else if (dip) sprite.setTint(dip[0], dip[0], dip[1], dip[1]);
    else sprite.clearTint();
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

  /** 제자리에 섰을 때 겹치는 차례. 클수록 앞에 그린다 */
  get depth(): number {
    return this.home.z ?? this.home.y;
  }

  /** 움직이던 것을 멈추고 제자리에 세운다 */
  settle(): void {
    this.stop?.();
    this.away = false;
    this.sprite.setPosition(this.home.x, this.home.y).setDepth(this.depth);
    this.shadow.setPosition(this.home.x, this.home.y + this.body.hover).setDepth(this.depth - 1);
    this.placeTrace();
    this.drawBar();
  }

  /** 숨은 자리에 그림을 되풀이해서 튼다. null이면 걷는다 */
  leaveTrace(name: string | null): void {
    this.trace?.destroy();
    this.trace = name === null ? null : this.scene.add.sprite(0, 0, ATLAS.fx[name]!.sheet, `${name}:0`).setOrigin(0.5, 1).play({ key: `fx:${name}`, repeat: -1 });
    this.placeTrace();
  }

  /** 발이 화면 아래로 내려선 큰 주인도 숨은 자리는 보이게 한다 */
  private placeTrace(): void {
    this.trace?.setPosition(this.home.x, Math.min(this.home.y + 4, this.scene.scale.height - 6)).setDepth(this.depth - 0.5);
  }

  /** 천장에서 드리운 두 줄과 막대. 몸보다 뒤에 그려 발이 막대를 쥔 것으로 보이게 한다 */
  drawPerch(): void {
    const g = this.perch?.clear();
    if (!g || this.down || this.hidden) return;
    const { x } = this.home;
    if (this.body.hauled) {
      const chest = this.home.y - Math.round(this.tall * 0.55);
      g.setDepth(this.depth - 0.5);
      g.fillStyle(0x181010).fillRect(x - HAUL.w / 2 - 1, -SWAY, HAUL.w + 2, chest + SWAY);
      g.fillStyle(0xa07c50).fillRect(x - HAUL.w / 2, -SWAY, HAUL.w, chest + SWAY);
      // 꼬인 결
      g.fillStyle(0xd8b888);
      for (let y = chest - 4; y > -SWAY; y -= 6) g.fillRect(x - HAUL.w / 2, y, HAUL.w - 1, 2);
      return;
    }
    if (MOBS[this.mob!].trait?.id !== 'cling') return;
    const left = x - PERCH.w / 2;
    const top = this.home.y - PERCH.up - PERCH.h;
    g.setDepth(this.depth - 0.5);
    // 화면이 흔들려도 줄의 끝이 드러나지 않게 위로 더 뻗는다
    for (const at of [left + PERCH.end, left + PERCH.w - PERCH.end - 1]) {
      g.fillStyle(0x181010).fillRect(at - 1, -SWAY, 3, top + SWAY);
      g.fillStyle(0xa07c50).fillRect(at, -SWAY, 1, top + SWAY);
    }
    g.fillStyle(0x181010).fillRect(left, top, PERCH.w, PERCH.h);
    g.fillStyle(0x83603c).fillRect(left + 1, top + 1, PERCH.w - 2, PERCH.h - 2);
    g.fillStyle(0xbc9c68).fillRect(left + 1, top + 1, PERCH.w - 2, 1);
  }

  /** 머리 꼭대기. 숨어 있으면 흙더미나 물결의 꼭대기다 */
  get head(): Head {
    return { x: this.home.x, top: this.trace ? this.trace.y - this.trace.height : this.home.y - this.tall };
  }

  /** 머리 위 글의 자리를 셈할 때 견줄 것들 */
  get stood(): Stood {
    const icon = this.tagIcon.visible ? TELL : 0;
    const wide = this.forms.map((f) => icon + (f === '' ? 0 : this.tag.setText(f).width));
    return { ...this.head, body: this.hidden ? null : this.box, bar: this.bar && !this.hidden ? this.barBox : null, lord: this.boss, face: flairOf(this).face, wide };
  }

  /** 제자리에 선 몸의 네모 */
  get box(): Box {
    const { x, y } = this.home;
    const [l, r] = this.laid ? [this.body.tall / 2, this.body.tall / 2] : this.body.wide;
    return { x: x - l, y: y - this.tall, w: l + r, h: this.tall };
  }

  /** 이 자리가 제자리에 선 몸 위인지 */
  covers(x: number, y: number): boolean {
    const { box } = this;
    return x >= box.x && x <= box.x + box.w && y >= box.y && y <= box.y + box.h;
  }

  /** 체력 막대의 왼쪽 위. 매달린 것은 바닥이 아니라 몸 바로 아래에 둔다. 바닥에 두면 앞에 선 몹의 것으로 보인다 */
  private get barAt(): { x: number; y: number } {
    return { x: this.home.x - BAR.w / 2, y: this.home.y - this.body.lift + (this.body.hover > 0 ? BAR.float : BAR.down) };
  }

  /** 체력 막대와 그 위의 껍데기, 그 아래의 상태 그림이 차지한 네모 */
  private get barBox(): Box {
    const { x, y } = this.barAt;
    const top = this.shell > 0 ? PLATE.up : 1;
    return { x: x - 1, y: y - top, w: BAR.w + 2, h: top + (this.marks.length > 0 ? MARKS : 4) };
  }

  /** 머리 위에 띄울 예고를 정한다. stance를 주면 그 자세의 작은 그림을 앞에 붙이고, named면 글이 그 자세의 이름일 뿐이다. 놓을 자리는 putTag가 받는다 */
  tell(text: string, color = '#ccc4b4', stance: Exclude<StanceId, 'normal'> | null = null, named = false): void {
    this.forms = text === '' ? [] : formsOf(text, named);
    this.tagAt = null;
    this.tag.setText(text).setColor(color);
    this.tagIcon.setVisible(stance !== null);
    if (stance) this.tagIcon.setFrame(`tell_${stance}`);
  }

  /** 고른 꼴의 글을 그 자리에 놓는다 */
  putTag(at: Tag | null): void {
    this.tagAt = at;
    if (!at) return;
    const icon = this.tagIcon.visible ? TELL : 0;
    this.tagIcon.setPosition(at.x + 6, at.y - 7);
    this.tag.setText(this.forms[at.form]!).setPosition(Math.round(at.x + icon + (at.w - icon) / 2), at.y);
    // 몸집이 큰 왕의 글은 제 몸 위에 놓이기도 한다. 몸의 빛깔에 묻히지 않게 한다
    if (this.boss) this.tag.setBackgroundColor(shared(inked(at), this.box) > 0 ? '#181010b8' : '');
  }

  drawBar(): void {
    this.drawPerch();
    if (!this.bar) return;
    this.bar.clear();
    const seen = !this.down && !this.hidden && !this.away;
    for (const m of this.marks) m.setVisible(seen);
    if (!seen) return;
    const { w } = BAR;
    const { x, y } = this.barAt;
    this.bar.fillStyle(0x181010).fillRect(x - 1, y - 1, w + 2, 5);
    this.bar.fillStyle(0x601818).fillRect(x, y, w, 3);
    this.bar.fillStyle(0xc83c2c).fillRect(x, y, Math.max(this.hp > 0 ? 1 : 0, Math.round((w * this.hp) / this.maxHp)), 3);
    // 껍데기는 막대 위에 남은 수만큼 놓는다
    for (let i = 0; i < this.shell; i++) {
      const at = x + i * PLATE.gap;
      this.bar.fillStyle(0x181010).fillRect(at - 1, y - PLATE.up, PLATE.w + 2, 5);
      this.bar.fillStyle(0xe0c890).fillRect(at, y - PLATE.up + 1, PLATE.w, 3);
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
export function sheetOfIcon(name: string): string {
  const at = ATLAS.icons[name];
  if (!at) throw new Error(`아이콘이 없습니다: ${name}`);
  return at.sheet;
}
