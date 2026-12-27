import { HURT_LINES } from '../../data/lines';
import { CHARMS, charmOf, type CharmDef } from '../../data/gear';
import { ITEMS, ITEM_IDS } from '../../data/items';
import type { RuleDef } from '../../data/kings';
import { MOBS, isBoss, planted } from '../../data/mobs';
import { ARTS, SLOTS, type ArtDef } from '../../data/classes';
import { SKILLS, STANCES, STANCE_IDS } from '../../data/skills';
import { STATUSES, statusOf } from '../../data/status';
import { TRAITS } from '../../data/traits';
import { WISH } from '../../data/wishes';
import { jeon, josa } from '../korean';
import { derive, knownSkills } from '../party';
import { chance, int, next, pick } from '../rng';
import type { Battle, BattleEvent, Edge, Elem, StanceId, StatusId, Unit } from '../types';
import { around, bearer, biterOf, buried, canAct, cleanse, clearStatus, dozes, foretold, freeLane, hangs, has, held, joins, living, mobUnit, ratio, seatOf, setStatus, sings, skillNo, spend, sting, traitOf, weakest } from './state';

// 피해와 회복, 쓰러짐과 성장

export const EXP_PER_LEVEL = 100;
/** 기세가 차는 양. 주인과 싸울 때는 더 빨리 끓어오른다 */
const ROUSE = { hit: 1.6, hurt: 1.8, brace: 1.6, kill: 4, boss: 1.8 };

export interface Hit {
  kind: 'hit' | 'skill';
  /** 방어도를 적용하지 않는다 */
  raw?: boolean;
  sure?: boolean;
  /** 반드시 치명타 */
  crit?: boolean;
  /** 상대의 자세를 적용하지 않는다 */
  pure?: boolean;
  /** 기술의 성질. 몹마다 잘 듣는 것과 안 듣는 것이 다르다 */
  elem?: Elem;
  /** 남은 체력을 모두 빼앗는다 */
  drain?: boolean;
  /** 다가가서 쓴 기술. 기본 공격은 언제나 다가가서 친다 */
  near?: boolean;
  /** 여럿을 함께 덮치는 타격. 날쌘 적도 피하지 못한다 */
  wide?: boolean;
  /** 합격기에 함께 나선 짝이 달빛을 받고 있다 */
  lit?: boolean;
  /** 고치면서 덤으로 들어가거나 지난 턴에 부른 것. 이번 턴에 치는 수가 아니라, 읽히지도 않고 끼어든 것도 아니다 */
  bonus?: boolean;
  /** 둘이 함께 쓰는 합격기 */
  duo?: boolean;
  /** 연타처럼 기본 공격을 잇는 기술로 친 것 */
  follows?: boolean;
}

export const wishedAtk = (b: Battle, atk: number): number => (b.wish === 'atk' ? Math.round(atk * (1 + WISH.by)) : atk);

/** 이 성질의 기술이 듣는 정도. 1보다 크면 약점이다 */
export function baneOf(u: Unit, elem: Elem | undefined): number {
  if (soaks(u, elem)) return 0;
  const bane = u.mob && MOBS[u.mob].bane;
  return (elem && bane && bane[Math.min(u.form, bane.length - 1)]?.[elem]) ?? 1;
}

/** 번개를 먹어 치워 다치지 않는 적인지 */
export const soaks = (u: Unit, elem: Elem | undefined): boolean => elem === 'bolt' && traitOf(u)?.id === 'battery';

/** 일행이 함께 쌓는 기세. 곁에서 시끄럽게 굴면 차지 않는다 */
export function rouse(b: Battle, amount: number): void {
  if (living(b, 'enemy').some((u) => traitOf(u)?.id === 'din' && sings(u))) return;
  const pearl = living(b, 'ally').some((u) => u.charm === 'pearl') ? CHARMS.pearl.by : 1;
  b.momentum = Math.max(0, Math.min(100, b.momentum + amount * pearl * (b.boss || b.yard?.lordly ? ROUSE.boss : 1)));
}

const CRIT = 1.5;
export const critRate = (u: Unit): number => (u.arts.includes('keeneye') ? ARTS.keeneye.by : CRIT);
/** 치명타가 보태는 몫까지 넣은 평균 배율 */
export const critMean = (u: Unit): number => 1 + (u.crit / 100) * (critRate(u) - 1);

/** 처음 오는 공격을 아직 피할 수 있는 날쌘 적인지. 한 번 피하면 그 턴과 다음 턴에는 숨이 차서 피하지 못한다 */
export const slips = (b: Battle, u: Unit): boolean => traitOf(u)?.id === 'nimble' && !winded(b, u) && !has(u, 'stun') && !has(u, 'frost');
/** 이 사람이 치는 첫 공격을 그 적이 피하는지. 빗나가지 않게 하는 노리개를 단 사람은 놓치지 않는다 */
export const ducks = (b: Battle, from: Unit, to: Unit): boolean => slips(b, to) && !charmOf(from)?.trues;
/** 날쌔게 피하고 숨이 찼는지 */
export const winded = (b: Battle, u: Unit): boolean => b.round <= (u.mem.slipped ?? -1) + 1;

/** 맹공으로 달려들면 물결에 밀려 비껴 서는 적인지. 얼거나 굳으면 밀려나지 못한다 */
export const skims = (from: Unit, to: Unit, pose: StanceId = from.stance): boolean =>
  traitOf(to)?.id === 'skate' && pose === 'assault' && canAct(to) && !has(to, 'frost') && !charmOf(from)?.trues;

/** 한 사람하고만 겨루는 왕의 규칙. 굳거나 무너져 있으면 사양하지 못한다. calm은 규칙을 빼고 셈하라는 표시다 */
const boutOf = (to: Unit): Extract<RuleDef, { kind: 'bout' }> | undefined => {
  const { rule } = (to.mob && MOBS[to.mob]) || {};
  return rule?.kind === 'bout' && canAct(to) && !has(to, 'broken') && !to.mem.calm ? rule : undefined;
};
/** 겨루던 사람이 따로 있거나, 방금 겨룬 사람이거나, 둘이 함께 덤벼서 왕이 받아 주지 않는지 */
export function spurns(b: Battle, from: Unit, to: Unit, h: Pick<Hit, 'bonus' | 'duo'> = {}): boolean {
  if (h.bonus || from.side === to.side || !boutOf(to)) return false;
  const seat = seatOf(b, from);
  const { rival, past } = to.mem;
  return h.duo === true || (rival ? rival !== seat : past === seat && living(b, from.side).length > 1);
}
/** 맨 먼저 나선 사람을 이번 턴의 맞수로 삼는다 */
export function face(b: Battle, from: Unit, to: Unit, h: Hit): void {
  if (honorOf(b, from, to, h) > 1) to.mem.rival = seatOf(b, from);
}
/** 맞수로 겨루는 사람의 공격이 듣는 배율 */
export const honorOf = (b: Battle, from: Unit, to: Unit, h: Hit): number => (h.bonus || from.side === to.side || spurns(b, from, to, h) ? 1 : (boutOf(to)?.honors ?? 1));

