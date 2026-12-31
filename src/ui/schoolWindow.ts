import { canRise, canRank, promotable, rankUp, rise, takeWay } from '../core/market';
import { artsOf, dressOf, risen, titleOf, wayOf, type Step, type Way } from '../core/party';
import { leader, type Run } from '../core/run';
import type { Hero } from '../core/types';
import { ARTS, CLASSES, RANK_LEVELS } from '../data/classes';
import { SKILLS } from '../data/skills';
import { button, el, icon, keepFocus, tab, uiSound } from './dom';
import { skillLines } from './skillText';
import { face, heroSprite } from './sprite';
import { josa, riseGains } from './words';
import { closeFoot, openWindow } from './window';

/** 승급하는 순간. 새 옷과 새 재주, 새 기술을 보여 준다 */
function promoted(run: Run, h: Hero): Promise<void> {
  const art = ARTS[artsOf(h, run.flags).at(-1)!];
  const { skill } = CLASSES[h.cls].rise;
  const gains = risen(h)
    ? [el('div', 'gear', icon(SKILLS[skill].icon, 'big'), el('div', '', el('p', 'gear-name r2', SKILLS[skill].name), ...skillLines(skill, h))), el('p', 'gear-sub', riseGains(h.cls))]
    : [el('p', 'center', `${art.name}: ${art.desc}`)];
  return openWindow<void>({
    title: '승급',
    cls: risen(h) ? 'promote sides' : 'promote',
    sound: null,
    fill: (close) => [
      el('div', 'promote-hero', el('i', 'rays'), heroSprite(h.cls, 'win', dressOf(h))),
      el('div', 'stack', el('p', 'promote-name', `${h.name}, ${josa(titleOf(h, run.flags), '이', '가')} 되었다`), ...gains),
      closeFoot(() => close(undefined), '고맙습니다'),
    ],
  });
}

const STEPS: [Step, string][] = [[0, '첫 승급'], [1, '둘째 승급']];

/** 서당에서 이어서 갈 곳 */
export type SchoolPick = 'yard' | 'guide' | null;

/** 서당. 레벨이 차면 두 갈래 가운데 하나로 승급하고, 이미 고른 갈래도 바꾼다 */
export function schoolWindow(run: Run, greeting: string, t: { onChange(): void; jingle(name: string): void }): Promise<SchoolPick> {
  return openWindow<SchoolPick>({
    title: '서당',
    cls: 'school',
    escape: { value: null },
    fill: (close) => {
      // 승급할 수 있는 사람이 있으면 그 사람부터 보인다
      let uid = (run.party.find((x) => promotable(run, x)) ?? run.party[0]!).uid;
      const people = el('div', { class: 'tabs', attrs: { role: 'tablist', 'aria-label': '일행' } });
      const name = el('p');
      const body = el('div', 'stack');
      const redraw = (): void => keepFocus(draw);

      const card = (h: Hero, step: Step, way: Way): HTMLElement => {
        const w = CLASSES[h.cls].ranks[step][way];
        const taken = step < h.rank;
        const now = taken && wayOf(h.cls, step, run.flags) === way;
        const b = button([el('b', '', w.name), el('span', 'way-art', ARTS[w.art].name), el('span', 'gear-sub', ARTS[w.art].desc)], () => {
          if (now) return;
          if (taken) {
            takeWay(run, h, step, way);
            uiSound('equip');
            t.onChange();
            redraw();
            return;
          }
          rankUp(run, h, way);
          t.jingle('promote');
          t.onChange();
          void promoted(run, h).then(redraw);
        }, 'way');
        b.dataset.sound = 'none';
        b.setAttribute('aria-pressed', String(now));
        b.disabled = !taken && !(step === h.rank && canRank(h));
        return b;
      };
      /** 결말 뒤에 주인공만 하는 승급. 갈래가 없다 */
      const last = (h: Hero): HTMLElement => {
        const { name, skill } = CLASSES[h.cls].rise;
        const b = button([el('span', 'gear', heroSprite(h.cls, 'idle', 3), el('span', 'stack', el('b', '', name), el('span', 'way-art', SKILLS[skill].name), el('span', 'gear-sub', SKILLS[skill].desc), el('span', 'gear-sub', riseGains(h.cls))))], () => {
          if (risen(h)) return;
          rise(run, h);
          t.jingle('promote');
          t.onChange();
          void promoted(run, h).then(redraw);
        }, 'way');
        b.dataset.sound = 'none';
        b.setAttribute('aria-pressed', String(risen(h)));
        return el('section', 'stack', el('h3', 'sub-title', '새해의 승급', el('small', '', risen(h) ? '마쳤다' : '주인공만 한다')), b);
      };
      const draw = (): void => {
        const h = run.party.find((x) => x.uid === uid) ?? run.party[0]!;
        people.replaceChildren(
          ...run.party.map((x) => tab(face(x.cls, dressOf(x)), x === h, () => {
            uid = x.uid;
            redraw();
          }, promotable(run, x) ? { cls: 'tab news', name: `${x.name}, 승급할 수 있다` } : { name: x.name })),
        );
        name.replaceChildren(el('b', '', h.name), `${titleOf(h, run.flags)} ${h.level}레벨`);
        const lastly = h === leader(run) && (risen(h) || canRise(run, h)) ? last(h) : null;
        body.replaceChildren(...[
          !risen(h) && lastly,
          el('div', 'ranks', ...STEPS.map(([step, name]) => el('section', 'stack',
            el('h3', 'sub-title', name, el('small', '', step < h.rank ? '바꿀 수 있다' : h.level < RANK_LEVELS[step] ? `${RANK_LEVELS[step]}레벨부터` : step === h.rank ? '언제든 다시 고른다' : `${STEPS[h.rank]![1]}부터 고른다`)),
            el('div', { class: 'ways', attrs: { role: 'group', 'aria-label': name } }, card(h, step, 0), card(h, step, 1)),
          ))),
          risen(h) && lastly,
          el('p', 'gear-sub', '갈래는 서당에서 언제든 다시 고른다. 값은 받지 않는다.'),
        ].filter((x) => x instanceof HTMLElement));
      };
      draw();
      return [
        el('p', 'npc-say', `“${greeting}”`), el('div', 'pupils', people, name), body,
        el('div', 'window-foot', button('연습장에서 겨룬다', () => close('yard')), button('설명서를 편다', () => close('guide'))),
      ];
    },
  });
}
