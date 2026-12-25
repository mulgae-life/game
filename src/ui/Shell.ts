import type { Dir } from '../core/types';
import type { Plate } from '../scale';
import type { Switches } from './BattlePanel';
import { BattlePanel, type Pointer } from './BattlePanel';
import { BossBar } from './BossBar';
import { Cheers } from './Cheers';
import { CutIn } from './CutIn';
import { button, el, icon, keycap } from './dom';
import { LogView } from './LogView';
import { Minimap } from './Minimap';
import { Momentum } from './Momentum';
import { Numeral } from './Numeral';
import { PartyBar } from './PartyBar';
import { Stick } from './Stick';
import { Talk, type TalkStage } from './Talk';
import { Toasts } from './Toasts';

export type Mode = 'title' | 'town' | 'field' | 'battle';

export interface ShellHooks {
  onHold(dir: Dir | null): unknown;
  /** 지도의 한 점을 손가락으로 누름. 지도 칸의 왼쪽 위에서 잰 CSS 픽셀 */
  onTap(x: number, y: number): void;
  onHero(uid: string): void;
  /** 전투에 들고 갈 기술을 고르러 감 */
  onSkills(): void;
  onJournal(): void;
  onMenu(): void;
  /** 지금 서 있는 곳에서 할 수 있는 일을 누름 */
  onAct(): void;
  /** 다음 할 일을 누름 */
  onGoal(): void;
  onSwitch(): void;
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
  /** 걸을 때 어디이고 몇 시인지 놓이는 오른쪽 위 */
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
    this.where.append(this.place, this.clock, this.purse, this.map.root);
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
    this.fightPanel = new BattlePanel(this.log, this.party, this.momentum, pointer, switches, () => this.hooks.onSwitch());
    this.fightBox.replaceChildren(this.fightPanel.root);
    this.roof.append(this.fightPanel.modes);
  }

  setMode(m: Mode): void {
    this.now = m;
    this.root.dataset.mode = m;
    this.momentum.show(m === 'battle');
    if (m !== 'battle') this.boss.hide();
    // 주인을 이긴 띠는 싸움판에만 띄운다
    if (this.banner.classList.contains('grand')) this.hush();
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

  /** 이야기 속 시각과 접속자 수 */
  setClock(clock: string, online: number): void {
    this.clock.replaceChildren(el('span', '', clock), icon('ui_user'), el('span', '', `${online.toLocaleString('ko-KR')}명`));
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

  /** 싸움터 위쪽에 얹힌 판들. 싸움터의 왼쪽 위에서 잰 CSS 픽셀이다 */
  plates(): Plate[] {
    const box = this.stageBox.getBoundingClientRect();
    return [this.boss.root.hidden ? this.place : this.boss.root, this.battle.modes].map((x) => {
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

  setPurse(coins: number, acorns: number): void {
    this.purse.replaceChildren(icon('it_coin'), String(coins), ...(acorns > 0 ? [el('span', 'acorns', icon('it_acorn'), String(acorns))] : []));
    this.purse.setAttribute('aria-label', `돈 ${coins}전, 도토리 ${acorns}개`);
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
    // 같은 줄에 있는 장소 이름과 주머니는 띠가 떠 있는 동안 비켜 준다
    this.root.classList.add('called');
    this.banner.animate([{ opacity: 1 }, { opacity: 1, offset: 0.8 }, { opacity: 0 }], { duration: ms, fill: 'forwards' }).finished.then(() => this.root.classList.remove('called'), () => undefined);
  }

  /** 떠 있던 띠를 거둔다 */
  private hush(): void {
    for (const a of this.banner.getAnimations()) a.cancel();
    this.root.classList.remove('called');
  }

  /** 마지막 밤에는 할 일과 주머니를 치우고 시각만 남긴다 */
  setLast(on: boolean): void {
    this.root.classList.toggle('last', on);
    if (on) this.toasts.clear();
  }

  /** 이야기 속 어둠. 지도와 명령판을 함께 덮는다 */
  setDark(on: boolean): void {
    this.root.classList.toggle('dark', on);
    void this.cover(on, on ? 1200 : 900);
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
