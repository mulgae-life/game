import { ask, either, gesture, music, say, sfx, show, tell, type Step } from './step';

// 사냥터에서 벌어지는 장면. 풀밭에는 첫 이웃 하나, 쥐굴 끝에는 둘, 여우굴 끝부터는 셋이 곁에 있다

export const MEADOW_ENTER: Step[] = [
  tell('성 밖 풀밭. 설을 쇠러 오던 사람들이 백 일째 길 위에 있다.'),
  tell('하루만 더 걸으면 집인데, 그 하루가 오지 않는다.'),
  tell('다람쥐는 백 일째 같은 도토리를 묻고 있다.'),
];

export const DARE: Step[] = [
  tell('걸음을 멈추고 주머니에서 못을 꺼냈다.'),
  ask('이 못, 기억나요?', '이거, 하늘에서 떨어졌어요'),
  either(say('warrior', '……콩이 거잖아. 네가 구부려 준 거.', 'surprise'), say('taoist', '……콩이의 못이군요. 직접 구부려 주셨던.', 'surprise')),
  tell('하늘에는 불가살이가 있다. 이 못은 거기서 떨어졌다.'),
  either(say('warrior', '불가살이가 콩이였구나. 쇠 먹는 놈이라길래 설마 했다.', 'sad'), say('taoist', '불가살이가 콩이였군요. 쇠를 먹는다기에 설마 했습니다.', 'sad')),
  ask('데리러 갈 거예요', '제 눈으로 봐야겠어요'),
  either(say('warrior', '마을에는 말하지 마라. 알면 창부터 들 거다.'), say('taoist', '마을에는 아직 말하지 마십시오. 겁먹은 사람은 창부터 듭니다.')),
  either(say('warrior', '하늘문은 여섯 땅의 주인을 다 이겨야 열려. 저 앞 외엄니부터다!', 'smile'), say('taoist', '하늘문은 여섯 땅의 주인을 다 이겨야 열립니다. 저 앞 외엄니부터군요.')),
];

export const TUSK_BEFORE: Step[] = [
  sfx('snort'),
  say('tusk', '꿀. 못 지나간다.'),
  either(say('warrior', '야, 너 엄니가 더 짧아졌다? 누가 그랬어?', 'surprise'), say('taoist', '엄니가 더 짧아지셨군요. 누가 그랬습니까.', 'surprise')),
  say('tusk', '큰놈이 물었다. 쇠 먹는 놈.'),
  say('tusk', '설에 새 엄니 난다. 설이 안 온다. 백 일째 안 온다!'),
  either(say('warrior', '그걸 왜 우리한테 화를 내냐!', 'surprise'), say('taoist', '저희에게 화내실 일은 아닌 듯합니다만.', 'surprise')),
  sfx('snort'),
  say('tusk', '꾸웨에에엑!'),
];

export const TUSK_AFTER: Step[] = [
  tell('외엄니가 벌러덩 누웠다가 슬그머니 일어나 앉는다.'),
  say('tusk', '꿀…… 세다. 인정.'),
  tell('부러진 엄니에 잇자국이 있다. 앞니 하나가 빠진 자국이다.'),
  tell('콩이도 앞니 하나가 없었다.'),
  say('tusk', '집채만 하다. 꼬리 흔드니까 집이 넘어갔다.'),
  either(say('warrior', '집채? 못 하나 먹고 배부르다던 그 콩알이?', 'surprise'), say('taoist', '못 하나에 배부르다던 녀석이, 집채만 해졌단 말입니까.', 'surprise')),
  ask('어디로 갔어요?', '화가 나 있었어요?'),
  say('tusk', '북쪽. 하늘문. 땅에 코 박고 갔다. 누구 찾더라.'),
  say('tusk', '근데 너. 지난번에 온 애 아니냐?'),
  ask('저 여기 처음인데요', '사람 잘못 보셨어요'),
  say('tusk', '꿀. 그런가. 똑같이 생겼는데.'),
  tell('세 해 동안 성문 밖에 나온 적이 없다. 이상한 말이다.'),
];

