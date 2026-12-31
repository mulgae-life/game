import { describe, expect, it } from 'vitest';
import { ATLAS } from '../src/assets';
import { isRun, revive } from '../src/app/storage';
import { packRun, unpackRun } from '../src/app/transfer';
import { look } from '../src/core/ai/view';
import { braceOf, living, resolveRound, stockOf } from '../src/core/battle';
import { at, covered, dist, flood, roomFor, walkable, type Field } from '../src/core/field';
import { heirloom, isHeirloom } from '../src/core/loot';
import { FORGE_COST, forge, forgeLimit, forgePrice, forgeTop } from '../src/core/market';
import { bondOf, caveOf, donned, enter, flagged, folkOf, fondOf, goTown, joinMate, newRun, nextLoop, pickLoot, raiseFlag, resettle, takeAlong, type Run } from '../src/core/run';
import { markSeen, sceneFor, type Scene } from '../src/core/story';
import { finished, giftOf, leadsOf, passed, settleTales, taleBy, taleWith, talesAt, type Lead } from '../src/core/tales';
import type { Battle, CharmId, ClassId, FloorId, Pt } from '../src/core/types';
import { FIRST } from '../src/data/buddies';
import { CLASS_IDS, CLASSES } from '../src/data/classes';
import { ALL_FLOORS, REGIONS, REGION_IDS } from '../src/data/floors';
import { CHARMS, FORGE_MAX, charmOf } from '../src/data/gear';
import { BOSS_IDS, KING_IDS, MOBS } from '../src/data/mobs';
import { nickProblem } from '../src/data/nicks';
import { NOTES, noteOf } from '../src/data/story/notes';
import type { Step } from '../src/data/story/step';
import { STANCE_IDS } from '../src/data/skills';
import { SETTLERS, TALES, TALE_CHARM_IDS, stageKey, type Stage, type Tale } from '../src/data/tales';
import { HEIRLOOMS } from '../src/data/tales/goods';
import { poseSays } from '../src/ui/advice';
import { REST, calm, does, hero, stage, still } from './kit';
import { copy, win } from './play';
import { flat, isUser, wordsOf } from './playthrough';

// 곁 이야기는 본 장면과 고른 답의 깃발만으로 어디까지 했는지 안다

const DEPTH = (id: FloorId): number => ALL_FLOORS.findIndex((f) => f.id === id);
const saveSafe = (run: Run): boolean => isRun(copy(run));

/** 네 사람이 새해를 맞아, 주인과 왕을 한 번씩 다 이겨 본 판 */
function late(cls: ClassId, seed = 7): Run {
  const run = newRun(cls, seed);
  for (let d = 0; run.party.length < CLASS_IDS.length; d++) {
    enter(run, d);
    joinMate(run);
  }
  nextLoop(run);
  raiseFlag(run, 'scene:update');
  for (const id of [...BOSS_IDS, ...KING_IDS]) {
    run.beaten.push(id);
    run.tally[`kill:${id}`] = 1;
  }
  run.reached = DEPTH('void1');
  run.tally['buddy:rat'] = 1;
  return goTown(run);
}
/** 이 단계의 자리로 간다 */
function go(run: Run, { at: spot }: Stage): void {
  if ('floor' in spot) enter(run, DEPTH(spot.floor));
  else goTown(run);
}
/** 화면이 하는 것처럼, 고른 답을 장면이 끝난 뒤에 적고 본 것으로 친다 */
function hear(run: Run, { tale, stage }: Lead, pick: (options: number) => number): Scene {
  const scene = sceneFor(run, { at: 'tale', tale, stage })!;
  const flags = scene.steps.flatMap((s) => (s.t === 'ask' ? [s.options[pick(s.options.length)]!.flag].filter((f) => f !== undefined) : []));
  for (const f of flags) raiseFlag(run, f);
  markSeen(run, scene);
  return scene;
}
const leadOf = (run: Run, t: Tale): Lead | undefined => leadsOf(run).find((l) => l.tale === t);
/** 한 편을 끝까지 듣고 본 장면을 돌려준다 */
function tell(run: Run, t: Tale, pick: (options: number) => number = () => 0): Scene[] {
  return t.stages.map((s) => {
    go(run, s);
    settleTales(run);
    const lead = leadOf(run, t);
    expect(lead?.stage.id, `${t.id} ${s.id}`).toBe(s.id);
    expect(lead!.first, `${t.id} ${s.id}`).toBeNull();
    return hear(run, lead!, pick);
  });
}
const marks = (run: Run): string[] => run.field.spots.flatMap((s) => (s.kind === 'tale' ? [s.tale!] : []));
const near = (reach: number[], f: Field, p: Pt): boolean => [[0, 1], [0, -1], [1, 0], [-1, 0]].some(([x, y]) => (reach[at(f, p.x + x!, p.y + y!)] ?? -1) >= 0);

