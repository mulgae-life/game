import type { BossId, Dens, DenId, FloorId, ItemId, MobSkillId, RingId, SpiritId, StanceId, StoryRegion } from '../../core/types';
import type { CharmDef } from '../gear';
import type { RuleDef } from '../kings';
import type { Bane, Gait, Strike } from '../mobs';
import type { MobSkillDef } from '../skills';
import type { Step } from '../story/step';
import type { Trait } from '../traits';

// 곁 사냥터 하나를 적는 틀. 몹, 기술, 왕, 노리개, 도감의 말, 장면이 한곳에 모인다

/** 몹의 몫. 레벨마다 정해진 체력과 공격(curve.ts)에 곱하고, 경험치에도 곱한다 */
export const ROLES = {
  /** 보통 */
  plain: { hp: 1, atk: 1, exp: 1 },
  /** 앞에서 버틴다 */
  stout: { hp: 1.2, atk: 0.9, exp: 1.1 },
  /** 느리고 무겁다 */
  heavy: { hp: 1.3, atk: 1.15, exp: 1.2 },
  /** 빠르고 여리다 */
  swift: { hp: 0.75, atk: 0.95, exp: 0.9 },
  /** 뒷줄에서 친다 */
  back: { hp: 0.72, atk: 0.9, exp: 1 },
  /** 떼로 나온다 */
  throng: { hp: 0.6, atk: 0.62, exp: 0.6 },
  /** 다 자라지 않았다 */
  larva: { hp: 0.55, atk: 0.4, exp: 0.5 },
} satisfies Record<string, { hp: number; atk: number; exp: number }>;
export type RoleId = keyof typeof ROLES;

export interface BeastDef {
  name: string;
  level: number;
  role: RoleId;
  def?: number;
  spd: number;
  evade?: number;
  row: 0 | 1;
  stances: Partial<Record<StanceId, number>>;
  skills?: Partial<Record<MobSkillId, number>>;
  /** 한 턴 기를 모았다가 쓰는 큰 기술과 그 확률과, 모으는 동안 머리 위에 띄우는 말 */
  windup?: { skill: MobSkillId; chance: number; hint?: string };
  /** 스스로 움직이지 않는 것 */
  still?: true;
  /** 체력이 이 비율보다 낮으면 달아나려 한다 */
  coward?: number;
  /** 얼굴을 가려 무엇을 하려는지 보이지 않는다 */
  faceless?: true;
  /** 몸의 아래쪽이 물에 잠겨 그림자가 지지 않는다 */
  sunk?: true;
  /** 지워지는 중이라 쓰러지면 네모난 조각으로 흩어진다 */
  erased?: true;
  /** 기계라 중독, 겁먹음, 홀림이 듣지 않는다 */
  numb?: true;
  /** 걸음새와 기본 공격의 모양. 적지 않으면 두 발로 걷고 할퀸다 */
  gait?: Gait;
  strike?: Strike;
  trait?: Trait;
  bane?: Bane[];
  drop?: Partial<Record<ItemId | 'acorn', number>>;
  /** 도감의 말. 앞은 생김새, 뒤는 싸울 때 알아 두면 좋은 것 */
  lore: [string, string];
}

/** 사냥터의 끝에 있는 왕. hp와 atk는 같은 레벨의 몹에 견준 배율이다 */
export interface KingDef extends Omit<BeastDef, 'role' | 'row' | 'windup' | 'still'> {
  /** 나타날 때 이름 아래에 적는 말 */
  title: string;
  hp: number;
  atk: number;
  exp: number;
  /** 부하가 서 있는 동안 덜 다치는 몫 */
  cover?: number;
  /** 곁에 선 것 하나마다 턴이 끝날 때 아무는 몫 */
  feeds?: number;
  /** 곁의 것이 쓰러질 때마다 더 아프게 때리는 몫 */
  mourns?: number;
  /** 가까이서 친 사람에게 되돌려 주는 몫. 모습마다 다르다 */
  pricks?: number[];
  rule: RuleDef;
  /** 처음 만났을 때와 처음 이겼을 때의 장면 */
  before: Step[];
  after: Step[];
}

