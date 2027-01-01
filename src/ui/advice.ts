import { FULL, HUSH_MAX, LEANS, LUCKS, MAX_FOES, ORB_FULL, SURE, adjoins, aimable, around, asked, assailants, assails, bannedBy, beatOf, beater, beats, beatsOf, behind, benumbed, biterOf, blankIn, blockedBy, blowsOf, bluffing, boardOf, borne, borrowed, bossUnit, braced, brimming, called, callersOf, callOf, canAct, casts, catches, cloakOf, cursed, deafened, debtors, departs, dive, doing, dozes, drummers, ducks, elemOf, encore, exploits, extrasOf, eyed, fallen, fateOf, filled, folded, footing, force, forecast, givenTo, gluttons, handNo, handOf, hangs, has, healPower, heaves, hitched, hitters, holding, hopOf, hungBy, keeps, keptIn, kicks, knotted, lineup, living, loaded, looksIn, marchOf, mayHail, mayNumb, moveNo, mpCost, nextLit, ousted, palled, partAt, pierces, placed, plainDamage, played, poised, posture, pressed, proof, pullOf, pushed, rackets, ratio, reachable, readAs, readerOf, ready, readyLinks, rests, riddleOf, routeOf, roves, ruleUnder, runsLeft, scented, seatOf, seated, sentry, setStatus, settled, shifted, shines, skillNo, skillTargets, slips, snowBy, snowLeft, soaks, soundest, speakerOf, spentOn, springy, spurns, starOf, startled, stepOf, tallier, taskOf, threaded, thrownBy, tiedTo, together, tooSoon, topplers, traitOf, turned, turnOf, unitOf, used, veiled, wanted, warns, wastesHide, watched, weakest, windOf, wooed, wrapOf } from '../core/battle';
import type { Orders } from '../core/ai/foresee';
import { movers, strikers, waiters } from '../core/ai/kings';
import { leftOf, look, pawable, type View } from '../core/ai/view';
import { ARTS, CLASSES } from '../data/classes';
import type { Battle, Command, Elem, Law, MobSkillId, NoteId, Order, SkillId, StanceId, StatusId, TraitId, Unit } from '../core/types';
import { charmOf } from '../data/gear';
import { ITEMS, ITEM_IDS } from '../data/items';
import type { Avalanche, BanId, Beat, Deaf, Fetch, Hands, Loan, Oracle, Race, RuleDef, Tilt, Toll } from '../data/kings';
import { MOBS, isLord, type Bane } from '../data/mobs';
import { COMBOS, ELEMS, MOB_SKILLS, SKILLS, STANCES, STANCE_IDS, comboOf, type SkillDef } from '../data/skills';
import { STATUSES, statusOf } from '../data/status';
import { TRAITS, traitDef } from '../data/traits';
import { WASHERS, either, ended, josa, listed, percent, subject } from './words';

// 적의 예고를 풀어 쓴 도움말. 명령을 고르는 동안 설명 칸에 나온다

export const COWED = `겁을 먹어 보통 자세밖에 잡지 못한다. ${josa(WASHERS, '으로', '로')} 씻는다`;
/** 이마에 부적이 붙었을 때 */
export const SEALED = `부적이 붙어 기술을 쓰지 못한다. 한 턴 쉬거나 ${josa(WASHERS, '으로', '로')} 씻으면 떨어진다`;
export const DROWSY = '졸음이 온다. 쉬거나 수비 자세를 잡으면 잠든다. 다른 자세로 움직이면 깬다';
/** 어지러워서 겨눈 적을 치지 못할 때 */
export const DIZZY = `어지러워서 아무 적이나 친다. 모두를 때리는 기술을 쓰거나 ${josa(WASHERS, '으로', '로')} 씻는다`;
/** 몸에 밴 한기가 다 찼을 때와, 한 겹만 남았을 때 */
const FROZEN = '한기가 다 찼다. 이대로 턴이 끝나면 언다. 쉬거나 불 기술을 쓰면 녹는다';
const CHILLED = '한기가 차오른다. 한 번 더 맞으면 언다. 쉬거나 불 기술을 쓰면 녹는다';
/** 양을 세는 적 앞에서 내가 다섯 번째가 될 때 */
const LULLED = `지금 움직이면 ${TRAITS.counting.turns}마리째라 잠든다. 쉬거나 자세를 바꿔 차례를 옮긴다`;
/** 수를 읽는 왕에게 지난 턴과 같은 수로 치려 할 때 */
export const FORETOLD = '지난 턴과 같은 수라 읽힌다. 때리지 못하고 되받아 맞는다';
/** 물결을 타는 적을 맹공으로 치려 할 때 */
export const SKIMMED = '물결에 밀려 빗나간다. 맹공 말고 다른 자세로 친다';

/** 이 명령으로 치면 왕이 흘려 낼 때. tag는 단추에, sum은 예상 피해의 자리에, why는 설명 칸에 적는다 */
export function rebuff(b: Battle, u: Unit, order: Order): { tag: string; sum: string; why: string } | null {
  const king = bossUnit(b);
  const fond = king && MOBS[king.mob!].rule;
  if (fond?.kind === 'fetch' && order.cmd.kind === 'skill' && catches(b, u, order.cmd.skill, king!)) return { tag: '공', sum: '받아 문다', why: `공인 줄 알고 받아 문다. ${(king!.mem.gauge ?? 0) + 1 >= fond.tires ? '이번 것까지 물어 오면 지쳐 뻗는다' : `다치지는 않지만 다음 턴에 물고 돌아와 첫 공격이 ${fond.soft}배로 들어간다`}` };
  const f = readerOf(b, u, order);
  if (!f) return null;
  if (MOBS[f.mob!].rule?.kind !== 'bout') return { tag: '읽힘', sum: '읽힌다', why: FORETOLD };
  const rival = seated(b, f.mem.rival);
  const barred = order.cmd.kind === 'combo' ? '한 사람하고만 겨룬다. 둘이 나서면' : rival && rival.uid !== u.uid ? `이번 턴은 ${subject(rival.name)} 겨룬다. 끼어들면` : '방금 겨룬 사람은 받아 주지 않는다. 치면';
  return { tag: '되갚음', sum: '흘린다', why: `${barred} 때리지 못하고 되갚음을 당한다` };
}
/** 한 대에 이만큼 들어가면 딱지가 뒤집힌다 */
const turnsOver = (f: Unit): number => Math.ceil(f.maxHp * TRAITS.flip.at);
/** 이 명령이 겨눈 적에게 거는 나쁜 상태. 칼에 바른 독과, 몸에 밴 재주가 얹는 것까지다 */
function inflicts(u: Unit, stance: StanceId, cmd: Extract<Command, { kind: 'attack' | 'skill' | 'combo' }>, to: Unit): StatusId[] {
  const poison = SKILLS.venom.coat!.status;
  const smeared = has(u, 'venom') ? [poison] : [];
  const fang = u.arts.includes('snakebite') ? poison : undefined;
  const all = ((): (StatusId | undefined)[] => {
    if (cmd.kind === 'combo') return [COMBOS[cmd.combo].gives?.status, COMBOS[cmd.combo].sears && 'burn'];
    if (cmd.kind === 'attack') return stance === 'counter' ? [] : [...smeared, fang];
    const { gives, sting, own, coat, coats, blow } = SKILLS[cmd.skill];
    const ember = blow?.elem === 'fire' && u.arts.includes('ember') ? ARTS.ember.adds.gives.status : undefined;
    return [own ? undefined : gives?.status, sting?.status, coat?.status, ember, ...(coats ? smeared : []), blow ? fang : undefined, ...extrasOf(u, cmd.skill, to).map((g) => g.status)];
  })();
  return [...new Set(all.filter((s) => s !== undefined))].filter((s) => !STATUSES[s].good);
}
/** 이 명령이 겨눈 적에게 들어가지 않거나 덜 듣거나, 튕겨 올라 되갚을 까닭. sum은 예상 피해의 자리에 적는 말이고, 들어가기는 하면 없다 */
export function thwarted(b: Battle, u: Unit, stance: StanceId, cmd: Extract<Command, { kind: 'attack' | 'skill' | 'combo' }>, to: Unit): { sum?: string; why: string } | null {
  if (to.side === u.side) return null;
  const n = forecast(b, u, { stance, cmd }, true);
  if (traitOf(to)?.id === 'refute') {
    /** 뱀의 기운을 받은 사람은 때리기만 해도 독이 묻는다 */
    const fanged = cmd.kind !== 'combo' && u.arts.includes('snakebite');
    const bad = inflicts(u, stance, cmd, to).map((s) => statusOf(s).name);
    if (bad.length > 0) return { why: `${josa(listed(bad), '이', '가')} 나에게 도로 꽂힌다. ${fanged ? '다른 사람이 친다' : '걸지 말고 때리기만 한다'}` };
  }
  // 때리지 않는 기술도 신기루에 걸면 헛것이다
  if (!n && tooSoon(b, u, to, cmd, stance)) {
    const hasty = cmd.kind === 'combo' || (cmd.kind === 'skill' && SKILLS[cmd.skill].swift);
    return { sum: '빗나간다', why: `${to.name}의 신기루만 친다. ${hasty ? '이 수는 늘 먼저 나가니 다른 것으로 친다' : '수비나 반격 자세로 늦게 움직여야 맞는다'}` };
  }
  if (n === null) return null;
  const by = ducks(b, u, to) && !slips(b, to) ? sentry(b, to) : undefined;
  if (n === 0 && by) return { sum: '피한다', why: `${josa(by.name, '이', '가')} 알려 주어 첫 공격은 빗나간다. 가벼운 공격이나 모두를 때리는 기술을 먼저 쓴다` };
  const id = traitOf(to)?.id;
  if (n === 0 && id === 'thick') return { sum: '튕긴다', why: `등딱지에 튕긴다. 한 대에 ${Math.ceil(to.maxHp * TRAITS.thick.by)}만큼은 되어야 들어간다. 더 센 한 방으로 친다` };
  if (n === 0 && id === 'overflow') return { sum: '넘친다', why: '숫자가 넘쳐 체력이 도로 가득 찬다. 더 가벼운 공격으로 끝낸다' };
  if (id === 'flip' && n < to.hp) return { why: `납작 엎드려 ${percent(TRAITS.flip.by)}만 들어간다. 한 대에 ${turnsOver(to)}만큼은 들어가야 뒤집힌다` };
  const lamp = cmd.kind === 'attack' ? (stance === 'counter' ? undefined : borrowed(b, u)) : elemOf(cmd);
  if (id === 'dusky' && to.mem.lit !== b.round && lamp !== 'fire' && lamp !== 'bolt') return { why: `그늘에 숨어 ${percent(TRAITS.dusky.by)}만 들어간다. 누가 불이나 번개를 먼저 써서 비춘다` };
  if (cmd.kind === 'combo') return null;
  const near = cmd.kind === 'attack' ? stance !== 'counter' : SKILLS[cmd.skill].reach === 'near';
  const prey = near && n * SURE < to.hp && springy(b, to) ? pressed({ ...b, units: b.units.map((x) => (x.uid === u.uid ? spentOn(b, x, cmd, to, n) : x)) }, to) : null;
  if (prey) return { why: `튕겨 올라 ${prey.uid === u.uid ? '나를' : josa(prey.name, '을', '를')} 덮친다. 멀리서 치거나 한 번에 쓰러뜨린다` };
  if (used(to, moveNo(cmd, stance))) return { why: `이미 맞아 본 수라 ${percent(TRAITS.adapt.by)}만 듣는다. 아직 쓰지 않은 기술로 친다` };
  const goose = cmd.kind === 'skill' && SKILLS[cmd.skill].blow && SKILLS[cmd.skill].reach === 'any' ? living(b, 'enemy').find((x) => traitOf(x)?.id === 'headwind' && canAct(x)) : undefined;
  if (cmd.kind === 'skill' && SKILLS[cmd.skill].target === 'foes' && !SKILLS[cmd.skill].later) {
    const wall = living(b, 'enemy').find((x) => traitOf(x)?.id === 'windguard' && canAct(x));
    if (wall) return { why: `${josa(wall.name, '이', '가')} 바람을 막아 ${percent(TRAITS.windguard.by)}만 듣는다. ${wall.name}부터 잡거나 하나씩 친다` };
  }
  if (id === 'toss' && to.form === 1) return { why: prone(b) };
  return goose ? { why: `${goose.name}의 맞바람에 ${percent(TRAITS.headwind.by)}만 듣는다. ${goose.name}부터 가까이서 잡는다` } : null;
}
/** 엎어진 윷가락을 겨눌 때 */
const prone = (b: Battle): string => `엎어져 있어 ${percent(TRAITS.toss.by)}만 들어간다${living(b, 'enemy').some((x) => traitOf(x)?.id === 'toss' && x.form !== 1) ? '. 젖혀진 것부터 친다' : ''}`;
/** 요란한 일에 놀라 모두를 들이받을 적이 있을 때 */
export function startles(b: Battle, u: Unit, stance: StanceId, cmd: Extract<Command, { kind: 'skill' | 'combo' }>): string | null {
  if (!rackets(cmd)) return null;
  const wide = cmd.kind === 'skill' ? SKILLS[cmd.skill].target === 'foes' && !SKILLS[cmd.skill].later : COMBOS[cmd.combo].target === 'foes';
  /** 그 한 번에 쓰러질 것은 들이받지 못한다 */
  const falls = (f: Unit): boolean => (wide || f.uid === cmd.target) && (forecast(b, u, { stance, cmd: { ...cmd, target: f.uid } }, true) ?? 0) * SURE >= f.hp;
  const all = startled(b).filter(({ by }) => !falls(by));
  if (all.length === 0) return null;
  const n = Math.round(all.reduce((sum, { by, skill }) => sum + (has(u, 'vajra') ? 0 : plainDamage(b, by, { ...u, stance }, by.atk * MOB_SKILLS[skill].power, { kind: 'skill' })), 0));
  return `요란해서 ${subject(all[0]!.by.name)} 놀란다. 모두를 들이받${n > 0 ? `아 나는 약 ${n}만큼 다친다` : '지만 나는 무적이라 다치지 않는다'}`;
}

/** 이 명령으로 치면 작은 학이 다 접혀 적이 모두 나을 때 */
export function wishes(b: Battle, u: Unit, stance: StanceId, cmd: Extract<Command, { kind: 'attack' | 'skill' | 'combo' }>): string | null {
  const crane = living(b, 'enemy').find((x) => traitOf(x)?.id === 'wish' && canAct(x));
  if (!crane || !assails(cmd) || (cmd.kind === 'attack' && stance === 'counter') || (cmd.kind === 'skill' && SKILLS[cmd.skill].later)) return null;
  const wide = cmd.kind === 'skill' ? SKILLS[cmd.skill].target === 'foes' : cmd.kind === 'combo' && COMBOS[cmd.combo].target === 'foes';
  const all = wide ? (cmd.kind === 'skill' ? skillTargets(b, u, cmd.skill) : reachable(b, u, 'any')) : living(b, 'enemy').filter((x) => x.uid === cmd.target);
  // 이 한 번에 쓰러질 학은 접지 못한다
  if (all.includes(crane) && (forecast(b, u, { stance, cmd: { ...cmd, target: crane.uid } }, true) ?? 0) * SURE >= crane.hp) return null;
  const back = cmd.kind === 'skill' && SKILLS[cmd.skill].through ? all.flatMap((x) => behind(b, x)).length : 0;
  const route = cmd.kind === 'skill' && roves(cmd.skill) && cmd.target ? routeOf(b, u, cmd.skill, cmd.target, stance) : null;
  if (route && route.reduce((sum, r) => sum + (r.to.uid === crane.uid ? r.n : 0), 0) * SURE >= crane.hp) return null;
  const n = route ? route.filter((r) => r.n > 0).length : back + all.reduce((sum, x) => sum + blowsOf(b, u, { ...cmd, target: x.uid }, stance).length, 0);
  const { hits, by } = TRAITS.wish;
  return (crane.mem.folds ?? 0) + n >= hits ? `이대로 치면 ${josa(crane.name, '이', '가')} ${hits}마리를 다 접어 적이 모두 체력을 ${percent(by)} 되찾는다. 그것부터 잡거나 굳힌다` : null;
}

/** 이 적의 큰 한 방을 받는 법. 막아도 뚫는 적이 있다 */
const receive = (f: Unit): string => (pierces(f) ? '막지 말고 먼저 잡는다' : '수비로 받는다');
/** 한 번 끊긴 적이 오기를 부릴 때 */
const clenched = (f: Unit): string => `이를 악물어 끊기지 않는다. ${receive(f)}`;

/** 적의 자세가 무슨 뜻이고 어떻게 맞서는지. mine은 쓸 수 있는 기술, alone은 적이 그 하나뿐인지다 */
export function facing(stance: StanceId, mine: readonly SkillId[], alone = false): string | null {
  // 기본 공격으로 이어지는 기술은 기술인데도 되받아 맞는다
  const close = mine.filter((id) => SKILLS[id].follows).map((id) => SKILLS[id].name);
  const blows = mine.some((id) => SKILLS[id].blow !== undefined);
  switch (stance) {
    case 'assault':
      return '세게 때리고 저도 아프게 맞는다';
    case 'guard':
      return `반만 들어간다${alone ? (blows ? '. 큰 기술은 아껴 둔다' : '') : '. 다른 적부터 친다'}`;
    case 'first':
      return '먼저 움직이지만 빈틈이 있다';
    case 'counter':
      return `가까이서 때리는 사람을 되받아친다. ${!blows ? '이번 턴은 치지 않고 넘긴다' : close.length > 0 ? `${listed(close)} 말고 다른 기술로 친다` : '기술로 친다'}`;
    default:
      return null;
  }
}

/** 쓰러진 사람을 일으킬 물건이 가방에 있으면 그 방법 */
export function revival(b: Battle): string | null {
  const id = ITEM_IDS.find((x) => ITEMS[x].raise && b.bag[x] > 0);
  return id ? `쓰러진 사람은 가방의 ${josa(ITEMS[id].name, '으로', '로')} 일으킨다` : null;
}

export function readStance(b: Battle, u: Unit, f: Unit): string | null {
  // 굳은 적은 되받아치지 못한다
  if (f.stance === 'counter' && !canAct(f)) return null;
  const how = f.side === 'enemy' && !veiled(f) ? facing(readAs(b, f.stance), u.slots, aimable(b, u, 'any').length === 1) : null;
  if (!how) return null;
  const [shown, real] = [STANCES[posture(f)].name, STANCES[f.stance].name];
  return `${shown === real ? `${real} 자세다` : `${shown}처럼 보이지만 ${josa(real, '이다', '다')}`}. ${how}`;
}

/** 이 꽃이 피면 벌어지는 일 */
function fruit(id: MobSkillId): string {
  const { heal, gives, power } = MOB_SKILLS[id];
  const state = gives && statusOf(gives.status).name;
  if (heal) return '적이 모두 낫는다';
  return power > 0 ? `모두 ${state ? `다치고 ${state}에 걸린다` : '다친다'}` : `적이 모두 ${josa(state!, '을', '를')} 얻는다`;
}

