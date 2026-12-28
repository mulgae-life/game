import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import { look } from '../src/core/ai/view';
import { assails, callersOf, forecast, has, living, planFoe, spentOn, veiled } from '../src/core/battle';
import { cloakOf } from '../src/core/battle/bosses/guises';
import { summon } from '../src/core/battle/state';
import { enterCave } from '../src/core/cave';
import { josa } from '../src/core/korean';
import { gearGain, rollGear } from '../src/core/loot';
import { makeRng } from '../src/core/rng';
import { regionOf, wearer } from '../src/core/run';
import type { Battle, KingId, MobId, SkillId } from '../src/core/types';
import { BESTIARY, BESTIARY_IDS } from '../src/data/bestiary';
import { CAVE, caveLevel } from '../src/data/cave';
import { REGIONS, REGION_IDS } from '../src/data/floors';
import { CHARMS } from '../src/data/gear';
import { ITEMS } from '../src/data/items';
import type { RuleDef } from '../src/data/kings';
import { LOOP_LEVELS, MOBS } from '../src/data/mobs';
import { MOB_SKILLS, SKILLS } from '../src/data/skills';
import { traitDef } from '../src/data/traits';
import { advice, urge } from '../src/ui/advice';
import { beastEntry } from '../src/ui/guide/beasts';
import { all, cast, court, foe, foes, frail, hardy, hero, hit, near, PARTY, pit, quick, stage, still, tough } from './kit';
import { copy, outfit, squad, win } from './play';

// 굴의 깊은 층을 해 보고 살펴보며 찾은 것

const MASKS = (MOBS.sangun.rule as Extract<RuleDef, { kind: 'guises' }>).masks;

describe('권하는 것', () => {
  const broken = (): Battle => {
    const b = stage({ heroes: ['warrior'], mobs: ['papertiger'], boss: 'papertiger', level: 44 });
    Object.assign(foe(b), { form: 2, plan: { kind: 'idle' } }).status.broken = 2;
    foe(b).mem.bluff = 0;
    hero(b, 'warrior').slots = ['quake'];
    return b;
  };

  it('연타를 걸어 두어 그냥 치는 것이 더 아프면 기술을 권하지 않는다', () => {
    const [bare, twice] = [broken(), broken()];
    hero(twice, 'warrior').status.double = 2;
    const n = (b: Battle, id: SkillId | null): number => forecast(b, hero(b, 'warrior'), id ? cast(hero(b, 'warrior'), id, foe(b), undefined, 'assault') : hit(foe(b), 'assault'))!;
    expect([n(bare, 'quake') > n(bare, null), n(twice, 'quake') > n(twice, null)]).toEqual([true, false]);
    expect([urge(bare, hero(bare, 'warrior')), urge(twice, hero(twice, 'warrior'))]).toEqual(['quake', null]);
    expect(advice(twice, hero(twice, 'warrior'), false)).toContain('크게 때린다');
  });
});

describe('이름이 불린 사람', () => {
  it('때리면 크게 얻을 것이 있어도, 부른 것을 잡지 못하면 나서지 않는다', () => {
    let named = 0;
    for (const cls of PARTY) for (const seed of [1, 2, 3, 4, 5, 6]) {
      const b = stage({ heroes: [cls], mobs: ['gulgak', 'gulgak', 'yukhon'], level: 44, seed });
      const [a, c, y] = foes(b) as [ReturnType<typeof foe>, ReturnType<typeof foe>, ReturnType<typeof foe>];
      // 한 대면 쓰러질 것 둘과, 부른 것 하나
      Object.assign(a, { hp: 100 });
      Object.assign(c, { hp: 100 });
      Object.assign(y, { hp: 50_000, maxHp: 50_000 });
      y.mem.victim = 1;
      if (callersOf(b, hero(b, cls)).length === 0) continue;
      named++;
      const { cmd } = chooseOrders(b, [hero(b, cls)])[cls]!;
      expect(assails(cmd) && cmd.kind !== 'attack', `${cls} ${seed} ${JSON.stringify(cmd)}`).toBe(false);
    }
    expect(named).toBeGreaterThan(12);
  });

  it('홀리지 않게 막고 있으면 이름이 불려도 나서서 친다', () => {
    const strikes = (charm: 'foxbead' | null): number => {
      let n = 0;
      for (let seed = 1; seed <= 12; seed++) {
        const b = pit(['rogue'], ['yukhon']);
        b.rng = makeRng(seed);
        const u = hero(b, 'rogue');
        u.charm = charm;
        Object.assign(foe(b), { hp: 50_000, maxHp: 50_000 }).mem.victim = 1;
        const { cmd } = chooseOrders(b, [u]).rogue!;
        n += Number(callersOf(b, u).length > 0 && assails(cmd));
      }
      return n;
    };
    expect([strikes(null), strikes('foxbead')]).toEqual([0, 12]);
  });
});

