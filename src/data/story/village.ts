import { ask, dark, either, emote, gesture, jingle, music, notice, say, shout, show, tell, wait, type Speaker, type Step } from './step';

// 버들골에서 벌어지는 장면. 마을에서는 지금까지 만난 이용자가 모두 버드나무 아래에 모인다

export const LOGIN: Step[] = [
  tell('버들골. 스무 해 만이다. 크리스마스이브 저녁이라 그런지 아무도 없다.'),
  tell('여기서는 누구나 동물이다. 나는 {동물}였다.'),
  ask('거기 누구 있어요?', gesture('손을 흔들어 본다')),
  wait(1500),
  emote('me', 'dots'),
  wait(700),
  notice('금수강산 버들 서버는 오늘 밤 12시에 종료됩니다. 현재 접속자 5명.'),
  tell('다섯 명. 나 말고 네 명이 이 세계 어딘가에 있다.'),
  say('guard', '성문은 북쪽이오.'),
  say('guard', '성문은 북쪽이오.'),
  tell('문지기는 스물여섯 해째 같은 말이다. 성문 밖으로 나가 보자.'),
];

/** 외엄니를 잡고 돌아왔을 때. 남는 사람이 와 있다(뒤에 STAY가 이어진다) */
export const TOWN1: Step[] = [tell('버드나무 아래에 누가 서 있다.')];

export const TOWN1_END: Step[] = [tell('버들골에 불이 몇 개 더 켜졌다.')];

export const TOWN2: Step[] = [
  say('warrior', '내가 저기 자유게시판에 글 하나 올렸다. 아직 글이 써지더라고.', 'smile'),
  say('warrior', '“버들 서버 마지막 날. 불가살이 잡으러 갑니다. 구경 오실 분.”'),
  say('taoist', '몇 분이나 보셨습니까?'),
  say('warrior', '네 명.', 'smile'),
  say('warrior', '그중 둘은 나다.', 'sad'),
  say('taoist', '저도 하나입니다.', 'smile'),
  tell('그래도 한 명은 모르는 사람이다.'),
];

export const TOWN3: Step[] = [
  tell('밤 아홉 시.'),
  say('taoist', '아홉 시군요.'),
  say('warrior', '아홉 시에 뭐가 있어?'),
  say('taoist', '아들이 유학 갔을 때 전화비가 비쌌습니다. 그래서 저한테 이걸 깔아 줬지요.', 'smile'),
  say('taoist', '밤 아홉 시, 버드나무 밑. “엄마, 어디야?” 하면 “나무 밑” 하고 쳤지요.', 'smile'),
  say('taoist', '그 세 글자 치는 데 오 분이 걸렸습니다.', 'laugh'),
  say('mage', '지금은요?'),
  say('taoist', '바쁘지요. 애가 둘입니다.', 'smile'),
  say('taoist', '전화하면 되는데 아홉 시만 되면 여기로 옵니다. 버릇이 무섭습니다.', 'sad'),
  say('rogue', '……매일?', 'surprise'),
  say('taoist', '덕분에 이제 분당 사백 타입니다.', 'laugh'),
];

export const TOWN4: Step[] = [
  say('warrior', '……나 여기서 친구 하나 잃었다.', 'sad'),
  say('warrior', '돌주먹이라고, 늘 내 뒤를 봐 주던 놈. 내 칼이 없어져서 그놈을 의심했거든.', 'sad'),
  say('mage', '칼은 찾았어요?'),
  say('warrior', '응. 내 창고에 있더라.', 'sad'),
  say('mage', '……아.', 'sad'),
  say('warrior', '사과하려고 들어왔더니 그놈은 이미 안 들어오고. 그게 20년이다.', 'sad'),
  say('warrior', '여우굴에 있던 쪽지, 나도 읽었다. 진작 알고 있었다더라. ……바보 같은 놈.', 'sad', { replied: 'f1' }),
  say('rogue', '칼 빌려서 튄 놈도 있는데, 뭐.'),
  say('warrior', '그건 누군데?', 'surprise'),
  say('rogue', '……아는 사람.', 'sad'),
  say('taoist', '다들 창고에 하나씩 넣어 두고 사는 모양입니다.', 'smile'),
  say('mage', '아 맞다, 게시판 글 조회 수요! 지금 412예요!', 'laugh'),
  say('warrior', '……네 명이 백 번씩 본 거 아니고?', 'surprise'),
];

