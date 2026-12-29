import { defineConfig } from 'vite';

// 서버를 한 파일로 묶는다. 게임의 규칙(src)과 같은 문법과 불러오기를 쓰려고 게임과 같은 도구로 묶는다
export default defineConfig({
  publicDir: false,
  build: { ssr: 'server/main.ts', outDir: 'dist-server', target: 'node26', emptyOutDir: true },
});
