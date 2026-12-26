import { stack } from '../fonts';
import { chrome, dotFor, dotUnder, type Room } from '../scale';
import type { Settings } from '../settings';

const root = (): HTMLElement => document.documentElement;
const FACES = ['--ff', '--ff-s', '--ff-l'];
const density = (): number => window.devicePixelRatio || 1;
/** 화소 밀도만 바뀌면 알린다. 배율이 다른 모니터로 창을 옮기면 크기는 그대로라 resize가 오지 않는다 */
export function onDensity(fn: () => void): void {
  const again = (): void => {
    fn();
    onDensity(fn);
  };
  window.matchMedia(`(resolution: ${density()}dppx)`).addEventListener('change', again, { once: true });
}
/** 창틀 도트 하나의 크기(px) */
let unit = 1;

/** 도트와 글자의 크기, 스틱의 자리를 화면과 설정에 맞춘다. 스타일시트는 여기서 정한 변수만 쓴다 */
export function dress(s: Pick<Settings, 'big' | 'righty'>): void {
  const c = chrome(window.innerWidth, window.innerHeight, density(), s.big);
  unit = c.unit;
  const vars: Record<string, string> = { '--u': `${c.unit}px`, '--pic': `${c.pic}px`, '--grip': `${c.grip}px` };
  for (const [tail, face] of [['', c.body], ['-s', c.small], ['-l', c.large]] as const) {
    vars[`--ff${tail}`] = stack(face.family);
    vars[`--fs${tail}`] = `${face.size}px`;
  }
  for (const [k, v] of Object.entries(vars)) root().style.setProperty(k, v);
  root().classList.toggle('righty', s.righty);
}

/** 창틀 도트 n개의 크기(px) */
export const dots = (n: number): number => n * unit;
/** 도트 크기가 w×h인 그림을 자리(px)에 맞춰 그릴 도트의 크기(px) */
export const dotIn = (w: number, h: number, room: Room): number => dotFor(w, h, room, density());
/** 창 안에 세우는 그림의 도트를 정한다. 창틀의 도트로 그리다가 자리(도트)보다 크면 줄인다 */
export function seat(e: HTMLElement, w: number, h: number, room: Room): void {
  const dot = Math.min(unit, dotUnder(w, h, { w: dots(room.w), h: dots(room.h) }, density()));
  // 창을 편 채 화면의 크기를 바꿔도 창틀과 함께 자란다
  e.style.setProperty('--s', `calc(${dot / unit} * var(--u))`);
  // 도트가 기기 픽셀에 맞지 않을 만큼 줄면 선이 끊기므로 부드럽게 그린다
  const per = dot * density();
  if (Math.abs(per - Math.round(per)) > 0.01) e.style.imageRendering = 'auto';
}

/** 지금 화면의 글자 크기(px) */
export const textSize = (kind: '--fs' | '--fs-s'): number => parseFloat(root().style.getPropertyValue(kind));

/** 지금 화면의 글자에 쓰는 글꼴 */
export const facesInUse = (): string[] => FACES.map((k) => root().style.getPropertyValue(k).split(',')[0]!);
