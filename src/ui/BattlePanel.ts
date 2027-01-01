import { followOrders, loyalty, type Orders } from '../core/ai';
import { leads, without } from '../core/ai/foresee';
import { look, type View } from '../core/ai/view';
import { FULL, REST_GAIN, SWING_GAIN, aimable, around, bearer, blockedBy, borrowed, bossUnit, bullied, called, callersOf, canAct, delves, distracted, dodges, dozes, feedable, forecast, hangs, has, itemTargets, living, masteryLv, mpSpend, nested, oddsOf, poised, portions, proof, reachable, ready, readyLinks, seated, skillTargets, skims, stockOf, tainted, traitOf, undrained, unitOf, wastesHide } from '../core/battle';
import { FEED } from '../data/buddies';
import { slotsOf } from '../core/party';
import { ARTS, CLASSES, SLOTS } from '../data/classes';
import { ITEMS, ITEM_IDS } from '../data/items';
import { LINKS_FROM, type LinkDef } from '../data/links';
import { COMBOS, ELEMS, comboOf, MASTERY_NAMES, SKILLS, STANCE_IDS, STANCES } from '../data/skills';
import { STATUSES, statusOf } from '../data/status';
import type { Battle, ComboId, Command, ItemId, MobId, Order, SkillId, StanceId, Unit } from '../core/types';
import { advice, belated, bolt, boon, breaks, carried, chain, choosing, chorus, COWED, dueFoe, feedsOn, foreseen, hushed, lures, outcome, packed, pickedOff, poseRole, poseSays, primed, readNature, readStance, rebuff, revival, rolesOf, SKIMMED, spurned, startles, stunSays, thwarted, toppled, urge, wishes } from './advice';
import { button, el, icon, keycap, keyOf, type Child } from './dom';
import type { LogView } from './LogView';
import type { Momentum } from './Momentum';
import type { PartyBar } from './PartyBar';
import { josa, percent, subject, tidy } from './words';

/** 전투 화면에서 대상을 가리키는 일. 화면 쪽이 구현한다 */
export interface Pointer {
  /** refuse는 고를 수 없는 적을 눌렀을 때 적 위에 띄울 짧은 까닭을 돌려준다. hover는 마우스를 올린 대상이다. wide면 모두를 함께 가리킨다 */
  pick(uids: string[], on: { done(uid: string): void; refuse(uid: string): string | null; hover(uid: string): void }, wide: boolean): void;
  cancelPick(): void;
  aimAt(uid: string): void;
  mark(uid: string | null): void;
}

/** leave는 이번 턴의 남은 사람을 스스로 하게 두는 것 */
export type Answer = { kind: 'order'; order: Order } | { kind: 'undo' } | { kind: 'leave' } | { kind: 'auto' };

export interface Switches {
  /** 동료에게도 직접 명령한다 */
  command: boolean;
  auto: boolean;
  fast: boolean;
}

type Action =
  | { kind: 'attack' }
  | { kind: 'skill'; skill: SkillId }
  | { kind: 'combo'; combo: ComboId; mate: string }
  | { kind: 'item'; item: ItemId }
  | { kind: 'rest' }
  | { kind: 'flee' };

type Doing<K extends Action['kind']> = Extract<Action, { kind: K }>;

interface Turn {
  b: Battle;
  u: Unit;
  /** 앞서 고른 사람들의 명령 */
  given: Orders;
  /** 앞서 고른 명령이 벌어진 뒤로 그려 본 싸움. 귀띔은 이것으로 셈한다. 무엇을 고를 수 있는지는 지금의 싸움으로 가리되, 앞사람이 이미 하기로 한 것은 이것으로 뺀다 */
  soon: View;
  /** 누구보다 먼저 나가는 기술을 쓸 때의 마력 */
  early: number;
  /** 그때 터뜨릴 수 있는 연계 */
  links: ReturnType<typeof readyLinks>;
  undo: boolean;
  /** 이미 사귄 것들 */
  buddies: readonly MobId[];
  /** 합격기를 고를 수 있는지. 한 턴에 하나만 쓴다 */
  combo: boolean;
  answer: (a: Answer) => void;
  /** 내 명령마다, 동료가 스스로 할 일까지 더한 명령들 */
  crews: Map<string, Orders>;
}

const idOf = (a: Action): string => (a.kind === 'skill' ? a.skill : a.kind === 'item' ? a.item : a.kind === 'combo' ? a.combo : a.kind);
const same = (a: Action, c: Action): boolean => a.kind === c.kind && idOf(a) === idOf(c);
/** 쓰러진 사람이 눈앞에 있어도 일으킬 수 없는 까닭 */
const RAISED = '앞사람이 일으킨다';
/** 이름 아래에 풀어 쓴 글 */
const explain = (text: string): HTMLElement => el('p', 'info-desc', tidy(text));

/**
 * 전투 명령판. 한 번 누르면 고르고, 한 번 더 누르거나 대상을 누르면 실행한다.
 * 기본 명령은 처음부터 골라져 있어서 적을 누르기만 하면 때린다.
 */
/** 체력이 이보다 적은 사람이 있으면 떡은 그 사람부터다 */
const FAINT = 0.5;

export class BattlePanel {
  readonly root: HTMLElement;
  /** 언제나 고를 수 있는 명령. 세로 화면에서는 싸움터의 바닥 위에 뜬다 */
  readonly tools: HTMLElement;
  /** 켜고 끄는 것. 싸움터의 위쪽에 놓는다 */
  readonly modes: HTMLElement;
  private readonly info = el('div', { class: 'info', attrs: { 'aria-live': 'polite' } });
  private readonly stances = el('div', { class: 'stances', attrs: { role: 'group', 'aria-label': '자세' } });
  private readonly actions = el('div', { class: 'actions', attrs: { role: 'group', 'aria-label': '명령' } });
  private readonly record = el('div', 'record');
  private readonly keys: Record<'leave' | 'bag' | 'rest' | 'flee' | 'info' | keyof Switches, HTMLButtonElement>;
  /** 도망 단추의 그림과 글. 동료 차례에는 무르기가 된다 */
  private readonly away = el('span', 'away');
  private readonly lastStance = new Map<string, StanceId>();
  private readonly lastTarget = new Map<string, string>();
  /** 지난번에 물었을 때 주인이나 왕이 무너져 있었는지 */
  private toppled = false;
  private turn: Turn | null = null;
  private action: Action = { kind: 'attack' };
  private stance: StanceId = 'normal';
  private targets: string[] = [];
  private aimed: string | null = null;
  /** 스스로 고르기 전. 이때는 고른 명령의 설명 대신 지금 알아야 할 것을 보여 준다 */
  private opening = true;
  /** 떡을 건네려고 한 번 누른 적. 한 번 더 누르면 건넨다 */
  private offered: string | null = null;
  /** 명령 칸에 펼친 것 */
  private page: 'skills' | 'bag' | 'combo' = 'skills';
  /** 처음 전투에서만 보여 주는 도움말. seen은 실제로 보였을 때 부른다 */
  private hint: { text: string; seen: () => void } | null = null;
  /** 다음에 물을 때 맨 먼저 알릴 것 */
  private notice: [name: string, text: string] | null = null;
  /** 연습장에서 겨루는 중. 언제든 그만둔다 */
  private yard = false;

