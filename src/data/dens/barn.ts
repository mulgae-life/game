import { either, say, tell } from '../story/step';
import type { DenDef } from './def';

// 쥐굴에 딸린 곁 사냥터 다섯 곳. 묵은 곳간의 마루 밑과 돌 틈, 우물과 쌀독이다

const snakepit: DenDef<'snakepit'> = {
  name: '뱀 똬리 굴', land: 'ratden', advise: 11, shape: 'cave',
  enter: [
    tell('뱀 똬리 굴. 곳간 마루 밑에 벗어 놓은 허물이 빨래처럼 널려 있다.'),
    either(say('warrior', '옷이 죄다 통짜네. 단추 채울 일은 없겠다.', 'smile'), say('taoist', '옷이 모두 통짜로군요. 단추 채울 일은 없겠습니다.', 'smile')),
  ],
  props: { nest: { count: 2 }, slough: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 1.6 } }, jar: { count: 1, shade: [0, 1] }, sacks: { count: 2, shade: [1, 1] }, beam: { count: 1, shade: [1, 2] }, coins: { count: 1 } },
  seat: { shade: [2, 4], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['snakeegg', 'keelback'], ['lizard', 'snakeegg'], ['viper', 'keelback'], ['lizard', 'viper'], ['lizard', 'keelback', 'snakeegg'], ['viper', 'snakeegg', 'keelback'], ['viper', 'viper', 'keelback']] },
  mobs: {
    viper: {
      name: '살모사', level: 11, role: 'plain', spd: 11, row: 0, gait: 'slide', strike: 'bite', stances: { normal: 4, assault: 3, counter: 1 }, windup: { skill: 'venomfang', chance: 0.45 }, bane: [{ ice: 1.4, venom: 0.5 }], drop: { meat: 0.12 },
      lore: ['두건을 눌러쓴 자객이다. 눌러쓴 김에 잔다.', '몸을 당기면 다음 턴에 큰 독니로 문다. 끊거나 수비로 받는다.'],
    },
    keelback: {
      name: '유혈목이', level: 11, role: 'back', spd: 15, row: 1, gait: 'slide', strike: 'slash', stances: { normal: 4, first: 3 }, skills: { belldance: 0.4 }, bane: [{ ice: 1.4, venom: 0.7 }], drop: { wine: 0.15 },
      lore: ['방울을 단 춤꾼이다. 쳐다보면 같이 흔들게 된다.', '뒷줄에서 춤으로 홀린다. 먼저 잡는 편이 낫다.'],
    },
    lizard: {
      name: '도마뱀', level: 11, role: 'plain', spd: 16, row: 0, strike: 'bash', stances: { normal: 4, first: 3, guard: 1 }, skills: { packswing: 0.4 }, coward: 0.3, trait: { id: 'sturdy', how: '꼬리를 끊고 버텼다' }, bane: [{ ice: 1.3 }], drop: { acorn: 0.25 },
      lore: ['빚쟁이가 오나 늘 뒤를 본다. 빚은 꼬리로 갚은 적이 있다.', '쓰러질 공격을 꼬리를 끊고 한 번 버틴다. 버틴 뒤에는 달아나려 한다.'],
    },
    snakeegg: {
      name: '뱀알', level: 11, role: 'larva', spd: 1, evade: 0, row: 1, gait: 'hop', stances: { normal: 1 }, still: true, trait: { id: 'hatch', into: 'viper', turns: 3 }, bane: [{ fire: 1.3 }],
      lore: ['귀를 대면 안에서 혀를 차는 소리가 난다.', '몇 턴 두면 살모사가 나온다. 그 전에 깨뜨린다.'],
    },
    slough: {
      name: '허물', level: 12, role: 'larva', spd: 6, row: 0, gait: 'slide', strike: 'slash', stances: { normal: 1 }, trait: { id: 'decoy' }, bane: [{ fire: 1.5 }],
      lore: ['업구렁이가 방금 벗은 옷이다. 아직 따뜻하다.', '하나만 노리는 공격을 대신 맞는다. 불에 잘 탄다.'],
    },
  },
  king: 'housesnake',
  lord: {
    name: '업구렁이', title: '곳간의 복을 지키는', level: 12, hp: 6.5, atk: 2, def: 6, spd: 8, exp: 20, strike: 'bite', gait: 'slide', stances: { normal: 5, assault: 2, guard: 2 }, bane: [{ ice: 1.2, venom: 0.7 }],
    rule: { kind: 'molt', every: 4, shed: 'shed', hint: '허물을 벗으려 한다', husk: 'slough', tender: 2, moves: { housebite: 0.4, bellysweep: 0.25 } },
    lore: ['집이 잘되면 제 덕이고, 안되면 쥐 탓이라고 한다.', '허물을 벗으면 걸린 것이 모두 씻기지만 속살이 여리다. 앞을 막는 허물부터 치우고 몰아친다.'],
    before: [
      say('housesnake', '어서 와요. 신은 벗고요. 마루 밑도 마루니까.'),
      either(say('warrior', '곳간지기가 뱀이었어?', 'surprise'), say('taoist', '곳간지기께서 뱀이셨습니까?', 'surprise')),
      say('housesnake', '업이라고 해요. 내가 나가면 집이 망한대요. 그래서 여태 외출을 못 했지요.'),
      say('housesnake', '기왕 왔으니 허물없이 겨뤄 봐요. 나는 곧 생기겠지만.'),
    ],
    after: [
      say('housesnake', '어머, 보지 마요. 아직 덜 말랐어요.', 'shy'),
      either(say('warrior', '안 봤어! ……배만 봤어.', 'laugh'), say('taoist', '눈을 감고 있습니다. 거의요.', 'smile')),
      say('housesnake', '이건 방금 벗은 거예요. 깨끗해요. 한 번 입었으니까.', 'shy'),
      say('housesnake', '쥐도 없는데 오늘은 외출이나 해 볼까 봐요.'),
    ],
  },
  skills: {
    venomfang: { name: '큰 독니', fx: 'bite', reach: 'near', power: 2, brace: true, gives: { status: 'poison', turns: 3, chance: 1 } },
    belldance: { name: '방울 춤', fx: 'curse', reach: 'any', power: 0, gives: { status: 'charm', turns: 1, chance: 0.6 } },
    packswing: { name: '봇짐 휘두르기', fx: 'bash', reach: 'near', power: 1.3 },
    housebite: { name: '길게 뻗어 물기', fx: 'bite', reach: 'near', power: 1.5 },
    bellysweep: { name: '배로 쓸어 가기', fx: 'slam', reach: 'front', power: 1.1 },
    shed: { name: '허물 벗기', fx: 'poof', reach: 'self', power: 0 },
  },
  charm: 'moltskin',
  gift: { name: '업구렁이 허물', molts: true, desc: '전투마다 한 번, 처음 걸리는 나쁜 상태를 벗어 버린다' },
  plea: { title: '마루 밑에서 방울 소리가 나요', who: '이사온지사흘', day: '2003.5.3', text: '새벽마다 딸랑거립니다. 유혈목이 다섯 마리만 공연을 쉬게 해 주세요.', mob: 'keelback', n: 5, reward: { coins: 320, items: { wine: 2 } }, thanks: '조용해졌습니다. 박수를 한 번도 안 쳐 준 게 마음에 걸립니다.' },
};

