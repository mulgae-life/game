import { dressOf } from '../core/party';
import type { Run } from '../core/run';
import { ID, idProblem, PASS, passProblem } from '../net';
import { about, button, el, hasMouse, uiSound } from './dom';
import { heroSprite } from './sprite';
import { copyButton, saveLine } from './transferWindows';
import { listed } from './words';
import { closeFoot, openWindow, tell } from './window';

/** 서버가 받지 않은 까닭을 화면의 말로 바꾼다. wrong은 무엇이 다른지 창마다 다르다 */
export function refusal(why: string, wrong: string, after?: number): string {
  const wait = after === undefined ? '잠시' : after < 100 ? `${after}초` : `${Math.ceil(after / 60)}분`;
  const words: Record<string, string> = {
    offline: '서버에 닿지 않는다. 게임은 그대로 할 수 있다.',
    wrong,
    taken: '이미 있는 아이디다. 방금 가입했다면 로그인한다.',
    many: `너무 자주 눌렀다. ${wait} 뒤에 다시 한다.`,
    busy: '서버가 바쁘다. 잠시 뒤에 다시 한다.',
    full: '지금은 새 계정을 받지 않는다',
    login: '로그인이 풀렸다. 다시 로그인한다.',
    room: '이 기기에 저장할 자리가 없어 받지 못했다',
  };
  return words[why] ?? '서버에 탈이 났다. 잠시 뒤에 다시 한다.';
}

type Key = 'id' | 'pass' | 'spare' | 'next';
type Answers = Record<Key, string>;
/** 적는 창의 갈래 */
export type SignKind = 'login' | 'join' | 'regain';

interface Form {
  title: string;
  lead: string;
  keys: readonly Key[];
  yes: string;
  /** 새로 정하는 비밀번호가 든 칸 */
  fresh?: Key;
  /** 칸의 이름을 달리 적을 때 */
  labels?: Partial<Record<Key, string>>;
  links?: readonly [string, SignKind][];
  /** 되돌릴 수 없는 일 */
  risky?: boolean;
}

const LABELS: Record<Key, string> = { id: '아이디', pass: '비밀번호', spare: '되찾기 글', next: '새 비밀번호' };

const SIGN: Record<SignKind, Form> = {
  login: { title: '로그인', lead: '로그인하면 하던 캐릭터가 계정에 남아 다른 기기에서도 이어서 한다.', keys: ['id', 'pass'], yes: '로그인', links: [['처음이라 가입한다', 'join'], ['비밀번호를 잊었다', 'regain']] },
  join: { title: '가입', lead: `아이디는 한글, 영문, 숫자 ${ID.min}~${ID.max}자, 비밀번호는 영문, 숫자, 기호 ${PASS.min}자 이상이다. 이메일과 전화번호는 받지 않는다. 진짜 이름은 쓰지 않는다.`, keys: ['id', 'pass'], fresh: 'pass', yes: '가입한다', links: [['이미 가입했다', 'login']] },
  regain: { title: '비밀번호 되찾기', lead: '가입할 때 적어 둔 되찾기 글로 비밀번호를 새로 정한다. 다른 기기는 모두 로그아웃된다.', keys: ['id', 'spare', 'next'], fresh: 'next', yes: '새로 정한다', links: [['로그인으로 돌아간다', 'login']] },
};
const CHANGE: Form = { title: '비밀번호 바꾸기', lead: '되찾기 글도 새로 받는다. 다른 기기는 모두 로그아웃된다. 되찾기 글만 새로 받으려면 지금 비밀번호를 두 번 적는다.', keys: ['pass', 'next'], fresh: 'next', labels: { pass: '지금 비밀번호' }, yes: '바꾼다' };
const LEAVE: Form = { title: '계정 지우기', lead: '계정과 그 안의 캐릭터를 모두 지운다. 이 기기에서도 사라지고 되돌릴 수 없다. 백업에 남은 것은 14일쯤 뒤에 사라진다.', keys: ['pass'], yes: '지운다', risky: true };

let count = 0;

