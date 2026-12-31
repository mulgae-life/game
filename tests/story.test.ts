import { describe, expect, it } from 'vitest';
import music from '../public/assets/audio/music.json';
import sfx from '../public/assets/audio/sfx.json';
import atlas from '../src/atlas.json';
import { pathTo, type MobGroup } from '../src/core/field';
import { WALL, hunting, pin, pinned } from '../src/core/craft';
import { caveOpen, enterCave } from '../src/core/cave';
import { beaten, count, densAt, enter, folkOf, goTown, joinMate, leader, newRun, nextLoop, raiseFlag, returned, ringAt, type Run } from '../src/core/run';
import { josa } from '../src/core/korean';
import { bench as later, adviseOf, cheapestForge, forge, forgeLimit, lordAdvise, matchLevel, rankUp, rise } from '../src/core/market';
import { blackout, dayOf, errandOf, gatekeeper, goalOf, headsOf, homeward, learning, lordAhead, markSeen, nextStop, nightOf, opensNew, prizeFoe, quarryOf, sceneFor, unheard, WAVES, type Moment } from '../src/core/story';
import type { ClassId, DenId, RegionId, SlotId } from '../src/core/types';
import { CLASS_IDS, CLASSES, RANK_LEVELS } from '../src/data/classes';
import { DENS, DEN_IDS, denOf, ringDens } from '../src/data/dens';
import { CAVE } from '../src/data/cave';
import { HABITS, HABIT_IDS } from '../src/data/craft';
import { ALL_FLOORS, FLOORS, REGIONS, REGION_IDS, densIn, firstFloor, isDen, landOf, ringOf } from '../src/data/floors';
import { BOSS_IDS, MOBS } from '../src/data/mobs';
import { nickProblem } from '../src/data/nicks';
import { questOf } from '../src/data/quests';
import { GM_NOTE, LATE, NOTES } from '../src/data/story/notes';
import { STARS, type Speaker, type Step } from '../src/data/story/step';
import * as village from '../src/data/story/village';
import { TALES, stageKey } from '../src/data/tales';
import { rewardText } from '../src/app/Fight';
import { isRun } from '../src/app/storage';
import { firstSpot, steep } from '../src/ui/mapWindow';
import { shortOf } from '../src/ui/spotWindows';
import { flat, isUser, playthrough, wordsOf, type Beat, type Choice } from './playthrough';
import { copy, squad } from './play';

const MUSIC = Object.keys(music);
const SFX = Object.keys(sfx);

const MAX = 45;
const CHOICES: Choice[] = [{ reply: true, dragon: true }, { reply: false, dragon: false }];
const PLAYS = Object.fromEntries(CLASS_IDS.map((c) => [c, CHOICES.flatMap((o) => playthrough(c, o).beats)])) as Record<ClassId, Beat[]>;
const stepsOf = (b: Beat): Step[] => flat(b.scene?.steps ?? []);

// ───────── 추리기 전의 대본 ─────────

const isScript = (v: unknown): v is Step[] => Array.isArray(v) && v.length > 0 && v.every((s) => typeof s === 'object' && s !== null && 't' in s);

/** 내보낸 것 가운데 대본만 모은다. 고르는 말과 either 아래까지 편다 */
function gather(v: unknown): Step[] {
  if (isScript(v)) return flat(v).flatMap((s): Step[] => (s.t === 'either' ? [s, ...s.lines] : [s]));
  return typeof v === 'object' && v !== null && !Array.isArray(v) ? Object.values(v).flatMap(gather) : [];
}
const STORIES = import.meta.glob<Record<string, unknown>>('../src/data/story/*.ts', { eager: true });
const TOLD = Object.fromEntries(TALES.flatMap((t) => t.stages.map((s) => [stageKey(t, s), s.steps])));
const RAW = [...Object.values(STORIES), DENS, TOLD].flatMap((m) => gather({ ...m }));

