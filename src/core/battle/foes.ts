import { CLASSES } from '../../data/classes';
import { charmOf } from '../../data/gear';
import { ITEMS, ITEM_IDS } from '../../data/items';
import { MOBS, isBoss } from '../../data/mobs';
import { MOB_SKILLS, SKILLS } from '../../data/skills';
import { SHARED, STATUSES, lendable } from '../../data/status';
import { TRAITS, type Trait } from '../../data/traits';
import { counted, jeon, josa } from '../korean';
import { chance, int, pick, weighted } from '../rng';
import type { Battle, BattleEvent, Command, ItemId, MobId, MobSkillId, StanceId, StatusId, Tell, TraitId, Unit } from '../types';
import { SCORCH, VOW, alight, enwrap, expose, fall, gulp, hurt, lose, mend, plainDamage, unclench, winded } from './damage';
import { countered, stun } from './heroes';
import { assails } from './skills';
import { BAD, MAX_FOES, around, bearer, become, biterOf, buried, canAct, caught, cleanse, clearStatus, dozes, dragOut, flit, freeLane, hangs, has, held, hitters, joins, living, mobUnit, nested, placed, poised, proof, quarry, rangeOf, ratio, reachable, remains, rests, seatOf, seated, setStatus, sings, skillNo, soundest, spend, sting, summon, traitOf, unitOf, watchedRow, weakest } from './state';

// 적이 하려는 일을 정하고(예고) 실제로 움직인다

/** 그냥 때리려 할 때 성질마다 머리 위에 띄우는 말 */
const OMENS: Partial<Record<TraitId, Tell>> = {
  blind: { text: '더듬거린다', tone: 'info' },
  flurry: { text: '여러 번 찬다', tone: 'info' },
  hunter: { text: '사냥한다', tone: 'warn' },
  leap: { text: '뒷줄을 노린다', tone: 'info' },
  pierce: { text: '막아도 뚫는다', tone: 'info' },
  seer: { text: '눈이 밝다', tone: 'info' },
  peck: { text: '갑옷을 겨눈다', tone: 'info' },
  din: { text: '시끄럽게 운다', tone: 'info' },
  choir: { text: '가락을 맞춘다', tone: 'info' },
  ignite: { text: '몸이 뜨겁다', tone: 'info' },
  tinder: { text: '바싹 말랐다', tone: 'info' },
  cackle: { text: '웃음을 참는다', tone: 'info' },
  clump: { text: '먼지를 굴린다', tone: 'info' },
  fortune: { text: '엽전을 센다', tone: 'info' },
  lured: { text: '불빛을 찾는다', tone: 'info' },
  chime: { text: '속이 비었다', tone: 'info' },
  vigil: { text: '곁을 비춘다', tone: 'info' },
  melt: { text: '녹아내린다', tone: 'info' },
  paper: { text: '종이로 되어 있다', tone: 'info' },
  scapegoat: { text: '대신 받는다', tone: 'info' },
  dart: { text: '앞질러 문다', tone: 'warn' },
  grip: { text: '물면 놓지 않는다', tone: 'info' },
  groom: { text: '이를 살핀다', tone: 'info' },
  shoal: { text: '떼로 뭉쳤다', tone: 'info' },
  mire: { text: '펄투성이다', tone: 'info' },
  snip: { text: '머리를 살핀다', tone: 'info' },
  avenge: { text: '되물려 벼른다', tone: 'warn' },
  skate: { text: '물결을 탄다', tone: 'info' },
  cuckoo: { text: '알을 품었다', tone: 'info' },
  usurp: { text: '자리를 넓힌다', tone: 'info' },
  stubborn: { text: '고집을 부린다', tone: 'info' },
  vault: { text: '장대를 고른다', tone: 'info' },
  leftover: { text: '하던 일은 마친다', tone: 'info' },
  scrapon: { text: '나사가 헐겁다', tone: 'info' },
  magnet: { text: '쇠를 끌어당긴다', tone: 'info' },
  probe: { text: '빈틈을 찾는다', tone: 'warn' },
  herald: { text: '목청을 고른다', tone: 'info' },
  thick: { text: '등딱지가 두껍다', tone: 'info' },
  gale: { text: '자세를 흔든다', tone: 'warn' },
  share: { text: '꼭 붙어 선다', tone: 'info' },
  chiller: { text: '입김이 차다', tone: 'info' },
  domino: { text: '앞만 보고 걷는다', tone: 'info' },
  skittish: { text: '소리에 놀란다', tone: 'info' },
  waterskin: { text: '물통이 찰랑인다', tone: 'info' },
  lookout: { text: '망을 본다', tone: 'info' },
  headwind: { text: '맞바람을 일으킨다', tone: 'info' },
  rainy: { text: '구름이 묵직하다', tone: 'info' },
  stray: { text: '북을 만진다', tone: 'info' },
  adapt: { text: '공격을 익힌다', tone: 'info' },
  paste: { text: '풀을 갠다', tone: 'info' },
  flip: { text: '납작 엎드렸다', tone: 'info' },
  spring: { text: '튈 참이다', tone: 'info' },
  wired: { text: '실이 팽팽하다', tone: 'info' },
  famine: { text: '솥을 핥는다', tone: 'warn' },
  unstring: { text: '끈을 풀고 있다', tone: 'warn' },
  dread: { text: '모두 겁낸다', tone: 'info' },
  tug: { text: '바람을 탄다', tone: 'info' },
  windguard: { text: '바람을 막아선다', tone: 'info' },
  reel: { text: '줄을 감는다', tone: 'info' },
  sidelong: { text: '딴청을 부린다', tone: 'warn' },
  long: { text: '길게 늘어졌다', tone: 'info' },
  kickback: { text: '뒷발을 고른다', tone: 'info' },
  hitch: { text: '고삐를 쥐었다', tone: 'info' },
  harbor: { text: '촉수를 벌린다', tone: 'info' },
  parted: { text: '짝과 붙어 섰다', tone: 'info' },
  snarl: { text: '실을 엮는다', tone: 'info' },
  ape: { text: '따라 할 참이다', tone: 'info' },
  juggle: { text: '차이고 싶어 한다', tone: 'info' },
  puppet: { text: '매어 둘 것이 없다', tone: 'info' },
  dusky: { text: '그늘에 숨었다', tone: 'info' },
  clang: { text: '속이 울린다', tone: 'info' },
  beg: { text: '먹을 것을 찾는다', tone: 'info' },
  cozy: { text: '포근해 보인다', tone: 'info' },
  rub: { text: '지울 것을 찾는다', tone: 'info' },
  refute: { text: '점괘를 고른다', tone: 'info' },
  sieve: { text: '복을 거른다', tone: 'info' },
  savory: { text: '구수한 냄새가 난다', tone: 'info' },
  clatter: { text: '울릴까 봐 숨을 참는다', tone: 'info' },
  lull: { text: '소리 내어 읽는다', tone: 'warn' },
  waft: { text: '바람을 살핀다', tone: 'info' },
  shards: { text: '깨질까 조심한다', tone: 'info' },
};
/** 쉬는 턴에 머리 위에 띄우는 말. 적지 않은 것은 조는 것이다 */
const RESTS: Partial<Record<TraitId, string>> = { ram: '이마를 싸쥐었다', tipover: '엎어져 버둥거린다', waft: '바람에 날려 갔다' };
/** 기술을 쓰려는 턴에도 머리 위에 띄우는 말. 그 턴에 어떻게 맞설지가 이 말에 달렸다 */
const OPEN: TraitId[] = ['queue', 'probe', 'gale', 'mirage', 'counting', 'late', 'testrun', 'wish', 'famine', 'unstring', 'dread', 'hiccup', 'dice', 'mellow', 'peel', 'hitch', 'windguard', 'vane', 'lucky', 'dusky', 'fry', 'savory', 'leaky', 'scoop', 'clatter', 'lull', 'waft', 'tipover', 'moonpick', 'shards'];
/** 복주머니의 그림마다 띄우는 말 */
const POUCH = ['돈이 보인다', '떡이 보인다', '비어 보인다'];
/** 양을 셀 때 하는 말과, 몇 번째인지 말할 때의 말 */
const nth = (n: number): string => (n === 1 ? '첫' : counted(n));
/** 그냥 때리려 할 때 머리 위에 띄우는 말. 날쌘 적은 숨이 찼는지를, 달아나거나 질 적은 남은 턴을, 매달린 적은 어디에 있는지를, 모습이 바뀌는 적은 지금의 형편을 알린다. target은 노리는 사람이다 */
function omenOf(b: Battle, u: Unit, target: string | undefined): Tell | undefined {
  const trait = traitOf(u);
  if (trait && MOBS[u.mob!].trait?.id === 'todo') return { text: `지금은 ${TRAITS[trait.id].name}`, tone: 'warn' };
  if (trait?.id === 'nimble') return winded(b, u) ? { text: '숨이 차다', tone: 'info' } : { text: '몸이 가볍다', tone: 'info' };
  if (trait?.id === 'runner' || u.mem.took) return { text: `${(u.mem.left ?? 0) + 1}턴 뒤 달아난다`, tone: 'warn' };
  if (trait?.id === 'mayfly') return { text: `${u.mem.left ?? 0}턴 뒤 진다`, tone: 'info' };
  if (trait?.id === 'cling') return { text: hangs(u) ? '매달려 있다' : '곧 다시 오른다', tone: 'info' };
  if (trait?.id === 'queue') return { text: trait.last ? '맨 뒤를 문다' : '맨 앞을 문다', tone: 'warn' };
  if (trait?.id === 'siphon') return { text: u.mem.sac ? '배가 불렀다' : '배가 고프다', tone: 'info' };
  if (trait?.id === 'stick') return u.mem.latch && seated(b, u.mem.latch)?.uid === target ? { text: '들러붙었다', tone: 'warn' } : { text: '업힐 데를 찾는다', tone: 'info' };
  if (trait?.id === 'arms') return { text: `다리가 ${u.mem.arms}개다`, tone: 'info' };
  if (trait?.id === 'rehome') return { text: u.form === 1 ? '맨몸이다' : '집 속에 있다', tone: 'info' };
  if (trait?.id === 'upstream') return u.form === 1 ? { text: '붉게 물들었다', tone: 'warn' } : { text: u.mem.steps ? `${u.mem.steps}칸 올랐다` : '거슬러 오르려 한다', tone: 'info' };
  if (trait?.id === 'battery') return u.form === 1 ? { text: '불이 켜졌다', tone: 'warn' } : { text: '번개를 기다린다', tone: 'info' };
  if (trait?.id === 'late') return { text: (u.mem.due ?? 0) >= u.hp ? '곧 쓰러진다' : '한 박자 늦다', tone: 'info' };
  if (trait?.id === 'undo') return { text: u.spent.includes('undo') ? '되감기를 다 썼다' : '되감을 수 있다', tone: 'info' };
  if (trait?.id === 'overflow') return { text: u.spent.includes('overflow') ? '더는 넘치지 않는다' : '숫자가 꽉 찼다', tone: 'info' };
  if (trait?.id === 'unwind') return { text: `태엽이 ${TRAITS.unwind.turns - (u.mem.wound ?? 0)}칸 남았다`, tone: 'info' };
  if (trait?.id === 'charger') return { text: u.form === 1 ? '전구가 나갔다' : '혼자 깜박인다', tone: 'info' };
  if (trait?.id === 'mirage') return { text: trait.hint, tone: 'info' };
  if (trait?.id === 'testrun') return { text: runsLeft(u) > 0 ? `${runsLeft(u)}번 더 채운다` : '더는 못 채운다', tone: 'info' };
  if (trait?.id === 'counting') return tallier(b)?.uid === u.uid ? { text: `${nth(TRAITS.counting.turns - (u.mem.count ?? 0))} 번째가 잠든다`, tone: 'warn' } : { text: '따라 센다', tone: 'info' };
  if (trait?.id === 'wish') return { text: u.mem.folds ? `학을 ${u.mem.folds}마리 접었다` : '접을 참이다', tone: folded(u) ? 'warn' : 'info' };
  if (trait?.id === 'hiccup') return { text: hiccups(u, 1) ? '목이 간질간질하다' : '숨을 참고 있다', tone: 'info' };
  if (trait?.id === 'dice') return { text: `눈이 ${u.mem.eye} 나왔다`, tone: u.mem.eye! >= BIG_EYE ? 'warn' : 'info' };
  if (trait?.id === 'mellow') return { text: u.form === 1 ? '다 익었다' : `${u.mem.left}턴 뒤 익는다`, tone: 'info' };
  if (trait?.id === 'peel') return { text: u.mem.shell ? `껍질이 ${u.mem.shell}겹이다` : '속이 드러났다', tone: 'info' };
  if (trait?.id === 'vane') return { text: u.mem.side === 0 ? '앞줄을 본다' : '뒷줄을 본다', tone: 'warn' };
  if (trait?.id === 'lucky') return { text: POUCH[u.form]!, tone: 'info' };
  if (trait?.id === 'piggy') return { text: (u.mem.gulps ?? 0) >= TRAITS.piggy.hits ? '배가 부르다' : '돈 냄새를 맡는다', tone: 'info' };
  if (trait?.id === 'fry') return { text: u.form === 1 ? '한쪽이 익었다' : '아직 덜 익었다', tone: 'info' };
  if (trait?.id === 'leaky') return { text: u.mem.holes ? `구멍이 ${counted(u.mem.holes)} 개다` : '배가 빵빵하다', tone: 'info' };
  if (trait?.id === 'scoop') return { text: u.form === 1 ? '담아서 안고 있다' : '담을 것을 찾는다', tone: 'info' };
  if (trait?.id === 'tipover') return { text: '묵직하게 버틴다', tone: 'info' };
  if (trait?.id === 'moonpick') return { text: '온전한 사람을 노린다', tone: 'warn' };
  if (trait?.id === 'sworn') return target ? VOW : { text: '싸울 데를 찾는다', tone: 'info' };
  // 소리를 내지 못하면 부르지도 못한다
  if (trait?.id === 'namecall') return target ? { text: '이름을 부른다', tone: 'warn' } : undefined;
  return trait && OMENS[trait.id];
}