/** 타고난 성질이 이미 제 몫을 다했는지. 다 깨진 껍데기, 갈라진 반쪽, 들통난 위장, 깨어난 느긋한 것, 한 번 살아난 불씨, 다 뭉친 덩이, 둥지를 차지한 새끼, 들킨 우렁이, 이미 되돌리거나 넘친 숫자가 그렇다 */
const done = ({ mem, spent, form }: Unit, id: TraitId): boolean =>
  mem.half === 1 || ((id === 'undo' || id === 'overflow') && spent.includes(id)) || id === 'usurp' || (id === 'cook' && mem.seen === 1) || (id === 'clump' && form > 0) || ((id === 'shell' || id === 'peel') && !mem.shell) || (id === 'lurk' && !mem.lurk) || (id === 'lazy' && mem.stirred === 1) || (id === 'rise' && spent.includes(id) && !mem.embers);
/** 성질의 지금 형편에 따라 달라지는 말. 여느 때처럼 맞서면 되면 null */
function condition(b: Battle, f: Unit, id: TraitId): string | null {
  switch (id) {
    case 'late': {
      const held = Math.round((f.mem.due ?? 0) + (f.mem.put ?? 0));
      const left = Math.ceil(leftOf(f));
      if (held === 0) return '맞은 피해가 다음 턴이 끝날 때 한꺼번에 들어간다';
      return left > 0 ? `${held}만큼 밀려 있다. ${left}만큼 더 때려 두면 쓰러진다` : '넉넉히 때려 두었다. 곧 쓰러지니 다른 적을 친다';
    }
    case 'overflow':
      return f.hp * TRAITS.overflow.by < f.maxHp ? `한 방에 ${josa(String(Math.round(f.hp * TRAITS.overflow.by)), '을', '를')} 넘기면 도로 가득 찬다. 가벼운 공격으로 끝낸다` : null;
    case 'unwind':
      return f.form === 1 ? '도로 감느라 멎어 있다. 지금 몰아친다' : null;
    case 'charger':
      return f.form === 1 ? '전구가 나가 있다. 다시 켜지기 전에 다른 기계를 친다' : null;
    case 'mirage':
      return f.form === 0 || !canAct(f) ? '지금은 걷혀 있어 누가 쳐도 맞는다' : null;
    case 'lookout':
      return f.mem.called === b.round ? '이번 턴에는 이미 알렸다. 이제 제대로 들어간다' : null;
    case 'rolling':
      return canAct(f) && f.plan?.kind === 'skill' ? `이번에는 ${rowOf(f)}을 덮친다. 그 줄이 모두 수비로 받으면 공이 부서진다` : null;
    case 'counting': {
      const left = TRAITS.counting.turns - (f.mem.count ?? 0);
      return tallier(b)?.uid === f.uid ? `${left === 1 ? '바로 다음에' : `앞으로 ${left}번째로`} 움직이는 사람이 잠든다. 쉬는 것은 세지 않는다` : null;
    }
    case 'testrun':
      return runsLeft(f) > 0 ? `앞으로 ${runsLeft(f)}번 더 가득 찬다. 한 턴 안에 쓰러뜨린다` : '더는 채우지 못한다';
    case 'wish':
      if (!canAct(f)) return living(b, 'enemy').some((x) => traitOf(x)?.id === 'wish' && canAct(x)) ? '굳어 있는 동안에는 곁의 것이 이어서 접는다' : '굳어 있어 접지 못한다. 지금은 여러 번 쳐도 된다';
      return f.mem.folds ? `${TRAITS.wish.hits - f.mem.folds}대만 더 치면 적이 모두 낫는다. 먼저 잡거나 굳힌다` : null;
    case 'flip':
      return `한 대에 ${turnsOver(f)}만큼 들어가면 뒤집혀 쓰러진다. 그보다 약하면 ${percent(TRAITS.flip.by)}만 다친다`;
    case 'spring':
      return springy(b, f) ? null : '지금은 튀지 못한다. 가까이서 쳐도 된다';
    case 'famine':
      return palled(b, 'famine') ? null : '굳어 있어 지금은 제대로 낫는다';
    case 'unstring':
      return palled(b, 'unstring') ? null : '굳어 있어 지금은 노리개가 듣는다';
    case 'namecall': {
      const prey = seated(b, f.mem.victim);
      return prey && callersOf(b, prey).includes(f) ? `이번에는 ${josa(prey.name, '을', '를')} 부른다. 그 사람이 나서서 치면 홀린다` : null;
    }
    case 'hiccup':
      return f.mem.hic === b.round ? '지금 딸꾹질을 한다. 몰아친다' : null;
    case 'dice':
      return f.mem.eyeAt !== b.round ? null : f.mem.eye === 1 ? '헛디뎌 비틀거린다. 지금 몰아친다' : `이번 눈은 ${josa(String(f.mem.eye), '이다', '다')}. 눈이 클수록 아프게 때린다`;
    case 'mellow':
      return f.form === 1 ? `다 익었다. 지금 쓰러뜨리면 모두 체력을 ${percent(TRAITS.mellow.by)} 되찾는다` : `${f.mem.left}턴이 지나면 익는다. 그 뒤에 쓰러뜨리면 모두 체력을 되찾는다`;
    case 'toss':
      return f.mem.alike ? `모두 ${f.form === 1 ? '엎어져' : '젖혀져'} 한 번씩 더 때린다. 수비로 받는다` : f.form === 1 ? prone(b) : '젖혀져 있어 제대로 들어간다';
    case 'peel':
      return `껍질이 ${f.mem.shell}겹 남았다. 가까이서 벗기면 눈물이 나 앞이 흐려진다`;
    case 'aloof':
      return f.mem.stirred ? `성이 나서 ${TRAITS.aloof.hits}번씩 할퀸다` : `${living(b, 'enemy').every(departs) ? '이번 턴이 끝나면' : `${f.mem.left}턴 뒤에`} 선물을 두고 떠난다. 건드리지 않는다`;
    case 'parted':
      return living(b, 'enemy').some((x) => x !== f && x.mob === f.mob) || !b.units.some((x) => x !== f && x.mob === f.mob) ? null : `혼자 남아 ${canAct(f) ? '이번 턴이 끝나면 떠난다' : '떠나려 하지만 지금은 굳어 있다'}. 얻을 것이 있으면 지금 잡는다`;
    case 'juggle': {
      const n = kicks(b, null, f);
      return n > 0 ? `먼저 친 사람이 ${n}명이라 ${Math.min(TRAITS.juggle.most, 1 + TRAITS.juggle.by * n)}배로 들어간다. 가장 센 사람이 맨 나중에 친다` : null;
    }
    case 'sworn': {
      const prey = seated(b, f.mem.sworn);
      return prey && f.tell?.target === prey.uid ? `지금은 ${josa(prey.name, '을', '를')} 쫓는다. 튼튼한 사람이 마지막에 치면 그쪽으로 돌아선다` : null;
    }
    case 'dusky':
      return f.mem.lit === b.round ? '불빛이 비추고 있다. 이번 턴에는 누가 쳐도 온전히 들어간다' : null;
    case 'vane':
      return `지금은 ${rowOf(f)}을 본다. ${f.mem.side === 1 ? '앞줄' : '뒷줄'}이 치면 ${TRAITS.vane.by}배로 들어간다`;
    case 'beg':
      return f.form === 1 ? '먹을 것을 쳐다보느라 덤비지 않는다' : null;
    case 'fry':
      return f.mem.cooked ? `한쪽이 익었다. 불 기술로 한 번 더 지지면 바로 쓰러지고 모두 체력을 ${percent(TRAITS.fry.by)} 되찾는다` : null;
    case 'piggy':
      return f.form === 1 ? `배가 불렀다. 지금 깨뜨리면 삼킨 것보다 ${percent(TRAITS.piggy.by)} 더 나온다` : f.mem.gulps ? `${TRAITS.piggy.hits - f.mem.gulps}번 더 삼키면 배가 부른다. 그때 깨뜨린다` : null;
    case 'lucky': {
      const trait = traitOf(f);
      const luck = LUCKS[f.form];
      return luck === 'none' ? '이번 턴에 쓰러뜨리면 꽝이다. 다음 턴에는 돈이 나온다' : `이번 턴에 쓰러뜨리면 ${luck === 'coins' ? '돈이' : josa(ITEMS[trait?.id === 'lucky' ? trait.item : 'meat'].name, '이', '가')} 나온다`;
    }
    case 'whirl':
    case 'ram':
    case 'pound':
    case 'moonpick': {
      const to = b.units.find((x) => x.uid === f.tell?.target);
      if (id === 'ram' && rests(b, f)) return f.form === 1 ? '이마를 싸쥐고 쉰다. 지금 몰아친다' : '잠들어 이번 턴을 쉰다';
      if (!to) return null;
      if (id === 'whirl') return `지금은 ${josa(to.name, '을', '를')} 겨눈다. 칠 때마다 옆 사람에게로 넘어간다`;
      // 워낭 소리를 들었으면 이마로 받지 않고 울린 사람을 그냥 친다
      if (id === 'ram' && f.plan?.kind !== 'skill') return `${josa(to.name, '을', '를')} 그냥 친다. 이번에는 이마로 받지 않는다`;
      if (id === 'ram') return `${josa(to.name, '을', '를')} 받으려 한다. 그 사람이 맹공 자세면 이마를 찧고 무너진다`;
      if (id === 'moonpick') return soundest(living(b, 'ally')).includes(to) ? `지금은 ${josa(to.name, '을', '를')} 노린다. 가장 온전한 사람을 고른다` : '노리던 사람이 다쳐 더 온전한 사람을 고른다';
      return f.plan?.kind === 'idle' ? `번쩍 들렸다. 다음 턴에 ${josa(to.name, '을', '를')} 내리찍는다` : `${josa(to.name, '을', '를')} 내리찍는다. 수비로 받으면 튕겨 나가 적이 다친다`;
    }
    case 'savory':
      return gluttons(b, f).length > 0 ? null : '지금은 뜯어 먹을 적이 없다. 불 기술도 여느 때와 같다';
    case 'leaky':
      return f.mem.holes ? `구멍이 ${f.mem.holes}개 났다. ${TRAITS.leaky.hits - f.mem.holes}명이 더 치면 쓰러진다` : null;
    case 'scoop': {
      // 여럿이면 하나만 적고 나머지는 센다
      const kept = living(b, 'ally').flatMap((x) => x.slots.filter((s) => keptIn(x, s) === seatOf(b, f)).map((s) => `${x.name}의 ${SKILLS[s].name}`));
      if (kept.length === 0) return null;
      return `${josa(`${kept[0]!}${kept.length > 1 ? ` 말고도 ${kept.length - 1}개` : ''}`, '을', '를')} 담고 있다. 쓰러뜨리면 바로 돌아온다`;
    }
    case 'dough':
      return f.mem.taut ? '늘어나서 앞줄을 후려치려 한다. 가까이서와 멀리서 함께 치면 끊어진다' : null;
    case 'hoist': {
      const hung = hungBy(b, f);
      return !hung ? null : f.form === 1 ? `지금은 썩은 줄이다. 치면 ${josa(hung.name, '이', '가')} 떨어져 무너진다` : `지금은 튼튼한 줄이다. 다음 턴에 썩은 줄이 온다`;
    }
    case 'tipover':
      return (f.mem.tipped ?? 0) >= b.round ? '엎어져 있다. 지금은 어떤 자세로 쳐도 온전히 듣는다' : `한 턴에 ${topplers(b)}명이 맹공으로 치면 엎어져 다음 턴까지 쉰다`;
    case 'puppet':
    case 'sieve':
    case 'windguard':
    case 'hitch':
    case 'harbor':
    case 'snarl':
    case 'reel':
      return canAct(f) ? null : '굳어 있어 지금은 아무것도 못 한다';
    default:
      return null;
  }
}
/** 이번에 덮칠 줄 */
const rowOf = (f: Unit): string => (f.mem.side === 1 ? '뒷줄' : '앞줄');
/** 겨눈 적이 타고난 성질과 맞서는 법. u는 겨눈 사람이다 */
export function readNature(b: Battle, f: Unit, u?: Unit): string | null {
  const trait = traitOf(f);
  if (watched(b, f)) {
    const lamp = living(b, 'enemy').find((x) => traitOf(x)?.id === 'vigil')!;
    return `등불이 켜진 동안에는 쓰러지지 않고 체력 1로 버틴다. ${lamp.name}부터 잡거나 얼린다`;
  }
  if (f.mem.shell && wrapOf(f)) return wrapOf(f) === 'silk' ? '실에 감싸여 다음 한 대를 막는다. 가벼운 공격으로 먼저 벗긴다' : `붙은 부품이 앞으로 ${f.mem.shell}대를 막는다. 가벼운 공격으로 먼저 떼어 낸다`;
  if (!trait || done(f, trait.id)) return null;
  const { name, tip } = traitDef(trait.id);
  if (MOBS[f.mob!].trait?.id === 'todo') return `지금은 ${name}. ${trait.id === 'nimble' && !slips(b, f) ? '이미 피해서 이제는 맞는다' : ended(tip)}`;
  if (trait.id === 'nimble' && !slips(b, f)) return `${name}. 지금은 피하지 못한다`;
  if (trait.id === 'cling' && !hangs(f)) return `${name}. 지금은 바닥에 있어 가까이서도 닿는다`;
  if (trait.id === 'stubborn' && u && f.mem.knew === seatOf(b, u)) return `${name}. 마지막에 때린 것이 나라서 ${percent(TRAITS.stubborn.by)}만 듣는다. 다른 사람이 때린다`;
  if (trait.id === 'battery' && f.form === 1) return `${name}. 불이 켜져 있다. 가까이서 때리면 저려서 움직이지 못한다. 멀리서 친다`;
  if (trait.id === 'upstream' && f.form === 1) return `${name}. 붉게 물들어 세졌다. 한 대라도 때리면 도로 내려온다`;
  if (trait.id === 'rehome' && f.form === 1) return `${name}. 지금은 맨몸이다. 새 집을 쓰기 전에 몰아친다`;
  const now = condition(b, f, trait.id);
  if (now) return `${name}. ${now}`;
  const next = trait.id === 'queue' ? placed(b, f) : undefined;
  if (next) {
    const end = trait.id === 'queue' && trait.last ? '맨 뒤' : '맨 앞';
    return has(next, 'hide') ? `${name}. ${end}에 선 ${subject(next.name)} 숨어 있어 다른 사람을 문다` : `${name}. ${end}에 선 사람만 문다. 지금대로면 ${josa(next.name, '이다', '다')}`;
  }
  return `${name}. ${trait.id === 'bloom' ? `피면 ${fruit(trait.skill)}. ` : ''}${ended(tip)}`;
}

/** 하는 일이 저마다 다른 꽃봉오리가 섰을 때. 봉오리를 겨누었으면 그것이 하는 일을, 아니면 어디서 보는지를 알린다 */
export function choosing(b: Battle, aimed: Unit | null): string | null {
  const buds = living(b, 'enemy').filter((x) => traitOf(x)?.id === 'bloom');
  const bud = buds.find((x) => x.uid === aimed?.uid);
  return bud ? readNature(b, bud) : buds.length > 0 ? '꽃봉오리마다 하는 일이 다르다. 정보에서 보고 곤란한 것부터 꺾는다' : null;
}

/** 어떤 것이 더 듣고 덜 듣는지. 모두 똑같이 들으면 null */
export function tastes(bane: Bane): string | null {
  const names = (want: (rate: number) => boolean): string => (Object.entries(bane) as [Elem, number][]).filter(([, rate]) => want(rate)).map(([e]) => ELEMS[e]).join(', ');
  const [weak, hard] = [names((n) => n > 1), names((n) => n < 1)];
  if (weak && hard) return `${josa(weak, '이', '가')} 잘 듣고 ${josa(hard, '은', '는')} 덜 듣는다`;
  return weak ? `${josa(weak, '이', '가')} 잘 듣는다` : hard ? `${josa(hard, '은', '는')} 덜 듣는다` : null;
}

/** 끼운 것 가운데 지금 쓸 수 있고 want에 맞는 기술. 앞사람이 마력을 채워 주기로 했으면 스스로 채우는 기술은 뺀다 */
const usable = (b: Battle, u: Unit, want: (s: SkillDef) => boolean): SkillId[] =>
  u.slots.filter((id) => want(SKILLS[id]) && blockedBy(b, SKILLS[id].refills ? unitOf(b, u.uid) : u, id) === null);
const stuns = (s: SkillDef): boolean => s.gives?.status === 'stun';
/** 숫자가 가장 큰 것 */
const top = (ids: SkillId[], n: (id: SkillId) => number): SkillId | null => ids.reduce<SkillId | null>((a, id) => (a === null || n(id) > n(a) ? id : a), null);

/** 곧바로 들어가는 기술 가운데 그 적이 가장 아파할 것. 체력을 모두 거는 기술은 끝낼 수 있을 때만 친다 */
function hardest(b: Battle, u: Unit, to: Unit): SkillId | null {
  const worth = (id: SkillId): number => forecast(b, u, { stance: 'normal', cmd: { kind: 'skill', skill: id, target: to.uid } }) ?? 0;
  const ids = usable(b, u, (s) => s.blow !== undefined && !s.later).filter((id) => !wastesHide(u, id) && skillTargets(b, u, id).includes(to));
  return top(ids.filter((id) => (SKILLS[id].hpCost ?? 0) < 1 || worth(id) >= to.hp), worth);
}

/** 왕이 기술을 쓰지 말라고 하는 턴인지 */
function curbed(b: Battle): boolean {
  const lord = bossUnit(b);
  const rule = lord && MOBS[lord.mob!].rule;
  return rule?.kind === 'lesson' && canAct(lord!) && bannedBy(lord!, rule) === 'craft';
}
/** 주술사가 처음부터 골라 두는 술법. 값이 가장 싼 것이고, 없으면 나중에 떨어지는 것, 그것도 없으면 넘치지 않게 마력을 채우는 것이다. 모두 거는 필살기는 직접 고르게 둔다 */
export function bolt(b: Battle, u: Unit): SkillId | null {
  if (curbed(b)) return null;
  const cheap = (want: (s: SkillDef) => boolean): SkillId | null => top(usable(b, u, (s) => s.blow !== undefined && !s.mpShare && want(s)), (id) => -mpCost(u, id));
  return cheap((s) => !s.later && !s.hpCost) ?? cheap((s) => s.later === true) ?? cheap((s) => s.refills !== undefined && u.mp / u.maxMp <= 1 - s.refills);
}
/** 이 적이 모으는 기를 끊을 기술. 닿는 것 가운데 값이 싼 것이다. 떠 있는 적에게는 땅을 흔드는 기술이 닿지 않는다 */
const cutter = (b: Battle, u: Unit, f: Unit): SkillId | null =>
  loaded(f) ? top(usable(b, u, (s) => s.cuts === true).filter((id) => skillTargets(b, u, id).includes(f)), (id) => -mpCost(u, id)) : null;
