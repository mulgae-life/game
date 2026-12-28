import { NAMED_MAX, living } from '../core/battle';
import { caveOf, met, regionOf, type Run } from '../core/run';
import type { Battle, MobId, StatusId, Unit } from '../core/types';
import { BESTIARY } from '../data/bestiary';
import { hallOf } from '../data/cave';
import { ringOf } from '../data/floors';
import { MOBS, isBoss, isLord } from '../data/mobs';
import { STATUS_IDS, statusOf } from '../data/status';
import { helpLines } from './buddyWindow';
import { button, el } from './dom';
import { beastEntry } from './guide/beasts';
import { head, say, type Block, type Entry } from './guide/block';
import { draw, type Turn } from './guide/draw';
import { openWindow } from './window';
import { WASHERS, josa } from './words';

/** 처음 맞서는 주인과 왕은 요령을 미리 풀어 주지 않는다 */
const stranger = (id: MobId, level: number, who: string): Entry => ({ ...beastEntry(id, level, { fighting: true }), notes: [{ text: `처음 맞서는 ${who}. 머리 위에 뜨는 예고를 보고 자세를 고른다.` }] });

/** 저승 명부에 그어진 획. 상태는 아니지만 얼굴 옆에 함께 뜬다 */
function strokes(who: Unit[]): Entry[] {
  const named = who.filter((u) => (u.mem.named ?? 0) > 0);
  return named.length > 0 ? [{ pic: { icon: 's_named1' }, name: '명부', tag: named.map((u) => `${u.name} ${u.mem.named}획`).join(', '), notes: [{ text: `저승 까마귀가 이름을 부른 차례에 움직이면 한 획씩 그어진다. ${NAMED_MAX}획이면 쓰러진다. ${josa(WASHERS, '으로', '로')} 한 획을 지운다.` }] }] : [];
}

/** 지금 맞선 적과 모두에게 걸린 상태 */
export function infoBlocks(b: Battle, run: Run): Block[] {
  const foes = living(b, 'enemy');
  // 연습장의 허수아비는 풀어 쓸 것이 없다
  const kinds = foes.flatMap((u, i) => (u.mob && BESTIARY[u.mob] && foes.findIndex((x) => x.mob === u.mob) === i ? [{ id: u.mob, level: u.level }] : []));
  const all = [...living(b, 'ally'), ...foes];
  const on = (s: StatusId): Unit[] => all.filter((u) => (u.status[s] ?? 0) > 0);
  const marks = STATUS_IDS.flatMap((s): Entry[] => {
    const { icon, name, desc } = statusOf(s);
    const who = on(s);
    return icon && who.length > 0 ? [{ pic: { icon }, name, tag: who.map((u) => u.name).join(', '), notes: [{ text: desc }] }] : [];
  });
  const list = [...marks, ...strokes(all)];
  const tiger = caveOf(run) > 0 && hallOf(caveOf(run)) === 'tiger';
  const against: Block[] = kinds.length > 0 ? [head('맞선 적'), { kind: 'list', of: kinds.map(({ id, level }) => (isBoss(id) && !met(run, id) ? stranger(id, level, isLord(id) ? '주인이다' : tiger ? '호랑이다' : ringOf(regionOf(run).id) ? '신이다' : '왕이다') : beastEntry(id, level, { fighting: true }))) }] : [];
  const pal: Block[] = b.buddy ? [head('길동무'), { kind: 'list', of: [{ pic: { mob: b.buddy.mob, known: true }, name: MOBS[b.buddy.mob].name, notes: helpLines(b.buddy.mob, b.buddy.stage).map((text) => ({ text })) }] }] : [];
  return list.length > 0 ? [head('걸린 상태'), { kind: 'list', of: list }, ...against, ...pal] : [...against, ...pal, say('지금은 아무에게도 걸린 상태가 없다.')];
}

/** 싸우는 동안 펴 보는 정보. 여기서 설정과 설명서로 이어 간다 */
export function infoWindow(b: Battle, run: Run, t: { guide(): void; tune(): void }): Promise<void> {
  return openWindow<void>({
    title: '정보',
    cls: 'info-window',
    keys: ['h'],
    sound: 'page',
    escape: { value: undefined },
    fill: () => {
      const still: Turn = { reader: { run, inside: true, mouse: false, region: regionOf(run).id }, go: () => {}, pick: () => {} };
      return [el('div', 'stack page', ...infoBlocks(b, run).map((x) => draw(x, still))), el('div', 'window-foot', button('설명서', t.guide), button('설정', t.tune))];
    },
  });
}
