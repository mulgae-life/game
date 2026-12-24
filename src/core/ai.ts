import { SKILLS } from '../data/skills';
import { blockedBy, has, living, reachable, skillTargets } from './battle';
import type { Battle, Order, SkillId, StanceId, Unit } from './types';

const ratio = (u: Unit): number => u.hp / u.maxHp;
const weakest = (list: Unit[]): Unit => list.reduce((a, c) => (c.hp < a.hp ? c : a));
const toughest = (list: Unit[]): Unit => list.reduce((a, c) => (c.hp > a.hp ? c : a));

/** 동료가 스스로 고르는 명령. 자동 전투에서는 주인공도 이것을 쓴다 */
export function chooseOrder(b: Battle, u: Unit): Order {
  const foes = living(b, 'enemy');
  const storm = foes.some((f) => f.charging !== null);
  const ready = (id: SkillId): boolean => blockedBy(b, u, id) === null;
  const cast = (skill: SkillId, target?: Unit, stance: StanceId = 'normal'): Order => ({ stance, cmd: target ? { kind: 'skill', skill, target: target.uid } : { kind: 'skill', skill } });
  const near = reachable(b, u, 'near');
  const strike = (stance: StanceId): Order => {
    const safe = near.filter((f) => f.stance !== 'counter' && f.stance !== 'guard');
    const pool = safe.length > 0 ? safe : near;
    return pool.length > 0 ? { stance, cmd: { kind: 'attack', target: weakest(pool).uid } } : { stance: 'guard', cmd: { kind: 'rest' } };
  };
  if (foes.length === 0) return { stance: 'normal', cmd: { kind: 'rest' } };

  switch (u.cls) {
    case 'taoist': {
      const mates = living(b, 'ally');
      const low = mates.reduce((a, c) => (ratio(c) < ratio(a) ? c : a));
      if (storm && ready('vajra')) return cast('vajra');
      if (mates.filter((m) => ratio(m) < 0.62).length >= 2 && ready('healall')) return cast('healall');
      if (ratio(low) < 0.55 && ready('heal')) return cast('heal', low, 'first');
      const big = toughest(foes);
      if (big.hp > 260 && !has(big, 'curse') && ready('curse')) return cast('curse', big, 'first');
      if (ratio(low) < 0.78 && u.mp > u.maxMp * 0.45 && ready('heal')) return cast('heal', low);
      if (u.mp < u.maxMp * 0.35) return { stance: 'guard', cmd: { kind: 'rest' } };
      return strike(ratio(u) < 0.4 ? 'guard' : 'normal');
    }
    case 'mage': {
      const boss = foes.find((f) => f.charging !== null);
      if (boss && ready('shock')) return cast('shock', boss, 'first');
      const big = toughest(foes);
      if (ready('hell') && u.mp > u.maxMp * 0.6 && big.hp > u.mp * 0.7) return cast('hell', big, storm ? 'guard' : 'assault');
      if (ready('mana') && u.mp < u.maxMp * 0.3 && ratio(u) > 0.55 && !storm) return cast('mana');
      if (ready('shock') && foes.length >= 2 && u.mp > u.maxMp * 0.5) {
        const pool = skillTargets(b, u, 'shock').filter((f) => !has(f, 'stun') && !has(f, 'steady') && f.hp > SKILLS.fire.mp * 10);
        if (pool.length > 0) return cast('shock', pool.reduce((a, c) => (c.atk > a.atk ? c : a)));
      }
      if (ready('fire')) return cast('fire', weakest(skillTargets(b, u, 'fire')), storm ? 'guard' : 'normal');
      return { stance: 'guard', cmd: { kind: 'rest' } };
    }
    case 'warrior': {
      const stance: StanceId = storm || ratio(u) < 0.35 ? 'guard' : ratio(u) > 0.7 ? 'assault' : 'normal';
      const prey = near.length > 0 ? toughest(near) : null;
      if (prey && ready('last') && u.hp * 1.5 > prey.hp && prey.hp > u.hp * 0.9 && ratio(u) > 0.6) return cast('last', prey);
      if (prey && ready('pierce') && ratio(u) > 0.65 && (prey.hp > u.hp * 0.5 || foes.some((f) => f.row === 1)) && prey.hp > u.hp * 0.3) return cast('pierce', prey, stance);
      if (prey && ready('taegeuk') && ratio(u) > 0.65 && prey.hp > u.hp * 0.45) return cast('taegeuk', prey, stance);
      if (ready('double') && !has(u, 'double') && foes.reduce((s, f) => s + f.hp, 0) > u.atk * 6) return cast('double');
      if (near.length >= 2 && ratio(u) > 0.45 && ratio(u) <= 0.7 && !has(u, 'double')) return { stance: 'counter', cmd: { kind: 'attack', target: near[0]!.uid } };
      return strike(stance);
    }
    case 'rogue': {
      const stance: StanceId = storm || ratio(u) < 0.35 ? 'guard' : 'normal';
      if (ready('drain')) return cast('drain', toughest(skillTargets(b, u, 'drain')));
      const prey = near.length > 0 ? toughest(near) : null;
      if (prey && ready('dance') && !has(u, 'hide') && ratio(u) > 0.65 && prey.hp > (u.hp + u.mp) * 0.5) return cast('dance', prey, stance === 'guard' ? 'normal' : 'assault');
      if (ready('hide') && !has(u, 'hide') && foes.reduce((s, f) => s + f.hp, 0) > u.atk * 7) return cast('hide');
      if (ready('backstab')) {
        const pool = skillTargets(b, u, 'backstab');
        const back = pool.filter((f) => f.row === 1);
        return cast('backstab', has(u, 'hide') ? toughest(pool) : weakest(back.length > 0 ? back : pool), stance);
      }
      return strike(stance);
    }
    default:
      return strike('normal');
  }
}
