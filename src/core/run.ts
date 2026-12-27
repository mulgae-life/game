import { BUILDS, CLASSES, START_LEVEL } from '../data/classes';
import { DEN_IDS, KING_CHARMS, denOf } from '../data/dens';
import { ALL_FLOORS, FLOORS, REGIONS, REGION_IDS, densIn, firstFloor, floorsOf, isDen, type FloorDef, type RegionDef } from '../data/floors';
import { FIELD_ITEMS, ITEMS, ITEM_IDS } from '../data/items';
import { BOSS_IDS, MOBS, escortOf, isBoss, isLord, keeperOf } from '../data/mobs';
import { SKILLS } from '../data/skills';
import { GUESTS, guestOf } from '../data/story/guests';
import { GM_NOTE, LATE, NOTES, noteOf } from '../data/story/notes';
import type { QuestId } from '../data/quests';
import type { FeatId } from '../data/feats';
import { WISH } from '../data/wishes';
import { startBattle } from './battle';
import { makeField, walkable, type Field, type MobGroup } from './field';
import { gearStep, rollGear, stepOf } from './loot';
import { buildFlag, equip, keepShare, knownSkills, makeHero, planOf, statsOf, suggest, writeBack } from './party';
import { chance, int, makeRng, pick, type Rng } from './rng';
import { TOWN_START, townField, townFolk, type Crowd, type Folk } from './town';
import type { Bag, Battle, BossId, CharmId, ClassId, DenId, Difficulty, Dir, Gear, Hero, ItemId, LordId, MobId, Pt, RegionId, SkillId, StoryRegion, WishKind } from './types';

export const SAVE_VERSION = 2;

/** 돌탑에 빈 소원. 몇 번의 전투 동안 이어진다 */
export interface Wish {
  kind: WishKind;
  left: number;
}

export interface QuestState {
  done: boolean;
}

/** 한 판의 모든 상태. 그대로 JSON으로 저장한다 */
export interface Run {
  version: number;
  rng: Rng;
  difficulty: Difficulty;
  loop: number;
  place: 'town' | 'field';
  /** 지금 있거나 마지막으로 들어간 층. ALL_FLOORS의 번호다 */
  depth: number;
  /** 이야기를 따라 갈 수 있는 가장 깊은 층. FLOORS의 번호다 */
  reached: number;
  /** 이번 바퀴에 잡은 주인과 왕 */
  beaten: BossId[];
  party: Hero[];
  coins: number;
  bag: Bag;
  /** 주웠지만 아직 끼거나 팔지 않은 장비. 고르는 도중에 창이 닫혀도 잃지 않게 저장한다 */
  loot: Gear[];
  charms: CharmId[];
  field: Field;
  pos: Pt;
  facing: Dir;
  momentum: number;
  wish: Wish | null;
  /** 이번 층의 서낭당에서 이미 쉬었는지 */
  prayed: boolean;
  /** 주운 쪽지와 답장한 쪽지 */
  notes: string[];
  replied: string[];
  quests: Partial<Record<QuestId, QuestState>>;
  feats: FeatId[];
  /** 무엇을 몇 번 했는지. 의뢰, 도감, 기록이 함께 본다 */
  tally: Record<string, number>;
  /** 본 장면, 고른 답, 고른 갈래와 짜임, 이미 알린 것, 아직 건네지 않은 것 */
  flags: string[];
  /** 놀이 시간(초) */
  seconds: number;
}

export const floorOf = (run: Run): FloorDef => ALL_FLOORS[run.depth]!;
export const regionOf = (run: Run): RegionDef => REGIONS[floorOf(run).region];
export const leader = (run: Run): Hero => run.party[0]!;
/** 지금 있는 곳의 이름. 한 층뿐인 사냥터에는 층을 적지 않는다 */
export function placeOf(run: Run): string {
  if (run.place === 'town') return '버들골';
  const { region, stage } = floorOf(run);
  return `${REGIONS[region].name}${floorsOf(region).length > 1 ? ` ${stage + 1}층` : ''}`;
}
export const flagged = (run: Run, flag: string): boolean => run.flags.includes(flag);
export const count = (run: Run, key: string): number => run.tally[key] ?? 0;

