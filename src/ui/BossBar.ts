import { boardOf, partAt, sheetOf, stepOf } from '../core/battle';
import type { StatusId, Unit } from '../core/types';
import { MOBS } from '../data/mobs';
import { statusOf } from '../data/status';
import { el, icon } from './dom';
import { josa } from './words';

/** 왕마다 다른 것을 겨루는 눈금 */
export interface Dial {
  name: string;
  now: number;
  most: number;
  /** 가운데에서 시작해 이쪽과 저쪽으로 밀고 밀린다 */
  tug?: true;
  /** 차오를수록 위험하다 */
  hot?: true;
  /** 이 칸들에 머물면 좋다. 처음과 끝 */
  zone?: readonly [number, number];
  /** 가운데에서 이쪽(왼쪽)과 저쪽으로 기운다. 가운데부터 그 자리까지 찬다. 두 쪽의 이름이다 */
  sways?: readonly [near: string, far: string];
  /** 서로 따낸 판을 나란히 센다. 왕이 따낸 수다 */
  against?: number;
  /** 고리를 도는 두 말. 우리 말은 now에, 왕의 말은 여기에 있다 */
  rival?: number;
  /** 앞으로 할 일을 칸마다 적은 차례표. 빠진 칸은 null이다. 이때 now는 지금 하는 칸이다 */
  sheet?: ({ mark: string; name: string; worst: boolean } | null)[];
}
export function dialOf({ mob, mem }: Pick<Unit, 'mob' | 'mem'>): Dial | null {
  const rule = mob && MOBS[mob].rule;
  const now = mem.gauge ?? 0;
  switch (rule?.kind) {
    case 'duel':
      return { name: '칼끝', now, most: rule.sways };
    case 'shove':
      return { name: '모래판', now, most: rule.steps, tug: true, hot: true };
    case 'song':
      return { name: '흥', now, most: rule.joy };
    case 'blaze':
      return { name: '불길', now, most: rule.bursts, hot: true };
    case 'feast':
      return { name: '밥그릇', now, most: rule.most, hot: true };
    case 'hoard':
      return { name: '배', now, most: rule.cells, hot: true };
    case 'turncoat':
      return { name: '변덕', now, most: rule.flips };
    case 'hex':
      return { name: '저주', now, most: rule.layers };
    case 'loan':
      return { name: '장부', now, most: rule.cells };
    case 'lesson':
      return { name: '도장', now, most: rule.marks };
    case 'climb':
      return { name: '폭포', now, most: rule.top, hot: true };
    case 'bout':
      return { name: '판', now, most: rule.bouts };
    case 'wheel':
      // 마지막 칸이 빈칸이라 눈금이 다 차면 굴러떨어진다
      return { name: '물레', now, most: rule.slots.length - 1 };
    case 'kite':
      return { name: '줄', now, most: rule.top, zone: rule.sweet };
    case 'riddle':
      return { name: '정답', now, most: rule.marks };
    case 'yut': {
      const { ours, theirs } = boardOf({ mem }, rule);
      return { name: '윷판', now: ours, most: rule.cells, rival: theirs };
    }
    case 'yarn':
      return { name: '털', now, most: rule.coats };
    case 'hands':
      return { name: '판', now, most: rule.rounds, against: mem.lost ?? 0 };
    case 'tilt':
      return { name: '기울기', now, most: rule.edge, sways: ['앞', '뒤'] };
    case 'fetch':
      return { name: '공', now, most: rule.tires };
    case 'oracle':
      return { name: '주머니', now, most: rule.bags };
    case 'race':
      return { name: '거리', now, most: rule.far, hot: true };
    case 'deaf':
      return { name: '말', now, most: rule.words };
    case 'toll':
      return { name: '떡', now, most: rule.most };
    case 'beat':
      return { name: '판', now, most: rule.rounds };
    case 'lag':
      return { name: '오류', now, most: rule.errors };
    case 'program':
      return { name: '차례', now: stepOf({ mem }, rule), most: rule.slots, sheet: sheetOf({ mem }, rule).map((_, i) => ((part) => (part ? { mark: part.mark, name: part.name, worst: part.skill === rule.worst } : null))(partAt({ mem }, rule, i))) };
    case 'redlight':
      return { name: '몰래', now, most: rule.streak };
    case 'avalanche':
      return { name: '눈', now, most: rule.top, hot: true };
    case 'thirst':
      return { name: '가뭄', now, most: rule.dry };
    case 'stars':
      return { name: '별', now, most: rule.top };
    case 'patch':
      return { name: '얼룩', now, most: rule.bugs };
    case 'boast':
      return { name: '빳빳함', now, most: rule.most, hot: true };
    case 'guises':
      // 둔갑을 모두 풀기 전에는 두를 그림자가 없다
      return mem.stage ? { name: '그림자', now, most: rule.masks.length } : null;
    default:
      return null;
  }
}

