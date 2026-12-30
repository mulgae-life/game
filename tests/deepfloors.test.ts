import { afterEach, describe, expect, it, vi } from 'vitest';
import sfx from '../public/assets/audio/sfx.json';
import { ATLAS, BACKDROP, DEEP_FX, LAND_FX, bossSheet, denSheets, mobSheet } from '../src/assets';
import { revive as restore } from '../src/app/storage';
import { enterCave, gatesOf, kingsFor, nextFloor, realign } from '../src/core/cave';
import { suggest } from '../src/core/party';
import { carve, posted } from '../src/core/deeds';
import { at, covered, flood, walkable, type Field, type MobGroup } from '../src/core/field';
import {
  PICK, caveOf, closeBattle, count, densAt, enter, flagged, floorOf, followPlans, goTown, knownRegions, landsHere, lossesTo, lowerFlag, madeRegions, met, native, newRun, nextLoop, openBattle, openDens, openRegions, pickLoot, regionOf, revive, tiredOf, type Run,
} from '../src/core/run';
import { markSeen, sceneFor } from '../src/core/story';
import type { BossId, ClassId, DenId, KingId, MobId, Pt, RegionId } from '../src/core/types';
import { rivalsOf } from '../src/core/yard';
import { CAVE, TIGERS, hallOf, tigerAt } from '../src/data/cave';
import { CLASS_IDS } from '../src/data/classes';
import { ALL_DENS, DEEP_DENS, denOf } from '../src/data/dens';
import { FEATS } from '../src/data/feats';
import { FLOORS, REGIONS, REGION_IDS, dwellers, firstFloor } from '../src/data/floors';
import { CHARMS } from '../src/data/gear';
import { BOSS_IDS, KING_IDS, MOBS, escortOf, facesOf, retinue } from '../src/data/mobs';
import { COMBOS, MOB_SKILLS, SKILLS } from '../src/data/skills';
import type { Trait } from '../src/data/traits';
import { CHAPTERS } from '../src/ui/guide';
import type { Block } from '../src/ui/guide/block';
import { regionNow } from '../src/ui/guideWindow';
import { featList } from '../src/ui/spotWindows';
import { COMBO_ACTS, FLAIR, QUIRKS, STATUS_ACTS, strikeOf } from '../src/view/battle/acts';
import { BEATEN, beatenLook } from '../src/view/looks';
import { copy, fight, outfit, squad, win } from './play';
import saves from './saves/2026-12-28.json';

