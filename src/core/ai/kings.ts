import type { Blaze, Hex, Robber, Shove, Song, Tie, Turncoat } from '../../data/kings';
import { MOBS } from '../../data/mobs';
import { COMBOS, SKILLS } from '../../data/skills';
import { STATUSES } from '../../data/status';
import { around, beatOf, blockedBy, borne, canAct, casts, coolOf, eyed, filled, holding, poised, pushed, surgeOf, tiedTo, unitOf } from '../battle';
import type { Order, SkillId, Unit } from '../types';
import { bite, castWorth, danger, dazeWorth, harmWorth, menace, rateOf, sooner, type View } from './view';

// 저마다 다른 것을 겨루는 왕들. 때려서 깎는 값어치 말고, 왕의 규칙이 이 일에 매기는 값을 셈한다

/** 왕이 이만큼의 턴 동안 무너져 있는 값어치. 더 아프게 맞고, 그동안 때리지도 못한다 */
const slumpWorth = (v: View, boss: Unit, turns: number): number => dazeWorth(v, turns) + danger(v, boss) * Math.min(turns, v.long);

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
    default:
      return 0;
  }
}
