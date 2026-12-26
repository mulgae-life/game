import { fill } from '../fill';
import { either, say, tell } from '../story/step';
import { TRAITS } from '../traits';
import type { DenDef } from './def';

// 성 밖 풀밭에 딸린 곁 사냥터 여섯 곳

const beehill: DenDef<'beehill'> = {
  name: '벌집 언덕', land: 'meadow', advise: 7, shape: 'open',
  enter: [
    tell('벌집 언덕. 꽃이 먼저 보이고, 소리는 그다음에 들린다.'),
    either(say('warrior', '여기 꿀이 그렇게 달대. 먹어 본 사람이 하나도 없어서 그렇지.', 'smile'), say('taoist', '이곳 꿀이 그렇게 달답니다. 먹어 봤다는 사람은 없습니다만.', 'smile')),
  ],
  props: { hive: { count: 2, shade: [0, 1] }, combtree: { count: 2, shade: [1, 3] }, bloom0: { count: 2, shade: [0, 1] }, bloom1: { count: 2, shade: [0, 1] }, honeypot: { count: 1 }, waxrock: { count: 2, shade: [1, 1] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 26,
  floor: { w: 26, h: 24, count: 5, chests: 2, groups: [['bee', 'bee'], ['wasp', 'bee'], ['grub', 'bee', 'bee'], ['bumble', 'bee', 'bee'], ['wasp', 'wasp'], ['bumble', 'wasp', 'grub'], ['bee', 'bee', 'bee', 'bee']] },
  mobs: {
    bee: {
      name: '일벌', level: 7, role: 'throng', spd: 18, evade: 0.08, row: 0, gait: 'fly', strike: 'slash', stances: { normal: 5, first: 4, assault: 1 }, skills: { beesting: 0.35 }, trait: { id: 'swarm' }, bane: [{ fire: 1.3 }],
      lore: ['퇴근이라는 말을 들어 본 적이 없다.', '모이면 모일수록 아프게 쏜다. 빨리 줄여야 한다.'],
    },
    bumble: {
      name: '호박벌', level: 7, role: 'stout', def: 8, spd: 8, row: 0, gait: 'fly', strike: 'bash', stances: { guard: 5, normal: 3 }, skills: { lidbash: 0.4 }, trait: { id: 'guard' }, bane: [{ fire: 1.3 }], drop: { meat: 0.15 },
      lore: ['날 수 없는 몸이라는 말을 들었지만 바빠서 못 믿었다.', '솥뚜껑으로 뒷줄을 가린다. 먼저 잡아야 한다.'],
    },
    wasp: {
      name: '말벌', level: 7, role: 'plain', spd: 16, evade: 0.05, row: 1, gait: 'fly', strike: 'slash', stances: { assault: 5, first: 2, normal: 2 }, skills: { waspdive: 0.4 }, trait: { id: 'enrage' }, bane: [{ fire: 1.3 }],
      lore: ['성이 나면 제 집도 남의 집도 안 가린다.', '절반쯤 다치면 성을 낸다. 단숨에 쓰러뜨리는 편이 낫다.'],
    },
    grub: {
      name: '벌애벌레', level: 7, role: 'larva', spd: 3, row: 1, gait: 'slide', strike: 'bash', stances: { normal: 1 }, trait: { id: 'hatch', into: 'bee', turns: 3 }, bane: [{ fire: 1.3 }], drop: { wine: 0.12 },
      lore: ['오 분만 더 잔다고 한 지 사흘째다.', '몇 턴 두면 일벌로 깨어난다. 그 전에 쓰러뜨린다.'],
    },
  },
  king: 'beequeen',
  lord: {
    name: '여왕벌', title: '육각형이 아니면 못 견디는', level: 8, hp: 7, atk: 0.8, spd: 14, exp: 17, cover: 0.3, strike: 'bash', stances: { normal: 5, first: 3, guard: 2 },
    rule: { kind: 'brood', every: 4, most: 3, calls: 3, call: 'callbee', hint: '새끼를 부르려 한다', spent: '더는 새끼를 부르지 못한다', young: ['bee', 'grub'], escort: ['bee', 'bee'], moves: { royalsting: 0.4, fanwind: 0.3 } },
    lore: ['부채 하나로 언덕을 다스린다. 꿀은 재어 보고 준다.', '새끼를 세 번까지 부르고, 새끼가 서 있는 동안 덜 다친다. 새끼부터 치운다.'],
    before: [
      say('beequeen', '발 모으시고. 줄 맞추시고.'),
      either(say('warrior', '……우리한테 하는 말이야?', 'surprise'), say('taoist', '……저희 말씀입니까?', 'surprise')),
      say('beequeen', '여섯 분이면 딱 맞는데. 모자라게 오셨네요.'),
      say('beequeen', '제 언덕에는 삐져나온 게 없어요. 반듯하게 해 드릴게요.'),
    ],
    after: [
      say('beequeen', '……오늘은 제가 비뚤어졌네요.', 'askew'),
      say('beequeen', '꿀은 재어 놓은 만큼만 드려요. 한 단지요. 흘리면 한 모금 모자라요.', 'askew'),
      either(say('warrior', '안 흘릴게! ……벌써 흘렸다.', 'laugh'), say('taoist', '감사히 먹겠습니다. 뚜껑까지 육각형이군요.', 'smile')),
    ],
  },
  skills: {
    beesting: { name: '벌침', fx: 'nick', reach: 'near', power: 1.1, gives: { status: 'poison', turns: 2, chance: 0.3 } },
    lidbash: { name: '솥뚜껑 밀치기', fx: 'bash', reach: 'near', power: 1.25 },
    waspdive: { name: '내리꽂기', fx: 'slash', reach: 'any', power: 1.2 },
    royalsting: { name: '여왕의 침', fx: 'vital', reach: 'near', power: 1.5, gives: { status: 'poison', turns: 2, chance: 0.6 } },
    fanwind: { name: '부채 바람', fx: 'gust', reach: 'all', power: 0.7 },
    callbee: { name: '새끼 부르기', fx: 'poof', reach: 'self', power: 0 },
  },
  charm: 'honeypot',
  gift: { name: '꿀단지', resting: 0.08, desc: '달고 있는 사람이 쉬면 모두가 체력 {resting%}를 되찾는다' },
  plea: { title: '꿀 한 숟갈만', who: '목감기사흘째', day: '2002.12.4', text: '감기에는 꿀이 좋대서요. 일벌 여덟 마리만 잡아 주세요. 저는 벌이 무서워서요.', mob: 'bee', n: 8, reward: { coins: 180, items: { meat: 2 } }, thanks: '목소리가 돌아왔습니다. 노래방 예약했습니다.' },
};

const frogpond: DenDef<'frogpond'> = {
  name: '개구리 웅덩이', land: 'meadow', advise: 7, shape: 'isle',
  enter: [
    tell('개구리 웅덩이. 연잎을 밟을 때마다 어디선가 웃음소리가 난다.'),
    either(say('warrior', '연잎이 나를 버티네. 좀 감동인데.', 'smile'), say('taoist', '연잎이 버텨 주는군요. 저녁을 거른 보람이 있습니다.', 'smile')),
  ],
  props: { cattail0: { count: 2, shade: [0, 1] }, cattail1: { count: 2, shade: [0, 1] }, stump: { count: 1, shade: [1, 1] }, toadstone: { count: 1, shade: [0, 1] }, mossrock: { count: 2, shade: [1, 1] }, lily0: { wet: 0.08 }, lily1: { wet: 0.08 }, ripple: { wet: 0.03, moves: { order: [0, 1, 2], fps: 4.5, rest: 1600 } } },
  seat: { shade: [2, 4], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['frog', 'tadpole'], ['treefrog', 'tadpole'], ['diver', 'treefrog'], ['frog', 'treefrog', 'tadpole'], ['diver', 'frog'], ['treefrog', 'treefrog', 'tadpole']] },
  mobs: {
    tadpole: {
      name: '올챙이', level: 6, role: 'larva', spd: 9, evade: 0.05, row: 1, gait: 'hop', strike: 'water', stances: { normal: 1 }, trait: { id: 'hatch', into: 'frog', turns: 3 }, bane: [{ bolt: 1.4 }],
      lore: ['개구리 될 적 생각을 벌써 하고 있다.', '몇 턴 두면 참개구리가 된다. 그 전에 쓰러뜨린다.'],
    },
    treefrog: {
      name: '청개구리', level: 7, role: 'swift', spd: 15, row: 0, gait: 'hop', strike: 'bash', stances: { assault: 4, guard: 4, first: 2, counter: 2 }, skills: { upkick: 0.35 }, trait: { id: 'bluff' }, bane: [{ bolt: 1.4 }],
      lore: ['동쪽으로 가라면 서쪽으로 간다. 서라니까 물구나무를 섰다.', '보이는 자세와 반대로 움직인다. 맹공이면 수비, 선공이면 반격이다.'],
    },
    frog: {
      name: '참개구리', level: 7, role: 'plain', spd: 12, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 4, assault: 3, first: 2 }, windup: { skill: 'frogleap', chance: 0.45 }, bane: [{ bolt: 1.4 }], drop: { meat: 0.2 },
      lore: ['삿갓이 연잎이라 비가 오면 더 커 보인다.', '납작 엎드리면 다음 턴에 덮친다. 그 전에 끊거나 수비로 받는다.'],
    },
    diver: {
      name: '물방개', level: 7, role: 'plain', def: 6, spd: 10, row: 0, strike: 'bash', stances: { normal: 4, guard: 3, counter: 1 }, skills: { divespin: 0.4 }, trait: { id: 'shell', hits: 3 }, bane: [{ bolt: 1.4 }], drop: { wine: 0.15 },
      lore: ['물안경이 없으면 물속에서 눈을 못 뜬다.', '딱지가 깨질 때까지는 때려도 거의 다치지 않는다. 여러 번 치는 기술이 잘 듣는다.'],
    },
  },
  king: 'bullfrog',
  lord: {
    name: '황소개구리', title: '배 속에 빈방이 있는', level: 8, hp: 10, atk: 1.08, spd: 9, exp: 17, strike: 'bash', stances: { normal: 5, assault: 3, guard: 1 }, bane: [{ bolt: 1.25 }],
    rule: { kind: 'swallow', maw: { at: '배', inside: '배 속' }, says: { ready: '볼을 부풀린다', readies: '볼을 잔뜩 부풀린다. 다음 턴에 삼킨다!', full: '배가 불룩하다' }, every: 4, gulp: 'gulp', full: 'bellyflop', spill: 0.11, digest: 0.07, turns: 3, moves: { tongue: 0.35, croak: 0.25 } },
    lore: ['삼킨 것이 무엇인지 나중에 세어 본다.', '볼을 부풀리면 한 사람을 삼킨다. 노려진 사람은 수비로 버티고, 삼켜졌으면 배를 세게 쳐야 뱉는다.'],
    before: [
      say('bullfrog', '꾸르륵. 어서 오시게. 빈방 있네.'),
      either(say('warrior', '방이 어디 있는데?', 'surprise'), say('taoist', '방이 어디에 있습니까?', 'surprise')),
      tell('황소개구리가 제 배를 두드린다. 안이 빈 소리가 난다.'),
      say('bullfrog', '아침밥도 준다네.'),
    ],
    after: [
      say('bullfrog', '꺼억. 자네들은 소화가 안 되는군.', 'burp'),
      say('bullfrog', '이거나 가져가게. 저 혼자 우는 통에 내가 잠을 못 자.'),
      either(say('warrior', '이거 누르면 운다! 또 운다!', 'laugh'), say('taoist', '누르면 우는군요. 밤에는 넣어 두겠습니다.', 'smile')),
    ],
  },
  skills: {
    upkick: { name: '물구나무차기', fx: 'slash', reach: 'near', power: 1.3 },
    frogleap: { name: '뛰어 덮치기', fx: 'slam', reach: 'near', power: 2.2, brace: true },
    divespin: { name: '딱지 굴리기', fx: 'bash', reach: 'near', power: 1.25 },
    tongue: { name: '혀로 낚아채기', fx: 'slash', reach: 'any', power: 1.1, pulls: 2 },
    croak: { name: '목청 뽑기', fx: 'roar', reach: 'all', power: 0.5, gives: { status: 'fear', turns: 1, chance: 0.3 } },
    gulp: { name: '꿀꺽', fx: 'devour', reach: 'any', power: 0.6, brace: true },
    bellyflop: { name: '배로 깔아뭉개기', fx: 'slam', reach: 'front', power: 1.35 },
  },
  charm: 'croaksac',
  gift: { name: '울음주머니', opens: { status: 'fear', turns: 1 }, desc: '전투가 시작될 때 크게 울어 적 모두가 {opens.turns}턴 동안 겁을 먹는다' },
  plea: { title: '밤마다 합창입니다', who: '창문못닫음', day: '2004.7.19', text: '박자라도 맞으면 참겠습니다. 참개구리 여섯 마리만 조용히 시켜 주세요.', mob: 'frog', n: 6, reward: { coins: 180, items: { wine: 1 } }, thanks: '조용해지니 잠이 안 옵니다. 한 마리만 돌려주실 수 있나요?' },
};

