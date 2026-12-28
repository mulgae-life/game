import { ask, either, say, sfx, shout, tell } from '../story/step';
import { answer, type Tale, type Where } from './def';

// 풀밭부터 여우굴까지의 곁 이야기

const COUNTER = '다람쥐세는중';
const KID = '숙제안한아이';
/** 우물이 보이는 길가. 누가 와 있어도 비고, 새해에 놀러 온 주인들에게 가리지 않는 칸이다 */
const WELL: Where = { town: { x: 18, y: 17 }, stand: { name: KID, look: 'student' } };
const RIVAL = '구백번째';

export const squirrel: Tale = {
  id: 'squirrel', name: '4,219번째 다람쥐', opens: { mates: 1 },
  stages: [
    {
      id: 'count', at: { floor: 'meadow1', stand: { user: 'm1' } }, todo: '풀밭 길목에서 다람쥐를 세는 사람에게 말을 건다.',
      steps: [
        tell('길목에 누가 쪼그려 앉아 있다. 손가락을 꼽다가 머리를 쥐어뜯는다.'),
        shout(COUNTER, '밥 먹고 또 세러 나왔는데, 큰일 났어.', { replied: 'm1' }),
        shout(COUNTER, '4,219번째가 4,102번째랑 똑같이 생겼어.'),
        either(say('warrior', '다람쥐는 원래 다 똑같지 않나?', 'surprise'), say('taoist', '다람쥐는 본디 서로 닮지 않았습니까.', 'surprise')),
        shout(COUNTER, '얘는 꼬리 끝이 하얘. 그럼 나, 몇 마리를 두 번 센 거지?'),
        tell('공책을 덮는다. 다시 편다. 또 덮는다.'),
        ask('제가 따라가 볼게요', { text: '처음부터 다시 세면 안 돼요?', then: [shout(COUNTER, '……그 말은 못 들은 걸로 할게.')] }),
        shout(COUNTER, '쟤가 어디로 가는지만 봐 줘. 난 여기서 자리를 지켜야 해.'),
      ],
    },
    {
      id: 'tail', at: { floor: 'meadow1', stand: { mob: 'squirrel' } }, todo: '꼬리 끝이 하얀 다람쥐를 찾는다. 가까이에 있다.',
      steps: [
        tell('볼이 터질 듯한 다람쥐가 땅을 판다. 묻는다. 두리번거린다.'),
        tell('방금 묻은 것을 또 판다.'),
        either(say('warrior', '묻은 데를 벌써 까먹은 거야?', 'laugh'), say('taoist', '묻은 곳을 잊은 모양입니다.', 'smile')),
        tell('꼬리 끝이 하얗다. 다람쥐가 이쪽을 본다.'),
        sfx('rush'),
        tell('볼에 하나를 더 넣고는, 풀밭 안쪽으로 냅다 달린다.'),
        shout(COUNTER, '4,220……아니, 4,219!'),
      ],
    },
    {
      id: 'hoard', at: { floor: 'meadow2', stand: { props: ['acornpile0'] } }, todo: '다람쥐가 달아난 풀밭 2층을 살핀다.',
      steps: [
        tell('나무 밑동에 도토리가 산처럼 쌓여 있다. 어림잡아 팔백 개다.'),
        either(say('warrior', '묵장수는 여덟 개만 산다던데. 팔백 개가 여기 있네.', 'surprise'), say('taoist', '백 일을 날마다 묻었으니, 백 겨울 치입니다.', 'surprise')),
        tell('다람쥐가 도토리 앞을 막아선다. 주먹만 한 것이 이를 드러낸다.'),
        ask(
          {
            text: '절반만 나눠 달라고 하자', flag: answer('squirrel', 'share'),
            then: [
              tell('절반만 달라고 손짓했다. 다람쥐가 한참 셈을 한다.'),
              tell('다람쥐가 도토리를 굴려 보낸다. 하나는 볼에 도로 넣는다.'),
              tell('맨 위에 있던 반들반들한 것이 발치에서 팽이처럼 돈다.'),
            ],
          },
          {
            text: '겨울이니까 그냥 두자', flag: answer('squirrel', 'keep'),
            then: [
              tell('다람쥐가 한참 보다가 하나를 발치에 놓는다. 하나 더 놓는다.'),
              either(say('warrior', '야, 우리 지금 다람쥐한테 받은 거냐?', 'laugh'), say('taoist', '저희가 다람쥐에게 세뱃돈을 받는군요.', 'smile')),
            ],
          },
        ),
        tell('수풀이 바스락거린다. 다람쥐세는중이 헐레벌떡 뛰어온다.'),
        shout(COUNTER, '찾았다! 여기서 자꾸 나왔구나. 그래서 두 번 셌네!'),
        shout(COUNTER, '번호 말고 이름을 지어 줘야겠다. 그럼 안 헷갈리지.'),
        shout(COUNTER, '……4,218마리만 더 지으면 돼.'),
      ],
    },
  ],
  gifts: [{ on: answer('squirrel', 'share'), gift: { charm: 'acorntop' } }, { on: answer('squirrel', 'keep'), gift: { charm: 'winterstash' } }],
};

