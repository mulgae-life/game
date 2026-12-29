import type { BossId, ClassId } from '../../core/types';
import type { NpcId } from '../town';

/**
 * 말하는 이. 네 직업의 이름은 그 직업을 가진 버들골 이웃(무쇠주먹, 그림자밟기, 불장난금지, 동동주한잔)을 뜻한다.
 * 주인공은 언제나 me 다. mirror는 주인공의 얼굴을 한 산군, gm은 하늘문 서기다.
 */
export type Speaker = ClassId | NpcId | BossId | 'me' | 'mirror' | 'gm' | 'dragon';

/** 저마다의 얼굴 그림이 있는 이 */
export type Faced = Exclude<Speaker, 'me' | 'mirror'>;

export type Emote = 'alert' | 'heart' | 'dots' | 'note';

/** 이 줄을 보여 주는 조건 */
export interface When {
  /** 이 쪽지에 답장했을 때만 */
  replied?: string;
  flag?: string;
  /** 이 깃발이 없을 때만 */
  not?: string;
  /** 주인공의 직업 */
  hero?: ClassId;
  /** 주인공이 이 직업이 아닐 때만 */
  other?: ClassId;
  /** 새해가 밝은 뒤에만, 또는 밝기 전에만 */
  newyear?: boolean;
}

/** 화면 쪽이 따로 그리는 연출. 용의 모습이 드러남, 날아오름, 달의 토끼가 마을에 내려옴, 그 토끼가 떠남, 쇠껍질 열 겹이 한 겹이 됨, 작아짐, 답장한 사람들이 몰려옴, 모두가 뛰며 기뻐함, 광장을 훑음, 자정을 셈, 하늘이 갈라짐, 해가 뜸 */
/** double부터 tend까지는 산군이다. 내 얼굴로 나타나고, 돌아서고, 벗겨지고, 사라지고, 성벽에 엎드리고, 앓는 왕 곁에 엎드린다. back은 주인공에게 눈을 돌린다 */
export type Show = 'double' | 'turn' | 'unmask' | 'gone' | 'perch' | 'tend' | 'back' | 'dragon' | 'fly' | 'alight' | 'leave' | 'zero' | 'small' | 'crowd' | 'joy' | 'sweep' | 'count' | 'sky' | 'dawn';

/** 이 연출에 몸이 나오는 왕. 그림은 그 왕의 사냥터에서만 받아 두므로 장면을 틀기 전에 받는다 */
export const STARS: Partial<Record<Show, BossId>> = { unmask: 'sangun', perch: 'sangun', tend: 'sangun', alight: 'moonhare' };

/** 마지막 싸움에 사람이 몰려오는 차례 */
export type Wave = 1 | 2 | 3;

export interface Cry {
  name: string;
  text: string;
  when?: When;
}

export interface Say {
  t: 'say';
  who: Speaker;
  text: string;
  mood?: string;
}

/** 주인공이 고르는 말. 몸짓이면 말하는 대신 뛰어 보인다. then은 고른 뒤에 이어지는 줄 */
export interface Choice {
  text: string;
  gesture?: boolean;
  flag?: string;
  then?: Step[];
}

export type Step = { when?: When } & (
  /** 말. 그 자리에 없는 사람의 말은 건너뛴다 */
  | Say
  /** 이 가운데 그 자리에 있는 첫 사람의 말만 나온다 */
  | { t: 'either'; lines: Say[] }
  /** 지문 */
  | { t: 'tell'; text: string }
  /** 얼굴 그림이 없는 이웃이 외치는 말 */
  | { t: 'shout'; name: string; text: string }
  /** 여럿이 잇달아 외친다. 누르지 않아도 차례로 쌓인다 */
  | { t: 'cheer'; lines: Cry[] }
  | { t: 'ask'; options: Choice[] }
  | { t: 'emote'; who: Speaker; kind: Emote }
  | { t: 'sfx'; name: string }
  | { t: 'music'; name: string | null }
  /** 한 번 나오고 끝나는 짧은 곡 */
  | { t: 'jingle'; name: string }
  | { t: 'shake' }
  | { t: 'flash' }
  | { t: 'wait'; ms: number }
  /** 마지막 싸움에 사람이 모인다. 몇 번째로 몰려왔는지 */
  | { t: 'gather'; wave: Wave }
  /** 화면을 어둡게 덮거나 걷는다 */
  | { t: 'dark'; on: boolean }
  /** 마지막 싸움터에 누가 와서 뒤에 선다. who는 쪽지나 손님의 번호, 또는 주인 */
  | { t: 'arrive'; who: string }
  | { t: 'show'; what: Show }
);

// ───────── 대본을 짧게 적기 위한 함수 ─────────

export const say = (who: Speaker, text: string, mood?: string, when?: When): Say & { when?: When } => ({ t: 'say', who, text, ...(mood ? { mood } : {}), ...(when ? { when } : {}) });
export const either = (...lines: Say[]): Step => ({ t: 'either', lines });
export const tell = (text: string, when?: When): Step => ({ t: 'tell', text, ...(when ? { when } : {}) });
export const shout = (name: string, text: string, when?: When): Step => ({ t: 'shout', name, text, ...(when ? { when } : {}) });
export const cheer = (...lines: Cry[]): Step => ({ t: 'cheer', lines });
export const ask = (...options: (Choice | string)[]): Step => ({ t: 'ask', options: options.map((o) => (typeof o === 'string' ? { text: o } : o)) });
/** 이 직업의 주인공이 제 입으로 털어놓는 말 */
export const own = (hero: ClassId, ...options: string[]): Step => ({ ...ask(...options), when: { hero } });
export const gesture = (text: string, then?: Step[]): Choice => ({ text, gesture: true, ...(then ? { then } : {}) });
export const emote = (who: Speaker, kind: Emote): Step => ({ t: 'emote', who, kind });
export const sfx = (name: string): Step => ({ t: 'sfx', name });
export const music = (name: string | null): Step => ({ t: 'music', name });
export const jingle = (name: string): Step => ({ t: 'jingle', name });
export const shake: Step = { t: 'shake' };
export const flash: Step = { t: 'flash' };
export const wait = (ms: number): Step => ({ t: 'wait', ms });
export const gather = (wave: Wave): Step => ({ t: 'gather', wave });
export const dark = (on: boolean): Step => ({ t: 'dark', on });
export const arrive = (who: string, when?: When): Step => ({ t: 'arrive', who, ...(when ? { when } : {}) });
export const show = (what: Show): Step => ({ t: 'show', what });
