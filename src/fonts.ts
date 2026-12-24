import all11 from 'galmuri/dist/Galmuri11.woff2?url';
import all14 from 'galmuri/dist/Galmuri14.woff2?url';
import all9 from 'galmuri/dist/Galmuri9.woff2?url';
import g11 from './fonts/Galmuri11.woff2?url';
import g14 from './fonts/Galmuri14.woff2?url';
import g9 from './fonts/Galmuri9.woff2?url';

/** 앞은 자주 쓰는 글자만 추린 것(tools/font/subset.py), 뒤는 원래 글꼴. 뒤엣것은 드문 글자가 나올 때만 받는다 */
const FACES: Record<string, [common: string, all: string]> = { Galmuri11: [g11, all11], Galmuri14: [g14, all14], Galmuri9: [g9, all9] };

/** CSS와 캔버스에 적는 글꼴 차례 */
export const stack = (family: string): string => `${family}, ${family}All, sans-serif`;

export function addFonts(): void {
  for (const [family, [common, all]] of Object.entries(FACES)) {
    for (const [name, url] of [[family, common], [`${family}All`, all]] as const) document.fonts.add(new FontFace(name, `url(${url}) format("woff2")`, { display: 'swap' }));
  }
}

/** 받지 못해도 기기의 글꼴로 할 수 있으므로 실패를 알리기만 한다 */
export async function loadFonts(families: Iterable<string>): Promise<void> {
  await Promise.all([...families].map((f) => document.fonts.load(`12px ${f}`, '가').catch((e: unknown) => console.warn(`글꼴을 받지 못했습니다: ${f}`, e))));
}

/** 추린 글꼴에 들어 있는 한글(KS X 1001의 2,350자) */
let common: Set<string> | null = null;
function commonHangul(): Set<string> {
  const codes: number[] = [];
  for (let a = 0xb0; a <= 0xc8; a++) for (let b = 0xa1; b <= 0xfe; b++) codes.push(a, b);
  return new Set(new TextDecoder('euc-kr').decode(new Uint8Array(codes)));
}

/** 사람이 지은 이름에 드문 글자가 있으면 원래 글꼴까지 받는다. 캔버스의 글자는 한 번 그리면 나중에 바뀌지 않는다 */
export async function fontsFor(name: string): Promise<void> {
  common ??= commonHangul();
  if ([...name].some((c) => c > '~' && !common!.has(c))) await loadFonts(['Galmuri11All', 'Galmuri9All']);
}
