import { caveOpen } from '../../core/cave';
import { forgeTop } from '../../core/market';
import { AFTER, TIRED, TOLL, tollMost, type Run } from '../../core/run';
import { CAVE } from '../../data/cave';
import { RANK_LEVELS, RISE, SLOTS } from '../../data/classes';
import { DIFFICULTIES, DIFFICULTY_IDS } from '../../data/difficulty';
import { DAYS, FORGE_MAX, FORGE_STEP } from '../../data/gear';
import { LOOP_LEVELS } from '../../data/mobs';
import { MASTERY_NAMES, RIPE, SKILLS, masteryBoost, thrift, type SkillDef } from '../../data/skills';
import { PLACES } from '../../data/town';
import { SERVER } from '../../home';
import { ended, jeon, josa, listed } from '../words';
import { change, head, percent, say, dawned, skillsFor, type Block, type Chapter, type Reader } from './block';

// 설명서의 첫째 장: 조작, 성장, 마을, 승패와 난이도, 저장

/** 언제 어떤 글쇠가 무엇을 하는지 */
const KEYS: [when: string, keys: [key: string, does: string][]][] = [
  ['걸을 때', [['I', '인물'], ['K', '기술'], ['J', '일지'], ['M', '지도'], ['H', '설명서'], ['Enter', '들르기'], ['Esc', '설정']]],
  ['싸울 때', [['숫자', '명령'], ['QWERT', '자세'], ['방향키', '대상'], ['Enter', '실행'], ['C', '합격기'], ['B', '가방'], ['Z', '쉬기'], ['X', '도망, 동료 차례에는 무르기'], ['G', '맡기기'], ['V', '지휘'], ['A', '자동'], ['F', '배속'], ['H', '정보'], ['Esc', '무르기와 설정']]],
  ['이야기', [['Enter', '다음'], ['Esc', '건너뛰기']]],
];

const hands = ({ mouse }: Reader): Block[] => [
  {
    kind: 'terms',
    of: [
      ['걷기', mouse ? '방향키나 WASD로 걷는다. 가고 싶은 곳을 눌러도 걸어간다.' : '지도를 누른 채 끌면 그쪽으로 걷는다. 가고 싶은 곳을 눌러도 걸어간다.'],
      ['들르기', '사람이나 문, 상자에 부딪히면 말을 걸거나 연다. 눌러도 된다.'],
      ['할 일', '왼쪽 위에 적힌 할 일을 누르면 다음에 갈 곳까지 알아서 걸어간다.'],
      ['지도 옆의 날', '이야기 속의 날이다. 그믐에는 큰 사냥터의 주인을 이길 때마다 하루가 간다. 아래의 수는 버들골에 모인 사람이다.'],
      ['싸움 걸기', '몹에게 부딪히면 싸운다. 들키지 않고 등 뒤에서 부딪히면 적은 첫 턴을 쉰다.'],
      ['명령', '적을 누르면 때린다. 기술은 한 번 눌러 고르고, 대상을 누르거나 한 번 더 누르면 쓴다.'],
      ['동료', '네 사람의 명령을 차례로 고른다. ‘맡기기’를 누르면 이번 턴의 남은 사람은 스스로 싸운다. ‘지휘’를 끄면 늘 스스로 싸운다.'],
      ['빨리 보기', '싸우는 모습이 나올 때 화면을 누르면 빨리 지나간다. ‘배속’은 늘 빠르게 보여 주고, ‘자동’은 나까지 알아서 싸운다. 이야기 난이도가 아니면 주인과 왕 앞에서는 합격기와 가방을 쓰지 않고, 자세도 보통과 수비만 잡는다.'],
    ],
  },
  ...(mouse
    ? [
        head('자판'),
        {
          kind: 'terms' as const,
          of: KEYS.map(([when, keys]): [string, string] => [when, keys.map((k) => k.join('\u00a0')).join(', ')]),
        },
      ]
    : []),
];

