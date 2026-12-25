import { COMBOS, comboOf } from '../data/skills';
import { FULL, LEANS, NAMED_MAX, blockedBy, called, fallen, forecast, has, living, ratio, reachable, ready, skillTargets, tainted } from './battle';
import { chance } from './rng';
import type { Battle, ItemId, Order, SkillId, StanceId, Unit } from './types';

const weakest = (list: Unit[]): Unit => list.reduce((a, c) => (c.hp < a.hp ? c : a));
const toughest = (list: Unit[]): Unit => list.reduce((a, c) => (c.hp > a.hp ? c : a));
const REST: Order = { stance: 'guard', cmd: { kind: 'rest' } };

/** 적의 예고를 보고 이 사람이 조심해야 할 것을 읽는다 */
interface Omen {
  /** 모두에게 큰 피해가 온다 */
  storm: boolean;
  /** 나를 노리는 큰 한 방 */
  mark: boolean;
  /** 씨름에 걸렸을 때 이기는 자세 */
  lean: StanceId | null;
  /** 이름이 불렸고, 대답하면 위험하다 */
  hush: boolean;
}

const WIDE = new Set(['foxstorm', 'tidal', 'inferno', 'surge']);

function read(b: Battle, u: Unit): Omen {
  // 동료는 이름이 불리면 언제나 조용히 넘긴다. 자동으로 싸우는 주인공은 한 번 대답해 본 뒤에야 안다
  const o: Omen = { storm: false, mark: false, lean: null, hush: called(b, u) && (u.uid !== 'me' || (u.mem.named ?? 0) >= NAMED_MAX - 2) };
  for (const f of living(b, 'enemy')) {
    if (f.plan?.kind !== 'skill') continue;
    if (WIDE.has(f.plan.skill)) o.storm = true;
    if (f.plan.target !== u.uid) continue;
    // 몸이 쏠린 쪽은 두 번에 한 번만 알아본다. 사람이 보고 고르는 보람을 남긴다
    if (f.plan.skill === 'wrestle') o.lean = b.round % 2 === 0 ? LEANS[f.mem.lean ?? 1]!.beat : 'normal';
    else if (f.charging || f.plan.skill === 'trample') o.mark = true;
  }
  return o;
}

/** 동료가 스스로 고르는 명령. 자동 전투에서는 주인공도 이것을 쓴다 */
export function chooseOrder(b: Battle, u: Unit): Order {
  const omen = read(b, u);
  const order = omen.hush ? quiet(b, u) : think(b, u, omen);
  if (omen.lean) return { ...order, stance: omen.lean };
  // 수비는 맨 나중에 움직이므로 기를 끊으러 가는 사람은 자세를 바꾸지 않는다
  const cut = order.cmd.kind === 'skill' && (order.cmd.skill === 'shock' || order.cmd.skill === 'vital');
  return (omen.storm || omen.mark) && !cut ? { ...order, stance: 'guard' } : order;
}

/** 이름이 불렸을 때. 움직이지 않는 일만 한다 */
function quiet(b: Battle, u: Unit): Order {
  if (u.cls === 'taoist' && blockedBy(b, u, 'vajra') === null) return { stance: 'guard', cmd: { kind: 'skill', skill: 'vajra' } };
  if (u.cls === 'rogue' && blockedBy(b, u, 'hide') === null) return { stance: 'guard', cmd: { kind: 'skill', skill: 'hide' } };
  return REST;
}

