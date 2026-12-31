import { Sound } from '../audio/Sound';
import { realign } from '../core/cave';
import { carve } from '../core/deeds';
import { buddyOf, caveOf, flagged, followPlans, landsHere, leader, newRun, placeOf, raiseFlag, resettle, sittersHere, type Run } from '../core/run';
import { blackout, dayOf, goalOf, headsOf, todayOf, unheard } from '../core/story';
import type { BossId, Dir, RegionId } from '../core/types';
import { FEATS } from '../data/feats';
import { PROLOGUE } from '../data/story/village';
import { fontsFor } from '../fonts';
import { isCalm, loadSettings, onStill, saveSettings } from '../settings';
import { fleeting, inApp } from '../store';
import { tellWindow, whereWords } from '../ui/accountWindows';
import type { Switches } from '../ui/BattlePanel';
import { hasMouse, keyOf, onUiSound } from '../ui/dom';
import { guideWindow } from '../ui/guideWindow';
import { heroWindow } from '../ui/heroWindow';
import { journalWindow } from '../ui/journalWindow';
import { characterWindow, fetching, nameWindow, opening, slotWindow, type Loading, type NewHero, type SlotNote } from '../ui/loginWindows';
import { menuWindow, tuneWindow, type Desk } from '../ui/menuWindow';
import { heroVital } from '../ui/PartyBar';
import { Shell } from '../ui/Shell';
import { warmBust } from '../ui/sprite';
import { TitleScreen, type TitlePick, type TitleView } from '../ui/titleScreen';
import { receiveWindow, sendWindow } from '../ui/transferWindows';
import { dress, onDensity } from '../ui/dress';
import { snack } from '../ui/snack';
import { dismissTop, haltWindow } from '../ui/window';
import { Stage } from '../view/Stage';
import { AccountDesk } from './AccountDesk';
import { stayAwake } from './awake';
import { guardBack } from './back';
import { Cloud, type Met, type Moved } from './cloud';
import { Ending } from './Ending';
import { Fight } from './Fight';
import type { Host } from './host';
import { canSave, claim, clearRun, hasShelved, loadRun, loadRuns, markRecent, runText, saveRun, slotToResume, taken } from './storage';
import { Story } from './Story';
import { packRun, unpackRun } from './transfer';
import { Walk } from './Walk';

/** 이어서 하기 전에 서버와 맞추는 것을 기다리는 시간(ms). 넘으면 기기의 저장으로 한다 */
const HOLD = 3000;
/** 하던 칸을 서버에 묻지 못했을 때 다시 묻는 간격(ms)과 횟수. 깨어난 직후에는 첫 물음이 끊기기도 한다 */
const [AGAIN, AGAINS] = [4000, 3];
/** 다른 기기가 하던 칸을 바꿔 판을 멈출 때의 제목과 글 */
const MOVED: Record<Moved, [string, string]> = {
  ahead: ['다른 기기에서 이어서 했다', '이 캐릭터를 다른 기기에서 이어서 했다. 다시 열면 그 뒤부터 한다.'],
  torn: ['두 기기에서 이어서 했다', '이 캐릭터를 다른 기기에서도 이어서 했다. 다시 열고 어느 쪽을 이을지 고른다.'],
  gone: ['다른 기기에서 지웠다', '이 캐릭터를 다른 기기에서 지웠다. 다시 열면 남은 캐릭터가 나온다.'],
};
/** 이으려는 사이에 그 칸이 바뀌어 열지 않을 때 */
const LOST = ['이어서 한다', '그사이에 다른 곳에서 이 캐릭터를 지웠거나 바꿨다. 첫 화면에서 다시 고른다.'] as const;

const KEY_DIR: Record<string, Dir> = { arrowup: 'up', w: 'up', arrowdown: 'down', s: 'down', arrowleft: 'left', a: 'left', arrowright: 'right', d: 'right' };

