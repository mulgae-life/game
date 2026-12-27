import { either, say, tell } from '../story/step';
import type { DenDef } from './def';

// 이무기 늪에 딸린 곁 사냥터 여섯 곳. 빌린 것과 갚을 것, 오른 칸과 남은 칸을 저마다 셈하는 것들이다

const mosquito: DenDef<'mosquito'> = {
  name: '모기 늪', land: 'lake', advise: 24, shape: 'isle',
  enter: [
    tell('모기 늪. 붉은 등이 물 위에 줄줄이 떴다. 어디서 셈하는 소리가 들린다.'),
    either(say('rogue', '돈 냄새가 남. 피 냄새도 남.', 'surprise'), say('mage', '앵 소리가 나요. 한 마리가 아니에요.', 'surprise')),
  ],
  props: { smoke: { count: 2, shade: [0, 1], moves: { order: [0, 1, 2, 1], fps: 4 }, light: { up: 12 } }, jars: { count: 2, shade: [1, 1] }, books: { count: 2 }, net: { count: 1, shade: [1, 1] }, lamp: { count: 3, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 24 } }, safe: { count: 1 } },
  seat: { shade: [2, 3], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['gnat', 'gnat', 'wriggler'], ['horsefly', 'gnat'], ['dragonfly', 'gnat', 'gnat'], ['horsefly', 'dragonfly'], ['horsefly', 'gnat', 'wriggler', 'wriggler'], ['horsefly', 'horsefly', 'dragonfly'], ['dragonfly', 'dragonfly', 'gnat', 'wriggler']] },
  mobs: {
    gnat: {
      name: '모기', level: 24, role: 'swift', spd: 19, evade: 0.05, row: 0, gait: 'fly', strike: 'bite', stances: { normal: 5, first: 2 }, skills: { strawpoke: 0.4 }, trait: { id: 'siphon' }, bane: [{ fire: 1.4 }], drop: { wine: 0.12 },
      lore: ['피 부자 댁의 수금원이다. 영수증은 꼭 끊어 준다.', '문 만큼 배에 모아 둔다. 배가 불렀을 때 쓰러뜨리면 가장 다친 사람이 되찾는다.'],
    },
    wriggler: {
      name: '장구벌레', level: 24, role: 'larva', spd: 9, evade: 0.05, row: 1, gait: 'hop', strike: 'water', stances: { normal: 1 }, trait: { id: 'hatch', into: 'gnat', turns: 3 }, bane: [{ bolt: 1.4 }], drop: { wine: 0.1 },
      lore: ['물놀이가 끝나면 어른이 된다. 그래서 튜브를 놓지 않는다.', '몇 턴 두면 모기가 된다. 그 전에 쓰러뜨린다.'],
    },
    horsefly: {
      name: '등에', level: 24, role: 'plain', def: 4, spd: 15, row: 0, gait: 'fly', strike: 'bite', stances: { normal: 5, assault: 2 }, skills: { stickyhug: 0.35 }, trait: { id: 'stick' }, bane: [{ ice: 1.4 }], drop: { meat: 0.2 },
      lore: ['한 가락만 사라고 한다. 살 때까지 등에 업혀 있다.', '한 사람에게 들러붙어 물수록 더 아프다. 그 사람이 수비로 받으면 떨어진다.'],
    },
    dragonfly: {
      name: '잠자리', level: 25, role: 'swift', spd: 30, evade: 0.05, row: 0, gait: 'fly', strike: 'bite', stances: { normal: 1 }, skills: { flagdash: 0.4 }, trait: { id: 'dart' }, bane: [{ bolt: 1.3 }], drop: { talisman: 0.12 },
      lore: ['급보를 들고 다닌다. 무슨 급보인지는 도착해서 생각한다.', '아직 움직이지 않은 사람만 문다. 선공 자세로 먼저 움직이면 허탕을 친다.'],
    },
  },
  king: 'bloodrich',
  lord: {
    name: '피 부자', title: '꾸어 준 것은 잊지 않는', level: 25, hp: 6.8, atk: 2, def: 6, spd: 15, exp: 40, gait: 'fly', strike: 'bite', stances: { normal: 5, guard: 2 }, bane: [{ fire: 1.2 }],
    rule: { kind: 'loan', escort: ['gnat'], every: 3, lend: 'lendcups', hint: '피를 꾸어 주려 한다', heals: 0.35, due: 2, collect: 'collectdue', calling: '이자를 거두려 한다', interest: 1.5, fattens: 0.15, most: 3, drop: 0.18, cells: 5, gathers: 2, down: '장부를 줍는다', moves: { longstraw: 0.35, buzzear: 0.25 } },
    lore: ['늪에서 모르는 이가 없는 부자다. 제 피는 한 방울도 없다고 한다.', '다친 사람을 모두 고쳐 주고 장부에 적는다. 두 턴 뒤 이자를 얹어 빨아 간다. 그 전에 몰아쳐 장부를 떨어뜨리면 빚이 없던 일이 된다.'],
    before: [
      say('bloodrich', '어머, 손님! 안색이 안 좋으시네. 한 잔 꾸어 드릴까?'),
      either(say('rogue', '공짜임?', 'surprise'), say('mage', '그거 석류즙이에요?', 'surprise')),
      say('bloodrich', '공짜가 어디 있어요. 잠깐만 쓰고, 이자만 조금 얹어 줘요.'),
      say('bloodrich', '못 갚으면요? 호호, 빨대가 다 알아서 해요.'),
    ],
    after: [
      say('bloodrich', '내 장부! 스물여섯 해 치 외상이 다 젖었네!', 'broke'),
      either(say('rogue', '누가 그렇게 많이 빌림?'), say('mage', '빌린 분들은 어디 계세요?')),
      say('bloodrich', '……다 떠났지. 갚으러 온다기에 이름을 못 지웠어.', 'broke'),
      tell('젖은 장부를 등불에 말린다. 글씨는 번졌는데 이름은 남았다.'),
      say('bloodrich', '이 빨대는 덤이에요. 이번에는 이자 안 받아.'),
    ],
  },
  skills: {
    strawpoke: { name: '대롱 꽂기', fx: 'redsip', reach: 'any', power: 1.15 },
    stickyhug: { name: '엿처럼 달라붙기', fx: 'taffy', reach: 'near', power: 1.2 },
    flagdash: { name: '깃발 휘날리며 스치기', fx: 'outrun', reach: 'any', power: 1.35 },
    lendcups: { name: '잔 돌리기', fx: 'redcups', reach: 'self', power: 0 },
    collectdue: { name: '이자 거두기', fx: 'redsip', reach: 'all', power: 0 },
    longstraw: { name: '은 빨대 꽂기', fx: 'redsip', reach: 'any', power: 1.5, drain: 0.3 },
    buzzear: { name: '귓가에서 앵앵거리기', fx: 'gust', reach: 'all', power: 0.8 },
  },
  charm: 'strawtube',
  gift: { name: '빨대', pipes: 0.2, desc: '준 피해의 {pipes%}만큼 가장 다친 동료가 체력을 되찾는다' },
  plea: { title: '헌혈한 적 없습니다', who: '밤낚시꾼', day: '2005.8.2', text: '자고 일어나니 영수증이 붙어 있습니다. 모기 여섯 마리만 잡아 주세요.', mob: 'gnat', n: 6, reward: { coins: 720, items: { wine: 3 } }, thanks: '영수증이 끊겼습니다. 가려운 건 그대로입니다.' },
};