/** 맞지 않고 피할 확률 */
export const evadeOf = (u: Unit): number => (has(u, 'stun') || has(u, 'frost') ? 0 : u.evade + (has(u, 'dodge') ? STATUSES.dodge.by : 0));

/** 이 사람이 치는 공격이 빗나갈 확률. 눈에 재가 들어가면 자주 빗나가고, 빗나가지 않게 하는 노리개도 있다 */
export const missOf = (from: Unit, to: Unit): number => (charmOf(from)?.trues ? 0 : Math.min(1, evadeOf(to) + (has(from, 'sooty') ? STATUSES.sooty.by : 0)));

/** 이 자세로 맞을 때의 배율. 몸에 밴 재주가 더 막아 준다 */
export const braceOf = (to: Unit, pose: StanceId): number =>
  to.arts.reduce((take, a) => {
    const { eases }: ArtDef = ARTS[a];
    return eases?.stance === pose ? take - eases.by : take;
  }, STANCES[pose].take);

/** 맞는 자세가 바꾸는 배율. 뚫는 적 앞에서는 막아도 덜 다치지 않는다 */
const guarded = (from: Unit, to: Unit, h: Hit): number => {
  const take = h.pure ? 1 : braceOf(to, to.stance);
  return take >= 1 ? take : pierces(from) ? 1 : bored(from, take);
};
/** 막아서 줄어드는 배율을, 뚫는 노리개가 도로 늘린 것 */
const bored = (from: Unit, take: number): number => take + (1 - take) * (charmOf(from)?.bores ?? 0);
export const pierces = (u: Unit): boolean => traitOf(u)?.id === 'pierce';

/** 방어도가 막아 내고 남는 비율. 때리는 쪽의 레벨이 높을수록 같은 방어도의 값어치가 준다 */
const pierceThrough = (from: Unit, def: number): number => {
  const k = 20 + 4 * from.level;
  return k / (k + Math.max(0, def));
};

/** 얼굴을 빼앗긴 본인이 때리면 가짜가 크게 휘청인다 */
const unmasks = (from: Unit, to: Unit): boolean => to.look !== null && from.cls === to.look;

/** 싸우는 동안 성질이 더해 준 배율. 곁의 것이 쓰러지거나, 쓰러진 것을 먹거나, 하나로 뭉치거나, 녹아내리거나, 폭포를 다 오르거나, 불이 켜지면 세지고, 떼가 흩어지면 약해진다. more는 앞으로 더 쓰러질 것으로 치는 수다 */
function temper(u: Unit, more = 0): number {
  const { cackle, feed, clump, melt, shoal, upstream, battery } = TRAITS;
  switch (traitOf(u)?.id) {
    case 'cackle':
      return Math.min(cackle.most, 1 + cackle.by * ((u.mem.mourned ?? 0) + more));
    case 'feed':
      return Math.min(feed.most, 1 + feed.by * (u.mem.fed ?? 0));
    case 'clump':
      return u.form === 0 ? 1 : clump.by;
    case 'melt':
      return 1 + melt.by * u.form;
    case 'shoal':
      return 1 - shoal.wanes * u.form;
    case 'upstream':
      return u.form === 0 ? 1 : 1 + upstream.by;
    case 'battery':
      return u.form === 0 ? 1 : 1 + battery.by;
    default:
      return 1;
  }
}
/** 들러붙은 사람을 이어서 물 때의 배율 */
const clung = (b: Battle, from: Unit, to: Unit): number =>
  from.mem.latch && from.mem.latch === seatOf(b, to) ? Math.min(TRAITS.stick.most, 1 + TRAITS.stick.by * from.mem.deep!) : 1;

/** 지난 턴의 기술에 이어 기본 공격을 하거나, 기본 공격에 이어 기술을 쓰는지 */
const altered = (from: Unit, h: Hit): boolean => {
  const { last = 0 } = from.mem;
  return !h.bonus && !h.duo && last > 0 && (skillNo(last) === undefined) !== (h.kind === 'hit' && !h.follows);
};

/** 곁에 선 것들 때문에 더 아프게 때리는 배율. 부하를 잃을 때마다 사나워지거나, 저마다의 규칙대로 세지는 왕도 있다. without은 없다고 칠 적이다 */
export function backing(b: Battle, u: Unit, without?: Unit): number {
  if (!u.mob) return 1;
  const grief = (MOBS[u.mob].mourns ?? 0) * ((u.mem.mourned ?? 0) + (without && without.uid !== u.uid ? 1 : 0));
  const near = living(b, u.side).filter((x) => x.uid !== u.uid && x.uid !== without?.uid);
  const swarm = traitOf(u)?.id === 'swarm' ? TRAITS.swarm.by * near.filter((x) => x.mob === u.mob).length : 0;
  return (1 + swarm) * (1 + grief) * temper(u, without && without.uid !== u.uid ? 1 : 0) * (u.mem.louder ?? 1) * (near.some((x) => traitOf(x)?.id === 'chief') ? 1 + TRAITS.chief.by : 1);
}

/** 곁에 선 것 덕분에 덜 다치는 몫. 부하가 가려 주는 왕과, 짝이 있는 적이 있다 */
const coverOf = (b: Battle, u: Unit): number => {
  const twin = traitOf(u)?.id === 'twin';
  const { cover = twin ? TRAITS.twin.by : 0 } = u.mob ? MOBS[u.mob] : {};
  return cover > 0 && living(b, u.side).some((x) => x.uid !== u.uid && (!twin || x.mob === u.mob)) ? cover : 0;
};

/** 이번 턴에 다른 사람이 먼저 친 적인지 */
const joined = (b: Battle, from: Unit, to: Unit): boolean => b.landed.some((x) => x.to === to.uid && x.by !== from.uid);
/** 이번 턴에 누가 쳤는지 적어 둔다 */
export function mark(b: Battle, from: Unit, to: Unit, bonus = false): void {
  if (from.side !== to.side) b.landed.push({ by: from.uid, to: to.uid, bonus });
}