export const eve: Tale = {
  id: 'eve', name: '내일아 오지 마라', opens: { lords: 2 },
  stages: [
    {
      id: 'wish', at: WELL, todo: '버들골 우물 앞에서 두 손을 모은 아이에게 말을 건다.',
      steps: [
        tell('아이가 우물 쪽을 보고 두 손을 모은다.'),
        shout(KID, '물러 주세요. 제발 물러 주세요.'),
        tell('나를 보고 화들짝 놀란다. 등 뒤에 공책을 감춘다.'),
        shout(KID, '내가 그랬어. 숙제를 안 해서, 내일이 안 왔으면 했어.'),
        shout(KID, '엽전도 던졌어. 그랬더니 백 일이 넘도록 안 와.', { newyear: false }),
        shout(KID, '이제 내일이 왔지만, 안 무르면 또 멈출지도 몰라.', { newyear: true }),
        either(
          say('warrior', '숙제 하나로 해를 세웠다고? 대단한 놈인데.', 'laugh'), say('rogue', '숙제 하나로 해를 세움? 거물임.', 'surprise'),
          say('taoist', '소원이 참 잘 듣는 우물이군요.', 'surprise'),
        ),
        shout(KID, '우물 밑에서 내 엽전 좀 건져 줘. 무르게.'),
        ask('같이 물러 보자', { text: '숙제는 했어?', then: [shout(KID, '……그것도 같이 무르면 안 돼?')] }),
        tell('엽전은 옛 우물 밑에 쌓인다. 하늘이 제 것이라는 임금이 거기 산다.'),
      ],
    },
    {
      id: 'coins', at: { floor: 'oldwell1', stand: { props: ['oldwell_wish'] } }, beat: 'wellfrog', todo: '옛 우물 밑에 쌓인 엽전을 뒤진다.',
      steps: [
        tell('우물 밑에 엽전이 산더미다. 소원을 적은 종이가 하나씩 매여 있다.'),
        tell('하나를 편다. “내일이 안 왔으면.” 내일이 빚 갚는 날인 사람이다.'),
        tell('또 하나. “내일이 안 왔으면.” 내일 딸이 시집가는 사람이다.'),
        tell('또 하나. “내일이 안 왔으면.” 그냥, 오늘이 좋았던 사람이다.'),
        either(
          say('mage', '……다 똑같아요. 글씨만 달라요.', 'sad'), say('rogue', '……다 똑같음. 글씨만 다름.', 'sad'),
          say('warrior', '……다 똑같네. 글씨만 다르고.', 'sad'), say('taoist', '……모두 같은 소원입니다. 글씨만 다르군요.', 'sad'),
        ),
        tell('맨 밑에서 삐뚤빼뚤한 글씨를 찾았다. “숙제 다 할 때까지만.”'),
        either(
          say('rogue', '언제까지인지 적은 건 얘 하나임.', 'smile'), say('mage', '언제까지인지 적은 건 이 아이뿐이에요.', 'smile'),
          say('warrior', '언제까지인지 적은 놈은 얘 하나네.', 'smile'), say('taoist', '기한을 적은 이는 이 아이뿐입니다.', 'smile'),
        ),
        tell('엽전을 챙겼다. 버들골 우물로 돌아가자.'),
      ],
    },
    {
      id: 'undo', at: WELL, todo: '버들골 우물 앞에서 기다리는 아이에게 엽전을 가져다준다.',
      steps: [
        shout(KID, '찾았어? 내 거 맞아? 그거 때문이지? 나 때문이지?'),
        ask(
          {
            text: '네 것은 맨 밑에 있었어', flag: answer('eve', 'undo'),
            then: [
              tell('아이가 엽전을 두 손으로 받아 들고 숨을 크게 쉰다.'),
              shout(KID, '숙제 다 할게. 그러니까 이제 와도 돼, 내일아.', { newyear: false }),
              shout(KID, '숙제 다 했어. 그러니까 또 와도 돼, 내일아.', { newyear: true }),
              tell('아이가 엽전을 나에게 준다. 이제 던질 일이 없단다.'),
            ],
          },
          {
            text: '다들 그렇게 빌었어. 네 탓이 아니야', flag: answer('eve', 'same'),
            then: [
              tell('엽전 한 꾸러미를 보여 주었다. 아이가 종이를 하나하나 읽는다.'),
              shout(KID, '어른들도? 어른들도 내일이 싫어?'),
              tell('아이가 한참 웃다가, 조금 운다. 꾸러미는 나에게 맡긴다.'),
            ],
          },
        ),
        tell('한참 뒤, 서당 앞에서 훈장을 만났다.'),
        say('teacher', '숙제는 잘 받았네. 백 일 치를 한꺼번에 가져왔더군.'),
        say('teacher', '틀린 데가 많아 백 일 치를 더 내 주었네.'),
      ],
    },
  ],
  gifts: [{ on: answer('eve', 'undo'), gift: { charm: 'lastcoin' } }, { on: answer('eve', 'same'), gift: { charm: 'samecoins' } }],
};

