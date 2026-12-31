import { dressOf, linksOf } from '../core/party';
import { leader, type Run } from '../core/run';
import { rivalsOf, type Drill, type Rival } from '../core/yard';
import type { Hero, LinkId } from '../core/types';
import { LINKS } from '../data/links';
import { SKILLS } from '../data/skills';
import { button, el, icon, keepFocus } from './dom';
import { heroWindow } from './heroWindow';
import { SEAT, face, portrait } from './sprite';
import { openWindow } from './window';
import { josa } from './words';

/** 방금 겨룬 것. before는 같은 상대와 그 전에 겨룬 결과다 */
export interface Past {
  rival: Rival;
  drill: Drill;
  before: Drill | null;
}

const ENDING = { win: '턴 만에 이겼다', lose: '턴을 버티다 모두 쓰러졌다', flee: '턴째에 그만두었다' } as const;

/** 지난번보다 나아졌는지 */
function compare({ drill, before }: Past): string | null {
  if (drill.result !== 'win' || before?.result !== 'win') return null;
  const gap = before.rounds - drill.rounds;
  return gap === 0 ? '지난번과 같다' : `지난번보다 ${Math.abs(gap)}턴 ${gap > 0 ? '빠르다' : '늦다'}`;
}

/** 지금 끼운 기술끼리 터뜨릴 수 있는 연계 */
function linkLine({ party, flags }: Run): HTMLElement {
  const names = linksOf(party, flags).map((l) => l.name).join(', ');
  return names ? el('p', 'link-note', icon('ui_link'), `지금 짜임으로 터지는 연계: ${names}`) : el('p', 'gear-sub', '지금 짜임으로는 터지는 연계가 없다.');
}

/** 연습장. 기술을 바꿔 끼우며 겨루고, 저마다 한 일을 견준다. 겨룰 상대를 돌려준다 */
export function yardWindow(run: Run, past: Past | null, onChange: () => void): Promise<Rival | null> {
  return openWindow<Rival | null>({
    title: '연습장',
    cls: 'yard twofold',
    escape: { value: null },
    fill: (close) => {
      const body = el('div', 'stack');
      const people = past?.drill.people;
      const most = Math.max(1, ...Object.values(people ?? {}).map((p) => p.dealt));

      const mate = (h: Hero): HTMLElement => {
        const did = people?.[h.uid];
        const notes = did && [`준 피해 ${did.dealt}`, did.taken > 0 && `받은 피해 ${did.taken}`, did.mended > 0 && `고친 체력 ${did.mended}`].filter((x) => x !== false);
        const b = button(
          [
            face(h.cls, dressOf(h)),
            el('span', 'yard-top', el('span', '', h.name), el('span', 'yard-skills', ...h.slots.map((id) => icon(SKILLS[id].icon)))),
            did && el('span', 'bar', el('i', { class: 'fill', style: { width: `${(did.dealt / most) * 100}%` } })),
            notes && el('small', '', notes.join(', ')),
          ],
          // 인물 창이 닫히며 초점이 이 단추로 돌아온 뒤에 다시 그린다
          () => void heroWindow(run, h.uid, onChange, 'skills').then(() => keepFocus(draw)),
          'yard-mate',
        );
        b.setAttribute('aria-label', `${h.name}, 기술을 바꾼다. 지금은 ${h.slots.map((id) => SKILLS[id].name).join(', ')}${notes ? `. ${notes.join(', ')}` : ''}`);
        return b;
      };

      const rival = (r: Rival): HTMLElement => {
        const again = past?.rival.id === r.id;
        const b = button(again ? '다시' : '겨룬다', () => close(r), again ? 'btn main' : 'btn');
        b.setAttribute('aria-label', `${r.name}, ${again ? '다시 ' : ''}겨룬다`);
        return el('div', 'goods', portrait(r.mobs[0]!, true, SEAT.row), el('div', '', el('p', '', r.name), el('p', 'gear-sub', r.desc)), b);
      };

      const draw = (): void => {
        const fired = past && (Object.entries(past.drill.links) as [LinkId, number][]).map(([id, n]) => `${LINKS[id].name} ${n}번`);
        const better = past && compare(past);
        body.replaceChildren(
          el(
            'div', 'stack',
            past
              ? el('div', 'goal-line', el('p', '', `${past.rival.name}, ${past.drill.rounds}${ENDING[past.drill.result]}`), better && el('p', 'gear-sub', better), fired && fired.length > 0 && el('p', 'link-note', icon('ui_link'), fired.join(', ')))
              : el('p', 'npc-say', '“여기서는 다쳐도 금세 낫는다. 쓴 것은 돌아오고, 얻는 것도 없지.”'),
            ...run.party.map(mate),
            run.party.length > 1 && linkLine(run),
            el('p', 'gear-sub', '사람을 누르면 기술을 바꿔 끼운다.'),
          ),
          el('div', 'stack', el('h3', 'sub-title', '겨룰 상대', el('small', '', `레벨이 낮으면 ${josa(String(leader(run).level), '으로', '로')} 올린다`)), ...rivalsOf(run).sort((a, z) => Number(z.id === past?.rival.id) - Number(a.id === past?.rival.id)).map(rival)),
        );
      };
      draw();
      return [body];
    },
  });
}
