import { either, say, tell } from '../story/step';
import type { DenDef } from './def';

// 달 없는 절에 딸린 곁 사냥터 여섯 곳. 떠난 이들의 자리를 지키며 무언가를 건네고 돌려받는 것들이다

const graveyard: DenDef<'graveyard'> = {
  name: '공동묘지', land: 'haunt', advise: 21, shape: 'open',
  enter: [
    tell('공동묘지. 무덤마다 제삿밥이 놓여 있다. 모두 한 입씩 베어 물었다.'),
    either(say('rogue', '한 입만 먹고 남기는 거 제일 싫어함.', 'angry'), say('mage', '젓가락 자국도 있어요. 예의는 있나 봐요.', 'surprise')),
  ],
  props: { mound: { count: 3, shade: [1, 1] }, stele: { count: 2, shade: [0, 1] }, altar: { count: 1, shade: [1, 0] }, wisp: { count: 3, moves: { order: [0, 1, 2, 1], fps: 4 }, light: { up: 14 } }, tree: { count: 1, shade: [1, 2] }, pillar: { count: 1, shade: [0, 1] } },
  seat: { shade: [2, 3], back: 1 }, scatter: 26,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['jackdaw', 'hyena'], ['hyena', 'hyena'], ['vulture', 'jackdaw'], ['burier', 'hyena'], ['vulture', 'burier', 'jackdaw'], ['hyena', 'burier', 'jackdaw'], ['hyena', 'hyena', 'vulture']] },
  mobs: {
    hyena: {
      name: '하이에나', level: 21, role: 'plain', spd: 16, row: 0, strike: 'bite', stances: { normal: 4, assault: 3 }, skills: { sobbite: 0.35 }, trait: { id: 'cackle' }, bane: [{ fire: 1.3 }], drop: { meat: 0.2 },
      lore: ['곡을 해 주러 왔다가 웃음이 터졌다. 벌써 세 집에서 쫓겨났다.', '곁의 적이 쓰러질 때마다 웃어 젖히며 더 아프게 문다. 먼저 잡거나 함께 쓰러뜨린다.'],
    },
    vulture: {
      name: '독수리', level: 22, role: 'heavy', def: 6, spd: 9, row: 0, strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { pickmeat: 0.4 }, trait: { id: 'feed', skill: 'gobbleup' }, bane: [{ bolt: 1.3 }], drop: { meat: 0.3 },
      lore: ['제삿밥만 찾아다니는 미식가다. 밥그릇마다 별점을 매긴다.', '쓰러진 적을 먹고 아물며 더 세진다. 먼저 잡거나, 나머지를 불로 쓰러뜨린다.'],
    },
    burier: {
      name: '송장벌레', level: 21, role: 'back', spd: 12, row: 1, strike: 'bash', stances: { normal: 5, guard: 2 }, trait: { id: 'raiser', skill: 'bierbell' }, bane: [{ fire: 1.4 }], drop: { wine: 0.15 },
      lore: ['상여 앞에서 요령을 흔든다. 장단이 좋아 누운 이도 일어난다.', '요령을 흔들어 쓰러진 적을 다시 일으킨다. 먼저 잡거나, 나머지를 불로 쓰러뜨린다.'],
    },
    jackdaw: {
      name: '갈까마귀', level: 21, role: 'swift', spd: 20, evade: 0.08, row: 1, gait: 'fly', strike: 'bash', stances: { normal: 4, first: 3 }, trait: { id: 'omen', skill: 'earlynotice' }, bane: [{ ice: 1.3 }], drop: { wine: 0.12 },
      lore: ['부고를 미리 돌린다. 받는 이는 대개 아직 멀쩡하다.', '부고를 받은 사람은 세 턴 뒤 크게 다친다. 갈까마귀를 잡거나 정화하면 없던 일이 된다.'],
    },
  },
  king: 'laughing',
  lord: {
    name: '웃는 하이에나', title: '초상집마다 먼저 와 있는', level: 22, hp: 5.4, atk: 1.25, def: 8, spd: 14, exp: 34, strike: 'bite', stances: { normal: 5, assault: 2 }, bane: [{ fire: 1.2 }],
    rule: { kind: 'feast', escort: ['hyena', 'jackdaw'], eat: 'clearplate', hint: '먹으러 간다', heals: 0.08, fattens: 0.15, most: 4, spits: 0.08, call: 'callmourners', calls: 2, calling: '웃어서 부른다', moves: { bigbite: 0.35, hollowlaugh: 0.25 } },
    lore: ['울 사람이 없는 집마다 나타나 대신 웃는다. 밥값이라고 한다.', '쓰러진 적을 먹으러 갈 때 빈틈투성이다. 다 같이 몰아칠 준비를 하고 곁의 적을 쓰러뜨린다. 먹고 나면 아물고 세진다.'],
    before: [
      say('laughing', '히히, 어서 와! 여기 떡이 아직 따뜻해!'),
      either(say('rogue', '남의 제사상에서 뭐 하는 거임.', 'angry'), say('mage', '그거 드셔도 되는 거예요?', 'surprise')),
      say('laughing', '주인은 잔다니까! 스물여섯 해째 안 일어나! 히히히!'),
      say('laughing', '너희도 누우면 상은 내가 봐 줄게. 남김없이!'),
    ],
    after: [
      say('laughing', '히…… 어? 배가 부른데 왜 안 웃기지.', 'quiet'),
      either(say('rogue', '혼자 먹어서 그럼. 같이 먹으면 웃김.', 'smile'), say('mage', '혼자 드셔서 그래요. 같이 먹어요.', 'smile')),
      say('laughing', '……울 사람이 없는 집이라 대신 웃은 거야. 조용하면 더 슬프잖아.', 'quiet'),
      tell('다 같이 음복을 한다. 이번에는 아무도 서두르지 않는다.'),
      say('laughing', '이 이빨 가져가. 웃다가 빠졌어. 히히.'),
    ],
  },
  skills: {
    sobbite: { name: '웃음 참다 물기', fx: 'bite', reach: 'near', power: 1.4 },
    pickmeat: { name: '젓가락으로 집기', fx: 'vital', reach: 'any', power: 1.15 },
    gobbleup: { name: '남긴 것 먹기', fx: 'heal', reach: 'self', power: 0, heal: 0.25 },
    bierbell: { name: '요령 흔들기', fx: 'gravelift', reach: 'self', power: 0 },
    earlynotice: { name: '부고 돌리기', fx: 'blackletter', reach: 'any', power: 0.5, gives: { status: 'doomed', turns: 3, chance: 1 } },
    bigbite: { name: '크게 베어 물기', fx: 'bite', reach: 'near', power: 1.6 },
    hollowlaugh: { name: '배를 잡고 웃기', fx: 'laughter', reach: 'all', power: 0.85, gives: { status: 'fear', turns: 1, chance: 0.4 } },
    clearplate: { name: '상 물리기', fx: 'heal', reach: 'self', power: 0 },
    callmourners: { name: '문상객 부르기', fx: 'laughter', reach: 'self', power: 0 },
  },
  charm: 'hyenafang',
  gift: { name: '하이에나 이빨', scares: { status: 'fear', turns: 1 }, desc: '적을 쓰러뜨리면 남은 적이 모두 {scares.turns}턴 동안 겁먹는다' },
  plea: { title: '제사상이 자꾸 비어요', who: '종갓집며느리3', day: '2005.9.17', text: '차려 놓으면 젓가락 자국만 남습니다. 독수리 다섯 마리만 쫓아 주세요.', mob: 'vulture', n: 5, reward: { coins: 600, items: { meat: 4 } }, thanks: '이번 제사는 잘 지냈습니다. 조상님도 배부르시답니다.' },
};

