import { either, say, tell } from '../story/step';
import type { DenDef } from './def';

// 반달 고개에 딸린 곁 사냥터 여섯 곳. 재주 하나씩을 겨루러 고개로 모여든 것들이다

const owlwood: DenDef<'owlwood'> = {
  name: '올빼미 숲', land: 'goblin', advise: 18, shape: 'wood',
  enter: [
    tell('올빼미 숲. 나무마다 눈이 달려 있다. 모두 이쪽을 보고 있다.'),
    either(say('warrior', '눈싸움이면 안 져. ……졌다.', 'laugh'), say('taoist', '밤참을 고르는 눈입니다. 저는 질기다고 전해 주십시오.')),
  ],
  props: { perch: { count: 2, shade: [0, 1] }, lantern: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 18 } }, log: { count: 1, shade: [0, 1] }, hollow: { count: 2, shade: [0, 1] }, pool: { count: 2 }, gong: { count: 1, shade: [0, 1] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 16,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['owl', 'flyingsq'], ['wildcat', 'scops'], ['flyingsq', 'flyingsq'], ['owl', 'scops'], ['wildcat', 'flyingsq', 'scops'], ['owl', 'wildcat', 'scops'], ['wildcat', 'wildcat', 'flyingsq']] },
  mobs: {
    owl: {
      name: '올빼미', level: 18, role: 'plain', spd: 12, row: 0, stances: { normal: 5, guard: 2 }, skills: { nightgrip: 0.4 }, trait: { id: 'seer' }, bane: [{ bolt: 1.3 }], drop: { meat: 0.15 },
      lore: ['순찰 일지에는 밤마다 이상 없음이라고 적혀 있다. 글씨는 졸고 있다.', '숨어도 찾아내고, 호령해도 끌려오지 않는다. 먼저 잡는다.'],
    },
    scops: {
      name: '소쩍새', level: 18, role: 'back', spd: 14, row: 1, strike: 'bash', stances: { normal: 5, first: 2 }, skills: { ladlescoop: 0.55 }, bane: [{ ice: 1.3 }], drop: { wine: 0.2 },
      lore: ['솥이 적다고 밤새 운다. 솥은 그대로인데 배가 커졌다.', '국자로 마력을 떠먹는다. 기술을 아껴 둔 사람이 있으면 먼저 잡는다.'],
    },
    wildcat: {
      name: '삵', level: 19, role: 'plain', spd: 18, evade: 0.06, row: 0, stances: { normal: 4, assault: 3 }, skills: { bushclaw: 0.25 }, trait: { id: 'lurk', hint: '바스락거린다', pounce: 'bushclaw', leaps: '덤불을 박차고 튀어나왔다!' }, bane: [{ fire: 1.3 }], drop: { meat: 0.15 },
      lore: ['숨바꼭질에서 진 적이 없다. 다들 찾다가 집에 갔다.', '덤불인 척하는 동안은 따로 겨눌 수 없다. 첫 턴은 막고, 튀어나온 뒤에 친다.'],
    },
    flyingsq: {
      name: '날다람쥐', level: 18, role: 'swift', spd: 20, evade: 0.08, row: 0, gait: 'fly', strike: 'bash', stances: { normal: 4, first: 3 }, skills: { blanketdrop: 0.4 }, trait: { id: 'glide' }, bane: [{ bolt: 1.3 }], drop: { acorn: 0.6 },
      lore: ['이불을 두르면 난다고 믿는다. 그래서 난다.', '맞을 때마다 앞줄과 뒷줄을 오간다. 앞에 내려왔을 때 가까이서 친다.'],
    },
  },
  king: 'eagleowl',
  lord: {
    name: '수리부엉이', title: '천 밤을 뜬눈으로 새운', level: 19, hp: 6.4, atk: 1.55, def: 8, spd: 13, exp: 28, gait: 'fly', stances: { normal: 5, first: 1 }, bane: [{ bolt: 1.2 }],
    rule: { kind: 'moon', every: 4, bright: 1.5, dim: 0.5, swoops: { moonpounce: 0.55, gongstrike: 0.25 }, hint: '달이 가려졌다', clouds: '구름이 달을 가렸다. 이번 턴에는 아무도 비치지 않는다.', moves: { cloudwing: 0.9 } },
    lore: ['자는 법을 잊었다. 선물로 받은 베개만 열두 개다.', '달빛이 한 사람씩 비춘다. 왕은 그 사람만 노리고, 그 사람만 왕을 또렷이 보고 때린다. 비친 사람이 막을지 때릴지부터 고른다.'],
    before: [
      say('eagleowl', '누구냐. 천 밤 동안 아무도 이 숲을 지나지 못했다.'),
      either(say('warrior', '우리 방금 지나왔는데?', 'surprise'), say('taoist', '방금 지나왔습니다만.', 'surprise')),
      say('eagleowl', '……잠깐 졸았나. 아니다. 졸지 않았다.', 'sleepy'),
      say('eagleowl', '달이 비추는 녀석부터다. 어둠 속에 있어도 차례는 온다.'),
    ],
    after: [
      say('eagleowl', '……눈이 감긴다. 이러면 안 되는데.', 'sleepy'),
      either(say('warrior', '자. 망은 우리가 볼게.', 'smile'), say('taoist', '주무십시오. 해 뜰 때까지 저희가 보겠습니다.', 'smile')),
      say('eagleowl', '……천 밤 만에 듣는 말이군. 오 분만이다. 딱 오 분만.', 'sleepy'),
      tell('수리부엉이가 선 채로 코를 곤다. 숲의 눈들이 하나씩 감긴다.'),
      say('eagleowl', '음냐…… 이건 가져가라. 나 대신 뜨고 있어라.', 'sleepy'),
    ],
  },
  skills: {
    nightgrip: { name: '소리 없이 움켜쥐기', fx: 'talon', reach: 'near', power: 1.35 },
    ladlescoop: { name: '국자로 푹 뜨기', fx: 'ladle', reach: 'any', power: 0.8, sips: 0.18 },
    bushclaw: { name: '덤불에서 덮치기', fx: 'claw', reach: 'near', power: 1.7 },
    blanketdrop: { name: '이불째 덮치기', fx: 'bash', reach: 'near', power: 1.15, gives: { status: 'frost', turns: 1, chance: 0.6 } },
    moonpounce: { name: '달빛 타고 덮치기', fx: 'talon', reach: 'any', power: 1.7 },
    gongstrike: { name: '초승달 징 치기', fx: 'songring', reach: 'any', power: 1.15, gives: { status: 'fear', turns: 1, chance: 0.6 } },
    cloudwing: { name: '날개로 달 가리기', fx: 'gust', reach: 'all', power: 0.7 },
  },
  charm: 'owleye',
  gift: { name: '부엉이 눈', trues: true, desc: '공격이 빗나가지 않고, 가려진 예고까지 보인다' },
  plea: { title: '창밖에서 누가 저를 세요', who: '양세는중', day: '2004.12.2', text: '잠이 안 와 양을 세는데 밖에서 누가 저를 세고 있어요. 올빼미 다섯 마리만 재워 주세요.', mob: 'owl', n: 5, reward: { coins: 500, items: { wine: 3 } }, thanks: '푹 잤습니다. 그런데 양이 한 마리 모자랍니다.' },
};

