import { either, say, tell } from '../story/step';
import type { DenDef } from './def';

// 하늘문에 딸린 곁 사냥터 일곱 곳. 새해 이튿날부터 있다. 하늘문 서기의 서랍에 밑그림으로만 남아 있던 곳들이라 어딘가 덜 그려졌거나 어긋나 있다

const blankfield: DenDef<'blankfield'> = {
  name: '덜 그린 들판', land: 'void', since: 1, advise: 28, shape: 'open',
  enter: [
    tell('덜 그린 들판. 풀밭 한 귀퉁이가 모눈종이다. 나무는 반만 칠해졌다.'),
    either(say('warrior', '어, 여기 맨 처음 그 풀밭 아냐? 반쪽만!', 'surprise'), say('taoist', '첫날의 그 풀밭이 맞습니다. 반쪽만요.', 'surprise')),
  ],
  props: { halftree: { count: 2, shade: [1, 2] }, blanksign: { count: 1, shade: [0, 1] }, tiles: { count: 1, shade: [1, 0] }, paints: { count: 1, shade: [1, 1] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 36 } }, floatrock: { count: 2, shade: [1, 1] } },
  seat: { shade: [2, 3], back: 1 }, scatter: 26,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['xhopper', 'xpheasant'], ['xhopper', 'xhopper'], ['xfrog', 'xpheasant'], ['xwolf', 'xpheasant'], ['xhopper', 'xfrog', 'xpheasant'], ['xwolf', 'xhopper', 'xpheasant'], ['xwolf', 'xfrog', 'xhopper']] },
  mobs: {
    xhopper: {
      name: '깨진 메뚜기', level: 28, role: 'plain', def: 4, spd: 13, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, assault: 2 }, skills: { glitchkick: 0.4 }, erased: true, trait: { id: 'late' }, bane: [{ bolt: 1.3 }], drop: { meat: 0.25 },
      lore: ['언제나 한 박자 늦는다. 웃고 있다가 나중에 아파한다.', '맞은 피해가 다음 턴이 끝날 때 한꺼번에 들어간다. 넉넉히 때려 두었으면 다른 적을 친다.'],
    },
    xpheasant: {
      name: '깨진 장끼', level: 28, role: 'back', spd: 18, evade: 0.06, row: 1, strike: 'bash', stances: { normal: 5, first: 2 }, skills: { filmwhip: 0.45 }, erased: true, trait: { id: 'undo' }, bane: [{ fire: 1.4 }], drop: { wine: 0.15 },
      lore: ['두루마리를 되감아 좋았던 때만 다시 본다. 앞부분은 외웠다.', '절반 아래로 다치면 그 턴이 시작될 때로 한 번 되돌아간다. 한 턴에 끝내거나, 살짝 건드려 먼저 쓰게 한다.'],
    },
    xfrog: {
      name: '깨진 청개구리', level: 28, role: 'stout', def: 6, spd: 9, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { boxspill: 0.35 }, erased: true, trait: { id: 'overflow' }, bane: [{ ice: 1.3 }], drop: { wine: 0.12 },
      lore: ['배의 눈금이 끝까지 넘어갔다. 하나를 더하면 처음으로 돌아간다.', '남은 체력보다 훨씬 센 한 방을 맞으면 숫자가 넘쳐 체력이 가득 찬다. 마지막은 가볍게 친다.'],
    },
    xwolf: {
      name: '깨진 늑대', level: 28, role: 'heavy', def: 8, spd: 12, row: 0, strike: 'claw', stances: { normal: 4, assault: 3 }, skills: { brushclaw: 0.4 }, erased: true, trait: { id: 'leftover' }, bane: [{ fire: 1.3 }], drop: { meat: 0.3 },
      lore: ['뒤쪽 절반은 아직 밑그림이다. 틈만 나면 제 몸을 칠한다.', '쓰러져도 하려던 일은 마저 하고 눕는다. 먼저 굳히거나, 이미 움직인 뒤에 쓰러뜨린다.'],
    },
  },
  king: 'xtusk',
  lord: {
    name: '깨진 외엄니', title: '한 박자 늦게 도착하는', level: 29, hp: 7.4, atk: 2, def: 8, spd: 10, exp: 46, strike: 'bash', erased: true, stances: { normal: 1 }, bane: [{ bolt: 1.2 }],
    rule: {
      kind: 'lag', acts: [{ says: '에게 돌진', skill: 'lagrush', aims: true, weight: 4 }, { says: '되풀이 구르기', skill: 'lagroll', weight: 3 }, { says: '벽에 낀다', form: 1, takes: 0.25, weight: 2 }, { says: '멈칫한다', form: 2, takes: 1.4, weight: 2 }],
      hint: '아직 오는 중', late: 0.5, errors: 3, hangs: { turns: 2, form: 2 }, down: '대답이 없다', moves: {},
    },
    lore: ['외엄니를 베껴 그리다 만 것이다. 인사를 하면 다음 날 대답이 온다.', '머리 위의 말은 다음 턴의 일이다. 지난 턴에 뜬 것을 기억해 두었다가, 돌진은 수비로 받는다. 세 번 받아 내면 대답이 없어져 빈틈투성이가 된다. 절반 아래로 다치면 두 턴씩 늦는다.'],
    before: [
      say('xtusk', '어서 와. 조심해, 내가…….'),
      either(say('taoist', '말씀이 입보다 늦게 들립니다.', 'surprise'), say('warrior', '너 외엄니 아냐? 엄니가 반대쪽인데!', 'surprise')),
      say('xtusk', '……들이받을 거야. 어? 벌써 지나갔네.'),
      say('xtusk', '열두 해 치 인사가 밀렸어. 하나씩 받아 줘!'),
    ],
    after: [
      say('xtusk', '……아야.', 'late'),
      either(say('taoist', '조금 전 것이 이제 도착했군요.', 'smile'), say('warrior', '그거 한참 전에 맞은 거지?', 'laugh')),
      say('xtusk', '나는 베껴 그리다 만 거래. 그래서 다 늦게 와.', 'late'),
      tell('한참 뒤에 바람이 분다. 조금 전에 지나간 바람이다.'),
      say('xtusk', '……고마워. 이건 제때 왔지?', 'late'),
    ],
  },
  skills: {
    glitchkick: { name: '세 토막 발차기', fx: 'glitchcut', reach: 'near', power: 1.3 },
    filmwhip: { name: '두루마리 채찍', fx: 'rewind', reach: 'any', power: 1.15 },
    boxspill: { name: '네모 쏟기', fx: 'overflow', reach: 'front', power: 0.85 },
    brushclaw: { name: '붓으로 할퀴기', fx: 'claw', reach: 'near', power: 1.45 },
    lagrush: { name: '뒤늦은 돌진', fx: 'glitchcut', reach: 'any', power: 2.1, brace: true },
    lagroll: { name: '되풀이 구르기', fx: 'rewind', reach: 'all', power: 0.95 },
  },
  charm: 'lagtusk',
  gift: { name: '늦은 엄니', lags: 0.2, desc: '준 피해의 {lags%}가 다음 턴이 끝날 때 한 번 더 들어간다' },
  plea: { title: '발밑이 모눈종이입니다', who: '길눈어두움', day: '새해 2일째', text: '어제까지 풀밭이었습니다. 깨진 메뚜기 여섯 마리만 치워 주세요.', mob: 'xhopper', n: 6, reward: { coins: 900, items: { meat: 4 } }, thanks: '길이 이어졌습니다. 나머지 반쪽은 제가 상상합니다.' },
};

