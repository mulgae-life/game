import { CLASS_IDS, CLASSES } from '../data/classes';
import { SKILLS } from '../data/skills';
import { FLOORS } from '../data/floors';
import { assetUrl } from '../assets';
import type { Run } from '../core/run';
import type { ClassId } from '../core/types';
import { button, el, icon } from './dom';
import { heroSprite } from './sprite';
import { confirmWindow } from './window';
import { josa } from './words';

export type Start = { kind: 'resume' } | { kind: 'new'; cls: ClassId };

/** 첫 화면. 풀밭에 선 네 사람 가운데 하나를 고른다 */
export function titleScreen(parent: HTMLElement, saved: Run | null): Promise<Start> {
  return new Promise((ok) => {
    let cls: ClassId = saved?.party[0]?.cls ?? 'warrior';
    const board = el('div', 'board title-board');
    const lineup = el('div', { class: 'lineup', attrs: { role: 'radiogroup', 'aria-label': '직업' } });
    const root = el(
      'section',
      'title',
      el('div', 'title-view', el('div', 'title-name', el('img', { class: 'emblem', attrs: { src: assetUrl('emblem.png'), alt: '' } }), el('h1', '', el('img', { class: 'logo', attrs: { src: assetUrl('logo.png'), alt: '사냥터 맛보기' } }))), lineup),
      board,
    );
    const done = (s: Start): void => {
      root.remove();
      ok(s);
    };
    const begin = async (): Promise<void> => {
      if (saved && !(await confirmWindow('새로 시작', '하던 사냥은 지워진다. 처음부터 다시 할까?', '새로 시작한다', '취소한다'))) return;
      done({ kind: 'new', cls });
    };

    const picks = CLASS_IDS.map((id) => {
      const b = button([heroSprite(id, 'idle'), el('span', 'pick-name', CLASSES[id].name)], () => choose(id), 'pick');
      b.setAttribute('role', 'radio');
      return b;
    });
    lineup.append(...picks);
    lineup.addEventListener('keydown', (e) => {
      const step = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if (!step) return;
      const i = (CLASS_IDS.indexOf(cls) + step + CLASS_IDS.length) % CLASS_IDS.length;
      choose(CLASS_IDS[i]!);
      picks[i]!.focus();
    });

    const choose = (id: ClassId): void => {
      cls = id;
      const c = CLASSES[id];
      picks.forEach((p, i) => {
        const on = CLASS_IDS[i] === id;
        p.setAttribute('aria-checked', String(on));
        p.tabIndex = on ? 0 : -1;
      });
      const me = saved?.party[0];
      board.replaceChildren(
        el('div', 'title-info',
          el('h2', '', c.name, el('span', '', c.pitch)),
          el('p', '', c.play),
          el('ul', 'title-skills', ...c.skills.map((s) => el('li', '', icon(SKILLS[s].icon), el('span', '', SKILLS[s].name), el('small', 'title-desc', SKILLS[s].desc)))),
        ),
        el('div', 'title-foot',
          me && saved && button([el('span', '', '이어서 한다'), el('small', '', `${CLASSES[me.cls].name} ${me.level}레벨, ${FLOORS[saved.depth]!.name}`)], () => done({ kind: 'resume' }), 'btn main road'),
          button(`${josa(c.name, '으로', '로')} 시작한다`, () => void begin(), me ? 'btn' : 'btn main'),
        ),
      );
    };
    choose(cls);
    parent.append(root);
  });
}
