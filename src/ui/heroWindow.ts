import { EXP_PER_LEVEL } from '../core/battle';
import { canFill, fillCharms, putOn, takeOff, wornIn } from '../core/cave';
import { closetOf } from '../core/craft';
import { artsOf, awaited, dressOf, heededOf, linksOf, skillsOf, slotSkill, slotsOf, spiritsOf, statsOf, titleOf, wornBuild } from '../core/party';
import { canRise, forgeTop } from '../core/market';
import { befriending, buddyOf, caveOf, heed, helps, leader, lowerFlag, takeBuild, useOnField, wearCharm, type Run } from '../core/run';
import type { CharmId, Gear, Hero, ItemId, SkillId, SlotId } from '../core/types';
import { ARTS, BUILDS, CLASSES, RANK_LEVELS, SLOTS } from '../data/classes';
import { charmsAt } from '../data/cave';
import { CHARMS, STAT, type StatId } from '../data/gear';
import { FIELD_ITEMS, ITEMS } from '../data/items';
import { MASTERY_NAMES, SKILLS } from '../data/skills';
import { buddyWindow } from './buddyWindow';
import { about, button, el, icon, keepFocus, tab, uiSound } from './dom';
import { skillLines } from './skillText';
import { SEAT, face, heroSprite, portrait } from './sprite';
import { closetWindow } from './wallWindow';
import { BARE, GEAR_ICON, gearIcon, gearName, gearStats, habitLine, josa, statText } from './words';
import { openWindow } from './window';

function gearLine(run: Run, h: Hero, slot: SlotId, changed: () => void): HTMLElement {
  const g: Gear | null = h[slot];
  const lv = h.forge[slot];
  const swap = closetOf(run, h, slot).length > 0 && about(slot === 'weapon' ? '무기' : '옷', button('바꾼다', async () => {
    if (await closetWindow(run, h, slot)) changed();
  }));
  return el('div', `gear ${swap ? 'swaps' : ''}`, icon(g ? gearIcon(g) : GEAR_ICON[h.cls][slot]), el('div', '', el('p', g ? gearName(g) : 'gear-name', g ? g.name : BARE[slot], lv > 0 && el('span', 'forged', ` ${lv >= forgeTop(run, slot) ? '끝까지 벼림' : `${lv}단`}`)), habitLine(g) && el('p', '', habitLine(g)), g && el('p', 'gear-sub', gearStats(g))), swap);
}

/** 굴에서 단 노리개와 빈자리 */
export const rack = (worn: readonly CharmId[], most: number): HTMLElement =>
  el('span', 'rack', ...Array.from({ length: most }, (_, i) => (worn[i] ? icon(CHARMS[worn[i]].icon) : el('i', 'blank'))));

type Tab = 'body' | 'skills' | 'charm';
const TABS: [Tab, string][] = [['body', '능력'], ['skills', '기술'], ['charm', '노리개']];

