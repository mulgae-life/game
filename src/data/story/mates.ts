import { ask, either, emote, say, sfx, tell, type Step } from './step';

// 세 해 전 그 밤 뒤로 흩어진 이웃을 다시 만나는 장면. 저마다 숨기는 것이 하나씩 있다.
// 주인공의 직업에 따라 합류하는 차례가 달라서 차례별로 적는다

/** 첫째. 풀밭에서 만난다 */
export const FIRST: Record<'warrior' | 'taoist', Step[]> = {
  warrior: [
    emote('warrior', 'alert'),
    say('warrior', '어? 어어? 너, 버들골의 {나} 아니냐!', 'surprise'),
    tell('무쇠주먹. 세 해 전 그 밤 뒤로 마을을 떠난 이웃이다.'),
    ask(
      { text: '여기서 뭐 해요?', then: [say('warrior', '어…… 산책. 칼 들고 하는 산책.', 'laugh')] },
      { text: '살쪘네요', then: [say('warrior', '백 일 넘게 설음식만 얻어먹었다. 너도 먹어 봐라.', 'laugh')] },
    ),
    say('warrior', '칼은 빌린 거다. 내 칼은 어디 뒀는지 까먹었거든!', 'laugh'),
    say('warrior', '하늘문에 간다고? ……쇠 먹는 그놈 때문이냐.'),
    tell('설마 그 녀석이냐고는, 둘 다 차마 묻지 못했다.'),
    say('warrior', '앞은 내가 설게. 이번에는 딴 데 안 보고.', 'smile'),
  ],
  taoist: [
    emote('taoist', 'alert'),
    say('taoist', '……{나} 님 아니십니까.', 'surprise'),
    tell('동동주한잔. 세 해 전 그 밤 뒤로 마을을 떠난 이웃이다.'),
    ask(
      { text: '어디 가는 길이에요?', then: [say('taoist', '집에 갑니다. 백 일이 넘도록 가는 중입니다.', 'sad')] },
      { text: '잘 지냈어요?', then: [say('taoist', '백 일 넘게 같은 날을 지냈습니다. 잘 지냈다고 해야겠지요.', 'smile')] },
    ),
    say('taoist', '하늘문에 가십니까. ……쇠 먹는 짐승 때문입니까.'),
    tell('설마 그 녀석이냐고는, 둘 다 차마 묻지 못했다.'),
    say('taoist', '다친 데는 제가 보겠습니다. 이번에는 끝까지 보겠습니다.', 'smile'),
  ],
};

