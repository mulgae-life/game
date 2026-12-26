import type { NOTE_LOOK } from './notes';

/** 답장과 상관없이 결말 뒤 마을에 와 있는 사람들. 앞의 셋은 이야기에, 나머지는 게시판에 나온 이름이다 */
export interface GuestDef {
  id: string;
  name: string;
  look: (typeof NOTE_LOOK)[string];
  lines: string[];
}

export const GUESTS: GuestDef[] = [
  { id: 'dad', name: '불장난아빠', look: 'warrior', lines: ['야근이라고 한 건 거짓말이 아니다. 여기서 야근했다.', '애 태어난 날 밤에 혼자 들어와서 비밀번호만 바꾸고 나갔지. 들켰더라.', '백두 번째에는 처음부터 불러라. 알았지?'] },
  { id: 'son', name: '밤아홉시', look: 'rogue', lines: ['어머니가 분당 사백 타라고요? 저보다 빠르신데요.', '애들 재우고 왔습니다. 이제 아홉 시에 맞춰 보려고요.'] },
  { id: 'passer', name: '지나가던검객', look: 'warrior', lines: ['설치가 97퍼센트에서 한 시간 멈췄습니다. 그래도 왔습니다.'] },
  { id: 'late', name: '야근중', look: 'rogue', lines: ['회의실에서 접속했습니다. 조용히 말씀해 주세요.'] },
  { id: 'old', name: '옛날사람', look: 'granny', lines: ['비밀번호 찾기, 다섯 번 만에 됐어요. 답이 첫사랑 이름이더라고요.'] },
  { id: 'seller', name: '흥정은없다', look: 'headman', lines: ['용천검은 주인이 찾아갔습니다. 이제 목검 팝니다. 네고 됩니다.'] },
  { id: 'buyer', name: '구매자', look: 'student', lines: ['용천검 샀습니다. 0전에요. 스무 해 기다린 보람이 있네요.'] },
  { id: 'author', name: '공략집빌려줌', look: 'taoist', lines: ['공략 4번 나왔습니다. “사람을 모은다.” 이상입니다.'] },
  { id: 'reporter', name: '신고합니다', look: 'mage', lines: ['그 진짜사람1이라는 분, 알고 보니 좋은 분이더라고요.'] },
  { id: 'asker', name: '문의합니다', look: 'sprout', lines: ['저승 까마귀님 오늘 비번이래요. 제가 물어봤어요.'] },
  { id: 'novice', name: '초보', look: 'sprout', lines: ['다람쥐 어디 있어요?', '도토리 두 개 모았어요! 이거 많은 거예요?'] },
  { id: 'visitor', name: '손님', look: 'student', lines: ['저 아까 그 손님인데요, 이제 손님 아니고 이용자입니다.'] },
  { id: 'watcher', name: '구경꾼', look: 'fisher', lines: ['구경만 하려고 했는데 칼을 쥐여 주더라고요.'] },
];

export const guestOf = (id: string): GuestDef | null => GUESTS.find((g) => g.id === id) ?? null;
