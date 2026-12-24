import { chooseOrder } from '../core/ai';
import { canAct, has, living, resolveRound } from '../core/battle';
import type { MobGroup } from '../core/field';
import { cleared, closeBattle, enter, floorOf, joinMate, newRun, nextLoop, openBattle, openChest, passFloor, restAtInn, revive, type Run, type Spoils } from '../core/run';
import type { Battle, BattleEvent, Dir, Order, StatusId, Unit } from '../core/types';
import { FLOORS } from '../data/floors';
import { JOIN_LINES, WIN_LINES } from '../data/lines';
import { MOB_SKILLS, SKILLS } from '../data/skills';
import type { Switches } from '../ui/BattlePanel';
import { hasMouse, keyOf } from '../ui/dom';
import { gearWindow } from '../ui/gearWindow';
import { heroWindow } from '../ui/heroWindow';
import { innWindow } from '../ui/innWindow';
import { menuWindow } from '../ui/menuWindow';
import { heroVital, unitVital } from '../ui/PartyBar';
import { Shell } from '../ui/Shell';
import { endingWindow, fallWindow, mateWindow, shrineWindow } from '../ui/storyWindows';
import { titleScreen } from '../ui/titleScreen';
import { josa, subject } from '../ui/words';
import type { Stage } from '../view/Stage';
import { loadRun, loadSwitches, saveRun, saveSwitches } from './storage';

const KEY_DIR: Record<string, Dir> = { arrowup: 'up', w: 'up', arrowdown: 'down', s: 'down', arrowleft: 'left', a: 'left', arrowright: 'right', d: 'right' };
const SAVE_EVERY = 12;
const anyOf = <T>(list: T[]): T => list[Math.floor(Math.random() * list.length)]!;

/** 화면과 규칙을 잇는 흐름. 사냥터에서 전투, 주막, 다음 사냥터로 넘어간다 */
export class Game {
  private run: Run | null = null;
  private readonly switches: Switches = { ...loadSwitches(), auto: false };
  /** 전투나 창이 떠 있어 사냥터 입력을 받지 않는 동안 */
  private occupied = false;
  private inBattle = false;
  private keys: Dir[] = [];
  private warned = false;
  private taught = false;

  constructor(
    private readonly shell: Shell,
    private readonly stage: Stage,
  ) {
    shell.connect(stage.battle, this.switches);
    window.addEventListener('keydown', (e) => this.onKey(e));
    window.addEventListener('keyup', (e) => this.onKeyUp(e));
    window.addEventListener('blur', () => this.releaseKeys());
    document.addEventListener('visibilitychange', () => {
      if (document.hidden && !this.inBattle) this.save();
    });
    this.applySpeed();
  }

  async title(): Promise<void> {
    this.occupied = true;
    this.shell.setMode('title');
    this.stage.show('none');
    const saved = loadRun();
    const start = await titleScreen(this.shell.root, saved);
    const resumed = start.kind === 'resume' && saved !== null;
    this.run = resumed ? saved : newRun(start.kind === 'new' ? start.cls : 'warrior', (Math.random() * 0xffffffff) >>> 0);
    this.taught = resumed;
    this.occupied = false;
    // 지난 사냥의 기록과 섞이지 않게 비운다. 저장할 수 없다는 경고도 다시 보여 준다
    this.shell.log.clear();
    this.warned = false;
    this.openField();
    if (resumed) {
      this.shell.log.add('하던 사냥을 이어서 한다');
      this.during(() => this.wrapUp());
    } else {
      this.shell.log.add(`지도를 누르거나 ${hasMouse() ? '방향키로' : '방향판으로'} 걷는다`);
      this.shell.log.add('몹에게 부딪히면 싸운다. 근처에 같이 갈 사람이 있다', 'good');
    }
  }

  // ───────── 사냥터 ─────────

  private get on(): Run {
    if (!this.run) throw new Error('시작하지 않은 게임입니다');
    return this.run;
  }

