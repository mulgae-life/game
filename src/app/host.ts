import type { Sound } from '../audio/Sound';
import type { Run } from '../core/run';
import type { BossId, RegionId } from '../core/types';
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
  /** 이 사냥터들과 따로 불러온 왕(cast)을 그릴 그림이 올 때까지 기다린다 */
  prepare(regions: readonly RegionId[], cast?: readonly BossId[]): Promise<void>;
  /** 지금 있는 곳을 그릴 그림이 모두 올 때까지 기다린다 */
  settleIn(): Promise<void>;
  /** 지금 자리를 화면에 펼친다 */
  show(): void;
  /** 설명서를 편다. at은 곧장 펼 쪽이다 */
  guide(at?: string): Promise<void>;
  /** 싸울 때 동료의 명령도 직접 고를지를 바꾼다 */
  lead(on: boolean): void;
  /** 싸우는 동안의 설정 창을 연다 */
  tune(): Promise<void>;
}

export const anyOf = <T>(list: readonly T[]): T => list[Math.floor(Math.random() * list.length)]!;