  constructor(
    private readonly log: LogView,
    private readonly party: PartyBar,
    private readonly momentum: Momentum,
    private readonly pointer: Pointer,
    private readonly switches: Switches,
    private readonly onSwitch: () => void,
    onInfo: () => void,
  ) {
    const tool = (key: string, face: Child[], go: () => void): HTMLButtonElement => button([keycap(key), ...face], go, 'tile');
    this.keys = {
      leave: tool('G', [icon('cmd_leave'), '맡기기'], () => this.finish({ kind: 'leave' })),
      bag: tool('B', [icon('cmd_item'), '가방'], () => this.flipPage('bag')),
      rest: tool('Z', [icon('cmd_rest'), '쉬기'], () => this.choose({ kind: 'rest' })),
      flee: tool('X', [this.away], () => (this.turn?.undo ? this.finish({ kind: 'undo' }) : this.choose({ kind: 'flee' }))),
      command: tool('V', [icon('cmd_lead'), '지휘'], () => this.flip('command')),
      auto: tool('A', [icon('cmd_auto'), '자동'], () => this.flip('auto')),
      fast: tool('F', [icon('cmd_fast'), '배속'], () => this.flip('fast')),
      info: tool('H', [icon('mn_guide'), '정보'], onInfo),
    };
    const { leave, bag, rest, flee, command, auto, fast, info } = this.keys;
    info.dataset.sound = 'none';
    this.tools = el('div', { class: 'tools', attrs: { role: 'group', 'aria-label': '다른 명령' } }, leave, bag, rest, flee);
    this.modes = el('div', { class: 'modes', attrs: { role: 'group', 'aria-label': '싸우는 방식' } }, command, auto, fast, info);
    this.root = el('div', 'fight', this.info, this.stances, this.actions, this.record, this.tools);
    this.watch();
  }

  // ───────── 밖에서 부르는 것 ─────────

  /** 한 사람의 명령을 받는다 */
  ask(b: Battle, u: Unit, given: Orders, can: { undo: boolean; combo: boolean; buddies: readonly MobId[] }): Promise<Answer> {
    return new Promise((answer) => {
      this.page = 'skills';
      const down = toppled(b);
      for (const [uid, pose] of this.lastStance) this.lastStance.set(uid, carried(pose, this.toppled, down));
      this.toppled = down;
      // 겁먹은 사람은 보통 자세밖에 잡지 못한다
      this.stance = poised(u) ? (this.lastStance.get(u.uid) ?? 'normal') : 'normal';
      this.turn = { b, u, given, ...foreseen(b, u, given, this.stance), ...can, answer, crews: new Map() };
      this.root.dataset.state = 'ask';
      // 칸이 하나 더 있는 사람과 없는 사람의 차례를 오가도 판의 폭이 흔들리지 않게 한다
      this.root.classList.toggle('broad', b.units.some((x) => x.side === 'ally' && x.slots.length > SLOTS));
      this.pointer.mark(u.uid);
      this.party.turn(u.uid);
      this.choose(this.usual(), true);
      if (this.notice) this.tell(...this.notice);
      this.notice = null;
    });
  }

  /** 아무것도 고르지 않았을 때의 명령. 때릴 수 있는 적이 없으면 쉰다 */
  private usual(): Action {
    const { b, u, given, soon, links, undo } = this.turn!;
    // 이름이 불렸거나 술래가 돌아볼 때는 가만히 있어야 한다. 자세만 바꾸고 그대로 실행해도 나선 것이 되지 않게 한다
    if (called(b, u) || packed(soon.turn, u, given)) return { kind: 'rest' };
    // 도사는 위험하거나 쓰러진 동료부터 살리고, 주술사는 몸으로 때려서는 이길 수 없으므로 술법을 먼저 권한다
    const best = urge(soon.b, u, given, soon.turn);
    if (best && (SKILLS[best].mend || SKILLS[best].raise)) return { kind: 'skill', skill: best };
    if (this.lured(u) || spurned(soon.b, u, soon.turn)) return { kind: 'rest' };
    // 동료 차례에는 권하는 기술을 골라 두어 그대로 넘겨도 되게 한다. 모두 거는 필살기는 직접 고르게 둔다
    const tip = undo ? [best, ...links.map((l) => l.skill)].find((id) => id && !SKILLS[id].finisher && this.blocked({ kind: 'skill', skill: id }) === null) : null;
    if (tip) return { kind: 'skill', skill: tip };
    const first = u.cls === 'mage' ? bolt(b, u) : null;
    return first && this.blocked({ kind: 'skill', skill: first }) === null ? { kind: 'skill', skill: first } : this.plain();
  }

  /** 나서서 치면 대답한 것이 되어 홀리는 사람인지 */
  private lured(x: Unit): boolean {
    const { turn } = this.turn!.soon;
    return callersOf(turn, unitOf(turn, x.uid)).length > 0 && !proof(x, 'charm');
  }

  private plain(): Action {
    const { b, u } = this.turn!;
    return { kind: aimable(b, u, 'near').length > 0 ? 'attack' : 'rest' };
  }

  /** 명령을 받지 않는 동안 기록을 보여 준다 */
  watch(): void {
    this.turn = null;
    this.root.dataset.state = 'watch';
    this.record.append(this.log.root);
    this.log.settle();
    this.party.turn(null);
    this.party.choose([], null);
    this.party.roles({});
    this.momentum.offer(false);
    this.drawTools();
  }

  teach(text: string, seen: () => void): void {
    this.hint = { text, seen };
  }

  /** 다음 명령을 물을 때 한 번 알린다 */
  announce(name: string, text: string): void {
    this.notice = [name, text];
  }

  /** 새 전투에서는 지난 자세를 잊는다. 주인 앞에서 맹공으로 시작하는 일을 막는다 */
  reset(yard = false): void {
    this.yard = yard;
    this.lastStance.clear();
    this.lastTarget.clear();
    this.toppled = false;
  }

  /** 파티 상태 칸을 누른 경우. 대상이 될 수 있으면 바로 실행한다 */
  tapMate(uid: string): void {
    if (!this.turn) return;
    if (this.targets.includes(uid)) return this.settle(uid);
    const u = unitOf(this.turn.b, uid);
    if (u.hp <= 0) this.tell(u.name, revival(this.turn.b) ?? '싸움이 끝나면 털고 일어난다', '쓰러짐');
  }

  /** 합격기를 고른다. 이미 골라 두었으면 그대로 나선다 */
  callCombo(): void {
    if (this.turn && this.page === 'combo' && this.aimed) this.commit(this.aimed);
    else this.flipPage('combo');
  }

