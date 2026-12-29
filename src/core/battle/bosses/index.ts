import type { Battle, BattleEvent, BossId, Command, KingId, LordId, MobId, Unit } from '../../types';
import type { RuleDef } from '../../../data/kings';
import { KING_IDS, MOBS, isBoss } from '../../../data/mobs';
import { josa } from '../../korean';
import { avalanche } from './avalanche';
import { beat } from './beat';
import { blaze, quenches } from './blaze';
import { boast } from './boast';
import { bout } from './bout';
import { brood } from './brood';
import { bulgasari } from './bulgasari';
import { climb } from './climb';
import { crowd } from './crowd';
import { dark } from './dark';
import { deaf } from './deaf';
import { dokkaebi } from './dokkaebi';
import { duel } from './duel';
import { feast } from './feast';
import { fetch } from './fetch';
import { brinkOf, guises } from './guises';
import { gumiho } from './gumiho';
import { hands } from './hands';
import { hex } from './hex';
import { hoard } from './hoard';
import { imugi } from './imugi';
import { kite } from './kite';
import { lag } from './lag';
import { lesson } from './lesson';
import { loan } from './loan';
import { lure } from './lure';
import { molt } from './molt';
import { moon } from './moon';
import { oracle } from './oracle';
import { pack } from './pack';
import { patch } from './patch';
import { plates } from './plates';
import { program } from './program';
import { queue } from './queue';
import { race } from './race';
import { ratlord } from './ratlord';
import { reaper } from './reaper';
import { redlight } from './redlight';
import { regrow } from './regrow';
import { riddle } from './riddle';
import { robber } from './robber';
import { volley } from '../foes';
import { bossUnit, clearStatus, hitters, living, renew } from '../state';
import type { BossRule } from './rule';
import { segments } from './segments';
import { shove } from './shove';
import { shuffle } from './shuffle';
import { sky } from './sky';
import { song } from './song';
import { stars } from './stars';
import { suitors } from './suitors';
import { swallow } from './swallow';
import { thirst } from './thirst';
import { tie } from './tie';
import { tilt } from './tilt';
import { toll } from './toll';
import { trio } from './trio';
import { turncoat } from './turncoat';
import { tusk } from './tusk';
import { web } from './web';
import { wheel } from './wheel';
import { yarn } from './yarn';
import { yut } from './yut';

const LORDS: Record<LordId, BossRule> = { tusk, ratlord, gumiho, dokkaebi, reaper, imugi, bulgasari };
/** 왕의 규칙은 자료에 적힌 수치로 짜 맞춘다. 같은 규칙을 여러 왕이 나눠 쓴다 */
const MAKE: { [K in RuleDef['kind']]: (d: Extract<RuleDef, { kind: K }>) => BossRule } = { brood, swallow, plates, sky, suitors, molt, segments, regrow, dark, crowd, pack, web, trio, shuffle, moon, robber, duel, shove, song, blaze, feast, hoard, tie, turncoat, queue, hex, loan, lure, lesson, climb, bout, wheel, lag, program, redlight, avalanche, thirst, stars, patch, boast, guises, kite, riddle, yut, yarn, hands, tilt, fetch, oracle, race, deaf, toll, beat };
function kingly(id: KingId): BossRule {
  const { rule } = MOBS[id];
  if (!rule) throw new Error(`규칙이 없는 왕입니다: ${id}`);
  return (MAKE[rule.kind] as (d: RuleDef) => BossRule)(rule);
}
const RULES: Record<BossId, BossRule> = { ...LORDS, ...(Object.fromEntries(KING_IDS.map((id) => [id, kingly(id)])) as Record<KingId, BossRule>) };

export const ruleOf = (u: Unit): BossRule | null => (isBoss(u.mob) ? RULES[u.mob] : null);

