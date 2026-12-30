import type { Run } from '../core/run';
import { accountWindow, changeWindow, leaveWindow, refusal, sidesWindow, signWindow, spareWindow, tellWindow, type SignKind, type Standing } from '../ui/accountWindows';
import { confirmWindow } from '../ui/window';
import { josa, listed } from '../ui/words';
import type { Cloud, Met, Reply } from './cloud';
import type { Welcome } from '../net';

/** 첫 화면에 시키는 일 */
interface Title {
  /** 지금 칸에 맞게 다시 그리고 서버와 맞춘다 */
  redraw(): Promise<Met>;
  /** 무엇을 기다리는지 알린다. 다 기다렸으면 null */
  wait(what: string | null): void;
}
/** 답을 듣지 못했지만 서버에서는 바뀌었을 수 있다. 옛 비밀번호로는 더 되지 않는다 */
const UNHEARD = '답을 듣지 못했다. 바뀌었을 수도 있으니 새 비밀번호로 로그인해 본다.';
/** 옮길 캐릭터에 관해 알리는 창의 제목 */
const GUESTS = '하던 캐릭터';
/** 두 저장 가운데 하나를 고르다가 알리는 창의 제목 */
const SIDES = '어느 쪽을 이을까';
/** 서버와 맞추기를 기다리는 가장 긴 시간(ms). 더 걸리면 첫 화면을 돌려주고, 답은 아무 창도 떠 있지 않을 때 온 것만 쓴다 */
const HOLD = 6000;
const names = (runs: readonly Run[]): string => listed(runs.map((r) => r.party[0]!.name));

/** 계정에 관한 창을 차례로 열고 서버에 묻는다. 첫 화면에서만 쓴다 */
export class AccountDesk {
  constructor(private readonly cloud: Cloud, private readonly title: Title) {}

  /** 계정을 쓸 수 없는 화면이면 null */
  get standing(): Standing | null {
    const { cloud } = this;
    return cloud.on ? { name: cloud.name, signed: cloud.signed, sent: cloud.unsent.length === 0, down: cloud.down } : null;
  }

  async open(): Promise<void> {
    const { standing, cloud } = this;
    if (!standing) return;
    if (standing.name === null) return this.sign('login');
    switch (await accountWindow(standing, cloud.guests(), cloud.room)) {
      case 'login':
        return this.sign('login');
      case 'move':
        // 맞추지 못했으면 어느 칸이 비었는지 모른다
        if (!(await this.refresh())) return tellWindow(GUESTS, '계정의 저장을 확인하지 못해 옮기지 않았다. 하던 캐릭터는 이 기기에 그대로 있다.');
        return this.move();
      case 'logout':
        return this.logout();
      case 'change': {
        let got: Welcome | null = null;
        const done = await changeWindow(standing.name, async ({ pass, next }) => {
          const r = await cloud.change(pass, next);
          if (r.ok) got = r.got;
          return !r.ok && r.why === 'offline' ? UNHEARD : this.no(r, '지금 비밀번호가 다르다');
        });
        if (done) await this.spare(got);
        return;
      }
      case 'leave':
        if (await leaveWindow(standing.name, async ({ pass }) => {
          const r = await cloud.leave(pass);
          return !r.ok && r.why === 'offline' ? '답을 듣지 못했다. 지워졌을 수도 있으니 잠시 뒤에 다시 해 본다.' : this.no(r, '비밀번호가 다르다');
        })) await this.refresh();
        return;
    }
  }

  private no(r: Reply<unknown>, wrong: string): string | null {
    return r.ok ? null : refusal(r.why, wrong, r.after);
  }
  /** 첫 화면을 다시 그리고, 서버와 맞출 때까지 기다린다. 제때 맞췄으면 true */
  private async refresh(): Promise<boolean> {
    const meeting = this.title.redraw();
    this.title.wait('계정의 저장을 확인하는 중이다');
    const got = await Promise.race([meeting, new Promise<Met>((ok) => setTimeout(ok, HOLD, 'missed'))]);
    this.title.wait(null);
    return got !== 'missed';
  }
  private async spare(w: Welcome | null): Promise<void> {
    if (w?.spare) await spareWindow(w.id, w.spare);
  }