describe('네 직업으로 처음부터 다음 날까지', () => {
  it.each(CLASS_IDS)('%s: 장면이 비는 곳이 없다', (cls) => {
    expect(PLAYS[cls].filter((b) => !stepsOf(b).some((s) => wordsOf(s).length > 0)).map((b) => b.label)).toEqual([]);
  });

  it.each(CLASS_IDS)('%s: 추린 장면에 either가 남지 않는다', (cls) => {
    expect(PLAYS[cls].flatMap(stepsOf).filter((s) => s.t === 'either')).toEqual([]);
  });

  it.each(CLASS_IDS)('%s: 채우지 않은 빈칸이 남지 않는다', (cls) => {
    expect(PLAYS[cls].flatMap(stepsOf).flatMap(wordsOf).filter((w) => /[{}]|undefined/.test(w) || !w.trim())).toEqual([]);
  });

  /** 그 자리에 없는데 말하거나 머리 위에 표시가 뜨는 사람 */
  const ghosts = (beats: Beat[]): string[] => beats.flatMap((b) => stepsOf(b).flatMap((s) => ((s.t === 'say' || s.t === 'emote') && isUser(s.who) && !b.here.includes(s.who) ? [`${b.label}: ${s.who}`] : [])));

  it.each(CLASS_IDS)('%s: 그 자리에 없는 사람은 말하지 않는다', (cls) => {
    expect(ghosts(PLAYS[cls].filter((b) => b.at !== 'floor'))).toEqual([]);
  });

  it.each(CLASS_IDS)('%s: 층에 들어설 때 아직 만나지 않은 사람은 말하지 않는다', (cls) => {
    expect(ghosts(PLAYS[cls].filter((b) => b.at === 'floor'))).toEqual([]);
  });

  it.each(CLASS_IDS)('%s: 주인공과 같은 직업의 이웃을 따로 부르지 않는다', (cls) => {
    const { nick } = CLASSES[cls];
    expect(PLAYS[cls].flatMap((b) => stepsOf(b).flatMap(wordsOf).filter((w) => w.includes(nick)).map((w) => `${b.label}: ${w}`))).toEqual([]);
  });

  /** 넷이 저마다 숨긴 일과, 그것을 털어놓는 장면과, 거기에 꼭 나오는 말 */
  const SECRETS: Record<ClassId, [label: string, word: RegExp]> = {
    warrior: ['마을 3', /씨름판에 갔/], rogue: ['마을 3', /솥도, 고철도, 빗장도/], taoist: ['마을 4', /담장이 무너진 날/], mage: ['마을 5', /등잔을 떨어뜨렸/],
  };
  it.each(CLASS_IDS)('%s: 네 사람의 허물이 한 번씩 나온다', (cls) => {
    const one = playthrough(cls, CHOICES[0]!).beats;
    for (const who of CLASS_IDS) {
      const [label, word] = SECRETS[who];
      const told = one.flatMap((b) => stepsOf(b).filter((s) => wordsOf(s).some((w) => word.test(w))).map((s) => [b.label, s.t]));
      // 주인공의 몫은 지문으로, 동료의 몫은 제 말로 나온다
      expect(told, who).toEqual([[label, who === cls ? 'tell' : 'say']]);
    }
  });

  it.each(CLASS_IDS)('%s: 금이 간 귀에 대고 동료 셋이 사과하고, 이름은 주인공이 부른다', (cls) => {
    const one = playthrough(cls, CHOICES[0]!).beats;
    const said = stepsOf(one.find((b) => b.label === 'void-confess')!).flatMap((s) => (s.t === 'say' && isUser(s.who) ? [s.who] : []));
    expect(said.sort()).toEqual(CLASS_IDS.filter((c) => c !== cls).sort());
    const called = stepsOf(one.find((b) => b.label === 'void-fixed')!).find((s) => s.t === 'ask');
    expect(called && wordsOf(called).every((w) => w.startsWith('콩아'))).toBe(true);
  });

  it('직업이 달라도 같은 장면의 길이가 같다', () => {
    // 주인공의 고백은 말 대신 고르는 말과 지문으로 나오므로 셋을 함께 센다
    const count = (cls: ClassId, i: number): number => stepsOf(PLAYS[cls][i]!).filter((s) => s.t === 'say' || s.t === 'tell' || s.t === 'ask').length;
    const uneven = PLAYS.warrior.flatMap((b, i) => (new Set(CLASS_IDS.map((c) => count(c, i))).size > 1 && b.at !== 'mate' ? [b.label] : []));
    // 숨긴 것이 남은 사람의 한 줄이 늘거나, 도적의 곁말과 도사의 맞장구가 빠진다. 없어도 앞뒤가 이어진다
    expect([...new Set(uneven)]).toEqual(['마을 3', '입장 goblin1', 'imugi 뒤', 'void-names']);
  });

  it('본 장면은 다시 틀지 않는다', () => {
    const run = newRun('warrior', 3);
    const s = sceneFor(run, { at: 'town' })!;
    markSeen(run, s);
    expect(sceneFor(run, { at: 'town' })).toBeNull();
  });
});

describe('지도 옆에 적는 날과 모인 사람', () => {
  it('섣달그믐의 며칠째인지 적고, 주인을 이길 때마다 하루가 간다', () => {
    const run = goTown(newRun('warrior', 3));
    const said = [dayOf(run)];
    for (const id of REGION_IDS) {
      run.beaten.push(REGIONS[id].boss);
      said.push(dayOf(run));
    }
    // 마지막 주인을 이긴 밤은 하늘문에 오른 날과 같은 날이다
    expect(said).toEqual([...[100, 101, 102, 103, 104, 105, 106, 106].map((n) => `그믐 ${n}일째`)]);
    raiseFlag(run, 'scene:dawn');
    expect(dayOf(run)).toBe('새해 첫날');
    run.loop = 1;
    expect(dayOf(run)).toBe('새해 2일째');
  });

  it('밤은 해가 뜨는 장면을 본 뒤에야 걷힌다', () => {
    const run = goTown(newRun('warrior', 3));
    for (const id of REGION_IDS) run.beaten.push(REGIONS[id].boss);
    // 옛 이야기의 결말을 보다 만 판에도 새해가 미리 오지 않는다
    for (const f of ['scene:ending', 'scene:silence', 'scene:eve', 'scene:hush']) raiseFlag(run, f);
    expect(nightOf(run)).toBe(1);
    raiseFlag(run, 'scene:dawn');
    expect(nightOf(run)).toBeLessThan(0);
  });

  it('답장한 만큼 마을에 사람이 는다', () => {
    const run = newRun('warrior', 3);
    const before = headsOf(run);
    run.replied.push('m1', 'm2');
    expect(headsOf(run) - before).toBe(2);
    nextLoop(run);
    const after = headsOf(run);
    run.replied.push('m3');
    expect(headsOf(run) - after).toBe(1);
  });

  it('모인 사람은 줄지 않고, 마지막 싸움에서 세는 수로 이어진다', () => {
    const run = newRun('warrior', 3);
    const heads = [headsOf(run)];
    for (const id of REGION_IDS) {
      run.replied.push(...NOTES.filter((n) => n.region === id).map((n) => n.id));
      if (REGIONS[id].boss === 'bulgasari') heads.push(headsOf(run), WAVES[1], WAVES[2], WAVES[3]);
      run.beaten.push(REGIONS[id].boss);
      heads.push(headsOf(run));
    }
    nextLoop(run);
    heads.push(headsOf(run));
    expect(heads).toEqual([...heads].sort((x, y) => x - y));
  });

  it('다 모인 뒤에 져도 돌아간 사람이 없다', () => {
    const run = newRun('warrior', 3);
    for (const id of REGION_IDS.slice(0, -1)) run.beaten.push(REGIONS[id].boss);
    expect(headsOf(run)).toBeLessThan(WAVES[1]);
    raiseFlag(run, 'void-fixed');
    expect(headsOf(run)).toBe(WAVES[3]);
  });
});

describe('도중에 닫은 판', () => {
  it('앞이야기는 끝까지 들을 때까지 다시 나오고, 들은 뒤나 이미 나아간 판에는 나오지 않는다', () => {
    const run = newRun('mage', 3);
    expect(unheard(run)).toBe(true);
    const done = (change: (r: Run) => void): boolean => {
      const r = newRun('mage', 3);
      change(r);
      return unheard(r);
    };
    expect([done((r) => raiseFlag(r, 'scene:prologue')), done((r) => raiseFlag(r, 'scene:home')), done((r) => raiseFlag(r, 'scene:town0')), done((r) => enter(r, 0))]).toEqual([false, false, false, false]);
  });

  it('자정에 불이 꺼진 뒤부터 해가 뜰 때까지만 검은 화면에서 잇는다', () => {
    const run = newRun('mage', 3);
    const seen = ['scene:after-bulgasari', 'scene:eve', 'scene:hush', 'scene:dawn'].map((f) => {
      raiseFlag(run, f);
      return blackout(run);
    });
    expect(seen).toEqual([false, true, true, false]);
    // 옛 결말을 본 판은 다음 바퀴에 있다
    const later = newRun('mage', 3);
    raiseFlag(later, 'scene:eve');
    nextLoop(later);
    expect(blackout(later)).toBe(false);
  });
});

