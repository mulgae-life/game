/** 글 속의 {이름}을 자료의 수로, {이름%}를 백분율로 바꾼다. 수치를 고쳐도 설명이 따라오게 한다 */
export const fill = (text: string, from: object): string =>
  Object.entries(from).reduce((t, [k, v]) => (typeof v === 'number' ? t.replaceAll(`{${k}%}`, `${Math.round(v * 100)}%`).replaceAll(`{${k}}`, String(v)) : t), text);