describe('열두 편을 네 직업으로 끝까지', () => {
  const PICKS: [string, (n: number) => number][] = [['첫 답', () => 0], ['둘째 답', (n) => n - 1]];
  const plays = CLASS_IDS.flatMap((cls) => PICKS.map(([name, pick]) => {
    const run = late(cls);
    return { label: `${cls} ${name}`, cls, run, scenes: TALES.map((t) => ({ t, seen: tell(run, t, pick) })) };
  }));

  it.each(plays)('$label: 모두 끝나고 저장본이 성하다', ({ run }) => {
    expect(TALES.filter((t) => !finished(run, t))).toEqual([]);
    expect(leadsOf(run)).toEqual([]);
    expect(saveSafe(run)).toBe(true);
    expect(JSON.stringify(copy(run))).not.toContain('null,null,null');
  });

  it.each(plays)('$label: 답마다 적힌 것을 꼭 하나씩 받는다', ({ run }) => {
    const gifts = TALES.map((t) => giftOf(run, t)!);
    const charms = gifts.flatMap((g) => ('charm' in g ? [g.charm] : []));
    expect(run.charms.filter((c) => (TALE_CHARM_IDS as string[]).includes(c)).sort()).toEqual([...charms].sort());
    for (const c of charms) expect(flagged(run, `owe:${c}`), c).toBe(true);
    expect(run.loot.map((g) => g.id).sort()).toEqual(gifts.flatMap((g) => ('gear' in g ? [HEIRLOOMS[g.gear].no] : [])).sort());
    expect(run.flags.filter((f) => f.startsWith('forge:'))).toHaveLength(1);
  });

  it.each(plays)('$label: 장면이 비지 않고, 같은 직업의 이웃을 따로 부르지 않는다', ({ cls, scenes }) => {
    const { nick } = CLASSES[cls];
    for (const { t, seen } of scenes) for (const [i, s] of seen.entries()) {
      const where = `${t.id} ${t.stages[i]!.id}`;
      const words = flat(s.steps).flatMap(wordsOf);
      expect(words.length, where).toBeGreaterThan(3);
      expect(words.filter((w) => w.includes(nick) || /[{}]|undefined/.test(w)), where).toEqual([]);
      expect(flat(s.steps).filter((x) => x.t === 'either' || (x.t === 'say' && x.who === cls)), where).toEqual([]);
    }
  });

  it('답을 묻는 편은 두 답이 서로 다른 것을 주고, 모든 보상이 한 번은 나온다', () => {
    const got = new Set(plays.flatMap(({ run }) => [...run.charms, ...run.loot.map((g) => g.name), ...run.flags.filter((f) => f.startsWith('forge:'))]));
    for (const id of TALE_CHARM_IDS) expect(got, id).toContain(id);
    for (const h of Object.values(HEIRLOOMS)) expect(got, h.name).toContain(h.name);
    expect([...got].filter((x) => x.startsWith('forge:')).sort()).toEqual(['forge:armor', 'forge:weapon']);
  });
});