const crocriver: DenDef<'crocriver'> = {
  name: '악어 강', land: 'lake', advise: 24, shape: 'isle',
  enter: [
    tell('악어 강. 나루터에 젖은 손수건이 줄줄이 널렸다. 건너편에서 누가 운다.'),
    either(say('warrior', '누가 우는데! 건너가 봐야 하는 거 아냐?', 'surprise'), say('taoist', '우는 소리에 박자가 있습니다. 조심하시지요.')),
  ],
  props: { boat: { count: 2, shade: [1, 0] }, oars: { count: 1, shade: [0, 1] }, hankies: { count: 2, shade: [1, 1] }, urn: { count: 2, shade: [1, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 30 } }, towels: { count: 1 } },
  seat: { shade: [2, 3], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['croc', 'plover'], ['piranha', 'piranha'], ['hippo', 'plover'], ['croc', 'piranha'], ['hippo', 'croc'], ['piranha', 'piranha', 'plover'], ['hippo', 'piranha', 'plover']] },
  mobs: {
    croc: {
      name: '뱃사공 악어', level: 24, role: 'heavy', def: 10, spd: 8, row: 0, strike: 'bite', stances: { normal: 5, assault: 2 }, skills: { chompdown: 0.4 }, trait: { id: 'grip' }, bane: [{ bolt: 1.3 }], drop: { meat: 0.3 },
      lore: ['한번 태우면 내려 주지 않는다. 뱃삯은 내릴 때 받는다고 한다.', '물린 사람은 문 악어만 겨눌 수 있다. 다른 사람이 크게 때리면 놓는다.'],
    },
    plover: {
      name: '악어새', level: 24, role: 'back', spd: 17, evade: 0.06, row: 1, gait: 'fly', strike: 'bash', stances: { normal: 5, first: 2 }, trait: { id: 'groom', skill: 'toothscrub' }, bane: [{ ice: 1.3 }], drop: { wine: 0.15 },
      lore: ['칫솔 한 자루로 온 강의 이를 닦는다. 제 이는 없다.', '곁의 적에게 걸린 나쁜 상태를 닦아 내고 고친다. 걸 것이 있으면 먼저 잡는다.'],
    },
    hippo: {
      name: '하마', level: 25, role: 'stout', def: 8, spd: 6, row: 0, strike: 'bash', stances: { normal: 5, guard: 2 }, windup: { skill: 'bigyawn', chance: 0.5, hint: '하품하려 한다' }, bane: [{ bolt: 1.3 }], drop: { meat: 0.3 },
      lore: ['목욕탕 문을 여는 데 반나절, 하품하는 데 반나절이 걸린다.', '하품을 하면 모두 졸린다. 졸릴 때 쉬거나 수비 자세를 잡으면 잠든다. 다른 자세로 움직인다.'],
    },
    piranha: {
      name: '이빨송사리', level: 24, role: 'plain', def: 4, spd: 16, row: 0, gait: 'fly', strike: 'bite', stances: { normal: 4, assault: 3 }, skills: { bitewhole: 0.35 }, trait: { id: 'shoal' }, bane: [{ bolt: 1.4 }], drop: { meat: 0.2 },
      lore: ['작은 물고기들이 큰 물고기인 척한다. 맨 앞이 눈을 맡는다.', '한 대에 한 마리씩만 떨어져 나간다. 여러 번 때리거나 모두를 때리는 기술로 흩는다.'],
    },
  },
  king: 'weepcroc',
  lord: {
    name: '강 건너 악어', title: '건너오라고 우는', level: 25, hp: 7.7, atk: 2.5, def: 12, spd: 9, exp: 40, strike: 'bite', stances: { normal: 5, assault: 2 }, bane: [{ bolt: 1.2 }],
    rule: { kind: 'lure', every: 3, weep: 'weepaloud', hint: '울기 시작한다', drag: 'dragunder', press: 'pressdown', says: '물 밑에서 누르고 있다', turns: 2, squeeze: 0.12, spill: 0.1, gagged: 1, down: '헛물었다', moves: { bigsnap: 0.35, tailwave: 0.25 } },
    lore: ['강 건너에서 스물여섯 해를 울었다. 눈물은 진짜인데 까닭은 자꾸 바뀐다.', '울어서 한 사람을 꾄다. 그 턴에 다른 사람이 쉬거나, 그 사람을 고치거나 북돋으면 붙잡는다. 붙잡으면 헛물고 나뒹군다.'],
    before: [
      say('weepcroc', '흐엉, 거기 누구 없어요? 강이 너무 깊어요…….'),
      either(say('warrior', '이봐, 괜찮아? 내가 건너갈게!', 'surprise'), say('taoist', '눈은 우시는데 입은 웃고 계십니다.')),
      say('weepcroc', '한 분만, 한 분만 건너와서 손을 잡아 주세요!'),
      say('weepcroc', '……다들 서로 꼭 붙잡고 계시네. 쳇.'),
    ],
    after: [
      say('weepcroc', '아야야, 이가, 이가 다 얼얼해!', 'real'),
      either(say('warrior', '왜 운 거야, 진짜로?'), say('taoist', '이번 눈물은 진짜시군요.')),
      say('weepcroc', '……처음에는 진짜였어. 건너간 사람들이 안 오니까.', 'real'),
      tell('강가에 나란히 앉는다. 누가 젖은 손수건을 하나씩 짜 준다.'),
      say('weepcroc', '이 눈물은 이제 필요 없어. 많이 아플 때 꺼내 봐.'),
    ],
  },
  skills: {
    chompdown: { name: '덥석 물기', fx: 'chomp', reach: 'near', power: 1.3 },
    toothscrub: { name: '이 닦아 주기', fx: 'scrub', reach: 'self', power: 0, heal: 0.1 },
    bigyawn: { name: '늘어지게 하품하기', fx: 'yawn', reach: 'all', power: 0.5, gives: { status: 'drowsy', turns: 1, chance: 0.85 } },
    bitewhole: { name: '한입인 척 물기', fx: 'bite', reach: 'near', power: 1.25 },
    weepaloud: { name: '목 놓아 울기', fx: 'weepsplash', reach: 'all', power: 0.6 },
    dragunder: { name: '물속으로 끌고 가기', fx: 'splash', reach: 'any', power: 0 },
    bigsnap: { name: '크게 물기', fx: 'chomp', reach: 'near', power: 1.6 },
    tailwave: { name: '꼬리로 물 끼얹기', fx: 'splash', reach: 'front', power: 1 },
    pressdown: { name: '누른 채 꼬리 치기', fx: 'splash', reach: 'front', power: 0.9 },
  },
  charm: 'croctear',
  gift: { name: '악어 눈물', shies: 0.5, desc: '체력이 {shies%} 아래면 적이 다른 사람부터 노린다' },
  plea: { title: '세신사가 하품만 합니다', who: '목욕탕단골', day: '2004.11.20', text: '하마 사장님이 하품을 하면 손님이 다 잠듭니다. 다섯 마리만 깨워 주세요.', mob: 'hippo', n: 5, reward: { coins: 740, items: { meat: 4 } }, thanks: '오늘은 탕에서 안 잤습니다. 때도 밀었습니다.' },
};