export function raiseFlag(run: Run, flag: string): void {
  if (!run.flags.includes(flag)) run.flags.push(flag);
}
export function lowerFlag(run: Run, flag: string): void {
  run.flags = run.flags.filter((f) => f !== flag);
}

export function tally(run: Run, key: string, n = 1): void {
  run.tally[key] = count(run, key) + n;
}

/** 이 사냥터의 주인을 이번 바퀴에 잡았는지 */
export const beaten = (run: Run, region: RegionId): boolean => run.beaten.includes(REGIONS[region].boss);
/** 이번 바퀴에 잡은 큰 사냥터의 주인 수. 이야기는 이 수를 따라 흐른다 */
export const lordsDown = (run: Run): number => run.beaten.filter(isLord).length;
/** 첫 바퀴에 하늘문만 남은 밤인지. 마을 사람들이 평소와 다르다 */
export const lastNight = (run: Run): boolean => run.loop === 0 && lordsDown(run) === BOSS_IDS.length - 1;
/** 마지막 주인까지 잡아 이 바퀴가 끝났는지 */
export const cleared = (run: Run): boolean => run.beaten.includes('bulgasari');
/** 층의 문턱을 넘어 들어갈 수 있는 큰 사냥터 */
export const openRegions = (run: Run): StoryRegion[] => REGION_IDS.filter((r) => firstFloor(r) <= run.reached);
/** 이 바퀴까지 생긴 사냥터인지. 아직 생기지 않은 곳은 있다는 말도 하지 않는다 */
const made = (run: Run | null, id: RegionId): boolean => (REGIONS[id].since ?? 0) <= (run?.loop ?? 0);
export const madeRegions = (run: Run | null): RegionId[] => [...REGION_IDS, ...DEN_IDS].filter((id) => made(run, id));
/** 이 큰 사냥터의 둘레에 지금 있는 곁 사냥터 */
export const densAt = (run: Run | null, land: RegionId): DenId[] => densIn(land).filter((id) => made(run, id));
/** 이 사냥터가 생긴 뒤로 몇 바퀴째인지. 몹의 레벨은 이 수를 따라 오른다 */
export const loopIn = (run: Run, region: RegionId): number => Math.max(0, run.loop - (REGIONS[region].since ?? 0));
/** 들어갈 수 있는 곁 사냥터. 딸린 큰 사냥터의 주인을 이번 바퀴에 이기면 열린다. 나중에 생긴 곳은 생긴 바퀴부터 열려 있다 */
export const openDens = (run: Run): DenId[] => DEN_IDS.filter((id) => (REGIONS[id].since === undefined ? beaten(run, denOf(id).land) : made(run, id)));
/** 이름을 아는 사냥터. 한 바퀴를 돌았으면 모두 안다 */
export const knownRegions = (run: Run): RegionId[] => (run.loop > 0 ? madeRegions(run) : [...openRegions(run), ...openDens(run)]);
/** 싸워 본 적이 있는 적. 주인이나 왕과 싸울 때만 나오는 것은 그 주인이나 왕과 함께 안다. meet를 적기 전의 저장본은 물리친 것과 진 것으로 안다 */
export function met(run: Run, mob: MobId): boolean {
  if (['meet', 'kill', 'lose'].some((k) => count(run, `${k}:${mob}`) > 0)) return true;
  const keeper = keeperOf(mob);
  return keeper !== undefined && met(run, keeper);
}

/** 사냥터의 차례에 맞춰 한 사람씩 합류한다. 만나는 이야기가 큰 사냥터마다 있으므로 곁 사냥터에서는 만나지 않는다 */
function mateFor(run: Run, d: FloorDef): ClassId | null {
  if (d.stage !== 0 || isDen(d.region) || REGIONS[d.region].tier + 2 <= run.party.length) return null;
  return CLASSES[leader(run).cls].mates.find((c) => !run.party.some((h) => h.cls === c)) ?? null;
}

/** 이 사냥터에서 아직 줍지 않은 쪽지 */
function looseNote(run: Run, region: RegionId): string | null {
  const left = NOTES.filter((n) => n.region === region && !run.notes.includes(n.id));
  return left.length > 0 ? pick(run.rng, left).id : null;
}

