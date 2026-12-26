import { describe, expect, it } from 'vitest';
import { forecast } from '../src/core/battle';
import { CLASS_IDS } from '../src/data/classes';
import { MOBS } from '../src/data/mobs';
import { STATUSES } from '../src/data/status';
import { COMBOS, SKILLS, STANCE_IDS, type SkillDef } from '../src/data/skills';
import type { ArtId, Battle, MobId, StanceId, Unit } from '../src/core/types';
import { all, calm, cast, damage, does, foe, freeze, hero, near, stage, still, sum } from './kit';

// 명령판의 예상치와 동료의 판단은 같은 셈을 쓴다. 기술을 더하거나 고쳐도 실제와 맞는지 표를 돌며 본다

const LIST = Object.values(SKILLS);
const HARMFUL = LIST.filter((s) => s.blow || s.follows);
/** 운(±7%)에 반올림을 더한 폭 */
const LUCK = 0.08;

interface Case {
  /** 겨루는 적. 적지 않으면 아무 성질도 없는 적이다 */
  mob?: MobId;
  stance?: StanceId;
  lv?: number;
  arts?: ArtId[];
  /** 겨루기 전에 두 사람을 손본다 */
  ready?(u: Unit, f: Unit): void;
}

function scene(s: SkillDef, c: Case): { b: Battle; u: Unit } {
  const b = stage({ heroes: [s.cls], mobs: [c.mob ?? 'lostwarrior'] });
  calm(b);
  const u = hero(b, s.cls);
  Object.assign(u, { arts: c.arts ?? [] });
  c.ready?.(u, foe(b));
  // 마력이 가득하면 쓰지 못하는 기술이 있다
  if (s.refills) u.mp = Math.round(u.maxMp / 2);
  return { b, u };
}

/** 예상치와, 그 기술로 끝까지 입힌 피해 */
function compare(s: SkillDef, c: Case = {}): { guess: number; real: number } {
  const { b, u } = scene(s, c);
  const f = foe(b);
  const o = cast(u, s.id, f, c.lv ?? 1, c.stance ?? 'normal');
  const guess = forecast(b, u, o)!;
  const ev = still(b, { [s.cls]: o });
  // 다음 턴에 떨어지는 것과 턴마다 타는 것까지 본다
  for (let i = 0; i < (s.later ? 1 : (s.sting?.turns ?? 0)); i++) ev.push(...still(b));
  // 칼에 바른 독은 예상치에 넣지 않는다
  const kinds = s.sting ? (['skill', s.sting.status] as const) : (['skill', 'hit'] as const);
  return { guess, real: sum(kinds.flatMap((k) => damage(ev, f, k))) };
}
const agree = (s: SkillDef, c: Case, why: string): void => {
  const { guess, real } = compare(s, c);
  expect(near(real, guess, LUCK), `${s.name} ${why}: 예상 ${guess}, 실제 ${real}`).toBe(true);
};

