import type { Avalanche, Beat, Blaze, Boast, Bout, Climb, Deaf, Fetch, Guises, Hands, Hex, Kite, Lesson, Loan, Lure, Oracle, Patch, Program, Race, Redlight, Riddle, Robber, Shove, Song, Stars, Thirst, Tie, Tilt, Toll, Turncoat, Wheel, Yarn, Yut } from '../../data/kings';
import { ITEMS } from '../../data/items';
import { MOBS } from '../../data/mobs';
import { COMBOS, MOB_SKILLS, SKILLS, STANCE_IDS } from '../../data/skills';
import { STATUSES } from '../../data/status';
import { adjoins, answerers, around, asked, assailants, assails, bannedBy, beatOf, beater, beatsOf, beneath, benumbed, boardOf, blockedBy, bluffing, bossUnit, borne, braceOf, callOf, canAct, canPush, casts, catches, cloakOf, coolOf, cursed, deafened, debtors, drummers, elemOf, exploits, eyed, fateOf, filled, flouts, flowOf, footing, forecast, givenTo, handOf, has, heaves, holding, holdsOn, keeps, looksIn, marchOf, mayHail, mpSpend, paceOf, partAt, plainDamage, played, poised, powerOf, pullOf, pushed, quenches, rattled, riddleOf, rovesTo, ruleUnder, readAs, scented, seated, settled, shifted, shines, snowBy, snowLeft, solves, speakerOf, spentBy, spurns, starOf, stepOf, strideOf, struckBack, surgeOf, takes, taskOf, threaded, thrownBy, tiedTo, together, turnOf, turned, unitOf, windOf, wooed, seatOf, lineup, mostOf, warns } from '../battle';
import type { Battle, Command, Deed, MobSkillId, Order, SkillId, StanceId, Unit } from '../types';
import { partnerIn, type Orders } from './foresee';
import { atTurn, bite, castWorth, danger, dazeWorth, freed, harmWorth, hpWorth, incoming, lifeWorth, menace, pawable, rateOf, shaky, sooner, spurtOf, type View } from './view';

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

/** u가 이 명령으로 이번 턴에 이 적을 때리는지. 늦게 떨어지는 것은 아니다 */
export function strikes(b: Battle, u: Unit, order: Order, to: Unit): boolean {
  const { stance, cmd } = order;
  if (cmd.kind === 'attack') return stance !== 'counter' && cmd.target === to.uid;
  if (cmd.kind === 'combo') return COMBOS[cmd.combo].target === 'foes' || cmd.target === to.uid;
  if (cmd.kind !== 'skill') return false;
  const { blow, follows, later, target } = SKILLS[cmd.skill];
  return (blow !== undefined || follows === true) && !later && (target === 'foes' || cmd.target === to.uid || rovesTo(b, u, order, to));
}
/** 정해 둔 명령대로면 이번 턴에 이 적을 때릴 사람들. 합격기로 나선 둘은 함께 센다 */
export function strikers(b: Battle, to: Unit, given: Orders): Unit[] {
  const partner = partnerIn(given);
  return Object.entries(given).filter(([uid, o]) => uid !== partner && strikes(b, unitOf(b, uid), o, to)).flatMap(([uid, { cmd }]) => (cmd.kind === 'combo' ? [uid, cmd.mate] : [uid])).map((uid) => unitOf(b, uid));
}
/** 정해 둔 명령대로면 반격 자세로 기다릴 사람들. 이 적이 다가와 때리면 되받아쳐, 때린 사람이 하나 는다 */
export function waiters(b: Battle, to: Unit, given: Orders): Unit[] {
  const out = strikers(b, to, given);
  return Object.entries(given).filter(([, o]) => o.stance === 'counter').map(([uid]) => unitOf(b, uid)).filter((x) => canAct(x) && !out.includes(x));
}
/** 두 사람을 한 실로 묶는 왕. 묶인 둘이 한 턴에 함께 때려야 실이 끊긴다. 짝이 아직 정하지 않았으면 반반으로 본다 */
function tie(v: View, boss: Unit, d: Tie, order: Order, dealt: number): number {
  const mate = tiedTo(v.b, v.me);
  if (!mate || dealt <= 0 || !strikes(v.b, v.me, order, boss)) return 0;
  // 합격기에 따라나선 짝은 그 합격기로 때린다
  const led = [order, ...Object.values(v.given)].find((o) => o.cmd.kind === 'combo' && o.cmd.mate === mate.uid) ?? v.given[mate.uid];
  const odds = led ? Number(strikes(v.b, mate, led, boss)) : canAct(mate) ? 0.5 : 0;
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

/** 아직 정하지 않았고, 이번 턴에 나설 수 있는 다른 사람들. 이 명령에 짝으로 데려갈 사람은 빠진다 */
const undecided = (v: View, { cmd }: Order): Unit[] => around(v.b, 'ally').filter((x) => x.uid !== v.me.uid && !(cmd.kind === 'combo' && cmd.mate === x.uid) && !v.given[x.uid] && canAct(unitOf(v.now, x.uid)) && !has(x, 'charm'));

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
  const spare = order.cmd.kind === 'rest' && undecided(v, order).some((x) => x.uid !== who.uid && rateOf(v, x) < rateOf(v, v.me));
  return spare ? 0 : gags + saved;
}