/** 주인의 체력. 숫자까지 보여 주어 마지막 싸움에서 쇠껍질이 열에 아홉 떨어져 나가는 것을 볼 수 있다 */
export class BossBar {
  readonly root = el('div', { class: 'boss-bar', attrs: { hidden: '', role: 'status' } });
  private readonly name = el('b');
  private readonly digits = el('span', 'boss-digits');
  private readonly fill = el('i', 'fill');
  private readonly ghost = el('i', 'fill ghost');
  private readonly marks = el('span', 'boss-marks');
  /** 껍데기가 막아 줄 남은 수 */
  private readonly plates = el('span', 'boss-shell');
  private readonly scale = el('span', 'boss-dial');
  private readonly call = el('span', { class: 'boss-call', attrs: { 'aria-hidden': 'true' } });
  private readonly job = el('p', { class: 'boss-mend', attrs: { hidden: '' } });
  private readonly jobShare = el('b');
  private readonly jobFill = el('i', 'fill');
  /** 왕이 묻는 말. 답을 고르는 동안 늘 보인다 */
  private readonly quiz = el('p', { class: 'boss-quiz', attrs: { hidden: '' } });
  private list: StatusId[] = [];
  private hp = 0;
  private maxHp = 1;
  /** 여기까지 깎으면 다음 모습이 된다. 숫자는 그때까지 남은 만큼이다 */
  private brink = 0;

  constructor() {
    this.job.append('쇠껍질이 깨지는 중', el('span', 'bar', this.jobFill), this.jobShare);
    this.root.append(el('p', 'boss-top', this.name, this.plates, this.scale, el('span', 'boss-room', this.marks, this.call), this.digits), el('span', 'bar bar-hp', this.ghost, this.fill), this.job, this.quiz);
  }

  /** 쇠껍질이 깨진 만큼. 다 깨졌거나 깰 것이 없으면 null */
  mend(share: number | null): void {
    this.job.hidden = share === null;
    const text = `${Math.round((share ?? 0) * 100)}%`;
    this.jobFill.style.width = text;
    this.jobShare.textContent = text;
  }

  /** 왕이 이번 턴에 묻는 말. 묻는 왕이 아니면 null */
  ask(text: string | null): void {
    this.quiz.hidden = text === null;
    this.quiz.textContent = text;
  }

  /** 싸우다 이름이 바뀌는 왕이 있다 */
  title(name: string): void {
    if (this.name.textContent !== name) this.name.textContent = name;
  }

  show(name: string, hp: number, maxHp: number): void {
    this.title(name);
    this.root.hidden = false;
    this.status([]);
    this.shell(0);
    this.dial(null);
    this.ask(null);
    this.mend(null);
    this.ghost.style.width = '100%';
    this.set(hp, maxHp, 0);
  }

  /** 삼킨 모습마다 막대를 나눈다 */
  parts(n: number): void {
    this.root.classList.toggle('parted', n > 1);
    this.root.style.setProperty('--parts', String(n));
  }

  hide(): void {
    this.root.hidden = true;
  }

  set(hp: number, maxHp = this.maxHp, brink = this.brink): void {
    this.hp = hp;
    this.maxHp = maxHp;
    this.brink = brink;
    const share = `${Math.max(0, Math.min(100, (hp / maxHp) * 100))}%`;
    this.fill.style.width = share;
    this.ghost.style.width = share;
    this.digits.replaceChildren(String(Math.max(0, hp - brink)));
  }

  /** 기술 이름을 막대 안에 잠깐 띄운다. 따로 띄우면 그 아래의 피해 숫자와 예고를 가린다 */
  shout(text: string, sub: string, ms: number): void {
    this.call.replaceChildren(el('b', '', text), ...(sub ? [el('span', '', sub)] : []));
    for (const a of this.call.getAnimations()) a.cancel();
    this.call.animate([{ opacity: 1, filter: 'brightness(1.8)' }, { opacity: 1, filter: 'none', offset: 0.2 }, { opacity: 1, offset: 0.8 }, { opacity: 0 }], { duration: ms, fill: 'forwards' });
  }

