import { mkdirSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

/** 서버를 켤 때 한 번 읽는 설정 */
export interface Config {
  port: number;
  /** 저장과 백업을 두는 폴더. 레포가 공개라 레포 밖에 둔다 */
  home: string;
  /** 말을 걸 수 있는 화면의 출처 */
  origins: readonly string[];
  /** 저장한 것을 모두 합쳐 이만큼(바이트)을 넘으면 새 계정을 받지 않는다 */
  room: number;
}

const DEFAULTS = { port: '5400', home: join(homedir(), '.local/share/geumsu/data'), origins: 'https://mulgae-life.github.io', room: String(2 * 1024 ** 3) };

function whole(name: string, text: string, min: number, max: number): number {
  const n = Number(text);
  if (!Number.isInteger(n) || n < min || n > max) throw new Error(`${name}은 ${min}부터 ${max}까지의 정수여야 합니다: ${text}`);
  return n;
}

function origin(text: string): string {
  if (!URL.canParse(text) || new URL(text).origin !== text) throw new Error(`GAME_ORIGINS에는 https://주소 꼴만 적습니다: ${text}`);
  return text;
}

/** 환경 변수를 살펴 설정을 만든다. 잘못 적은 것이 있으면 기본값으로 넘어가지 않고 멈춘다 */
export function readConfig(env: Record<string, string | undefined>): Config {
  const config = {
    port: whole('GAME_PORT', env.GAME_PORT ?? DEFAULTS.port, 1, 65_535),
    home: env.GAME_HOME ?? DEFAULTS.home,
    origins: (env.GAME_ORIGINS ?? DEFAULTS.origins).split(',').map((x) => origin(x.trim())),
    room: whole('GAME_ROOM', env.GAME_ROOM ?? DEFAULTS.room, 1024 ** 2, 1024 ** 4),
  };
  // 저장본과 비밀번호의 셈값이 들어가므로 나만 읽는다
  mkdirSync(config.home, { recursive: true, mode: 0o700 });
  return config;
}