/** 그림이 뒤쪽 칸을 덮는 크기. [좌우, 위] */
export type Shade = [number, number];

/** 지도의 생김새. 들, 굴, 디딤으로 이어진 섬, 물을 댄 논, 빈터를 오솔길로 이은 숲 */
export type ShapeId = 'open' | 'cave' | 'isle' | 'paddy' | 'wood';

export interface DenProp {
  /** 땅에 흩어 놓을 때 섞이는 몫. 없으면 1 */
  count?: number;
  shade?: Shade;
  /** 물 위에만 놓는다. 물 한 칸마다 놓일 확률 */
  wet?: number;
  /** 움직이는 것. 그림 이름 뒤에 붙는 번호의 차례와 빠르기, 한 바퀴 돈 뒤 쉬는 시간(ms) */
  moves?: { order: number[]; fps: number; rest?: number };
  /** 불빛이 나는 높이. 발밑에서 잰 도트 수 */
  light?: { up: number };
}

/** 게시판에 붙는 부탁. 이곳의 몹을 정한 수만큼 잡아 준다 */
export interface Plea<D extends DenId = DenId> {
  title: string;
  who: string;
  day: string;
  text: string;
  mob: Dens[D]['mob'];
  n: number;
  reward: { coins: number; items?: Partial<Record<ItemId, number>> };
  thanks: string;
}

export interface DenDef<D extends DenId = DenId> {
  name: string;
  /** 딸려 있는 큰 사냥터. 그곳의 주인을 이기면 열린다 */
  land: StoryRegion;
  /** 처음 생기는 바퀴. 적으면 주인을 이기지 않아도 그 바퀴부터 열려 있고, 몹의 레벨과 장비도 그 바퀴를 처음으로 친다 */
  since?: number;
  /** 이 주인이나 왕을 한 번이라도 이겨야 생긴다. since와 함께 적으면 둘 다 채워야 한다 */
  after?: BossId;
  /** 땅의 둘레가 아니라 따로 묶어 보이는 곳 */
  ring?: RingId;
  /** 여기서 흐르는 곡. 적지 않으면 딸린 큰 사냥터의 곡이다 */
  song?: StoryRegion;
  /** 호랑이굴에만 있는 곳이 처음 나오는 굴의 층. 적으면 지도에서는 들어갈 수 없다 */
  deep?: number;
  /** 굴의 방마다 꼭 하나 두는 소품. 굴에만 있는 사냥터에만 적는다 */
  sign?: string;
  /** 팻말에 적힌 권장 레벨 */
  advise: number;
  /** 처음 들어섰을 때의 장면 */
  enter: Step[];
  shape: ShapeId;
  props: Record<string, DenProp>;
  /** 왕의 자리. back은 왕이 그 자리에서 몇 칸 앞에 서는지 */
  seat: { shade: Shade; back: number };
  scatter: number;
  floor: { w: number; h: number; count: number; chests: number; groups: Dens[D]['mob'][][] };
  mobs: Record<Dens[D]['mob'], BeastDef>;
  king: Dens[D]['king'];
  lord: KingDef;
  skills: Record<Dens[D]['skill'], MobSkillDef>;
  /** 왕이 주는 노리개와 그 효과 */
  charm?: Dens[D]['charm'];
  gift?: Omit<CharmDef, 'id' | 'icon'>;
  /** 노리개 대신 나눠 주는 기운 */
  spirit?: SpiritId;
  /** 호랑이굴에만 있는 곳에는 부탁이 없다 */
  plea?: Plea<D>;
}

/** 곁 사냥터는 한 층이다 */
export const denFloor = (id: DenId): FloorId => `${id}1`;
