import Phaser from 'phaser';
import { ATLAS, bossSheet, costume, fieldFrame, MOB_POSE, TILE } from '../assets';
import { at, covered, detour, DIRS, dist, endOf, pathTo, pursue, stepMobs, walkable, type Field, type MobGroup, type Prop } from '../core/field';
import { oddIn } from '../core/craft';
import { dressOf } from '../core/party';
import { befriending, buddyOf, caveOf, cleared, folkOf, honorOf, lastNight, regionOf, stepRegen, type Run } from '../core/run';
import { taleBy, taleWith, talesAt } from '../core/tales';
import { SIGHT, roadAt } from '../core/room';
import { gathering, nightOf } from '../core/story';
import { placeAt, type Folk } from '../core/town';
import type { BossId, Dir, MobId, Pt } from '../core/types';
import { FIRST } from '../data/buddies';
import { CLASSES } from '../data/classes';
import { HABITS } from '../data/craft';
import { MOBS, type Gait } from '../data/mobs';
import type { Emote, Speaker } from '../data/story/step';
import { noteOf } from '../data/story/notes';
import type { Stand } from '../data/tales';
import { NPCS, PLACES, TOWN_PROPS, type Place } from '../data/town';
import type { Plate } from '../scale';
import { Actor, type Look } from './Actor';
import { Air } from './Air';
import { Captions, type Caption } from './Captions';
import { glide } from './glide';
import { beastLook, beatenLook, buddyLook, folkLook, heroLook, lordLook, miniLook, mobLook, NAME_COLOR, neighborLook, userLook, type Guise } from './looks';
import { Rift } from './Rift';
import type { Cue } from './Stage';
import { thump } from './thump';
import { whiten } from './whiten';
import { fieldTile, footingOf, hash, LOOKS, roadOf, TOWN_BACKDROP, townFooting, townTile, type Tile } from './ground';
import { PROP_LOOKS } from './props';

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
  /** 호랑이굴에 내려온 동아줄 */
  /** brushed면 밀고 걷다가 스친 것이다 */
  onRope(brushed: boolean): void;
  /** 문턱을 밟기 바로 앞. true를 돌려주면 멈춘다 */
  onDoor(): boolean;
  /** 샘, 돌탑, 쪽지, 떠돌이 장수, 곁 이야기의 표시 */
  onSpot(i: number): void;
  onPlace(p: Place): void;
  onFolk(f: Folk): void;
  /** 가까이 있는 마을의 장소. 없으면 null */
  onNear(p: Place | null): void;
  /** 굴에서 길을 막아선 무리 앞에 섰다. 아무도 없으면 null */
  onFoe(g: MobGroup | null): void;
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
/** 새해 아침에 산군이 엎드리는 성벽 위와, 그 성벽이 선 줄 */
const PERCH = { x: 20, y: 3, wall: 5 };
/** 앓는 왕 곁에 엎드린 산군이 떨어져 있는 거리. 제 그림 폭의 몫이다 */
const BESIDE = 0.64;
/** 달의 토끼가 내려오기 시작하는 높이 */
const DESCENT = 240;
/** 이야기에 끼어드는 큰 몸이 일행에게서 옆으로 떨어져 서는 거리(칸) */
const ASIDE = 3.5;
/** 큰 몸의 앞을 가리는 것으로 치는 거리(칸) */
const VEIL = 2;

const STEP_MS = 165;
/** 굴의 문이 방의 위쪽 끝보다 솟은 만큼(도트) */
const LINTEL = 8;
/** 사람 그림에서 얼굴이 차지하는 폭과 높이(도트). 머리끝부터 잰다 */
const FACE = { w: 18, h: 20 };
/** 몹의 한가운데에서 이만큼까지는 그 몹을 누른 것으로 친다(도트) */
const GRIP = 10;
/** 주인의 키에 견준 몸통 너비의 절반 */
const GIRTH = 0.35;
/** 지도 바깥이 한 칸 멀어질 때마다 어두워지는 몫과 가장 어두운 정도 */
const DIM = { step: 0.13, most: 0.72 };
/** 무리가 뭉쳐 다니되 저마다 무엇인지 보이게 하는 자리 어긋남. 두 마리면 좌우로 나눈다 */
const HUDDLE = [{ x: 0, y: 0 }, { x: -16, y: -7 }, { x: 16, y: -6 }, { x: 0, y: -15 }];
const PAIR = [{ x: -8, y: 0 }, { x: 9, y: -5 }];
const huddle = (g: MobGroup, i: number): Pt => (g.mobs.length === 2 && !g.boss ? PAIR : HUDDLE)[i]!;
/** 걸음새마다 한 칸 옮길 때 뛰는 높이와 그동안 보일 칸. 걷거나 기는 몹의 move는 덤비기 전에 힘을 모으는 자세라 쓰지 않는다 */
const GAITS: Record<Gait, { lift: number; pose: keyof typeof MOB_POSE }> = {
  walk: { lift: 3, pose: 'breathe' }, hop: { lift: 7, pose: 'move' }, fly: { lift: 0, pose: 'move' }, slide: { lift: 0, pose: 'breathe' },
};

/** 작은 콩이의 배가 있는 높이와, 거기서 나온 해가 떠오르는 거리(도트) */
const BELLY = 13;
const RISE = { x: 56, y: 190 };
/** 밤이 새벽을 지나 아침이 되는 빛깔 */
const MORNING = [[74, 78, 128], [232, 132, 116], [255, 214, 168], [255, 255, 255]] as const;
const blend = (steps: typeof MORNING, t: number): number => {
  const at = Math.min(steps.length - 1.001, t * (steps.length - 1));
  const [a, b] = [steps[Math.floor(at)]!, steps[Math.floor(at) + 1]!];
  const [r, g, bl] = [0, 1, 2].map((i) => Math.round(a[i]! + (b[i]! - a[i]!) * (at % 1)));
  return Phaser.Display.Color.GetColor(r!, g!, bl!);
};

/** 곁 이야기가 있다고 머리 위에 띄우는 말풍선의 그림 */
const SIGN = 'tale';
/** 나란히 선 소품 사이의 간격(도트) */
const SPACING = 26;

const cx = (x: number): number => x * TILE + TILE / 2;
const feet = (y: number): number => y * TILE + TILE - 3;
const same = (a: Pt | null, b: Pt): boolean => a !== null && a.x === b.x && a.y === b.y;

