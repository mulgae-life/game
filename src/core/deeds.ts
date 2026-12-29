import { BOND, bondStage } from '../data/buddies';
import { FORGE_MAX } from '../data/gear';
import { FEATS, type FeatId } from '../data/feats';
import { LINK_IDS } from '../data/links';
import { QUESTS, QUEST_LIMIT, questOf, type QuestDef, type QuestId } from '../data/quests';
import { ITEM_IDS } from '../data/items';
import { CLASSES } from '../data/classes';
import { DEN_IDS, denOf } from '../data/dens';
import type { DenDef } from '../data/dens/def';
import { densIn } from '../data/floors';
import { COMBOS } from '../data/skills';
import { bossUnit } from './battle';
import { bondOf, buddiesOf, count, flagged, leader, madeRegions, tally, type Run } from './run';
import type { Battle, BattleEvent, DenId, StoryRegion } from './types';

// 무엇을 몇 번 했는지 세고, 의뢰와 기록을 매긴다

/** 한 턴의 사건을 훑어 센다 */
export function tallyRound(run: Run, b: Battle, ev: BattleEvent[]): void {
  const ally = (uid: string): boolean => b.units.some((u) => u.uid === uid && u.side === 'ally');
  for (const e of ev) {
    if (e.t === 'melee' && e.counter && ally(e.uid)) tally(run, 'counter');
    else if (e.t === 'mastery' && e.lv === 4) tally(run, 'mastery4');
    else if (e.t === 'mobskill' && e.note === 'stuck' && b.boss === 'tusk') tally(run, 'stuck');
    else if (e.t === 'mobskill' && e.note === 'win') tally(run, 'wrestle');
    else if (e.t === 'down' && b.units.some((u) => u.uid === e.uid && u.mob === 'orb')) tally(run, 'orb');
    else if (e.t === 'combo') {
      tally(run, 'combo');
      tally(run, `combo:${e.combo}`);
    } else if (e.t === 'link') tally(run, `link:${e.link}`);
  }
}

/** 싸움이 끝난 뒤에만 알 수 있는 것 */
export function tallyBattle(run: Run, b: Battle): void {
  if (b.over !== 'win') return;
  tally(run, 'win');
  const boss = bossUnit(b);
  if (!boss) return;
  tally(run, 'face', boss.mem.faced ?? 0);
  if (b.boss === 'reaper' && !boss.mem.mine) tally(run, 'silent');
  if (b.boss === 'bulgasari' && b.difficulty === 'spicy') tally(run, 'spicy');
}

// ───────── 의뢰 ─────────

/** 지금 게시판에 붙어 있는 부탁. 끝낸 것은 뺀다 */
export const posted = (run: Run, tier: number): QuestDef[] => QUESTS.filter((q) => q.tier <= tier && !run.quests[q.id] && !denFor(run, q.id)?.after);
/** 이 부탁이 딸린 사냥터가 아직 없으면 그 사냥터 */
const denFor = (run: Run, id: QuestId): DenDef<DenId> | undefined => {
  const den = DEN_IDS.find((d) => d === id);
  return den && !madeRegions(run).includes(den) ? denOf(den) : undefined;
};
export const underway = (run: Run): QuestDef[] => QUESTS.filter((q) => run.quests[q.id] && !run.quests[q.id]!.done);
export const finished = (run: Run): QuestDef[] => QUESTS.filter((q) => run.quests[q.id]?.done);

export function progress(run: Run, id: QuestId): number {
  const { need } = questOf(id);
  if (run.quests[id]?.done) return need.n;
  return Math.min(need.n, need.key === 'acorn' ? run.bag.acorn : count(run, need.key));
}

export const fulfilled = (run: Run, id: QuestId): boolean => run.quests[id]?.done === false && progress(run, id) >= questOf(id).need.n;

export function accept(run: Run, id: QuestId): boolean {
  if (run.quests[id] || underway(run).length >= QUEST_LIMIT) return false;
  run.quests[id] = { done: false };
  return true;
}

