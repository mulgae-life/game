import type { ItemId } from '../core/types';

export type QuestId = 'acorn' | 'pheasant' | 'bat' | 'spring' | 'cairn' | 'counter' | 'fox' | 'dokbul' | 'combo' | 'egg' | 'crab' | 'mastery';

/** 게시판에 스무 해 넘게 붙어 있던 부탁 */
export interface QuestDef {
  id: QuestId;
  title: string;
  who: string;
  day: string;
  text: string;
  /** 무엇을 몇 번. acorn은 가방의 도토리를 건네준다. past면 맡기 전에 한 것도 친다 */
  need: { key: string; n: number; label: string; past?: boolean };
  reward: { coins: number; items?: Partial<Record<ItemId, number>> };
  /** 끝냈을 때 글쓴이가 다는 답 */
  thanks: string;
  /** 이 사냥터(순서)까지 열려야 붙는다 */
  tier: number;
}

export const QUESTS: QuestDef[] = [
  { id: 'acorn', title: '도토리 삽니다', who: '묵장수', day: '2001.3.2', text: '도토리 열두 개 삽니다. 많이 드립니다. 늦어도 됩니다.', need: { key: 'acorn', n: 12, label: '도토리' }, reward: { coins: 160 }, thanks: '많이 늦으셨네요. 괜찮아요, 묵은 원래 기다렸다 먹는 거예요.', tier: 0 },
  { id: 'pheasant', title: '꿩 때문에 못 자겠어요', who: '밤샘금지', day: '2002.5.8', text: '장끼 세 마리만 잡아 주세요. 스피커를 끄면 되는데 그럼 재미가 없어요.', need: { key: 'kill:pheasant', n: 3, label: '장끼' }, reward: { coins: 90, items: { meat: 3 } }, thanks: '덕분에 20년 넘게 잘 잤습니다. 고맙습니다.', tier: 0 },
  { id: 'spring', title: '물맛 비교', who: '물맛감별사', day: '2000.9.1', text: '사냥터마다 샘물 맛이 다르다는데 사실인가요? 세 군데만 마셔 봐 주세요.', need: { key: 'spring', n: 3, label: '마신 샘' }, reward: { coins: 160, items: { wine: 2 } }, thanks: '다 똑같죠? 역시. 그래도 듣고 싶었어요.', tier: 0 },
  { id: 'bat', title: '박쥐가 제 짚신을', who: '맨발의검객', day: '2001.12.11', text: '박쥐가 짚신 한 짝을 물고 갔습니다. 여덟 마리쯤 잡으면 나오겠죠.', need: { key: 'kill:bat', n: 8, label: '박쥐' }, reward: { coins: 200, items: { talisman: 1 } }, thanks: '안 나왔다고요? 사실 짚신은 제 창고에 있었습니다.', tier: 1 },
  { id: 'cairn', title: '돌 하나만 얹어 주세요', who: '첫사랑이름', day: '2003.6.21', text: '걔랑 같이 쌓던 돌탑인데 이제 혼자 쌓기가 좀 그래요. 세 군데만 얹어 주세요.', need: { key: 'cairn', n: 3, label: '얹은 돌' }, reward: { coins: 240 }, thanks: '고마워요. 걔한테 연락 왔어요. 잘 산대요. 저도 잘 산다고 했어요.', tier: 1 },
  { id: 'fox', title: '목도리가 살아 있어요', who: '추위많이탐', day: '2004.1.9', text: '분명히 목도리를 샀는데 여우였습니다. 여우 열 마리만 혼내 주세요.', need: { key: 'kill:fox', n: 10, label: '여우' }, reward: { coins: 420, items: { ginseng: 1 } }, thanks: '그 목도리랑 아직 같이 삽니다. 정이 들었어요.', tier: 2 },
  { id: 'counter', title: '반격이 된다는 증거', who: '의심많은사람', day: '2002.2.14', text: '반격 자세로 맞으면 되받아친다던데 저는 한 번도 못 봤습니다. 열 번만 보여 주세요.', need: { key: 'counter', n: 10, label: '되받아친 수' }, reward: { coins: 350 }, thanks: '되는군요. 그럼 저는 그동안 왜 맞기만 했을까요.', tier: 2 },
  { id: 'dokbul', title: '방 불 대신', who: '전기세걱정', day: '2003.11.30', text: '도깨비불을 잡으면 방 불을 안 켜도 되나요? 열두 개만 구해 주세요.', need: { key: 'kill:dokbul', n: 12, label: '도깨비불' }, reward: { coins: 600, items: { wine: 3 } }, thanks: '됩니다! 그런데 자꾸 말을 겁니다.', tier: 3 },
  { id: 'combo', title: '합격기 본 사람', who: '전설을찾아서', day: '2005.8.3', text: '둘이 같이 쓰는 기술이 진짜 있나요? 다섯 번 보신 분은 글 남겨 주세요.', need: { key: 'combo', n: 5, label: '합격기' }, reward: { coins: 650, items: { ginseng: 1 } }, thanks: '있었구나. 같이 할 사람이 없어서 몰랐네요.', tier: 3 },
  { id: 'egg', title: '얼굴을 찾습니다', who: '달걀귀신아님', day: '2006.10.31', text: '달걀귀신 여덟 마리 가운데 제 얼굴이 있을 겁니다. 급하지는 않습니다.', need: { key: 'kill:egg', n: 8, label: '달걀귀신' }, reward: { coins: 820, items: { talisman: 2 } }, thanks: '찾았습니다. 거울에 있었습니다.', tier: 4 },
  { id: 'crab', title: '간장게장 담급니다', who: '밥도둑', day: '2007.9.22', text: '참게 열 마리 구합니다. 간장은 있습니다. 밥도 해 놨습니다.', need: { key: 'kill:crab', n: 10, label: '참게' }, reward: { coins: 1000, items: { meat: 5 } }, thanks: '밥은 식었지만 게장은 이제 시작입니다. 오세요, 한 공기 드릴게요.', tier: 5 },
  { id: 'mastery', title: '극의가 진짜 있나요', who: '숙련일단계', day: '2001.7.7', text: '기술을 끝까지 갈고닦으면 극의가 된다는데 본 사람이 없습니다. 세 가지만 보여 주세요.', need: { key: 'mastery4', n: 3, label: '극의에 오른 기술', past: true }, reward: { coins: 900, items: { ginseng: 2 } }, thanks: '봤습니다. 저는 그냥 응원하는 쪽으로 가겠습니다.', tier: 2 },
];

export function questOf(id: QuestId): QuestDef {
  const q = QUESTS.find((x) => x.id === id);
  if (!q) throw new Error(`없는 의뢰입니다: ${id}`);
  return q;
}

/** 한꺼번에 맡을 수 있는 수 */
export const QUEST_LIMIT = 3;
