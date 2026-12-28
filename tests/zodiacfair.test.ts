import { describe, expect, it } from 'vitest';
import { living } from '../src/core/battle';
import type { Battle, BattleEvent, ClassId, DenMob, Order, SkillId, Unit } from '../src/core/types';
import { COMBOS, SKILLS } from '../src/data/skills';
import { TRAITS } from '../src/data/traits';
import { PARTY, REST, all, at, blow, cast, damage, does, fell, foe, foes, frail, freeze, hardy, hero, hit, near, plan, prey, still, stage, sum, tough, traitIn, turn, will } from './kit';

// 재주 난전과 홰치는 마당의 몹의 성질. 설계 글의 표를 한 줄씩 본다

type Orders = Partial<Record<ClassId, Order>>;
const SEEDS = [7, 8, 9, 10, 11, 12];

/** 끄떡없는 사람들과 끄떡없는 적. 씨앗을 바꿔 가며 본다 */
const ring = (mobs: DenMob[], heroes: ClassId[] = PARTY, seed = 7): Battle => hardy(tough(stage({ heroes, mobs, seed })));
/** 적은 차례대로 움직이게 빠르기를 벌려 둔다. 차례를 흔드는 운보다 넉넉히 벌리되, 합격기보다 앞서지는 않는다 */
const queue = (...units: Unit[]): void => units.forEach((u, i) => Object.assign(u, { spd: Math.round(2_000 / 2 ** i) }));
const mates = (b: Battle, ...ids: ClassId[]): Unit[] => ids.map((id) => hero(b, id));
/** 이 적이 우리 편을 겨눈 것만 */
const bites = (ev: BattleEvent[], u: Unit): string[] => prey(ev, u).filter((id) => (PARTY as string[]).includes(id));
/** 이 적이 기본 공격으로 덤빈 사람을 차례대로. 같은 사람도 거듭 적는다 */
const swings = (ev: BattleEvent[], u: Unit): string[] => all(ev, 'melee').filter((e) => e.uid === u.uid).map((e) => e.target);
/** 성질이 끼어들지 않을 때 기본 공격 한 대가 주는 피해. like는 성질이 듣지 않는 견줄 적이다 */
const plain = (b: Battle, from: Unit, like: Unit): number => (blow(b, from, like) * from.atk) / 1000;
/** 이 사람이 나선 뒤 다음 사람이 나서기 전까지의 사건 */
function part(ev: BattleEvent[], u: Unit): BattleEvent[] {
  const from = at(ev, { t: 'act', uid: u.uid });
  if (from < 0) return [];
  const next = ev.findIndex((e, i) => i > from && e.t === 'act');
  return ev.slice(from, next < 0 ? undefined : next);
}
/** 이번 턴에 모두를 쓰러뜨릴 꽹과리. 싸움이 그 자리에서 끝나 다음 예고가 덮어쓰지 않으므로, 턴 도중의 예고를 볼 수 있다 */
const ender = (u: Unit): Unit => Object.assign(will(u, 'gongshout'), { atk: 10_000_000 });
/** 사건에 적힌 마지막 체력이 실제 체력과 같은지 */
function honest(b: Battle, ev: BattleEvent[]): void {
  for (const u of foes(b)) {
    const last = ev.filter((e) => (e.t === 'damage' || e.t === 'heal') && e.uid === u.uid).at(-1);
    if (last && 'hp' in last) expect(last.hp, u.name).toBe(u.hp);
  }
}

