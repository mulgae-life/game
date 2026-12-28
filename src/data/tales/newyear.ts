import { ask, either, emote, jingle, own, say, sfx, shout, tell, type Step } from '../story/step';
import { answer, type Tale } from './def';

// 새해가 온 뒤의 곁 이야기

export const bow: Tale = {
  id: 'bow', name: '콩이의 첫 세배', opens: { newyear: true },
  stages: [
    {
      id: 'cakes', at: { place: 'inn' }, todo: '주모가 떡을 한 보따리 싸 놓고 콩이를 찾는다. 주막에 들른다.',
      steps: [
        say('jumo', '설이라 북적여서, 성 밖에는 아직 세배를 못 갔지요?'),
        tell('주모가 김이 나는 쑥떡 보따리를 내민다.'),
        say('jumo', '콩이도 한 살 먹었으니, 이웃들한테 세배하러 가야지요.'),
        say('bulgasari', '……?'),
        tell('콩이가 보따리에 코를 대고 킁킁거린다. 못 냄새는 안 난다.'),
        either(say('mage', '콩이야, 쇠 말고 떡도 먹어 볼래?', 'laugh'), say('rogue', '떡 주면 풀밭 녀석들도 좋아할 듯.', 'smile')),
        say('jumo', '혼자 가면 쑥스러우니, 떡으로 사귄 친구를 하나 데려가요.'),
        say('jumo', '외엄니 어른께도 꼭 들르고요. 엄니 값이 있잖아요.'),
      ],
    },
    {
      id: 'share', at: { floor: 'meadow1', stand: { mob: 'squirrel' } }, buddy: true, todo: '풀밭 1층의 이웃들에게 떡을 나눈다.',
      steps: [
        tell('쑥떡 보따리를 풀자 떡으로 사귄 길동무가 먼저 코를 내민다.'),
        tell('풀밭 다람쥐도 고개를 빼꼼 내민다. 꼬리 끝이 하얗다.'),
        tell('내 다리 뒤에 숨어 있던 콩이가 떡 하나를 코로 밀어 준다.'),
        say('bulgasari', '……!'),
        sfx('eat'),
        tell('다람쥐가 떡을 받아 들고, 콩이한테 꾸벅 절을 한다.'),
        tell('콩이도 절을 한다. 너무 깊이 해서 한 바퀴 굴렀다.'),
        either(say('warrior', '세배는 그렇게 하는 거 아니다! ……아니, 그게 낫네.', 'laugh'), say('taoist', '절을 저리 깊이 하니, 복을 많이 받겠습니다.', 'smile')),
      ],
    },
    {
      id: 'elder', at: { floor: 'meadow2', stand: { lord: 'tusk' } }, todo: '풀밭 2층의 외엄니에게 세배하러 간다.',
      steps: [
        tell('외엄니가 새 엄니를 갈다가 고개를 든다. 콩이가 움찔한다.'),
        tell('그믐에 저 엄니를 씹어 놓은 것이 콩이다.'),
        say('tusk', '꿀. 너.'),
        tell('콩이가 입에서 굽은 못을 하나 꺼내, 외엄니 앞에 내려놓는다.'),
        tell('그리고 앞발을 모으고, 땅에 코를 콕 박는다.'),
        say('tusk', '꿀……?'),
        tell('외엄니가 못 냄새를 맡더니, 코로 도로 밀어 준다.'),
        say('tusk', '못. 너 먹어. 떡. 나 두 점.'),
        either(say('rogue', '엄니 값, 쑥떡 두 점으로 퉁쳤음.', 'smile'), say('mage', '화해했어요! 콩이 머리도 쓰다듬어 줘요!', 'laugh')),
      ],
    },
    {
      id: 'gift', at: { place: 'willow' }, todo: '버드나무 아래에서 콩이에게 새해 선물을 준다.',
      steps: [
        tell('세배를 마치고 버드나무 아래. 콩이가 떡국 그릇 옆에 앉았다.'),
        say('jumo', '세배 잘하고 왔어요? 그럼 세뱃돈 줄 차례네요.'),
        tell('콩이는 돈을 먹는다. 다른 것을 주기로 했다.'),
        ask(
          {
            text: '방울 두 개를 콩이와 나눠 찬다', gesture: true, flag: answer('bow', 'bell'),
            then: [sfx('coin'), tell('짤랑. 콩이가 제 목에서 나는 소리에 놀라 돌아본다.'), tell('남은 하나는 내 허리에 찼다. 길동무들이 소리를 듣고 모여든다.')],
          },
          {
            text: '처음 구부려 준 못을 걸어 준다', gesture: true, flag: answer('bow', 'nail'),
            then: [tell('콩이가 목에 걸린 못을 핥는다. 이번에는 씹지 않는다.'), tell('콩이가 새 못을 하나 물고 와서, 콩알만 하게 구부려 내게 준다.')],
          },
        ),
        emote('bulgasari', 'heart'),
        say('jumo', '아이고, 예뻐라. 한 살 더 먹었으니 떡국 한 숟갈 더!'),
      ],
    },
  ],
  gifts: [{ on: answer('bow', 'bell'), gift: { charm: 'bowbell' } }, { on: answer('bow', 'nail'), gift: { charm: 'bentnail' } }],
};

