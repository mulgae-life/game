import { ask, either, own, say, sfx, shout, tell, type Step } from '../story/step';
import { answer, type Tale } from './def';

// 반달 고개부터 이무기 늪까지의 곁 이야기. 도적, 도사, 주술사의 편은 그 사람이 주인공일 때 지문이 대신 말한다

const SCHOLAR = '과거보러감';
const GRANNY = '할머니';
const EGG = '달걀귀신';

export const exam: Tale = {
  id: 'exam', name: '내일은 무슨 날인가', opens: { lords: 4 },
  stages: [
    {
      id: 'leak', at: { floor: 'goblin1', stand: { user: 'g3' } }, todo: '반달 고개 1층에 주저앉은 과거보러감에게 말을 건다.',
      steps: [
        tell('갓을 비뚜름하게 쓴 사람이 고갯마루에 주저앉아 있다.'),
        shout(SCHOLAR, '큰일 났어요!!!!! 과거 시험 문제가 새어 나갔대요!!!!!'),
        shout(SCHOLAR, '족제비 대감이 사 갔대요!!!!! 되찾기 전에는 시험도 없대요!!!!!'),
        either(say('rogue', '그거 훔쳐 오면 되는 거임?', 'smile'), say('mage', '그럼 되찾아 오면 보는 거예요?', 'surprise'), say('warrior', '그럼 뺏어 오면 되겠네!', 'laugh')),
        shout(SCHOLAR, '봉투는 뜯지 마시고요!!!!! ……조금만 뜯어 보시든가요.'),
        ask('되찾아 올게요', { text: '공부는 다 했어요?', then: [shout(SCHOLAR, '백 일이나 했는데요!!!!! 하루만 더 있으면 돼요!!!!!')] }),
        tell('족제비 대감은 오소리 굴을 차지하고 산다.'),
      ],
    },
    {
      id: 'paper', at: { floor: 'badgerden1', stand: { lord: 'weaselking' } }, beat: 'weaselking', todo: '족제비 대감에게서 과거 시험 문제를 되찾는다.',
      steps: [
        say('weaselking', '아, 그 봉투? 사 놓고 보니 쓸모가 없더군. 가져가게.', 'caught'),
        tell('봉투는 이미 뜯어져 있다. 시험 문제는 한 줄이다.'),
        tell('“내일은 무슨 날인가.”'),
        either(say('rogue', '……이게 문제임?', 'surprise'), say('mage', '……이게 문제예요?', 'surprise'), say('warrior', '……이게 문제야?', 'surprise')),
        say('weaselking', '답을 아는 자가 있어야 되팔지. 백 일 동안 한 냥도 못 벌었네.', 'caught'),
        tell('섣달그믐 다음은 설날인데, 백 일이 넘도록 오지 않았다.', { newyear: false }),
        tell('이제는 누구나 안다. 그런데 그믐에는 아무도 답하지 못했다.', { newyear: true }),
      ],
    },
    {
      id: 'reply', at: { floor: 'goblin1', stand: { user: 'g3' } }, todo: '반달 고개 1층의 과거보러감에게 문제를 가져다준다.',
      steps: [
        shout(SCHOLAR, '가져왔어요? 저 눈 감았어요. 읽지 마세요. ……뭐래요?'),
        tell('문제를 읽어 주었다. 과거보러감이 눈을 번쩍 뜬다.'),
        shout(SCHOLAR, '내일이요? 내일은…… 어제도 오늘이었는데…… 어?', { newyear: false }),
        shout(SCHOLAR, '어? 설은 이미 왔는데, 이거 그믐에 낸 문제잖아요!', { newyear: true }),
        shout(SCHOLAR, '뭐라고 써요? 하나만 골라 주세요!!!!!'),
        ask(
          {
            text: '“내일은 설날”이라고 써요', flag: answer('exam', 'new'),
            then: [shout(SCHOLAR, '그렇죠? 안 와도 설날은 설날이죠?', { newyear: false }), shout(SCHOLAR, '그렇죠? 늦게 와도 설날은 설날이죠?', { newyear: true }), tell('답안지를 접어 넣고, 갓에 꽂을 종이꽃부터 접는다. 두 송이다.')],
          },
          {
            text: '“오늘이 그믐”이라고 써요', flag: answer('exam', 'eve'),
            then: [shout(SCHOLAR, '맞네!!!!! 내일은 몰라도 오늘은 틀림없죠!!!!!', { newyear: false }), shout(SCHOLAR, '맞네!!!!! 그믐에 낸 문제면 그믐이 답이죠!!!!!', { newyear: true }), tell('적고 또 고쳐 적는다. 먹이 손가락만 하게 닳았다.')],
          },
        ),
        tell('시험관의 답이 왔다. “내일이 와야 매기겠다. 설 지나고 보자.”', { newyear: false }),
        tell('시험관의 답이 왔다. “한참 웃었다. 점수는 웃음이 그치면 매기마.”', { newyear: true }),
        shout(SCHOLAR, '공부할 날이 더 생겼어요!!!!! 이거 받으세요!!!!!'),
      ],
    },
  ],
  gifts: [{ on: answer('exam', 'new'), gift: { charm: 'paperflower' } }, { on: answer('exam', 'eve'), gift: { charm: 'inkstub' } }],
};