describe('흉내원숭이의 따라쟁이', () => {
  const APE = (heroes: ClassId[] = ['warrior', 'taoist'], seed = 7): Battle => ring(['mockape'], heroes, seed);
  const heal = (b: Battle): Order => cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior'));

  it('바로 앞에 움직인 사람이 쳤으면 치고, 그 앞에 쉰 사람은 보지 않는다', () => {
    for (const seed of SEEDS) {
      const b = APE(undefined, seed);
      const u = foe(b);
      queue(hero(b, 'taoist'), hero(b, 'warrior'), u);
      expect(bites(turn(b, { warrior: hit(u) }), u), `${seed}`).toHaveLength(1);
    }
  });

  it('바로 앞에 움직인 사람이 쉬었으면, 그보다 앞에 누가 쳤어도 가만히 있는다', () => {
    for (const seed of SEEDS) {
      const b = APE(undefined, seed);
      const u = foe(b);
      queue(hero(b, 'warrior'), hero(b, 'taoist'), u);
      expect(bites(turn(b, { warrior: hit(u) }), u), `${seed}`).toEqual([]);
    }
  });

  it('바로 앞사람이 고치거나 물건을 썼으면 가만히 있는다', () => {
    const ways: [string, (b: Battle) => Order][] = [
      ['축원', heal],
      ['대축원', (b) => cast(hero(b, 'taoist'), 'healall')],
      ['떡', () => does({ kind: 'item', item: 'meat', target: 'warrior' })],
    ];
    for (const [name, go] of ways) {
      const b = APE();
      const u = foe(b);
      queue(hero(b, 'warrior'), hero(b, 'taoist'), u);
      expect(bites(turn(b, { warrior: hit(u), taoist: go(b) }), u), name).toEqual([]);
    }
  });

  it('바로 앞사람이 공격 기술을 썼으면 친다', () => {
    for (const id of ['fire', 'thunder', 'frost'] as SkillId[]) {
      const b = APE(['taoist', 'mage']);
      const u = foe(b);
      queue(hero(b, 'taoist'), hero(b, 'mage'), u);
      expect(bites(turn(b, { mage: cast(hero(b, 'mage'), id, u) }), u), id).toHaveLength(1);
    }
  });

  it('저보다 늦게 움직이는 사람은 보지 않는다', () => {
    const [early, late] = [APE(), APE()];
    queue(hero(early, 'taoist'), foe(early), hero(early, 'warrior'));
    expect(bites(turn(early, { warrior: hit(foe(early)) }), foe(early))).toEqual([]);
    queue(hero(late, 'warrior'), foe(late), hero(late, 'taoist'));
    expect(bites(turn(late, { warrior: hit(foe(late)) }), foe(late))).toHaveLength(1);
  });

  it('앞에 아무도 없으면 허탕이고, 지난 턴에 친 사람을 따라 하지 않는다', () => {
    const b = APE();
    const u = foe(b);
    queue(hero(b, 'warrior'), u, hero(b, 'taoist'));
    expect(bites(turn(b, { warrior: hit(u) }), u)).toHaveLength(1);
    queue(u, hero(b, 'warrior'), hero(b, 'taoist'));
    for (let i = 0; i < 3; i++) expect(bites(turn(b, { warrior: hit(u), taoist: hit(u) }), u), `${i}`).toEqual([]);
  });

  it('굳어서 움직이지 못한 사람은 건너뛰고 그 앞사람을 따라 한다', () => {
    const b = APE();
    const u = foe(b);
    hero(b, 'taoist').status.stun = 1;
    queue(hero(b, 'warrior'), hero(b, 'taoist'), u);
    expect(bites(turn(b, { warrior: hit(u) }), u)).toHaveLength(1);
    const c = APE();
    hero(c, 'warrior').status.stun = 1;
    queue(hero(c, 'taoist'), hero(c, 'warrior'), foe(c));
    expect(bites(turn(c, { warrior: hit(foe(c)) }), foe(c))).toEqual([]);
  });

  it('반격으로 기다리는 사람은 움직인 것이 아니다', () => {
    const b = APE(['warrior']);
    const u = foe(b);
    expect(bites(turn(b, { warrior: hit(u, 'counter') }), u)).toEqual([]);
  });

  it('합격기를 따라 해서 친다', () => {
    const b = APE(['warrior', 'rogue', 'taoist']);
    const u = foe(b);
    b.momentum = 100;
    // 도사는 원숭이보다 늦게 쉰다
    queue(hero(b, 'warrior'), hero(b, 'rogue'), u, hero(b, 'taoist'));
    const ev = turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }) });
    expect([all(ev, 'combo').length, bites(ev, u).length]).toEqual([1, 1]);
  });

  it('이어 치는 사람을 따라 해도 한 번만 친다', () => {
    const b = APE();
    const u = foe(b);
    queue(hero(b, 'taoist'), hero(b, 'warrior'), u);
    const ev = turn(b, { warrior: cast(hero(b, 'warrior'), 'double', u) });
    expect([damage(ev, u).length, swings(ev, u).length]).toEqual([3, 1]);
  });

  it('둘이 나란히 있으면 앞의 원숭이가 아니라 우리 편을 함께 따라 한다', () => {
    const go = (first: ClassId, second: ClassId): number[] => {
      const b = ring(['mockape', 'mockape'], ['warrior', 'taoist']);
      queue(...mates(b, first, second), foe(b), foe(b, 1));
      const ev = turn(b, { warrior: hit(foe(b)) });
      return foes(b).map((u) => bites(ev, u).length);
    };
    expect(go('taoist', 'warrior')).toEqual([1, 1]);
    expect(go('warrior', 'taoist')).toEqual([0, 0]);
  });

  it('굳은 원숭이는 앞사람이 쳐도 치지 못한다', () => {
    const b = APE();
    const u = foe(b);
    u.status.stun = 2;
    queue(hero(b, 'warrior'), u, hero(b, 'taoist'));
    expect(bites(turn(b, { warrior: hit(u) }), u)).toEqual([]);
  });
});