/** 첫 화면에서 판을 고르고, 저장하고, 입력을 나눠 준다. 판 안의 일은 Walk, Fight, Ending이 맡는다 */
export class Game implements Host {
  readonly shell: Shell;
  readonly stage: Stage;
  readonly sound: Sound;
  readonly settings = loadSettings();
  readonly story: Story;
  readonly fight: Fight;
  readonly walk: Walk;
  readonly ending: Ending;
  private readonly switches: Switches = { command: this.settings.lead, fast: this.settings.fast, auto: false };
  private now: Run | null = null;
  private slot = 0;
  /** 전투나 창이 떠 있어 지도 입력을 받지 않는 동안 */
  private busy = false;
  private keys: Dir[] = [];
  /** 저장할 수 없다는 것을 이미 알렸는지 */
  private warned = false;
  /** 지난번 저장을 기기에 적지 못했다. 하던 것이 이 창에만 있다 */
  private unkept = false;
  private loaded: Loading = { share: 0, cut: false };
  /** 이 창의 표 */
  private readonly tab = Math.random().toString(36).slice(2);
  private readonly cloud = new Cloud(this.tab);
  private readonly accounts = new AccountDesk(this.cloud, { redraw: () => this.redraw(), wait: (what) => this.title?.wait(what) });
  /** 첫 화면에서 서버와 맞추는 일 */
  private meeting: Promise<Met> | null = null;
  /** 칸을 고쳐도 되는 맞추기. 기다리다 그만두면 비워, 늦게 온 답이 칸을 바꾸지 않게 한다 */
  private turn: object | null = null;
  /** 첫 화면에서 고른 일을 하는 중. 다 할 때까지 다른 단추를 받지 않는다 */
  private holding = false;
  /** 첫 화면에 그려 둔 것이 낡았다 */
  private stale = false;
  /** 싸우는 동안 다른 기기가 이 칸을 이어서 한 것을 알았다 */
  private stray = false;
  /** 다른 창에 자리를 내주었거나 화면을 잃어 더 이어 갈 수 없다 */
  private halted = false;
  private title: TitleScreen | null = null;

