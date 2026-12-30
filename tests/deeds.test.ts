import { describe, expect, it } from 'vitest';
import { blockedBy, called, feedable, FULL, has, LEANS, living, ready, readyLinks, skillTargets, ratio } from '../src/core/battle';
import { enterCave } from '../src/core/cave';
import { accept, carve, finish, finished, fulfilled, posted, progress, underway } from '../src/core/deeds';
import type { Spot } from '../src/core/field';
import { forge } from '../src/core/market';
import { slotSkill } from '../src/core/party';
import { befriending, buddiesOf, count, drinkSpring, enter, healAll, leader, nextLoop, pickNote, raiseFlag, replyNote, stackCairn, tally, type Run } from '../src/core/run';
import { markSeen, sceneFor } from '../src/core/story';
import type { Difficulty, MobId, RegionId } from '../src/core/types';
import { BESTIARY_IDS } from '../src/data/bestiary';
import { followable } from '../src/data/buddies';
import { caveLevel } from '../src/data/cave';
import { DEN_IDS, denOf } from '../src/data/dens';
import { FEATS, type FeatId } from '../src/data/feats';
import { LINKS, LINK_IDS } from '../src/data/links';
import { ALL_FLOORS, densIn, firstFloor, FLOORS, REGIONS, REGION_IDS } from '../src/data/floors';
import { QUEST_LIMIT, QUESTS, questOf, type QuestId } from '../src/data/quests';
import { comboOf } from '../src/data/skills';
import { chooseOrder } from './kit';
import { auto, fight, outfit, place, squad, type Choose } from './play';

// ───────── 실제로 하는 일 ─────────

/** 기운을 채워 가며 될 때까지 되풀이한다 */
function until(run: Run, done: () => boolean, act: () => void, most = 80): void {
  for (let i = 0; i < most && !done(); i++) {
    healAll(run);
    act();
  }
}

/** 그 차례에 갈 곳. 이야기의 땅을 다 지난 다음은 이튿날 생긴 사냥터다 */
const home = (tier: number): RegionId => REGION_IDS[tier] ?? densIn('void').at(-1)!;
/** 그 사냥터의 주인과 겨룰 만한 일행 */
const party = (tier: number, difficulty?: Difficulty): Run => outfit(squad('warrior', REGIONS[home(tier)].advise + 3, 7, difficulty), Math.min(tier, REGION_IDS.length - 1));

const hunt = (run: Run, mobs: MobId[], choose?: Choose): void => void fight(run, place(run, mobs), choose);

/** 들를 곳을 찾아 층에 다시 들어간다 */
function visit(run: Run, kind: Spot['kind'], use: (i: number) => void): void {
  enter(run, run.reached);
  run.field.spots.forEach((s, i) => s.kind === kind && use(i));
}

/** 굴의 그 층만큼 자란 일행으로 호랑이와 붙는다 */
function delve(run: Run, floor: number): void {
  for (const h of run.party) h.level = Math.max(h.level, caveLevel(floor));
  healAll(run);
  enterCave(run, floor);
  fight(run, run.field.groups[0]!);
}

/** 수비가 아니라 반격으로 버틴다 */
const parry: Choose = (b, u) => (u.cls === 'taoist' ? auto(b, u) : { stance: 'counter', cmd: { kind: 'attack', target: living(b, 'enemy')[0]!.uid } });

/** 얼굴을 훔칠 틈을 주고, 얼굴을 뺏긴 사람만 가짜를 때린다 */
const mirror: Choose = (b, u) => {
  const lord = living(b, 'enemy').find((x) => x.mob === 'ratlord');
  if (!lord || lord.form === 1 || (lord.mem.faced ?? 0) >= 3 || ratio(lord) > 0.85) return auto(b, u);
  const mine = lord.look ? u.cls === lord.look : u.uid === 'me';
  return mine ? { stance: 'normal', cmd: { kind: 'attack', target: lord.uid } } : { stance: 'guard', cmd: { kind: 'rest' } };
};

/** 기세가 차는 대로 아직 펼치지 않은 합격기를 쓴다 */
const pairUp = (run: Run): Choose => (b, u) => {
  if (u.uid !== 'me' || b.momentum < FULL) return auto(b, u);
  const mates = living(b, 'ally').filter((m) => m.uid !== u.uid && ready(b, u, m));
  const mate = mates.find((m) => !count(run, `combo:${comboOf(u.cls!, m.cls!).id}`)) ?? mates[0];
  return mate ? { stance: 'normal', cmd: { kind: 'combo', combo: comboOf(u.cls!, mate.cls!).id, mate: mate.uid, target: living(b, 'enemy').find((f) => !has(f, 'under'))?.uid } } : auto(b, u);
};

