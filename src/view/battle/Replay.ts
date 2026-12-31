import Phaser from 'phaser';
import { ATLAS } from '../../assets';
import { BUDDY, REST_GAIN, roves } from '../../core/battle';
import type { ArtId, Battle, BattleEvent, ClassId, Edge, HabitId, LinkId, MobSkillId, StatusId, TraitId, Unit, Wrap } from '../../core/types';
import { FEED } from '../../data/buddies';
import { ITEMS } from '../../data/items';
import { LINKS } from '../../data/links';
import { MOBS } from '../../data/mobs';
import { MASTERY_NAMES, MOB_SKILLS, SKILLS } from '../../data/skills';
import { statusOf } from '../../data/status';
import type { Cue } from '../Stage';
import { ART_ACTS, COMBO_ACTS, DUES, GROUNDED, HABIT_ACTS, HERO_ACTS, IMPACT, MOB_ACTS, QUIRKS, SPORES, STATUS_ACTS, changeOf, flairOf, strikeOf, type Act, type How, type Weight } from './acts';
import type { Effects } from './Effects';
import { sheetOfIcon, type Body, type Fighter, type Spot } from './Fighter';
import { arrange, goesOn, isHit, partOf } from './order';

export interface PlayHooks {
  onEvent(e: BattleEvent): void;
  onBanner(text: string, sub: string): void;
  /** 합격기의 두 얼굴이 지나가는 동안 기다린다 */
  onCombo(e: Extract<BattleEvent, { t: 'combo' }>): Promise<void>;
  /** 싸움 도중에 끼어드는 이야기 */
  onScene(id: string): Promise<void>;
}

/** 재생하는 쪽이 전투 화면에 기대는 것 */
export interface Board extends Phaser.Scene {
  readonly battle: Battle;
  readonly views: Map<string, Fighter>;
  readonly fx: Effects;
  addView(u: Unit): Fighter;
  /** 길동무가 잠깐 들어왔다 나간다 */
  visit(u: Unit): Fighter;
  dismiss(v: Fighter): void;
  bodyOf(u: Unit): Body;
  slot(v: Fighter): Spot;
  rehome(v: Fighter): void;
  dim(v: Fighter, on: boolean): void;
  /** 뒤에 와 준 사람들이 뛰어오른다. 용이 싸움터 위를 지나간다 */
  cheer(times: number): void;
  flyby(): Promise<void>;
}

/** 뒤에 선 이들이 거드는 일의 이름과 덧붙이는 말 */
const AIDS: Record<Extract<BattleEvent, { t: 'aid' }>['kind'], [name: string, sub: string]> = {
  arrows: ['화살비', '뒤에서 쏜다'], all: ['모두의 한 방', '다 같이!'], rain: ['용의 비', '달아오른 쇠를 식힌다'], rise: ['모두의 축원', '다시 일어선다'],
};

/** 위에서 떨어지거나 가운데가 정해진 효과라 뒤집지 않는다 */
const UPRIGHT = new Set(['favor', 'meteor', 'combo_flame', 'combo_cross', 'combo_life', 'combo_ward', 'combo_storm', 'shatter', 'burst']);

/** 움직임에 걸리는 시간(ms). 달려들기, 들이받기, 뛰어오르기, 던진 것이 날아가기, 큰 기술 앞의 숨 */
const DASH = 130;
const RAM = 90;
const LEAP = 260;
const FLIGHT = 170;
const BREATH = 380;
/** 던진 떡이 떠오르는 높이(도트)와, 날아가는 시간(ms) */
/** 길동무가 제 몸에 뜬 효과를 마저 보여 주고 나가는 데 가장 오래 걸리는 시간 */
const LINGER = 400;
const TOSS = { up: 34, ms: 380 };
/** 화면 밖으로 다 나간 자리까지의 거리(도트) */
const OFFSTAGE = 50;
/** 내던져진 사람이 떠오르는 높이(도트)와, 떨어질 때까지의 시간(ms) */
const HURL = { up: 60, ms: 440 };
/** 무게마다 맞는 순간에 멈추는 시간(ms) */
const STOP: Record<Weight, number> = { 0: 30, 1: 50, 2: 90, 3: 150 };
/** 큰 기술을 쓸 때 모이는 기운의 빛깔 */
const AURA: Record<ClassId | 'foe', number> = { warrior: 0xff9878, rogue: 0xa8f0dc, mage: 0xffb060, taoist: 0xfff4c0, foe: 0xff7860 };
const auraOf = (v: Fighter): number => (v.cls ? AURA[v.cls] : (flairOf(v).aura ?? AURA.foe));

/** 붙들린 상태. 왕이 삼켰거나, 물속에 눌렀거나, 실뭉치에 감겼다 */
type Held = Extract<StatusId, 'gulped' | 'pinned' | 'wrapped'>;
/** 붙들릴 때와 풀려날 때의 소리 */
const GRIPS: Record<Held, { take: string; free: string; rate: number }> = { gulped: { take: 'drink', free: 'wave', rate: 1.4 }, pinned: { take: 'water', free: 'wave', rate: 1.4 }, wrapped: { take: 'flee', free: 'slash2', rate: 0.8 } };

/** 피해가 덜 들어간 까닭 */
const DULLED = new Set<Edge>(['guard', 'dull', 'shell', 'cover', 'lit', 'late']);
/** 숫자 곁에 함께 띄우는 까닭. 수비는 스스로 고른 것이라 적지 않는다 */
const EDGES: Partial<Record<Edge, string>> = { weak: '약점!', broken: '빈틈!', shell: '껍데기', cover: '가려졌다', dull: '덜 듣는다', lit: '등불이 지킨다', rival: '맞수!', late: '나중에!' };
/** 막아 낸 까닭마다 띄우는 말. 따로 없으면 그냥 막은 것이다 */
const WARDS = { read: '흘려 냈다!', lit: EDGES.lit!, thick: '튕겼다!' };
/** 껍데기가 깨지며 흩어지는 빛깔. 제 껍데기가 아니면 감싼 것의 빛깔이다 */
const SHARDS: Record<Wrap | 'own', number> = { own: 0xe0c890, silk: 0xf0e8d8, scrap: 0xb8b8c8 };

/** 규칙이 돌려준 사건을 몸짓, 효과, 소리로 보여 준다 */
export class Replay {
  /** 싸움 도중의 이야기를 듣는 동안 */
  telling = false;
  private weight: Weight = 0;
  /** 첫 타격에 걸 흔들림과 번쩍임. 터뜨리고 나면 비운다 */
  private blow: Pick<Act, 'shake' | 'flash' | 'hurl'> | null = null;
  /** 이 기술에 맞은 사람이 공중에 뜨는지 */
  private hurls = false;
  /** 첫 타격이 지나갔는지 */
  private struck = false;
  /** 기본 공격이 맞는 순간에 멈추는 시간(ms) */
  private stop = 0;
  /** 맞는 사람마다 따로 떨어지는 효과와 그 사이(ms). 불꽃놀이와 천둥기도 */
  private spark: { fx: string; sfx: string; gap: number; weight: Weight } | null = null;
  /** 합격기에서 남은 타격 수 */
  private left = 0;
  /** 기술이 이미 제 소리를 냈다. 뒤따르는 회복과 상태가 같은 소리를 또 내지 않는다 */
  private voiced = false;
  /** 이어서 나타나는 것에 틀 그림. 적지 않으면 연기가 오른다 */
  private entrance: string | null = null;
  /** 떡을 받아먹고 따라나선 것 */
  private readonly tame = new Set<string>();
  /** 이 기술에서 터진 연계를 이미 알렸다 */
  private linked = false;
  /** 옮겨 다니며 치는 기술에서 몇째로 옮겨 온 적인지 */
  private nth = 0;
  /** 이 기술이 끝나지 않고 다음 적에게 옮겨 간다 */
  private onward = false;
  /** 동작이 끝난 뒤 쉬어 가는 시간(ms) */
  private linger = 0;

  constructor(
    private readonly board: Board,
    private readonly sfx: (name: string, o?: Cue) => void,
  ) {}

  private get fx(): Effects {
    return this.board.fx;
  }

  /** 효과음. at은 그 소리가 가장 크게 울려야 하는 때(ms 뒤) */
  private cue(name: string, o: { rate?: number; volume?: number; at?: number } = {}): void {
    this.sfx(name, { rate: o.rate, volume: o.volume, hit: o.at === undefined ? undefined : this.fx.ms(o.at) / 1000, brief: this.fx.rate > 1 });
  }

  private move(v: Fighter, x: number, y: number, ms: number, ease = 'Cubic.easeOut'): Promise<void> {
    v.stop?.();
    return new Promise((ok) => {
      const tween = this.board.tweens.add({ targets: v.sprite, x, y, duration: this.fx.ms(ms), ease, onUpdate: () => v.shadow.setPosition(v.sprite.x, v.sprite.y + v.body.hover), onComplete: () => v.stop?.() });
      v.stop = () => {
        v.stop = null;
        tween.stop();
        ok();
      };
    });
  }

  /** 포물선을 그리며 뛴다. 그림자는 땅을 따라간다 */
  private leap(v: Fighter, x: number, y: number, up: number, ms: number): Promise<void> {
    v.stop?.();
    const from = { x: v.sprite.x, y: v.sprite.y };
    return new Promise((ok) => {
      const step = (t: number): void => {
        const ground = from.y + (y - from.y) * t;
        v.sprite.setPosition(from.x + (x - from.x) * t, ground - Math.sin(Math.PI * t) * up);
        v.shadow.setPosition(v.sprite.x, ground);
      };
      const tween = this.board.tweens.addCounter({ from: 0, to: 1, duration: this.fx.ms(ms), ease: 'Sine.easeIn', onUpdate: (t) => step(t.getValue() ?? 1), onComplete: () => v.stop?.() });
      v.stop = () => {
        v.stop = null;
        tween.stop();
        ok();
      };
    });
  }

  /** 새 동작을 시작한다. 되돌아가던 움직임이나 예약이 이 동작을 끊지 않는다 */
  private engage(v: Fighter): void {
    v.act += 1;
    v.busy = true;
  }

  /** 다가가지 않는 기술은 제자리에서 쓴다. 방금 때리고 돌아가던 중이면 돌아오면서 쓴다 */
  private stay(v: Fighter, how: How): void {
    if (how !== 'close' && how !== 'leap' && v.sprite.x !== v.home.x) void this.move(v, v.home.x, v.home.y, 130);
  }