/** 인물 창. 능력과 장비를 보고, 전투에 들고 갈 기술과 노리개를 고르고, 떡과 식혜를 먹인다. floor는 노리개를 여러 개 다는 굴의 층이다 */
export function heroWindow(run: Run, first: string, onChange: () => void, page: Tab = 'body', floor = caveOf(run)): Promise<void> {
  return openWindow<void>({
    title: '인물',
    cls: 'hero-window twofold paged',
    keys: ['i', 'k'],
    escape: { value: undefined },
    fill: () => {
      let uid = first;
      let open: Tab = page;
      /** 갈아 끼우려고 고른 기술 자리 */
      let at: number | null = null;
      /** 노리개를 늘어놓은 차례. 쪽을 열거나 사람을 바꿀 때만 단 것을 앞에 모은다. 달고 떼는 동안에는 누른 줄이 제자리에 있어야 한다 */
      let order: CharmId[] = [];
      const people = el('div', { class: 'tabs', attrs: { role: 'tablist', 'aria-label': '일행' } });
      const pages = el('div', { class: 'tabs text', attrs: { role: 'tablist', 'aria-label': '쪽' } });
      const body = el('div', 'stack');
      const redraw = (): void => keepFocus(draw);
      const changed = (): void => {
        onChange();
        redraw();
      };

      /** 띠의 신에게서 받은 기운. 여럿을 받았으면 들을 것을 고른다 */
      const spiritRow = (h: Hero): HTMLElement | null => {
        const now = heededOf(h.cls, run.flags);
        if (!now) return null;
        const says = `${ARTS[now].name}: ${ARTS[now].desc}`;
        const own = spiritsOf(h.cls, run.flags);
        if (own.length === 1) return el('p', 'gear-sub', says);
        return el('div', 'set-row wide',
          el('p', '', '띠 신의 기운'),
          el('div', { class: 'choice', attrs: { role: 'group', 'aria-label': '띠 신의 기운' } }, ...own.map((id) => {
            const b = button(ARTS[id].name, () => {
              heed(run, id);
              uiSound('equip');
              changed();
            }, 'tab');
            b.dataset.sound = 'none';
            b.setAttribute('aria-pressed', String(id === now));
            return b;
          })),
          el('p', 'gear-sub', says));
      };

      /** 왼쪽에 둘 먹을 것과 오른쪽에 둘 능력. 먹이는 단추는 사람을 바꿔도 같은 자리에 있다 */
      const bodyPage = (h: Hero): [HTMLElement[], HTMLElement[]] => {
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
        return [[el('div', 'window-foot', ...FIELD_ITEMS.map(feed))], [
          el('ul', 'stats', stat('hp', `${h.hp}/${s.maxHp}`), stat('mp', `${h.mp}/${s.maxMp}`), ...(['atk', 'def', 'spd', 'crit'] as const).map((k) => stat(k, statText(k, s[k]))), s.leech > 0 && stat('leech', statText('leech', s.leech)), s.power > 0 && stat('power', `+${statText('power', s.power)}`)),
          gearLine(run, h, 'weapon', changed), gearLine(run, h, 'armor', changed),
          ...artsOf(h, run.flags).map((a) => el('p', 'gear-sub', `${ARTS[a].name}: ${ARTS[a].desc}`)), spiritRow(h),
          canRise(run, h) && el('p', 'gear-sub', `서당에서 ${josa(CLASSES[h.cls].rise.name, '으로', '로')} 승급할 수 있다`),
          names && el('p', 'gear-sub', h.level >= RANK_LEVELS[h.rank as 0 | 1] ? `서당에서 ${names(['으로', '로'])} 승급할 수 있다` : `${RANK_LEVELS[h.rank as 0 | 1]}레벨이 되면 서당에서 ${names(['이', '가'])} 된다`),
        ].filter((x): x is HTMLElement => x instanceof HTMLElement)];
      };

      const skillLine = (h: Hero, id: SkillId, act: HTMLElement | null): HTMLElement => {
        const k = SKILLS[id];
        const lv = MASTERY_NAMES[(h.mastery[id]?.lv ?? 1) as 1 | 2 | 3 | 4];
        const known = skillsOf(h).includes(id);
        return el('li', known ? '' : 'locked', icon(k.icon), el('div', '', el('p', '', el('b', '', k.name), el('span', 'info-note', known ? lv : `${k.learn}레벨에 배운다`)), ...skillLines(id, h, run.loop > 0)), act);
      };

      /** 권하는 짜임. 고를 것이 생긴 뒤에만 보인다 */
      const buildRow = (h: Hero): HTMLElement | null => {
        if (skillsOf(h).length <= SLOTS) return null;
        const now = wornBuild(h);
        const joint = linksOf(run.party, run.flags).filter((l) => l.pair.includes(h.cls)).map((l) => l.name);
        const yet = now < 0 ? [] : awaited(h.cls, h.level, now).map((id) => `${SKILLS[id].name} ${SKILLS[id].learn}레벨`);
        return el('div', 'set-row wide',
          el('p', '', '권하는 짜임'),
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
          })),
          el('div', '', el('p', 'gear-sub', BUILDS[h.cls][now]?.desc ?? '지금은 손수 고른 짜임이다'), yet.length > 0 && el('p', 'gear-sub', `아직 배우지 않은 기술: ${yet.join(', ')}`), run.party.length > 1 && el('p', 'gear-sub', joint.length > 0 ? `지금 일행과 이어지는 연계: ${joint.join(', ')}` : '지금 일행과 이어지는 연계가 없다')));
      };

      /** 왼쪽에 둘 기술 자리와 짜임, 오른쪽에 둘 기술 목록. 두 덩이로 나뉘면 목록을 굴리는 동안에도 자리가 보인다 */
      const skillsPage = (h: Hero): [(HTMLElement | null)[], HTMLElement[]] => {
        const known = skillsOf(h);
        const most = slotsOf(h);
        const spare = [...new Set([...CLASSES[h.cls].skills, ...known])].filter((id) => !h.slots.includes(id));
        const cells = Array.from({ length: most }, (_, i) => {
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
          const b = about(SKILLS[id].name, button('끼운다', () => {
            const seat = at ?? h.slots.length - 1;
            slotSkill(h, seat, id);
            h.picked = true;
            at = null;
            uiSound('equip');
            changed();
            // 끼우고 나면 이 단추가 모두 사라진다. 이어서 다른 자리도 바꿀 수 있게 방금 바꾼 자리에 초점을 둔다
            body.querySelectorAll<HTMLElement>('.slot')[seat]?.focus({ preventScroll: true });
          }));
          b.dataset.sound = 'none';
          return b;
        };
        return [
          [el('p', 'gear-sub', at === null ? `전투에 들고 갈 기술 ${most}개다. 바꿀 자리를 누른다.` : '그 자리에 끼울 기술을 목록에서 고른다.'), el('div', { class: 'slots', style: { '--cells': String(most) } }, ...cells), buildRow(h)],
          [el('ul', 'skills', ...(at !== null && h.slots[at] ? [] : h.slots.map((id) => skillLine(h, id, null))), ...spare.map((id) => skillLine(h, id, at === null ? null : put(id))))],
        ];
      };

      const charmPage = (h: Hero): HTMLElement[] => {
        if (run.charms.length === 0) return [el('p', '', '아직 노리개가 없다. 사냥터의 주인과 왕이 하나씩 갖고 있다.')];
        const deep = floor > 0;
        const worn = (x: Hero): CharmId[] => (deep ? wornIn(run, x.uid, floor) : x.charm ? [x.charm] : []);
        const most = deep ? charmsAt(floor) : 1;
        const full = deep && worn(h).length >= most;
        const row = (id: CharmId): HTMLElement => {
          const c = CHARMS[id];
          const who = run.party.find((x) => worn(x).includes(id));
          const mine = who?.uid === h.uid;
          const b = about(c.name, button(mine ? '뗀다' : full ? '바꾼다' : '단다', () => {
            if (!deep) wearCharm(run, h.uid, mine ? null : id);
            else if (mine) takeOff(run, id, floor);
            else putOn(run, h.uid, id, floor);
            uiSound('equip');
            changed();
          }));
          b.dataset.sound = 'none';
          return el('div', `goods ${mine ? 'mine' : ''}`, icon(c.icon), el('div', '', el('p', '', c.name, who && !mine && el('span', 'info-note', ` ${who.name}`)), el('p', 'gear-sub', c.desc)), b);
        };
        if (!deep) return [el('p', 'gear-sub', '한 사람에 하나씩 단다. 다른 사람 것을 고르면 서로 바꾼다.'), ...run.charms.map(row)];
        const fill = button('알아서 단다', () => {
          fillCharms(run, floor);
          order = [];
          uiSound('equip');
          changed();
        }, canFill(run, floor) ? 'btn main' : 'btn');
        fill.dataset.sound = 'none';
        fill.disabled = !canFill(run, floor);
        if (order.length === 0) order = [...worn(h), ...run.charms.filter((id) => !worn(h).includes(id))];
        return [el('div', 'cave-worn', rack(worn(h), most), fill, el('p', 'gear-sub', `${floor}층에서는 한 사람에 ${most}개까지 단다. ${full ? '더 고르면 맨 뒤의 것과 바꾼다.' : '다른 사람 것을 고르면 가져온다.'}`)), ...order.map(row)];
      };

      /** 일행 옆에 놓는 길동무. 누르면 길동무 창이 열린다 */
      const buddyTile = (): HTMLElement => {
        const mob = buddyOf(run);
        const b = button(mob ? portrait(mob, true, SEAT.tile) : icon('ui_heart', 'blank'), () => void buddyWindow(run).then(redraw), 'tab buddy-tile');
        b.setAttribute('aria-label', '길동무');
        return b;
      };

      const draw = (): void => {
        const h = run.party.find((x) => x.uid === uid) ?? run.party[0]!;
        // 미뤄 둔 새 기술을 보았으므로 알림을 거둔다
        if (open === 'skills' && h === leader(run)) lowerFlag(run, 'skill-later');
        people.replaceChildren(
          ...run.party.map((x) => tab(face(x.cls, dressOf(x)), x === h, () => {
            uid = x.uid;
            at = null;
            order = [];
            redraw();
          }, { name: x.name })),
          ...(befriending(run) ? [buddyTile()] : []),
        );
        pages.replaceChildren(
          ...TABS.map(([id, name]) => tab(name, id === open, () => {
            open = id;
            at = null;
            order = [];
            redraw();
            body.closest('.window-body')?.scrollTo({ top: 0 });
          })),
        );
        const card = el('div', 'hero-card', heroSprite(h.cls, 'idle', dressOf(h)), el('div', '', el('b', '', h.name), el('p', '', `${titleOf(h, run.flags)} ${h.level}레벨`), el('span', 'bar bar-exp', el('i', { class: 'fill', style: { width: `${(h.exp / EXP_PER_LEVEL) * 100}%` } })), el('p', 'gear-sub', `다음 레벨까지 ${EXP_PER_LEVEL - h.exp}`), floor > 0 ? rack(wornIn(run, h.uid, floor), charmsAt(floor)) : h.charm && el('p', 'gear-sub', icon(CHARMS[h.charm].icon), CHARMS[h.charm].name)));
        const [side, main] = open === 'skills' ? skillsPage(h) : open === 'body' ? bodyPage(h) : [[], charmPage(h)];
        body.classList.toggle('brief', open !== 'body');
        body.classList.toggle('pinned', open === 'charm');
        body.replaceChildren(el('div', 'stack', people, card, pages, ...side), el('div', 'stack', ...main));
      };
      draw();
      return [body];
    },
  });
}