const anthill: DenDef<'anthill'> = {
  name: '개미 둑', land: 'meadow', advise: 8, shape: 'cave',
  enter: [
    tell('개미 둑. 모두가 줄을 서서 바쁘게 간다. 어디로 가는지 아는 이는 없다.'),
    either(say('warrior', '줄이 이렇게 긴 건 26년 만에 처음 본다.', 'surprise'), say('taoist', '사냥터에 이렇게 긴 줄은 스물여섯 해 만입니다.', 'surprise')),
  ],
  props: { clay: { count: 1, shade: [0, 2] }, root: { count: 1, shade: [0, 1] }, grain: { count: 2, shade: [1, 1] }, lamp: { count: 2, moves: { order: [0, 1], fps: 2.4 }, light: { up: 20 } }, leafpile: { count: 2, shade: [1, 1] }, nursery: { count: 2 } },
  seat: { shade: [1, 3], back: 2 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['ant', 'ant', 'ant'], ['fireant', 'ant', 'ant'], ['antlion', 'ant'], ['soldierant', 'fireant'], ['soldierant', 'ant', 'ant', 'antegg'], ['antlion', 'fireant'], ['ant', 'ant', 'ant', 'ant']] },
  mobs: {
    ant: {
      name: '일개미', level: 8, role: 'throng', spd: 14, row: 0, strike: 'bash', stances: { normal: 6, assault: 2, first: 1 }, skills: { graindrop: 0.35 }, trait: { id: 'swarm' }, bane: [{ fire: 1.3 }], drop: { meat: 0.08 },
      lore: ['제 몸보다 큰 쌀알을 이고도 앞사람 발만 보고 간다.', '모이면 모일수록 아프다. 한꺼번에 때리는 편이 낫다.'],
    },
    soldierant: {
      name: '병정개미', level: 8, role: 'stout', def: 10, spd: 9, row: 0, strike: 'bite', stances: { guard: 4, counter: 2, normal: 3 }, skills: { jaws: 0.4 }, trait: { id: 'guard' }, bane: [{ fire: 1.3 }],
      lore: ['머리가 커서 모자를 맞춰 쓴다.', '앞을 막아서 뒷줄을 따로 노리지 못하게 한다.'],
    },
    fireant: {
      name: '불개미', level: 8, role: 'back', spd: 13, row: 1, strike: 'bite', stances: { normal: 4, assault: 3 }, skills: { acid: 0.55 }, bane: [{ fire: 0.6, ice: 1.4 }], drop: { wine: 0.15 },
      lore: ['고추밭에서 태어났다는 소문이 있다.', '뒷줄에서 개미산을 쏜다. 맞으면 한동안 더 아프게 맞는다.'],
    },
    antlion: {
      name: '개미귀신', level: 9, role: 'heavy', def: 4, spd: 6, row: 0, gait: 'slide', strike: 'bite', stances: { normal: 3, counter: 2 }, trait: { id: 'burrow', strike: 'pitbite' }, bane: [{ ice: 1.3 }], drop: { meat: 0.2 },
      lore: ['구덩이를 파 놓고 기다리는 일이 적성에 맞는다.', '땅속에 숨었다가 솟구쳐 문다. 땅울림을 쓰면 튀어나온다.'],
    },
    antegg: {
      name: '개미알', level: 8, role: 'larva', spd: 1, evade: 0, row: 1, gait: 'hop', stances: { normal: 1 }, still: true, trait: { id: 'hatch', into: 'ant', turns: 2 }, bane: [{ fire: 1.3 }],
      lore: ['안에서 누가 자꾸 두드린다.', '곧 일개미가 된다. 금이 가기 전에 깨뜨린다.'],
    },
  },
  king: 'antqueen',
  lord: {
    name: '여왕개미', title: '이름을 다 못 외우는', level: 9, hp: 5.4, atk: 0.95, def: 6, spd: 8, exp: 18, cover: 0.3, stances: { normal: 5, guard: 3, assault: 2 },
    rule: { kind: 'brood', every: 4, most: 3, calls: 3, call: 'layegg', hint: '알을 낳으려 한다', spent: '더는 알을 낳지 못한다', young: ['antegg', 'antegg'], escort: ['ant', 'antegg'], moves: { queenclaw: 0.4, marchall: 0.25 } },
    lore: ['자식이 하도 많아 이름 대신 번호를 부른다.', '알을 세 번까지 낳고, 알과 개미가 있는 동안 덜 다친다. 알부터 깨뜨린다.'],
    before: [
      say('antqueen', '오, 우리 사백이십칠 번 왔니.'),
      either(say('warrior', '나 아닌데?', 'surprise'), say('taoist', '저희는 번호가 없습니다만.', 'surprise')),
      say('antqueen', '그럼 사백이십팔 번이구나. 밥은 먹었고?'),
      either(say('warrior', '……먹었는데.'), say('taoist', '……먹었습니다.')),
      say('antqueen', '먹었다는 애들이 꼭 더 먹더라. 얘들아, 상 차려라!'),
    ],
    after: [
      say('antqueen', '번호도 없는 애들이 이렇게 세다니. 세상 참 넓다.', 'proud'),
      say('antqueen', '이거 쓰고 다녀라. 앞사람이 어디로 가는지 보인단다.', 'proud'),
      either(say('warrior', '나 더듬이 생겼다. 어때?', 'laugh'), say('taoist', '어울리지는 않습니다만 잘 보이기는 합니다.', 'smile')),
    ],
  },
  skills: {
    graindrop: { name: '쌀알 내려치기', fx: 'bash', reach: 'near', power: 1.3 },
    jaws: { name: '집게턱', fx: 'claw', reach: 'near', power: 1.2 },
    acid: { name: '개미산', fx: 'venom', reach: 'any', power: 0.9, gives: { status: 'curse', turns: 2, chance: 0.7 } },
    pitbite: { name: '솟구쳐 물기', fx: 'bite', reach: 'near', power: 1.9 },
    queenclaw: { name: '앞발로 내리치기', fx: 'claw', reach: 'near', power: 1.5 },
    marchall: { name: '행군 구령', fx: 'mpup', reach: 'mates', power: 0, gives: { status: 'might', turns: 1, chance: 1 } },
    layegg: { name: '알 낳기', fx: 'poof', reach: 'self', power: 0 },
  },
  charm: 'feeler',
  gift: { name: '더듬이', joins: 0.2, desc: '이번 턴에 다른 사람이 친 적을 {joins%} 더 아프게 때린다' },
  plea: { title: '책상에 줄이 생겼어요', who: '설탕엎지름', day: '2003.4.18', text: '커피를 타다 설탕을 엎질렀습니다. 일개미 열 마리만 돌려보내 주세요.', mob: 'ant', n: 10, reward: { coins: 220 }, thanks: '다 갔습니다. 설탕도 다 갔습니다.' },
};