/** 합격기에 따라나선 사람이 하는 일은 채워 둔 쉬기가 아니라 그 합격기다 */
const doing = (v: View, uid: string, own: Command): Command => Object.values(v.given).find((o) => o.cmd.kind === 'combo' && o.cmd.mate === uid)?.cmd ?? own;
/** 턴마다 하지 말라는 것이 있는 왕. 어기면 회초리를 맞고, 모두 지켜야 도장을 찍어 준다. 아직 정하지 않은 사람은 지킬 것으로 본다 */
function lesson(v: View, boss: Unit, d: Lesson, order: Order): number {
  const ban = bannedBy(boss, d);
  if (!ban || numbs(boss, order)) return 0;
  const { stance } = order;
  const cmd = doing(v, v.me.uid, order.cmd);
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
  return others.some(([uid, o]) => flouts(ban, o.stance, doing(v, uid, o.cmd), poses(uid))) ? 0 : slumpWorth(v, boss, d.rests) / d.marks;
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
  if (boss.mem.down || !canAct(now) || !strikes(v.b, v.me, order, boss)) return 0;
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
  const best = Math.max(0, ...undecided(v, order).filter(eligible).map((x) => rateOf(v, x) * d.honors));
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
  return Math.max(...[...undecided(v, order), null].map((_, i) => worth(sure + i)));
}

/** 이 명령까지 정해진 대로면 우리가 나설 차례. 아직 정하지 않은 사람은 없다 */
const marching = (v: View, order: Order): Deed[] => marchOf(v.now, { ...v.given, [v.me.uid]: order });
/** 이 명령까지 정해진 대로면 왕이 굳는지. 앞사람이 굳힌 뒤의 왕은 벌써 버티고 있으므로 턴이 시작될 때의 왕으로 본다 */
const numbed = (v: View, boss: Unit, order: Order): boolean => benumbed(marching(v, order), unitOf(v.now, boss.uid));

/** 연을 날리는 왕. 모두의 자세가 줄을 당기고 늦춘다. 아직 정하지 않은 사람은 가장 나은 칸에 오게 맞출 것으로 본다 */
function kite(v: View, boss: Unit, d: Kite, order: Order): number {
  const wind = windOf(v.b, boss, d);
  if (!wind || benumbed(marching(v, order), boss)) return 0;
  const { gauge = 0, held = 0 } = boss.mem;
  const all = around(v.b, 'ally');
  const free = undecided(v, order).filter((x) => poised(unitOf(v.now, x.uid))).length;
  const sure = gauge + wind.by + pullOf(all.flatMap((x) => (!poised(unitOf(v.now, x.uid)) ? [] : x.uid === v.me.uid ? [order.stance] : v.given[x.uid] ? [v.given[x.uid]!.stance] : [])));
  const step = slumpWorth(v, boss, d.falls) / d.holds;
  const worth = (at: number): number => {
    switch (fateOf(d, at)) {
      case 'sweet':
        return step * (held + 1) + (held + 1 < d.holds ? harmWorth(v, v.pace * (d.soft - 1)) : 0);
      case 'snap':
        return -castWorth(v, boss, d.snap);
      case 'reel':
        return -harmWorth(v, v.pace / all.length);
      default:
        // 다음 턴에 가운데로 갈 수 있게, 멀리 벗어나지 않을수록 낫다
        return -0.1 * step * Math.min(Math.abs(at - d.sweet[0]), Math.abs(at - d.sweet[1]));
    }
  };
  return Math.max(...Array.from({ length: 2 * free + 1 }, (_, i) => worth(sure + i - free)));
}

/** 수수께끼 하나를 맞히는 것. 도장이 찍히고, 다음 턴에 더 다치고, 한 번 더 물지 않는다 */
const answerWorth = (v: View, boss: Unit, d: Riddle): number => slumpWorth(v, boss, d.falls) / d.marks + harmWorth(v, v.pace * (d.soft - 1)) + bite(v, boss.atk);
/** 합격기에 데려가면 잃는 답. given은 짝이 하기로 한 일까지 든 명령이다. 그 일이 빠져 답이 사라지고, 아직 정하지 않은 사람도 답할 수 없으면 그만큼 손해다 */
export function forgone(v: View, given: Orders, order: Order): number {
  const boss = bossUnit(v.b);
  const d = boss && MOBS[boss.mob!].rule;
  const q = d?.kind === 'riddle' ? riddleOf(v.b, boss!, d) : null;
  if (!q) return 0;
  const solved = (o: Orders): boolean => solves(q.id, marchOf(v.now, o), Object.values(o).map(({ stance }) => stance));
  const free = undecided(v, order).map((x) => x.uid);
  return solved(given) && !solved(v.given) && !answerers(v.b, q.id).some((x) => free.includes(x.uid)) ? -answerWorth(v, boss!, d as Riddle) : 0;
}

/** 수수께끼를 내는 왕. 답이 되는 일을 하거나, 답을 그르치는 일을 하지 않는다. 이끄는 사람이 직접 고르는 싸움에서는 한 번 틀린 뒤에야 동료가 나서서 답한다 */
function riddle(v: View, boss: Unit, d: Riddle, order: Order): number {
  const q = riddleOf(v.b, boss, d);
  // 모두에게 묻는 문제에서 합격기에 따라나서는 사람은 따로 묻지 않으므로, 앞사람들에게 스스로 맞춘다
  const follows = q && together(q.id) && partnerIn(v.given) === v.me.uid;
  if (!q || (!v.auto && !q.again && !follows)) return 0;
  const worth = answerWorth(v, boss, d);
  const free = undecided(v, order);
  const went = marching(v, order);
  if (q.id === 'solo') return assailants(went).length === 1 || (assailants(went).length === 0 && free.length > 0) ? worth : 0;
  const poses = around(v.b, 'ally').flatMap((x) => (x.uid === v.me.uid ? [order.stance] : v.given[x.uid] ? [v.given[x.uid]!.stance] : q.id === 'alike' ? [order.stance] : []));
  if (!solves(q.id, went, poses)) return 0;
  // 다른 사람이 이미 답했으면 나까지 나설 것은 없다. 모두가 함께 답하는 것은 아니다
  const others = marchOf(v.now, v.given);
  return !together(q.id) && solves(q.id, others, Object.values(v.given).map((o) => o.stance)) ? 0 : worth;
}

