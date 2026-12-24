import type { Dir } from '../core/types';
import type { Switches } from './BattlePanel';
import { BattlePanel, type Pointer } from './BattlePanel';
import { button, el, icon } from './dom';
import { LogView } from './LogView';
import { Minimap } from './Minimap';
import { Pad } from './Pad';
import { PartyBar } from './PartyBar';

export type Mode = 'title' | 'field' | 'battle';

export interface ShellHooks {
  onHold(dir: Dir | null): void;
  onHero(uid: string): void;
  onMenu(): void;
  onSwitch(): void;
}

/** 화면의 뼈대. 위(왼쪽)는 지도와 전투, 아래(오른쪽)는 명령판이다 */
export class Shell {
  readonly root: HTMLElement;
  readonly stageBox = el('div', 'stage-box');
  readonly party: PartyBar;
  readonly log = new LogView();
  readonly map = new Minimap();
  private readonly place = el('div', 'plate place');
  private readonly purse = el('div', 'purse-top');
  private readonly banner = el('div', { class: 'plate banner', attrs: { 'aria-hidden': 'true' } });
  private readonly fieldLog = el('div', 'record');
  private fightPanel: BattlePanel | null = null;
  private readonly fightBox = el('div', 'fight-box');
  private mode: Mode = 'title';

  constructor(private readonly hooks: ShellHooks) {
    this.party = new PartyBar((uid) => {
      if (this.mode === 'battle') this.battle.tapMate(uid);
      else this.hooks.onHero(uid);
    });
    const pad = new Pad((dir) => this.hooks.onHold(dir));
    this.root = el(
      'div',
      { class: 'shell', attrs: { 'data-mode': 'title' } },
      el('div', 'view', this.stageBox, el('div', 'over', this.place, this.purse, this.map.root, this.banner)),
      el(
        'div',
        'board',
        this.party.root,
        el('div', 'walk', pad.root, el('div', 'walk-side', this.fieldLog, el('div', 'tools', button('인물', () => this.hooks.onHero('me'), 'tool'), button('도움말', () => this.hooks.onMenu(), 'tool')))),
        this.fightBox,
      ),
    );
  }

  get battle(): BattlePanel {
    if (!this.fightPanel) throw new Error('전투 명령판이 아직 준비되지 않았습니다');
    return this.fightPanel;
  }

  /** 전투 화면이 만들어진 뒤에 명령판을 잇는다 */
  connect(pointer: Pointer, switches: Switches): void {
    this.fightPanel = new BattlePanel(this.log, this.party, pointer, switches, () => this.hooks.onSwitch());
    this.fightBox.replaceChildren(this.fightPanel.root);
  }

  setMode(m: Mode): void {
    this.mode = m;
    this.root.dataset.mode = m;
    if (m === 'battle') this.battle.watch();
    else {
      this.fieldLog.append(this.log.root);
      this.log.settle();
    }
  }

  setPlace(text: string): void {
    this.place.textContent = text;
  }

  /** 지도 위에 얹힌 이름 표시판의 오른쪽 아래 모서리. 지도 칸의 왼쪽 위에서 잰 CSS 픽셀이다 */
  plateCorner(): { x: number; y: number } {
    const box = this.stageBox.getBoundingClientRect();
    const r = this.place.getBoundingClientRect();
    return { x: r.right - box.left, y: r.bottom - box.top };
  }

  setPurse(coins: number, acorns: number): void {
    this.purse.replaceChildren(icon('it_coin'), String(coins), ...(acorns > 0 ? [icon('it_acorn'), String(acorns)] : []));
    this.purse.setAttribute('aria-label', `돈 ${coins}전, 도토리 ${acorns}개`);
  }

  /** 기술 이름 현판을 잠깐 띄운다 */
  showBanner(text: string, sub: string, ms: number): void {
    this.banner.replaceChildren(el('b', '', text), ...(sub ? [el('span', '', sub)] : []));
    for (const a of this.banner.getAnimations()) a.cancel();
    this.banner.animate([{ opacity: 1 }, { opacity: 1, offset: 0.8 }, { opacity: 0 }], { duration: ms, fill: 'forwards' });
  }
}
