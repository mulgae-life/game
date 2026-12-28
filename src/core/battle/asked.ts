import { MOB_SKILLS } from '../../data/skills';
import type { Battle } from '../types';
import { consulted } from './bosses/riddle';
import { living } from './state';

/** 지휘를 꺼 두었어도 이번 턴에 직접 물어볼 사람들. 씨름에 붙잡힌 사람과, 이끄는 사람 혼자서는 답할 수 없는 수수께끼에 답할 사람들이다 */
export const questioned = (b: Battle, lead: string): string[] => [
  ...consulted(b, lead),
  ...living(b, 'enemy').flatMap((f) => (f.plan?.kind === 'skill' && MOB_SKILLS[f.plan.skill].duel && f.plan.target ? [f.plan.target] : [])),
];
