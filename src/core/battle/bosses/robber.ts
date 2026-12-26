import type { Robber } from '../../../data/kings';
import { SKILLS, SKILL_IDS } from '../../../data/skills';
import { josa } from '../../korean';
import type { Battle, BattleEvent, SkillId, Unit } from '../../types';
import { foeAct, foeTarget, takeStance } from '../foes';
import { living, setStatus } from '../state';
import { casts, improvise, intend, pounce, type BossRule } from './rule';

const numberOf = (id: SkillId): number => 1 + SKILL_IDS.indexOf(id);
/** 왕이 들고 있는 기술. 빈손이면 없다 */
export const holding = (u: Unit): SkillId | undefined => SKILL_IDS[(u.mem.hold ?? 0) - 1];
/** 엿보고 나서 훔치려는 기술 */
export const wanted = (u: Unit): SkillId | undefined => SKILL_IDS[(u.mem.goods ?? 0) - 1];
/** 이번 턴에 손놀림을 엿보이는 사람. 쓰는 기술을 다음 턴에 빼앗긴다 */
export const eyed = (b: Battle, u: Unit): Unit | undefined => (u.mem.watch ? marked(b) : undefined);
/** 왕이 눈독을 들인 사람. 훔치러 오는 턴까지 이어진다 */
const marked = (b: Battle): Unit | undefined => living(b, 'ally').find((x) => x.mem.eyed === 1);
/** 눈독을 거둔다. 쓰러져 있는 사람의 것까지 지워야, 되살아났을 때 둘을 노리지 않는다 */
function unmark(b: Battle): void {
  for (const x of b.units) delete x.mem.eyed;
}

/** 훔친 기술을 임자에게 돌려준다 */
function giveBack(b: Battle, ev: BattleEvent[], u: Unit): void {
  const id = holding(u);
  if (!id) return;
  for (const x of b.units) if (x.mem.robbed === u.mem.hold) delete x.mem.robbed;
  delete u.mem.hold;
  u.form = 0;
  ev.push({ t: 'form', uid: u.uid, form: 0 }, { t: 'log', text: `${josa(SKILLS[id].name, '을', '를')} 되찾았다`, tone: 'good' });
}

/** 한 사람이 기술을 쓸 때까지 눈여겨보다가, 그 기술을 훔쳐 제가 쓰는 왕. 훔친 것은 한 턴에 크게 얻어맞으면 떨어뜨린다 */
export const robber = (d: Robber): BossRule => ({
  plan(b, _ev, u) {
    Object.assign(u.mem, { struck: 0, watch: 0 });
    takeStance(b, u);
    const mark = marked(b);
    if (!mark) {
      delete u.mem.goods;
      unmark(b);
    }
    if (mark && u.mem.goods) {
      intend(u, d.grab, mark.uid, { text: d.says.grab, tone: 'warn', target: mark.uid });
      return;
    }
    // 훔친 것을 한 번 쓰고 나서 다시 엿본다
    const id = holding(u);
    u.mem.used = id && !u.mem.used ? 1 : 0;
    if (id && u.mem.used) {
      const { mend, blow } = SKILLS[id];
      intend(u, mend ? d.copies.mend : blow ? d.copies.blow : d.copies.other, undefined, { text: `훔친 ${SKILLS[id].name}`, tone: 'warn' });
      return;
    }
    improvise(b, u, d.moves);
    const to = mark ?? foeTarget(b, u, 'any');
    if (!to) return;
    to.mem.eyed = 1;
    u.mem.watch = 1;
    // 때릴 사람은 따로 고른다. 눈여겨보는 사람은 예고에만 띄운다
    u.tell = { text: d.says.watch, tone: 'warn', target: to.uid };
  },

  act(b, ev, u) {
    if (!casts(u, d.grab)) {
      foeAct(b, ev, u);
      return;
    }
    ev.push({ t: 'act', uid: u.uid });
    const want = u.plan?.kind === 'skill' ? u.plan.target : undefined;
    const got = pounce(b, ev, u, d.grab, { want });
    const { goods } = u.mem;
    delete u.mem.goods;
    unmark(b);
    // 호령한 사람이 가로막거나, 피하거나 막아 내면 훔치지 못한다
    if (!got || !goods || got.to.uid !== want || got.dealt === 0 || u.hp <= 0) {
      if (got) ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 헛손질을 했다`, tone: 'good' });
      return;
    }
    giveBack(b, ev, u);
    Object.assign(u.mem, { hold: goods, used: 0 });
    got.to.mem.robbed = goods;
    u.form = 1;
    ev.push({ t: 'form', uid: u.uid, form: 1 }, { t: 'log', text: `${josa(u.name, '이', '가')} ${got.to.name}의 ${josa(SKILLS[holding(u)!].name, '을', '를')} 훔쳤다!`, tone: 'bad' });
  },

  after(b, ev, u, actor, cmd) {
    if (u.hp <= 0) return;
    if (cmd?.kind === 'skill' && eyed(b, u) === actor) u.mem.goods = numberOf(cmd.skill);
    if (!u.mem.hold || (u.mem.struck ?? 0) < u.maxHp * d.drop) return;
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 얻어맞고 품에 안은 것을 떨어뜨렸다!`, tone: 'gold' });
    giveBack(b, ev, u);
    Object.assign(u, { plan: { kind: 'idle' }, tell: null });
    setStatus(ev, u, 'broken', 1);
  },
});