const scrapyard: DenDef<'scrapyard'> = {
  name: '고철 산', land: 'void', since: 1, advise: 28, shape: 'cave',
  enter: [
    tell('고철 산. 버린 장난감이 층층이 쌓였다. 속에서 째깍 소리가 난다.'),
    either(say('rogue', '이거 다 주우면 부자임. 무거워서 문제임.', 'smile'), say('mage', '움직여요! 저 태엽 병아리, 방금 저 봤어요!', 'surprise')),
  ],
  props: { gears: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 4 } }, cans: { count: 2, shade: [0, 1] }, crane: { count: 1, shade: [1, 1] }, cart: { count: 1, shade: [1, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 29 } }, boiler: { count: 1, shade: [0, 1], moves: { order: [0, 1], fps: 3 }, light: { up: 22 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['windchick', 'tindog'], ['windchick', 'windchick', 'bulbfly'], ['tindog', 'bulbfly'], ['magnetcow', 'bulbfly'], ['tindog', 'tindog', 'bulbfly'], ['magnetcow', 'windchick', 'bulbfly'], ['magnetcow', 'tindog', 'windchick']] },
  mobs: {
    windchick: {
      name: '태엽 병아리', level: 28, role: 'swift', spd: 21, evade: 0.05, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { alarmpeck: 0.4 }, numb: true, trait: { id: 'unwind', hint: '태엽을 감는다' }, bane: [{ bolt: 1.4 }], drop: { talisman: 0.12 },
      lore: ['아침마다 남보다 먼저 운다. 그 아침이 백 일 만에 왔다.', '막 감았을 때 가장 아프고 턴마다 약해진다. 태엽이 다 풀리면 한 턴 멎으니 그때 몰아친다.'],
    },
    tindog: {
      name: '깡통 강아지', level: 28, role: 'plain', def: 8, spd: 15, row: 0, strike: 'bite', stances: { normal: 5, assault: 2 }, skills: { springbite: 0.4 }, numb: true, trait: { id: 'scrapon' }, bane: [{ bolt: 1.3 }], drop: { meat: 0.3 },
      lore: ['찌그러진 깡통으로 만든 충견이다. 뚜껑을 열면 꼬리를 흔든다.', '쓰러지면 곁의 기계에 붙어 껍데기가 되어 준다. 맨 나중에 잡는다.'],
    },
    magnetcow: {
      name: '자석 소', level: 28, role: 'heavy', def: 10, spd: 7, row: 0, strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { hornpull: 0.35 }, numb: true, trait: { id: 'magnet' }, bane: [{ bolt: 1.2 }], drop: { meat: 0.25 },
      lore: ['온 동네 숟가락이 몸에 붙었다. 돌려 달라고 하면 같이 딸려 온다.', '서 있는 동안 우리의 가까운 공격을 모두 끌어당긴다. 다른 것을 치려면 멀리서 치는 기술을 쓴다.'],
    },
    bulbfly: {
      name: '전구 반딧불', level: 28, role: 'back', spd: 17, evade: 0.08, row: 1, gait: 'fly', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { bulbbump: 0.35 }, numb: true, trait: { id: 'charger', skill: 'chargeup' }, bane: [{ bolt: 1.2 }], drop: { talisman: 0.15 },
      lore: ['남의 등은 다 켜 주고 다닌다. 제 등만은 제가 못 켠다.', '턴마다 곁의 기계 하나를 돋운다. 번개를 맞으면 두 턴 동안 꺼져 돋우지 못한다.'],
    },
  },
  king: 'clocktiger',
  lord: {
    name: '기계 호랑이', title: '태엽만 감고 기다린', level: 29, hp: 7.2, atk: 2, def: 12, spd: 12, exp: 46, strike: 'claw', numb: true, stances: { normal: 5, guard: 1 }, bane: [{ bolt: 1.3 }],
    rule: {
      kind: 'program', parts: [{ mark: '톱', name: '톱니', skill: 'geargrind' }, { mark: '앞', name: '앞발', skill: 'ironpaw' }, { mark: '김', name: '김 뿜기', skill: 'steamjet' }, { mark: '기', name: '기름칠', skill: 'tighten' }, { mark: '불', name: '불화살', skill: 'rocketfire' }],
      worst: 'rocketfire', slots: 4, pops: 0.09, empty: '헛돈다', winds: 1, down: '태엽을 감는다', moves: {},
    },
    lore: ['서랍 맨 밑에 있던 밑그림의 주인공이다. 부품이 모자라 태엽만 감고 있었다.', '앞으로 할 네 가지를 차례표로 보여 주고 그대로 움직인다. 넷을 마치면 태엽이 풀려 멎는다. 한 턴에 크게 때리면 다음 칸이 빠지고, 번개를 맞으면 이번 칸을 건너뛴다.'],
    before: [
      say('clocktiger', '끼릭. 손님이다. 열두 해 만의 첫 손님.'),
      either(say('mage', '우와, 무쇠 호랑이예요! 진짜 움직여요!', 'smile'), say('rogue', '고철이 말을 함. 비싸게 팔릴 듯.', 'surprise')),
      say('clocktiger', '차례표를 보여 준다. 그대로 한다. 나는 정직하다.'),
      say('clocktiger', '넷째가 끝나면 잠깐 멎는다. 그때는 봐 달라.'),
    ],
    after: [
      say('clocktiger', '끼릭……. 태엽이 다 풀렸다. 조용하다.', 'wound'),
      either(say('mage', '제가 감아 드릴게요. 하나, 둘, 셋!', 'smile'), say('rogue', '감아 줌. 몇 바퀴임?')),
      say('clocktiger', '남이 감아 주는 것은 처음이다. 따뜻하다.', 'wound'),
      tell('등에 꽂힌 태엽을 차례로 감는다. 고철 산에 해가 든다.'),
      say('clocktiger', '남는 태엽이다. 막 감았을 때 가장 세다. 나처럼.'),
    ],
  },
  skills: {
    alarmpeck: { name: '아침 종 박치기', fx: 'alarmbell', reach: 'any', power: 1.1 },
    springbite: { name: '머리 튕겨 물기', fx: 'springbite', reach: 'any', power: 1.25 },
    hornpull: { name: '뿔로 끌어당기기', fx: 'magnetpull', reach: 'any', power: 0.95, pulls: 2 },
    chargeup: { name: '전기 나눠 주기', fx: 'mpup', reach: 'self', power: 0 },
    bulbbump: { name: '전구로 들이받기', fx: 'shock', reach: 'any', power: 1.1, elem: 'bolt' },
    geargrind: { name: '톱니 갈기', fx: 'gearspin', reach: 'front', power: 0.95, gives: { status: 'cracked', turns: 3, chance: 0.6 } },
    ironpaw: { name: '무쇠 앞발', fx: 'clawmark', reach: 'near', power: 1.75 },
    steamjet: { name: '김 뿜기', fx: 'smoke', reach: 'all', power: 0.7, gives: { status: 'sooty', turns: 2, chance: 0.5 } },
    tighten: { name: '기름칠', fx: 'heal', reach: 'self', power: 0, heal: 0.05 },
    rocketfire: { name: '불화살 쏟기', fx: 'rocketfire', reach: 'all', power: 1.55, elem: 'fire' },
  },
  charm: 'mainspring',
  gift: { name: '태엽', winds: { by: 0.4, ebbs: 0.08 }, desc: '첫 턴에 {winds.by%} 더 아프게 때리고, 턴마다 {winds.ebbs%}씩 줄어든다' },
  plea: { title: '새벽 네 시에 울립니다', who: '늦잠이취미', day: '새해 2일째', text: '태엽 병아리가 새벽마다 웁니다. 여섯 마리만 재워 주세요.', mob: 'windchick', n: 6, reward: { coins: 920, items: { talisman: 2 } }, thanks: '푹 잤습니다. 대신 지각했습니다.' },
};

