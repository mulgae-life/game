import { either, say, tell } from '../story/step';
import type { DenDef } from './def';

// 여우굴에 딸린 곁 사냥터 일곱 곳. 달이 뜬 골짜기의 짐승과 풀이다

const wolfden: DenDef<'wolfden'> = {
  name: '늑대 골', land: 'foxden', advise: 15, shape: 'open',
  enter: [
    tell('늑대 골. 달이 뜨자 골짜기가 한 목소리로 운다.'),
    either(say('warrior', '나도 같이 울까? 음은 대충 알겠는데.', 'laugh'), say('taoist', '화음이 훌륭합니다. 저희가 저녁거리만 아니라면요.', 'smile')),
  ],
  props: { reed0: { count: 3, shade: [0, 1] }, reed1: { count: 3, shade: [0, 1] }, bones: { count: 2 }, den: { count: 1, shade: [1, 1] }, pole: { count: 1, shade: [0, 1] }, sign: { count: 1, shade: [0, 1] }, fire: { count: 2, moves: { order: [0, 1, 2], fps: 7 }, light: { up: 10 } } },
  seat: { shade: [2, 4], back: 1 }, scatter: 26,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['wolf', 'wolf'], ['wilddog', 'wolf'], ['dhole', 'wolf'], ['whitewolf', 'wolf', 'wolf'], ['dhole', 'wilddog'], ['whitewolf', 'dhole', 'wolf'], ['whitewolf', 'wilddog', 'wolf', 'wolf']] },
  mobs: {
    wolf: {
      name: '늑대', level: 15, role: 'throng', spd: 14, row: 0, strike: 'bite', stances: { normal: 5, assault: 3 }, skills: { packbite: 0.35 }, trait: { id: 'swarm' }, bane: [{ fire: 1.3 }], drop: { meat: 0.12 },
      lore: ['혼자서는 뒷간도 못 간다. 그래서 골짜기가 늘 붐빈다.', '모이면 모일수록 아프게 문다. 한꺼번에 때려 수를 줄인다.'],
    },
    whitewolf: {
      name: '흰늑대', level: 15, role: 'stout', def: 6, spd: 11, row: 0, stances: { normal: 4, guard: 3 }, skills: { pawslam: 0.4 }, trait: { id: 'chief' }, bane: [{ fire: 1.4, ice: 0.7 }], drop: { meat: 0.15 },
      lore: ['호루라기를 불면 모두 줄을 선다. 저도 얼결에 선다.', '서 있는 동안 곁의 적이 더 아프게 때린다. 먼저 잡는다.'],
    },
    wilddog: {
      name: '들개', level: 15, role: 'plain', spd: 13, row: 0, strike: 'bite', stances: { normal: 5, assault: 2, first: 1 }, skills: { anklebite: 0.4 }, trait: { id: 'hunter' }, bane: [{ ice: 1.3 }], drop: { meat: 0.2 },
      lore: ['밥그릇을 쓰고 다닌다. 언제 밥때가 될지 모르니까.', '앞줄에서 가장 많이 다친 사람을 쫓는다. 그 사람부터 고치거나 수비로 받는다.'],
    },
    dhole: {
      name: '승냥이', level: 16, role: 'plain', spd: 19, row: 0, stances: { first: 1 }, skills: { rakepass: 0.4 }, bane: [{ ice: 1.3 }], drop: { wine: 0.15 },
      lore: ['출발하라고 하기 전에 이미 가고 없다.', '늘 먼저 움직이고, 그만큼 빈틈이 많다. 반격 자세로 받으면 좋다.'],
    },
  },
  king: 'oneeye',
  lord: {
    name: '외눈 늑대', title: '달을 반쪽만 보는', level: 16, hp: 5.8, atk: 1.3, def: 8, spd: 13, exp: 24, mourns: 0.25, strike: 'bite', stances: { normal: 5, assault: 3 }, bane: [{ fire: 1.2 }],
    rule: { kind: 'pack', every: 2, hint: '한 사람을 가리킨다', grieves: '곁의 늑대를 잃고 이를 갈았다', escort: ['wolf', 'wolf'], moves: { maul: 0.35, kinghowl: 0.25 } },
    lore: ['방울 하나에 사연이 하나다. 술이 들어가면 다 들려준다.', '두 턴마다 한 사람을 가리키고, 모두 그 사람에게 달려든다. 표적이 된 사람은 수비로 받는다. 곁의 적이 쓰러질수록 사나워진다.'],
    before: [
      say('oneeye', '애송이들이 제 발로 왔군. 짚신은 벗어 두고 가라.'),
      either(say('warrior', '갖고 싶으면 하나 사 신어.'), say('taoist', '발에 맞춘 것이라 곤란합니다.')),
      say('oneeye', '이 방울이 보이나? 하나에 한 놈씩이다. 다들 큰소리쳤지.'),
      say('oneeye', '오늘 밤엔 목이 더 무거워지겠군. 얘들아, 저 녀석부터!'),
    ],
    after: [
      say('oneeye', '……다들 갔나. 골짜기가 조용하군.', 'lonely'),
      say('oneeye', '울음은 여럿이 울어야 노래지. 혼자 울면 그냥 우는 거야.', 'lonely'),
      either(say('warrior', '아우우! ……이렇게 하는 거 맞아?', 'laugh'), say('taoist', '아우우. ……음이 맞는지 모르겠습니다.', 'smile')),
      tell('골짜기 여기저기서 대답이 돌아온다. 꼬리를 내린 늑대들이 하나둘 나온다.'),
      say('oneeye', '……음치로군. 이거나 걸고 연습해라.'),
    ],
  },
  skills: {
    packbite: { name: '목덜미 물기', fx: 'bite', reach: 'near', power: 1.25 },
    pawslam: { name: '앞발로 내리치기', fx: 'slam', reach: 'near', power: 1.4 },
    anklebite: { name: '발목 물기', fx: 'bite', reach: 'near', power: 1.15, gives: { status: 'frost', turns: 1, chance: 0.6 } },
    rakepass: { name: '스치며 할퀴기', fx: 'claw', reach: 'any', power: 1.15 },
    maul: { name: '찢어 물기', fx: 'bite', reach: 'near', power: 1.5 },
    kinghowl: { name: '달 보고 울기', fx: 'howl', reach: 'mates', power: 0, gives: { status: 'might', turns: 1, chance: 1 } },
  },
  charm: 'wolfcollar',
  gift: { name: '늑대 목걸이', packs: 0.18, desc: '모두가 같은 자세를 잡은 턴에는 {packs%} 더 아프게 때린다' },
  plea: { title: '밥그릇을 찾습니다', who: '빈밥그릇', day: '2003.11.6', text: '들개들이 온 동네 밥그릇을 모자로 쓰고 다녀요. 다섯 마리만 잡아서 벗겨 주세요.', mob: 'wilddog', n: 5, reward: { coins: 420, items: { meat: 3 } }, thanks: '밥그릇 다섯 개가 돌아왔습니다. 저희 집에는 개가 없는데요.' },
};