const badgerden: DenDef<'badgerden'> = {
  name: '오소리 굴', land: 'goblin', advise: 18, shape: 'cave',
  enter: [
    tell('오소리 굴. 벽마다 남의 물건이 걸렸다. 꼬리표에는 곧 찾아감이라고 적혀 있다.'),
    either(say('warrior', '어? 저거 내 투구 같은데. 나도 맡겼나?', 'surprise'), say('taoist', '이자가 하루에 두 배랍니다. 그 줄만 글씨가 작군요.')),
  ],
  props: { shelf: { count: 2, shade: [1, 1] }, scale: { count: 1, shade: [0, 1] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 20 } }, pile: { count: 2, shade: [1, 0] }, chest: { count: 1 }, desk: { count: 1, shade: [1, 0] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['shrew', 'shrew', 'shrew'], ['marten', 'marten'], ['badger', 'weasel'], ['shrew', 'shrew', 'weasel'], ['badger', 'marten', 'marten'], ['badger', 'weasel', 'shrew', 'shrew'], ['shrew', 'shrew', 'shrew', 'shrew']] },
  mobs: {
    badger: {
      name: '오소리', level: 18, role: 'heavy', def: 14, spd: 7, row: 0, strike: 'bash', stances: { guard: 5, normal: 3 }, skills: { barpush: 0.4 }, trait: { id: 'guard' }, bane: [{ fire: 1.3 }], drop: { meat: 0.15 },
      lore: ['빗장을 안고 잔다. 그래서 문은 늘 열려 있다.', '빗장으로 뒷줄을 가린다. 먼저 잡거나 마비시킨다.'],
    },
    weasel: {
      name: '족제비', level: 18, role: 'swift', spd: 21, evade: 0.08, row: 1, strike: 'bash', stances: { normal: 4, first: 4 }, trait: { id: 'filch', snatch: 'sleevegrab' }, bane: [{ ice: 1.3 }],
      lore: ['소매 속에 숟가락이 열두 벌이다. 제 것은 하나도 없다.', '가방에서 물건 하나를 훔치고 두 턴 뒤 달아난다. 그 전에 잡으면 두 개로 돌려받는다.'],
    },
    marten: {
      name: '담비', level: 19, role: 'plain', spd: 16, evade: 0.05, row: 0, strike: 'bash', stances: { normal: 5, first: 2 }, skills: { somersault: 0.4 }, trait: { id: 'twin' }, bane: [{ bolt: 1.3 }], drop: { wine: 0.12 },
      lore: ['짝 없이는 줄에 오르지 않는다. 떨어지면 받아 줄 이가 없어서다.', '둘이 함께 서 있으면 덜 다치고, 하나가 쓰러지면 나머지가 성을 낸다. 고르게 깎아 함께 쓰러뜨린다.'],
    },
    shrew: {
      name: '땃쥐', level: 18, role: 'throng', spd: 15, row: 0, strike: 'bite', stances: { normal: 1 }, trait: { id: 'train' }, bane: [{ fire: 1.3 }], drop: { meat: 0.1 },
      lore: ['맨 앞이 길을 잘못 들면 모두 잘못 든다. 자주 그런다.', '앞의 것이 문 사람을 줄줄이 따라 문다. 맨 앞을 잡으면 뒤가 걸려 넘어진다.'],
    },
  },
  king: 'weaselking',
  lord: {
    name: '족제비 대감', title: '빌려준 것은 잊지 않는', level: 19, hp: 6.7, atk: 2.2, def: 8, spd: 16, exp: 28, strike: 'bash', stances: { normal: 5, first: 2, guard: 1 }, bane: [{ ice: 1.2 }],
    rule: { kind: 'robber', grab: 'longarm', copies: { blow: 'stolenblow', mend: 'stolencure', other: 'stolenboost' }, drop: 0.15, says: { watch: '손놀림을 엿본다', grab: '훔치려 한다' }, moves: { weightblow: 0.4 } },
    lore: ['방 안 가득 남의 물건이다. 제 것은 빚뿐이다.', '눈여겨본 사람의 기술을 훔쳐 제가 쓴다. 눈길을 받은 사람은 가벼운 수로 넘긴다. 빼앗겼으면 한꺼번에 몰아쳐 떨어뜨리게 한다.'],
    before: [
      say('weaselking', '어서 오게. 맡길 것이 있나? 없으면 만들어 주지.'),
      either(say('warrior', '맡길 건 주먹뿐인데.', 'laugh'), say('taoist', '가진 것은 빈 잔뿐입니다.', 'smile')),
      say('weaselking', '재주가 좋아 보이는군. 얼마면 되겠나? 공짜? 고맙네!'),
      say('weaselking', '내 저울은 언제나 내 쪽으로 기운다네. 자, 달아 볼까!'),
    ],
    after: [
      say('weaselking', '아이고, 잠깐! 이건 내 것이 맞는데, 아마 맞는데!', 'caught'),
      either(say('warrior', '꼬리표에 남의 이름이 적혀 있잖아.', 'laugh'), say('taoist', '꼬리표마다 임자의 이름이 적혀 있습니다.')),
      say('weaselking', '……돌려주면 될 것 아닌가. 이자는 안 받겠네.', 'caught'),
      tell('굴 앞에 긴 줄이 선다. 저마다 제 물건을 안고 돌아간다.'),
      say('weaselking', '방이 이렇게 넓었나. 이 빚 문서는 자네가 갖게.', 'caught'),
    ],
  },
  skills: {
    barpush: { name: '빗장으로 밀치기', fx: 'bash', reach: 'near', power: 1.35 },
    sleevegrab: { name: '소매로 훑기', fx: 'snatch', reach: 'any', power: 0.7, steals: true },
    somersault: { name: '공중제비 차기', fx: 'bash', reach: 'near', power: 1.35 },
    weightblow: { name: '저울추로 내리치기', fx: 'slam', reach: 'near', power: 1.5 },
    longarm: { name: '긴 팔로 낚아채기', fx: 'snatch', reach: 'any', power: 0.6 },
    stolenblow: { name: '훔친 기술로 치기', fx: 'taegeuk', reach: 'any', power: 2.1 },
    stolencure: { name: '훔친 기술로 낫기', fx: 'heal', reach: 'self', power: 0, heal: 0.07 },
    stolenboost: { name: '훔친 기술로 기운 내기', fx: 'mpup', reach: 'self', power: 0, gives: { status: 'might', turns: 2, chance: 1 } },
  },
  charm: 'debtpaper',
  gift: { name: '빚 문서', owes: { fee: 12, times: 2 }, desc: '쓰러질 공격을 돈으로 막는다. 레벨의 {owes.fee}배를 치르고, 한 싸움에 {owes.times}번까지다.' },
  plea: { title: '숟가락이 없어졌어요', who: '국에밥말아', day: '2003.8.21', text: '젓가락으로 국을 먹은 지 사흘째입니다. 족제비 다섯 마리만 털어 주세요.', mob: 'weasel', n: 5, reward: { coins: 520, items: { meat: 4 } }, thanks: '숟가락이 스물두 개 돌아왔습니다. 잔치를 해야겠습니다.' },
};