const oldhouse: DenDef<'oldhouse'> = {
  name: '빈집', land: 'haunt', advise: 21, shape: 'cave',
  enter: [
    tell('빈집. 문은 잠겨 있지 않다. 신발 다섯 켤레가 그대로 있다.'),
    either(say('mage', '실례합니다! ……아무도 없어요? 없다고 해 주세요.', 'surprise'), say('rogue', '빈집털이 아님. 그냥 지나가는 거임.', 'smile')),
  ],
  props: { jars: { count: 2, shade: [1, 1] }, chest: { count: 1, shade: [1, 1] }, table: { count: 1 }, stove: { count: 1, shade: [1, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 20 } }, quilt: { count: 2, shade: [1, 0] } },
  seat: { shade: [2, 3], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['dustbug', 'dustbug'], ['gecko', 'bedbug'], ['moneybug', 'dustbug'], ['gecko', 'gecko'], ['moneybug', 'bedbug', 'gecko'], ['dustbug', 'dustbug', 'gecko'], ['dustbug', 'dustbug', 'bedbug']] },
  mobs: {
    dustbug: {
      name: '먼지벌레', level: 21, role: 'plain', def: 4, spd: 11, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { dustroll: 0.35 }, trait: { id: 'clump' }, bane: [{ fire: 1.4 }], drop: { meat: 0.12 },
      lore: ['십 년 치 먼지를 굴려 모았다. 청소라고 부르지만 옮기기만 한다.', '둘이 함께 서 있으면 턴이 끝날 때 하나로 뭉쳐 커진다. 하나를 먼저 잡는다.'],
    },
    gecko: {
      name: '도마뱀붙이', level: 22, role: 'plain', spd: 13, row: 0, strike: 'bash', stances: { normal: 5, first: 2 }, skills: { trowelslap: 0.4 }, trait: { id: 'cling' }, bane: [{ ice: 1.4 }], drop: { wine: 0.15 },
      lore: ['새는 천장을 때우러 왔다가 눌러앉았다. 거꾸로 있어야 집이 바로 보인다.', '천장에 붙어 있어 가까운 공격이 닿지 않는다. 멀리서 맞히면 떨어져 한동안 버둥거린다.'],
    },
    bedbug: {
      name: '빈대', level: 21, role: 'swift', spd: 17, row: 0, gait: 'slide', strike: 'bite', stances: { normal: 5, first: 2 }, skills: { snuggle: 0.6 }, bane: [{ fire: 1.4 }], drop: { talisman: 0.12 },
      lore: ['이불만 들고 이 방 저 방 옮겨 다닌다. 방값은 낸 적이 없다.', '빈대가 붙은 사람은 되찾는 체력이 절반이다. 고치기 전에 먼저 잡거나 씻어 낸다.'],
    },
    moneybug: {
      name: '돈벌레', level: 22, role: 'stout', def: 6, spd: 18, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { ticklelegs: 0.35 }, trait: { id: 'fortune' }, bane: [{ ice: 1.2 }], drop: { wine: 0.1 },
      lore: ['다리마다 엽전을 찼다. 셀 때마다 수가 달라 하루가 간다.', '맨 나중까지 남겨 두면 복을 주고 떠난다. 견딜 만하면 나머지부터 잡는다.'],
    },
  },
  king: 'beamtoad',
  lord: {
    name: '대들보 두꺼비', title: '스물여섯 해째 지붕을 이고 있는', level: 22, hp: 7.2, atk: 1.6, def: 12, spd: 7, exp: 34, strike: 'bash', stances: { normal: 5, guard: 2 }, bane: [{ ice: 1.2 }],
    rule: { kind: 'hoard', every: 3, holds: 0.24, belch: 'belchout', hint: '게워 내려 한다', full: 1.8, cells: 5, bursts: 2, down: '배가 터졌다', moves: { palmpress: 0.4 } },
    lore: ['무너지는 집을 어깨로 받치고 있다. 주인이 올 때까지만이라고 한다.', '맞은 것을 배에 담았다가 세 턴마다 게워 낸다. 배가 터지도록 몰아치거나, 손을 멈추고 고친다. 어중간한 것이 가장 나쁘다.'],
    before: [
      say('beamtoad', '……쉿. 크게 말하지 마라. 지붕이 듣는다.'),
      either(say('mage', '저기, 무겁지 않으세요?', 'sad'), say('rogue', '그거 내려놓으면 안 됨?', 'surprise')),
      say('beamtoad', '……무겁다. 스물여섯 해 동안 아무 말도 안 하고 참았다.'),
      say('beamtoad', '때려라. 참으마. 다만 세 번째에는 장담을 못 하겠구나.'),
    ],
    after: [
      say('beamtoad', '……꺼억. 아, 시원하다.', 'relief'),
      either(say('mage', '그동안 어떻게 참으셨어요!', 'surprise'), say('rogue', '참으면 병 됨. 진짜임.')),
      say('beamtoad', '집주인이 곧 온다고 했거든. 올 때까지만 받치려 했지.', 'relief'),
      tell('다 같이 기둥을 하나 세운다. 두꺼비가 처음으로 어깨를 편다.'),
      say('beamtoad', '지붕은 이제 제 힘으로 서는구나. 이 옥은 자네들이 갖게.', 'relief'),
    ],
  },
  skills: {
    dustroll: { name: '먼지 굴리기', fx: 'dustpuff', reach: 'any', power: 0.95, gives: { status: 'sooty', turns: 2, chance: 0.4 } },
    trowelslap: { name: '회반죽 던지기', fx: 'dustpuff', reach: 'any', power: 1.1, gives: { status: 'frost', turns: 1, chance: 0.4 } },
    snuggle: { name: '이불 속 파고들기', fx: 'drain', reach: 'near', power: 0.8, drain: 0.5, gives: { status: 'mites', turns: 3, chance: 0.9 } },
    ticklelegs: { name: '간질이기', fx: 'coins', reach: 'front', power: 0.7 },
    palmpress: { name: '손바닥으로 누르기', fx: 'slam', reach: 'near', power: 1.5 },
    belchout: { name: '게워 내기', fx: 'belch', reach: 'all', power: 0.3 },
  },
  charm: 'toadbelly',
  gift: { name: '두꺼비 배', defers: 0.35, desc: '받은 피해의 {defers%}를 다음 턴이 끝날 때로 미룬다' },
  plea: { title: '이불을 말아 두었는데요', who: '이사온지이틀', day: '2004.3.6', text: '밤마다 누가 제 이불에서 잡니다. 빈대 여섯 마리만 내보내 주세요.', mob: 'bedbug', n: 6, reward: { coins: 620, items: { talisman: 2 } }, thanks: '잘 잤습니다. 베개는 돌려받지 못했습니다.' },
};

