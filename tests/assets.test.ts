import { describe, expect, it } from 'vitest';
import music from '../public/assets/audio/music.json';
import sfx from '../public/assets/audio/sfx.json';
import { ATLAS, BACKDROP, bossSheet, denSheets, LAND_FX, mobSheet, RING_FX } from '../src/assets';
import { isFord, makeField } from '../src/core/field';
import { makeRng } from '../src/core/rng';
import type { DenId } from '../src/core/types';
import { BESTIARY_IDS } from '../src/data/bestiary';
import { CLASS_IDS } from '../src/data/classes';
import { DEN_IDS, denOf } from '../src/data/dens';
import type { DenDef } from '../src/data/dens/def';
import { FEATS } from '../src/data/feats';
import { ALL_FLOORS, REGIONS, REGION_IDS } from '../src/data/floors';
import { CHARMS } from '../src/data/gear';
import { HELPS } from '../src/data/helps';
import { ITEMS } from '../src/data/items';
import { MOBS, escortOf, isBoss } from '../src/data/mobs';
import { COMBOS, MOB_SKILLS, SKILLS, STANCE_IDS, STANCES } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { TOWN_ROWS } from '../src/data/town';
import { GEAR_ICON } from '../src/ui/words';
import { ART_ACTS, COMBO_ACTS, DUES, FLAIR, GROUNDED, HERO_ACTS, IMPACT, MOB_ACTS, QUIRKS, SPORES, STATUS_ACTS, strikeOf } from '../src/view/battle/acts';
import { fieldTile, footingOf, roadOf, townTile, type Tile } from '../src/view/ground';

// 이름이 틀리면 그 순간이 와야 드러나는 것(그림, 효과, 소리)을 미리 찾는다

const FILES = import.meta.glob<string>('../src/**/*.ts', { query: '?raw', import: 'default', eager: true });
const SOURCE = Object.values(FILES).join('\n');
/** 소스에 글자로 적힌 이름을 모은다 */
const written = (...patterns: RegExp[]): string[] => [...new Set(patterns.flatMap((p) => [...SOURCE.matchAll(p)].map((m) => m[1]!)))];
const missing = (names: Iterable<string>, have: object): string[] => [...new Set(names)].filter((n) => !(n in have));
/** 모습이 바뀔 때마다의 연출. 모습은 많아야 다섯이다 */
const CHANGES = Object.values(FLAIR).flatMap((f) => (f.change ? [0, 1, 2, 3, 4].flatMap((a) => [0, 1, 2, 3, 4].filter((c) => c !== a).map((c) => f.change!(a, c))) : []));
/** 이 몹의 연출이 트는 그림 */
const flair = (id: string): (string | undefined)[] => {
  const f = FLAIR[id as keyof typeof FLAIR];
  if (!f) return [];
  const changes = f.change ? [0, 1, 2, 3, 4].flatMap((a) => [0, 1, 2, 3, 4].map((c) => (a === c ? undefined : f.change!(a, c).fx))) : [];
  return [f.spark, f.last, f.emerge, f.trace, f.wards, f.drums, f.dials?.up?.fx, f.dials?.down?.fx, ...(f.pops ?? []), ...changes];
};