describe('원반의 되돌아오기', () => {
  const { skill, back } = traitIn('discus', 'boomerang');
  const FRONT: ClassId[] = ['warrior', 'rogue'];
  const BACK: ClassId[] = ['mage', 'taoist'];
  const throws = (ev: BattleEvent[], u: Unit): [string, string[]][] => all(ev, 'mobskill').filter((e) => e.uid === u.uid).map((e) => [e.skill, [...e.targets].sort()]);
  const there: [string, string[]] = [skill, [...FRONT].sort()];
  const home: [string, string[]] = [back, [...BACK].sort()];

  it('앞줄을 치고, 모두가 움직인 뒤 턴 끝에 뒷줄을 친다', () => {
    for (const seed of SEEDS) {
      const b = ring(['discus'], PARTY, seed);
      const u = foe(b);
      queue(u, ...mates(b, 'warrior', 'rogue', 'mage', 'taoist'));
      const ev = turn(b);
      expect(throws(ev, u), `${seed}`).toEqual([there, home]);
      const last = ev.map((e) => e.t === 'act' && (PARTY as string[]).includes(e.uid)).lastIndexOf(true);
      expect(at(ev, { t: 'mobskill', skill: back })).toBeGreaterThan(last);
    }
  });

  it('갈 때는 앞줄만, 올 때는 뒷줄만 다친다', () => {
    const b = ring(['discus']);
    foe(b).atk = 500;
    const ev = turn(b);
    for (const id of PARTY) expect(damage(ev, hero(b, id)), id).toHaveLength(1);
  });

  it('던진 뒤에 맞으면 떨어져 돌아오지 못하고, 다음 턴에는 다시 던진다', () => {
    const ways: [string, ClassId, (b: Battle, u: Unit) => Order][] = [
      ['기본 공격', 'warrior', (_, u) => hit(u)],
      ['화염부', 'mage', (b, u) => cast(hero(b, 'mage'), 'fire', u)],
      ['벼락', 'mage', (b) => cast(hero(b, 'mage'), 'thunder')],
    ];
    for (const [name, who, go] of ways) {
      const b = ring(['discus']);
      const u = foe(b);
      queue(u, ...mates(b, 'warrior', 'rogue', 'mage', 'taoist'));
      expect(throws(turn(b, { [who]: go(b, u) }), u), name).toEqual([there]);
      expect(throws(turn(b), u), name).toEqual([there, home]);
    }
  });

  it('맞아서 떨어지면 돌아온다는 예고도 지워진다', () => {
    const go = (orders: (u: Unit) => Orders): Unit => {
      const b = ring(['discus', 'gongpan']);
      const u = foe(b);
      queue(u, ...mates(b, 'warrior', 'rogue', 'mage', 'taoist'), ender(foe(b, 1)));
      turn(b, orders(u));
      expect(b.over).toBe('lose');
      return u;
    };
    expect(go(() => ({})).tell).not.toBeNull();
    expect(go((u) => ({ warrior: hit(u) })).tell).toBeNull();
  });

  it('던지기 전에 맞은 것은 떨어뜨리지 못한다', () => {
    const b = ring(['discus']);
    const u = foe(b);
    queue(...mates(b, 'warrior', 'rogue', 'mage', 'taoist'), u);
    expect(throws(turn(b, { warrior: hit(u), rogue: hit(u), mage: cast(hero(b, 'mage'), 'fire', u) }), u)).toEqual([there, home]);
  });

  it('던진 뒤에 친 것이 빗나가면 그대로 돌아온다', () => {
    const b = ring(['discus']);
    const u = foe(b);
    u.evade = 1;
    queue(u, ...mates(b, 'warrior', 'rogue', 'mage', 'taoist'));
    const ev = turn(b, { warrior: hit(u) });
    expect([damage(ev, u), all(ev, 'miss').some((e) => e.uid === u.uid)]).toEqual([[], true]);
    expect(throws(ev, u)).toEqual([there, home]);
  });

  it('곁의 다른 원반을 맞힌 것으로는 떨어지지 않는다', () => {
    const b = ring(['discus', 'discus']);
    const [one, two] = [foe(b), foe(b, 1)];
    queue(one, two, ...mates(b, 'warrior', 'rogue', 'mage', 'taoist'));
    const ev = turn(b, { warrior: hit(one) });
    expect([throws(ev, one), throws(ev, two)]).toEqual([[there], [there, home]]);
  });

  it('던진 뒤에 쓰러지면 돌아오지 못한다', () => {
    const b = ring(['discus', 'jegi']);
    const u = frail(foe(b));
    queue(u, ...mates(b, 'warrior', 'rogue', 'mage', 'taoist'));
    const ev = turn(b, { warrior: hit(u) });
    expect([fell(ev, u), throws(ev, u)]).toEqual([true, [there]]);
  });

  it('굳어서 던지지 못했으면 돌아오는 것도 없다. 지난 턴에 던진 것이 남지 않는다', () => {
    const b = ring(['discus']);
    const u = foe(b);
    expect(throws(turn(b), u)).toEqual([there, home]);
    u.status.stun = 2;
    expect(throws(turn(b), u)).toEqual([]);
  });

  it('뒷줄에 아무도 없으면 돌아오며 칠 사람이 없다', () => {
    const b = ring(['discus'], FRONT);
    foe(b).atk = 500;
    const ev = turn(b);
    for (const id of FRONT) expect(damage(ev, hero(b, id)), id).toHaveLength(1);
  });

  it('갈 때 쓰러진 사람과 상관없이, 올 때 서 있는 뒷줄만 친다', () => {
    const b = ring(['discus']);
    const u = foe(b);
    u.atk = 500;
    frail(hero(b, 'warrior'));
    hero(b, 'mage').hp = 0;
    const ev = turn(b);
    expect(fell(ev, hero(b, 'warrior'))).toBe(true);
    expect(throws(ev, u)).toEqual([there, [back, ['taoist']]]);
  });
});