export const TOWN5: Step[] = [
  say('rogue', '……콩나물국밥이라고, 아는 사람 있음?'),
  say('warrior', '알지! 초보들한테 칼 빌려주고 다니던 사람. 전설이었어.', 'smile'),
  say('rogue', '그 칼 빌려서 튄 게 나임.', 'sad'),
  say('warrior', '……‘아는 사람’이 너였냐.', 'surprise'),
  say('rogue', '초등학생이었음. 하루만 더 쓰려다가, 무서워서 접속을 못 했음.', 'sad'),
  say('rogue', '창고에 아직 있음. 20년 동안 한 번도 안 휘둘렀음.', 'sad'),
  say('mage', '그럼 오늘 돌려주면 되잖아요!', 'smile'),
  say('rogue', '본인이 와야 돌려주지.'),
  say('rogue', '쥐굴 쪽지 봤음. 칼은 됐으니까 접속이나 하래. 왜 그렇게 착해, 그 사람은.', 'sad', { replied: 'r2' }),
  say('taoist', '오실 겁니다. 여기는 늦어도 받아 줍니다.', 'smile'),
  say('mage', '근데 그 글 조회 수가 4,120이에요. 이거 진짜예요?', 'surprise'),
];

export const TOWN6: Step[] = [
  say('mage', '저 사실 오늘 왜 들어왔냐면요.'),
  say('mage', '아빠가 맨날 야근이라 얘기할 것도 없어요. 근데 이 게임 얘기만 하면 웃거든요.', 'sad'),
  say('mage', '“그 게임 없어진대” 했더니, 한참 있다가 “그래?” 하고 방에 들어갔어요.', 'sad'),
  say('mage', '그래서 켜 봤어요. 비밀번호가 제 생일이더라고요.', 'sad'),
  say('warrior', '……아빠 나이가 어떻게 되냐.'),
  say('mage', '마흔셋이요.'),
  say('warrior', '나랑 동갑이네. 옆에서 다람쥐 잡던 놈일 수도 있겠다.', 'smile'),
  say('mage', '이기면 화면 찍어서 보여 줄 거예요. 아빠가 백 번 진 거, 제가 이겼다고.', 'smile'),
  say('rogue', '찍을 때 내 별명도 나오게 해 줘. 우리 팀장한테만 안 가면 됨.', 'smile'),
  music(null),
  jingle('gate'),
  show('sky'),
  tell('북쪽 하늘이 낮게 울었다. 하늘문이 열리고 있다.'),
  notice('버들 서버 종료까지 35분 남았습니다.'),
  music('town_full'),
  say('warrior', '나도 간다! 앞에는 못 서도 뒤에서 소리는 지를 수 있지!', 'laugh', { hero: 'warrior' }),
  say('rogue', '나도 감. 팀장 퇴근했음. 뒤에서 구경만 할게.', 'smile', { hero: 'rogue' }),
  say('mage', '저도 갈래요! 숙제 다 했어요! ……거의요!', 'laugh', { hero: 'mage' }),
  say('taoist', '저도 가겠습니다. 아홉 시는 지났으니까요.', 'smile', { hero: 'taoist' }),
  tell('돌아올 때는 자정이 지났을지도 모른다. 마을을 한 바퀴 돌아보고 가자.'),
];

// ───────── 결말 ─────────

