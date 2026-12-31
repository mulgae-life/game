import { describe, expect, it } from 'vitest';
import { living, resolveRound } from '../src/core/battle';
import { enter, openBattle } from '../src/core/run';
import type { Battle, BattleEvent, MobId, SkillId } from '../src/core/types';
import { FLOORS } from '../src/data/floors';
import { arrange, goesOn, isHit, partOf } from '../src/view/battle/order';
import { auto, outfit, place, squad } from './play';

const hit = (uid: string, hp = 10): BattleEvent => ({ t: 'damage', uid, amount: 5, hp, kind: 'skill' });
const kinds = (list: BattleEvent[]): string[] => list.map((e) => ('uid' in e ? `${e.t}:${e.uid}` : e.t));

describe('보여 주는 차례', () => {
  it('한꺼번에 덮친 기술은 모두 맞은 뒤에 상태가 걸리고, 그다음에 쓰러진다', () => {
    const list: BattleEvent[] = [
      { t: 'act', uid: 'me' }, { t: 'skill', uid: 'me', skill: 'thunder', targets: ['a', 'b', 'c'], lv: 1 },
      hit('a', 0), { t: 'down', uid: 'a' }, { t: 'exp', uid: 'me', exp: 3, gain: 3 }, hit('b'), { t: 'status', uid: 'b', status: 'burn', on: true }, { t: 'miss', uid: 'c' }, { t: 'momentum', value: 20 },
      { t: 'act', uid: 'b' }, hit('me'),
    ];
    expect(kinds(arrange(list))).toEqual(['act:me', 'skill:me', 'damage:a', 'damage:b', 'miss:c', 'status:b', 'momentum', 'down:a', 'exp:me', 'act:b', 'damage:me']);
  });

  it('맞아서 바뀐 모습은 모두 맞은 뒤에, 스스로 바꾼 모습은 그 자리에서 보여 준다', () => {
    const list = (hurt: boolean): BattleEvent[] => [{ t: 'skill', uid: 'me', skill: 'thunder', targets: ['a', 'b'], lv: 1 }, hit('a'), { t: 'form', uid: 'a', form: 1, ...(hurt ? { hit: true } : {}) }, hit('b')];
    expect(kinds(arrange(list(true)))).toEqual(['skill:me', 'damage:a', 'damage:b', 'form:a']);
    expect(arrange(list(false))).toEqual(list(false));
  });

  it('연계는 맞기 전에 터진다', () => {
    const list: BattleEvent[] = [{ t: 'skill', uid: 'me', skill: 'thunder', targets: ['a', 'b'], lv: 1 }, hit('a'), { t: 'link', link: 'piling', by: 'me', uid: 'b' }, hit('b')];
    expect(kinds(arrange(list))).toEqual(['skill:me', 'link:b', 'damage:a', 'damage:b']);
  });

  it('독과 화상, 뒤이은 다른 동작은 섞지 않는다', () => {
    const list: BattleEvent[] = [
      { t: 'mobskill', uid: 'b', skill: 'tidal', targets: ['me'] }, hit('me'), { t: 'damage', uid: 'me', amount: 2, hp: 3, kind: 'poison' }, hit('me', 1),
    ];
    expect(arrange(list)).toEqual(list);
  });

  it('기록은 바로 앞의 일을 따라간다', () => {
    const list: BattleEvent[] = [
      { t: 'skill', uid: 'me', skill: 'thunder', targets: ['a', 'b'], lv: 1 },
      hit('a', 0), { t: 'down', uid: 'a' }, { t: 'level', uid: 'me', level: 9, hp: 9, maxHp: 9, mp: 9, maxMp: 9 }, { t: 'log', text: '9레벨이 되었다', tone: 'gold' }, hit('b'), { t: 'log', text: '버틴다', tone: 'gold' },
    ];
    expect(arrange(list).map((e) => (e.t === 'log' ? e.text : e.t))).toEqual(['skill', 'damage', 'damage', '버틴다', 'down', 'level', '9레벨이 되었다']);
  });

  it('쓰러진 것이 터지는 일은 모두 맞고 쓰러진 뒤에 보여 준다', () => {
    const list: BattleEvent[] = [
      { t: 'skill', uid: 'me', skill: 'pierce', targets: ['a', 'b'], lv: 1 },
      hit('a', 0), { t: 'down', uid: 'a' }, { t: 'exp', uid: 'me', exp: 3, gain: 3 }, { t: 'burst', uid: 'a' }, { t: 'log', text: '펑', tone: 'bad' }, hit('me'), hit('b', 0), { t: 'down', uid: 'b' },
    ];
    expect(kinds(arrange(list))).toEqual(['skill:me', 'damage:a', 'damage:b', 'down:a', 'down:b', 'exp:me', 'burst:a', 'log', 'damage:me']);
  });

  it('다른 적에게 갈라지는 피해는 모두 맞은 뒤에 한 묶음으로 보여 준다', () => {
    const list: BattleEvent[] = [
      { t: 'skill', uid: 'me', skill: 'pierce', targets: ['a', 'b'], lv: 1 },
      hit('a'), { t: 'heal', uid: 'me', amount: 5, hp: 40 }, { t: 'habit', uid: 'me', habit: 'halve' }, hit('c', 0), { t: 'down', uid: 'c' }, hit('b'), { t: 'heal', uid: 'me', amount: 5, hp: 45 },
    ];
    expect(kinds(arrange(list))).toEqual(['skill:me', 'damage:a', 'damage:b', 'heal:me', 'habit:me', 'damage:c', 'down:c', 'heal:me']);
  });

  it('터져서 다친 사람이 그 뒤에 되찾은 체력과 오른 레벨은 터진 다음에 보여 준다', () => {
    const list: BattleEvent[] = [
      { t: 'skill', uid: 'me', skill: 'pierce', targets: ['a', 'b'], lv: 1 },
      hit('a', 0), { t: 'heal', uid: 'me', amount: 5, hp: 40 }, { t: 'down', uid: 'a' }, { t: 'burst', uid: 'a' }, hit('me', 20), hit('b', 0), { t: 'heal', uid: 'me', amount: 5, hp: 25 }, { t: 'down', uid: 'b' }, { t: 'level', uid: 'me', level: 9, hp: 90, maxHp: 90, mp: 9, maxMp: 9 },
    ];
    expect(kinds(arrange(list))).toEqual(['skill:me', 'damage:a', 'damage:b', 'heal:me', 'down:a', 'down:b', 'burst:a', 'damage:me', 'heal:me', 'level:me']);
  });

  it('같은 사람이 같은 기술로 옮겨 갈 때만 제자리로 돌아가지 않는다', () => {
    const cast = (skill: SkillId, uid = 'me', echo = false): Extract<BattleEvent, { t: 'skill' }> => ({ t: 'skill', uid, skill, targets: ['a'], lv: 1, ...(echo && { echo }) });
    expect(goesOn(cast('phantom'), cast('phantom', 'me', true))).toBe(true);
    expect(goesOn(cast('rout', 'me', true), cast('rout', 'me', true))).toBe(true);
    expect(goesOn(cast('rout'), undefined)).toBe(false);
    expect(goesOn(cast('rout'), cast('rout'))).toBe(false);
    expect(goesOn(cast('rout'), cast('rout', 'you', true))).toBe(false);
    // 한 사람을 거듭 치는 기술은 옮겨 다니지 않는다
    expect(goesOn(cast('thunder'), cast('thunder', 'me', true))).toBe(false);
  });

  it('불꽃놀이는 한 발씩 터지는 차례를 지킨다', () => {
    const list: BattleEvent[] = [{ t: 'combo', uids: ['me', 'm'], combo: 'firedance', targets: ['a', 'b'] }, hit('a', 0), { t: 'down', uid: 'a' }, hit('b')];
    expect(arrange(list)).toEqual(list);
  });
});