describe('대본', () => {
  const script = (s: Stage): Step[] => flat(s.steps).flatMap((x): Step[] => (x.t === 'either' ? [x, ...x.lines] : [x]));

  it('보상을 가르는 깃발은 그 편의 장면에서 고르는 답이다', () => {
    for (const t of TALES) {
      const asked = t.stages.flatMap(script).flatMap((s) => (s.t === 'ask' ? s.options.flatMap((o) => o.flag ?? []) : []));
      expect(new Set(asked).size, t.id).toBe(new Set([...asked]).size);
      for (const g of t.gifts) if (g.on) expect(asked, t.id).toContain(g.on);
      for (const s of t.stages.flatMap(script)) if (s.when?.flag?.startsWith('tale:')) expect(asked, t.id).toContain(s.when.flag);
      for (const f of asked) expect(f.startsWith(`tale:${t.id}:`), f).toBe(true);
    }
  });

  it('고른 답에 따라 나오는 줄은 그 답을 고른 다음 장면에만 있다', () => {
    // 장면은 시작할 때 한 번에 추리므로, 방금 고른 답으로는 가를 수 없다
    for (const t of TALES) {
      const asked = new Set<string>();
      for (const s of t.stages) {
        for (const x of script(s)) if (x.when?.flag?.startsWith('tale:')) expect(asked, `${t.id} ${s.id}: ${wordsOf(x)}`).toContain(x.when.flag);
        for (const x of script(s)) if (x.t === 'ask') for (const o of x.options) if (o.flag) asked.add(o.flag);
      }
    }
  });

  it('보상을 가르는 물음은 모든 직업에게 꼭 한 번 나온다', () => {
    for (const cls of CLASS_IDS) for (const t of TALES) {
      const run = late(cls);
      const asks = t.stages.flatMap((stage) => sceneFor(run, { at: 'tale', tale: t, stage })!.steps).filter((s) => s.t === 'ask' && s.options.some((o) => t.gifts.some((g) => g.on && g.on === o.flag)));
      expect(asks.length, `${cls} ${t.id}`).toBe(t.gifts.some((g) => g.on) ? 1 : 0);
      for (const s of asks) if (s.t === 'ask') expect(s.options.map((o) => o.flag).sort(), t.id).toEqual(t.gifts.map((g) => g.on).sort());
    }
  });

  it('그 자리에 없는 사람은 말하지 않는다', () => {
    /** 마을에서는 주인들과 엔피시, 서기가 모두 와 있다 */
    const town = ['jumo', 'smith', 'teacher', 'guard', 'gm', 'bulgasari'];
    for (const t of TALES) for (const s of t.stages) {
      const stand = 'floor' in s.at ? s.at.stand : null;
      const lord = stand && 'lord' in stand ? [stand.lord] : [];
      // 콩이와 심판은 이야기가 데려온 이다
      const may = [...(stand ? lord : [...town, 'dokkaebi']), 'me', 'bulgasari', 'dokkaebi'];
      const odd = script(s).filter((x) => x.t === 'say' && !isUser(x.who) && !may.includes(x.who));
      expect(odd.map((x) => wordsOf(x)), `${t.id} ${s.id}`).toEqual([]);
    }
  });

  it('할 일은 마침표로 끝나는 한두 문장이고, 이름과 열쇠가 겹치지 않는다', () => {
    const keys = TALES.flatMap((t) => t.stages.map((s) => stageKey(t, s)));
    expect(new Set(keys).size).toBe(keys.length);
    expect(new Set(TALES.map((t) => t.name)).size).toBe(TALES.length);
    for (const t of TALES) for (const s of t.stages) expect(s.todo, `${t.id} ${s.id}`).toMatch(/^.{8,44}\.$/);
  });

  it('세우는 그림과 부르는 이름이 모두 있다', () => {
    for (const t of TALES) for (const { at: spot } of t.stages) {
      if (!('stand' in spot) || !spot.stand) continue;
      if ('floor' in spot) expect(DEPTH(spot.floor), spot.floor).toBeGreaterThanOrEqual(0);
      const { stand } = spot;
      if ('look' in stand) expect(ATLAS.users, stand.name).toHaveProperty(stand.look);
      if ('props' in stand) for (const p of stand.props) expect(ATLAS.props, p).toHaveProperty(p);
      if ('user' in stand) expect(noteOf(stand.user)).toBeDefined();
      if ('mob' in stand) expect(MOBS).toHaveProperty(stand.mob);
    }
    for (const id of TALE_CHARM_IDS) expect(ATLAS.icons, id).toHaveProperty(CHARMS[id].icon);
    for (const s of SETTLERS) for (const a of s.as) {
      expect(ATLAS.props, a.name).toHaveProperty(a.look);
      expect(nickProblem(a.name), a.name).not.toBeNull();
    }
  });
});

describe('여는 때', () => {
  const ids = (run: Run): string[] => leadsOf(run).map((l) => l.tale.id).sort();

  it('첫 동료를 만나면 다람쥐 이야기가 열리고, 만난 그 층에 바로 선다', () => {
    const run = newRun('mage', 3);
    enter(run, 0);
    expect(ids(run)).toEqual([]);
    expect(settleTales(run)).toEqual([]);
    joinMate(run);
    expect(ids(run)).toEqual(['squirrel']);
    expect(settleTales(run).map((l) => l.stage.id)).toEqual(['count']);
    expect(marks(run)).toEqual(['squirrel-count']);
    // 다시 맞춰도 그대로다
    const before = copy(run);
    expect(settleTales(run)).toEqual([]);
    expect(copy(run)).toEqual(before);
  });

  it('주인을 이기고 마을의 장면을 본 뒤에 열린다. 받을 장비를 쓸 사람이 없으면 기다린다', () => {
    const run = late('warrior');
    Object.assign(run, { loop: 0, beaten: [], flags: [] });
    const opened = (n: number): string[] => {
      run.beaten = REGION_IDS.slice(0, n).map((r) => REGIONS[r].boss);
      return ids(run);
    };
    expect(opened(2)).not.toContain('eve');
    raiseFlag(run, 'scene:town2');
    expect(opened(2)).toEqual(['eve', 'hoe', 'squirrel']);
    raiseFlag(run, 'scene:town3');
    expect(opened(3)).toEqual(['debt', 'eve', 'hoe', 'shoes', 'squirrel']);
    // 아직 도적을 만나지 못한 판
    const rogue = run.party.find((h) => h.cls === 'rogue')!;
    run.party = run.party.filter((h) => h !== rogue);
    expect(opened(3)).not.toContain('debt');
    run.party.push(rogue);
    // 마을 장면의 이름이 바뀌기 전에 이미 더 나아간 판도 열린다
    run.flags = [];
    expect(opened(4)).toEqual(['debt', 'eve', 'hoe', 'shoes', 'squirrel']);
    expect(opened(6)).toEqual(TALES.filter((t) => !('newyear' in t.opens)).map((t) => t.id).sort());
  });

  it('새해의 세 편은 새해 소식을 들은 뒤에 열린다', () => {
    const run = late('rogue');
    const fresh = ['bow', 'match', 'names'];
    expect(ids(run)).toEqual(expect.arrayContaining(fresh));
    run.flags = run.flags.filter((f) => f !== 'scene:update');
    expect(ids(run).filter((id) => fresh.includes(id))).toEqual([]);
    raiseFlag(run, 'scene:update');
    run.loop = 0;
    expect(ids(run).filter((id) => fresh.includes(id))).toEqual([]);
  });

  it('하던 이야기는 여는 때가 지나가도 이어진다', () => {
    const run = late('mage');
    const bow = TALES.find((t) => t.id === 'bow')!;
    hear(run, leadOf(run, bow)!, () => 0);
    run.flags = run.flags.filter((f) => f !== 'scene:update');
    expect(leadOf(run, bow)?.stage.id).toBe('share');
  });
});

