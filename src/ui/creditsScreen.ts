import { count, returned, type Run } from '../core/run';
import { CLASSES, CLASS_IDS } from '../data/classes';
import { FEATS } from '../data/feats';
import { MOBS } from '../data/mobs';
import { GUESTS } from '../data/story/guests';
import { NOTES, NOTE_LOOK, noteOf } from '../data/story/notes';
import { NPCS } from '../data/town';
import { assetUrl, ATLAS } from '../assets';
import { button, el, icon, keyOf } from './dom';
import { inviteButton } from './invite';
import { playTime } from './journalWindow';
import { heroSprite, lordFigure, npcFigure, userFigure } from './sprite';
import { TitleArt } from './TitleArt';
import { TITLE } from './words';

export interface CreditsOptions {
  calm: boolean;
  sfx(name: string): void;
  /** 이 화면이 마을을 다 가렸다. 그동안 마을을 그리지 않게 한다 */
  covered(on: boolean): void;
  /** 비석에서 다시 보는 중 */
  again: boolean;
}

/** 다 올라가는 데 걸리는 시간(ms). 한 번 도는 데 98초인 곡이 다시 시작하기 전에 마지막 글이 멈춘다 */
const RISE = 86_000;
/** 누르면 나타나는 '건너뛴다'가 머무는 시간(ms) */
const PEEK = 3000;
/** 싸움에 이름이 불려 온 네 사람. 답장 목록에 겹쳐 나오지 않게 한다 */
const CALLED = ['f1', 'r2', 'son', 'dad'];

const cast = (who: HTMLElement, name: string): HTMLElement => el('li', '', who, el('span', '', name));

/** 함께한 사람과 주인의 모습 */
function people(run: Run): HTMLElement[] {
  const me = run.party[0]!;
  const block = (head: string, cls: string, list: HTMLElement[]): HTMLElement => el('section', '', el('h3', '', head), el('ul', `cast ${cls}`, ...list));
  const nameOf = (id: string): string => GUESTS.find((g) => g.id === id)?.name ?? noteOf(id).who;
  const late = [...CALLED, ...returned(run).filter((id) => !CALLED.includes(id) && NOTE_LOOK[id] !== 'gm'), ...GUESTS.map((g) => g.id).filter((id) => !CALLED.includes(id))];
  const dragon = run.flags.includes('dragon');
  return [
    block('마지막까지 함께한 사람들', 'four', [
      ...CLASS_IDS.map((c) => cast(heroSprite(c, 'win', run.party.find((h) => h.cls === c && h !== me)?.rank ?? 0), CLASSES[c].nick)),
      cast(heroSprite(me.cls, 'win', me.rank), `그리고 ${me.name}`),
    ]),
    block('늦게 온 사람들', 'many', late.map((id) => cast(userFigure(id), nameOf(id)))),
    block('자리를 지킨 이들', 'many', [...(['guard', 'jumo', 'smith', 'teacher'] as const).map((id) => cast(npcFigure(id), NPCS[id].name)), cast(npcFigure('gm'), '운영자')]),
    block('사냥터의 주인들', 'lords', [
      ...(['tusk', 'ratlord', 'gumiho', 'dokkaebi', 'reaper'] as const).map((id) => cast(lordFigure(id), MOBS[id].name)),
      cast(lordFigure(dragon ? 'dragon' : 'imugi'), dragon ? '이무기였던 용' : '이무기'),
      cast(lordFigure('bulgasari'), '작은 불가살이'),
    ]),
  ];
}

