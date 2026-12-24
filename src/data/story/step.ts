import type { BossId, ClassId } from '../../core/types';
import type { NpcId } from '../town';

/**
 * 말하는 이. 네 직업의 이름은 그 직업으로 접속한 이용자(무쇠주먹, 그림자밟기, 불장난금지, 동동주한잔)를 뜻한다.
 * 주인공은 언제나 me 다.
 */
export type Speaker = ClassId | NpcId | BossId | 'me' | 'gm' | 'dragon';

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
}

export interface Say {
  t: 'say';
  who: Speaker;
  text: string;
  mood?: string;
  whisper?: boolean;
}

export type Step = { when?: When } & (
  /** 말. 그 자리에 없는 사람의 말은 건너뛴다 */
  | Say
  /** 이 가운데 그 자리에 있는 첫 사람의 말만 나온다 */
  | { t: 'either'; lines: Say[] }
  /** 지문 */
  | { t: 'tell'; text: string }
  /** 서버 전체에 뜨는 공지 */
  | { t: 'notice'; text: string }
  /** 다른 이용자가 모두에게 외치는 말 */
  | { t: 'shout'; name: string; text: string }
  /** 주인공이 고르는 말. then은 고른 뒤에 이어지는 줄 */
  | { t: 'ask'; options: { text: string; flag?: string; then?: Step[] }[] }
  | { t: 'emote'; who: Speaker; kind: Emote }
  | { t: 'sfx'; name: string }
  | { t: 'music'; name: string | null }
  | { t: 'shake' }
  | { t: 'flash' }
  | { t: 'wait'; ms: number }
  /** 접속자 수가 여기까지 오른다 */
  | { t: 'online'; n: number }
  /** 화면을 어둡게 덮거나 걷는다 */
  | { t: 'dark'; on: boolean }
  /** 화면 쪽이 따로 그리는 연출 */
  | { t: 'show'; what: 'dragon' | 'zero' | 'small' }
);

// ───────── 대본을 짧게 적기 위한 함수 ─────────

export const say = (who: Speaker, text: string, mood?: string, when?: When): Say & { when?: When } => ({ t: 'say', who, text, ...(mood ? { mood } : {}), ...(when ? { when } : {}) });
export const either = (...lines: Say[]): Step => ({ t: 'either', lines });
export const tell = (text: string, when?: When): Step => ({ t: 'tell', text, ...(when ? { when } : {}) });
export const notice = (text: string): Step => ({ t: 'notice', text });
/** 운영자의 귓속말 */
export const whisper = (text: string, mood = 'normal', when?: When): Step => ({ t: 'say', who: 'gm', text, mood, whisper: true, ...(when ? { when } : {}) });
export const shout = (name: string, text: string, when?: When): Step => ({ t: 'shout', name, text, ...(when ? { when } : {}) });
export const ask = (...options: ({ text: string; flag?: string; then?: Step[] } | string)[]): Step => ({ t: 'ask', options: options.map((o) => (typeof o === 'string' ? { text: o } : o)) });
export const emote = (who: Speaker, kind: Emote): Step => ({ t: 'emote', who, kind });
export const sfx = (name: string): Step => ({ t: 'sfx', name });
export const music = (name: string | null): Step => ({ t: 'music', name });
export const shake: Step = { t: 'shake' };
export const flash: Step = { t: 'flash' };
export const wait = (ms: number): Step => ({ t: 'wait', ms });
export const online = (n: number): Step => ({ t: 'online', n });
export const dark = (on: boolean): Step => ({ t: 'dark', on });
export const show = (what: 'dragon' | 'zero' | 'small'): Step => ({ t: 'show', what });