const ME = { hero: 'rogue' } as const;
export const debt: Tale = {
  id: 'debt', name: '솥값', opens: { lords: 3 },
  stages: [
    {
      id: 'ledger', at: { place: 'inn' }, todo: '주막 뒤꼍에서 쇳소리가 난다. 주막에 들른다.',
      steps: [
        tell('주막 뒤꼍이다. 바구니에 쇠붙이가 수북하다.'),
        tell('그림자밟기가 나를 보더니 하나를 얼른 등 뒤에 감춘다.', { other: 'rogue' }),
        say('rogue', '줄 거 아님. ……아니, 줄 거임. 너 말고.', 'sad'),
        tell('쇠붙이를 하나씩 세고 있는데, 뒤에서 발소리가 났다.', ME),
        say('rogue', '솥 하나, 가위 둘, 문고리 하나. 적어 뒀음.', undefined, { newyear: false }),
        say('rogue', '솥은 찾았고, 가위 둘에 문고리 하나 남았음.', undefined, { newyear: true }),
        tell('솥 하나, 가위 둘, 문고리 하나. 세 해 묵은 장부다.', { ...ME, newyear: false }),
        tell('솥은 찾았다. 장부에는 가위 둘과 문고리 하나가 남았다.', { ...ME, newyear: true }),
        either(say('mage', '훔친 걸 왜 다 적어 놨어요?', 'surprise'), say('warrior', '야, 훔친 걸 장부에 적어 뒀냐?', 'surprise')),
        say('rogue', '안 적으면 진짜 도둑이잖음.'),
        own('rogue', '안 적으면 진짜 도둑이잖아', '돌려주려고 적었어'),
        say('rogue', '문고리가 제일 걸림. 성한 쇠로 다시 달아 줘야 함.', 'sad'),
        tell('문고리가 제일 마음에 걸린다. 성한 쇠로 다시 달아야 한다.', ME),
        either(say('taoist', '지네 굴에 쇠붙이가 굴러다닌다고 들었습니다.'), say('warrior', '지네 굴에 가면 쓸 만한 쇠가 있을 거다. 가자!', 'smile')),
      ],
    },
    {
      id: 'ring', at: { floor: 'centden1', stand: { props: ['glint0'] } }, todo: '지네 굴에서 문고리로 쓸 쇠를 찾는다.',
      steps: [
        tell('돌 틈에 반들반들한 쇠 고리가 하나 끼어 있다.'),
        tell('지네들이 신발 옆에 주워 모아 둔 잡동사니 속이다.'),
        either(say('warrior', '오, 이거 딱 문고리감인데! 녹도 안 슬었어.', 'smile'), say('taoist', '크기가 알맞군요. 녹도 없습니다.', 'smile')),
        say('rogue', '그날 콩이가 문고리를 제일 맛있게 씹었음.', 'sad'),
        tell('쇠 고리를 소매로 닦았다. 그날 콩이가 제일 잘 씹던 모양이다.', ME),
        either(say('mage', '……그 집, 지금까지 문고리 없이 살았겠네요.', 'sad'), say('taoist', '……그 댁은 문고리 없이 지내셨겠군요.', 'sad')),
        say('rogue', '버들골 동쪽 끝 집임. ……가야 함.', 'sad'),
        tell('버들골 동쪽 끝 집이다. 더 미룰 수 없다.', ME),
      ],
    },
    {
      id: 'door', at: { town: { x: 26, y: 15 } }, todo: '버들골 동쪽 끝, 문고리 없는 집을 찾아간다.',
      steps: [
        tell('문고리 자리에 세 해 묵은 노끈이 매여 있다.'),
        say('rogue', '……이 집, 세 해 동안 끈으로 닫고 살았음.', 'sad'),
        tell('이 집은 세 해 동안 저 끈 하나로 문을 닫고 살았다.', ME),
        either(say('warrior', '들어가서 사과해. 안 잡아먹어.'), say('mage', '문 두드려요. 저도 옆에 서 있을게요.')),
        say('rogue', '……어떻게 함.', 'sad'),
        tell('쇠 고리를 쥔 손에 땀이 찼다.', ME),
        ask(
          {
            text: '문을 두드리고 직접 건네자', flag: answer('debt', 'knock'),
            then: [
              tell('할머니가 문을 연다. 문고리를 내미는 손이 떨린다.'),
              shout(GRANNY, '아이고, 이게 왔네. 끈이 편해서 안 달았는데.'),
              shout(GRANNY, '들어와. 떡국 먹고 가.'),
              say('rogue', '……오늘 떡국 여섯 그릇째임.', 'sad'),
              tell('거절하지 못했다. 오늘 떡국 여섯 그릇째다.', ME),
            ],
          },
          {
            text: '몰래 달아 두고 가자', flag: answer('debt', 'leave'),
            then: [
              tell('노끈을 풀고 쇠 고리를 끼웠다. 소리가 나지 않게 조심했다.'),
              tell('발끝으로 물러서는데, 안에서 불이 켜졌다가 꺼졌다.'),
              say('rogue', '……이걸로 됐음. 감.', 'sad'),
              tell('이걸로 됐다. 뒤돌아보지 않고 걸었다.', ME),
            ],
          },
        ),
      ],
    },
    {
      id: 'bowl', at: { place: 'inn' }, todo: '주모가 부른다. 주막에 들른다.',
      steps: [
        tell('주막 평상에 말끔히 닦은 비수 한 자루가 놓여 있다.', { flag: answer('debt', 'knock') }),
        say('jumo', '동쪽 집 할머니가 두고 가셨어요. 묵은 쇠로 쳐 오셨대요.', undefined, { flag: answer('debt', 'knock') }),
        say('jumo', '얼굴 보고 사과한 값이래요. 그게 제일 비싸다면서요.', undefined, { flag: answer('debt', 'knock') }),
        tell('주막 뒤에 떡국 한 그릇과 보따리가 놓여 있다. 쪽지가 붙었다.', { flag: answer('debt', 'leave') }),
        tell('“끈 풀고 간 손님에게. 그 녀석은 잘 먹었더냐.”', { flag: answer('debt', 'leave') }),
        say('rogue', '……어떻게 알았음.', 'surprise', { flag: answer('debt', 'leave') }),
        tell('심장이 철렁했다. 알고 있었던 것이다.', { ...ME, flag: answer('debt', 'leave') }),
        say('jumo', '새벽바람 맞지 말라고 옷도 한 벌 지으셨대요.', undefined, { flag: answer('debt', 'leave') }),
        say('jumo', '남은 빚도 천천히 갚아요. 다들 어디 안 가요.', undefined, { flag: answer('debt', 'knock') }),
        say('jumo', '떡국 식어요. 국밥장수가 있었으면 국물도 더 줬을 텐데.', undefined, { flag: answer('debt', 'leave'), newyear: false }),
        say('jumo', '떡국 식어요. 국물은 국밥장수가 더 부어 준대요.', undefined, { flag: answer('debt', 'leave'), newyear: true }),
        say('rogue', '……장부에서 한 줄 지웠음.', 'smile'),
        tell('장부를 꺼내 한 줄을 지웠다. 종이가 조금 가벼워졌다.', ME),
      ],
    },
  ],
  gifts: [{ on: answer('debt', 'knock'), gift: { gear: 'ringknife' } }, { on: answer('debt', 'leave'), gift: { gear: 'sillcoat' } }],
};