const centden: DenDef<'centden'> = {
  name: '지네 굴', land: 'ratden', advise: 12, shape: 'cave',
  enter: [
    tell('지네 굴. 돌 틈마다 신발 가게가 있다. 손님은 하나같이 발이 많다.'),
    either(say('warrior', '여기는 단골 하나만 있어도 먹고살겠다.', 'laugh'), say('taoist', '단골 한 분만 모셔도 먹고살겠습니다.', 'smile')),
  ],
  props: { shoerack: { count: 2, shade: [1, 1] }, shoepile: { count: 2 }, log: { count: 1, shade: [1, 1] }, leaves: { count: 2 }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1, 2], fps: 6 }, light: { up: 13 } }, signpost: { count: 1, shade: [0, 1] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['centling', 'centling'], ['millipede', 'centling'], ['scorpion', 'centling'], ['pillbug', 'centling'], ['millipede', 'millipede', 'centling'], ['pillbug', 'scorpion'], ['pillbug', 'millipede', 'scorpion']] },
  mobs: {
    centling: {
      name: '새끼지네', level: 12, role: 'swift', spd: 16, row: 0, strike: 'bash', stances: { normal: 4, first: 3, assault: 2 }, trait: { id: 'flurry' }, bane: [{ fire: 1.3 }], drop: { meat: 0.1 },
      lore: ['짚신을 다 신을 때쯤이면 해가 진다.', '한꺼번에 여러 번 찬다. 반격 자세로 받으면 찰 때마다 되받아친다.'],
    },
    millipede: {
      name: '노래기', level: 12, role: 'plain', spd: 6, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { stinkbomb: 0.45 }, trait: { id: 'burst' }, bane: [{ ice: 1.3, venom: 0.7 }], drop: { wine: 0.12 },
      lore: ['제 냄새에 제가 놀라 코를 막고 산다.', '가까이서 쓰러뜨리면 향주머니가 터진다. 멀리서 끝낸다.'],
    },
    pillbug: {
      name: '공벌레', level: 12, role: 'heavy', def: 10, spd: 7, row: 0, strike: 'bash', stances: { guard: 4, normal: 3 }, windup: { skill: 'rollram', chance: 0.4 }, trait: { id: 'shell', hits: 3 }, bane: [{ ice: 1.3 }], drop: { meat: 0.15 },
      lore: ['갑옷을 입은 작은 장수다. 무서우면 공이 된다.', '몸을 말면 다음 턴에 굴러 들이받는다. 딱지는 여러 번 쳐서 깬다.'],
    },
    scorpion: {
      name: '전갈', level: 13, role: 'back', spd: 12, row: 1, strike: 'slash', stances: { normal: 4, first: 2, guard: 1 }, skills: { acupuncture: 0.5, needletail: 0.45 }, bane: [{ ice: 1.3, venom: 0.5 }], drop: { wine: 0.15 },
      lore: ['침 한 대면 다 낫는다고 한다. 어디가 아픈지는 묻지 않는다.', '뒷줄에서 독침을 쏘고 무리를 고친다. 먼저 잡는 편이 낫다.'],
    },
  },
  king: 'centking',
  lord: {
    name: '천 년 지네', title: '짚신 마흔 켤레로 천 년을 걸어온', level: 13, hp: 6.5, atk: 1.45, def: 8, spd: 13, exp: 22, strike: 'bite', gait: 'slide', stances: { normal: 5, first: 2, assault: 2 }, bane: [{ fire: 1.2 }],
    rule: { kind: 'segments', at: [0.66, 0.33], more: [[0.5, 0.5], [0.5], []], moves: { venomjaw: 0.35, stampede: 0.25 } },
    lore: ['발마다 사연이 있다. 다 들으려면 천 년이 걸린다.', '마디가 남은 만큼 이어 때린다. 느려지게 하면 한 번만 때리고, 마디가 떨어질 때마다 비틀거린다.'],
    before: [
      say('centking', '어서 오쇼! 짚신 보러 오셨지? 두 짝이면 되나? 에이, 적네.'),
      either(say('warrior', '발이 두 갠데 어쩌라고.', 'surprise'), say('taoist', '발이 둘뿐이라 송구합니다.', 'sad')),
      say('centking', '나는 끈 매는 데만 한나절이야. 풀면 해가 져. 그렇게 천 년을 걸었지.'),
      say('centking', '손님, 신어 보고 가쇼. 먼저 한번 밟아 드릴게. 이건 공짜!'),
    ],
    after: [
      say('centking', '아이고, 발이야. 어느 발이 아픈지도 모르겠네.', 'tired'),
      either(say('warrior', '앞에서부터 하나씩 눌러 봐.', 'laugh'), say('taoist', '앞에서부터 하나씩 눌러 보시지요.', 'smile')),
      say('centking', '에라, 다 벗을란다. 마흔 켤레 다 가져가쇼.', 'tired'),
      say('centking', '……어? 맨발이 이렇게 시원한 거였나. 천 년 만에 알았네.'),
    ],
  },
  skills: {
    stinkbomb: { name: '향주머니 던지기', fx: 'venom', reach: 'any', power: 0.9, gives: { status: 'curse', turns: 2, chance: 0.5 } },
    rollram: { name: '굴러 들이받기', fx: 'slam', reach: 'near', power: 2, brace: true },
    needletail: { name: '꼬리로 침놓기', fx: 'vital', reach: 'any', power: 1.05, gives: { status: 'poison', turns: 2, chance: 0.6 } },
    acupuncture: { name: '침 한 대', fx: 'heal', reach: 'mates', power: 0, heal: 0.12 },
    venomjaw: { name: '독턱으로 물기', fx: 'bite', reach: 'near', power: 1.2, gives: { status: 'poison', turns: 2, chance: 0.5 } },
    stampede: { name: '천 발 구르기', fx: 'broomdust', reach: 'all', power: 0.6 },
  },
  charm: 'strawshoes',
  gift: { name: '짚신 마흔 켤레', extra: 0.3, desc: '기본 공격을 {extra%} 확률로 한 번 더 한다' },
  plea: { title: '주문한 짚신이 안 와요', who: '왼발만시림', day: '2004.11.2', text: '새끼지네가 배달을 하는데 신을 신느라 못 나온대요. 여섯 마리만 재촉해 주세요.', mob: 'centling', n: 6, reward: { coins: 340, items: { meat: 3 } }, thanks: '왔습니다! 왼짝만 마흔 개 왔습니다.' },
};

