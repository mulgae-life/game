import { isLordly } from '../../data/mobs';
import { ARTS, CLASSES, RISE, type ArtDef } from '../../data/classes';
import { habitOf } from '../../data/craft';
import { ITEMS } from '../../data/items';
import { LINKS_BY, type LinkDef } from '../../data/links';
import { COMBOS, MP_GROWTH, SKILLS, SKILL_IDS, STANCE_IDS, costAt, masteryBoost, thrift, type Blow, type ComboBlow, type Give } from '../../data/skills';
import { charmOf } from '../../data/gear';
import { STATUSES, statusOf } from '../../data/status';
import { TRAITS } from '../../data/traits';
import { risen, skillsOf } from '../party';
import type { Battle, Command, Elem, ItemId, Order, SkillId, StanceId, StatusId, Unit } from '../types';
import { SURE, backOf, bounces, burning, cleaves, critRate, dawned, ducks, flips, glimmers, jolts, lasting, lasts, mended, munched, nextInLine, novelty, otherOf, plainDamage, roomOf, sentry, skims, slips, smart, soaks, sprawls, spurns, stands, swells, wafts, watched, worn, type Hit, tickOf, gusted } from './damage';
import { linksOn, timesOf } from './links';
import { BAD, aimable, around, bearer, buried, canAct, dozes, fallen, foretold, has, letBe, living, moveNo, poised, reachable, seatOf, seen, shaken, traitOf, unitOf, weakest } from './state';
import { turnOf } from './turn';

// 아군 기술의 값, 대상, 위력. 명령 화면의 예상치도 여기서 나온다

/** 되받아치는 힘. 여기에 반격 자세의 배율이 곱해진다. 아군은 기술로 싸우므로 기본 공격만으로는 되받아칠 까닭이 없어 더 세게 친다 */
const COUNTER = { ally: 4.5, enemy: 1.5 };
export const counterPower = (u: Unit): number => u.atk * COUNTER[u.side];
/** 한 번 되받아칠 때 이어 치는 힘을 차례대로. 두 번 갚는 노리개가 있다 */
export function counterBlows(u: Unit): number[] {
  const { echoes } = charmOf(u) ?? {};
  return echoes ? [counterPower(u), counterPower(u) * echoes] : [counterPower(u)];
}

/** 전투 중인 사람과 밖에 있는 사람이 함께 지니는 것 */
type Trained = Pick<Unit, 'level' | 'mastery'> & Partial<Pick<Unit, 'mem'>>;

export const masteryLv = (u: Trained, id: SkillId): number => u.mastery[id]?.lv ?? 1;
/** 이 기술에 정해진 마력. 새벽을 맞은 턴에는 들지 않지만, 마력을 모두 태우는 기술은 그대로 태운다 */
export function mpCost(u: Trained, id: SkillId): number {
  const { mp, mpShare, learn } = SKILLS[id];
  if (u.mem?.dawn && !mpShare) return 0;
  return Math.round(mpShare ? mp : mp * (1 + MP_GROWTH * Math.max(0, u.level - learn)) * thrift(masteryLv(u, id)));
}

/** 이 기술을 쓰려면 있어야 하는 마력 */
export const mpNeed = (u: Unit, id: SkillId): number => Math.max(mpCost(u, id), Math.ceil(u.maxMp * (SKILLS[id].least ?? 0)));