export function finish(run: Run, id: QuestId): void {
  if (!fulfilled(run, id)) throw new Error(`아직 끝나지 않은 부탁입니다: ${id}`);
  const q = questOf(id);
  if (q.need.key === 'acorn') run.bag.acorn -= q.need.n;
  run.quests[id]!.done = true;
  run.coins += q.reward.coins;
  for (const item of ITEM_IDS) run.bag[item] += q.reward.items?.[item] ?? 0;
}

// ───────── 기록 ─────────

/** 이 바퀴까지 나온 부탁을 모두 들어주었는지. 나중에 생기는 사냥터의 부탁은 그곳이 생긴 뒤부터 센다 */
const helped = (r: Run): boolean => QUESTS.every(({ id }) => r.quests[id]?.done || denFor(r, id) !== undefined);
/** 이 땅에 딸린 왕을 모두 이겼는지 */
const toured = (r: Run, land: StoryRegion): boolean => densIn(land).every((id) => count(r, `kill:${denOf(id).king}`) > 0);

const DONE: Record<FeatId, (run: Run) => boolean> = {
  first: (r) => count(r, 'win') >= 1,
  stuck: (r) => count(r, 'stuck') >= 1,
  face: (r) => count(r, 'face') >= 3,
  foxform: (r) => count(r, 'kill:gumiho') >= 1,
  wrestle: (r) => count(r, 'wrestle') >= 3,
  silent: (r) => count(r, 'silent') >= 1,
  orb: (r) => count(r, 'orb') >= 2,
  dragon: (r) => flagged(r, 'dragon'),
  zero: (r) => count(r, 'kill:bulgasari') >= 1,
  reply10: (r) => r.replied.length >= 10,
  reply21: (r) => r.replied.length >= 21,
  combo6: (r) => Object.keys(COMBOS).filter((id) => count(r, `combo:${id}`) > 0).length >= CLASSES[leader(r).cls].mates.length,
  link6: (r) => LINK_IDS.every((id) => count(r, `link:${id}`) > 0),
  mastery: (r) => count(r, 'mastery4') >= 1,
  counter: (r) => count(r, 'counter') >= 30,
  forge: (r) => r.party.some((h) => h.forge.weapon >= FORGE_MAX || h.forge.armor >= FORGE_MAX),
  quests: helped,
  level: (r) => leader(r).level >= 25,
  spicy: (r) => count(r, 'spicy') >= 1,
  meadowkings: (r) => toured(r, 'meadow'),
  barnkings: (r) => toured(r, 'ratden'),
  foxkings: (r) => toured(r, 'foxden'),
  passkings: (r) => toured(r, 'goblin'),
  hauntkings: (r) => toured(r, 'haunt'),
  swampkings: (r) => toured(r, 'lake'),
  updatekings: (r) => toured(r, 'void'),
  stamps4: (r) => (['kitedragon', 'riddlesnake', 'yuthorse', 'yarnsheep'] as const).every((id) => count(r, `kill:${id}`) > 0),
  stamps8: (r) => (['rpsmonkey', 'dawncock', 'balldog', 'lotpig'] as const).every((id) => count(r, `kill:${id}`) > 0),
  stamps12: (r) => (['dashrat', 'deafox', 'tolltiger', 'moonhare'] as const).every((id) => count(r, `kill:${id}`) > 0),
  cave10: (r) => count(r, 'cave:gate') >= 10,
  cave30: (r) => count(r, 'cave:gate') >= 30,
  cave40: (r) => count(r, 'kill:papertiger') >= 1,
  cave50: (r) => count(r, 'kill:sangun') >= 1,
  // 첫 길동무는 저절로 생긴 것이라 떡을 건네 사귄 것부터 센다
  buddy: (r) => buddiesOf(r).length > 1,
  buddy30: (r) => buddiesOf(r).length >= 30,
  buddy100: (r) => buddiesOf(r).length >= 100,
  bond: (r) => buddiesOf(r).some((id) => bondStage(bondOf(r, id)) === BOND.length),
};

/** 새로 이룬 기록을 비석에 새기고 돌려준다 */
export function carve(run: Run): FeatId[] {
  const fresh = FEATS.map((f) => f.id).filter((id) => !run.feats.includes(id) && DONE[id](run));
  run.feats.push(...fresh);
  return fresh;
}
