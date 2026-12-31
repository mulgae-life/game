import { describe, expect, it } from 'vitest';
import { foresee } from '../src/core/ai/foresee';
import { fangWorth, ideasOf } from '../src/core/ai/ideas';
import { look, output } from '../src/core/ai/view';
import { answerers, blockedBy, consulted, fangTick, forecast, FULL, has, living, questioned, riddleOf } from '../src/core/battle';
import { spiritFlag } from '../src/core/party';
import { makeRng } from '../src/core/rng';
import type { Battle, BattleEvent, ClassId, ComboId, MobId, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { ARTS, SPIRITS } from '../src/data/classes';
import type { RiddleId } from '../src/data/kings';
import { KING_IDS, MOBS, numbTo } from '../src/data/mobs';
import { COMBOS, SKILLS, STANCE_IDS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { TRAITS } from '../src/data/traits';
import { advice } from '../src/ui/advice';
import { all, blow, cast, court, damage, does, fell, foe, foes, forms, frail, freeze, hardy, hero, hit, marks, near, PARTY, prey, quick, REST, rule, said, stage, still, sum, tough, turn, used, will } from './kit';

describe('문제 내는 뱀', () => {
  const d = rule('riddlesnake', 'riddle');
  const IDS = d.quiz.map((q) => q.id);
  type Orders = Partial<Record<ClassId, Order>>;
  const open = (heroes: ClassId[] = PARTY, seed = 7): Battle => {
    const b = hardy(court('riddlesnake', heroes));
    b.rng = makeRng(seed);
    b.bag.meat = 999;
    const slots: Partial<Record<ClassId, SkillId[]>> = { mage: ['fire', 'frost', 'thunder'], taoist: ['heal'] };
    for (const u of living(b, 'ally')) u.slots = [...(slots[u.cls!] ?? [])];
    return b;
  };
  /** 보통 자세로 서 있을 때 전사에게 맞는 만큼 */
  const ache = (b: Battle): number => blow(b, hero(b, 'warrior'), { ...foe(b), stance: 'normal' }, 'normal');
  const bites = (b: Battle, ev: BattleEvent[]): string[] => all(ev, 'melee').flatMap((e) => (e.uid === foe(b).uid ? [e.target] : []));
  /** 지금 낸 문제를 이것으로 바꾼다 */
  const ask = (b: Battle, id: RiddleId): Battle => {
    Object.assign(foe(b).mem, { riddle: IDS.indexOf(id), phrase: 0, again: 0, missed: 0, asked: b.round });
    return b;
  };
  const asked = (b: Battle): ReturnType<typeof riddleOf> => riddleOf(b, foe(b), d);
  /** 어느 문제의 답도 되지 않는 일. 모두 이러면 자세만은 같다 */
  const eat = (cls: ClassId, stance: StanceId = 'normal'): Order => does({ kind: 'item', item: 'meat', target: cls }, stance);
  /** 적히지 않은 사람은 고기를 먹고, 뱀은 가만히 있는다 */
  const go = (b: Battle, orders: Orders = {}): BattleEvent[] => {
    freeze(b);
    return turn(b, { ...Object.fromEntries(PARTY.map((c) => [c, eat(c)])), ...orders });
  };
  const right = (ev: BattleEvent[]): boolean => all(ev, 'gauge').some((e) => e.up);
  const pair = (combo: ComboId, b: Battle): Orders => {
    b.momentum = FULL;
    const [by, mate] = COMBOS[combo].pair;
    return { [by]: does({ kind: 'combo', combo, mate, target: foe(b).uid }) };
  };
  const magic = (b: Battle, cls: ClassId, skill: SkillId): Orders => ({ [cls]: cast(hero(b, cls), skill, SKILLS[skill].target === 'ally' ? hero(b, cls) : foe(b)) });
  /** 이 문제를 낸 턴에 이렇게 나서면 맞힌 것인지 */
  const tries = (id: RiddleId, act: (b: Battle) => Orders, heroes = PARTY): boolean => right(((b) => go(b, act(b)))(ask(open(heroes), id)));

  // ───────── 답이 되는 일 ─────────

  it('한 사람이라도 쉬면 쉬기의 답이고, 아무도 쉬지 않으면 답이 아니다', () => {
    expect(PARTY.map((c) => tries('rest', () => ({ [c]: REST })))).toEqual([true, true, true, true]);
    expect([tries('rest', () => ({})), tries('rest', (b) => ({ warrior: hit(foe(b), 'counter') }))]).toEqual([false, false]);
  });

  it('굳거나 홀려서 가만히 있는 것은 쉰 것이 아니다', () => {
    for (const s of ['stun', 'charm'] as const) {
      const lost = (b: Battle): Orders => {
        hero(b, 'warrior').status[s] = 3;
        return { warrior: REST };
      };
      expect(tries('rest', lost), s).toBe(false);
    }
  });

  it('자세를 묻는 문제는 무엇을 하든 한 사람이 그 자세로 서 있으면 답이다', () => {
    for (const id of ['guard', 'counter', 'first'] as const) {
      const doing: ((b: Battle) => Order)[] = [(b) => hit(foe(b), id), () => does({ kind: 'rest' }, id), () => eat('mage', id), (b) => cast(hero(b, 'mage'), 'fire', foe(b), 1, id)];
      expect(doing.map((f) => tries(id, (b) => ({ mage: f(b) }))), id).toEqual([true, true, true, true]);
      for (const other of STANCE_IDS.filter((s) => s !== id)) expect(tries(id, (b) => ({ mage: hit(foe(b), other) })), `${id}, ${other}`).toBe(false);
    }
  });

  it('굳거나 홀리거나 겁먹은 사람에게 시킨 자세는 답이 아니다', () => {
    for (const id of ['guard', 'counter', 'first'] as const) {
      for (const s of ['stun', 'charm', 'fear'] as const) {
        const lost = (b: Battle): Orders => {
          hero(b, 'warrior').status[s] = 3;
          return { warrior: eat('warrior', id) };
        };
        expect(tries(id, lost), `${id}, ${s}`).toBe(false);
      }
    }
  });

  it('체력을 채우는 기술이 회복의 답이고, 물건과 합격기와 재주로 나은 것은 아니다', () => {
    const cures = (Object.keys(SKILLS) as SkillId[]).filter((id) => SKILLS[id].mend);
    expect(cures.map((id) => tries('heal', (b) => magic(b, 'taoist', id)))).toEqual(cures.map(() => true));
    expect(tries('heal', () => ({}))).toBe(false);
    expect((['bulwark', 'lifeline'] as const).map((id) => tries('heal', (b) => pair(id, b)))).toEqual([false, false]);
    const cared = (b: Battle): Orders => {
      hero(b, 'taoist').arts.push('care');
      hero(b, 'mage').hp = 10;
      return {};
    };
    expect(tries('heal', cared)).toBe(false);
  });

  it('그 속성으로 때리는 기술과 합격기만 불, 얼음, 번개의 답이다', () => {
    const by: Record<'fire' | 'ice' | 'bolt', [ClassId, SkillId][]> = {
      fire: [['mage', 'fire'], ['mage', 'hell'], ['mage', 'ember'], ['mage', 'meteor']],
      ice: [['mage', 'frost']],
      bolt: [['mage', 'thunder'], ['taoist', 'judge']],
    };
    const duo: Record<'fire' | 'ice' | 'bolt', ComboId[]> = { fire: ['flamesword', 'firedance'], ice: [], bolt: ['stormcall'] };
    const spells = Object.values(by).flat();
    for (const id of ['fire', 'ice', 'bolt'] as const) {
      for (const [cls, skill] of spells) expect(tries(id, (b) => magic(b, cls, skill)), `${id}, ${skill}`).toBe(by[id].some(([, s]) => s === skill));
      for (const combo of Object.values(duo).flat()) expect(tries(id, (b) => pair(combo, b)), `${id}, ${combo}`).toBe(duo[id].includes(combo));
      expect(tries(id, (b) => ({ warrior: hit(foe(b)) })), id).toBe(false);
    }
  });

  it('묶기만 하고 때리지 않는 마비는 번개의 답이 아니다', () => {
    expect(tries('bolt', (b) => magic(b, 'mage', 'shock'))).toBe(false);
  });

  it('별똥별은 부른 턴에 불의 답이고, 떨어지는 턴에는 아니다', () => {
    const b = ask(open(), 'fire');
    expect(right(go(b, magic(b, 'mage', 'meteor')))).toBe(true);
    ask(b, 'fire');
    const ev = go(b);
    expect([damage(ev, foe(b), 'skill').length, right(ev)]).toEqual([1, false]);
  });

  it('막혀서 그냥 친 기술은 하려던 기술의 답이 아니다', () => {
    const jam = (cls: ClassId, skill: SkillId) => (b: Battle): Orders => {
      hero(b, cls).cooldown[skill] = 3;
      return magic(b, cls, skill);
    };
    expect([tries('ice', jam('mage', 'frost')), tries('heal', jam('taoist', 'heal')), tries('solo', jam('taoist', 'heal'))]).toEqual([false, false, true]);
  });

  it('치러 나선 사람이 꼭 하나면 한 사람만 치기의 답이다', () => {
    const one = (b: Battle): Orders => ({ warrior: hit(foe(b)) });
    const cases: [string, boolean, (b: Battle) => Orders][] = [
      ['기본 공격 하나', true, one],
      ['기술 하나', true, (b) => magic(b, 'mage', 'fire')],
      ['아무도 안 침', false, () => ({})],
      ['둘이 침', false, (b) => ({ ...one(b), rogue: hit(foe(b)) })],
      ['때리는 합격기', false, (b) => pair('cross', b)],
      ['막는 합격기', false, (b) => pair('bulwark', b)],
      ['막는 합격기와 하나', true, (b) => ({ ...pair('lifeline', b), warrior: hit(foe(b)) })],
      ['별을 부른 사람과 하나', true, (b) => ({ ...one(b), ...magic(b, 'mage', 'meteor') })],
      ['별만 부름', false, (b) => magic(b, 'mage', 'meteor')],
      ['반격으로 기다린 사람과 하나', true, (b) => ({ ...one(b), rogue: hit(foe(b), 'counter') })],
      ['때리지 않는 기술과 하나', true, (b) => ({ ...one(b), ...magic(b, 'taoist', 'curse'), ...magic(b, 'mage', 'shock') })],
    ];
    for (const [name, want, act] of cases) expect(tries('solo', act), name).toBe(want);
  });

  it('빗나간 한 사람도 치러 나선 것이다', () => {
    const b = ask(open(), 'solo');
    foe(b).evade = 1;
    const ev = go(b, { warrior: hit(foe(b)) });
    expect([damage(ev, foe(b)), right(ev)]).toEqual([[], true]);
  });

  it('되받아친 것과 떨어진 별과 홀려서 동료를 친 것은 나선 것으로 세지 않는다', () => {
    const b = ask(open(), 'solo');
    go(b, magic(b, 'mage', 'meteor'));
    for (const sole of [true, false]) {
      ask(b, 'solo');
      Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack' } });
      hero(b, 'taoist').status.charm = 3;
      b.pending = [{ from: 'mage', skill: 'meteor', round: b.round, base: 100 }];
      const ev = turn(b, { warrior: hit(foe(b), 'counter'), rogue: sole ? hit(foe(b), 'counter') : hit(foe(b)), mage: eat('mage'), taoist: REST });
      expect([damage(ev, foe(b), 'skill').length, right(ev)]).toEqual([1, !sole]);
    }
  });

  it('모두가 같은 자세면 어느 자세든 답이고, 한 사람이라도 다르면 아니다', () => {
    for (const s of STANCE_IDS) {
      const same = Object.fromEntries(PARTY.map((c) => [c, eat(c, s)]));
      expect(tries('alike', () => same), s).toBe(true);
      expect(tries('alike', () => ({ ...same, rogue: eat('rogue', s === 'guard' ? 'first' : 'guard') })), s).toBe(false);
    }
  });

  // ───────── 도장과 벌 ─────────

  it('맞히면 도장이 하나 찍히고 다음 한 턴만 더 아프게 맞는다', () => {
    const b = open();
    const u = foe(b);
    const plain = ache(b);
    const ev = go(ask(b, 'rest'), { mage: REST });
    expect([u.mem.gauge, used(ev, u), ache(b) / plain]).toEqual([1, [d.seal], d.soft]);
    // 그 턴이 끝날 때 떨어지는 것까지 더 아프다
    b.pending = [{ from: 'mage', skill: 'meteor', round: b.round, base: 1_000 }];
    const falls = damage(go(ask(b, 'rest')), u, 'skill')[0]!;
    b.pending = [{ from: 'mage', skill: 'meteor', round: b.round, base: 1_000 }];
    const later = damage(go(ask(b, 'rest')), u, 'skill')[0]!;
    expect(near(falls / later, d.soft)).toBe(true);
    expect(ache(b)).toBe(plain);
  });

  it('도장이 다 모이면 더 아프게 맞는 것 없이 무너지고, 일어나면 처음부터 다시 모은다', () => {
    const b = open();
    const u = foe(b);
    const plain = ache(b);
    for (let i = 1; i < d.marks; i++) {
      const ev = go(ask(b, 'rest'), { mage: REST });
      expect([u.mem.gauge, forms(ev, u)], `${i}개`).toEqual([i, []]);
    }
    expect(forms(go(ask(b, 'rest'), { mage: REST }), u)).toEqual([1]);
    for (let i = 0; i < d.falls; i++) {
      expect([u.form, u.tell?.text, asked(b), ache(b) / plain], `${i + 1}턴`).toEqual([1, d.down, null, STATUSES.broken.takes]);
      const ev = turn(b, { warrior: REST, rogue: hit(u, 'guard') });
      expect([right(ev), prey(ev, u), forms(ev, u)], `${i + 1}턴`).toEqual([false, [], i === d.falls - 1 ? [0] : []]);
    }
    expect([u.mem.gauge, asked(b)?.again, has(u, 'broken'), ache(b)]).toEqual([0, false, false, plain]);
  });

  it('못 맞혀도 모은 도장은 그대로다', () => {
    const b = open();
    go(ask(b, 'rest'), { mage: REST });
    const ev = go(ask(b, 'rest'));
    expect([foe(b).mem.gauge, all(ev, 'gauge')]).toEqual([1, []]);
  });

  it('못 맞힌 다음 턴에만 한 번 더 문다', () => {
    const b = open();
    const u = foe(b);
    const count = (orders: Orders): number => {
      ask(b, 'rest');
      Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
      return bites(b, turn(b, { ...Object.fromEntries(PARTY.map((c) => [c, eat(c)])), ...orders })).length;
    };
    const wrong = {};
    const good = { mage: REST };
    expect([wrong, wrong, good, wrong, good, good].map(count)).toEqual([1, 2, 2, 1, 2, 1]);
  });

  it('덤으로 무는 것도 호령한 사람에게 가고, 무적이면 다치지 않는다', () => {
    const b = open();
    const u = foe(b);
    const bitten = (orders: Orders): BattleEvent[] => {
      go(ask(b, 'rest'));
      Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
      return turn(b, orders);
    };
    const roar = bitten({ warrior: cast(hero(b, 'warrior'), 'roar') });
    expect(bites(b, roar)).toEqual(['warrior', 'warrior']);
    const shield = bitten({ taoist: cast(hero(b, 'taoist'), 'vajra') });
    expect([all(shield, 'block').length, PARTY.flatMap((c) => damage(shield, hero(b, c)))]).toEqual([2, []]);
  });

  it('덤으로 물 턴에 마비되면 물지 못하고, 그 턴에 맞히면 다음으로 미뤄지지 않는다', () => {
    const b = open();
    const u = foe(b);
    quick(hero(b, 'mage'));
    go(ask(b, 'rest'));
    ask(b, 'rest');
    const ev = go(b, { mage: cast(hero(b, 'mage'), 'shock', u), taoist: REST });
    expect([marks(ev, 'stun'), bites(b, ev), right(ev)]).toEqual([[u.uid], [], true]);
    expect(bites(b, go(b))).toEqual([]);
  });

  // ───────── 문제를 내는 법 ─────────

  it('못 맞히면 같은 글로 도움말과 함께 다시 묻고, 두 번째도 못 맞히면 새 문제를 낸다', () => {
    const asks = new Set<string>();
    for (const [i, { id, hint }] of d.quiz.entries()) {
      const b = open(PARTY, 11 + i);
      ask(b, id);
      foe(b).mem.phrase = i % 2;
      const was = asked(b)!.ask;
      // 어느 문제의 답도 되지 않게 한 사람만 맹공으로 먹는다
      const wrong = { rogue: eat('rogue', 'assault') };
      expect(right(go(b, wrong)), id).toBe(false);
      const [u, again] = [foe(b), asked(b)!];
      expect([again.id, again.ask, again.again, advice(b, hero(b, 'warrior'), false)?.includes(hint)], id).toEqual([id, was, true, true]);
      expect(u.tell).not.toBeNull();
      expect(right(go(b, wrong)), id).toBe(false);
      expect([asked(b)!.again, asked(b)!.id === id, advice(b, hero(b, 'warrior'), false)?.includes(hint) ?? false], id).toEqual([false, false, false]);
      asks.add(was);
    }
    expect(asks.size).toBe(d.quiz.length);
  });

  it('두 번째로 물은 것을 맞히면 새 문제를 처음부터 낸다', () => {
    const b = open();
    go(ask(b, 'rest'));
    expect(right(go(b, { mage: REST }))).toBe(true);
    expect([asked(b)!.id === 'rest', asked(b)!.again]).toEqual([false, false]);
  });

  it('머리 위에 문제를 낸다고 뜨고, 덤으로 물 턴에는 그것부터 알린다', () => {
    const b = open();
    const u = foe(b);
    go(ask(b, 'rest'), { mage: REST });
    expect([u.tell?.text, u.tell?.tone]).toEqual([d.says.fresh, 'info']);
    go(ask(b, 'rest'));
    expect(u.tell?.tone).toBe('warn');
  });

  it('다른 문제를 낼 수 있으면 같은 문제를 잇달아 내지 않는다', () => {
    for (let seed = 1; seed <= 40; seed++) {
      const b = open(PARTY, seed);
      const id = IDS[seed % IDS.length]!;
      // 이미 두 번째로 물은 것이라 다시 내지 않는다
      foe(ask(b, id)).mem.again = 1;
      go(b, { rogue: eat('rogue', 'assault') });
      expect(asked(b)!.id === id, `씨앗 ${seed}, ${id}`).toBe(false);
    }
  });

  /** 이 형편에서 씨앗을 바꿔 가며 낸 문제를 모두 모은다 */
  const heard = (heroes: ClassId[], ready: (b: Battle) => void): string[] => {
    const seen = new Set<string>();
    for (let seed = 1; seed <= 90; seed++) {
      const b = open(heroes, seed);
      ask(b, IDS[seed % IDS.length]!);
      // 다시 내는 것이 섞이지 않게 이미 두 번째로 물은 것으로 둔다
      foe(b).mem.again = 1;
      ready(b);
      go(b);
      const q = asked(b);
      seen.add(q ? q.id : '없음');
    }
    return [...seen].sort();
  };
  const POSES: RiddleId[] = ['guard', 'counter', 'first'];
  const sorted = (...ids: string[]): string[] => [...ids].sort();

  it('답할 수 있는 사람이 있는 문제는 모두 나온다', () => {
    expect(heard(PARTY, () => {})).toEqual(sorted(...IDS));
  });

  it('쓸 기술이 없으면 회복과 속성은 묻지 않는다', () => {
    const plain = sorted('rest', ...POSES, 'solo', 'alike');
    const each = (f: (u: Unit) => void) => (b: Battle): void => living(b, 'ally').forEach(f);
    expect(heard(PARTY, each((u) => (u.slots = []))), '끼우지 않음').toEqual(plain);
    expect(heard(PARTY, each((u) => (u.mp = 0))), '마력 없음').toEqual(plain);
    expect(heard(PARTY, each((u) => (u.cooldown = { fire: 5, frost: 5, thunder: 5, heal: 5 }))), '식는 중').toEqual(plain);
    expect(heard(PARTY, each((u) => (u.status.sealed = 5))), '봉인').toEqual(plain);
    expect(heard(['warrior', 'rogue'], () => {}), '배운 사람 없음').toEqual(plain);
  });

  it('혼자 남으면 여럿이 함께 답할 것을 묻지 않는다', () => {
    expect(heard(['warrior'], () => {})).toEqual(sorted('rest', ...POSES));
    const fallen = (b: Battle): void => void Object.assign(hero(b, 'mage'), { hp: 0 });
    expect(heard(['warrior', 'mage'], fallen)).toEqual(sorted('rest', ...POSES));
  });

  it('굳거나 홀린 사람만 할 수 있는 것과, 그 사람까지 자세를 맞출 것은 묻지 않는다', () => {
    for (const s of ['stun', 'charm'] as const) {
      expect(heard(PARTY, (b) => void (hero(b, 'taoist').status[s] = 5)), s).toEqual(sorted('rest', ...POSES, 'solo', 'fire', 'ice', 'bolt'));
    }
  });

  it('모두 겁먹었으면 자세를 묻지 않는다', () => {
    expect(heard(['warrior', 'rogue'], (b) => living(b, 'ally').forEach((u) => (u.status.fear = 5)))).toEqual(sorted('rest', 'solo'));
  });

  it('아무도 답할 수 없으면 묻지 않고, 그 턴은 맞힌 것도 틀린 것도 아니다', () => {
    const b = open(['warrior', 'mage']);
    for (const u of living(b, 'ally')) u.status.stun = 3;
    const u = foe(b);
    go(b);
    expect([asked(b), u.tell, advice(b, hero(b, 'warrior'), false)]).toEqual([null, null, null]);
    const { gauge } = u.mem;
    const ev = go(b);
    expect([u.mem.gauge, used(ev, u), all(ev, 'log').filter((e) => e.text.includes('답이 아니다'))]).toEqual([gauge, [], []]);
  });

  it('문제가 끊긴 턴이 끼어도 더 아프게 맞는 것은 한 턴뿐이다', () => {
    const b = open(['warrior', 'mage']);
    const plain = ache(b);
    // 졸린 채로 쉬어 답을 맞히고 둘 다 잠든다. 다음 턴에는 물을 사람이 없다
    for (const x of living(b, 'ally')) x.status.drowsy = 2;
    go(ask(b, 'rest'), { warrior: REST, mage: REST });
    expect([foe(b).mem.gauge, asked(b), ache(b) / plain]).toEqual([1, null, d.soft]);
    go(b);
    expect(ache(b)).toBe(plain);
  });

  it('문제가 끊긴 턴이 끼어도 못 맞힌 벌로 더 무는 것은 한 번뿐이다', () => {
    const b = open(['warrior', 'mage']);
    // 졸린 채로 쉬어 답을 못 맞히고 둘 다 잠든다
    for (const x of living(b, 'ally')) x.status.drowsy = 2;
    go(ask(b, 'guard'), { warrior: REST, mage: REST });
    expect(asked(b)).toBeNull();
    expect(bites(b, go(b))).toHaveLength(1);
    expect(bites(b, go(b))).toEqual([]);
  });

  it('다시 물을 문제에 답할 사람이 없어졌으면 새 문제로 바꾼다', () => {
    for (let seed = 1; seed <= 8; seed++) {
      const b = open(PARTY, seed);
      hero(b, 'mage').slots = ['frost'];
      hero(b, 'mage').cooldown.frost = 4;
      go(ask(b, 'ice'));
      expect([asked(b)!.id === 'ice', asked(b)!.again], `씨앗 ${seed}`).toEqual([false, false]);
    }
  });

  it('답할 수 있다고 한 사람이 그 일을 하면 맞는다', () => {
    const POSE: Partial<Record<RiddleId, StanceId>> = { guard: 'guard', counter: 'counter', first: 'first' };
    const seen = new Set<RiddleId>();
    for (let seed = 1; seed <= 90; seed++) {
      const b = open(PARTY, seed);
      // 사람마다 다른 까닭으로 못 하는 것이 있다
      if (seed % 2 === 0) hero(b, 'warrior').status.fear = 5;
      if (seed % 3 === 0) hero(b, 'rogue').status.stun = 5;
      if (seed % 4 === 0) hero(b, 'mage').mp = 0;
      go(b, { rogue: eat('rogue', 'assault') });
      const q = asked(b)!;
      const who = answerers(b, q.id);
      expect(who.length, `씨앗 ${seed}, ${q.id}`).toBeGreaterThan(0);
      seen.add(q.id);
      for (const x of who) {
        const now = structuredClone(b);
        const me = hero(now, x.cls!);
        const wants = (id: SkillId): boolean => (q.id === 'heal' ? SKILLS[id].mend !== undefined : SKILLS[id].blow?.elem === q.id) && blockedBy(now, me, id) === null;
        const skill = me.slots.find(wants);
        const o = q.id === 'rest' ? REST : POSE[q.id] ? eat(x.cls!, POSE[q.id]) : q.id === 'solo' ? hit(foe(now)) : q.id === 'alike' ? eat(x.cls!) : cast(me, skill!, q.id === 'heal' ? me : foe(now));
        expect(right(go(now, { [x.cls!]: o })), `씨앗 ${seed}, ${q.id}, ${x.cls}`).toBe(true);
      }
    }
    expect(sorted(...seen)).toEqual(sorted(...IDS));
  });

  // ───────── 겹치는 때 ─────────

  it('턴 도중에 일으킨 사람은 아무 자세도 잡지 못했으므로, 나머지가 모두 같은 자세면 답이다', () => {
    const b = open();
    hero(b, 'rogue').hp = 0;
    go(b);
    ask(b, 'alike');
    const ev = go(b, { warrior: eat('warrior', 'guard'), mage: eat('mage', 'guard'), taoist: cast(hero(b, 'taoist'), 'revive', hero(b, 'rogue'), 1, 'guard') });
    expect([all(ev, 'revive').map((e) => e.uid), right(ev)]).toEqual([['rogue'], true]);
  });

  it('수비 자세를 잡은 채 쓰러졌다가 그 턴에 일어난 사람도 세지 않는다', () => {
    const b = open();
    const [u, r, t] = [foe(b), frail(hero(b, 'rogue')), hero(b, 'taoist')];
    freeze(ask(b, 'alike'));
    r.status.marked = 3;
    t.spd = 1;
    Object.assign(u, { atk: 5000, spd: 9999, stance: 'normal', plan: { kind: 'attack', target: 'rogue' } });
    const ev = turn(b, { warrior: eat('warrior', 'guard'), rogue: eat('rogue', 'guard'), mage: eat('mage', 'guard'), taoist: cast(t, 'revive', r, 1, 'guard') });
    expect([all(ev, 'down').map((e) => e.uid), all(ev, 'revive').map((e) => e.uid), right(ev)]).toEqual([['rogue'], ['rogue'], true]);
  });

  it('뱀이 마비된 턴에도 낸 문제의 답은 그대로 듣는다', () => {
    const b = open();
    const u = foe(b);
    quick(hero(b, 'mage'));
    const ev = go(ask(b, 'rest'), { mage: cast(hero(b, 'mage'), 'shock', u), warrior: REST });
    expect([marks(ev, 'stun'), u.mem.gauge]).toEqual([[u.uid], 1]);
    expect(asked(b)).not.toBeNull();
  });

  it('천벌로 무너진 턴에 마지막 도장이 찍혀도 정한 턴만 무너져 있다', () => {
    const b = open();
    const u = foe(b);
    u.mem.gauge = d.marks - 1;
    const ev = go(ask(b, 'bolt'), { taoist: cast(hero(b, 'taoist'), 'judge', u) });
    expect([marks(ev, 'broken').length, forms(ev, u)]).toEqual([2, [1]]);
    for (let i = 0; i < d.falls; i++) {
      expect([u.form, has(u, 'broken')], `${i + 1}턴`).toEqual([1, true]);
      go(b);
    }
    expect([u.form, has(u, 'broken'), asked(b) !== null]).toEqual([0, false, true]);
  });

  it('우리가 모두 쓰러진 턴에는 답을 가리지 않는다', () => {
    const b = open(['warrior', 'mage']);
    const u = foe(b);
    for (const x of living(b, 'ally')) Object.assign(x, { hp: 1, maxHp: 1 });
    Object.assign(u, { atk: 100_000, spd: 0, stance: 'normal', plan: { kind: 'skill', skill: 'sleeptale' } });
    const ev = turn(ask(b, 'rest'), {});
    expect([b.over, right(ev), said(ev).includes('답이 아니다')]).toEqual(['lose', false, false]);
  });

  it('뱀이 쓰러진 턴에는 도장을 찍지 않는다', () => {
    const b = ask(open(), 'solo');
    const ev = go(b, { warrior: hit(frail(foe(b))) });
    expect([b.over, right(ev), used(ev, foe(b))]).toEqual(['win', false, []]);
  });

  // ───────── 지휘를 껐을 때 ─────────

  it('이끄는 사람이 답할 수 있으면 묻지 않고, 없으면 답할 사람에게 묻는다', () => {
    const b = open();
    for (const u of living(b, 'ally')) u.slots = u.cls === 'mage' ? ['fire'] : u.cls === 'taoist' ? ['heal', 'judge'] : [];
    const whom = (id: RiddleId, lead: ClassId): string[] => consulted(ask(b, id), lead);
    expect([whom('fire', 'mage'), whom('fire', 'warrior'), whom('heal', 'mage'), whom('bolt', 'mage'), whom('rest', 'warrior'), whom('guard', 'rogue')]).toEqual([[], ['mage'], ['taoist'], ['taoist'], [], []]);
    hero(b, 'warrior').status.stun = 3;
    expect(whom('rest', 'warrior')).toEqual(['rogue', 'mage', 'taoist']);
  });

  it('혼자서는 답할 수 없는 문제면 이끄는 사람까지 모두에게 묻는다', () => {
    const b = open();
    expect([consulted(ask(b, 'solo'), 'warrior'), consulted(ask(b, 'alike'), 'warrior')]).toEqual([PARTY, PARTY]);
    hero(b, 'mage').status.stun = 3;
    expect(consulted(ask(b, 'solo'), 'warrior')).toEqual(['warrior', 'rogue', 'taoist']);
  });

  it('화면이 물어볼 사람에는 씨름에 붙잡힌 사람도 든다', () => {
    const b = open();
    expect(questioned(ask(b, 'solo'), 'warrior')).toEqual(PARTY);
    const w = stage({ heroes: PARTY, mobs: ['dokkaebi'], boss: 'dokkaebi' });
    will(foe(w), 'wrestle', 'rogue');
    expect(questioned(w, 'warrior')).toEqual(['rogue']);
  });

  it('낸 문제가 없으면 아무에게도 묻지 않는다', () => {
    const b = open();
    foe(b).mem.gauge = d.marks - 1;
    go(ask(b, 'rest'), { mage: REST });
    expect(consulted(b, 'warrior')).toEqual([]);
    for (const id of KING_IDS.filter((k) => MOBS[k].rule?.kind !== 'riddle')) expect(consulted(court(id), 'warrior'), id).toEqual([]);
  });
});

describe('덧나는 이빨', () => {
  const { turns } = ARTS.snakebite;
  const FLAGS = [spiritFlag('snakebite')];
  const DUMMY: MobId = 'silkpython';
  const open = (mobs: MobId[] = [DUMMY], heroes: ClassId[] = ['rogue'], flags = FLAGS, seed = 7): Battle => {
    const b = hardy(tough(stage({ heroes, mobs, seed, more: { flags } })));
    b.bag.meat = 99;
    return b;
  };
  const poisoned = (u: Unit, tick = 1_000, left = 9): Unit => Object.assign(u, { status: { ...u.status, poison: left }, sting: { ...u.sting, poison: tick } });
  /** 도적의 차례에 들은 독과, 턴이 끝날 때 들은 독 */
  const doses = (ev: BattleEvent[], u: Unit): { now: number[]; late: number[] } => {
    const cut = ev.findLastIndex((e) => e.t === 'melee' || e.t === 'skill' || e.t === 'combo');
    const list = ev.flatMap((e, i) => (e.t === 'damage' && e.uid === u.uid && e.kind === 'poison' ? [{ i, n: e.amount }] : []));
    // 치고 난 뒤 돌아오는 마력이 도적의 차례를 닫는다
    const close = ev.findIndex((e, i) => i > cut && e.t === 'mp');
    return { now: list.filter((x) => x.i < close).map((x) => x.n), late: list.filter((x) => x.i > close).map((x) => x.n) };
  };
  /** 마력이 덜 차 있어야 치고 나서 마력이 돌아온다 */
  const thirsty = (b: Battle): Battle => {
    hero(b, 'rogue').mp = 0;
    return b;
  };

  it('되받아치려고 기다릴 때가 아니면 어느 자세의 기본 공격이든 중독시킨다', () => {
    for (const s of STANCE_IDS) {
      const b = open();
      still(b, { rogue: hit(foe(b), s) });
      expect(has(foe(b), 'poison'), s).toBe(s !== 'counter');
    }
  });

  it('두 번 치다가 첫 적이 쓰러져 다른 적을 치면, 그 적도 중독시킨다', () => {
    const b = open([DUMMY, DUMMY]);
    const [one, two] = foes(b) as [Unit, Unit];
    hero(b, 'rogue').status.double = 2;
    one.hp = 1;
    still(b, { rogue: hit(one) });
    expect([one.hp, two.hp < two.maxHp, has(two, 'poison')]).toEqual([0, true, true]);
  });

  it('기운을 받지 않았거나 도적이 아니면 중독시키지 않는다', () => {
    const plain = open([DUMMY], ['rogue'], []);
    still(plain, { rogue: hit(foe(plain), 'assault') });
    const others = open([DUMMY], ['warrior', 'mage', 'taoist']);
    still(others, { warrior: hit(foe(others), 'assault'), mage: hit(foe(others), 'assault'), taoist: hit(foe(others), 'assault') });
    expect([has(foe(plain), 'poison'), has(foe(others), 'poison')]).toEqual([false, false]);
  });

  it('때리는 기술도 중독시키고, 맹공이면 전부터 걸려 있던 독을 한 번 더 듣게 한다', () => {
    for (const id of ['backstab', 'hide', 'dance', 'vital', 'venom', 'phantom'] as const) {
      for (const sick of [false, true]) for (const s of ['normal', 'assault'] as const) {
        const b = open();
        if (sick) poisoned(foe(b));
        const ev = still(b, { rogue: cast(hero(b, 'rogue'), id, foe(b), 1, s) });
        expect(damage(ev, foe(b), 'poison').length, `${id}, ${sick}, ${s}`).toBe(sick && s === 'assault' ? 2 : 1);
      }
    }
  });

  it('합격기는 중독시키지 않는다', () => {
    const b = open([DUMMY], ['warrior', 'rogue']);
    b.momentum = FULL;
    still(b, { rogue: does({ kind: 'combo', combo: 'cross', mate: 'warrior', target: foe(b).uid }, 'assault'), warrior: hit(foe(b), 'assault') });
    expect(has(foe(b), 'poison')).toBe(false);
  });

  it('숨어 있다가 맹공으로 친 기본 공격도 중독시킨다', () => {
    const b = open();
    hero(b, 'rogue').status.hide = 3;
    still(b, { rogue: hit(foe(b), 'assault') });
    expect(has(foe(b), 'poison')).toBe(true);
  });

  it('되받아친 것과 홀려서 동료를 친 것은 중독시키지 않는다', () => {
    const b = open();
    Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack' } });
    const ev = turn(b, { rogue: hit(foe(b), 'counter') });
    expect([damage(ev, foe(b)).length > 0, has(foe(b), 'poison')]).toEqual([true, false]);
    let struck = 0;
    for (let seed = 1; seed <= 12; seed++) {
      const c = open([DUMMY], ['warrior', 'rogue'], FLAGS, seed);
      hero(c, 'rogue').status.charm = 3;
      struck += damage(still(c, { rogue: hit(foe(c), 'assault') }), hero(c, 'warrior')).length;
      expect(has(hero(c, 'warrior'), 'poison'), `씨앗 ${seed}`).toBe(false);
    }
    expect(struck).toBeGreaterThan(0);
  });

  it('설명에 적힌 턴만큼 독이 듣는다', () => {
    const b = open();
    const u = foe(b);
    let n = damage(still(b, { rogue: hit(u, 'assault') }), u, 'poison').length;
    for (let i = 0; i < 9; i++) n += damage(still(b), u, 'poison').length;
    expect(`${n}턴`).toBe(/\d+턴/.exec(SPIRITS.snakebite.desc)![0]);
  });

  it('처음 중독시킨 한 대에는 독이 더 듣지 않는다', () => {
    const b = thirsty(open());
    const { now, late } = doses(still(b, { rogue: hit(foe(b), 'assault') }), foe(b));
    expect([now, late.length]).toEqual([[], 1]);
  });

  it('독은 턴마다 공격력의 정해진 몫이다', () => {
    const b = open();
    const [r, u] = [hero(b, 'rogue'), foe(b)];
    r.power = 0;
    still(b, { rogue: hit(u) });
    expect(u.sting.poison).toBe(Math.round(r.atk * ARTS.snakebite.by));
  });

  it('더 센 독이 묻어 있으면 그 독이 남아 턴만 이어지고, 약한 독은 덮는다', () => {
    for (const order of [(b: Battle) => hit(foe(b)), (b: Battle) => cast(hero(b, 'rogue'), 'vital', foe(b))]) {
      const b = thirsty(open());
      hero(b, 'rogue').mp = 99;
      const u = poisoned(foe(b), 50_000, 2);
      const ev = still(b, { rogue: order(b) });
      expect([u.sting.poison, u.status.poison, damage(ev, u, 'poison')]).toEqual([50_000, turns, [50_000]]);
      const weak = open();
      const x = poisoned(foe(weak), 1, 9);
      still(weak, { rogue: order(weak) });
      expect([x.sting.poison! > 1, x.status.poison]).toEqual([true, 8]);
    }
  });

  it('이미 중독된 적이면 턴이 끝날 때와 같은 만큼 한 번 더 듣고, 남은 턴과 세기는 그대로다', () => {
    const b = thirsty(open());
    const u = poisoned(foe(b), 777, 5);
    u.status.curse = 9;
    const { now, late } = doses(still(b, { rogue: hit(u, 'assault') }), u);
    expect([now, late]).toEqual([late, [Math.round(777 * STATUSES.curse.takes)]]);
    // 턴이 끝나며 줄어든 하나뿐이다
    expect([u.status.poison, u.sting.poison]).toEqual([4, 777]);
  });

  it('여러 대를 이어 쳐도 한 명령에 한 번만 더 듣는다', () => {
    const { hits } = STATUSES.double;
    for (const [s, want] of [['echo', 2], ['double', hits]] as const) {
      const b = thirsty(open());
      const u = poisoned(foe(b));
      hero(b, 'rogue').status[s] = 3;
      const ev = still(b, { rogue: hit(u, 'assault') });
      expect([damage(ev, u, 'hit').length, doses(ev, u).now.length], s).toEqual([want, 1]);
    }
  });

  it('빗나가거나 막히면 중독시키지도, 더 듣게 하지도 않는다', () => {
    const cases: [string, (u: Unit) => void][] = [['빗나감', (u) => void (u.evade = 1)], ['무적', (u) => void (u.status.vajra = 3)]];
    for (const [name, spoil] of cases) {
      const clean = open();
      spoil(foe(clean));
      expect(marks(still(clean, { rogue: hit(foe(clean), 'assault') }), 'poison'), name).toEqual([]);
      const b = thirsty(open());
      spoil(poisoned(foe(b)));
      const ev = still(b, { rogue: hit(foe(b), 'assault') });
      expect(damage(ev, foe(b), 'poison').length, name).toBe(name === '무적' ? 0 : 1);
    }
  });

  it('껍질에 막힌 한 대도 중독시키고, 독은 껍질에 막히지 않는다', () => {
    const tick = (shell: number): number[] => {
      const b = open(['onion']);
      foe(b).mem.shell = shell;
      return damage(still(b, { rogue: hit(foe(b), 'assault') }), foe(b), 'poison');
    };
    expect(tick(TRAITS.peel.hits)).toHaveLength(1);
    expect(tick(TRAITS.peel.hits)).toEqual(tick(0));
  });

  it('첫 대가 빗나가고 다음 대가 맞았어도 예상 피해에 적은 독이 걸린다', () => {
    const b = open(['roe']);
    const u = foe(b);
    hero(b, 'rogue').status.echo = 3;
    const o = hit(u, 'assault');
    const bare = structuredClone(b);
    hero(bare, 'rogue').arts = [];
    const told = forecast(b, hero(b, 'rogue'), o)! > forecast(bare, hero(bare, 'rogue'), o)!;
    const ev = still(b, { rogue: o });
    expect(damage(ev, u, 'hit')).toHaveLength(1);
    expect(has(u, 'poison')).toBe(told);
  });

  it('독칼을 바르며 친 한 대도 예상 피해에 적은 만큼만 듣는다', () => {
    const b = thirsty(open());
    const [r, u] = [hero(b, 'rogue'), poisoned(foe(b), 50_000)];
    r.mp = r.maxMp;
    const o = cast(r, 'venom', u, 1, 'assault');
    const told = forecast(b, r, o)!;
    const ev = still(b, { rogue: o });
    const late = damage(ev, u, 'poison').at(-1)!;
    expect(near(sum(damage(ev, u)) - late, told)).toBe(true);
  });

  it('독에 약한 적에게는 그만큼 더, 강한 적에게는 덜 듣는다', () => {
    const picks = (Object.keys(MOBS) as MobId[]).filter((id) => MOBS[id].bane?.[0]?.venom !== undefined && !MOBS[id].rule && !MOBS[id].trait && !numbTo(id, 'poison'));
    const list = [picks.find((id) => MOBS[id].bane![0]!.venom! > 1), picks.find((id) => MOBS[id].bane![0]!.venom! < 1)].filter((x) => x !== undefined);
    expect(list.length).toBeGreaterThan(0);
    for (const id of list) {
      const b = thirsty(open([id]));
      const u = poisoned(foe(b), 1_000);
      expect(doses(still(b, { rogue: hit(u, 'assault') }), u).now, id).toEqual([Math.round(1_000 * MOBS[id].bane![0]!.venom!)]);
    }
  });

  it('독이 듣지 않는 적에게는 걸리지 않고 예상 피해에도 넣지 않는다', () => {
    const id = (Object.keys(MOBS) as MobId[]).find((m) => numbTo(m, 'poison') && !MOBS[m].rule && MOBS[m].row === 0)!;
    const [b, plain] = [open([id]), open([id], ['rogue'], [])];
    const told = [b, plain].map((x) => forecast(x, hero(x, 'rogue'), hit(foe(x), 'assault')));
    expect(told[0]).toBe(told[1]);
    const ev = still(b, { rogue: hit(foe(b), 'assault') });
    expect([marks(ev, 'poison'), damage(ev, foe(b), 'poison')]).toEqual([[], []]);
  });

  it('더 들은 독으로 쓰러뜨려도 여느 때처럼 경험과 돈을 얻는다', () => {
    const ends = (sick: boolean): Battle => {
      const b = open([DUMMY, DUMMY]);
      const u = foe(b);
      if (sick) {
        Object.assign(u, { hp: 90_000 });
        poisoned(u, 90_000);
      } else frail(u);
      const ev = still(b, { rogue: hit(u, 'assault') });
      expect([fell(ev, u), damage(ev, u, 'poison').length]).toEqual([true, sick ? 1 : 0]);
      return b;
    };
    const [dosed, cut] = [ends(true), ends(false)];
    expect([dosed.slain, dosed.downs]).toEqual([cut.slain, cut.downs]);
    expect([dosed.coins > 0, cut.coins > 0]).toEqual([true, true]);
  });

  it('번지는 독과 함께면 겹쳐 쌓인 만큼 더 듣고, 그 독에 쓰러지면 남은 적에게 옮는다', () => {
    const b = thirsty(open([DUMMY, DUMMY]));
    const [u, next] = [foe(b), foe(b, 1)];
    hero(b, 'rogue').arts.push('contagion');
    Object.assign(u, { hp: 90_000 });
    poisoned(u, 90_000);
    const ev = still(b, { rogue: hit(u, 'assault') });
    expect([fell(ev, u), marks(ev, 'poison'), next.sting.poison]).toEqual([true, [next.uid], 90_000]);
  });

  it('기다렸다가 되받아칠 때만 예상 피해에 독을 넣지 않는다', () => {
    const [b, plain] = [open(), open([DUMMY], ['rogue'], [])];
    for (const s of STANCE_IDS) {
      const [mine, bare] = [b, plain].map((x) => forecast(x, hero(x, 'rogue'), hit(foe(x), s))!) as [number, number];
      expect(mine > bare, s).toBe(s !== 'counter');
    }
  });

  it('예상 피해에 새로 걸 독과 더 들을 독과 이어질 독을 넣고, 뺀 값에는 그 자리에서 들어갈 것만 남긴다', () => {
    const skill = (id: SkillId) => (b: Battle, u: Unit, s: StanceId): Order => cast(hero(b, 'rogue'), id, u, 1, s);
    for (const [name, order] of [['공격', (_: Battle, u: Unit, s: StanceId) => hit(u, s)], ['월영보', skill('backstab')], ['급소베기', skill('vital')], ['신출귀몰', skill('phantom')]] as const) {
      for (const left of [0, 2, 9]) for (const s of ['normal', 'assault'] as const) {
        const b = open();
        const [r, u] = [hero(b, 'rogue'), foe(b)];
        if (left > 0) poisoned(u, 40_000, left);
        const o = order(b, u, s);
        const [told, now] = [forecast(b, r, o)!, forecast(b, r, o, true)!];
        let ev = still(b, { rogue: o });
        const close = ev.findLastIndex((e) => e.t === 'damage' && e.uid === u.uid && e.kind === 'poison');
        const at = sum(damage(ev.slice(0, close), u));
        let dealt = sum(damage(ev, u));
        for (let i = 0; i < 12; i++) dealt += sum(damage((ev = still(b)), u));
        // 치지 않았어도 마저 들었을 독은 뺀다
        expect(near(dealt - 40_000 * left, told, 0.08), `${name}, ${left}, ${s}`).toBe(true);
        expect(near(at, now, 0.08), `${name}, ${left}, ${s}`).toBe(true);
      }
    }
  });

  it('동료가 그려 보는 턴에도 같은 독이 묻고, 늦게 치는 사람의 몫까지 같다', () => {
    const orders: [string, (b: Battle, s: StanceId) => Order][] = [['공격', (b, s) => hit(foe(b), s)], ...(['vital', 'phantom'] as const).map((id): [string, (b: Battle, s: StanceId) => Order] => [id, (b, s) => cast(hero(b, 'rogue'), id, foe(b), 1, s)])];
    for (const [name, order] of orders) for (const s of ['normal', 'assault'] as const) for (const left of [0, 3]) for (const spd of [9_000, 1]) {
      const b = open([DUMMY], ['rogue', 'mage']);
      const [r, m, u] = [hero(b, 'rogue'), hero(b, 'mage'), foe(b)];
      Object.assign(r, { spd });
      Object.assign(m, { spd: 500 });
      if (left > 0) poisoned(u, 40_000, left);
      freeze(b);
      const mine = order(b, s);
      const { b: soon } = foresee(b, m, { rogue: mine }, REST);
      const ev = still(b, { rogue: mine });
      const told = foe(soon);
      const dealt = sum(damage(ev, u)) - damage(ev, u, 'poison').at(-1)!;
      const at = `${name}, ${s}, ${left}, ${spd}`;
      expect(near(told.maxHp - told.hp, dealt, 0.08), at).toBe(true);
      if (spd > 500) expect([told.sting.poison, told.status.poison! - 1], at).toEqual([u.sting.poison, u.status.poison]);
    }
  });

  it('동료는 턴마다 주는 피해에 이 독을 한 번만 더하고, 칼에 바른 독과 두 번 세지 않는다', () => {
    const rates = [FLAGS, []].map((flags) => {
      const b = open([DUMMY], ['rogue'], flags);
      return output(b, hero(b, 'rogue'));
    });
    const b = open();
    const [r, u] = [hero(b, 'rogue'), foe(b)];
    expect(rates[0]! - rates[1]!).toBeCloseTo(fangTick(r));
    const worth = (s: StanceId): number => {
      const v = look(b, r, {});
      return fangWorth(v, ideasOf(v, false).find((i) => i.cmd.kind === 'attack')!, s);
    };
    expect(worth('normal')).toBeGreaterThan(0);
    r.status.venom = 3;
    expect(worth('normal')).toBe(0);
    poisoned(u);
    expect([worth('normal'), worth('assault') > 0]).toEqual([0, true]);
  });
});
