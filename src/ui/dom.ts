import { ATLAS, assetUrl, type Piece } from '../assets';
import type { Room } from '../scale';
import { seat } from './dress';

export type Child = Node | string | number | null | undefined | false;

interface Props {
  class?: string;
  attrs?: Record<string, string>;
  /** CSS 변수와 속성 */
  style?: Record<string, string>;
}

/** 바로 뒤에 조사가 붙는 글자 */
const TAILS = ['%', '’', '”'];
/** 앞 글자와 뒤의 조사를 붙들어 두는, 보이지 않는 글자 */
const GLUE = '\u2060';
/**
 * 조사를 놓치는 글자. 크로미엄은 keep-all을 걸어도 이런 글자 뒤에서 줄을 바꾼다.
 * 그러지 않는 브라우저에 GLUE를 넣으면 그 하나 때문에 원래 글꼴을 통째로 받기도 하므로, 한 번 재어 보고 정한다
 */
let loose: string[] | null = null;
function findLoose(): string[] {
  const p = document.createElement('p');
  p.style.cssText = 'position:absolute;width:0;margin:0;line-height:10px;word-break:keep-all;overflow-wrap:normal;visibility:hidden';
  document.body.append(p);
  const out = TAILS.filter((c) => {
    // 숫자 뒤에서는 줄이 바뀌지 않아 한글로 잰다
    p.textContent = `다${c}가`;
    return p.offsetHeight > 10;
  });
  p.remove();
  return out;
}
const whole = (text: string): string => (TAILS.some((c) => text.includes(c)) ? (loose ??= findLoose()).reduce((t, c) => t.replaceAll(c, c + GLUE), text) : text);