/** 기술을 배우는 레벨 */
const LEARN = [...new Set(Object.values(SKILLS).map((s) => s.learn))].sort((a, b) => a - b);
const named = (r: Reader, want: (s: SkillDef) => boolean): string => listed(skillsFor(r).filter(want).map((s) => s.name));
const lasting = (r: Reader, key: 'each' | 'ripe'): string => named(r, (s) => s.gives?.[key] !== undefined);
/** 숙련의 표에서 벗어나는 기술 */
const odd = (r: Reader): string => [
  `기본 공격으로 이어지는 ${josa(named(r, (s) => s.follows === true), '은', '는')} 위력이 그대로다.`,
  `마력을 비율로 태우는 ${josa(named(r, (s) => s.mpShare !== undefined), '은', '는')} 드는 마력이 그대로다.`,
  `마력이 들지 않는 ${josa(named(r, (s) => s.mp === 0), '은', '는')} 대신 거는 체력이 줄어든다.`,
].join(' ');

/** 쓰러지면 잃는 돈 */
export const tollSays = (run: Run | null): string => `가진 돈의 ${percent(TOLL.share)}${run ? `, 많아도 ${jeon(tollMost(run))}을` : '를'} 잃고`;

/** 호랑이굴에서 달라지는 것은 굴이 열린 사람에게만 알린다 */
const inCave = (run: Run | null, text: string): string => (run && caveOpen(run) ? ` ${CAVE.name}에서는 ${text}` : '');

const growth = (r: Reader): Block[] => [
  say('적을 쓰러뜨리면 경험치가 들어온다. 나보다 레벨이 높은 적일수록 많이 주고, 한참 낮은 적은 거의 주지 않는다. 레벨이 오르면 체력과 마력이 가득 찬다.'),
  say('경험치는 나누지 않고 서 있는 사람마다 그대로 받는다. 쓰러져 있으면 주인이나 왕을 이겼을 때만 받는다.'),
  {
    kind: 'list',
    of: [
      { pic: { icon: 'mn_skill' }, name: '새 기술', tag: `${LEARN.join(', ')}레벨`, notes: [{ text: `싸움에는 ${SLOTS}개까지 들고 간다. 인물 창의 기술에서 바꿔 끼운다. 배운 기술이 ${SLOTS}개를 넘으면 권하는 짜임이 뜬다. 누르면 어울리는 것끼리 한꺼번에 끼운다.${dawned(r) ? ` 새해에 승급한 주인공은 ${SLOTS + RISE.slots}개를 들고 간다.` : ''}` }] },
      { pic: { icon: 'crown' }, name: '승급', tag: `${RANK_LEVELS.join(', ')}레벨`, notes: [{ text: `서당에서 두 갈래 가운데 하나를 고른다. 이름과 옷이 바뀌고 재주가 하나 몸에 밴다. 갈래는 언제든 다시 고른다.${dawned(r) ? ' 새해에는 주인공이 한 번 더 승급한다.' : ''}` }] },
      { pic: { icon: 'hammer' }, name: '벼리기', tag: `${FORGE_MAX}단까지`, notes: [{ text: `대장간에서 무기와 옷을 벼린다. 한 단마다 ${percent(FORGE_STEP)}씩 세진다.${r.run && Math.max(forgeTop(r.run, 'weapon'), forgeTop(r.run, 'armor')) > FORGE_MAX ? ' 이름을 새긴 쪽은 한 단 더 벼린다.' : ''}` }] },
      { pic: { icon: 'ch_tusk' }, name: '노리개', tag: '한 사람에 하나', notes: [{ text: `사냥터의 주인과 왕이 하나씩 갖고 있다. 저마다 다른 힘이 있다.${inCave(r.run, '여러 개 단다.')}` }] },
    ],
  },
  head('필살기'),
  say(`${josa(named(r, (s) => s.finisher === true), '은', '는')} 체력이나 마력을 모두 거는 필살기다. 많이 남아 있을수록 세고, 준 피해에서 체력을 되찾지 못한다. 도사의 ${josa(named(r, (s) => s.pours !== undefined), '이', '가')} 체력과 마력을 함께 채워 다시 쓰게 해 준다.`),
  head('숙련'),
  say('같은 기술을 거듭 쓰면 경지가 오른다.'),
  { kind: 'table', head: ['경지', '위력', '드는 마력'], rows: [2, 3, 4].map((lv) => [MASTERY_NAMES[lv]!, change(masteryBoost(lv)), change(thrift(lv))]) },
  say(odd(r)),
  { kind: 'terms', of: [['경지마다 한 턴 더', lasting(r, 'each')], [`${MASTERY_NAMES[RIPE]}부터 한 턴 더`, lasting(r, 'ripe')]] },
];