  /** 그사이 새 동작을 시작하지 않았을 때만 실행한다 */
  private later(v: Fighter, ms: number, fn: () => void): void {
    const act = ++v.act;
    this.board.time.delayedCall(this.fx.ms(ms), () => {
      if (v.act === act && !v.down) fn();
    });
  }

  private length(name: string): number {
    const s = ATLAS.fx[name]!;
    return (s.frames / s.fps) * 1000;
  }

  /** 효과가 닿기까지 걸리는 시간 */
  private impact(name: string): number {
    return IMPACT[name] ?? Math.min(300, this.length(name) * 0.4);
  }

  private body(v: Fighter): Spot {
    const { lift } = v.body;
    return { x: v.home.x, y: v.home.y - lift - Math.round(Math.min(v.tall - lift, 110) * 0.5) };
  }

  /** 바닥에 닿는 효과의 아래 끝. 바닥과 상관없으면 null */
  private level(name: string, foot: number): number | null {
    const sink = GROUNDED[name];
    return sink === undefined ? null : Math.min(this.board.scale.height, foot + sink);
  }

  private fxOn(name: string, v: Fighter, o: { scale?: number; tint?: number; upend?: boolean; flip?: boolean } = {}): Promise<void> {
    const c = this.body(v);
    return this.fx.strip(name, c.x, this.level(name, v.home.y) ?? c.y, { ...o, flip: o.flip ?? (v.side === 'ally' && !UPRIGHT.has(name)) });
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
    return this.fx.strip(name, c.x, this.level(name, floor) ?? c.y - 26, { flip: list[0]!.side === 'ally' && !UPRIGHT.has(name) });
  }

  /** 한 턴의 사건을 차례로 보여 준다 */
  async run(events: BattleEvent[], hooks: PlayHooks): Promise<void> {
    const list = arrange(events);
    try {
      for (const [i, e] of list.entries()) {
        // 기술 하나가 벌인 일이 끝났다. 다음 적에게 옮겨 가는 동안은 아직 끝나지 않았다
        if (partOf(e) === null && e.t !== 'log') {
          if (!this.onward) await this.unwind();
          if (e.t !== 'revive' && e.t !== 'named') this.voiced = false;
        }
        if (e.t === 'skill') this.onward = goesOn(e, list.slice(i + 1).find((x) => x.t === 'skill'));
        hooks.onEvent(e);
        // 한 사람이 연달아 오르면 마지막 레벨만 크게 띄운다
        if (e.t === 'level' && list.slice(i + 1).some((x) => x.t === 'level' && x.uid === e.uid)) continue;
        if (e.t === 'combo') this.left = countHits(list, i + 1);
        // 기록 글과 연계의 이름은 때를 잡아먹지 않으므로 그다음 일을 본다
        await this.show(e, hooks, list.slice(i + 1).find((x) => x.t !== 'log' && x.t !== 'link'));
      }
      await this.unwind();
      await this.gather();
    } finally {
      this.reset();
      for (const v of this.board.views.values()) {
        // 이긴 자세는 전투 화면이 닫힐 때까지 둔다
        if (v.down || (this.board.battle.over === 'win' && v.side === 'ally')) continue;
        v.busy = false;
        v.pose(v.rest);
        v.settle();
      }
    }
  }

  /** 하던 동작을 잊는다 */
  reset(): void {
    this.begin(0);
    this.linger = 0;
    this.onward = false;
  }

  /** 새 동작을 시작한다. blow는 첫 타격에 걸 흔들림과 번쩍임이다 */
  private begin(weight: Weight, blow: Pick<Act, 'shake' | 'flash' | 'hurl'> | null = null): void {
    this.weight = weight;
    this.blow = blow;
    this.hurls = blow?.hurl === true;
    this.struck = false;
    this.spark = null;
    this.voiced = false;
    this.linked = false;
    this.entrance = null;
  }

  /** 큰 기술이 끝나면 한숨 돌리고 배경을 다시 밝힌다 */
  private async unwind(): Promise<void> {
    const rest = this.linger;
    this.linger = 0;
    if (rest === 0) return;
    await this.fx.wait(rest);
    this.fx.dusk(false, 200);
  }

  /** 때리고 돌아오던 사람이 제자리에 설 때까지 기다린다 */
  private async gather(who: readonly Fighter[] = [...this.board.views.values()]): Promise<void> {
    for (let i = 0; i < 12 && who.some((v) => v.astray); i++) await this.fx.wait(40);
  }

  private async show(e: BattleEvent, hooks: PlayHooks, next?: BattleEvent): Promise<void> {
    const v = 'uid' in e ? this.board.views.get(e.uid) : undefined;
    // 여럿이 한꺼번에 맞거나 나으면 숫자를 거의 함께 띄운다
    const together = isHit(e) ? isHit(next) : e.t === 'heal' ? next?.t === 'heal' : next !== undefined && next.t === e.t && 'uid' in next && 'uid' in e && next.uid !== e.uid;
    switch (e.t) {
      case 'melee':
        return this.showMelee(e);
      case 'skill':
        return this.showSkill(e, hooks, isHit(next));
      case 'combo':
        return this.showCombo(e, hooks);
      case 'link':
        return this.showLink(v, e.link, hooks);
      case 'mobskill':
        return this.showMobSkill(e, hooks, isHit(next));
      case 'damage':
        return this.showDamage(e, together);
      case 'heal':
        return v ? this.showHeal(v, e, together) : undefined;
      case 'mp':
        // 때릴 때와 턴 끝에 조금씩 차는 마력까지 보여 주면 흐름이 끊긴다
        if (v && e.gain > v.maxMp * REST_GAIN * 0.9) {
          void this.fxOn('mpup', v);
          this.fx.pop(v, `마력 +${e.gain}`, '#90b4e8');
          await this.fx.wait(together ? 40 : 160);
        } else if (v && e.from && e.gain > 0) this.fx.pop(v, `마력 +${e.gain}`, '#90b4e8');
        return;
      case 'item':
        return v ? this.showItem(v, e) : undefined;
      case 'feed':
        return v ? this.showFeed(v, e) : undefined;
      case 'buddy':
        return this.showBuddy(e.unit);
      case 'block':
        return this.showBlock(v, e.read ? 'read' : e.lit ? 'lit' : e.thick ? 'thick' : null, together);
      case 'miss':
        if (v) this.fx.pop(v, '빗나감', '#ccc4b4');
        this.cue('miss');
        return this.fx.wait(together ? 45 : 120);
      case 'status':
        return v ? this.showStatus(v, e, together) : undefined;
      case 'smite':
        return v ? this.showSmite(v) : undefined;
      case 'due':
        return v ? this.showDue(v, e.status) : undefined;
      case 'row':
        if (v) await this.showRow(v, e.row, e.lane);
        return;
      case 'down':
        return v ? this.showDown(v, together) : undefined;
      case 'burst':
        return v ? this.showBurst(v) : undefined;
      case 'revive':
        return v ? this.showRevive(v, e.hp) : undefined;
      case 'leave':
        if (v) await (e.fades ? this.showFade(v, together) : this.showLeave(v));
        return;
      case 'mastery':
        if (v) this.fx.pop(v, `${MASTERY_NAMES[e.lv]}!`, '#f0d870', 1, -8);
        this.cue('mastery');
        return this.fx.wait(320);
      case 'level':
        if (v) {
          v.hp = e.hp;
          v.maxHp = e.maxHp;
          void this.fxOn('levelup', v);
          this.fx.pop(v, `레벨 ${e.level}`, '#f0d870', 1);
        }
        this.cue('levelup');
        return this.fx.wait(together ? 180 : 300);
      case 'learn':
        // 동료가 배운 것은 기록에만 남긴다. 셋이 함께 오르면 누구 것인지 알 수 없는 띠가 줄줄이 지나간다
        if (e.uid !== 'me') return undefined;
        hooks.onBanner(SKILLS[e.skill].name, '새 기술을 배웠다');
        this.cue('learn');
        return this.fx.wait(620);
      case 'charge':
        return v ? this.showCharge(v, e.skill, hooks) : undefined;
      case 'interrupt':
        return v ? this.showInterrupt(v) : undefined;
      case 'form':
        return v ? this.showForm(v, e.form, hooks) : undefined;
      case 'gauge':
        return v ? this.showGauge(v, e.now, e.up) : undefined;
      case 'beat':
        return v ? this.showBeat(v, e.nth) : undefined;
      case 'trip':
        return v ? this.showTrip(v, together) : undefined;
      case 'quirk':
        return v ? this.showQuirk(v, e.trait) : undefined;
      case 'art':
        return v ? this.showArt(v, e.art) : undefined;
      case 'habit':
        if (v) this.showHabit(v, e.habit);
        return;
      case 'even':
        return this.showEven(e.shares);
      case 'become':
        return v ? this.showBecome(v, e.unit, hooks) : undefined;
      case 'shell':
        if (v) this.showShell(v, e.left, e.wrap);
        return;
      case 'look':
        return v ? this.showLook(v, e.look) : undefined;
      case 'named':
        if (v) {
          void this.fx.strip('ledger', v.home.x, v.home.y - v.tall - 14);
          this.cue('name');
          if (e.count > 0) this.fx.pop(v, `${e.count}획`, '#c83c2c', 1);
        }
        return this.fx.wait(420);
      case 'aid':
        return this.showAid(e.kind, hooks);
      case 'cheer':
        this.cue('chat', { volume: 0.7 });
        return this.fx.wait(340);
      case 'mend':
        this.cue('learn', { volume: 0.5 });
        return this.fx.wait(e.share > 0.9 ? 1000 : 520);
      case 'maxhp':
        if (v) {
          v.hp = e.hp;
          v.maxHp = e.maxHp;
        }
        return;
      case 'join': {
        const n = this.board.addView(e.unit);
        for (const x of this.board.views.values()) if (x.side === n.side && !x.busy) x.home = this.board.slot(x);
        this.board.rehome(n);
        void this.fxOn(this.entrance ?? 'poof', n);
        this.cue('smoke');
        return this.fx.wait(260);
      }
      case 'say':
        if (v) this.fx.bubble(v, e.text);
        // 말한 이의 머리 위에 곧 상태가 뜨면 말부터 읽게 한다
        return this.fx.wait(next?.t === 'status' && next.uid === e.uid ? 1300 : 60);
      case 'scene':
        this.fx.rush = false;
        await this.gather();
        this.telling = true;
        await hooks.onScene(e.id);
        this.telling = false;
        return;
      case 'over':
        this.fx.night(false);
        if (e.result !== 'win') return this.fx.wait(300);
        await this.gather();
        for (const x of this.board.views.values()) if (x.side === 'ally' && !x.down) {
          x.busy = true;
          x.pose('win');
        }
        return this.fx.wait(520);
      default:
        return;
    }
  }

