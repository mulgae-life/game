import { describe, expect, it } from 'vitest';
import { isRun, revive } from '../src/app/storage';
import { resolveRound } from '../src/core/battle';
import { enterCave, kingsFor, realign } from '../src/core/cave';
import { accept, carve, finish, fulfilled, posted } from '../src/core/deeds';
import { adviseOf, rankUp, rise, takeWay } from '../src/core/market';
import { artsOf, heroUnit, lastArt, makeHero, rankOf, spiritFlag, wayFlag, type Way } from '../src/core/party';
import { WALL } from '../src/core/craft';
import { caveOf, closeBattle, count, densAt, enter, flagged, floorOf, goTown, joinMate, knownRegions, leader, lowerFlag, madeRegions, newRun, nextLoop, openBattle, openDens, raiseFlag, ringAt, spiritFrom, takeBuild, tally, type Run } from '../src/core/run';
import { errandOf, goalOf, markSeen, sceneFor } from '../src/core/story';
import type { ClassId, DenId, KingId, MobId, Rank, SpiritId } from '../src/core/types';
import { openYard, rivalsOf } from '../src/core/yard';
import { BESTIARY } from '../src/data/bestiary';
import { CAVE } from '../src/data/cave';
import { CLASS_IDS, SPIRITS, SPIRIT_IDS } from '../src/data/classes';
import { DEEP_DENS, DEN_IDS, RINGS, denOf, ringDens } from '../src/data/dens';
import { FEATS } from '../src/data/feats';
import { ALL_FLOORS, FLOORS, REGIONS, REGION_IDS, densIn, dwellers, firstFloor } from '../src/data/floors';
import { ITEM_IDS } from '../src/data/items';
import { BOSS_IDS, LOOP_LEVELS, MOBS, escortOf } from '../src/data/mobs';
import { QUESTS, questOf } from '../src/data/quests';
import { CHAPTERS } from '../src/ui/guide';
import { folkOf } from '../src/ui/guide/beasts';
import { heroVital, unitVital } from '../src/ui/PartyBar';
import { foe, foes, frail, quick } from './kit';
import { autoAll, copy, fight, outfit, squad, win } from './play';

