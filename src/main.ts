import g11 from 'galmuri/dist/Galmuri11.woff2?url';
import g14 from 'galmuri/dist/Galmuri14.woff2?url';
import g9 from 'galmuri/dist/Galmuri9.woff2?url';
import { Game } from './app/Game';
import { chrome, fit } from './scale';
import { el } from './ui/dom';
import './ui/style/index.css';

const FONT_URL: Record<string, string> = { Galmuri11: g11, Galmuri14: g14, Galmuri9: g9 };

/** 글꼴을 기다리는 시간(ms). 웬만하면 첫 화면이 다른 글꼴로 보였다가 바뀌지 않게 한다 */
const FONT_WAIT = 900;

/** 글자와 창틀의 배율을 기기에 맞춘다 */
function applyScale(app: HTMLElement): void {
  const dpr = window.devicePixelRatio || 1;
  const set = (k: string, v: string): void => document.documentElement.style.setProperty(k, v);
  const c = chrome(window.innerWidth, window.innerHeight, dpr);
  set('--u', `${c.unit}px`);
  for (const [tail, face] of [['', c.body], ['-s', c.small], ['-l', c.large]] as const) {
    set(`--ff${tail}`, `${face.family}, sans-serif`);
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
  for (const [family, url] of Object.entries(FONT_URL)) document.fonts.add(new FontFace(family, `url(${url}) format("woff2")`, { display: 'swap' }));
  applyScale(app);
  // 캔버스의 글자는 언제나 Galmuri11과 Galmuri9다. 받지 못해도 기기의 글꼴로 할 수 있으므로 게임을 막지 않는다
  const need = new Set(['Galmuri11', 'Galmuri9', ...['--ff', '--ff-s', '--ff-l'].map((k) => document.documentElement.style.getPropertyValue(k).split(',')[0]!)]);
  const fonts = Promise.all([...need].map((f) => document.fonts.load(`12px ${f}`, '가').catch((e: unknown) => console.warn(`글꼴을 받지 못했습니다: ${f}`, e))));
  // 느린 회선에서는 글꼴을 다 받기 전에 첫 화면부터 연다
  await Promise.race([fonts, new Promise((ok) => setTimeout(ok, FONT_WAIT))]);

  const game = new Game(app, fonts);
  applyScale(app);
  window.addEventListener('resize', () => applyScale(app));
  // 소리는 없어도 할 수 있으므로 기다리지 않는다
  const sound = game.sound.prepare().catch((e: unknown) => console.warn('소리를 준비하지 못했습니다', e));
  // 자동 검사에서 상태를 들여다보는 손잡이. 배포본에는 들어가지 않는다
  if (import.meta.env.DEV) Object.assign(window, { __game: game });
  game.open();
  await game.stage.ready;
  // 그림을 받는 것을 늦추지 않도록 그 뒤에 받는다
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
void main(app);
