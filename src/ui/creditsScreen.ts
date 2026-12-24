import { count, type Run } from '../core/run';
import { CLASSES, CLASS_IDS } from '../data/classes';
import { FEATS } from '../data/feats';
import { NOTES, noteOf } from '../data/story/notes';
import { assetUrl } from '../assets';
import { button, el } from './dom';
import { playTime } from './journalWindow';
import { TitleArt } from './TitleArt';

/** 결말 뒤에 올라가는 글과 이번 바퀴의 기록. 누르면 다음 날로 넘어간다 */
export async function creditsScreen(parent: HTMLElement, run: Run, o: { calm: boolean; sfx(name: string): void }): Promise<void> {
  const first = run.loop === 0;
  const me = run.party[0]!;
  const art = new TitleArt(o.calm);
  const stat = (name: string, value: string): HTMLElement => el('li', '', el('span', '', name), el('b', '', value));
  const block = (head: string, names: string[]): HTMLElement => el('section', '', el('h3', '', head), ...names.map((n) => el('p', '', n)));
  const roll = el('div', 'credits-roll',
    el('img', { class: 'credits-logo', attrs: { src: assetUrl('title_logo.png'), alt: '섭종전야' } }),
    ...(first
      ? [
          block('마지막까지 함께한 사람들', [...CLASS_IDS.map((c) => CLASSES[c].nick), `그리고 ${me.name}`]),
          block('늦게 온 사람들', ['돌주먹', '콩나물국밥', '밤아홉시', '불장난아빠', ...run.replied.filter((id) => !['f1', 'r2', 'v3'].includes(id)).map((id) => noteOf(id).who)]),
          block('자리를 지킨 이들', ['문지기, 주모, 대장장이, 훈장', '외엄니, 서생원, 구미호', '도깨비 대장, 저승사자', run.flags.includes('dragon') ? '이무기였던 용' : '이무기', '작은 불가살이', '운영자']),
        ]
      : []),
    el('section', 'credits-stats', el('h3', '', first ? `${me.name}의 밤` : `${me.name}의 ${run.loop + 1}일째`),
      el('ul', 'stats', stat('놀이 시간', playTime(run.seconds)), stat('이긴 싸움', `${count(run, 'win')}번`), stat('쓰러짐', `${count(run, 'fall')}번`), stat('합격기', `${count(run, 'combo')}번`), stat('답장한 쪽지', `${run.replied.length}/${NOTES.length}`), stat('비석의 기록', `${run.feats.length}/${FEATS.length}`))),
    first && el('section', 'credits-last', el('p', '', '옛날에 어느 사냥터에서 만났던'), el('p', '', '이름도 얼굴도 모르는 그 사람들에게')),
  );
  const next = button(first ? '다음 날 아침으로' : '다음 날로', () => done(), 'btn main');
  next.dataset.sound = 'gate';
  const root = el('section', { class: `credits ${first ? 'long' : ''}`, attrs: { 'aria-label': '만든 이야기' } }, art.root, el('i', 'credits-shade'), el('div', 'credits-view', roll), next);
  let done!: () => void;
  const finished = new Promise<void>((ok) => (done = ok));
  parent.append(root);
  const fit = (): void => void art.fit(root.clientWidth, root.clientHeight);
  const sizer = new ResizeObserver(fit);
  sizer.observe(root);
  fit();
  art.start();
  await root.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 900 }).finished;
  const view = roll.parentElement!;
  if (first && !o.calm) {
    // 아래에서 천천히 올라온다. 누르고 있으면 빨라진다
    const travel = roll.scrollHeight - view.clientHeight * 0.45;
    const rise = roll.animate([{ transform: `translateY(${view.clientHeight}px)` }, { transform: `translateY(${-travel}px)` }], { duration: ((view.clientHeight + travel) / 34) * 1000, fill: 'forwards' });
    const quick = (on: boolean) => (): void => void (rise.playbackRate = on ? 5 : 1);
    view.addEventListener('pointerdown', quick(true));
    for (const type of ['pointerup', 'pointercancel', 'pointerleave'] as const) view.addEventListener(type, quick(false));
  } else view.classList.add('still');
  next.focus({ preventScroll: true });
  await finished;
  await root.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 500 }).finished;
  sizer.disconnect();
  art.stop();
  root.remove();
}
