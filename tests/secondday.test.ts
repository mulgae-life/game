import { describe, expect, it } from 'vitest';
import { isRun, revive } from '../src/app/storage';
import { living } from '../src/core/battle';
import { accept, carve, fulfilled, posted } from '../src/core/deeds';
import { adviseOf, canRise } from '../src/core/market';
import { densAt, enter, flagged, goTown, knownRegions, leader, loopIn, madeRegions, newRun, nextLoop, openBattle, openDens, raiseFlag, tally, type Run } from '../src/core/run';
import { markSeen, sceneFor } from '../src/core/story';
import { openYard, rivalsOf } from '../src/core/yard';
import type { Battle, BossId } from '../src/core/types';
import { CLASS_IDS } from '../src/data/classes';
import { DEN_IDS, denOf } from '../src/data/dens';
import { DIFFICULTIES } from '../src/data/difficulty';
import { densIn, dwellers, firstFloor, FLOORS, REGION_IDS, REGIONS } from '../src/data/floors';
import { BOSS_IDS, KING_IDS, LOOP_LEVELS, MOBS, loopLord } from '../src/data/mobs';
import { GM_NOTE } from '../src/data/story/notes';
import { DAY2, UPDATE } from '../src/data/story/village';
import { CHAPTERS } from '../src/ui/guide';
import { foe, foes, stage } from './kit';
import { copy, squad, win } from './play';

// 결말 뒤 이틀째부터 생기는 사냥터