/** 다음 턴에 이 적이 모은 기를 끊을 수 있는 기술. 적이 기를 모으는 동안 아껴 둔다. 날아오를 적은 그때 닿는 기술이어야 한다 */
function spareCut(b: Battle, u: Unit, f: Unit): SkillId | undefined {
  const soon = structuredClone(b);
  if (f.mob && (MOBS[f.mob].rule?.kind === 'sky' || traitOf(f)?.id === 'vault')) setStatus([], unitOf(soon, f.uid), 'aloft', 1);
  return u.slots.find((id) => {
    const me = { ...u, cooldown: { ...u.cooldown, [id]: (u.cooldown[id] ?? 0) - 1 } };
    return SKILLS[id].cuts && blockedBy(soon, me, id) === null && skillTargets(soon, me, id).some((x) => x.uid === f.uid);
  });
}

/** 빛이 이만큼 찬 여의주부터 깨러 간다 */
const LIT = 2;
/** 빛이 차오르는 여의주와 거기에 쓸 기술. 다음 턴이면 다 차는 여의주는 깨기보다 마비로 멎게 한다 */
export function shatter(b: Battle, u: Unit): { orb: Unit; skill: SkillId | null } | null {
  const orb = living(b, 'enemy').find((f) => f.mob === 'orb' && (f.mem.light ?? 0) >= LIT);
  if (!orb) return null;
  const stay = brimming(orb) && !has(orb, 'steady') && !has(orb, 'stun') ? usable(b, u, stuns)[0] : undefined;
  // 닿는 기술이 없으면 앞의 이무기를 가르며 뒤의 여의주까지 친다
  return { orb, skill: stay ?? hardest(b, u, orb) ?? usable(b, u, (s) => s.through !== undefined)[0] ?? null };
}

/** 이 기술이면 지난번에 치던 적보다 먼저 겨눌 적. 기를 끊을 적, 깨야 할 여의주, 연계의 표시가 붙은 적의 차례다. 사람에게 걸린 연계는 누구를 쳐도 터진다 */
export function dueFoe(b: Battle, u: Unit, skill: SkillId, links: ReturnType<typeof readyLinks>, list: readonly Unit[]): Unit | undefined {
  const cut = SKILLS[skill].cuts ? list.find(loaded) : undefined;
  if (cut) return cut;
  const lit = shatter(b, u);
  if (lit?.skill === skill && list.includes(lit.orb)) return lit.orb;
  if (skill === pitch(b, u)) return list.find((x) => x.mob === b.boss);
  return list.find((x) => links.some((l) => l.skill === skill && l.link.on === 'foe' && l.to.uid === x.uid));
}

/** 불가살이를 고치기 전 세 턴 동안의 말. 상처가 아무는 것은 보고 나서야 안다 */
const HOPELESS = ['아무도 뚫지 못한 쇠껍질이다. 있는 힘껏 친다', '상처가 모두 아물었다. 뭔가 이상하다', '상처가 턴마다 아문다. 지금은 버틴다'];

/** 체력이 이만큼 남은 동료부터 살린다 */
const FAINT = 0.45;
const faint = (b: Battle): Unit | null => {
  const low = weakest(around(b, 'ally'));
  return low && ratio(low) < FAINT ? low : null;
};

/** 주인이나 왕이 무너져 있는지 */
export const toppled = (b: Battle): boolean => ((f) => f !== null && has(f, 'broken'))(bossUnit(b));
/** 지난 턴에서 이어 받을 자세. 무너졌던 주인이나 왕이 일어섰으면, 틈을 보고 잡은 맹공은 보통으로 되돌린다 */
export const carried = (pose: StanceId, was: boolean, now: boolean): StanceId => (was && !now && pose === 'assault' ? 'normal' : pose);

/** 때리지 않고 적을 더 아프게 맞게만 하는 기술 */
const softens = (s: SkillDef): boolean => !s.blow && s.target === 'enemy' && s.gives !== undefined && (statusOf(s.gives.status).takes ?? 1) > 1;

/** 왕이 이 사람의 손놀림을 엿볼 때 */
export function pickedOff(b: Battle, u: Unit): string | null {
  const lord = bossUnit(b);
  const rule = lord && MOBS[lord.mob!].rule;
  return rule?.kind === 'robber' && eyed(b, lord!)?.uid === u.uid ? '내 손놀림을 엿본다. 내가 쓰는 기술은 다음 턴에 빼앗긴다. 아쉽지 않은 기술을 보여 준다' : null;
}

/** 불을 쓰면 몸을 던질 적이 있을 때 */
export function lures(b: Battle, u: Unit, skill: SkillId, { stance, target }: { stance: StanceId; target?: string }): string | null {
  const s = SKILLS[skill];
  if (s.blow?.elem !== 'fire') return null;
  /** 그 불에 먼저 쓰러질 것은 달려들지 못한다 */
  const falls = (f: Unit): boolean => !s.later && (s.target === 'foes' || f.uid === target) && (forecast(b, u, { stance, cmd: { kind: 'skill', skill, target: f.uid } }) ?? 0) * SURE >= f.hp;
  const dives = living(b, 'enemy').flatMap((f) => {
    const d = falls(f) ? null : dive(b, f, u);
    return d ? [{ ...d, name: f.name }] : [];
  });
  const [first] = dives;
  if (!first) return null;
  const { to, name } = first;
  const n = Math.round(dives.reduce((sum, d) => sum + d.n, 0));
  return `${name} ${dives.length}마리가 ${to.uid === u.uid ? '나' : to.name}에게 온몸을 던지고 진다. ${n > 0 ? `약 ${n}만큼 다친다` : '무적이라 다치지 않는다'}`;
}

/** 번개를 먹고 세지는 적에게 번개가 닿을 때 */
export function feedsOn(b: Battle, u: Unit, cmd: Extract<Command, { kind: 'skill' | 'combo' }>): string | null {
  if (elemOf(cmd) !== 'bolt') return null;
  const [{ target }, pool] = cmd.kind === 'skill' ? [SKILLS[cmd.skill], skillTargets(b, u, cmd.skill)] : [COMBOS[cmd.combo], reachable(b, u, 'any')];
  const f = pool.find((x) => (target === 'foes' || x.uid === cmd.target) && soaks(x, 'bolt'));
  return f ? `${subject(f.name)} ${f.form === 1 ? '불이 켜져 있어 번개로는 다치지 않는다' : '번개를 먹고 불이 켜진다. 켜지면 더 아프게 때린다'}. 다른 기술로 친다` : null;
}

/** 공을 물어 오는 왕에게 던질 기술. 물리면 듣지 않으므로, 곧 다시 쓰거나 약한 것이다 */
function pitch(b: Battle, u: Unit): SkillId | null {
  const king = bossUnit(b);
  if (!king || MOBS[king.mob!].rule?.kind !== 'fetch') return null;
  return top(usable(b, u, (s) => !s.finisher).filter((id) => catches(b, u, id, king) && skillTargets(b, u, id).includes(king)), (id) => -SKILLS[id].wait * force(u, SKILLS[id].blow!));
}

/** 지금 권하는 기술. 단추를 반짝이고, 사람을 살리는 것이면 처음부터 골라 둔다. 가만히 있어야 하거나 기술을 쓰지 말라는 턴에는 권하지 않는다. turn은 내 차례가 왔을 때의 싸움이다 */
export function urge(b: Battle, u: Unit, given: Orders = {}, turn = b): SkillId | null {
  if (called(b, u) || packed(turn, u, given) || curbed(turn)) return null;
  const cure = faint(b) && top(usable(b, u, (s) => s.mend !== undefined), (id) => healPower(u, id));
  const lift = usable(b, u, (s) => s.raise !== undefined)[0];
  // 살릴 사람이 위험하면 저부터 고친다
  if (lift && !(cure && ratio(unitOf(b, u.uid)) < FAINT)) return lift;
  if (cure) return cure;
  const cut = living(b, 'enemy').map((f) => cutter(b, u, f)).find((id) => id !== null);
  if (cut) return cut;
  const ball = pitch(b, u);
  if (ball) return ball;
  const lord = living(b, 'enemy').find((f) => f.mob === b.boss && has(f, 'broken'));
  if (!lord) return shatter(b, u)?.skill ?? null;
  // 더 아프게 맞게 하는 것부터 걸어 모두의 한 방을 키운다
  const softener = usable(b, u, (s) => softens(s) && !has(lord, s.gives!.status)).find((id) => skillTargets(b, u, id).includes(lord));
  if (softener) return softener;
  // 연타를 걸어 두었으면 그냥 치는 것이 더 아플 수 있다
  const best = hardest(b, u, lord);
  const worth = (cmd: Command): number => forecast(b, u, { stance: 'assault', cmd }) ?? 0;
  return best && worth({ kind: 'skill', skill: best, target: lord.uid }) > worth({ kind: 'attack', target: lord.uid }) ? best : null;
}

/** 앞사람이 고른 일까지 벌어진 뒤로 그려 본 내 차례. 앞사람들보다 먼저 움직이는지가 자세에 따라 달라지므로, 자세를 바꿀 때마다 다시 그린다 */
export function foreseen(b: Battle, u: Unit, given: Orders, stance: StanceId): { soon: View; early: number; links: ReturnType<typeof readyLinks> } {
  const soon = look(b, u, given, { stance, cmd: { kind: 'rest' } });
  // 매복처럼 누구보다 먼저 나가는 기술은 도사가 마력을 채우기 전에 나간다
  const swift = soon.me.mp !== u.mp ? u.slots.find((id) => SKILLS[id].swift) : undefined;
  const early = swift ? look(b, u, given, { stance, cmd: { kind: 'skill', skill: swift } }).me.mp : soon.me.mp;
  const links = called(b, u) || curbed(soon.turn) ? [] : readyLinks(b, { ...u, mp: soon.me.mp }, soon.b).filter(({ skill }) => blockedBy(b, primed({ u, soon, early }, skill), skill) === null);
  return { soon, early, links };
}
/** 이 기술을 쓸 차례의 마력을 지닌 나. 도사가 먼저 나서면 그 사이에 찬다 */
export const primed = ({ u, soon, early }: { u: Unit; soon: View; early: number }, id: SkillId): Unit => ({ ...u, mp: SKILLS[id].swift ? early : soon.me.mp });

/** 앞사람이 걸어 둔 것을 터뜨릴 수 있을 때 */
export function chain(b: Battle, u: Unit, all = called(b, u) ? [] : readyLinks(b, u)): string | null {
  // 적에게 붙은 표시는 그 적을 쳐야 터지므로 먼저 알린다
  const l = all.find((x) => x.link.on === 'foe') ?? all[0];
  return l ? `${josa(SKILLS[l.skill].name, '을', '를')} 쓰면 ${josa(l.link.name, '이', '가')} 터진다. ${l.link.then}` : null;
}

/** 여의주의 빛이 차오를 때. 닿지 않는 사람에게는 닿는 길을 알려 준다 */
function light(b: Battle, u: Unit): string | null {
  const found = shatter(b, u);
  if (!found) return null;
  const { orb, skill } = found;
  const now = `여의주에 빛이 찬다(${orb.mem.light}/${ORB_FULL})`;
  if (skill && stuns(SKILLS[skill])) return `${now}. 여의주에 ${josa(SKILLS[skill].name, '을', '를')} 걸면 빛이 한 턴 멎는다`;
  if (skill && SKILLS[skill].through) return `${now}. ${josa(SKILLS[skill].name, '으로', '로')} 이무기를 치면 뒤의 여의주까지 가른다`;
  if (skill) return `${now}. 다 차기 전에 ${josa(SKILLS[skill].name, '으로', '로')} 깨뜨린다`;
  const rogue = u.cls === 'warrior' && living(b, 'ally').find((x) => x.cls === 'rogue' && ready(b, u, x));
  return `${now}. ${rogue ? `${josa(rogue.name, '과', '와')} ${josa(COMBOS.cross.name, '을', '를')} 쓰면 여의주에도 닿는다` : '여의주는 동료에게 맡기고 이무기를 친다'}`;
}

/** 고친 뒤의 불가살이. 불이 약점이고, 기세가 빨리 차는 싸움이다 */
function rally(b: Battle, u: Unit, lord: Unit): string | null {
  const weak = '쇠를 먹는 짐승이라 불에 약하다';
  const mage = living(b, 'ally').find((x) => x.cls === 'mage');
  if (b.momentum >= FULL && mage && (u.cls === 'warrior' || u.cls === 'rogue') && ready(b, u, mage)) return `기세가 가득 찼다. ${josa(mage.name, '과', '와')} ${josa(comboOf(u.cls, 'mage').name, '을', '를')} 쓴다. 불에 약하다`;
  // 불을 쓰지 못하는 사람에게 내내 같은 말을 하지 않는다
  return u.cls === 'mage' || b.round - (lord.mem.since ?? 0) <= 2 ? weak : null;
}

/** 적 하나를 풀어 쓸 때 함께 보는 것 */
interface Eye {
  /** 모은 기를 지금 끊을 수 있는 기술의 이름 */
  cut: string | null;
  /** 마비시키는 기술과 눈길을 끄는 기술 */
  hold: SkillId | undefined;
  lure: SkillId | undefined;
  who(uid: string | undefined): string;
  /** 기를 모으려는 적에게 다음 턴에 할 일 */
  brace(f: Unit, otherwise?: string): string;
}

/** 큰 한 방이 올 때. 끊을 수 있으면 끊고, 아니면 노려진 사람이 수비로 받는다 */
const parry = (u: Unit, to: string | undefined, { cut, who }: Eye, act: (name: string) => string, [broken, held]: [string, string]): string =>
  cut ? `${act(who(to))}. 선공 자세로 ${josa(cut, '을', '를')} 쓰면 ${broken}` : `${act(who(to))}. ${to === u.uid ? '' : '그 사람이 '}수비로 받으면 ${held}`;