  private home(v: Fighter): void {
    if (v.down) return;
    v.busy = true;
    v.pose(v.rest);
    const { act } = v;
    void this.move(v, v.home.x, v.home.y, 130).then(() => {
      // 그사이 시작한 새 동작이 잡은 자세를 풀지 않는다
      if (v.act !== act) return;
      v.busy = false;
      // 돌아오는 동안 화면 크기가 바뀌었어도 지금의 제자리에 선다
      if (!v.down) v.settle();
    });
  }

  /** 달려들어 디딜 높이. 덩치가 큰 주인은 윗줄로 다 올라가면 머리가 화면 밖으로 나가 절반만 올라간다 */
  private footing(v: Fighter, y: number): number {
    return v.boss && y < v.home.y ? Math.round((y + v.home.y) / 2) : y;
  }

  /** 때리러 달려든다. behind면 등 뒤로 돌아간다. ram이면 뒤로 당겼다가 들이받는다 */
  private async dash(v: Fighter, to: Fighter, how: 'front' | 'behind' | 'ram' = 'front'): Promise<void> {
    const dir = v.side === 'ally' ? 1 : -1;
    this.engage(v);
    v.away = true;
    v.drawBar();
    if (v.stays) {
      v.pose('ready');
      await this.move(v, v.home.x + dir * 22, v.home.y, DASH, 'Quad.easeIn');
      return;
    }
    const reach = to.boss ? to.sprite.width * 0.4 : 30;
    const gap = Math.max(reach, v.boss ? v.sprite.width * 0.42 : 0) * (how === 'behind' ? -1 : 1);
    v.sprite.setDepth(to.home.y + 1);
    const y = this.footing(v, to.home.y + Math.round(to.body.hover * 0.6));
    if (how === 'behind') {
      v.stop?.();
      void this.fx.strip('smoke', v.sprite.x, v.sprite.y - 24);
      v.sprite.setAlpha(0);
      await this.fx.wait(DASH);
      const x = Phaser.Math.Clamp(to.home.x - dir * gap, 20, this.board.scale.width - 20);
      v.sprite.setPosition(x, y).setFlipX(!v.body.flip).setAlpha(v.shade);
      v.shadow.setPosition(v.sprite.x, v.sprite.y);
      return;
    }
    v.pose('ready');
    // 뛰어넘는 적은 앞줄의 머리 위로 뛴다
    if (v.mob && MOBS[v.mob].trait?.id === 'leap') return this.leap(v, to.home.x - dir * gap, y, 44, DASH);
    await this.move(v, to.home.x - dir * gap, y, how === 'ram' ? RAM : DASH, how === 'ram' ? 'Expo.easeIn' : 'Quad.easeIn');
  }

  /** 뛰어올라 덮친다. 한 사람이면 그 앞에, 여럿이면 한가운데에 떨어진다 */
  private async pounce(v: Fighter, targets: Fighter[]): Promise<void> {
    const dir = v.side === 'ally' ? 1 : -1;
    const to = targets.length > 1 ? this.midst(targets) : targets[0]!.home;
    v.away = true;
    v.drawBar();
    v.pose('strike');
    v.sprite.setDepth(Math.max(...targets.map((t) => t.home.y)) + 1);
    await this.leap(v, to.x - dir * (v.boss ? v.sprite.width * 0.3 : 22), this.footing(v, to.y), v.boss ? 64 : 40, LEAP);
  }

  /** 손에서 던진 것이 날아가 닿는다 */
  private async bolt(v: Fighter, to: Fighter, fx: string, scale = 1): Promise<void> {
    const c = this.body(to);
    const dir = v.side === 'ally' ? 1 : -1;
    const orb = this.board.add.sprite(v.sprite.x + dir * 22, v.sprite.y - Math.min(v.tall, 60) * 0.7, ATLAS.fx[fx]!.sheet, `${fx}:0`).setDepth(9100).setFlipX(dir < 0).setScale(scale);
    await new Promise<void>((ok) => this.board.tweens.add({ targets: orb, x: c.x - dir * 8, y: c.y, duration: this.fx.ms(FLIGHT), ease: 'Quad.easeIn', onComplete: () => ok() }));
    orb.destroy();
  }

  private async showMelee(e: Extract<BattleEvent, { t: 'melee' }>): Promise<void> {
    const v = this.board.views.get(e.uid);
    const to = this.board.views.get(e.target);
    if (!v || !to || v.down) return;
    if (e.counter) {
      this.fx.pop(v, '반격!', '#e0c0f0');
      this.cue('counter');
    }
    const s = strikeOf(v.mob, v.look ?? v.cls);
    // 숨어 있다가 치는 첫 한 번은 크게 들어간다
    this.begin(v.status.includes('hide') ? 2 : e.behind ? 1 : 0);
    this.stop = s.stop;
    const rate = (s.rate ?? 1) * (0.94 + Math.random() * 0.12);
    const c = this.body(to);
    const flip = v.side === 'enemy' || e.behind === true;
    const scale = to.boss && s.how === 'close' ? 1.5 : 1;
    const draw = (upend = false): void => void this.fx.strip(s.fx, c.x, this.level(s.fx, to.home.y) ?? c.y, { flip: s.how === 'cast' ? false : flip, upend, scale });
    const at = (s.again ?? 0) + this.impact(s.fx);
    if (s.how === 'close') {
      // 입을 벌리고 달려들어 닿는 순간에 다문다
      const early = s.again ? 0 : Math.max(0, Math.min(DASH, at - 75));
      this.cue(e.behind ? 'stab' : s.sfx, { rate, volume: s.volume, at: DASH + at - early });
      if (early > 0) this.board.time.delayedCall(this.fx.ms(DASH - early), () => draw());
      await this.dash(v, to, e.behind ? 'behind' : 'front');
      v.pose('strike');
      if (early === 0) draw();
      if (s.again) this.board.time.delayedCall(this.fx.ms(s.again), () => draw(true));
      await this.fx.wait(at - early);
    } else {
      this.engage(v);
      v.pose('cast');
      const fly = s.how === 'bolt' ? FLIGHT : 0;
      this.cue(s.sfx, { rate, volume: s.volume, at: 110 + fly + at });
      await this.fx.wait(110);
      v.pose('strike');
      if (fly) await this.bolt(v, to, s.fx, 0.7);
      draw();
      await this.fx.wait(at);
    }
    this.later(v, 190, () => {
      v.sprite.setFlipX(v.body.flip);
      this.home(v);
    });
  }

  private views2(ids: string[]): Fighter[] {
    return ids.flatMap((id) => this.board.views.get(id) ?? []);
  }

  /** 큰 기술 앞에서 숨을 들인다. 배경이 어두워지고 쓰는 사람에게 기운이 모인다 */
  private brace(v: Fighter | null): void {
    this.fx.dusk(true, BREATH);
    if (v) void this.fxOn('gather', v, { tint: auraOf(v), scale: v.boss ? 1.5 : 1, flip: false });
  }

  private async showSkill(e: Extract<BattleEvent, { t: 'skill' }>, hooks: PlayHooks, hits: boolean): Promise<void> {
    const v = this.board.views.get(e.uid);
    if (!v) return;
    const s = SKILLS[e.skill];
    const act = HERO_ACTS[e.skill];
    const targets = this.views2(e.targets);
    const lead = targets[0];
    // 한 턴 뒤에 떨어지는 별은 부를 때와 떨어질 때가 다르다
    const star = s.later === true;
    if (star && !e.echo) {
      this.begin(1);
      hooks.onBanner(s.name, '다음 턴 끝에 떨어진다');
      this.engage(v);
      v.pose('cast');
      this.cue('buff');
      void this.fxOn('might', v);
      await this.fx.wait(460);
      this.home(v);
      return;
    }
    const again = e.echo === true && !star;
    /** 앞의 적에게서 다음 적에게 옮겨 가 친다 */
    const moved = again && roves(e.skill);
    const side = act.behind ? 'behind' : 'front';
    this.nth = moved ? this.nth + 1 : 0;
    this.begin(act.weight ?? 1, act);
    // 나쁜 효과를 거는 기술과 이로운 기술은 저마다 소리가 있다. 뒤따르는 숫자가 또 울리지 않게 한다
    this.voiced = !hits;
    if (!again) hooks.onBanner(s.name, MASTERY_NAMES[e.lv as 1 | 2 | 3 | 4] ?? '');
    if (!e.echo) {
      this.engage(v);
      if (!s.coats) this.stay(v, act.how);
      v.pose('cast');
    }
    const heavy = this.weight >= 2 && !again;
    const ready = again ? 0 : heavy ? BREATH : act.how === 'self' ? 140 : 230;
    if (heavy) this.brace(star ? null : v);
    if (!moved) this.linger = heavy ? 300 : 0;
    // 등 뒤로 넘어가는 기술은 이어지는 근접 연출이 보여 준다
    if (s.coats && !again) return this.fx.wait(ready);
    if (!lead) return;
    const at = this.impact(s.fx);
    const travel = again && !moved ? 0 : act.how === 'close' ? DASH : act.how === 'leap' ? LEAP : act.how === 'bolt' ? FLIGHT : 0;
    const rise = act.rise && !again ? this.impact(act.rise) : 0;
    if (hits) this.cue(act.sfx, { at: ready + rise + travel + at });
    await this.fx.wait(ready);
    if (!hits) this.cue(act.sfx);
    if (act.first) this.cue(act.first, { volume: 0.7, at: travel + 60 });
    if (act.rise && !again) {
      void this.fxOn(act.rise, v);
      await this.fx.wait(rise);
    }

    if (act.how === 'close') {
      if (!again || moved) await this.dash(v, lead, side);
      // 닿기까지 오래 걸리는 기술은 웅크렸다가 닿는 순간에 내지른다
      v.pose(at > 200 ? 'ready' : 'strike');
      const c = this.body(lead);
      // 뒷줄까지 가르는 칼은 앞뒤 사이에 그린다
      if (s.through) void this.fx.strip(s.fx, c.x + 24, c.y);
      // 옮겨 다니며 칠 때는 칼자국의 방향을 번갈아 바꾼다
      else void this.fxOn(s.fx, lead, { upend: this.nth % 2 === 1, ...(act.behind && this.nth >= 2 && { flip: true }) });
      if (e.lv >= 3) this.board.time.delayedCall(this.fx.ms(at + 40), () => void this.fx.strip('cut', c.x, c.y, { upend: true }));
      await this.fx.wait(at);
      v.pose('strike');
      // 이어서 칠 적이 있으면 돌아가지 않고 바로 옮겨 간다
      if (this.onward) return;
      this.later(v, 260, () => {
        v.sprite.setFlipX(v.body.flip);
        this.home(v);
      });
      return;
    }
    if (act.how === 'leap') {
      v.away = true;
      v.drawBar();
      await this.leap(v, this.board.scale.width / 2 - 10, this.midst(targets).y, 44, LEAP);
      v.pose('strike');
      void this.fxAmid(s.fx, targets);
      targets.forEach((t, i) => this.board.time.delayedCall(this.fx.ms(i * 60), () => void this.fxOn('slam', t, { scale: 0.75 })));
      await this.fx.wait(at);
      this.later(v, 320, () => this.home(v));
      return;
    }
    if (s.gives && statusOf(s.gives.status).hits) for (const [i, dx] of [-20, 20].entries()) this.board.time.delayedCall(this.fx.ms(i * 80), () => void this.fx.strip('nick', v.home.x + dx, v.home.y - 28, { flip: i === 1 }));
    await this.strew(act.how, s.fx, v, targets, at);
    if (e.skill === 'hell' && e.lv >= 3) for (const dx of [-34, 34]) void this.fx.strip('hellfire', lead.home.x + dx, lead.home.y + 2, { depth: 9050 });
    if (!hits) this.land();
    if (!e.echo) this.later(v, 260, () => this.home(v));
  }

