/** 손을 대지 않은 채 이만큼(ms) 지나면 화면이 꺼지게 둔다 */
const REST = 4 * 60_000;

/** 글을 읽거나 명령을 고르는 동안 화면이 저절로 꺼지지 않게 한다. 오래 내려놓으면 놓아주어 배터리를 아낀다 */
export function stayAwake(): void {
  if (!('wakeLock' in navigator)) return;
  let lock: WakeLockSentinel | null = null;
  let timer = 0;
  /** 청하는 중이거나 거절당해 더 청하지 않는 동안 */
  let hush = false;
  const hold = async (): Promise<void> => {
    clearTimeout(timer);
    timer = window.setTimeout(() => void lock?.release(), REST);
    if (lock || hush || document.hidden) return;
    hush = true;
    try {
      lock = await navigator.wakeLock.request('screen');
      lock.addEventListener('release', () => (lock = null));
      hush = false;
    } catch (e) {
      // 배터리가 적으면 브라우저가 거절한다. 앱을 내렸다 올 때까지 다시 청하지 않는다
      if (!(e instanceof DOMException)) throw e;
      console.warn('화면을 켜 두지 못합니다', e.name);
    }
  };
  document.addEventListener('visibilitychange', () => (hush = false));
  window.addEventListener('pointerdown', () => void hold());
  window.addEventListener('keydown', () => void hold());
}
