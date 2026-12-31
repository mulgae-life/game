import { HURT_LINES } from '../../data/lines';
import { SLICK_SKILL, STING_FULL, habitOf } from '../../data/craft';
import { CHARMS, charmOf, drivesOf, wears, type CharmDef } from '../../data/gear';
import { ITEMS, ITEM_IDS } from '../../data/items';
import type { Hands, RuleDef } from '../../data/kings';
import { MOBS, isBoss, numbTo, planted } from '../../data/mobs';
import { ARTS, SLOTS, type ArtDef } from '../../data/classes';
import { ELEMS, SKILLS, STANCES, STANCE_IDS } from '../../data/skills';
import { STATUSES, statusOf } from '../../data/status';
import { TRAITS } from '../../data/traits';
import { WISH } from '../../data/wishes';
import { jeon, josa, subject } from '../korean';
import { derive, knownSkills } from '../party';
import { chance, int, next, pick } from '../rng';
import type { Battle, BattleEvent, Edge, Elem, MobId, StanceId, StatusId, Tell, Unit, Wrap } from '../types';
import { aimable, around, bearer, besides, biterOf, buried, canAct, cleanse, clearStatus, dozes, foretold, freeLane, hangs, has, held, hitters, joins, letBe, living, mobUnit, proof, ratio, readAs, seated, seatOf, setStatus, sings, skillNo, spend, sting, traitOf, unitOf, weakest } from './state';
import { turnOf } from './turn';

// 피해와 회복, 쓰러짐과 성장

export const EXP_PER_LEVEL = 100;
/** 기세가 차는 양. 주인과 싸울 때는 더 빨리 끓어오른다 */
const ROUSE = { hit: 1.6, hurt: 1.8, brace: 1.6, kill: 4, boss: 1.8 };

export interface Hit {
  kind: 'hit' | 'skill';
  /** 방어도를 적용하지 않는다 */
  raw?: boolean;
  sure?: boolean;
  /** 치명타인지를 운에 맡기지 않을 때. 참이면 반드시 치명타이고, 거짓이면 나지 않는다 */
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
  /** 적 모두를 겨눈 기술. 바람막이와 긴 몸이 가려듣는다. 합격기에는 적지 않는다 */
  sweep?: boolean;
  /** 합격기에 함께 나선 짝이 달빛을 받고 있다 */
  lit?: boolean;
  /** 고치면서 덤으로 들어가거나 지난 턴에 부른 것. 이번 턴에 치는 수가 아니라, 읽히지도 않고 끼어든 것도 아니다 */
  bonus?: boolean;
  /** 둘이 함께 쓰는 합격기 */
  duo?: boolean;
  /** 앞줄을 한꺼번에 되받아 벤 것 */
  swath?: boolean;
  /** 지금 잡은 자세 대신 이 자세로 친 것으로 셈한다 */
  pose?: StanceId;
  /** 연타처럼 기본 공격을 잇는 기술로 친 것 */
  follows?: boolean;
  /** 필살기로 친 것. 준 피해에서 체력을 되찾지 못한다 */
  finisher?: boolean;
  /** 몇 번째 수인지(moveNo). 실제로 때릴 때는 적지 않으면 이번 턴에 고른 수다 */
  move?: number;
}

export const wishedAtk = (b: Battle, atk: number): number => (b.wish === 'atk' ? Math.round(atk * (1 + WISH.by)) : atk);

/** 이 성질의 기술이 듣는 정도. 1보다 크면 약점이다. 걸린 상태가 바꾸기도 한다 */
export function baneOf(u: Unit, elem: Elem | undefined): number {
  if (soaks(u, elem)) return 0;
  if (!elem) return 1;
  const bane = u.mob && MOBS[u.mob].bane;
  const born = (bane && bane[Math.min(u.form, bane.length - 1)]?.[elem]) ?? 1;
  return statusesOf(u).reduce((n, s) => n * (statusOf(s).bane?.[elem] ?? 1), born);
}

/** 번개를 먹어 치워 다치지 않는 적인지 */
export const soaks = (u: Unit, elem: Elem | undefined): boolean => elem === 'bolt' && traitOf(u)?.id === 'battery';

/** 일행이 함께 쌓는 기세. 곁에서 시끄럽게 굴면 차지 않는다 */
export function rouse(b: Battle, amount: number): void {
  if (living(b, 'enemy').some((u) => traitOf(u)?.id === 'din' && sings(u))) return;
  const pearl = living(b, 'ally').some((u) => wears(u, 'pearl')) ? CHARMS.pearl.by : 1;
  b.momentum = Math.max(0, Math.min(100, b.momentum + amount * pearl * (b.boss || b.yard?.lordly ? ROUSE.boss : 1)));
}

const CRIT = 1.5;
export const critRate = (u: Unit): number => (u.arts.includes('keeneye') ? ARTS.keeneye.by : CRIT);
/** 치명타가 보태는 몫까지 넣은 평균 배율 */
export const critMean = (u: Unit): number => 1 + (u.crit / 100) * (critRate(u) - 1);

/** 처음 오는 공격을 아직 피할 수 있는 날쌘 적인지. 한 번 피하면 그 턴과 다음 턴에는 숨이 차서 피하지 못한다 */
export const slips = (b: Battle, u: Unit): boolean => traitOf(u)?.id === 'nimble' && !winded(b, u) && !has(u, 'stun') && !has(u, 'frost');
/** 이번 턴에 처음 오는 공격을 곁의 적에게 알려 주려고 서 있는 망보기 */
export const sentry = (b: Battle, to: Unit): Unit | undefined =>
  to.side === 'enemy' && canAct(to) ? living(b, 'enemy').find((x) => traitOf(x)?.id === 'lookout' && x.mem.called !== b.round && canAct(x)) : undefined;
/** 이 사람이 치는 첫 공격을 그 적이 피하는지. 스스로 날쌔거나, 망보기가 알려 준다. 빗나가지 않게 하는 노리개를 단 사람은 놓치지 않는다 */
export const ducks = (b: Battle, from: Unit, to: Unit): boolean => !charmOf(from)?.trues && (slips(b, to) || (from.side === 'ally' && sentry(b, to) !== undefined));
/** 첫 공격을 피한다. 날쌘 적은 숨이 차고, 망보기는 이번 턴에 더 알리지 못한다 */
export function duck(b: Battle, ev: BattleEvent[], to: Unit): void {
  const by = slips(b, to) ? undefined : sentry(b, to);
  if (by) {
    by.mem.called = b.round;
    ev.push({ t: 'say', uid: by.uid, text: '온다!' });
  } else to.mem.slipped = b.round;
  const text = !by ? `${josa(to.name, '이', '가')} 날쌔게 피했다` : by.uid === to.uid ? `${josa(to.name, '이', '가')} 먼저 알아채고 피했다` : `${josa(by.name, '이', '가')} 알려 주어 ${josa(to.name, '이', '가')} 피했다`;
  ev.push({ t: 'miss', uid: to.uid }, { t: 'log', text, tone: 'plain' });
}
/** 신기루만 서 있어, 저만 겨눈 공격이 빗나가는 적인지. 제 차례가 오거나 굳으면 걷힌다 */
export const glimmers = (from: Unit, to: Unit): boolean => traitOf(to)?.id === 'mirage' && to.form === 1 && canAct(to) && !charmOf(from)?.trues;
/** 신기루만 친다. 때린 것도 걸린 것도 없다 */
export function whiff(ev: BattleEvent[], from: Unit, to: Unit): void {
  ev.push({ t: 'miss', uid: to.uid }, { t: 'log', text: `${from.name}, ${to.name}의 신기루를 쳤다`, tone: 'plain' });
}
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

/** 미꾸라지의 버릇이 적의 공격을 흘려 낼 확률. 기술은 덜 흘린다. 굳거나 느려지면 흘리지 못한다 */
export const slickOf = (u: Unit, kind: Hit['kind'] = 'hit'): number => (has(u, 'stun') || has(u, 'frost') ? 0 : habitOf(u, 'slick') * (kind === 'hit' ? 1 : SLICK_SKILL));
/** 이 사람이 치는 공격이 빗나갈 확률. 눈에 재가 들어가면 자주 빗나가고, 빗나가지 않게 하는 노리개도 있다 */
export const missOf = (from: Unit, to: Unit, kind: Hit['kind'] = 'skill'): number =>
  charmOf(from)?.trues ? 0 : Math.min(1, evadeOf(to) + (from.side !== to.side ? slickOf(to, kind) : 0) + (has(from, 'sooty') ? STATUSES.sooty.by : 0));

/** 이 자세로 맞을 때의 배율. 몸에 밴 재주가 더 막아 준다 */
export const braceOf = (to: Unit, pose: StanceId): number => {
  const take = to.arts.reduce((n, a) => {
    const { eases }: ArtDef = ARTS[a];
    return eases?.stance === pose ? n - eases.by : n;
  }, STANCES[pose].take);
  return pose === 'first' && charmOf(to)?.firm ? Math.min(take, 1) : take;
};

