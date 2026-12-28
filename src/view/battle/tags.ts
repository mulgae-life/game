// 적의 머리 위에 띄우는 예고 글과, 겨눈 적을 가리키는 세모의 자리. 화면의 크기와 선 자리만 보고 정한다. 길이는 모두 도트다

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

/** 머리 꼭대기의 한가운데 */
export interface Head {
  x: number;
  top: number;
}

/** 싸움터에 선 하나 */
export interface Stood extends Head {
  /** 몸이 차지한 네모. 숨어서 보이지 않으면 null */
  body: Box | null;
  /** 체력 막대와 그 아래의 상태 그림. 없으면 null */
  bar: Box | null;
  /** 몸집이 큰 주인인지 */
  lord: boolean;
  /** 주인의 눈과 입이 있는 높이. 머리 꼭대기에서 잰다 */
  face?: readonly [from: number, to: number];
  /** 띄울 글의 꼴마다의 너비. 긴 꼴부터 적는다. 띄울 글이 없으면 비운다 */
  wide: readonly number[];
}

/** 글을 놓은 자리 */
export interface Tag {
  /** 고른 꼴의 차례 */
  form: number;
  x: number;
  /** 글의 아래 끝 */
  y: number;
  w: number;
}

export interface Sky {
  /** 화면의 폭 */
  right: number;
  /** 가로로 from부터 to까지를 덮은 위쪽 판의 아래 끝. 없으면 0 */
  roof(from: number, to: number): number;
  /** 먼저 떠 있는 작은 표시. 노려지는 사람의 붉은 느낌표 */
  marks: readonly Box[];
}

/** 글 한 줄의 높이. 획은 아래 끝에서 INK만큼 올라간 데까지 찬다 */
const LINE = 19;
const INK = 16;
/** 머리와 글 사이 */
const CLEAR = 4;
/** 글을 올리거나 옆으로 밀어 볼 간격과, 내리고 올려 볼 높이. 위도 옆도 막혔으면 제 이마를 덮을 만큼, 주인은 얼굴 아래로 chest만큼 내려 가슴께까지 내린다 */
const STEP = 4;
const LIFT = { up: 32, down: 16, chest: 26 };
/** 옆으로 밀어도 글이 이만큼은 제 머리 위에 걸친다 */
const HOLD = 6;
/** 나란한 글 사이에 두려는 틈. 맞닿으면 한 낱말로 읽힌다 */
const APART = 4;
/** 따로 재지 않은 주인의 얼굴 높이. 관과 뿔은 가려도 된다 */
const FACE = [10, 46] as const;
/** 덮은 넓이 하나의 값. 글끼리는 겹치지 않는 것이 먼저고, 체력 막대와 작은 표시, 주인의 얼굴, 몸의 차례로 비켜 간다 */
const OVER = { tag: 9, near: 1, mark: 3, face: 2, body: 1 };
/** 글끼리 조금이라도 겹치는 값과, 줄인 글에서 사라지는 너비 하나의 값 */
const CLASH = 2000;
const SHORT = 4;
/** 글은 남의 머리보다 제 머리에 margin만큼은 더 가까워야 한다. 모자라는 거리 하나의 값이 each다 */
const STRAY = { margin: 12, each: 20 };
/** 모두를 다시 놓아 보는 횟수 */
const ROUNDS = 4;

/** 두 네모가 겹친 넓이 */
export const shared = (a: Box, b: Box): number => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
/** 글의 획이 차지하는 네모 */
export const inked = ({ x, y, w }: Omit<Tag, 'form'>): Box => ({ x, y: y - INK, w, h: INK - 1 });
const widened = (b: Box, by: number): Box => ({ ...b, x: b.x - by, w: b.w + by * 2 });

/** 자리가 모자랄 때 쓸 꼴까지, 긴 것부터 적는다. 자세의 이름은 그림만 남기고, 하려는 일은 뒤의 낱말부터 줄인다 */
export function formsOf(text: string, stance: boolean): string[] {
  if (stance) return [text, ''];
  const words = text.split(' ');
  return words.map((_, i) => (i === 0 ? text : `${words.slice(0, -i).join(' ')}…`));
}

/** 글이 그 머리에서 떨어진 거리. 몸집이 큰 주인은 몸의 폭 안에 있으면 머리 위에 있는 것으로 보고, 제 글이면 몸 위 어디든 떨어지지 않은 것으로 본다 */
function away(s: Stood, t: Box, own = false): number {
  const big = s.lord ? s.body : null;
  const [left, right] = big ? [big.x, big.x + big.w] : [s.x, s.x];
  const [y, from] = [t.y + INK, s.top - CLEAR];
  return Math.max(0, left - (t.x + t.w), t.x - right) + Math.max(from - y, y - (big && own ? big.y + big.h : from));
}

/** 글을 놓아 볼 자리 하나. cost는 다른 글을 빼고 셈한 값이다 */
interface Try {
  tag: Tag;
  ink: Box;
  cost: number;
}