/** 결말 뒤에 올라가는 글과 이번 바퀴의 기록. 다 오르면 다음 날로 넘어가는 단추가 나온다 */
export async function creditsScreen(parent: HTMLElement, run: Run, o: CreditsOptions): Promise<void> {
  const long = run.loop === 0 || o.again;
  const me = run.party[0]!;
  const art = new TitleArt(o.calm);
  const stat = (name: string, value: string): HTMLElement => el('li', '', el('span', '', name), el('b', '', value));
  const carved = FEATS.filter((f) => run.feats.includes(f.id));
  const [w, h] = ATLAS.logo;
  const roll = el('div', 'credits-roll',
    el('img', { class: 'credits-logo', attrs: { src: assetUrl('title_logo.png'), alt: TITLE, width: `${w}`, height: `${h}`, style: `--w:${w}` } }),
    ...(long ? people(run) : []),
    el('section', 'credits-stats', el('h3', '', long ? `${me.name}의 밤` : `${me.name}의 ${run.loop + 1}일째`),
      el('ul', 'stats', stat('플레이 시간', playTime(run.seconds)), stat('이긴 싸움', `${count(run, 'win')}번`), stat('쓰러짐', `${count(run, 'fall')}번`), stat('합격기', `${count(run, 'combo')}번`), stat('답장한 쪽지', `${run.replied.length}/${NOTES.length}`), stat('비석의 기록', `${run.feats.length}/${FEATS.length}`))),
    long && carved.length > 0 && el('section', '', el('h3', '', o.again ? '비석에 새겨진 기록' : '오늘 밤 새겨진 기록'), el('ul', 'credits-feats', ...carved.map((f) => el('li', '', icon(f.icon), el('span', '', el('b', '', f.name), f.desc))))),
    long && el('section', 'credits-last', el('p', '', '옛날에 어느 사냥터에서 만났던'), el('p', '', '이름도 얼굴도 모르는 그 사람들에게')),
  );
  let done!: () => void;
  const finished = new Promise<void>((ok) => (done = ok));
  const away = o.again ? '닫는다' : long ? '다음 날 아침으로' : '다음 날로';
  const next = button(away, () => (below() ? view.scrollBy({ top: view.clientHeight * 0.8 }) : done()), 'btn main');
  const invite = inviteButton('친구를 부른다', 'credits-invite');
  invite.hidden = true;
  const skip = button('건너뛴다', () => done(), 'credits-skip');
  skip.dataset.sound = 'close';
  skip.hidden = true;
  const root = el('section', { class: `credits ${long ? 'long' : ''}`, attrs: { 'aria-label': '함께한 사람들' } }, art.root, el('i', 'credits-shade'), el('div', 'credits-view', roll), invite, next, skip);
  parent.append(root);
  const fit = (): void => void art.fit(root.clientWidth, root.clientHeight);
  const sizer = new ResizeObserver(fit);
  sizer.observe(root);
  fit();
  art.start();
  const view = roll.parentElement!;
  const rolling = long && !o.calm;
  next.hidden = rolling;
  /** 손으로 내려 보는 화면에서 아래에 글이 더 남았는지 */
  const below = (): boolean => !rolling && view.scrollHeight - view.scrollTop - view.clientHeight > 12;
  const label = (): void => {
    const more = below();
    next.textContent = more ? '아래로 더 본다' : away;
    next.dataset.sound = more ? 'move' : o.again ? 'close' : 'gate';
    if (rolling) return;
    skip.hidden = !more;
    invite.hidden = more || !long;
  };
  if (!rolling) {
    view.classList.add('still');
    view.addEventListener('scroll', label);
  }
  label();
  const stop = rolling ? ascend(view, roll, skip, () => {
    skip.hidden = true;
    next.hidden = invite.hidden = false;
    for (const b of [next, invite]) b.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 600 });
    next.focus({ preventScroll: true });
  }) : () => undefined;
  await root.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 900 }).finished;
  if (!rolling) next.focus({ preventScroll: true });
  o.covered(true);
  await finished;
  stop();
  o.covered(false);
  await root.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 500 }).finished;
  sizer.disconnect();
  art.stop();
  root.remove();
}

/** 아래에서 천천히 올라온다. 누르고 있으면 빨라지고, 무심코 누른 것으로는 닫히지 않는다. 그만둘 때 부를 것을 돌려준다 */
function ascend(view: HTMLElement, roll: HTMLElement, skip: HTMLButtonElement, top: () => void): () => void {
  const travel = roll.scrollHeight - view.clientHeight;
  const rise = roll.animate([{ transform: `translateY(${view.clientHeight}px)` }, { transform: `translateY(${-travel}px)` }], { duration: RISE, fill: 'forwards' });
  let over = false;
  let timer = 0;
  rise.finished.then(() => {
    over = true;
    top();
  }, () => undefined);
  const peek = (): void => {
    if (over) return;
    skip.hidden = false;
    clearTimeout(timer);
    timer = window.setTimeout(() => (skip.hidden = true), PEEK);
  };
  const quick = (on: boolean) => (): void => {
    rise.playbackRate = on ? 6 : 1;
    if (on) peek();
  };
  view.addEventListener('pointerdown', quick(true));
  for (const type of ['pointerup', 'pointercancel', 'pointerleave'] as const) view.addEventListener(type, quick(false));
  const onKey = (e: KeyboardEvent): void => {
    if (over || document.activeElement === skip) return;
    if (keyOf(e) === 'escape' && !skip.hidden) skip.click();
    else peek();
  };
  window.addEventListener('keydown', onKey);
  return () => {
    clearTimeout(timer);
    window.removeEventListener('keydown', onKey);
    rise.pause();
  };
}