  key(e: KeyboardEvent): boolean {
    const k = keyOf(e);
    if (k === 'a') this.flip('auto');
    else if (k === 'f') this.flip('fast');
    else if (k === 'v') this.flip('command');
    else if (k === 'h') this.keys.info.click();
    else if (!this.turn) return false;
    else if (k === 'escape' || k === 'backspace') return this.stepBack();
    else if (k === 'z') this.choose({ kind: 'rest' });
    else if (k === 'g' && !this.keys.leave.hidden) this.finish({ kind: 'leave' });
    else if (k === 'x') this.keys.flee.click();
    else if (k >= '1' && k <= '9') this.actions.querySelectorAll('button')[Number(k) - 1]?.click();
    else if ('qwert'.includes(k) && k.length === 1) this.setStance(STANCE_IDS['qwert'.indexOf(k)]!);
    else if (k === 'arrowleft' || k === 'arrowup') this.shift(-1);
    else if (k === 'arrowright' || k === 'arrowdown') this.shift(1);
    else if (k === 'b') this.flipPage('bag');
    else if (k === 'c') this.callCombo();
    else if ((k === 'enter' || k === ' ') && !(document.activeElement instanceof HTMLButtonElement)) this.confirm();
    else return false;
    return true;
  }

  /** 펼친 칸을 접거나 앞사람에게 돌아간다. 돌아갈 데가 없으면 false */
  stepBack(): boolean {
    if (this.page !== 'skills') this.flipPage(this.page);
    else if (this.turn?.undo) this.finish({ kind: 'undo' });
    else return false;
    return true;
  }

  /** 명령을 기다리는 중인지 */
  get asking(): boolean {
    return this.turn !== null;
  }

  // ───────── 고르기 ─────────

  /** 골라 둔 것을 그대로 쓴다. 쓸 수 없으면 까닭을 보여 준다 */
  private confirm(): void {
    if (this.aimed) this.commit(this.aimed);
    else this.choose(this.action);
  }

  private choose(a: Action, fresh = false): void {
    const t = this.turn;
    if (!t) return;
    const why = this.blocked(a);
    if (why) {
      this.describe(a, why);
      return;
    }
    // 펼치면서 골라 둔 물건과 합격기는 스스로 고른 것이 아니다. 누르면 먼저 고르고, 한 번 더 눌러야 쓴다
    const picked = same(a, this.action) && !(this.opening && this.page !== 'skills');
    if (!fresh && picked && this.aimed) {
      this.commit(this.aimed);
      return;
    }
    this.opening = fresh;
    this.offered = null;
    this.action = a;
    // 쉬기와 도망은 칸 밖의 명령이라 펼친 칸을 접는다. 합격기 단추가 '나선다!'로 남지 않게 한다
    if (!fresh && (a.kind === 'rest' || a.kind === 'flee')) this.page = 'skills';
    this.offer(a, this.firstAim(a));
  }

  /** 겨눌 수 있는 대상을 싸움터에 알리고 aimed부터 겨눈다 */
  private offer(a: Action, aimed: string | null): void {
    this.targets = this.candidates(a).map((x) => x.uid);
    this.aimed = aimed;
    if (this.aimed) {
      const i = this.targets.indexOf(this.aimed);
      this.targets = [...this.targets.slice(i), ...this.targets.slice(0, i)];
    }
    this.pointer.pick(this.targets, { done: (uid) => this.press(uid), refuse: (uid) => this.refuse(uid), hover: (uid) => this.aim(uid) }, this.wide(a));
    this.draw();
  }

  /** 떡을 적에게 건네는 것이면 그 적 */
  private guest(a: Action, uid: string | null): Unit | null {
    return (a.kind === 'item' && a.item === FEED.item && this.feedable().find((x) => x.uid === uid)) || null;
  }

  /** 지금 떡을 건넬 수 있는 적. 앞사람이 봇짐의 마지막 떡을 쓰기로 했으면 없다 */
  private feedable(): Unit[] {
    const { b, soon } = this.turn!;
    return soon.b.bag[FEED.item] > 0 ? feedable(b) : [];
  }

  /** 싸움터의 대상을 눌렀다. 떡은 처음 누르면 겨누기만 해서, 따라올 확률부터 보게 한다. 저절로 겨눴거나 마우스를 올린 것은 누른 것이 아니다 */
  private press(uid: string): void {
    if (uid === this.offered) return this.commit(uid);
    if (!this.guest(this.action, uid)) return this.settle(uid);
    this.offered = uid;
    this.opening = false;
    this.offer(this.action, uid);
  }

  /** 고른 대상에게 쓴다. 대상을 바꾸면 동료가 다르게 움직여 왕 앞에서 내가 맡을 몫까지 달라질 때는, 겨누기만 해서 달라진 것부터 보게 한다 */
  private settle(uid: string): void {
    const t = this.turn!;
    if (!this.aimed || uid === this.aimed || this.blocked(this.action) !== null || this.part(uid) === this.part(this.aimed)) return this.commit(uid);
    this.opening = false;
    this.offer(this.action, uid);
    this.tell(`${unitOf(t.b, uid).name}에게`, [outcome(t.b, t.u, this.crew(), this.orderFor(uid)), '그대로 하려면 한 번 더 누른다'].filter(Boolean).join('. '));
  }

  /** 이 대상에게 쓰면 이름판에 적힐 내 몫 */
  private part(target: string): string {
    const t = this.turn!;
    return JSON.stringify(rolesOf(t.b, t.u, this.crew(this.stance, target), this.orderFor(target))[t.u.uid] ?? null);
  }

  /** 길동무를 아는 판인지 */
  private known(): boolean {
    return this.turn!.buddies.length > 0;
  }

  /** 적 모두나 우리 모두에게 가는 명령인지 */
  private wide(a: Action): boolean {
    const target = a.kind === 'skill' ? SKILLS[a.skill].target : a.kind === 'combo' ? COMBOS[a.combo].target : null;
    return target === 'foes' || target === 'allies';
  }

