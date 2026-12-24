import { button, el, hasMouse } from './dom';
import { confirmWindow, openWindow } from './window';

/** 도움말과 처음으로 돌아가기. saves는 이 브라우저에 저장할 수 있는지 */
export async function menuWindow(saves: boolean): Promise<'restart' | null> {
  const mouse = hasMouse();
  const pick = await openWindow<'restart' | null>({
    title: '도움말',
    cls: 'help',
    escape: { value: null },
    fill: (close) => [
      el('dl', 'keys',
        el('dt', '', '걷기'), el('dd', '', mouse ? '가고 싶은 곳을 누르거나, 방향키나 WASD로 걷는다.' : '가고 싶은 곳을 누르거나, 방향판을 누른 채로 걷는다.'),
        el('dt', '', '싸우기'), el('dd', '', '몹에게 부딪히면 싸운다. 등 뒤에서 부딪히면 적은 첫 턴을 쉰다.'),
        el('dt', '', '명령'), el('dd', '', '적을 누르면 때린다. 기술은 한 번 눌러 고르고, 대상을 누르거나 한 번 더 누르면 쓴다.'),
        el('dt', '', '자세'), el('dd', '', '적의 머리 위 글자는 이번 턴의 자세다. 맹공인 적은 세게 때리고, 반격인 적은 기본 공격을 되받아친다. 기술에는 반격하지 못한다.'),
        el('dt', '', '앞뒤 줄'), el('dd', '', '앞줄이 살아 있으면 칼은 뒷줄에 닿지 않는다. 도적의 월영보와 주술사의 불은 닿는다.'),
        el('dt', '', '성황당'), el('dd', '', '부딪히면 모두 회복하고 주막으로 돌아갈 수도 있다.'),
        el('dt', '', '저장'), el('dd', '', saves ? '사냥터에서 저절로 저장된다. 이 기기의 이 브라우저에만 남는다.' : '이 브라우저가 저장을 막고 있어 남지 않는다.'),
        mouse && el('dt', '', '단축키'), mouse && el('dd', '', '1~5\u00a0명령, Q\u00a0W\u00a0E\u00a0R\u00a0T\u00a0자세, 방향키\u00a0대상, Enter\u00a0실행, B\u00a0가방, A\u00a0자동, F\u00a0빠르게'),
      ),
      el('p', 'gear-sub', '그림은 모두 새로 그렸다. 글꼴 갈무리와 엔진 Phaser의 ', el('a', { attrs: { href: `${import.meta.env.BASE_URL}licenses.txt`, target: '_blank', rel: 'noopener' } }, '라이선스')),
      el('div', 'window-foot', button('처음 화면으로', () => close('restart')), button('닫는다', () => close(null), 'btn main')),
    ],
  });
  const note = saves ? '하던 사냥은 저장해 둔다. 처음 화면에서 이어서 할 수 있다.' : '이 브라우저가 저장을 막고 있어, 나가면 하던 사냥이 사라진다.';
  if (pick === 'restart' && !(await confirmWindow('처음 화면으로', note, '나간다', '사냥을 계속한다'))) return null;
  return pick;
}