const deerwood: DenDef<'deerwood'> = {
  name: '사슴 숲', land: 'foxden', advise: 15, shape: 'wood',
  enter: [
    tell('사슴 숲. 자작나무인지 뿔인지, 가만히 서 있으면 알 수가 없다.'),
    either(say('warrior', '저 나무 방금 눈 깜빡였어. 진짜야.', 'surprise'), say('taoist', '나무 한 그루가 저희에게 고개를 숙였습니다.', 'surprise')),
  ],
  props: { antler: { count: 2, shade: [0, 1] }, fern: { count: 3 }, stump: { count: 1, shade: [0, 1] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 26 } }, log: { count: 2, shade: [1, 0] }, shrine: { count: 1, shade: [0, 1] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 16,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['roe', 'roe'], ['waterdeer', 'roe'], ['deer', 'roe'], ['stagbeetle', 'waterdeer'], ['stagbeetle', 'roe', 'roe'], ['deer', 'waterdeer', 'roe'], ['stagbeetle', 'deer', 'waterdeer']] },
  mobs: {
    waterdeer: {
      name: '고라니', level: 15, role: 'back', spd: 13, row: 1, strike: 'bash', stances: { normal: 5, assault: 2, first: 2 }, skills: { scream: 0.45 }, trait: { id: 'enrage' }, bane: [{ bolt: 1.3 }], drop: { wine: 0.15 },
      lore: ['얌전하게 생겼다. 입을 열기 전까지는.', '절반쯤 다치면 성이 나서 소리가 커진다. 조금씩 깎지 말고 한 번에 끝낸다.'],
    },
    roe: {
      name: '노루', level: 15, role: 'swift', spd: 20, row: 0, strike: 'bash', stances: { normal: 4, first: 4 }, skills: { hindkick: 0.4 }, trait: { id: 'nimble' }, bane: [{ ice: 1.3 }], drop: { meat: 0.12 },
      lore: ['제 방귀에 놀라 뛴다는 말을 가장 싫어한다. 사실이라서다.', '처음 오는 공격은 피하고 숨이 찬다. 가벼운 공격을 먼저 보낸다.'],
    },
    stagbeetle: {
      name: '사슴벌레', level: 16, role: 'heavy', def: 14, spd: 6, row: 0, strike: 'bash', stances: { guard: 5, normal: 3 }, skills: { pincerthrow: 0.4 }, trait: { id: 'guard' }, bane: [{ bolt: 1.4 }], drop: { meat: 0.15 },
      lore: ['이름에 사슴이 들어간다고 이 숲의 문지기를 맡았다.', '집게를 세워 뒷줄을 가린다. 먼저 잡거나 마비시킨다.'],
    },
    deer: {
      name: '사슴', level: 16, role: 'plain', spd: 10, row: 0, strike: 'bash', stances: { counter: 1 }, skills: { antlerhook: 0.35 }, bane: [{ fire: 1.3 }], drop: { wine: 0.12 },
      lore: ['웬만하면 먼저 때리지 않는다. 맞은 것은 꼭 돌려준다.', '자주 되받아친다. 반격 자세일 때는 기술로 친다.'],
    },
    redbud: {
      name: '붉은 꽃봉오리', level: 14, role: 'larva', spd: 1, evade: 0, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 1 }, trait: { id: 'bloom', skill: 'redbloom', turns: 2 }, bane: [{ fire: 1.6 }],
      lore: ['자면서도 볼이 붉다. 무슨 꿈인지는 말하지 않는다.', '피면 사슴이 더 아프게 때린다. 사슴이 성할 때 먼저 꺾는다.'],
    },
    whitebud: {
      name: '흰 꽃봉오리', level: 14, role: 'larva', spd: 1, evade: 0, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 1 }, trait: { id: 'bloom', skill: 'whitebloom', turns: 2 }, bane: [{ fire: 1.6 }],
      lore: ['하품을 하면 이슬이 맺힌다.', '피면 사슴이 낫는다. 사슴이 많이 다쳤을 때 먼저 꺾는다.'],
    },
    goldbud: {
      name: '노란 꽃봉오리', level: 14, role: 'larva', spd: 1, evade: 0, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 1 }, trait: { id: 'bloom', skill: 'goldbloom', turns: 2 }, bane: [{ fire: 1.6 }],
      lore: ['졸음 가루를 안고 잔다. 그래서 가장 깊이 잔다.', '피면 졸음 가루가 퍼져 모두 다치고 느려진다. 일행이 많이 다쳤을 때 먼저 꺾는다.'],
    },
  },
  king: 'flowerstag',
  lord: {
    name: '꽃뿔 사슴', title: '머리에 봄을 이고 사는', level: 16, hp: 6, atk: 1.5, def: 8, spd: 11, exp: 24, strike: 'bash', stances: { normal: 5, counter: 2, guard: 1 }, bane: [{ fire: 1.2 }],
    rule: { kind: 'brood', every: 4, most: 2, calls: 3, call: 'shakebuds', hint: '뿔을 흔들려 한다', spent: '더는 봉오리를 맺지 못한다', regains: '뿔에 다시 꽃을 피웠다', young: ['redbud', 'whitebud', 'goldbud'], moves: { petalstorm: 0.3, antlerpush: 0.35 } },
    lore: ['시를 짓는다. 운이 안 맞으면 뿔로 맞춘다.', '꽃봉오리 셋을 떨구면 두 턴 뒤에 핀다. 그 전에 가장 곤란한 것부터 꺾는다. 모두를 때리는 기술은 셋을 함께 친다.'],
    before: [
      say('flowerstag', '꽃이 피었소. 뿔에도 피고, 시에도 피었소.'),
      either(say('warrior', '머리에 벌 안 꼬여?', 'surprise'), say('taoist', '참으로 곱습니다. 무겁지는 않으십니까?', 'smile')),
      say('flowerstag', '무겁소. 그러나 시인의 머리는 본디 무거운 것이오.'),
      say('flowerstag', '한 수 읊어 드리리다. 마지막 줄은 뿔로 맺겠소.'),
    ],
    after: [
      say('flowerstag', '……다 졌구려. 보지 마시오. 벗은 것이나 매한가지요.', 'bare'),
      either(say('warrior', '꽃 없는 게 더 멋있는데? 뿔이 훤칠해.', 'smile'), say('taoist', '가지가 이리 고운 줄은 꽃에 가려 몰랐습니다.', 'smile')),
      say('flowerstag', '……정말이오?', 'bare'),
      tell('앙상한 뿔에 새 한 마리가 날아와 앉는다.'),
      say('flowerstag', '꽃이 지니 앉을 자리가 생기는구려. 이 가지는 그대들 것이오.', 'bare'),
    ],
  },
  skills: {
    scream: { name: '고라니 비명', fx: 'scream', reach: 'all', power: 0.5, gives: { status: 'fear', turns: 1, chance: 0.25 } },
    hindkick: { name: '돌아서 걷어차기', fx: 'hooves', reach: 'near', power: 1.3 },
    pincerthrow: { name: '집게로 메치기', fx: 'slam', reach: 'near', power: 1.4 },
    antlerhook: { name: '뿔로 걸어 넘기기', fx: 'bash', reach: 'near', power: 1.4 },
    petalstorm: { name: '꽃보라', fx: 'petals', reach: 'all', power: 0.65 },
    antlerpush: { name: '뿔로 밀어붙이기', fx: 'hooves', reach: 'near', power: 1.5 },
    shakebuds: { name: '꽃봉오리 떨구기', fx: 'petals', reach: 'self', power: 0 },
    redbloom: { name: '붉은 꽃 피우기', fx: 'redbloom', reach: 'mates', power: 0, gives: { status: 'might', turns: 2, chance: 1 } },
    whitebloom: { name: '흰 꽃 피우기', fx: 'whitebloom', reach: 'mates', power: 0, heal: 0.1 },
    goldbloom: { name: '졸음 가루', fx: 'goldbloom', reach: 'all', power: 2, gives: { status: 'frost', turns: 1, chance: 0.8 } },
  },
  charm: 'blossom',
  gift: { name: '꽃가지', spills: 0.3, desc: '한 사람을 고치면 곁의 사람도 그 {spills%}만큼 함께 낫는다' },
  plea: { title: '밤마다 누가 비명을 질러요', who: '잠못드는밤', day: '2004.5.19', text: '무서워서 신고했더니 고라니래요. 여섯 마리만 목을 쉬게 해 주세요.', mob: 'waterdeer', n: 6, reward: { coins: 420, items: { wine: 3 } }, thanks: '조용합니다. 너무 조용해서 제가 한번 질러 봤습니다.' },
};