  /** 고를 수 없는 적을 눌렀을 때 까닭을 알린다. 우리 편에게 쓰는 명령이었으면 때리는 쪽으로 돌아간다 */
  private refuse(uid: string): string | null {
    const { b, u } = this.turn!;
    const a = this.action;
    const foe = unitOf(b, uid);
    if (has(foe, 'under')) return traitOf(foe)?.id === 'waft' ? '바람에 날려 갔다' : delves(foe) ? '땅속이다' : '물속이다';
    if (has(foe, 'sprawled')) return '뻗어 있다';
    if (foe.mem.lurk && !aimable(b, u, 'any').some((x) => x.uid === uid)) {
      this.describe(a, null, '숨어 있어 따로 겨눌 수 없다. 모두를 때리는 기술로 들춰내거나, 나올 때까지 막는다.');
      return '숨어 있다';
    }
    if (nested(b, foe) && !aimable(b, u, 'any').some((x) => x.uid === uid)) {
      this.describe(a, null, `촉수 속에 숨어 따로 겨눌 수 없다. 모두를 때리는 기술로 치거나, ${josa(seated(b, foe.mem.nest)!.name, '을', '를')} 먼저 잡거나 굳힌다.`);
      return '숨어 있다';
    }
    if (a.kind === 'item' && a.item === FEED.item && feedable(b).some((x) => x.uid === uid)) {
      this.describe(a, null, `건넬 ${josa(ITEMS[a.item].name, '이', '가')} 없다`);
      return '건넬 것이 없다';
    }
    if (b.feeds && !this.opening && a.kind === 'item' && a.item === FEED.item) {
      this.describe(a, null, `${josa(foe.name, '은', '는')} ${josa(ITEMS[a.item].name, '을', '를')} 거들떠보지 않는다`);
      return '안 먹는다';
    }
    if (a.kind !== 'attack' && (a.kind !== 'skill' || SKILLS[a.skill].target !== 'enemy')) {
      if (!aimable(b, u, 'near').some((x) => x.uid === uid)) return foe.mem.hung ? '줄에 매달려 있다' : has(foe, 'aloft') ? '하늘에 떠 있다' : hangs(foe) ? '너무 높다' : null;
      this.lastTarget.set(u.uid, uid);
      this.page = 'skills';
      this.choose({ kind: 'attack' }, true);
      return a.kind === 'item' && a.item === FEED.item && this.known() ? `${josa(ITEMS[a.item].name, '은', '는')} 안 먹는다. 한 번 더 누르면 때린다` : '한 번 더 누르면 때린다';
    }
    const prey = a.kind === 'skill' ? SKILLS[a.skill].prey : undefined;
    const never = undrained(b, foe);
    if (prey && (never || foe.hp > foe.maxHp * prey)) {
      this.describe(a, null, never ? `${josa(foe.name, '은', '는')} 빨아들일 수 없다` : `체력이 ${percent(prey)} 이하로 떨어진 적만 빨아들인다`);
      return never ? '안 통한다' : '아직 이르다';
    }
    const front = living(b, 'enemy').filter((x) => x.row === 0);
    const husk = front.find((x) => traitOf(x)?.id === 'decoy');
    const wall = front.find((x) => traitOf(x)?.id === 'guard' && canAct(x));
    const why = foe.mem.hung ? '줄에 끌려 올라가 있다. 어디든 닿는 기술로 때리거나, 썩은 줄일 때 줄을 친다'
      : has(foe, 'aloft') ? '하늘에 떠 있다. 어디든 닿는 기술로 때린다'
      : hangs(foe) ? '높이 매달려 있다. 어디든 닿는 기술로 맞히면 떨어져 버둥거린다'
      : husk ? `${josa(husk.name, '이', '가')} 대신 맞는다. 먼저 치우거나, 모두를 때리는 기술을 쓴다`
      : wall && a.kind === 'skill' && SKILLS[a.skill].reach === 'any' ? `${josa(wall.name, '이', '가')} 앞을 막아선다. 먼저 쓰러뜨리거나 마비시킨다`
      : '앞줄이 막고 있다. 앞줄을 먼저 쓰러뜨리거나, 어디든 닿는 기술로 때린다';
    this.describe(a, null, why);
    return hangs(foe) ? '너무 높다' : '닿지 않는다';
  }

  private blocked(a: Action): string | null {
    const { b, u, soon } = this.turn!;
    if (a.kind === 'skill') {
      const { raise, refills } = SKILLS[a.skill];
      const why = blockedBy(b, primed(this.turn!, a.skill), a.skill);
      // 마력을 채우는 기술은 내 차례가 오기 전에 차면 나가지 않는다. 내가 먼저면 나가서 때린다
      if (why) return refills && blockedBy(b, u, a.skill) === null ? '앞사람이 채워 준다' : why;
      return raise && skillTargets(soon.b, u, a.skill).length === 0 ? RAISED : null;
    }
    if (a.kind === 'item') {
      // 앞사람이 쓰기로 한 물건과 일으키기로 한 사람은 뺀다
      // 따로 지닌 것은 지금 달고 있을 때만 센다. 앞사람이 풀린 노리개를 되돌려 줄지는 끝까지 모른다
      if (stockOf(soon.b, u, a.item) <= 0) return '남은 것이 없다';
      if (itemTargets(soon.b, u, a.item).length > 0) return null;
      return itemTargets(b, u, a.item).length > 0 ? RAISED : '쓰러진 사람이 없다';
    }
    if ((a.kind === 'attack' || a.kind === 'combo') && this.candidates(a).length === 0) return '닿는 적이 없다';
    if (a.kind === 'flee' && b.boss && !this.yard) return '등을 보일 수 없다';
    return null;
  }

  private candidates(a: Action): Unit[] {
    const { b, u } = this.turn!;
    if (a.kind === 'attack') return aimable(b, u, 'near');
    if (a.kind === 'skill') return skillTargets(b, u, a.skill);
    if (a.kind === 'combo') {
      const { target } = COMBOS[a.combo];
      return target === 'allies' ? around(b, u.side) : target === 'enemy' ? aimable(b, u, 'any') : reachable(b, u, 'any');
    }
    if (a.kind === 'item') return [...itemTargets(b, u, a.item), ...(a.item === FEED.item ? this.feedable() : [])];
    return [u];
  }

  /** 고른 명령이 나갈 때의 싸움. 합격기와 먼저 거는 기술은 앞사람을 앞지르고, 합격기에 데려갈 사람이 따로 골라 둔 일은 벌어지지 않는다 */
  private sight(): View {
    const { b, u, given } = this.turn!;
    const a = this.action;
    // 누구를 겨누는지는 차례와 상관없다
    return look(b, u, a.kind === 'combo' ? without(given, a.mate) : given, this.orderFor(u.uid));
  }

