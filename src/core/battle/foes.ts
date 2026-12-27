import { CLASSES } from '../../data/classes';
import { charmOf } from '../../data/gear';
import { ITEMS, ITEM_IDS } from '../../data/items';
import { MOBS, isBoss } from '../../data/mobs';
import { MOB_SKILLS } from '../../data/skills';
import { TRAITS, type Trait } from '../../data/traits';
import { jeon, josa } from '../korean';
import { chance, int, pick, weighted } from '../rng';
import type { Battle, BattleEvent, ItemId, MobId, MobSkillId, StanceId, StatusId, Tell, TraitId, Unit } from '../types';
import { SCORCH, alight, expose, fall, hurt, lose, mend, plainDamage, winded } from './damage';
import { countered, stun } from './heroes';
import { bearer, become, buried, canAct, caught, clearStatus, dozes, dragOut, flit, hangs, has, held, living, placed, poised, proof, quarry, ratio, reachable, remains, setStatus, sings, sting, summon, traitOf, unitOf, weakest } from './state';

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
};
/** 그냥 때리려 할 때 머리 위에 띄우는 말. 날쌘 적은 숨이 찼는지를, 달아나거나 질 적은 남은 턴을, 매달린 적은 어디에 있는지를 알린다 */
function omenOf(b: Battle, u: Unit): Tell | undefined {
  const trait = traitOf(u);
  if (trait?.id === 'nimble') return winded(b, u) ? { text: '숨이 차다', tone: 'info' } : { text: '몸이 가볍다', tone: 'info' };
  if (trait?.id === 'runner' || u.mem.took) return { text: `${(u.mem.left ?? 0) + 1}턴 뒤 달아난다`, tone: 'warn' };
  if (trait?.id === 'mayfly') return { text: `${u.mem.left ?? 0}턴 뒤 진다`, tone: 'info' };
  if (trait?.id === 'cling') return { text: hangs(u) ? '매달려 있다' : '곧 다시 오른다', tone: 'info' };
  if (trait?.id === 'queue') return { text: trait.last ? '맨 뒤를 문다' : '맨 앞을 문다', tone: 'warn' };
  return trait && OMENS[trait.id];
}

/** 명령을 고르기 전에 자세와 행동을 정한다. 플레이어는 이 예고를 보고 고른다 */
export function planFoe(b: Battle, ev: BattleEvent[], u: Unit): void {
  const m = MOBS[u.mob!];
  const { trait } = m;
  if (trait?.id === 'hatch') {
    stir(u);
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
  if (trait?.id === 'lazy' && dozes(u)) {
    Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text: trait.hint, tone: 'info' } });
    return;
  }
  // 덤불인 척 숨어 있다가 튀어나온다. 누구를 노리는지는 알 수 없다
  if (trait?.id === 'lurk' && u.mem.lurk) {
    Object.assign(u, { stance: 'normal', plan: { kind: 'skill', skill: trait.pounce }, tell: { text: trait.hint, tone: 'warn' } });
    return;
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
  if (trait?.id === 'mayfly' && wane(u, trait)) return;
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
    const target = MOB_SKILLS[skill].reach === 'self' ? undefined : reaim(b, u, 'near');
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
    const to = MOB_SKILLS[skill].reach === 'self' ? null : foeTarget(b, u, 'near');
    u.plan = { kind: 'charge', skill, target: to?.uid };
    u.stance = 'normal';
    u.tell = { text: hint, tone: 'info', target: to?.uid };
    return;
  }
  // 다친 사람을 쫓는 적은 누구를 물지 미리 알린다
  const target = trait?.id === 'hunter' ? foeTarget(b, u, 'near')?.uid : undefined;
  const omen = omenOf(b, u);
  u.plan = { kind: 'attack', target };
  if (omen) u.tell = { ...omen, target };
  for (const [skill, p] of Object.entries(m.skills) as [MobSkillId, number][]) {
    if (!chance(b.rng, p) || idle(b, u, skill)) continue;
    // 뒷줄까지 닿는 기술이면 뒷줄에서도 다친 사람을 찾는다
    const prey = target && MOB_SKILLS[skill].reach === 'any' ? foeTarget(b, u, 'any')?.uid : target;
    u.plan = { kind: 'skill', skill, target: prey };
    u.tell = omen && (prey || trait?.id === 'queue') ? { ...omen, target: prey } : null;
    if (u.stance === 'counter') u.stance = 'normal';
    break;
  }
}