describe('모든 기술의 예상치', () => {
  it('어느 자세로 쓰든 실제 피해와 맞는다', () => {
    for (const s of HARMFUL) for (const stance of STANCE_IDS) agree(s, { stance }, stance);
  });

  it('숙련이 올라도 맞는다', () => {
    for (const s of HARMFUL) for (const lv of [2, 3, 4]) agree(s, { lv }, `${lv}단계`);
  });

  it('제게 걸린 힘과 적에게 걸린 약함까지 셈한다', () => {
    const cases: Record<string, Case['ready']> = {
      강신: (u) => (u.status.might = 6),
      매복: (u) => (u.status.hide = 6),
      쇠약: (_, f) => (f.status.curse = 6),
      무너짐: (_, f) => (f.status.broken = 6),
      '장비의 위력': (u) => (u.power = 40),
    };
    for (const s of HARMFUL) for (const [why, ready] of Object.entries(cases)) agree(s, { ready }, why);
    // 분신은 제 몸에만 거는 기술이라 그 직업만 지닌다
    for (const s of HARMFUL.filter((x) => x.cls === SKILLS.shadow.cls)) agree(s, { ready: (u) => (u.status.echo = 6) }, '분신');
  });

  it('껍데기가 깨지는 것까지 한 대씩 셈한다', () => {
    for (const s of HARMFUL) {
      // 껍데기가 막 깨진 턴에는 불씨가 한 번 더 아프게 탄다. 예상치에는 넣지 않는다
      for (const shell of s.sting ? [2, 3] : [1, 2, 3]) {
        agree(s, { mob: 'diver', ready: (_, f) => (f.mem.shell = shell) }, `껍데기 ${shell}겹`);
        if (s.cls === SKILLS.shadow.cls) agree(s, { mob: 'diver', ready: (u, f) => ((f.mem.shell = shell), (u.status.echo = 6)) }, `분신, 껍데기 ${shell}겹`);
      }
    }
  });

  it('잘 듣는 성질과 안 듣는 성질까지 셈한다', () => {
    for (const mob of ['fireant', 'frog', 'worm'] as const) for (const s of HARMFUL) agree(s, { mob }, MOBS[mob].name);
  });

  it('나중에 떨어지는 기술은 그때까지 남아 있을 상태만 셈한다', () => {
    const passing: Record<string, Case['ready']> = {
      강신: (u) => (u.status.might = 1),
      겁먹음: (u) => (u.status.fear = 1),
      쇠약: (_, f) => (f.status.curse = 1),
      무너짐: (_, f) => (f.status.broken = 1),
    };
    for (const s of HARMFUL.filter((x) => x.later)) for (const [why, ready] of Object.entries(passing)) agree(s, { ready }, why);
  });

  it('몸에 밴 재주까지 셈한다', () => {
    for (const s of HARMFUL.filter((x) => x.blow?.crit)) agree(s, { arts: ['keeneye'] }, '급소 눈썰미');
    for (const s of HARMFUL.filter((x) => x.blow?.hp)) agree(s, { arts: ['laststand'], ready: (u) => (u.hp = Math.round(u.maxHp * 0.2)) }, '배수진');
  });

  it('고치는 기술은 채운 만큼 맞는다', () => {
    for (const s of LIST.filter((x) => x.mend)) {
      for (const arts of [[], ['warmth']] as ArtId[][]) {
        const { b, u } = scene(s, { arts });
        Object.assign(u, { maxHp: 100_000, hp: 100 });
        const o = cast(u, s.id, u);
        const guess = forecast(b, u, o)!;
        const [heal] = all(still(b, { [s.cls]: o }), 'heal');
        expect(heal!.amount, s.name).toBe(guess);
      }
    }
  });

  it('앞사람이 모두 쓰러뜨릴 것으로 그려 본 싸움에서도 합격기의 예상치를 셈한다', () => {
    for (const c of Object.values(COMBOS).filter((x) => x.blow)) {
      const b = stage({ heroes: CLASS_IDS, mobs: ['rat'] });
      calm(b);
      const [u, order] = [hero(b, c.pair[0]), does({ kind: 'combo', combo: c.id, mate: c.pair[1], target: foe(b).uid })];
      const alone = forecast(b, u, order);
      foe(b).hp = 0;
      expect(forecast(b, u, order), c.name).toBe(alone);
      expect(alone).toBeGreaterThan(0);
    }
  });

  it('피해도 회복도 없는 기술에는 예상치가 없다', () => {
    for (const s of LIST.filter((x) => !x.blow && !x.follows && !x.mend && !x.sting)) {
      const { b, u } = scene(s, {});
      expect(forecast(b, u, cast(u, s.id, foe(b))), s.name).toBeNull();
    }
  });

  it('숨어 있다가 치는 기본 공격은 적힌 배만큼 세다', () => {
    const swing = (hidden: boolean): number => {
      const b = stage({ heroes: ['rogue'], mobs: ['lostwarrior'] });
      calm(b);
      freeze(b);
      const u = hero(b, 'rogue');
      if (hidden) u.status.hide = 3;
      return forecast(b, u, does({ kind: 'attack', target: foe(b).uid }))!;
    };
    expect(near(swing(true) / swing(false), STATUSES.hide.by, 0.02)).toBe(true);
  });
});