describe('이어 하는 판', () => {
  it.each(TALES.flatMap((t) => t.stages.flatMap((s) => ('town' in s.at ? [[stageKey(t, s), t, s, s.at.town] as const] : []))))('%s: 바로 그 칸에 서 있던 판은 비켜 서고, 표시와 겹치지 않는다', (key, t, s, cell) => {
    const run = late('warrior');
    for (const x of t.stages.slice(0, t.stages.indexOf(s))) raiseFlag(run, `scene:tale-${stageKey(t, x)}`);
    goTown(run);
    run.pos = { ...cell };
    resettle(run);
    settleTales(run);
    expect(run.field.spots.some((x) => x.tale === key)).toBe(true);
    expect(walkable(run.field, run.pos.x, run.pos.y)).toBe(true);
  });
});

describe('일지에 적히는 차례와 때에 맞는 줄', () => {
  it('하는 중인 것, 지금 갈 수 있는 것, 막힌 것의 차례로 적는다', () => {
    const run = late('mage');
    delete run.tally['kill:wellfrog'];
    const eve = TALES.find((t) => t.id === 'eve')!;
    // 우물 앞의 아이에게 듣기만 하고 우물의 왕은 이기지 않았다
    raiseFlag(run, `scene:tale-${stageKey(eve, eve.stages[0]!)}`);
    hear(run, taleWith(run, 'f1')!, () => 0);
    const order = leadsOf(run).map((l) => (l.begun ? 0 : 2) + (l.first ? 1 : 0));
    expect(order).toEqual([...order].sort((a, b) => a - b));
    expect(new Set(order).size).toBeGreaterThan(2);
  });

  it('새해가 오기 전과 온 뒤에 다른 말을 한다', () => {
    const eve = TALES.find((t) => t.id === 'eve')!;
    const words = (run: Run): string => flat(sceneFor(run, { at: 'tale', tale: eve, stage: eve.stages[0]! })!.steps).flatMap(wordsOf).join(' ');
    const run = late('warrior');
    expect(words(run)).toContain('이제 내일이 왔지만');
    expect(words(run)).not.toContain('백 일이 넘도록');
    const before = newRun('warrior', 7);
    expect(words(before)).toContain('백 일이 넘도록');
    expect(words(before)).not.toContain('이제 내일이 왔지만');
  });
});

