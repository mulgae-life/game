import { CLASSES } from '../data/classes';
import { MOBS } from '../data/mobs';
import { CLERK, NPCS } from '../data/town';
import type { Choice, Emote, Faced, Show, Speaker, Step, Wave } from '../data/story/step';
import type { ClassId, Dress } from '../core/types';
import { button, el, keycap, keyOf } from './dom';
import { bust } from './sprite';

/** 대화에서 화면과 소리가 맡는 연출 */
export interface TalkStage {
  sfx(name: string, rate?: number): void;
  music(name: string | null): void;
  jingle(name: string): void;
  emote(who: Speaker, kind: Emote): void;
  shake(): void;
  flash(): void;
  /** 마지막 싸움에 사람이 몰려온다. quick이면 세워만 둔다 */
  gather(wave: Wave, quick: boolean): Promise<void>;
  dark(on: boolean): void;
  show(what: Show, quick: boolean): Promise<void>;
  /** 싸움터 뒤쪽에 누가 와서 선다 */
  arrive(who: string, quick: boolean): Promise<void>;
  /** 여럿이 잇달아 외친다 */
  cheer(lines: { name: string; text: string }[], quick: boolean): Promise<void>;
  /** 내가 고른 대답 */
  reply(said: Choice): void;
  /** 말하는 사람을 알려 준다. 지도에서 그 사람을 돋보이게 한다. 그 말이 상자에 담긴 뒤에 부른다 */
  speaker(who: Speaker | null): void;
  /** 대화 상자가 나타나거나 사라졌다 */
  talking(on: boolean): void;
  /** 연출을 보여 주려고 대화 상자를 잠깐 비웠거나 다시 채웠다 */
  bare(on: boolean): void;
  /** 그 사람이 입은 옷. 승급하지 않는 사람이면 0 */
  dressOf(who: Speaker): Dress;
}

interface Hero {
  cls: ClassId;
  name: string;
}

/** 글자 하나가 나오는 시간(ms) */
const PACE = 26;
/** 말을 넘기려고 이어 누르던 것이 막 뜬 답을 고르지 않게 흘려보내는 시간(ms) */
const GUARD = 600;
const PAUSE: Record<string, number> = { '.': 5, ',': 4, '…': 5, '!': 6, '?': 6, '\n': 6 };
/** 말하는 이마다 글자 소리의 높이가 다르다 */
const VOICE: Partial<Record<Speaker, [string, number]>> = {
  warrior: ['type_low', 1], rogue: ['type_mid', 0.94], mage: ['type_high', 1.08], taoist: ['type_mid', 1.06], gm: ['type_mid', 1.15], mirror: ['type_low', 1.1],
  guard: ['type_low', 0.95], jumo: ['type_high', 0.95], smith: ['type_low', 0.88], teacher: ['type_low', 1.05],
  tusk: ['type_low', 0.75], ratlord: ['type_high', 1.25], gumiho: ['type_high', 0.92], dokkaebi: ['type_low', 0.85], reaper: ['type_low', 0.8], sangun: ['type_low', 0.66], imugi: ['type_low', 0.72], dragon: ['type_low', 0.68], bulgasari: ['type_low', 0.62],
  beequeen: ['type_high', 1.02], bullfrog: ['type_low', 0.7], antqueen: ['type_mid', 0.9], snailking: ['type_low', 0.82], stork: ['type_mid', 0.8], moleking: ['type_low', 0.98],
};

export function speakerName(who: Speaker, me: Hero): string {
  if (who === 'me' || who === 'mirror') return me.name;
  if (who === 'gm') return CLERK;
  if (who === 'dragon') return '용';
  if (who in CLASSES) return CLASSES[who as ClassId].nick;
  if (who in NPCS) return NPCS[who as keyof typeof NPCS].name;
  return MOBS[who as keyof typeof MOBS].name;
}

/** 대화 상자. 한 줄씩 보여 주고, 누르면 다음으로 넘어간다 */
export class Talk {
  readonly root = el('section', { class: 'talk', attrs: { 'aria-label': '대화', hidden: '' } });
  private readonly faceBox = el('div', 'talk-face');
  private readonly name = el('p', 'talk-name');
  private readonly text = el('p', { class: 'talk-text', attrs: { 'aria-hidden': 'true' } });
  /** 화면 낭독기가 읽을 글. 글자가 하나씩 나오는 쪽은 토막으로 읽히므로 한 번에 넣어 준다 */
  private readonly aloud = el('p', { class: 'aloud', attrs: { 'aria-live': 'polite' } });
  private readonly picks = el('div', 'talk-picks');
  private readonly next = el('i', { class: 'talk-next', attrs: { 'aria-hidden': 'true' } });
  private readonly skip = button([keycap('Esc'), '건너뛴다'], () => this.jump(), 'talk-skip');
  /** 지금 줄을 다 보여 주거나 다음 줄로 넘기는 일 */
  private advance: (() => void) | null = null;
  private skipping = false;
  private timer = 0;

