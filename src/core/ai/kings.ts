import type { Blaze, Bout, Climb, Hex, Lesson, Loan, Lure, Robber, Shove, Song, Tie, Turncoat, Wheel } from '../../data/kings';
import { MOBS } from '../../data/mobs';
import { COMBOS, MOB_SKILLS, SKILLS } from '../../data/skills';
import { STATUSES } from '../../data/status';
import { around, bannedBy, beatOf, blockedBy, borne, braceOf, canAct, casts, coolOf, debtors, eyed, filled, flouts, flowOf, footing, has, holding, holdsOn, plainDamage, poised, pushed, rattled, seated, spurns, surgeOf, tiedTo, turned, unitOf, wooed } from '../battle';
import type { Battle, Command, Order, SkillId, StanceId, Unit } from '../types';
import { partnerIn, type Orders } from './foresee';
import { atTurn, bite, castWorth, danger, dazeWorth, freed, harmWorth, hpWorth, menace, rateOf, sooner, type View } from './view';

// 저마다 다른 것을 겨루는 왕들. 때려서 깎는 값어치 말고, 왕의 규칙이 이 일에 매기는 값을 셈한다

/** 왕이 이만큼의 턴 동안 무너져 있는 값어치. 더 아프게 맞고, 그동안 때리지도 못한다 */
const slumpWorth = (v: View, boss: Unit, turns: number): number => dazeWorth(v, turns) + danger(v, boss) * Math.min(turns, v.long);

/** 이 명령까지 나가면 턴이 끝날 때 왕이 굳어 있는지. 그러면 턴 끝에 벌일 일을 벌이지 못한다 */
const numbs = (boss: Unit, { cmd }: Order): boolean => !canAct(boss) || (cmd.kind === 'skill' && SKILLS[cmd.skill].gives?.status === 'stun' && cmd.target === boss.uid && !has(boss, 'steady'));

/** 넘어서야 할 것에 견준 몫이 이만할 때, 운까지 따져 넘어설 확률 */
const over = (share: number): number => Math.max(0, Math.min(1, (share - 0.9) / 0.2));
/** 여럿이 함께 채우는 것에 내 몫이 더해져 넘어설 확률이 느는 만큼 */
const tips = (rest: number, mine: number): number => over(rest + mine) - over(rest);

/** 빼앗긴 기술을 되찾기까지의 턴 */
const AWAY = 3;
/** 기술 하나를 빼앗기는 값. 왕이 제 것으로 한 번 쓰고, 나는 되찾을 때까지 쓰지 못한다. 기다려야 하는 기술은 빼앗겨도 덜 아쉽다 */
function lossOf(v: View, boss: Unit, d: Robber, id: SkillId): number {
  const { mend, blow, wait } = SKILLS[id];
  const idle = Math.max(0, AWAY - wait) / AWAY;
  return castWorth(v, boss, mend ? d.copies.mend : blow ? d.copies.blow : d.copies.other) + harmWorth(v, rateOf(v, v.me)) * idle;
}
/** 엿보이는 동안 이 기술을 보이는 값. 무엇이든 보일 때까지 눈을 떼지 않으므로, 가장 하찮은 것보다 더 아까운 만큼만 친다 */
const bareWorth = (v: View, boss: Unit, d: Robber, id: SkillId): number => lossOf(v, boss, d, id) - Math.min(...v.me.slots.filter((x) => x === id || blockedBy(v.b, v.me, x) === null).map((x) => lossOf(v, boss, d, x)));
/** 훔치는 왕. 눈여겨보이는 동안 쓴 기술은 다음 턴에 빼앗기고, 한 턴에 크게 때리면 훔친 것을 떨어뜨린다 */
function robber(v: View, boss: Unit, d: Robber, { stance, cmd }: Order, dealt: number): number {
  const lost = cmd.kind === 'skill' && eyed(v.b, boss)?.uid === v.me.uid ? bareWorth(v, boss, d, cmd.skill) : 0;
  if (!holding(boss)) return -lost;
  const need = boss.maxHp * d.drop;
  return tips((boss.mem.struck ?? 0) / need, dealt / need) * (slumpWorth(v, boss, 1) + menace(v, boss) * sooner(v, stance, cmd, boss)) - lost;
}