describe('굴의 깊은 층', () => {
  /** 밖에서 만날 수 있는 왕 */
  const OUTER: KingId[] = KING_IDS.filter((id) => !native(id));

  /** 결말 이튿날, 밖의 왕을 모두 이긴 일행. 굴에는 아직 들어가지 않았다 */
  function digger(seed = 7, cls: ClassId = 'warrior'): Run {
    const run = outfit(squad(cls, 44, seed), 6);
    run.loop = 1;
    for (const k of OUTER) run.tally[`kill:${k}`] = 1;
    return run;
  }
  const homeAt = (run: Run, floor: number): RegionId => regionOf(enterCave(run, floor)).id;
  const guard = (run: Run): MobGroup => run.field.groups[0]!;
  /** 그 층의 호랑이까지 내려가 이긴다 */
  const past = (run: Run, floor: number): Run => {
    win(enterCave(run, floor), guard(run));
    return run;
  };
  const lose = (run: Run): void => {
    const b = openBattle(run, guard(run), false);
    b.over = 'lose';
    closeBattle(run, b, guard(run));
  };

  describe('나오는 층', () => {
    it('접어 둔 방은 31, 34, 37층에, 산군의 뜰은 41, 44, 47층에 나온다', () => {
      for (let seed = 1; seed <= 15; seed++) {
        const run = digger(seed);
        const homes = new Map(Array.from({ length: 50 }, (_, i) => [i + 1, homeAt(run, i + 1)]));
        const where = (id: RegionId): number[] => [...homes].filter(([floor, home]) => home === id && hallOf(floor) !== 'rest').map(([floor]) => floor);
        expect(where('foldroom')).toEqual([31, 34, 37, 40]);
        expect(where('tigeryard')).toEqual([41, 44, 47, 50]);
      }
    });

    it('51층부터는 두 사냥터가 다른 곳과 섞여 나온다. 제 주인이 기다리는 묶음에는 나오지 않는다', () => {
      const spots = new Map<RegionId, Set<number>>(DEEP_DENS.map((id) => [id, new Set()]));
      for (let seed = 1; seed <= 60; seed++) {
        const run = digger(seed);
        for (let floor = 51; floor <= 100; floor++) if (hallOf(floor) === 'roads') spots.get(homeAt(run, floor))?.add(floor);
      }
      for (const id of DEEP_DENS) {
        const floors = [...spots.get(id)!];
        const lairs = [90, 100].filter((floor) => tigerAt(floor) === REGIONS[id].boss);
        expect(lairs).toHaveLength(1);
        // 정해진 층이 아니라 아무 갈림길에나 나온다
        expect(new Set(floors.map((f) => f % CAVE.stretch)).size, id).toBe(8);
        expect(floors.filter((f) => f > lairs[0]! - CAVE.stretch && f < lairs[0]!), id).toEqual([]);
        expect(floors.length, id).toBeGreaterThan(15);
      }
    });

    it('두 사냥터의 몹은 그 묶음을 지난 뒤에 다른 사냥터의 무리에 끼기도 한다', () => {
      const guests = (from: number): Set<MobId> => {
        const seen = new Set<MobId>();
        for (let seed = 1; seed <= 40; seed++) {
          const run = digger(seed);
          for (let floor = from; floor < from + CAVE.stretch; floor++) {
            const home = homeAt(run, floor);
            for (const m of run.field.groups.filter((g) => !g.boss).flatMap((g) => g.mobs)) if (!dwellers(home).includes(m)) seen.add(m);
          }
        }
        return seen;
      };
      const [early, late] = [guests(31), guests(61)];
      expect([...early].filter(native)).toEqual([]);
      expect([...late].filter(native).length).toBeGreaterThan(0);
    });

    it('호랑이 다섯이 차례대로 기다리고, 60층부터 처음의 호랑이가 다시 나온다', () => {
      const five = ['flametiger', 'cursetiger', 'clocktiger', 'papertiger', 'sangun'];
      const run = digger();
      const waiting = Array.from({ length: 10 }, (_, i) => {
        enterCave(run, (i + 1) * 10);
        expect(run.field.groups).toHaveLength(1);
        expect(guard(run).boss).toBe(true);
        expect(REGIONS[regionOf(run).id].boss).toBe(guard(run).mobs[0]);
        return guard(run).mobs[0];
      });
      expect(waiting).toEqual([...five, ...five]);
    });

    it('종이 호랑이와 산군은 곁의 적 없이 혼자 기다린다', () => {
      for (const floor of [40, 50]) expect(guard(enterCave(digger(), floor)).mobs).toEqual([tigerAt(floor)]);
    });

    it('굴의 호랑이는 이겨 보았어도 길을 막고 서지 않는다', () => {
      const run = digger();
      for (const floor of [40, 50]) past(run, floor);
      expect(count(run, 'kill:papertiger')).toBe(1);
      expect(kingsFor(run).filter((id) => TIGERS.includes(id))).toEqual([]);
    });
  });

  describe('호랑이의 방', () => {
    const LAIRS = [10, 20, 30, 40, 50];
    /** 호랑이 다섯의 방을 씨앗을 바꿔 가며 짓는다 */
    function* rooms(): Generator<Run> {
      for (let seed = 1; seed <= 15; seed++) for (const floor of LAIRS) yield enterCave(digger(seed), floor);
    }
    const seatOf = (run: Run): Pt => run.field.props.find((p) => p.kind === regionOf(run).altar)!;
    const rope = (f: Field): Pt => f.props.find((p) => p.kind === 'rope0')!;
    /** 바로 옆까지 걸어갈 수 있는지. 무리가 선 칸은 지나지 못한다 */
    function near(f: Field, to: Pt): boolean {
      const shut = { ...f, block: [...f.block] };
      for (const g of f.groups) shut.block[at(f, g.x, g.y)] = 1;
      const d = flood(shut, f.start);
      return [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([x, y]) => (d[at(f, to.x + x!, to.y + y!)] ?? -1) >= 0);
    }

    it('들어선 자리에서 호랑이와 동아줄까지 걸어가고, 이기면 문까지 걸어간다', () => {
      for (const run of rooms()) {
        const { field: f } = run;
        const where = `${caveOf(run)}층`;
        expect(walkable(f, f.start.x, f.start.y), where).toBe(true);
        for (const p of [guard(run), rope(f)]) expect(near(f, p), where).toBe(true);
        expect(f.exit, where).toBeNull();
        win(run, guard(run));
        expect(flood(f, f.start)[at(f, f.exit!.x, f.exit!.y)], where).toBeGreaterThan(0);
        expect(near(f, rope(f)), where).toBe(true);
      }
    });

    it('제집과 소품이 문과 들어선 자리, 호랑이, 동아줄을 가리지 않는다', () => {
      for (const run of rooms()) {
        const { field: f } = run;
        const door = f.props.find((p) => p.kind.startsWith('maw'))!;
        for (const p of [door, f.start, guard(run), rope(f)]) expect(covered(f, p), `${caveOf(run)}층 ${p.x},${p.y}`).toBe(false);
      }
    });

    it('한 자리에 둘이 놓이지 않는다', () => {
      for (const run of rooms()) {
        const all = [...run.field.props, ...run.field.groups, run.field.start].map((p) => `${p.x},${p.y}`);
        expect(new Set(all).size, all.join(' ')).toBe(all.length);
      }
    });

    it('굴에만 사는 호랑이는 오른쪽에 제집을 두고, 다른 호랑이의 방에는 그 자리에 그 땅의 소품이 온다', () => {
      const spot = seatOf(enterCave(digger(), 40));
      expect(spot.x).toBeGreaterThan(guard(enterCave(digger(), 40)).x);
      for (const run of rooms()) {
        const region = regionOf(run);
        const there = run.field.props.filter((p) => p.x === spot.x && p.y === spot.y).map((p) => p.kind);
        expect(there, region.id).toHaveLength(1);
        expect(run.field.props.filter((p) => p.kind === region.altar), region.id).toHaveLength(region.deep ? 1 : 0);
        if (region.deep) expect(there).toEqual([region.altar]);
        else expect(region.props).toContain(there[0]);
      }
    });

    it('제집은 그림이 차지하는 폭만큼 막혀 뚫고 지나가지 못한다', () => {
      for (const floor of [40, 50]) {
        const run = enterCave(digger(), floor);
        const { x, y } = seatOf(run);
        const { side } = regionOf(run).seat!;
        expect(side).toBeGreaterThan(0);
        for (let i = x - side; i <= x + side; i++) if (i < run.field.w) expect(walkable(run.field, i, y), `${floor}층 ${i}`).toBe(false);
      }
    });

    it('방을 그리는 데 산군이 둔갑할 네 호랑이의 그림까지 든다', () => {
      const lands = landsHere(enterCave(digger(), 50));
      const faces = facesOf('sangun');
      expect(faces.slice(1)).toEqual(TIGERS.slice(0, 4));
      for (const id of faces) expect(lands.some((r) => REGIONS[r].boss === id), id).toBe(true);
      expect(landsHere(enterCave(digger(), 40))).toEqual(['foldroom']);
      // 이긴 뒤 그 자리에 앉아 말하는 동안에도 제 그림이 있다
      for (const floor of [40, 50]) expect(landsHere(past(digger(), floor)).map((r) => REGIONS[r].boss)).toContain(tigerAt(floor));
    });
  });

  describe('굴에서만 얻는 노리개', () => {
    it('종이 호랑이와 산군은 처음 이겼을 때 노리개를 하나씩 준다', () => {
      const run = digger();
      past(run, 40);
      expect(run.charms).toEqual(['pupbell']);
      expect(flagged(run, 'owe:pupbell')).toBe(true);
      expect(run.beaten).toEqual([]);
      past(run, 50);
      expect(run.charms).toEqual(['pupbell', 'tigerclaw']);
      expect(flagged(run, 'owe:tigerclaw')).toBe(true);
    });

    it('다시 이기거나 바퀴가 돌아도 노리개를 또 주지 않는다', () => {
      const run = digger();
      for (const floor of [40, 50]) past(run, floor);
      const had = [...run.charms];
      for (const id of had) lowerFlag(run, `owe:${id}`);
      nextLoop(run);
      for (const floor of [40, 50, 90, 100]) past(run, floor);
      expect(run.charms).toEqual(had);
      for (const id of had) expect(flagged(run, `owe:${id}`), id).toBe(false);
      expect([count(run, 'kill:papertiger'), count(run, 'kill:sangun')]).toEqual([3, 3]);
    });

    it('밖에도 있는 호랑이와 길을 막은 왕은 굴에서 이겨도 노리개를 주지 않는다', () => {
      const run = digger();
      for (const floor of [10, 20, 30, 60, 70, 80]) past(run, floor);
      enterCave(run, 32);
      win(run, { ...guard(run), mobs: ['bullfrog', ...escortOf('bullfrog')], boss: true });
      expect(run.charms).toEqual([]);
      expect(run.flags.filter((f) => f.startsWith('owe:'))).toEqual([PICK]);
      for (const id of OUTER) expect(count(run, `kill:${id}`), id).toBe(1);
    });

    it('끝까지 싸워 이겨도 산군 하나를 이긴 것으로 센다', () => {
      const run = digger();
      for (const h of run.party) h.level = 99;
      outfit(run, 6);
      enterCave(run, 50);
      const was = { ...run.tally };
      for (const h of run.party) Object.assign(h.weapon!, { atk: 90_000 });
      expect(fight(run, guard(run)).over).toBe('win');
      const more = Object.keys(run.tally).filter((k) => /^(kill|lose|meet):/.test(k) && run.tally[k] !== (was[k] ?? 0));
      expect(more.sort()).toEqual(['kill:sangun', 'meet:sangun']);
      expect(run.charms).toEqual(['tigerclaw']);
    });
  });

  describe('진 뒤에 앉아 말하기', () => {
    const heard = (run: Run): string | null => {
      const scene = sceneFor(run, { at: 'passed' });
      if (scene) markSeen(run, scene);
      return scene?.id ?? null;
    };

    it.each(['normal', 'story', 'spicy'] as const)('난이도 %s: 처음 이겼을 때만 나오고, 지거나 다시 이기면 나오지 않는다', (difficulty) => {
      for (const loop of [1, 2, 5]) for (const floor of [40, 50]) {
        const run = digger();
        Object.assign(run, { difficulty, loop });
        enterCave(run, floor);
        lose(run);
        revive(run);
        // 지고 나서 다시 붙어도 이긴 뒤의 장면은 남아 있다
        past(run, floor);
        expect(heard(run)).toBe(`cave-${floor}-passed`);
        expect(heard(run)).toBeNull();
        past(run, floor);
        expect(heard(run)).toBeNull();
        nextLoop(run);
        past(run, floor);
        expect(heard(run)).toBeNull();
        past(run, floor + 50);
        expect(heard(run)).toBeNull();
      }
    });

    it('들어설 때와 이겼을 때, 그 자리에 있는 사람과 호랑이만 말한다', () => {
      const faces = ATLAS.faces;
      for (const cls of CLASS_IDS) {
        const run = digger(3, cls);
        const played = (moment: 'floor' | 'passed') => {
          const { steps } = sceneFor(run, { at: moment })!;
          return steps.flatMap((s) => (s.t === 'say' ? [s] : []));
        };
        const listen = (moment: 'floor' | 'passed', tiger: BossId | null): void => {
          const said = played(moment);
          const here = [...run.party.slice(1).map((h) => h.cls), 'gm', ...(tiger ? [tiger] : [])];
          for (const s of said) {
            expect(here, `${cls} ${caveOf(run)}층 ${moment}`).toContain(s.who);
            if (s.mood) expect(faces[s.who], s.text).toContain(s.mood);
          }
          // 어느 직업으로 하든 일행 가운데 누군가는 대꾸한다
          expect(said.some((s) => (CLASS_IDS as string[]).includes(s.who)), `${cls} ${caveOf(run)}층 ${moment}`).toBe(true);
          if (!tiger) return;
          // 싸우기 전에는 첫 얼굴로, 진 뒤에는 다른 얼굴로 말한다
          const moods = said.filter((s) => s.who === tiger).map((s) => Math.max(0, faces[tiger]!.indexOf(s.mood ?? '')));
          expect(moods.length, `${caveOf(run)}층 ${moment}`).toBeGreaterThan(0);
          expect(new Set(moods), `${caveOf(run)}층 ${moment}`).toEqual(new Set([moment === 'floor' ? 0 : 1]));
        };
        for (const floor of [31, 41]) {
          enterCave(run, floor);
          listen('floor', null);
        }
        for (const floor of [40, 50]) {
          enterCave(run, floor);
          listen('floor', tigerAt(floor));
          win(run, guard(run));
          listen('passed', tigerAt(floor));
        }
      }
    });

    it('앉은 모습으로 적어 둔 줄이 그 왕의 그림에 있고, 서 있는 자세가 있다', () => {
      const pictures = import.meta.glob<string>('../public/assets/boss_*.png', { query: '?inline', import: 'default', eager: true });
      /** PNG의 머리에 적힌 폭 */
      const width = (sheet: string): number => {
        const head = atob(pictures[`../public/assets/${sheet}.png`]!.split(',')[1]!.slice(0, 32));
        return [16, 17, 18, 19].reduce((n, i) => n * 256 + head.charCodeAt(i), 0);
      };
      const list = Object.entries(BEATEN) as [BossId, number][];
      expect(list.length).toBeGreaterThan(5);
      for (const [id, row] of list) {
        const s = bossSheet(id);
        expect(s.rows[row]?.idle, id).toBeDefined();
        const { look, tall } = beatenLook(id);
        expect(look.sheet).toBe(s.sheet);
        expect(look.frame, id).toBe(row * (width(s.sheet) / s.fw) + s.rows[row]!.idle!);
        expect(tall, id).toBe(s.talls?.[row] ?? s.tall);
      }
    });

    it('굴에만 사는 호랑이는 지쳐 주저앉은 모습으로 앉는다', () => {
      for (const id of KING_IDS.filter(native)) {
        const { rows, talls } = bossSheet(id);
        const row = BEATEN[id]!;
        // 주저앉은 모습은 맨 끝 줄이고, 때리는 자세가 없다
        expect(row, id).toBe(rows.length - 1);
        expect(rows[row], id).not.toHaveProperty('strike');
        expect(talls![row], id).toBeLessThan(talls![0]!);
      }
    });

    it('적어 두지 않은 왕은 처음 모습으로 앉는다', () => {
      for (const id of [...BOSS_IDS, ...KING_IDS].filter((x) => !(x in BEATEN))) expect(beatenLook(id).look.frame, id).toBe(bossSheet(id).rows[0]!.idle ?? 0);
    });
  });

  describe('도감과 안내', () => {
    const flat = (blocks: Block[]): Block[] => blocks.flatMap((b) => [b, ...(b.kind === 'map' ? flat(b.beside) : [])]);
    /** 설명서를 모두 펴서 글과, 나란히 세운 몹을 모은다 */
    const book = (run: Run): Block[] => REGION_IDS.flatMap((region) => CHAPTERS.flatMap((c) => c.leaves.flatMap((l) => flat(l.fill({ run, inside: true, mouse: false, region }) ?? []))));
    const secrets = (id: DenId): string[] => {
      const { name, mobs, king, charm } = denOf(id);
      return [name, MOBS[king].name, ...(charm ? [CHARMS[charm].name] : []), ...Object.values(mobs).map((m) => m.name)];
    };
    const leaf = (run: Run, id: string): Block[] | null => CHAPTERS.find((c) => c.id === 'beast')!.leaves.find((l) => l.id === id)!.fill({ run, inside: true, mouse: false, region: 'void' });

    it('거기까지 내려가 본 사람에게만 두 사냥터가 보인다', () => {
      const run = digger();
      const seen = (floor: number): RegionId[] => {
        enterCave(run, floor);
        expect(madeRegions(run)).toEqual(knownRegions(run));
        return knownRegions(run).filter((id) => REGIONS[id].deep);
      };
      expect([1, 30, 31, 40, 41, 3].map(seen)).toEqual([[], [], ['foldroom'], ['foldroom'], DEEP_DENS, DEEP_DENS]);
    });

    it('닿기 전의 설명서에는 그곳의 이름도, 사는 몹도 나오지 않는다', () => {
      const run = digger();
      for (const [floor, hidden] of [[30, DEEP_DENS], [40, ['tigeryard']]] as [number, DenId[]][]) {
        enterCave(run, floor);
        const told = JSON.stringify(book(run));
        for (const id of hidden) {
          for (const word of secrets(id)) expect(told.includes(word), `${floor}층 ${word}`).toBe(false);
          for (const mob of [...dwellers(id), REGIONS[id].boss]) expect(told.includes(`"${mob}"`), `${floor}층 ${mob}`).toBe(false);
          expect(leaf(run, id)).toBeNull();
        }
      }
    });

    it('몹 장의 굴 쪽은 접어 둔 방에 닿으면 열리고, 그곳의 쪽으로 이어진다', () => {
      const run = digger();
      const doors = (floor: number): string[] | null => {
        enterCave(run, floor);
        return leaf(run, 'cave')?.flatMap((b) => (b.kind === 'crowd' ? [b.to] : [])) ?? null;
      };
      expect([30, 31, 41].map(doors)).toEqual([null, ['beast/foldroom'], ['beast/foldroom', 'beast/tigeryard']]);
      for (const id of DEEP_DENS) {
        const names = (): string[] => leaf(run, id)!.flatMap((b) => (b.kind === 'list' ? b.of.map((e) => e.name) : []));
        const { name } = MOBS[REGIONS[id].boss];
        expect(names()).not.toContain(name);
        enterCave(run, REGIONS[id].boss === 'sangun' ? 50 : 40);
        lose(run);
        expect(met(run, REGIONS[id].boss as MobId)).toBe(true);
        expect(names()).toContain(name);
      }
    });

    it('설명서의 노리개 쪽은 굴의 호랑이가 주는 것을 둘레의 사냥터의 것이라고 적지 않는다', () => {
      const run = digger();
      for (const floor of [40, 50]) past(run, floor);
      const page = CHAPTERS.find((c) => c.id === 'goods')!.leaves.find((l) => l.id === 'charm')!.fill({ run, inside: true, mouse: false, region: 'void' })!;
      const at = page.findIndex((b) => b.kind === 'list' && b.of.some((e) => e.name === CHARMS.pupbell.name));
      expect(at).toBeGreaterThan(0);
      const title = page.slice(0, at).findLast((b) => b.kind === 'head')!;
      expect(JSON.stringify(title)).not.toContain('둘레');
    });

    it('성문의 지도와 게시판에는 나오지 않는다', () => {
      const run = digger();
      for (const floor of [40, 50]) past(run, floor);
      goTown(run);
      run.reached = FLOORS.length - 1;
      const onMap: RegionId[] = [...openRegions(run), ...openDens(run), ...REGION_IDS.flatMap((land) => densAt(run, land))];
      expect(onMap.length).toBeGreaterThan(40);
      expect(onMap.filter((id) => REGIONS[id].deep)).toEqual([]);
      const board = posted(run, Infinity);
      expect(board.length).toBeGreaterThan(40);
      expect(board.filter((q) => DEEP_DENS.some((id) => dwellers(id).some((m) => q.need.key === `kill:${m}`)))).toEqual([]);
    });

    it('연습장에는 이긴 호랑이만 나온다', () => {
      const run = digger();
      const tigers = (): string[] => rivalsOf(run).map((r) => r.id).filter((id) => KING_IDS.some((k) => k === id && native(k)));
      enterCave(run, 40);
      lose(run);
      expect(tigers()).toEqual([]);
      past(run, 40);
      expect(tigers()).toEqual(['papertiger']);
      enterCave(run, 50);
      expect(tigers()).toEqual(['papertiger']);
      past(run, 50);
      expect(tigers()).toEqual(['papertiger', 'sangun']);
      const rival = rivalsOf(run).find((r) => r.id === 'papertiger')!;
      expect([rival.floor, rival.mobs]).toEqual(['foldroom1', ['papertiger']]);
    });

    it('밖의 사냥터를 모두 끝내고 굴의 호랑이까지 이겼으면, 마을에서 설명서가 굴의 사냥터를 펴지 않는다', () => {
      const run = digger();
      run.beaten = [...BOSS_IDS, ...OUTER];
      run.reached = FLOORS.length - 1;
      for (const floor of [40, 50]) past(run, floor);
      goTown(run);
      expect(DEEP_DENS).not.toContain(regionNow(run));
    });
  });

  describe('비석의 기록', () => {
    afterEach(() => void vi.unstubAllGlobals());
    const fresh = (run: Run): string[] => carve(run).filter((id) => id.startsWith('cave'));

    it('40층의 호랑이와 50층의 호랑이를 이겨야 하나씩 새겨진다', () => {
      const run = digger();
      for (const [floor, want] of [[30, ['cave10', 'cave30']], [40, ['cave40']], [50, ['cave50']], [60, []]] as [number, string[]][]) {
        enterCave(run, floor);
        expect(fresh(run), `${floor}층에 들어섬`).toEqual([]);
        lose(run);
        expect(fresh(run), `${floor}층에서 짐`).toEqual([]);
        past(run, floor);
        expect(fresh(run), `${floor}층을 이김`).toEqual(want);
      }
      const names = FEATS.filter((f) => ['cave40', 'cave50'].includes(f.id)).map((f) => f.name);
      expect(names).toEqual(['하룻강아지 범 무서운 줄 모른다', '지워진 것은 없다']);
    });

    it('굴의 기록은 새기기 전까지 이름을 흘리지 않는다', () => {
      // 비석의 줄은 DOM으로 짓는다. 글만 모으는 흉내를 끼운다
      const make = () => {
        const texts: unknown[] = [];
        return {
          style: { setProperty: () => undefined }, dataset: {}, offsetHeight: 0, setAttribute: () => undefined, remove: () => undefined,
          append: (...list: unknown[]) => void texts.push(...list),
          get textContent(): string {
            return texts.map((t) => (typeof t === 'object' && t !== null && 'textContent' in t ? String(t.textContent) : String(t))).join(' ');
          },
          set textContent(text: string) {
            texts.splice(0, texts.length, text);
          },
        };
      };
      vi.stubGlobal('__STAMPS__', {});
      vi.stubGlobal('document', { createElement: make, body: make() });
      const stone = featList(newRun('mage', 3)).textContent!;
      const told = (id: string): boolean => stone.includes(FEATS.find((f) => f.id === id)!.name);
      expect(told('first')).toBe(true);
      expect(FEATS.filter((f) => f.id.startsWith('cave') && told(f.id)).map((f) => f.name)).toEqual([]);
    });
  });

  describe('옛 저장본', () => {
    const NAMES = ['굴 40층의 호랑이 앞', '굴 40층의 호랑이를 이긴 뒤', '굴 33층의 갈림길', '굴 25층의 쉬는 곳'] as const;
    const read = (name: (typeof NAMES)[number]): Run => restore(copy(saves[name] as unknown as Run))!;
    /** 게임이 저장본을 여는 차례 */
    const open = (name: (typeof NAMES)[number]): Run => {
      const run = read(name);
      realign(run);
      followPlans(run);
      return run;
    };

    it('40층에서 옛 호랑이를 만나고 있던 판은 종이 호랑이 앞에서 이어진다', () => {
      expect(guard(read(NAMES[0])).mobs[0]).toBe('flametiger');
      const run = open(NAMES[0]);
      expect([caveOf(run), regionOf(run).id, run.field.groups.map((g) => g.mobs)]).toEqual([40, 'foldroom', [['papertiger']]]);
      expect(run.pos).toEqual(run.field.start);
      expect(sceneFor(run, { at: 'floor' })?.id).toBe('cave-40');
      win(run, guard(run));
      expect(run.charms).toContain('pupbell');
      expect(sceneFor(run, { at: 'passed' })?.id).toBe('cave-40-passed');
      expect(nextFloor(run)).toBe(41);
    });

    it('옛 호랑이의 보물을 고르지 않은 판은 고른 뒤에 종이 호랑이와 싸우고, 보물을 다시 고른다', () => {
      const was = read(NAMES[1]);
      const run = open(NAMES[1]);
      expect(flagged(run, PICK)).toBe(true);
      expect(run.loot).toEqual(was.loot);
      // 손수 고르지 않은 동료의 기술만 지금 권하는 짜임을 따른다
      const kept = was.party.map((h) => (h.uid === 'me' || h.picked ? h : { ...h, slots: suggest(h.cls, h.level, was.flags) }));
      expect([run.party, run.coins, run.bag, run.charms]).toEqual([kept, was.coins, was.bag, was.charms]);
      // 문이 닫혀 있어, 이긴 뒤의 장면이 싸우기도 전에 나오지 않는다
      expect(run.field.exit).toBeNull();
      const want = run.loot[1]!;
      pickLoot(run, 1);
      expect(flagged(run, PICK)).toBe(false);
      expect([...run.loot, ...run.party.flatMap((h) => [h.weapon, h.armor])]).toContainEqual(want);
      run.loot = [];
      expect(sceneFor(run, { at: 'floor' })?.id).toBe('cave-40');
      win(run, guard(run));
      expect(run.loot).toHaveLength(CAVE.picks);
      expect(flagged(run, PICK)).toBe(true);
      expect(run.charms).toContain('pupbell');
      expect([nextFloor(run), gatesOf(run).at(-1)]).toEqual([41, 41]);
    });

    it('옛 40층의 호랑이를 이긴 것만으로는 종이 호랑이의 기록이 새겨지지 않는다', () => {
      const run = open(NAMES[1]);
      expect(carve(run)).not.toContain('cave40');
      win(run, guard(run));
      expect(carve(run)).toContain('cave40');
    });

    it('옛 40층의 호랑이를 이겼어도, 아직 못 이긴 종이 호랑이는 거듭 지면 지친다', () => {
      const run = open(NAMES[1]);
      expect(tiredOf(run, 'papertiger')).toBe(0);
      lose(run);
      expect(lossesTo(run, 'papertiger')).toBe(1);
      expect(tiredOf(run, 'papertiger')).toBeGreaterThan(0);
    });

    it('33층의 갈림길은 지금의 차례로 새로 짓고, 이어서 내려가면 34층에 접어 둔 방이 나온다', () => {
      const was = read(NAMES[2]);
      const run = open(NAMES[2]);
      expect(caveOf(run)).toBe(33);
      expect(run.field.groups).toHaveLength(3);
      expect([run.party.map((h) => h.uid), run.coins, run.bag, run.charms, run.flags]).toEqual([was.party.map((h) => h.uid), was.coins, was.bag, was.charms, was.flags]);
      const again = copy(run);
      realign(again);
      expect(again).toEqual(run);
      expect(homeAt(run, 34)).toBe('foldroom');
    });

    it('차례가 그대로인 25층은 건드리지 않는다', () => {
      const run = read(NAMES[3]);
      realign(run);
      expect(run).toEqual(saves[NAMES[3]]);
    });

    it.each(NAMES)('%s: 다음 묶음의 끝까지 이어서 내려간다', (name) => {
      const run = open(name);
      for (let floor = caveOf(run); floor <= 51; floor = nextFloor(run)) {
        if (caveOf(run) !== floor) enterCave(run, floor);
        if (run.field.groups.length > 0) win(run, run.field.groups.at(-1)!);
        if (flagged(run, PICK)) pickLoot(run, 0);
        run.loot = [];
        expect(run.field.exit, `${floor}층`).not.toBeNull();
        expect(restore(copy(run)), `${floor}층`).toEqual(run);
      }
      expect(run.charms).toEqual(expect.arrayContaining(['pupbell', 'tigerclaw']));
    });
  });

  describe('새 판의 저장', () => {
    it('깊은 층에서 저장하고 되살려도 그대로다', () => {
      const moments: [number, boolean][] = [[31, false], [33, true], [35, false], [40, false], [40, true], [41, false], [50, false], [50, true], [57, false], [90, true]];
      for (const seed of [1, 5, 9]) for (const [floor, won] of moments) {
        const run = enterCave(digger(seed), floor);
        if (won) win(run, guard(run));
        const back = restore(copy(run))!;
        realign(back);
        expect(back, `${floor}층`).toEqual(run);
        expect(floorOf(back).region).toBe(regionOf(run).id);
      }
    });

    it('굴 밖에서 저장한 판은 새로 짓지 않는다', () => {
      const run = past(digger(), 40);
      for (const out of [enter(copy(run), firstFloor('meadow')), goTown(copy(run))]) {
        const back = copy(out);
        realign(back);
        expect(back).toEqual(out);
      }
    });

    it('이긴 뒤 고르기 전에 껐어도 앉아 말하는 장면과 보물이 남아 있다', () => {
      const run = past(digger(), 50);
      const back = restore(copy(run))!;
      realign(back);
      expect(back.field.exit).not.toBeNull();
      expect(sceneFor(back, { at: 'passed' })?.id).toBe('cave-50-passed');
      expect([flagged(back, PICK), flagged(back, 'owe:tigerclaw'), back.loot.length]).toEqual([true, true, CAVE.picks]);
    });
  });

  describe('그림과 소리', () => {
    const FILES = Object.keys(import.meta.glob('../public/assets/*.png')).map((path) => path.split('/').at(-1)!.replace('.png', ''));
    /** 이 왕이나 몹의 연출이 트는 그림 */
    const flair = (id: MobId): (string | undefined)[] => {
      const f = FLAIR[id];
      if (!f) return [];
      const forms = [0, 1, 2, 3, 4, 5];
      const changes = f.change ? forms.flatMap((a) => forms.flatMap((c) => (a === c ? [] : [f.change!(a, c).fx]))) : [];
      return [f.spark, f.last, f.emerge, f.trace, f.wards, f.drums, f.dials?.up?.fx, f.dials?.down?.fx, ...(f.pops ?? []), ...changes];
    };
    const sheetsOf = (names: (string | undefined)[]): string[] => [...new Set(names.flatMap((n) => (n ? [ATLAS.fx[n]!.sheet] : [])))];
    /** 한 땅이나 굴의 깊은 곳에서만 받는 효과 그림 */
    const LATE: string[] = [...Object.values(LAND_FX), DEEP_FX];
    const quirk = ({ trait }: { trait?: Trait }): string | undefined => trait && QUIRKS[trait.id]?.fx;
    const usedIn = (id: DenId): string[] => sheetsOf([
      ...[...dwellers(id), ...retinue(REGIONS[id].boss), REGIONS[id].boss].flatMap((m) => [strikeOf(m, undefined).fx, quirk(MOBS[m]), ...flair(m)]),
      ...Object.values(denOf(id).skills).map((s) => s.fx),
    ]);

    it('두 사냥터의 그림은 들어설 때 받는 것에 모두 있고, 파일이 있다', () => {
      for (const id of DEEP_DENS) {
        const named = [...Object.entries(ATLAS.tiles), ...Object.entries(ATLAS.props)].flatMap(([name, r]) => (name.startsWith(`${id}_`) ? [r.sheet] : []));
        const { king, mobs } = denOf(id);
        const needs = [...named, ...(Object.keys(mobs) as MobId[]).map((m) => mobSheet(m).sheet), bossSheet(king).sheet, BACKDROP[id], DEEP_FX];
        expect([...new Set(needs)].sort(), id).toEqual([...denSheets(id)].sort());
        for (const sheet of [...denSheets(id), `face_${king}`]) expect(FILES, id).toContain(sheet);
      }
    });

    it('두 사냥터의 몹과 호랑이는 다른 땅에서만 받는 효과를 부르지 않는다', () => {
      for (const id of DEEP_DENS) expect(usedIn(id).filter((sheet) => LATE.includes(sheet)), id).toEqual([DEEP_FX]);
    });

    it('굴 전용 효과를 다른 곳의 몹이나 사람의 기술이 부르지 않는다', () => {
      for (const id of ALL_DENS.filter((x) => !denOf(x).deep)) expect(usedIn(id), id).not.toContain(DEEP_FX);
      const local = new Set(DEEP_DENS.flatMap((id) => Object.keys(denOf(id).skills)));
      const common = [
        ...Object.values(SKILLS).map((s) => s.fx), ...Object.keys(COMBOS).flatMap((c) => COMBO_ACTS[c as keyof typeof COMBO_ACTS].fx), ...CLASS_IDS.map((c) => strikeOf(undefined, c).fx),
        ...Object.entries(MOB_SKILLS).flatMap(([id, s]) => (local.has(id) ? [] : [s.fx])), ...BOSS_IDS.flatMap(flair),
        ...Object.values(STATUS_ACTS).map((a) => a.fx),
      ].filter((n) => typeof n === 'string' && n !== '');
      expect(sheetsOf(common)).not.toContain(DEEP_FX);
    });

    it('새로 만든 소리가 모두 소리표에 있다', () => {
      for (const name of ['crumple', 'bark', 'cupcall', 'sweep']) expect(sfx, name).toHaveProperty(name);
    });
  });

  describe('두 사냥터의 자료', () => {
    it.each(DEEP_DENS)('%s: 몹이 모두 나오고, 무리는 약한 것부터 적혀 있다', (id) => {
      const { mobs, king, lord, floor, skills } = denOf(id);
      expect(new Set([...floor.groups.flat(), ...retinue(king)])).toEqual(new Set(Object.keys(mobs)));
      const power = (g: MobId[]): number => g.reduce((n, m) => n + MOBS[m].exp, 0);
      const mean = (list: MobId[][]): number => list.reduce((n, g) => n + power(g), 0) / list.length;
      const half = Math.ceil(floor.groups.length / 2);
      expect(mean(floor.groups.slice(0, half))).toBeLessThan(mean(floor.groups.slice(half)));
      const words = JSON.stringify([mobs, lord]);
      expect(Object.keys(skills).filter((s) => !words.includes(`"${s}"`))).toEqual([]);
      expect(MOBS[king].level).toBeGreaterThanOrEqual(Math.max(...Object.values(mobs).map((m) => m.level)));
    });
  });
});