const cabbage: DenDef<'cabbage'> = {
  name: '배추밭', land: 'meadow', advise: 8, shape: 'open',
  enter: [
    tell('배추밭. 배추마다 먹힌 자리가 있고, 먹힌 자리마다 누가 자고 있다.'),
    either(say('warrior', '김장하려면 여기서 몇 포기나 건질까.', 'sad'), say('taoist', '김장은 글렀군요. 쌈이나 싸 먹어야겠습니다.', 'sad')),
  ],
  props: { head0: { count: 3 }, head1: { count: 2 }, radish: { count: 2 }, jar: { count: 1, shade: [0, 1] }, cart: { count: 1, shade: [1, 1] }, scarecrow: { count: 1, shade: [0, 2] } },
  seat: { shade: [2, 4], back: 2 }, scatter: 28,
  floor: { w: 26, h: 24, count: 5, chests: 2, groups: [['caterpillar', 'butterfly'], ['snail', 'caterpillar'], ['ladybug', 'caterpillar'], ['snail', 'butterfly'], ['ladybug', 'butterfly', 'butterfly'], ['snail', 'ladybug', 'caterpillar'], ['snail', 'snail']] },
  mobs: {
    caterpillar: {
      name: '배추벌레', level: 8, role: 'larva', spd: 4, row: 0, gait: 'slide', strike: 'bite', stances: { normal: 1 }, trait: { id: 'hatch', into: 'butterfly', turns: 3 }, bane: [{ fire: 1.3 }],
      lore: ['배추 한 포기를 이불 삼아 덮고 베개 삼아 먹는다.', '몇 턴 두면 나비가 된다. 배가 부르기 전에 잡는다.'],
    },
    butterfly: {
      name: '배추흰나비', level: 8, role: 'back', spd: 17, evade: 0.12, row: 1, gait: 'fly', strike: 'bash', stances: { normal: 4, first: 3 }, skills: { wingdust: 0.5 }, bane: [{ fire: 1.4 }], drop: { wine: 0.12 },
      lore: ['애벌레 시절 이야기를 꺼내면 모르는 척한다.', '뒷줄에서 독가루를 뿌린다. 먼저 잡는 편이 낫다.'],
    },
    snail: {
      name: '달팽이', level: 8, role: 'plain', def: 8, spd: 4, row: 0, gait: 'slide', strike: 'bash', stances: { guard: 4, normal: 4 }, skills: { housebash: 0.4 }, trait: { id: 'shell', hits: 4 }, bane: [{ ice: 1.3 }], drop: { meat: 0.15 },
      lore: ['집들이를 하자고 하면 문을 닫는다.', '초가집에 숨어 거의 다치지 않는다. 여러 번 쳐서 집을 부순다.'],
    },
    ladybug: {
      name: '무당벌레', level: 9, role: 'swift', spd: 13, evade: 0.06, row: 1, strike: 'slash', stances: { normal: 4, first: 2, guard: 1 }, skills: { fanslap: 0.4 }, trait: { id: 'chief' }, bane: [{ fire: 1.3 }], drop: { wine: 0.15 },
      lore: ['이름 때문에 굿을 배웠다. 의외로 소질이 있다.', '방울을 흔드는 동안 곁의 적이 모두 세진다. 먼저 잡는다.'],
    },
  },
  king: 'snailking',
  lord: {
    name: '왕달팽이', title: '집값이 제일 걱정인', level: 9, hp: 5, atk: 1.08, def: 10, spd: 3, exp: 18, strike: 'bash', stances: { normal: 5, guard: 3, assault: 1 }, bane: [{ ice: 1.2 }],
    rule: { kind: 'plates', hits: [6, 5, 4, 3], bare: 3, naked: { bodypush: 0.5, slime: 0.3 }, rebuild: 'rebuild', hint: '집을 고치려 한다', moves: { roofcrush: 0.4, slime: 0.3 } },
    lore: ['집을 한 층씩 올리다 보니 삼층이 되었다. 등기는 아직이다.', '집을 여러 번 쳐서 부수면 맨몸이 드러난다. 다시 짓기 전에 몰아친다.'],
    before: [
      say('snailking', '집…… 보러…… 오셨소?'),
      either(say('warrior', '아니, 겨루러 왔는데.'), say('taoist', '집은 괜찮습니다. 겨루러 왔습니다.')),
      say('snailking', '삼층이오. 볕 잘 들고…… 이웃은…… 없소.'),
      either(say('warrior', '……솔깃하네.', 'surprise'), say('taoist', '……솔깃합니다만.', 'surprise')),
      say('snailking', '그럼…… 튼튼한지…… 두드려 보시오.'),
    ],
    after: [
      say('snailking', '금…… 갔네. 집값이…… 떨어졌소.', 'crack'),
      say('snailking', '이건…… 별채요. 그냥…… 드리리다. 세금이…… 무섭소.', 'crack'),
      either(say('warrior', '나 집 생겼다!', 'laugh'), say('taoist', '스물여섯 해 만에 집이 생겼습니다.', 'laugh')),
    ],
  },
  skills: {
    wingdust: { name: '비늘가루', fx: 'venom', reach: 'all', power: 0.4, gives: { status: 'poison', turns: 2, chance: 0.5 } },
    housebash: { name: '집으로 들이받기', fx: 'slam', reach: 'near', power: 1.3 },
    fanslap: { name: '부채 따귀', fx: 'slash', reach: 'near', power: 1.15 },
    roofcrush: { name: '누각으로 깔아뭉개기', fx: 'slam', reach: 'front', power: 1.3 },
    slime: { name: '끈끈이', fx: 'splash', reach: 'all', power: 0.35, gives: { status: 'frost', turns: 1, chance: 0.6 } },
    bodypush: { name: '몸통 박치기', fx: 'bash', reach: 'near', power: 1.1 },
    rebuild: { name: '집 고치기', fx: 'gather', reach: 'self', power: 0 },
  },
  charm: 'snailhouse',
  gift: { name: '달팽이집', guards: true, desc: fill('수비 자세로 턴을 넘기면 껍데기가 생겨 다음에 맞는 공격 한 번은 {by%}만 다친다', TRAITS.shell) },
  plea: { title: '김장 스무 포기', who: '아직세포기', day: '2005.11.26', text: '벌레가 먼저 먹으면 제 것이 없습니다. 배추벌레 여섯 마리만 잡아 주세요.', mob: 'caterpillar', n: 6, reward: { coins: 200, items: { meat: 4 } }, thanks: '겉절이는 버드나무 밑에 두었습니다. 밥은 알아서 가져오세요.' },
};

