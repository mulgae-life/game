import type { DenId, ItemId, RingId, StoryRegion } from '../core/types';
import { DEN_IDS, denOf } from './dens';
import { REGION_IDS } from './floors';

export type QuestId = DenId | 'acorn' | 'pheasant' | 'bat' | 'spring' | 'cairn' | 'counter' | 'fox' | 'dokbul' | 'combo' | 'egg' | 'crab' | 'mastery';

/** 게시판에 그믐 내내 붙어 있던 부탁 */
export interface QuestDef {
  id: QuestId;
  title: string;
  who: string;
  day: string;
  text: string;
  /** 무엇을 몇 번. 맡기 전에 한 것도 친다. acorn은 가방의 도토리를 건네준다 */
  need: { key: string; n: number; label: string };
  reward: { coins: number; items?: Partial<Record<ItemId, number>> };
  /** 끝냈을 때 글쓴이가 다는 답 */
  thanks: string;
  /** 이 사냥터(순서)까지 열려야 붙는다 */
  tier: number;
  /** 게시판에서 묶어 놓는 땅이나 묶음 */
  land: StoryRegion | RingId;
}

const OLD: Omit<QuestDef, 'land'>[] = [
  { id: 'acorn', title: '도토리 삽니다', who: '묵장수', day: '그믐 1일째', text: '도토리 여덟 개 삽니다. 많이 드립니다. 늦어도 됩니다.', need: { key: 'acorn', n: 8, label: '도토리' }, reward: { coins: 160 }, thanks: '오래 걸리셨네요. 괜찮아요, 묵은 원래 기다렸다 먹는 거예요.', tier: 0 },
  { id: 'pheasant', title: '꿩 때문에 못 자겠어요', who: '밤샘금지', day: '그믐 76일째', text: '장끼 두 마리만 잡아 주세요. 귀를 막으면 되는데 그럼 떡 찌는 소리도 안 들려요.', need: { key: 'kill:pheasant', n: 2, label: '장끼' }, reward: { coins: 90, items: { meat: 3 } }, thanks: '백 일 만에 조용하네요. 막상 조용하니 좀 서운합니다.', tier: 0 },
  { id: 'spring', title: '물맛 비교', who: '물맛감별사', day: '그믐 77일째', text: '사냥터마다 샘물 맛이 다르다는데 사실인가요? 세 군데만 마셔 봐 주세요.', need: { key: 'spring', n: 3, label: '마신 샘' }, reward: { coins: 160, items: { wine: 2 } }, thanks: '다 똑같죠? 역시. 그래도 듣고 싶었어요.', tier: 0 },
  { id: 'bat', title: '박쥐가 제 짚신을', who: '맨발의검객', day: '그믐 91일째', text: '박쥐가 짚신 한 짝을 물고 갔습니다. 여섯 마리쯤 잡으면 나오겠죠.', need: { key: 'kill:bat', n: 6, label: '박쥐' }, reward: { coins: 200, items: { talisman: 1 } }, thanks: '안 나왔다고요? 어, 저 지금 두 짝 다 신고 있네요.', tier: 1 },
  { id: 'cairn', title: '돌 하나만 얹어 주세요', who: '첫사랑이름', day: '그믐 49일째', text: '걔랑 같이 쌓던 돌탑인데 이제 혼자 쌓기가 좀 그래요. 세 군데만 얹어 주세요.', need: { key: 'cairn', n: 3, label: '얹은 돌' }, reward: { coins: 240 }, thanks: '고마워요. 걔한테 편지가 왔어요. 잘 산대요. 저도 잘 산다고 했어요.', tier: 1 },
  { id: 'fox', title: '목도리가 살아 있어요', who: '추위많이탐', day: '그믐 33일째', text: '분명히 목도리를 샀는데 여우였습니다. 여우 여덟 마리만 혼내 주세요.', need: { key: 'kill:fox', n: 8, label: '여우' }, reward: { coins: 420, items: { ginseng: 1 } }, thanks: '그 목도리랑 아직 같이 삽니다. 정이 들었어요.', tier: 2 },
  { id: 'counter', title: '반격이 된다는 증거', who: '의심많은사람', day: '그믐 25일째', text: '반격 자세로 맞으면 되받아친다던데 저는 한 번도 못 봤습니다. 세 번만 보여 주세요.', need: { key: 'counter', n: 3, label: '되받아친 수' }, reward: { coins: 350 }, thanks: '되는군요. 그럼 저는 그동안 왜 맞기만 했을까요.', tier: 2 },
  { id: 'dokbul', title: '방 불 대신', who: '기름값걱정', day: '그믐 81일째', text: '불반디를 잡으면 방 불을 안 켜도 되나요? 여덟 마리만 구해 주세요.', need: { key: 'kill:dokbul', n: 8, label: '불반디' }, reward: { coins: 600, items: { wine: 3 } }, thanks: '됩니다! 그런데 자꾸 말을 겁니다.', tier: 3 },
  { id: 'combo', title: '합격기 본 사람', who: '전설을찾아서', day: '그믐 59일째', text: '둘이 같이 쓰는 기술이 진짜 있나요? 다섯 번 보신 분은 글 남겨 주세요.', need: { key: 'combo', n: 5, label: '합격기' }, reward: { coins: 650, items: { ginseng: 1 } }, thanks: '있었구나. 같이 할 사람이 없어서 몰랐네요.', tier: 3 },
  { id: 'egg', title: '얼굴을 찾습니다', who: '달걀귀신아님', day: '그믐 75일째', text: '달걀귀신 여섯 마리 가운데 제 얼굴이 있을 겁니다. 급하지는 않습니다.', need: { key: 'kill:egg', n: 6, label: '달걀귀신' }, reward: { coins: 820, items: { talisman: 2 } }, thanks: '찾았습니다. 거울에 있었습니다.', tier: 4 },
  { id: 'crab', title: '간장게장 담급니다', who: '밥도둑', day: '그믐 18일째', text: '참게 여섯 마리 구합니다. 간장은 있습니다. 밥도 해 놨습니다.', need: { key: 'kill:crab', n: 6, label: '참게' }, reward: { coins: 1000, items: { meat: 5 } }, thanks: '밥은 식었지만 게장은 이제 시작입니다. 오세요, 한 공기 드릴게요.', tier: 5 },
  { id: 'mastery', title: '극의가 진짜 있나요', who: '숙련일단계', day: '그믐 94일째', text: '기술을 끝까지 갈고닦으면 극의가 된다는데 본 사람이 없습니다. 세 가지만 보여 주세요.', need: { key: 'mastery4', n: 3, label: '극의에 오른 기술' }, reward: { coins: 900, items: { ginseng: 2 } }, thanks: '봤습니다. 저는 그냥 응원하는 쪽으로 가겠습니다.', tier: 2 },
];

/** 곁 사냥터의 부탁. 딸린 큰 사냥터의 주인을 이겨 그곳이 열리면 붙는다 */
const pleaOf = (id: DenId): QuestDef[] => {
  const { land, ring, mobs, plea } = denOf(id);
  if (!plea) return [];
  const { mob, n, ...note } = plea;
  return [{ ...note, id, need: { key: `kill:${mob}`, n, label: mobs[mob].name }, tier: REGION_IDS.indexOf(land) + 1, land: ring ?? land }];
};

export const QUESTS: QuestDef[] = [...OLD.map((q) => ({ ...q, land: REGION_IDS[q.tier]! })), ...DEN_IDS.flatMap(pleaOf)].sort((a, b) => a.tier - b.tier);

export function questOf(id: QuestId): QuestDef {
  const q = QUESTS.find((x) => x.id === id);
  if (!q) throw new Error(`없는 의뢰입니다: ${id}`);
  return q;
}

/** 한꺼번에 맡을 수 있는 수 */
export const QUEST_LIMIT = 5;