const FATHER = { hero: 'taoist' } as const;
export const plea: Tale = {
  id: 'plea', name: '산신각에 걸린 부적', opens: { lords: 4 },
  stages: [
    {
      id: 'scrap', at: { floor: 'haunt1', stand: { mob: 'maiden' } }, todo: '달 없는 절 1층에 앉은 접동새가 무언가를 물고 있다.',
      steps: [
        tell('마루 끝에 접동새 한 마리가 날개를 접고 앉아 있다.'),
        tell('천천히 비켜서자, 흰 종이 귀퉁이를 떨구고 날아오른다.'),
        tell('서툰 붓글씨로 “다치게 하”까지만 적혀 있다.'),
        say('taoist', '……이 글씨는 압니다. 아들 해거름의 글씨입니다.', 'surprise'),
        tell('아는 글씨다. 아들 해거름의 서툰 붓글씨다.', FATHER),
        either(say('warrior', '찢긴 부적 같은데. 왜 절에 떨어져 있지?', 'surprise'), say('rogue', '찢긴 부적 같음. 왜 절에 있음?', 'surprise')),
        say('taoist', '산신각 쪽에서 날아온 모양입니다. ……가 보아야겠습니다.', 'sad'),
        tell('산신각 쪽에서 날아왔다. ……가 보아야 한다.', FATHER),
      ],
    },
    {
      id: 'behind', at: { floor: 'shrine1', stand: { props: ['glint0'] } }, beat: 'cursetiger', todo: '산신각의 부적 더미를 살핀다.',
      steps: [
        tell('어른들이 붙인 노란 부적이 겹겹이 떨어져 있다.'),
        tell('맨 밑의 부적 뒤에, 작은 흰 종이가 숨어 붙어 있다.'),
        tell('“다치게 하지 마세요. 멀리 보내기만 해 주세요.”'),
        say('taoist', '……그날, 해거름이 제 뒤에 서 있었군요.', 'sad'),
        tell('그날, 아들은 내 뒤에 서 있었다. 나는 돌아보지 않았다.', FATHER),
        either(say('mage', '앞에서는 말 못 하고, 뒤에 몰래 붙인 거예요…….', 'sad'), say('rogue', '앞에서는 말 못 하고, 뒤에 붙이고 간 거임.', 'sad')),
        say('taoist', '저는 제가 미워서 떠난 줄로만 알았습니다.', 'sad'),
        tell('내가 미워서 떠난 줄로만 알았다.', FATHER),
        say('taoist', '버드나무 아래에서…… 잠시 생각할 시간을 주십시오.', 'sad'),
        tell('흰 종이를 떼어 들고, 버드나무 아래로 돌아가기로 했다.', FATHER),
      ],
    },
    {
      id: 'keep', at: { place: 'willow' }, todo: '버드나무 아래에서 흰 부적을 어찌할지 정한다.',
      steps: [
        tell('버드나무 아래에서 번진 흰 부적을 손바닥에 올려 본다.'),
        say('taoist', '이것을 어찌하면 좋겠습니까.', 'sad'),
        tell('이것을 어찌할지, 한참 들여다보았다.', FATHER),
        ask(
          {
            text: '있던 자리에 도로 걸어 둔다', gesture: true, flag: answer('plea', 'hang'),
            then: [
              say('taoist', '……그렇군요. 그 아이가 붙인 자리입니다.', 'smile'),
              tell('아이가 붙인 것이다. 내가 뗄 것이 아니다.', FATHER),
              tell('산신각에 부적을 도로 걸었다. 이번에는 글씨가 보이게.'),
              tell('마루에 떨어진 말총을 모아 불진 한 자루를 엮었다.'),
              tell('해거름이 산신각에 다녀와서 말없이 웃었다.', { newyear: true }),
            ],
          },
          {
            text: '곱게 접어 품에 넣어 둔다', gesture: true, flag: answer('plea', 'hold'),
            then: [
              say('taoist', '……마주 앉는 날이 오면, 꺼내 보이겠습니다.', 'sad', { newyear: false }),
              say('taoist', '……오늘 저녁 떡국 옆에 꺼내 놓겠습니다.', 'smile', { newyear: true }),
              tell('마주 앉는 날이 오면, 꺼내 보이기로 했다.', { ...FATHER, newyear: false }),
              tell('오늘 저녁, 떡국 옆에 꺼내 놓기로 했다.', { ...FATHER, newyear: true }),
              tell('부적을 도포 안감에 누볐다. 가슴께가 따뜻하다.'),
            ],
          },
        ),
      ],
    },
  ],
  gifts: [{ on: answer('plea', 'hang'), gift: { gear: 'farwhisk' } }, { on: answer('plea', 'hold'), gift: { gear: 'quiltrobe' } }],
};

