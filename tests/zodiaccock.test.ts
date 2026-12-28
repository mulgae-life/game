import { describe, expect, it } from 'vitest';
import { blockedBy, canAct, forecast, has, living, marchOf, unitOf } from '../src/core/battle';
import { openBattle } from '../src/core/run';
import type { Battle, ClassId, ComboId, Deed, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { MOB_SKILLS, SKILL_IDS, SKILLS, STANCE_IDS, STANCES } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { all, at, blow, cast, damage, does, fell, foe, frail, hardy, hero, hit, near, PARTY, plan, quick, REST, rule, stage, sum, tough, turn, used } from './kit';
import { autoAll, outfit, place, squad } from './play';

describe('외다리 닭', () => {
  const d = rule('dawncock', 'tilt');
  const { edge, shoves, most, hops, lone, braces, crew } = d;
  /** 멀리서 치는 기술. 도사는 천벌뿐이라 따로 본다 */
  const FAR: Partial<Record<ClassId, SkillId>> = { warrior: 'quake', rogue: 'backstab', mage: 'fire' };

  function open(heroes: ClassId[] = PARTY, seed = 7): Battle {
    const b = hardy(tough(stage({ heroes, mobs: ['dawncock'], boss: 'dawncock', seed })));
    for (const u of living(b, 'ally')) u.slots = FAR[u.cls!] ? [FAR[u.cls!]!] : [];
    return b;
  }
  const spot = (b: Battle): number => foe(b).mem.gauge ?? 0;
  const down = (b: Battle): number => foe(b).mem.down ?? 0;
  /** 가운데 쪽으로 n칸 돌아온 자리. 0을 지나치지 않는다 */
  const back = (x: number, n: number): number => Math.sign(x) * Math.max(0, Math.abs(x) - n);
  /** 아무도 밀지 않는 한 턴을 보내, 이만큼 기운 채로 새 턴을 시작한다. 버틸지는 이때 정해진다 */
  function lean(b: Battle, x: number): Battle {
    const u = foe(b);
    Object.assign(u.mem, { gauge: x + Math.sign(x) * (living(b, 'ally').length > 1 ? hops : lone), down: 0 });
    Object.assign(u, { status: {}, form: 0, hp: u.maxHp, plan: { kind: 'idle' } });
    turn(b);
    if (spot(b) !== x || down(b) > 0) throw new Error(`${x}칸에 세우지 못했다: ${spot(b)}`);
    return b;
  }
  const close = (b: Battle, stance: StanceId = 'normal'): Order => hit(foe(b), stance);
  const far = (b: Battle, c: ClassId, stance: StanceId = 'normal'): Order => {
    hero(b, c).mp = hero(b, c).maxMp;
    hero(b, c).cooldown = {};
    return cast(hero(b, c), FAR[c]!, foe(b), 1, stance);
  };
  const bracing = (b: Battle): boolean => /버티|버틴/.test(foe(b).tell?.text ?? '');

  /** 이 사람이 나서서 미는 칸. 앞이 +, 뒤가 -다 */
  function shoveOf({ cmd }: Deed, stance: StanceId): number {
    const n = stance === 'assault' ? shoves : 1;
    if (cmd.kind === 'attack') return -n;
    if (cmd.kind !== 'skill') return 0;
    const s = SKILLS[cmd.skill];
    if (!(s.blow || s.follows) || s.later) return 0;
    return s.reach === 'near' ? -n : n;
  }
  /** 설계의 말대로 그린 한 턴. list는 나선 차례대로 민 칸이다. fuzzy는 두 갈래로 읽히는 때다 */
  function drawn(from: number, list: number[], { braced = false, back: n = hops } = {}): { at: number; falls: 'back' | 'front' | null; fuzzy: boolean } {
    const side = Math.sign(from);
    let held = braced;
    const heard = list.filter((x) => {
      if (x === 0 || !held) return x !== 0;
      // 반대쪽에서 친 한 번은 버팀만 풀고 밀지는 않는다
      if (Math.sign(x) !== side) held = false;
      return false;
    });
    const cap = (x: number): number => Math.max(-most, Math.min(most, x));
    const pushed = sum(heard);
    const apart = cap(sum(heard.filter((x) => x > 0))) + cap(sum(heard.filter((x) => x < 0)));
    const to = back(from + cap(pushed), n);
    return { at: to, falls: to <= -edge ? 'back' : to >= edge ? 'front' : null, fuzzy: apart !== cap(pushed) };
  }

  // ───────── 미는 쪽과 칸 ─────────

  it('처음에는 가운데에 서 있다', () => {
    expect(spot(open())).toBe(0);
  });

  it('가까이서 친 사람은 뒤로, 멀리서 친 사람은 앞으로 한 칸 밀고 맹공이면 두 칸 민다', () => {
    for (const from of [-3, 3]) {
      for (const stance of STANCE_IDS.filter((s) => s !== 'counter')) {
        const n = stance === 'assault' ? shoves : 1;
        const b = open();
        const go = (c: ClassId, act: () => Order): number => {
          lean(b, from);
          turn(b, { [c]: act() });
          return spot(b) + 0;
        };
        for (const c of PARTY) expect(go(c, () => close(b, stance)), `${from}, ${c}, ${stance}`).toBe(back(from - n, hops) + 0);
        for (const c of ['warrior', 'rogue', 'mage'] as const) expect(go(c, () => far(b, c, stance)), `${from}, ${c}, ${stance}`).toBe(back(from + n, hops) + 0);
      }
    }
  });

  it('기술마다 닿는 거리대로 밀고, 때리지 않거나 나중에 떨어지는 기술은 밀지 않는다', () => {
    const seen = { front: 0, back: 0, none: 0 };
    // 흡기공은 왕에게 통하지 않는다
    for (const id of SKILL_IDS.filter((x) => x !== 'drain')) {
      const { cls, target } = SKILLS[id];
      const mate = cls === 'warrior' ? 'rogue' : 'warrior';
      const b = open();
      // 0에 묻히지 않게, 멀리서 치는 기술은 앞으로 기운 데서 본다
      const want = shoveOf({ uid: cls, cmd: { kind: 'skill', skill: id } }, 'normal');
      const from = want > 0 ? 3 : -3;
      lean(b, from);
      if (id === 'revive') hero(b, 'mage').hp = 0;
      // 운기는 마력이 비어야 쓴다
      if (id === 'mana') hero(b, 'mage').mp = 0;
      const to = target === 'enemy' ? foe(b) : target === 'fallen' ? hero(b, 'mage') : hero(b, mate);
      const ev = turn(b, { [cls]: cast(hero(b, cls), id, to) });
      expect(all(ev, 'skill').some((e) => e.skill === id), id).toBe(true);
      // 마비는 밀지 않지만, 굳은 닭은 돌아오지 못한다
      expect(spot(b), id).toBe(back(from + want, id === 'shock' ? 0 : hops));
      seen[want > 0 ? 'front' : want < 0 ? 'back' : 'none'] += 1;
    }
    expect(Math.min(...Object.values(seen))).toBeGreaterThan(5);
  });

  it('몇 번을 이어 치든 한 사람은 한 번만 민다', () => {
    const cases: [string, ClassId, (b: Battle) => Order, number][] = [
      ['연타', 'warrior', (b) => ((hero(b, 'warrior').status.double = 3), close(b)), -1],
      ['연타 맹공', 'warrior', (b) => ((hero(b, 'warrior').status.double = 3), close(b, 'assault')), -shoves],
      ['분신', 'rogue', (b) => ((hero(b, 'rogue').status.echo = 3), far(b, 'rogue')), 1],
      ['연타 기술', 'warrior', (b) => cast(hero(b, 'warrior'), 'double', foe(b)), -1],
    ];
    for (const [name, cls, act, want] of cases) {
      const from = 3 * Math.sign(want);
      const b = lean(open(), from);
      const ev = turn(b, { [cls]: act(b) });
      expect(damage(ev, foe(b)).length, name).toBeGreaterThan(1);
      expect(spot(b), name).toBe(back(from + want, hops));
    }
  });

  it('빗나가도 민다', () => {
    const b = open();
    lean(b, -3);
    foe(b).evade = 1;
    const ev = turn(b, { warrior: close(b, 'assault') });
    expect([all(ev, 'miss').length, damage(ev, foe(b)), spot(b)]).toEqual([1, [], back(-3 - shoves, hops)]);
  });

  it('마력이 모자라 기술 대신 기본 공격을 하면 뒤로 민다', () => {
    const b = lean(open(), -3);
    const order = far(b, 'mage');
    hero(b, 'mage').mp = 0;
    const ev = turn(b, { mage: order });
    expect([all(ev, 'melee').some((e) => e.uid === 'mage'), spot(b)]).toEqual([true, back(-4, hops)]);
  });

  it('쉬기, 물건, 되받아치기, 홀려서 친 것은 밀지 않는다', () => {
    const b = lean(open(), -3);
    turn(b, { warrior: REST, rogue: does({ kind: 'item', item: 'meat', target: 'mage' }, 'assault') });
    expect(spot(b)).toBe(back(-3, hops));

    const c = lean(open(), -3);
    foe(c).plan = { kind: 'attack', target: 'warrior' };
    const ev = turn(c, { warrior: close(c, 'counter') });
    expect([all(ev, 'melee').some((e) => e.uid === 'warrior' && e.counter), spot(c)]).toEqual([true, back(-3, hops)]);

    const e = open();
    lean(e, -3);
    hero(e, 'rogue').status.charm = 2;
    turn(e, { rogue: close(e) });
    expect(spot(e)).toBe(back(-3, hops));
  });

  it('합격기는 밀지 않고, 함께 나선 짝이 하려던 일도 밀지 않는다', () => {
    const pairs: [ComboId, ClassId, ClassId][] = [
      ['cross', 'warrior', 'rogue'], ['flamesword', 'warrior', 'mage'], ['firedance', 'rogue', 'mage'],
      ['stormcall', 'mage', 'taoist'], ['bulwark', 'warrior', 'taoist'], ['lifeline', 'rogue', 'taoist'],
    ];
    for (const [combo, x, y] of pairs) {
      const b = lean(open(), -3);
      b.momentum = 100;
      const ev = turn(b, { [x]: does({ kind: 'combo', combo, mate: y, target: foe(b).uid }, 'assault'), [y]: close(b, 'assault') });
      expect([all(ev, 'combo').length, spot(b)], combo).toEqual([1, back(-3, hops)]);
    }
  });

  it('기세가 모자라 합격기를 못 쓰면 저마다 친 것으로 민다', () => {
    const b = lean(open(), -3);
    b.momentum = 0;
    turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }), rogue: close(b) });
    expect(spot(b)).toBe(back(-3 - 2, hops));
  });

  it('별똥별은 부른 턴에도 떨어지는 턴에도 밀지 않는다', () => {
    const b = lean(open(), -3);
    turn(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    expect(spot(b)).toBe(back(-3, hops));
    foe(b).mem.gauge = -3;
    const ev = turn(b);
    expect([all(ev, 'skill').some((e) => e.skill === 'meteor' && e.echo), spot(b)]).toEqual([true, back(-3, hops)]);
  });

  it('치고 나서 쓰러진 사람은 밀고, 치기 전에 쓰러진 사람은 밀지 않는다', () => {
    for (const early of [false, true]) {
      const b = lean(open(), -3);
      const [u, w] = [foe(b), frail(hero(b, 'warrior'))];
      Object.assign(u, { atk: 100_000, stance: 'normal', plan: { kind: 'attack', target: 'warrior' }, spd: early ? 9_999 : 1 });
      const ev = turn(b, { warrior: close(b) });
      expect([fell(ev, w), spot(b)], `${early}`).toEqual([true, back(-3 - Number(!early), hops)]);
    }
  });

  // ───────── 한 턴의 힘과 돌아오기 ─────────

  it('한 턴의 힘은 끝이 있지만, 밀려난 자리는 돌아오기 전에 자르지 않는다', () => {
    const b = open();
    // 셋이 맹공으로 밀면 여섯이지만 넷만 듣는다
    turn(lean(b, 0), { warrior: close(b, 'assault'), rogue: close(b, 'assault'), mage: close(b, 'assault') });
    expect(spot(b)).toBe(back(-most, hops));
    // 3칸에서 넷을 밀면 7칸이고, 돌아와 5칸이라 넘어지지 않는다. 6에서 잘랐으면 4칸이다
    turn(lean(b, -3), { warrior: close(b, 'assault'), rogue: close(b, 'assault'), taoist: close(b, 'assault') });
    expect([spot(b), down(b)]).toEqual([-5, 0]);
    turn(lean(b, 3), { warrior: far(b, 'warrior', 'assault'), rogue: far(b, 'rogue', 'assault'), mage: far(b, 'mage', 'assault') });
    expect([spot(b), down(b)]).toEqual([5, 0]);
  });

  it('넷을 미는 데까지는 다 듣는다', () => {
    const b = open();
    turn(lean(b, 0), { warrior: close(b, 'assault'), rogue: close(b) });
    expect(spot(b)).toBe(back(-3, hops));
    turn(lean(b, 0), { warrior: close(b, 'assault'), rogue: close(b, 'assault') });
    expect(spot(b)).toBe(back(-4, hops));
  });

  it('두 칸 돌아오되 0을 지나치지 않는다', () => {
    for (const from of [-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5]) {
      const b = open();
      turn(lean(b, from));
      expect(spot(b) + 0, `${from}`).toBe(back(from, hops) + 0);
    }
    // 0을 넘겨 반대쪽으로 밀렸으면 거기서 돌아온다
    const b = open();
    turn(lean(b, 1), { warrior: close(b, 'assault'), rogue: close(b, 'assault') });
    expect(spot(b)).toBe(-1);
  });

  it('한 사람만 남으면 한 칸만 돌아온다', () => {
    const b = open(['warrior']);
    turn(lean(b, -3));
    expect(spot(b)).toBe(-3 + lone);
    turn(lean(b, 3));
    expect(spot(b)).toBe(3 - lone);
    // 넷이 왔어도 셋이 쓰러졌으면 마찬가지다
    const c = lean(open(), -3);
    for (const x of ['rogue', 'mage', 'taoist'] as const) hero(c, x).hp = 0;
    turn(c, { warrior: close(c, 'assault') });
    expect(spot(c)).toBe(-3 - shoves + lone);
  });

  it('둘이 남았으면 한 사람이 굳었어도 두 칸 돌아온다', () => {
    const b = lean(open(['warrior', 'mage']), -3);
    hero(b, 'mage').status.stun = 2;
    turn(b);
    expect(spot(b)).toBe(back(-3, hops));
  });

  it('닭이 굳은 턴에는 돌아오지 못한다', () => {
    for (const early of [true, false]) {
      const b = lean(open(['warrior', 'mage']), -3);
      const m = hero(b, 'mage');
      foe(b).spd = early ? 1 : 9_999;
      foe(b).plan = { kind: 'idle' };
      const ev = turn(b, { mage: cast(early ? quick(m) : m, 'shock', foe(b)), warrior: close(b) });
      expect([all(ev, 'skill').some((e) => e.skill === 'shock'), spot(b)], `${early}`).toEqual([true, -4]);
    }
    // 돌아오지 못해 끝에 닿으면 넘어진다
    const b = lean(open(['warrior', 'mage']), -5);
    turn(b, { mage: cast(quick(hero(b, 'mage')), 'shock', foe(b)), warrior: close(b) });
    expect(down(b)).toBe(d.falls.back);
  });

  // ───────── 버팀 ─────────

  it('넷 이상 기울면 버틴다고 예고하고, 셋이면 버티지 않는다', () => {
    for (const from of [-5, -4, -3, -2, 0, 2, 3, 4, 5]) {
      expect(bracing(lean(open(), from)), `${from}`).toBe(Math.abs(from) >= braces);
    }
  });

  it('버티는 동안에는 그쪽으로 밀리지 않고, 버티지 않으면 밀린다', () => {
    const b = open();
    const all3 = (): Partial<Record<ClassId, Order>> => ({ warrior: close(b, 'assault'), rogue: close(b, 'assault'), mage: close(b, 'assault'), taoist: close(b, 'assault') });
    turn(lean(b, -braces), all3());
    expect([spot(b), down(b)]).toEqual([back(-braces, hops), 0]);
    turn(lean(b, -(braces - 1)), all3());
    expect(spot(b)).toBe(back(-(braces - 1) - most, hops));
    turn(lean(b, braces), { warrior: far(b, 'warrior', 'assault'), rogue: far(b, 'rogue', 'assault'), mage: far(b, 'mage', 'assault') });
    expect([spot(b), down(b)]).toEqual([back(braces, hops), 0]);
  });

  it('반대 거리에서 먼저 치면 풀리고, 그 뒤에 친 힘은 다 듣는다. 푼 한 번은 밀지 않는다', () => {
    const b = lean(open(), -braces);
    quick(hero(b, 'mage'));
    turn(b, { mage: far(b, 'mage', 'assault'), warrior: close(b, 'assault'), rogue: close(b, 'assault') });
    expect(down(b)).toBe(d.falls.back);

    const c = lean(open(), braces);
    quick(hero(c, 'taoist'));
    turn(c, { taoist: close(c, 'assault'), warrior: far(c, 'warrior', 'assault'), rogue: far(c, 'rogue', 'assault') });
    expect(down(c)).toBe(d.falls.front);
  });

  it('풀기 전에 친 힘은 듣지 않는다', () => {
    const b = lean(open(), -braces);
    quick(hero(b, 'warrior'));
    hero(b, 'mage').spd = 5_000;
    turn(b, { warrior: close(b, 'assault'), mage: far(b, 'mage'), rogue: close(b, 'assault') });
    expect([spot(b), down(b)]).toEqual([back(-braces - shoves, hops), 0]);
  });

  it('푼 다음에 또 반대쪽에서 치면 그것은 민다', () => {
    const b = lean(open(), -braces);
    turn(b, { mage: far(b, 'mage'), rogue: far(b, 'rogue', 'assault') });
    const first = b.went[0]!.uid;
    // 먼저 친 사람은 풀기만 하고, 나중 사람만 민다
    expect(spot(b)).toBe(back(-braces + (first === 'mage' ? shoves : 1), hops));
  });

  it('빗나간 공격도 버팀을 푼다', () => {
    const b = lean(open(), braces);
    foe(b).evade = 1;
    quick(hero(b, 'taoist'));
    const ev = turn(b, { taoist: close(b), warrior: far(b, 'warrior', 'assault'), rogue: far(b, 'rogue', 'assault') });
    expect([all(ev, 'miss').length > 0, down(b)]).toEqual([true, d.falls.front]);
  });

  it('때리지 않는 기술은 버팀을 풀지 못한다', () => {
    const b = lean(open(), -braces);
    turn(b, { taoist: cast(quick(hero(b, 'taoist')), 'curse', foe(b)), warrior: close(b, 'assault'), rogue: close(b, 'assault') });
    expect([spot(b), down(b)]).toEqual([back(-braces, hops), 0]);
  });

  it('움직일 수 있는 사람이 셋보다 적으면 버티지 않는다', () => {
    const go = (heroes: ClassId[], stunned: ClassId[] = [], dead: ClassId[] = []): boolean => {
      const b = open(heroes);
      const u = foe(b);
      for (const c of dead) hero(b, c).hp = 0;
      Object.assign(u.mem, { gauge: braces + hops });
      // 한 턴을 보내고도 다음 턴까지 굳어 있다
      for (const c of stunned) hero(b, c).status.stun = 3;
      turn(b);
      expect(spot(b)).toBe(braces);
      return bracing(b);
    };
    expect(crew).toBe(3);
    expect(go(['warrior', 'rogue', 'mage'])).toBe(true);
    expect(go(['warrior', 'mage'])).toBe(false);
    expect(go(PARTY, ['taoist'])).toBe(true);
    expect(go(PARTY, ['taoist', 'rogue'])).toBe(false);
    expect(go(PARTY, [], ['taoist'])).toBe(true);
    expect(go(PARTY, [], ['taoist', 'rogue'])).toBe(false);
  });

  it('반대 거리로 칠 사람이 없으면 버티지 않는다', () => {
    const go = (side: number, ready: (b: Battle) => void): boolean => {
      const b = open();
      ready(b);
      return bracing(lean(b, side * braces));
    };
    const bare = (b: Battle): void => living(b, 'ally').forEach((u) => (u.slots = []));
    const only = (id: SkillId, more: (u: Unit) => void = () => undefined) => (b: Battle): void => {
      bare(b);
      const u = hero(b, SKILLS[id].cls);
      u.slots = [id];
      more(u);
    };
    // 앞으로 기울면 가까이서 칠 사람이 늘 있다
    expect(go(1, bare)).toBe(true);
    expect(go(-1, bare)).toBe(false);
    expect(go(-1, only('fire'))).toBe(true);
    // 마력이 모자라거나, 기다리는 중이거나, 굳은 사람은 칠 수 없다
    expect(go(-1, only('fire', (u) => Object.assign(u, { mp: 0, maxMp: 0 })))).toBe(false);
    expect(go(-1, only('fire', (u) => (u.cooldown.fire = 5)))).toBe(false);
    expect(go(-1, only('fire', (u) => (u.status.stun = 5)))).toBe(false);
    // 때리지 않거나, 나중에 떨어지거나, 가까이서 치는 기술로는 풀지 못한다
    for (const id of ['curse', 'shock', 'meteor', 'taegeuk', 'dance'] as const) expect(go(-1, only(id)), id).toBe(false);
  });

  it('버티지 않는 때에는 넷 넘게 기울어 있어도 그대로 밀린다', () => {
    const b = lean(open(['warrior', 'mage']), -braces);
    turn(b, { warrior: close(b, 'assault'), mage: close(b, 'assault') });
    expect(down(b)).toBe(d.falls.back);
  });

  // ───────── 넘어지기 ─────────

  it('돌아온 뒤에 끝에 닿아야 넘어지고, 한 칸이라도 모자라면 넘어지지 않는다', () => {
    const b = open(['warrior', 'mage']);
    turn(lean(b, -5), { warrior: close(b, 'assault') });
    expect([spot(b), down(b), has(foe(b), 'broken')]).toEqual([-5, 0, false]);
    turn(lean(b, -5), { warrior: close(b, 'assault'), mage: close(b) });
    expect([down(b), has(foe(b), 'broken')]).toEqual([d.falls.back, true]);
  });

  it('뒤로는 두 턴, 앞으로는 세 턴 무너져 아무것도 하지 않고 더 아프게 맞는다', () => {
    expect(d.falls).toEqual({ back: 2, front: 3 });
    for (const [side, want] of [[-1, d.falls.back], [1, d.falls.front]] as const) {
      const b = open(['warrior', 'mage']);
      const [u, w] = [foe(b), hero(b, 'warrior')];
      const bare = blow(b, w, { ...u, stance: 'normal', status: {} }, 'normal');
      const push = (): Partial<Record<ClassId, Order>> => (side < 0 ? { warrior: close(b, 'assault'), mage: close(b, 'assault') } : { warrior: far(b, 'warrior', 'assault'), mage: far(b, 'mage', 'assault') });
      turn(lean(b, side * 5), push());
      for (let i = 0; i < want; i++) {
        const where = `${side}, ${i + 1}턴`;
        expect([plan(u), u.stance, u.tell?.text, has(u, 'broken')], where).toEqual(['idle', 'normal', d.down, true]);
        expect(near(blow(b, w, u, 'normal'), bare * STATUSES.broken.takes, 0.002), where).toBe(true);
        // 누운 것을 밀어도 더 오래 눕지 않는다
        const ev = turn(b, push());
        expect([damage(ev, u).length, all(ev, 'mobskill').length, living(b, 'ally').flatMap((x) => damage(ev, x, 'hit'))], where).toEqual([2, 0, []]);
      }
      expect([down(b), has(u, 'broken'), u.tell?.text === d.down, Math.abs(spot(b)) < edge], `${side}`).toEqual([0, false, false, true]);
    }
  });

  it('앞으로 엎어지면 앞줄만 깔려 다치고, 뒤로 넘어지면 아무도 다치지 않는다', () => {
    expect(MOB_SKILLS[d.crush].reach).toBe('front');
    for (const side of [-1, 1]) {
      const b = open();
      const u = foe(b);
      // 넷은 버티므로, 푸는 사람을 먼저 보낸다
      lean(b, side * 5);
      u.plan = { kind: 'idle' };
      const breaker = side < 0 ? 'mage' : 'taoist';
      quick(hero(b, breaker));
      const go = (c: ClassId): Order => (side < 0 ? close(b, 'assault') : far(b, c, 'assault'));
      const ev = turn(b, { [breaker]: side < 0 ? far(b, 'mage') : close(b), warrior: go('warrior'), rogue: go('rogue') });
      const hurt = living(b, 'ally').filter((x) => damage(ev, x, 'skill').length > 0);
      expect([down(b) > 0, used(ev, u)], `${side}`).toEqual([true, side > 0 ? [d.crush] : []]);
      expect(hurt.map((x) => x.uid), `${side}`).toEqual(side > 0 ? living(b, 'ally').filter((x) => x.row === 0).map((x) => x.uid) : []);
    }
  });

  it('천벌이 이미 무너뜨려 놓았어도 적힌 턴만큼 누워 있다', () => {
    const b = open(['warrior', 'taoist']);
    const u = foe(b);
    turn(lean(b, 5), { warrior: far(b, 'warrior', 'assault'), taoist: cast(hero(b, 'taoist'), 'judge', u, 1, 'assault') });
    for (let i = 0; i < d.falls.front; i++) {
      expect([plan(u), has(u, 'broken')], `${i + 1}턴`).toEqual(['idle', true]);
      turn(b);
    }
    expect([down(b), has(u, 'broken')]).toEqual([0, false]);
  });

  // ───────── 기울기와 공격력 ─────────

  it('턴을 시작할 때 앞으로 기운 만큼 세지고, 뒤로 기운 만큼 약해진다', () => {
    const rate = (from: number): number => {
      const b = lean(open(), from);
      foe(b).stance = 'normal';
      return blow(b, foe(b), hero(b, 'warrior'));
    };
    const flat = rate(0);
    for (const from of [-5, -3, -1, 1, 3, 5]) expect(near(rate(from), flat * (1 + from * d.leans), 0.002), `${from}: ${rate(from) / flat}`).toBe(true);
  });

  it('기본 공격도 기술도 기운 만큼 실제로 달라지고, 그 턴에 먼저 민 것은 듣지 않는다', () => {
    for (const skill of [undefined, 'beakdrop', 'hoarsecall'] as const) {
      const strike = (from: number, shoved: boolean): number => {
        const b = lean(open(), from);
        const [u, m] = [foe(b), hero(b, 'taoist')];
        const [w, r] = [quick(hero(b, 'warrior')), quick(hero(b, 'rogue'))];
        // 가까이서만 닿는 기술이 있어 도사를 앞줄에 혼자 세운다
        for (const x of [w, r, hero(b, 'mage')]) x.row = 1;
        m.row = 0;
        Object.assign(u, { atk: 5_000, stance: 'normal', plan: skill ? { kind: 'skill', skill, target: m.uid } : { kind: 'attack', target: m.uid } });
        const ev = turn(b, shoved ? { warrior: close(b, 'assault'), rogue: close(b, 'assault') } : {});
        return sum(damage(ev, m));
      };
      const flat = strike(0, false);
      for (const from of [-3, 3]) {
        for (const shoved of [false, true]) {
          const got = strike(from, shoved);
          expect(near(got, flat * (1 + from * d.leans), 0.08), `${skill ?? '기본 공격'}, ${from}, ${shoved}: ${got / flat}`).toBe(true);
        }
      }
    }
  });

  it('기울기는 닭이 맞는 피해를 바꾸지 않는다', () => {
    const rate = (from: number): number => {
      const b = lean(open(), from);
      foe(b).stance = 'normal';
      return forecast(b, hero(b, 'warrior'), close(b))!;
    };
    for (const from of [-3, 3]) expect(near(rate(from), rate(0), 0.002), `${from}`).toBe(true);
  });

  // ───────── 차례 ─────────

  it('닭 앞에서는 차례가 운에 흔들리지 않아, 내다본 차례대로 나선다', () => {
    for (let seed = 1; seed <= 20; seed++) {
      const b = open(PARTY, seed);
      PARTY.forEach((c, i) => (hero(b, c).spd = 20 + i * 0.1));
      const orders = Object.fromEntries(PARTY.map((c) => [c, close(b)]));
      const want = marchOf(b, orders).map((x) => x.uid);
      turn(b, orders);
      expect(b.went.map((x) => x.uid), `씨앗 ${seed}`).toEqual(want);
      expect(want).toEqual([...PARTY].reverse());
    }
  });

  // ───────── 모두 섞어서 ─────────

  it('어디에 서 있든 누가 어떤 차례로 어떻게 치든 설계대로 밀리고 넘어진다', () => {
    let [tested, broke, fallen] = [0, 0, 0];
    const b = open();
    const u = foe(b);
    /** 같은 결과가 나오게 스스로 굴리는 운 */
    let roll = 12_345;
    const pick = (n: number): number => (roll = (roll * 48_271) % 2_147_483_647) % n;
    const SHIFTS = Array.from({ length: 11 }, (_, i) => i - 5);
    for (let n = 0; n < 2_500; n++) {
      const from = SHIFTS[n % SHIFTS.length]!;
      for (const x of living(b, 'ally')) Object.assign(x, { hp: x.maxHp, mp: x.maxMp, cooldown: {}, status: {}, slots: FAR[x.cls!] ? [FAR[x.cls!]!] : [], spd: 10 + pick(1_000) });
      b.momentum = 0;
      lean(b, from);
      const orders = Object.fromEntries(PARTY.map((c): [ClassId, Order] => {
        const stance = STANCE_IDS[pick(4)]!;
        const way = pick(5);
        return [c, way === 0 ? does({ kind: 'rest' }, stance) : way < 3 || !FAR[c] ? close(b, stance) : far(b, c, stance)];
      }));
      const ev = turn(b, orders);
      const list = b.went.map((x) => shoveOf(x, orders[x.uid as ClassId]!.stance));
      const braced = Math.abs(from) >= braces;
      const want = drawn(from, list, { braced });
      if (want.fuzzy) continue;
      const where = `${from}칸에서 ${list.join(', ')}`;
      expect([down(b), used(ev, u).filter((x) => x === d.crush).length], where).toEqual([want.falls ? d.falls[want.falls] : 0, Number(want.falls === 'front')]);
      if (!want.falls) {
        expect(spot(b) + 0, where).toBe(want.at + 0);
        const last = all(ev, 'gauge').at(-1);
        if (last) expect(last.now + 0, where).toBe(want.at + 0);
        else expect(want.at + 0, where).toBe(from + 0);
      }
      tested += 1;
      broke += Number(braced && list.some((x) => Math.sign(x) === -Math.sign(from)));
      fallen += Number(want.falls !== null);
    }
    expect([tested > 2_000, broke > 300, fallen > 20], `${tested}, ${broke}, ${fallen}`).toEqual([true, true, true]);
  });

  it('실제 싸움에서도 설계대로 기울고 넘어진다', () => {
    let [turns, falls] = [0, 0];
    for (const seed of [3, 4, 5, 6, 7, 8]) {
      const run = outfit(squad('warrior', 39, seed), 6);
      run.loop = 1;
      const b = openBattle(run, place(run, ['dawncock']), false);
      const u = foe(b);
      for (let i = 0; i < 30 && !b.over; i++) {
        const [from, lying, braced] = [spot(b), down(b) > 0, bracing(b)];
        const able = living(b, 'ally').filter(canAct);
        const opposite = able.some((x) => (from > 0 ? true : x.slots.some((id) => SKILLS[id].blow && !SKILLS[id].later && SKILLS[id].reach === 'any' && blockedBy(b, x, id) === null)));
        const where = `씨앗 ${seed}, ${i + 1}턴`;
        if (!lying) expect(braced, where).toBe(Math.abs(from) >= braces && able.length >= crew && opposite);
        const orders = autoAll(b);
        const ev = turn(b, Object.fromEntries(Object.entries(orders).map(([uid, o]) => [unitOf(b, uid).cls!, o])));
        if (b.over) break;
        if (lying) continue;
        const stunned = at(ev, { t: 'log', text: `${u.name}, 몸이 굳어 움직이지 못한다` }) >= 0;
        // 합격기가 버팀을 푸는지는 설계에 적히지 않았다. 누가 쓰러지거나 닭이 굳은 턴은 위에서 따로 본다
        if (stunned || all(ev, 'status').some((e) => e.uid === u.uid && e.status === 'stun' && e.on) || all(ev, 'down').length > 0 || (braced && all(ev, 'combo').length > 0)) continue;
        const want = drawn(from, b.went.map((x) => shoveOf(x, unitOf(b, x.uid).stance)), { braced, back: living(b, 'ally').length > 1 ? hops : lone });
        if (want.fuzzy) continue;
        expect([down(b), want.falls ? 0 : spot(b) + 0], where).toEqual([want.falls ? d.falls[want.falls] : 0, want.falls ? 0 : want.at + 0]);
        turns += 1;
        falls += Number(want.falls !== null);
      }
    }
    expect(turns).toBeGreaterThan(20);
    expect(falls).toBeGreaterThan(0);
  });

  it('엎어지며 깔린 피해는 수비로 받으면 덜하다', () => {
    const b = lean(open(), 5);
    const u = foe(b);
    Object.assign(u, { atk: 5_000, plan: { kind: 'idle' } });
    quick(hero(b, 'taoist'));
    // 수비 자세인 도적은 늦게 치지만 똑같이 민다
    const ev = turn(b, { taoist: close(b), mage: far(b, 'mage', 'assault'), warrior: far(b, 'warrior'), rogue: far(b, 'rogue', 'guard') });
    const [w, r] = [sum(damage(ev, hero(b, 'warrior'))), sum(damage(ev, hero(b, 'rogue')))];
    expect(down(b)).toBe(d.falls.front);
    expect(r).toBeGreaterThan(0);
    expect(near(r / STANCES.guard.take, w, 0.2)).toBe(true);
  });
});
