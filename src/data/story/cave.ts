import { DEEP } from '../dens/deep';
import { either, say, sfx, shake, tell, type Step, type When } from './step';

// 호랑이굴의 장면. 30층까지의 호랑이들은 밖에서 만난 호랑이와 생김새만 같다. 왜 그런지는 굴의 주인이 말해 준다

const { foldroom, tigeryard } = DEEP;

/** 기계 호랑이를 처음 이기고 마을에 오면 */
export const CAVE_FOUND: Step[] = [
  sfx('bigroar'),
  shake,
  tell('버들골 뒷산에서 낮은 울음소리가 난다.'),
  say('gm', '저 굴은 제가 만든 게 아니에요. 지도에 저절로 생겼어요.', 'panic'),
  say('gm', '지운 것들은 다 어디로 갈까, 늘 궁금했거든요. 저 밑에 고여 있었나 봐요.'),
  either(say('warrior', '호랑이를 잡으려면 호랑이굴에 가야지. 가자!', 'laugh'), say('rogue', '깊은 굴에는 깊은 보물이 있음.', 'smile')),
  say('gm', '끝이 어딘지는 저도 몰라요. 힘들면 동아줄을 잡고 올라오세요.', 'smile'),
  tell('성문의 지도에 호랑이굴이 생겼다.'),
];

/** 불타는 호랑이를 밖에서 만나 본 사람 */
const KNOWN: When = { flag: 'scene:before-flametiger' };
const STRANGE: When = { not: 'scene:before-flametiger' };

/** 층에 처음 들어섰을 때 */
export const CAVE_ENTER: Partial<Record<number, Step[]>> = {
  1: [
    tell('땅속에 사냥터가 통째로 들어와 있다. 굴이 삼킨 모양이다.'),
    either(say('mage', '문이 호랑이 얼굴이에요! 저 입으로 들어가요?', 'surprise'), say('taoist', '문이 호랑이 얼굴입니다. 입으로 들어가야겠군요.', 'surprise')),
    tell('길이 셋이다. 하나를 고르면 나머지 둘은 무너진다.'),
  ],
  5: [tell('조용하다. 싸우지 않고 숨을 돌리는 층이다.')],
  10: [
    { when: KNOWN, ...tell('불타는 호랑이다. 그런데 눈빛이 낯설다. 말도 하지 않는다.') },
    { when: KNOWN, ...either(say('taoist', '밖에서 본 그분이 아닙니다. 조심하십시오.'), say('warrior', '야, 우리 처음 보냐? 왜 말이 없어.', 'surprise')) },
    { when: STRANGE, ...tell('불타는 호랑이가 앞을 막는다. 눈빛이 차갑다. 아무 말도 하지 않는다.') },
    { when: STRANGE, ...either(say('taoist', '말이 통하지 않습니다. 조심하십시오.'), say('warrior', '야, 불났다! 왜 말이 없어.', 'surprise')) },
  ],
  20: [tell('부적을 두른 호랑이다. 이번에도 말이 없다. 10층의 호랑이와 눈빛이 같다.')],
  30: [tell('기계 호랑이다. 인사도 없고 차례표 자랑도 없다. 이번에도 눈빛이 같다.')],
  31: foldroom.enter,
  40: foldroom.lord.before,
  41: tigeryard.enter,
  50: tigeryard.lord.before,
};

/** 호랑이를 처음 이겼을 때 */
export const CAVE_PASSED: Partial<Record<number, Step[]>> = {
  10: [
    tell('호랑이가 연기가 되어 흩어진다. 발밑에서 누가 낮게 웃는다.'),
    either(say('rogue', '방금 누가 웃었음. 나 아님.', 'surprise'), say('mage', '방금 누가 웃었어요. 저 아니에요!', 'surprise')),
    tell('다음에는 이 아래에서 시작한다.'),
  ],
  20: [tell('또 연기다. 웃음소리가 조금 더 가까이서 난다.')],
  30: [tell('흩어지는 연기 속에서 흰 꼬리를 본 것 같다.')],
  40: foldroom.lord.after,
  50: tigeryard.lord.after,
};
