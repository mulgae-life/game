import { masteryLv, mpCost } from '../core/battle';
import type { Hero, SkillId } from '../core/types';
import { CLASSES, isLate } from '../data/classes';
import { LINKS_BY, LINKS_FROM } from '../data/links';
import { SKILLS } from '../data/skills';
import { el, icon } from './dom';
import { ended, josa, percent } from './words';

// 기술 하나를 풀어 쓴 글. 인물 창, 새 기술 창, 설명서가 함께 쓴다

/** 드는 값. 사람을 주면 그 사람의 레벨과 숙련으로 셈한다 */
export function costText(id: SkillId, h?: Pick<Hero, 'level' | 'mastery'>): string {
  const { mp, mpShare, least, wait } = SKILLS[id];
  const cost = h ? mpCost(h, id) : mp;
  return [
    // 비율로 태우는 기술은 얼마가 드는지가 아니라 얼마가 있어야 하는지를 적는다
    cost > 0 && (least ? `마력 ${percent(least)} 이상일 때` : mpShare ? `마력 ${cost} 이상일 때` : `마력 ${cost}`),
    wait > 0 && `재사용 대기 ${wait}턴`,
  ].filter((x) => x !== false).join(', ');
}

const names = (ids: SkillId[]): string => ids.map((id) => SKILLS[id].name).join(', ');

/** 이 기술이 누구의 무엇과 이어지는지. 새해의 승급에서 배우는 것은 결말을 본 사람(dawned)에게만 알린다 */
const linkHints = (id: SkillId, dawned: boolean): string[] => [
  ...(LINKS_FROM[id] ?? []).map((l) => `${l.name}: ${CLASSES[l.pair[1]].name}의 ${josa(names(l.by.filter((x) => dawned || !isLate(x))), '으로', '로')} 잇는다. ${ended(l.then)}`),
  ...(LINKS_BY[id] ?? []).map((l) => `${l.name}: ${CLASSES[l.pair[0]].name}의 ${josa(names(l.from), '을', '를')} 이어받는다. ${ended(l.then)}`),
];

/** 설명 한 줄. cost는 드는 값과 수치, link는 다른 사람과 이어지는 것, tip은 요령 */
export interface Note {
  text: string;
  tone?: 'cost' | 'link' | 'tip';
}
export const noteLine = ({ text, tone }: Note): HTMLElement =>
  tone === 'link' ? el('p', 'link-note', icon('ui_link'), text) : el('p', `gear-sub ${tone ?? ''}`, text);

/** 기술의 설명 한 덩이. 이름은 부르는 쪽이 붙인다 */
export const skillNotes = (id: SkillId, h?: Pick<Hero, 'level' | 'mastery'>, dawned = false): Note[] => [
  { text: SKILLS[id].tell(h ? masteryLv(h, id) : 1) },
  { text: costText(id, h), tone: 'cost' },
  ...linkHints(id, dawned).map((text): Note => ({ text, tone: 'link' })),
];
export const skillLines = (id: SkillId, h?: Pick<Hero, 'level' | 'mastery'>, dawned = false): HTMLElement[] => skillNotes(id, h, dawned).map(noteLine);
