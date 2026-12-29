import { describe, expect, it } from 'vitest';
import { living, topplers } from '../src/core/battle';
import type { Battle, BattleEvent, ClassId, DenMob, Order, StanceId, Unit } from '../src/core/types';
import { SKILLS } from '../src/data/skills';
import { TRAITS } from '../src/data/traits';
import { PARTY, all, blow, cast, damage, does, foe, foes, frail, hardy, hero, hit, near, plan, prey, said, still, stage, sum, tough, turn } from './kit';

// 줄달음 길, 워낭 언덕, 떡고개 마루, 달 방앗간에 사는 몹의 성질

const SEEDS = [7, 8, 9, 10, 11, 12];
/** 끄떡없는 사람들과 끄떡없는 적 */
const yard = (mobs: DenMob[], heroes: ClassId[] = PARTY, seed = 7): Battle => hardy(tough(stage({ heroes, mobs, seed })));
/** 적힌 차례대로 움직이게 빠르기를 벌려 둔다 */
const queue = (...units: Unit[]): void => units.forEach((u, i) => Object.assign(u, { spd: Math.round(4_000 / 2 ** i) }));
const share = (u: Unit, by: number): number => Math.round(u.maxHp * by);
/** 이 적이 우리 편을 때린 것만 */
const bites = (ev: BattleEvent[], u: Unit): string[] => prey(ev, u).filter((id) => (PARTY as string[]).includes(id));
const quirks = (ev: BattleEvent[], id: string): number => all(ev, 'quirk').filter((e) => e.trait === id).length;
const target = (u: Unit): string | undefined => (u.plan && 'target' in u.plan ? u.plan.target : undefined);
const each = (go: (seed: number) => void): void => SEEDS.forEach(go);

describe('쥐불통의 도는 불', () => {
  it('맞을 때마다 옆 사람에게로 돌아가고, 제 차례에 멈춘 사람을 친다', () => each((seed) => {
    const b = yard(['embercan'], PARTY, seed);
    const u = foe(b);
    const from = PARTY.indexOf(target(u) as ClassId);
    queue(hero(b, 'warrior'), hero(b, 'rogue'), u);
    const ev = turn(b, { warrior: hit(u), rogue: hit(u) });
    expect(bites(ev, u)).toEqual([PARTY[(from + 2) % 4]]);
  }));
  it('아무도 치지 않으면 처음 겨눈 사람을 친다', () => {
    const b = yard(['embercan']);
    const [u, to] = [foe(b), target(foe(b))];
    expect(bites(turn(b), u)).toEqual([to]);
  });
});

describe('쥐포의 구수한 냄새', () => {
  it('불에 맞으면 아직 움직이지 않은 곁의 적이 뜯어 먹느라 덤비지 않는다', () => each((seed) => {
    const b = yard(['fishjerky', 'ricesack', 'embercan'], ['mage', 'warrior'], seed);
    const [u, x, y] = foes(b) as [Unit, Unit, Unit];
    queue(hero(b, 'mage'), u, x, y);
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect(damage(ev, u).filter((n) => n === share(u, TRAITS.savory.by))).toHaveLength(2);
    expect([bites(ev, x), bites(ev, y)]).toEqual([[], []]);
  }));
  it('이미 움직인 적과 다른 쥐포는 달려들지 않고, 불이 아니면 냄새가 나지 않는다', () => {
    const b = yard(['fishjerky', 'embercan', 'fishjerky'], ['mage', 'warrior']);
    const [u, x] = foes(b) as [Unit, Unit];
    queue(x, hero(b, 'mage'));
    expect(quirks(turn(b, { mage: cast(hero(b, 'mage'), 'fire', u) }), 'savory')).toBe(0);
    queue(hero(b, 'warrior'), x);
    expect(quirks(turn(b, { warrior: hit(u) }), 'savory')).toBe(0);
  });
});

