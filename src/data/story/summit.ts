import { arrive, ask, cheer, either, emote, flash, music, notice, online, say, sfx, shake, shout, show, tell, whisper, type Step } from './step';

// 하늘문. 싸움 도중에 끼어드는 장면은 전투 규칙이 때를 알린다(core/battle/bosses/bulgasari)

export const VOID_ENTER: Step[] = [
  sfx('glitch'),
  tell('땅이 네모나게 지워지고 있다.'),
  either(say('mage', '여기 그림이 깨졌어요.', 'surprise'), say('warrior', '뭐야, 바닥이 왜 이래.', 'surprise')),
  either(say('rogue', '지우는 중인 거임. 서버 닫으려고.', 'sad'), say('taoist', '지우는 중인가 봅니다. 닫을 준비를 하는 게지요.', 'sad')),
  tell('반쪽만 남은 다람쥐가 뛰어다닌다. 별명이 지워진 사람들이 가만히 서 있다.'),
  say('mage', '……저 사람들은 누구였을까요.', 'sad'),
  say('taoist', '……빨리 끝내 드리지요.', 'sad'),
];

export const BULGASARI_BEFORE: Step[] = [
  music(null),
  tell('불가살이.'),
  tell('버려진 쇠붙이와 지워진 것들을 먹고 자란 짐승이다.'),
  tell('등에 부러진 무기가 빼곡하다. 하나가 낯이 익다.'),
  tell('백 번째로 졌을 때 내가 두고 온 {무기}.'),
  either(say('warrior', '백한 번째네.', 'smile'), say('rogue', '백한 번째임.', 'smile')),
  ask('이번엔 이겨요', '져도 괜찮아요. 가요'),
  either(say('taoist', '예. 가시지요.', 'smile'), say('mage', '가요!!', 'laugh')),
  sfx('bigroar'),
  shake,
];

/** 둘째 턴이 끝날 때 */
export const CONFESS: Step[] = [
  whisper('잠깐만요', 'panic'),
  whisper('잠깐만요 잠깐만요! 그거 못 이겨요!', 'panic'),
  either(say('warrior', '알아! 26년 동안 아무도 못 이겼어!', 'angry'), say('rogue', '앎. 26년 동안 아무도 못 이겼음.')),
  whisper('그게 아니라요…… 제가 0을 하나 더 붙였어요.', 'sad'),
  whisper('체력에요. 1999년 3월 2일. 입사 첫날이었어요.', 'sad'),
  whisper('신고가 한 번도 안 들어왔어요. 다들…… 자기가 약해서 진 줄 알고 가셨어요.', 'sad'),
  whisper('아까 그 답장이…… 처음 들어온 신고였어요.', 'sad', { replied: 'v3' }),
  tell('제일 먼저 간 사람이 나였다.'),
  say('warrior', '……그럼 나 재수한 거, 내 탓 아니었어?', 'surprise'),
  whisper('여러분이 약했던 게 아니에요. 한 번도요.', 'sad'),
  say('taoist', '……그걸 26년 동안 혼자 알고 계셨습니까.', 'sad'),
  whisper('조용히 닫으면 아무도 모를 줄 알았는데. ……고칠게요. 지금.', 'resolve'),
  whisper('세 턴만 버텨 주세요!', 'resolve'),
];

/** 셋째 턴이 끝날 때. 저승 까마귀가 명부의 이름을 부른다 */
export const NAMES: Step[] = [
  sfx('name'),
  arrive('reaper'),
  say('reaper', '업무 중에 실례합니다. 오늘은 부르기만 하겠습니다.', 'gentle'),
  say('reaper', '돌주먹 님.', 'gentle'),
  arrive('f1'),
  shout('돌주먹', '왔다. 야, 무쇠! 아직도 앞에서 다 맞고 다니냐? 뒤는 내가 볼게!'),
  say('warrior', '……20년 만에 첫마디가 그거냐, 이 자식아.', 'sad'),
  say('reaper', '콩나물국밥 님.', 'gentle'),
  arrive('r2'),
  shout('콩나물국밥', '칼은 됐고, 밥은 먹었냐?'),
  say('rogue', '……안 먹었음. 칼부터 받아 가.', 'sad'),
  say('reaper', '밤아홉시 님.', 'gentle'),
  arrive('son'),
  shout('밤아홉시', '엄마. 나 왔어. 어디야?'),
  say('taoist', '…………', 'sad'),
  say('taoist', '하늘문이다, 이 녀석아. 나무 밑이 아니라.', 'smile'),
  say('reaper', '그리고 이분은 명부에 없는데…… 불장난아빠 님.'),
  arrive('dad'),
  shout('불장난아빠', '아빠 새로 가입했다. 그놈한테 백 번 졌거든. 같이 하자!'),
  say('mage', '아빠?! 야근이라며!!', 'surprise'),
  show('crowd'),
  online(612),
];

