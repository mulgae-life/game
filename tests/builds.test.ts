import { describe, expect, it } from 'vitest';
import { closeBattle, followPlans, newRun, nextLoop, openBattle, raiseFlag, takeBuild } from '../src/core/run';
import { awaited, buildFlag, buildOf, knownSkills, linksOf, makeHero, planOf, suggest } from '../src/core/party';
import type { MobGroup } from '../src/core/field';
import { BUILDS, CLASS_IDS, CLASSES, SLOTS, START_LEVEL } from '../src/data/classes';
import { LINK_IDS } from '../src/data/links';
import { SKILLS } from '../src/data/skills';

const TOP = Math.max(...Object.values(SKILLS).map((s) => s.learn));
const EACH = CLASS_IDS.flatMap((cls) => BUILDS[cls].map((build, i) => ({ cls, build, i })));

describe('권하는 짜임', () => {
  it('짜임마다 그 직업의 기술이 빠짐없이 한 번씩 적혀 있다', () => {
    for (const { cls, build } of EACH) expect([...build.order].sort(), build.name).toEqual([...CLASSES[cls].skills].sort());
  });

  it('어느 레벨에서나 배운 기술로 채울 수 있는 만큼 채운다', () => {
    for (const { cls, build, i } of EACH) {
      for (let level = START_LEVEL; level <= TOP + 1; level++) {
        const slots = planOf(cls, level, i);
        const known = CLASSES[cls].skills.filter((id) => SKILLS[id].learn <= level);
        expect(slots, `${build.name} ${level}`).toHaveLength(Math.min(SLOTS, known.length));
        expect(slots.every((id) => known.includes(id)), `${build.name} ${level}`).toBe(true);
      }
    }
  });

  it('고를 것이 생기면 어느 레벨에서나 셋이 서로 다르고, 저마다 때리는 기술이 있다', () => {
    for (const cls of CLASS_IDS) {
      for (let level = START_LEVEL; level <= TOP; level++) {
        if (knownSkills(cls, level).length <= SLOTS) continue;
        const sets = BUILDS[cls].map((_, i) => planOf(cls, level, i).sort().join());
        expect(new Set(sets).size, `${cls} ${level}`).toBe(BUILDS[cls].length);
      }
    }
    for (const { cls, i, build } of EACH.filter((x) => x.cls !== 'taoist')) expect(planOf(cls, TOP, i).some((id) => SKILLS[id].blow || SKILLS[id].follows), build.name).toBe(true);
  });

  it('처음 권하는 짜임끼리는 이어지는 연계가 늘 있고, 짜임을 섞으면 여섯 연계가 모두 나온다', () => {
    const all = CLASS_IDS.map((cls) => BUILDS[cls].map((_, i) => ({ cls, rank: 0 as const, slots: planOf(cls, TOP, i) })));
    for (let level = SKILLS.dance.learn; level <= TOP; level++) expect(linksOf(CLASS_IDS.map((cls) => ({ cls, rank: 0 as const, slots: planOf(cls, level, 0) })), []).length, `${level}`).toBeGreaterThan(0);
    const [a, b, c, d] = all;
    const seen = new Set(a!.flatMap((w) => b!.flatMap((x) => c!.flatMap((y) => d!.flatMap((z) => linksOf([w, x, y, z], []).map((l) => l.id))))));
    expect([...seen].sort()).toEqual([...LINK_IDS].sort());
  });

  it('고르지 않으면 첫째를 권하고, 고르면 그것을 권한다', () => {
    const run = newRun('warrior', 1);
    run.party.push(makeHero('mage', 'mate-mage', TOP));
    const [me, mage] = run.party as [(typeof run.party)[0], (typeof run.party)[0]];
    expect(suggest('mage', TOP)).toEqual(planOf('mage', TOP, 0));
    for (const i of [2, 1, 0]) {
      takeBuild(run, mage, i);
      expect(buildOf('mage', run.flags)).toBe(i);
      expect(mage.slots).toEqual(planOf('mage', TOP, i));
      expect(suggest('mage', TOP, run.flags)).toEqual(mage.slots);
      // 다른 사람의 짜임은 그대로다
      expect(buildOf(me.cls, run.flags)).toBe(0);
    }
  });

  it('권하는 짜임이 달라진 뒤에 이어 하면, 손대지 않은 동료만 새 짜임을 따른다', () => {
    const run = newRun('warrior', 1);
    run.party.push(makeHero('rogue', 'mate-rogue', TOP), makeHero('mage', 'mate-mage', TOP));
    const [me, rogue, mage] = run.party;
    // 전에 저장한 판에는 그때 권하던 기술이 끼워져 있다
    for (const h of run.party) h.slots = [...CLASSES[h.cls].skills].filter((id) => SKILLS[id].learn <= h.level).reverse().slice(0, SLOTS);
    mage!.picked = true;
    const [mine, hers] = [[...me!.slots], [...mage!.slots]];
    followPlans(run);
    expect(rogue!.slots).toEqual(planOf('rogue', TOP, 0));
    expect(me!.slots).toEqual(mine);
    expect(mage!.slots).toEqual(hers);
  });

  it('고른 짜임은 레벨이 올라 새 기술을 배우면 따라 바뀌고, 다음 바퀴에도 남는다', () => {
    const run = newRun('warrior', 1);
    run.party.push(makeHero('rogue', 'mate-rogue', 11));
    const rogue = run.party[1]!;
    takeBuild(run, rogue, 1);
    const g: MobGroup = { id: 1, x: 1, y: 1, mobs: ['rat'], boss: false, dir: 'down', chasing: false, calm: 0 };
    const fight = (level: number): void => {
      const b = openBattle(run, g, false);
      Object.assign(b.units.find((u) => u.uid === rogue.uid)!, { level });
      b.over = 'flee';
      closeBattle(run, b, g);
    };
    fight(SKILLS.venom.learn);
    expect(rogue.slots).toEqual(planOf('rogue', SKILLS.venom.learn, 1));
    expect(rogue.slots).toContain('venom');
    nextLoop(run);
    expect(run.flags).toContain(buildFlag('rogue', 1));
    // 손수 끼운 사람의 것은 건드리지 않는다
    rogue.picked = true;
    const mine = [...rogue.slots].reverse();
    rogue.slots = mine;
    raiseFlag(run, buildFlag('rogue', 2));
    fight(SKILLS.smoke.learn);
    expect(rogue.slots).toEqual(mine);
    // 권하는 짜임을 다시 눌러 주면 그때부터 또 따라 바뀐다
    takeBuild(run, rogue, 0);
    expect(planOf('rogue', SKILLS.vital.learn, 0)).not.toEqual(rogue.slots);
    fight(SKILLS.vital.learn);
    expect(rogue.slots).toEqual(planOf('rogue', SKILLS.vital.learn, 0));
  });

  it('짜임이 제대로 서려면 더 배워야 하는 기술을 먼저 배우는 것부터 알린다', () => {
    for (const { cls, i, build } of EACH) {
      const left = awaited(cls, START_LEVEL, i);
      expect(left, build.name).toEqual(build.order.slice(0, SLOTS).filter((id) => SKILLS[id].learn > START_LEVEL).sort((a, b) => SKILLS[a].learn - SKILLS[b].learn));
      expect(awaited(cls, TOP, i), build.name).toEqual([]);
    }
    expect(EACH.some(({ cls, i }) => awaited(cls, START_LEVEL, i).length > 1)).toBe(true);
  });
});