describe('막힌 까닭', () => {
  const first = (run: Run, id: string, stage: string): string | null => {
    const tale = TALES.find((t) => t.id === id)!;
    for (const s of tale.stages.slice(0, tale.stages.findIndex((x) => x.id === stage))) raiseFlag(run, `scene:tale-${stageKey(tale, s)}`);
    return leadOf(run, tale)!.first;
  };

  it('왕을 이기지 않았으면 먼저 이기라고 하고, 표시를 세우지 않는다', () => {
    const run = late('warrior');
    delete run.tally['kill:wellfrog'];
    expect(first(run, 'eve', 'coins')).toMatch(/먼저 이긴다$/);
    enter(run, DEPTH('oldwell1'));
    settleTales(run);
    expect(marks(run)).not.toContain('eve-coins');
    run.tally['kill:wellfrog'] = 1;
    settleTales(run);
    expect(marks(run)).toContain('eve-coins');
  });

  it('주인이 이번 바퀴에 아직 버티고 있으면 먼저 겨룬다', () => {
    const run = late('mage');
    run.beaten = run.beaten.filter((b) => b !== 'gumiho');
    expect(first(run, 'shoes', 'fit')).toMatch(/먼저 한판 겨룬다$/);
  });

  it('길동무가 콩이뿐이면 떡으로 하나를 더 사귄다', () => {
    const run = late('mage');
    delete run.tally['buddy:rat'];
    expect(first(run, 'bow', 'share')).toContain('길동무');
    run.tally[`buddy:${FIRST.mob}`] = 1;
    expect(first(run, 'bow', 'share')).toContain('길동무');
  });

  it('길이 열리지 않은 사냥터는 무엇을 이기면 열리는지 적는다', () => {
    const run = late('taoist');
    Object.assign(run, { loop: 0, beaten: [], reached: DEPTH('meadow1') });
    expect(first(run, 'eve', 'coins')).toBe('쥐굴의 서생원을 이기면 길이 열린다');
    expect(first(run, 'squirrel', 'hoard')).toBe('앞의 층을 지나면 길이 열린다');
    // 다음 바퀴에는 길이 모두 열려 있어, 그 자리를 지키는 주인만 남는다
    run.loop = 1;
    for (const [id, stage] of [['eve', 'coins'], ['squirrel', 'hoard']] as const) expect(first(run, id, stage) ?? '', id).not.toContain('열린다');
  });
});