function think(b: Battle, u: Unit, omen: Omen): Order {
  const foes = living(b, 'enemy');
  const can = (id: SkillId): boolean => blockedBy(b, u, id) === null;
  const cast = (skill: SkillId, target?: Unit, stance: StanceId = 'normal'): Order => ({ stance, cmd: target ? { kind: 'skill', skill, target: target.uid } : { kind: 'skill', skill } });
  const near = reachable(b, u, 'near');
  const strike = (stance: StanceId): Order => {
    const safe = near.filter((f) => f.stance !== 'counter' && f.stance !== 'guard');
    const pool = safe.length > 0 ? safe : near;
    return pool.length > 0 ? { stance, cmd: { kind: 'attack', target: weakest(pool).uid } } : REST;
  };
  if (foes.length === 0) return REST;
  /** 빛이 차오르는 여의주. 다 차기 전에 깨야 한다 */
  const orb = foes.find((f) => f.mob === 'orb' && (f.mem.light ?? 0) >= 2);
  // 씨름은 자세로 겨루는 자리라 동료가 끊지 않는다
  const charging = foes.find((f) => f.charging !== null && f.plan?.kind === 'skill' && f.plan.skill !== 'wrestle');
  const hoard = foes.reduce((s, f) => s + f.hp, 0);
  const wounded = living(b, 'ally').filter((m) => ratio(m) < 0.62);

  switch (u.cls) {
    case 'taoist': {
      const mates = living(b, 'ally');
      const low = mates.reduce((a, c) => (ratio(c) < ratio(a) ? c : a));
      if ((omen.storm || charging?.plan?.kind === 'skill' && WIDE.has(charging.plan.skill)) && can('vajra')) return cast('vajra');
      if (can('revive')) return cast('revive', fallen(b, 'ally').find((x) => x.cls === 'warrior') ?? fallen(b, 'ally')[0]);
      if (wounded.length >= 2 && can('healall')) return cast('healall');
      if (ratio(low) < 0.55 && can('heal')) return cast('heal', low, 'first');
      const dirty = mates.find((m) => tainted(m) && (has(m, 'eaten') || has(m, 'fear') || has(m, 'burn') || (m.mem.named ?? 0) >= 2));
      if (dirty && can('purify')) return cast('purify', dirty);
      const big = toughest(foes.filter((f) => f.mob !== 'orb').length > 0 ? foes.filter((f) => f.mob !== 'orb') : foes);
      if (big.hp > u.maxHp && !has(big, 'curse') && can('curse')) return cast('curse', big, 'first');
      const champ = mates.find((m) => m.uid !== u.uid && (m.cls === 'warrior' || m.cls === 'mage') && !has(m, 'might') && ratio(m) > 0.5);
      if (champ && hoard > u.maxHp * 3 && can('might')) return cast('might', champ, 'first');
      if (can('judge') && u.mp > u.maxMp * 0.5) return cast('judge', orb ?? big);
      if (ratio(low) < 0.78 && u.mp > u.maxMp * 0.45 && can('heal')) return cast('heal', low);
      if (u.mp < u.maxMp * 0.35) return REST;
      return strike(ratio(u) < 0.4 ? 'guard' : 'normal');
    }
    case 'mage': {
      if (charging && can('shock')) return cast('shock', charging, 'first');
      const big = toughest(foes);
      const many = foes.length;
      if (can('mana') && u.mp < u.maxMp * 0.3 && ratio(u) > 0.55 && !omen.storm) return cast('mana');
      if (can('meteor') && hoard > u.maxHp * 4) return cast('meteor');
      if (can('hell') && u.mp > u.maxMp * 0.6 && big.hp > u.mp * 0.7) return cast('hell', orb && !has(big, 'broken') ? orb : big, 'assault');
      if (can('thunder') && many >= 2) return cast('thunder');
      if (can('shock') && many >= 2 && u.mp > u.maxMp * 0.5) {
        const pool = skillTargets(b, u, 'shock').filter((f) => !has(f, 'stun') && !has(f, 'steady') && f.hp > u.atk * 3);
        if (pool.length > 0) return cast('shock', pool.reduce((a, c) => (c.atk > a.atk ? c : a)));
      }
      if (can('ember') && !has(big, 'burn') && big.hp > u.maxHp * 1.5) return cast('ember', big);
      if (can('frost') && !has(big, 'frost') && big.hp > u.maxHp) return cast('frost', big);
      if (can('fire')) return cast('fire', orb ?? weakest(skillTargets(b, u, 'fire')));
      if (can('thunder')) return cast('thunder');
      return REST;
    }
    case 'warrior': {
      const stance: StanceId = ratio(u) < 0.35 ? 'guard' : ratio(u) > 0.7 ? 'assault' : 'normal';
      const prey = near.length > 0 ? toughest(near) : null;
      if (can('roar') && wounded.length >= 2 && ratio(u) > 0.5) return cast('roar', undefined, 'guard');
      if (prey && can('last') && b.boss !== null && foes.length === 1 && prey.hp > u.atk * 3) {
        // 체력을 10만 남긴다. 걸어서는 잘 낫지 않아 다음 싸움에서 쓰러지므로 주인을 끝낼 때만 쓴다
        const all = cast('last', prey);
        if (forecast(b, u, all)! * 0.85 >= prey.hp) return all;
      }
      if (prey && can('skysplit') && prey.hp > u.maxHp * 0.5) return cast('skysplit', prey, stance);
      if (can('quake') && foes.length >= 3) return cast('quake', undefined, stance);
      if (prey && can('pierce') && ratio(u) > 0.65 && (prey.hp > u.hp * 0.5 || foes.some((f) => f.row === 1)) && prey.hp > u.hp * 0.3) return cast('pierce', prey, stance);
      if (prey && can('taegeuk') && ratio(u) > 0.65 && prey.hp > u.hp * 0.45) return cast('taegeuk', prey, stance);
      if (can('oath') && !has(u, 'vamp') && hoard > u.maxHp * 3 && ratio(u) > 0.6) return cast('oath');
      if (can('double') && !has(u, 'double') && hoard > u.atk * 6) return cast('double', undefined, stance === 'guard' ? 'guard' : 'normal');
      if (near.length >= 2 && ratio(u) > 0.45 && ratio(u) <= 0.7 && !has(u, 'double')) return { stance: 'counter', cmd: { kind: 'attack', target: near[0]!.uid } };
      return strike(stance);
    }
    case 'rogue': {
      const stance: StanceId = ratio(u) < 0.35 ? 'guard' : 'normal';
      if (charging && can('vital')) return cast('vital', charging, 'first');
      if (can('drain')) return cast('drain', toughest(skillTargets(b, u, 'drain')));
      const prey = near.length > 0 ? toughest(near) : null;
      if (can('smoke') && foes.length >= 3) return cast('smoke');
      if (can('shadow') && !has(u, 'echo') && hoard > u.maxHp * 3) return cast('shadow');
      if (prey && can('dance') && !has(u, 'hide')) {
        const all = cast('dance', prey, 'assault');
        // 체력 절반과 마력을 모두 쏟는다. 숨어서 벨 수 있으면 마무리할 때까지 아껴 둔다
        const kills = forecast(b, u, all)! * 0.85 >= prey.hp;
        if (kills ? prey.hp > u.atk * 2 : !u.slots.includes('hide') && ratio(u) > 0.65 && prey.hp > (u.hp + u.mp) * 0.5) return all;
      }
      if (can('venom') && !has(u, 'venom') && hoard > u.atk * 10) return cast('venom');
      if (can('hide') && !has(u, 'hide') && hoard > u.atk * 7) return cast('hide');
      if (can('vital') && hoard > u.atk * 4) return cast('vital', orb ?? toughest(skillTargets(b, u, 'vital')), stance);
      if (can('backstab')) {
        const pool = skillTargets(b, u, 'backstab');
        const back = pool.filter((f) => f.row === 1);
        return cast('backstab', orb ?? (has(u, 'hide') ? toughest(pool) : weakest(back.length > 0 ? back : pool)), stance);
      }
      return strike(stance);
    }
    default:
      return strike('normal');
  }
}

