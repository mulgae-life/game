import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import { look } from '../src/core/ai/view';
import { LEANS, ORB_FULL, blockedBy, has, lineOf, living, posture, reachable, readyLinks, resolveRound, skillTargets, unitOf } from '../src/core/battle';
import { SEALED, advice, bolt, breaks, carried, chain, choosing, dueFoe, foreseen, hindsight, hushed, lures, outcome, poseRole, poseSays, primed, readNature, readStance, revival, shatter, tastes, toppled, urge } from '../src/ui/advice';
import { followable, helpsOf } from '../src/data/buddies';
import { DEEP_DENS, DEN_IDS, denOf } from '../src/data/dens';
import { REGIONS } from '../src/data/floors';
import { LINKS } from '../src/data/links';
import type { Battle, BossId, ClassId, DenId, DenMob, KingId, MobId, MobSkillId, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { ITEMS } from '../src/data/items';
import { BOSS_IDS, KING_IDS, MOBS, escortOf } from '../src/data/mobs';
import { COMBOS, ELEMS, MOB_SKILLS, SKILLS, STANCES, STANCE_IDS } from '../src/data/skills';
import { PARTY, all, calm, cast, does, foe, foes, hardy, hero, hit, rule, stage, turn, will } from './kit';

it('도사가 먼저 채워 줄 마력으로 쓸 수 있는 기술을 가린다. 누구보다 먼저 나가는 기술에는 닿지 않고, 켜진 기술은 실제로도 나간다', () => {
  for (const [cls, ids] of [['rogue', ['dance', 'hide', 'smoke', 'backstab']], ['warrior', ['roar', 'quake', 'double']]] as [ClassId, SkillId[]][]) for (const stance of ['normal', 'first'] as const) for (const id of ids) {
    const b = stage({ heroes: ['taoist', cls], mobs: ['lostwarrior'], level: 23 });
    // 첫 턴에는 날랜 발이 있어 둘째 턴으로 본다
    b.round = 2;
    const u = hero(b, cls);
    u.slots = ids;
    // 자세가 같으면 도사보다 틀림없이 먼저 움직이게 한다
    u.spd = 500;
    u.mp = id === 'dance' ? Math.round(u.maxMp * 0.4) : 0;
    const given = { taoist: { ...cast(hero(b, 'taoist'), 'heal', u), stance: 'first' as const } };
    const open = blockedBy(b, primed({ u, ...foreseen(b, u, given, stance) }, id), id) === null;
    expect(open, `${id} ${stance}`).toBe(stance === 'normal' && !SKILLS[id].swift);
    const ev = resolveRound(b, { ...given, [cls]: { ...cast(u, id, foe(b)), stance } });
    expect(ev.some((e) => e.t === 'skill' && e.uid === u.uid), `실제 ${id} ${stance}`).toBe(open);
  }
});

describe('이야기의 주인과 맞설 때', () => {
  /** 외엄니가 이 사람에게 돌진하려 한다. 도적은 앞줄, 도사는 뒷줄이다 */
  const rush = (to: ClassId, hidden: boolean): string | null => {
    const b = stage({ heroes: ['rogue', 'taoist'], mobs: ['tusk'], boss: 'tusk' });
    const u = hero(b, 'rogue');
    u.slots = ['hide'];
    if (hidden) u.status.hide = 2;
    Object.assign(foe(b), { stance: 'assault', plan: { kind: 'skill', skill: 'rush', target: hero(b, to).uid } });
    return advice(b, u, false);
  };

  it('숨어 있어 뒷사람을 노리는 돌진은 내가 치면 나에게 온다고 알린다', () => {
    expect(rush('taoist', true)).toContain('내가 치면 드러나 나에게 온다');
    expect(rush('taoist', false)).not.toContain('드러나');
    expect(rush('rogue', false)).toContain('수비로 받으면');
  });

  it('숨은 사람이 치면 정말로 그 사람에게 돌진한다', () => {
    const victims = (acts: boolean): string[] => {
      const b = stage({ heroes: ['rogue', 'taoist'], mobs: ['tusk'], boss: 'tusk' });
      const u = Object.assign(hero(b, 'rogue'), { spd: 9_999, evade: 0, hp: 9_999, maxHp: 9_999 });
      Object.assign(hero(b, 'taoist'), { evade: 0, hp: 9_999, maxHp: 9_999 });
      u.status.hide = 3;
      const lord = Object.assign(foe(b), { hp: 1_000_000, maxHp: 1_000_000, stance: 'assault', plan: { kind: 'skill', skill: 'rush', target: hero(b, 'taoist').uid } });
      const ev = turn(b, acts ? { rogue: hit(lord) } : {});
      return b.units.filter((x) => x.side === 'ally' && ev.some((e) => e.t === 'damage' && e.uid === x.uid)).map((x) => x.cls!);
    };
    expect(victims(false)).toEqual(['taoist']);
    expect(victims(true)).toEqual(['rogue']);
  });

  it('서생원이 손톱을 꺼내면 무엇을 하려는지 풀어 준다', () => {
    const b = stage({ heroes: ['warrior', 'taoist'], mobs: ['ratlord'], boss: 'ratlord' });
    Object.assign(foe(b), { plan: { kind: 'skill', skill: 'nail' } });
    expect(advice(b, hero(b, 'warrior'), false)).toContain('얼굴을 훔치려 한다');
  });
});

describe('쓰러진 사람을 일으키는 법', () => {
  it('일으킬 물건이 가방에 있을 때만 말한다', () => {
    const b = stage({ heroes: ['warrior', 'taoist'], mobs: ['rat'] });
    b.bag.ginseng = 1;
    expect(revival(b)).toContain(ITEMS.ginseng.name);
    b.bag.ginseng = 0;
    expect(revival(b)).toBeNull();
  });
});

describe('모두에게 올 큰 한 방', () => {
  const against = (id: BossId, skill: MobSkillId, tone: 'warn' | 'info' = 'warn'): { b: Battle; f: Unit } => {
    const b = stage({ heroes: PARTY, mobs: [id], boss: id });
    if (id === 'bulgasari') foe(b).mem.fixed = 1;
    return { b, f: Object.assign(will(foe(b), skill), { tell: { text: MOB_SKILLS[skill].name, tone } }) };
  };

  it.each([['bulgasari', 'needles'], ['dokkaebi', 'gold']] as const)('주인의 주황 예고면 다른 말보다 먼저 수비로 받으라고 한다: %s', (id, skill) => {
    for (const cls of PARTY) {
      const { b } = against(id, skill);
      expect(advice(b, hero(b, cls), false)).toMatch(new RegExp(`^${MOB_SKILLS[skill].name}[이가] 모두에게 온다. 수비로 받는다$`));
    }
    const { b } = against(id, skill, 'info');
    expect(advice(b, hero(b, 'warrior'), false) ?? '').not.toContain('모두에게 온다');
  });

  it('제 말이 있는 기술은 그 말을 그대로 한다', () => {
    const { b } = against('imugi', 'tidal');
    expect(advice(b, hero(b, 'warrior'), false)).toContain('여의주를 깨거나');
  });

  it('위험한 사람도 있으면 자세는 수비, 명령은 회복이라고 한 줄로 말한다', () => {
    const { b } = against('bulgasari', 'needles');
    const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
    t.slots = ['heal'];
    w.hp = w.maxHp * 0.2;
    expect(advice(b, t, true)).toBe(`${w.name}이 위험하다. 쇠바늘 비에 대비해 수비 자세로 축원을 쓴다`);
    // 고칠 수 없는 사람은 막기만 한다
    expect(advice(b, hero(b, 'mage'), true)).toContain('모두에게 온다. 수비로 받는다');
    Object.assign(foe(b), { plan: { kind: 'attack' }, tell: null });
    expect(advice(b, t, true)).toBe(`${w.name}이 위험하다. 축원으로 살린다`);
  });

  /** 왕이 이 기술을 준비했고, 도사 앞에 다친 전사가 있다 */
  const hurt = (id: KingId, skill: MobSkillId, text = '신호'): string | null => {
    const b = stage({ heroes: PARTY, mobs: [id], boss: id });
    const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
    t.slots = ['heal'];
    w.hp = w.maxHp * 0.2;
    Object.assign(will(foe(b), skill), { tell: { text, tone: 'warn' } });
    return advice(b, t, true);
  };

  it('띠의 신이 벼르는 큰 기술도 그렇다. 수비보다 나은 답이 있는 왕이면 그 답을 말한다', () => {
    for (const [id, skill] of [['kitedragon', 'linedrop'], ['yuthorse', 'matstomp'], ['rpsmonkey', 'sangmospin'], ['deafox', 'hornsweep']] as const) expect(hurt(id, skill), id).toMatch(/위험하다. .*에 대비해 수비 자세로 축원을 쓴다$/);
    // 용이 되어 모두를 치는 기술은 규칙의 자료 안쪽에 있다
    expect(hurt('carpking', 'dragonroar')).toMatch(/위험하다. .*에 대비해 수비 자세로 축원을/);
    expect(hurt('balldog', 'boredbite')).toMatch(/가벼운 기술을 하나 던지면 그만둔다$/);
    expect(hurt('dashrat', 'laprush')).toMatch(/제쳐도 헛돈다$/);
  });

  it('정말 덮치는 턴인지, 규칙의 말 뒤에 무엇을 숨겼는지는 드러내지 않는다', () => {
    for (const [id, skill] of [['papertiger', 'paperroar'], ['tyrant', 'countstomp'], ['sandwhale', 'sandspray'], ['cicadaking', 'highnote'], ['kitedragon', 'longwind']] as const) expect(hurt(id, skill), id).toMatch(/위험하다. 축원으로 살린다$/);
  });
});

describe('머리 위의 말이 덮은 기술', () => {
  const RINGS = DEN_IDS.filter((id) => denOf(id).ring !== undefined).map((id) => denOf(id).king);

  it('띠의 신은 모두, 준비한 기술의 이름과 미치는 곳을 알 수 있다', () => {
    for (const id of RINGS) {
      const d = MOBS[id].rule!;
      const skills = d.kind === 'hands' ? d.hands.map((h) => h.skill) : 'moves' in d ? (Object.keys(d.moves) as MobSkillId[]) : [];
      expect(skills.length, id).toBeGreaterThan(1);
      for (const skill of skills) {
        const b = stage({ heroes: PARTY, mobs: [id], boss: id });
        const f = Object.assign(will(foe(b), skill), { tell: { text: '신호', tone: 'info' } });
        const { name, reach } = MOB_SKILLS[skill];
        // 모두 쉬면 떡을 찾는 신도 준비한 기술을 쓴다
        const idle = Object.fromEntries(PARTY.map((c): [ClassId, Order] => [c, { stance: 'normal', cmd: { kind: 'rest' } }]));
        expect(hushed(b, b, idle), `${id} ${skill}`).toEqual({ name, to: reach === 'all' ? '모두' : reach === 'front' ? '앞줄 모두' : '한 사람', hot: false });
        f.status.stun = 1;
        expect(hushed(b)).toBeNull();
      }
    }
  });

  it('알린 기술은 실제로 그대로 나온다', () => {
    const told = new Set<string>();
    for (const id of RINGS) for (let seed = 1; seed <= 3; seed++) {
      const b = stage({ heroes: PARTY, mobs: [id], boss: id, seed });
      for (let i = 0; i < 5; i++) {
        for (const u of living(b, 'ally')) Object.assign(u, { hp: 99_999, maxHp: 99_999 });
        const h = hushed(b);
        const names = all(turn(b), 'mobskill').filter((e) => e.uid === foe(b).uid).map((e) => MOB_SKILLS[e.skill].name);
        if (h) expect(names, `${id} ${seed}`).toContain(h.name);
        if (h) told.add(id);
      }
    }
    expect(told.size).toBeGreaterThan(RINGS.length / 2);
  });

  it('떡이 모자라면 준비한 기술 대신 덮치므로, 떡이 다 찼을 때만 알린다', () => {
    const seen = { full: 0, short: 0 };
    for (let seed = 1; seed <= 12; seed++) for (const n of [0, 1, 2, 3, 4]) {
      const b = stage({ heroes: PARTY, mobs: ['tolltiger'], boss: 'tolltiger', seed });
      for (const u of living(b, 'ally')) Object.assign(u, { hp: 99_999, maxHp: 99_999 });
      const f = foe(b);
      if (f.plan?.kind !== 'skill') continue;
      const { name } = MOB_SKILLS[f.plan.skill];
      const given = Object.fromEntries(PARTY.map((c, i): [ClassId, Order] => [c, i < n ? hit(f) : { stance: 'normal', cmd: { kind: 'rest' } }]));
      const h = hushed(b, b, given);
      const names = all(turn(b, given), 'mobskill').map((e) => MOB_SKILLS[e.skill].name);
      expect(names.includes(name), `${seed} ${n}`).toBe(h !== null);
      seen[h ? 'full' : 'short']++;
    }
    expect(Math.min(seen.full, seen.short)).toBeGreaterThan(5);
  });

  it('쥐를 한 사람이라도 제치기로 했으면 한 바퀴 도는 것을 알리지 않고, 위험한 사람을 살리라고 한다', () => {
    const d = rule('dashrat', 'race');
    const scene = (): { b: Battle; f: Unit } => {
      const b = hardy(stage({ heroes: PARTY, mobs: ['dashrat'], boss: 'dashrat' }));
      const f = Object.assign(will(foe(b), d.laps), { stance: 'normal', tell: { text: d.says.laps, tone: 'warn' } });
      for (const c of PARTY) hero(b, c).spd = c === 'rogue' ? f.spd + 50 : 1;
      hero(b, 'taoist').slots = ['heal'];
      hero(b, 'warrior').hp = hero(b, 'warrior').maxHp * 0.2;
      return { b, f };
    };
    for (const [pose, past] of [['first', true], ['guard', false]] as const) {
      const { b, f } = scene();
      const given = { rogue: hit(f, pose) };
      const [t, v] = [hero(b, 'taoist'), look(b, hero(b, 'taoist'), given)];
      expect(hushed(v.turn, b, given), pose).toEqual(past ? null : { name: MOB_SKILLS[d.laps].name, to: '모두', hot: true });
      expect(advice(v.b, t, true, given, v.turn, 'normal', b), pose).toMatch(past ? /위험하다. 축원으로 살린다$/ : /제쳐도 헛돈다$/);
      if (past) expect(advice(v.b, hero(b, 'mage'), true, given, v.turn, 'normal', b)).toContain('제치기로 했다');
      expect(all(turn(b, given), 'mobskill').some((e) => e.skill === d.laps), pose).toBe(!past);
    }
  });

  it('일부러 숨기는 왕의 것은 알 수 없고, 때리지 않는 턴에는 적을 것이 없다', () => {
    for (const id of KING_IDS.filter((x) => !RINGS.includes(x))) {
      const b = stage({ heroes: PARTY, mobs: [id, ...escortOf(id)], boss: id });
      Object.assign(will(foe(b), 'paperroar'), { tell: { text: '신호', tone: 'warn' } });
      expect(hushed(b), id).toBeNull();
    }
    const b = stage({ heroes: PARTY, mobs: ['yuthorse'], boss: 'yuthorse' });
    foe(b).plan = { kind: 'attack' };
    expect(hushed(b)).toBeNull();
  });
});

describe('사람을 일으키는 기술', () => {
  const scene = (hp = 1): { b: Battle; t: Unit; w: Unit } => {
    const b = stage({ heroes: PARTY, mobs: ['rat'] });
    const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
    t.slots = ['heal', 'revive', 'judge'];
    t.hp = t.maxHp * hp;
    w.hp = 0;
    return { b, t, w };
  };

  it('쓰러진 동료가 있으면 권하고 말한다. 다른 사람이 위험해도 먼저다', () => {
    const { b, t, w } = scene();
    hero(b, 'mage').hp = 1;
    expect(urge(b, t)).toBe('revive');
    expect(advice(b, t, true)).toBe(`${w.name}이 쓰러졌다. 소생으로 일으킨다`);
  });

  it('내가 위험하면 회복이 먼저고, 고칠 수 없으면 일으킨다', () => {
    const { b, t } = scene(0.2);
    expect(urge(b, t)).toBe('heal');
    expect(advice(b, t, true)).toContain('내가 위험하다. 축원으로 살린다');
    t.slots = ['revive'];
    expect(urge(b, t)).toBe('revive');
  });

  it('쓸 수 없거나 앞사람이 일으키기로 했으면 권하지 않는다', () => {
    const { b, t, w } = scene();
    b.bag.ginseng = 1;
    const soon = look(b, t, { rogue: does({ kind: 'item', item: 'ginseng', target: w.uid }) });
    expect(urge(soon.b, t)).toBeNull();
    t.cooldown.revive = 2;
    expect(urge(b, t)).toBeNull();
  });
});

describe('주술사가 처음부터 골라 두는 술법', () => {
  const scene = (slots: SkillId[], mp = 1): { b: Battle; m: Unit } => {
    const b = stage({ heroes: ['mage'], mobs: ['rat'] });
    const m = hero(b, 'mage');
    m.slots = slots;
    m.mp = m.maxMp * mp;
    return { b, m };
  };

  it('곧바로 때리는 것, 나중에 떨어지는 것, 마력을 채우는 것의 차례다', () => {
    const pick = (...x: Parameters<typeof scene>): SkillId | null => (({ b, m }) => bolt(b, m))(scene(...x));
    expect(pick(['hell', 'meteor', 'mana', 'fire'])).toBe('fire');
    expect(pick(['hell', 'meteor', 'mana', 'shock'])).toBe('meteor');
    expect(pick(['hell', 'meteor', 'mana', 'shock'], 0)).toBe('mana');
  });

  it('반 넘게 남은 마력은 채우지 않고, 모두 거는 필살기는 직접 고르게 둔다', () => {
    const { b, m } = scene(['hell', 'meteor', 'mana', 'shock'], 0.8);
    m.cooldown.meteor = 3;
    expect(blockedBy(b, m, 'hell')).toBeNull();
    expect(bolt(b, m)).toBeNull();
    m.mp = m.maxMp * 0.4;
    expect(bolt(b, m)).toBe('mana');
  });
});

describe('무너졌던 왕이 일어선 다음', () => {
  it('맹공만 보통으로 되돌리고, 무너져 있는 동안과 여느 때에는 그대로 이어 받는다', () => {
    const b = stage({ heroes: PARTY, mobs: ['tusk'], boss: 'tusk' });
    expect(toppled(b)).toBe(false);
    foe(b).status.broken = 1;
    expect(toppled(b)).toBe(true);
    for (const pose of STANCE_IDS) {
      expect(carried(pose, true, false)).toBe(pose === 'assault' ? 'normal' : pose);
      for (const [was, now] of [[true, true], [false, false], [false, true]] as const) expect(carried(pose, was, now)).toBe(pose);
    }
  });
});

describe('공을 물어 오는 왕 앞에서', () => {
  const scene = (slots: SkillId[]): { b: Battle; m: Unit; f: Unit } => {
    const b = stage({ heroes: PARTY, mobs: ['balldog'], boss: 'balldog' });
    const m = hero(b, 'mage');
    m.slots = slots;
    return { b, m, f: foe(b) };
  };

  it('던질 만한 가벼운 기술을 권하고, 그것으로 왕을 겨눈다', () => {
    const { b, m, f } = scene(['hell', 'thunder', 'frost', 'fire']);
    expect(urge(b, m)).toBe('fire');
    expect(dueFoe(b, m, 'fire', [], [f])).toBe(f);
    expect(all(turn(b, { mage: cast(m, 'fire', f) }), 'mobskill').map((e) => e.skill)).toContain(rule('balldog', 'fetch').catches);
  });

  it('누가 이미 던졌거나, 물고 돌아온 턴이거나, 던질 것이 필살기뿐이면 권하지 않는다', () => {
    const { b, m, f } = scene(['fire']);
    expect(urge(look(b, m, { rogue: cast(hero(b, 'rogue'), 'backstab', f, 1, 'first') }).b, m)).toBeNull();
    turn(b, { mage: cast(m, 'fire', f) });
    expect(f.mem.back).toBe(b.round);
    expect(urge(b, m)).toBeNull();
    const only = scene(['hell']);
    expect(urge(only.b, only.m)).toBeNull();
  });
});

describe('주인에게 졌을 때 짚어 주는 것', () => {
  it('끼운 기술의 이름만 말한다', () => {
    for (const slots of [['taegeuk', 'double'], ['backstab', 'hide'], ['fire', 'shock'], ['heal', 'curse'], ['curse', 'judge'], []] as SkillId[][]) {
      for (const charged of [true, false]) {
        const said = Object.values(SKILLS).filter((s) => hindsight(slots, charged).includes(s.name));
        expect(said.every((s) => slots.includes(s.id)), `${slots.join()} ${said.map((s) => s.name).join()}`).toBe(true);
      }
    }
  });

  it('적이 기를 모은 적이 있고 끊을 기술이 있을 때만 끊으라고 한다', () => {
    expect(hindsight(['fire', 'shock'], true)).toContain(SKILLS.shock.name);
    expect(hindsight(['fire', 'shock'], false)).not.toContain('끊는다');
    expect(hindsight(['fire'], true)).not.toContain('끊는다');
    expect(hindsight(['quake'], true)).toContain(SKILLS.quake.name);
  });

  it('무엇을 끼웠든 할 말이 있다', () => {
    expect(hindsight([], false)).toContain('수비');
    expect(hindsight(['heal', 'curse'], false)).toContain(SKILLS.heal.name);
  });
});

describe('기를 모은 적이 다른 적과 함께 있을 때', () => {
  /** 외다리왜가리 둘이 불반디와 섰다. gritty면 앞의 왜가리는 한 번 끊겨 이를 악물었다 */
  const scene = (gritty: boolean): { b: Battle; u: Unit; full: Unit[]; wisp: Unit } => {
    const b = stage({ heroes: ['mage'], mobs: ['onefoot', 'onefoot', 'dokbul'] });
    calm(b);
    const [one, two, wisp] = [foe(b, 0), foe(b, 1), foe(b, 2)];
    for (const f of [one, two]) Object.assign(f, { charging: { skill: 'stomp' }, plan: { kind: 'skill', skill: 'stomp' } });
    Object.assign(one, { name: '앞 왜가리' });
    Object.assign(two, { name: '뒤 왜가리' });
    if (gritty) one.status.grit = 9;
    wisp.hp = 1;
    const u = hero(b, 'mage');
    u.slots = ['shock'];
    return { b, u, full: [one, two], wisp };
  };

  it('끊는 기술은 끊을 수 있는 적을 먼저 겨눈다', () => {
    for (const gritty of [false, true]) {
      const { b, u, full } = scene(gritty);
      expect(dueFoe(b, u, 'shock', readyLinks(b, u), reachable(b, u, 'any'))?.name).toBe(full[gritty ? 1 : 0]!.name);
      expect(dueFoe(b, u, 'fire', readyLinks(b, u), reachable(b, u, 'any'))).toBeUndefined();
      expect(advice(b, u, false)).toContain(`${full[gritty ? 1 : 0]!.name}가 기를 모았다`);
    }
  });

  it('설명은 겨눈 적에게 일어날 일을 말한다', () => {
    const { b, full: [one, two], wisp } = scene(true);
    expect(breaks(b, one)).toContain('끊기지 않는다');
    expect(breaks(b, two)).toMatch(/지금 쓰면 뒤 왜가리.* 끊는다/);
    expect(breaks(b, wisp)).toMatch(/뒤 왜가리.* 겨눠야/);
    expect(breaks(b)).toMatch(/지금 쓰면 뒤 왜가리.* 끊는다/);
    two!.charging = null;
    expect(breaks(b, wisp)).toBeNull();
  });

  it('그 적보다 늦을 수 있으면 끊는다고 단정하지 않는다', () => {
    const { b, full: [one] } = scene(false);
    expect(breaks(b, one, () => 1)).toContain('끊는다');
    expect(breaks(b, one, () => 0.6)).toMatch(/^늦을 수 있다/);
    expect(advice(b, hero(b, 'mage'), false)).toContain('선공 자세로 마비를 쓰면 끊긴다');
  });

  it('앞사람이 끊기로 한 적은 다시 시키지 않고, 남은 적을 끊게 한다', () => {
    const b = stage({ heroes: ['mage', 'rogue'], mobs: ['onefoot', 'onefoot'] });
    calm(b);
    for (const f of foes(b)) Object.assign(f, { charging: { skill: 'stomp' }, plan: { kind: 'skill', skill: 'stomp' } });
    const r = hero(b, 'rogue');
    r.slots = ['vital'];
    const first = cast(hero(b, 'mage'), 'shock', foe(b, 0), 1, 'first');
    const soon = look(b, r, { mage: first });
    expect(dueFoe(soon.b, soon.me, 'vital', [], living(soon.b, 'enemy'))?.uid).toBe(foe(b, 1).uid);
    // 하나뿐이면 더 끊을 것이 없다
    foe(b, 1).hp = 0;
    const done = look(b, r, { mage: first });
    expect([urge(b, r), urge(done.b, done.me)]).toEqual(['vital', null]);
    expect(advice(done.b, done.me, true)).toBeNull();
  });
});

describe('연계가 걸려 있을 때', () => {
  const [ICE, ZEAL] = [LINKS.shatter, LINKS.spirited];
  const both = ICE.by.find((id) => ZEAL.by.includes(id))!;
  /** 강신을 받은 전사 앞에 적 둘. frozen이면 뒤에 선 적만 얼어 있다 */
  const scene = (frozen: boolean): { b: Battle; w: Unit; due: Unit | undefined } => {
    const b = stage({ heroes: ['warrior', 'mage', 'taoist'], mobs: ['fox', 'rat'] });
    calm(b);
    const w = hero(b, 'warrior');
    w.slots = [both];
    w.status[ZEAL.mark] = 3;
    if (frozen) foe(b, 1).status[ICE.mark] = 3;
    return { b, w, due: dueFoe(b, w, both, readyLinks(b, w), reachable(b, w, SKILLS[both].reach)) };
  };

  it('표시가 붙은 적을 먼저 겨누고, 사람에게 걸린 연계뿐이면 치던 적을 바꾸지 않는다', () => {
    const { b, due } = scene(true);
    expect(due?.uid).toBe(foe(b, 1).uid);
    expect(scene(false).due).toBeUndefined();
  });

  it('적에게 붙은 표시부터 알린다', () => {
    const say = ({ b, w }: ReturnType<typeof scene>): string => chain(b, w)!;
    expect(say(scene(true))).toContain(ICE.name);
    expect(say(scene(false))).toContain(ZEAL.name);
  });
});

describe('명령판의 귀띔', () => {
  /** 주술사의 이름을 부른 저승 까마귀 앞 */
  const named = (): Battle => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['reaper'], boss: 'reaper' });
    hero(b, 'warrior').mem.called = 0;
    hero(b, 'mage').mem.called = b.round;
    return b;
  };

  it('기세가 가득하면 이름이 불린 동료와 합격기를 쓰지 말라고 한다', () => {
    const b = named();
    const u = hero(b, 'warrior');
    b.momentum = 40;
    expect(advice(b, u, false)).toMatch(/이름이 불렸다.*나는 쳐도 된다/);
    b.momentum = 100;
    expect(advice(b, u, false)).toMatch(/이름이 불렸다.*합격기만 쓰지 않으면/);
  });

  it('저승 바람을 알린 턴에는 불린 사람도 남은 사람도 수비로 받으라고 한다', () => {
    const b = named();
    const lord = b.units.find((x) => x.mob === 'reaper')!;
    Object.assign(lord, { plan: { kind: 'skill', skill: 'deathwind' }, tell: { text: '저승 바람', tone: 'warn' } });
    expect(advice(b, hero(b, 'warrior'), true)).toMatch(/저승 바람이 모두에게 오니 수비로 받는다/);
    expect(advice(b, hero(b, 'mage'), true)).toMatch(/저승 바람이 오니 수비 자세로 쉰다/);
  });

  it('이름이 불린 사람이 반격 자세로 쉬면 대답한 것이 되지 않는다', () => {
    const b = named();
    expect(advice(b, hero(b, 'mage'), false)).toContain('쉬거나 반격 자세로');
    turn(b, { mage: does({ kind: 'rest' }, 'counter') });
    expect(hero(b, 'mage').mem.named ?? 0).toBe(0);
  });

  const lit = (light: number): { b: Battle; u: Unit; orb: Unit } => {
    const b = stage({ heroes: ['mage', 'warrior'], mobs: ['imugi', 'orb'], boss: 'imugi' });
    const orb = foes(b).find((f) => f.mob === 'orb')!;
    orb.mem.light = light;
    const u = hero(b, 'mage');
    cast(u, 'shock');
    return { b, u, orb };
  };

  it('여의주의 빛이 거의 찼으면 단추와 글이 모두 여의주에 거는 마비를 권한다', () => {
    const { b, u, orb } = lit(ORB_FULL - 1);
    expect(shatter(b, u)).toEqual({ orb, skill: 'shock' });
    expect(urge(b, u)).toBe('shock');
    expect(advice(b, u, false)).toContain('여의주에 마비를 걸면');
  });

  it('빛이 다 찬 턴에는 마비가 소용없으므로 깨는 기술을 권한다', () => {
    const { b, u } = lit(ORB_FULL);
    expect(shatter(b, u)!.skill).not.toBe('shock');
    expect(SKILLS[urge(b, u)!].blow).toBeDefined();
  });

  it('숨어 있는 도적에게는 숨은 덕을 버리는 기술을 권하지 않는다', () => {
    const b = stage({ heroes: ['rogue'], mobs: ['gumiho'], boss: 'gumiho' });
    foe(b).status.broken = 2;
    const u = hero(b, 'rogue');
    const best = (...slots: SkillId[]): SkillId | null => (Object.assign(u, { slots }), urge(b, u));
    expect(best('dance', 'backstab')).toBe('dance');
    u.status.hide = 2;
    expect(best('dance', 'backstab')).toBe('backstab');
    expect(best('dance')).toBeNull();
    expect(advice(b, u, false)).not.toContain(SKILLS.dance.name);
  });

  it('앞사람이 마력을 채워 주기로 했으면, 스스로 마력을 채우는 기술은 권하지 않는다', () => {
    const b = stage({ heroes: ['mage', 'warrior'], mobs: ['gumiho'], boss: 'gumiho' });
    foe(b).status.broken = 2;
    const u = hero(b, 'mage');
    Object.assign(u, { slots: ['mana', 'fire'], mp: Math.round(u.maxMp * 0.5) });
    const best = (given: Record<string, Order>): SkillId | null => urge(look(b, u, given).b, u);
    expect([best({}), best({ warrior: does({ kind: 'item', item: 'wine', target: u.uid }) })]).toEqual(['mana', 'fire']);
  });

  it('여의주가 마비를 버티는 중이면 깨는 기술을 권한다', () => {
    const { b, u, orb } = lit(ORB_FULL - 1);
    orb.status.steady = 3;
    expect(shatter(b, u)!.skill).not.toBe('shock');
  });

  it('몸을 달구는 불가살이가 마비를 버티는 중이면 다음 턴까지 아끼게 한다', () => {
    const b = stage({ heroes: ['mage'], mobs: ['bulgasari'], boss: 'bulgasari' });
    const [u, lord] = [hero(b, 'mage'), foe(b)];
    cast(u, 'shock');
    Object.assign(lord, { form: 1, plan: { kind: 'charge', skill: 'inferno' } });
    expect(advice(b, u, false)).toContain('움직이기 전에 마비를 걸면');
    lord.status.steady = 2;
    expect(advice(b, u, false)).toContain('아껴 두었다가 다음 턴에');
  });

  describe('다음 턴에 큰 것이 올 때', () => {
    /** 땅을 긁는 외엄니 앞의 주술사 */
    const pawing = (): { b: Battle; u: Unit; lord: Unit } => {
      const b = stage({ heroes: ['mage'], mobs: ['tusk'], boss: 'tusk' });
      const [u, lord] = [hero(b, 'mage'), foe(b)];
      cast(u, 'shock');
      lord.plan = { kind: 'charge', skill: 'rush', target: u.uid };
      return { b, u, lord };
    };

    it('끊는 기술이 있으면 아껴 두라고 한다', () => {
      const { b, u } = pawing();
      expect(advice(b, u, false)).toContain('마비를 아껴 두었다가');
    });

    it.each(['gumiho', 'onefoot'] as const)('%s가 기를 모으는 턴에도 아껴 두라고 한다', (mob) => {
      const b = stage({ heroes: ['mage'], mobs: [mob], boss: mob === 'gumiho' ? mob : undefined });
      const u = hero(b, 'mage');
      cast(u, 'shock');
      Object.assign(foe(b), { form: 1, plan: { kind: 'charge', skill: mob === 'gumiho' ? 'foxstorm' : 'stomp' } });
      expect(advice(b, u, false)).toMatch(/기를 모은다.*마비를 아껴 두었다가/);
      u.slots = ['fire'];
      expect(advice(b, u, false)).toMatch(/기를 모은다.*수비로 받는다/);
    });

    it('쓰러지려는 사람이 있으면 살리는 것부터 알린다', () => {
      const b = stage({ heroes: ['taoist', 'warrior'], mobs: ['onefoot'] });
      const u = hero(b, 'taoist');
      cast(u, 'heal');
      Object.assign(foe(b), { form: 1, plan: { kind: 'charge', skill: 'stomp' } });
      expect(advice(b, u, false)).toContain('기를 모은다');
      hero(b, 'warrior').hp = 1;
      expect(advice(b, u, false)).toMatch(/위험하다.*살린다/);
    });

    it('오기를 부리는 적에게는 끊지 말고 받으라고 한다', () => {
      const { b, u, lord } = pawing();
      lord.status.grit = 9;
      expect(advice(b, u, false)).not.toContain('아껴');
      expect(advice(b, u, false)).toContain('끊기지 않는다');
      Object.assign(lord, { mob: 'bulgasari', form: 1, plan: { kind: 'charge', skill: 'inferno' } });
      lord.status.steady = 3;
      expect(advice(b, u, false)).not.toContain('아껴');
      expect(advice(b, u, false)).toContain('끊기지 않는다');
    });

    it('막아도 뚫는 적에게는 수비로 받으라고 하지 않는다', () => {
      const b = stage({ heroes: ['warrior'], mobs: ['mantis'] });
      const [u, f] = [hero(b, 'warrior'), foe(b)];
      u.slots = [];
      const { skill } = MOBS.mantis.windup!;
      for (const grit of [false, true]) {
        for (const kind of ['charge', 'skill'] as const) {
          Object.assign(f, { stance: 'normal', charging: kind === 'skill' ? { skill } : null, plan: { kind, skill } });
          f.status = grit ? { grit: 9 } : {};
          const text = advice(b, u, false);
          expect(text, `${kind}, ${grit}`).toMatch(/막지 말고 먼저 잡는다$/);
          expect(text).not.toContain('수비');
        }
      }
    });

    it('다음 턴에도 쉬고 있을 기술을 아끼라고 하지 않는다', () => {
      const { b, u } = pawing();
      u.cooldown.shock = 2;
      expect(advice(b, u, false)).not.toContain('아껴');
      // 이번 턴이 끝나면 풀린다
      u.cooldown.shock = 1;
      expect(advice(b, u, false)).toContain('마비를 아껴 두었다가');
    });
  });

  it('남이 붙잡힌 씨름도 어느 자세로 맞서야 이기는지 알려 준다', () => {
    for (const [lean, { beat }] of LEANS.entries()) {
      const b = stage({ heroes: ['warrior', 'mage'], mobs: ['dokkaebi'], boss: 'dokkaebi' });
      Object.assign(foe(b), { plan: { kind: 'skill', skill: 'wrestle', target: 'warrior' } });
      foe(b).mem.lean = lean;
      for (const u of living(b, 'ally')) expect(advice(b, u, true), u.name).toContain(`${STANCES[beat].name} 자세로 맞붙으면 이긴다`);
      expect(advice(b, hero(b, 'mage'), true)).toContain(`${hero(b, 'warrior').name}의 샅바`);
      // 붙잡힌 사람에게는 이기는 자세의 단추에도 적는다
      const marked = (cls: ClassId): StanceId[] => STANCE_IDS.filter((s) => poseRole(b, hero(b, cls), {}, s, does({ kind: 'rest' })) !== null);
      expect([marked('warrior'), marked('mage')]).toEqual([[beat], []]);
    }
  });

  describe('적의 자세를 읽어 줄 때', () => {
    it('끼운 기술 가운데 되받아 맞는 것만 짚는다', () => {
      const b = stage({ heroes: ['warrior', 'mage'], mobs: ['turtle', 'turtle'] });
      foe(b).stance = 'counter';
      const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
      w.slots = ['taegeuk', 'double', 'pierce', 'last'];
      expect(readStance(b, w, foe(b))).toContain(`${SKILLS.double.name} 말고 다른 기술로`);
      w.slots = ['taegeuk', 'pierce', 'last'];
      expect(readStance(b, w, foe(b))).toMatch(/되받아친다\. 기술로 친다$/);
      expect(readStance(b, m, foe(b))).toMatch(/되받아친다\. 기술로 친다$/);
    });

    it('굳은 적은 되받아치지 못하므로 조심시키지 않는다', () => {
      const b = stage({ heroes: ['warrior'], mobs: ['turtle'] });
      foe(b).stance = 'counter';
      expect(readStance(b, hero(b, 'warrior'), foe(b))).toContain('되받아친다');
      foe(b).status.stun = 1;
      expect(readStance(b, hero(b, 'warrior'), foe(b))).toBeNull();
    });

    it('때리는 기술이 없으면 기술로 치라거나 아껴 두라고 하지 않는다', () => {
      const b = stage({ heroes: ['taoist'], mobs: ['turtle'], level: 5 });
      const u = hero(b, 'taoist');
      expect(u.slots.some((id) => SKILLS[id].blow)).toBe(false);
      foe(b).stance = 'counter';
      expect(readStance(b, u, foe(b))).toMatch(/되받아친다\. 이번 턴은 치지 않고 넘긴다$/);
      foe(b).stance = 'guard';
      expect(readStance(b, u, foe(b))).toMatch(/반만 들어간다$/);
    });

    it('적이 하나뿐이면 다른 적을 치라고 하지 않는다', () => {
      const b = stage({ heroes: ['warrior'], mobs: ['crab', 'crab'] });
      const u = hero(b, 'warrior');
      foe(b).stance = 'guard';
      expect(readStance(b, u, foe(b))).toContain('다른 적부터');
      foe(b, 1).hp = 0;
      expect(living(b, 'enemy').length).toBe(1);
      expect(readStance(b, u, foe(b))).not.toContain('다른 적');
    });

    it('뒷줄을 가리는 적 앞에서는 다른 적부터 치라고 하지 않는다', () => {
      const b = stage({ heroes: ['warrior'], mobs: ['bumble', 'bee'] });
      const [u, wall, back] = [hero(b, 'warrior'), foe(b), foe(b, 1)];
      Object.assign(wall, { row: 0, stance: 'guard' });
      back.row = 1;
      expect(readStance(b, u, wall)).not.toContain('다른 적');
      // 굳어서 가리지 못하면 뒷줄을 먼저 친다
      wall.status.stun = 1;
      expect(readStance(b, u, wall)).toContain('다른 적부터');
    });
  });
});

