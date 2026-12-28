import type { ClassId } from '../../core/types';
import { either, own, say, tell, type Step } from '../story/step';
import type { DenDef } from './def';

// 새해의 책력에 도장을 찍어 줄 열두 띠의 마당 가운데 앞의 네 곳. 신마다 설 놀이 하나로 겨룬다

/** 그 사람이 꼭 하는 말. 그가 주인공이면 제 입으로 한다 */
export const always = (cls: ClassId, mate: string, hero = mate): Step[] => [say(cls, mate, 'normal', { other: cls }), own(cls, hero)];
/** 도적이 신마다 묻는 말 */
const why = (mate: string, hero: string): Step[] => always('rogue', mate, hero);

const kitehill: DenDef<'kitehill'> = {
  name: '연 날리는 언덕', land: 'void', song: 'meadow', since: 1, ring: 'zodiac', after: 'finalking', advise: 33, shape: 'open',
  enter: [
    tell('연 날리는 언덕. 바람이 한쪽으로만 분다. 굵은 줄 하나가 구름 속으로 뻗었다.'),
    either(say('warrior', '저 줄 끝에 뭐가 있는 거야? 엄청 큰데!', 'surprise'), say('mage', '연이 저렇게 커요? 비늘도 있는데요.', 'surprise')),
  ],
  props: { kites: { count: 2, shade: [0, 2], moves: { order: [0, 1], fps: 3 } }, rack: { count: 1, shade: [1, 0] }, spools: { count: 2, shade: [0, 0] }, windsock: { count: 1, shade: [0, 1] }, tree: { count: 2, shade: [1, 2] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 3 }, light: { up: 36 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 24,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['stingkite', 'stingkite'], ['dragonlet', 'stingkite'], ['shieldkite', 'stingkite'], ['shieldkite', 'dragonlet'], ['reelspool', 'stingkite', 'dragonlet'], ['shieldkite', 'reelspool', 'stingkite'], ['shieldkite', 'reelspool', 'dragonlet']] },
  mobs: {
    stingkite: {
      name: '가오리연', level: 33, role: 'swift', spd: 26, evade: 0.05, row: 0, gait: 'fly', strike: 'bash', stances: { normal: 5, first: 2 }, skills: { tailspin: 0.35 }, trait: { id: 'tug' }, bane: [{ fire: 1.4 }], drop: { talisman: 0.1 },
      lore: ['세상에서 제가 가장 높이 난다고 믿는다. 줄이 있다는 말은 못 들은 척한다.', '줄을 당길수록 크게 휘청인다. 맹공 자세인 사람이 많을수록 연이 더 다친다.'],
    },
    shieldkite: {
      name: '방패연', level: 33, role: 'stout', def: 10, spd: 12, row: 0, gait: 'fly', strike: 'bash', stances: { normal: 4, guard: 3 }, skills: { framepush: 0.3 }, trait: { id: 'windguard' }, bane: [{ fire: 1.3 }], drop: { wine: 0.15 },
      lore: ['가운데에 구멍이 뻥 뚫렸다. 바람이 그리로 빠져나가 밀리지 않는다.', '서 있는 동안 저희 편이 모두를 때리는 기술에 덜 다친다. 하나씩 치거나 이것부터 잡는다.'],
    },
    reelspool: {
      name: '얼레', level: 33, role: 'back', spd: 20, row: 1, strike: 'bash', stances: { normal: 5, first: 1 }, skills: { linelash: 0.3 }, trait: { id: 'reel' }, bane: [{ fire: 1.3 }], drop: { wine: 0.12 },
      lore: ['연이 높이 뜰수록 손이 바쁘다. 연이 없는 날에는 빈 줄을 감는다.', '턴마다 곁의 적 하나를 끌어당겨 먼저 움직이게 한다. 끌리는 것이 누구인지 머리 위에 뜬다.'],
    },
    dragonlet: {
      name: '새끼용', level: 34, role: 'plain', def: 6, spd: 17, row: 0, strike: 'claw', stances: { normal: 5, assault: 2 }, skills: { beanfire: 0.45 }, trait: { id: 'hiccup' }, bane: [{ ice: 1.3 }], drop: { meat: 0.2 },
      lore: ['불을 뿜고 싶은데 딸꾹질이 먼저 나온다. 물을 거꾸로 마셔 보는 중이다.', '세 턴마다 딸꾹질을 한다. 그 턴에는 아무것도 못 하고 훨씬 더 다친다. 한 턴 전에 목을 가다듬는다.'],
    },
  },
  king: 'kitedragon',
  lord: {
    name: '연 날리는 용', title: '줄에 매인 것이 아니라는', level: 34, hp: 7.6, atk: 1.9, def: 12, spd: 15, exp: 52, gait: 'fly', strike: 'bite', stances: { normal: 1 }, bane: [{ ice: 1.2 }],
    rule: {
      kind: 'kite', top: 7, sweet: [4, 5], start: 3, winds: [{ by: -2, name: '내리바람' }, { by: -1, name: '잔바람' }, { by: 0, name: '고요' }, { by: 1, name: '산들바람' }, { by: 2, name: '된바람' }],
      soft: 1.35, holds: 3, down: '제 줄에 감겨 있다', falls: 2, snap: 'linedrop', hint: '줄이 끊겨 내리꽂히려 한다', reeled: 'reelin', moves: { cloudbite: 0.3, longwind: 0.25 },
    },
    lore: ['하늘에서 가장 높은 어른이다. 연을 날리는 줄 알았는데, 줄에 매인 쪽이 용이다.', '바람과 자세를 더해 줄이 당겨지고 늦춰진다. 맹공은 한 칸 당기고 수비는 한 칸 늦춘다. 가운데 두 칸에 있으면 용이 더 다치고, 세 턴을 지키면 제 줄에 감긴다. 너무 당기면 끊어지고, 너무 늦추면 한 사람이 감긴다.'],
    before: [
      say('kitedragon', '누가 내 하늘에 줄도 안 매고 왔느냐.'),
      either(say('warrior', '줄? 매여 있는 건 너 아냐?', 'surprise'), say('mage', '저기, 줄에 매이신 건 용 할아버지 같은데요.', 'surprise')),
      say('kitedragon', '……바람을 타는 것이다. 매인 것이 아니고.', 'abash'),
      say('kitedragon', '당기면 오르고 늦추면 내린다. 너무 당기면 끊어지고!'),
    ],
    after: [
      say('kitedragon', '허허, 줄이 다 엉켰구나. 누가 좀 풀어 다오.', 'abash'),
      tell('줄을 풀어 주자 용이 책력에 도장을 찍는다.'),
      say('kitedragon', '늪에서 후배가 하나 올라왔더라. 하루가 모자랐다던데.', undefined, { flag: 'dragon' }),
      say('kitedragon', '토끼라면 못 봤다. 빈 지게가 하늘을 거꾸로 건너는 건 봤지.'),
      either(say('taoist', '거꾸로라면, 해 뜨는 쪽으로 되돌아갔다는 말씀입니까.', 'surprise'), say('mage', '거꾸로요? 해 뜨는 쪽으로 되돌아간 거예요?', 'surprise')),
      ...why('왜 고양이는 없음?', '왜 고양이는 없어요?'),
      say('kitedragon', '하늘에서는 못 봤다. 지붕에서는 봤다.'),
    ],
  },
  skills: {
    tailspin: { name: '꼬리 휘감아 돌기', fx: 'kitegust', reach: 'any', power: 1.25 },
    framepush: { name: '살대로 밀어붙이기', fx: 'slam', reach: 'near', power: 1.3 },
    linelash: { name: '줄 끝으로 치기', fx: 'reelwind', reach: 'any', power: 1.1, gives: { status: 'frost', turns: 1, chance: 0.4 } },
    beanfire: { name: '콩알만 한 불', fx: 'hiccup', reach: 'any', power: 1.35, elem: 'fire' },
    linedrop: { name: '줄 끊고 덮치기', fx: 'linesnap', reach: 'all', power: 1.25 },
    reelin: { name: '줄 감기', fx: 'reelwind', reach: 'any', power: 0 },
    cloudbite: { name: '구름째 물기', fx: 'bite', reach: 'any', power: 1.4 },
    longwind: { name: '긴 숨 불기', fx: 'kitegust', reach: 'all', power: 0.8 },
  },
  spirit: 'gustcall',
  plea: { title: '연이 저를 날렸습니다', who: '줄잡이', day: '새해 2일째', text: '연을 날리러 갔는데 정신을 차리니 제가 날고 있었습니다. 가오리연 여섯만 내려 주세요.', mob: 'stingkite', n: 6, reward: { coins: 1150, items: { talisman: 2 } }, thanks: '땅이 이렇게 좋은 줄 몰랐습니다. 지붕까지는 좋았습니다.' },
};