export const RATDEN_ENTER: Step[] = [
  either(say('warrior', '쥐굴이다! 여기서 신발 한 짝 잃어버렸는데.', 'smile'), say('taoist', '쥐굴입니다. 머리 조심하십시오. 저는 올 때마다 박습니다.', 'smile')),
  either(say('warrior', '손톱도 조심해라. 밤에 깎아 버리면 쥐가 주워 먹는다더라.'), say('taoist', '손톱도 조심하십시오. 밤에 깎아 버리면 쥐가 먹습니다.')),
];

/** 둘째 층에 들어서며 나누는 말 */
export const RATDEN_DEEP: Step[] = [
  either(say('mage', '손톱 먹은 쥐는 진짜 그 사람이 돼요?', 'surprise'), say('rogue', '손톱 먹은 쥐는 그 사람 얼굴이 된다던데. 찝찝함.'), say('warrior', '손톱 먹은 쥐가 그 집 아들 행세를 했다더라. 옛날얘기다.', 'smile')),
  either(say('taoist', '옛이야기라기에는…… 안쪽에서 누가 “어험” 합니다.', 'surprise'), say('warrior', '야, 안쪽에서 누가 “어험” 하는데?', 'surprise')),
];

export const RATLORD_BEFORE: Step[] = [
  say('ratlord', '어험. 본인은 지나가던 선비라 하오.'),
  either(say('mage', '갓 밑으로 꼬리 나왔는데요?', 'surprise'), say('rogue', '꼬리 나왔는데. 쥐임.'), say('warrior', '꼬리가 이만큼 나왔는데, 이놈아.')),
  say('ratlord', '……요즘은 꼬리를 내놓는 것이 유행이오.', 'sly'),
  say('ratlord', '설이 되면 관아에서 새 호패를 받기로 했소. 이름이 적힌 진짜를!'),
  say('ratlord', '한데 설이 오지를 않소. 본인은 아직도 이름이 없소.', 'cry'),
  tell('서생원이 나를 보더니 수염이 뻣뻣해진다.'),
  say('ratlord', '어? 잠깐, 그 얼굴은…… 아, 아니오! 아무것도 아니오!'),
  say('ratlord', '에라, 얼굴 하나만 빌립시다. 잠깐이면 되오!', 'sly'),
];

export const RATLORD_AFTER: Step[] = [
  say('ratlord', '분하오…… 본인도 이름 하나 갖고 싶었소.', 'cry'),
  say('ratlord', '“어이, 아무개” 하고 누가 불러 주는 거. 그게 그리 부러웠소.', 'cry'),
  ask(
    { text: '이름은 그냥 지으면 돼요', then: [say('ratlord', '……그냥 지어도 되오? 허락 없이?')] },
    { text: '제가 불러 줄게요. 서 선비님', then: [say('ratlord', '……한 번만 더. 아니, 됐소. 눈물 나오.', 'cry')] },
  ),
  tell('궤짝에서 장부가 굴러 나온다. 손톱 하나에 얼굴 하나.'),
  tell('팔린 얼굴이 딱 하나 있다. 해가 사라지기 전날이다.'),
  either(say('mage', '얼굴을 팔았어요? 누구 얼굴을요?', 'surprise'), say('rogue', '얼굴을 팔았음? 누구 걸?', 'surprise'), say('warrior', '얼굴을 팔았다고? 누구 얼굴을?', 'surprise')),
  say('ratlord', '그건 손님의 비밀이오. 장사하는 사람의 도리요.', 'sly'),
  say('ratlord', '값은 후했소. 털이 눈처럼 희고, 발이 맷돌만 한 손님이었소.'),
];

export const FOXDEN_ENTER: Step[] = [
  either(say('mage', '여기 왜 이렇게 예뻐요? 무서운데 예뻐요.', 'surprise'), say('warrior', '여기는 이상하게 포근하단 말이지.')),
  either(say('taoist', '홀리기 시작하면 그렇게 보인다고 합니다.', 'smile'), say('rogue', '그거 홀린 거임.')),
];

