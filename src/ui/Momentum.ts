import { button, el, keycap } from './dom';

/** 일행이 함께 쌓는 기세. 가득 차면 합격기 단추가 된다 */
export class Momentum {
  readonly root: HTMLElement;
  private readonly fill = el('i', 'fill');
  private readonly call: HTMLButtonElement;
  private readonly label = el('span', '', '합격기');
  private value = 0;

  constructor(onCall: () => void) {
    this.call = button([keycap('C'), this.label], onCall, 'combo-call');
    this.call.hidden = true;
    this.root = el('div', { class: 'momentum', attrs: { hidden: '' } }, this.call, el('div', { class: 'momentum-gauge', attrs: { role: 'img', 'aria-label': '기세' } }, el('small', '', '기세'), el('span', 'momentum-bar', this.fill)));
  }

  show(on: boolean): void {
    this.root.hidden = !on;
    if (!on) this.offer(false);
  }

  /** 새로 가득 찼으면 true */
  set(value: number): boolean {
    const filled = value >= 100 && this.value < 100;
    this.value = value;
    this.fill.style.width = `${Math.min(100, value)}%`;
    this.root.classList.toggle('full', value >= 100);
    return filled;
  }

  /** 지금 명령하는 사람이 합격기를 쓸 수 있을 때만 단추를 띄운다. picked면 고른 합격기로 나서는 단추가 된다 */
  offer(on: boolean, picked = false): void {
    this.call.hidden = !on;
    this.root.classList.toggle('ready', on);
    this.label.textContent = picked ? '나선다!' : '합격기';
    this.call.classList.toggle('go', picked);
  }
}
