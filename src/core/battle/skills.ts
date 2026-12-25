import { isLordly } from '../../data/mobs';
import { ARTS, CLASSES, type ArtDef } from '../../data/classes';
import { ITEMS } from '../../data/items';
import { LINKS_BY, type LinkDef } from '../../data/links';
import { COMBOS, MP_GROWTH, SKILLS, costAt, masteryBoost, thrift, type Blow, type ComboBlow, type Give } from '../../data/skills';
import { STATUSES, statusOf } from '../../data/status';
import type { Battle, ItemId, Order, SkillId, StatusId, Unit } from '../types';
import { critRate, lasting, plainDamage, smart } from './damage';
import { linksOn, timesOf } from './links';
import { BAD, fallen, has, living, reachable, seen, unitOf } from './state';

// 아군 기술의 값, 대상, 위력. 명령 화면의 예상치도 여기서 나온다

/** 되받아치는 힘. 여기에 반격 자세의 배율이 곱해진다. 아군은 기술로 싸우므로 기본 공격만으로는 되받아칠 까닭이 없어 더 세게 친다 */
const COUNTER = { ally: 4.5, enemy: 1.5 };
export const counterPower = (u: Unit): number => u.atk * COUNTER[u.side];

/** 전투 중인 사람과 밖에 있는 사람이 함께 지니는 것 */
type Trained = Pick<Unit, 'level' | 'mastery'>;

export const masteryLv = (u: Trained, id: SkillId): number => u.mastery[id]?.lv ?? 1;
export function mpCost(u: Trained, id: SkillId): number {
  const { mp, mpShare, learn } = SKILLS[id];
  return Math.round(mpShare ? mp : mp * (1 + MP_GROWTH * Math.max(0, u.level - learn)) * thrift(masteryLv(u, id)));
}

/** 지금 쓰면 드는 마력. 비율로 태우는 기술은 남은 마력에 따라 다르고, 모자라면 있어야 하는 만큼이다 */
export function mpSpend(u: Unit, id: SkillId): number {
  const { mpShare } = SKILLS[id];
  const cost = mpCost(u, id);
  return mpShare && u.mp >= cost ? u.mp - Math.round(u.mp * (1 - mpShare)) : cost;
}

/** 몸에 밴 재주 때문에 이 기술에 맞은 사람에게 덧붙는 상태. 기술의 상태를 걸기 전에 본다 */
export const extrasOf = (u: Unit, id: SkillId, to: Unit): Give[] =>
  u.arts.flatMap((a) => {
    const { adds }: ArtDef = ARTS[a];
    const main = SKILLS[id].gives?.status;
    return adds?.to === id && !(adds.fresh && main && has(to, main)) ? [adds.gives] : [];
  });

/** 주문의 힘. 공격과 마력을 함께 본다 */
export const spell = (u: Unit): number => u.atk + u.maxMp * 0.15;

/** 자료에 적힌 배율로 셈한 힘. hp와 mp는 값을 치르기 전의 것이다 */
export function force(u: Unit, w: Blow, hp = u.hp, mp = u.mp): number {
  const nerve = u.arts.includes('laststand') ? u.maxHp * (1 + ARTS.laststand.by * Math.max(0, 1 - hp / u.maxHp)) : hp;
  const sum = (w.atk ?? 0) * u.atk + (w.spell ?? 0) * spell(u) + (w.hp ?? 0) * nerve + (w.mp ?? 0) * mp + (w.maxHp ?? 0) * u.maxHp;
  return sum * (w.hidden && has(u, 'hide') ? w.hidden : 1);
}

/** 모자란 마력을 메우느라 내는 체력. 메울 수 없으면 null */
export function inkCost(u: Unit, id: SkillId): number | null {
  const lack = mpCost(u, id) - u.mp;
  if (lack <= 0) return 0;
  return u.arts.includes('bloodink') && !SKILLS[id].mpShare ? lack * ARTS.bloodink.by : null;
}

