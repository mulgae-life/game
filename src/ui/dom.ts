import { ATLAS, assetUrl } from '../assets';

export type Child = Node | string | number | null | undefined | false;

interface Props {
  class?: string;
  attrs?: Record<string, string>;
  /** CSS 변수와 속성 */
  style?: Record<string, string>;
}

export function el<K extends keyof HTMLElementTagNameMap>(tag: K, props: Props | string = {}, ...children: Child[]): HTMLElementTagNameMap[K] {
  const p = typeof props === 'string' ? { class: props } : props;
  const node = document.createElement(tag);
  if (p.class) node.className = p.class;
  for (const [k, v] of Object.entries(p.attrs ?? {})) node.setAttribute(k, v);
  for (const [k, v] of Object.entries(p.style ?? {})) node.style.setProperty(k, v);
  for (const c of children) if (c !== null && c !== undefined && c !== false) node.append(typeof c === 'number' ? String(c) : c);
  return node;
}

/** 창과 단추가 내는 소리. 소리 쪽이 끼워 넣는다 */
let play: (name: string) => void = () => {};
export const uiSound = (name: string): void => play(name);
export const onUiSound = (fn: typeof play): void => void (play = fn);

export function button(label: Child | Child[], onClick: () => void, cls = 'btn'): HTMLButtonElement {
  const b = el('button', { class: cls, attrs: { type: 'button' } }, ...(Array.isArray(label) ? label : [label]));
  b.addEventListener('click', (e) => {
    // 마우스로 누른 단추에 초점이 남으면 다음 Enter가 명령을 실행하지 않고 그 단추를 다시 누른다.
    // 초점은 그 단추가 든 창에 돌려주어 창을 닫는 글쇠와 방향키가 계속 듣게 한다
    if (e.detail > 0) {
      b.blur();
      b.closest<HTMLElement>('[data-roam]')?.focus({ preventScroll: true });
    }
    // 저마다 다른 소리를 내는 단추는 data-sound에 이름을 적는다. none이면 소리를 스스로 낸다
    if (b.dataset.sound !== 'none') play(b.dataset.sound ?? 'ok');
    onClick();
  });
  return b;
}

/** 창 안을 다시 그려도 키보드 초점이 같은 순서의 단추에 남게 한다 */
export function keepFocus(draw: () => void): void {
  const now = document.activeElement;
  const box = now?.closest('dialog');
  const i = box ? [...box.querySelectorAll('button')].findIndex((b) => b === now) : -1;
  draw();
  box?.querySelectorAll('button')[i]?.focus();
}

/** 단추에 새기는 글쇠. 자판과 마우스를 쓰는 화면에서만 보인다 */
export const keycap = (name: string): HTMLElement => el('kbd', { attrs: { 'aria-hidden': 'true' } }, name);

/** 방향키를 누르면 앞뒤 단추로 초점을 옮긴다. 저마다 방향키를 쓰는 것은 먼저 처리하고 막아 둔다 */
export function roam(box: HTMLElement): void {
  box.dataset.roam = '';
  box.tabIndex = -1;
  box.addEventListener('keydown', (e) => {
    const step = e.key === 'ArrowDown' || e.key === 'ArrowRight' ? 1 : e.key === 'ArrowUp' || e.key === 'ArrowLeft' ? -1 : 0;
    if (step === 0 || e.defaultPrevented || e.target instanceof HTMLInputElement) return;
    const all = [...box.querySelectorAll('button')].filter((b) => !b.disabled && b.offsetParent !== null);
    // 단추가 하나뿐인 창에서는 방향키가 글을 굴린다
    if (all.length < 2) return;
    e.preventDefault();
    const i = all.indexOf(document.activeElement as HTMLButtonElement);
    // 아직 고른 단추가 없으면 아래로는 첫 단추, 위로는 끝 단추부터다
    all[i < 0 ? (step > 0 ? 0 : all.length - 1) : (i + step + all.length) % all.length]!.focus();
  });
}

/** 마우스를 쓰는 기기인지. 조작 안내를 고르는 데 쓴다 */
export const hasMouse = (): boolean => matchMedia('(hover: hover) and (pointer: fine)').matches;

/** 누른 키의 이름. 한글 입력 상태에서는 key가 자모로 오기도 해서 글자는 자판 위치로 읽는다 */
export const keyOf = (e: KeyboardEvent): string => (e.code.startsWith('Key') ? e.code.slice('Key'.length) : e.key).toLowerCase();

export function icon(name: string, cls = ''): HTMLElement {
  const r = ATLAS.icons[name];
  if (!r) throw new Error(`아이콘이 없습니다: ${name}`);
  return el('i', {
    class: `icon ${cls}`, attrs: { 'aria-hidden': 'true' },
    style: { '--x': String(r.x), '--y': String(r.y), '--w': String(r.w), '--h': String(r.h), '--sheet-w': String(ATLAS.iconWidth[r.sheet]), 'background-image': `url(${assetUrl(`${r.sheet}.png`)})` },
  });
}
