import { arrive, ask, cheer, either, emote, flash, gather, music, say, sfx, shake, shout, show, tell, type Step } from './step';

// 하늘문. 싸움 도중에 끼어드는 장면은 전투 규칙이 때를 알린다(core/battle/bosses/bulgasari)

export const VOID_ENTER: Step[] = [
  tell('하늘문. 땅이 네모나게 비어 있다. 빈자리에는 먹줄만 남았다.'),
  say('gm', '발밑 조심하세요! 거기 방금 지워졌어요!', 'panic'),
  either(say('mage', '이 강산을 서기님이 그려요?', 'surprise'), say('warrior', '강산을 네가 그린다고?', 'surprise')),
  say('gm', '해마다요. 새해가 떠야 칠이 마르는데, 안 떠서 자꾸 지워져요.', 'sad'),
  either(say('rogue', '저기 서 있는 사람들은 누구임.', 'surprise'), say('taoist', '저기 서 있는 분들은 누구십니까.', 'surprise')),
  say('gm', '집에 가다가 여기까지 떠밀려 온 분들이요. 이름이 반쯤 지워졌어요.', 'sad'),
  say('gm', '콩이는 저 끝에 있어요. 불러 봤는데 못 들어요.', 'sad'),
  say('gm', '쇠껍질이 귀까지 덮었거든요.', 'sad'),
];

export const BULGASARI_BEFORE: Step[] = [
  music(null),
  tell('불가살이.'),
  tell('집채만 하다. 쇠껍질이 열 겹이고, 틈마다 붉은 빛이 샌다. 해다.'),
  ask('콩아!', '콩아, 나야!'),
  tell('듣지 못한다. 쇠껍질이 귀까지 덮었다.'),
  either(say('warrior', '그럼 귀부터 열면 되겠네!', 'angry'), say('rogue', '그럼 귀부터 열면 됨.')),
  either(say('taoist', '부딪다 보면 금이 갈 겁니다. 버팁시다.'), say('mage', '부딪다 보면 금이 갈 거예요. 버텨요!')),
  sfx('bigroar'),
  shake,
];

/** 둘째 턴이 끝날 때. 귀 쪽에 금이 가고, 그 틈으로 세 사람이 사과한다. 내 말은 산군이 가로챈다 */
export const CONFESS: Step[] = [
  sfx('stone'),
  tell('쩍. 귀를 덮은 쇠에 금이 갔다. 금 사이로 귀가 움찔한다.'),
  say('warrior', '들린다! 야! 그날 헛간 비운 거, 미안하다!', 'sad'),
  say('rogue', '아무거나 먹여서 그렇게 키운 거, 미안함. ……맛있게 먹길래.', 'sad'),
  say('mage', '불 낸 거 저예요! 문 열어 주려고 그랬어요! 미안해요!', 'sad'),
  say('taoist', '어른들께 알린 것이 저입니다. 무서웠습니다. 미안합니다.', 'sad'),
  tell('귀가 이쪽으로 기운다. 내가 입을 여는데, 누가 내 목소리로 먼저 말한다.'),
  say('mirror', '듣지 마. 나 여기 있잖아.'),
  tell('귀가 저쪽으로 돌아간다. 산군이다.'),
  say('gm', '그래도 껍질은 갈라지고 있어요! 세 턴만 더 버텨 주세요!', 'resolve'),
];

/** 셋째 턴이 끝날 때. 저승 까마귀가 길에 묶인 이웃을 부른다 */
export const NAMES: Step[] = [
  sfx('name'),
  arrive('reaper'),
  say('reaper', '마감 중에 실례합니다. 오늘은 붓을 놓고, 오시라고 부르겠습니다.', 'gentle'),
  say('reaper', '돌주먹 님.', 'gentle'),
  arrive('f1'),
  shout('돌주먹', '왔다. 아직도 앞에서 다 맞고 다니냐? 뒤는 내가 볼게!'),
  say('warrior', '……세 해 만에 첫마디가 그거냐, 이 자식아.', 'sad'),
  tell('세 해 만에 듣는 목소리다. 코끝이 시큰하다.', { hero: 'warrior' }),
  say('reaper', '국밥장수 님.', 'gentle'),
  arrive('r2'),
  shout('국밥장수', '솥은 됐고, 밥은 먹었냐?'),
  say('rogue', '……안 먹었음. 솥부터 갚겠음.', 'sad'),
  tell('솥을 훔쳐 간 사람에게 밥부터 묻는다.', { hero: 'rogue' }),
  say('reaper', '해거름 님.', 'gentle'),
  arrive('son'),
  shout('해거름', '나 왔어. 어디야?'),
  say('taoist', '…………', 'sad'),
  say('taoist', '여기다, 이 녀석아. 하늘문이다.', 'smile'),
  tell('집을 나갔던 아들이 나를 찾는다. 여기라고, 하늘문이라고 외쳤다.', { hero: 'taoist' }),
  say('reaper', '그리고 불장난아빠 님.', 'gentle'),
  arrive('dad'),
  shout('불장난아빠', '등잔 들고 여기까지 왔다며! 잘했다! 이번에는 크게 피워라!'),
  say('mage', '아빠!! 불 조심하라고 지은 별명이잖아요!', 'laugh'),
  tell('아빠다. 불 조심하라던 아빠가, 크게 피우란다.', { hero: 'mage' }),
  show('crowd'),
  gather(1),
];

