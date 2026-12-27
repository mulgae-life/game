import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { claim, clearRun, hasShelved, isRun, loadRun, loadRuns, markRecent, saveRun, slotToResume, taken } from '../src/app/storage';
import { enter, goTown, newRun, nextLoop, openChest, pickNote, replyNote, stackCairn, type Run } from '../src/core/run';
import { accept } from '../src/core/deeds';
import { ALL_FLOORS, FLOORS } from '../src/data/floors';
import { loadSettings, saveSettings } from '../src/settings';
import { copy, fight, place, squad, win } from './play';
import geared from './saves/2026-12-25-gear.json';

const last = FLOORS.length - 1;
const KEY = 'last-night:slot:0';

/** 브라우저 저장소 흉내 */
let shelf: Map<string, string>;
beforeEach(() => {
  shelf = new Map();
  vi.stubGlobal('window', {
    localStorage: { getItem: (k: string) => shelf.get(k) ?? null, setItem: (k: string, v: string) => void shelf.set(k, v), removeItem: (k: string) => void shelf.delete(k) },
    matchMedia: () => ({ matches: false }),
  });
  vi.spyOn(console, 'warn').mockImplementation(() => undefined);
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const beatLast = (): Run => {
  const run = enter(squad('mage', 25), last);
  win(run, run.field.groups.find((g) => g.boss)!);
  return run;
};

const MOMENTS: Record<string, () => Run> = {
  '막 시작한 마을': () => newRun('mage', 11),
  '아무것도 하지 않은 사냥터': () => enter(newRun('rogue', 11), 0),
  '상자를 열고 전리품을 고르는 중': () => {
    const run = enter(squad('warrior', 9), 1);
    openChest(run, 0);
    return run;
  },
  '소원을 빌고 쪽지를 주운 뒤': () => {
    const run = squad('taoist', 9);
    while (!enter(run, 1).field.spots.some((s) => s.kind === 'cairn'));
    run.field.spots.forEach((s, i) => (s.kind === 'cairn' ? stackCairn(run, i, 'def') : replyNote(run, pickNote(run, i) ?? run.notes[0] ?? 'm1')));
    return run;
  },
  '이긴 직후': () => {
    const run = enter(squad('warrior', 12), 1);
    fight(run, place(run, ['hopper', 'pheasant']));
    return run;
  },
  '진 직후': () => {
    const run = enter(newRun('mage', 11), 0);
    fight(run, place(run, ['tusk']));
    return run;
  },
  '의뢰를 맡은 마을': () => {
    const run = goTown(squad('rogue', 12));
    accept(run, 'bat');
    return run;
  },
  '결말 직후': beatLast,
  '결말 뒤의 마을': () => goTown(beatLast()),
  '두 바퀴째 마을': () => {
    const run = beatLast();
    nextLoop(run);
    return run;
  },
  '두 바퀴째 사냥터': () => {
    const run = beatLast();
    nextLoop(run);
    return enter(run, 3);
  },
};

describe('저장과 이어하기', () => {
  it.each(Object.keys(MOMENTS))('%s의 판을 저장했다가 그대로 읽는다', (name) => {
    const run = MOMENTS[name]!();
    expect(saveRun(0, run)).toBe(true);
    expect(loadRun(0)).toEqual(run);
  });

  it('이어서 해도 저장하지 않았을 때와 똑같이 흘러간다', () => {
    const run = enter(squad('warrior', 9), 1);
    saveRun(0, run);
    const back = loadRun(0)!;
    for (const r of [run, back]) {
      fight(r, r.field.groups[1]!);
      enter(r, 2);
    }
    expect(back).toEqual(run);
  });

  it('세 칸을 따로 쓰고 하나만 지울 수 있다', () => {
    saveRun(0, newRun('mage', 1));
    saveRun(2, newRun('rogue', 2));
    expect(loadRuns().map((r) => r?.party[0]!.cls ?? null)).toEqual(['mage', null, 'rogue']);
    clearRun(0);
    expect(loadRuns().map((r) => r?.party[0]!.cls ?? null)).toEqual([null, null, 'rogue']);
  });

  it('이어서 할 칸은 마지막으로 하던 칸이고, 그것을 지웠으면 남은 것 가운데 앞의 것이다', () => {
    expect(slotToResume(loadRuns())).toBeNull();
    for (const slot of [1, 2]) saveRun(slot, newRun('mage', slot));
    markRecent(2);
    expect(slotToResume(loadRuns())).toBe(2);
    clearRun(2);
    expect(slotToResume(loadRuns())).toBe(1);
  });

  it('글자가 깨진 저장본은 빈 칸으로 친다', () => {
    shelf.set(KEY, '{"version":2,"rng"');
    expect(loadRun(0)).toBeNull();
  });

  it('지난 판의 저장본은 읽지 않되, 새 캐릭터가 덮어쓰지 않게 치워 둔다', () => {
    const old = JSON.stringify({ ...newRun('mage', 1), version: 1 });
    shelf.set(KEY, old);
    expect(loadRun(0)).toBeNull();
    expect(saveRun(0, newRun('rogue', 1))).toBe(true);
    expect(shelf.get('last-night:old:0')).toBe(old);
    expect(hasShelved()).toBe(true);
  });

  it('이름을 새로 지은 장비는 지금 이름으로 바꿔 읽는다', () => {
    shelf.set(KEY, JSON.stringify(geared['전리품을 고르던 둘째 바퀴']));
    const run = loadRun(0)!;
    expect(run.party.map((h) => h.weapon!.name)).toEqual(['번뜩이는 백골 지팡이', '핏빛 사인검', '영험한 귀면비수', '보리수 불진']);
    expect(run.loot.map((g) => g.name)).toEqual(['이튿날의 영험한 사인검', '이튿날의 산호 지팡이']);
  });

  it('다른 창이 같은 칸을 이어서 하면 알아챈다', () => {
    expect(taken(0, 'a')).toBe(false);
    claim(0, 'a');
    expect(taken(0, 'a')).toBe(false);
    claim(0, 'b');
    expect([taken(0, 'a'), taken(0, 'b'), taken(1, 'a')]).toEqual([true, false, false]);
  });

  it.each([
    ['꺼져 있으면', null],
    ['막혀 있으면', { getItem: () => { throw new DOMException('막힘', 'SecurityError'); }, setItem: () => { throw new DOMException('막힘', 'SecurityError'); } }],
  ])('저장소가 %s 저장하지 못했다고 알리고 멈추지 않는다', (_, localStorage) => {
    vi.stubGlobal('window', { localStorage });
    expect(saveRun(0, newRun('mage', 1))).toBe(false);
    expect(loadRun(0)).toBeNull();
  });
});

type Loose = Record<string, any>;
const BROKEN: Record<string, (r: Loose) => void> = {
  '다른 판의 형식': (r) => (r.version = 99),
  '없는 층': (r) => (r.depth = ALL_FLOORS.length),
  '이야기에 없는 층에 닿음': (r) => (r.reached = FLOORS.length),
  '닿은 층이 없음': (r) => (r.reached = null),
  '모르는 곳': (r) => (r.place = 'sea'),
  '모르는 난이도': (r) => (r.difficulty = 'easy'),
  '빈 일행': (r) => (r.party = []),
  '모르는 직업': (r) => (r.party[0].cls = 'archer'),
  '같은 직업이 둘': (r) => r.party.push(r.party[0]),
  '숫자가 아닌 체력': (r) => (r.party[0].hp = null),
  '남의 기술': (r) => (r.party[0].slots = ['taegeuk']),
  '다섯 기술': (r) => (r.party[0].slots = ['fire', 'shock', 'mana', 'hell', 'thunder']),
  '없는 노리개': (r) => (r.party[0].charm = 'crown'),
  '없는 승급': (r) => (r.party[0].rank = 3),
  '벼린 단계가 없음': (r) => delete r.party[0].forge,
  '숫자가 아닌 돈': (r) => (r.coins = 'many'),
  '가방이 없음': (r) => delete r.bag,
  '가방에 부적 칸이 없음': (r) => delete r.bag.talisman,
  '전리품이 없음': (r) => delete r.loot,
  '쓸 사람이 없는 전리품': (r) => (r.loot = [{ cls: 'warrior', slot: 'weapon', price: 3, atk: 1, name: '목검' }]),
  '난수가 없음': (r) => (r.rng = {}),
  '모르는 주인': (r) => (r.beaten = ['orb']),
  '모르는 쪽지': (r) => (r.notes = ['z9']),
  '깨진 소원': (r) => (r.wish = { kind: 'gold', left: 2 }),
  '깨진 셈': (r) => (r.tally = { win: 'one' }),
  '의뢰가 없음': (r) => delete r.quests,
  '지도 밖(왼쪽)': (r) => (r.pos = { x: -1, y: 3 }),
  '지도 밖(오른쪽)': (r) => (r.pos = { x: 999, y: 3 }),
  '벽이 모자란 지도': (r) => (r.field.wall = [1, 0]),
  '물을 적지 않은 옛 지도': (r) => delete r.field.water,
  '무리가 없는 지도': (r) => delete r.field.groups,
  '빈 무리': (r) => (r.field.groups = [null]),
  '모르는 몹': (r) => (r.field.groups = [{ x: 1, y: 1, mobs: ['ghost9'], boss: false }]),
  '모르는 들를 곳': (r) => (r.field.spots = [{ x: 1, y: 1, kind: 'tavern', used: false }]),
  '번호가 없는 쪽지': (r) => (r.field.spots = [{ x: 1, y: 1, kind: 'note', used: false }]),
  '지도 밖의 상자': (r) => (r.field.chests = [{ x: 999, y: 1, open: false, mimic: false }]),
  '자리가 없는 소품': (r) => (r.field.props = [{ kind: 'tree0' }]),
};

describe('저장본 검사', () => {
  it.each(Object.keys(BROKEN))('%s: 거른다', (name) => {
    const r = copy(newRun('mage', 11)) as Loose;
    BROKEN[name]!(r);
    expect(isRun(r)).toBe(false);
  });

  it('판이 아닌 것은 거른다', () => {
    for (const x of [null, 3, 'run', [], {}]) expect(isRun(x)).toBe(false);
  });
});

describe('설정', () => {
  it('저장한 설정을 그대로 읽는다', () => {
    const s = { ...loadSettings(), music: 0.2, mute: true, fast: true };
    saveSettings(s);
    expect(loadSettings()).toEqual(s);
  });

  it('이상한 항목만 처음 값으로 돌린다', () => {
    const base = loadSettings();
    shelf.set('last-night:settings', JSON.stringify({ music: 9, sfx: 0.1, mute: 'yes', fast: true }));
    expect(loadSettings()).toEqual({ ...base, sfx: 0.1, fast: true });
  });
});
