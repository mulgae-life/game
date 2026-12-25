import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import { ideasOf } from '../src/core/ai/ideas';
import { look } from '../src/core/ai/view';
import { has, living, resolveRound } from '../src/core/battle';
import { planOf } from '../src/core/party';
import { SKILLS, STANCES } from '../src/data/skills';
import type { Battle, ClassId, MobSkillId, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { all, calm, cast, does, foe, foes, hero, stage } from './kit';

// 동료의 판단. 어떤 형편에서 무엇을 골라야 하는지 하나씩 본다

const NONE = { meat: 0, wine: 0, ginseng: 0, talisman: 0, acorn: 0 };
const skillOf = (o: Order): SkillId | null => (o.cmd.kind === 'skill' ? o.cmd.skill : null);

/** 적이 모아 둔 기를 터뜨리는 턴 */
function unleash(f: Unit, skill: MobSkillId, target?: string): void {
  Object.assign(f, { stance: 'normal', charging: { skill, target }, plan: { kind: 'skill', skill, target }, tell: { text: skill, tone: 'warn', target } });
}

describe('지키고 고치는 때', () => {
  /** 본모습의 구미호가 여우불을 터뜨린다. 일행의 체력은 최대치의 share만큼 남았다 */
  const storm = (share: number, seed: number): Battle => {
    const b = stage({ heroes: ['taoist', 'warrior', 'rogue'], mobs: ['gumiho'], level: 13, seed, boss: 'gumiho', ready: (h) => (h.slots = planOf(h.cls, 13, 0)), more: { bag: NONE } });
    Object.assign(foe(b), { form: 1, spent: ['beast'], hp: 9000, status: { curse: 4 } });
    unleash(foe(b), 'foxstorm');
    for (const u of living(b, 'ally')) u.hp = Math.round(u.maxHp * share);
    return b;
  };

  it('그냥 두면 쓰러질 턴에는 고치지 않고 금강불괴로 막는다', () => {
    for (const share of [0.5, 0.4, 0.25, 0.1]) {
      for (let seed = 1; seed <= 10; seed++) {
        const b = storm(share, seed);
        const o = chooseOrders(b, living(b, 'ally'), {}, living(b, 'ally')[0]!);
        expect(skillOf(o.taoist!), `체력 ${share}`).toBe('vajra');
        resolveRound(b, o);
        expect(living(b, 'ally')).toHaveLength(3);
      }
    }
  });

  it('금강불괴를 걸기로 한 턴에는 나머지가 마음 놓고 친다', () => {
    const b = storm(0.4, 1);
    const given = { taoist: cast(hero(b, 'taoist'), 'vajra') };
    const { warrior } = chooseOrders(b, [hero(b, 'warrior')], given);
    expect(warrior!.stance).not.toBe('guard');
  });

  it('멀쩡한 사람을 맞기도 전에 고치지 않는다', () => {
    let healed = 0;
    for (let seed = 1; seed <= 40; seed++) {
      const b = stage({ heroes: ['taoist', 'warrior'], mobs: ['lostwarrior', 'lostrogue'], seed, more: { bag: NONE } });
      const t = hero(b, 'taoist');
      t.slots = ['heal', 'healall'];
      const o = chooseOrders(b, living(b, 'ally'));
      const id = skillOf(o.taoist!);
      if (!id || !SKILLS[id].mend) continue;
      healed += 1;
      // 고치려면 적이 움직인 뒤라야 한다
      expect(STANCES[o.taoist!.stance].order).toBeLessThan(0);
    }
    // 맞은 뒤를 노려 고치는 판도 있어야 이 시험에 뜻이 있다
    expect(healed).toBeGreaterThan(0);
  });
});

describe('크게 맞을 턴', () => {
  const last = (mine: number, his: number, seed: number): Battle => {
    const b = stage({ heroes: ['warrior'], mobs: ['bulgasari'], boss: 'bulgasari', seed, more: { mended: true, bag: NONE } });
    Object.assign(foe(b), { hp: his, evade: 0 });
    unleash(foe(b), 'trample', 'warrior');
    foe(b).charging = null;
    hero(b, 'warrior').hp = mine;
    return b;
  };

  it('먼저 움직여 확실히 끝낼 수 있으면 수비하지 않고 친다', () => {
    for (let seed = 1; seed <= 20; seed++) {
      const b = last(90, 38, seed);
      resolveRound(b, chooseOrders(b, [hero(b, 'warrior')]));
      expect(b.over).toBe('win');
    }
  });

  it('끝낼 수 없으면 수비로 받는다', () => {
    const b = last(900, 50_000, 1);
    expect(chooseOrders(b, [hero(b, 'warrior')]).warrior!.stance).toBe('guard');
  });

  it('동료가 확실히 먼저 끊기로 했으면 수비로 묶이지 않는다', () => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['onefoot'], more: { bag: NONE } });
    unleash(foe(b), 'stomp', 'warrior');
    const pose = (stance: StanceId): StanceId => chooseOrders(b, [hero(b, 'warrior')], { mage: cast(hero(b, 'mage'), 'shock', foe(b), 1, stance) }).warrior!.stance;
    // 수비 자세로 거는 마비는 적이 먼저 움직인 뒤에야 걸린다
    expect([pose('first') === 'guard', pose('guard') === 'guard']).toEqual([false, true]);
  });
});