export const FOXDEN_DEEP: Step[] = [
  either(say('mage', '눈이 너무 예뻐서 때리기 미안해요.', 'sad'), say('rogue', '여기 여우들, 잡으면 목도리 줌?')),
  either(say('warrior', '목도리는 무슨. 우리가 물리게 생겼다.', 'laugh', { hero: 'mage' }), say('warrior', '쟤들은 우리 물 때 하나도 안 미안해한다.', 'laugh'), say('taoist', '그럼 목례라도 하고 가시지요.', 'smile')),
  tell('바위에 흰 털이 걸려 있다. 여우 털보다 굵다.'),
];

export const GUMIHO_BEFORE: Step[] = [
  say('gumiho', '쉿. 조용히 지나가 줄래?', 'human'),
  say('gumiho', '천 일 동안 사람 간을 안 먹으면 나도 사람이 되거든.', 'human'),
  either(say('mage', '저희도 꼬리 있는데, 사람이에요?', 'surprise'), say('rogue', '우리도 꼬리 있는데. 사람임?')),
  say('gumiho', '하나면 사람이래. 나는 아홉이고.', 'human'),
  either(say('mage', '오, 며칠 남았어요?', 'smile'), say('rogue', '며칠 남았음?')),
  say('gumiho', '하루.', 'human'),
  tell('아무도 말을 잇지 못했다.'),
  either(say('rogue', '……그 하루가 백 일 넘게 안 오는 거임.', 'surprise'), say('mage', '……그 하루가, 백 일 넘게 안 오는 거네요.', 'surprise')),
  say('gumiho', '알아.', 'soft'),
  say('gumiho', '구백구십구 일을 참았어. 그러니까 오늘은 화 좀 내도 되지?', 'beast'),
  sfx('foxcry'),
];

export const GUMIHO_AFTER: Step[] = [
  say('gumiho', '졌네. 나한테 구백 번 진 애도 있었는데.', 'soft'),
  say('gumiho', '화내고 나니까 좀 낫다. 하나 알려 줄게.', 'soft'),
  say('gumiho', '새해 첫 해를 보려고 지붕에 올라가 있었거든. 그날 말이야.', 'soft'),
  say('gumiho', '커다란 짐승이 고개를 넘어갔어. 흰 꼬리 하나가 앞장서고.', 'human'),
  say('gumiho', '여우 꼬리는 아니야. 줄무늬가 있었어.', 'human'),
  either(say('warrior', '누가 콩이를 끌고 갔다는 거잖아!', 'angry'), say('mage', '누가 콩이를 끌고 간 거예요?!', 'angry')),
  say('gumiho', '글쎄. 끌려가는 걸음은 아니던데. 신이 나 있었어.', 'human'),
  say('gumiho', '있잖아. 새해가 오면 불러 줄래? 천 일째는 누가 봐 줬으면 해서.', 'soft'),
  ask('같이 셀게요', '새해에 봐요'),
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
  either(say('taoist', '구십구 일째에 씨름판이 열렸다는군요.', 'smile'), say('warrior', '……구십구 일째에 씨름판이 열렸대.', 'smile')),
];

export const DOKKAEBI_BEFORE: Step[] = [
  sfx('laugh'),
  say('dokkaebi', '허허허! 사람이다! 사람이 왔구먼!', 'laugh'),
  say('dokkaebi', '설에 깨기로 하고 겨울잠을 자야 하는데, 설이 오지를 않네!', 'laugh'),
  say('dokkaebi', '잘 수도 없고 깰 수도 없고! 심심해서 못 살겠네!', 'grin'),
  either(say('rogue', '그래서 어쩌라는 거임?'), say('warrior', '그래서 어쩌자고?')),
  say('dokkaebi', '씨름 한판 하세! 지면 한 판 더 하고!', 'laugh'),
  either(say('taoist', '이길 때까지 하시겠다는 말씀이군요.', 'smile'), say('mage', '지면 벌이 그거예요?', 'surprise')),
  say('dokkaebi', '자, 샅바 잡게! 내 몸이 쏠리는 쪽을 잘 보라고!', 'laugh'),
];

