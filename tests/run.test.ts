import { describe, expect, it } from 'vitest';
import { isRun } from '../src/app/storage';
import { living, resolveRound } from '../src/core/battle';
import { plainDamage } from '../src/core/battle/damage';
import { stepMobs, type Spot } from '../src/core/field';
import { gearStep, rollGear, stepOf } from '../src/core/loot';
import { slotSkill, statsOf } from '../src/core/party';
import { makeRng } from '../src/core/rng';
import { beaten, CHARM_OF, chestGuard, cleared, closeBattle, count, drinkSpring, enter, flagged, floorOf, freshSkills, goTown, joinMate, knownRegions, leader, met, newRun, nextLoop, openBattle, openChest, openRegions, pickNote, placeOf, pray, raiseFlag, replyNote, revive, type Run, stackCairn, takeLoot, tally, TOLL, tollMost, unlocked, useOnField, wakeMimic, wearCharm } from '../src/core/run';
import { markSeen, sceneFor } from '../src/core/story';
import { CLASS_IDS, CLASSES } from '../src/data/classes';
import { DEN_IDS, denOf } from '../src/data/dens';
import { firstFloor, FLOORS, REGION_IDS, REGIONS } from '../src/data/floors';
import { NOTES, noteOf } from '../src/data/story/notes';
import { chooseOrder } from './kit';
import { clearFloor, copy, errands, outfit, place, squad, win } from './play';

const last = FLOORS.length - 1;
const pack = (run: Run) => run.field.groups.find((g) => !g.boss)!;
const lord = (run: Run) => run.field.groups.find((g) => g.boss)!;

/** 들를 곳이 나올 때까지 층에 다시 들어간다 */
function findSpot(run: Run, depth: number, kind: Spot['kind']): number {
  for (let i = 0; i < 100; i++) {
    const at = enter(run, depth).field.spots.findIndex((s) => s.kind === kind);
    if (at >= 0) return at;
  }
  throw new Error(`들를 곳이 나오지 않는다: ${kind}`);
}

describe('일행', () => {
  it('어느 직업으로 시작해도 나머지 세 직업이 사냥터마다 한 사람씩 합류한다', () => {
    for (const cls of CLASS_IDS) {
      const run = newRun(cls, 3);
      for (const r of REGION_IDS.slice(0, 3)) joinMate(enter(run, firstFloor(r)));
      expect(run.party.map((h) => h.cls)).toEqual([cls, ...CLASSES[cls].mates]);
    }
  });

  it('한 층에서 두 번 합류하지 않는다', () => {
    const run = enter(newRun('mage', 3), 0);
    expect(joinMate(run)).not.toBeNull();
    expect(joinMate(run)).toBeNull();
  });

  it('첫 동료를 지나쳐도 다음 사냥터에서 만난다', () => {
    const run = enter(enter(newRun('mage', 3), 0), 1);
    expect(run.field.mate).toBeNull();
    expect(enter(run, 2).field.mate?.cls).toBe(CLASSES.mage.mates[0]);
  });
});