describe('쌀가마의 구멍', () => {
  it('한 턴에 한 사람이 하나씩 내고, 셋이면 체력이 얼마든 쓰러진다', () => {
    const b = yard(['ricesack', 'embercan']);
    const u = foe(b);
    still(b, { warrior: hit(u) });
    expect(u.form).toBe(1);
    still(b, { warrior: hit(u), rogue: hit(u) });
    expect(u.hp).toBe(0);
  });
  it('한 사람이 여러 번 때려도 하나다', () => {
    const b = yard(['ricesack', 'embercan']);
    const u = foe(b);
    still(b, { warrior: cast(hero(b, 'warrior'), 'double', u) });
    expect([u.mem.holes, u.hp > 0]).toEqual([1, true]);
  });
  it('합격기는 두 사람 몫의 구멍을 내고, 셋이 되기 전에는 쓰러지지 않는다', () => {
    const b = yard(['ricesack', 'embercan']);
    const u = foe(b);
    b.momentum = 100;
    still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }) });
    expect([u.mem.holes, u.hp > 0]).toEqual([2, true]);
    still(b, { warrior: hit(u) });
    expect(u.hp).toBe(0);
  });
  it('피해는 줄어서 들어간다', () => {
    const b = yard(['ricesack', 'embercan'], ['warrior']);
    const [u, x] = foes(b) as [Unit, Unit];
    expect(near(blow(b, hero(b, 'warrior'), u), blow(b, hero(b, 'warrior'), x) * TRAITS.leaky.by, 0.02)).toBe(true);
  });
});

describe('쥐덫의 덥석', () => {
  it('맨 먼저 가까이서 덤빈 우리를 물고, 그다음 사람은 물지 않는다', () => {
    const b = yard(['mousetrap']);
    const u = foe(b);
    queue(hero(b, 'warrior'), hero(b, 'rogue'));
    expect(bites(turn(b, { warrior: hit(u), rogue: hit(u) }), u)).toEqual(['warrior']);
  });
  it('적이 먼저 덤비면 적을 문다', () => {
    const b = yard(['mousetrap', 'fishjerky']);
    const [u, x] = foes(b) as [Unit, Unit];
    queue(x, hero(b, 'warrior'));
    x.plan = { kind: 'attack', target: 'warrior' };
    const ev = turn(b, { warrior: hit(u) });
    expect(bites(ev, u)).toEqual([]);
    expect(sum(damage(ev, x))).toBe(share(x, TRAITS.snap.at));
  });
  it('아무도 덤비지 않으면 제 발을 물고, 멀리서 치는 것은 물지 않는다', () => {
    const b = yard(['mousetrap'], ['mage', 'taoist']);
    const u = foe(b);
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect(bites(ev, u)).toEqual([]);
    expect(damage(ev, u)).toContain(share(u, TRAITS.snap.at));
  });
  it('굳으면 물지 않는다', () => {
    const b = yard(['mousetrap'], ['warrior']);
    const u = foe(b);
    u.status.stun = 1;
    const ev = turn(b, { warrior: hit(u) });
    expect([bites(ev, u), quirks(ev, 'snap')]).toEqual([[], 0]);
  });
});

describe('송아지의 이마 받기', () => {
  it('맹공인 사람을 받으면 무너지고 다음 턴까지 쉰다', () => each((seed) => {
    const b = yard(['calf'], ['warrior', 'rogue'], seed);
    const u = foe(b);
    const to = target(u) as ClassId;
    const ev = turn(b, { [to]: does({ kind: 'rest' }, 'assault') });
    expect(bites(ev, u)).toEqual([to]);
    expect([plan(u), u.form, u.status.broken !== undefined]).toEqual(['idle', 1, true]);
    expect(bites(turn(b), u)).toEqual([]);
    expect(plan(u)).toBe('calfbutt');
  }));
  it('다른 자세면 아무 일도 없다', () => {
    const b = yard(['calf'], ['warrior', 'rogue']);
    turn(b, { warrior: does({ kind: 'rest' }, 'guard'), rogue: does({ kind: 'rest' }, 'guard') });
    expect(plan(foe(b))).toBe('calfbutt');
  });
});