export function newRun(cls: ClassId, seed: number, name = '나', difficulty: Difficulty = 'normal'): Run {
  return {
    version: SAVE_VERSION, rng: makeRng(seed), difficulty, loop: 0, place: 'town', depth: 0, reached: 0, beaten: [], party: [makeHero(cls, 'me', undefined, name)],
    coins: 0, bag: { meat: 3, wine: 2, ginseng: 0, talisman: 0, acorn: 0 }, loot: [], charms: [], field: townField(), pos: { ...TOWN_START }, facing: 'down',
    momentum: 0, wish: null, prayed: false, notes: [], replied: [], quests: {}, feats: [], tally: {}, flags: [], seconds: 0,
  };
}

/** 답장을 받고 마을에 돌아와 있는 사람 */
export const returned = (run: Run): string[] => run.replied.filter((id) => run.loop > 0 || cleared(run) || !LATE.includes(id));

/** 마을에 와 있는 사람들. 첫 주인을 잡으면 직업이 같은 이용자가 남고, 이야기가 끝나면 주인들도 놀러 온다 */
function crowdOf(run: Run): Crowd {
  const { cls } = leader(run);
  const dragon = flagged(run, 'dragon');
  const over = run.loop > 0 || cleared(run);
  // 이야기가 끝나면 운영자와 마지막 싸움에 온 사람들도 마을에 있다. 자리가 모자라면 뒤쪽부터 빠진다
  const users = over ? [...new Set([GM_NOTE, 'dad', 'son', ...LATE, ...returned(run), ...GUESTS.map((g) => g.id)])] : returned(run);
  return {
    stay: lordsDown(run) > 0 || run.loop > 0 ? { cls, name: CLASSES[cls].nick } : null,
    users: users.map((id) => ({ id, name: guestOf(id)?.name ?? noteOf(id).who })),
    lords: over ? BOSS_IDS.map((id) => (id === 'imugi' && dragon ? { id: 'dragon', name: '용' } : { id, name: MOBS[id].name })) : [],
  };
}

/** 지금 마을에 서 있는 사람과 자리 */
export const folkOf = (run: Run): Folk[] => townFolk(crowdOf(run));

/** 마을을 지금의 배치와 모인 사람에 맞춰 새로 세운다. 선 자리는 그대로 두되, 막혔으면 들머리로 옮긴다 */
export function resettle(run: Run): void {
  run.field = townField(crowdOf(run));
  if (!walkable(run.field, run.pos.x, run.pos.y)) run.pos = { ...TOWN_START };
}

export function goTown(run: Run): Run {
  run.place = 'town';
  resettle(run);
  run.pos = { ...TOWN_START };
  run.facing = 'down';
  return run;
}

/** 사냥터의 층에 들어간다. 지도와 몹이 새로 정해진다 */
export function enter(run: Run, depth: number): Run {
  const d = ALL_FLOORS[depth];
  if (!d) throw new Error(`없는 층입니다: ${depth}`);
  const { boss } = REGIONS[d.region];
  run.place = 'field';
  run.depth = depth;
  if (!isDen(d.region)) run.reached = Math.max(run.reached, depth);
  run.field = makeField(run.rng, d, {
    mate: mateFor(run, d),
    boss: d.last && !run.beaten.includes(boss) ? [boss, ...escortOf(boss)] : [],
    note: looseNote(run, d.region),
  });
  run.pos = { ...run.field.start };
  run.facing = 'down';
  run.prayed = false;
  return run;
}

export function joinMate(run: Run): Hero | null {
  const m = run.field.mate;
  if (!m) return null;
  const h = makeHero(m.cls, `mate-${m.cls}`, leader(run).level);
  run.party.push(h);
  run.field.mate = null;
  // 첫 동료와의 합격기는 소개한 김에 바로 다음 싸움에서 써 보게 한다
  if (run.party.length === 2) run.momentum = Math.max(run.momentum, 97);
  return h;
}

// ───────── 회복 ─────────

