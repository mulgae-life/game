import type { BattleEvent } from '../../core/types';
import { QUIRKS } from './acts';

// 기술 하나가 벌인 일을 보여 주는 차례

/** 맞는 순간에 함께 터져야 하는 사건 */
export const isHit = (e: BattleEvent | undefined): boolean => e !== undefined && (e.t === 'block' || e.t === 'miss' || (e.t === 'damage' && (e.kind === 'hit' || e.kind === 'skill')));

/** 기술에 딸린 사건의 차례. 연계가 터지고, 맞고, 낫고, 상태가 걸리고, 쓰러지고, 자라고, 쓰러진 것이 터진다. 딸린 사건이 아니면 null */
export function partOf(e: BattleEvent): number | null {
  if (isHit(e)) return 0;
  switch (e.t) {
    case 'link':
      return -1;
    case 'heal':
    case 'mp':
    case 'shell':
      return 1;
    case 'form':
      return e.hit ? 2 : null;
    case 'quirk':
      return QUIRKS[e.trait]?.alone ? null : 2;
    case 'status':
    case 'interrupt':
    case 'momentum':
    case 'say':
      return 2;
    case 'down':
      return 3;
    case 'exp':
    case 'level':
    case 'learn':
      return 4;
    case 'burst':
      return 5;
    default:
      return null;
  }
}

/** 불꽃놀이는 한 발씩 터지는 맛이 있어 그대로 둔다 */
const opens = (e: BattleEvent): boolean => e.t === 'skill' || e.t === 'mobskill' || e.t === 'aid' || (e.t === 'combo' && e.combo !== 'firedance');

/**
 * 규칙은 한 명씩 차례로 셈해서 맞음, 화상, 쓰러짐이 사람마다 이어진다.
 * 그대로 보여 주면 한꺼번에 덮친 기술이 한 명씩 맞는 것처럼 보이므로 같은 일끼리 모은다.
 * 사건에는 그 순간의 체력이 적혀 있어, 한 사람에게 일어난 일의 앞뒤는 바꾸지 않는다.
 */
export function arrange(events: readonly BattleEvent[]): BattleEvent[] {
  const out: BattleEvent[] = [];
  for (let i = 0; i < events.length; ) {
    const head = events[i++]!;
    out.push(head);
    if (!opens(head)) continue;
    const run: { e: BattleEvent; part: number }[] = [];
    /** 사람마다 마지막으로 일어난 일의 차례 */
    const since = new Map<string, number>();
    // 기록은 바로 앞의 사건을 따라가고, 터져서 다치는 것은 그 터짐을 따라간다
    for (let part = -1, popped = false; i < events.length; i++) {
      const e = events[i]!;
      const own = e.t === 'log' || (popped && isHit(e)) ? part : partOf(e);
      if (own === null) break;
      popped = e.t === 'burst' || (popped && e.t === 'log');
      part = own;
      if ('uid' in e) since.set(e.uid, (part = Math.max(own, since.get(e.uid) ?? own)));
      run.push({ e, part });
    }
    out.push(...run.sort((a, b) => a.part - b.part).map((r) => r.e));
  }
  return out;
}