export const ENDING: Step[] = [
  music('ending'),
  dark(false),
  tell('버들골. 밤 11시 59분.'),
  show('sweep'),
  tell('버드나무 아래가 사람으로 꽉 찼다.'),
  say('gm', '저…… 직접 인사드리는 건 처음이네요. 운영자입니다.'),
  say('gm', '이겼는데도 서버는 닫아야 해요. 결재가 이미 끝났거든요.', 'sad'),
  say('warrior', '괜찮다. 이겼잖아.', 'smile'),
  say('rogue', '전리품도 챙겼고.', 'smile'),
  say('ratlord', '가입하자마자 끝나는 법이 어디 있소!', 'cry'),
  say('gumiho', '몇 초 남았어?', 'soft'),
  say('reaper', '12초입니다. 제가 이런 건 정확합니다.', 'gentle'),
  say('taoist', '그럼, 같이 셀까요.', 'smile'),
  show('count'),
  music(null),
  dark(true),
];

/** 연결이 끊긴 뒤 검은 화면에 뜨는 말 */
export const SILENCE: Step[] = [
  wait(1200),
  tell('조용하다.'),
  tell('스무 해 전에도 이렇게 껐던 것 같다. 그때는 인사도 못 했다.'),
  tell('……'),
  tell('손이 가는 대로, 한 번 더 눌러 본다.'),
];

export const MORNING: Step[] = [
  dark(false),
  notice('버들 서버 종료를 미룹니다. 사유: 접속자가 너무 많음.'),
  notice('덧붙임. 대기열을 26년 만에 켜 봐서 제대로 되는지 모르겠습니다.'),
  notice('덧붙임 둘. 결재하실 이사님도 접속 중이십니다. 대기 812번.'),
  say('gm', '시말서 써야 하는데 왜 웃음이 나죠.', 'smile'),
  say('reaper', '양식 드릴까요.', 'gentle'),
  say('gumiho', '……봐. 겉은 그대로야. 그런데 내일이 궁금해졌어.', 'soft'),
  say('ratlord', '어험! 여러분, 본인도 이용자라 하오! 진짜사람1이오!', 'sly'),
  say('rogue', '이번엔 별명 떴음.', 'smile'),
  say('warrior', '돌주먹. ……미안했다. 칼은 내 창고에 있더라.', 'sad'),
  shout('돌주먹', '알아. 20년 전에 알았어. 비켜 봐, 오늘은 내가 앞에 설게.'),
  say('warrior', '야! 거긴 내 자리야!', 'laugh'),
  say('rogue', '칼 돌려줬음. 받자마자 초보한테 빌려주더라.', 'smile'),
  shout('콩나물국밥', '국밥은 네가 사라.'),
  say('taoist', '아홉 시도 아닌데 다들 계십니다. 저도, 아들도요.', 'smile'),
  say('mage', '아빠가 저보고 레벨 좀 올려 달래요. 어이없어.', 'laugh'),
  say('rogue', '근데 오늘 크리스마스임.', 'smile'),
  say('warrior', '……우리 밤새 여기 있었냐?', 'surprise'),
  shout('불장난아빠', '어? {나}? 너 그때 그 {나} 맞지! 밤에는 싸우느라 못 알아봤다!'),
  tell('불장난금지. 그래, 백 번을 같이 진 그 별명이다.'),
  tell('작아진 불가살이가 발치에서 떨어진 못을 주워 먹는다.'),
  ask('오늘은 뭐 할까요?', '다람쥐나 잡으러 갈까요?'),
  emote('guard', 'alert'),
  say('guard', '성문은 북쪽이오.', 'last'),
  say('guard', '……다녀오시오.', 'last'),
];

/** 다음 날. 두 바퀴째. {남은일}은 아직 답장하지 못한 사람과 비석의 빈자리를 세어 적은 글 */
export const DAY2: Step[] = [
  tell('다음 날. 몹들이 어제보다 기운이 넘친다.'),
  say('gm', '몰려드는 분들에 맞춰서 조금 세게 해 놨어요. 이번에는 0을 잘 셌습니다.', 'smile'),
  say('gumiho', '어제는 봐준 거야. 오늘은 안 봐줘.', 'human'),
  tell('{남은일}'),
];