export const face: Tale = {
  id: 'face', name: '아무 얼굴이나', opens: { lords: 5 },
  stages: [
    {
      id: 'blank', at: { floor: 'haunt1', stand: { mob: 'egg' } }, todo: '달 없는 절 1층에서 벽을 보고 선 달걀귀신에게 말을 건다.',
      steps: [
        tell('달걀귀신 하나가 벽을 보고 서 있다. 덤비지 않는다.'),
        shout(EGG, '저기요. 혹시 남는 얼굴 있으세요?'),
        either(say('rogue', '얼굴이 남을 수가 있음?', 'surprise'), say('warrior', '얼굴이 남는 사람도 있냐?', 'surprise'), say('mage', '얼굴이 남기도 해요?', 'surprise')),
        shout(EGG, '놀래 주려고 돌아섰는데, 요즘은 아무도 안 놀라요.'),
        shout(EGG, '얼굴이 없으니 제가 웃는지 우는지 저도 몰라요.'),
        ask('그려 드릴까요?', { text: '거울은 봤어요?', then: [shout(EGG, '봤죠. 거울이 놀라던데요.')] }),
        shout(EGG, '아무 얼굴이나 괜찮아요. 저는 까다롭지 않아요.'),
        tell('빈집의 경대에 눈썹 그리는 붓이 있을지도 모른다.'),
      ],
    },
    {
      id: 'brush', at: { floor: 'oldhouse1', stand: { props: ['glint0'] } }, todo: '빈집에서 얼굴을 그릴 붓을 찾는다.',
      steps: [
        tell('먼지 쌓인 경대 서랍에 눈썹 붓과 먹이 들어 있다.'),
        tell('거울에는 먼지가 앉아 아무 얼굴도 비치지 않는다.'),
        either(say('rogue', '빌리는 거임. 적어 두고 감.', 'smile'), say('mage', '빌려 간다고 적어 두고 가요.', 'smile'), say('warrior', '빌려 간다고 적어 두고 가자.', 'smile')),
        tell('“붓 하나, 먹 하나 빌려 갑니다.” 먼지 위에 적었다.'),
      ],
    },
    {
      id: 'draw', at: { floor: 'haunt1', stand: { mob: 'egg' } }, todo: '달 없는 절 1층의 달걀귀신에게 얼굴을 그려 준다.',
      steps: [
        shout(EGG, '오셨어요? 저 세수했어요.'),
        tell('매끈한 얼굴 앞에 붓을 들었다. 한 번 그리면 못 지운다.'),
        ask(
          {
            text: '웃는 얼굴을 그린다', gesture: true, flag: answer('face', 'laugh'),
            then: [
              tell('초승달 눈과 큰 입을 그렸다. 조금 삐뚤다.'),
              shout(EGG, '어때요? 저 지금 웃고 있어요?'),
              either(say('rogue', '배꼽 빠지게 웃고 있음.', 'laugh'), say('mage', '네! 엄청 웃고 있어요!', 'laugh'), say('warrior', '그래. 배꼽 빠지게 웃고 있다.', 'laugh')),
              shout(EGG, '이상하다. 웃고 있으니까 좀 웃겨요.'),
            ],
          },
          {
            text: '우는 얼굴을 그린다', gesture: true, flag: answer('face', 'cry'),
            then: [
              tell('처진 눈과 눈물 한 방울을 그렸다. 제법 슬프다.'),
              shout(EGG, '……아. 저 계속 이러고 있었나 봐요.'),
              either(say('taoist', '이제 울면 누가 알아봐 주겠습니다.', 'smile'), say('mage', '이제 울면 누가 알아봐 줄 거예요.', 'smile')),
              shout(EGG, '실컷 울면 배고프다던데. 마을에 국밥 있어요?'),
            ],
          },
        ),
        shout(EGG, '저 버들골에 가서 살래요. 이제 인사할 얼굴이 있잖아요.'),
        tell('달걀귀신이 붓을 받아, 품의 빈 탈에 제 얼굴을 그려 준다.'),
      ],
    },
  ],
  gifts: [{ on: answer('face', 'laugh'), gift: { charm: 'laughmask' } }, { on: answer('face', 'cry'), gift: { charm: 'crymask' } }],
};