/** 맞는 자세가 바꾸는 배율. 뚫는 적 앞에서는 막아도 덜 다치지 않는다 */
const guarded = (b: Battle, from: Unit, to: Unit, h: Hit): number => {
  const take = h.pure ? 1 : braceOf(to, readAs(b, to.stance));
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

/** 싸우는 동안 성질이 더해 준 배율. 곁의 것이 쓰러지거나, 쓰러진 것을 먹거나, 하나로 뭉치거나, 녹아내리거나, 폭포를 다 오르거나, 불이 켜지거나, 공을 굴릴수록 세지고, 떼가 흩어지거나 태엽이 풀리면 약해진다. more는 앞으로 더 쓰러질 것으로 치는 수다 */
function temper(u: Unit, more = 0): number {
  const { cackle, feed, clump, melt, shoal, upstream, battery, unwind, rolling } = TRAITS;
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
    case 'unwind':
      return unwind.most - unwind.by * (u.mem.wound ?? 0);
    case 'rolling':
      return Math.min(rolling.most, 1 + rolling.by * (u.mem.rolled ?? 0));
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

/** 곁에 선 것들 때문에 더 아프게, 또는 덜 아프게 때리는 배율. 부하를 잃을 때마다 사나워지거나, 저마다의 규칙대로 세지는 왕도 있다. without은 없다고 칠 적이다 */
export function backing(b: Battle, u: Unit, without?: Unit): number {
  if (!u.mob) return 1;
  const grief = (MOBS[u.mob].mourns ?? 0) * ((u.mem.mourned ?? 0) + (without && without.uid !== u.uid ? 1 : 0));
  const near = living(b, u.side).filter((x) => x.uid !== u.uid && x.uid !== without?.uid);
  const swarm = traitOf(u)?.id === 'swarm' ? TRAITS.swarm.by * near.filter((x) => x.mob === u.mob).length : 0;
  const beside = (id: 'chief' | 'dread'): boolean => near.some((x) => traitOf(x)?.id === id);
  return (1 + swarm) * (1 + grief) * temper(u, without && without.uid !== u.uid ? 1 : 0) * (u.mem.louder ?? 1) * (beside('chief') ? 1 + TRAITS.chief.by : 1) * (beside('dread') ? 1 - TRAITS.dread.by : 1);
}

/** 곁에 선 것 덕분에 덜 다치는 몫. 부하가 가려 주는 왕과, 짝이 있는 적이 있다 */
const coverOf = (b: Battle, u: Unit): number => {
  const twin = traitOf(u)?.id === 'twin';
  const { cover = twin ? TRAITS.twin.by : 0 } = u.mob ? MOBS[u.mob] : {};
  return cover > 0 && living(b, u.side).some((x) => x.uid !== u.uid && (!twin || x.mob === u.mob)) ? cover : 0;
};

/** 이 자세로 내는 손의 번호. 손이 없는 자세면 -1이다 */
export const handNo = (d: Hands, pose: StanceId): number => d.hands.findIndex((h) => h.pose === pose);
/** mine으로 낸 손이 yours를 이기면 1, 지면 -1이다. 비기거나 한쪽이 내지 않았으면 0 */
export function beats(d: Hands, mine: number, yours: number): 1 | 0 | -1 {
  if (mine < 0 || yours < 0 || mine === yours) return 0;
  return (mine + 1) % d.hands.length === yours ? 1 : -1;
}
/** 가위바위보를 하는 왕이 이번 턴에 낸 손의 번호. 내지 않은 턴이면 -1이다 */
export const handOf = (b: Battle, u: Unit): number => (u.mem.handAt === b.round ? u.mem.hand! : -1);

/** 공을 기다리는 왕이 이 사람의 기술을 받아 물고 있는지. 한 번 문 명령은 끝날 때까지 듣지 않는다 */
export const munched = (b: Battle, from: Unit, to: Unit): boolean => to.mem.ball === b.round && to.mem.thrower === seatOf(b, from);
/** 되받아친 것도 덤으로 들어간 것도 아닌, 나서서 치는 공격인지 */
const strides = (h: Hit, pose: StanceId): boolean => !h.bonus && !(pose === 'counter' && h.kind === 'hit' && !h.follows);
/** 혼자 나서서 치는 공격인지 */
const forward = (h: Hit, pose: StanceId): boolean => strides(h, pose) && !h.duo;
/** 물고 돌아온 왕을 나서서 치는 첫 공격인지 */
const pets = (b: Battle, to: Unit, h: Hit, pose: StanceId): boolean => to.mem.back === b.round && to.mem.petted !== b.round && strides(h, pose);
/** 이번 턴에 from이 to보다 먼저 움직이는지. 이미 차례가 돌고 있으면 to의 차례가 지났는지만 본다 */
const outpaces = (b: Battle, from: Unit, to: Unit, h: Hit, pose: StanceId): boolean => {
  if (from.mem.passed === b.round) return to.mem.passed !== b.round;
  const skill = skillNo(h.move ?? 0);
  return turnOf(b, from, pose, skill && { kind: 'skill', skill }) > (to.mem.setOffAt === b.round ? to.mem.setOff! : turnOf(b, to, to.stance));
};
/** 앞서느냐 뒤서느냐에 따라, 곧 자세에 따라 피해가 달라지는 왕인지 */
export const paced = (b: Battle, to: Unit): boolean => to.mob === b.boss && MOBS[to.mob!]?.rule?.kind === 'race' && !to.mem.down;
/** 달리는 왕의 뒤에 있던 사람이 먼저 움직여 제치면서 치는지 */
const overtakes = (b: Battle, from: Unit, to: Unit, h: Hit, pose: StanceId): boolean => !to.mem.down && from.mem.fore !== 1 && forward(h, pose) && outpaces(b, from, to, h, pose);
/** 왕의 규칙이 이 공격에 매기는 배율. 가위바위보를 이기거나 졌거나, 공을 물고 돌아왔거나, 쥐를 제쳤거나, 떡을 맞춘 다음의 쿵일 때다 */
function ruled(b: Battle, from: Unit, to: Unit, h: Hit, pose: StanceId): number {
  const rule = to.mob && MOBS[to.mob].rule;
  if (!rule || from.side === to.side) return 1;
  if (rule.kind === 'fetch') return pets(b, to, h, pose) ? rule.soft : 1;
  if (rule.kind === 'race') return overtakes(b, from, to, h, pose) ? rule.passes : 1;
  if (rule.kind === 'beat') return from.mem.lift === b.round && forward(h, pose) ? rule.lifts : 1;
  if (rule.kind !== 'hands') return 1;
  const out = beats(rule, handNo(rule, pose), handOf(b, to));
  return out > 0 ? rule.wins : out < 0 ? rule.loses : 1;
}

/** 이번 턴에 다른 사람이 먼저 친 적인지 */
const joined = (b: Battle, from: Unit, to: Unit): boolean => b.landed.some((x) => x.to === to.uid && x.by !== from.uid);
/** 이번 턴에 누가 쳤는지 적어 둔다. mate는 합격기에 함께 나선 짝인지다 */
export function mark(b: Battle, from: Unit, to: Unit, bonus = false, mate = false): void {
  if (from.side !== to.side) b.landed.push({ by: from.uid, to: to.uid, bonus, ...(mate ? { mate } : {}) });
}
/** 몇 사람이 맹공으로 쳐야 돌절구가 엎어지는지. 서 있는 사람이 모자라면 그 수로 엎어진다 */
export const topplers = (b: Battle): number => Math.max(1, Math.min(TRAITS.tipover.hits, living(b, 'ally').length));
/** 이번 턴에 이 적을 맹공으로 친 사람들. 합격기는 자세와 상관없이 둘 다 센다 */
export const shovers = (b: Battle, x: Unit): string[] => hitters(b, x, true).filter((uid) => unitOf(b, uid).stance === 'assault' || b.went.some((w) => w.uid === uid && w.cmd.kind === 'combo'));
/** 엎어져 있는지 */
export const tipped = (b: Battle, x: Unit): boolean => (x.mem.tipped ?? 0) >= b.round;
/** 모두를 때리는 바람에 날려 가는 적인지. 날려 가지 않을 적이 곁에 있어야 한다 */
export const wafts = (b: Battle, from: Unit, to: Unit, h: Pick<Hit, 'sweep' | 'duo' | 'wide'>): boolean =>
  traitOf(to)?.id === 'waft' && from.side !== to.side && (h.sweep === true || (h.duo === true && h.wide === true)) && (has(to, 'under') || living(b, to.side).some((x) => traitOf(x)?.id !== 'waft' && !buried(x)));
/** 모두를 때릴 때 때리는 차례. 날려 갈 것이 먼저 날려 가야, 곁의 적이 같은 공격에 쓰러져도 맞지 않는다 */
export const airyFirst = (list: readonly Unit[]): Unit[] => [...list].sort((a, c) => Number(traitOf(c)?.id === 'waft') - Number(traitOf(a)?.id === 'waft'));
/** 바람에 날려 가 하려던 일을 잊고, 다음 턴이 끝날 때까지 돌아오지 못한다 */
export function blowAway(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (has(u, 'under')) return;
  Object.assign(u, { charging: null, plan: { kind: 'idle' }, tell: null });
  u.mem.rests = b.round + TRAITS.waft.turns;
  ev.push({ t: 'miss', uid: u.uid }, { t: 'log', text: `${josa(u.name, '이', '가')} 바람에 날려 갔다`, tone: 'plain' });
  setStatus(ev, u, 'under', TRAITS.waft.turns);
}

/** 이번 턴에 from 말고 이 적을 친 사람의 수. 합격기는 둘이 나서도 하나다 */
export const kicks = (b: Battle, from: Unit | null, to: Unit): number => new Set(b.landed.filter((x) => x.to === to.uid && x.by !== from?.uid && !x.mate).map((x) => x.by)).size;

/** 우리가 적을 한 대 칠 때마다 맨 앞의 종이학이 작은 학을 하나 접는다. 굳으면 접지 못한다 */
export function fold(b: Battle): void {
  const u = living(b, 'enemy').find((x) => traitOf(x)?.id === 'wish' && canAct(x));
  if (u) u.mem.folds = (u.mem.folds ?? 0) + 1;
}

/** 편을 드는 왕에게 이 사람이 치는 것이 듣는 몫. 제 편이 된 줄의 것은 덜 듣는다 */
export const favored = (from: Unit, to: Unit): number => (from.row === to.mem.friend ? to.mem.favor! : 1);
/** 한 번 맞아 이미 익숙해진 수인지. calm은 규칙을 빼고 셈하라는 표시다 */
export const used = (to: Unit, move = 0): boolean => move > 0 && to.mem[`knows${move}`] === 1 && !to.mem.calm;
/** 서서 맞바람을 일으키는 적이 있어, 멀리서 치는 것이 덜 듣는지 */
const gusty = (b: Battle, from: Unit, h: Hit): boolean => from.side === 'ally' && !close(h) && !h.duo && living(b, 'enemy').some((x) => traitOf(x)?.id === 'headwind' && canAct(x));
/** 이렇게 치는 것이 그림이나, 고집을 부리는 적이나, 익숙해진 적이나, 납작한 딱지나, 편을 든 왕에게 듣는 몫. 맞바람이 불면 멀리서 치는 것이 덜 듣는다. 1보다 작으면 잘 듣지 않는다 */
const dulled = (b: Battle, from: Unit, to: Unit, h: Hit, pose: StanceId = h.pose ?? from.stance): number => {
  const trait = traitOf(to)?.id;
  const { paper, stubborn, adapt, flip, headwind } = TRAITS;
  const worn = trait === 'paper' && !h.elem ? paper.by : trait === 'stubborn' && to.mem.knew === seatOf(b, from) ? stubborn.by : trait === 'adapt' && used(to, h.move) ? adapt.by : trait === 'flip' ? flip.by : 1;
  return worn * favored(from, to) * (gusty(b, from, h) ? headwind.by : 1) * tempted(b, from, to, h, pose) * ruled(b, from, to, h, pose);
};
/** 어둠을 비추는 성질인지 */
const bright = (elem: Elem | undefined): boolean => elem === 'fire' || elem === 'bolt';
/** 우리가 불이나 번개를 써서 그늘에 숨은 것들이 드러난다. 그 턴 동안이다 */
export function brighten(b: Battle, ev: BattleEvent[], from: Unit, elem: Elem | undefined): void {
  if (from.side !== 'ally' || !bright(elem)) return;
  for (const x of living(b, 'enemy')) {
    if (traitOf(x)?.id !== 'dusky' || x.mem.lit === b.round) continue;
    x.mem.lit = b.round;
    reform(ev, x, 1);
  }
}
/** 우리의 자세나, 치는 폭이나, 이번 턴의 형편에 따라 더 듣거나 덜 듣는 몫. 연은 맹공인 사람마다, 긴 몸은 모두를 때리는 기술에, 딸꾹질하거나 헛디딘 것은 그 턴에, 제기는 먼저 친 사람이 많을수록, 바람개비는 등 뒤에서 더 다친다. 그늘에 숨은 것은 비추기 전에는 덜 다친다 */
const tempted = (b: Battle, from: Unit, to: Unit, h: Hit, pose: StanceId): number => {
  const { tug, windguard, hiccup, long, dice, toss, juggle, dusky, vane, leaky, tipover } = TRAITS;
  const shut = from.side === 'ally' && h.sweep && living(b, 'enemy').some((x) => traitOf(x)?.id === 'windguard' && canAct(x)) ? windguard.by : 1;
  const own = ((): number => {
    switch (traitOf(to)?.id) {
      case 'tug':
        return 1 + tug.by * living(b, 'ally').filter((x) => (x.uid === from.uid && !h.bonus ? pose : x.stance) === 'assault').length;
      case 'hiccup':
        return to.mem.hic === b.round ? hiccup.by : 1;
      case 'long':
        return h.sweep ? long.by : 1;
      case 'dice':
        return to.mem.eye === 1 && to.mem.eyeAt === b.round ? dice.most : 1;
      case 'toss':
        return to.form === 1 ? toss.by : 1;
      case 'juggle':
        return Math.min(juggle.most, 1 + juggle.by * kicks(b, from, to));
      case 'dusky':
        return to.mem.lit === b.round || bright(h.elem) ? 1 : dusky.by;
      case 'leaky':
        return leaky.by;
      case 'tipover':
        return (h.bonus || !(pose === 'assault' || h.duo)) && !tipped(b, to) ? tipover.by : 1;
      case 'vane':
        // 둘이 함께 치면 한 사람은 등 뒤로 돈다
        return h.duo || from.row !== to.mem.side ? vane.by : 1;
      default:
        return 1;
    }
  })();
  return own * shut;
};
/** 다음 모습으로 둔갑할 때까지 깎을 수 있는 체력. 둔갑하지 않는 적이면 끝이 없다 */
export const roomOf = (u: Unit): number => (u.mem.brink ? Math.max(0, u.hp - u.mem.brink) : Infinity);
/** 떼로 뭉친 것이 한 대에 깎이는 끝. 하나만 겨누면 한 번에 조금씩만 흩어진다 */
const clump = (to: Unit, h: Hit): number => (traitOf(to)?.id === 'shoal' && !h.wide && !h.drain ? Math.round(to.maxHp * TRAITS.shoal.by) : Infinity);

function edgeOf(b: Battle, from: Unit, to: Unit, h: Hit): Edge | undefined {
  if (has(to, 'broken')) return 'broken';
  if (honorOf(b, from, to, h) > 1) return 'rival';
  const bane = baneOf(to, h.elem) * dulled(b, from, to, h);
  if (bane > 1 || unmasks(from, to)) return 'weak';
  if (to.mem.shell) return 'shell';
  if (coverOf(b, to) > 0) return 'cover';
  if (bane < 1) return 'dull';
  return readAs(b, to.stance) === 'guard' && guarded(b, from, to, h) < 1 ? 'guard' : undefined;
}

/** 등딱지에 튕길 만큼 약한 공격인지. 무너져 있으면 튕겨 내지 못한다 */
export const bounces = (to: Unit, amount: number, h: Pick<Hit, 'drain'> = {}): boolean => traitOf(to)?.id === 'thick' && !h.drain && !has(to, 'broken') && amount < to.maxHp * TRAITS.thick.by;
/** 딱지를 뒤집어 쓰러뜨릴 만큼 센 한 방인지. amount는 납작해서 덜 다친 뒤의 피해다 */
export const flips = (to: Unit, amount: number, h: Pick<Hit, 'drain'> = {}): boolean => traitOf(to)?.id === 'flip' && !h.drain && amount >= to.maxHp * TRAITS.flip.at;
/** 숫자가 넘쳐 도로 가득 찰 만큼 센 한 방인지 */
export const swells = (to: Unit, amount: number, h: Pick<Hit, 'drain'> = {}): boolean => traitOf(to)?.id === 'overflow' && !h.drain && !to.spent.includes('overflow') && amount > to.hp * TRAITS.overflow.by;
/** 숫자가 넘쳐 체력이 가득 찬다. 전투마다 한 번이다 */
export function spill(ev: BattleEvent[], u: Unit): void {
  if (!spend(u, 'overflow')) return;
  ev.push({ t: 'quirk', uid: u.uid, trait: 'overflow' }, { t: 'log', text: `${u.name}, 숫자가 넘쳐 체력이 가득 찼다!`, tone: 'bad' });
  mend(ev, u, u.maxHp - u.hp, { by: u.uid });
}

/** 고친 내역이 바꿔 놓은 배율 */
function lawful(b: Battle, from: Unit, h: Hit): number {
  const { law } = b;
  if (law?.id === 'basic') return h.kind === 'hit' ? law.up : law.down;
  if (law?.id !== 'job' || !from.cls) return 1;
  return from.cls === law.gains ? law.up : from.cls === law.loses ? law.down : 1;
}
/** 우리 가운데 맨 나중에 움직이는 사람인지. 제 차례를 이미 보낸 사람과 움직이지 못하는 사람은 기다리지 않는다 */
const trailing = (b: Battle, u: Unit): boolean => living(b, u.side).every((x) => x.uid === u.uid || x.mem.acted === b.round || x.mem.passed === b.round || !canAct(x));
/** 이 싸움에서 처음 쓰는 기술을 더 아프게 하는 노리개의 배율. 몇 번째 수인지로 가린다 */
export const novelty = (from: Unit, move = 0): number => (skillNo(move) && !from.mem[`tried${move}`] ? 1 + (charmOf(from)?.novel ?? 0) : 1);

const ELEM_NOS = Object.keys(ELEMS) as Elem[];
/** 피해 주문의 속성마다 매긴 번호. 속성이 없는 것도 한 갈래로 친다 */
export const gustNo = (elem: Elem | undefined): number => (elem ? ELEM_NOS.indexOf(elem) + 2 : 1);
/** 바로 앞의 피해 주문과 속성이 다르면 더 세지는 배율 */
export const gusted = (from: Unit, elem: Elem | undefined): number => (from.arts.includes('gustcall') && from.mem.gust && from.mem.gust !== gustNo(elem) ? 1 + ARTS.gustcall.by : 1);

/** 새벽을 맞은 턴의 기술에 곱하는 배율 */
export const dawned = (from: Unit): number => (from.mem.dawn ? 1 + ARTS.daybreak.by : 1);
/** 이번 턴에 이 적이 나 말고 다른 우리 편을 이미 때렸는지 */
export const bullied = (b: Battle, me: Unit, f: Unit): boolean => b.landed.some((x) => x.by === f.uid && x.to !== me.uid);

/** 지난 턴에 나를 때린 적인지. 잊지 않는 눈을 받은 사람만 새겨 둔다 */
const wronged = (b: Battle, me: Unit, f: Unit): boolean => me.mem[`wrong:${seatOf(b, f)}`] === b.round - 1;
/** 바로 앞에 나선 동료가 치지 않는 일로 박자를 넘겨주었는지 */
const cued = (b: Battle, me: Unit): boolean => b.prior !== null && b.prior.uid !== me.uid && unitOf(b, b.prior.uid).mem.cue === b.round;

/** 다칠수록 사나워지는 버릇의 배율 */
const stung = (u: Unit): number => 1 + habitOf(u, 'sting') * Math.min(1, Math.max(0, 1 - (u.mem.since ?? u.hp) / u.maxHp) / (1 - STING_FULL));
/** 한 가지 일을 하는 동안 그 배율을 시작할 때의 체력으로 붙들어 둔다. 막 건 체력이나 치면서 되찾은 체력 때문에 뒤에 맞는 적의 피해가 달라지지 않는다 */
export function steadily<T>(u: Unit, act: () => T): T {
  if (habitOf(u, 'sting') === 0 || u.mem.since !== undefined) return act();
  u.mem.since = u.hp;
  const done = act();
  delete u.mem.since;
  return done;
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

/** 기술에 실리는 힘의 배율. 끈이 풀리면 노리개가 더해 주던 몫이 빠진다 */
const driven = (u: Unit): number => 1 + u.power / 100 - (has(u, 'unstrung') ? drivesOf([u.charm, ...(u.strung ?? [])]) : 0);
/** 턴마다 입히는 피해. 거는 사람의 힘은 걸 때 굳고, 맞는 쪽의 형편은 다칠 때마다 본다 */
export const lasting = (from: Unit, base: number): number => base * driven(from) * dealsOf(from);
export const smart = (to: Unit, s: 'burn' | 'poison', amount: number): number => (numbTo(to.mob, s) ? 0 : amount * takesOf(to) * baneOf(to, s === 'burn' ? 'fire' : 'venom'));

/** 턴이 끝날 때 화상이나 독으로 입는 피해 */
export const tickOf = (u: Unit, s: 'burn' | 'poison'): number => smart(u, s, u.sting[s] ?? 0);
/** 준 피해에서 체력으로 되찾는 몫. given은 막 걸려는 상태다 */
export const backOf = (u: Unit, given?: StatusId): number => u.leech / 100 + (given === 'vamp' || has(u, 'vamp') ? STATUSES.vamp.by : 0);

/** 우리 편이 둘 이상 서서 모두 이 자세를 잡았는지. 무리 지어 싸울 때 세지는 노리개가 본다 */
export const inStep = (b: Battle, u: Unit, pose: StanceId): boolean => {
  const pack = living(b, u.side).filter((x) => x.uid !== u.uid);
  return pack.length > 0 && pack.every((x) => x.stance === pose);
};

/** 이 자세로 받으면 경고를 띄운 적의 기술 한 대가 넘지 못하는 피해. 그런 자세가 아니면 끝이 없다 */
export const mostOf = (b: Battle, to: Unit, pose: StanceId = to.stance): number => Math.floor(to.maxHp * (STANCES[readAs(b, pose)].holds ?? Infinity));
/** 이번 한 대에 걸리는 한계. 미룬 몫까지 더한 값이 넘지 않게 한다. 막는 것을 뚫는 적에게는 듣지 않는다 */
const holdOf = (b: Battle, from: Unit, to: Unit, h: Hit): number =>
  from.mem.warned === b.round && to.side === 'ally' && h.kind === 'skill' && !h.bonus && !pierces(from)
    ? mostOf(b, to) * (1 - (charmOf(to)?.defers ?? 0))
    : Infinity;
/** 운(±7%)과 치명타를 뺀 피해량. pose는 아직 잡지 않은 자세로 미리 셈할 때 준다. 수비의 한계는 치기 바로 앞에 씌운다 */
export function plainDamage(b: Battle, from: Unit, to: Unit, base: number, h: Hit, pose: StanceId = h.pose ?? from.stance): number {
  const charm = charmOf(from);
  let amount = base * STANCES[readAs(b, pose)].deal * guarded(b, from, to, h) * lawful(b, from, h);
  if (!h.raw) amount *= pierceThrough(from, to.def);
  if (h.kind === 'skill') amount *= driven(from);
  amount *= dealsOf(from) * takesOf(to) * stung(from);
  if (wears(to, 'ironscale')) amount *= 1 - CHARMS.ironscale.by;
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
  if (charm?.winds) amount *= 1 + Math.max(0, charm.winds.by - charm.winds.ebbs * (b.round - 1));
  if (charm?.trails && !h.bonus && trailing(b, from)) amount *= 1 + charm.trails;
  if (charm?.bides && !h.bonus && from.mem.warm) amount *= 1 + charm.bides;
  if (charm?.bold && isBoss(to.mob)) amount *= 1 + charm.bold;
  if (charm?.mauls && has(to, 'broken')) amount *= 1 + charm.mauls;
  amount *= novelty(from, h.move);
  if (h.kind === 'skill' && !h.bonus && !h.duo) amount *= gusted(from, h.elem);
  // 달려온 기세는 나서서 친 그 한 번에만 실린다
  if (from.arts.includes('gallop') && pose === 'first' && from.mem.ran && !h.bonus && !h.duo) amount *= 1 + ARTS.gallop.by;
  if (from.arts.includes('skipthree') && pose === 'first' && !h.bonus && !h.duo) amount *= 1 + ARTS.skipthree.firsts;
  if (from.arts.includes('loyal') && !h.bonus && !h.duo && bullied(b, from, to)) amount *= 1 + ARTS.loyal.by;
  if (h.kind === 'skill' && !h.bonus && !h.duo) amount *= dawned(from);
  if (from.arts.includes('longeye') && !h.bonus && !h.duo && wronged(b, from, to)) amount *= 1 + ARTS.longeye.by;
  if (from.side === 'ally' && forward(h, pose) && cued(b, from)) amount *= 1 + ARTS.offbeat.by;
  if (to.side === 'ally' && from.side !== to.side && living(b, 'ally').some((x) => x.uid !== to.uid && x.arts.includes('fleece') && x.stance === 'guard' && !held(x))) amount *= 1 - ARTS.fleece.by;
  if (charm?.spans && close(h) && to.row === 1 && living(b, to.side).some((x) => x.row === 0)) amount *= 1 - charm.spans;
  // 달이 떠 있는 동안에는 빛이 든 사람만 또렷이 보고 친다
  if (to.mem.dim) amount *= has(from, 'moonlit') || h.lit ? to.mem.bright! : to.mem.dim;
  if (traitOf(from)?.id === 'hunter' && ratio(to) < TRAITS.hunter.at) amount *= 1 + TRAITS.hunter.by;
  if (traitOf(from)?.id === 'moonpick' && to.hp >= to.maxHp) amount *= TRAITS.moonpick.by;
  if (traitOf(from)?.id === 'probe' && to.stance === 'normal') amount *= TRAITS.probe.by;
  // 하는 일에 따라 빈틈이 커지거나 줄어드는 왕이 있다
  if (to.mem.soft) amount *= to.mem.soft;
  // 입고 있는 털은 빈틈과 달리 다음 턴에도 남는다
  if (to.mem.padded) amount *= to.mem.padded;
  if (unmasks(from, to)) amount *= 1.5;
  if (to.mem.shell) amount *= bored(from, TRAITS.shell.by);
  return Math.min(clump(to, h), amount * backing(b, from) * clung(b, from, to) * (1 - coverOf(b, to)) * baneOf(to, h.elem) * dulled(b, from, to, h, pose) * honorOf(b, from, to, h));
}

/** 덧씌운 껍데기에 매긴 번호와, 벗겨질 때 적는 말 */
const WRAPS: Record<Wrap, { no: number; peels: (name: string) => string }> = {
  silk: { no: 1, peels: (name) => `${josa(name, '을', '를')} 감싼 실이 벗겨졌다` },
  scrap: { no: 2, peels: (name) => `${name}에게 붙은 부품이 떨어졌다` },
};
/** 제 것이 아니라 덧씌워진 껍데기. 다 벗겨져도 무너지지 않는다 */
export const wrapOf = (u: Unit): Wrap | undefined => (Object.keys(WRAPS) as Wrap[]).find((w) => WRAPS[w].no === u.mem.wrap);
/** 이만큼의 수를 막아 주는 껍데기를 덧씌운다 */
export function enwrap(ev: BattleEvent[], u: Unit, wrap: Wrap, hits: number): void {
  Object.assign(u.mem, { shell: hits, wrap: WRAPS[wrap].no });
  ev.push({ t: 'shell', uid: u.uid, left: hits, wrap });
}

/** 껍데기가 한 겹 깎인다. 제 껍데기가 다 깨진 적은 그 턴 동안 무너진다 */
export function crack(ev: BattleEvent[], u: Unit): void {
  if (!u.mem.shell) return;
  const wrap = wrapOf(u);
  u.mem.shell -= 1;
  ev.push({ t: 'shell', uid: u.uid, left: u.mem.shell, ...(wrap ? { wrap } : {}) });
  if (traitOf(u)?.id === 'peel' && !wrap) reform(ev, u, Math.min(PEELS, TRAITS.peel.hits - u.mem.shell));
  if (u.mem.shell > 0) return;
  if (!u.mob) {
    delete u.mem.wrap;
    return;
  }
  if (wrap) {
    delete u.mem.wrap;
    ev.push({ t: 'log', text: WRAPS[wrap].peels(u.name), tone: 'good' });
    return;
  }
  ev.push({ t: 'log', text: traitOf(u)?.id === 'peel' ? `${u.name}의 껍질이 다 벗겨졌다!` : `${u.name}의 껍데기가 깨졌다!`, tone: 'good' });
  // 집을 바꿔 가며 쓰는 것은 새 집을 주울 때까지 맨몸이다
  if (traitOf(u)?.id === 'rehome') {
    u.mem.left = TRAITS.rehome.turns + 1;
    reform(ev, u, 1);
  }
  setStatus(ev, u, 'broken', 0);
}

/** 껍질이 벗겨지며 모습이 바뀌는 수 */
const PEELS = 2;

/** 겹겹이 싸인 것을 가까이서 벗긴 사람은 눈물이 난다. 앞이 흐려지는 것은 이어 치던 것을 마친 뒤다 */
export function sniff(from: Unit, to: Unit): void {
  if (from.hp > 0 && traitOf(to)?.id === 'peel' && to.mem.shell && !wrapOf(to) && !proof(from, 'sooty')) from.mem.tears = 1;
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
/** 맞고도 서 있는 적이 그 자리에서 달라지는 것. 자리를 옮기려 하고, 누가 무슨 수로 때렸는지 새겨 두고, 짓던 밥을 거르고, 물고 있던 사람을 놓고, 다리가 떨어지고, 전구가 나가고, 눌렸다가 튕길 채비를 한다. near는 다가가서 때린 것인지다 */
export function flinch(b: Battle, ev: BattleEvent[], from: Unit, to: Unit, dealt: number, { duo = false, elem, move = 0, near = false }: Pick<Hit, 'duo' | 'elem' | 'move' | 'near'> = {}): void {
  const id = traitOf(to)?.id;
  if (id === 'spring' && near && from.side !== to.side) to.mem.coiled = 1;
  if (id === 'kickback' && near && from.side !== to.side && to.mem.acted === b.round) to.mem.kicked = 1;
  if (id === 'glide') to.mem.glided = 1;
  if (id === 'stubborn' && from.side !== to.side) to.mem.met = seatOf(b, from);
  if (id === 'adapt') to.mem.met = move;
  if (id === 'sworn' && from.side !== to.side) resolve(b, to, from);
  if (id === 'savory' && elem === 'fire') to.mem.smells = b.round;
  if (id === 'dough' && from.side !== to.side) Object.assign(to.mem, { tug: (to.mem.tugAt === b.round ? to.mem.tug! : 0) | (near ? 1 : 2), tugAt: b.round });
  if (id === 'boomerang' && to.mem.flown === b.round) {
    delete to.mem.flown;
    to.tell = null;
    ev.push({ t: 'log', text: `${josa(to.name, '이', '가')} 맞고 떨어졌다. 돌아오지 못한다.`, tone: 'good' });
  }
  if (id === 'charger' && elem === 'bolt') dim(ev, to);
  if (id === 'cook' && !to.mem.seen) {
    to.mem.seen = 1;
    ev.push({ t: 'log', text: `${josa(to.name, '이', '가')} 들켜서 밥상을 거두었다`, tone: 'bad' });
  }
  // 물린 사람이 혼자 뿌리치지는 못한다
  if (id === 'grip' && (duo || biterOf(b, from)?.uid !== to.uid) && dealt >= to.maxHp * TRAITS.grip.at) unclench(b, ev, to);
  dwindle(ev, to, true);
}

/** 끝장을 보려는 것이 방금 저를 때린 사람을 새겨 두고, 이번 턴에 노리던 사람도 바꾼다 */
function resolve(b: Battle, u: Unit, foe: Unit): void {
  // 길동무는 싸움터에 자리가 없다
  if (seatOf(b, foe) === 0) return;
  u.mem.sworn = seatOf(b, foe);
  if (u.plan?.kind !== 'attack' && u.plan?.kind !== 'skill') return;
  u.plan.target = foe.uid;
  if (u.mem.acted !== b.round) u.tell = { ...VOW, target: foe.uid };
}
/** 끝장을 보려는 것이 머리 위에 띄우는 말 */
export const VOW: Tell = { text: '끝장을 보려 한다', tone: 'warn' };

/** 번개를 맞아 전구가 나간다. 이번 턴의 남은 동안과, 그 뒤로 적힌 턴만큼이다 */
function dim(ev: BattleEvent[], u: Unit): void {
  u.mem.left = TRAITS.charger.turns + 1;
  if (u.form === 1) return;
  reform(ev, u, 1);
  ev.push({ t: 'log', text: `${u.name}, 필라멘트가 끊겨 깜깜해졌다`, tone: 'good' });
}

/** 물고 있던 사람을 놓는다 */
export function unclench(b: Battle, ev: BattleEvent[], u: Unit): void {
  for (const x of living(b, 'ally')) if (has(x, 'bitten') && u.uid === `e${x.mem.biter}`) clearStatus(b, ev, x, 'bitten');
}

/** 한 대를 이만큼 맞고 난 모습. 껍데기가 깎이고, 숫자가 넘치면 체력이 가득 차고, 뒤집히면 쓰러진다 */
export function worn(u: Unit, dealt: number): Unit {
  if (swells(u, dealt)) return { ...u, hp: u.maxHp, spent: [...u.spent, 'overflow'] };
  if (dealt <= 0 || bounces(u, dealt)) return u;
  const { shell = 0 } = u.mem;
  const next = { ...u, hp: flips(u, dealt * SURE) ? 0 : Math.max(0, u.hp - dealt) };
  // 매달려 있던 것은 떨어져 무너진다
  if (hangs(u)) return { ...next, form: 1, stance: 'normal', status: { ...u.status, broken: 1 } };
  if (shell === 0) return next;
  return { ...next, mem: { ...u.mem, shell: shell - 1 }, ...(shell === 1 && u.mob && !wrapOf(u) ? { stance: 'normal', status: { ...u.status, broken: 1 } } : {}) };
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

/** 켜진 등에 맨손을 대면 저릴 사람인지. 한 번 저리면 한동안은 다시 저리지 않는다 */
export const jolts = (u: Unit, to: Unit): boolean => traitOf(to)?.id === 'battery' && to.form === 1 && !has(u, 'vajra') && !has(u, 'steady');
function jolt(ev: BattleEvent[], u: Unit): void {
  ev.push({ t: 'log', text: `${u.name}, 손끝까지 저려 온다`, tone: 'bad' });
  setStatus(ev, u, 'stun', TRAITS.battery.turns);
  u.status.steady = TRAITS.battery.turns + 3;
}

/** 때린 쪽에게 되돌려 준 피해. 한 박자 늦게 아파하거나 숫자가 넘치는 적은 이것에도 그대로다. kills가 거짓이면 이것만으로 쓰러지지는 않는다 */
function repel(b: Battle, ev: BattleEvent[], to: Unit, amount: number, kills: boolean, by: Unit): void {
  const whole = Math.round(amount);
  if (swells(to, whole)) return spill(ev, to);
  if (traitOf(to)?.id !== 'late') return lose(b, ev, to, amount, 'hit', kills, by);
  const put = kills ? whole : Math.min(whole, to.hp - 1);
  if (put <= 0) return;
  to.mem.put = (to.mem.put ?? 0) + put;
  ev.push({ t: 'damage', uid: to.uid, amount: put, hp: to.hp, kind: 'hit', edge: 'late' });
}

/** 가까이서 쳐서 깎은 체력만큼 가시에 찔리거나, 옻이 오르거나, 불이 옮거나, 펄을 뒤집어쓰거나, 저린다. 가시에 찔리는 것만으로 쓰러지지는 않는다 */
export function recoil(b: Battle, ev: BattleEvent[], from: Unit, to: Unit, dealt: number): void {
  const back = dealt * pricks(to);
  if (from.hp <= 0) return;
  if (back > 0) {
    if (has(from, 'vajra')) ev.push({ t: 'block', uid: from.uid });
    else repel(b, ev, from, back, false, to);
  }
  const trait = traitOf(to)?.id;
  if (trait === 'rash') itch(ev, from);
  // 지난 턴에 뒤집어쓴 것이 이번 턴에 마르므로, 또 때리면 또 뒤집어쓴다
  if (trait === 'mire' && !has(from, 'vajra') && (from.status.frost ?? 0) <= TRAITS.mire.turns) setStatus(ev, from, 'frost', TRAITS.mire.turns);
  if (jolts(from, to)) jolt(ev, from);
  if (trait === 'cozy' && !has(from, 'vajra')) setStatus(ev, from, 'drowsy', TRAITS.cozy.turns);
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
  if (trait?.id === 'aloof' && dozes(u)) {
    u.mem.stirred = 1;
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${trait.wakes}`, tone: 'bad' });
    reform(ev, u, 1);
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

/** 운이 가장 나쁠 때 들어가는 몫. 이만큼으로도 되면 확실히 된다 */
export const SURE = 0.93;

export function hurt(b: Battle, ev: BattleEvent[], from: Unit, to: Unit, base: number, how: Hit): number {
  if (to.hp <= 0 || to.gone || buried(to) || held(to)) return 0;
  const h: Hit = { ...how, move: how.bonus || how.duo ? 0 : (how.move ?? from.mem.move ?? 0) };
  if (has(to, 'vajra')) {
    ev.push({ t: 'block', uid: to.uid });
    return 0;
  }
  if (!h.bonus && !h.duo && h.kind === 'skill' && munched(b, from, to)) return 0;
  brighten(b, ev, from, h.elem);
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
  if (wafts(b, from, to, h)) {
    blowAway(b, ev, to);
    return 0;
  }
  face(b, from, to, h);
  if (!h.bonus && skims(from, to)) {
    ev.push({ t: 'miss', uid: to.uid }, { t: 'log', text: `${josa(to.name, '이', '가')} 물결에 밀려 비껴 섰다`, tone: 'plain' });
    return 0;
  }
  if (!h.wide && glimmers(from, to)) {
    whiff(ev, from, to);
    return 0;
  }
  if (!h.wide && ducks(b, from, to)) {
    duck(b, ev, to);
    return 0;
  }
  if (!h.sure && chance(b.rng, missOf(from, to, h.kind))) {
    ev.push({ t: 'miss', uid: to.uid });
    return 0;
  }
  const crit = h.crit ?? chance(b.rng, from.crit / 100);
  const luck = SURE + 0.14 * next(b.rng);
  const sharp = crit ? critRate(from) : 1;
  let dealt = h.drain ? to.hp : Math.min(roomOf(to), clump(to, h), Math.floor(holdOf(b, from, to, h)), Math.max(1, Math.round(plainDamage(b, from, to, base, h) * luck * sharp)));
  if (bounces(to, dealt, h)) {
    ev.push({ t: 'block', uid: to.uid, thick: true });
    return 0;
  }
  if (swells(to, dealt, h)) {
    spill(ev, to);
    return 0;
  }
  const flipped = flips(to, dealt, h);
  if (flipped) dealt = Math.max(dealt, to.hp);
  const edge = h.drain || flipped ? undefined : edgeOf(b, from, to, h);
  /** 한 박자 늦게 아파하는 적은 맞은 만큼을 미뤄 두고 멀쩡히 서 있다 */
  const late = traitOf(to)?.id === 'late' && !h.drain;
  const fatal = (): boolean => !late && dealt >= to.hp;
  const laid = fatal() && sprawls(b, to);
  const lit = !laid && fatal() && watched(b, to);
  if (lit) {
    if (to.hp === 1) {
      ev.push({ t: 'block', uid: to.uid, lit });
      return 0;
    }
    dealt = to.hp - 1;
  }
  /** 맞고 버티거나 뒤집힌 뒤에 벌어지는 일 */
  const bore: BattleEvent[] = flipped ? [{ t: 'quirk', uid: to.uid, trait: 'flip' }, { t: 'log', text: `${josa(to.name, '이', '가')} 홀랑 뒤집혔다!`, tone: 'good' }] : [];
  // 산삼 잎은 건드리기만 해도 일이 벌어지므로 쓰러지지 않는다
  if (laid || (fatal() && traitOf(to)?.id === 'bait')) dealt = to.hp - 1;
  else if (fatal()) {
    if (wears(to, 'gat') && spend(to, 'gat')) {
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
  const cut = late ? 0 : Math.min(to.hp, dealt);
  /** 맞을 때 걸려 있던 것. 쓰러지면 모두 지워진다 */
  const { favor, unstrung } = to.status;
  to.hp -= cut;
  bruise(to, dealt, from, dealt / favored(from, to));
  const { defers = 0 } = charmOf(to) ?? {};
  const { lags = 0 } = charmOf(from) ?? {};
  // 다음 턴이 끝날 때 돌아올 몫
  const put = (late ? dealt : 0) + (from.side !== to.side ? dealt * lags : 0) + Math.floor((dealt * defers) / (1 - defers));
  if (put > 0) to.mem.put = (to.mem.put ?? 0) + put;
  // 1만 남은 채 또 버티면 깎인 것이 없다
  ev.push(dealt === 0 ? { t: 'block', uid: to.uid } : { t: 'damage', uid: to.uid, amount: dealt, hp: to.hp, crit, kind: h.kind, ...(lit ? { edge: 'lit' } : late ? { edge: 'late' } : edge ? { edge } : {}) }, ...bore);
  if (h.elem === 'fire') to.mem.scorched = b.round;
  expose(ev, to);
  mark(b, from, to, h.bonus);
  if (from.side === 'ally' && to.side === 'enemy') fold(b);
  if (unmasks(from, to)) to.mem.faced = (to.mem.faced ?? 0) + 1;
  if (from.arts.includes('cudchew') && h.kind === 'skill' && !h.bonus && !h.duo) chew(b, from, to, dealt);
  if (from.side !== to.side) {
    rouse(b, from.side === 'ally' ? ROUSE.hit : ROUSE.hurt + (readAs(b, to.stance) === 'guard' ? ROUSE.brace : 0));
  }
  const back = h.finisher ? 0 : backOf(from);
  if (back > 0 && from.hp > 0) mend(ev, from, dealt * back, { from: to.uid });
  const { pipes = 0 } = charmOf(from) ?? {};
  const low = pipes > 0 && from.hp > 0 ? weakest(besides(b, from)) : null;
  if (low) mend(ev, low, dealt * pipes, { by: from.uid });
  if (close(h) && from.side !== to.side) recoil(b, ev, from, to, cut);
  if (close(h) && from.side !== to.side) sniff(from, to);
  if (cut > 0 && from.side !== to.side) snag(b, ev, to, cut);
  if (traitOf(to)?.id === 'chime' && from.side !== to.side && from.hp > 0 && from.mp < from.maxMp) refill(ev, from, from.maxMp * TRAITS.chime.by, to.uid);
  if (laid) sprawl(b, ev, to);
  else if (to.hp === 0) {
    rob(from, to);
    fall(b, ev, to);
    if (traitOf(to)?.id === 'shards' && from.side === 'ally') to.mem.broke = seatOf(b, from);
    if (close(h)) pop(b, ev, to, from);
    if (!h.wide) carry(b, ev, to, dealt - cut, from);
  } else {
    const { grudge, bides } = charmOf(to) ?? {};
    if (bides && to.stance === 'guard') to.mem.bided = b.round;
    if (grudge) to.mem.grudge = Math.min(grudge.most, (to.mem.grudge ?? 0) + 1);
    crack(ev, to);
    seethe(ev, to);
    unhook(b, ev, to);
    if (traitOf(to)?.id === 'parrot') to.mem.heard = Math.max(to.mem.heard ?? 0, dealt);
    flinch(b, ev, from, to, dealt, { ...h, near: close(h) });
    if (traitOf(from)?.id === 'peck' && from.side !== to.side) setStatus(ev, to, 'cracked', TRAITS.peck.turns);
    if (traitOf(from)?.id === 'chiller' && from.side !== to.side) setStatus(ev, to, 'chilled', Infinity);
    const dazes = crit ? dazesOn(from, to) : undefined;
    if (dazes) setStatus(ev, bearer(b, to), dazes.status, dazes.turns);
    if (to.cls && to.side === 'ally' && to.hp < to.maxHp * 0.3 && chance(b.rng, 0.3)) ev.push({ t: 'say', uid: to.uid, text: pick(b.rng, HURT_LINES[to.cls]) });
  }
  if (h.elem === 'fire') flare(b, ev, to);
  if (from.side !== to.side) {
    clang(b, ev, to, cut, from);
    if (h.elem === 'fire') fry(b, ev, to, from, h.bonus);
  }
  if (cut > 0 && to.side === 'ally' && from.side === 'enemy' && favor) smite(b, ev, to, from, unstrung);
  // 부러진 엄니는 자세를 잡고 받아 낸 만큼 되돌려 준다
  if (wears(to, 'tusk') && (to.stance === 'guard' || to.stance === 'counter') && to.hp > 0 && from.side !== to.side && from.hp > 0) repel(b, ev, from, dealt * CHARMS.tusk.by, true, to);
  const beside = dealt > 0 && from.side !== to.side && cleaves(from, h) ? otherOf(b, from, to) : null;
  if (beside) {
    ev.push({ t: 'habit', uid: from.uid, habit: 'halve' });
    lose(b, ev, beside, dealt * habitOf(from, 'halve'), 'hit', true, from);
  }
  return dealt;
}

/** 하나만 친 피해가 다른 적에게도 갈라지는지. 여럿을 치는 것, 합격기, 덧붙은 피해는 갈라지지 않는다 */
export const cleaves = (from: Unit, h: Pick<Hit, 'wide' | 'bonus' | 'duo' | 'drain' | 'swath'>): boolean => habitOf(from, 'halve') > 0 && !h.wide && !h.bonus && !h.duo && !h.drain && !h.swath;
/** 왕이 곁에 두고 지키는 것. 깨지면 성을 낸다 */
function nestOf(b: Battle): MobId | undefined {
  const rule = b.boss ? MOBS[b.boss].rule : undefined;
  return rule?.kind === 'sky' ? rule.nest : undefined;
}
/** 갈라진 피해가 갈 적. 겨눌 수 있는 것 가운데 가장 약해진 것이다. 건드리면 일이 벌어지는 것과, 더 다치지 않는 것은 뺀다 */
export const otherOf = (b: Battle, u: Unit, to: Unit): Unit | null =>
  weakest(aimable(b, u, 'any').filter((x) => x.uid !== to.uid && x.hp > 0 && roomOf(x) > 0 && !letBe(b, x) && !has(x, 'vajra') && traitOf(x)?.id !== 'bait' && x.mob !== nestOf(b) && !(x.hp <= 1 && watched(b, x))));
/** 까치의 버릇이 깃든 무기로 쓰러뜨렸으면 재료를 더 얻게 적어 둔다 */
function rob(by: Unit, u: Unit): void {
  const more = u.side === by.side ? 0 : habitOf(by, 'steal');
  if (more > 0) u.mem.pilfer = more;
}

/** 부적에서 튀는 벼락. 붙인 사람이 그 뒤에 어떤 자세를 잡든 힘은 같다 */
export const SMITE: Hit = { kind: 'skill', raw: true, sure: true, elem: 'bolt', wide: true, bonus: true, pose: 'normal' };
/** 부적이 붙은 사람을 때린 적에게 벼락이 떨어진다. 번개를 삼키는 적에게는 떨어지지 않는다. 부적을 붙이고 쓰러진 사람에게는 상태가 남지 않아, 끈이 풀린 동안인지는 맞은 사람에게서 본다 */
function smite(b: Battle, ev: BattleEvent[], to: Unit, foe: Unit, unstrung = 0): void {
  const by = seated(b, to.mem.smiter);
  if (!by || foe.hp <= 0 || foe.gone || buried(foe) || soaks(foe, SMITE.elem)) return;
  ev.push({ t: 'smite', uid: foe.uid, by: by.uid });
  const { downs } = b;
  hurt(b, ev, by.hp <= 0 && unstrung ? { ...by, status: { unstrung } } : by, foe, to.mem.smite ?? 0, SMITE);
  if (b.downs > downs) by.mem.thundered = b.round;
}

/** 되새김하려고, 이번 턴에 기술로 누구를 얼마나 때렸는지 적어 둔다 */
function chew(b: Battle, from: Unit, to: Unit, dealt: number): void {
  if (from.mem.cudAt !== b.round) for (const key of Object.keys(from.mem)) if (key.startsWith(CUD)) delete from.mem[key];
  from.mem.cudAt = b.round;
  const key = `${CUD}${seatOf(b, to)}`;
  from.mem[key] = (from.mem[key] ?? 0) + dealt;
}
const CUD = 'cud:';
/** 지난 턴에 기술로 때려 둔 것을 쉬면서 되새길 때, 저마다 한 번 더 다칠 만큼 */
export const cudOf = (b: Battle, u: Unit): { to: Unit; n: number }[] =>
  u.mem.cudAt !== b.round - 1 ? [] : Object.keys(u.mem).filter((key) => key.startsWith(CUD)).flatMap((key) => {
    const to = seated(b, Number(key.slice(CUD.length)));
    return to && to.hp > 0 && !to.gone && !buried(to) ? [{ to, n: u.mem[key]! * ARTS.cudchew.by }] : [];
  });

/** 이만큼 깎이면 곁의 적 하나하나에 울리는 피해. 다른 꽹과리는 함께 울리지 않는다 */
export const rung = (b: Battle, u: Unit, cut: number): { to: Unit; n: number }[] =>
  traitOf(u)?.id === 'clang' && cut > 0 ? living(b, u.side).filter((x) => x.uid !== u.uid && traitOf(x)?.id !== 'clang' && !buried(x)).map((to) => ({ to, n: cut * TRAITS.clang.by })) : [];
function clang(b: Battle, ev: BattleEvent[], u: Unit, cut: number, by: Unit): void {
  const list = rung(b, u, cut);
  if (list.length > 0) ev.push({ t: 'quirk', uid: u.uid, trait: 'clang' });
  for (const { to, n } of list) lose(b, ev, to, n, 'hit', true, by);
}

/** by의 불에 부침개가 한쪽 익는다. 한 사람이 한 번에 이어 친 불은 한쪽만 익힌다. bonus는 지난 턴에 부른 별처럼 덤으로 들어간 불이라 따로 센다. 다 익었으면 true */
export function sizzle(b: Battle, u: Unit, by: Unit, bonus = false): boolean {
  const heat = b.round * 100 + seatOf(b, by) + (bonus ? 50 : 0);
  if (traitOf(u)?.id !== 'fry' || u.gone || u.mem.eaten || u.mem.heat === heat) return false;
  Object.assign(u.mem, { heat, cooked: (u.mem.cooked ?? 0) + 1 });
  if (u.mem.cooked! < TRAITS.fry.hits) return false;
  u.mem.eaten = 1;
  return true;
}
/** 불에 맞은 부침개가 한쪽씩 익고, 다 익으면 쓰러져 모두 나눠 먹는다 */
function fry(b: Battle, ev: BattleEvent[], u: Unit, by: Unit, bonus = false): void {
  if (!sizzle(b, u, by, bonus)) {
    if (u.mem.cooked && u.hp > 0) reform(ev, u, 1);
    return;
  }
  ev.push({ t: 'quirk', uid: u.uid, trait: 'fry' }, { t: 'log', text: `${josa(u.name, '이', '가')} 앞뒤로 다 익었다! 모두 한 입씩 나눠 먹는다.`, tone: 'good' });
  if (u.hp > 0) fall(b, ev, u);
  for (const x of around(b, 'ally')) mend(ev, x, x.maxHp * TRAITS.fry.by, { from: u.uid });
}

/** 털실에 엮인 두 사람. 한 싸움에 한 쌍뿐이다 */
export const snaggedTo = (b: Battle, u: Unit): Unit | undefined => (has(u, 'snagged') ? living(b, 'ally').find((x) => x.uid !== u.uid && has(x, 'snagged')) : undefined);
/** 엮인 사람이 맞은 만큼에서 얼마쯤을 함께 다친다. 이것만으로 쓰러지지는 않는다 */
function snag(b: Battle, ev: BattleEvent[], to: Unit, dealt: number): void {
  const mate = snaggedTo(b, to);
  if (!mate) return;
  if (has(mate, 'vajra')) ev.push({ t: 'block', uid: mate.uid });
  else lose(b, ev, mate, dealt * TRAITS.snarl.by, 'hit', false);
}

/** 막거나 피할 수 없는 피해. 등불 곁의 적은 이것에도 쓰러지지 않는다. by는 이 피해를 준 사람 */
export function lose(b: Battle, ev: BattleEvent[], to: Unit, amount: number, kind: 'hit' | 'poison' | 'burn' = 'hit', kills = true, by?: Unit): void {
  if (to.hp <= 0 || to.gone || amount <= 0 || has(to, 'sprawled')) return;
  const deadly = kills && !watched(b, to);
  // 뻗을지 쓰러질지는 실제로 깎을 만큼으로 가린다
  const whole = Math.min(roomOf(to), Math.round(amount));
  const laid = deadly && whole >= to.hp && sprawls(b, to);
  // 1을 남기는 피해는 실제로 깎은 만큼만 알린다
  const shown = deadly && !laid ? whole : Math.min(to.hp - 1, whole);
  const dealt = Math.min(to.hp, shown);
  to.hp -= dealt;
  if (kind === 'hit') bruise(to, dealt, by);
  if (shown > 0) ev.push({ t: 'damage', uid: to.uid, amount: shown, hp: to.hp, kind });
  if (kind === 'burn') to.mem.scorched = b.round;
  if (laid) sprawl(b, ev, to);
  else if (to.hp === 0) {
    if (by) rob(by, to);
    fall(b, ev, to);
    if (kind === 'hit') carry(b, ev, to, whole - dealt, by);
  } else {
    seethe(ev, to);
    dwindle(ev, to, false);
  }
  if (kind === 'burn') flare(b, ev, to);
}

/** 쓰러뜨리고 남은 피해를 받을 다음 것 */
export const nextInLine = (b: Battle, u: Unit): Unit | undefined => (traitOf(u)?.id === 'domino' ? living(b, u.side).find((x) => x.uid !== u.uid && traitOf(x)?.id === 'domino' && !buried(x)) : undefined);
/** 하나만 겨눈 공격에 앞의 것이 쓰러지고 남은 피해가 다음 것에게 넘어간다 */
function carry(b: Battle, ev: BattleEvent[], u: Unit, rest: number, by?: Unit): void {
  const next = rest > 0 ? nextInLine(b, u) : undefined;
  if (!next) return;
  ev.push({ t: 'quirk', uid: next.uid, trait: 'domino' });
  lose(b, ev, next, rest, 'hit', true, by);
}

/** 이만큼 고칠 때 실제로 차는 양. 빈대가 붙거나 배를 곯는 사람은 덜 찬다 */
export const mended = (u: Unit, amount: number): number => (['mites', 'starved'] as const).reduce((n, s) => n * (has(u, s) ? 1 - STATUSES[s].by : 1), amount);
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

/** 깊은 층이나 다음 바퀴에서 돈이 불어나는 배율 */
const richer = (b: Battle, id: MobId): number => (b.deep ? b.deep.level / MOBS[id].level : 1 + b.loop);
/** 이 층에서 이 적 하나를 잡아 버는 돈의 평균 */
export function earnsOf(b: Battle, id: MobId): number {
  const [least, most] = MOBS[id].coins;
  return ((least + most) / 2) * richer(b, id);
}
/** 저금통이 한 대 때릴 때마다 돈을 삼킨다. 한 싸움에 삼키는 몫이 정해져 있고, 가진 돈보다 많이 삼키지 못한다 */
export function gulp(b: Battle, ev: BattleEvent[], u: Unit): void {
  const { gulps = 0, ate = 0 } = u.mem;
  const { by, hits } = TRAITS.piggy;
  if (b.yard || u.mem.hollow || gulps >= hits) return;
  const share = Math.min(b.purse + b.coins, Math.floor((Math.floor(earnsOf(b, u.mob!) * by) * (gulps + 1)) / hits) - ate);
  if (share <= 0) return;
  Object.assign(u.mem, { gulps: gulps + 1, ate: ate + share });
  b.coins -= share;
  ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${jeon(share)}을 삼켰다${gulps + 1 === hits ? '. 배가 부르다.' : ''}`, tone: 'bad' });
  if (gulps + 1 === hits) reform(ev, u, 1);
}
/** 복주머니 배의 그림이 도는 차례. 모습의 번호와 같다 */
export const LUCKS = ['coins', 'item', 'none'] as const;
/** 쓰러진 턴의 그림대로 나온다 */
function burst(b: Battle, ev: BattleEvent[], u: Unit): void {
  const trait = traitOf(u);
  if (trait?.id !== 'lucky' || u.mem.hollow) return;
  const luck = LUCKS[u.form];
  ev.push({ t: 'quirk', uid: u.uid, trait: 'lucky' });
  if (luck === 'none' || b.yard) {
    ev.push({ t: 'log', text: luck === 'none' ? `${josa(u.name, '이', '가')} 터졌는데 꽝이다` : `${josa(u.name, '이', '가')} 터졌다`, tone: 'plain' });
    return;
  }
  if (luck === 'item') {
    b.bag[trait.item] += 1;
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 터지며 ${josa(ITEMS[trait.item].name, '이', '가')} 나왔다`, tone: 'gold' });
    return;
  }
  const found = Math.round(earnsOf(b, u.mob!) * TRAITS.lucky.by);
  b.coins += found;
  ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 터지며 ${jeon(found)}이 나왔다`, tone: 'gold' });
}

/** 훔친 것을 들고 달아나기 전에 잡았다. 저금통은 깨뜨려야 덤까지 나오고, 사귀어 데려오면 삼킨 것만 돌려준다 */
function reclaim(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (u.mem.ate) {
    const out = Math.floor(u.mem.ate * (u.gone ? 1 : 1 + TRAITS.piggy.by));
    b.coins += out;
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${u.gone ? '삼킨' : '깨지며'} ${jeon(out)}을 ${u.gone ? '돌려주었다' : '쏟았다'}`, tone: 'gold' });
  }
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

/** 하나가 자리를 비우면 벌어지는 일. 쓰러졌든 떠났든 같다. 짝은 성을 내고, 물려 있던 사람은 풀려나고, 부고를 돌리던 것이 모두 사라지면 부고도 거두어진다 */
export function part(b: Battle, ev: BattleEvent[], u: Unit): void {
  bereave(b, ev, u);
  unclench(b, ev, u);
  if (traitOf(u)?.id === 'omen' && !living(b, u.side).some((x) => traitOf(x)?.id === 'omen')) for (const x of living(b, 'ally')) clearStatus(b, ev, x, 'doomed');
}

/** 하나가 쓰러진 뒤에 벌어지는 일. 짝은 성을 내고, 비웃던 것은 더 사나워지고, 물려 있던 사람은 풀려나고, 배에 모은 피는 되찾고, 물통이 터져 마력이 차고, 부품이 흩어지고, 갈까마귀가 모두 쓰러지면 돌린 부고도 없던 일이 된다 */
export function ripple(b: Battle, ev: BattleEvent[], u: Unit): void {
  part(b, ev, u);
  const low = u.mem.sac ? weakest(around(b, 'ally')) : null;
  if (low && low.hp < low.maxHp) {
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 모아 둔 것을 ${subject(low.name)} 되찾았다`, tone: 'good' });
    mend(ev, low, u.mem.sac!, { from: u.uid });
  }
  const rest = living(b, u.side);
  const id = traitOf(u)?.id;
  if (id === 'waterskin') {
    const dry = around(b, 'ally').filter((x) => x.mp < x.maxMp);
    ev.push({ t: 'log', text: `${u.name}의 물통이 터졌다${dry.length > 0 ? '. 모두 마력을 되찾는다.' : ''}`, tone: 'good' });
    for (const x of dry) refill(ev, x, x.maxMp * TRAITS.waterskin.by, u.uid);
  }
  if (id === 'mellow' && u.form === 1) {
    ev.push({ t: 'quirk', uid: u.uid, trait: 'mellow' }, { t: 'log', text: `잘 익은 ${josa(u.name, '을', '를')} 나눠 먹었다`, tone: 'good' });
    for (const x of around(b, 'ally')) mend(ev, x, x.maxHp * TRAITS.mellow.by, { from: u.uid });
  }
  if (id === 'scrapon') u.mem.loose = 1;
  for (const x of rest) if (traitOf(x)?.id === 'cackle') x.mem.mourned = (x.mem.mourned ?? 0) + 1;
}

/** 쓰러져도 이번 턴에 하려던 일은 마저 하는 적인지. 굳었거나 홀렸거나 이미 움직였으면 그대로 눕는다 */
export const lingers = (b: Battle, u: Unit): boolean =>
  traitOf(u)?.id === 'leftover' && !b.over && u.mem.acted !== b.round && !has(u, 'stun') && !has(u, 'charm') && u.plan !== null && u.plan.kind !== 'idle' && !(u.plan.kind === 'attack' && u.stance === 'counter');

export function fall(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (has(u, 'dragged')) clearStatus(b, ev, u, 'dragged');
  const undone = lingers(b, u);
  spread(b, ev, u);
  u.hp = 0;
  // 하던 일을 마저 할 것은 겁먹었으면 겁먹은 채로 마친다
  if (!undone) u.status = {};
  u.sting = {};
  u.charging = null;
  u.tell = null;
  // 하던 일을 마칠 때까지 눕지 않는다
  if (undone) {
    u.mem.undone = b.round;
    ev.push({ t: 'quirk', uid: u.uid, trait: 'leftover' }, { t: 'log', text: `${josa(u.name, '이', '가')} 쓰러지면서도 하려던 일을 마저 하려 한다`, tone: 'bad' });
  } else ev.push({ t: 'down', uid: u.uid });
  if (u.side === 'ally') {
    u.mem.felled = b.round;
    for (const x of living(b, 'enemy')) if (x.mem.latch === seatOf(b, u)) delete x.mem.latch;
  }
  if (u.side !== 'enemy' || !u.mob) return;
  // 마지막 형제까지 쓰러지면 뻗어 있던 형제들도 함께 진다
  if (traitOf(u)?.id === 'kin') for (const x of living(b, u.side)) if (traitOf(x)?.id === 'kin' && x.hp > 0) fall(b, ev, x);
  ripple(b, ev, u);
  burst(b, ev, u);
  // 불에 탄 것은 먹지도 일으키지도 못한다
  if (u.mem.scorched === b.round) u.mem.ashes = 1;
  b.downs += 1;
  rouse(b, ROUSE.kill);
  if (splits(b, u)) halve(b, ev, u);
  spoil(b, ev, u);
}

/** 하나를 이겨 얻는 것. 떡을 받아먹고 따라나선 것도 이긴 것과 같다 */
export function spoil(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (u.mem.hollow || !u.mob) return;
  const m = MOBS[u.mob];
  /** 하나로 뭉친 것은 둘을 쓰러뜨린 것으로 친다 */
  const count = 1 + (u.mem.lumps ?? 0);
  for (let i = 0; i < count; i++) b.slain.push(u.mob);
  if (b.yard) return;
  reclaim(b, ev, u);
  b.coins += Math.round(int(b.rng, m.coins[0], m.coins[1]) * richer(b, u.mob)) * count;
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