/** 모래판에서 밀고 밀리는 왕. 모두가 준 피해와 버틴 힘이 버티는 힘을 넘어야 밀려난다 */
function shove(v: View, boss: Unit, d: Shove, { stance }: Order, dealt: number): number {
  if (boss.form === 1 || casts(boss, d.toss)) return 0;
  const mine = dealt / (boss.maxHp * d.hold) + (stance === 'guard' ? d.brace : 0);
  // 밀리지 않으면 다가오므로, 밀고 못 밀고는 두 걸음 차이다
  return (tips(pushed(v.b, boss, d), mine) * (slumpWorth(v, boss, d.flat) + castWorth(v, boss, d.toss))) / d.steps;
}

/** 장단을 되풀이하는 왕. 모두가 박자에 맞는 자세를 잡아야 흥이 오른다 */
function song(v: View, boss: Unit, d: Song, { stance }: Order): number {
  const beat = beatOf(boss, d);
  if (!beat || stance !== beat.stance) return 0;
  const others = around(v.b, 'ally').filter((x) => x.uid !== v.me.uid);
  // 아직 정하지 않은 사람은 함께 맞출 것으로 본다
  const kept = others.filter((x) => poised(unitOf(v.now, x.uid)) && (v.given[x.uid]?.stance ?? beat.stance) === beat.stance).length;
  if (kept === others.length) return slumpWorth(v, boss, d.trance) / d.joy;
  // 한 사람이라도 맞추면 목청을 높이지 않는다
  return kept === 0 && (boss.mem.louder ?? 1) < 1 + d.louder * d.most ? danger(v, boss) * d.louder * Math.min(v.long, 5) : 0;
}

/** 불길이 커지는 왕. 턴마다 한 칸씩 커지므로, 한 턴에 끌 수 있는 만큼을 함께 꺼야 늘어지는 데에 가까워진다 */
function blaze(v: View, boss: Unit, d: Blaze, { stance, cmd }: Order): number {
  const { gauge = 0, doused = 0 } = boss.mem;
  const cool = coolOf(v.b, cmd);
  if (cool <= 0 || gauge <= 0) return 0;
  const delay = (cool * castWorth(v, boss, d.inferno)) / d.bursts;
  // 큰 불을 내고 나면 불길이 조금만 남는다. 왕보다 늦게 움직이는 만큼만 그 남은 것을 끈다
  const bursts = casts(boss, d.inferno);
  const heat = bursts ? d.rests : gauge + doused;
  const share = bursts ? 1 - sooner(v, stance, cmd, boss) : 1;
  /** 이대로 되풀이하면 다 꺼질 때까지의 턴. 그동안 커지는 칸도 함께 꺼야 한다 */
  const turns = Math.max(1, Math.ceil((heat - 1) / (d.most - 1)));
  // 늘어지는 턴은 불이 꺼진 그 턴까지 친다
  return share * (enough(v, d, doused + cool, heat) && turns < v.long ? delay + (cool / (heat + turns - 1)) * slumpWorth(v, boss, d.ash + 1) : delay);
}
/** 이번 턴에 끌 수 있는 만큼을 다 끄는지. 아직 정하지 않은 사람은 함께 끌 것으로 본다 */
const enough = (v: View, d: Blaze, cool: number, heat: number): boolean => around(v.b, 'ally').some((x) => x.uid !== v.me.uid && !v.given[x.uid]) || cool >= Math.min(d.most, heat);