  /** 앞사람이 걸어 둔 것이 터진다. 이름을 띄우고 곧바로 타격으로 넘어간다 */
  private showLink(v: Fighter | undefined, id: LinkId, hooks: PlayHooks): void {
    const l = LINKS[id];
    if (v) {
      this.fx.pop(v, `${l.name}!`, '#9ce8ff', 1, -20);
      void this.fxOn('gather', v, { tint: 0x9ce8ff, flip: false });
    }
    // 여럿에게 한꺼번에 터져도 띠와 소리는 한 번만 낸다
    if (this.linked) return;
    this.linked = true;
    hooks.onBanner(l.name, l.then);
    this.cue('mastery', { rate: 1.2, volume: 0.8 });
  }

  /** 다가가지 않는 기술의 효과를 뿌리고 닿는 때까지 기다린다 */
  private async strew(how: Act['how'], fx: string, v: Fighter, targets: Fighter[], at: number): Promise<void> {
    if (targets.length === 0) return;
    if (how === 'bolt') await this.bolt(v, targets[0]!, fx);
    if (how === 'wide') void this.fxAmid(fx, targets);
    else if (how === 'self') void this.fxOn(fx, v);
    else for (const t of targets) void this.fxOn(fx, t);
    await this.fx.wait(at);
  }

  private async showCombo(e: Extract<BattleEvent, { t: 'combo' }>, hooks: PlayHooks): Promise<void> {
    const pair = this.views2(e.uids);
    const targets = this.views2(e.targets);
    const act = COMBO_ACTS[e.combo];
    this.begin(3, act);
    this.voiced = act.at === 'allies';
    for (const v of pair) {
      this.engage(v);
      v.pose('cast');
      void this.fxOn('gather', v, { tint: auraOf(v), flip: false });
    }
    this.fx.dusk(true, BREATH);
    this.linger = act.at === 'allies' ? 200 : 380;
    this.cue('combo');
    await hooks.onCombo(e);
    const at = this.impact(act.fx);
    if (act.at === 'target' && targets[0]) {
      const [a, b] = pair;
      this.cue(act.sfx, { at: DASH + at });
      if (a) void this.dash(a, targets[0]);
      if (b) await this.dash(b, targets[0], 'behind');
      pair.forEach((v) => v.pose('strike'));
      void this.fxOn(act.fx, targets[0]);
      await this.fx.wait(at);
    } else if (e.combo === 'flamesword' && targets.length > 0) {
      await this.sweep(pair, targets, act.fx, act.sfx, at);
    } else if (act.at === 'none' || e.combo === 'stormcall') {
      pair.forEach((v) => v.pose('strike'));
      // 구름이 먼저 끼고, 벼락과 불꽃은 맞는 사람마다 떨어진다
      if (act.at === 'foes') void this.fxAmid(act.fx, targets);
      await this.fx.wait(act.at === 'foes' ? 200 : 120);
      this.spark = act.at === 'foes' ? { fx: 'thunder', sfx: 'thunder', gap: 60, weight: 2 } : { fx: act.fx, sfx: act.sfx, gap: 100, weight: 1 };
    } else {
      pair.forEach((v) => v.pose('win'));
      this.cue(act.sfx);
      if (targets.length > 0) void this.fxAmid(act.fx, targets);
      await this.fx.wait(at);
    }
    for (const v of pair) this.later(v, 460, () => {
      v.sprite.setFlipX(v.body.flip);
      this.home(v);
    });
  }

  /** 둘이 무리 앞까지 나가 불붙은 칼로 줄마다 휩쓴다 */
  private async sweep(pair: Fighter[], targets: Fighter[], fx: string, sfx: string, at: number): Promise<void> {
    const front = Math.min(...targets.map((t) => t.home.x)) - 38;
    this.cue(sfx, { at: DASH + at });
    await Promise.all(pair.map((v, i) => {
      v.away = true;
      v.drawBar();
      v.pose('ready');
      return this.move(v, Math.max(24, front - i * 16), this.midst(targets).y + (i === 0 ? 10 : -14), DASH, 'Quad.easeIn');
    }));
    pair.forEach((v) => v.pose('strike'));
    const rows = targets.map((t) => t.home.y).sort((a, b) => a - b);
    const split = rows[rows.length - 1]! - rows[0]! > 34 ? (rows[0]! + rows[rows.length - 1]!) / 2 : -1;
    const bands = [targets.filter((t) => t.home.y <= split), targets.filter((t) => t.home.y > split)].filter((b) => b.length > 0);
    bands.forEach((b, i) => this.board.time.delayedCall(this.fx.ms(i * 90), () => void this.fxAmid(fx, b)));
    await this.fx.wait(at);
  }

  private async showAid(kind: keyof typeof AIDS, hooks: PlayHooks): Promise<void> {
    const all = [...this.board.views.values()];
    const boss = all.find((v) => v.boss);
    if (!boss) return;
    const [name, sub] = AIDS[kind];
    hooks.onBanner(name, sub);
    const c = this.body(boss);
    switch (kind) {
      case 'arrows':
        this.begin(1, { shake: [260, 0.008] });
        this.cue('slash2', { rate: 1.3 });
        this.board.cheer(1);
        for (const [i, dx] of [-26, 18].entries()) this.board.time.delayedCall(this.fx.ms(i * 110), () => void this.fx.strip('ironrain', c.x + dx, boss.home.y + 6, { flip: true, tint: 0xffe0a0 }));
        return this.fx.wait(this.impact('ironrain'));
      case 'all':
        this.begin(3, { shake: [900, 0.018], flash: [255, 236, 180] });
        this.brace(null);
        this.linger = 420;
        this.cue('combo');
        this.board.cheer(4);
        await this.fx.wait(BREATH + 260);
        this.cue('meteor', { at: this.impact('burst') });
        for (const [i, dx] of [-34, 0, 34].entries()) this.board.time.delayedCall(this.fx.ms(i * 70), () => void this.fx.strip('burst', c.x + dx, boss.home.y, { scale: 1.4 }));
        void this.fx.strip('combo_storm', c.x, boss.home.y);
        return this.fx.wait(this.impact('burst'));
      case 'rain':
        this.begin(1);
        this.cue('bigroar', { rate: 1.2, volume: 0.7 });
        await this.board.flyby();
        this.cue('wave', { volume: 0.8 });
        for (const dx of [-40, 0, 40]) void this.fx.strip('splash', c.x + dx, boss.home.y + 6);
        return this.fx.wait(260);
      case 'rise':
        this.begin(1);
        this.cue('holy');
        this.board.cheer(3);
        void this.fxAmid('healrain', all.filter((v) => v.side === 'ally'));
        return this.fx.wait(420);
    }
  }

  private async showMobSkill(e: Extract<BattleEvent, { t: 'mobskill' }>, hooks: PlayHooks, hits: boolean): Promise<void> {
    const v = this.board.views.get(e.uid);
    if (!v) return;
    const s = MOB_SKILLS[e.skill];
    const act = MOB_ACTS[e.skill];
    const targets = this.views2(e.targets);
    const lead = targets[0];
    this.begin(act.weight ?? 1, act);
    this.voiced = !hits;
    hooks.onBanner(s.name, '');
    v.tell('');
    v.rest = 'idle';
    this.engage(v);
    this.stay(v, act.how);
    v.pose(act.pose ?? (act.how === 'close' || act.how === 'leap' ? 'ready' : 'cast'));
    if (act.veil === 'up') this.surface(v);
    const heavy = this.weight >= 2;
    const ready = heavy ? BREATH : v.boss ? 240 : 120;
    if (heavy) this.brace(v);
    this.linger = heavy ? (v.boss ? 420 : 240) : 0;
    const at = this.impact(s.fx);
    const { ram = false } = act;
    const travel = act.how === 'close' ? (ram ? RAM : DASH) : act.how === 'leap' ? LEAP : act.how === 'bolt' ? FLIGHT : 0;
    // 들이받은 다음에 씨름과 버티기의 결판이 난다
    if (hits || e.note) this.cue(act.sfx, { at: ready + travel + at });
    if (ram) void this.move(v, v.home.x + (v.side === 'ally' ? -14 : 14), v.home.y, ready);
    await this.fx.wait(ready);
    if (!hits && !e.note) this.cue(act.sfx);
    if (act.first) this.cue(act.first, { rate: 0.7, volume: 0.6 });
    if (act.how === 'close' && lead) {
      await this.dash(v, lead, ram ? 'ram' : 'front');
      v.pose(at > 200 ? 'ready' : 'strike');
      void this.fxOn(s.fx, lead);
      await this.fx.wait(at);
      v.pose('strike');
      if (e.note) await this.showNote(v, lead, e.note);
    } else if (act.how === 'leap' && lead) {
      await this.pounce(v, targets);
      if (targets.length > 1) void this.fxAmid(s.fx, targets);
      else void this.fxOn(s.fx, lead);
      await this.fx.wait(at);
      if (e.note) await this.showNote(v, lead, e.note);
    } else {
      if (act.how !== 'self' && !act.pose) v.pose(v.boss ? 'cast' : 'strike');
      if (act.veil === 'down') this.submerge(v);
      if (act.joins) this.entrance = s.fx;
      else await this.strew(act.how, s.fx, v, act.how === 'self' ? [v] : targets, at);
      // 길동무는 거들자마자 나간다. 제 몸에 뜬 효과가 빈자리에 남지 않게 마저 보여 준다
      if (v.uid === BUDDY && act.how === 'self') await this.fx.wait(Math.min(LINGER, this.length(s.fx) - at));
      if (!hits) this.land();
    }
    this.later(v, 240, () => this.home(v));
  }