/** 윷을 두는 왕. 치러 나선 사람의 수만큼 우리 말이 간다. 아직 정하지 않은 사람은 가장 나은 칸에 서게 맞출 것으로 본다 */
function yut(v: View, boss: Unit, d: Yut, order: Order): number {
  const cast = thrownBy(v.b, boss);
  if (cast === null) return 0;
  const went = marching(v, order);
  const theirs = benumbed(went, boss) ? 0 : cast;
  const sure = assailants(went).length;
  const worth = (hits: number): number => {
    const got = played(d, boardOf(boss, d), hits || d.names.length, theirs);
    const heal = got.laps.ours ? v.mates.reduce((n, x) => n + hpWorth(v, x, x.hp, Math.min(x.maxHp, x.hp + x.maxHp * d.home.heal)), 0) : 0;
    return heal - (got.laps.theirs ? danger(v, boss) * (d.laps - 1) : 0) + (got.caught === 'theirs' ? slumpWorth(v, boss, d.falls) : got.caught === 'ours' ? -castWorth(v, boss, d.trample) : 0);
  };
  return Math.max(...[...undecided(v, order), null].map((_, i) => worth(sure + i)));
}

/** 털실을 뜨는 왕. 짚은 두 사람이 그 차례로 잇달아 움직여야 털이 풀린다. 아직 정하지 않은 사람은 비켜서 줄 것으로 본다 */
function yarn(v: View, boss: Unit, d: Yarn, order: Order): number {
  const pair = threaded(v.b, boss);
  if (!pair) return 0;
  const free = undecided(v, order);
  const fits = (rest: readonly Unit[], given: Orders): boolean => {
    const [x, ...more] = rest;
    if (!x) return adjoins(marchOf(v.now, given).map(({ uid }) => uid), pair);
    return (poised(unitOf(v.now, x.uid)) ? BRISK : (['normal'] as const)).some((stance) => fits(more, { ...given, [x.uid]: { stance, cmd: { kind: 'attack', target: boss.uid } } }));
  };
  // 자세와 차례가 같은 명령은 결과도 같아 한 번만 셈한다
  const key = `thread ${turnOf(v.now, unitOf(v.now, v.me.uid), order.stance, order.cmd)} ${marching(v, order).map(({ uid }) => uid).join()}`;
  let odds = v.rates.get(key);
  if (odds === undefined) v.rates.set(key, (odds = Number(fits(free, { ...v.given, [v.me.uid]: order }))));
  return odds * (slumpWorth(v, boss, d.falls) / d.coats + harmWorth(v, v.pace * (1 / (1 - d.wool) - 1) * Math.min(3, v.long)));
}
/** 가위바위보를 하는 왕. 절반을 넘겨 이겨야 한 판을 딴다. 아직 정하지 않은 사람은 이기는 자세를 잡을 것으로 본다 */
function hands(v: View, boss: Unit, d: Hands, { stance }: Order): number {
  const at = handOf(v.b, boss);
  if (boss.mem.down || at < 0) return 0;
  const given = around(v.b, 'ally').filter((x) => poised(unitOf(v.now, x.uid))).map((x) => (x.uid === v.me.uid ? stance : (v.given[x.uid]?.stance ?? beater(d, at))));
  const out = takes(d, at, given);
  return out > 0 ? slumpWorth(v, boss, d.falls) / d.rounds : out < 0 ? -castWorth(v, boss, d.gloat) / d.rounds : 0;
}

/** 넘어지는 데에 얼마나 가까워졌는지에 매기는 값의 몫. 다음 턴에 어긋날 수 있어 조금 깎는다 */
const NEARER = 0.8;
/** 한 다리로 선 왕. 모두가 한쪽으로 밀어야 넘어진다. 아직 정하지 않은 사람은 저마다 한 칸씩 나은 쪽으로 밀 것으로 본다 */
function tilt(v: View, boss: Unit, d: Tilt, order: Order): number {
  if (boss.mem.down) return 0;
  const pushed = heaves(v.now, unitOf(v.now, boss.uid), d, { ...v.given, [v.me.uid]: order });
  const numb = has(boss, 'stun') || benumbed(marching(v, order), boss);
  const worth = (at: number): number => {
    const gain = slumpWorth(v, boss, at > 0 ? d.falls.front : d.falls.back);
    if (Math.abs(at) < d.edge) return (NEARER * gain * Math.abs(at)) / d.edge - danger(v, boss) * d.leans * at;
    // 앞으로 엎어지면 앞줄이 깔린다
    return gain - (at > 0 ? beneath(v.mates).reduce((n, x) => n + wounds(v, boss, x, d.crush, x.uid === v.me.uid ? order.stance : undefined), 0) : 0);
  };
  const free = undecided(v, order).map((x) => unitOf(v.now, x.uid));
  const ends = ([-1, 1] as const).map((way) => {
    const crew = free.filter((x) => canPush(v.now, x, way)).length;
    // 버티고 있으면 한 사람은 반대쪽에서 쳐서 풀어야 한다
    const loose = pushed.held === 0 ? crew : pushed.held !== way && crew > 0 ? crew - 1 : free.some((x) => canPush(v.now, x, -way)) ? crew - 1 : 0;
    return worth(settled(v.b, boss, d, shifted(d, boss.mem.gauge ?? 0, pushed.push + way * Math.max(0, loose)), numb));
  });
  return Math.max(...ends);
}

