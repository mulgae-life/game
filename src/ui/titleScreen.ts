import { assetUrl } from '../assets';
import type { Run } from '../core/run';
import { onlineOf } from '../core/story';
import { titleOf } from '../core/party';
import { button, el, roam } from './dom';
import { TitleArt } from './TitleArt';
import { digits } from './words';

export type TitlePick = { kind: 'resume'; slot: number } | { kind: 'new' } | { kind: 'slots' } | { kind: 'settings' } | { kind: 'help' };

/** 첫 화면. 고를 때마다 pick을 부르고, 게임으로 넘어가면 close로 걷는다 */
export class TitleScreen {
  readonly root: HTMLElement;
  private readonly art: TitleArt;
  private readonly logo = el('img', { class: 'title-logo', attrs: { src: assetUrl('title_logo.png'), alt: '섭종전야' } });
  private readonly note = el('p', 'title-note');
  private readonly warn = el('p', 'title-warn');
  private readonly menu = el('nav', { class: 'title-menu', attrs: { 'aria-label': '시작' } });
  private readonly sizer: ResizeObserver;
  private timer = 0;
  /** 이야기 속 종료까지 남은 시간(초) */
  private left = 6 * 3600 - 1;

  constructor(calm: boolean, private readonly pick: (p: TitlePick) => void) {
    this.art = new TitleArt(calm);
    // 그림만으로는 무슨 게임인지 알 수 없는 낭독기 이용자와 검색 로봇에게 페이지의 소개를 읽어 준다
    const about = el('p', 'aloud', document.querySelector<HTMLMetaElement>('meta[name="description"]')?.content);
    this.root = el('section', { class: 'title', attrs: { 'aria-label': '첫 화면' } }, this.art.root, el('div', 'title-head', el('h1', '', this.logo), about, this.note, this.warn), this.menu);
    roam(this.root);
    this.sizer = new ResizeObserver(() => this.fit());
  }

  /** 저장된 판에 맞춰 단추를 놓는다. recent는 마지막으로 하던 칸, warn은 저장에 관해 알릴 것 */
  open(parent: HTMLElement, saves: (Run | null)[], recent: number | null, warn: string): void {
    this.warn.textContent = warn;
    // 마지막으로 하던 캐릭터를 지웠으면 남은 것 가운데 앞의 것을 권한다
    const at = recent !== null && saves[recent] ? recent : saves.findIndex((s) => s !== null);
    const run = saves[at] ?? null;
    const small = (label: string, kind: 'slots' | 'settings' | 'help' | 'new'): HTMLButtonElement => button(label, () => this.pick({ kind }), 'btn');
    const go = run
      ? button([el('span', '', '이어서 한다'), el('small', '', `${run.party[0]!.name}, ${titleOf(run.party[0]!, run.flags)} ${run.party[0]!.level}레벨`)], () => this.pick({ kind: 'resume', slot: at }), 'btn main go')
      : button('접속한다', () => this.pick({ kind: 'new' }), 'btn main go');
    this.menu.replaceChildren(go, small(run ? '캐릭터' : '설명서', run ? 'slots' : 'help'), small('설정', 'settings'));
    parent.append(this.root);
    this.sizer.observe(this.root);
    this.fit();
    this.art.start();
    this.tick(saves);
    clearInterval(this.timer);
    this.timer = window.setInterval(() => this.tick(saves), 1000);
    go.focus({ preventScroll: true });
  }

  /** 결말을 본 적이 있으면 서버는 더 닫히지 않는다 */
  private tick(saves: (Run | null)[]): void {
    const free = saves.filter((s): s is Run => s !== null && s.loop > 0);
    if (free.length > 0) {
      this.note.textContent = `버들 서버 접속자 ${digits(Math.max(...free.map(onlineOf)))}명`;
      return;
    }
    this.left = Math.max(1, this.left - 1);
    const two = (n: number): string => String(Math.floor(n)).padStart(2, '0');
    this.note.replaceChildren('버들 서버 종료까지 ', el('b', '', `${two(this.left / 3600)}:${two((this.left / 60) % 60)}:${two(this.left % 60)}`));
  }

  private fit(): void {
    const { clientWidth: w, clientHeight: h } = this.root;
    if (w === 0 || h === 0) return;
    const { logo } = this.art.fit(w, h, h - this.menu.offsetTop);
    this.logo.style.width = `${logo.w}px`;
    this.logo.style.height = `${logo.h}px`;
    const head = this.note.parentElement!;
    // 눕힌 휴대폰의 카메라 구멍과 주소창 없이 열었을 때의 시계를 비켜 선다
    head.style.left = logo.corner ? `max(${logo.x}px, calc(env(safe-area-inset-left) + 6px))` : `${logo.x}px`;
    head.style.top = `max(${logo.y}px, calc(env(safe-area-inset-top) + 6px))`;
    head.style.width = `${logo.w}px`;
    this.root.classList.toggle('corner', logo.corner);
  }

  close(): void {
    this.sizer.disconnect();
    clearInterval(this.timer);
    this.art.stop();
    this.root.remove();
  }
}
