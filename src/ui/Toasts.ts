import { el, icon } from './dom';

interface Toast {
  icon: string;
  title: string;
  text: string;
}

/** 새 기록이나 새 물건을 위에서 잠깐 알린다. 겹치면 차례로 보여 준다 */
export class Toasts {
  readonly root = el('div', { class: 'toasts', attrs: { 'aria-live': 'polite' } });
  private readonly queue: Toast[] = [];
  private busy = false;

  add(t: Toast): void {
    this.queue.push(t);
    if (!this.busy) void this.next();
  }

  clear(): void {
    this.queue.length = 0;
    this.root.replaceChildren();
  }

  private async next(): Promise<void> {
    const t = this.queue.shift();
    if (!t) return;
    this.busy = true;
    const box = el('div', 'toast', icon(t.icon), el('div', '', el('b', '', t.title), el('p', '', t.text)));
    this.root.replaceChildren(box);
    await box.animate([{ transform: 'translateY(-120%)' }, { transform: 'none', offset: 0.1 }, { transform: 'none', offset: 0.9 }, { transform: 'translateY(-120%)' }], { duration: 2800 }).finished;
    box.remove();
    this.busy = false;
    void this.next();
  }
}