describe('옛 이야기로 하던 판', () => {
  /** 주인을 이만큼 이기고, 그때까지의 옛 장면을 모두 본 판 */
  const old = (lords: number, seen: (s: string) => boolean = () => true): Run => {
    const run = newRun('taoist', 3);
    const flags = ['town0'];
    REGION_IDS.slice(0, lords).forEach((id, i) => {
      flags.push(`before-${REGIONS[id].boss}`, `after-${REGIONS[id].boss}`);
      if (i < 6) flags.push(`town${i + 1}`);
      run.beaten.push(REGIONS[id].boss);
    });
    run.reached = lords * 2;
    for (const f of flags.filter(seen)) raiseFlag(run, `scene:${f}`);
    return run;
  };
  const told = (run: Run): string => (sceneFor(run, { at: 'recall' })?.steps ?? []).flatMap(wordsOf).join('\n');

  it('막 만든 판에는 지금까지의 일이 나오지 않고 첫 장면이 나온다', () => {
    const run = newRun('taoist', 3);
    expect(sceneFor(run, { at: 'recall' })).toBeNull();
    expect(sceneFor(run, { at: 'town' })?.id).toBe('home');
  });

  it('한 번 알려 주면 첫 장면도 지금까지의 일도 다시 나오지 않는다', () => {
    const run = goTown(old(0));
    const recall = sceneFor(run, { at: 'recall' })!;
    markSeen(run, recall);
    expect([sceneFor(run, { at: 'recall' }), sceneFor(run, { at: 'town' })]).toEqual([null, null]);
  });

  it.each([0, 1, 2, 3, 4, 5, 6])('주인 %i명을 이긴 판에 아직 오지 않은 일을 말하지 않는다', (lords) => {
    const words = told(old(lords));
    expect(words).toContain('하던 판은 그대로 이어진다');
    expect(words.includes('불가살이가 콩이다')).toBe(lords >= 1);
    expect(words.includes('산군')).toBe(lords >= 4);
    expect(words.includes('내 얼굴로 속였다')).toBe(lords >= 5);
    expect(words).not.toContain('새해가 왔다');
  });

  it('불가살이가 콩이라는 말은 풀밭 둘째 층에서 알아본 뒤에만 한다', () => {
    const run = old(0);
    expect(told(run)).not.toContain('불가살이가 콩이');
    raiseFlag(run, 'scene:floor-meadow2');
    expect(told(run)).toContain('불가살이가 콩이');
  });

  it('뒤에 밝혀진 일이 있으면 앞의 짐작은 되풀이하지 않는다', () => {
    const lines = (lords: number): number => told(old(lords)).split('\n').length;
    expect([told(old(1)), told(old(3))].map((w) => w.includes('외엄니가 말했다'))).toEqual([true, false]);
    // 많이 나아간 판이라고 줄이 끝없이 늘지 않는다
    expect(Math.max(...[0, 1, 2, 3, 4, 5, 6].map(lines))).toBeLessThanOrEqual(9);
  });

  it('주인은 이겼지만 뒷이야기를 보지 못했으면 그 이야기는 장면에 맡긴다', () => {
    const run = old(5, (s) => s !== 'after-reaper' && s !== 'town5');
    expect(told(run)).not.toContain('내 얼굴로 속였다');
    expect(sceneFor(run, { at: 'after', boss: 'reaper' })).not.toBeNull();
  });

  it('쇠껍질을 깬 뒤에 진 판에는 이름을 불렀다고 알려 준다', () => {
    const run = old(6);
    expect(told(run)).not.toContain('콩아');
    raiseFlag(run, 'void-fixed');
    expect(told(run)).toContain('콩아');
  });

  it('결말을 본 판에는 새해까지 말하고, 마지막 싸움만 이긴 판에는 말하지 않는다', () => {
    const run = old(7);
    expect(told(run)).not.toContain('새해가 왔다');
    nextLoop(run);
    expect(told(run)).toContain('새해가 왔다');
  });
});

describe('물가에서 한 대답', () => {
  /** 물가의 장면에서 고를 수 있는 답이 남기는 깃발 */
  const picks = (): string[] => {
    const run = enter(newRun('rogue', 3), FLOORS.findIndex((f) => f.id === 'lake2'));
    return sceneFor(run, { at: 'floor' })!.steps.flatMap((s) => (s.t === 'ask' ? s.options.flatMap((o) => o.flag ?? []) : []));
  };
  /** 하늘문과 호랑이굴에서 산군이 하는 말 */
  const said = (flag: string | null, m: Moment): string => {
    const run = newRun('rogue', 3);
    if (flag) raiseFlag(run, flag);
    return sceneFor(run, m)!.steps.flatMap((s) => (s.t === 'say' && s.who === 'sangun' ? [s.text] : [])).join('\n');
  };
  it('두 갈래로 답할 수 있다', () => {
    expect(new Set(picks()).size).toBe(2);
  });
  it('대답한 적이 없어 산군이 말하지 않아도 산군의 그림은 받는다', () => {
    for (const flag of [...picks(), null]) {
      const run = newRun('rogue', 3);
      if (flag) raiseFlag(run, flag);
      const shows = sceneFor(run, { at: 'battle', id: 'void-lords' })!.steps.flatMap((s) => (s.t === 'show' ? [s.what] : []));
      expect(shows.map((s) => STARS[s])).toContain('sangun');
    }
  });
  it.each<Moment>([{ at: 'battle', id: 'void-lords' }, { at: 'before', boss: 'sangun' }])('산군이 그 대답을 되짚고, 대답한 적이 없으면 되짚지 않는다: $at', (m) => {
    const [one, two] = picks().map((f) => said(f, m));
    const none = said(null, m);
    expect(new Set([one, two, none]).size).toBe(3);
    expect(none.length).toBeLessThan(Math.min(one!.length, two!.length));
  });
});