describe('곁 사냥터의 왕과 맞설 때', () => {
  /** 왕이 그 일을 하려 할 때까지 보낸 싸움. 주술사는 기를 끊을 기술이 없다 */
  const until = (king: KingId, want: (f: Unit) => boolean): { b: Battle; f: Unit; u: Unit } => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: [king], boss: king });
    const [f, u] = [foe(b), hero(b, 'mage')];
    for (const x of b.units) Object.assign(x, x.side === 'ally' ? { hp: 99_999, maxHp: 99_999, evade: 0 } : { hp: 1_000_000, maxHp: 1_000_000, def: 0, evade: 0 });
    u.slots = ['fire'];
    for (let i = 0; !want(f); i++) {
      if (i > 30) throw new Error('기다리던 때가 오지 않는다');
      turn(b);
    }
    return { b, f, u };
  };
  const doing = (skill: string, kind: string) => (f: Unit): boolean => f.plan?.kind === kind && 'skill' in f.plan && f.plan.skill === skill;
  /** 왕과 네 사람. 주술사는 화염부만 쓴다 */
  const four = (king: KingId): { b: Battle; f: Unit; u: Unit } => {
    const b = stage({ heroes: ['warrior', 'rogue', 'mage', 'taoist'], mobs: [king], boss: king });
    for (const x of b.units) Object.assign(x, x.side === 'ally' ? { hp: 99_999, maxHp: 99_999, evade: 0 } : { hp: 1_000_000, maxHp: 1_000_000, atk: 1, def: 0, evade: 0 });
    const u = hero(b, 'mage');
    u.slots = ['fire'];
    return { b, f: foe(b), u };
  };

  it('삼키려 하면 끊거나 수비로 받으라고 한다', () => {
    const { b, f, u } = until('bullfrog', doing('gulp', 'charge'));
    expect(advice(b, u, false)).toMatch(/볼을 부풀린다.*삼킨다.*수비로 받는다/);
    u.slots = ['shock'];
    expect(advice(b, u, false)).toMatch(/볼을 부풀린다.*아껴 두었다가/);
    turn(b);
    expect(doing('gulp', 'skill')(f)).toBe(true);
    expect(advice(b, u, false)).toMatch(/삼키려 한다.*쓰면 끊긴다/);
    u.slots = ['fire'];
    expect(advice(b, u, false)).toMatch(/삼키려 한다.*수비로 받으면 턱이 빠진다/);
  });

  it('배를 얼마나 더 때려야 뱉는지 그대로 알려 준다', () => {
    const { b, f } = until('bullfrog', (x) => x.form === 1);
    const free = living(b, 'ally').find((x) => !has(x, 'gulped'))!;
    Object.assign(free, { atk: 1, crit: 0 });
    const need = Number(/배를 (\d+)만큼/.exec(advice(b, free, false)!)![1]);
    /** 배를 미리 hurt만큼 때려 둔 채 한 턴을 보낸다. 이번 턴에 더 때린 만큼과 왕의 모습을 돌려준다 */
    const pass = (hurt: number): [dealt: number, form: number] => {
      const c = structuredClone(b);
      const lord = foe(c);
      lord.hp -= hurt;
      const before = lord.hp;
      resolveRound(c, Object.fromEntries(living(c, 'ally').map((x) => [x.uid, does(x.uid === free.uid ? { kind: 'attack', target: lord.uid } : { kind: 'rest' })])));
      return [before - lord.hp, lord.form];
    };
    const [dealt, form] = pass(0);
    expect([dealt < need, form, f.form]).toEqual([true, 1, 1]);
    expect(pass(need - dealt - 1)).toEqual([dealt, 1]);
    expect(pass(need - dealt)).toEqual([dealt, 0]);
  });

  it('내리꽂으려 하면 끊거나 수비로 받으라고 하고, 떠 있으면 닿는 법을 안다', () => {
    const { b, u } = until('stork', doing('plunge', 'skill'));
    expect(advice(b, u, false)).toMatch(/에게 내리꽂는다.*수비로 받으면 부리가 땅에 박힌다/);
    u.slots = ['shock'];
    expect(advice(b, u, false)).toMatch(/에게 내리꽂는다.*쓰면 떨어진다/);
  });

  it('떠 있는 적에게 닿지 않는 기술로 끊으라고 하지 않는다', () => {
    const { b, f } = until('stork', doing('soar', 'skill'));
    const w = hero(b, 'warrior');
    w.slots = ['quake'];
    expect(advice(b, w, false)).toMatch(/날아오르려 한다.*수비로 받는다/);
    turn(b);
    expect(has(f, 'aloft')).toBe(true);
    expect(breaks(b, null, () => 1, skillTargets(b, w, 'quake'))).toBeNull();
    // 땅에 선 적의 기는 끊는다
    const frog = until('bullfrog', doing('gulp', 'charge')).b;
    hero(frog, 'warrior').slots = ['quake'];
    expect(advice(frog, hero(frog, 'warrior'), false)).toMatch(/땅울림.*아껴 두었다가/);
  });

  it('앞사람의 몫만으로 뱉으면 더 때릴 만큼을 적지 않는다', () => {
    const { b, f } = until('bullfrog', (x) => x.form === 1);
    const free = living(b, 'ally').find((x) => !has(x, 'gulped'))!;
    expect(advice(b, free, false)).toMatch(/배를 \d+만큼 더 때리면 뱉는다$/);
    // 앞사람들이 때리고 난 싸움을 본다
    f.hp -= f.maxHp * 0.2;
    expect(advice(b, free, false)).toMatch(/배 속에 있다. 앞사람이 때리고 나면 뱉는다$/);
  });

  it('배 속에 있는 사람을 고치라고 하지 않는다', () => {
    const b = stage({ heroes: ['warrior', 'taoist'], mobs: ['bullfrog'], boss: 'bullfrog' });
    const [w, t, f] = [hero(b, 'warrior'), hero(b, 'taoist'), foe(b)];
    t.slots = ['heal'];
    Object.assign(w, { hp: 1 });
    expect(urge(b, t)).toBe('heal');
    w.status.gulped = 3;
    Object.assign(f, { form: 1, plan: { kind: 'idle' } });
    f.mem.belly = f.hp;
    expect(urge(b, t)).toBeNull();
    expect(advice(b, t, false)).toMatch(/배 속에 있다.*더 때리면 뱉는다/);
  });

  it('돌부처 모습이어도 반격 자세를 잡은 턴에만 되받아친다고 한다', () => {
    const { b, f, u } = until('moleking', (x) => x.form === 4);
    const said = new Map<boolean, number>();
    for (let i = 0; i < 40; i++) {
      if (f.form === 4) {
        const back = f.stance === 'counter';
        expect(advice(b, u, false)!.includes('되받아친다')).toBe(back);
        said.set(back, (said.get(back) ?? 0) + 1);
      }
      turn(b);
    }
    expect([...said.keys()].sort()).toEqual([false, true]);
  });

  it('껍데기의 수와 맨몸을 읽어 준다', () => {
    const { b, f, u } = until('snailking', () => true);
    expect(advice(b, u, false)).toContain(`껍데기가 ${f.mem.shell}겹 남았다`);
    Object.assign(f, { form: 1, plan: { kind: 'idle' } });
    expect(advice(b, u, false)).toContain('맨몸이다');
  });

  it('둔갑한 모습마다 잘 듣는 것을 말한다', () => {
    const seen = new Set<string>();
    const { b, f, u } = until('moleking', (x) => x.form === 1);
    for (let i = 0; i < 12; i++) {
      const bane = MOBS.moleking.bane![f.form]!;
      const said = advice(b, u, false);
      if (f.form > 0) {
        seen.add(said!);
        if (tastes(bane)) expect(said).toContain(tastes(bane)!);
      }
      turn(b);
    }
    expect(seen.size).toBeGreaterThan(3);
    expect(tastes({ fire: 0.5, ice: 1.5, bolt: 1.2 })).toBe(`${ELEMS.ice}, ${ELEMS.bolt}가 잘 듣고 ${ELEMS.fire}은 덜 듣는다`);
    expect(tastes({})).toBeNull();
  });

  it('허물을 벗기 전에는 걸지 말라고 하고, 벗은 뒤에는 허물부터 치우라고 한다', () => {
    const { b, f, u } = until('housesnake', doing('shed', 'skill'));
    expect(advice(b, u, false)).toMatch(/허물을 벗으려 한다.*모두 씻긴다/);
    turn(b);
    expect(f.form).toBe(1);
    expect(advice(b, u, false)).toMatch(/앞에서 대신 맞는다. 먼저 치운다$/);
    u.slots = ['fire', 'thunder'];
    expect(advice(b, u, false)).toContain(`${SKILLS.thunder.name}은 뒤에 있는 ${f.name}에게도 닿는다`);
  });

  it('허물이 앞을 막은 동안에는 무너진 왕에게 닿지 않는 기술을 권하지 않는다', () => {
    const b = stage({ heroes: ['taoist'], mobs: ['housesnake', 'slough'], boss: 'housesnake' });
    const t = hero(b, 'taoist');
    foe(b).status.broken = 2;
    t.slots = ['curse'];
    expect(urge(b, t)).toBeNull();
    foe(b, 1).hp = 0;
    expect(urge(b, t)).toBe('curse');
  });

  it.each([['cicadaking', /흥이 오른다/], ['cursetiger', /저주/], ['inkmaster', /말라고 한다/], ['carpking', /폭포/], ['millotter', /빈칸까지/]] as const)('천벌로 무너져도 규칙이 그대로 도는 왕 앞에서는 규칙부터 말한다: %s', (king, says) => {
    const b = stage({ heroes: ['warrior', 'rogue', 'mage', 'taoist'], mobs: [king], boss: king });
    const [f, u] = [foe(b), hero(b, 'warrior')];
    f.status.broken = 2;
    expect(advice(b, u, false)).toMatch(says);
    // 제 규칙으로 무너지면 하던 일을 멈춘다
    f.plan = { kind: 'idle' };
    expect(advice(b, u, false)).toContain('무너졌다');
  });

  it('이어 때리는 왕은 느려지게 하는 기술이 있으면 그것을, 없으면 반격 자세를 권한다', () => {
    const { b, f, u } = until('centking', (x) => /번 때린다/.test(x.tell?.text ?? ''));
    b.round = 1;
    expect(advice(b, u, false)).toMatch(/반격 자세로 받으면/);
    u.slots = ['frost'];
    expect(advice(b, u, false)).toMatch(new RegExp(`${SKILLS.frost.name}.*느려지게 하면 한 번만 때린다$`));
    f.status.frost = 2;
    expect(advice(b, u, false)).toBeNull();
  });

  it('다시 돋게 하는 왕은 곁의 적부터 줄이라고 하고, 몇 번 남았는지 센다', () => {
    const b = stage({ heroes: ['mage'], mobs: ['reishi', ...escortOf('reishi')], boss: 'reishi' });
    const [f, u] = [foe(b), hero(b, 'mage')];
    u.slots = ['fire'];
    f.plan = { kind: 'idle' };
    expect(advice(b, u, false)).toMatch(/턴마다 아문다.*불로 태우면 다시 돋지 않는다/);
    f.plan = { kind: 'skill', skill: 'sowspore' };
    expect(advice(b, u, false)).toMatch(/포자를 심으려 한다. 앞으로 2번 더 할 수 있다/);
    u.slots = ['shock'];
    expect(advice(b, u, false)).toMatch(/포자를 심으려 한다. 움직이기 전에 .* 막는다/);
  });

  it('캄캄하면 하려는 일을 말하지 않고, 불을 맞히면 비틀거린다고 한다', () => {
    const { b, f, u } = until('wellfrog', (x) => x.form === 1);
    expect(readStance(b, u, f)).toBeNull();
    expect(advice(b, u, false)).toMatch(/^캄캄하다. .* 맞히면 눈이 부셔 비틀거린다$/);
    const lit = structuredClone(b);
    turn(lit, { mage: cast(hero(lit, 'mage'), 'fire', foe(lit)) });
    expect([foe(lit).form, has(foe(lit), 'broken')]).toEqual([0, true]);
    u.slots = ['shock'];
    expect(advice(b, u, false)).toMatch(/^캄캄해서 .* 수비로 버틴다$/);
  });

  it('얼마나 크게 때려야 뒤집히는지 그대로 알려 준다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['roachking'], boss: 'roachking' });
    calm(b);
    const [f, u] = [foe(b), hero(b, 'warrior')];
    const need = Number(/한 번에 (\d+)만큼/.exec(advice(b, u, false)!)![1]);
    /** 앞서 short만큼 다친 것으로 치고 한 대를 때린다. 때린 만큼과 뒤집혔는지를 돌려준다 */
    const slap = (short: number): [dealt: number, over: boolean] => {
      const c = structuredClone(b);
      foe(c).mem.struck = short;
      turn(c, { warrior: does({ kind: 'attack', target: f.uid }) });
      return [f.hp - foe(c).hp, has(foe(c), 'broken')];
    };
    const [dealt] = slap(0);
    expect(dealt).toBeLessThan(need);
    expect(slap(need - dealt - 1)).toEqual([dealt, false]);
    expect(slap(need - dealt)).toEqual([dealt, true]);
  });

  describe('여우굴 둘레의 왕', () => {
    /** 왕과 데려온 것, 네 사람. 주술사는 화염부만 쓴다 */
    const court = (king: KingId, extra: MobId[] = escortOf(king)): { b: Battle; f: Unit; u: Unit } => {
      const b = stage({ heroes: ['warrior', 'rogue', 'mage', 'taoist'], mobs: [king, ...extra], boss: king });
      for (const x of b.units) Object.assign(x, x.side === 'ally' ? { hp: 99_999, maxHp: 99_999, evade: 0 } : { hp: 1_000_000, maxHp: 1_000_000, def: 0, evade: 0, tell: null, stance: 'normal', plan: { kind: 'idle' } });
      const u = hero(b, 'mage');
      u.slots = ['fire'];
      return { b, f: foe(b), u };
    };

    it('표적을 짚으면 누구를 노리는지 말하고, 호령할 수 있는 사람에게는 끌어오라고 한다', () => {
      const { b, f, u } = court('oneeye');
      const aim = (uid: string): void => void Object.assign(f, { plan: { kind: 'attack', target: uid }, tell: { text: '한 사람을 가리킨다', tone: 'warn', target: uid } });
      aim(u.uid);
      expect(advice(b, u, false)).toBe('모두 나를 노린다. 수비로 받는다');
      aim('taoist');
      expect(advice(b, u, false)).toMatch(/노린다. 그 사람은 수비로 받는다$/);
      const w = hero(b, 'warrior');
      w.slots = ['roar'];
      expect(advice(b, w, false)).toMatch(/나에게 쏠린다$/);
    });

    it('실로 감으려 하면 받는 법을, 감긴 사람이 있으면 푸는 법을 말한다', () => {
      const { b, f, u } = court('weaver', ['bobbin']);
      Object.assign(f, { plan: { kind: 'charge', skill: 'wrapup', target: 'taoist' } });
      expect(advice(b, u, false)).toMatch(/실을 뽑는다.*실로 감는다.*수비로 받는다/);
      Object.assign(f, { charging: { skill: 'wrapup', target: 'taoist' }, plan: { kind: 'skill', skill: 'wrapup', target: 'taoist' } });
      expect(advice(b, u, false)).toMatch(/수비로 받으면 실이 끊어진다/);
      Object.assign(f, { charging: null, plan: { kind: 'idle' } });
      hero(b, 'taoist').status.wrapped = 3;
      expect(advice(b, u, false)).toMatch(/감겨 있다. 실뭉치를 깨뜨리면 풀려난다. 불/);
    });

    it('홀린 사람을 삼키려 하면 정신을 차리게 하라고 한다', () => {
      const { b, f, u } = court('flytrap');
      hero(b, 'rogue').status.charm = 2;
      Object.assign(f, { plan: { kind: 'skill', skill: 'gobble', target: 'rogue' } });
      expect(advice(b, u, false)).toMatch(/홀려서 제 발로 들어간다. 그 전에 .*씻는다/);
      // 앞사람이 정신을 차리게 하기로 했으면 다시 시키지 않는다
      hero(b, 'taoist').spd = 999;
      const soon = look(b, u, { taoist: cast(hero(b, 'taoist'), 'purify') });
      expect(has(soon.b.units.find((x) => x.uid === 'rogue')!, 'charm')).toBe(false);
      expect(advice(soon.b, soon.me, false)).toBeNull();
    });

    it('떠 있는 왕에게 닿지 않는 기술로는 끊으라고 하지 않는다', () => {
      const { b, f } = court('eagle');
      const w = hero(b, 'warrior');
      w.slots = ['quake'];
      Object.assign(f, { status: { aloft: 3 }, charging: { skill: 'skyfall', target: w.uid }, plan: { kind: 'skill', skill: 'skyfall', target: w.uid } });
      // 땅에 남은 알에는 닿으므로 쓸 수는 있다
      expect(skillTargets(b, w, 'quake').map((x) => x.mob)).toEqual(['nestegg', 'nestegg']);
      expect(advice(b, w, false)).toMatch(/내리꽂는다. 수비로 받으면 부리가 땅에 박힌다$/);
      expect(urge(b, w)).toBeNull();
      const m = hero(b, 'mage');
      m.slots = ['shock'];
      expect(advice(b, m, false)).toMatch(/마비를 쓰면 떨어진다$/);
      expect(urge(b, m)).toBe('shock');
    });

    it('지키는 알은 깨뜨리면 성을 낸다고 알리고, 얼릴 수 있으면 얼리라고 한다', () => {
      const { b, u } = court('eagle');
      expect(advice(b, u, false)).toMatch(/두면 매가 되고, 깨뜨리면 .*성을 낸다. 얼리면 깨어나지 않는다/);
      foe(b, 1).mem.hatch = 1;
      expect(advice(b, u, false)).toMatch(/곧 매가 된다. 그 전에 깨뜨리면 .*성을 낸다$/);
      u.slots = ['frost'];
      expect(advice(b, u, false)).toMatch(/걸면 멎는다$/);
    });

    it('왕이 이미 성을 냈으면 남은 알은 여느 알처럼 깨뜨리라고 한다', () => {
      const { b, f, u } = court('eagle');
      f.status.rage = Infinity;
      expect(advice(b, u, false)).toBeNull();
      foe(b, 1).mem.hatch = 1;
      expect(advice(b, u, false)).toMatch(/곧 매가 된다. 그 전에 쓰러뜨린다$/);
    });

    it('형제가 고르지 않으면 많이 남은 쪽을, 뻗은 형제가 있으면 나머지를 치라고 한다', () => {
      const { b, f, u } = court('nutbros', ['nut2', 'nut3']);
      expect(advice(b, u, false)).toMatch(/껍데기가 \d겹 남았다.*가시에 찔린다/);
      Object.assign(f, { form: 1, mem: {} });
      expect(advice(b, u, false)).toBeNull();
      foe(b, 1).hp = 100_000;
      expect(advice(b, u, false)).toMatch(/^둘째 알밤만 쓰러뜨리면 곧 다시 일어난다. .+부터 깎는다$/);
      // 뒷줄에 있어 닿지 않는 형제부터 깎으라고 하지 않는다
      Object.assign(f, { hp: 500_000 });
      const w = hero(b, 'warrior');
      w.slots = ['double'];
      expect(reachable(b, w, 'near')).not.toContain(foe(b, 2));
      expect(advice(b, w, false)).toMatch(/다시 일어난다. 셋을 고르게 깎는다$/);
      foe(b, 1).status.sprawled = 2;
      expect(advice(b, u, false)).toMatch(/^둘째 알밤이 뻗어 있다. 일어나기 전에/);
    });

    it('숨은 산삼은 떨고 있는 잎을 치라고 하고, 땅을 흔들 수 있으면 그것을 알린다', () => {
      const { b, f, u } = court('oldginseng', ['sprout', 'sprout', 'sprout']);
      Object.assign(f, { plan: { kind: 'skill', skill: 'digin' } });
      expect(advice(b, u, false)).toMatch(/똑같은 잎이 3개 돋는다. 떨고 있는 것이 진짜다/);
      Object.assign(f, { form: 1, status: { under: 3 }, plan: { kind: 'idle' } });
      expect(advice(b, u, false)).toMatch(/떨고 있는 잎을 치면 끌려 나온다. 가짜를 건드리면/);
      const w = hero(b, 'warrior');
      w.slots = ['quake'];
      expect(advice(b, w, false)).toMatch(/땅울림을 쓰면 고를 것도 없이 튀어나온다/);
    });
  });

  describe('반달 고개 둘레의 왕', () => {
    it('달빛이 누구를 비추는지, 다음은 누구인지, 구름이 낀 턴은 어떤지 말한다', () => {
      const { b, u } = four('eagleowl');
      const w = hero(b, 'warrior');
      expect(advice(b, w, false)).toContain(`${rule('eagleowl', 'moon').bright}배로 들어가고`);
      expect(advice(b, u, false)).toBe(`달빛이 ${w.name}을 비춘다. 나머지가 때리면 50%만 들어간다. 다음은 ${hero(b, 'rogue').name}다`);
      turn(b);
      turn(b);
      expect(advice(b, u, false)).toContain('다음 턴에는 구름이 낀다');
      turn(b);
      expect(advice(b, u, false)).toContain('구름이 달을 가렸다');
    });

    it('엿보이는 사람과 나머지에게 저마다 할 말을 하고, 훔치러 오면 막는 길을 알린다', () => {
      const { b, f } = four('weaselking');
      const [w, t] = [hero(b, 'warrior'), hero(b, 'taoist')];
      for (const x of living(b, 'ally')) delete x.mem.eyed;
      w.mem.eyed = 1;
      f.mem.watch = 1;
      f.tell = { text: '손놀림을 엿본다', tone: 'warn', target: w.uid };
      expect(advice(b, w, false)).toContain('내 손놀림을 엿본다');
      expect(advice(b, t, false)).toContain(`${w.name}의 손놀림을 엿본다`);
      turn(b, { warrior: cast(w, 'quake') });
      expect([hero(b, 'rogue'), w].map((x) => advice(b, x, false))).toEqual([
        `${w.name}의 땅울림을 훔치러 온다. 빼앗겨도 한 턴에 크게 때리면 떨어뜨린다`,
        '내 땅울림을 훔치러 온다. 빼앗겨도 한 턴에 크게 때리면 떨어뜨린다',
      ]);
      t.slots = ['vajra'];
      expect(advice(b, t, false)).toContain('금강불괴를 걸어 두면 막아 낸다');
      turn(b);
      turn(b);
      const need = Math.ceil(f.maxHp * rule('weaselking', 'robber').drop);
      delete f.mem.watch;
      expect(advice(b, t, false)).toContain(`이번 턴에 모두 ${need}만큼 때리면 떨어뜨리고`);
    });

    it('지난 턴에 무슨 수를 썼는지 짚어 주고, 무릎을 꿇으면 마음 놓으라고 한다', () => {
      const { b, f, u } = four('mantisking');
      const w = hero(b, 'warrior');
      expect(advice(b, w, false)).toContain('모두 새 수로만 때리면');
      turn(b, { warrior: hit(f), mage: cast(u, 'fire', f) });
      expect(advice(b, w, false)).toBe('지난 턴과 같은 공격은 읽고 되받아친다. 다른 수로 때린다');
      expect(advice(b, u, false)).toBe('지난 턴과 같은 화염부는 읽고 되받아친다. 다른 수로 때린다');
      Object.assign(f, { form: 1, plan: { kind: 'idle' } });
      expect(advice(b, w, false)).toContain('같은 수라도');
    });

    it('한 걸음 밀려면 얼마나 남았는지, 언제 던져지는지 말한다', () => {
      const { b, f, u } = four('hornking');
      const r = rule('hornking', 'shove');
      Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null });
      const need = Math.ceil(f.maxHp * r.hold);
      expect(advice(b, u, false)).toContain(`이번 턴에 모두 ${need}만큼 때리면 한 걸음 밀린다`);
      f.mem.gauge = r.steps - 1;
      expect(advice(b, u, false)).toContain('한 걸음만 더 다가오면 모두 던져진다');
      Object.assign(f, { plan: { kind: 'skill', skill: r.toss } });
      expect(advice(b, u, false)).toContain('수비로 받는다');
    });

    it('박자마다 맞는 자세를 말한다', () => {
      const { b, u } = four('cicadaking');
      for (const beat of rule('cicadaking', 'song').beats) {
        expect(advice(b, u, false)).toContain(`${beat.word}! 모두 ${STANCES[beat.stance].name} 자세를`);
        turn(b);
      }
    });

    it('불을 끄는 칸과 한 턴의 끝을 말하고, 큰 불이 오면 그 사람이 할 수 있는 일을 알린다', () => {
      const { b, f, u } = four('flametiger');
      const r = rule('flametiger', 'blaze');
      expect(advice(b, u, false)).toBe(`불길이 ${r.bursts}칸이 되면 모두를 덮친다. 쉬면 ${r.dirt}칸을 끄고, 한 턴에 ${r.most}칸까지 꺼진다`);
      u.slots = ['frost'];
      expect(advice(b, u, false)).toContain(`서릿발은 ${r.ice}칸을 끄고`);
      Object.assign(f, { stance: 'normal', plan: { kind: 'skill', skill: r.inferno }, tell: { text: r.hint, tone: 'warn' } });
      expect(advice(b, u, false)).toContain('선공 자세로 서릿발을 쓴다');
      expect(advice(b, hero(b, 'rogue'), false)).toContain('둘이 선공 자세로 쉬거나');
    });
  });

  describe('달 없는 절 둘레의 왕', () => {
    const will = (f: Unit, skill: MobSkillId): Unit => Object.assign(f, { stance: 'normal', plan: { kind: 'skill', skill }, tell: null });

    it('먹으러 가는 턴이 빈틈임을 미리 말하고, 얼마를 때리면 뱉는지 적는다', () => {
      const r = rule('laughing', 'feast');
      const b = stage({ heroes: ['mage'], mobs: ['laughing', ...escortOf('laughing')], boss: 'laughing' });
      const [f, u] = [foe(b), hero(b, 'mage')];
      for (const x of foes(b)) Object.assign(x, { stance: 'normal', plan: { kind: 'attack' }, tell: null });
      expect(advice(b, u, false)).toContain('그때가 빈틈이다');
      will(f, r.eat);
      f.mem.struck = 100;
      expect(advice(b, u, false)).toBe(`빈틈투성이로 먹으러 간다. 이번 턴에 모두 ${Math.ceil(f.maxHp * r.spits - 100)}만큼 때리면 도로 뱉는다`);
      f.mem.struck = f.maxHp * r.spits;
      expect(advice(b, u, false)).toContain('이만하면 도로 뱉는다');
      will(f, r.call);
      expect(advice(b, u, false)).toContain('움직이기 전에 마비를 걸면 막는다');
      u.slots = ['fire'];
      expect(advice(b, u, false)).toBe(`${r.calling}. 앞으로 ${r.calls}번 더 할 수 있다`);
    });

    it('배가 터지기까지 얼마나 남았는지, 언제 게워 내는지 말한다', () => {
      const { b, f, u } = four('beamtoad');
      const r = rule('beamtoad', 'hoard');
      Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null });
      f.mem.struck = 40_000;
      const left = Math.ceil(f.maxHp * r.holds - 40_000);
      expect(advice(b, u, false)).toBe(`배에 담은 것을 ${r.every - 1}턴 뒤 게워 낸다. ${left}만큼 더 때려 터뜨리거나, 손을 멈추고 고친다`);
      will(f, r.belch);
      expect(advice(b, u, false)).toContain(`먼저 ${left}만큼 더 때리면 배가 터진다`);
    });

    it('두 사람이 묶이기 전과 묶인 뒤에, 실을 끊는 길을 말한다', () => {
      const { b, f, u } = four('silklady');
      const r = rule('silklady', 'tie');
      Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null });
      expect(advice(b, u, false)).toContain(`${r.every}턴마다 두 사람을 한 실로 묶는다`);
      will(f, r.knot);
      expect(advice(b, u, false)).toContain('묶인 둘이 한 턴에 함께 왕을 때리면');
      Object.assign(f, { plan: { kind: 'attack' } });
      const [w, t] = [hero(b, 'warrior'), hero(b, 'taoist')];
      for (const x of [w, t]) x.status.tied = 3;
      expect(advice(b, u, false)).toBe(`${w.name}과 ${t.name}이 한 실에 묶여 함께 다치고 함께 낫는다. 둘이 같이 왕을 때려야 끊긴다`);
      expect(advice(b, w, false)).toBe(`${t.name}과 한 실에 묶였다. 둘이 한 턴에 함께 왕을 때리면 실이 끊겨 왕이 엉킨다`);
      b.landed = [{ by: t.uid, to: f.uid, bonus: false }];
      expect(advice(b, w, false)).toContain('나까지 왕을 때리면 실이 끊겨 왕이 엉킨다');
    });

    it('어느 줄의 편인지, 내 공격이 얼마나 듣는지 말한다', () => {
      const { b, f, u } = four('batlord');
      const r = rule('batlord', 'turncoat');
      const w = hero(b, 'warrior');
      Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null });
      expect(advice(b, u, false)).toContain('더 아프게 때린 줄의 편이 된다');
      Object.assign(f.mem, { friend: 0, gauge: 1 });
      expect([w, u].map((x) => advice(b, x, false))).toEqual([
        `앞줄 편이라 내 공격은 50%만 듣는다. 뒷줄이 더 때려 ${r.flips - 1}번 더 갈아타게 하면 고꾸라진다`,
        `앞줄 편이라 그 줄의 공격은 50%만 듣는다. 뒷줄이 더 때려 ${r.flips - 1}번 더 갈아타게 하면 고꾸라진다`,
      ]);
    });

    it('줄의 끝에 선 사람이 누구인지, 앞사람들이 정한 자세에 맞춰 말한다', () => {
      const { b, f, u } = four('haetae');
      const r = rule('haetae', 'queue');
      will(f, r.charge);
      const line = (stance: StanceId): void => void (b.line = lineOf(b, { warrior: does({ kind: 'rest' }, stance) }));
      line('first');
      expect(advice(b, u, false)).toContain(`맨 앞에 선 사람을 받는다. 지금대로면 ${hero(b, 'warrior').name}이다`);
      line('guard');
      f.mem.back = 1;
      expect(advice(b, u, false)).toContain(`맨 뒤에 선 사람을 받는다. 지금대로면 ${hero(b, 'warrior').name}이다`);
    });

    it('저주를 나눠 지게 하고, 두 겹을 진 사람은 쉬게 한다', () => {
      const { b, f, u } = four('cursetiger');
      const { sane } = rule('cursetiger', 'hex');
      Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null });
      expect(advice(b, u, false)).toContain('겹이면 홀리니 나눠 진다');
      u.status.hexed = 9;
      u.mem.hexed = 2;
      expect(advice(b, u, false)).toBe('저주를 2겹 졌다. 한 겹 더 지면 홀린다. 쉬면 털어 내고, 그만큼 왕이 다친다');
      // 마지막 한 겹은 두 겹을 진 사람이 덜어도 홀리지 않는다
      f.mem.gauge = 1;
      expect(advice(b, u, false)).toBe(`저주가 한 겹 남았다. 한 번 더 때리면 제정신이 들어 ${sane}턴 동안 주저앉는다`);
    });
  });

  describe('달 없는 절 둘레의 몹', () => {
    const quiet = (mobs: DenMob[], heroes: ClassId[] = ['warrior', 'mage']): Battle => {
      const b = stage({ heroes, mobs });
      for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null });
      hero(b, 'mage').slots = ['fire'];
      return b;
    };
    const said = (b: Battle): string | null => advice(b, hero(b, 'mage'), false);

    it('불을 쓰면 몸을 던질 불나방과 다칠 만큼을 알리되, 무적이면 다치지 않는다고 한다', () => {
      const b = quiet(['firemoth', 'dustbug', 'firemoth']);
      const [m, w, moth] = [hero(b, 'mage'), hero(b, 'warrior'), foe(b)];
      const told = (x: Battle, id: SkillId = 'fire'): string | null => lures(x, hero(x, 'mage'), id, { stance: 'normal', target: foe(x).uid });
      expect([told(quiet(['dustbug'])), told(b, 'frost')]).toEqual([null, null]);
      expect(told(b)).toMatch(new RegExp(`^${moth.name} 2마리가 나에게 온몸을 던지고 진다. 약 [1-9]`));
      // 그 불에 먼저 쓰러질 것은 달려들지 못한다. 나중에 떨어지는 별은 그 전에 달려든다
      moth.hp = 1;
      expect([told(b), told(b, 'meteor')].map((x) => x?.match(/\d+마리/)?.[0])).toEqual(['1마리', '2마리']);
      moth.hp = moth.maxHp;
      m.status.vajra = 2;
      expect(told(b)).toBe(`${moth.name} 2마리가 나에게 온몸을 던지고 진다. 무적이라 다치지 않는다`);
      // 호령한 사람이 있으면 그쪽으로 쏠린다
      w.status.taunt = 2;
      expect(told(b)).toContain(`${w.name}에게 온몸을 던지고 진다. 약`);
    });

    it('뭉치기 전에 하나를 먼저 잡으라고 한다', () => {
      const b = quiet(['dustbug', 'dustbug']);
      expect(said(b)).toContain('하나로 뭉쳐 커진다');
      foe(b).form = 1;
      expect(said(b)).toBeNull();
    });

    it('부고의 날이 다가오면 잡거나 씻으라고 한다', () => {
      const b = quiet(['jackdaw', 'dustbug'], ['warrior', 'mage', 'taoist']);
      const w = hero(b, 'warrior');
      w.status.doomed = 3;
      expect(said(b)).toBeNull();
      w.status.doomed = 2;
      expect(said(b)).toContain(`${w.name}의 부고가 다음 턴에 온다`);
      w.status.doomed = 1;
      expect(said(b)).toContain(`${w.name}의 부고가 이번 턴에 온다`);
    });

    it('종을 치려는 턴과 울리는 턴에 할 일을 말한다', () => {
      const b = quiet(['bellrat', 'dustbug']);
      Object.assign(foe(b), { plan: { kind: 'charge', skill: 'tollbell' } });
      expect(said(b)).toContain('다음 턴에 적이 모두 한 번 더 때린다');
      Object.assign(foe(b), { plan: { kind: 'skill', skill: 'tollbell' } });
      expect(said(b)).toContain('종이 울리면 적이 모두 한 번 더 때린다');
    });

    it('먹거나 일으키거나 따라 하거나 부고를 돌리려는 것을 미리 알린다', () => {
      for (const [mob, skill, text] of [['vulture', 'gobbleup', '쓰러진 것을 먹으러 간다'], ['burier', 'bierbell', '쓰러진 것을 일으키려 한다'], ['pupa', 'metoo', '따라 하려 한다'], ['jackdaw', 'earlynotice', '부고를 돌리려 한다']] as const) {
        const b = quiet([mob, 'bedbug']);
        Object.assign(foe(b), { plan: { kind: 'skill', skill, target: 'warrior' }, tell: { text: '', tone: 'warn', target: 'warrior' } });
        expect(said(b), mob).toContain(text);
      }
    });

    it('이마에 부적이 붙은 사람에게는 떼는 길을 알린다', () => {
      const b = quiet(['talismoth', 'bedbug']);
      hero(b, 'mage').status.sealed = 2;
      expect(said(b)).toBe(SEALED);
    });

    it('겨눈 적의 지금 모습에 맞는 말을 한다', () => {
      const b = quiet(['gecko', 'lotuslamp', 'stoneturtle', 'moneybug']);
      const [up, lamp, turtle, bug] = foes(b) as [Unit, Unit, Unit, Unit];
      expect(readNature(b, bug)).toContain(`${lamp.name}부터 잡거나 얼린다`);
      expect(readNature(b, lamp)).not.toContain('체력 1로 버틴다');
      lamp.hp = 0;
      expect(readNature(b, up)).not.toContain('지금은 바닥에 있어');
      up.form = 1;
      expect(readNature(b, up)).toContain('지금은 바닥에 있어 가까이서도 닿는다');
      b.line = ['mage', 'warrior'];
      expect(readNature(b, turtle)).toContain(`맨 앞에 선 사람만 문다. 지금대로면 ${hero(b, 'mage').name}다`);
      hero(b, 'mage').status.hide = 3;
      expect(readNature(b, turtle)).toContain(`맨 앞에 선 ${hero(b, 'mage').name}가 숨어 있어 다른 사람을 문다`);
      Object.assign(bug.mem, { wrap: 1, shell: 1 });
      expect(readNature(b, bug)).toContain('실에 감싸여 다음 한 대를 막는다');
    });
  });

  it('날쌘 적은 지금 피하는지까지, 꽃봉오리는 피면 무슨 일이 있는지까지 말한다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['roe', 'goldbud'] });
    expect(readNature(b, foe(b))).toMatch(/^날쌤. 가벼운 공격을 먼저 보낸다/);
    foe(b).mem.slipped = b.round;
    expect(readNature(b, foe(b))).toBe('날쌤. 지금은 피하지 못한다');
    expect(readNature(b, foe(b, 1))).toMatch(/^꽃봉오리. 피면 .+\. 무엇부터/);
  });

  it('꽃봉오리를 겨누면 그 봉오리가 할 일을, 아니면 정보에서 보라고 한다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['goldbud', 'redbud', 'deer'] });
    const [gold, red, deer] = foes(b) as [Unit, Unit, Unit];
    const said = [gold, red].map((f) => choosing(b, f));
    expect(said).toEqual([readNature(b, gold), readNature(b, red)]);
    expect(said[0]).not.toBe(said[1]);
    for (const other of [deer, null]) expect(choosing(b, other)).toMatch(/정보에서 보고/);
    for (const f of [gold, red]) f.hp = 0;
    expect(choosing(b, deer)).toBeNull();
  });

  it('지난 턴에 맞은 것을 흉내 내려는 적과, 곧 달아날 적을 알린다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['jay'] });
    const u = hero(b, 'warrior');
    expect(advice(b, u, false)).toBeNull();
    foe(b).mem.mimic = 200;
    expect(advice(b, u, false)).toMatch(/흉내 내 크게 때린다/);
    const c = stage({ heroes: ['warrior'], mobs: ['rootling'] });
    expect(advice(c, hero(c, 'warrior'), false)).toBeNull();
    foe(c).mem.left = 0;
    expect(advice(c, hero(c, 'warrior'), false)).toMatch(/곧 달아난다. 그 전에 잡으면 .*줄 때가 있다/);
  });

  it('거꾸로 움직이는 적은 보이는 자세에 속지 말라고 한다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['treefrog', 'frog'] });
    const [f, u] = [foes(b).find((x) => MOBS[x.mob!].trait?.id === 'bluff')!, hero(b, 'warrior')];
    f.stance = 'guard';
    expect(posture(f)).toBe('assault');
    expect(readStance(b, u, f)).toMatch(/^맹공처럼 보이지만 수비다. /);
  });

  it('곧 깨어나거나 달아나는 적을 알린다', () => {
    const egg = stage({ heroes: ['warrior'], mobs: ['antegg'] });
    const u = hero(egg, 'warrior');
    foe(egg).mem.hatch = 2;
    expect(advice(egg, u, false)).toBeNull();
    foe(egg).mem.hatch = 1;
    expect(advice(egg, u, false)).toMatch(/곧 .* 된다/);
    const thief = stage({ heroes: ['warrior'], mobs: ['magpie'] });
    foe(thief).mem.loot = 10;
    expect(advice(thief, hero(thief, 'warrior'), false)).toMatch(/달아난다.*2배/);
  });

  it('닿지 않는 적을 잡으라고 하지 않고, 걸어서 멎게 할 기술이 있으면 알린다', () => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['bee', 'grub'] });
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    foes(b).find((x) => x.mob === 'grub')!.mem.hatch = 1;
    w.slots = [];
    expect(advice(b, w, false) ?? '').not.toContain('된다');
    m.slots = ['fire'];
    expect(advice(b, m, false)).toMatch(/곧 .* 된다. 그 전에 쓰러뜨린다$/);
    m.slots = ['fire', 'shock'];
    expect(advice(b, m, false)).toMatch(/걸어도 멎는다/);
  });

  it('갈라진 반쪽은 다시 갈라진다고 하지 않는다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['worm'] });
    expect(readNature(b, foe(b))).toContain('갈라');
    foe(b).mem.half = 1;
    expect(readNature(b, foe(b))).toBeNull();
  });

  /** 갈무리11로 적었을 때의 도트 수. 여기 없는 글자는 열두 도트다 */
  const DOTS: Record<string, number> = { ' ': 5, '.': 4, ',': 4, '!': 4, '?': 6, '%': 10, '(': 4, ')': 4, '/': 6, ...Object.fromEntries([...'0123456789'].map((n) => [n, n === '1' ? 6 : 8])) };
  const wide = (s: string): number => [...s].reduce((n, c) => n + (DOTS[c] ?? 12), 0);
  /** 낱말마다 줄을 바꾸는 칸에서 몇 줄이 되는지. 눕힌 휴대폰에서 가장 좁은 설명 칸이 283도트다 */
  const linesOf = (text: string): number => {
    let [n, x] = [1, 0];
    for (const w of text.split(' ').map(wide)) {
      if (x > 0 && x + DOTS[' ']! + w > 283) [n, x] = [n + 1, w];
      else x += (x > 0 ? DOTS[' ']! : 0) + w;
    }
    return n;
  };

  /** 글이 온전하고, 넘쳐서 명령판을 높이지 않는지. 명령판이 높아지면 싸움터가 통째로 들썩인다 */
  const fits = (said: Set<string>): void => {
    for (const text of said) {
      expect(text).not.toMatch(/undefined|null|NaN|\.\.|\s{2}|^\s|\s$|\[object/);
      expect(linesOf(text), text).toBeLessThan(3);
      // 받침이 없거나 ㄹ이면 '로'다
      for (const [, last] of text.matchAll(/([가-힣])으로/g)) expect([0, 8], text).not.toContain((last!.charCodeAt(0) - 0xac00) % 28);
    }
  };
  const packsOf = (ids: DenId[]): MobId[][] => ids.flatMap((id) => [...denOf(id).floor.groups, [denOf(id).king, ...escortOf(denOf(id).king)]]);
  // 사냥터가 늘수록 길어지므로 땅마다 나눈다
  const LANDS: [string, number, MobId[][]][] = [
    ['이야기의 주인', 9, BOSS_IDS.map((id) => [id])],
    ...[...new Set(DEN_IDS.map((id) => denOf(id).land))].map((land): [string, number, MobId[][]] => [`${REGIONS[land].name} 둘레`, 9, packsOf(DEN_IDS.filter((id) => denOf(id).land === land))]),
    ['호랑이굴에만 있는 곳', 50, packsOf(DEEP_DENS)],
  ];

  it.each(LANDS)('어느 싸움에서든 글이 온전하고, 설명 칸의 두 줄에 담긴다. %s', (_, level, groups) => {
    const said = new Set<string>();
    const logs = new Set<string>();
    for (const [seed, mobs] of groups.entries()) {
      const king = [...BOSS_IDS, ...KING_IDS].find((k) => k === mobs[0]);
      const b = stage({ heroes: ['warrior', 'rogue', 'mage', 'taoist'], mobs, boss: king, level, seed: seed + 1 });
      for (let i = 0; i < 14 && !b.over; i++) {
        // 둔갑하는 왕은 모습마다 글이 다르다. 두 턴에 한 번씩 다음 모습으로 넘기고, 우리는 끝까지 버티게 한다
        if (king === 'sangun') {
          for (const u of living(b, 'ally')) u.hp = u.maxHp;
          for (const f of living(b, 'enemy')) if (f.mem.brink && i % 2 === 1) f.hp = Math.min(f.hp, f.mem.brink + 1);
        }
        for (const u of living(b, 'ally')) {
          for (const text of [advice(b, u, true), ...living(b, 'enemy').flatMap((f) => [readStance(b, u, f), readNature(b, f)])]) if (text) said.add(text);
        }
        // 한 번 끊겨 이를 악문 적은 드물게 나온다
        const gritty = structuredClone(b);
        for (const f of living(gritty, 'enemy')) f.status.grit = 2;
        for (const u of living(gritty, 'ally')) said.add(advice(gritty, u, false) ?? '.');
        for (const e of resolveRound(b, chooseOrders(b, living(b, 'ally')))) if (e.t === 'log') logs.add(e.text);
      }
    }
    expect(said.size).toBeGreaterThan(20);
    // 기록도 두 문장부터는 문장 부호로 맺는다
    expect([...logs].filter((x) => /undefined|null|NaN|\[object/.test(x) || (x.includes('. ') && !/[.!]$/.test(x)))).toEqual([]);
    fits(said);
  });

  it('자세를 고를 때는 왕의 규칙과 자세의 설명을 이어도 두 줄에 담긴다', () => {
    const said = new Set<string>();
    const mob = (Object.keys(MOBS) as MobId[]).find((x) => followable(x) && helpsOf(x).some((k) => MOB_SKILLS[k].gives?.status === 'stun'))!;
    for (const [seed, king] of KING_IDS.entries()) {
      const b = stage({ heroes: ['warrior', 'rogue', 'mage', 'taoist'], mobs: [king], boss: king, level: 9, seed: seed + 1, more: { buddy: { mob, stage: 1 } } });
      for (let i = 0; i < 14 && !b.over; i++) {
        for (const u of living(b, 'ally')) for (const id of STANCE_IDS) {
          const f = living(b, 'enemy')[0]!;
          const does: Order['cmd'][] = [{ kind: 'attack', target: f.uid }, { kind: 'rest' }, ...u.slots.map((skill): Order['cmd'] => ({ kind: 'skill', skill, target: f.uid }))];
          for (const gauge of MOBS[king].rule?.kind === 'tilt' ? [-5, -4, 0, 4, 5] : [f.mem.gauge]) {
            const k = structuredClone(b);
            const boss = living(k, 'enemy')[0]!;
            if (gauge !== undefined) boss.mem.gauge = gauge;
            for (const cmd of does) said.add(poseSays(b, id, u, outcome(k, unitOf(k, u.uid), {}, { stance: id, cmd })));
          }
        }
        resolveRound(b, chooseOrders(b, living(b, 'ally')));
      }
    }
    expect([...said].some((x) => x.includes('길동무가 굳히면 앞줄이 깔린다'))).toBe(true);
    fits(said);
  });

  it('기술과 물건의 설명, 거꾸로 움직이는 적의 글도 두 줄에 담긴다', () => {
    const said = new Set<string>([
      ...Object.values(SKILLS).flatMap((s) => [1, 2, 3, 4].map((lv) => s.tell(lv))), ...Object.values(COMBOS).map((c) => c.desc), ...Object.values(ITEMS).map((x) => x.desc), ...Object.values(LINKS).map((l) => `${l.name}! ${l.then}`),
    ]);
    // 거꾸로 움직이는 적의 글은 자세마다, 가진 기술마다 길이가 다르다
    const bluff = stage({ heroes: ['warrior'], mobs: ['treefrog', 'frog'] });
    const [frog, w] = [foes(bluff).find((x) => MOBS[x.mob!].trait?.id === 'bluff')!, hero(bluff, 'warrior')];
    for (const stance of STANCE_IDS) {
      for (const slots of [['double'], ['quake'], ['roar']] as const) {
        Object.assign(frog, { stance });
        w.slots = [...slots];
        said.add(readStance(bluff, w, frog) ?? '.');
      }
    }
    expect(said.size).toBeGreaterThan(50);
    fits(said);
  });
});