describe('소쿠리의 주워 담기', () => {
  const [SKILL, WAIT] = ['pierce', SKILLS.pierce.wait] as const;
  it('맞힌 기술의 기다림이 줄지 않다가, 쓰러지면 바로 돌아온다', () => {
    const b = yard(['wicker', 'calf'], ['warrior', 'mage']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    still(b, { warrior: cast(w, SKILL, u) });
    const left = w.cooldown[SKILL];
    expect(left).toBeGreaterThan(0);
    still(b);
    still(b);
    expect(w.cooldown[SKILL]).toBe(left);
    frail(u);
    still(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([u.hp, w.cooldown[SKILL]]).toEqual([0, undefined]);
  });
  it('기다림이 없는 기술은 담지 않는다', () => {
    const b = yard(['wicker'], ['mage']);
    const [u, m] = [foe(b), hero(b, 'mage')];
    const ev = still(b, { mage: cast(m, 'fire', u) });
    expect([SKILLS.fire.wait, u.form, quirks(ev, 'scoop')]).toEqual([0, 0, 0]);
  });
  it('다른 적에게 쓴 기술은 담기지 않는다', () => {
    const b = yard(['wicker', 'calf'], ['warrior']);
    const w = hero(b, 'warrior');
    still(b, { warrior: cast(w, SKILL, foe(b, 1)) });
    const left = w.cooldown[SKILL]!;
    still(b);
    expect([WAIT > 1, w.cooldown[SKILL] ?? 0]).toEqual([true, left - 1]);
  });
});

describe('워낭의 딸랑', () => {
  // 뒷줄에 있어 멀리서 쳐야 닿는다
  const chime = (b: Battle): Order => cast(hero(b, 'mage'), 'fire', foe(b));
  it('맞으면 아직 움직이지 않은 곁의 적이 모두 울린 사람에게 덤빈다', () => each((seed) => {
    const b = yard(['cowbell', 'calf', 'wicker'], PARTY, seed);
    const [, x, y] = foes(b) as [Unit, Unit, Unit];
    queue(hero(b, 'mage'), x, y);
    const ev = turn(b, { mage: chime(b) });
    expect([bites(ev, x), bites(ev, y)]).toEqual([['mage'], ['mage']]);
  }));
  it('이미 움직인 적은 그대로다', () => {
    const b = yard(['cowbell', 'calf'], ['warrior', 'mage']);
    const x = foe(b, 1);
    const to = target(x);
    queue(x, hero(b, 'mage'));
    const ev = turn(b, { mage: chime(b) });
    expect([bites(ev, x), quirks(ev, 'clatter')]).toEqual([[to], 0]);
  });
  it('나동그라진 적은 일으키지 않는다', () => {
    const b = yard(['cowbell', 'calf'], ['warrior', 'mage']);
    const x = foe(b, 1);
    queue(hero(b, 'mage'), x);
    Object.assign(x, { plan: { kind: 'idle' }, status: { broken: 1 } });
    expect(bites(turn(b, { mage: chime(b) }), x)).toEqual([]);
  });
  it('천자문이 재운 것도 깨운다', () => {
    const b = yard(['cowbell', 'calf', 'primer'], ['warrior', 'mage']);
    const [, x, p] = foes(b) as [Unit, Unit, Unit];
    turn(b, { mage: cast(hero(b, 'mage'), 'fire', p) });
    expect(plan(x)).toBe('idle');
    queue(hero(b, 'mage'), x);
    expect(bites(turn(b, { mage: chime(b) }), x)).toEqual(['mage']);
  });
});

describe('천자문의 졸음', () => {
  it('치지 않은 사람은 졸리고, 맞지 않은 곁의 적은 다음 턴을 쉰다', () => {
    const b = yard(['primer', 'calf', 'wicker'], ['warrior', 'taoist']);
    const [, x, y] = foes(b) as [Unit, Unit, Unit];
    turn(b, { warrior: hit(y) });
    expect([hero(b, 'warrior').status.drowsy, hero(b, 'taoist').status.drowsy !== undefined]).toEqual([undefined, true]);
    expect([plan(x), plan(y) === 'idle']).toEqual(['idle', false]);
    expect(bites(turn(b, { warrior: hit(x) }), x)).toEqual([]);
    expect(plan(x)).not.toBe('idle');
  });
  it('천자문이 굳어 있으면 아무도 졸리지 않는다', () => {
    const b = yard(['primer', 'calf'], ['warrior', 'taoist']);
    foe(b).status.stun = 1;
    turn(b);
    expect([hero(b, 'taoist').status.drowsy, plan(foe(b, 1))]).toEqual([undefined, 'calfbutt']);
  });
});

describe('호랑나비의 팔랑팔랑', () => {
  const sweep = (b: Battle): Order => cast(hero(b, 'mage'), 'thunder');
  it('곁에 다른 적이 있으면 모두를 때리는 기술에 다치지 않고, 다음 턴까지 돌아오지 않는다', () => {
    const b = yard(['swallowtail', 'ricelog'], ['mage']);
    const [u, x] = foes(b) as [Unit, Unit];
    queue(hero(b, 'mage'));
    const ev = turn(b, { mage: sweep(b) });
    expect([damage(ev, u), damage(ev, x).length > 0, bites(ev, u)]).toEqual([[], true, []]);
    expect(u.status.under).toBeDefined();
    expect(bites(turn(b), u)).toEqual([]);
    expect([u.status.under, plan(u) === 'idle']).toEqual([undefined, false]);
  });
  it('나비뿐이면 날려 가지 않고, 하나만 겨눈 기술은 언제나 맞는다', () => {
    const b = yard(['swallowtail', 'swallowtail'], ['mage']);
    expect(damage(turn(b, { mage: sweep(b) }), foe(b)).length).toBeGreaterThan(0);
    const c = yard(['swallowtail', 'ricelog'], ['mage']);
    expect(damage(turn(c, { mage: cast(hero(c, 'mage'), 'fire', foe(c)) }), foe(c)).length).toBeGreaterThan(0);
  });
  it('날려 가지 않은 적이 모두 쓰러지면 바로 돌아온다', () => {
    const b = yard(['swallowtail', 'ricelog'], ['mage']);
    frail(foe(b, 1));
    turn(b, { mage: sweep(b) });
    expect([living(b, 'enemy').length, foe(b).status.under]).toEqual([1, undefined]);
  });
});

describe('날려 가는 때와 돌아오는 때', () => {
  it('모두를 때리는 합격기에도 날려 간다', () => {
    const b = yard(['swallowtail', 'ricelog'], ['warrior', 'mage']);
    b.momentum = 100;
    const ev = turn(b, { warrior: does({ kind: 'combo', combo: 'flamesword', mate: 'mage', target: foe(b, 1).uid }) });
    expect([sum(damage(ev, foe(b))), sum(damage(ev, foe(b, 1))) > 0]).toEqual([0, true]);
  });
  it('바로 돌아온 나비는 다음 턴을 쉬지 않는다', () => {
    const b = yard(['swallowtail', 'ricelog'], ['mage']);
    frail(foe(b, 1));
    turn(b, { mage: cast(hero(b, 'mage'), 'thunder') });
    expect([foe(b).status.under, foe(b).plan?.kind === 'idle']).toEqual([undefined, false]);
  });
});

describe('가래떡의 늘어나기', () => {
  it('늦게 떨어진 별이 마저 당겨도 끊어진다', () => {
    const b = yard(['ricelog', 'crescent'], ['warrior', 'mage']);
    const u = foe(b);
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    const ev = still(b, { warrior: hit(u) });
    expect(damage(ev, u)).toContain(share(u, TRAITS.dough.by));
    expect(u.mem.taut).toBe(0);
  });
  it('가까이와 멀리서 함께 맞으면 뚝 끊어진다', () => {
    const b = yard(['ricelog'], ['warrior', 'mage']);
    const u = foe(b);
    const ev = turn(b, { warrior: hit(u), mage: cast(hero(b, 'mage'), 'fire', u) });
    expect(damage(ev, u).filter((n) => n === share(u, TRAITS.dough.by))).toHaveLength(1);
    expect([u.form, plan(u) === 'doughlash']).toEqual([0, false]);
  });
  it('한 턴에 한 번만 끊어지고, 한쪽에서만 맞으면 끊어지지 않는다', () => {
    const cuts = (heroes: ClassId[]): number => {
      const b = yard(['ricelog'], heroes);
      const u = foe(b);
      return quirks(turn(b, Object.fromEntries(heroes.map((c) => [c, c === 'mage' ? cast(hero(b, c), 'fire', u) : hit(u)]))), 'dough');
    };
    expect([cuts(['warrior', 'rogue']), cuts(['warrior', 'mage', 'rogue'])]).toEqual([0, 1]);
  });
  it('한쪽에서만 맞으면 늘어나 다음 턴에 앞줄을 후려친다', () => {
    const b = yard(['ricelog'], ['warrior', 'mage']);
    const u = foe(b);
    turn(b, { warrior: hit(u) });
    expect([u.form, plan(u)]).toEqual([1, 'doughlash']);
    turn(b);
    expect([u.form, plan(u) === 'doughlash']).toEqual([0, false]);
  });
});

describe('동아줄의 매달기', () => {
  /** 썩은 줄이 온 턴까지 보낸다 */
  const rotten = (b: Battle): void => {
    while (foe(b).form !== 1) turn(b);
  };
  it('튼튼한 줄과 썩은 줄이 번갈아 온다', () => {
    const b = yard(['skyrope', 'ricelog'], ['warrior']);
    const forms = Array.from({ length: 6 }, () => (turn(b), foe(b).form));
    forms.slice(1).forEach((f, i) => expect(f).not.toBe(forms[i]));
  });
  it('썩은 줄을 치면 매달린 것이 떨어져 다치고 무너진다', () => {
    const b = yard(['skyrope', 'ricelog'], ['mage']);
    const [u, x] = foes(b) as [Unit, Unit];
    rotten(b);
    expect(x.status.aloft).toBeDefined();
    queue(hero(b, 'mage'));
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect(damage(ev, x)).toEqual([share(x, TRAITS.hoist.by)]);
    expect(all(ev, 'status').some((e) => e.uid === x.uid && e.status === 'broken')).toBe(true);
  });
  it('튼튼한 줄을 치면 아무 일도 없고, 줄이 쓰러지면 다치지 않고 내려온다', () => {
    const b = yard(['skyrope', 'ricelog'], ['mage']);
    const [u, x] = foes(b) as [Unit, Unit];
    while (u.form !== 0) turn(b);
    queue(hero(b, 'mage'));
    frail(u);
    expect(damage(turn(b, { mage: cast(hero(b, 'mage'), 'fire', u) }), x)).toEqual([]);
    expect([u.hp, x.status.aloft]).toEqual([0, undefined]);
  });
});

describe('줄이 쓰러진 뒤', () => {
  it('매달렸던 것이 바로 내려와 가까이서도 닿는다', () => {
    const b = yard(['skyrope', 'ricelog'], ['mage', 'warrior']);
    const [u, x] = foes(b) as [Unit, Unit];
    while (u.form !== 0) turn(b);
    queue(hero(b, 'mage'), hero(b, 'warrior'));
    frail(u);
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', u), warrior: hit(x) });
    expect(all(ev, 'melee').some((e) => e.uid === 'warrior' && e.target === x.uid)).toBe(true);
  });
});

describe('모범생의 모두 따라 하기', () => {
  it('곁의 적이 모두 같은 자세를 잡고, 앞 턴과 같은 자세는 오지 않는다', () => {
    const b = yard(['topstudent', 'ricelog', 'swallowtail'], ['warrior']);
    let last = '';
    for (let i = 0; i < 12; i++) {
      const list = [...new Set(foes(b).map((u) => u.stance))];
      expect(list).toHaveLength(1);
      expect(list[0]).not.toBe(last);
      last = list[0]!;
      turn(b);
    }
  });
  it('먼저 쓰러뜨리면 따라 하던 것들이 보통 자세로 돌아간다', () => {
    const b = yard(['topstudent', 'ricelog'], ['mage']);
    queue(hero(b, 'mage'));
    frail(foe(b));
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    expect(said(ev)).toContain('흐트러졌다');
  });
  it('반격을 따라 하던 적은 흐트러지면 되받아치지 못한다', () => {
    const parried = (kills: boolean): boolean => {
      const b = yard(['topstudent', 'ricelog'], ['mage', 'warrior']);
      const [u, x] = foes(b) as [Unit, Unit];
      while (x.stance !== 'counter') turn(b);
      queue(hero(b, 'mage'), hero(b, 'warrior'));
      if (kills) frail(u);
      const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', u), warrior: hit(x) });
      return all(ev, 'melee').some((e) => e.uid === x.uid && e.counter);
    };
    expect([parried(false), parried(true)]).toEqual([true, false]);
  });
});

describe('모범생을 따라 하지 못하는 때', () => {
  it('겁먹거나 무너진 적은 자세를 잡지 못한다', () => {
    for (const s of ['fear', 'broken'] as const) {
      const b = yard(['topstudent', 'ricelog'], ['warrior']);
      foe(b, 1).status[s] = 9;
      const seen = new Set<StanceId>();
      for (let i = 0; i < 8; i++) {
        turn(b);
        seen.add(foe(b, 1).stance);
      }
      expect([...seen], s).toEqual(['normal']);
    }
  });
  it('굳혀도 흐트러진다', () => {
    const b = yard(['topstudent', 'ricelog'], ['mage']);
    queue(hero(b, 'mage'));
    expect(said(turn(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b)) }))).toContain('흐트러졌다');
  });
  it('모두 반격을 들어도 어느 줄인지는 늘 알린다', () => each((seed) => {
    const b = yard(['ricelog', 'skyrope', 'topstudent'], ['warrior'], seed);
    for (let i = 0; i < 10; i++) {
      expect(foe(b, 1).tell?.text).toBe(foe(b, 1).form === 1 ? '썩은 줄이다' : '튼튼한 줄이다');
      turn(b);
    }
  }));
});