describe('두 바퀴째', () => {
  const again = (dragon: boolean): Run => {
    const run = newRun('mage', 3);
    if (dragon) raiseFlag(run, 'dragon');
    nextLoop(run);
    return run;
  };

  it.each([true, false])('다시 만난 주인이 모두 한마디씩 한다 (용이 되었는지: %s)', (dragon) => {
    const run = again(dragon);
    const silent = BOSS_IDS.filter((boss) => flat(sceneFor(run, { at: 'before', boss })?.steps ?? []).flatMap(wordsOf).length === 0);
    expect(silent).toEqual([]);
  });

  it('새해가 온 뒤에 용이라고 불러 주면 아직 오지 않은 하루를 말하지 않는다', () => {
    const words = flat(sceneFor(again(false), { at: 'after', boss: 'imugi' })!.steps).flatMap(wordsOf).join('\n');
    expect(words).toContain('되는구나');
    expect(words).not.toMatch(/하루가 모자|하루 모자|콩이도/);
  });

  it('용이라고 불러 주지 못했을 때만 다시 부를 수 있다', () => {
    expect(sceneFor(again(false), { at: 'after', boss: 'imugi' })).not.toBeNull();
    expect(sceneFor(again(true), { at: 'after', boss: 'imugi' })).toBeNull();
  });
});

describe('대본에 적힌 이름과 길이', () => {
  const faces: Partial<Record<Speaker, string[]>> = atlas.faces;

  it('말하는 이마다 쓰는 표정이 얼굴 그림에 있다', () => {
    const used = RAW.flatMap((s) => (s.t === 'say' ? [{ who: s.who, mood: s.mood }] : []));
    used.push(...Object.values(village.LORD_TALK).map((l) => ({ who: l.who, mood: l.mood })));
    const missing = used.filter(({ who, mood }) => (who === 'me' || who === 'mirror' ? false : !faces[who] || (mood !== undefined && !faces[who].includes(mood))));
    expect(missing).toEqual([]);
  });

  it('기호가 든 이름도 적은 그대로 불린다', () => {
    for (const name of ['$&', "$'", '$$나']) {
      expect(nickProblem(name)).toBeNull();
      const words = sceneFor(newRun('warrior', 3, name), { at: 'town' })!.steps.flatMap(wordsOf);
      expect(words.filter((w) => w.includes(name)).length).toBeGreaterThan(0);
      expect(words.filter((w) => w.includes('{'))).toEqual([]);
    }
  });

  it('이야기에 나오는 이름은 띄어 써도 지을 수 없다', () => {
    expect(['서 선비', '서선비', '저승까마귀', '저승 까마귀', '콩 이'].map(nickProblem)).not.toContain(null);
  });

  it('산군이 지도와 싸움판에서 말할 때는 모습이 서 있다', () => {
    const speaks = (steps: Step[]): number => steps.findIndex((s) => s.t === 'say' && s.who === 'sangun');
    const scenes = Object.entries(STORIES).flatMap(([path, m]) => Object.entries(m).flatMap(([name, v]) => (isScript(v) && speaks(v) >= 0 ? [{ name: `${path.split('/').at(-1)!} ${name}`, steps: v }] : [])));
    expect(scenes).toHaveLength(4);
    expect(scenes.filter(({ steps }) => !steps.slice(0, speaks(steps)).some((s) => s.t === 'show' && ['unmask', 'perch'].includes(s.what))).map((x) => x.name)).toEqual([]);
    // 곁 사냥터의 장면에서는 주인 곁에 앉아 말한다
    const dens = DEN_IDS.flatMap((id) => [denOf(id).lord.before ?? [], denOf(id).lord.after ?? []]).filter((steps) => speaks(steps) >= 0);
    expect(dens.length).toBeGreaterThan(0);
    expect(dens.every((steps) => steps.slice(0, speaks(steps)).some((s) => s.t === 'show' && s.what === 'tend'))).toBe(true);
  });

  it('이야기 폴더의 대본을 빠짐없이 모은다', () => {
    const scripts = Object.entries(STORIES).filter(([, m]) => gather({ ...m }).length > 0).map(([path]) => path.split('/').at(-1)!);
    expect(scripts).toEqual(expect.arrayContaining(['cave.ts', 'mates.ts', 'road.ts', 'summit.ts', 'village.ts']));
  });

  it('효과음과 음악은 소리 목록에 있는 이름이다', () => {
    const unknown = RAW.flatMap((s) => ((s.t === 'sfx' && !SFX.includes(s.name)) || (s.t === 'music' && s.name !== null && !MUSIC.includes(s.name)) ? [s.name] : []));
    expect(unknown).toEqual([]);
  });

  it('답장했을 때만 나오는 줄은 있는 쪽지를 가리킨다', () => {
    const asked = RAW.flatMap((s) => s.when?.replied ?? []);
    expect(asked.filter((id) => !NOTES.some((n) => n.id === id))).toEqual([]);
  });

  /** 화면에 나오는 모든 글. 마을에서 거는 말과 쪽지도 같은 상자에 뜬다 */
  const texts = [...new Set([
    ...CLASS_IDS.flatMap((c) => PLAYS[c].flatMap(stepsOf).flatMap(wordsOf)),
    ...RAW.flatMap(wordsOf).filter((w) => !w.includes('{')),
    ...Object.values(village.NPC_TALK).flatMap((n) => [...n.usual, ...n.last]),
    ...Object.values(village.GM_TALK).flat(),
    ...village.PROLOGUE,
    ...village.RECAP.map((l) => l.text),
    ...village.RECAP_END,
    ...Object.values(village.LORD_TALK).flatMap((l) => l.lines),
    ...NOTES.flatMap((n) => [...n.text, n.reply, ...n.back]),
  ])];
  const long = texts.filter((w) => [...w].length > MAX);

  it(`한 번에 나오는 글이 ${MAX}자를 넘지 않는다`, () => {
    expect(long).toEqual([]);
  });
});

