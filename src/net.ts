// 화면과 서버가 함께 읽는 규격

/** 캐릭터 칸 수 */
export const SAVE_SLOTS = 3;
/** 기기가 한 번에 알릴 수 있는, 보냈지만 답을 듣지 못한 저장의 수 */
export const SENT_MAX = 40;
/** 옮기기 글의 꼴과 가장 긴 길이. 보통은 7천 자 안쪽이다 */
export const SAVE_TEXT = /^SJ[zp]1[\w-]+$/;
export const SAVE_MAX = 60_000;

export const ID = { min: 2, max: 12 } as const;
export const PASS = { min: 8, max: 64 } as const;

/** 아이디는 어느 자판으로 적어도 같은 글이 되게 맞춘다 */
export const tidyId = (text: string): string => text.normalize('NFC').trim().toLowerCase();
/** 되찾기 글은 눈으로 옮겨 적기도 한다. 띄어쓰기와 헷갈리는 글자를 맞춘다 */
export const tidySpare = (text: string): string => text.toUpperCase().replace(/[^0-9A-Z]/g, '').replaceAll('O', '0').replace(/[IL]/g, '1');

/** 적을 수 없는 아이디면 까닭, 적을 수 있으면 null */
export function idProblem(text: string): string | null {
  const id = tidyId(text);
  const n = [...id].length;
  if (n < ID.min || n > ID.max) return `아이디는 ${ID.min}자부터 ${ID.max}자까지 적는다`;
  return /^[0-9a-z가-힣]+$/.test(id) ? null : '아이디에는 한글, 영문, 숫자만 쓴다';
}

/** 사람들이 가장 먼저 떠올리는 비밀번호. 이것으로 시작하면 받지 않는다 */
const PLAIN = ['12345678', '87654321', '11111111', '00000000', 'password', 'qwerty', 'asdf1234', 'abcd1234', 'abc12345', 'q1w2e3r4', '1q2w3e4r', 'iloveyou'];
/** 휴대폰에서 한글로 정하면 PC의 비밀번호 칸에서 치지 못한다. 자판의 영문, 숫자, 기호만 받는다 */
export function passProblem(id: string, pass: string): string | null {
  if (!/^[\x21-\x7e]*$/.test(pass)) return '비밀번호는 영문과 숫자, 기호로 적는다';
  if (pass.length < PASS.min || pass.length > PASS.max) return `비밀번호는 ${PASS.min}자부터 ${PASS.max}자까지 적는다`;
  const low = pass.toLowerCase();
  return new Set(low).size < 4 || PLAIN.some((x) => low.startsWith(x)) || low.includes(tidyId(id)) ? '남이 쉽게 맞힐 수 있는 비밀번호다' : null;
}

/** 서버에 있는 칸 하나 */
export interface Kept {
  slot: number;
  /** 저장마다 보낸 기기가 붙인 이름표. 어느 저장 다음의 것인지를 이것으로 가린다 */
  id: string;
  /** 서버가 받은 때(ms) */
  at: number;
  /** 옮기기 글. 지운 칸이면 null이다 */
  text: string | null;
  /** 묻는 기기가 이 칸에 마지막으로 보내 서버가 받은 저장의 이름표. 창을 닫으며 보낸 것은 답을 들을 화면이 없어, 닿았는지를 이것으로 안다 */
  mine?: string | null;
}
export interface Shelf {
  /** 아이디 */
  name: string;
  /** 이 자료의 이름표. 백업에서 되돌리면 바뀐다. 바뀌었으면 어느 쪽이 새것인지 이름표로 가릴 수 없다 */
  era: string;
  saves: Kept[];
}
export interface Put {
  slot: number;
  era: string;
  /** 서버에 있는 것이 이 가운데 하나일 때만 받는다. 한 번도 쓰지 않은 칸은 빈 글이다 */
  after: string[];
  id: string;
  text: string | null;
  /** 두 저장 가운데 골랐을 때, 고르지 않은 것. 솎지 않는 지난 저장으로 남긴다 */
  aside?: string;
}

/** 서버가 받지 않은 까닭 */
export type Why =
  | 'bad' // 꼴이 틀림
  | 'login' // 세션이 없거나 끝남
  | 'wrong' // 아이디나 비밀번호, 되찾기 글이 다름
  | 'taken' // 이미 있는 아이디
  | 'stale' // 다른 기기가 먼저 저장함
  | 'many' // 너무 자주 부름
  | 'busy' // 서버가 바쁨
  | 'full' // 새 계정이나 저장을 둘 자리가 없음
  | 'none' // 없는 길
  | 'broken'; // 서버의 잘못

export interface Refusal {
  why: Why;
  /** 이만큼(초) 뒤에 다시 해 본다 */
  after?: number;
}
export interface Welcome {
  id: string;
  /** 계정마다 다른 표. 기기에서 계정의 칸을 가르는 데 쓴다. 지운 계정과 같은 아이디로 다시 가입해도 다르다 */
  mark: string;
  token: string;
  /** 가입하거나 되찾거나 비밀번호를 바꾸었을 때만 준다 */
  spare?: string;
}