export const DOKKAEBI_AFTER: Step[] = [
  say('dokkaebi', '아이고, 허허…… 잘 놀았네.', 'content'),
  ask('흰 꼬리에 줄무늬가 있는 짐승, 알아요?', '쇠 먹는 큰 짐승이 이리로 갔어요?'),
  say('dokkaebi', '……산군이구먼. 내 씨름 동무일세. 요새는 통 안 와.', 'content'),
  say('dokkaebi', '올해가 호랑이해 아닌가. 해가 바뀌면 그 친구 해도 끝이지.', 'content'),
  say('dokkaebi', '열두 해마다 제 해가 돌아오는데, 그때마다 식구가 줄었다네.', 'content'),
  say('dokkaebi', '이제 그 친구 하나 남았어. 보내기 싫겠지. 이 해를.', 'content'),
  either(say('mage', '그래서 콩이한테 해를 삼키라고 한 거예요?', 'surprise'), say('warrior', '그래서 콩이한테 해를 삼키게 했다고?', 'angry')),
  say('dokkaebi', '만나거든 전하게. 샅바 빨아 놓고 기다린다고.', 'grin'),
  ask('같이 가실래요?', '꼭 전할게요'),
  say('dokkaebi', '부르면 감세. 씨름판이면 어디든!', 'laugh'),
];

/** 앞 마을에서 넷이 등을 돌렸다. 몸은 함께 걷는다 */
export const HAUNT_ENTER: Step[] = [
  tell('넷이 걷는데 발소리만 난다.'),
  either(say('taoist', '여기부터는 이름이 불려도 대답하시면 안 됩니다.', 'sad'), say('warrior', '여기부터는 이름이 불려도 대답하지 마라.')),
  tell('아무도 대답하지 않는다.'),
  either(say('mage', '……지금은 대답해도 되는데요.', 'sad'), say('rogue', '……지금은 대답해도 됨.', 'sad')),
];

export const HAUNT_DEEP: Step[] = [
  tell('마루 밑에서 누가 이름을 세고 있다.'),
  either(say('mage', '저 하나도 안 무서워요. 손은 왜 떨리지?', 'surprise'), say('warrior', '안 무섭다. 하나도 안 무섭다. 누가 불 좀 켜라.', 'surprise')),
  tell('대답은 없는데, 다들 한 걸음씩 붙어 선다.'),
];

export const REAPER_BEFORE: Step[] = [
  say('reaper', '성함이 어떻게 되십니까.'),
  say('reaper', '아, 대답하지 마십시오. 대답하시면 적어야 합니다.', 'tired'),
  say('reaper', '저승에서 나왔습니다. 한 해 동안 떠난 분들 이름을 적습니다.'),
  say('reaper', '마감이 섣달그믐인데, 그믐이 끝나지 않습니다. 내내 밤샘입니다.', 'tired'),
  either(say('rogue', '……집에는 감?', 'sad'), say('mage', '저승에도 마감이 있어요?', 'surprise')),
  say('reaper', '마감하면 갑니다. 협조 부탁드립니다. 한 분씩 부르겠습니다.'),
];

export const REAPER_AFTER: Step[] = [
  say('reaper', '……졌군요. 오늘도 마감은 틀렸습니다.', 'tired'),
  tell('까마귀가 명부를 넘기다 손을 멈춘다. 나를 보고, 명부를 본다.'),
  say('reaper', '{나} 님. 해가 사라지던 날, 하늘문에 오르셨지요?'),
  ask('아니요. 저는 마을에 있었어요', '하늘문에요? 간 적 없는데요'),
  say('reaper', '적혀 있습니다. 쇠 먹는 짐승과 나란히 오르셨습니다.'),
  music(null),
  either(say('warrior', '……너, 거기 갔었어?', 'surprise'), say('mage', '……거기 갔었어요?', 'surprise')),
  tell('외엄니는 내 얼굴을 안다고 했다. 서생원은 나를 보고 놀랐다.'),
  either(say('rogue', '잠깐. 팔린 얼굴 하나. 그게 이 얼굴이었던 거임.', 'surprise'), say('taoist', '잠깐. 팔린 얼굴 하나가…… 이 얼굴이었군요.', 'surprise')),
  say('reaper', '그날 하늘문에서 오간 말도 적어 두었습니다.', 'gentle'),
  tell('“새해가 오면 나는 떠나야 해.”'),
  tell('“이것만 물고 있으면, 안 떠날게.”'),
  tell('산군이 내 얼굴로 한 말이다. 콩이는 그 말을 믿었다.'),
  tell('끌려간 것이 아니다. 나를 붙잡으려고 해를 물고 있다.'),
  say('reaper', '이상한 점이 하나 있습니다. 그분은 “얘야” 하고만 부르셨습니다.', 'gentle'),
  say('reaper', '끝까지, 짐승의 이름은 한 번도 부르지 못하셨더군요.', 'gentle'),
  ask('이름은 제가 알아요', '제가 가서 부를게요'),
  say('reaper', '오늘 새로 적을 이름은 없는 걸로 하지요.', 'gentle'),
];

