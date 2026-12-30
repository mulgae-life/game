import { assetUrl } from '../assets';
import { placeOf, type Run } from '../core/run';
import { dayOf } from '../core/story';
import { titleOf } from '../core/party';
import { button, el, roam } from './dom';
import { TitleArt } from './TitleArt';
import { TITLE } from './words';

export type TitlePick = { kind: 'resume'; slot: number } | { kind: 'new' } | { kind: 'slots' } | { kind: 'settings' } | { kind: 'help' } | { kind: 'sign' };

/** 첫 화면에 놓을 것 */
export interface TitleView {
  saves: (Run | null)[];
  /** 이어서 할 칸. 없으면 null */
  at: number | null;
  /** 저장에 관해 조심할 것 */
  warn: string;
  /** 조심할 것이 없을 때 적는, 저장이 어디에 남는지 */
  kept: string;
  /** 큰 단추 아래나 곁에 차례대로 놓는 작은 단추 */
  small: Small[];
}
const SMALL = { slots: '캐릭터', sign: '로그인', help: '설명서', settings: '설정' } as const;
type Small = keyof typeof SMALL;

/** 첫 화면. 고를 때마다 pick을 부르고, 게임으로 넘어가면 close로 걷는다 */
export class TitleScreen {
  readonly root: HTMLElement;
  private readonly art: TitleArt;
  private readonly logo = el('img', { class: 'title-logo', attrs: { src: assetUrl('title_logo.png'), alt: TITLE } });
  private readonly note = el('p', 'title-note');
  private readonly warn = el('p', 'title-warn');
  private readonly menu = el('nav', { class: 'title-menu', attrs: { 'aria-label': '시작' } });
  private readonly sizer: ResizeObserver;
  private say = '';

  constructor(calm: boolean, private readonly pick: (p: TitlePick) => void) {
    this.art = new TitleArt(calm);
    // 그림만으로는 무슨 게임인지 알 수 없는 낭독기를 쓰는 사람과 검색 로봇에게 페이지의 소개를 읽어 준다
    const about = el('p', 'aloud', document.querySelector<HTMLMetaElement>('meta[name="description"]')?.content);
    this.root = el('section', { class: 'title', attrs: { 'aria-label': '첫 화면' } }, this.art.root, el('div', 'title-head', el('h1', '', this.logo), about, this.note, this.warn), this.menu);
    roam(this.root);
    this.sizer = new ResizeObserver(() => this.fit());
  }

  open(parent: HTMLElement, view: TitleView): void {
    parent.append(this.root);
    this.show(view);
    this.sizer.observe(this.root);
    this.fit();
    this.art.start();
  }

  /** 저장된 판에 맞춰 단추를 놓는다. 다시 놓을 때는 초점이 있던 자리에 그대로 둔다 */
  show({ saves, at, warn, kept, small }: TitleView): void {
    this.warn.textContent = warn || kept;
    this.warn.classList.toggle('calm', !warn);
    const held = [...this.menu.children].findIndex((b) => b === document.activeElement);
    const fresh = this.menu.childElementCount === 0;
    const run = at === null ? null : saves[at]!;
    const go = run
      ? button([el('span', '', '이어서 한다'), el('small', '', `${run.party[0]!.name}, ${titleOf(run.party[0]!, run.flags)} ${run.party[0]!.level}레벨`)], () => this.pick({ kind: 'resume', slot: at! }), 'btn main go')
      : button('시작한다', () => this.pick({ kind: 'new' }), 'btn main go');
    this.menu.replaceChildren(go, ...small.map((kind) => button(SMALL[kind], () => this.pick({ kind }), 'btn')));
    this.menu.style.setProperty('--small', String(small.length));
    this.say = run ? `${placeOf(run)}, ${dayOf(run)}` : '섣달그믐이 백 일째 끝나지 않는다';
    this.note.textContent = this.say;
    this.fit();
    if (fresh || held >= 0) (this.menu.children[Math.max(0, held)] as HTMLElement).focus({ preventScroll: true });
  }

  /** 서버의 답을 기다리는 동안 무엇을 하는지 알린다. 다 기다렸으면 null */
  wait(what: string | null): void {
    // 첫 화면을 열 때 적는 글까지 낭독기가 따로 읽지 않게 기다리는 동안에만 켠다
    this.note.ariaLive = what === null ? 'off' : 'polite';
    this.note.textContent = what ?? this.say;
  }

  fit(): void {
    const { clientWidth: w, clientHeight: h } = this.root;
    if (w === 0 || h === 0) return;
    const { logo, room } = this.art.fit(w, h, h - this.menu.offsetTop);
    this.logo.style.width = `${logo.w}px`;
    this.logo.style.height = `${logo.h}px`;
    const head = this.note.parentElement!;
    // 눕힌 휴대폰의 카메라 구멍과 주소창 없이 열었을 때의 시계를 비켜 선다
    head.style.left = logo.corner ? `max(${logo.x}px, calc(env(safe-area-inset-left) + 6px))` : '0';
    head.style.top = `max(${logo.y}px, calc(env(safe-area-inset-top) + 6px))`;
    head.style.width = `${room}px`;
    this.root.classList.toggle('corner', logo.corner);
  }

  close(): void {
    this.sizer.disconnect();
    this.art.stop();
    this.root.remove();
  }
}