/** 이보다 작지 않은 눈이 나오면 조심하라고 알린다 */
const BIG_EYE = 5;
/** 세 턴에 한 번 딸꾹질을 하는 턴인지. ahead는 몇 턴 뒤인지다 */
const hiccups = (u: Unit, ahead = 0): boolean => (u.mem.clock! + ahead) % TRAITS.hiccup.turns === 0;
/** 딴청을 부리는 것이 보고 있는 사람과, 실제로 물 그다음 자리의 사람. 호령한 사람이 있으면 그 사람을 보고 그대로 문다 */
function glance(b: Battle, u: Unit): { eyes: Unit; prey: Unit } | null {
  const to = foeTarget(b, u, 'any');
  if (!to) return null;
  const line = drawn(b, u) ? [to] : reachable(b, u, 'any');
  const at = line.indexOf(to);
  return { eyes: line[(at + line.length - 1) % line.length]!, prey: to };
}

/** 명령을 고르기 전에 자세와 행동을 정한다. 플레이어는 이 예고를 보고 고른다 */
export function planFoe(b: Battle, ev: BattleEvent[], u: Unit): void {
  const m = MOBS[u.mob!];
  if (m.trait?.id === 'todo') u.mem.guise = pick(b.rng, m.trait.draws.map((_, i) => i).filter((i) => i !== u.mem.guise));
  const trait = traitOf(u);
  if (trait?.id === 'hatch') {
    stir(u);
    return;
  }
  if (trait?.id === 'mirage') shape(ev, u, 1);
  if (trait?.id === 'vane') {
    u.mem.side = u.mem.side === 0 ? 1 : 0;
    shape(ev, u, u.mem.side);
  }
  if (trait?.id === 'unwind' && u.form === 1) {
    Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text: trait.hint, tone: 'info' } });
    return;
  }
  if (trait?.id === 'bloom') {
    swell(u, trait);
    return;
  }
  if (m.still) {
    u.plan = { kind: 'idle' };
    return;
  }
  // 나동그라졌거나, 날려 갔거나, 글 읽는 소리에 잠들었다
  if (rests(b, u)) {
    Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text: (u.form === 1 || has(u, 'under') ? RESTS[trait?.id ?? 'lull'] : undefined) ?? '꾸벅꾸벅 존다', tone: 'info' } });
    return;
  }
  if (trait?.id === 'ram' || trait?.id === 'tipover' || trait?.id === 'snap') shape(ev, u, 0);
  if (trait?.id === 'snap') {
    Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text: '턱을 벌리고 있다', tone: 'warn' } });
    return;
  }
  // 처음에는 들린 채로 나타난다
  if (trait?.id === 'pound' && u.form === 0 && b.round > 1) {
    const to = foeTarget(b, u, 'any');
    shape(ev, u, 1);
    u.mem.aims = to ? seatOf(b, to) : 0;
    Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text: '번쩍 들렸다', tone: 'info', target: to?.uid } });
    return;
  }
  if ((trait?.id === 'lazy' || trait?.id === 'cook') && dozes(u)) {
    Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text: trait.hint, tone: 'info' } });
    return;
  }
  // 덤불인 척 숨어 있다가 튀어나온다. 누구를 노리는지는 알 수 없다
  if (trait?.id === 'lurk' && u.mem.lurk) {
    Object.assign(u, { stance: 'normal', plan: { kind: 'skill', skill: trait.pounce }, tell: { text: trait.hint, tone: 'warn' } });
    return;
  }
  if (trait?.id === 'aloof' && dozes(u)) {
    Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text: u.mem.left! > 1 ? `${u.mem.left}턴 뒤 떠난다` : '곧 떠나려 한다', tone: 'info' } });
    return;
  }
  if (trait?.id === 'hiccup') {
    u.mem.clock! += 1;
    if (hiccups(u)) {
      u.mem.hic = b.round;
      Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text: '딸꾹질을 한다', tone: 'info' } });
      return;
    }
  }
  if (trait?.id === 'dice') {
    Object.assign(u.mem, { eye: int(b.rng, 1, 6), eyeAt: b.round });
    if (u.mem.eye === 1) {
      Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text: '하나가 나와 헛디뎠다', tone: 'info' } });
      return;
    }
  }
  if (trait?.id === 'train') {
    follow(b, u);
    return;
  }
  takeStance(b, u);
  if (trait?.id === 'burrow' && tunnel(b, u, trait)) return;
  if (trait?.id === 'thief' || (trait?.id === 'filch' && !u.mem.took && goods(b).length > 0)) {
    prowl(b, u, trait);
    return;
  }
  if ((trait?.id === 'runner' || u.mem.took) && bolt(u)) return;
  if ((trait?.id === 'mayfly' || trait?.id === 'cuckoo') && wane(u, trait)) return;
  if (trait?.id === 'grow') grow(ev, u, trait, b.round > 1);
  const quirk = trait && quirkOf(b, u, trait);
  if (quirk) {
    u.plan = { kind: 'skill', skill: quirk.skill, target: quirk.tell.target };
    u.tell = quirk.tell;
    if (u.stance === 'counter') u.stance = 'normal';
    return;
  }
  if (u.mem.mimic) {
    u.plan = { kind: 'attack' };
    u.tell = { text: '흉내를 낸다', tone: 'warn' };
    return;
  }
  if (u.charging) {
    const { skill } = u.charging;
    const target = aimless(u, skill) ? undefined : reaim(b, u, 'near');
    u.plan = { kind: 'skill', skill, target };
    u.stance = 'normal';
    u.tell = { text: MOB_SKILLS[skill].name, tone: 'warn', target };
    return;
  }
  if (m.coward && u.hp <= u.maxHp * m.coward && chance(b.rng, 0.55)) {
    u.plan = { kind: 'flee' };
    u.stance = poised(u) ? 'first' : 'normal';
    u.tell = { text: '달아나려 한다', tone: 'info' };
    return;
  }
  if (m.twitch && chance(b.rng, m.twitch)) {
    // 깨진 몹은 두 번 움직이거나 멈춘다
    u.mem.twice = chance(b.rng, 0.55) ? 1 : 0;
    u.tell = u.mem.twice ? { text: '두 번 움직인다', tone: 'warn' } : { text: '멈췄다', tone: 'info' };
    u.plan = u.mem.twice ? { kind: 'attack' } : { kind: 'idle' };
    u.stance = 'normal';
    return;
  }
  u.mem.twice = 0;
  if (m.windup && !idle(b, u, m.windup.skill) && chance(b.rng, m.windup.chance)) {
    const { skill, hint = '기를 모은다' } = m.windup;
    const to = aimless(u, skill) ? null : foeTarget(b, u, 'near');
    u.plan = { kind: 'charge', skill, target: to?.uid };
    u.stance = 'normal';
    u.tell = { text: hint, tone: 'info', target: to?.uid };
    return;
  }
  // 다친 사람을 쫓거나 한 사람에게 들러붙거나 이름을 부르거나 끝장을 보려는 적은 누구에게 갈지 미리 알린다
  const look = trait?.id === 'sidelong' ? glance(b, u) : null;
  const target = look ? look.prey.uid : trait?.id === 'namecall' ? callee(b, u)?.uid : trait?.id === 'hunter' || trait?.id === 'moonpick' || u.mem.latch || (trait?.id === 'sworn' && reachable(b, u, 'any').some((x) => seatOf(b, x) === u.mem.sworn)) ? foeTarget(b, u, 'near', seated(b, u.mem.latch)?.uid)?.uid : undefined;
  if (trait?.id === 'moonpick') shape(ev, u, Number(living(b, 'ally').some((x) => x.uid === target && x.hp >= x.maxHp)));
  const omen = omenOf(b, u, target);
  u.plan = { kind: 'attack', target };
  if (omen) u.tell = { ...omen, target };
  for (const [skill, p] of Object.entries(m.skills) as [MobSkillId, number][]) {
    if (!chance(b.rng, p) || idle(b, u, skill)) continue;
    // 뒷줄까지 닿는 기술이면 뒷줄에서도 다친 사람을 찾는다
    const prey = target && trait?.id === 'hunter' && MOB_SKILLS[skill].reach === 'any' ? foeTarget(b, u, 'any')?.uid : target;
    u.plan = { kind: 'skill', skill, target: prey };
    u.tell = omen && (prey || (trait && OPEN.includes(trait.id)) || m.trait?.id === 'todo') ? { ...omen, target: prey } : null;
    if (u.stance === 'counter') u.stance = 'normal';
    break;
  }
  if (!look) return;
  u.mem.eyes = seatOf(b, look.eyes);
  // 머리 위에는 보고 있는 사람만 뜬다. 되받아치려고 기다리는 턴에는 아무도 물지 않는다
  if (u.stance === 'counter') u.tell = null;
  else if (u.tell) u.tell.target = look.eyes.uid;
}

/** 모두 할 일을 정한 뒤에, 곁의 적이나 우리에게 손을 대는 것들이 움직인다. 얼레는 하나를 끌고, 말미잘은 하나를 숨기고, 윷가락은 한꺼번에 뒤집히고, 뜨개실은 둘을 엮고, 꼭두각시는 하나에 줄을 맨다 */
export function conspire(b: Battle, ev: BattleEvent[]): void {
  const foes = living(b, 'enemy');
  for (const x of foes) {
    delete x.mem.nest;
    delete x.mem.pulled;
  }
  for (const x of foes) if (traitOf(x)?.id === 'hiccup') shape(ev, x, x.mem.hic === b.round ? 1 : 0);
  const sticks = foes.filter((x) => traitOf(x)?.id === 'toss');
  for (const x of sticks) shape(ev, x, chance(b.rng, 0.5) ? 1 : 0);
  const alike = sticks.length > 1 && sticks.every((x) => x.form === sticks[0]!.form);
  for (const x of sticks) {
    x.mem.alike = alike ? 1 : 0;
    if (canAct(x) && !has(x, 'charm')) x.tell = alike ? { text: '모두 같은 쪽이다', tone: 'warn' } : { text: x.form === 1 ? '엎어졌다' : '젖혀졌다', tone: 'info' };
  }
  for (const u of foes) {
    const id = traitOf(u)?.id;
    if (!canAct(u) || has(u, 'charm')) continue;
    const mates = foes.filter((x) => x.uid !== u.uid && traitOf(x)?.id !== id && !buried(x));
    if (id === 'reel') {
      const hauled = mates.filter((x) => canAct(x) && !has(x, 'frost') && !x.charging && x.plan !== null && x.plan.kind !== 'idle' && x.mem.hauled !== b.round && !(traitOf(x)?.id === 'hiccup' && hiccups(x, 1)));
      const to = hauled.length > 0 ? pick(b.rng, hauled) : undefined;
      if (to) {
        to.mem.hauled = b.round;
        to.tell = { ...to.tell, text: '줄에 끌린다', tone: 'warn' };
      }
    }
    if (id === 'harbor') {
      // 다친 것이 없으면 맨 앞의 것을 감싼다
      const to = weakest(mates.filter((x) => !isBoss(x.mob) && !nested(b, x)));
      if (to) {
        to.mem.nest = seatOf(b, u);
        to.tell = { ...to.tell, text: '촉수 속에 숨었다', tone: 'info' };
      }
    }
    if (id === 'puppet') tie(b, ev, u, mates);
    if (id === 'snarl') {
      const free = around(b, 'ally');
      if (free.length < 2 || free.some((x) => has(x, 'snagged'))) continue;
      const one = pick(b.rng, free);
      for (const x of [one, pick(b.rng, free.filter((y) => y !== one))]) setStatus(ev, x, 'snagged', 0);
    }
  }
}