const bamboo: DenDef<'bamboo'> = {
  name: '대숲', land: 'goblin', advise: 19, shape: 'wood',
  enter: [
    tell('대숲. 대나무가 먼저 베이고, 소리는 나중에 난다.'),
    either(say('warrior', '누가 벌써 지나갔네. 깔끔하게.', 'surprise'), say('taoist', '베인 자리가 거울 같습니다. 얼굴이 비치는군요.', 'surprise')),
  ],
  props: { dummy: { count: 2, shade: [0, 1] }, swords: { count: 1, shade: [0, 1] }, tea: { count: 1 }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 24 } }, fence: { count: 2, shade: [1, 0] }, bell: { count: 1, shade: [0, 1] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 16,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['shoot', 'shoot'], ['stickbug', 'shoot'], ['mantis', 'shoot'], ['stickbug', 'panda'], ['stalk', 'stickbug'], ['mantis', 'panda', 'shoot'], ['stalk', 'mantis', 'stickbug']] },
  mobs: {
    shoot: {
      name: '죽순', level: 19, role: 'larva', def: 4, spd: 8, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 1 }, trait: { id: 'hatch', turns: 3, into: 'stalk' }, bane: [{ fire: 1.5 }], drop: { meat: 0.15 },
      lore: ['날마다 키를 잰다. 눈금 막대도 함께 자라는 줄은 모른다.', '세 턴이 지나면 왕대로 자란다. 그 전에 꺾는다.'],
    },
    stickbug: {
      name: '대벌레', level: 19, role: 'plain', spd: 16, row: 1, strike: 'slash', stances: { normal: 4, first: 2 }, skills: { twigthrust: 0.3 }, trait: { id: 'lurk', hint: '가지가 떨린다', pounce: 'twigthrust', leaps: '가지인 척하다가 튀어나왔다!' }, bane: [{ fire: 1.4 }], drop: { wine: 0.12 },
      lore: ['너무 잘 숨어서 잔치에 와도 아무도 모른다. 조금 서운하다.', '첫 턴에는 가지인 척한다. 따로 겨눌 수 없으니 막거나, 모두를 때리는 기술로 들춰낸다.'],
    },
    mantis: {
      name: '사마귀', level: 20, role: 'plain', spd: 14, row: 0, strike: 'slash', stances: { normal: 4, first: 3 }, trait: { id: 'pierce' }, windup: { skill: 'crosscut', chance: 0.35 }, bane: [{ bolt: 1.3 }], drop: { wine: 0.15 },
      lore: ['낫을 벼르다 제 띠를 자주 벤다. 그래서 띠가 짧다.', '막아도 뚫는다. 두 낫을 들어 올리면 다음 턴에 크게 벤다. 그 전에 기를 끊는다.'],
    },
    panda: {
      name: '판다', level: 20, role: 'heavy', def: 8, spd: 6, row: 0, strike: 'bash', stances: { normal: 3, assault: 3 }, skills: { bellyroll: 0.5 }, trait: { id: 'lazy', hint: '댓잎을 먹는다', wakes: '찻잔을 엎고 눈이 뒤집혔다!', leaves: { item: 'meat', how: '먹던 떡을 두고 어슬렁어슬렁 떠났다' } }, bane: [{ ice: 1.3 }], drop: { meat: 0.5 },
      lore: ['멀리서 온 손님이다. 어디서 왔는지는 먹느라 말해 주지 않았다.', '건드리지 않으면 먹기만 한다. 나머지부터 잡으면 떡을 두고 떠난다. 모두를 때리는 기술은 아껴 둔다.'],
    },
    stalk: {
      name: '왕대', level: 20, role: 'heavy', def: 18, spd: 5, row: 0, gait: 'slide', strike: 'bash', stances: { guard: 4, normal: 4 }, skills: { stalkwhip: 0.4 }, trait: { id: 'guard' }, bane: [{ fire: 1.5 }], drop: { meat: 0.15 },
      lore: ['다 자랐다. 이제 잴 키가 없어 심심하다.', '앞을 막아 뒷줄을 가린다. 불에 잘 탄다.'],
    },
  },
  king: 'mantisking',
  lord: {
    name: '당랑 검객', title: '같은 칼에 두 번 베이지 않는', level: 20, hp: 6.7, atk: 1.95, def: 8, spd: 17, exp: 30, strike: 'slash', stances: { normal: 5, first: 3 }, bane: [{ bolt: 1.2 }],
    rule: { kind: 'duel', sways: 3, kneels: 2, down: '무릎을 꿇었다', riposte: 1.3, moves: { drawcut: 0.35, fourcut: 0.25 } },
    lore: ['이긴 사람의 칼을 모두 등에 꽂고 다닌다. 그래서 앉지를 못한다.', '지난 턴과 같은 수는 흘려 내고 되받아친다. 저마다 두 가지 수를 번갈아 쓴다. 세 턴을 새 수로만 몰아치면 무릎을 꿇는다.'],
    before: [
      say('mantisking', '……말은 필요 없소.'),
      either(say('warrior', '나도 말은 짧아. ……라고 말해 버렸네.', 'laugh'), say('taoist', '인사는 하고 시작하시지요.', 'smile')),
      say('mantisking', '……안녕하시오. 이제 뽑으시오.'),
      say('mantisking', '한 번 본 수는 다시 통하지 않소. 그대의 수는 몇 가지요?'),
    ],
    after: [
      say('mantisking', '……내가 읽지 못한 수가 있었다니.', 'bow'),
      either(say('warrior', '나도 뭘 할지 몰랐거든!', 'laugh'), say('taoist', '저희도 서로 무엇을 할지 몰랐습니다.', 'smile')),
      say('mantisking', '그렇군. 모르는 것은 읽을 수도 없지.', 'bow'),
      tell('당랑 검객이 등의 칼을 하나씩 뽑아 땅에 꽂는다. 허리가 펴진다.'),
      say('mantisking', '이제야 앉겠군. 이 낫은 그대가 쓰시오. 날마다 다르게.', 'bow'),
    ],
  },
  skills: {
    twigthrust: { name: '댓가지로 찌르기', fx: 'vital', reach: 'near', power: 1.6 },
    crosscut: { name: '두 낫으로 가르기', fx: 'scythe', reach: 'near', power: 2, brace: true },
    bellyroll: { name: '배로 깔아뭉개기', fx: 'slam', reach: 'near', power: 1.6 },
    stalkwhip: { name: '휘었다 튕기기', fx: 'bash', reach: 'near', power: 1.35 },
    drawcut: { name: '번개처럼 베기', fx: 'scythe', reach: 'any', power: 1.5 },
    fourcut: { name: '네 팔로 베기', fx: 'slash', reach: 'front', power: 1.05 },
  },
  charm: 'mantisscythe',
  gift: { name: '사마귀 낫', shifts: 0.15, desc: '지난 턴과 다른 자세를 잡으면 {shifts%} 더 아프게 때린다' },
  plea: { title: '죽순이 저를 캐려고 해요', who: '대나무밥집', day: '2005.4.23', text: '밥에 넣을 죽순을 캐러 갔다가 쫓겨 왔습니다. 여섯 뿌리만 부탁드려요.', mob: 'shoot', n: 6, reward: { coins: 520, items: { wine: 2, meat: 2 } }, thanks: '잘 받았습니다. 하나는 그새 자라서 문을 못 들어옵니다.' },
};

