import { ask, either, gesture, music, notice, say, sfx, show, tell, whisper, type Step } from './step';

// 사냥터에서 벌어지는 장면. 풀밭에는 첫 동료 하나, 쥐굴 끝에는 둘, 여우굴 끝부터는 셋이 곁에 있다

export const MEADOW_ENTER: Step[] = [
  tell('성 밖 풀밭. 옛날에는 다람쥐 한 마리 앞에 세 명씩 줄을 섰다.'),
  tell('지금은 다람쥐가 남아돈다.'),
];

export const DARE: Step[] = [
  either(say('warrior', '근데 이제 뭐 하지? 닫히려면 다섯 시간 남았는데.'), say('taoist', '닫히기까지 다섯 시간 남았습니다. 무엇을 하면 좋겠습니까?')),
  ask('불가살이', '그거…… 깨 볼래요?'),
  either(say('warrior', '……불가살이? 26년 동안 아무도 못 깬 그거?', 'surprise'), say('taoist', '……26년 동안 아무도 못 잡은 그것 말씀입니까.', 'surprise')),
  tell('하늘문 너머의 불가살이. 옛날에 넷이서 백 번을 지고 뿔뿔이 흩어졌다.'),
  tell('내가 약해서 졌다. 제일 먼저 그만둔 것도 나였다.'),
  either(say('warrior', '좋다! 어차피 오늘이 끝인데 백한 번 지면 뭐 어때.', 'laugh'), say('taoist', '좋습니다. 어차피 오늘이 끝이니 잃을 것도 없지요.', 'smile')),
  either(say('warrior', '하늘문은 여섯 사냥터의 주인을 다 잡아야 열려. 저 앞 멧돼지부터!'), say('taoist', '하늘문은 여섯 사냥터의 주인을 다 잡아야 열립니다. 저 앞 멧돼지부터군요.')),
];

export const TUSK_BEFORE: Step[] = [
  sfx('snort'),
  say('tusk', '꿀.'),
  either(say('warrior', '외엄니다. 쟤는 오늘 서버 닫히는 거 모르겠지?'), say('taoist', '외엄니입니다. 저 친구는 오늘이 마지막인 줄 모르겠지요.')),
  say('tusk', '꿀꿀!!'),
  either(say('warrior', '……아는 눈치인데?', 'surprise'), say('taoist', '……아는 눈치입니다만.', 'surprise')),
  sfx('snort'),
  say('tusk', '꾸웨에에엑!'),
];

export const TUSK_AFTER: Step[] = [
  tell('외엄니가 벌러덩 누웠다가 슬그머니 일어나 이쪽을 본다.'),
  say('tusk', '꿀……'),
  notice('저기요 방금 멧돼지 잡으신 분들'),
  notice('아 이거 전체로 나갔네'),
  either(say('warrior', '공지가 “저기요” 하는 건 처음 본다.', 'surprise'), say('taoist', '공지가 혼잣말을 하는군요.', 'surprise')),
  whisper('죄송해요! 귓속말로 보낸다는 게.', 'panic'),
  whisper('저 여기 운영자예요. 외엄니가 잡힌 게 2년 만이라서요. 그냥…… 고맙다고요.', 'smile'),
  ask('불가살이도 잡을 거예요', '오늘 하늘문까지 갈 거예요'),
  whisper('……네?', 'panic'),
  whisper('아. 네. 어…… 조심하세요. 그거 좀, 많이, 튼튼하거든요.', 'sad'),
];

export const RATDEN_ENTER: Step[] = [
  either(say('warrior', '쥐굴이다! 나 여기서 신발 한 짝 잃어버렸는데.', 'smile'), say('taoist', '쥐굴입니다. 머리 조심하십시오. 저는 26년째 박습니다.', 'smile')),
];

