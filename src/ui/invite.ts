import { button } from './dom';
import { TITLE } from './words';

const LINE = '콩이가 새해 첫 해를 삼켰다. 끝나지 않는 섣달그믐에, 어릴 적 키우던 짐승을 데리러 가는 네 이웃의 이야기. 설치 없이 바로 하는 도트 턴제 RPG.';
/** 단추가 결과를 알리고 제 이름으로 돌아오는 때(ms) */
const NOTICE = 2200;

/** 친구에게 이 게임의 주소를 보내는 단추. 보내기 창이 없는 기기에서는 주소를 복사한다 */
export function inviteButton(label: string, cls = 'btn'): HTMLButtonElement {
  // 다시 열며 붙은 표는 떼고 보낸다
  const url = new URL('.', location.href).href;
  const b = button(label, () => {
    const say = (text: string): void => {
      b.textContent = text;
      setTimeout(() => (b.textContent = label), NOTICE);
    };
    if (typeof navigator.share === 'function') {
      navigator.share({ title: TITLE, text: LINE, url }).catch((e: unknown) => {
        // 보내기 창을 그냥 닫은 것은 잘못이 아니다
        if (!(e instanceof DOMException && e.name === 'AbortError')) say('보내지 못했다');
      });
    } else if (navigator.clipboard) navigator.clipboard.writeText(`${LINE} ${url}`).then(() => say('주소를 복사했다'), () => say('복사가 막혀 있다'));
    else say('복사가 막혀 있다');
  }, cls);
  b.setAttribute('aria-live', 'polite');
  return b;
}