const CHILD = { hero: 'mage' } as const;
const OTHERS = { other: 'mage' } as const;
export const lamp: Tale = {
  id: 'lamp', name: '등잔 하나', opens: { lords: 5 },
  stages: [
    {
      id: 'dark', at: { place: 'willow' }, todo: '버드나무 아래에 누가 불 꺼진 등잔을 들고 서 있다.',
      steps: [
        tell('버드나무 아래에 불장난금지가 서 있다. 등잔에 불이 없다.', { other: 'mage' }),
        say('mage', '……사냥터에서는 되는데, 마을 안에서는 불을 못 켜겠어요.', 'sad'),
        say('mage', '심지에 손만 대면 헛간이 보여요.', 'sad'),
        tell('등잔을 들고 버드나무 아래에 섰다. 심지에 손을 대 본다.', CHILD),
        tell('사냥터에서는 되는데, 마을에서는 헛간이 떠올라 손이 떨린다.', CHILD),
        either(say('warrior', '안 켜면 되지. 어차피 난 밤에 글도 안 읽어.', 'smile'), say('rogue', '어두우면 어두운 대로 사는 것도 방법임.')),
        either(say('taoist', '연등 마당의 해태는 불을 먹고 산다고 합니다.'), say('rogue', '연등 마당의 해태는 불을 먹고 산다고 함.')),
        say('mage', '불을 먹어요? 안 무서울까요?', 'surprise'),
        { ...ask('연등 마당에 가 보자', { text: '안 켜고 살면 되지 않아?', then: [say('mage', '……그래도, 물어는 보고 싶어요.', 'sad')] }), when: OTHERS },
        own('mage', '저도 물어보고 싶어요', '불 먹는 해태라니, 무섭지만 가 볼래요'),
      ],
    },
    {
      id: 'eat', at: { floor: 'lanternyard1', stand: { lord: 'haetae' } }, beat: 'haetae', todo: '연등 마당의 탑지기 해태에게 불이 무섭지 않은지 묻는다.',
      steps: [
        say('haetae', '거기! 줄을…… 아, 너희냐! 오늘도 줄은 반듯하다!', 'proud'),
        ask('불을 먹으면 안 뜨거워요?', '불이 무섭지 않으세요?'),
        say('haetae', '뜨겁다! 무섭기도 하다! 그래서 한 줄로 먹는다!'),
        say('haetae', '한꺼번에 덤비면 나도 못 당한다! 하나 먹고, 보고, 또 하나!'),
        either(say('rogue', '해태도 무섭다고 함. 그럼 무서운 게 맞음.', 'smile'), say('warrior', '해태도 무섭대. 그럼 무서운 게 맞네.', 'smile')),
        say('haetae', '불 곁을 떠나지 마라! 켠 사람이 지키면, 그건 등불이다!', 'proud'),
        say('mage', '……그날은, 떨어뜨리고 도망쳤어요.', 'sad'),
        tell('그날 나는, 떨어뜨리고 도망쳤다.', CHILD),
        tell('해태가 콧김으로 연등 하나를 껐다가, 다시 켜 보인다.'),
      ],
    },
    {
      id: 'light', at: { place: 'willow' }, todo: '버드나무 아래로 돌아가 등잔 앞에 선다.',
      steps: [
        tell('버드나무 아래. 등잔 하나를 가운데 두고 둘러앉았다.'),
        say('mage', '하나만 켤 거예요. 하나 켜고, 보고 있을 거예요.'),
        tell('하나만 켜기로 했다. 하나 켜고, 끝까지 보고 있기로 했다.', CHILD),
        ...light(OTHERS, '켜 보자. 다 같이 보고 있을게', '못 켜는 밤도 있는 거지'),
        ...light(CHILD, '하나만 켜 볼게요', '오늘은 안 켤래요'),
      ],
    },
  ],
  gifts: [{ on: answer('lamp', 'light'), gift: { gear: 'lampstaff' } }, { on: answer('lamp', 'rain'), gift: { gear: 'rainstaff' } }],
};