const mudflat: DenDef<'mudflat'> = {
  name: '갯벌', land: 'lake', advise: 25, shape: 'open',
  enter: [
    tell('갯벌. 물 빠진 자리마다 별이 하나씩 고였다. 멀리서 글 읽는 소리가 난다.'),
    either(say('rogue', '발이 안 빠짐. 신발 한 짝 잃어버림.', 'surprise'), say('mage', '서당이에요! 방학인데 서당이라니.', 'sad')),
  ],
  props: { sled: { count: 2, shade: [1, 0] }, traps: { count: 2, shade: [1, 0] }, nets: { count: 1, shade: [1, 1] }, desks: { count: 2, shade: [1, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 40 } }, inkpot: { count: 1, shade: [1, 0] } },
  seat: { shade: [2, 3], back: 1 }, scatter: 26,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['mudskipper', 'mudskipper'], ['octolet', 'fiddler'], ['hermit', 'mudskipper'], ['hermit', 'fiddler'], ['octolet', 'mudskipper'], ['octolet', 'hermit', 'fiddler'], ['mudskipper', 'mudskipper', 'fiddler']] },
  mobs: {
    mudskipper: {
      name: '짱뚱어', level: 25, role: 'plain', def: 4, spd: 17, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { sledslide: 0.4 }, trait: { id: 'mire' }, bane: [{ bolt: 1.4 }], drop: { meat: 0.15 },
      lore: ['널배 경주에서 이긴 적이 없다. 결승선을 아무도 안 그었다.', '가까이서 때리면 펄을 뒤집어써 느려진다. 멀리서 치는 기술을 쓴다.'],
    },
    octolet: {
      name: '낙지', level: 25, role: 'plain', def: 4, spd: 12, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, assault: 2 }, trait: { id: 'arms' }, bane: [{ fire: 1.3 }], drop: { meat: 0.25 },
      lore: ['한 몸으로 세 사람 몫을 한다. 품삯도 세 사람 몫을 달라고 한다.', '다리 수만큼 이어 때린다. 맞을 때마다 다리가 하나씩 떨어지니, 먼저 여러 번 때린다.'],
    },
    hermit: {
      name: '소라게', level: 25, role: 'stout', def: 8, spd: 8, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { clawnip: 0.4 }, trait: { id: 'rehome', hits: 3, how: '새 집을 주워 썼다' }, bane: [{ ice: 1.3 }], drop: { wine: 0.12 },
      lore: ['집값이 올라 주전자로 옮겼다. 물 끓는 소리에 자주 깬다.', '주전자가 벗겨지면 맨몸이 된다. 두 턴 뒤 새 집을 주워 쓰니 그 전에 몰아친다.'],
    },
    fiddler: {
      name: '농게', level: 25, role: 'plain', def: 6, spd: 13, row: 0, gait: 'slide', strike: 'slash', stances: { normal: 5, first: 2 }, trait: { id: 'snip', skill: 'snipoff' }, bane: [{ bolt: 1.3 }], drop: { wine: 0.15 },
      lore: ['이발이라면 자신 있다. 양쪽이 같았던 적은 없다.', '우리에게 걸린 좋은 상태를 하나씩 잘라 낸다. 북돋우기 전에 먼저 잡는다.'],
    },
  },
  king: 'inkmaster',
  lord: {
    name: '먹물 선생', title: '하지 말라는 것이 많은', level: 26, hp: 7.2, atk: 2.1, def: 8, spd: 12, exp: 42, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 2 }, bane: [{ bolt: 1.2 }],
    rule: { kind: 'lesson', bans: [{ id: 'craft', says: '기술을 쓰지 마라' }, { id: 'idle', says: '쉬지도 막지도 마라' }, { id: 'rash', says: '덤비지 마라' }, { id: 'alike', says: '남을 따라 하지 마라' }], cane: 'caneflick', stamp: 'goodstamp', marks: 3, rests: 2, down: '차를 마신다', moves: { bigbrush: 0.35, legslap: 0.3 } },
    lore: ['갯벌에 서당을 열었다. 물이 들면 방학, 물이 나면 개학이다.', '턴마다 하지 말라는 것이 하나 있다. 어긴 사람은 회초리를 맞는다. 모두 지키면 도장을 찍어 주고, 셋이면 흐뭇해서 차를 마신다.'],
    before: [
      say('inkmaster', '늦었구나. 스물여섯 해나.'),
      either(say('rogue', '등록한 적 없음.', 'surprise'), say('mage', '저, 저 지각이에요?', 'surprise')),
      say('inkmaster', '오늘은 하지 말라는 것만 하지 않으면 된다. 쉽지?'),
      say('inkmaster', '어긴 사람은 손바닥. 잘 지키면 도장 하나. 자, 시작한다.'),
    ],
    after: [
      say('inkmaster', '허허. 다 큰 녀석들이 도장 셋에 이리 좋아하다니.', 'proud'),
      either(say('rogue', '나 도장 처음 받아 봄.', 'smile'), say('mage', '한 번도 다 모아 본 적이 없거든요.', 'smile')),
      say('inkmaster', '나도 찍어 줄 손이 없어 먹만 갈았다. 스물여섯 해를.', 'proud'),
      tell('빈 책상에 저마다 앉는다. 물이 들기 전까지 글을 한 줄씩 읽는다.'),
      say('inkmaster', '벼루를 가져가거라. 숙제다. 다음에 올 때 가득 채워 오너라.'),
    ],
  },
  skills: {
    sledslide: { name: '널배로 펄 튀기기', fx: 'mudslap', reach: 'any', power: 1.15 },
    clawnip: { name: '집게로 꼬집기', fx: 'cut', reach: 'near', power: 1.3 },
    snipoff: { name: '싹둑 자르기', fx: 'snipsnap', reach: 'any', power: 0.7, snips: true },
    bigbrush: { name: '큰 붓 휘두르기', fx: 'inkstroke', reach: 'front', power: 0.9, gives: { status: 'sooty', turns: 1, chance: 0.4 } },
    legslap: { name: '다리로 때리기', fx: 'bash', reach: 'any', power: 1.35 },
    caneflick: { name: '회초리', fx: 'caneswish', reach: 'any', power: 1.1 },
    goodstamp: { name: '도장 찍기', fx: 'goodmark', reach: 'self', power: 0 },
  },
  charm: 'inkstone',
  gift: { name: '먹물 벼루', blots: true, desc: '전투마다 한 번, 처음 오는 적의 기술을 먹물로 지워 막는다' },
  plea: { title: '머리가 짝짝이가 됐어요', who: '단발머리소녀', day: '2003.4.11', text: '다듬기만 해 달랬는데요. 농게 다섯 마리만 말려 주세요.', mob: 'fiddler', n: 5, reward: { coins: 760, items: { wine: 3 } }, thanks: '모자를 샀습니다. 봄이라 괜찮습니다.' },
};