  /** 처음 겨눌 대상. 앞사람이 이미 맡은 적과 사람은 뒤로 미룬다 */
  private firstAim(a: Action): string | null {
    const { u, given, links } = this.turn!;
    const soon = this.sight();
    const list = this.candidates(a).map((x) => unitOf(soon.b, x.uid));
    if (list.length === 0) return null;
    if (a.kind === 'item' && ITEMS[a.item].washes) return (list.find(tainted) ?? u).uid;
    if (a.kind === 'skill' && SKILLS[a.skill].target === 'ally') {
      const { gives } = SKILLS[a.skill];
      // 힘을 실어 주는 기술은 받아서 연계를 터뜨릴 동료에게, 없으면 가장 세게 때리는 동료에게 먼저 권한다. 위험한 사람을 살리라고 권한 것이면 그 사람이 먼저다
      if (gives && statusOf(gives.status).deals && a.skill !== urge(soon.b, u, given, soon.turn)) {
        const mates = list.filter((x) => x.uid !== u.uid);
        const taker = mates.find((x) => LINKS_FROM[a.skill]?.some((l) => l.on === 'taker' && l.by.some((id) => x.slots.includes(id))));
        return (taker ?? mates.reduce((p, c) => (c.atk > p.atk ? c : p), mates[0] ?? u)).uid;
      }
    }
    const ally = a.kind === 'item' || (a.kind === 'skill' && ['ally', 'fallen'].includes(SKILLS[a.skill].target));
    if (ally) {
      const share = (x: Unit): number => (a.kind === 'item' && ITEMS[a.item].mp ? x.mp / x.maxMp : x.hp / x.maxHp);
      const mates = list.filter((x) => x.side === u.side);
      // 모두 멀쩡하면 떡을 먹을 까닭이 없다. 가장 잘 따라올 것부터 겨눈다
      const foes = list.filter((x) => x.side !== u.side);
      // 이미 먹인 적이 있으면 사귀는 중이다. 크게 다친 사람이 없는 한 마저 먹인다
      const guests = mates.every((x) => share(x) >= 1) ? foes : mates.every((x) => share(x) >= FAINT) ? foes.filter((x) => x.mem.treated) : [];
      if (guests.length > 0) return guests.reduce((p, c) => (oddsOf(soon.b, c) > oddsOf(soon.b, p) ? c : p)).uid;
      return mates.reduce((p, c) => (share(c) < share(p) ? c : p)).uid;
    }
    const last = this.lastTarget.get(u.uid);
    const alive = list.filter((x) => x.hp > 0);
    // 건드리지 않은 느긋한 적은 맨 나중에 겨눈다
    const left = [alive.filter((x) => !dozes(x)), alive].find((some) => some.length > 0) ?? list;
    // 갇힌 동료를 꺼내는 일과 불씨를 끄는 일이 지난번 적을 마저 치는 것보다 급하다
    const to = (a.kind === 'skill' ? dueFoe(soon.b, u, a.skill, links, left) : undefined) ?? left.find((x) => traitOf(x)?.id === 'wrap' || x.mem.embers) ?? left.find((x) => x.uid === last);
    return (to ?? left.reduce((p, c) => (c.hp < p.hp ? c : p))).uid;
  }

  private shift(step: number): void {
    if (this.targets.length < 2 || !this.aimed) return;
    const i = this.targets.indexOf(this.aimed);
    this.aim(this.targets[(i + step + this.targets.length) % this.targets.length]!);
  }

  private aim(uid: string): void {
    if (!this.turn || uid === this.aimed || !this.targets.includes(uid)) return;
    this.aimed = uid;
    this.pointer.aimAt(uid);
    this.draw();
  }

  private setStance(id: StanceId): void {
    const t = this.turn;
    if (!t) return;
    if (id !== 'normal' && !poised(t.u)) {
      this.info.replaceChildren(el('p', 'info-head', el('b', '', STANCES[id].name), el('span', 'info-why', '겁먹음')), explain(COWED));
      return;
    }
    this.stance = id;
    this.lastStance.set(t.u.uid, id);
    Object.assign(t, foreseen(t.b, t.u, t.given, id));
    this.draw();
    this.info.replaceChildren(el('p', 'info-head', el('b', '', STANCES[id].name), this.omen(), this.sum()), explain(poseSays(t.b, id, t.u, outcome(t.b, t.u, this.crew(), this.orderFor(this.aimed ?? '')))));
  }

  private commit(target: string): void {
    const t = this.turn;
    if (!t) return;
    // 골라 둔 뒤에 자세를 바꿔 쓸 수 없게 됐으면 까닭만 보여 준다
    if (this.blocked(this.action) !== null) {
      this.choose(this.action);
      return;
    }
    if (t.b.units.find((x) => x.uid === target)?.side === 'enemy') this.lastTarget.set(t.u.uid, target);
    this.finish({ kind: 'order', order: this.orderFor(target) });
  }

  /** 앞서 정한 명령과, 내가 이대로 하면 동료가 스스로 할 일. 지휘할 때는 이어서 물어보므로 정한 것만 안다 */
  private crew(stance = this.stance, target = this.aimed): Orders {
    const t = this.turn!;
    if (this.switches.command || !target || !chorus(t.b)) return t.given;
    const order = this.orderFor(target, stance);
    const key = JSON.stringify(order);
    const orders = t.crews.get(key) ?? { ...t.given, ...followOrders(t.b, { ...t.given, [t.u.uid]: order }) };
    t.crews.set(key, orders);
    return orders;
  }

  private orderFor(target: string, stance = this.stance): Order {
    const a = this.action;
    const cmd: Command = a.kind === 'rest' || a.kind === 'flee' ? a : this.guest(a, target) ? { kind: 'feed', target } : { ...a, target };
    return { stance, cmd };
  }

  private finish(a: Answer): void {
    const t = this.turn;
    if (!t) return;
    this.turn = null;
    this.hint = null;
    this.targets = [];
    this.aimed = null;
    this.pointer.cancelPick();
    this.pointer.mark(null);
    this.party.choose([], null);
    this.party.roles({});
    this.momentum.offer(false);
    t.answer(a);
  }

  /** 지금 나설 수 있는 짝마다의 합격기. 이름이 불린 사람은 함께 나서면 대답한 것이 되므로 맨 뒤에 둔다 */
  private combos(): Doing<'combo'>[] {
    const { b, u, combo } = this.turn!;
    const named = (x: Unit): number => Number(called(b, x) || this.lured(x));
    const mates = combo ? living(b, 'ally').filter((x) => ready(b, u, x)).sort((x, y) => named(x) - named(y)) : [];
    return mates.map((x) => ({ kind: 'combo', combo: comboOf(u.cls!, x.cls!).id, mate: x.uid }));
  }

  /** 합격기를 부를 수 없는 까닭과 부르는 법. 단추가 숨어 있어도 글쇠로 부를 수 있다 */
  private alone(): [why: string, how: string] | null {
    const { b, combo } = this.turn!;
    const all = this.combos();
    if (all.some((a) => this.blocked(a) === null)) return null;
    if (all.length > 0) return ['닿는 적이 없다', '적이 모두 숨어 있다. 나올 때까지 기다린다'];
    if (b.momentum < FULL) return ['기세가 모자라다', '때리고 맞으며 기세를 가득 채우면 두 사람이 함께 나선다'];
    return combo ? ['함께할 사람이 없다', '둘 다 움직일 수 있어야 함께 나선다'] : ['이미 골랐다', '합격기는 한 턴에 한 번만 쓴다'];
  }

  private flipPage(page: 'bag' | 'combo'): void {
    if (!this.turn) return;
    const lack = page === 'combo' ? this.alone() : null;
    if (lack) {
      this.tell('합격기', lack[1], lack[0]);
      return;
    }
    this.page = this.page === page ? 'skills' : page;
    this.choose(this.foremost() ?? this.usual(), true);
  }

  /** 펼친 칸에서 처음 골라 둘 것. 기술 칸이거나 쓸 것이 없으면 null */
  private foremost(): Action | null {
    const all: Action[] = this.page === 'bag' ? ITEM_IDS.map((item) => ({ kind: 'item', item })) : this.page === 'combo' ? this.combos() : [];
    return all.find((a) => this.blocked(a) === null) ?? null;
  }

