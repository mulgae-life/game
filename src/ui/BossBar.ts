import type { StatusId } from '../core/types';
import { statusOf } from '../data/status';
import { el, icon } from './dom';

/** 주인의 체력. 숫자까지 보여 주어 마지막 싸움에서 0 하나가 지워지는 것을 볼 수 있다 */
export class BossBar {
  readonly root = el('div', { class: 'boss-bar', attrs: { hidden: '', role: 'status' } });
  private readonly name = el('b');
  private readonly digits = el('span', 'boss-digits');
  private readonly fill = el('i', 'fill');
  private readonly ghost = el('i', 'fill ghost');
  private readonly marks = el('span', 'boss-marks');
  /** 껍데기가 막아 줄 남은 수 */
  private readonly plates = el('span', 'boss-shell');
  private readonly call = el('span', { class: 'boss-call', attrs: { 'aria-hidden': 'true' } });
  private readonly job = el('p', { class: 'boss-mend', attrs: { hidden: '' } });
  private readonly jobShare = el('b');
  private readonly jobFill = el('i', 'fill');
  private list: StatusId[] = [];
  private hp = 0;
  private maxHp = 1;

  constructor() {
    this.job.append('운영자가 고치는 중', el('span', 'bar', this.jobFill), this.jobShare);
    this.root.append(el('p', 'boss-top', this.name, this.plates, this.marks, this.call, this.digits), el('span', 'bar bar-hp', this.ghost, this.fill), this.job);
  }

  /** 운영자가 0을 고친 만큼. 다 고쳤거나 고칠 일이 없으면 null */
  mend(share: number | null): void {
    this.job.hidden = share === null;
    const text = `${Math.round((share ?? 0) * 100)}%`;
    this.jobFill.style.width = text;
    this.jobShare.textContent = text;
  }

  /** 싸우다 이름이 바뀌는 왕이 있다 */
  title(name: string): void {
    if (this.name.textContent !== name) this.name.textContent = name;
  }

  show(name: string, hp: number, maxHp: number): void {
    this.title(name);
    this.root.hidden = false;
    this.status([]);
    this.shell(0);
    this.mend(null);
    this.ghost.style.width = '100%';
    this.set(hp, maxHp);
  }

  hide(): void {
    this.root.hidden = true;
  }

  set(hp: number, maxHp = this.maxHp): void {
    this.hp = hp;
    this.maxHp = maxHp;
    const share = `${Math.max(0, Math.min(100, (hp / maxHp) * 100))}%`;
    this.fill.style.width = share;
    this.ghost.style.width = share;
    this.digits.replaceChildren(String(hp));
  }

  /** 기술 이름을 막대 안에 잠깐 띄운다. 따로 띄우면 그 아래의 피해 숫자와 예고를 가린다 */
  shout(text: string, sub: string, ms: number): void {
    this.call.replaceChildren(el('b', '', text), ...(sub ? [el('span', '', sub)] : []));
    for (const a of this.call.getAnimations()) a.cancel();
    this.call.animate([{ opacity: 1, filter: 'brightness(1.8)' }, { opacity: 1, filter: 'none', offset: 0.2 }, { opacity: 1, offset: 0.8 }, { opacity: 0 }], { duration: ms, fill: 'forwards' });
  }

  shell(left: number): void {
    this.plates.replaceChildren(...Array.from({ length: left }, () => el('i')));
    if (left > 0) this.plates.setAttribute('aria-label', `껍데기 ${left}겹`);
    else this.plates.removeAttribute('aria-label');
  }

  mark(s: StatusId, on: boolean): void {
    this.status(on ? [...this.list.filter((x) => x !== s), s] : this.list.filter((x) => x !== s));
  }

  status(list: StatusId[]): void {
    this.list = list;
    this.marks.replaceChildren(...list.flatMap((s) => statusOf(s).icon ?? []).slice(0, 5).map((m) => icon(m)));
  }