const carpfalls: DenDef<'carpfalls'> = {
  name: '잉어 폭포', land: 'lake', advise: 25, shape: 'isle',
  enter: [
    tell('잉어 폭포. 물보라에 달무지개가 떴다. 응원 깃발이 스물다섯 장 걸렸다.'),
    either(say('warrior', '와, 저 꼭대기까지 오른다고? 응원하고 싶은데!', 'smile'), say('taoist', '스물다섯 장이면, 스물다섯 번이군요.', 'sad')),
  ],
  props: { spray: { wet: 0.05, moves: { order: [0, 1, 2, 1], fps: 5 } }, flags: { count: 2, shade: [0, 1] }, papers: { count: 2 }, lucky: { count: 1, shade: [1, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 34 } }, rockpile: { count: 2, shade: [0, 1] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['salmon', 'salmon'], ['mandarin', 'eel'], ['snakehead', 'salmon'], ['eel', 'salmon'], ['mandarin', 'snakehead'], ['snakehead', 'eel', 'salmon'], ['mandarin', 'salmon', 'eel']] },
  mobs: {
    salmon: {
      name: '연어', level: 25, role: 'plain', def: 4, spd: 15, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { giftswing: 0.35 }, trait: { id: 'upstream' }, bane: [{ bolt: 1.4 }], drop: { meat: 0.25 },
      lore: ['고향 가는 길이다. 선물은 샀는데 고향이 어디인지 가 봐야 안다.', '맞지 않은 턴마다 폭포를 한 칸 오른다. 세 칸을 오르면 붉게 물들어 세진다. 한 대씩이라도 때려 둔다.'],
    },
    mandarin: {
      name: '쏘가리', level: 25, role: 'stout', def: 10, spd: 10, row: 0, gait: 'fly', strike: 'slash', stances: { normal: 5, guard: 2 }, skills: { punchticket: 0.4 }, trait: { id: 'thorns' }, bane: [{ bolt: 1.3 }], drop: { wine: 0.15 },
      lore: ['표가 없으면 못 올라간다. 표는 여기서 안 판다.', '가까이서 때리면 등가시에 찔린다. 멀리서 치는 기술을 쓴다.'],
    },
    snakehead: {
      name: '가물치', level: 26, role: 'heavy', def: 6, spd: 9, row: 0, gait: 'slide', strike: 'bite', stances: { normal: 5, guard: 2 }, skills: { headram: 0.35 }, trait: { id: 'avenge' }, bane: [{ bolt: 1.3 }], drop: { meat: 0.3 },
      lore: ['새끼 셋을 이고 다닌다. 누구를 때리든 새끼 본 데서는 안 된다고 한다.', '곁의 적을 때린 사람을 턴마다 한 번 되문다. 먼저 잡거나, 튼튼한 사람이 먼저 때린다.'],
    },
    eel: {
      name: '전기뱀장어', level: 25, role: 'plain', def: 4, spd: 13, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, assault: 2 }, skills: { coilshock: 0.4 }, trait: { id: 'battery' }, bane: [{ ice: 1.3 }], drop: { talisman: 0.12 },
      lore: ['등불을 팔러 왔다가 제가 등불이 되었다. 전기세가 많이 나온다.', '번개를 먹으면 불이 켜져 세지고, 가까이서 때린 사람이 저린다. 번개를 쓰지 않는다.'],
    },
  },
  king: 'carpking',
  lord: {
    name: '등용문 잉어', title: '스물다섯 번 떨어진', level: 27, hp: 7.4, atk: 1.5, def: 10, spd: 11, exp: 44, strike: 'bash', stances: { normal: 5, assault: 2 }, bane: [{ bolt: 1.2 }],
    rule: { kind: 'climb', clear: 2, top: 5, hold: 0.11, crash: 0.03, flips: [0, 0, 1, 1, 2], down: '배를 뒤집었다', reign: 3, storms: { dragonroar: 0.55, dragonclaw: 0.45 }, fattens: 0.3, spent: 2, moves: { finslap: 0.4, fallscall: 0.3 } },
    lore: ['해마다 폭포를 오른다. 올해는 붙을 것 같다고 해마다 말한다.', '턴마다 한 칸씩 폭포를 오른다. 높이 오르면 가까운 공격이 닿지 않는다. 한 턴에 크게 때리면 떨어지고, 높은 데서 떨어질수록 크게 다친다. 꼭대기에 오르면 용이 되어 날뛴다.'],
    before: [
      say('carpking', '비켜 주게! 올해는, 올해는 느낌이 달라!'),
      either(say('warrior', '오, 열심이네! 몇 번째야?', 'smile'), say('taoist', '몇 번째이신지요.')),
      say('carpking', '스물여섯 번째. 스물다섯 번은 연습이었지!'),
      say('carpking', '저 위에 문이 있다네. 지나가기만 하면 용이야. 말리지 말게!'),
    ],
    after: [
      say('carpking', '또 떨어졌군. ……그런데 왜 이리 후련하지.', 'relief'),
      either(say('warrior', '떨어지는 거 엄청 멋있었어!', 'laugh'), say('taoist', '내려오시는 모습도 장관이었습니다.', 'smile')),
      say('carpking', '꼭대기에서 봤네. 문 너머도 그냥 강이더군.', 'relief'),
      tell('응원 깃발을 하나 더 건다. 스물여섯 장째다.'),
      say('carpking', '이 비늘은 오르다 돋은 걸세. 떨어질 때 말고, 오를 때.'),
    ],
  },
  skills: {
    giftswing: { name: '선물 보따리 휘두르기', fx: 'bash', reach: 'near', power: 1.3 },
    punchticket: { name: '표 찍기', fx: 'vital', reach: 'any', power: 1.15 },
    headram: { name: '머리로 들이받기', fx: 'slam', reach: 'near', power: 1.4 },
    coilshock: { name: '꼬리로 휘감기', fx: 'sparkcoil', reach: 'any', power: 1.1, gives: { status: 'frost', turns: 1, chance: 0.4 } },
    finslap: { name: '꼬리로 후려치기', fx: 'slam', reach: 'near', power: 1.55 },
    fallscall: { name: '물벼락', fx: 'falls', reach: 'front', power: 1 },
    dragonclaw: { name: '용의 발톱', fx: 'claw', reach: 'any', power: 1.9 },
    dragonroar: { name: '용의 물기둥', fx: 'dragonup', reach: 'all', power: 1.1 },
  },
  charm: 'dragonscale',
  gift: { name: '용 비늘', ramps: { by: 0.04, most: 8 }, desc: '전투가 길어질수록 턴마다 {ramps.by%}씩 더 아프게 때린다. {ramps.most}턴까지 쌓인다.' },
  plea: { title: '전기가 나갔다 들어왔다 해요', who: '폭포아래민박', day: '2006.7.30', text: '전기뱀장어가 손님방 전구를 감고 갑니다. 다섯 마리만 돌려보내 주세요.', mob: 'eel', n: 5, reward: { coins: 780, items: { talisman: 2 } }, thanks: '방이 환해졌습니다. 대신 손님이 놀랐습니다.' },
};

