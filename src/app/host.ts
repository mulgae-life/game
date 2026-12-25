import type { Sound } from '../audio/Sound';
import type { Run } from '../core/run';
import type { Settings } from '../settings';
import type { Shell } from '../ui/Shell';
import type { Stage } from '../view/Stage';
import type { Story } from './Story';

/** 지도, 전투, 결말의 흐름이 함께 쓰는 것 */
export interface Host {
  readonly shell: Shell;
  readonly stage: Stage;
  readonly sound: Sound;
  readonly settings: Settings;
  readonly story: Story;
  /** 지금 하는 판 */
  readonly run: Run;
  /** 화면의 숫자와 글을 지금 상태에 맞춘다 */
  refresh(): void;
  /** 저장했는지를 돌려준다 */
  save(): boolean;
}

export const anyOf = <T>(list: readonly T[]): T => list[Math.floor(Math.random() * list.length)]!;
