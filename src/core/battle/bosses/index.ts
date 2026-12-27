import type { Battle, BattleEvent, BossId, Command, KingId, LordId, MobId, Unit } from '../../types';
import type { RuleDef } from '../../../data/kings';
import { KING_IDS, MOBS, isBoss } from '../../../data/mobs';
import { avalanche } from './avalanche';
import { blaze, quenches } from './blaze';
import { bout } from './bout';
import { brood } from './brood';
import { bulgasari } from './bulgasari';
import { climb } from './climb';
import { crowd } from './crowd';
import { dark } from './dark';
import { dokkaebi } from './dokkaebi';
import { duel } from './duel';
import { feast } from './feast';
import { gumiho } from './gumiho';
import { hex } from './hex';
import { hoard } from './hoard';
import { imugi } from './imugi';
import { lag } from './lag';
import { lesson } from './lesson';
import { loan } from './loan';
import { lure } from './lure';
import { molt } from './molt';
import { moon } from './moon';
import { pack } from './pack';
import { patch } from './patch';
import { plates } from './plates';
import { program } from './program';
import { queue } from './queue';
import { ratlord } from './ratlord';
import { reaper } from './reaper';
import { redlight } from './redlight';
import { regrow } from './regrow';
import { robber } from './robber';
import { volley } from '../foes';
import { bossUnit } from '../state';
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
import { trio } from './trio';
import { turncoat } from './turncoat';
import { tusk } from './tusk';
import { web } from './web';
import { wheel } from './wheel';

const LORDS: Record<LordId, BossRule> = { tusk, ratlord, gumiho, dokkaebi, reaper, imugi, bulgasari };
/** 왕의 규칙은 자료에 적힌 수치로 짜 맞춘다. 같은 규칙을 여러 왕이 나눠 쓴다 */
const MAKE: { [K in RuleDef['kind']]: (d: Extract<RuleDef, { kind: K }>) => BossRule } = { brood, swallow, plates, sky, suitors, molt, segments, regrow, dark, crowd, pack, web, trio, shuffle, moon, robber, duel, shove, song, blaze, feast, hoard, tie, turncoat, queue, hex, loan, lure, lesson, climb, bout, wheel, lag, program, redlight, avalanche, thirst, stars, patch };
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
  if (boss) ruleOf(boss)?.after?.(b, ev, boss, actor, cmd);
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