  constructor(private readonly stage: TalkStage) {
    this.root.append(this.faceBox, el('div', 'talk-body', this.name, this.text, this.picks), this.next, this.skip, this.aloud);
    this.root.addEventListener('click', (e) => {
      if (!(e.target instanceof Element) || !e.target.closest('button')) this.tap();
    });
  }

  get open(): boolean {
    return !this.root.hidden;
  }

  /** 남은 글자를 다 보이거나 다음 말로 넘긴다 */
  tap(): void {
    if (this.open) this.advance?.();
  }

  /** 장면을 끝까지 보여 준다. 고른 답의 깃발을 flag로 알린다 */
  async play(steps: Step[], me: Hero, flag: (name: string) => void): Promise<void> {
    this.skipping = false;
    this.skip.hidden = false;
    try {
      await this.run(steps, me, flag);
    } finally {
      this.show(false);
    }
  }

  private bust(who: Speaker, me: Hero, mood?: string): HTMLElement {
    if (who !== 'me' && who !== 'mirror') return bust(who, mood, this.stage.dressOf(who));
    const mine = bust(me.cls, mood, this.stage.dressOf('me'));
    // 내 얼굴을 한 산군은 빛깔이 어딘가 다르다
    mine.classList.toggle('mirror', who === 'mirror');
    return mine;
  }

  /** 상자는 할 말이 있을 때 나타난다. 기다림으로 시작하는 장면에서 앞 장면의 글이 보이지 않게 한다 */
  private show(on: boolean): void {
    if (on === this.open) return;
    this.root.hidden = !on;
    this.stage.talking(on);
    if (on) return;
    this.stage.speaker(null);
    this.advance = null;
  }

  /** 연출이 나오는 동안 상자를 비운다. 지도를 덮는 가로 화면에서는 상자째 감춘다 */
  private async clear(work: () => Promise<void>): Promise<void> {
    this.root.classList.add('bare');
    if (this.open) this.stage.bare(true);
    try {
      await work();
    } finally {
      this.root.classList.remove('bare');
      if (this.open) this.stage.bare(false);
    }
  }

  /** 마을 사람이 건네는 짧은 말. 얼굴 그림이 없는 사람은 이름만 나온다 */
  async chat(name: string, lines: readonly string[], face: Faced | null, mood?: string): Promise<void> {
    this.skipping = false;
    this.skip.hidden = lines.length < 2;
    for (const [i, text] of lines.entries()) await this.line('say', name, text, face ? bust(face, mood, this.stage.dressOf(face)) : null, (face && VOICE[face]) ?? ['type_mid', 1], i === 0 ? face : null);
    this.show(false);
  }

  key(e: KeyboardEvent): boolean {
    const k = keyOf(e);
    if (k === 'escape') {
      this.jump();
      return true;
    }
    // Tab으로 고른 단추는 브라우저가 누르게 둔다
    if (document.activeElement === this.skip && (k === 'enter' || k === ' ')) return false;
    if (this.picks.childElementCount > 0) {
      const all = [...this.picks.querySelectorAll('button')];
      if (k >= '1' && k <= '9') {
        // 누른 채로 있으면 다음 물음의 답까지 고른다
        if (!e.repeat) all[Number(k) - 1]?.click();
        return true;
      }
      if (k === 'arrowdown' || k === 'arrowup') {
        const i = all.indexOf(document.activeElement as HTMLButtonElement);
        all[(i + (k === 'arrowdown' ? 1 : -1) + all.length) % all.length]?.focus();
        return true;
      }
      // 누른 채로 있는 Enter가 답을 고르지 않게 한다
      return e.repeat;
    }
    if (k !== 'enter' && k !== ' ' && k !== 'z' && k !== 'arrowdown') return false;
    if (!e.repeat) this.advance?.();
    return true;
  }

  private jump(): void {
    if (this.skip.hidden) return;
    this.skipping = true;
    this.advance?.();
    this.advance?.();
  }