/** 다시 하나가 된 뒤 */
export const LAKE_ENTER: Step[] = [
  either(say('mage', '으, 발 젖었어요. 버선 두 켤레나 신었는데!', 'surprise'), say('warrior', '으, 버선 젖었다. 두 켤레나 신었는데.', 'surprise')),
  either(say('rogue', '다시 시끄러워졌네. ……듣기 좋음.', 'smile'), say('taoist', '다시 시끄러워졌군요. 듣기 좋습니다.', 'smile')),
  either(say('taoist', '안쪽에 이무기가 삽니다. 물이 부풀면 조심하십시오.'), say('warrior', '안쪽에 이무기가 산다. 물이 부풀면 조심해라.')),
];

/** 산군이 내 얼굴을 하고 기다린다. 싸우지는 않는다 */
export const LAKE_DEEP: Step[] = [
  show('double'),
  tell('물가에 누가 서 있다. 낯익은 뒷모습이다.'),
  show('turn'),
  tell('나다.'),
  say('mirror', '왔어? 늦었네.'),
  either(say('warrior', '어? 어어? 너 왜 둘이냐?', 'surprise'), say('mage', '어? 왜 둘이에요?!', 'surprise')),
  say('mirror', '걔는 잘 있어. 나랑 같이 있으니까.'),
  tell('물에 비친 그림자에는 줄무늬가 있다.'),
  ask('산군이죠?', '그 얼굴, 돌려주세요'),
  sfx('roar'),
  show('unmask'),
  say('sangun', '눈이 밝구나. 얼굴은 잘 썼다.'),
  either(say('warrior', '콩이를 왜 속였어!', 'angry'), say('mage', '콩이를 왜 속였어요!', 'angry')),
  say('sangun', '속였다. 그 전에 세 해를 키웠다.'),
  say('sangun', '불난 산길에서 떨고 있더구나. 버린 것은 너희다. 거둔 것은 나다.'),
  tell('아무도 대답하지 못했다.'),
  say('sangun', '이름을 물으면 고개를 젓더구나. 부를 사람이 따로 있다고.'),
  say('sangun', '해가 바뀌면 호랑이해도 간다. 산에 남은 호랑이는 나 하나다.'),
  say('sangun', '아무도 안 부르면 사라진다. 그 아이도, 나도. 네가 지킬 수 있느냐.'),
  ask(
    { text: '해마다 부를게요. 산군님도요', flag: 'vow:call', then: [say('sangun', '……말은 쉽다. 그 아이는 그 말을 세 해 기다렸다.')] },
    { text: '모르겠어요. 그래도 데리러 가요', flag: 'vow:none', then: [say('sangun', '……정직하구나. 그래서 그 아이가 너를 기다리는 게지.')] },
  ),
  say('sangun', '하늘문으로 오너라. 그 아이가 누구를 믿는지 보자.'),
  sfx('wind'),
  show('gone'),
  tell('바람이 불고, 물가에는 맷돌만 한 발자국만 남았다.'),
];

/** 이무기가 용이 되어 오른다. late이면 새해가 온 뒤에야 불러 준 것이다 */
const dragon = (late: boolean): Step[] => [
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
  say('dragon', late ? '해가 바뀌어도 안 되던 것이…… 되는구나. 불러 주니 되는구나.' : '하루가 모자란데…… 되는구나. 불러 주니 되는구나.'),
  sfx('bigroar'),
  show('fly'),
  tell('용이 구름을 걷어차고 날아올랐다.'),
  ...(late
    ? [either(say('mage', '됐어요! 불러 주니까 됐어요!', 'laugh'), say('warrior', '되잖아! 불러 주니까 되잖아!', 'laugh'))]
    : [either(say('mage', '하루 모자라도 됐어요! 불러 주니까 됐어요!', 'laugh'), say('warrior', '하루 모자라도 되잖아! 불러 주니까 되잖아!', 'laugh')), tell('콩이도, 불러 주면.')]),
];

