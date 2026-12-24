import type { Run } from '../core/run';
import type { Hero } from '../core/types';
import { CLASSES } from '../data/classes';
import { SKILLS } from '../data/skills';
import { button, el, icon } from './dom';
import { heroSprite } from './sprite';
import { josa } from './words';
import { openWindow } from './window';

export function mateWindow(h: Hero, line: string): Promise<void> {
  const first = CLASSES[h.cls].skills.slice(0, 2);
  return openWindow<void>({
    title: '새 동료',
    fill: (close) => [
      el('div', 'meet', heroSprite(h.cls, 'win'), el('div', '', el('p', 'hero-name', el('b', '', h.name), `${CLASSES[h.cls].name} ${h.level}레벨`), el('p', 'inn-say', `“${line}”`))),
      el('ul', 'skills', ...first.map((id) => el('li', '', icon(SKILLS[id].icon), el('div', '', el('p', '', el('b', '', SKILLS[id].name)), el('p', 'gear-sub', SKILLS[id].desc))))),
      el('p', 'gear-sub', '전투에서는 알아서 싸운다. 명령판의 ‘지휘’를 켜면 직접 고를 수 있다.'),
      el('div', 'window-foot', button('같이 간다', () => close(undefined), 'btn main')),
    ],
  });
}

export function shrineWindow(): Promise<'inn' | 'stay'> {
  return openWindow<'inn' | 'stay'>({
    title: '성황당',
    escape: { value: 'stay' },
    fill: (close) => [
      el('p', '', '돌 하나를 얹고 빌었다. 모두의 체력과 마력이 가득 찼다.'),
      el('div', 'window-foot', button('주막으로 돌아간다', () => close('inn')), button('사냥을 계속한다', () => close('stay'), 'btn main')),
    ],
  });
}

export function fallWindow(lost: number): Promise<void> {
  return openWindow<void>({
    title: '모두 쓰러졌다',
    fill: (close) => [
      el('p', '', '눈을 떠 보니 성황당 앞이다. 누가 여기까지 옮겨 준 모양이다.'),
      el('p', '', `${lost > 0 ? `주머니에서 ${lost}전이 사라졌다.` : '잃은 돈은 없다.'} 이미 물리친 무리와 얻은 경험은 그대로다.`),
      el('div', 'window-foot', button('다시 일어선다', () => close(undefined), 'btn main')),
    ],
  });
}

export function endingWindow(run: Run): Promise<'loop' | 'new'> {
  const me = run.party[0]!;
  const stat = (name: string, value: string): HTMLElement => el('li', '', el('span', '', name), el('b', '', value));
  return openWindow<'loop' | 'new'>({
    title: '구미호를 잡았다',
    fill: (close) => [
      el('div', 'lineup small', ...run.party.map((h) => heroSprite(h.cls, 'win'))),
      el('p', '', `${josa(CLASSES[me.cls].name, '으로', '로')} 시작해 여우굴 끝까지 왔다. 맛보기는 여기까지다.`),
      el('ul', 'stats', stat('레벨', String(me.level)), stat('잡은 몹', `${run.kills}마리`), stat('전투', `${run.battles}번`), stat('쓰러짐', `${run.falls}번`)),
      el('div', 'window-foot', button('다른 직업으로', () => close('new')), button('강해진 풀밭으로', () => close('loop'), 'btn main')),
    ],
  });
}