/** 그냥 치려는 곁의 적 하나에 줄을 맨다. 맨 턴에는 저는 치지 않는다. 기다렸다 되받아치려는 것과 왕에게는 매지 못한다 */
function tie(b: Battle, ev: BattleEvent[], u: Unit, mates: readonly Unit[]): void {
  const trait = traitOf(u);
  const free = mates.filter((x) => canAct(x) && !has(x, 'charm') && !isBoss(x.mob) && !x.mem.pulled && x.plan?.kind === 'attack' && x.stance !== 'counter');
  if (trait?.id !== 'puppet' || free.length === 0) return;
  const to = pick(b.rng, free);
  to.mem.pulled = seatOf(b, u);
  to.tell = { ...to.tell, text: '매여서 두 번 친다', tone: 'warn' };
  Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text: '줄을 당긴다', tone: 'warn' } });
  ev.push({ t: 'mobskill', uid: u.uid, skill: trait.skill, targets: [to.uid] });
}
/** 줄을 쥔 꼭두각시가 쓰러지거나 굳으면 매인 것이 풀려난다 */
export function untie(b: Battle, ev: BattleEvent[]): void {
  for (const x of living(b, 'enemy')) {
    const by = seated(b, x.mem.pulled);
    if (!by || (!by.gone && canAct(by) && !has(by, 'charm'))) continue;
    delete x.mem.pulled;
    x.tell = null;
    if (x.mem.acted !== b.round) ev.push({ t: 'log', text: `${josa(x.name, '을', '를')} 당기던 줄이 풀렸다`, tone: 'good' });
  }
}
/** 도로 꽂는 것에게 by가 건 나쁜 것을 by에게 옮긴다. 적이 거는 것만큼만 아프다. 누가 걸었는지 모르면 그대로 둔다 */
export function rebut(b: Battle, ev: BattleEvent[], by?: Unit): void {
  for (const u of living(b, 'enemy').filter((x) => traitOf(x)?.id === 'refute')) {
    const put = BAD.filter((s) => u.mem[`back:${s}`] !== undefined);
    for (const s of put) {
      const turns = u.mem[`back:${s}`]!;
      delete u.mem[`back:${s}`];
      if (!by || by.hp <= 0 || !has(u, s)) continue;
      clearStatus(b, ev, u, s);
      if (s === 'stun') delete u.status.steady;
      ev.push({ t: 'quirk', uid: u.uid, trait: 'refute' }, { t: 'log', text: `${josa(u.name, '이', '가')} ${josa(STATUSES[s].name, '을', '를')} ${by.name}에게 도로 꽂았다`, tone: 'bad' });
      if (proof(by, s)) ev.push({ t: 'block', uid: by.uid });
      else afflicted(ev, u, by, s, turns);
    }
  }
}
/** 우리가 되찾은 체력을 복조리가 걸러 가장 다친 적에게 준다. 굳으면 거르지 못한다. healed는 되찾은 체력을 모두 더한 것이다 */
export function sift(b: Battle, ev: BattleEvent[], healed: number): void {
  if (healed <= 0) return;
  for (const u of living(b, 'enemy').filter((x) => traitOf(x)?.id === 'sieve' && canAct(x) && !has(x, 'charm'))) {
    const low = weakest(living(b, 'enemy').filter((x) => x.hp < x.maxHp && !buried(x)));
    if (!low) return;
    ev.push({ t: 'quirk', uid: u.uid, trait: 'sieve' });
    mend(ev, low, healed * TRAITS.sieve.by, { by: u.uid });
  }
}
/** 던져졌던 원반이 돌아오며 뒷줄을 친다. 맞거나 굳었으면 돌아오지 못한다 */
export function homing(b: Battle, ev: BattleEvent[]): void {
  for (const u of living(b, 'enemy')) {
    const trait = traitOf(u);
    if (trait?.id !== 'boomerang' || u.mem.flown !== b.round) continue;
    delete u.mem.flown;
    if (!canAct(u) || has(u, 'charm') || !exposed(b).some((x) => x.row === 1)) continue;
    u.mem.side = 1;
    ev.push({ t: 'act', uid: u.uid });
    foeSkill(b, ev, u, trait.back);
    u.mem.side = 0;
  }
}

/** 모습을 바꾸고 화면에 알린다 */
export function shape(ev: BattleEvent[], u: Unit, form: number): void {
  if (u.form === form) return;
  u.form = form;
  ev.push({ t: 'form', uid: u.uid, form });
}
/** 누구에게 갈지 저도 모르는 기술인지. 제 몸에 쓰는 것과, 아무 데나 떨어지는 벼락이다 */
const aimless = (u: Unit, id: MobSkillId): boolean => MOB_SKILLS[id].reach === 'self' || traitOf(u)?.id === 'stray';
/** 시험 표적이 앞으로 체력을 채울 수 있는 횟수 */
export const runsLeft = (u: Unit): number => TRAITS.testrun.turns - (u.mem.runs ?? 0);
/** 소리 내어 양을 세는 것. 여럿이면 맨 앞의 것만 센다 */
export const tallier = (b: Battle): Unit | undefined => living(b, 'enemy').find((x) => traitOf(x)?.id === 'counting' && canAct(x));

/** 작은 학을 절반까지 접었는지. 곧 소원을 빈다 */
export const folded = (u: Unit): boolean => (u.mem.folds ?? 0) * 2 >= TRAITS.wish.hits;
/** 이번 턴에 이름을 부를 사람. 이번 턴에 다른 것이 부른 사람을 먼저 거르고, 지난 턴에 불린 사람도 되도록 거른다 */
function callee(b: Battle, u: Unit): Unit | undefined {
  const awake = sings(u) ? reachable(b, u, 'any').filter((x) => canAct(x) && !has(x, 'charm')) : [];
  const by = (key: 'victim' | 'hail', x: Unit): boolean => living(b, u.side).some((f) => f.mem[key] === seatOf(b, x));
  const free = awake.filter((x) => !by('victim', x));
  const fresh = free.filter((x) => !by('hail', x));
  const to = awake.length > 0 ? (drawn(b, u) ?? pick(b.rng, [fresh, free, awake].find((list) => list.length > 0)!)) : undefined;
  u.mem.victim = to ? seatOf(b, to) : 0;
  return to;
}
/** 이번 턴에 이 사람의 이름을 부르고 있는 적 */
export const callersOf = (b: Battle, u: Unit): Unit[] => living(b, 'enemy').filter((x) => traitOf(x)?.id === 'namecall' && x.mem.victim === seatOf(b, u) && sings(x));

/** 몹이 따라 하는 우리의 좋은 상태 */
export const ENVIED: StatusId[] = ['might', 'ward', 'vajra', 'dodge'];
/** 우리에게는 걸려 있고 이 적에게는 없는 좋은 상태 */
const envied = (b: Battle, u: Unit): StatusId[] => ENVIED.filter((s) => !has(u, s) && living(b, 'ally').some((x) => has(x, s)));
/** 다시 일으킬 수 있는 것. 한 번 불려 온 것은 다시 일어나지 못한다 */
const risers = (b: Battle): Unit[] => remains(b).filter((x) => !x.mem.hollow);
/** 나쁜 것을 닦아 줄 곁의 적. 가장 많이 다친 것부터 본다 */
const grimy = (b: Battle, u: Unit): Unit | null => weakest(living(b, u.side).filter((x) => x.uid !== u.uid && !buried(x) && BAD.some((s) => has(x, s))));
/** 전기를 나눠 받을 곁의 기계. 가장 센 것부터 본다 */
const drained = (b: Battle, u: Unit): Unit | undefined => living(b, u.side).filter((x) => x.uid !== u.uid && MOBS[x.mob!].numb && !has(x, 'might')).sort((a, z) => z.atk - a.atk)[0];
/** 베껴 붙일 곁의 적. 가장 튼튼한 것부터 본다. 베낀 것을 또 베끼지는 않는다 */
const original = (b: Battle, u: Unit): Unit | undefined =>
  living(b, u.side).length < MAX_FOES ? living(b, u.side).filter((x) => x.uid !== u.uid && !x.mem.hollow && !isBoss(x.mob) && !buried(x)).sort((a, z) => z.maxHp - a.maxHp)[0] : undefined;
/** 비를 맞을 쪽. 우리도 적도 모두 맞는다 */
const under = (b: Battle): Unit[] => b.units.filter((x) => x.hp > 0 && !x.gone && !buried(x) && !held(x));
/** 이 사람에게 걸린, 잘라 낼 수 있는 좋은 상태 */
const locks = (x: Unit): StatusId[] => (Object.keys(x.status) as StatusId[]).filter((s) => has(x, s) && lendable(s));

/** 마지막에 쓴 기술이 있고, 그것이 기다리는 중이 아닌 사람인지 */
const scrawled = (x: Unit): boolean => {
  const id = skillNo(x.mem.wrote ?? 0);
  return id !== undefined && (x.cooldown[id] ?? 0) === 0;
};
/** 문 사람이 마지막에 쓴 기술을 지운다. 노리던 사람이면 미리 알린 그 기술이다. 이미 기다리는 기술은 지울 것이 없다. 기다림은 턴이 끝날 때 걸린다 */
function rubOut(ev: BattleEvent[], u: Unit, to: Unit): void {
  const no = (u.plan?.kind === 'skill' && u.plan.target === to.uid ? u.mem.rubs : to.mem.wrote) ?? 0;
  const id = skillNo(no);
  if (!id || (to.cooldown[id] ?? 0) > 0) return;
  to.mem.wiped = no;
  ev.push({ t: 'quirk', uid: to.uid, trait: 'rub' }, { t: 'log', text: `${to.name}의 ${josa(SKILLS[id].name, '이', '가')} 지워졌다. 다음 턴에는 쓰지 못한다.`, tone: 'bad' });
}

