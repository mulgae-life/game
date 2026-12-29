/** 브라우저 저장소에 읽고 쓰는 바닥 함수 */

/** 아이폰과 아이패드의 브라우저는 7일 동안 열지 않은 주소의 저장을 지울 수 있다. 홈 화면에 추가해 연 것은 지우지 않는다 */
export const fleeting = (): boolean => 'standalone' in navigator && navigator.standalone === false;

/** 저장을 보통 브라우저와 따로 두는 앱 안 브라우저의 이름표와 이름. 되는 기능으로는 가려낼 수 없다 */
const IN_APP: Record<string, string> = { KAKAOTALK: '카카오톡', 'NAVER(inapp': '네이버 앱', DaumApps: '다음 앱', Instagram: '인스타그램', FB_IAB: '페이스북', 'Line/': '라인' };
export const inApp = (): string | null => Object.entries(IN_APP).find(([mark]) => navigator.userAgent.includes(mark))?.[1] ?? null;

function parse(text: string): unknown {
  try {
    return JSON.parse(text) as unknown;
  } catch (e) {
    if (e instanceof SyntaxError) return null;
    throw e;
  }
}

/** 앱 안 브라우저 가운데는 저장소를 꺼 두어 null인 것도 있다 */
function store(): Storage {
  const s = window.localStorage as Storage | null;
  if (!s) throw new DOMException('저장소가 꺼져 있습니다', 'NotSupportedError');
  return s;
}

/** 브라우저가 저장소를 막아 두면 접근만으로도 예외가 난다. 그때는 저장 없이 계속하도록 false를 돌려준다 */
export function write(key: string, value: unknown): boolean {
  try {
    if (value === null) store().removeItem(key);
    else store().setItem(key, JSON.stringify(value));
    return true;
  } catch (e) {
    if (!(e instanceof DOMException)) throw e;
    console.warn('저장하지 못했습니다', e.name);
    return false;
  }
}

/** 적힌 글을 그대로 읽는다 */
export function readText(key: string): string | null {
  try {
    return store().getItem(key);
  } catch (e) {
    if (!(e instanceof DOMException)) throw e;
    console.warn('저장된 것을 읽지 못했습니다', e.name);
    return null;
  }
}

export function read(key: string): unknown {
  const text = readText(key);
  return text === null ? null : parse(text);
}
