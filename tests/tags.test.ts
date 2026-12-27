import { describe, expect, it } from 'vitest';
import { beside, stand, throne, yardOf } from '../src/view/battle/stand';
import { arrowOf, formsOf, inked, shared, tagsOf, type Box, type Head, type Sky, type Stood, type Tag } from '../src/view/battle/tags';
import { FIELDS, groundOf, nameOf, TALLEST, type Field } from './screens';

/** 곁에 서는 몹의 몸(도트) */
const PUP = { w: 36, h: 40 };
/** 예고 글의 너비. 테두리까지 한글은 12, 숫자는 8, 빈칸은 5도트다 */
const wideOf = (text: string): number => (text === '' ? 0 : [...text].reduce((n, c) => n + (/\d/.test(c) ? 8 : c === ' ' ? 5 : 12), 3));
/** 글 앞에 붙는 자세 그림 */
const ICON = 14;
const deed = (text: string): number[] => formsOf(text, false).map(wideOf);
const named = (text: string): number[] => formsOf(text, true).map((f) => ICON + wideOf(f));

const mob = ({ x, y }: { x: number; y: number }, wide: readonly number[] = []): Stood => ({
  x, top: y - PUP.h, body: { x: x - PUP.w / 2, y: y - PUP.h, w: PUP.w, h: PUP.h }, bar: { x: x - 15, y: y + 2, w: 30, h: 5 }, lord: false, wide,
});
const skyOf = (f: Field): Sky => {
  const { right, roof } = groundOf(f);
  return { right, roof, marks: [] };
};
const open = (right = 400): Sky => ({ right, roof: () => 0, marks: [] });
const boxes = (tags: readonly (Tag | null)[]): Box[] => tags.flatMap((t) => (t ? [inked(t)] : []));
/** 겹친 글이 있는지 */
const clash = (tags: readonly (Tag | null)[]): boolean => boxes(tags).some((a, i, all) => all.slice(i + 1).some((b) => shared(a, b) > 0));
/** 앞줄과 뒷줄에 나눠 선 적. 앞줄부터 적는다 */
const pack = (f: Field, front: readonly number[][], back: readonly number[][] = []): Stood[] => {
  const y = yardOf('enemy', groundOf(f));
  const lanes = [front.length, back.length] as const;
  return [...front.map((w, i) => mob(stand(y, 0, i, lanes), w)), ...back.map((w, i) => mob(stand(y, 1, i, lanes), w))];
};

describe('예고 글의 꼴', () => {
  it('자리가 모자라면 하려는 일은 뒤의 낱말부터 줄이고, 자세의 이름은 그림만 남긴다', () => {
    expect(formsOf('3턴 뒤 깨어난다', false)).toEqual(['3턴 뒤 깨어난다', '3턴 뒤…', '3턴…']);
    expect(formsOf('사냥한다', false)).toEqual(['사냥한다']);
    expect(formsOf('맹공', true)).toEqual(['맹공', '']);
  });
});

