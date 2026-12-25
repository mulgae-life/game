/** 누른 자리에서 이만큼(px) 넘게 움직였으면 누른 것이 아니라 끈 것이다 */
const SLOP = 16;
/** 브라우저가 뒤따라 보내는 click을 같은 누름으로 보는 시간(ms) */
const ECHO = 400;

interface Press {
  on: HTMLButtonElement | null;
  x: number;
  y: number;
  /** 스틱이 떠 있는 지도에서 시작했다. 멀리 끌어도 다른 손가락이 누르는 것과 상관없다 */
  walks: boolean;
  /** 끌었거나 다른 손가락과 벌리던 중이라 누름으로 치지 않는다 */
  strayed: boolean;
}

/**
 * 손가락 둘이 함께 닿아 있으면 브라우저는 단추에 click을 보내지 않는다.
 * 스틱을 잡고 걷는 채로 단추를 누르고, 두 엄지로 번갈아 누를 수 있게 대신 보낸다.
 */
export function pressWithMany(): void {
  const down = new Map<number, Press>();
  /** 첫 손가락이 닿은 뒤로 모두 뗄 때까지 손가락이 둘 이상이었던 적이 있는지 */
  let many = false;
  let sent: { on: HTMLButtonElement; at: number } | null = null;
  const follow = (e: PointerEvent): void => {
    const p = down.get(e.pointerId);
    if (!p || Math.hypot(e.clientX - p.x, e.clientY - p.y) < SLOP) return;
    for (const q of p.walks ? [p] : down.values()) q.strayed = true;
  };
  const lift = (e: PointerEvent): void => {
    follow(e);
    const p = down.get(e.pointerId);
    down.delete(e.pointerId);
    const tapped = many && e.type === 'pointerup' && p !== undefined && !p.strayed;
    many &&= down.size > 0;
    // 그새 창이 떠서 덮였거나 사라진 단추는 누르지 않는다
    if (!tapped || !p.on?.contains(document.elementFromPoint(e.clientX, e.clientY))) return;
    sent = { on: p.on, at: e.timeStamp };
    p.on.click();
  };
  const on = { capture: true };
  window.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'mouse') return;
    // 새로 누르기 시작했으므로 이 뒤에 오는 click은 앞서 보낸 것의 메아리가 아니다
    sent = null;
    // 첫 손가락이 닿았다는 것은 앞서 닿은 손가락이 모두 떨어졌다는 뜻이다. 떼는 신호를 놓쳤어도 여기서 새로 센다
    if (e.isPrimary) {
      down.clear();
      many = false;
    }
    const at = e.target instanceof Element ? e.target : null;
    down.set(e.pointerId, { on: at?.closest('button') ?? null, x: e.clientX, y: e.clientY, walks: at?.closest('.stage-box') != null, strayed: false });
    many ||= down.size > 1;
  }, on);
  window.addEventListener('pointermove', follow, on);
  window.addEventListener('pointerup', lift, on);
  window.addEventListener('pointercancel', lift, on);
  window.addEventListener('click', (e) => {
    // 그래도 click을 보내는 브라우저에서 한 번 누른 것이 두 번이 되지 않게 한다
    if (!e.isTrusted || !sent || e.timeStamp - sent.at > ECHO || !(e.target instanceof Node) || !sent.on.contains(e.target)) return;
    sent = null;
    e.stopPropagation();
    e.preventDefault();
  }, on);
}