  /** 큰 한 방을 받아 냈거나 씨름에서 이기고 졌을 때 */
  private async showNote(v: Fighter, to: Fighter, note: 'win' | 'lose' | 'stuck' | 'held'): Promise<void> {
    if (note === 'lose') {
      this.fx.pop(to, '넘어갔다', '#e87848', 1);
      return this.fx.wait(160);
    }
    this.fx.pop(to, note === 'win' ? '되치기!' : to.status.includes('hide') ? '빈자리다!' : '버텼다!', '#f0d870', 1);
    this.cue('interrupt');
    this.cue('block', { rate: 0.8 });
    v.rest = note === 'win' ? 'fall' : (flairOf(v).broken?.pose ?? 'stun');
    v.pose(v.rest);
    this.fx.shake(300, 0.012);
    void this.fxOn('bash', to);
    await this.fx.freeze(140);
    await this.fx.wait(420);
  }

  private submerge(v: Fighter): void {
    v.hidden = true;
    v.rest = 'idle';
    const { trace = 'mound', wafts } = flairOf(v);
    this.board.tweens.add({ targets: v.sprite, alpha: 0, ...(wafts ? { x: v.home.x - 56, y: v.home.y - 44 } : { y: v.home.y + Math.min(40, Math.round(v.tall / 2)) }), duration: this.fx.ms(320) });
    v.shadow.setVisible(false);
    v.leaveTrace(wafts ? null : trace);
    v.drawBar();
  }

  private surface(v: Fighter): void {
    if (!v.hidden) return;
    v.hidden = false;
    v.leaveTrace(null);
    v.stop?.();
    this.board.tweens.killTweensOf(v.sprite);
    v.sprite.setPosition(v.home.x, v.home.y).setAlpha(v.shade);
    v.shadow.setVisible(v.body.shadow > 0);
    v.drawBar();
    void this.fxOn(flairOf(v).emerge ?? 'broomdust', v);
  }

  /** 사람을 가둔 것과 그 자리. 삼켜졌으면 왕의 입이고, 눌렸으면 왕의 가슴 앞 물속이고, 감겼으면 앞에 선 실뭉치다 */
  private cage(s: Held): { by: Fighter; at: Spot } {
    const all = [...this.board.views.values()];
    if (s !== 'wrapped') {
      const by = all.find((x) => x.boss)!;
      return { by, at: { x: by.sprite.x - by.body.wide[0] * 0.55, y: by.sprite.y - (s === 'gulped' ? by.tall * 0.5 : 0) } };
    }
    const by = all.findLast((x) => x.mob && MOBS[x.mob].trait?.id === 'wrap')!;
    return { by, at: { x: by.home.x, y: by.home.y - by.tall * 0.5 } };
  }

  /** 산 채로 갇힌다 */
  private async showHeld(v: Fighter, s: Held): Promise<void> {
    const { at } = this.cage(s);
    this.engage(v);
    v.stop?.();
    this.board.tweens.killTweensOf(v.sprite);
    v.hidden = true;
    v.shadow.setVisible(false);
    this.cue(GRIPS[s].take);
    await new Promise<void>((ok) => this.board.tweens.add({ targets: v.sprite, x: at.x, y: at.y + v.tall * 0.4, alpha: 0, duration: this.fx.ms(200), ease: 'Quad.easeIn', onComplete: () => ok() }));
    v.busy = false;
  }

  /** 튀어나와 제자리에 떨어진다 */
  private async showFreed(v: Fighter, s: Held): Promise<void> {
    const { by, at } = this.cage(s);
    // 놓친 모습으로 바뀔 때까지 입을 벌리고 있는다
    if (s !== 'wrapped' && !by.down) {
      this.engage(by);
      by.pose('spit');
    }
    this.cue(GRIPS[s].free, { rate: GRIPS[s].rate, volume: 0.7 });
    this.engage(v);
    v.hidden = false;
    v.sprite.setPosition(at.x, at.y + v.tall * 0.4).setAlpha(v.shade);
    v.pose('hurt');
    v.shadow.setVisible(true);
    await this.leap(v, v.home.x, v.home.y, 30, 300);
    v.busy = false;
    v.pose(v.rest);
    v.settle();
  }

  /** 기술에 걸린 흔들림과 번쩍임을 한 번 터뜨린다 */
  private land(share = 1): void {
    const { blow } = this;
    this.blow = null;
    if (blow?.shake) this.fx.shake(blow.shake[0], blow.shake[1] * share);
    if (blow?.flash && share === 1) this.fx.flash(150, blow.flash, 0.5);
  }

  private async showDamage(e: Extract<BattleEvent, { t: 'damage' }>, together: boolean): Promise<void> {
    const v = this.board.views.get(e.uid);
    if (!v) return;
    v.hp = e.hp;
    v.drawBar();
    if (e.kind === 'cost') {
      this.fx.pop(v, `-${e.amount}`, '#c83c2c', 0, 14);
      return this.fx.wait(90);
    }
    const fatal = v.boss && e.hp === 0;
    if (e.kind === 'poison' || e.kind === 'burn') {
      this.fx.pop(v, `${e.amount}`, fatal ? '#fcc038' : e.kind === 'burn' ? '#f0a048' : '#8ca850', fatal ? 2 : 0);
      this.cue('status', { volume: 0.5 });
      if (fatal) await this.fx.freeze(280);
      return this.fx.wait(together ? 40 : 120);
    }
    if (this.spark) {
      const { fx, sfx } = this.spark;
      this.left -= 1;
      this.struck = false;
      const at = this.impact(fx);
      void this.fxOn(fx, v);
      this.cue(sfx, { rate: 0.9 + Math.random() * 0.4, at });
      await this.fx.wait(at);
    }
    const weight = this.spark && this.left > 0 ? this.spark.weight : this.weight;
    const edge = e.edge === 'weak' || e.edge === 'broken' || e.edge === 'rival';
    const force = fatal ? 3 : (Math.min(3, weight + (e.crit ? 1 : 0) + (edge ? 1 : 0)) as Weight);
    const first = !this.struck;
    this.struck = true;
    this.number(v, e, force, together || !first);
    // 여럿이 맞으면 첫 타격에만 멈춘다. 마지막 적을 쓰러뜨리는 한 방은 조금 더 붙든다
    const last = v.side === 'enemy' && e.hp === 0 && [...this.board.views.values()].every((x) => x.side !== 'enemy' || x.down || x.hp <= 0);
    const stop = !first ? 0 : fatal ? 280 : Math.max(weight === 0 ? this.stop : STOP[force], e.crit ? 100 : 0, last ? 160 : 0);
    if (first) {
      if (this.blow?.shake) this.land();
      else if (force >= 2 || e.crit) this.fx.shake(170, force >= 2 ? 0.01 : 0.006);
    }
    this.strikeSound(v, e, force, first);
    // 뒤늦게 아파하는 것은 맞는 순간에 꿈쩍도 하지 않는다
    if (e.edge !== 'late') this.recoil(v, force, e.hp === 0, Math.max(60, this.fx.still(stop)));
    await this.fx.freeze(stop);
    await this.fx.wait(together ? (this.spark?.gap ?? 45) : force >= 2 ? 200 : 150);
  }

  /** 피해 숫자. 무거운 기술일수록 크고, 약점과 무너진 틈은 까닭을 함께 띄운다 */
  private number(v: Fighter, e: Extract<BattleEvent, { t: 'damage' }>, force: Weight, many: boolean): void {
    const size = force === 3 ? (many ? 1 : 2) : force === 2 || e.crit ? 1 : 0;
    const ally = v.side === 'ally';
    const dulled = e.edge !== undefined && DULLED.has(e.edge);
    const color =
      dulled ? '#a8b4c0'
      : e.edge ? '#ff7a3c'
      : e.crit || force === 3 ? '#fcc038'
      : ally ? '#e87848'
      : force === 1 ? '#fff0a0' : '#ffffff';
    // 1만 남았던 사람이 이를 악물고 버티면 깎인 것이 없다
    if (e.amount > 0) this.fx.pop(v, `${e.amount}`, color, size);
    const why = e.edge && EDGES[e.edge];
    // 한꺼번에 여럿이 덜 다칠 때는 까닭을 한 번만 띄운다
    if (why && !(dulled && many)) this.fx.pop(v, why, color, 0, -size * 12);
  }

  private strikeSound(v: Fighter, e: Extract<BattleEvent, { t: 'damage' }>, force: Weight, first: boolean): void {
    if (e.edge === 'guard' || e.edge === 'shell' || e.edge === 'lit') return this.cue('block', { volume: 0.5 });
    if (!first) return this.cue('hurt', { rate: 1.15, volume: 0.4 });
    if (force === 3) {
      this.cue('crit', { rate: 0.7 });
      this.cue('quake', { volume: 0.6 });
    } else if (force === 2) this.cue('crit', { rate: 0.85, volume: 0.8 });
    else if (e.crit || e.edge === 'weak' || e.edge === 'broken' || e.edge === 'rival') this.cue('crit', { rate: 1.1 });
    else this.cue('hurt', v.side === 'ally' ? { rate: 0.9, volume: 0.8 } : { rate: 1.15, volume: 0.45 });
  }

