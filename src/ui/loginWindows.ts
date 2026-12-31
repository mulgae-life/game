import { dressOf } from '../core/party';
import type { Run } from '../core/run';
import type { ClassId, Difficulty } from '../core/types';
import { CLASSES, CLASS_IDS } from '../data/classes';
import { DIFFICULTIES, DIFFICULTY_IDS } from '../data/difficulty';
import { NICKS, NICK_MAX, nickProblem } from '../data/nicks';
import { SKILLS } from '../data/skills';
import { about, button, el, icon, keepFocus, keyOf, uiSound } from './dom';
import { heroSprite } from './sprite';
import { saveLine } from './transferWindows';
import { josa } from './words';
import { confirmWindow, openWindow } from './window';

export interface NewHero {
  cls: ClassId;
  name: string;
  difficulty: Difficulty;
}

/** 헛간에서 콩이를 키우던 네 이웃 가운데 하나를 고른다. 돌아가면 null */
export function characterWindow(first: ClassId): Promise<ClassId | null> {
  return openWindow<ClassId | null>({
    title: '누구로 떠날까',
    cls: 'characters sides',
    escape: { value: null },
    fill: (close) => {
      let cls = first;
      const row = el('div', { class: 'lineup', attrs: { role: 'radiogroup', 'aria-label': '직업' } });
      const info = el('div', 'stack about');
      const go = button('', () => close(cls), 'btn main');
      go.autofocus = true;
      const picks = CLASS_IDS.map((id) => {
        const b = button([heroSprite(id, 'idle'), el('span', 'pick-name', CLASSES[id].name)], () => choose(id), 'pick');
        b.dataset.sound = 'move';
        b.setAttribute('role', 'radio');
        return b;
      });
      row.append(...picks);
      // 시작 단추에 초점이 있을 때도 직업을 바꾼다. 그대로 Enter를 누르면 넘어간다
      const turn = (e: KeyboardEvent): void => {
        const step = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
        if (!step) return;
        e.preventDefault();
        const i = (CLASS_IDS.indexOf(cls) + step + CLASS_IDS.length) % CLASS_IDS.length;
        choose(CLASS_IDS[i]!);
        uiSound('move');
        if (e.currentTarget === row) picks[i]!.focus();
      };
      row.addEventListener('keydown', turn);
      go.addEventListener('keydown', turn);
      const choose = (id: ClassId): void => {
        cls = id;
        const c = CLASSES[id];
        picks.forEach((p, i) => {
          const on = CLASS_IDS[i] === id;
          p.setAttribute('aria-checked', String(on));
          p.tabIndex = on ? 0 : -1;
        });
        const play = el('p', 'about-play', c.play);
        const peeks = c.skills.slice(0, 4).map((s) => {
          const b = button([icon(SKILLS[s].icon), el('span', '', SKILLS[s].name)], () => {
            const on = b.getAttribute('aria-pressed') !== 'true';
            for (const x of peeks) x.setAttribute('aria-pressed', String(x === b && on));
            play.textContent = on ? SKILLS[s].tell(1) : c.play;
          }, 'skill-peek');
          b.dataset.sound = 'move';
          b.setAttribute('aria-pressed', 'false');
          return b;
        });
        info.replaceChildren(
          el('p', 'about-name', el('b', '', `${c.animal} ${c.name}`), el('span', '', c.pitch)),
          play,
          el('div', { class: 'about-skills', attrs: { role: 'group', 'aria-label': '처음 배우는 기술' } }, ...peeks),
        );
        go.textContent = `${josa(c.name, '으로', '로')} 떠난다`;
      };
      choose(cls);
      const back = button('돌아간다', () => close(null));
      back.dataset.sound = 'cancel';
      return [el('p', 'gear-sub center', '세 해 전, 헛간에서 콩이를 키우던 넷 가운데 하나'), el('div', 'character-stage', row), info, el('div', 'window-foot', back, go)];
    },
  });
}

/** 권하는 이름 가운데 가장 긴 것의 글자 수 */
const LONGEST = Math.max(...NICKS.map((n) => [...n].length));

