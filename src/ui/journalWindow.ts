import { assetUrl, bossSheet, mobSheet } from '../assets';
import { fulfilled, progress, underway } from '../core/deeds';
import { count, openRegions, type Run } from '../core/run';
import { goalOf } from '../core/story';
import type { MobId, RegionId } from '../core/types';
import { BESTIARY, BESTIARY_IDS } from '../data/bestiary';
import { FEATS } from '../data/feats';
import { REGIONS, REGION_IDS } from '../data/floors';
import { isBoss, MOBS } from '../data/mobs';
import { NOTES } from '../data/story/notes';
import { button, el, keepFocus } from './dom';
import { paper } from './noteWindows';
import { featList } from './spotWindows';
import { closeFoot, openWindow } from './window';

type Tab = 'todo' | 'notes' | 'beasts' | 'feats';
const TABS: [Tab, string][] = [['todo', '할 일'], ['notes', '쪽지'], ['beasts', '도감'], ['feats', '기록']];

export const playTime = (seconds: number): string => {
  const m = Math.floor(seconds / 60);
  return m >= 60 ? `${Math.floor(m / 60)}시간 ${m % 60}분` : `${m}분`;
};

const present = (list: (HTMLElement | false | null)[]): HTMLElement[] => list.filter((x) => x instanceof HTMLElement);

/** 도감의 그림. 아직 못 만난 것은 그림자로 보인다 */
function portrait(mob: MobId, known: boolean): HTMLElement {
  const boss = isBoss(mob) || mob === 'orb';
  const b = boss ? bossSheet(mob) : null;
  const m = boss ? null : mobSheet(mob);
  const w = b ? b.fw : m!.fw;
  const h = b ? b.fh : m!.fh;
  const sheet = boss ? (mob === 'gumiho' ? 'gumiho' : `boss_${mob}`) : m!.sheet;
  // 그림 한 줄에 자세가 몇 칸 있는지. 몹은 모두 다섯이다
  const cols = b ? Math.max(...b.rows.flatMap((r) => Object.values(r).filter((n) => n !== undefined))) + 1 : 5;
  return el('i', {
    class: `portrait ${boss ? 'big' : ''} ${known ? '' : 'unknown'}`, attrs: { 'aria-hidden': 'true' },
    style: { '--w': String(w), '--h': String(h), '--cols': String(cols), '--row': String(m?.row ?? 0), 'background-image': `url(${assetUrl(`${sheet}.png`)})` },
  });
}

/** 일지. 할 일, 주운 쪽지, 만난 몹, 이룬 기록을 모아 본다 */
export function journalWindow(run: Run): Promise<void> {
  return openWindow<void>({
    title: '일지',
    cls: 'journal',
    key: 'j',
    sound: 'page',
    escape: { value: undefined },
    fill: (close) => {
      let tab: Tab = 'todo';
      let mob: MobId | null = null;
      const tabs = el('div', { class: 'tabs text', attrs: { role: 'tablist' } });
      const body = el('div', 'stack');

      const todo = (): HTMLElement[] => {
        const goal = goalOf(run);
        const quests = underway(run);
        const stat = (name: string, value: string): HTMLElement => el('li', '', el('span', '', name), el('b', '', value));
        return present([
          goal !== '' && el('p', 'goal-line', goal),
          ...quests.map((q) => el('div', 'todo', el('p', '', q.title), el('p', 'gear-sub', fulfilled(run, q.id) ? '다 했다. 게시판에 알리면 된다' : `${q.need.label} ${progress(run, q.id)}/${q.need.n}`))),
          quests.length === 0 && el('p', 'gear-sub', '맡은 부탁이 없다. 버들골 게시판에 묵은 부탁이 붙어 있다.'),
          run.wish && el('p', 'gear-sub', `돌탑의 소원이 ${run.wish.left}번 더 이어진다`),
          el('ul', 'stats', stat('놀이 시간', playTime(run.seconds)), stat('이긴 싸움', `${count(run, 'win')}번`), stat('잡은 몹', `${count(run, 'kill')}마리`), stat('쓰러짐', `${count(run, 'fall')}번`), stat('합격기', `${count(run, 'combo')}번`), stat('걸은 길', `${count(run, 'step')}걸음`)),
        ]);
      };

      const known = (r: RegionId): boolean => run.loop > 0 || openRegions(run).includes(r);
      const notes = (): HTMLElement[] =>
        REGION_IDS.map((r) => {
          const all = NOTES.filter((n) => n.region === r);
          const got = all.filter((n) => run.notes.includes(n.id));
          return el('section', 'stack', el('h3', 'sub-title', `${known(r) ? REGIONS[r].name : '아직 모르는 곳'} ${got.length}/${all.length}`), ...got.map((n) => paper(n, run.replied.includes(n.id))));
        });

      const beasts = (): HTMLElement[] => {
        const met = (id: MobId): boolean => count(run, `kill:${id}`) > 0;
        const seen = BESTIARY_IDS.filter(met).length;
        const cells = BESTIARY_IDS.map((id) => {
          const b = button([portrait(id, met(id))], () => {
            mob = mob === id ? null : id;
            keepFocus(draw);
            // 설명은 그림들 위에 나온다
            if (mob) body.closest('.window-body')?.scrollTo({ top: 0 });
          }, 'beast');
          b.dataset.sound = 'move';
          b.disabled = !met(id);
          b.setAttribute('aria-pressed', String(mob === id));
          b.setAttribute('aria-label', met(id) ? MOBS[id].name : '아직 만나지 못한 것');
          return b;
        });
        const about = mob ? BESTIARY[mob]! : null;
        return present([
          el('p', 'gear-sub', `물리친 것 ${seen}/${BESTIARY_IDS.length}. 그림을 누르면 자세히 본다.`),
          about && mob ? el('div', 'beast-info', portrait(mob, true), el('div', '', el('p', '', el('b', '', MOBS[mob].name), el('span', 'info-note', ` ${count(run, `kill:${mob}`)}번 물리침`)), el('p', '', about[0]), el('p', 'gear-sub', about[1]))) : null,
          el('div', 'beasts', ...cells),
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
        body.replaceChildren(...(tab === 'todo' ? todo() : tab === 'notes' ? notes() : tab === 'beasts' ? beasts() : [el('p', 'gear-sub', `비석에 새겨진 기록 ${run.feats.length}/${FEATS.length}`), featList(run)]));
      };
      draw();
      return [tabs, body, closeFoot(() => close(undefined))];
    },
  });
}
