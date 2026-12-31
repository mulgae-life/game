import { gatesOf } from '../core/cave';
import { choresOf, matchLevel, type Chore } from '../core/market';
import { costOf, growable, madeOf, matsOf, pinned, ready } from '../core/craft';
import { dressOf } from '../core/party';
import { count, leader, regionOf, tally, wishFor, type Run } from '../core/run';
import type { HabitId, Hero, WishKind } from '../core/types';
import { CLASSES } from '../data/classes';
import { HABITS, craftName, matName } from '../data/craft';
import { FEATS, type FeatDef } from '../data/feats';
import { MOBS } from '../data/mobs';
import { SKILLS, comboOf } from '../data/skills';
import { FORTUNES } from '../data/story/well';
import { WISHES, wishDef } from '../data/wishes';
import { button, el, icon, keepFocus, uiSound } from './dom';
import { heroSprite } from './sprite';
import { closeFoot, openWindow } from './window';
import { jeon, josa } from './words';

// 길에서 들르는 곳과 마을의 작은 볼거리

/** 돌탑. 돌 하나를 얹고 소원을 빈다. 그냥 지나치면 null */
export function cairnWindow(run: Run): Promise<WishKind | null> {
  return openWindow<WishKind | null>({
    title: '돌탑',
    cls: 'sides',
    escape: { value: null },
    fill: (close) => [
      el('p', 'full', `돌 하나를 얹고 소원을 빈다. 하나만 골라 ${wishFor(run)}번 싸우는 동안 들어준다.${run.wish ? ` 먼저 빈 ‘${wishDef(run.wish.kind).name}’는 ${run.wish.left}번 남았고, 새로 빌면 사라진다.` : ''}`),
      el('div', 'roads duo', ...WISHES.map((w) => {
        const b = button([icon(w.icon), el('span', '', w.name), el('small', '', w.desc)], () => close(w.kind), 'btn wish');
        b.dataset.sound = 'stone';
        return b;
      })),
      closeFoot(() => close(null), '그냥 지나간다', false),
    ],
  });
}

/** 그 자리에서 할 일. again이면 무리가 새로 선 층에 다시 들어선다 */
export type Onward = 'town' | 'stay' | 'again';

/** 서낭당. 층마다 한 번 쉬고, 마을로 돌아갈 수 있다. done은 마을에 다녀올 때가 되었는지, rounds는 여기서 바로 한 바퀴 더 돌 수 있는지다 */
export function shrineWindow(rested: boolean, done: boolean, rounds: boolean): Promise<Onward> {
  return openWindow<Onward>({
    title: '서낭당',
    sound: 'shrine',
    escape: { value: 'stay' },
    fill: (close) => {
      // 셋이 서면 좁은 화면에서 글이 꺾이지 않게 줄인다
      const home = button(rounds ? '마을로 간다' : '마을로 돌아간다', () => close('town'), done ? 'btn main' : 'btn');
      const stay = button(rounds ? '계속한다' : '사냥을 계속한다', () => close('stay'), done ? 'btn' : 'btn main');
      home.dataset.sound = 'gate';
      const again = rounds && button('한 바퀴 더', () => close('again'));
      if (again) again.dataset.sound = 'gate';
      return [
        el('p', '', rested ? '돌 하나를 얹고 빌었다. 모두의 체력과 마력이 가득 찼다.' : '여기서는 이미 한 번 쉬었다. 신령님도 쉬셔야 한다.'),
        // 권하는 쪽이 오른쪽이다
        el('div', 'window-foot', again, ...(done ? [stay, home] : [home, stay])),
      ];
    },
  });
}