describe('소리', () => {
  it('화면이 부르는 효과음이 모두 있다', () => {
    const names = written(/(?:uiSound|sfx|cue|\.play)\('([a-z_0-9]+)'/g, /dataset\.sound = '([a-z_0-9]+)'/g, /\bsound: '([a-z_0-9]+)'/g, /'(step_[a-z]+)'/g).filter((n) => n !== 'none');
    expect(names.length).toBeGreaterThan(50);
    expect(missing(names, sfx)).toEqual([]);
  });

  it('기술마다 정한 효과음이 모두 있다', () => {
    const strikes = [...BESTIARY_IDS.map((m) => strikeOf(m, undefined)), ...CLASS_IDS.map((c) => strikeOf(undefined, c))];
    const growls = Object.values(FLAIR).flatMap((f) => [f.growl, f.dials?.up?.sfx, f.dials?.down?.sfx].filter((n) => n !== undefined));
    expect(missing([...growls, ...[...Object.values(STATUS_ACTS), ...Object.values(ART_ACTS), ...Object.values(DUES), ...Object.values(QUIRKS)].map((a) => a.sfx), ...CHANGES.flatMap((c) => c.sfx ?? []), ...[...Object.values(HERO_ACTS), ...Object.values(MOB_ACTS), ...Object.values(COMBO_ACTS), ...strikes].flatMap((a) => [a.sfx, ...('first' in a && a.first ? [a.first] : [])])], sfx)).toEqual([]);
  });

  it('부르는 곡이 모두 있다', () => {
    expect(missing([...written(/(?:music|jingle|preload)\('([a-z_0-9]+)'/g), 'town', 'town_full', 'battle', 'boss', 'final1', 'final2', 'meadow', 'ratden', 'foxden', 'goblin', 'haunt', 'lake', 'void'], music)).toEqual([]);
  });

  it('되풀이하는 곡은 도는 구간이 있고, 짧은 곡은 한 번만 나온다', () => {
    const once = new Set(['win', 'lose', 'rest', 'join', 'item', 'promote', 'gate', 'notice']);
    for (const [name, t] of Object.entries(music)) {
      if (once.has(name)) expect(t, name).toEqual({ start: 0, end: 0 });
      else expect(t.end - t.start, name).toBeGreaterThan(30);
    }
  });

  it('물 위의 디딤을 밟으면 철벅거린다. 구름을 밟을 때만 그렇지 않다', () => {
    const quiet = DEN_IDS.filter((id) => denOf(id).shape === 'isle').filter((id) => {
      const f = makeField(makeRng(1), ALL_FLOORS.find((d) => d.region === id)!, { mate: null, boss: [], note: null });
      const spots = f.water.map((_, i) => ({ x: i % f.w, y: Math.floor(i / f.w) }));
      return footingOf(f, id, spots.find((p) => isFord(f, p.x, p.y))!) !== 'step_water';
    });
    expect(quiet).toEqual(['cloudsea']);
  });
});

describe('그림', () => {
  it('아이콘이 모두 있다', () => {
    const tables = [...Object.values(SKILLS), ...Object.values(COMBOS), ...Object.values(ITEMS), ...Object.values(CHARMS), ...FEATS, ...STANCES_LIST].map((x) => x.icon);
    const gear = Object.values(GEAR_ICON).flatMap((g) => [g.weapon, g.armor]);
    expect(missing([...tables, ...gear, ...Object.values(STATUSES).flatMap((s) => s.icon ?? []), ...written(/\bicon\('([a-z_0-9]+)'/g, /\bicon: '([a-z_0-9]+)'/g)], ATLAS.icons)).toEqual([]);
  });

  it('효과가 모두 있다', () => {
    const skills = [...Object.values(SKILLS), ...Object.values(MOB_SKILLS)].map((s) => s.fx).filter((f): f is string => typeof f === 'string' && f !== '');
    const strikes = [...BESTIARY_IDS.map((m) => strikeOf(m, undefined).fx), ...CLASS_IDS.map((c) => strikeOf(undefined, c).fx)];
    const flairs = [...Object.keys(FLAIR).flatMap(flair), ...SPORES, ...[...Object.values(STATUS_ACTS), ...Object.values(ART_ACTS), ...Object.values(DUES), ...Object.values(QUIRKS)].map((a) => a.fx)].filter((n) => n !== undefined);
    expect(missing([...skills, ...strikes, ...flairs, ...Object.values(COMBO_ACTS).map((c) => c.fx), ...Object.keys(GROUNDED), ...written(/(?:strip|fxOn|bless)\('([a-z_0-9]+)'/g)], ATLAS.fx)).toEqual([]);
  });

  it('때리는 효과마다 닿는 때가 그림의 길이 안에 있다', () => {
    const used = [...Object.values(SKILLS), ...Object.values(MOB_SKILLS)].map((s) => s.fx);
    const strikes = [...BESTIARY_IDS.map((m) => strikeOf(m, undefined).fx), ...CLASS_IDS.map((c) => strikeOf(undefined, c).fx), ...Object.values(COMBO_ACTS).map((c) => c.fx)];
    expect(missing(strikes, IMPACT)).toEqual([]);
    for (const [name, at] of Object.entries(IMPACT)) {
      const f = ATLAS.fx[name];
      expect(f, name).toBeDefined();
      expect(at, name).toBeLessThan((f!.frames / f!.fps) * 1000);
    }
    expect(used.length).toBeGreaterThan(50);
  });

  it('자세마다 머리 위에 띄울 작은 그림이 있다', () => {
    expect(missing(STANCE_IDS.filter((s) => s !== 'normal').map((s) => `tell_${s}`), ATLAS.icons)).toEqual([]);
  });

  it('바닥에 까는 타일이 모두 있다', () => {
    const used = new Set<string>();
    const lay = (t: Tile): unknown => [t.name, ...(t.next ? [t.next] : [])].map((n) => used.add(n));
    TOWN_ROWS.forEach((row, y) => [...row].forEach((_, x) => lay(townTile(x, y))));
    for (const d of ALL_FLOORS) {
      for (let seed = 1; seed <= 40; seed++) {
        const f = makeField(makeRng(seed), d, { mate: null, boss: d.last ? [REGIONS[d.region].boss, ...escortOf(REGIONS[d.region].boss)] : [], note: null });
        const road = roadOf(f, d.region, f.exit ?? f.groups.find((g) => g.boss) ?? null);
        for (let y = 0; y < f.h; y++) for (let x = 0; x < f.w; x++) lay(fieldTile(f, d.region, road, x, y));
      }
    }
    expect(used.size).toBeGreaterThan(200);
    expect(missing(used, ATLAS.tiles)).toEqual([]);
  });

  it('한 땅의 둘레에서만 쓰는 효과를 다른 데서 부르지 않는다', () => {
    // 따로 묶은 사냥터는 함께 지은 마당끼리 나눠 쓴다. 그 마당들의 이름을 이어 붙인 것을 한 땅으로 친다
    const yards = (Object.values(RING_FX) as Partial<Record<DenId, string[]>>[]).flatMap((r) => (Object.entries(r) as [DenId, string[]][]));
    const shared = (sheet: string): string => yards.filter(([, own]) => own.includes(sheet)).map(([id]) => id).join();
    const landOf = (id: DenId): string => ((d: DenDef) => (d.ring ? shared(RING_FX[d.ring][id]![0]!) : d.land))(denOf(id));
    const sheets = new Map([...Object.entries(LAND_FX).map(([land, sheet]) => [sheet, land] as const), ...yards.flatMap(([, own]) => own.map((sheet) => [sheet, shared(sheet)] as const))]);
    /** 이 효과를 받아 두는 땅. 어디서나 쓰는 것이면 없다 */
    const kept = (names: (string | undefined)[]): string[] => [...new Set(names.flatMap((n) => (n && sheets.get(ATLAS.fx[n]!.sheet)) || []))];
    const dens = DEN_IDS.map(denOf);
    for (const [i, d] of dens.entries()) {
      const traits = Object.keys(d.mobs).flatMap((m) => MOBS[m as keyof typeof MOBS].trait?.id ?? []);
      // 길동무가 된 몹은 제 사냥터의 그림을 데리고 다닌다
      const helps = Object.keys(d.mobs).flatMap((m) => HELPS[m as keyof typeof MOBS] ?? []);
      const own = [
        ...[...Object.keys(d.mobs), d.king].map((m) => strikeOf(m as Parameters<typeof strikeOf>[0], undefined).fx), ...traits.map((id) => QUIRKS[id]?.fx),
        ...helps.map((id) => MOB_SKILLS[id].fx),
      ];
      const used = kept([...own, ...Object.values(d.skills).map((s) => s.fx), ...[d.king, ...Object.keys(d.mobs)].flatMap(flair)]);
      expect(used.filter((land) => land !== landOf(DEN_IDS[i]!)), d.king).toEqual([]);
    }
    const local = new Set(dens.flatMap((d) => [...Object.keys(d.skills), d.king, ...Object.keys(d.mobs), ...Object.keys(d.mobs).flatMap((m) => HELPS[m as keyof typeof MOBS] ?? [])]));
    const common = [
      ...Object.values(SKILLS).map((s) => s.fx), ...Object.values(COMBO_ACTS).map((c) => c.fx), ...CLASS_IDS.map((c) => strikeOf(undefined, c).fx),
      ...Object.entries(MOB_SKILLS).flatMap(([id, s]) => (local.has(id) ? [] : [s.fx])), ...Object.keys(FLAIR).flatMap((id) => (local.has(id) ? [] : flair(id))),
      ...Object.values(ART_ACTS).map((a) => a.fx), ...written(/(?:strip|fxOn|bless)\('([a-z_0-9]+)'/g),
    ];
    expect(kept(common)).toEqual([]);
  });

  it('곁 사냥터의 그림은 그곳에 들어설 때 받고, 다른 데서는 쓰지 않는다', () => {
    const late = new Set(DEN_IDS.flatMap(denSheets));
    const fxFor = (id: DenId): string[] => {
      const { ring, land } = denOf(id);
      return ring ? RING_FX[ring][id]! : [LAND_FX[land]].filter((s) => s !== undefined);
    };
    const used = new Set<string>();
    for (const id of DEN_IDS) {
      const named = [...Object.entries(ATLAS.tiles), ...Object.entries(ATLAS.props)].flatMap(([name, r]) => (name.startsWith(`${id}_`) ? [r.sheet] : []));
      const needs = [...named, ...Object.keys(denOf(id).mobs).map((m) => mobSheet(m as Parameters<typeof mobSheet>[0]).sheet), bossSheet(denOf(id).king).sheet, BACKDROP[id], ...fxFor(id)];
      expect([...new Set(needs)].sort(), id).toEqual([...denSheets(id)].sort());
      for (const s of needs) used.add(s);
    }
    expect(used).toEqual(late);
    const fx = new Set<string>([...Object.values(LAND_FX), ...Object.values(RING_FX).flatMap((r) => Object.values(r).flat())]);
    const own = (name: string): boolean => DEN_IDS.some((id) => name.startsWith(`${id}_`) || denOf(id).king === name || name in denOf(id).mobs) || fx.has(ATLAS.fx[name]?.sheet ?? '');
    const early = [ATLAS.tiles, ATLAS.props, ATLAS.icons, ATLAS.fx, ATLAS.mobs, ATLAS.bosses].flatMap((all) => Object.entries(all as Record<string, { sheet: string }>).flatMap(([name, r]) => (own(name) ? [] : [r.sheet])));
    expect([...early, ...REGION_IDS.map((r) => BACKDROP[r])].filter((s) => late.has(s))).toEqual([]);
  });

  it('몹과 주인의 그림이 모두 있다', () => {
    for (const id of BESTIARY_IDS) expect(isBoss(id) || id === 'orb' ? bossSheet(id).rows.length : mobSheet(id).fw, id).toBeGreaterThan(0);
  });
});

const STANCES_LIST = Object.values(STANCES);