describe('제기의 이어 차기', () => {
  const { by, most } = TRAITS.juggle;
  /** n번째로 친 명령의 배율 */
  const step = (n: number): number => Math.min(1 + by * n, most);
  /** 한 사람씩 차례로 쳐서, 저마다 처음 피해의 몇 배로 들어갔는지 */
  function chain(b: Battle, line: ClassId[], orders: Orders, u = foe(b)): number[] {
    freeze(b);
    const base = Object.fromEntries(line.map((id) => [id, plain(b, hero(b, id), u)]));
    queue(...mates(b, ...line));
    const ev = turn(b, orders);
    return line.map((id) => sum(damage(part(ev, hero(b, id)), u, 'hit')) / base[id]!);
  }
  const allHit = (b: Battle, u = foe(b)): Orders => Object.fromEntries(PARTY.map((id) => [id, hit(u)]));
  const fits = (got: number[], want: number[], note = ''): void => got.forEach((n, i) => expect(near(n, want[i]!, 0.08), `${note} ${i}번째 ${n} ↔ ${want[i]}`).toBe(true));

  it('표의 끝은 네 번째로 친 사람에서 찬다', () => {
    expect([by, most]).toEqual([0.25, 1.75]);
    expect(step(3)).toBe(most);
  });

  it('한 턴에 친 사람마다 처음 피해의 정해진 몫씩 더 다치고, 거듭 곱하지 않는다', () => {
    for (const seed of SEEDS) {
      const b = ring(['jegi'], PARTY, seed);
      fits(chain(b, PARTY, allHit(b)), [0, 1, 2, 3].map(step), `${seed}`);
    }
  });

  it('턴이 바뀌면 처음부터 센다', () => {
    const b = ring(['jegi']);
    chain(b, PARTY, allHit(b));
    fits(chain(b, PARTY, allHit(b)), [0, 1, 2, 3].map(step));
  });

  it('쉬거나 다른 적을 친 사람은 세지 않는다', () => {
    const b = ring(['jegi', 'jegi']);
    const got = chain(b, ['warrior', 'rogue', 'mage', 'taoist'], { warrior: hit(foe(b)), rogue: REST, mage: hit(foe(b, 1)), taoist: hit(foe(b)) });
    fits([got[0]!, got[3]!], [step(0), step(1)]);
  });

  it('빗나간 것은 세지 않는다', () => {
    let missed = 0;
    for (const seed of [...SEEDS, 13, 14, 15, 16]) {
      const b = ring(['jegi'], PARTY, seed);
      foe(b).evade = 0.5;
      const got = chain(b, PARTY, allHit(b));
      let n = 0;
      got.forEach((x, i) => {
        if (x === 0) missed++;
        else expect(near(x, step(n++), 0.08), `${seed} ${i}번째 ${x}`).toBe(true);
      });
    }
    expect(missed).toBeGreaterThan(5);
  });

  it('이어 치기는 몇 번을 쳐도 한 명령이고, 이어지는 동안 오르지 않는다', () => {
    for (const seed of SEEDS) {
      const b = ring(['jegi'], ['warrior', 'rogue'], seed);
      const [u, w, r] = [foe(b), hero(b, 'warrior'), hero(b, 'rogue')];
      freeze(b);
      const base = plain(b, r, u);
      queue(w, r);
      const ev = turn(b, { warrior: cast(w, 'double', u), rogue: hit(u) });
      const cuts = damage(part(ev, w), u, 'hit');
      expect(cuts).toHaveLength(3);
      for (const n of cuts) expect(near(n, cuts[0]!, 0.17), `${seed} ${cuts}`).toBe(true);
      expect(near(sum(damage(part(ev, r), u, 'hit')) / base, step(1), 0.08), `${seed}`).toBe(true);
    }
  });

  it('공격 기술도 세고, 모두를 때리는 기술은 맞은 제기마다 센다', () => {
    const b = ring(['jegi', 'jegi']);
    const [m, w, r] = mates(b, 'mage', 'warrior', 'rogue') as [Unit, Unit, Unit];
    freeze(b);
    const base = [plain(b, w, foe(b)), plain(b, r, foe(b, 1))];
    queue(m, w, r);
    const ev = turn(b, { mage: cast(m, 'thunder'), warrior: hit(foe(b)), rogue: hit(foe(b, 1)) });
    fits([sum(damage(part(ev, w), foe(b), 'hit')) / base[0]!, sum(damage(part(ev, r), foe(b, 1), 'hit')) / base[1]!], [step(1), step(1)]);
  });

  it('다치게 하지 않는 기술은 친 것이 아니다', () => {
    const b = ring(['jegi'], ['mage', 'rogue']);
    const got = chain(b, ['mage', 'rogue'], { mage: cast(hero(b, 'mage'), 'shock', foe(b)), rogue: hit(foe(b)) });
    fits([got[1]!], [step(0)]);
  });

  it('두 사람의 합격기도 한 명령이다', () => {
    for (const seed of SEEDS) {
      const b = ring(['jegi'], ['warrior', 'rogue', 'mage'], seed);
      const [u, m] = [foe(b), hero(b, 'mage')];
      b.momentum = 100;
      freeze(b);
      const base = plain(b, m, u);
      const ev = turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }), mage: hit(u) });
      expect(all(ev, 'combo')).toHaveLength(1);
      const got = sum(damage(part(ev, m), u, 'hit')) / base;
      expect(near(got, step(1), 0.08), `${seed} ${got} ↔ ${step(1)}`).toBe(true);
    }
  });

  it('합격기 하나가 여러 번 터져도 그동안 오르지 않는다', () => {
    const b = ring(['jegi'], ['rogue', 'mage']);
    const u = foe(b);
    b.momentum = 100;
    const cuts = damage(still(b, { rogue: does({ kind: 'combo', combo: 'firedance', mate: 'mage', target: u.uid }) }), u, 'skill');
    expect(cuts).toHaveLength(COMBOS.firedance.blow!.times!);
    const rest = sum(cuts.slice(1)) / (cuts.length - 1);
    expect(near(rest / cuts[0]!, 1, 0.12), `${cuts}`).toBe(true);
  });

  it('턴 끝에 도는 독은 세지 않는다', () => {
    const b = ring(['jegi'], ['warrior']);
    const u = foe(b);
    Object.assign(u.status, { poison: 5 });
    u.sting.poison = 40;
    still(b);
    fits(chain(b, ['warrior'], { warrior: hit(u) }), [step(0)]);
  });
});