/** 아이디와 비밀번호를 적는 창. send는 서버에 묻고, 안 되면 까닭을 돌려준다. 됐으면 done, 다른 창으로 가려면 그 갈래, 그만두면 null이다. 다른 창으로 갈 때는 적은 아이디를 left로 넘긴다 */
function formWindow(f: Form, id: string, send: (a: Answers) => Promise<string | null>, left: (id: string) => void = () => {}): Promise<'done' | SignKind | null> {
  let busy = false;
  return openWindow<'done' | SignKind | null>({
    title: f.title,
    cls: 'signing sides',
    // 답을 기다리는 동안에는 닫지 않는다. 닫힌 뒤에 가입이 되면 되찾기 글을 보여 줄 자리가 없다
    escape: { value: null, held: () => busy },
    fill: (close) => {
      // 비밀번호를 기억해 주는 브라우저는 form을 보고 칸을 알아본다. 창의 짜임은 그대로 두고 이름으로만 잇는다
      const name = `sign-${++count}`;
      const form = el('form', { attrs: { id: name, novalidate: '' } });
      form.hidden = true;
      const boxes = {} as Record<Key, HTMLInputElement>;
      const label = (key: Key): string => f.labels?.[key] ?? LABELS[key];
      const rows = f.keys.map((key) => {
        const secret = key === 'pass' || key === 'next';
        const auto = key === 'id' ? 'username' : !secret ? 'off' : key === f.fresh ? 'new-password' : 'current-password';
        const box = el('input', { attrs: { id: `${name}-${key}`, form: name, name: key, type: secret ? 'password' : 'text', autocomplete: auto, autocapitalize: 'none', spellcheck: 'false', enterkeyhint: key === f.keys.at(-1) ? 'go' : 'next' } });
        boxes[key] = box;
        return el('div', 'form-row', el('label', { attrs: { for: box.id } }, label(key)), box, key === f.fresh ? peek(box) : null);
      });
      if (boxes.id) boxes.id.value = id;
      // 계정을 하나로 묶어 기억하게, 아이디를 적지 않는 창에도 아이디를 알려 준다
      else form.append(el('input', { attrs: { type: 'text', name: 'id', autocomplete: 'username', value: id, readonly: '' } }));
      const why = el('p', { class: 'gear-sub why', attrs: { 'aria-live': 'polite' } });
      const say = (text: string, bad = true): void => tell(why, text, bad);
      /** 보내기 전에 알 수 있는 잘못. 어느 칸인지도 돌려준다 */
      const check = (): [Key, string] | null => {
        const empty = f.keys.find((k) => boxes[k]!.value === '');
        if (empty) return [empty, `${label(empty)} 칸이 비었다`];
        const who = boxes.id?.value ?? id;
        const [badId, badPass] = [boxes.id && f.fresh === 'pass' ? idProblem(who) : null, f.fresh ? passProblem(who, boxes[f.fresh]!.value) : null];
        return badId ? ['id', badId] : badPass ? [f.fresh!, badPass] : null;
      };
      const submit = async (): Promise<void> => {
        if (busy) return;
        const wrong = check();
        if (wrong) {
          uiSound('deny');
          say(wrong[1]);
          boxes[wrong[0]]!.focus();
          return;
        }
        // 글쇠판을 내려 답이 보이게 한다
        if (document.activeElement instanceof HTMLInputElement) document.activeElement.blur();
        busy = true;
        go.setAttribute('aria-disabled', 'true');
        say('서버에 묻는 중이다', false);
        let no: string | null;
        try {
          no = await send(Object.fromEntries(f.keys.map((k) => [k, boxes[k]!.value])) as Answers);
        } finally {
          busy = false;
          go.removeAttribute('aria-disabled');
        }
        if (no === null) {
          uiSound('ok');
          return close('done');
        }
        uiSound('deny');
        say(no);
        // 글쇠판을 쓰는 곳에서는 바로 고쳐 적게 한다. 휴대폰에서는 글쇠판이 답을 가리므로 내려 둔다
        const again = boxes[f.fresh === 'pass' ? 'id' : f.keys.includes('spare') ? 'spare' : 'pass']!;
        if (hasMouse()) {
          again.focus();
          again.select();
        }
      };
      for (const key of f.keys) boxes[key]!.addEventListener('input', () => say('', false));
      form.addEventListener('submit', (e) => {
        e.preventDefault();
        void submit();
      });
      const go = button(f.yes, () => {}, f.risky ? 'btn' : 'btn main');
      go.type = 'submit';
      go.setAttribute('form', name);
      go.dataset.sound = 'none';
      const back = button('그만둔다', () => busy || close(null), f.risky ? 'btn main' : 'btn');
      back.dataset.sound = 'cancel';
      // 휴대폰에서는 창이 열리자마자 글쇠판이 올라와 설명을 가리지 않게 한다
      if (hasMouse()) (boxes.id && !id ? boxes.id : boxes[f.keys.find((k) => k !== 'id')!]!).autofocus = true;
      const links = (f.links ?? []).map(([label, to]) => button(label, () => busy || (left(boxes.id!.value), close(to)), 'btn minor'));
      return [form, el('div', 'stack', ...rows, why), el('div', 'stack', el('p', 'gear-sub', f.lead), links.length > 0 ? el('div', 'form-links', ...links) : null), el('div', 'window-foot', back, go)];
    },
  });
}