/** 편을 드는 왕에게 이 사람이 치는 것이 듣는 몫. 제 편이 된 줄의 것은 덜 듣는다 */
export const favored = (from: Unit, to: Unit): number => (from.row === to.mem.friend ? to.mem.favor! : 1);
/** 이렇게 치는 것이 그림이나, 고집을 부리는 적이나, 편을 든 왕에게 듣는 몫. 1보다 작으면 잘 듣지 않는다 */
const dulled = (b: Battle, from: Unit, to: Unit, h: Hit): number => {
  const trait = traitOf(to)?.id;
  const { paper, stubborn } = TRAITS;
  return (trait === 'paper' && !h.elem ? paper.by : trait === 'stubborn' && to.mem.knew === seatOf(b, from) ? stubborn.by : 1) * favored(from, to);
};
/** 한 대에 깎이는 끝. 떼로 뭉친 것은 하나만 겨누면 한 번에 조금씩만 흩어진다 */
export const capOf = (to: Unit, h: Hit): number => (traitOf(to)?.id === 'shoal' && !h.wide && !h.drain ? Math.round(to.maxHp * TRAITS.shoal.by) : Infinity);

function edgeOf(b: Battle, from: Unit, to: Unit, h: Hit): Edge | undefined {
  if (has(to, 'broken')) return 'broken';
  if (honorOf(b, from, to, h) > 1) return 'rival';
  const bane = baneOf(to, h.elem) * dulled(b, from, to, h);
  if (bane > 1 || unmasks(from, to)) return 'weak';
  if (to.mem.shell) return 'shell';
  if (coverOf(b, to) > 0) return 'cover';
  if (bane < 1) return 'dull';
  return to.stance === 'guard' && guarded(from, to, h) < 1 ? 'guard' : undefined;
}

/** 걸린 상태들이 바꾸는 배율. 주는 피해와 받는 피해 */
const statusesOf = (u: Unit): StatusId[] => Object.keys(u.status) as StatusId[];
const dealsOf = (u: Unit): number => statusesOf(u).reduce((n, s) => n * (statusOf(s).deals ?? 1), 1);
const takesOf = (u: Unit): number => statusesOf(u).reduce((n, s) => n * takesBy(u, s), 1);
/** 이 상태 때문에 받는 피해에 곱하는 배율. 겹쳐 쌓인 것은 겹마다 거듭 곱한다 */
export const takesBy = (u: Unit, s: StatusId): number => {
  const { takes = 1, stacks } = statusOf(s);
  return stacks ? takes ** (u.mem[s] ?? 1) : takes;
};

/** 턴마다 입히는 피해. 거는 사람의 힘은 걸 때 굳고, 맞는 쪽의 형편은 다칠 때마다 본다 */
export const lasting = (from: Unit, base: number): number => base * (1 + from.power / 100) * dealsOf(from);
export const smart = (to: Unit, s: 'burn' | 'poison', amount: number): number => amount * takesOf(to) * baneOf(to, s === 'burn' ? 'fire' : 'venom');

/** 턴이 끝날 때 화상이나 독으로 입는 피해 */
export const tickOf = (u: Unit, s: 'burn' | 'poison'): number => smart(u, s, u.sting[s] ?? 0);
/** 준 피해에서 체력으로 되찾는 몫. given은 막 걸려는 상태다 */
export const backOf = (u: Unit, given?: StatusId): number => u.leech / 100 + (given === 'vamp' || has(u, 'vamp') ? STATUSES.vamp.by : 0);

/** 우리 편이 둘 이상 서서 모두 이 자세를 잡았는지. 무리 지어 싸울 때 세지는 노리개가 본다 */
export const inStep = (b: Battle, u: Unit, pose: StanceId): boolean => {
  const pack = living(b, u.side).filter((x) => x.uid !== u.uid);
  return pack.length > 0 && pack.every((x) => x.stance === pose);
};

/** 운(±7%)과 치명타를 뺀 피해량. pose는 아직 잡지 않은 자세로 미리 셈할 때 준다 */
export function plainDamage(b: Battle, from: Unit, to: Unit, base: number, h: Hit, pose: StanceId = from.stance): number {
  const charm = charmOf(from);
  let amount = base * STANCES[pose].deal * guarded(from, to, h);
  if (!h.raw) amount *= pierceThrough(from, to.def);
  if (h.kind === 'skill') amount *= 1 + from.power / 100;
  amount *= dealsOf(from) * takesOf(to);
  if (to.charm === 'ironscale') amount *= 1 - CHARMS.ironscale.by;
  if (to.mem.shelter) amount *= 1 - WISH.by;
  if (to.mem.still) amount *= 1 - (charmOf(to)?.still ?? 0);
  // 미룬 몫은 다음 턴이 끝날 때 돌아온다
  amount *= 1 - (charmOf(to)?.defers ?? 0);
  if (charm?.firsts && pose === 'first') amount *= 1 + charm.firsts;
  if (charm?.joins && joined(b, from, to)) amount *= 1 + charm.joins;
  if (charm?.grudge) amount *= 1 + charm.grudge.by * (from.mem.grudge ?? 0);
  if (charm?.packs && inStep(b, from, pose)) amount *= 1 + charm.packs;
  if (charm?.snares && has(to, 'frost')) amount *= 1 + charm.snares;
  if (charm?.afar && !close(h)) amount *= 1 + charm.afar;
  if (charm?.shifts && from.mem.pose !== undefined && STANCE_IDS[from.mem.pose] !== pose) amount *= 1 + charm.shifts;
  if (charm?.fires && h.elem === 'fire') amount *= 1 + charm.fires.by;
  if (charm?.ramps) amount *= 1 + charm.ramps.by * Math.min(charm.ramps.most, b.round - 1);
  if (charm?.alters && altered(from, h)) amount *= 1 + charm.alters;
  if (charm?.spans && close(h) && to.row === 1 && living(b, to.side).some((x) => x.row === 0)) amount *= 1 - charm.spans;
  // 달이 떠 있는 동안에는 빛이 든 사람만 또렷이 보고 친다
  if (to.mem.dim) amount *= has(from, 'moonlit') || h.lit ? to.mem.bright! : to.mem.dim;
  if (traitOf(from)?.id === 'hunter' && ratio(to) < TRAITS.hunter.at) amount *= 1 + TRAITS.hunter.by;
  if (unmasks(from, to)) amount *= 1.5;
  if (to.mem.shell) amount *= bored(from, TRAITS.shell.by);
  return Math.min(capOf(to, h), amount * backing(b, from) * clung(b, from, to) * (1 - coverOf(b, to)) * baneOf(to, h.elem) * dulled(b, from, to, h) * honorOf(b, from, to, h));
}