/** 걷는 동안 조금씩 기운을 되찾는다 */
export function stepRegen(run: Run): void {
  tally(run, 'step');
  if (count(run, 'step') % 2) return;
  for (const h of run.party) {
    const s = statsOf(h);
    h.hp = Math.min(s.maxHp, h.hp + Math.max(1, Math.round(s.maxHp * 0.007)));
    h.mp = Math.min(s.maxMp, h.mp + Math.max(1, Math.round(s.maxMp * 0.009)));
  }
}

export function healAll(run: Run): void {
  for (const h of run.party) {
    const s = statsOf(h);
    h.hp = s.maxHp;
    h.mp = s.maxMp;
  }
}

/** 서낭당에서는 층마다 한 번 쉰다 */
export function pray(run: Run): boolean {
  if (run.prayed) return false;
  run.prayed = true;
  healAll(run);
  return true;
}

/** 이 물건으로 채워질 것이 있는지 */
export function helps(h: Hero, item: ItemId): boolean {
  const s = statsOf(h);
  const { hp, mp } = ITEMS[item];
  return (hp !== undefined && h.hp < s.maxHp) || (mp !== undefined && h.mp < s.maxMp);
}

/** 사냥터에서 물건 쓰기 */
export function useOnField(run: Run, item: ItemId, uid: string): boolean {
  const h = run.party.find((x) => x.uid === uid);
  if (!h || run.bag[item] <= 0 || !FIELD_ITEMS.includes(item) || !helps(h, item)) return false;
  const s = statsOf(h);
  const { hp = 0, mp = 0 } = ITEMS[item];
  run.bag[item] -= 1;
  h.hp = Math.min(s.maxHp, h.hp + Math.round(s.maxHp * hp));
  h.mp = Math.min(s.maxMp, h.mp + Math.round(s.maxMp * mp));
  return true;
}

// ───────── 전투 ─────────

/** 답장을 보고 돌아온 이용자 수. 마지막 싸움에서 거든다 */
export const helpers = (run: Run): number => run.replied.length;

/** 같은 주인에게 질 때마다 주인도 이만큼씩 지친다 */
export const TIRED = { step: 0.06, most: 0.3 };
/** 이긴 뒤에 저절로 돌아오는 몫. 쓰러졌던 사람은 up만큼의 체력으로 일어난다 */
export const AFTER = { hp: 0.05, mp: 0.1, up: 0.3 };
/** 모두 쓰러졌을 때 잃는 돈의 몫 */
export const TOLL = 0.2;

/** 여러 번 진 사람이 막히지 않게 한다. 매운맛에서는 봐주지 않는다 */
export const tiredOf = (run: Run, boss: BossId): number => (run.difficulty === 'spicy' ? 0 : Math.min(TIRED.most, count(run, `lose:${boss}`) * TIRED.step));

/** 불가살이를 고치기 전에 나오는 장면 */
const VOID_SCENES = ['void-confess', 'void-names', 'void-lords', 'void-fixed'].map((id) => `scene:${id}`);

export function openBattle(run: Run, g: MobGroup, ambush: boolean): Battle {
  const boss = g.boss ? (g.mobs.find(isBoss) ?? null) : null;
  // 고치기 전에는 지는 일이 없다. 그런데 이미 본 장면이 있으면 싸우다 창을 닫은 것이라 처음부터 다시 보여 준다
  if (boss === 'bulgasari' && !flagged(run, 'void-fixed')) run.flags = run.flags.filter((f) => !VOID_SCENES.includes(f));
  return startBattle({
    rng: run.rng, floor: floorOf(run).id, heroes: run.party, mobs: g.mobs, bag: { ...run.bag }, boss, ambush, loop: loopIn(run, regionOf(run).id), difficulty: run.difficulty,
    momentum: run.momentum, helpers: helpers(run), friends: run.replied.filter((id) => id !== GM_NOTE), dragon: flagged(run, 'dragon'), tired: boss ? tiredOf(run, boss) : 0, wish: run.wish?.kind ?? null, purse: run.coins, mended: run.loop > 0 || flagged(run, 'void-fixed'), flags: run.flags,
  });
}

/** 바로 주머니에 들어가는 것. 장비는 run.loot에 쌓인다 */
export interface Spoils {
  coins: number;
  acorn: number;
  items: Partial<Record<ItemId, number>>;
}