describe('떡메의 쿵더쿵', () => {
  /** 내리찍으려고 겨눈 사람 */
  const aimed = (b: Battle): ClassId => foe(b).tell!.target as ClassId;
  it('들린 채로 나타나 겨눈 사람을 내리찍고, 한 턴은 다시 들리느라 쉰다', () => each((seed) => {
    const b = yard(['mallet'], PARTY, seed);
    for (let i = 0; i < 3; i++) {
      expect([foe(b).form, plan(foe(b))]).toEqual([1, 'malletdrop']);
      const to = aimed(b);
      expect(bites(turn(b), foe(b))).toEqual([to]);
      expect([foe(b).form, plan(foe(b))]).toEqual([1, 'idle']);
      const next = aimed(b);
      expect(bites(turn(b), foe(b))).toEqual([]);
      expect(aimed(b)).toBe(next);
    }
  }));
  it('수비로 받으면 튕겨 나가 가장 튼튼한 곁의 적이 크게 다친다', () => {
    const b = yard(['mallet', 'crescent', 'stonemortar']);
    const [, x, y] = foes(b) as [Unit, Unit, Unit];
    const to = aimed(b);
    Object.assign(y, { maxHp: 2_000_000, hp: 2_000_000 });
    const ev = turn(b, { [to]: does({ kind: 'rest' }, 'guard') });
    expect([damage(ev, x), damage(ev, y)]).toEqual([[], [share(y, TRAITS.pound.at)]]);
  });
  it('혼자면 제가 바닥에 처박힌다', () => {
    const b = yard(['mallet']);
    const to = aimed(b);
    expect(damage(turn(b, { [to]: does({ kind: 'rest' }, 'guard') }), foe(b))).toEqual([share(foe(b), TRAITS.pound.at)]);
  });
});

