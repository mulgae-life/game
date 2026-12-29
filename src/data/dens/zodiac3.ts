import { either, own, say, sfx, show, tell } from '../story/step';
import type { DenDef } from './def';
import { always } from './zodiac';

// 책력에 도장을 찍어 줄 열두 띠의 마당 가운데 마지막 네 곳. 쥐, 소, 호랑이, 토끼

const dashlane: DenDef<'dashlane'> = {
  name: '줄달음 길', land: 'void', song: 'ratden', since: 1, ring: 'zodiac', after: 'lotpig', advise: 41, shape: 'open',
  enter: [
    tell('줄달음 길. 흰 선이 바닥을 가로지른다. 발자국은 모두 선을 먼저 넘었다.'),
    say('mage', '옛날에 쥐가 고양이한테 잔칫날을 하루 늦게 알려 줬대요.', undefined, { other: 'mage' }),
    own('mage', '쥐가 고양이한테 잔칫날을 하루 늦게 일렀대요.', '고양이가 못 온 건 쥐가 속여서래요.'),
  ],
  props: { flags: { count: 2, shade: [0, 2] }, drum: { count: 1, shade: [1, 1] }, barn: { count: 1, shade: [1, 1] }, cheese: { count: 1, shade: [1, 0] }, shoes: { count: 2, shade: [0, 0] }, hurdle: { count: 2, shade: [1, 0] }, lamp: { count: 3, shade: [0, 1], moves: { order: [0, 1], fps: 5 }, light: { up: 38 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 22,
  floor: { w: 34, h: 24, count: 5, chests: 2, groups: [['embercan', 'fishjerky'], ['ricesack', 'mousetrap'], ['fishjerky', 'mousetrap'], ['ricesack', 'embercan'], ['ricesack', 'fishjerky'], ['ricesack', 'fishjerky', 'mousetrap'], ['embercan', 'fishjerky', 'mousetrap']] },
  mobs: {
    embercan: {
      name: '쥐불통', level: 41, role: 'plain', def: 4, spd: 22, row: 0, gait: 'fly', strike: 'fire', stances: { normal: 1 }, trait: { id: 'whirl', skill: 'whirlburn' }, bane: [{ ice: 1.4 }], drop: { wine: 0.12 },
      lore: ['빙글빙글 돌수록 불똥이 크게 튄다. 제자리에서 도느라 어지러운 것은 비밀이다.', '맞을 때마다 옆 사람에게로 돌아가고, 제 차례에 멈춘 사람을 덮친다. 튼튼한 사람 앞에 멈추게 한다.'],
    },
    fishjerky: {
      name: '쥐포', level: 41, role: 'plain', def: 3, spd: 14, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, first: 1 }, skills: { tailflap: 0.35 }, trait: { id: 'savory' }, bane: [{ fire: 1.3 }], drop: { meat: 0.25 },
      lore: ['고향은 바다인데 여기서는 쥐 행세를 한다. 불 근처에만 안 가면 들킬 일이 없다.', '불에 구우면 냄새가 퍼져, 아직 움직이지 않은 곁의 적이 모두 달려들어 뜯어 먹는다.'],
    },
    ricesack: {
      name: '쌀가마', level: 41, role: 'heavy', def: 5, spd: 10, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, assault: 1 }, skills: { sackflop: 0.35 }, trait: { id: 'leaky' }, bane: [{ fire: 1.2 }], drop: { meat: 0.2 },
      lore: ['배가 부른 것이 자랑이다. 옆구리가 새는 것은 늘 남이 먼저 안다.', '잘 다치지 않지만, 한 턴에 사람마다 구멍을 하나씩 낸다. 구멍이 셋이면 바로 쓰러진다.'],
    },
    mousetrap: {
      name: '쥐덫', level: 41, role: 'stout', def: 10, spd: 12, row: 0, gait: 'hop', strike: 'bite', stances: { normal: 1 }, trait: { id: 'snap', skill: 'snapjump' }, bane: [{ bolt: 1.3 }], drop: { talisman: 0.1 },
      lore: ['누구든 먼저 오는 것을 문다. 아무도 오지 않으면 제 발을 문다.', '턴마다 맨 먼저 가까이서 덤빈 것을 적이든 우리든 문다. 멀리서 치거나 적이 먼저 덤비게 둔다.'],
    },
  },
  king: 'dashrat',
  lord: {
    name: '먼저 뛰는 쥐', title: '셋을 빼먹고 세는', level: 42, hp: 7.2, atk: 2.4, def: 8, spd: 20, exp: 60, strike: 'bite', stances: { normal: 1 }, bane: [{ ice: 1.1 }],
    rule: {
      kind: 'race', far: 5, starts: 3, dash: 700, rest: -500, passes: 1.4, crew: 0.5, falls: 2, laps: 'laprush', down: '결승선 너머에 뻗었다',
      says: { dash: '내달린다', rest: '숨을 고른다', laps: '한 바퀴 돌아 들이받는다' }, moves: { heelbite: 0.35, tailwhip: 0.25 },
    },
    lore: ['열둘의 맨 앞에 서는 것이 평생의 일이다. 하나, 둘, 넷 하고 센다. 셋은 늘 뛰느라 빼먹는다.', '사람마다 쥐의 앞이나 뒤에 있다. 뒤에 있다가 쥐보다 먼저 움직이면 제친 것이고, 그때 치면 훨씬 아프게 들어간다. 절반이 제치면 한 칸 따라잡고, 아무도 못 제치면 한 칸 벌어진다. 다 따라잡으면 지쳐 뻗는다. 보통은 쥐가 내달리는 턴에 선공이라야 앞서고, 숨을 고르는 턴에 수비나 반격이라야 뒤에 남는다. 둘씩 번갈아 제친다.'],
    before: [
      say('dashrat', '편지 보고 왔소? 뜀박질부터 끝내고 말하시오!'),
      tell('쥐가 흰 선에 발끝을 맞춘다. 코끝은 벌써 선을 넘었다.'),
      say('dashrat', '뒤에서 나를 제쳐야 따라잡소. 앞선 놈은 못 제치오!'),
      say('dashrat', '하나, 둘, 넷!'),
      either(say('warrior', '셋은 어디 갔어?!', 'surprise'), say('taoist', '셋을 빼셨습니다만.', 'surprise')),
    ],
    after: [
      tell('쥐가 결승선 너머에 대자로 뻗었다.'),
      say('dashrat', '허억…… 졌소. 그래, 날짜를 속인 건 맞소.', 'puff'),
      say('rogue', '……왜 그랬음?', undefined, { other: 'rogue' }),
      own('rogue', '……왜 그랬어요?', '일 등이 그렇게 좋았어요?'),
      say('dashrat', '일 등이 하고 싶었소. 털어놓으니 그 녀석, 다 알고 하품만 합디다.'),
      say('dashrat', '왜 속아 주느냐 물으니, 네가 일 등 하고 싶어 하길래, 하더이다.'),
      tell('아무도 말이 없다. 쥐가 처음으로 천천히 걸어와 도장을 찍는다.'),
      say('dashrat', '왜 돌아섰는지는 소에게 물으시오. 그날 고양이도 소를 탔소.'),
    ],
  },
  skills: {
    whirlburn: { name: '불꼬리 덮치기', fx: 'emberwheel', reach: 'any', power: 1.2, elem: 'fire' },
    tailflap: { name: '꼬리로 찰싹', fx: 'bash', reach: 'near', power: 1.3 },
    sackflop: { name: '데굴데굴 깔아뭉개기', fx: 'slam', reach: 'near', power: 1.3 },
    snapjump: { name: '덥석 물기', fx: 'jawclap', reach: 'near', power: 1.2 },
    heelbite: { name: '발뒤꿈치 물기', fx: 'heelbite', reach: 'any', power: 1.4 },
    tailwhip: { name: '꼬리 휘두르기', fx: 'gust', reach: 'front', power: 0.9 },
    laprush: { name: '한 바퀴 돌아 들이받기', fx: 'laprush', reach: 'all', power: 1.1 },
  },
  spirit: 'skipthree',
  plea: { title: '쌀가마가 달아납니다', who: '곳간열쇠', day: '새해 2일째', text: '구멍 난 쌀가마가 쌀을 흘리며 들판으로 뛰어갔습니다. 쌀가마 다섯만 붙잡아 주세요.', mob: 'ricesack', n: 5, reward: { coins: 1550, items: { meat: 5 } }, thanks: '흘린 쌀을 따라가니 참새가 다 먹었습니다. 참새가 살쪘습니다.' },
};

const bellhill: DenDef<'bellhill'> = {
  name: '워낭 언덕', land: 'void', song: 'meadow', since: 1, ring: 'zodiac', after: 'dashrat', advise: 42, shape: 'open',
  enter: [
    tell('워낭 언덕. 방울이 느리게 울린다. 방울보다 소가 더 늦게 고개를 든다.'),
    either(say('rogue', '풀밭이 넓음. 낮잠 자기 좋음.'), say('warrior', '저 소, 우리 온 거 모르는 거 아냐?', 'surprise')),
  ],
  props: { trough: { count: 1, shade: [1, 0] }, plow: { count: 1, shade: [1, 1] }, books: { count: 2, shade: [0, 0] }, hay: { count: 2, shade: [1, 1] }, pine: { count: 2, shade: [1, 2] }, yoke: { count: 1, shade: [0, 1] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 34 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 24,
  floor: { w: 32, h: 26, count: 5, chests: 2, groups: [['calf', 'cowbell'], ['calf', 'wicker'], ['wicker', 'primer'], ['calf', 'primer'], ['calf', 'calf'], ['calf', 'cowbell', 'primer'], ['calf', 'wicker', 'primer']] },
  mobs: {
    calf: {
      name: '송아지', level: 42, role: 'heavy', def: 5, spd: 13, row: 0, strike: 'bash', stances: { normal: 1 }, trait: { id: 'ram', skill: 'calfbutt' }, bane: [{ fire: 1.2 }], drop: { meat: 0.2 },
      lore: ['무엇이든 이마부터 들이민다. 뿔은 내일쯤 날 거라고 믿는다.', '한 사람을 정해 이마로 받는다. 받힐 사람이 맹공 자세를 잡으면 제가 이마를 찧고 나동그라진다.'],
    },
    wicker: {
      name: '소쿠리', level: 42, role: 'plain', def: 4, spd: 15, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 1 }, skills: { scooptoss: 0.35 }, trait: { id: 'scoop' }, bane: [{ fire: 1.4 }], drop: { meat: 0.15 },
      lore: ['빈 꼴을 못 봐 무엇이든 주워 담는다. 채우고 나면 무거워서 제자리걸음이다.', '저를 맞힌 기술을 담아 기다림이 줄지 않게 한다. 쓰러뜨리면 담긴 기술이 모두 바로 돌아온다.'],
    },
    cowbell: {
      name: '워낭', level: 42, role: 'back', def: 3, spd: 20, row: 1, gait: 'fly', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { bellbump: 0.35 }, trait: { id: 'clatter' }, bane: [{ bolt: 1.4 }], drop: { talisman: 0.12 },
      lore: ['소가 움직일 때만 울리기로 했는데, 바람만 불어도 울린다.', '맞으면 요란하게 울려, 아직 움직이지 않은 곁의 적이 모두 울린 사람에게 덤빈다. 우리의 졸음도 달아난다.'],
    },
    primer: {
      name: '천자문', level: 42, role: 'back', def: 2, spd: 16, row: 1, gait: 'fly', strike: 'bash', stances: { normal: 1 }, skills: { pageflap: 0.4 }, trait: { id: 'lull' }, bane: [{ fire: 1.5 }], drop: { wine: 0.15 },
      lore: ['저를 읽어 주는 사람을 백 년째 기다린다. 석 줄을 넘긴 사람이 아직 없다.', '턴이 끝날 때 적을 치지 않은 사람은 졸린다. 맞지 않은 곁의 적도 함께 잠든다.'],
    },
  },
  king: 'deafox',
  lord: {
    name: '귀 닫은 소', title: '한 물음 늦게 대답하는', level: 43, hp: 7.2, atk: 2.4, def: 11, spd: 8, exp: 61, strike: 'bash', stances: { normal: 5, assault: 1 }, bane: [{ fire: 1.1 }],
    rule: {
      kind: 'deaf', words: 2, falls: 2, answers: 'answerhorn', sweeps: 'hornsweep', down: '주저앉아 되새김질한다',
      asks: { assault: '이랴', guard: '워', counter: '물러', first: '어서' }, moves: { slowstomp: 0.35, tailswish: 0.3 },
    },
    lore: ['풀을 씹느라 귀를 닫았다. 대답은 늘 한 물음씩 늦지만, 빼먹은 적은 없다.', '턴마다 자세 하나를 되묻는다. 이랴는 맹공, 워는 수비, 물러는 반격, 어서는 선공이다. 그 자세로 새로 바꾼 사람 가운데 맨 먼저 움직인 사람이 말을 건 것이고, 다음 턴에 소가 그 사람을 들이받는다. 그 턴이 끝날 때도 같은 자세로 서 있으면 한 마디를 알아듣는다. 다른 사람이 대신 받혀 주어도 된다. 두 마디를 알아들으면 주저앉는다. 아무도 말을 걸지 않으면 뿔로 모두를 쓸어 친다.'],
    before: [
      either(say('mage', '안녕하세요! 저희랑 겨루실래요?'), say('warrior', '어이! 우리랑 한판 할래?')),
      tell('소가 풀을 씹는다. 한참 씹는다.'),
      either(say('mage', '저기요, 떡국은 드셨어요?'), say('warrior', '야, 떡국은 먹었어?')),
      say('deafox', '……그러세.'),
      either(say('taoist', '방금은 떡국을 물었습니다만.', 'surprise'), say('rogue', '떡국 먹었냐고 물었음.', 'surprise')),
      say('deafox', '……먹었네.'),
      either(say('rogue', '대답이 한 물음씩 늦음.'), say('taoist', '대답이 한 물음씩 늦으시군요.')),
      say('deafox', '한 번 말해서는 안 들리네. 같은 말을 두 번 하게.', 'prick'),
    ],
    after: [
      either(say('mage', '저희가 이겼어요! 도장 하나만 찍어 주세요!', 'smile'), say('warrior', '우리가 이겼다! 도장 하나만 찍어 줘!', 'laugh')),
      say('deafox', '……졌네그려.'),
      say('rogue', '그날 고양이도 태웠음?', undefined, { other: 'rogue' }),
      own('rogue', '그날 고양이도 태우셨어요?', '고양이가 정말 소를 탔어요?'),
      say('deafox', '……찍어 주지.'),
      either(say('warrior', '그 고양이가 뭐래? 왜 돌아갔대?'), say('mage', '그 고양이가 뭐래요? 왜 돌아갔대요?')),
      say('deafox', '……태웠지. 쥐는 뿔에, 고양이는 귀 옆에.'),
      tell('모두 입을 다물고 기다린다. 소가 혼자 풀을 씹는다.'),
      say('deafox', '……“열한 해는 못 기다려.” 그러고 내려서 갔네.', 'prick'),
    ],
  },
  skills: {
    calfbutt: { name: '이마로 들이받기', fx: 'browbump', reach: 'near', power: 1.2 },
    scooptoss: { name: '엎어서 덮기', fx: 'basketdrop', reach: 'any', power: 1.2 },
    bellbump: { name: '온몸으로 딸랑', fx: 'bellclap', reach: 'any', power: 1.2 },
    pageflap: { name: '책장 날리기', fx: 'pagefan', reach: 'front', power: 0.85 },
    answerhorn: { name: '뿔로 받아 올리기', fx: 'hornbutt', reach: 'near', power: 1.6 },
    hornsweep: { name: '큰 뿔로 쓸어 치기', fx: 'hornsweep', reach: 'all', power: 0.5 },
    slowstomp: { name: '느리게 밟기', fx: 'quake', reach: 'near', power: 1.5 },
    tailswish: { name: '꼬리로 파리 쫓기', fx: 'gust', reach: 'front', power: 0.85 },
  },
  spirit: 'cudchew',
  plea: { title: '책이 저를 재웁니다', who: '졸음참는중', day: '새해 2일째', text: '글을 읽으려고 폈더니 책이 먼저 소리 내어 읽으며 저를 재웁니다. 천자문 다섯만 덮어 주세요.', mob: 'primer', n: 5, reward: { coins: 1600, items: { wine: 5 } }, thanks: '책은 조용해졌는데 여전히 졸립니다. 원래 졸린 책이었나 봅니다.' },
};

const ricepass: DenDef<'ricepass'> = {
  name: '떡고개 마루', land: 'void', song: 'foxden', since: 1, ring: 'zodiac', after: 'deafox', advise: 43, shape: 'open',
  enter: [
    tell('떡고개 마루. 시루에서 김이 오른다. 돗자리에 호랑이가 둘 앉아 있다.'),
    either(say('warrior', '하나는 산군 아냐?', 'surprise'), say('mage', '한 분은 산군님이에요!', 'surprise')),
  ],
  props: { cairn: { count: 2, shade: [1, 1] }, steamer: { count: 1, shade: [1, 1] }, basket: { count: 2, shade: [0, 0] }, mat: { count: 1, shade: [0, 0] }, signpost: { count: 1, shade: [1, 2] }, wood: { count: 2, shade: [1, 0] }, lamp: { count: 3, shade: [0, 1], moves: { order: [0, 1], fps: 3 }, light: { up: 40 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 22,
  floor: { w: 32, h: 28, count: 5, chests: 2, groups: [['ricelog', 'skyrope'], ['ricelog', 'swallowtail'], ['ricelog', 'topstudent'], ['ricelog', 'ricelog'], ['swallowtail', 'skyrope'], ['ricelog', 'skyrope', 'topstudent'], ['ricelog', 'swallowtail', 'topstudent']] },
  mobs: {
    swallowtail: {
      name: '호랑나비', level: 43, role: 'swift', def: 3, spd: 25, row: 1, gait: 'fly', strike: 'slash', stances: { normal: 5, first: 2 }, skills: { scaledust: 0.35 }, trait: { id: 'waft' }, bane: [{ fire: 1.4 }], drop: { talisman: 0.12 },
      lore: ['호랑이보다 먼저 고개에 살았다고 큰소리친다. 바람만 불면 고개 너머로 밀려난다.', '모두를 때리는 기술에는 다치지 않고 날려 가 다음 턴까지 돌아오지 못한다. 잡으려면 하나만 겨눈다.'],
    },
    ricelog: {
      name: '가래떡', level: 43, role: 'heavy', def: 3, spd: 11, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 1 }, trait: { id: 'dough', skill: 'doughlash' }, bane: [{ fire: 1.2 }], drop: { meat: 0.3 },
      lore: ['길수록 오래 산다는 말을 듣고 계속 길어지는 중이다. 도마 근처에는 얼씬도 안 한다.', '한 턴에 가까이서와 멀리서 함께 맞으면 뚝 끊어진다. 한쪽에서만 맞으면 늘어나 앞줄을 후려친다.'],
    },
    skyrope: {
      name: '쌍동아줄', level: 43, role: 'back', def: 4, spd: 17, row: 1, gait: 'fly', strike: 'bash', stances: { normal: 1 }, skills: { ropewhip: 0.35 }, trait: { id: 'hoist' }, bane: [{ fire: 1.4 }], drop: { wine: 0.15 },
      lore: ['튼튼한 줄과 썩은 줄이 한 몸이다. 잡아 보라고 내릴 때마다 저도 조마조마하다.', '턴마다 곁의 적 하나를 끌어올린다. 썩은 줄일 때 치면 끌려 올라간 것이 떨어져 무너진다.'],
    },
    topstudent: {
      name: '모범생', level: 43, role: 'back', def: 3, spd: 18, row: 1, strike: 'bash', stances: { normal: 1 }, skills: { chalkshot: 0.35 }, trait: { id: 'drill' }, bane: [{ ice: 1.3 }], drop: { talisman: 0.12 },
      lore: ['이름에 범이 들었으니 들어왔다. 모두가 저를 따라 하는 것은 저 말고 답을 아는 이가 없어서다.', '턴마다 자세를 하나 들면 곁의 적이 모두 따라 잡는다. 이것을 먼저 잡거나 굳히면 모두 흐트러진다.'],
    },
  },
  king: 'tolltiger',
  lord: {
    name: '떡 찾는 호랑이', title: '백엿새를 더 선', level: 44, hp: 7.2, atk: 2.4, def: 9, spd: 12, exp: 62, strike: 'claw', stances: { normal: 5, assault: 1 }, bane: [{ fire: 1.1 }],
    rule: { kind: 'toll', most: 3, pounce: 'cakepounce', swells: 0.3, down: '무릎이 풀려 주저앉았다', moves: { pawdrop: 0.35, tailbrush: 0.25 } },
    lore: ['고개를 넘는 이마다 떡을 달라고 한다. 하나만이라고 해 놓고 하나로 끝난 적이 없다.', '한 사람을 짚고 떡을 부른다. 짚이지 않은 사람이 쉬거나 물건을 쓰면 저마다 떡 하나를 준 것이다. 호랑이는 맨 나중에 움직여, 부른 만큼 주었으면 받아먹고 다음에는 하나를 더 부른다. 모자라면 짚은 사람을 덮치고, 받아먹은 수만큼의 턴 동안 주저앉는다. 많이 먹일수록 세게 덮치니, 짚인 사람이 수비로 막을 때 일부러 주지 않는다.'],
    before: [
      show('tend'),
      tell('산군이 말없이 호랑이의 다리를 주무르고 있다.'),
      say('tolltiger', '교대냐? ……아니구나.'),
      say('tolltiger', '밤마다 올라와서 저러고 있다. 말은 한마디도 안 하고.'),
      tell('산군이 고개를 돌린다. 손은 멈추지 않는다.'),
      say('tolltiger', '그래도 고개는 지켜야지. 어흥! 떡 하나 주면 안 잡아먹지!'),
      say('tolltiger', '……정말 하나만이다.', 'beg'),
    ],
    after: [
      show('tend'),
      say('tolltiger', '백엿새를 더 섰다. 무릎이 다 풀렸구나.'),
      say('sangun', '……안 아프냐.'),
      say('tolltiger', '이제야 묻느냐. 떡이나 다오.', 'beg'),
      sfx('page'),
      tell('호랑이가 도장을 찍자, 지운 칸의 먹이 스르르 걷힌다.'),
      tell('그림자밟기가 그 밑의 글을 오래 내려다본다.', { other: 'rogue' }),
      tell('그 밑의 글을 오래 내려다본다.', { hero: 'rogue' }),
      tell('“열두 해에 한 번 불리느니 매일 불릴래. 빈자리는 띠 없는 놈들 줘.”'),
      say('sangun', '……매일이라.', 'warm'),
      tell('호랑이가 달을 가리킨다. 달에서 떡 치는 소리가 난다.'),
      show('gone'),
    ],
  },
  skills: {
    scaledust: { name: '비늘 가루 날리기', fx: 'stripedust', reach: 'front', power: 0.85 },
    doughlash: { name: '길게 후려치기', fx: 'doughlash', reach: 'front', power: 0.95 },
    ropewhip: { name: '줄 끝으로 후려치기', fx: 'coil', reach: 'any', power: 1.2 },
    chalkshot: { name: '분필 던지기', fx: 'chalkdart', reach: 'any', power: 1.25 },
    pawdrop: { name: '앞발로 짚기', fx: 'pawdrop', reach: 'near', power: 1.5 },
    tailbrush: { name: '꼬리로 쓸기', fx: 'gust', reach: 'front', power: 0.9 },
    cakepounce: { name: '떡 대신 덮치기', fx: 'cakepounce', reach: 'any', power: 1.5 },
  },
  spirit: 'longeye',
  plea: { title: '가래떡이 안 끊깁니다', who: '떡국담당', day: '새해 2일째', text: '썰려고 잡았더니 고개 끝까지 늘어나며 도망갔습니다. 가래떡 여섯만 썰어 와 주세요.', mob: 'ricelog', n: 6, reward: { coins: 1650, items: { meat: 6 } }, thanks: '떡국을 끓였습니다. 그릇 밖으로 자꾸 나오려고 합니다.' },
};

const moonmill: DenDef<'moonmill'> = {
  name: '달 방앗간', land: 'void', song: 'lake', since: 1, ring: 'zodiac', after: 'tolltiger', advise: 44, shape: 'open',
  enter: [
    tell('달 방앗간. 떡가루가 눈처럼 쌓였다. 발밑에 버들골이 조그맣게 보인다.'),
    either(say('mage', '저기 우리 집 지붕이에요!', 'smile'), say('rogue', '높음. 떨어지면 오래 떨어짐.', 'surprise')),
  ],
  props: { ricecakes: { count: 2, shade: [1, 1] }, mortar: { count: 1, shade: [1, 1] }, sacks: { count: 2, shade: [1, 0] }, moontree: { count: 2, shade: [1, 2] }, bucket: { count: 1, shade: [0, 0] }, drying: { count: 1, shade: [1, 1] }, lamp: { count: 3, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 40 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 20,
  floor: { w: 32, h: 28, count: 5, chests: 2, groups: [['mallet', 'stonemortar'], ['mallet', 'claypot'], ['claypot', 'crescent'], ['stonemortar', 'crescent'], ['claypot', 'claypot'], ['mallet', 'stonemortar', 'claypot'], ['stonemortar', 'claypot', 'crescent']] },
  mobs: {
    mallet: {
      name: '떡메', level: 44, role: 'heavy', def: 5, spd: 12, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 1 }, trait: { id: 'pound', skill: 'malletdrop' }, bane: [{ fire: 1.3 }], drop: { meat: 0.2 },
      lore: ['내려찍고 나면 그제야 떡이 없던 것을 안다. 박자는 맞았으니 괜찮다고 한다.', '한 사람을 크게 내리찍고 다음 턴에는 다시 들린다. 수비로 받으면 튕겨 나가 곁의 적을 친다.'],
    },
    stonemortar: {
      name: '돌절구', level: 44, role: 'stout', def: 9, spd: 7, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, guard: 1 }, skills: { mortarroll: 0.35 }, trait: { id: 'tipover' }, bane: [{ ice: 1.2 }], drop: { meat: 0.2 },
      lore: ['토끼가 천 번을 찧어도 꿈쩍하지 않았다. 넘어진 적이 없어서 일어나는 법도 모른다.', '맹공으로 친 것만 온전히 듣는다. 한 턴에 두 사람이 맹공으로 치면 엎어져 다음 턴까지 쉰다.'],
    },
    crescent: {
      name: '초승달', level: 44, role: 'swift', def: 3, spd: 24, row: 1, gait: 'fly', strike: 'bite', stances: { normal: 5, first: 1 }, skills: { moonnip: 0.4 }, trait: { id: 'moonpick' }, bane: [{ bolt: 1.3 }], drop: { talisman: 0.12 },
      lore: ['둥근 것만 보면 한 입 베어 물고 싶다. 저도 보름이 되면 부끄러워할 일이다.', '체력이 가장 온전한 사람을 노린다. 하나도 다치지 않은 사람은 훨씬 아프게 문다.'],
    },
    claypot: {
      name: '토기', level: 44, role: 'plain', def: 2, spd: 15, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, assault: 1 }, skills: { potbump: 0.35 }, trait: { id: 'shards' }, bane: [{ bolt: 1.3 }], drop: { wine: 0.15 },
      lore: ['토끼인 줄 알고 불려 왔다. 한 획이 모자란 것을 아직 아무도 말해 주지 않았다.', '직접 때려 깨뜨린 사람은 다음 턴에 조각을 줍느라 나서지 못한다. 쉬어도 되는 사람이 깬다.'],
    },
  },
  king: 'moonhare',
  lord: {
    name: '떡 찧는 토끼', title: '사과 떡을 천 개째 치는', level: 45, hp: 6.8, atk: 2.6, def: 9, spd: 12, exp: 64, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 1 }, bane: [{ ice: 1.1 }],
    rule: {
      kind: 'beat', rounds: 3, falls: 2, lifts: 1.5, rests: [0.2, 0.5, 0.3], misses: 'poundmiss', down: '주저앉아 떡을 먹는다',
      names: { hit: '쿵', rest: '떡' }, moves: { malletswing: 0.35, flourtoss: 0.3 },
    },
    lore: ['열두 해에 한 번뿐인 날에 늦었다. 미안해서 떡을 치고, 떡이 모자라 또 못 내려왔다.', '턴마다 박자를 부른다. 첫째로 나선 사람이 첫 박자, 둘째가 둘째 박자다. 쿵에는 치고, 떡에는 치지 않는다. 떡을 맞춘 바로 다음 쿵은 훨씬 아프게 들어간다. 모두 맞으면 한 판이고, 세 판을 맞추면 주저앉아 쉰다. 틀린 사람은 턴이 끝날 때 떡메에 찧인다.'],
    before: [
      say('moonhare', '쿵, 떡! 쿵, 떡! ……아, 죄송해요. 소리 질렀어요.'),
      either(say('taoist', '이 많은 떡을 다 어디에 쓰십니까.', 'surprise'), say('warrior', '떡을 왜 이렇게 많이 쳐?', 'surprise')),
      say('moonhare', '늦어서요. 집집마다 돌릴 사과 떡이에요.'),
      tell('떡마다 글자가 찍혀 있다. 미안. 미안. 미안.'),
      say('moonhare', '천 개만 더 치면 돼요. 쿵엔 치고 떡엔 손 떼 주세요!'),
    ],
    after: [
      say('moonhare', '다 쳤네요. ……이제 안 내려갈 핑계가 없어요.'),
      say('moonhare', '열두 해에 한 번뿐인 날에 늦었어요. 무슨 낯으로 해를 져요.'),
      say('rogue', '매일 부르면 늦을 수가 없음.', undefined, { other: 'rogue' }),
      own('rogue', '매일 부르면 늦을 수가 없어요.', '늦으면 내일 또 부르면 돼요.'),
      tell('토끼의 한쪽 귀가 선다.'),
      say('moonhare', '……내일도 불러 줘요?'),
      either(say('warrior', '모레도!', 'laugh'), say('mage', '모레도요!', 'smile')),
      ...always('taoist', '뱀 어른이 이런 수수께끼를 내셨습니다.', '뱀 어른이 이런 수수께끼를 내셨습니다.'),
      tell('“날마다 문 앞에 와 놓고, 문 열리는 날만 없는 것은?”'),
      say('moonhare', '……저였네요.', 'smile'),
      tell('토끼가 마지막 도장을 찍고 떡 보따리를 멘다.'),
    ],
  },
  skills: {
    malletdrop: { name: '번쩍 들렸다 내리찍기', fx: 'slam', reach: 'any', power: 1.5 },
    mortarroll: { name: '쿵 굴러 찍기', fx: 'quake', reach: 'near', power: 1.35 },
    moonnip: { name: '뾰족하게 물기', fx: 'moonnip', reach: 'any', power: 1.25 },
    potbump: { name: '머리로 콩', fx: 'bash', reach: 'near', power: 1.25 },
    malletswing: { name: '떡메 휘두르기', fx: 'bigmallet', reach: 'near', power: 1.5 },
    flourtoss: { name: '떡가루 뿌리기', fx: 'flourcloud', reach: 'front', power: 0.9 },
    poundmiss: { name: '박자 놓친 떡메', fx: 'bigmallet', reach: 'any', power: 0.35 },
  },
  spirit: 'offbeat',
  plea: { title: '떡메가 혼자 뜁니다', who: '손목시큰함', day: '새해 2일째', text: '박자를 맞춘다고 혼자서 쿵덕거리며 마당을 휩씁니다. 떡메 다섯만 내려놓게 해 주세요.', mob: 'mallet', n: 5, reward: { coins: 1700, items: { talisman: 3 } }, thanks: '손목은 나았습니다. 떡은 이제 사 먹기로 했습니다.' },
};

/** 도장을 찍어 주는 차례. 앞의 여덟 곳 뒤에 이어지고, 여기서 끝난다 */
export const ZODIAC3 = { dashlane, bellhill, ricepass, moonmill };