const spiderwood: DenDef<'spiderwood'> = {
  name: '거미 숲', land: 'foxden', advise: 16, shape: 'wood',
  enter: [
    tell('거미 숲. 나무마다 작은 옷이 널려 있다. 소매가 모두 여덟 개다.'),
    either(say('warrior', '나 이런 데서 옷 맞춘 적 있어. 팔이 모자라더라.', 'smile'), say('taoist', '바느질이 곱습니다. 입을 사람은 만나고 싶지 않군요.')),
  ],
  props: { web: { count: 2, shade: [1, 1] }, spool: { count: 2, shade: [0, 1] }, clothes: { count: 2, shade: [1, 1] }, cocoon: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 1.4 }, light: { up: 20 } }, loom: { count: 1, shade: [0, 1] }, basket: { count: 1 } },
  seat: { shade: [2, 4], back: 1 }, scatter: 16,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['spiderling', 'spiderling', 'spiderling'], ['jumper', 'spiderling'], ['orbweaver', 'jumper'], ['trapdoor', 'spiderling'], ['jumper', 'orbweaver', 'spiderling'], ['trapdoor', 'orbweaver', 'spiderling'], ['trapdoor', 'jumper', 'orbweaver']] },
  mobs: {
    jumper: {
      name: '깡충거미', level: 16, role: 'plain', spd: 17, evade: 0.05, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 4, first: 3, assault: 1 }, skills: { stompdown: 0.4 }, trait: { id: 'leap' }, bane: [{ fire: 1.3 }], drop: { acorn: 0.25 },
      lore: ['제기를 서른 개까지 찼다. 발이 많아 반칙이라는 말이 있다.', '앞줄을 뛰어넘어 뒷줄을 때린다. 뒷줄이 수비로 받거나 먼저 잡는다.'],
    },
    orbweaver: {
      name: '무당거미', level: 16, role: 'back', spd: 11, row: 1, strike: 'slash', stances: { normal: 5, guard: 2 }, skills: { netthrow: 0.55 }, bane: [{ fire: 1.4 }], drop: { wine: 0.15 },
      lore: ['그물을 던지는 어부다. 놓친 것은 언제나 팔뚝만 했다.', '뒷줄에서 그물을 던져 느려지게 한다. 먼저 잡는 편이 낫다.'],
    },
    trapdoor: {
      name: '땅거미', level: 17, role: 'heavy', def: 6, spd: 9, row: 0, gait: 'slide', stances: { normal: 4, counter: 2 }, trait: { id: 'burrow', strike: 'hatchburst' }, bane: [{ ice: 1.3 }], drop: { meat: 0.15 },
      lore: ['땅거미가 지면 땅거미가 나온다. 말장난이 아니라 출근 시간이다.', '뚜껑을 닫은 턴에는 닿지 않는다. 그동안 고치고 막는다. 땅울림을 쓰면 튀어나온다.'],
    },
    spiderling: {
      name: '새끼거미', level: 16, role: 'throng', spd: 13, evade: 0.08, row: 0, gait: 'fly', strike: 'bite', stances: { normal: 5, first: 2 }, trait: { id: 'swarm' }, bane: [{ fire: 1.3 }],
      lore: ['낙하산을 타고 왔다. 내리는 법은 아직 못 배웠다.', '떼로 내려앉아 깨문다. 한꺼번에 때려 수를 줄인다.'],
    },
    bobbin: {
      name: '실뭉치', level: 17, role: 'larva', spd: 1, evade: 0, row: 0, gait: 'hop', stances: { normal: 1 }, still: true, trait: { id: 'wrap' }, bane: [{ fire: 2 }],
      lore: ['누가 들었는지는 나막신을 보고 맞힌다.', '깨뜨리면 안에 든 사람이 풀려난다. 불에 잘 탄다.'],
    },
  },
  king: 'weaver',
  lord: {
    name: '길쌈 어멈', title: '사람만 보면 옷부터 짓는', level: 17, hp: 5.8, atk: 1.5, def: 8, spd: 12, exp: 26, strike: 'slash', gait: 'slide', stances: { normal: 5, guard: 2, first: 1 }, bane: [{ fire: 1.2, venom: 0.5 }],
    rule: { kind: 'web', every: 3, bind: 'wrapup', says: { ready: '실을 뽑는다', readies: '실을 길게 뽑았다. 다음 턴에 한 사람을 감는다!' }, cocoon: 'bobbin', turns: 3, squeeze: 0.05, escort: ['spiderling', 'spiderling'], moves: { shuttledart: 0.35, scissorcut: 0.3 } },
    lore: ['치수를 재는 데는 도가 텄다. 살이 찌면 가장 먼저 안다.', '실로 한 사람을 감는다. 수비로 받으면 실이 끊어진다. 감겼으면 왕을 두고 실뭉치부터 깨뜨린다.'],
    before: [
      say('weaver', '아이고, 그 옷으로 여기까지 왔어? 감기 들겠네.'),
      either(say('warrior', '이거 갑옷이야. 안 추워.', 'smile'), say('taoist', '속에 하나 더 입었습니다만.', 'smile')),
      say('weaver', '가만있어 봐. 치수부터 재자. 팔이 둘뿐이네? 금방 하겠다.', 'measure'),
      say('weaver', '머리부터 발끝까지 한 벌이야. 숨은 조금씩만 쉬어!', 'measure'),
    ],
    after: [
      say('weaver', '에구, 실이 다 엉켰네. 이걸 언제 다 푼담.'),
      either(say('warrior', '한쪽 잡아 줄게. ……어, 나도 엉켰다.', 'laugh'), say('taoist', '끝은 제가 잡겠습니다. ……제가 묶인 듯합니다.', 'surprise')),
      say('weaver', '호호, 그대로 서 있어. 자네가 딱 실패로구먼.', 'measure'),
      say('weaver', '이 실은 가져가. 해지면 꿰매 입고, 밥은 먹고 다니고.'),
    ],
  },
  skills: {
    stompdown: { name: '높이 뛰어 찍기', fx: 'slam', reach: 'near', power: 1.3 },
    netthrow: { name: '그물 던지기', fx: 'web', reach: 'any', power: 0.85, gives: { status: 'frost', turns: 2, chance: 0.8 } },
    hatchburst: { name: '뚜껑 열고 덮치기', fx: 'claw', reach: 'near', power: 1.8 },
    shuttledart: { name: '북 던지기', fx: 'vital', reach: 'any', power: 1.25 },
    scissorcut: { name: '싹둑싹둑', fx: 'slash', reach: 'front', power: 1 },
    wrapup: { name: '둘둘 감기', fx: 'web', reach: 'any', power: 0.6, brace: true },
  },
  charm: 'spool',
  gift: { name: '실타래', snares: 0.25, desc: '느려진 적을 {snares%} 더 아프게 때린다' },
  plea: { title: '옷이 자꾸 생겨요', who: '옷장이꽉찼음', day: '2005.2.27', text: '자고 나면 누가 제 옷을 지어 놓고 갑니다. 소매가 여덟 개예요. 깡충거미 여섯 마리만 말려 주세요.', mob: 'jumper', n: 6, reward: { coins: 440, items: { talisman: 1 } }, thanks: '이제 소매가 두 개입니다. 장갑은 아직 네 켤레씩 옵니다.' },
};