/** 이 명령이 이번 턴에 이 적을 때리는 것인지. 늦게 떨어지는 것은 아니다 */
function strikes({ stance, cmd }: Order, to: Unit): boolean {
  if (cmd.kind === 'attack') return stance !== 'counter' && cmd.target === to.uid;
  if (cmd.kind === 'combo') return COMBOS[cmd.combo].target === 'foes' || cmd.target === to.uid;
  if (cmd.kind !== 'skill') return false;
  const { blow, follows, later, target } = SKILLS[cmd.skill];
  return (blow !== undefined || follows === true) && !later && (target === 'foes' || cmd.target === to.uid);
}
/** 정해 둔 명령대로면 이번 턴에 이 적을 때릴 사람들. 합격기로 나선 둘은 함께 센다 */
export function strikers(b: Battle, to: Unit, given: Orders): Unit[] {
  const partner = partnerIn(given);
  return Object.entries(given).filter(([uid, o]) => uid !== partner && strikes(o, to)).flatMap(([uid, { cmd }]) => (cmd.kind === 'combo' ? [uid, cmd.mate] : [uid])).map((uid) => unitOf(b, uid));
}
/** 정해 둔 명령대로면 반격 자세로 기다릴 사람들. 이 적이 다가와 때리면 되받아쳐, 때린 사람이 하나 는다 */
export function waiters(b: Battle, to: Unit, given: Orders): Unit[] {
  const out = strikers(b, to, given);
  return Object.entries(given).filter(([, o]) => o.stance === 'counter').map(([uid]) => unitOf(b, uid)).filter((x) => canAct(x) && !out.includes(x));
}
/** 두 사람을 한 실로 묶는 왕. 묶인 둘이 한 턴에 함께 때려야 실이 끊긴다. 짝이 아직 정하지 않았으면 반반으로 본다 */
function tie(v: View, boss: Unit, d: Tie, order: Order, dealt: number): number {
  const mate = tiedTo(v.b, v.me);
  if (!mate || dealt <= 0 || !strikes(order, boss)) return 0;
  // 합격기에 따라나선 짝은 그 합격기로 때린다
  const led = [order, ...Object.values(v.given)].find((o) => o.cmd.kind === 'combo' && o.cmd.mate === mate.uid) ?? v.given[mate.uid];
  const odds = led ? Number(strikes(led, boss)) : canAct(mate) ? 0.5 : 0;
  return odds * slumpWorth(v, boss, d.tangled);
}

/** 더 아프게 때린 줄에 붙는 왕. 편을 들지 않는 줄이 더 때려야 갈아타고, 이어서 갈아타게 하면 고꾸라진다 */
function turncoat(v: View, boss: Unit, d: Turncoat, _: Order, dealt: number): number {
  const { friend, fore = 0, rear = 0, gauge = 0, down } = boss.mem;
  if (down || friend === undefined || dealt <= 0) return 0;
  const mine = dealt / (v.me.row === friend ? d.favors : 1);
  /** 편을 들지 않는 줄이 이만큼 앞설 때 갈아탈 확률 */
  const turns = (lead: number, all: number): number => Math.max(0, Math.min(1, 0.5 + (2 * lead) / Math.max(1, all)));
  const lead = friend === 0 ? rear - fore : fore - rear;
  const odds = turns(lead + (v.me.row === friend ? -mine : mine), fore + rear + mine) - turns(lead, fore + rear);
  return (odds * (gauge + 1) * slumpWorth(v, boss, d.dizzy)) / d.flips;
}

