import { either, say, tell } from '../story/step';
import type { DenDef } from './def';

// 호랑이굴에만 있는 사냥터 둘. 굴이 삼킨 것이 아니라 굴의 주인이 손수 꾸민 곳이라 지도에는 없다

const foldroom: DenDef<'foldroom'> = {
  name: '접어 둔 방', land: 'void', deep: 31, sign: 'cranes', advise: 48, shape: 'cave',
  enter: [
    tell('접어 둔 방. 아이들이 크면서 접어 둔 장난감이 가득하다.'),
    either(say('mage', '다 종이예요! 저 학들, 눈이 저희를 따라와요.', 'surprise'), say('rogue', '이름표가 달려 있음. 다 누가 갖고 놀던 거임.', 'sad')),
  ],
  props: { pinwheel: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 4 } }, scissors: { count: 1, shade: [0, 1] }, glue: { count: 1, shade: [0, 1] }, crayons: { count: 1, shade: [0, 1] }, stack: { count: 1, shade: [1, 0] }, cranes: { count: 2, shade: [1, 1] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 30 } } },
  seat: { shade: [2, 3], back: 1 }, scatter: 14,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['foldcrane', 'foldfrog'], ['ddakji', 'cupphone'], ['foldfrog', 'foldfrog'], ['ddakji', 'foldcrane'], ['foldfrog', 'cupphone', 'foldcrane'], ['ddakji', 'foldfrog', 'cupphone'], ['ddakji', 'foldfrog', 'foldcrane']] },
  mobs: {
    foldcrane: {
      name: '종이학', level: 48, role: 'back', spd: 28, evade: 0.05, row: 1, gait: 'fly', strike: 'claw', stances: { normal: 5, first: 2 }, skills: { creasedart: 0.4 }, trait: { id: 'wish' }, bane: [{ fire: 1.5 }], drop: { talisman: 0.15 },
      lore: ['천 마리를 채우면 소원이 이루어진다고 믿는다. 늘 한 마리가 모자란다.', '우리가 적을 칠 때마다 작은 학을 하나씩 접고, 다 채우면 적이 모두 기운을 되찾는다. 여러 번 치지 말고 센 한 방으로 친다. 불에 잘 탄다.'],
    },
    ddakji: {
      name: '딱지', level: 48, role: 'stout', def: 14, spd: 20, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { ddakjislam: 0.4 }, trait: { id: 'flip' }, bane: [{ fire: 1.4 }], drop: { acorn: 0.6 },
      lore: ['어느 골목의 왕딱지였다. 뒤집힌 적이 없다는 것이 자랑이다.', '살살 치면 절반만 다친다. 대신 센 한 방에는 홀랑 뒤집혀 쓰러진다. 맹공 자세로 가장 센 기술 하나를 먹인다.'],
    },
    foldfrog: {
      name: '종이개구리', level: 48, role: 'plain', def: 5, spd: 26, row: 0, gait: 'hop', strike: 'bash', stances: { normal: 4, first: 2 }, skills: { foldhop: 0.25 }, trait: { id: 'spring', skill: 'foldhop' }, bane: [{ fire: 1.4 }], drop: { wine: 0.15 },
      lore: ['엉덩이를 누르면 튀어 오른다. 누가 눌렀는지는 꼭 기억한다.', '가까이서 치면 그대로 튕겨 올라 뒷줄의 가장 약해진 사람을 덮친다. 멀리서 치거나 한 번에 쓰러뜨린다.'],
    },
    cupphone: {
      name: '실 나팔', level: 48, role: 'back', spd: 24, row: 1, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 2 }, skills: { cupcall: 0.45 }, trait: { id: 'wired' }, bane: [{ fire: 1.5 }], drop: { talisman: 0.12 },
      lore: ['종이 나팔 둘을 실로 이었다. 저쪽 끝에서는 아직 아무도 대답하지 않았다.', '이것에게 건 나쁜 상태는 실을 타고 곁의 적 모두에게 옮는다. 독이나 마비를 여기에 건다.'],
    },
  },
  king: 'papertiger',
  lord: {
    name: '종이 호랑이', title: '이 굴에서 제일 무섭다는', level: 53, hp: 10, atk: 2.4, def: 12, spd: 24, exp: 50, strike: 'claw', stances: { normal: 1 }, bane: [{ fire: 1.4 }],
    rule: {
      kind: 'boast', most: 5, rests: 5, firmer: 0.12, pounce: 'paperroar',
      real: ['어흥!', '꼿꼿이 섰다', '숨소리도 없다'], bluffs: ['어흥…… 멍!', '꼬리가 살랑거린다', '밑에 작은 발이 보인다'],
      open: 1.35, droops: 2, chars: 1, flat: 2, down: '멍멍!', moves: { paperpaw: 0.35 },
    },
    lore: ['어흥 소리가 가끔 멍으로 샌다. 제 꼬리를 보고 놀란다.', '정말 덮치는 턴과 무서운 척만 하는 턴이 섞인다. 머리 위의 말이나 살랑거리는 꼬리로 가려낸다. 척하는 턴에 수비하거나 쉬면 더 빳빳해지고, 겁내지 않고 치면 풀이 죽는다. 불에 데면 빨리 구겨진다.'],
    before: [
      say('papertiger', '어흥! 나는 이 굴에서 제일 무서운 호랑이다!'),
      either(say('warrior', '방금 멍 하지 않았냐?', 'surprise'), say('mage', '방금 멍 소리가 났어요.', 'surprise')),
      say('papertiger', '아니다! 호랑이도 가끔 그런…… 멍! 어흥!'),
      say('papertiger', '가까이 오지 마라. 종이가 찢어진, 아니, 잡아먹는다!'),
    ],
    after: [
      say('papertiger', '무서웠지? ……안 무서웠어?', 'pup'),
      either(say('warrior', '좀 무서웠어. 진짜야.', 'smile'), say('taoist', '무서웠습니다. 참말입니다.', 'smile')),
      say('papertiger', '나 하루밖에 못 놀았어. 접힌 지 하루 만에 잊혔거든.', 'pup'),
      say('papertiger', '산군님은 무서운 분 아니야. 버린 걸 못 버리는 분이야.', 'pup'),
      tell('강아지가 방울을 하나 떼어 준다. 꼬리가 바람개비처럼 돈다.'),
    ],
  },
  skills: {
    creasedart: { name: '접은 금 따라 찌르기', fx: 'creasedart', reach: 'any', power: 1.1 },
    ddakjislam: { name: '딱지치기', fx: 'ddakjislam', reach: 'near', power: 1.4 },
    foldhop: { name: '튕겨 올라 덮치기', fx: 'foldhop', reach: 'any', power: 1.1 },
    cupcall: { name: '귀에 대고 외치기', fx: 'cupcall', reach: 'any', power: 1, gives: { status: 'dizzy', turns: 1, chance: 0.5 } },
    paperroar: { name: '색종이 포효', fx: 'paperroar', reach: 'all', power: 1.25 },
    paperpaw: { name: '풀 묻은 앞발', fx: 'paperpaw', reach: 'any', power: 1.9, brace: true, gives: { status: 'frost', turns: 1, chance: 0.5 } },
  },
  charm: 'pupbell',
  gift: { name: '하룻강아지 방울', bold: 0.1, desc: '겁먹지 않고, 주인과 왕을 {bold%} 더 아프게 때린다' },
};

