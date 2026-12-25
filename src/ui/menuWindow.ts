import type { Run } from '../core/run';
import { DIFFICULTIES, DIFFICULTY_IDS } from '../data/difficulty';
import { isCalm, type Settings } from '../settings';
import { fleeting } from '../store';
import { button, el, hasMouse, keepFocus, uiSound } from './dom';
import { inviteButton } from './invite';
import { closeFoot, confirmWindow, openWindow } from './window';

/** 소리 크기 하나 */
function slider(name: string, value: number, onInput: (v: number) => void, onDone: () => void): HTMLElement {
  const input = el('input', { attrs: { type: 'range', min: '0', max: '10', step: '1', 'aria-label': name } });
  input.value = String(Math.round(value * 10));
  const out = el('output', '', input.value);
  input.addEventListener('input', () => {
    out.textContent = input.value;
    onInput(Number(input.value) / 10);
  });
  input.addEventListener('change', onDone);
  return el('label', 'set-row', el('span', '', name), input, out);
}

/** 켜고 끄는 것 하나 */
function toggle(name: string, desc: string, on: boolean, flip: () => void): HTMLElement {
  const b = button(on ? '켬' : '끔', flip);
  b.setAttribute('aria-pressed', String(on));
  b.setAttribute('aria-label', name);
  b.dataset.sound = 'move';
  return el('div', 'set-row', el('div', '', el('p', '', name), el('p', 'gear-sub', desc)), b);
}

/** 전체 화면이 켜지거나 꺼지면 다시 그리는 창을 연다. open은 그리는 함수를 live에 넘긴다 */
async function whileWhole<T>(open: (live: (draw: () => void) => void) => Promise<T>): Promise<T> {
  let again = (): void => {};
  const onWhole = (): void => keepFocus(again);
  document.addEventListener('fullscreenchange', onWhole);
  const v = await open((draw) => {
    again = draw;
    draw();
  });
  document.removeEventListener('fullscreenchange', onWhole);
  return v;
}

/** 전체 화면. 못 하는 브라우저와 이미 주소창 없이 열린 화면에는 두지 않는다 */
function wholeScreen(): HTMLElement | null {
  const on = document.fullscreenElement !== null;
  if (!document.fullscreenEnabled || (!on && matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches)) return null;
  return toggle('전체 화면', '주소창을 감추고 크게 본다', on, () => {
    (on ? document.exitFullscreen() : document.documentElement.requestFullscreen({ navigationUI: 'hide' })).catch((e: unknown) => console.warn('전체 화면을 바꾸지 못했습니다', e));
  });
}

/** 소리와 연출. 첫 화면에서도 연다 */
export function settingRows(s: Settings, onChange: () => void, redraw: () => void): HTMLElement[] {
  const put = (change: () => void) => (): void => {
    change();
    onChange();
    redraw();
  };
  const flip = (key: 'mute' | 'fast' | 'command' | 'buzz') => put(() => (s[key] = !s[key]));
  return [
    slider('음악', s.music, (v) => { s.music = v; onChange(); }, () => {}),
    slider('효과음', s.sfx, (v) => { s.sfx = v; onChange(); }, () => uiSound('coin')),
    toggle('소리 모두 끄기', '크기는 그대로 두고 잠깐 끈다', s.mute, flip('mute')),
    toggle('차분한 화면', '흔들림과 번쩍임을 줄인다', isCalm(s), put(() => (s.calm = !isCalm(s)))),
    // 차분한 화면에서는 흔들리지 않으므로 떨지도 않는다
    !hasMouse() && !isCalm(s) && 'vibrate' in navigator ? toggle('떨림', '크게 때리고 맞을 때 휴대폰이 떤다', s.buzz, flip('buzz')) : null,
    wholeScreen(),
    toggle('빠른 전투', '전투를 두 배로 빠르게 보여 준다', s.fast, flip('fast')),
    toggle('직접 지휘', '동료의 명령도 하나씩 고른다', s.command, flip('command')),
  ].filter((x) => x !== null);
}

export type MenuPick = 'title' | 'receive' | null;

