import { defineConfig } from 'vitest/config';

// 싸움을 통째로 돌리는 시험이 있어, 배포 기계가 느릴 때 기본 5초에 걸려 멈추지 않게 넉넉히 둔다
export default defineConfig({ test: { include: ['tests/**/*.test.ts'], testTimeout: 60_000 } });