describe('산군의 그림자', () => {
  /** 네 호랑이를 지나 제 모습이 된 산군이 i번째 그림자를 두를 때까지 */
  const wrapped = (i: number): Battle => {
    const b = hardy(court('sangun', PARTY, { alone: true }));
    for (let n = 0; n < 60 && cloakOf(foe(b)) !== i; n++) {
      const f = foe(b);
      if (f.mem.brink) f.hp = f.mem.brink + 1;
      still(b, f.mem.stage === MASKS.length + 1 ? {} : { warrior: hit(f) });
    }
    expect(cloakOf(foe(b))).toBe(i);
    return b;
  };

  it('못 벗기면 무엇이 오는지 그 그림자의 기술로 말한다', () => {
    for (const [i, m] of MASKS.entries()) {
      if (!['blaze', 'program'].includes(MOBS[m.id].rule!.kind)) continue;
      const b = wrapped(i);
      foe(b).hp = foe(b).maxHp;
      expect(advice(b, hero(b, 'taoist'), false), m.says).toContain(`못 벗기면 ${josa(MOB_SKILLS[m.skill].name, '이', '가')} 모두를 덮친다`);
    }
  });

  it('벗기는 데 드는 피해가 남은 체력보다 크면 얼마를 때리라고 하지 않는다', () => {
    const b = wrapped(MASKS.findIndex((m) => MOBS[m.id].rule!.kind === 'program'));
    foe(b).hp = 5;
    expect(advice(b, hero(b, 'taoist'), false)).toContain('남은 체력이 얼마 없다');
  });
});

describe('곶감', () => {
  it('기술을 쓰려는 턴에도 곁의 적이 겁낸다고 알린다', () => {
    const b = stage({ heroes: PARTY, mobs: ['gulgak', 'gotgam'] });
    const g = foe(b, 1);
    const said = { attack: new Set<string | undefined>(), skill: new Set<string | undefined>() };
    for (let i = 0; i < 80; i++) {
      planFoe(b, [], g);
      if (g.plan?.kind === 'attack' || g.plan?.kind === 'skill') said[g.plan.kind].add(g.tell?.text);
    }
    expect(said.attack.size).toBe(1);
    expect(said.skill).toEqual(said.attack);
    expect([...said.skill][0]).toBeTruthy();
  });
});

describe('설명서에 적힌 산삼', () => {
  it('굴에만 사는 호랑이가 물러나며 산삼을 준다고 적는다. 밖에서 만나는 호랑이는 아니다', () => {
    const gives = (id: MobId): boolean => beastEntry(id, 50, {}).notes.some((n) => n.text.startsWith('물러나며 주는 것') && n.text.includes(ITEMS.ginseng.name));
    expect((['papertiger', 'sangun', 'flametiger', 'clocktiger'] as const).map(gives)).toEqual([true, true, false, false]);
  });
});