/** 둘째 층에 들어서며 나누는 말 */
export const RATDEN_DEEP: Step[] = [
  either(say('mage', '여기 쥐들은 왜 치즈를 안 먹어요?', 'surprise'), say('rogue', '쥐 오백 마리 잡으면 좋은 거 나온댔는데. 사백에서 졸렸음.', 'smile'), say('warrior', '옛날에는 여기서 밤을 새웠는데. 이제 열 시면 졸리다.', 'smile')),
  either(say('taoist', '안쪽에서 누가 “어험” 하는 소리가 들립니다.', 'surprise'), say('warrior', '야, 안쪽에서 누가 “어험” 하는데?', 'surprise')),
];

export const RATLORD_BEFORE: Step[] = [
  say('ratlord', '어험. 본인은 지나가던 이용자라 하오.'),
  either(say('mage', '머리 위 이름이 빨간색인데요?', 'surprise'), say('rogue', '이름 빨간데. 그거 몹임.'), say('warrior', '이름이 시뻘건데, 이놈아.')),
  say('ratlord', '……요즘은 빨간 별명이 유행이오.', 'sly'),
  say('ratlord', '이용자 손톱을 먹으면 이용자가 된다기에 스무 해를 주워 먹었소.'),
  either(say('mage', '으, 누구 손톱인데요?', 'surprise'), say('warrior', '누구 손톱을 먹었는데?', 'surprise')),
  say('ratlord', '섞였소.', 'sly'),
  say('ratlord', '허나 로그인 창이 나를 받아 주질 않소. 오늘이 지나면 영영 끝이오.', 'cry'),
  say('ratlord', '얼굴 하나만 빌립시다. 잠깐이면 되오!', 'sly'),
];

export const RATLORD_AFTER: Step[] = [
  say('ratlord', '분하오…… 나도 별명 하나 갖고 싶었소.', 'cry'),
  say('ratlord', '“어이, 아무개” 하고 누가 불러 주는 거. 그게 그리 부러웠소.', 'cry'),
  ask(
    { text: '별명은 그냥 지으면 돼요', then: [say('ratlord', '……그냥 지어도 되오? 허락 없이?')] },
    { text: '가입은 아무나 할 수 있어요', then: [say('ratlord', '……아무나? 쥐도 아무나에 드오?')] },
  ),
  either(say('mage', '당연하죠! 저도 아빠 계정인데요, 뭐.', 'laugh'), say('warrior', '당연하지! 내 별명이 무쇠주먹인데 발바닥은 말랑하다.', 'laugh')),
  say('ratlord', '흠. 흐음. 생각해 보겠소. 아이디란 신중히 지어야 하는 법이오.', 'sly'),
];

export const FOXDEN_ENTER: Step[] = [
  either(say('mage', '여기 왜 이렇게 예뻐요? 무서운데 예뻐요.', 'surprise'), say('warrior', '여기는 이상하게 포근하단 말이지.')),
  either(say('taoist', '홀리기 시작하면 그렇게 보인다고 합니다.', 'smile'), say('rogue', '그거 홀린 거임.')),
];

export const FOXDEN_DEEP: Step[] = [
  either(say('mage', '눈이 너무 예뻐서 때리기 미안해요.', 'sad'), say('rogue', '여기 여우들, 잡으면 목도리 줌?')),
  either(say('warrior', '목도리는 무슨. 우리가 물리게 생겼다.', 'laugh', { hero: 'mage' }), say('warrior', '쟤들은 우리 물 때 하나도 안 미안해한다.', 'laugh'), say('taoist', '그럼 목례라도 하고 가시지요.', 'smile')),
];

export const GUMIHO_BEFORE: Step[] = [
  say('gumiho', '쉿. 조용히 지나가 줄래?', 'human'),
  say('gumiho', '천 일 동안 사람 간을 안 먹으면 사람이 되거든.', 'human'),
  either(say('mage', '저희도 지금은 동물인데요?', 'surprise'), say('rogue', '우리도 지금 동물인데.')),
  say('gumiho', '속은 사람이잖아. 나는 속까지 여우고.', 'human'),
  either(say('mage', '오, 며칠 남았어요?', 'smile'), say('rogue', '며칠 남았는데.')),
  say('gumiho', '하루.', 'human'),
  tell('아무도 말을 잇지 못했다.'),
  either(say('rogue', '……서버 오늘 닫히는데.', 'surprise'), say('mage', '……서버는 오늘 닫히는데요.', 'surprise')),
  say('gumiho', '알아.', 'soft'),
  say('gumiho', '구백구십구 일을 참았어. 그러니까 오늘은 화 좀 내도 되지?', 'beast'),
  sfx('foxcry'),
];