/** 몹이 따라 하는 우리의 좋은 상태 */
export const ENVIED: StatusId[] = ['might', 'ward', 'vajra', 'dodge'];
/** 우리에게는 걸려 있고 이 적에게는 없는 좋은 상태 */
const envied = (b: Battle, u: Unit): StatusId[] => ENVIED.filter((s) => !has(u, s) && living(b, 'ally').some((x) => has(x, s)));
/** 다시 일으킬 수 있는 것. 한 번 불려 온 것은 다시 일어나지 못한다 */
const risers = (b: Battle): Unit[] => remains(b).filter((x) => !x.mem.hollow);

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
    default:
      return null;
  }
}
/** 쓰러진 것을 먹거나 일으키고, 우리를 따라 한다. 그새 할 것이 없어졌으면 그냥 때린다. 여느 기술이면 false */
function indulge(b: Battle, ev: BattleEvent[], u: Unit, trait: Trait): boolean {
  if (trait.id !== 'feed' && trait.id !== 'raiser' && trait.id !== 'envy') return false;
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

/** 하루살이는 날마다 하루씩 늙는다. 마지막 날이면 가진 것을 모두 터뜨린다 */
function wane(u: Unit, { skill }: Extract<Trait, { id: 'mayfly' }>): boolean {
  u.mem.left = (u.mem.left ?? 1) - 1;
  if (u.mem.left > 0) return false;
  Object.assign(u, { stance: 'normal', plan: { kind: 'skill', skill }, tell: { text: '마지막 잔치다', tone: 'warn' } });
  return true;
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
/** 누군가 움직인 뒤에 적들의 자리와 줄이 바뀐다 */
export function regroup(b: Battle, ev: BattleEvent[]): void {
  flit(b, ev);
  tumble(b, ev);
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
  return true;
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

/** 느긋한 것만 남으면 먹던 것을 두고, 복덩이만 남으면 돈을 두고 떠난다 */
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
  if (!foes.every(dozes)) return;
  for (const u of foes) {
    const trait = traitOf(u) as Extract<Trait, { id: 'lazy' }>;
    b.bag[trait.leaves.item] += 1;
    u.gone = true;
    ev.push({ t: 'leave', uid: u.uid }, { t: 'log', text: `${josa(u.name, '이', '가')} ${trait.leaves.how}`, tone: 'gold' });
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
  // 땅속에 숨는 적은 세 턴에 한 번만, 달아나는 적은 마지막 턴을 빼고 자세를 고른다
  const poses = trait?.id === 'burrow' ? 1 / 3 : trait?.id === 'runner' ? trait.turns / (trait.turns + 1) : trait?.id === 'mayfly' ? (trait.turns - 1) / trait.turns : 1;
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
  const open = reachable(b, u, 'any');
  const deaf = traitOf(u)?.id === 'seer' || traitOf(u)?.id === 'queue';
  return (deaf ? undefined : open.find((x) => has(x, 'taunt'))) ?? open.find((x) => has(x, 'marked'));
}

/** 노릴 사람을 고른다. 눈길을 끄는 사람이 먼저고, 약해진 쪽을 조금 더 노린다 */
export function foeTarget(b: Battle, u: Unit, reach: 'near' | 'any', want?: string): Unit | null {
  const spot = placed(b, u);
  if (spot && reachable(b, u, 'any').includes(spot)) return spot;
  const loud = drawn(b, u);
  if (loud) return loud;
  const pool = quarry(b, u, reach);
  const wanted = pool.find((x) => x.uid === want);
  if (wanted) return wanted;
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
export function lost(ev: BattleEvent[], u: Unit): void {
  if (u.charging) {
    u.charging = null;
    ev.push({ t: 'interrupt', uid: u.uid });
  }
  ev.push({ t: 'log', text: `${u.name}, 아무도 보이지 않아 두리번거린다`, tone: 'plain' });
}

/** 가까이 다가가 때린다 */
export function strike(b: Battle, ev: BattleEvent[], u: Unit, rate = 1, want?: string): void {
  const to = foeTarget(b, u, 'near', want);
  if (!to) return lost(ev, u);
  ev.push({ t: 'melee', uid: u.uid, target: to.uid });
  hurt(b, ev, u, to, u.atk * rate, { kind: 'hit' });
  countered(b, ev, u, to);
}

/** 기본 공격 한 번에 이어 때리는 힘. 맨 앞이 첫 대다. 여러 발로 차는 몹, 맞은 것을 흉내 내는 몹, 앞을 따라 무는 몹, 두 번 움직이는 깨진 몹이 있다 */
export function volley(u: Unit): [number, ...number[]] {
  const { by, hits } = TRAITS.flurry;
  if (traitOf(u)?.id === 'flurry') return [by, ...Array.from({ length: hits - 1 }, () => by)];
  if (u.mem.mimic) return [Math.min(TRAITS.parrot.most, 1 + (u.mem.mimic * TRAITS.parrot.by) / u.atk)];
  if (u.mem.place) return [1 + TRAITS.train.by * u.mem.place];
  return u.mem.twice ? [1, 0.8] : [1];
}

/** 뒤이어 더 때린다. 때릴 사람이 없으면 그친다 */
export function again(b: Battle, ev: BattleEvent[], u: Unit, rates: readonly number[]): void {
  for (const rate of rates) if (u.hp > 0 && living(b, 'ally').length > 0 && quarry(b, u, 'near').length > 0) strike(b, ev, u, rate);
}

/** 곁에 있어야 하는 몹이 사라져 쓰지 못하게 된 기술을 거둔다 */
export function foil(u: Unit, gone: MobId): void {
  if (u.plan?.kind !== 'skill' || MOB_SKILLS[u.plan.skill].needs !== gone) return;
  u.plan = { kind: 'attack' };
  u.tell = null;
}

/** 기를 모으기 시작한다 */
export function windUp(ev: BattleEvent[], u: Unit, skill: MobSkillId, text: string, target?: string): void {
  u.charging = { skill, target };
  ev.push({ t: 'charge', uid: u.uid, skill, target }, { t: 'log', text, tone: 'bad' });
}

/** 모은 기를 터뜨린다. 끊기지 않으려고 부리던 오기도 여기서 풀린다 */
export function unleash(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (!u.charging) return;
  u.charging = null;
  clearStatus(b, ev, u, 'grit');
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
      windUp(ev, u, plan.skill, `${u.name}, 크게 움츠린다. 다음 턴이 위험하다!`, plan.target);
      return;
    case 'attack': {
      if (trait?.id === 'train') u.mem.bit = b.round;
      if (hangs(u)) alight(b, ev, u);
      const [first, ...rest] = volley(u);
      strike(b, ev, u, first, plan.target);
      again(b, ev, u, rest);
      return;
    }
    case 'skill':
      if (trait && 'skill' in trait && plan.skill === trait.skill && indulge(b, ev, u, trait)) return;
      foeSkill(b, ev, u, plan.skill, plan.target);
      if ((trait?.id === 'bloom' || trait?.id === 'mayfly') && plan.skill === trait.skill && u.hp > 0) wither(ev, u);
  }
}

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

/** 기술의 대상. 노릴 사람이 없으면 빈 목록 */
export function skillAim(b: Battle, u: Unit, id: MobSkillId, want?: string): Unit[] {
  const s = MOB_SKILLS[id];
  switch (s.reach) {
    case 'self':
      return [(s.wraps && unwrapped(b, u)) || u];
    case 'mates':
      return living(b, u.side);
    case 'all':
      return exposed(b);
    case 'front': {
      const front = exposed(b).filter((x) => x.row === 0);
      return front.length > 0 ? front : exposed(b);
    }
    default: {
      const to = foeTarget(b, u, s.reach, want);
      return to ? [to] : [];
    }
  }
}

/** 기술의 힘. 맞은 것을 담아 두었다가 게워 내는 왕은 담은 만큼 세게 게워 낸다 */
export function powerOf(u: Unit, id: MobSkillId): number {
  const { rule } = MOBS[u.mob!];
  return MOB_SKILLS[id].power * (rule?.kind === 'hoard' && rule.belch === id ? u.mem.surge! : 1);
}

export function foeSkill(b: Battle, ev: BattleEvent[], u: Unit, id: MobSkillId, want?: string): void {
  const s = MOB_SKILLS[id];
  const targets = skillAim(b, u, id, want);
  if (targets.length === 0) return lost(ev, u);
  unleash(b, ev, u);
  ev.push({ t: 'mobskill', uid: u.uid, skill: id, targets: targets.map((x) => x.uid) });
  if (s.buries) {
    setStatus(ev, u, 'under', 1);
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 땅속으로 숨었다. 곧 솟구친다!`, tone: 'bad' });
  }
  if (s.rallies) rally(b, ev, u, s.rallies);
  for (const to of targets) {
    if (s.heal) mend(ev, to, to.maxHp * s.heal);
    if (s.wraps && !to.mem.shell) {
      Object.assign(to.mem, { shell: s.wraps, silk: 1 });
      ev.push({ t: 'shell', uid: to.uid, left: s.wraps, silk: true });
    }
    if (s.power === 0) {
      if (s.gives) afflict(b, ev, u, to, id);
      continue;
    }
    const dealt = hurt(b, ev, u, to, u.atk * powerOf(u, id), { kind: 'skill', near: s.reach === 'near' });
    if (dealt === 0) continue;
    if (s.drain) mend(ev, u, dealt * s.drain, { from: to.uid });
    // 되돌려 받은 피해로 먼저 쓰러졌으면 훔치지 못한다
    if (s.steals && u.hp > 0) steal(b, ev, u, to);
    if (s.sips) sip(ev, u, to, s.sips);
    if (to.hp > 0) {
      if (s.gives) afflict(b, ev, u, to, id);
      if (s.pulls) dragOut(b, ev, to, s.pulls);
    }
    if (s.reach === 'near') countered(b, ev, u, to);
  }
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
  if (g.status === 'burn') sting(ev, to, 'burn', g.turns, u.atk * SCORCH);
  else if (g.status === 'poison') sting(ev, to, 'poison', g.turns, to.maxHp * 0.06);
  // 묶인 사람을 또 묶어 아무것도 못 하게 하지 않는다
  else if (g.status === 'stun') {
    if (has(to, 'steady')) return;
    setStatus(ev, to, 'stun', g.turns);
    to.status.steady = g.turns + 3;
  } else setStatus(ev, to, g.status, g.turns);
  if (!friendly && has(to, g.status)) mirror(b, ev, u, to, g);
}

/** 되돌려 줄 수 있는 나쁜 상태. 빈손, 부고, 빈대, 봉인은 사람에게만 뜻이 있어 뺀다 */
const MIRRORED: StatusId[] = ['curse', 'stun', 'poison', 'charm', 'burn', 'frost', 'fear', 'cracked', 'sooty'];
/** 떼어 낸 부적을 단 사람에게 나쁜 상태를 걸면 저도 함께 걸린다. 왕은 홀리지 않는다 */
function mirror(b: Battle, ev: BattleEvent[], u: Unit, to: Unit, { status, turns }: { status: StatusId; turns: number }): void {
  if (!charmOf(to)?.mirrors || !MIRRORED.includes(status) || u.hp <= 0) return;
  const x = bearer(b, u);
  if (status === 'charm' && isBoss(x.mob)) return;
  ev.push({ t: 'log', text: `${to.name}의 부적이 ${x.name}에게도 붙었다`, tone: 'good' });
  if (status === 'stun') stun(ev, x, turns);
  else if (status === 'burn' || status === 'poison') sting(ev, x, status, turns, u.atk * SCORCH);
  else setStatus(ev, x, status, turns);
}