const dinovale: DenDef<'dinovale'> = {
  name: '공룡 골', land: 'void', since: 1, advise: 29, shape: 'wood',
  enter: [
    tell('공룡 골. 사람 키를 넘는 고사리가 우거졌다. 몇 그루는 합판이다.'),
    either(say('warrior', '공룡이다! 진짜 공룡이라고! 나 울어도 돼?', 'laugh'), say('taoist', '저 나무 뒤에 숨은 꼬리가 다 보입니다.', 'smile')),
  ],
  props: { fern: { count: 3, shade: [0, 1] }, volcano: { count: 1, shade: [1, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 34 } }, dig: { count: 1 }, cutout: { count: 2, shade: [1, 1] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 4 }, light: { up: 34 } }, slide: { count: 1, shade: [1, 1] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 16,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['clawdino', 'clawdino'], ['pterosaur', 'clawdino'], ['crestdino', 'clawdino'], ['clubdino', 'pterosaur'], ['clubdino', 'crestdino'], ['clawdino', 'clawdino', 'pterosaur'], ['clubdino', 'clawdino', 'crestdino']] },
  mobs: {
    clawdino: {
      name: '갈퀴발톱', level: 29, role: 'plain', def: 4, spd: 22, row: 0, gait: 'hop', strike: 'claw', stances: { normal: 5, first: 2 }, skills: { clawhook: 0.35 }, trait: { id: 'probe' }, bane: [{ ice: 1.4 }], drop: { meat: 0.2 },
      lore: ['남의 자세만 보면 고쳐 주고 싶어 한다. 목에 호루라기를 걸었다.', '보통 자세로 서 있는 사람만 골라 크게 문다. 모두 다른 자세를 잡으면 맴돌기만 한다.'],
    },
    crestdino: {
      name: '볏공룡', level: 29, role: 'back', def: 4, spd: 12, row: 1, strike: 'bash', stances: { normal: 5, guard: 2 }, windup: { skill: 'hornblast', chance: 0.5, hint: '볼을 부풀린다' }, trait: { id: 'herald' }, bane: [{ bolt: 1.3 }], drop: { wine: 0.15 },
      lore: ['악대장이다. 연주가 끝나면 꼭 누가 하나 달려온다.', '기를 모아 나팔을 불면 공룡이 하나 더 온다. 불기 전에 끊는다.'],
    },
    clubdino: {
      name: '갑옷공룡', level: 29, role: 'heavy', def: 14, spd: 6, row: 0, strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { tailhammer: 0.35 }, trait: { id: 'thick' }, bane: [{ ice: 1.3 }], drop: { meat: 0.3 },
      lore: ['등딱지가 모루이고 꼬리가 망치다. 저를 두드려 일당을 번다.', '약한 공격은 등딱지에 튕긴다. 여러 번 나누어 치지 말고 센 한 방으로 친다.'],
    },
    pterosaur: {
      name: '익룡', level: 29, role: 'swift', spd: 26, evade: 0.08, row: 0, gait: 'fly', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { winggust: 0.5 }, trait: { id: 'gale' }, bane: [{ ice: 1.4 }], drop: { talisman: 0.12 },
      lore: ['연 대신 날아 주고 삯을 받는다. 줄은 제가 감는다.', '날갯바람에 맞으면 그 턴의 자세가 풀린다. 갈퀴발톱과 함께 있으면 이것부터 잡는다.'],
    },
  },
  king: 'tyrant',
  lord: {
    name: '폭군 도마뱀', title: '혼자 술래를 한', level: 30, hp: 7.4, atk: 2, def: 12, spd: 14, exp: 47, strike: 'bash', stances: { normal: 5, assault: 2 }, bane: [{ ice: 1.2 }],
    rule: { kind: 'redlight', counts: ['하나까지 센다', '둘까지 센다', '셋까지 센다'], open: 1.35, bite: 'gotcha', streak: 3, falls: 2, down: '벌렁 넘어졌다', moves: { tailsweep: 0.35, countstomp: 0.3 } },
    lore: ['세상에서 가장 무서운 도마뱀이다. 열두 해 동안 혼자 술래를 했다.', '턴마다 몇 사람이 움직일 때까지 등을 보일지 말해 준다. 그 뒤에 움직인 사람은 들켜서 물린다. 쉬면 들키지 않는다. 들키지 않고 때린 턴이 셋 쌓이면 술래가 잡혀 넘어진다. 들키면 처음부터다.'],
    before: [
      say('tyrant', '무궁화 꽃이…… 어? 누구야? 진짜 누가 있어?'),
      either(say('warrior', '팔이 짧아서 부채로 가렸어!', 'laugh'), say('taoist', '팔이 짧으셔서 부채로 눈을 가리셨군요.', 'smile')),
      say('tyrant', '놀자! 내가 술래! 움직이다 들키면 문다!'),
      say('tyrant', '몇까지 셀지는 말해 줄게. 나는 반칙 안 해!'),
    ],
    after: [
      say('tyrant', '잡혔다! 내가 잡혔어! 열두 해 만에!', 'joy'),
      either(say('warrior', '한 판 더! 이번에는 내가 술래!', 'laugh'), say('taoist', '아무도 없는데 세고 계셨군요.', 'sad')),
      say('tyrant', '세다 보면 누가 숨어 줄 줄 알았지. 진짜로 왔네!', 'joy'),
      tell('술래의 나무에 금을 하나 더 긋는다. 이번에는 다 같이 그었다.'),
      say('tyrant', '이 깃발은 맨 끝까지 남은 사람 거야. 술래를 잡은 표!'),
    ],
  },
  skills: {
    clawhook: { name: '빈틈 긋기', fx: 'clawmark', reach: 'any', power: 1.15 },
    hornblast: { name: '나팔 불기', fx: 'hornblast', reach: 'front', power: 0.7, drops: { mob: 'clawdino', most: 2 } },
    tailhammer: { name: '꼬리 망치', fx: 'tailhammer', reach: 'near', power: 1.55 },
    winggust: { name: '날갯바람', fx: 'gust', reach: 'front', power: 0.75 },
    gotcha: { name: '들켰다!', fx: 'watchout', reach: 'any', power: 1.6 },
    tailsweep: { name: '꼬리 휩쓸기', fx: 'tailhammer', reach: 'front', power: 0.95 },
    countstomp: { name: '쿵쿵 발 구르기', fx: 'quake', reach: 'all', power: 0.75 },
  },
  charm: 'tagflag',
  gift: { name: '술래 깃발', trails: 0.2, desc: '우리 가운데 맨 나중에 움직이면 {trails%} 더 아프게 때린다' },
  plea: { title: '자세를 지적받았습니다', who: '구부정한사람', day: '새해 2일째', text: '지나가는데 허리를 펴라고 합니다. 갈퀴발톱 여섯 마리만 말려 주세요.', mob: 'clawdino', n: 6, reward: { coins: 950, items: { meat: 4 } }, thanks: '허리는 폈습니다. 그건 고맙습니다.' },
};