export const GUMIHO_AFTER: Step[] = [
  say('gumiho', '졌네. 나한테 구백 번 진 애도 있었는데.', 'soft'),
  say('gumiho', '화내고 나니까 좀 낫다.', 'soft'),
  say('gumiho', '있잖아. 자정까지 있어 줄 거야? 천 일째 되는 거, 누가 봐 줬으면 해서.', 'soft'),
  ask('같이 셀게요', '자정에 봐요'),
  say('gumiho', '약속했다? 여우랑 한 약속은 무서운 거야.', 'human'),
];

export const GOBLIN_ENTER: Step[] = [
  either(say('mage', '장승이 저 째려봐요.', 'surprise'), say('warrior', '저 장승 옛날보다 늙었는데?', 'surprise')),
  say('rogue', '눈 마주치면 통행료 받을 듯.'),
  either(say('taoist', '반달 고개입니다. 곰이 씨름을 걸어오면 피하지 마십시오. 더 크게 걸어옵니다.'), say('warrior', '여기 곰이 씨름 걸면 피하지 마라. 더 크게 건다.')),
];

export const GOBLIN_DEEP: Step[] = [
  either(say('warrior', '여기 곰은 옛날에 마늘이랑 쑥만 먹고 백 일을 버텼다더라.'), say('taoist', '이 고개의 곰은 옛날에 마늘과 쑥만 먹고 백 일을 버텼답니다.')),
  either(say('mage', '어, 그럼 사람 됐어야 하는 거 아니에요?', 'surprise'), say('rogue', '그럼 사람 됐어야 하는 거 아님?')),
  either(say('rogue', '……구십구 일째에 씨름판이 열렸대.', 'smile'), say('taoist', '구십구 일째에 씨름판이 열렸다는군요.', 'smile')),
];

export const DOKKAEBI_BEFORE: Step[] = [
  sfx('laugh'),
  say('dokkaebi', '허허허! 사람이다! 사람이 왔구먼!', 'laugh'),
  say('dokkaebi', '씨름 한판 하세! 마지막으로 한 게, 보자…… 십일 년 전이네!', 'laugh'),
  either(say('rogue', '이기면 뭐 줌?'), say('warrior', '이기면 뭐 주는데?')),
  say('dokkaebi', '내 겨울잠 이불 주지! 지면 한 판 더 하고!', 'grin'),
  either(say('taoist', '이길 때까지 하시겠다는 말씀이군요.', 'smile'), say('mage', '지면 벌이 그거예요?', 'surprise')),
  say('dokkaebi', '자, 샅바 잡게! 내 몸이 쏠리는 쪽을 잘 보라고!', 'laugh'),
];

export const DOKKAEBI_AFTER: Step[] = [
  say('dokkaebi', '아이고, 허허…… 잘 놀았네.', 'content'),
  say('dokkaebi', '요새는 아무도 안 넘어뜨려 주더라고. 다들 지나가기만 하고.', 'content'),
  say('dokkaebi', '하늘문 간다며? 그 쇳덩이 녀석도 심심할 게야. 가서 놀아 주게.', 'grin'),
  ask('같이 가실래요?', '또 놀러 올게요'),
  say('dokkaebi', '부르면 감세. 씨름판이면 어디든!', 'laugh'),
];

export const HAUNT_ENTER: Step[] = [
  either(say('taoist', '여기부터는 이름이 불려도 대답하시면 안 됩니다.'), say('warrior', '여기부터는 이름이 불려도 대답하지 마라.')),
  either(say('mage', '네!', 'smile'), say('rogue', 'ㅇㅇ.')),
  either(say('taoist', '……방금 그런 대답 말입니다.'), say('warrior', '……방금 대답했잖아.', 'surprise')),
];