/** 술래 앞에서 움직여도 되는 수가 이미 찼을 때 */
function crowded(u: Unit, f: Unit, given: Orders): string | null {
  const n = Object.entries(given).filter(([uid]) => uid !== u.uid).reduce((sum, [, o]) => sum + movers(o), 0);
  return n >= f.mem.quota! ? `${n}명이 나서기로 했다. 나까지 움직이면 늦은 쪽이 물린다. 쉬거나 반격 자세로 기다린다` : null;
}
/** 술래가 돌아보기 전에 움직일 사람이 다 차서, 나까지 나서면 물리는 턴인지 */
export function packed(b: Battle, u: Unit, given: Orders): boolean {
  const f = bossUnit(b);
  return f !== null && MOBS[f.mob!].rule?.kind === 'redlight' && looksIn(f) !== null && crowded(u, f, given) !== null;
}
/** 한 사람하고만 겨루는 왕이 이번 턴에 나를 받아 주지 않는지. 나보다 늦게 나설 사람과 겨루기로 했어도 둘 가운데 하나는 되갚음을 당한다 */
export function spurned(b: Battle, u: Unit, turn = b): boolean {
  const f = bossUnit(turn);
  return f !== null && spurns(turn, u, { ...f, mem: { ...f.mem, rival: unitOf(b, f.uid).mem.rival ?? 0 } });
}
/** 내가 때리지 않아도 이번 턴에 쌓일 눈을 뺀, 무너지기까지 남은 칸. 나보다 늦게 때릴 사람과 발을 구르려는 왕의 몫이다 */
function snowRoom(b: Battle, u: Unit, f: Unit, rule: Avalanche, given: Orders): number {
  const late = Object.entries(given).filter(([uid]) => uid !== u.uid).reduce((sum, [uid, o]) => sum + strikers(b, f, { [uid]: o }).filter((x) => x.mem.snowed !== b.round).length * snowBy(rule, o.cmd), 0);
  return snowLeft(f, rule) - late - (casts(f, rule.stomp) && canAct(f) ? rule.heaps : 0);
}
const SLIDES = '이번 턴이 끝나면 눈이 무너져 모두를 덮친다. 수비로 받는다';
/** 왕이나 땅속의 적이 이번 턴에 하려는 큰일 */
function menace(b: Battle, u: Unit, f: Unit, eye: Eye, given: Orders): string | null {
  const p = f.plan;
  if (!f.mob || !p || p.kind === 'idle' || p.kind === 'flee') return null;
  const { rule, trait } = MOBS[f.mob];
  const to = p.target;
  const full = rule?.kind === 'redlight' && looksIn(f) !== null ? crowded(u, f, given) : null;
  if (full) return full;
  if (rule?.kind === 'avalanche' && !f.mem.down && snowRoom(b, u, f, rule, given) <= 0) return SLIDES;
  if (p.kind === 'attack') {
    if (rule?.kind !== 'pack' || !f.tell?.target) return null;
    return to === u.uid ? '모두 나를 노린다. 수비로 받는다' : `모두 ${josa(eye.who(to), '을', '를')} 노린다. ${eye.lure ? `${josa(SKILLS[eye.lure].name, '을', '를')} 쓰면 나에게 쏠린다` : '그 사람은 수비로 받는다'}`;
  }
  /** 이번 턴에 벼르고 다음 턴에 벌일 일 */
  const soon = (ready: string, does: string): string => `${ready}. 다음 턴에 ${josa(eye.who(to), '을', '를')} ${does}${eye.brace(f, '. 수비로 받는다')}`;
  if (rule?.kind === 'swallow' && p.skill === rule.gulp) {
    if (p.kind === 'charge') return soon(rule.says.ready, '삼킨다');
    if (!f.charging) {
      const prey = b.units.find((x) => x.uid === to);
      return prey && rule.lures && has(prey, rule.lures) ? `${subject(eye.who(to))} 홀려서 제 발로 들어간다. 그 전에 ${josa(WASHERS, '으로', '로')} 씻는다` : null;
    }
    return parry(u, to, eye, (name) => `${josa(name, '을', '를')} 삼키려 한다`, ['끊긴다', '턱이 빠진다']);
  }
  if (rule?.kind === 'web' && p.skill === rule.bind) return p.kind === 'charge' ? soon(rule.says.ready, '실로 감는다') : parry(u, to, eye, (name) => `${josa(name, '을', '를')} 실로 감으려 한다`, ['끊긴다', '실이 끊어진다']);
  if (rule?.kind === 'shuffle' && p.skill === rule.dig) return `${rule.hint}. 숨고 나면 똑같은 잎이 ${rule.leaves}개 돋는다. 떨고 있는 것이 진짜다`;
  if (rule?.kind === 'sky' && p.skill === rule.plunge) return parry(u, to, eye, (name) => `${name}에게 내리꽂는다`, ['떨어진다', '부리가 땅에 박힌다']);
  if (rule?.kind === 'sky' && p.skill === rule.soar) return `날아오르려 한다. 다음 턴에 한 사람을 덮친다${eye.brace(f, '. 수비로 받는다')}`;
  /** 마비로 막는 길. 막을 수 없으면 otherwise */
  const halt = (otherwise: string): string => (eye.hold && !has(f, 'steady') ? `움직이기 전에 ${josa(SKILLS[eye.hold].name, '을', '를')} 걸면 막는다` : otherwise);
  const [calls, how] = rule?.kind === 'brood' ? [rule.call, rule.hint] : rule?.kind === 'regrow' ? [rule.sow, rule.hint] : rule?.kind === 'feast' ? [rule.call, rule.calling] : [];
  if (rule && 'calls' in rule && p.skill === calls) return `${how}. ${halt(`앞으로 ${rule.calls - (f.mem.called ?? 0)}번 더 할 수 있다`)}`;
  if (rule?.kind === 'molt' && p.skill === rule.shed) return `${rule.hint}. 걸어 둔 것이 모두 씻긴다. 지금은 거는 것보다 때리는 것이 낫다`;
  if (rule?.kind === 'dark' && p.skill === rule.lid) return `${rule.hint}. 다음 턴부터 하려는 일이 보이지 않는다`;
  if (trait?.id === 'burrow' && p.skill === trait.strike) return `땅이 들썩인다. ${eye.who(to)}에게 솟구친다. 수비로 받는다`;
  if (trait?.id === 'mayfly' && p.skill === trait.skill) return `${subject(f.name)} 마지막 잔치를 벌인다. 그 전에 잡거나 수비로 받는다`;
  if (rule?.kind === 'robber' && p.skill === rule.grab) return snatch(b, u, f, to, eye);
  if (rule?.kind === 'feast' && p.skill === rule.eat) {
    const left = Math.ceil(f.maxHp * rule.spits - (f.mem.struck ?? 0));
    return `빈틈투성이로 먹으러 간다. ${left > 0 ? `이번 턴에 모두 ${left}만큼 때리면` : '이만하면'} 도로 뱉는다`;
  }
  if (rule?.kind === 'hoard' && p.skill === rule.belch) {
    const left = Math.ceil((1 - filled(f, rule)) * f.maxHp * rule.holds);
    return `모두에게 게워 내려 한다. ${left > 0 ? `먼저 ${left}만큼 더 때리면 배가 터진다. 아니면 수비로 받는다` : '이만하면 그 전에 배가 터진다'}`;
  }
  if (rule?.kind === 'tie' && p.skill === rule.knot) {
    return `두 사람을 실로 묶으려 한다. ${eye.cut ? `선공 자세로 ${josa(eye.cut, '을', '를')} 쓰면 끊긴다` : '묶인 둘이 한 턴에 함께 왕을 때리면 실이 끊긴다'}`;
  }
  if (rule?.kind === 'queue' && p.skill === rule.charge) {
    const prey = placed(b, f);
    return `${f.mem.back === 1 ? '맨 뒤' : '맨 앞'}에 선 사람을 받는다. ${prey ? `지금대로면 ${josa(eye.who(prey.uid), '이다', '다')}. ` : ''}숨거나 무적이면 뿔이 박힌다`;
  }
  if (MOB_SKILLS[p.skill].rallies) {
    if (p.kind === 'charge') return `종을 치려 한다. 다음 턴에 적이 모두 한 번 더 때린다${eye.brace(f, '. 그 전에 잡는다')}`;
    return `종이 울리면 적이 모두 한 번 더 때린다. ${eye.cut ? `선공 자세로 ${josa(eye.cut, '을', '를')} 쓰면 끊긴다` : '먼저 움직여 잡거나 수비로 받는다'}`;
  }
  if (trait?.id === 'rub' && p.skill === trait.skill) {
    const id = skillNo(f.mem.rubs ?? 0);
    return id ? `${eye.who(to)}의 ${josa(SKILLS[id].name, '을', '를')} 지우려 한다. ${to === u.uid ? '' : '그 사람이 '}수비로 받으면 지워지지 않는다` : null;
  }
  if (trait?.id === 'boomerang' && p.skill === trait.skill) return `${subject(f.name)} 앞줄을 치고, 턴이 끝날 때 돌아오며 뒷줄을 친다. 던져진 뒤에 맞히면 떨어진다`;
  if (trait && 'skill' in trait && p.skill === trait.skill) {
    const way = halt('먼저 움직여 잡으면 막는다');
    if (trait.id === 'feed') return `${subject(f.name)} 쓰러진 것을 먹으러 간다. ${way}`;
    if (trait.id === 'raiser') return `${subject(f.name)} 쓰러진 것을 일으키려 한다. ${way}`;
    if (trait.id === 'envy') return `${subject(f.name)} 우리가 얻은 힘을 따라 하려 한다. ${way}`;
    if (trait.id === 'omen') return `${subject(f.name)} ${eye.who(to)}에게 부고를 돌리려 한다. ${way}`;
    if (trait.id === 'groom') return `${subject(f.name)} 곁의 적을 씻기고 고치려 한다. ${way}`;
    if (trait.id === 'snip') return `${subject(f.name)} ${eye.who(to)}에게 걸린 좋은 상태를 자르려 한다. ${way}`;
    if (trait.id === 'cuckoo') return `${subject(f.name)} 알을 맡기고 떠나려 한다. ${way}`;
    if (trait.id === 'paste') return `${subject(f.name)} 곁의 적을 베껴 붙이려 한다. ${way}`;
    if (trait.id === 'charger') {
      const zap = usable(b, u, (s) => s.blow?.elem === 'bolt')[0];
      return `${subject(f.name)} 곁의 기계를 돋우려 한다. ${zap ? `선공 자세로 ${josa(SKILLS[zap].name, '을', '를')} 쓰면 전구가 나간다` : way}`;
    }
    // 덮칠 줄에 선 사람에게만 알린다
    if (trait.id === 'rolling') return u.row === f.mem.side ? `${subject(f.name)} ${rowOf(f)}을 덮치려 한다. 그 줄이 모두 수비로 받으면 공이 부서진다` : null;
  }
  const { drops, reach } = MOB_SKILLS[p.skill];
  if (drops && (p.kind === 'charge' || f.charging)) {
    if ((f.mem.dropped ?? 0) >= drops.most || living(b, 'enemy').length >= MAX_FOES) return p.kind === 'charge' ? `${subject(f.name)} 나팔을 불려 한다. 더 올 것은 없다. 앞줄은 다음 턴에 수비로 받는다` : '나팔을 불어도 더 올 것은 없다. 앞줄은 수비로 받는다';
    const comes = `${josa(MOBS[drops.mob].name, '이', '가')} 하나 온다`;
    // 맞는 일이 아니므로, 끊을 수 없어도 수비로는 막지 못한다
    if (p.kind === 'charge') return `${subject(f.name)} 나팔을 불려 한다. ${has(f, 'grit') ? '이를 악물어 끊기지 않으니 그 전에 잡는다' : `다음 턴에 ${comes}${eye.brace(f, '. 그 전에 잡는다')}`}`;
    return `나팔을 불면 ${comes}. ${eye.cut ? `선공 자세로 ${josa(eye.cut, '을', '를')} 쓰면 끊긴다` : '먼저 움직여 잡으면 막는다'}`;
  }
  if (trait?.id === 'stray' && (p.kind === 'charge' || f.charging)) {
    const falls = '아무에게나 벼락이 떨어진다. 젖은 것부터 맞는다';
    return p.kind === 'charge' ? `${subject(f.name)} 북을 치려 한다. 다음 턴에 ${falls}` : `${falls}. ${eye.cut ? `선공 자세로 ${josa(eye.cut, '을', '를')} 쓰면 끊긴다` : '다친 사람은 수비로 버틴다'}`;
  }
  if (rule?.kind === 'program' && p.skill === rule.worst) {
    const zap = usable(b, u, (s) => s.blow?.elem === 'bolt')[0];
    return `${josa(MOB_SKILLS[p.skill].name, '이', '가')} ${reach === 'all' ? '모두에게 ' : ''}날아온다. ${zap ? `선공 자세로 ${josa(SKILLS[zap].name, '을', '를')} 쓰면 이 칸을 건너뛴다` : '수비로 받는다'}`;
  }
  if (rule?.kind === 'loan' && p.skill === rule.lend) return `피를 꾸어 주려 한다. 다친 사람은 낫지만 빚을 진다. ${rule.due}턴 안에 장부를 떨어뜨리면 갚지 않는다`;
  if (rule?.kind === 'loan' && p.skill === rule.collect) return `이자를 거두려 한다. 수비로는 막지 못한다. ${bookLeft(f, rule)} 장부를 떨어뜨린다`;
  if (rule?.kind === 'lure' && p.skill === rule.weep) {
    const who = wooed(b);
    if (!who) return '붙잡기로 한 사람이 있다. 왕이 헛물고 나뒹굴 차례다. 마음 놓고 때린다';
    return who.uid === u.uid ? '울음소리에 꾀였다. 이번 턴에 동료가 쉬거나 나를 고치면 붙잡는다. 나는 때려도 된다' : `${subject(who.name)} 꾀였다. 내가 쉬거나 그 사람을 고치면 붙잡는다. 붙잡으면 왕이 헛물고 나뒹군다`;
  }
  // 세게 때리는 것이 아니라 모두에게 무언가를 거는 것
  const { gives, power } = MOB_SKILLS[p.skill];
  if (p.kind === 'charge' && gives && power < 1) return `${subject(f.name)} 기를 모은다. 다음 턴에 모두에게 ${josa(statusOf(gives.status).name, '을', '를')} 건다${eye.brace(f, '. 그 전에 잡는다')}`;
  if (rule?.kind === 'shove' && p.skill === rule.toss) return '모두 들어 모래판 밖으로 던지려 한다. 수비로 받는다';
  if (rule?.kind === 'blaze' && p.skill === rule.inferno) {
    const chill = usable(b, u, (s) => s.blow?.elem === 'ice')[0];
    return `큰 불이 덮치려 한다. 먼저 움직여 ${rule.most}칸을 끄면 막는다. ${chill ? `선공 자세로 ${josa(SKILLS[chill].name, '을', '를')} 쓴다` : '둘이 선공 자세로 쉬거나, 수비로 받는다'}`;
  }
  return null;
}
/** 이만큼 더 때리면 */
const more = (left: number): string => (left > 0 ? `이번 턴에 모두 ${left}만큼 때리면` : '이만하면');
/** 장부를 떨어뜨리는 데 모자란 피해 */
const grips = (f: Unit, d: Loan): number => Math.ceil(f.maxHp * d.drop - (f.mem.struck ?? 0));
/** 거두려는 턴에는 왕이 움직이기 전에 때려야 한다 */
const bookLeft = (f: Unit, d: Loan): string => {
  const left = grips(f, d);
  return left > 0 ? `먼저 움직여 ${left}만큼 더 때리면` : '이만하면';
};
/** 하지 말라는 것마다 지키는 법 */
const KEEPS: Record<BanId, string> = {
  craft: '기술을 쓰지 말라고 한다. 기본 공격으로 때리거나 쉰다',
  idle: '쉬지도 막지도 말라고 한다. 쉬기와 수비 자세만 피한다',
  rash: '덤비지 말라고 한다. 맹공과 선공 자세만 피한다',
  alike: '남을 따라 하지 말라고 한다. 모두 다른 자세를 잡는다',
};
/** 세상이 바뀐 동안 뜻이 달라지는 자세 */
const BENT: Partial<Record<NoteId, Partial<Record<StanceId, string>>>> = {
  slow: {
    guard: '덜 맞는 대신 약하게 때린다. 차례가 거꾸로라 먼저 움직인다',
    first: '빈틈을 보인다. 차례가 거꾸로라 늦게 움직인다',
    counter: '맞는 순간 되받아친다. 차례가 거꾸로라 먼저 움직인다',
  },
  swap: {
    assault: '수비와 맞바뀌어 덜 맞는 대신 약하게 때린다',
    guard: '맹공과 맞바뀌어 더 세게 때리고 더 아프게 맞는다. 늦게 움직이는 것은 그대로다',
  },
};
/** 선공 자세의 빈틈을 메우는 노리개를 달았을 때 */
const firmly = (b: Battle): string => `${b.law?.id === 'slow' ? '차례가 거꾸로라 늦게' : '먼저'} 움직인다. 빈틈은 보이지 않는다`;
/** 자세가 하는 일. 세상이 바뀐 동안에는 바뀐 대로, 노리개가 고치는 것은 고친 대로 말한다. after는 이 명령으로 벌어질 일처럼 앞에 붙일 글이다. 이어 적으면 짧은 설명을 써서 두 줄 안에 담는다 */
export function poseSays(b: Battle, id: StanceId, u: Unit, after: string | null = null): string {
  const { desc, brief = desc } = STANCES[id];
  const does = id === 'first' && hitched(b) ? `고삐를 잡혀 먼저 움직이지 못한다. 빈틈은 ${charmOf(u)?.firm ? '보이지 않는다' : '그대로 보인다'}` : id === 'first' && charmOf(u)?.firm ? firmly(b) : ((b.law && BENT[b.law.id]?.[id]) ?? (after ? brief : desc));
  return after ? `${after}. ${does}` : does;
}
/** 왕은 걸린 턴에만 묶인다. 먼저 움직이는 자세를 일러 준다 */
export const stunSays = (b: Battle, to: Unit): string => `${josa(to.name, '은', '는')} 이번 턴만 묶인다. ${b.law?.id === 'slow' ? '수비로' : '선공으로'} 먼저 걸어야 덕을 본다`;
/** 먼저 걸리는 기술도 차례가 거꾸로인 동안에는 맨 나중에 걸린다 */
export const belated = (b: Battle, id: SkillId): string | null => (SKILLS[id].swift && b.law?.id === 'slow' ? '차례가 거꾸로라 맨 나중에 걸린다. 이번 턴에는 덕을 보지 못한다' : null);
/** 고친 내역마다 달라진 것과 써먹는 법 */
function patched({ id, up, down, gains, loses }: Law): string {
  const bug = (how: string): string => `${how} 때리면 얼룩이 진다`;
  switch (id) {
    case 'slow':
      return `느린 사람이 먼저 움직인다. ${bug('수비나 반격 자세로')}`;
    case 'swap':
      return `맹공과 수비가 맞바뀌었다. ${bug('수비 자세로')}`;
    case 'basic':
      return `기본 공격은 ${up}배, 기술은 ${percent(down)}로 들어간다. ${bug('기본 공격으로')}`;
    case 'job': {
      const [rich, poor] = [CLASSES[gains!].name, loses && CLASSES[loses].name];
      return `${josa(rich, '은', '는')} ${up}배${poor ? `, ${josa(poor, '은', '는')} ${percent(down)}` : ''}로 들어간다. ${bug(josa(rich, '이', '가'))}`;
    }
  }
}
/** 왕이 엿본 기술을 훔치러 올 때. 다른 사람이 가로막거나 막아 내면 헛손질을 한다 */
function snatch(b: Battle, u: Unit, f: Unit, to: string | undefined, { lure, who }: Eye): string {
  const id = wanted(f);
  const what = `${to === u.uid ? '내' : `${who(to)}의`} ${id ? SKILLS[id].name : '기술'}`;
  const ward = usable(b, u, (s) => s.gives?.status === 'vajra')[0];
  const way = lure && to !== u.uid ? `${josa(SKILLS[lure].name, '을', '를')} 쓰면 나에게 쏠려 헛손질을 한다` : ward ? `${josa(SKILLS[ward].name, '을', '를')} 걸어 두면 막아 낸다` : '빼앗겨도 한 턴에 크게 때리면 떨어뜨린다';
  return `${josa(what, '을', '를')} 훔치러 온다. ${way}`;
}

