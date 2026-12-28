import { bondOf, buddiesOf, buddyOf, fondOf, takeAlong, type Run } from '../core/run';
import type { Elem, MobId, MobSkillId, StatusId } from '../core/types';
import { BOND, LUNGE, NURSE, blowOf, bondStage, everyOf, helpsOf } from '../data/buddies';
import { ITEMS } from '../data/items';
import { MOBS } from '../data/mobs';
import { ELEMS, MOB_SKILLS } from '../data/skills';
import { SHARED, statusOf } from '../data/status';
import { button, el, icon, keepFocus, uiSound } from './dom';
import { SEAT, portrait } from './sprite';
import { josa, percent } from './words';
import { openWindow } from './window';

/** 정이 든 만큼 찬 하트 */
export const hearts = (stage: number): HTMLElement =>
  el('span', { class: 'hearts', attrs: { role: 'img', 'aria-label': `정 ${stage}/${BOND.length}` } }, ...BOND.map((_, i) => icon('ui_heart', i < stage ? '' : 'blank')));

/** 힘을 적는다. 여느 공격과 같은 것도 견줄 수 있게 1배라고 적는다 */
const times = (n: number, elem?: Elem): string => ((x) => (elem ? `${x}배의 ${josa(ELEMS[elem], '으로', '로')} ` : `${x}배로 `))(Math.round(n * 10) / 10);
/** 상태의 이름은 여느 낱말과 겹친다. '금을 남긴다'가 황금으로 읽힌다 */
const state = (id: StatusId): string => `‘${statusOf(id).name}’ 상태를`;

/** 이 기술로 거들 때 하는 일 */
function deed(id: MobSkillId, force: number): string {
  const { reach, elem, gives, drain, heal, refills, washes, raises, wraps, uses, rouses, coins, brings } = MOB_SKILLS[id];
  const power = blowOf(id);
  const mates = reach === 'mates';
  const whom = reach === 'all' ? '적을 모두' : reach === 'front' ? '앞줄을 모두' : '가장 다친 적을';
  const hex = gives && !mates && SHARED.includes(gives.status) ? `${gives.chance < 1 ? `${percent(gives.chance)} 확률로 ` : ''}${state(gives.status)} ${power > 0 ? '남긴다' : '건다'}` : null;
  return [
    power > 0 && `${whom} ${times(power * force, elem)}${hex ? `치고 ${hex}` : '친다'}`,
    hex && power === 0 && `${reach === 'all' ? '적 모두에게' : reach === 'front' ? '앞줄 모두에게' : '가장 다친 적에게'} ${hex}`,
    drain && '빨아낸 체력은 가장 다친 사람에게 나눠 준다',
    heal && `모두의 체력을 ${percent(heal * NURSE * force)} 채운다`,
    refills && `모두의 마력을 ${percent(refills)} 채운다`,
    washes && '나쁜 상태를 씻어 준다',
    raises && `쓰러진 사람을 일으킨다`,
    wraps && '가장 다친 사람을 감싸 한 대를 막아 준다',
    rouses && `기세를 ${rouses}만큼 채운다`,
    coins && '돈을 물어 온다',
    brings && `${josa(ITEMS[brings].name, '을', '를')} 하나 집어 온다`,
    mates && gives && `모두에게 ${state(gives.status)} 건다`,
    uses && `한 싸움에 ${uses === 1 ? '한 번만' : `${uses}번까지만`} 한다`,
  ].filter((x) => typeof x === 'string').join('. ');
}

/** 정이 이 단계가 되면 달라지는 것 */
export const growth = (mob: MobId, stage: number): string => ((often) => (often < everyOf(mob, stage - 1) ? `${often}턴마다 뛰어든다` : '더 힘껏 거든다'))(everyOf(mob, stage));

/** 길동무가 언제 무엇으로 거드는지 */
export function helpLines(mob: MobId, stage: number): string[] {
  const { force } = BOND[stage - 1]!;
  const helps = helpsOf(mob);
  return [
    `첫 턴부터 ${everyOf(mob, stage)}턴마다 뛰어든다`,
    ...(helps.length > 0 ? helps.map((id) => `${MOB_SKILLS[id].name}: ${deed(id, force)}`) : [`가장 다친 적에게 달려들어 ${times(LUNGE * force)}친다`]),
  ];
}

const facts = (mob: MobId, stage: number): HTMLElement => el('ul', 'facts', ...helpLines(mob, stage).map((x) => el('li', '', x)));

