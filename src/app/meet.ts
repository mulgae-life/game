/** 보냈지만 답을 듣지 못한 저장 */
export interface Sent {
  id: string;
  hash: string | null;
  /** 같은 글을 같은 이름표로 다시 보냈다. 다시 보낸 것이 거절되어도 앞의 것은 닿았을 수 있다 */
  again?: boolean;
  /** 이 칸에 다른 것을 새로 놓기 전에 보냈다. 닿았어도 지금 있는 것을 보낸 것이 아니다 */
  old?: boolean;
}

/** 칸마다, 서버와 어디까지 맞췄는지. 저장본 곁에 따로 적는다 */
export interface Link {
  /** 맞춘 때의 서버 자료 */
  era: string;
  /** 서버에 있다고 아는 저장의 이름표와 그 글의 지문. 한 번도 보내지 않았으면 빈 글과 null이다 */
  id: string;
  hash: string | null;
  /** 새로 놓고 아직 서버가 받지 않았다. 서버의 것과 글이 같아도 보내야, 앞서 지운 것이 늦게 닿아도 지워지지 않는다 */
  fresh: boolean;
  sent: Sent[];
  /** 이용자가 지웠다. 저장이 없다는 것만으로는 지운 것인지 알 수 없다 */
  gone: boolean;
  /** 두 기기에서 따로 이어서 해 하나를 골라야 한다 */
  torn: boolean;
  /** 이 화면보다 새 판에서 한 저장이라 읽을 수 없다 */
  newer: boolean;
  /** 이 기기에서 마지막으로 저장한 때(ms) */
  at: number;
}

/** 서버의 칸. hash는 지웠거나 쓴 적이 없으면 null, 읽을 수 없는 글이면 undefined다 */
export interface There {
  id: string;
  hash: string | null | undefined;
  /** 이 기기가 마지막으로 보내 서버가 받은 저장의 이름표 */
  mine?: string | null;
}

/** same 그대로 둔다, send 보낸다, take 받는다, clear 이 기기에서도 비운다, choose 고르게 한다, newer 새 판을 기다린다 */
export type Verdict = 'same' | 'send' | 'take' | 'clear' | 'choose' | 'newer';

/** 기기와 서버의 한 칸을 견주어 할 일을 정한다. 묻지 않고 사라지는 진행이 없게 한다. here는 기기에 있는 글의 지문이다 */
export function judge(here: string | null, link: Link, there: There, era: string): Verdict {
  const close = link.era === era;
  // 서버에 있는 것이 내가 아는 저장이면 그 뒤로 다른 기기가 손대지 않았다
  const base: Pick<Sent, 'hash' | 'old'> | undefined = !close ? undefined : link.id === there.id ? { hash: link.hash, old: link.fresh } : link.sent.find((s) => s.id === there.id);
  const theirs = there.hash === undefined ? 'newer' : 'take';
  if (here === null) {
    // 보낸 저장이 아직 닿는 중일 수 있으면, 그 뒤에 지웠다고 알려 두어야 늦게 닿은 것이 되살아나지 않는다
    if (there.hash === null) return link.gone && link.sent.some((s) => s.hash !== null) ? 'send' : 'same';
    return link.gone && base ? 'send' : theirs;
  }
  if (base) return here === base.hash && !base.old ? 'same' : 'send';
  if (here === there.hash) return link.fresh ? 'send' : 'same';
  // 닫히며 보낸 것은 답을 듣지 못해도 닿았을 수 있다
  const landed = link.sent.some((s) => s.id === there.mine && s.hash === here && !s.old);
  // 되돌린 자료라면 이 기기의 것이 더 새것일 수 있어, 그 뒤로 하지 않았어도 넘겨주지 않는다
  const idle = close && (here === link.hash || landed);
  if (there.hash === null) return idle && (landed || !link.fresh) ? 'clear' : 'send';
  if (there.hash === undefined) return 'newer';
  return idle ? 'take' : 'choose';
}

/** 글의 지문(53비트). 같은 글인지 견주는 데만 쓴다 */
export function hashOf(text: string): string {
  let [a, b] = [0xdeadbeef, 0x41c6ce57];
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i);
    a = Math.imul(a ^ c, 2654435761);
    b = Math.imul(b ^ c, 1597334677);
  }
  a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
  b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
  return (4294967296 * (2097151 & b) + (a >>> 0)).toString(36);
}