const mushroom: DenDef<'mushroom'> = {
  name: '버섯 굴', land: 'ratden', advise: 12, shape: 'cave',
  enter: [
    tell('버섯 굴. 숨을 들이쉴 때마다 어디선가 누가 재채기를 한다.'),
    either(say('warrior', '나 방금 버섯전골 생각했어. 미안.', 'sad'), say('taoist', '전골 생각이 났습니다. 이분들께는 비밀입니다.', 'smile')),
  ],
  props: { glow: { count: 3, shade: [0, 1], moves: { order: [0, 1, 2, 1], fps: 2.4 }, light: { up: 30 } }, cap: { count: 1, shade: [1, 1] }, cluster: { count: 2 }, bracket: { count: 1, shade: [0, 1] }, medicine: { count: 1, shade: [0, 1], light: { up: 9 } }, spore: { count: 2, moves: { order: [0, 1], fps: 1.5 } } },
  seat: { shade: [2, 4], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['mold', 'puffball'], ['toadstool', 'puffball'], ['mold', 'hericium'], ['puffball', 'puffball'], ['toadstool', 'mold', 'puffball'], ['puffball', 'mold', 'hericium'], ['toadstool', 'toadstool', 'mold']] },
  mobs: {
    puffball: {
      name: '말불버섯', level: 12, role: 'stout', spd: 5, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 4, assault: 3, guard: 1 }, skills: { bellybump: 0.4 }, trait: { id: 'burst' }, bane: [{ fire: 1.4, venom: 0.7 }], drop: { meat: 0.1 },
      lore: ['참을성이 없다. 참을 인 자를 쓰다가 터진 적이 있다.', '가까이서 쓰러뜨리면 터진다. 뒷줄까지 닿는 기술로 끝낸다.'],
    },
    toadstool: {
      name: '광대버섯', level: 12, role: 'back', spd: 14, row: 1, strike: 'slash', stances: { normal: 3, assault: 3, first: 2, counter: 2 }, skills: { sporefan: 0.45 }, faceless: true, bane: [{ fire: 1.4, venom: 0.5 }], drop: { wine: 0.15 },
      lore: ['벗기면 탈이 나오고, 먹으면 탈이 난다.', '탈을 써서 자세와 하려는 일이 보이지 않는다. 뒷줄에서 독 포자를 뿌린다.'],
    },
    mold: {
      name: '곰팡이', level: 12, role: 'plain', spd: 6, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { fuzz: 0.4 }, trait: { id: 'split' }, bane: [{ fire: 1.5 }],
      lore: ['장마 때 가장 부지런하다. 나머지는 잔다.', '쓰러지면 반쪽 둘로 갈라진다. 불로 태우면 갈라지지 않는다.'],
    },
    hericium: {
      name: '노루궁뎅이버섯', level: 13, role: 'back', spd: 8, row: 1, strike: 'water', stances: { normal: 4, guard: 3 }, skills: { decoction: 0.6, hotpour: 0.45 }, bane: [{ fire: 1.3 }], drop: { wine: 0.15 },
      lore: ['이름 이야기를 꺼내면 약을 일부러 쓰게 달인다.', '뒷줄에서 약을 달여 무리를 고친다. 먼저 잡는 편이 낫다.'],
    },
  },
  king: 'reishi',
  lord: {
    name: '영지 영감', title: '그늘에서 오백 년을 앉아 있는', level: 13, hp: 5, atk: 1.4, def: 8, spd: 7, exp: 22, feeds: 0.02, strike: 'bash', stances: { normal: 5, guard: 2, assault: 2 }, bane: [{ fire: 1.25, venom: 0.5 }],
    rule: { kind: 'regrow', every: 4, sow: 'sowspore', hint: '포자를 심으려 한다', escort: ['puffball', 'mold'], calls: 2, frail: 0.6, spent: '더는 포자를 심지 못한다', moves: { staffblow: 0.4, sporerain: 0.25 } },
    lore: ['일어나려고 마음먹은 지 오백 년째다.', '곁에 선 버섯만큼 턴마다 아물고, 쓰러진 버섯을 다시 돋게 한다. 불에 태운 버섯은 돋지 않는다.'],
    before: [
      say('reishi', '쉿. 숨을 살살 쉬게. 오백 년 앉아 있던 자리라네.'),
      either(say('warrior', '오백 년? 엉덩이 안 배겨?', 'surprise'), say('taoist', '오백 년이면 다리가 많이 저리시겠습니다.', 'surprise')),
      say('reishi', '저리다 못해 뿌리가 났지. 일어난다, 일어난다 한 것이 이리되었네.'),
      say('reishi', '자네들이 이기면 나를 좀 일으켜 주게. 지면 거름이 되고.'),
    ],
    after: [
      say('reishi', '에, 에…… 에취!', 'cough'),
      tell('포자가 온 굴에 하얗게 피어오른다. 걷히고 보니 영감이 두 발로 서 있다.'),
      say('reishi', '어허, 섰네그려. 오백 년을 앉아서 못 한 일을 재채기가 해.'),
      either(say('warrior', '이제 걷기만 하면 되겠네!', 'laugh'), say('taoist', '첫걸음은 제가 잡아 드리겠습니다.', 'smile')),
      say('reishi', '이 주머니를 가져가게. 코에 가까이 대지는 말고.'),
    ],
  },
  skills: {
    bellybump: { name: '배로 들이받기', fx: 'bash', reach: 'near', power: 1.25 },
    sporefan: { name: '포자 뿌리기', fx: 'venom', reach: 'all', power: 0.35, gives: { status: 'poison', turns: 2, chance: 0.5 } },
    fuzz: { name: '솜털 날리기', fx: 'gust', reach: 'any', power: 0.85 },
    hotpour: { name: '뜨거운 약 끼얹기', fx: 'splash', reach: 'any', power: 0.95, gives: { status: 'burn', turns: 2, chance: 0.6 } },
    decoction: { name: '약 달이기', fx: 'heal', reach: 'mates', power: 0, heal: 0.16 },
    staffblow: { name: '지팡이로 내리치기', fx: 'slam', reach: 'near', power: 1.5 },
    sporerain: { name: '포자비', fx: 'venom', reach: 'all', power: 0.5, gives: { status: 'poison', turns: 2, chance: 0.5 } },
    sowspore: { name: '포자 심기', fx: 'gather', reach: 'self', power: 0 },
  },
  charm: 'sporebag',
  gift: { name: '포자 주머니', spores: { turns: 2, blow: { spell: 1.2 } }, desc: '적을 쓰러뜨리면 남은 적이 모두 {ticks}턴 동안 중독된다' },
  plea: { title: '벽지에 꽃이 피었습니다', who: '반지하오년', day: '2004.8.2', text: '꽃이 아니라 곰팡이래요. 장마가 또 오기 전에 여섯 마리만 지워 주세요.', mob: 'mold', n: 6, reward: { coins: 340, items: { talisman: 1 } }, thanks: '벽이 하얘졌습니다. 조금 심심해져서 진짜 꽃을 그렸습니다.' },
};

