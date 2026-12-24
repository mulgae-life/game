import { Game } from './app/Game';
import { addFonts, loadFonts, stack } from './fonts';
import { chrome, fit } from './scale';
import { el } from './ui/dom';
import { warmPictures } from './ui/sprite';
import './ui/style/index.css';

/** 글꼴을 기다리는 시간(ms). 웬만하면 첫 화면이 다른 글꼴로 보였다가 바뀌지 않게 한다 */
const FONT_WAIT = 900;
/** 글꼴이 끝내 오지 않으면 기기의 글꼴로 시작한다(ms) */
const FONT_LIMIT = 12_000;

const within = (work: Promise<unknown>, ms: number): Promise<unknown> => Promise.race([work, new Promise((ok) => setTimeout(ok, ms))]);

/** 글자와 창틀의 배율을 기기에 맞춘다 */
function applyScale(app: HTMLElement): void {
  const dpr = window.devicePixelRatio || 1;
  const set = (k: string, v: string): void => document.documentElement.style.setProperty(k, v);
  const c = chrome(window.innerWidth, window.innerHeight, dpr);
  set('--u', `${c.unit}px`);
  for (const [tail, face] of [['', c.body], ['-s', c.small], ['-l', c.large]] as const) {
    set(`--ff${tail}`, stack(face.family));
    set(`--fs${tail}`, `${face.size}px`);
  }
  const view = app.querySelector('.view');
  if (view) set('--v', `${fit(Math.max(1, view.clientWidth), Math.max(1, view.clientHeight), dpr).zoom}px`);
}

function crash(app: HTMLElement, e: unknown): void {
  console.error(e);
  if (app.querySelector('.crash')) return;
  const again = el('button', { class: 'btn main', attrs: { type: 'button' } }, '다시 연다');
  again.addEventListener('click', () => location.reload());
  app.append(el('div', { class: 'crash', attrs: { role: 'alert' } }, el('p', '', '게임이 멈췄다. 마지막으로 저장된 곳에서 다시 열 수 있다.'), el('p', 'crash-why', e instanceof Error ? e.message : String(e)), again));
}

async function main(app: HTMLElement): Promise<void> {
  addFonts();
  applyScale(app);
  // 캔버스의 글자는 언제나 Galmuri11과 Galmuri9다
  const need = new Set(['Galmuri11', 'Galmuri9', ...['--ff', '--ff-s', '--ff-l'].map((k) => document.documentElement.style.getPropertyValue(k).split(',')[0]!)]);
  const fonts = loadFonts(need);
  // 느린 회선에서는 글꼴을 다 받기 전에 첫 화면부터 연다
  await within(fonts, FONT_WAIT);

  const game = new Game(app, within(fonts, FONT_LIMIT));
  applyScale(app);
  window.addEventListener('resize', () => applyScale(app));
  // 소리는 없어도 할 수 있으므로 기다리지 않는다
  const sound = game.sound.prepare().catch((e: unknown) => console.warn('소리를 준비하지 못했습니다', e));
  // 자동 검사에서 상태를 들여다보는 손잡이. 배포본에는 들어가지 않는다
  if (import.meta.env.DEV) Object.assign(window, { __game: game });
  game.open();
  await game.stage.ready;
  // 그림을 받는 것을 늦추지 않도록 그 뒤에 받는다
  warmPictures();
  await sound;
  game.sound.warm();
}

const app = document.getElementById('app');
if (!app) throw new Error('화면을 붙일 자리가 없습니다');
window.addEventListener('error', (e) => {
  // 오류 객체가 없는 알림(크기 감시의 순환 경고 등)은 게임이 멈춘 것이 아니다
  if (e.error) crash(app, e.error);
  else console.warn(e.message);
});
window.addEventListener('unhandledrejection', (e) => crash(app, e.reason));
// 모양을 받지 못했다는 안내가 떠 있으면 열지 않는다
if (!document.documentElement.dataset.broken) void main(app);
