import { accept, finish, finished, fulfilled, posted, progress, underway } from '../core/deeds';
import { lordsDown, openRegions, type Run } from '../core/run';
import type { RingId, StoryRegion } from '../core/types';
import { RINGS, RING_IDS } from '../data/dens';
import { REGIONS, REGION_IDS } from '../data/floors';
import { ITEMS, ITEM_IDS } from '../data/items';
import { BOSS_IDS } from '../data/mobs';
import { QUESTS, QUEST_LIMIT, type QuestDef, type QuestId } from '../data/quests';
import { POSTS, type PostDef } from '../data/story/board';
import { about, button, el, keepFocus, tab, uiSound } from './dom';
import { openWindow } from './window';
import { jeon } from './words';

/** 부탁을 묶어 놓는 땅. 어느 땅에도 딸리지 않은 묶음도 따로 놓는다 */
type Land = StoryRegion | RingId;

const rewardText = (q: QuestDef): string => [jeon(q.reward.coins), ...ITEM_IDS.flatMap((id) => (q.reward.items?.[id] ? `${ITEMS[id].name} ${q.reward.items[id]}개` : []))].join(', ');

/** 게시판. 묵은 부탁을 맡고, 자유게시판의 글을 읽는다 */
export function boardWindow(run: Run, t: { onChange(): void; jingle(name: string): void }): Promise<void> {
  // 다음 날에는 열린 곳이 풀밭뿐이지만 붙어 있던 부탁까지 떼지는 않는다
  const tier = run.loop > 0 ? REGION_IDS.length : Math.max(...openRegions(run).map((r) => REGIONS[r].tier));
  const fallen = run.loop > 0 ? BOSS_IDS.length : lordsDown(run);
  /** 마지막 날에 올라온 글은 다음 날부터 '그날 밤'의 글이다 */
  const postedOn = (p: PostDef): string => (run.loop > 0 && p.day === '오늘' ? '지난 그믐' : p.day);
  return openWindow<void>({
    title: '버들골 게시판',
    cls: 'board-window paged broad',
    escape: { value: undefined },
    fill: () => {
      let open: 'quests' | 'free' = 'quests';
      let reading: PostDef | null = null;
      /** 이 창에서 끝낸 부탁. 글쓴이의 답을 읽게 맡은 부탁에 남겨 둔다 */
      const thanked = new Set<QuestId>();
      const mine = (): QuestDef[] => {
        const all = QUESTS.filter((q) => run.quests[q.id]?.done === false || thanked.has(q.id));
        const met = (q: QuestDef): boolean => fulfilled(run, q.id) || thanked.has(q.id);
        return [...all.filter(met), ...all.filter((q) => !met(q))];
      };
      /** 전에 끝낸 부탁. 방금 끝낸 것까지 뒤로 보내면 이어 누르던 자리에 다른 부탁이 온다 */
      const gone = (q: QuestDef): boolean => run.quests[q.id]?.done === true && !thanked.has(q.id);
      /** 이 땅의 부탁. 맡아도 자리를 옮기지 않고, 전에 끝낸 것만 뒤로 간다 */
      const notices = (r: Land): QuestDef[] => {
        const up = posted(run, tier);
        const all = QUESTS.filter((q) => q.land === r && (up.includes(q) || run.quests[q.id]));
        return [...all.filter((q) => !gone(q)), ...all.filter(gone)];
      };
      const fresh = (r: Land): number => posted(run, tier).filter((q) => q.land === r).length;
      const lands = [...REGION_IDS, ...RING_IDS].filter((r) => notices(r).length > 0);
      const nameOf = (r: Land): string => (r in RINGS ? RINGS[r as RingId] : REGIONS[r as StoryRegion]).name;
      /** 고른 갈피. null이면 맡은 부탁이다. 맡은 것이 없으면 새 부탁이 붙은 가장 먼 땅부터 연다 */
      let land: Land | null = underway(run).length > 0 ? null : (lands.findLast((r) => fresh(r) > 0) ?? null);
      const tabs = el('div', { class: 'tabs text', attrs: { role: 'tablist', 'aria-label': '쪽' } });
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
                thanked.add(q.id);
                t.jingle('item');
                t.onChange();
                keepFocus(draw);
              }, 'btn main')
            : null;
        if (act) about(q.title, act).dataset.sound = 'none';
        if (act && !state) act.disabled = underway(run).length >= QUEST_LIMIT;
        return el('article', `quest ${done ? 'done' : ready ? 'ready' : ''}`,
          el('div', 'quest-top', el('b', '', q.title), el('small', '', `${q.who}, ${q.day}`)),
          el('p', '', done ? `↳ ${q.who}: ${q.thanks}` : q.text),
          el('div', 'quest-foot', el('span', '', done ? '끝낸 부탁' : `${q.need.label} ${progress(run, q.id)}/${q.need.n}`), !done && el('span', 'gear-sub', `사례 ${rewardText(q)}`), act ?? (state && !done && land !== null && el('span', 'gear-sub taken', '맡았다'))));
      };

      const postRow = (p: PostDef): HTMLElement => {
        const replies = p.replies.filter((r) => r.from <= fallen).length;
        const b = button([el('span', 'post-title', p.title, replies > 0 && el('i', 'post-count', ` [${replies}]`)), el('small', '', `${p.who}, ${postedOn(p)}`)], () => {
          reading = p;
          draw();
          body.querySelector('button')?.focus();
        }, 'post');
        b.dataset.sound = 'page';
        return b;
      };

      const draw = (): void => {
        body.classList.toggle('posts', open === 'free' && !reading);
        body.classList.toggle('duo', !reading);
        tabs.replaceChildren(
          ...([['quests', '부탁합니다'], ['free', '방']] as const).map(([id, name]) => tab(name, id === open, () => {
            open = id;
            reading = null;
            keepFocus(draw);
          })),
        );
        if (open === 'free' && reading) {
          const p = reading;
          const back = button('목록으로', () => {
            reading = null;
            draw();
            body.querySelector('button')?.focus();
          });
          back.dataset.sound = 'cancel';
          body.replaceChildren(
            back,
            el('article', 'post-body', el('b', '', p.title), el('small', '', `${p.who}, ${postedOn(p)}`), ...p.text.map((x) => el('p', '', x)),
              el('ul', 'replies', ...p.replies.filter((r) => r.from <= fallen).map((r) => el('li', '', el('b', '', r.who), el('span', '', r.text))))),
          );
          return;
        }
        if (open === 'free') {
          body.replaceChildren(...POSTS.filter((p) => p.from <= fallen && (!p.flag || run.flags.includes(p.flag))).map(postRow));
          return;
        }
        const list = lands.length < 2 ? [...underway(run), ...posted(run, tier), ...finished(run)] : land ? notices(land) : mine();
        const leaf = (to: Land | null, name: string, n: string, said: string): HTMLElement =>
          tab([name, n !== '' && el('small', '', n)], to === land, () => {
            land = to;
            keepFocus(draw);
          }, { cls: 'leaf', name: said });
        body.replaceChildren(
          el('p', 'gear-sub full', `붙어 있는 부탁이다. 한 번에 ${QUEST_LIMIT}개까지 맡는다.`),
          ...(lands.length < 2 ? [] : [el('div', { class: 'leaves full', attrs: { role: 'tablist', 'aria-label': '땅' } },
            leaf(null, '맡은 부탁', `${underway(run).length}/${QUEST_LIMIT}`, `맡은 부탁, ${QUEST_LIMIT}개 가운데 ${underway(run).length}개`),
            ...lands.map((r) => leaf(r, nameOf(r), fresh(r) > 0 ? String(fresh(r)) : '', fresh(r) > 0 ? `${nameOf(r)}, 새 부탁 ${fresh(r)}개` : nameOf(r))))]),
          ...(list.length > 0 ? list.map(questRow) : [el('p', 'gear-sub full', '맡은 부탁이 없다. 땅을 고르면 붙어 있는 부탁이 보인다.')]),
        );
      };
      draw();
      return [tabs, body];
    },
  });
}