const silkhouse: DenDef<'silkhouse'> = {
  name: '누에 치던 집', land: 'haunt', advise: 22, shape: 'cave',
  enter: [
    tell('누에 치던 집. 흰 비단이 천장까지 걸렸다. 사각사각 소리가 난다.'),
    either(say('rogue', '비 오는 소리 아님. 뭔가 먹는 소리임.', 'surprise'), say('mage', '이불 같아요. 한 번만 뒹굴면 안 돼요?', 'smile')),
  ],
  props: { trays: { count: 2, shade: [1, 2] }, wheel: { count: 1, shade: [1, 1] }, bolts: { count: 2, shade: [1, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1, 2, 1], fps: 3 }, light: { up: 22 } }, kettle: { count: 1, shade: [1, 1] }, veil: { count: 2, shade: [0, 2] } },
  seat: { shade: [2, 3], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['silkworm', 'pupa'], ['firemoth', 'firemoth'], ['mulberry', 'silkworm'], ['pupa', 'firemoth'], ['mulberry', 'firemoth', 'firemoth'], ['pupa', 'silkworm', 'firemoth'], ['mulberry', 'pupa', 'silkworm']] },
  mobs: {
    silkworm: {
      name: '누에', level: 22, role: 'back', spd: 10, row: 1, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { silkwrap: 0.65 }, trait: { id: 'swaddle' }, bane: [{ fire: 1.5 }], drop: { wine: 0.15 },
      lore: ['옷 짓는 견습생이다. 소매가 셋인 옷을 벌써 네 벌 지었다.', '곁의 적을 실로 감싸 한 대를 막아 준다. 먼저 잡거나, 가벼운 공격으로 벗긴다.'],
    },
    pupa: {
      name: '번데기', level: 22, role: 'stout', def: 10, spd: 9, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 4, guard: 3 }, skills: { popout: 0.4 }, trait: { id: 'envy', skill: 'metoo' }, bane: [{ bolt: 1.3 }], drop: { meat: 0.2 },
      lore: ['고깔이 집이다. 남이 좋은 것을 하면 꼭 저도 한다.', '우리가 얻은 좋은 상태를 저도 얻는다. 북돋우기 전에 먼저 잡는다.'],
    },
    firemoth: {
      name: '불나방', level: 22, role: 'swift', spd: 19, evade: 0.06, row: 0, gait: 'fly', strike: 'bash', stances: { normal: 4, assault: 3 }, skills: { wingpowder: 0.35 }, trait: { id: 'lured', skill: 'lovedive' }, bane: [{ ice: 1.4 }], drop: { wine: 0.12 },
      lore: ['촛불에게 편지를 백 통 썼다. 답장은 늘 재로 왔다.', '불을 쓴 사람에게 온몸을 던지고 진다. 견딜 만한 사람이 불을 쓰면 한꺼번에 끝난다.'],
    },
    mulberry: {
      name: '뽕나무', level: 23, role: 'heavy', def: 8, spd: 6, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { servemore: 0.45 }, trait: { id: 'chief' }, bane: [{ fire: 1.5 }], drop: { meat: 0.3 },
      lore: ['밥을 산더미로 퍼 준다. 남기면 가지가 파르르 떨린다.', '서 있는 동안 곁의 적이 더 아프게 때리고, 밥을 퍼 주어 고치기까지 한다. 먼저 벤다.'],
    },
  },
  king: 'silklady',
  lord: {
    name: '누에 부인', title: '끊어진 인연도 이어 준다는', level: 23, hp: 7.2, atk: 2.3, def: 6, spd: 15, exp: 36, gait: 'fly', strike: 'slash', stances: { normal: 5, guard: 2 }, bane: [{ fire: 1.3 }],
    rule: { kind: 'tie', escort: ['silkworm'], every: 3, knot: 'tieknot', hint: '실을 던지려 한다', turns: 3, tangled: 1, down: '제 실에 엉켰다', moves: { longneedle: 0.35, silkwave: 0.25 } },
    lore: ['남의 실만 맺어 주다 제 것은 남기지 못했다.', '두 사람을 한 실로 묶는다. 함께 다치고 함께 낫는다. 묶인 둘이 한 턴에 함께 왕을 때리면 실이 끊겨 왕이 엉킨다.'],
    before: [
      say('silklady', '어머, 두 분 참 잘 어울리셔요.'),
      either(say('rogue', '누구랑 누구 말하는 거임?', 'surprise'), say('mage', '네? 누구랑 누구요?', 'surprise')),
      say('silklady', '누구든요. 실만 묶으면 다 인연이랍니다.'),
      say('silklady', '기쁨도 아픔도 함께. 자, 새끼손가락 내미셔요.'),
    ],
    after: [
      say('silklady', '……제 실에 제가 걸렸네요. 스물여섯 해 만에 처음이에요.', 'sad'),
      either(say('rogue', '혼자 묶이면 그냥 매듭임.', 'smile'), say('mage', '혼자 하시면 인연이 아니라 매듭이에요.', 'smile')),
      say('silklady', '남의 실만 맺어 주다 제 것은 남기지 못했답니다.', 'sad'),
      tell('모두의 새끼손가락에 실을 하나씩 건다. 부인의 것도 잊지 않는다.'),
      say('silklady', '이 실은 가져가셔요. 끊어지면 또 매면 된답니다.'),
    ],
  },
  skills: {
    silkwrap: { name: '실로 감싸기', fx: 'silkcoil', reach: 'self', power: 0, wraps: 1 },
    popout: { name: '튕겨 나와 박기', fx: 'bash', reach: 'near', power: 1.35 },
    metoo: { name: '나도 할래', fx: 'orbglow', reach: 'self', power: 0 },
    wingpowder: { name: '날개 가루 털기', fx: 'ember', reach: 'any', power: 0.95, gives: { status: 'burn', turns: 2, chance: 0.4 } },
    lovedive: { name: '온몸 던지기', fx: 'firebolt', reach: 'any', power: 1.6 },
    servemore: { name: '밥 더 퍼 주기', fx: 'mulberries', reach: 'mates', power: 0, heal: 0.14 },
    longneedle: { name: '긴 바늘 찌르기', fx: 'vital', reach: 'any', power: 1.5 },
    silkwave: { name: '비단 물결', fx: 'gust', reach: 'front', power: 0.95 },
    tieknot: { name: '붉은 실 매듭', fx: 'redthread', reach: 'any', power: 0.8 },
  },
  charm: 'redstring',
  gift: { name: '붉은 실', binds: 1, desc: '내가 기술로 얻는 좋은 상태를 가장 약해진 동료도 {binds}턴 얻는다' },
  plea: { title: '스웨터에 구멍이 났어요', who: '손뜨개초보', day: '2003.12.6', text: '옷장에 넣은 실이 전부 나방이 되었습니다. 불나방 여섯 마리만 부탁드려요.', mob: 'firemoth', n: 6, reward: { coins: 640, items: { wine: 3 } }, thanks: '다시 떴습니다. 이번에는 소매가 두 개입니다.' },
};

