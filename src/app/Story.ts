import { flagged, folkOf, leader, raiseFlag, returned } from '../core/run';
import { clockOf, markSeen, onlineOf, sceneFor, stayer, type Moment } from '../core/story';
import type { Rank } from '../core/types';
import { MOBS } from '../data/mobs';
import { guestOf } from '../data/story/guests';
import { noteOf, NOTE_LOOK } from '../data/story/notes';
import type { Choice, Emote, Show, Speaker } from '../data/story/step';
import { isCalm } from '../settings';
import type { TalkStage } from '../ui/Talk';
import { digits } from '../ui/words';
import { countdown } from './countdown';
import type { Host } from './host';

/** 서버의 역대 최고 접속자 수 */
const RECORD = 1204;
/** 마지막 싸움에 이름이 불려 오는 사람들과 주인들. 답장하지 않았어도 온다 */
const CALLED = ['reaper', 'f1', 'r2', 'son', 'dad', 'tusk', 'ratlord', 'gumiho', 'dokkaebi'];

const wait = (ms: number): Promise<void> => new Promise((ok) => setTimeout(ok, ms));
const nameOf = (who: string): string => guestOf(who)?.name ?? (who in NOTE_LOOK ? noteOf(who).who : MOBS[who as keyof typeof MOBS].name);

/** 이야기 장면을 튼다. 대화 상자가 부탁하는 연출을 지금 보이는 화면(지도나 전투)에 전한다 */
export class Story implements TalkStage {
  /** 마지막으로 보여 준 접속자 수 */
  private heads = 0;

  constructor(private readonly h: Host) {}

  /** 이 순간에 처음 보는 장면이 있으면 끝까지 보여 주고 true */
  async play(m: Moment): Promise<boolean> {
    const { run, shell } = this.h;
    const scene = sceneFor(run, m);
    if (!scene) return false;
    // 보다가 닫으면 처음부터 다시 묻는다. 먼저 고른 답이 남지 않게 끝까지 본 뒤에 적는다
    const picked: string[] = [];
    if (scene.steps.length > 0) await shell.talk.play(scene.steps, leader(run), (f) => picked.push(f));
    picked.forEach((f) => raiseFlag(run, f));
    // 다 이긴 뒤에는 돌아갈 싸움판이 없다
    const midway = this.fighting && this.h.stage.battle.battle.over === null;
    if (midway) await this.watch(false);
    markSeen(run, scene);
    // 싸우다 닫으면 싸움을 처음부터 다시 하므로 장면도 다시 나와야 한다. 다 고친 뒤부터는 거기서 잇는다
    if (!midway || scene.id === 'void-go') this.h.save();
    return true;
  }

  private get fighting(): boolean {
    return this.h.shell.mode === 'battle';
  }

  sfx(name: string, rate = 1): void {
    this.h.sound.play(name, { rate });
  }

  music(name: string | null): void {
    this.h.sound.music(name);
  }

  jingle(name: string): void {
    this.h.sound.jingle(name);
  }

  emote(who: Speaker, kind: Emote): void {
    if (this.fighting) this.h.stage.battle.emote(who, kind);
    else this.h.stage.field.emote(who, kind);
  }

  shake(): void {
    if (this.fighting) this.h.stage.battle.quake();
    else this.h.stage.field.shake(500, 0.008);
  }

  flash(): void {
    if (this.fighting) this.h.stage.battle.burst();
    else this.h.stage.field.flash(420);
  }

  /** 와 준 사람들 쪽을 올려다보거나 싸움판으로 돌아온다. 그동안 주인의 체력과 기세는 비켜 둔다 */
  async watch(on: boolean, ms = 700): Promise<void> {
    const { shell, stage } = this.h;
    shell.root.classList.toggle('watching', on);
    await stage.battle.watch(on, shell.talkRoom(), ms);
  }

  async online(n: number, quick: boolean): Promise<void> {
    const { run, shell, sound, stage } = this.h;
    const from = this.heads < n ? Math.max(this.heads, onlineOf(run)) : onlineOf(run);
    this.heads = n;
    shell.setClock(clockOf(run), n);
    shell.log.add(`현재 접속자 ${digits(n)}명`, 'gold');
    // 싸우는 동안에는 시계 줄이 숨어 있어 한가운데에 크게 세어 올린다
    if (!this.fighting) return;
    // 부르는 장면을 지난 싸움에서 이미 보았으면 이번에는 아무도 서 있지 않다
    if (n >= RECORD) this.enlist();
    stage.battle.gather(n >= RECORD ? 3 : n >= 980 ? 2 : 1, quick);
    if (quick) return;
    await this.watch(true);
    shell.cheers.clear();
    sound.play('login', { volume: 0.7 });
    if (n >= RECORD) stage.battle.cheer();
    await shell.numeral.climb(Math.min(from, n), n, n >= RECORD ? '버들 서버 역대 최고 기록' : '', n >= RECORD ? 1700 : 800);
  }

  async arrive(who: string, quick: boolean): Promise<void> {
    if (!this.fighting) return;
    if (!quick) {
      await this.watch(true);
      this.h.sound.play(who in MOBS || who === 'dragon' ? 'smoke' : 'login');
    }
    await this.h.stage.battle.arrive(who, who === 'dragon' ? '' : nameOf(who), quick);
  }