/** 넷째 턴이 끝날 때. 산군이 막아서고 주인들이 온다 */
export const LORDS: Step[] = [
  sfx('roar'),
  say('mirror', '저것들은 다 가짜야. 새해가 오면 또 너를 두고 갈 거야.'),
  show('double'),
  tell('안개 속에서 내 얼굴을 한 산군이 걸어 나온다.'),
  sfx('snort'),
  arrive('tusk'),
  say('tusk', '꿀!! 안 간다! 여기 있다!'),
  arrive('ratlord'),
  say('ratlord', '가짜라면 본인이 제일 잘 아오. 이쪽 얼굴이 진짜요!'),
  sfx('foxcry'),
  arrive('gumiho'),
  say('gumiho', '내 하루를 가져간 게 너구나, 산군.', 'human'),
  show('unmask'),
  tell('이름을 불리자 내 얼굴이 벗겨지고, 흰 호랑이가 이를 드러낸다.'),
  say('sangun', '해마다 부르겠다던 아이야. 네 목소리는 여기까지 닿지 않는다.', undefined, { flag: 'vow:call' }),
  say('sangun', '지킬 수 있을지 모르겠다더니, 빈손으로 왔구나.', undefined, { flag: 'vow:none' }),
  arrive('dragon', { flag: 'dragon' }),
  say('dragon', '불러 주면 되더라. 내가 보았다.', undefined, { flag: 'dragon' }),
  arrive('imugi', { not: 'dragon' }),
  say('imugi', '……나를 보고 안 뛴 녀석들이 여기 있다던데.', 'hope', { not: 'dragon' }),
  sfx('laugh'),
  arrive('dokkaebi'),
  say('dokkaebi', '이 친구야! 샅바 빨아 놓고 기다렸네! 자네는 나랑 하세!', 'laugh'),
  show('gone'),
  tell('반달 장사가 산군의 허리를 감아쥐고 안개 너머로 넘어간다.'),
  gather(2),
  either(say('mage', '주인들이 다 우리 편이에요!', 'laugh'), say('warrior', '이야, 다 왔네! 다 왔어!', 'laugh')),
];

/** 다섯째 턴이 끝날 때. 이 장면 뒤에 쇠껍질 열 겹이 한 겹이 된다 */
export const FIXED: Step[] = [
  music(null),
  tell('귀를 덮은 쇠가 떨어진다. 이제 내 목소리를 가로챌 사람도 없다.'),
  tell('산군이 내 얼굴을 하고도 끝내 부르지 못한 이름이 있다.'),
  ask('콩아', '콩아. 나 왔어'),
  tell('세 해 늦은 대답이다.'),
  show('zero'),
];

export const GO: Step[] = [
  gather(3),
  tell('귀가 쫑긋 선다. 꼬리가 한 번 흔들린다.'),
  either(say('warrior', '들었다! 남은 껍질만 벗기면 된다! 가자!!', 'laugh'), say('rogue', '들었음. 남은 껍질만 벗기면 됨. 가자.', 'smile')),
  tell('쇠독이 깊어 제 몸을 못 가눈다. 마지막 한 겹을 벗겨 내야 한다.'),
  flash,
  music('final2'),
];

/** 체력이 4분의 1 남았을 때 */
export const LAST: Step[] = [
  tell('콩이가 운다. 아파서 내는 소리는 아니다.'),
  either(say('taoist', '……집에 가고 싶은 게지요.', 'sad'), say('mage', '……집에 가고 싶은 거예요.', 'sad')),
  ask('집에 가자', '다 왔어, 콩아'),
];

/** 이긴 뒤 한참 조용하다가, 뒤에 선 사람 하나가 먼저 입을 연다 */
export const WON: Step[] = [
  shout('돌주먹', '……벗겨졌다.'),
  show('joy'),
  cheer(
    { name: '돌주먹', text: '벗겨졌다!!! 다 벗겨졌다!!!' },
    { name: '국밥장수', text: '저기 내 솥도 있네! 국밥 끓이자!' },
    { name: '새벽잠없음', text: '안 자길 잘했다', when: { replied: 'h1' } },
    { name: '구백번째', text: '이기는 날에 딱 맞춰 왔네', when: { replied: 'f3' } },
    { name: '불장난아빠', text: '봤냐! 저 불이 우리 집 불이다!' },
    { name: '해거름', text: '우는 거 아니야. 연기 때문이야.' },
  ),
];

export const BULGASARI_AFTER: Step[] = [
  music(null),
  tell('마지막 껍질이 떨어진다. 부러진 창, 녹슨 빗장, 국밥집 솥.'),
  show('small'),
  tell('쇠 더미에서 강아지만 한 짐승이 기어 나온다.'),
  say('bulgasari', '…………?'),
  tell('굽은 못을 내밀었다. 콩이가 내 손을 킁킁댄다. 오래 킁킁댄다.'),
  tell('빠진 앞니 사이로 못을 꼭 문다.'),
  either(say('mage', '맞아요! 콩이예요! 하나도 안 변했어요!', 'laugh'), say('warrior', '맞네! 콩이네! 하나도 안 변했네!', 'laugh')),
  music('ending'),
  emote('me', 'heart'),
  tell('배가 환하다. 삼킨 해가 그대로 있다.'),
  either(say('taoist', '재촉하지 맙시다. 집에 가서 천천히 물어보지요.', 'smile'), say('warrior', '재촉하지 말자. 집에 가서 천천히 물어보자.', 'smile')),
  tell('콩이가 졸졸 따라온다. 걸음마다 길이 환해진다.'),
];