/** 왕에게서 저주를 한 겹 덜어 내는 값어치 */
const eased = (v: View, boss: Unit, d: Hex): number => slumpWorth(v, boss, d.sane) / d.layers;
/** 이 사람이 진 저주를 털어 내는 값어치. 왕이 다치지만, 덜어 낸 만큼이 되돌아간다 */
function shedWorth(v: View, x: Unit): number {
  const boss = v.foes.find((f) => f.mob === v.b.boss);
  const rule = boss && MOBS[boss.mob!].rule;
  return rule?.kind === 'hex' ? borne(x) * (harmWorth(v, boss!.maxHp * rule.backlash) - eased(v, boss!, rule)) : 0;
}
/** 저주를 나눠 져야 하는 왕. 때리면 한 겹이 옮고, 세 겹째에는 홀려 지고 있던 것까지 되돌아간다 */
function hex(v: View, boss: Unit, d: Hex, { cmd }: Order, dealt: number): number {
  if (boss.mem.down) return 0;
  if (cmd.kind === 'rest') return shedWorth(v, v.me);
  if (dealt <= 0 || v.me.mem.tainted === v.b.round) return 0;
  const mine = borne(v.me);
  const breaks = mine + 1 >= STATUSES.hexed.stacks && (boss.mem.gauge ?? 0) > 1;
  return breaks ? -mine * eased(v, boss, d) - harmWorth(v, rateOf(v, v.me)) - bite(v, v.me.atk) : eased(v, boss, d);
}

/** 아직 정하지 않았고, 이번 턴에 나설 수 있는 다른 사람들 */
const undecided = (v: View): Unit[] => around(v.b, 'ally').filter((x) => x.uid !== v.me.uid && !v.given[x.uid] && canAct(unitOf(v.now, x.uid)) && !has(x, 'charm'));

/** 꾸어 준 것을 거두려는 왕. 거두기 전에 함께 몰아쳐야 장부를 떨어뜨린다. 이번 턴에 거두려 하면 왕보다 먼저 떨어뜨려야 한다 */
function loan(v: View, boss: Unit, d: Loan, { stance, cmd }: Order, dealt: number): number {
  const poor = debtors(v.b);
  if (boss.mem.down || poor.length === 0) return 0;
  const now = casts(boss, d.collect);
  const owed = poor.reduce((n, x) => n + hpWorth(v, x, x.hp - x.mem.debt! * d.interest, x.hp), 0);
  const prize = slumpWorth(v, boss, d.gathers) + owed + danger(v, boss) * d.fattens * Math.min(v.long, 5);
  return tips(rattled(boss, d), dealt / (boss.maxHp * d.drop)) * prize * (now ? sooner(v, stance, cmd, boss) : 1);
}

/** 울어서 한 사람을 꾀는 왕. 턴이 끝나기 전에 누가 붙잡아야 한다. 덜 아쉬운 사람이 아직 정하지 않았으면 그 사람에게 맡긴다. 굳히면 끌고 가지 못하지만, 붙잡아 두었어도 헛물지 않는다 */
function lure(v: View, boss: Unit, d: Lure, order: Order): number {
  if (!canAct(boss)) return 0;
  const [who, numb, gags] = [wooed(v.b), numbs(boss, order), slumpWorth(v, boss, d.gagged)];
  if (!who) return numb && wooed(v.now) ? -gags : 0;
  const saved = freed(v, who, d.turns, d.squeeze);
  if (numb || !holdsOn(v.me, order.cmd, who)) return numb ? saved : 0;
  const spare = order.cmd.kind === 'rest' && undecided(v).some((x) => x.uid !== who.uid && rateOf(v, x) < rateOf(v, v.me));
  return spare ? 0 : gags + saved;
}