/** 이번 턴에 제 성질을 부리려는지. 그러면 쓸 기술과 머리 위에 띄울 말을 돌려준다 */
function quirkOf(b: Battle, u: Unit, trait: Trait): { skill: MobSkillId; tell: Tell } | null {
  switch (trait.id) {
    case 'feed':
      return remains(b).length > 0 ? { skill: trait.skill, tell: { text: '먹으러 간다', tone: 'warn' } } : null;
    case 'raiser':
      return risers(b).length > 0 ? { skill: trait.skill, tell: { text: '요령을 흔들려 한다', tone: 'warn' } } : null;
    case 'envy':
      return envied(b, u).length > 0 ? { skill: trait.skill, tell: { text: '따라 하려 한다', tone: 'warn' } } : null;
    case 'omen': {
      // 부고는 한 번에 한 사람에게만 돌린다
      const to = living(b, 'ally').some((x) => has(x, 'doomed')) ? null : foeTarget(b, u, 'any');
      return to && { skill: trait.skill, tell: { text: '부고를 돌리려 한다', tone: 'warn', target: to.uid } };
    }
    case 'groom':
      return grimy(b, u) && { skill: trait.skill, tell: { text: '닦아 주려 한다', tone: 'warn' } };
    case 'snip': {
      const to = drawn(b, u) ?? quarry(b, u, 'any').find((x) => locks(x).length > 0);
      return to && locks(to).length > 0 ? { skill: trait.skill, tell: { text: '잘라 내려 한다', tone: 'warn', target: to.uid } } : null;
    }
    case 'charger':
      return u.form === 0 && drained(b, u) ? { skill: trait.skill, tell: { text: '전기를 나눠 준다', tone: 'warn' } } : null;
    case 'rolling': {
      const next = u.mem.side === 0 ? 1 : 0;
      // 덮칠 줄에 아무도 없으면 남은 줄을 이어서 덮친다
      u.mem.side = exposed(b).some((x) => x.row === next) ? next : 1 - next;
      return { skill: trait.skill, tell: { text: u.mem.side === 0 ? '앞줄을 덮친다' : '뒷줄을 덮친다', tone: 'warn' } };
    }
    case 'boomerang':
      u.mem.side = 0;
      return { skill: trait.skill, tell: { text: '던져졌다 돌아온다', tone: 'warn' } };
    case 'rub': {
      const loud = drawn(b, u);
      const inked = (loud ? [loud] : reachable(b, u, 'any')).filter(scrawled);
      if (inked.length === 0) return null;
      const to = pick(b.rng, inked);
      u.mem.rubs = to.mem.wrote!;
      return { skill: trait.skill, tell: { text: `'${SKILLS[skillNo(u.mem.rubs)!].name}' 지우기`, tone: 'warn', target: to.uid } };
    }
    case 'whirl':
    case 'ram': {
      const to = foeTarget(b, u, MOB_SKILLS[trait.skill].reach === 'any' ? 'any' : 'near');
      return to && { skill: trait.skill, tell: { text: trait.id === 'whirl' ? '빙글빙글 돈다' : '이마를 들이민다', tone: 'warn', target: to.uid } };
    }
    case 'dough':
      return u.mem.taut ? { skill: trait.skill, tell: { text: '길게 늘어났다', tone: 'warn' } } : null;
    case 'pound': {
      u.form = 1;
      const seen = reachable(b, u, 'any');
      const to = seen.find((x) => seatOf(b, x) === u.mem.aims) ?? foeTarget(b, u, 'any');
      return to && { skill: trait.skill, tell: { text: '내리찍는다', tone: 'warn', target: to.uid } };
    }
    case 'rainy':
      return living(b, 'ally').some((x) => !has(x, 'wet')) ? { skill: trait.skill, tell: { text: '비를 뿌리려 한다', tone: 'info' } } : null;
    case 'paste':
      u.mem.clock = (u.mem.clock ?? 0) + 1;
      return u.mem.clock % TRAITS.paste.turns === 0 && original(b, u) ? { skill: trait.skill, tell: { text: '베껴 붙이려 한다', tone: 'warn' } } : null;
    default:
      return null;
  }
}
/** 쓰러진 것을 먹거나 일으키고, 우리를 따라 하고, 곁의 적을 닦아 주거나 돋우거나 베끼고, 비를 뿌리고, 공을 굴린다. 그새 할 것이 없어졌으면 그냥 때린다. 여느 기술이면 false */
function indulge(b: Battle, ev: BattleEvent[], u: Unit, trait: Trait): boolean {
  if (trait.id === 'charger' || trait.id === 'paste') {
    const to = trait.id === 'paste' ? original(b, u) : u.form === 0 ? drained(b, u) : undefined;
    if (!to) strike(b, ev, u);
    else {
      ev.push({ t: 'mobskill', uid: u.uid, skill: trait.skill, targets: [to.uid] });
      if (trait.id === 'paste') duplicate(b, ev, to);
      else setStatus(ev, to, 'might', 1);
    }
    return true;
  }
  if (trait.id === 'rainy') {
    ev.push({ t: 'mobskill', uid: u.uid, skill: trait.skill, targets: [u.uid] }, { t: 'log', text: '비가 내려 모두 젖는다', tone: 'plain' });
    for (const x of under(b)) setStatus(ev, x, 'wet', TRAITS.rainy.turns);
    return true;
  }
  if (trait.id === 'rolling') {
    roll(b, ev, u, trait.skill);
    return true;
  }
  const patient = trait.id === 'groom' ? grimy(b, u) : null;
  if (patient && trait.id === 'groom') {
    ev.push({ t: 'mobskill', uid: u.uid, skill: trait.skill, targets: [patient.uid] });
    cleanse(b, ev, patient);
    mend(ev, patient, patient.maxHp * MOB_SKILLS[trait.skill].heal!);
    return true;
  }
  if (trait.id !== 'feed' && trait.id !== 'raiser' && trait.id !== 'envy' && trait.id !== 'groom') return false;
  const use = (): void => void ev.push({ t: 'mobskill', uid: u.uid, skill: trait.skill, targets: [u.uid] });
  const [body] = trait.id === 'feed' ? remains(b) : trait.id === 'raiser' ? risers(b) : [];
  const good = trait.id === 'envy' ? envied(b, u) : [];
  if (body) {
    body.mem.used = 1;
    use();
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 쓰러진 ${josa(body.name, '을', '를')} ${trait.id === 'feed' ? '먹어 치웠다' : '일으켰다'}`, tone: 'bad' });
    if (trait.id === 'raiser') summon(b, ev, [body.mob!], true, TRAITS.raiser.by);
    else {
      u.mem.fed = (u.mem.fed ?? 0) + 1;
      mend(ev, u, u.maxHp * MOB_SKILLS[trait.skill].heal!);
    }
  } else if (good.length > 0) {
    use();
    for (const s of good) setStatus(ev, u, s, TRAITS.envy.turns);
  } else strike(b, ev, u);
  return true;
}

/** 곁의 적을 그대로 베껴 붙인다. 베낀 것은 쓰러뜨려도 얻을 것이 없다 */
function duplicate(b: Battle, ev: BattleEvent[], from: Unit): void {
  const u = mobUnit(b, from.mob!, from.row, freeLane(b, from.side, from.row));
  const hp = Math.max(1, Math.round(from.maxHp * TRAITS.paste.by));
  Object.assign(u, { name: `${from.name} 사본`, hp, maxHp: hp, mem: { ...u.mem, hollow: 1 } });
  joins(b, ev, u);
}
/** 공을 굴려 한 줄을 덮친다. 굴릴수록 공이 커진다. 그 줄이 모두 막아 서면 공이 부서져 나뒹군다 */
function roll(b: Battle, ev: BattleEvent[], u: Unit, skill: MobSkillId): void {
  const row = skillAim(b, u, skill);
  const blocked = row.length > 0 && row.every((x) => x.stance === 'guard' || has(x, 'vajra'));
  foeSkill(b, ev, u, skill);
  if (u.hp <= 0) return;
  u.mem.rolled = blocked ? 0 : (u.mem.rolled ?? 0) + 1;
  shape(ev, u, u.mem.rolled > BIG ? 1 : 0);
  if (!blocked) return;
  ev.push({ t: 'log', text: `${u.name}의 공이 부서졌다! 중심을 잃고 나뒹군다`, tone: 'good' });
  setStatus(ev, u, 'broken', 1);
}
/** 이보다 많이 굴리면 공이 커 보인다 */
const BIG = 2;

/** 바로 앞 턴에 맞은 것만 흉내 낸다. 굳거나 홀려 한 턴을 넘기면 잊는다 */
export function recall(u: Unit): void {
  if (traitOf(u)?.id !== 'parrot') return;
  u.mem.mimic = u.mem.heard ?? 0;
  delete u.mem.heard;
}

/** 꽃봉오리는 가만히 부풀다가 때가 되면 핀다. 얼면 멎는다 */
function swell(u: Unit, { skill }: Extract<Trait, { id: 'bloom' }>): void {
  const { left = 1 } = u.mem;
  u.stance = 'normal';
  if (has(u, 'frost')) Object.assign(u, { plan: { kind: 'idle' }, tell: { text: '얼어서 피지 못한다', tone: 'info' } });
  else {
    const ripe = left <= 1;
    u.plan = ripe ? { kind: 'skill', skill } : { kind: 'idle' };
    u.tell = ripe ? { text: '곧 핀다', tone: 'warn' } : { text: `${left - 1}턴 뒤 핀다`, tone: 'info' };
    u.mem.left = left - 1;
  }
}

/** 머물 날이 하루씩 준다. 마지막 날이면 하루살이는 가진 것을 모두 터뜨리고, 뻐꾸기는 알을 맡긴다 */
function wane(u: Unit, { id, skill }: Extract<Trait, { id: 'mayfly' | 'cuckoo' }>): boolean {
  u.mem.left = (u.mem.left ?? 1) - 1;
  if (u.mem.left > 0) return false;
  Object.assign(u, { stance: 'normal', plan: { kind: 'skill', skill }, tell: { text: id === 'mayfly' ? '마지막 잔치다' : '알을 맡기려 한다', tone: 'warn' } });
  return true;
}
/** 알을 두고 떠난다 */
function forsake(b: Battle, ev: BattleEvent[], u: Unit, egg: MobId): void {
  u.gone = true;
  ev.push({ t: 'leave', uid: u.uid }, { t: 'log', text: `${josa(u.name, '이', '가')} 알을 맡기고 떠났다`, tone: 'bad' });
  summon(b, ev, [egg]);
}

/** 줄지어 다니는 것들. 싸움에 들어선 차례가 줄의 차례다 */
const file = (b: Battle): Unit[] => living(b, 'enemy').filter((x) => traitOf(x)?.id === 'train');
/** 맨 앞의 것이 물 사람을 정하고, 나머지는 따라 문다. 맨 앞이 막히면 모두 선다 */
function follow(b: Battle, u: Unit): void {
  const line = file(b);
  const head = line[0]!;
  Object.assign(u.mem, { place: line.indexOf(u), head: Number(head.uid.slice(1)) });
  u.stance = 'normal';
  if (u !== head && head.plan?.kind !== 'attack') {
    Object.assign(u, { plan: { kind: 'idle' }, tell: { text: '앞이 막혔다', tone: 'info' } });
    return;
  }
  const target = u === head ? foeTarget(b, u, 'near')?.uid : (head.plan as { target?: string }).target;
  u.plan = { kind: 'attack', target };
  u.tell = u === head ? { text: '앞장선다', tone: 'warn', target } : { text: '뒤따른다', tone: 'info', target };
}
/** 이번 턴에 f가 to의 뒤를 따라 무는지 */
export const trails = (f: Unit, to: Unit): boolean => (f.mem.place ?? 0) > 0 && to.uid === `e${f.mem.head}`;
/** 아직 물지 않은 것들과, 그것들이 따르는 맨 앞의 것 */
export function lineUp(b: Battle): { head?: Unit; rest: Unit[] } {
  const rest = file(b).filter((x) => x.mem.place && x.plan?.kind === 'attack' && x.mem.bit !== b.round);
  return { head: rest[0] && b.units.find((x) => trails(rest[0]!, x)), rest };
}
/** 맨 앞의 것이 쓰러지거나 굳으면, 아직 물지 않은 것들이 줄줄이 걸려 넘어진다 */
export function tumble(b: Battle, ev: BattleEvent[]): void {
  const { head, rest: line } = lineUp(b);
  if (!head || (canAct(head) && !has(head, 'charm'))) return;
  for (const x of line) {
    Object.assign(x, { plan: { kind: 'idle' }, tell: null });
    ev.push({ t: 'trip', uid: x.uid });
  }
  ev.push({ t: 'log', text: `${josa(head.name, '이', '가')} 멈춰 서자 뒤의 것들이 줄줄이 걸려 넘어졌다!`, tone: 'good' });
}
/** 장대를 짚고 떠 있다가 기를 끊긴 것이 떨어진다 */
export function plummet(b: Battle, ev: BattleEvent[]): void {
  for (const x of living(b, 'enemy')) {
    if (!vaulting(x) || x.charging) continue;
    touchDown(b, ev, x);
    ev.push({ t: 'log', text: `${josa(x.name, '이', '가')} 장대를 놓치고 떨어졌다!`, tone: 'good' });
    setStatus(ev, x, 'broken', 0);
  }
}
/** 고집스러운 것은 누가 때렸는지, 익히는 것은 무슨 수로 때렸는지 새겨 둔다. 한 번에 이어 때린 것은 하나로 친다 */
export function resent(b: Battle): void {
  for (const x of living(b, 'enemy')) {
    const { met } = x.mem;
    if (!met) continue;
    delete x.mem.met;
    if (traitOf(x)?.id === 'adapt') x.mem[`knows${met}`] = 1;
    else x.mem.knew = met;
  }
}
/** 신기루를 띄우던 것이 굳으면 신기루가 걷힌다 */
export function clearUp(b: Battle, ev: BattleEvent[]): void {
  for (const x of living(b, 'enemy')) if (traitOf(x)?.id === 'mirage' && !canAct(x)) shape(ev, x, 0);
}
/** 흩어진 부품이 가장 약해진 기계에 달라붙는다. 여럿을 함께 때리는 도중에는 붙지 않아야 예상한 대로 들어간다 */
export function clad(b: Battle, ev: BattleEvent[]): void {
  for (const x of b.units.filter((u) => u.mem.loose)) {
    delete x.mem.loose;
    const mate = weakest(living(b, x.side).filter((y) => MOBS[y.mob!].numb && !y.mem.shell));
    if (!mate) continue;
    ev.push({ t: 'log', text: `${x.name}의 부품이 ${mate.name}에게 붙었다`, tone: 'bad' });
    enwrap(ev, mate, 'scrap', TRAITS.scrapon.hits);
  }
}
/** 실로 이어진 것에게 걸린 나쁜 상태가 곁의 적 모두에게 옮는다. 옮겨 가다 다른 실에 걸린 것이 되돌아오지는 않는다 */
export function relay(b: Battle, ev: BattleEvent[]): void {
  const wired = living(b, 'enemy').filter((x) => traitOf(x)?.id === 'wired');
  /** 독과 화상이 아픈 정도 */
  const ache = (x: Unit, s: StatusId): number => (s === 'burn' || s === 'poison' ? (x.sting[s] ?? 0) : 0);
  const calls = wired.flatMap((from) => BAD.flatMap((s) => (from.mem[`wire:${s}`] === undefined ? [] : [{ from, s, turns: from.mem[`wire:${s}`]!, hurts: ache(from, s) }])));
  for (const { from, s, turns, hurts } of calls) {
    const passed: BattleEvent[] = [];
    for (const x of living(b, 'enemy')) {
      // 이미 더 오래 걸려 있어도, 더 아픈 독과 불은 옮는다
      if (x.uid === from.uid || buried(x) || ((x.status[s] ?? 0) > turns && ache(x, s) >= hurts)) continue;
      const to = bearer(b, x);
      if (s === 'stun') stun(passed, to, turns);
      else if (s === 'burn' || s === 'poison') sting(passed, to, s, turns, hurts);
      else setStatus(passed, to, s, turns);
    }
    // 버티는 것과 듣지 않는 것뿐이면 옮은 것이 없다
    if (passed.some((e) => e.t === 'status' && e.on)) ev.push({ t: 'quirk', uid: from.uid, trait: 'wired' }, { t: 'log', text: `${josa(STATUSES[s].name, '이', '가')} 실을 타고 곁의 적에게 옮았다`, tone: 'good' });
    ev.push(...passed);
  }
  for (const x of wired) for (const s of BAD) delete x.mem[`wire:${s}`];
}
/** 작은 학을 다 접은 종이학이 소원을 빌어 적이 모두 기운을 되찾는다 */
export function grant(b: Battle, ev: BattleEvent[]): void {
  for (const u of living(b, 'enemy').filter((x) => traitOf(x)?.id === 'wish')) {
    if ((u.mem.folds ?? 0) >= TRAITS.wish.hits && canAct(u)) {
      u.mem.folds = 0;
      ev.push({ t: 'quirk', uid: u.uid, trait: 'wish' }, { t: 'log', text: `${josa(u.name, '이', '가')} 소원을 빌었다! 적이 모두 기운을 되찾는다.`, tone: 'bad' });
      for (const x of living(b, 'enemy')) mend(ev, x, x.maxHp * TRAITS.wish.by, { by: u.uid });
    }
    shape(ev, u, folded(u) ? 1 : 0);
  }
}
/** 서서 움직일 수 있는 동안 우리 모두에게 걸어 두는 것 */
const PALLS = [['famine', 'starved'], ['unstring', 'unstrung']] as const;
/** 이 성질로 우리를 덮고 있는 적이 있는지 */
export const palled = (b: Battle, id: (typeof PALLS)[number][0]): boolean => living(b, 'enemy').some((x) => traitOf(x)?.id === id && canAct(x));
/** 배를 곯리거나 노리개의 끈을 푸는 적이 우리를 덮는다. 잡거나 굳히면 곧바로 걷힌다 */
export function pall(b: Battle, ev: BattleEvent[]): void {
  for (const [id, s] of PALLS) {
    const on = palled(b, id);
    for (const x of living(b, 'ally')) {
      if (!on) clearStatus(b, ev, x, s);
      else if (!has(x, s)) setStatus(ev, x, s, Infinity);
    }
  }
  // 뜨개실이 쓰러지거나 굳으면 엮인 것도 풀린다
  if (!living(b, 'enemy').some((x) => traitOf(x)?.id === 'snarl' && canAct(x))) for (const x of living(b, 'ally')) clearStatus(b, ev, x, 'snagged');
  // 숨긴 것을 보는 노리개도 끈이 풀린 동안에는 보지 못한다
  for (const x of living(b, 'enemy')) if (x.mem.bared) x.mem.bared = palled(b, 'unstring') ? 2 : 1;
}
/** 누군가 움직인 뒤에 적들의 자리와 줄과 새겨 둔 것이 바뀐다 */
export function regroup(b: Battle, ev: BattleEvent[]): void {
  clad(b, ev);
  relay(b, ev);
  grant(b, ev);
  flit(b, ev);
  tumble(b, ev);
  untie(b, ev);
  plummet(b, ev);
  resent(b);
  clearUp(b, ev);
  pall(b, ev);
}
/** 요란한 소리에 놀라 모두를 들이받을 적과 그 기술. 턴마다 한 번이다 */
export const startled = (b: Battle): { by: Unit; skill: MobSkillId }[] =>
  living(b, 'enemy').flatMap((by) => {
    const trait = traitOf(by);
    return trait?.id === 'skittish' && by.mem.bit !== b.round && canAct(by) && !has(by, 'charm') ? [{ by, skill: trait.skill }] : [];
  });
export function startle(b: Battle, ev: BattleEvent[]): void {
  for (const { by, skill } of startled(b)) {
    if (living(b, 'ally').length === 0) return;
    by.mem.bit = b.round;
    ev.push({ t: 'act', uid: by.uid }, { t: 'log', text: `${josa(by.name, '이', '가')} 놀라 날뛴다!`, tone: 'bad' });
    foeSkill(b, ev, by, skill);
  }
}
/** 튕겨 올라 덮칠 사람. 눈길을 끈 사람이 먼저고, 없으면 뒷줄에서, 뒷줄이 비었으면 앞줄에서 가장 약해진 사람이다 */
export function pressed(b: Battle, u: Unit): Unit | null {
  const pool = quarry(b, u, 'any');
  const back = pool.filter((x) => x.row === 1);
  return drawn(b, u) ?? weakest(back.length > 0 ? back : pool);
}
/** 지금 누르면 튕겨 오를 것인지. 턴마다 한 번이다 */
export const springy = (b: Battle, u: Unit): boolean => traitOf(u)?.id === 'spring' && u.mem.bit !== b.round && canAct(u) && !has(u, 'charm');
/** by가 방금 가까이서 눌러 튕겨 오를 것과 그 기술. 되받아친 것에는 튀지 않는다 */
export const sprung = (b: Battle, by: Unit): { u: Unit; skill: MobSkillId }[] =>
  living(b, 'enemy').flatMap((u) => {
    const trait = traitOf(u);
    return trait?.id === 'spring' && u.mem.coiled && by.side === 'ally' && springy(b, u) ? [{ u, skill: trait.skill }] : [];
  });
export function rebound(b: Battle, ev: BattleEvent[], by: Unit): void {
  const list = sprung(b, by);
  for (const x of b.units) delete x.mem.coiled;
  for (const { u, skill } of list) {
    if (living(b, 'ally').length === 0) return;
    u.mem.bit = b.round;
    ev.push({ t: 'act', uid: u.uid }, { t: 'log', text: `${josa(u.name, '이', '가')} 튕겨 올랐다!`, tone: 'bad' });
    foeSkill(b, ev, u, skill, pressed(b, u)?.uid);
  }
}
/** 이름이 불린 사람이 나서서 치면 대답한 것이 되어 홀린다 */
export function answer(b: Battle, ev: BattleEvent[], who: readonly Unit[], cmd: Command): void {
  if (!assails(cmd)) return;
  for (const u of who) {
    if (u.hp <= 0 || callersOf(b, u).length === 0) continue;
    ev.push({ t: 'quirk', uid: u.uid, trait: 'namecall' }, { t: 'log', text: `${u.name}, 저도 모르게 대답했다!`, tone: 'bad' });
    if (proof(u, 'charm')) ev.push({ t: 'block', uid: u.uid });
    else setStatus(ev, u, 'charm', TRAITS.namecall.turns);
  }
}
/** 우리가 움직일 때마다 양을 한 마리씩 센다. 다 셌을 때 움직인 사람은 그대로 잠든다 */
export function tally(b: Battle, ev: BattleEvent[], who: readonly Unit[]): void {
  for (const u of who) {
    const sheep = tallier(b);
    if (!sheep) return;
    sheep.mem.count = (sheep.mem.count ?? 0) + 1;
    ev.push({ t: 'say', uid: sheep.uid, text: `${counted(sheep.mem.count)} 마리` });
    if (sheep.mem.count < TRAITS.counting.turns) continue;
    sheep.mem.count = 0;
    if (u.hp <= 0 || has(u, 'vajra')) continue;
    if (!has(u, 'steady')) {
      u.mem.slept = b.round;
      ev.push({ t: 'log', text: `${u.name}, 양을 따라 세다 잠들었다`, tone: 'bad' });
    }
    stun(ev, u, 1);
  }
}
/** by가 방금 곁의 적을 때린 것을 보고 되물 적. 턴마다 한 번이다 */
export const avengers = (b: Battle, by: Unit, hit: readonly string[]): Unit[] =>
  living(b, 'enemy').filter((x) => traitOf(x)?.id === 'avenge' && x.mem.bit !== b.round && hit.some((uid) => uid !== x.uid) && canAct(x) && !has(x, 'charm') && reachable(b, x, 'any').includes(by));
/** 곁의 적을 때린 사람을 곧바로 되문다. hit은 방금 맞은 것들이다 */
export function avenge(b: Battle, ev: BattleEvent[], by: Unit, hit: readonly string[]): void {
  for (const x of avengers(b, by, hit)) {
    if (by.hp <= 0) return;
    x.mem.bit = b.round;
    ev.push({ t: 'act', uid: x.uid }, { t: 'log', text: `${josa(x.name, '이', '가')} 앙갚음한다!`, tone: 'bad' }, { t: 'melee', uid: x.uid, target: by.uid });
    bite(b, ev, x, by, TRAITS.avenge.by);
  }
}

/** 저보다 늦게 움직인 by에게 방금 가까이서 맞아 걷어찰 것들. 한 사람이 움직일 때마다 한 번이다 */
export const buckers = (b: Battle, by: Unit): Unit[] => living(b, 'enemy').filter((x) => x.mem.kicked && by.side === 'ally' && canAct(x) && !has(x, 'charm'));
export function buck(b: Battle, ev: BattleEvent[], by: Unit): void {
  for (const x of buckers(b, by)) {
    if (by.hp <= 0) break;
    ev.push({ t: 'act', uid: x.uid }, { t: 'log', text: `${josa(x.name, '이', '가')} 뒷발로 걷어찬다!`, tone: 'bad' }, { t: 'melee', uid: x.uid, target: by.uid });
    bite(b, ev, x, by, TRAITS.kickback.by);
  }
  // 차인 사람이 되받아친 것까지 지워야, 다음 사람이 대신 차이지 않는다
  for (const x of b.units) delete x.mem.kicked;
}

/** 껍질을 가까이서 벗긴 사람의 눈에 눈물이 난다. 이어 치던 것을 마친 뒤다 */
export function weep(b: Battle, ev: BattleEvent[]): void {
  for (const x of b.units) {
    if (x.mem.tears && x.hp > 0) {
      ev.push({ t: 'quirk', uid: x.uid, trait: 'peel' });
      setStatus(ev, x, 'sooty', TRAITS.peel.turns);
    }
    delete x.mem.tears;
  }
}

/** 때가 되면 달아난다. 달아날 턴이면 true */
function bolt(u: Unit): boolean {
  const { left = 0 } = u.mem;
  u.mem.left = left - 1;
  if (left > 0) return false;
  u.stance = 'normal';
  u.plan = { kind: 'flee' };
  u.tell = { text: '달아나려 한다', tone: 'warn' };
  return true;
}

/** 깨어날 때까지 남은 턴을 알린다. 그동안에는 약하게 때리거나 가만히 있는다 */
function stir(u: Unit): void {
  const left = u.mem.hatch ?? 1;
  u.stance = 'normal';
  u.plan = { kind: MOBS[u.mob!].still ? 'idle' : 'attack' };
  u.tell = left > 1 ? { text: `${left}턴 뒤 깨어난다`, tone: 'info' } : { text: '곧 깨어난다', tone: 'warn' };
}

/** 턴이 끝날 때 깨어날 날이 하루 가까워진다. 굳거나 얼면 멎는다. 깨어났으면 true */
export function ripen(b: Battle, ev: BattleEvent[], u: Unit): boolean {
  const trait = traitOf(u);
  if (trait?.id !== 'hatch' || has(u, 'stun') || has(u, 'frost')) return false;
  u.mem.hatch = (u.mem.hatch ?? 1) - 1;
  if (u.mem.hatch > 0) return false;
  become(b, ev, u, trait.into);
  usurp(b, ev, u);
  return true;
}
/** 둥지에서 밀려날 것. 체력이 가장 많이 남은 적이고, 주인과 왕은 밀리지 않는다 */
export const ousted = (b: Battle, u: Unit): Unit | undefined =>
  living(b, u.side).filter((x) => x.uid !== u.uid && !isBoss(x.mob) && !has(x, 'sprawled')).sort((a, z) => z.hp - a.hp)[0];
/** 막 깨어난 것이 곁의 적 하나를 둥지 밖으로 밀어낸다 */
function usurp(b: Battle, ev: BattleEvent[], u: Unit): void {
  const out = traitOf(u)?.id === 'usurp' ? ousted(b, u) : undefined;
  if (!out) return;
  out.gone = true;
  unclench(b, ev, out);
  ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${josa(out.name, '을', '를')} 둥지 밖으로 밀어냈다!`, tone: 'good' }, { t: 'leave', uid: out.uid });
}

