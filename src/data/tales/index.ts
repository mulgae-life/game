import type { Pt, TaleCharmId } from '../../core/types';
import { answer, type HeirloomId, type Stage, type Tale } from './def';
import { eve, hoe, shoes, squirrel } from './early';
import { HEIRLOOMS } from './goods';
import { debt, exam, face, lamp, plea } from './middle';
import { bow, match, names } from './newyear';

export { answer, type Gift, type Heirloom, type HeirloomId, type Stage, type Stand, type Tale, type Where } from './def';

/** 곁 이야기 모두. 일지에서 권하는 차례다 */
export const TALES: Tale[] = [squirrel, eve, hoe, shoes, debt, exam, plea, face, lamp, bow, match, names];
/** 곁 이야기에서만 얻는 노리개 */
export const TALE_CHARM_IDS: TaleCharmId[] = TALES.flatMap((t) => t.gifts.flatMap(({ gift }) => ('charm' in gift ? [gift.charm] : [])));
export const heirloomOf = (id: HeirloomId): (typeof HEIRLOOMS)[HeirloomId] => HEIRLOOMS[id];

/** 단계마다의 이름. 본 장면의 깃발과 층의 표시가 함께 쓴다 */
export const stageKey = (t: Tale, s: Stage): string => `${t.id}-${s.id}`;

/** 곁 이야기를 마치고 버들골에 와서 사는 이. 고른 답마다 이름이나 생김새가 다르다 */
export interface Settler {
  id: string;
  at: Pt;
  /** 고른 답의 깃발마다 */
  as: { on: string; name: string; look: string }[];
  lines: string[];
}
const S = (id: string, x: number, y: number, as: Settler['as'], lines: string[]): Settler => ({ id, at: { x, y }, as, lines });
const child = (key: string, name: string, look: string): Settler['as'][number] => ({ on: answer('names', key), name, look });

/** 다른 이웃과 자리를 다투지 않게 저마다 제자리가 있다 */
export const SETTLERS: Settler[] = [
  S('blankface', 2, 9, [{ on: answer('face', 'laugh'), name: '웃는얼굴', look: 'eggsmile0' }, { on: answer('face', 'cry'), name: '우는얼굴', look: 'eggcry0' }],
    ['안녕하세요. 저 지금 어떤 얼굴이에요?', '아무도 안 놀라요. 이제는 그게 좋아요.', '세수를 할까 말까 백 번 고민했어요. 안 하려고요.']),
  S('oneear', 11, 22, [child('ear-a', '한쪽이', 'oneear1'), child('ear-b', '귀동이', 'oneear1')], ['불렀어요? 불렀죠? 또 불러 주세요.', '새로 난 귀는 비 오는 날에 더 잘 들려요.']),
  S('newhue', 13, 22, [child('hue-a', '첫눈', 'nocolor1'), child('hue-b', '맹물', 'nocolor1')], ['저 어제보다 조금 더 진해진 것 같지 않아요?', '비 오는 날에는 처마 밑에 있어요. 번질까 봐요.']),
  S('turned', 15, 22, [child('back-a', '돌이', 'backview1'), child('back-b', '먼저', 'backview1')], ['앞을 보니까 사람이 많네요. 등으로는 몰랐어요.', '서기님이 어제 오셨어요. 한참 서 계시다가, 이름을 불러 주셨어요.']),
];
export function settlerOf(id: string): Settler {
  const s = SETTLERS.find((x) => x.id === id);
  if (!s) throw new Error(`없는 이웃입니다: ${id}`);
  return s;
}