/** 껍데기가 한 겹 깎인다. 다 깨진 적은 그 턴 동안 무너진다 */
export function crack(ev: BattleEvent[], u: Unit): void {
  if (!u.mem.shell) return;
  u.mem.shell -= 1;
  ev.push({ t: 'shell', uid: u.uid, left: u.mem.shell, ...(u.mem.silk ? { silk: true } : {}) });
  if (u.mem.shell > 0 || !u.mob) return;
  if (u.mem.silk) {
    delete u.mem.silk;
    ev.push({ t: 'log', text: `${josa(u.name, '을', '를')} 감싼 실이 벗겨졌다`, tone: 'good' });
    return;
  }
  ev.push({ t: 'log', text: `${u.name}의 껍데기가 깨졌다!`, tone: 'good' });
  // 집을 바꿔 가며 쓰는 것은 새 집을 주울 때까지 맨몸이다
  if (traitOf(u)?.id === 'rehome') {
    u.mem.left = TRAITS.rehome.turns + 1;
    reform(ev, u, 1);
  }
  setStatus(ev, u, 'broken', 0);
}

/** 모습이 바뀐다. 맞은 자리에서 바뀌는 것이라 남은 타격과 함께 보인다 */
function reform(ev: BattleEvent[], u: Unit, form: number): void {
  if (u.form === form) return;
  u.form = form;
  ev.push({ t: 'form', uid: u.uid, form, hit: true });
}
/** 맞을 때마다 다리가 하나씩 떨어지고, 깎일수록 떼가 흩어진다 */
function dwindle(ev: BattleEvent[], u: Unit, struck: boolean): void {
  const id = traitOf(u)?.id;
  if (id === 'arms' && struck && u.mem.arms! > 1) {
    u.mem.arms! -= 1;
    reform(ev, u, TRAITS.arms.hits - u.mem.arms!);
  }
  if (id === 'shoal') reform(ev, u, Math.max(u.form, SHOALS - Math.ceil(ratio(u) * (SHOALS + 1)) + 1));
}
/** 떼가 흩어지면서 모습이 바뀌는 수 */
const SHOALS = 2;
/** 맞고도 서 있는 적이 그 자리에서 달라지는 것. 자리를 옮기려 하고, 누가 때렸는지 새겨 두고, 짓던 밥을 거르고, 물고 있던 사람을 놓고, 다리가 떨어진다. duo는 둘이 함께 때린 것이다 */
export function flinch(b: Battle, ev: BattleEvent[], from: Unit, to: Unit, dealt: number, duo = false): void {
  const id = traitOf(to)?.id;
  if (id === 'glide') to.mem.glided = 1;
  if (id === 'stubborn' && from.side !== to.side) to.mem.met = seatOf(b, from);
  if (id === 'cook' && !to.mem.seen) {
    to.mem.seen = 1;
    ev.push({ t: 'log', text: `${josa(to.name, '이', '가')} 들켜서 밥상을 거두었다`, tone: 'bad' });
  }
  // 물린 사람이 혼자 뿌리치지는 못한다
  if (id === 'grip' && (duo || biterOf(b, from)?.uid !== to.uid) && dealt >= to.maxHp * TRAITS.grip.at) unclench(b, ev, to);
  dwindle(ev, to, true);
}

/** 물고 있던 사람을 놓는다 */
export function unclench(b: Battle, ev: BattleEvent[], u: Unit): void {
  for (const x of living(b, 'ally')) if (has(x, 'bitten') && u.uid === `e${x.mem.biter}`) clearStatus(b, ev, x, 'bitten');
}

/** 앞서 n대를 맞은 뒤의 모습 */
export function worn(u: Unit, n: number): Unit {
  const { shell = 0 } = u.mem;
  if (n === 0 || shell === 0) return u;
  const left = Math.max(0, shell - n);
  return { ...u, mem: { ...u.mem, shell: left }, ...(left === 0 && u.mob && !u.mem.silk ? { stance: 'normal', status: { ...u.status, broken: 1 } } : {}) };
}