export const HAUNT_DEEP: Step[] = [
  tell('마루 밑에서 누가 이름을 세고 있다.'),
  either(say('mage', '저 하나도 안 무서워요. 손은 왜 떨리지?', 'surprise'), say('warrior', '안 무섭다. 하나도 안 무섭다. 누가 불 좀 켜라.', 'surprise')),
  either(say('rogue', '귀신보다 월요일이 더 무서움.'), say('taoist', '무서우면 눈을 감으십시오. 저는 뜨고 있겠습니다.', 'smile')),
];

export const REAPER_BEFORE: Step[] = [
  say('reaper', '성함이 어떻게 되십니까.'),
  say('reaper', '아, 대답하지 마십시오. 대답하시면 적어야 합니다.', 'tired'),
  say('reaper', '저승에서 나왔습니다. 떠나신 분들 이름을 적는 일을 합니다.'),
  say('reaper', '오늘은 열두 시까지 모두 적어야 합니다. 야근입니다.', 'tired'),
  either(say('rogue', '……야근. 남 일 같지가 않네.', 'sad'), say('mage', '저승에도 야근이 있어요?', 'surprise')),
  say('reaper', '협조 부탁드립니다. 한 분씩 부르겠습니다.'),
];

export const REAPER_AFTER: Step[] = [
  say('reaper', '……졌군요. 이러면 열두 시까지 못 맞춥니다.', 'tired'),
  tell('까마귀가 명부를 넘긴다. 낯익은 별명이 빼곡하다.'),
  tell('돌주먹. 콩나물국밥. 밤아홉시. 그리고 {나}.'),
  tell('내 이름에는 줄이 그어져 있다. 그 옆에 작은 글씨로 ‘돌아옴’.'),
  say('reaper', '이분들은 탈퇴하신 게 아닙니다. 그냥 안 오시는 겁니다.', 'gentle'),
  say('reaper', '그래서 저는 이분들만 연필로 적습니다.', 'gentle'),
  ask('부르면 올까요?', '지워 주시면 안 돼요?'),
  say('reaper', '지우는 건 제 일이 아닙니다만…… 부르는 거라면 제가 좀 합니다.', 'gentle'),
  say('reaper', '오늘 새로 적을 이름은 없는 걸로 하지요. 시말서는 제가 씁니다.', 'gentle'),
];

export const LAKE_ENTER: Step[] = [
  either(say('mage', '으, 발 젖었어요. 게임인데 왜 진짜 젖은 것 같지?', 'surprise'), say('warrior', '으, 양말 젖은 기분이다. 게임인데.', 'surprise')),
  either(say('rogue', '이무기 있는 데는 안쪽임. 물이 부풀면 튀어나옴.'), say('taoist', '안쪽에 이무기가 있습니다. 물이 부풀면 조심하십시오.')),
];

export const LAKE_DEEP: Step[] = [
  either(say('mage', '서버가 닫히면 여기 물은 다 어디로 가요?', 'sad'), say('rogue', '이 물 깊음? 내 휴대폰 방수 아님.')),
  either(say('taoist', '글쎄요. 오늘은 발밑에 있으니 조심들 하십시오.', 'smile'), say('warrior', '몰라. 오늘은 발밑에 있으니까 조심해라.')),
];

const DRAGON: Step[] = [
  music(null),
  say('imugi', '……방금, 뭐라고 했느냐.', 'hope'),
  either(say('mage', '용이요! 용이다!!', 'laugh'), say('warrior', '용이다!! 용이라고!!', 'laugh')),
  say('taoist', '용이십니다. 틀림없이.', 'smile'),
  sfx('water'),
  tell('늪의 물이 하늘로 거꾸로 쏟아진다.'),
  sfx('wave'),
  show('dragon'),
  music('ending'),
  say('dragon', '…………'),
  say('dragon', '천 년 동안 준비한 말이 있었는데, 잊었다. 고맙다.'),
  sfx('bigroar'),
  show('fly'),
  tell('용이 구름을 걷어차고 날아올랐다.'),
  notice('방금 하늘에 뭐 지나갔는데요?'),
  notice('아 또 전체로 나갔네'),
];