describe('꼭두각시의 줄 인형', () => {
  const { skill } = traitIn('stringdoll', 'puppet');
  const [DOLL, KIN] = [0, 1];
  /** 이 적에게 줄이 매여 있는지 */
  const tied = (u: Unit): boolean => !!u.mem.pulled;
  /** 줄을 맨 턴이 올 때까지 보낸 싸움. 매인 적은 제법 아프게 친다 */
  function strung(seed = 7, heroes: ClassId[] = PARTY): Battle {
    const b = ring(['stringdoll', 'jegi'], heroes, seed);
    for (let i = 0; !tied(foe(b, KIN)); i++) {
      if (i > 30) throw new Error('줄을 매지 않는다');
      turn(b);
    }
    foe(b, KIN).atk = 500;
    return b;
  }
  const hurt = (b: Battle, ev: BattleEvent[]): number[] => PARTY.filter((id) => b.units.some((u) => u.uid === id)).map((id) => damage(ev, hero(b, id)).length);

  it('곁의 적이 기본 공격을 하려는 턴에만 줄을 맨다', () => {
    const seen = new Set<string>();
    for (const seed of SEEDS) {
      const b = ring(['stringdoll', 'jegi'], PARTY, seed);
      for (let i = 0; i < 12; i++) {
        const kin = plan(foe(b, KIN))!;
        expect([tied(foe(b, KIN)), tied(foe(b, DOLL))], `${seed} ${i} ${kin}`).toEqual([kin === 'attack', false]);
        seen.add(kin);
        // 다음 턴의 줄은 이번 턴의 끝에 매인다. 사건에 적힌 것과 실제가 같아야 한다
        const ev = turn(b);
        const drawn = all(ev, 'mobskill').filter((e) => e.skill === skill).map((e) => [e.uid, ...e.targets]);
        expect(drawn, `${seed} ${i}`).toEqual(tied(foe(b, KIN)) ? [[foe(b, DOLL).uid, foe(b, KIN).uid]] : []);
      }
    }
    expect([...seen].sort()).toEqual(['attack', 'tasseldrop']);
  });

  it('매인 적이 같은 사람을 제 힘으로 한 번 더 치고, 꼭두각시는 따로 치지 않는다', () => {
    for (const seed of SEEDS) {
      const b = strung(seed);
      const [doll, kin] = [foe(b, DOLL), foe(b, KIN)];
      doll.atk = 5_000;
      const ev = turn(b);
      const hits = swings(ev, kin);
      expect([hits.length, new Set(hits).size], `${seed}`).toEqual([2, 1]);
      expect(bites(ev, doll)).toEqual([]);
      expect(hurt(b, ev).sort()).toEqual([0, 0, 0, 2]);
      const [one, two] = damage(ev, hero(b, hits[0] as ClassId));
      expect(near(two! / one!, 1, 0.17), `${one} ${two}`).toBe(true);
    }
  });

  it('매인 적이 꼭두각시보다 먼저 움직여도 두 번 친다', () => {
    for (const first of [DOLL, KIN]) {
      const b = strung();
      queue(foe(b, first), foe(b, 1 - first));
      expect(swings(turn(b), foe(b, KIN)), `${first}`).toHaveLength(2);
    }
  });

  it('겨눈 사람이 피해도 같은 사람을 한 번 더 노린다', () => {
    const b = strung();
    for (const u of living(b, 'ally')) u.evade = 1;
    const ev = turn(b);
    expect(new Set(swings(ev, foe(b, KIN))).size).toBe(1);
    expect(all(ev, 'miss')).toHaveLength(2);
  });

  it('첫 대에 쓰러지면 다른 사람으로 옮겨 치지 않는다', () => {
    const b = strung();
    for (const u of living(b, 'ally')) frail(u);
    const ev = turn(b);
    expect(all(ev, 'down').filter((e) => (PARTY as string[]).includes(e.uid))).toHaveLength(1);
    expect(living(b, 'ally')).toHaveLength(3);
  });

  it('매인 적이 움직이기 전에 꼭두각시가 쓰러지거나 굳으면 한 번만 친다', () => {
    const ways: [string, SkillId, boolean][] = [['쓰러짐', 'fire', true], ['굳음', 'shock', false]];
    for (const [name, id, weak] of ways) for (const early of [true, false]) {
      const b = strung();
      const [doll, kin, m] = [foe(b, DOLL), foe(b, KIN), hero(b, 'mage')];
      if (weak) frail(doll);
      queue(...(early ? [m, doll] : [doll, m]), kin);
      const ev = turn(b, { mage: cast(m, id, doll) });
      expect(swings(ev, kin), `${name} ${early ? '줄을 당기기 전' : '당긴 뒤'}`).toHaveLength(1);
    }
  });

  it('매인 적이 이미 친 뒤에 꼭두각시를 잡으면 늦다', () => {
    const b = strung();
    const [doll, kin, m] = [frail(foe(b, DOLL)), foe(b, KIN), hero(b, 'mage')];
    queue(kin, m, doll);
    const ev = turn(b, { mage: cast(m, 'fire', doll) });
    expect([swings(ev, kin).length, fell(ev, doll)]).toEqual([2, true]);
  });

  it('매인 적이 굳으면 한 번도 치지 못한다', () => {
    const b = strung();
    const [kin, m] = [foe(b, KIN), hero(b, 'mage')];
    queue(m, foe(b, DOLL), kin);
    expect(swings(turn(b, { mage: cast(m, 'shock', kin) }), kin)).toEqual([]);
  });

  it('굳은 적에게는 매지 않고 여느 때처럼 친다', () => {
    const b = ring(['stringdoll', 'jegi']);
    foe(b, KIN).status.stun = 9;
    turn(b);
    for (let i = 0; i < 6; i++) {
      expect(foes(b).some(tied), `${i}`).toBe(false);
      expect(bites(turn(b), foe(b, DOLL)), `${i}`).toHaveLength(1);
    }
  });

  it('혼자 있거나 꼭두각시끼리만 있으면 줄을 매지 않고 여느 때처럼 친다', () => {
    for (const mobs of [['stringdoll'], ['stringdoll', 'stringdoll']] as DenMob[][]) {
      const b = ring(mobs);
      for (let i = 0; i < 8; i++) {
        expect(foes(b).some(tied), `${mobs.length} ${i}`).toBe(false);
        const ev = turn(b);
        for (const u of foes(b)) expect(bites(ev, u), `${mobs.length} ${i}`).toHaveLength(1);
      }
    }
  });

  it('왕에게는 매지 않는다', () => {
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['dawncock', 'stringdoll'], boss: 'dawncock' })));
    let swung = 0;
    for (let i = 0; i < 12; i++) {
      if (plan(foe(b)) === 'attack') swung++;
      expect(foes(b).some(tied), `${i}`).toBe(false);
      turn(b);
    }
    expect(swung).toBeGreaterThan(0);
  });
});