/** 쓰러질 공격을 아직 한 번 버틸 수 있는 적인지. 불씨로 남는 것은 얼음 앞에서 버티지 못한다 */
export function stands(u: Unit, elem?: Elem): boolean {
  const id = traitOf(u)?.id;
  return (id === 'sturdy' || (id === 'rise' && elem !== 'ice' && !has(u, 'frost'))) && !u.spent.includes(id);
}
/** 켜진 등불이 곁에 있어 쓰러지지 않는 적인지. 등불은 저희끼리 지켜 주지 못하고, 얼면 꺼진다 */
export const watched = (b: Battle, u: Unit): boolean => u.side === 'enemy' && traitOf(u)?.id !== 'vigil' && living(b, u.side).some((x) => traitOf(x)?.id === 'vigil' && !has(x, 'frost'));
/** 쓰러질 만큼 때려도 1이 남는 적인지 */
export const lasts = (b: Battle, u: Unit, elem?: Elem): boolean => stands(u, elem) || watched(b, u);
/** 한 번 버틴다. 버틸 때 하는 짓은 몹마다 다르다 */
export function endure(ev: BattleEvent[], u: Unit, elem?: Elem): boolean {
  const trait = traitOf(u);
  if (!stands(u, elem) || !trait || !spend(u, trait.id)) return false;
  if (trait.id === 'sturdy') ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${trait.how}`, tone: 'bad' });
  else smolder(ev, u);
  return true;
}
/** 쓰러지면서 불씨로 남는다. 턴이 끝나기 전에 한 번 더 맞으면 꺼진다 */
function smolder(ev: BattleEvent[], u: Unit): void {
  Object.assign(u, { form: 1, charging: null, stance: 'normal', plan: { kind: 'idle' }, tell: null });
  u.mem.embers = 1;
  ev.push({ t: 'form', uid: u.uid, form: 1, hit: true }, { t: 'log', text: `${josa(u.name, '이', '가')} 무너졌지만 불씨가 남았다. 이번 턴에 한 번 더 쳐야 꺼진다!`, tone: 'bad' });
}

/** 이렇게 치는 것이 다가가서 치는 것인지 */
const close = (h: Hit): boolean => h.kind === 'hit' || h.near === true;
/** 가까이서 쓰러뜨리면 터지는 적. 쓰러뜨린 쪽은 다치기만 하고 쓰러지지는 않는다 */
export function pop(b: Battle, ev: BattleEvent[], u: Unit, by: Unit): void {
  if (traitOf(u)?.id !== 'burst' || by.hp <= 0) return;
  ev.push({ t: 'burst', uid: u.uid }, { t: 'log', text: `${josa(u.name, '이', '가')} 펑 터졌다!`, tone: 'bad' });
  if (has(by, 'vajra')) ev.push({ t: 'block', uid: by.uid });
  else lose(b, ev, by, by.maxHp * TRAITS.burst.by, 'hit', false);
}

/** 가까이서 친 사람에게 되돌려 주는 몫. 가시가 돋은 적과, 모습에 따라 가시를 두르는 왕과, 노리개를 단 사람이 있다 */
export const pricks = (u: Unit): number => (traitOf(u)?.id === 'thorns' ? TRAITS.thorns.by : ((u.mob && MOBS[u.mob].pricks?.[u.form]) ?? charmOf(u)?.pricks ?? 0));
/** 옻이 오른다. 이미 쇠약해져 있으면 더 오르지 않는다 */
export function itch(ev: BattleEvent[], u: Unit): void {
  if (u.hp <= 0 || has(u, 'vajra') || has(u, 'curse')) return;
  ev.push({ t: 'log', text: `${u.name}, 옻이 올랐다`, tone: 'bad' });
  setStatus(ev, u, 'curse', TRAITS.rash.turns);
}
/** 적의 불이 남기는 화상의 세기. 공격에 견준 몫이다 */
export const SCORCH = 0.28;
/** 가까이서 치면 불이 옮는 적. 타고난 것과, 불길이 커진 왕이 있다 */
export const scorches = (u: Unit): boolean => traitOf(u)?.id === 'ignite' || u.mem.ablaze === 1;
/** 이 사람이 붙인 화상이 가는 턴. 더 오래 타게 하는 노리개가 있다 */
export const burning = (from: Unit, turns: number): number => turns + (charmOf(from)?.fires?.turns ?? 0);
/** 치명타로 때리면 이 적에게 걸리는 것. 주인과 왕, 제자리에 붙박인 것에는 듣지 않는다 */
export const dazesOn = (from: Unit, to: Unit): CharmDef['dazes'] => (to.mob && !isBoss(to.mob) && !planted(to.mob) ? charmOf(from)?.dazes : undefined);

/** 켜진 등에 맨손을 댔다. 한 번 저리면 한동안은 다시 저리지 않는다 */
function jolt(ev: BattleEvent[], u: Unit): void {
  if (has(u, 'vajra') || has(u, 'steady')) return;
  ev.push({ t: 'log', text: `${u.name}, 손끝까지 저려 온다`, tone: 'bad' });
  setStatus(ev, u, 'stun', TRAITS.battery.turns);
  u.status.steady = TRAITS.battery.turns + 3;
}

/** 가까이서 쳐서 깎은 체력만큼 가시에 찔리거나, 옻이 오르거나, 불이 옮거나, 펄을 뒤집어쓰거나, 저린다. 가시에 찔리는 것만으로 쓰러지지는 않는다 */
export function recoil(b: Battle, ev: BattleEvent[], from: Unit, to: Unit, dealt: number): void {
  const back = dealt * pricks(to);
  if (from.hp <= 0) return;
  if (back > 0) {
    if (has(from, 'vajra')) ev.push({ t: 'block', uid: from.uid });
    else lose(b, ev, from, back, 'hit', false, to);
  }
  const trait = traitOf(to)?.id;
  if (trait === 'rash') itch(ev, from);
  // 지난 턴에 뒤집어쓴 것이 이번 턴에 마르므로, 또 때리면 또 뒤집어쓴다
  if (trait === 'mire' && !has(from, 'vajra') && (from.status.frost ?? 0) <= TRAITS.mire.turns) setStatus(ev, from, 'frost', TRAITS.mire.turns);
  if (trait === 'battery' && to.form === 1) jolt(ev, from);
  if (scorches(to) && !has(from, 'burn')) sting(ev, from, 'burn', TRAITS.ignite.turns, to.atk * SCORCH);
}

/** 매달려 있던 것이 바닥에 내려선다 */
export function alight(b: Battle, ev: BattleEvent[], u: Unit, hit?: true): void {
  u.form = 1;
  u.mem.low = b.round;
  ev.push({ t: 'form', uid: u.uid, form: 1, ...(hit ? { hit } : {}) });
}
/** 매달려 있다가 맞고 떨어진다. 그 턴 동안 무너진다 */
export function unhook(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (!hangs(u)) return;
  alight(b, ev, u, true);
  ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 떨어져 버둥거린다!`, tone: 'good' });
  setStatus(ev, u, 'broken', 0);
}