describe('사냥터를 여는 차례', () => {
  it('주인을 잡으면 다음 사냥터가 열린다', () => {
    const run = enter(squad('warrior', 9), 1);
    expect(openRegions(run)).toEqual(['meadow']);
    win(run, lord(run));
    expect(openRegions(run)).toEqual(['meadow', 'ratden']);
  });

  it('주인마다 다른 노리개를 하나씩 준다', () => {
    const run = squad('warrior', 9);
    FLOORS.forEach((d, i) => d.last && win(enter(run, i), lord(run)));
    expect(run.charms).toEqual(Object.values(CHARM_OF));
    expect(new Set(run.charms).size).toBe(7);
  });

  it('주인을 이기면 그 사냥터에 남은 쪽지를 한 장 준다. 마지막 주인은 주지 않는다', () => {
    const run = squad('warrior', 9);
    FLOORS.forEach((d, i) => {
      if (!d.last) return;
      const before = run.notes.length;
      win(enter(run, i), lord(run));
      const got = run.notes.slice(before).map((id) => noteOf(id).region);
      expect(got, d.id).toEqual(d.region === 'void' ? [] : [d.region]);
      // 읽기 전에 창을 닫아도 이어서 할 때 다시 알린다
      for (const id of run.notes.slice(before)) expect(flagged(run, `owe:${id}`)).toBe(true);
    });
  });

  it('주인공이 새로 배운 기술은 끼우거나 미룰 때까지 새것으로 남는다', () => {
    const run = squad('mage', 15);
    const me = leader(run);
    me.slots = ['fire', 'shock', 'mana', 'hell'];
    // 처음부터 아는 둘은 빼고, 저절로 끼워진 것까지 알린다
    expect(freshSkills(run)).toEqual(['mana', 'hell', 'thunder', 'frost']);
    slotSkill(me, 0, 'thunder');
    for (const id of ['mana', 'hell', 'thunder', 'frost']) raiseFlag(run, `skill:${id}`);
    expect(freshSkills(run)).toEqual([]);
  });

  it('잡은 주인은 이번 바퀴에 다시 나오지 않고 다음 바퀴에 돌아온다', () => {
    const run = enter(squad('warrior', 9), 1);
    win(run, lord(run));
    expect(lord(enter(run, 1))).toBeUndefined();
    nextLoop(run);
    expect(lord(enter(run, 1)).mobs).toEqual(['tusk']);
  });

  it('불가살이를 잡은 것은 다음 바퀴로 넘어갈 때까지 저장본에 남는다', () => {
    const run = enter(squad('warrior', 25), last);
    win(run, pack(run));
    expect(cleared(run)).toBe(false);
    win(run, lord(run));
    expect(cleared(copy(run))).toBe(true);
    nextLoop(run);
    expect(cleared(run)).toBe(false);
  });

  it('몹이 하나도 없어도 주인을 잡기 전에는 끝난 것이 아니다', () => {
    const run = enter(newRun('mage', 3), last);
    run.field.groups = [];
    expect(cleared(run)).toBe(false);
  });

  it('다음 바퀴에도 사람, 장비, 노리개, 쪽지는 그대로다', () => {
    const run = enter(squad('rogue', 25), last);
    openChest(run, 0);
    takeLoot(run, true);
    win(run, lord(run));
    replyNote(run, pickNote(run, run.field.spots.findIndex((s) => s.kind === 'note'))!);
    const kept = (r: Run) => ({ gear: r.party.map((h) => [h.cls, h.level, h.weapon, h.armor]), charms: r.charms, replied: r.replied });
    const before = structuredClone(kept(run));
    nextLoop(run);
    expect(kept(run)).toEqual(before);
    expect([run.place, run.loop, run.reached]).toEqual(['town', 1, 0]);
  });
});