// ───────── 처음 겪는 일 ─────────

/** {온이}는 처음 돌아온 사람의 별명 */
export const FIRST_BACK: Step[] = [
  tell('낯선 사람이 버드나무 아래를 두리번거린다.'),
  { t: 'shout', name: '{온이}', text: '어…… 여기 맞나? 누가 내 쪽지에 답장을 했던데. 이제 와서.' },
  either(
    say('warrior', '맞다! 잘 왔다!', 'laugh', { hero: 'warrior' }), say('rogue', '맞음. 어서 와.', 'smile', { hero: 'rogue' }), say('mage', '맞아요! 어서 오세요!', 'laugh', { hero: 'mage' }),
    say('taoist', '맞게 오셨습니다. 앉으시지요.', 'smile'), say('warrior', '맞다! 잘 왔다!', 'laugh'), say('mage', '맞아요! 어서 오세요!', 'laugh'), say('rogue', '맞음. 어서 와.', 'smile')),
  tell('쪽지에 답장을 남기면 그 사람이 돌아온다. 사냥터마다 세 장씩 있다.'),
];

export const FIRST_NOTE: Step[] = [tell('누가 접어서 두고 간 쪽지다. 종이는 바랬는데 글씨는 그대로다.')];

// ───────── 마을 사람들의 말 ─────────

/** 스물여섯 해째 같은 말만 하는 사람들. 셋째 묶음은 하늘문이 열린 뒤에만 나온다 */
export const NPC_TALK: Record<'guard' | 'jumo' | 'smith' | 'teacher', { usual: string[]; last: string[] }> = {
  guard: {
    usual: ['성문은 북쪽이오.', '밤길에는 발밑을 조심하시오.'],
    last: ['성문은 북쪽이오.', '……여기를 지킨 건 내가 아니라 그쪽이었소.', '(마지막 날에만 나오도록 누가 26년 전에 적어 둔 말이다)'],
  },
  jumo: {
    usual: ['어서 와요. 콩나물국밥 한 그릇 하고 푹 쉬어요.'],
    last: ['오늘 국밥값은 안 받아요. 26년 동안 잘 먹어 줬잖아요.'],
  },
  smith: {
    usual: ['두드리면 세진다. 그게 다야.'],
    last: ['그 물건, 내가 벼린 것 중에 제일 낫다. ……이런 말을 할 날이 왔군.'],
  },
  teacher: {
    usual: ['배우고 때때로 익히면 레벨이 오르지 않겠는가.'],
    last: ['더 가르칠 것이 없네. 이제 자네가 나보다 레벨이 높아.'],
  },
};