/** 공을 기다리지도 물고 오지도 않은 왕이 선 싸움 */
const sated = (b: Battle, boss: Unit): Battle => ({ ...b, units: b.units.map((x) => (x.uid === boss.uid ? { ...x, mem: { ...x.mem, waits: 0, petted: b.round } } : x)) });
/** 받아 물리지 않으면 이 사람이 이번 턴에 낼 가장 큰 한 방 */
function peakOf(v: View, boss: Unit, x: Unit): number {
  const key = `peak ${x.uid}`;
  const n = v.rates.get(key) ?? spurtOf({ b: sated(v.b, boss), rates: new Map() }, x, boss);
  v.rates.set(key, n);
  return n;
}
/** 물리지 않으면 이 기술이 왕에게 줄 피해 */
const forced = (v: View, boss: Unit, x: Unit, skill: SkillId, stance: StanceId): number => forecast(sated(v.turn, boss), x, { stance, cmd: { kind: 'skill', skill, target: boss.uid } }, true) ?? 0;
/** 공을 물어 오는 왕. 턴마다 가벼운 것을 하나 던져 주고, 물고 돌아온 턴에는 가장 세게 칠 사람이 먼저 친다 */
function fetch(v: View, boss: Unit, d: Fetch, order: Order): number {
  if (boss.mem.down) return 0;
  const { cmd } = order;
  if (boss.mem.back === v.b.round) {
    if (atTurn(v, boss).mem.petted === v.b.round || !strikes(v.b, v.me, order, boss)) return 0;
    // 먼저 치면 뒤에 더 세게 칠 사람의 몫을 빼앗는다
    const others = around(v.b, 'ally').filter((x) => x.uid !== v.me.uid && (v.given[x.uid] ? strikes(v.b, x, v.given[x.uid]!, boss) : undecided(v, order).includes(x)));
    return -harmWorth(v, Math.max(0, ...others.map((x) => peakOf(v, boss, x))) * (d.soft - 1));
  }
  const to = atTurn(v, boss);
  if (cmd.kind !== 'skill' || !catches(v.turn, v.me, cmd.skill, to)) return 0;
  // 물려 버린 기술은 기다렸다가 다시 써야 한다. 아끼면 이번 턴에 이만큼 때렸다
  const lost = SKILLS[cmd.skill].wait > 0 ? forced(v, boss, v.me, cmd.skill, 'normal') : 0;
  // 뒤에 던질 사람이 있으면 개는 어차피 문다. 내가 먼저 던져 얻는 것은 그 사람의 기술이 살아나는 것뿐이다
  const went = marching(v, order);
  const spared = went.slice(went.findIndex((x) => x.uid === v.me.uid) + 1).flatMap(({ uid, cmd: c }) => (c.kind === 'skill' && catches(v.turn, unitOf(v.turn, uid), c.skill, to) ? [forced(v, boss, unitOf(v.turn, uid), c.skill, v.given[uid]?.stance ?? 'normal')] : []));
  if (spared.length > 0) return harmWorth(v, spared[0]! - lost);
  const prize = Math.max(...v.mates.map((x) => peakOf(v, boss, x))) * (d.soft - 1);
  return slumpWorth(v, boss, d.falls) / d.tires + harmWorth(v, prize - lost) + castWorth(v, boss, d.bites) / d.bored;
}

/** 점을 보는 왕. 흉인 사람이 쉬면 왕이 하나 삼키고, 그 사람은 다음 턴에 크게 때린다. 그래도 치면 저도 다치고 다음 턴에 왕이 노린다 */
function oracle(v: View, boss: Unit, d: Oracle, { cmd: own }: Order): number {
  if (boss.mem.down) return 0;
  const cmd = doing(v, v.me.uid, own);
  const crew = cmd.kind === 'combo' ? [v.me, unitOf(v.b, cmd.mate === v.me.uid ? partnerOf(v) : cmd.mate)] : [v.me];
  const bad = crew.find((x) => cursed(v.b, boss, x));
  if (!bad) return 0;
  if (cmd.kind === 'rest') return slumpWorth(v, boss, d.falls) / d.bags + harmWorth(v, rateOf(v, bad) * (STATUSES.blessed.deals - 1) * Math.min(1, v.long)) + bite(v, boss.atk) / 2;
  if (!assails(cmd) || has(bad, 'vajra')) return 0;
  const n = bad.maxHp * STATUSES.jinxed.by;
  return -hpWorth(v, bad, bad.hp - n, bad.hp) - lifeWorth(v, 0.3) * shaky(bad.hp - incoming(v, bad.uid), n);
}
/** 나를 합격기에 데려가는 사람 */
const partnerOf = (v: View): string => Object.entries(v.given).find(([, o]) => o.cmd.kind === 'combo')?.[0] ?? v.me.uid;

/** 먼저 뛰는 왕. 뒤에 있던 사람이 절반은 제쳐야 따라잡는다. 다음 턴에 제칠 사람이 남도록 둘씩 번갈아 나선다. 아직 정하지 않은 사람은 가장 나은 쪽에 설 것으로 본다 */
function race(v: View, boss: Unit, d: Race, order: Order): number {
  if (boss.mem.down) return 0;
  const crew = around(v.b, 'ally').filter((x) => canAct(unitOf(v.now, x.uid)) && !has(x, 'charm'));
  const orders: Orders = { ...v.given, [v.me.uid]: order };
  const pace = turnOf(v.now, unitOf(v.now, boss.uid), boss.stance);
  const leads = (x: Unit): boolean => paceOf(v.now, orders, x.uid) > pace;
  const free = undecided(v, order).filter((x) => poised(unitOf(v.now, x.uid)));
  const set = crew.filter((x) => !free.includes(x) && taskOf(orders, x.uid));
  const past = set.filter((x) => x.mem.fore !== 1 && leads(x)).length;
  const trailing = set.filter((x) => !leads(x)).length;
  const back = crew.length === 1 && crew[0]!.mem.fore === 1 && trailing === 1;
  // 앞에 있던 사람은 뒤처져 줄 것으로, 뒤에 있던 사람은 제치거나 남을 것으로 본다
  const ready = free.filter((x) => x.mem.fore !== 1).length;
  const step = slumpWorth(v, boss, d.falls) / d.starts;
  const laps = casts(boss, d.laps);
  const worth = (more: number): number => {
    const [n, behind] = [past + more, trailing + free.length - more];
    const next = behind === 0 ? 1 : behind >= Math.ceil(crew.length * d.crew) ? -1 : 0;
    const now = laps ? (n > 0 ? castWorth(v, boss, d.laps) : 0) : -strideOf(d, n, crew.length, back) * step - (n === 0 && boss.mem.gauge! + 1 >= d.far ? castWorth(v, boss, d.laps) / 2 : 0);
    return now - next * step * NEARER;
  };
  return Math.max(...Array.from({ length: ready + 1 }, (_, i) => worth(i)));
}