describe('전리품', () => {
  it('주운 장비는 끼거나 팔 때까지 저장본에 남는다', () => {
    const run = enter(newRun('rogue', 3), 1);
    openChest(run, 0);
    expect(run.loot).toHaveLength(1);
    win(run, lord(run));
    expect(run.loot.length).toBeGreaterThanOrEqual(2);
    expect(copy(run).loot).toEqual(run.loot);
  });

  it('주운 장비를 끼면 쓰던 것을, 끼지 않으면 주운 것을 판다', () => {
    const run = enter(newRun('warrior', 3), 0);
    openChest(run, 0);
    const [first] = run.loot;
    run.coins = 0;
    takeLoot(run, true);
    expect(run.coins).toBe(0);
    expect(leader(run)[first!.slot]).toEqual(first);
    const better = { ...first!, id: 1, price: 77 };
    run.loot.push(better, { ...better, price: 5 });
    takeLoot(run, true);
    expect(run.coins).toBe(first!.price);
    expect(leader(run)[first!.slot]).toEqual(better);
    takeLoot(run, false);
    expect(run.coins).toBe(first!.price + 5);
    expect(run.loot).toHaveLength(0);
  });

  it('상자는 한 번만 열린다', () => {
    const run = enter(newRun('warrior', 3), 0);
    expect(openChest(run, 0)).not.toBeNull();
    expect(openChest(run, 0)).toBeNull();
    expect(run.loot).toHaveLength(1);
  });

  it('장비는 등급이 높을수록 붙는 능력이 많다', () => {
    const r = makeRng(1);
    const list = Array.from({ length: 600 }, () => rollGear(r, { tier: 1, loop: 0, classes: ['warrior'] }));
    const avg = (rarity: number): number => {
      const pool = list.filter((g) => g.rarity === rarity);
      return pool.reduce((s, g) => s + [g.leech, g.power, g.crit].filter((v) => v > 0).length, 0) / pool.length;
    };
    expect(avg(0)).toBe(0);
    expect(avg(2)).toBeGreaterThan(avg(1));
  });

  it('맨몸인 자리에 새 장비가 더 잘 나온다', () => {
    let bare = 0;
    for (let seed = 1; seed <= 200; seed++) {
      const run = outfit(squad('warrior', 12, seed), 2);
      run.party[3]!.armor = null;
      enter(run, firstFloor('foxden'));
      run.field.chests.forEach((c, i) => {
        c.mimic = false;
        openChest(run, i);
      });
      const first = run.loot[0]!;
      if (first.cls === run.party[3]!.cls && first.slot === 'armor') bare++;
    }
    // 고르게 나오면 여덟 번에 한 번이 되지 않는다
    expect(bare / 200).toBeGreaterThan(0.25);
  });

  it('막 나온 장비와 같은 자리에는 또 잘 나오지 않는다', () => {
    let twice = 0;
    const N = 300;
    for (let seed = 1; seed <= N; seed++) {
      const run = enter(squad('warrior', 9, seed), 1);
      win(run, lord(run));
      const got = run.loot.map((g) => `${g.cls}:${g.slot}`);
      expect(got.length).toBeGreaterThanOrEqual(2);
      if (new Set(got).size < got.length) twice += 1;
    }
    // 모두 맨몸인 네 사람의 여덟 자리에 고르게 나온다면 겹치는 일은 드물다
    expect(twice / N).toBeLessThan(0.08);
  });

  it('장비가 나온 사냥터를 값으로 되짚는다', () => {
    const r = makeRng(5);
    for (const loop of [0, 1, 2]) for (let tier = 0; tier < 7; tier++) for (let i = 0; i < 8; i++) expect(stepOf(rollGear(r, { tier, loop, classes: ['mage'] }))).toBe(gearStep(tier, loop));
  });

  it('다른 사람이 단 노리개를 달면 서로 바꾼다', () => {
    const run = squad('warrior', 9);
    run.charms = ['tusk', 'gat'];
    const [a, b] = run.party;
    wearCharm(run, a!.uid, 'tusk');
    wearCharm(run, b!.uid, 'gat');
    wearCharm(run, a!.uid, 'gat');
    expect([a!.charm, b!.charm]).toEqual(['gat', 'tusk']);
  });
});