describe('내는 체력', () => {
  it('체력을 거는 기술을 쓴 뒤의 나를 실제와 똑같이 그린다', () => {
    for (const id of ['taegeuk', 'pierce', 'last'] as const) for (const might of [0, 3]) {
      const b = hardy(pit(['warrior'], ['ddakji']));
      const w = hero(b, 'warrior');
      Object.assign(w, { hp: 2_230, maxHp: 2_230 });
      if (might) w.status.might = might;
      const order = cast(w, id, foe(b));
      const guess = spentOn(b, w, order.cmd, foe(b), 0).hp;
      const ev = still(b, { warrior: order });
      const paid = all(ev, 'damage').find((e) => e.uid === w.uid && e.kind === 'cost');
      expect(paid?.hp, `${SKILLS[id].name}, 무력 ${might}`).toBe(guess);
    }
  });
});

describe('풀린 끈', () => {
  it('끈이 풀린 동안 새로 선 적도, 끈이 다시 묶이면 예고가 보인다', () => {
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['iol', 'gotgam'], ready: (h) => void (h.charm = 'owleye') })));
    still(b);
    const iol = foe(b);
    summon(b, [], ['egg']);
    const risen = foes(b).at(-1)!;
    still(b);
    expect([living(b, 'ally').some((u) => has(u, 'unstrung')), veiled(risen)]).toEqual([true, true]);
    still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(iol)) });
    expect([living(b, 'ally').some((u) => has(u, 'unstrung')), veiled(risen)]).toEqual([false, false]);
  });

  it('여우구슬이 기술에 더하던 몫은 끈이 풀린 동안 빠지고, 자세나 갈래가 더한 몫은 남는다', () => {
    const power = (charm: 'foxbead' | null, loose: boolean): number => {
      const b = hardy(tough(stage({ heroes: ['mage'], mobs: ['ddakji', 'gotgam'], ready: (h) => void (h.charm = charm) })));
      const m = hero(b, 'mage');
      m.crit = 0;
      if (loose) m.status.unstrung = 9;
      return forecast(b, m, cast(m, 'thunder', foe(b)))!;
    };
    expect(power('foxbead', false) / power(null, false)).toBeGreaterThan(1.1);
    expect(near(power('foxbead', true) / power(null, true), 1, 0.01)).toBe(true);
    expect(CHARMS.foxbead.drives).toBeGreaterThan(0);
  });
});

describe('굴에만 있는 사냥터의 방', () => {
  it('방마다 그 사냥터다운 소품이 꼭 하나는 있다', () => {
    for (const [floor, tiger] of [[31, 40], [41, 50]] as const) for (let seed = 1; seed <= 12; seed++) for (const at of [floor, tiger]) {
      const run = copy(outfit(squad('warrior', 44, seed), 6));
      run.loop = 1;
      enterCave(run, at);
      const { sign, id } = regionOf(run);
      expect(sign, id).toBeDefined();
      expect(run.field.props.map((p) => p.kind), `${at}층, 씨앗 ${seed}`).toContain(sign);
    }
  });
});

describe('둔갑할 차례', () => {
  it('앞사람이 치면 둔갑할 왕 앞에서는 다음 모습의 규칙을 미리 말하지 않는다', () => {
    const b = hardy(court('sangun', PARTY, { alone: true }));
    const said: string[] = [];
    for (let i = 0; i < 40 && !b.over; i++) {
      const f = foe(b);
      Object.assign(f, { evade: 0, hp: f.mem.stage ? f.mem.brink! + 1 : f.hp });
      const [w, m] = [quick(hero(b, 'warrior')), hero(b, 'mage')];
      const plan = { warrior: hit(f) };
      const soon = look(b, m, plan);
      const { b: after } = soon;
      if (foe(after).mem.turned === b.round) said.push(advice(after, m, true, plan, soon.turn)!);
      still(b, { warrior: hit(f) });
      void w;
    }
    expect(said.length).toBeGreaterThanOrEqual(4);
    expect(new Set(said)).toEqual(new Set(['앞사람이 치면 둔갑한다. 하려던 일도 그만둔다']));
  });
});