/** 말을 건 사람이 다음 턴에 받힐 몫. 말을 걸지 않아도 누군가는 맞으므로 얼마쯤만 친다 */
const SCAPE = 0.15;
/** 귀를 닫은 왕. 되묻는 자세로 새로 바꾼 첫 사람이 말을 건 것이고, 들이받히고도 같은 자세로 서 있어야 알아듣는다 */
function deaf(v: View, boss: Unit, d: Deaf, order: Order): number {
  const pose = asked(v.b, boss);
  if (boss.mem.down) return 0;
  const step = slumpWorth(v, boss, d.falls) / d.words;
  const speaker = speakerOf(v.b, boss);
  const orders: Orders = { ...v.given, [v.me.uid]: order };
  // 소보다 먼저 굳혀야 듣던 말이 다음 턴으로 넘어간다. 들이받은 뒤에 굳히는 것은 상관없다
  if (deafened(v.now, unitOf(v.now, boss.uid), orders)) return 0;
  const again = speaker !== undefined && orders[speaker.uid]?.stance === STANCE_IDS[boss.mem.heardPose!];
  const kept = again && speaker.uid === v.me.uid ? step : 0;
  // 마지막 한 마디를 알아들으면 바로 주저앉아 새 말은 듣지 않는다
  if (!pose || (again && boss.mem.gauge! + 1 >= d.words)) return kept;
  const says = (x: Unit, stance: StanceId): boolean => stance === pose && x.uid !== speaker?.uid && mayHail(v.b, boss, x, pose);
  const mine = says(v.me, order.stance);
  const others = v.mates.filter((x) => x.uid !== v.me.uid && v.given[x.uid] && says(x, v.given[x.uid]!.stance));
  if (!mine && others.length === 0) return kept - (undecided(v, order).some((x) => says(x, pose)) ? 0 : castWorth(v, boss, d.sweeps));
  // 여럿이 말을 걸면 맨 먼저 움직이는 한 사람만 듣는다. 다음 턴에 받혀도 버틸 사람이 거는 것이 낫다
  const line = lineup(v.now, orders);
  const heard = [...others, ...(mine ? [v.me] : [])].reduce((a, x) => (line.indexOf(x.uid) < line.indexOf(a.uid) ? x : a));
  return kept + NEARER * step - SCAPE * wounds(v, boss, heard, d.answers, pose);
}

/** 떡을 찾는 왕. 짚이지 않은 사람들이 부른 만큼 치지 않아야 받아먹는다. 많이 먹인 뒤 모자라게 주면 그만큼 오래 주저앉는다 */
function toll(v: View, boss: Unit, d: Toll, order: Order): number {
  const calls = callOf(v.b, boss);
  if (calls === 0 || numbed(v, boss, order)) return 0;
  const paw = v.mates.find((x) => seatOf(v.b, x) === boss.mem.pawed);
  const prone = pawable(v.b, boss, d.pounce);
  const fed = boss.mem.gauge!;
  const sure = givenTo(v.b, boss, marching(v, order)).length;
  const more = undecided(v, order).filter((x) => x !== paw || boss.mem.own === 1).length;
  // 덮칠 사람이 아직 자세를 정하지 않았으면 막을 것으로 본다. 내가 맞을 몫은 이미 타격(threats)에 있지만, 혼자면 떡을 줄지가 나에게 달려 여기서 가른다
  const bitten = (x: Unit): number => (x.uid !== v.me.uid ? wounds(v, boss, x, d.pounce) : boss.mem.own === 1 ? wounds(v, boss, x, d.pounce, order.stance) : 0);
  const hurt = prone.reduce((n, x) => n + bitten(x), 0) / Math.max(1, prone.length);
  const refuse = slumpWorth(v, boss, fed) - hurt;
  const feed = fed < d.most ? NEARER * slumpWorth(v, boss, fed + 1) : slumpWorth(v, boss, fed) * NEARER;
  if (sure >= calls) return feed;
  if (sure + more < calls) return refuse;
  // 다 모일지는 뒤에 고를 사람에게 달렸다. 하나를 보탤 때마다 그만큼 가까워진다
  return refuse + (Math.max(0, feed - refuse) * sure) / calls;
}

/** 떡을 찧는 왕. 나서는 차례에 돌아온 박자대로 치거나 치지 않아야 한다. 아직 정하지 않은 사람은 맞출 것으로 본다 */
function beat(v: View, boss: Unit, d: Beat, order: Order): number {
  const beats = beatsOf(v.b, boss);
  if (beats.length === 0) return 0;
  const orders: Orders = { ...v.given, [v.me.uid]: order };
  const line = drummers(v.now, orders);
  const off = line.filter((uid, i) => {
    const o = taskOf(orders, uid);
    return o && beats[i] !== undefined && !keeps({ ...unitOf(v.now, uid), stance: o.stance }, o.cmd, beats[i]!);
  });
  const hurt = off.reduce((n, uid) => n + wounds(v, boss, unitOf(v.b, uid), d.misses, orders[uid]?.stance), 0);
  /** 내 일이 맡는 마지막 박자. 합격기는 짝의 것까지 맡는다 */
  const mine = line.indexOf(order.cmd.kind === 'combo' ? order.cmd.mate : v.me.uid);
  const heir = beats[mine] === false && beats[mine + 1] && !off.includes(line[mine]!) ? line[mine + 1] : undefined;
  const lift = heir ? harmWorth(v, rateOf(v, unitOf(v.b, heir)) * (d.lifts - 1)) : 0;
  return (off.length === 0 ? slumpWorth(v, boss, d.falls) / d.rounds : 0) + lift - (numbed(v, boss, order) ? 0 : hurt);
}