const snowfield: DenDef<'snowfield'> = {
  name: '눈 벌판', land: 'void', since: 1, advise: 29, shape: 'open',
  enter: [
    tell('눈 벌판. 온통 희다. 귀퉁이에 색을 맞춰 본 네모 자국이 있다.'),
    either(say('rogue', '눈 아님. 덜 칠한 거임.'), say('mage', '눈이에요! 어, 그런데 하나도 안 차가워요.', 'surprise')),
  ],
  props: { snowman: { count: 2, shade: [0, 1] }, sled: { count: 1, shade: [1, 0] }, icehole: { count: 1, shade: [1, 1] }, buckets: { count: 1, shade: [1, 0] }, lamp: { count: 2, moves: { order: [0, 1], fps: 3 }, light: { up: 14 } }, stove: { count: 1, shade: [0, 1], moves: { order: [0, 1], fps: 3 }, light: { up: 18 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 26,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['penguin', 'penguin', 'penguin'], ['lemming', 'lemming', 'lemming'], ['seal', 'penguin', 'penguin'], ['reindeer', 'lemming'], ['seal', 'lemming', 'lemming', 'lemming'], ['reindeer', 'seal'], ['reindeer', 'penguin', 'penguin', 'penguin']] },
  mobs: {
    penguin: {
      name: '펭귄', level: 29, role: 'throng', spd: 14, evade: 0.04, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { bellyslide: 0.4 }, trait: { id: 'share' }, bane: [{ fire: 1.4 }], drop: { meat: 0.15 },
      lore: ['목도리 하나를 셋이 나눠 두른다. 하나가 뛰면 셋이 넘어진다.', '턴이 끝나면 저희끼리 체력을 고르게 나눈다. 하나를 한 턴에 끝내거나 모두를 때린다.'],
    },
    seal: {
      name: '물범', level: 29, role: 'plain', def: 4, spd: 8, row: 1, gait: 'slide', strike: 'water', stances: { normal: 5, guard: 2 }, skills: { frostbreath: 0.55 }, trait: { id: 'chiller' }, bane: [{ fire: 1.5 }], drop: { wine: 0.15 },
      lore: ['겨울에도 빙수를 판다. 손님이 얼면 그릇부터 챙긴다.', '맞을 때마다 한기가 쌓여 다 차면 언다. 쉬거나 불 기술을 써서 녹인다.'],
    },
    lemming: {
      name: '나그네쥐', level: 29, role: 'throng', spd: 18, evade: 0.05, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { tumblein: 0.35 }, trait: { id: 'domino' }, bane: [{ fire: 1.3 }], drop: { wine: 0.1 },
      lore: ['앞사람만 보고 걷는 단체 여행객이다. 깃발을 든 이도 길을 모른다.', '하나가 쓰러지면 남은 피해가 다음 것에게 넘어간다. 가장 센 한 방으로 줄줄이 넘어뜨린다.'],
    },
    reindeer: {
      name: '순록', level: 29, role: 'stout', def: 8, spd: 16, row: 0, strike: 'bash', stances: { normal: 5, assault: 2 }, skills: { antlercharge: 0.35 }, trait: { id: 'skittish', skill: 'startledash' }, bane: [{ fire: 1.3 }], drop: { meat: 0.3 },
      lore: ['방울 소리에 놀라는데 그 방울이 제 목에 달렸다.', '모두를 때리는 기술이나 합격기에 놀라 모두를 들이받는다. 하나씩 조용히 친다.'],
    },
  },
  king: 'mammoth',
  lord: {
    name: '매머드', title: '겨울을 기다리다 잠든', level: 30, hp: 7.8, atk: 1.9, def: 14, spd: 7, exp: 47, strike: 'bash', stances: { normal: 5, guard: 2 }, bane: [{ fire: 1.25 }],
    rule: { kind: 'avalanche', packs: 1, melts: 2, stomp: 'snowstomp', heaps: 1, top: 9, slide: 'avalanche', crash: 0.09, buried: 2, down: '눈에 파묻혔다', moves: { snowstomp: 0.35, tuskscoop: 0.3, trunkblow: 0.2 } },
    lore: ['열두 해 전 겨울에 나오기로 했다. 눈을 그릴 물감이 모자라 여태 잤다.', '왕을 때릴 때마다 산에 눈이 쌓이고, 불로 때리면 더 쌓인다. 넘치면 턴 끝에 무너져 우리도 왕도 덮친다. 왕은 파묻혀 빈틈투성이가 된다. 모두 수비하며 때리는 턴에 무너뜨린다.'],
    before: [
      say('mammoth', '하암……. 벌써 겨울인가? 누가 깨웠지?'),
      either(say('rogue', '겨울은 맞음. 근데 이거 눈 아님. 색이 모자란 거임.'), say('mage', '근데 이 눈, 만지면 물감 냄새가 나요.', 'surprise')),
      say('mammoth', '눈이라고 들었네. 눈이라고 하면 눈이야.'),
      say('mammoth', '살살 뛰게. 저 위에 쌓인 것이 다 쏟아지니까.'),
    ],
    after: [
      say('mammoth', '어이쿠, 시원하다. 잠이 확 달아났어.', 'warm'),
      either(say('rogue', '눈사람은 무사함. 그게 제일 중요함.'), say('mage', '열두 해나 주무신 거예요?', 'surprise')),
      say('mammoth', '눈이 오면 깨워 준다고 했지. 안 와도 깼으니 됐어.', 'warm'),
      tell('흰 들판에 발자국이 잔뜩 찍혔다. 이제 정말 눈밭 같다.'),
      say('mammoth', '목도리를 가져가게. 한 대 참고 나면 따뜻해진다네.'),
    ],
  },
  skills: {
    bellyslide: { name: '배썰매', fx: 'bellyslide', reach: 'near', power: 1.25 },
    frostbreath: { name: '찬 입김 불기', fx: 'frostbreath', reach: 'any', power: 0.95, elem: 'ice' },
    tumblein: { name: '눈 감고 몸 던지기', fx: 'bash', reach: 'near', power: 1.3 },
    antlercharge: { name: '뿔로 내달리기', fx: 'slam', reach: 'near', power: 1.4 },
    startledash: { name: '놀라 들이받기', fx: 'bellyslide', reach: 'all', power: 0.7 },
    snowstomp: { name: '쿵 구르기', fx: 'quake', reach: 'all', power: 0.6 },
    avalanche: { name: '눈사태', fx: 'avalanche', reach: 'all', power: 1.15 },
    tuskscoop: { name: '상아로 떠올리기', fx: 'slam', reach: 'near', power: 1.65 },
    trunkblow: { name: '코로 눈 뿜기', fx: 'frostbreath', reach: 'front', power: 0.85, gives: { status: 'frost', turns: 1, chance: 0.4 }, elem: 'ice' },
  },
  charm: 'snowscarf',
  gift: { name: '눈 목도리', bides: 0.3, desc: '수비 자세로 맞은 다음 턴에 {bides%} 더 아프게 때린다' },
  plea: { title: '목도리가 줄줄이 옵니다', who: '여름옷만있음', day: '새해 2일째', text: '펭귄이 셋씩 붙어 다녀서 길을 못 지나갑니다. 아홉 마리만 떼어 주세요.', mob: 'penguin', n: 9, reward: { coins: 950, items: { wine: 3 } }, thanks: '하나가 저한테 붙었습니다. 따뜻합니다.' },
};

const dunes: DenDef<'dunes'> = {
  name: '모래 언덕', land: 'void', since: 1, advise: 30, shape: 'open',
  enter: [
    tell('모래 언덕. 차양과 물놀이 채비가 줄지어 있다. 바다만 없다.'),
    either(say('mage', '물놀이하러 왔는데요! 바다는 어느 쪽이에요?', 'smile'), say('rogue', '바다 없음. 신발 도로 신으셈.')),
  ],
  props: { parasol: { count: 2, shade: [1, 1] }, float: { count: 1 }, tower: { count: 1, shade: [0, 1] }, boat: { count: 1, shade: [1, 0] }, cactus: { count: 2, shade: [0, 1] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 46 } }, castle: { count: 1, shade: [1, 1] } },
  seat: { shade: [2, 3], back: 1 }, scatter: 26,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['fennec', 'fennec'], ['fennec', 'meerkat'], ['camel', 'meerkat'], ['dungbeetle', 'fennec'], ['camel', 'fennec', 'meerkat'], ['dungbeetle', 'meerkat'], ['dungbeetle', 'camel', 'fennec']] },
  mobs: {
    fennec: {
      name: '사막여우', level: 30, role: 'swift', spd: 20, evade: 0.06, row: 0, gait: 'hop', strike: 'claw', stances: { normal: 5, first: 1 }, skills: { mirrorflash: 0.35 }, trait: { id: 'mirage', hint: '아지랑이가 인다' }, bane: [{ ice: 1.3 }], drop: { wine: 0.12 },
      lore: ['신기루를 판다. 물러 달라면 신기루에게 말하라고 한다.', '저보다 먼저 움직인 사람의 공격은 신기루만 벤다. 수비나 반격 자세로 늦게 움직여 친다.'],
    },
    camel: {
      name: '낙타', level: 30, role: 'stout', def: 8, spd: 8, row: 0, strike: 'water', stances: { normal: 5, guard: 2 }, skills: { waterspit: 0.4 }, trait: { id: 'waterskin' }, bane: [{ ice: 1.3 }], drop: { wine: 0.3 },
      lore: ['혹이 물통이다. 마개는 하루에 한 번만 연다.', '쓰러뜨리면 물통이 터져 모두의 마력이 찬다. 마력이 모자랄 때 잡는다.'],
    },
    meerkat: {
      name: '미어캣', level: 30, role: 'back', def: 2, spd: 19, evade: 0.06, row: 1, strike: 'claw', stances: { normal: 5, guard: 1 }, skills: { sandkick: 0.5 }, trait: { id: 'lookout' }, bane: [{ fire: 1.3 }], drop: { talisman: 0.12 },
      lore: ['망루가 없어 제가 망루가 되었다. 까치발이 굳어 그게 제 키가 됐다.', '턴마다 하나만 겨눈 첫 공격은 누구를 겨눴든 알려 주어 피하게 한다. 가벼운 공격을 먼저 보낸다.'],
    },
    dungbeetle: {
      name: '쇠똥구리', level: 30, role: 'heavy', def: 10, spd: 9, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 1 }, trait: { id: 'rolling', skill: 'sandroll' }, bane: [{ ice: 1.2 }], drop: { meat: 0.15 },
      lore: ['모래로 공을 빚는다. 굴리지 않으면 잠이 안 온다.', '앞줄과 뒷줄을 번갈아 덮치고, 구를수록 세진다. 덮칠 줄이 모두 수비로 받으면 공이 부서진다.'],
    },
  },
  king: 'sandwhale',
  lord: {
    name: '모래 고래', title: '바다보다 먼저 온', level: 31, hp: 6.4, atk: 1.9, def: 10, spd: 9, exp: 48, gait: 'slide', strike: 'bite', sunk: true, stances: { normal: 5, assault: 1 }, bane: [{ bolt: 1.2 }],
    rule: { kind: 'thirst', gulp: 'sandgulp', says: '물 냄새를 맡는다', dry: 2, beached: 2, down: '모래 위로 떠올랐다', moves: { sandspray: 0.35, whalesong: 0.25 } },
    lore: ['바다를 그리기 전에 고래부터 그렸다. 바다가 안 와서 모래에 산다.', '턴이 끝나면 그 턴에 마력을 가장 많이 쓴 사람을 덮친다. 두 턴 이어 아무도 쓰지 않으면 냄새를 놓쳐 떠오른다. 튼튼한 사람이 수비하면서 가장 비싼 기술을 써도 된다.'],
    before: [
      say('sandwhale', '킁. 물이다. 바다가 온 거야?'),
      either(say('rogue', '모래밭에 고래가 있음. 내가 더위 먹음?', 'surprise'), say('mage', '고래예요! 바다는 어디 있어요?', 'surprise')),
      say('sandwhale', '아직 안 왔어. 그런데 너희한테서 물 냄새가 나.'),
      say('sandwhale', '마력이 그 냄새구나. 많이 쓰면 내가 찾아갈게.'),
    ],
    after: [
      say('sandwhale', '들려. 쏴아 하는 소리. 저거 파도지?', 'sea'),
      either(say('rogue', '바람 소리임. ……아니, 파도 맞음.'), say('mage', '네! 파도 소리 맞아요!', 'smile')),
      say('sandwhale', '열두 해 기다렸어. 소리라도 왔으니 됐어.', 'sea'),
      tell('모래를 파서 물통의 물을 붓는다. 고래가 꼬리를 담근다.'),
      say('sandwhale', '이 물통은 비었어. 그래도 목마를 때 기대면 버텨져.'),
    ],
  },
  skills: {
    mirrorflash: { name: '거울 번쩍이기', fx: 'mirrorflash', reach: 'any', power: 0.9, gives: { status: 'sooty', turns: 2, chance: 0.5 } },
    waterspit: { name: '물 뱉기', fx: 'splash', reach: 'any', power: 1.05 },
    sandkick: { name: '모래 끼얹기', fx: 'broomdust', reach: 'any', power: 1, gives: { status: 'sooty', turns: 1, chance: 0.5 } },
    sandroll: { name: '공 굴려 덮치기', fx: 'sandball', reach: 'front', power: 0.95 },
    sandgulp: { name: '모래째 삼키기', fx: 'sandgulp', reach: 'any', power: 1.7 },
    sandspray: { name: '꼬리로 모래 뿌리기', fx: 'broomdust', reach: 'all', power: 0.75, gives: { status: 'sooty', turns: 1, chance: 0.4 } },
    whalesong: { name: '고래 노래', fx: 'melody', reach: 'all', power: 0.55, sips: 0.08 },
  },
  charm: 'drycanteen',
  gift: { name: '마른 물통', dries: 2, desc: '마력이 모자라면 모자란 만큼의 {dries}배를 체력으로 낸다. 마력을 모두 태우는 기술에는 듣지 않는다.' },
  plea: { title: '분명히 물이 있었습니다', who: '헤엄칠생각', day: '새해 2일째', text: '사막여우가 바다를 판다기에 샀습니다. 여섯 마리만 혼내 주세요.', mob: 'fennec', n: 6, reward: { coins: 1000, items: { wine: 4 } }, thanks: '돈은 못 받았습니다. 신기루에게 말하라고 합니다.' },
};

