import type { Wish } from '../core/run';
import type { Dir } from '../core/types';
import { wishDef } from '../data/wishes';
import type { Plate } from '../scale';
import type { Switches } from './BattlePanel';
import { BattlePanel, type Pointer } from './BattlePanel';
import { BossBar } from './BossBar';
import { Cheers } from './Cheers';
import { CutIn } from './CutIn';
import { button, el, icon, keycap } from './dom';
import { dots } from './dress';
import { LogView } from './LogView';
import { Minimap } from './Minimap';
import { Momentum } from './Momentum';
import { Numeral } from './Numeral';
import { PartyBar } from './PartyBar';
import { Stick } from './Stick';
import { Talk, type TalkStage } from './Talk';
import { Toasts } from './Toasts';
import { digits, jeon } from './words';

export type Mode = 'title' | 'town' | 'field' | 'battle';

/** 판이 화면의 끝에서 떨어지는 도트. shell.css의 --left와 같다 */
const EDGE = 8;

export interface ShellHooks {
  onHold(dir: Dir | null): unknown;
  /** 지도의 한 점을 손가락으로 누름. 지도 칸의 왼쪽 위에서 잰 CSS 픽셀 */
  onTap(x: number, y: number): void;
  onHero(uid: string): void;
  /** 전투에 들고 갈 기술을 고르러 감 */
  onSkills(): void;
  onJournal(): void;
  onMenu(): void;
  /** 작은 지도를 누름 */
  onMap(): void;
  /** 싸우다가 정보를 봄 */
  onInfo(): void;
  /** 지금 서 있는 곳에서 할 수 있는 일을 누름 */
  onAct(): void;
  /** 다음 할 일을 누름 */
  onGoal(): void;
  onSwitch(): void;
  /** 걸을 때 위쪽에 얹힌 판들의 크기가 바뀜 */
  onCover(): void;
  talk: TalkStage;
}

/** 화면의 뼈대. 걸을 때는 지도가 화면을 다 쓰고 그 위에 작은 판을 띄운다. 싸울 때는 아래에 명령판이 붙는다 */
export class Shell {
  readonly root: HTMLElement;
  readonly stageBox = el('div', 'stage-box');
  readonly party: PartyBar;
  readonly log = new LogView();
  readonly map = new Minimap();
  readonly boss = new BossBar();
  readonly momentum: Momentum;
  readonly toasts = new Toasts();
  readonly cutin = new CutIn();
  readonly cheers = new Cheers();
  readonly numeral = new Numeral();
  readonly talk: Talk;
  private readonly place = el('div', 'plate place');
  private readonly clock = el('p', 'clock');
  private readonly goal: HTMLButtonElement;
  private readonly purse = el('div', 'purse-top');
  private readonly banner = el('div', { class: 'plate banner', attrs: { 'aria-hidden': 'true' } });
  private readonly fieldLog = el('div', 'record');
  /** 걸을 때 일행이 놓이는 왼쪽 위 */
  private readonly crew = el('div', 'crew');
  /** 싸울 때의 맨 윗줄. 주인의 체력이나 턴 수, 켜고 끄는 단추가 놓인다 */
  private readonly roof = el('div', 'roof', this.boss.root);
  /** 걸을 때 어디이고 며칠째인지 놓이는 오른쪽 위 */
  private readonly where = el('div', 'where');
  /** 싸울 때 일행이 놓이는 명령판 */
  private readonly board: HTMLElement;
  private readonly act: HTMLButtonElement;
  private readonly menu: HTMLElement;
  private readonly skills: HTMLButtonElement;
  private readonly veil = el('div', { class: 'veil', attrs: { 'aria-hidden': 'true' } });
  private veiling: Animation | null = null;
  private readonly stick: Stick;
  private fightPanel: BattlePanel | null = null;
  private readonly fightBox = el('div', 'fight-box');
  private now: Mode = 'title';

