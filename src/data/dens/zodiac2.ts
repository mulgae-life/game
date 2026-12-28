import { either, own, say, tell } from '../story/step';
import type { DenDef } from './def';
import { always } from './zodiac';

// 책력에 도장을 찍어 줄 열두 띠의 마당 가운데 가운데 네 곳. 원숭이, 닭, 개, 돼지

const trickfair: DenDef<'trickfair'> = {
  name: '재주 난전', land: 'void', song: 'goblin', since: 1, ring: 'zodiac', after: 'yarnsheep', advise: 37, shape: 'open',
  enter: [
    tell('재주 난전. 붉은 보자기마다 누가 손을 내밀었다 거두었다 한다.'),
    either(say('warrior', '다들 손만 내밀고 있네. 악수하자는 거야?', 'surprise'), say('mage', '다들 손만 내밀고 있어요. 뭐 달라는 걸까요?', 'surprise')),
  ],
  props: { stall: { count: 2, shade: [1, 1] }, drums: { count: 1, shade: [1, 0] }, poles: { count: 2, shade: [0, 2] }, masks: { count: 1, shade: [0, 1] }, rope: { count: 1, shade: [1, 1] }, crate: { count: 2, shade: [0, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 3 }, light: { up: 34 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 24,
  floor: { w: 30, h: 26, count: 5, chests: 2, groups: [['mockape', 'mockape'], ['discus', 'jegi'], ['stringdoll', 'mockape'], ['jegi', 'jegi'], ['discus', 'discus'], ['stringdoll', 'jegi', 'mockape'], ['discus', 'mockape', 'jegi']] },
  mobs: {
    mockape: {
      name: '흉내원숭이', level: 37, role: 'plain', def: 4, spd: 13, row: 0, gait: 'hop', strike: 'slash', stances: { normal: 1 }, trait: { id: 'ape' }, bane: [{ ice: 1.3 }], drop: { meat: 0.15 },
      lore: ['남이 하는 짓은 다 따라 해야 직성이 풀린다. 제가 하고 싶은 것은 아직 못 정했다.', '저보다 바로 앞에 움직인 사람을 따라 한다. 그 사람이 쉬거나 고쳤으면 가만히 있는다.'],
    },
    discus: {
      name: '원반', level: 37, role: 'swift', def: 6, spd: 27, row: 0, gait: 'fly', strike: 'bash', stances: { normal: 1 }, trait: { id: 'boomerang', skill: 'discthrow', back: 'discback' }, bane: [{ bolt: 1.4 }], drop: { talisman: 0.1 },
      lore: ['던지면 꼭 돌아온다고 큰소리친다. 어디로 돌아오는지는 말해 주지 않는다.', '앞줄을 치고, 턴이 끝날 때 돌아오며 뒷줄을 친다. 던져진 뒤에 맞히면 떨어져 돌아오지 못한다.'],
    },
    jegi: {
      name: '제기', level: 37, role: 'heavy', def: 3, spd: 11, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, assault: 2 }, skills: { tasseldrop: 0.35 }, trait: { id: 'juggle' }, bane: [{ fire: 1.2 }], drop: { wine: 0.12 },
      lore: ['한 번이라도 더 차이고 싶다. 쉰둘까지 가 본 것이 평생의 자랑이다.', '한 턴에 이어서 맞을수록 더 아파한다. 턴이 바뀌면 처음부터다.'],
    },
    stringdoll: {
      name: '꼭두각시', level: 38, role: 'back', def: 2, spd: 24, row: 1, strike: 'bash', stances: { normal: 1 }, skills: { jointslap: 0.35 }, trait: { id: 'puppet', skill: 'stringyank' }, bane: [{ fire: 1.4 }], drop: { wine: 0.15 },
      lore: ['줄에 매달려 살아서, 저도 누구에게 줄을 매어 보고 싶다. 누가 저를 당기는지는 올려다보지 않는다.', '턴마다 곁의 적 하나에 줄을 맨다. 매인 것은 같은 사람을 두 번 때린다. 꼭두각시부터 잡거나 굳힌다.'],
    },
  },
  king: 'rpsmonkey',
  lord: {
    name: '가위바위 원숭이', title: '지고는 못 사는', level: 38, hp: 7.2, atk: 2.5, def: 8, spd: 18, exp: 56, gait: 'hop', strike: 'bash', stances: { normal: 1 }, bane: [{ ice: 1.2 }],
    rule: {
      kind: 'hands', wins: 1.3, loses: 0.6, rounds: 3, falls: 2, often: 0.6, down: '져서 돌아앉았다', gloat: 'sangmospin', hint: '상모를 크게 돌리려 한다', moves: {},
      hands: [{ pose: 'assault', name: '바위', skill: 'fistdrop' }, { pose: 'first', name: '가위', skill: 'snipsnip' }, { pose: 'guard', name: '보', skill: 'palmcover' }],
    },
    lore: ['열두 신 가운데 재주가 가장 많고 지는 것을 가장 못 참는다. 지면 삼세판이고, 또 지면 다섯 판이다.', '맹공은 바위, 선공은 가위, 수비는 보다. 지난 턴에 우리가 가장 많이 낸 손을 그대로 낸다. 이긴 사람은 더 아프게, 진 사람은 덜 아프게 때린다. 절반을 넘겨 이기면 한 판이고, 세 판을 먼저 따면 원숭이가 삐쳐 돌아앉는다.'],
    before: [
      say('rpsmonkey', '야야, 거기 고양이! 열둘에 못 낀 흉내 내 줄까?'),
      ...always('rogue', '됐음. 하지 마셈.', '하지 마요.'),
      say('rpsmonkey', '고양이는 나랑 해서 졌지롱! 고양이 발은 늘 주먹이잖아!'),
      tell('그림자밟기가 제 발을 본다. 주먹이다.', { other: 'rogue' }),
      tell('앞발을 내려다본다. 주먹이다.', { hero: 'rogue' }),
      say('rpsmonkey', '억울하면 가위바위보! 지면 삼세판이다?'),
    ],
    after: [
      say('rpsmonkey', '에이, 졌네. 대신 기막힌 흉내 하나 보여 줄게.'),
      tell('원숭이가 두 손을 귀처럼 세우고 깡충 뛰어온다.'),
      say('rpsmonkey', '오늘이에요?', 'hare'),
      either(say('mage', '와, 토끼다! 똑같아요!', 'smile'), say('warrior', '하하, 똑같다 똑같아!', 'laugh')),
      tell('아무도 대답하지 않는다.'),
      say('rpsmonkey', '……네, 내일 올게요.', 'hare'),
      tell('다시 뛰어온다. 다시 묻고, 다시 돌아간다. 아무도 웃지 않는다.'),
      either(say('mage', '마지막 밤도 해 봐요.', 'sad'), say('warrior', '마지막 밤도 해 봐.')),
      tell('원숭이가 손을 내린다.'),
      say('rpsmonkey', '그건 못 해. 그날은 안 왔거든.'),
      tell('원숭이가 책력에 도장을 찍는다. 이번에는 까불지 않는다.'),
    ],
  },
  skills: {
    discthrow: { name: '쌩 날아가기', fx: 'discspin', reach: 'front', power: 0.75 },
    discback: { name: '돌아오며 치기', fx: 'discspin', reach: 'front', power: 0.75 },
    tasseldrop: { name: '술 펴고 내리꽂기', fx: 'tasselburst', reach: 'any', power: 1.3 },
    jointslap: { name: '팔다리 휘두르기', fx: 'bash', reach: 'any', power: 1.1 },
    stringyank: { name: '줄 당기기', fx: 'stringpull', reach: 'mates', power: 0 },
    fistdrop: { name: '바위로 내려치기', fx: 'fistclash', reach: 'near', power: 1.55 },
    snipsnip: { name: '가위로 자르기', fx: 'scissorclash', reach: 'any', power: 1.45 },
    palmcover: { name: '보로 덮기', fx: 'palmclash', reach: 'front', power: 0.95 },
    sangmospin: { name: '상모 크게 돌리기', fx: 'streamer', reach: 'all', power: 1.25 },
  },
  spirit: 'mimicry',
  plea: { title: '원반이 안 돌아옵니다', who: '좌판지기', day: '새해 2일째', text: '던지면 돌아온다더니 사흘째 감감무소식입니다. 원반 다섯만 붙잡아 주세요.', mob: 'discus', n: 5, reward: { coins: 1350, items: { talisman: 2 } }, thanks: '돌아왔습니다. 그런데 제 뒤통수로 돌아왔습니다.' },
};

const roostyard: DenDef<'roostyard'> = {
  name: '홰치는 마당', land: 'void', song: 'haunt', since: 1, ring: 'zodiac', after: 'rpsmonkey', advise: 38, shape: 'open',
  enter: [
    tell('홰치는 마당. 횃대마다 닭이 앉아 있는데 우는 닭이 없다.'),
    either(say('taoist', '닭장이 이리 조용하다니, 이상한 일입니다.', 'surprise'), say('mage', '닭이 이렇게 많은데 왜 조용하죠?', 'surprise')),
  ],
  props: { coop: { count: 1, shade: [1, 1] }, perch: { count: 2, shade: [1, 1] }, nest: { count: 2, shade: [0, 0] }, trough: { count: 1, shade: [0, 0] }, gong: { count: 1, shade: [0, 1] }, ladder: { count: 1, shade: [0, 2] }, lamp: { count: 3, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 28 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 20,
  floor: { w: 30, h: 26, count: 5, chests: 2, groups: [['gamecock', 'gamecock'], ['silkie', 'vanecock'], ['gongpan', 'gamecock'], ['silkie', 'silkie'], ['vanecock', 'gamecock'], ['gongpan', 'silkie', 'gamecock'], ['gongpan', 'vanecock', 'vanecock']] },
  mobs: {
    gamecock: {
      name: '싸움닭', level: 38, role: 'plain', def: 5, spd: 21, row: 0, strike: 'slash', stances: { normal: 4, assault: 3 }, skills: { twospur: 0.35 }, trait: { id: 'sworn' }, bane: [{ ice: 1.3 }], drop: { meat: 0.2 },
      lore: ['한 번 붙으면 끝을 본다. 무엇 때문에 붙었는지는 늘 끝나고 잊는다.', '저를 마지막으로 때린 사람을 쫓아가 때린다. 뒷줄에 있어도 찾아간다. 튼튼한 사람이 마지막에 친다.'],
    },
    silkie: {
      name: '오골계', level: 38, role: 'plain', def: 4, spd: 12, row: 0, strike: 'bite', stances: { normal: 5, first: 1 }, skills: { darkpeck: 0.35 }, trait: { id: 'dusky' }, bane: [{ ice: 1.2 }], drop: { wine: 0.15 },
      lore: ['까만 것이 부끄러워 그늘에만 산다. 솜털이 얼마나 고운지는 저만 모른다.', '불이나 번개로 비추기 전에는 제대로 다치지 않는다. 비추면 그 턴에는 누가 쳐도 온전히 듣는다.'],
    },
    vanecock: {
      name: '바람개비 닭', level: 38, role: 'stout', def: 10, spd: 16, row: 0, gait: 'hop', strike: 'slash', stances: { normal: 1 }, skills: { vanewhirl: 0.4 }, trait: { id: 'vane' }, bane: [{ bolt: 1.4 }], drop: { talisman: 0.1 },
      lore: ['지붕 끝에서 바람을 가리켰다. 바람이 없는 날에도 어딘가는 가리켜야 했다.', '앞줄과 뒷줄을 번갈아 본다. 보고 있는 줄을 때리고, 등진 줄이 치면 더 아파한다.'],
    },
    gongpan: {
      name: '꽹과리', level: 38, role: 'heavy', def: 4, spd: 9, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { gongshout: 0.35 }, trait: { id: 'clang' }, bane: [{ ice: 1.2 }], drop: { wine: 0.15 },
      lore: ['맞으면 신이 나서 온 마당에 소문을 낸다. 비밀을 지킨 적이 한 번도 없다.', '저를 친 피해가 곁의 적 모두에게 울린다. 꽹과리를 가장 세게 치고, 맨 나중에 잡는다.'],
    },
  },
  king: 'dawncock',
  lord: {
    name: '외다리 닭', title: '백다섯 새벽을 울었다는', level: 39, hp: 7.2, atk: 2.8, def: 8, spd: 12, exp: 57, gait: 'hop', strike: 'bite', stances: { normal: 5, assault: 1 }, bane: [{ ice: 1.2 }],
    rule: { kind: 'tilt', edge: 6, shoves: 2, most: 4, hops: 2, lone: 1, braces: 4, crew: 3, leans: 0.06, falls: { back: 2, front: 3 }, down: '넘어져 버둥거린다', crush: 'topple', moves: { beakdrop: 0.3, wingbuffet: 0.2, hoarsecall: 0.15 } },
    lore: ['해를 부르는 것이 일이다. 백다섯 새벽을 내리 울다가 목이 쉬어, 이제는 팻말로 말한다.', '한 다리로 서 있다. 가까이서 친 사람은 뒤로, 멀리서 친 사람은 앞으로 민다. 맹공이면 두 칸이다. 턴이 끝날 때마다 가운데로 뛰어 돌아오므로, 한쪽으로 몰아 밀어야 넘어진다. 앞으로 엎어지면 앞줄이 깔린다. 크게 기울면 버티는데, 반대쪽에서 한 번 치면 풀린다.'],
    before: [
      say('dawncock', '크흠…… 꼬…….'),
      tell('닭이 팻말을 든다. 새벽 근무 중. 말 걸지 말 것.'),
      either(say('warrior', '저기, 도장만 좀!', 'surprise'), say('taoist', '저, 도장을 받으러 왔습니다만.')),
      tell('팻말을 뒤집는다. 밀어 보든가. 그러고는 한 다리를 접는다.'),
    ],
    after: [
      tell('넘어진 닭이 팻말을 하나씩 뒤집는다.'),
      tell('팻말: 백다섯 새벽을 울었음.'),
      tell('팻말: 해가 안 떠서 또 울었음.'),
      tell('팻말: 진짜 아침에 이랬음.'),
      tell('부리를 크게 벌린다. 아무 소리도 나지 않는다.'),
      ...always('taoist', '토끼는 닭이 울면 일어납니다. 그날은 아무도 울지 않았군요.', '저는 닭이 울어야 일어납니다. 토끼 어른도 그랬겠지요.'),
      tell('식혜를 한 그릇 건넨다. 닭이 고개를 젖히고 마신다.'),
      say('dawncock', '……끼.', 'glad'),
      tell('한 글자가 나왔다. 닭이 놀라서 도장을 두 번 찍는다.'),
    ],
  },
  skills: {
    twospur: { name: '두 발로 날아 차기', fx: 'spurkick', reach: 'any', power: 1.3 },
    darkpeck: { name: '어둠 속에서 쪼기', fx: 'claw', reach: 'any', power: 1.3 },
    vanewhirl: { name: '바람개비 돌리기', fx: 'vanespin', reach: 'front', power: 0.95 },
    gongshout: { name: '온 마당에 소문내기', fx: 'gongring', reach: 'all', power: 0.6 },
    beakdrop: { name: '부리로 내리찍기', fx: 'spurkick', reach: 'near', power: 1.5 },
    wingbuffet: { name: '날개 휘두르기', fx: 'gust', reach: 'front', power: 0.95 },
    hoarsecall: { name: '쉰 목으로 울기', fx: 'hoarsecrow', reach: 'all', power: 0.6 },
    topple: { name: '앞으로 엎어지기', fx: 'featherfall', reach: 'front', power: 0.65 },
  },
  spirit: 'daybreak',
  plea: { title: '까만 것이 달걀을 셉니다', who: '닭장지기', day: '새해 2일째', text: '밤마다 어둠 속에서 하나, 둘 합니다. 오골계 다섯만 밝은 데로 데려와 주세요.', mob: 'silkie', n: 5, reward: { coins: 1400, items: { wine: 4 } }, thanks: '달걀이 하나 늘었습니다. 세던 쪽이 더 놀랐습니다.' },
};

const ballalley: DenDef<'ballalley'> = {
  name: '짚공 골목', land: 'void', song: 'meadow', since: 1, ring: 'zodiac', after: 'dawncock', advise: 39, shape: 'cave',
  enter: [
    tell('짚공 골목. 발자국이 가득한데 모두 같은 개의 것이다.'),
    either(say('rogue', '혼자서 마중을 백 번 나온 발자국임.'), say('warrior', '혼자 마중을 몇 번을 나온 거야?', 'surprise')),
  ],
  props: { balls: { count: 2, shade: [0, 0] }, kennel: { count: 1, shade: [1, 1] }, bowl: { count: 2, shade: [0, 0] }, jars: { count: 1, shade: [1, 0] }, sled: { count: 1, shade: [0, 0] }, cart: { count: 1, shade: [1, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 34 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['yellowdog', 'yellowdog'], ['pillowling', 'rubber'], ['pancake', 'yellowdog'], ['rubber', 'yellowdog'], ['pancake', 'pancake'], ['pillowling', 'rubber', 'yellowdog'], ['pancake', 'pillowling', 'rubber']] },
  mobs: {
    yellowdog: {
      name: '누렁이', level: 39, role: 'plain', def: 5, spd: 18, row: 0, strike: 'bite', stances: { normal: 5, assault: 2 }, skills: { gatebite: 0.35 }, trait: { id: 'beg' }, bane: [{ fire: 1.2 }], drop: { meat: 0.3 },
      lore: ['골목을 지킨다고 믿는다. 먹을 것이 지나가면 골목도 같이 지나간다.', '저보다 먼저 누가 떡이나 식혜를 먹으면 그 턴에는 덤비지 않고 쳐다본다.'],
    },
    pillowling: {
      name: '베개', level: 39, role: 'stout', def: 6, spd: 7, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { huskdrop: 0.4 }, trait: { id: 'cozy' }, bane: [{ fire: 1.4 }], drop: { wine: 0.15 },
      lore: ['때린 쪽이 졸려진다. 저는 맞는 내내 잔다.', '가까이서 치면 졸음이 온다. 멀리서 치거나, 졸리면 다음 턴에 쉬거나 막지 않는다.'],
    },
    rubber: {
      name: '지우개', level: 39, role: 'swift', def: 3, spd: 23, row: 1, strike: 'bash', stances: { normal: 1 }, skills: {}, trait: { id: 'rub', skill: 'rubaway' }, bane: [{ ice: 1.3 }], drop: { talisman: 0.1 },
      lore: ['무엇이든 지워야 마음이 놓인다. 제 이름도 지워서 아무도 모른다.', '한 사람이 마지막에 쓴 기술을 지워 다음 턴에 쓰지 못하게 한다. 무엇을 지울지 머리 위에 뜬다.'],
    },
    pancake: {
      name: '부침개', level: 39, role: 'heavy', def: 3, spd: 10, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 1 }, skills: { batterslap: 0.35 }, trait: { id: 'fry' }, bane: [{ ice: 1.2 }], drop: { meat: 0.2 },
      lore: ['뒤집힐 때를 기다린다. 너무 일찍 뒤집히면 평생 흐물거린다.', '불 기술에 맞을 때마다 한쪽이 익는다. 두 쪽이 다 익으면 바로 쓰러지고, 모두 한 입씩 먹고 기운을 차린다.'],
    },
  },
  king: 'balldog',
  lord: {
    name: '공 무는 개', title: '백 번 마중 나온', level: 40, hp: 6.6, atk: 3.3, def: 8, spd: 16, exp: 58, strike: 'bite', stances: { normal: 5, assault: 1 }, bane: [{ ice: 1.1 }],
    rule: { kind: 'fetch', catches: 'ballcatch', waits: '던져 주기를 기다린다', back: '물고 돌아왔다', soft: 1.6, tires: 3, falls: 2, down: '실컷 놀고 뻗었다', bored: 2, bites: 'boredbite', hint: '심심해서 모두를 물려 한다', moves: { pawpounce: 0.4, frontsweep: 0.4 } },
    lore: ['돌아오는 이마다 마중을 나간다. 아무도 돌아오지 않는 날에도 나간다.', '기다리는 턴에 맨 먼저 멀리서 친 기술 하나를 받아 문다. 다음 턴에 물고 돌아와 첫 공격에 크게 다치고, 그 턴에는 새 공을 받지 않는다. 가벼운 기술을 먼저 던지고 큰 것을 아껴 둔다. 세 번 물어 오면 지쳐 뻗고, 기다리는 턴에 두 번 던져 주지 않으면 모두를 문다.'],
    before: [
      say('balldog', '왔다! 손님이다! 던질 거예요? 지금요? 지금?'),
      ...always('warrior', '나는 공 같은 거 안 물어 와. ……던지지 마. 던지지 말라고!', '저는 공 안 물어 와요. ……왜 다들 날 봐요?'),
      tell('무쇠주먹의 꼬리가 먼저 흔들린다.', { other: 'warrior' }),
      tell('꼬리가 멋대로 흔들린다.', { hero: 'warrior' }),
      say('balldog', '그 네모난 공도 좋아요! 던져요!'),
      either(say('mage', '그건 책력이에요! 물면 안 돼요!', 'surprise'), say('taoist', '그것은 책력입니다. 무시면 안 됩니다!', 'surprise')),
    ],
    after: [
      say('balldog', '헥헥, 재밌었어요! 도장이요? 찍을게요, 찍을게요!'),
      tell('책력에 코를 댄 개가 끝 칸에서 멈춘다.'),
      say('balldog', '고양이예요. 되게 오래된 고양이예요!', 'puzzled'),
      say('balldog', '이상해요. 늦어서 뛴 냄새가 아니에요.', 'puzzled'),
      say('balldog', '천천히 왔다가, 천천히 돌아갔어요.'),
      say('rogue', '……그랬구나.', 'sad', { other: 'rogue' }),
      own('rogue', '……늦은 게 아니었구나.', '……천천히 돌아갔구나.'),
      say('balldog', '저 고양이 좋아해요. 소문은 소문이에요!'),
    ],
  },
  skills: {
    gatebite: { name: '바짓단 물기', fx: 'bite', reach: 'near', power: 1.35 },
    huskdrop: { name: '배로 덮치기', fx: 'huskpuff', reach: 'near', power: 1.3 },
    rubaway: { name: '싹싹 지우기', fx: 'rubout', reach: 'any', power: 0.95 },
    batterslap: { name: '철썩 덮기', fx: 'sizzle', reach: 'front', power: 0.9 },
    ballcatch: { name: '받아 물기', fx: 'ballcatch', reach: 'self', power: 0 },
    pawpounce: { name: '앞발로 덮치기', fx: 'slam', reach: 'near', power: 1.5 },
    frontsweep: { name: '꼬리로 쓸기', fx: 'gust', reach: 'front', power: 0.9 },
    boredbite: { name: '모두 살살 물기', fx: 'packbite', reach: 'all', power: 1.2 },
  },
  spirit: 'loyal',
  plea: { title: '숙제가 지워졌습니다', who: '받아쓰기빵점', day: '새해 2일째', text: '숙제를 다 했는데 지우개가 지나갔습니다. 정말입니다. 지우개 다섯만 잡아 주세요.', mob: 'rubber', n: 5, reward: { coins: 1450, items: { talisman: 2 } }, thanks: '훈장님이 안 믿으십니다. 숙제한 것이 처음이라 그렇답니다.' },
};

const fortuneyard: DenDef<'fortuneyard'> = {
  name: '복점 마당', land: 'void', song: 'ratden', since: 1, ring: 'zodiac', after: 'balldog', advise: 40, shape: 'open',
  enter: [
    tell('복점 마당. 상 위에 상이 있고, 그 위에 또 상이 있다.'),
    either(say('mage', '이거 언제부터 안 치운 거예요?', 'surprise'), say('rogue', '설거지가 산임. 무너지면 큰일 남.', 'surprise')),
  ],
  props: { tables: { count: 1, shade: [1, 2] }, pots: { count: 1, shade: [1, 1] }, bowls: { count: 2, shade: [0, 1] }, cakes: { count: 1, shade: [0, 1] }, sieves: { count: 1, shade: [0, 2] }, jars: { count: 2, shade: [0, 0] }, lamp: { count: 3, shade: [0, 1], moves: { order: [0, 1], fps: 3 }, light: { up: 38 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 20,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['piggybank', 'luckybag'], ['ricesieve', 'piggybank'], ['lotjar', 'luckybag'], ['luckybag', 'luckybag'], ['lotjar', 'ricesieve'], ['piggybank', 'ricesieve', 'luckybag'], ['piggybank', 'lotjar', 'ricesieve']] },
  mobs: {
    piggybank: {
      name: '돼지 저금통', level: 40, role: 'stout', def: 12, spd: 11, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 1 }, skills: { coingulp: 0.35 }, trait: { id: 'piggy' }, bane: [{ bolt: 1.3 }],
      lore: ['들어온 돈은 내놓지 않는다. 배가 고파도 제 돈은 안 먹는다.', '때릴 때마다 돈을 삼킨다. 배가 부르면 더는 삼키지 않는다. 깨뜨리면 삼킨 것보다 더 나온다.'],
    },
    luckybag: {
      name: '복주머니', level: 40, role: 'plain', def: 3, spd: 19, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, first: 1 }, skills: { bagswing: 0.35 }, trait: { id: 'lucky', item: 'meat' }, bane: [{ fire: 1.3 }],
      lore: ['제가 무엇을 품었는지 저도 모른다. 열어 볼 용기는 아직 없다.', '턴마다 배의 그림이 돈, 떡, 꽝으로 바뀐다. 쓰러뜨린 턴의 그림대로 나온다.'],
    },
    lotjar: {
      name: '점괘통', level: 40, role: 'back', def: 4, spd: 17, row: 1, strike: 'bash', stances: { normal: 1 }, skills: { lotthrow: 0.4 }, trait: { id: 'refute' }, bane: [{ fire: 1.4 }], drop: { talisman: 0.12 },
      lore: ['나쁜 점괘는 슬쩍 도로 꽂는다. 그래서 이 통에서는 좋은 것만 나온다고 소문났다.', '저에게 걸린 나쁜 상태를 건 사람에게 도로 꽂는다. 아무것도 걸지 말고 때리기만 한다.'],
    },
    ricesieve: {
      name: '복조리', level: 40, role: 'back', def: 2, spd: 14, row: 1, strike: 'bash', stances: { normal: 5, guard: 1 }, skills: { sifthit: 0.35 }, trait: { id: 'sieve' }, bane: [{ fire: 1.4 }], drop: { wine: 0.15 },
      lore: ['남의 복을 걸러 제 편에 나누어 준다. 거른 쪽이 고맙다고 한 적은 없다.', '우리가 되찾은 체력의 얼마를 걸러 다친 적을 고친다. 이것부터 잡거나, 서 있는 동안 덜 고친다.'],
    },
  },
  king: 'lotpig',
  lord: {
    name: '점 보는 돼지', title: '나쁜 점괘는 먹어 치우는', level: 41, hp: 7.2, atk: 2.55, def: 10, spd: 10, exp: 59, strike: 'bash', stances: { normal: 5, guard: 1 }, bane: [{ fire: 1.1 }],
    rule: { kind: 'oracle', draws: 'lotdraw', bags: 3, falls: 1, down: '배가 불러 벌렁 누웠다', says: { fresh: '점괘를 뽑아 준다', aims: '흉이라던 사람을 노린다', plain: '점괘통을 고른다' }, moves: { spoonslam: 0.3, tableflip: 0.25 } },
    lore: ['오는 이마다 떡국을 먹이고 점괘를 뽑아 준다. 나쁜 점괘가 나오면 못 본 셈 치라며 제가 삼킨다.', '턴마다 한 사람은 대길, 한 사람은 흉을 뽑는다. 대길은 훨씬 아프게 때리고, 흉은 덜 아프게 때리며 저도 다친다. 흉인 사람이 쉬면 액땜이 되어 다음 점괘에 대길이 오고, 돼지가 흉을 하나 삼킨다. 쉬지 않으면 다음 턴에 돼지가 그 사람을 노린다. 셋을 삼키면 배가 불러 눕는다.'],
    before: [
      say('lotpig', '어서 오게. 떡국은 먹었는가? 안 먹었어도 먹은 얼굴이구먼.'),
      say('lotpig', '상을 받았으면 점괘도 하나 뽑아야지. 어디 보자아.'),
      say('lotpig', '흉이로구먼. ……꿀꺽. 못 본 셈 치게나.', 'gulp'),
      either(say('rogue', '방금 점괘를 먹었음.', 'surprise'), say('warrior', '방금 그거 먹은 거야?', 'surprise')),
    ],
    after: [
      say('lotpig', '아이고, 남의 흉을 너무 먹었구먼. 배가 다 부르네.'),
      tell('돼지가 책력에 도장을 찍는다. 상 끝에 오래된 빈 그릇이 하나 놓여 있다.'),
      ...always('rogue', '지운 칸에서 고양이 냄새가 난다고 함. 거기 뭐였음?', '지운 칸에 고양이 냄새가 난대요. 거기 뭐였어요?'),
      say('lotpig', '다들 내가 꼴찌라지. 아니라네. 내 뒤에 하나 더 왔구먼.'),
      say('lotpig', '그날 그릇을 여태 안 치웠구먼. 떡국 한 그릇 싹 비웠지.'),
      say('lotpig', '그리고 발도장만 꾹 찍고, 웃으면서 돌아갔다네.'),
      tell('지운 칸 밑에서 발도장이 하나 떠오른다. 꽃잎 다섯 장 같다.'),
    ],
  },
  skills: {
    coingulp: { name: '엽전 냄새 맡고 덮치기', fx: 'coinmunch', reach: 'any', power: 1.15 },
    bagswing: { name: '주머니 휘두르기', fx: 'bash', reach: 'near', power: 1.3 },
    lotthrow: { name: '막대 던지기', fx: 'sticktoss', reach: 'any', power: 1.25 },
    sifthit: { name: '자루로 치기', fx: 'ricesift', reach: 'any', power: 1.15 },
    lotdraw: { name: '점괘 뽑아 주기', fx: 'lotshake', reach: 'self', power: 0 },
    spoonslam: { name: '숟가락으로 내려치기', fx: 'slam', reach: 'near', power: 1.5 },
    tableflip: { name: '상째 엎기', fx: 'quake', reach: 'front', power: 0.95 },
  },
  spirit: 'bighand',
  plea: { title: '저금통이 뜁니다', who: '한푼두푼', day: '새해 2일째', text: '제 저금통입니다. 넣을 때는 웃더니 달라니까 뜁니다. 돼지 저금통 다섯만 깨 주세요.', mob: 'piggybank', n: 5, reward: { coins: 1500, items: { meat: 5 } }, thanks: '일곱 해를 모았는데 떡 한 접시 값이었습니다. 떡을 샀습니다.' },
};

/** 도장을 찍어 주는 차례. 앞의 네 곳 뒤에 이어진다 */
export const ZODIAC2 = { trickfair, roostyard, ballalley, fortuneyard };