  private openField(): void {
    const run = this.on;
    this.shell.setMode('field');
    this.stage.show('field');
    this.stage.field.show(run, {
      onStep: () => {
        this.refresh();
        if (run.steps % SAVE_EVERY === 0) this.save();
      },
      onTick: () => this.shell.map.draw(run),
      onTouch: (g, ambush) => this.during(() => this.fight(g, ambush)),
      onMate: () => this.during(() => this.meet()),
      onExit: () => this.during(() => this.leave()),
      onChest: (i) => this.during(() => this.chest(i)),
      onShrine: () => this.during(() => this.shrine()),
    });
    this.refresh();
    this.save();
  }

  /** 사냥터를 멈춰 두고 일을 치른 뒤 다시 움직이게 한다 */
  private during(work: () => Promise<void>): void {
    if (this.occupied) return;
    this.occupied = true;
    this.releaseKeys();
    this.stage.field.freeze(true);
    void work().then(() => {
      // 처음 화면으로 나갔으면 풀어 줄 사냥터가 없다
      if (!this.run) return;
      this.occupied = false;
      this.stage.field.sync();
      this.stage.field.freeze(false);
      this.refresh();
      this.save();
    });
  }

  private refresh(): void {
    const run = this.on;
    this.shell.party.set(run.party.map(heroVital));
    this.shell.setPlace(run.loop > 0 ? `${floorOf(run).name} ${run.loop + 1}바퀴` : floorOf(run).name);
    this.shell.setPurse(run.coins, run.bag.acorn);
    this.shell.map.draw(run);
  }

  /** 저장했는지를 돌려준다. 저장할 수 없으면 한 번만 알린다 */
  private save(): boolean {
    if (!this.run || saveRun(this.run)) return true;
    if (!this.warned) this.shell.log.add('이 브라우저가 저장을 막고 있어 창을 닫으면 처음부터 해야 한다', 'bad');
    this.warned = true;
    return false;
  }

  private async meet(): Promise<void> {
    const h = joinMate(this.on);
    if (!h) return;
    const line = anyOf(JOIN_LINES[h.cls]);
    await mateWindow(h, line);
    this.shell.log.add(`${josa(h.name, '이', '가')} 함께 간다`, 'gold');
  }

  private async chest(i: number): Promise<void> {
    const got = openChest(this.on, i);
    if (!got) return;
    this.stage.field.sync();
    this.tell('상자를 열었다', got);
    await gearWindow(this.on);
  }

  private tell(what: string, got: Spoils): void {
    const parts = [got.coins && `돈 ${got.coins}전`, got.acorn && `도토리 ${got.acorn}개`, got.meat && `고기 ${got.meat}개`, got.wine && `동동주 ${got.wine}병`].filter(Boolean);
    this.shell.log.add(parts.length > 0 ? `${what}. ${parts.join(', ')}` : what, 'gold');
    this.refresh();
  }

  /** 남은 전리품을 처리하고, 구미호를 잡았으면 엔딩으로 넘어간다. 그 사이에 창이 닫혔으면 이어하기가 다시 부른다 */
  private async wrapUp(): Promise<void> {
    await gearWindow(this.on);
    if (cleared(this.on)) await this.ending();
  }

  private async shrine(): Promise<void> {
    restAtInn(this.on);
    this.refresh();
    if ((await shrineWindow()) === 'inn') await this.inn();
  }

  private async leave(): Promise<void> {
    passFloor(this.on);
    await this.inn();
  }

  private async inn(): Promise<void> {
    const run = this.on;
    restAtInn(run);
    this.refresh();
    const depth = await innWindow(run);
    enter(run, depth);
    this.openField();
    this.shell.log.add(`${josa(FLOORS[depth]!.name, '으로', '로')} 들어섰다`);
    if (depth === FLOORS.length - 1) this.shell.log.add('안쪽에서 푸른 불빛이 새어 나온다', 'bad');
  }