describe('이틀째부터 생기는 곳', () => {
  const NEW = DEN_IDS.filter((id) => denOf(id).since !== undefined && !denOf(id).ring);
  const OLD = DEN_IDS.filter((id) => denOf(id).since === undefined);
  const ALL = DEN_IDS.filter((id) => !denOf(id).ring);
  /** 주인과 왕을 모두 이긴 첫날의 판 */
  const veteran = (): Run => Object.assign(squad('warrior', 25), { reached: FLOORS.length - 1, beaten: [...BOSS_IDS, ...OLD.map((id): BossId => denOf(id).king)] });
  /** 바퀴를 이만큼 돈 판 */
  const day = (loops: number, run = veteran()): Run => {
    for (let i = 0; i < loops; i++) nextLoop(run);
    return run;
  };
  /** 마을에 들어섰을 때 이어서 나오는 장면 */
  const town = (run: Run): string[] => {
    const ids: string[] = [];
    for (let s = sceneFor(run, { at: 'town' }); s && ids.length < 20; s = sceneFor(run, { at: 'town' })) {
      ids.push(s.id);
      markSeen(run, s);
    }
    return ids;
  };

  it('하늘문 둘레의 일곱 곳이 모두 둘째 바퀴에 생긴다', () => {
    expect(NEW).toEqual(['blankfield', 'scrapyard', 'dinovale', 'snowfield', 'dunes', 'cloudsea', 'testroom']);
    expect(NEW).toEqual(densIn('void'));
    expect(NEW.map((id) => REGIONS[id].since)).toEqual(NEW.map(() => 1));
  });

  it('첫 바퀴에는 하늘문의 주인을 이겨도 열리지 않고, 있는 줄도 모른다', () => {
    for (const run of [newRun('mage', 3), veteran()]) {
      for (const list of [openDens(run), knownRegions(run), madeRegions(run), densAt(run, 'void')]) expect(list.filter((id) => (NEW as string[]).includes(id))).toEqual([]);
    }
    expect([densAt(null, 'void'), madeRegions(null)]).toEqual([[], [...REGION_IDS, ...OLD]]);
    // 다른 곁 사냥터는 이겼으니 모두 열려 있다
    expect(openDens(veteran())).toEqual(OLD);
  });

  it('첫 바퀴의 설명서에는 이름이 나오지 않고, 이틀째에는 나온다', () => {
    const book = (run: Run): string => JSON.stringify(CHAPTERS.flatMap((c) => c.leaves.map((l) => l.fill({ run, inside: true, mouse: false, region: 'void' }))));
    const names = NEW.flatMap((id) => [REGIONS[id].name, MOBS[denOf(id).king].name]);
    const [first, second] = [book(veteran()), book(day(1))];
    expect(names.filter((n) => first.includes(n))).toEqual([]);
    expect(NEW.filter((id) => !second.includes(REGIONS[id].name))).toEqual([]);
  });

  it('둘째 바퀴 첫날부터 주인을 이기지 않아도 모두 열려 있고, 그 뒤로도 닫히지 않는다', () => {
    for (const loops of [1, 2, 3]) {
      const run = day(loops);
      expect([run.beaten, openDens(run), densAt(run, 'void')], `${loops + 1}일째`).toEqual([[], ALL, NEW]);
      run.beaten = ['bulgasari'];
      expect(openDens(run)).toEqual(ALL);
    }
  });

  it('이긴 왕은 다음 바퀴에 다시 나온다', () => {
    const run = day(1);
    const kings = (): boolean => enter(run, firstFloor('testroom')).field.groups.some((g) => g.mobs.includes('finalking'));
    expect(kings()).toBe(true);
    win(run, run.field.groups.find((g) => g.boss)!);
    expect([run.beaten, run.charms.includes('patchnote'), kings()]).toEqual([['finalking'], true, false]);
    nextLoop(run);
    expect(kings()).toBe(true);
  });

  it('둘째 바퀴의 레벨은 자료에 적힌 대로고, 그 뒤로 한 바퀴만큼씩만 오른다', () => {
    for (const loops of [1, 2, 3]) {
      const run = day(loops);
      for (const id of NEW) {
        const up = (loops - 1) * LOOP_LEVELS;
        expect([loopIn(run, id), adviseOf(run, id)], id).toEqual([loops - 1, denOf(id).advise + up]);
        for (const g of enter(run, firstFloor(id)).field.groups) for (const u of living(openBattle(run, g, false), 'enemy')) expect(u.level, `${loops + 1}일째 ${u.name}`).toBe(MOBS[u.mob!].level + up);
      }
      // 처음부터 있던 곳은 지난 바퀴 수만큼 오른다
      const [g] = enter(run, firstFloor('beehill')).field.groups;
      const [u] = foes(openBattle(run, g!, false));
      expect(u!.level).toBe(MOBS[u!.mob!].level + loops * LOOP_LEVELS);
    }
  });

  it('둘째 바퀴의 왕은 자료에 적힌 값에 그날의 배수만 붙고, 셋째 바퀴에는 다른 왕이 한 바퀴 돈 만큼 세진다', () => {
    const might = (loops: number): number[] => {
      const run = day(loops);
      enter(run, firstFloor('testroom'));
      const u = foe(openBattle(run, run.field.groups.find((g) => g.boss)!, false));
      return [u.maxHp, u.atk, u.def, u.spd];
    };
    const alone = (loop: number): number[] => {
      const u = foe(stage({ heroes: ['warrior'], mobs: ['finalking'], boss: 'finalking', more: { loop } }));
      return [u.maxHp, u.atk, u.def, u.spd];
    };
    const { hp, atk, def, spd } = MOBS.finalking;
    const hard = DIFFICULTIES.normal;
    const day2 = loopLord('finalking', 0);
    expect(might(1)).toEqual([Math.round(hp * hard.hp * day2.hp), Math.round(atk * hard.atk * day2.atk), def, spd]);
    expect([might(2), might(3)]).toEqual([alone(1), alone(2)]);
  });

  it('결말 뒤의 배수는 주인과 왕에게만 붙고, 바퀴가 더 돌아도 쌓이지 않는다', () => {
    const none = { hp: 1, atk: 1 };
    // 이야기에서 만나는 주인과 왕은 첫 바퀴에 그대로다
    for (const id of ['tusk', 'bulgasari', 'beequeen'] as const) {
      expect(loopLord(id, 0), id).toEqual(none);
      expect(loopLord(id, 1).atk, id).toBeGreaterThan(1);
    }
    for (const id of KING_IDS) {
      expect(loopLord(id, 5), id).toEqual(loopLord(id, 1));
      expect(loopLord(id, 1).atk, id).toBeGreaterThanOrEqual(1);
    }
    // 결말 뒤에 생기는 왕은 처음 만나는 날부터 붙되, 다음 날보다는 덜 붙는다
    for (const id of [...NEW.map((d) => denOf(d).king), 'moonhare'] as const) {
      expect(loopLord(id, 0).hp, id).toBeGreaterThan(1);
      expect(loopLord(id, 0).atk, id).toBeGreaterThanOrEqual(1);
      const next = loopLord(id, 1).atk;
      if (next > 1) expect(loopLord(id, 0).atk, id).toBeLessThan(next);
      else expect(loopLord(id, 0).atk, id).toBe(next);
    }
    for (const id of ['rat', 'clawdino'] as const) expect(loopLord(id, 3), id).toEqual(none);
  });

  it('호랑이굴의 왕에게는 굴이 정한 세기만 붙는다', () => {
    const at = (deep?: Battle['deep']): number => foe(stage({ heroes: ['warrior'], mobs: ['finalking'], boss: 'finalking', more: deep ? { deep } : {} })).maxHp;
    const { level, hp } = MOBS.finalking;
    expect(at({ level, might: { pack: { hp: 1, atk: 1 }, boss: { hp: 1, atk: 1 } } })).toBe(Math.round(hp * DIFFICULTIES.normal.hp));
    expect(at()).toBeGreaterThan(Math.round(hp * DIFFICULTIES.normal.hp));
  });

  it('연습장과 설명서도 둘째 바퀴를 첫 바퀴로 센다', () => {
    for (const loops of [1, 2]) {
      const run = day(loops);
      for (const id of NEW) for (const mob of [denOf(id).king, ...dwellers(id)]) run.tally[`kill:${mob}`] = 1;
      const page = (chapter: string, leaf: string): string => JSON.stringify(CHAPTERS.find((c) => c.id === chapter)!.leaves.find((l) => l.id === leaf)!.fill({ run, inside: true, mouse: false, region: 'void' }));
      for (const id of NEW) {
        const { king } = denOf(id);
        expect(openYard(run, rivalsOf(run).find((r) => r.id === king)!, 1).loop, king).toBe(loops - 1);
        for (const mob of [king, ...dwellers(id)]) expect(page('beast', id), mob).toContain(`"${MOBS[mob].level + (loops - 1) * LOOP_LEVELS}레벨, `);
      }
    }
  });

  it('노리개의 쪽은 생겨 있는 사냥터까지만 센다', () => {
    const [first, second] = [veteran(), day(1)].map((run) => {
      run.beaten = [...BOSS_IDS];
      return JSON.stringify(CHAPTERS.flatMap((c) => c.leaves).find((l) => l.id === 'charm')!.fill({ run, inside: true, mouse: false, region: 'void' }));
    });
    expect([first!.includes('아직 가 보지 못한 곳'), second!.includes('아직 가 보지 못한 곳')]).toEqual([false, false]);
  });

  describe('업데이트 장면', () => {
    it('이틀째 아침 장면에 이어 한 번만 나온다', () => {
      for (const hero of CLASS_IDS) {
        const run = day(1, Object.assign(squad(hero, 25), { beaten: [...BOSS_IDS] }));
        expect(town(run)).toEqual(['day2', 'update']);
        expect(town(goTown(run))).toEqual([]);
        nextLoop(run);
        expect(town(run)).toEqual([]);
      }
    });

    it('첫 바퀴에는 주인을 몇이나 이겼든 나오지 않는다', () => {
      const run = squad('rogue', 20);
      for (let n = 0; n <= BOSS_IDS.length; n++) {
        run.beaten = BOSS_IDS.slice(0, n);
        const ids = town(run);
        expect([ids.includes('update'), ids.includes('day2')], `${n}명`).toEqual([false, false]);
      }
    });

    it('누가 주인공이든 대본이 빠지지 않고, 그 자리에 있는 사람만 말한다', () => {
      for (const hero of CLASS_IDS) {
        const run = day(1, squad(hero, 25));
        // 서기의 쪽지에 답장해야 나오는 줄까지 센다
        run.replied.push(GM_NOTE);
        const steps = [DAY2, UPDATE].map((want) => {
          const s = sceneFor(run, { at: 'town' })!;
          markSeen(run, s);
          expect(s.steps, `${hero} ${s.id}`).toHaveLength(want.length);
          return s.steps;
        });
        for (const s of steps.flat()) if (s.t === 'say') expect(s.who).not.toBe(hero);
      }
    });

    it('두 장면 사이에 저장하고 되살려도 이어서 한 번만 나온다', () => {
      const run = day(1);
      markSeen(run, sceneFor(run, { at: 'town' })!);
      const back = revive(copy(run))!;
      expect(town(back)).toEqual(['update']);
      expect(flagged(back, 'scene:update')).toBe(true);
      const again = revive(copy(back))!;
      expect([isRun(copy(again)), town(again), openDens(again)]).toEqual([true, [], ALL]);
    });

    const FILES = import.meta.glob<Record<string, Run>>('./saves/*.json', { eager: true, import: 'default' });
    const SAVES = Object.entries(FILES).flatMap(([file, runs]) => Object.entries(runs).map(([name, run]) => [`${file.split('/').at(-1)} ${name}`, run] as const));

    it.each(SAVES)('%s: 이틀째를 이미 지난 옛 판에서도 마을에 돌아오면 한 번 나온다', (_, saved) => {
      const open = (run: Run): Run => revive(copy(run))!;
      for (const loops of [1, 2, 4]) {
        // 이 장면이 생기기 전에 이틀째 아침을 보고 그만둔 판이다
        const old = Object.assign(open(saved), { loop: loops, beaten: [], reached: 0 });
        raiseFlag(old, 'scene:day2');
        const run = goTown(open(old));
        // 앞의 두 번을 승급한 주인공에게는 한 번 더 승급하라는 소식이 이어진다
        const news = ['update', ...(canRise(run, leader(run)) ? ['rise'] : [])];
        expect([town(run), town(open(run)), openDens(run)], `${loops + 1}일째`).toEqual([news, [], ALL]);
      }
    });
  });

  it('부탁은 첫 바퀴의 게시판에 붙지 않고, 이틀째부터 붙어 끝낼 수 있다', () => {
    const run = veteran();
    // 첫 바퀴의 게시판은 가장 멀리 열린 땅의 순서까지만 붙인다
    const pleas = (tier: number): string[] => posted(run, tier).map((q) => q.id).filter((id) => (NEW as string[]).includes(id));
    expect(pleas(REGIONS.void.tier)).toEqual([]);
    nextLoop(run);
    expect(pleas(REGION_IDS.length).sort()).toEqual([...NEW].sort());
    const { plea } = denOf('testroom');
    expect([accept(run, 'testroom'), fulfilled(run, 'testroom')]).toEqual([true, false]);
    tally(run, `kill:${plea!.mob}`, plea!.n);
    expect(fulfilled(run, 'testroom')).toBe(true);
  });

  it('일곱 왕을 모두 이겨야 기록이 새겨진다', () => {
    const run = day(1);
    for (const id of NEW) {
      expect(carve(run)).not.toContain('updatekings');
      enter(run, firstFloor(id));
      win(run, run.field.groups.find((g) => g.boss)!);
    }
    expect(carve(run)).toContain('updatekings');
    expect(carve(run)).not.toContain('updatekings');
  });
});