const FOE = '돌주먹';
const ME = { hero: 'warrior' } as const;
const WIN = answer('match', 'win');
const LOSE = answer('match', 'lose');
export const match: Tale = {
  id: 'match', name: '다시 여는 결승', opens: { newyear: true },
  stages: [
    {
      id: 'dare', at: { folk: 'f1' }, todo: '버들골에 온 돌주먹이 할 말이 있는 눈치다.',
      steps: [
        shout(FOE, '세 해 전 결승 말이야. 난 아직도 찜찜해.'),
        say('warrior', '두리번거리다 졌다며. 나 찾느라.', 'sad'),
        tell('돌주먹은 그날, 나를 찾느라 두리번거리다 졌다.', ME),
        shout(FOE, '그러니까 다시 하자. 이번에는 딴 데 안 볼게.'),
        say('warrior', '좋다! 이번에는 내가 직접 나간다!', 'laugh'),
        own('warrior', '좋다! 이번에는 내가 직접 나간다', '이번에는 딴 데 안 보고 붙는다'),
        say('dokkaebi', '심판은 나일세! 이불도 걸겠네! 두 채!', 'laugh'),
        shout(FOE, '근데 샅바가 없어. 풀밭 씨름판에 두고 왔거든. 세 해 전에.'),
        either(say('rogue', '세 해면 풀이 됐을 듯.'), say('mage', '세 해나요? 아직 있을까요?', 'surprise')),
      ],
    },
    {
      id: 'sash', at: { floor: 'meadow1', stand: { props: ['glint0'] } }, todo: '성 밖 풀밭 1층의 옛 씨름판에서 샅바를 찾는다.',
      steps: [
        tell('씨름판 자리에 풀이 무릎까지 자랐다. 모래 밑에 붉은 천이 있다.'),
        tell('옛 샅바다. 안쪽에 두 사람의 이름이 나란히 적혀 있다.'),
        say('warrior', '……이거, 둘이 번갈아 매던 거다. 하나밖에 없어서.', 'sad'),
        tell('돌주먹과 번갈아 매던 것이다. 그때는 하나밖에 없었다.', ME),
        either(say('rogue', '세 해 묵은 땀 냄새 남. 빨고 가셈.', 'surprise'), say('mage', '으, 냄새. 빨고 가면 안 돼요?', 'surprise')),
        tell('헛간 쪽에서 바람이 분다. 이제는 탄내가 나지 않는다.'),
      ],
    },
    {
      id: 'bout', at: { place: 'willow' }, todo: '샅바를 들고 버드나무 아래로 간다. 온 마을이 기다린다.',
      steps: [
        tell('버드나무 아래에 모래를 깔았다. 온 마을이 둘러앉았다.'),
        say('dokkaebi', '자아, 왼쪽 무쇠주먹! 오른쪽 돌주먹!', 'laugh', { other: 'warrior' }),
        say('dokkaebi', '자아, 왼쪽 {나}! 오른쪽 돌주먹!', 'laugh', ME),
        shout(FOE, '딴 데 보지 마라.'),
        say('warrior', '너나.', 'smile'),
        own('warrior', '너나', '너만 본다'),
        tell('두 사람이 샅바를 맞잡고 이마를 맞댄다.'),
        ...round({ other: 'warrior' }, '무쇠주먹을 응원한다', '돌주먹을 응원한다', '무쇠주먹이 확 당긴다. 돌주먹의 발이 뜬다. 모래가 튄다.', '돌주먹이 버틴다. 무쇠주먹이 먼저 웃음을 터뜨리다 넘어간다.'),
        ...round(ME, '앞으로 쏠릴 때 확 당긴다', '끝까지 버텨 본다', '돌주먹의 발이 뜬다. 모래가 튄다. 온 마을이 일어섰다.', '버티고 버티다, 돌주먹과 눈이 마주쳐 웃음이 터졌다. 졌다.'),
        jingle('win'),
        say('dokkaebi', '승부 났네! 이긴 놈도 진 놈도 이불 한 채씩!', 'laugh'),
        shout(FOE, '야. 세 해 전에 네가 봤으면, 내가 이겼다.'),
        say('warrior', '알아. ……미안했다.', 'smile'),
        tell('안다고 했다. 미안했다고도 했다. 세 해 걸린 말이다.', ME),
        tell('돌주먹이 샅바를 반으로 갈라 하나를 건넨다. 이제 둘이다.'),
      ],
    },
  ],
  gifts: [{ on: WIN, gift: { gear: 'sashblade' } }, { on: LOSE, gift: { gear: 'finalmail' } }],
};