/** 누군가 움직인 뒤에 왕이 보이는 반응 */
export function react(b: Battle, ev: BattleEvent[], actor: Unit, cmd: Command | null): void {
  const boss = bossUnit(b);
  if (!boss) return;
  ruleOf(boss)?.after?.(b, ev, boss, actor, cmd);
  transform(b, ev, boss);
}

/** 삼킨 모습들로 차례차례 둔갑하는 왕이 다음 모습이 될 때가 되었으면 둔갑한다. 처음에는 건드리는 순간이나 첫 턴이 끝날 때(closing), 그 뒤로는 한 모습의 몫만큼 깎였을 때다. 걸려 있던 것을 모두 벗고, 하려던 일도 그만둔다 */
export function transform(b: Battle, ev: BattleEvent[], u: Unit, closing = false): boolean {
  const d = b.self && MOBS[b.self].rule;
  if (!d || d.kind !== 'guises' || u.hp <= 0) return false;
  const { stage = 0, brink = 0 } = u.mem;
  if (stage === 0 ? !closing && hitters(b, u).length === 0 : u.hp > brink) return false;
  const mask = d.masks[stage];
  const was = u.name;
  b.boss = mask?.id ?? b.self;
  renew(b, u, b.boss!, true);
  ruleOf(u)?.begin?.(b, u);
  const next = stage + 1;
  Object.assign(u.mem, { stage: next, turned: b.round, brink: brinkOf(u, d, next), ...(mask?.gauge !== undefined && { gauge: mask.gauge }) });
  // 둔갑하며 체력을 반올림한 탓에 첫 모습을 건너뛰지 않게 한다
  if (stage === 0) u.hp = Math.max(u.hp, u.mem.brink! + 1);
  u.plan = { kind: 'idle' };
  // 앞의 모습을 때린 것은 새 모습을 때린 것이 아니다
  b.landed = b.landed.filter((x) => x.to !== u.uid);
  ev.push({ t: 'become', uid: u.uid, unit: structuredClone(u) }, { t: 'log', text: mask ? `${josa(was, '이', '가')} ${josa(u.name, '으로', '로')} 둔갑했다!` : `${josa(u.name, '이', '가')} 제 모습을 드러냈다!`, tone: 'bad' });
  for (const x of living(b, 'ally')) clearStatus(b, ev, x, 'hexed');
  return true;
}

/** 이 적이 제 차례에 뒤이어 더 때리는 힘을 차례대로 */
export const encore = (u: Unit): number[] => ruleOf(u)?.again?.(u) ?? (u.plan?.kind === 'attack' ? volley(u).slice(1) : []);
/** 이 적이 이번 턴에 부르려는 것 */
export const bringsOf = (u: Unit): MobId[] => ruleOf(u)?.brings?.(u) ?? [];
/** 이 적이 이번 턴에 제 몸에 걸린 나쁜 것을 씻으려는지 */
export const rinses = (u: Unit): boolean => ruleOf(u)?.rinses?.(u) ?? false;
/** 한 사람이 이만큼 때리면 이 적이 하려던 일을 잊고 비틀거리는지. wait는 닿을 때까지의 턴이다 */
export const topples = (u: Unit, amount: number, burns: boolean, wait = 0): boolean => ruleOf(u)?.topples?.(u, amount, burns, wait) ?? false;
/** 이 일이 왕의 불길을 끄는 칸 */
export function coolOf(b: Battle, cmd: Command): number {
  const boss = bossUnit(b);
  const rule = boss && boss.hp > 0 ? MOBS[boss.mob!].rule : undefined;
  return rule?.kind === 'blaze' && boss!.form !== 2 ? quenches(rule, boss!, cmd) : 0;
}
/** 곁에 선 이것을 건드리면 왕이 잃을 체력 */
export function prizeOf(b: Battle, bait: Unit): number {
  const boss = bossUnit(b);
  return (boss && ruleOf(boss)?.prize?.(boss, bait)) ?? 0;
}
