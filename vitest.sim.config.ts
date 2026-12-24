import { defineConfig } from 'vitest/config';

// 난이도 측정용. 시간이 걸리므로 일반 테스트와 나눈다
export default defineConfig({ test: { include: ['tests/**/*.sim.ts'], testTimeout: 120_000, disableConsoleIntercept: true } });