  private flip(key: keyof Switches): void {
    this.switches[key] = !this.switches[key];
    this.onSwitch();
    this.drawTools();
    if (key === 'auto' && this.switches.auto) this.finish({ kind: 'auto' });
    if (key === 'command' && this.turn) {
      // 동료가 스스로 할 일을 알 때와 모를 때는 이름판의 표시가 다르다
      this.draw();
      this.tell(this.switches.command ? '직접 지휘' : '동료는 알아서', this.switches.command ? '이어서 동료의 명령도 고른다' : '이제 동료가 스스로 싸운다');
    }
  }

  /** 고른 명령과 상관없이 알릴 것 */
  private tell(name: string, text: string, why?: string): void {
    this.info.replaceChildren(el('p', 'info-head', el('b', '', name), why && el('span', 'info-why', why)), explain(text));
  }

  // ───────── 그리기 ─────────

  private draw(): void {
    const t = this.turn!;
    const order = this.orderFor(this.aimed ?? '');
    this.stances.replaceChildren(
      ...STANCE_IDS.map((id, i) => {
        const role = poseRole(t.b, t.u, t.given, id, order, () => this.crew(id));
        const s = button([keycap('QWERT'[i]!), icon(STANCES[id].icon), el('span', '', STANCES[id].name), role && el('span', 'stance-role', role)], () => this.setStance(id), 'stance');
        s.dataset.sound = 'move';
        s.setAttribute('aria-pressed', String(id === this.stance));
        if (id !== 'normal' && !poised(t.u)) s.setAttribute('aria-disabled', 'true');
        return s;
      }),
    );
    const cells = this.page === 'bag' ? this.bagCells(t) : this.page === 'combo' ? this.comboCells() : this.skillCells(t);
    cells.forEach((c, i) => c.prepend(keycap(String(i + 1))));
    this.actions.style.setProperty('--cells', String(Math.max(1 + SLOTS, cells.length)));
    this.actions.replaceChildren(...cells);
    const allies = this.targets.filter((id) => t.b.units.find((x) => x.uid === id)?.side === 'ally');
    this.party.choose(allies, this.aimed);
    this.party.roles(rolesOf(t.b, t.u, this.crew(), order));
    this.momentum.offer(this.alone() === null, this.page === 'combo');
    this.describe(this.action, null);
    this.drawTools();
  }

  private cell(o: { icon: string; name: string; a: Action; corner?: string; cover?: string }): HTMLButtonElement {
    const dim = this.blocked(o.a) !== null;
    const { u, given, soon, links } = this.turn!;
    const skill = !dim && o.a.kind === 'skill' ? o.a.skill : null;
    const nudge = skill !== null && skill === urge(soon.b, u, given, soon.turn);
    const linked = links.some((l) => l.skill === skill);
    const lord = dim ? undefined : bossUnit(soon.turn)?.uid;
    const read = this.rebuffed(o.a, lord)?.tag;
    const gain = lord && !read && (o.a.kind === 'attack' || o.a.kind === 'skill' || o.a.kind === 'combo') ? boon(soon.turn, soon.me, this.stance, { ...o.a, target: lord }) : undefined;
    const c = button([icon(o.icon), el('span', 'act-name', o.name), o.corner && el('span', 'act-cost', o.corner), o.cover && el('span', 'act-wait', o.cover), read && el('span', 'act-read', read), gain && el('span', 'act-read boon', gain), linked && el('span', 'act-link', icon('ui_link'), el('span', 'aloud', '연계'))], () => this.choose(o.a), `btn act${nudge ? ' nudge' : ''}`);
    c.dataset.sound = 'move';
    c.setAttribute('aria-pressed', String(!dim && same(o.a, this.action)));
    if (dim) c.setAttribute('aria-disabled', 'true');
    return c;
  }

  /** 이 적이 흘려 내고 되갚을 명령이면 그 까닭 */
  private rebuffed(a: Action, uid: string | null = null): ReturnType<typeof rebuff> {
    const { soon } = this.turn!;
    return uid !== null && (a.kind === 'attack' || a.kind === 'skill' || a.kind === 'combo') ? rebuff(soon.turn, soon.me, { stance: this.stance, cmd: { ...a, target: uid } }) : null;
  }

  private skillCells(t: Turn): HTMLElement[] {
    const cls = t.u.cls!;
    // 아직 빈 자리에는 곧 배울 기술을 미리 보여 준다
    const soon = CLASSES[cls].skills.filter((id) => SKILLS[id].learn > t.u.level).slice(0, slotsOf({ cls, mastery: t.u.mastery }) - t.u.slots.length);
    const skills = [...t.u.slots, ...soon].map((id) => {
      const s = SKILLS[id];
      const locked = !t.u.slots.includes(id);
      const wait = t.u.cooldown[id] ?? 0;
      const cost = mpSpend(primed(t, id), id);
      return this.cell({ icon: s.icon, name: locked ? `${s.learn}레벨` : s.name, a: { kind: 'skill', skill: id }, corner: locked || cost === 0 ? undefined : String(cost), cover: wait > 0 ? String(wait) : undefined });
    });
    return [this.cell({ icon: 'cmd_attack', name: '공격', a: { kind: 'attack' } }), ...skills];
  }

  private bagCells(t: Turn): HTMLElement[] {
    return [...ITEM_IDS.map((id) => this.cell({ icon: ITEMS[id].icon, name: ITEMS[id].name, a: { kind: 'item', item: id }, corner: String(stockOf(t.soon.b, t.u, id)) })), this.back()];
  }

  /** 기술 칸으로 되돌아가는 칸 */
  private back(): HTMLElement {
    const c = button([el('i', 'act-back'), el('span', 'act-name', '돌아간다')], () => this.flipPage(this.page as 'bag' | 'combo'), 'btn act');
    c.dataset.sound = 'cancel';
    return c;
  }

  private comboCells(): HTMLElement[] {
    return [...this.combos().map((a) => this.cell({ icon: COMBOS[a.combo].icon, name: COMBOS[a.combo].name, a })), this.back()];
  }

  /** 지금 고른 명령과 자세로 줄 피해나 회복의 예상치 */
  private sum(): HTMLElement | false {
    const a = this.action;
    // 자세를 바꾸면 앞사람보다 늦어져 못 쓰게 되기도 한다
    const why = this.blocked(a);
    if (why) return el('span', 'info-why', why);
    const guest = this.guest(a, this.aimed);
    if (guest) return el('span', 'info-sum', `따라올 확률 ${percent(oddsOf(this.turn!.b, guest))}`);
    const sight = this.sight();
    const { turn, me } = sight;
    const amount = this.aimed ? forecast(turn, me, this.orderFor(this.aimed)) : null;
    const healing = a.kind === 'skill' && SKILLS[a.skill].mend !== undefined;
    // 날쌘 적은 처음 오는 한 대를 피하고, 수를 읽는 왕은 흘려 낸다
    return amount !== null && el('span', 'info-sum', amount > 0 ? `${healing ? '회복' : a.kind === 'attack' && this.stance === 'counter' ? '맞으면' : '피해'} 약 ${amount}${this.spurred(sight, a, amount)}` : (this.rebuffed(a, this.aimed)?.sum ?? ((a.kind === 'skill' || a.kind === 'combo') && feedsOn(turn, me, { ...a, target: this.aimed! }) ? '먹는다' : (this.hitch(a)?.sum ?? '피한다'))));
  }