const chestnut: DenDef<'chestnut'> = {
  name: '밤나무 골', land: 'foxden', advise: 16, shape: 'open',
  enter: [
    tell('밤나무 골. 발밑이 낙엽인지 밤송이인지는 밟아 보면 안다.'),
    either(say('warrior', '아야! ……밤송이였어.', 'sad'), say('taoist', '방금 밟았습니다. 밤송이였습니다.', 'sad')),
  ],
  props: { tree: { count: 3, shade: [1, 2] }, pile: { count: 3 }, roast: { count: 1, moves: { order: [0, 1, 2], fps: 6 }, light: { up: 14 } }, sack: { count: 2 }, mat: { count: 1, shade: [1, 0] }, hollow: { count: 1, shade: [0, 1] } },
  seat: { shade: [2, 3], back: 1 }, scatter: 26,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['burr', 'burr'], ['piglet', 'burr'], ['jay', 'burr'], ['nutweevil', 'burr'], ['jay', 'piglet', 'burr'], ['nutweevil', 'jay', 'burr'], ['nutweevil', 'piglet', 'jay']] },
  mobs: {
    burr: {
      name: '밤송이', level: 16, role: 'plain', def: 8, spd: 8, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 4, guard: 3 }, skills: { hug: 0.4 }, trait: { id: 'thorns' }, bane: [{ fire: 1.4 }], drop: { acorn: 0.4 },
      lore: ['누구든 안아 주고 싶어 한다. 안겨 본 사람은 다시 오지 않는다.', '가까이서 때리면 찔린다. 멀리서 치는 기술을 쓴다.'],
    },
    nutweevil: {
      name: '밤바구미', level: 17, role: 'plain', spd: 12, row: 0, strike: 'slash', stances: { normal: 5, assault: 2 }, skills: { drillnose: 0.45 }, trait: { id: 'pierce' }, bane: [{ fire: 1.3 }], drop: { wine: 0.12 },
      lore: ['밤마다 밤에 방을 들인다. 문은 꼭 하나만 낸다.', '막아도 뚫는다. 수비로 버티지 말고 먼저 잡는다.'],
    },
    jay: {
      name: '어치', level: 17, role: 'back', spd: 16, evade: 0.06, row: 1, strike: 'slash', stances: { normal: 5, first: 2 }, skills: { fancut: 0.35 }, trait: { id: 'parrot' }, bane: [{ bolt: 1.3 }], drop: { wine: 0.15 },
      lore: ['남의 말을 그대로 따라 한다. 제 목소리는 잊은 지 오래다.', '아프게 맞을수록 그 힘을 흉내 내 때린다. 약하게 치거나 한 번에 끝낸다.'],
    },
    piglet: {
      name: '새끼 멧돼지', level: 16, role: 'stout', spd: 12, row: 0, strike: 'bash', stances: { normal: 3, assault: 4 }, windup: { skill: 'bowlbutt', chance: 0.4 }, bane: [{ ice: 1.3 }], drop: { meat: 0.25 },
      lore: ['함지박을 쓰면 무서운 것이 없다. 앞이 안 보여서다.', '땅을 긁으면 다음 턴에 들이받는다. 끊거나 수비로 받는다.'],
    },
    nut2: {
      name: '둘째 알밤', level: 17, role: 'heavy', def: 4, spd: 14, row: 0, gait: 'hop', strike: 'bash', stances: { assault: 4, normal: 3 }, skills: { nutpunch: 0.45 }, trait: { id: 'kin' }, bane: [{ fire: 1.3 }],
      lore: ['형보다 먼저 나서다가 형보다 먼저 눕는다.', '주먹이 맵다. 하나만 쓰러뜨리면 곧 다시 일어난다.'],
    },
    nut3: {
      name: '셋째 알밤', level: 17, role: 'stout', def: 4, spd: 9, row: 1, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 3 }, skills: { ointment: 0.45 }, trait: { id: 'kin' }, bane: [{ fire: 1.3 }],
      lore: ['약 보따리에 고약이 반, 콧물 닦은 수건이 반이다.', '뒷줄에서 형들을 고친다. 하나만 쓰러뜨리면 곧 다시 일어난다.'],
    },
  },
  king: 'nutbros',
  lord: {
    name: '알밤 삼 형제', title: '한 지붕 아래 셋이 사는', level: 17, hp: 3.2, atk: 1.35, def: 8, spd: 10, exp: 26, trait: { id: 'kin' }, pricks: [0.2, 0], strike: 'bash', gait: 'hop', stances: { normal: 4, guard: 3, assault: 1 }, bane: [{ fire: 1.3 }, { fire: 1.15 }],
    rule: { kind: 'trio', hits: 6, at: 0.7, brothers: ['nut2', 'nut3'], first: '첫째 알밤', opens: '밤송이가 쩍 벌어지고 삼 형제가 튀어나왔다!', moves: { rollover: 0.45 }, out: { shieldpush: 0.4 } },
    lore: ['한집에 산다. 방이 하나라 잠꼬대까지 외운다.', '밤송이는 가까이서 때리면 찔린다. 여러 번 쳐서 깨면 셋이 나온다. 하나라도 서 있으면 쓰러진 형제가 일어나니, 셋을 고르게 깎아 함께 쓰러뜨린다.'],
    before: [
      say('nutbros', '누구냐! 첫째가 물었다! 둘째도 물었다! 셋째는 졸리다!'),
      either(say('warrior', '셋이야, 하나야?', 'surprise'), say('taoist', '세 분이십니까, 한 분이십니까?', 'surprise')),
      say('nutbros', '셋이지만 하나다! 집이 좁아서 그렇다! 밀지 마, 형!'),
      say('nutbros', '남는 방은 없다! 가시는 많다! 얘들아, 굴러라!'),
    ],
    after: [
      say('nutbros', '으앙! 집이 쪼개졌어! 형이 밀어서 그래!', 'cry'),
      either(say('warrior', '울지 마. 이제 방이 세 칸이네!', 'laugh'), say('taoist', '울지 마십시오. 이제 방이 세 칸입니다.', 'smile')),
      say('nutbros', '……세 칸? 한 칸씩 쓴다고?', 'cry'),
      tell('삼 형제가 껍데기 세 조각에 하나씩 들어가 눕는다. 한동안 조용하다.'),
      say('nutbros', '……형, 자? 여기 너무 넓다. 다시 붙어 자자.'),
    ],
  },
  skills: {
    hug: { name: '와락 껴안기', fx: 'spines', reach: 'near', power: 1.3 },
    drillnose: { name: '코로 구멍 뚫기', fx: 'drill', reach: 'near', power: 1.35 },
    fancut: { name: '부채로 베기', fx: 'slash', reach: 'any', power: 1.1 },
    bowlbutt: { name: '함지박 박치기', fx: 'hooves', reach: 'near', power: 2, brace: true },
    nutpunch: { name: '꿀밤 먹이기', fx: 'bash', reach: 'near', power: 1.35 },
    ointment: { name: '고약 붙이기', fx: 'heal', reach: 'mates', power: 0, heal: 0.05 },
    rollover: { name: '굴러서 깔아뭉개기', fx: 'spines', reach: 'front', power: 1.1 },
    shieldpush: { name: '껍데기로 밀치기', fx: 'bash', reach: 'near', power: 1.4 },
  },
  charm: 'burrthorn',
  gift: { name: '밤 가시', pricks: 0.3, desc: '가까이서 맞으면 받은 피해의 {pricks%}를 되돌려 준다' },
  plea: { title: '굽던 밤이 걸어갔어요', who: '군밤장수아들', day: '2003.10.25', text: '아버지가 굽던 밤이 일어나서 나갔습니다. 밤송이 여섯만 도로 담아 주세요.', mob: 'burr', n: 6, reward: { coins: 440, items: { meat: 2, wine: 1 } }, thanks: '다섯이 돌아왔습니다. 하나는 아버지랑 장기를 두고 있습니다.' },
};

