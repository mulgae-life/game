import type { Dir } from '../core/types';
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
import { Pad } from './Pad';
import { PartyBar } from './PartyBar';
import { Talk, type TalkStage } from './Talk';
import { Toasts } from './Toasts';

export type Mode = 'title' | 'town' | 'field' | 'battle';

export interface ShellHooks {
  onHold(dir: Dir | null): unknown;
  onHero(uid: string): void;
  onJournal(): void;
  onMenu(): void;
  /** 지금 서 있는 곳에서 할 수 있는 일을 누름 */
  onAct(): void;
  /** 다음 할 일을 누름 */
  onGoal(): void;
  onSwitch(): void;
  talk: TalkStage;
}

/** 화면의 뼈대. 위(왼쪽)는 지도와 전투, 아래(오른쪽)는 명령판이다 */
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
  private readonly act: HTMLButtonElement;
  private readonly people: HTMLButtonElement;
  private readonly veil = el('div', { class: 'veil', attrs: { 'aria-hidden': 'true' } });
  private veiling: Animation | null = null;
  private readonly pad = new Pad((dir) => this.hooks.onHold(dir));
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
    this.act = button('', () => this.hooks.onAct(), 'btn main act-here');
    this.act.hidden = true;
    this.goal = button('', () => this.hooks.onGoal(), 'goal');
    this.people = button([keycap('I'), '인물'], () => this.hooks.onHero('me'), 'tool');
    const tools = el('div', 'tools', this.people, button([keycap('J'), '일지'], () => this.hooks.onJournal(), 'tool'), button([keycap('Esc'), '설정'], () => this.hooks.onMenu(), 'tool'));
    this.root = el(
      'div',
      { class: 'shell', attrs: { 'data-mode': 'title' } },
      el('div', 'view', this.stageBox, this.veil, el('div', 'over', this.boss.root, el('div', 'where', this.place, this.clock, this.goal), this.purse, this.map.root, this.banner, this.toasts.root, this.act, this.momentum.root, this.cheers.root, this.numeral.root, this.cutin.root)),
      el('div', 'board', this.party.root, el('div', 'walk', this.pad.root, el('div', 'walk-side', this.fieldLog, tools)), this.fightBox),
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
  }

  setMode(m: Mode): void {
    this.now = m;
    this.root.dataset.mode = m;
    this.momentum.show(m === 'battle');
    if (m !== 'battle') this.boss.hide();
    // 주인을 이긴 띠는 싸움판에만 띄운다
    if (this.banner.classList.contains('grand')) this.hush();
    this.setAct(null);
    if (m === 'battle') this.battle.watch();
    else {
      this.fieldLog.append(this.log.root);
      this.log.settle();
    }
  }

  /** 방향판을 누르고 있는 쪽 */
  get leaning(): Dir | null {
    return this.pad.held;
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

  /** 인물 창에서 볼 것이 새로 생겼으면 단추에 점을 찍는다 */
  setNews(on: boolean): void {
    this.people.classList.toggle('news', on);
    this.people.setAttribute('aria-label', on ? '인물, 새 기술이 있다' : '인물');
  }

  /** 가까이 있는 곳에서 할 수 있는 일. 없으면 단추를 감춘다 */
  setAct(text: string | null): void {
    this.act.hidden = text === null;
    if (text) this.act.replaceChildren(keycap('Enter'), text);
  }

  /** 지도 위에 얹힌 이름 표시판의 오른쪽 아래 모서리. 지도 칸의 왼쪽 위에서 잰 CSS 픽셀이다 */
  plateCorner(): { left: number; x: number; y: number } {
    const box = this.stageBox.getBoundingClientRect();
    const r = (this.boss.root.hidden ? this.place : this.boss.root).getBoundingClientRect();
    return { left: r.left - box.left, x: r.right - box.left, y: r.bottom - box.top };
  }

  /** 지난번에 잰 대화 상자가 덮는 높이 */
  private covered = 0;

  /** 대화 상자가 지도 아래쪽을 덮은 높이(CSS 픽셀). 세로 화면에서는 명령판 자리에 떠서 덮지 않는다 */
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
