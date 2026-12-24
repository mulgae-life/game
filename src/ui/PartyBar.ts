import { HERO_ROW } from '../assets';
import { statsOf } from '../core/party';
import type { ClassId, Hero, StatusId, Unit } from '../core/types';
import { CLASSES } from '../data/classes';
import { button, el, icon } from './dom';

export interface Vital {
  uid: string;
  cls: ClassId;
  name: string;
  level: number;
  exp: number;
  hp: number;
  maxHp: number;
  mp: number;
  maxMp: number;
  status: StatusId[];
}

export function heroVital(h: Hero): Vital {
  const s = statsOf(h);
  return { uid: h.uid, cls: h.cls, name: h.name, level: h.level, exp: h.exp, hp: h.hp, maxHp: s.maxHp, mp: h.mp, maxMp: s.maxMp, status: [] };
}

export function unitVital(u: Unit): Vital {
  return { uid: u.uid, cls: u.cls!, name: u.name, level: u.level, exp: u.exp, hp: u.hp, maxHp: u.maxHp, mp: u.mp, maxMp: u.maxMp, status: Object.keys(u.status) as StatusId[] };
}

export const face = (cls: ClassId): HTMLElement => el('i', { class: 'face', style: { '--row': String(HERO_ROW[cls]) }, attrs: { 'aria-hidden': 'true' } });

const MARKS: Partial<Record<StatusId, string>> = { double: 's_double', hide: 's_hide', curse: 's_curse', stun: 's_stun', poison: 's_poison', vajra: 's_vajra', charm: 's_charm' };

interface Cell {
  root: HTMLButtonElement;
  level: HTMLElement;
  hpText: HTMLElement;
  hp: HTMLElement;
  mp: HTMLElement;
  exp: HTMLElement;
  marks: HTMLElement;
  v: Vital;
}

/** 파티의 체력과 마력. 전투에서는 회복 대상을 고르는 자리도 된다 */
export class PartyBar {
  readonly root = el('div', { class: 'party', attrs: { role: 'group', 'aria-label': '파티' } });
  private cells = new Map<string, Cell>();

  constructor(private readonly onTap: (uid: string) => void) {}

  set(list: Vital[]): void {
    const same = list.length === this.cells.size && list.every((v) => this.cells.has(v.uid));
    if (!same) {
      this.cells.clear();
      this.root.replaceChildren(...list.map((v) => this.build(v)));
      this.root.dataset.count = String(list.length);
    }
    for (const v of list) this.patch(v.uid, v);
  }

  patch(uid: string, part: Partial<Vital>): void {
    const c = this.cells.get(uid);
    if (!c) return;
    const v = Object.assign(c.v, part);
    const share = (now: number, max: number): string => `${Math.max(0, Math.min(100, (now / Math.max(1, max)) * 100))}%`;
    c.level.textContent = String(v.level);
    c.hpText.textContent = String(v.hp);
    c.hp.style.width = share(v.hp, v.maxHp);
    c.mp.style.width = share(v.mp, v.maxMp);
    c.exp.style.width = share(v.exp, 100);
    c.root.classList.toggle('low', v.hp > 0 && v.hp < v.maxHp * 0.3);
    c.root.classList.toggle('down', v.hp <= 0);
    c.root.setAttribute('aria-label', `${v.name}, ${CLASSES[v.cls].name} ${v.level}레벨, 체력 ${v.hp}/${v.maxHp}, 마력 ${v.mp}/${v.maxMp}`);
    if (part.status) c.marks.replaceChildren(...v.status.flatMap((s) => (MARKS[s] ? [icon(MARKS[s])] : [])));
  }

  status(uid: string): StatusId[] {
    return this.cells.get(uid)?.v.status ?? [];
  }

  /** 지금 명령을 받을 사람 */
  turn(uid: string | null): void {
    for (const [id, c] of this.cells) c.root.classList.toggle('turn', id === uid);
  }

  /** 회복처럼 동료에게 쓰는 명령의 대상 표시 */
  choose(uids: string[], pointed: string | null): void {
    for (const [id, c] of this.cells) {
      c.root.classList.toggle('can', uids.includes(id));
      c.root.classList.toggle('aimed', id === pointed && uids.includes(id));
    }
  }

  private build(v: Vital): HTMLElement {
    const level = el('b', 'mate-lv');
    const hpText = el('span', 'mate-hp');
    const hp = el('i', 'fill');
    const mp = el('i', 'fill');
    const exp = el('i', 'fill');
    const marks = el('span', 'marks');
    const root = button(
      [
        face(v.cls),
        el('span', 'mate-top', el('span', 'mate-name', v.name), level, hpText),
        el('span', 'bar bar-hp', hp),
        el('span', 'bar bar-mp', mp),
        el('span', 'bar bar-exp', exp),
        marks,
      ],
      () => this.onTap(v.uid),
      'mate',
    );
    this.cells.set(v.uid, { root, level, hpText, hp, mp, exp, marks, v: { ...v } });
    return root;
  }
}
