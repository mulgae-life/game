import { CLASSES } from './classes';
import { BOSS_IDS, MOBS } from './mobs';
import { GUESTS } from './story/guests';
import { NOTES } from './story/notes';
import { SETTLERS } from './tales';
import { CLERK, NPCS } from './town';

/** 이름을 짓기 귀찮은 사람에게 권하는 이름 */
export const NICKS = [
  '비오는날', '달밤에체조', '느티나무', '이름뭐하지', '전설의초보', '저녁밥먹고', '식혜두잔', '장독대옆', '고등어구이', '감자두알', '낮잠중아님', '별똥별', '다람쥐친구', '숙제는내일', '돌아온검객', '한숨돌리고',
  '귤까먹는중', '우리동네으뜸', '눈오는마을', '첫눈오는날', '콩밥싫어', '먹물두방울', '가위바위보', '밤하늘', '오늘은쉼', '무지개떡',
];

export const NICK_MAX = 8;

/** 이야기에 이름이 불리는 이들. 같은 이름을 쓰면 누구를 부르는지 헷갈린다 */
const CAST = [CLERK, '서기', '콩이', '콩', '산군', '서생원', '서선비', '외엄니', '반달장사', '저승까마귀', '용'];

/** 띄어 쓴 것만 다른 이름은 같은 이름으로 본다 */
const bare = (name: string): string => name.replaceAll(' ', '');
const TAKEN = new Set([...Object.values(CLASSES).map((c) => c.nick), ...NOTES.map((n) => n.who), ...GUESTS.map((g) => g.name), ...Object.values(NPCS).map((n) => n.name), ...SETTLERS.flatMap((s) => s.as.map((a) => a.name)), ...CAST, ...BOSS_IDS.map((id) => MOBS[id].name)].map(bare));

/** 쓸 수 없는 이름이면 까닭을 돌려준다 */
export function nickProblem(raw: string): string | null {
  const name = raw.trim();
  const size = [...name].length;
  if (size === 0) return '이름을 적는다';
  if (size > NICK_MAX) return `이름은 ${NICK_MAX}자까지 적는다`;
  if (/[{}<>\n\r\t]/.test(name)) return '쓸 수 없는 글자가 들어 있다';
  if (TAKEN.has(bare(name))) return '이미 누가 쓰는 이름이다';
  return null;
}
