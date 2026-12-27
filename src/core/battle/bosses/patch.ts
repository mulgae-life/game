import { CLASSES } from '../../../data/classes';
import type { Patch } from '../../../data/kings';
import { josa } from '../../korean';
import { pick } from '../../rng';
import type { Battle, ClassId, Command, Law, StanceId, Unit } from '../../types';
import { foeAct, takeStance } from '../foes';
import { living } from '../state';
import { blows, casts, gauge, getsUp, improvise, intend, lieDown, slump, type BossRule } from './rule';

/** 바뀐 것을 써먹어 때리는지. 느린 사람이 먼저면 느린 자세로, 맞바꿨으면 수비 자세로, 기본 공격이 올랐으면 기본 공격으로, 직업을 조정했으면 오른 직업으로 치는 것이다 */
export function exploits(law: Law, x: Unit, stance: StanceId, cmd: Command | null): boolean {
  switch (law.id) {
    case 'slow':
      return stance === 'guard' || stance === 'counter';
    case 'swap':
      return stance === 'guard';
    case 'basic':
      return cmd === null || cmd.kind === 'attack';
    case 'job':
      return x.cls === law.gains;
  }
}
/** 고친 내역을 한 줄로 읽는 말 */
const lawText = (d: Patch, law: Law): string => {
  const { says } = d.notes.find((n) => n.id === law.id)!;
  const job = (c: ClassId | undefined, how: string): string[] => (c ? [`${CLASSES[c].name} ${how}`] : []);
  return law.id === 'job' ? `${says}: ${[...job(law.gains, '상향'), ...job(law.loses, '하향')].join(', ')}` : says;
};

/** 몇 턴마다 고친 내역을 읽는 왕. 다음 턴부터 다음 내역까지 세상이 정말 그렇게 바뀐다. 바뀐 것을 써먹어 때리면 버그가 쌓이고, 다 쌓이면 긴급 점검에 들어가 멎는다 */
export const patch = (d: Patch): BossRule => {
  /** 다음에 바꿀 것. 지금의 것이나 방금 되돌린 것과 다른 것을 고른다 */
  const draft = (b: Battle, u: Unit): Law => {
    const was = b.law?.id ?? d.notes[(u.mem.undid ?? 0) - 1]?.id;
    const note = pick(b.rng, d.notes.filter((n) => n.id !== was));
    const [up, down] = [note.up ?? 1, note.down ?? 1];
    if (note.id !== 'job') return { id: note.id, up, down };
    const here = living(b, 'ally').flatMap((x) => (x.cls ? [x.cls] : []));
    const gains = pick(b.rng, here);
    const rest = here.filter((c) => c !== gains);
    return { id: note.id, up, down, gains, ...(rest.length > 0 ? { loses: pick(b.rng, rest) } : {}) };
  };
  return {
    begin(_b, u) {
      Object.assign(u.mem, { gauge: 0, left: 0 });
    },

    plan(b, _ev, u) {
      if (u.mem.down) {
        lieDown(u, d.down);
        return;
      }
      if (u.mem.left! <= 0) {
        u.stance = 'normal';
        intend(u, d.reads, undefined, { text: d.hint, tone: 'info' });
        return;
      }
      u.mem.left! -= 1;
      takeStance(b, u);
      improvise(b, u, d.moves);
    },

    act(b, ev, u) {
      if (!casts(u, d.reads)) {
        foeAct(b, ev, u);
        return;
      }
      Object.assign(u.mem, { left: d.every - 1, read: 1 });
      ev.push({ t: 'act', uid: u.uid }, { t: 'mobskill', uid: u.uid, skill: d.reads, targets: [u.uid] }, { t: 'log', text: `${josa(u.name, '이', '가')} 고친 내역을 읽는다`, tone: 'plain' });
    },

    after(b, ev, u, _actor, cmd) {
      const { law } = b;
      const fresh = blows(b, u);
      if (u.hp <= 0 || u.mem.down || !law) return;
      for (const x of fresh) {
        if (x.mem.bugged === b.round || !exploits(law, x, x.stance, cmd)) continue;
        x.mem.bugged = b.round;
        gauge(ev, u, u.mem.gauge! + 1);
        if (u.mem.gauge! < d.bugs) continue;
        b.law = null;
        Object.assign(u.mem, { left: 0, read: 0, undid: 1 + d.notes.findIndex((n) => n.id === law.id) });
        slump(ev, u, 0, d.maint, `버그가 너무 많다! ${josa(u.name, '이', '가')} 긴급 점검에 들어가 고친 것이 모두 되돌아간다`, true);
        return;
      }
    },

    end(b, ev, u) {
      if (u.mem.down) {
        if (getsUp(ev, u, '점검이 끝났다')) gauge(ev, u, 0);
        return;
      }
      if (!u.mem.read) return;
      // 읽은 턴에는 이미 할 일을 정했으므로, 다음 턴부터 바뀐다
      u.mem.read = 0;
      b.law = draft(b, u);
      ev.push({ t: 'say', uid: u.uid, text: lawText(d, b.law) });
    },
  };
};
