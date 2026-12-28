import { el } from './dom';
import { digits } from './words';

/** 크게 띄우는 숫자. 마지막 싸움에 모인 사람 수와 자정까지 남은 초 */
export class Numeral {
  /** 화면 한가운데에서 오르는 사람 수 */
  readonly root = el('div', { class: 'numeral', attrs: { hidden: '', 'aria-hidden': 'true' } });
  /** 자정까지 남은 초를 한지에 먹으로 찍은 것. 외치는 사람들을 가리지 않게 비어 있는 대화 상자에 나온다 */
  readonly paper = el('div', { class: 'talk-stamp', attrs: { hidden: '', 'aria-hidden': 'true' } });
  private readonly digits = el('b');
  private readonly inked = el('b');
  private readonly note = el('span');
  private act = 0;
  calm = false;

  constructor() {
    this.root.append(this.digits, this.note);
    this.paper.append(el('span', '', '자정까지'), this.inked);
  }

  hide(): void {
    this.act += 1;
    this.root.hidden = true;
    this.paper.hidden = true;
  }

  /** from에서 to까지 세어 올리고 stay(ms) 동안 둔다. note는 다 오른 뒤에 뜬다 */
  async climb(from: number, to: number, note: string, stay: number): Promise<void> {
    const act = ++this.act;
    const ms = this.calm ? 0 : 900;
    this.root.hidden = false;
    this.note.textContent = '명이 모였다';
    const start = performance.now();
    for (let t = 0; t < 1; ) {
      t = ms === 0 ? 1 : Math.min(1, (performance.now() - start) / ms);
      this.digits.textContent = digits(Math.round(from + (to - from) * (1 - (1 - t) ** 3)));
      if (t < 1) await new Promise(requestAnimationFrame);
      if (act !== this.act) return;
    }
    if (note) this.note.textContent = note;
    this.pound(this.digits, 1.35);
    await new Promise((ok) => setTimeout(ok, stay));
    if (act !== this.act) return;
    await this.root.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 260 }).finished;
    if (act === this.act) this.root.hidden = true;
  }

  /** 숫자 하나를 쿵 찍는다. 다음 숫자가 올 때까지 남아 있다 */
  stamp(n: number): void {
    this.paper.hidden = false;
    this.inked.textContent = String(n);
    this.pound(this.inked, 2.2);
  }

  private pound(d: HTMLElement, from: number): void {
    if (!this.calm) d.animate([{ transform: `scale(${from})`, opacity: 0.2 }, { transform: 'scale(0.94)', opacity: 1, offset: 0.6 }, { transform: 'none', opacity: 1 }], { duration: 240, easing: 'ease-out' });
  }
}
