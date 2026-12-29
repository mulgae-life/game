import { SKILLS } from '../../data/skills';
import type { Battle, Deed, Unit } from '../types';
import { assails } from './skills';
import { has } from './state';

/** 직접 치러 나선 사람들. 빗나간 것도 세고, 치는 합격기는 둘이다. 늦게 떨어지는 것과 되받아친 것, 길동무는 세지 않는다 */
export const assailants = (went: readonly Deed[]): string[] => went.filter(({ cmd }) => assails(cmd) && !(cmd.kind === 'skill' && SKILLS[cmd.skill].later)).map(({ uid }) => uid);

/** 이번 턴에 제 뜻대로 나선 사람인지. 되받아치려고 기다린 사람과 합격기의 짝도 나선 것이고, 굳거나 홀린 사람은 아니다 */
export const stepped = (b: Battle, u: Unit): boolean => !has(u, 'charm') && (u.mem.acted === b.round || b.went.some(({ uid }) => uid === u.uid));

/** 이 일들이 벌어지고 나면 턴이 끝날 때 이 적이 굳어 있을지. 이 적보다 늦게 굳혀 공격은 막지 못한 것까지 센다 */
export const benumbed = (went: readonly Deed[], f: Unit): boolean =>
  !has(f, 'steady') && went.some(({ cmd }) => cmd.kind === 'skill' && SKILLS[cmd.skill].gives?.status === 'stun' && cmd.target === f.uid);