const village = (): Block[] => [{ kind: 'list', of: PLACES.map((p) => ({ pic: { thing: p.id }, name: p.name, notes: [{ text: p.desc }] })) }];

const falling = ({ run }: Reader): Block[] => [
  {
    kind: 'terms',
    of: [
      ['이겼을 때', `모두 체력 ${percent(AFTER.hp)}와 마력 ${percent(AFTER.mp)}를 되찾는다. 쓰러졌던 사람도 체력 ${percent(AFTER.up)}로 일어난다.`],
      ['모두 쓰러지면', `서낭당에서 일어난다. ${tollSays(run)}, 레벨과 장비는 그대로다.${inCave(run, run?.difficulty === 'story' ? '쓰러진 층에서 일어난다.' : '굴 밖에서 일어난다.')}`],
      ['거듭 지면', `주인이나 왕에게 질 때마다 그쪽도 ${percent(TIRED.step)}씩 지친다. ${percent(TIRED.most)}까지 약해진다. ${DIFFICULTIES.spicy.name}에서는 지치지 않는다.${inCave(run, '아직 이기지 못한 호랑이만 지친다.')}`],
    ],
  },
  head('난이도', '걸을 때 설정에서 바꾼다'),
  { kind: 'terms', of: DIFFICULTY_IDS.map((id) => [DIFFICULTIES[id].name, ended(DIFFICULTIES[id].desc)]) },
  // 이야기가 끝난 뒤의 일은 끝까지 본 사람에게만 알린다
  ...(run && run.loop > 0 ? [head('새해가 온 뒤'), say(`사냥터가 모두 열려 있어 가고 싶은 곳부터 간다. 하늘문의 주인을 이기면 하루가 지난다. 그때마다 주인들이 돌아오고, 온 사냥터의 레벨이 ${LOOP_LEVELS}씩 오른다. 하늘문 둘레에는 새 사냥터가 생긴다. 사람과 장비, 모은 것은 그대로다. 새 장비에는 ‘${DAYS[1]}’처럼 며칠째인지가 이름 앞에 붙는다.${inCave(run, '내려갈수록 더 뒷날의 것이 나온다.')}`)] : []),
];

const saving = (): Block[] => [
  {
    kind: 'terms',
    of: [
      ['저장', `저절로 된다. ${SERVER ? '로그인하지 않으면 ' : ''}이 기기의 이 브라우저에만 남는다.`],
      ...(SERVER ? [['계정', '첫 화면에서 로그인한다. 캐릭터가 계정에도 남아 다른 기기에서 로그인하면 이어서 한다. 서버에 닿지 않아도 게임은 그대로 할 수 있고, 닿으면 이어서 보낸다.'] as [string, string]] : []),
      ['싸우다 닫으면', '그 싸움을 시작하기 전으로 돌아간다. 잃는 것은 없다.'],
      ['다른 기기로', '첫 화면의 캐릭터 창에서 ‘옮긴다’를 누르면 글 한 덩이가 나온다. 다른 기기의 첫 화면에서 설정을 열어 ‘옮겨 온다’를 누르고 그 글을 붙여 넣는다.'],
    ],
  },
  head('만든 것'),
  say('여기 나오는 마을과 사람들은 모두 지어낸 것이다. 그림과 소리는 모두 새로 만들었다.'),
  { kind: 'link', text: '글꼴 갈무리와 엔진 Phaser의', label: '라이선스', href: 'licenses.txt' },
];

export const BASICS: Chapter = {
  id: 'basics',
  name: '기본',
  leaves: [
    { id: 'hands', name: '조작', fill: hands },
    { id: 'growth', name: '성장', fill: growth },
    { id: 'village', name: '마을', fill: village },
    { id: 'falling', name: '승패와 난이도', fill: falling },
    { id: 'saving', name: '저장', fill: saving },
  ],
};
