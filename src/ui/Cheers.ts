import { el } from './dom';

/** 한꺼번에 보이는 줄 수. 넘치면 오래된 것부터 밀려난다 */
const LINES = 6;
const STAY = 5200;

/** 모두에게 외치는 말과 접속 알림. 옛 게임의 대화 줄처럼 화면 아래쪽에 쌓였다가 사라진다 */
export class Cheers {
  readonly root = el('div', { class: 'cheers', attrs: { 'aria-live': 'polite' } });

  /** name이 없으면 서버가 알리는 말이다 */
  add(text: string, name = ''): void {
    const line = el('p', name ? '' : 'server', name && el('b', '', name), text);
    this.root.append(line);
    while (this.root.childElementCount > LINES) this.root.firstElementChild!.remove();
    // 밀려나거나 치워진 줄은 끝까지 기다리지 않는다
    line.animate([{ opacity: 0, transform: 'translateX(-10px)' }, { opacity: 1, transform: 'none', offset: 0.03 }, { opacity: 1, offset: 0.92 }, { opacity: 0 }], { duration: STAY }).finished.then(() => line.remove(), () => undefined);
  }

  clear(): void {
    this.root.replaceChildren();
  }
}