  /** 겨눈 적이 나보다 먼저 동료를 때릴 것 같으면 의리가 들을 때의 피해를 덧붙인다. 앞사람이 그 적을 멈추면 듣지 않으므로 이름을 함께 적는다 */
  private spurred(v: View, a: Action, amount: number): string {
    if (!this.aimed || (a.kind !== 'attack' && a.kind !== 'skill') || this.stance === 'counter') return '';
    if (a.kind === 'skill' && (!SKILLS[a.skill].blow || SKILLS[a.skill].later)) return '';
    const f = unitOf(v.turn, this.aimed);
    // 이미 때린 적이면 예상 피해에 들어 있다
    return !bullied(v.turn, v.me, f) && loyalty(v, this.stance, { ...a, target: f.uid }, f) > 1 + ARTS.loyal.by / 2 ? `, ${ARTS.loyal.name} ${Math.round(amount * (1 + ARTS.loyal.by))}` : '';
  }

  /** 겨눈 적에게 들어가지 않거나 덜 듣는 까닭 */
  private hitch(a: Action): ReturnType<typeof thwarted> {
    const { soon } = this.turn!;
    return this.aimed && (a.kind === 'attack' || a.kind === 'skill' || a.kind === 'combo') ? thwarted(soon.turn, soon.me, this.stance, { ...a, target: this.aimed }, unitOf(soon.turn, this.aimed)) : null;
  }

  /** 이 기술로 지금 겨눈 적을 치면 터지는 연계들 */
  private linksAt(id: SkillId): LinkDef[] {
    return [...new Set(this.turn!.links.filter((l) => l.skill === id && (l.to.uid === this.aimed || SKILLS[id].target === 'foes')).map((l) => l.link))];
  }

  /** 기술의 설명. 지금 쓰면 뜻밖의 일이 생기는 때에는 그것부터 알린다 */
  private skillDesc(id: SkillId): string {
    const { b, u, soon } = this.turn!;
    const s = SKILLS[id];
    const stuns = s.gives?.status === 'stun';
    const to = this.aimed ? unitOf(soon.b, this.aimed) : null;
    if (stuns && to && !to.charging && has(to, 'steady')) return '방금 묶였던 적이라 아직 버틴다. 모으는 기만 끊을 수 있다';
    if (wastesHide(u, id)) {
      const sharp = ['기본 공격', ...u.slots.filter((x) => SKILLS[x].blow?.hidden).map((x) => SKILLS[x].name)];
      return `숨은 것이 풀리기만 하고 더 세지지 않는다. 숨어서는 ${josa(sharp.join(', '), '으로', '로')} 벤다`;
    }
    const barred = this.rebuffed({ kind: 'skill', skill: id }, this.aimed);
    if (barred) return barred.why;
    if (to && (s.blow || s.follows) && !s.later && skims(u, unitOf(soon.turn, to.uid), this.stance)) return SKIMMED;
    const fed = feedsOn(soon.turn, soon.me, { kind: 'skill', skill: id, target: this.aimed ?? undefined });
    if (fed) return fed;
    const hitch = this.hitch({ kind: 'skill', skill: id });
    if (hitch?.sum) return hitch.why;
    if (to && dodges(soon.turn, u, id, to)) return `${subject(to.name)} 이 한 대를 피한다. 가벼운 공격이나 모두를 때리는 기술을 먼저 쓴다`;
    const moths = lures(soon.turn, soon.me, id, { stance: this.stance, target: this.aimed ?? undefined });
    if (moths) return moths;
    const own = { kind: 'skill', skill: id, target: this.aimed ?? undefined } as const;
    const din = startles(soon.turn, soon.me, this.stance, own) ?? wishes(soon.turn, soon.me, this.stance, own) ?? hitch?.why;
    if (din) return din;
    const links = this.linksAt(id);
    if (links.length > 0) return links.map((l) => `${l.name}! ${l.then}`).join('. ');
    const goat = to?.side === 'enemy' && s.gives && !s.blow ? bearer(soon.b, to) : to;
    if (goat && goat !== to) return `${subject(goat.name)} 걸릴 것을 대신 받는다. 걸 것이 있으면 이것부터 잡는다`;
    const cut = s.cuts ? breaks(soon.b, s.target === 'enemy' ? to : null, (f) => leads(b, u, this.stance, { kind: 'skill', skill: id, target: f.uid }, f), skillTargets(soon.b, soon.me, id)) : null;
    return cut ?? pickedOff(soon.turn, u) ?? belated(b, id) ?? (stuns && to && to.mob === b.boss && b.boss !== null ? stunSays(b, to) : s.tell(masteryLv(u, id)));
  }

  /** 합격기의 설명. 지금 쓰면 뜻밖의 일이 생기는 때에는 그것부터 알린다 */
  private comboDesc(a: Extract<Action, { kind: 'combo' }>): string {
    const { b, u, soon } = this.turn!;
    if (called(b, unitOf(b, a.mate))) return '이름이 불린 사람이다. 함께 나서면 대답한 것이 된다';
    if (this.lured(unitOf(b, a.mate)) && COMBOS[a.combo].blow) return '이름이 불린 사람이다. 함께 나서서 치면 홀린다';
    const to = this.aimed ? unitOf(soon.turn, this.aimed) : null;
    const barred = this.rebuffed(a, this.aimed)?.why ?? (to && COMBOS[a.combo].blow && skims(u, to, this.stance) ? SKIMMED : null);
    const own = { ...a, target: this.aimed ?? undefined };
    const hitch = this.hitch(a);
    return barred ?? feedsOn(soon.turn, soon.me, own) ?? (hitch?.sum ? hitch.why : null) ?? startles(soon.turn, soon.me, this.stance, own) ?? wishes(soon.turn, soon.me, this.stance, own) ?? hitch?.why ?? COMBOS[a.combo].desc;
  }

  /** 머리 위의 말이 덮은, 신이 준비한 기술. 지금 고른 명령으로 떡이 차거나 쥐를 제치는 것까지 본다 */
  private omen(): HTMLElement | null {
    const { b, u, soon } = this.turn!;
    const h = hushed(soon.turn, b, { ...this.crew(), [u.uid]: this.orderFor(this.aimed ?? '') });
    return h && el('span', `info-omen${h.hot ? ' hot' : ''}`, el('span', 'aloud', '예고. '), `${h.to}에게 ${h.name}`);
  }

