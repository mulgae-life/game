import { describe, expect, it } from 'vitest';
import { canAct, forecast, has, living, poised, unitOf } from '../src/core/battle';
import { openBattle } from '../src/core/run';
import type { Battle, BattleEvent, ClassId, ComboId, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { MOB_SKILLS, STANCE_IDS, STANCES } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { all, at, blow, cast, damage, does, fell, foe, frail, hardy, hero, hit, near, PARTY, plan, quick, REST, rule, stage, sum, tough, turn, used } from './kit';
import { autoAll, outfit, place, squad } from './play';

describe('가위바위 원숭이', () => {
  const d = rule('rpsmonkey', 'hands');
  const HANDS = [0, 1, 2] as const;
  /** 이 손을 이기는 자세와 이 손에 지는 자세. 손은 저 다음 것을 이긴다 */
  const winner = (hand: number): StanceId => d.hands[(hand + 2) % 3]!.pose;
  const loser = (hand: number): StanceId => d.hands[(hand + 1) % 3]!.pose;
  const same = (hand: number): StanceId => d.hands[hand]!.pose;
  const handOf = (stance: StanceId): number => d.hands.findIndex((h) => h.pose === stance);
  const [ROCK, SCISSORS, PAPER] = ['assault', 'first', 'guard'].map((s) => handOf(s as StanceId)) as [number, number, number];

  const open = (heroes: ClassId[] = PARTY, seed = 7): Battle => hardy(tough(stage({ heroes, mobs: ['rpsmonkey'], boss: 'rpsmonkey', seed })));
  /** 원숭이가 이번 턴에 이 손을 내고 가만히 있게 한다. 판도 정해 둔다 */
  function set(b: Battle, hand: number, ours = 0, theirs = 0): Battle {
    const u = foe(b);
    Object.assign(u.mem, { hand, gauge: ours, lost: theirs });
    Object.assign(u, { stance: same(hand), plan: { kind: 'idle' } });
    return b;
  }
  const rounds = (b: Battle): { ours: number; theirs: number } => ({ ours: foe(b).mem.gauge ?? 0, theirs: foe(b).mem.lost ?? 0 });
  const shown = (b: Battle): number => foe(b).mem.hand!;
  const wait = (stance: StanceId): Order => does({ kind: 'rest' }, stance);
  /** 사람마다 이 자세로 쉰다 */
  const pose = (b: Battle, stances: Partial<Record<ClassId, StanceId>>): BattleEvent[] =>
    turn(b, Object.fromEntries(living(b, 'ally').map((u) => [u.uid, wait(stances[u.cls!] ?? 'normal')])));
  /** 앞에서부터 차례로 이 자세를 잡는다 */
  const lineup = (b: Battle, ...stances: StanceId[]): BattleEvent[] =>
    pose(b, Object.fromEntries(living(b, 'ally').map((u, i) => [u.uid, stances[i] ?? 'normal'])));

  /** 설계의 말대로 셈한 한 턴. line은 나선 사람들의 자세를 나선 차례대로, able은 자세를 고를 수 있던 사람의 수다. 아무도 안 냈으면 다음 손은 null이다 */
  function drawn(hand: number, line: StanceId[], able: number): { won: number; next: number | null } {
    const played = line.map(handOf).filter((h) => h >= 0);
    const count = (h: number): number => played.filter((x) => x === h).length;
    const top = Math.max(...HANDS.map(count));
    return {
      won: count(handOf(winner(hand))) * 2 > able ? 1 : count(handOf(loser(hand))) * 2 > able ? -1 : 0,
      next: played.length === 0 ? null : played.filter((h) => count(h) === top).at(-1)!,
    };
  }

  // ───────── 손과 자세 ─────────

  it('맹공은 바위, 선공은 가위, 수비는 보다. 바위는 가위를, 가위는 보를, 보는 바위를 이긴다', () => {
    expect(d.hands.map((h) => [h.pose, h.name])).toEqual([['assault', '바위'], ['first', '가위'], ['guard', '보']]);
    expect([winner(ROCK), winner(SCISSORS), winner(PAPER)]).toEqual(['guard', 'assault', 'first']);
    expect([loser(ROCK), loser(SCISSORS), loser(PAPER)]).toEqual(['first', 'guard', 'assault']);
  });

  it('첫 턴의 손은 운이다', () => {
    const seen = new Set(Array.from({ length: 30 }, (_, i) => shown(open(PARTY, i + 1))));
    expect([...seen].sort()).toEqual([...HANDS]);
  });

  it('턴을 시작할 때 낼 손이 머리 위에 뜨고, 자세와 기술이 그 손을 따른다', () => {
    const skills = new Set<number>();
    for (const seed of [3, 4, 5]) {
      const b = open(PARTY, seed);
      const u = foe(b);
      for (let i = 0; i < 30; i++) {
        const mine = d.hands[shown(b)]!;
        expect([u.stance, u.tell?.text.includes(mine.name)], `씨앗 ${seed}, ${i + 1}턴`).toEqual([mine.pose, true]);
        expect(['attack', mine.skill], `씨앗 ${seed}, ${i + 1}턴`).toContain(plan(u));
        if (plan(u) === mine.skill) skills.add(shown(b));
        Object.assign(u.mem, { gauge: 0, lost: 0 });
        // 우리 손을 돌려 가며 내어 원숭이의 손도 돌게 한다
        pose(b, { mage: d.hands[i % 3]!.pose });
      }
    }
    expect(skills.size).toBe(3);
  });

  // ───────── 한 판과 다음 손 ─────────

  it('자세의 모든 짝에서, 절반을 넘겨야 한 판이고 다음 손은 가장 많이 낸 손이다', () => {
    const POSES = STANCE_IDS;
    let [won, lost, tied] = [0, 0, 0];
    for (const size of [1, 2, 3, 4]) {
      const b = open(PARTY.slice(0, size));
      const u = foe(b);
      for (let n = 0; n < POSES.length ** size; n++) {
        const stances = Array.from({ length: size }, (_, i) => POSES[Math.floor(n / POSES.length ** i) % POSES.length]!);
        for (const hand of HANDS) {
          set(b, hand, 1, 1);
          lineup(b, ...stances);
          const line = b.line.map((uid) => unitOf(b, uid).stance);
          const want = drawn(hand, line, size);
          const where = `${d.hands[hand]!.name}에 ${line.join(', ')}`;
          expect(rounds(b), where).toEqual({ ours: want.won > 0 ? 2 : 1, theirs: want.won < 0 ? 2 : 1 });
          if (want.next !== null) expect(shown(b), where).toBe(want.next);
          expect([u.stance, u.mem.down ?? 0], where).toEqual([same(shown(b)), 0]);
          won += Number(want.won > 0);
          lost += Number(want.won < 0);
          tied += Number(want.won === 0);
        }
      }
    }
    expect(Math.min(won, lost, tied)).toBeGreaterThan(50);
  });

  it('넷 가운데 둘이 이기면 비기고, 셋이 이기면 한 판이다', () => {
    for (const hand of HANDS) {
      const b = open();
      const w = winner(hand);
      lineup(set(b, hand), w, w);
      expect(rounds(b), `${hand}`).toEqual({ ours: 0, theirs: 0 });
      lineup(set(b, hand), w, w, w);
      expect(rounds(b), `${hand}`).toEqual({ ours: 1, theirs: 0 });
    }
  });

  it('넷 가운데 둘이 지면 비기고, 셋이 지면 원숭이가 한 판을 딴다', () => {
    for (const hand of HANDS) {
      const b = open();
      const l = loser(hand);
      lineup(set(b, hand), l, l);
      expect(rounds(b), `${hand}`).toEqual({ ours: 0, theirs: 0 });
      lineup(set(b, hand), l, l, l);
      expect(rounds(b), `${hand}`).toEqual({ ours: 0, theirs: 1 });
    }
  });

  it('이긴 사람이 진 사람보다 많아도 절반을 넘지 못하면 비긴다', () => {
    for (const hand of HANDS) {
      const b = open();
      lineup(set(b, hand), winner(hand), winner(hand), loser(hand), same(hand));
      expect(rounds(b), `${hand}`).toEqual({ ours: 0, theirs: 0 });
      lineup(set(b, hand), loser(hand), loser(hand), winner(hand), same(hand));
      expect(rounds(b), `${hand}`).toEqual({ ours: 0, theirs: 0 });
    }
  });

  it('반격 자세는 손을 내지 않은 것이지만 절반을 셀 때는 든다', () => {
    const b = open();
    const w = winner(ROCK);
    lineup(set(b, ROCK), w, w, 'counter', 'counter');
    expect([rounds(b), shown(b)]).toEqual([{ ours: 0, theirs: 0 }, handOf(w)]);
    lineup(set(b, ROCK), w, w, w, 'counter');
    expect(rounds(b)).toEqual({ ours: 1, theirs: 0 });
  });

  it('굳거나 겁먹거나 홀려 자세를 고를 수 없던 사람은 절반을 셀 때 빼고, 고른 자세도 손이 아니다', () => {
    for (const s of ['stun', 'fear', 'charm'] as const) {
      const [w, l] = [winner(ROCK), loser(ROCK)];
      const go = (locked: ClassId[], ...stances: StanceId[]): Battle => {
        const b = set(open(), ROCK);
        for (const c of locked) hero(b, c).status[s] = 2;
        lineup(b, ...stances);
        return b;
      };
      // 남은 셋 가운데 둘은 절반을 넘는다. 넷으로 세면 넘지 못한다
      expect(rounds(go(['taoist'], w, w, 'normal', 'normal')), s).toEqual({ ours: 1, theirs: 0 });
      expect(rounds(go(['taoist'], l, l, 'normal', 'normal')), s).toEqual({ ours: 0, theirs: 1 });
      expect(rounds(go(['mage', 'taoist'], w, 'normal', 'normal', 'normal')), s).toEqual({ ours: 0, theirs: 0 });
      expect(rounds(go(['rogue', 'mage', 'taoist'], w, 'normal', 'normal', 'normal')), s).toEqual({ ours: 1, theirs: 0 });
      // 고르지 못한 사람이 셋이면 다음 손도 그 셋을 보지 않는다
      const b = go(['rogue', 'mage', 'taoist'], 'first', 'guard', 'guard', 'guard');
      expect([shown(b), rounds(b)], s).toEqual([SCISSORS, { ours: 0, theirs: 1 }]);
    }
  });

  it('쓰러져 있는 사람은 세지 않는다', () => {
    const b = open();
    for (const c of ['mage', 'taoist'] as const) hero(b, c).hp = 0;
    pose(set(b, ROCK), { warrior: winner(ROCK), rogue: winner(ROCK) });
    expect(rounds(b)).toEqual({ ours: 1, theirs: 0 });
    pose(set(b, ROCK), { warrior: winner(ROCK) });
    expect(rounds(b)).toEqual({ ours: 0, theirs: 0 });
  });

  it('같은 수면 자세가 아니라 실제로 나중에 나선 사람의 손을 낸다', () => {
    // 수비는 보통 맨 나중이지만, 호령은 수비 자세로 써도 맨 먼저 나간다
    const b = open(['warrior', 'mage']);
    const roar = cast(hero(b, 'warrior'), 'roar', undefined, 1, 'guard');
    turn(set(b, SCISSORS), { warrior: roar, mage: wait('assault') });
    expect([b.went.map((x) => x.uid), shown(b)]).toEqual([['warrior', 'mage'], ROCK]);
    turn(set(b, SCISSORS), { warrior: wait('guard'), mage: wait('assault') });
    expect([b.went.map((x) => x.uid), shown(b)]).toEqual([['mage', 'warrior'], PAPER]);
  });

  it('같은 수인 손끼리만 견준다. 하나뿐인 손은 맨 나중에 나섰어도 내지 않는다', () => {
    const b = open();
    pose(set(b, ROCK), { warrior: 'first', rogue: 'first', mage: 'assault', taoist: 'guard' });
    expect([b.line.at(-1), shown(b)]).toEqual(['taoist', SCISSORS]);
  });

  it('아무도 내지 않았으면 다음 손은 운이다', () => {
    for (const idle of ['normal', 'counter'] as const) {
      const seen = new Set<number>();
      for (let seed = 1; seed <= 30; seed++) {
        const b = open(PARTY, seed);
        lineup(set(b, ROCK), idle, idle, idle, idle);
        expect(rounds(b)).toEqual({ ours: 0, theirs: 0 });
        seen.add(shown(b));
      }
      expect([...seen].sort(), idle).toEqual([...HANDS]);
    }
  });

  // ───────── 무엇을 하든 손이다 ─────────

  it('치든 쉬든 고치든 물건을 쓰든 자세가 손이다', () => {
    const w = winner(ROCK);
    const acts: [string, (b: Battle) => Order][] = [
      ['치기', (b) => hit(foe(b), w)],
      ['쉬기', () => wait(w)],
      ['고치기', (b) => cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior'), 1, w)],
      ['상태 걸기', (b) => cast(hero(b, 'taoist'), 'curse', foe(b), 1, w)],
      ['물건', () => does({ kind: 'item', item: 'meat', target: 'warrior' }, w)],
    ];
    for (const [name, act] of acts) {
      const b = open(['warrior', 'taoist']);
      turn(set(b, ROCK), { warrior: wait(w), taoist: act(b) });
      expect([rounds(b), shown(b)], name).toEqual([{ ours: 1, theirs: 0 }, handOf(w)]);
    }
  });

  it('빗나가도, 이어 쳐도, 분신이 따라 해도 한 사람의 손 하나다', () => {
    const w = winner(PAPER);
    const cases: [string, (b: Battle) => Order][] = [
      ['빗나감', (b) => (Object.assign(foe(b), { evade: 1 }), hit(foe(b), w))],
      ['분신', (b) => ((hero(b, 'rogue').status.echo = 3), hit(foe(b), w))],
      ['이어 치기', (b) => ((hero(b, 'rogue').status.double = 3), hit(foe(b), w))],
    ];
    for (const [name, act] of cases) {
      const b = open(['warrior', 'rogue']);
      const ev = turn(set(b, PAPER), { rogue: act(b) });
      expect(name === '빗나감' ? all(ev, 'miss').length : damage(ev, foe(b)).length, name).toBeGreaterThan(name === '빗나감' ? 0 : 1);
      // 둘 가운데 하나는 절반을 넘지 못한다
      expect([rounds(b), shown(b)], name).toEqual([{ ours: 0, theirs: 0 }, handOf(w)]);
    }
  });

  it('합격기를 쓴 사람과 짝은 저마다 제 자세로 손을 낸다', () => {
    const pairs: [ComboId, ClassId, ClassId][] = [['cross', 'warrior', 'rogue'], ['bulwark', 'warrior', 'taoist'], ['lifeline', 'rogue', 'taoist']];
    for (const [combo, x, y] of pairs) {
      const third = PARTY.find((c) => c !== x && c !== y)!;
      const go = (a: StanceId, c: StanceId): Battle => {
        const b = open([x, y, third]);
        b.momentum = 100;
        const ev = turn(set(b, ROCK), { [x]: does({ kind: 'combo', combo, mate: y, target: foe(b).uid }, a), [y]: wait(c) });
        expect(all(ev, 'combo').length, combo).toBe(1);
        return b;
      };
      expect(rounds(go(winner(ROCK), winner(ROCK))), combo).toEqual({ ours: 1, theirs: 0 });
      expect(rounds(go(winner(ROCK), 'normal')), combo).toEqual({ ours: 0, theirs: 0 });
      expect(rounds(go(loser(ROCK), loser(ROCK))), combo).toEqual({ ours: 0, theirs: 1 });
    }
  });

  it('반격으로 되받아쳐도 손을 낸 것이 아니다', () => {
    const b = open(['warrior', 'mage']);
    set(b, ROCK);
    foe(b).plan = { kind: 'attack', target: 'warrior' };
    const ev = turn(b, { warrior: hit(foe(b), 'counter'), mage: wait('first') });
    expect(all(ev, 'melee').some((e) => e.uid === 'warrior' && e.counter)).toBe(true);
    expect([rounds(b), shown(b)]).toEqual([{ ours: 0, theirs: 0 }, SCISSORS]);
  });

  it('별똥별이 떨어지는 턴에는 부른 사람의 손으로 세지 않는다', () => {
    const b = open(['warrior', 'mage']);
    const w = winner(ROCK);
    turn(set(b, ROCK), { warrior: wait(w), mage: cast(hero(b, 'mage'), 'meteor', undefined, 1, w) });
    // 부른 턴에는 자세대로 손을 냈다
    expect(rounds(b)).toEqual({ ours: 1, theirs: 0 });
    const ev = turn(set(b, ROCK), { warrior: wait(w), mage: wait('counter') });
    expect([all(ev, 'skill').some((e) => e.skill === 'meteor' && e.echo), rounds(b)]).toEqual([true, { ours: 0, theirs: 0 }]);
  });

  it('나서고 나서 쓰러진 사람의 손은 센다', () => {
    const b = open(['warrior', 'mage']);
    const w = frail(quick(hero(b, 'warrior')));
    set(b, ROCK);
    Object.assign(foe(b), { atk: 10_000, plan: { kind: 'attack', target: 'warrior' } });
    const ev = turn(b, { warrior: wait('assault'), mage: wait('normal') });
    expect([fell(ev, w), b.went.some((x) => x.uid === 'warrior'), shown(b)]).toEqual([true, true, ROCK]);
  });

  it('나서기 전에 쓰러진 사람의 손은 세지 않는다', () => {
    const b = open(['warrior', 'mage']);
    const w = frail(hero(b, 'warrior'));
    quick(hero(b, 'mage'));
    set(b, ROCK);
    Object.assign(foe(b), { atk: 10_000, plan: { kind: 'attack', target: 'warrior' }, spd: 5_000 });
    const ev = turn(b, { warrior: wait('guard'), mage: wait('first') });
    expect([fell(ev, w), b.went.some((x) => x.uid === 'warrior'), shown(b)]).toEqual([true, false, SCISSORS]);
  });

  it('자세를 고를 수 있던 사람이 도중에 쓰러져도 절반을 셀 때는 든다', () => {
    const b = open();
    const r = frail(hero(b, 'rogue'));
    set(b, ROCK);
    Object.assign(foe(b), { atk: 10_000, plan: { kind: 'attack', target: 'rogue' }, spd: 5_000 });
    const ev = turn(b, { warrior: wait(winner(ROCK)), mage: wait(winner(ROCK)), rogue: wait('normal'), taoist: wait('normal') });
    // 넷 가운데 둘이 이겼다. 한 사람을 잃은 덕에 한 판을 따지는 않는다
    expect([fell(ev, r), rounds(b)]).toEqual([true, { ours: 0, theirs: 0 }]);
  });

  it('같은 수일 때 합격기의 짝은 함께 나선 때에 나선 것으로 친다', () => {
    const b = open(['warrior', 'rogue', 'mage']);
    b.momentum = 100;
    set(b, SCISSORS);
    const ev = turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }), rogue: wait('guard'), mage: wait('assault') });
    expect([all(ev, 'combo').length, b.went.map((x) => x.uid), shown(b)]).toEqual([1, ['warrior', 'rogue', 'mage'], ROCK]);
  });

  // ───────── 피해 ─────────

  /** 손을 내지 않는 여느 적으로 바꾼 것. 자세와 방어는 그대로다 */
  const plainly = (u: Unit): Unit => ({ ...u, mob: 'anemone', mem: {} });
  const rateOf = (hand: number, stance: StanceId): number => (stance === winner(hand) ? d.wins : stance === loser(hand) ? d.loses : 1);

  it('이긴 자세는 더 아프게, 진 자세는 덜 아프게 때리고 나머지는 그대로다', () => {
    expect([d.wins > 1, d.loses < 1]).toEqual([true, true]);
    for (const hand of HANDS) {
      const b = set(open(), hand);
      for (const c of PARTY) {
        for (const stance of STANCE_IDS) {
          const [got, base] = [blow(b, hero(b, c), foe(b), stance), blow(b, hero(b, c), plainly(foe(b)), stance)];
          expect(near(got, base * rateOf(hand, stance), 0.002), `${hand}, ${c}, ${stance}: ${got / base}`).toBe(true);
        }
      }
    }
  });

  it('기본 공격도 기술도 예상 피해에 뜬 만큼 실제로 다친다', () => {
    const skills: [ClassId, SkillId | null][] = [['warrior', null], ['warrior', 'quake'], ['rogue', 'backstab'], ['mage', 'fire'], ['taoist', null]];
    for (const hand of HANDS) {
      for (const [cls, id] of skills) {
        const guess = (stance: StanceId): { want: number; got: number } => {
          const b = set(open(), hand);
          const [u, x] = [hero(b, cls), foe(b)];
          const order = id ? cast(u, id, x, 1, stance) : hit(x, stance);
          const want = forecast(b, u, order)!;
          return { want, got: sum(damage(turn(b, { [cls]: order }), x)) };
        };
        const base = guess('normal');
        for (const stance of ['assault', 'first', 'guard'] as const) {
          const { want, got } = guess(stance);
          const where = `${hand}, ${id ?? cls}, ${stance}`;
          expect(near(got, want, 0.08), where).toBe(true);
          expect(near(want / base.want, STANCES[stance].deal * rateOf(hand, stance), 0.02), `${where}: ${want / base.want}`).toBe(true);
        }
      }
    }
  });

  it('이기고 지는 것은 우리가 주는 피해에만 듣고, 맞는 피해는 그대로다', () => {
    for (const hand of HANDS) {
      const b = set(open(), hand);
      for (const stance of STANCE_IDS) {
        const w = Object.assign(hero(b, 'warrior'), { stance });
        expect(near(blow(b, foe(b), w), blow(b, plainly(foe(b)), w), 0.001), `${hand}, ${stance}`).toBe(true);
      }
    }
  });

  // ───────── 세 판 ─────────

  const win = (b: Battle): BattleEvent[] => lineup(b, ...PARTY.map(() => winner(shown(b))));
  const lose = (b: Battle): BattleEvent[] => lineup(b, ...PARTY.map(() => loser(shown(b))));

  it('판이 바뀔 때마다 알리고, 알린 수가 실제와 같다', () => {
    const b = open();
    const ev = win(set(b, ROCK));
    expect(all(ev, 'gauge')).toEqual([{ t: 'gauge', uid: foe(b).uid, now: 1, up: true }]);
    expect(all(lineup(set(b, ROCK, 1)), 'gauge')).toEqual([]);
  });

  it('우리가 세 판을 먼저 따면 원숭이가 무너지고 양쪽 판이 지워진다', () => {
    const b = open();
    const u = foe(b);
    for (let n = 1; n < d.rounds; n++) {
      win(set(b, ROCK, n - 1, d.rounds - 1));
      expect([rounds(b), u.mem.down ?? 0, has(u, 'broken')], `${n}판`).toEqual([{ ours: n, theirs: d.rounds - 1 }, 0, false]);
    }
    const ev = win(set(b, ROCK, d.rounds - 1, d.rounds - 1));
    expect([rounds(b), has(u, 'broken'), plan(u), u.tell?.text]).toEqual([{ ours: 0, theirs: 0 }, true, 'idle', d.down]);
    expect(all(ev, 'gauge').at(-1)?.now).toBe(0);
  });

  it('적힌 턴만큼 아무것도 하지 않고 더 아프게 맞다가 일어나 다시 손을 낸다', () => {
    const b = open();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    win(set(b, ROCK, d.rounds - 1));
    for (let i = 0; i < d.falls; i++) {
      const base = blow(b, w, { ...plainly(u), status: {} }, 'normal');
      expect([plan(u), u.stance, has(u, 'broken'), near(blow(b, w, u, 'normal'), base * STATUSES.broken.takes, 0.002)], `${i + 1}턴`).toEqual(['idle', 'normal', true, true]);
      const ev = turn(b, { warrior: hit(u) });
      expect([damage(ev, u).length, living(b, 'ally').flatMap((x) => damage(ev, x))], `${i + 1}턴`).toEqual([1, []]);
    }
    expect([u.mem.down ?? 0, has(u, 'broken'), u.stance, u.tell?.text === d.down]).toEqual([0, false, same(shown(b)), false]);
    win(set(b, shown(b)));
    expect(rounds(b)).toEqual({ ours: 1, theirs: 0 });
  });

  it('무너진 턴에는 판정도 쉬어, 이기는 손도 지는 손도 피해를 바꾸지 않고 판이 없다', () => {
    for (const stance of STANCE_IDS) {
      const b = open();
      win(set(b, ROCK, d.rounds - 1));
      const u = foe(b);
      expect(near(blow(b, hero(b, 'warrior'), u, stance), blow(b, hero(b, 'warrior'), plainly(u), stance), 0.002), stance).toBe(true);
      for (let i = 0; i < d.falls; i++) {
        lineup(b, stance, stance, stance, stance);
        expect(rounds(b), `${stance}, ${i + 1}턴`).toEqual({ ours: 0, theirs: 0 });
      }
    }
  });

  it('무너진 턴에 낸 손은 일어난 뒤의 손을 바꾸지 않는다', () => {
    for (const seed of [1, 2, 3, 4, 5, 6]) {
      const woke = STANCE_IDS.map((stance) => {
        const b = open(PARTY, seed);
        win(set(b, ROCK, d.rounds - 1));
        for (let i = 0; i < d.falls; i++) lineup(b, stance, stance, stance, stance);
        return shown(b);
      });
      expect(new Set(woke).size, `씨앗 ${seed}: ${woke}`).toBe(1);
    }
  });

  it('이기는 자세로 쓴 천벌이 이미 무너뜨려 놓았어도 적힌 턴만큼 무너진다', () => {
    const b = open(['warrior', 'taoist']);
    const u = foe(b);
    turn(set(b, ROCK, d.rounds - 1), { warrior: wait('guard'), taoist: cast(hero(b, 'taoist'), 'judge', u, 1, 'guard') });
    for (let i = 0; i < d.falls; i++) {
      expect([plan(u), has(u, 'broken')], `${i + 1}턴`).toEqual(['idle', true]);
      turn(b);
    }
    expect([u.mem.down ?? 0, has(u, 'broken')]).toEqual([0, false]);
  });

  it('원숭이가 세 판을 따면 양쪽 판을 지우고, 다음 턴에 예고한 대로 모두를 덮친다', () => {
    const b = open();
    const u = foe(b);
    lose(set(b, ROCK, d.rounds - 1, d.rounds - 2));
    expect([rounds(b), plan(u) === d.gloat]).toEqual([{ ours: d.rounds - 1, theirs: d.rounds - 1 }, false]);
    lose(set(b, ROCK, d.rounds - 1, d.rounds - 1));
    expect([rounds(b), has(u, 'broken'), plan(u), u.tell]).toEqual([{ ours: 0, theirs: 0 }, false, d.gloat, { text: d.hint, tone: 'warn' }]);
    const ev = turn(b);
    expect([used(ev, u), PARTY.filter((c) => damage(ev, hero(b, c)).length > 0)]).toEqual([[d.gloat], PARTY]);
    expect(plan(u)).not.toBe(d.gloat);
    expect(MOB_SKILLS[d.gloat].reach).toBe('all');
  });

  it('덮치는 턴에는 이기는 손을 내도 지는 손을 내도 판이 없고, 낸 손을 기억하지도 않는다', () => {
    for (const seed of [1, 2, 3, 4, 5, 6]) {
      const after = STANCE_IDS.map((stance) => {
        const b = open(PARTY, seed);
        lose(set(b, ROCK, 0, d.rounds - 1));
        lineup(b, stance, stance, stance, stance);
        expect([rounds(b), plan(foe(b)) === d.gloat], stance).toEqual([{ ours: 0, theirs: 0 }, false]);
        return shown(b);
      });
      expect(new Set(after).size, `씨앗 ${seed}: ${after}`).toBe(1);
    }
  });

  it('덮치는 기술은 수비로 받으면 덜 아프다', () => {
    const b = open();
    const u = foe(b);
    lose(set(b, ROCK, 0, d.rounds - 1));
    u.atk = 5_000;
    const ev = pose(b, { warrior: 'guard' });
    const [a, c] = [sum(damage(ev, hero(b, 'warrior'))) / STANCES.guard.take, sum(damage(ev, hero(b, 'rogue')))];
    expect(a).toBeGreaterThan(0);
    expect(near(a, c, 0.2)).toBe(true);
  });

  it('비기거나 진 턴에도 이미 딴 판은 남는다', () => {
    const b = open();
    lineup(set(b, ROCK, 2, 1));
    expect(rounds(b)).toEqual({ ours: 2, theirs: 1 });
    lose(set(b, ROCK, 2, 1));
    expect(rounds(b)).toEqual({ ours: 2, theirs: 2 });
  });

  // ───────── 실제 싸움 ─────────

  it('실제 싸움에서도 설계대로 판이 쌓이고 다음 손이 정해진다', () => {
    let [turns, falls, gloats] = [0, 0, 0];
    for (const seed of [3, 4, 5, 6, 7, 8]) {
      const run = outfit(squad('warrior', 38, seed), 6);
      run.loop = 1;
      const b = openBattle(run, place(run, ['rpsmonkey']), false);
      const u = foe(b);
      for (let i = 0; i < 30 && !b.over; i++) {
        const [was, hand, resting] = [rounds(b), shown(b), Boolean(u.mem.down) || plan(u) === d.gloat];
        const able = living(b, 'ally').filter((x) => poised(x) && canAct(x)).length;
        const ev = turn(b, Object.fromEntries(Object.entries(autoAll(b)).map(([uid, o]) => [unitOf(b, uid).cls!, o])));
        if (b.over) break;
        // 누가 쓰러진 턴은 위에서 따로 본다
        if (all(ev, 'down').length > 0) continue;
        // 원숭이가 굳은 턴은 설계에 적히지 않았다
        if (all(ev, 'log').some((e) => e.text.startsWith(u.name) && e.text.includes('움직이지 못한다'))) continue;
        const where = `씨앗 ${seed}, ${i + 1}턴`;
        if (resting) {
          expect(rounds(b), where).toEqual(was);
          continue;
        }
        const want = drawn(hand, b.went.map((x) => unitOf(b, x.uid).stance), able);
        const [ours, theirs] = [was.ours + Number(want.won > 0), was.theirs + Number(want.won < 0)];
        const over = ours === d.rounds || theirs === d.rounds;
        expect([rounds(b), Boolean(u.mem.down), plan(u) === d.gloat], where).toEqual([over ? { ours: 0, theirs: 0 } : { ours, theirs }, ours === d.rounds, theirs === d.rounds]);
        if (!over && want.next !== null) expect(shown(b), where).toBe(want.next);
        turns += 1;
        falls += Number(ours === d.rounds);
        gloats += Number(theirs === d.rounds);
      }
    }
    expect(turns).toBeGreaterThan(20);
    expect(falls + gloats).toBeGreaterThan(0);
  });

  it('쉬기만 해도 자세를 잡지 않으면 판이 없다', () => {
    const b = open();
    turn(set(b, ROCK), Object.fromEntries(PARTY.map((c) => [c, REST])));
    expect([rounds(b), at(turn(set(b, ROCK)), { t: 'gauge' })]).toEqual([{ ours: 0, theirs: 0 }, -1]);
  });
});
