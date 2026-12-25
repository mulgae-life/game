import type { BossId, Unit } from '../../types';
import { isBoss } from '../../../data/mobs';
import { bulgasari } from './bulgasari';
import { dokkaebi } from './dokkaebi';
import { gumiho } from './gumiho';
import { imugi } from './imugi';
import { ratlord } from './ratlord';
import { reaper } from './reaper';
import { twice } from '../foes';
import type { BossRule } from './rule';
import { tusk } from './tusk';

const RULES: Record<BossId, BossRule> = { tusk, ratlord, gumiho, dokkaebi, reaper, imugi, bulgasari };

export const ruleOf = (u: Unit): BossRule | null => (isBoss(u.mob) ? RULES[u.mob] : null);

/** 이 적이 제 차례에 뒤이어 한 번 더 때리는 힘. 0이면 때리지 않는다 */
export const encore = (u: Unit): number => ruleOf(u)?.again?.(u) ?? twice(u);