/** 체력을 모두 거는 기술이 남기는 체력 */
const DREGS = 10;
/** 이 기술에 거는 체력. ease는 연계가 덜어 주는 배율이고, hp는 모자란 마력을 메우고 남은 것이다 */
export function stake(u: Unit, id: SkillId, ease = 1, hp = u.hp): number {
  const share = costAt(SKILLS[id], masteryLv(u, id)) * ease;
  if (share === 0) return 0;
  return hp - (share >= 1 ? Math.min(hp, DREGS) : Math.max(1, Math.round(hp * (1 - share))));
}

/** 흡기공으로 빨아들일 수 없는 적. 주인과 그 곁에 있는 것, 주인을 대신하는 허수아비다 */
export const undrained = (b: Battle, f: Unit): boolean => isLordly(f.mob) || b.yard?.lordly === true;

/** 이 물건을 쓸 수 있는 사람들 */
export const itemTargets = (b: Battle, u: Unit, id: ItemId): Unit[] => (ITEMS[id].raise ? fallen(b, u.side) : living(b, u.side));

export function skillTargets(b: Battle, u: Unit, id: SkillId): Unit[] {
  const s = SKILLS[id];
  switch (s.target) {
    case 'self':
      return [u];
    case 'ally':
    case 'allies':
      return living(b, u.side);
    case 'fallen':
      return fallen(b, u.side);
    case 'foes':
      return reachable(b, u, 'any');
    case 'enemy': {
      const foes = reachable(b, u, s.reach);
      const { prey } = s;
      return prey ? foes.filter((f) => !undrained(b, f) && f.hp <= f.maxHp * prey) : foes;
    }
  }
}

/** 지금 못 쓰는 이유. 쓸 수 있으면 null */
export function blockedBy(b: Battle, u: Unit, id: SkillId): string | null {
  const s = SKILLS[id];
  if (!u.cls || s.cls !== u.cls || s.learn > u.level) return '아직 배우지 않았다';
  if (!u.slots.includes(id)) return '끼우지 않은 기술이다';
  const wait = u.cooldown[id] ?? 0;
  if (wait > 0) return `${wait}턴 뒤에`;
  const ink = inkCost(u, id);
  if (ink === null) return '마력 부족';
  if ((s.hpCost && u.hp < 20) || (ink > 0 && u.hp <= ink)) return '체력 부족';
  if (s.refills && u.mp >= u.maxMp * 0.95) return '마력이 가득하다';
  if (skillTargets(b, u, id).length > 0) return null;
  if (s.target === 'fallen') return '쓰러진 동료가 없다';
  if (!s.prey) return '닿는 적이 없다';
  return living(b, 'enemy').every((f) => undrained(b, f)) ? '주인에게는 안 통한다' : '약해진 적이 없다';
}

/** 지금 이 사람이 터뜨릴 수 있는 연계와, 어느 기술로 누구를 쳐야 하는지 */
export const readyLinks = (b: Battle, u: Unit): { link: LinkDef; skill: SkillId; to: Unit }[] =>
  u.slots.flatMap((skill) =>
    (LINKS_BY[skill] && blockedBy(b, u, skill) === null ? skillTargets(b, u, skill) : []).flatMap((to) => linksOn(b, u, skill, to).map((link) => ({ link, skill, to }))));

/** 화상과 독이 턴마다 주는 피해 */
export const emberTick = (u: Unit): number => lasting(u, force(u, SKILLS.ember.sting!.blow));
export const poisonTick = (u: Unit): number => lasting(u, force(u, SKILLS.venom.coat!.blow));

/** 적이 foes명일 때 하나에게 들어가는 배율. 하나뿐이면 두 배가 된다 */
export const comboRate = (blow: ComboBlow, foes: number): number => blow.rate * (blow.gather ? 1 + 1 / foes : 1);
/** 직업이 달라도 힘이 비슷해지도록 술사는 주문의 힘으로 셈한다 */
const mightOf = (u: Unit): number => (u.cls && CLASSES[u.cls].caster ? spell(u) : u.atk);
export const comboForce = (u: Unit, mate: Unit): number => mightOf(u) + mightOf(mate);

/** 한 사람에게 채우는 체력. 채우는 기술이 아니면 0 */
export function healPower(u: Unit, id: SkillId): number {
  const { mend } = SKILLS[id];
  return mend ? (mend.base + mend.level * u.level) * (1 + (u.arts.includes('warmth') ? ARTS.warmth.by : 0)) : 0;
}