export function el<K extends keyof HTMLElementTagNameMap>(tag: K, props: Props | string = {}, ...children: Child[]): HTMLElementTagNameMap[K] {
  const p = typeof props === 'string' ? { class: props } : props;
  const node = document.createElement(tag);
  if (p.class) node.className = p.class;
  for (const [k, v] of Object.entries(p.attrs ?? {})) node.setAttribute(k, v);
  for (const [k, v] of Object.entries(p.style ?? {})) node.style.setProperty(k, v);
  for (const c of children) if (c !== null && c !== undefined && c !== false) node.append(typeof c === 'object' ? c : whole(String(c)));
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

/** 창의 탭 하나. name은 그림만 있거나 덧붙일 말이 있을 때 낭독기에 알리는 이름이다 */
export function tab(face: Child | Child[], on: boolean, go: () => void, { cls = 'tab', name }: { cls?: string; name?: string } = {}): HTMLButtonElement {
  const b = button(face, go, cls);
  b.dataset.sound = 'move';
  b.setAttribute('role', 'tab');
  b.setAttribute('aria-selected', String(on));
  if (name) b.setAttribute('aria-label', name);
  return b;
}

/** 여럿이 늘어선 같은 단추를 낭독기가 가려 읽게, 무엇에 대한 단추인지를 이름 앞에 붙인다 */
export function about<T extends HTMLElement>(of: string, b: T): T {
  b.setAttribute('aria-label', `${of}, ${b.textContent}`);
  return b;
}

/** 창 안을 다시 그려도 키보드 초점이 같은 순서의 단추에 남게 한다. 그 자리에 누를 단추가 없으면 창이 받는다 */
export function keepFocus(draw: () => void): void {
  const now = document.activeElement;
  const box = now?.closest('dialog');
  const i = box ? [...box.querySelectorAll('button')].findIndex((b) => b === now) : -1;
  draw();
  if (!box || i < 0) return;
  box.querySelectorAll('button')[i]?.focus();
  if (!box.contains(document.activeElement)) box.focus({ preventScroll: true });
}

/** 단추에 새기는 글쇠. 자판과 마우스를 쓰는 화면에서만 보인다 */
export const keycap = (name: string): HTMLElement => el('kbd', { attrs: { 'aria-hidden': 'true' } }, name);

/** 위나 아래에서 가장 가까운 줄의 단추 가운데 옆으로 가장 덜 비켜난 것 */
function across(all: HTMLElement[], from: HTMLElement, down: boolean): HTMLElement | undefined {
  const a = from.getBoundingClientRect();
  const gap = (r: DOMRect): number => (down ? r.top - a.bottom : a.top - r.bottom);
  const mid = (r: DOMRect): number => r.left + r.width / 2;
  // 같은 줄에서 높이만 조금 다른 단추는 위아래로 치지 않는다
  const spots = all.map((b) => ({ b, r: b.getBoundingClientRect() })).filter(({ b, r }) => b !== from && gap(r) > -Math.min(a.height, r.height) / 2);
  const first = spots.reduce((p, c) => (gap(c.r) < gap(p.r) ? c : p), spots[0]!);
  return spots.filter(({ r }) => gap(r) < gap(first.r) + first.r.height / 2).sort((p, c) => Math.abs(mid(p.r) - mid(a)) - Math.abs(mid(c.r) - mid(a)))[0]?.b;
}

/** 방향키로 초점을 옮긴다. 좌우는 앞뒤 단추로, 위아래는 눈에 보이는 자리로 간다. 저마다 방향키를 쓰는 것은 먼저 처리하고 막아 둔다 */
export function roam(box: HTMLElement): void {
  box.dataset.roam = '';
  box.tabIndex = -1;
  box.addEventListener('keydown', (e) => {
    const step = e.key === 'ArrowDown' || e.key === 'ArrowRight' ? 1 : e.key === 'ArrowUp' || e.key === 'ArrowLeft' ? -1 : 0;
    if (step === 0 || e.defaultPrevented || e.target instanceof HTMLInputElement) return;
    const all = [...box.querySelectorAll('button')].filter((b) => !b.disabled && b.offsetParent !== null);
    // 단추가 하나뿐인 창에서는 방향키가 글을 굴린다
    if (all.length < 2) return;
    const i = all.indexOf(document.activeElement as HTMLButtonElement);
    // 아직 고른 단추가 없으면 아래로는 첫 단추, 위로는 끝 단추부터다
    const to = i >= 0 && (e.key === 'ArrowDown' || e.key === 'ArrowUp') ? across(all, all[i]!, step > 0) : all[i < 0 ? (step > 0 ? 0 : all.length - 1) : (i + step + all.length) % all.length];
    // 그쪽에 더는 단추가 없으면 글을 굴린다
    if (!to) return;
    e.preventDefault();
    to.focus();
  });
}

/** 마우스를 쓰는 기기인지. 조작 안내를 고르는 데 쓴다 */
export const hasMouse = (): boolean => matchMedia('(hover: hover) and (pointer: fine)').matches;

/** 누른 키의 이름. 한글 입력 상태에서는 key가 자모로 오기도 해서 글자는 자판 위치로 읽는다 */
export const keyOf = (e: KeyboardEvent): string => (e.code.startsWith('Key') ? e.code.slice('Key'.length) : e.key).toLowerCase();

/** 그림 한 장에서 한 조각을 오려 세운다. wide는 그림 전체의 너비, room은 내주는 자리(도트) */
export function cutOut(r: Piece, wide: number, cls: string, room?: Room): HTMLElement {
  const e = el('i', {
    class: `piece ${cls}`, attrs: { 'aria-hidden': 'true' },
    style: { '--x': String(r.x), '--y': String(r.y), '--w': String(r.w), '--h': String(r.h), '--sheet-w': String(wide), 'background-image': `url(${assetUrl(`${r.sheet}.png`)})` },
  });
  if (room) seat(e, r.w, r.h, room);
  return e;
}
function piece(kind: 'icons' | 'props', name: string, cls: string, room?: Room): HTMLElement {
  const r = ATLAS[kind][name];
  if (!r) throw new Error(`그림이 없습니다: ${kind} ${name}`);
  return cutOut(r, ATLAS.sheetWidth[r.sheet]!, cls, room);
}
export const icon = (name: string, cls = ''): HTMLElement => piece('icons', name, `icon ${cls}`);
/** 사냥터와 마을에 놓인 것 */
export const thing = (name: string, room: Room): HTMLElement => piece('props', name, 'thing', room);
