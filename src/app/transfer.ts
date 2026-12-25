import type { Run } from '../core/run';
import { NICK_MAX } from '../data/nicks';
import { isRun, rename } from './storage';

// 저장은 브라우저마다 따로라, 판을 글로 바꿔 다른 기기로 옮긴다

/** 맨 앞의 표시. z는 줄인 것, p는 줄이지 못하는 옛 브라우저에서 만든 것 */
const HEAD = { zip: 'SJz1', plain: 'SJp1' } as const;
/** 이보다 길면 옮기기 글이 아니다. 보통은 4천 자 안쪽이다 */
const MAX = 60_000;

const canZip = (): boolean => typeof CompressionStream === 'function';

async function pass(bytes: Uint8Array<ArrayBuffer>, through: CompressionStream | DecompressionStream): Promise<Uint8Array<ArrayBuffer>> {
  return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(through)).arrayBuffer());
}

function toText(bytes: Uint8Array): string {
  let s = '';
  for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '');
}
const toBytes = (text: string): Uint8Array<ArrayBuffer> => Uint8Array.from(atob(text.replaceAll('-', '+').replaceAll('_', '/')), (c) => c.charCodeAt(0));

/** 판을 메신저로 보낼 수 있는 한 줄 글로 바꾼다 */
export async function packRun(run: Run): Promise<string> {
  const bytes = new TextEncoder().encode(JSON.stringify(run));
  return canZip() ? HEAD.zip + toText(await pass(bytes, new CompressionStream('deflate-raw'))) : HEAD.plain + toText(bytes);
}

/** 옮기기 글을 판으로 되돌린다. 글자가 빠졌거나 옮기기 글이 아니면 null */
export async function unpackRun(raw: string): Promise<Run | null> {
  // 메신저가 줄을 나누거나, 보낸 사람과 따옴표를 붙이기도 한다
  const text = /SJ[zp]1[\w-]+/.exec(raw.replace(/[\s\u200b-\u200d\ufeff]+/g, ''))?.[0] ?? '';
  const zipped = text.startsWith(HEAD.zip);
  if (text.length > MAX || text === '') return null;
  if (zipped && !canZip()) throw new Error('이 브라우저는 줄인 글을 풀지 못합니다');
  try {
    const bytes = toBytes(text.slice(HEAD.zip.length));
    const run = JSON.parse(new TextDecoder().decode(zipped ? await pass(bytes, new DecompressionStream('deflate-raw')) : bytes)) as unknown;
    return isRun(run) && run.party.every((h) => [...h.name].length <= NICK_MAX) ? rename(run) : null;
  } catch (e) {
    // 잘린 글은 푸는 곳에 따라 다른 오류가 난다
    if (e instanceof DOMException || e instanceof TypeError || e instanceof SyntaxError) return null;
    throw e;
  }
}