/** 턴이 끝날 때 저마다 다시 갖추는 것. 맞지 않았으면 폭포를 한 칸 오르고, 떨어진 다리가 돋고, 새 집을 주워 쓰고, 조금 전으로 되감기고, 체력을 도로 채우고, 태엽이 풀리거나 감기고, 전구에 불이 들어온다. 그늘에 다시 숨고, 복주머니의 그림이 바뀐다 */
export function restore(b: Battle, ev: BattleEvent[], u: Unit): void {
  const trait = traitOf(u);
  const turn = (form: number, text?: string, tone: 'good' | 'bad' = 'bad'): void => {
    if (u.form === form) return;
    shape(ev, u, form);
    if (text) ev.push({ t: 'log', text, tone });
  };
  /** 버릇대로 체력을 to까지 되찾는다 */
  const regain = (id: 'undo' | 'testrun', to: number, text: string): void => {
    ev.push({ t: 'quirk', uid: u.uid, trait: id }, { t: 'log', text, tone: 'bad' });
    mend(ev, u, to - u.hp, { by: u.uid });
  };
  if (trait?.id === 'undo' && ratio(u) < TRAITS.undo.at && u.hp < (u.mem.was ?? 0) && spend(u, 'undo')) regain('undo', u.mem.was!, `${josa(u.name, '이', '가')} 되감겨 조금 전으로 돌아갔다!`);
  if (trait?.id === 'testrun' && u.hp < u.maxHp && runsLeft(u) > 0) {
    u.mem.runs = (u.mem.runs ?? 0) + 1;
    regain('testrun', u.maxHp, `${u.name}, 시험이 끝나 체력을 도로 채운다`);
  }
  // 굳거나 얼면 태엽이 풀리지 않는다. 다 풀려 멎은 것은 그동안에도 감긴다
  if (trait?.id === 'unwind' && (u.form === 1 || (!has(u, 'stun') && !has(u, 'frost')))) {
    u.mem.wound = u.form === 1 ? 0 : (u.mem.wound ?? 0) + 1;
    if (u.form === 1) turn(0, `${josa(u.name, '이', '가')} 태엽을 다 감았다`);
    else if (u.mem.wound >= TRAITS.unwind.turns) {
      turn(1, `${u.name}, 태엽이 다 풀려 멎었다`, 'good');
      setStatus(ev, u, 'broken', 1);
    }
  }
  if (trait?.id === 'charger' && u.form === 1) {
    u.mem.left = (u.mem.left ?? 1) - 1;
    if (u.mem.left <= 0) turn(0, `${u.name}, 전구에 다시 불이 들어왔다`);
  }
  if (trait?.id === 'upstream') {
    u.mem.steps = hitters(b, u).length > 0 ? 0 : Math.min(TRAITS.upstream.turns, (u.mem.steps ?? 0) + 1);
    const top = u.mem.steps === TRAITS.upstream.turns;
    turn(top ? 1 : 0, top ? `${josa(u.name, '이', '가')} 폭포를 다 올라 붉게 물들었다!` : undefined);
  }
  if (trait?.id === 'arms' && u.mem.arms! < TRAITS.arms.hits) {
    u.mem.arms! += 1;
    turn(TRAITS.arms.hits - u.mem.arms!);
  }
  if (trait?.id === 'mellow' && u.form === 0) {
    u.mem.left = (u.mem.left ?? 1) - 1;
    if (u.mem.left <= 0) turn(1, `${josa(u.name, '이', '가')} 빨갛게 익었다`, 'good');
  }
  if (trait?.id === 'dusky' || trait?.id === 'beg') turn(0);
  if (trait?.id === 'lucky') turn((u.form + 1) % POUCH.length);
  if (trait?.id === 'rehome' && u.form === 1) {
    u.mem.left = (u.mem.left ?? 1) - 1;
    if (u.mem.left > 0) return;
    u.mem.shell = trait.hits;
    turn(0, `${josa(u.name, '이', '가')} ${trait.how}`);
    ev.push({ t: 'shell', uid: u.uid, left: trait.hits });
  }
}