describe('지도에 서는 표시', () => {
  const FLOORS_USED = [...new Set(TALES.flatMap((t) => t.stages.flatMap((s) => ('floor' in s.at ? [s.at.floor] : []))))];
  /** 그 층에 서는 것을 한꺼번에 다 세운 판. 앞 단계는 모두 지나온 것으로 친다 */
  const crowded = (floor: FloorId, seed: number): Run => {
    const run = late('warrior', seed);
    for (const t of TALES) {
      const i = t.stages.findIndex((s) => 'floor' in s.at && s.at.floor === floor);
      for (const s of t.stages.slice(0, Math.max(0, i))) raiseFlag(run, `scene:tale-${stageKey(t, s)}`);
    }
    enter(run, DEPTH(floor));
    return run;
  };

  it.each(FLOORS_USED)('%s: 어떤 지도에서도 길을 막지 않고, 가까운 데에 서서 손이 닿는다', (floor) => {
    let stood = 0;
    let wanted = 0;
    for (let seed = 1; seed <= 40; seed++) {
      const run = crowded(floor, seed);
      const f = run.field;
      const before = flood(f, f.start);
      const open = before.map((n) => n >= 0);
      settleTales(run);
      const spots = f.spots.filter((s) => s.kind === 'tale');
      wanted += leadsOf(run).filter((l) => l.first === null && 'floor' in l.stage.at && l.stage.at.floor === floor).length;
      stood += spots.length;
      const reach = flood(f, run.pos);
      for (const s of spots) {
        expect(near(reach, f, s), `${floor} ${seed} ${s.tale}`).toBe(true);
        expect(open[at(f, s.x, s.y)], '걸을 수 있던 칸').toBe(true);
        expect(covered(f, s), `${floor} ${seed}: 나무나 집에 가린다`).toBe(false);
        for (const o of [...f.groups, ...f.chests, ...f.spots, ...f.props.filter((p) => p.kind === 'shrine0'), run.pos, ...(f.exit ? [f.exit] : [])]) if (o !== s) expect(dist(o, s), `${floor} ${seed}`).toBeGreaterThanOrEqual(2);
      }
      // 표시가 선 칸 말고는 갈 수 있던 곳에 모두 갈 수 있다
      const cut = open.flatMap((was, i) => (was && reach[i]! < 0 && !spots.some((s) => at(f, s.x, s.y) === i) ? [i] : []));
      expect(cut.length, `${floor} ${seed}: 끊긴 칸`).toBeLessThanOrEqual(spots.length);
      expect(saveSafe(run)).toBe(true);
    }
    expect(stood, floor).toBe(wanted);
  });

  it('지난 단계의 표시는 막던 칸까지 비운다', () => {
    const run = crowded('meadow1', 3);
    settleTales(run);
    const s = run.field.spots.find((x) => x.tale === 'squirrel-count')!;
    expect(walkable(run.field, s.x, s.y)).toBe(false);
    hear(run, taleBy(run, 'squirrel-count')!, () => 0);
    expect(walkable(run.field, s.x, s.y) || run.field.spots.some((x) => x.x === s.x && x.y === s.y)).toBe(true);
    expect(marks(run)).toContain('squirrel-tail');
    expect(marks(run)).not.toContain('squirrel-count');
  });

  it('싸운 뒤 어디에 서 있어도 다음 표시까지 걸어간다', () => {
    for (let seed = 1; seed <= 20; seed++) {
      const run = crowded('meadow1', seed);
      const { field: f } = run;
      const cells = Array.from({ length: f.w * f.h }, (_, i) => ({ x: i % f.w, y: Math.floor(i / f.w) })).filter((p) => flood(f, f.start)[at(f, p.x, p.y)]! > 0);
      run.pos = cells[(seed * 37) % cells.length]!;
      settleTales(run);
      const reach = flood(f, run.pos);
      for (const s of f.spots.filter((x) => x.kind === 'tale')) expect(near(reach, f, s), `${seed}`).toBe(true);
    }
  });

  it('막다른 길 끝에 서 있으면 그 길을 막지 않는다', () => {
    // 왼쪽의 방에서 오른쪽으로 한 칸 너비의 길이 뻗어 있다
    const map = ['##################', '#.....############', '#................#', '#.....############', '##################'];
    const [w, h] = [map[0]!.length, map.length];
    const none = new Array<number>(w * h).fill(0);
    const f: Field = {
      ...enter(late('warrior'), 0).field, w, h, wall: map.join('').split('').map((c) => (c === '#' ? 1 : 0)), block: none, water: none, start: { x: 1, y: 2 }, exit: { x: 1, y: 1 },
      props: [], chests: [], spots: [], groups: [], mate: null,
    };
    const p = roomFor(f, { x: 16, y: 2 })!;
    expect(p.x).toBeLessThanOrEqual(5);
    expect(roomFor({ ...f, exit: null }, { x: 16, y: 2 })).not.toBeNull();
  });

  it('호랑이굴이 빌려 쓴 땅에는 서지 않는다', () => {
    const run = crowded('meadow1', 3);
    run.tally.cave = 3;
    expect(caveOf(run)).toBeGreaterThan(0);
    settleTales(run);
    expect(marks(run)).toEqual([]);
  });

  it('모르는 이름의 표시가 든 저장본도 열리고, 표시만 치운다', () => {
    const run = crowded('meadow1', 3);
    settleTales(run);
    run.field.spots.find((s) => s.kind === 'tale')!.tale = 'gone-stage';
    expect(saveSafe(run)).toBe(true);
    settleTales(run);
    expect(marks(run)).not.toContain('gone-stage');
  });

  it('마을의 칸에 서는 표시는 누가 와 있어도 제자리에 서고, 아무의 길도 막지 않는다', () => {
    const cells = TALES.flatMap((t) => t.stages.flatMap((s, i) => ('town' in s.at ? [{ t, i, s, cell: s.at.town }] : [])));
    expect(cells.map(({ t, s }) => stageKey(t, s))).toEqual(['eve-wish', 'eve-undo', 'debt-door']);
    for (const { t, i, s, cell } of cells) for (let n = 0; n <= NOTES.length; n++) {
      const run = late('rogue');
      for (const p of t.stages.slice(0, i)) raiseFlag(run, `scene:tale-${stageKey(t, p)}`);
      run.replied = NOTES.slice(0, n).map((x) => x.id);
      for (const x of SETTLERS) raiseFlag(run, x.as[0]!.on);
      goTown(run);
      const before = flood(run.field, run.pos);
      settleTales(run);
      expect(run.field.spots.find((x) => x.tale === stageKey(t, s)), `${stageKey(t, s)} ${n}`).toMatchObject(cell);
      const reach = flood(run.field, run.pos);
      const lost = before.flatMap((was, k) => (was >= 0 && reach[k]! < 0 ? [k] : []));
      expect(lost).toEqual(run.field.spots.flatMap((x) => (x.kind === 'tale' ? [at(run.field, x.x, x.y)] : [])).sort((a, b) => a - b));
      for (const x of run.field.spots) expect(near(reach, run.field, x)).toBe(true);
    }
  });
});

describe('도중에 닫았을 때', () => {
  it('어느 단계에서 닫았다 열어도 같은 단계에서 이어지고, 보상은 한 번만 받는다', () => {
    for (const t of TALES) {
      let run = late('taoist');
      for (const s of t.stages) {
        go(run, s);
        settleTales(run);
        run = revive(copy(run))!;
        hear(run, leadOf(run, t)!, () => 0);
        run = revive(copy(run))!;
        expect(passed(run, t, s)).toBe(true);
      }
      const got = [run.charms.length, run.loot.length, run.flags.length];
      settleTales(run);
      expect(leadOf(run, t)).toBeUndefined();
      expect([run.charms.length, run.loot.length, run.flags.length], t.id).toEqual(got);
    }
  });

  it('하나뿐인 장비는 옮겨 적은 판에서도 그대로다', async () => {
    const run = late('mage');
    tell(run, TALES.find((t) => t.id === 'lamp')!);
    const [g] = run.loot;
    expect(isHeirloom(g!)).toBe(true);
    expect((await unpackRun(await packRun(run)))!.loot).toEqual([g]);
  });
});

