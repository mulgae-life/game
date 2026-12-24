import { FORGE_MAX } from '../data/gear';
import { FEATS, type FeatId } from '../data/feats';
import { QUESTS, QUEST_LIMIT, questOf, type QuestDef, type QuestId } from '../data/quests';
import { ITEM_IDS } from '../data/items';
import { CLASSES } from '../data/classes';
import { bossUnit } from './battle';
import { count, flagged, leader, tally, type Run } from './run';
import type { Battle, BattleEvent } from './types';

// 무엇을 몇 번 했는지 세고, 의뢰와 기록을 매긴다

/** 한 턴의 사건을 훑어 센다 */
export function tallyRound(run: Run, b: Battle, ev: BattleEvent[]): void {
  const ally = (uid: string): boolean => b.units.some((u) => u.uid === uid && u.side === 'ally');
  for (const e of ev) {
    if (e.t === 'melee' && e.counter && ally(e.uid)) tally(run, 'counter');
    else if (e.t === 'mastery' && e.lv === 4) tally(run, 'mastery4');
    else if (e.t === 'mobskill' && e.note === 'stuck') tally(run, 'stuck');
    else if (e.t === 'mobskill' && e.note === 'win') tally(run, 'wrestle');
    else if (e.t === 'down' && b.units.some((u) => u.uid === e.uid && u.mob === 'orb')) tally(run, 'orb');
    else if (e.t === 'combo') {
      tally(run, 'combo');
      tally(run, `combo:${e.combo}`);
    }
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
export const posted = (run: Run, tier: number): QuestDef[] => QUESTS.filter((q) => q.tier <= tier && !run.quests[q.id]);
export const underway = (run: Run): QuestDef[] => QUESTS.filter((q) => run.quests[q.id] && !run.quests[q.id]!.done);
export const finished = (run: Run): QuestDef[] => QUESTS.filter((q) => run.quests[q.id]?.done);

export function progress(run: Run, id: QuestId): number {
  const q = questOf(id);
  const s = run.quests[id];
  if (s?.done) return q.need.n;
  // 맡기 전부터 쳐주는 것은 맡기 전에도 얼마나 했는지 보여 준다
  if (!s && !q.need.past && q.need.key !== 'acorn') return 0;
  return Math.min(q.need.n, q.need.key === 'acorn' ? run.bag.acorn : count(run, q.need.key) - (s?.from ?? 0));
}

export const fulfilled = (run: Run, id: QuestId): boolean => run.quests[id]?.done === false && progress(run, id) >= questOf(id).need.n;

export function accept(run: Run, id: QuestId): boolean {
  if (run.quests[id] || underway(run).length >= QUEST_LIMIT) return false;
  const { need } = questOf(id);
  run.quests[id] = { from: need.past ? 0 : count(run, need.key), done: false };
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
  combo6: (r) => Object.keys(r.tally).filter((k) => k.startsWith('combo:')).length >= CLASSES[leader(r).cls].mates.length,
  mastery: (r) => count(r, 'mastery4') >= 1,
  counter: (r) => count(r, 'counter') >= 30,
  forge: (r) => r.party.some((h) => h.forge.weapon >= FORGE_MAX || h.forge.armor >= FORGE_MAX),
  quests: (r) => QUESTS.every((q) => r.quests[q.id]?.done),
  level: (r) => leader(r).level >= 25,
  spicy: (r) => count(r, 'spicy') >= 1,
};

/** 새로 이룬 기록을 비석에 새기고 돌려준다 */
export function carve(run: Run): FeatId[] {
  const fresh = FEATS.map((f) => f.id).filter((id) => !run.feats.includes(id) && DONE[id](run));
  run.feats.push(...fresh);
  return fresh;
}