/** 덤불인 척하던 것이 들통난다 */
export function expose(ev: BattleEvent[], u: Unit): void {
  const trait = traitOf(u);
  if (trait?.id !== 'lurk' || !u.mem.lurk) return;
  delete u.mem.lurk;
  ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${trait.leaps}`, tone: 'plain' });
}

/** 불쏘시개에 불이 붙었다. 터지면서 곁의 적까지 다치게 하고, 다른 불쏘시개로 옮아 이어 터진다 */
export function flare(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (traitOf(u)?.id !== 'tinder' || u.gone || !spend(u, 'tinder')) return;
  ev.push({ t: 'burst', uid: u.uid }, { t: 'log', text: `${josa(u.name, '이', '가')} 불이 붙어 펑 터졌다!`, tone: 'good' });
  if (u.hp > 0) fall(b, ev, u);
  for (const x of living(b, u.side)) {
    if (traitOf(x)?.id === 'tinder') flare(b, ev, x);
    else lose(b, ev, x, u.maxHp * TRAITS.tinder.by);
  }
}

/** 짝을 잃은 적이 성을 낸다 */
function bereave(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (traitOf(u)?.id !== 'twin') return;
  for (const x of living(b, u.side)) {
    if (x.mob !== u.mob || has(x, 'rage')) continue;
    setStatus(ev, x, 'rage', Infinity);
    ev.push({ t: 'log', text: `${josa(x.name, '이', '가')} 짝을 잃고 성이 났다!`, tone: 'bad' });
  }
}

/** 쓰러질 만큼 맞아도 뻗기만 하는지. 서 있는 형제가 있어야 한다 */
export const sprawls = (b: Battle, u: Unit): boolean => traitOf(u)?.id === 'kin' && living(b, u.side).some((x) => x.uid !== u.uid && traitOf(x)?.id === 'kin' && !has(x, 'sprawled'));
/** 뻗는다. 형제가 서 있으면 곧 다시 일어난다 */
export function sprawl(b: Battle, ev: BattleEvent[], u: Unit): void {
  cleanse(b, ev, u);
  Object.assign(u, { charging: null, plan: { kind: 'idle' }, tell: null });
  u.mem.laid = 1;
  ev.push({ t: 'log', text: `${u.name}, 데구루루 굴러 뻗었다. 형제가 서 있으면 다시 일어난다!`, tone: 'good' });
  setStatus(ev, u, 'sprawled', TRAITS.kin.turns);
}

/** 많이 다치거나, 쉬다가 맞으면 성을 내는 적. 한번 난 성은 싸움이 끝날 때까지 간다 */
export function seethe(ev: BattleEvent[], u: Unit): void {
  const trait = traitOf(u);
  if (trait?.id === 'lazy' && dozes(u)) {
    u.mem.stirred = 1;
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${trait.wakes}`, tone: 'bad' });
    setStatus(ev, u, 'rage', Infinity);
    return;
  }
  if (trait?.id !== 'enrage' || ratio(u) > TRAITS.enrage.at || !spend(u, 'enrage')) return;
  setStatus(ev, u, 'rage', Infinity);
  ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 성이 났다!`, tone: 'bad' });
}

/** 맞아서 깎인 몫을 적어 둔다. 맞을 때마다 달라지는 왕이 보고 지운다. 편을 드는 왕은 앞줄과 뒷줄에서 온 것을 가려 적는데, 편을 들어 덜 다친 몫까지 도로 친 것(whole)으로 견준다 */
export function bruise(to: Unit, dealt: number, from?: Unit, whole = dealt): void {
  if (!isBoss(to.mob)) return;
  to.mem.struck = (to.mem.struck ?? 0) + dealt;
  if (!from || !to.mem.favor) return;
  const side = from.row === 0 ? 'fore' : 'rear';
  to.mem[side] = (to.mem[side] ?? 0) + whole;
}

export function hurt(b: Battle, ev: BattleEvent[], from: Unit, to: Unit, base: number, h: Hit): number {
  if (to.hp <= 0 || to.gone || buried(to) || held(to)) return 0;
  if (has(to, 'vajra')) {
    ev.push({ t: 'block', uid: to.uid });
    return 0;
  }
  if (soaks(to, h.elem)) {
    ev.push({ t: 'block', uid: to.uid }, { t: 'log', text: `${josa(to.name, '이', '가')} 번개를 삼켜 ${to.form === 0 ? '불이 켜졌다!' : '더 환해졌다'}`, tone: 'bad' });
    reform(ev, to, 1);
    return 0;
  }
  if ((!h.bonus && foretold(from, to, from.mem.move)) || spurns(b, from, to, h)) {
    to.mem.parried = 1;
    ev.push({ t: 'block', uid: to.uid, read: true });
    return 0;
  }
  face(b, from, to, h);
  if (!h.bonus && skims(from, to)) {
    ev.push({ t: 'miss', uid: to.uid }, { t: 'log', text: `${josa(to.name, '이', '가')} 물결에 밀려 비껴 섰다`, tone: 'plain' });
    return 0;
  }
  if (!h.wide && ducks(b, from, to)) {
    to.mem.slipped = b.round;
    ev.push({ t: 'miss', uid: to.uid }, { t: 'log', text: `${josa(to.name, '이', '가')} 날쌔게 피했다`, tone: 'plain' });
    return 0;
  }
  if (!h.sure && chance(b.rng, missOf(from, to))) {
    ev.push({ t: 'miss', uid: to.uid });
    return 0;
  }
  const crit = h.crit === true || chance(b.rng, from.crit / 100);
  const luck = 0.93 + 0.14 * next(b.rng);
  const sharp = crit ? critRate(from) : 1;
  let dealt = h.drain ? to.hp : Math.min(capOf(to, h), Math.max(1, Math.round(plainDamage(b, from, to, base, h) * luck * sharp)));
  const edge = h.drain ? undefined : edgeOf(b, from, to, h);
  const laid = dealt >= to.hp && sprawls(b, to);
  const lit = !laid && dealt >= to.hp && watched(b, to);
  if (lit) {
    if (to.hp === 1) {
      ev.push({ t: 'block', uid: to.uid, lit });
      return 0;
    }
    dealt = to.hp - 1;
  }
  /** 맞고 버틴 뒤에 벌어지는 일 */
  const bore: BattleEvent[] = [];
  // 산삼 잎은 건드리기만 해도 일이 벌어지므로 쓰러지지 않는다
  if (laid || (dealt >= to.hp && traitOf(to)?.id === 'bait')) dealt = to.hp - 1;
  else if (dealt >= to.hp) {
    if (to.charm === 'gat' && spend(to, 'gat')) {
      ev.push({ t: 'miss', uid: to.uid }, { t: 'log', text: `${to.name}, 갓이 대신 맞고 벗겨졌다`, tone: 'good' });
      return 0;
    }
    const { owes } = charmOf(to) ?? {};
    const fee = (owes?.fee ?? 0) * to.level;
    if (owes && (to.mem.owed ?? 0) < owes.times && (b.yard || b.purse + b.coins >= fee)) {
      to.mem.owed = (to.mem.owed ?? 0) + 1;
      if (!b.yard) b.coins -= fee;
      ev.push({ t: 'miss', uid: to.uid }, { t: 'log', text: `${to.name}, 빚 문서를 내밀${b.yard ? '어 넘겼다' : `었다. ${jeon(fee)}을 치르고 넘겼다.`}`, tone: 'good' });
      return 0;
    }
    if (to.arts.includes('unyield') && spend(to, 'unyield')) {
      dealt = Math.max(0, to.hp - 1);
      ev.push({ t: 'log', text: `${to.name}, 이를 악물고 버틴다!`, tone: 'gold' });
    }
    if (endure(bore, to, h.elem)) dealt = Math.max(0, to.hp - 1);
  }
  const cut = Math.min(to.hp, dealt);
  to.hp -= cut;
  bruise(to, dealt, from, dealt / favored(from, to));
  const { defers = 0 } = charmOf(to) ?? {};
  if (defers > 0) to.mem.put = (to.mem.put ?? 0) + (dealt * defers) / (1 - defers);
  // 1만 남은 채 또 버티면 깎인 것이 없다
  ev.push(dealt === 0 ? { t: 'block', uid: to.uid } : { t: 'damage', uid: to.uid, amount: dealt, hp: to.hp, crit, kind: h.kind, ...(lit ? { edge: 'lit' } : edge ? { edge } : {}) }, ...bore);
  if (h.elem === 'fire') to.mem.scorched = b.round;
  expose(ev, to);
  mark(b, from, to, h.bonus);
  if (unmasks(from, to)) to.mem.faced = (to.mem.faced ?? 0) + 1;
  if (from.side !== to.side) {
    rouse(b, from.side === 'ally' ? ROUSE.hit : ROUSE.hurt + (to.stance === 'guard' ? ROUSE.brace : 0));
  }
  const back = backOf(from);
  if (back > 0 && from.hp > 0) mend(ev, from, dealt * back, { from: to.uid });
  const { pipes = 0 } = charmOf(from) ?? {};
  const low = pipes > 0 ? weakest(around(b, from.side).filter((x) => x.uid !== from.uid)) : null;
  if (low) mend(ev, low, dealt * pipes, { by: from.uid });
  if (close(h) && from.side !== to.side) recoil(b, ev, from, to, cut);
  if (traitOf(to)?.id === 'chime' && from.side !== to.side && from.hp > 0 && from.mp < from.maxMp) refill(ev, from, from.maxMp * TRAITS.chime.by, to.uid);
  if (laid) sprawl(b, ev, to);
  else if (to.hp === 0) {
    fall(b, ev, to);
    if (close(h)) pop(b, ev, to, from);
  } else {
    const { grudge } = charmOf(to) ?? {};
    if (grudge) to.mem.grudge = Math.min(grudge.most, (to.mem.grudge ?? 0) + 1);
    crack(ev, to);
    seethe(ev, to);
    unhook(b, ev, to);
    if (traitOf(to)?.id === 'parrot') to.mem.heard = Math.max(to.mem.heard ?? 0, dealt);
    flinch(b, ev, from, to, dealt, h.duo);
    if (traitOf(from)?.id === 'peck' && from.side !== to.side) setStatus(ev, to, 'cracked', TRAITS.peck.turns);
    const dazes = crit ? dazesOn(from, to) : undefined;
    if (dazes) setStatus(ev, bearer(b, to), dazes.status, dazes.turns);
    if (to.cls && to.side === 'ally' && to.hp < to.maxHp * 0.3 && chance(b.rng, 0.3)) ev.push({ t: 'say', uid: to.uid, text: pick(b.rng, HURT_LINES[to.cls]) });
  }
  if (h.elem === 'fire') flare(b, ev, to);
  // 부러진 엄니는 자세를 잡고 받아 낸 만큼 되돌려 준다
  if (to.charm === 'tusk' && (to.stance === 'guard' || to.stance === 'counter') && to.hp > 0 && from.side !== to.side && from.hp > 0) lose(b, ev, from, Math.round(dealt * CHARMS.tusk.by), 'hit', true, to);
  return dealt;
}

/** 막거나 피할 수 없는 피해. 등불 곁의 적은 이것에도 쓰러지지 않는다. by는 이 피해를 준 사람 */
export function lose(b: Battle, ev: BattleEvent[], to: Unit, amount: number, kind: 'hit' | 'poison' | 'burn' = 'hit', kills = true, by?: Unit): void {
  if (to.hp <= 0 || to.gone || amount <= 0 || has(to, 'sprawled')) return;
  const deadly = kills && !watched(b, to);
  // 뻗을지 쓰러질지는 실제로 깎을 만큼으로 가린다
  const whole = Math.round(amount);
  const laid = deadly && whole >= to.hp && sprawls(b, to);
  // 1을 남기는 피해는 실제로 깎은 만큼만 알린다
  const shown = deadly && !laid ? whole : Math.min(to.hp - 1, whole);
  const dealt = Math.min(to.hp, shown);
  to.hp -= dealt;
  if (kind === 'hit') bruise(to, dealt, by);
  if (shown > 0) ev.push({ t: 'damage', uid: to.uid, amount: shown, hp: to.hp, kind });
  if (kind === 'burn') to.mem.scorched = b.round;
  if (laid) sprawl(b, ev, to);
  else if (to.hp === 0) fall(b, ev, to);
  else {
    seethe(ev, to);
    dwindle(ev, to, false);
  }
  if (kind === 'burn') flare(b, ev, to);
}

/** 이만큼 고칠 때 실제로 차는 양. 빈대가 붙은 사람은 덜 찬다 */
export const mended = (u: Unit, amount: number): number => amount * (has(u, 'mites') ? 1 - STATUSES.mites.by : 1);
/** 체력을 채운다. from은 체력을 빼앗긴 쪽, by는 움직이지 않고도 고쳐 준 사람 */
export function mend(ev: BattleEvent[], u: Unit, amount: number, whose: { from?: string; by?: string } = {}): void {
  if (u.hp <= 0 || u.hp >= u.maxHp) return;
  const gain = Math.max(1, Math.min(u.maxHp - u.hp, Math.round(mended(u, amount))));
  u.hp += gain;
  ev.push({ t: 'heal', uid: u.uid, amount: gain, hp: u.hp, ...whose });
}

/** 마력을 채운다. from은 두드려 마력을 얻은 적 */
export function refill(ev: BattleEvent[], u: Unit, amount: number, from?: string): void {
  const gain = Math.max(0, Math.min(u.maxMp - u.mp, Math.round(amount)));
  u.mp += gain;
  ev.push({ t: 'mp', uid: u.uid, mp: u.mp, gain, ...(from ? { from } : {}) });
}

export function raise(ev: BattleEvent[], u: Unit, share: number): void {
  if (u.hp > 0 || u.gone) return;
  u.hp = Math.max(1, Math.round(u.maxHp * share));
  // 쓰러지기 전에 잡은 자세로 맞거나 되받아치지 않는다
  Object.assign(u, { stance: 'normal', counters: 0 });
  // 불린 이름과 미뤄 둔 피해, 꾼 것은 쓰러지면서 끝난 일이다
  for (const key of ['named', 'due', 'put', 'debt']) delete u.mem[key];
  ev.push({ t: 'revive', uid: u.uid, hp: u.hp });
}

/** 제 손으로 체력을 건다. 다친 것이 아니므로 한 실에 묶인 사람과 나누지 않는다 */
export function wager(u: Unit, amount: number): void {
  u.hp -= amount;
  if (u.mem.knot) u.mem.knot -= amount;
}

/** 번지는 독을 익힌 도적이 있으면, 중독된 적이 쓰러질 때 남은 독이 다른 적에게 옮는다 */
export function spread(b: Battle, ev: BattleEvent[], u: Unit): void {
  const { poison } = u.sting;
  if (u.side !== 'enemy' || !poison || !living(b, 'ally').some((x) => x.arts.includes('contagion'))) return;
  for (const x of living(b, 'enemy')) if (x.uid !== u.uid && !buried(x)) sting(ev, bearer(b, x), 'poison', ARTS.contagion.turns, poison);
}

/** 불에 타고 있거나 이번 턴에 불에 데었는지. 이러면 저절로 아물지 못한다 */
export const seared = (b: Battle, u: Unit): boolean => has(u, 'burn') || u.mem.scorched === b.round;

/** 불을 쓰지 않고 쓰러뜨리면 반쪽 둘로 갈라지는 적인지. 반쪽은 다시 갈라지지 않는다 */
export const splits = (b: Battle, u: Unit): boolean => traitOf(u)?.id === 'split' && !u.mem.half && u.mem.scorched !== b.round;

/** 반쪽 둘로 갈라진다. 얻을 것은 처음 쓰러뜨렸을 때 이미 얻었다 */
function halve(b: Battle, ev: BattleEvent[], u: Unit): void {
  ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 반쪽 둘로 갈라졌다!`, tone: 'bad' });
  for (let i = 0; i < 2; i++) {
    const half = mobUnit(b, u.mob!, u.row, freeLane(b, u.side, u.row));
    const hp = Math.max(1, Math.round(u.maxHp * TRAITS.split.by));
    Object.assign(half, { name: `${u.name} 반쪽`, hp, maxHp: hp, mem: { half: 1, hollow: 1 } });
    if (!joins(b, ev, half)) return;
  }
}