  // ───────── 전투 ─────────

  private async fight(g: MobGroup, ambush: boolean): Promise<void> {
    const run = this.on;
    const { battle: panel, log } = this.shell;
    const scene = this.stage.battle;
    const b = openBattle(run, g, ambush);
    this.shell.setMode('battle');
    this.stage.show('battle');
    this.showVitals(b);
    log.add(b.boss ? '구미호가 천천히 돌아본다' : `${foeNames(b)} 앞을 막는다`, b.boss ? 'bad' : 'plain');
    if (ambush) log.add('뒤를 잡았다! 적은 첫 턴에 움직이지 못한다', 'good');
    if (!this.taught) {
      panel.teach('적을 눌러 때린다. 기술은 골라서 한 번 더 누른다');
      this.taught = true;
    }
    await scene.open(b);
    // 걷던 키가 전투 단축키로 먹히지 않게 전투가 열린 뒤부터 받는다
    this.inBattle = true;
    while (!b.over) {
      this.shell.setPlace(`${b.round}턴`);
      scene.plate = this.shell.plateCorner();
      const orders = await this.collect(b);
      const events = resolveRound(b, orders);
      panel.watch();
      await scene.play(events, {
        onEvent: (e) => this.onEvent(b, e),
        onBanner: (text, sub) => this.shell.showBanner(text, sub, this.switches.fast ? 700 : 1100),
      });
      scene.refreshIntents();
      this.showVitals(b);
    }
    await this.settle(b, g);
  }

  private async settle(b: Battle, g: MobGroup): Promise<void> {
    const run = this.on;
    const { log } = this.shell;
    const got = closeBattle(run, b, g);
    const lost = b.over === 'lose' ? revive(run) : 0;
    this.inBattle = false;
    if (b.over === 'win' && run.party.length > 1) {
      const talker = anyOf(run.party.slice(1));
      log.add(`${talker.name}: ${anyOf(WIN_LINES[talker.cls])}`, 'chat');
    }
    this.shell.setMode('field');
    this.stage.show('field');
    this.stage.field.sync();
    this.refresh();
    this.save();
    if (b.over === 'lose') await fallWindow(lost);
    if (got) this.tell('이겼다', got);
    await this.wrapUp();
  }

  private async ending(): Promise<void> {
    const run = this.on;
    if ((await endingWindow(run)) === 'loop') {
      nextLoop(run);
      this.openField();
      this.shell.log.add('몹들이 전보다 사나워졌다', 'bad');
      return;
    }
    this.save();
    this.run = null;
    void this.title();
  }

  /** 이번 턴의 명령을 모은다. 직접 고르지 않는 사람은 스스로 정한다 */
  private async collect(b: Battle): Promise<Record<string, Order>> {
    const orders: Record<string, Order> = {};
    const able = living(b, 'ally').filter((u) => canAct(u) && !has(u, 'charm'));
    // 고르는 도중에 지휘를 켜고 끌 수 있어 매번 다시 센다
    const mine = (): number => (this.switches.command ? able.length : Math.min(1, able.length));
    for (let i = 0; i < mine() && !this.switches.auto; ) {
      const u = able[i]!;
      const a = await this.shell.battle.ask(b, u, i > 0);
      if (a.kind === 'auto') break;
      if (a.kind === 'undo') i -= 1;
      else {
        orders[u.uid] = a.order;
        i += 1;
      }
    }
    for (const u of living(b, 'ally')) {
      if (this.switches.auto || !orders[u.uid]) orders[u.uid] = able.includes(u) ? chooseOrder(b, u) : { stance: 'normal', cmd: { kind: 'rest' } };
    }
    return orders;
  }

  private showVitals(b: Battle): void {
    this.shell.party.set(b.units.filter((u) => u.side === 'ally').map(unitVital));
  }