export const IMUGI_BEFORE: Step[] = [
  sfx('hiss'),
  say('imugi', '…………'),
  say('imugi', '또 도망갈 거면 지금 가라. 뛰다가 넘어지면 위험하다.'),
  either(say('warrior', '안 도망가는데?'), say('mage', '안 도망가는데요?')),
  say('imugi', '……안 간다고?', 'hope'),
  say('imugi', '천 년을 채우면 용이 된다. 하루가 모자란데, 그 하루가 오지 않는다.'),
  say('imugi', '덤벼라. ……아니, 덤벼 주겠느냐.'),
];

export const IMUGI_AFTER: Step[] = [
  say('imugi', '……졌구나. 안 도망가 줘서 고맙다.'),
  say('imugi', '천 년을 채워도, 누가 제대로 불러 주지 않으면 용이 못 된다.', 'hope'),
  say('imugi', '다들 “이무기다!” 하고 뛰더구나. 틀린 말은 아니다만.', 'hope'),
  tell('이무기가 이쪽을 본다. 커다란 눈에 물이 고였다.'),
  ask(
    { text: '용이다!', flag: 'dragon', then: dragon(false) },
    {
      text: '이무기다!',
      then: [
        say('imugi', '……그래. 알고 있었다.'),
        either(say('mage', '아니 거기서 그걸 그렇게 말해요?!', 'angry'), say('warrior', '야, 그걸 그렇게 말하냐!', 'angry')),
        tell('이무기가 천천히 물속으로 가라앉는다. 지금이라도 부를 수 있다.'),
        ask({ text: '잠깐만! 용이다!', flag: 'dragon', then: dragon(false) }, gesture('말없이 손을 흔든다', [say('imugi', '……인사는 처음 받아 본다. 그걸로 됐다.', 'hope')])),
      ],
    },
  ),
];

/** 두 바퀴째부터 이무기를 다시 부를 때 */
export const IMUGI_AGAIN: Step[] = [
  say('imugi', '왔구나. 오늘은 나를 뭐라고 불러 줄 테냐.', 'hope'),
  ask({ text: '용이다!', flag: 'dragon', then: dragon(true) }, { text: '이무기다!', then: [say('imugi', '……그래. 내일 또 물으마.', 'hope')] }),
];

/** 주인을 다시 만났을 때 하는 말. 두 바퀴째부터 나온다 */
export const AGAIN: Record<string, Step[]> = {
  tusk: [sfx('snort'), say('tusk', '꿀! 새 엄니다! 한 판 하자!'), tell('자랑하고 싶은 모양이다. 땅을 긁는다.')],
  ratlord: [say('ratlord', '어험. 서 선비라 하오. 오늘도 얼굴 좀 빌립시다!', 'sly')],
  gumiho: [say('gumiho', '천 일 채웠는데 왜 또 싸우냐고? 심심하잖아.', 'human')],
  dokkaebi: [sfx('laugh'), say('dokkaebi', '허허! 기다렸네! 한 판 더!', 'laugh')],
  reaper: [say('reaper', '안녕하십니까. 오늘은 출석만 부르겠습니다.', 'gentle')],
  imugi: [say('dragon', '용이다만, 몸은 풀어야지.', undefined, { flag: 'dragon' }), say('imugi', '안 도망가는 녀석들이 왔구나.', undefined, { not: 'dragon' })],
  bulgasari: [
    tell('콩이가 온 마을의 못을 다 주워 먹고 다시 커졌다.', { not: 'buddy:mini' }),
    tell('콩이가 못을 주워 먹더니 다시 커졌다. 이번에는 거들지 못한다.', { flag: 'buddy:mini' }),
    tell('놀자고 꼬리를 흔든다. 땅이 울린다.')],
};
