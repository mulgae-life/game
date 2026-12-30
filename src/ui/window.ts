import { button, el, keyOf, roam, uiSound, type Child } from './dom';

interface Options<T> {
  title: string;
  /** 창 안을 채운다. close를 부르면 창이 닫히고 그 값이 돌아온다 */
  fill: (close: (v: T) => void) => Child[];
  /** 귀퉁이의 단추, 창 바깥, Esc, 뒤로 가기로 닫을 때의 값. 없으면 닫을 수 없는 창이다 */
  escape?: { value: T; /** 이 동안에는 닫지 않는다 */ held?: () => boolean };
  cls?: string;
  /** 여는 소리. 적지 않으면 창 여는 소리가 난다 */
  sound?: string | null;
  /** 단추가 창을 닫기 전에 되돌리기 어려운 일을 벌인다. 연달아 누르던 것이 단추에 닿지 않게 한다 */
  firm?: boolean;
  /** 이 창을 여는 글쇠들. 한 번 더 누르면 닫힌다 */
  keys?: readonly string[];
}

/** 창이 뜨기 전부터 연달아 누르던 것이 창의 단추를 누르지 않게 흘려보내는 시간(ms) */
const GUARD = 300;

/** 글을 굴리는 글쇠와 굴린 뒤의 자리. 한 번에 보이는 높이의 이만큼씩 간다 */
const [PAGE, LINE] = [0.85, 0.15];
const ROLL: Partial<Record<string, (b: HTMLElement) => number>> = {
  PageDown: (b) => b.scrollTop + b.clientHeight * PAGE,
  PageUp: (b) => b.scrollTop - b.clientHeight * PAGE,
  ArrowDown: (b) => b.scrollTop + b.clientHeight * LINE,
  ArrowUp: (b) => b.scrollTop - b.clientHeight * LINE,
  Home: () => 0,
  End: (b) => b.scrollHeight,
};

/** 이만큼까지는 아래가 잘려도 여백뿐이라 글이 가려지지 않는다(px) */
const MARGIN = 6;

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
    const leave = (): void => {
      if (!o.escape || o.escape.held?.()) return;
      uiSound('close');
      close(o.escape.value);
    };
    const body = el('div', 'window-body', ...o.fill(close));
    box.append(el('h2', 'window-title', el('span', 'plate', o.title)), body);
    box.classList.toggle('footed', body.lastElementChild?.matches('.window-foot') === true);
    if (o.escape) {
      box.append(shutButton(leave));
      leaveOutside(box, leave);
    }
    // 아래에 내용이 더 있으면 맨 아래에 표시가 뜬다
    const hint = (): void => void box.classList.toggle('more', body.scrollHeight - body.scrollTop - body.clientHeight > MARGIN);
    body.addEventListener('scroll', hint, { passive: true });
    new MutationObserver(hint).observe(body, { childList: true, subtree: true });
    new ResizeObserver(hint).observe(body);
    box.addEventListener('cancel', (e) => {
      e.preventDefault();
      leave();
    });
    box.addEventListener('keydown', (e) => {
      if (e.repeat || !o.keys?.includes(keyOf(e))) return;
      // 창이 닫힌 뒤에 지도가 같은 글쇠를 받아 다시 열지 않게 한다
      e.stopPropagation();
      leave();
    });
    if (o.firm) box.addEventListener('click', (e) => performance.now() - opened < GUARD && (e.preventDefault(), e.stopPropagation()), true);
    roam(box);
    // 초점이 글 안에 있으면 브라우저가 굴리지만, 닫는 단추처럼 글 밖에 있으면 아무 일도 하지 않는다
    box.addEventListener('keydown', (e) => {
      const to = ROLL[e.key];
      if (!to || e.defaultPrevented || body.contains(e.target as Node)) return;
      e.preventDefault();
      body.scrollTop = to(body);
    });
    // 브라우저가 강제로 닫아도 답은 받아야 하므로 다시 연다
    box.addEventListener('close', () => {
      if (!done) box.showModal();
    });
    document.body.append(box);
    box.showModal();
    if (o.sound !== null) uiSound(o.sound ?? 'open');
    ((o.firm ? [] : ['[autofocus]', '.btn.main', '.window-shut']).map((q) => box.querySelector<HTMLElement>(q)).find((x) => x) ?? box).focus({ preventScroll: true });
    // 권하는 단추가 아래쪽에 있어도 창은 맨 위부터 보인다. 브라우저는 autofocus가 붙은 단추까지 굴려 놓는다
    body.scrollTop = 0;
  });
}

/** 창의 귀퉁이에 놓는 닫는 단추 */
function shutButton(leave: () => void): HTMLButtonElement {
  const b = button('', leave, 'window-shut');
  b.setAttribute('aria-label', '닫는다');
  b.dataset.sound = 'none';
  return b;
}

/** 창 바깥을 누르면 닫는다. 글을 쓰다가 자판을 내리려고 누른 것은 닫지 않는다 */
function leaveOutside(box: HTMLDialogElement, leave: () => void): void {
  let from = false;
  const outside = (e: MouseEvent): boolean => {
    const r = box.getBoundingClientRect();
    return e.target === box && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom);
  };
  box.addEventListener('pointerdown', (e) => (from = outside(e) && !box.querySelector(':is(input, textarea):focus')));
  box.addEventListener('click', (e) => from && outside(e) && leave());
}

/** 맨 위에 뜬 창에 닫아 달라고 한다. 닫을 수 없는 창이면 그대로 있다. 떠 있는 창이 없으면 false */
export function dismissTop(): boolean {
  const top = [...document.querySelectorAll('dialog[open]')].at(-1);
  top?.dispatchEvent(new Event('cancel', { cancelable: true }));
  return top !== undefined;
}

/** 창 맨 아래에서 창을 닫으며 하는 대답. 그저 닫기만 하는 창에는 두지 않는다. 권하는 단추가 따로 있는 창에서는 main을 끈다 */
export function closeFoot(close: () => void, label: string, main = true): HTMLElement {
  const b = button(label, close, main ? 'btn main' : 'btn');
  b.dataset.sound = 'close';
  return el('div', 'window-foot', b);
}

/** 창 안의 한 줄에 결과나 안 되는 까닭을 적는다. 낮은 화면에서는 아래의 단추 줄에 가려 있으므로 보이는 데까지 굴린다 */
export function tell(line: HTMLElement, text: string, bad: boolean): void {
  line.textContent = text;
  line.classList.toggle('bad', bad);
  if (text) line.scrollIntoView({ block: 'center' });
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
