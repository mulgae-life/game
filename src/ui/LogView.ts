import type { Tone } from '../core/types';
import { el } from './dom';

const KEEP = 40;

/** 화면 아래에 쌓이는 기록 */
export class LogView {
  readonly root = el('div', { class: 'log', attrs: { role: 'log', 'aria-label': '기록' } });

  add(text: string, tone: Tone = 'plain'): void {
    this.root.append(el('p', `tone-${tone}`, text));
    while (this.root.childElementCount > KEEP) this.root.firstElementChild?.remove();
    this.settle();
  }

  clear(): void {
    this.root.replaceChildren();
  }

  /** 자리를 옮기면 스크롤이 풀리므로 다시 맨 아래로 내린다 */
  settle(): void {
    this.root.scrollTop = this.root.scrollHeight;
  }
}
