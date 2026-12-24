import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { defineConfig } from 'vite';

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

export default defineConfig(({ command }) => {
  const marks = command === 'build' ? stamps() : {};
  // 게임이 부르는 주소와 글자까지 같아야 두 번 받지 않는다
  const href = (file: string): string => `./assets/${file}${marks[file] ? `?v=${marks[file]}` : ''}`;
  return {
    // GitHub Pages는 /<레포 이름>/ 아래에서 열리므로 상대 경로로 묶는다
    base: './',
    define: { __STAMPS__: JSON.stringify(marks) },
    // 컨테이너 쿼리를 쓰므로 그것을 아는 브라우저부터 지원한다
    build: {
      target: ['safari16', 'chrome111', 'firefox115'],
      chunkSizeWarningLimit: 2000,
      // 엔진은 좀처럼 바뀌지 않으므로 따로 묶어, 새 판을 올려도 다시 받지 않게 한다
      rolldownOptions: { output: { codeSplitting: { groups: [{ name: 'phaser', test: /node_modules[\\/]phaser/ }] } } },
    },
    plugins: [{ name: 'preload-title', transformIndexHtml: () => TITLE.map((n) => ({ tag: 'link', injectTo: 'head' as const, attrs: { rel: 'preload', as: 'image', href: href(`${n}.png`) } })) }],
  };
});