  constructor(private readonly hooks: ShellHooks) {
    this.party = new PartyBar((uid) => {
      if (this.now === 'battle') this.battle.tapMate(uid);
      else this.hooks.onHero(uid);
    });
    this.momentum = new Momentum(() => this.battle.callCombo());
    this.talk = new Talk(hooks.talk);
    this.talk.root.append(this.numeral.paper);
    this.stick = new Stick(this.stageBox, {
      hold: (dir) => this.hooks.onHold(dir),
      tap: (x, y) => this.hooks.onTap(x, y),
      ready: () => (this.now === 'town' || this.now === 'field') && !this.talk.open,
    });
    this.act = button('', () => this.hooks.onAct(), 'act-here');
    this.act.hidden = true;
    this.goal = button('', () => this.hooks.onGoal(), 'goal');
    const tile = (key: string, pic: string, name: string, go: () => void): HTMLButtonElement => button([keycap(key), icon(pic), el('span', '', name)], go, 'tile');
    this.skills = tile('K', 'mn_skill', '기술', () => this.hooks.onSkills());
    this.menu = el('nav', { class: 'menu', attrs: { 'aria-label': '메뉴' } }, tile('I', 'mn_hero', '인물', () => this.hooks.onHero('me')), this.skills, tile('J', 'book', '일지', () => this.hooks.onJournal()), tile('Esc', 'mn_gear', '설정', () => this.hooks.onMenu()));
    this.crew.append(this.party.root, this.goal);
    const map = button(this.map.root, () => this.hooks.onMap(), 'map-look');
    map.setAttribute('aria-label', '지도를 크게 본다');
    map.dataset.sound = 'none';
    this.where.append(this.place, this.clock, this.purse, map);
    this.board = el('div', 'board', this.fightBox);
    this.root = el(
      'div',
      { class: 'shell', attrs: { 'data-mode': 'title' } },
      el(
        'div', 'view', this.stageBox, this.veil,
        el(
          'div', 'over',
          el(
            'div', 'hud',
            el('div', 'hud-top', this.crew, this.where),
            el('div', 'hud-foot', this.stick.root, el('div', 'hud-side', this.act, this.menu), this.fieldLog),
          ),
          this.roof, this.banner, this.momentum.root, this.cheers.root, this.numeral.root, this.toasts.root, this.cutin.root,
        ),
      ),
      this.board,
      this.talk.root,
    );
    this.above = [this.party.root, this.goal, this.place, this.clock, this.purse, map];
    const box = new ResizeObserver(() => {
      // 싸우는 동안에는 판들이 다른 자리로 간다. 지난번 자리를 남겨 두어 돌아왔을 때 지도가 튀지 않게 한다
      if (this.now === 'battle') return;
      this.covers = this.spread(this.above);
      this.hooks.onCover();
    });
    for (const x of [this.stageBox, ...this.above]) box.observe(x);
    // 대화 중에는 지도를 눌러도 다음 말로 넘어간다
    this.stageBox.addEventListener('click', () => this.talk.tap());
  }

  get mode(): Mode {
    return this.now;
  }

  get battle(): BattlePanel {
    if (!this.fightPanel) throw new Error('전투 명령판이 아직 준비되지 않았습니다');
    return this.fightPanel;
  }

  /** 전투 화면이 만들어진 뒤에 명령판을 잇는다 */
  connect(pointer: Pointer, switches: Switches): void {
    this.fightPanel = new BattlePanel(this.log, this.party, this.momentum, pointer, switches, () => this.hooks.onSwitch(), () => this.hooks.onInfo());
    this.fightBox.replaceChildren(this.fightPanel.root);
    this.roof.append(this.fightPanel.modes);
  }

  setMode(m: Mode): void {
    this.now = m;
    this.root.dataset.mode = m;
    this.momentum.show(m === 'battle');
    if (m !== 'battle') this.boss.hide();
    // 주인을 이긴 띠는 싸움판에만 띄운다. 보이지 않게만 두면 크로미엄이 대화 상자를 뒤집은 자리의 지도를 다시 비운다
    if (this.banner.classList.contains('grand')) {
      this.hush();
      this.banner.classList.remove('grand');
      this.banner.replaceChildren();
    }
    this.setAct(null);
    if (m === 'battle') {
      this.board.prepend(this.party.root);
      this.boss.root.after(this.place);
      this.battle.watch();
    } else {
      this.crew.prepend(this.party.root);
      this.where.prepend(this.place);
      this.fieldLog.append(this.log.root);
      this.log.settle();
    }
  }