/** 이름과 난이도. 돌아가면 null */
export function nameWindow(cls: ClassId): Promise<Pick<NewHero, 'name' | 'difficulty'> | null> {
  return openWindow<Pick<NewHero, 'name' | 'difficulty'> | null>({
    title: '이름과 난이도',
    cls: 'naming sides',
    escape: { value: null },
    fill: (close) => {
      let difficulty: Difficulty = 'normal';
      let at = Math.floor(Math.random() * NICKS.length);
      const input = el('input', { attrs: { type: 'text', maxlength: String(NICK_MAX * 2), 'aria-label': '이름', autocomplete: 'off', spellcheck: 'false', enterkeyhint: 'done' }, style: { '--n': String(LONGEST) } });
      input.value = NICKS[at]!;
      const why = el('p', { class: 'gear-sub why', attrs: { 'aria-live': 'polite' } });
      const go = button('시작한다', () => submit(), 'btn main');
      go.dataset.sound = 'none';
      go.autofocus = true;
      const check = (): string | null => {
        const p = nickProblem(input.value);
        why.textContent = p ?? '이웃들이 이 이름으로 부른다';
        why.classList.toggle('bad', p !== null);
        return p;
      };
      const submit = (): void => {
        if (check()) {
          uiSound('deny');
          input.focus();
          return;
        }
        uiSound('ok');
        close({ name: input.value.trim(), difficulty });
      };
      input.addEventListener('input', () => void check());
      input.addEventListener('keydown', (e) => {
        // 한글을 조합하는 중에 누른 Enter는 글자를 맺는 데만 쓴다
        if (e.key !== 'Enter' || e.isComposing) return;
        // 창이 닫히면 초점이 첫 화면의 단추로 돌아간다. 같은 Enter가 그 단추까지 누르지 않게 한다
        e.preventDefault();
        submit();
      });
      const dice = button('다른 이름', () => {
        at = (at + 1 + Math.floor(Math.random() * (NICKS.length - 1))) % NICKS.length;
        input.value = NICKS[at]!;
        check();
      });
      dice.dataset.sound = 'move';
      const levels = el('div', { class: 'levels', attrs: { role: 'radiogroup', 'aria-label': '난이도' } });
      const draw = (): void =>
        levels.replaceChildren(
          ...DIFFICULTY_IDS.map((id) => {
            const d = DIFFICULTIES[id];
            const b = button([el('b', '', d.name), el('small', '', d.desc)], () => {
              difficulty = id;
              keepFocus(draw);
            }, 'level');
            b.dataset.sound = 'move';
            b.setAttribute('role', 'radio');
            b.setAttribute('aria-checked', String(difficulty === id));
            return b;
          }),
        );
      draw();
      check();
      const back = button('돌아간다', () => close(null));
      back.dataset.sound = 'cancel';
      return [
        el('div', 'name-row', heroSprite(cls, 'idle'), el('div', 'stack', el('label', '', '이름'), el('div', 'name-input', input, dice), why)),
        el('div', 'stack', el('p', '', '난이도'), levels, el('p', 'gear-sub', '난이도는 설정에서 언제든 바꾼다.')),
        el('div', 'window-foot', back, go),
      ];
    },
  });
}

export type SlotPick = { kind: 'resume' | 'new' | 'erase' | 'send' | 'receive'; slot: number } | null;

/** 칸에 붙이는 말. newer는 새 판에서 한 것이라 다시 열어야 하는 칸, torn은 두 기기에서 따로 이어서 한 칸 */
export type SlotNote = 'newer' | 'torn' | null;

/** 캐릭터 칸 셋. 이어서 하거나, 빈 칸에 새로 만들거나, 다른 기기와 주고받거나, 지운다. shared면 계정의 칸이다 */
export function slotWindow(saves: (Run | null)[], notes: readonly SlotNote[], shared: boolean): Promise<SlotPick> {
  return openWindow<SlotPick>({
    title: '캐릭터',
    cls: 'slots-window sides',
    escape: { value: null },
    fill: (close) => [
      ...saves.map((run, slot) => {
        if (notes[slot] === 'newer') return el('div', 'save empty', el('p', 'save-line', '새 판에서 하던 캐릭터다. 다시 열면 이어서 한다.'), el('div', 'save-acts', button('다시 연다', () => location.reload())));
        if (!run) return el('div', 'save empty', el('p', 'save-line', '빈 자리'), el('div', 'save-acts', button('새로 만든다', () => close({ kind: 'new', slot })), button('옮겨 온다', () => close({ kind: 'receive', slot }), 'btn minor')));
        const h = run.party[0]!;
        const erase = about(h.name, button('지운다', () => void confirmWindow('캐릭터를 지울까', `${josa(h.name, '을', '를')} 지우면 ${shared ? '계정에서도 지워져 다른 기기에서도 사라진다. ' : ''}되돌릴 수 없다.`, '지운다', '그만둔다', true).then((yes) => yes && close({ kind: 'erase', slot })), 'btn minor erase'));
        return el('div', 'save',
          heroSprite(h.cls, 'idle', dressOf(h)),
          el('div', 'save-line', ...saveLine(run).childNodes, notes[slot] === 'torn' ? el('p', 'gear-sub bad', '두 기기에서 따로 이어서 했다') : null),
          el('div', 'save-acts', about(h.name, button('이어서', () => close({ kind: 'resume', slot }), 'btn main')), el('div', 'save-more', about(h.name, button('옮긴다', () => close({ kind: 'send', slot }), 'btn minor')), erase)));
      }),
    ],
  });
}