/** 같은 말을 되풀이하지 않게, 늘 그런 것은 이만큼의 턴까지만 알린다 */
const EARLY = 2;
/** 다음 모습까지 이만큼 남으면 알린다 */
const VERGE = 0.06;
/** 형제의 남은 체력이 이만큼 벌어지면 많이 남은 쪽을 깎으라고 알린다 */
const UNEVEN = 0.35;
/** 이 사람이 지금 때릴 수 있는 적인지 */
const reaches = (b: Battle, u: Unit, f: Unit): boolean => aimable(b, u, 'near').includes(f) || usable(b, u, (s) => s.blow !== undefined).some((id) => skillTargets(b, u, id).includes(f));
/** 왕의 지금 모습에 맞서는 법. given은 앞서 정한 사람들의 명령, turn은 내 차례가 왔을 때의 싸움, now는 턴이 시작될 때의 싸움, stance는 지금 골라 둔 자세다 */
function court(b: Battle, u: Unit, f: Unit, command: boolean, given: Orders, turn: Battle, stance: StanceId, now: Battle): string | null {
  const { rule, bane = [], cover, feeds } = MOBS[f.mob!];
  const room = f.mem.brink ? Math.ceil(f.hp - f.mem.brink) : 0;
  const last = MOBS[b.self ?? f.mob!].rule;
  const verge = `${room}만큼 더 때리면 ${last?.kind === 'guises' && f.mem.stage === last.masks.length ? '제 모습을 드러낸다' : '다음 모습이 된다'}. 넘친 피해는 버려지고, 걸어 둔 것도 벗는다`;
  if (room > 0 && room <= f.maxHp * VERGE) return verge;
  /** 쓸 수 있는 기술 가운데 이런 것의 이름 */
  const mine = (want: (s: SkillDef) => boolean): string | undefined => usable(b, u, want).map((id) => SKILLS[id].name)[0];
  switch (rule?.kind) {
    case 'brood':
      return cover && b.round <= EARLY && living(b, 'enemy').length > 1 ? `곁에 다른 적이 서 있는 동안 ${subject(f.name)} 덜 다친다. 곁의 적부터 줄인다` : null;
    case 'swallow': {
      const prey = living(b, 'ally').find((x) => has(x, 'gulped'));
      const left = Math.ceil(f.maxHp * rule.spill - ((f.mem.belly ?? f.hp) - f.hp));
      return prey ? `${subject(prey.name)} ${rule.maw.inside}에 있다. ${left > 0 ? `${josa(rule.maw.at, '을', '를')} ${left}만큼 더 때리면` : '앞사람이 때리고 나면'} 뱉는다` : null;
    }
    case 'plates':
      if (f.form === 1) return '맨몸이다. 다시 두르기 전에 가장 센 것을 먹인다';
      return b.round <= EARLY || f.mem.shell === 1 ? `껍데기가 ${f.mem.shell}겹 남았다. 여러 번 때리는 것으로 벗긴다. 독과 화상은 그대로 듣는다` : null;
    case 'suitors': {
      const guise = rule.guises[f.form - 1];
      const how = guise && [tastes(bane[f.form] ?? {}), f.stance === 'counter' && canAct(f) && '가까이서 때리면 되받아친다'].filter((x) => typeof x === 'string').join('. ');
      return how ? `${guise.name} 모습이다. ${how}` : null;
    }
    case 'segments': {
      if (encore(f).length === 0) return null;
      const chill = mine((s) => s.gives?.status === 'frost');
      return chill ? `마디가 남은 만큼 이어 때린다. ${josa(chill, '으로', '로')} 느려지게 하면 한 번만 때린다` : b.round <= EARLY ? '마디가 남은 만큼 이어 때린다. 반격 자세로 받으면 때릴 때마다 되받아친다' : null;
    }
    case 'regrow':
      return feeds && b.round <= EARLY && living(b, 'enemy').length > 1 ? `곁에 선 것만큼 ${subject(f.name)} 턴마다 아문다. 곁의 적부터 줄인다. 불로 태우면 다시 돋지 않는다` : null;
    case 'dark': {
      if (f.form !== 1) return null;
      const torch = mine((s) => s.blow?.elem === 'fire' && !s.later);
      return torch ? `캄캄하다. ${josa(torch, '을', '를')} 맞히면 눈이 부셔 비틀거린다` : '캄캄해서 하려는 일이 보이지 않는다. 다친 사람은 수비로 버틴다';
    }
    case 'pack':
      return b.round <= EARLY && living(b, 'enemy').length > 1 ? `곁의 적이 쓰러질 때마다 ${subject(f.name)} 사나워진다. 모두를 때리는 기술로 함께 깎는다` : null;
    case 'web': {
      const who = living(b, 'ally').find((x) => has(x, 'wrapped'));
      const knot = who && living(b, 'enemy').find((x) => traitOf(x)?.id === 'wrap');
      return knot ? `${subject(who.name)} 감겨 있다. ${josa(knot.name, '을', '를')} 깨뜨리면 풀려난다. ${tastes(MOBS[knot.mob!].bane?.[0] ?? {}) ?? ''}` : null;
    }
    case 'sky': {
      const egg = rule.nest && MOBS[rule.nest].trait;
      if (egg?.id !== 'hatch' || b.round > EARLY || has(f, 'rage') || !living(b, 'enemy').some((x) => x.mob === rule.nest)) return null;
      return `${josa(MOBS[rule.nest!].name, '은', '는')} 두면 ${josa(MOBS[egg.into].name, '이', '가')} 되고, 깨뜨리면 ${subject(f.name)} 성을 낸다. 얼리면 깨어나지 않는다`;
    }
    case 'trio': {
      if (f.form === 0) return b.round <= EARLY || f.mem.shell === 1 ? `껍데기가 ${f.mem.shell}겹 남았다. 여러 번 때리는 것으로 벗긴다. 가까이서 때리면 가시에 찔린다` : null;
      const kin = living(b, 'enemy').filter((x) => traitOf(x)?.id === 'kin');
      const laid = kin.filter((x) => has(x, 'sprawled'));
      if (laid.length > 0) return `${subject(listed(laid.map((x) => x.name)))} 뻗어 있다. 일어나기 전에 나머지를 쓰러뜨린다`;
      const [low, high] = [weakest(kin)!, kin.reduce((p, c) => (ratio(c) > ratio(p) ? c : p))];
      return ratio(high) - ratio(low) > UNEVEN ? `${low.name}만 쓰러뜨리면 곧 다시 일어난다. ${reaches(b, u, high) ? `${high.name}부터 깎는다` : '셋을 고르게 깎는다'}` : null;
    }
    case 'shuffle': {
      if (f.form === 0) return null;
      const shake = mine((s) => s.shakes === true);
      return `떨고 있는 잎을 치면 끌려 나온다. ${shake ? `${josa(shake, '을', '를')} 쓰면 고를 것도 없이 튀어나온다` : '가짜를 건드리면 옻이 오른다'}`;
    }
    case 'crowd':
      return b.round <= EARLY ? `맞을 때마다 새끼가 튀어나온다. 한 사람이 한 번에 ${Math.ceil(f.maxHp * rule.flip)}만큼 때리면 뒤집힌다` : null;
    case 'moon': {
      const lit = living(b, 'ally').find((x) => has(x, 'moonlit'));
      if (!lit) return '구름이 달을 가렸다. 이번 턴에는 누가 때려도 제대로 들어간다';
      const next = (f.mem.clock! + 1) % rule.every === 0 ? '다음 턴에는 구름이 낀다' : `다음은 ${josa(nextLit(b, f)!.name, '이다', '다')}`;
      return lit.uid === u.uid ? `달빛이 나를 비춘다. 내 공격은 ${rule.bright}배로 들어가고, 왕도 나를 노린다. ${next}` : `달빛이 ${josa(lit.name, '을', '를')} 비춘다. 나머지가 때리면 ${percent(rule.dim)}만 들어간다. ${next}`;
    }
    case 'robber': {
      const mark = eyed(b, f);
      const loot = holding(f);
      if (mark) return pickedOff(b, u) ?? `${mark.name}의 손놀림을 엿본다. 그 사람이 쓰는 기술은 다음 턴에 빼앗긴다`;
      const left = Math.ceil(f.maxHp * rule.drop - (f.mem.struck ?? 0));
      return loot && left > 0 ? `${josa(SKILLS[loot].name, '을', '를')} 훔쳐 안고 있다. 이번 턴에 모두 ${left}만큼 때리면 떨어뜨리고 비틀거린다` : null;
    }
    case 'duel': {
      if (f.form === 1) return '무릎을 꿇은 동안에는 읽지 못한다. 같은 수라도 가장 센 것을 먹인다';
      const { last = 0 } = u.mem;
      const id = skillNo(last);
      const again = id ? SKILLS[id].name : last === 1 ? '되받아치기' : '공격';
      return last > 0 && (!id || SKILLS[id].blow || SKILLS[id].follows) ? `지난 턴과 같은 ${josa(again, '은', '는')} 읽고 되받아친다. 다른 수로 때린다` : b.round <= EARLY ? '지난 턴과 같은 수를 읽고 되받아친다. 모두 새 수로만 때리면 칼끝이 흔들린다' : null;
    }
    case 'shove': {
      if (f.form === 1) return '뒤집혀 버둥거린다. 일어나기 전에 가장 센 것을 먹인다';
      const left = Math.ceil((1 - pushed(b, f, rule)) * f.maxHp * rule.hold);
      const push = left > 0 ? `이번 턴에 모두 ${left}만큼 때리면 한 걸음 밀린다` : '이만하면 한 걸음 밀린다';
      return f.mem.gauge === rule.steps - 1 ? `한 걸음만 더 다가오면 모두 던져진다. ${push}` : `${push}${left > 0 ? '. 수비하는 사람도 힘을 보탠다' : ''}`;
    }
    case 'song': {
      const beat = beatOf(f, rule);
      return beat && `${beat.word}! 모두 ${STANCES[beat.stance].name} 자세를 잡으면 흥이 오른다. ${rule.joy}번이면 넋을 놓고 춤춘다`;
    }
    case 'blaze': {
      if (f.form === 2) return null;
      const chill = mine((s) => s.blow?.elem === 'ice');
      const close = f.mem.ablaze === 1 && !chill && usable(b, u, (s) => s.blow !== undefined && s.reach === 'any').length === 0;
      if (close) return `가까이서 때리면 불이 옮는다. ${rule.bursts}칸이 되기 전에 쉬어서 끈다. 한 턴에 ${rule.most}칸까지 꺼진다`;
      return `불길이 ${rule.bursts}칸이 되면 모두를 덮친다. 쉬면 ${rule.dirt}칸${chill ? `, ${josa(chill, '은', '는')} ${rule.ice}칸` : ''}을 끄고, 한 턴에 ${rule.most}칸까지 꺼진다`;
    }
    case 'feast':
      return b.round <= EARLY && living(b, 'enemy').length > 1 ? '곁의 적이 쓰러지면 다음 턴에 먹으러 간다. 그때가 빈틈이다. 센 기술을 아껴 둔다' : null;
    case 'hoard': {
      const left = Math.ceil((1 - filled(f, rule)) * f.maxHp * rule.holds);
      return `배에 담은 것을 ${rule.every - (f.mem.clock ?? 0)}턴 뒤 게워 낸다. ${left}만큼 더 때려 터뜨리거나, 손을 멈추고 고친다`;
    }
    case 'tie': {
      const [a, c] = knotted(b);
      if (!a || !c) return b.round <= EARLY ? `${rule.every}턴마다 두 사람을 한 실로 묶는다. 묶인 둘이 한 턴에 함께 왕을 때리면 실이 끊긴다` : null;
      const mate = tiedTo(b, u);
      if (!mate) return `${josa(a.name, '과', '와')} ${josa(c.name, '이', '가')} 한 실에 묶여 함께 다치고 함께 낫는다. 둘이 같이 왕을 때려야 끊긴다`;
      const ready = hitters(b, f).includes(mate.uid);
      return `${josa(mate.name, '과', '와')} 한 실에 묶였다. ${ready ? '나까지 왕을 때리면' : '둘이 한 턴에 함께 왕을 때리면'} 실이 끊겨 왕이 엉킨다`;
    }
    case 'turncoat': {
      const { friend } = f.mem;
      if (friend === undefined) return `더 아프게 때린 줄의 편이 된다. 다음 턴에는 그 줄의 공격이 ${percent(rule.favors)}만 듣는다`;
      const [own, other] = friend === 0 ? ['앞줄', '뒷줄'] : ['뒷줄', '앞줄'];
      return `${own} 편이라 ${u.row === friend ? '내' : '그 줄의'} 공격은 ${percent(rule.favors)}만 듣는다. ${other}이 더 때려 ${rule.flips - (f.mem.gauge ?? 0)}번 더 갈아타게 하면 고꾸라진다`;
    }
    case 'hex': {
      const { stacks = 1 } = STATUSES.hexed;
      // 마지막 한 겹을 덜 때는 세 겹째여도 홀리지 않는다
      if (f.mem.gauge === 1) return `저주가 한 겹 남았다. 한 번 더 때리면 제정신이 들어 ${rule.sane}턴 동안 주저앉는다`;
      if (borne(u) === stacks - 1) return `저주를 ${borne(u)}겹 졌다. 한 겹 더 지면 홀린다. 쉬면 털어 내고, 그만큼 왕이 다친다`;
      return `왕을 때리면 저주가 한 겹 옮는다. ${stacks}겹이면 홀리니 나눠 진다. 모두 덜면 제정신이 든다`;
    }
    case 'loan': {
      if (debtors(b).length === 0) return b.round <= EARLY ? `${rule.every}턴마다 다친 사람을 모두 고쳐 주고 장부에 적는다. ${rule.due}턴 뒤 이자를 얹어 빨아 간다` : null;
      const left = grips(f, rule);
      return `다음 턴에 이자를 거둔다. ${left > 0 ? `그 전에 모두 ${left}만큼 더 때리면` : '이만하면'} 장부를 떨어뜨려 빚이 없어진다`;
    }
    case 'lure': {
      const prey = living(b, 'ally').find((x) => has(x, 'pinned'));
      if (!prey) return b.round <= EARLY ? `${rule.every}턴마다 울어서 한 사람을 꾄다. 그 턴에 다른 사람이 쉬거나, 꾀인 사람을 고치면 붙잡는다` : null;
      const left = Math.ceil(f.maxHp * rule.spill - ((f.mem.belly ?? f.hp) - f.hp));
      return `${subject(prey.name)} 물속에 눌려 있다. ${left > 0 ? `${left}만큼 더 때리면` : '이만하면'} 놓치고 비틀거린다`;
    }
    case 'lesson': {
      if (!canAct(f)) return '굳어 있어 이번 턴은 벌도 도장도 없다. 마음껏 때린다';
      const ban = bannedBy(f, rule);
      if (!ban) return null;
      const taken = [...new Set(Object.entries(given).filter(([uid]) => uid !== u.uid).map(([, o]) => STANCES[o.stance].name))];
      return `${KEEPS[ban]}. ${ban === 'alike' && taken.length > 0 ? `${josa(listed(taken), '은', '는')} 이미 나왔다` : '모두 지키면 도장을 받는다'}`;
    }
    case 'climb': {
      const { gauge: step = 0, reign } = f.mem;
      if (reign) return `용이 되어 날뛴다. ${reign}턴을 버티면 지쳐 떨어진다. 다친 사람은 수비로 받는다`;
      const left = footing(f, rule);
      if (left === null) return `턴마다 폭포를 한 칸 오른다. ${rule.clear}칸부터는 가까운 공격이 닿지 않는다`;
      return `${step === rule.top - 1 ? '한 칸만 더 오르면 용이 된다' : `${step}칸 올랐다`}. ${more(Math.ceil(left))} 떨어진다. 높을수록 크게 다친다`;
    }
    case 'bout': {
      // 누가 뒤이어 굳히기로 했어도 내 차례에는 아직 사람을 가린다
      if (!canAct(unitOf(turn, f.uid))) {
        const planned = Object.values(given).some(({ cmd }) => cmd.kind === 'skill' && stuns(SKILLS[cmd.skill]) && cmd.target === f.uid);
        return planned ? '동료가 굳힌 뒤에 때리면 모두 들어간다. 그보다 먼저 나서면 한 사람만 받아 준다' : '굳어 있어 겨룰 사람을 가리지 못한다. 이번 턴은 모두 마음껏 때린다';
      }
      const rival = seated(b, f.mem.rival);
      if (rival) return `이번 턴은 ${subject(rival.name)} 겨룬다. 나까지 때리면 늦은 쪽이 되갚음을 당한다. 고치거나 쉰다`;
      if (seated(b, f.mem.past)?.uid === u.uid && living(b, 'ally').length > 1) return '방금 겨룬 나는 받아 주지 않는다. 다른 사람이 겨루는 동안 고치거나 쉰다';
      return `한 턴에 맨 먼저 때린 한 사람하고만 겨룬다. 그 공격은 ${rule.honors}배로 듣는다. 나머지는 때리지 않는다`;
    }
    case 'wheel': {
      const others = strikers(b, f, given).filter((x) => x.uid !== u.uid);
      const most = living(b, 'ally').length;
      const stops = Array.from({ length: most - others.length + 1 }, (_, i) => others.length + i).map((n) => `${n}명 ${rule.slots[turned(f, rule, n)]!.name}`);
      const back = waiters(b, f, given).some((x) => x.uid !== u.uid);
      const lead = others.length > 0 ? `${others.length}명이 때리기로 했다` : `${back ? '' : '때린 사람 수만큼 돈다. '}빈칸까지 ${blankIn(f, rule)}칸`;
      return `${lead}. ${stops.join(', ')}${back ? '. 되받아치면 한 칸 더 돈다' : ''}`;
    }
    case 'kite': {
      if (casts(f, rule.snap)) return '줄이 끊겨 내리꽂힌다. 모두 수비로 받는다';
      if (!canAct(f) || benumbed(marchOf(b, given), f)) return '굳은 턴에는 바람을 타지 못해 줄이 그대로다';
      const wind = windOf(b, f, rule);
      if (!wind) return '바람이 멎었다. 이번 턴에는 줄이 그대로다';
      const others = f.mem.gauge! + wind.by + pullOf(othersPoses(u, given));
      const at = others + pullOf([stance]);
      const fate = fateOf(rule, at);
      const so = asItIs(b, f);
      /** 줄을 살리는 법. 나 혼자 자세를 바꿔서 되는지, 남은 사람까지 맞춰야 하는지, 이미 늦어 앞사람을 물러야 하는지 */
      const mend = (to: 'guard' | 'assault', how: string): string => {
        const name = STANCES[to].name;
        if (fateOf(rule, others + pullOf([to])) !== fate) return `${name} 자세로 ${how}`;
        if (!living(b, 'ally').some((x) => x.uid !== u.uid && poised(x) && !given[x.uid] && !led(given, x))) return '무르기로 앞사람의 자세를 바꾼다';
        return command ? `뒷사람까지 ${name} 자세로 ${how}` : `${name} 자세면 나머지는 동료가 맞춘다`;
      };
      if (fate === 'snap') return `${so} 너무 당겨 줄이 끊긴다. ${mend('guard', '늦춘다')}`;
      if (fate === 'reel') return `${so} 너무 늦춰 줄이 감긴다. ${mend('assault', '당긴다')}`;
      const sweet = `${rule.sweet[0]}칸이나 ${rule.sweet[1]}칸`;
      const soon = `${so} 줄이 ${at}칸이다`;
      if (f.mem.held) return `${soon}. ${sweet}을 ${rule.holds - f.mem.held}턴 더 지키면 제 줄에 감긴다`;
      return b.round <= EARLY ? `${soon}. 맹공은 당기고 수비는 늦춘다. ${sweet}에 둔다` : `${soon}. ${sweet}에 두면 용이 더 다친다`;
    }
    case 'riddle': {
      const q = riddleOf(b, f, rule);
      if (!q) return null;
      // 지휘를 꺼 두었는데 여럿에게 묻는 까닭
      const whom = command ? '' : together(q.id) ? '함께 푸는 문제라 모두에게 묻는다. ' : Object.keys(given).length > 0 ? `${subject(u.name)} 답할 수 있어 함께 묻는다. ` : '';
      if (q.again) return `${whom || '한 번 틀린 문제다. '}${q.hint}`;
      return b.round <= EARLY ? `${whom || '답은 말이 아니라 이번 턴에 하는 일이다. '}맞히면 다음 턴에 뱀이 더 다친다` : `${whom || '문제의 답이 되는 일을 한다. '}${rule.marks - (f.mem.gauge ?? 0)}개만 더 맞히면 한동안 정신을 못 차린다`;
    }
    case 'yut': {
      if (casts(f, rule.trample)) return '우리 말을 밟으러 온다. 모두 수비로 받는다';
      const cast = thrownBy(b, f);
      if (cast === null) return null;
      const went = marchOf(b, given);
      const theirs = benumbed(went, f) ? 0 : cast;
      const sure = assailants(went).length;
      const free = living(b, 'ally').filter((x) => canAct(x) && !has(x, 'charm') && !given[x.uid] && !led(given, x)).length;
      /** 이만큼 치러 나서면 who가 잡히는 수. 두 말의 자리가 정해져 있어 많아야 하나다 */
      const caught = (who: 'ours' | 'theirs'): string | null => {
        const n = Array.from({ length: free + 1 }, (_, i) => sure + i).find((k) => played(rule, boardOf(f, rule), k || rule.names.length, theirs).caught === who);
        return n === undefined ? null : n > 0 ? `${n}명이 직접 치면` : '아무도 직접 안 치면';
      };
      const [wins, falls] = [caught('theirs'), caught('ours')];
      if (!wins && !falls && f.mem.louder && canAct(f)) return '신의 말이 나서 이번 턴에 더 세게 때린다. 수비로 받는다';
      if (!wins && !falls) return `직접 치러 나선 사람 수만큼 우리 말이 먼저 간다. 아무도 안 치면 ${rule.names.length}칸이다`;
      return [wins && `${wins} 신의 말을 잡는다`, falls && `${falls} 우리 말이 잡힌다`, falls && theirs > 0 && mayNumb(b, f) && '길동무가 굳히면 신의 말은 선다'].filter(Boolean).join('. ');
    }
    case 'yarn': {
      const pair = threaded(b, f);
      return pair && `${pair[0].name} 바로 다음에 ${subject(pair[1].name)} 움직이면 털이 풀린다. 선공은 빠르고 수비는 늦다`;
    }
    case 'hands':
      return handsSays(b, f, rule);
    case 'tilt':
      return tiltSays(b, f, rule);
    case 'fetch':
      return fetchSays(b, unitOf(turn, f.uid), rule);
    case 'oracle':
      return oracleSays(b, u, f, rule, command);
    case 'race':
      return raceSays(now, u, unitOf(now, f.uid), rule, passer(now, given));
    case 'deaf':
      return deafSays(now, u, unitOf(now, f.uid), rule, given);
    case 'toll':
      // 앞사람이 굳힌 뒤의 왕은 벌써 버티고 있어, 굳는지는 턴이 시작될 때의 왕으로 본다
      return benumbed(marchOf(now, given), unitOf(now, f.uid)) && callOf(b, f) > 0 ? '이번에는 굳어서 떡을 받지도 덮치지도 않는다' : tollSays(b, u, f, rule, given, command);
    case 'beat':
      return beatSays(b, f, rule);
    case 'lag': {
      const { takes } = doing(f, rule) ?? {};
      if (takes) return takes < 1 ? `벽에 끼어 ${percent(takes)}만 듣는다. 이번 턴은 고치거나 쉬어 간다` : `멈칫했다. 이번 턴은 ${takes}배로 들어간다. 크게 때린다`;
      // 막 느려진 동안에는 할 일이 아직 다 차지 않았다
      if (ratio(f) < rule.late && !(f.mem.now && f.mem.next)) return '더 느려졌다. 머리 위의 말은 이제 두 턴 뒤의 일이다';
      return b.round <= EARLY ? `머리 위의 말은 다음 턴의 일이다. 돌진을 수비로 받으면 오류가 쌓이고, ${rule.errors}번이면 멎는다` : null;
    }
    case 'program': {
      const step = stepOf(f, rule);
      const [now, next] = [partAt(f, rule, step), partAt(f, rule, step + 1)];
      if (!now) return '이 칸은 비어서 헛돈다. 마음 놓고 때린다';
      if (step === rule.slots - 1) return '차례표의 마지막 칸이다. 이번 턴이 끝나면 태엽이 풀려 멎는다';
      if (!next) return '다음 칸은 빠졌다. 다음 턴에는 헛돈다';
      const left = Math.ceil(f.maxHp * rule.pops - (f.mem.struck ?? 0));
      // 칸이 빠지기 전에 둔갑한다
      return room > 0 && room < left ? verge : `다음은 ${next.name} 차례다. ${more(left)} 그 칸이 빠진다`;
    }
    case 'redlight':
      // 누가 뒤이어 굳히기로 했어도 내 차례에는 아직 돌아본다
      return looksIn(unitOf(turn, f.uid)) === null ? null : crowded(u, f, given) ?? `이번 턴에는 ${f.mem.quota}명까지 움직여도 된다. 그 뒤에 움직이면 들켜서 물린다. 쉬면 세지 않는다`;
    case 'avalanche': {
      const left = snowRoom(b, u, f, rule, given);
      if (left <= 0) return SLIDES;
      if (left <= rule.packs) return '한 번만 더 때리면 턴이 끝날 때 눈이 무너져 모두를 덮친다. 모두 수비할 때 때린다';
      return `한 사람이 때리면 눈이 ${rule.packs}칸, 불로 때리면 ${rule.melts}칸 쌓인다. ${left}칸 더 쌓이면 무너져 모두를 덮친다`;
    }
    case 'thirst': {
      const prey = scented(b);
      // 굳어 있어도 냄새가 없던 턴은 그대로 센다
      if (!prey && (f.mem.gauge ?? 0) + 1 >= rule.dry) return '이대로 아무도 마력을 쓰지 않으면 이번 턴 끝에 떠오른다';
      if (!canAct(f)) return '굳어 있어 이번 턴에는 덮치지 못한다. 마력을 마음껏 쓴다';
      return prey ? `턴이 끝나면 마력을 가장 많이 쓴 사람을 덮친다. 지금까지는 ${josa(prey.name, '이다', '다')}` : `마력을 가장 많이 쓴 사람을 덮친다. 아무도 쓰지 않은 턴이 ${rule.dry}번 이어지면 떠오른다`;
    }
    case 'stars': {
      const fresh = (cmd: Command): boolean => ((no) => no > 0 && !shines(f, no))(starOf(cmd, 'normal'));
      const mine = [...(fresh({ kind: 'attack', target: f.uid }) ? ['공격'] : []), ...usable(b, u, () => true).filter((skill) => fresh({ kind: 'skill', skill, target: f.uid })).map((id) => SKILLS[id].name)];
      const last = f.mem.gauge === rule.top - 1;
      if (mine.length > 0) return `${last ? '별 하나만 더 켜면 쏟아진다' : '아직 쓰지 않은 수로 때리면 별이 켜진다'}. 나는 ${josa(listed(mine.slice(0, 3)), '이', '가')} 남았다`;
      if (f.mem.fresh === b.round) return '내가 켤 별은 없다. 이번 턴에는 이미 새 별이 켜졌다';
      const veils = Math.min(rule.veils, f.mem.gauge ?? 0);
      if (veils === 0) return '내가 켤 별은 없다';
      return canAct(f) ? `내가 켤 별은 없다. 새 별이 없는 턴이 끝나면 구름이 ${veils}개를 가린다` : '내가 켤 별은 없다. 굳어 있어 구름도 별을 가리지 못한다';
    }
    case 'patch':
      if (b.law) return patched(b.law);
      if (casts(f, rule.reads)) return canAct(f) ? '고친 내역을 읽는다. 다음 턴부터 세상이 바뀐다. 이번 턴은 마음 놓고 때린다' : '굳어 있어 고친 내역을 읽지 못한다. 이번 턴은 마음 놓고 때린다';
      return `${rule.every}턴마다 고친 내역을 읽는다. 바뀐 것을 써먹어 때리면 얼룩이 진다`;
    case 'boast': {
      // 척하는 턴인지는 여기서도 알려 주지 않는다. 머리 위의 말과 몸짓으로 가려낸다
      if (b.round - (f.mem.turned ?? 0) <= EARLY) return '척만 하는 턴이 있다. 머리 위의 말과 꼬리로 가린다. 그때 수비하거나 쉬지 않아야 풀이 죽는다';
      const torch = mine((s) => s.blow?.elem === 'fire' && !s.later);
      return `${f.mem.gauge}칸 빳빳하다. ${torch ? `${josa(torch, '으로', '로')} 그슬리면 ${rule.chars}칸 오그라든다` : `척만 하는 턴에 아무도 수비하거나 쉬지 않으면 ${rule.droops}칸 풀이 죽는다`}`;
    }
    case 'guises': {
      if (!f.mem.stage) return '지켜보기만 한다. 건드리는 순간 둔갑한다. 거는 기술은 둔갑한 뒤로 아낀다';
      const i = cloakOf(f);
      if (i < 0) return f.mem.stripped && f.plan?.kind === 'idle' ? '그림자를 빼앗겨 이번 턴은 주춤한다. 마음껏 때린다' : null;
      const says = `${josa(rule.masks[i]!.says, '을', '를')} 둘렀다. `;
      const { kind } = ruleUnder(rule, i);
      if (kind === 'boast') return `${says}왕이 움직일 때까지 아무도 수비하거나 쉬지 않으면 벗겨진다`;
      if (kind === 'hex') {
        const prey = seated(b, f.mem.victim);
        return `${says}${prey ? `저주에 걸린 ${prey.uid === u.uid ? '내가' : subject(prey.name)} 쉬거나 ${josa(WASHERS, '으로', '로')} 씻으면 벗겨진다` : '수비로 버틴다'}`;
      }
      const before = `${says}왕이 움직이기 전에`;
      const { skill } = rule.masks[i]!;
      const woe = `${josa(MOB_SKILLS[skill].name, '이', '가')} 모두를 덮친다`;
      if (kind === 'blaze') {
        const chill = mine((s) => s.blow?.elem === 'ice');
        const need = rule.douse - (f.mem.doused ?? 0);
        if (!chill && living(b, 'ally').filter(canAct).length < need) return `${says}불을 끌 사람이 모자란다. ${woe}`;
        return chill ? `${before} ${josa(chill, '을', '를')} 쓰면 불이 꺼져 벗겨진다` : `${says}${need}명이 쉬면 꺼져서 벗겨진다. 못 벗기면 ${woe}`;
      }
      const zap = mine((s) => s.blow?.elem === 'bolt');
      const left = Math.ceil(f.maxHp * rule.jams - (f.mem.struck ?? 0));
      if (left >= f.hp) return `${says}남은 체력이 얼마 없다. 이대로 몰아친다`;
      return zap ? `${before} ${josa(zap, '으로', '로')} 치면 멎어서 벗겨진다` : `${says}모두 ${left}만큼 때리면 벗겨진다. 못 벗기면 ${woe}`;
    }
    default:
      return null;
  }
}

