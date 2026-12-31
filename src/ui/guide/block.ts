import type { Run } from '../../core/run';
import type { ClassId, MobId, Rarity, RegionId } from '../../core/types';
import { isLate } from '../../data/classes';
import { SKILLS, type SkillDef } from '../../data/skills';
import type { Mark } from '../Minimap';
import type { Note } from '../skillText';
import { percent } from '../words';

export { percent };

// 설명서 한 쪽을 이루는 덩이. 무엇을 적을지만 정한다. 화면에 그리는 일은 draw.ts가 맡는다

/** 항목 앞에 붙는 그림 */
export type Pic =
  | { icon: string }
  | { faces: readonly ClassId[] }
  | { mob: MobId; known: boolean }
  /** 사냥터와 마을에 놓인 것 */
  | { thing: string }
  | { npc: string }
  /** 작은 지도에 찍는 점 */
  | { mark: Mark };

export interface Entry {
  pic: Pic;
  name: string;
  /** 이름 옆에 작게 붙는 말 */
  tag?: string;
  notes: Note[];
}

export type Block =
  | { kind: 'say'; text: string }
  | { kind: 'head'; text: string; note?: string }
  | { kind: 'list'; of: Entry[] }
  | { kind: 'terms'; of: [string, string][] }
  | { kind: 'table'; head: string[]; rows: string[][]; rarity?: Rarity[] }
  /** 싸움터에 두 줄씩 선 모습 */
  | { kind: 'ranks'; ours: [back: ClassId[], front: ClassId[]]; foes: [front: MobId, back: MobId] }
  /** 직업이 승급하며 갈아입는 옷. late면 새해의 승급에서 입는 것까지 */
  | { kind: 'dress'; cls: ClassId; late: boolean }
  /** 지도와 그 풀이. 넓은 화면에서는 나란히 놓인다. world는 사냥터를 고르는 큰 지도, here는 지금 있는 곳 */
  | { kind: 'map'; of: 'world' | 'here'; beside: Block[] }
  /** 몹을 나란히 세우고 아래에 text를 적는다. 누르면 to 쪽을 편다 */
  | { kind: 'crowd'; mobs: { id: MobId; known: boolean }[]; to: string; text: string }
  | { kind: 'link'; text: string; label: string; href: string };

/** 누가 어디서 펼쳤는지 */
export interface Reader {
  /** 첫 화면에서 펼치면 마지막에 하던 판이다. 그것도 없으면 null */
  run: Run | null;
  /** 판 안에서 펼쳤는지. 첫 화면에서는 지금 있는 곳이 없다 */
  inside: boolean;
  mouse: boolean;
  /** 큰 지도에서 고른 사냥터 */
  region: RegionId;
}

export interface Leaf {
  id: string;
  name: string;
  /** 다른 쪽에 딸린 쪽. 단추를 따로 내놓지 않고, 펴 있는 동안 그 쪽의 단추가 눌려 있다 */
  under?: string;
  /** 아직 모르는 쪽이면 null */
  fill(r: Reader): Block[] | null;
}
export interface Chapter {
  id: string;
  name: string;
  leaves: Leaf[];
  /** 처음 펼 때 먼저 보일 쪽 */
  home?(r: Reader): string;
}

/** 결말을 본 사람인지. 새해의 승급은 이 사람에게만 적는다 */
export const dawned = ({ run }: Reader): boolean => (run?.loop ?? 0) > 0;
/** 읽는 사람에게 알릴 기술 */
export const skillsFor = (r: Reader): SkillDef[] => Object.values(SKILLS).filter((s) => dawned(r) || !isLate(s.id));

export const say = (text: string): Block => ({ kind: 'say', text });
export const head = (text: string, note?: string): Block => ({ kind: 'head', text, note });
/** 늘거나 준 몫. 1.12는 12% 늘어난 것이다 */
export const change = (rate: number): string => `${rate < 1 ? '-' : '+'}${percent(Math.abs(rate - 1))}`;