const longporch: DenDef<'longporch'> = {
  name: '긴 대청마루', land: 'void', song: 'foxden', since: 1, ring: 'zodiac', after: 'kitedragon', advise: 34, shape: 'cave',
  enter: [
    tell('긴 대청마루. 문을 열면 또 문이다. 안쪽에서 누가 옛이야기를 한다.'),
    either(say('mage', '이야기 소리예요! 호랑이가 떡을 달라는 데까지 왔어요.', 'smile'), say('rogue', '마루가 따뜻함. 여기 눕고 싶음.', 'smile')),
  ],
  props: { brazier: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 3 }, light: { up: 20 } }, chest: { count: 1, shade: [1, 1] }, tray: { count: 2, shade: [0, 0] }, cushions: { count: 2, shade: [0, 1] }, loom: { count: 1, shade: [1, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 34 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 14,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['slysnake', 'snakeberry'], ['dicesnake', 'snakeberry'], ['silkpython'], ['slysnake', 'dicesnake'], ['silkpython', 'snakeberry'], ['slysnake', 'dicesnake', 'snakeberry'], ['silkpython', 'dicesnake']] },
  mobs: {
    slysnake: {
      name: '능구렁이', level: 34, role: 'plain', def: 5, spd: 19, row: 0, gait: 'slide', strike: 'bite', stances: { normal: 5, counter: 2 }, skills: { slybite: 0.35 }, trait: { id: 'sidelong' }, bane: [{ ice: 1.4 }], drop: { wine: 0.15 },
      lore: ['무엇을 물어도 딴청이다. 약과가 어디 갔는지는 정말 모른다고 한다.', '보고 있는 사람이 아니라 그다음 자리 사람을 문다. 누구를 보는지 읽고 한 자리 옮겨 막는다.'],
    },
    silkpython: {
      name: '비단뱀', level: 35, role: 'heavy', def: 8, spd: 9, row: 0, gait: 'slide', strike: 'bash', stances: { normal: 5, assault: 2 }, skills: { silkroll: 0.4 }, trait: { id: 'long' }, bane: [{ ice: 1.3 }], drop: { meat: 0.3 },
      lore: ['온몸이 옷감이다. 끝에서 끝까지 보여 주려면 반나절이 걸린다.', '몸이 길어 모두를 때리는 기술에는 더 크게 다친다.'],
    },
    snakeberry: {
      name: '뱀딸기', level: 34, role: 'larva', spd: 13, row: 1, gait: 'hop', strike: 'bash', stances: { normal: 1 }, trait: { id: 'mellow' }, bane: [{ fire: 1.3 }], drop: { meat: 0.15 },
      lore: ['덜 익어서 심통이 났다. 뱀은 먹지 않는다는데 아무도 물어보지 않았다.', '세 턴이면 빨갛게 익는다. 익은 것을 쓰러뜨리면 모두 체력을 되찾는다. 그 전에 쓰러뜨리면 시기만 하다.'],
    },
    dicesnake: {
      name: '뱀주사위', level: 34, role: 'plain', def: 4, spd: 16, row: 0, gait: 'slide', strike: 'dice', stances: { normal: 1 }, trait: { id: 'dice' }, bane: [{ bolt: 1.4 }], drop: { talisman: 0.1 },
      lore: ['무엇이든 주사위로 정한다. 아침을 먹을지도, 먹은 것을 뱉을지도.', '턴마다 눈이 나온다. 눈이 클수록 아프게 때리고, 하나가 나오면 헛디뎌 더 다친다.'],
    },
  },
  king: 'riddlesnake',
  lord: {
    name: '문제 내는 뱀', title: '답을 적어 둔 데를 잊은', level: 35, hp: 7, atk: 1.85, def: 8, spd: 14, exp: 53, gait: 'slide', strike: 'bite', stances: { normal: 5, guard: 1 }, bane: [{ ice: 1.2 }],
    rule: {
      kind: 'riddle', marks: 3, soft: 1.35, falls: 2, says: { fresh: '수수께끼를 낸다', again: '한 번 더 묻는다', bites: '한 번 더 물려 한다', both: '한 번 더 묻고 더 문다' }, down: '답을 찾느라 허물을 뒤진다', seal: 'rightseal', moves: { grannybite: 0.35, sleeptale: 0.2 },
      quiz: [
        { id: 'rest', asks: ['아무것도 안 하는데 기운이 나는 것은?', '일 안 하고 숨만 쉬면 차는 것은?'], hint: '한 사람이 쉬면 된다' },
        { id: 'guard', asks: ['몸을 웅크려 덜 아프게 맞는 것은?', '거북이가 날 때부터 잘하는 것은?'], hint: '한 사람이 수비 자세를 잡으면 된다' },
        { id: 'counter', asks: ['먼저 안 치고, 맞으면 되갚는 것은?', '한 대 맞아야 손이 나가는 것은?'], hint: '한 사람이 반격 자세를 잡으면 된다' },
        { id: 'first', asks: ['빈틈을 보여도 먼저 치는 것은?', '남보다 늦으면 이름이 틀리는 것은?'], hint: '한 사람이 선공 자세를 잡으면 된다' },
        { id: 'heal', asks: ['마력으로 아픈 데를 낫게 하는 것은?', '약손인데 손은 안 대는 것은?'], hint: '한 사람이 회복 기술을 쓰면 된다' },
        { id: 'fire', asks: ['먹을수록 커지고 마시면 죽는 것은?', '나무를 먹고 재만 남기는 것은?'], hint: '불 기술을 쓰면 된다' },
        { id: 'ice', asks: ['물인데 못 마시는 것은?', '추우면 단단하고 더우면 우는 것은?'], hint: '얼음 기술을 쓰면 된다' },
        { id: 'bolt', asks: ['빛이 먼저 가고 소리가 뒤따르는 것은?', '하늘이 한 번 긋고 마는 금은?'], hint: '번개 기술을 쓰면 된다' },
        { id: 'solo', asks: ['다들 보고만 있고 하나만 치는 것은?', '떡메는 하나, 구경꾼은 셋. 몇이 치나?'], hint: '한 사람만 나서서 친다. 나머지는 쉬거나 고친다' },
        { id: 'alike', asks: ['모두 거울처럼 똑같이 서는 것은?', '여럿인데 자세는 하나뿐인 것은?'], hint: '모두 같은 자세를 잡으면 된다' },
      ],
    },
    lore: ['밤마다 옛이야기를 들려준다. 끝을 자주 잊어서 이야기마다 끝이 여럿이다.', '턴마다 수수께끼를 하나 낸다. 답은 말이 아니라 이번 턴에 하는 일이다. 맞히면 뱀이 말문이 막혀 다음 턴에 더 다치고, 셋을 맞히면 답을 찾느라 정신이 없다. 못 맞히면 한 번 더 문다.'],
    before: [
      say('riddlesnake', '어이구, 왔니. 아랫목에 앉으렴. 옛이야기 하나 들을래?'),
      either(say('mage', '네! 옛날이야기 좋아해요!', 'smile'), say('warrior', '할머니, 우리 바쁜데!', 'surprise')),
      say('riddlesnake', '할미가 묻고 너희가 맞히는 거란다. 입 말고 몸으로.'),
      say('riddlesnake', '맞힐 때마다 동그라미를 쳐 주마. 답은…… 어디 적어 뒀더라.', 'forgot'),
    ],
    after: [
      say('riddlesnake', '호호, 할미가 답을 찾기도 전에 끝내 버렸네.', 'forgot'),
      tell('뱀이 허물을 뒤적이다가 책력에 도장을 찍는다.'),
      say('riddlesnake', '하나만 더 묻자꾸나. 이건 할미도 답을 모르겠더구나.'),
      say('riddlesnake', '날마다 문 앞에 와 놓고, 문 열리는 날만 없는 것은?'),
      either(say('taoist', '……어쩐지 아는 이의 이야기 같습니다.', 'sad'), say('rogue', '어려움. 답이 뭐임?')),
      ...why('여기도 고양이는 없음?', '여기도 고양이는 없어요?'),
      say('riddlesnake', '그것도 문제란다. 열둘에는 없는데 아랫목에는 있는 게 뭘까?'),
      ...always('mage', '너구리도 없어요!'),
    ],
  },
  skills: {
    slybite: { name: '딴 데 보며 물기', fx: 'bite', reach: 'any', power: 1.3 },
    silkroll: { name: '비단으로 휘감기', fx: 'silkwind', reach: 'front', power: 0.95 },
    rightseal: { name: '맞았다고 동그라미 치기', fx: 'rightseal', reach: 'any', power: 0 },
    grannybite: { name: '아프지 않게 문다는 것', fx: 'bite', reach: 'any', power: 1.45 },
    sleeptale: { name: '졸린 옛이야기', fx: 'skinscroll', reach: 'all', power: 0.45, gives: { status: 'drowsy', turns: 1, chance: 0.6 } },
  },
  spirit: 'snakebite',
  plea: { title: '약과 도둑을 찾습니다', who: '제사상차림', day: '새해 2일째', text: '상에 올릴 약과가 자꾸 없어집니다. 능구렁이 다섯만 털어 주세요. 다들 모른다고 합니다.', mob: 'slysnake', n: 5, reward: { coins: 1200, items: { wine: 4 } }, thanks: '약과는 못 찾았습니다. 부스러기는 찾았습니다.' },
};

