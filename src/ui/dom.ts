import type { Rect } from '../assets';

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

export function button(label: Child | Child[], onClick: () => void, cls = 'btn'): HTMLButtonElement {
  const b = el('button', { class: cls, attrs: { type: 'button' } }, ...(Array.isArray(label) ? label : [label]));
  b.addEventListener('click', (e) => {
    // 마우스로 누른 단추에 초점이 남으면 다음 Enter가 명령을 실행하지 않고 그 단추를 다시 누른다
    if (e.detail > 0) b.blur();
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

/** 마우스를 쓰는 기기인지. 조작 안내를 고르는 데 쓴다 */
export const hasMouse = (): boolean => matchMedia('(hover: hover) and (pointer: fine)').matches;

/** 누른 키의 이름. 한글 입력 상태에서는 key가 자모로 오기도 해서 글자는 자판 위치로 읽는다 */
export const keyOf = (e: KeyboardEvent): string => (/^Key[A-Z]$/.test(e.code) ? e.code.slice(3) : e.key).toLowerCase();

let sheet: Record<string, Rect> = {};
export const useIcons = (icons: Record<string, Rect>): void => {
  sheet = icons;
};

export function icon(name: string, cls = ''): HTMLElement {
  const r = sheet[name];
  if (!r) throw new Error(`아이콘이 없습니다: ${name}`);
  return el('i', { class: `icon ${cls}`, style: { '--x': String(r.x), '--y': String(r.y), '--w': String(r.w), '--h': String(r.h) }, attrs: { 'aria-hidden': 'true' } });
}
