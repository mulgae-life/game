import type { ItemId, MobId, MobSkillId, StanceId, TraitId } from '../core/types';
import { fill } from './fill';

/** 몹의 성질. 규칙과 예상 피해와 동료의 판단과 설명서가 이 표를 함께 읽는다 */
export interface TraitDef {
  name: string;
  /** 세기. 뜻은 desc에 적는다 */
  by?: number;
  /** 이 비율 아래로 다치면 나타난다 */
  at?: number;
  /** 이어 때리는 수 */
  hits?: number;
  /** 이어지는 턴 */
  turns?: number;
  /** 아무리 세져도 넘지 않는 배율 */
  most?: number;
  /** 턴마다 잃는 제 체력의 몫 */
  ebbs?: number;
  /** 모습이 한 단계 줄 때마다 덜 아프게 때리는 몫 */
  wanes?: number;
  desc: string;
  /** 어떻게 맞서는지 */
  tip: string;
}

const T = <D extends TraitDef>(d: D): D => ({ ...d, desc: fill(d.desc, d), tip: fill(d.tip, d) });

export const TRAITS = {
  swarm: T({ name: '떼', by: 0.25, desc: '같은 것이 곁에 하나 있을 때마다 {by%} 더 아프게 때린다', tip: '한꺼번에 때리거나 하나씩 빨리 줄인다' }),
  guard: T({ name: '대신 맞기', desc: '움직일 수 있는 동안 뒷줄을 따로 겨누지 못하게 막아선다', tip: '먼저 잡거나 마비시킨다. 모두를 때리는 기술은 뒷줄에도 닿는다.' }),
  chief: T({ name: '우두머리', by: 0.25, desc: '서 있는 동안 곁의 적이 {by%} 더 아프게 때린다', tip: '먼저 잡는다' }),
  enrage: T({ name: '성남', by: 1.4, at: 0.5, desc: '체력이 {at%} 아래로 내려가면 {by}배로 때린다', tip: '조금씩 깎지 말고 단숨에 쓰러뜨린다' }),
  hatch: T({ name: '깨어남', desc: '몇 턴 뒤 다른 것이 된다', tip: '깨어나기 전에 쓰러뜨린다. 마비되거나 얼면 깨어나지 못한다.' }),
  bluff: T({ name: '거꾸로', desc: '보이는 자세와 반대로 움직인다. 맹공은 수비이고, 선공은 반격이다.', tip: '거꾸로 읽는다. 예상 피해는 속지 않는다.' }),
  shell: T({ name: '껍데기', by: 0.15, desc: '껍데기가 남아 있는 동안에는 맞아도 {by%}만 다친다', tip: '여러 번 때려서 깬다. 깨지면 그 턴 동안 무너진다. 독과 화상은 그대로 듣는다.' }),
  burrow: T({ name: '숨기', desc: '땅속에 숨었다가 다음 턴에 솟구쳐 세게 때린다. 숨은 동안에는 닿지 않는다.', tip: '숨은 턴에 고치고 막는다. 땅울림을 쓰면 튀어나온다.' }),
  regen: T({ name: '아묾', by: 0.12, desc: '턴이 끝날 때마다 체력의 {by%}를 되찾는다', tip: '불에 맞거나 타고 있으면 아물지 않는다' }),
  slippery: T({ name: '미끈거림', by: 0.55, desc: '기본 공격의 {by%}가 미끄러진다', tip: '기술은 피하지 못한다. 얼거나 마비되면 기본 공격도 피하지 못한다.' }),
  thief: T({ name: '도둑', by: 2, desc: '돈을 훔치고 다음 턴에 달아난다', tip: '달아나기 전에 잡으면 {by}배로 돌려받는다' }),
  split: T({ name: '갈라짐', by: 0.4, desc: '쓰러지면 체력이 {by%}인 반쪽 둘로 갈라진다', tip: '불로 쓰러뜨리면 갈라지지 않는다' }),
  burst: T({ name: '터짐', by: 0.12, desc: '가까이서 쓰러뜨리면 터져, 쓰러뜨린 사람이 체력의 {by%}를 잃는다', tip: '뒷줄까지 닿는 기술이나 독으로 끝낸다' }),
  sturdy: T({ name: '질김', desc: '쓰러질 공격을 받아도 한 번은 체력 1로 버틴다', tip: '이어서 한 번 더 치거나, 독과 화상으로 끝낸다' }),
  blind: T({ name: '눈멂', desc: '앞을 보지 못해 제 편까지 아무나 문다. 숨은 사람도 찾아낸다.', tip: '수비로 버티며 저희끼리 물게 둔다. 호령하면 이끌려 온다.' }),
  flurry: T({ name: '여러 발', by: 0.42, hits: 3, desc: '기본 공격을 {by%} 힘으로 {hits}번 이어 한다', tip: '반격 자세로 받으면 찰 때마다 되받아친다' }),
  decoy: T({ name: '대신 맞는 허물', desc: '서 있는 동안 하나만 겨누는 공격을 모두 대신 맞는다', tip: '먼저 치운다. 모두를 때리는 기술은 뒤에 있는 것에도 닿는다.' }),
  hunter: T({ name: '사냥', by: 0.35, at: 0.5, desc: '닿는 사람 가운데 가장 많이 다친 사람을 쫓는다. 체력이 {at%} 아래인 사람은 {by%} 더 아프게 문다.', tip: '다친 사람부터 고친다. 쫓기는 사람은 수비로 받고, 호령하면 이끌려 온다.' }),
  leap: T({ name: '뛰어넘기', desc: '앞줄을 뛰어넘어 뒷줄을 때린다', tip: '뒷줄이 수비로 받거나, 먼저 잡는다' }),
  nimble: T({ name: '날쌤', desc: '처음 오는 공격 하나를 피한다. 피하고 나면 다음 턴까지는 숨이 차서 피하지 못한다.', tip: '가벼운 공격을 먼저 보낸다. 모두를 때리는 기술은 피하지 못한다.' }),
  thorns: T({ name: '가시', by: 0.15, desc: '가까이서 때리면 준 피해의 {by%}를 되돌려 받는다', tip: '멀리서 치는 기술을 쓴다' }),
  pierce: T({ name: '뚫기', desc: '수비나 반격 자세를 뚫어, 막아도 덜 다치지 않는다', tip: '막지 말고 먼저 잡는다. 마비시켜도 좋다.' }),
  parrot: T({ name: '흉내', by: 0.2, most: 2, desc: '지난 턴에 맞은 가장 센 한 방의 {by%}를 흉내 내어 얹어 때린다. {most}배를 넘지는 않는다.', tip: '약하게 여러 번 치거나 한 번에 끝낸다' }),
  rash: T({ name: '옻', turns: 2, desc: '가까이서 때린 사람은 옻이 올라 {turns}턴 동안 쇠약해진다', tip: '멀리서 치는 기술을 쓴다. 정화하면 가라앉는다.' }),
  grow: T({ name: '자람', by: 0.28, desc: '턴마다 자라서 {by%}씩 더 아프게 때린다', tip: '자라기 전에 잡는다. 얼거나 마비되면 그 턴에는 자라지 않는다.' }),
  runner: T({ name: '달아남', desc: '몇 턴 뒤 달아난다', tip: '다른 것을 두고 이것부터 잡는다' }),
  bloom: T({ name: '꽃봉오리', desc: '몇 턴 뒤 활짝 피어 저마다 다른 일을 하고 진다', tip: '무엇부터 꺾을지 고른다. 얼거나 마비되면 멎는다.' }),
  wrap: T({ name: '실뭉치', desc: '안에 사람이 감겨 있다. 깨뜨리면 풀려난다.', tip: '왕을 두고 실뭉치부터 친다. 불에 잘 탄다.' }),
  kin: T({ name: '형제', turns: 2, by: 0.45, desc: '형제가 하나라도 서 있으면, 쓰러져도 {turns}턴 뒤 체력 {by%}로 다시 일어난다', tip: '셋을 고르게 깎아 함께 쓰러뜨린다' }),
  bait: T({ name: '산삼 잎', desc: '하나만 진짜다. 가짜를 건드리면 옻이 오른다.', tip: '떨고 있는 것을 뽑는다' }),
  seer: T({ name: '밤눈', desc: '숨은 사람도 찾아내고, 호령해도 이끌려 오지 않는다', tip: '숨거나 끌어오려 하지 말고 먼저 잡는다' }),
  glide: T({ name: '활강', desc: '맞을 때마다 앞줄과 뒷줄을 오간다', tip: '앞에 내려왔을 때 가까이서 치고, 뒤로 갔으면 멀리서 친다. 얼거나 마비되면 옮겨 가지 못한다.' }),
  lurk: T({ name: '위장', desc: '처음 움직일 때까지 따로 겨눌 수 없다. 튀어나오면서 크게 한 방 친다.', tip: '첫 턴은 막는다. 모두를 때리는 기술에 맞으면 들통난다.' }),
  filch: T({ name: '손버릇', by: 2, turns: 2, desc: '가방에서 물건 하나를 훔치고 {turns}턴 뒤 달아난다', tip: '달아나기 전에 잡으면 {by}개로 돌려받는다' }),
  twin: T({ name: '짝', by: 0.35, desc: '짝이 곁에 서 있으면 {by%} 덜 다친다. 짝을 잃으면 성이 난다.', tip: '둘을 고르게 깎아 함께 쓰러뜨린다' }),
  train: T({ name: '줄줄이', by: 0.3, desc: '맨 앞의 것이 문 사람을 모두 따라 문다. 뒤로 갈수록 {by%}씩 더 아프다.', tip: '맨 앞의 것부터 쓰러뜨리거나 마비시키면, 뒤의 것까지 걸려 넘어져 그 턴을 쉰다' }),
  lazy: T({ name: '느긋함', desc: '맞기 전에는 아무것도 하지 않는다. 맞으면 성을 낸다.', tip: '건드리지 말고 나머지부터 잡는다. 혼자 남으면 먹던 것을 두고 떠난다.' }),
  tinder: T({ name: '불쏘시개', by: 0.7, desc: '불에 맞으면 터져, 제 체력의 {by%}만큼 곁의 적이 모두 다친다', tip: '일부러 불을 붙인다' }),
  peck: T({ name: '쪼기', turns: 3, desc: '때릴 때마다 갑옷에 금이 간다. 겹겹이 쌓여 맞을수록 더 아프다.', tip: '먼저 잡는다. 정화하면 금이 모두 메워진다.' }),
  din: T({ name: '시끄러움', desc: '서 있는 동안 기세가 차지 않는다', tip: '합격기를 쓰려면 먼저 잡는다. 겁을 주거나 마비시키면 조용해진다.' }),
  mayfly: T({ name: '하루살이', desc: '아주 세지만 몇 턴이 지나면 스스로 진다. 그러면 얻을 것이 없다.', tip: '얼른 잡거나, 막으면서 보낸다' }),
  choir: T({ name: '합창', by: 0.06, desc: '우는 벌레가 곁에 또 있으면, 턴이 끝날 때마다 적이 모두 체력의 {by%}를 되찾는다', tip: '우는 벌레를 하나만 남긴다. 겁을 주거나 마비시키면 입을 다문다.' }),
  ignite: T({ name: '불가죽', turns: 2, desc: '가까이서 때린 사람에게 불이 옮아 {turns}턴 동안 화상을 입는다', tip: '멀리서 치는 기술이나 얼음을 쓴다' }),
  rise: T({ name: '불씨', by: 0.5, desc: '쓰러져도 한 번은 불씨로 남았다가, 턴이 끝날 때 체력 {by%}로 되살아난다', tip: '그 턴이 끝나기 전에 한 번 더 친다. 얼려 두거나 얼음, 독, 화상으로 끝내면 남지 않는다.' }),
  cackle: T({ name: '비웃음', by: 0.3, most: 2, desc: '곁의 적이 쓰러질 때마다 {by%} 더 아프게 때린다. {most}배를 넘지는 않는다.', tip: '이것부터 잡거나, 나머지와 함께 쓰러뜨린다' }),
  feed: T({ name: '먹어 치우기', by: 0.3, most: 1.6, desc: '쓰러진 적을 먹으러 간다. 먹고 나면 체력이 아물고 {by%} 더 아프게 때린다.', tip: '먼저 잡는다. 불로 쓰러뜨린 것은 먹지 못한다.' }),
  raiser: T({ name: '일으키기', by: 0.4, desc: '쓰러진 적 하나를 체력 {by%}로 다시 일으킨다', tip: '먼저 잡는다. 불로 쓰러뜨린 것은 일으키지 못한다.' }),
  omen: T({ name: '흉조', desc: '한 사람에게 부고를 돌린다. 턴이 다하면 크게 다친다.', tip: '이것을 잡거나 정화하면 없던 일이 된다' }),
  clump: T({ name: '뭉치기', by: 2.2, desc: '둘이 턴 끝까지 함께 서 있으면 하나로 뭉쳐 {by}배로 때린다', tip: '하나를 먼저 잡는다. 얼거나 마비되면 뭉치지 못한다.' }),
  cling: T({ name: '매달림', desc: '높이 매달려 있어 가까운 공격이 닿지 않는다. 때리러 내려오면 한 턴 뒤에 다시 오른다.', tip: '멀리서 맞히거나 땅울림을 쓰면 떨어져, 그 턴 동안 무너진다' }),
  fortune: T({ name: '복덩이', by: 8, desc: '혼자 남으면 레벨의 {by}배만큼 돈을 두고 떠난다', tip: '견딜 만하면 나머지부터 잡는다' }),
  swaddle: T({ name: '감싸기', desc: '곁의 적을 실로 감싸 다음 한 대를 막아 준다', tip: '먼저 잡거나, 가벼운 공격으로 실을 벗긴다' }),
  envy: T({ name: '시샘', turns: 2, desc: '우리에게 걸린 강신, 철옹성, 무적, 연막을 저도 {turns}턴 동안 얻는다', tip: '북돋우기 전에 먼저 잡는다. 따라 하려 할 때 마비시켜도 좋다.' }),
  lured: T({ name: '불나방', desc: '불을 쓴 사람에게 곧바로 온몸을 던지고 진다', tip: '견딜 만한 사람이 불을 쓰면 한꺼번에 끝난다. 호령한 사람이 있으면 그쪽으로 쏠린다.' }),
  chime: T({ name: '목어', by: 0.06, desc: '맞을 때마다 때린 사람의 마력이 {by%} 찬다', tip: '마력이 모자라면 나중까지 남겨 두고 두드린다' }),
  vigil: T({ name: '연등', desc: '등불이 켜져 있는 동안 곁의 적은 쓰러지지 않고 체력 1로 버틴다', tip: '등불부터 끈다. 얼려도 꺼진다.' }),
  seesaw: T({ name: '맹과 꽁', desc: '한 턴은 맹공, 한 턴은 수비를 되풀이한다. 둘이면 엇갈린다.', tip: '맹공인 쪽을 친다' }),
  queue: T({ name: '줄 세우기', desc: '맨 먼저나 맨 나중에 움직인 사람만 문다. 호령해도 듣지 않는다.', tip: '누가 앞뒤에 설지 자세로 정한다. 선공이 맨 앞, 수비와 반격이 맨 뒤다.' }),
  melt: T({ name: '녹아내림', by: 0.35, ebbs: 0.2, desc: '턴마다 체력의 {ebbs%}가 녹아내리고, 녹을수록 {by%}씩 더 아프게 때린다', tip: '얼른 잡거나, 막으면서 다 녹기를 기다린다. 얼면 녹지 않는다.' }),
  paper: T({ name: '그림', by: 0.5, desc: '종이라서 불, 얼음, 번개가 깃들지 않은 공격은 {by%}만 듣는다', tip: '불과 얼음, 번개 기술을 쓰거나 독을 묻힌다' }),
  scapegoat: T({ name: '액막이', desc: '곁의 적에게 걸릴 나쁜 상태를 모두 대신 받는다', tip: '걸 것이 있으면 먼저 잡는다' }),
  siphon: T({ name: '빨아 모으기', by: 0.8, desc: '문 피해의 {by%}를 배에 모은다', tip: '배가 불렀을 때 쓰러뜨리면, 모인 만큼 가장 다친 사람이 되찾는다' }),
  stick: T({ name: '들러붙기', by: 0.35, most: 2.05, desc: '한 사람에게 들러붙어, 이어서 물 때마다 {by%}씩 더 아프게 문다', tip: '물린 사람이 수비로 받으면 떨어진다. 호령하면 옮겨 붙는다.' }),
  dart: T({ name: '앞지르기', desc: '아직 움직이지 않은 사람만 문다. 모두 움직였으면 허탕을 친다.', tip: '선공 자세로 먼저 움직이거나, 얼려서 늦춘다' }),
  grip: T({ name: '물고 늘어지기', at: 0.12, turns: 2, desc: '물린 사람은 {turns}턴 동안 이것만 겨눌 수 있다', tip: '수비로 받으면 물지 못한다. 다른 사람이 한 번에 체력의 {at%}를 깎으면 놓는다.' }),
  groom: T({ name: '청소', desc: '곁의 적에게 걸린 나쁜 상태를 닦아 내고 조금 고쳐 준다', tip: '걸 것이 있으면 먼저 잡는다' }),
  shoal: T({ name: '물고기 떼', by: 0.2, wanes: 0.2, desc: '한 대에 체력의 {by%}까지만 깎인다. 수가 줄수록 덜 아프게 문다.', tip: '여러 번 때리거나, 모두를 때리는 기술로 흩는다. 독과 화상은 그대로 듣는다.' }),
  mire: T({ name: '펄 튀기기', turns: 1, desc: '가까이서 때린 사람은 펄을 뒤집어써, 다음 턴에 맨 나중에 움직인다', tip: '멀리서 치는 기술을 쓴다' }),
  arms: T({ name: '여러 다리', by: 0.42, hits: 3, desc: '다리 수만큼 {by%} 힘으로 이어 때린다. 맞을 때마다 하나씩 떨어지고, 턴마다 하나씩 돋는다.', tip: '먼저 움직여 여러 번 때린다' }),
  rehome: T({ name: '집 바꾸기', turns: 2, desc: '껍데기가 깨지면 맨몸이 되었다가, {turns}턴 뒤 새 집을 주워 쓴다', tip: '여러 번 때려 벗기고, 맨몸일 때 몰아친다' }),
  snip: T({ name: '잘라 가기', desc: '우리에게 걸린 좋은 상태를 하나씩 잘라 낸다', tip: '북돋우기 전에 먼저 잡는다. 마비시켜도 좋다.' }),
  upstream: T({ name: '거슬러 오르기', by: 0.8, turns: 3, desc: '맞지 않은 턴마다 한 칸씩 올라, {turns}칸이면 붉게 물들어 {by%} 더 아프게 때린다', tip: '턴마다 한 대씩이라도 때려 내려오게 한다' }),
  avenge: T({ name: '앙갚음', by: 0.6, desc: '곁의 적을 때린 사람을 턴마다 한 번 {by%} 힘으로 되문다', tip: '이것부터 잡거나, 튼튼한 사람이 먼저 때린다. 마비시키면 되물지 못한다.' }),
  battery: T({ name: '전기', by: 0.5, turns: 1, desc: '번개에 다치지 않고 불이 켜져 {by%} 더 아프게 때린다. 켜진 뒤에 가까이서 때리면 저려서 움직이지 못한다.', tip: '번개를 쓰지 않는다. 켜졌으면 멀리서 친다.' }),
  skate: T({ name: '미끄러지기', desc: '맹공 자세로 치면 물결에 밀려 빗나간다', tip: '맹공이 아닌 자세로 친다. 얼거나 마비되면 밀려나지 못한다.' }),
  cuckoo: T({ name: '맡긴 알', desc: '알을 맡기고 떠난다', tip: '떠나기 전에 잡으면 알을 두지 못한다' }),
  usurp: T({ name: '밀어내기', desc: '깨어날 때 곁에서 가장 튼튼한 적을 둥지 밖으로 밀어낸다', tip: '센 것이 곁에 있으면 깨게 두어도 된다' }),
  cook: T({ name: '우렁각시', by: 0.12, desc: '맞지 않은 턴에는 밥을 차려, 가장 다친 사람이 체력의 {by%}를 되찾는다', tip: '건드리지 말고 나머지부터 잡는다. 혼자 남으면 밥상을 두고 떠난다.' }),
  stubborn: T({ name: '고집', by: 0.5, desc: '마지막으로 때린 사람이 또 때리면 {by%}만 듣는다', tip: '한 사람이 이어 때리지 말고 번갈아 때린다' }),
  vault: T({ name: '장대높이뛰기', desc: '한 턴 뛰어올랐다가 내려찍는다. 떠 있는 동안에는 가까운 공격이 닿지 않는다.', tip: '멀리서 치는 기술로 기를 끊으면 떨어진다. 못 끊으면 수비로 받는다.' }),
  late: T({ name: '늦은 통증', desc: '맞은 피해가 다음 턴이 끝날 때 한꺼번에 들어간다. 독과 화상은 바로 듣는다.', tip: '넉넉히 때려 두었으면 다른 적을 친다' }),
  undo: T({ name: '되돌리기', at: 0.5, desc: '체력이 {at%} 아래로 내려간 턴이 끝나면, 체력이 그 턴이 시작될 때로 되돌아간다. 한 번뿐이다.', tip: '한 턴에 끝내거나, 살짝 건드려 먼저 쓰게 한다' }),
  overflow: T({ name: '넘침', by: 2, desc: '남은 체력의 {by}배가 넘는 한 방을 맞으면 숫자가 넘쳐 체력이 가득 찬다. 한 번뿐이다.', tip: '거의 쓰러졌으면 가벼운 공격이나 독, 화상으로 끝낸다' }),
  leftover: T({ name: '남은 명령', desc: '쓰러져도 그 턴에 하려던 일은 마저 한다', tip: '먼저 굳히거나, 이미 움직인 뒤에 쓰러뜨린다' }),
  unwind: T({ name: '태엽', most: 1.8, by: 0.4, turns: 4, desc: '처음에는 {most}배로 때리고 턴마다 약해진다. {turns}턴이면 다 풀려 한 턴 멎는다.', tip: '처음에 막고, 태엽을 감느라 멎었을 때 친다' }),
  scrapon: T({ name: '부품', hits: 2, desc: '쓰러지면 곁의 기계에 붙어 {hits}번 막아 주는 껍데기가 된다', tip: '맨 나중에 잡거나 한꺼번에 잡는다' }),
  magnet: T({ name: '자석', desc: '서 있는 동안 우리의 가까운 공격은 이것에게만 닿는다', tip: '멀리서 치는 기술을 쓰거나 이것부터 잡는다. 마비시키면 그친다.' }),
  charger: T({ name: '충전', turns: 2, desc: '턴마다 곁의 기계 하나를 더 사납게 한다. 번개를 맞으면 {turns}턴 동안 꺼진다.', tip: '먼저 잡거나 번개로 끈다' }),
  probe: T({ name: '빈틈 찾기', by: 1.6, desc: '보통 자세인 사람만 {by}배로 문다. 그런 사람도, 호령한 사람도 없으면 맴돌기만 한다.', tip: '보통 자세로 서 있지 않는다' }),
  herald: T({ name: '나팔', desc: '기를 모아 나팔을 불면 공룡이 하나 더 온다', tip: '불기 전에 기를 끊는다' }),
  thick: T({ name: '두꺼운 등딱지', by: 0.06, desc: '최대 체력의 {by%}가 안 되는 공격은 튕겨 낸다. 독과 화상은 듣는다.', tip: '약하게 여러 번 치지 말고 센 한 방으로 친다' }),
  gale: T({ name: '날갯바람', desc: '맞은 사람은 그 턴의 자세가 풀려 보통 자세가 된다', tip: '먼저 잡거나 굳힌다' }),
  share: T({ name: '체온 나누기', desc: '턴이 끝나면 같은 것들끼리 체력을 고르게 나눈다', tip: '한 턴에 하나를 끝내거나, 모두를 때린다' }),
  chiller: T({ name: '찬 입김', turns: 3, desc: '맞은 사람에게 한기가 한 겹씩 쌓인다. 다 차면 언다.', tip: '쉬거나 불 기술을 쓰면 녹는다' }),
  domino: T({ name: '줄줄이 넘어지기', desc: '쓰러뜨리고 남은 피해가 다음 것에게 넘어간다', tip: '하나에게 가장 센 한 방을 쓴다' }),
  skittish: T({ name: '놀람', desc: '모두를 때리는 기술이나 합격기에 놀라 모두를 들이받는다. 턴마다 한 번이다.', tip: '하나씩 조용히 친다' }),
  mirage: T({ name: '신기루', desc: '저보다 먼저 움직인 사람이 저만 겨눈 공격은 빗나간다', tip: '수비나 반격 자세로 늦게 움직여 친다. 굳히면 그친다.' }),
  waterskin: T({ name: '물주머니', by: 0.2, desc: '쓰러뜨리면 우리 모두의 마력이 {by%} 찬다', tip: '마력이 모자랄 때 잡는다' }),
  lookout: T({ name: '망보기', desc: '턴마다 하나만 겨눈 첫 공격은 누구를 겨눴든 피한다', tip: '가벼운 공격을 먼저 보내거나 모두를 때린다. 굳히면 그친다.' }),
  rolling: T({ name: '공 굴리기', by: 0.2, most: 2, desc: '앞줄과 뒷줄을 번갈아 덮친다. 구를 때마다 {by%}씩 세지고, {most}배를 넘지는 않는다.', tip: '덮칠 줄이 모두 수비로 받으면 공이 부서져 나뒹군다' }),
  counting: T({ name: '양 세기', turns: 5, desc: '우리가 움직일 때마다 한 마리씩 센다. {turns}번째로 움직인 사람은 잠든다. 쉬는 것은 세지 않는다.', tip: '누가 {turns}번째가 될지 정한다. 반격 자세로 기다려도 세지 않는다.' }),
  headwind: T({ name: '맞바람', by: 0.7, desc: '서 있는 동안 우리가 멀리서 치는 기술이 {by%}만 듣는다', tip: '가까이서 먼저 잡는다. 굳히면 그친다.' }),
  rainy: T({ name: '비구름', turns: 2, desc: '비를 뿌려 우리도 적도 {turns}턴 동안 젖는다. 젖으면 번개가 더 아프고 불이 덜 듣는다.', tip: '번개를 쓰고 불은 아껴 둔다' }),
  stray: T({ name: '아무 데나 벼락', desc: '기를 모아 북을 치면 누구에게든 벼락이 떨어진다. 젖은 것부터 맞고, 저희끼리도 맞는다.', tip: '기를 끊거나, 저희 머리에 떨어지게 둔다' }),
  testrun: T({ name: '시험 표적', turns: 3, desc: '턴이 끝나면 체력이 도로 가득 찬다. {turns}번까지다.', tip: '한 턴 안에 쓰러뜨린다' }),
  adapt: T({ name: '적응', by: 0.35, desc: '한 번 맞은 수는 그 뒤로 {by%}만 듣는다', tip: '아직 쓰지 않은 기술로 친다' }),
  paste: T({ name: '베껴 붙이기', by: 0.6, turns: 2, desc: '{turns}턴마다 곁의 적 하나를 체력 {by%}로 베껴 붙인다', tip: '먼저 잡는다' }),
  todo: T({ name: '미정', desc: '아직 정해지지 않아 턴마다 성질이 바뀐다', tip: '그 턴의 성질을 읽고 친다' }),
  wish: T({ name: '소원 접기', hits: 8, by: 0.5, desc: '우리가 적을 한 대 칠 때마다 작은 학을 하나 접는다. {hits}마리가 되면 적이 모두 체력을 {by%} 되찾는다.', tip: '여러 번 치지 말고 센 한 방으로 친다. 굳히면 접지 못한다.' }),
  flip: T({ name: '뒤집기', at: 0.15, by: 0.5, desc: '피해가 {by%}만 들어간다. 그래도 한 방에 최대 체력의 {at%}를 잃으면 뒤집혀 쓰러진다.', tip: '가장 센 한 방으로 친다. 독과 화상은 그대로 듣는다.' }),
  spring: T({ name: '튕기기', desc: '가까이서 맞으면 튕겨 올라 뒷줄에서 가장 약해진 사람을 덮친다. 턴마다 한 번이다.', tip: '멀리서 치거나, 한 번에 쓰러뜨린다' }),
  wired: T({ name: '실 나팔', desc: '저에게 걸린 나쁜 상태가 실을 타고 곁의 적 모두에게 옮는다', tip: '독, 화상, 마비를 이것에게 건다' }),
  famine: T({ name: '허기', by: 0.6, desc: '서 있는 동안 우리가 되찾는 체력이 {by%} 줄어든다', tip: '먼저 잡는다. 굳히면 그친다.' }),
  unstring: T({ name: '끈 풀기', desc: '서 있는 동안 우리가 단 노리개가 모두 듣지 않는다', tip: '먼저 잡는다. 굳히면 그친다.' }),
  namecall: T({ name: '이름 부르기', turns: 1, desc: '턴마다 한 사람의 이름을 부른다. 그 사람이 나서서 치면 대답한 것이 되어 홀린다.', tip: '불린 사람은 치지 않는다. 쉬거나 고치거나 물건을 쓰거나, 반격 자세로 기다린다.' }),
  dread: T({ name: '무서운 곶감', by: 0.35, desc: '서 있는 동안 곁의 적이 겁을 내어 {by%} 덜 아프게 때린다', tip: '맨 나중까지 남겨 둔다. 혼자 남으면 떡을 두고 떠난다.' }),
  tug: T({ name: '줄 당기기', by: 0.15, desc: '우리 가운데 맹공 자세인 사람마다 이 적이 {by%}씩 더 다친다. 치지 않는 사람도 센다.', tip: '여럿이 함께 맹공 자세를 잡고 친다' }),
  windguard: T({ name: '바람막이', by: 0.6, desc: '서 있는 동안 적 모두를 때리는 기술이 {by%}만 듣는다. 합격기는 그대로 듣는다.', tip: '이것부터 잡거나 하나씩 친다. 굳히면 그친다.' }),
  reel: T({ name: '얼레 감기', desc: '턴마다 곁의 적 하나를 끌어당겨 먼저 움직이게 한다', tip: '끌리는 적을 막거나 이것부터 잡는다. 합격기와 먼저 걸리는 기술은 더 빠르다.' }),
  hiccup: T({ name: '딸꾹질', by: 1.8, turns: 3, desc: '{turns}턴마다 딸꾹질을 한다. 그 턴에는 아무것도 못 하고 {by}배로 다친다.', tip: '목이 간질간질하다고 하면 다음 턴에 몰아친다' }),
  sidelong: T({ name: '딴청', desc: '보고 있는 사람이 아니라 그다음 자리에 선 사람을 문다', tip: '눈길을 받은 사람의 다음 사람이 막는다. 호령하면 딴청을 피우지 못한다.' }),
  long: T({ name: '긴 몸', by: 1.6, desc: '적 모두를 때리는 기술에는 {by}배로 다친다', tip: '모두를 때리는 기술을 쓴다. 이것 하나만 남아도 듣는다.' }),
  mellow: T({ name: '익어 가기', by: 0.15, turns: 3, desc: '{turns}턴이 지나면 빨갛게 익는다. 익은 것을 쓰러뜨리면 모두 체력을 {by%} 되찾는다.', tip: '익을 때까지 두었다가 잡는다. 급하면 그냥 잡아도 된다.' }),
  dice: T({ name: '주사위', by: 0.4, most: 1.6, desc: '턴마다 눈을 굴려 눈마다 {by%}의 힘으로 때린다. 하나가 나오면 헛디뎌 아무것도 못 하고 {most}배로 다친다.', tip: '큰 눈이 나온 턴에는 막고, 하나가 나온 턴에 몰아친다' }),
  kickback: T({ name: '뒷발질', by: 0.7, desc: '저보다 늦게 움직여 가까이서 친 사람을 {by%}의 힘으로 걷어찬다', tip: '먼저 움직여서 치거나 멀리서 친다' }),
  toss: T({ name: '엎어지고 젖혀지기', by: 0.6, desc: '턴마다 엎어지거나 젖혀진다. 엎어진 것은 피해가 {by%}만 들어간다. 둘 이상이 모두 같은 쪽이면 한 번씩 더 때린다.', tip: '젖혀진 것부터 친다. 하나만 남으면 더 때리지 못한다.' }),
  hitch: T({ name: '고삐 쥐기', desc: '서 있는 동안 선공 자세를 잡아도 먼저 움직이지 못한다. 빈틈은 그대로 보인다.', tip: '선공 말고 다른 자세를 잡는다. 이것부터 잡거나 굳힌다.' }),
  harbor: T({ name: '촉수 이불', desc: '턴마다 가장 다친 곁의 적을 촉수 속에 숨긴다. 숨은 것은 따로 겨눌 수 없다.', tip: '모두를 때리는 기술은 닿는다. 이것을 잡거나 굳히면 드러난다.' }),
  parted: T({ name: '짝 찾기', desc: '한 짝만 남은 채 턴이 끝나면 짝을 찾아 떠난다. 떠난 것에게서는 얻을 것이 없다.', tip: '둘 다 얻으려면 한 턴에 함께 쓰러뜨린다' }),
  snarl: T({ name: '실 엮기', by: 0.35, desc: '턴마다 두 사람을 실로 엮는다. 한 사람이 맞으면 다른 사람도 그 {by%}만큼 다친다.', tip: '엮인 둘이 함께 막는다. 이것을 잡거나 굳히면 풀린다.' }),
  peel: T({ name: '겹겹 껍질', hits: 3, turns: 1, desc: '껍질이 {hits}겹이고 한 대에 한 겹씩 벗겨진다. 다 벗기기 전에는 거의 다치지 않고, 가까이서 벗긴 사람은 눈물이 나 앞이 흐려진다.', tip: '멀리서 벗긴다. 여러 번 치면 빨리 벗겨진다.' }),
  aloof: T({ name: '제멋대로', by: 0.8, hits: 2, turns: 3, desc: '건드리지 않으면 {turns}턴 뒤에 선물을 두고 떠난다. 건드리면 턴마다 {hits}번씩 할퀸다.', tip: '내버려 두고 나머지부터 잡는다' }),
} satisfies Record<TraitId, TraitDef>;