describe('차례를 보고 고른다', () => {
  const pair = (heroes: ClassId[]): Battle => {
    const b = stage({ heroes, mobs: ['lostwarrior'], more: { bag: { ...NONE, meat: 3 } } });
    calm(b, 10_000);
    return b;
  };
  const drains = (b: Battle, given: Record<string, Order>): boolean => ideasOf(look(b, hero(b, 'rogue'), given), false).some((i) => i.cmd.kind === 'skill' && i.cmd.skill === 'drain');

  it('흡기공은 내 차례가 왔을 때 이미 약해져 있을 적에게만 쓴다', () => {
    const b = pair(['rogue', 'mage']);
    const [u, m] = [hero(b, 'rogue'), hero(b, 'mage')];
    u.slots = ['drain'];
    foe(b).hp = Math.round(foe(b).maxHp * SKILLS.drain.prey!) + 10;
    expect(drains(b, {})).toBe(false);
    expect(drains(b, { mage: cast(m, 'fire', foe(b), 1, 'first') })).toBe(true);
    // 나보다 늦게 치는 사람의 몫은 아직 들어가지 않았다
    expect(drains(b, { mage: cast(m, 'fire', foe(b), 1, 'guard') })).toBe(false);
  });

  it('쓰러져 있는 사람은 합격기의 짝으로 삼지 않고, 먼저 일어날 때만 고기를 준다', () => {
    const b = pair(['warrior', 'rogue', 'taoist']);
    const [w, r, t] = [hero(b, 'warrior'), hero(b, 'rogue'), hero(b, 'taoist')];
    b.momentum = 100;
    r.hp = 0;
    const ideas = (stance: StanceId): string[] => ideasOf(look(b, w, { taoist: cast(t, 'revive', r, 1, stance) }), true).flatMap((i) => (i.cmd.kind === 'combo' ? [`combo ${i.cmd.mate}`] : i.cmd.kind === 'item' ? [`${i.cmd.item} ${i.cmd.target}`] : []));
    expect(ideas('first')).toContain('meat rogue');
    expect(ideas('guard')).not.toContain('meat rogue');
    for (const stance of ['first', 'guard'] as const) expect(ideas(stance)).not.toContain('combo rogue');
    expect(ideas('first')).toContain('combo taoist');
  });

  it('일으키기로 한 사람을 두 번 일으키지 않는다', () => {
    const b = stage({ heroes: ['warrior', 'rogue', 'taoist'], mobs: ['lostwarrior'], more: { bag: { ...NONE, ginseng: 2 } } });
    hero(b, 'rogue').hp = 0;
    const given = { taoist: cast(hero(b, 'taoist'), 'revive', hero(b, 'rogue'), 1, 'guard') };
    const items = ideasOf(look(b, hero(b, 'warrior'), given), true).filter((i) => i.cmd.kind === 'item');
    expect(items).toEqual([]);
  });
});

describe('사람이 고른 명령을 보고', () => {
  it('이미 끊기로 한 적을 또 끊지 않는다', () => {
    const b = stage({ heroes: ['mage', 'rogue'], mobs: ['onefoot'], more: { bag: NONE } });
    const r = hero(b, 'rogue');
    r.slots = ['vital', 'backstab'];
    unleash(foe(b), 'stomp', 'rogue');
    const alone = ideasOf(look(b, r, {}), false).some((i) => i.cut);
    const given = { mage: cast(hero(b, 'mage'), 'shock', foe(b), 1, 'first') };
    expect([alone, ideasOf(look(b, r, given), false).some((i) => i.cut)]).toEqual([true, false]);
    const ev = resolveRound(b, { ...given, ...chooseOrders(b, [r], given) });
    expect(all(ev, 'interrupt')).toHaveLength(1);
    expect(has(foes(b)[0]!, 'grit')).toBe(true);
    expect(all(ev, 'mobskill')).toEqual([]);
  });

  it('쉬라고 한 턴에도 남은 사람은 스스로 친다', () => {
    const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['lostwarrior'], more: { bag: NONE } });
    const o = chooseOrders(b, [hero(b, 'rogue')], { warrior: does({ kind: 'rest' }) });
    expect(o.rogue!.cmd.kind).not.toBe('rest');
  });
});