const belltower: DenDef<'belltower'> = {
  name: '박쥐 종루', land: 'haunt', advise: 22, shape: 'cave',
  enter: [
    tell('박쥐 종루. 종은 땅에 내려앉았는데 종소리가 들린다. 거꾸로 들린다.'),
    either(say('mage', '저기 위에…… 다들 거꾸로 서 있어요!', 'surprise'), say('rogue', '우리가 거꾸로 선 걸지도 모름.', 'smile')),
  ],
  props: { bell: { count: 1, shade: [1, 1] }, drum: { count: 1, shade: [1, 1] }, cloud: { count: 1, shade: [1, 1] }, log: { count: 2, shade: [1, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 24 } }, tiles: { count: 2, shade: [1, 0] } },
  seat: { shade: [2, 3], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['fruitbat', 'windfish'], ['woodfish', 'bellrat'], ['windfish', 'windfish'], ['fruitbat', 'bellrat'], ['woodfish', 'fruitbat', 'bellrat'], ['windfish', 'fruitbat', 'bellrat'], ['woodfish', 'windfish', 'bellrat']] },
  mobs: {
    fruitbat: {
      name: '과일박쥐', level: 22, role: 'swift', spd: 18, row: 0, strike: 'bash', stances: { normal: 5, first: 2 }, skills: { persimmon: 0.6 }, trait: { id: 'cling' }, bane: [{ ice: 1.4 }], drop: { meat: 0.25 },
      lore: ['까치밥은 하나만 남긴다. 하나는 양심이라고 한다.', '거꾸로 매달려 홍시를 던진다. 가까운 공격이 닿지 않으니 멀리서 맞혀 떨어뜨린다.'],
    },
    bellrat: {
      name: '종지기 쥐', level: 22, role: 'back', spd: 12, row: 1, strike: 'bash', stances: { normal: 1 }, windup: { skill: 'tollbell', chance: 0.6, hint: '종을 치려 한다' }, bane: [{ bolt: 1.3 }], drop: { wine: 0.2 },
      lore: ['솜으로 귀를 막았다. 그래서 종이 멎은 줄을 모른다.', '통나무를 당기면 다음 턴에 종을 친다. 종이 울리면 곁의 적이 모두 한 번 더 때린다. 그 전에 끊거나 잡는다.'],
    },
    woodfish: {
      name: '목어', level: 23, role: 'stout', def: 10, spd: 10, row: 0, gait: 'fly', strike: 'bash', stances: { normal: 5, assault: 2 }, skills: { bodyknock: 0.4 }, trait: { id: 'chime' }, bane: [{ fire: 1.4 }], drop: { wine: 0.15 },
      lore: ['스물여섯 해 동안 눈을 감지 못했다. 졸지 말라고 만든 것이라 그렇다.', '두드릴 때마다 때린 사람의 마력이 찬다. 마력이 모자랄 때까지 남겨 두어도 좋다.'],
    },
    windfish: {
      name: '풍경붕어', level: 22, role: 'plain', def: 6, spd: 15, evade: 0.05, row: 0, gait: 'fly', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { chimewind: 0.4 }, trait: { id: 'glide' }, bane: [{ bolt: 1.4 }], drop: { wine: 0.12 },
      lore: ['처마 끝에서 떨어졌다. 그래도 바람이 불면 출근한다.', '맞을 때마다 앞줄과 뒷줄을 오간다. 앞에 내려왔을 때 가까이서 친다.'],
    },
  },
  king: 'batlord',
  lord: {
    name: '박쥐 대감', title: '이긴 쪽의 잔치에만 가는', level: 24, hp: 7.2, atk: 2.3, def: 6, spd: 17, exp: 38, gait: 'fly', stances: { normal: 5, first: 2 }, bane: [{ bolt: 1.2 }, { ice: 1.2 }],
    rule: { kind: 'turncoat', favors: 0.5, flips: 3, dizzy: 2, down: '두 탈이 엉켰다', sides: [{ furclaw: 0.35, stompwave: 0.25 }, { beakdart: 0.35, featherstorm: 0.25 }], says: ['앞줄 편이다', '뒷줄 편이다'], moves: { beakdart: 0.4 } },
    lore: ['새의 잔치에는 날개를 펴고, 짐승의 잔치에는 날개를 접고 간다.', '더 아프게 때린 줄에 붙어, 다음 턴에는 그 줄의 공격이 절반만 듣는다. 앞줄과 뒷줄이 번갈아 때려 세 번 갈아타게 하면 고꾸라진다.'],
    before: [
      say('batlord', '아이고, 오셨습니까! 저야 처음부터 여러분 편이지요!'),
      either(say('rogue', '방금 저쪽에도 똑같이 말함.'), say('mage', '아까 저쪽에서도 그러셨잖아요.', 'surprise')),
      say('batlord', '날개가 있으니 새요, 털이 있으니 짐승이라. 편한 쪽이 제 편이지요.'),
      say('batlord', '자, 어느 쪽이 이기십니까? 먼저 보고 붙겠습니다!'),
    ],
    after: [
      say('batlord', '이쪽도 저쪽도 아니 되면, 저는 어디로 갑니까.', 'lonely'),
      either(say('rogue', '그냥 여기 있으면 됨. 박쥐 편 하면 됨.', 'smile'), say('mage', '박쥐 편도 있잖아요. 여기 많이 계세요!', 'smile')),
      say('batlord', '……잔치에 가 봐도 제 자리는 늘 문간이었습니다.', 'lonely'),
      tell('들보에 매달린 박쥐들이 한 자리를 비켜 준다. 거꾸로 앉는 상석이다.'),
      say('batlord', '이 부채는 양면입니다. 좋은 쪽만 보고 부치십시오.'),
    ],
  },
  skills: {
    persimmon: { name: '홍시 던지기', fx: 'splat', reach: 'any', power: 1.05, gives: { status: 'frost', turns: 1, chance: 0.3 } },
    tollbell: { name: '종 울리기', fx: 'belltoll', reach: 'self', power: 0, rallies: 0.8 },
    bodyknock: { name: '몸통으로 받기', fx: 'woodknock', reach: 'near', power: 1.4 },
    chimewind: { name: '바람 일으키기', fx: 'gust', reach: 'front', power: 0.9 },
    furclaw: { name: '짐승 탈의 발톱', fx: 'claw', reach: 'near', power: 1.55 },
    stompwave: { name: '발 굴러 울리기', fx: 'quake', reach: 'front', power: 1 },
    beakdart: { name: '새 탈의 부리', fx: 'vital', reach: 'any', power: 1.45 },
    featherstorm: { name: '두 얼굴 바람', fx: 'twofaces', reach: 'all', power: 0.9 },
  },
  charm: 'twofacefan',
  gift: { name: '두 얼굴 부채', spans: 0.1, desc: '가까이서 치는 공격이 뒷줄까지 닿는다. 대신 뒷줄에는 {spans%} 약하다.' },
  plea: { title: '아침이 아홉 번입니다', who: '새벽예불', day: '2006.5.5', text: '누가 아무 때나 종을 칩니다. 종지기 쥐 다섯 마리만 재워 주세요.', mob: 'bellrat', n: 5, reward: { coins: 660, items: { wine: 3 } }, thanks: '이제 아침은 한 번입니다. 그래도 졸립니다.' },
};

