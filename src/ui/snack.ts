import { el } from './dom';

let bar: HTMLElement | null = null;
let timer = 0;

/** 화면 아래에 잠깐 떠서 알리는 한 줄. 첫 화면에서도 보인다 */
export function snack(text: string, ms: number): void {
  bar?.remove();
  clearTimeout(timer);
  bar = el('p', { class: 'snack', attrs: { role: 'status' } }, text);
  document.body.append(bar);
  timer = window.setTimeout(() => bar?.remove(), ms);
}