const yutfield: DenDef<'yutfield'> = {
  name: '윷판 벌판', land: 'void', song: 'goblin', since: 1, ring: 'zodiac', after: 'riddlesnake', advise: 35, shape: 'open',
  enter: [
    tell('윷판 벌판. 땅에 흰 점이 커다랗게 찍혀 있다. 멀리서 먼지가 달려온다.'),
    either(say('warrior', '이 점, 윷판이야! 우리가 말이고!', 'surprise'), say('taoist', '저희가 윷판 위에 서 있는 모양입니다.', 'surprise')),
  ],
  props: { hay: { count: 2, shade: [1, 1] }, trough: { count: 1, shade: [1, 0] }, posts: { count: 2, shade: [1, 1] }, mats: { count: 1, shade: [1, 0] }, flags: { count: 1, shade: [0, 2] }, yuts: { count: 2, shade: [1, 0] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 3 }, light: { up: 18 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 22,
  floor: { w: 30, h: 26, count: 5, chests: 2, groups: [['pony', 'pony'], ['anemone', 'pony'], ['yutstick', 'yutstick'], ['stakemask', 'pony'], ['anemone', 'stakemask'], ['yutstick', 'yutstick', 'yutstick', 'yutstick'], ['stakemask', 'pony', 'anemone']] },
  mobs: {
    pony: {
      name: '조랑말', level: 35, role: 'plain', def: 5, spd: 24, row: 0, strike: 'kick', stances: { normal: 5, first: 2 }, skills: { trotbump: 0.35 }, trait: { id: 'kickback' }, bane: [{ bolt: 1.4 }], drop: { meat: 0.25 },
      lore: ['작다고 놀리면 뒷발부터 나간다. 놀리지 않아도 나간다.', '저보다 나중에 움직여 가까이서 치면 뒷발에 차인다. 먼저 치거나 멀리서 친다.'],
    },
    yutstick: {
      name: '윷가락', level: 35, role: 'throng', def: 3, spd: 18, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 1 }, trait: { id: 'toss' }, bane: [{ fire: 1.4 }], drop: { acorn: 0.3 },
      lore: ['넷이 똑같이 생겼다. 누가 도이고 누가 모인지 저희끼리도 헷갈린다.', '턴마다 엎어지거나 젖혀진다. 엎어진 것은 단단하다. 모두 같은 쪽이면 한 번씩 더 친다.'],
    },
    stakemask: {
      name: '말뚝이', level: 36, role: 'stout', def: 10, spd: 8, row: 0, strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { whipcrack: 0.35 }, trait: { id: 'hitch' }, bane: [{ fire: 1.3 }], drop: { wine: 0.2 },
      lore: ['말을 매어 두는 말뚝이 탈을 썼다. 탈이 하는 말과 말뚝이 하는 말이 다르다.', '고삐를 쥐고 있어, 서 있는 동안 선공 자세로도 먼저 움직이지 못한다. 이것부터 뽑는다.'],
    },
    anemone: {
      name: '말미잘', level: 35, role: 'back', spd: 14, row: 1, strike: 'bash', stances: { normal: 5, guard: 1 }, skills: { stingtap: 0.35 }, trait: { id: 'harbor' }, bane: [{ bolt: 1.4 }], drop: { wine: 0.12 },
      lore: ['이름에 말이 들었으니 저도 말이라고 한다. 귀는 종이로 오려 붙였다.', '턴마다 가장 다친 곁의 적을 촉수 속에 숨긴다. 숨은 것은 모두를 때리는 기술에만 맞는다.'],
    },
  },
  king: 'yuthorse',
  lord: {
    name: '윷 던지는 말', title: '늘 먼저 와서 심심한', level: 36, hp: 7.4, atk: 2.5, def: 10, spd: 20, exp: 54, strike: 'bash', stances: { normal: 5, assault: 2 }, bane: [{ bolt: 1.2 }],
    rule: { kind: 'yut', cells: 12, start: 6, names: ['도', '개', '걸', '윷', '모'], odds: [2, 3, 3, 2, 1], falls: 1, down: '멍석에 발이 감겼다', trample: 'matstomp', hint: '잡은 말을 밟으려 한다', home: { heal: 0.12, momentum: 10 }, laps: 1.5, throws: 'yutthrow', moves: { snortbutt: 0.35, dustrun: 0.2 } },
    lore: ['빨라서 늘 혼자 먼저 온다. 기다리는 동안 혼자 윷을 둔다.', '턴마다 직접 치러 나선 사람의 수만큼 우리 말이 간다. 아무도 나서지 않으면 모, 다섯 칸이다. 신의 말과 같은 칸에 서면 잡고, 신이 같은 칸으로 오면 잡힌다. 한 바퀴를 돌면 난다. 우리 말이 나면 모두 기운을 차리고, 신의 말이 나면 다음 턴에 더 세게 때린다.'],
    before: [
      say('yuthorse', '늦었어! 나는 벌써 와서 세 판 뒀어. 혼자서!'),
      either(say('rogue', '혼자 두면 누가 이김?'), say('warrior', '윷을 혼자 둬? 그럼 누가 이겨?', 'surprise')),
      say('yuthorse', '내가 이기지! ……내가 지기도 하고.'),
      say('yuthorse', '너희 넷이 윷가락이야. 나서는 수만큼 말이 간다!', 'glee'),
    ],
    after: [
      say('yuthorse', '졌다! 하하, 지는 게 이렇게 재밌었어?', 'glee'),
      tell('말이 책력에 도장을 찍고 안장을 벗는다. 안장이 흰 털로 하얗다.'),
      say('yuthorse', '토끼 털이야. 밤마다 하늘문까지 태워 줬거든.'),
      say('yuthorse', '백다섯 밤을 하루도 안 빼고. 해 뜨기 전날 밤만 안 탔어.'),
      either(say('warrior', '백다섯 밤을 오고, 딱 그날만?', 'surprise'), say('taoist', '백다섯 밤을 오시고, 꼭 그 밤만…….', 'sad')),
      ...why('고양이는 안 태워 줌?', '고양이는 안 태워 줬어요?'),
      say('yuthorse', '불러 봤지. 안 오더라. 고양이가 그렇지 뭐.'),
    ],
  },
  skills: {
    trotbump: { name: '종종걸음으로 받기', fx: 'slam', reach: 'near', power: 1.25 },
    whipcrack: { name: '채찍 휘두르기', fx: 'bash', reach: 'front', power: 0.9 },
    stingtap: { name: '톡 쏘기', fx: 'tendrils', reach: 'any', power: 1.1, gives: { status: 'frost', turns: 1, chance: 0.4 } },
    matstomp: { name: '윷판째 밟기', fx: 'hoofstamp', reach: 'all', power: 1.2 },
    yutthrow: { name: '윷 던지기', fx: 'yutthrow', reach: 'self', power: 0 },
    snortbutt: { name: '콧김 뿜고 받기', fx: 'slam', reach: 'near', power: 1.5 },
    dustrun: { name: '먼지 날리며 돌기', fx: 'hoofstamp', reach: 'front', power: 0.95 },
  },
  spirit: 'gallop',
  plea: { title: '윷가락이 가출했습니다', who: '윷놀이총무', day: '새해 2일째', text: '던졌더니 그대로 뛰어갔습니다. 윷가락 여덟만 붙잡아 주세요. 두 벌입니다.', mob: 'yutstick', n: 8, reward: { coins: 1250, items: { meat: 5 } }, thanks: '한 가락이 자꾸 모로 섭니다. 그래도 다 왔습니다.' },
};

const yarnyard: DenDef<'yarnyard'> = {
  name: '털실 뒷마당', land: 'void', song: 'ratden', since: 1, ring: 'zodiac', after: 'yuthorse', advise: 36, shape: 'wood',
  enter: [
    tell('털실 뒷마당. 실 한 가닥이 울타리를 넘고 지붕을 넘어 어디론가 이어진다.'),
    either(say('taoist', '밟지 않게 조심하시지요. 이어진 실입니다.'), say('rogue', '실뭉치임. 굴리고 싶음. 참는 중임.', 'surprise')),
  ],
  props: { balls: { count: 2, shade: [1, 0] }, line: { count: 1, shade: [1, 1] }, basket: { count: 2, shade: [0, 0] }, jar: { count: 1, shade: [1, 0] }, chair: { count: 1, shade: [0, 1] }, lamp: { count: 3, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 22 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 18,
  floor: { w: 30, h: 28, count: 5, chests: 2, groups: [['sock', 'sock'], ['onion', 'alleycat'], ['skein', 'onion'], ['sock', 'sock', 'skein'], ['onion', 'onion'], ['skein', 'onion', 'alleycat'], ['sock', 'sock', 'onion']] },
  mobs: {
    sock: {
      name: '양말', level: 36, role: 'plain', spd: 18, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, first: 1 }, skills: { heelkick: 0.3 }, trait: { id: 'parted' }, bane: [{ fire: 1.4 }], drop: { wine: 0.12 },
      lore: ['짝이 있어야 마음이 놓인다. 빨래만 하면 하나가 없어진다.', '한 짝만 남은 채 턴이 끝나면 남은 짝도 떠난다. 둘 다 얻으려면 한 턴에 쓰러뜨린다.'],
    },
    skein: {
      name: '뜨개실', level: 36, role: 'back', spd: 15, row: 1, strike: 'bash', stances: { normal: 5, guard: 1 }, skills: { yarnbind: 0.3 }, trait: { id: 'snarl' }, bane: [{ fire: 1.4 }], drop: { wine: 0.12 },
      lore: ['아무나 붙잡고 엮어 주고 싶어 한다. 엮인 쪽의 말은 듣지 않는다.', '턴마다 두 사람을 실로 잇는다. 한 사람이 맞으면 다른 사람도 얼마쯤 다친다. 둘 다 막거나 이것부터 잡는다.'],
    },
    onion: {
      name: '양파', level: 36, role: 'stout', def: 6, spd: 10, row: 0, strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { rollbump: 0.35 }, trait: { id: 'peel' }, bane: [{ ice: 1.3 }], drop: { meat: 0.2 },
      lore: ['속을 모르겠다는 말을 자주 듣는다. 까 보면 또 껍질이다.', '껍질이 남은 동안 한 대에 한 겹씩만 벗겨진다. 가까이서 벗기면 눈물이 나 앞이 흐려진다.'],
    },
    alleycat: {
      name: '길고양이', level: 36, role: 'swift', spd: 30, evade: 0.08, row: 0, strike: 'claw', stances: { normal: 1 }, trait: { id: 'aloof', wakes: '등을 세우고 하악질을 했다', leaves: { item: 'meat', how: '떡을 하나 물어다 놓고 담을 넘었다' } }, bane: [{ ice: 1.2 }], drop: { meat: 0.1 },
      lore: ['누구의 것도 아니다. 이름이 여럿인데 어느 이름에도 돌아보지 않는다.', '건드리지 않으면 세 턴 뒤 선물을 두고 떠난다. 건드리면 턴마다 두 번씩 할퀸다.'],
    },
  },
  king: 'yarnsheep',
  lord: {
    name: '실 뜨는 양', title: '뜰수록 줄어드는', level: 37, hp: 6.6, atk: 3.1, def: 8, spd: 9, exp: 55, strike: 'bash', stances: { normal: 5, guard: 1 }, bane: [{ fire: 1.25 }],
    rule: { kind: 'yarn', coats: 3, wool: 0.18, link: 'threadlink', falls: 2, down: '털이 다 풀려 오들오들 떤다', moves: { hornbump: 0.3, warmblanket: 0.2 } },
    lore: ['열두 해를 실로 이어 둔다. 제 털로 떠서, 뜰수록 양이 줄어든다.', '턴마다 두 사람의 차례를 짚는다. 그 차례로 잇달아 움직이면 털이 한 겹 풀린다. 어긋나면 털이 그대로 남아 때려도 덜 아파한다.'],
    before: [
      say('yarnsheep', '어서 와요오. 마침 손이 모자랐는데에.'),
      either(say('taoist', '저희 손이라도 괜찮으시다면 보태겠습니다.', 'smile'), say('warrior', '손이라면 여덟 개나 있어!', 'laugh')),
      say('yarnsheep', '둘씩 잇달아 걸어 줘요. 차례가 틀리면 엉켜요오.'),
      tell('실 끝을 따라가 보니 양의 털이다. 뜰수록 양이 줄어든다.'),
    ],
    after: [
      say('yarnsheep', '어머, 다 풀렸네. 아이 추워라.', 'bare'),
      tell('목도리를 둘러 주자 양이 책력에 도장을 찍는다.'),
      say('yarnsheep', '열두 해를 열두 가닥으로 이었는데요, 이상하죠오.'),
      say('yarnsheep', '늘 한 가닥이 남아요. 누구 것인지는 아무도 몰라요.'),
      ...why('그거 고양이 것 아님?', '그거 고양이 것 아니에요?'),
      say('yarnsheep', '이름에 양이 들었잖아요. 여태 내 방석에 앉은 줄 알았어요오.'),
      ...always('mage', '너구리에는 양도 안 들었는데요!'),
      tell('옆의 빈 방석이 따뜻하다. 방금까지 누가 앉아 있던 것처럼.'),
    ],
  },
  skills: {
    heelkick: { name: '뒤꿈치로 차기', fx: 'bash', reach: 'near', power: 1.25 },
    yarnbind: { name: '털실로 감기', fx: 'reelwind', reach: 'any', power: 1.05 },
    rollbump: { name: '굴러와 부딪치기', fx: 'slam', reach: 'near', power: 1.3 },
    threadlink: { name: '실 이어 주기', fx: 'threadlink', reach: 'any', power: 0 },
    hornbump: { name: '뿔로 받기', fx: 'slam', reach: 'near', power: 1.5 },
    warmblanket: { name: '무거운 담요 덮기', fx: 'yarncast', reach: 'front', power: 0.85, gives: { status: 'frost', turns: 1, chance: 0.5 } },
  },
  spirit: 'fleece',
  plea: { title: '양말이 늘 한 짝입니다', who: '빨래당번', day: '새해 2일째', text: '짝이 맞는 날이 없습니다. 양말 여섯 짝만 데려와 주세요. 되도록 짝을 맞춰서요.', mob: 'sock', n: 6, reward: { coins: 1300, items: { wine: 4 } }, thanks: '여섯 짝인데 짝이 하나도 안 맞습니다. 그냥 신겠습니다.' },
};

/** 도장을 찍어 주는 차례 */
export const ZODIAC = { kitehill, longporch, yutfield, yarnyard };