/** 쏠린 쪽을 보고 이기는 자세를 고른다 */
const wrestler: Choose = (b, u) => {
  const boss = living(b, 'enemy').find((f) => f.mob === 'dokkaebi');
  const caught = boss?.plan?.kind === 'skill' && boss.plan.skill === 'wrestle' && boss.plan.target === u.uid;
  return caught ? { ...auto(b, u), stance: LEANS[boss.mem.lean!]!.beat } : auto(b, u);
};

/** 이름이 불리면 대답하지 않는다 */
const hush: Choose = (b, u) => (called(b, u) ? { stance: 'guard', cmd: { kind: 'rest' } } : chooseOrder(b, u));

/** 모두 웅크린 채 때린다 */
const brace: Choose = (b) => ({ stance: 'guard', cmd: { kind: 'attack', target: living(b, 'enemy')[0]!.uid } });

/** 의뢰마다 게임 안에서 하는 일. 잡아 오라는 부탁은 그 몹과 싸운다 */
function labor(run: Run, id: QuestId): void {
  const { key } = questOf(id).need;
  if (key.startsWith('kill:')) return hunt(run, [key.slice(5) as MobId, key.slice(5) as MobId]);
  switch (id) {
    case 'acorn': return hunt(run, ['squirrel', 'squirrel']);
    case 'spring': return visit(run, 'spring', (i) => drinkSpring(run, i));
    case 'cairn': return visit(run, 'cairn', (i) => stackCairn(run, i, 'exp'));
    case 'counter': return hunt(run, ['fox', 'fox'], parry);
    case 'combo': return hunt(run, ['onefoot', 'broom'], pairUp(run));
    case 'mastery': return hunt(run, ['fox', 'firefox']);
    default: throw new Error(`하는 방법을 적지 않은 의뢰입니다: ${id}`);
  }
}

// ───────── 의뢰 ─────────

describe('의뢰', () => {
  it('한꺼번에 맡을 수 있는 수까지만 맡는다', () => {
    const run = squad('warrior', 9);
    const got = QUESTS.map((q) => accept(run, q.id));
    expect(got.filter(Boolean)).toHaveLength(QUEST_LIMIT);
    expect(underway(run)).toHaveLength(QUEST_LIMIT);
  });

  it('부탁은 그것을 할 수 있는 땅에 붙고, 곁 사냥터의 부탁은 그곳이 딸린 땅이나 묶음에 붙는다', () => {
    for (const { id, land, tier } of QUESTS) {
      const den = DEN_IDS.find((d) => d === id);
      if (den) expect([land, tier], id).toEqual([denOf(den).ring ?? denOf(den).land, REGION_IDS.indexOf(denOf(den).land) + 1]);
      else expect((REGION_IDS as string[]).indexOf(land), id).toBe(tier);
    }
  });

  it('같은 부탁을 두 번 맡지 않는다', () => {
    const run = squad('warrior', 9);
    accept(run, 'bat');
    expect(accept(run, 'bat')).toBe(false);
  });

  it('맡기 전에 한 일도 쳐준다', () => {
    const run = squad('warrior', 9);
    tally(run, 'kill:bat', 2);
    expect(progress(run, 'bat')).toBe(2);
    accept(run, 'bat');
    expect(progress(run, 'bat')).toBe(2);
    tally(run, 'kill:bat', 30);
    expect(progress(run, 'bat')).toBe(questOf('bat').need.n);
  });

  it('도토리는 이미 가진 것도 쳐주고, 끝내면 건네준다', () => {
    const run = squad('warrior', 9);
    run.bag.acorn = questOf('acorn').need.n + 3;
    accept(run, 'acorn');
    expect(fulfilled(run, 'acorn')).toBe(true);
    finish(run, 'acorn');
    expect(run.bag.acorn).toBe(3);
  });

  it('도토리 부탁은 맡기 전에도 가진 개수를 보여 준다', () => {
    const run = squad('warrior', 5);
    run.bag.acorn = 5;
    expect(progress(run, 'acorn')).toBe(5);
    expect(fulfilled(run, 'acorn')).toBe(false);
    run.bag.acorn = questOf('acorn').need.n;
    // 맡지 않은 부탁은 다 모았어도 끝낼 수 없다
    expect(fulfilled(run, 'acorn')).toBe(false);
    expect(() => finish(run, 'acorn')).toThrow();
  });

  it('다 하지 않았거나 이미 끝낸 부탁은 끝낼 수 없다', () => {
    const run = squad('warrior', 9);
    accept(run, 'bat');
    expect(() => finish(run, 'bat')).toThrow();
    tally(run, 'kill:bat', 8);
    finish(run, 'bat');
    expect(() => finish(run, 'bat')).toThrow();
  });

  it('끝내면 적힌 보상을 받고 게시판에서 내려간다', () => {
    const run = squad('warrior', 9);
    accept(run, 'pheasant');
    tally(run, 'kill:pheasant', 5);
    finish(run, 'pheasant');
    expect([run.coins, run.bag.meat]).toEqual([90, 6]);
    expect(posted(run, 6).some((q) => q.id === 'pheasant')).toBe(false);
    expect([underway(run), finished(run).map((q) => q.id)]).toEqual([[], ['pheasant']]);
  });

  it('사냥터가 열리는 만큼 부탁이 붙고 마지막에는 모두 붙는다', () => {
    const run = squad('warrior', 9);
    // 맨 뒤는 이튿날이다
    const seen = [...REGION_IDS, 'void'].map((_, tier) => posted(run, tier).length);
    expect(seen).toEqual([...seen].sort((a, b) => a - b));
    expect(seen[0]).toBeGreaterThan(0);
    // 앞의 왕을 이겨야 열리는 사냥터의 부탁은 그때 붙는다
    expect(seen.at(-1)).toBe(QUESTS.filter((q) => !DEN_IDS.some((d) => d === q.id && denOf(d).after)).length);
  });

  it('잡아 달라는 몹은 부탁이 붙을 때 이미 갈 수 있는 사냥터에 산다', () => {
    for (const q of QUESTS.filter((x) => x.need.key.startsWith('kill:'))) {
      const homes = ALL_FLOORS.filter((d) => d.groups.flat().includes(q.need.key.slice(5) as MobId)).map((d) => REGIONS[d.region].tier);
      expect(Math.min(...homes), q.title).toBeLessThanOrEqual(q.tier);
    }
  });

  it.each(QUESTS)('$title: 실제로 해서 끝낼 수 있다', ({ id, tier }) => {
    const run = party(tier);
    enter(run, firstFloor(home(tier)));
    accept(run, id);
    until(run, () => fulfilled(run, id), () => labor(run, id));
    finish(run, id);
    expect(run.quests[id]!.done).toBe(true);
  });
});