/** 지금 쓰면 드는 마력. 비율로 태우는 기술은 남은 마력에 따라 다르고, 모자라면 있어야 하는 만큼이다 */
export function mpSpend(u: Unit, id: SkillId): number {
  const { mpShare } = SKILLS[id];
  const cost = mpNeed(u, id);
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

/** 걸린 것을 터뜨리는 기술이 이 적에게서 터뜨릴 것 */
export const inksOn = (to: Unit, id: SkillId): StatusId[] => (SKILLS[id].bursts?.of ?? []).filter((s) => has(to, s));
/** 그것들을 터뜨려 세지는 배율 */
export const laden = (id: SkillId, inks: readonly StatusId[]): number => 1 + (SKILLS[id].bursts?.by ?? 0) * inks.length;
/** 부적을 붙인 사람이 mem에 적어 둘 것. 벼락의 힘은 붙일 때 굳고, 걸린 상태와 노리개는 떨어질 때의 것을 따른다 */
export const talisman = (b: Battle, u: Unit, id: SkillId): { smite: number; smiter: number } => ({ smite: force(u, SKILLS[id].smites!) * masteryBoost(masteryLv(u, id)), smiter: seatOf(b, u) });

/** 모자란 마력을 메우느라 내는 체력. 메울 수 없으면 null */
export function inkCost(u: Unit, id: SkillId): number | null {
  const lack = mpNeed(u, id) - u.mp;
  if (lack <= 0) return 0;
  const by = u.arts.includes('bloodink') ? ARTS.bloodink.by : charmOf(u)?.dries;
  return by && !SKILLS[id].mpShare ? lack * by : null;
}

/** 체력을 모두 거는 기술이 남기는 체력 */
const DREGS = 10;
/** 이 기술에 거는 체력. ease는 연계가 덜어 주는 배율이고, hp는 모자란 마력을 메우고 남은 것이다 */
export function stake(u: Unit, id: SkillId, ease = 1, hp = u.hp): number {
  const share = costAt(SKILLS[id], masteryLv(u, id)) * ease;
  if (share === 0) return 0;
  return hp - (share >= 1 ? Math.min(hp, DREGS) : Math.max(1, Math.round(hp * (1 - share))));
}

/** 숨어서 치면 더 세지는 기술도 아니면서 숨은 것만 풀리게 하는지 */
export const wastesHide = (u: Unit, id: SkillId): boolean => has(u, 'hide') && SKILLS[id].shows === true && !SKILLS[id].blow?.hidden;

/** 이 기술을 쓰느라 내는 체력. 모자란 마력을 메우는 것과 거는 것을 더한다 */
export function hpSpend(b: Battle, u: Unit, id: SkillId, to: Unit): number {
  const ink = inkCost(u, id) ?? 0;
  return ink + stake(u, id, timesOf(linksOn(b, u, id, to), 'thrift'), u.hp - ink);
}

/** 적의 체력을 taken만큼 빨아들인 뒤의 체력. 최대치의 most배까지 분다 */
export const feasted = (u: Unit, most: number, taken: number): number => Math.round(Math.min(u.maxHp * most, u.hp + mended(u, u.maxHp + taken)));

/** 흡기공으로 빨아들일 수 없는 적. 주인과 그 곁에 있는 것, 주인을 대신하는 허수아비다 */
export const undrained = (b: Battle, f: Unit): boolean => isLordly(f.mob) || b.yard?.lordly === true;

/** 한 번 쓰면 여러 적을 차례로 치는 기술인지 */
export const roves = (id: SkillId): boolean => SKILLS[id].chains === true || SKILLS[id].roams !== undefined;
/** 그런 기술이 다음에 칠 적. struck은 지금까지 친 차례다. 스스로 고르지 않은 느긋한 적은 깨우지 않는다 */
export function nextPrey(b: Battle, u: Unit, id: SkillId, struck: readonly Unit[]): Unit | undefined {
  const { reach, chains, roams = 0 } = SKILLS[id];
  const last = struck.at(-1)!;
  const times = (x: Unit): number => struck.filter((y) => y.uid === x.uid).length;
  const pool = aimable(b, u, reach).filter((x) => times(x) > 0 || !letBe(b, x));
  if (chains) return last.hp > 0 ? undefined : (weakest(pool.filter((x) => times(x) === 0)) ?? undefined);
  if (struck.length >= roams) return undefined;
  // 덜 맞은 적부터, 방금 친 적의 다음 자리부터 돈다
  const at = pool.findIndex((x) => x.uid === last.uid) + 1;
  const least = Math.min(...pool.map(times));
  return [...pool.slice(at), ...pool.slice(0, at)].find((x) => times(x) === least);
}

/** 이 사람들이 한 일이 뒤에 나설 사람에게 남기는 것. 쓴 속성을 흉내 낼 수 있게 적어 둔다. 속성이 없는 일은 앞의 것을 지우지 않는다 */
export function tinge(b: Battle, who: readonly Unit[], cmd: Command): void {
  const elem = elemOf(cmd);
  if (elem && who.some((u) => !u.arts.includes('mimicry'))) b.hue = elem;
  // 치지 않는 일로 다음 사람에게 박자를 넘긴다. 합격기의 짝이 넘기는 것도 먼저 나선 사람에게 적는다
  if (!assails(cmd) && who.some((u) => u.arts.includes('offbeat'))) who[0]!.mem.cue = b.round;
}
/** 동료가 마지막으로 쓴 기술에서 흉내 낸 속성. 재주가 없거나 아직 아무도 속성을 쓰지 않았으면 없다 */
export const borrowed = (b: Battle, u: Unit): Elem | undefined => (u.arts.includes('mimicry') && b.hue) || undefined;
/** 속성을 흉내 낸 기본 공격에 곱하는 배율 */
export const lent = (elem: Elem | undefined): number => (elem ? 1 + ARTS.mimicry.by : 1);

/** 이 물건을 꺼내면 누가 얼마씩 받는지. 손이 큰 사람이 꺼낸 떡과 식혜는 모두에게 돌아간다 */
export function portions(b: Battle, u: Unit, item: ItemId, to: Unit): { to: Unit; share: number }[] {
  const { raise, washes } = ITEMS[item];
  const all = around(b, u.side);
  const wide = u.arts.includes('bighand') && !raise && !washes && all.length > 1;
  return wide ? all.map((x) => ({ to: x, share: ARTS.bighand.by })) : [{ to, share: 1 }];
}

/** 이 물건을 쓸 수 있는 사람들 */
export const itemTargets = (b: Battle, u: Unit, id: ItemId): Unit[] => (ITEMS[id].raise ? fallen(b, u.side) : around(b, u.side));

export function skillTargets(b: Battle, u: Unit, id: SkillId): Unit[] {
  const s = SKILLS[id];
  switch (s.target) {
    case 'self':
      return [u];
    case 'ally':
    case 'allies':
      return around(b, u.side);
    case 'fallen':
      return fallen(b, u.side);
    case 'foes':
      return s.shakes ? shaken(b, u) : reachable(b, u, 'any');
    case 'enemy': {
      const foes = aimable(b, u, s.reach);
      const { prey } = s;
      return prey ? foes.filter((f) => !undrained(b, f) && f.hp <= f.maxHp * prey) : foes;
    }
  }
}

/** 이 일이 띤 성질 */
export const elemOf = (cmd: Command): Elem | undefined => (cmd.kind === 'skill' ? SKILLS[cmd.skill] : cmd.kind === 'combo' ? COMBOS[cmd.combo] : undefined)?.blow?.elem;

/** 나서서 적을 치는 일인지. 고치거나 굳히는 것처럼 피해가 없는 기술은 아니다 */
export function assails(cmd: Command): boolean {
  if (cmd.kind === 'combo') return COMBOS[cmd.combo].blow !== undefined;
  const { blow, follows, feasts } = cmd.kind === 'skill' ? SKILLS[cmd.skill] : {};
  return cmd.kind === 'attack' || Boolean(blow || follows || feasts);
}

/** 이 기술로 준 피해에서 체력으로 되찾는 몫. 필살기로는 되찾지 못한다 */
export const backWith = (u: Unit, id: SkillId): number => (SKILLS[id].finisher ? 0 : backOf(u, SKILLS[id].own === 'first' ? SKILLS[id].gives?.status : undefined));

/** 이 일로 dealt만큼 때린 뒤의 나. 건 체력이 빠지고, 준 피해의 몫만큼 되찾고, 숨는 기술이면 숨어 있다 */
export function spentOn(b: Battle, u: Unit, cmd: Command, to: Unit, dealt: number): Unit {
  const { own, gives } = cmd.kind === 'skill' ? SKILLS[cmd.skill] : {};
  const cost = cmd.kind === 'skill' ? hpSpend(b, u, cmd.skill, to) : 0;
  const hp = Math.min(u.maxHp, Math.max(1, u.hp - cost) + mended(u, dealt * (cmd.kind === 'skill' ? backWith(u, cmd.skill) : backOf(u))));
  return { ...u, hp, ...(own === 'last' && gives?.status === 'hide' ? { status: { ...u.status, hide: 1 } } : {}) };
}

/** 놀랄 만큼 요란한 일인지. 모두를 때리는 기술과 합격기다. 한 턴 뒤에 떨어지는 별은 쓸 때 조용하다 */
export const rackets = (cmd: Command): boolean => cmd.kind === 'combo' || (cmd.kind === 'skill' && SKILLS[cmd.skill].target === 'foes' && !SKILLS[cmd.skill].later);

/** 이 사람이 이 기술을 다시 쓸 때까지 기다리는 턴. 오래 기다리는 것을 앞당기는 노리개가 있다 */
export const waitOf = (u: Unit, id: SkillId): number => (SKILLS[id].wait < 2 ? SKILLS[id].wait : SKILLS[id].wait - (charmOf(u)?.hastes ?? 0));

/** 왕에게 빼앗겨 돌려받을 때까지 쓰지 못하는 기술인지 */
export const robbed = (u: Unit, id: SkillId): boolean => u.mem.robbed === 1 + SKILL_IDS.indexOf(id);

/** 지금 못 쓰는 이유. 쓸 수 있으면 null */
export function blockedBy(b: Battle, u: Unit, id: SkillId): string | null {
  const s = SKILLS[id];
  if (!u.cls || !skillsOf({ ...u, cls: u.cls }).includes(id)) return '아직 배우지 않았다';
  if (!u.slots.includes(id)) return '끼우지 않은 기술이다';
  if (robbed(u, id)) return '빼앗긴 기술이다';
  if (has(u, 'sealed')) return '부적이 붙었다';
  const wait = u.cooldown[id] ?? 0;
  if (wait > 0) return `${wait}턴 뒤에`;
  const ink = inkCost(u, id);
  if (ink === null) return '마력 부족';
  if ((s.hpCost && u.hp < 20) || (ink > 0 && u.hp <= ink)) return '체력 부족';
  if (s.refills && u.mp >= u.maxMp * 0.95) return '마력이 가득하다';
  if (skillTargets(b, u, id).length > 0) return null;
  if (s.target === 'fallen') return '쓰러진 동료가 없다';
  const { prey } = s;
  const food = living(b, 'enemy').filter((f) => !undrained(b, f));
  if (!prey || food.some((f) => f.hp <= f.maxHp * prey)) return '닿는 적이 없다';
  return food.length === 0 ? '주인과 왕에게는 안 통한다' : '약해진 적이 없다';
}

/** 이 한 번으로 터질 연계. 적이 피하거나 흘려 내면 터지지 않는다 */
export const sparked = (b: Battle, u: Unit, id: SkillId, to: Unit, pose?: StanceId): LinkDef[] => (evades(b, u, id, to, pose) ? [] : linksOn(b, u, id, to));

/** 지금 이 사람이 터뜨릴 수 있는 연계와, 어느 기술로 누구를 쳐야 하는지. 쓸 수 있는 기술과 겨눌 수 있는 적은 b에서, 걸려 있는 것은 soon에서 본다 */
export function readyLinks(b: Battle, u: Unit, soon = b): { link: LinkDef; skill: SkillId; to: Unit }[] {
  const me = soon === b ? u : unitOf(soon, u.uid);
  return u.slots.flatMap((skill) =>
    (LINKS_BY[skill] && blockedBy(b, u, skill) === null ? skillTargets(b, u, skill) : []).flatMap((x) => {
      const to = unitOf(soon, x.uid);
      // 다른 사람이 쓰러뜨릴 적의 표시는 세지 않는다. 사람에게 걸린 것은 누구를 쳐도 터진다
      return sparked(soon, me, skill, to).filter((link) => link.on !== 'foe' || to.hp > 0).map((link) => ({ link, skill, to }));
    }));
}

/** 앞뒤로 가르는 기술에 겨눈 적과 함께 베이는 뒷줄의 적 */
export const behind = (b: Battle, to: Unit): Unit[] => living(b, to.side).filter((x) => x.row === 1 && x.uid !== to.uid && !buried(x));
/** 그 적들이 저마다 입을 피해의 예상치 */
export function pierced(b: Battle, u: Unit, id: SkillId, to: Unit, pose: StanceId): { to: Unit; n: number }[] {
  const { blow, through, reach } = SKILLS[id];
  if (!blow || !through) return [];
  const power = force(u, through) * masteryBoost(masteryLv(u, id));
  const move = moveNo({ kind: 'skill', skill: id }, pose);
  return behind(b, to).map((x) => ({ to: x, n: felt(x, plainDamage(b, u, seen(x), power * timesOf(linksOn(b, u, id, x), 'rate'), { kind: 'skill', raw: blow.raw, elem: blow.elem, near: reach === 'near', wide: true, move }, pose)) }));
}

/** 인과응보를 익힌 도사가 고칠 때 다치는 적. 가장 약해진 적이다 */
export const karmaTo = (b: Battle, u: Unit): Unit | null => (u.arts.includes('karma') ? weakest(aimable(b, u, 'any').filter((x) => !dozes(x))) : null);

/** 맞은 적이 턴마다 입을 피해와, 꺼질 때까지 모두 더한 것 */
export function searOf(u: Unit, id: SkillId, to: Unit): { tick: number; all: number } {
  const { sting } = SKILLS[id];
  if (!sting) return { tick: 0, all: 0 };
  const tick = smart(to, sting.status, lasting(u, force(u, sting.blow))) * masteryBoost(masteryLv(u, id));
  return { tick, all: tick * (burning(u, sting.turns) + 1) };
}
/** 화상과 독이 턴마다 주는 피해 */
export const emberTick = (u: Unit): number => lasting(u, force(u, SKILLS.ember.sting!.blow));
export const poisonTick = (u: Unit): number => lasting(u, force(u, SKILLS.venom.coat!.blow));
/** 뱀의 기운이 묻히는 독이 턴마다 주는 피해 */
export const fangTick = (u: Unit): number => lasting(u, u.atk * ARTS.snakebite.by);

/** 적이 foes명일 때 하나에게 들어가는 배율. 하나뿐이면 두 배가 된다 */
export const comboRate = (blow: ComboBlow, foes: number): number => blow.rate * (blow.gather ? 1 + 1 / foes : 1);
/** 직업이 달라도 힘이 비슷해지도록 술사는 주문의 힘으로 셈한다 */
const mightOf = (u: Unit): number => (u.cls && CLASSES[u.cls].caster ? spell(u) : u.atk);
export const comboForce = (u: Unit, mate: Unit): number => mightOf(u) + mightOf(mate);

/** 한 사람에게 채우는 체력. 채우는 기술이 아니면 0 */
export function healPower(u: Unit, id: SkillId): number {
  const { mend } = SKILLS[id];
  return mend ? (mend.base + mend.level * u.level) * (1 + (u.arts.includes('warmth') ? ARTS.warmth.by : 0)) * (risen(u) ? 1 + RISE.by : 1) : 0;
}

/** 이 기술로 마력을 나눠 받을 사람. 저에게는 나누지 못하고, 쓰러진 사람은 받지 못한다 */
export const poured = (u: Unit, id: SkillId, targets: readonly Unit[]): Unit[] => (SKILLS[id].pours ? targets.filter((x) => x.uid !== u.uid && x.hp > 0) : []);

/** 기본 공격 한 번에 이어지는 타격마다의 배율. given은 막 걸려는 상태다 */
export function swings(u: Unit, given?: StatusId): number[] {
  const on = (s: StatusId): boolean => s === given || has(u, s);
  const { hits: times, by } = on('double') ? STATUSES.double : { hits: 1, by: 1 };
  const hits = Array.from({ length: times }, (_, i) => by * (i === 0 && on('hide') ? STATUSES.hide.by : 1));
  return on('echo') ? [...hits, STATUSES.echo.by] : hits;
}

/** 다음 턴에 떨어지는 것을 셈할 때의 모습. 이번 턴의 자세 pose는 지난 턴의 것이 되고, 한 턴 남은 상태는 그 전에 풀린다. 하는 일에 따라 생긴 빈틈도 그때는 없다고 본다 */
const later = (u: Unit, pose: StanceId): Unit => ({ ...u, stance: 'normal', mem: { ...u.mem, pose: STANCE_IDS.indexOf(pose), soft: 0, ...(traitOf(u)?.id === 'vane' ? { side: 1 - u.mem.side! } : {}) }, status: Object.fromEntries(Object.entries(u.status).filter(([, left]) => left > 1)) });

/** 신기루가 걷히기 전에 움직여 헛것을 치게 될지 */
export const tooSoon = (b: Battle, u: Unit, to: Unit, cmd: Command, pose: StanceId): boolean => glimmers(u, to) && turnOf(b, u, pose, cmd) > turnOf(b, to, to.stance);
/** 이만큼 맞을 때 실제로 다치는 만큼. 등딱지에 튕기거나 숫자가 넘치면 0이고, 확실히 뒤집히면 남은 체력을 모두 잃는다. 둔갑하는 왕은 다음 모습의 문턱에서 멈춘다 */
export const felt = (to: Unit, amount: number): number => (bounces(to, amount) || swells(to, amount) ? 0 : flips(to, amount * SURE) ? Math.max(amount, to.hp) : Math.min(roomOf(to), amount));

/** 받아 주지 않거나, 물결에 밀려 비껴 서거나, 신기루만 서 있어서 이 공격이 통째로 헛도는지 */
const voids = (b: Battle, u: Unit, to: Unit, how: Hit, pose: StanceId, cmd: Command): boolean =>
  spurns(b, u, to, how) || wafts(b, u, to, how) || skims(u, to, pose) || (!how.wide && tooSoon(b, u, to, cmd, pose));
/** 한 대에 다치는 만큼과, 그 뒤의 모습 */
function jab(b: Battle, u: Unit, to: Unit, power: number, how: Hit, pose: StanceId): { dealt: number; next: Unit } {
  const amount = plainDamage(b, u, to, power, how, pose);
  return { dealt: felt(to, amount), next: worn(to, amount) };
}
/** 여러 대를 이어 칠 때 한 대마다의 피해. 날쌘 적이 첫 대를 피하는 것과, 앞의 대가 껍데기를 깎고 깨뜨린 것까지 셈한다. 받아 주지 않거나 비껴 서거나 신기루뿐인 적에게는 한 대도 들어가지 않는다 */
function flurry(b: Battle, u: Unit, to: Unit, powers: number[], how: Hit, pose: StanceId, cmd: Command, sheds: readonly StatusId[] = []): number[] {
  if (voids(b, u, to, how, pose, cmd)) return powers.map(() => 0);
  const lost = !how.wide && ducks(b, u, to) ? 1 : 0;
  /** 앞의 대들을 맞은 뒤의 모습 */
  let now = to;
  return powers.map((n, i) => {
    if (i < lost) return 0;
    const { dealt, next } = jab(b, u, now, n, how, pose);
    now = dealt > 0 ? { ...next, status: Object.fromEntries(Object.entries(next.status).filter(([s]) => !sheds.includes(s as StatusId))) } : next;
    return dealt;
  });
}

/** 한 사람만 겨눈 이 기술을 날쌘 적이 피하는지. 피하면 묻는 것도 걸리는 것도 없다 */
export const dodges = (b: Battle, u: Unit, id: SkillId, to: Unit): boolean => {
  const { blow, feasts, later: slow, target } = SKILLS[id];
  return (blow !== undefined || feasts !== undefined) && !slow && target !== 'foes' && ducks(b, u, to);
};
/** 적이 이 기술을 피하거나, 신기루만 서 있거나, 지난 턴과 같은 수라서 흘려 내거나, 겨루기를 사양하거나, 맹공을 비껴 서거나, 번개라서 먹어 치우거나, 공인 줄 알고 받아 무는지 */
export function evades(b: Battle, u: Unit, id: SkillId, to: Unit, pose: StanceId = u.stance): boolean {
  const { blow, feasts, later: slow, target } = SKILLS[id];
  if (dodges(b, u, id, to) || (target === 'enemy' && tooSoon(b, u, to, { kind: 'skill', skill: id }, pose))) return true;
  return (blow !== undefined || feasts !== undefined) && !slow && (foretold(u, to, moveNo({ kind: 'skill', skill: id }, 'normal')) || spurns(b, u, to) || skims(u, to, pose) || soaks(to, blow?.elem) || catches(b, u, id, to));
}

/** 던진 이 기술을 왕이 공인 줄 알고 받아 무는지. 턴마다 맨 먼저 멀리서 친 것 하나다. 물고 돌아온 턴과 굳은 턴에는 받지 못한다 */
export function catches(b: Battle, u: Unit, id: SkillId, to: Unit): boolean {
  const { blow, later: slow, reach } = SKILLS[id];
  return u.side !== to.side && to.mem.waits === b.round && to.mem.ball !== b.round && canAct(to) && blow !== undefined && !slow && reach !== 'near';
}

/** 어지러워서 고른 적을 치지 못하는지. 칠 만한 적이 하나뿐이면 그것을 친다 */
export function strays(b: Battle, u: Unit, cmd: Command): boolean {
  if (!has(u, 'dizzy')) return false;
  const pool = cmd.kind === 'attack' ? aimable(b, u, 'near') : cmd.kind === 'skill' && SKILLS[cmd.skill].target === 'enemy' ? skillTargets(b, u, cmd.skill) : cmd.kind === 'combo' && COMBOS[cmd.combo].target === 'enemy' ? aimable(b, u, 'any') : [];
  return pool.filter((x) => !dozes(x)).length > 1;
}

/** 이 명령으로 치면 흘려 낼 적. 지난 턴과 같은 수를 읽거나, 맞수가 아닌 사람을 받아 주지 않는 왕이다. 반격 자세로 기다리는 것은 치는 것이 아니다 */
export function readerOf(b: Battle, u: Unit, { cmd, stance }: Order): Unit | undefined {
  const pose = poised(u) ? stance : 'normal';
  const turns = (x: Unit): boolean => foretold(u, x, moveNo(cmd, pose)) || spurns(b, u, x, { duo: cmd.kind === 'combo' });
  if (cmd.kind === 'attack') return pose === 'counter' ? undefined : aimable(b, u, 'near').find((x) => x.uid === cmd.target && turns(x));
  if (cmd.kind === 'combo') return COMBOS[cmd.combo].blow ? reachable(b, u, 'any').find((x) => (COMBOS[cmd.combo].target === 'foes' || x.uid === cmd.target) && turns(x)) : undefined;
  if (cmd.kind !== 'skill') return undefined;
  const { blow, follows, later: slow, target } = SKILLS[cmd.skill];
  if ((!blow && !follows) || slow) return undefined;
  return skillTargets(b, u, cmd.skill).find((x) => (target === 'foes' || x.uid === cmd.target) && turns(x));
}

/** 여러 적을 차례로 치는 기술이 누구를 얼마씩 때릴지. 한 대마다 맞은 뒤의 모습을 그려 가며 센다. 운이 나빠도 쓰러질 적만 쓰러진 것으로 본다 */
export function routeOf(b: Battle, u: Unit, id: SkillId, target: string, stance: StanceId): { to: Unit; n: number }[] {
  const cmd = { kind: 'skill', skill: id, target } as const;
  const { blow, reach } = SKILLS[id];
  const pose = poised(u) ? stance : 'normal';
  const move = moveNo(cmd, pose);
  const how: Hit = { kind: 'skill', raw: blow!.raw, elem: blow!.elem, near: reach === 'near', move };
  const power = force(u, blow!) * masteryBoost(masteryLv(u, id));
  const route: { to: Unit; n: number }[] = [];
  /** 지금까지 친 뒤의 싸움 */
  let now = b;
  /** 되튄 것에 저려 더 치지 못한다 */
  let numb = false;
  const put = (x: Unit, mem: Unit['mem'] = {}): void => void (now = { ...now, units: now.units.map((y) => (y.uid === x.uid ? { ...x, mem: { ...x.mem, ...mem } } : y)) });
  /** 줄지은 적이면 쓰러뜨리고 남은 힘이 다음 것에게 넘어간다 */
  const tumble = (x: Unit, rest: number): void => {
    const next = rest > 0 ? nextInLine(now, x) : undefined;
    if (!next) return;
    put({ ...next, hp: Math.max(0, next.hp - rest) });
    tumble(next, rest - next.hp);
  };
  const hit = (x: Unit, share: number): number => {
    const to = seen(x);
    if (foretold(u, to, move) || munched(now, u, x) || voids(now, u, to, how, pose, cmd)) return 0;
    if (catches(now, u, id, x)) {
      put(x, { ball: b.round, thrower: seatOf(b, u) });
      return 0;
    }
    if (ducks(now, u, to)) {
      const crier = slips(now, x) ? undefined : sentry(now, x);
      put(crier ?? x, crier ? { called: b.round } : { slipped: b.round });
      return 0;
    }
    const { dealt, next } = jab(now, u, to, power * share, how, pose);
    const own = traitOf(x)?.id;
    const falls = flips(x, dealt * SURE) || dealt * SURE >= x.hp;
    const lies = falls && sprawls(now, x);
    const holds = lies || own === 'late' || own === 'bait' || lasts(now, x);
    numb ||= dealt > 0 && how.near === true && jolts(u, x);
    // 숫자가 넘쳐 도로 찬 것은 그대로 둔다
    const hp = next.hp > x.hp ? next.hp : falls && !holds ? 0 : Math.max(1, x.hp - (own === 'late' ? 0 : dealt));
    put({ ...next, hp, spent: falls && own && stands(x) ? [...next.spent, own] : next.spent, status: lies ? { sprawled: TRAITS.kin.turns } : next.status });
    if (hp === 0) tumble(x, dealt * SURE - x.hp);
    const beside = dealt > 0 && cleaves(u, how) ? otherOf(now, u, x) : null;
    if (beside) {
      const [took, room] = [dealt * habitOf(u, 'halve'), roomOf(beside)];
      // 때린 것이 아니라 한 번 버티지는 못한다. 뻗거나 등불이 붙들거나 둔갑하는 것은 남는다
      const dies = Math.min(room, took * SURE) >= beside.hp;
      const lies = dies && sprawls(now, beside);
      const stays = !dies || lies || watched(now, beside);
      put({ ...beside, hp: stays ? Math.max(1, beside.hp - Math.min(room, took)) : 0, status: lies ? { sprawled: TRAITS.kin.turns } : beside.status });
      if (!stays) tumble(beside, took * SURE - beside.hp);
    }
    return dealt;
  };
  const pass = (from: string, share: number): Unit | undefined => {
    const struck: Unit[] = [];
    for (let x: Unit | undefined = unitOf(now, from); x && !numb; x = nextPrey(now, u, id, struck)) {
      route.push({ to: unitOf(b, x.uid), n: hit(x, share) });
      struck.push(unitOf(now, x.uid));
    }
    return struck.map((x) => unitOf(now, x.uid)).find((x) => x.hp > 0);
  };
  const left = pass(target, 1);
  if (left && has(u, 'echo')) pass(left.uid, STATUSES.echo.by);
  return route;
}

/** 겨눈 적에서 옮겨 간 기술이 이 적도 때리는지 */
export const rovesTo = (b: Battle, u: Unit, { stance, cmd }: Order, to: Unit): boolean =>
  cmd.kind === 'skill' && roves(cmd.skill) && cmd.target !== undefined && routeOf(b, u, cmd.skill, cmd.target, stance).some((r) => r.to.uid === to.uid && r.n > 0);

type Aimed = Extract<Command, { kind: 'attack' | 'skill' | 'combo' }>;
/** 이 명령이 겨눈 적 하나에게 한 대씩 넣을 피해. 연계로 터지는 독과 턴마다 탈 몫은 넣지 않는다. given은 치기 전에 제 몸에 거는 상태다 */
export function blowsOf(b: Battle, u: Unit, cmd: Aimed, stance: StanceId): number[] {
  if (!cmd.target) return [];
  // 자세를 잡지 못하는 사람은 보통 자세로 친다
  const pose = poised(u) ? stance : 'normal';
  const to = seen(unitOf(b, cmd.target));
  /** 지난 턴과 같은 수라 한 대도 맞히지 못하는지 */
  const read = foretold(u, to, moveNo(cmd, pose));
  const move = cmd.kind === 'combo' ? 0 : moveNo(cmd, pose);
  const swing = (given?: StatusId): number[] => {
    const waits = pose === 'counter' && !given;
    const elem = waits || given ? undefined : borrowed(b, u);
    return flurry(b, u, to, waits ? counterBlows(u) : swings(u, given).map((x) => u.atk * x * lent(elem)), { kind: 'hit', follows: given !== undefined, move, elem }, pose, cmd);
  };
  if (cmd.kind === 'attack') return read ? [0] : swing();
  if (cmd.kind === 'combo') {
    const { blow } = COMBOS[cmd.combo];
    if (!blow) return [];
    // 앞사람이 모두 쓰러뜨릴 것으로 그려 본 싸움에는 닿는 적이 없다. 겨눈 적 하나로 셈한다
    const foes = Math.max(1, reachable(b, u, 'any').length);
    // 여러 번 터지는 것은 적들에게 흩어지므로 한 명 몫만 셈한다
    const [share, times] = blow.times ? [blow.times / foes, Math.max(1, Math.round(blow.times / foes))] : [1, 1];
    const power = (comboForce(u, unitOf(b, cmd.mate)) * comboRate(blow, foes) * share) / times;
    return flurry(b, u, to, new Array<number>(times).fill(power), { kind: 'skill', raw: true, pure: blow.pure, elem: blow.elem, wide: COMBOS[cmd.combo].target === 'foes', lit: has(unitOf(b, cmd.mate), 'moonlit'), duo: true }, pose, cmd);
  }
  const s = SKILLS[cmd.skill];
  if (s.follows) return read ? [0] : swing(s.gives!.status);
  if (!s.blow) return [];
  if (roves(cmd.skill)) return routeOf(b, u, cmd.skill, cmd.target, stance).filter((x) => x.to.uid === cmd.target).map((x) => x.n);
  if ((read && !s.later) || catches(b, u, cmd.skill, to)) return [0];
  const how: Hit = { kind: 'skill', raw: s.blow.raw, elem: s.blow.elem, near: s.reach === 'near', wide: s.target === 'foes' || s.later, sweep: s.target === 'foes', bonus: s.later, move: s.later ? 0 : move };
  const power = force(u, s.blow) * masteryBoost(masteryLv(u, cmd.skill));
  if (s.later) return [felt(to, plainDamage({ ...b, round: b.round + 1 }, later(u, pose), later(to, to.stance), power * novelty(u, move) * gusted(u, s.blow.elem) * dawned(u), how))];
  // 치기 전에 제 몸에 거는 힘은 이번 한 방부터 듣는다
  const lift = s.own === 'first' && s.gives && !has(u, s.gives.status) ? (statusOf(s.gives.status).deals ?? 1) : 1;
  const once = power * lift * timesOf(sparked(b, u, cmd.skill, to, pose), 'rate') * (s.blow.crit ? critRate(u) : 1);
  const inks = inksOn(to, cmd.skill);
  const first = once * laden(cmd.skill, inks);
  return flurry(b, u, to, has(u, 'echo') ? [first, once * STATUSES.echo.by] : [first], how, pose, cmd, inks);
}

/** 명령을 고르는 화면에 보여 줄 예상치. 피해나 회복이 없는 명령은 null. 견주거나 쓰러질지를 볼 때는 bare를 켜, 뱀의 기운이 남길 독을 뺀다 */
export function forecast(b: Battle, u: Unit, { cmd, stance }: Order, bare = false): number | null {
  if (cmd.kind !== 'attack' && cmd.kind !== 'skill' && cmd.kind !== 'combo') return null;
  if (cmd.kind === 'skill' && SKILLS[cmd.skill].mend) return Math.round(mended(cmd.target ? unitOf(b, cmd.target) : u, healPower(u, cmd.skill) * masteryBoost(masteryLv(u, cmd.skill))));
  const blows = blowsOf(b, u, cmd, stance);
  const total = blows.reduce((n, x) => n + x, 0);
  const waits = cmd.kind === 'attack' && stance === 'counter' && poised(u);
  /** 뱀의 기운이 독으로 더 주는 것. 되받아치는 것과 합격기에는 실리지 않는다 */
  const fang = total > 0 && cmd.target && cmd.kind !== 'combo' && !waits ? (bare ? fangOnce : fangOf)(b, u, seen(unitOf(b, cmd.target)), poised(u) ? stance : 'normal') : 0;
  if (cmd.kind !== 'skill' || !cmd.target || SKILLS[cmd.skill].follows) return blows.length > 0 ? Math.round(total + fang) : null;
  const to = seen(unitOf(b, cmd.target));
  const pose = poised(u) ? stance : 'normal';
  const sear = evades(b, u, cmd.skill, to, pose) || bearer(b, to).uid !== to.uid ? 0 : searOf(u, cmd.skill, to).all;
  if (blows.length === 0) return sear ? Math.round(sear) : null;
  return Math.round(total + (SKILLS[cmd.skill].later ? 0 : burstBy(sparked(b, u, cmd.skill, to, pose), to)) + sear + fang);
}

/** 뱀의 기운을 받은 맹공에, 묻어 있던 독이 그 자리에서 한 번 더 주는 피해 */
export function fangOnce(b: Battle, u: Unit, to: Unit, pose: StanceId): number {
  const host = bearer(b, to);
  return u.arts.includes('snakebite') && pose === 'assault' && has(host, 'poison') ? tickOf(host, 'poison') : 0;
}
/** 뱀의 기운을 받은 사람이 칠 때 독이 더 주는 피해. 한 번 더 듣는 것에, 새로 묻거나 이어진 독이 꺼질 때까지의 몫을 더한다. 앞으로 long턴까지만 센다 */
export function fangOf(b: Battle, u: Unit, to: Unit, pose: StanceId, long = Infinity): number {
  if (!u.arts.includes('snakebite')) return 0;
  const host = bearer(b, to);
  // 도로 꽂는 적에게 묻힌 독은 곧바로 나에게 돌아온다
  if (traitOf(host)?.id === 'refute') return fangOnce(b, u, to, pose);
  const [old, left] = has(host, 'poison') ? [host.sting.poison ?? 0, host.status.poison!] : [0, 0];
  const all = Math.max(old, fangTick(u)) * Math.min(long, Math.max(left, ARTS.snakebite.turns + 1));
  return fangOnce(b, u, to, pose) + smart(host, 'poison', all - old * Math.min(long, left));
}

/** 묻어 있는 독이 한꺼번에 터질 때의 피해 */
export const burstOf = (to: Unit, rate: number): number => smart(to, 'poison', to.sting.poison ?? 0) * (to.status.poison ?? 0) * rate;
/** 이 연계들로 터지는 독을 모두 더한 피해 */
export const burstBy = (links: LinkDef[], to: Unit): number => links.reduce((n, l) => n + (l.burst ? burstOf(to, l.burst) : 0), 0);

/** 씻어 낼 것이 있는지 */
export const tainted = (u: Unit): boolean => BAD.some((s) => has(u, s)) || (u.mem.named ?? 0) > 0;
