import { EXP_PER_LEVEL } from '../core/battle';
import { artsOf, awaited, knownSkills, slotSkill, statsOf, titleOf, wornBuild } from '../core/party';
import { helps, leader, lowerFlag, takeBuild, useOnField, wearCharm, type Run } from '../core/run';
import type { CharmId, Gear, Hero, ItemId, SkillId } from '../core/types';
import { ARTS, BUILDS, CLASSES, RANK_LEVELS, SLOTS } from '../data/classes';
import { CHARMS, FORGE_MAX, STAT, type StatId } from '../data/gear';
import { FIELD_ITEMS, ITEMS } from '../data/items';
import { MASTERY_NAMES, SKILLS } from '../data/skills';
import { button, el, icon, keepFocus, uiSound } from './dom';
import { skillLines } from './skillText';
import { face, heroSprite } from './sprite';
import { GEAR_ICON, gearStats, josa, statText } from './words';
import { openWindow } from './window';

function gearLine(h: Hero, slot: 'weapon' | 'armor'): HTMLElement {
  const g: Gear | null = h[slot];
  const lv = h.forge[slot];
  return el('div', 'gear', icon(GEAR_ICON[h.cls][slot]), el('div', '', el('p', g ? `gear-name r${g.rarity}` : 'gear-name', g ? g.name : slot === 'weapon' ? '맨손' : '맨몸', lv > 0 && el('span', 'forged', ` ${lv >= FORGE_MAX ? '끝까지 벼림' : `${lv}단`}`)), g && el('p', 'gear-sub', gearStats(g))));
}

type Tab = 'body' | 'skills' | 'charm';
const TABS: [Tab, string][] = [['body', '능력'], ['skills', '기술'], ['charm', '노리개']];