// ───────── 기록 ─────────

/** 기록마다 게임 안에서 이루는 방법 */
const HOW: Record<FeatId, { tier: number; spicy?: boolean; act: (run: Run) => void }> = {
  first: { tier: 0, act: (r) => hunt(r, ['squirrel']) },
  stuck: { tier: 0, act: (r) => hunt(r, ['tusk'], brace) },
  face: { tier: 1, act: (r) => hunt(r, ['ratlord'], mirror) },
  foxform: { tier: 2, act: (r) => hunt(r, ['gumiho']) },
  wrestle: { tier: 3, act: (r) => hunt(r, ['dokkaebi'], wrestler) },
  silent: { tier: 4, act: (r) => hunt(r, ['reaper'], hush) },
  orb: { tier: 5, act: (r) => hunt(r, ['imugi', 'orb']) },
  dragon: {
    tier: 5,
    act: (r) => {
      r.beaten.push('imugi');
      const asks = sceneFor(r, { at: 'after', boss: 'imugi' })!.steps.flatMap((s) => (s.t === 'ask' ? s.options : []));
      raiseFlag(r, asks.find((o) => o.text.includes('용이다'))!.flag!);
    },
  },
  zero: { tier: 6, act: (r) => hunt(r, ['bulgasari']) },
  reply10: { tier: 0, act: (r) => letters(r, 10) },
  reply21: { tier: 0, act: (r) => letters(r, 21) },
  combo6: { tier: 3, act: (r) => hunt(r, ['onefoot', 'broom'], pairUp(r)) },
  mastery: { tier: 2, act: (r) => hunt(r, ['fox', 'firefox']) },
  counter: { tier: 2, act: (r) => hunt(r, ['fox', 'fox'], parry) },
  forge: {
    tier: 6,
    act: (r) => {
      enter(r, FLOORS.length - 1);
      r.coins = 5000;
      while (forge(r, leader(r), 'weapon'));
    },
  },
  quests: {
    tier: 6,
    act: (r) => {
      for (const q of QUESTS) {
        accept(r, q.id);
        if (q.need.key === 'acorn') r.bag.acorn += q.need.n;
        else tally(r, q.need.key, q.need.n);
        finish(r, q.id);
      }
    },
  },
  link6: { tier: 6, act: weave },
  level: { tier: 5, act: (r) => hunt(r, ['drowned', 'drowned']) },
  spicy: { tier: 6, spicy: true, act: (r) => hunt(r, ['bulgasari']) },
  meadowkings: { tier: 2, act: (r) => densIn('meadow').forEach((id) => hunt(r, [denOf(id).king])) },
  barnkings: { tier: 3, act: (r) => densIn('ratden').forEach((id) => hunt(r, [denOf(id).king])) },
  foxkings: { tier: 4, act: (r) => densIn('foxden').forEach((id) => hunt(r, [denOf(id).king])) },
  passkings: { tier: 5, act: (r) => densIn('goblin').forEach((id) => hunt(r, [denOf(id).king])) },
  hauntkings: { tier: 6, act: (r) => densIn('haunt').forEach((id) => hunt(r, [denOf(id).king])) },
  swampkings: { tier: 6, act: (r) => densIn('lake').forEach((id) => hunt(r, [denOf(id).king])) },
  updatekings: { tier: 7, act: (r) => densIn('void').forEach((id) => hunt(r, [denOf(id).king])) },
  stamps4: { tier: 7, act: (r) => (['kitehill', 'longporch', 'yutfield', 'yarnyard'] as const).forEach((id) => hunt(r, [denOf(id).king])) },
  stamps8: { tier: 7, act: (r) => (['trickfair', 'roostyard', 'ballalley', 'fortuneyard'] as const).forEach((id) => hunt(r, [denOf(id).king])) },
  stamps12: { tier: 7, act: (r) => (['dashlane', 'bellhill', 'ricepass', 'moonmill'] as const).forEach((id) => hunt(r, [denOf(id).king])) },
  cave10: { tier: 7, act: (r) => delve(r, 10) },
  cave30: { tier: 7, act: (r) => [10, 20, 30].forEach((floor) => delve(r, floor)) },
  cave40: { tier: 7, act: (r) => [10, 20, 30, 40].forEach((floor) => delve(r, floor)) },
  cave50: { tier: 7, act: (r) => [10, 20, 30, 40, 50].forEach((floor) => delve(r, floor)) },
  buddy: { tier: 0, act: (r) => court(r, 1) },
  buddy30: { tier: 7, act: (r) => court(r, 1) },
  buddy100: { tier: 7, act: (r) => court(r, 3) },
  bond: { tier: 7, act: (r) => (befriending(r) ? hunt(r, ['squirrel']) : learn(r)) },
};

