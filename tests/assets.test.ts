import { describe, expect, it } from 'vitest';
import music from '../public/assets/audio/music.json';
import sfx from '../public/assets/audio/sfx.json';
import { ATLAS, bossSheet, mobSheet } from '../src/assets';
import { BESTIARY_IDS } from '../src/data/bestiary';
import { CLASS_IDS } from '../src/data/classes';
import { FEATS } from '../src/data/feats';
import { CHARMS } from '../src/data/gear';
import { ITEMS } from '../src/data/items';
import { isBoss } from '../src/data/mobs';
import { COMBOS, MOB_SKILLS, SKILLS, STANCES } from '../src/data/skills';
import { STATUS_ICON } from '../src/ui/PartyBar';
import { GEAR_ICON } from '../src/ui/words';
import { COMBO_ACTS, GROUNDED, HERO_ACTS, MOB_ACTS, strikeOf } from '../src/view/battle/acts';

// 이름이 틀리면 그 순간이 와야 드러나는 것(그림, 효과, 소리)을 미리 찾는다

const FILES = import.meta.glob<string>('../src/**/*.ts', { query: '?raw', import: 'default', eager: true });
const SOURCE = Object.values(FILES).join('\n');
/** 소스에 글자로 적힌 이름을 모은다 */
const written = (...patterns: RegExp[]): string[] => [...new Set(patterns.flatMap((p) => [...SOURCE.matchAll(p)].map((m) => m[1]!)))];
const missing = (names: Iterable<string>, have: object): string[] => [...new Set(names)].filter((n) => !(n in have));

describe('소리', () => {
  it('화면이 부르는 효과음이 모두 있다', () => {
    const names = written(/(?:uiSound|sfx|\.play)\('([a-z_0-9]+)'/g, /dataset\.sound = '([a-z_0-9]+)'/g, /\bsound: '([a-z_0-9]+)'/g, /'(step_[a-z]+)'/g).filter((n) => n !== 'none');
    expect(names.length).toBeGreaterThan(50);
    expect(missing(names, sfx)).toEqual([]);
  });

  it('기술마다 정한 효과음이 모두 있다', () => {
    const strikes = [...BESTIARY_IDS.map((m) => strikeOf(m, undefined)), ...CLASS_IDS.map((c) => strikeOf(undefined, c))];
    expect(missing([...Object.values(HERO_ACTS), ...Object.values(MOB_ACTS), ...Object.values(COMBO_ACTS), ...strikes].map((a) => a.sfx), sfx)).toEqual([]);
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
});

describe('그림', () => {
  it('아이콘이 모두 있다', () => {
    const tables = [...Object.values(SKILLS), ...Object.values(COMBOS), ...Object.values(ITEMS), ...Object.values(CHARMS), ...FEATS, ...STANCES_LIST].map((x) => x.icon);
    const gear = Object.values(GEAR_ICON).flatMap((g) => [g.weapon, g.armor]);
    expect(missing([...tables, ...gear, ...Object.values(STATUS_ICON), ...written(/\bicon\('([a-z_0-9]+)'/g, /\bicon: '([a-z_0-9]+)'/g)], ATLAS.icons)).toEqual([]);
  });

  it('효과가 모두 있다', () => {
    const skills = [...Object.values(SKILLS), ...Object.values(MOB_SKILLS)].map((s) => s.fx).filter((f): f is string => typeof f === 'string' && f !== '');
    const strikes = BESTIARY_IDS.map((m) => strikeOf(m, undefined).fx);
    expect(missing([...skills, ...strikes, ...Object.values(COMBO_ACTS).map((c) => c.fx), ...Object.keys(GROUNDED), ...written(/(?:\.fx|fxOn|bless)\('([a-z_0-9]+)'/g)], ATLAS.fx)).toEqual([]);
  });

  it('몹과 주인의 그림이 모두 있다', () => {
    for (const id of BESTIARY_IDS) expect(isBoss(id) || id === 'orb' ? bossSheet(id).rows.length : mobSheet(id).fw, id).toBeGreaterThan(0);
  });
});

const STANCES_LIST = Object.values(STANCES);
