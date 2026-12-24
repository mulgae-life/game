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