/** 둘째. 쥐굴에서 만난다 */
export const SECOND: Record<'warrior' | 'rogue' | 'mage' | 'taoist', Step[]> = {
  // 곁에 동동주한잔이 있다
  warrior: [
    sfx('blunt'),
    tell('굴 안쪽에서 누가 쥐를 맨손으로 던지고 있다.'),
    say('warrior', '이야압!! ……어? 너, 버들골의 {나} 아니냐!', 'surprise'),
    say('taoist', '방금 쥐를 던지셨습니까.', 'surprise'),
    tell('무쇠주먹. 세 해 전 그 밤 뒤로 마을을 떠난 이웃이다.'),
    say('warrior', '내 칼을 어디 뒀는지 까먹었거든!', 'laugh'),
    ask('콩이를 찾으러 가요', '콩이 보러 하늘문에 같이 가요'),
    say('warrior', '……콩이? 그 콩이가 살아 있다고?', 'surprise'),
    say('warrior', '간다. 나도 그 녀석한테 볼일이 있다. 앞은 내가 설게!'),
  ],
  // 곁에 무쇠주먹이 있다
  rogue: [
    tell('어두운 구석에서 달그락 소리가 난다.'),
    say('rogue', '쉿. 지금 일하는 중임.'),
    say('warrior', '……쥐 곳간 터는 게 일이냐?', 'surprise'),
    say('rogue', '쥐가 훔친 걸 도로 훔치는 거임. 그럼 안 훔친 거임.'),
    tell('그림자밟기. 세 해 전 그 밤 뒤로 마을을 떠난 이웃이다.'),
    ask('콩이를 찾으러 가요', '콩이 보러 하늘문에 같이 가요'),
    say('rogue', '콩이가 살아 있음?', 'surprise'),
    say('rogue', '……감. 못 몇 개 챙겨 가겠음. 좋아했으니까.', 'smile'),
    tell('콩이가 못을 좋아한 것을 어떻게 아느냐고 묻자, 딴 데를 본다.'),
  ],
  // 곁에 동동주한잔이 있다
  mage: [
    sfx('fire'),
    say('mage', '으아악! 불! 불 껐어요! 껐다고요!', 'surprise'),
    say('taoist', '소매에 아직 붙어 있습니다.', 'surprise'),
    say('mage', '어? {나} 님! 와, 세 해 만이에요!', 'laugh'),
    tell('불장난금지. 세 해 전 그 밤 뒤로 마을을 떠난 이웃이다.'),
    say('mage', '별명이요? 아빠가 지었어요. 뜻은 그대로고요.', 'smile'),
    ask('콩이를 찾으러 가요', '콩이 보러 하늘문에 같이 가요'),
    say('mage', '……콩이가 살아 있어요?', 'sad'),
    tell('불장난금지가 등잔을 뒤로 감춘다.'),
    say('mage', '갈래요. 저 꼭 가야 돼요.'),
  ],
  // 곁에 무쇠주먹이 있다
  taoist: [
    tell('굴 한가운데에 돗자리를 펴고 앉은 사람이 있다.'),
    say('taoist', '아, 오셨습니까. 앉으시지요.', 'smile'),
    say('warrior', '아니, 여기 쥐굴이야! 쥐 나온다고!', 'surprise'),
    say('taoist', '압니다. 옆에 한 마리 앉아 있습니다. 조용한 녀석입니다.'),
    tell('동동주한잔. 세 해 전 그 밤 뒤로 마을을 떠난 이웃이다.'),
    ask('콩이를 찾으러 가요', '콩이 보러 하늘문에 같이 가요'),
    say('taoist', '……콩이가 살아 있습니까.', 'surprise'),
    say('taoist', '돗자리 접겠습니다. 저도 만나서 할 말이 있습니다.', 'sad'),
  ],
};

/** 셋째. 여우굴에서 만난다. 도적 아니면 주술사다 */
export const THIRD: Record<'rogue' | 'mage', Step[]> = {
  rogue: [
    sfx('coin'),
    tell('바닥에 떨어진 엽전이 하나씩 사라지고 있다.'),
    either(say('warrior', '거기 누구야!', 'angry'), say('mage', '으악, 돈 귀신이다!', 'surprise')),
    say('rogue', '지나가던 사람임. 이 돈은 원래 내 거고.'),
    say('taoist', '방금 주우시는 것을 보았습니다만.'),
    say('rogue', '줍기 전부터 마음속으로 내 거였음.', 'smile'),
    tell('그림자밟기. 세 해 전 그 밤 뒤로 마을을 떠난 이웃이다.'),
    ask('콩이를 찾으러 가요', '콩이 보러 하늘문에 같이 가요'),
    say('rogue', '콩이가 살아 있음?', 'surprise'),
    say('rogue', '……감. 못 몇 개 챙겨 가겠음. 좋아했으니까.', 'smile'),
    tell('콩이가 못을 좋아한 것을 어떻게 아느냐고 묻자, 딴 데를 본다.'),
  ],
  mage: [
    sfx('fire'),
    say('mage', '여우야 미안해! 꼬리에 붙을 줄은 몰랐어!', 'surprise'),
    say('warrior', '불이야! 누가 물 좀 가져와!', 'surprise'),
    say('mage', '껐어요! 저 이제 불 잘 꺼요! ……어? {나} 님!', 'laugh'),
    tell('불장난금지. 세 해 전 그 밤 뒤로 마을을 떠난 이웃이다.'),
    either(say('taoist', '많이 컸군요.', 'smile'), say('rogue', '많이 컸음.', 'smile')),
    ask('콩이를 찾으러 가요', '콩이 보러 하늘문에 같이 가요'),
    say('mage', '……콩이가 살아 있어요?', 'sad'),
    tell('불장난금지가 등잔을 뒤로 감춘다.'),
    say('mage', '갈래요. 저 꼭 가야 돼요.'),
  ],
};
