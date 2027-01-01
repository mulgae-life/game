import { describe, expect, it } from 'vitest';
import { ATLAS, bossSheet, mobSheet } from '../src/assets';
import { habitsOf, planFoe, startBattle } from '../src/core/battle';
import { makeHero, spiritFlag } from '../src/core/party';
import { makeRng } from '../src/core/rng';
import { knownRegions, newRun, openBattle, raiseFlag, tally, enter, type Run } from '../src/core/run';
import { openYard, rivalsOf } from '../src/core/yard';
import type { MobId, MobSkillId, StanceId, StatusId } from '../src/core/types';
import { BESTIARY_IDS } from '../src/data/bestiary';
import { ARTS, BUILDS, CLASSES, CLASS_IDS, SPIRIT_IDS, type ArtDef } from '../src/data/classes';
import { HABITS, HABIT_IDS } from '../src/data/craft';
import { ALL_DENS } from '../src/data/dens';
import { DIFFICULTIES } from '../src/data/difficulty';
import { FLOORS, REGIONS, REGION_IDS } from '../src/data/floors';
import { AFFIX, CHARMS, RARITY } from '../src/data/gear';
import { ITEMS } from '../src/data/items';
import { LINKS } from '../src/data/links';
import { KING_IDS, MOBS, isBoss } from '../src/data/mobs';
import { COMBOS, MOB_SKILLS, SKILLS, STANCES, thrift } from '../src/data/skills';
import { STATUSES, statusOf } from '../src/data/status';
import { PLACES } from '../src/data/town';
import { TRAITS } from '../src/data/traits';
import { CHAPTERS } from '../src/ui/guide';
import { beastEntry, folkOf } from '../src/ui/guide/beasts';
import type { Block, Entry, Pic, Reader } from '../src/ui/guide/block';
import { infoBlocks } from '../src/ui/infoWindow';
import { costText, skillNotes } from '../src/ui/skillText';
import { foe, hero, stage } from './kit';

// 설명서는 자료에서 글을 뽑아 만든다. 빠진 것이 없는지, 모르는 것을 미리 말하지 않는지 본다

const reader = (run: Run | null, more: Partial<Reader> = {}): Reader => ({ run, inside: run !== null, mouse: false, region: 'meadow', ...more });
const flat = (blocks: Block[]): Block[] => blocks.flatMap((b) => [b, ...(b.kind === 'map' ? flat(b.beside) : [])]);
const entries = (blocks: Block[]): Entry[] => flat(blocks).flatMap((b) => (b.kind === 'list' ? b.of : []));

/** 화면에 나오는 글을 모두 꺼낸다 */
function said(blocks: Block[]): string[] {
  return flat(blocks).flatMap((b): string[] => {
    switch (b.kind) {
      case 'say': return [b.text];
      case 'head': return [b.text, ...(b.note ? [b.note] : [])];
      case 'list': return b.of.flatMap((e) => [e.name, ...(e.tag ? [e.tag] : []), ...e.notes.map((n) => n.text)]);
      case 'terms': return b.of.flat();
      case 'table': return [...b.head, ...b.rows.flat()];
      case 'link': return [b.text, b.label];
      default: return [];
    }
  });
}
const pages = (r: Reader): { at: string; blocks: Block[] | null }[] => CHAPTERS.flatMap((c) => c.leaves.map((l) => ({ at: `${c.id}/${l.id}`, blocks: l.fill(r) })));
const book = (r: Reader): Block[] => pages(r).flatMap((p) => p.blocks ?? []);
const leaf = (at: string, r: Reader): string => said(pages(r).find((p) => p.at === at)!.blocks!).join('\n');

/** 한 바퀴를 돌며 모두 만나고 모두 얻은 판 */
function veteran(): Run {
  const run = newRun('warrior', 3);
  Object.assign(run, { loop: 1, reached: FLOORS.length - 1, charms: Object.keys(CHARMS) });
  for (const id of BESTIARY_IDS) tally(run, `kill:${id}`);
  // 굴에만 있는 사냥터는 그 층까지 내려가 보아야 안다
  tally(run, 'cave:best', 50);
  raiseFlag(run, 'scene:buddy');
  for (const id of SPIRIT_IDS) raiseFlag(run, spiritFlag(id));
  return run;
}

const READERS: [string, Reader][] = [
  ['아무것도 하지 않은 첫 화면', reader(null)],
  ['새로 시작한 사람', reader(newRun('mage', 3))],
  ['마우스를 쓰는 사람', reader(newRun('taoist', 3), { mouse: true })],
  ['한 바퀴를 돈 사람', reader(veteran(), { region: 'void' })],
];

