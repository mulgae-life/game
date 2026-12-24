import { defineConfig } from 'vite';

export default defineConfig({
  // GitHub Pages는 /<레포 이름>/ 아래에서 열리므로 상대 경로로 묶는다
  base: './',
  // 컨테이너 쿼리를 쓰므로 그것을 아는 브라우저부터 지원한다
  build: { target: ['safari16', 'chrome111', 'firefox115'], chunkSizeWarningLimit: 2000 },
});
