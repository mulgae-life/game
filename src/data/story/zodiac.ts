import { ask, either, own, say, sfx, show, tell, type Choice, type Say, type Step } from './step';

// 열두 띠의 마을 장면. 마당마다의 장면은 그 사냥터의 자료에 있다

/** 하늘문 둘레를 다 돌고 마을에 오면. 올해의 띠를 적을 수 없다 */
export const LEAP: Step[] = [
  tell('다람쥐세는중이 수첩을 들고 뛰어온다.'),
  { t: 'shout', name: '다람쥐세는중', text: '4,220번째가 오늘 태어났는데, 무슨 띠인지 못 적겠어!' },
  say('gm', '띠요? 책력을 보면…… 어, 첫 장이 비었어요.', 'panic'),
  say('gm', '해마다 띠의 신이 지게를 지고 해 아래를 지나며 이름을 적어요.'),
  say('gm', '올해는 토끼 차례인데, 하늘문엔 빈 지게만 놓여 있더라고요.'),
  { when: { other: 'taoist' }, ...say('taoist', '제 해였군요. 어쩐지 떡국이 싱거웠습니다.', 'surprise') },
  own('taoist', '제 해였군요. 어쩐지 떡국이 싱거웠습니다.', '토끼가 자리를 비우다니, 면목이 없습니다.'),
  say('gm', '이럴 때는 다음 차례부터 물어요. 용이요. 도장을 받으면 글자가 떠올라요.'),
  sfx('page'),
  tell('책력 맨 끝에 칸이 하나 더 있다. 열셋째 칸이다. 지운 자국이 남아 있다.'),
  { when: { other: 'rogue' }, ...say('rogue', '열두 띠인데 왜 칸이 열셋임? 그리고 왜 고양이는 없음?', 'surprise') },
  own('rogue', '열두 띠인데 왜 칸이 열셋이에요?', '저 지운 칸, 고양이 자리 아니에요?'),
  say('gm', '저도 몰라요. 제가 오기 전부터 지워져 있었어요.'),
  tell('성문의 지도에서 열두 띠를 고르면 연 날리는 언덕이 보인다.'),
];

/** 용, 뱀, 말, 양의 도장을 모두 받고 마을에 오면 */
export const FOUR: Step[] = [
  tell('버드나무 위로 연 넷이 떠 있다. 누가 매어 두고 갔다.'),
  sfx('page'),
  say('gm', '떠올랐어요! 첫 획이에요. 아직 무슨 글자인지는 모르겠지만요.', 'smile'),
  { t: 'shout', name: '다람쥐세는중', text: '한 획이면 4,220번째는 한 획만큼 토끼띠야!' },
  either(say('taoist', '백다섯 밤을 오고, 단 하룻밤을 놓쳤습니다. 왜 그날이었을까요.', 'sad'), say('warrior', '백다섯 밤을 와 놓고 딱 하루를 놓쳐? 왜 그날이야?', 'surprise')),
  say('gm', '그러고 보니 그날 새벽엔 닭이 안 울었어요. 무슨 일이 있었나 봐요.'),
  either(say('rogue', '남는 실이 하나임. 지운 칸도 하나임. 우연 아님.'), say('mage', '남는 실이 하나고, 지운 칸도 하나예요. 우연일까요?')),
  tell('콩이가 지운 칸을 킁킁거리다가 재채기를 한다.'),
  say('gm', '나머지 신들은 아직 마당을 쓸고 있어요. 문이 열리면 알려 드릴게요.', 'smile'),
];

/** 첫 획이 떠오른 뒤에 이어진다. 앞의 네 마당을 먼저 끝내 둔 사람도 다음 문이 열린 것을 안다 */
export const FAIR: Step[] = [
  tell('상모 하나가 빙글빙글 날아와 책력 위에 내려앉는다.'),
  say('gm', '원숭이네 마당이에요! 벌써 다 쓸었나 봐요.', 'smile'),
  tell('상모 안쪽에 손이 셋 그려져 있다. 주먹, 가위, 보다.'),
  tell('성문의 지도에서 열두 띠를 고르면 재주 난전이 보인다.'),
];