const pinepass: DenDef<'pinepass'> = {
  name: '솔바위 고개', land: 'goblin', advise: 19, shape: 'open',
  enter: [
    tell('솔바위 고개. 모래판 둘레로 둥근 바위들이 구경꾼처럼 앉아 있다.'),
    either(say('warrior', '씨름판이다! 샅바 있는 사람?', 'laugh'), say('taoist', '바위들이 앞자리를 다 맡아 놓았습니다.', 'smile')),
  ],
  props: { pine: { count: 3, shade: [1, 2] }, drum: { count: 1, shade: [0, 1] }, flag: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 3 } }, prize: { count: 1, shade: [0, 1] }, rope: { count: 2 }, torch: { count: 2, shade: [0, 1], moves: { order: [0, 1, 2], fps: 7 }, light: { up: 36 } } },
  seat: { shade: [2, 4], back: 1 }, scatter: 26,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['pinecone', 'pinecone', 'pinecat'], ['treesquirrel', 'pinecone'], ['woodpecker', 'pinecat'], ['woodpecker', 'pinecone'], ['treesquirrel', 'pinecat', 'pinecone'], ['woodpecker', 'treesquirrel', 'pinecone'], ['woodpecker', 'woodpecker', 'treesquirrel']] },
  mobs: {
    pinecat: {
      name: '송충이', level: 19, role: 'plain', spd: 9, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { needleflick: 0.45 }, trait: { id: 'rash' }, bane: [{ fire: 1.4 }], drop: { wine: 0.12 },
      lore: ['털옷이 철마다 다르다고 자랑한다. 네 벌 모두 같은 옷이다.', '가까이서 때리면 옻이 오른다. 멀리서 치는 기술을 쓴다.'],
    },
    pinecone: {
      name: '솔방울', level: 18, role: 'throng', spd: 10, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 4, assault: 3 }, trait: { id: 'tinder' }, bane: [{ fire: 1.5 }], drop: { acorn: 0.4 },
      lore: ['성미가 불같다. 불이 붙으면 정말로 그렇다.', '불을 붙이면 펑 터져서 곁의 적까지 다친다. 일부러 노린다.'],
    },
    treesquirrel: {
      name: '청설모', level: 19, role: 'back', spd: 17, evade: 0.05, row: 1, strike: 'slash', stances: { normal: 5, first: 2 }, skills: { slingshot: 0.5 }, bane: [{ ice: 1.3 }], drop: { acorn: 0.8 },
      lore: ['백발백중 명사수다. 무엇을 겨눴는지는 맞힌 다음에 말한다.', '솔방울을 쏘아 앞에 떨군다. 거기에 불을 붙이면 저도 다친다.'],
    },
    woodpecker: {
      name: '딱따구리', level: 19, role: 'plain', spd: 15, row: 0, strike: 'slash', stances: { normal: 5, first: 2 }, skills: { drumpeck: 0.35 }, trait: { id: 'peck' }, bane: [{ bolt: 1.3 }], drop: { meat: 0.12 },
      lore: ['바위에 이름을 새겨 준다. 세 글자가 넘으면 별명으로 새긴다.', '때릴 때마다 갑옷에 금이 가서 점점 아프다. 먼저 잡거나 정화로 메운다.'],
    },
  },
  king: 'hornking',
  lord: {
    name: '뿔장군', title: '모래판에서 등을 댄 적이 없는', level: 20, hp: 6.6, atk: 1.5, def: 14, spd: 8, exp: 30, strike: 'bash', stances: { normal: 5, assault: 2, guard: 1 }, bane: [{ ice: 1.2 }, { fire: 1.2, ice: 1.2 }],
    rule: { kind: 'shove', steps: 3, hold: 0.1, brace: 0.2, toss: 'ringout', hint: '모두 던지려 한다', flat: 2, down: '발버둥 친다', moves: { hornlift: 0.35, sandwave: 0.25 } },
    lore: ['뿔에 묶은 띠가 무거워 고개를 못 든다. 겸손하다는 소문이 났다.', '한 턴에 세게 몰아치면 한 걸음 물러나고, 모자라면 다가온다. 세 걸음 다가오면 모두 내던지고, 세 걸음 밀면 뒤집힌다.'],
    before: [
      say('hornking', '으랏차! 누가 모래판에 신을 신고 올라오나!'),
      either(say('warrior', '나! 벗을게! 양말도 벗어?', 'laugh'), say('taoist', '죄송합니다. 벗고 다시 올라오겠습니다.', 'smile')),
      say('hornking', '예의를 아는군! 마음에 든다! 그러니 던져 주마!'),
      say('hornking', '나는 한 걸음도 안 물러난다! 세 걸음까지는 봐준다!'),
    ],
    after: [
      say('hornking', '하, 하늘이 보인다! 누가 좀 일으켜 다오!', 'flip'),
      either(say('warrior', '하나, 둘, 셋! ……무거워!', 'surprise'), say('taoist', '모두 잡으시지요. 하나, 둘, 셋.')),
      tell('모두 매달려 뿔장군을 일으켜 세운다. 솔방울들이 박수를 친다.'),
      say('hornking', '하늘을 처음 봤다. 넓더구나! 그동안 땅만 봤지 뭐냐!'),
      say('hornking', '이 뿔은 내 첫 띠를 묶은 것이다. 가져가서 넘어져 봐라!'),
    ],
  },
  skills: {
    needleflick: { name: '털 날리기', fx: 'gust', reach: 'any', power: 0.85, gives: { status: 'poison', turns: 2, chance: 0.5 } },
    slingshot: { name: '새총 쏘기', fx: 'pinecones', reach: 'any', power: 1.05, drops: { mob: 'pinecone', most: 2 } },
    drumpeck: { name: '따다닥 쪼기', fx: 'chisel', reach: 'near', power: 1.3 },
    hornlift: { name: '뿔로 떠서 넘기기', fx: 'slam', reach: 'near', power: 1.5 },
    sandwave: { name: '모래 물결', fx: 'sandwave', reach: 'front', power: 0.95 },
    ringout: { name: '모래판 밖으로 던지기', fx: 'quake', reach: 'all', power: 1.7 },
  },
  charm: 'beetlehorn',
  gift: { name: '투구뿔', bores: 0.5, desc: '수비 자세와 껍데기가 막아 내는 몫을 {bores%} 뚫는다' },
  plea: { title: '모닥불이 화를 내요', who: '야영은처음', day: '2004.10.9', text: '솔방울을 넣었더니 펑펑 튑니다. 여섯 개만 잡아 주세요. 이제 안 넣을게요.', mob: 'pinecone', n: 6, reward: { coins: 540, items: { talisman: 1 } }, thanks: '이제 장작만 땝니다. 장작은 말이 없어서 좋습니다.' },
};

