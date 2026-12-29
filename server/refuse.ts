import type { Refusal, Why } from '../src/net';

/** 부른 쪽의 잘못이나 사정으로 받지 않는 일. 서버의 잘못과 갈라 답한다 */
export class Refused extends Error {
  readonly say: Refusal;
  constructor(say: Refusal) {
    super(say.why);
    this.say = say;
  }
}
export const refuse = (why: Why, more: Omit<Refusal, 'why'> = {}): Refused => new Refused({ why, ...more });