/** 가위바위보를 하는 왕 앞에서 */
function handsSays(b: Battle, f: Unit, d: Hands): string | null {
  if (casts(f, d.gloat)) return '이겼다고 상모를 크게 돌리려 한다. 모두 수비로 받는다';
  const at = handOf(b, f);
  if (at < 0) return null;
  const how = `${josa(d.hands[at]!.name, '을', '를')} 낸다. ${STANCES[beater(d, at)].name} 자세가 이긴다`;
  return b.round <= EARLY ? `${how}. 다음 턴에는 우리가 가장 많이 낸 손을 그대로 낸다` : `${how}. 절반을 넘겨 이기면 한 판이고, ${d.rounds}판이면 삐친다`;
}
/** 한 다리로 선 왕 앞에서 */
function tiltSays(b: Battle, f: Unit, d: Tilt): string | null {
  if (f.mem.down) return null;
  const at = f.mem.gauge ?? 0;
  const held = braced(b, f);
  if (held !== 0) return `${toward(held)} 넘어가지 않게 버틴다. ${held > 0 ? '가까이서' : '멀리서'} 한 번 치면 발이 풀린다. 그 뒤에 ${held > 0 ? '멀리서' : '가까이서'} 민다`;
  if (has(f, 'stun') && at !== 0) return `${toward(at)} ${Math.abs(at)}칸 기운 채 굳었다. 이번 턴에는 돌아오지 못한다. ${at > 0 ? '멀리서' : '가까이서'} 밀어 ${d.edge}칸을 채운다`;
  if (at === 0 || b.round <= EARLY) return `가까이서 치면 뒤로, 멀리서 치면 앞으로 민다. 맹공이면 ${d.shoves}칸이다. 한쪽으로 몰아야 넘어진다`;
  return `${toward(at)} ${Math.abs(at)}칸 기울었다. ${at > 0 ? '멀리서' : '가까이서'} 더 민다. 턴 끝에 ${hopOf(d, b)}칸 돌아온 뒤에도 ${d.edge}칸이면 넘어진다`;
}
/** 닭이 기운 쪽 */
const toward = (at: number): string => (at > 0 ? '앞으로' : '뒤로');
/** 공을 물어 오는 왕 앞에서. f는 내 차례가 왔을 때의 모습이다 */
function fetchSays(b: Battle, f: Unit, d: Fetch): string | null {
  if (f.mem.down) return null;
  if (f.mem.back === b.round) return f.mem.petted === b.round ? '첫 공격은 앞사람이 한다. 이제는 여느 때처럼 들어간다' : `물고 돌아왔다. 이번 턴의 첫 공격만 ${d.soft}배로 들어간다. 가장 세게 칠 사람이 먼저 친다`;
  if (f.mem.ball === b.round) return '앞사람이 던진 것을 물었다. 이제는 멀리서 쳐도 들어간다';
  if (!canAct(f)) return '굳어 있어 받아 물지 못한다. 이번 턴은 큰 것을 던져도 된다';
  if (casts(f, d.bites)) return '심심해서 모두를 물려 한다. 먼저 움직여 가벼운 기술을 하나 던지면 그만둔다';
  return b.round <= EARLY ? '맨 먼저 멀리서 친 기술 하나를 받아 문다. 가벼운 것을 먼저 던지고 큰 것은 아낀다' : `가벼운 기술을 하나 던져 준다. ${d.tires - (f.mem.gauge ?? 0)}번 더 물어 오면 지쳐 뻗는다`;
}
/** 점을 보는 왕 앞에서. command는 동료에게도 직접 명령하는지다 */
function oracleSays(b: Battle, u: Unit, f: Unit, d: Oracle, command: boolean): string | null {
  if (f.mem.down) return null;
  if (cursed(b, f, u)) {
    const full = (f.mem.gauge ?? 0) + 1 >= d.bags;
    return `흉이다. 쉬면 ${full ? '신이 드러눕고, 일어나면 대길이 온다' : '다음 턴에 대길이 온다'}. 쉬지 않으면 나를 노리고, 치면 나도 다친다`;
  }
  if (has(u, 'blessed')) return `대길이다. 이번 턴에 주는 피해가 ${percent(STATUSES.blessed.deals - 1)} 늘어난다. 가장 센 것으로 친다`;
  if (f.mem.aims === seatOf(b, u) && f.tell?.target === u.uid) return '흉인데 쉬지 않아 신이 나를 노린다. 수비로 받는다';
  const bad = living(b, 'ally').find((x) => cursed(b, f, x));
  if (bad) return `${josa(bad.name, '은', '는')} 흉이다. ${command ? '그 사람을 쉬게 하면' : '그 사람이 쉬면'} 신이 흉을 삼킨다. ${d.bags - (f.mem.gauge ?? 0)}개만 더 삼키면 드러눕는다`;
  return null;
}

/** 뒤에 있던 이 사람이 고른 명령으로 쥐를 제치는지 */
function overtakes(b: Battle, x: Unit, f: Unit, orders: Orders): boolean {
  const o = taskOf(orders, x.uid);
  return x.mem.fore !== 1 && o !== undefined && turnOf(b, x, o.stance, o.cmd) > turnOf(b, f, f.stance);
}
/** 한 바퀴 돌아 들이받으려는 쥐를 제치기로 한 사람 */
function passer(b: Battle, given: Orders): Unit | undefined {
  const f = bossUnit(b);
  const rule = f && MOBS[f.mob!].rule;
  return f && rule?.kind === 'race' && casts(f, rule.laps) ? living(b, 'ally').find((x) => canAct(x) && overtakes(b, x, f, given)) : undefined;
}
/** 먼저 뛰는 왕 앞에서. first는 먼저 제치기로 한 사람이다 */
function raceSays(b: Battle, u: Unit, f: Unit, d: Race, first?: Unit): string | null {
  if (f.mem.down) return null;
  if (first) return `${subject(first.name)} 제치기로 했다. 한 바퀴 돌려다 헛돈다`;
  if (casts(f, d.laps)) return '한 바퀴 돌아 모두를 들이받으려 한다. 뒤에 있던 한 사람만 제쳐도 헛돈다';
  if (!canAct(f)) return '굳어 있어도 차례는 지나간다. 뒤에 있던 사람은 지금 제친다';
  const need = Math.ceil(living(b, 'ally').length * d.crew);
  if (b.round <= EARLY) return `뒤에 있다가 먼저 움직이면 제친다. ${need}명이 제치면 한 칸 따라잡는다`;
  const how = f.mem.sprint === 1 ? '내달린다' : '숨을 고른다';
  // 얼거나 느려지면 여느 때와 달라지므로 실제 차례로 가린다
  const [front, pace] = [u.mem.fore === 1, turnOf(b, f, f.stance)];
  const poses = STANCE_IDS.filter((s) => turnOf(b, u, s) > pace !== front);
  const does = front ? '뒤로 빠진다' : '제친다';
  if (poses.length === 0) return `${how}. 이번에는 어느 자세로도 ${front ? '뒤로 빠지지' : '제치지'} 못한다`;
  if (poses.length === STANCE_IDS.length) return `${how}. 어느 자세로도 ${does}`;
  return `${how}. ${front ? '앞에' : '뒤에'} 있으니 ${josa(either(poses.map((s) => STANCES[s].name)), '이라야', '라야')} ${does}`;
}
/** 귀를 닫은 왕 앞에서 */
function deafSays(b: Battle, u: Unit, f: Unit, d: Deaf, given: Orders): string | null {
  if (f.mem.down) return null;
  const heard = speakerOf(b, f);
  if (deafened(b, f, given)) return heard ? `이번에는 굳어서 들이받지 않는다. ${heard.uid === u.uid ? '내' : `${heard.name}의`} 말은 다음 턴에 마저 듣는다` : '이번에는 굳어서 말을 듣지 못한다';
  if (heard) {
    const pose = STANCES[STANCE_IDS[f.mem.heardPose!]!].name;
    return heard.uid === u.uid ? `내 말에 귀를 세웠다. 받히더라도 ${pose} 자세를 한 번 더 잡으면 알아듣는다` : `${subject(heard.name)} ${pose} 자세를 한 번 더 잡으면 알아듣는다. 그 사람이 받힌다`;
  }
  const pose = asked(b, f);
  if (casts(f, d.sweeps)) return `뿔로 모두를 쓸어 치니 수비로 받는다${pose ? `. 한 사람이 ${josa(STANCES[pose].name, '으로', '로')} 새로 바꿔 말을 걸어야 다음 턴에 그친다` : ''}`;
  if (!pose) return null;
  const how = `${josa(STANCES[pose].name, '으로', '로')} 새로 바꾼 사람의 말에 귀를 세운다`;
  return b.round <= EARLY ? `${how}. 다음 턴에도 그 자세면 알아듣는다` : `${how}. ${d.words - (f.mem.gauge ?? 0)}마디를 더 알아들으면 주저앉는다`;
}
/** 떡을 찾는 왕 앞에서 */
function tollSays(b: Battle, u: Unit, f: Unit, d: Toll, given: Orders, command: boolean): string | null {
  const calls = callOf(b, f);
  if (calls === 0) return null;
  const paw = seated(b, f.mem.pawed);
  const [first, ...more] = pawable(b, f, d.pounce);
  /** 떡이 모자라면 덮칠 사람. 호령하거나 숨은 사람이 있으면 짚인 사람이 아닐 수 있다 */
  const prey = more.length > 0 ? undefined : first;
  if (f.mem.own === 1) return `혼자라 내 떡도 받는다. 쉬거나 물건을 쓰면 하나 주는 것이다`;
  if ((f.mem.gauge ?? 0) >= d.most) return `배가 불렀다. 이제 안 주면 ${d.most}턴 주저앉는다. ${prey?.uid === u.uid ? '나는' : prey ? josa(prey.name, '은', '는') : '맞을 사람은'} 수비로 받는다`;
  const at = prey?.uid === u.uid ? '나를' : prey ? josa(prey.name, '을', '를') : '한 사람을';
  const had = givenTo(b, f, marchOf(b, given)).length;
  if (had >= calls) return `떡 ${calls}개가 모였다. 나는 쳐도 덮치지 않는다`;
  if (paw?.uid === u.uid) return `나를 짚어 내 떡은 세지 않는다. ${calls}개가 모이지 않으면 맨 나중에 ${at} 덮친다${prey?.uid === u.uid ? '. 수비로 받는다' : ''}`;
  // 동료가 스스로 줄지는 고르는 명령에 따라 달라져, 이름판의 표시로 알린다
  return !command ? `떡 ${calls}개가 모여야 한다. 쉬거나 물건을 쓰면 하나 주는 것이다. 모자라면 ${at} 덮친다` : `${calls - had}명이 더 쉬거나 물건을 쓰면 떡이 찬다. 모자라면 ${at} 덮친다`;
}
/** 떡을 찧는 왕 앞에서 */
function beatSays(b: Battle, f: Unit, d: Beat): string | null {
  if (beatsOf(b, f).length === 0) return null;
  return b.round <= EARLY ? '나서는 차례대로 박자를 맡고, 차례는 자세에 따라 바뀐다. 쿵이면 치고, 떡이면 쉬거나 고친다' : `쿵이면 치고 떡이면 치지 않는다. ${d.rounds - (f.mem.gauge ?? 0)}판을 더 맞추면 주저앉는다`;
}

