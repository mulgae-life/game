import { leader } from '../core/run';
import type { Speaker } from '../data/story/step';
import type { Host } from './host';

/** 함께 세는 수. 아무도 세지 않는 수에는 저마다 외친다 */
const FROM = 10;
const WORDS = ['', '하나', '둘', '셋', '넷', '다섯', '여섯', '일곱', '여덟', '아홉', '열'];
/** 이 수부터 음악이 잦아들고 등불이 꺼진다 */
const FADING = 5;
/** 이 수부터는 북도 울리지 않는다 */
const HUSHED = 3;
/** 혼자 나서서 세는 사람 */
const LOUD: Partial<Record<number, Speaker>> = { 10: 'mage', 7: 'dokkaebi', 6: 'dokkaebi', 5: 'warrior', 4: 'warrior' };

const wait = (ms: number): Promise<void> => new Promise((ok) => setTimeout(ok, ms));

/** 자정을 함께 센다. 누르지 않아도 1초에 하나씩 내려가고, 하나에서 캄캄해진다 */
export async function countdown({ run, shell, stage, sound }: Host, quick: boolean): Promise<void> {
  for (let n = quick ? HUSHED : FROM; n > 0; n--) {
    const start = performance.now();
    shell.numeral.stamp(n);
    if (n === FADING) sound.music(null, FADING - 0.6);
    if (n <= FADING) stage.field.dim((FADING + 1 - n) / FADING);
    if (n === 1) {
      sound.play('wind', { volume: 0.6 });
      await wait(700);
      await shell.cover(true, quick ? 0 : 700);
      shell.numeral.hide();
      return;
    }
    if (n > HUSHED) sound.play('momentum', { rate: 0.8 + (FROM - n) * 0.02 });
    const loud = LOUD[n];
    if (loud) stage.field.shoutOut(loud === leader(run).cls ? 'me' : loud, `${WORDS[n]}!`);
    if (n === 3) stage.field.hop('gumiho');
    if (n === 2) stage.field.shoutOut('gumiho', '……천 일째다.', 1200);
    else stage.field.chorus(`${WORDS[n]}${n > HUSHED ? '!' : '……'}`, n > HUSHED ? 4 : 2);
    await wait(Math.max(0, 1000 - (performance.now() - start)));
  }
}