describe('마을에 들를 곳과 새 이웃', () => {
  it('장소와 사람은 지금 단계에서만 이야기를 갖는다', () => {
    const run = late('mage');
    expect(talesAt(run, 'inn').map((l) => l.tale.id).sort()).toEqual(['bow', 'debt']);
    expect(taleWith(run, 'f1')?.tale.id).toBe('match');
    expect(taleWith(run, 'gm')?.tale.id).toBe('names');
    hear(run, taleWith(run, 'gm')!, () => 0);
    expect(taleWith(run, 'gm')).toBeUndefined();
  });

  it('이야기를 들려줄 사람은 새해의 마을에 늘 서 있다', () => {
    for (const cls of CLASS_IDS) {
      const here = folkOf(late(cls)).map((f) => f.id);
      for (const t of TALES) for (const { at: spot } of t.stages) if ('folk' in spot) expect(here, spot.folk).toContain(spot.folk);
    }
  });

  it('이야기가 끝나면 고른 이름으로 와서 살고, 서로 자리를 다투지 않는다', () => {
    for (const pick of [0, 1]) {
      const run = late('warrior');
      run.replied.push(...['m1', 'm2', 'm3', 'r1', 'r2', 'r3', 'f1', 'f2', 'f3', 'g1', 'g2', 'g3']);
      for (const s of SETTLERS) raiseFlag(run, s.as[pick]!.on);
      goTown(run);
      const folk = folkOf(run);
      expect(folk.filter((f) => f.kind === 'settler').map((f) => f.name)).toEqual(SETTLERS.map((s) => s.as[pick]!.name));
      const cells = folk.map((f) => at(run.field, f.x, f.y));
      expect(new Set(cells).size).toBe(cells.length);
      const reach = flood(run.field, run.pos);
      for (const f of folk) expect(near(reach, run.field, f), f.name).toBe(true);
    }
  });
});

describe('받는 것', () => {
  it('이름을 새긴 자리만 한 단 더 벼리고, 그 값도 적혀 있다', () => {
    const run = late('warrior');
    const [me] = run.party;
    run.coins = 1_000_000;
    expect(FORGE_COST).toHaveLength(FORGE_MAX + 1);
    raiseFlag(run, 'forge:weapon');
    expect([forgeTop(run, 'weapon'), forgeTop(run, 'armor')]).toEqual([FORGE_MAX + 1, FORGE_MAX]);
    expect([forgeLimit(run, 'weapon'), forgeLimit(run, 'armor')]).toEqual([FORGE_MAX + 1, FORGE_MAX]);
    while (forge(run, me!, 'weapon'));
    while (forge(run, me!, 'armor'));
    expect(me!.forge).toEqual({ weapon: FORGE_MAX + 1, armor: FORGE_MAX });
    expect([forgePrice(me!, 'weapon', forgeTop(run, 'weapon')), forgePrice(me!, 'armor')]).toEqual([null, null]);
  });

  it('하나뿐인 장비는 받는 때의 레벨을 따르고, 굴의 보물과 바꿀 때 묻지 않고 팔리지 않는다', () => {
    for (const h of Object.values(HEIRLOOMS)) {
      const [low, high] = [heirloom(h, 10), heirloom(h, 30)];
      expect(isHeirloom(low)).toBe(true);
      expect(high.price).toBeGreaterThan(low.price);
      expect(h.slot === 'weapon' ? high.atk > low.atk : high.def > low.def, h.name).toBe(true);
    }
    const run = late('mage');
    const mine = heirloom(HEIRLOOMS.lampstaff, 24);
    const me = run.party[0]!;
    me.weapon = mine;
    const other = heirloom(HEIRLOOMS.rainstaff, 30);
    run.loot = [other];
    raiseFlag(run, 'cave-pick');
    const coins = run.coins;
    // 창은 갈아입는다고 말하지 않고, 바꿀지는 전리품 창에서 따로 묻는다
    expect(donned(run, other)).toBe(false);
    expect(pickLoot(run, 0)).toBeNull();
    expect([me.weapon, run.loot, run.coins]).toEqual([mine, [other], coins]);
    me.weapon = { ...mine, id: 999 };
    expect(donned(run, other)).toBe(true);
    expect(pickLoot(run, 0)).toBe(other);
    expect(me.weapon).toBe(other);
  });

  it('세배 방울을 누가 달고 있으면 길동무의 정이 두 배로 들고, 창도 그만큼 남았다고 센다', () => {
    const grown = (charm: CharmId | null): [number, number] => {
      const run = late('warrior');
      for (const f of ['scene:update', 'scene:buddy']) raiseFlag(run, f);
      run.tally[`buddy:${FIRST.mob}`] = 1;
      takeAlong(run, FIRST.mob);
      run.party[2]!.charm = charm;
      enter(run, 0);
      const was = bondOf(run, FIRST.mob);
      win(run, run.field.groups[0]!);
      return [bondOf(run, FIRST.mob) - was, fondOf(run)];
    };
    expect(grown(null)).toEqual([1, 1]);
    expect(grown('bowbell')).toEqual([CHARMS.bowbell.fond, CHARMS.bowbell.fond]);
  });

  it('노리개를 다는 차례가 힘을 바꾸지 않는다', () => {
    /** 이름과 설명, 노리개마다 뜻이 다른 수는 합친 것에서 읽지 않는다 */
    const effects = (charm: CharmId, other: CharmId): object => {
      const { id: _, name: __, icon: ___, desc: ____, by: _____, turns: ______, ...rest } = charmOf({ charm, strung: [other] })! as unknown as Record<string, unknown>;
      return rest;
    };
    const all = Object.keys(CHARMS) as CharmId[];
    for (const a of all) for (const b of all) if (a < b) expect(effects(a, b), `${a} ${b}`).toEqual(effects(b, a));
  });
});