describe('싸움닭의 끝장 보기', () => {
  const target = (u: Unit): string | undefined => (u.plan && 'target' in u.plan ? u.plan.target : undefined);

  it('저를 마지막으로 때린 사람을 뒷줄이어도 쫓아가고, 머리 위의 표적도 그 사람이다', () => {
    for (const id of PARTY) for (const seed of SEEDS) {
      const b = ring(['gamecock'], PARTY, seed);
      const u = foe(b);
      turn(b, { [id]: hit(u) });
      expect([target(u), u.tell?.target ?? id], `${id} ${seed}`).toEqual([id, id]);
      expect(bites(turn(b), u), `${id} ${seed}`).toEqual([id]);
    }
  });

  it('여럿이 때렸으면 맨 나중에 때린 사람이다', () => {
    for (const line of [PARTY, [...PARTY].reverse()]) {
      const b = ring(['gamecock']);
      const u = foe(b);
      queue(...mates(b, ...line));
      turn(b, Object.fromEntries(PARTY.map((id) => [id, hit(u)])));
      expect(target(u)).toBe(line.at(-1));
    }
  });

  it('같은 턴에 먼저 때린 사람에게로 바로 돌아선다', () => {
    for (const seed of SEEDS) {
      const b = ring(['gamecock'], PARTY, seed);
      const [u, m, w] = [foe(b), hero(b, 'mage'), hero(b, 'warrior')];
      turn(b, { warrior: hit(u) });
      expect(target(u)).toBe('warrior');
      queue(m, u, w);
      expect(bites(turn(b, { mage: hit(u), warrior: hit(u) }), u), `${seed}`).toEqual(['mage']);
      expect(target(u), `${seed}`).toBe('warrior');
    }
  });

  it('닭이 움직이기 전에 때린 사람이 바뀌면 머리 위의 표적이 그 자리에서 바뀐다', () => {
    const b = ring(['gamecock', 'gongpan']);
    const u = foe(b);
    turn(b, { warrior: hit(u) });
    expect(target(u)).toBe('warrior');
    queue(...mates(b, 'mage', 'warrior', 'rogue', 'taoist'), ender(foe(b, 1)), u);
    turn(b, { mage: hit(u) });
    expect([b.over, u.tell?.target]).toEqual(['lose', 'mage']);
  });

  it('기본 공격도 기술도 그 사람에게 간다', () => {
    const b = ring(['gamecock']);
    const u = foe(b);
    turn(b, { taoist: hit(u) });
    const kinds = new Set<string>();
    for (let i = 0; i < 14; i++) {
      kinds.add(plan(u)!);
      expect(bites(turn(b), u), `${i} ${plan(u)}`).toEqual(['taoist']);
    }
    expect([...kinds].sort()).toEqual(['attack', 'twospur']);
  });

  it('빗나간 것과 쉰 것, 곁의 다른 닭을 때린 것으로는 바뀌지 않는다', () => {
    const b = ring(['gamecock', 'gamecock']);
    const [one, two] = [foe(b), foe(b, 1)];
    turn(b, { mage: hit(one) });
    turn(b, { warrior: hit(two), rogue: REST });
    expect([target(one), target(two)]).toEqual(['mage', 'warrior']);
    one.evade = 1;
    const ev = turn(b, { taoist: hit(one) });
    expect([damage(ev, one), target(one)]).toEqual([[], 'mage']);
  });

  it('기술로 때린 사람도 쫓고, 다치게 하지 않는 기술은 때린 것이 아니다', () => {
    const b = ring(['gamecock']);
    const [u, m, t] = [foe(b), hero(b, 'mage'), hero(b, 'taoist')];
    queue(hero(b, 'warrior'), m);
    turn(b, { warrior: hit(u), mage: cast(m, 'thunder') });
    expect(target(u)).toBe('mage');
    turn(b, { taoist: cast(t, 'curse', u) });
    expect(target(u)).toBe('mage');
  });

  it('쫓던 사람이 쓰러지면 서 있는 다른 사람을 친다', () => {
    const b = ring(['gamecock']);
    const u = foe(b);
    turn(b, { mage: hit(u) });
    u.atk = 5_000;
    frail(hero(b, 'mage'));
    turn(b);
    expect(living(b, 'ally').map((x) => x.uid)).not.toContain('mage');
    const got = bites(turn(b), u);
    expect(got).toHaveLength(1);
    expect(got).not.toContain('mage');
  });
});

describe('오골계의 그늘', () => {
  const { by } = TRAITS.dusky;
  const [DARK, BARE] = [0, 1];
  /** 오골계와, 견주어 볼 성질 없는 셈의 싸움닭 */
  const shade = (seed = 7, heroes: ClassId[] = PARTY): Battle => ring(['silkie', 'gamecock'], heroes, seed);
  /** 차례대로 움직여, 오골계를 친 사람마다 싸움닭에 견준 몫 */
  function shares(b: Battle, line: ClassId[], orders: Orders): Partial<Record<ClassId, number>> {
    freeze(b);
    const base = Object.fromEntries(line.map((id) => [id, plain(b, hero(b, id), foe(b, BARE))]));
    queue(...mates(b, ...line));
    const ev = turn(b, orders);
    honest(b, ev);
    return Object.fromEntries(line.map((id) => [id, sum(damage(part(ev, hero(b, id)), foe(b, DARK), 'hit')) / base[id]!]));
  }
  const dark = (n: number | undefined, note = ''): void => expect(near(n!, by, 0.09), `${note} 그늘 ${n}`).toBe(true);
  const bright = (n: number | undefined, note = ''): void => expect(near(n!, 1, 0.09), `${note} 밝음 ${n}`).toBe(true);

  it('밝히기 전에 친 사람은 덜 듣고, 밝힌 뒤에 친 사람은 누구든 온전히 듣는다', () => {
    for (const seed of SEEDS) {
      const b = shade(seed);
      const d = foe(b, DARK);
      const got = shares(b, ['warrior', 'mage', 'rogue', 'taoist'], { warrior: hit(d), mage: cast(hero(b, 'mage'), 'fire', d), rogue: hit(d), taoist: hit(d) });
      dark(got.warrior, `${seed}`);
      bright(got.rogue, `${seed}`);
      bright(got.taoist, `${seed}`);
    }
  });

  it('아무도 밝히지 않으면 모두 덜 듣고, 턴이 바뀌면 다시 어두워진다', () => {
    const b = shade();
    const d = foe(b, DARK);
    shares(b, ['mage', 'warrior'], { mage: cast(hero(b, 'mage'), 'fire', d), warrior: hit(d) });
    const got = shares(b, PARTY, Object.fromEntries(PARTY.map((id) => [id, hit(d)])));
    for (const id of PARTY) dark(got[id], id);
  });

  it('밝히는 첫 대부터 온전히 듣는다', () => {
    for (const seed of SEEDS) {
      const b = shade(seed);
      const ev = still(b, { mage: cast(hero(b, 'mage'), 'thunder') });
      expect(near(sum(damage(ev, foe(b, DARK))) / sum(damage(ev, foe(b, BARE))), 1, 0.17), `${seed}`).toBe(true);
    }
    const b = shade();
    const go = (u: Unit): number => sum(damage(still(b, { mage: cast(hero(b, 'mage'), 'fire', u) }), u));
    expect(near(go(foe(b, DARK)) / go(foe(b, BARE)), 1, 0.17)).toBe(true);
  });

  it('곁의 다른 적에게 쓴 불빛도 비춘다', () => {
    const b = shade();
    const got = shares(b, ['mage', 'warrior'], { mage: cast(hero(b, 'mage'), 'fire', foe(b, BARE)), warrior: hit(foe(b, DARK)) });
    bright(got.warrior);
  });

  it('불과 번개만 비춘다. 얼음과 속성 없는 기술은 비추지 못한다', () => {
    const ways: [ClassId, SkillId][] = [['mage', 'fire'], ['mage', 'ember'], ['mage', 'thunder'], ['taoist', 'judge'], ['mage', 'frost'], ['mage', 'mana'], ['taoist', 'heal']];
    for (const [who, id] of ways) {
      const b = shade();
      const d = foe(b, DARK);
      if (id === 'mana') hero(b, 'mage').mp = 10;
      // 천벌에 무너지거나 얼음이 깨지는 연계가 끼지 않게, 비추는 것은 싸움닭에게 쓴다
      const to = SKILLS[id].target === 'ally' ? hero(b, 'warrior') : foe(b, BARE);
      const got = shares(b, [who, 'rogue'], { [who]: cast(hero(b, who), id, to), rogue: hit(d) });
      const elem = SKILLS[id].blow?.elem;
      (elem === 'fire' || elem === 'bolt' ? bright : dark)(got.rogue, id);
    }
  });

  it('불칼과 천둥기도도 비추고, 십자베기는 비추지 못한다', () => {
    const ways = [['flamesword', 'warrior', 'mage', bright], ['stormcall', 'mage', 'taoist', null], ['cross', 'warrior', 'rogue', dark]] as const;
    for (const [combo, one, two, want] of ways) {
      const b = shade();
      const d = foe(b, DARK);
      const last = PARTY.find((id) => id !== one && id !== two)!;
      b.momentum = 100;
      const got = shares(b, [last], { [one]: does({ kind: 'combo', combo, mate: two, target: foe(b, BARE).uid }), [last]: hit(d) });
      // 천둥기도는 쇠약도 함께 걸어 온전한 것보다 더 듣는다
      if (want) want(got[last], combo);
      else expect(got[last], combo).toBeGreaterThan(1);
    }
  });

  it('오골계가 둘이면 한 번 비춘 빛이 둘 다 비춘다', () => {
    const b = ring(['silkie', 'silkie', 'gamecock']);
    const [w, r] = mates(b, 'warrior', 'rogue') as [Unit, Unit];
    freeze(b);
    const base = [plain(b, w, foe(b, 2)), plain(b, r, foe(b, 2))];
    queue(hero(b, 'mage'), w, r);
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)), warrior: hit(foe(b)), rogue: hit(foe(b, 1)) });
    bright(sum(damage(part(ev, w), foe(b), 'hit')) / base[0]!);
    bright(sum(damage(part(ev, r), foe(b, 1), 'hit')) / base[1]!);
  });

  it('별똥별은 떨어지며 스스로 비춘다', () => {
    const b = shade();
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    const ev = still(b);
    expect(damage(ev, foe(b, BARE), 'skill')).toHaveLength(1);
    expect(near(sum(damage(ev, foe(b, DARK), 'skill')) / sum(damage(ev, foe(b, BARE), 'skill')), 1, 0.17)).toBe(true);
  });
});