  /** 답장을 받은 사람들이 한꺼번에 접속한다 */
  private async flock(quick: boolean): Promise<void> {
    const { run, shell, sound, stage } = this.h;
    for (const id of returned(run).filter((x) => !CALLED.includes(x) && NOTE_LOOK[x] !== 'gm')) {
      await stage.battle.arrive(id, '', true);
      if (quick) continue;
      shell.cheers.add(`${nameOf(id)} 님이 접속했습니다.`);
      sound.play('login', { volume: 0.5, rate: 1.1 });
      await wait(150);
    }
  }

  /** 마을에서 따라나선 사람은 마지막 싸움이 열릴 때부터 뒤에 서 있다 */
  follow(): void {
    const id = stayer(this.h.run);
    if (id) void this.h.stage.battle.arrive(id, '', true);
  }

  /** 이미 다 모인 뒤에 다시 싸울 때. 처음부터 뒤에 서 있고, 그 모습을 먼저 비춘다 */
  muster(): void {
    this.enlist();
    this.h.stage.battle.gather(3, true);
    void this.watch(true, 0);
  }

  /** 와 줄 사람을 빠짐없이 세운다. 이미 선 사람은 그대로 둔다 */
  private enlist(): void {
    const { run, stage } = this.h;
    const here = run.loop > 0 ? folkOf(run).flatMap((f) => (f.kind === 'user' && NOTE_LOOK[f.id] !== 'gm' ? [f.id] : [])) : returned(run).filter((id) => NOTE_LOOK[id] !== 'gm');
    for (const id of [...CALLED, flagged(run, 'dragon') ? 'dragon' : 'imugi', ...here]) void stage.battle.arrive(id, '', true);
  }

  async cheer(lines: { name: string; text: string }[], quick: boolean): Promise<void> {
    const { shell, sound } = this.h;
    for (const l of lines) {
      shell.cheers.add(l.text, l.name);
      shell.log.add(`${l.name}: ${l.text}`, 'chat');
      if (quick) continue;
      sound.play('chat');
      await wait(950);
    }
    if (!quick) await wait(800);
  }

  dark(on: boolean): void {
    this.h.shell.setDark(on);
  }

  async show(what: Show, quick: boolean): Promise<void> {
    const { shell, stage, sound, settings } = this.h;
    switch (what) {
      case 'dragon':
        return stage.field.rise();
      case 'fly':
        return stage.field.fly();
      case 'small':
        return stage.field.shrink();
      case 'crowd':
        return this.flock(quick);
      case 'joy':
        if (quick) return;
        await this.watch(true, 900);
        sound.jingle('win');
        stage.battle.burst();
        stage.battle.cheer(14);
        return wait(700);
      case 'sweep':
        return quick ? undefined : stage.field.sweep();
      case 'sky':
        return stage.field.tear();
      case 'count':
        return countdown(this.h, quick);
      case 'zero':
        await this.watch(false);
        return shell.boss.dropZero(isCalm(settings), stage.battle.headOf('bulgasari'), (beat) => {
          sound.play(beat === 'loose' ? 'glitch' : 'orb_break');
          if (beat === 'loose') return;
          sound.play('iron');
          stage.battle.quake();
          stage.battle.burst();
        });
    }
  }

  talking(on: boolean): void {
    const { root, talk } = this.h.shell;
    root.classList.toggle('talking', on);
    this.covered = 0;
    this.cover(on);
    if (on) this.gauge.observe(talk.root);
    else this.gauge.disconnect();
  }

  bare(on: boolean): void {
    this.cover(!on);
  }

  /** 이번 대화에서 상자가 가장 높았을 때 덮은 높이 */
  private covered = 0;
  /** 상자가 지도를 덮고 있는지. 연출이 나오는 동안에는 비운다 */
  private covering = false;
  /** 상자의 높이는 말의 길이와 고를 답, 화면을 돌리는 것에 따라 달라진다 */
  private readonly gauge = new ResizeObserver(() => {
    if (this.covering) this.cover(true);
  });

  /** 대화 상자가 지도를 덮은 만큼 지도와 외치는 말을 올린다. 줄마다 높이가 달라도 지도가 오르내리지 않게, 올리기만 한다 */
  private cover(on: boolean): void {
    const { shell, stage } = this.h;
    this.covering = on;
    if (on) this.covered = Math.max(this.covered, shell.talkCover());
    const px = on ? this.covered : 0;
    shell.root.style.setProperty('--cover', `${px}px`);
    stage.field.lift(px);
    if (on && this.fighting) stage.battle.shade(px);
  }

  /** 고른 말이 내 머리 위에 뜬다 */
  reply({ text, gesture }: Choice): void {
    const { field, battle } = this.h.stage;
    if (gesture) (this.fighting ? battle : field).hop('me');
    else (this.fighting ? battle : field).shoutOut('me', text, 1300);
  }

  rankOf(who: Speaker): Rank {
    return this.h.run.party.find((x) => x.cls === who)?.rank ?? 0;
  }

  speaker(who: Speaker | null): void {
    if (who) this.cover(true);
    if (this.fighting) this.h.stage.battle.hop(who);
    else this.h.stage.field.hop(who);
  }
}