const flowerbed: DenDef<'flowerbed'> = {
  name: '홀리는 꽃밭', land: 'foxden', advise: 17, shape: 'open',
  enter: [
    tell('홀리는 꽃밭. 신이 여러 켤레 놓여 있다. 나간 발자국은 없다.'),
    either(say('warrior', '좋은 냄새 난다. 조금만 더 가 볼까?', 'smile'), say('taoist', '코를 막고 걸으시지요. 저는 이미 늦은 듯합니다.', 'smile')),
  ],
  props: { yawn: { count: 3, shade: [1, 1], moves: { order: [0, 1], fps: 0.8 } }, arch: { count: 2, shade: [1, 2] }, censer: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 } }, shoes: { count: 2, shade: [1, 0] }, pot: { count: 1, shade: [0, 1] }, bulb: { count: 2, shade: [0, 1], light: { up: 24 } } },
  seat: { shade: [2, 4], back: 1 }, scatter: 26,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['dandelion', 'nettle'], ['burweed', 'dandelion'], ['nettle', 'burweed'], ['sunflower', 'dandelion'], ['nettle', 'burweed', 'dandelion'], ['sunflower', 'nettle', 'dandelion'], ['sunflower', 'burweed', 'nettle']] },
  mobs: {
    nettle: {
      name: '쐐기풀', level: 17, role: 'plain', spd: 12, row: 0, strike: 'slash', stances: { normal: 4, guard: 2, counter: 2 }, skills: { leafslap: 0.4 }, trait: { id: 'rash' }, bane: [{ ice: 1.4 }], drop: { wine: 0.12 },
      lore: ['만지지 말라는 팻말을 들었다. 그래도 꼭 만지는 사람이 있다.', '가까이서 때리면 옻이 오른다. 멀리서 치거나 한 사람이 도맡는다.'],
    },
    burweed: {
      name: '도꼬마리', level: 17, role: 'stout', spd: 9, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { burstick: 0.5 }, bane: [{ fire: 1.4 }], drop: { acorn: 0.3 },
      lore: ['한번 붙으면 안 떨어진다. 헤어지는 법을 못 배웠다.', '달라붙어 느려지게 한다. 느려진 사람은 맨 나중에 움직인다.'],
    },
    sunflower: {
      name: '해바라기', level: 18, role: 'heavy', spd: 7, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, assault: 2 }, skills: { facebutt: 0.35 }, trait: { id: 'grow', steps: 3, how: '초롱을 올려다보며 자랐다' }, bane: [{ ice: 1.4 }], drop: { meat: 0.12 },
      lore: ['초롱을 해로 알고 따라왔다. 아무도 말해 주지 못했다.', '턴마다 자라 더 아프게 때린다. 자라기 전에 잡거나 얼린다.'],
    },
    dandelion: {
      name: '민들레', level: 17, role: 'back', spd: 13, row: 1, strike: 'bash', stances: { normal: 5, first: 2 }, skills: { sneeze: 0.5 }, trait: { id: 'split' }, bane: [{ fire: 1.5 }], drop: { wine: 0.12 },
      lore: ['재채기만 안 하면 멋쟁이다. 봄에는 그게 어렵다.', '쓰러지면 홀씨가 날려 둘로 갈라진다. 불로 태우면 날리지 않는다.'],
    },
  },
  king: 'flytrap',
  lord: {
    name: '파리지옥 마님', title: '손님을 가리지 않는', level: 18, hp: 6, atk: 1.75, def: 6, spd: 9, exp: 28, strike: 'bash', gait: 'slide', stances: { normal: 5, guard: 2 }, bane: [{ fire: 1.2, venom: 0.7 }],
    rule: { kind: 'swallow', every: 4, gulp: 'gobble', full: 'munch', spill: 0.07, digest: 0.07, turns: 2, maw: { at: '입', inside: '입속' }, lures: 'charm', says: { ready: '입을 벌린다', readies: '입을 쩍 벌렸다. 다음 턴에 삼킨다!', full: '볼이 불룩하다' }, moves: { perfume: 0.4, vinewhip: 0.3 } },
    lore: ['향수는 하루에 세 번 뿌린다. 끼니도 그쯤이다.', '향수에 홀린 사람은 제 발로 입에 들어간다. 정화하면 정신을 차린다. 삼켜졌으면 세게 때려 뱉게 한다.'],
    before: [
      say('flytrap', '어머, 손님. 마침 저녁상을 차리던 참이에요.'),
      either(say('warrior', '밥 줘? 뭐 나오는데?', 'smile'), say('taoist', '고맙습니다. 무엇이 나옵니까?', 'smile')),
      say('flytrap', '손님이요.'),
      say('flytrap', '신은 저쪽에 두세요. 나가실 때 찾으시면 돼요. 나가시면요.'),
    ],
    after: [
      say('flytrap', '끄윽. ……어머, 실례.', 'burp'),
      tell('마님이 뱉은 것이 수북하다. 짚신 여섯 짝, 갓 하나, 그리고 모기 한 마리.'),
      either(say('warrior', '모기는 멀쩡한데?', 'surprise'), say('taoist', '모기는 아직 살아 있습니다.', 'surprise')),
      say('flytrap', '맛만 봤어요. 저 사실 큰 건 소화를 못 해요. 비밀이에요.', 'burp'),
      say('flytrap', '꽃가루 가져가세요. 다음엔 정말 밥만 드시고 가시고요.'),
    ],
  },
  skills: {
    leafslap: { name: '잎으로 뺨 때리기', fx: 'slash', reach: 'near', power: 1.3 },
    burstick: { name: '달라붙기', fx: 'spines', reach: 'any', power: 0.9, gives: { status: 'frost', turns: 2, chance: 0.7 } },
    facebutt: { name: '얼굴로 박치기', fx: 'bash', reach: 'near', power: 1.35 },
    sneeze: { name: '재채기', fx: 'seeds', reach: 'all', power: 0.45 },
    perfume: { name: '향수 뿌리기', fx: 'scent', reach: 'any', power: 0, gives: { status: 'charm', turns: 1, chance: 0.75 } },
    vinewhip: { name: '덩굴로 후려치기', fx: 'slash', reach: 'front', power: 1.05 },
    gobble: { name: '덥석', fx: 'devour', reach: 'any', power: 0.6, brace: true },
    munch: { name: '입에 문 채 휘두르기', fx: 'bash', reach: 'front', power: 1.2 },
  },
  charm: 'pollen',
  gift: { name: '꽃가루', dazes: { status: 'charm', turns: 1 }, desc: '치명타를 맞은 적이 {dazes.turns}턴 동안 홀린다. 주인과 왕, 제자리에 붙박인 것은 홀리지 않는다.' },
  plea: { title: '해바라기가 저만 봐요', who: '햇님반장', day: '2002.7.14', text: '제 별명에 해가 들어가서 그런가 봐요. 부담스럽습니다. 다섯 송이만 고개를 돌려 주세요.', mob: 'sunflower', n: 5, reward: { coins: 460, items: { wine: 3 } }, thanks: '이제 아무도 저를 안 봅니다. 조금 서운합니다.' },
};

