import { stack } from '../fonts';
import { chrome } from '../scale';
import type { Settings } from '../settings';

const root = document.documentElement;
const FACES = ['--ff', '--ff-s', '--ff-l'];

/** 도트와 글자의 크기, 스틱의 자리를 화면과 설정에 맞춘다. 스타일시트는 여기서 정한 변수만 쓴다 */
export function dress(s: Pick<Settings, 'big' | 'righty'>): void {
  const c = chrome(window.innerWidth, window.innerHeight, window.devicePixelRatio || 1, s.big);
  const vars: Record<string, string> = { '--u': `${c.unit}px`, '--pic': `${c.pic}px`, '--grip': `${c.grip}px` };
  for (const [tail, face] of [['', c.body], ['-s', c.small], ['-l', c.large]] as const) {
    vars[`--ff${tail}`] = stack(face.family);
    vars[`--fs${tail}`] = `${face.size}px`;
  }
  for (const [k, v] of Object.entries(vars)) root.style.setProperty(k, v);
  root.classList.toggle('righty', s.righty);
}

/** 지금 화면의 글자에 쓰는 글꼴 */
export const facesInUse = (): string[] => FACES.map((k) => root.style.getPropertyValue(k).split(',')[0]!);
