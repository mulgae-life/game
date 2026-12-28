import { either, emote, say, sfx, tell, whisper, type Step } from './step';

/** 결말 뒤에 처음 싸워 이긴 자리에서. 작은 불가살이가 몹과 떡을 나눠 먹는다 */
export const BUDDY_FOUND: Step[] = [
  sfx('rush'),
  tell('작은 불가살이가 봇짐에 코를 박더니, 떡 하나를 물고 냅다 달린다.'),
  either(say('warrior', '야! 그거 내 떡이다!', 'surprise'), say('rogue', '도둑임. 솜씨 좋음.', 'surprise')),
  tell('수풀 너머에 몹 하나가 숨어 있다. 불가살이가 떡을 반으로 갈라 건넨다.'),
  sfx('eat'),
  tell('둘이 나란히 앉아 떡을 먹는다.'),
  emote('me', 'heart'),
  whisper('어? 몹한테 떡을 주는 기능은 만든 적이 없는데요.', 'panic'),
  either(say('rogue', '근데 됨.', 'smile'), say('mage', '근데 되는데요?', 'smile')),
  whisper('……되네요. 이건 버그가 아니라 기능으로 할게요!', 'smile'),
  tell('작은 불가살이가 첫 길동무가 되었다. 싸울 때 몇 턴마다 뛰어들어 거든다.'),
  tell('길동무는 인물 창에서 바꾼다.'),
  tell('이제 몹에게 떡을 건넬 수 있다. 싸울 때 가방에서 떡을 고르고 적을 누른다.'),
  whisper('봇짐에 떡을 좀 넣어 뒀어요. 많이 사귀세요.', 'smile'),
];