describe('호랑이의 보물', () => {
  it('좋은 것을 입고 있어도 셋 가운데 하나는 거의 늘 더 낫고, 그 자리는 고르게 나온다', () => {
    const [many, floor] = [90, 40];
    const at = [0, 0, 0];
    let better = 0;
    for (let seed = 1; seed <= many; seed++) {
      const run = copy(squad('warrior', 44, seed));
      run.loop = 1;
      enterCave(run, floor);
      // 모두 그 깊이의 신령한 것을 입고 있다
      const step = ((caveLevel(floor) - REGIONS.meadow.advise) * REGION_IDS.length) / LOOP_LEVELS;
      const [tier, loop] = [step % REGION_IDS.length, Math.floor(step / REGION_IDS.length)];
      for (const h of run.party) for (const slot of ['weapon', 'armor'] as const) h[slot] = rollGear(run.rng, { tier, loop, classes: [h.cls], from: 'tiger', need: (_, s) => Number(s === slot) });
      win(run, run.field.groups[0]!);
      const gains = run.loot.slice(-CAVE.picks).map((g) => gearGain(wearer(run, g), g));
      better += Number(Math.max(...gains) > 0);
      at[gains.indexOf(Math.max(...gains))]!++;
    }
    expect(better / many).toBeGreaterThan(0.95);
    expect(Math.min(...at) / many).toBeGreaterThan(0.2);
  });
});

describe('말', () => {
  it('척하는 말과 정말 덮치는 말은 좁은 화면에서도 줄지 않게 짧다', () => {
    for (const king of ['papertiger', 'sangun'] as KingId[]) {
      const rule = MOBS[king].rule!;
      const said = rule.kind === 'boast' ? [...rule.real, rule.down] : rule.kind === 'guises' ? [rule.gaze, rule.down, ...rule.masks.map((m) => m.says)] : [];
      expect(said.length).toBeGreaterThan(3);
      for (const text of said) expect(text.length, text).toBeLessThanOrEqual(7);
    }
  });

  it('못 벗기면 모두를 덮친다고 한 기술은 정말 모두를 친다', () => {
    const { rule } = MOBS.sangun;
    const deadly = rule?.kind === 'guises' ? rule.masks.filter((m) => ['blaze', 'program'].includes(MOBS[m.id].rule!.kind)) : [];
    expect(deadly.map((m) => MOB_SKILLS[m.skill].reach)).toEqual(['all', 'all']);
  });
});

describe('싸우는 중의 정보 창', () => {
  const notes = (id: MobId, fighting: boolean): string[] => beastEntry(id, 40, { fighting }).notes.map((n) => n.text);
  const packs = BESTIARY_IDS.filter((id) => MOBS[id].trait && !MOBS[id].rule);

  it('성질이 있는 몹은 풀이와 요령을 한 번씩만 말한다', () => {
    expect(packs.length).toBeGreaterThan(100);
    for (const id of packs) {
      const { desc, tip } = traitDef(MOBS[id].trait!.id);
      const said = notes(id, true).join(' ');
      expect([said.includes(desc), said.includes(tip)], id).toEqual([true, true]);
      // 무엇이 되는지는 도감 글에만 있는 몹
      expect(notes(id, true).includes(BESTIARY[id]![1]), id).toBe(['hatch', 'bloom'].includes(MOBS[id].trait!.id));
    }
  });

  it('왕과 성질이 없는 몹의 도감 글은 싸우는 중에도 남고, 설명서에는 언제나 두 글이 다 있다', () => {
    for (const id of BESTIARY_IDS) {
      const [looks, how] = BESTIARY[id]!;
      expect(notes(id, false).slice(0, 2), id).toEqual([looks, how]);
      if (!packs.includes(id)) expect(notes(id, true)[0], id).toBe(how);
    }
  });
});