describe('예고 글의 자리', () => {
  const HATCH = deed('3턴 뒤 깨어난다');
  const PACKS: [string, number[][], number[][]][] = [
    ['알 둘', [HATCH, HATCH], []],
    ['앞뒤로 둘씩', [named('맹공'), deed('사냥한다')], [deed('기를 모은다'), named('선공')]],
    ['셋이 한 줄', [deed('사냥한다'), HATCH, deed('뒷줄을 노린다')], []],
    ['앞에 하나 뒤에 둘', [deed('막아도 뚫는다')], [deed('여러 번 찬다'), HATCH]],
  ];

  // 주인이 없으면 위쪽 판이 한 줄이다
  const SCREENS = FIELDS.filter((x) => x.roof < TALLEST);

  it('어느 화면에서나 글끼리 겹치지 않고, 화면 안에서 위쪽 판의 아래에 뜬다', () => {
    for (const [what, front, back] of PACKS) for (const f of SCREENS) {
      const all = pack(f, front, back);
      const sky = skyOf(f);
      const tags = tagsOf(all, sky);
      const name = `${what}, ${nameOf(f)}: ${JSON.stringify(tags)}`;
      expect(clash(tags), name).toBe(false);
      for (const t of tags) {
        expect(t!.x, name).toBeGreaterThanOrEqual(0);
        expect(t!.x + t!.w, name).toBeLessThanOrEqual(sky.right);
        expect(inked(t!).y, name).toBeGreaterThanOrEqual(sky.roof(0, 0));
      }
    }
  });

  it('눕힌 화면에서는 글이 남의 머리보다 제 머리에 더 가깝다', () => {
    /** 글과 머리 사이. 머리와 글 사이의 틈만큼은 눈으로 가리지 못한다 */
    const far = (s: Head, t: Box): number => Math.max(0, s.x - (t.x + t.w), t.x - s.x) + Math.max(0, Math.abs(s.top - (t.y + t.h)) - 6);
    for (const [what, front, back] of PACKS) for (const f of SCREENS.filter((x) => x.w >= 540 && x.h < x.w)) {
      const all = pack(f, front, back);
      tagsOf(all, skyOf(f)).forEach((t, i) => {
        for (const [j, o] of all.entries()) if (j !== i) expect(far(all[i]!, inked(t!)), `${what}, ${nameOf(f)}: ${i}의 글이 ${j}의 머리에 붙음`).toBeLessThanOrEqual(far(o, inked(t!)));
      });
    }
  });

  it('자리가 넉넉하면 줄이지 않고 제 머리 바로 위 한가운데에 띄운다', () => {
    const all = [mob({ x: 100, y: 120 }, HATCH), mob({ x: 260, y: 120 }, named('수비'))];
    const tags = tagsOf(all, open());
    tags.forEach((t, i) => {
      expect(t!.form).toBe(0);
      expect(Math.abs(t!.x + t!.w / 2 - all[i]!.x)).toBeLessThanOrEqual(1);
      expect(t!.y).toBe(all[i]!.top - 4);
    });
  });

  it('겹칠 글만 줄이고, 떨어져 선 적의 글은 그대로 둔다', () => {
    // 바짝 붙은 둘의 글을 한 줄로도 두 줄로도 다 펼 수 없는 낮은 화면
    const low: Sky = { right: 420, roof: () => 62, marks: [] };
    const tags = tagsOf([mob({ x: 40, y: 125 }, HATCH), mob({ x: 64, y: 125 }, HATCH), mob({ x: 330, y: 125 }, HATCH)], low);
    expect(clash(tags)).toBe(false);
    expect(tags.slice(0, 2).some((t) => t!.form > 0)).toBe(true);
    expect(tags[2]!.form).toBe(0);
  });

  it('윗사람의 체력 막대와, 노려지는 사람의 느낌표를 비켜 간다', () => {
    const [up, low] = [mob({ x: 100, y: 80 }), mob({ x: 126, y: 140 }, deed('사냥한다'))];
    const [, plain] = tagsOf([up, low], open());
    expect(shared(inked(plain!), up.bar!)).toBe(0);
    const mark = { x: plain!.x - 4, y: inked(plain!).y, w: 14, h: 15 };
    const [, aside] = tagsOf([up, low], { ...open(), marks: [mark] });
    expect(shared(inked(aside!), mark)).toBe(0);
  });

  it('주인의 글은 위쪽 판에 눌려 내려와도 얼굴을 비켜선다', () => {
    const body = { wide: [56, 56], tall: 108, rooted: false } as const;
    let pressed = 0;
    for (const f of FIELDS.filter((x) => x.w >= 540 && x.roof < TALLEST)) {
      const g = groundOf(f);
      // 판 아래에 한 사람의 키만큼도 남지 않는 화면에서는 비킬 데가 없다
      if (g.height - g.roof(0, 0) < 66) continue;
      const y = yardOf('enemy', g);
      const at = throne(y, g, body);
      const lord: Stood = { x: at.x, top: at.y - body.tall, body: { x: at.x - 56, y: at.y - body.tall, w: 112, h: body.tall }, bar: null, lord: true, wide: deed('하늘을 올려다본다') };
      const guard = mob(beside(y, g.right, { x: at.x, wide: body.wide }, 0, 1, { alone: true }), named('선공'));
      const [t, u] = tagsOf([lord, guard], skyOf(f));
      expect(clash([t!, u!]), nameOf(f)).toBe(false);
      // 머리 위에 글이 들어갈 틈이 없는 화면
      if (lord.top - 4 - 19 >= g.roof(0, 0)) continue;
      pressed += 1;
      expect(shared(inked(t!), { x: at.x - 24, y: lord.top + 12, w: 48, h: 34 }), `${nameOf(f)}: ${JSON.stringify([lord, t])}`).toBeLessThan(100);
    }
    expect(pressed).toBeGreaterThan(20);
  });
});

describe('겨눈 적을 가리키는 세모', () => {
  const ink = (s: Head, y: number): Box => ({ x: s.x - 6, y: y - 16, w: 12, h: 15 });

  it('글이 없으면 머리 바로 위, 있으면 글을 덮지 않는 자리에 뜬다', () => {
    const [bare, told] = [mob({ x: 100, y: 120 }), mob({ x: 200, y: 120 }, deed('사냥한다'))];
    const tags = tagsOf([bare, told], open());
    expect(arrowOf(bare, null, [], [], open())).toBe(bare.top - 4);
    const at = arrowOf(told, tags[1]!, [tags[1]!], [], open());
    expect(shared(ink(told, at), inked(tags[1]!))).toBe(0);
    expect(at).toBeLessThan(told.top);
  });

  it('머리 위가 판에 막혀 있으면 글의 아래에서 가리킨다', () => {
    const s = mob({ x: 100, y: 120 }, deed('사냥한다'));
    const low: Sky = { ...open(), roof: () => s.top - 24 };
    const [t] = tagsOf([s], low);
    const at = arrowOf(s, t!, [t!], [], low);
    expect(at).toBeGreaterThan(t!.y);
    expect(shared(ink(s, at), inked(t!))).toBe(0);
  });

  it('제 글의 위에 남의 글이 있으면 그것도 덮지 않는다', () => {
    const [up, low] = [mob({ x: 104, y: 92 }, deed('3턴 뒤 깨어난다')), mob({ x: 100, y: 120 }, deed('사냥한다'))];
    const tags = tagsOf([up, low], open()) as Tag[];
    for (const [s, t] of [[up, tags[0]!], [low, tags[1]!]] as const) for (const o of tags) expect(shared(ink(s, arrowOf(s, t, tags, [], open())), inked(o))).toBeLessThan(40);
  });

  it('제 글의 위에 뒷줄에 선 몸이 있으면 제 이마로 내려온다', () => {
    const [back, front] = [mob({ x: 212, y: 84 }), mob({ x: 200, y: 130 }, deed('사냥한다'))];
    const tag = tagsOf([back, front], open())[1]!;
    const at = (others: readonly Box[]): number => arrowOf(front, tag, [tag], others, open());
    expect(shared(ink(front, at([])), back.body!)).toBeGreaterThan(60);
    expect(shared(ink(front, at([back.body!])), back.body!)).toBe(0);
    expect(shared(ink(front, at([back.body!])), front.body!)).toBeGreaterThan(60);
  });
});
