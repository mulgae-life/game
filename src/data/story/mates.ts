import { ask, either, emote, say, sfx, tell, type Step } from './step';

// 네 이용자를 처음 만나는 장면. 주인공의 직업에 따라 합류하는 차례가 달라서 차례별로 적는다

/** 첫 동료. 풀밭에서 만난다 */
export const FIRST: Record<'warrior' | 'taoist', Step[]> = {
  warrior: [
    emote('warrior', 'alert'),
    say('warrior', '어? 어어?', 'surprise'),
    say('warrior', '사람이다!! 야, 진짜 사람이야? 아무 말이나 해 봐!', 'surprise'),
    ask(
      { text: '아무 말', then: [say('warrior', '푸하하! 사람 맞네! 프로그램은 농담을 못 하거든.', 'laugh')] },
      { text: '안녕하세요', then: [say('warrior', '인사도 하네! 문지기는 26년째 성문 얘기만 하는데.', 'laugh')] },
    ),
    say('warrior', '나 무쇠주먹. 고3 때 여기서 살았다. 덕분에 재수했지.', 'smile'),
    say('warrior', '이건 빌린 칼이다. 내 칼은 창고에 있는데 창고 비밀번호를 까먹었거든!', 'laugh'),
    say('warrior', '마지막 날이라 들어와 봤는데 다람쥐밖에 없잖아. 같이 가자!'),
    say('warrior', '앞은 내가 설게. 옛날부터 그랬어.', 'smile'),
  ],
  taoist: [
    emote('taoist', 'alert'),
    say('taoist', '……잠깐만요. 방금 움직이셨지요?', 'surprise'),
    say('taoist', '저 말고 움직이는 사람을 여섯 달 만에 봅니다.', 'surprise'),
    ask(
      { text: '저도 놀랐어요', then: [say('taoist', '놀란 사람이 둘이니 이제 덜 무섭습니다.', 'smile')] },
      { text: '사람 맞습니다', then: [say('taoist', '다행입니다. 허수아비한테 인사한 적이 있어서요.', 'laugh')] },
    ),
    say('taoist', '동동주한잔입니다. 매일 밤 아홉 시면 접속합니다. 26년째지요.', 'smile'),
    say('taoist', '오늘은 마지막 날이라 일찍 왔습니다.'),
    say('taoist', '혼자 걷기에는 넓은 풀밭입니다. 같이 가시겠습니까?', 'smile'),
  ],
};

/** 둘째 동료. 쥐굴에서 만난다 */
export const SECOND: Record<'warrior' | 'rogue' | 'mage' | 'taoist', Step[]> = {
  // 곁에 동동주한잔이 있다
  warrior: [
    sfx('blunt'),
    tell('굴 안쪽에서 누가 쥐를 맨손으로 던지고 있다.'),
    say('warrior', '이야압!! ……어? 사람이다! 사람이 왔다!', 'surprise'),
    say('taoist', '저기, 방금 쥐를 던지셨습니까.', 'surprise'),
    say('warrior', '칼이 창고에 있는데 창고 비밀번호를 까먹었거든!', 'laugh'),
    ask('불가살이 잡으러 갈래요?', '남는 칼 줄게요. 불가살이 잡으러 가요'),
    say('warrior', '……불가살이? 야. 나 그거 깨려다가 재수했다.', 'surprise'),
    say('warrior', '무쇠주먹이다. 앞은 내가 설게!', 'smile'),
  ],
  // 곁에 무쇠주먹이 있다
  rogue: [
    tell('어두운 구석에서 자판 소리가 난다. 타닥, 타다닥.'),
    say('rogue', '말 걸지 마. 지금 야근 중임.'),
    say('warrior', '……여기 쥐굴인데?', 'surprise'),
    say('rogue', '회사야. 창 작게 띄워 놓고 하는 중. 팀장이 뒤에 있음.'),
    ask('불가살이 잡으러 가는데요', '불가살이 잡을 도적 구해요'),
    say('rogue', '불가살이?', 'surprise'),
    say('rogue', '……팀장 갔다. 그림자밟기임. 전리품은 똑같이 나누는 걸로.', 'smile'),
    say('rogue', '중간에 멈추면 팀장 온 거니까 놀라지 말고.'),
  ],
  // 곁에 동동주한잔이 있다
  mage: [
    sfx('fire'),
    say('mage', '으아악! 불! 불 껐어요! 껐다고요!', 'surprise'),
    say('taoist', '괜찮으십니까. 소매에 아직 붙어 있습니다.', 'surprise'),
    say('mage', '헐, 사람! 진짜 이용자예요? 대박. 저 오늘 처음 봐요!', 'laugh'),
    say('mage', '이거 아빠 계정이거든요. 별명이 왜 불장난금지인지 방금 알았어요.', 'smile'),
    ask('불가살이 잡으러 갈래요?', '불가살이라고 들어 봤어요?'),
    say('mage', '아빠가 이 게임 얘기만 하면 혼자 웃어요. 왜 웃는지 궁금해서요.'),
    say('mage', '불가살이도 아빠가 말했어요! 백 번 졌대요. 갈래요, 갈래요!', 'laugh'),
  ],
  // 곁에 무쇠주먹이 있다
  taoist: [
    tell('굴 한가운데에 돗자리를 펴고 앉은 사람이 있다.'),
    say('taoist', '아, 오셨습니까. 앉으시지요.', 'smile'),
    say('warrior', '아니, 여기 쥐굴이야! 쥐 나온다고!', 'surprise'),
    say('taoist', '압니다. 옆에 한 마리 앉아 있습니다. 조용한 녀석입니다.'),
    say('taoist', '동동주한잔입니다. 26년 다니다 보니 안 앉아 본 데가 없습니다.', 'smile'),
    ask('불가살이는 가 보셨어요?', '불가살이 잡으러 가실래요?'),
    say('taoist', '……거기는 혼자 갈 수 있는 데가 아니더군요.', 'sad'),
    say('taoist', '돗자리 접겠습니다. 잠깐이면 됩니다.', 'smile'),
  ],
};