const oldwell: DenDef<'oldwell'> = {
  name: '옛 우물 밑', land: 'ratden', advise: 13, shape: 'isle',
  enter: [
    tell('옛 우물 밑. 고개를 들면 하늘이 엽전만 하다.'),
    either(say('warrior', '야호! ……야호가 세 번 돌아왔어.', 'laugh'), say('taoist', '엽전만 해도 하늘은 하늘입니다. 별도 하나 있군요.', 'smile')),
  ],
  props: { bucket: { count: 1 }, rope: { count: 1, shade: [0, 2] }, lantern: { count: 2, shade: [0, 1], moves: { order: [0, 1, 2], fps: 6 }, light: { up: 21 } }, moss: { count: 2 }, wish: { count: 1 }, drip: { wet: 0.05, moves: { order: [0, 1, 2], fps: 4.5, rest: 1400 } } },
  seat: { shade: [2, 4], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['newt', 'waterbug'], ['crayfish', 'waterbug'], ['newt', 'crayfish'], ['cavefish', 'waterbug'], ['crayfish', 'crayfish', 'waterbug'], ['newt', 'newt', 'waterbug'], ['cavefish', 'crayfish', 'newt']] },
  mobs: {
    newt: {
      name: '도롱뇽', level: 13, role: 'stout', spd: 7, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 3 }, skills: { pebbleroll: 0.4 }, trait: { id: 'regen' }, bane: [{ bolt: 1.4 }], drop: { meat: 0.12 },
      lore: ['조약돌을 베고 잔다. 베갯잇은 이끼다.', '턴마다 저절로 아문다. 불에 맞거나 타고 있으면 멎는다.'],
    },
    crayfish: {
      name: '가재', level: 13, role: 'plain', def: 12, spd: 8, row: 0, strike: 'claw', stances: { counter: 5, guard: 2, normal: 2 }, skills: { backthrust: 0.3 }, bane: [{ bolt: 1.4 }], drop: { meat: 0.2 },
      lore: ['뒤로만 걷는다. 본인은 그쪽이 앞이라고 한다.', '반격 자세를 자주 잡는다. 그럴 때는 기술로 친다.'],
    },
    waterbug: {
      name: '장구애비', level: 13, role: 'swift', spd: 17, row: 1, strike: 'claw', stances: { normal: 4, first: 3 }, skills: { sicklehook: 0.5, drumroll: 0.35 }, bane: [{ bolt: 1.4 }], drop: { wine: 0.12 },
      lore: ['이름 때문에 장구를 샀다. 아직 다 못 갚았다.', '뒷줄에 선 사람을 앞줄로 끌어내고, 장단을 쳐서 무리의 힘을 북돋운다.'],
    },
    cavefish: {
      name: '동굴물고기', level: 13, role: 'heavy', spd: 10, row: 0, gait: 'slide', strike: 'bite', stances: { normal: 4, assault: 3 }, trait: { id: 'blind' }, bane: [{ bolt: 1.4 }], drop: { meat: 0.25 },
      lore: ['눈을 뜬 적이 없어서 감은 적도 없다.', '보지 못해 제 편까지 아무나 문다. 숨은 사람도 찾아낸다.'],
    },
  },
  king: 'wellfrog',
  lord: {
    name: '우물 안 개구리', title: '하늘이 동그란 줄 아는', level: 14, hp: 5.5, atk: 1.35, def: 6, spd: 12, exp: 24, strike: 'bash', gait: 'hop', stances: { normal: 5, assault: 2, first: 2 }, bane: [{ bolt: 1.2 }],
    rule: {
      kind: 'dark', every: 4, lid: 'welllid', hint: '뚜껑을 당긴다', turns: 2, moves: { bucketsmash: 0.4, royalcroak: 0.25 }, night: { nightleap: 0.6 },
      covers: '우물 뚜껑이 덮였다. 캄캄해서 아무것도 보이지 않는다!', clears: '뚜껑이 열리고 하늘이 돌아왔다',
    },
    lore: ['하늘의 크기를 재어 적어 두었다. 두레박 지름이었다.', '뚜껑을 덮으면 하려는 일이 보이지 않는다. 불에 맞으면 눈이 부셔 비틀거린다.'],
    before: [
      say('wellfrog', '무엄하다! 하늘에서 떨어졌으면 절부터 하여라.'),
      either(say('warrior', '우리 줄 타고 내려왔는데.'), say('taoist', '줄을 타고 내려왔습니다만.')),
      say('wellfrog', '하늘은 저만하고 땅은 이만하다. 그 사이는 모두 짐의 것이니라.'),
      either(say('warrior', '하늘 저거보다 훨씬 커.', 'surprise'), say('taoist', '하늘은 저것보다 조금 더 큽니다.')),
      say('wellfrog', '……더 크다고? 여봐라, 저자의 입에 뚜껑을 덮어라!'),
    ],
    after: [
      say('wellfrog', '그래서…… 하늘이 얼마나 크단 말이냐.', 'awe'),
      either(say('warrior', '타. 끌어올려 줄게. 직접 봐.', 'smile'), say('taoist', '타시지요. 줄은 저희가 당기겠습니다.', 'smile')),
      tell('두레박에 실린 임금이 우물 밖으로 얼굴을 내민다. 한참 말이 없다.'),
      say('wellfrog', '……백성이 모자라겠구나.', 'awe'),
      say('wellfrog', '두레박은 하사하마. 짐은 걸어서 둘러보고 오겠다.'),
    ],
  },
  skills: {
    pebbleroll: { name: '조약돌 굴리기', fx: 'bash', reach: 'any', power: 1 },
    backthrust: { name: '물러났다 찌르기', fx: 'slash', reach: 'near', power: 1.4 },
    sicklehook: { name: '낫다리로 낚기', fx: 'claw', reach: 'any', power: 0.95, pulls: 2 },
    drumroll: { name: '장구 장단', fx: 'mpup', reach: 'mates', power: 0, gives: { status: 'might', turns: 1, chance: 1 } },
    bucketsmash: { name: '두레박으로 내려치기', fx: 'slam', reach: 'near', power: 1.5 },
    royalcroak: { name: '어명', fx: 'roar', reach: 'all', power: 0.6, gives: { status: 'fear', turns: 1, chance: 0.35 } },
    welllid: { name: '우물 뚜껑 덮기', fx: 'ripple', reach: 'self', power: 0 },
    nightleap: { name: '어둠 속에서 덮치기', fx: 'slam', reach: 'any', power: 1.6 },
  },
  charm: 'wellpail',
  gift: { name: '두레박', draws: 0.08, desc: '수비 자세로 턴을 넘기면 마력 {draws%}를 길어 올린다' },
  plea: { title: '소원을 물러 주세요', who: '동전던진사람', day: '2002.8.15', text: '우물에 빌었더니 정말 키가 컸습니다. 너무 컸습니다. 도롱뇽 다섯 마리만 달래 주세요.', mob: 'newt', n: 5, reward: { coins: 360, items: { meat: 4 } }, thanks: '이제 문틀에 머리를 안 부딪칩니다. 대신 선반에 손이 안 닿습니다.' },
};