/** 씨름 한 판. 무쇠주먹이 주인공이면 어떻게 겨룰지를, 아니면 누구를 응원할지를 고른다 */
function round(when: Step['when'], first: string, second: string, won: string, lost: string): Step[] {
  return [{ ...ask({ text: first, flag: WIN, then: [tell(won)] }, { text: second, flag: LOSE, then: [tell(lost)] }), when }];
}

/** 이름을 하나 골라 부르면 그 이름으로 대답한다 */
const call = (key: string, name: string, turn: string, reply: string): { text: string; flag: string; then: Step[] } => ({
  text: `“${name}” 하고 부른다`, flag: answer('names', key), then: [sfx('name'), tell(turn), shout(name, reply)],
});

export const names: Tale = {
  id: 'names', name: '이름 없음', opens: { newyear: true },
  stages: [
    {
      id: 'later', at: { folk: 'gm' }, todo: '하늘문 서기가 종이 석 장을 들고 망설인다. 말을 건다.',
      steps: [
        say('gm', '벽보를 정리하다가 찾았어요. 그리다 만 아이들이에요.', 'sad'),
        tell('종이 석 장이다. 이름 자리마다 “나중에”라고 적혀 있다.'),
        say('gm', '나중에 지어 주려고 했는데…… 그게 아홉 해 전이에요.', 'sad'),
        either(say('mage', '아홉 해나 기다렸어요?', 'sad'), say('warrior', '아홉 해? ……오래 기다렸네.', 'sad')),
        say('gm', '지금은 하늘문 둘레의 제 그림방에 있어요.', 'sad'),
        say('gm', '제가 가면 미안해서 말이 안 나와요. 대신 불러 주실래요?', 'sad'),
        ask('뭐라고 부를까요?', '이름은 직접 지어 주셔야죠'),
        say('gm', '부르는 사람이 보고 지은 이름이 제일 좋아요.', 'smile'),
      ],
    },
    {
      id: 'call', at: { floor: 'testroom1', stand: { props: ['oneear0', 'backview0', 'nocolor0'] } }, beat: 'finalking', todo: '서기의 그림방에서 그리다 만 셋을 찾는다.',
      steps: [
        tell('셋이 벽을 보고 서 있다. 하나는 귀가 한쪽뿐이다.'),
        tell('하나는 색이 없다. 하나는 뒷모습밖에 없다.'),
        shout('뒷모습', '저희 차례예요?'),
        either(say('taoist', '얼마나 기다리셨습니까.', 'sad'), say('mage', '얼마나 기다렸어요?', 'sad')),
        shout('뒷모습', '부르실 때까지요.'),
        tell('귀가 한쪽뿐인 아이가 먼저 고개를 든다.'),
        ask(
          call('ear-a', '한쪽이', '귀가 하나 더 돋는다. 짝짝이다.', '이제 두 쪽인데, 이름은 그대로 할래요!'),
          call('ear-b', '귀동이', '귀가 하나 더 돋는다. 짝짝이다.', '잘 들려요! 제 이름이요!'),
        ),
        tell('색이 없는 아이가 한 걸음 나온다.'),
        ask(
          call('hue-a', '첫눈', '색이 번진다. 선 밖으로 조금 삐져나간다.', '하얀 이름인데, 저는 알록달록해요!'),
          call('hue-b', '맹물', '색이 번진다. 선 밖으로 조금 삐져나간다.', '맹물인데 색이 있어요! 이상해요! 좋아요!'),
        ),
        tell('뒷모습은 가만히 서 있다. 등이 조금 떨린다.'),
        ask(
          call('back-a', '돌이', '뒷모습이 천천히, 돌아선다.', '앞은 처음이라 떨리네요. 이상해요?'),
          call('back-b', '먼저', '뒷모습이 천천히, 돌아선다.', '맨날 나중이었는데, 먼저래요. ……제 얼굴, 이상해요?'),
        ),
        either(say('mage', '아뇨. 저희 중에 제일 잘생겼어요.', 'smile'), say('taoist', '아니요. 여기서 제일 훤칠하십니다.', 'smile')),
        tell('셋이 손을 잡고 버들골 쪽으로 걸어간다.'),
        tell('문간에 붓 한 자루가 놓여 있다. 쪽지에는 “고마워요”뿐이다.'),
      ],
    },
  ],
  gifts: [{ gift: { charm: 'paintbrush' } }],
};