const lanternyard: DenDef<'lanternyard'> = {
  name: '연등 마당', land: 'haunt', advise: 23, shape: 'open',
  enter: [
    tell('연등 마당. 연등이 하늘을 덮었다. 소원은 남고 이름은 지워졌다.'),
    either(say('mage', '저도 하나 달래요! 소원은 비밀이에요.', 'smile'), say('rogue', '소원 적으면 누가 봄? 난 안 적음.')),
  ],
  props: { pagoda: { count: 1, shade: [1, 2] }, stonelamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 34 } }, lotus: { count: 3, moves: { order: [0, 1, 2, 1], fps: 3 }, light: { up: 12 } }, rope: { count: 2, shade: [1, 0] }, basin: { count: 1 }, stool: { count: 1 } },
  seat: { shade: [2, 4], back: 1 }, scatter: 26,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['kaloula', 'kaloula'], ['stonelion', 'lotuslamp'], ['stoneturtle', 'kaloula'], ['stonelion', 'stoneturtle'], ['kaloula', 'kaloula', 'lotuslamp'], ['stoneturtle', 'kaloula', 'lotuslamp'], ['stonelion', 'stoneturtle', 'lotuslamp']] },
  mobs: {
    lotuslamp: {
      name: '연등아기', level: 23, role: 'back', spd: 13, row: 1, gait: 'hop', strike: 'fire', stances: { normal: 5, guard: 2 }, skills: { bloomlight: 0.4 }, trait: { id: 'vigil' }, bane: [{ ice: 1.6 }], drop: { talisman: 0.12 },
      lore: ['소원을 하나씩 품고 있다. 무거워서 자주 앉는다.', '등불이 켜진 동안에는 곁의 적이 쓰러지지 않는다. 등불부터 끄거나 얼린다.'],
    },
    kaloula: {
      name: '맹꽁이', level: 23, role: 'plain', def: 4, spd: 12, row: 0, gait: 'hop', strike: 'bash', stances: { assault: 1, guard: 1 }, skills: { bellyram: 0.3 }, trait: { id: 'seesaw' }, bane: [{ bolt: 1.3 }], drop: { meat: 0.2 },
      lore: ['한 마리는 맹, 한 마리는 꽁 한다. 혼자서는 제 이름도 다 못 부른다.', '한 턴은 맹공, 한 턴은 수비다. 둘이면 엇갈린다. 맹공인 쪽을 친다.'],
    },
    stonelion: {
      name: '돌사자', level: 23, role: 'heavy', def: 20, spd: 5, row: 0, strike: 'bash', stances: { normal: 1 }, skills: { pawpress: 0.5 }, trait: { id: 'queue', last: true }, bane: [{ ice: 1.3 }], drop: { meat: 0.2 },
      lore: ['탑을 이고 있다가 허리가 아파 마실을 나왔다. 탑은 셋이서 이고 있다.', '맨 나중에 움직인 사람을 문다. 누가 맨 뒤에 설지 자세로 정한다.'],
    },
    stoneturtle: {
      name: '돌거북', level: 23, role: 'stout', def: 24, spd: 4, row: 0, gait: 'slide', strike: 'bite', stances: { normal: 1 }, skills: { stretchbite: 0.5 }, trait: { id: 'queue', last: false }, bane: [{ bolt: 1.3 }], drop: { wine: 0.15 },
      lore: ['비석을 지고 있지만 글은 못 읽는다. 누가 읽어 주면 좋아한다.', '맨 먼저 움직인 사람을 문다. 누가 맨 앞에 설지 자세로 정한다.'],
    },
  },
  king: 'haetae',
  lord: {
    name: '탑지기 해태', title: '새치기를 본 적이 없는', level: 24, hp: 7, atk: 1.95, def: 14, spd: 11, exp: 38, strike: 'bash', stances: { normal: 1 }, bane: [{ bolt: 1.2 }],
    rule: { kind: 'queue', charge: 'hornrush', says: ['맨 앞을 받는다', '맨 뒤를 받는다'], stuck: 2, down: '뿔이 박혔다', moves: { hornrush: 0.75, ropeflick: 0.2 } },
    lore: ['탑을 도는 줄을 세운다. 맨 앞은 새치기, 맨 뒤는 늑장이라 한다.', '맨 먼저 움직인 사람과 맨 나중에 움직인 사람을 번갈아 들이받는다. 숨거나 무적인 사람을 그 자리에 세우면 뿔이 박힌다.'],
    before: [
      say('haetae', '거기! 줄을 서라! 한 줄이다!'),
      either(say('rogue', '넷밖에 없는데 줄을 왜 섬.', 'surprise'), say('mage', '저희 넷뿐인데요?', 'surprise')),
      say('haetae', '넷이면 맨 앞과 맨 뒤가 있다! 앞은 새치기, 뒤는 늑장이다!'),
      say('haetae', '번갈아 들이받아 주마! 가운데 둘은 잘 서 있어라!'),
    ],
    after: [
      say('haetae', '뿔이, 뿔이 빠졌다! 줄은, 줄은 그대로인가!'),
      either(say('rogue', '우리 지금 줄 맞춰 서 있음.', 'smile'), say('mage', '보세요, 저희 나란히 섰어요!', 'smile')),
      say('haetae', '……반듯하다. 스물여섯 해 만에 본다. 이렇게 반듯한 줄은.', 'proud'),
      tell('탑을 돌던 발자국 위를 다 같이 한 바퀴 돈다. 아무도 앞지르지 않는다.'),
      say('haetae', '염주를 주마. 하나씩 세면 차례가 온다. 반드시 온다.', 'proud'),
    ],
  },
  skills: {
    bloomlight: { name: '꽃빛 뿜기', fx: 'lotusglow', reach: 'any', power: 0.9, gives: { status: 'sooty', turns: 1, chance: 0.4 } },
    bellyram: { name: '배치기', fx: 'slam', reach: 'near', power: 1.35 },
    pawpress: { name: '돌 앞발로 누르기', fx: 'stonecrack', reach: 'any', power: 1.45 },
    stretchbite: { name: '목 뻗어 물기', fx: 'stonecrack', reach: 'any', power: 1.45 },
    hornrush: { name: '외뿔로 들이받기', fx: 'horncharge', reach: 'any', power: 1.8 },
    ropeflick: { name: '금줄 튕기기', fx: 'stonecrack', reach: 'front', power: 1 },
  },
  charm: 'beads',
  gift: { name: '염주', hastes: 1, desc: '두 턴 이상 기다려야 하는 기술이 {hastes}턴 일찍 돌아온다' },
  plea: { title: '소원을 따라 불러요', who: '소원세개째', day: '2007.5.24', text: '맹꽁이가 연등에 적은 소원을 외치고 다닙니다. 다섯 마리만 조용히 시켜 주세요.', mob: 'kaloula', n: 5, reward: { coins: 680, items: { meat: 4 } }, thanks: '제 소원이 조용한 밤이었습니다. 이루어졌네요.' },
};