const reedbed: DenDef<'reedbed'> = {
  name: '갈대밭', land: 'lake', advise: 26, shape: 'open',
  enter: [
    tell('갈대밭. 사람 키를 넘는 갈대가 한쪽으로 눕는다. 발자국이 외발로 이어진다.'),
    either(say('warrior', '나도 한 발로 가 볼까? 으악!', 'laugh'), say('taoist', '한 발로 여기까지 오신 분이 있군요. 고수십니다.', 'surprise')),
  ],
  props: { bundle: { count: 3, shade: [0, 1] }, geomungo: { count: 1, shade: [1, 0] }, nest: { count: 2 }, skiff: { count: 1, shade: [1, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 28 } }, duck: { count: 2, shade: [0, 1] } },
  seat: { shade: [2, 3], back: 1 }, scatter: 26,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['strider', 'strider', 'fishspider'], ['bittern', 'fishspider'], ['cuckoo', 'strider', 'strider'], ['fishspider', 'fishspider'], ['bittern', 'cuckoo', 'strider'], ['bittern', 'bittern', 'cuckooegg'], ['cuckoo', 'fishspider', 'chick']] },
  mobs: {
    bittern: {
      name: '알락해오라기', level: 26, role: 'plain', def: 4, spd: 12, row: 0, strike: 'bash', stances: { normal: 5, counter: 1 }, skills: { springneck: 0.25 }, trait: { id: 'lurk', hint: '갈대가 떨린다', pounce: 'springneck', leaps: '갈대인 척하다가 튀어나왔다!' }, bane: [{ fire: 1.3 }], drop: { meat: 0.2 },
      lore: ['갈대인 척한 지 오래되어, 바람이 불면 저도 흔들린다.', '갈대인 척 숨어 있다가 튀어나와 크게 찌른다. 첫 턴은 막는다.'],
    },
    strider: {
      name: '소금쟁이', level: 26, role: 'swift', spd: 22, evade: 0.05, row: 0, gait: 'slide', strike: 'slash', stances: { normal: 5, first: 2 }, skills: { iceglide: 0.4 }, trait: { id: 'skate' }, bane: [{ ice: 1.3 }], drop: { wine: 0.12 },
      lore: ['물 위의 얼음지치기 선수다. 점수는 제가 매긴다.', '맹공으로 치면 물결에 밀려 빗나간다. 보통이나 선공으로 친다.'],
    },
    fishspider: {
      name: '물거미', level: 26, role: 'plain', def: 4, spd: 14, row: 0, gait: 'slide', strike: 'bite', stances: { normal: 5, assault: 2 }, skills: { hookpull: 0.5 }, bane: [{ fire: 1.4 }], drop: { talisman: 0.12 },
      lore: ['숨 한 번으로 반나절을 버틴다. 말 걸면 손해 봤다고 화낸다.', '갈고리로 뒷줄 사람을 앞줄로 끌어낸다. 뒷줄이 수비로 받는다.'],
    },
    cuckoo: {
      name: '뻐꾸기', level: 26, role: 'swift', spd: 21, evade: 0.06, row: 1, gait: 'fly', strike: 'bash', stances: { normal: 5, first: 2 }, trait: { id: 'cuckoo', skill: 'leaveegg', egg: 'cuckooegg', turns: 3 }, bane: [{ bolt: 1.3 }], drop: { wine: 0.15 },
      lore: ['알을 맡기고 여행을 간다. 엽서는 꼬박꼬박 보낸다.', '알을 두고 떠난다. 떠나기 전에 잡으면 알도 없다.'],
    },
    cuckooegg: {
      name: '맡긴 알', level: 25, role: 'larva', spd: 1, evade: 0, row: 1, gait: 'hop', stances: { normal: 1 }, still: true, trait: { id: 'hatch', into: 'chick', turns: 3 }, bane: [{ fire: 1.3 }], drop: { meat: 0.1 },
      lore: ['잘 부탁한다는 쪽지가 묶여 있다. 누구한테인지는 없다.', '몇 턴 뒤 깨어나면 곁에서 가장 튼튼한 적을 밀어낸다. 센 것이 곁에 없으면 먼저 깨뜨린다.'],
    },
    chick: {
      name: '뻐꾸기 새끼', level: 26, role: 'heavy', def: 4, spd: 10, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, assault: 2 }, skills: { hipshove: 0.4 }, trait: { id: 'usurp' }, bane: [{ fire: 1.3 }], drop: { meat: 0.3 },
      lore: ['깨자마자 누구보다 커졌다. 둥지를 모자로 쓴다.', '깨어날 때 곁의 적 하나를 둥지 밖으로 밀어낸다.'],
    },
  },
  king: 'cranescholar',
  lord: {
    name: '학 선비', title: '한 분씩만 모시는', level: 27, hp: 8, atk: 2.5, def: 8, spd: 18, exp: 44, strike: 'slash', stances: { normal: 1 }, bane: [{ fire: 1.2 }],
    rule: { kind: 'bout', honors: 2.6, flow: 'flowback', bouts: 3, bows: 2, down: '맞절을 한다', moves: { reedthrust: 0.35, sleevedance: 0.2 } },
    lore: ['갈대 한 줄기로 백 판을 이겼다. 둘이 덤빈 판은 세지 않는다.', '한 턴에 한 사람하고만 겨룬다. 맨 먼저 나선 사람의 공격이 크게 듣고, 끼어든 사람은 되갚음을 당한다. 방금 겨룬 사람은 이어서 받아 주지 않는다. 끼어들지 않고 세 판을 겨루면 절하느라 빈틈투성이가 된다.'],
    before: [
      say('cranescholar', '어서 오십시오. 차례로 모시겠습니다.'),
      either(say('warrior', '넷이 한꺼번에 가도 돼?', 'smile'), say('taoist', '예의가 바르십니다. 저희가 여럿인데 괜찮으신지요.')),
      say('cranescholar', '한 분씩입니다. 나머지 분은 앉아서 보시지요.'),
      say('cranescholar', '끼어드시면, 소매가 먼저 나갑니다.'),
    ],
    after: [
      say('cranescholar', '졌습니다. 참으로 좋은 판이었습니다.', 'joy'),
      either(say('warrior', '한 판 더! 아니, 내일!', 'laugh'), say('taoist', '한 수 배웠습니다.', 'smile')),
      say('cranescholar', '혼자 서 있으면 갈대지요. 맞수가 있어야 제가 학입니다.', 'joy'),
      tell('정자 앞에 신발이 가지런히 늘었다. 이번에는 다 같이 앉는다.'),
      say('cranescholar', '이 소매를 받으십시오. 한 번 흘리고, 두 번 갚는 소매입니다.'),
    ],
  },
  skills: {
    springneck: { name: '목 튕겨 찌르기', fx: 'vital', reach: 'any', power: 1.8 },
    iceglide: { name: '미끄러져 차기', fx: 'spinripple', reach: 'any', power: 1.15 },
    hookpull: { name: '갈고리로 당기기', fx: 'claw', reach: 'any', power: 0.9, pulls: 2 },
    leaveegg: { name: '알 맡기기', fx: 'poof', reach: 'self', power: 0 },
    hipshove: { name: '엉덩이로 밀치기', fx: 'slam', reach: 'near', power: 1.5 },
    reedthrust: { name: '갈대 한 줄기', fx: 'reedcut', reach: 'any', power: 1.5 },
    sleevedance: { name: '소매 춤', fx: 'sleevering', reach: 'front', power: 0.95 },
    flowback: { name: '흘려 되갚기', fx: 'reedcut', reach: 'any', power: 1.1 },
  },
  charm: 'cranesleeve',
  gift: { name: '학 소매', echoes: 0.6, desc: '반격 자세로 되받아칠 때 {echoes%} 힘으로 한 번 더 친다' },
  plea: { title: '맡긴 적 없는데요', who: '둥지주인', day: '2005.6.14', text: '저희 집 알이 하나 늘었습니다. 뻐꾸기 네 마리만 찾아 주세요.', mob: 'cuckoo', n: 4, reward: { coins: 800, items: { meat: 4 } }, thanks: '알은 제가 키우기로 했습니다. 벌써 저보다 큽니다.' },
};

