import { it } from 'vitest';
import { CLASS_IDS, CLASSES } from '../src/data/classes';
import { FLOORS } from '../src/data/floors';
import { chooseOrder } from '../src/core/ai';
import { living, resolveRound } from '../src/core/battle';
import { gearGain } from '../src/core/loot';
import { buy, closeBattle, enter, floorOf, joinMate, leader, newRun, nextLoop, openBattle, openChest, restAtInn, revive, sellAcorns, stepRegen, takeLoot, wearer, type Run } from '../src/core/run';
import type { ClassId } from '../src/core/types';

const N = 150;
/** 사냥터마다 잡고 가는 무리의 비율 */
const CLEAR = 1;
const LOOPS = 3;

interface Tally {
  fights: number;
  rounds: number;
  falls: number;
  /** 싸우기 시작할 때 주인공 레벨의 합 */
  level: number;
  hpLeft: number;
}

function sortLoot(run: Run): void {
  while (run.loot.length > 0) takeLoot(run, gearGain(wearer(run, run.loot[0]!), run.loot[0]!) > 0);
}

function fight(run: Run, i: number, t: Tally): boolean {
  const g = run.field.groups[i]!;
  t.level += leader(run).level;
  const b = openBattle(run, g, false);
  while (!b.over && b.round < 80) {
    const orders = Object.fromEntries(
      living(b, 'ally').map((u) => {
        // 사람이라면 위험할 때 고기를 먹는다. 주인공만 물건을 쓴다
        const weak = living(b, 'ally').sort((x, y) => x.hp / x.maxHp - y.hp / y.maxHp)[0]!;
        if (u.uid === 'me' && weak.hp / weak.maxHp < 0.3 && run.bag.meat > 0) return [u.uid, { stance: 'first' as const, cmd: { kind: 'item' as const, item: 'meat' as const, target: weak.uid } }];
        return [u.uid, chooseOrder(b, u)];
      }),
    );
    resolveRound(b, orders);
  }
  t.fights++;
  t.rounds += b.round;
  t.hpLeft += living(b, 'ally').reduce((s, u) => s + u.hp / u.maxHp, 0) / run.party.length;
  closeBattle(run, b, g);
  sortLoot(run);
  if (b.over === 'lose') {
    t.falls++;
    revive(run);
  }
  return b.over === 'win';
}

/** 한 바퀴를 돈다. 구미호에게 지면 이길 때까지 다시 붙는다 */
function playLoop(run: Run, floors: Tally[], boss: Tally): void {
  for (let d = 0; d < FLOORS.length; d++) {
    if (d > 0) {
      sellAcorns(run);
      while (run.bag.meat < 5 && buy(run, 'meat'));
      restAtInn(run);
      enter(run, d);
    }
    joinMate(run);
    run.field.chests.forEach((_, i) => openChest(run, i));
    sortLoot(run);
    const quota = Math.round(floorOf(run).count * CLEAR);
    for (let n = 0; n < quota; n++) {
      for (let s = 0; s < 14; s++) stepRegen(run);
      if (!run.field.groups.some((g) => !g.boss)) break;
      let tries = 0;
      while (!fight(run, run.field.groups.findIndex((g) => !g.boss), floors[d]!) && tries++ < 3);
    }
  }
  for (let tries = 0; tries < 10; tries++) {
    for (let s = 0; s < 20; s++) stepRegen(run);
    if (fight(run, run.field.groups.findIndex((g) => g.boss), boss)) return;
  }
}

it('직업별 난이도', () => {
  const zero = (): Tally => ({ fights: 0, rounds: 0, falls: 0, level: 0, hpLeft: 0 });
  const line = (name: string, t: Tally): string =>
    `  ${name}: 전투 ${(t.fights / N).toFixed(1)}회, 레벨 ${(t.level / t.fights).toFixed(1)}, 평균 ${(t.rounds / t.fights).toFixed(1)}턴, 전멸 ${((t.falls / t.fights) * 100).toFixed(1)}%, 남은 체력 ${((t.hpLeft / t.fights) * 100).toFixed(0)}%`;
  const out: string[] = [`한 직업당 ${N}판, 무리의 ${CLEAR * 100}%를 잡고 진행`];
  for (const cls of CLASS_IDS) {
    const loops = Array.from({ length: LOOPS }, () => ({ floors: FLOORS.map(zero), boss: zero() }));
    let coins = 0;
    for (let s = 1; s <= N; s++) {
      const run = newRun(cls as ClassId, s * 7919);
      loops.forEach((t, i) => {
        if (i > 0) nextLoop(run);
        playLoop(run, t.floors, t.boss);
        if (i === 0) coins += run.coins;
      });
    }
    out.push(`${CLASSES[cls].name} (첫 바퀴 끝의 돈 ${(coins / N).toFixed(0)})`);
    loops.forEach((t, i) => out.push(` ${i + 1}바퀴`, ...t.floors.map((f, d) => line(FLOORS[d]!.name, f)), line('구미호', t.boss)));
  }
  console.log(out.join('\n'));
});
