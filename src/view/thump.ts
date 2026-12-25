/** 떨림의 길이(ms). 가볍게 톡 치는 정도에서 묵직하게 울리는 정도까지 */
const LEAST = 10;
const MOST = 45;

/** 휴대폰을 짧게 떨게 한다. 길이는 화면이 흔들리는 세기를 따른다. 떨지 못하는 기기에서는 아무 일도 없다 */
export function thump(strength: number): void {
  navigator.vibrate?.(Math.round(Math.min(MOST, Math.max(LEAST, strength * 2600))));
}