  /** 스틱을 밀고 있는 쪽 */
  get leaning(): Dir | null {
    return this.stick.held;
  }

  /** 그림 아래쪽에서 떠 있는 단추가 덮는 높이(CSS 픽셀). 그 밑에 사람이 숨지 않게 한다 */
  footRoom(): number {
    const floating = this.now === 'battle' ? this.battle.tools : this.menu;
    return Math.max(0, this.stageBox.getBoundingClientRect().bottom - floating.getBoundingClientRect().top);
  }

  setPlace(text: string): void {
    this.place.textContent = text;
  }

  get placeName(): string {
    return this.place.textContent ?? '';
  }

  /** 이야기 속 날과 모인 사람 수 */
  setDay(day: string, heads: number): void {
    this.clock.replaceChildren(day, el('span', 'folks', icon('ui_user'), `${digits(heads)}명`));
  }

  setGoal(text: string): void {
    this.goal.textContent = text;
  }

  /** 아직 끼워 보지 않은 새 기술이 있으면 단추에 점을 찍는다 */
  setNews(on: boolean): void {
    this.skills.classList.toggle('news', on);
    this.skills.setAttribute('aria-label', on ? '기술, 새 기술이 있다' : '기술');
  }

  /** 가까이 있는 곳에서 할 수 있는 일. 없으면 단추를 감춘다 */
  setAct(text: string | null): void {
    this.act.hidden = text === null;
    if (text) this.act.replaceChildren(keycap('Enter'), text);
  }

  /** 싸움터 위쪽에 얹힌 판들 */
  plates(): Plate[] {
    return this.spread([this.boss.root.hidden ? this.place : this.boss.root, this.battle.modes]);
  }

  /** 그 판들과 기술 이름 띠. 띠는 곧 다시 뜨므로 사라진 뒤에도 마지막 자리를 비워 둔다. 주인을 이긴 큰 띠는 싸움이 끝난 뒤의 것이라 뺀다 */
  signs(): Plate[] {
    const called = this.boss.root.hidden && this.banner.childElementCount > 0 && !this.banner.classList.contains('grand');
    return [...this.plates(), ...(called ? this.spread([this.banner]) : [])];
  }

  /** 카메라 구멍이 왼쪽 판을 밀어낸 폭(CSS 픽셀). 구멍이 없으면 판은 끝에서 EDGE만큼만 떨어진다 */
  notch(): number {
    return Math.max(0, this.plates()[0]!.left - dots(EDGE));
  }

  /** 걸을 때 위쪽에 얹힌 판들. 걸음마다 다시 재지 않게 크기가 바뀔 때 재어 둔다 */
  private readonly above: readonly HTMLElement[];
  private covers: readonly Plate[] = [];
  lids(): readonly Plate[] {
    return this.covers;
  }

  /** 위쪽 판이 지도를 덮은 높이(CSS 픽셀). 대화하는 동안 판을 감추는 낮은 화면에서는 0 */
  headCover(): number {
    return getComputedStyle(this.crew).visibility === 'hidden' ? 0 : Math.max(0, ...this.covers.map((p) => p.bottom));
  }

  /** 밑에 주인이 선 판을 옅게 한다. 차례는 lids와 같다 */
  thin(under: readonly boolean[]): void {
    this.above.forEach((x, i) => x.classList.toggle('thin', under[i] === true));
  }

  /** 지도나 싸움터의 왼쪽 위에서 잰 자리(CSS 픽셀) */
  private spread(list: readonly HTMLElement[]): Plate[] {
    const box = this.stageBox.getBoundingClientRect();
    return list.map((x) => {
      const r = x.getBoundingClientRect();
      return { left: r.left - box.left, right: r.right - box.left, bottom: r.bottom - box.top };
    });
  }

  /** 지난번에 잰 대화 상자가 덮는 높이 */
  private covered = 0;

  /** 대화 상자가 지도 아래쪽을 덮은 높이(CSS 픽셀). 세로 화면에서 싸울 때는 명령판 자리에 떠서 덮지 않는다 */
  talkCover(): number {
    if (!this.talk.open) return 0;
    const box = this.stageBox.getBoundingClientRect();
    const r = this.talk.root.getBoundingClientRect();
    this.covered = r.left < box.right && r.bottom > box.top ? Math.max(0, box.bottom - r.top) : 0;
    return this.covered;
  }