/** 인물 창. 능력과 장비를 보고, 전투에 들고 갈 기술과 노리개를 고르고, 고기와 식혜를 먹인다 */
export function heroWindow(run: Run, first: string, onChange: () => void, page: Tab = 'body'): Promise<void> {
  return openWindow<void>({
    title: '인물',
    cls: 'hero-window twofold paged',
    keys: ['i', 'k'],
    escape: { value: undefined },
    fill: () => {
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
        const stat = (id: StatId, value: string): HTMLElement => el('li', '', el('span', '', STAT[id].label), el('b', '', value));
        const feed = (id: ItemId): HTMLElement => {
          const b = button([icon(ITEMS[id].icon), `${ITEMS[id].name} ${run.bag[id]}개`, el('small', '', ITEMS[id].desc)], () => {
            if (useOnField(run, id, h.uid)) uiSound(ITEMS[id].sfx);
            changed();
          });
          b.dataset.sound = 'none';
          b.disabled = run.bag[id] === 0 || !helps(h, id);
          return b;
        };
        const next = h.rank < 2 ? CLASSES[h.cls].ranks[h.rank as 0 | 1] : null;
        const names = next && ((last: [string, string]): string => `${josa(next[0].name, '이나', '나')} ${josa(next[1].name, ...last)}`);
        return [
          el('ul', 'stats', stat('hp', `${h.hp}/${s.maxHp}`), stat('mp', `${h.mp}/${s.maxMp}`), ...(['atk', 'def', 'spd', 'crit'] as const).map((k) => stat(k, statText(k, s[k]))), s.leech > 0 && stat('leech', statText('leech', s.leech)), s.power > 0 && stat('power', `+${statText('power', s.power)}`)),
          gearLine(h, 'weapon'), gearLine(h, 'armor'),
          ...artsOf(h, run.flags).map((a) => el('p', 'gear-sub', `${ARTS[a].name}: ${ARTS[a].desc}`)),
          names && el('p', 'gear-sub', h.level >= RANK_LEVELS[h.rank as 0 | 1] ? `서당에서 ${names(['으로', '로'])} 승급할 수 있다` : `${RANK_LEVELS[h.rank as 0 | 1]}레벨이 되면 서당에서 ${names(['이', '가'])} 된다`),
          el('div', 'window-foot', ...FIELD_ITEMS.map(feed)),
        ].filter((x): x is HTMLElement => x instanceof HTMLElement);
      };

      const skillLine = (h: Hero, id: SkillId, act: HTMLElement | null): HTMLElement => {
        const k = SKILLS[id];
        const lv = MASTERY_NAMES[(h.mastery[id]?.lv ?? 1) as 1 | 2 | 3 | 4];
        const known = k.learn <= h.level;
        return el('li', known ? '' : 'locked', icon(k.icon), el('div', '', el('p', '', el('b', '', k.name), el('span', 'info-note', known ? lv : `${k.learn}레벨에 배운다`)), ...skillLines(id, h)), act);
      };

      /** 권하는 짜임. 고를 것이 생긴 뒤에만 보인다 */
      const buildRow = (h: Hero): HTMLElement | null => {
        if (knownSkills(h.cls, h.level).length <= SLOTS) return null;
        const now = wornBuild(h, run.flags);
        const yet = now < 0 ? [] : awaited(h.cls, h.level, now).map((id) => `${SKILLS[id].name} ${SKILLS[id].learn}레벨`);
        return el('div', 'set-row wide',
          el('div', '', el('p', '', '권하는 짜임'), el('p', 'gear-sub', BUILDS[h.cls][now]?.desc ?? '지금은 손수 고른 짜임이다'), yet.length > 0 && el('p', 'gear-sub', `아직 배우지 않은 기술: ${yet.join(', ')}`)),
          el('div', { class: 'choice', attrs: { role: 'group', 'aria-label': '권하는 짜임' } }, ...BUILDS[h.cls].map((d, i) => {
            const b = button(d.name, () => {
              takeBuild(run, h, i);
              at = null;
              uiSound('equip');
              changed();
            }, 'tab');
            b.dataset.sound = 'none';
            b.setAttribute('aria-pressed', String(i === now));
            return b;
          })));
      };

      /** 왼쪽에 둘 기술 자리와 짜임, 오른쪽에 둘 기술 목록. 두 덩이로 나뉘면 목록을 굴리는 동안에도 자리가 보인다 */
      const skillsPage = (h: Hero): [(HTMLElement | null)[], HTMLElement[]] => {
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
            const seat = at ?? h.slots.length - 1;
            slotSkill(h, seat, id);
            h.picked = true;
            at = null;
            uiSound('equip');
            changed();
            // 끼우고 나면 이 단추가 모두 사라진다. 이어서 다른 자리도 바꿀 수 있게 방금 바꾼 자리에 초점을 둔다
            body.querySelectorAll<HTMLElement>('.slot')[seat]?.focus({ preventScroll: true });
          });
          b.dataset.sound = 'none';
          return b;
        };
        return [
          [el('p', 'gear-sub', at === null ? '전투에 들고 갈 기술 넷이다. 바꿀 자리를 누른다.' : '그 자리에 끼울 기술을 목록에서 고른다.'), el('div', 'slots', ...cells), buildRow(h)],
          [el('ul', 'skills', ...(at !== null && h.slots[at] ? [] : h.slots.map((id) => skillLine(h, id, null))), ...spare.map((id) => skillLine(h, id, at === null ? null : put(id))))],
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
        // 미뤄 둔 새 기술을 보았으므로 알림을 거둔다
        if (tab === 'skills' && h === leader(run)) lowerFlag(run, 'skill-later');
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
        const card = el('div', 'hero-card', heroSprite(h.cls, 'idle', h.rank), el('div', '', el('b', '', h.name), el('p', '', `${titleOf(h, run.flags)} ${h.level}레벨`), el('span', 'bar bar-exp', el('i', { class: 'fill', style: { width: `${(h.exp / EXP_PER_LEVEL) * 100}%` } })), el('p', 'gear-sub', `다음 레벨까지 ${EXP_PER_LEVEL - h.exp}`), h.charm && el('p', 'gear-sub', icon(CHARMS[h.charm].icon), CHARMS[h.charm].name)));
        const [side, main] = tab === 'skills' ? skillsPage(h) : [[], tab === 'body' ? bodyPage(h) : charmPage(h)];
        body.replaceChildren(el('div', 'stack', people, card, pages, ...side), el('div', 'stack', ...main));
      };
      draw();
      return [body];
    },
  });
}
