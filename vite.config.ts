import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { defineConfig, type Plugin } from 'vite';

/** 첫 화면의 그림. 본문이 실행되기 전부터 받게 해서 로고가 늦게 뜨지 않게 한다 */
const TITLE = ['title_logo', 'title_sky', 'title_far', 'title_mid', 'title_near'];

/** 그림과 소리마다 내용에서 뽑은 짧은 표. 새 판을 올린 직후 브라우저에 남은 옛 그림을 쓰지 않게 주소에 붙인다 */
function stamps(): Record<string, string> {
  const dir = 'public/assets';
  const files = readdirSync(dir, { recursive: true, withFileTypes: true }).filter((f) => f.isFile());
  return Object.fromEntries(files.map((f) => {
    const path = join(f.parentPath, f.name);
    return [path.slice(dir.length + 1).replaceAll('\\', '/'), createHash('sha256').update(readFileSync(path)).digest('hex').slice(0, 8)];
  }));
}

/**
 * 엔진에 섞인 영상 재생 보충 코드. 우리는 영상을 쓰지 않는데, 이 코드만 이용 조건(GPL-3.0)이 엔진(MIT)과 달라 배포본에서 뺀다.
 * 엔진을 올려 자리가 바뀌면 그냥 넘어가지 않고 배포본 만들기를 멈춘다.
 */
const trimEngine: Plugin = {
  name: 'trim-engine',
  apply: 'build',
  transform(code, id) {
    if (!/phaser\.esm\.js$/.test(id)) return null;
    return { code: code.replace(/\/\/ +From https:\/\/github\.com\/ThaUnknown\/rvfc-polyfill[\s\S]*?(?=\n\/\*{3}\/ \},)/, ''), map: null };
  },
  generateBundle(_, bundle) {
    if (Object.values(bundle).some((f) => f.type === 'chunk' && f.code.includes('rvfcpolyfill'))) throw new Error('엔진에서 영상 재생 보충 코드를 빼지 못했습니다. vite.config.ts의 trimEngine을 새 엔진에 맞춥니다');
  },
};

/** 언제 올린 무슨 판인지. 설정 창 맨 아래에 나온다 */
function edition(): string {
  const day = new Intl.DateTimeFormat('ko-KR', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Seoul' }).format(new Date());
  return [day, process.env.GITHUB_SHA?.slice(0, 7)].filter(Boolean).join(', ');
}

export default defineConfig(({ command }) => {
  const marks = command === 'build' ? stamps() : {};
  // 게임이 부르는 주소와 글자까지 같아야 두 번 받지 않는다
  const href = (file: string): string => `./assets/${file}${marks[file] ? `?v=${marks[file]}` : ''}`;
  return {
    // GitHub Pages는 /<레포 이름>/ 아래에서 열리므로 상대 경로로 묶는다
    base: './',
    define: { __STAMPS__: JSON.stringify(marks), __EDITION__: JSON.stringify(command === 'build' ? edition() : '만드는 중') },
    // 컨테이너 쿼리를 쓰므로 그것을 아는 브라우저부터 지원한다
    build: {
      target: ['safari16', 'chrome111', 'firefox115'],
      chunkSizeWarningLimit: 2000,
      // 엔진은 좀처럼 바뀌지 않으므로 따로 묶어, 새 판을 올려도 다시 받지 않게 한다
      rolldownOptions: { output: { codeSplitting: { groups: [{ name: 'phaser', test: /node_modules[\\/]phaser/ }] } } },
    },
    plugins: [trimEngine, { name: 'preload-title', transformIndexHtml: () => TITLE.map((n) => ({ tag: 'link', injectTo: 'head' as const, attrs: { rel: 'preload', as: 'image', href: href(`${n}.png`) } })) }],
  };
});