/** 뻗었던 형제가 다시 일어난다 */
export function arise(ev: BattleEvent[], u: Unit): void {
  if (!u.mem.laid || has(u, 'sprawled')) return;
  delete u.mem.laid;
  ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 벌떡 일어났다!`, tone: 'bad' });
  mend(ev, u, u.maxHp * TRAITS.kin.by - u.hp, { by: u.uid });
}

/** 불씨로 남은 것이 되살아난다 */
export function rekindle(ev: BattleEvent[], u: Unit): void {
  if (!u.mem.embers) return;
  delete u.mem.embers;
  u.form = 0;
  ev.push({ t: 'form', uid: u.uid, form: 0 }, { t: 'log', text: `${u.name}, 불씨가 다시 타올랐다!`, tone: 'bad' });
  mend(ev, u, u.maxHp * TRAITS.rise.by - u.hp, { by: u.uid });
}

/** 이 가운데 입을 모아 노래할 것들. 우는 벌레가 둘 이상이고 이끄는 것이 있어야 한다 */
export function choirOf(list: readonly Unit[]): Unit[] {
  const band = list.filter((x) => (traitOf(x)?.id === 'choir' || traitOf(x)?.id === 'din') && sings(x));
  return band.length > 1 && band.some((x) => traitOf(x)?.id === 'choir') ? band : [];
}
/** 노래로 서로를 북돋운다 */
export function chorus(b: Battle, ev: BattleEvent[]): void {
  const lead = choirOf(living(b, 'enemy')).find((x) => traitOf(x)?.id === 'choir');
  const worn = living(b, 'enemy').filter((x) => x.hp < x.maxHp);
  if (!lead || worn.length === 0) return;
  ev.push({ t: 'log', text: '벌레들이 입을 모아 노래한다. 적이 모두 기운을 차린다.', tone: 'bad' });
  for (const x of worn) mend(ev, x, x.maxHp * TRAITS.choir.by, { by: lead.uid });
}

/** 덩이 둘이 턴이 끝날 때까지 함께 서 있으면 하나로 뭉친다. 굳거나 얼면 구르지 못한다 */
export function amass(b: Battle, ev: BattleEvent[]): void {
  const [u, x] = living(b, 'enemy').filter((f) => traitOf(f)?.id === 'clump' && f.form === 0 && !has(f, 'stun') && !has(f, 'frost'));
  if (!u || !x) return;
  x.gone = true;
  Object.assign(u, { form: 1, hp: u.hp + x.hp, maxHp: u.maxHp + x.maxHp });
  if (!x.mem.hollow) u.mem.lumps = 1;
  ev.push({ t: 'leave', uid: x.uid, fades: true }, { t: 'maxhp', uid: u.uid, hp: u.hp, maxHp: u.maxHp }, { t: 'form', uid: u.uid, form: 1 }, { t: 'log', text: `${josa(u.name, '이', '가')} 하나로 뭉쳐 커졌다!`, tone: 'bad' });
}

/** 같은 것끼리 붙어 서서 체력을 고르게 나눈다. 굳은 것은 끼지 못한다 */
export function huddle(b: Battle, ev: BattleEvent[]): void {
  const band = living(b, 'enemy').filter((x) => traitOf(x)?.id === 'share' && !has(x, 'stun'));
  const [first] = band;
  if (!first || band.every((x) => ratio(x) === ratio(first))) return;
  const share = band.reduce((n, x) => n + x.hp, 0) / band.reduce((n, x) => n + x.maxHp, 0);
  for (const x of band) x.hp = Math.max(1, Math.round(x.maxHp * share));
  ev.push({ t: 'even', shares: band.map((x) => ({ uid: x.uid, hp: x.hp })) }, { t: 'log', text: `${josa(first.name, '이', '가')} 붙어 서서 체력을 고르게 나눴다`, tone: 'bad' });
}

/** 내려온 것이 다시 매달린다. 내려온 턴과 그다음 턴 동안은 바닥에 있다 */
export function climb(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (traitOf(u)?.id !== 'cling' || hangs(u) || u.mem.low === b.round || has(u, 'stun') || has(u, 'frost')) return;
  u.form = 0;
  ev.push({ t: 'form', uid: u.uid, form: 0 });
}

/** 초가 제 몸을 태워 녹아내린다. 얼면 녹지 않는다 */
export function gutter(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (traitOf(u)?.id !== 'melt' || has(u, 'frost')) return;
  lose(b, ev, u, u.maxHp * TRAITS.melt.ebbs, 'burn');
  if (u.hp <= 0 || u.form >= MELTS) return;
  u.form += 1;
  ev.push({ t: 'form', uid: u.uid, form: u.form });
}
/** 녹으면서 모습이 바뀌는 수 */
const MELTS = 2;

/** 들키지 않은 우렁이가 밥을 차려, 가장 다친 사람이 기운을 차린다. 들켰으면 그 턴은 거른다 */
export function serve(b: Battle, ev: BattleEvent[]): void {
  for (const u of living(b, 'enemy')) {
    const trait = traitOf(u);
    if (trait?.id !== 'cook') continue;
    const seen = u.mem.seen === 1;
    delete u.mem.seen;
    if (seen) continue;
    const low = weakest(around(b, 'ally'));
    if (!low || low.hp >= low.maxHp || !canAct(u)) continue;
    ev.push({ t: 'mobskill', uid: u.uid, skill: trait.skill, targets: [low.uid] });
    mend(ev, low, low.maxHp * TRAITS.cook.by, { by: u.uid });
  }
}

/** 그것만 남으면 가진 것을 두고 떠나는 적인지 */
export const departs = (u: Unit): boolean => dozes(u) || traitOf(u)?.id === 'dread';
/** 느긋한 것이나 무서운 곶감만 남으면 먹을 것을 두고, 복덩이만 남으면 돈을 두고 떠난다 */
export function drift(b: Battle, ev: BattleEvent[]): void {
  const foes = living(b, 'enemy');
  if (foes.length === 0) return;
  if (foes.every((x) => traitOf(x)?.id === 'fortune')) {
    for (const u of foes) {
      const gift = u.level * TRAITS.fortune.by;
      b.coins += gift;
      u.gone = true;
      ev.push({ t: 'leave', uid: u.uid }, { t: 'log', text: `${josa(u.name, '이', '가')} 엽전 ${jeon(gift)}을 두고 떠났다`, tone: 'gold' });
    }
    return;
  }
  if (foes.every(departs)) for (const u of foes) bequeath(b, ev, u);
}
/** 가진 것을 두고 떠난다 */
function bequeath(b: Battle, ev: BattleEvent[], u: Unit): void {
  const { leaves } = traitOf(u) as Extract<Trait, { id: 'lazy' | 'cook' | 'dread' | 'aloof' }>;
  b.bag[leaves.item] += 1;
  u.gone = true;
  ev.push({ t: 'leave', uid: u.uid }, { t: 'log', text: `${josa(u.name, '이', '가')} ${leaves.how}`, tone: 'gold' });
}
/** 턴이 끝날 때 제 발로 떠나는 것. 아무도 건드리지 않은 길고양이는 선물을 두고, 저만 남은 짝은 짝을 찾으러 간다 */
export function estrange(b: Battle, ev: BattleEvent[]): void {
  for (const u of living(b, 'enemy')) {
    const id = traitOf(u)?.id;
    if (!canAct(u)) continue;
    if (id === 'aloof' && dozes(u)) {
      u.mem.left = (u.mem.left ?? 1) - 1;
      if (u.mem.left <= 0) bequeath(b, ev, u);
    }
    if (id !== 'parted' || !b.units.some((x) => x.uid !== u.uid && x.mob === u.mob) || living(b, 'enemy').some((x) => x.uid !== u.uid && x.mob === u.mob)) continue;
    u.gone = true;
    ev.push({ t: 'leave', uid: u.uid }, { t: 'log', text: `${josa(u.name, '이', '가')} 짝을 찾아 떠났다`, tone: 'plain' });
  }
}

/** 한 번 때리고, 땅속에 숨고, 솟구치기를 되풀이한다. 숨거나 솟구칠 차례면 true */
function tunnel(b: Battle, u: Unit, { strike: skill }: Extract<Trait, { id: 'burrow' }>): boolean {
  const under = has(u, 'under');
  if (!under) u.mem.clock = (u.mem.clock ?? 0) + 1;
  if (!under && u.mem.clock! % 2 !== 0) return false;
  u.stance = 'normal';
  const target = under ? foeTarget(b, u, 'near')?.uid : undefined;
  u.plan = { kind: 'skill', skill: under ? skill : 'burrow', target };
  u.tell = under ? { text: '땅이 들썩인다', tone: 'warn', target } : { text: '땅속으로 숨는다', tone: 'info' };
  return true;
}

/** 가방에서 훔쳐 갈 만한 것 */
const goods = (b: Battle): ItemId[] => ITEM_IDS.filter((id) => b.bag[id] > 0);
/** 주머니나 가방을 노린다. 돈을 훔쳤으면 곧바로 달아난다 */
function prowl(b: Battle, u: Unit, { id, snatch: skill }: Extract<Trait, { id: 'thief' | 'filch' }>): void {
  if (u.mem.loot) {
    u.stance = 'normal';
    u.plan = { kind: 'flee' };
    u.tell = { text: '훔친 돈을 들고 달아난다', tone: 'warn' };
    return;
  }
  if (u.stance === 'counter') u.stance = 'normal';
  const target = foeTarget(b, u, 'any')?.uid;
  u.plan = { kind: 'skill', skill, target };
  u.tell = { text: id === 'thief' ? '주머니를 노린다' : '가방을 노린다', tone: 'info', target };
}

/** 한 번에 훔치는 돈. 레벨에 곱한다 */
const LOOT: [number, number] = [2, 4];
/** 훔친 만큼 전리품이나 가방에서 빠진다. 달아나기 전에 잡으면 돌려받는다 */
function steal(b: Battle, ev: BattleEvent[], u: Unit, to: Unit): void {
  if (b.yard || u.mem.loot || u.mem.took) return;
  if (traitOf(u)?.id === 'filch') {
    if (goods(b).length === 0) return;
    const item = pick(b.rng, goods(b));
    b.bag[item] -= 1;
    Object.assign(u.mem, { took: ITEM_IDS.indexOf(item) + 1, left: TRAITS.filch.turns - 1 });
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 가방에서 ${josa(ITEMS[item].name, '을', '를')} 훔쳤다`, tone: 'bad' });
    return;
  }
  u.mem.loot = u.level * int(b.rng, ...LOOT);
  b.coins -= u.mem.loot;
  ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${to.name}의 돈 ${jeon(u.mem.loot)}을 훔쳤다`, tone: 'bad' });
}

export function takeStance(b: Battle, u: Unit): void {
  u.stance = poised(u) ? weighted(b.rng, MOBS[u.mob!].stances) : 'normal';
  // 한 턴은 맹공, 한 턴은 수비다. 나란히 선 둘은 엇갈린다
  if (traitOf(u)?.id === 'seesaw' && poised(u)) u.stance = (b.round + u.lane) % 2 === 0 ? 'guard' : 'assault';
  // 뒤를 잡힌 적은 되받아치지도 못한다
  if (caught(b) && u.stance === 'counter') u.stance = 'normal';
}

/** 자세마다 실제로 잡는 몫. planFoe가 보통으로 되돌리는 때까지 셈한다. 제 규칙대로 움직이는 주인은 어림이다 */
export function habitsOf(id: MobId): Partial<Record<StanceId, number>> {
  const { stances, skills, twitch = 0, windup, trait } = MOBS[id];
  if (trait?.id === 'hatch' || trait?.id === 'bloom' || trait?.id === 'train') return { normal: 1 };
  const winds = (1 - twitch) * (windup?.chance ?? 0);
  // 기를 모으면 모으는 턴과 터뜨리는 턴이 모두 보통 자세다
  // 땅속에 숨는 적은 세 턴에 한 번만, 달아나는 적은 마지막 턴을, 태엽을 감는 적은 멎은 턴을, 딸꾹질하는 적은 딸꾹질하는 턴을 빼고 자세를 고른다
  const poses = trait?.id === 'burrow' ? 1 / 3 : trait?.id === 'runner' ? trait.turns / (trait.turns + 1) : trait?.id === 'mayfly' || trait?.id === 'cuckoo' ? (trait.turns - 1) / trait.turns : trait?.id === 'unwind' ? TRAITS.unwind.turns / (TRAITS.unwind.turns + 1) : trait?.id === 'hiccup' ? (TRAITS.hiccup.turns - 1) / TRAITS.hiccup.turns : 1;
  const free = ((1 - twitch - winds) / (1 + winds)) * poses;
  const plain = trait?.id === 'thief' ? 0 : Object.values(skills).reduce((n, p) => n * (1 - p), 1);
  const total = Object.values(stances).reduce((n, w) => n + w, 0);
  const out: Partial<Record<StanceId, number>> = {};
  const add = (s: StanceId, n: number): void => void (out[s] = (out[s] ?? 0) + n);
  add('normal', 1 - free);
  for (const [s, w] of Object.entries(stances) as [StanceId, number][]) {
    const held = s === 'counter' ? plain : 1;
    add(s, (free * held * w) / total);
    add('normal', (free * (1 - held) * w) / total);
  }
  return out;
}

/** 쓸모없는 때에 쓰는 기술인지. 다친 동료가 없는데 고치려 들거나, 감쌀 것이 없는데 감싸려 들지 않게 한다 */
function idle(b: Battle, u: Unit, id: MobSkillId): boolean {
  const s = MOB_SKILLS[id];
  if (s.wraps) return !unwrapped(b, u);
  if (s.rallies) return belled(b, u).length === 0;
  return s.heal !== undefined && s.reach === 'mates' && living(b, 'enemy').every((x) => x.hp > x.maxHp * 0.8);
}
/** 실로 감쌀 것. 왕이 먼저고, 곁에 아무도 없으면 저를 감싼다 */
function unwrapped(b: Battle, u: Unit): Unit | undefined {
  const bare = living(b, u.side).filter((x) => !x.mem.shell && !buried(x));
  return bare.find((x) => x.mob === b.boss) ?? bare.find((x) => x.uid !== u.uid) ?? bare[0];
}

function grow(ev: BattleEvent[], u: Unit, { steps, how }: Extract<Trait, { id: 'grow' }>, now: boolean): void {
  if (!now || u.form >= steps || has(u, 'stun') || has(u, 'frost')) return;
  u.form += 1;
  u.atk = Math.round(u.atk * (1 + TRAITS.grow.by));
  ev.push({ t: 'form', uid: u.uid, form: u.form }, { t: 'log', text: `${u.name}, ${how}`, tone: 'bad' });
}

/** 호령한 사람이 있으면 그쪽으로 쏠린다. 없으면 표적이 된 사람이다. 밤눈이 밝은 적과 줄만 보는 적은 호령에 끌리지 않는다 */
export function drawn(b: Battle, u: Unit): Unit | undefined {
  const all = reachable(b, u, 'any');
  // 한 줄만 보는 것은 등 뒤에서 부르는 소리를 듣지 못한다
  const open = traitOf(u)?.id === 'vane' ? watchedRow(u, all) : all;
  const deaf = traitOf(u)?.id === 'seer' || traitOf(u)?.id === 'queue';
  return (deaf ? undefined : open.find((x) => has(x, 'taunt'))) ?? open.find((x) => has(x, 'marked'));
}

/** 노릴 사람을 고른다. 눈길을 끄는 사람이 먼저고, 약해진 쪽을 조금 더 노린다 */
export function foeTarget(b: Battle, u: Unit, reach: 'near' | 'any', want?: string): Unit | null {
  const spot = placed(b, u);
  if (spot && reachable(b, u, 'any').includes(spot)) return spot;
  const loud = drawn(b, u);
  if (loud) return loud;
  // 달은 물기 바로 앞에서 다시 고른다. 겨눈 사람이 여전히 가장 온전하면 바꾸지 않는다
  if (traitOf(u)?.id === 'moonpick') {
    const all = soundest(rangeOf(b, u, 'any'));
    return all.find((x) => x.uid === want) ?? (all.length > 0 ? pick(b.rng, all) : null);
  }
  // 이미 겨눈 사람은 그새 크게 다쳤어도 바꾸지 않는다
  const wanted = rangeOf(b, u, reach).find((x) => x.uid === want);
  if (wanted) return wanted;
  // 딴청을 부리던 것은 그새 숨거나 쓰러진 사람 대신, 보고 있던 사람의 그다음 사람을 문다
  if (want && traitOf(u)?.id === 'sidelong') {
    const line = reachable(b, u, 'any');
    return line.find((x) => seatOf(b, x) > u.mem.eyes!) ?? line[0] ?? null;
  }
  const pool = quarry(b, u, reach);
  if (pool.length === 0) return null;
  const low = weakest(pool)!;
  if (traitOf(u)?.id === 'hunter' && ratio(low) < 1) return low;
  const table: Record<string, number> = {};
  for (const x of pool) table[x.uid] = 1 + (x.hp < x.maxHp * 0.35 ? 0.6 : 0) + ((x.cls && CLASSES[x.cls].draw) ?? 0);
  return unitOf(b, weighted(b.rng, table));
}

/** 기를 모으는 사이에 노리던 사람이 쓰러지거나 숨었으면 다시 고른다. 예고한 사람과 맞는 사람이 어긋나지 않게 한다 */
export function reaim(b: Battle, u: Unit, reach: 'near' | 'any'): string | undefined {
  if (!u.charging) throw new Error(`기를 모으고 있지 않습니다: ${u.name}`);
  u.charging.target = foeTarget(b, u, reach, u.charging.target)?.uid;
  return u.charging.target;
}

/** 노릴 사람을 찾지 못했다. 모으던 기도 함께 풀린다 */
export function lost(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (u.charging) {
    u.charging = null;
    ev.push({ t: 'interrupt', uid: u.uid });
  }
  const [id, seen] = [traitOf(u)?.id, around(b, 'ally')];
  const why = id === 'dart' && seen.every((x) => x.mem.acted === b.round) ? '모두 먼저 움직여 허탕을 쳤다' : id === 'probe' && seen.length > 0 ? '빈틈을 찾지 못해 맴돈다' : id === 'vane' && seen.length > 0 ? '보는 줄에 아무도 없어 헛돈다' : '아무도 보이지 않아 두리번거린다';
  ev.push({ t: 'log', text: `${u.name}, ${why}`, tone: 'plain' });
}

/** 가까이 다가가 때린다. 때린 사람을 돌려준다 */
export function strike(b: Battle, ev: BattleEvent[], u: Unit, rate = 1, want?: string): Unit | null {
  const to = foeTarget(b, u, 'near', want);
  if (!to) {
    lost(b, ev, u);
    return null;
  }
  ev.push({ t: 'melee', uid: u.uid, target: to.uid });
  bite(b, ev, u, to, rate);
  return to;
}
/** 다가선 사람을 이 힘으로 때린다 */
function bite(b: Battle, ev: BattleEvent[], u: Unit, to: Unit, rate: number): void {
  sink(b, ev, u, to, hurt(b, ev, u, to, u.atk * rate, { kind: 'hit' }));
  countered(b, ev, u, to);
}
/** 물고 난 뒤에 벌어지는 일. 문 만큼 배에 모으거나, 들러붙거나, 물고 늘어지거나, 자세를 무너뜨리거나, 기술을 지우거나, 돈을 삼킨다. 수비로 받아 내면 떨어진다 */
function sink(b: Battle, ev: BattleEvent[], u: Unit, to: Unit, dealt: number): void {
  const trait = traitOf(u)?.id;
  if (u.hp <= 0 || to.side === u.side) return;
  if (trait === 'gale' && dealt > 0 && to.hp > 0 && to.stance !== 'normal') {
    to.stance = 'normal';
    ev.push({ t: 'quirk', uid: to.uid, trait });
  }
  const stuck = dealt > 0 && to.hp > 0 && to.stance !== 'guard';
  if (trait === 'rub' && stuck && u.plan?.kind === 'skill') rubOut(ev, u, to);
  if (trait === 'piggy' && dealt > 0) gulp(b, ev, u);
  if (trait === 'siphon' && dealt > 0) {
    u.mem.sac = (u.mem.sac ?? 0) + dealt * TRAITS.siphon.by;
    if (u.form === 0) {
      u.form = 1;
      ev.push({ t: 'form', uid: u.uid, form: 1 });
    }
  }
  if (trait === 'stick') {
    const seat = seatOf(b, to);
    if (stuck) Object.assign(u.mem, { deep: u.mem.latch === seat ? u.mem.deep! + 1 : 1, latch: seat });
    else if (u.mem.latch) {
      // 호령에 끌려 다른 사람을 물었을 수도 있다
      ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${seated(b, u.mem.latch)!.name}에게서 떨어졌다`, tone: 'good' });
      delete u.mem.latch;
    }
  }
  // 한 번에 한 사람만 문다
  if (trait === 'grip' && stuck && !has(to, 'bitten') && !living(b, 'ally').some((x) => biterOf(b, x)?.uid === u.uid)) {
    to.mem.biter = Number(u.uid.slice(1));
    setStatus(ev, to, 'bitten', TRAITS.grip.turns);
  }
}

