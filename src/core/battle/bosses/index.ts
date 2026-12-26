import type { BossId, KingId, LordId, MobId, Unit } from '../../types';
import type { RuleDef } from '../../../data/kings';
import { KING_IDS, MOBS, isBoss } from '../../../data/mobs';
import { brood } from './brood';
import { bulgasari } from './bulgasari';
import { crowd } from './crowd';
import { dark } from './dark';
import { dokkaebi } from './dokkaebi';
import { gumiho } from './gumiho';
import { imugi } from './imugi';
import { molt } from './molt';
import { plates } from './plates';
import { ratlord } from './ratlord';
import { reaper } from './reaper';
import { regrow } from './regrow';
import { volley } from '../foes';
import type { BossRule } from './rule';
import { segments } from './segments';
import { sky } from './sky';
import { suitors } from './suitors';
import { swallow } from './swallow';
import { tusk } from './tusk';

const LORDS: Record<LordId, BossRule> = { tusk, ratlord, gumiho, dokkaebi, reaper, imugi, bulgasari };
/** 왕의 규칙은 자료에 적힌 수치로 짜 맞춘다. 같은 규칙을 여러 왕이 나눠 쓴다 */
const MAKE: { [K in RuleDef['kind']]: (d: Extract<RuleDef, { kind: K }>) => BossRule } = { brood, swallow, plates, sky, suitors, molt, segments, regrow, dark, crowd };
function kingly(id: KingId): BossRule {
  const { rule } = MOBS[id];
  if (!rule) throw new Error(`규칙이 없는 왕입니다: ${id}`);
  return (MAKE[rule.kind] as (d: RuleDef) => BossRule)(rule);
}
const RULES: Record<BossId, BossRule> = { ...LORDS, ...(Object.fromEntries(KING_IDS.map((id) => [id, kingly(id)])) as Record<KingId, BossRule>) };

export const ruleOf = (u: Unit): BossRule | null => (isBoss(u.mob) ? RULES[u.mob] : null);

/** 이 적이 제 차례에 뒤이어 더 때리는 힘을 차례대로 */
export const encore = (u: Unit): number[] => ruleOf(u)?.again?.(u) ?? (u.plan?.kind === 'attack' ? volley(u).slice(1) : []);
/** 이 적이 이번 턴에 부르려는 것 */
export const bringsOf = (u: Unit): MobId[] => ruleOf(u)?.brings?.(u) ?? [];
/** 이 적이 이번 턴에 제 몸에 걸린 나쁜 것을 씻으려는지 */
export const rinses = (u: Unit): boolean => ruleOf(u)?.rinses?.(u) ?? false;
/** 한 사람이 이만큼 때리면 이 적이 하려던 일을 잊고 비틀거리는지. wait는 닿을 때까지의 턴이다 */
export const topples = (u: Unit, amount: number, burns: boolean, wait = 0): boolean => ruleOf(u)?.topples?.(u, amount, burns, wait) ?? false;