const watermill: DenDef<'watermill'> = {
  name: '물레방앗간', land: 'lake', advise: 26, shape: 'cave',
  enter: [
    tell('물레방앗간. 아무도 없는데 방아가 돈다. 쌀가루에 작은 발자국이 찍혔다.'),
    either(say('warrior', '떡이다! 주인 계세요? 떡이다!', 'laugh'), say('mage', '갓 찐 떡 냄새예요! 하나만, 하나만요.', 'smile')),
  ],
  props: { millstone: { count: 1, shade: [1, 0] }, mortar: { count: 1, shade: [1, 1] }, sacks: { count: 2, shade: [1, 0] }, gear: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 3 } }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 20 } }, dumplings: { count: 2, shade: [1, 0] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['whirligig', 'whirligig', 'whirligig'], ['donkey', 'pondsnail'], ['longhopper', 'whirligig', 'whirligig'], ['donkey', 'longhopper'], ['longhopper', 'longhopper', 'pondsnail'], ['donkey', 'whirligig', 'pondsnail'], ['donkey', 'longhopper', 'whirligig']] },
  mobs: {
    pondsnail: {
      name: '우렁이', level: 26, role: 'back', def: 10, spd: 5, row: 1, gait: 'slide', stances: { normal: 1 }, trait: { id: 'cook', hint: '밥을 짓는다', skill: 'servemeal', leaves: { item: 'meat', how: '밥상을 차려 놓고 사라졌다' } }, bane: [{ fire: 1.3 }], drop: { meat: 0.3 },
      lore: ['아무도 없을 때만 밥을 짓는다. 들키면 사흘을 못 나온다.', '건드리지 않으면 턴마다 밥을 차려 우리를 고쳐 준다. 맨 나중까지 둔다.'],
    },
    whirligig: {
      name: '물맴이', level: 26, role: 'swift', spd: 20, evade: 0.05, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { spinbump: 0.6 }, bane: [{ ice: 1.3 }], drop: { wine: 0.12 },
      lore: ['돌다가 멈추면 세상이 돈다. 그래서 멈추지 않는다.', '부딪히면 어지러워 아무 적이나 때린다. 모두를 때리는 기술을 쓰거나 씻어 낸다.'],
    },
    donkey: {
      name: '방앗간 나귀', level: 27, role: 'heavy', def: 8, spd: 9, row: 0, strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { backkick: 0.4 }, trait: { id: 'stubborn' }, bane: [{ fire: 1.2 }], drop: { meat: 0.25 },
      lore: ['스무 해째 같은 당근을 쫓는다. 당근도 이제 정이 들었다.', '같은 사람이 잇달아 때리면 절반만 듣는다. 번갈아 때린다.'],
    },
    longhopper: {
      name: '방아깨비', level: 26, role: 'plain', spd: 14, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, first: 2 }, windup: { skill: 'poledrop', chance: 0.5, hint: '장대를 짚는다' }, trait: { id: 'vault' }, bane: [{ fire: 1.4 }], drop: { meat: 0.15 },
      lore: ['장대높이뛰기 선수다. 내려오는 법은 연습하지 않았다.', '장대를 짚고 뛰어올라 다음 턴에 내려찍는다. 떠 있는 동안에는 멀리서 기를 끊는 기술로 떨어뜨린다. 못 끊으면 수비로 받는다.'],
    },
  },
  king: 'millotter',
  lord: {
    name: '물레방아 수달', title: '내려오는 법을 잊은', level: 28, hp: 6.5, atk: 1.9, def: 8, spd: 13, exp: 46, strike: 'bash', stances: { normal: 5, assault: 2 }, bane: [{ ice: 1.2 }],
    rule: { kind: 'wheel', slots: [{ name: '방아', skill: 'millpestle' }, { name: '물벼락', skill: 'sluice' }, { name: '떡', skill: 'eatcake' }, { name: '쌀겨', skill: 'branblow' }, { name: '맷돌', skill: 'grindstone' }, { name: '빈칸' }], falls: 1, down: '굴러떨어졌다', moves: { malletblow: 0.45 } },
    lore: ['물레 위에서 먹고 잔다. 한번 탔더니 세울 수가 없다고 한다.', '턴이 끝날 때 왕을 때린 사람 수만큼 물레가 돌고, 멈춘 칸의 일이 벌어진다. 빈칸에 멈추면 굴러떨어진다. 몇 사람이 때릴지 맞춘다.'],
    before: [
      say('millotter', '어이, 거기! 이거 좀 세워 줄래? 아니, 세우지 마!'),
      either(say('warrior', '어느 쪽이야!', 'surprise'), say('mage', '세워요, 말아요?', 'surprise')),
      say('millotter', '때려 주면 돌아. 넷이 때리면 네 칸! 재미있지?'),
      say('millotter', '빈칸만 조심해 줘. 거기서는 꼭 떨어지거든!'),
    ],
    after: [
      say('millotter', '세상이, 아직도 도네……. 어, 바닥이다. 바닥이야!', 'dizzy'),
      either(say('warrior', '내가 잡아 줄게! 어, 나도 어지러워.', 'laugh'), say('mage', '이제 안 돌아요. 여기 앉으세요.', 'smile')),
      say('millotter', '떡을 한 번만 빚고 내려오려 했거든. 찾는 사람이 올 때까지만.', 'dizzy'),
      tell('멈춘 물레 앞에서 갓 찐 떡을 나눈다. 여섯 칸이 모두 비었다.'),
      say('millotter', '작은 물레야. 돌리다 지치면 세워. 그건 서거든!'),
    ],
  },
  skills: {
    servemeal: { name: '밥상 차리기', fx: 'heal', reach: 'self', power: 0 },
    spinbump: { name: '팽이치기', fx: 'spinripple', reach: 'any', power: 0.85, gives: { status: 'dizzy', turns: 1, chance: 0.6 } },
    backkick: { name: '뒷발질', fx: 'slam', reach: 'near', power: 1.5 },
    poledrop: { name: '장대 짚고 내려찍기', fx: 'millpound', reach: 'any', power: 2.2, brace: true },
    malletblow: { name: '떡메 휘두르기', fx: 'millpound', reach: 'near', power: 1.55 },
    millpestle: { name: '방아 찧기', fx: 'millpound', reach: 'any', power: 1.6 },
    sluice: { name: '물벼락 붓기', fx: 'falls', reach: 'all', power: 0.8 },
    eatcake: { name: '떡 집어 먹기', fx: 'heal', reach: 'self', power: 0, heal: 0.05 },
    branblow: { name: '쌀겨 날리기', fx: 'ricepowder', reach: 'all', power: 0.4, gives: { status: 'sooty', turns: 2, chance: 0.7 } },
    grindstone: { name: '맷돌 돌리기', fx: 'quake', reach: 'all', power: 0.5, gives: { status: 'cracked', turns: 3, chance: 0.8 } },
  },
  charm: 'millwheel',
  gift: { name: '물레', alters: 0.2, desc: '기술 다음에 기본 공격을, 기본 공격 다음에 기술을 쓰면 {alters%} 더 아프게 때린다' },
  plea: { title: '당근이 줄지 않아요', who: '방앗간집셋째', day: '2004.9.28', text: '나귀가 파업 중입니다. 뒷발질만 합니다. 다섯 마리만 달래 주세요.', mob: 'donkey', n: 5, reward: { coins: 820, items: { meat: 4 } }, thanks: '당근을 줬더니 묶어서 모으기 시작했습니다.' },
};

export const SWAMP = { mosquito, crocriver, mudflat, carpfalls, reedbed, watermill };