  /** 맞은 쪽이 희게 번쩍이고 뒤로 밀린다. 쓰러질 사람은 제자리로 돌아오지 않는다 */
  private recoil(v: Fighter, force: Weight, dying: boolean, lit: number): void {
    v.light(true);
    this.board.time.delayedCall(lit, () => v.light(false));
    if (v.busy || v.down || v.hidden) return;
    v.busy = true;
    v.pose('hurt');
    v.stop?.();
    const back = (v.stays ? [3, 5, 8, 10] : [6, 10, 16, 22])[force]!;
    const x = v.home.x + (v.side === 'ally' ? -back : back);
    if (this.hurls) void this.leap(v, x, v.home.y, HURL.up, HURL.ms).then(() => this.cue('blunt', { rate: 0.8, volume: 0.5 }));
    else this.board.tweens.add({ targets: v.sprite, x, duration: this.fx.ms(60), ease: 'Quad.easeOut' });
    if (force >= 2) void this.fx.strip('smoke', v.home.x, v.home.y - 8, { depth: v.depth - 0.5, scale: 0.75 });
    if (!dying) this.later(v, (this.hurls ? HURL.ms : 220) + force * 40, () => this.home(v));
  }

  /** 빼앗은 기운이 맞은 쪽에서 때린 쪽으로 날아든다. 많이 빼앗았을 때만 다 날아올 때까지 기다린다 */
  private async siphon(from: Fighter, to: Fighter, much: boolean, tint = 0xffffff): Promise<void> {
    const a = this.body(from);
    const b = this.body(to);
    for (let i = 0; i < (much ? 6 : 2); i++) {
      const drop = this.board.add.sprite(a.x + Phaser.Math.Between(-14, 14), a.y + Phaser.Math.Between(-16, 16), ATLAS.fx.siphon!.sheet, 'siphon:0').setDepth(9150).setTint(tint).play({ key: 'fx:siphon', repeat: -1, startFrame: i % 4 });
      this.board.tweens.add({ targets: drop, x: b.x, y: b.y, delay: this.fx.ms(i * 35), duration: this.fx.ms(260), ease: 'Quad.easeIn', onComplete: () => drop.destroy() });
    }
    if (much) await this.fx.wait(300);
  }

  private async showHeal(v: Fighter, e: Extract<BattleEvent, { t: 'heal' }>, together: boolean): Promise<void> {
    const prey = e.from ? this.board.views.get(e.from) : undefined;
    if (prey) await this.siphon(prey, v, e.amount >= v.maxHp * 0.25);
    v.hp = e.hp;
    v.drawBar();
    // 큰 기술로 빼앗아 온 체력은 크게 띄운다
    this.fx.pop(v, `+${e.amount}`, '#78d080', this.weight === 2 ? 1 : 0);
    v.wash(0x309048);
    this.board.time.delayedCall(this.fx.ms(220), () => v.wash(null));
    if (!this.voiced) this.cue('heal', { rate: 1.1, volume: 0.6 });
    await this.fx.wait(together ? 40 : 110);
  }

  private async showRevive(v: Fighter, hp: number): Promise<void> {
    v.down = false;
    v.hp = hp;
    v.sprite.setAlpha(1);
    // 소생은 기술이 이미 빛기둥을 세웠다
    if (!this.voiced) {
      this.cue('revive');
      void this.fxOn('revive', v);
    }
    await this.fx.wait(260);
    v.pose('idle');
    v.settle();
    this.fx.pop(v, '일어섰다', '#f0d870');
    await this.fx.wait(200);
  }

  private async showStatus(v: Fighter, { status: s, on, n = 1 }: Extract<BattleEvent, { t: 'status' }>, together: boolean): Promise<void> {
    v.setStatus(on ? [...v.status.filter((x) => x !== s), s] : v.status.filter((x) => x !== s));
    if (s === 'hide') {
      this.board.dim(v, on);
      if (on) void this.fxOn('smoke', v);
    }
    if (s === 'under') {
      if (!on) this.surface(v);
      // 저 스스로 숨은 것이 아니라 바람에 날려 간 것이다
      else if (!v.hidden && flairOf(v).wafts) this.submerge(v);
      return;
    }
    if (s === 'aloft') {
      // 폭포나 장대에 오른 것은 그 높이가 그림에 들어 있어 날갯짓하지 않는다
      if (v.flies) v.rest = on ? 'fly' : 'idle';
      else if (on ? this.board.battle.units.find((x) => x.uid === v.uid)?.mem.hung : v.body.hauled) v.haul(on);
      return;
    }
    if (s === 'gulped' || s === 'pinned' || s === 'wrapped') return on ? this.showHeld(v, s) : this.showFreed(v, s);
    if (s === 'sprawled') return on ? this.showSprawl(v) : this.showRise(v);
    const t = statusOf(s);
    if (!on || !t.icon) return;
    if (t.whole && [...this.board.views.values()].some((x) => x !== v && x.status.includes(s))) return;
    // 겹겹이 쌓이는 것은 몇 겹째인지 알린다
    const word = n > 1 ? `${t.name} ${n}겹` : (t.shout ?? t.name);
    const own = STATUS_ACTS[s];
    if (own) void this.fxOn(own.fx, v);
    const lord = own?.drifts === undefined ? undefined : [...this.board.views.values()].find((x) => x.boss);
    if (lord) void this.siphon(lord, v, false, own!.drifts);
    if (s === 'broken') {
      const { broken } = flairOf(v);
      this.fx.pop(v, broken?.word ?? word, '#f0d870', 1, -10);
      if (broken?.fx) void this.fxOn(broken.fx, v);
      if (v.side === 'enemy') {
        v.rest = broken?.pose ?? 'stun';
        v.pose(v.rest);
      }
      if (broken?.eases) {
        this.cue(broken.eases);
        return this.fx.wait(460);
      }
      this.cue('orb_break', { volume: 0.8 });
      this.fx.shake(260, 0.012);
      await this.fx.freeze(120);
      return this.fx.wait(220);
    }
    this.fx.pop(v, word, t.good ? '#98d0b8' : '#b084c8', 0, -10);
    if (!this.voiced) this.cue(own?.sfx ?? (t.good ? 'buff' : 'debuff'), { volume: 0.6 });
    await this.fx.wait(together ? 40 : own ? 320 : 140);
  }

  /** 부적에서 튄 벼락이 떨어진다 */
  private async showSmite(v: Fighter): Promise<void> {
    this.begin(1);
    // 때리고 돌아오는 중이면 제자리에 선 뒤에 떨어진다
    await this.gather([v]);
    void this.fxOn('smite', v);
    this.cue('thunder', { volume: 0.6, rate: 1.3 });
    await this.fx.wait(this.impact('smite'));
  }

  /** 걸려 있던 것이 때가 되어 터진다 */
  private async showDue(v: Fighter, s: StatusId): Promise<void> {
    const due = DUES[s];
    if (!due) return;
    this.begin(1);
    void this.fxOn(due.fx, v);
    this.fx.pop(v, due.word, '#b084c8', 1);
    this.cue(due.sfx);
    await this.fx.wait(this.impact(due.fx) + 200);
  }

  /** 막아 낸다. 수를 읽고 흘려 낼 때는 받아 내는 몸짓이 따로 있다 */
  private async showBlock(v: Fighter | undefined, why: keyof typeof WARDS | null, together: boolean): Promise<void> {
    const read = why === 'read';
    if (v) this.fx.pop(v, why ? WARDS[why] : '막음', '#f0d870');
    this.cue('block', read ? { rate: 1.35 } : why === 'thick' ? { rate: 0.75 } : {});
    this.land(0.5);
    if (v && read) {
      this.engage(v);
      v.pose('parry');
      const { wards } = flairOf(v);
      const c = this.body(v);
      if (wards) void this.fx.strip(wards, c.x - Math.round(v.body.wide[0] * 0.6), c.y);
      this.later(v, 360, () => this.home(v));
    }
    await this.fx.wait(together ? 45 : read ? 220 : 90);
  }

  /** 성질이 제 몫을 한다 */
  private async showQuirk(v: Fighter, id: TraitId): Promise<void> {
    const q = QUIRKS[id];
    if (!q) return;
    if (q.alone) this.begin(1);
    if (q.fx) void this.fxOn(q.fx, v);
    this.fx.pop(v, q.word, q.good ? '#f0d870' : '#b084c8', 1, -10);
    this.cue(q.sfx);
    await this.fx.wait(q.fx ? this.impact(q.fx) : 200);
  }

  /** 몸에 밴 기운이 이번 턴에 듣는다 */
  private async showArt(v: Fighter, id: ArtId): Promise<void> {
    const a = ART_ACTS[id];
    if (!a) return;
    void this.fxOn(a.fx, v);
    this.fx.pop(v, a.word, '#f0d870', 1, -10);
    this.cue(a.sfx);
    await this.fx.wait(this.impact(a.fx));
  }

  /** 만든 장비의 버릇이 들었다. 싸움을 멈추지 않고 이름만 떠오른다 */
  private showHabit(v: Fighter, id: HabitId): void {
    const a = HABIT_ACTS[id];
    if (!a) return;
    this.fx.pop(v, a.word, '#f0d870', 1, -10);
    this.cue(a.sfx, { volume: 0.6 });
  }

  /** 붙어 선 것들이 체력을 고르게 나눈다 */
  private async showEven(shares: Extract<BattleEvent, { t: 'even' }>['shares']): Promise<void> {
    this.cue('heal', { rate: 1.3, volume: 0.5 });
    for (const [i, v] of this.views2(shares.map((s) => s.uid)).entries()) {
      v.hp = shares.find((s) => s.uid === v.uid)!.hp;
      v.drawBar();
      v.wash(0x4878a0);
      this.board.time.delayedCall(this.fx.ms(260), () => v.wash(null));
      if (i === 0) this.fx.pop(v, '고르게!', '#b084c8', 0, -10);
    }
    await this.fx.wait(280);
  }

