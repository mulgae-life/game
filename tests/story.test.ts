import { describe, expect, it } from 'vitest';
import music from '../public/assets/audio/music.json';
import sfx from '../public/assets/audio/sfx.json';
import atlas from '../src/atlas.json';
import { pathTo, type MobGroup } from '../src/core/field';
import { enter, folkOf, goTown, joinMate, leader, newRun, nextLoop, raiseFlag, type Run } from '../src/core/run';
import { errandOf, goalOf, hourOf, learning, lordAhead, markSeen, quarryOf, sceneFor } from '../src/core/story';
import type { ClassId } from '../src/core/types';
import { CLASS_IDS } from '../src/data/classes';
import { DENS } from '../src/data/dens';
import { REGIONS, REGION_IDS, firstFloor } from '../src/data/floors';
import { BOSS_IDS } from '../src/data/mobs';
import { questOf } from '../src/data/quests';
import { GM_NOTE, LATE, NOTES } from '../src/data/story/notes';
import type { Speaker, Step } from '../src/data/story/step';
import * as village from '../src/data/story/village';
import { flat, isUser, playthrough, wordsOf, type Beat, type Choice } from './playthrough';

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
const RAW = [...Object.values(STORIES), DENS].flatMap((m) => gather({ ...m }));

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

  it('직업이 달라도 같은 장면의 대사 수가 같다', () => {
    const count = (cls: ClassId, i: number): number => stepsOf(PLAYS[cls][i]!).filter((s) => s.t === 'say').length;
    const uneven = PLAYS.warrior.flatMap((b, i) => (new Set(CLASS_IDS.map((c) => count(c, i))).size > 1 && b.at !== 'mate' ? [b.label] : []));
    // 도적의 곁말과 도사의 맞장구가 한 줄씩 빠진다. 없어도 앞뒤가 이어진다
    expect([...new Set(uneven)]).toEqual(['입장 goblin1', 'imugi 뒤']);
  });

  const particle = '%s: 끼워 넣은 무기 이름 뒤의 조사가 받침과 맞는다';
  const wrong = (cls: ClassId, bad: RegExp): string[] => PLAYS[cls].flatMap(stepsOf).flatMap(wordsOf).filter((w) => bad.test(w));
  it.each(['rogue', 'mage'] as const)(particle, (cls) => {
    expect(wrong(cls, /내 (비수|지팡이)(이다|은|을|과|으로)/)).toEqual([]);
  });
  it.each(['warrior', 'taoist'] as const)(particle, (cls) => {
    expect(wrong(cls, /내 (칼|불진)(다|가|는|를|와)(?![가-힣])/)).toEqual([]);
  });

  it('본 장면은 다시 틀지 않는다', () => {
    const run = newRun('warrior', 3);
    const s = sceneFor(run, { at: 'town' })!;
    markSeen(run, s);
    expect(sceneFor(run, { at: 'town' })).toBeNull();
  });
});

describe('지도 옆에 적는 때', () => {
  it('지금 시각으로 읽히지 않게 자정까지 남은 시간으로 적고, 주인을 이길 때마다 줄어든다', () => {
    const run = goTown(newRun('warrior', 3));
    const said = [hourOf(run)];
    for (const id of REGION_IDS) {
      run.beaten.push(REGIONS[id].boss);
      said.push(hourOf(run));
    }
    for (const x of said) expect(x).toMatch(/^자정까지 \d:\d\d$/);
    const left = said.map((x) => Number(x.slice(5).replace(':', '')));
    expect(left).toEqual([...new Set(left)].sort((a, c) => c - a));
    expect([said[0], said.at(-1)]).toEqual(['자정까지 5:55', '자정까지 0:01']);
    raiseFlag(run, 'scene:silence');
    expect(hourOf(run)).toBe('이튿날 아침');
    run.loop = 1;
    expect(hourOf(run)).toBe('2일째');
  });

  it('사냥터마다 적힌 때도 자정 전이다', () => {
    for (const id of REGION_IDS) {
      const run = enter(newRun('warrior', 3), firstFloor(id));
      expect(hourOf(run), id).toMatch(/^자정까지 [0-5]:[0-5]\d$/);
    }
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
    const missing = used.filter(({ who, mood }) => (who === 'me' ? false : !faces[who] || (mood !== undefined && !faces[who].includes(mood))));
    expect(missing).toEqual([]);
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
    ...Object.values(village.USER_TALK).flat(),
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

  it('결말 뒤에는 답장하지 않았어도 운영자와 불장난아빠, 밤아홉시가 마을에 있다', () => {
    const run = home([]);
    run.beaten.push('bulgasari');
    expect(folkOf(run).map((f) => f.id)).toEqual(expect.arrayContaining([GM_NOTE, 'dad', 'son']));
  });

  it('첫 귀환자는 실제로 마을에 와 있는 사람이다', () => {
    const run = home(['f1', 'm2']);
    const steps = sceneFor(run, { at: 'town' })?.steps ?? [];
    expect(steps.flatMap(wordsOf).join(' ')).toContain(NOTES.find((n) => n.id === 'm2')!.who);
  });

  it('운영자의 쪽지에 먼저 답장했을 때만 첫 신고였다고 말한다', () => {
    const said = (replied: string[]): boolean => {
      const run = home(replied);
      return (sceneFor(run, { at: 'battle', id: 'void-confess' })?.steps ?? []).flatMap(wordsOf).some((w) => w.includes('처음 들어온 신고'));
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
    // 결말에는 할 일이 없고, 다음 날에는 처음부터 다시 간다
    expect(playthrough(cls, CHOICES[0]!).goals).toEqual([...want, '', '성문을 나가 성 밖 풀밭으로 간다']);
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
