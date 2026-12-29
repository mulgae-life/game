import type { CharmId, DenId, Dens, KingId, MobId, RingId } from '../../core/types';
import { curveAt } from '../curve';
import type { CharmDef } from '../gear';
import type { MobDef } from '../mobs';
import type { MobSkillDef } from '../skills';
import { TRAITS } from '../traits';
import { ROLES, type BeastDef, type DenDef, type DenProp, type KingDef } from './def';
import { BARN } from './barn';
import { DEEP } from './deep';
import { HAUNT } from './haunt';
import { MEADOW } from './meadow';
import { PASS } from './pass';
import { SWAMP } from './swamp';
import { UPDATE } from './update';
import { VALE } from './vale';
import { ZODIAC } from './zodiac';
import { ZODIAC2 } from './zodiac2';
import { ZODIAC3 } from './zodiac3';

export type { BeastDef, DenDef, DenProp, KingDef, Shade, ShapeId } from './def';
export { denFloor } from './def';

/**
 * 이야기 밖의 사냥터 모두. 층의 번호가 이 차례대로 매겨지고 저장본에 그 번호가 남는다.
 * 새 사냥터는 언제나 맨 뒤에 붙인다.
 */
export const DENS: { [D in DenId]: DenDef<D> } = { ...MEADOW, ...BARN, ...VALE, ...PASS, ...HAUNT, ...SWAMP, ...UPDATE, ...DEEP, ...ZODIAC, ...ZODIAC2, ...ZODIAC3 };
export const denOf = (id: DenId): DenDef => DENS[id] as DenDef;
export const ALL_DENS = Object.keys(DENS) as DenId[];
/** 지도에서 들어가는 곁 사냥터 */
export const DEN_IDS = ALL_DENS.filter((id) => !denOf(id).deep);
/** 호랑이굴에만 있는 사냥터. 얕은 곳부터 */
export const DEEP_DENS = ALL_DENS.filter((id) => denOf(id).deep);
/** 따로 묶어 보이는 사냥터. 열리는 차례대로 */
export const ringDens = (ring: RingId): DenId[] => DEN_IDS.filter((id) => denOf(id).ring === ring);
const defs = ALL_DENS.map(denOf);

/** 곁 사냥터의 소품. 그림 이름도 이렇게 짓는다 */
export type DenPropKind = `${DenId}_${string}`;
export const denProp = (id: DenId, name: string): DenPropKind => `${id}_${name}`;
/** 소품마다의 자료. 왕의 자리도 함께 있다 */
export const DEN_PROPS: Partial<Record<string, DenProp>> = Object.fromEntries(
  ALL_DENS.flatMap((id) => [[denProp(id, 'seat'), { shade: denOf(id).seat.shade }], ...Object.entries(denOf(id).props).map(([name, d]) => [denProp(id, name), d])]),
);
type DenCharm = Dens[DenId]['charm'];
type DenSkill = Dens[DenId]['skill'];

/** 몹 하나가 주는 경험치. 이야기만 따라간 사람보다 너무 앞서지 않게 큰 사냥터보다 적게 준다 */
const EXP = 3;
/** 레벨에 곱해 떨어뜨리는 돈의 폭 */
const COINS: [number, number] = [0.7, 1.6];

const coinsAt = (level: number, rate: number): [number, number] => COINS.map((x) => Math.round(level * x * rate)) as [number, number];

/** 역할과 레벨로 능력치를 매긴다 */
function beast(id: MobId, d: BeastDef): MobDef {
  const { role, lore: _, skills = {}, def = 2, evade = d.trait?.id === 'slippery' ? TRAITS.slippery.by : undefined, ...rest } = d;
  const [base, share] = [curveAt(d.level), ROLES[role]];
  return { ...rest, id, def, evade, skills, hp: Math.round(base.hp * share.hp), atk: d.still ? 0 : Math.round(base.atk * share.atk), exp: Math.round(EXP * share.exp), coins: coinsAt(d.level, share.exp), gear: 0.08 * share.exp };
}

function crowned(id: KingId, d: KingDef): MobDef {
  const { title: _, lore: __, before: ___, after: ____, skills = {}, def = 4, hp, atk, ...rest } = d;
  const base = curveAt(d.level);
  return { ...rest, id, def, skills, row: 0, hp: Math.round(base.hp * hp), atk: Math.round(base.atk * atk), coins: coinsAt(d.level, 9), gear: 1 };
}

const table = <K extends string, V>(rows: [K, V][]): Record<K, V> => Object.fromEntries(rows) as Record<K, V>;

/** 곁 사냥터의 몹과 왕 */
export const DEN_MOBS = table<Dens[DenId]['mob'] | KingId, MobDef>(
  defs.flatMap((d) => [...(Object.entries(d.mobs) as [Dens[DenId]['mob'], BeastDef][]).map(([id, m]) => [id, beast(id, m)] as [Dens[DenId]['mob'], MobDef]), [d.king, crowned(d.king, d.lord)]]),
);
export const DEN_SKILLS = table<DenSkill, MobSkillDef>(defs.flatMap((d) => Object.entries(d.skills) as [DenSkill, MobSkillDef][]));
/** 왕이 주는 노리개. make는 이름과 그림을 붙이는 함수다 */
export const DEN_CHARMS = (make: (id: CharmId, d: Omit<CharmDef, 'id' | 'icon'>) => CharmDef): Record<DenCharm, CharmDef> => table<DenCharm, CharmDef>(defs.flatMap((d) => (d.charm && d.gift ? [[d.charm, make(d.charm, d.gift)] as [DenCharm, CharmDef]] : [])));
/** 도감에 적는 말 */
export const DEN_LORE = table<Dens[DenId]['mob'] | KingId, [string, string]>(
  defs.flatMap((d) => [...(Object.entries(d.mobs) as [Dens[DenId]['mob'], BeastDef][]).map(([id, m]) => [id, m.lore] as [Dens[DenId]['mob'], [string, string]]), [d.king, d.lord.lore]]),
);
/** 이 몹이나 왕이 사는 곁 사냥터. 큰 사냥터에 살면 없다 */
export const denHome = (mob: MobId): DenId | undefined => ALL_DENS.find((id) => mob in DENS[id].mobs || DENS[id].king === mob);
/** 왕이 있는 곁 사냥터 */
export const denWith = (king: KingId): DenDef => defs.find((d) => d.king === king)!;
/** 사냥터를 돌아다니지 않고 왕과 싸울 때만 나오는 것 */
export const strays = ({ mobs, floor }: DenDef): MobId[] => (Object.keys(mobs) as MobId[]).filter((id) => !floor.groups.some((g) => (g as MobId[]).includes(id)));
/** 따로 묶은 사냥터를 부르는 이름 */
export const RINGS: Record<RingId, { name: string }> = { zodiac: { name: '열두 띠' } };
export const RING_IDS = Object.keys(RINGS) as RingId[];
/** 왕마다 주는 노리개. 띠의 신은 노리개를 주지 않는다 */
export const KING_CHARMS: Partial<Record<KingId, CharmId>> = Object.fromEntries(defs.flatMap((d) => (d.charm ? [[d.king, d.charm]] : [])));