const cloudsea: DenDef<'cloudsea'> = {
  name: '구름 바다', land: 'void', since: 1, advise: 30, shape: 'isle',
  enter: [
    tell('구름 바다. 발밑이 폭신하다. 아래를 보면 버들골의 지붕이 보인다.'),
    either(say('taoist', '구름을 밟고 서 있습니다. 아래는 보지 마십시오.', 'surprise'), say('warrior', '떨어지면 어디로 가? 아, 물어보지 말걸!', 'surprise')),
  ],
  props: { windsock: { count: 2, shade: [0, 1] }, umbrellas: { count: 1, shade: [1, 1] }, drum: { count: 1, shade: [1, 1] }, fence: { count: 2, shade: [1, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 36 } }, kite: { count: 1, shade: [1, 1] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['wildgoose', 'wildgoose'], ['cloudjelly', 'wildgoose'], ['cloudsheep', 'cloudjelly'], ['thunderbare', 'cloudjelly'], ['cloudsheep', 'wildgoose', 'cloudjelly'], ['thunderbare', 'cloudsheep'], ['thunderbare', 'thunderbare', 'cloudjelly']] },
  mobs: {
    cloudsheep: {
      name: '구름 양', level: 30, role: 'stout', spd: 10, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { fencehop: 0.35 }, trait: { id: 'counting' }, bane: [{ bolt: 1.3 }], drop: { wine: 0.15 },
      lore: ['잠 못 드는 사람을 재우는 일을 한다. 세다가 제가 먼저 잠든다.', '우리가 움직일 때마다 한 마리씩 센다. 다섯 번째로 움직인 사람은 다음 턴 내내 잔다. 쉬는 것은 세지 않는다.'],
    },
    wildgoose: {
      name: '기러기', level: 30, role: 'swift', spd: 21, evade: 0.07, row: 0, gait: 'fly', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { windshove: 0.4 }, trait: { id: 'headwind' }, bane: [{ bolt: 1.3 }], drop: { meat: 0.2 },
      lore: ['길잡이다. 지도를 거꾸로 들고도 남쪽은 찾아간다.', '서 있는 동안 우리가 멀리서 치는 기술이 맞바람에 약해진다. 가까이서 먼저 잡는다.'],
    },
    cloudjelly: {
      name: '구름 해파리', level: 30, role: 'back', spd: 13, row: 1, gait: 'fly', strike: 'water', stances: { normal: 5, guard: 1 }, skills: { bootkick: 0.35 }, trait: { id: 'rainy', skill: 'raincloud' }, bane: [{ bolt: 1.3 }], drop: { wine: 0.15 },
      lore: ['걸어 다니는 먹구름이다. 장화가 넷이라 말릴 새가 없다.', '비를 뿌려 우리도 적도 적신다. 젖으면 번개가 더 아프고 불이 덜 듣는다. 번개로 되갚는다.'],
    },
    thunderbare: {
      name: '천둥벌거숭이', level: 30, role: 'plain', spd: 15, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, assault: 2 }, windup: { skill: 'drumbolt', chance: 0.55, hint: '북채를 치켜든다' }, trait: { id: 'stray' }, bane: [{ ice: 1.3 }], drop: { talisman: 0.15 },
      lore: ['깃도 안 난 천둥새 새끼다. 제 벼락에 제가 맞고 운다.', '북을 치면 누구에게든 벼락이 떨어진다. 젖은 것부터 맞는다. 저희만 젖어 있으면 저희 머리에 떨어진다.'],
    },
  },
  king: 'stargazer',
  lord: {
    name: '별 세는 기린', title: '별을 다 세지 못한', level: 31, hp: 7, atk: 1.7, def: 8, spd: 13, exp: 48, strike: 'bash', stances: { normal: 5, guard: 1 }, bane: [{ bolt: 1.2 }],
    rule: { kind: 'stars', top: 7, veils: 2, fattens: 0.05, rain: 'starfall', crash: 0.12, dazed: 2, down: '별에 맞아 주저앉았다', moves: { necksweep: 0.35, cloudpuff: 0.2, starpick: 0.25 } },
    lore: ['하늘에 별을 찍는 일을 맡았다. 열두 해째 세고 있다.', '아직 쓰지 않은 수로 때리면 별이 하나 켜진다. 일곱이 다 켜지면 별이 쏟아져 주저앉는다. 새 별이 없는 턴에는 구름이 둘을 가린다. 켜진 별이 많을수록 왕이 세진다.'],
    before: [
      say('stargazer', '쉿. 이만 구천이백…… 아, 잊었다. 처음부터네.'),
      either(say('taoist', '방해가 되었군요. 저희도 함께 세겠습니다.', 'smile'), say('warrior', '별을 세고 있어? 저걸 다?', 'surprise')),
      say('stargazer', '일곱 자리가 비었어요. 저것만 켜면 끝나는데.'),
      say('stargazer', '같은 빛은 두 번 안 켜져요. 저마다 다르게 쳐 봐요!'),
    ],
    after: [
      say('stargazer', '일곱 개! 다 켜졌다! 다 셌다!', 'wonder'),
      either(say('taoist', '이제 그만 세셔도 됩니다.', 'smile'), say('warrior', '저 별은 이름이 뭐야?', 'smile')),
      say('stargazer', '이름은 아직 없어요. 하나씩 붙여 줄래요?', 'wonder'),
      tell('맨 앞의 별에 버들골이라고 적는다. 나머지는 천천히 정하기로 한다.'),
      say('stargazer', '이 지도를 드릴게요. 처음 가는 길이 가장 밝은 지도예요.'),
    ],
  },
  skills: {
    fencehop: { name: '울타리 넘어 박치기', fx: 'slam', reach: 'near', power: 1.3 },
    windshove: { name: '맞바람 밀기', fx: 'gust', reach: 'front', power: 0.75 },
    raincloud: { name: '비 뿌리기', fx: 'raincloud', reach: 'self', power: 0 },
    bootkick: { name: '장화로 차기', fx: 'splash', reach: 'any', power: 1.1 },
    drumbolt: { name: '벼락 북', fx: 'drumbolt', reach: 'any', power: 1.9, elem: 'bolt' },
    starfall: { name: '별 쏟아짐', fx: 'starfall', reach: 'self', power: 0 },
    necksweep: { name: '긴 목 휘두르기', fx: 'slam', reach: 'front', power: 1 },
    cloudpuff: { name: '구름 불기', fx: 'smoke', reach: 'all', power: 0.6, gives: { status: 'sooty', turns: 1, chance: 0.5 } },
    starpick: { name: '별 하나 따서 던지기', fx: 'onestar', reach: 'any', power: 1.4 },
  },
  charm: 'starchart',
  gift: { name: '별자리 지도', novel: 0.3, desc: '한 싸움에서 처음 쓰는 기술은 {novel%} 더 아프게 때린다' },
  plea: { title: '양을 세다가 졌습니다', who: '구백구십구마리', day: '새해 2일째', text: '한 마리만 더 세면 천 마리인데 자꾸 잠듭니다. 구름 양 다섯 마리만 멈춰 주세요.', mob: 'cloudsheep', n: 5, reward: { coins: 1000, items: { talisman: 3 } }, thanks: '드디어 천 마리입니다. 이제 잠이 안 옵니다.' },
};

