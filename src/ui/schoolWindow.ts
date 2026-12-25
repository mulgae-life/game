import { canRank, rankUp, takeWay } from '../core/market';
import { artsOf, titleOf, wayOf, type Step, type Way } from '../core/party';
import type { Run } from '../core/run';
import type { Hero } from '../core/types';
import { ARTS, CLASSES, RANK_LEVELS } from '../data/classes';
import { button, el, keepFocus, uiSound } from './dom';
import { face, heroSprite } from './sprite';
import { josa } from './words';
import { closeFoot, openWindow } from './window';

/** 승급하는 순간. 새 옷과 새 재주를 보여 준다 */
function promoted(run: Run, h: Hero): Promise<void> {
  const art = ARTS[artsOf(h, run.flags).at(-1)!];
  return openWindow<void>({
    title: '승급',
    cls: 'promote',
    sound: null,
    fill: (close) => [
      el('div', 'promote-hero', el('i', 'rays'), heroSprite(h.cls, 'win', h.rank)),
      el('p', 'promote-name', `${h.name}, ${josa(titleOf(h, run.flags), '이', '가')} 되었다`),
      el('p', 'center', `${art.name}: ${art.desc}`),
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
      let uid = (run.party.find(canRank) ?? run.party[0]!).uid;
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
      const draw = (): void => {
        const h = run.party.find((x) => x.uid === uid) ?? run.party[0]!;
        people.replaceChildren(
          ...run.party.map((x) => {
            const b = button([face(x.cls, x.rank)], () => {
              uid = x.uid;
              redraw();
            }, `tab${canRank(x) ? ' news' : ''}`);
            b.dataset.sound = 'move';
            b.setAttribute('role', 'tab');
            b.setAttribute('aria-label', `${x.name}${canRank(x) ? ', 승급할 수 있다' : ''}`);
            b.setAttribute('aria-selected', String(x === h));
            return b;
          }),
        );
        name.replaceChildren(el('b', '', h.name), `${titleOf(h, run.flags)} ${h.level}레벨`);
        body.replaceChildren(
          el('div', 'ranks', ...STEPS.map(([step, name]) => el('section', 'stack',
            el('h3', 'sub-title', name, el('small', '', step < h.rank ? '바꿀 수 있다' : step === h.rank && canRank(h) ? '하나를 고른다' : `${RANK_LEVELS[step]}레벨부터`)),
            el('div', { class: 'ways', attrs: { role: 'group', 'aria-label': name } }, card(h, step, 0), card(h, step, 1)),
          ))),
          el('p', 'gear-sub', '갈래는 서당에서 언제든 다시 고른다. 값은 받지 않는다.'),
        );
      };
      draw();
      return [
        el('p', 'npc-say', `“${greeting}”`), el('div', 'pupils', people, name), body,
        el('div', 'window-foot', button('연습장에서 겨룬다', () => close('yard')), button('설명서를 편다', () => close('guide'))),
      ];
    },
  });
}