/** 떡을 나눠 먹는 장면을 본다 */
function learn(run: Run): void {
  run.loop = 1;
  raiseFlag(run, 'scene:update');
  markSeen(run, sceneFor(run, { at: 'won' })!);
}

/** 모두가 떡을 건넨다. 더 건넬 것이 없으면 기다린다 */
const treat: Choose = (b) => {
  const to = feedable(b)[0];
  return { stance: 'normal', cmd: to ? { kind: 'feed', target: to.uid } : { kind: 'rest' } };
};

/** 아직 사귀지 않은 것을 n마리 찾아가 떡으로 꾄다 */
function court(run: Run, n: number): void {
  if (!befriending(run)) learn(run);
  for (const mob of BESTIARY_IDS.filter((id) => followable(id) && !buddiesOf(run).includes(id)).slice(0, n)) {
    healAll(run);
    run.bag.meat = 40;
    hunt(run, [mob], treat);
  }
}

/** 아직 터뜨리지 않은 연계를 하나 골라, 거는 기술과 터뜨리는 기술을 끼우고 이어 쓴다 */
function weave(run: Run): void {
  const l = Object.values(LINKS).find((x) => !count(run, `link:${x.id}`))!;
  const [set, burst] = [l.from[0]!, l.by[0]!];
  for (const [cls, id] of [[l.pair[0], set], [l.pair[1], burst]] as const) slotSkill(run.party.find((h) => h.cls === cls)!, 0, id);
  hunt(run, ['lostwarrior', 'lostwarrior'], (b, u) => {
    const ready = readyLinks(b, u).find((x) => x.link.id === l.id);
    if (ready) return { stance: 'normal', cmd: { kind: 'skill', skill: ready.skill, target: ready.to.uid } };
    if (u.cls !== l.pair[0] || blockedBy(b, u, set) !== null) return { stance: 'guard', cmd: { kind: 'rest' } };
    const taker = living(b, 'ally').find((x) => x.cls === l.pair[1]);
    const to = l.on === 'taker' ? taker : skillTargets(b, u, set)[0];
    return { stance: 'normal', cmd: { kind: 'skill', skill: set, target: to?.uid } };
  });
}