/** 재료가 나오는 층의 무리를 다 이긴 뒤. 이 땅의 재료가 얼마나 모였는지 보이고 어떻게 할지 묻는다 */
export function roundWindow(run: Run, here: readonly HabitId[]): Promise<Onward> {
  return openWindow<Onward>({
    title: '한 바퀴 돌았다',
    escape: { value: 'stay' },
    fill: (close) => {
      const wish = pinned(run);
      const full = (wish && here.includes(wish) ? [wish] : here).some((id) => ready(run, id));
      const row = (id: HabitId): HTMLElement => {
        const [has, cost, more] = [matsOf(run, id), costOf(run, id), growable(run, id)];
        return el('div', 'mats', icon(HABITS[id].icon), el('div', '',
          el('p', '', matName(id), more && el('b', '', ` ${Math.min(has, cost)}/${cost}`), id === wish && icon('ui_star')),
          el('p', 'gear-sub', more ? (has >= cost ? `${craftName(id, leader(run).cls)}, ${madeOf(run, id) ? '키울' : '만들'} 만큼 모였다` : craftName(id, leader(run).cls)) : '다 키웠다')));
      };
      const act = (label: string, to: Onward, main = false): HTMLButtonElement => {
        const b = button(label, () => close(to), main ? 'btn main' : 'btn');
        b.dataset.sound = to === 'stay' ? 'close' : 'gate';
        return b;
      };
      const lord = run.field.groups.some((g) => g.boss);
      return [
        el('div', 'stack', ...here.map(row), lord && el('p', 'gear-sub', '왕은 아직 안쪽에 있다. 다시 들어와도 그대로 기다린다.')),
        // 권하는 쪽이 오른쪽이다
        el('div', 'window-foot', act('더 둘러본다', 'stay'), ...(full ? [act('한 바퀴 더', 'again'), act('마을로 간다', 'town', true)] : [act('마을로 간다', 'town'), act('한 바퀴 더', 'again', true)])),
      ];
    },
  });
}

/** 우물. 엽전을 던지면 점괘가 떠오른다 */
export function wellWindow(run: Run, onChange: () => void): Promise<void> {
  return openWindow<void>({
    title: '우물',
    escape: { value: undefined },
    fill: () => {
      const body = el('div', 'stack');
      let drawn: [string, string] | null = null;
      const draw = (): void => {
        const b = button(run.coins > 0 ? '한 전을 던진다' : '던질 돈이 없다', () => {
          run.coins -= 1;
          // 같은 점괘가 되풀이되지 않게 던진 순서대로 돌려 가며 보여 준다
          drawn = FORTUNES[(count(run, 'well') * 7 + leader(run).cls.length) % FORTUNES.length]!;
          tally(run, 'well');
          uiSound('step_water');
          onChange();
          keepFocus(draw);
        }, 'btn main');
        b.dataset.sound = 'none';
        b.disabled = run.coins <= 0;
        body.replaceChildren(
          drawn ? el('div', 'fortune', el('p', '', drawn[0]), el('p', 'gear-sub', drawn[1])) : el('p', '', '들여다보니 내 얼굴이 흔들린다. 바닥에 누가 던진 엽전이 반짝인다. 백 일 동안 쌓인 소원이다.'),
          b,
        );
      };
      draw();
      return [body];
    },
  });
}

/** 비석. 이룬 기록이 새겨진다. 끝까지 본 사람이 만든 이야기를 다시 보겠다고 하면 true */
export function steleWindow(run: Run): Promise<boolean> {
  return openWindow<boolean>({
    title: '버들골 비석',
    cls: 'stele broad',
    escape: { value: false },
    fill: (close) => [
      el('p', 'gear-sub', `새겨진 기록 ${run.feats.length}/${FEATS.length}`),
      featList(run),
      el('div', 'window-foot', run.loop > 0 && button('함께한 사람들 다시 보기', () => close(true)), button('닫는다', () => close(false), 'btn main')),
    ],
  });
}

export const featList = (run: Run): HTMLElement =>
  el('ul', 'feats duo', ...FEATS.map((f) => {
    const on = run.feats.includes(f.id);
    return el('li', on ? '' : 'locked', on ? icon(f.icon) : icon('ui_lock'), el('div', '', el('p', '', on ? f.name : '아직 새겨지지 않은 자리'), el('p', 'gear-sub', on ? f.desc : hintOf(f))));
  }));

