import { button, el, keyOf, roam, uiSound, type Child } from './dom';

interface Options<T> {
  title: string;
  /** 창 안을 채운다. close를 부르면 창이 닫히고 그 값이 돌아온다 */
  fill: (close: (v: T) => void) => Child[];
  /** Esc나 뒤로 가기로 닫을 때의 값. 없으면 닫을 수 없는 창이다 */
  escape?: { value: T };
  cls?: string;
  /** 여는 소리. 적지 않으면 창 여는 소리가 난다 */
  sound?: string | null;
  /** 이 창을 여는 글쇠. 한 번 더 누르면 닫힌다 */
  key?: string;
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
    const body = el('div', 'window-body', ...o.fill(close));
    box.append(el('h2', 'window-title', el('span', 'plate', o.title)), body);
    // 아래에 내용이 더 있으면 닫는 단추 위에 표시가 뜬다
    const hint = (): void => void box.classList.toggle('more', body.scrollHeight - body.scrollTop - body.clientHeight > 12);
    body.addEventListener('scroll', hint, { passive: true });
    new MutationObserver(hint).observe(body, { childList: true, subtree: true });
    new ResizeObserver(hint).observe(body);
    const leave = (): void => {
      if (!o.escape) return;
      uiSound('close');
      close(o.escape.value);
    };
    box.addEventListener('cancel', (e) => {
      e.preventDefault();
      leave();
    });
    box.addEventListener('keydown', (e) => {
      if (!o.key || e.repeat || keyOf(e) !== o.key) return;
      // 창이 닫힌 뒤에 지도가 같은 글쇠를 받아 다시 열지 않게 한다
      e.stopPropagation();
      leave();
    });
    roam(box);
    // 브라우저가 강제로 닫아도 답은 받아야 하므로 다시 연다
    box.addEventListener('close', () => {
      if (!done) box.showModal();
    });
    document.body.append(box);
    box.showModal();
    if (o.sound !== null) uiSound(o.sound ?? 'open');
    (box.querySelector<HTMLElement>('[autofocus]') ?? box.querySelector<HTMLElement>('.btn.main'))?.focus();
  });
}

/** 창 맨 아래의 닫는 단추 */
export function closeFoot(close: () => void, label = '닫는다'): HTMLElement {
  const b = button(label, close, 'btn main');
  b.dataset.sound = 'close';
  return el('div', 'window-foot', b);
}

/** 이 창에서는 더 이어 갈 수 없을 때. 다시 여는 것 말고는 닫을 길이 없다 */
export function haltWindow(title: string, text: string): Promise<never> {
  return openWindow<never>({
    title,
    fill: () => [el('p', '', text), el('div', 'window-foot', button('다시 연다', () => location.reload(), 'btn main'))],
  });
}

/** risky는 되돌릴 수 없는 일. 그만두는 쪽을 권한다 */
export function confirmWindow(title: string, text: string, yes: string, no: string, risky = false): Promise<boolean> {
  return openWindow<boolean>({
    title,
    escape: { value: false },
    fill: (close) => {
      const stay = button(no, () => close(false), risky ? 'btn main' : 'btn');
      stay.autofocus = true;
      stay.dataset.sound = 'cancel';
      return [el('p', '', text), el('div', 'window-foot', stay, button(yes, () => close(true), risky ? 'btn' : 'btn main'))];
    },
  });
}
