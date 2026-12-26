import { it } from 'vitest';
import { CLASS_IDS, CLASSES } from '../src/data/classes';
import { DEN_IDS, denOf } from '../src/data/dens';
import { FLOORS, REGIONS, REGION_IDS, densIn, firstFloor } from '../src/data/floors';
import { autoAll, noviceAll } from './play';
import { living, resolveRound } from '../src/core/battle';
import { gearGain } from '../src/core/loot';
import { buy, canRank, forge, forgeLimit, forgePrice, rankUp, restAtInn, sellAcorns } from '../src/core/market';
import { CHARM_OF, chestGuard, closeBattle, drinkSpring, enter, floorOf, goTown, joinMate, leader, newRun, nextLoop, openBattle, openChest, pickNote, pray, raiseFlag, regionOf, replyNote, revive, stackCairn, stepRegen, takeBuild, takeLoot, wearCharm, wearer, type Run } from '../src/core/run';
import type { CharmId, ClassId, DenId, Difficulty, Hero, StoryRegion } from '../src/core/types';

// 예: VITE_SIM_N=100 VITE_SIM_DIFFICULTY=spicy npm run sim
const env = import.meta.env as Record<string, string | undefined>;
/** 직업마다 돌리는 판 수 */
const N = Number(env.VITE_SIM_N ?? 40);
/** 이어서 도는 바퀴 수 */
const LOOPS = Number(env.VITE_SIM_LOOPS ?? 1);
/** 앞에서부터 몇 층까지 재는지. 적지 않으면 끝까지 */
const DEPTH = Number(env.VITE_SIM_FLOORS ?? FLOORS.length);
/** story, normal, spicy */
const DIFFICULTY = (env.VITE_SIM_DIFFICULTY ?? 'normal') as Difficulty;
/** 한 층에서 싸우는 무리의 비율. 1이면 모두 잡고 간다 */
const CLEAR = Number(env.VITE_SIM_CLEAR ?? 1);
/** 곁 사냥터를 언제 들르는지. 0이면 들르지 않고, n이면 딸린 땅의 주인을 이긴 뒤 큰 사냥터를 n-1곳 더 지나 돌아와 모두 돈다 */
const DENS = Number(env.VITE_SIM_DENS ?? 0);
/** 이것만 잰다. 직업과 곁 사냥터의 id를 쉼표로 이어 적는다. 적지 않으면 모두 */
const CLASSES_ONLY = (env.VITE_SIM_CLASSES ?? CLASS_IDS.join()).split(',') as ClassId[];
const DENS_ONLY = (env.VITE_SIM_ONLY ?? DEN_IDS.join()).split(',') as DenId[];
/** 주인공이 끼우는 권하는 짜임. 0이 첫째 */
const BUILD = Number(env.VITE_SIM_BUILD ?? 0);
/** 하지 않고 넘어가는 준비. build, charm, forge, rank, goods, pray, note 가운데 쉼표로 이어 적는다. build를 적으면 주인공이 처음 배운 기술 넷을 끝까지 쓴다 */
const SKIP = new Set((env.VITE_SIM_SKIP ?? '').split(',').filter(Boolean));
/** 주인공을 모는 사람. novice는 예고를 읽지 않는다. 많이 다친 사람을 고치고, 그 밖에는 합격기와 센 기술만 쓴다 */
const ordersOf = env.VITE_SIM_HERO === 'novice' ? noviceAll : autoAll;

interface Tally {
  fights: number;
  rounds: number;
  falls: number;
  /** 싸우기 시작할 때 주인공 레벨의 합 */
  level: number;
  hpLeft: number;
  combos: number;
}
const zero = (): Tally => ({ fights: 0, rounds: 0, falls: 0, level: 0, hpLeft: 0, combos: 0 });

function sortLoot(run: Run): void {
  while (run.loot.length > 0) takeLoot(run, gearGain(wearer(run, run.loot[0]!), run.loot[0]!) > 0);
}

/** 사람이라면 다는 노리개 */
const WANT: Record<ClassId, CharmId[]> = {
  warrior: ['ironscale', 'tusk', 'gat'], rogue: ['gamtu', 'gat', 'pearl'], mage: ['foxbead', 'gat', 'deathcoin'], taoist: ['deathcoin', 'pearl', 'gat'],
};

function dress(run: Run): void {
  if (SKIP.has('charm')) return;
  for (const h of run.party) wearCharm(run, h.uid, null);
  const used = new Set<CharmId>();
  for (const h of run.party) {
    const c = WANT[h.cls].find((x) => run.charms.includes(x) && !used.has(x)) ?? run.charms.find((x) => !used.has(x));
    if (!c) continue;
    used.add(c);
    wearCharm(run, h.uid, c);
  }
}

function fight(run: Run, i: number, t: Tally): boolean {
  const g = run.field.groups[i]!;
  if (!SKIP.has('build')) takeBuild(run, leader(run), BUILD);
  t.level += leader(run).level;
  const b = openBattle(run, g, false);
  while (!b.over && b.round < 120) {
    for (const e of resolveRound(b, ordersOf(b))) {
      if (e.t === 'combo') t.combos++;
      if (e.t === 'scene') raiseFlag(run, e.id);
    }
  }
  t.fights++;
  t.rounds += b.round;
  t.hpLeft += living(b, 'ally').reduce((s, u) => s + u.hp / u.maxHp, 0) / run.party.length;
  closeBattle(run, b, g);
  sortLoot(run);
  if (b.over === 'win') return true;
  t.falls++;
  revive(run);
  return false;
}

