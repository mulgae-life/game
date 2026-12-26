import { weighted } from '../../rng';
import type { Battle, BattleEvent, MobSkillId, Unit } from '../../types';
import { mend } from '../damage';
import { foeAct, foeSkill, foil, takeStance } from '../foes';
import { clearStatus, has, living, ratio, setStatus, spend, summon } from '../state';
import { intend, type BossRule } from './rule';

/** 여의주에 빛이 다 차는 데 걸리는 턴 */
export const ORB_FULL = 5;
/** 여의주를 잃고 다시 빚기까지의 턴 */
const ORB_BACK = 3;

/** 이번 턴이 끝나면 빛이 다 차는 여의주인지. 지금 굳히면 빛이 한 턴 멎는다. 이미 다 찼으면 해일이 정해져 있어 깨는 수밖에 없다 */
export const brimming = (u: Unit): boolean => u.mob === 'orb' && u.mem.light === ORB_FULL - 1;

const orbOf = (b: Battle): Unit | undefined => living(b, 'enemy').find((x) => x.mob === 'orb');

/** 여의주의 빛이 한 칸 찬다 */
function glow(ev: BattleEvent[], orb: Unit): number {
  const light = Math.min(ORB_FULL, (orb.mem.light ?? 0) + 1);
  orb.mem.light = light;
  orb.tell = { text: `빛 ${light}/${ORB_FULL}`, tone: light >= ORB_FULL ? 'warn' : 'info' };
  if (orb.form !== light - 1) {
    orb.form = light - 1;
    ev.push({ t: 'form', uid: orb.uid, form: orb.form });
  }
  return light;
}

/** 이무기. 여의주에 빛이 다 차면 해일을 일으키고 상처를 씻는다. 여의주를 깨면 비늘이 들뜬다 */
export const imugi: BossRule = {
  begin(_b, u) {
    u.mem.scale = u.def;
  },

  plan(b, ev, u) {
    takeStance(b, u);
    if (u.status.under) {
      intend(u, 'surge', undefined, { text: '물이 부푼다', tone: 'warn' });
      return;
    }
    const orb = orbOf(b);
    // 굳은 여의주에는 빛이 차지 않는다
    if (orb && !has(orb, 'stun') && glow(ev, orb) >= ORB_FULL) {
      intend(u, 'tidal', undefined, { text: '해일', tone: 'warn' });
      return;
    }
    // 실제로 빚을 때까지 지우지 않는다. 빚으려던 턴에 굳어도 다음에 다시 빚는다
    if (!orb && u.mem.bare !== undefined) {
      u.mem.bare = Math.max(0, u.mem.bare - 1);
      if (u.mem.bare === 0) {
        intend(u, 'neworb', undefined, { text: '여의주를 빚는다', tone: 'info' });
        return;
      }
    }
    if (ratio(u) <= 0.45 && !u.spent.includes('dive')) {
      intend(u, 'dive', undefined, { text: '물속으로 숨는다', tone: 'info' });
      return;
    }
    intend(u, weighted<MobSkillId>(b.rng, { waterbite: 4, coil: 3, tailswipe: 3 }));
  },

  act(b, ev, u) {
    const skill = u.plan?.kind === 'skill' ? u.plan.skill : null;
    switch (skill) {
      case 'dive':
        spend(u, 'dive');
        ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill, targets: [] }, { t: 'log', text: '이무기가 물속으로 사라졌다. 곧 솟구친다!', tone: 'bad' });
        setStatus(ev, u, 'under', 1);
        return;
      case 'neworb':
        ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill, targets: [] }, { t: 'log', text: '이무기가 새 여의주를 빚어냈다. 비늘이 다시 단단해진다.', tone: 'bad' });
        u.def = u.mem.scale ?? u.def;
        delete u.mem.bare;
        summon(b, ev, ['orb']);
        return;
      case 'surge':
        clearStatus(b, ev, u, 'under');
        break;
      case 'tidal': {
        const orb = orbOf(b);
        ev.push({ t: 'act', uid: u.uid });
        foeSkill(b, ev, u, 'tidal');
        mend(ev, u, u.maxHp * 0.12);
        if (!orb) return;
        orb.mem.light = 0;
        orb.form = 0;
        orb.tell = null;
        ev.push({ t: 'form', uid: orb.uid, form: 0 });
        return;
      }
    }
    foeAct(b, ev, u);
  },

  after(b, ev, u) {
    const orb = b.units.find((x) => x.mob === 'orb' && x.hp <= 0 && !x.gone);
    if (!orb || u.hp <= 0) return;
    orb.gone = true;
    u.mem.bare = ORB_BACK;
    u.def = 0;
    foil(u, 'orb');
    ev.push({ t: 'log', text: '여의주가 깨졌다! 이무기의 비늘이 들뜬다', tone: 'gold' });
    setStatus(ev, u, 'broken', 2);
  },
};
