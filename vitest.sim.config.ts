import { defineConfig } from 'vitest/config';

// 난이도 측정용. 시간이 걸리므로 일반 테스트와 나누고 제한 시간을 두지 않는다
export default defineConfig({ test: { include: ['tests/**/*.sim.ts'], testTimeout: 0, disableConsoleIntercept: true } });