function pocket(run: Run, got: Spoils): Spoils {
  run.coins += got.coins;
  run.bag.acorn += got.acorn;
  for (const id of ITEM_IDS) run.bag[id] += got.items[id] ?? 0;
  tally(run, 'coins', got.coins);
  return got;
}

/** 전투 결과를 반영한다. 이겼으면 전리품을 돌려준다 */
export function closeBattle(run: Run, b: Battle, g: MobGroup): Spoils | null {
  // 싸우다 닫으면 처음부터 다시 싸우므로, 쓴 물건과 소원은 끝난 뒤에 줄어든다
  tally(run, 'battle');
  for (const mob of new Set(g.mobs)) tally(run, `meet:${mob}`);
  run.bag = b.bag;
  if (run.wish && --run.wish.left <= 0) run.wish = null;
  for (const h of run.party) {
    const u = b.units.find((x) => x.uid === h.uid);
    if (!u) continue;
    writeBack(h, u);
  }
  followPlans(run);
  run.momentum = Math.floor(b.momentum);
  // 도둑이 벌어들인 것보다 많이 들고 달아났으면 가진 돈이 준다
  run.coins = Math.max(0, run.coins + Math.min(0, b.coins));
  if (b.over === 'flee') {
    // 숨을 고르며 화면을 살필 틈을 준다
    g.calm = 16;
    run.party.forEach((h) => (h.hp = Math.max(h.hp, 1)));
    return null;
  }
  if (b.over !== 'win') {
    if (b.boss) tally(run, `lose:${b.boss}`);
    return null;
  }

  for (const mob of b.slain) {
    tally(run, 'kill');
    tally(run, `kill:${mob}`);
  }
  // 왕에게 불려 나올 때만 볼 수 있는 것은 얻을 것이 없어도 도감에는 센다. 산삼 잎은 건드리면 쓰러지지 않고 진다
  for (const u of b.units) if (u.mem.hollow && (u.hp <= 0 || u.mem.spent) && keeperOf(u.mob!)) tally(run, `kill:${u.mob}`);
  run.field.groups = run.field.groups.filter((x) => x.id !== g.id);
  const got: Spoils = { coins: Math.max(0, b.coins), acorn: 0, items: {} };
  for (const mob of b.slain) {
    const m = MOBS[mob];
    if (chance(run.rng, m.drop?.acorn ?? 0)) got.acorn += int(run.rng, 1, 3);
    for (const id of ITEM_IDS) if (chance(run.rng, m.drop?.[id] ?? 0)) got.items[id] = (got.items[id] ?? 0) + 1;
    if (chance(run.rng, m.gear)) run.loot.push(roll(run, isBoss(mob)));
  }
  if (g.boss) beatBoss(run, b, got);
  // 쓰러졌던 동료는 전투가 끝나면 털고 일어난다
  for (const h of run.party) {
    const s = statsOf(h);
    h.hp = h.hp <= 0 ? Math.round(s.maxHp * AFTER.up) : Math.min(s.maxHp, h.hp + Math.round(s.maxHp * AFTER.hp));
    h.mp = Math.min(s.maxMp, h.mp + Math.round(s.maxMp * AFTER.mp));
  }
  return pocket(run, got);
}

function beatBoss(run: Run, b: Battle, got: Spoils): void {
  if (!b.boss) throw new Error('주인이 없는 싸움입니다');
  if (!run.beaten.includes(b.boss)) run.beaten.push(b.boss);
  run.tally[`lose:${b.boss}`] = 0;
  run.loot.push(roll(run, true));
  const charm = charmFrom(b.boss);
  if (!run.charms.includes(charm)) {
    run.charms.push(charm);
    raiseFlag(run, `owe:${charm}`);
  }
  if (!isLord(b.boss)) return;
  got.items.ginseng = (got.items.ginseng ?? 0) + 1;
  // 한 번 훑어서는 두 장까지만 줍는다. 다 끝낸 사냥터에 숙제로 남지 않게 주인 자리에서 한 장을 더 준다
  const note = b.boss === 'bulgasari' ? null : looseNote(run, regionOf(run).id);
  if (note) {
    run.notes.push(note);
    raiseFlag(run, `owe:${note}`);
  }
  run.reached = Math.max(run.reached, Math.min(run.depth + 1, FLOORS.length - 1));
}