/** 턴마다 하지 말라는 것이 있는 왕. 어기면 회초리를 맞고, 모두 지켜야 도장을 찍어 준다. 아직 정하지 않은 사람은 지킬 것으로 본다 */
function lesson(v: View, boss: Unit, d: Lesson, order: Order): number {
  const ban = bannedBy(boss, d);
  if (!ban || numbs(boss, order)) return 0;
  const { stance } = order;
  /** 합격기에 따라나선 사람이 하는 일은 채워 둔 쉬기가 아니라 그 합격기다 */
  const doing = (uid: string, own: Command): Command => Object.values(v.given).find((o) => o.cmd.kind === 'combo' && o.cmd.mate === uid)?.cmd ?? own;
  const cmd = doing(v.me.uid, order.cmd);
  const others = Object.entries(v.given).filter(([uid]) => uid !== v.me.uid);
  const poses = (but?: string): StanceId[] => others.filter(([uid]) => uid !== but).map(([, o]) => o.stance);
  /** 이 사람이 이 자세로 회초리를 맞아 잃는 값 */
  const cane = (x: Unit, pose: StanceId): number =>
    has(x, 'vajra') || (cmd.kind === 'skill' && SKILLS[cmd.skill].gives?.status === 'vajra') ? 0 : hpWorth(v, x, x.hp - plainDamage(v.b, boss, x, boss.atk * MOB_SKILLS[d.cane].power, { kind: 'skill' }) * braceOf(x, pose), x.hp);
  if (flouts(ban, stance, cmd, poses())) {
    // 남과 같은 자세를 잡으면 그 사람도 함께 맞고, 합격기로 어기면 데려간 사람도 함께 맞는다
    const mate = ban === 'craft' && cmd.kind === 'combo' && cmd.mate !== v.me.uid ? unitOf(v.b, cmd.mate) : undefined;
    return -cane(v.me, stance) * (ban === 'alike' ? 2 : 1) - (mate ? cane(mate, v.given[mate.uid]?.stance ?? 'normal') : 0);
  }
  return others.some(([uid, o]) => flouts(ban, o.stance, doing(uid, o.cmd), poses(uid))) ? 0 : slumpWorth(v, boss, d.rests) / d.marks;
}

/** 폭포를 오르는 왕. 한 턴에 크게 때려야 떨어진다. 꼭대기가 가까울수록 용이 되지 못하게 막는 몫이 크다 */
function climb(v: View, boss: Unit, d: Climb, { stance, cmd }: Order, dealt: number): number {
  const left = footing(boss, d);
  if (left === null) return 0;
  const [step, need] = [boss.mem.gauge!, boss.maxHp * d.hold];
  const reign = (danger(v, boss) * d.fattens * Math.min(d.reign, v.long) * step) / d.top;
  const flips = d.flips[step]!;
  // 낮은 데서 떨어지면 뒤집히지 않아, 하려던 일을 그대로 한다
  const halts = flips > 0 ? slumpWorth(v, boss, flips) + menace(v, boss) * sooner(v, stance, cmd, boss) : 0;
  return tips(1 - left / need, dealt / need) * (harmWorth(v, boss.maxHp * d.crash * step) + reign + halts);
}

/** 한 사람하고만 겨루는 왕. 겨룰 사람은 하나면 되고, 끼어들면 되갚음을 당한다. 더 세게 겨룰 사람이 아직 정하지 않았으면 그 사람에게 맡긴다 */
function bout(v: View, boss: Unit, d: Bout, order: Order, dealt: number): number {
  // 누가 뒤이어 굳히기로 했어도 내 차례에는 아직 사람을 가린다
  const now = atTurn(v, boss);
  if (boss.mem.down || !canAct(now) || !strikes(order, boss)) return 0;
  const fresh = { ...now, mem: { ...now.mem, rival: 0 } };
  const eligible = (x: Unit): boolean => !spurns(v.b, x, fresh);
  // 턴이 끝날 때 굳어 있으면 판으로 치지 않는다
  const step = canAct(boss) ? slumpWorth(v, boss, d.bows) / d.bouts : 0;
  const rival = seated(v.b, boss.mem.rival);
  if (rival || !eligible(v.me) || order.cmd.kind === 'combo') {
    const back = hpWorth(v, v.me, v.me.hp - flowOf(v.b, boss, d, v.me) * braceOf(v.me, order.stance), v.me.hp);
    // 나보다 늦게 겨루려던 사람의 차례까지 빼앗는다
    return -back - step * ((boss.mem.gauge ?? 0) + 1) - (rival && dealt > 0 ? harmWorth(v, rateOf(v, rival) * d.honors) : 0);
  }
  // 아직 정하지 않은 사람이 있으면 그 사람이 맞수로 때릴 만큼을 빼앗는 셈이다. 판은 누가 겨뤄도 쌓인다
  const best = Math.max(0, ...undecided(v).filter(eligible).map((x) => rateOf(v, x) * d.honors));
  return best > 0 ? -harmWorth(v, best) : boss.mem.cut ? 0 : step;
}