/** 이 적의 글을 놓아 볼 자리 모두. 덜 가리는 것부터 적는다 */
function tries(me: Stood, rest: readonly Stood[], { right, roof, marks }: Sky): Try[] {
  const spanOf = (s: Stood): readonly [number, number] => s.face ?? FACE;
  const faceOf = (s: Stood): Box | null => (s.lord && s.body ? { ...s.body, y: s.top + spanOf(s)[0], h: spanOf(s)[1] - spanOf(s)[0] } : null);
  const small = [...marks, ...rest.flatMap((o) => (o.bar ? [widened(o.bar, 2)] : []))];
  const faces = [me, ...rest].flatMap((s) => faceOf(s) ?? []);
  const bodies = [me, ...rest].flatMap((s) => (s.lord ? [] : (s.body ?? [])));
  const over = (ink: Box, list: readonly Box[]): number => list.reduce((n, b) => n + shared(ink, b), 0);
  return me.wide.flatMap((w, form) => {
    const mid = me.x - w / 2;
    const hold = Math.min(HOLD, w / 2);
    // 몸집이 큰 주인의 글은 머리에서 벗어나 앞쪽으로 비켜 서도 임자를 알아본다
    const least = me.lord && me.body ? Math.min(mid, me.body.x - w) : me.x + hold - w;
    const most = me.x - hold;
    const out = new Map<string, Try>();
    for (let at = mid - Math.floor((mid - least) / STEP) * STEP; at <= most; at += STEP) {
      const x = Math.round(Math.min(right - w - 2, Math.max(2, at)));
      const low = roof(x, x + w) + LINE;
      for (let lift = me.lord ? -(spanOf(me)[1] + LIFT.chest) : -LIFT.down; lift <= LIFT.up; lift += STEP) {
        const y = Math.round(Math.max(low, me.top - CLEAR - lift));
        const key = `${x},${y}`;
        if (out.has(key)) continue;
        const tag = { form, x, y, w };
        const ink = inked(tag);
        const own = away(me, ink, true);
        const other = Math.min(Infinity, ...rest.map((o) => away(o, ink)));
        const stray = Math.max(0, own + STRAY.margin - other) * STRAY.each;
        out.set(key, { tag, ink, cost: over(ink, small) * OVER.mark + over(ink, faces) * OVER.face + over(ink, bodies) * OVER.body + stray + Math.abs(me.top - CLEAR - y) + Math.abs(x - mid) / 2 + (me.wide[0]! - w) * SHORT });
      }
    }
    return [...out.values()];
  }).sort((a, b) => a.cost - b.cost);
}

/** 두 글을 함께 놓는 값 */
function clash(a: Try, b: Try): number {
  const over = shared(a.ink, b.ink);
  return (over > 0 ? CLASH + over * OVER.tag : 0) + shared(a.ink, widened(b.ink, APART)) * OVER.near;
}

/** 적마다 글을 놓을 자리. 띄울 글이 없으면 null */
export function tagsOf(all: readonly Stood[], sky: Sky): (Tag | null)[] {
  const told = all.filter((s) => s.wide.length > 0);
  const lists = told.map((s) => tries(s, all.filter((x) => x !== s), sky));
  /** order의 차례로 하나씩 놓고, 나중에 놓은 글이 앞의 글을 밀어낼 수 있게 몇 번 다시 고른다 */
  const settle = (order: readonly number[]): { put: Map<number, Try>; cost: number } => {
    const put = new Map<number, Try>();
    const others = (i: number): Try[] => [...put].flatMap(([j, t]) => (j === i ? [] : [t]));
    for (let round = 0; round < ROUNDS; round++) {
      for (const i of order) {
        const rest = others(i);
        let least = Infinity;
        for (const t of lists[i]!) {
          if (t.cost >= least) break;
          const cost = rest.reduce((n, o) => n + clash(t, o), t.cost);
          if (cost >= least) continue;
          least = cost;
          put.set(i, t);
        }
      }
    }
    return { put, cost: [...put].reduce((n, [i, t]) => n + t.cost + others(i).reduce((m, o) => m + clash(t, o) / 2, 0), 0) };
  };
  const by = (key: (s: Stood) => number): number[] => told.map((_, i) => i).sort((a, b) => key(told[a]!) - key(told[b]!));
  // 놓는 차례에 따라 막다른 데로 몰리기도 하므로, 앞뒤와 양옆에서 시작해 보고 가장 덜 가리는 것을 쓴다
  const best = [by((s) => -s.top), by((s) => s.top), by((s) => s.x), by((s) => -s.x)].map(settle).reduce((p, c) => (c.cost < p.cost ? c : p));
  return all.map((s) => best.put.get(told.indexOf(s))?.tag ?? null);
}

/** 세모의 폭과, 위아래로 까딱이는 높이 */
const ARROW = { w: 13, sway: 4 };

/** 겨눈 적을 가리키는 세모의 아래 끝. 머리 바로 위, 제 글의 위, 제 글의 아래 가운데 글과 남의 몸을 가장 덜 덮는 자리다. 남의 몸에 놓이면 그쪽을 겨눈 것으로 읽힌다 */
export function arrowOf(s: Head, own: Tag | null, tags: readonly Tag[], others: readonly Box[], { roof }: Sky): number {
  const x = s.x - ARROW.w / 2;
  const least = roof(x, x + ARROW.w) + INK;
  const shy = [...tags.map(inked), ...others];
  const cost = (y: number): number => {
    const ink = { x, y: y - INK - ARROW.sway, w: ARROW.w, h: INK - 1 + ARROW.sway };
    return shy.reduce((n, b) => n + shared(ink, b), 0) + Math.abs(s.top - CLEAR - y);
  };
  return [s.top - CLEAR, ...(own ? [own.y - INK, own.y + INK + ARROW.sway] : [])].map((y) => Math.max(least, y)).reduce((p, c) => (cost(c) < cost(p) ? c : p));
}