describe('답장을 받고 돌아오는 사람', () => {
  /** 외엄니를 잡고 마을에 돌아왔을 때 */
  const home = (replied: string[]): Run => {
    const run = newRun('warrior', 3);
    run.beaten.push('tusk');
    run.replied.push(...replied);
    markSeen(run, sceneFor(run, { at: 'town' })!);
    return run;
  };

  it('마지막 싸움에서 불릴 사람은 답장해도 그 전에는 마을에 없다', () => {
    const run = home([...LATE]);
    expect(folkOf(run).filter((f) => f.kind === 'user')).toEqual([]);
    expect(sceneFor(run, { at: 'town' })).toBeNull();
    run.beaten.push('bulgasari');
    expect(folkOf(run).map((f) => f.id)).toEqual(expect.arrayContaining(LATE));
  });

  it('결말 뒤에는 답장하지 않았어도 불장난아빠와 해거름이 마을에 있다', () => {
    const run = home([]);
    run.beaten.push('bulgasari');
    expect(folkOf(run).map((f) => f.id)).toEqual(expect.arrayContaining(['dad', 'son']));
  });

  it('첫 귀환자는 실제로 마을에 와 있는 사람이다', () => {
    const run = home(['f1', 'm2']);
    const steps = sceneFor(run, { at: 'town' })?.steps ?? [];
    expect(steps.flatMap(wordsOf).join(' ')).toContain(NOTES.find((n) => n.id === 'm2')!.who);
  });

  it('일터에 있는 서기는 답장을 받아도 첫 귀환자가 되지 않는다', () => {
    const run = home([GM_NOTE]);
    for (const id of REGION_IDS.slice(0, -1)) if (!run.beaten.includes(REGIONS[id].boss)) run.beaten.push(REGIONS[id].boss);
    markSeen(run, sceneFor(run, { at: 'town' })!);
    expect([returned(run), sceneFor(run, { at: 'town' })]).toEqual([[], null]);
    run.replied.push('m1');
    expect(sceneFor(run, { at: 'town' })!.steps.flatMap(wordsOf).join(' ')).toContain(NOTES.find((n) => n.id === 'm1')!.who);
  });

  it('서기의 쪽지에 답장했을 때만 처음 받은 답장이라고 말한다', () => {
    const said = (replied: string[]): boolean => {
      const run = newRun('warrior', 3);
      run.replied.push(...replied);
      nextLoop(run);
      markSeen(run, { id: 'day2', steps: [] });
      return (sceneFor(run, { at: 'town' })?.steps ?? []).flatMap(wordsOf).some((w) => w.includes('처음 받은 답장'));
    };
    expect([said([]), said(['v3'])]).toEqual([false, true]);
  });
});

