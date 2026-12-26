/** 글 속의 {이름}을 자료의 수로, {이름%}를 백분율로 바꾼다. 묶음 속의 수는 {묶음.이름}으로 적는다. 수치를 고쳐도 설명이 따라오게 한다 */
export const fill = (text: string, from: object, path = ''): string =>
  Object.entries(from).reduce((t: string, [k, v]) => {
    if (typeof v === 'number') return t.replaceAll(`{${path}${k}%}`, `${Math.round(v * 100)}%`).replaceAll(`{${path}${k}}`, String(v));
    return v && typeof v === 'object' ? fill(t, v, `${path}${k}.`) : t;
  }, text);
