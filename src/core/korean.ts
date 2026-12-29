const RIEUL = 8;
/** 별명은 숫자나 영문으로 끝나기도 한다. 읽는 소리의 받침이다. 0은 받침이 없다 */
const SOUNDS: Record<string, number> = { 0: 21, 1: RIEUL, 3: 16, 6: 1, 7: RIEUL, 8: RIEUL, l: RIEUL, m: 16, n: 4, r: RIEUL };

function finalOf(word: string): number {
  const last = word.at(-1) ?? '';
  const code = last.charCodeAt(0);
  return code >= 0xac00 && code <= 0xd7a3 ? (code - 0xac00) % 28 : (SOUNDS[last.toLowerCase()] ?? 0);
}

/** 앞말의 받침에 맞는 조사를 붙인다 */
export function josa(word: string, withFinal: string, without: string): string {
  const final = finalOf(word);
  // ㄹ 받침 뒤에는 '으로'가 아니라 '로'가 온다
  const bare = final === 0 || (withFinal === '으로' && final === RIEUL);
  return word + (bare ? without : withFinal);
}

/** 주어. 주인공의 이름이 '나'라서 '나가'가 아니라 '내가'가 된다 */
export const subject = (name: string): string => (name === '나' ? '내가' : josa(name, '이', '가'));

/** 이름을 이어 적는다. 둘이면 '와'로, 셋부터는 쉼표로 잇는다 */
export const listed = (names: readonly string[]): string => (names.length === 2 ? `${josa(names[0]!, '과', '와')} ${names[1]}` : names.join(', '));

/** 그 가운데 어느 것이든 된다는 뜻으로 잇는다 */
export const either = (names: readonly string[]): string => (names.length === 2 ? `${josa(names[0]!, '이나', '나')} ${names[1]}` : names.join(', '));

const COUNTS = ['한', '두', '세', '네', '다섯'];
/** 개, 판, 마리처럼 세는 말 앞에 오는 수 */
export const counted = (n: number): string => COUNTS[n - 1] ?? digits(n);

/** 문장을 마침표로 맺는다 */
export const ended = (text: string): string => (/[.?!]$/.test(text) ? text : `${text}.`);
/** 짧은 설명을 맺는다. 한 문장이면 그대로 두고, 둘부터는 끝에도 마침표를 찍는다 */
export const tidy = (text: string): string => (text.includes('. ') ? ended(text) : text);

/** 세 자리마다 쉼표를 찍은 수 */
export const digits = (n: number): string => n.toLocaleString('ko-KR');
/** 돈의 액수 */
export const jeon = (n: number): string => `${digits(n)}전`;