/** 되받아치려고 기다리지 않는 자세들 */
const BRISK = STANCE_IDS.filter((s) => s !== 'counter');

/** 왕의 규칙이 이 기술로 이 사람을 때릴 때의 피해. 자세는 빼고 셈한다 */
const blowOf = (v: View, boss: Unit, x: Unit, skill: MobSkillId): number => (has(x, 'vajra') ? 0 : plainDamage(v.b, boss, { ...x, stance: 'normal' }, boss.atk * powerOf(boss, skill), { kind: 'skill', elem: MOB_SKILLS[skill].elem }));
/** 그것을 정해 둔 자세로 받은 사람이 잃는 값과 쓰러질 위험. 아직 정하지 않은 사람은 막을 것으로 본다 */
function wounds(v: View, boss: Unit, x: Unit, skill: MobSkillId, stance: StanceId = poised(unitOf(v.now, x.uid)) ? (v.given[x.uid]?.stance ?? 'guard') : 'normal'): number {
  const n = Math.min(blowOf(v, boss, x, skill) * braceOf(x, readAs(v.b, stance)), warns(boss) ? mostOf(v.b, x, stance) : Infinity);
  return hpWorth(v, x, x.hp - n, x.hp) + lifeWorth(v, 0.3) * shaky(x.hp, n);
}
/** 금강불괴처럼, 이번 턴에 아무것도 닿지 않게 하는 일인지 */
const shields = ({ cmd }: Order): boolean => cmd.kind === 'skill' && SKILLS[cmd.skill].gives?.status === 'vajra';

/** 차례표대로 움직이는 왕. 한 턴에 크게 때리면 다음 칸이 빠진다 */
function program(v: View, boss: Unit, d: Program, dealt: number): number {
  const next = boss.mem.down || boss.mem.popped === v.b.round ? undefined : partAt(boss, d, stepOf(boss, d) + 1);
  const need = boss.maxHp * d.pops;
  return next ? tips((boss.mem.struck ?? 0) / need, dealt / need) * castWorth(v, boss, next.skill) : 0;
}

/** 이 명령으로 움직이는 사람 수. 쉬거나 되받아치려고 기다리는 것은 움직이는 것이 아니다 */
export const movers = ({ stance, cmd }: Order): number => (cmd.kind === 'combo' ? 2 : cmd.kind === 'rest' || (cmd.kind === 'attack' && stance === 'counter') ? 0 : 1);
/** 술래가 된 왕. 정한 수를 넘겨 움직이면 들켜서 물리고, 들키지 않고 때린 턴이 이어져야 넘어진다. 더 세게 때릴 사람이 아직 정하지 않았으면 그 사람에게 맡긴다 */
function redlight(v: View, boss: Unit, d: Redlight, order: Order, dealt: number): number {
  // 누가 뒤이어 굳히기로 했어도 그 전에 움직이면 들킨다
  const now = atTurn(v, boss);
  if (looksIn(now) === null || numbs(now, order)) return 0;
  const { quota = 0, gauge = 0, saw } = boss.mem;
  const step = slumpWorth(v, boss, d.falls) / d.streak;
  const others = Object.entries(v.given).filter(([uid]) => uid !== v.me.uid);
  const rest = others.reduce((n, [, o]) => n + movers(o), 0);
  const mine = movers(order);
  if (mine === 0) return 0;
  /** 정한 수를 넘겨 움직이다 물릴 사람들이 잃는 값. 먼저 움직이는 사람부터 센다 */
  const bitten = (list: [string, Order][]): number => {
    const line = list.filter(([, o]) => movers(o) > 0).map(([uid, o]) => ({ x: unitOf(v.now, uid), o, turn: turnOf(v.now, unitOf(v.now, uid), o.stance, o.cmd) })).sort((a, c) => c.turn - a.turn);
    // 왕을 굳히는 사람부터는 들키지 않는다
    const numb = line.findIndex(({ o }) => numbs(unitOf(v.now, boss.uid), o));
    return (numb < 0 ? line : line.slice(0, numb))
      .flatMap(({ x, o }) => (o.cmd.kind === 'combo' ? [x, unitOf(v.now, o.cmd.mate)] : [x]).map((y) => ({ y, o }))).slice(quota)
      .reduce((n, { y, o }) => n + wounds(v, boss, unitOf(v.b, y.uid), d.bite, o.stance), 0);
  };
  if (rest + mine > quota) return bitten(others) - bitten([...others, [v.me.uid, order]]) - (rest <= quota && saw !== v.b.round ? step * (gauge + 1) : 0);
  const better = undecided(v, order).map((x) => rateOf(v, x)).filter((n) => n > rateOf(v, v.me)).sort((a, c) => c - a);
  const spared = better[quota - rest - mine];
  return (spared === undefined ? 0 : -harmWorth(v, spared)) + (dealt > 0 && rest <= quota && strikers(v.b, boss, v.given).length === 0 ? step : 0);
}