describe('사냥터에서 들르는 곳', () => {
  /** 모두 다친 채로 시작한다 */
  const hurt = (run: Run): Run => {
    for (const h of run.party) Object.assign(h, { hp: 1, mp: 0 });
    return run;
  };
  const full = (run: Run): boolean => run.party.every((h) => h.hp === statsOf(h).maxHp && h.mp === statsOf(h).maxMp);

  it('서낭당에서는 층마다 한 번 쉰다', () => {
    const run = hurt(enter(squad('mage', 9), 0));
    expect(pray(run)).toBe(true);
    expect(full(run)).toBe(true);
    expect(pray(run)).toBe(false);
    expect(pray(enter(run, 1))).toBe(true);
  });

  it('샘은 한 번 마시면 마른다', () => {
    const run = squad('mage', 9);
    const i = findSpot(run, 0, 'spring');
    expect(drinkSpring(hurt(run), i)).toBe(true);
    expect(full(run)).toBe(true);
    expect(drinkSpring(run, i)).toBe(false);
  });

  it('돌탑의 소원은 세 번의 싸움 동안 이어진다', () => {
    const run = squad('warrior', 9);
    const plain = statsOf(leader(run)).atk;
    stackCairn(run, findSpot(run, 1, 'cairn'), 'atk');
    const g = place(run, ['squirrel']);
    const atk = [1, 2, 3, 4].map(() => {
      const b = openBattle(run, g, false);
      b.over = 'flee';
      closeBattle(run, b, g);
      return b.units[0]!.atk;
    });
    expect(atk).toEqual([...Array<number>(3).fill(Math.round(plain * 1.15)), plain]);
  });

  it('싸움을 끝내지 않고 닫으면 소원은 줄지 않는다. 다시 열면 그 싸움부터 다시 하기 때문이다', () => {
    const run = squad('warrior', 9);
    stackCairn(run, findSpot(run, 1, 'cairn'), 'atk');
    openBattle(run, place(run, ['squirrel']), false);
    expect(run.wish).toEqual({ kind: 'atk', left: 3 });
  });

  it('돌탑의 소원은 마을에 다녀와도 남고, 바퀴가 넘어가면 사라진다', () => {
    const run = squad('warrior', 9);
    stackCairn(run, findSpot(run, 1, 'cairn'), 'atk');
    expect(goTown(run).wish).toEqual({ kind: 'atk', left: 3 });
    nextLoop(run);
    expect(run.wish).toBeNull();
  });

  it('소원으로 오른 공격은 싸우다 레벨이 올라도 남는다', () => {
    const run = squad('warrior', 9);
    stackCairn(run, findSpot(run, 1, 'cairn'), 'atk');
    leader(run).exp = 99;
    const b = openBattle(run, place(run, ['squirrel']), false);
    while (!b.over) resolveRound(b, Object.fromEntries(living(b, 'ally').map((u) => [u.uid, chooseOrder(b, u)])));
    const u = b.units[0]!;
    expect(u.level).toBe(10);
    expect(u.atk).toBe(Math.round(statsOf({ ...leader(run), level: 10 }).atk * 1.15));
  });

  it('덜 아프게 비는 소원은 받는 피해를 15% 줄인다', () => {
    const hurt = (wish: boolean): number => {
      const run = squad('warrior', 9);
      const i = findSpot(run, 1, 'cairn');
      if (wish) stackCairn(run, i, 'def');
      const b = openBattle(run, place(run, ['squirrel']), false);
      return plainDamage(b, b.units.find((u) => u.side === 'enemy')!, b.units[0]!, 1000, { kind: 'hit' });
    };
    expect(hurt(true) / hurt(false)).toBeCloseTo(0.85, 2);
  });

  it('아직 줍지 않은 쪽지만 떨어져 있어 세 번 들르면 그 사냥터의 것을 다 모은다', () => {
    const run = newRun('mage', 3);
    for (const r of REGION_IDS) for (let i = 0; i < 3; i++) pickNote(run, findSpot(run, firstFloor(r), 'note'));
    expect([...run.notes].sort()).toEqual(NOTES.map((n) => n.id).sort());
    expect(enter(run, 0).field.spots.some((s) => s.kind === 'note')).toBe(false);
  });

  it('상자에 숨은 것을 이기면 상자를 열 수 있다', () => {
    const run = squad('warrior', 20);
    while (!enter(run, firstFloor('goblin')).field.chests[0]!.mimic);
    win(run, wakeMimic(run, 0));
    expect(openChest(run, 0)).not.toBeNull();
  });

  it('상자에 숨은 것을 이기지 못하면 상자를 열 수 없다', () => {
    const run = squad('warrior', 20);
    while (!enter(run, firstFloor('goblin')).field.chests[0]!.mimic);
    const g = wakeMimic(run, 0);
    const b = openBattle(run, g, false);
    b.over = 'flee';
    closeBattle(run, b, g);
    expect(openChest(run, 0)).toBeNull();
    // 다시 다가가면 같은 무리가 막아선다
    expect(chestGuard(run, 0)).toBe(g);
    win(run, g);
    expect(chestGuard(run, 0)).toBeNull();
    expect(openChest(run, 0)).not.toBeNull();
  });

  it('다친 사람에게만 떡을 쓴다', () => {
    const run = enter(newRun('warrior', 3), 0);
    expect(useOnField(run, 'meat', 'me')).toBe(false);
    leader(run).hp = 1;
    expect(useOnField(run, 'meat', 'me')).toBe(true);
    expect(run.bag.meat).toBe(2);
    expect(leader(run).hp).toBe(1 + Math.round(statsOf(leader(run)).maxHp * 0.4));
  });
});