  /** 재생 중인 사건을 파티 상태와 기록에 옮긴다 */
  private onEvent(b: Battle, e: BattleEvent): void {
    const { party, log } = this.shell;
    const name = (uid: string): string => b.units.find((u) => u.uid === uid)?.name ?? '';
    switch (e.t) {
      case 'damage':
      case 'heal':
        party.patch(e.uid, { hp: e.hp });
        return;
      case 'mp':
        party.patch(e.uid, { mp: e.mp });
        return;
      case 'exp':
        party.patch(e.uid, { exp: e.exp });
        return;
      case 'level':
        party.patch(e.uid, { level: e.level, hp: e.hp, maxHp: e.maxHp, mp: e.mp, maxMp: e.maxMp });
        return;
      case 'status': {
        const rest = party.status(e.uid).filter((s: StatusId) => s !== e.status);
        party.patch(e.uid, { status: e.on ? [...rest, e.status] : rest });
        return;
      }
      case 'skill':
        log.add(`${name(e.uid)}, ${SKILLS[e.skill].name}`);
        return;
      case 'mobskill':
        log.add(`${name(e.uid)}, ${MOB_SKILLS[e.skill].name}`);
        return;
      case 'down':
        party.patch(e.uid, { hp: 0, status: [] });
        log.add(`${subject(name(e.uid))} 쓰러졌다`, b.units.find((u) => u.uid === e.uid)?.side === 'ally' ? 'bad' : 'plain');
        return;
      case 'say':
        log.add(`${name(e.uid)}: ${e.text}`, 'chat');
        return;
      case 'log':
        log.add(e.text, e.tone);
        return;
      default:
        return;
    }
  }

  // ───────── 입력 ─────────

  onHold(dir: Dir | null): void {
    if (!this.occupied) this.stage.field.hold(dir);
  }

  onHero(uid: string): void {
    if (this.run) this.during(() => heroWindow(this.on, uid, () => this.refresh()));
  }

  onMenu(): void {
    if (!this.run) return;
    this.during(async () => {
      if ((await menuWindow(this.save())) !== 'restart') return;
      this.run = null;
      void this.title();
    });
  }

  onSwitch(): void {
    this.applySpeed();
    saveSwitches(this.switches);
  }

  private applySpeed(): void {
    this.stage.battle.speed = this.switches.fast ? 2 : 1;
  }

  private onKey(e: KeyboardEvent): void {
    if (e.ctrlKey || e.metaKey || e.altKey || document.querySelector('dialog[open]')) return;
    if (this.inBattle) {
      // 누른 채로 있는 키는 한 번만 받는다. 걷던 A가 자동을 켰다 껐다 하거나 Enter가 턴을 넘기지 않게 한다
      if (e.repeat ? e.key !== 'Tab' : this.shell.battle.key(e)) e.preventDefault();
      return;
    }
    const dir = KEY_DIR[keyOf(e)];
    if (!dir || this.occupied || !this.run) return;
    e.preventDefault();
    if (!this.keys.includes(dir)) this.keys.unshift(dir);
    this.stage.field.hold(this.keys[0] ?? null);
  }

  private onKeyUp(e: KeyboardEvent): void {
    const dir = KEY_DIR[keyOf(e)];
    if (!dir || !this.keys.includes(dir)) return;
    this.keys = this.keys.filter((k) => k !== dir);
    if (!this.occupied) this.stage.field.hold(this.keys[0] ?? null);
  }

  private releaseKeys(): void {
    this.keys = [];
    this.stage.field.hold(null);
  }
}

function foeNames(b: Battle): string {
  const count = new Map<string, number>();
  for (const u of b.units as Unit[]) if (u.side === 'enemy') count.set(u.name, (count.get(u.name) ?? 0) + 1);
  const names = [...count].map(([n, c]) => (c > 1 ? `${n} ${c}마리` : n));
  const all = names.join(', ');
  return josa(all, '이', '가');
}
