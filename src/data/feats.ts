import { FORGE_MAX } from './gear';

export type FeatId =
  | 'first' | 'stuck' | 'face' | 'foxform' | 'wrestle' | 'silent' | 'orb' | 'dragon' | 'zero'
  | 'reply10' | 'reply21' | 'combo6' | 'link6' | 'mastery' | 'counter' | 'forge' | 'quests' | 'level' | 'spicy' | 'meadowkings' | 'barnkings' | 'foxkings' | 'passkings' | 'hauntkings' | 'swampkings' | 'updatekings' | 'cave10' | 'cave30' | 'cave40' | 'cave50'
  | 'stamps4' | 'stamps8' | 'stamps12' | 'buddy' | 'buddy30' | 'buddy100' | 'bond';

export interface FeatDef {
  id: FeatId;
  name: string;
  desc: string;
  icon: string;
  /** 결말과 그 뒤를 미리 알려 주지 않도록, 새기기 전에는 이름도 흘리지 않는다 */
  secret?: true;
}

/** 비석에 새겨지는 기록 */
export const FEATS: FeatDef[] = [
  { id: 'first', name: '첫 사냥', desc: '싸움에서 처음 이겼다', icon: 'cmd_attack' },
  { id: 'stuck', name: '버티면 박힌다', desc: '외엄니의 돌진을 수비로 받아 냈다', icon: 'ch_tusk' },
  { id: 'face', name: '내 얼굴 내놔', desc: '얼굴을 뺏긴 사람이 가짜를 세 번 때렸다', icon: 'ch_gat' },
  { id: 'foxform', name: '구백구십구 일째', desc: '구미호의 본모습을 이겼다', icon: 'ch_foxbead' },
  { id: 'wrestle', name: '천하장사', desc: '반달 장사를 세 번 넘어뜨렸다', icon: 'ch_gamtu' },
  { id: 'silent', name: '부재중', desc: '이름을 한 획도 적히지 않고 저승 까마귀를 이겼다', icon: 'ch_deathcoin', secret: true },
  { id: 'meadowkings', name: '풀밭 한 바퀴', desc: '성 밖 풀밭 둘레의 왕을 모두 이겼다', icon: 'ch_honeypot' },
  { id: 'barnkings', name: '곳간 한 바퀴', desc: '쥐굴 둘레의 왕을 모두 이겼다', icon: 'ch_strawshoes' },
  { id: 'foxkings', name: '골짜기 한 바퀴', desc: '여우굴 둘레의 왕을 모두 이겼다', icon: 'ch_wolfcollar' },
  { id: 'passkings', name: '고개 한 바퀴', desc: '반달 고개 둘레의 왕을 모두 이겼다', icon: 'ch_beetlehorn' },
  { id: 'hauntkings', name: '탑돌이 한 바퀴', desc: '달 없는 절 둘레의 왕을 모두 이겼다', icon: 'ch_beads' },
  { id: 'swampkings', name: '셈이 맞았다', desc: '이무기 늪 둘레의 왕을 모두 이겼다', icon: 'ch_dragonscale' },
  { id: 'updatekings', name: '빈자리를 채우다', desc: '하늘문 둘레의 왕을 모두 이겼다', icon: 'ch_starchart', secret: true },
  { id: 'stamps4', name: '첫 획', desc: '용, 뱀, 말, 양의 도장을 책력에 받았다', icon: 'spirit_gustcall', secret: true },
  { id: 'stamps8', name: '글자 반쪽', desc: '원숭이, 닭, 개, 돼지의 도장을 책력에 받았다', icon: 'spirit_daybreak', secret: true },
  { id: 'stamps12', name: '온 글자', desc: '쥐, 소, 호랑이, 토끼의 도장을 책력에 받았다', icon: 'spirit_offbeat', secret: true },
  { id: 'cave10', name: '호랑이에게 물려 가도', desc: '호랑이굴 10층의 호랑이를 이겼다', icon: 'ch_tigerember', secret: true },
  { id: 'cave30', name: '정신만 차리면 산다', desc: '호랑이굴 30층의 호랑이를 이겼다', icon: 'ch_mainspring', secret: true },
  { id: 'cave40', name: '하룻강아지 범 무서운 줄 모른다', desc: '호랑이굴 40층의 호랑이를 이겼다', icon: 'ch_pupbell', secret: true },
  { id: 'cave50', name: '지워진 것은 없다', desc: '호랑이굴 50층의 호랑이를 이겼다', icon: 'ch_tigerclaw', secret: true },
  { id: 'buddy', name: '콩 한 쪽도 나눠 먹는다', desc: '떡을 건네 길동무를 사귀었다', icon: 'it_meat', secret: true },
  { id: 'buddy30', name: '가는 떡이 커야 오는 떡이 크다', desc: '길동무를 서른 마리 사귀었다', icon: 'it_meat', secret: true },
  { id: 'buddy100', name: '친구 따라 강남 간다', desc: '길동무를 백 마리 사귀었다', icon: 'it_meat', secret: true },
  { id: 'bond', name: '정들면 고향', desc: '길동무 하나와 정이 가득 들었다', icon: 'ui_heart', secret: true },
  { id: 'orb', name: '깨진 구슬', desc: '여의주를 두 번 깨뜨렸다', icon: 'ch_pearl', secret: true },
  { id: 'dragon', name: '용이다!', desc: '이무기를 용이라고 불러 주었다', icon: 'ch_pearl', secret: true },
  { id: 'zero', name: '콩아', desc: '콩이의 이름을 부르고 쇠껍질을 모두 벗겼다', icon: 'ch_ironscale', secret: true },
  { id: 'reply10', name: '우체부', desc: '쪽지 열 장에 답장했다', icon: 'note' },
  { id: 'reply21', name: '모두 돌아왔다', desc: '스물한 장 모두에 답장했다', icon: 'note' },
  { id: 'combo6', name: '누구와도 한 몸', desc: '합격기 세 가지를 펼쳤다', icon: 'cb_cross' },
  { id: 'link6', name: '척하면 척', desc: '연계를 한 가지씩 모두 터뜨렸다', icon: 'cb_lifeline' },
  { id: 'mastery', name: '극의', desc: '기술 하나를 끝까지 갈고닦았다', icon: 'sk_double' },
  { id: 'counter', name: '때릴 줄 알았다', desc: '서른 번 되받아쳤다', icon: 'st_counter' },
  { id: 'forge', name: '대장장이의 자랑', desc: `장비 자리를 ${FORGE_MAX}단까지 벼렸다`, icon: 'it_sword' },
  { id: 'quests', name: '백 일 묵은 부탁', desc: '게시판의 부탁을 모두 들어주었다', icon: 'note' },
  { id: 'level', name: '만렙은 멀다', desc: '25레벨이 되었다', icon: 'sk_might' },
  { id: 'spicy', name: '매운맛', desc: '매운맛으로 불가살이의 껍질을 벗겼다', icon: 'sk_hell' },
];
