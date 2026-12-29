import { titleOf } from '../core/party';
import { placeOf, type Run } from '../core/run';
import { button, el } from './dom';
import { playTime } from './journalWindow';
import { heroSprite } from './sprite';
import { openWindow } from './window';

const TOGETHER = ['혼자', '둘이서', '셋이서', '넷이서'];

/** 캐릭터 하나를 세 줄로 */
export function saveLine(run: Run): HTMLElement {
  const h = run.party[0]!;
  return el('div', 'save-line', el('p', '', el('b', '', h.name)), el('p', 'gear-sub', `${titleOf(h, run.flags)} ${h.level}레벨, ${placeOf(run)}`), el('p', 'gear-sub', `${run.loop > 0 ? `${run.loop + 1}일째, ` : ''}${playTime(run.seconds)}, ${TOGETHER[run.party.length - 1]}`));
}

/** 칸에 든 글을 복사하는 단추. 되고 안 된 것은 say에 적는다 */
export function copyButton(box: HTMLInputElement | HTMLTextAreaElement, say: HTMLElement, done: string, cls = 'btn main'): HTMLButtonElement {
  return button('복사한다', () => {
    // 앱 안 브라우저 가운데는 복사가 막힌 것도 있다. 그때는 손으로 복사하게 골라 둔다
    const hand = (): void => {
      box.focus();
      box.select();
      say.textContent = '여기서는 저절로 복사되지 않는다. 위의 글을 길게 눌러 복사한다.';
    };
    if (!navigator.clipboard) return hand();
    navigator.clipboard.writeText(box.value).then(() => (say.textContent = done), hand);
  }, cls);
}

/** 판을 글로 바꾼 것을 보여 주고 복사하게 한다 */
export function sendWindow(run: Run, code: string): Promise<void> {
  return openWindow<void>({
    title: '다른 기기로',
    cls: 'transfer sides',
    escape: { value: undefined },
    fill: (close) => {
      const box = el('textarea', { class: 'code', attrs: { readonly: '', rows: '4', 'aria-label': '옮기기 글' } });
      box.value = code;
      // 커서가 끝에 놓이면 브라우저가 글을 끝까지 굴려 놓는다
      box.setSelectionRange(0, 0);
      const say = el('p', { class: 'gear-sub why', attrs: { 'aria-live': 'polite' } });
      const copy = copyButton(box, say, '복사했다. 나에게 보내 두고 다른 기기에서 붙여 넣는다.');
      const share = typeof navigator.share === 'function' && button('보낸다', () => {
        navigator.share({ text: code }).catch((e: unknown) => {
          // 보내기 창을 그냥 닫은 것은 잘못이 아니다
          if (!(e instanceof DOMException && e.name === 'AbortError')) say.textContent = '보내지 못했다. 복사해서 옮긴다.';
        });
      });
      const back = button('닫는다', () => close(undefined));
      back.dataset.sound = 'close';
      return [
        el('div', 'stack',
          el('div', 'save', heroSprite(run.party[0]!.cls, 'idle', run.party[0]!.rank), saveLine(run)),
          el('p', '', '이 글을 다른 기기로 보낸다. 그 기기의 첫 화면에서 설정을 열고 ‘옮겨 온다’를 눌러 붙여 넣으면 이어서 할 수 있다.')),
        el('div', 'stack', box, say),
        el('div', 'window-foot', back, share, copy),
      ];
    },
  });
}

/** 옮기기 글을 붙여 넣게 한다. open은 글을 판으로 되돌리고, keep은 저장하고 하지 못했으면 까닭을 돌려준다. 옮겨 왔으면 true */
export function receiveWindow(open: (text: string) => Promise<Run | null>, keep: (run: Run) => string | null): Promise<boolean> {
  return openWindow<boolean>({
    title: '옮겨 오기',
    cls: 'transfer sides',
    escape: { value: false },
    fill: (close) => {
      let got: Run | null = null;
      const box = el('textarea', { class: 'code', attrs: { rows: '4', 'aria-label': '옮기기 글', autocomplete: 'off', spellcheck: 'false' } });
      const say = el('p', { class: 'gear-sub why', attrs: { 'aria-live': 'polite' } });
      const who = el('div', 'save');
      const go = button('옮겨 온다', () => {
        // 글을 읽어야 단추가 켜진다
        const no = keep(got!);
        if (no === null) return close(true);
        say.classList.add('bad');
        say.textContent = no;
      }, 'btn main');
      const read = async (): Promise<void> => {
        const text = box.value;
        const run = text.trim() ? await open(text) : null;
        if (text !== box.value) return;
        got = run;
        go.disabled = !run;
        who.hidden = !run;
        say.classList.toggle('bad', !run && text.trim() !== '');
        say.textContent = run || !text.trim() ? '' : '옮기기 글이 아니거나 글자가 빠졌다. 처음부터 끝까지 다시 복사한다.';
        if (run) who.replaceChildren(heroSprite(run.party[0]!.cls, 'idle', run.party[0]!.rank), saveLine(run));
      };
      box.addEventListener('input', () => void read());
      go.disabled = who.hidden = true;
      const back = button('그만둔다', () => close(false));
      back.dataset.sound = 'cancel';
      return [el('div', 'stack', el('p', '', '하던 기기의 캐릭터 창에서 ‘옮긴다’를 누르면 글이 나온다. 그 글을 여기에 붙여 넣는다.'), who), el('div', 'stack', box, say), el('div', 'window-foot', back, go)];
    },
  });
}