const cliffnest: DenDef<'cliffnest'> = {
  name: '벼랑 둥지', land: 'foxden', advise: 17, shape: 'open',
  enter: [
    tell('벼랑 둥지. 구름이 발아래에 있다. 내려다보지 않는 편이 낫다.'),
    either(say('warrior', '내려다봤어. 나 여기서 살래. 못 내려가.', 'surprise'), say('taoist', '내려다보았습니다. 기도부터 하겠습니다.', 'surprise')),
  ],
  props: { nest: { count: 2, shade: [1, 0] }, pine: { count: 2, shade: [1, 2] }, ladder: { count: 1, shade: [0, 1] }, flag: { count: 3, shade: [0, 1], moves: { order: [0, 1], fps: 3 } }, rock: { count: 2, shade: [0, 1] }, feathers: { count: 2 } },
  seat: { shade: [2, 4], back: 1 }, scatter: 24,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['nestegg', 'martin'], ['martin', 'martin'], ['goat', 'martin'], ['hawk', 'nestegg'], ['goat', 'hawk'], ['hawk', 'martin', 'nestegg'], ['goat', 'hawk', 'martin']] },
  mobs: {
    goat: {
      name: '산양', level: 17, role: 'heavy', def: 10, spd: 9, row: 0, strike: 'bash', stances: { normal: 4, guard: 3 }, windup: { skill: 'cliffbutt', chance: 0.4 }, bane: [{ bolt: 1.3, ice: 0.7 }], drop: { meat: 0.2 },
      lore: ['벼랑 끝에서 낮잠을 잔다. 돌아누울 때만 조심한다.', '뒤로 물러나면 다음 턴에 들이받는다. 끊거나 수비로 받는다.'],
    },
    hawk: {
      name: '매', level: 18, role: 'swift', spd: 19, evade: 0.08, row: 0, gait: 'fly', stances: { normal: 4, first: 3, assault: 2 }, skills: { talondive: 0.4 }, trait: { id: 'hunter' }, bane: [{ bolt: 1.4 }], drop: { meat: 0.12 },
      lore: ['제 이름표를 떼어 들고 딴청을 피운다. 그 이름표가 시치미다.', '가장 많이 다친 사람을 쫓는다. 내리꽂힐 때는 뒷줄까지 온다. 그 사람부터 고치거나 수비로 받는다.'],
    },
    nestegg: {
      name: '둥지 알', level: 17, role: 'larva', spd: 4, row: 0, gait: 'hop', strike: 'bite', stances: { normal: 1 }, trait: { id: 'hatch', into: 'hawk', turns: 3 }, bane: [{ fire: 1.3 }], drop: { meat: 0.1 },
      lore: ['부리가 먼저 나왔다. 나머지는 아직 생각 중이다.', '몇 턴 두면 매가 된다. 그 전에 깨뜨리거나 얼린다.'],
    },
    martin: {
      name: '제비', level: 17, role: 'swift', spd: 21, row: 1, gait: 'fly', strike: 'slash', stances: { normal: 4, first: 4 }, skills: { swallowcut: 0.45 }, trait: { id: 'nimble' }, bane: [{ bolt: 1.4 }], drop: { wine: 0.15 },
      lore: ['다리를 고쳐 준 집에 박씨를 돌린다. 아직 세 집 남았다.', '처음 오는 공격은 피하고 숨이 찬다. 가벼운 공격을 먼저 보낸다.'],
    },
  },
  king: 'eagle',
  lord: {
    name: '수리 어미', title: '걱정이 하늘보다 높은', level: 18, hp: 5.4, atk: 1.25, def: 8, spd: 15, exp: 28, stances: { normal: 5, first: 2, assault: 2 }, bane: [{ bolt: 1.2 }],
    rule: { kind: 'sky', every: 4, soar: 'takeoff', plunge: 'skyfall', hint: '하늘을 올려다본다', crash: 0.1, nest: 'nestegg', escort: ['nestegg', 'nestegg'], moves: { talonrake: 0.35, wingstorm: 0.3 } },
    lore: ['앞치마 주머니에 약과 부적과 여벌 턱받이가 들었다.', '둥지 알을 두면 매가 되고, 깨뜨리면 성을 낸다. 날아오르면 멀리서 쳐서 떨어뜨리거나, 노려진 사람이 수비로 받는다.'],
    before: [
      say('eagle', '쉿! 방금 재웠다. 발소리를 내면 가만두지 않겠다!'),
      either(say('warrior', '미안! 까치발로 걸을게!', 'surprise'), say('taoist', '송구합니다. 까치발로 걷겠습니다.', 'sad')),
      say('eagle', '까치? 까치는 알을 물어 간다! 너희, 까치 편이냐!'),
      say('eagle', '우리 애한테서 열 걸음 물러서라. 아니, 벼랑 끝까지!'),
    ],
    after: [
      say('eagle', '……애는. 우리 애는 괜찮으냐.'),
      tell('포대기 속의 알이 달그락거리더니 하품을 한다.'),
      say('eagle', '잘 잤니, 아가. 엄마가 조금 시끄러웠지.', 'soft'),
      either(say('warrior', '이 난리에 계속 잔 거야? 큰 인물 되겠네.', 'laugh'), say('taoist', '내내 주무셨군요. 대범한 아이입니다.', 'smile')),
      say('eagle', '……그렇지? 이 깃은 가져가라. 벼랑 아래는 춥다.', 'soft'),
    ],
  },
  skills: {
    cliffbutt: { name: '벼랑 끝 박치기', fx: 'hooves', reach: 'near', power: 2.1, brace: true },
    talondive: { name: '내리꽂혀 할퀴기', fx: 'claw', reach: 'any', power: 1.15 },
    swallowcut: { name: '물 차듯 베기', fx: 'slash', reach: 'any', power: 1.2 },
    talonrake: { name: '발톱으로 움키기', fx: 'claw', reach: 'near', power: 1.5 },
    wingstorm: { name: '깃털 폭풍', fx: 'feathers', reach: 'all', power: 0.6 },
    takeoff: { name: '벼랑에서 뛰어오르기', fx: 'gust', reach: 'self', power: 0, hides: 'aloft' },
    skyfall: { name: '하늘에서 떨어지기', fx: 'feathers', reach: 'any', power: 2.2, brace: true },
  },
  charm: 'eaglefeather',
  gift: { name: '수리 깃', afar: 0.12, desc: '멀리서 치는 기술로 {afar%} 더 아프게 때린다' },
  plea: { title: '연이 안 내려와요', who: '방패연', day: '2004.1.22', text: '벼랑에 걸린 연에 제비가 세를 들었습니다. 여섯 마리만 이사를 부탁드려요.', mob: 'martin', n: 6, reward: { coins: 460, items: { meat: 4 } }, thanks: '연이 돌아왔습니다. 안에 짐이 조금 남아 있습니다.' },
};