const granary: DenDef<'granary'> = {
  name: '벌레 먹은 쌀독', land: 'ratden', advise: 13, shape: 'cave',
  enter: [
    tell('벌레 먹은 쌀독. 쌀 반, 벌레 반이다. 벌레 쪽이 조금 더 많다.'),
    either(say('warrior', '밥도 있고 반찬도 있네.', 'laugh'), say('taoist', '밥과 반찬이 한 독에 들었군요. 저는 물만 마시겠습니다.', 'smile')),
  ],
  props: { brokenjar: { count: 2, shade: [0, 1] }, ricehill: { count: 2 }, measure: { count: 1 }, chest: { count: 1, shade: [1, 1] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1, 2], fps: 6 }, light: { up: 22 } }, books: { count: 1 } },
  seat: { shade: [2, 4], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['weevil', 'weevil', 'weevil'], ['silverfish', 'weevil'], ['roach', 'weevil'], ['cricket', 'weevil', 'weevil'], ['roach', 'cricket'], ['roach', 'silverfish', 'weevil'], ['roach', 'roach', 'cricket']] },
  mobs: {
    weevil: {
      name: '쌀바구미', level: 13, role: 'throng', spd: 14, row: 0, strike: 'slash', stances: { normal: 5, first: 3 }, skills: { riceprick: 0.35 }, trait: { id: 'swarm' }, bane: [{ fire: 1.3 }], drop: { meat: 0.08 },
      lore: ['됫박을 모자로 썼다. 벗으면 꼭 한 되다.', '떼로 몰려 찌른다. 한꺼번에 때려 수를 줄인다.'],
    },
    roach: {
      name: '바퀴벌레', level: 13, role: 'plain', spd: 18, row: 0, strike: 'bash', stances: { first: 4, normal: 4, assault: 1 }, skills: { shellslam: 0.4 }, trait: { id: 'sturdy', how: '뒤집혔다가 도로 일어나 옷을 턴다' }, bane: [{ ice: 1.3 }], drop: { meat: 0.12 },
      lore: ['밟히는 데는 이골이 났다. 옷에 먼지 앉는 것만 못 참는다.', '쓰러질 공격을 한 번 버티고 일어난다. 이어서 한 번 더 친다.'],
    },
    cricket: {
      name: '귀뚜라미', level: 13, role: 'back', spd: 13, row: 1, gait: 'hop', strike: 'slash', stances: { normal: 5, guard: 2 }, skills: { lullaby: 0.35, bowscrape: 0.45 }, bane: [{ fire: 1.3 }], drop: { wine: 0.2 },
      lore: ['등잔 밑이 어두워 악보를 못 본다. 그래서 늘 같은 곡이다.', '뒷줄에서 자장가를 켜 모두를 느려지게 한다. 먼저 잡는 편이 낫다.'],
    },
    silverfish: {
      name: '좀벌레', level: 13, role: 'swift', spd: 16, evade: 0.08, row: 1, gait: 'slide', strike: 'bite', stances: { normal: 4, first: 3 }, skills: { nibble: 0.55 }, bane: [{ fire: 1.4 }], drop: { wine: 0.12 },
      lore: ['책을 좋아한다. 어느 쪽이 맛있는지도 안다.', '갉히면 한동안 더 아프게 맞는다. 몸이 여리니 빨리 잡는다.'],
    },
    roachling: {
      name: '새끼바퀴', level: 11, role: 'throng', spd: 17, row: 0, strike: 'bash', stances: { normal: 4, first: 4 }, trait: { id: 'swarm' }, bane: [{ ice: 1.3 }],
      lore: ['대왕의 품에서 튀어나온다. 몇째인지는 대왕도 모른다.', '모이면 아프다. 대왕이 뒤집혀 있는 동안에는 튀어나오지 않는다.'],
    },
  },
  king: 'roachking',
  lord: {
    name: '바퀴 대왕', title: '밟아도 밟아도 일어나는', level: 14, hp: 5.5, atk: 1.5, def: 8, spd: 11, exp: 24, strike: 'bash', stances: { normal: 5, assault: 2, guard: 2 }, bane: [{ ice: 1.2 }],
    rule: { kind: 'crowd', pup: 'roachling', pups: 4, flip: 0.12, moves: { cloakslam: 0.35, bellydrum: 0.2 } },
    lore: ['세상이 끝나도 저는 남는다고 큰소리친다. 아직 확인된 바는 없다.', '맞을 때마다 품에서 새끼가 튀어나온다. 한 사람이 한 번에 크게 때리면 뒤집혀 비틀거린다.'],
    before: [
      say('roachking', '하하하! 이 몸은 천 번 밟히고 천한 번 일어났다!'),
      either(say('warrior', '한 번은 왜 그냥 일어났는데?', 'surprise'), say('taoist', '한 번은 어찌하여 더 일어나셨습니까?', 'surprise')),
      say('roachking', '……아침이라서 일어났다!'),
      say('roachking', '이 몸이 하나 보이면 백이 있는 줄 알아라! 얘들아, 손님 받아라!'),
    ],
    after: [
      say('roachking', '하하하! 이 몸은 쓰러진 것이 아니다! 누운 것이다!', 'flip'),
      either(say('warrior', '일으켜 줄까?', 'smile'), say('taoist', '일으켜 드릴까요?', 'smile')),
      say('roachking', '……부탁한다. 더듬이를 잡아라. 살살! 아니, 떼지는 말고!', 'flip'),
      tell('손에 더듬이 한 쌍이 남았다. 대왕의 머리에는 벌써 새것이 돋았다.'),
      say('roachking', '봤느냐! 이것까지 세면 천두 번째다!'),
    ],
  },
  skills: {
    riceprick: { name: '긴 코로 찌르기', fx: 'nick', reach: 'near', power: 1.2 },
    shellslam: { name: '등딱지로 부딪치기', fx: 'bash', reach: 'near', power: 1.3 },
    bowscrape: { name: '활 긁기', fx: 'melody', reach: 'any', power: 1 },
    lullaby: { name: '자장가', fx: 'melody', reach: 'all', power: 0, gives: { status: 'frost', turns: 1, chance: 0.6 } },
    nibble: { name: '갉아 먹기', fx: 'bite', reach: 'any', power: 0.75, gives: { status: 'curse', turns: 2, chance: 0.8 } },
    cloakslam: { name: '거적 망토로 덮치기', fx: 'slam', reach: 'front', power: 1.1 },
    bellydrum: { name: '배 두드리기', fx: 'mpup', reach: 'mates', power: 0, gives: { status: 'might', turns: 1, chance: 1 } },
  },
  charm: 'roachhorn',
  gift: { name: '바퀴 더듬이', grudge: { by: 0.04, most: 5 }, desc: '맞을 때마다 주는 피해가 {grudge.by%} 늘어난다. {grudge.most}번까지 쌓인다.' },
  plea: { title: '쌀이 걸어 다닙니다', who: '자취이년차', day: '2005.10.4', text: '쌀통을 열었더니 쌀이 줄을 서서 나갑니다. 쌀바구미 열 마리만 내보내 주세요.', mob: 'weevil', n: 10, reward: { coins: 360, items: { meat: 2, wine: 1 } }, thanks: '쌀이 이제 가만히 있습니다. 밥은 제가 해야 하더군요.' },
};

export const BARN = { snakepit, centden, mushroom, oldwell, granary };
