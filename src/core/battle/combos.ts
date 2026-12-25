import { COMBOS } from '../../data/skills';
import { pick } from '../rng';
import type { Battle, BattleEvent, ComboId, Unit } from '../types';
import { hurt, mend, raise } from './damage';
import { aim, interrupt, unname } from './heroes';
import { COMBO_BLOWS, comboForce, comboRate, emberTick, healPower } from './skills';
import { canAct, cleanse, fallen, has, living, reachable, setStatus, sting } from './state';

// 두 사람이 기세를 모두 써서 함께 펼치는 합격기

export const FULL = 100;

/** 두 사람이 지금 합격기를 쓸 수 있는지 */
export const ready = (b: Battle, u: Unit, mate: Unit): boolean =>
  b.momentum >= FULL && u.uid !== mate.uid && [u, mate].every((x) => x.side === 'ally' && canAct(x) && !has(x, 'charm'));

/** 칠 상대가 모두 물속에 있으면 기세를 쓰지 않고 false를 돌려준다 */
export function castCombo(b: Battle, ev: BattleEvent[], u: Unit, mate: Unit, id: ComboId, target?: string): boolean {
  const c = COMBOS[id];
  const foes = reachable(b, u, 'any');
  const to = c.target === 'enemy' ? aim(b, target, foes) : null;
  const targets = c.target === 'allies' ? living(b, 'ally') : to ? [to] : foes;
  if (targets.length === 0) return false;
  b.momentum = 0;
  ev.push({ t: 'momentum', value: 0 }, { t: 'combo', uids: [u.uid, mate.uid], combo: id, targets: targets.map((x) => x.uid) });
  strike(b, ev, u, mate, id, targets);
  return true;
}

function strike(b: Battle, ev: BattleEvent[], u: Unit, mate: Unit, id: ComboId, targets: Unit[]): void {
  const blow = COMBO_BLOWS[id];
  const hit = (x: Unit): number => (blow ? hurt(b, ev, u, x, comboForce(u, mate) * comboRate(blow, targets.length), { kind: 'skill', raw: true, sure: true, pure: blow.pure, fire: blow.fire }) : 0);

  switch (id) {
    case 'cross':
      for (const x of targets) hit(x);
      return;
    case 'flamesword':
      for (const x of targets) {
        if (hit(x) > 0 && x.hp > 0) sting(ev, x, 'burn', 3, emberTick(u.cls === 'mage' ? u : mate) * 0.8);
      }
      return;
    case 'bulwark':
      for (const x of targets) {
        mend(ev, x, x.maxHp * 0.5);
        setStatus(ev, x, 'ward', 2);
      }
      return;
    case 'firedance':
      for (let i = 0; i < (blow?.times ?? 0); i++) {
        const left = reachable(b, u, 'any');
        if (left.length === 0) return;
        hit(pick(b.rng, left));
      }
      return;
    case 'lifeline':
      for (const x of fallen(b, 'ally')) raise(ev, x, 0.5);
      for (const x of living(b, 'ally')) {
        cleanse(b, ev, x);
        unname(ev, x);
        mend(ev, x, x.maxHp * 0.25 + healPower(u.cls === 'taoist' ? u : mate, 'healall'));
      }
      return;
    case 'stormcall':
      for (const x of targets) {
        if (hit(x) === 0 || x.hp <= 0) continue;
        interrupt(ev, x);
        setStatus(ev, x, 'curse', 4);
      }
      return;
  }
}