export class FieldScene extends Phaser.Scene {
  private run!: Run;
  private hooks!: FieldHooks;
  private map: Phaser.GameObjects.Image[] = [];
  /** 지도 둘레로 더 그려 둔 칸 수. 아직 그리지 않았으면 -1 */
  private apron = { side: -1, top: -1, foot: -1 };
  /** 물결을 번갈아 보여 주는 시계 */
  private waves: Phaser.Time.TimerEvent | null = null;
  private mapSerial = 0;
  private stuff: Phaser.GameObjects.GameObject[] = [];
  private heroes: Actor[] = [];
  /** 일행의 뒤를 따르는 길동무와, 그것이 무엇인지 */
  private pet: Actor | null = null;
  private petOf: MobId | null = null;
  private packs: Pack[] = [];
  private chests: Phaser.GameObjects.Image[] = [];
  private spots: (Phaser.GameObjects.Sprite | null)[] = [];
  private folk: { who: Folk; actor: Actor }[] = [];
  /** 곁 이야기의 표시. 서 있는 사람이나 물건과, 그 위에 뜬 말풍선 */
  private tales: { who: string; actor: Actor | null; things: Phaser.GameObjects.Sprite[]; sign: Phaser.GameObjects.Sprite; place: Place | null; thing: Pt | undefined }[] = [];
  private mate: Actor | null = null;
  /** 이야기 장면 동안 잠깐 서 있는 것 */
  private guest: { id: Guest; actor: Actor } | null = null;
  /** 그 큰 몸에 가리는 사람들. 이름표만 몸 위에 떠 있지 않게 잠깐 감춘다 */
  private behind: Actor[] = [];
  /** 이야기에 끼어드는 산군. 처음에는 주인공의 얼굴(mirror)을 하고 있다 */
  private rival: { id: 'mirror' | 'sangun'; actor: Actor } | null = null;
  /** 해를 삼킨 콩이의 배에서 새는 빛 */
  private belly: Phaser.GameObjects.Image | null = null;
  private talls: Tall[] = [];
  /** 칸보다 큰 그림 가운데 눌러서 찾아가는 것과 그때 닿을 칸 */
  private doors: { sprite: Phaser.GameObjects.Sprite; to: Pt }[] = [];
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
  /** 비추는 곳을 셈하는 법. 비추는 동안 화면이 바뀌었으면(turned) 대화 상자가 자리를 잡을 때까지 다시 맞춘다 */
  private gazing: ((raised: number) => Pt) | null = null;
  private turned = false;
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
  private bubble: Caption | null = null;
  /** 이름과 말을 쓰는 글자층 */
  captions!: Captions;
  calm = false;
  buzz = false;

  constructor(private readonly sfx: (name: string, o?: Cue) => void) {
    super('field');
  }

  create(): void {
    this.captions = new Captions(this);
    this.captions.avoid = () => [...this.lids().map((p) => ({ ...p, top: 0 })), ...this.heroes.map((h) => this.captions.box(h.x - FACE.w / 2, h.y - h.tall, FACE.w, FACE.h))];
    this.marker = this.add.graphics().setDepth(5).setVisible(false);
    this.marker.lineStyle(1, 0xf0d870).strokeRect(2, 2, TILE - 4, TILE - 4);
    this.tint = this.add.rectangle(0, 0, 10, 10, 0xffffff).setOrigin(0).setScrollFactor(0).setDepth(8000).setBlendMode(Phaser.BlendModes.MULTIPLY).setVisible(false);
    this.air = new Air(this.add.graphics().setScrollFactor(0).setDepth(8500), () => ({ w: this.scale.width, h: this.scale.height }));
    // 손가락은 스틱이 먼저 받아 누른 것만 touch로 넘긴다. 여기서는 마우스만 본다
    this.input.on(Phaser.Input.Events.POINTER_DOWN, (p: Phaser.Input.Pointer) => {
      if (p.wasTouch) return;
      this.pressing = true;
      this.aim(p, true);
    });
    this.input.on(Phaser.Input.Events.POINTER_MOVE, (p: Phaser.Input.Pointer) => {
      if (p.wasTouch) return;
      if (this.pressing && p.isDown && this.time.now - this.lastAim > 110) this.aim(p, false);
      this.point(!this.frozen && this.touchable(p));
    });
    this.input.on(Phaser.Input.Events.POINTER_UP, () => (this.pressing = false));
    this.input.on(Phaser.Input.Events.GAME_OUT, () => (this.pressing = false));
    this.scale.on(Phaser.Scale.Events.RESIZE, this.reframe, this);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.scale.off(Phaser.Scale.Events.RESIZE, this.reframe, this));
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

  /** 손가락으로 지도의 한 점을 눌렀다. 지도 칸의 왼쪽 위에서 잰 CSS 픽셀 */
  touch(x: number, y: number): void {
    this.aim({ x: x / this.scale.zoom, y: y / this.scale.zoom }, true);
    this.pressing = false;
  }

  /** 아래쪽에서 기록과 단추가 덮는 높이(CSS 픽셀). 지도 끝에서도 사람이 그 위에 서게 한다 */
  footRoom: () => number = () => 0;
  /** 대화하는 동안에도 보이는 위쪽 판이 지도를 덮은 높이(CSS 픽셀) */
  headCover: () => number = () => 0;