/** 앞일을 말하는 머리말. 길동무가 이번 턴 끝에 왕을 굳힐지는 알 수 없다 */
const asItIs = (b: Battle, f: Unit): string => (mayNumb(b, f) ? '길동무가 안 굳히면' : '이대로면');
/** 합격기에 데려간 사람인지 */
const led = (given: Orders, x: Unit): boolean => Object.values(given).some(({ cmd }) => cmd.kind === 'combo' && cmd.mate === x.uid);
/** 나 말고 정해 둔 사람들의 자세 */
const othersPoses = (u: Unit, given: Orders): StanceId[] => Object.entries(given).filter(([uid]) => uid !== u.uid).map(([, o]) => o.stance);
/** 왕의 규칙에서 저마다 선 자리. good은 규칙대로 되는 것, bad는 어긋나거나 위험한 것이다 */
export interface Role {
  /** 몇째로 나서는지. 좁은 화면에는 적지 않는다 */
  nth?: number;
  text: string;
  tone: 'good' | 'bad' | 'plain';
}
/** 이 명령들이면 귀를 닫은 왕에게 맨 먼저 말을 걸 사람. 여럿이 걸어도 한 사람만 듣는다 */
const hailer = (b: Battle, f: Unit, orders: Orders): string | undefined => ((pose) => lineup(b, orders).find((uid) => pose && orders[uid]?.stance === pose && mayHail(b, f, unitOf(b, uid), pose)))(asked(b, f));
/** 이름판에 띄울, 저마다 쥐의 앞인지 뒤인지, 소에게 말을 걸었는지, 떡을 주는지, 몇째 박자를 맡는지 */
export function rolesOf(b: Battle, u: Unit, given: Orders, order: Order): Record<string, Role> {
  const f = bossUnit(b);
  const rule = f && MOBS[f.mob!].rule;
  if (!f || f.mem.down || !rule) return {};
  const orders: Orders = { ...given, [u.uid]: order };
  const mates = living(b, 'ally').filter(canAct);
  const each = (one: (x: Unit) => Role | null): Record<string, Role> => Object.fromEntries(mates.flatMap((x) => ((role) => (role ? [[x.uid, role]] : []))(one(x))));
  switch (rule.kind) {
    case 'race':
      return each((x) => (x.mem.fore === 1 ? { text: '앞', tone: 'plain' } : overtakes(b, x, f, orders) ? { text: '제침', tone: 'good' } : { text: '뒤', tone: 'plain' }));
    case 'deaf': {
      if (deafened(b, f, orders)) return {};
      const [heard, next] = [speakerOf(b, f), hailer(b, f, orders)];
      return each((x) => {
        if (x.uid === heard?.uid) return orders[x.uid] && STANCE_IDS.indexOf(orders[x.uid]!.stance) !== f.mem.heardPose ? { text: '끊김', tone: 'bad' } : { text: '잇기', tone: 'good' };
        return x.uid === next ? { text: '걸기', tone: 'good' } : null;
      });
    }
    case 'toll': {
      const went = marchOf(b, orders);
      const gifts = givenTo(b, f, went);
      return callOf(b, f) === 0 || benumbed(went, f) ? {} : each((x) => (gifts.includes(x.uid) ? { text: '떡', tone: 'good' } : seatOf(b, x) === f.mem.pawed ? { text: '짚임', tone: 'bad' } : null));
    }
    case 'beat': {
      const [beats, line] = [beatsOf(b, f), drummers(b, orders)];
      const sure = settledLine(b, orders);
      return each((x) => {
        const [at, o] = [line.indexOf(x.uid), taskOf(orders, x.uid)];
        const hit = beats[at];
        if (hit === undefined) return null;
        return { nth: at + 1, text: hit ? rule.names.hit : rule.names.rest, tone: !o || !sure ? 'plain' : keeps({ ...x, stance: o.stance }, o.cmd, hit) ? 'good' : 'bad' };
      });
    }
    default:
      return {};
  }
}
/** 이 자세를 고르면 주인이나 왕의 규칙에서 하게 되는 일. 자세 단추에 적는다. crew는 그 자세를 골랐을 때 동료가 할 일까지 더한 명령이다 */
export function poseRole(b: Battle, u: Unit, given: Orders, stance: StanceId, order: Order, crew: () => Orders = () => given): string | null {
  const f = bossUnit(b);
  const rule = f && MOBS[f.mob!].rule;
  if (!f || f.mem.down || !poised(u)) return null;
  if (f.plan?.kind === 'skill' && f.plan.skill === 'wrestle') return f.plan.target === u.uid && stance === LEANS[f.mem.lean ?? 1]!.beat ? '이김' : null;
  // 합격기의 짝은 고른 사람과 함께 나서, 자세로 앞뒤가 바뀌지 않는다
  if (rule?.kind === 'race' && !led(given, u)) {
    const ahead = turnOf(b, u, stance, order.cmd) > turnOf(b, f, f.stance);
    return u.mem.fore === 1 ? (ahead ? null : '뒤로') : ahead ? '제침' : null;
  }
  if (rule?.kind !== 'deaf') return null;
  const mine = speakerOf(b, f)?.uid === u.uid;
  if (stance !== (mine ? STANCE_IDS[f.mem.heardPose!] : asked(b, f))) return null;
  const orders = { ...crew(), [u.uid]: { ...order, stance } };
  if (deafened(b, f, orders)) return null;
  return mine ? '잇기' : hailer(b, f, orders) === u.uid ? '걸기' : null;
}

/** 나설 사람이 모두 정해져 차례가 더 바뀌지 않는지 */
const settledLine = (b: Battle, orders: Orders): boolean => living(b, 'ally').every((x) => orders[x.uid] || led(orders, x) || !canAct(x) || has(x, 'charm'));
/** 왕의 규칙이 일행 모두가 고르는 것에 달렸는지. 이런 왕 앞에서는 동료가 스스로 할 일까지 정해 보아야 알리는 것이 맞는다 */
const CHORUS: readonly RuleDef['kind'][] = ['kite', 'tilt', 'yarn', 'race', 'deaf', 'toll', 'beat'];
export function chorus(b: Battle): boolean {
  const f = bossUnit(b);
  const rule = f && MOBS[f.mob!].rule;
  return !!rule && !f.mem.down && CHORUS.includes(rule.kind);
}

/** 이 명령까지 넣으면 왕의 규칙이 어떻게 되는지. 자세를 고를 때 함께 알린다. 아직 정하지 않은 사람은 빼고 본다 */
export function outcome(b: Battle, u: Unit, given: Orders, order: Order): string | null {
  const f = bossUnit(b);
  const rule = f && MOBS[f.mob!].rule;
  if (rule?.kind === 'kite') {
    const wind = windOf(b, f!, rule);
    if (!wind) return null;
    // 합격기에 데려간 사람이 하기로 한 일은 없던 것이 된다
    if (benumbed(marchOf(b, { ...given, [u.uid]: order }), f!)) return '굳히면 줄이 그대로다';
    const at = f!.mem.gauge! + wind.by + pullOf([...othersPoses(u, given), order.stance]);
    const fate = fateOf(rule, at);
    return `${asItIs(b, f!)} 줄이 ${fate === 'snap' ? '끊긴다' : fate === 'reel' ? '감긴다' : `${at}칸이다`}`;
  }
  if (rule?.kind === 'hands' && handOf(b, f!) >= 0 && poised(u)) {
    const mine = handNo(rule, order.stance);
    const won = beats(rule, mine, handOf(b, f!));
    if (mine < 0) return '손을 내지 않는다';
    // 고치거나 쉬는 사람과 나중에 떨어질 것을 부르는 사람은 손만 낸다
    const strikes = assailants([{ uid: u.uid, cmd: order.cmd }]).length > 0;
    return `${josa(rule.hands[mine]!.name, '을', '를')} 내서 ${won > 0 ? `이긴다${strikes ? `. ${rule.wins}배로 들어간다` : ''}` : won < 0 ? `진다${strikes ? `. ${percent(rule.loses)}만 들어간다` : ''}` : '비긴다'}`;
  }
  if (rule?.kind === 'tilt' && !f!.mem.down) {
    const orders = { ...given, [u.uid]: order };
    const numb = has(f!, 'stun') || benumbed(marchOf(b, orders), f!);
    const pushed = shifted(rule, f!.mem.gauge ?? 0, heaves(b, f!, rule, orders).push);
    const under = living(b, 'ally').some((x) => x.row === 0) ? '앞줄이' : '모두가';
    const ends = (stiff: boolean): string => {
      const at = settled(b, f!, rule, pushed, stiff);
      return at === 0 ? '한가운데 선다' : at >= rule.edge ? `엎어져 ${under} 깔린다` : at <= -rule.edge ? '뒤로 넘어진다' : `${toward(at)} ${Math.abs(at)}칸이다`;
    };
    // 길동무가 굳혀야만 넘어지는 자리면 그쪽도 알린다. 앞으로 넘어지면 우리가 깔린다
    const [calm, stiff] = [ends(numb), ends(true)];
    if (numb || !mayNumb(b, f!) || calm === stiff) return `이대로 턴이 끝나면 ${calm}`;
    return Math.abs(pushed) >= rule.edge ? `${calm}. 길동무가 굳히면 ${pushed > 0 ? `${under} 깔린다` : '넘어진다'}` : `길동무가 안 굳히면 ${calm}`;
  }
  if (rule?.kind === 'race' && !f!.mem.down && poised(u)) {
    const ahead = turnOf(b, u, order.stance, order.cmd) > turnOf(b, f!, f!.stance);
    if (u.mem.fore === 1) return ahead ? '앞에 그대로 있어 제친 것이 아니다' : '뒤로 빠진다. 다음에 다시 제칠 수 있다';
    return ahead ? `쥐를 제친다${assailants([{ uid: u.uid, cmd: order.cmd }]).length > 0 && order.cmd.kind !== 'combo' && !(order.cmd.kind === 'attack' && order.stance === 'counter') ? `. ${rule.passes}배로 들어간다` : ''}` : '뒤에 남는다';
  }
  if (rule?.kind === 'deaf' && !f!.mem.down && poised(u)) {
    const numb = deafened(b, f!, { ...given, [u.uid]: order });
    if (speakerOf(b, f!)?.uid === u.uid) return numb ? '굳어서 들이받지 않는다. 내 말은 다음 턴에 마저 듣는다' : STANCE_IDS[f!.mem.heardPose!] === order.stance ? '받히고 버티면 알아듣는다' : '자세를 바꾸면 못 알아듣는다';
    const pose = asked(b, f!);
    if (order.stance !== pose) return null;
    if (!mayHail(b, f!, u, pose)) return '이미 이 자세라 말이 되지 않는다';
    if (numb) return '굳어서 말을 듣지 못한다';
    const first = hailer(b, f!, { ...given, [u.uid]: order });
    return first === u.uid || !first ? '소에게 말을 건다' : `${subject(unitOf(b, first).name)} 먼저 말을 건다. 소는 한 사람 말만 듣는다`;
  }
  if (rule?.kind === 'toll' && callOf(b, f!) > 0 && benumbed(marchOf(b, { ...given, [u.uid]: order }), f!)) return '굳어서 떡을 받지 않는다';
  if (rule?.kind === 'toll' && callOf(b, f!) > 0) return `떡 ${givenTo(b, f!, marchOf(b, { ...given, [u.uid]: order })).length}/${callOf(b, f!)}`;
  if (rule?.kind === 'beat' && beatsOf(b, f!).length > 0) {
    const orders = { ...given, [u.uid]: order };
    const [beats, line] = [beatsOf(b, f!), drummers(b, orders)];
    // 합격기는 두 사람이 잇달아 두 박자를 맡는다
    const mine = [u, ...(order.cmd.kind === 'combo' ? [unitOf(b, order.cmd.mate)] : [])].flatMap((x) => {
      const at = line.indexOf(x.uid);
      const hit = beats[at];
      return hit === undefined ? [] : [{ hit, name: `${at + 1}번째 ${hit ? rule.names.hit : rule.names.rest}`, fits: keeps({ ...x, stance: order.stance }, order.cmd, hit) }];
    });
    const [one, two] = mine;
    if (!one) return null;
    const ends = (fits: boolean): string => (fits ? '맞고' : '어긋나고');
    const says = !two ? `${one.name}이라 ${one.fits ? '박자가 맞는다' : one.hit ? '쳐야 맞는다' : '치지 않아야 맞는다'}`
      : one.fits === two.fits ? `${josa(one.name, '과', '와')} ${josa(two.name, '이', '가')} 모두 ${one.fits ? '맞는다' : '어긋난다'}`
      : `${josa(one.name, '은', '는')} ${ends(one.fits)} ${josa(two.name, '은', '는')} ${two.fits ? '맞는다' : '어긋난다'}`;
    return `${settledLine(b, orders) ? '' : '지금 차례라면 '}${says}`;
  }
  const pair = rule?.kind === 'yarn' ? threaded(b, f!) : null;
  if (!pair) return null;
  const line = marchOf(b, { ...given, [u.uid]: order }).map(({ uid }) => uid);
  if (!pair.every((x) => line.includes(x.uid))) return null;
  return adjoins(line, pair) ? '이대로면 실이 이어진다' : '이대로면 차례가 어긋난다';
}

/** 이 명령으로 때리면 왕의 눈금이 우리에게 좋게 움직이는지. 별을 세는 왕에게는 아직 쓰지 않은 수, 세상을 고치는 왕에게는 바뀐 것을 써먹는 수다 */
export function boon(b: Battle, u: Unit, stance: StanceId, cmd: Command): string | undefined {
  const boss = bossUnit(b);
  // 별의 번호가 없으면 왕을 때리는 일이 아니다
  const no = boss && !boss.mem.down ? starOf(cmd, stance) : 0;
  if (!boss || no === 0) return undefined;
  const { rule } = MOBS[boss.mob!];
  if (rule?.kind === 'stars') return shines(boss, no) ? undefined : '새 별';
  const { law } = b;
  // 함께 나서는 짝도 바뀐 것을 써먹는다
  const crew = cmd.kind === 'combo' ? [{ ...u, stance }, unitOf(b, cmd.mate)] : [{ ...u, stance }];
  return rule?.kind === 'patch' && law && crew.some((x) => exploits(law, x, x.stance, cmd)) ? '얼룩' : undefined;
}

/** 부고의 날이 이만큼 남으면 알린다 */
const DUE = 2;
/** 지금 잡아야 하는 적. 이 사람이 닿지 못하는 적은 말하지 않는다 */
function urgent(b: Battle, u: Unit, f: Unit): string | null {
  const trait = traitOf(f);
  const hits = (id: SkillId): boolean => skillTargets(b, u, id).includes(f);
  if (!reaches(b, u, f)) return null;
  if (trait?.id === 'hatch' && (f.mem.hatch ?? 1) <= 1 && !has(f, 'frost')) {
    const holds = usable(b, u, (s) => stuns(s) || s.gives?.status === 'frost').find(hits);
    const out = MOBS[trait.into].trait?.id === 'usurp' ? ousted(b, f) : undefined;
    const soon = `${subject(f.name)} 곧 ${josa(MOBS[trait.into].name, '이', '가')} 된다`;
    if (out) return `${soon}. 깨어나며 ${josa(out.name, '을', '를')} 밀어낸다. 그쪽이 더 세면 둔다`;
    // 왕이 지키는 알은 깨뜨리면 왕이 성을 낸다
    const lord = bossUnit(b);
    const rule = lord && MOBS[lord.mob!].rule;
    if (rule?.kind === 'sky' && rule.nest === f.mob && !has(lord!, 'rage')) return `${soon}. ${holds ? `${josa(SKILLS[holds].name, '을', '를')} 걸면 멎는다` : `그 전에 깨뜨리면 ${subject(lord!.name)} 성을 낸다`}`;
    return `${soon}. 그 전에 쓰러뜨린다${holds ? `. ${josa(SKILLS[holds].name, '을', '를')} 걸어도 멎는다` : ''}`;
  }
  if (trait?.id === 'clump' && f.form === 0 && living(b, 'enemy').some((x) => x !== f && traitOf(x)?.id === 'clump' && x.form === 0)) return `둘이 턴 끝까지 서 있으면 하나로 뭉쳐 커진다. ${f.name} 하나를 먼저 잡는다`;
  if (trait?.id === 'omen') {
    const prey = living(b, 'ally').find((x) => (x.status.doomed ?? Infinity) <= DUE);
    if (prey) return `${prey.name}의 부고가 ${prey.status.doomed === 1 ? '이번 턴' : '다음 턴'}에 온다. ${josa(f.name, '을', '를')} 잡거나 ${josa(WASHERS, '으로', '로')} 씻는다`;
  }
  if (trait?.id === 'puppet' && canAct(f)) {
    const tied = living(b, 'enemy').find((x) => x.mem.pulled === seatOf(b, f));
    if (tied) return `${f.name}의 줄에 매여 ${subject(tied.name)} 두 번 때린다. 그 전에 ${josa(f.name, '을', '를')} 잡거나 굳힌다`;
  }
  if (trait?.id === 'thief' && f.mem.loot) return `${subject(f.name)} 훔친 돈을 들고 달아난다. 지금 잡으면 ${TRAITS.thief.by}배로 돌려받는다`;
  if (trait?.id === 'runner' && (f.mem.left ?? 0) <= 0) {
    const gifts = ITEM_IDS.filter((id) => MOBS[f.mob!].drop?.[id]).map((id) => ITEMS[id].name);
    return `${subject(f.name)} 곧 달아난다. 그 전에 잡${gifts.length > 0 ? `으면 ${josa(listed(gifts), '을', '를')} 줄 때가 있다` : '는다'}`;
  }
  if (trait?.id === 'wish' && folded(f)) return `${josa(f.name, '이', '가')} 작은 학을 ${f.mem.folds}마리 접었다. ${TRAITS.wish.hits - f.mem.folds!}대만 더 치면 적이 모두 낫는다. 먼저 잡거나 굳힌다`;
  if (f.mem.sac) return `${subject(f.name)} 피를 ${Math.round(f.mem.sac)}만큼 모았다. 지금 잡으면 가장 다친 사람이 되찾는다`;
  if (f.mem.latch === seatOf(b, u)) return `${subject(f.name)} 나에게 들러붙었다. 이어서 물수록 더 아프다. 수비로 받으면 떨어진다`;
  if (trait?.id === 'grip') {
    const prey = living(b, 'ally').find((x) => biterOf(b, x) === f);
    if (prey) return `${subject(prey.name)} ${f.name}에게 물렸다. 다른 사람이 한 번에 ${Math.ceil(f.maxHp * TRAITS.grip.at)}만큼 때리면 놓는다`;
  }
  if (trait?.id === 'upstream' && f.form === 0 && f.mem.steps === TRAITS.upstream.turns - 1 && hitters(b, f).length === 0) return `${subject(f.name)} 곧 폭포를 다 올라 붉게 물든다. 한 대라도 때리면 내려온다`;
  if (f.mem.mimic) return `${subject(f.name)} 지난 턴에 맞은 것을 흉내 내 크게 때린다. 먼저 잡거나 수비로 받는다`;
  if (f.mem.embers) return `${josa(f.name, '은', '는')} 불씨만 남았다. 이번 턴 안에 한 번 더 치지 않으면 되살아난다`;
  if (f.mem.took) return `${subject(f.name)} 가방에서 ${josa(ITEMS[ITEM_IDS[f.mem.took - 1]!].name, '을', '를')} 훔쳤다. 달아나기 전에 잡으면 ${TRAITS.filch.by}개로 돌려받는다`;
  return null;
}

