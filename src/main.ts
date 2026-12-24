import g11 from 'galmuri/dist/Galmuri11.woff2?url';
import g14 from 'galmuri/dist/Galmuri14.woff2?url';
import g9 from 'galmuri/dist/Galmuri9.woff2?url';
import { assetUrl, loadAtlas } from './assets';
import { Game } from './app/Game';
import { chrome, fit } from './scale';
import { el, useIcons } from './ui/dom';
import { Shell } from './ui/Shell';
import './ui/style.css';
import { Stage } from './view/Stage';

const FONT_URL: Record<string, string> = { Galmuri11: g11, Galmuri14: g14, Galmuri9: g9 };

/** 글자, 창틀, 첫 화면의 배율을 기기에 맞춘다 */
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

/** 아이콘 그림의 폭은 다시 그릴 때마다 달라질 수 있어 실제 크기를 재서 쓴다 */
async function measureIcons(): Promise<void> {
  const img = new Image();
  img.src = assetUrl('icons.png');
  await img.decode();
  document.documentElement.style.setProperty('--icons-w', String(img.naturalWidth));
}

function crash(app: HTMLElement, e: unknown): void {
  console.error(e);
  if (app.querySelector('.crash')) return;
  const again = el('button', { class: 'btn main', attrs: { type: 'button' } }, '다시 연다');
  again.addEventListener('click', () => location.reload());
  app.append(el('div', { class: 'crash', attrs: { role: 'alert' } }, el('p', '', '게임이 멈췄다. 마지막으로 저장된 곳에서 다시 열 수 있다.'), el('p', 'crash-why', e instanceof Error ? e.message : String(e)), again));
}

async function main(app: HTMLElement): Promise<void> {
  for (const [family, url] of Object.entries(FONT_URL)) document.fonts.add(new FontFace(family, `url(${url}) format("woff2")`));
  applyScale(app);
  // 캔버스의 글자는 언제나 Galmuri11이라 먼저 받아 둔다
  const need = new Set(['Galmuri11', ...['--ff', '--ff-s', '--ff-l'].map((k) => document.documentElement.style.getPropertyValue(k).split(',')[0]!)]);
  // 글꼴은 받지 못해도 기기의 글꼴로 할 수 있으므로 게임을 막지 않는다
  const fonts = [...need].map((f) => document.fonts.load(`12px ${f}`, '가').catch((e: unknown) => console.warn(`글꼴을 받지 못했습니다: ${f}`, e)));
  const [atlas] = await Promise.all([loadAtlas(), measureIcons(), ...fonts]);
  useIcons(atlas.icons);

  let game: Game | null = null;
  const shell = new Shell({
    onHold: (dir) => game?.onHold(dir),
    onHero: (uid) => game?.onHero(uid),
    onMenu: () => game?.onMenu(),
    onSwitch: () => game?.onSwitch(),
  });
  app.replaceChildren(shell.root);
  applyScale(app);
  window.addEventListener('resize', () => applyScale(app));
  const stage = new Stage(shell.stageBox, atlas);
  await stage.ready;
  game = new Game(shell, stage);
  // 자동 검사에서 상태를 들여다보는 손잡이. 배포본에는 들어가지 않는다
  if (import.meta.env.DEV) Object.assign(window, { __game: game });
  await game.title();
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