export const IMUGI_BEFORE: Step[] = [
  sfx('hiss'),
  say('imugi', '…………'),
  say('imugi', '또 도망갈 거면 지금 가라. 뛰다가 넘어지면 위험하다.'),
  either(say('warrior', '안 도망가는데?'), say('mage', '안 도망가는데요?')),
  say('imugi', '……안 간다고?', 'hope'),
  say('imugi', '천 년을 기다렸는데 오늘이 마지막 밤이라 하더구나. 그럼 나는 끝까지 이무기다.'),
  say('imugi', '덤벼라. ……아니, 덤벼 주겠느냐.'),
];

export const IMUGI_AFTER: Step[] = [
  say('imugi', '……졌구나. 안 도망가 줘서 고맙다.'),
  say('imugi', '누가 나를 보고 한 번만 제대로 불러 주면, 나는 용이 된다.', 'hope'),
  say('imugi', '다들 “이무기다!” 하고 뛰더구나. 틀린 말은 아니다만.', 'hope'),
  tell('이무기가 이쪽을 본다. 커다란 눈에 물이 고였다.'),
  ask(
    { text: '용이다!', flag: 'dragon', then: DRAGON },
    {
      text: '이무기다!',
      then: [
        say('imugi', '……그래. 알고 있었다.'),
        either(say('mage', '아니 거기서 그걸 그렇게 말해요?!', 'angry'), say('warrior', '야, 그걸 그렇게 말하냐!', 'angry')),
        tell('이무기가 천천히 물속으로 가라앉는다. 지금이라도 부를 수 있다.'),
        ask({ text: '잠깐만! 용이다!', flag: 'dragon', then: DRAGON }, gesture('말없이 손을 흔든다', [say('imugi', '……인사는 처음 받아 본다. 그걸로 됐다.', 'hope')])),
      ],
    },
  ),
];

/** 두 바퀴째부터 이무기를 다시 부를 때 */
export const IMUGI_AGAIN: Step[] = [
  say('imugi', '왔구나. 오늘은 나를 뭐라고 불러 줄 테냐.', 'hope'),
  ask({ text: '용이다!', flag: 'dragon', then: DRAGON }, { text: '이무기다!', then: [say('imugi', '……그래. 내일 또 물으마.', 'hope')] }),
];

/** 주인을 다시 만났을 때 하는 말. 두 바퀴째부터 나온다 */
export const AGAIN: Record<string, Step[]> = {
  tusk: [sfx('snort'), say('tusk', '꿀! 꿀꿀!'), tell('반가운 모양이다. 땅을 긁는다.')],
  ratlord: [say('ratlord', '어험. 진짜사람1이오. 오늘도 얼굴 좀 빌립시다!', 'sly')],
  gumiho: [say('gumiho', '천 일 채웠는데 왜 또 싸우냐고? 심심하잖아.', 'human')],
  dokkaebi: [sfx('laugh'), say('dokkaebi', '허허! 기다렸네! 한 판 더!', 'laugh')],
  reaper: [say('reaper', '안녕하십니까. 오늘은 출석만 부르겠습니다.', 'gentle')],
  imugi: [say('dragon', '용이다만, 몸은 풀어야지.', undefined, { flag: 'dragon' }), say('imugi', '안 도망가는 녀석들이 왔구나.', undefined, { not: 'dragon' })],
  bulgasari: [
    tell('작아졌던 불가살이가 마을의 못을 다 주워 먹고 다시 커졌다.', { not: 'buddy:mini' }),
    tell('작은 불가살이가 못을 주워 먹더니 다시 커졌다. 이번에는 거들지 못한다.', { flag: 'buddy:mini' }),
    tell('꼬리를 흔든다. 땅이 울린다.')],
};
