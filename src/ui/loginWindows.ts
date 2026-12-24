import type { Run } from '../core/run';
import { titleOf } from '../core/party';
import type { ClassId, Difficulty } from '../core/types';
import { CLASSES, CLASS_IDS } from '../data/classes';
import { DIFFICULTIES, DIFFICULTY_IDS } from '../data/difficulty';
import { FLOORS, REGIONS } from '../data/floors';
import { NICKS, NICK_MAX, nickProblem } from '../data/nicks';
import { SKILLS } from '../data/skills';
import { button, el, icon, keepFocus, uiSound } from './dom';
import { playTime } from './journalWindow';
import { heroSprite } from './sprite';
import { josa } from './words';
import { closeFoot, confirmWindow, openWindow } from './window';

export interface NewHero {
  cls: ClassId;
  name: string;
  difficulty: Difficulty;
}

/** 스무 해 만에 여는 캐릭터 목록. 직업을 고른다. 돌아가면 null */
export function characterWindow(first: ClassId): Promise<ClassId | null> {
  return openWindow<ClassId | null>({
    title: '내 캐릭터',
    cls: 'characters',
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
      row.addEventListener('keydown', (e) => {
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
        info.replaceChildren(
          el('p', 'about-name', el('b', '', c.name), el('span', '', c.pitch)),
          el('p', '', c.play),
          el('ul', 'about-skills', ...c.skills.slice(0, 4).map((s) => el('li', '', icon(SKILLS[s].icon), el('span', '', SKILLS[s].name)))),
        );
        go.textContent = `${josa(c.name, '으로', '로')} 접속한다`;
      };
      choose(cls);
      const back = button('돌아간다', () => close(null));
      back.dataset.sound = 'cancel';
      return [el('p', 'gear-sub center', '마지막 접속 7,903일 전'), el('div', 'character-stage', row), info, el('div', 'window-foot', back, go)];
    },
  });
}

/** 별명과 난이도. 돌아가면 null */
export function nameWindow(cls: ClassId): Promise<Pick<NewHero, 'name' | 'difficulty'> | null> {
  return openWindow<Pick<NewHero, 'name' | 'difficulty'> | null>({
    title: '접속 정보',
    cls: 'naming',
    escape: { value: null },
    fill: (close) => {
      let difficulty: Difficulty = 'normal';
      let at = Math.floor(Math.random() * NICKS.length);
      const input = el('input', { attrs: { type: 'text', maxlength: String(NICK_MAX * 2), 'aria-label': '별명', autocomplete: 'off', spellcheck: 'false', enterkeyhint: 'done' } });
      input.value = NICKS[at]!;
      const why = el('p', { class: 'gear-sub why', attrs: { 'aria-live': 'polite' } });
      const go = button('접속한다', () => submit(), 'btn main');
      go.dataset.sound = 'none';
      go.autofocus = true;
      const check = (): string | null => {
        const p = nickProblem(input.value);
        why.textContent = p ?? '동료들이 이 별명으로 부른다';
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
      const dice = button('다른 별명', () => {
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
        el('div', 'name-row', heroSprite(cls, 'idle'), el('div', 'stack', el('label', '', '별명'), el('div', 'name-input', input, dice), why)),
        el('div', 'stack', el('p', '', '난이도'), levels, el('p', 'gear-sub', '난이도는 설정에서 언제든 바꾼다.')),
        el('div', 'window-foot', back, go),
      ];
    },
  });
}

export type SlotPick = { kind: 'resume' | 'new' | 'erase'; slot: number } | null;

/** 캐릭터 칸 셋. 이어서 하거나, 빈 칸에 새로 만들거나, 지운다 */
export function slotWindow(saves: (Run | null)[]): Promise<SlotPick> {
  return openWindow<SlotPick>({
    title: '캐릭터',
    cls: 'slots-window',
    escape: { value: null },
    fill: (close) => [
      ...saves.map((run, slot) => {
        if (!run) return el('div', 'save empty', el('p', '', '빈 자리'), button('새로 만든다', () => close({ kind: 'new', slot })));
        const h = run.party[0]!;
        const where = run.place === 'town' ? '버들골' : REGIONS[FLOORS[run.depth]!.region].name;
        const erase = button('지운다', () => void confirmWindow('캐릭터를 지울까', `${josa(h.name, '을', '를')} 지우면 되돌릴 수 없다.`, '지운다', '그만둔다', true).then((yes) => yes && close({ kind: 'erase', slot })), 'btn erase');
        return el('div', 'save',
          heroSprite(h.cls, 'idle', h.rank),
          el('div', '', el('p', '', el('b', '', h.name)), el('p', 'gear-sub', `${titleOf(h)} ${h.level}레벨, ${where}`), el('p', 'gear-sub', `${run.loop > 0 ? `${run.loop + 1}일째, ` : ''}${playTime(run.seconds)}, 일행 ${run.party.length}명`)),
          el('div', 'save-acts', button('이어서', () => close({ kind: 'resume', slot }), 'btn main'), erase));
      }),
      closeFoot(() => close(null)),
    ],
  });
}

/** 검은 화면에 뜨는 접속 글. ready가 끝날 때까지 기다렸다가 걷힌다 */
export async function connecting(parent: HTMLElement, o: { name: string; long: boolean; ready: Promise<void>; progress(): number; sfx(name: string, rate?: number): void }): Promise<() => Promise<void>> {
  const lines = el('div', 'connect-lines');
  const wait = el('p', 'connect-wait');
  const root = el('section', { class: 'connect', attrs: { 'aria-label': '접속 중' } }, lines, wait);
  parent.append(root);
  const sleep = (ms: number): Promise<void> => new Promise((ok) => setTimeout(ok, ms));
  let hurry = false;
  root.addEventListener('pointerdown', () => (hurry = true));
  const type = async (label: string, text: string, pace: number): Promise<void> => {
    const out = el('span');
    const row = el('p', '', label, out, el('i', 'caret'));
    lines.append(row);
    for (const c of text) {
      out.textContent += c;
      if (c.trim()) o.sfx('type_me', 0.94 + Math.random() * 0.12);
      if (!hurry) await sleep(pace);
    }
    row.querySelector('.caret')?.remove();
  };
  if (o.long) {
    await type('', '버들 서버에 접속합니다.', 34);
    await sleep(hurry ? 60 : 320);
    await type('별명: ', o.name, 90);
    await type('비밀번호: ', '********', 120);
    await sleep(hurry ? 60 : 420);
    await type('', '……손가락이 기억하고 있었다.', 46);
    await sleep(hurry ? 200 : 900);
  } else await type('', '버들 서버에 접속합니다.', 16);

  let loading = true;
  void o.ready.then(() => (loading = false));
  await Promise.resolve();
  while (loading) {
    wait.textContent = `그림을 받는 중 ${Math.round(o.progress() * 100)}%`;
    await sleep(120);
  }
  await o.ready;
  wait.textContent = '';
  o.sfx('login');
  return async () => {
    await root.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 500 }).finished;
    root.remove();
  };
}