/** 셋째 동료. 여우굴에서 만난다. 도적 아니면 주술사다 */
export const THIRD: Record<'rogue' | 'mage', Step[]> = {
  rogue: [
    sfx('coin'),
    tell('바닥에 떨어진 엽전이 하나씩 사라지고 있다.'),
    either(say('warrior', '거기 누구야!', 'angry'), say('mage', '으악, 돈 귀신이다!', 'surprise')),
    say('rogue', '지나가던 회사원임. 이 돈은 원래 내 거고.'),
    say('taoist', '방금 주우시는 것을 보았습니다만.'),
    say('rogue', '줍기 전부터 마음속으로 내 거였음.', 'smile'),
    ask('불가살이 잡으러 가요', '불가살이 전리품, 나눠 드려요'),
    say('rogue', '……불가살이면 전리품이 26년 치 쌓여 있겠네.', 'surprise'),
    say('rogue', '그림자밟기임. 야근 중이라 가끔 멈춤. 팀장이 지나가면 그럼.', 'smile'),
  ],
  mage: [
    sfx('fire'),
    say('mage', '여우야 미안해! 꼬리에 붙을 줄은 몰랐어!', 'surprise'),
    say('warrior', '불이야! 누가 물 좀 가져와!', 'surprise'),
    say('mage', '헐, 세 명이다! 이 게임에 사람이 세 명이나 있었어요?', 'laugh'),
    say('mage', '저 중학생이고요, 이거 아빠 계정이에요. 몰래 하는 건 아니고요. ……몰래요.', 'smile'),
    either(say('taoist', '못 들은 것으로 하겠습니다.', 'smile'), say('rogue', '못 들은 걸로 해 줌.', 'smile')),
    ask('불가살이 잡으러 갈래요?', '그 불, 불가살이한테 쓸래요?'),
    say('mage', '아빠가 백 번 졌다는 그거요? 제가 이기면 용돈 오르려나.', 'laugh'),
  ],
};

/** 주인공과 직업이 같아 마을에 남는 사람. 첫 사냥터를 다녀오면 버드나무 아래에 와 있다 */
export const STAY: Record<'warrior' | 'rogue' | 'mage' | 'taoist', Step[]> = {
  warrior: [
    emote('warrior', 'alert'),
    say('warrior', '어, 전사다! 나도 전사인데! 무쇠주먹이라고 한다.', 'laugh'),
    say('warrior', '불가살이? 나 그거 깨려다가 재수했는데.', 'surprise'),
    say('warrior', '같이 가고 싶은데, 칼 넣어 둔 창고 비밀번호를 까먹었다. 여긴 내가 볼게.', 'laugh'),
    say('warrior', '누가 돌아오면 버드나무 밑에서 내가 제일 먼저 인사해 주마!', 'smile'),
  ],
  rogue: [
    say('rogue', '어. 도적이네. 나도 도적임. 그림자밟기.'),
    say('rogue', '도적이 둘이면 전리품 나눌 때 싸움 남. 난 여기 있을게.', 'smile'),
    say('rogue', '야근 중이라 어차피 멀리 못 감. 팀장 오면 나무 뒤에 숨으면 되고.'),
    say('rogue', '누가 오나 보고 있겠음. 옛날에 신세 진 사람이 있어서.'),
  ],
  mage: [
    emote('mage', 'alert'),
    say('mage', '헐, 저랑 똑같은 주술사! 안녕하세요, 불장난금지예요!', 'laugh'),
    say('mage', '아빠 계정인데, 숙제 켜 놓고 몰래 하는 거라 멀리는 못 가요.', 'smile'),
    say('mage', '대신 여기서 사람들 오면 제가 제일 먼저 인사할게요!', 'laugh'),
    say('mage', '불가살이 잡으면 꼭 말해 주세요. 아빠한테 자랑하게.', 'smile'),
  ],
  taoist: [
    say('taoist', '오셨습니까. 동동주한잔이라고 합니다.', 'smile'),
    say('taoist', '이 나무 아래가 제 자리입니다. 매일 밤 아홉 시, 26년째지요.'),
    say('taoist', '같이 가고 싶지만 아홉 시에는 여기 있어야 합니다. 버릇입니다.', 'smile'),
    say('taoist', '누가 돌아오면 제가 맞이하겠습니다. 다녀오십시오.', 'smile'),
  ],
};