  /**
   * 체력 끝의 0 하나가 떨어져 나간다. 숫자를 화면 가운데로 크게 옮겨 보이고, 떨어진 0은 to에 부딪혀 깨진다.
   * to는 화면 왼쪽 위에서 잰 CSS 픽셀, beat는 소리와 흔들림을 맡는다
   */
  async dropZero(calm: boolean, to: { x: number; y: number }, beat: (what: 'loose' | 'hit') => void): Promise<void> {
    const over = this.root.parentElement!;
    const text = String(this.hp);
    const rest = el('b', '', text.slice(0, -1));
    const zero = el('b', 'zero', text.slice(-1));
    const big = el('div', { class: 'zero-big', attrs: { 'aria-hidden': 'true' } }, rest, zero);
    const veil = el('i', 'zero-veil');
    over.append(veil, big);
    const box = over.getBoundingClientRect();
    const small = this.digits.getBoundingClientRect();
    this.digits.style.visibility = 'hidden';
    const play = (e: Element, frames: Keyframe[], duration: number, easing = 'ease-out'): Promise<unknown> => e.animate(frames, { duration, easing, fill: 'forwards' }).finished;
    void play(veil, [{ opacity: 0 }, { opacity: 0.65 }], 300);
    if (calm) {
      await play(big, [{ opacity: 0 }, { opacity: 1 }], 300);
      await pause(700);
      beat('hit');
      await play(zero, [{ opacity: 1 }, { opacity: 0 }], 900);
      await pause(500);
      await play(big, [{ opacity: 1 }, { opacity: 0 }], 300);
    } else {
      const place = big.getBoundingClientRect();
      const home = `translate(${small.left + small.width / 2 - place.left - place.width / 2}px, ${small.top + small.height / 2 - place.top - place.height / 2}px) scale(0.25)`;
      await play(big, [{ transform: home }, { transform: 'none' }], 420, 'cubic-bezier(.2,.8,.3,1.1)');
      await pause(620);
      beat('loose');
      await play(zero, [0, 9, -7, 11, -12, 16].map((deg) => ({ transform: `rotate(${deg}deg)` })), 520, 'linear');
      const from = zero.getBoundingClientRect();
      const dx = box.left + to.x - from.left - from.width / 2;
      const dy = box.top + to.y - from.top - from.height / 2;
      await play(zero, [{ transform: 'rotate(16deg)' }, { transform: `translate(${dx * 0.35}px, ${Math.min(-18, dy * 0.2 - 30)}px) rotate(60deg)`, offset: 0.35 }, { transform: `translate(${dx}px, ${dy}px) rotate(260deg)` }], 560, 'ease-in');
      zero.style.visibility = 'hidden';
      beat('hit');
      void play(veil, [{ opacity: 0.65 }, { opacity: 0.25 }], 160);
      this.shatter(over, to);
      await play(rest, [{ filter: 'brightness(1)', transform: 'none' }, { filter: 'brightness(3) sepia(1)', transform: 'scale(1.12)', offset: 0.3 }, { filter: 'brightness(1)', transform: 'none' }], 520);
      await pause(420);
      await play(big, [{ transform: 'none', opacity: 1 }, { transform: home, opacity: 1, offset: 0.9 }, { transform: home, opacity: 0 }], 380, 'ease-in');
    }
    this.digits.style.visibility = '';
    this.digits.textContent = rest.textContent;
    big.remove();
    await play(veil, [{ opacity: getComputedStyle(veil).opacity }, { opacity: 0 }], 240);
    veil.remove();
  }

  /** 깨진 0의 조각이 사방으로 튄다 */
  private shatter(over: HTMLElement, at: { x: number; y: number }): void {
    for (let i = 0; i < 12; i++) {
      const s = el('i', { class: 'shard', style: { left: `${at.x}px`, top: `${at.y}px` } });
      over.append(s);
      const turn = (i / 12) * Math.PI * 2;
      const far = 44 + (i % 3) * 26;
      s.animate([{ transform: 'none', opacity: 1 }, { transform: `translate(${Math.cos(turn) * far}px, ${Math.sin(turn) * far + 40}px)`, opacity: 0 }], { duration: 620 + (i % 4) * 90, easing: 'cubic-bezier(.1,.7,.6,1)' }).finished.then(() => s.remove(), () => undefined);
    }
  }
}

const pause = (ms: number): Promise<void> => new Promise((ok) => setTimeout(ok, ms));
