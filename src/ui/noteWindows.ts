import { replyNote, returned, type Run } from '../core/run';
import { REGIONS } from '../data/floors';
import { AID_FROM, NOTES, noteOf, type NoteDef } from '../data/story/notes';
import { button, el, icon, keepFocus, uiSound } from './dom';
import { closeFoot, openWindow } from './window';

/** 접힌 한지에 적힌 글 */
export const paper = (n: NoteDef, reply = false): HTMLElement =>
  el('article', 'paper', ...n.text.map((x) => el('p', '', x)), el('p', 'paper-sign', `${n.day}  ${n.who}`), reply && el('p', 'paper-reply', `↳ ${n.reply}`));

/** 사냥터에서 쪽지를 주웠을 때 */
export function noteWindow(run: Run, id: string): Promise<void> {
  const n = noteOf(id);
  const left = NOTES.filter((x) => x.region === n.region && !run.notes.includes(x.id)).length;
  return openWindow<void>({
    title: '누가 남긴 쪽지',
    cls: 'letter sides',
    sound: 'letter',
    escape: { value: undefined },
    fill: (close) => [
      paper(n),
      el('div', 'stack',
        el('p', 'gear-sub', left > 0 ? `${REGIONS[n.region].name}에 쪽지가 ${left}장 더 있다. 층에 다시 들어가면 눈에 띌지도 모른다.` : `${REGIONS[n.region].name}의 쪽지를 모두 찾았다.`),
        el('p', 'gear-sub', '버들골 버드나무 아래에서 답장할 수 있다.')),
      closeFoot(() => close(undefined), '접어 둔다'),
    ],
  });
}

/** 버드나무 아래. 쪽지에 답장하고, 누가 돌아왔는지 본다. 이번에 답장한 사람을 돌려준다 */
export async function willowWindow(run: Run, t: { onChange(): void }): Promise<string[]> {
  const sent: string[] = [];
  await openWindow<void>({
    title: '버드나무 아래',
    cls: 'letter broad',
    escape: { value: undefined },
    fill: () => {
      const body = el('div', 'stack duo');
      let last = 0;
      const draw = (): void => {
        const waiting = run.notes.filter((id) => !run.replied.includes(id)).map(noteOf);
        const back = returned(run).map(noteOf);
        body.replaceChildren(
          el('p', 'full', waiting.length > 0 ? '가지마다 오래된 쪽지가 매여 있던 자국이 있다. 답장을 매어 두면 그 사람이 볼지도 모른다.' : run.notes.length === 0 ? '가지마다 오래된 쪽지가 매여 있던 자국이 있다. 사냥터 어딘가에 아직 읽지 않은 쪽지가 있을 것이다.' : '주운 쪽지에는 모두 답장했다. 바람이 불 때마다 가지가 살랑인다.'),
          ...waiting.map((n) => {
            const b = button([el('span', '', '답장을 매단다'), el('small', '', `“${n.reply}”`)], () => {
              // 답장하면 다음 쪽지의 단추가 같은 자리에 온다. 두 번 눌러 읽지 않은 쪽지까지 답장하지 않게 한다
              const quick = performance.now() - last < 400;
              last = performance.now();
              if (quick) return;
              replyNote(run, n.id);
              sent.push(n.id);
              uiSound('letter');
              t.onChange();
              keepFocus(draw);
            }, 'btn main reply');
            b.dataset.sound = 'none';
            return el('section', 'willow-note', paper(n), b);
          }),
          // 첫 바퀴에는 마지막 싸움에 누가 와 줄지 미리 알리지 않는다
          ...(run.loop > 0 ? [el('p', 'gear-sub full', `답장한 사람은 하늘문에 와서 거든다. ${AID_FROM.arrows}명이면 활을 쏘고, ${AID_FROM.rise}명이면 쓰러졌을 때 한 번 일으키고, ${AID_FROM.together}명이면 합격기에 함께 뛰어든다.`)] : []),
          ...(back.length > 0 ? [el('h3', 'sub-title full', `돌아온 사람 ${back.length}명`), el('ul', 'names full', ...back.map((n) => el('li', sent.includes(n.id) ? 'fresh' : '', icon('ui_user'), n.who)))] : []),
        );
      };
      draw();
      return [body];
    },
  });
  return sent;
}