describe('바람개비 닭의 한쪽 보기', () => {
  const { by } = TRAITS.vane;
  const ROWS: ClassId[][] = [['warrior', 'rogue'], ['mage', 'taoist']];
  const [VANE, BARE] = [0, 1];
  const yard = (heroes: ClassId[] = PARTY, seed = 7): Battle => ring(['vanecock', 'gamecock'], heroes, seed);
  /** 이 사람이 칠 때 싸움닭에 견준 배율. 적의 자세는 보통으로 놓고 견준다 */
  const edge = (b: Battle, id: ClassId): number => {
    foe(b, BARE).stance = 'normal';
    return blow(b, hero(b, id), foe(b, VANE)) / blow(b, hero(b, id), foe(b, BARE));
  };
  /** 지금 보고 있는 줄. 더 아프게 치지 못하는 쪽이다 */
  const facing = (b: Battle): 0 | 1 => {
    const [w, m] = [edge(b, 'warrior'), edge(b, 'mage')];
    expect([w, m].map((n) => Math.round(n * 100) / 100).sort()).toEqual([1, by]);
    return w > m ? 1 : 0;
  };

  it('턴마다 한 줄씩 번갈아 보고, 등진 줄의 두 사람만 더 아프게 친다', () => {
    for (const seed of SEEDS) {
      const b = yard(PARTY, seed);
      let was = facing(b);
      for (let i = 0; i < 6; i++) {
        for (const row of [0, 1] as const) for (const id of ROWS[row]!) expect(edge(b, id), `${seed} ${i} ${id}`).toBeCloseTo(row === was ? 1 : by);
        turn(b);
        const now = facing(b);
        expect(now, `${seed} ${i}`).toBe(1 - was);
        was = now;
      }
    }
  });

  it('기본 공격도 휩쓰는 기술도 보고 있는 줄에만 간다', () => {
    const seen = new Set<string>();
    for (const seed of SEEDS) {
      const b = yard(PARTY, seed);
      const u = foe(b, VANE);
      for (let i = 0; i < 8; i++) {
        const [row, what] = [facing(b), plan(u)!];
        const got = bites(turn(b), u);
        expect(got.length, `${seed} ${i} ${what}`).toBeGreaterThan(0);
        for (const id of got) expect(ROWS[row], `${seed} ${i} ${what}`).toContain(id);
        if (what === 'vanewhirl') expect([...got].sort()).toEqual([...ROWS[row]!].sort());
        seen.add(`${what} ${row}`);
      }
    }
    expect([...seen].sort()).toEqual(['attack 0', 'attack 1', 'vanewhirl 0', 'vanewhirl 1']);
  });

  it('닭이 움직이기 앞에 치든 뒤에 치든 그 턴의 등은 그대로다', () => {
    for (const early of [true, false]) for (const seed of SEEDS) {
      const b = yard(PARTY, seed);
      const u = foe(b, VANE);
      const row = facing(b);
      const base = Object.fromEntries(PARTY.map((id) => [id, plain(b, hero(b, id), foe(b, BARE))]));
      queue(...(early ? [] : [u]), ...mates(b, ...PARTY), ...(early ? [u] : []));
      const ev = turn(b, Object.fromEntries(PARTY.map((id) => [id, hit(u)])));
      for (const id of PARTY) {
        const got = sum(damage(part(ev, hero(b, id)), u, 'hit')) / base[id]!;
        expect(near(got, ROWS[row]!.includes(id) ? 1 : by, 0.09), `${seed} ${id} ${got}`).toBe(true);
      }
    }
  });

  it('보고 있는 줄에 아무도 없으면 헛돌고, 있는 줄을 볼 때만 친다', () => {
    for (const [i, heroes] of ROWS.entries()) {
      const b = yard(heroes);
      const u = foe(b, VANE);
      const got = Array.from({ length: 8 }, () => {
        const seen = Math.abs(edge(b, heroes[0]!) - 1) < 0.01;
        return [seen, bites(turn(b), u).length > 0];
      });
      for (const [seen, bit] of got) expect(bit, `${i}`).toBe(seen);
      expect(got.map(([seen]) => seen)).toEqual(got.map((_, n) => got[0]![0] === (n % 2 === 0)));
    }
  });
});