/** 기본 공격 한 번에 이어지는 타격마다의 배율. given은 막 걸려는 상태다 */
export function swings(u: Unit, given?: StatusId): number[] {
  const on = (s: StatusId): boolean => s === given || has(u, s);
  const { hits: times, by } = on('double') ? STATUSES.double : { hits: 1, by: 1 };
  const hits = Array.from({ length: times }, (_, i) => by * (i === 0 && on('hide') ? STATUSES.hide.by : 1));
  return on('echo') ? [...hits, STATUSES.echo.by] : hits;
}

/** 다음 턴에 떨어지는 것을 셈할 때의 모습. 자세는 새로 잡고, 한 턴 남은 상태는 그 전에 풀린다 */
const later = (u: Unit): Unit => ({ ...u, stance: 'normal', status: Object.fromEntries(Object.entries(u.status).filter(([, left]) => left > 1)) });

/** 명령을 고르는 화면에 보여 줄 예상치. 피해나 회복이 없는 명령은 null */
export function forecast(b: Battle, u: Unit, o: Order): number | null {
  // 겁먹은 사람은 고른 자세를 잡지 못한다
  const pose = has(u, 'fear') ? 'normal' : o.stance;
  const { cmd } = o;
  const facing = (uid: string): Unit => seen(unitOf(b, uid));
  const swing = (target: string, given?: StatusId): number => {
    const power = pose === 'counter' && !given ? counterPower(u) : u.atk * swings(u, given).reduce((n, x) => n + x, 0);
    return Math.round(plainDamage(u, facing(target), power, { kind: 'hit' }, pose));
  };
  if (cmd.kind === 'attack') return swing(cmd.target);
  if (cmd.kind === 'combo') {
    const { blow } = COMBOS[cmd.combo];
    if (!blow || !cmd.target) return null;
    const foes = reachable(b, u, 'any').length;
    // 여러 번 터지는 것은 적들에게 흩어지므로 한 명 몫만 셈한다
    const rate = comboRate(blow, foes) * ((blow.times ?? foes) / foes);
    return Math.round(plainDamage(u, facing(cmd.target), comboForce(u, unitOf(b, cmd.mate)) * rate, { kind: 'skill', raw: true, pure: blow.pure, fire: blow.fire }, pose));
  }
  if (cmd.kind !== 'skill') return null;
  const s = SKILLS[cmd.skill];
  const boost = masteryBoost(masteryLv(u, cmd.skill));
  if (s.mend) return Math.round(healPower(u, cmd.skill) * boost);
  if (!cmd.target) return null;
  if (s.follows) return swing(cmd.target, s.gives!.status);
  const to = facing(cmd.target);
  const seared = s.sting ? smart(to, s.sting.status, lasting(u, force(u, s.sting.blow))) * boost * (s.sting.turns + 1) : 0;
  if (!s.blow) return seared ? Math.round(seared) : null;
  const how = { kind: 'skill', raw: s.blow.raw, fire: s.blow.fire } as const;
  if (s.later) return Math.round(plainDamage(later(u), later(to), force(u, s.blow) * boost, how));
  const links = linksOn(b, u, cmd.skill, to);
  // 치기 전에 제 몸에 거는 힘은 이번 한 방부터 듣는다
  const lift = s.own === 'first' && s.gives && !has(u, s.gives.status) ? (statusOf(s.gives.status).deals ?? 1) : 1;
  const once = plainDamage(u, to, force(u, s.blow) * boost * lift * timesOf(links, 'rate'), how, pose) * (s.blow.crit ? critRate(u) : 1);
  return Math.round(once * (has(u, 'echo') ? 1 + STATUSES.echo.by : 1) + links.reduce((n, l) => n + (l.burst ? burstOf(to, l.burst) : 0), 0) + seared);
}

/** 묻어 있는 독이 한꺼번에 터질 때의 피해 */
export const burstOf = (to: Unit, rate: number): number => smart(to, 'poison', to.sting.poison ?? 0) * (to.status.poison ?? 0) * rate;

/** 씻어 낼 것이 있는지 */
export const tainted = (u: Unit): boolean => BAD.some((s) => has(u, s)) || (u.mem.named ?? 0) > 0;