describe('새 노리개가 싸움에서 하는 일', () => {
  const wearing = (charm: CharmId | null, cls: ClassId = 'warrior'): Battle => stage({ heroes: [cls, cls === 'taoist' ? 'mage' : 'taoist'], mobs: ['rat'], ready: (h) => void (h.cls === cls && (h.charm = charm)) });
  const eat = (b: Battle, cls: ClassId): void => void still(b, { [cls]: does({ kind: 'item', item: 'meat', target: hero(b, cls).uid }) });

  it('겨울 곳간은 전투마다 떡 하나를 따로 지닌다. 다 먹으면 봇짐에서 꺼내고, 다른 사람은 늘 봇짐에서 꺼낸다', () => {
    const b = wearing('winterstash');
    calm(b);
    const n = b.bag.meat;
    eat(b, 'warrior');
    expect(b.bag.meat).toBe(n);
    eat(b, 'taoist');
    expect(b.bag.meat).toBe(n - 1);
    eat(b, 'warrior');
    expect(b.bag.meat).toBe(n - 2);
  });

  it('봇짐이 비어도 따로 지닌 떡은 먹는다. 두 번은 없고, 남에게 빌려주지 않는다', () => {
    const b = wearing('winterstash');
    calm(b);
    b.bag.meat = 0;
    const healed = (cls: ClassId): boolean => {
      const me = hero(b, cls);
      me.hp = 1;
      eat(b, cls);
      // 곳간을 단 사람이 쉬면 모두가 조금씩 낫는다. 떡은 그보다 훨씬 많이 채운다
      return me.hp > me.maxHp * 0.2;
    };
    expect([healed('taoist'), healed('warrior'), healed('warrior')]).toEqual([false, true, false]);
    expect(b.bag.meat).toBe(0);
  });

  it('누가 봇짐의 마지막 떡을 먼저 써도 따로 지닌 떡은 남는다', () => {
    const b = wearing('winterstash');
    calm(b);
    b.bag.meat = 1;
    const [me, other] = [hero(b, 'warrior'), hero(b, 'taoist')];
    me.hp = 1;
    const orders = { [me.uid]: does({ kind: 'item', item: 'meat', target: me.uid }), [other.uid]: { stance: 'first' as const, cmd: { kind: 'item' as const, item: 'meat' as const, target: other.uid } } };
    // 앞사람의 일을 미리 그려 보는 쪽도 같은 셈이다
    expect(stockOf(look(b, me, { [other.uid]: orders[other.uid]! }).b, me, 'meat')).toBe(1);
    resolveRound(b, { ...Object.fromEntries(living(b, 'ally').map((u) => [u.uid, REST])), ...orders });
    expect(me.hp).toBeGreaterThan(1);
    expect(b.bag.meat).toBe(0);
  });

  it('비단신을 신은 사람에게만 빈틈이 없다고 말한다', () => {
    const says = (charm: CharmId | null): string[] => {
      const b = wearing(charm);
      return STANCE_IDS.map((s) => poseSays(b, s, hero(b, 'warrior')));
    };
    const first = STANCE_IDS.indexOf('first');
    expect(says(null)[first]).toContain('빈틈을 보인다');
    expect(says('silkshoe')[first]).toContain('빈틈은 보이지 않는다');
    expect(says('silkshoe').filter((_, i) => i !== first)).toEqual(says(null).filter((_, i) => i !== first));
  });

  it('비단신은 선공 자세의 약점만 없앤다', () => {
    const takes = (charm: CharmId | null): number[] => STANCE_IDS.map((s) => braceOf(hero(wearing(charm), 'warrior'), s));
    const [bare, shod] = [takes(null), takes('silkshoe')];
    const first = STANCE_IDS.indexOf('first');
    expect(bare[first]).toBeGreaterThan(1);
    expect(shod).toEqual(bare.map((n, i) => (i === first ? 1 : n)));
  });
});
