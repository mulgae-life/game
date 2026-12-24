import { Sound } from '../audio/Sound';
import { carve } from '../core/deeds';
import { floorOf, leader, newRun, regionOf, type Run } from '../core/run';
import { clockOf, goalOf, onlineOf } from '../core/story';
import type { Dir } from '../core/types';
import { FEATS } from '../data/feats';
import { FLOORS } from '../data/floors';
import type { Switches } from '../ui/BattlePanel';
import { hasMouse, keyOf, onUiSound } from '../ui/dom';
import { heroWindow } from '../ui/heroWindow';
import { journalWindow } from '../ui/journalWindow';
import { characterWindow, connecting, nameWindow, slotWindow, type NewHero } from '../ui/loginWindows';
import { helpWindow, menuWindow } from '../ui/menuWindow';
import { noticeWindow } from '../ui/oldWindows';
import { heroVital } from '../ui/PartyBar';
import { Shell } from '../ui/Shell';
import { TitleScreen, type TitlePick } from '../ui/titleScreen';
import { Stage } from '../view/Stage';
import { Ending } from './Ending';
import { Fight } from './Fight';
import type { Host } from './host';
import { isCalm, loadSettings, onStill, saveSettings } from './settings';
import { clearRun, loadRuns, markRecent, recentSlot, saveRun } from './storage';
import { Story } from './Story';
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
  private loaded = 0;
  private title: TitleScreen | null = null;

  constructor(app: HTMLElement, fonts: Promise<unknown>) {
    this.sound = new Sound(this.settings);
    this.story = new Story(this);
    this.shell = new Shell({
      onHold: (dir) => !this.busy && this.stage.field.hold(dir),
      onHero: (uid) => this.during(() => heroWindow(this.run, uid, () => this.refresh())),
      onJournal: () => this.during(() => journalWindow(this.run)),
      onMenu: () => this.menu(),
      onAct: () => this.walk.act(),
      onGoal: () => this.walk.errand(),
      onSwitch: () => this.apply(),
      talk: this.story,
    });
    app.replaceChildren(this.shell.root);
    this.stage = new Stage(this.shell.stageBox, { sfx: (name, rate, volume) => this.sound.play(name, { rate, volume }), onProgress: (share) => (this.loaded = share), fonts });
    this.shell.connect(this.stage.battle, this.switches);
    this.stage.battle.plate = () => this.shell.plateCorner();
    this.fight = new Fight(this, this.switches);
    this.walk = new Walk(this);
    this.ending = new Ending(this);
    onUiSound((name) => this.sound.play(name));
    window.addEventListener('keydown', (e) => this.onKey(e));
    window.addEventListener('keyup', (e) => this.onKeyUp(e));
    window.addEventListener('blur', () => this.releaseKeys());
    document.addEventListener('visibilitychange', () => {
      if (document.hidden && !this.fight.live) this.save();
    });
    window.setInterval(() => this.second(), 1000);
    onStill(() => this.settle());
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
    this.title.open(this.shell.root, loadRuns(), recentSlot());
  }

  private async choose(p: TitlePick): Promise<void> {
    switch (p.kind) {
      case 'resume':
        return this.enter(p.slot, null);
      case 'settings':
        await menuWindow(this.settings, null, true, () => this.settle());
        return;
      case 'help':
        return helpWindow();
      case 'new':
        return this.create(Math.max(0, loadRuns().indexOf(null)));
      case 'slots': {
        const pick = await slotWindow(loadRuns());
        if (!pick) return;
        if (pick.kind === 'resume') return this.enter(pick.slot, null);
        if (pick.kind === 'new') return this.create(pick.slot);
        clearRun(pick.slot);
        this.open();
        return;
      }
    }
  }

  /** 안내 창에서 직업, 별명까지. 도중에 돌아가면 앞 창으로 간다 */
  private async create(slot: number): Promise<void> {
    if (loadRuns().every((r) => r === null) && !(await noticeWindow())) return;
    let cls: NewHero['cls'] | null = 'warrior';
    for (;;) {
      cls = await characterWindow(cls);
      if (!cls) return;
      const rest = await nameWindow(cls);
      if (rest) return this.enter(slot, { cls, ...rest });
    }
  }

  private async enter(slot: number, hero: NewHero | null): Promise<void> {
    // 접속 글이 뜬 동안 첫 화면의 단추가 또 눌리면 판이 겹쳐 펼쳐진다
    if (!this.title || this.title.root.inert) return;
    this.title.root.inert = true;
    const saved = hero ? null : (loadRuns()[slot] ?? null);
    if (!hero && !saved) throw new Error(`이어서 할 캐릭터가 없습니다: ${slot + 1}번 칸`);
    const run = saved ?? newRun(hero!.cls, (Math.random() * 0xffffffff) >>> 0, hero!.name, hero!.difficulty);
    this.sound.music(null);
    const lift = await connecting(this.shell.root, { name: leader(run).name, long: hero !== null, ready: this.stage.ready, progress: () => this.loaded, sfx: (n, rate) => this.sound.play(n, { rate }) });
    this.title.close();
    this.title = null;
    this.slot = slot;
    this.now = run;
    markRecent(slot);
    this.shell.log.clear();
    this.shell.toasts.clear();
    this.warned = false;
    this.busy = false;
    // 첫 대화 도중에 닫아도 별명부터 다시 짓지 않게 한다
    this.save();
    this.sound.preload('battle');
    this.during(async () => {
      this.walk.show();
      await lift();
      await this.walk.resume();
      if (hero) this.shell.log.add(`지도를 누르거나 ${hasMouse() ? '방향키로' : '방향판으로'} 걷는다`, 'good');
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

  /** 지도를 멈춰 두고 일을 치른 뒤 다시 움직이게 한다 */
  during(work: () => Promise<void>): void {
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
    });
  }

  refresh(): void {
    const { run, shell } = this;
    shell.party.set(run.party.map(heroVital));
    const many = FLOORS.filter((f) => f.region === floorOf(run).region).length > 1;
    shell.setPlace(run.place === 'town' ? '버들골' : `${regionOf(run).name}${many ? ` ${floorOf(run).stage + 1}층` : ''}`);
    shell.setClock(clockOf(run), onlineOf(run));
    shell.setGoal(goalOf(run));
    shell.setPurse(run.coins, run.bag.acorn);
    shell.map.draw(run);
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
    if (!this.now || saveRun(this.slot, this.now)) return true;
    if (!this.warned) this.shell.log.add('이 브라우저가 저장을 막고 있어 창을 닫으면 처음부터 해야 한다', 'bad');
    this.warned = true;
    return false;
  }

  private second(): void {
    if (!this.now || document.hidden) return;
    this.now.seconds += 1;
    if (!this.busy) this.walk.second();
  }

  // ───────── 설정 ─────────

  private menu(): void {
    this.during(async () => {
      if ((await menuWindow(this.settings, this.run, this.save(), () => this.settle())) !== 'title') return;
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
    this.sound.setVolume(s);
    const calm = isCalm(s);
    this.stage.calm = calm;
    this.stage.battle.speed = s.fast ? 2 : 1;
    this.shell.cutin.calm = calm;
    document.documentElement.classList.toggle('calm', calm);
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
    if (k === 'i') this.during(() => heroWindow(this.run, 'me', () => this.refresh()));
    else if (k === 'j') this.during(() => journalWindow(this.run));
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
