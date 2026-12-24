import { button, el, type Child } from './dom';

interface Options<T> {
  title: string;
  /** 창 안을 채운다. close를 부르면 창이 닫히고 그 값이 돌아온다 */
  fill: (close: (v: T) => void) => Child[];
  /** Esc나 뒤로 가기로 닫을 때의 값. 없으면 닫을 수 없는 창이다 */
  escape?: { value: T };
  cls?: string;
}

/** 창이 뜨기 전부터 연달아 누르던 것이 창의 단추를 누르지 않게 흘려보내는 시간(ms) */
const GUARD = 300;

/** 창을 하나 띄우고 닫힐 때까지 기다린다. 초점은 autofocus가 붙은 단추나 권하는 단추에 둔다 */
export function openWindow<T>(o: Options<T>): Promise<T> {
  return new Promise((ok) => {
    let done = false;
    const opened = performance.now();
    const box = el('dialog', { class: `window ${o.cls ?? ''}`, attrs: { 'aria-label': o.title } });
    const close = (v: T): void => {
      if (done || performance.now() - opened < GUARD) return;
      done = true;
      box.close();
      box.remove();
      ok(v);
    };
    box.append(el('h2', 'window-title', el('span', 'plate', o.title)), el('div', 'window-body', ...o.fill(close)));
    box.addEventListener('cancel', (e) => {
      e.preventDefault();
      if (o.escape) close(o.escape.value);
    });
    // 브라우저가 강제로 닫아도 답은 받아야 하므로 다시 연다
    box.addEventListener('close', () => {
      if (!done) box.showModal();
    });
    document.body.append(box);
    box.showModal();
    (box.querySelector<HTMLElement>('[autofocus]') ?? box.querySelector<HTMLElement>('.btn.main'))?.focus();
  });
}

export function confirmWindow(title: string, text: string, yes: string, no: string): Promise<boolean> {
  return openWindow<boolean>({
    title,
    escape: { value: false },
    fill: (close) => {
      const stay = button(no, () => close(false));
      stay.autofocus = true;
      return [el('p', '', text), el('div', 'window-foot', stay, button(yes, () => close(true), 'btn main'))];
    },
  });
}
