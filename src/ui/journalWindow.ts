import { fulfilled, progress, underway } from '../core/deeds';
import { count, knownRegions, met, type Run } from '../core/run';
import { goalOf } from '../core/story';
import type { MobId } from '../core/types';
import { BESTIARY, BESTIARY_IDS } from '../data/bestiary';
import { FEATS } from '../data/feats';
import { REGIONS, REGION_IDS } from '../data/floors';
import { MOBS, isLordly } from '../data/mobs';
import { NOTES } from '../data/story/notes';
import { button, el, keepFocus } from './dom';
import { paper } from './noteWindows';
import { featList } from './spotWindows';
import { SEAT, portrait } from './sprite';
import { openWindow } from './window';
import { digits } from './words';

type Tab = 'todo' | 'notes' | 'beasts' | 'feats';
const TABS: [Tab, string][] = [['todo', '할 일'], ['notes', '쪽지'], ['beasts', '도감'], ['feats', '기록']];

export const playTime = (seconds: number): string => {
  const m = Math.floor(seconds / 60);
  return m >= 60 ? `${Math.floor(m / 60)}시간 ${m % 60}분` : `${m}분`;
};

const present = (list: (HTMLElement | false | null)[]): HTMLElement[] => list.filter((x) => x instanceof HTMLElement);

/** 일지. 할 일, 주운 쪽지, 만난 몹, 이룬 기록을 모아 본다 */
export function journalWindow(run: Run): Promise<void> {
  return openWindow<void>({
    title: '일지',
    cls: 'journal paged',
    keys: ['j'],
    sound: 'page',
    escape: { value: undefined },
    fill: () => {
      let tab: Tab = 'todo';
      let mob: MobId | null = null;
      const tabs = el('div', { class: 'tabs text', attrs: { role: 'tablist' } });
      const body = el('div', 'stack');

      const todo = (): HTMLElement[] => {
        const goal = goalOf(run);
        const quests = underway(run);
        return present([
          goal !== '' && el('p', 'goal-line', goal),
          ...quests.map((q) => el('div', 'todo', el('p', '', q.title), el('p', 'gear-sub', fulfilled(run, q.id) ? '다 했다. 게시판에 알리면 된다.' : `${q.need.label} ${progress(run, q.id)}/${q.need.n}`))),
          quests.length === 0 && el('p', 'gear-sub', '맡은 부탁이 없다. 버들골 게시판에 묵은 부탁이 붙어 있다.'),
          run.wish && el('p', 'gear-sub', `돌탑의 소원이 ${run.wish.left}번 더 이어진다`),
        ]);
      };

      const deeds = (): HTMLElement[] => {
        const stat = (name: string, value: string): HTMLElement => el('li', '', el('span', '', name), el('b', '', value));
        return [
          el('ul', 'stats', stat('플레이 시간', playTime(run.seconds)), stat('이긴 싸움', `${count(run, 'win')}번`), stat('잡은 몹', `${count(run, 'kill')}마리`), stat('쓰러짐', `${count(run, 'fall')}번`), stat('합격기', `${count(run, 'combo')}번`), stat('걸은 길', `${digits(count(run, 'step'))}걸음`)),
          el('h3', 'sub-title', `비석에 새겨진 기록 ${run.feats.length}/${FEATS.length}`),
          featList(run),
        ];
      };

      const notes = (): HTMLElement[] =>
        REGION_IDS.map((r) => {
          const all = NOTES.filter((n) => n.region === r);
          const got = all.filter((n) => run.notes.includes(n.id));
          return el('section', 'stack', el('h3', 'sub-title', `${knownRegions(run).includes(r) ? REGIONS[r].name : '아직 모르는 곳'} ${got.length}/${all.length}`), ...got.map((n) => paper(n, run.replied.includes(n.id))));
        });

      const beasts = (): HTMLElement[] => {
        const beatenTimes = (id: MobId): number => count(run, `kill:${id}`);
        const done = BESTIARY_IDS.filter((id) => beatenTimes(id) > 0).length;
        const cell = (id: MobId): HTMLElement => {
          const b = button([portrait(id, met(run, id), isLordly(id) ? SEAT.lord : SEAT.cell)], () => {
            mob = mob === id ? null : id;
            keepFocus(draw);
            // 설명은 그림들 위에 나온다
            if (mob) body.closest('.window-body')?.scrollTo({ top: 0 });
          }, 'beast');
          b.dataset.sound = 'move';
          b.disabled = !met(run, id);
          b.setAttribute('aria-pressed', String(mob === id));
          b.setAttribute('aria-label', met(run, id) ? MOBS[id].name : '아직 만나지 못한 것');
          return b;
        };
        const about = mob ? BESTIARY[mob]! : null;
        return present([
          el('p', 'gear-sub', `물리친 것 ${done}/${BESTIARY_IDS.length}. 그림을 누르면 자세히 본다.`),
          about && mob ? el('div', 'beast-info', portrait(mob, true, SEAT.entry), el('div', '', el('p', '', el('b', '', MOBS[mob].name), el('span', 'info-note', beatenTimes(mob) > 0 ? ` ${beatenTimes(mob)}번 물리침` : ' 아직 이기지 못했다')), el('p', '', about[0]), el('p', 'gear-sub', about[1]))) : null,
          el('div', 'beasts', ...BESTIARY_IDS.filter((id) => !isLordly(id)).map(cell)),
          el('h3', 'sub-title', '사냥터의 주인'),
          el('div', 'beasts lords', ...BESTIARY_IDS.filter(isLordly).map(cell)),
        ]);
      };

      const draw = (): void => {
        tabs.replaceChildren(
          ...TABS.map(([id, name]) => {
            const b = button(name, () => {
              tab = id;
              keepFocus(draw);
              body.closest('.window-body')?.scrollTo({ top: 0 });
            }, 'tab');
            b.dataset.sound = 'move';
            b.setAttribute('role', 'tab');
            b.setAttribute('aria-selected', String(tab === id));
            return b;
          }),
        );
        body.replaceChildren(...(tab === 'todo' ? todo() : tab === 'notes' ? notes() : tab === 'beasts' ? beasts() : deeds()));
      };
      draw();
      return [tabs, body];
    },
  });
}