export const TRAIT_IDS = Object.keys(TRAITS) as TraitId[];
export const traitDef = (id: TraitId): TraitDef => TRAITS[id];

/** 몹이 지닌 성질과 그 몹만의 값 */
export type Trait =
  | { id: 'swarm' | 'guard' | 'chief' | 'enrage' | 'bluff' | 'regen' | 'slippery' | 'split' | 'burst' | 'blind' | 'flurry' | 'decoy' }
  /** 버틸 때 적는 말. 이름 뒤에 이어진다 */
  | { id: 'sturdy'; how: string }
  /** 이만큼의 턴이 지나면 into가 된다 */
  | { id: 'hatch'; into: MobId; turns: number }
  /** 막아 주는 수 */
  | { id: 'shell'; hits: number }
  /** 솟구치며 쓰는 기술 */
  | { id: 'burrow'; strike: MobSkillId }
  /** 훔치는 기술 */
  | { id: 'thief'; snatch: MobSkillId }
  | { id: 'hunter' | 'leap' | 'nimble' | 'thorns' | 'pierce' | 'parrot' | 'rash' | 'wrap' | 'kin' | 'bait' }
  /** 자라는 단계의 수와, 자랄 때 적는 말. 이름 뒤에 이어진다 */
  | { id: 'grow'; steps: number; how: string }
  /** 이만큼의 턴이 지나면 달아난다 */
  | { id: 'runner'; turns: number }
  /** 이만큼의 턴이 지나면 이 기술을 쓰고 진다. 하루살이는 그동안에도 싸운다 */
  | { id: 'bloom'; skill: MobSkillId; turns: number }
  | { id: 'mayfly'; skill: MobSkillId; turns: number }
  | { id: 'seer' | 'glide' | 'twin' | 'train' | 'tinder' | 'peck' | 'din' | 'choir' | 'ignite' | 'rise' }
  | { id: 'cackle' | 'clump' | 'cling' | 'fortune' | 'swaddle' | 'chime' | 'vigil' | 'seesaw' | 'melt' | 'paper' | 'scapegoat' }
  | { id: 'siphon' | 'stick' | 'dart' | 'grip' | 'shoal' | 'mire' | 'arms' | 'upstream' | 'avenge' | 'battery' | 'skate' | 'usurp' | 'stubborn' | 'vault' }
  /** 쓰러진 것을 먹거나 일으킬 때, 부고를 돌릴 때, 우리를 따라 할 때, 불에 몸을 던질 때, 곁의 적을 닦아 줄 때, 우리의 좋은 상태를 잘라 낼 때 쓰는 기술 */
  | { id: 'feed' | 'raiser' | 'omen' | 'envy' | 'lured' | 'groom' | 'snip'; skill: MobSkillId }
  /** 집이 막아 주는 수와, 새 집을 쓸 때 적는 말. 이름 뒤에 이어진다 */
  | { id: 'rehome'; hits: number; how: string }
  | { id: 'late' | 'undo' | 'overflow' | 'leftover' | 'scrapon' | 'magnet' | 'probe' | 'herald' | 'thick' | 'gale' | 'share' | 'chiller' | 'domino' | 'waterskin' | 'lookout' | 'counting' | 'headwind' | 'stray' | 'testrun' | 'adapt' }
  /** 태엽을 감는 동안과 신기루로 서 있는 동안 머리 위에 띄우는 말 */
  | { id: 'unwind' | 'mirage'; hint: string }
  /** 곁의 기계를 돋울 때, 놀라 들이받을 때, 줄을 덮칠 때, 비를 뿌릴 때, 베껴 붙일 때 쓰는 기술 */
  | { id: 'charger' | 'skittish' | 'rolling' | 'rainy' | 'paste'; skill: MobSkillId }
  /** 턴마다 돌아가며 지니는 성질 */
  | { id: 'todo'; draws: Trait[] }
  /** 이만큼의 턴이 지나면 이 기술로 알을 두고 떠난다 */
  | { id: 'cuckoo'; skill: MobSkillId; egg: MobId; turns: number }
  /** 맨 나중에 움직인 사람을 무는지, 맨 먼저 움직인 사람을 무는지 */
  | { id: 'queue'; last: boolean }
  /** 숨어 있는 동안 머리 위에 띄우는 말과, 튀어나오며 쓰는 기술과, 그때 적는 말. 적는 말은 이름 뒤에 이어진다 */
  | { id: 'lurk'; hint: string; pounce: MobSkillId; leaps: string }
  /** 훔치는 기술 */
  | { id: 'filch'; snatch: MobSkillId }
  /** 쉬는 동안 머리 위에 띄우는 말과, 성을 낼 때 적는 말, 떠나며 두고 가는 것과 그때 적는 말. 적는 말은 이름 뒤에 이어진다 */
  | { id: 'lazy'; hint: string; wakes: string; leaves: { item: ItemId; how: string } }
  /** 가만히 있는 동안 머리 위에 띄우는 말과, 밥을 차리는 기술, 떠나며 두고 가는 것과 그때 적는 말 */
  | { id: 'cook'; hint: string; skill: MobSkillId; leaves: { item: ItemId; how: string } }
  | { id: 'wish' | 'flip' | 'wired' | 'famine' | 'unstring' | 'namecall' }
  /** 튕겨 올라 덮치는 기술 */
  | { id: 'spring'; skill: MobSkillId }
  /** 혼자 남아 떠나며 두고 가는 것과, 그때 적는 말. 이름 뒤에 이어진다 */
  | { id: 'dread'; leaves: { item: ItemId; how: string } }
  | { id: 'tug' | 'windguard' | 'reel' | 'hiccup' | 'sidelong' | 'long' | 'mellow' | 'dice' | 'kickback' | 'toss' | 'hitch' | 'harbor' | 'parted' | 'snarl' | 'peel' }
  /** 건드렸을 때 적는 말과, 떠나며 두고 가는 것과 그때 적는 말. 적는 말은 이름 뒤에 이어진다 */
  | { id: 'aloof'; wakes: string; leaves: { item: ItemId; how: string } };

/** 거꾸로 움직이는 몹이 머리 위에 내거는 자세 */
export const MIRROR: Record<StanceId, StanceId> = { normal: 'normal', assault: 'guard', guard: 'assault', first: 'counter', counter: 'first' };