/** 기본 공격 한 번에 이어 때리는 힘. 맨 앞이 첫 대다. 줄에 매인 것은 한 대를 더 친다 */
export function volley(u: Unit): [number, ...number[]] {
  const own = flails(u);
  return u.mem.pulled ? [...own, own[0]] : own;
}
/** 제 버릇대로 이어 때리는 힘. 여러 발로 차는 몹, 맞은 것을 흉내 내는 몹, 앞을 따라 무는 몹, 두 번 움직이는 깨진 몹이 있다 */
function flails(u: Unit): [number, ...number[]] {
  const { by, hits } = TRAITS.flurry;
  if (traitOf(u)?.id === 'flurry') return [by, ...Array.from({ length: hits - 1 }, () => by)];
  if (u.mem.mimic) return [Math.min(TRAITS.parrot.most, 1 + (u.mem.mimic * TRAITS.parrot.by) / u.atk)];
  if (u.mem.place) return [1 + TRAITS.train.by * u.mem.place];
  if (u.mem.arms) return [TRAITS.arms.by, ...Array.from({ length: u.mem.arms - 1 }, () => TRAITS.arms.by)];
  if (traitOf(u)?.id === 'dice') return [TRAITS.dice.by * (u.mem.eye ?? 1)];
  if (traitOf(u)?.id === 'aloof') return [TRAITS.aloof.by, ...Array.from({ length: TRAITS.aloof.hits - 1 }, () => TRAITS.aloof.by)];
  if (u.mem.alike) return [1, 1];
  return u.mem.twice ? [1, 0.8] : [1];
}

/** 뒤이어 더 때린다. 때릴 사람이 없으면 그친다. want는 줄에 매여 이어서 치는 같은 사람이고, 그 사람이 쓰러지거나 숨으면 그친다 */
export function again(b: Battle, ev: BattleEvent[], u: Unit, rates: readonly number[], want?: string): void {
  for (const rate of rates) {
    if (u.hp <= 0 || quarry(b, u, 'near').length === 0 || (want && !reachable(b, u, 'any').some((x) => x.uid === want))) return;
    strike(b, ev, u, rate, want);
  }
}

/** 곁에 있어야 하는 몹이 사라져 쓰지 못하게 된 기술을 거둔다 */
export function foil(u: Unit, gone: MobId): void {
  if (u.plan?.kind !== 'skill' || MOB_SKILLS[u.plan.skill].needs !== gone) return;
  u.plan = { kind: 'attack' };
  u.tell = null;
}

/** 기를 모으기 시작한다. 장대를 짚는 것은 뛰어올라 가까운 공격을 피한다 */
export function windUp(ev: BattleEvent[], u: Unit, skill: MobSkillId, text: string, target?: string): void {
  u.charging = { skill, target };
  ev.push({ t: 'charge', uid: u.uid, skill, target }, { t: 'log', text, tone: 'bad' });
  if (traitOf(u)?.id !== 'vault') return;
  u.form = 1;
  ev.push({ t: 'form', uid: u.uid, form: 1 });
  setStatus(ev, u, 'aloft', Infinity);
}

/** 모은 기를 터뜨린다. 끊기지 않으려고 부리던 오기도 여기서 풀린다 */
export function unleash(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (!u.charging) return;
  u.charging = null;
  clearStatus(b, ev, u, 'grit');
}
/** 장대를 짚고 떠 있는지 */
const vaulting = (u: Unit): boolean => traitOf(u)?.id === 'vault' && has(u, 'aloft');
/** 뛰어올랐던 것이 내려온다. hit는 내려찍으며 내려선 것이다 */
function touchDown(b: Battle, ev: BattleEvent[], u: Unit, hit?: true): void {
  if (!vaulting(u)) return;
  clearStatus(b, ev, u, 'aloft');
  u.form = 0;
  ev.push({ t: 'form', uid: u.uid, form: 0, hit });
}