/** 등잔을 켤지 말지. 주술사가 주인공이면 스스로 말한다 */
function light(when: Step['when'], yes: string, no: string): Step[] {
  const choice = ask(
    {
      text: yes, flag: answer('lamp', 'light'),
      then: [
        sfx('fire'),
        tell('심지에 콩알만 한 불이 붙었다. 아무도 숨을 쉬지 않는다.'),
        say('mage', '……켰어요. 안 떨어뜨렸어요.', 'smile'),
        tell('손이 떨렸지만, 떨어뜨리지 않았다.', CHILD),
        tell('그 등잔을 지팡이 끝에 매달았다. 제법 밝다.'),
        either(say('warrior', '이제 버드나무 밑에서 국 엎을 일은 없겠네.', 'laugh'), say('rogue', '이제 버드나무 밑에서 안 넘어짐.', 'smile')),
      ],
    },
    {
      text: no, flag: answer('lamp', 'rain'),
      then: [
        tell('불은 켜지 않았다. 마침 겨울비가 내려, 나란히 앉아 들었다.'),
        say('mage', '……비는 안 무서워요. 이걸로도 밤을 지킬 수 있어요.', 'smile'),
        tell('비는 무섭지 않다. 이걸로도 밤을 지킬 수 있다.', CHILD),
        tell('등잔에 빗물을 받아 지팡이 끝에 매달았다. 달처럼 비친다.'),
      ],
    },
  );
  return [{ ...choice, when }];
}
