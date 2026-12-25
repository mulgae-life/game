import { blockedBy, called, fallen, forecast, has, living, mpCost, reachable, ready, skillTargets, tainted, unitOf } from '../core/battle';
import { CLASSES, SLOTS } from '../data/classes';
import { ITEMS, ITEM_IDS } from '../data/items';
import { COMBOS, comboOf, MASTERY_NAMES, SKILLS, STANCE_IDS, STANCES } from '../data/skills';
import type { Battle, ComboId, Command, ItemId, Order, SkillId, StanceId, Unit } from '../core/types';
import { advice, breaks, COWED, readStance, shatter, urge } from './advice';
import { button, el, icon, keycap, keyOf, type Child } from './dom';
import type { LogView } from './LogView';
import type { Momentum } from './Momentum';
import type { PartyBar } from './PartyBar';
import { josa } from './words';

/** 전투 화면에서 대상을 가리키는 일. 화면 쪽이 구현한다 */
export interface Pointer {
  /** refuse는 고를 수 없는 적을 눌렀을 때 적 위에 띄울 짧은 까닭을 돌려준다. hover는 마우스를 올린 대상이다. wide면 모두를 함께 가리킨다 */
  pick(uids: string[], on: { done(uid: string): void; refuse(uid: string): string | null; hover(uid: string): void }, wide: boolean): void;
  cancelPick(): void;
  aimAt(uid: string): void;
  mark(uid: string | null): void;
}

export type Answer = { kind: 'order'; order: Order } | { kind: 'undo' } | { kind: 'auto' };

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

interface Turn {
  b: Battle;
  u: Unit;
  undo: boolean;
  /** 합격기를 고를 수 있는지. 한 턴에 하나만 쓴다 */
  combo: boolean;
  answer: (a: Answer) => void;
}

const idOf = (a: Action): string => (a.kind === 'skill' ? a.skill : a.kind === 'item' ? a.item : a.kind === 'combo' ? a.combo : a.kind);
const same = (a: Action, c: Action): boolean => a.kind === c.kind && idOf(a) === idOf(c);

/** 주술사가 처음부터 골라 두는 술법. 값싼 것부터 찾는다 */
const BOLTS: SkillId[] = ['fire', 'ember', 'frost', 'thunder'];