/** 훔친 것을 들고 달아나기 전에 잡았다 */
function reclaim(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (u.mem.took) {
    const item = ITEM_IDS[u.mem.took - 1]!;
    b.bag[item] += TRAITS.filch.by;
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 떨어뜨린 ${ITEMS[item].name} ${TRAITS.filch.by}개를 주웠다`, tone: 'gold' });
  }
  if (!u.mem.loot) return;
  const back = u.mem.loot * TRAITS.thief.by;
  b.coins += back;
  ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 떨어뜨린 돈 ${jeon(back)}을 주웠다`, tone: 'gold' });
}

/** 하나가 쓰러진 뒤에 벌어지는 일. 짝은 성을 내고, 비웃던 것은 더 사나워지고, 물려 있던 사람은 풀려나고, 배에 모은 피는 되찾고, 갈까마귀가 모두 쓰러지면 돌린 부고도 없던 일이 된다 */
export function ripple(b: Battle, ev: BattleEvent[], u: Unit): void {
  bereave(b, ev, u);
  unclench(b, ev, u);
  const low = u.mem.sac ? weakest(around(b, 'ally')) : null;
  if (low && low.hp < low.maxHp) {
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 모아 둔 것을 ${josa(low.name, '이', '가')} 되찾았다`, tone: 'good' });
    mend(ev, low, u.mem.sac!, { from: u.uid });
  }
  const rest = living(b, u.side);
  for (const x of rest) if (traitOf(x)?.id === 'cackle') x.mem.mourned = (x.mem.mourned ?? 0) + 1;
  if (traitOf(u)?.id === 'omen' && !rest.some((x) => traitOf(x)?.id === 'omen')) for (const x of living(b, 'ally')) clearStatus(b, ev, x, 'doomed');
}

export function fall(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (has(u, 'dragged')) clearStatus(b, ev, u, 'dragged');
  spread(b, ev, u);
  u.hp = 0;
  u.status = {};
  u.sting = {};
  u.charging = null;
  u.tell = null;
  ev.push({ t: 'down', uid: u.uid });
  if (u.side === 'ally') for (const x of living(b, 'enemy')) if (x.mem.latch === seatOf(b, u)) delete x.mem.latch;
  if (u.side !== 'enemy' || !u.mob) return;
  // 마지막 형제까지 쓰러지면 뻗어 있던 형제들도 함께 진다
  if (traitOf(u)?.id === 'kin') for (const x of living(b, u.side)) if (traitOf(x)?.id === 'kin' && x.hp > 0) fall(b, ev, x);
  ripple(b, ev, u);
  // 불에 탄 것은 먹지도 일으키지도 못한다
  if (u.mem.scorched === b.round) u.mem.ashes = 1;
  const m = MOBS[u.mob];
  b.downs += 1;
  rouse(b, ROUSE.kill);
  if (splits(b, u)) halve(b, ev, u);
  if (u.mem.hollow) return;
  /** 하나로 뭉친 것은 둘을 쓰러뜨린 것으로 친다 */
  const count = 1 + (u.mem.lumps ?? 0);
  for (let i = 0; i < count; i++) b.slain.push(u.mob);
  if (b.yard) return;
  reclaim(b, ev, u);
  b.coins += int(b.rng, m.coins[0], m.coins[1]) * (1 + b.loop) * count;
  if (m.exp > 0) gainExp(b, ev, u, m.exp * (b.wish === 'exp' ? 1 + WISH.by : 1) * count);
}

/** 적을 쓰러뜨린 즉시 경험치가 들어온다. 레벨이 오르면 체력과 마력이 가득 찬다. 주인을 이긴 경험은 쓰러져 있던 사람도 얻는다 */
function gainExp(b: Battle, ev: BattleEvent[], from: Unit, base: number): void {
  for (const u of isBoss(from.mob) ? b.units.filter((x) => x.side === 'ally') : living(b, 'ally')) {
    const gap = from.level - u.level;
    const gain = Math.max(1, Math.round(base * Math.max(0.2, Math.min(1.6, 1 + gap * (gap >= 0 ? 0.12 : 0.16)))));
    u.exp += gain;
    while (u.exp >= EXP_PER_LEVEL) {
      u.exp -= EXP_PER_LEVEL;
      const known = knownSkills(u.cls!, u.level);
      u.level += 1;
      const g = b.growth[u.uid];
      if (!g) throw new Error(`성장에 필요한 정보가 없습니다: ${u.uid}`);
      const s = derive(g, u.level);
      Object.assign(u, { maxHp: s.maxHp, maxMp: s.maxMp, atk: wishedAtk(b, s.atk), def: s.def, spd: s.spd, hp: u.hp > 0 ? Math.max(u.hp, s.maxHp) : 0, mp: s.maxMp });
      ev.push({ t: 'level', uid: u.uid, level: u.level, hp: u.hp, maxHp: u.maxHp, mp: u.mp, maxMp: u.maxMp });
      ev.push({ t: 'log', text: `${u.name}, ${u.level}레벨이 되었다${u.hp > 0 ? '. 체력과 마력이 가득 찼다.' : ''}`, tone: 'gold' });
      for (const id of knownSkills(u.cls!, u.level)) {
        if (known.includes(id)) continue;
        if (u.slots.length < SLOTS) u.slots.push(id);
        ev.push({ t: 'learn', uid: u.uid, skill: id }, { t: 'log', text: `${u.name}, 새 기술을 배웠다: ${SKILLS[id].name}`, tone: 'gold' });
      }
    }
    ev.push({ t: 'exp', uid: u.uid, exp: u.exp, gain });
  }
}
