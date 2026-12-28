import { beaten, knownRegions, regionOf, type Run } from '../core/run';
import type { RegionId } from '../core/types';
import { REGIONS, REGION_IDS } from '../data/floors';
import { el, hasMouse, icon, keepFocus, tab } from './dom';
import { CHAPTERS } from './guide';
import type { Reader } from './guide/block';
import { draw, type Turn } from './guide/draw';
import { openWindow } from './window';

/** 장마다 마지막으로 보던 쪽. 다시 펴면 거기서 잇는다 */
const seen = new Map<string, string>();
let last = CHAPTERS[0]!.id;

/** 지금 눈여겨볼 사냥터. 사냥터에 있으면 그곳, 마을이면 아직 주인이 버티고 있는 곳 */
export function regionNow(run: Run | null): RegionId {
  if (!run) return REGION_IDS[0]!;
  if (run.place === 'field') return regionOf(run).id;
  const open = knownRegions(run);
  // 굴의 호랑이는 밖의 주인으로 치지 않는다
  const outside = open.filter((r) => !REGIONS[r].deep);
  return outside.find((r) => !beaten(run, r)) ?? outside.at(-1)!;
}

export interface Opening {
  run: Run | null;
  /** 판 안에서 펴는지. 첫 화면에서는 run이 있어도 false다 */
  inside: boolean;
  /** 곧장 펼 쪽. '장/쪽'으로 적는다 */
  at?: string;
}

/** 설명서. 장과 쪽을 고르면 그 자리에서 바뀐다 */
export function guideWindow({ run, inside, at }: Opening): Promise<void> {
  return openWindow<void>({
    title: '설명서',
    cls: 'guide paged',
    keys: ['h', 'm'],
    sound: 'page',
    escape: { value: undefined },
    fill: () => {
      const reader: Reader = { run, inside, mouse: hasMouse(), region: regionNow(run) };
      const tabs = el('div', { class: 'tabs text', attrs: { role: 'tablist', 'aria-label': '장' } });
      const leaves = el('div', { class: 'leaves', attrs: { role: 'tablist', 'aria-label': '쪽' } });
      const page = el('div', { class: 'stack page', attrs: { role: 'tabpanel' } });

      const redraw = (): void => {
        const c = CHAPTERS.find((x) => x.id === last)!;
        const pages = c.leaves.map((leaf) => ({ leaf, blocks: leaf.fill(reader) }));
        const wanted = [seen.get(c.id), c.home?.(reader)];
        const now = wanted.map((id) => pages.find((p) => p.leaf.id === id && p.blocks)).find((x) => x) ?? pages.find((p) => p.blocks)!;
        tabs.replaceChildren(...CHAPTERS.map((x) => tab(x.name, x === c, () => open(x.id))));
        leaves.replaceChildren(
          ...pages.filter(({ leaf }) => !leaf.under).map(({ leaf, blocks }) => {
            const b = tab(blocks ? leaf.name : icon('ui_lock'), leaf === now.leaf || leaf.id === now.leaf.under, () => open(c.id, leaf.id), { cls: 'leaf', name: blocks ? undefined : '아직 모르는 쪽' });
            b.disabled = blocks === null;
            return b;
          }),
        );
        page.setAttribute('aria-label', now.leaf.name);
        page.replaceChildren(...now.blocks!.map((b) => draw(b, turn)));
      };
      const open = (chapter: string, leaf?: string): void => {
        last = chapter;
        if (leaf) seen.set(chapter, leaf);
        // 쪽 안의 단추로 건너오면 그 단추가 사라진다. 새로 편 쪽의 단추가 초점을 받는다
        const within = page.contains(document.activeElement);
        keepFocus(redraw);
        if (within) leaves.querySelector<HTMLElement>('[aria-selected="true"]')?.focus({ preventScroll: true });
        page.closest('.window-body')?.scrollTo({ top: 0 });
      };
      const turn: Turn = {
        reader,
        go: (to) => open(...(to.split('/') as [string, string])),
        pick: (region) => {
          reader.region = region;
          keepFocus(redraw);
        },
      };
      if (at) {
        const [chapter, leaf] = at.split('/') as [string, string | undefined];
        last = chapter;
        if (leaf) seen.set(chapter, leaf);
      }
      redraw();
      return [el('div', 'guide-index', tabs, leaves), page];
    },
  });
}