/** 이 명령으로 쌓일 눈과 그럴 확률. 반격 자세로 기다리면 왕을 되받아칠 때만 쌓인다 */
function snowfall(v: View, boss: Unit, d: Avalanche, order: Order): { n: number; odds: number } {
  if (strikes(v.b, v.me, order, boss)) return { n: snowBy(d, order.cmd) * (order.cmd.kind === 'combo' ? 2 : 1), odds: 1 };
  const met = order.stance === 'counter' ? v.threats.filter((t) => t.near && t.to === v.me.uid && struckBack(v.b, v.me, unitOf(v.b, t.from)).some((x) => x.uid === boss.uid)) : [];
  return { n: snowBy(d, null), odds: Math.min(1, met.reduce((n, t) => n + t.odds, 0)) };
}
/** 때릴수록 산에 눈이 쌓이는 왕. 넘치면 턴이 끝날 때 모두가 덮이고 왕은 파묻힌다 */
function avalanche(v: View, boss: Unit, d: Avalanche, order: Order): number {
  const left = snowLeft(boss, d);
  const { n: mine, odds } = snowfall(v, boss, d, order);
  if (boss.mem.down || left <= 0 || odds === 0) return 0;
  const prize = harmWorth(v, boss.maxHp * d.crash) + slumpWorth(v, boss, d.buried);
  const pain = v.mates.reduce((n, x) => n + (x.uid === v.me.uid ? 0 : wounds(v, boss, x, d.slide)), 0);
  // 한 겹마다 무너질 날이 그만큼 가까워진다. 무너뜨리는 사람은 앞서 쌓은 몫을 빼고 셈한다
  const each = Math.max(0, prize - pain) / d.top;
  return odds * (mine < left ? mine * each : prize - pain - (d.top - left) * each);
}

/** 이 명령으로 실제로 쓸 마력. 모자라서 체력으로 메우는 몫은 냄새가 나지 않는다 */
const paysOf = (v: View, { cmd }: Order): number => (cmd.kind === 'skill' ? Math.min(v.me.mp, mpSpend(v.me, cmd.skill)) : 0);
/** 마력의 냄새를 맡는 왕. 가장 많이 쓴 사람을 덮치고, 아무도 쓰지 않은 턴이 이어지면 떠오른다 */
function thirst(v: View, boss: Unit, d: Thirst, order: Order): number {
  return boss.mem.down || paysOf(v, order) > 0 || scented(v.b) ? 0 : (slumpWorth(v, boss, d.beached) / d.dry) * ((boss.mem.gauge ?? 0) + 1);
}

/** 별을 세는 왕. 아직 쓰지 않은 수로 때리면 별이 켜지고, 새 별이 없는 턴에는 켜진 것이 가려진다 */
function stars(v: View, boss: Unit, d: Stars, { stance, cmd }: Order, dealt: number): number {
  const no = starOf(cmd, stance);
  if (boss.mem.down || dealt <= 0 || no === 0 || shines(boss, no)) return 0;
  const { gauge = 0, fresh } = boss.mem;
  const step = (harmWorth(v, boss.maxHp * d.crash) + slumpWorth(v, boss, d.dazed)) / d.top - danger(v, boss) * d.fattens * Math.min(3, v.long);
  return step * (1 + (fresh === v.b.round ? 0 : Math.min(gauge, d.veils)));
}

/** 세상을 고치는 왕. 바뀐 것을 써먹어 때리면 얼룩이 지고, 다 지면 종이를 갈러 들어가 멎는다 */
function patch(v: View, boss: Unit, d: Patch, { stance, cmd }: Order, dealt: number): number {
  const { law } = v.b;
  if (boss.mem.down || !law || dealt <= 0) return 0;
  const crew = cmd.kind === 'combo' ? [{ ...v.me, stance }, unitOf(v.b, cmd.mate)] : [{ ...v.me, stance }];
  return (slumpWorth(v, boss, d.maint) / d.bugs) * crew.filter((x) => exploits(law, x, x.stance, cmd)).length;
}

/** 겁을 내는 명령인지. 수비 자세를 잡거나 쉬는 것이다. 겁먹어 자세를 잡지 못하는 사람도 쉬면 겁낸 것이다 */
const cowers = (v: View, uid: string, { stance, cmd }: Order): boolean => (stance === 'guard' && poised(unitOf(v.now, uid))) || doing(v, uid, cmd).kind === 'rest';
/** 정해 둔 명령대로면 나 말고 겁을 낼 사람이 있는지 */
const cowering = (v: View): boolean => Object.entries(v.given).some(([uid, o]) => uid !== v.me.uid && cowers(v, uid, o));
/** 허풍을 떠는 왕. 무서운 척만 하는 턴에 겁을 내면 그만큼 빳빳해지고, 아무도 겁내지 않으면 풀이 죽는다. 불에 데면 오그라든다 */
function boast(v: View, boss: Unit, d: Boast, order: Order): number {
  if (boss.mem.down) return 0;
  const step = slumpWorth(v, boss, d.flat) / d.rests + danger(v, boss) * d.firmer * Math.min(v.long, 3);
  const burnt = elemOf(order.cmd) === 'fire' && strikes(v.b, v.me, order, boss) && boss.mem.charred !== v.b.round ? d.chars : 0;
  const lost = bluffing(v.b, boss) && cowers(v, v.me.uid, order) ? 1 + (cowering(v) ? 0 : d.droops) : 0;
  return step * (burnt - lost);
}

/** 이 일이 이 사람의 저주를 씻는지 */
const washes = (cmd: Command, who: Unit): boolean =>
  (cmd.kind === 'skill' && SKILLS[cmd.skill].washes === true && (SKILLS[cmd.skill].target === 'allies' || cmd.target === who.uid)) || (cmd.kind === 'item' && ITEMS[cmd.item].washes === true && cmd.target === who.uid) || (cmd.kind === 'combo' && COMBOS[cmd.combo].washes === true);
