import type { ClassId, Dress } from '../core/types';
import { el } from './dom';
import { bust } from './sprite';

/** 연출에 얼굴을 비추는 사람 */
export interface Star {
  cls: ClassId;
  rank: Dress;
}

/** 지도 위를 크게 가로지르는 연출. 합격기의 두 얼굴과 주인의 이름 */
export class CutIn {
  readonly root = el('div', { class: 'cutin', attrs: { hidden: '', 'aria-hidden': 'true' } });
  calm = false;

  async combo(one: Star, two: Star, name: string, fast: boolean): Promise<void> {
    const left = el('div', 'band left', el('i', 'rush'), bust(one.cls, 'angry', one.rank));
    const right = el('div', 'band right', el('i', 'rush'), bust(two.cls, 'angry', two.rank));
    const title = el('b', 'cutin-name', name);
    this.root.dataset.kind = 'combo';
    this.root.replaceChildren(left, right, title);
    const ms = fast ? 620 : 1050;
    const slide = (box: HTMLElement, from: string): Animation =>
      box.animate(this.calm ? [{ opacity: 0 }, { opacity: 1, offset: 0.15 }, { opacity: 1, offset: 0.85 }, { opacity: 0 }] : [{ transform: `translateX(${from})`, easing: 'cubic-bezier(.1,.9,.3,1)' }, { transform: 'none', offset: 0.24 }, { transform: 'none', offset: 0.84, easing: 'ease-in' }, { transform: `translateX(${from})` }], { duration: ms });
    await this.stage([
      slide(left, '-110%'), slide(right, '110%'),
      title.animate([{ opacity: 0, transform: this.calm ? 'none' : 'scale(2.2)' }, { opacity: 0, transform: this.calm ? 'none' : 'scale(2.2)', offset: 0.16 }, { opacity: 1, transform: 'none', offset: 0.28 }, { opacity: 1, offset: 0.84 }, { opacity: 0 }], { duration: ms }),
    ]);
  }

  /** 주인이 나타날 때의 이름표 */
  async lord(name: string, title: string): Promise<void> {
    this.root.dataset.kind = 'lord';
    const card = el('div', 'lord-card', el('p', 'lord-title', title), el('p', 'lord-name', name));
    this.root.replaceChildren(el('i', 'lid top'), el('i', 'lid bottom'), card);
    const ms = 1900;
    const lids = [...this.root.querySelectorAll('.lid')].map((x) => x.animate([{ transform: 'scaleY(0)', easing: 'ease-out' }, { transform: 'none', offset: 0.14 }, { transform: 'none', offset: 0.88 }, { transform: 'scaleY(0)' }], { duration: ms }));
    await this.stage([...lids, card.animate([{ opacity: 0, letterSpacing: '0.6em' }, { opacity: 0, letterSpacing: '0.6em', offset: 0.1 }, { opacity: 1, letterSpacing: '0.12em', offset: 0.4 }, { opacity: 1, letterSpacing: '0.08em', offset: 0.88 }, { opacity: 0, letterSpacing: '0.08em' }], { duration: ms })]);
  }

  private async stage(list: Animation[]): Promise<void> {
    this.root.hidden = false;
    await Promise.all(list.map((a) => a.finished));
    this.root.hidden = true;
    this.root.replaceChildren();
  }
}