  constructor(app: HTMLElement, fonts: Promise<unknown>) {
    this.sound = new Sound(this.settings);
    this.story = new Story(this);
    this.shell = new Shell({
      onHold: (dir) => !this.busy && this.stage.field.hold(dir),
      onTap: (x, y) => !this.busy && this.stage.field.touch(x, y),
      onHero: (uid) => this.people(uid),
      onSkills: () => this.people('me', 'skills'),
      onJournal: () => this.during(() => journalWindow(this.run)),
      onMenu: () => this.menu(),
      onMap: () => this.during(() => this.lookMap()),
      onInfo: () => this.fight.look(),
      onAct: () => this.walk.act(),
      onGoal: () => this.walk.errand(),
      onSwitch: () => this.apply(),
      onCover: () => this.stage.field.frame(),
      talk: this.story,
    });
    app.replaceChildren(this.shell.root);
    this.stage = new Stage(this.shell.stageBox, { sfx: (name, o) => this.sound.play(name, o), onProgress: (share, cut) => (this.loaded = { share, cut }), onLost: () => this.blackout(), fonts });
    this.shell.connect(this.stage.battle, this.switches);
    this.stage.battle.plates = () => this.shell.plates();
    this.stage.battle.signs = () => this.shell.signs();
    this.stage.battle.notch = () => this.shell.notch();
    this.stage.field.lids = () => this.shell.lids();
    this.stage.field.headCover = () => this.shell.headCover();
    this.stage.field.thin = (under) => this.shell.thin(under);
    this.stage.battle.foot = this.stage.field.footRoom = () => this.shell.footRoom();
    this.fight = new Fight(this, this.switches);
    this.walk = new Walk(this);
    this.ending = new Ending(this);
    onUiSound((name) => this.sound.play(name));
    window.addEventListener('keydown', (e) => this.onKey(e));
    window.addEventListener('keyup', (e) => this.onKeyUp(e));
    window.addEventListener('blur', () => this.releaseKeys());
    window.addEventListener('resize', () => dress(this.settings));
    onDensity(() => {
      dress(this.settings);
      this.stage.resize();
      this.title?.fit();
    });
    const eye = window.visualViewport;
    eye?.addEventListener('resize', () => document.documentElement.classList.toggle('zoomed', eye.scale > 1.01));
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) return this.back();
      if (!this.fight.live) this.save();
      // 닫히는 화면이 보낼 수 있는 양에는 끝이 있어 하던 칸부터 보낸다
      for (const s of this.cloud.unsent.sort((a, b) => Number(b === this.slot) - Number(a === this.slot))) this.cloud.part(s);
    });
    this.cloud.onStray = (slot) => {
      if (this.now && slot === this.slot) void this.look();
    };
    window.addEventListener('storage', () => this.heed());
    window.setInterval(() => this.second(), 1000);
    onStill(() => this.settle());
    guardBack({ undo: () => dismissTop() || (this.fight.live && this.shell.battle.asking && this.shell.battle.stepBack()), warn: (ms) => this.warn(ms) });
    stayAwake();
    this.settle();
  }

  // ───────── 첫 화면 ─────────

  open(): void {
    this.now = null;
    this.busy = true;
    this.shell.setMode('title');
    this.shell.setDark(false);
    this.sound.music('title');
    this.cloud.follow();
    this.title?.close();
    this.title = new TitleScreen(isCalm(this.settings), (p) => void this.pick(p));
    this.title.open(this.shell.root, this.view());
    void this.meet();
  }

  /** 다시 보인다. 가려져 있던 동안 다른 기기에서 했을 수 있다 */
  private back(): void {
    if (this.now) return void this.look();
    if (!this.title || this.title.root.inert) return;
    // 창이 떠 있으면 닫힌 뒤에 맞춘다
    this.turn = null;
    if (!this.holding) void this.meet();
  }

  /** 다른 창이 칸이나 계정을 바꾸는 순간 알아챈다. 고른 일을 하는 중이면 다 한 뒤에 본다 */
  private heed(): void {
    if (this.now) {
      this.cloud.renew();
      this.yields();
      return;
    }
    this.stale = true;
    if (!this.holding && this.title && !this.title.root.inert) this.follow();
  }
  /** 다른 창에서 바꾼 것을 첫 화면에 옮긴다. 로그인이 달라졌으면 서버와도 맞춘다 */
  private follow(): void {
    if (this.cloud.follow()) void this.redraw();
    else if (this.stale) this.paint();
  }

  /** 지금 열 수 있는 판. 새 판에서 한 저장이 있는 칸은 빼 둔다 */
  private runs(): (Run | null)[] {
    return loadRuns().map((run, slot) => (this.cloud.locked(slot) ? null : run));
  }

  private view(): TitleView {
    const saves = this.runs();
    const { standing } = this.accounts;
    const app = inApp();
    const warn = !canSave() ? '이 창에서는 저장이 되지 않는다. 이어서 하려면 보통 창으로 연다.'
      : hasShelved() ? '전에 하던 캐릭터는 지금 판과 맞지 않아 열 수 없다. 따로 보관해 두었다.'
      : app ? `${app} 안에서 열었다. 저장이 따로 남으니 브라우저로 여는 편이 낫다.`
      : standing?.name && !standing.signed ? '로그인이 풀렸다. 설정에서 다시 로그인하면 계정에 이어서 보관한다.'
      : fleeting() && !standing?.signed && saves.some((s) => s !== null && s.beaten.length > 0) ? '이 기기는 7일 동안 열지 않은 저장을 지울 수 있다. 막는 법은 설정에 있다.'
      : '';
    const some = saves.some((s) => s !== null) || saves.some((_, slot) => this.cloud.locked(slot));
    const first = some ? 'slots' : 'help';
    return { saves, at: slotToResume(saves), warn, kept: some ? whereWords(standing) : '', small: standing?.name !== null ? [first, 'settings'] : some ? [first, 'sign', 'settings'] : ['sign', 'settings'] };
  }

  /** 첫 화면을 지금 칸에 맞게 다시 그린다. 창이 떠 있으면, 닫을 때 초점이 돌아갈 단추를 없애지 않게 닫힌 뒤로 미룬다 */
  private paint(): void {
    this.stale = document.querySelector('dialog[open]') !== null;
    if (!this.stale) this.title?.show(this.view());
  }
  /** 첫 화면을 다시 그리고 서버와 맞춘다 */
  private redraw(): Promise<Met> {
    this.paint();
    return this.meet();
  }

  /** 서버와 맞춘다. 첫 화면에 아무 창도 떠 있지 않을 때만 칸을 고친다 */
  private async meet(): Promise<Met> {
    const { title } = this;
    if (!title || !this.cloud.signed) return 'missed';
    const turn = (this.turn = {});
    const free = (): boolean => this.turn === turn && this.title === title && !title.root.inert && !document.querySelector('dialog[open]');
    const meeting = this.cloud.meet(free).then((got) => {
      if (got === 'missed' && this.turn === turn) this.turn = null;
      // 묻는 사이에 로그인이 풀린 것을 알았으면 그 말도 띄운다
      if ((got === 'changed' || !this.cloud.signed) && this.title === title) this.paint();
      return got;
    }).finally(() => {
      if (this.meeting === meeting) this.meeting = null;
    });
    this.meeting = meeting;
    return meeting;
  }

  /** 고른 일을 한다. 칸을 여는 일이면 다른 기기에서 한 것을 먼저 받는다 */
  private async pick(p: TitlePick): Promise<void> {
    if (this.holding) return;
    this.holding = true;
    try {
      const got = p.kind === 'new' || p.kind === 'slots' ? await this.fresh() : 'same';
      // 맞추는 사이에 계정의 캐릭터가 왔으면 새로 만들지 않고 다시 고르게 한다
      if (p.kind !== 'new' || got !== 'changed') await this.choose(p);
    } finally {
      this.holding = false;
    }
    if (!this.title || this.title.root.inert) return;
    this.follow();
    // 창을 여느라 맞추지 못했거나 기다리다 그만두었으면 다시 맞춘다
    if (this.turn === null) void this.meet();
  }

  /** 서버와 맞추고 기다린다. 오래 걸리면 그 답은 쓰지 않는다 */
  private async fresh(): Promise<Met> {
    const { title } = this;
    if (!this.cloud.signed) return 'missed';
    title?.wait('계정의 저장을 확인하는 중이다');
    try {
      // 그만 기다리기로 한 것은 답이 와도 쓰지 않으므로 새로 맞춘다
      return await Promise.race([(this.turn && this.meeting) ?? this.meet(), new Promise<Met>((ok) => setTimeout(ok, HOLD, 'missed'))]);
    } finally {
      this.turn = null;
      title?.wait(null);
    }
  }

  /** 이 칸의 캐릭터를 잇는다. 서버와 맞추는 사이에 빈 칸으로 비켜났으면 옮겨 간 칸에서 잇고, 다른 캐릭터가 왔으면 다시 고르게 한다 */
  private async resume(slot: number): Promise<void> {
    const was = this.runs()[slot];
    /** 이름과 직업이 같고 한 시간이 줄지 않았으면 이어서 한 같은 캐릭터다 */
    const same = (): boolean => {
      const now = this.runs()[slot];
      const [a, b] = [was?.party[0], now?.party[0]];
      return a?.name === b?.name && a?.cls === b?.cls && (now?.seconds ?? 0) >= (was?.seconds ?? 0);
    };
    const got = await this.fresh();
    const moved = got === 'missed' ? undefined : this.cloud.shifts.get(slot);
    if (moved === undefined && got === 'changed' && !same()) return tellWindow(...LOST);
    return this.enter(moved ?? slot, null);
  }

  private async choose(p: TitlePick): Promise<void> {
    switch (p.kind) {
      case 'resume':
        return this.resume(p.slot);
      case 'settings': {
        const { free } = this.cloud;
        const pick = await menuWindow(this.settings, null, free >= 0, this.desk);
        if (pick === 'receive') return this.receive(free);
        if (pick === 'account') return this.accounts.open();
        return;
      }
      case 'help':
        return this.guide();
      case 'sign':
        return this.accounts.sign('login');
      case 'new':
        // 세 칸이 모두 새 판의 저장으로 잠겨 있으면 만들 자리가 없다
        return this.cloud.room ? this.create(this.cloud.free) : this.choose({ kind: 'slots' });
      case 'slots': {
        const runs = loadRuns();
        const shown = runs.map((_, slot) => runText(slot));
        const pick = await slotWindow(runs, this.notes(), this.cloud.name !== null);
        if (!pick) return;
        if (pick.kind === 'new') return this.create(pick.slot);
        if (pick.kind === 'receive') return this.receive(pick.slot);
        // 창을 열어 둔 사이에 다른 창이 이 칸을 바꿨으면 지금 있는 것을 보여 주고 다시 고르게 한다
        if (runText(pick.slot) !== shown[pick.slot]) return this.choose(p);
        if (pick.kind === 'resume') return this.resume(pick.slot);
        if (pick.kind === 'send') {
          const run = loadRuns()[pick.slot]!;
          await sendWindow(run, await packRun(run));
          return this.choose(p);
        }
        clearRun(pick.slot);
        this.cloud.erased(pick.slot);
        this.open();
        return;
      }
    }
  }

  private notes(): SlotNote[] {
    return loadRuns().map((_, slot) => (this.cloud.locked(slot) ? 'newer' : this.cloud.clash(slot) ? 'torn' : null));
  }

  /** 새 캐릭터를 둘 칸. 고르는 사이에 다른 창이 그 칸을 채웠으면 다른 빈 칸이다. 없으면 -1 */
  private vacant(slot: number): number {
    return loadRun(slot) || this.cloud.locked(slot) ? this.cloud.free : slot;
  }

  /** 다른 기기에서 하던 판을 빈 칸에 데려온다 */
  private async receive(want: number): Promise<void> {
    let slot = want;
    const keep = (run: Run): string | null => {
      if (!this.cloud.settled) return '다른 창에서 계정이 바뀌어 옮겨 오지 않았다. 이 창을 닫고 다시 한다.';
      slot = this.vacant(want);
      if (slot < 0) return '빈 자리가 없다. 캐릭터를 하나 지우고 다시 한다.';
      return this.cloud.place(slot, run) ? null : '이 브라우저가 저장을 막고 있어 옮겨 올 수 없다.';
    };
    if (!(await receiveWindow(unpackRun, keep))) return;
    this.cloud.saved(slot);
    markRecent(slot);
    this.open();
  }

  /** 직업과 이름을 고른다. 도중에 돌아가면 앞 창으로 간다 */
  private async create(slot: number): Promise<void> {
    let cls: NewHero['cls'] | null = 'warrior';
    for (;;) {
      cls = await characterWindow(cls);
      if (!cls) return;
      const rest = await nameWindow(cls);
      if (rest) return this.enter(slot, { cls, ...rest });
    }
  }

  private async enter(want: number, hero: NewHero | null): Promise<void> {
    // 앞이야기가 뜬 동안 첫 화면의 단추가 또 눌리면 판이 겹쳐 펼쳐진다
    if (!this.title || this.title.root.inert) return;
    const at = hero ? want : await this.accounts.settle(want);
    if (at === null) return;
    // 짓는 사이에 다른 창에서 로그인하거나 나갔으면 어느 쪽에 둘지 알 수 없다
    if (hero && !this.cloud.settled) return tellWindow('새 캐릭터', '다른 창에서 계정이 바뀌어 만들지 않았다. 첫 화면에서 다시 시작한다.');
    const slot = hero ? this.vacant(at) : at;
    if (slot < 0) return this.choose({ kind: 'slots' });
    const saved = hero ? null : (this.runs()[slot] ?? null);
    // 다른 창이나 다른 기기에서 지운 캐릭터다
    if (!hero && !saved) {
      this.paint();
      return tellWindow(...LOST);
    }
    this.title.root.inert = true;
    const run = saved ?? newRun(hero!.cls, (Math.random() * 0xffffffff) >>> 0, hero!.name, hero!.difficulty);
    // 저장한 뒤에 굴의 차례가 바뀌었을 수 있다. 그림을 받기 전에 맞춘다
    realign(run);
    // 그림을 받다가 다시 열어도 이름부터 다시 짓지 않게 한다
    if (hero) this.cloud.place(slot, run);
    claim(slot, this.tab);
    markRecent(slot);
    this.sound.music(null);
    const { name } = leader(run);
    const ready = Promise.all([this.bring(run), fontsFor(name)]).then(() => undefined);
    // 자정의 검은 화면에서 닫은 판은 마을이 비치지 않게 먼저 덮는다
    if (blackout(run)) this.shell.setDark(true, 0);
    // 앞이야기를 듣다가 닫은 판에는 처음부터 다시 들려준다
    const tale = unheard(run);
    const lift = await opening(this.shell.root, { lines: tale ? PROLOGUE : [`${placeOf(run)}. ${dayOf(run)}.`], long: tale, ready, progress: () => this.loaded, sfx: (n, rate) => this.sound.play(n, { rate }) });
    if (tale) raiseFlag(run, 'scene:prologue');
    this.title.close();
    this.title = null;
    this.slot = slot;
    // 저장한 뒤에 마을 배치와 권하는 짜임이 바뀌었을 수 있다
    if (run.place === 'town') resettle(run);
    followPlans(run);
    this.now = run;
    this.switches.auto = false;
    this.shell.log.clear();
    this.shell.toasts.clear();
    this.warned = false;
    this.stray = false;
    this.unkept = false;
    this.busy = false;
    this.save();
    this.during(async () => {
      this.walk.show();
      // 지금 들을 곡을 먼저 받는다
      this.sound.preload('battle');
      await lift();
      await this.walk.resume();
      if (tale) this.shell.log.add(hasMouse() ? '방향키나 WASD로 걷거나, 가고 싶은 곳을 누른다. 말은 Enter로 넘긴다.' : '지도를 누르거나, 누른 채 끌어서 걷는다', 'good');
    });
  }

  // ───────── 판 ─────────

  get run(): Run {
    if (!this.now) throw new Error('시작하지 않은 게임입니다');
    return this.now;
  }

  show(): void {
    this.walk.show();
  }

  prepare(regions: readonly RegionId[], cast?: readonly BossId[]): Promise<void> {
    return fetching(this.shell.root, this.stage.prepare(regions, cast), () => this.loaded);
  }

  settleIn(): Promise<void> {
    return fetching(this.shell.root, this.bring(this.run), () => this.loaded);
  }

  private readonly bring = (run: Run): Promise<void> => {
    if (run.loop > 0) warmBust(leader(run).cls, 3);
    return this.stage.prepare(landsHere(run), [], sittersHere(run), run.loop > 0);
  };

  /** 지도를 멈춰 두고 일을 치른 뒤 다시 움직이게 한다. onward이면 스틱을 밀고 있던 쪽으로 이어 걷는다 */
  during(work: () => Promise<void>, onward = false): void {
    if (this.busy || !this.now) return;
    const run = this.now;
    this.busy = true;
    this.releaseKeys();
    this.stage.field.freeze(true);
    void work().then(() => {
      // 첫 화면으로 나갔으면 풀어 줄 지도가 없다
      if (this.now !== run) return;
      this.busy = false;
      this.stage.field.sync();
      this.refresh();
      this.honor();
      this.save();
      this.stage.field.freeze(false);
      if (onward) this.stage.field.hold(this.shell.leaning);
    });
  }

  refresh(): void {
    const { run, shell } = this;
    shell.party.set(run.party.map((h) => heroVital(h, run.flags)));
    shell.setPlace(placeOf(run));
    shell.setDay(todayOf(run), headsOf(run));
    shell.setGoal(goalOf(run));
    shell.setPurse(run.coins, run.bag.acorn, run.wish);
    shell.setNews(flagged(run, 'skill-later'));
    shell.map.draw(run);
  }

  private people(uid: string, page: 'body' | 'skills' = 'body'): void {
    this.during(async () => {
      const was = buddyOf(this.run);
      await heroWindow(this.run, uid, () => this.refresh(), page);
      await this.walk.swapped(was);
    });
  }

  /** 새로 이룬 기록을 비석에 새기고 알린다 */
  private honor(): void {
    const fresh = carve(this.run);
    for (const id of fresh) {
      const f = FEATS.find((x) => x.id === id)!;
      this.shell.toasts.add({ icon: f.icon, title: `비석에 새겨졌다. ${f.name}`, text: f.desc });
    }
    if (fresh.length > 0) this.sound.play('mastery');
  }

  save(): boolean {
    if (this.halted || !this.now || this.yields()) return true;
    this.unkept = !saveRun(this.slot, this.now);
    if (!this.unkept) {
      this.cloud.saved(this.slot);
      if (this.stray) void this.look();
      this.stray = false;
      return true;
    }
    if (!this.warned) this.shell.log.add('이 브라우저가 저장을 막고 있어 창을 닫으면 처음부터 해야 한다', 'bad');
    this.warned = true;
    return false;
  }

  /** 다른 창이 같은 칸을 이어서 하면 물러난다. 뒤처진 쪽이 앞선 진행을 덮어쓰지 않게 한다 */
  private yields(): boolean {
    if (!this.now || !taken(this.slot, this.tab)) return false;
    this.halt('다른 창에서 하는 중', '이 캐릭터는 다른 창에서 이어서 하고 있다. 여기서 하려면 다시 연다.');
    return true;
  }

  /** 다른 기기가 이 캐릭터를 이어서 했는지 본다. 했으면 뒤처진 채로 더 하지 않게 멈춘다 */
  private async look(again = 0): Promise<void> {
    const run = this.now;
    if (!run || this.halted || !this.cloud.signed) return;
    const reached = await this.cloud.look(this.slot, { ready: () => this.pauses(run), halt: (how) => this.halt(...MOVED[how]) });
    if (!reached && again < AGAINS) setTimeout(() => this.now === run && !document.hidden && void this.look(again + 1), AGAIN);
  }
  /** 판을 멈춰도 되면 하던 것을 칸에 적고 true. 적지 못했으면 이 창에만 있는 것이 사라지지 않게 멈추지 않는다 */
  private pauses(run: Run): boolean {
    if (this.now !== run || this.halted) return false;
    // 싸움은 끊지 않는다. 끝나고 저장할 때 다시 본다
    if (this.fight.live) {
      this.stray = true;
      return false;
    }
    // 가게를 연 채로 산 것처럼 창이 닫혀야 적히는 것이 있다. 흐른 시간만 다르면 하지 않은 것과 같다
    const did = (r: Run | null): string => JSON.stringify({ ...r, seconds: 0 });
    if ((this.busy || this.unkept) && did(run) !== did(loadRun(this.slot)) && !this.save()) {
      this.stray = true;
      return false;
    }
    return !this.halted;
  }

  /** 여기서는 더 이어 갈 수 없다. 저장도 하지 않는다 */
  private halt(title: string, text: string): void {
    if (this.halted) return;
    this.halted = true;
    this.sound.music(null);
    void haltWindow(title, text);
  }

  /** 기기가 화면 자료를 거둬 가고 돌려주지 않았다. 싸움 중의 판은 저장할 수 없다 */
  private blackout(): void {
    const words = !this.now ? '다시 연다.' : this.fight.live ? '다시 열면 이 싸움을 시작하기 전으로 돌아간다.' : this.save() ? '하던 곳은 저장해 두었다.' : '이 브라우저가 저장을 막고 있어 하던 곳은 저장하지 못했다.';
    this.halt('화면이 꺼졌다', `기기가 그림을 거둬 갔다. ${words}`);
  }

  /** 뒤로 가기를 눌렀다. 나가더라도 잃는 것이 없게 저장해 둔다 */
  private warn(ms: number): void {
    if (this.now && !this.fight.live) this.save();
    snack(this.now && this.fight.live ? '한 번 더 누르면 싸움을 버리고 나간다' : '한 번 더 누르면 게임에서 나간다', ms);
  }

  private second(): void {
    if (!this.now || document.hidden) return;
    this.now.seconds += 1;
    if (!this.busy) this.walk.second();
  }

  // ───────── 설정과 설명서 ─────────

  /** 첫 화면에서 펴면 이어서 할 판이 아는 만큼 보여 준다 */
  guide(at?: string): Promise<void> {
    const saves = this.runs();
    return guideWindow({ run: this.now ?? saves[slotToResume(saves) ?? 0] ?? null, inside: this.now !== null, at });
  }

  /** 작은 지도를 누르면 지금 있는 곳의 쪽을 편다 */
  private lookMap(): Promise<void> {
    return caveOf(this.run) > 0 ? this.guide('land/cave') : this.guide('land/map');
  }

  lead(on: boolean): void {
    this.settings.lead = on;
    this.settle();
  }

  tune(): Promise<void> {
    return tuneWindow(this.settings, this.desk);
  }

  private get desk(): Desk {
    return { onChange: () => this.settle(), guide: () => void this.guide(), account: this.accounts.standing };
  }

  private menu(): void {
    this.during(async () => {
      if ((await menuWindow(this.settings, this.run, this.save(), this.desk)) !== 'title') return;
      this.save();
      this.open();
    });
  }

  /** 전투 명령판에서 켜고 끈 것을 설정에 옮긴다 */
  private apply(): void {
    this.settings.lead = this.switches.command;
    this.settings.fast = this.switches.fast;
    this.settle();
  }

  /** 바뀐 설정을 소리와 화면에 옮기고 저장한다 */
  private settle(): void {
    const s = this.settings;
    this.switches.command = s.lead;
    this.switches.fast = s.fast;
    this.shell.battle.drawTools();
    this.sound.setVolume(s);
    const calm = isCalm(s);
    this.stage.calm = calm;
    this.stage.buzz = s.buzz;
    this.stage.battle.fx.speed = s.fast ? 2 : 1;
    this.shell.cutin.calm = calm;
    this.shell.numeral.calm = calm;
    document.documentElement.classList.toggle('calm', calm);
    dress(s);
    saveSettings(s);
  }

  // ───────── 입력 ─────────

  private onKey(e: KeyboardEvent): void {
    if (e.ctrlKey || e.metaKey || e.altKey || document.querySelector('dialog[open]') || !this.now) return;
    if (this.shell.talk.open) {
      if (this.shell.talk.key(e)) e.preventDefault();
      return;
    }
    if (this.fight.live) {
      // 누른 채로 있는 키는 한 번만 받는다. 걷던 A가 자동을 켰다 껐다 하거나 Enter가 턴을 넘기지 않게 한다
      if (e.repeat ? e.key !== 'Tab' : this.shell.battle.key(e)) e.preventDefault();
      else if (keyOf(e) === 'escape' && this.shell.battle.asking) {
        // 막지 않으면 같은 Esc가 방금 연 창까지 닫으려 든다
        e.preventDefault();
        void this.tune();
      }
      return;
    }
    if (this.busy) return;
    const k = keyOf(e);
    const dir = KEY_DIR[k];
    const on = document.activeElement instanceof HTMLButtonElement ? document.activeElement : null;
    if (dir) {
      e.preventDefault();
      // 걷기 시작하면 Tab으로 고른 단추를 놓는다. 그래야 가게 앞에서 Enter가 가게를 연다
      on?.blur();
      if (!this.keys.includes(dir)) this.keys.unshift(dir);
      this.stage.field.hold(this.keys[0] ?? null);
      return;
    }
    if (e.repeat || (on && (k === 'enter' || k === ' '))) return;
    if (k === 'i') this.people('me');
    else if (k === 'k') this.people('me', 'skills');
    else if (k === 'j') this.during(() => journalWindow(this.run));
    else if (k === 'h') this.during(() => this.guide());
    else if (k === 'm') this.during(() => this.lookMap());
    else if (k === 'escape') this.menu();
    else if (k === 'enter' || k === ' ' || k === 'z') this.walk.act();
    else return;
    e.preventDefault();
  }

  private onKeyUp(e: KeyboardEvent): void {
    const dir = KEY_DIR[keyOf(e)];
    if (!dir || !this.keys.includes(dir)) return;
    this.keys = this.keys.filter((k) => k !== dir);
    if (!this.busy) this.stage.field.hold(this.keys[0] ?? null);
  }

  private releaseKeys(): void {
    this.keys = [];
    this.stage.field.hold(null);
  }
}