describe('설명서의 글', () => {
  it.each(READERS)('%s에게 빈 자리나 채우지 못한 수가 없다', (_, r) => {
    for (const { at, blocks } of pages(r)) {
      if (!blocks) continue;
      expect(blocks.length, at).toBeGreaterThan(0);
      for (const text of said(blocks)) {
        expect(text, at).toMatch(/^\S(.*\S)?$/);
        expect(text, at).not.toMatch(/[{}]|undefined|null|NaN|Infinity|\[object| {2}|\.\.|, *\.|\( *\)/);
      }
      for (const b of flat(blocks)) if (b.kind === 'say') expect(b.text, at).toMatch(/\.$/);
    }
  });

  it('기술과 상태, 물건, 몹, 사냥터, 마을의 곳이 하나도 빠지지 않는다', () => {
    const all = said(book(reader(veteran()))).join('\n') + said(REGION_IDS.flatMap((region) => book(reader(veteran(), { region })))).join('\n');
    const want = [SKILLS, COMBOS, LINKS, STANCES, ITEMS, CHARMS, ARTS, DIFFICULTIES, RARITY, REGIONS, CLASSES].flatMap((t) => Object.values(t).map((x) => x.name));
    const shown = Object.values(STATUSES).filter((s) => s.icon).map((s) => s.name);
    const ranks = CLASS_IDS.flatMap((c) => CLASSES[c].ranks.flat().map((w) => w.name));
    const rest = [...PLACES.map((p) => p.name), ...BESTIARY_IDS.map((id) => MOBS[id].name), ...Object.values(BUILDS).flat().map((b) => b.name), ...Object.values(AFFIX).map((a) => a.prefix)];
    expect([...want, ...shown, ...ranks, ...rest].filter((name) => !all.includes(name))).toEqual([]);
  });

  it('쓰는 그림이 모두 있다', () => {
    const has = (p: Pic): boolean => {
      if ('icon' in p) return p.icon in ATLAS.icons;
      if ('thing' in p) return p.thing in ATLAS.props;
      if ('npc' in p) return p.npc in ATLAS.npcs;
      if ('mob' in p) return Boolean(isBoss(p.mob) || p.mob === 'orb' ? bossSheet(p.mob) : mobSheet(p.mob));
      return true;
    };
    const all = READERS.flatMap(([, r]) => entries(book(r)));
    expect(all.length).toBeGreaterThan(300);
    expect(all.filter((e) => !has(e.pic)).map((e) => e.name)).toEqual([]);
  });

  it('건너가는 쪽이 모두 있다', () => {
    const have = new Set(CHAPTERS.flatMap((c) => c.leaves.map((l) => `${c.id}/${l.id}`)));
    const files = Object.values(import.meta.glob<string>('../src/app/*.ts', { query: '?raw', import: 'default', eager: true })).join('\n');
    const doors = [...files.matchAll(/guide\('([^']+)'\)/g)].map((m) => m[1]!);
    const crowds = REGION_IDS.flatMap((region) => flat(book(reader(veteran(), { region })))).flatMap((b) => (b.kind === 'crowd' ? [b.to] : []));
    expect(doors.length).toBeGreaterThan(0);
    // 곁 사냥터의 쪽에는 단추가 없어, 딸린 큰 사냥터의 쪽에서 건너간다
    expect(new Set(crowds)).toEqual(new Set([...REGION_IDS, ...ALL_DENS].map((id) => `beast/${id}`)));
    for (const c of CHAPTERS) for (const l of c.leaves) if (l.under) expect(c.leaves.some((x) => x.id === l.under && !x.under), l.id).toBe(true);
    for (const to of [...doors, ...crowds]) expect(have, to).toContain(to);
    for (const c of CHAPTERS) for (const [who, r] of READERS) if (c.home) expect(c.leaves.map((l) => l.id), who).toContain(c.home(r));
  });

  it('도감에 적힌 것은 모두 한 사냥터에만 있다', () => {
    const all = [...REGION_IDS, ...ALL_DENS].flatMap(folkOf);
    expect([...all].sort()).toEqual([...BESTIARY_IDS].sort());
  });

  it('모두 태우는 기술의 마력은 드는 값이 아니라 있어야 하는 만큼으로 적는다', () => {
    for (const s of Object.values(SKILLS)) expect(costText(s.id).includes('이상일 때'), s.name).toBe(s.mpShare !== undefined);
  });

  it('숙련이 올라 체력을 덜 쓰는 기술은 그 사람이 쓰는 만큼을 적는다', () => {
    const h = makeHero('mage', '나', 23);
    const told = (): string => skillNotes('mana', h)[0]!.text;
    expect(told()).toBe(SKILLS.mana.desc);
    h.mastery.mana = { lv: 4, tries: 0 };
    expect(told()).toContain(`체력 ${Math.round(SKILLS.mana.hpCost! * thrift(4) * 100)}%`);
    // 마력이 들지 않으면 드는 마력을 적지 않는다
    for (const s of Object.values(SKILLS)) expect(costText(s.id, h).includes('마력'), s.name).toBe(s.mp > 0);
  });

  it('숙련의 표가 통하지 않는 기술을 모두 적는다', () => {
    const text = leaf('basics/growth', reader(null));
    for (const s of Object.values(SKILLS)) if (s.follows || s.mpShare) expect(text, s.name).toContain(s.name);
  });

  it('방어를 무시하는 기술을 모두 적는다', () => {
    const text = leaf('fight/round', reader({ ...newRun('warrior', 3), loop: 1 })).split('방어를 무시한다').at(-1)!;
    for (const s of Object.values(SKILLS)) expect(text.includes(s.name), s.name).toBe(s.blow?.raw === true);
  });

  it('반격 자세에 되받아 맞는 기술을 적는다', () => {
    const text = leaf('fight/stance', reader(null));
    for (const s of Object.values(SKILLS)) if (s.follows) expect(text, s.name).toContain(s.name);
  });

  it('모습이 여럿이어도 같은 약점은 한 번만 적는다', () => {
    for (const id of BESTIARY_IDS) {
      const weak = beastEntry(id, 1, {}).notes.map((n) => n.text).find((t) => t.startsWith('약점: '))?.slice(4).split('. ') ?? [];
      expect(new Set(weak).size, MOBS[id].name).toBe(weak.length);
    }
  });

  it('뒤집힌 때에만 듣는 약점은 언제인지까지 적는다', () => {
    const weak = beastEntry('hornking', 20, { fighting: true }).notes.map((n) => n.text).find((x) => x.startsWith('약점: '))!;
    expect(weak).toBe('약점: 얼음이 잘 듣는다. 뒤집히면 불, 얼음이 잘 듣는다');
  });

  it('연계를 거는 재주도 적는다', () => {
    const lines = entries(CHAPTERS.find((c) => c.id === 'fight')!.leaves.find((l) => l.id === 'link')!.fill(reader(null))!);
    for (const l of Object.values(LINKS)) {
      const told = lines.find((e) => e.name === l.name)!.notes.at(-1)!.text;
      for (const a of Object.values<ArtDef>(ARTS)) expect(told.includes(`‘${a.name}’`), `${l.name}, ${a.name}`).toBe(a.adds?.gives.status === l.mark);
    }
  });

  it('한 층뿐인 사냥터에는 층수를 적지 않는다', () => {
    for (const region of REGION_IDS) {
      const text = leaf('land/world', reader(veteran(), { region }));
      const many = FLOORS.filter((f) => f.region === region).length;
      expect(text.includes('층까지 있다'), region).toBe(many > 1);
      expect(text.includes('한 층뿐이다'), region).toBe(many === 1);
    }
  });

  it('이미 지닌 노리개는 주인이 주는 것에 적지 않는다', () => {
    const run = veteran();
    const lord = (): string => entries(CHAPTERS.find((c) => c.id === 'beast')!.leaves[0]!.fill(reader(run))!).find((e) => e.name === MOBS.tusk.name)!.notes.map((n) => n.text).join('\n');
    expect(lord()).not.toContain(CHARMS.tusk.name);
    run.charms = [];
    expect(lord()).toContain(CHARMS.tusk.name);
  });

  it('자주 잡는 자세는 실제로 잡는 비율과 맞는다', () => {
    const N = 3000;
    for (const id of BESTIARY_IDS.filter((x) => !isBoss(x) && !MOBS[x].still)) {
      const b = startBattle({ rng: makeRng(5), floor: 'void1', heroes: [makeHero('warrior', '나', 23)], mobs: [id], bag: { meat: 0, wine: 0, ginseng: 0, talisman: 0, acorn: 0 } });
      const u = foe(b);
      const seen: Partial<Record<StanceId, number>> = {};
      for (let i = 0; i < N; i++) {
        planFoe(b, [], u);
        seen[u.stance] = (seen[u.stance] ?? 0) + 1 / N;
        // 기를 모으기로 했으면 다음 턴에 터뜨린다
        u.charging = u.plan?.kind === 'charge' ? { skill: u.plan.skill, target: u.plan.target } : null;
        // 달아났으면 새로 만난 것이다
        const { trait } = MOBS[id];
        if (trait?.id === 'runner' && u.plan?.kind === 'flee') u.mem.left = trait.turns;
        // 마지막 잔치를 벌이고 졌거나 알을 맡기고 떠났어도 새로 만난 것이다
        if ((trait?.id === 'mayfly' || trait?.id === 'cuckoo') && u.mem.left === 0) u.mem.left = trait.turns;
        // 숨어 있는 것은 첫 턴뿐이다. 튀어나온 뒤로는 여느 적과 같다
        delete u.mem.lurk;
        // 느긋한 것은 건드려야 자세를 잡는다
        if (trait?.id === 'lazy') u.mem.stirred = 1;
        // 땅속으로 숨기로 했으면 다음 턴에 솟구친다
        u.status.under = u.plan?.kind === 'skill' && MOB_SKILLS[u.plan.skill].buries ? 1 : 0;
        // 태엽이 다 풀리면 한 턴 멎어 도로 감는다
        if (trait?.id === 'unwind') u.form = (i + 1) % (TRAITS.unwind.turns + 1) === TRAITS.unwind.turns ? 1 : 0;
        // 턴마다 번갈아 자세를 바꾸는 것이 있다
        b.round += 1;
      }
      const want = habitsOf(id as MobId);
      for (const s of Object.keys(STANCES) as StanceId[]) expect(Math.abs((want[s] ?? 0) - (seen[s] ?? 0)), `${id} ${s}`).toBeLessThan(0.04);
    }
  });
});

describe('아직 모르는 것', () => {
  it('가 보지 못한 사냥터와 만나지 못한 몹은 이름도 나오지 않는다', () => {
    for (const run of [null, newRun('rogue', 3)]) {
      const all = said(book(reader(run))).join('\n');
      const known = run ? knownRegions(run) : ['meadow'];
      expect(known).toEqual(['meadow']);
      const hidden = REGION_IDS.slice(1);
      expect(hidden.filter((id) => all.includes(REGIONS[id].name))).toEqual([]);
      expect(hidden.filter((id) => all.includes(MOBS[REGIONS[id].boss].name))).toEqual([]);
      expect(Object.values(CHARMS).filter((c) => all.includes(c.name))).toEqual([]);
    }
  });

  it('새해의 승급에서 배우는 기술은 결말을 본 사람에게만 적는다', () => {
    const late = CLASS_IDS.flatMap((c) => [CLASSES[c].rise.name, SKILLS[CLASSES[c].rise.skill].name]);
    const seen = (r: Reader): string[] => { const all = said(book(r)).join('\n'); return late.filter((name) => all.includes(name)); };
    const run = newRun('warrior', 3);
    expect(seen(reader(null))).toEqual([]);
    expect(seen(reader(run))).toEqual([]);
    expect(seen(reader({ ...run, loop: 1 }))).toEqual(late);
    // 강신의 설명에 적는 연계도 그렇다
    expect([0, 1].map((loop) => leaf('skill/taoist', reader({ ...run, loop })).includes(SKILLS.rout.name))).toEqual([false, true]);
  });

  it('만나 본 몹만 풀어 쓴다', () => {
    const run = newRun('rogue', 3);
    const den = (): Entry[] => entries(CHAPTERS.find((c) => c.id === 'beast')!.leaves[0]!.fill(reader(run))!);
    expect(den().every((e) => 'mob' in e.pic && !e.pic.known)).toBe(true);
    tally(run, 'kill:squirrel');
    expect(den().filter((e) => 'mob' in e.pic && e.pic.known).map((e) => e.name)).toEqual([MOBS.squirrel.name]);
    // 진 적이 있는 주인도 안다
    tally(run, 'lose:tusk');
    expect(den().map((e) => e.name)).toContain(MOBS.tusk.name);
  });

  it('새날에 다시 맞추는 재료와 굴 밖의 보따리는 결말을 본 사람에게만 적는다', () => {
    const renews = HABIT_IDS.map((id) => HABITS[id].renew);
    expect(leaf('goods/craft', reader(veteran()))).toContain(`재료 ${Math.min(...renews)}~${Math.max(...renews)}개로 숫자만 오늘 것에 맞춘다`);
    expect(pages(reader({ ...veteran(), loop: 0 })).find((p) => p.at === 'goods/craft')?.blocks ?? null).toBeNull();
    const road = (loop: number): string => leaf('land/road', reader({ ...veteran(), loop }));
    expect([0, 1].map((n) => road(n).includes('보따리'))).toEqual([false, true]);
  });

  it('바퀴 이야기는 결말을 본 사람에게만 나온다', () => {
    const falling = (r: Reader): string => said(CHAPTERS[0]!.leaves.find((l) => l.id === 'falling')!.fill(r)!).join('\n');
    expect(falling(reader(newRun('mage', 3)))).not.toContain('새해');
    expect(falling(reader(veteran()))).toContain('새해가 온 뒤');
  });
});

describe('싸우는 동안의 정보', () => {
  const names = (b: Parameters<typeof infoBlocks>[0], run: Run): string[] => entries(infoBlocks(b, run)).map((e) => e.name);

  it('걸린 상태가 먼저, 맞선 적이 그다음에 나온다', () => {
    const run = newRun('warrior', 3);
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['rat', 'rat', 'bat'] });
    expect(names(b, run)).toEqual([MOBS.rat.name, MOBS.bat.name]);
    hero(b, 'warrior').status.might = 2;
    foe(b).status.curse = 2;
    // 화면에 그림이 없는 상태는 적지 않는다
    foe(b).status.steady = 2;
    expect(names(b, run)).toEqual([STATUSES.might.name, STATUSES.curse.name, MOBS.rat.name, MOBS.bat.name]);
  });

  it('그림이 있는 상태는 모두 풀어 쓴다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['rat'] });
    const shown = (Object.keys(STATUSES) as StatusId[]).filter((s) => statusOf(s).icon);
    for (const s of shown) hero(b, 'warrior').status[s] = 1;
    expect(names(b, newRun('warrior', 3)).slice(0, shown.length)).toEqual(shown.map((s) => statusOf(s).name));
  });

  it('처음 맞서는 주인의 요령은 미리 말하지 않는다', () => {
    const run = enter(newRun('warrior', 3), 1);
    const b = openBattle(run, run.field.groups.find((g) => g.boss)!, false);
    const about = (): string => said(infoBlocks(b, run)).join('\n');
    expect(about()).toContain('처음 맞서는 주인');
    tally(run, 'lose:tusk');
    expect(about()).not.toContain('처음 맞서는 주인');
  });

  it('싸워 본 왕의 기술은 규칙의 어느 칸에 들었든 빠짐없이 나온다', () => {
    /** 자료를 통째로 훑어 찾은 기술과, 기술의 이름을 쓰지만 기술이 아닌 것 */
    const found = (x: unknown, key = ''): string[] => (typeof x === 'string' ? (x in MOB_SKILLS && key !== 'kind' ? [x] : []) : typeof x === 'object' && x !== null ? Object.entries(x).flatMap(([k, v]) => [...(typeof v === 'number' && k in MOB_SKILLS ? [k] : []), ...found(v, k)]) : []);
    const line = (id: MobId, fighting: boolean): string => beastEntry(id, 1, { fighting }).notes.map((n) => n.text).find((t) => t.startsWith('기술: ')) ?? '';
    for (const id of KING_IDS) {
      const skills = found(MOBS[id].rule).filter((x) => !(id === 'flytrap' && x === 'charm'));
      expect(skills.length, id).toBeGreaterThan(1);
      const names = line(id, true).slice(4).replace(/\([^)]*\)/g, '').split(', ');
      expect([...names].sort(), id).toEqual([...new Set(skills.map((x) => MOB_SKILLS[x as MobSkillId].name))].sort());
      expect(line(id, false), id).toBe('');
    }
  });

  it('처음 맞서는 왕의 기술은 적지 않는다', () => {
    const run = newRun('warrior', 3);
    const b = stage({ heroes: ['warrior'], mobs: ['yuthorse'], boss: 'yuthorse' });
    expect(said(infoBlocks(b, run)).join('\n')).not.toContain('기술: ');
  });

  it('연습장에서는 허수아비를 적지 않고, 주인의 레벨은 나에게 맞춘 것을 적는다', () => {
    const run = veteran();
    const [straw, lord] = [rivalsOf(run)[0]!, rivalsOf(run).find((r) => r.boss)!];
    expect(names(openYard(run, straw, 5), run)).toEqual([]);
    const b = openYard(run, lord, 5);
    expect(entries(infoBlocks(b, run))[0]!.tag).toContain(`${foe(b).level}레벨`);
  });
});
