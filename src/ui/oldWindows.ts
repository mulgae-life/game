import { button, el } from './dom';
import { openWindow } from './window';
import { digits } from './words';

// 게임 바깥, 옛 PC의 회색 창. 접속하기 전과 연결이 끊긴 뒤에만 나온다

interface Old<T> {
  title: string;
  lines: (Node | string)[];
  picks: [label: string, value: T, main?: boolean][];
  escape?: { value: T };
  sound?: string | null;
}

function oldWindow<T>(o: Old<T>): Promise<T> {
  return openWindow<T>({
    title: o.title,
    cls: 'oldpc',
    escape: o.escape,
    sound: o.sound === undefined ? 'open' : o.sound,
    fill: (close) => [
      ...o.lines.map((x) => (typeof x === 'string' ? el('p', '', x) : x)),
      el('div', 'window-foot', ...o.picks.map(([label, value, main]) => button(label, () => close(value), main ? 'btn main' : 'btn'))),
    ],
  });
}

/** 서버 종료 안내. 접속하면 true */
export const noticeWindow = (): Promise<boolean> =>
  oldWindow<boolean>({
    title: '버들 서버 종료 안내',
    escape: { value: false },
    lines: [
      el('p', 'gear-sub', '이야기 속 2025년 12월 24일의 안내문'),
      '안녕하세요. 버들 서버 운영자입니다.',
      '1999년에 문을 연 버들 서버가 오늘 밤 12시에 문을 닫습니다. 26년 동안 고마웠습니다.',
      '남은 시간에도 접속하실 수 있습니다. 아무도 없을 수는 있습니다.',
      el('p', 'oldpc-online', '현재 접속자 4명'),
    ],
    picks: [['닫는다', false], ['마지막으로 접속한다', true, true]],
  });

export const cutOffWindow = (): Promise<void> =>
  oldWindow<void>({ title: '버들 서버', sound: null, lines: ['서버와 연결이 끊어졌습니다.', '이용해 주셔서 고맙습니다.'], picks: [['확인', undefined, true]] });

/** 다시 접속할지 묻는다. 아니요를 고르면 한 번 더 묻고, 그래도 아니면 처음부터 다시 묻는다 */
export async function againWindow(): Promise<void> {
  const ask = (line: string, no: string): Promise<boolean> => oldWindow<boolean>({ title: '버들 서버', lines: [line], picks: [[no, false], ['다시 접속한다', true, true]] });
  if (await ask('다시 접속하시겠습니까?', '아니요')) return;
  if (await ask('정말요?', '……')) return;
  while (!(await ask('사람들이 아직 안 나갔습니다. 다시 접속하시겠습니까?', '아니요')));
}

/** 접속 대기열. 26년 만에 줄을 선다 */
export function queueWindow(calm: boolean, sfx: (name: string) => void): Promise<void> {
  return openWindow<void>({
    title: '접속 대기 중',
    cls: 'oldpc',
    sound: 'open',
    fill: (close) => {
      const n = el('b', '', '1,203');
      const bar = el('i', 'fill');
      const note = el('p', 'gear-sub', '접속하려는 분이 많아 줄을 서고 있습니다.');
      const start = 1203;
      const total = calm ? 1600 : 4200;
      const began = performance.now();
      let beep = 0;
      const tick = (): void => {
        const t = Math.min(1, (performance.now() - began) / total);
        // 처음에는 더디다가 뒤로 갈수록 빨리 줄고, 마지막 한 명 앞에서 잠깐 멈춘다
        const left = Math.max(1, Math.round(start * (1 - t ** 2.2)));
        n.textContent = digits(left);
        bar.style.width = `${(1 - left / start) * 100}%`;
        if (++beep % 6 === 0) sfx('move');
        if (t < 1) {
          setTimeout(tick, 50);
          return;
        }
        note.textContent = '곧 들어갑니다. 정말로 곧입니다.';
        setTimeout(() => {
          n.textContent = '0';
          bar.style.width = '100%';
          note.textContent = '접속했습니다.';
          setTimeout(() => close(undefined), 700);
        }, 1300);
      };
      setTimeout(tick, 600);
      return [el('p', 'queue-line', '내 앞에 ', n, '명'), el('span', 'bar bar-queue', bar), note];
    },
  });
}