const ricefield: DenDef<'ricefield'> = {
  name: '참새 떼 논', land: 'meadow', advise: 9, shape: 'paddy',
  enter: [
    tell('참새 떼 논. 허수아비가 서 있고, 참새는 그 위에 앉아 있다.'),
    either(say('warrior', '훠이! ……안 가네.', 'surprise'), say('taoist', '훠이. ……저를 보고 웃는군요.', 'surprise')),
  ],
  props: { sheaf: { count: 2, shade: [0, 1] }, stack: { count: 1, shade: [1, 2] }, scarecrow: { count: 1, shade: [0, 2] }, cans: { count: 1, shade: [1, 1] }, jige: { count: 1, shade: [1, 1] }, rice0: { wet: 0.4 }, rice1: { wet: 0.5 } },
  seat: { shade: [1, 3], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['sparrow', 'sparrow'], ['leech', 'mudfish'], ['magpie', 'sparrow', 'sparrow'], ['mudfish', 'mudfish'], ['leech', 'magpie'], ['sparrow', 'sparrow', 'sparrow', 'sparrow'], ['leech', 'leech', 'mudfish']] },
  mobs: {
    sparrow: {
      name: '참새', level: 9, role: 'throng', spd: 19, evade: 0.1, row: 0, gait: 'hop', strike: 'bite', stances: { normal: 4, first: 5 }, skills: { peck: 0.35 }, trait: { id: 'swarm' }, bane: [{ bolt: 1.3 }], drop: { meat: 0.08 },
      lore: ['방앗간 앞을 그냥 지나간 적이 없다.', '떼로 몰려 쫀다. 한꺼번에 때려 수를 줄인다.'],
    },
    leech: {
      name: '거머리', level: 9, role: 'stout', spd: 7, row: 0, gait: 'slide', strike: 'bite', stances: { normal: 5, assault: 2 }, skills: { bloodsuck: 0.5 }, trait: { id: 'regen' }, bane: [{ fire: 1.4 }],
      lore: ['한번 친해지면 떨어질 줄을 모른다.', '턴마다 저절로 아문다. 불을 붙이면 멎는다.'],
    },
    mudfish: {
      name: '미꾸라지', level: 9, role: 'plain', spd: 17, row: 0, gait: 'slide', strike: 'water', stances: { normal: 4, first: 3, counter: 2 }, skills: { mudsplash: 0.4 }, trait: { id: 'slippery' }, bane: [{ bolt: 1.4, ice: 1.2 }], drop: { meat: 0.25 },
      lore: ['한 마리가 온 논을 흐린다는데, 여럿이 왔다.', '기본 공격은 절반 넘게 미끄러진다. 기술로 친다.'],
    },
    magpie: {
      name: '까치', level: 9, role: 'swift', spd: 20, evade: 0.1, row: 1, gait: 'hop', strike: 'bite', stances: { first: 5, normal: 3 }, trait: { id: 'thief', snatch: 'snatch' }, bane: [{ bolt: 1.3 }], drop: { acorn: 0.3 },
      lore: ['반가운 손님이 온다고 알려 주고 그 손님의 주머니를 턴다.', '돈을 훔치고 다음 턴에 달아난다. 그 전에 잡으면 두 배로 돌려받는다.'],
    },
  },
  king: 'stork',
  lord: {
    name: '황새 어른', title: '한 발로 서서 세상을 보는', level: 10, hp: 6, atk: 0.9, spd: 16, evade: 0.05, exp: 20, strike: 'bite', stances: { normal: 4, first: 4, counter: 1 }, bane: [{ bolt: 1.25 }],
    rule: { kind: 'sky', every: 4, soar: 'soar', plunge: 'plunge', hint: '날개를 편다', crash: 0.1, moves: { longkick: 0.4, wingwind: 0.3 } },
    lore: ['뱁새가 따라오면 걸음을 늦춰 준다. 티는 안 낸다.', '날아오르면 가까운 공격이 닿지 않는다. 멀리 치는 기술로 떨어뜨리거나, 노려진 사람이 수비로 받으면 부리가 박힌다.'],
    before: [
      say('stork', '쉿. 지금 이쪽 다리가 자고 있어.'),
      either(say('warrior', '다리가 잠을 자?', 'surprise'), say('taoist', '다리가 따로 주무십니까?', 'surprise')),
      say('stork', '번갈아 재우지. 어른이 되면 다 그래.'),
      say('stork', '……깼군. 자네들 목소리에. 다시 재울 때까지 상대해 주게.'),
    ],
    after: [
      say('stork', '허허. 뱁새인 줄 알았더니 걸음이 기네.', 'laugh'),
      say('stork', '이 나막신을 신게. 먼저 딛는 쪽이 이기는 법이야.'),
      either(say('warrior', '어, 어, 넘어진다. ……나 키 컸다!', 'laugh'), say('taoist', '높은 데는 공기가 다르군요. 조금 어지럽습니다.', 'smile')),
    ],
  },
  skills: {
    peck: { name: '쪼기', fx: 'nick', reach: 'near', power: 1.2 },
    bloodsuck: { name: '빨아먹기', fx: 'drain', reach: 'near', power: 1.1, drain: 1 },
    mudsplash: { name: '흙탕물 튀기기', fx: 'splash', reach: 'any', power: 0.8, gives: { status: 'frost', turns: 1, chance: 0.6 } },
    snatch: { name: '채 가기', fx: 'claw', reach: 'any', power: 0.6, steals: true },
    longkick: { name: '긴 다리 차기', fx: 'slash', reach: 'near', power: 1.45 },
    wingwind: { name: '날개 바람', fx: 'gust', reach: 'all', power: 0.65 },
    soar: { name: '날아오르기', fx: 'gust', reach: 'self', power: 0, hides: 'aloft' },
    plunge: { name: '부리로 내리꽂기', fx: 'slam', reach: 'any', power: 2.4, brace: true },
  },
  charm: 'storkclog',
  gift: { name: '황새 다리 나막신', firsts: 0.25, desc: '선공 자세로 치면 {firsts%} 더 아프게 때린다' },
  plea: { title: '하루만 앉고 싶습니다', who: '팔아픈허수아비', day: '2001.9.30', text: '스물네 시간 서 있습니다. 참새 열 마리만 대신 쫓아 주세요.', mob: 'sparrow', n: 10, reward: { coins: 240, items: { talisman: 1 } }, thanks: '앉아 봤습니다. 서 있는 게 편하네요.' },
};