export function foeAct(b: Battle, ev: BattleEvent[], u: Unit): void {
  const plan = u.plan ?? { kind: 'attack' as const };
  if (plan.kind === 'idle' || (plan.kind === 'attack' && u.stance === 'counter')) return;
  const trait = traitOf(u);
  if (trait?.id === 'bloom' && has(u, 'frost')) {
    // 피려던 턴에 얼면 녹을 때까지 멎는다
    u.mem.left = 1;
    return;
  }
  ev.push({ t: 'act', uid: u.uid });
  clearStatus(b, ev, u, 'under');
  expose(ev, u);
  switch (plan.kind) {
    case 'flee':
      u.gone = true;
      ev.push({ t: 'leave', uid: u.uid }, { t: 'log', text: `${u.name}, 꽁무니를 뺐다`, tone: 'plain' });
      return;
    case 'charge':
      windUp(ev, u, plan.skill, `${u.name}, ${trait?.id === 'vault' ? '장대를 짚고 뛰어올랐다' : '크게 움츠린다'}. 다음 턴이 위험하다!`, plan.target);
      return;
    case 'attack': {
      if (trait?.id === 'train') u.mem.bit = b.round;
      if (hangs(u)) alight(b, ev, u);
      if (trait?.id === 'ape' && !aped(b)) {
        ev.push({ t: 'log', text: `${u.name}, ${b.prior ? '가만히 따라 한다' : '따라 할 사람이 없어 두리번거린다'}`, tone: 'plain' });
        return;
      }
      const [first, ...rest] = volley(u);
      const to = strike(b, ev, u, first, plan.target);
      again(b, ev, u, rest, u.mem.pulled ? to?.uid : undefined);
      return;
    }
    case 'skill':
      if (trait && 'skill' in trait && plan.skill === trait.skill && indulge(b, ev, u, trait)) return;
      foeSkill(b, ev, u, plan.skill, plan.target);
      if ((trait?.id === 'bloom' || trait?.id === 'mayfly') && plan.skill === trait.skill && u.hp > 0) wither(ev, u);
      if (trait?.id === 'cuckoo' && plan.skill === trait.skill) forsake(b, ev, u, trait.egg);
      if (trait?.id === 'boomerang' && plan.skill === trait.skill && u.hp > 0) u.mem.flown = b.round;
  }
}

/** 따라쟁이가 지금 움직이면 칠지. 바로 앞에 나선 우리 한 사람이 쳤어야 한다 */
export const aped = (b: Battle): boolean => b.prior !== null && assails(b.prior.cmd);

/** 할 일을 다 하고 진다. 쓰러뜨린 것이 아니라 얻을 것이 없다 */
export function wither(ev: BattleEvent[], u: Unit): void {
  u.gone = true;
  ev.push({ t: 'leave', uid: u.uid, fades: true });
}

/** 이 적이 by의 불을 보고 달려들 때 쓰는 기술과 맞을 사람, 그 사람이 다칠 만큼. 달려들지 않으면 null이다. 호령한 사람이 있으면 그쪽으로 쏠린다 */
export function dive(b: Battle, u: Unit, by: Unit): { skill: MobSkillId; to: Unit; n: number } | null {
  const trait = traitOf(u);
  if (trait?.id !== 'lured' || !canAct(u) || has(u, 'charm') || reachable(b, u, 'any').length === 0) return null;
  const to = drawn(b, u) ?? by;
  return { skill: trait.skill, to, n: has(to, 'vajra') ? 0 : plainDamage(b, u, to, u.atk * MOB_SKILLS[trait.skill].power, { kind: 'skill' }) };
}

/** 불을 본 불나방들이 곧바로 온몸을 던지고 진다 */
export function flutter(b: Battle, ev: BattleEvent[], by: Unit): void {
  for (const u of living(b, 'enemy')) {
    const d = dive(b, u, by);
    if (!d) continue;
    ev.push({ t: 'act', uid: u.uid });
    foeSkill(b, ev, u, d.skill, by.uid);
    if (u.hp > 0) fall(b, ev, u);
  }
}

/** 이 적이 종을 치면 한 번 더 때릴 것들 */
export const belled = (b: Battle, u: Unit): Unit[] =>
  living(b, u.side).filter((x) => x.uid !== u.uid && canAct(x) && !has(x, 'charm') && quarry(b, x, 'near').length > 0);

/** 종소리에 곁의 적이 모두 한 번 더 때린다 */
function rally(b: Battle, ev: BattleEvent[], u: Unit, rate: number): void {
  const band = belled(b, u);
  if (band.length === 0) return;
  ev.push({ t: 'log', text: '종소리에 적이 모두 한 번 더 움직인다!', tone: 'bad' });
  for (const x of band) {
    // 앞의 것이 되받아 맞아 함께 쓰러졌을 수 있다
    if (!canAct(x) || quarry(b, x, 'near').length === 0) continue;
    if (hangs(x)) alight(b, ev, x);
    strike(b, ev, x, rate);
  }
}

/** 여럿을 덮치는 기술이 닿는 사람들. 숨은 사람도 맞는다 */
const exposed = (b: Battle): Unit[] => living(b, 'ally').filter((x) => !held(x));

/** 아무 데나 떨어지는 벼락을 맞을지 모르는 쪽. 저까지 들어가고, 젖은 것이 있으면 그 가운데 하나다 */
export function boltAim(b: Battle): Unit[] {
  const all = b.units.filter((x) => x.hp > 0 && !x.gone && !held(x) && !buried(x));
  const wet = all.filter((x) => has(x, 'wet'));
  return wet.length > 0 ? wet : all;
}

/** 기술의 대상. 노릴 사람이 없으면 빈 목록 */
export function skillAim(b: Battle, u: Unit, id: MobSkillId, want?: string): Unit[] {
  const s = MOB_SKILLS[id];
  if (traitOf(u)?.id === 'stray' && s.elem === 'bolt') return [pick(b.rng, boltAim(b))];
  switch (s.reach) {
    case 'self':
      return [(s.wraps && unwrapped(b, u)) || u];
    case 'mates':
      return living(b, u.side);
    case 'all':
      return exposed(b);
    case 'front': {
      // 공을 굴리는 것은 앞줄과 뒷줄을 번갈아 덮친다
      const line = exposed(b).filter((x) => x.row === (u.mem.side ?? 0));
      return line.length > 0 || traitOf(u)?.id === 'vane' ? line : exposed(b);
    }
    default: {
      const to = foeTarget(b, u, s.reach, want);
      return to ? [to] : [];
    }
  }
}

/** 기술의 힘. 맞은 것을 담아 두었다가 게워 내는 왕은 담은 만큼, 떡을 찾는 왕은 받아먹은 만큼 세다 */
export function powerOf(u: Unit, id: MobSkillId): number {
  const { rule } = MOBS[u.mob!];
  const { power } = MOB_SKILLS[id];
  if (rule?.kind === 'hoard' && rule.belch === id) return power * u.mem.surge!;
  return rule?.kind === 'toll' && rule.pounce === id ? power + rule.swells * u.mem.gauge! : power;
}

/** 먹물 벼루를 단 사람은 전투마다 한 번, 처음 오는 적의 기술을 지운다. 지웠으면 true. 무적인 동안에는 아껴 둔다 */
export function blotted(ev: BattleEvent[], u: Unit, to: Unit, id: MobSkillId): boolean {
  if (to.side === u.side || !charmOf(to)?.blots || has(to, 'vajra') || !spend(to, 'blots')) return false;
  ev.push({ t: 'block', uid: to.uid }, { t: 'log', text: `${to.name}, 먹물로 ${josa(MOB_SKILLS[id].name, '을', '를')} 지웠다`, tone: 'good' });
  return true;
}

export function foeSkill(b: Battle, ev: BattleEvent[], u: Unit, id: MobSkillId, want?: string): void {
  const s = MOB_SKILLS[id];
  const targets = skillAim(b, u, id, want);
  if (targets.length === 0) return lost(b, ev, u);
  unleash(b, ev, u);
  ev.push({ t: 'mobskill', uid: u.uid, skill: id, targets: targets.map((x) => x.uid) });
  if (s.buries) {
    setStatus(ev, u, 'under', 1);
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 땅속으로 숨었다. 곧 솟구친다!`, tone: 'bad' });
  }
  if (s.rallies) rally(b, ev, u, s.rallies);
  // 쓰러지면서 하던 일을 마저 하는 적은 처음부터 체력이 없다
  const stood = u.hp > 0;
  for (const to of targets) {
    // 때리다가 벼락을 맞거나 되돌려 받아 쓰러지면 남은 사람은 맞지 않는다
    if (stood && u.hp <= 0) break;
    if (blotted(ev, u, to, id)) continue;
    if (s.heal) mend(ev, to, to.maxHp * s.heal);
    if (s.wraps && !to.mem.shell) enwrap(ev, to, 'silk', s.wraps);
    if (s.power === 0) {
      if (s.gives) afflict(b, ev, u, to, id);
      continue;
    }
    const dealt = hurt(b, ev, u, to, u.atk * powerOf(u, id), { kind: 'skill', near: s.reach === 'near', elem: s.elem });
    sink(b, ev, u, to, dealt);
    if (dealt === 0) continue;
    if (s.drain) mend(ev, u, dealt * s.drain, { from: to.uid });
    // 되돌려 받은 피해로 먼저 쓰러졌으면 훔치지 못한다
    if (s.steals && u.hp > 0) steal(b, ev, u, to);
    if (s.sips) sip(ev, u, to, s.sips);
    if (to.hp > 0) {
      if (s.gives) afflict(b, ev, u, to, id);
      if (s.pulls) dragOut(b, ev, to, s.pulls);
      const [lock] = s.snips ? locks(to) : [];
      if (lock) clearStatus(b, ev, to, lock);
    }
    if (s.reach === 'near') countered(b, ev, u, to);
  }
  if (u.hp > 0) touchDown(b, ev, u, true);
  if (s.drops && u.hp > 0 && (u.mem.dropped ?? 0) < s.drops.most) {
    u.mem.dropped = (u.mem.dropped ?? 0) + 1;
    summon(b, ev, [s.drops.mob], true);
  }
}

/** 맞은 사람의 마력을 떠 간다 */
function sip(ev: BattleEvent[], u: Unit, to: Unit, share: number): void {
  const taken = Math.min(to.mp, Math.round(to.maxMp * share));
  if (taken <= 0) return;
  to.mp -= taken;
  ev.push({ t: 'mp', uid: to.uid, mp: to.mp, gain: 0 }, { t: 'log', text: `${josa(u.name, '이', '가')} ${to.name}의 마력을 떠먹었다`, tone: 'bad' });
}

/** 맞은 사람에게 상태를 건다 */
function afflict(b: Battle, ev: BattleEvent[], u: Unit, to: Unit, id: MobSkillId): void {
  const g = MOB_SKILLS[id].gives!;
  const friendly = to.side === u.side;
  // 수비 자세는 나쁜 것도 절반은 막는다
  const p = friendly ? g.chance : g.chance * (to.stance === 'guard' && g.chance < 1 ? 0.5 : 1);
  if (proof(to, g.status) || !chance(b.rng, p)) {
    if (MOB_SKILLS[id].power === 0 && !friendly) ev.push({ t: 'miss', uid: to.uid });
    return;
  }
  if (!afflicted(ev, u, to, g.status, g.turns)) return;
  if (!friendly && has(to, g.status)) mirror(b, ev, u, to, g);
}

/** 적이 상태 하나를 건다. 버티는 사람을 또 묶지는 못해 false를 돌려준다 */
function afflicted(ev: BattleEvent[], u: Unit, to: Unit, status: StatusId, turns: number): boolean {
  if (status === 'burn') sting(ev, to, 'burn', turns, u.atk * SCORCH);
  else if (status === 'poison') sting(ev, to, 'poison', turns, to.maxHp * 0.06);
  // 묶인 사람을 또 묶어 아무것도 못 하게 하지 않는다
  else if (status === 'stun') {
    if (has(to, 'steady')) return false;
    setStatus(ev, to, 'stun', turns);
    to.status.steady = turns + 3;
  } else setStatus(ev, to, status, turns);
  return true;
}

/** 우리 쪽에서 적에게 나쁜 상태를 건다. 화상과 독은 거는 쪽의 힘만큼 아프다 */
export function inflict(ev: BattleEvent[], from: Unit, to: Unit, status: StatusId, turns: number): void {
  if (status === 'stun') stun(ev, to, turns);
  else if (status === 'burn' || status === 'poison') sting(ev, to, status, turns, from.atk * SCORCH);
  else setStatus(ev, to, status, turns);
}

/** 떼어 낸 부적을 단 사람에게 나쁜 상태를 걸면 저도 함께 걸린다. 왕은 홀리지 않는다 */
function mirror(b: Battle, ev: BattleEvent[], u: Unit, to: Unit, { status, turns }: { status: StatusId; turns: number }): void {
  if (!charmOf(to)?.mirrors || !SHARED.includes(status) || u.hp <= 0) return;
  const x = bearer(b, u);
  if (status === 'charm' && isBoss(x.mob)) return;
  ev.push({ t: 'log', text: `${to.name}의 부적이 ${x.name}에게도 붙었다`, tone: 'good' });
  inflict(ev, u, x, status, turns);
}