describe('다음 할 일', () => {
  const PATH = [
    ['성 밖 풀밭으로', '외엄니를'], ['쥐굴로', '서생원을'], ['여우굴로', '구미호를'], ['반달 고개로', '반달 장사를'], ['달 없는 절로', '저승 까마귀를'], ['이무기 늪으로', '이무기를'], ['하늘문으로', '불가살이를'],
  ] as const;

  it.each(CLASS_IDS)('%s: 이야기의 차례대로 갈 곳과 찾을 것을 알려 준다', (cls) => {
    const hunt = '무리를 잡아 힘을 기른다';
    const want = PATH.flatMap(([to, boss], i) => [
      `성문을 나가 ${to} 간다`,
      ...(i < 3 ? ['근처에 누가 있다'] : []),
      ...(i < 6 ? [i === 0 ? '다람쥐부터 잡아 본다' : hunt, '안쪽으로 가는 문을 찾는다'] : []),
      hunt,
      `${boss} 찾는다`,
      ...(i < 6 ? ['서낭당에서 마을로 돌아간다'] : []),
    ]);
    // 결말에는 할 일이 없고, 다음 날에는 새로 할 수 있는 일부터 보여 준다
    expect(playthrough(cls, CHOICES[0]!).goals).toEqual([...want, '', '대장간 벽에 새로 걸린 그림을 본다']);
  });

  /** 결말 뒤의 판. 승급을 마쳤고 벽은 아직 보지 않았다 */
  function after(loops = 1, level = 25): Run {
    const run = squad('warrior', level);
    for (const h of run.party) h.rank = 2;
    for (let i = 0; i < loops; i++) nextLoop(run);
    rise(run, leader(run));
    return run;
  }
  /** 새로운 곳을 모두 열고 띠의 신까지 다 이긴 판 */
  function settled(loops: number, level = 25): Run {
    const run = after(loops, level);
    raiseFlag(run, WALL);
    run.tally['cave:best'] = 1;
    for (const id of ['scrapyard', 'testroom', ...ringDens('zodiac')] as DenId[]) run.tally[`kill:${denOf(id).king}`] = 1;
    return run;
  }
  const won = (run: Run, id: RegionId): void => {
    run.beaten.push(REGIONS[id].boss);
    run.tally[`kill:${REGIONS[id].boss}`] = 1;
  };

  it('결말 뒤에는 대장간의 벽, 새로운 곳을 여는 왕, 새로 열린 굴, 권장 레벨이 낮은 곳의 차례로 이끌고 하늘문은 맨 뒤에 둔다', () => {
    expect(gatekeeper(squad('warrior', 25))).toBeUndefined();
    const run = after();
    expect(goalOf(run)).toBe('대장간 벽에 새로 걸린 그림을 본다');
    raiseFlag(run, WALL);
    const goes = (to: string): void => expect(goalOf(run)).toBe(`성문을 나가 ${to} 간다`);
    const beat = (id: DenId): void => void (run.tally[`kill:${denOf(id).king}`] = 1);
    expect(gatekeeper(run)).toBe('scrapyard');
    goes('고철 산으로');
    beat('scrapyard');
    expect([goalOf(run), gatekeeper(run)]).toEqual(['성문을 나가 호랑이굴을 찾아간다', 'testroom']);
    run.tally['cave:best'] = 1;
    goes('서기의 그림방으로');
    beat('testroom');
    expect(gatekeeper(run)).toBeUndefined();
    // 레벨이 같으면 띠의 신이 먼저다
    const way: RegionId[] = ['meadow', 'ratden', 'foxden', 'kitehill', 'longporch', 'yutfield', 'goblin', 'yarnyard', 'trickfair', 'roostyard', 'haunt', 'ballalley', 'fortuneyard', 'dashlane', 'lake', 'bellhill', 'ricepass', 'moonmill', 'void'];
    for (const id of way) {
      goes(josa(REGIONS[id].name, '으로', '로'));
      won(run, id);
    }
  });

  it('사흘째부터는 한 번도 이기지 못한 둘레의 왕을 땅마다 하루에 하나씩 끼운다', () => {
    /** 하루 동안 할 일만 따라간 곳 */
    const day = (run: Run): RegionId[] => {
      const went: RegionId[] = [];
      for (let to = nextStop(run); to && to !== 'cave' && went.length < 40; to = nextStop(run)) {
        went.push(to);
        won(run, to);
      }
      return went;
    };
    expect(day(settled(1))).toEqual(REGION_IDS);
    const run = settled(2);
    const met = new Set<RegionId>(['scrapyard', 'testroom']);
    for (let loop = 2; loop <= 8; loop++) {
      const left = REGION_IDS.filter((land) => densIn(land).some((id) => !met.has(id)));
      const went = day(run);
      const kings = went.filter(isDen);
      expect(kings.map(landOf).sort(), `${loop + 1}일째`).toEqual([...left].sort());
      expect(kings.filter((id) => met.has(id))).toEqual([]);
      expect(went.at(-1)).toBe('void');
      const levels = went.slice(0, -1).map((id) => adviseOf(run, id));
      expect(levels).toEqual([...levels].sort((a, b) => a - b));
      kings.forEach((id) => met.add(id));
      nextLoop(run);
    }
    // 땅마다 가장 많은 일곱 곳까지 다 돌면 더는 끼우지 않는다
    expect(DEN_IDS.filter((id) => !denOf(id).ring && !met.has(id))).toEqual([]);
  });

  it('둘레에서 오늘 다른 왕을 이겼으면 그 땅의 왕은 다음 날로 미룬다', () => {
    const run = settled(2);
    const [first, second] = densIn('meadow');
    won(run, 'meadow');
    expect(nextStop(run)).toBe(first);
    won(run, second!);
    expect(landOf(nextStop(run) as RegionId)).not.toBe('meadow');
  });

  it('권장 레벨이 같으면 큰 땅의 주인이 둘레의 왕보다 먼저다', () => {
    const run = settled(2);
    won(run, 'meadow');
    for (const id of DEN_IDS) if (adviseOf(run, id) < adviseOf(run, 'ratden')) run.tally[`kill:${denOf(id).king}`] = 1;
    const kings = densIn('meadow').filter((id) => count(run, `kill:${denOf(id).king}`) === 0);
    expect(kings.map((id) => adviseOf(run, id))).toContain(adviseOf(run, 'ratden'));
    expect(nextStop(run)).toBe('ratden');
    won(run, 'ratden');
    expect(nextStop(run)).toBe(kings[0]);
  });

  it('권장 레벨이 주인공보다 다섯 넘게 높으면 지도에 붉게 적는다', () => {
    const run = after(1, 30);
    expect([30, 35, 36].map((level) => steep(run, level))).toEqual([false, false, true]);
  });

  describe('할 일의 글과 지도가 펴는 곳', () => {
    /** 지도가 처음 펴는 곳에 할 일이 말한 사냥터의 단추가 있는지 */
    function agree(run: Run, label: string): void {
      const errand = errandOf(run);
      if (errand?.at !== 'gate') return;
      const [to, at] = [nextStop(run)!, firstSpot(run)];
      if (to === 'cave') return expect([errand.text, at, caveOpen(run)], label).toEqual([`성문을 나가 ${CAVE.name}을 찾아간다`, 'cave', true]);
      expect(errand.text, label).toBe(`성문을 나가 ${josa(REGIONS[to].name, '으로', '로')} 간다`);
      const ring = ringOf(to);
      expect(at, label).toBe(ring ?? landOf(to));
      if (isDen(to)) expect(ring ? ringAt(run, ring) : densAt(run, landOf(to)), label).toContain(to);
      // 재료를 모으러는 왕을 이긴 곳에도 다시 간다
      if (!hunting(run)) expect(beaten(run, to), label).toBe(false);
    }

    it.each([1, 2, 3, 4, 5, 6])('바퀴 %i: 어디까지 했든, 마지막에 굴에 갔든 늘 같은 곳을 가리킨다', (loops) => {
      const kings = DEN_IDS.map((id) => denOf(id).king);
      const spots = new Set<string>();
      for (let seed = 0; seed < 240; seed++) {
        const run = after(loops);
        // 씨앗마다 이긴 주인과 왕, 찜, 가진 돈이 다르다
        const roll = (n: number, salt: number): number => (((seed + 1) * 7919 + salt * 104729) >>> 3) % n;
        if (seed % 5 > 0) raiseFlag(run, WALL);
        BOSS_IDS.forEach((id, i) => id !== 'bulgasari' && roll(4, i) < seed % 4 && run.beaten.push(id));
        kings.forEach((id, i) => roll(6, i + 20) < seed % 7 && (run.tally[`kill:${id}`] = 1) && roll(3, i + 90) === 0 && run.beaten.push(id));
        if (seed % 3 > 0 && caveOpen(run)) goTown(enterCave(run, 1));
        if (seed % 4 === 0) pin(run, HABIT_IDS[seed % HABIT_IDS.length]!);
        run.coins = seed % 6 === 5 ? 5000 : 0;
        agree(run, `씨앗 ${seed}`);
        spots.add(String(firstSpot(run)));
      }
      // 굴과 띠와 큰 땅이 고루 나와야 견준 것이다
      expect([...spots]).toEqual(expect.arrayContaining(['cave', 'zodiac', 'void', 'meadow']));
    });

    it('찜한 재료가 있으면 그 사냥터를 펴고, 이야기에서는 차례가 된 땅을 편다', () => {
      const run = settled(2);
      pin(run, 'sting');
      expect([nextStop(run), firstSpot(run)]).toEqual([HABITS.sting.den, landOf(HABITS.sting.den)]);
      expect(pinned(run)).toBe('sting');
      const story = newRun('mage', 3);
      for (const [i, id] of REGION_IDS.entries()) {
        story.reached = firstFloor(id);
        story.beaten = BOSS_IDS.slice(0, i);
        expect([nextStop(story), firstSpot(story)]).toEqual([id, id]);
        agree(story, id);
      }
    });
  });

  it.each(BOSS_IDS.filter((id) => id !== 'bulgasari').map((id) => REGION_IDS[BOSS_IDS.indexOf(id)]!))('결말 뒤 %s: 주인에게 맞설 만한 레벨보다 셋 넘게 낮으면 무리로 이끌고, 다 잡았으면 주인에게 이끈다', (land) => {
    const run = enter(after(2), ALL_FLOORS.findIndex((f) => f.region === land && f.last));
    const hunt = '무리를 잡아 힘을 기른다';
    const need = lordAdvise(run, land);
    leader(run).level = need - 4;
    expect([quarryOf(run) !== null, goalOf(run)]).toEqual([true, hunt]);
    leader(run).level = need - 3;
    expect([quarryOf(run), goalOf(run)]).toEqual([null, `${josa(MOBS[REGIONS[land].boss].name, '을', '를')} 찾는다`]);
    leader(run).level = 1;
    expect(goalOf(run)).toBe(hunt);
    run.field.groups = run.field.groups.filter((g) => g.boss);
    expect([quarryOf(run), goalOf(run)]).toEqual([null, `${josa(MOBS[REGIONS[land].boss].name, '을', '를')} 찾는다`]);
    run.beaten.push(REGIONS[land].boss);
    expect(goalOf(run)).toBe('서낭당에서 마을로 돌아간다');
  });

  it('결말 뒤의 곁 사냥터와 띠의 마당은 지도에 적힌 레벨로 보고, 찜한 재료가 있으면 그것부터 모은다', () => {
    const run = settled(2);
    for (const id of ['beehill', 'kitehill', 'cloudsea'] as DenId[]) {
      enter(run, firstFloor(id));
      expect(matchLevel(run, id)).toBe(adviseOf(run, id));
      leader(run).level = adviseOf(run, id) - 4;
      expect(quarryOf(run), id).not.toBeNull();
      leader(run).level = adviseOf(run, id) - 3;
      expect(quarryOf(run), id).toBeNull();
    }
    leader(run).level = 1;
    pin(run, 'sting');
    enter(run, firstFloor(HABITS.sting.den));
    expect([prizeFoe(run) !== null, goalOf(run).includes('모은다')]).toEqual([true, true]);
  });

  it('호랑이굴에서는 덜 자랐어도 무리로 이끌지 않는다', () => {
    const run = settled(2);
    leader(run).level = 1;
    expect(quarryOf(enterCave(run, 1))).toBeNull();
  });

  it('결말 뒤에 지면 맞설 만한 레벨과 지금 레벨을 함께 말하고, 넉넉히 자랐거나 이야기에서는 말하지 않는다', () => {
    const run = enter(after(1, 34), ALL_FLOORS.findIndex((f) => f.region === 'lake' && f.last));
    const need = lordAdvise(run, 'lake');
    expect(shortOf(run, '이무기')).toBe(`이무기는 ${need}레벨에 맞설 만하다. 아직 34레벨이다.`);
    leader(run).level = need;
    expect(shortOf(run, '이무기')).toBeNull();
    enter(run, firstFloor('kitehill'));
    leader(run).level = 20;
    expect(shortOf(run, '연 날리는 용')).toBe(`연 날리는 용은 ${adviseOf(run, 'kitehill')}레벨에 맞설 만하다. 아직 20레벨이다.`);
    Object.assign(run, { loop: 0 });
    expect(shortOf(run, '연 날리는 용')).toBeNull();
  });

  it('결말 뒤에 가장 싼 벼림이 가진 돈의 여덟째 몫보다 싸면 떠나기 전에 벼리라고 한다', () => {
    const run = settled(1);
    const bench = { at: 'smithy', text: '대장간에서 장비를 벼린다', what: 'forge' };
    const price = cheapestForge(run)!;
    run.coins = price * 8;
    expect(errandOf(run)?.at).toBe('gate');
    run.coins += 1;
    expect(errandOf(run)).toEqual(bench);
    // 다녀왔으면 사냥터에 갔다 와도 그날은 더 말하지 않는다
    later(run);
    expect(errandOf(run)?.at).toBe('gate');
    expect(isRun(copy(run))).toBe(true);
    enter(run, 0);
    goTown(run);
    expect(errandOf(run)?.at).toBe('gate');
    // 날이 바뀌면 다시 말한다
    nextLoop(run);
    expect(errandOf(run)).toEqual(bench);
    // 벽의 그림이 먼저다
    run.flags = run.flags.filter((f) => f !== WALL);
    expect([errandOf(run)?.at, errandOf(run)?.what]).toEqual(['smithy', undefined]);
    raiseFlag(run, WALL);
    run.loop = 0;
    expect(errandOf(run)?.what).toBeUndefined();
    run.loop = 1;
    // 모두 끝까지 벼렸으면 돈이 아무리 많아도 말하지 않는다
    run.coins = 1e6;
    for (const h of run.party) for (const slot of ['weapon', 'armor'] as SlotId[]) while (h.forge[slot] < forgeLimit(run, slot)) forge(run, h, slot);
    expect([cheapestForge(run), errandOf(run)?.at]).toEqual([null, 'gate']);
  });

  it('새로운 곳을 여는 왕을 처음 이기면 마을에 그 소식이 와 있다', () => {
    const keys = DEN_IDS.filter((id) => opensNew(denOf(id).king));
    expect(keys).toEqual(['scrapyard', 'testroom']);
    const run = after();
    for (const id of ['day2', 'update', 'rise']) raiseFlag(run, `scene:${id}`);
    for (const id of keys) {
      expect(sceneFor(run, { at: 'town' }), id).toBeNull();
      won(run, id);
      const news = sceneFor(run, { at: 'town' })!;
      expect(news.id).toBe(id === 'scrapyard' ? 'cave' : 'zodiac');
      markSeen(run, news);
    }
    expect(count(run, 'kill:clocktiger')).toBe(1);
  });

  it('이긴 띠에는 얻은 것만 적는다', () => {
    const got = (coins: number, more = {}) => ({ coins, acorn: 0, items: {}, ...more });
    expect(rewardText(got(12), 30)).toBe('돈 12전, 경험 30');
    expect(rewardText(got(0), 30)).toBe('경험 30');
    expect(rewardText(got(0, { mats: [{ id: 'sting', n: 2 }] }), 0)).toMatch(/^\S+ .*2개$/);
    expect(rewardText(got(0), 0)).toBe('');
  });

  it('덜 자랐으면 가까운 무리로 이끌고, 충분히 자랐으면 바로 주인을 찾게 한다', () => {
    const run = enter(newRun('warrior', 3), 1);
    const path = (g: MobGroup): number => pathTo(run.field, run.pos, g).length;
    const near = Math.min(...run.field.groups.filter((g) => !g.boss).map(path));
    expect(path(quarryOf(run)!)).toBe(near);
    leader(run).level = 7;
    expect([quarryOf(run), goalOf(run)]).toEqual([null, '외엄니를 찾는다']);
  });

  it('방금 도망친 무리는 다른 무리가 없을 때만 가리킨다', () => {
    const run = enter(newRun('warrior', 3), 1);
    const fled = quarryOf(run)!;
    fled.calm = 5;
    const next = quarryOf(run)!;
    expect(next).not.toBe(fled);
    run.field.groups = run.field.groups.filter((g) => g.boss || g === fled);
    expect(quarryOf(run)).toBe(fled);
  });

  it('승급할 수 있으면 다 자란 뒤 주인을 찾기 전에 마을로 이끌고, 승급하면 다시 주인을 찾게 한다', () => {
    const run = enter(newRun('warrior', 3), FLOORS.findIndex((f) => f.region === 'foxden' && f.last));
    run.field.mate = null;
    const h = leader(run);
    h.level = RANK_LEVELS[0];
    expect([quarryOf(run) !== null, homeward(run)]).toEqual([true, false]);
    h.level = lordAdvise(run, 'foxden');
    expect([quarryOf(run), homeward(run), goalOf(run)]).toEqual([null, true, '서낭당에서 마을로 가 승급한다']);
    rankUp(run, h);
    expect([homeward(run), goalOf(run)]).toEqual([false, '구미호를 찾는다']);
  });

  it('싸움을 익히는 곳은 첫 바퀴의 첫 사냥터뿐이다', () => {
    const run = newRun('taoist', 3);
    expect([0, 1, 2].map((d) => learning(enter(run, d)))).toEqual([true, true, false]);
    run.beaten.push('tusk');
    expect(learning(enter(run, firstFloor('beehill')))).toBe(false);
    run.loop = 1;
    expect(learning(enter(run, 0))).toBe(false);
  });

  it('맨 첫 층에서는 두 무리만 잡으면 문을 찾게 한다', () => {
    const run = enter(newRun('warrior', 3), 0);
    joinMate(run);
    expect(run.field.groups[0]!.mobs).toEqual(['squirrel', 'squirrel']);
    run.field.groups.shift();
    expect(quarryOf(run)).not.toBeNull();
    run.field.groups.shift();
    expect(goalOf(run)).toBe('안쪽으로 가는 문을 찾는다');
  });

  it('주인 바로 앞에서는 덤비라고 한다', () => {
    const run = enter(newRun('warrior', 3), 1);
    leader(run).level = 7;
    const lord = run.field.groups.find((g) => g.boss)!;
    run.pos = { x: lord.x, y: lord.y + 2 };
    expect([goalOf(run), lordAhead(run)]).toEqual(['외엄니에게 덤빈다', lord]);
  });

  it('주인을 못 잡고 돌아오면 같은 곳을 다시 가리킨다', () => {
    const run = enter(newRun('rogue', 3), 1);
    expect(goalOf(goTown(run))).toBe('성문을 나가 성 밖 풀밭으로 간다');
  });

  it('마을에서는 답장, 다 들어준 부탁, 승급을 사냥터보다 먼저 권한다', () => {
    const run = goTown(newRun('rogue', 3));
    expect(errandOf(run)).toEqual({ at: 'gate', text: '성문을 나가 성 밖 풀밭으로 간다' });
    run.party[0]!.level = 12;
    expect(errandOf(run)?.at).toBe('school');
    run.quests.acorn = { done: false };
    run.bag.acorn = questOf('acorn').need.n;
    expect(errandOf(run)?.at).toBe('board');
    run.notes.push('m1', 'm2');
    expect(errandOf(run)).toEqual({ at: 'willow', text: '버드나무에 답장을 매단다' });
    run.replied.push('m1', 'm2');
    run.quests.acorn.done = true;
    run.party[0]!.rank = 1;
    expect(errandOf(run)?.at).toBe('gate');
  });

  it('주인을 이미 잡은 사냥터에서는 돌아가라고 한다', () => {
    const run = newRun('rogue', 3);
    run.beaten.push('tusk', 'ratlord');
    expect(goalOf(enter(run, firstFloor('ratden')))).toBe('서낭당에서 마을로 돌아간다');
  });
});

