/** 브라우저 저장소에 읽고 쓰는 바닥 함수 */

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

export function read(key: string): unknown {
  try {
    const text = store().getItem(key);
    return text === null ? null : parse(text);
  } catch (e) {
    if (!(e instanceof DOMException)) throw e;
    console.warn('저장된 것을 읽지 못했습니다', e.name);
    return null;
  }
}
