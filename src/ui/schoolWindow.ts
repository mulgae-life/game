import { canRank, rankUp } from '../core/market';
import { titleOf } from '../core/party';
import type { Run } from '../core/run';
import type { Hero } from '../core/types';
import { ARTS, CLASSES, RANK_LEVELS } from '../data/classes';
import { button, el, keepFocus } from './dom';
import { face, heroSprite } from './sprite';
import { josa } from './words';
import { closeFoot, openWindow } from './window';

/** 훈장이 일러 주는 싸움의 이치 */
const LESSONS: [title: string, text: string][] = [
  ['예고', '적은 무엇을 할지 먼저 보여 준다. 머리 위의 글자를 읽고 이번 턴의 자세를 고른다. 붉은 느낌표는 그 사람을 노린다는 뜻이다.'],
  ['자세', '수비는 피해를 절반으로 줄인다. 반격은 다가와서 때리는 적을 되받아치지만, 멀리서 오거나 모두를 덮치는 기술에는 소용이 없다. 선공은 먼저 움직이고, 맹공은 더 때리고 더 맞는다.'],
  ['기 모으기', '기를 모으는 적은 마비와 급소베기로 끊는다. 끊지 못하면 다음 턴에 모두 수비로 버틴다.'],
  ['기세와 합격기', '때리고 맞을 때마다 기세가 찬다. 가득 차면 둘이 함께 합격기를 쓴다. 누구와 짝을 짓느냐에 따라 기술이 다르다.'],
  ['숙련', '같은 기술을 쓸수록 숙련, 통달, 극의로 오른다. 한 단계마다 위력이 12% 늘고 마력이 10% 덜 든다. 통달부터는 오래가는 기술이 한 턴 더 간다.'],
  ['쪽지', '사냥터마다 옛 이용자가 남긴 쪽지가 있다. 버드나무 아래에서 답장하면 그 사람이 돌아온다. 돌아온 사람은 마지막 싸움에서 힘이 된다.'],
];

/** 승급하는 순간. 새 옷과 새 재주를 보여 준다 */
function promoted(h: Hero, name: string): Promise<void> {
  const art = ARTS[CLASSES[h.cls].ranks[h.rank - 1]!.art];
  return openWindow<void>({
    title: '승급',
    cls: 'promote',
    sound: null,
    fill: (close) => [
      el('div', 'promote-hero', el('i', 'rays'), heroSprite(h.cls, 'win', h.rank)),
      el('p', 'promote-name', `${h.name}, ${josa(name, '이', '가')} 되었다`),
      el('p', 'center', el('b', '', art.name), ` ${art.desc}`),
      closeFoot(() => close(undefined), '고맙습니다'),
    ],
  });
}

/** 서당. 레벨이 차면 승급하고, 싸움의 이치를 다시 배운다 */
export function schoolWindow(run: Run, greeting: string, t: { onChange(): void; jingle(name: string): void }): Promise<void> {
  return openWindow<void>({
    title: '서당',
    escape: { value: undefined },
    fill: (close) => {
      const body = el('div', 'stack');
      const row = (h: Hero): HTMLElement => {
        const next = h.rank < 2 ? CLASSES[h.cls].ranks[h.rank as 0 | 1] : null;
        const at = h.rank < 2 ? RANK_LEVELS[h.rank as 0 | 1] : null;
        const b = button(canRank(h) ? '승급한다' : next ? `${at}레벨부터` : '더 없다', () => {
          const name = rankUp(h);
          t.jingle('promote');
          t.onChange();
          void promoted(h, name).then(() => keepFocus(draw));
        }, canRank(h) ? 'btn main' : 'btn');
        b.disabled = !canRank(h);
        b.dataset.sound = 'none';
        return el('div', 'goods', face(h.cls, h.rank), el('div', '', el('p', '', `${h.name} ${h.level}레벨`), el('p', 'gear-sub', next ? `${titleOf(h)} → ${next.name}. ${ARTS[next.art].name}: ${ARTS[next.art].desc}` : `${titleOf(h)}. 더 오를 데가 없다`)), b);
      };
      const draw = (): void => body.replaceChildren(...run.party.map(row));
      draw();
      return [
        el('p', 'npc-say', `“${greeting}”`), body,
        el('h3', 'sub-title', '싸움의 이치'),
        el('div', 'lessons', ...LESSONS.map(([title, text]) => el('details', '', el('summary', '', title), el('p', 'gear-sub', text)))),
        closeFoot(() => close(undefined)),
      ];
    },
  });
}