  /** 왕의 눈금이 바뀐다. 모래판에서는 한 걸음 다가오거나 밀려난다 */
  private async showGauge(v: Fighter, now: number, up: boolean): Promise<void> {
    const { stride = 0, dials } = flairOf(v);
    // 무너지면서 비워진 눈금은 따로 알리지 않는다
    const sign = up ? dials?.up : now === 0 && v.status.includes('broken') ? undefined : dials?.down;
    if (sign) {
      // 말을 띄우며 거둘 마지막 한 방의 숫자를 읽을 틈을 준다
      if (sign.word) await this.fx.wait(280);
      this.cue(sign.sfx, { rate: 1 + (sign.climbs ?? 0) * now, volume: 0.6 });
      if (sign.fx) void this.fxOn(sign.fx, v);
      if (sign.pose) {
        this.engage(v);
        v.pose(sign.pose);
        this.later(v, 480, () => this.home(v));
      }
      if (sign.word) {
        this.fx.sweep(v);
        this.fx.pop(v, sign.word, '#f0d870', 1);
      }
      if (!sign.brisk) await this.fx.wait(200);
    }
    if (v.near === now * stride) return;
    v.near = now * stride;
    v.home = this.board.slot(v);
    this.engage(v);
    this.cue('stone', { volume: 0.7 });
    void this.fx.strip('smoke', v.home.x, v.home.y - 8, { depth: v.depth - 0.5, scale: 0.75 });
    await this.move(v, v.home.x, v.home.y, 260);
    v.busy = false;
    v.settle();
  }

  /** 노래하는 왕의 고수가 박자를 친다 */
  private async showBeat(v: Fighter, nth: number): Promise<void> {
    const { rule } = MOBS[v.mob!];
    if (rule?.kind !== 'song') return;
    const { word, sfx } = rule.beats[nth]!;
    const { drums } = flairOf(v);
    this.cue(sfx);
    this.fx.pop(v, `${word}!`, '#f0d870', 1);
    if (drums) void this.fxOn(drums, v);
    await this.fx.wait(240);
  }

  /** 앞의 것이 멈추자 걸려 넘어진다 */
  private async showTrip(v: Fighter, together: boolean): Promise<void> {
    v.tell('');
    this.engage(v);
    v.pose('hurt');
    this.cue('blunt', { rate: 1.3, volume: 0.6 });
    void this.leap(v, v.home.x - 6, v.home.y, 14, 200);
    this.later(v, 460, () => this.home(v));
    await this.fx.wait(together ? 90 : 260);
  }

  /** 옆으로 나동그라진다 */
  private async showSprawl(v: Fighter): Promise<void> {
    this.engage(v);
    v.stop?.();
    this.board.tweens.killTweensOf(v.sprite);
    v.lay(true);
    this.fx.pop(v, '뻗었다!', '#f0d870', 1);
    this.cue('quake', { volume: 0.5, rate: 1.3 });
    // 누운 그림은 옆구리를 짚으므로, 서 있던 자리에서 이어지게 세워서 시작한다
    v.sprite.setAngle(0).setPosition(v.home.x + v.body.wide[1], v.home.y - v.body.tall / 2);
    await new Promise<void>((ok) => this.board.tweens.add({ targets: v.sprite, x: v.home.x, y: v.home.y, angle: 90, duration: this.fx.ms(360), ease: 'Bounce.easeOut', onComplete: () => ok() }));
    v.busy = false;
    v.settle();
  }

  /** 벌떡 일어난다 */
  private async showRise(v: Fighter): Promise<void> {
    this.engage(v);
    v.lay(false);
    v.pose('ready');
    this.cue('interrupt', { volume: 0.6 });
    await this.leap(v, v.home.x, v.home.y, 20, 240);
    v.busy = false;
    v.pose(v.rest);
    v.settle();
  }

  /** 모으던 기운이 깨져 흩어진다 */
  private async showInterrupt(v: Fighter): Promise<void> {
    v.tell('');
    v.rest = 'stun';
    v.pose('stun');
    void this.fxOn('shatter', v, { scale: v.boss ? 1.5 : 1 });
    this.fx.pop(v, '끊었다!', '#f0d870', 1, -8);
    this.cue('orb_break', { rate: 1.2, volume: 0.8 });
    this.cue('interrupt');
    this.fx.shake(260, 0.012);
    await this.fx.freeze(140);
    await this.fx.wait(360);
  }

  private async showRow(v: Fighter, row: 0 | 1, lane: number): Promise<void> {
    v.row = row;
    v.lane = lane;
    for (const x of this.board.views.values()) if (x.side === v.side) x.home = this.board.slot(x);
    this.engage(v);
    // 적은 끌려 나오지 않고 제 날개로 줄을 옮긴다
    if (v.side === 'enemy') {
      this.cue('wind', { rate: 1.3, volume: 0.5 });
      await this.leap(v, v.home.x, v.home.y, 24, 300);
    } else await this.move(v, v.home.x, v.home.y, 220);
    v.busy = false;
    for (const x of this.board.views.values()) if (x.side === v.side && !x.busy && !x.down) x.settle();
  }

  private async showItem(v: Fighter, e: Extract<BattleEvent, { t: 'item' }>): Promise<void> {
    this.begin(0);
    this.voiced = true;
    v.pose('cast');
    this.engage(v);
    const to = this.board.views.get(e.target);
    const d = ITEMS[e.item];
    this.cue(d.sfx);
    if (to) void this.fxOn(d.raise ? 'revive' : d.washes ? 'purify' : d.mp ? 'mpup' : 'heal', to);
    await this.fx.wait(320);
    this.home(v);
  }

  /** 떡이 포물선을 그리며 날아간다. 마음을 열었으면 하트가 뜬다 */
  private async showFeed(v: Fighter, e: Extract<BattleEvent, { t: 'feed' }>): Promise<void> {
    this.begin(0);
    this.voiced = true;
    this.engage(v);
    v.pose('cast');
    const to = this.board.views.get(e.target);
    if (to) {
      const from = this.body(v);
      const at = this.body(to);
      const { icon } = ITEMS[FEED.item];
      const cake = this.board.add.image(from.x, from.y, sheetOfIcon(icon), icon).setDepth(8500);
      this.cue('wind', { rate: 1.5, volume: 0.4 });
      await new Promise<void>((ok) => {
        const half = this.fx.ms(TOSS.ms / 2);
        const top = Math.max(this.fx.roof(at.x) + cake.height / 2, Math.min(from.y, at.y) - TOSS.up);
        const fall = (): void => void this.board.tweens.add({ targets: cake, y: at.y, duration: half, ease: 'Quad.easeIn', onComplete: () => ok() });
        this.board.tweens.add({ targets: cake, x: at.x, duration: half * 2, ease: 'Linear' });
        this.board.tweens.add({ targets: cake, y: top, duration: half, ease: 'Quad.easeOut', onComplete: fall });
      });
      cake.destroy();
      this.cue('eat');
      if (e.joins) {
        this.tame.add(to.uid);
        this.cue('heal', { at: 160 });
        void this.fxOn('heart', to);
      } else this.fx.pop(to, '냠냠', '#f0d870');
      await this.fx.wait(e.joins ? 520 : 240);
    }
    this.home(v);
  }

  /** 길동무가 왼쪽 밖에서 뛰어든다 */
  private async showBuddy(u: Unit): Promise<void> {
    const v = this.board.visit(u);
    for (const o of [v.sprite, v.shadow]) o.setX(-OFFSTAGE);
    this.engage(v);
    v.pose('ready');
    this.cue('rush', { rate: 1.5, volume: 0.5 });
    await this.move(v, v.home.x, v.home.y, 280, 'Quad.easeOut');
  }

  /** 거든 길동무와, 떡을 받아먹고 따라나선 것은 우리가 온 쪽으로 나간다 */
  private async showFollow(v: Fighter): Promise<void> {
    this.engage(v);
    v.sprite.setFlipX(false);
    v.pose('ready');
    v.away = true;
    v.drawBar();
    await this.move(v, -OFFSTAGE, v.home.y, v.side === 'ally' ? 260 : 620, 'Quad.easeIn');
  }

  private async showLeave(v: Fighter): Promise<void> {
    if (v.side === 'ally') {
      await this.showFollow(v);
      this.board.dismiss(v);
      return;
    }
    if (this.tame.delete(v.uid)) {
      v.down = true;
      v.tell('');
      v.setStatus([]);
      await this.showFollow(v);
      v.sprite.setVisible(false);
      v.shadow.setVisible(false);
      return;
    }
    v.down = true;
    v.tell('');
    v.sprite.setFlipX(!v.body.flip);
    v.pose('ready');
    v.drawBar();
    this.cue('flee');
    await this.move(v, this.board.scale.width + 50, v.home.y, 320, 'Linear');
    // 화면 크기가 바뀌면 모두 제자리로 옮기므로 달아난 적은 아예 숨긴다
    v.sprite.setVisible(false);
    v.shadow.setVisible(false);
  }

  /** 싸움에서 물러나게 한다 */
  private retire(v: Fighter): void {
    v.down = true;
    v.tell('');
    v.setStatus([]);
    v.drawBar();
    v.stop?.();
    // 맞고 물러나던 중에 쓰러져도 화면 크기가 바뀌면 제자리로 옮긴다
    v.busy = false;
    this.board.tweens.killTweensOf(v.sprite);
  }

  /** 할 일을 마치고 그 자리에서 스러진다 */
  private async showFade(v: Fighter, together: boolean): Promise<void> {
    this.retire(v);
    v.shadow.setVisible(false);
    this.board.tweens.add({ targets: v.sprite, alpha: 0, duration: this.fx.ms(260) });
    await this.fx.wait(together ? 40 : 200);
  }

  private async showDown(v: Fighter, together: boolean): Promise<void> {
    this.retire(v);
    if (v.side === 'ally') return this.showFall(v, together);
    v.shadow.setVisible(false);
    if (v.boss) return this.showBossDown(v);
    v.pose('hurt');
    const { shards } = flairOf(v);
    if (shards !== undefined) {
      this.cue('orb_break');
      void this.fxOn('shatter', v, { tint: shards });
      this.fx.shake(360, 0.012);
      v.sprite.setAlpha(0);
      return this.fx.wait(260);
    }
    void this.scatter(v);
    await this.fx.wait(together ? 90 : 260);
  }