describe('꽹과리의 울림', () => {
  const { by } = TRAITS.clang;
  const band = (mobs: DenMob[] = ['gongpan', 'gamecock', 'jegi'], heroes: ClassId[] = PARTY, seed = 7): Battle => ring(mobs, heroes, seed);
  /** 적마다 이번 턴에 잃은 체력 */
  function lost(b: Battle, orders: Orders): { ev: BattleEvent[]; lost: number[] } {
    const had = foes(b).map((u) => u.hp);
    const ev = still(b, orders);
    honest(b, ev);
    return { ev, lost: foes(b).map((u, i) => had[i]! - Math.max(0, u.hp)) };
  }
  const close = (got: number, want: number, note = ''): void => expect(Math.abs(got - want), `${note} ${got} ↔ ${want}`).toBeLessThanOrEqual(1);

  it('맞아서 깎인 체력의 정해진 몫이 곁의 적 모두에게 울린다', () => {
    for (const seed of SEEDS) {
      const b = band(undefined, PARTY, seed);
      const [gong, a, c] = lost(b, { warrior: hit(foe(b)) }).lost;
      expect(gong).toBeGreaterThan(20);
      close(a!, gong! * by, `${seed}`);
      close(c!, gong! * by, `${seed}`);
    }
  });

  it('곁의 적을 친 것은 꽹과리에게도 다른 적에게도 울리지 않는다', () => {
    const b = band();
    const got = lost(b, { warrior: hit(foe(b, 1)) }).lost;
    expect(got[1]).toBeGreaterThan(0);
    expect([got[0], got[2]]).toEqual([0, 0]);
  });

  it('방어도와 자세가 있는 적에게도 깎인 몫 그대로 울린다', () => {
    const b = band();
    foe(b, 1).def = 500;
    const go = (): number[] => {
      freeze(b);
      foe(b, 2).stance = 'guard';
      const had = foes(b).map((u) => u.hp);
      turn(b, { warrior: hit(foe(b)) });
      return foes(b).map((u, i) => had[i]! - u.hp);
    };
    const [gong, a, c] = go();
    close(a!, gong! * by, '방어도');
    close(c!, gong! * by, '수비');
  });

  it('남은 체력보다 세게 쳐도 실제로 깎인 만큼만 울린다', () => {
    const b = band();
    foe(b).hp = 10;
    const { ev, lost: got } = lost(b, { warrior: hit(foe(b)) });
    expect([fell(ev, foe(b)), got[0]]).toEqual([true, 10]);
    close(got[1]!, 10 * by);
    close(got[2]!, 10 * by);
  });

  it('울림이 다른 꽹과리를 거쳐 다시 울리지 않는다', () => {
    const b = band(['gongpan', 'gongpan', 'gamecock']);
    const { ev, lost: got } = lost(b, { warrior: hit(foe(b)) });
    // 맞은 것은 한 번만 다치고, 싸움닭에게는 한 번만 울린다
    expect(damage(ev, foe(b))).toHaveLength(1);
    close(got[2]!, got[0]! * by);
  });

  it('모두를 때리는 기술은 꽹과리마다 제가 맞은 몫을 울린다', () => {
    const b = band(['gongpan', 'gamecock']);
    const u = foe(b, 1);
    const { ev, lost: got } = lost(b, { mage: cast(hero(b, 'mage'), 'thunder') });
    const own = damage(ev, u, 'skill').reduce((a, c) => Math.max(a, c), 0);
    close(got[1]!, own + got[0]! * by);
  });

  it('이어 치면 한 대마다 울린다', () => {
    const b = band(['gongpan', 'gamecock']);
    const { ev, lost: got } = lost(b, { warrior: cast(hero(b, 'warrior'), 'double', foe(b)) });
    expect(damage(ev, foe(b))).toHaveLength(3);
    expect(Math.abs(got[1]! - got[0]! * by)).toBeLessThanOrEqual(3);
  });

  it('빗나가면 울리지 않는다', () => {
    const b = band();
    foe(b).evade = 1;
    expect(lost(b, { warrior: hit(foe(b)) }).lost).toEqual([0, 0, 0]);
  });

  it('울림에 쓰러진 적은 쓰러진 것으로 남고 이긴 수에 든다', () => {
    const b = band();
    const u = frail(foe(b, 1));
    const { ev } = lost(b, { warrior: hit(foe(b)) });
    expect([fell(ev, u), living(b, 'enemy').includes(u), b.slain]).toEqual([true, false, ['gamecock']]);
  });

  it('울림으로 마지막 적까지 쓰러지면 그 자리에서 이긴다', () => {
    const b = band(['gongpan', 'gamecock']);
    // 싸움닭은 울림 한 번에 쓰러질 만큼만 남긴다
    foe(b).hp = 10;
    frail(foe(b, 1));
    lost(b, { warrior: hit(foe(b)) });
    expect([b.over, [...b.slain].sort()]).toEqual(['win', ['gamecock', 'gongpan']]);
  });

  it('곁에 아무도 없으면 저만 다친다', () => {
    const b = band(['gongpan']);
    const { ev } = lost(b, { warrior: hit(foe(b)) });
    expect(damage(ev, foe(b))).toHaveLength(1);
  });
});