const ginsengvale: DenDef<'ginsengvale'> = {
  name: '심마니 골', land: 'foxden', advise: 18, shape: 'wood',
  enter: [
    tell('심마니 골. 나무마다 붉은 끈이 매여 있다. 헛걸음한 사람의 수라고 한다.'),
    either(say('warrior', '산삼 하나면 집을 산대! 눈 크게 떠!', 'laugh'), say('taoist', '산삼을 보면 심봤다 하고 외치는 법입니다.', 'smile')),
  ],
  props: { hut: { count: 1, shade: [1, 1] }, herbs: { count: 2, shade: [1, 1] }, hoe: { count: 2 }, glow: { count: 3, moves: { order: [0, 1, 2, 1], fps: 2.4 }, light: { up: 14 } }, altar: { count: 1, shade: [0, 1] }, mark: { count: 3 } },
  seat: { shade: [2, 4], back: 1 }, scatter: 16,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['rootling', 'bellflower'], ['lacquer', 'rootling'], ['pitviper', 'rootling'], ['lacquer', 'bellflower'], ['pitviper', 'bellflower'], ['pitviper', 'lacquer', 'rootling'], ['pitviper', 'lacquer', 'bellflower']] },
  mobs: {
    rootling: {
      name: '동자삼', level: 18, role: 'swift', spd: 22, evade: 0.1, row: 0, strike: 'bash', stances: { normal: 4, first: 3 }, trait: { id: 'runner', turns: 2 }, bane: [{ fire: 1.3 }], drop: { ginseng: 0.35 },
      lore: ['캐려 들면 운다. 심마니는 달래다가 해가 진다.', '몇 턴 뒤 달아난다. 그 전에 잡으면 산삼을 줄 때가 있다.'],
    },
    bellflower: {
      name: '도라지', level: 18, role: 'back', spd: 12, row: 1, strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { tonic: 0.55, bellring: 0.45 }, bane: [{ fire: 1.3 }], drop: { wine: 0.2 },
      lore: ['깊은 산에서 노래 연습을 한다. 후렴밖에 모른다.', '뒷줄에서 무리를 고친다. 먼저 잡는 편이 낫다.'],
    },
    lacquer: {
      name: '옻나무', level: 18, role: 'stout', def: 6, spd: 8, row: 0, strike: 'slash', stances: { normal: 5, guard: 2 }, skills: { lacquerflick: 0.45 }, trait: { id: 'rash' }, bane: [{ fire: 1.5 }], drop: { wine: 0.12 },
      lore: ['옻칠 장인이다. 악수를 청하면 모두 뒷짐을 진다.', '가까이서 때리면 옻이 오른다. 멀리서 치거나 한 사람이 도맡는다.'],
    },
    pitviper: {
      name: '까치살모사', level: 18, role: 'heavy', spd: 10, row: 0, gait: 'slide', strike: 'bite', stances: { normal: 4, assault: 3, counter: 1 }, windup: { skill: 'sevensteps', chance: 0.4 }, bane: [{ ice: 1.4, venom: 0.5 }], drop: { meat: 0.15 },
      lore: ['물린 사람의 걸음을 센다. 여섯쯤에서 꼭 딴생각을 한다.', '입을 벌리면 다음 턴에 크게 문다. 끊거나 수비로 받는다.'],
    },
    sprout: {
      name: '산삼 잎', level: 19, role: 'larva', spd: 1, evade: 0, row: 0, gait: 'hop', stances: { normal: 1 }, still: true, trait: { id: 'bait' },
      lore: ['얼굴이 땅속에 있어 표정을 잎으로 짓는다.', '하나만 진짜다. 떨고 있는 것을 뽑으면 산삼이 끌려 나온다.'],
    },
  },
  king: 'oldginseng',
  lord: {
    name: '천 년 산삼', title: '천 년째 들키지 않은', level: 19, hp: 6, atk: 1.75, def: 8, spd: 11, exp: 30, strike: 'bash', stances: { normal: 5, guard: 2, counter: 1 }, bane: [{ fire: 1.2, venom: 0.7 }],
    rule: { kind: 'shuffle', each: 0.22, dig: 'digin', hint: '땅을 판다', below: { rootsnare: 0.55 }, leaf: 'sprout', leaves: 3, puff: 'lacquerflick', turns: 2, heals: 0.03, pull: 0.1, moves: { rootkick: 0.4, rootsnare: 0.2 } },
    lore: ['캐러 온 사람들이 두고 간 호미가 광에 가득하다.', '많이 다치면 땅에 숨고 똑같은 잎이 셋 돋는다. 떨고 있는 것이 진짜다. 가짜를 건드리면 옻이 오른다.'],
    before: [
      say('oldginseng', '아무도 없다. 여기는 그냥 흙이다.'),
      either(say('warrior', '흙이 말을 하네?', 'surprise'), say('taoist', '요즘은 흙도 말을 합니까?', 'surprise')),
      say('oldginseng', '천 년 동안 백 놈이 왔다. 모두 도라지를 캐 갔지. 허허.'),
      say('oldginseng', '너희는 눈이 좋구나. 곤란하다. 아주 곤란해!'),
    ],
    after: [
      say('oldginseng', '들켰구나. 천 년을 숨었는데, 들켰어.', 'relief'),
      either(say('warrior', '심봤다!', 'laugh'), say('taoist', '심봤다. ……한번 해 보고 싶었습니다.', 'smile')),
      say('oldginseng', '그 말을 천 년 만에 듣는구나. 생각보다 나쁘지 않아.', 'relief'),
      say('oldginseng', '실은 심심했다. 뿌리 하나 줄 테니 또 찾으러 오너라. 스물까지 세고!', 'relief'),
    ],
  },
  skills: {
    bellring: { name: '꽃 종 울리기', fx: 'melody', reach: 'any', power: 1.05 },
    tonic: { name: '도라지 달인 물', fx: 'heal', reach: 'mates', power: 0, heal: 0.14 },
    lacquerflick: { name: '옻 뿌리기', fx: 'lacquer', reach: 'any', power: 0.95, gives: { status: 'curse', turns: 2, chance: 0.5 } },
    sevensteps: { name: '일곱 걸음 독니', fx: 'bite', reach: 'near', power: 2, brace: true, gives: { status: 'poison', turns: 3, chance: 1 } },
    rootkick: { name: '뿌리로 걷어차기', fx: 'bash', reach: 'near', power: 1.5 },
    rootsnare: { name: '잔뿌리로 휘감기', fx: 'roots', reach: 'any', power: 0.85, gives: { status: 'frost', turns: 1, chance: 0.8 } },
    digin: { name: '땅속으로 숨기', fx: 'poof', reach: 'self', power: 0, hides: 'under' },
  },
  charm: 'oldroot',
  gift: { name: '산삼 뿌리', broth: 0.35, desc: '산삼을 쓰면 곁의 사람도 모두 체력 {broth%}를 되찾는다' },
  plea: { title: '더덕인 줄 알았는데', who: '심못봤다', day: '2005.9.9', text: '더덕을 캐 왔더니 까치살모사가 따라왔어요. 문 앞에서 제 걸음을 셉니다. 다섯 마리만 부탁합니다.', mob: 'pitviper', n: 5, reward: { coins: 480, items: { talisman: 2 } }, thanks: '갔습니다. 제가 여덟 걸음째 걷는 것을 보고 실망하면서요.' },
};

export const VALE = { wolfden, deerwood, spiderwood, chestnut, flowerbed, cliffnest, ginsengvale };
