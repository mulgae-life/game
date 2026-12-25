import { accept, finish, finished, fulfilled, posted, progress, underway } from '../core/deeds';
import { openRegions, type Run } from '../core/run';
import { REGIONS, REGION_IDS } from '../data/floors';
import { ITEMS, ITEM_IDS } from '../data/items';
import { QUEST_LIMIT, type QuestDef } from '../data/quests';
import { POSTS, viewsOf, type PostDef } from '../data/story/board';
import { button, el, keepFocus, uiSound } from './dom';
import { closeFoot, openWindow } from './window';

const rewardText = (q: QuestDef): string => [`${q.reward.coins}전`, ...ITEM_IDS.flatMap((id) => (q.reward.items?.[id] ? `${ITEMS[id].name} ${q.reward.items[id]}개` : []))].join(', ');

/** 게시판. 묵은 부탁을 맡고, 자유게시판의 글을 읽는다 */
export function boardWindow(run: Run, t: { onChange(): void; jingle(name: string): void }): Promise<void> {
  // 다음 날에는 열린 곳이 풀밭뿐이지만 붙어 있던 부탁까지 떼지는 않는다
  const tier = run.loop > 0 ? REGION_IDS.length - 1 : Math.max(...openRegions(run).map((r) => REGIONS[r].tier));
  const fallen = run.loop > 0 ? 7 : run.beaten.length;
  /** 마지막 날에 올라온 글은 다음 날부터 '그날 밤'의 글이다 */
  const dayOf = (p: PostDef): string => (run.loop > 0 && p.day === '오늘' ? '그날 밤' : p.day);
  return openWindow<void>({
    title: '버들골 게시판',
    cls: 'board-window',
    escape: { value: undefined },
    fill: (close) => {
      let tab: 'quests' | 'free' = 'quests';
      let reading: PostDef | null = null;
      const tabs = el('div', { class: 'tabs text', attrs: { role: 'tablist' } });
      const body = el('div', 'stack');

      const questRow = (q: QuestDef): HTMLElement => {
        const state = run.quests[q.id];
        const done = state?.done === true;
        const ready = !done && fulfilled(run, q.id);
        const act = !state
          ? button('맡는다', () => {
              if (!accept(run, q.id)) return;
              uiSound('page');
              t.onChange();
              keepFocus(draw);
            })
          : ready
            ? button('다 했다', () => {
                finish(run, q.id);
                t.jingle('item');
                t.onChange();
                keepFocus(draw);
              }, 'btn main')
            : null;
        if (act) act.dataset.sound = 'none';
        if (act && !state) act.disabled = underway(run).length >= QUEST_LIMIT;
        return el('article', `quest ${done ? 'done' : ready ? 'ready' : ''}`,
          el('div', 'quest-top', el('b', '', q.title), el('small', '', `${q.who}, ${q.day}`)),
          el('p', '', done ? `↳ ${q.who}: ${q.thanks}` : q.text),
          el('div', 'quest-foot', el('span', '', done ? '끝낸 부탁' : `${q.need.label} ${progress(run, q.id)}/${q.need.n}`), !done && el('span', 'gear-sub', `사례 ${rewardText(q)}`), act));
      };

      const postRow = (p: PostDef): HTMLElement => {
        const replies = p.replies.filter((r) => r.from <= fallen).length;
        const b = button([el('span', 'post-title', p.title, replies > 0 && el('i', 'post-count', ` [${replies}]`)), el('small', '', `${p.who}, ${dayOf(p)}, 조회 ${viewsOf(p, fallen).toLocaleString('ko-KR')}`)], () => {
          reading = p;
          draw();
          body.querySelector('button')?.focus();
        }, 'post');
        b.dataset.sound = 'page';
        return b;
      };

      const draw = (): void => {
        body.classList.toggle('posts', tab === 'free' && !reading);
        tabs.replaceChildren(
          ...([['quests', '부탁합니다'], ['free', '자유게시판']] as const).map(([id, name]) => {
            const b = button(name, () => {
              tab = id;
              reading = null;
              keepFocus(draw);
            }, 'tab');
            b.dataset.sound = 'move';
            b.setAttribute('role', 'tab');
            b.setAttribute('aria-selected', String(tab === id));
            return b;
          }),
        );
        if (tab === 'free' && reading) {
          const p = reading;
          const back = button('목록으로', () => {
            reading = null;
            draw();
            body.querySelector('button')?.focus();
          });
          back.dataset.sound = 'cancel';
          body.replaceChildren(
            back,
            el('article', 'post-body', el('b', '', p.title), el('small', '', `${p.who}, ${dayOf(p)}, 조회 ${viewsOf(p, fallen).toLocaleString('ko-KR')}`), ...p.text.map((x) => el('p', '', x)),
              el('ul', 'replies', ...p.replies.filter((r) => r.from <= fallen).map((r) => el('li', '', el('b', '', r.who), el('span', '', r.text))))),
          );
          return;
        }
        if (tab === 'free') {
          body.replaceChildren(...POSTS.filter((p) => p.from <= fallen && (!p.flag || run.flags.includes(p.flag))).map(postRow));
          return;
        }
        const list = [...underway(run), ...posted(run, tier), ...finished(run)];
        body.replaceChildren(el('p', 'gear-sub', `오래 묵은 부탁이다. 한 번에 ${QUEST_LIMIT}개까지 맡는다.`), ...list.map(questRow));
      };
      draw();
      return [tabs, body, closeFoot(() => close(undefined))];
    },
  });
}

/** 게시판에 새로 할 일이 있는지. 지도에 표시를 띄우는 데 쓴다 */
export const boardCalls = (run: Run): boolean => underway(run).some((q) => fulfilled(run, q.id));
