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
import type { Switches } from '../ui/BattlePanel';
import { hasMouse, keyOf, onUiSound } from '../ui/dom';
import { guideWindow } from '../ui/guideWindow';
import { heroWindow } from '../ui/heroWindow';
import { journalWindow } from '../ui/journalWindow';
import { characterWindow, fetching, nameWindow, opening, slotWindow, type Loading, type NewHero } from '../ui/loginWindows';
import { menuWindow, tuneWindow, type Desk } from '../ui/menuWindow';
import { heroVital } from '../ui/PartyBar';
import { Shell } from '../ui/Shell';
import { TitleScreen, type TitlePick } from '../ui/titleScreen';
import { receiveWindow, sendWindow } from '../ui/transferWindows';
import { dress, onDensity } from '../ui/dress';
import { snack } from '../ui/snack';
import { dismissTop, haltWindow } from '../ui/window';
import { Stage } from '../view/Stage';
import { stayAwake } from './awake';
import { guardBack } from './back';
import { Ending } from './Ending';
import { Fight } from './Fight';
import type { Host } from './host';
import { canSave, claim, clearRun, hasShelved, loadRuns, markRecent, saveRun, slotToResume, taken } from './storage';
import { Story } from './Story';
import { packRun, unpackRun } from './transfer';
import { Walk } from './Walk';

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
  private readonly switches: Switches = { command: this.settings.command, fast: this.settings.fast, auto: false };
  private now: Run | null = null;
  private slot = 0;
  /** 전투나 창이 떠 있어 지도 입력을 받지 않는 동안 */
  private busy = false;
  private keys: Dir[] = [];
  /** 저장할 수 없다는 것을 이미 알렸는지 */
  private warned = false;
  private loaded: Loading = { share: 0, cut: false };
  /** 이 창의 표 */
  private readonly tab = Math.random().toString(36).slice(2);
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
      if (document.hidden && !this.fight.live) this.save();
    });
    // 다른 창이 같은 칸을 이어서 하는 순간 알아챈다
    window.addEventListener('storage', () => this.yields());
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
    this.title?.close();
    this.title = new TitleScreen(isCalm(this.settings), (p) => void this.choose(p));
    const saves = loadRuns();
    const app = inApp();
    const warn = !canSave() ? '이 창에서는 저장이 되지 않는다. 이어서 하려면 보통 창으로 연다.'
      : hasShelved() ? '전에 하던 캐릭터는 지금 판과 맞지 않아 열 수 없다. 따로 보관해 두었다.'
      : app ? `${app} 안에서 열었다. 저장이 따로 남으니 브라우저로 여는 편이 낫다.`
      : fleeting() && saves.some((s) => s !== null && s.beaten.length > 0) ? '이 기기는 7일 동안 열지 않은 저장을 지울 수 있다. 막는 법은 설정에 있다.'
      : '';
    this.title.open(this.shell.root, saves, slotToResume(saves), warn);
  }

  private async choose(p: TitlePick): Promise<void> {
    switch (p.kind) {
      case 'resume':
        return this.enter(p.slot, null);
      case 'settings': {
        const free = loadRuns().indexOf(null);
        if ((await menuWindow(this.settings, null, free >= 0, this.desk)) === 'receive') return this.receive(free);
        return;
      }
      case 'help':
        return this.guide();
      case 'new':
        return this.create(Math.max(0, loadRuns().indexOf(null)));
      case 'slots': {
        const pick = await slotWindow(loadRuns());
        if (!pick) return;
        if (pick.kind === 'resume') return this.enter(pick.slot, null);
        if (pick.kind === 'new') return this.create(pick.slot);
        if (pick.kind === 'send') {
          const run = loadRuns()[pick.slot]!;
          await sendWindow(run, await packRun(run));
          return this.choose(p);
        }
        if (pick.kind === 'receive') return this.receive(pick.slot);
        clearRun(pick.slot);
        this.open();
        return;
      }
    }
  }

  /** 다른 기기에서 하던 판을 빈 칸에 데려온다 */
  private async receive(slot: number): Promise<void> {
    if (!(await receiveWindow(unpackRun, (run) => saveRun(slot, run)))) return;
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

  private async enter(slot: number, hero: NewHero | null): Promise<void> {
    // 앞이야기가 뜬 동안 첫 화면의 단추가 또 눌리면 판이 겹쳐 펼쳐진다
    if (!this.title || this.title.root.inert) return;
    this.title.root.inert = true;
    const saved = hero ? null : (loadRuns()[slot] ?? null);
    if (!hero && !saved) throw new Error(`이어서 할 캐릭터가 없습니다: ${slot + 1}번 칸`);
    const run = saved ?? newRun(hero!.cls, (Math.random() * 0xffffffff) >>> 0, hero!.name, hero!.difficulty);
    // 저장한 뒤에 굴의 차례가 바뀌었을 수 있다. 그림을 받기 전에 맞춘다
    realign(run);
    // 그림을 받다가 다시 열어도 이름부터 다시 짓지 않게 한다
    if (hero) saveRun(slot, run);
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

  private readonly bring = (run: Run): Promise<void> => this.stage.prepare(landsHere(run), [], sittersHere(run));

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
    if (saveRun(this.slot, this.now)) return true;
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

  /** 여기서는 더 이어 갈 수 없다. 저장도 하지 않는다 */
  private halt(title: string, text: string): void {
    if (this.halted) return;
    this.halted = true;
    this.sound.music(null);
    void haltWindow(title, text);
  }

  /** 기기가 화면 자료를 거둬 가고 돌려주지 않았다. 싸움 중의 판은 저장할 수 없다 */
  private blackout(): void {
    if (this.now && !this.fight.live) this.save();
    this.halt('화면이 꺼졌다', this.fight.live ? '기기가 그림을 거둬 갔다. 다시 열면 이 싸움을 시작하기 전으로 돌아간다.' : '기기가 그림을 거둬 갔다. 하던 곳은 저장해 두었다.');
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
    const saves = loadRuns();
    return guideWindow({ run: this.now ?? saves[slotToResume(saves) ?? 0] ?? null, inside: this.now !== null, at });
  }

  /** 작은 지도를 누르면 지금 있는 곳의 쪽을 편다 */
  private lookMap(): Promise<void> {
    return caveOf(this.run) > 0 ? this.guide('land/cave') : this.guide('land/map');
  }

  tune(): Promise<void> {
    return tuneWindow(this.settings, this.desk);
  }

  private get desk(): Desk {
    return { onChange: () => this.settle(), guide: () => void this.guide() };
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
    this.settings.command = this.switches.command;
    this.settings.fast = this.switches.fast;
    this.settle();
  }

  /** 바뀐 설정을 소리와 화면에 옮기고 저장한다 */
  private settle(): void {
    const s = this.settings;
    this.switches.command = s.command;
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