/** 그림을 받는 정도. cut이면 연결이 끊겨 기다리는 중이다 */
export interface Loading {
  share: number;
  cut: boolean;
}

/** 받는 정도가 이만큼(ms) 그대로면 다시 여는 단추를 내놓는다 */
const STUCK = 15_000;
/** 이만큼(ms) 안에 다 받으면 받는다는 말을 띄우지 않는다 */
const QUICK = 500;
const sleep = (ms: number): Promise<void> => new Promise((ok) => setTimeout(ok, ms));

/** 그림을 받는 정도를 적는 줄과, 오래 멈춰 있을 때 나오는 단추. until은 다 받으면 끝난다 */
function gauge(ready: Promise<void>, progress: () => Loading): { parts: HTMLElement[]; until(): Promise<void> } {
  const wait = el('p', 'connect-wait');
  const again = button('다시 연다', () => location.reload());
  again.hidden = true;
  const until = async (): Promise<void> => {
    let loading = true;
    void ready.then(() => (loading = false));
    await Promise.resolve();
    let share = -1;
    let moved = 0;
    while (loading) {
      const now = progress();
      if (now.share !== share) {
        share = now.share;
        moved = performance.now();
      }
      wait.textContent = `${now.cut ? '연결이 끊겼다. 이어지면 마저 받는다' : '그림을 받는 중'} ${Math.round(share * 100)}%`;
      again.hidden = performance.now() - moved < STUCK;
      await sleep(120);
    }
    await ready;
    wait.textContent = '';
    again.hidden = true;
  };
  return { parts: [wait, again], until };
}

/** 처음 가는 곳의 그림을 받는 동안 화면을 가리고 얼마나 받았는지 적는다. 금세 끝나면 아무것도 띄우지 않는다 */
export async function fetching(parent: HTMLElement, ready: Promise<void>, progress: () => Loading): Promise<void> {
  if (await Promise.race([ready.then(() => true), sleep(QUICK).then(() => false)])) return;
  const { parts, until } = gauge(ready, progress);
  const root = el('section', { class: 'connect', attrs: { 'aria-label': '그림을 받는 중' } }, ...parts);
  parent.append(root);
  try {
    await until();
  } finally {
    root.remove();
  }
}

/** 앞이야기의 글자 하나가 나오는 시간과 한 줄을 읽을 시간, 마지막 줄을 읽을 시간(ms) */
const SPELL = 42;
const READ = 1100;
const LAST = 1900;

/** 검은 화면에 한 줄씩 적히는 앞이야기. 한 번 누르면 그 줄을 마저 적고, 또 누르면 다음 줄로 간다. ready가 끝날 때까지 기다렸다가 걷힌다 */
export async function opening(parent: HTMLElement, o: { lines: readonly string[]; long: boolean; ready: Promise<void>; progress(): Loading; sfx(name: string, rate?: number): void }): Promise<() => Promise<void>> {
  const box = el('div', { class: 'connect-lines', attrs: { 'aria-hidden': 'true' } });
  const { parts, until } = gauge(o.ready, o.progress);
  const root = el('section', { class: 'connect', attrs: { 'aria-label': '이야기를 여는 중' } }, el('p', 'aloud', o.lines.join(' ')), box, ...parts);
  parent.append(root);
  // 새 줄이 적히거나 단추가 나와 자리가 좁아져도 지금 적는 줄이 보이게 한다
  const follow = (): void => {
    box.scrollTop = box.scrollHeight;
  };
  new ResizeObserver(follow).observe(box);
  let hurry = false;
  let wake: () => void = () => undefined;
  const nudge = (): void => {
    hurry = true;
    wake();
  };
  const onKey = (e: KeyboardEvent): void => {
    if (!e.repeat && ['enter', ' ', 'z', 'escape'].includes(keyOf(e))) nudge();
  };
  root.addEventListener('pointerdown', nudge);
  window.addEventListener('keydown', onKey);
  const rest = (ms: number): Promise<void> => new Promise((ok) => {
    wake = ok;
    setTimeout(ok, ms);
  });
  for (const [i, text] of o.lines.entries()) {
    hurry = false;
    const out = el('span');
    const caret = el('i', 'caret');
    box.append(el('p', '', out, caret));
    for (const c of text) {
      out.textContent += c;
      follow();
      if (hurry) continue;
      if (c.trim()) o.sfx('type_me', 0.94 + Math.random() * 0.12);
      await sleep(o.long ? SPELL : SPELL / 2);
    }
    caret.remove();
    if (o.long) await rest(i < o.lines.length - 1 ? READ : LAST);
  }
  window.removeEventListener('keydown', onKey);
  await until();
  o.sfx('login');
  return async () => {
    await root.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 500 }).finished;
    root.remove();
  };
}
