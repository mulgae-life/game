import { charmOf } from '../../data/gear';
import { COMBOS } from '../../data/skills';
import { pick } from '../rng';
import type { Battle, BattleEvent, ClassId, ComboId, Unit } from '../types';
import { airyFirst, burning, hurt, mark, mend, raise, steadily } from './damage';
import { pall } from './foes';
import { aim, interrupt, wash } from './heroes';
import { comboForce, comboRate, emberTick, healPower } from './skills';
import { aimable, around, bearer, canAct, fallen, has, reachable, setStatus, sting } from './state';

// 두 사람이 기세를 모두 써서 함께 펼치는 합격기

export const FULL = 100;

/** 두 사람이 지금 합격기를 쓸 수 있는지 */
export const ready = (b: Battle, u: Unit, mate: Unit): boolean =>
  b.momentum >= FULL && u.uid !== mate.uid && [u, mate].every((x) => x.side === 'ally' && canAct(x) && !has(x, 'charm'));

/** 칠 상대가 모두 물속에 있으면 기세를 쓰지 않고 false를 돌려준다 */
export function castCombo(b: Battle, ev: BattleEvent[], u: Unit, mate: Unit, id: ComboId, target?: string): boolean {
  const c = COMBOS[id];
  const foes = reachable(b, u, 'any');
  const to = c.target === 'enemy' ? aim(b, u, target, aimable(b, u, 'any')) : null;
  const targets = c.target === 'allies' ? around(b, 'ally') : c.target === 'enemy' ? (to ? [to] : []) : foes;
  if (targets.length === 0) return false;
  b.momentum = leftover(u, mate);
  ev.push({ t: 'momentum', value: b.momentum }, { t: 'combo', uids: [u.uid, mate.uid], combo: id, targets: targets.map((x) => x.uid) });
  steadily(u, () => strike(b, ev, u, mate, id, targets));
  return true;
}

/** 합격기를 쓰고 남는 기세. 모두 쓰지 않게 해 주는 노리개가 있다 */
export const leftover = (u: Unit, mate: Unit): number => Math.max(...[u, mate].map((x) => charmOf(x)?.keeps ?? 0));

/** 자료에 적힌 대로 때리고, 일으키고, 고치고, 상태를 건다 */
function strike(b: Battle, ev: BattleEvent[], u: Unit, mate: Unit, id: ComboId, targets: Unit[]): void {
  const c = COMBOS[id];
  const { blow } = c;
  const hit = (x: Unit): number => {
    const dealt = blow ? hurt(b, ev, u, x, comboForce(u, mate) * comboRate(blow, targets.length), { kind: 'skill', raw: true, sure: true, pure: blow.pure, elem: blow.elem, wide: c.target === 'foes', lit: has(mate, 'moonlit'), duo: true }) : 0;
    // 둘이 함께 때린 것이다
    if (dealt > 0) mark(b, mate, x, false, true);
    return dealt;
  };
  if (blow?.times) {
    for (let i = 0; i < blow.times; i++) {
      const left = reachable(b, u, 'any');
      if (left.length === 0) return;
      hit(pick(b.rng, left));
    }
    return;
  }
  if (c.raise) {
    for (const x of fallen(b, 'ally')) raise(ev, x, c.raise);
    // 막 일어난 사람도 이어서 고치는 몫부터 허기를 탄다
    pall(b, ev);
  }
  // 한꺼번에 덮치는 것이라, 모두 맞은 뒤에 남길 것을 남긴다
  for (const x of (c.target === 'allies' ? around(b, 'ally') : airyFirst(targets)).filter((x) => !blow || hit(x) > 0)) {
    if (x.hp <= 0) continue;
    if (c.washes) wash(b, ev, x);
    if (c.heals) mend(ev, x, comboHeal(u, mate, id, x));
    if (c.cuts) interrupt(ev, x);
    leave(ev, u, mate, id, bearer(b, x));
  }
}

const casterOf = (cls: ClassId, u: Unit, mate: Unit): Unit => (u.cls === cls ? u : mate);
/** 합격기가 한 사람에게 채우는 체력 */
export function comboHeal(u: Unit, mate: Unit, id: ComboId, x: Unit): number {
  const { heals = 0, prays } = COMBOS[id];
  return x.maxHp * heals + (prays ? healPower(casterOf('taoist', u, mate), 'healall') : 0);
}
/** 합격기가 붙이는 불의 세기 */
export const comboSear = (u: Unit, mate: Unit, id: ComboId): number => emberTick(casterOf('mage', u, mate)) * (COMBOS[id].sears?.share ?? 0);

/** 합격기가 한 사람에게 남기는 상태 */
export function leave(ev: BattleEvent[], u: Unit, mate: Unit, id: ComboId, x: Unit): void {
  const { sears, gives } = COMBOS[id];
  if (sears) sting(ev, x, 'burn', burning(casterOf('mage', u, mate), sears.turns), comboSear(u, mate, id));
  if (gives) setStatus(ev, x, gives.status, gives.turns);
}
