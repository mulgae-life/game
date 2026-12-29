import type { Deaf } from '../../../data/kings';
import { STANCE_IDS } from '../../../data/skills';
import { josa } from '../../korean';
import { pick } from '../../rng';
import type { Battle, Order, StanceId, Unit } from '../../types';
import { benumbed } from '../deeds';
import { foeAct, shape, takeStance } from '../foes';
import { canAct, living, poised, seatOf, seated, unitOf } from '../state';
import { lineup, marchBefore } from '../turn';
import { gauge, getsUp, improvise, intend, lieDown, slump, type BossRule } from './rule';

/** 귀를 세운 모습과 주저앉은 모습 */
const FORMS = { prick: 1, down: 2 };

/** 귀를 닫은 왕. 되묻는 자세로 새로 바꾼 첫 사람의 말에 귀를 세우고, 다음 턴에 그 사람을 들이받는다. 받히고도 같은 자세면 한 마디를 알아듣는다 */
export const deaf = (d: Deaf): BossRule => ({
  // 누가 먼저 말을 걸었는지를 운이 가르지 않게 한다
  steady: true,

  begin(_b, u) {
    u.mem.gauge = 0;
  },

  plan(b, ev, u) {
    if (u.mem.down) {
      lieDown(u, d.down);
      return;
    }
    takeStance(b, u);
    const who = speakerOf(b, u);
    shape(ev, u, who ? FORMS.prick : 0);
    if (who) intend(u, d.answers, who.uid);
    else if (u.mem.unheard === b.round - 1) intend(u, d.sweeps);
    else improvise(b, u, d.moves);
    const open = questions(b, u, d);
    const target = who && { target: who.uid };
    // 새로 말을 걸 사람이 없으면 묻지 않는다. 혼자 남아 들이받히는 턴이 그렇다
    if (open.length === 0) {
      u.tell = { text: who ? '귀를 세우고 달려든다' : '풀을 씹는다', tone: 'warn', ...target };
      return;
    }
    const pose = pick(b.rng, open);
    Object.assign(u.mem, { ask: STANCE_IDS.indexOf(pose), askAt: b.round });
    u.tell = { text: `“${d.asks[pose]}?”`, tone: 'warn', ...target };
  },

  opens(b, _u, orders) {
    lineup(b, orders).forEach((uid, i) => (unitOf(b, uid).mem.nth = i + 1));
  },

  act: foeAct,

  dusk(b, ev, u) {
    // 제 차례에 굳어 있었으면 듣지도 들이받지도 않고, 듣던 말을 다음 턴으로 넘긴다. 들이받은 뒤에 굳은 것은 상관없다
    if (u.mem.down || u.mem.acted !== b.round) return;
    const who = speakerOf(b, u);
    const again = who && repeats(b, u, who);
    if (who && again) {
      gauge(ev, u, u.mem.gauge! + 1);
      ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${who.name}의 말을 알아들었다!`, tone: 'good' });
    } else if (who) ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${who.name}의 말을 잘못 들었나 하고 고개를 젓는다`, tone: 'plain' });
    if (u.mem.gauge! >= d.words) {
      delete u.mem.heard;
      slump(ev, u, FORMS.down, d.falls, `이제야 다 알아들었다! ${josa(u.name, '이', '가')} 주저앉았다.`, true);
      return;
    }
    const next = asked(b, u) === undefined ? undefined : hails(b, u, asked(b, u)!)[0];
    u.mem.heard = next ? seatOf(b, next) : 0;
    u.mem.heardPose = u.mem.ask!;
    if (next) ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${next.name}의 말에 귀를 세웠다`, tone: 'good' });
    else if (asked(b, u)) u.mem.unheard = b.round;
  },

  end(_b, ev, u) {
    if (u.mem.down && getsUp(ev, u, `${josa(u.name, '이', '가')} 느릿느릿 일어나 다시 귀를 닫았다`)) gauge(ev, u, 0);
  },
});

/** 이번 턴에 되물은 자세 */
export const asked = (b: Battle, u: Unit): StanceId | undefined => (u.mem.askAt === b.round && !u.mem.down ? STANCE_IDS[u.mem.ask!] : undefined);
/** 지난 턴에 말을 걸어, 이번 턴에 들이받힐 사람 */
export const speakerOf = (b: Battle, u: Unit): Unit | undefined => ((who) => (who && who.hp > 0 ? who : undefined))(seated(b, u.mem.heard));
/** 들이받히면서도 같은 자세로 서 있는지 */
export const repeats = (b: Battle, u: Unit, who: Unit): boolean => canAct(who) && who.mem.posed === b.round && STANCE_IDS.indexOf(who.stance) === u.mem.heardPose;
/** 이 자세로 새로 바꾸면 말을 거는 것이 되는 사람인지. 하던 말을 잇는 사람은 새 말을 걸지 못한다 */
export const mayHail = (b: Battle, u: Unit, x: Unit, pose: StanceId): boolean => canAct(x) && poised(x) && x.uid !== speakerOf(b, u)?.uid && x.mem.pose !== STANCE_IDS.indexOf(pose);
/** 되물은 자세로 새로 바꾼 사람들. 먼저 움직이는 사람부터다 */
const hails = (b: Battle, u: Unit, pose: StanceId): Unit[] =>
  living(b, 'ally').filter((x) => x.stance === pose && x.mem.posed === b.round && mayHail(b, u, x, pose)).sort((a, c) => a.mem.nth! - c.mem.nth!);
/** 이 명령대로면 제 차례 전에 굳어, 이번 턴에는 듣지도 들이받지도 못하는지. 듣던 말은 다음 턴으로 넘어간다. b는 턴이 시작될 때의 싸움이다 */
export const deafened = (b: Battle, u: Unit, orders: Record<string, Order>): boolean => !canAct(u) || benumbed(marchBefore(b, orders, u), u);
/** 되물을 수 있는 자세. 바로 앞에 물은 것과, 아무도 새로 바꿀 수 없는 것은 묻지 않는다 */
function questions(b: Battle, u: Unit, d: Deaf): StanceId[] {
  return (Object.keys(d.asks) as StanceId[]).filter((p) => STANCE_IDS.indexOf(p) !== u.mem.ask && living(b, 'ally').some((x) => mayHail(b, u, x, p)));
}