describe('열두 띠의 문', () => {
  /** 열리는 차례대로 */
  const COURTS = ringDens('zodiac');
  const godOf = (id: DenId): KingId => denOf(id).king;
  const lordHere = (run: Run) => run.field.groups.find((g) => g.boss)!;
  const beat = (run: Run, id: DenId): void => win(enter(run, firstFloor(id)), lordHere(run));
  /** 이야기를 마치고 몇 바퀴째를 도는 네 사람. 그림방 왕은 아직 이기지 못했다 */
  function dawned(loop = 1): Run {
    const run = squad('warrior', 36);
    run.loop = loop;
    return goTown(run);
  }
  /** 이 수만큼 신을 이긴 판 */
  function stamped(gods = 0, loop = 1): Run {
    const run = dawned(loop);
    beat(run, 'testroom');
    COURTS.slice(0, gods).forEach((id) => beat(run, id));
    return goTown(run);
  }
  /** 마을에서 이어서 나오는 장면을 모두 본다 */
  function hear(run: Run): string[] {
    const seen: string[] = [];
    for (let s = sceneFor(run, { at: 'town' }); s; s = sceneFor(run, { at: 'town' })) {
      seen.push(s.id);
      markSeen(run, s);
    }
    return seen;
  }
  const spiritsIn = (run: Run): SpiritId[] => SPIRIT_IDS.filter((id) => flagged(run, spiritFlag(id)));
  const owed = (run: Run): SpiritId[] => SPIRIT_IDS.filter((id) => flagged(run, `owe:${id}`));

  describe('열리는 때', () => {
    it('용부터 토끼까지의 마당이 차례대로 있고 층 번호는 앞서 있던 곳의 뒤에 붙는다', () => {
      expect(COURTS).toEqual(['kitehill', 'longporch', 'yutfield', 'yarnyard', 'trickfair', 'roostyard', 'ballalley', 'fortuneyard', 'dashlane', 'bellhill', 'ricepass', 'moonmill']);
      expect(COURTS.map(godOf)).toEqual(['kitedragon', 'riddlesnake', 'yuthorse', 'yarnsheep', 'rpsmonkey', 'dawncock', 'balldog', 'lotpig', 'dashrat', 'deafox', 'tolltiger', 'moonhare']);
      const ids = ALL_FLOORS.map((f) => f.id);
      const last = ids.indexOf('tigeryard1') + 1;
      expect(ids.slice(last, last + COURTS.length)).toEqual(COURTS.map((id) => `${id}1`));
    });

    it('첫 바퀴에는 그림방 왕을 이긴 기록이 있어도 열리지 않는다', () => {
      const run = squad('warrior', 26);
      tally(run, 'kill:finalking');
      expect([ringAt(run, 'zodiac'), ringAt(null, 'zodiac')]).toEqual([[], []]);
      expect([...openDens(run), ...madeRegions(run), ...madeRegions(null)].filter((id) => (COURTS as string[]).includes(id))).toEqual([]);
    });

    it('다음 바퀴에도 그림방 왕을 이기기 전에는 없고, 지면 열리지 않는다', () => {
      const run = dawned();
      expect(ringAt(run, 'zodiac')).toEqual([]);
      const b = openBattle(enter(run, firstFloor('testroom')), lordHere(run), false);
      b.over = 'lose';
      closeBattle(run, b, lordHere(run));
      expect(count(run, 'lose:finalking')).toBe(1);
      expect(ringAt(run, 'zodiac')).toEqual([]);
    });

    it('그림방 왕을 이기면 첫 마당이, 신을 이길 때마다 다음 마당이 하나씩 열린다', () => {
      const run = dawned();
      const all = DEN_IDS.filter((id) => !denOf(id).ring);
      beat(run, 'testroom');
      COURTS.forEach((id, i) => {
        const open = COURTS.slice(0, i + 1);
        expect(ringAt(run, 'zodiac'), id).toEqual(open);
        expect(openDens(run), id).toEqual([...all, ...open]);
        expect(knownRegions(run), id).toEqual([...REGION_IDS, ...DEN_IDS.filter((x) => !denOf(x).ring), ...open]);
        beat(run, id);
      });
      expect(ringAt(run, 'zodiac')).toEqual(COURTS);
    });

    it('바퀴가 넘어가도 열린 마당과 기운이 남고, 신은 다시 기다린다', () => {
      const run = stamped(2);
      const had = spiritsIn(run);
      expect(enter(run, firstFloor('kitehill')).field.groups.some((g) => g.boss)).toBe(false);
      nextLoop(run);
      expect(ringAt(run, 'zodiac')).toEqual(COURTS.slice(0, 3));
      expect(openDens(run)).toEqual([...DEN_IDS.filter((id) => !denOf(id).ring), ...COURTS.slice(0, 3)]);
      expect(had).toHaveLength(2);
      expect(spiritsIn(run)).toEqual(had);
      expect(lordHere(enter(run, firstFloor('kitehill'))).mobs[0]).toBe('kitedragon');
    });

    it('하늘문 둘레의 사냥터로 치지 않는다', () => {
      const run = stamped(4);
      expect(COURTS.map((id) => denOf(id).land)).toEqual(COURTS.map(() => 'void'));
      expect([...densIn('void'), ...densAt(run, 'void')].filter((id) => COURTS.includes(id))).toEqual([]);
    });

    it('생긴 바퀴에는 적힌 레벨이고, 바퀴가 넘어갈 때마다 몹도 신도 권장 레벨도 함께 오른다', () => {
      for (const loop of [1, 2, 3]) {
        const run = stamped(3, loop);
        const up = (loop - 1) * LOOP_LEVELS;
        for (const id of COURTS) {
          enter(run, firstFloor(id));
          expect(adviseOf(run, id), `${id} ${loop}`).toBe(REGIONS[id].advise + up);
          for (const g of [...run.field.groups, { ...run.field.groups[0]!, mobs: [godOf(id)], boss: true }]) {
            for (const u of foes(openBattle(run, g, false))) expect(u.level, `${u.mob} ${loop}`).toBe(MOBS[u.mob!].level + up);
          }
        }
      }
    });
  });

  describe('마을의 장면과 할 일', () => {
    it('첫 마당이 열린 뒤 마을에 오면 책력 이야기가 한 번 나온다', () => {
      const run = dawned();
      expect(hear(run)).toEqual(['day2', 'update']);
      beat(run, 'testroom');
      expect(hear(goTown(run))).toEqual(['zodiac']);
      beat(run, 'kitehill');
      expect(hear(goTown(run))).toEqual([]);
      nextLoop(run);
      expect(hear(run)).toEqual([]);
    });

    it('양까지 이기고 마을에 오면 네 도장 이야기와 난전이 열린 소식이 한 번 나온다', () => {
      const run = stamped(3);
      hear(run);
      expect(flagged(run, 'scene:zodiac-four')).toBe(false);
      beat(run, 'yarnyard');
      expect(hear(goTown(run))).toEqual(['zodiac-four', 'zodiac-fair']);
      nextLoop(run);
      expect(hear(run)).toEqual([]);
    });

    it('밀린 장면이 있으면 앞의 것부터 나온다. 네 도장 이야기가 책력 이야기를 앞지르지 않는다', () => {
      const run = stamped(4);
      tally(run, `kill:${CAVE.key}`);
      expect(hear(run)).toEqual(['day2', 'update', 'cave', 'zodiac', 'zodiac-four', 'zodiac-fair']);
    });

    it('누가 주인공이든, 곁에 없는 사람은 말하지 않는다', () => {
      for (const cls of CLASS_IDS) for (const n of [1, 2, 4]) {
        const run = squad(cls, 36);
        Object.assign(run, { loop: 1, party: run.party.slice(0, n) });
        for (const id of ['scene:day2', 'scene:update']) raiseFlag(run, id);
        for (const boss of ['finalking', 'yarnsheep']) tally(run, `kill:${boss}`);
        const here = run.party.slice(1).map((h) => h.cls as string);
        for (const id of ['zodiac', 'zodiac-four']) {
          const s = sceneFor(run, { at: 'town' })!;
          expect(s.id).toBe(id);
          expect(s.steps.length).toBeGreaterThan(5);
          for (const x of s.steps) if (x.t === 'say' && (CLASS_IDS as string[]).includes(x.who)) expect(here, `${cls} ${n} ${id}`).toContain(x.who);
          markSeen(run, s);
        }
      }
    });

    it('하늘문만 남았으면 할 일은 아직 이기지 못한 신의 마당을 차례로 가리키고, 모두 이기면 하늘문으로 돌아온다', () => {
      // 승급할 사람이 있으면 서당이, 벽을 아직 보지 않았으면 대장간이 먼저다
      const run = outfit(dawned(), 6);
      rise(run, leader(run));
      raiseFlag(run, WALL);
      run.tally['cave:best'] = 1;
      for (const id of ['scrapyard', 'testroom'] as DenId[]) beat(run, id);
      const lords = BOSS_IDS.filter((id) => id !== 'bulgasari');
      run.beaten.push(...lords);
      const usual = `성문을 나가 ${REGIONS.void.name}으로 간다`;
      for (const id of COURTS) {
        goTown(run).coins = 0;
        expect(errandOf(run)!.at, id).toBe('gate');
        expect(goalOf(run), id).toContain(REGIONS[id].name);
        beat(run, id);
      }
      goTown(run).coins = 0;
      expect(goalOf(run)).toBe(usual);
      nextLoop(run);
      expect(goalOf(run)).toBe(`성문을 나가 ${REGIONS.meadow.name}으로 간다`);
    });
  });

  describe('띠의 기운', () => {
    const GIVES: [DenId, ClassId, SpiritId][] = [['kitehill', 'mage', 'gustcall'], ['longporch', 'rogue', 'snakebite'], ['yutfield', 'warrior', 'gallop'], ['yarnyard', 'taoist', 'fleece']];
    /** 싸움에 나선 사람마다 몸에 밴 기운 */
    const inFight = (run: Run, g = run.field.groups[0]!): Partial<Record<ClassId, string[]>> =>
      Object.fromEntries(openBattle(run, g, false).units.flatMap((u) => (u.cls ? [[u.cls, u.arts.filter((a) => a in SPIRITS)]] : [])));

    it.each(GIVES)('%s의 신을 처음 이기면 노리개 없이 %s의 기운을 준다', (id, cls, spirit) => {
      const run = dawned();
      expect([spiritFrom(godOf(id)), SPIRITS[spirit].cls]).toEqual([spirit, cls]);
      beat(run, id);
      expect([spiritsIn(run), owed(run), run.charms]).toEqual([[spirit], [spirit], []]);
      expect(inFight(run)).toEqual({ ...Object.fromEntries(CLASS_IDS.map((c) => [c, []])), [cls]: [spirit] });
    });

    it('이기지 못하면 주지 않는다', () => {
      const run = stamped();
      for (const over of ['lose', 'flee'] as const) {
        const b = openBattle(enter(run, firstFloor('kitehill')), lordHere(run), false);
        b.over = over;
        closeBattle(run, b, lordHere(run));
        expect([spiritsIn(run), owed(run), ringAt(run, 'zodiac').length], over).toEqual([[], [], 1]);
      }
    });

    it('다음 바퀴에 또 이겨도 새로 주지 않는다', () => {
      const run = stamped(1);
      lowerFlag(run, 'owe:gustcall');
      nextLoop(run);
      beat(run, 'kitehill');
      expect(count(run, 'kill:kitedragon')).toBe(2);
      expect(owed(run)).toEqual([]);
      expect(run.flags.filter((f) => f === spiritFlag('gustcall'))).toHaveLength(1);
    });

    it('안내를 보기 전에 닫아도 받을 것이 저장본에 남고, 바퀴가 넘어가도 남는다', () => {
      const run = stamped(1);
      const again = revive(copy(run))!;
      expect([spiritsIn(again), owed(again)]).toEqual([['gustcall'], ['gustcall']]);
      nextLoop(again);
      expect(owed(again)).toEqual(['gustcall']);
      expect(isRun(copy(again))).toBe(true);
    });

    it('그 직업이 일행에 없어도 받아 두었다가, 나중에 합류하면 그때부터 듣는다', () => {
      const run = dawned();
      run.party.length = 1;
      beat(run, 'kitehill');
      expect(spiritsIn(run)).toEqual(['gustcall']);
      expect(inFight(run)).toEqual({ warrior: [] });
      run.party.push(makeHero('mage', 'mate-mage', 36));
      expect(inFight(run)).toEqual({ warrior: [], mage: ['gustcall'] });
    });

    it('갈래와 짜임을 바꾸어도 남는다', () => {
      const run = outfit(stamped(4), 6);
      for (const h of run.party) {
        for (const step of [0, 1] as const) takeWay(run, h, step, 1);
        takeBuild(run, h, 1);
        for (const step of [0, 1] as const) takeWay(run, h, step, 0);
        takeBuild(run, h, 0);
      }
      expect(inFight(enter(run, 0))).toEqual(Object.fromEntries(GIVES.map(([, cls, spirit]) => [cls, [spirit]])));
    });

    it('연습장에서도 듣는다. 거기서 신을 이겨도 판에는 아무것도 남지 않는다', () => {
      const run = outfit(stamped(1), 6);
      lowerFlag(run, spiritFlag('gustcall'));
      lowerFlag(run, 'owe:gustcall');
      const rival = rivalsOf(run).find((r) => r.id === 'kitedragon')!;
      expect(heroOf(openYard(run, rival, 5), 'mage').arts).not.toContain('gustcall');
      const before = copy(run);
      const b = openYard(run, rival, 5);
      frail(foe(b));
      b.units.filter((u) => u.cls).forEach(quick);
      for (let i = 0; !b.over && i < 9; i++) resolveRound(b, autoAll(b));
      expect(b.over).toBe('win');
      expect(run).toEqual(before);
      raiseFlag(run, spiritFlag('gustcall'));
      expect(heroOf(openYard(run, rival, 5), 'mage').arts).toContain('gustcall');
    });

    it('굴에서도 듣는다. 거기서 다시 만난 신을 이겨도 새로 주지 않고 이긴 수로도 세지 않는다', () => {
      const run = stamped(1);
      enterCave(run, 2);
      expect(inFight(run).mage).toEqual(['gustcall']);
      lowerFlag(run, spiritFlag('gustcall'));
      lowerFlag(run, 'owe:gustcall');
      win(run, Object.assign(run.field.groups[0]!, { mobs: ['kitedragon'] satisfies MobId[], boss: true }));
      expect([spiritsIn(run), owed(run), count(run, 'kill:kitedragon'), caveOf(run)]).toEqual([[], [], 1, 2]);
    });

    it('승급한 단계와 직업의 이름은 기운이 있든 없든 같다', () => {
      const spirits = SPIRIT_IDS.map(spiritFlag);
      for (const cls of CLASS_IDS) for (const rank of [0, 1, 2] as Rank[]) for (const way of [0, 1] as Way[]) {
        const h = Object.assign(makeHero(cls, 'me', 36), { rank });
        const ways = way ? [wayFlag(cls, 0), wayFlag(cls, 1)] : [];
        const [plain, blessed] = [ways, [...ways, ...spirits]].map((flags) => heroUnit(h, flags));
        expect(blessed!.arts.length - plain!.arts.length, cls).toBe(1);
        for (const u of [plain!, blessed!]) {
          expect([rankOf(u), lastArt(u)], `${cls} ${rank} ${way}`).toEqual([rank, artsOf(h, ways).at(-1)]);
          const shown = unitVital(u);
          const outside = heroVital(h, [...ways, ...spirits]);
          expect([shown.rank, shown.title], `${cls} ${rank} ${way}`).toEqual([outside.rank, outside.title]);
        }
      }
    });

    it('기운을 받은 사람도 승급할 때 갈래를 고른 대로 오른다', () => {
      const run = stamped(4);
      const h = run.party.find((x) => x.cls === 'mage')!;
      expect(rankOf(heroUnit(h, run.flags))).toBe(0);
      rankUp(run, h, 1);
      const u = heroUnit(h, run.flags);
      expect([rankOf(u), lastArt(u)]).toEqual([1, artsOf(h, run.flags)[0]]);
      expect(u.arts).toContain('gustcall');
    });

    it('이미 받은 기운은 설명서에 신이 주는 것으로 적지 않는다', () => {
      const run = dawned();
      const told = (): string => JSON.stringify(CHAPTERS.find((c) => c.id === 'beast')!.leaves.find((l) => l.id === 'kitehill')!.fill({ run, inside: true, mouse: false, region: 'kitehill' }));
      beat(run, 'testroom');
      tally(run, 'lose:kitedragon');
      expect(told()).toContain('주술사의 기운');
      beat(run, 'kitehill');
      expect(told()).not.toContain('주술사의 기운');
    });

    const heroOf = (b: ReturnType<typeof openYard>, cls: ClassId) => b.units.find((u) => u.cls === cls)!;
  });

  describe('아직 모르는 때', () => {
    /** 첫 바퀴의 끝까지 온 판. 이야기의 주인과 둘레의 왕을 모두 이겼다 */
    function eve(): Run {
      const run = squad('rogue', 26);
      run.reached = FLOORS.length - 1;
      for (const id of [...REGION_IDS, ...DEN_IDS.filter((x) => denOf(x).since === undefined)]) {
        if (id === 'void') continue;
        run.beaten.push(REGIONS[id].boss);
        for (const mob of folkOf(id)) tally(run, `kill:${mob}`);
      }
      return run;
    }
    /** 그림방 왕만 남긴 이튿날 */
    function almost(): Run {
      const run = eve();
      nextLoop(run);
      for (const id of densIn('void').filter((x) => x !== 'testroom')) for (const mob of folkOf(id)) tally(run, `kill:${mob}`);
      return run;
    }
    const RUNS: [string, () => Run | null][] = [['첫 화면', () => null], ['새 판', () => newRun('mage', 3)], ['첫 바퀴의 끝', eve], ['그림방 왕을 남긴 이튿날', almost]];
    /** 고른 땅에 따라 달라지는 것은 사냥터의 장뿐이다 */
    const book = (run: Run | null): string => JSON.stringify(REGION_IDS.map((region, i) => CHAPTERS.filter((c) => i === 0 || c.id === 'land').map((c) => c.leaves.map((l) => l.fill({ run, inside: run !== null, mouse: true, region })))));
    const SECRET = [RINGS.zodiac.name, ...COURTS.flatMap((id) => [REGIONS[id].name, MOBS[godOf(id)].name]), ...SPIRIT_IDS.map((id) => SPIRITS[id].name)];

    it.each(RUNS)('설명서와 비석에 마당과 신과 기운의 이름이 없다: %s', (_, make) => {
      const all = book(make()) + JSON.stringify(FEATS);
      expect(SECRET.filter((name) => all.includes(name))).toEqual([]);
    });

    it('설명서에 마당에 사는 몹의 이름도 없다', () => {
      // 다른 땅의 몹을 풀어 쓴 글에는 제기와 베개가 여느 말로 나온다
      const own = new Set<MobId>(COURTS.flatMap(dwellers));
      const plain = Object.entries(BESTIARY).flatMap(([id, lines]) => (own.has(id as MobId) ? [] : lines));
      const all = plain.reduce((s, line) => s.replaceAll(JSON.stringify(line).slice(1, -1), ''), RUNS.map(([, make]) => book(make())).join('\n'));
      expect(COURTS.flatMap(dwellers).map((id) => MOBS[id].name).filter((name) => all.includes(name))).toEqual([]);
    });

    it('게시판, 일지, 연습장, 마을의 장면에도 없다', () => {
      for (const run of [eve(), almost()]) {
        expect(posted(run, REGION_IDS.length).filter((q) => q.land === 'zodiac')).toEqual([]);
        expect(madeRegions(run).flatMap(folkOf).filter((id) => COURTS.flatMap(folkOf).includes(id))).toEqual([]);
        expect(rivalsOf(run).filter((r) => COURTS.map(godOf).some((id) => id === r.boss))).toEqual([]);
        const said: string[] = [goalOf(run)];
        for (let s = sceneFor(run, { at: 'town' }); s; s = sceneFor(run, { at: 'town' })) {
          said.push(JSON.stringify(s.steps));
          markSeen(run, s);
        }
        expect(said.length).toBeGreaterThan(1);
        expect(SECRET.filter((name) => said.join('\n').includes(name))).toEqual([]);
      }
    });

    it('열리면 설명서에 갈피가 서고, 열린 마당만 적는다', () => {
      const leaf = (run: Run, id: string): string => JSON.stringify(CHAPTERS.find((c) => c.id === 'beast')!.leaves.find((l) => l.id === id)!.fill({ run, inside: true, mouse: false, region: 'void' }));
      for (const gods of [0, 1, 2, 3]) {
        const run = stamped(gods);
        const text = leaf(run, 'zodiac');
        expect(COURTS.filter((id) => text.includes(REGIONS[id].name))).toEqual(COURTS.slice(0, gods + 1));
        expect(COURTS.filter((id) => leaf(run, id) !== 'null')).toEqual(COURTS.slice(0, gods + 1));
        expect(COURTS.filter((id) => leaf(run, 'void').includes(REGIONS[id].name))).toEqual([]);
      }
    });
  });

  describe('부탁과 기록', () => {
    const help = (run: Run, ids: readonly (typeof QUESTS)[number]['id'][]): void => ids.forEach((id) => (run.quests[id] = { done: true }));
    const usual = QUESTS.filter((q) => q.land !== 'zodiac').map((q) => q.id);

    it('마당이 열릴 때마다 그곳의 부탁이 열두 띠에 하나씩 붙는다', () => {
      const run = dawned();
      const mine = (): string[] => posted(run, REGION_IDS.length).filter((q) => q.land === 'zodiac').map((q) => q.id);
      expect(mine()).toEqual([]);
      beat(run, 'testroom');
      for (const [i, id] of COURTS.entries()) {
        expect(mine(), id).toEqual(COURTS.slice(0, i + 1));
        beat(run, id);
      }
    });

    it.each(COURTS)('%s: 그곳의 몹을 잡아 주면 적힌 만큼 갚는다', (id) => {
      const run = stamped(3);
      const { need, reward } = questOf(id);
      expect(dwellers(id).map((m) => `kill:${m}`)).toContain(need.key);
      expect(accept(run, id)).toBe(true);
      tally(run, need.key, need.n - 1);
      expect(fulfilled(run, id)).toBe(false);
      tally(run, need.key);
      const [coins, bag] = [run.coins, { ...run.bag }];
      finish(run, id);
      expect(run.coins - coins).toBe(reward.coins);
      for (const item of ITEM_IDS) expect(run.bag[item] - bag[item], item).toBe(reward.items?.[item] ?? 0);
    });

    it('부탁에 적힌 날은 그 부탁이 처음 붙는 날보다 늦지 않다', () => {
      const dayIn = (text: string): number => (text.startsWith('새해') ? Number(text.replace(/\D/g, '')) : 0);
      // 첫 바퀴가 새해 첫날까지이고, 다음 바퀴가 이튿날이다
      const late = DEN_IDS.filter((id) => dayIn(questOf(id).day) > (denOf(id).since ?? 0) + 1);
      expect(late).toEqual([]);
    });

    it('부탁을 모두 들어준 기록은 열리지 않은 마당 때문에 막히지 않는다', () => {
      const run = dawned();
      help(run, usual.slice(1));
      expect(carve(run)).not.toContain('quests');
      help(run, usual);
      expect(carve(run)).toContain('quests');
      // 새긴 기록은 마당이 열려도 지워지지 않는다
      beat(run, 'testroom');
      carve(run);
      expect(run.feats).toContain('quests');
    });

    it('새기기 전에 마당이 열렸으면 열린 곳의 부탁까지 들어주어야 한다', () => {
      const run = stamped(1);
      help(run, [...usual, 'kitehill']);
      expect(carve(run)).not.toContain('quests');
      help(run, ['longporch']);
      expect(carve(run)).toContain('quests');
    });

    it('하늘문 둘레를 모두 돈 기록은 띠의 신을 세지 않는다', () => {
      const run = dawned();
      densIn('void').forEach((id) => beat(run, id));
      expect(ringAt(run, 'zodiac')).toHaveLength(1);
      expect(carve(run)).toContain('updatekings');
      const other = dawned();
      COURTS.forEach((id) => tally(other, `kill:${godOf(id)}`));
      expect(carve(other)).not.toContain('updatekings');
    });
  });

  describe('굴', () => {
    const FLOORS_DOWN = Array.from({ length: 60 }, (_, i) => i + 1);

    it('마당이 열려도 층마다 빌리는 땅은 그대로이고, 마당과 그곳의 몹은 섞이지 않는다', () => {
      const strangers = COURTS.flatMap(folkOf);
      for (const seed of [3, 11, 42]) {
        const [shut, open] = [dawned(), stamped(4)];
        const homes = [shut, open].map((run) => FLOORS_DOWN.map((floor) => {
          // 층의 차례는 들어갈 때 정한 씨앗을 따른다
          if (caveOf(run) === 0) enterCave(run, 1);
          run.tally['cave:seed'] = seed;
          enterCave(run, floor);
          const packs = run.field.groups.filter((g) => !g.boss).flatMap((g) => g.mobs);
          expect(packs.filter((m) => strangers.includes(m)), `${floor}층`).toEqual([]);
          return floorOf(run).region;
        }));
        expect(homes[1]).toEqual(homes[0]);
        expect(homes[1]!.filter((id) => (COURTS as string[]).includes(id))).toEqual([]);
      }
    });

    it('왕이 막은 길에서는 이긴 신만 다시 만난다', () => {
      expect(kingsFor(dawned())).toEqual([]);
      expect(kingsFor(stamped(2))).toEqual(['finalking', 'kitedragon', 'riddlesnake']);
      const run = dawned();
      tally(run, 'kill:kitedragon');
      const met = Array.from({ length: 40 }, () => enterCave(run, 2).field.groups.filter((g) => g.mobs[0] === 'kitedragon')).flat();
      expect(met.length).toBeGreaterThan(0);
      for (const g of met) expect(g.mobs).toEqual(['kitedragon', ...escortOf('kitedragon')]);
      expect(DEEP_DENS.some((id) => COURTS.includes(id))).toBe(false);
    });
  });

  describe('옛 저장본', () => {
    const FILES = import.meta.glob<Record<string, Run>>('./saves/*.json', { eager: true, import: 'default' });
    /** 이야기를 마치고 하늘문 둘레를 돌던 판. 옛 판에는 그림방 왕을 이긴 기록만 있다 */
    const OLD = Object.values(FILES).flatMap((runs) => Object.values(runs)).filter((run) => run.loop > 0);
    function resumed(saved: Run, loop: number, won: boolean): Run {
      const old = structuredClone(saved);
      Object.assign(old, { loop, beaten: won ? ['finalking'] : [] });
      if (won) Object.assign(old.tally, { 'kill:finalking': 1, 'meet:finalking': 1 });
      const run = revive(old)!;
      realign(run);
      return run;
    }

    it('그림방 왕을 이긴 판을 이어 하면 바로 첫 마당이 열리고, 마을에서 책력 이야기가 한 번 나온다', () => {
      expect(OLD.length).toBeGreaterThan(2);
      for (const saved of OLD) for (const loop of [1, 2, 3]) {
        const run = resumed(saved, loop, true);
        expect(ringAt(run, 'zodiac')).toEqual(['kitehill']);
        const seen = hear(goTown(run));
        expect(seen.filter((id) => id.startsWith('zodiac'))).toEqual(['zodiac']);
        expect(seen.at(-1)).toBe('zodiac');
        expect(hear(goTown(revive(copy(run))!))).toEqual([]);
        beat(run, 'kitehill');
        expect(isRun(copy(run))).toBe(true);
        expect([ringAt(run, 'zodiac').length, spiritsIn(run)]).toEqual([2, ['gustcall']]);
      }
    });

    it('그림방 왕을 이기지 못한 판에서는 아무 일도 없다', () => {
      for (const saved of OLD) {
        const run = resumed(saved, 2, false);
        expect(ringAt(run, 'zodiac')).toEqual([]);
        expect(hear(goTown(run))).not.toContain('zodiac');
      }
    });

    it('마당에서 저장한 판을 그 자리에서 이어 한다', () => {
      const run = stamped(3);
      for (const id of COURTS) {
        const again = revive(copy(enter(run, firstFloor(id))));
        expect(again && floorOf(again).region, id).toBe(id);
      }
    });
  });

  describe('처음부터 토끼까지', () => {
    it.each(CLASS_IDS)('%s: 혼자 시작해 이야기를 마치고 열두 도장을 모두 받는다', (cls) => {
      const run = newRun(cls, 5);
      const seen: string[] = hear(run);
      const visit = (depth: number): void => {
        enter(run, depth);
        joinMate(run);
        if (floorOf(run).last) win(run, lordHere(run));
      };
      FLOORS.forEach((_, depth) => {
        visit(depth);
        if (floorOf(run).last && REGIONS[floorOf(run).region].boss !== 'bulgasari') seen.push(...hear(goTown(run)));
      });
      expect(run.party).toHaveLength(CLASS_IDS.length);
      expect(ringAt(run, 'zodiac')).toEqual([]);
      nextLoop(run);
      seen.push(...hear(run));
      for (const id of [...densIn('void'), ...COURTS]) {
        expect(openDens(run), id).toContain(id);
        visit(firstFloor(id));
        seen.push(...hear(goTown(run)));
      }
      expect(new Set(seen).size).toBe(seen.length);
      expect(seen.slice(-9)).toEqual(['day2', 'update', 'cave', 'zodiac', 'zodiac-four', 'zodiac-fair', 'zodiac-eight', 'zodiac-lane', 'zodiac-twelve']);
      expect(spiritsIn(run)).toEqual(SPIRIT_IDS);
      expect(run.party.map((h) => heroUnit(h, run.flags).arts.filter((a) => a in SPIRITS).length)).toEqual([1, 1, 1, 1]);
      expect(isRun(copy(run))).toBe(true);
    });

    it('실제로 싸워 용을 이겨도 다음 마당이 열리고 기운을 받는다', () => {
      const run = stamped();
      for (const h of run.party) h.level = 45;
      for (let i = 0; i < 8 && count(run, 'kill:kitedragon') === 0; i++) {
        outfit(run, 6);
        fight(run, lordHere(enter(run, firstFloor('kitehill'))));
      }
      expect(ringAt(run, 'zodiac')).toEqual(['kitehill', 'longporch']);
      expect(owed(run)).toEqual(['gustcall']);
    });
  });
});