/**
 * 전투 명령판. 한 번 누르면 고르고, 한 번 더 누르거나 대상을 누르면 실행한다.
 * 기본 명령은 처음부터 골라져 있어서 적을 누르기만 하면 때린다.
 */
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
  private readonly keys: Record<'bag' | 'rest' | 'flee' | keyof Switches, HTMLButtonElement>;
  /** 도망 단추의 그림과 글. 동료 차례에는 무르기가 된다 */
  private readonly away = el('span', 'away');
  private readonly lastStance = new Map<string, StanceId>();
  private readonly lastTarget = new Map<string, string>();
  private turn: Turn | null = null;
  private action: Action = { kind: 'attack' };
  private stance: StanceId = 'normal';
  private targets: string[] = [];
  private aimed: string | null = null;
  /** 스스로 고르기 전. 이때는 고른 명령의 설명 대신 지금 알아야 할 것을 보여 준다 */
  private opening = true;
  /** 명령 칸에 펼친 것 */
  private page: 'skills' | 'bag' | 'combo' = 'skills';
  /** 처음 전투에서만 보여 주는 도움말 */
  private hint: string | null = null;

  constructor(
    private readonly log: LogView,
    private readonly party: PartyBar,
    private readonly momentum: Momentum,
    private readonly pointer: Pointer,
    private readonly switches: Switches,
    private readonly onSwitch: () => void,
  ) {
    const tool = (key: string, face: Child[], go: () => void): HTMLButtonElement => button([keycap(key), ...face], go, 'tile');
    this.keys = {
      bag: tool('B', [icon('cmd_item'), '가방'], () => this.flipPage('bag')),
      rest: tool('Z', [icon('cmd_rest'), '쉬기'], () => this.choose({ kind: 'rest' })),
      flee: tool('X', [this.away], () => (this.turn?.undo ? this.finish({ kind: 'undo' }) : this.choose({ kind: 'flee' }))),
      command: tool('V', [icon('cmd_lead'), '지휘'], () => this.flip('command')),
      auto: tool('A', [icon('cmd_auto'), '자동'], () => this.flip('auto')),
      fast: tool('F', [icon('cmd_fast'), '배속'], () => this.flip('fast')),
    };
    const { bag, rest, flee, command, auto, fast } = this.keys;
    this.tools = el('div', { class: 'tools', attrs: { role: 'group', 'aria-label': '다른 명령' } }, bag, rest, flee);
    this.modes = el('div', { class: 'modes', attrs: { role: 'group', 'aria-label': '싸우는 방식' } }, command, auto, fast);
    this.root = el('div', 'fight', this.info, this.stances, this.actions, this.record, this.tools);
    this.watch();
  }

  // ───────── 밖에서 부르는 것 ─────────

  /** 한 사람의 명령을 받는다 */
  ask(b: Battle, u: Unit, can: { undo: boolean; combo: boolean }): Promise<Answer> {
    return new Promise((answer) => {
      this.turn = { b, u, ...can, answer };
      this.page = 'skills';
      // 겁먹은 사람은 보통 자세밖에 잡지 못한다
      this.stance = has(u, 'fear') ? 'normal' : (this.lastStance.get(u.uid) ?? 'normal');
      this.root.dataset.state = 'ask';
      this.pointer.mark(u.uid);
      this.party.turn(u.uid);
      this.choose(this.usual(), true);
    });
  }

  /** 아무것도 고르지 않았을 때의 명령. 때릴 수 있는 적이 없으면 쉰다 */
  private usual(): Action {
    const { b, u } = this.turn!;
    // 이름이 불린 사람은 가만히 있어야 한다. 자세만 바꾸고 그대로 실행해도 대답이 되지 않게 한다
    if (called(b, u)) return { kind: 'rest' };
    // 도사는 위험한 동료부터 살리고, 주술사는 몸으로 때려서는 이길 수 없으므로 술법을 먼저 권한다
    const first = u.cls === 'taoist' ? urge(b, u) : u.cls === 'mage' ? BOLTS.find((id) => u.slots.includes(id) && blockedBy(b, u, id) === null) : null;
    if (first && (first === 'heal' || u.cls === 'mage')) return { kind: 'skill', skill: first };
    return this.plain();
  }

  private plain(): Action {
    const { b, u } = this.turn!;
    return { kind: reachable(b, u, 'near').length > 0 ? 'attack' : 'rest' };
  }

  /** 명령을 받지 않는 동안 기록을 보여 준다 */
  watch(): void {
    this.turn = null;
    this.root.dataset.state = 'watch';
    this.record.append(this.log.root);
    this.log.settle();
    this.party.turn(null);
    this.party.choose([], null);
    this.momentum.offer(false);
    this.drawTools();
  }

  teach(text: string): void {
    this.hint = text;
  }

  /** 새 전투에서는 지난 자세를 잊는다. 주인 앞에서 맹공으로 시작하는 일을 막는다 */
  reset(): void {
    this.lastStance.clear();
    this.lastTarget.clear();
  }

  /** 파티 상태 칸을 누른 경우. 대상이 될 수 있으면 바로 실행한다 */
  tapMate(uid: string): void {
    if (this.turn && this.targets.includes(uid)) this.commit(uid);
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
    else if (!this.turn) return false;
    else if (k === 'escape' || k === 'backspace') return this.stepBack();
    else if (k === 'z') this.choose({ kind: 'rest' });
    else if (k === 'x') this.keys.flee.click();
    else if (k === 'v') this.flip('command');
    else if (k >= '1' && k <= '5') this.actions.querySelectorAll('button')[Number(k) - 1]?.click();
    else if ('qwert'.includes(k) && k.length === 1) this.setStance(STANCE_IDS['qwert'.indexOf(k)]!);
    else if (k === 'arrowleft' || k === 'arrowup') this.shift(-1);
    else if (k === 'arrowright' || k === 'arrowdown') this.shift(1);
    else if (k === 'b') this.flipPage('bag');
    else if (k === 'c') this.callCombo();
    else if ((k === 'enter' || k === ' ') && !(document.activeElement instanceof HTMLButtonElement)) this.choose(this.action);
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

  private choose(a: Action, fresh = false): void {
    const t = this.turn;
    if (!t) return;
    const why = this.blocked(a);
    if (why) {
      this.describe(a, why);
      return;
    }
    if (!fresh && same(a, this.action) && this.aimed) {
      this.commit(this.aimed);
      return;
    }
    this.opening = fresh;
    this.action = a;
    // 쉬기와 도망은 칸 밖의 명령이라 펼친 칸을 접는다. 합격기 단추가 '나선다!'로 남지 않게 한다
    if (!fresh && (a.kind === 'rest' || a.kind === 'flee')) this.page = 'skills';
    this.targets = this.candidates(a).map((x) => x.uid);
    this.aimed = this.firstAim(a);
    if (this.aimed) {
      const i = this.targets.indexOf(this.aimed);
      this.targets = [...this.targets.slice(i), ...this.targets.slice(0, i)];
    }
    this.pointer.pick(this.targets, { done: (uid) => this.commit(uid), refuse: (uid) => this.refuse(uid), hover: (uid) => this.aim(uid) }, this.wide(a));
    this.draw();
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
    if (a.kind !== 'attack' && (a.kind !== 'skill' || SKILLS[a.skill].target !== 'enemy')) {
      if (!reachable(b, u, 'near').some((x) => x.uid === uid)) return null;
      this.lastTarget.set(u.uid, uid);
      this.page = 'skills';
      this.choose({ kind: 'attack' }, true);
      return '한 번 더 누르면 때린다';
    }
    const foe = unitOf(b, uid);
    if (has(foe, 'under')) return '물속이다';
    if (a.kind === 'skill' && a.skill === 'drain') {
      const boss = b.boss !== null && (foe.mob === b.boss || foe.mob === 'orb');
      this.describe(a, null, boss ? `${josa(foe.name, '은', '는')} 빨아들일 수 없다` : '체력이 40% 이하로 떨어진 적만 빨아들인다');
      return boss ? '안 통한다' : '아직 이르다';
    }
    this.describe(a, null, '앞줄이 막고 있다. 앞줄을 먼저 쓰러뜨리거나, 어디든 닿는 기술로 때린다');
    return '닿지 않는다';
  }

  private blocked(a: Action): string | null {
    const { b, u } = this.turn!;
    if (a.kind === 'skill') return blockedBy(b, u, a.skill);
    if (a.kind === 'item') {
      if (b.bag[a.item] <= 0) return '남은 것이 없다';
      return a.item === 'ginseng' && fallen(b, 'ally').length === 0 ? '쓰러진 사람이 없다' : null;
    }
    if (a.kind === 'attack' && reachable(b, u, 'near').length === 0) return '닿는 적이 없다';
    if (a.kind === 'flee' && b.boss) return '등을 보일 수 없다';
    return null;
  }

  private candidates(a: Action): Unit[] {
    const { b, u } = this.turn!;
    if (a.kind === 'attack') return reachable(b, u, 'near');
    if (a.kind === 'skill') return SKILLS[a.skill].target === 'allies' ? living(b, 'ally') : skillTargets(b, u, a.skill);
    if (a.kind === 'combo') return COMBOS[a.combo].target === 'allies' ? living(b, 'ally') : reachable(b, u, 'any');
    if (a.kind === 'item') return a.item === 'ginseng' ? fallen(b, 'ally') : living(b, 'ally');
    return [u];
  }

  private firstAim(a: Action): string | null {
    const { b, u } = this.turn!;
    const list = this.candidates(a);
    if (list.length === 0) return null;
    if (a.kind === 'item' && a.item === 'talisman') return (list.find(tainted) ?? u).uid;
    if (a.kind === 'skill' && a.skill === 'purify') return (list.find(tainted) ?? list.reduce((p, c) => (c.hp / c.maxHp < p.hp / p.maxHp ? c : p))).uid;
    // 힘을 실어 주는 기술은 앞에서 때리는 사람에게 먼저 권한다
    if (a.kind === 'skill' && a.skill === 'might') return (list.find((x) => x.cls === 'warrior') ?? list.find((x) => x.uid !== u.uid) ?? u).uid;
    const ally = a.kind === 'item' || (a.kind === 'skill' && ['ally', 'fallen'].includes(SKILLS[a.skill].target));
    if (ally) {
      const share = (x: Unit): number => (a.kind === 'item' && a.item === 'wine' ? x.mp / x.maxMp : x.hp / x.maxHp);
      return list.reduce((p, c) => (share(c) < share(p) ? c : p)).uid;
    }
    // 여의주를 깰 때가 되면 지난번에 치던 적보다 먼저 겨눈다
    if (a.kind === 'skill') {
      const lit = shatter(b, u);
      if (lit?.skill === a.skill && list.includes(lit.orb)) return lit.orb.uid;
    }
    const last = this.lastTarget.get(u.uid);
    return list.find((x) => x.uid === last)?.uid ?? list.reduce((p, c) => (c.hp < p.hp ? c : p)).uid;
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
    if (!this.turn) return;
    if (id !== 'normal' && has(this.turn.u, 'fear')) {
      this.info.replaceChildren(el('p', 'info-head', el('b', '', STANCES[id].name), el('span', 'info-why', '겁먹음')), el('p', 'info-desc', COWED));
      return;
    }
    this.stance = id;
    this.lastStance.set(this.turn.u.uid, id);
    this.draw();
    this.info.replaceChildren(el('p', 'info-head', el('b', '', STANCES[id].name), this.sum()), el('p', 'info-desc', STANCES[id].desc));
  }

  private commit(target: string): void {
    const t = this.turn;
    if (!t) return;
    if (t.b.units.find((x) => x.uid === target)?.side === 'enemy') this.lastTarget.set(t.u.uid, target);
    this.finish({ kind: 'order', order: this.orderFor(target) });
  }

  private orderFor(target: string): Order {
    const a = this.action;
    const cmd: Command = a.kind === 'rest' || a.kind === 'flee' ? a : { ...a, target };
    return { stance: this.stance, cmd };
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
    this.momentum.offer(false);
    t.answer(a);
  }

  /** 지금 함께 합격기를 쓸 수 있는 동료. 이름이 불린 사람은 함께 나서면 대답한 것이 되므로 맨 뒤에 둔다 */
  private partners(): Unit[] {
    const { b, u, combo } = this.turn!;
    return combo ? living(b, 'ally').filter((x) => ready(b, u, x)).sort((x, y) => Number(called(b, x)) - Number(called(b, y))) : [];
  }

  private flipPage(page: 'bag' | 'combo'): void {
    if (!this.turn || (page === 'combo' && this.partners().length === 0)) return;
    this.page = this.page === page ? 'skills' : page;
    const mate = this.page === 'combo' ? this.partners()[0]! : null;
    if (mate) this.choose({ kind: 'combo', combo: comboOf(this.turn.u.cls!, mate.cls!).id, mate: mate.uid }, true);
    else this.choose(this.usual(), true);
  }

  private flip(key: keyof Switches): void {
    this.switches[key] = !this.switches[key];
    this.onSwitch();
    this.drawTools();
    if (key === 'auto' && this.switches.auto) this.finish({ kind: 'auto' });
    if (key === 'command' && this.turn) {
      this.info.replaceChildren(el('p', 'info-head', el('b', '', this.switches.command ? '직접 지휘' : '동료는 알아서')), el('p', 'info-desc', this.switches.command ? '이어서 동료의 명령도 고른다' : '이제 동료가 스스로 싸운다'));
    }
  }

  // ───────── 그리기 ─────────

  private draw(): void {
    const t = this.turn!;
    this.stances.replaceChildren(
      ...STANCE_IDS.map((id, i) => {
        const s = button([keycap('QWERT'[i]!), icon(STANCES[id].icon), el('span', '', STANCES[id].name)], () => this.setStance(id), 'stance');
        s.dataset.sound = 'move';
        s.setAttribute('aria-pressed', String(id === this.stance));
        if (id !== 'normal' && has(t.u, 'fear')) s.setAttribute('aria-disabled', 'true');
        return s;
      }),
    );
    const cells = this.page === 'bag' ? this.bagCells(t) : this.page === 'combo' ? this.comboCells(t) : this.skillCells(t);
    cells.forEach((c, i) => c.prepend(keycap(String(i + 1))));
    this.actions.replaceChildren(...cells);
    const allies = this.targets.filter((id) => t.b.units.find((x) => x.uid === id)?.side === 'ally');
    this.party.choose(allies, this.aimed);
    this.momentum.offer(this.partners().length > 0, this.page === 'combo');
    this.describe(this.action, null);
    this.drawTools();
  }

  private cell(o: { icon: string; name: string; a: Action; corner?: string; cover?: string }): HTMLButtonElement {
    const dim = this.blocked(o.a) !== null;
    const { b, u } = this.turn!;
    const nudge = !dim && o.a.kind === 'skill' && o.a.skill === urge(b, u);
    const c = button([icon(o.icon), el('span', 'act-name', o.name), o.corner && el('span', 'act-cost', o.corner), o.cover && el('span', 'act-wait', o.cover)], () => this.choose(o.a), `btn act ${nudge ? 'nudge' : ''}`);
    c.dataset.sound = 'move';
    c.setAttribute('aria-pressed', String(!dim && same(o.a, this.action)));
    if (dim) c.setAttribute('aria-disabled', 'true');
    return c;
  }

  private skillCells(t: Turn): HTMLElement[] {
    const cls = t.u.cls!;
    // 아직 빈 자리에는 곧 배울 기술을 미리 보여 준다
    const soon = CLASSES[cls].skills.filter((id) => SKILLS[id].learn > t.u.level).slice(0, SLOTS - t.u.slots.length);
    const skills = [...t.u.slots, ...soon].map((id) => {
      const s = SKILLS[id];
      const locked = s.learn > t.u.level;
      const wait = t.u.cooldown[id] ?? 0;
      const cost = mpCost(t.u, id);
      return this.cell({ icon: s.icon, name: locked ? `${s.learn}레벨` : s.name, a: { kind: 'skill', skill: id }, corner: locked || cost === 0 ? undefined : String(cost), cover: wait > 0 ? String(wait) : undefined });
    });
    return [this.cell({ icon: 'cmd_attack', name: '공격', a: { kind: 'attack' } }), ...skills];
  }

  private bagCells(t: Turn): HTMLElement[] {
    return [...ITEM_IDS.map((id) => this.cell({ icon: ITEMS[id].icon, name: ITEMS[id].name, a: { kind: 'item', item: id }, corner: String(t.b.bag[id]) })), this.back()];
  }

  /** 기술 칸으로 되돌아가는 칸 */
  private back(): HTMLElement {
    const c = button([el('i', 'act-back'), el('span', 'act-name', '돌아간다')], () => this.flipPage(this.page as 'bag' | 'combo'), 'btn act');
    c.dataset.sound = 'cancel';
    return c;
  }

  private comboCells(t: Turn): HTMLElement[] {
    const pairs = this.partners().map((mate) => {
      const c = comboOf(t.u.cls!, mate.cls!);
      return this.cell({ icon: c.icon, name: c.name, a: { kind: 'combo', combo: c.id, mate: mate.uid } });
    });
    return [...pairs, this.back()];
  }

  /** 지금 고른 명령과 자세로 줄 피해나 회복의 예상치 */
  private sum(): HTMLElement | false {
    const { b, u } = this.turn!;
    const a = this.action;
    const amount = this.aimed ? forecast(b, u, this.orderFor(this.aimed)) : null;
    const healing = a.kind === 'skill' && (a.skill === 'heal' || a.skill === 'healall');
    return amount !== null && el('span', 'info-sum', `${healing ? '회복' : '피해'} 약 ${amount}`);
  }

  /** 기술의 설명. 지금 쓰면 뜻밖의 일이 생기는 때에는 그것부터 알린다 */
  private skillDesc(id: SkillId): string {
    const { b, u } = this.turn!;
    const to = this.aimed ? unitOf(b, this.aimed) : null;
    if (id === 'shock' && to && !to.charging && has(to, 'steady')) return '방금 묶였던 적이라 아직 버틴다. 모으는 기만 끊을 수 있다';
    if (id === 'dance' && has(u, 'hide')) return '숨은 것이 풀리기만 하고 더 세지지 않는다. 숨어서는 기본 공격이나 월영보로 벤다';
    const cut = id === 'shock' || id === 'vital' ? breaks(b) : null;
    return cut ?? (id === 'shock' && this.lordly(this.aimed) ? '주인은 이번 턴만 묶인다. 선공으로 먼저 걸어야 덕을 본다' : SKILLS[id].desc);
  }

  /** why는 못 쓰는 까닭, desc는 원래 설명 대신 보여 줄 글 */
  private describe(a: Action, why: string | null, desc?: string): void {
    const { b, u } = this.turn!;
    const text = ((): { name: string; note: string; desc: string; mp?: number } => {
      switch (a.kind) {
        case 'attack':
          return { name: '공격', note: '', desc: this.attackDesc(b, u) };
        case 'skill': {
          const lv = u.mastery[a.skill]?.lv ?? 1;
          return { name: SKILLS[a.skill].name, note: MASTERY_NAMES[lv as 1 | 2 | 3 | 4] ?? '', mp: mpCost(u, a.skill), desc: this.skillDesc(a.skill) };
        }
        case 'combo':
          return { name: COMBOS[a.combo].name, note: `${josa(unitOf(b, a.mate).name, '과', '와')} 함께`, desc: called(b, unitOf(b, a.mate)) ? `이름이 불린 사람이다. 함께 나서면 대답한 것이 된다` : COMBOS[a.combo].desc };
        case 'item':
          return { name: ITEMS[a.item].name, note: '', desc: ITEMS[a.item].desc };
        case 'rest':
          return { name: '쉬기', note: '', desc: '숨을 골라 마력을 조금 채운다. 한 번 더 누르면 쉰다' };
        case 'flee':
          return { name: '도망', note: '', desc: why ? '이기거나 쓰러질 때까지 싸워야 한다' : '한 번 더 누르면 달아난다. 실패할 수도 있다' };
      }
    })();
    // 겨눈 대상은 그림 위의 화살표로만 보이므로 낭독기에는 이름으로 알린다
    const target = this.aimed && !this.wide(a) && a.kind !== 'rest' && a.kind !== 'flee' ? unitOf(b, this.aimed).name : null;
    this.info.replaceChildren(
      el('p', 'info-head', el('b', '', text.name), target && el('span', 'aloud', `${target}에게`), text.note && el('span', 'info-note', text.note), !!text.mp && el('span', 'info-mp', `마력 ${text.mp}/${u.mp}`), why ? el('span', 'info-why', why) : same(a, this.action) && this.sum()),
      el('p', 'info-desc', desc ?? (this.opening && a.kind !== 'attack' ? this.guide(b, u) : null) ?? text.desc),
    );
  }

  /** 지금 알아야 할 것. 급한 것부터, 없으면 가르칠 것 */
  private guide(b: Battle, u: Unit): string | null {
    return advice(b, u, this.switches.command) ?? this.hint;
  }

  /** 사냥터의 주인을 겨누고 있는지 */
  private lordly(uid: string | null): boolean {
    const { b } = this.turn!;
    return b.boss !== null && b.units.some((x) => x.uid === uid && x.mob === b.boss);
  }

  private attackDesc(b: Battle, u: Unit): string {
    const lead = this.guide(b, u);
    if (lead) return lead;
    if (this.stance === 'counter') return '기다렸다가 맞는 순간 되받아친다';
    if (has(u, 'hide')) return '숨어 있어 이번 공격은 세 배로 들어간다';
    return (this.aimed && readStance(unitOf(b, this.aimed))) ?? '적을 눌러 때린다';
  }

  /** 설정 창에서 바꾼 것도 여기에 옮긴다 */
  drawTools(): void {
    const on = this.turn !== null;
    const t = this.keys;
    for (const b of [t.bag, t.rest, t.flee]) b.disabled = !on;
    this.away.replaceChildren(...(this.turn?.undo ? [icon('cmd_undo'), '무르기'] : [icon('cmd_flee'), '도망']));
    t.bag.setAttribute('aria-pressed', String(on && this.page === 'bag'));
    t.rest.setAttribute('aria-pressed', String(on && this.action.kind === 'rest'));
    if (!this.turn?.undo) t.flee.setAttribute('aria-pressed', String(on && this.action.kind === 'flee'));
    else t.flee.removeAttribute('aria-pressed');
    for (const key of ['command', 'auto', 'fast'] as const) t[key].setAttribute('aria-pressed', String(this.switches[key]));
  }
}