/** 적은 비밀번호를 보이거나 가린다. 글쇠판이 내려가지 않게 초점은 칸에 둔다 */
function peek(box: HTMLInputElement): HTMLButtonElement {
  const b = button('보기', () => {
    const show = box.type === 'password';
    box.type = show ? 'text' : 'password';
    b.textContent = show ? '가리기' : '보기';
    b.setAttribute('aria-pressed', String(show));
    box.focus();
  }, 'btn minor');
  b.dataset.sound = 'move';
  b.setAttribute('aria-label', '비밀번호 보기');
  b.setAttribute('aria-pressed', 'false');
  b.addEventListener('pointerdown', (e) => e.preventDefault());
  return b;
}

export const signWindow = (kind: SignKind, id: string, send: (a: Answers) => Promise<string | null>, left: (id: string) => void): Promise<'done' | SignKind | null> => formWindow(SIGN[kind], id, send, left);
export const changeWindow = async (id: string, send: (a: Answers) => Promise<string | null>): Promise<boolean> => (await formWindow(CHANGE, id, send)) === 'done';
export const leaveWindow = async (id: string, send: (a: Answers) => Promise<string | null>): Promise<boolean> => (await formWindow(LEAVE, id, send)) === 'done';

/** 되찾기 글을 보여 준다. 다시 볼 수 없으므로 적어 두었다고 누를 때까지 닫지 않는다 */
export function spareWindow(id: string, spare: string): Promise<void> {
  return openWindow<void>({
    title: '되찾기 글',
    cls: 'transfer sides',
    fill: (close) => {
      const box = el('input', { class: 'code spare', attrs: { type: 'text', readonly: '', 'aria-label': '되찾기 글' } });
      box.value = spare;
      const say = el('p', { class: 'gear-sub why', attrs: { 'aria-live': 'polite' } });
      return [
        el('div', 'stack', el('p', '', '비밀번호를 잊었을 때 쓰는 글이다. 지금 한 번만 보여 준다. 적어 두거나 나에게 보내 둔다.'), el('p', 'gear-sub', `아이디는 ${id}. 이 글이 없으면 비밀번호를 되찾을 길이 없다.`)),
        el('div', 'stack', box, say),
        el('div', 'window-foot', copyButton(box, say, '복사했다. 남이 보지 않는 곳에 붙여 넣어 둔다.', 'btn'), button('적어 두었다', () => close(undefined), 'btn main')),
      ];
    },
  });
}

/** 계정이 지금 어떤지 */
export interface Standing {
  /** 아이디. 로그인한 적이 없으면 null */
  name: string | null;
  /** 로그인되어 있는지. 이름은 있는데 아니면 로그인이 풀린 것이다 */
  signed: boolean;
  /** 모두 보냈는지 */
  sent: boolean;
  /** 지난번에 서버에 닿지 않았는지 */
  down: boolean;
}
/** 저장이 어디에 남는지 한두 문장으로. 로그인하지 않았으면 null */
export function keptWords(s: Standing | null): string | null {
  if (!s || s.name === null) return null;
  if (!s.signed) return '로그인이 풀려 이 기기에만 저장한다. 첫 화면의 설정에서 다시 로그인한다.';
  if (s.sent) return '저절로 저장되고 계정에도 남는다. 다른 기기에서 로그인하면 이어서 한다.';
  return s.down ? '서버에 닿지 않아 이 기기에만 저장한다. 닿으면 계정에도 보낸다.' : '저절로 저장되고 곧 계정에도 보낸다.';
}

/** 하던 캐릭터가 있을 때 첫 화면에 적는 말. 로그인이 풀렸거나 서버가 없으면 빈 글이다 */
export function whereWords(s: Standing | null): string {
  if (s?.name === null) return '이 기기에만 저장된다';
  return s?.signed ? `${s.name} 계정에도 저장된다` : '';
}

