import { describe, expect, it } from 'vitest';
import * as bestiary from '../src/data/bestiary';
import * as classes from '../src/data/classes';
import * as difficulty from '../src/data/difficulty';
import * as feats from '../src/data/feats';
import * as gear from '../src/data/gear';
import * as items from '../src/data/items';
import * as links from '../src/data/links';
import * as mobs from '../src/data/mobs';
import * as skills from '../src/data/skills';
import * as status from '../src/data/status';
import * as wishes from '../src/data/wishes';
import * as yard from '../src/data/yard';

/** 자료 속의 글을 모두 꺼낸다. 어디에 있던 것인지 함께 적는다 */
function textsIn(x: unknown, at: string): [string, string][] {
  if (typeof x === 'string') return [[at, x]];
  if (typeof x !== 'object' || x === null) return [];
  return Object.entries(x).flatMap(([k, v]) => textsIn(v, `${at}.${k}`));
}
const ALL = textsIn({ bestiary, classes, difficulty, feats, gear, items, links, mobs, skills, status, wishes, yard }, '');

describe('자료의 글', () => {
  it('수를 채우지 못한 자리가 남지 않는다', () => {
    expect(ALL.length).toBeGreaterThan(500);
    expect(ALL.filter(([, text]) => /[{}]|undefined|NaN|Infinity/.test(text))).toEqual([]);
  });

  it('설명은 빈 칸 없이 한 줄에 담기고, 두 문장부터는 마침표로 맺는다', () => {
    const lists = [skills.SKILLS, skills.COMBOS, status.STATUSES, classes.ARTS, items.ITEMS, gear.CHARMS, difficulty.DIFFICULTIES, yard.DUMMIES, feats.FEATS, ...Object.values(classes.BUILDS)];
    for (const x of lists.flatMap((l) => Object.values<{ name: string; desc: string }>(l))) {
      expect(x.name.trim(), x.name).toBe(x.name);
      expect(x.name.length).toBeGreaterThan(0);
      expect(x.desc, x.name).toMatch(/^\S.*\S$/);
      expect(x.desc.endsWith('.'), `${x.name}: ${x.desc}`).toBe(x.desc.includes('. '));
    }
    for (const l of Object.values(links.LINKS)) expect(l.when, l.name).toMatch(/면$/);
  });

  it('숨은 덕을 보는 기술과 칼의 독이 묻는 기술은 매복과 독칼의 설명에 모두 나온다', () => {
    const { SKILLS } = skills;
    for (const s of Object.values(SKILLS)) {
      if (s.blow?.hidden) {
        expect(SKILLS.hide.desc, s.name).toContain(s.name);
        expect(s.desc, s.name).toMatch(new RegExp(`숨어 있었으면 그 ${s.blow.hidden}배`));
      }
      if (s.coats) for (const text of [SKILLS.venom.desc, status.STATUSES.venom.desc]) expect(text, s.name).toContain(s.name);
    }
  });

  it('주인에게 다르게 듣는 기술은 설명에 그렇게 적는다', () => {
    const odd = Object.values(skills.SKILLS).filter((s) => s.prey || s.gives?.status === 'stun');
    expect(odd.length).toBe(2);
    for (const s of odd) expect(s.desc, s.name).toContain('주인');
  });

  it('덜 드는 것은 줄어드는 몫으로 적는다', () => {
    const { thrift, then } = links.LINKS.spirited;
    expect(then).toContain(`${Math.round((1 - thrift!) * 100)}% 줄어든다`);
  });

  it('이름이 서로 겹치지 않는다', () => {
    const names = (x: Record<string, { name: string }>): string[] => Object.values(x).map((v) => v.name);
    for (const list of [names(skills.SKILLS), names(skills.COMBOS), names(links.LINKS), names(status.STATUSES), names(classes.ARTS), names(mobs.MOBS)]) expect(new Set(list).size).toBe(list.length);
    // 화면에 함께 나오는 기술과 합격기, 연계도 서로 다른 이름이다
    const said = [...names(skills.SKILLS), ...names(skills.COMBOS), ...names(links.LINKS)];
    expect(new Set(said).size).toBe(said.length);
  });
});