/** 설정 창. saves는 이 브라우저에 저장할 수 있는지, 첫 화면(run이 없음)에서는 캐릭터를 데려올 빈 칸이 있는지 */
export async function menuWindow(s: Settings, run: Run | null, saves: boolean, onChange: () => void): Promise<MenuPick> {
  const pick = await whileWhole((live) => openWindow<MenuPick>({
    title: '설정',
    cls: 'settings',
    escape: { value: null },
    fill: (close) => {
      const body = el('div', 'stack');
      const come = button('옮겨 온다', () => close('receive'));
      come.disabled = !saves;
      const bring = el('div', 'set-row', el('div', '', el('p', '', '다른 기기에서 하던 캐릭터'), el('p', 'gear-sub', saves ? '옮기기 글을 붙여 넣어 이어서 한다' : '빈 자리가 없다. 캐릭터 하나를 지워야 한다')), come);
      const draw = (): void =>
        body.replaceChildren(
          ...settingRows(s, onChange, () => keepFocus(draw)),
          ...(run
            ? [
                el('div', 'set-row wide', el('div', '', el('p', '', '난이도'), el('p', 'gear-sub', DIFFICULTIES[run.difficulty].desc)), el('div', 'choice', ...DIFFICULTY_IDS.map((id) => {
                  const b = button(DIFFICULTIES[id].name, () => {
                    run.difficulty = id;
                    keepFocus(draw);
                  }, 'tab');
                  b.dataset.sound = 'move';
                  b.setAttribute('aria-pressed', String(run.difficulty === id));
                  return b;
                }))),
                el('p', 'gear-sub', saves ? "저절로 저장된다. 이 기기의 이 브라우저에만 남는다. 첫 화면의 캐릭터 창에서 '옮긴다'를 누르면 다른 기기로 옮길 수 있다." : '이 브라우저가 저장을 막고 있어 창을 닫으면 사라진다.'),
              ]
            : [bring]),
          ...(fleeting() ? [el('p', 'gear-sub', "이 기기의 브라우저는 7일 동안 열지 않은 저장을 지울 수 있다. 공유 단추에서 '홈 화면에 추가'를 누르고 그 아이콘으로 열면 지우지 않고, 주소창도 사라진다. 하던 캐릭터는 '옮긴다'로 데려간다.")] : []),
          el('div', 'window-foot', button('도움말', () => void helpWindow()), run ? button('첫 화면으로', () => close('title')) : inviteButton('친구를 부른다')),
        );
      live(draw);
      return [body, closeFoot(() => close(null))];
    },
  }));
  if (pick !== 'title') return pick;
  const note = saves ? '하던 이야기는 저장해 둔다. 첫 화면에서 이어서 할 수 있다.' : '이 브라우저가 저장을 막고 있어, 나가면 하던 이야기가 사라진다.';
  return (await confirmWindow('첫 화면으로', note, '나간다', '계속한다')) ? 'title' : null;
}

/** 싸우는 동안에 여는 설정. 소리와 연출만 바꾼다 */
export function tuneWindow(s: Settings, onChange: () => void): Promise<void> {
  return whileWhole((live) => openWindow<void>({
    title: '설정',
    cls: 'settings',
    escape: { value: undefined },
    fill: (close) => {
      const body = el('div', 'stack');
      const draw = (): void => body.replaceChildren(...settingRows(s, onChange, () => keepFocus(draw)), el('div', 'window-foot', button('도움말', () => void helpWindow())));
      live(draw);
      return [body, closeFoot(() => close(undefined))];
    },
  }));
}

/** 조작과 싸우는 법 */
export function helpWindow(): Promise<void> {
  const mouse = hasMouse();
  return openWindow<void>({
    title: '도움말',
    cls: 'help',
    escape: { value: undefined },
    fill: (close) => [
      el('dl', 'keys',
        el('dt', '', '걷기'), el('dd', '', mouse ? '가고 싶은 곳을 누르거나, 방향키나 WASD로 걷는다. 사람에게 부딪히면 말을 걸고, 문에 부딪히면 들어간다.' : '가고 싶은 곳을 누르거나, 방향판을 누른 채로 걷는다. 사람이나 문은 눌러도 된다.'),
        el('dt', '', '싸우기'), el('dd', '', '몹에게 부딪히면 싸운다. 들키지 않고 등 뒤에서 부딪히면 적은 첫 턴을 쉰다.'),
        el('dt', '', '명령'), el('dd', '', '적을 누르면 때린다. 기술은 한 번 눌러 고르고, 대상을 누르거나 한 번 더 누르면 쓴다. 싸우는 모습을 볼 때 화면을 누르면 빨리 지나간다.'),
        el('dt', '', '예고'), el('dd', '', '적의 머리 위 글자가 이번 턴에 할 일이다. 붉은 느낌표가 뜬 사람을 노린다. 그 글자를 보고 자세를 고른다.'),
        el('dt', '', '자세'), el('dd', '', '맹공은 더 때리고 더 맞는다. 수비는 절반만 맞는다. 선공은 먼저 움직인다. 반격은 다가와서 때리는 적을 되받아친다. 멀리서 오는 기술에는 소용없다.'),
        el('dt', '', '기세'), el('dd', '', '때리고 맞을 때마다 찬다. 가득 차면 둘이 함께 합격기를 쓴다. 짝에 따라 기술이 다르다.'),
        el('dt', '', '앞뒤 줄'), el('dd', '', '앞줄이 살아 있으면 칼은 뒷줄에 닿지 않는다. 월영보와 불, 벼락은 닿는다.'),
        el('dt', '', '마을'), el('dd', '', '서낭당에 부딪히면 쉬거나 마을로 돌아간다. 주막에서 쉬고, 대장간에서 벼리고, 서당에서 승급한다.'),
        mouse && el('dt', '', '단축키'), mouse && el('dd', '', '싸울 때는 1~5 명령, Q W E R T 자세, 방향키 대상, Enter 실행, C 합격기, B 가방, Z 쉬기, X 도망, V 지휘, A 자동, F 빠르게, Esc 되돌리기와 설정. 걸을 때는 I 인물, J 일지, Enter 들르기. 이야기는 Enter로 넘기고 Esc로 건너뛴다.'),
      ),
      el('p', 'gear-sub', '여기 나오는 온라인 게임과 사람들은 모두 지어낸 것이다. 그림과 소리는 모두 새로 만들었다. 글꼴 갈무리와 엔진 Phaser의 ', el('a', { attrs: { href: `${import.meta.env.BASE_URL}licenses.txt`, target: '_blank', rel: 'noopener' } }, '라이선스')),
      closeFoot(() => close(undefined)),
    ],
  });
}
