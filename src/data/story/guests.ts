import type { NOTE_LOOK } from './notes';

/** 답장과 상관없이 결말 뒤 마을에 와 있는 사람들. 앞의 셋은 이야기에, 나머지는 게시판에 나온 이름이다 */
export interface GuestDef {
  id: string;
  name: string;
  look: (typeof NOTE_LOOK)[string];
  lines: string[];
}

export const GUESTS: GuestDef[] = [
  { id: 'dad', name: '불장난아빠', look: 'warrior', lines: ['불 조심하라고 지은 별명인데, 애가 불을 제일 잘 낸다. 잘 지은 건지 모르겠다.', '대신 뒤집어쓴 건 후회 안 한다. 말 안 하고 떠난 건 후회한다.', '다음에는 처음부터 불러라. 알았지?'] },
  { id: 'son', name: '해거름', look: 'rogue', lines: ['옳은 쪽만 보느라 옆에 선 사람을 못 봤습니다.', '떡국은 세 그릇째입니다. 나이를 따라잡을 생각입니다.'] },
  { id: 'passer', name: '지나가던검객', look: 'warrior', lines: ['백 일 넘게 지나가던 중이었습니다. 이제 다 지나왔습니다.'] },
  { id: 'late', name: '밤샘중', look: 'rogue', lines: ['관아에서 문서를 베끼다 왔습니다. 조용히 말씀해 주세요.'] },
  { id: 'old', name: '옛날사람', look: 'granny', lines: ['버들골은 스무 해 만이에요. 버드나무는 그대로네요.'] },
  { id: 'seller', name: '흥정은없다', look: 'headman', lines: ['용천검은 주인이 찾아갔습니다. 이제 목검 팝니다. 깎아 드립니다.'] },
  { id: 'buyer', name: '살사람', look: 'student', lines: ['용천검 샀습니다. 0전에요. 백 일 기다린 보람이 있네요.'] },
  { id: 'author', name: '비법책빌려줌', look: 'taoist', lines: ['비법 4번 나왔습니다. “사람을 모은다.” 이상입니다.'] },
  { id: 'reporter', name: '본사람', look: 'mage', lines: ['그 서 선비라는 분, 알고 보니 좋은 분이더라고요.'] },
  { id: 'asker', name: '궁금한사람', look: 'sprout', lines: ['저승 까마귀님 오늘 쉬는 날이래요. 제가 물어봤어요.'] },
  { id: 'novice', name: '초보', look: 'sprout', lines: ['다람쥐 어디 있어요?', '도토리 두 개 모았어요! 이거 많은 거예요?'] },
  { id: 'visitor', name: '손님', look: 'student', lines: ['저 아까 그 손님인데요, 이제 손님 아니고 버들골 사람입니다.'] },
  { id: 'watcher', name: '구경꾼', look: 'fisher', lines: ['구경만 하려고 했는데 칼을 쥐여 주더라고요.'] },
];

export const guestOf = (id: string): GuestDef | null => GUESTS.find((g) => g.id === id) ?? null;