describe('돌절구의 엎어지기', () => {
  it('맹공으로 친 것만 온전히 듣고, 엎어져 있으면 어떤 자세로 쳐도 온전히 듣는다', () => {
    const b = yard(['stonemortar', 'crescent'], ['warrior']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const at = (stance: StanceId): number => blow(b, { ...w, stance }, u);
    const plain = { ...u, mob: 'claypot' as const };
    const free = (stance: StanceId): number => blow({ ...b, units: b.units.map((x) => (x === u ? plain : x)) }, { ...w, stance }, plain);
    const rate = (stance: StanceId): number => at(stance) / free(stance);
    expect(near(rate('normal') / rate('assault'), TRAITS.tipover.by, 0.02)).toBe(true);
    u.mem.tipped = b.round;
    expect(near(rate('normal'), rate('assault'), 0.02)).toBe(true);
  });
  it('두 사람이 맹공으로 치면 엎어져 다음 턴까지 쉰다', () => {
    const b = yard(['stonemortar', 'crescent'], ['warrior', 'rogue', 'mage']);
    const u = foe(b);
    expect(topplers(b)).toBe(TRAITS.tipover.hits);
    queue(hero(b, 'rogue'), hero(b, 'warrior'), hero(b, 'mage'), u);
    const ev = turn(b, { rogue: hit(u, 'assault'), warrior: hit(u, 'assault') });
    expect([bites(ev, u), plan(u), u.form]).toEqual([[], 'idle', 1]);
    turn(b);
    expect(plan(u)).not.toBe('idle');
  });
  it('맹공이 하나뿐이면 엎어지지 않고, 혼자 남으면 혼자서도 엎는다', () => {
    const b = yard(['stonemortar'], ['warrior', 'rogue', 'mage']);
    turn(b, { warrior: hit(foe(b), 'assault'), rogue: hit(foe(b)), mage: hit(foe(b)) });
    expect(foe(b).form).toBe(0);
    const c = yard(['stonemortar'], ['warrior']);
    turn(c, { warrior: hit(foe(c), 'assault') });
    expect(foe(c).form).toBe(1);
  });
  it('합격기는 자세와 상관없이 두 사람 몫이다', () => {
    const b = yard(['stonemortar'], ['warrior', 'rogue', 'mage']);
    b.momentum = 100;
    turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: hero(b, 'rogue').uid, target: foe(b).uid }) });
    expect(foe(b).form).toBe(1);
  });
});