  shell(left: number): void {
    this.plates.replaceChildren(...Array.from({ length: left }, () => el('i')));
    if (left > 0) this.plates.setAttribute('aria-label', `껍데기 ${left}겹`);
    else this.plates.removeAttribute('aria-label');
  }

  dial(d: Dial | null): void {
    this.scale.replaceChildren();
    if (!d) return;
    const { name, now, most, tug, sways, against, hot, zone, rival, sheet } = d;
    this.scale.classList.toggle('listed', sheet !== undefined);
    this.scale.classList.toggle('racing', rival !== undefined);
    this.scale.classList.toggle('sided', against !== undefined || sways !== undefined);
    this.scale.classList.toggle('hot', hot === true && now >= most - 1);
    if (sheet) {
      const cells = sheet.map((part, i) => el('i', [i === now && 'on', i < now && 'past', part?.worst && 'worst'].filter(Boolean).join(' '), part?.mark ?? '×'));
      this.scale.append(el('span', { attrs: { 'aria-hidden': 'true' } }, name), ...cells, el('span', 'aloud', `${name}표 ${most}칸 가운데 ${now + 1}칸째. ${sheet.map((part) => part?.name ?? '빠짐').join(', ')}`));
      return;
    }
    if (rival !== undefined) {
      const cells = Array.from({ length: most }, (_, i) => el('i', [i === 0 && 'mid', i === now && 'on', i === rival && 'foe'].filter(Boolean).join(' '), i === now ? '우' : i === rival && '신'));
      this.scale.append(el('span', { attrs: { 'aria-hidden': 'true' } }, name), ...cells, el('span', 'aloud', `${name} ${most}칸. 우리 말은 ${now}칸, 신의 말은 ${rival}칸에 있다`));
      return;
    }
    if (against !== undefined) {
      const row = (n: number, who: string): HTMLElement[] => Array.from({ length: most }, (_, i) => el('i', i < n ? who : ''));
      this.scale.append(el('span', { attrs: { 'aria-hidden': 'true' } }, '우리'), ...row(now, 'on'), el('span', { attrs: { 'aria-hidden': 'true' } }, '신'), ...row(against, 'foe'), el('span', 'aloud', `${name}. ${most}판을 먼저 따면 이긴다. 우리 ${now}, 신 ${against}`));
      return;
    }
    if (sways) {
      const pips = Array.from({ length: most * 2 + 1 }, (_, i) => el('i', [i === most && 'mid', i !== most && (i - most) * -Math.sign(now) > 0 && Math.abs(i - most) <= Math.abs(now) && 'on'].filter(Boolean).join(' ')));
      this.scale.append(el('span', { attrs: { 'aria-hidden': 'true' } }, sways[0]), ...pips, el('span', { attrs: { 'aria-hidden': 'true' } }, sways[1]), el('span', 'aloud', `${name} ${now === 0 ? '한가운데' : `${josa(sways[now > 0 ? 0 : 1], '으로', '로')} ${most}칸 가운데 ${Math.min(most, Math.abs(now))}칸`}`));
      return;
    }
    // 왕은 오른쪽에 서서 왼쪽으로 다가온다
    const on = (i: number): boolean => (tug ? i === most - now : i < now);
    const pips = Array.from({ length: tug ? most * 2 + 1 : most }, (_, i) => el('i', [on(i) && 'on', tug && i === most && 'mid', zone && i >= zone[0] - 1 && i < zone[1] && 'zone'].filter(Boolean).join(' ')));
    const says = tug ? (now === 0 ? '한가운데' : `${Math.abs(now)}걸음 ${now > 0 ? '다가옴' : '밀려남'}`) : `${most}칸 가운데 ${now}칸`;
    this.scale.append(el('span', { attrs: { 'aria-hidden': 'true' } }, name), ...pips, el('span', 'aloud', `${name} ${says}`));
  }

  mark(s: StatusId, on: boolean): void {
    this.status(on ? [...this.list.filter((x) => x !== s), s] : this.list.filter((x) => x !== s));
  }

  status(list: StatusId[]): void {
    this.list = list;
    this.marks.replaceChildren(...list.flatMap((s) => statusOf(s).icon ?? []).slice(0, 5).map((m) => icon(m)));
  }