export const hoe: Tale = {
  id: 'hoe', name: '새기지 않은 이름', opens: { lords: 2 },
  stages: [
    {
      id: 'chip', at: { place: 'smithy' }, todo: '대장장이가 호미 이야기를 꺼내려다 만다. 대장간에 들른다.',
      steps: [
        tell('모루 옆에 갓 벼린 칼이 놓여 있다. 어디에도 이름이 없다.'),
        ask('왜 이름을 안 새겨요?', '이름이 있으면 더 비싸지 않아요?'),
        say('smith', '내가 만든 걸로 누가 다치면, 그 이름을 볼 낯이 없다.'),
        say('smith', '이름이 새겨진 건 딱 하나 봤다. 스승의 호미다.'),
        say('smith', '이가 빠져서 버렸다. 두더지 굴에. 철없을 때다.'),
        say('smith', '창만 수십 자루를 벼렸더니, 호미가 어찌 생겼는지 가물거려.', undefined, { newyear: false }),
        say('smith', '창은 다 녹였다. 호미를 만들어야 하는데, 손이 잊었어.', undefined, { newyear: true }),
        either(
          say('warrior', '간도 크시네. 두더지 굴이지? 우리가 찾아올게.', 'surprise'), say('rogue', '찾아다 줌. 버린 건 주워도 도둑 아님.', 'smile'),
          say('taoist', '저희가 찾아보겠습니다.', 'smile'),
        ),
      ],
    },
    {
      id: 'find', at: { floor: 'molehill1', stand: { props: ['glint0'] } }, todo: '두더지 굴에서 스승의 호미를 찾는다.',
      steps: [
        tell('흙더미에 이가 빠진 호미 한 자루가 꽂혀 있다.'),
        tell('자루는 삭았는데 날은 반들거린다. 두더지들이 잘 썼나 보다.'),
        tell('날 안쪽에 작게 새긴 글자가 있다. “막둥이에게.”'),
        either(
          say('warrior', '……만든 사람 이름이 아니라, 받을 사람 이름이네.', 'surprise'), say('rogue', '……만든 사람 말고 받을 사람 이름임.', 'surprise'),
          say('mage', '……만든 사람이 아니라 받을 사람 이름이에요.', 'surprise'), say('taoist', '……만든 이가 아니라 받을 이의 이름이군요.', 'surprise'),
        ),
        tell('호미를 챙겼다. 대장간으로 돌아가자.'),
      ],
    },
    {
      id: 'carve', at: { place: 'smithy' }, todo: '대장장이에게 호미를 가져다준다.',
      steps: [
        tell('대장장이가 호미를 받아 들고 오래 말이 없다.'),
        say('smith', '……막둥이. 그렇게 부르는 사람은 이제 없다.'),
        say('smith', '스승이 제 이름을 새긴 줄로만 알았다. 스무 해를 잘못 알았어.'),
        say('smith', '나도 하나 새겨 보마. 어디에 새길까.'),
        ask(
          {
            text: '무기에 새겨 주세요', flag: answer('hoe', 'blade'),
            then: [sfx('forge_ok'), tell('대장장이가 무기 손잡이에 작게 새긴다. 내 이름이다.'), say('smith', '이름이 있으니 함부로 못 휘두를 거다. 그게 낫다.')],
          },
          {
            text: '옷 안쪽에 새겨 주세요', flag: answer('hoe', 'coat'),
            then: [sfx('forge_ok'), tell('대장장이가 옷깃 안쪽에 작게 새긴다. 내 이름이다.'), say('smith', '꼭 입고 돌아와라. 이름은 그러라고 새기는 거다.')],
          },
        ),
        tell('호미는 모루 옆 벽에 걸렸다. 글자가 잘 보이는 쪽으로.'),
      ],
    },
  ],
  gifts: [{ on: answer('hoe', 'blade'), gift: { forge: 'weapon' } }, { on: answer('hoe', 'coat'), gift: { forge: 'armor' } }],
};