describe('지거나 달아났을 때', () => {
  it('쓰러지면 서낭당에서 되살아나고 돈을 조금 잃는다', () => {
    const run = enter(newRun('mage', 3), 0);
    run.coins = 100;
    leader(run).hp = 0;
    run.pos = { x: 1, y: 1 };
    expect(revive(run)).toBe(20);
    expect(run.coins).toBe(80);
    expect(leader(run).hp).toBe(statsOf(leader(run)).maxHp);
    expect(run.pos).toEqual(run.field.start);
    // 모아 둔 돈이 많아도 정해 둔 만큼만 잃는다
    run.coins = 9000;
    expect(revive(run)).toBe(tollMost(run));
    expect(tollMost(run)).toBeLessThan(9000 * TOLL.share);
  });

  it('되살아난 자리에서 곧바로 다시 붙잡히지 않는다', () => {
    const run = enter(newRun('mage', 3), firstFloor('ratden'));
    const g = pack(run);
    run.field.groups = [g];
    // 서낭당 앞까지 쫓아온 몹에게 졌다
    Object.assign(g, run.field.start);
    const b = openBattle(run, g, false);
    b.over = 'lose';
    closeBattle(run, b, g);
    revive(run);
    expect(stepMobs(run.rng, run.field, run.pos, true)).toBeNull();
  });

  it('달아나면 전리품 없이 무리가 그 자리에 남는다', () => {
    const run = enter(newRun('mage', 3), 0);
    const g = pack(run);
    const b = openBattle(run, g, false);
    b.over = 'flee';
    expect(closeBattle(run, b, g)).toBeNull();
    expect(run.field.groups).toContain(g);
    expect(g.calm).toBeGreaterThan(0);
  });

  it('이기지 못했어도 맞선 적은 만난 것으로 안다', () => {
    for (const over of ['flee', 'lose', 'win'] as const) {
      const run = enter(newRun('mage', 3), 0);
      const g = place(run, ['hopper', 'pheasant']);
      expect([met(run, 'hopper'), met(run, 'pheasant')]).toEqual([false, false]);
      const b = openBattle(run, g, false);
      b.over = over;
      closeBattle(run, b, g);
      expect([met(run, 'hopper'), met(run, 'pheasant'), met(run, 'squirrel')], over).toEqual([true, true, false]);
    }
  });

  it('주인과 싸워 보았으면 그 곁에 있던 것도 안다', () => {
    const run = squad('mage', 20);
    expect(met(run, 'orb')).toBe(false);
    tally(run, 'kill:imugi');
    expect(met(run, 'orb')).toBe(true);
  });

  it('이기지 못한 싸움에서 잡은 몹은 세지 않는다', () => {
    const run = enter(newRun('mage', 3), 0);
    const g = place(run, ['hopper', 'hopper']);
    const b = openBattle(run, g, false);
    Object.assign(b, { over: 'lose', slain: ['hopper'] });
    closeBattle(run, b, g);
    expect(count(run, 'kill:hopper')).toBe(0);
  });

  it('같은 주인에게 거듭 지면 주인도 지치고, 이기면 처음으로 돌아간다', () => {
    const run = outfit(squad('warrior', 15), 2);
    const lose = (): number => {
      const g = place(run, ['gumiho']);
      const b = openBattle(run, g, false);
      const hp = b.units.find((u) => u.mob === 'gumiho')!.maxHp;
      b.over = 'lose';
      closeBattle(run, b, g);
      return hp;
    };
    const hp = Array.from({ length: 8 }, lose);
    expect(hp[1]).toBeLessThan(hp[0]!);
    expect(hp[7]! / hp[0]!).toBeCloseTo(0.7, 2);
    win(run, place(run, ['gumiho']));
    expect(lose()).toBe(hp[0]);
  });

  it('매운맛에서는 거듭 져도 봐주지 않는다', () => {
    const run = squad('warrior', 15, 7, 'spicy');
    tally(run, 'lose:gumiho', 9);
    expect(openBattle(run, place(run, ['gumiho']), false).tired).toBe(0);
  });

  it('싸우는 동안 쓴 물건은 싸움이 끝나야 줄어든다', () => {
    const run = enter(squad('warrior', 9), 0);
    const g = place(run, ['hopper']);
    const before = run.bag.meat;
    const b = openBattle(run, g, false);
    b.bag.meat -= 1;
    // 이때 닫으면 싸우기 전으로 돌아간다
    expect(run.bag.meat).toBe(before);
    b.over = 'lose';
    closeBattle(run, b, g);
    expect(run.bag.meat).toBe(before - 1);
  });

  it('한 바퀴를 돌면 사냥터의 모든 층이 열려 있고, 앞의 왕을 이겨야 생기는 곳만 모른다', () => {
    const run = squad('warrior', 25);
    expect(knownRegions(run)).toEqual(openRegions(run));
    expect(FLOORS.filter((_, d) => unlocked(run, d))).toHaveLength(1);
    nextLoop(run);
    expect(openRegions(run)).toEqual(REGION_IDS);
    expect(FLOORS.filter((_, d) => !unlocked(run, d))).toEqual([]);
    // 앞의 왕을 이겨야 열리는 곳은 아직 모른다
    expect(knownRegions(run)).toEqual([...REGION_IDS, ...DEN_IDS.filter((id) => !denOf(id).after)]);
  });

  it('한 층뿐인 사냥터에는 층을 적지 않는다', () => {
    const run = squad('warrior', 25);
    FLOORS.forEach((f, i) => {
      enter(run, i);
      const { name } = REGIONS[f.region];
      expect(placeOf(run)).toBe(FLOORS.filter((x) => x.region === f.region).length > 1 ? `${name} ${f.stage + 1}층` : name);
    });
  });

  it('쌓인 기세는 다음 싸움으로 이어진다', () => {
    const run = enter(squad('warrior', 9), 0);
    const g = place(run, ['hopper']);
    const b = openBattle(run, g, false);
    b.momentum = 47.6;
    b.over = 'flee';
    closeBattle(run, b, g);
    expect(openBattle(run, g, false).momentum).toBe(47);
  });
});