const shrine: DenDef<'shrine'> = {
  name: '산신각', land: 'haunt', advise: 23, shape: 'cave',
  enter: [
    tell('산신각. 벽에 걸린 큰 그림이 비어 있다. 소나무와 까치만 남았다.'),
    either(say('mage', '그림에 구멍이…… 호랑이 모양이에요.', 'surprise'), say('rogue', '나간 거임. 안에서 열고 나감.', 'surprise')),
  ],
  props: { candles: { count: 3, shade: [0, 1], moves: { order: [0, 1, 2, 1], fps: 4 }, light: { up: 24 } }, incense: { count: 1, shade: [0, 1] }, cakes: { count: 2, shade: [1, 0] }, masks: { count: 1, shade: [1, 1] }, bundle: { count: 2 }, screen: { count: 1, shade: [1, 1] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['talismoth', 'candlesnail'], ['papermagpie', 'driedfish'], ['candlesnail', 'candlesnail'], ['papermagpie', 'talismoth'], ['driedfish', 'candlesnail', 'talismoth'], ['driedfish', 'papermagpie', 'talismoth'], ['papermagpie', 'papermagpie', 'driedfish']] },
  mobs: {
    talismoth: {
      name: '부적나비', level: 23, role: 'back', spd: 17, evade: 0.06, row: 1, gait: 'fly', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { sealbrow: 0.55 }, bane: [{ fire: 1.5 }], drop: { talisman: 0.25 },
      lore: ['부적 두 장이 날개가 되었다. 무엇을 막는 부적이었는지는 잊었다.', '이마에 붙으면 기술을 쓰지 못한다. 한 턴 쉬거나 씻어 내면 떨어진다.'],
    },
    candlesnail: {
      name: '촛농달팽이', level: 23, role: 'stout', def: 8, spd: 6, row: 0, gait: 'slide', strike: 'fire', stances: { normal: 5, assault: 2 }, skills: { hotwax: 0.4 }, trait: { id: 'melt' }, bane: [{ fire: 0.6, ice: 1.4 }], drop: { wine: 0.15 },
      lore: ['집에 불이 났는데 따뜻해서 좋다고 한다.', '턴마다 녹으면서 더 아프게 때린다. 얼른 잡거나, 막으면서 다 녹기를 기다린다.'],
    },
    papermagpie: {
      name: '그림 까치', level: 24, role: 'plain', spd: 19, evade: 0.05, row: 0, gait: 'fly', strike: 'slash', stances: { normal: 4, first: 3 }, skills: { foldcut: 0.4 }, trait: { id: 'paper' }, bane: [{ fire: 1.5, ice: 1.2, bolt: 1.2, venom: 1.2 }], drop: { wine: 0.15 },
      lore: ['그림에서 저만 걸어 나왔다. 호랑이에게는 곧 온다고 했다.', '종이라서 맨손과 칼은 절반만 든다. 불과 얼음, 번개와 독이 잘 듣는다.'],
    },
    driedfish: {
      name: '액막이 북어', level: 23, role: 'stout', def: 14, spd: 8, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 3 }, skills: { bodyslap: 0.4 }, trait: { id: 'scapegoat' }, bane: [{ fire: 1.3 }], drop: { meat: 0.3 },
      lore: ['문 위에 스물여섯 해를 매달려 있었다. 나쁜 것은 다 봤다고 한다.', '서 있는 동안 곁의 적에게 나쁜 상태가 걸리지 않는다. 걸 것이 있으면 먼저 잡는다.'],
    },
  },
  king: 'cursetiger',
  lord: {
    name: '저주에 걸린 호랑이', title: '빈 그림에서 걸어 나온', level: 25, hp: 6.4, atk: 1.15, def: 10, spd: 14, exp: 40, stances: { normal: 5, assault: 2 }, bane: [{ bolt: 1.2 }],
    rule: { kind: 'hex', layers: 8, heavier: 0.07, backlash: 0.015, sane: 2, down: '제정신이 들었다', moves: { cakefling: 0.3, maskroar: 0.25, crouchclaw: 0.25 } },
    lore: ['그림에서 나오다 누가 버린 저주를 밟았다. 여덟 겹이나.', '때린 사람에게 저주가 한 겹씩 옮는다. 세 겹이면 홀린다. 넷이 나눠 모두 덜어 내면 제정신이 든다. 쉬거나 정화하면 저주가 되돌아가 왕이 다친다.'],
    before: [
      say('cursetiger', '떡…… 하나 주면…… 안 잡아먹지…….'),
      either(say('rogue', '떡 없음. 아까 다 먹음.', 'surprise'), say('mage', '어, 그거 옛날이야기에 나오는……!', 'surprise')),
      say('cursetiger', '……내가 한 말이 아니다. 이 탈이, 부적이 멋대로…….'),
      say('cursetiger', '여덟 겹이다. 나눠 지든지, 모두 지든지. 골라라!'),
    ],
    after: [
      say('cursetiger', '……여기가 어디냐. 발이 땅에 닿는구나.', 'sane'),
      either(say('rogue', '산신각임. 그림에서 나온 거임.', 'smile'), say('mage', '산신각이에요. 그림에서 나오셨어요.', 'smile')),
      say('cursetiger', '까치는? 곧 온다기에 따라 나온 것인데.', 'sane'),
      tell('까치가 어깨에 앉는다. 둘은 빈 그림 앞에 나란히 앉아 떡을 먹는다.'),
      say('cursetiger', '돌아가는 건 나중에 하마. 밖이 이렇게 넓은 줄 몰랐다.', 'sane'),
    ],
  },
  skills: {
    sealbrow: { name: '이마에 붙기', fx: 'talisman', reach: 'any', power: 0.6, gives: { status: 'sealed', turns: 2, chance: 0.85 } },
    hotwax: { name: '촛농 튀기기', fx: 'waxdrop', reach: 'any', power: 0.95, gives: { status: 'burn', turns: 2, chance: 0.5 } },
    foldcut: { name: '접었다 펴며 베기', fx: 'papercut', reach: 'near', power: 1.4 },
    bodyslap: { name: '온몸으로 후려치기', fx: 'bash', reach: 'near', power: 1.3 },
    cakefling: { name: '떡 던지기', fx: 'ricecakes', reach: 'any', power: 1.5 },
    maskroar: { name: '탈 속의 울음', fx: 'hexburst', reach: 'front', power: 1, gives: { status: 'fear', turns: 1, chance: 0.35 } },
    crouchclaw: { name: '엎드려 할퀴기', fx: 'claw', reach: 'near', power: 1.6 },
  },
  charm: 'torntalisman',
  gift: { name: '떼어 낸 부적', mirrors: true, desc: '적의 기술로 나쁜 상태에 걸리면 그 적도 함께 걸린다. 빈손, 부고, 빈대, 봉인, 졸음, 어지럼, 물림, 끌려 나옴은 되돌리지 못한다.' },
  plea: { title: '문 위가 허전합니다', who: '새집장만', day: '2005.2.4', text: '북어를 걸어 두면 다음 날 걸어 나갑니다. 다섯 마리만 붙잡아 주세요.', mob: 'driedfish', n: 5, reward: { coins: 700, items: { talisman: 2 } }, thanks: '이번에는 두 번 묶었습니다. 국은 안 끓이겠습니다.' },
};

export const HAUNT = { graveyard, oldhouse, silkhouse, belltower, lanternyard, shrine };