  private async run(steps: Step[], me: Hero, flag: (name: string) => void): Promise<void> {
    for (const s of steps) {
      switch (s.t) {
        case 'say':
          await this.line('say', speakerName(s.who, me), s.text, this.bust(s.who, me, s.mood), VOICE[s.who], s.who);
          break;
        case 'tell':
          await this.line('tell', '', s.text, null);
          break;
        case 'shout':
          if (!this.skipping) this.stage.sfx('chat');
          await this.line('shout', s.name, s.text, null, ['type_mid', 1]);
          break;
        case 'ask': {
          const was = this.skipping;
          const picked = await this.choose(s.options.map((o) => (o.gesture ? `(${o.text})` : o.text)));
          // 건너뛰던 사람과 고르는 동안 건너뛰기를 누른 사람은 고른 뒤에도 이어서 건너뛴다
          this.skipping ||= was;
          const o = s.options[picked]!;
          if (!this.skipping) this.stage.reply(o);
          if (o.flag) flag(o.flag);
          if (o.then) await this.run(o.then, me, flag);
          break;
        }
        case 'either':
          throw new Error('추리지 않은 대본입니다');
        case 'wait':
          if (!this.skipping) await new Promise((ok) => setTimeout(ok, s.ms));
          break;
        case 'emote':
          if (!this.skipping) this.stage.emote(s.who, s.kind);
          break;
        case 'sfx':
          if (!this.skipping) this.stage.sfx(s.name);
          break;
        case 'music':
          this.stage.music(s.name);
          break;
        case 'shake':
          if (!this.skipping) this.stage.shake();
          break;
        case 'flash':
          if (!this.skipping) this.stage.flash();
          break;
        case 'jingle':
          if (!this.skipping) this.stage.jingle(s.name);
          break;
        case 'gather':
          await this.clear(() => this.stage.gather(s.wave, this.skipping));
          break;
        case 'arrive':
          await this.stage.arrive(s.who, this.skipping);
          break;
        case 'cheer':
          await this.clear(() => this.stage.cheer(s.lines, this.skipping));
          break;
        case 'dark':
          this.stage.dark(s.on);
          break;
        case 'show':
          await this.clear(() => this.stage.show(s.what, this.skipping));
          break;
      }
    }
  }

  private line(kind: string, name: string, text: string, face: HTMLElement | null, voice?: [string, number], who: Speaker | null = null): Promise<void> {
    this.root.dataset.kind = kind;
    this.picks.replaceChildren();
    this.faceBox.replaceChildren(...(face ? [face] : []));
    this.name.textContent = name;
    this.next.classList.remove('on');
    // 건너뛰다가 고르는 말에서 멈추면 바로 앞의 말이 위에 보여야 한다
    if (this.skipping) {
      this.text.textContent = text;
      if (who) this.stage.speaker(who);
      return Promise.resolve();
    }
    this.aloud.textContent = name ? `${name}: ${text}` : text;
    // 글자가 하나씩 나와도 줄이 흔들리지 않게 뒤에 올 글자를 미리 투명하게 깔아 둔다
    const seen = el('span');
    const rest = el('span', 'unseen', text);
    this.text.replaceChildren(seen, rest);
    this.show(true);
    if (who) this.stage.speaker(who);
    return new Promise((ok) => {
      const chars = [...text];
      let i = 0;
      const finish = (): void => {
        clearTimeout(this.timer);
        seen.textContent = text;
        rest.textContent = '';
        this.next.classList.add('on');
        this.advance = () => {
          this.advance = null;
          this.next.classList.remove('on');
          ok();
        };
      };
      const tick = (): void => {
        if (i >= chars.length) {
          finish();
          return;
        }
        const c = chars[i]!;
        i += 1;
        seen.textContent = chars.slice(0, i).join('');
        rest.textContent = chars.slice(i).join('');
        if (voice && i % 2 === 1 && c.trim() && !PAUSE[c]) this.stage.sfx(voice[0], voice[1] * (0.96 + Math.random() * 0.08));
        this.timer = window.setTimeout(tick, PACE * (PAUSE[c] ?? 1));
      };
      this.advance = finish;
      tick();
    });
  }

  private choose(options: string[]): Promise<number> {
    // 건너뛰는 중이어도 고르는 말은 직접 고르게 한다
    this.skipping = false;
    this.root.dataset.kind = 'ask';
    this.next.classList.remove('on');
    this.advance = null;
    this.show(true);
    const asked = performance.now();
    return new Promise((ok) => {
      this.picks.replaceChildren(...options.map((o, i) => button(o, () => {
        if (performance.now() - asked < GUARD) return;
        this.picks.replaceChildren();
        ok(i);
      }, 'btn')));
      this.picks.querySelector('button')?.focus({ preventScroll: true });
    });
  }
}