export type AccountPick = 'move' | 'change' | 'logout' | 'leave' | 'login' | null;

/** 계정 창. guests는 로그인하지 않고 이 기기에서 하던 캐릭터, room은 계정에 빈 칸이 있는지 */
export function accountWindow(s: Standing, guests: Run[], room: boolean): Promise<AccountPick> {
  return openWindow<AccountPick>({
    title: '계정',
    cls: 'settings sides',
    escape: { value: null },
    fill: (close) => {
      const row = (name: string, sub: string, label: string, pick: AccountPick, on = true): HTMLElement => {
        const b = about(name, button(label, () => close(pick)));
        b.disabled = !on;
        return el('div', 'set-row', el('div', '', el('p', '', name), el('p', 'gear-sub', sub)), b);
      };
      return [
        el('p', 'gear-sub', keptWords(s)),
        el('div', 'stack duo',
          s.signed ? null : row(s.name!, '로그인이 풀렸다', '로그인', 'login'),
          guests.length > 0 && s.signed ? row('이 기기에서 하던 캐릭터', room ? `${listed(guests.map((r) => r.party[0]!.name))}. 계정으로 옮기면 다른 기기에서도 이어서 한다.` : '계정에 빈 자리가 없다. 로그아웃하면 다시 보인다.', '옮긴다', 'move', room) : null,
          row(s.signed ? s.name! : '이 기기에서 나간다', '이 기기에서 계정의 캐릭터를 치운다. 계정에는 남는다.', '로그아웃', 'logout'),
          s.signed ? row('비밀번호', '바꾸면 되찾기 글도 새로 받는다', '바꾼다', 'change') : null,
          s.signed ? row('계정 지우기', '캐릭터까지 모두 지운다', '지운다', 'leave') : null),
        el('p', 'gear-sub', '서버에는 아이디와 캐릭터만 남는다. 비밀번호는 알아볼 수 없게 바꿔 둔다.'),
      ];
    },
  });
}

/** 읽고 닫기만 하는 창 */
export const tellWindow = (title: string, text: string): Promise<void> => openWindow<void>({ title, escape: { value: undefined }, fill: (close) => [el('p', '', text), closeFoot(() => close(undefined), '알겠다')] });

const DAY = new Intl.DateTimeFormat('ko-KR', { month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' });

export interface Sides {
  here: Run;
  hereAt: number;
  there: Run;
  thereAt: number;
}
/** 두 기기에서 따로 이어서 한 캐릭터 가운데 하나를 고른다. again은 고르는 사이에 바뀌어 다시 고르는 것인지. send가 서버에 알리고, 안 되면 까닭을 돌려준다 */
export function sidesWindow(c: Sides, again: boolean, send: (side: 'here' | 'there') => Promise<string | null>): Promise<boolean> {
  let busy = false;
  return openWindow<boolean>({
    title: '어느 쪽을 이을까',
    cls: 'slots-window sides',
    firm: true,
    escape: { value: false, held: () => busy },
    fill: (close) => {
      const why = el('p', { class: 'gear-sub why', attrs: { 'aria-live': 'polite' } });
      const card = (where: string, run: Run, at: number, side: 'here' | 'there'): HTMLElement => {
        const h = run.party[0]!;
        const b = about(where, button('이쪽을 잇는다', async () => {
          if (busy) return;
          busy = true;
          tell(why, '서버에 알리는 중이다', false);
          let no: string | null;
          try {
            no = await send(side);
          } finally {
            busy = false;
          }
          if (no === null) return close(true);
          uiSound('deny');
          tell(why, no, true);
        }, at === Math.max(c.hereAt, c.thereAt) ? 'btn main' : 'btn'));
        const line = saveLine(run);
        line.prepend(el('p', 'gear-sub', `${where}${at > 0 ? `, ${DAY.format(at)}` : ''}`));
        return el('div', 'save', heroSprite(h.cls, 'idle', dressOf(h)), line, el('div', 'save-acts', b));
      };
      return [el('p', 'full', `${again ? '고르는 사이에 또 바뀌었다.' : '두 기기에서 따로 이어서 했다.'} 고르지 않은 쪽은 이어서 할 수 없다.`), card('이 기기', c.here, c.hereAt, 'here'), card('계정', c.there, c.thereAt, 'there'), why];
    },
  });
}
