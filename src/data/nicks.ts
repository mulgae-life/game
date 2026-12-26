import { CLASSES } from './classes';
import { BOSS_IDS, MOBS } from './mobs';
import { GUESTS } from './story/guests';
import { NOTES } from './story/notes';
import { NPCS } from './town';

/** 별명을 짓기 귀찮은 사람에게 권하는 옛날식 별명 */
export const NICKS = [
  '비오는날', '달밤에체조', '느티나무', '이름뭐하지', '전설의초보', '저녁밥먹고', '식혜두잔', '장독대옆', '고등어구이', '감자두알', '잠수중아님', '별똥별', '다람쥐친구', '숙제는내일', '돌아온검객', '한숨돌리고',
  '귤까먹는중', '우리동네짱', '눈오는마을', '첫차타고옴', '콩밥싫어', '연필심', '가위바위보', '밤하늘', '오늘은휴무', '무지개떡',
];

export const NICK_MAX = 8;

const TAKEN = new Set([...Object.values(CLASSES).map((c) => c.nick), ...NOTES.map((n) => n.who), ...GUESTS.map((g) => g.name), ...Object.values(NPCS).map((n) => n.name), '운영자', '진짜사람1', ...BOSS_IDS.map((id) => MOBS[id].name)]);

/** 쓸 수 없는 별명이면 까닭을 돌려준다 */
export function nickProblem(raw: string): string | null {
  const name = raw.trim();
  const size = [...name].length;
  if (size === 0) return '별명을 적는다';
  if (size > NICK_MAX) return `별명은 ${NICK_MAX}자까지 적는다`;
  if (/[{}<>\n\r\t]/.test(name)) return '쓸 수 없는 글자가 들어 있다';
  if (TAKEN.has(name)) return '이미 누가 쓰는 별명이다';
  return null;
}