  async sign(first: SignKind): Promise<void> {
    const { cloud } = this;
    let who = cloud.name ?? '';
    for (let kind: SignKind | null = first; kind; ) {
      const now: SignKind = kind;
      let got: Welcome | null = null;
      const pick = await signWindow(now, who, async ({ id, pass, spare, next }) => {
        const r = await (now === 'login' ? cloud.login(id, pass) : now === 'join' ? cloud.join(id, pass) : cloud.regain(id, spare, next));
        if (r.ok) got = r.got;
        if (!r.ok && r.why === 'offline' && now === 'regain') return UNHEARD;
        return this.no(r, now === 'regain' ? '아이디나 되찾기 글이 다르다' : '아이디나 비밀번호가 다르다');
      }, (id) => (who = id)); // 다른 창으로 넘어가도 적은 아이디를 다시 적지 않게 한다
      if (pick === 'done') {
        await this.spare(got);
        // 맞추지 못했으면 어느 칸이 비었는지 아직 모른다
        if (await this.refresh()) await this.welcome();
        return;
      }
      kind = pick;
    }
  }

  /** 로그인하지 않고 하던 캐릭터가 있으면 옮길지 묻는다 */
  private async welcome(): Promise<void> {
    const guests = this.cloud.guests();
    if (guests.length === 0) return;
    const who = names(guests);
    if (!this.cloud.room) return tellWindow(GUESTS, `계정에 빈 자리가 없어 이 기기에서 하던 ${josa(who, '을', '를')} 옮길 수 없다. 로그아웃하면 다시 보인다.`);
    if (await confirmWindow(GUESTS, `이 기기에서 하던 ${josa(who, '을', '를')} 계정으로 옮길까? 옮기면 다른 기기에서도 이어서 한다. 옮기지 않으면 로그아웃했을 때 다시 보인다.`, '옮긴다', '그대로 둔다')) await this.move();
  }
  private async move(): Promise<void> {
    if (this.cloud.adopt() === null) return tellWindow(GUESTS, '다른 창에서 로그아웃해 옮기지 않았다. 하던 캐릭터는 이 기기에 그대로 있다.');
    const why = this.cloud.room ? '이 브라우저에 저장할 자리가 없어' : '계정에 빈 자리가 모자라';
    await this.refresh();
    const left = this.cloud.guests();
    if (left.length > 0) await tellWindow(GUESTS, `${why} ${josa(names(left), '은', '는')} 옮기지 못했다. 로그아웃하면 다시 보인다.`);
  }

  private async logout(): Promise<void> {
    const { cloud, title } = this;
    if (!(await confirmWindow('로그아웃', '이 기기에서 계정의 캐릭터를 치운다. 다시 로그인하면 돌아온다.', '로그아웃', '그만둔다'))) return;
    if (cloud.signed && cloud.unsent.length > 0) {
      title.wait('계정에 보내는 중이다');
      await Promise.all(cloud.unsent.map((s) => cloud.push(s)));
      title.wait(null);
    }
    if (cloud.unsent.length > 0 && !(await confirmWindow('로그아웃', '아직 계정에 보내지 못한 것이 있다. 지금 나가면 그만큼 사라진다.', '로그아웃', '그만둔다', true))) return;
    cloud.logout();
    await title.redraw();
  }

  /** 두 기기에서 따로 이어서 한 칸이면 고르게 한다. 이을 칸을 돌려주고, 그만두었으면 null이다 */
  async settle(want: number): Promise<number | null> {
    let slot = want;
    for (let again = false; ; again = true) {
      const clash = this.cloud.clash(slot);
      if (!clash) return slot;
      let [moved, here] = [false, false];
      const done = await sidesWindow(clash, again, async (side) => {
        here = side === 'here';
        const r = await this.cloud.choose(slot, side, clash);
        moved = !r.ok && r.why === 'stale';
        // 그사이에 바뀌었으면 창을 닫고 새로 받아 다시 고르게 한다. 이 기기의 것은 서버에 알리지 못해도 이어서 하고, 다음에 맞출 때 다시 고른다
        if (r.ok || moved || side === 'here') return null;
        if (r.why === 'full') return '서버에 저장할 자리가 없다. 이 기기의 것은 이을 수 있다.';
        return r.why === 'offline' || r.why === 'login' ? `${r.why === 'login' ? '로그인이 풀려' : '서버에 닿지 않아'} 지금은 계정의 것을 이을 수 없다. 이 기기의 것은 이을 수 있다.` : this.no(r, '');
      });
      if (!moved) return done ? slot : null;
      if (!(await this.refresh())) {
        await tellWindow(SIDES, '계정의 저장을 확인하지 못했다. 잠시 뒤에 다시 고른다.');
        return null;
      }
      // 다시 맞추며 이 기기의 것이 빈 칸으로 비켜났으면 그 칸에서 잇는다
      if (here) slot = this.cloud.shifts.get(slot) ?? slot;
      else if (!this.cloud.clash(slot) && this.cloud.holds(slot, clash.hash)) {
        await tellWindow(SIDES, '계정의 것이 그사이에 사라졌다. 이 기기의 것은 그대로 있다.');
        return null;
      }
    }
  }
}