const hintOf = (f: FeatDef): string => (f.secret ? '아직은 아무도 모르는 이야기다' : `“${f.name}”`);

/** 동료가 막 합류했을 때 무엇을 잘하는지. 첫 동료 때는 아직 싸워 보지 않았으므로 합격기만 알리고, 싸울 때 직접 몰지를 묻는다. 고르지 않고 닫으면 undefined */
export function mateWindow(run: Run, h: Hero): Promise<boolean | undefined> {
  const c = comboOf(leader(run).cls, h.cls);
  const first = run.party.length === 2;
  return openWindow<boolean | undefined>({
    title: '새 동료',
    cls: 'sides',
    sound: null,
    fill: (close) => [
      el('div', 'stack',
        el('div', 'meet', heroSprite(h.cls, 'win', dressOf(h)), el('div', '', el('p', 'hero-name', el('b', '', h.name), `${CLASSES[h.cls].name} ${h.level}레벨`), el('p', 'gear-sub', CLASSES[h.cls].pitch))),
        el('p', 'gear-sub', first ? '싸울 때 동료의 명령까지 직접 고를지 정한다. 명령판의 ‘지휘’로 언제든 바꾼다.' : '명령판의 ‘지휘’를 끄면 동료는 스스로 싸운다')),
      el('ul', 'skills', ...h.slots.slice(0, first ? 0 : 2).map((id) => el('li', '', icon(SKILLS[id].icon), el('div', '', el('p', '', el('b', '', SKILLS[id].name)), el('p', 'gear-sub', SKILLS[id].desc)))),
        el('li', '', icon(c.icon), el('div', '', el('p', '', el('b', '', c.name), el('span', 'info-note', '둘의 합격기')), el('p', 'gear-sub', c.desc)))),
      first ? el('div', 'window-foot', button('동료에게 맡긴다', () => close(false)), button('직접 지휘한다', () => close(true), 'btn main')) : closeFoot(() => close(undefined), '같이 간다'),
    ],
  });
}

const CHORE_TEXT: Record<Chore, string> = {
  skill: '새로 배운 기술을 쓰지 않고 있다. ‘기술’에서 권하는 짜임을 눌러 본다.',
  charm: '노리개를 달지 않은 사람이 있다. ‘인물’에서 달아 준다.',
  rank: '승급할 수 있는 사람이 있다. 마을 서당에 들른다.',
  forge: '마을 대장간에서 장비를 더 벼릴 수 있다.',
};

/** 같은 주인에게 이만큼 지면 그 자리에서 난이도를 낮출 수 있게 한다 */
const STUCK = 2;

export interface Fall {
  /** 잃은 돈 */
  lost: number;
  /** 우리를 쓰러뜨린 적의 약점과 내 직업이 할 수 있는 일 */
  tips: string[];
  /** 둘레의 무리를 더 잡으면 나아질 만큼 덜 자랐는지 */
  young: boolean;
  /** 진 주인과 그 주인에게 거듭 진 횟수 */
  lord: { name: string; times: number } | null;
  /** 쓰러진 굴의 층. 굴 밖이면 0 */
  cave: number;
}

/** 결말 뒤에 이 땅의 주인이나 왕에게 졌을 때, 맞설 만한 레벨에 얼마나 모자란지. 넉넉히 자랐으면 null */
export function shortOf(run: Run, name: string): string | null {
  const [now, need] = [leader(run).level, matchLevel(run, regionOf(run).id)];
  return run.loop > 0 && now < need ? `${josa(name, '은', '는')} ${need}레벨에 맞설 만하다. 아직 ${now}레벨이다.` : null;
}

