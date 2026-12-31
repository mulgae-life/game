import { FEED, FIRST, bondStage } from '../data/buddies';
import { BUILDS, CLASSES, SPIRITS, START_LEVEL } from '../data/classes';
import { CAVE, caveLevel, caveMight, caveName, charmsAt, hallOf } from '../data/cave';
import { ALL_DENS, DEEP_DENS, DEN_IDS, KING_CHARMS, denHome, denOf, denWith, ringDens } from '../data/dens';
import { ALL_FLOORS, FLOORS, REGIONS, REGION_IDS, densIn, firstFloor, floorsOf, isDen, type FloorDef, type RegionDef } from '../data/floors';
import { habitIn } from '../data/craft';
import { charmOf } from '../data/gear';
import { FIELD_ITEMS, ITEMS, ITEM_IDS } from '../data/items';
import { HONORS, type HonorDef } from '../data/honors';
import { BOSS_IDS, MOBS, escortOf, facesOf, isBoss, isLord, keeperOf } from '../data/mobs';
import { SKILLS } from '../data/skills';
import { GUESTS, guestOf } from '../data/story/guests';
import { GM_NOTE, LATE, NOTES, noteOf } from '../data/story/notes';
import type { QuestId } from '../data/quests';
import { TOWN_YARD } from '../data/town';
import { SETTLERS } from '../data/tales';
import type { FeatId } from '../data/feats';
import { WISH } from '../data/wishes';
import { startBattle } from './battle';
import { don, gather, oddIn, pinStale, stockFloor, stow, type Haul } from './craft';
import { makeField, walkable, type Field, type MobGroup } from './field';
import { gearGain, gearStep, isHeirloom, priceOf, rollGear, stepAt, stepOf, type GearSource } from './loot';
import { buildFlag, heedFlag, keepShare, knownSkills, makeHero, outfit, spiritFlag, spiritsOf, statsOf, suggest, writeBack } from './party';
import { chance, int, makeRng, pick, type Rng } from './rng';
import { shutRoads } from './room';
import { TOWN_START, townField, townFolk, type Crowd, type Folk } from './town';
import type { Bag, Battle, BossId, Buddy, CharmId, ClassId, DenId, Difficulty, Dir, Gear, Hero, ItemId, LordId, MobId, Pt, RegionId, RingId, SkillId, SpiritId, StoryRegion, WishKind } from './types';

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
/** 지금 있는 호랑이굴의 층. 굴 밖이면 0이다. 굴 안에서 depth는 이 층이 빌린 사냥터의 층이다 */
export const caveOf = (run: Run): number => count(run, 'cave');
/** 마지막으로 나선 곳이 굴이라는 깃발. 더 이끌 곳이 없을 때 지도가 굴부터 편다 */
export const LAST_CAVE = 'cave:last';
/** 지금 있는 곳의 이름. 한 층뿐인 사냥터에는 층을 적지 않는다 */
export function placeOf(run: Run): string {
  if (run.place === 'town') return '버들골';
  if (caveOf(run) > 0) return caveName(caveOf(run));
  const { region, stage } = floorOf(run);
  return `${REGIONS[region].name}${floorsOf(region).length > 1 ? ` ${stage + 1}층` : ''}`;
}
/** 이 몹들을 그리는 데 그림이 드는 사냥터. 둔갑하는 왕은 빌릴 모습들의 것까지 든다 */
export const landsOf = (mobs: readonly MobId[]): RegionId[] => mobs.flatMap(facesOf).flatMap((m) => denHome(m) ?? []);
/** 지금 있는 곳을 그리는 데 그림이 드는 사냥터. 굴에는 여러 곳의 몹이 섞여 있고, 길동무는 멀리서 온 것일 수 있다 */
export function landsHere(run: Run): RegionId[] {
  const town = run.place === 'town';
  const buddy = buddyOf(run);
  const mobs = town ? idle(run) : run.field.groups.flatMap((g) => g.mobs);
  return [...new Set([...(town ? [] : [regionOf(run).id]), ...landsOf(buddy ? [...mobs, buddy] : mobs)])];
}
/** 지금 있는 곳에 싸우지 않고 서 있기만 하는 몹. 몸 그림 한 장이면 된다 */
export const sittersHere = (run: Run): MobId[] => (run.place === 'town' ? [honorOf(run)?.id ?? []].flat() : []);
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
/** 들어갈 수 있는 이야기의 층인지. 끝까지 본 뒤에는 모두 열려 있어, 가고 싶은 곳부터 간다 */
export const unlocked = (run: Run, depth: number): boolean => run.loop > 0 || depth <= run.reached;
/** 층의 문턱을 넘어 들어갈 수 있는 큰 사냥터 */
export const openRegions = (run: Run): StoryRegion[] => REGION_IDS.filter((r) => unlocked(run, firstFloor(r)));
/** 이 바퀴까지 생긴 사냥터인지. 아직 생기지 않은 곳과, 호랑이굴에서 아직 닿지 못한 곳은 있다는 말도 하지 않는다 */
function made(run: Run | null, id: RegionId): boolean {
  const { since = 0, after, deep } = REGIONS[id];
  if (deep) return run !== null && count(run, 'cave:best') >= deep;
  return since <= (run?.loop ?? 0) && (!after || (run !== null && count(run, `kill:${after}`) > 0));
}
export const madeRegions = (run: Run | null): RegionId[] => [...REGION_IDS, ...ALL_DENS].filter((id) => made(run, id));
/** 이 큰 사냥터의 둘레에 지금 있는 곁 사냥터 */
export const densAt = (run: Run | null, land: RegionId): DenId[] => densIn(land).filter((id) => made(run, id));
/** 따로 묶은 사냥터 가운데 지금 있는 곳. 열린 차례대로 */
export const ringAt = (run: Run | null, ring: RingId): DenId[] => ringDens(ring).filter((id) => made(run, id));
/** 이 사냥터가 생긴 뒤로 몇 바퀴째인지. 몹의 레벨은 이 수를 따라 오른다. 호랑이굴에만 있는 곳은 바퀴가 아니라 층을 따라 오른다 */
export const loopIn = (run: Run, region: RegionId): number => (REGIONS[region].deep ? 0 : Math.max(0, run.loop - (REGIONS[region].since ?? 0)));
/** 들어갈 수 있는 곁 사냥터. 이야기에서는 딸린 큰 사냥터의 주인을 이기면 열리고, 끝까지 본 뒤에는 생겨 있는 곳이 모두 열려 있다 */
export const openDens = (run: Run): DenId[] => DEN_IDS.filter((id) => made(run, id) && (run.loop > 0 || beaten(run, denOf(id).land)));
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