describe('초승달의 이지러뜨리기', () => {
  it('체력이 가장 온전한 사람을 문다', () => {
    const b = yard(['crescent']);
    PARTY.forEach((c, i) => (hero(b, c).hp = 50_000 + 10_000 * i));
    turn(b);
    expect(target(foe(b))).toBe('taoist');
    expect(bites(turn(b), foe(b))).toEqual(['taoist']);
  });
  it('하나도 다치지 않은 사람은 더 아프게 문다', () => {
    const b = yard(['crescent'], ['warrior']);
    const w = hero(b, 'warrior');
    const full = blow(b, foe(b), w);
    w.hp -= 1;
    expect(near(full, blow(b, foe(b), w) * TRAITS.moonpick.by, 0.02)).toBe(true);
  });
});

describe('토기의 조각', () => {
  it('제 차례 전에 되받아쳐 깨뜨렸으면, 하려던 일은 마치고 다음 턴 하나만 쉰다', () => {
    const b = yard(['claypot', 'stonemortar'], ['warrior', 'mage']);
    const [u, x] = foes(b) as [Unit, Unit];
    frail(u);
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: 'warrior' }, tell: null });
    Object.assign(x, { stance: 'normal', plan: { kind: 'idle' } });
    const acts = [cast(hero(b, 'warrior'), 'pierce', x, 1, 'counter'), hit(x), hit(x)].map((o) => damage(turn(b, { warrior: o }), x).length > 0);
    expect([u.hp, acts]).toEqual([0, [true, false, true]]);
  });
  it('마지막 적을 깨뜨려 이겼으면 주울 것이 없다', () => {
    const b = yard(['claypot'], ['warrior']);
    const ev = still(b, { warrior: hit(frail(foe(b))) });
    expect([b.over, said(ev).includes('조각을 주워야')]).toEqual(['win', false]);
  });
  it('깨뜨린 사람은 다음 턴에 나서지 못하고, 그다음 턴에는 나선다', () => {
    const b = yard(['claypot', 'stonemortar'], ['warrior', 'mage']);
    const [u, x] = foes(b) as [Unit, Unit];
    frail(u);
    turn(b, { warrior: hit(u) });
    expect(damage(turn(b, { warrior: hit(x) }), x)).toEqual([]);
    expect(damage(turn(b, { warrior: hit(x) }), x).length).toBeGreaterThan(0);
  });
  it('금강불괴인 사람은 깨뜨려도 조각을 줍지 않는다', () => {
    const b = yard(['claypot', 'stonemortar'], ['warrior']);
    const [u, x] = foes(b) as [Unit, Unit];
    frail(u);
    hero(b, 'warrior').status.vajra = 3;
    expect(said(turn(b, { warrior: hit(u) }))).not.toContain('조각을 주워야');
    expect(damage(turn(b, { warrior: hit(x) }), x).length).toBeGreaterThan(0);
  });
  it('독으로 깨지면 아무도 줍지 않는다', () => {
    const b = yard(['claypot', 'stonemortar'], ['warrior', 'mage']);
    const u = foe(b);
    frail(u);
    Object.assign(u, { status: { poison: 2 }, sting: { poison: 5 } });
    still(b);
    expect([u.hp, living(b, 'ally').some((h) => h.status.stun !== undefined)]).toEqual([0, false]);
  });
});