/** 이 명령까지 나가면 왕이 두른 그림자가 벗겨질 확률. 그 그림자의 주인을 이기던 법으로 벗긴다 */
function sheds(v: View, boss: Unit, d: Guises, order: Order, dealt: number): number {
  const i = cloakOf(boss);
  if (boss.mem.down || i < 0) return 0;
  const { cmd } = order;
  const rule = ruleUnder(d, i);
  if (rule.kind === 'blaze') {
    // 아직 정하지 않은 사람은 함께 끌 것으로 본다
    const cool = quenches(rule, boss, cmd);
    return cool > 0 && ((boss.mem.doused ?? 0) + cool >= d.douse || undecided(v, order).length > 0) ? 1 : 0;
  }
  if (rule.kind === 'hex') {
    const who = seated(v.b, boss.mem.victim);
    return who && ((cmd.kind === 'rest' && who.uid === v.me.uid) || washes(cmd, who)) ? 1 : 0;
  }
  if (rule.kind !== 'program') return cowers(v, v.me.uid, order) || cowering(v) ? 0 : 1;
  // 늦게 떨어지는 것이나 되받아치는 것은 왕이 움직인 뒤에 들어간다
  if (!strikes(v.b, v.me, order, boss)) return 0;
  if (elemOf(cmd) === 'bolt') return 1;
  const goal = boss.maxHp * d.jams;
  const [now, mine] = [(boss.mem.struck ?? 0) / goal, dealt / goal];
  // 아직 정하지 않은 사람은 저마다 낼 만큼 함께 칠 것으로 보고, 내가 제 몫을 다했는지 따진다
  const crew = undecided(v, order).map((x) => spurtOf(v, x, boss) / goal);
  if (crew.length === 0) return tips(now, mine);
  const fair = (1 - now) / (crew.length + 1);
  return tips(now, mine + crew.reduce((n, x) => n + x, 0)) * (mine < fair ? mine / fair : 1);
}

/** 이 명령 때문에 왕의 규칙에 곧바로 더 맞게 될 피해. 자세는 빼고 셈한다. 내 한 대로 눈이 무너지거나, 마력을 가장 많이 써서 덮쳐지는 것이다 */
export function stung(v: View, order: Order): number {
  const boss = v.foes.find((f) => f.mob === v.b.boss);
  const rule = boss && MOBS[boss.mob!].rule;
  if (!boss || boss.mem.down || shields(order)) return 0;
  if (rule?.kind === 'avalanche') {
    const [left, { n, odds }] = [snowLeft(boss, rule), snowfall(v, boss, rule, order)];
    return left > 0 && n >= left ? blowOf(v, boss, v.me, rule.slide) * odds : 0;
  }
  const mine = rule?.kind === 'thirst' && !numbs(boss, order) ? paysOf(v, order) : 0;
  if (rule?.kind !== 'thirst' || mine === 0) return 0;
  const prey = scented(v.b);
  return !prey || mine >= spentBy(v.b, prey) ? blowOf(v, boss, v.me, rule.gulp) : 0;
}

/** 왕이 이번 턴에 터뜨리려는 큰 한 방을 함께 막아 내는 일이면 그 왕과 막아 낼 확률, 막지 못했을 때 그 한 방이 세지는 배율. 불길을 끌 수 있는 만큼 왕보다 먼저 끄거나, 맞은 것을 담은 배를 터뜨리거나, 두른 그림자를 벗기거나, 다음 모습으로 둔갑하게 한다 */
export function foiled(v: View, order: Order, dealt: number): { boss: Unit; odds: number; swells: number } | null {
  const boss = v.acting.find((f) => f.mob === v.b.boss);
  const rule = boss && MOBS[boss.mob!].rule;
  if (rule?.kind === 'hoard' && dealt > 0 && strikes(v.b, v.me, order, boss!) && casts(boss!, rule.belch)) {
    const mine = dealt / (boss!.maxHp * rule.holds);
    const now = filled(boss!, rule);
    return { boss: boss!, odds: over(now + mine), swells: surgeOf(rule, now + mine) / surgeOf(rule, now) };
  }
  if (!boss) return null;
  const cool = rule?.kind === 'blaze' && casts(boss, rule.inferno) ? coolOf(v.b, order.cmd) : 0;
  if (rule?.kind === 'blaze' && cool > 0 && enough(v, rule, (boss.mem.doused ?? 0) + cool, rule.bursts)) return { boss, odds: 1, swells: 1 };
  // 받아 물면 하려던 일을 잊는다
  if (rule?.kind === 'fetch' && order.cmd.kind === 'skill' && catches(v.turn, v.me, order.cmd.skill, atTurn(v, boss))) return { boss, odds: 1, swells: 1 };
  const { brink = 0 } = boss.mem;
  const odds = Math.max(brink > 0 && dealt > 0 && strikes(v.b, v.me, order, boss) ? over(dealt / Math.max(1, boss.hp - brink)) : 0, rule?.kind === 'guises' ? sheds(v, boss, rule, order, dealt) : 0);
  return odds > 0 ? { boss, odds, swells: 1 } : null;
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
    case 'kite':
      return kite(v, boss!, rule, order);
    case 'riddle':
      return riddle(v, boss!, rule, order);
    case 'yut':
      return yut(v, boss!, rule, order);
    case 'yarn':
      return yarn(v, boss!, rule, order);
    case 'hands':
      return hands(v, boss!, rule, order);
    case 'tilt':
      return tilt(v, boss!, rule, order);
    case 'fetch':
      return fetch(v, boss!, rule, order);
    case 'oracle':
      return oracle(v, boss!, rule, order);
    case 'race':
      return race(v, boss!, rule, order);
    case 'deaf':
      return deaf(v, boss!, rule, order);
    case 'toll':
      return toll(v, boss!, rule, order);
    case 'beat':
      return beat(v, boss!, rule, order);
    case 'program':
      return program(v, boss!, rule, dealt);
    case 'redlight':
      return redlight(v, boss!, rule, order, dealt);
    case 'avalanche':
      return avalanche(v, boss!, rule, order);
    case 'thirst':
      return thirst(v, boss!, rule, order);
    case 'stars':
      return stars(v, boss!, rule, order, dealt);
    case 'patch':
      return patch(v, boss!, rule, order, dealt);
    case 'boast':
      return boast(v, boss!, rule, order);
    case 'guises':
      return (sheds(v, boss!, rule, order, dealt) * slumpWorth(v, boss!, rule.sits)) / rule.masks.length;
    default:
      return 0;
  }
}