  /** 뒤로 튕겨 나가며 흩어진다 */
  private async scatter(v: Fighter): Promise<void> {
    // 지워지는 것들은 네모난 조각으로 흩어진다
    const broken = v.mob !== undefined && MOBS[v.mob].erased === true;
    // 몸을 던지고 지는 것은 제자리가 아니라 남의 앞에서 쓰러진다
    const { y } = v.sprite;
    const x = v.sprite.x + (broken ? 8 : 26);
    this.board.tweens.add({ targets: v.sprite, x, duration: this.fx.ms(180), ease: 'Quad.easeOut' });
    if (!broken) this.board.tweens.add({ targets: v.sprite, y: y - 8, duration: this.fx.ms(90), yoyo: true, ease: 'Sine.easeOut' });
    await this.fx.wait(broken ? 60 : 170);
    this.cue('ko');
    const name = broken ? 'delete' : 'poof';
    void this.fx.strip(name, x, y - Math.round(Math.min(v.tall, 110) * 0.5));
    // 조각이 몸을 다 덮은 뒤에 감춘다
    if (broken) this.board.time.delayedCall(this.fx.ms(250), () => v.sprite.setAlpha(0));
    else this.board.tweens.add({ targets: v.sprite, alpha: 0, duration: this.fx.ms(120) });
  }

  /** 쓰러지면서 터진다. 이어서 쓰러뜨린 쪽이 다친다 */
  private async showBurst(v: Fighter): Promise<void> {
    this.begin(1);
    this.fx.pop(v, '펑!', '#f0a048', 1);
    this.cue('smoke');
    this.cue('quake', { volume: 0.6 });
    this.fx.shake(260, 0.01);
    for (const name of flairOf(v).pops ?? SPORES) void this.fxOn(name, v, { scale: 1.5 });
    await this.fx.wait(160);
  }

  /** 우리 편이 무릎을 꿇는다 */
  private async showFall(v: Fighter, together: boolean): Promise<void> {
    this.board.dim(v, false);
    v.sprite.setPosition(v.home.x, v.home.y);
    v.pose('hurt');
    await this.leap(v, v.home.x, v.home.y, 8, together ? 100 : 150);
    v.pose('down');
    this.cue('ko_ally');
    this.fx.shake(220, 0.01);
    this.fx.flash(200, [160, 30, 20], 0.45);
    await this.fx.wait(together ? 40 : 300);
  }

  /** 주인의 마지막. 버티고 서서 떨다가 한꺼번에 터진다 */
  private async showBossDown(v: Fighter): Promise<void> {
    // 앞서 재촉한 것이 주인의 마지막까지 줄이지 않게 한다. 보다가 누르면 다시 빨라진다
    this.fx.rush = false;
    v.pose('hurt');
    this.fx.dusk(true, 300);
    const c = this.body(v);
    const { spark = 'combo_spark', burst, last } = flairOf(v);
    this.board.tweens.add({ targets: v.sprite, x: v.home.x + 2, duration: 30, yoyo: true, repeat: Math.round(this.fx.ms(900) / 60) });
    for (let i = 0; i < 6; i++) this.board.time.delayedCall(this.fx.ms(150 * i), () => {
      void this.fx.strip(spark, c.x + Phaser.Math.Between(-34, 34), v.home.y - Phaser.Math.Between(6, Math.min(v.tall, 84)), { scale: 0.75 });
      this.cue('blunt', { rate: 0.8 + i * 0.07, volume: 0.7 });
    });
    this.cue('meteor', { volume: 0.7, at: 980 });
    await this.fx.wait(900);
    this.fx.flash(220, [255, 244, 214], 0.8);
    this.fx.shake(560, 0.016);
    this.cue('ko', { rate: 0.7 });
    this.cue('quake');
    void this.fx.strip('burst', v.home.x, this.level('burst', v.home.y)!, { tint: burst });
    if (last) this.board.time.delayedCall(this.fx.ms(230), () => void this.fxOn(last, v));
    // 빛이 몸을 다 덮었을 때 지운다
    this.board.time.delayedCall(this.fx.ms(170), () => v.sprite.setAlpha(0));
    await this.fx.wait(1100);
    this.fx.dusk(false, 300);
    await this.fx.wait(300);
  }

  private async showCharge(v: Fighter, skill: MobSkillId, hooks: PlayHooks): Promise<void> {
    this.engage(v);
    // 방금 맞고 밀려나 있었으면 제자리로 돌아오면서 기를 모은다
    void this.move(v, v.home.x, v.home.y, 130);
    v.rest = MOB_ACTS[skill].brew ?? 'cast';
    v.pose(v.rest);
    const c = this.body(v);
    const { spark, growl = 'charge' } = flairOf(v);
    if (spark) for (const [dx, dy] of [[-26, -10], [20, -26], [0, 12]] as const) void this.fx.strip(spark, c.x + dx, c.y + dy);
    void this.fx.strip('alert', c.x, v.home.y - Math.min(v.tall, 96) - 12);
    void this.fxOn('gather', v, { tint: auraOf(v), scale: v.boss ? 1.5 : 1, flip: false });
    hooks.onBanner(MOB_SKILLS[skill].name, '다음 턴!');
    this.cue(growl);
    this.fx.shake(400, 0.006);
    await this.fx.wait(v.boss ? 640 : 420);
    v.busy = false;
  }

  private async showLook(v: Fighter, look: Unit['look']): Promise<void> {
    void this.fxOn('poof', v);
    this.cue('smoke');
    await this.fx.wait(160);
    const u = this.board.battle.units.find((x) => x.uid === v.uid)!;
    v.look = look;
    v.wear(this.board.bodyOf({ ...u, look, form: v.form }));
    v.home = this.board.slot(v);
    v.settle();
    await this.fx.wait(260);
  }

  /** 모습이 바뀐다. 무엇이 바뀌는지에 따라 크게도 작게도 보여 준다 */
  private async showForm(v: Fighter, form: number, hooks: PlayHooks): Promise<void> {
    const u = this.board.battle.units.find((x) => x.uid === v.uid)!;
    // 줄에 매달렸는지는 싸움의 끝이 아니라 지금 보이는 대로다
    const mem = { ...u.mem, hung: v.body.hauled ? 1 : 0 };
    const next = this.board.bodyOf({ ...u, look: null, form, mem });
    const { fx, sfx, rate, shake, flash, night, reveal, wait } = changeOf(v, form, v.form);
    v.form = form;
    if (night !== undefined) this.fx.night(night);
    if (sfx) this.cue(sfx, { rate });
    if (reveal) return this.reveal(v, next, reveal, wait, hooks);
    const rise = next.lift - v.body.lift;
    v.wear(next);
    if (rise !== 0) this.swing(v, rise);
    // 숨은 동안에는 가라앉던 움직임을 끊지 않는다
    else if (!v.hidden) this.home(v);
    if (fx) void this.fxOn(fx, v);
    if (shake) this.fx.shake(...shake);
    if (flash) this.fx.flash(260, flash);
    await this.fx.wait(wait);
  }

  /** 막대에서 떨어지거나 다시 오른다. 있던 높이에서 이어서 움직인다 */
  private swing(v: Fighter, rise: number): void {
    this.engage(v);
    v.stop?.();
    this.board.tweens.killTweensOf(v.sprite);
    v.pose(rise > 0 ? 'ready' : 'hurt');
    v.sprite.setPosition(v.home.x, v.home.y + rise);
    v.shadow.setPosition(v.home.x, v.home.y);
    if (rise < 0) this.board.time.delayedCall(this.fx.ms(90), () => void this.fx.strip('smoke', v.home.x, v.home.y - 8, { depth: v.depth - 0.5, scale: 0.75 }));
    const { act } = v;
    const tween = this.board.tweens.add({
      targets: v.sprite, y: v.home.y, duration: this.fx.ms(rise > 0 ? 200 : 280), ease: rise > 0 ? 'Quad.easeOut' : 'Bounce.easeOut',
      onComplete: () => {
        v.stop?.();
        if (v.act !== act || v.down) return;
        v.busy = false;
        v.pose(v.rest);
        v.settle();
      },
    });
    // 내려서자마자 때리러 나서면 여기서 끊는다. 남겨 두면 때리는 자리의 높이가 제자리로 되돌아간다
    v.stop = () => {
      v.stop = null;
      tween.stop();
    };
  }

  /** 둔갑이 풀려 본모습을 드러낸다. 옛 모습과 새 모습이 번갈아 비친다 */
  private async reveal(v: Fighter, next: Body, text: string, wait: number, hooks: PlayHooks): Promise<void> {
    hooks.onBanner(text, '');
    this.engage(v);
    this.fx.shake(700, 0.01);
    const old = v.body;
    for (let i = 0; i < 5; i++) {
      v.wear(i % 2 ? old : next);
      v.pose('cast');
      await this.fx.wait(90);
    }
    v.wear(next);
    this.fx.flash(380, [200, 248, 240]);
    void this.fxOn('poof', v);
    v.pose('strike');
    await this.fx.wait(wait);
    this.home(v);
  }

  /** 다른 것이 된다. 알이나 애벌레는 연기 속에서 깨어나고, 왕은 옛 모습과 새 모습이 번갈아 비치며 둔갑한다 */
  private async showBecome(v: Fighter, u: Unit, hooks: PlayHooks): Promise<void> {
    if (v.boss) {
      this.cue('bigroar');
      await this.reveal(v, this.board.bodyOf(u), '둔갑!', 620, hooks);
      v.turnInto(u, this.board.bodyOf(u));
      this.board.rehome(v);
      return;
    }
    this.engage(v);
    v.stop?.();
    void this.fxOn('poof', v);
    this.cue('smoke', { rate: 1.2 });
    await this.fx.wait(140);
    v.turnInto(u, this.board.bodyOf(u));
    v.busy = false;
    v.settle();
    await this.fx.wait(240);
  }

  /** 껍데기가 한 겹 벗겨지거나 새로 선다 */
  private showShell(v: Fighter, left: number, wrap?: Wrap): void {
    const was = v.shell;
    v.shell = left;
    v.drawBar();
    if (left === 0 && was > 0) void this.fxOn('shatter', v, { tint: SHARDS[wrap ?? 'own'] });
    // 왕의 껍데기는 모습이 바뀌는 연출이, 실은 감싸는 기술의 그림이 보여 준다
    else if (left > was && wrap !== 'silk' && (!v.boss || wrap)) {
      void this.fxOn('vajra', v);
      if (wrap === 'scrap') this.cue('equip');
    }
  }
}

/** 다음 동작이 시작되기 전까지 맞는 횟수 */
function countHits(list: readonly BattleEvent[], from: number): number {
  let n = 0;
  for (let i = from; i < list.length && (partOf(list[i]!) !== null || list[i]!.t === 'log'); i++) if (isHit(list[i])) n += 1;
  return n;
}
