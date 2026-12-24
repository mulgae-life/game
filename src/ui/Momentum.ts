import { button, el } from './dom';

/** 일행이 함께 쌓는 기세. 가득 차면 합격기 단추가 된다 */
export class Momentum {
  readonly root: HTMLElement;
  private readonly fill = el('i', 'fill');
  private readonly call: HTMLButtonElement;
  private value = 0;

  constructor(onCall: () => void) {
    this.call = button('합격기', onCall, 'combo-call');
    this.call.hidden = true;
    this.root = el('div', { class: 'momentum', attrs: { hidden: '' } }, this.call, el('span', { class: 'momentum-bar', attrs: { role: 'img', 'aria-label': '기세' } }, this.fill));
  }

  show(on: boolean): void {
    this.root.hidden = !on;
    if (!on) this.call.hidden = true;
  }

  /** 새로 가득 찼으면 true */
  set(value: number): boolean {
    const filled = value >= 100 && this.value < 100;
    this.value = value;
    this.fill.style.width = `${Math.min(100, value)}%`;
    this.root.classList.toggle('full', value >= 100);
    return filled;
  }

  /** 지금 명령하는 사람이 합격기를 쓸 수 있을 때만 단추를 띄운다 */
  offer(on: boolean, pressed = false): void {
    this.call.hidden = !on;
    this.call.setAttribute('aria-pressed', String(pressed));
  }
}