/** 물레를 탄 왕. 때린 사람의 수만큼 돌아 멈춘 칸의 일이 벌어진다. 아직 정하지 않은 사람은 가장 나은 칸에 멈추게 맞출 것으로 본다 */
function wheel(v: View, boss: Unit, d: Wheel, order: Order): number {
  if (boss.mem.down) return 0;
  const sure = strikers(v.b, boss, { ...v.given, [v.me.uid]: order }).length;
  const numb = numbs(boss, order);
  const worth = (hits: number): number => {
    const { skill } = d.slots[turned(boss, d, hits)]!;
    // 굳은 왕의 물레는 돌기만 한다. 빈칸이면 그래도 굴러떨어진다
    return !skill ? slumpWorth(v, boss, d.falls) : numb ? 0 : -castWorth(v, boss, skill);
  };
  return Math.max(...[...undecided(v), null].map((_, i) => worth(sure + i)));
}

/** 왕이 이번 턴에 터뜨리려는 큰 한 방을 함께 막아 내는 일이면 그 왕과 막아 낼 확률, 막지 못했을 때 그 한 방이 세지는 배율. 불길을 끌 수 있는 만큼 왕보다 먼저 끄거나, 맞은 것을 담은 배를 터뜨린다 */
export function foiled(v: View, order: Order, dealt: number): { boss: Unit; odds: number; swells: number } | null {
  const boss = v.acting.find((f) => f.mob === v.b.boss);
  const rule = boss && MOBS[boss.mob!].rule;
  if (rule?.kind === 'hoard' && dealt > 0 && strikes(order, boss!) && casts(boss!, rule.belch)) {
    const mine = dealt / (boss!.maxHp * rule.holds);
    const now = filled(boss!, rule);
    return { boss: boss!, odds: over(now + mine), swells: surgeOf(rule, now + mine) / surgeOf(rule, now) };
  }
  if (rule?.kind !== 'blaze' || !casts(boss!, rule.inferno)) return null;
  const cool = coolOf(v.b, order.cmd);
  return cool > 0 && enough(v, rule, (boss!.mem.doused ?? 0) + cool, rule.bursts) ? { boss: boss!, odds: 1, swells: 1 } : null;
}

/** 왕의 규칙이 이 명령에 매기는 값. dealt는 왕에게 주는 피해다 */
export function courtWorth(v: View, order: Order, dealt: number): number {
  const boss = v.foes.find((f) => f.mob === v.b.boss);
  const rule = boss && MOBS[boss.mob!].rule;
  switch (rule?.kind) {
    case 'robber':
      return robber(v, boss!, rule, order, dealt);
    case 'shove':
      return shove(v, boss!, rule, order, dealt);
    case 'song':
      return song(v, boss!, rule, order);
    case 'blaze':
      return blaze(v, boss!, rule, order);
    case 'tie':
      return tie(v, boss!, rule, order, dealt);
    case 'turncoat':
      return turncoat(v, boss!, rule, order, dealt);
    case 'hex':
      return hex(v, boss!, rule, order, dealt);
    case 'loan':
      return loan(v, boss!, rule, order, dealt);
    case 'lure':
      return lure(v, boss!, rule, order);
    case 'lesson':
      return lesson(v, boss!, rule, order);
    case 'climb':
      return climb(v, boss!, rule, order, dealt);
    case 'bout':
      return bout(v, boss!, rule, order, dealt);
    case 'wheel':
      return wheel(v, boss!, rule, order);
    default:
      return 0;
  }
}