/** 마을에서 하는 일. 회복, 승급, 벼리기, 장보기 */
function errands(run: Run): void {
  goTown(run);
  if (!SKIP.has('note')) for (const id of run.notes) replyNote(run, id);
  restAtInn(run);
  sellAcorns(run);
  if (!SKIP.has('rank')) for (const h of run.party) while (canRank(h)) rankUp(run, h);
  if (!SKIP.has('goods')) {
    while (run.bag.meat < 5 && run.coins > 60 && buy(run, 'meat'));
    while (run.bag.wine < 3 && run.coins > 120 && buy(run, 'wine'));
  }
  const slots = run.party.flatMap((h): [Hero, 'weapon' | 'armor'][] => [[h, 'weapon'], [h, 'armor']]);
  while (!SKIP.has('forge')) {
    const open = slots.filter(([h, s]) => h.forge[s] < forgeLimit(run) && forgePrice(h, s) !== null).sort((a, c) => forgePrice(...a)! - forgePrice(...c)!);
    if (!open[0] || !forge(run, ...open[0])) break;
  }
  dress(run);
}

function playFloor(run: Run, t: Tally, boss: Tally): void {
  joinMate(run);
  dress(run);
  run.field.chests.forEach((_, i) => {
    const guard = chestGuard(run, i);
    if (guard) fight(run, run.field.groups.indexOf(guard), t);
    openChest(run, i);
  });
  sortLoot(run);
  run.field.spots.forEach((s, i) => {
    if (s.kind === 'cairn') stackCairn(run, i, 'exp');
    if (s.kind === 'note') pickNote(run, i);
  });
  const quota = Math.round(floorOf(run).count * CLEAR);
  for (let n = 0; n < quota; n++) {
    for (let s = 0; s < 14; s++) stepRegen(run);
    if (n === Math.ceil(quota / 2)) run.field.spots.forEach((_, i) => drinkSpring(run, i));
    if (n === quota - 1 && !SKIP.has('pray')) pray(run);
    if (!run.field.groups.some((g) => !g.boss)) break;
    let tries = 0;
    while (!fight(run, run.field.groups.findIndex((g) => !g.boss), t) && tries++ < 3);
  }
  if (!floorOf(run).last) return;
  for (let tries = 0; tries < 15; tries++) {
    for (let s = 0; s < 24; s++) stepRegen(run);
    if (fight(run, run.field.groups.findIndex((g) => g.boss), boss)) return;
  }
  throw new Error(`${regionOf(run).name}의 주인을 15번 만에도 이기지 못했다`);
}

/** 이 땅을 마친 뒤에 들를 곁 사냥터 */
const densAfter = (land: StoryRegion): DenId[] => (DENS === 0 ? [] : densIn(REGION_IDS[REGION_IDS.indexOf(land) - DENS + 1]!).filter((id) => DENS_ONLY.includes(id)));

it('처음부터 끝까지', () => {
  const line = (name: string, t: Tally): string =>
    `  ${name.padEnd(8)}: 전투 ${(t.fights / N).toFixed(1)}회, 레벨 ${(t.level / t.fights).toFixed(1)}, 평균 ${(t.rounds / t.fights).toFixed(1)}턴, 전멸 ${((t.falls / t.fights) * 100).toFixed(1)}%, 남은 체력 ${((t.hpLeft / t.fights) * 100).toFixed(0)}%, 합격기 ${(t.combos / t.fights).toFixed(2)}`;
  const out: string[] = [`한 직업당 ${N}판, 난이도 ${DIFFICULTY}`];
  for (const cls of CLASSES_ONLY) {
    const loops = Array.from({ length: LOOPS }, () => ({ floors: FLOORS.map(zero), bosses: FLOORS.map(zero), dens: DEN_IDS.map(zero), kings: DEN_IDS.map(zero), coins: 0, level: 0, stuck: 0 }));
    for (let s = 1; s <= N; s++) {
      const run = newRun(cls, s * 7919, '나', DIFFICULTY);
      try {
        loops.forEach((t, i) => {
          if (i > 0) nextLoop(run);
          for (let d = 0; d < DEPTH; d++) {
            if (FLOORS[d]!.stage === 0) errands(run);
            enter(run, d);
            playFloor(run, t.floors[d]!, t.bosses[d]!);
            if (!FLOORS[d]!.last) continue;
            for (const id of densAfter(FLOORS[d]!.region as StoryRegion)) {
              errands(run);
              enter(run, firstFloor(id));
              playFloor(run, t.dens[DEN_IDS.indexOf(id)]!, t.kings[DEN_IDS.indexOf(id)]!);
            }
          }
          t.coins += run.coins;
          t.level += leader(run).level;
        });
      } catch (e) {
        loops[loops.length - 1]!.stuck++;
        if (loops[loops.length - 1]!.stuck === 1) out.push(`  ! ${e instanceof Error ? e.message : String(e)}`);
      }
    }
    out.push(`${CLASSES[cls].name}`);
    loops.forEach((t, i) => {
      out.push(` ${i + 1}바퀴: 끝난 뒤 돈 ${(t.coins / N).toFixed(0)}, 레벨 ${(t.level / N).toFixed(1)}, 막힌 판 ${t.stuck}`);
      FLOORS.forEach((f, d) => {
        if (t.floors[d]!.fights) out.push(line(f.id, t.floors[d]!));
        if (f.last && t.bosses[d]!.fights) out.push(line(`★${REGIONS[f.region].boss}`, t.bosses[d]!));
        if (!f.last) return;
        for (const id of densAfter(f.region as StoryRegion)) {
          const n = DEN_IDS.indexOf(id);
          if (t.dens[n]!.fights) out.push(line(id, t.dens[n]!));
          if (t.kings[n]!.fights) out.push(line(`☆${denOf(id).king}`, t.kings[n]!));
        }
      });
    });
  }
  out.push(`노리개 ${Object.values(CHARM_OF).length}가지`);
  console.log(out.join('\n'));
});