/** 기세가 찼을 때 누구와 무엇을 할지. 쓸 때가 아니면 null */
export function chooseCombo(b: Battle, u: Unit): Order | null {
  if (b.momentum < FULL || !u.cls || has(u, 'charm')) return null;
  const omen = read(b, u);
  if (omen.hush || omen.lean || omen.mark) return null;
  const foes = living(b, 'enemy');
  const hoard = foes.reduce((s, f) => s + f.hp, 0);
  const down = fallen(b, 'ally').length;
  const low = living(b, 'ally').filter((m) => ratio(m) < 0.5).length;
  let best: { order: Order; score: number } | null = null;
  for (const mate of living(b, 'ally')) {
    if (!mate.cls || !ready(b, u, mate) || read(b, mate).hush) continue;
    const c = COMBOS[comboOf(u.cls, mate.cls).id];
    // 다친 사람이 많으면 살리는 쪽, 아니면 적의 수와 체력에 맞는 쪽을 고른다
    const score = c.target === 'allies' ? down * 3 + low * 2 - 2 : hoard > u.maxHp * 1.2 ? 1 + (c.target === 'foes' ? foes.length * 0.5 : 1.2) : 0;
    // 점수가 같으면 섞어 고른다. 늘 같은 합격기만 보이지 않게 한다
    if (score <= 0 || (best && (best.score > score || (best.score === score && chance(b.rng, 0.5))))) continue;
    const near = reachable(b, u, 'any').filter((f) => f.mob !== 'orb');
    if (c.target !== 'allies' && near.length === 0) continue;
    const target = c.target === 'enemy' && near.length > 0 ? toughest(near).uid : undefined;
    best = { score, order: { stance: omen.storm ? 'guard' : 'normal', cmd: { kind: 'combo', combo: c.id, mate: mate.uid, target } } };
  }
  return best?.order ?? null;
}

/** 위급할 때 가방에서 꺼낼 것 */
export function chooseItem(b: Battle, u: Unit): Order | null {
  const use = (item: ItemId, target: Unit): Order => ({ stance: 'first', cmd: { kind: 'item', item, target: target.uid } });
  const down = fallen(b, 'ally');
  const healer = living(b, 'ally').some((x) => x.cls === 'taoist' && blockedBy(b, x, 'revive') === null);
  if (down.length > 0 && b.bag.ginseng > 0 && !healer && (b.boss !== null || down.length >= 2)) return use('ginseng', down.find((x) => x.cls === 'taoist') ?? down[0]!);
  const low = living(b, 'ally').reduce((a, c) => (ratio(c) < ratio(a) ? c : a));
  if (ratio(low) < 0.3 && b.bag.meat > 0) return use('meat', low);
  if (u.mp < u.maxMp * 0.15 && b.bag.wine > 0 && (u.cls === 'mage' || u.cls === 'taoist') && b.boss !== null) return use('wine', u);
  return null;
}