/** 넷째 턴이 끝날 때. 주인들이 온다 */
export const LORDS: Step[] = [
  sfx('snort'),
  arrive('tusk'),
  say('tusk', '꿀!!'),
  arrive('ratlord'),
  shout('진짜사람1', '어험. 가입하였소. 본인도 거들겠소!'),
  sfx('foxcry'),
  arrive('gumiho'),
  say('gumiho', '자정 아직 안 됐지? 약속했잖아.', 'human'),
  sfx('laugh'),
  arrive('dokkaebi'),
  say('dokkaebi', '씨름판이 여기구먼! 불렀으면 와야지!', 'laugh'),
  arrive('dragon', { flag: 'dragon' }),
  say('dragon', '용이 필요하다 들었다.', undefined, { flag: 'dragon' }),
  arrive('imugi', { not: 'dragon' }),
  say('imugi', '……나를 보고 안 뛴 녀석들이 여기 있다던데.', 'hope', { not: 'dragon' }),
  online(980),
  either(say('mage', '헐, 보스들이 우리 편이에요?!', 'laugh'), say('warrior', '이야, 다 왔네! 다 왔어!', 'laugh')),
];

/** 다섯째 턴이 끝날 때. 이 장면 뒤에 체력의 0 하나가 지워진다 */
export const FIXED: Step[] = [music(null), whisper('됐다. 됐어요!', 'resolve'), notice('[긴급 수정] 불가살이의 체력을 바로잡았습니다. 사유: 제 실수입니다.'), show('zero')];

export const GO: Step[] = [
  online(1204),
  whisper('이제 이길 수 있어요. 진짜로요.', 'resolve'),
  either(say('warrior', '들었지? 이제부터가 진짜 첫 판이다! 가자!!', 'laugh'), say('rogue', '들었지. 그럼 이게 첫 판임. 가자.', 'smile')),
  flash,
  music('final2'),
];

/** 체력이 4분의 1 남았을 때 */
export const LAST: Step[] = [
  tell('불가살이가 운다. 아파서 내는 소리는 아니다.'),
  either(say('taoist', '……저 친구도 기다렸나 봅니다.', 'sad'), say('mage', '……쟤도 심심했나 봐요.', 'sad')),
  ask('끝내자', '수고했어'),
];

/** 이긴 뒤 한참 조용하다가, 뒤에 선 사람 하나가 먼저 입을 연다 */
export const WON: Step[] = [
  shout('돌주먹', '……깼다.'),
  show('joy'),
  cheer(
    { name: '돌주먹', text: '깼다!!! 우리가 깼다!!!' },
    { name: '콩나물국밥', text: '와 진짜 깼네. 국밥 먹으러 가자.' },
    { name: '새벽네시', text: '안 자길 잘했다', when: { replied: 'h1' } },
    { name: '구백번째', text: '이기는 날에 딱 맞춰 왔네', when: { replied: 'f3' } },
    { name: '불장난아빠', text: '백한 번째에 이겼다. 백한 번째에.' },
    { name: '밤아홉시', text: 'ㅠㅠㅠㅠㅠㅠ' },
  ),
  notice('축하드립니다. 26년 전에 써 둔 문구인데 이제야 씁니다.'),
];

export const BULGASARI_AFTER: Step[] = [
  music(null),
  tell('불가살이가 천천히 무릎을 꿇었다.'),
  tell('등에 박힌 무기가 하나씩 떨어진다. 부러진 칼, 녹슨 화살, 그리고 내 {무기}.'),
  show('small'),
  tell('쇠붙이를 다 뱉고 나니 강아지만 하다.'),
  say('bulgasari', '…………?'),
  say('warrior', '……우리가 요만한 놈한테 진 거냐.', 'surprise'),
  say('mage', '귀여워!!', 'laugh'),
  music('ending'),
  emote('me', 'heart'),
  tell('작은 짐승이 졸졸 따라온다.'),
  either(say('taoist', '돌아가시지요. 자정까지 5분 남았습니다.', 'smile'), say('warrior', '마을로 가자! 자정까지 5분 남았다!', 'smile')),
];
