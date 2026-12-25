interface Hooks {
  /** 뒤로 가기로 닫을 것이 있으면 닫는다 */
  undo(): boolean;
  /** 한 번 더 누르면 나간다고 이 시간(ms) 동안 알린다 */
  warn(ms: number): void;
}

/** 이 시간(ms) 안에 또 누르면 나간다 */
const AGAIN = 2500;
/** 끼워 둔 자리에 붙이는 표 */
const HERE = 'in-game';

/**
 * 뒤로 가기 단추나 가장자리를 쓸어 넘기는 동작으로 게임이 바로 닫히지 않게 한다.
 * 방문 기록에 자리를 하나 끼워 두고, 그 자리에서 물러나면 알린 뒤 다시 돌아온다.
 */
export function guardBack(on: Hooks): void {
  let timer = 0;
  // 사람이 누르기 전에 끼운 자리는 브라우저가 건너뛴다. 돌아온 자리는 건너뛰지 않으므로 다시 끼우지 않고 앞으로 간다
  const arm = (): void => {
    clearTimeout(timer);
    if (history.state !== HERE) history.pushState(HERE, '');
  };
  window.addEventListener('pointerup', arm);
  window.addEventListener('keydown', arm);
  window.addEventListener('popstate', () => {
    if (history.state === HERE) return;
    clearTimeout(timer);
    if (on.undo()) return history.forward();
    on.warn(AGAIN);
    timer = window.setTimeout(() => history.forward(), AGAIN);
  });
}