const cicadavale: DenDef<'cicadavale'> = {
  name: '매미 골', land: 'goblin', advise: 20, shape: 'wood',
  enter: [
    tell('매미 골. 한밤중인데 매미가 운다. 등불을 해로 알고 있다.'),
    either(say('warrior', '뭐라고? 안 들려! 아무 말도 안 했다고?', 'laugh'), say('taoist', '노래가 좋습니다. 다만 삼백 곡째입니다.', 'smile')),
  ],
  props: { husk: { count: 2, shade: [0, 1] }, drum: { count: 2 }, glory: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 1.4 } }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1, 2, 1], fps: 3 }, light: { up: 24 } }, mat: { count: 1, shade: [1, 0] }, stand: { count: 1, shade: [1, 1] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 16,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['nymph', 'mayfly'], ['cicada', 'katydid'], ['nymph', 'nymph', 'katydid'], ['mayfly', 'mayfly'], ['cicada', 'nymph', 'mayfly'], ['katydid', 'katydid', 'nymph'], ['cicada', 'katydid', 'mayfly']] },
  mobs: {
    nymph: {
      name: '매미 굼벵이', level: 19, role: 'larva', def: 6, spd: 7, row: 0, gait: 'slide', stances: { normal: 1 }, trait: { id: 'hatch', turns: 3, into: 'cicada' }, bane: [{ ice: 1.4 }], drop: { meat: 0.15 },
      lore: ['칠 년째 발성 연습 중이다. 첫 소리는 아직 아껴 두었다.', '세 턴이 지나면 매미가 되어 운다. 그 전에 잡는다.'],
    },
    cicada: {
      name: '매미', level: 20, role: 'plain', spd: 12, row: 1, gait: 'fly', strike: 'bash', stances: { normal: 5, assault: 2 }, skills: { trumpet: 0.4 }, trait: { id: 'din' }, bane: [{ ice: 1.4 }], drop: { wine: 0.15 },
      lore: ['한 곡만 더 하고 내려온다고 한다. 여름 내내 그 말을 했다.', '우는 동안 기세가 차지 않는다. 먼저 잡거나, 겁을 주거나 마비시켜 조용히 시킨다.'],
    },
    mayfly: {
      name: '하루살이', level: 20, role: 'swift', spd: 22, evade: 0.08, row: 0, gait: 'fly', strike: 'fire', stances: { assault: 3, first: 1 }, trait: { id: 'mayfly', skill: 'partypop', turns: 3 }, bane: [{ ice: 1.4 }], drop: { wine: 0.2 },
      lore: ['오늘이 생일이다. 내일은 없으니 선물은 오늘 받는다.', '아주 아프지만 세 턴이면 폭죽을 터뜨리고 진다. 얼른 잡아 얻을 것을 얻거나, 막으면서 보낸다.'],
    },
    katydid: {
      name: '여치', level: 20, role: 'back', spd: 14, row: 1, gait: 'hop', strike: 'slash', stances: { normal: 5, first: 2 }, skills: { fiddlecut: 0.4 }, trait: { id: 'choir' }, bane: [{ fire: 1.3 }], drop: { wine: 0.12 },
      lore: ['혼자서는 켜지 않는다. 틀려도 둘러댈 사람이 있어야 한다.', '우는 벌레가 둘 이상이면 턴마다 적이 모두 낫는다. 하나만 남기거나 겁을 주어 입을 다물게 한다.'],
    },
  },
  king: 'cicadaking',
  lord: {
    name: '매미 명창', title: '일곱 해를 땅속에서 목을 푼', level: 21, hp: 5.8, atk: 1.7, def: 8, spd: 12, exp: 32, gait: 'fly', strike: 'bash', stances: { normal: 1 }, bane: [{ ice: 1.2 }],
    rule: { kind: 'song', beats: [{ word: '덩', sfx: 'deong', stance: 'guard', moves: { highnote: 0.7 } }, { word: '쿵', sfx: 'kung', stance: 'assault', moves: { fanfold: 0.35 } }, { word: '덕', sfx: 'deok', stance: 'first', moves: { fanfold: 0.5 } }], joy: 3, trance: 2, down: '어깨춤을 춘다', louder: 0.12, most: 4, moves: {} },
    lore: ['일곱 해 목을 풀어 열흘을 노래한다. 앙코르는 사양하지 않는다.', '덩은 수비, 쿵은 맹공, 덕은 선공이다. 모두 맞추면 흥이 오르고, 세 번이면 춤추느라 빈틈투성이다. 아무도 안 맞추면 목청이 커진다.'],
    before: [
      say('cicadaking', '듣는 이가 이만하면 만석이로다! 자리에 앉거라!'),
      either(say('warrior', '표 안 샀는데?', 'surprise'), say('taoist', '앞자리입니까, 뒷자리입니까?', 'smile')),
      say('cicadaking', '표는 없다. 장단만 맞추면 된다. 틀리면 목청으로 갚으마!'),
      say('cicadaking', '덩! 하면 막고, 쿵! 하면 치고, 덕! 하면 나서라. 얼쑤!', 'joy'),
    ],
    after: [
      say('cicadaking', '얼씨구! 지고도 흥이 나니 이 무슨 조화냐!', 'joy'),
      either(say('warrior', '절씨구! 한 곡 더!', 'laugh'), say('taoist', '절씨구. 어깨가 절로 움직입니다.', 'smile')),
      say('cicadaking', '……한 곡 더? 먼저 청해 준 이는 그대들이 처음이로다.'),
      tell('매미 명창이 목을 가다듬는다. 한 곡은 동이 틀 때에야 끝난다.'),
      say('cicadaking', '이 북채를 가져가거라. 장단을 놓치지 말고!', 'joy'),
    ],
  },
  skills: {
    trumpet: { name: '나팔꽃 불기', fx: 'songring', reach: 'front', power: 0.8 },
    partypop: { name: '폭죽 터뜨리기', fx: 'firecracker', reach: 'all', power: 1.35 },
    fiddlecut: { name: '활로 긋기', fx: 'slash', reach: 'any', power: 1.15 },
    fanfold: { name: '합죽선으로 치기', fx: 'drumbeat', reach: 'near', power: 1.45 },
    highnote: { name: '목청 뽑기', fx: 'songring', reach: 'all', power: 1 },
  },
  charm: 'drumstick',
  gift: { name: '북채', keeps: 30, desc: '합격기를 쓰고도 기세가 {keeps} 남는다' },
  plea: { title: '내일이 시험입니다', who: '수험번호칠번', day: '2003.7.30', text: '매미가 안 그칩니다. 다섯 마리만 조용히 시켜 주세요. 제발요.', mob: 'cicada', n: 5, reward: { coins: 560, items: { wine: 3 } }, thanks: '조용해서 잠들어 버렸습니다. 시험은 내년에 봅니다.' },
};