  /** 대화 상자가 열리면 덮을 높이. 닫혀 있으면 지난번 것으로 어림한다 */
  talkRoom(): number {
    return this.talk.open ? this.talkCover() : this.covered;
  }

  /** 돈과 도토리, 돌탑에 빈 소원이 남은 수 */
  setPurse(coins: number, acorns: number, wish: Wish | null): void {
    const held: [string, number][] = [['it_acorn', acorns], ...(wish ? [[wishDef(wish.kind).icon, wish.left] as [string, number]] : [])];
    this.purse.replaceChildren(icon('it_coin'), digits(coins), ...held.filter(([, n]) => n > 0).map(([pic, n]) => el('span', 'held', icon(pic), String(n))));
    this.purse.setAttribute('aria-label', `돈 ${jeon(coins)}, 도토리 ${acorns}개${wish ? `, 돌탑의 소원 ${wish.left}번` : ''}`);
  }

  /** 기술 이름을 잠깐 띄운다. 주인과 싸우는 동안에는 체력 막대 안에 나온다 */
  showBanner(text: string, sub: string, ms: number, grand = false): void {
    if (!this.boss.root.hidden) {
      this.boss.shout(text, sub, ms);
      return;
    }
    this.banner.replaceChildren(el('b', '', text), ...(sub ? [el('span', '', sub)] : []));
    this.banner.classList.toggle('grand', grand);
    this.hush();
    // 같은 줄에 있는 장소 이름과 주머니는 띠가 떠 있는 동안 비켜 준다. 주인을 이긴 띠에는 켜고 끄는 단추도 비킨다
    this.root.classList.add('called');
    this.root.classList.toggle('acclaim', grand);
    if (!grand) this.settle();
    this.banner.animate([{ opacity: 1 }, { opacity: 1, offset: 0.8 }, { opacity: 0 }], { duration: ms, fill: 'forwards' }).finished.then(() => this.root.classList.remove('called', 'acclaim'), () => undefined);
  }

  /** 켜고 끄는 단추를 가리지 않는 자리에 띠를 놓는다. 가운데가 겹치면 장소 이름이 비켜 준 왼쪽으로, 거기도 좁으면 단추 아랫줄로 간다 */
  private settle(): void {
    const m = this.battle.modes.getBoundingClientRect();
    /** 아주 좁은 화면에서는 단추가 둘째 줄에 있어 띠가 첫 줄에 그대로 들어간다 */
    const free = (): boolean => {
      const b = this.banner.getBoundingClientRect();
      return m.width === 0 || b.right <= m.left || b.bottom <= m.top;
    };
    this.banner.style.setProperty('--under', `${m.bottom - this.stageBox.getBoundingClientRect().top}px`);
    this.banner.dataset.spot = 'middle';
    for (const spot of ['left', 'below']) if (!free()) this.banner.dataset.spot = spot;
  }

  /** 떠 있던 띠를 거둔다 */
  private hush(): void {
    for (const a of this.banner.getAnimations()) a.cancel();
    this.root.classList.remove('called', 'acclaim');
  }

  /** 마지막 밤에는 할 일과 주머니를 치우고 날만 남긴다 */
  setLast(on: boolean): void {
    this.root.classList.toggle('last', on);
    if (on) this.toasts.clear();
  }

  /** 이야기 속 어둠. 지도와 명령판을 함께 덮는다 */
  setDark(on: boolean, ms = on ? 1200 : 900): void {
    this.root.classList.toggle('dark', on);
    void this.cover(on, ms);
  }

  /** 지도를 검게 덮거나 걷는다 */
  async cover(on: boolean, ms = 500): Promise<void> {
    const from = getComputedStyle(this.veil).opacity;
    // 앞의 움직임이 남아 있으면 새 움직임이 끝난 뒤 다시 드러나 깜빡인다
    this.veiling?.finish();
    this.veiling = null;
    this.veil.style.opacity = on ? '1' : '0';
    if (ms === 0) return;
    this.veiling = this.veil.animate([{ opacity: from }, { opacity: on ? 1 : 0 }], { duration: ms });
    await this.veiling.finished;
  }
}