  /** why는 못 쓰는 까닭, desc는 원래 설명 대신 보여 줄 글 */
  private describe(a: Action, why: string | null, desc?: string): void {
    const { b, u } = this.turn!;
    const text = ((): { name: string; note: string; desc: string; mp?: number } => {
      switch (a.kind) {
        case 'attack':
          return { name: '공격', note: '', desc: this.attackDesc() };
        case 'skill': {
          return { name: SKILLS[a.skill].name, note: MASTERY_NAMES[masteryLv(u, a.skill) as 1 | 2 | 3 | 4] ?? '', mp: mpSpend(primed(this.turn!, a.skill), a.skill), desc: this.skillDesc(a.skill) };
        }
        case 'combo':
          return { name: COMBOS[a.combo].name, note: `${josa(unitOf(b, a.mate).name, '과', '와')} 함께`, desc: this.comboDesc(a) };
        case 'item': {
          const guest = this.guest(a, this.aimed);
          if (guest) {
            const old = this.turn!.buddies.includes(guest.mob!);
            const stops = distracted(b, guest) ? '받아먹느라 하려던 일을 잊는다. ' : guest.charging ? '기를 모으고 있어 멈추지 않는다. ' : '';
            return { name: `${ITEMS[a.item].name} 건네기`, note: old ? '이미 사귄 길동무' : '', desc: `${stops}${old ? '또 따라오면 정이 더 든다' : '크게 다칠수록, 나쁜 상태가 많을수록 잘 따라온다'}` };
          }
          return { name: ITEMS[a.item].name, note: '', desc: a.item === FEED.item && this.feedable().length > 0 ? `${this.itemDesc(a.item)}. 적에게 건네면 길동무로 사귀기도 한다` : this.itemDesc(a.item) };
        }
        case 'rest':
          return { name: '쉬기', note: '', desc: `숨을 골라 마력을 ${percent(REST_GAIN)} 채운다. 한 번 더 누르면 쉰다` };
        case 'flee':
          if (this.yard) return { name: '그만', note: '', desc: '한 번 더 누르면 연습을 그만둔다' };
          return { name: '도망', note: '', desc: why ? '이기거나 쓰러질 때까지 싸워야 한다' : '한 번 더 누르면 달아난다. 실패할 수도 있다' };
      }
    })();
    // 겨눈 대상은 그림 위의 화살표로만 보이므로 낭독기에는 이름으로 알린다
    const shared = a.kind === 'item' && !this.guest(a, this.aimed) && portions(b, u, a.item, u).length > 1;
    const target = !why && this.aimed && !this.wide(a) && a.kind !== 'rest' && a.kind !== 'flee' ? (shared ? '모두' : unitOf(b, this.aimed).name) : null;
    const omen = why ? null : this.omen();
    this.info.replaceChildren(
      // 신이 준비한 기술을 적을 때는 숙련과 마력의 자리를 내준다. 마력은 칸의 귀퉁이에도 있다. 함께 나설 사람은 여기에만 있어 남긴다
      el('p', 'info-head', el('b', '', text.name), target && el('span', 'aloud', `${target}에게`), (!omen || a.kind === 'combo') && text.note && el('span', 'info-note', text.note), omen, !omen && !!text.mp && el('span', 'info-mp', `마력 ${text.mp}/${a.kind === 'skill' ? primed(this.turn!, a.skill).mp : u.mp}`), why ? el('span', 'info-why', why) : same(a, this.action) && this.sum()),
      // 가방과 합격기는 펼쳤을 때부터 무엇을 하는지 알아야 고른다. 못 쓰는 것은 스스로 눌러 본 것이다
      explain(desc ?? (this.opening && !why && this.page === 'skills' && a.kind !== 'attack' ? this.guide() : null) ?? text.desc),
    );
  }

  /** 물건의 설명. 손이 큰 사람이 꺼내면 모두에게 나누어 돌아가는 몫을 적는다 */
  private itemDesc(id: ItemId): string {
    const { b, u } = this.turn!;
    const { hp, mp, desc } = ITEMS[id];
    const each = portions(b, u, id, u);
    return each.length > 1 ? `모두의 ${hp ? '체력을' : '마력을'} ${percent((hp ?? mp ?? 0) * each[0]!.share)}씩 채운다` : desc;
  }

  /** 지금 알아야 할 것. 급한 것부터, 없으면 가르칠 것 */
  private guide(): string | null {
    const { b, u, given, soon, links } = this.turn!;
    // 앞사람이 겁을 씻어 주기로 했어도 자세는 턴이 시작될 때 정해지므로, 나는 지금의 모습으로 본다
    const urgent = advice(soon.b, u, this.switches.command, given, soon.turn, this.stance, b);
    if (urgent) return urgent;
    this.hint?.seen();
    return this.hint?.text ?? chain(b, u, links);
  }

  private attackDesc(): string {
    const { u, soon } = this.turn!;
    const foe = this.aimed ? unitOf(soon.turn, this.aimed) : null;
    const barred = this.rebuffed({ kind: 'attack' }, this.aimed);
    if (barred) return barred.why;
    if (foe && skims(u, foe, this.stance)) return SKIMMED;
    const hitch = this.hitch({ kind: 'attack' });
    if (hitch?.sum) return hitch.why;
    const vow = this.aimed ? wishes(soon.turn, soon.me, this.stance, { kind: 'attack', target: this.aimed }) : null;
    if (vow) return vow;
    const lead = this.guide() ?? choosing(soon.turn, foe);
    if (lead) return lead;
    if (this.stance === 'counter') return STANCES.counter.desc;
    if (has(u, 'hide')) return `숨어 있어 이번 공격은 ${STATUSES.hide.by}배로 들어간다`;
    const hue = borrowed(soon.turn, u);
    return hitch?.why ?? (foe && (readStance(soon.turn, u, foe) ?? readNature(soon.turn, foe, u))) ?? (hue ? `${ELEMS[hue]} 속성을 흉내 내 ${percent(ARTS.mimicry.by)} 더 아프게 때린다` : `적을 눌러 때린다. 맞히면 마력이 ${percent(SWING_GAIN)} 돌아온다`);
  }

  /** 턴이 끝나면 정보 창이 열린다고 단추에 불을 켜 둔다 */
  promiseInfo(on: boolean): void {
    this.keys.info.setAttribute('aria-pressed', String(on));
  }

  /** 설정 창에서 바꾼 것도 여기에 옮긴다 */
  drawTools(): void {
    const on = this.turn !== null;
    const t = this.keys;
    for (const b of [t.leave, t.bag, t.rest, t.flee]) b.disabled = !on;
    t.leave.hidden = !this.switches.command;
    this.momentum.beside([...this.tools.children].filter((x) => !(x as HTMLElement).hidden).length);
    this.away.replaceChildren(...(this.turn?.undo ? [icon('cmd_undo'), '무르기'] : [icon('cmd_flee'), this.yard ? '그만' : '도망']));
    t.bag.setAttribute('aria-pressed', String(on && this.page === 'bag'));
    t.rest.setAttribute('aria-pressed', String(on && this.action.kind === 'rest'));
    if (!this.turn?.undo) t.flee.setAttribute('aria-pressed', String(on && this.action.kind === 'flee'));
    else t.flee.removeAttribute('aria-pressed');
    for (const key of ['command', 'auto', 'fast'] as const) t[key].setAttribute('aria-pressed', String(this.switches[key]));
  }
}