const molehill: DenDef<'molehill'> = {
  name: '두더지 굴', land: 'meadow', advise: 10, shape: 'cave',
  enter: [
    tell('두더지 굴. 어두운 벽마다 청첩장이 붙어 있다.'),
    either(say('warrior', '신랑 자리가 비어 있는데?', 'surprise'), say('taoist', '신랑 이름이 비어 있군요.', 'surprise')),
  ],
  props: { mound: { count: 2 }, beam: { count: 1, shade: [1, 2] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1, 2], fps: 6 }, light: { up: 23 } }, roots: { count: 2, shade: [0, 1] }, buddha: { count: 1, shade: [0, 1] }, chest: { count: 1, shade: [1, 1] } },
  seat: { shade: [2, 3], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['worm', 'whitegrub'], ['molecricket', 'worm'], ['beetle', 'whitegrub'], ['molecricket', 'molecricket'], ['beetle', 'worm'], ['beetle', 'molecricket', 'whitegrub'], ['worm', 'worm', 'beetle']] },
  mobs: {
    worm: {
      name: '지렁이', level: 10, role: 'plain', spd: 8, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, assault: 2, counter: 1 }, skills: { bodylash: 0.4 }, trait: { id: 'split' }, bane: [{ fire: 1.3 }], drop: { meat: 0.12 },
      lore: ['밟으면 꿈틀한다. 미리 꿈틀하기도 한다.', '쓰러지면 반쪽 둘로 갈라진다. 불로 쓰러뜨리면 갈라지지 않는다.'],
    },
    molecricket: {
      name: '땅강아지', level: 10, role: 'plain', spd: 14, row: 0, stances: { normal: 4, first: 2 }, trait: { id: 'burrow', strike: 'digout' }, bane: [{ ice: 1.3 }], drop: { meat: 0.12 },
      lore: ['강아지라고 불러 주면 꼬리를 흔든다.', '땅속에 숨었다가 튀어나와 할퀸다. 숨은 턴에는 막거나 고친다.'],
    },
    whitegrub: {
      name: '굼벵이', level: 10, role: 'larva', spd: 2, row: 1, gait: 'slide', strike: 'bash', stances: { normal: 1 }, trait: { id: 'hatch', into: 'beetle', turns: 3 }, bane: [{ fire: 1.3 }], drop: { wine: 0.15 },
      lore: ['구르는 재주가 있다고 들었는데 본인은 모르는 일이라고 한다.', '몇 턴 두면 풍뎅이가 된다. 누워 있을 때 쓰러뜨린다.'],
    },
    beetle: {
      name: '풍뎅이', level: 10, role: 'heavy', def: 8, spd: 9, row: 0, strike: 'bash', stances: { assault: 4, normal: 3, guard: 2 }, skills: { shellram: 0.4 }, trait: { id: 'shell', hits: 3 }, bane: [{ ice: 1.3 }], drop: { meat: 0.15 },
      lore: ['뒤집히면 누가 지나갈 때까지 기다린다.', '딱지가 깨질 때까지는 거의 다치지 않는다.'],
    },
  },
  king: 'moleking',
  lord: {
    name: '두더지 영감', title: '세상에서 가장 센 사위를 찾는', level: 11, hp: 6.5, atk: 0.9, def: 8, spd: 10, exp: 22, stances: { normal: 1 },
    bane: [{}, { ice: 1.5, fire: 0.5 }, { fire: 1.5, ice: 0.5, bolt: 0.5 }, { bolt: 1.5 }, { fire: 0.5, venom: 0.5 }],
    rule: {
      kind: 'suitors', disguise: 'disguise', turns: 2, moves: { shovel: 0.5 },
      guises: [
        { name: '해', stance: 'assault', skill: 'sunblaze' },
        { name: '구름', stance: 'normal', skill: 'cloudburst', evade: 0.5 },
        { name: '바람', stance: 'first', skill: 'whirlwind' },
        { name: '돌부처', stance: 'counter', skill: 'stonegaze', shell: 3 },
      ],
    },
    lore: ['딸의 신랑감을 찾아 해와 구름과 바람과 돌부처를 모두 만나고 왔다.', '만난 것들로 둔갑한다. 모습마다 잘 듣는 것이 다르고, 제 모습으로 돌아오면 어지러워 비틀거린다.'],
    before: [
      say('moleking', '사위를 찾는 중이네. 세상에서 제일 센 놈으로.'),
      say('moleking', '해는 구름이 가리고, 구름은 바람이 밀고, 바람은 돌부처가 막더구먼.'),
      either(say('warrior', '그럼 돌부처네.'), say('taoist', '그럼 돌부처로군요.')),
      say('moleking', '그 돌부처가 두더지를 제일 무서워하지 뭔가. 발밑을 파니까.'),
      say('moleking', '그래서 도로 모르겠어. 자네들한테 하나씩 해 볼 테니 누가 제일 센지 말해 주게.'),
    ],
    after: [
      say('moleking', '아이고, 어지러워. 이제 알겠네. 센 것은 돌고 도는구먼.', 'dizzy'),
      say('moleking', '그런데 딸애는 벌써 옆집 총각과 떠났다네. 나만 몰랐지.'),
      either(say('warrior', '영감님, 그거 잘된 거야.', 'laugh'), say('taoist', '어르신, 그건 경사입니다.', 'smile')),
      tell('두더지 영감이 깎아 둔 돌부처를 하나 내민다. 눈을 꼭 감고 있다.'),
    ],
  },
  skills: {
    bodylash: { name: '몸 튕기기', fx: 'slash', reach: 'near', power: 1.2 },
    digout: { name: '솟아올라 할퀴기', fx: 'claw', reach: 'near', power: 1.9 },
    shellram: { name: '딱지로 들이받기', fx: 'bash', reach: 'near', power: 1.35 },
    shovel: { name: '앞발 삽질', fx: 'claw', reach: 'near', power: 1.5 },
    disguise: { name: '둔갑', fx: 'poof', reach: 'self', power: 0 },
    sunblaze: { name: '뙤약볕', fx: 'hellfire', reach: 'all', power: 0.7, gives: { status: 'burn', turns: 2, chance: 0.5 } },
    cloudburst: { name: '소나기', fx: 'healrain', reach: 'all', power: 0.55, gives: { status: 'frost', turns: 1, chance: 0.5 } },
    whirlwind: { name: '회오리', fx: 'gust', reach: 'any', power: 1.1, pulls: 2 },
    stonegaze: { name: '돌부처의 눈빛', fx: 'curse', reach: 'any', power: 0.9, gives: { status: 'fear', turns: 1, chance: 0.7 } },
  },
  charm: 'stonebuddha',
  gift: { name: '돌부처 조각', still: 0.5, desc: '쉬거나 물건을 쓰는 턴에는 {still%} 덜 다친다' },
  plea: { title: '마당에 언덕이 자랍니다', who: '잔디깎는사람', day: '2006.5.5', text: '아침마다 하나씩 늘어요. 땅강아지 다섯 마리만 타일러 주세요.', mob: 'molecricket', n: 5, reward: { coins: 260, items: { wine: 3 } }, thanks: '마당이 평평해졌습니다. 공이 자꾸 대문까지 굴러갑니다.' },
};

export const MEADOW = { beehill, frogpond, anthill, cabbage, ricefield, molehill };