/** 큰 사냥터의 주인마다 주는 노리개 */
export const CHARM_OF: Record<LordId, CharmId> = {
  tusk: 'tusk', ratlord: 'gat', gumiho: 'foxbead', dokkaebi: 'gamtu', reaper: 'deathcoin', imugi: 'pearl', bulgasari: 'ironscale',
};
/** 이 주인이나 왕이 주는 노리개 */
export const charmFrom = (id: BossId): CharmId => (isLord(id) ? CHARM_OF[id] : KING_CHARMS[id]);

/** 비어 있거나 오래된 자리일수록 새 장비가 잘 나온다. 운이 나빠 한 사람만 맨몸으로 남지 않게 한다 */
function roll(run: Run, boss: boolean): Gear {
  const { tier } = regionOf(run);
  const here = gearStep(tier, run.loop);
  return rollGear(run.rng, {
    tier, loop: run.loop, classes: run.party.map((h) => h.cls), boss,
    need: (cls, slot) => {
      // 아직 정리하지 않은 것 가운데 같은 자리의 것이 있으면 다른 자리를 채운다
      if (run.loot.some((g) => g.cls === cls && g.slot === slot)) return 0.2;
      const worn = run.party.find((h) => h.cls === cls)?.[slot];
      return worn ? 1 + Math.min(3, Math.max(0, here - stepOf(worn))) : 5;
    },
  });
}

/** 싸우며 배웠지만 아직 알리지 않은 주인공의 기술. 빈 자리가 있으면 이미 끼워져 있다 */
export function freshSkills(run: Run): SkillId[] {
  const h = leader(run);
  return knownSkills(h.cls, h.level).filter((id) => SKILLS[id].learn > START_LEVEL && !flagged(run, `skill:${id}`));
}

// ───────── 줍기와 들르기 ─────────

/** 상자에서 나온 무리의 번호는 여기서부터 센다 */
const MIMIC_ID = 1000;

/** 상자 앞에서 싸워야 할 무리. 달아났다가 다시 와도 그 무리가 지키고 있다 */
export function chestGuard(run: Run, i: number): MobGroup | null {
  if (run.field.chests[i]?.mimic) return wakeMimic(run, i);
  return run.field.groups.find((g) => g.id === MIMIC_ID + i) ?? null;
}

export function openChest(run: Run, i: number): Spoils | null {
  const c = run.field.chests[i];
  if (!c || c.open || c.mimic || run.field.groups.some((g) => g.id === MIMIC_ID + i)) return null;
  c.open = true;
  tally(run, 'chest');
  const tier = gearStep(regionOf(run).tier, run.loop);
  run.loot.push(roll(run, false));
  return pocket(run, { coins: Math.round(int(run.rng, 12, 26) * (1 + tier)), acorn: 0, items: { meat: int(run.rng, 0, 2), wine: int(run.rng, 0, 1), talisman: chance(run.rng, 0.35) ? 1 : 0 } });
}

/** 상자 속에 숨어 있던 것이 덤빈다. 이기면 상자를 열 수 있다 */
export function wakeMimic(run: Run, i: number): MobGroup {
  const c = run.field.chests[i];
  const { mimic } = regionOf(run);
  if (!c?.mimic || !mimic) throw new Error('덤빌 상자가 아닙니다');
  c.mimic = false;
  const g: MobGroup = { id: MIMIC_ID + i, x: c.x, y: c.y, mobs: [...mimic.mobs], boss: false, dir: 'down', chasing: false, calm: 0 };
  run.field.groups.push(g);
  return g;
}

export function drinkSpring(run: Run, i: number): boolean {
  const s = run.field.spots[i];
  if (!s || s.used || s.kind !== 'spring') return false;
  s.used = true;
  tally(run, 'spring');
  healAll(run);
  return true;
}