const FOES: MobId[][] = [['lostwarrior', 'xfox', 'lostmage', 'losttaoist'], ['drowned', 'crab', 'turtle'], ['imugi', 'orb'], ['gumiho'], ['puffball', 'puffball', 'mold', 'puffball']];
function brawl(seed: number): Battle {
  const run = outfit(squad('warrior', 22, seed), 4);
  enter(run, FLOORS.length - 1);
  run.momentum = 100;
  return openBattle(run, place(run, FOES[seed % FOES.length]!), false);
}

describe('실제 싸움에서', () => {
  it('빠지거나 늘어나는 사건이 없고, 한 사람에게 일어난 일의 앞뒤가 바뀌지 않는다', () => {
    for (let seed = 1; seed <= 12; seed++) {
      const b = brawl(seed);
      for (let turn = 0; turn < 12 && !b.over; turn++) {
        const events = resolveRound(b, Object.fromEntries(living(b, 'ally').map((u) => [u.uid, auto(b, u)])));
        const shown = arrange(events);
        expect([...shown].sort(byText)).toEqual([...events].sort(byText));
        for (const u of b.units) {
          const life = (list: BattleEvent[]): BattleEvent[] => list.filter((e) => 'uid' in e && e.uid === u.uid && (isHit(e) || ['down', 'revive', 'level', 'heal'].includes(e.t)));
          expect(life(shown)).toEqual(life(events));
        }
        expect(shown.filter((e) => partOf(e) === null)).toEqual(events.filter((e) => partOf(e) === null));
      }
    }
  });
});

const byText = (a: BattleEvent, b: BattleEvent): number => (JSON.stringify(a) < JSON.stringify(b) ? -1 : 1);