/** 띠의 신마다의 규칙. 머리 위의 말을 규칙의 말로 덮어, 준비한 기술이 보이지 않는다 */
const HUSHED: readonly (RuleDef['kind'] | undefined)[] = ['kite', 'riddle', 'yut', 'yarn', 'hands', 'tilt', 'fetch', 'oracle', 'race', 'deaf', 'toll', 'beat'];
/** 천벌로 무너져도 멈추지 않아, 세게 때리라는 말만 따르면 해를 입는 규칙 */
const STERN: readonly (RuleDef['kind'] | undefined)[] = ['song', 'hex', 'lesson', 'climb', 'wheel', 'redlight', 'avalanche', 'thirst', 'patch', 'boast', 'guises', ...HUSHED];
/** 머리 위의 말이 덮어 버린, 신이 이번 턴에 준비한 기술과 그것이 미치는 곳. was와 given은 아무도 나서기 전의 형편과 지금까지 고른 명령이다. hot은 주황 예고라 수비로 크게 덜 맞는지다 */
export function hushed(b: Battle, was = b, given: Orders = {}): { name: string; to: string; hot: boolean } | null {
  const f = bossUnit(b);
  if (!f || !canAct(f) || f.plan?.kind !== 'skill' || !f.tell || !HUSHED.includes(MOBS[f.mob!].rule?.kind)) return null;
  // 떡이 모자라면 준비한 기술 대신 덮치고, 한 사람이라도 제치면 헛돈다
  if (givenTo(was, f, marchOf(was, given)).length < callOf(was, f) || passer(was, given)) return null;
  const { name, reach, power } = MOB_SKILLS[f.plan.skill];
  return power > 0 && f.tell.text !== name ? { name, to: reach === 'all' ? '모두' : reach === 'front' ? '앞줄 모두' : '한 사람', hot: warns(f) } : null;
}

/** 척만 하거나, 못 벗겼을 때만 덮치거나, 다음 턴의 일을 말하는 왕. 정말 덮치는 턴인지는 스스로 가려내야 한다 */
const COY: readonly (RuleDef['kind'] | undefined)[] = ['boast', 'guises', 'lag'];
/** 수비보다 나은 답이 있는 큰 기술 */
const answered = (f: Unit, rule: RuleDef | undefined): boolean => (rule?.kind === 'fetch' && casts(f, rule.bites)) || (rule?.kind === 'race' && casts(f, rule.laps));
/** 주인이나 왕이 이번 턴에 모두를 치겠다고 머리 위에 알린 기술의 이름. 수비로 받을 것만 센다. 왕의 말이 규칙만 알리고 있으면 없다 */
function onAll(b: Battle): string | null {
  const f = bossUnit(b);
  if (!f || !canAct(f) || !warns(f) || pierces(f) || f.plan?.kind !== 'skill') return null;
  const { rule } = MOBS[f.mob!];
  const { skill } = f.plan;
  const { name, reach, power } = MOB_SKILLS[skill];
  const open = isLord(f.mob!) || f.tell!.text === name || (rule !== undefined && (Object.values(rule) as unknown[]).includes(skill)) || (rule?.kind === 'climb' && skill in rule.storms);
  return open && reach === 'all' && power > 0 && !COY.includes(rule?.kind) && !answered(f, rule) ? name : null;
}

/** 머리 위에 알린, 모두에게 오는 기술의 이름 */
const sweeping = (b: Battle): string | null => {
  const f = living(b, 'enemy').find((x) => canAct(x) && x.tell?.tone === 'warn' && x.plan?.kind === 'skill' && MOB_SKILLS[x.plan.skill].reach === 'all');
  return f?.plan?.kind === 'skill' ? MOB_SKILLS[f.plan.skill].name : null;
};

/** 지금 가장 먼저 알아야 할 것. 특별한 것이 없으면 null. command는 동료에게도 직접 명령하는지, turn은 내 차례가 왔을 때의 싸움, now는 턴이 시작될 때의 싸움, stance는 지금 골라 둔 자세다 */
export function advice(b: Battle, u: Unit, command: boolean, given: Orders = {}, turn = b, stance: StanceId = 'normal', now = b): string | null {
  if (called(b, u)) {
    const wide = sweeping(b);
    const last = (bossUnit(b)?.mem.hush ?? 0) >= HUSH_MAX - 1;
    return `이름이 불렸다. ${last ? '이번에도 대답이 없으면 붓을 놓는다' : '공격하거나 기술을 쓰면 대답한 것이 된다'}. ${wide ? `${josa(wide, '이', '가')} 오니 수비 자세로 쉰다` : '쉬거나 반격 자세로 기다린다'}`;
  }
  if (has(u, 'fear')) return COWED;
  if (has(u, 'sealed')) return SEALED;
  if (has(u, 'drowsy')) return DROWSY;
  if (has(u, 'dizzy') && living(b, 'enemy').filter((x) => !dozes(x)).length > 1) return DIZZY;
  const [caller] = callersOf(turn, unitOf(turn, u.uid));
  if (caller && !proof(u, 'charm')) return `${subject(caller.name)} 내 이름을 부른다. 나서서 치면 홀린다. 고치거나 쉬거나 반격 자세로 기다린다`;
  /** 모두 제 일을 마친 뒤의 나. 버티거나 무적이면 얼지 않는다 */
  const after = unitOf(b, u.uid);
  const cold = has(u, 'chilled') && !has(after, 'steady') && !has(after, 'vajra') ? TRAITS.chiller.turns - (u.mem.chilled ?? 1) : Infinity;
  if (cold <= 0) return FROZEN;
  const biter = biterOf(b, u);
  if (biter) return `${biter.name}에게 물려 그것만 겨눌 수 있다. 잡거나 ${josa(WASHERS, '으로', '로')} 씻으면 풀려난다`;
  const other = living(b, 'ally').find((x) => called(b, x));
  if (other) {
    const wide = sweeping(b);
    const mine = wide ? `${josa(wide, '이', '가')} 모두에게 오니 수비로 받는다` : b.momentum >= FULL && ready(b, u, other) ? '둘이 합격기만 쓰지 않으면 된다' : '나는 쳐도 된다';
    return `${other.name}의 이름이 불렸다. ${command ? '그 사람은 쉬게 한다' : '대답하지 않고 넘길 것이다'}. ${mine}`;
  }
  const best = urge(b, u, given, turn);
  /** 이 적이 모은 기를 끊을 기술의 이름. 다친 사람을 살리는 것이 먼저면 없다 */
  const cutOf = (f: Unit): string | null => {
    const id = best && SKILLS[best].cuts ? cutter(b, u, f) : null;
    return id && SKILLS[id].name;
  };
  // 끊을 수 있는 적이 있으면 그 적부터 알린다
  const rank = (f: Unit): number => (cutOf(f) ? 2 : loaded(f) ? 1 : 0);
  const foes = living(b, 'enemy').sort((x, y) => rank(y) - rank(x));
  const low = best && SKILLS[best].mend ? faint(b) : null;
  const down = best && SKILLS[best].raise ? fallen(b, 'ally')[0] : undefined;
  /** 기를 모으려는 적에게 다음 턴에 할 일. 끊을 길이 없으면 otherwise */
  const brace = (f: Unit, otherwise = ''): string => {
    if (has(f, 'grit')) return `. ${clenched(f)}`;
    const spare = spareCut(b, u, f);
    return spare ? `. ${josa(SKILLS[spare].name, '을', '를')} 아껴 두었다가 그때 끊는다` : otherwise;
  };
  const hold = usable(b, u, stuns)[0];
  const who = (uid: string | undefined): string => (uid === u.uid ? '나' : (b.units.find((x) => x.uid === uid)?.name ?? '누군가'));
  const lure = usable(b, u, (s) => s.gives?.status === 'taunt')[0];
  const lulled = tallier(turn)?.mem.count === TRAITS.counting.turns - 1 && !has(u, 'steady') && !has(unitOf(turn, u.uid), 'vajra');
  // 움직이면 곧바로 잠드는 것이 적이 벌일 일보다 급하다. 사람을 살리거나 모은 기를 끊는 것만 먼저다
  if (lulled && !low && !down && !foes.some(cutOf)) return LULLED;
  for (const f of foes.filter(canAct)) {
    const cut = cutOf(f);
    const p = f.plan;
    const skill = p?.kind === 'skill' ? p.skill : null;
    const to = p && 'target' in p ? p.target : undefined;
    if (skill === 'wrestle') {
      const lean = LEANS[f.mem.lean ?? 1]!;
      const beat = `${STANCES[lean.beat].name} 자세로 맞붙으면 이긴다`;
      return to === u.uid ? `대장이 ${lean.text}. ${beat}` : `${who(to)}의 샅바를 잡았다. 대장이 ${lean.text}. 그 사람이 ${beat}`;
    }
    if (skill === 'rush' && cut) return `${who(to)}에게 돌진한다. 선공 자세로 ${josa(cut, '을', '를')} 쓰면 끊긴다`;
    // 앞줄에 내가 숨어 있어 뒷줄을 노리는 것이라, 드러나면 나를 다시 고른다
    if (skill === 'rush' && to !== u.uid && has(u, 'hide') && u.row < unitOf(b, to!).row) return `${who(to)}에게 돌진한다. 내가 치면 드러나 나에게 온다`;
    if (skill === 'rush') return to === u.uid ? '돌진이 온다. 수비로 받으면 엄니가 땅에 박힌다' : `${who(to)}에게 돌진한다. 수비로 받으면 엄니가 박힌다`;
    if (p?.kind === 'charge' && p.skill === 'rush') return `땅을 긁는다. 다음 턴에 ${who(to)}에게 돌진한다${brace(f)}`;
    if (p?.kind === 'charge' && p.skill === 'wrestle') return `샅바를 잡으러 온다. 다음 턴에 ${subject(who(to))} 씨름을 한다. 몸이 쏠리는 쪽을 본다`;
    if (skill === 'nail') return '손톱을 먹고 우리 가운데 한 사람의 얼굴을 훔치려 한다';
    if (skill === 'tidal') return '해일이 온다. 여의주를 깨거나, 수비와 금강불괴로 버틴다';
    if (skill === 'trample' && f.tell?.target) return f.tell.target === u.uid ? '나를 밟으려 한다. 수비로 받아 낸다' : `${josa(who(to), '을', '를')} 밟으려 한다. 그 사람은 수비로 받는다`;
    if (p?.kind === 'charge' && p.skill === 'inferno') {
      if (hold && !has(f, 'steady')) return `몸을 달군다. 움직이기 전에 ${josa(SKILLS[hold].name, '을', '를')} 걸면 멎는다`;
      if (hold && !has(f, 'grit')) return `몸을 달군다. 지금은 ${josa(SKILLS[hold].name, '을', '를')} 버틴다. 아껴 두었다가 다음 턴에 기를 끊는다`;
      return `몸을 달군다. 다음 턴에 숨을 내뿜는다${brace(f, '. 모두 수비로 받는다')}`;
    }
    const big = menace(b, u, f, { cut, hold, lure, who, brace }, given);
    if (big) return big;
    // 쓰러지려는 사람을 살리는 것이 먼저다
    if (p?.kind === 'charge' && !low && !down) return `${subject(f.name)} 기를 모은다. 다음 턴에 크게 때린다${brace(f, `. ${receive(f)}`)}`;
    if (skill === 'surge') return '물속에서 솟구친다. 수비로 받는다';
    if (skill === 'inferno') return cut ? `달궈진 숨이 온다. 선공 자세로 ${josa(cut, '을', '를')} 쓰면 끊긴다` : '달궈진 숨이 온다. 수비나 금강불괴로 버틴다';
    if (f.charging && skill) return `${subject(f.name)} 기를 모았다. ${has(f, 'grit') ? clenched(f) : cut ? `선공 자세로 ${josa(cut, '을', '를')} 쓰면 끊긴다` : pierces(f) ? receive(f) : '끊지 못하면 수비로 버틴다'}`;
  }
  const wide = onAll(b);
  const king = foes.find((f) => f.mob === b.boss);
  if (low || down) {
    // 수비로 받지 않고 넘기는 길이 있으면 그것부터 알린다
    const way = king && canAct(king) && answered(king, MOBS[king.mob!].rule) && !passer(now, given) ? court(b, u, king, command, given, turn, stance, now) : null;
    if (way) return way;
    const { name } = SKILLS[best!];
    const woe = down ? `${subject(down.name)} 쓰러졌다` : `${low!.uid === u.uid ? '내가' : subject(low!.name)} 위험하다`;
    return `${woe}. ${wide ? `${wide}에 대비해 수비 자세로 ${josa(name, '을', '를')} 쓴다` : `${josa(name, '으로', '로')} ${down ? '일으킨다' : '살린다'}`}`;
  }
  if (king && isLord(king.mob!) && wide) return `${josa(wide, '이', '가')} 모두에게 온다. 수비로 받는다`;
  if (lulled) return LULLED;
  if (cold === 1 && foes.some((f) => traitOf(f)?.id === 'chiller' && canAct(f))) return CHILLED;
  const soon = foes.filter(canAct).map((f) => urgent(b, u, f)).find((x) => x !== null);
  if (soon) return soon;
  const rain = foes.filter(canAct).find((f) => {
    const trait = traitOf(f);
    return trait?.id === 'rainy' && f.plan?.kind === 'skill' && f.plan.skill === trait.skill;
  });
  if (rain) return `${subject(rain.name)} 비를 뿌리려 한다. 젖으면 번개는 더 아프고 불은 덜 듣는다`;
  const lord = king;
  if (!lord) return null;
  if (lord.look !== null) {
    const real = living(b, 'ally').find((x) => x.cls === lord.look);
    if (real) return real.uid === u.uid ? '가짜가 내 얼굴을 하고 있다. 내가 때리면 크게 휘청인다' : `${real.name}의 얼굴이다. 본인이 때리면 크게 휘청인다`;
  }
  const orb = light(b, u);
  if (orb) return orb;
  const husk = foes.find((f) => traitOf(f)?.id === 'decoy');
  if (husk) {
    const wide = usable(b, u, (s) => s.target === 'foes' && s.blow !== undefined)[0];
    return `${subject(husk.name)} 앞에서 대신 맞는다. ${wide ? `${josa(SKILLS[wide].name, '은', '는')} 뒤에 있는 ${lord.name}에게도 닿는다` : '먼저 치운다'}`;
  }
  const { rule } = MOBS[lord.mob!];
  // 벽에 끼어 덜 듣는 턴에도 세게 때려 봐야 헛되다
  const stern = rule?.kind === 'lag' ? (doing(lord, rule)?.takes ?? 1) < 1 : STERN.includes(rule?.kind) && (lord.plan?.kind !== 'idle' || bluffing(b, lord));
  if (has(lord, 'broken') && !stern) return `${subject(lord.name)} ${lord.mob === 'reaper' ? '붓을 놓고 쉰다' : '무너졌다'}. ${best && !SKILLS[best].blow ? `${josa(SKILLS[best].name, '을', '를')} 걸면 모두의 한 방이 커진다` : best ? `맹공 자세로 ${josa(SKILLS[best].name, '을', '를')} 먹인다` : '맹공 자세로 크게 때린다'}`;
  if (lord.mob === 'bulgasari') return lord.mem.fixed ? rally(b, u, lord) : HOPELESS[Math.min(b.round, HOPELESS.length) - 1]!;
  if (lord.mem.turned === b.round) return '앞사람이 치면 둔갑한다. 하려던 일도 그만둔다';
  return court(b, u, lord, command, given, turn, stance, now);
}

/** 주인에게 졌을 때 짚어 주는 것. 끼운 기술에서 뽑아 두 마디만 한다. charged는 이번 싸움에서 적이 끊을 만한 기를 모은 적이 있는지다 */
export function hindsight(slots: readonly SkillId[], charged: boolean): string {
  const own = (want: (s: SkillDef) => boolean): string | undefined => slots.map((id) => SKILLS[id]).find(want)?.name;
  const cut = charged ? own((s) => s.cuts === true) : undefined;
  const cure = own((s) => s.mend !== undefined);
  const curse = own(softens);
  return [
    cut && `적이 기를 모으면 선공 자세로 ${josa(cut, '을', '를')} 써서 끊는다.`,
    cure && `${josa(cure, '으로', '로')} 다친 사람부터 살린다.`,
    curse && `${josa(curse, '을', '를')} 걸어 두면 모두의 한 방이 커진다.`,
    '크게 맞을 턴에는 수비로 받고, 틈이 보이면 가장 센 기술을 먹인다.',
  ].filter((x) => x !== undefined).slice(0, 2).join(' ');
}

/** 기를 모은 적이 있을 때 끊는 기술의 설명. to는 겨눈 적이고, 모두를 치는 기술에는 없다. lead는 그 적보다 먼저 움직일 확률, open은 이 기술이 닿는 적이다 */
export function breaks(b: Battle, to: Unit | null = null, lead: (f: Unit) => number = () => 1, open: readonly Unit[] = living(b, 'enemy')): string | null {
  const full = open.filter((x) => x.charging !== null);
  const f = to ? full.find((x) => x.uid === to.uid) : (full.find((x) => !has(x, 'grit')) ?? full[0]);
  if (f && has(f, 'grit')) return `${subject(f.name)} 이를 악물었다. 이번에는 끊기지 않는다`;
  if (f) return lead(f) < 1 ? `늦을 수 있다. ${f.name}보다 먼저 움직여야 모은 기를 끊는다` : `지금 쓰면 ${josa(f.name, '이', '가')} 모은 기를 끊는다`;
  const other = full.find((x) => !has(x, 'grit'));
  return other ? `${josa(other.name, '을', '를')} 겨눠야 모은 기를 끊는다` : null;
}
