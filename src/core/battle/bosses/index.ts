import type { BossId, Unit } from '../../types';
import { isBoss } from '../../../data/mobs';
import { bulgasari } from './bulgasari';
import { dokkaebi } from './dokkaebi';
import { gumiho } from './gumiho';
import { imugi } from './imugi';
import { ratlord } from './ratlord';
import { reaper } from './reaper';
import type { BossRule } from './rule';
import { tusk } from './tusk';

const RULES: Record<BossId, BossRule> = { tusk, ratlord, gumiho, dokkaebi, reaper, imugi, bulgasari };

export const ruleOf = (u: Unit): BossRule | null => (isBoss(u.mob) ? RULES[u.mob] : null);
