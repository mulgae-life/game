import { LINKS_BY, type LinkDef } from '../../data/links';
import type { Battle, SkillId, Unit } from '../types';
import { has } from './state';

// 한 사람이 걸어 둔 것을 다른 사람이 터뜨리는 연계

/** 지금 이 사람이 이 기술로 to를 치면 터지는 연계들. 두 사람이 저마다 걸어 두었으면 함께 터진다 */
export const linksOn = (b: Battle, u: Unit, id: SkillId, to: Unit): LinkDef[] =>
  (LINKS_BY[id] ?? []).filter((l) => {
    const bearer = l.on === 'foe' ? to : l.on === 'taker' ? u : b.units.find((x) => x.side === u.side && x.cls === l.pair[0] && x.hp > 0 && !x.gone);
    return bearer !== undefined && has(bearer, l.mark);
  });

/** 함께 터지는 연계들의 배율. rate는 피해에, thrift는 거는 체력에 곱한다 */
export const timesOf = (links: LinkDef[], key: 'rate' | 'thrift'): number => links.reduce((n, l) => n * (l[key] ?? 1), 1);