/** 길동무 창. 데려온 것을 둘러보고 함께 갈 하나를 고른다 */
export function buddyWindow(run: Run, first: MobId | null = null): Promise<void> {
  return openWindow<void>({
    title: '길동무',
    cls: 'buddy-window twofold paged',
    escape: { value: undefined },
    fill: () => {
      const body = el('div', 'stack');
      let at = first ?? buddyOf(run) ?? buddiesOf(run)[0]!;
      // 고른 것과 정든 것부터 보인다. 누를 때마다 자리가 바뀌지 않게 열 때 한 번만 정한다
      const order = [...buddiesOf(run)].sort((a, c) => Number(c === at) - Number(a === at) || Number(c === buddyOf(run)) - Number(a === buddyOf(run)) || bondOf(run, c) - bondOf(run, a));
      const redraw = (): void => keepFocus(draw);

      const take = (mob: MobId | null): void => {
        takeAlong(run, mob);
        uiSound('equip');
        redraw();
      };
      const card = (): HTMLElement[] => {
        const n = bondOf(run, at);
        const stage = bondStage(n);
        const next = BOND[stage];
        const along = buddyOf(run) === at;
        const go = button(along ? '마을에 두고 간다' : '데리고 간다', () => take(along ? null : at), along ? 'btn' : 'btn main');
        go.dataset.sound = 'none';
        return [
          el('div', 'buddy-card', portrait(at, true, SEAT.entry), el('div', '', el('p', '', el('b', '', MOBS[at].name), along && el('span', 'info-note', ' 함께 간다')), hearts(stage), el('p', 'gear-sub', next ? `${Math.ceil((next.at - n) / fondOf(run))}번 더 함께 이기면 ${growth(at, stage + 1)}` : '정이 가득 들었다'))),
          // 낮은 화면에서도 보이게 하는 일보다 앞에 둔다
          go,
          facts(at, stage),
        ];
      };
      const cell = (id: MobId): HTMLElement => {
        const b = button([portrait(id, true, SEAT.cell), id === buddyOf(run) && icon('ui_heart', 'along')], () => {
          // 싸울 때처럼, 고른 것을 한 번 더 누르면 정한 것으로 본다
          if (id === at && id !== buddyOf(run)) return take(id);
          at = id;
          redraw();
          body.querySelector('.buddy-card')?.scrollIntoView({ block: 'nearest' });
        }, 'beast');
        b.dataset.sound = 'move';
        b.setAttribute('aria-pressed', String(id === at));
        b.setAttribute('aria-label', MOBS[id].name);
        return b;
      };
      const draw = (): void => {
        body.classList.add('pinned');
        body.replaceChildren(
          el('div', 'stack', ...card()),
          el('div', 'stack', el('p', 'gear-sub', `지금까지 ${order.length}마리를 사귀었다. 하나만 데리고 다니고 나머지는 버들골에서 논다.`), el('div', 'beasts', ...order.map(cell))),
        );
      };
      draw();
      return [body];
    },
  });
}

/** 막 따라온 것을 소개하고, 데리고 갈지 묻는다 */
export function newBuddyWindow(run: Run, mob: MobId): Promise<boolean> {
  const now = buddyOf(run);
  const { name } = MOBS[mob];
  // 같은 것이 한 싸움에서 여럿 따라오면 처음부터 정이 깊다
  const stage = bondStage(bondOf(run, mob));
  return openWindow<boolean>({
    title: `${josa(name, '이', '가')} 길동무가 되었다`,
    cls: 'sides',
    sound: null,
    escape: { value: false },
    fill: (close) => {
      const home = button('마을로 보낸다', () => close(false));
      home.dataset.sound = 'cancel';
      const go = button('데리고 간다', () => close(true), 'btn main');
      go.dataset.sound = 'equip';
      // 무심코 눌러 지금 길동무가 바뀌지 않게 한다
      (now ? home : go).autofocus = true;
      return [
        el('div', 'buddy-card', portrait(mob, true, SEAT.entry), el('div', '', el('p', '', el('b', '', name)), hearts(stage))),
        facts(mob, stage),
        now && el('p', 'gear-sub', `지금은 ${josa(MOBS[now].name, '과', '와')} 함께 다닌다`),
        now && facts(now, bondStage(bondOf(run, now))),
        el('div', 'window-foot', home, go),
      ];
    },
  });
}