describe('옛 이야기의 말', () => {
  /** 온라인 게임이 문을 닫는다던 이야기에서 쓰던 말. 화면에 나오는 자료에 남아 있으면 앞뒤가 맞지 않는다 */
  const GONE = /접속|이용자|운영자|공지|귓속말|26년|스물여섯|종료까지|자정까지 \d/;
  /** 계정 창에서는 쓰지만 이야기에는 없는 말 */
  const ACCOUNT = /서버|로그인|비밀번호/;
  const TALE = import.meta.glob<string>('../src/{data,core,view}/**/*.ts', { eager: true, query: '?raw', import: 'default' });
  const DESK = import.meta.glob<string>('../src/{ui,app}/**/*.ts', { eager: true, query: '?raw', import: 'default' });
  const left = (sources: Record<string, string>, word: RegExp): string[] => Object.entries(sources).flatMap(([path, text]) =>
    text.split('\n').flatMap((line, i) => (/^\s*(\/\/|\*|\/\*)/.test(line) || !word.test(line.replace(/\/\/ .*$/, '')) ? [] : [`${path}:${i + 1}`])));

  it('화면에 나오는 글에 남아 있지 않다', () => {
    expect(left({ ...TALE, ...DESK }, GONE)).toEqual([]);
  });

  it('계정의 말은 이야기와 규칙과 지도에 나오지 않는다', () => {
    expect(left(TALE, ACCOUNT)).toEqual([]);
  });
});