export const shoes: Tale = {
  id: 'shoes', name: '구백구십구 일의 꽃신', opens: { lords: 3 },
  stages: [
    {
      id: 'print', at: { floor: 'foxden1', stand: { user: 'f3' } }, todo: '여우굴 1층에 엎어져 있는 구백번째에게 말을 건다.',
      steps: [
        tell('구백번째가 엎어진 채로 손짓한다. 방금 또 진 모양이다.'),
        shout(RIVAL, '구미호 걔, 곧 사람이 된대. 천 일을 채우면.', { newyear: false }),
        shout(RIVAL, '구미호 걔, 천 일을 채웠잖아. 근데 아직도 맨발이더라.', { newyear: true }),
        shout(RIVAL, '사람은 신을 신잖아. 그래서 한 켤레 해 주려고.'),
        either(
          say('rogue', '발 치수는 앎?', 'surprise'), say('warrior', '발 치수는 알아?', 'surprise'), say('mage', '발 치수는 알아요?', 'surprise'),
        ),
        shout(RIVAL, '구백 번을 밟혔는데 모르겠어? 등에 본도 떠 있어.'),
        tell('등을 보여 준다. 발자국이 또렷하다. 왼발이다.'),
        shout(RIVAL, '거미 숲의 길쌈 어멈이 신도 지어. 난 갈 때마다 묶이지만.'),
        ask('제가 다녀올게요', { text: '직접 다녀오면 되잖아요', then: [shout(RIVAL, '묶인다니까! ……그리고 진 사람이 그걸 어떻게 직접 줘.')] }),
      ],
    },
    {
      id: 'sew', at: { floor: 'spiderwood1', stand: { lord: 'weaver' } }, beat: 'weaver', todo: '거미 숲의 길쌈 어멈에게 신을 부탁한다.',
      steps: [
        say('weaver', '신을 지어 달라고? 발이 둘뿐이면 금방이지.'),
        tell('등에서 베껴 온 발자국을 내밀었다.'),
        say('weaver', '에구, 이 발. 험하게도 다녔네. 뒤꿈치가 다 닳았어.', 'measure'),
        say('weaver', '첫 신은 고와야지. 아니지, 편해야지. 아니지, 고와야지.', 'measure'),
        tell('길쌈 어멈은 다리 여덟으로 두 켤레를 한꺼번에 지었다.'),
        say('weaver', '못 고르겠어서 둘 다 했네. 고르는 건 젊은 사람이 해.'),
        tell('본보기로 지은 손톱만 한 신도 같이 챙겼다.'),
      ],
    },
    {
      id: 'fit', at: { floor: 'foxden2', stand: { lord: 'gumiho' } }, todo: '여우굴 2층의 구미호에게 신을 전한다.',
      steps: [
        say('gumiho', '또 왔어? 나 오늘은 싸울 기분 아닌데.'),
        tell('신 두 켤레를 내려놓았다. 하나는 비단, 하나는 짚이다.'),
        say('gumiho', '……내 발에 맞네. 누가 내 발을 재 갔지?', 'soft'),
        tell('수풀 뒤에서 누가 재채기를 했다. 구백한 번째로 온 사람이다.'),
        ask(
          {
            text: '첫 신이니까, 비단신으로 해요', flag: answer('shoes', 'silk'),
            then: [
              tell('구미호가 꽃신을 신고 빙글 돈다. 꼬리 아홉이 따라 돈다.'),
              say('gumiho', '자꾸 발끝을 보게 되네. 사람은 이래서 천천히 걷는구나.', 'human'),
            ],
          },
          {
            text: '오래 걸을 테니까, 짚신으로 해요', flag: answer('shoes', 'straw'),
            then: [
              tell('구미호가 짚신을 꿰고 제자리에서 뛰어 본다.'),
              say('gumiho', '안 미끄러지네. 이거 신고 도망가면 아무도 못 잡겠다.', 'human'),
            ],
          },
        ),
        tell('남은 한 켤레는 수풀 뒤로 던졌다. “야. 너도 신어. 나란히 걷게.”'),
        shout(RIVAL, '……이거 왼발만 두 짝인데?'),
        tell('본이 왼발뿐이었다. 구미호가 제 발을 내려다보고 웃는다.'),
      ],
    },
  ],
  gifts: [{ on: answer('shoes', 'silk'), gift: { charm: 'silkshoe' } }, { on: answer('shoes', 'straw'), gift: { charm: 'newstraw' } }],
};