/** 마을에 있는 이용자에게 말을 걸었을 때. 몇 번째 사냥터까지 다녀왔는지에 따라 바뀐다 */
export const USER_TALK: Record<'warrior' | 'rogue' | 'mage' | 'taoist', string[]> = {
  warrior: ['여긴 내가 지킨다! 다녀와!', '게시판 글에 댓글이 하나 달렸어. “아직도 하는 사람이 있음?” 이래.', '밤 되니까 옛날 생각난다. 이 시간에 라면 먹으면서 했는데.', '돌주먹한테 뭐라고 하지. 야, 연습 좀 들어 줄래?', '사람이 자꾸 늘어서 인사하다 목이 쉬었다. 좋다!', '하늘문이라. 거기 바닥에 내 코 자국 있을걸.', '떡집 문에 “오늘 일찍 닫습니다” 붙여 놓고 왔다. 오늘도.'],
  rogue: ['팀장 갔음. 아니다, 왔음.', '보고서는 내일 써도 되지만 서버는 오늘 닫힘. 우선순위가 명확함.', '전리품 남는 거 있으면 이쪽으로.', '그 칼 닦아 놨음. 혹시 몰라서.', '접속자 수 봤음? 퇴근 못 한 사람이 이렇게 많음.', '하늘문 가서 죽지 마. 뒤에서 보는 사람 심장에 안 좋음.', '남은 연차 다 냈음. 사유는 “개인 사정”. 거짓말은 아님.'],
  mage: ['다녀오세요! 제가 여기서 응원할게요!', '숙제가 하필 “우리 동네 옛날이야기”예요. 여기 얘기 써도 되나?', '방금 온 사람이 저보고 아빠 이름을 불렀어요. 아는 사이래요!', '여기 사람들 말투 웃겨요. “즐~”이 뭐예요?', '아빠한테 문자했어요. “아빠 불가살이 어떻게 잡아?” 답이 안 와요.', '용이에요? 이무기예요? 저도 볼래요!', '아빠가 만나는 사람마다 “불장난아빠입니다” 하고 인사해요. 창피해!'],
  taoist: ['다녀오십시오. 저는 여기 있겠습니다.', '돗자리를 하나 더 폈습니다. 오시는 분들 앉으시라고요.', '아홉 시가 지나도 이렇게 밝은 건 오랜만입니다.', '아들한테 사진을 보냈습니다. 나무 사진입니다. 뭔지 알아볼는지요.', '저승에서 오셨다는 분께 식혜를 드렸습니다. 두 날개로 받으시더군요.', '늪에 다녀오셨지요. 하늘문 가기 전에 양말부터 말리십시오.', '아들이 먼저 “어디야” 하더군요. “나무 밑” 했습니다. 일 초 걸렸습니다.'],
};

/** 결말 뒤 마을에 나와 있는 운영자 */
export const GM_TALK = ['시말서 세 장째예요. 양식은 저승 까마귀님이 빌려주셨어요.', '이제 0은 두 번씩 세요. 세 번 셀 때도 있어요.', '접속자가 또 늘었네요. 서버실이 따뜻합니다.'];

/** 결말 뒤 마을에 놀러 와 있는 주인들 */
export const LORD_TALK: Record<string, { who: Exclude<Speaker, 'me'>; mood?: string; lines: string[] }> = {
  tusk: { who: 'tusk', lines: ['꿀.', '(콧등을 긁어 주니 좋아한다)'] },
  ratlord: { who: 'ratlord', mood: 'sly', lines: ['어험. 진짜사람1이오. 친구 신청은 받고 있소.', '비밀번호를 손톱으로 했더니 자꾸 틀리오.'] },
  gumiho: { who: 'gumiho', mood: 'soft', lines: ['사람은 매일 아침에 일어나야 한다며? 그건 아무도 말 안 해 줬는데.', '간 말고 국밥 먹어 봤어. 괜찮더라.'] },
  dokkaebi: { who: 'dokkaebi', mood: 'laugh', lines: ['허허! 여기 씨름판 하나 만들면 안 되겠나?', '주모한테 외상을 달았네. 11년 치를.'] },
  reaper: { who: 'reaper', mood: 'gentle', lines: ['오늘은 비번입니다. 비번이라는 걸 처음 써 봅니다.', '명부를 출석부로 바꾸었습니다. 마음이 편하군요.'] },
  dragon: { who: 'dragon', lines: ['높이 올라가 보니 마을이 작더구나. 그래서 다시 내려왔다.', '비가 필요하면 말해라. 연습 중이라 우박일 수도 있다.'] },
  imugi: { who: 'imugi', mood: 'hope', lines: ['못이 얕구나. 그래도 사람이 지나가서 좋다.'] },
  bulgasari: { who: 'bulgasari', lines: ['(못을 하나 건네주니 오독오독 씹는다)', '(배를 뒤집고 눕는다. 땅이 조금 울렸다)'] },
};