  /**
   * 쇠껍질이 벗겨지며 체력 끝의 0 하나가 떨어져 나간다. 숫자를 화면 가운데로 크게 옮겨 보이고, 떨어진 0은 to에 부딪혀 깨진다.
   * to는 화면 왼쪽 위에서 잰 CSS 픽셀, beat는 소리와 흔들림을 맡는다
   */
  async dropZero(calm: boolean, to: { x: number; y: number }, beat: (what: 'loose' | 'hit') => void): Promise<void> {
    // 막대가 든 윗줄이 아니라 싸움판 전체를 어둡게 덮는다
    const over = this.root.closest<HTMLElement>('.over')!;
    const text = String(this.hp);
    const rest = el('b', '', text.slice(0, -1));
    const zero = el('b', 'zero', text.slice(-1));
    const big = el('div', { class: 'zero-big', attrs: { 'aria-hidden': 'true' } }, rest, zero);
    const veil = el('i', 'zero-veil');
    over.append(veil, big);
    const box = over.getBoundingClientRect();
    const small = this.digits.getBoundingClientRect();
    this.digits.style.visibility = 'hidden';
    const play = (e: Element, frames: Keyframe[], duration: number, easing = 'ease-out'): Promise<unknown> => e.animate(frames, { duration, easing, fill: 'forwards' }).finished;
    void play(veil, [{ opacity: 0 }, { opacity: 0.65 }], 300);
    if (calm) {
      await play(big, [{ opacity: 0 }, { opacity: 1 }], 300);
      await pause(700);
      beat('hit');
      await play(zero, [{ opacity: 1 }, { opacity: 0 }], 900);
      await pause(500);
      await play(big, [{ opacity: 1 }, { opacity: 0 }], 300);
    } else {
      const place = big.getBoundingClientRect();
      const home = `translate(${small.left + small.width / 2 - place.left - place.width / 2}px, ${small.top + small.height / 2 - place.top - place.height / 2}px) scale(0.25)`;
      await play(big, [{ transform: home }, { transform: 'none' }], 420, 'cubic-bezier(.2,.8,.3,1.1)');
      await pause(620);
      beat('loose');
      await play(zero, [0, 9, -7, 11, -12, 16].map((deg) => ({ transform: `rotate(${deg}deg)` })), 520, 'linear');
      const from = zero.getBoundingClientRect();
      const dx = box.left + to.x - from.left - from.width / 2;
      const dy = box.top + to.y - from.top - from.height / 2;
      await play(zero, [{ transform: 'rotate(16deg)' }, { transform: `translate(${dx * 0.35}px, ${Math.min(-18, dy * 0.2 - 30)}px) rotate(60deg)`, offset: 0.35 }, { transform: `translate(${dx}px, ${dy}px) rotate(260deg)` }], 560, 'ease-in');
      zero.style.visibility = 'hidden';
      beat('hit');
      void play(veil, [{ opacity: 0.65 }, { opacity: 0.25 }], 160);
      this.shatter(over, to);
      await play(rest, [{ filter: 'brightness(1)', transform: 'none' }, { filter: 'brightness(3) sepia(1)', transform: 'scale(1.12)', offset: 0.3 }, { filter: 'brightness(1)', transform: 'none' }], 520);
      await pause(420);
      await play(big, [{ transform: 'none', opacity: 1 }, { transform: home, opacity: 1, offset: 0.9 }, { transform: home, opacity: 0 }], 380, 'ease-in');
    }
    this.digits.style.visibility = '';
    this.digits.textContent = rest.textContent;
    big.remove();
    await play(veil, [{ opacity: getComputedStyle(veil).opacity }, { opacity: 0 }], 240);
    veil.remove();
  }

  /** 깨진 0의 조각이 사방으로 튄다 */
  private shatter(over: HTMLElement, at: { x: number; y: number }): void {
    for (let i = 0; i < 12; i++) {
      const s = el('i', { class: 'shard', style: { left: `${at.x}px`, top: `${at.y}px` } });
      over.append(s);
      const turn = (i / 12) * Math.PI * 2;
      const far = 44 + (i % 3) * 26;
      s.animate([{ transform: 'none', opacity: 1 }, { transform: `translate(${Math.cos(turn) * far}px, ${Math.sin(turn) * far + 40}px)`, opacity: 0 }], { duration: 620 + (i % 4) * 90, easing: 'cubic-bezier(.1,.7,.6,1)' }).finished.then(() => s.remove(), () => undefined);
    }
  }
}

const pause = (ms: number): Promise<void> => new Promise((ok) => setTimeout(ok, ms));
