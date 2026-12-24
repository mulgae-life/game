import type { StatusId } from '../core/types';
import { el, icon } from './dom';
import { STATUS_ICON } from './PartyBar';

/** 주인의 체력. 숫자까지 보여 주어 마지막 싸움에서 0 하나가 지워지는 것을 볼 수 있다 */
export class BossBar {
  readonly root = el('div', { class: 'boss-bar', attrs: { hidden: '', role: 'status' } });
  private readonly name = el('b');
  private readonly digits = el('span', 'boss-digits');
  private readonly fill = el('i', 'fill');
  private readonly ghost = el('i', 'fill ghost');
  private readonly marks = el('span', 'boss-marks');
  private readonly call = el('span', { class: 'boss-call', attrs: { 'aria-hidden': 'true' } });
  private list: StatusId[] = [];
  private hp = 0;
  private maxHp = 1;

  constructor() {
    this.root.append(el('p', 'boss-top', this.name, this.marks, this.call, this.digits), el('span', 'bar bar-hp', this.ghost, this.fill));
  }

  show(name: string, hp: number, maxHp: number): void {
    this.name.textContent = name;
    this.root.hidden = false;
    this.status([]);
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

  mark(s: StatusId, on: boolean): void {
    this.status(on ? [...this.list.filter((x) => x !== s), s] : this.list.filter((x) => x !== s));
  }

  status(list: StatusId[]): void {
    this.list = list;
    this.marks.replaceChildren(...list.flatMap((s) => STATUS_ICON[s] ?? []).slice(0, 5).map((m) => icon(m)));
  }

  /** 체력 끝의 0 하나가 떨어져 나간다 */
  async dropZero(calm: boolean): Promise<void> {
    const text = String(this.hp);
    const zero = el('span', 'zero', text.slice(-1));
    this.digits.replaceChildren(text.slice(0, -1), zero);
    await zero.animate(
      calm
        ? [{ opacity: 1 }, { opacity: 0 }]
        : [
            { transform: 'none', opacity: 1 },
            { transform: 'translate(2px, -6px) rotate(8deg)', opacity: 1, offset: 0.25 },
            { transform: 'translate(-2px, 0) rotate(-14deg)', opacity: 1, offset: 0.4 },
            { transform: 'translate(10px, 90px) rotate(200deg)', opacity: 0 },
          ],
      { duration: 1500, easing: 'cubic-bezier(.5,0,.9,.6)', fill: 'forwards' },
    ).finished;
    zero.remove();
  }
}