function letters(run: Run, n: number): void {
  for (let round = 0; run.replied.length < n; round++) {
    enter(run, firstFloor(REGION_IDS[round % REGION_IDS.length]!));
    run.field.spots.forEach((_, i) => {
      const id = pickNote(run, i);
      if (id && run.replied.length < n) replyNote(run, id);
    });
  }
}

describe('기록', () => {
  it('연계의 기록은 여섯 가지를 모두 터뜨려야 새긴다', () => {
    const run = squad('warrior', 9);
    for (const id of LINK_IDS) {
      expect(carve(run), id).not.toContain('link6');
      tally(run, `link:${id}`);
    }
    expect(carve(run)).toContain('link6');
  });

  it('둘레의 사냥터가 딸린 땅마다, 그 왕을 모두 이긴 기록이 하나씩 있다', () => {
    for (const land of new Set(DEN_IDS.map((id) => denOf(id).land))) {
      const run = squad('warrior', 9);
      for (const id of densIn(land)) {
        expect(carve(run), id).toEqual([]);
        tally(run, `kill:${denOf(id).king}`);
      }
      expect(carve(run).length, land).toBe(1);
    }
  });

  it('부탁을 모두 들어준 기록은 그 바퀴까지 나온 것만 센다. 이튿날 나온 부탁은 이튿날부터 센다', () => {
    const run = squad('warrior', 25);
    const [first, ...rest] = QUESTS.filter((q) => q.tier < REGION_IDS.length);
    const fresh = QUESTS.filter((q) => q.tier >= REGION_IDS.length);
    const help = (r: Run, list: readonly { id: QuestId }[]): void => list.forEach(({ id }) => (r.quests[id] = { done: true }));
    help(run, rest);
    expect(carve(run)).not.toContain('quests');
    help(run, [first!]);
    const next = structuredClone(run);
    expect(carve(run)).toContain('quests');
    nextLoop(next);
    help(next, fresh.slice(1));
    expect(carve(next)).not.toContain('quests');
    help(next, fresh);
    expect(carve(next)).toContain('quests');
  });

  it('산삼 잎은 쓰러지지 않고 지지만, 산삼을 이기면 도감에 물리친 것으로 적힌다', () => {
    const run = party(4);
    until(run, () => count(run, 'kill:oldginseng') > 0, () => hunt(run, ['oldginseng']));
    expect(count(run, 'kill:sprout')).toBeGreaterThan(0);
  });

  it('아무것도 하지 않았으면 새기지 않는다', () => {
    expect(carve(squad('warrior', 9))).toEqual([]);
  });

  it.each(FEATS)('$name: $desc', ({ id }) => {
    const run = party(HOW[id].tier, HOW[id].spicy ? 'spicy' : 'normal');
    until(run, () => carve(run).includes(id), () => HOW[id].act(run));
    expect(run.feats).toContain(id);
  });

  it('이미 새긴 기록은 다시 새기지 않는다', () => {
    const run = squad('warrior', 9);
    hunt(run, ['squirrel']);
    expect(carve(run)).toEqual(['first']);
    expect(carve(run)).toEqual([]);
  });

  it('보통 난이도로 불가살이를 잡으면 매운맛은 새기지 않는다', () => {
    const run = party(6);
    until(run, () => count(run, 'kill:bulgasari') > 0, () => hunt(run, ['bulgasari']));
    expect(carve(run)).not.toContain('spicy');
  });

  it('내가 대답하지 않았으면 동료가 적혔어도 부재중을 새긴다', () => {
    const run = party(4);
    let written = 0;
    /** 주인공은 입을 다물고, 동료는 저마다 한 번씩 대답한다. 부를 때마다 대답하면 모두 끌려가 이길 수 없다 */
    const loud: Choose = (b, u) => {
      if (u.uid === 'me' || !called(b, u) || u.mem.named) return hush(b, u);
      written += 1;
      return brace(b, u);
    };
    until(run, () => count(run, 'kill:reaper') > 0, () => hunt(run, ['reaper'], loud));
    expect(written).toBeGreaterThan(0);
    expect(carve(run)).toContain('silent');
  });

  it('한 번이라도 대답하고 저승 까마귀를 이기면 부재중은 새기지 않는다', () => {
    const run = party(4);
    until(run, () => count(run, 'kill:reaper') > 0, () => hunt(run, ['reaper']));
    expect(count(run, 'kill:reaper')).toBe(1);
    expect(carve(run)).not.toContain('silent');
  });
});