const burntpass: DenDef<'burntpass'> = {
  name: '불탄 고개', land: 'goblin', advise: 20, shape: 'open',
  enter: [
    tell('불탄 고개. 재 위에 큰 발자국이 찍혀 있다. 아직 따뜻하다.'),
    either(say('warrior', '군고구마 냄새다! ……고구마가 걸어오네.', 'surprise'), say('taoist', '마늘 광이 통째로 탔군요. 눈이 매운 까닭을 알겠습니다.', 'sad')),
  ],
  props: { stump: { count: 3, shade: [1, 1] }, embers: { count: 3, moves: { order: [0, 1, 2], fps: 5 }, light: { up: 8 } }, garlic: { count: 2 }, jar: { count: 1, shade: [0, 1] }, kiln: { count: 1, shade: [1, 1] }, sign: { count: 1, shade: [0, 1] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 26,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['firelizard', 'firelizard'], ['clickbeetle', 'ashcrane'], ['charstump', 'firelizard'], ['charstump', 'ashcrane'], ['clickbeetle', 'firelizard', 'ashcrane'], ['charstump', 'clickbeetle', 'ashcrane'], ['charstump', 'charstump', 'firelizard']] },
  mobs: {
    firelizard: {
      name: '불도마뱀', level: 20, role: 'plain', spd: 14, row: 0, gait: 'slide', strike: 'fire', stances: { normal: 4, assault: 3 }, skills: { coalspit: 0.4 }, trait: { id: 'ignite' }, bane: [{ fire: 0.3, ice: 1.5 }], drop: { meat: 0.3 },
      lore: ['군고구마를 판다. 다 익으면 저 먼저 먹는다.', '가까이서 때리면 불이 옮는다. 얼음을 쓰거나 멀리서 친다.'],
    },
    ashcrane: {
      name: '재두루미', level: 20, role: 'back', spd: 15, evade: 0.06, row: 1, strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { ashsweep: 0.55 }, bane: [{ bolt: 1.3 }], drop: { wine: 0.15 },
      lore: ['쓸어도 쓸어도 재다. 이름부터 그러니 어쩔 수 없다고 한다.', '재를 뿌려 눈을 가린다. 눈이 가리면 기본 공격이 자주 빗나간다. 기술로 치거나 씻어 낸다.'],
    },
    charstump: {
      name: '숯등걸', level: 21, role: 'stout', def: 10, spd: 6, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 4, guard: 3 }, skills: { sparkbump: 0.4 }, trait: { id: 'rise' }, bane: [{ fire: 0.5, ice: 1.4 }], drop: { meat: 0.12 },
      lore: ['다 탄 줄 알았는데 아직이란다. 정수리의 새싹이 그 증거다.', '쓰러져도 불씨로 남았다가 되살아난다. 그 턴에 한 번 더 치거나, 얼음으로 쓰러뜨린다.'],
    },
    clickbeetle: {
      name: '방아벌레', level: 20, role: 'plain', spd: 18, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 4, first: 3 }, skills: { pestledrop: 0.4 }, trait: { id: 'nimble' }, bane: [{ fire: 1.3 }], drop: { meat: 0.25 },
      lore: ['떡방아를 찧다 떡보다 높이 뛰었다. 떡은 아직 못 먹었다.', '처음 오는 공격은 튕겨서 피하고 숨이 찬다. 가벼운 공격을 먼저 보낸다.'],
    },
  },
  king: 'flametiger',
  lord: {
    name: '불타는 호랑이', title: '백 일에서 하루가 모자란', level: 22, hp: 6.3, atk: 1.5, def: 10, spd: 15, exp: 34, stances: { normal: 5, assault: 3 }, bane: [{ fire: 0.4, ice: 1.2 }, { fire: 0.3, ice: 1.2 }, {}],
    rule: { kind: 'blaze', sears: 4, bursts: 5, rests: 3, inferno: 'firesea', hint: '불길을 모은다', ice: 2, dirt: 1, most: 2, ash: 2, down: '식어서 늘어졌다', moves: { flameclaw: 0.35, flameroar: 0.25 } },
    lore: ['마늘을 아흔아홉 날 먹었다. 마지막 날, 속에서 불이 났다.', '턴마다 불길이 커지고, 다 커지면 모두를 덮친다. 얼음을 쓰거나 쉬면서 끈다. 다 끄면 두 턴을 늘어졌다가 큰 불로 일어난다.'],
    before: [
      say('flametiger', '마늘 냄새 나는 놈 누구냐! 썩 꺼져라!'),
      either(say('warrior', '나 점심에 마늘장아찌 먹었는데.', 'surprise'), say('taoist', '점심에 마늘을 조금 먹었습니다만.', 'surprise')),
      say('flametiger', '아흔아홉 날이다! 아흔아홉 날을 먹고 속에서 불이 났다!'),
      say('flametiger', '사람은 못 됐어도 불은 됐다! 몽땅 태워 주마!'),
    ],
    after: [
      say('flametiger', '……꺼졌다. 속이, 속이 안 쓰리다.', 'ash'),
      either(say('warrior', '물 마실래? 시원해.', 'smile'), say('taoist', '식혜 한 그릇 드시지요. 속이 풀립니다.', 'smile')),
      say('flametiger', '……사람이 되면 하려던 게 이거였다. 둘러앉아 먹는 것.', 'ash'),
      tell('불탄 고개에 오랜만에 밥 짓는 냄새가 난다.'),
      say('flametiger', '이 불씨를 가져가라. 고구마는 약한 불에 오래 굽고.', 'ash'),
    ],
  },
  skills: {
    coalspit: { name: '불씨 뱉기', fx: 'ember', reach: 'any', power: 0.95, gives: { status: 'burn', turns: 2, chance: 0.7 } },
    ashsweep: { name: '재 쓸어 뿌리기', fx: 'ashcloud', reach: 'any', power: 0.85, gives: { status: 'sooty', turns: 2, chance: 0.85 } },
    sparkbump: { name: '불똥 튀기기', fx: 'firebolt', reach: 'near', power: 1.2, gives: { status: 'burn', turns: 2, chance: 0.4 } },
    pestledrop: { name: '튕겨 올라 내리찧기', fx: 'slam', reach: 'near', power: 1.4 },
    flameclaw: { name: '불붙은 발톱', fx: 'claw', reach: 'near', power: 1.45, gives: { status: 'burn', turns: 2, chance: 0.4 } },
    flameroar: { name: '불을 토하는 울음', fx: 'roar', reach: 'front', power: 1 },
    firesea: { name: '불바다', fx: 'firetide', reach: 'all', power: 1.5, gives: { status: 'burn', turns: 2, chance: 0.6 } },
  },
  charm: 'tigerember',
  gift: { name: '호랑이 불씨', fires: { by: 0.15, turns: 1 }, desc: '불이 {fires.by%} 더 아프고, 화상이 {fires.turns}턴 더 간다' },
  plea: { title: '김장 마늘이 다 탔어요', who: '이번엔서른포기', day: '2006.11.18', text: '불도마뱀이 마늘 광 위에서 고구마를 굽고 있습니다. 다섯 마리만 쫓아 주세요.', mob: 'firelizard', n: 5, reward: { coins: 560, items: { meat: 4 } }, thanks: '고구마는 맛있었습니다. 마늘은 내년에 다시 심겠습니다.' },
};

export const PASS = { owlwood, badgerden, bamboo, pinepass, cicadavale, burntpass };
