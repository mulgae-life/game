import { fulfilled, progress, underway } from '../core/deeds';
import { befriending, bondOf, count, knownRegions, madeRegions, met, ringAt, type Run } from '../core/run';
import { goalOf } from '../core/story';
import { finished, leadsOf, type Lead } from '../core/tales';
import type { MobId, RegionId, RingId, StoryRegion } from '../core/types';
import { BESTIARY } from '../data/bestiary';
import { CAVE } from '../data/cave';
import { DEEP_DENS, RINGS, RING_IDS } from '../data/dens';
import { FEATS } from '../data/feats';
import { REGIONS, REGION_IDS, densIn, landOf, ringOf } from '../data/floors';
import { followable } from '../data/buddies';
import { MOBS, isBoss } from '../data/mobs';
import { NOTES } from '../data/story/notes';
import { TALES } from '../data/tales';
import { wishDef } from '../data/wishes';
import { button, el, icon, keepFocus, tab } from './dom';
import { folkOf } from './guide/beasts';
import { regionNow } from './guideWindow';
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

/** 아직 시작하지 않은 곁 이야기는 이만큼만 먼저 적는다 */
const FRESH = 3;

/** 일지. 할 일, 주운 쪽지, 만난 몹, 이룬 기록을 모아 본다 */
export function journalWindow(run: Run): Promise<void> {
  return openWindow<void>({
    title: '일지',
    cls: 'journal paged broad',
    keys: ['j'],
    sound: 'page',
    escape: { value: undefined },
    fill: () => {
      let open: Tab = 'todo';
      let mob: MobId | null = null;
      /** 시작하지 않은 곁 이야기까지 다 펼쳤는지 */
      let more = false;
      const here = regionNow(run);
      /** 도감에서 보고 있는 땅. 호랑이굴에만 있는 곳은 어느 땅에도 딸리지 않아 따로 모은다 */
      let land: StoryRegion | RingId | 'cave' = REGIONS[here].deep ? 'cave' : (ringOf(here) ?? landOf(here));
      const tabs = el('div', { class: 'tabs text', attrs: { role: 'tablist', 'aria-label': '쪽' } });
      const body = el('div', 'stack');

      const todo = (): HTMLElement[] => {
        const goal = goalOf(run);
        const quests = underway(run);
        const leads = leadsOf(run);
        const begun = leads.filter((l) => l.begun).length;
        const shown = more ? leads : leads.slice(0, begun + FRESH);
        const done = TALES.filter((t) => finished(run, t)).length;
        const lead = ({ tale, stage, where, first }: Lead): HTMLElement => el('div', 'todo tale', el('p', '', icon('ui_tale'), tale.name, el('small', '', where)), el('p', 'gear-sub', first ? `${first}.` : stage.todo));
        return present([
          goal !== '' && el('p', 'goal-line full', goal),
          leads.length + done > 0 && el('h3', 'sub-title full', '곁 이야기', el('small', '', `마친 것 ${done}/${TALES.length}`)),
          ...shown.map(lead),
          shown.length < leads.length && button(`${leads.length - shown.length}편 더 본다`, () => {
            more = true;
            keepFocus(draw);
          }, 'btn full'),
          leads.length + done > 0 && el('h3', 'sub-title full', '부탁'),
          ...quests.map((q) => el('div', 'todo', el('p', '', q.title), el('p', 'gear-sub', fulfilled(run, q.id) ? '다 했다. 게시판에 알리면 된다.' : `${q.need.label} ${progress(run, q.id)}/${q.need.n}`))),
          quests.length === 0 && el('p', 'gear-sub full', '맡은 부탁이 없다. 버들골 게시판에 묵은 부탁이 붙어 있다.'),
          run.wish && el('p', 'gear-sub full', `돌탑의 소원이 ${run.wish.left}번 더 이어진다. ${wishDef(run.wish.kind).desc}.`),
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
          return el('section', 'stack duo', el('h3', 'sub-title full', `${knownRegions(run).includes(r) ? REGIONS[r].name : '아직 모르는 곳'} ${got.length}/${all.length}`), ...got.map((n) => paper(n, run.replied.includes(n.id))));
        });

      const beasts = (): HTMLElement[] => {
        const wins = (id: MobId): number => count(run, `kill:${id}`);
        const cell = (id: MobId): HTMLElement => {
          const known = met(run, id);
          const b = button([portrait(id, known, isBoss(id) ? SEAT.lord : SEAT.cell), bondOf(run, id) > 0 && icon('ui_heart', 'along')], () => {
            mob = mob === id ? null : id;
            keepFocus(draw);
            body.querySelector('.beast-info')?.scrollIntoView({ block: 'nearest' });
          }, isBoss(id) ? 'beast lord' : 'beast');
          b.dataset.sound = 'move';
          b.disabled = !known;
          b.setAttribute('aria-pressed', String(mob === id));
          b.setAttribute('aria-label', known ? MOBS[id].name : '아직 만나지 못한 것');
          return b;
        };
        const about = (id: MobId): HTMLElement => {
          const [looks, tip] = BESTIARY[id]!;
          return el('div', 'beast-info', portrait(id, true, SEAT.entry), el('div', '', el('p', '', el('b', '', MOBS[id].name), el('span', 'info-note', wins(id) > 0 ? ` ${wins(id)}번 물리침` : ' 아직 이기지 못했다'), bondOf(run, id) > 0 && el('span', 'info-note', ', 길동무')), el('p', '', looks), el('p', 'gear-sub', tip)));
        };
        const page = (r: RegionId): HTMLElement => {
          const all = folkOf(r);
          return el('section', 'stack', el('h3', 'sub-title', REGIONS[r].name, el('small', '', `${all.filter((id) => wins(id) > 0).length}/${all.length}`)), el('div', 'beasts', ...all.map(cell)), mob !== null && all.includes(mob) && about(mob));
        };
        const known = knownRegions(run);
        const lands = REGION_IDS.filter((r) => known.includes(r));
        const all = madeRegions(run).flatMap(folkOf);
        const left = all.length - known.flatMap(folkOf).length;
        const leaf = (name: string, at: typeof land): HTMLElement => tab(name, at === land, () => {
          land = at;
          keepFocus(draw);
        }, { cls: 'leaf' });
        return present([
          el('p', 'gear-sub full', `물리친 것 ${all.filter((id) => wins(id) > 0).length}/${all.length}. ${befriending(run) ? `사귄 것 ${all.filter((id) => bondOf(run, id) > 0).length}/${all.filter(followable).length}. ` : ''}그림을 누르면 자세히 본다.`),
          lands.length > 1 && el('div', { class: 'leaves full', attrs: { role: 'tablist', 'aria-label': '사냥터' } }, ...lands.map((r) => leaf(REGIONS[r].name, r)), ...RING_IDS.filter((r) => ringAt(run, r).length > 0).map((r) => leaf(RINGS[r].name, r)), DEEP_DENS.some((id) => known.includes(id)) && leaf(CAVE.name, 'cave')),
          ...(land === 'cave' ? DEEP_DENS : land in RINGS ? ringAt(run, land as RingId) : [land as StoryRegion, ...densIn(land as StoryRegion)]).filter((r) => known.includes(r)).map(page),
          left > 0 && el('p', 'gear-sub full', `아직 가 보지 못한 곳에 ${left}가지가 더 있다.`),
        ]);
      };

      const draw = (): void => {
        tabs.replaceChildren(
          ...TABS.map(([id, name]) => tab(name, id === open, () => {
            open = id;
            keepFocus(draw);
            body.closest('.window-body')?.scrollTo({ top: 0 });
          })),
        );
        body.classList.toggle('duo', open === 'todo' || open === 'beasts');
        body.replaceChildren(...{ todo, notes, beasts, feats: deeds }[open]());
      };
      draw();
      return [tabs, body];
    },
  });
}
