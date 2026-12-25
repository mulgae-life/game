import { artsOf, knownSkills, slotSkill, statsOf, titleOf } from '../core/party';
import { useOnField, wearCharm, type Run } from '../core/run';
import type { CharmId, Gear, Hero, ItemId, SkillId } from '../core/types';
import { ARTS, CLASSES, RANK_LEVELS, SLOTS } from '../data/classes';
import { CHARMS, FORGE_MAX } from '../data/gear';
import { ITEMS } from '../data/items';
import { MASTERY_NAMES, SKILLS } from '../data/skills';
import { button, el, icon, keepFocus, uiSound } from './dom';
import { face, heroSprite } from './sprite';
import { GEAR_ICON, gearStats, josa } from './words';
import { closeFoot, openWindow } from './window';

function gearLine(h: Hero, slot: 'weapon' | 'armor'): HTMLElement {
  const g: Gear | null = h[slot];
  const lv = h.forge[slot];
  return el('div', 'gear', icon(GEAR_ICON[h.cls][slot]), el('div', '', el('p', g ? `gear-name r${g.rarity}` : 'gear-name', g ? g.name : slot === 'weapon' ? '맨손' : '맨몸', lv > 0 && el('span', 'forged', ` ${lv >= FORGE_MAX ? '끝까지 벼림' : `${lv}단`}`)), g && el('p', 'gear-sub', gearStats(g))));
}

type Tab = 'body' | 'skills' | 'charm';
const TABS: [Tab, string][] = [['body', '능력'], ['skills', '기술'], ['charm', '노리개']];