export function stackCairn(run: Run, i: number, kind: WishKind): boolean {
  const s = run.field.spots[i];
  if (!s || s.used || s.kind !== 'cairn') return false;
  s.used = true;
  tally(run, 'cairn');
  run.wish = { kind, left: WISH.fights };
  return true;
}

/** 쪽지를 줍는다. 주운 쪽지의 번호를 돌려준다 */
export function pickNote(run: Run, i: number): string | null {
  const s = run.field.spots[i];
  if (!s || s.used || s.kind !== 'note' || !s.note) return null;
  s.used = true;
  if (!run.notes.includes(s.note)) run.notes.push(s.note);
  // 주운 자리에는 아무것도 남지 않는다
  run.field.block[s.y * run.field.w + s.x] = 0;
  return s.note;
}

export function replyNote(run: Run, id: string): void {
  if (!run.notes.includes(id)) throw new Error(`줍지 않은 쪽지입니다: ${id}`);
  if (!run.replied.includes(id)) run.replied.push(id);
}

/** 이 장비를 쓸 사람 */
export function wearer(run: Run, g: Gear): Hero {
  const h = run.party.find((x) => x.cls === g.cls);
  if (!h) throw new Error('쓸 사람이 없는 장비입니다');
  return h;
}

/** 주운 장비 하나를 끼거나 판다. 끼면 쓰던 것을 판다 */
export function takeLoot(run: Run, use: boolean): void {
  const g = run.loot.shift();
  if (!g) throw new Error('주운 장비가 없습니다');
  const sold = use ? equip(wearer(run, g), g) : g;
  if (sold) run.coins += sold.price;
}

/** 노리개를 단다. 다른 사람이 달고 있었으면 서로 바꾼다 */
export function wearCharm(run: Run, uid: string, id: CharmId | null): void {
  const h = run.party.find((x) => x.uid === uid);
  if (!h) throw new Error(`일행에 없는 사람입니다: ${uid}`);
  if (id && !run.charms.includes(id)) throw new Error(`갖고 있지 않은 노리개입니다: ${id}`);
  const other = id ? run.party.find((x) => x.charm === id && x.uid !== uid) : undefined;
  const old = h.charm;
  if (other) keepShare(other, () => (other.charm = old));
  keepShare(h, () => (h.charm = id));
}

/** 손수 끼워 준 적이 없는 동료는 권하는 짜임을 따른다. 새 기술을 배웠을 때와, 권하는 짜임이 달라진 판을 이어 할 때 맞춘다 */
export function followPlans(run: Run): void {
  for (const h of run.party) if (h.uid !== 'me' && !h.picked) h.slots = suggest(h.cls, h.level, run.flags);
}

/** 권하는 짜임대로 끼운다. 동료는 새 기술을 배워도 이 짜임을 따라 저절로 바꿔 끼운다 */
export function takeBuild(run: Run, h: Hero, i: number): void {
  BUILDS[h.cls].forEach((_, n) => lowerFlag(run, buildFlag(h.cls, n)));
  if (i > 0) raiseFlag(run, buildFlag(h.cls, i));
  h.slots = planOf(h.cls, h.level, i);
  h.picked = false;
}

// ───────── 쓰러짐과 다음 바퀴 ─────────

/** 모두 쓰러졌을 때. 서낭당에서 되살아나고 돈을 조금 잃는다. stay면 잃는 것 없이 쓰러진 자리에서 일어난다 */
export function revive(run: Run, stay = false): number {
  const lost = stay ? 0 : Math.floor(run.coins * TOLL);
  run.coins -= lost;
  tally(run, 'fall');
  if (!stay) {
    run.pos = { ...run.field.start };
    run.facing = 'down';
  }
  healAll(run);
  // 되살아난 자리에서 같은 무리에게 바로 다시 붙잡히지 않게 한다
  for (const g of run.field.groups) Object.assign(g, { chasing: false, calm: 8 });
  return lost;
}

/** 이야기를 마친 뒤 더 강해진 세계의 마을로 돌아간다. 사람과 장비, 모은 것은 그대로다 */
export function nextLoop(run: Run): void {
  run.loop += 1;
  run.depth = 0;
  run.reached = 0;
  run.beaten = [];
  run.wish = null;
  healAll(run);
  goTown(run);
}