  /** 위쪽에 떠 있는 판들 */
  lids: () => readonly Plate[] = () => [];
  /** 판마다 옅게 할지 알린다. 차례는 lids와 같다 */
  thin: (under: readonly boolean[]) => void = () => {};
  private thinned = '';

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
    this.star();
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
    this.leash();
    this.place();
    this.retell();
  }

  /** 그 사람이 지금 지도에 서 있는 그림 */
  private find(who: Speaker): Actor | null {
    if (who === 'me') return this.heroes[0] ?? null;
    if (this.rival?.id === who) return this.rival.actor;
    if (this.guest?.id === (who === 'bulgasari' ? 'small' : who)) return this.guest.actor;
    const i = this.run.party.findIndex((h, n) => n > 0 && h.cls === who);
    if (i > 0) return this.heroes[i] ?? null;
    if (this.mate && this.run.field.mate?.cls === who) return this.mate;
    const f = this.folk.find((x) => x.who.id === who);
    if (f) return f.actor;
    const t = this.tales.find((x) => x.who === who);
    if (t?.actor) return t.actor;
    return this.packs.find((p) => p.group.boss && p.group.mobs[0] === who)?.members[0] ?? null;
  }

  /** 말하는 사람을 돋보이게 한다. 온몸이 보이지 않으면 그쪽을 비추고, null이면 주인공에게 돌아온다 */
  hop(who: Speaker | null): void {
    const cam = this.cameras.main;
    const a = who ? this.find(who) : null;
    if (a) {
      a.hop();
      const v = this.settled();
      const head = Math.round(this.headCover() / this.scale.zoom);
      if (a.x > v.x + 24 && a.x < v.right - 24 && a.y - a.tall > v.y + head && a.y < v.bottom - 12 - this.liftTo) return;
      const { x: toX, y: toY } = this.gaze(this.whole(a), this.liftTo);
      cam.stopFollow().pan(toX, toY, 320, 'Sine.easeInOut', true);
    } else if (!who && this.strayed) {
      this.strayed = false;
      const me = this.heroes[0]!;
      // 돌아오는 동안 걸어도 끝나는 순간에 튀지 않게 닿을 곳을 주인공에게 맞춰 옮긴다
      cam.pan(me.x, me.y - this.sink, 260, 'Sine.easeInOut', true, (_c: unknown, done: number) => (done === 1 ? this.track() : cam.panEffect.destination.set(me.x, me.y - this.sink)));
    }
  }

  /** 위쪽 판과 대화 상자 사이의 가운데에 온몸을 놓는 자리. 다 들어가지 않으면 머리부터 보인다 */
  private readonly whole = ({ x, y, tall }: Pick<Actor, 'x' | 'y' | 'tall'>) => (raised: number): Pt => {
    const { height } = this.cameras.main;
    const lid = Math.round(this.headCover() / this.scale.zoom);
    return { x, y: y - tall - Math.max(4, Math.round((height - lid - raised - tall) / 2)) - lid + height / 2 };
  };

  /** 지도가 다 움직인 뒤에 보일 자리. 말이 바뀌는 순간에는 지도가 아직 옮겨 가거나 올라가는 중이다 */
  private settled(): Phaser.Geom.Rectangle {
    const cam = this.cameras.main;
    const me = this.heroes[0]!;
    const { destination, isRunning } = cam.panEffect;
    const at = isRunning ? destination : this.strayed ? cam.midPoint : { x: me.x, y: me.y - this.sinkAt(this.liftTo) };
    const b = this.edges(this.liftTo).box;
    return new Phaser.Geom.Rectangle(Phaser.Math.Clamp(at.x - cam.width / 2, b.x, b.right - cam.width), Phaser.Math.Clamp(at.y - cam.height / 2, b.y, b.bottom - cam.height), cam.width, cam.height);
  }

  /** 주인공이 아닌 곳을 비추기 시작한다. raised는 대화 상자에 가리는 높이다. 비출 자리를 셈하는 법을 남겨 두어 화면을 돌려도 다시 비춘다 */
  private gaze(at: (raised: number) => Pt, raised = this.raised): Pt {
    this.strayed = true;
    this.turned = false;
    this.gazing = at;
    return at(raised);
  }

  /** 화면의 크기가 바뀌면 지도를 다시 채우고, 비추던 것을 새 화면에서도 보이게 한다 */
  private reframe(): void {
    this.frame();
    this.turned = this.strayed && this.gazing !== null;
    this.regaze();
  }

  private regaze(): void {
    if (!this.turned || !this.strayed || !this.gazing) return;
    const { x, y } = this.gazing(this.raised);
    const cam = this.cameras.main;
    cam.panEffect.reset();
    cam.centerOn(x, y);
  }

  /** 크게 보여 줄 것을 화면 한가운데에 놓는다. 장면이 끝나면 주인공에게 돌아온다. party면 좁은 화면에서도 일행이 잘리지 않을 만큼 비켜 비춘다 */
  private async lookAt(x: number, y: number, ms: number, party = false): Promise<void> {
    const xs = this.heroes.map((h) => h.x);
    const fit = (): number => {
      const reach = this.cameras.main.width / 2 - TILE;
      return party ? Phaser.Math.Clamp(x, Math.max(...xs) - reach, Math.min(...xs) + reach) : x;
    };
    const to = this.gaze((raised) => ({ x: fit(), y: y + Math.floor(raised / 2) }));
    this.cameras.main.stopFollow().pan(to.x, to.y, ms, 'Sine.easeInOut', true);
    await this.wait(ms + 30);
  }

  private track(): void {
    this.cameras.main.startFollow(this.heroes[0]!.sprite, true, 1, 1, 0, this.sink);
  }

  /** 발끝에서 화면 가운데까지의 높이. 아래쪽이 가려지면 남은 자리의 가운데로 올린다 */
  private get sink(): number {
    return this.sinkAt(this.raised);
  }
  private readonly sinkAt = (raised: number): number => 14 - Math.floor(raised / 2);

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
        this.regaze();
      },
    });
  }

  emote(who: Speaker, kind: Emote): void {
    const a = this.find(who);
    if (!a) return;
    this.sfx(kind === 'heart' ? 'heal' : 'ok', { rate: kind === 'alert' ? 1.4 : 1 });
    this.fx(kind, a.x, a.y - a.top - 8);
  }

  /** 머리 위에 떠오르는 말. 마을에서 동료와 돌아온 이웃이 떠든다 */
  chatter(id: string, text: string): boolean {
    const a = this.folk.find((x) => x.who.id === id)?.actor ?? this.find(id as Speaker);
    if (!a || !this.cameras.main.worldView.contains(a.x, a.y - 20)) return false;
    this.bubble?.destroy();
    a.speak();
    this.bubble = this.speech(a, text, 2600);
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
    this.speech(a, text, ms);
  }

  private speech(a: Actor, text: string, ms: number): Caption {
    const say = this.captions.say(text);
    say.put(a.x, a.y - a.top);
    this.time.delayedCall(ms, () => say.destroy());
    return say;
  }

  /** 이야기에 나오는 주인을 잠깐 세운다 */
  invite(id: Guest, p: Pt): void {
    this.dismiss();
    if (id === 'small') {
      this.guest = { id, actor: new Actor(this, miniLook()) };
      // 삼킨 해가 아직 뱃속에서 빛난다
      this.belly = this.add.image(cx(p.x), feet(p.y) - BELLY, 'glow').setBlendMode(Phaser.BlendModes.ADD).setDepth(8150).setTint(0xffb050);
      if (!this.calm) this.tweens.add({ targets: this.belly, alpha: 0.7, duration: 900, yoyo: true, repeat: -1 });
    } else {
      const { look, tall } = beatenLook(id);
      this.guest = { id, actor: new Actor(this, look) };
      this.guest.actor.tall = tall;
    }
    this.guest.actor.put(cx(p.x), feet(p.y));
  }

  dismiss(poof = false): void {
    if (!this.guest) return;
    if (poof) this.fx('poof', this.guest.actor.x, this.guest.actor.y - 16);
    this.guest.actor.destroy();
    this.guest = null;
    this.behind.forEach((a) => a.show(true));
    this.behind = [];
    this.belly?.destroy();
    this.belly = null;
  }

  // ───────── 산군 ─────────

  private cast(id: 'mirror' | 'sangun', look: Look, tall: number, x: number, y: number): Actor {
    this.rival?.actor.destroy();
    const actor = new Actor(this, look);
    actor.tall = tall;
    actor.put(x, y);
    this.rival = { id, actor };
    return actor;
  }

  /** 큰 몸이 일행과 한 화면에 들어오게 설, 몇 걸음 떨어진 자리. stuff가 앞을 덜 가리는 자리일수록 좋다 */
  private aside(stuff: readonly Pt[] = []): Pt {
    const { field } = this.run;
    const near = (d: (h: Actor) => number): number => Math.min(...this.heroes.map((h) => Math.abs(d(h)))) / TILE;
    // 일행을 가리지 않게 위아래가 아니라 옆으로 떨어진 자리일수록 좋다
    const off = (p: Pt): number => Math.abs(near((h) => h.x - cx(p.x)) - ASIDE) + near((h) => h.y - feet(p.y));
    const taken = [...field.groups, ...field.chests, ...field.spots];
    const spots = Array.from({ length: field.w * field.h }, (_, i) => ({ x: i % field.w, y: Math.floor(i / field.w) })).filter((p) => walkable(field, p.x, p.y) && taken.every((o) => dist(o, p) > 1));
    const veiled = (p: Pt): number => stuff.filter((o) => o.y > p.y && o.y <= p.y + VEIL && Math.abs(o.x - p.x) <= VEIL).length;
    return spots.map((p) => ({ p, cost: off(p) + veiled(p) })).reduce((a, b) => (b.cost < a.cost ? b : a)).p;
  }
  /** 이 자리에 선 큰 몸과 일행을 함께 비춘다 */
  private async showBoth(id: BossId, { x, y }: { x: number; y: number }): Promise<void> {
    const half = bossSheet(id).fw / 2;
    const xs = [x - half, x + half, ...this.heroes.map((h) => h.x)];
    await this.lookAt((Math.min(...xs) + Math.max(...xs)) / 2, (y + this.heroes[0]!.y) / 2 - 16, this.calm ? 0 : 500, true);
  }

  /** 내 얼굴을 한 산군이 몇 걸음 떨어져 등을 보이고 선다. 벗겨진 뒤의 큰 몸이 들어올 자리다 */
  async double(quick: boolean): Promise<void> {
    const at = this.aside();
    const { cls, rank } = this.run.party[0]!;
    const { sprite } = this.cast('mirror', heroLook(cls, 'up', rank), 42, cx(at.x), feet(at.y));
    sprite.setTint(0xb8a8d0);
    if (!quick) await this.showBoth('sangun', sprite);
  }

  turn(): void {
    this.rival?.actor.sprite.setFrame(heroLook(this.run.party[0]!.cls, 'down').frame);
  }

  /** 얼굴이 벗겨져 흰 호랑이가 된다. 호랑이의 그림을 받지 못했으면 연기만 남는다 */
  unmask(): void {
    if (!this.rival) return;
    const { x, y } = this.rival.actor;
    this.flash(300);
    this.shake(420, 0.008);
    if (this.drawn('sangun')) this.cast('sangun', beastLook('sangun'), bossSheet('sangun').tall, x, y);
    else void this.gone(true);
    this.fx('poof', x, y - 20);
  }

  async gone(quick: boolean): Promise<void> {
    if (!this.rival) return;
    const { actor } = this.rival;
    if (!quick) await glide(this, { targets: actor.sprite, alpha: 0, duration: this.calm ? 200 : 700 });
    actor.destroy();
    this.rival = null;
  }

  private readonly drawn = (id: BossId): boolean => this.textures.exists(bossSheet(id).sheet);

  /** 성문 옆 성벽 위에 엎드려 마을을 내려다본다 */
  async perch(quick: boolean): Promise<void> {
    if (!this.drawn('sangun')) return;
    const { look, tall } = beatenLook('sangun');
    const { sprite } = this.cast('sangun', look, tall, cx(PERCH.x), feet(PERCH.y));
    sprite.setDepth(feet(PERCH.wall) + 1);
    if (!quick) await this.lookAt(sprite.x, sprite.y - tall / 2, this.calm ? 0 : 900);
  }

  /** 산군이 앓는 왕 곁에 엎드려 그쪽을 본다. 일행이 선 쪽의 반대편이되, 지도 밖으로 나가면 자리가 넓은 쪽이다 */
  async tend(quick: boolean): Promise<void> {
    const lord = this.guest?.actor ?? this.packs.find((p) => p.group.boss)?.members[0];
    if (!lord || !this.drawn('sangun')) return;
    const { fw } = bossSheet('sangun');
    const seat = (side: number): number => lord.x + side * fw * BESIDE;
    /** 이쪽에 앉으면 지도 밖으로 나가는 폭 */
    const spill = (side: number): number => Math.max(0, fw / 2 - seat(side), seat(side) + fw / 2 - this.run.field.w * TILE);
    const away = lord.x < this.heroes[0]!.x ? -1 : 1;
    const side = spill(away) > spill(-away) ? -away : away;
    const { look, tall } = beatenLook('sangun');
    const { sprite } = this.cast('sangun', look, tall, seat(side), lord.y + 1);
    sprite.setFlipX(side < 0);
    if (quick) return;
    // 두 얼굴이 함께 들어오게 비춘다. 첫 마디와 함께 대화 상자가 올라오면 따라 옮긴다
    const to = this.gaze(this.whole({ x: (lord.x + sprite.x) / 2, y: lord.y, tall: lord.tall }), this.liftTo);
    this.turned = true;
    const ms = this.calm ? 0 : 500;
    this.cameras.main.stopFollow().pan(to.x, to.y, ms, 'Sine.easeInOut', true);
    await this.wait(ms + 30);
  }

  /** 달의 토끼가 하늘에서 내려와 일행 곁에 앉는다 */
  async alight(quick: boolean): Promise<void> {
    if (!this.drawn('moonhare')) return;
    this.invite('moonhare', this.aside([...this.run.field.props, ...folkOf(this.run)]));
    const { actor } = this.guest!;
    const { x, y, tall } = actor;
    if (!quick) {
      // 내려앉을 자리에 그림자부터 진다
      actor.sprite.setVisible(false);
      await this.showBoth('moonhare', actor);
      actor.sprite.setVisible(true);
    }
    if (!quick && !this.calm) await glide(this, { targets: actor.sprite, y: { from: y - DESCENT, to: y }, x: { from: x + DESCENT / 3, to: x }, duration: 1100, ease: 'Quad.easeIn' });
    // 옆에 선 사람의 이름표도 몸에 걸친다
    const half = bossSheet('moonhare').fw / 2 + TILE;
    this.behind = this.folk.map((f) => f.actor).filter((a) => Math.abs(a.x - x) < half && a.y <= y && a.y > y - tall - TILE);
    this.behind.forEach((a) => a.show(false));
    if (quick) return;
    this.shake(240, 0.006);
    this.fx('poof', x, y - 10);
  }

  /** 해를 삼킨 콩이를 주인공 곁에 세운다 */
  seat(): void {
    const { x, y } = this.run.pos;
    const beside = [{ x: x + 1, y }, { x: x - 1, y }, { x, y: y + 1 }];
    this.invite('small', beside.find((p) => walkable(this.run.field, p.x, p.y)) ?? beside[0]!);
  }

  /** 콩이의 입에서 해가 튀어나와 밤이 아침이 된다. quick이면 빛만 바꾼다 */
  async sunrise(quick: boolean): Promise<void> {
    this.dim(1);
    const from = this.guest?.actor ?? this.heroes[0]!;
    const { x } = from;
    const y = from.y - BELLY;
    this.belly?.destroy();
    this.belly = null;
    if (!quick) {
      const halo = this.add.image(x, y, 'glow').setBlendMode(Phaser.BlendModes.ADD).setDepth(8190).setTint(0xffc060);
      const disc = this.add.graphics().setDepth(8200);
      for (const [r, color] of [[9, 0xe87830], [7, 0xffd060], [4, 0xfff4c8]] as const) disc.fillStyle(color).fillCircle(0, 0, r);
      if (!this.calm) void this.lookAt(x + RISE.x / 2, y - RISE.y / 2, 1500);
      await new Promise<void>((ok) => this.tweens.addCounter({
        from: 0, to: 1, duration: this.calm ? 500 : 2800, ease: 'Sine.easeInOut',
        onUpdate: (c) => {
          const t = c.getValue() ?? 1;
          const at = { x: Math.round(x + RISE.x * t), y: Math.round(y - RISE.y * t - Math.sin(Math.min(1, t * 4) * Math.PI) * 14) };
          disc.setPosition(at.x, at.y);
          halo.setPosition(at.x, at.y).setScale(1.5 + 4 * t);
          this.tint.setFillStyle(blend(MORNING, t));
        },
        onComplete: () => ok(),
      }));
      this.flash(420);
      this.tweens.add({ targets: [disc, halo], alpha: 0, duration: 700, onComplete: () => [disc, halo].forEach((o) => o.destroy()) });
    }
    this.hue = 0xffffff;
    this.tint.setVisible(false);
    this.air.set('day', this.calm);
    if (!quick) await this.wait(700);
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
    this.gazing = null;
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

  /** 일행 모두에게 효과를 띄운다. 샘과 서낭당에서 쓴다 */
  bless(name: string): void {
    for (const h of this.heroes) this.fx(name, h.x, h.y - 28);
  }

  // ───────── 그리기 ─────────

  private get town(): boolean {
    return this.run.place === 'town';
  }
  private get cave(): boolean {
    return caveOf(this.run) > 0;
  }
  /** 한눈에 다 보여야 하는 칸 수. 돌아다니며 보는 지도에는 없다 */
  get sight(): typeof SIGHT | undefined {
    return this.run && this.cave ? SIGHT : undefined;
  }

  private build(): void {
    this.stuff.forEach((o) => o.destroy());
    for (const a of [...this.heroes, ...this.packs.flatMap((p) => p.members), ...this.folk.map((f) => f.actor), this.mate, this.pet]) a?.destroy();
    this.hushTales();
    this.dismiss();
    this.rival?.actor.destroy();
    this.rival = null;
    this.captions.clear();
    this.stuff = [];
    this.lamps = [];
    this.rift = null;
    this.heroes = [];
    this.packs = [];
    this.chests = [];
    this.spots = [];
    this.folk = [];
    this.talls = [];
    this.doors = [];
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
    this.apron = { side: -1, top: -1, foot: -1 };
    for (const p of f.props) this.addProp(p);
    for (const c of f.chests) this.chests.push(this.thing(c.open ? 'chest1' : 'chest0', c));
    for (const s of f.spots) this.spots.push(s.kind === 'tale' ? null : this.addSpot(s.kind, s, s.used));
    for (const g of f.groups) this.addPack(g);
    if (this.town) for (const who of folkOf(this.run)) this.addFolk(who);
    if (f.mate) {
      this.mate = new Actor(this, heroLook(f.mate.cls));
      this.mate.put(cx(f.mate.x), feet(f.mate.y));
      this.mate.name(CLASSES[f.mate.cls].nick, NAME_COLOR.npc);
      this.time.addEvent({ delay: 2600, startAt: 1800, loop: true, callback: () => this.mate && !this.frozen && this.fx('alert', this.mate.x, this.mate.y - 58) });
    }
    this.run.party.forEach((_, i) => this.addHero(i));
    this.leash();
    this.place();
    this.retell();
    this.light();
    if (this.town && lastNight(this.run) && !cleared(this.run)) this.addRift(1);
    this.air.set(this.town ? (nightOf(this.run) > 0.2 ? 'night' : 'day') : region, this.calm);

    const cam = this.cameras.main;
    // 바깥까지 그려 두었으므로 보일 일이 없지만, 그리기 전의 한순간을 위해 깔아 둔다
    cam.setBackgroundColor(this.town ? TOWN_BACKDROP : LOOKS[region].backdrop);
    cam.panEffect.reset();
    this.strayed = false;
    this.track();
    this.frame();
    cam.fadeIn(260, 24, 16, 16);

    // 굴의 무리는 길목을 지키고 서 있다
    if (f.groups.length > 0 && !this.cave) this.time.addEvent({ delay: regionOf(this.run).hostile ? 430 : 620, loop: true, callback: () => this.mobTick() });
  }

  /** 해 질 녘과 밤의 빛깔. 마을은 이야기가 나아갈수록 어두워지고 등불이 밝아진다 */
  private light(): void {
    const { run } = this;
    const look = LOOKS[regionOf(run).id];
    const night = this.town ? nightOf(run) : -1;
    let color = 0xffffff;
    if (this.town && night >= 0) color = Phaser.Display.Color.GetColor(...(night < 0.3 ? ([255, 226, 190] as const) : ([Math.round(214 - 84 * night), Math.round(206 - 66 * night), Math.round(226 - 26 * night)] as const)));
    else if (!this.town && run.loop === 0 && look.sunlit) color = 0xffe0b8;
    this.hue = color;
    this.tint.setFillStyle(color).setVisible(color !== 0xffffff);
    const glow = this.town ? Math.max(0, night) : look.sunlit ? 0 : 0.8;
    if (glow < 0.2) return;
    for (const p of run.field.props) {
      const lit = PROP_LOOKS[p.kind]?.light;
      if (!lit) continue;
      const g = this.add.image(Math.round(p.x * TILE + TILE / 2), feet(p.y) - lit.up, 'glow').setBlendMode(Phaser.BlendModes.ADD).setDepth(8100).setAlpha(glow);
      if (lit.tint) g.setTint(lit.tint);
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

  /** 볼 수 있는 끝. 지도가 화면보다 작으면 가운데에 두고, 위아래로는 판과 단추와 대화 상자에 가리는 만큼 더 나가 본다 */
  private edges(raised: number): { px: number; py: number; above: number; foot: number; box: Phaser.Geom.Rectangle } {
    const cam = this.cameras.main;
    const w = this.run.field.w * TILE;
    const h = this.run.field.h * TILE;
    // 굴의 방은 가운데를 비추고 움직이지 않는다. 화면이 조금 좁으면 양 끝의 벽이 잘린다
    const px = Math.max(this.cave ? -Infinity : 0, Math.floor((cam.width - w) / 2));
    const py = Math.max(0, Math.floor((cam.height - h) / 2));
    // 굴의 방은 한 화면에 들게 지었으므로 바깥까지 내다보지 않는다. 문과 길목의 무리가 위쪽에 있어 대화 상자가 떠도 밀지 않는다
    const foot = this.cave ? 0 : Math.max(raised, Math.round(this.footRoom() / this.scale.zoom));
    const above = this.cave ? Math.max(py, LINTEL) : Math.max(py, Math.round(Math.max(0, ...this.lids().map((p) => p.bottom)) / this.scale.zoom));
    return { px, py, above, foot, box: new Phaser.Geom.Rectangle(-px, -above, this.cave ? cam.width : Math.max(w, cam.width), above - py + Math.max(h, cam.height) + foot) };
  }

  /** 화면에 지도를 가득 채운다 */
  frame(): void {
    if (!this.run) return;
    const cam = this.cameras.main;
    this.tint.setSize(cam.width, cam.height);
    const { px, py, above, foot, box } = this.edges(this.raised);
    cam.setBounds(box.x, box.y, box.width, box.height);
    // 화면이 흔들릴 때도 모자라지 않게 한 칸씩 더 그린다. 대화 상자는 오르내릴 때마다 다시 그리지 않게 화면의 반을 덮는다고 친다
    const tiles = (dots: number): number => Math.ceil(dots / TILE) + 1;
    const need = { side: tiles(Math.max(0, px)), top: tiles(above), foot: tiles(py + Math.max(foot, this.liftTo, cam.height / 2)) };
    const { side, top, foot: under } = this.apron;
    if (need.side > side || need.top > top || need.foot > under) this.paintMap(this.run.field, need);
  }

  private paintMap(f: Field, apron: typeof this.apron): void {
    this.apron = apron;
    this.waves?.remove();
    for (const m of this.map) {
      const { key } = m.texture;
      m.destroy();
      this.textures.remove(key);
    }
    const region = regionOf(this.run).id;
    const boss = f.groups.find((g) => g.boss);
    const road = this.town || this.cave ? new Set<number>() : roadOf(f, region, f.exit ?? boss ?? null);
    const { side, top, foot } = apron;
    // 굴의 문턱은 문 그림이 덮는다. 뚫린 칸으로 그리면 그 위의 벽 장식이 문 위로 솟는다
    const land = this.cave && f.exit ? { ...f, wall: f.wall.with(at(f, f.exit.x, f.exit.y), 1) } : f;
    const tiles: { t: Tile; x: number; y: number }[] = [];
    for (let y = -top; y < f.h + foot; y++) for (let x = -side; x < f.w + side; x++) tiles.push({ t: this.town ? townTile(x, y) : fieldTile(land, region, road, x, y), x, y });

    const sheet = (paint: (put: (name: string, x: number, y: number) => void, g: CanvasRenderingContext2D) => void, depth: number): Phaser.GameObjects.Image => {
      const key = `map-${++this.mapSerial}`;
      const tex = this.textures.createCanvas(key, (f.w + 2 * side) * TILE, (f.h + top + foot) * TILE);
      if (!tex) throw new Error('지도 그림을 만들지 못했습니다');
      const g = tex.context;
      g.translate(side * TILE, top * TILE);
      paint((name, x, y) => {
        const r = ATLAS.tiles[name];
        if (!r) throw new Error(`타일이 없습니다: ${name}`);
        g.drawImage(this.textures.get(r.sheet).getSourceImage() as HTMLImageElement, r.x, r.y, r.w, r.h, x * TILE, y * TILE, TILE, TILE);
      }, g);
      tex.refresh();
      return this.add.image(-side * TILE, -top * TILE, key).setOrigin(0).setDepth(depth);
    };
    const backdrop = this.town ? TOWN_BACKDROP : LOOKS[region].backdrop;
    this.map = [
      sheet((put, g) => {
        for (const { t, x, y } of tiles) {
          put(t.name, x, y);
          g.fillStyle = 'rgba(24,16,16,0.32)';
          if (t.shadeTop) g.fillRect(x * TILE, y * TILE, TILE, 5);
          if (t.shadeLeft) g.fillRect(x * TILE, y * TILE, 2, TILE);
          // 갈 수 없는 바깥은 멀어질수록 어둠에 잠긴다
          const far = Math.max(-x, x - f.w + 1, -y, y - f.h + 1);
          if (far <= 0) continue;
          g.globalAlpha = Math.min(DIM.most, far * DIM.step);
          g.fillStyle = backdrop;
          g.fillRect(x * TILE, y * TILE, TILE, TILE);
          g.globalAlpha = 1;
        }
      }, 0),
    ];
    this.waves = null;
    const waves = tiles.filter((c) => c.t.next);
    if (waves.length === 0) return;
    // 물결은 그림 두 장을 번갈아 보여 준다
    const second = sheet((put) => waves.forEach((c) => put(c.t.next!, c.x, c.y)), 1).setVisible(false);
    this.map.push(second);
    this.waves = this.time.addEvent({ delay: 760, loop: true, callback: () => second.setVisible(!second.visible) });
  }

  private addProp(p: Prop): void {
    const { moves, flat, floats, dark, wall, leads } = PROP_LOOKS[p.kind] ?? {};
    const key = moves ? `${p.kind}0` : dark && !this.town && !LOOKS[regionOf(this.run).id].sunlit ? dark : p.kind;
    const piece = ATLAS.props[key];
    if (!piece) throw new Error(`소품 그림이 없습니다: ${key}`);
    const x = Math.round(p.x * TILE + TILE / 2);
    const foot = this.town ? Math.round((p.y + 1) * TILE) + 1 : feet(p.y) + 1;
    const o = this.add.sprite(x, foot, piece.sheet, key).setOrigin(0.5, 1).setDepth(flat ? 2 : p.y * TILE + TILE - 3);
    if (moves) o.play({ key: p.kind, startFrame: Math.floor(hash(Math.round(p.x), Math.round(p.y)) * moves.order.length) });
    if (floats && !this.calm) this.tweens.add({ targets: o, y: '-=5', duration: floats, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
    this.stuff.push(o);
    const to = leads === 'exit' ? this.run.field.exit : leads && p;
    if (to) this.doors.push({ sprite: o, to });
    if (piece.h >= 60 && !wall) this.talls.push({ sprite: o, left: x - piece.w / 2 + 6, right: x + piece.w / 2 - 6, top: foot - piece.h, foot: p.y * TILE + TILE - 3 });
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

  private hushTales(): void {
    for (const t of this.tales) {
      t.actor?.destroy();
      t.things.forEach((o) => o.destroy());
      t.sign.destroy();
    }
    this.tales = [];
  }

  /** 곁 이야기의 표시를 지금 단계에 맞춰 다시 세운다. 무엇이 서 있을지는 이야기의 자료가 정한다 */
  private retell(): void {
    this.hushTales();
    const { run } = this;
    /** 머리 위의 말풍선. 이름표보다 위에 뜬다 */
    const sign = (x: number, y: number): Phaser.GameObjects.Sprite => this.add.sprite(x, y, ATLAS.props[`${SIGN}0`]!.sheet, `${SIGN}0`).setOrigin(0.5, 1).setDepth(y + 400).play(SIGN);
    for (const s of run.field.spots) {
      const at = s.kind === 'tale' ? taleBy(run, s.tale!)?.stage.at : undefined;
      if (!at) continue;
      const [x, y] = [cx(s.x), feet(s.y)];
      const stand = 'stand' in at ? at.stand : undefined;
      if (!stand || 'props' in stand) {
        const row = stand?.props ?? [];
        const things = row.map((name, i) => {
          const piece = ATLAS.props[name]!;
          const o = this.add.sprite(x + (i - (row.length - 1) / 2) * SPACING, y, piece.sheet, name).setOrigin(0.5, 1).setDepth(y);
          const kind = name.slice(0, -1);
          return this.anims.exists(kind) ? o.play(kind) : o;
        });
        this.tales.push({ who: '', actor: null, things, sign: sign(x, y - Math.max(20, ...things.map((o) => o.height)) - 4), place: null, thing: s });
        continue;
      }
      const [who, name, [look, tall, color]] = this.standIn(stand);
      const actor = new Actor(this, look);
      actor.tall = tall;
      actor.put(x, y);
      if (name) actor.name(name, color);
      this.tales.push({ who, actor, things: [], sign: sign(x, y - actor.top - 2), place: null, thing: s });
    }
    if (!this.town) return;
    for (const { who, actor } of this.folk) {
      const place = who.kind === 'npc' ? NPCS[who.id].place : null;
      if (place ? talesAt(run, place).length === 0 : !taleWith(run, who.id)) continue;
      this.tales.push({ who: '', actor: null, things: [], sign: sign(actor.x, actor.y - actor.top - 2), place: PLACES.find((p) => p.id === place) ?? null, thing: place ? undefined : who });
    }
    // 지키는 사람이 없는 곳에는 그 자리의 물건 위에 뜬다. 버드나무처럼 큰 것은 사람 키 위에 띄운다
    for (const p of PLACES) {
      const thing = TOWN_PROPS.find((o) => o.kind === p.id);
      if (Object.values(NPCS).some((n) => n.place === p.id) || !thing || talesAt(run, p.id).length === 0) continue;
      this.tales.push({ who: '', actor: null, things: [], sign: sign(cx(thing.x), feet(thing.y) - Math.min(ATLAS.props[thing.kind]!.h, 60)), place: p, thing: undefined });
    }
  }

  /** 곁 이야기에서 말을 걸 상대의 번호와 이름표, 생김새. 몹은 이름표를 달지 않는다 */
  private standIn(s: Exclude<Stand, { props: string[] }>): [who: string, name: string, look: Guise] {
    if ('user' in s) return [s.user, noteOf(s.user).who, userLook(s.user)];
    if ('lord' in s) return [s.lord, MOBS[s.lord].name, lordLook(s.lord)];
    if ('look' in s) return ['', s.name, neighborLook(s.look)];
    const { look, tall } = mobLook(s.mob);
    return [s.mob, '', [look, tall, NAME_COLOR.user]];
  }

  private addFolk(who: Folk): void {
    const [look, tall, color] = folkLook(who);
    const actor = new Actor(this, look);
    actor.tall = tall;
    actor.put(cx(who.x), feet(who.y));
    // 길동무는 이름까지 띄우면 모인 사람들의 이름과 겹친다. 누르면 창에 적힌다
    if (who.kind !== 'buddy') actor.name(who.name, color);
    if (who.kind !== 'npc' && who.x < 14 && look.sheet !== 'users') actor.sprite.setFlipX(who.kind === 'lord');
    this.folk.push({ who, actor });
    this.time.addEvent({ delay: 480 + Math.floor(hash(who.x, who.y) * 320), loop: true, callback: () => actor.breathe() });
  }

  /** 데리고 다니는 길동무를 일행 뒤에 세운다. 길동무를 알기 전에는 새해 이튿날부터 콩이가 따라온다. 결말의 밤에는 장면이 콩이를 따로 세운다. 마을에서는 콩이가 제자리에 가서 논다 */
  private leash(): void {
    const { run } = this;
    const mob = befriending(run) ? buddyOf(run) : run.loop > 0 ? FIRST.mob : null;
    const now = this.town && (mob === FIRST.mob || mob === honorOf(run)?.id) ? null : mob;
    if (now === this.petOf && (now === null || this.pet)) return;
    this.pet?.destroy();
    this.petOf = now;
    this.pet = now && new Actor(this, buddyLook(now).look);
  }

  private addHero(i: number): void {
    const h = this.run.party[i]!;
    const a = new Actor(this, heroLook(h.cls, 'down', dressOf(h)));
    // 뒤따르는 동료의 이름까지 띄우면 모인 사람들의 이름과 겹쳐 읽을 수 없다
    if (this.town && i === 0) a.name(h.name, NAME_COLOR.me, { shy: false });
    this.heroes.push(a);
  }

  private addPack(g: MobGroup): void {
    const list = g.boss ? g.mobs.slice(0, 1) : g.mobs;
    const odd = oddIn(this.run, g);
    const members = list.map((mob, i) => {
      const { look, tall } = mobLook(mob);
      const a = new Actor(this, i === odd ? { ...look, sheet: whiten(this, look.sheet) } : look);
      a.tall = tall;
      a.put(cx(g.x) + huddle(g, i).x, feet(g.y) + huddle(g, i).y, i);
      this.time.addEvent({
        delay: 420 + Math.floor(hash(g.id, i) * 260), loop: true,
        callback: () => !this.tweens.isTweening(a.sprite) && a.breathe(),
      });
      return a;
    });
    // 굴에서는 왕의 머리가 문에 겹쳐 그 위의 이름이 읽히지 않는다
    if (g.boss) members[0]!.name(MOBS[g.mobs[0]!].name, NAME_COLOR.lord, { plate: true, low: this.cave });
    this.packs.push({ group: g, members });
    this.star();
  }

  /** 찜한 재료를 주는 몹의 머리 위에 별을 띄운다. 다 모았으면 지운다 */
  private star(): void {
    const id = gathering(this.run);
    for (const { group, members } of this.packs) members.forEach((m, i) => m.badge(id && !group.boss && group.mobs[i] === HABITS[id].mob ? 'ui_star' : null));
  }

  /** 일행을 지금 칸에 맞춰 세운다. 서낭당에서 되살아나면 모두 한 칸에 모인다 */
  private place(): void {
    this.stride = null;
    if (!same(this.trail[0] ?? null, this.run.pos)) this.trail = [];
    if (this.trail.length === 0) this.trail = this.lineUp();
    this.heroes.forEach((h, i) => {
      const p = this.trail[i] ?? this.run.pos;
      h.put(cx(p.x), feet(p.y), i);
      const rank = costume('heroes_field', dressOf(this.run.party[i]!));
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
      // 나무나 서낭당 뒤에 서면 보이지 않는다
      const next = free.find((p) => !covered(f, p)) ?? free[0];
      line.push(next ?? { ...last });
    }
    return line;
  }

  // ───────── 움직이기 ─────────

  /** 다가가 말을 걸거나 손을 댈 수 있는 것 */
  private things(): Pt[] {
    const f = this.run.field;
    return [...this.folk.filter((x) => x.who.kind !== 'npc').map((x) => x.who), ...f.chests.filter((c) => !c.open), ...f.spots.filter((s) => !s.used || s.kind === 'peddler'), ...(f.mate ? [f.mate] : [])];
  }

  /** 화면의 한 점이 가리키는 칸과 거기에 있는 것 */
  private under(p: Pt): { to: Pt; foe: MobGroup | undefined; place: Place | null; thing: Pt | undefined } {
    const w = this.cameras.main.getWorldPoint(p.x, p.y);
    const to = { x: Math.floor(w.x / TILE), y: Math.floor(w.y / TILE) };
    // 머리 위의 말풍선은 뒤에 선 사람의 칸에 걸쳐 뜬다. 누르면 그 말풍선의 임자로 안다
    const off = ({ sign }: { sign: Phaser.GameObjects.Sprite }): number => Math.hypot(sign.x - w.x, sign.y - sign.height / 2 - w.y);
    const [told] = this.tales.filter(({ sign }) => sign.getBounds().contains(w.x, w.y)).sort((a, c) => off(a) - off(c));
    if (told) return { to, foe: undefined, place: told.place, thing: told.thing };
    const f = this.run.field;
    // 캐릭터 그림은 위 칸까지 올라오므로 한 칸 아래에 있는 것도 알아듣는다
    const over = (q: Pt): boolean => q.x === to.x && (q.y === to.y || q.y === to.y + 1);
    const someone = this.folk.find((x) => x.who.kind !== 'npc' && over(x.who))?.who;
    // 여럿이 뭉친 무리는 옆 칸까지 비어져 나와 선다. 몸을 누르면 그 무리로 안다
    const body = (m: Actor): boolean => Math.abs(m.x - w.x) <= GRIP && w.y <= m.y && w.y >= m.y - m.tall;
    return {
      to,
      foe: f.groups.find((g) => over(g) || (g.boss && Math.abs(g.x - to.x) <= 1 && to.y <= g.y && to.y >= g.y - 3)) ?? this.packs.find((k) => k.members.some(body))?.group,
      place: this.town && !someone ? placeAt(to) : null,
      thing: this.things().find(over) ?? this.doors.find((d) => d.sprite.getBounds().contains(w.x, w.y))?.to,
    };
  }

  /** 누르면 쫓아가거나 들르거나 말을 거는 것이 있는지 */
  private touchable(p: Pt): boolean {
    const { foe, place, thing } = this.under(p);
    return Boolean(foe ?? place ?? thing);
  }

  private point(on: boolean): void {
    this.game.canvas.style.cursor = on ? 'pointer' : '';
  }

  private aim(p: Pt, fresh: boolean): void {
    if (this.frozen || !this.run) return;
    this.lastAim = this.time.now;
    const { to, foe, place, thing = null } = this.under(p);
    const before = this.aimed;
    this.held = null;
    this.goal = this.aimed = null;
    // 굴에서는 문이나 길 끝의 것처럼 무리 너머를 누르면 그 길을 고른 것이다
    const spot = thing ?? to;
    const road = this.cave ? (foe ?? roadAt(this.run.field, spot)) : undefined;
    // 고르면 나머지 길이 무너지므로 먼저 그 앞에 가서 살핀다. 고른 길을 또 누르면 덤빈다. 길과 길 사이를 누른 것으로는 덤비지 않는다
    if (road && !(fresh && (foe || Math.abs(road.x - spot.x) <= 1) && (dist(road, this.run.pos) <= 1 || same(before?.to ?? null, road)))) return this.head(road, false);
    const hit = fresh ? (road ?? foe) : undefined;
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
    this.aimed = { to: thing ?? to, thing };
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

  /** 다음 할 일이 있는 쪽으로 걸어간다. meet이면 말을 걸 때까지, 아니면 앞에서 멈춘다. short는 남겨 두고 멈출 걸음 수 */
  head(to: Pt, meet: boolean, short = 0): void {
    if (this.frozen) return;
    this.halt();
    this.aimed = { to: { x: to.x, y: to.y }, thing: meet ? { x: to.x, y: to.y } : null };
    this.queue = this.route(this.aimed);
    // 주인 앞에서는 한 걸음 떨어져, 굴의 무리에게는 바로 앞에서 멈춘다. 싸울지는 스스로 정한다
    if (this.run.field.groups.some((g) => (g.boss || this.cave) && same(g, to))) short = this.cave ? 1 : 2;
    if (short > 0) this.queue = this.queue.slice(0, -short);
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

  /** 곁에 들를 곳이 있는지 알린다. 그곳을 지키는 사람 옆에 서도 된다 */
  private lookAround(): void {
    const near = (p: Pt): boolean => dist(p, this.run.pos) <= 1;
    if (this.town) this.hooks.onNear(PLACES.find((p) => near(p.stand) || Object.values(NPCS).some((n) => n.place === p.id && near(n))) ?? null);
    else if (this.cave) this.hooks.onFoe(this.run.field.groups.find(near) ?? null);
  }

  /** 붙어 서 있는 것에 손을 댄다. 걸어가 부딪힌 것과 같다. 여럿이면 바라보는 쪽이 먼저다 */
  poke(): void {
    if (this.frozen) return;
    const { pos, facing, field: f } = this.run;
    const near = [...this.things(), ...f.groups, ...f.props.filter((p) => p.kind === 'shrine0' || p.kind === 'rope0')];
    const dir = [facing, ...(Object.keys(DIRS) as Dir[])].find((d) => near.some((q) => same(q, endOf(pos, [d]))));
    if (!dir) return;
    this.run.facing = dir;
    this.faceAll();
    this.bump(endOf(pos, [dir]), true);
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
    this.peep();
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

  /** 앞 칸에 있는 것에 부딪혔으면 그 일을 부르고 true. meant는 그것을 눌러서 왔는지. 방향만 밀고 있었으면 아니다 */
  private bump(to: Pt, meant = this.aimed !== null): boolean {
    const f = this.run.field;
    const stop = (act: () => void): true => {
      this.halt();
      act();
      return true;
    };
    if (f.mate && same(f.exit, to)) return stop(() => this.hooks.onLocked());
    if (same(f.exit, to) && this.hooks.onDoor()) return stop(() => {});
    const chest = f.chests.findIndex((c) => same(c, to));
    if (chest >= 0) return stop(() => f.chests[chest]!.open || this.hooks.onChest(chest));
    const spot = f.spots.findIndex((s) => same(s, to) && !(s.kind === 'note' && s.used));
    if (spot >= 0) return stop(() => (!f.spots[spot]!.used || f.spots[spot]!.kind === 'peddler') && this.hooks.onSpot(spot));
    if (same(f.mate, to)) return stop(() => this.hooks.onMate());
    const g = f.groups.find((o) => same(o, to));
    if (g) return stop(() => this.hooks.onTouch(g, !g.boss && !g.chasing && g.dir === this.run.facing));
    if (walkable(f, to.x, to.y)) return false;
    if (f.props.some((p) => p.kind === 'shrine0' && same(p, to))) return stop(() => this.hooks.onShrine());
    if (f.props.some((p) => p.kind === 'rope0' && same(p, to))) return stop(() => this.hooks.onRope(!meant));
    if (this.town) {
      const who = this.folk.find((x) => same(x.who, to))?.who;
      if (who && who.kind !== 'npc') return stop(() => this.hooks.onFolk(who));
      const place = placeAt(to);
      if (place && (who || (place.door && Math.abs(to.x - place.stand.x) <= 1))) return stop(() => this.hooks.onPlace(place));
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
        who.tread(this.foot);
        if (d === 'left' || d === 'right') who.sprite.setFlipX(d === 'right');
      } else this.pose(i, d, this.foot);
      legs.push({ who, from: { x: cx(prev.x), y: feet(prev.y) }, to: { x: cx(p.x), y: feet(p.y) }, order: i });
    });
    this.stride = { t: spare, legs };
    this.drawStride();
  }

  private footfall(p: Pt): string {
    return this.town ? townFooting(p) : footingOf(this.run.field, regionOf(this.run).id, p);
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
    if (this.pet && !this.stride) this.pet.tread(0);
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

  /** 주인이 위쪽 판 밑에 서면 비쳐 보이게 그 판을 옅게 한다. 눕힌 휴대폰처럼 낮은 화면에서는 지도를 내려도 다 드러나지 않는다 */
  private peep(): void {
    // 굴의 왕은 길목에서 움직이지 않는다. 남은 체력을 보고 길을 고르는 곳이라 판을 또렷이 둔다
    const lord = this.guest?.actor ?? (this.cave ? undefined : this.packs.find((p) => p.group.boss)?.members[0]);
    const { x, y } = this.cameras.main.worldView;
    const { zoom } = this.scale;
    const half = (lord?.tall ?? 0) * GIRTH;
    const under = this.lids().map((p) => lord !== undefined && (lord.x - half - x) * zoom < p.right && (lord.x + half - x) * zoom > p.left && (lord.y - lord.tall - y) * zoom < p.bottom && lord.y > y);
    const now = under.join();
    if (now === this.thinned) return;
    this.thinned = now;
    this.thin(under);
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
        const { lift, pose } = GAITS[MOBS[g.mobs[i]!].gait ?? 'walk'];
        m.sprite.setFrame(look.frame + MOB_POSE[pose]);
        if (g.x !== was.x) m.sprite.setFlipX(g.x > was.x);
        m.glide(cx(g.x) + huddle(g, i).x, feet(g.y) + huddle(g, i).y, hostile ? 300 : 380, i, this.calm ? 0 : lift, () => m.sprite.setFrame(look.frame));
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
    this.captions.hide();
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