/** 답장을 받고 마을에 돌아와 있는 사람. 서기는 길에 묶인 사람이 아니라 일터에 있으므로 이야기가 끝난 뒤에야 센다 */
export const returned = (run: Run): string[] => run.replied.filter((id) => run.loop > 0 || cleared(run) || !(id === GM_NOTE || LATE.includes(id)));

/** 주인을 이만큼 이기면 서생원이 마을로 찾아온다 */
const CONFESSED = 5;
/** 열셋째 방석에 앉은 오늘의 이웃. 책력의 끝 칸에 이름을 적은 뒤부터 주막에서 잘 때마다 바뀐다 */
export const honorOf = (run: Run): HonorDef | null => (flagged(run, 'scene:zodiac-twelve') ? HONORS[count(run, 'honor') % HONORS.length]! : null);

/** 마을에 와 있는 사람들. 이야기가 끝나면 주인들도 놀러 온다 */
function crowdOf(run: Run): Crowd {
  const dragon = flagged(run, 'dragon');
  const over = run.loop > 0 || cleared(run);
  // 이야기가 끝나면 마지막 싸움에 온 사람들도 마을에 있다. 자리가 모자라면 뒤쪽부터 빠진다
  const users = over ? [...new Set(['dad', 'son', ...LATE, ...returned(run), ...GUESTS.map((g) => g.id)])] : returned(run);
  const honor = honorOf(run);
  // 서생원은 제 잘못을 털어놓으러 먼저 온다
  // 결말의 밤에는 콩이가 주인공 곁에 붙어 있고, 제 날에는 방석에 가 있다
  const lords = BOSS_IDS.filter((id) => !(id === 'bulgasari' && honor?.id === FIRST.mob) && (run.loop > 0 || (cleared(run) ? id !== 'bulgasari' : id === 'ratlord' && lordsDown(run) >= CONFESSED)));
  return {
    // 하늘문이 열리면 일터로 간다
    clerk: over || !lastNight(run),
    users: users.filter((id) => id !== GM_NOTE).map((id) => ({ id, name: guestOf(id)?.name ?? noteOf(id).who })),
    lords: lords.map((id) => (id === 'imugi' && dragon ? { id: 'dragon', name: '용' } : { id, name: MOBS[id].name })),
    buddies: idle(run).filter((id) => id !== honor?.id).map((id) => ({ id, name: MOBS[id].name })),
    settlers: SETTLERS.flatMap((s) => {
      const as = s.as.find((a) => flagged(run, a.on));
      return as ? [{ id: s.id, name: as.name, look: as.look }] : [];
    }),
    honor: honor && { id: honor.id, name: MOBS[honor.id].name },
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
  delete run.tally.cave;
  delete run.tally.odd;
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
  delete run.tally.cave;
  lowerFlag(run, LAST_CAVE);
  run.depth = depth;
  if (!isDen(d.region)) run.reached = Math.max(run.reached, depth);
  run.field = makeField(run.rng, d, {
    mate: mateFor(run, d),
    boss: d.last && !run.beaten.includes(boss) ? [boss, ...escortOf(boss)] : [],
    note: looseNote(run, d.region),
  });
  stockFloor(run, run.rng, d.region, run.field.groups, d.groups);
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
  // 굴의 방은 좁아서 제자리를 맴돌며 채우는 일이 된다
  if (caveOf(run) > 0 || count(run, 'step') % 2) return;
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

/** 답장을 보고 돌아온 사람 수. 마지막 싸움에서 거든다 */
export const helpers = (run: Run): number => run.replied.length;

/** 같은 주인에게 질 때마다 주인도 이만큼씩 지친다 */
export const TIRED = { step: 0.06, most: 0.3 };
/** 이긴 뒤에 저절로 돌아오는 몫. 쓰러졌던 사람은 up만큼의 체력으로 일어난다 */
export const AFTER = { hp: 0.05, mp: 0.1, up: 0.3 };
/** 모두 쓰러졌을 때 잃는 돈의 몫. 열린 땅과 바퀴마다 정해 둔 만큼을 넘지 않아, 모아 둔 돈이 한꺼번에 사라지지 않는다 */
export const TOLL = { share: 0.2, land: 30, loop: 200 };
/** 지금 쓰러지면 많아도 이만큼만 잃는다 */
export const tollMost = (run: Run): number => TOLL.land * openRegions(run).length + TOLL.loop * run.loop;

/** 이 주인이나 왕에게 거듭 진 횟수를 세는 칸. 굴의 호랑이는 밖에서 만난 호랑이와 다르다. 길을 막은 왕과 이미 이긴 호랑이는 비켜 갈 수 있어 세지 않는다 */
function losses(run: Run, boss: BossId): string | null {
  const floor = caveOf(run);
  if (floor === 0) return `lose:${boss}`;
  // 굴의 차례가 바뀌기 전에 지나온 층이어도, 굴에만 사는 호랑이는 만나서 이겨야 이긴 것이다
  const fresh = floor > count(run, 'cave:gate') || (native(boss) && count(run, `kill:${boss}`) === 0);
  return hallOf(floor) === 'tiger' && fresh ? 'cave:lose' : null;
}
export function lossesTo(run: Run, boss: BossId): number {
  const key = losses(run, boss);
  return key ? count(run, key) : 0;
}
/** 여러 번 진 사람이 막히지 않게 한다. 매운맛에서는 봐주지 않는다 */
export const tiredOf = (run: Run, boss: BossId): number => (run.difficulty === 'spicy' ? 0 : Math.min(TIRED.most, lossesTo(run, boss) * TIRED.step));

/** 길동무를 사귈 수 있게 되었는지. 작은 불가살이가 떡을 나눠 먹는 장면을 본 뒤부터다 */
export const befriending = (run: Run): boolean => flagged(run, 'scene:buddy');
/** 이 몹과 쌓은 정. 떡을 받아먹고 따라오면 1이고, 함께 이길 때마다 오른다 */
export const bondOf = (run: Run, mob: MobId): number => count(run, `buddy:${mob}`);
/** 정을 적는 칸과, 지금 데리고 다니는 것을 남기는 깃발의 머리말 */
export const ALONG = 'buddy:';
/** 지금 데리고 다니는 길동무 */
export const buddyOf = (run: Run): MobId | null => (run.flags.find((f) => f.startsWith(ALONG))?.slice(ALONG.length) as MobId | undefined) ?? null;
/** 데리고 갈 길동무를 바꾼다. null이면 모두 버들골에 두고 간다 */
export function takeAlong(run: Run, mob: MobId | null): void {
  run.flags = run.flags.filter((f) => !f.startsWith(ALONG));
  if (mob) raiseFlag(run, ALONG + mob);
}
/** 데려온 길동무 모두. 사귄 차례대로다 */
export const buddiesOf = (run: Run): MobId[] => Object.keys(run.tally).flatMap((k) => (k.startsWith(ALONG) ? [k.slice(ALONG.length) as MobId] : []));
/** 마을에서 노는 길동무. 정이 깊은 것부터다. 작은 불가살이는 주인들 곁에 따로 자리가 있다 */
const idle = (run: Run): MobId[] =>
  buddiesOf(run).filter((id) => id !== buddyOf(run) && id !== FIRST.mob).sort((a, b) => bondOf(run, b) - bondOf(run, a)).slice(0, TOWN_YARD.length);
/** 떡을 나눠 먹는 것을 보고 나서 첫 길동무를 얻는다 */
export function befriend(run: Run): void {
  if (bondOf(run, FIRST.mob) === 0) tally(run, ALONG + FIRST.mob);
  takeAlong(run, FIRST.mob);
  run.bag[FEED.item] += FIRST.treat;
}
/** 싸움에 데리고 들어가는 길동무 */
export const companion = (run: Run): Buddy | null => {
  const mob = buddyOf(run);
  return mob && { mob, stage: bondStage(bondOf(run, mob)) };
};

/** 불가살이를 고치기 전에 나오는 장면 */
const VOID_SCENES = ['void-confess', 'void-names', 'void-lords', 'void-fixed'].map((id) => `scene:${id}`);

export function openBattle(run: Run, g: MobGroup, ambush: boolean): Battle {
  const boss = g.boss ? (g.mobs.find(isBoss) ?? null) : null;
  const floor = caveOf(run);
  // 고치기 전에는 지는 일이 없다. 그런데 이미 본 장면이 있으면 싸우다 창을 닫은 것이라 처음부터 다시 보여 준다
  if (boss === 'bulgasari' && !flagged(run, 'void-fixed')) run.flags = run.flags.filter((f) => !VOID_SCENES.includes(f));
  return startBattle({
    rng: run.rng, floor: floorOf(run).id, heroes: run.party, mobs: g.mobs, odd: oddIn(run, g), bag: { ...run.bag }, boss, ambush, loop: floor > 0 ? 0 : loopIn(run, regionOf(run).id), difficulty: run.difficulty,
    ...(floor > 0 && { deep: { level: caveLevel(floor), might: caveMight(floor) }, strung: Object.fromEntries(run.party.map((h) => [h.uid, strungOf(run, h.uid)])) }),
    // 다시 커진 불가살이와 싸우는 동안에는 작은 것이 없다
    buddy: boss === 'bulgasari' && buddyOf(run) === FIRST.mob ? null : companion(run), feeds: befriending(run) && !boss,
    momentum: run.momentum, helpers: helpers(run), friends: run.replied.filter((id) => id !== GM_NOTE), dragon: flagged(run, 'dragon'), tired: boss ? tiredOf(run, boss) : 0, wish: run.wish?.kind ?? null, purse: run.coins, mended: run.loop > 0 || flagged(run, 'void-fixed'), flags: run.flags,
  });
}

/** 바로 주머니에 들어가는 것. 장비는 run.loot에 쌓인다 */
export interface Spoils {
  coins: number;
  acorn: number;
  items: Partial<Record<ItemId, number>>;
  /** 장비를 만드는 재료. 이미 챙겼다 */
  mats?: Haul[];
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
  // 이기지 않고 빠져나와 같은 무리에게서 먹을 것을 거듭 얻지 못하게 한다
  if (b.over !== 'win') for (const id of ITEM_IDS) b.bag[id] = Math.min(b.bag[id], run.bag[id]);
  run.bag = b.bag;
  // 처음 따라온 것과는 정이 1이고, 이미 사귄 것에게 또 주면 더 가까워진다
  for (const mob of b.tamed) tally(run, `buddy:${mob}`, bondOf(run, mob) > 0 ? FEED.again : 1);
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
  const floor = caveOf(run);
  const key = b.self && losses(run, b.self);
  if (b.over !== 'win') {
    if (key) tally(run, key);
    return null;
  }
  if (key === 'cave:lose') delete run.tally[key];
  if (b.buddy) tally(run, `buddy:${b.buddy.mob}`, fondOf(run));

  const mats = gather(run, b);
  for (const mob of b.slain) {
    tally(run, 'kill');
    // 굴의 왕과 호랑이는 밖에서 만나는 이와 생김새만 같다. 굴에만 사는 이는 그 자신이다
    if (floor === 0 || !isBoss(mob) || native(mob)) tally(run, `kill:${mob}`);
  }
  // 왕에게 불려 나올 때만 볼 수 있는 것은 얻을 것이 없어도 도감에는 센다. 산삼 잎은 건드리면 쓰러지지 않고 진다
  for (const u of b.units) if (u.mem.hollow && (u.hp <= 0 || u.mem.spent) && keeperOf(u.mob!)) tally(run, `kill:${u.mob}`);
  run.field.groups = run.field.groups.filter((x) => x.id !== g.id);
  const got: Spoils = { coins: Math.max(0, b.coins), acorn: 0, items: {}, ...(mats.length > 0 && { mats }) };
  const tiger = floor > 0 && hallOf(floor) === 'tiger';
  for (const mob of b.slain) {
    const m = MOBS[mob];
    if (chance(run.rng, m.drop?.acorn ?? 0)) got.acorn += int(run.rng, 1, 3);
    for (const id of ITEM_IDS) if (chance(run.rng, m.drop?.[id] ?? 0)) got.items[id] = (got.items[id] ?? 0) + 1;
    // 굴의 호랑이가 지키던 것은 셋을 보여 주고 고르게 한다
    if (chance(run.rng, m.gear) && !(tiger && isBoss(mob))) run.loot.push(roll(run, isBoss(mob) ? 'boss' : 'pack'));
  }
  if (floor > 0) passGuard(run, g, floor, got);
  else if (g.boss) beatBoss(run, b, got);
  // 쓰러졌던 동료는 전투가 끝나면 털고 일어난다
  for (const h of run.party) {
    const s = statsOf(h);
    h.hp = h.hp <= 0 ? Math.round(s.maxHp * AFTER.up) : Math.min(s.maxHp, h.hp + Math.round(s.maxHp * AFTER.hp));
    h.mp = Math.min(s.maxMp, h.mp + Math.round(s.maxMp * AFTER.mp));
  }
  return pocket(run, got);
}

/** 호랑이굴에만 사는 것인지 */
export const native = (mob: MobId): boolean => DEEP_DENS.some((id) => id === denHome(mob));

/** 굴에서 고르지 않은 장비가 있다는 깃발 */
export const PICK = 'owe:pick';

/** 굴의 길을 지키던 무리를 이겼다. 호랑이였으면 다음에는 이 아래에서 시작한다 */
function passGuard(run: Run, g: MobGroup, floor: number, got: Spoils): void {
  shutRoads(run.field, g);
  if (hallOf(floor) !== 'tiger') return;
  run.tally['cave:gate'] = Math.max(count(run, 'cave:gate'), floor);
  got.items.ginseng = (got.items.ginseng ?? 0) + 1;
  const tiger = g.mobs.find(isBoss)!;
  if (native(tiger)) yields(run, tiger);
  // 셋 가운데 하나는 지금 것보다 나은 것으로 고른다
  const good = int(run.rng, 0, CAVE.picks - 1);
  for (let i = 0; i < CAVE.picks; i++) run.loot.push(i === good ? finest(run, 'tiger') : roll(run, 'tiger'));
  raiseFlag(run, PICK);
}

/** 호랑이의 보물을 고르면 바로 갈아입는지. 만든 것이나 다시 얻지 못하는 것을 쓰고 있으면 전리품 창에서 따로 묻는다 */
export function donned(run: Run, g: Gear): boolean {
  const h = wearer(run, g);
  const old = h[g.slot];
  return gearGain(h, g) > 0 && !(old && (isHeirloom(old) || habitIn(old)));
}

/** 호랑이가 지키던 장비 가운데 하나만 갖는다. 지금 것보다 나으면 바로 갈아입고 그 장비를 돌려준다 */
export function pickLoot(run: Run, i: number): Gear | null {
  const three = run.loot.splice(-CAVE.picks);
  const mine = three[i];
  if (!mine) throw new Error(`고를 수 없는 장비입니다: ${i}`);
  run.loot.unshift(mine);
  lowerFlag(run, PICK);
  if (!donned(run, mine)) return null;
  takeLoot(run, true);
  return mine;
}

/** 처음 얻는 노리개면 챙긴다. 누가 달지는 나중에 묻는다 */
export function gain(run: Run, charm: CharmId): void {
  if (run.charms.includes(charm)) return;
  run.charms.push(charm);
  raiseFlag(run, `owe:${charm}`);
}

/** 주인이나 왕이 처음 졌을 때 내어 주는 것. 노리개나 기운이다 */
function yields(run: Run, boss: BossId): void {
  const [charm, spirit] = [charmFrom(boss), spiritFrom(boss)];
  if (charm) gain(run, charm);
  if (!spirit || flagged(run, spiritFlag(spirit))) return;
  raiseFlag(run, spiritFlag(spirit));
  raiseFlag(run, `owe:${spirit}`);
}

/** 받아 둔 기운 가운데 이것이 듣게 한다. 한 사람의 몸에는 하나만 듣는다 */
export function heed(run: Run, id: SpiritId): void {
  for (const own of spiritsOf(SPIRITS[id].cls, run.flags)) lowerFlag(run, heedFlag(own));
  raiseFlag(run, heedFlag(id));
}

function beatBoss(run: Run, b: Battle, got: Spoils): void {
  if (!b.boss) throw new Error('주인이 없는 싸움입니다');
  if (!run.beaten.includes(b.boss)) run.beaten.push(b.boss);
  run.tally[`lose:${b.boss}`] = 0;
  run.loot.push(roll(run, 'boss'));
  yields(run, b.boss);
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
/** 이 주인이나 왕이 주는 노리개. 띠의 신은 노리개 대신 기운을 준다 */
export const charmFrom = (id: BossId): CharmId | null => (isLord(id) ? CHARM_OF[id] : (KING_CHARMS[id] ?? null));
/** 이 왕이 나눠 주는 기운 */
export const spiritFrom = (id: BossId): SpiritId | null => (isLord(id) ? null : (denWith(id).spirit ?? null));

/** 지금 있는 곳에서 나오는 장비의 급. 굴에서는 그 레벨의 사냥터에서 나올 것이 나온다 */
function gradeOf(run: Run): { tier: number; loop: number } {
  if (caveOf(run) === 0) return { tier: regionOf(run).tier, loop: run.loop };
  const step = stepAt(caveLevel(caveOf(run)));
  return { tier: step % REGION_IDS.length, loop: Math.floor(step / REGION_IDS.length) };
}

/** 비어 있거나 오래된 자리일수록 새 장비가 잘 나온다. 운이 나빠 한 사람만 맨몸으로 남지 않게 한다 */
function roll(run: Run, from: GearSource): Gear {
  const { tier, loop } = gradeOf(run);
  const here = gearStep(tier, loop);
  return rollGear(run.rng, {
    tier, loop, classes: run.party.map((h) => h.cls), from,
    need: (cls, slot) => {
      // 아직 정리하지 않은 것 가운데 같은 자리의 것이 있으면 다른 자리를 채운다
      if (run.loot.some((g) => g.cls === cls && g.slot === slot)) return 0.2;
      const worn = run.party.find((h) => h.cls === cls)?.[slot];
      return worn ? 1 + Math.min(3, Math.max(0, here - stepOf(worn))) : 5;
    },
  });
}

/** 여러 번 굴려 가장 나은 것 */
const TRIES = 6;
function finest(run: Run, from: GearSource): Gear {
  const gain = (g: Gear): number => gearGain(wearer(run, g), g);
  return Array.from({ length: TRIES }, () => roll(run, from)).reduce((a, b) => (gain(b) > gain(a) ? b : a));
}

/** 떠돌이 장수가 파는 보따리의 값. 그 땅이나 굴의 그 깊이에서 나오는 귀한 장비를 파는 값의 몇 배인지 */
const BUNDLE = 2.5;
export function bundlePrice(run: Run): number {
  const { tier, loop } = gradeOf(run);
  return Math.round(priceOf(gearStep(tier, loop), 2) * BUNDLE);
}
/** 이 장수에게 보따리가 남았는지. 결말 뒤에만 팔고, 한 장수가 하나씩 판다 */
export function bundleLeft(run: Run, i: number): boolean {
  const s = run.field.spots[i];
  return run.loop > 0 && s?.kind === 'peddler' && !s.used;
}
export function buyBundle(run: Run, i: number): boolean {
  if (!bundleLeft(run, i) || run.coins < bundlePrice(run)) return false;
  run.coins -= bundlePrice(run);
  run.field.spots[i]!.used = true;
  run.loot.push(finest(run, 'boss'));
  return true;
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
  const { tier, loop } = gradeOf(run);
  run.loot.push(roll(run, caveOf(run) > 0 ? 'boss' : 'pack'));
  return pocket(run, { coins: Math.round(int(run.rng, 12, 26) * (1 + gearStep(tier, loop))), acorn: 0, items: { meat: int(run.rng, 0, 2), wine: int(run.rng, 0, 1), talisman: chance(run.rng, 0.35) ? 1 : 0 } });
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

/** 여기서 빈 소원이 이어지는 싸움 수. 굴의 쉬는 층에서 빌면 그 묶음의 호랑이까지 간다 */
export function wishFor(run: Run): number {
  const floor = caveOf(run);
  return floor > 0 && hallOf(floor) === 'rest' ? CAVE.stretch - CAVE.rest : WISH.fights;
}

export function stackCairn(run: Run, i: number, kind: WishKind): boolean {
  const s = run.field.spots[i];
  if (!s || s.used || s.kind !== 'cairn') return false;
  s.used = true;
  tally(run, 'cairn');
  run.wish = { kind, left: wishFor(run) };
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

/** 주운 장비 하나를 끼거나 판다. keep이면 끼지 않고 넣어 둔다. 자리를 잃은 보통 장비는 판다 */
export function takeLoot(run: Run, use: boolean | 'keep'): void {
  const g = run.loot.shift();
  if (!g) throw new Error('주운 장비가 없습니다');
  if (use === true) return wearGear(run, wearer(run, g), g);
  const sold = use === 'keep' ? stow(run, wearer(run, g), g) : g;
  if (sold) run.coins += sold.price;
}

/** 넣어 둔 장비나 만든 장비를 꺼내 입는다. 자리를 잃은 보통 장비는 판다 */
export function wearGear(run: Run, h: Hero, g: Gear): void {
  const sold = don(run, h, g);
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

/** 굴에서 사람마다 더 단 노리개를 적는 깃발. 단 차례대로 남는다 */
export const strungFlag = (uid: string, id: CharmId | ''): string => `cave:wear:${uid}:${id}`;
/** 굴에서 이 사람이 더 단 노리개. 이 층에서 다는 수만큼만 힘을 낸다 */
export function strungOf(run: Run, uid: string, floor = caveOf(run)): CharmId[] {
  const own = strungFlag(uid, '');
  const free = run.charms.filter((id) => run.party.every((h) => h.charm !== id));
  return run.flags.filter((f) => f.startsWith(own)).flatMap((f) => free.find((id) => f === own + id) ?? []).slice(0, charmsAt(floor) - (run.party.find((h) => h.uid === uid)?.charm ? 1 : 0));
}

/** 함께 한 번 이길 때 길동무의 정이 드는 만큼. 정이 빨리 드는 노리개를 누가 달았으면 커진다 */
export const fondOf = (run: Run): number => Math.max(...run.party.map((h) => charmOf({ charm: h.charm, strung: strungOf(run, h.uid) })?.fond ?? 1));

/** 손수 끼워 준 적이 없는 동료는 권하는 짜임을 따른다. 새 기술을 배웠을 때와, 권하는 짜임이 달라진 판을 이어 할 때 맞춘다 */
export function followPlans(run: Run): void {
  for (const h of run.party) if (h.uid !== 'me' && !h.picked) h.slots = suggest(h.cls, h.level, run.flags);
}

/** 권하는 짜임대로 끼운다. 동료는 새 기술을 배워도 이 짜임을 따라 저절로 바꿔 끼운다 */
export function takeBuild(run: Run, h: Hero, i: number): void {
  BUILDS[h.cls].forEach((_, n) => lowerFlag(run, buildFlag(h.cls, n)));
  if (i > 0) raiseFlag(run, buildFlag(h.cls, i));
  h.slots = outfit(h, i);
  h.picked = false;
}

// ───────── 쓰러짐과 다음 바퀴 ─────────

/** 모두 쓰러졌을 때. 서낭당에서 되살아나고 돈을 조금 잃는다. 굴에서는 밖에서 깨어난다. stay면 잃는 것 없이 쓰러진 자리에서 일어난다 */
export function revive(run: Run, stay = false): number {
  const lost = stay ? 0 : Math.min(tollMost(run), Math.floor(run.coins * TOLL.share));
  run.coins -= lost;
  tally(run, 'fall');
  // 이야기 난이도에서는 굴에서도 쓰러진 층에서 다시 한다
  if (caveOf(run) > 0 && run.difficulty !== 'story') goTown(run);
  else if (!stay) {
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
  pinStale(run);
  healAll(run);
  goTown(run);
}