/** 원숭이, 닭, 개, 돼지의 도장까지 받고 마을에 오면. 토끼가 일어나지 못한 까닭과, 고양이가 왔다 간 것을 안다 */
export const EIGHT: Step[] = [
  sfx('crow'),
  tell('먼동이 트자 지붕 위에서 닭이 운다. 맑고 길다.'),
  sfx('page'),
  say('gm', '글자 반쪽이 보여요. 귀가 쫑긋한 글자예요!', 'smile'),
  { t: 'shout', name: '다람쥐세는중', text: '4,220번째도, 방금 나온 4,221번째도 귀까지 토끼띠야!' },
  either(say('taoist', '닭이 울지 못해, 토끼도 일어나지 못한 것이군요.'), say('warrior', '닭이 못 울어서 토끼도 못 일어난 거였네.')),
  { when: { other: 'rogue' }, ...say('rogue', '지운 칸 발도장에 내 발 대 봤음. 작은데 같은 발임.') },
  tell('지운 칸 발도장에 제 발을 대 보았다.', { hero: 'rogue' }),
  own('rogue', '제 발이랑 똑같이 생겼어요.', '저보다 작은 고양이예요.'),
  either(say('mage', '이렇게 작은 발로 다 와 놓고, 왜 웃으면서 돌아갔을까요?', 'sad'), say('warrior', '이렇게 작은 발로 다 와 놓고 왜 웃고 돌아가?')),
  tell('콩이가 문틈에 끼인 편지를 물고 온다. 글씨가 깨알만 하다.'),
  tell('“그날 일, 내 탓만은 아니오. 와서 들으시오. 쥐.”'),
  say('gm', '쥐요? 맨 앞자리 어른이세요. 마당을 다 쓸면 알려 드릴게요.', 'panic'),
];

/** 닭이 운 뒤에 이어진다. 앞의 여덟 마당을 먼저 끝내 둔 사람도 다음 문이 열린 것을 안다 */
export const LANE: Step[] = [
  tell('깨알만 한 발자국이 책력 위를 가로지른다. 벌써 저만치 갔다.'),
  say('gm', '쥐 어른이에요! 마당을 다 쓸었나 봐요. 인사할 틈도 없네요.', 'smile'),
  tell('성문의 지도에서 열두 띠를 고르면 줄달음 길이 보인다.'),
];

/** 열셋째 칸에 적은 이름의 깃발 */
export const THIRTEEN = { neighbor: '이웃의 해', everyday: '매일의 해', kongi: '콩이의 해' } as const;
export type Thirteen = keyof typeof THIRTEEN;
export const thirteenFlag = (id: Thirteen): string => `thirteen:${id}`;
const name = (id: Thirteen, ...lines: Say[]): Choice => ({ text: THIRTEEN[id], flag: thirteenFlag(id), then: [either(...lines)] });

/** 토끼의 도장까지 다 받고 마을에 오면. 올해의 띠가 적히고, 빈 칸은 띠 없는 이웃들의 날이 된다 */
export const TWELVE: Step[] = [
  tell('버드나무 아래 온 마을이 모였다. 하늘에서 흰 그림자가 내려온다.'),
  tell('토끼가 지게를 지고 해 아래를 지나간다.'),
  show('alight'),
  sfx('page'),
  say('gm', '적혔어요! 첫 장에 또렷하게, 토끼해예요!', 'smile'),
  { t: 'shout', name: '다람쥐세는중', text: '4,220번째도 4,221번째도 이제 온전한 토끼띠야!' },
  say('moonhare', '사과 떡이에요. 한 점씩 드세요. ……늦어서 죄송해요.'),
  either(say('taoist', '이번에는 간이 딱 맞습니다.', 'smile'), say('warrior', '맛있네! 내년에도 늦어 줘!', 'laugh')),
  say('gm', '그런데 맨 끝 칸이 아직 비어 있어요.'),
  tell('콩이가 아장아장 걸어가, 그 칸 위에 굽은 못을 내려놓는다.'),
  say('gm', '빈자리는 띠 없는 이웃들 거래요. 뭐라고 적을까요?'),
  ask(
    name('neighbor', say('mage', '그럼 저도 띠가 생겼어요! 콩이도요!', 'smile'), say('warrior', '그럼 띠 없는 놈들이 다 한 식구네!', 'laugh')),
    name('everyday', say('rogue', '이제 내 띠는 매일임. 늦을 일 없음.', 'smile'), say('taoist', '어느 날이든 제 날이 되었군요.', 'smile')),
    name('kongi', say('warrior', '다들 콩이 띠야? 제일 센 띠네!', 'laugh'), say('mage', '콩이 띠래요! 콩이 꼬리 좀 보세요!', 'smile')),
  ),
  show('perch'),
  tell('성벽 위에서 산군이 내려다보고 있다.'),
  say('sangun', '내년 설에도 부르는지 두고 보마.'),
  say('moonhare', '내년까지 왜 기다려요. 내일 부르면 되잖아요.', 'smile'),
  say('sangun', '……떡이나 한 점 던져 보거라.', 'warm'),
  tell('토끼가 성벽 위로 떡을 던진다. 콩이는 못 옆에 하나를 놓는다.'),
  show('back'),
  say('gm', '그럼 오늘은 누구 해로 할까요?', 'smile'),
  show('leave'),
];
