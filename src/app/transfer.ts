import type { Run } from '../core/run';
import { NICK_MAX } from '../data/nicks';
import { SAVE_MAX } from '../net';
import { revive } from './storage';

// 저장은 브라우저마다 따로라, 판을 글로 바꿔 다른 기기로 옮긴다

/** 맨 앞의 표시. z는 줄인 것, p는 줄이지 못하는 옛 브라우저에서 만든 것 */
const HEAD = { zip: 'SJz1', plain: 'SJp1' } as const;

/** 글을 줄이고 풀 수 있는 브라우저인지. 만드는 함수는 있어도 이 꼴을 모르는 것이 있어 열어 본다 */
export function canZip(): boolean {
  if (typeof CompressionStream !== 'function') return false;
  try {
    return Boolean(new CompressionStream('deflate-raw')) && Boolean(new DecompressionStream('deflate-raw'));
  } catch (e) {
    if (e instanceof TypeError) return false;
    throw e;
  }
}

async function pass(bytes: Uint8Array<ArrayBuffer>, through: CompressionStream | DecompressionStream): Promise<Uint8Array<ArrayBuffer>> {
  return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(through)).arrayBuffer());
}

function toText(bytes: Uint8Array): string {
  let s = '';
  for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '');
}
const toBytes = (text: string): Uint8Array<ArrayBuffer> => Uint8Array.from(atob(text.replaceAll('-', '+').replaceAll('_', '/')), (c) => c.charCodeAt(0));

/** 저장된 글을 메신저로 보낼 수 있는 한 줄 글로 바꾼다 */
export async function packText(text: string): Promise<string> {
  return canZip() ? HEAD.zip + toText(await pass(new TextEncoder().encode(text), new CompressionStream('deflate-raw'))) : packNow(text);
}
/** 줄이지 않고 바로 바꾼다. 화면이 가려지는 순간에는 줄이는 것을 기다릴 수 없다 */
export const packNow = (text: string): string => HEAD.plain + toText(new TextEncoder().encode(text));
export const packRun = (run: Run): Promise<string> => packText(JSON.stringify(run));

/** 옮기기 글을 판으로 되돌린다. 글자가 빠졌거나 옮기기 글이 아니면 null */
export async function unpackRun(raw: string): Promise<Run | null> {
  // 메신저가 줄을 나누거나, 보낸 사람과 따옴표를 붙이기도 한다
  const text = /SJ[zp]1[\w-]+/.exec(raw.replace(/[\s\u200b-\u200d\ufeff]+/g, ''))?.[0] ?? '';
  const zipped = text.startsWith(HEAD.zip);
  if (text.length > SAVE_MAX || text === '') return null;
  if (zipped && !canZip()) throw new Error('이 브라우저는 줄인 글을 풀지 못합니다');
  try {
    const bytes = toBytes(text.slice(HEAD.zip.length));
    const run = revive(JSON.parse(new TextDecoder().decode(zipped ? await pass(bytes, new DecompressionStream('deflate-raw')) : bytes)));
    return run?.party.every((h) => [...h.name].length <= NICK_MAX) ? run : null;
  } catch (e) {
    // 잘린 글은 푸는 곳에 따라 다른 오류가 난다
    if (e instanceof DOMException || e instanceof TypeError || e instanceof SyntaxError) return null;
    throw e;
  }
}
