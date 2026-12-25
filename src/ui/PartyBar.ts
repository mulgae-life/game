import { statsOf, titleOf } from '../core/party';
import type { ClassId, Hero, Rank, StatusId, Unit } from '../core/types';
import { button, el, icon } from './dom';
import { face } from './sprite';

export interface Vital {
  uid: string;
  cls: ClassId;
  rank: Rank;
  name: string;
  level: number;
  exp: number;
  hp: number;
  maxHp: number;
  mp: number;
  maxMp: number;
  status: StatusId[];
  /** 저승 명부에 적힌 획 */
  named: number;
}

export function heroVital(h: Hero): Vital {
  const s = statsOf(h);
  return { uid: h.uid, cls: h.cls, rank: h.rank, name: h.name, level: h.level, exp: h.exp, hp: h.hp, maxHp: s.maxHp, mp: h.mp, maxMp: s.maxMp, status: [], named: 0 };
}

export function unitVital(u: Unit): Vital {
  return { uid: u.uid, cls: u.cls!, rank: u.arts.length as Rank, name: u.name, level: u.level, exp: u.exp, hp: u.hp, maxHp: u.maxHp, mp: u.mp, maxMp: u.maxMp, status: Object.keys(u.status) as StatusId[], named: u.mem.named ?? 0 };
}

/** 상태마다의 작은 그림. 버티는 중처럼 보여 주지 않는 것은 뺀다 */
export const STATUS_ICON: Partial<Record<StatusId, string>> = {
  double: 's_double', hide: 's_hide', curse: 's_curse', stun: 's_stun', poison: 's_poison', vajra: 's_vajra', charm: 's_charm', burn: 's_burn', frost: 's_frost', taunt: 's_taunt', dodge: 's_dodge',
  vamp: 's_vamp', venom: 's_venom', echo: 's_echo', might: 's_might', fear: 's_fear', dragged: 's_dragged', eaten: 's_eaten', ward: 's_ward', broken: 's_broken',
};

interface Cell {
  root: HTMLButtonElement;
  level: HTMLElement;
  /** 지금과 가장 많을 때의 숫자. 넓은 화면에서만 뒤의 것과 마력까지 보인다 */
  hpText: [HTMLElement, HTMLElement];
  mpText: [HTMLElement, HTMLElement];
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
    const same = list.length === this.cells.size && list.every((v) => (['rank', 'cls', 'name'] as const).every((k) => this.cells.get(v.uid)?.v[k] === v[k]));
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
    c.hpText[0].textContent = String(v.hp);
    c.hpText[1].textContent = `/${v.maxHp}`;
    c.mpText[0].textContent = String(v.mp);
    c.mpText[1].textContent = `/${v.maxMp}`;
    c.hp.style.width = share(v.hp, v.maxHp);
    c.mp.style.width = share(v.mp, v.maxMp);
    c.exp.style.width = share(v.exp, 100);
    c.root.classList.toggle('low', v.hp > 0 && v.hp < v.maxHp * 0.3);
    c.root.classList.toggle('down', v.hp <= 0);
    c.root.setAttribute('aria-label', `${v.name}, ${titleOf(v)} ${v.level}레벨, 체력 ${v.hp}/${v.maxHp}, 마력 ${v.mp}/${v.maxMp}`);
    if (part.status || part.named !== undefined) {
      const marks = v.status.flatMap((s) => STATUS_ICON[s] ?? []);
      if (v.named > 0) marks.push(v.named > 1 ? 's_named2' : 's_named1');
      c.marks.replaceChildren(...marks.slice(0, 6).map((m) => icon(m)));
    }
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
    const pair = (): [HTMLElement, HTMLElement] => [el('span'), el('span', 'mate-max')];
    const hpText = pair();
    const mpText = pair();
    const hp = el('i', 'fill');
    const mp = el('i', 'fill');
    const exp = el('i', 'fill');
    const marks = el('span', 'marks');
    const root = button(
      [
        face(v.cls, v.rank),
        el('span', 'mate-top', el('span', 'mate-name', v.name), level, el('span', 'mate-hp', ...hpText), el('span', 'mate-mp', ...mpText)),
        el('span', 'bar bar-hp', hp),
        el('span', 'bar bar-mp', mp),
        el('span', 'bar bar-exp', exp),
        marks,
      ],
      () => this.onTap(v.uid),
      'mate',
    );
    this.cells.set(v.uid, { root, level, hpText, mpText, hp, mp, exp, marks, v: { ...v } });
    return root;
  }
}