const testroom: DenDef<'testroom'> = {
  name: '서기의 그림방', land: 'void', since: 1, advise: 31, shape: 'cave',
  enter: [
    tell('서기의 그림방. 모눈 바닥 위에 찻잔이 넷이다. 모두 식었다.'),
    either(say('rogue', '여기 들어와도 됨? 문이 열려 있긴 했음.', 'surprise'), say('mage', '벽에 그림이 가득해요. 다 저희 이야기예요.', 'surprise')),
  ],
  props: { target: { count: 2, shade: [0, 1] }, boxes: { count: 2, shade: [0, 1] }, desk: { count: 1, shade: [1, 0], moves: { order: [0, 1], fps: 2 }, light: { up: 24 } }, beacon: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 30 } }, cables: { count: 1 }, ladder: { count: 1, shade: [0, 1] }, cot: { count: 1, shade: [1, 0] } },
  seat: { shade: [2, 4], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['dummy', 'dummy'], ['noname', 'dummy'], ['copypaste', 'dummy'], ['todo', 'noname'], ['copypaste', 'noname'], ['todo', 'dummy', 'copypaste'], ['todo', 'noname', 'copypaste']] },
  mobs: {
    dummy: {
      name: '붓 푸는 다람쥐', level: 31, role: 'throng', spd: 14, row: 0, strike: 'bash', stances: { normal: 1 }, skills: { spinarm: 0.3 }, trait: { id: 'testrun' }, bane: [{ fire: 1.4 }], drop: { acorn: 1 },
      lore: ['붓이 잘 나오는지 볼 때마다 그린 다람쥐다. 아프다고 한 적이 한 번도 없다.', '턴이 끝나면 체력이 도로 가득 찬다. 세 번까지다. 한 턴 안에 몰아쳐 쓰러뜨린다.'],
    },
    noname: {
      name: '이름 없음', level: 31, role: 'stout', def: 6, spd: 12, row: 0, strike: 'claw', stances: { normal: 4, assault: 2, guard: 2 }, skills: { mismatch: 0.35 }, trait: { id: 'adapt' }, drop: { wine: 0.15 },
      lore: ['아무도 이름을 붙여 주지 않았다. 그래도 이름표는 늘 달고 있다.', '한 번 맞은 수에는 곧 익숙해진다. 아직 쓰지 않은 기술로 친다.'],
    },
    copypaste: {
      name: '풀칠벌레', level: 31, role: 'back', spd: 17, row: 1, gait: 'hop', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { gluebrush: 0.35 }, trait: { id: 'paste', skill: 'pastebox' }, bane: [{ fire: 1.4 }], drop: { wine: 0.12 },
      lore: ['무엇이든 베껴 붙이고 싶어 못 견딘다. 무엇을 붙였는지는 저도 모른다.', '두 턴마다 곁의 적 하나를 베껴 붙인다. 이것부터 잡는다.'],
    },
    todo: {
      name: '나중에 그릴 몹', level: 31, role: 'plain', spd: 18, row: 0, strike: 'claw', stances: { normal: 5, first: 1, assault: 1 }, skills: { pencilstab: 0.35 }, trait: { id: 'todo', draws: [{ id: 'thorns' }, { id: 'flurry' }, { id: 'skate' }, { id: 'leap' }, { id: 'nimble' }, { id: 'pierce' }] }, drop: { talisman: 0.12 },
      lore: ['동그라미와 막대로만 그렸다. 나중에 그린다는 쪽지가 붙어 있다.', '아직 정해지지 않아 턴마다 성질이 바뀐다. 머리 위의 말을 읽고 친다.'],
    },
  },
  king: 'finalking',
  lord: {
    name: '진짜마지막그림', title: '아직 덜 됐다는', level: 32, hp: 8, atk: 2, def: 10, spd: 14, exp: 50, strike: 'claw', stances: { normal: 5, assault: 2, guard: 1 },
    rule: {
      kind: 'patch', every: 3, reads: 'patchnotes', hint: '고친 내역을 읽으려 한다',
      notes: [{ id: 'slow', says: '느린 사람이 먼저 움직입니다' }, { id: 'swap', says: '맹공과 수비를 맞바꿨습니다' }, { id: 'basic', says: '기본 공격 상향, 기술 하향', up: 1.7, down: 0.6 }, { id: 'job', says: '직업 조정', up: 1.5, down: 0.6 }],
      bugs: 5, maint: 2, down: '종이를 가는 중', moves: { bearpalm: 0.35, partsrain: 0.3 },
    },
    lore: ['고치고 또 고치다 끝을 못 냈다. 이름만 보아도 사연이 길다.', '셋째 턴마다 고친 내역을 읽고, 세상이 정말 그렇게 바뀐다. 바뀐 것을 써먹어 때리면 얼룩이 지고, 다섯이면 종이를 갈러 들어가 멎는다.'],
    before: [
      say('finalking', '잠깐만요, 아직 덜 됐어요. 하나만 더 고치고요.'),
      either(say('mage', '진짜마지막그림……. 가짜 마지막도 있어요?', 'surprise'), say('rogue', '이름이 뭐 이럼?', 'surprise')),
      say('finalking', '지난번 것도 마지막이었는데요, 이번이 진짜예요.'),
      say('finalking', '싸우는 도중에도 고칠게요. 잘 읽어 주세요!'),
    ],
    after: [
      say('finalking', '어, 가면이……. 이대로도 괜찮아 보여요?', 'relief'),
      either(say('mage', '네! 지금이 제일 멋있어요!', 'smile'), say('rogue', '이 얼굴이 제일 나음. 고치지 마셈.', 'smile')),
      say('gm', '이제 그만 고칠게요. 이대로 내보낼게요.', 'smile'),
      say('finalking', '그럼 고친 내역은 드릴게요. 이제 쓸 데가 없거든요.', 'relief'),
    ],
  },
  skills: {
    spinarm: { name: '빙글 돌며 치기', fx: 'bash', reach: 'near', power: 1.3 },
    mismatch: { name: '짝짝이 손으로 치기', fx: 'slam', reach: 'near', power: 1.4 },
    gluebrush: { name: '풀칠', fx: 'gluebrush', reach: 'any', power: 1, gives: { status: 'frost', turns: 1, chance: 0.5 } },
    pastebox: { name: '베껴 붙이기', fx: 'pastebox', reach: 'self', power: 0 },
    pencilstab: { name: '선 늘여 찌르기', fx: 'pencilstab', reach: 'any', power: 1.2 },
    patchnotes: { name: '고친 내역 읽기', fx: 'patchscroll', reach: 'self', power: 0 },
    bearpalm: { name: '곰 팔로 내리치기', fx: 'slam', reach: 'near', power: 1.6 },
    partsrain: { name: '조각 쏟기', fx: 'overflow', reach: 'all', power: 0.8 },
  },
  charm: 'patchnote',
  gift: { name: '고친 내역', renews: 4, desc: '{renews}턴마다 기다리던 기술이 모두 돌아온다' },
  plea: { title: '똑같은 것이 자꾸 생깁니다', who: '벽보지킴이', day: '새해 2일째', text: '풀칠벌레 다섯 마리만 떼어 주세요. 이 글도 두 번 붙을까 겁납니다.', mob: 'copypaste', n: 5, reward: { coins: 1100, items: { talisman: 3 } }, thanks: '한 번만 붙었습니다. 한 번만 붙었습니다.' },
};

export const UPDATE = { blankfield, scrapyard, dinovale, snowfield, dunes, cloudsea, testroom };