const tigeryard: DenDef<'tigeryard'> = {
  name: '산군의 뜰', land: 'void', deep: 41, sign: 'shoes', advise: 54, shape: 'cave',
  enter: [
    tell('산군의 뜰. 짝 없는 신발과 부르는 이 없는 이름표가 가지런히 쌓여 있다.'),
    either(say('rogue', '신발이 산더미임. 다 한 짝씩임.', 'surprise'), say('taoist', '아무도 찾으러 오지 않은 것들입니다.', 'sad')),
  ],
  props: { pine: { count: 2, shade: [1, 2] }, shoes: { count: 2, shade: [1, 0] }, bells: { count: 1, shade: [0, 1] }, tags: { count: 1, shade: [1, 0] }, kites: { count: 1, shade: [1, 0] }, persimmons: { count: 1, shade: [1, 1] }, lamp: { count: 2, shade: [0, 1], moves: { order: [0, 1], fps: 2 }, light: { up: 34 } } },
  seat: { shade: [3, 5], back: 1 }, scatter: 14,
  floor: { w: 28, h: 26, count: 5, chests: 2, groups: [['yukhon', 'gulgak'], ['iol', 'gulgak'], ['gotgam', 'gulgak'], ['gulgak', 'gulgak'], ['gotgam', 'gulgak', 'yukhon'], ['yukhon', 'gulgak', 'iol'], ['iol', 'gulgak', 'gotgam']] },
  mobs: {
    gulgak: {
      name: '굴각', level: 54, role: 'heavy', def: 15, spd: 23, row: 0, strike: 'bash', stances: { normal: 4, assault: 3 }, skills: { potswing: 0.4 }, trait: { id: 'famine' }, bane: [{ ice: 1.2 }], drop: { meat: 0.4 },
      lore: ['호랑이를 앞장서 모신다는 첫째 창귀다. 부엌에만 들어가면 솥을 핥는다.', '서 있는 동안 우리까지 배가 고파 되찾는 체력이 크게 준다. 고치기보다 이것부터 잡는다.'],
    },
    iol: {
      name: '이올', level: 54, role: 'back', def: 6, spd: 34, evade: 0.08, row: 1, strike: 'claw', stances: { normal: 5, first: 2 }, skills: { trapsnap: 0.4 }, trait: { id: 'unstring' }, bane: [{ fire: 1.3 }], drop: { wine: 0.15 },
      lore: ['덫만 보면 풀어 버리는 둘째 창귀다. 노리개도 덫인 줄 안다.', '서 있는 동안 우리 노리개의 끈이 모두 풀려 듣지 않는다. 뒷줄에 숨으니 멀리서 먼저 잡거나 굳힌다.'],
    },
    yukhon: {
      name: '육혼', level: 54, role: 'back', def: 6, spd: 31, row: 1, gait: 'fly', strike: 'bash', stances: { normal: 5, first: 1 }, skills: { nametags: 0.4 }, trait: { id: 'namecall' }, bane: [{ fire: 1.3 }], drop: { talisman: 0.15 },
      lore: ['문밖에서 아는 목소리로 이름을 부르는 셋째 창귀다. 세 번은 부른다.', '이름이 불린 사람이 그 턴에 나서서 치면 대답한 것이 되어 홀린다. 불린 사람은 쉬거나, 물건을 쓰거나, 반격 자세로 기다린다.'],
    },
    gotgam: {
      name: '곶감', level: 54, role: 'stout', def: 8, spd: 21, row: 1, gait: 'hop', strike: 'bash', stances: { normal: 5, guard: 3 }, skills: { sugarpuff: 0.5 }, trait: { id: 'dread', leaves: { item: 'meat', how: '떡 하나를 두고 굴러갔다' } }, bane: [{ ice: 1.2 }], drop: { meat: 0.25 },
      lore: ['우는 아이의 울음을 뚝 그치게 했다는 그 곶감이다. 호랑이도 이것만은 무서워한다.', '서 있는 동안 곁의 적이 겁을 내어 덜 아프게 때린다. 맨 나중까지 남겨 둔다. 혼자 남으면 떡을 두고 떠난다.'],
    },
  },
  king: 'sangun',
  lord: {
    name: '산군', title: '버린 것을 버리지 못한', level: 59, hp: 20, atk: 1.9, def: 18, spd: 29, exp: 60, strike: 'claw', stances: { normal: 1 },
    rule: {
      kind: 'guises', gaze: '내려다본다', douse: 2, jams: 0.03, sits: 2, down: '숨을 고른다', moves: { mooncleave: 0.35, mountainroar: 0.25 },
      masks: [
        { id: 'flametiger', gauge: 3, says: '불 그림자', skill: 'firesea' },
        { id: 'cursetiger', says: '저주 그림자', skill: 'maskroar' },
        { id: 'clocktiger', says: '태엽 그림자', skill: 'rocketfire' },
        { id: 'papertiger', gauge: 3, says: '종이 그림자', skill: 'paperroar' },
      ],
    },
    lore: ['아무도 부르지 않는 것을 주워 왔다. 신발은 짝을 찾아 줄 생각이다.', '굴에서 만난 호랑이 넷으로 차례차례 둔갑하고, 마지막에는 제 모습으로 그 그림자를 하나씩 두른다. 불은 얼음이나 쉬기로 끄고, 저주는 씻고, 태엽은 크게 쳐서 멈추고, 종이 앞에서는 수비하거나 쉬지 않는다. 넷을 다 벗기면 주저앉는다.'],
    before: [
      say('sangun', '왔느냐. 열 층마다 지켜보았다.'),
      say('sangun', '해마다 부르겠다더니, 여기까지 부르러 왔구나.', undefined, { flag: 'vow:call' }),
      say('sangun', '모르겠다더니, 그래도 왔구나.', undefined, { flag: 'vow:none' }),
      either(say('mage', '그 호랑이들, 다 할아버지였어요?', 'surprise'), say('warrior', '그 눈빛! 다 영감님이었구나!', 'surprise')),
      say('sangun', '그렇다. 종이 속의 어린것만 빼고.'),
      say('sangun', '너희도 버리러 왔느냐, 주우러 왔느냐. 싸워 보면 안다.'),
    ],
    after: [
      say('sangun', '사라진 것은 없다. 다 여기 있다.', 'warm'),
      either(say('taoist', '이 많은 것을 혼자 지키셨군요.', 'sad'), say('rogue', '신발도 이름도 안 버린 거임?', 'sad')),
      say('gm', '제가 못 그리고 버린 것들까지…… 다 주워 주셨네요.', 'sad'),
      say('sangun', '문은 열어 두마. 찾아갈 사람이 있으면 데려오너라.', 'warm'),
      tell('산군이 발톱 하나를 내민다. 끈이 곱게 꿰여 있다.'),
    ],
  },
  skills: {
    potswing: { name: '솥 휘두르기', fx: 'potswing', reach: 'near', power: 1.4 },
    trapsnap: { name: '덫 물리기', fx: 'trapsnap', reach: 'any', power: 1, gives: { status: 'frost', turns: 1, chance: 0.5 } },
    nametags: { name: '이름표 뿌리기', fx: 'nametags', reach: 'any', power: 1.05 },
    sugarpuff: { name: '분 두드리기', fx: 'sugarpuff', reach: 'any', power: 0.7, gives: { status: 'sooty', turns: 1, chance: 0.6 } },
    mooncleave: { name: '달빛 비질', fx: 'mooncleave', reach: 'front', power: 1.3 },
    mountainroar: { name: '산을 울리는 포효', fx: 'mountainroar', reach: 'all', power: 1 },
  },
  charm: 'tigerclaw',
  gift: { name: '범 발톱', mauls: 0.25, desc: '무너진 적을 {mauls%} 더 아프게 때린다' },
};

export const DEEP = { foldroom, tigeryard };