describe('불가살이의 첫 판', () => {
  const zeros = (run: Run): number => {
    const b = openBattle(run, lord(run), false);
    return b.units.find((u) => u.mob === 'bulgasari')!.maxHp;
  };

  it('한 번 고친 뒤에는 다시 싸워도, 다음 바퀴에도 0이 붙어 있지 않다', () => {
    const run = enter(squad('warrior', 25), last);
    const broken = zeros(run);
    run.flags.push('void-fixed');
    expect(zeros(run)).toBe(broken / 10);
    const next = squad('warrior', 25);
    nextLoop(next);
    expect(openBattle(enter(next, last), lord(next), false).units.find((u) => u.mob === 'bulgasari')!.form).toBe(1);
  });

  it('고치기 전에 싸우다 닫았으면 사람들이 오는 장면을 처음부터 다시 보여 준다', () => {
    const run = enter(squad('warrior', 25), last);
    const names = { at: 'battle', id: 'void-names' } as const;
    markSeen(run, sceneFor(run, names)!);
    expect(sceneFor(run, names)).toBeNull();
    openBattle(run, lord(run), false);
    expect(sceneFor(run, names)).not.toBeNull();
    // 다 고친 뒤에 졌을 때는 되풀이하지 않는다
    markSeen(run, sceneFor(run, names)!);
    run.flags.push('void-fixed');
    openBattle(run, lord(run), false);
    expect(sceneFor(run, names)).toBeNull();
  });
});

describe('완주', () => {
  it.each(CLASS_IDS)('%s: 보통 난이도로 처음부터 결말까지 갈 수 있다', (cls) => {
    const run = newRun(cls, 20);
    let falls = 0;
    FLOORS.forEach((d, depth) => {
      // 문은 바로 다음 층으로만 이어진다
      expect(run.reached, d.id).toBeGreaterThanOrEqual(depth - (d.stage === 0 ? 0 : 1));
      if (d.stage === 0) errands(run);
      enter(run, depth);
      falls += clearFloor(run);
      expect(beaten(run, floorOf(run).region), d.id).toBe(d.last);
      expect(isRun(copy(run)), `${d.id} 저장본`).toBe(true);
    });
    expect(cleared(run)).toBe(true);
    expect(run.party).toHaveLength(4);
    expect(leader(run).level).toBeGreaterThanOrEqual(25);
    expect(run.party.every((h) => h.rank === 2)).toBe(true);
    expect(falls, '되살아난 횟수').toBeLessThan(20);
  }, 40_000);
});

describe('난수', () => {
  it('같은 씨앗이면 같은 싸움이 된다', () => {
    const play = (): string => {
      const run = enter(newRun('warrior', 77), 0);
      const b = openBattle(run, pack(run), false);
      const foe = b.units.find((u) => u.side === 'enemy')!.uid;
      return JSON.stringify(resolveRound(b, { me: { stance: 'normal', cmd: { kind: 'attack', target: foe } } }));
    };
    expect(play()).toBe(play());
  });
});