/** 인물 창. 능력과 장비를 보고, 전투에 들고 갈 기술과 노리개를 고르고, 고기와 동동주를 먹인다 */
export function heroWindow(run: Run, first: string, onChange: () => void, page: Tab = 'body'): Promise<void> {
  return openWindow<void>({
    title: '인물',
    cls: 'hero-window',
    key: 'i',
    escape: { value: undefined },
    fill: (close) => {
      let uid = first;
      let tab: Tab = page;
      /** 갈아 끼우려고 고른 기술 자리 */
      let at: number | null = null;
      const people = el('div', { class: 'tabs', attrs: { role: 'tablist', 'aria-label': '일행' } });
      const pages = el('div', { class: 'tabs text', attrs: { role: 'tablist' } });
      const body = el('div', 'stack');
      const redraw = (): void => keepFocus(draw);
      const changed = (): void => {
        onChange();
        redraw();
      };

      const bodyPage = (h: Hero): HTMLElement[] => {
        const s = statsOf(h);
        const stat = (name: string, value: string): HTMLElement => el('li', '', el('span', '', name), el('b', '', value));
        const feed = (id: Extract<ItemId, 'meat' | 'wine'>): HTMLElement => {
          const b = button([icon(ITEMS[id].icon), `${ITEMS[id].name} ${run.bag[id]}개`], () => {
            if (useOnField(run, id, h.uid)) uiSound(id === 'meat' ? 'eat' : 'drink');
            changed();
          });
          b.dataset.sound = 'none';
          b.disabled = run.bag[id] === 0 || (id === 'meat' ? h.hp >= s.maxHp : h.mp >= s.maxMp);
          return b;
        };
        const next = h.rank < 2 ? CLASSES[h.cls].ranks[h.rank as 0 | 1] : null;
        return [
          el('ul', 'stats', stat('체력', `${h.hp}/${s.maxHp}`), stat('마력', `${h.mp}/${s.maxMp}`), stat('공격', String(s.atk)), stat('방어', String(s.def)), stat('빠르기', String(s.spd)), stat('치명타', `${s.crit}%`), s.leech > 0 && stat('흡혈', `${s.leech}%`), s.power > 0 && stat('기술 위력', `+${s.power}%`)),
          gearLine(h, 'weapon'), gearLine(h, 'armor'),
          ...artsOf(h).map((a) => el('p', 'gear-sub', el('b', '', ARTS[a].name), ` ${ARTS[a].desc}`)),
          next && el('p', 'gear-sub', h.level >= RANK_LEVELS[h.rank as 0 | 1] ? `서당에서 ${josa(next.name, '으로', '로')} 승급할 수 있다` : `${RANK_LEVELS[h.rank as 0 | 1]}레벨이 되면 서당에서 ${josa(next.name, '이', '가')} 된다`),
          el('div', 'window-foot', feed('meat'), feed('wine')),
        ].filter((x): x is HTMLElement => x instanceof HTMLElement);
      };

      const skillLine = (h: Hero, id: SkillId, act: HTMLElement | null): HTMLElement => {
        const k = SKILLS[id];
        const lv = MASTERY_NAMES[(h.mastery[id]?.lv ?? 1) as 1 | 2 | 3 | 4];
        const known = k.learn <= h.level;
        return el('li', known ? '' : 'locked', icon(k.icon), el('div', '', el('p', '', el('b', '', k.name), el('span', 'info-note', known ? lv : `${k.learn}레벨에 배운다`)), el('p', 'gear-sub', k.desc)), act);
      };

      const skillsPage = (h: Hero): HTMLElement[] => {
        const known = knownSkills(h.cls, h.level);
        const spare = CLASSES[h.cls].skills.filter((id) => !h.slots.includes(id));
        const cells = Array.from({ length: SLOTS }, (_, i) => {
          const id = h.slots[i];
          const b = button(id ? [icon(SKILLS[id].icon), el('span', '', SKILLS[id].name)] : [el('span', '', '빈 자리')], () => {
            at = at === i ? null : i;
            redraw();
          }, 'slot');
          b.dataset.sound = 'move';
          b.setAttribute('aria-pressed', String(at === i));
          b.disabled = !id && known.length <= h.slots.length;
          return b;
        });
        const put = (id: SkillId): HTMLElement | null => {
          if (!known.includes(id)) return null;
          const b = button('끼운다', () => {
            slotSkill(h, at ?? h.slots.length - 1, id);
            h.picked = true;
            at = null;
            uiSound('equip');
            changed();
          });
          b.dataset.sound = 'none';
          return b;
        };
        return [
          el('p', 'gear-sub', at === null ? '전투에 들고 갈 기술 넷이다. 바꿀 자리를 누른다.' : '아래에서 그 자리에 끼울 기술을 고른다.'),
          el('div', 'slots', ...cells),
          el('ul', 'skills', ...(at !== null && h.slots[at] ? [] : h.slots.map((id) => skillLine(h, id, null))), ...spare.map((id) => skillLine(h, id, at === null ? null : put(id)))),
        ];
      };

      const charmPage = (h: Hero): HTMLElement[] => {
        if (run.charms.length === 0) return [el('p', '', '아직 노리개가 없다. 사냥터의 주인이 하나씩 갖고 있다.')];
        const row = (id: CharmId): HTMLElement => {
          const c = CHARMS[id];
          const who = run.party.find((x) => x.charm === id);
          const mine = who?.uid === h.uid;
          const b = button(mine ? '뗀다' : '단다', () => {
            wearCharm(run, h.uid, mine ? null : id);
            uiSound('equip');
            changed();
          }, mine ? 'btn main' : 'btn');
          b.dataset.sound = 'none';
          return el('div', 'goods', icon(c.icon), el('div', '', el('p', '', c.name, who && !mine && el('span', 'info-note', ` ${who.name}`)), el('p', 'gear-sub', c.desc)), b);
        };
        return [el('p', 'gear-sub', '한 사람에 하나씩 단다. 다른 사람 것을 고르면 서로 바꾼다.'), ...run.charms.map(row)];
      };

      const draw = (): void => {
        const h = run.party.find((x) => x.uid === uid) ?? run.party[0]!;
        people.replaceChildren(
          ...run.party.map((x) => {
            const t = button([face(x.cls, x.rank)], () => {
              uid = x.uid;
              at = null;
              redraw();
            }, 'tab');
            t.dataset.sound = 'move';
            t.setAttribute('role', 'tab');
            t.setAttribute('aria-label', x.name);
            t.setAttribute('aria-selected', String(x === h));
            return t;
          }),
        );
        pages.replaceChildren(
          ...TABS.map(([id, name]) => {
            const t = button(name, () => {
              tab = id;
              at = null;
              redraw();
            }, 'tab');
            t.dataset.sound = 'move';
            t.setAttribute('role', 'tab');
            t.setAttribute('aria-selected', String(id === tab));
            return t;
          }),
        );
        const card = el('div', 'hero-card', heroSprite(h.cls, 'idle', h.rank), el('div', '', el('b', '', h.name), el('p', '', `${titleOf(h)} ${h.level}레벨`), el('span', 'bar bar-exp', el('i', { class: 'fill', style: { width: `${h.exp}%` } })), el('p', 'gear-sub', `다음 레벨까지 ${100 - h.exp}`), h.charm && el('p', 'gear-sub', icon(CHARMS[h.charm].icon), CHARMS[h.charm].name)));
        body.replaceChildren(el('div', 'stack', people, card, pages), el('div', 'stack', ...(tab === 'body' ? bodyPage(h) : tab === 'skills' ? skillsPage(h) : charmPage(h))));
      };
      draw();
      return [body, closeFoot(() => close(undefined))];
    },
  });
}