/** 모두가 와 준 마지막 싸움에서 졌을 때. 그 자리에서 일어나 바로 다시 붙을 수 있다 */
export function onceMoreWindow(run: Run, times: number): Promise<'again' | 'ease' | 'later'> {
  const lines = [shortOf(run, MOBS.bulgasari.name), run.difficulty !== 'spicy' ? '불가살이도 조금 지쳤다. 다음에는 체력이 줄어 있다.' : null].filter((x) => x !== null);
  return openWindow({
    title: run.loop === 0 ? '아직 자정 전이다' : '아직 끝나지 않았다',
    cls: lines.length > 0 ? 'sides' : '',
    sound: null,
    fill: (close) => [
      el('div', 'stack',
        el('p', '', '누가 손을 잡아 일으킨다. 뒤에 선 사람들은 아무도 가지 않았다.'),
        el('p', '', el('b', '', '돌주먹'), ': 야, 일어나. 한 판 더 하자.')),
      lines.length > 0 && el('div', 'stack', el('div', 'gear-sub tip', ...lines.map((x) => el('p', '', x)))),
      el('div', 'window-foot',
        button('채비를 하고 온다', () => close('later')),
        times >= STUCK && run.difficulty !== 'story' && button('이야기 난이도로 붙는다', () => close('ease')),
        button('다시 붙는다', () => close('again'), 'btn main')),
    ],
  });
}

/** 아직 하지 않은 준비가 있으면 함께 짚어 준다. 이야기 난이도로 바꾸겠다고 하면 true */
export function fallWindow(run: Run, { lost, tips, young, lord, cave }: Fall): Promise<boolean> {
  const woke = cave === 0 ? '눈을 떠 보니 서낭당 앞이다. 누가 여기까지 옮겨 준 모양이다.' : run.place === 'town' ? `${cave}층에서 쓰러졌다. 눈을 떠 보니 굴 밖이다.` : `눈을 떠 보니 그대로 ${cave}층이다.`;
  const kept = cave === 0 ? '이미 물리친 무리와 얻은 경험은 그대로다.' : run.place === 'town' ? `장비와 경험은 그대로다. ${gatesOf(run).at(-1)!}층부터 다시 내려갈 수 있다.` : '장비와 경험은 그대로다.';
  const chore = choresOf(run)[0];
  const stuck = lord !== null && lord.times >= STUCK && run.difficulty !== 'story';
  // 준비를 다 했는데도 쓰러졌으면 난이도를 바꿀 수 있다는 것을 알린다
  const grow = lord && run.loop > 0 ? (cave === 0 ? shortOf(run, lord.name) : null) : young && lord ? `아직 ${leader(run).level}레벨이다. 둘레의 무리를 잡고 오면 훨씬 수월하다.` : null;
  const hint = chore ? CHORE_TEXT[chore] : grow || stuck || run.difficulty === 'story' ? null : cave > 0 ? '얕은 층부터 내려가며 자라면 수월하다. 이야기 난이도에서는 쓰러진 층에서 바로 다시 한다.' : '‘설정’에서 난이도를 바꿔도 이야기는 그대로다.';
  const worn = lord && run.difficulty !== 'spicy' ? `${lord.name}도 조금 지쳤다. 다음에는 체력이 줄어 있다.` : null;
  const lines = [grow, ...tips, worn, hint].filter((x) => x !== null);
  const advice = stuck || lines.length > 0;
  return openWindow<boolean>({
    title: '모두 쓰러졌다',
    cls: advice ? 'sides' : '',
    sound: null,
    fill: (close) => {
      const ease = stuck && button('이야기 난이도로 바꾸고 일어선다', () => close(true));
      return [
        el('div', 'stack',
          el('p', '', woke),
          el('p', '', `${lost > 0 ? `주머니에서 ${jeon(lost)}이 사라졌다.` : '잃은 돈은 없다.'} ${kept}`)),
        advice && el('div', 'stack',
          lines.length > 0 && el('div', 'gear-sub tip', ...lines.map((x) => el('p', '', x))),
          ease && el('p', 'gear-sub', `${cave > 0 ? '이야기 난이도에서는 쓰러진 층에서 바로 다시 한다.' : '난이도를 낮춰도 이야기는 그대로다.'} 설정에서 언제든 되돌린다.`)),
        el('div', 'window-foot', ease, button('다시 일어선다', () => close(false), 'btn main')),
      ];
    },
  });
}
