import { leader, raiseFlag } from '../core/run';
import { clockOf, markSeen, sceneFor, type Moment } from '../core/story';
import type { Emote, Speaker } from '../data/story/step';
import type { TalkStage } from '../ui/Talk';
import type { Host } from './host';
import { isCalm } from './settings';

/** 이야기 장면을 튼다. 대화 상자가 부탁하는 연출을 지금 보이는 화면(지도나 전투)에 전한다 */
export class Story implements TalkStage {
  constructor(private readonly h: Host) {}

  /** 이 순간에 처음 보는 장면이 있으면 끝까지 보여 주고 true */
  async play(m: Moment): Promise<boolean> {
    const { run, shell } = this.h;
    const scene = sceneFor(run, m);
    if (!scene) return false;
    if (scene.steps.length > 0) await shell.talk.play(scene.steps, leader(run), (f) => raiseFlag(run, f));
    markSeen(run, scene);
    this.h.save();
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

  online(n: number): void {
    this.h.shell.setClock(clockOf(this.h.run), n);
    this.h.sound.play('login', { volume: 0.7 });
  }

  dark(on: boolean): void {
    this.h.shell.setDark(on);
  }

  async show(what: string): Promise<void> {
    if (what === 'dragon') await this.h.stage.field.rise();
    else if (what === 'small') await this.h.stage.field.shrink();
    else if (what === 'zero') await this.h.shell.boss.dropZero(isCalm(this.h.settings));
    else throw new Error(`없는 연출입니다: ${what}`);
  }

  talking(on: boolean): void {
    this.h.shell.root.classList.toggle('talking', on);
    this.h.stage.field.lift(on ? this.h.shell.talkCover() : 0);
  }

  speaker(who: Speaker | null): void {
    if (this.fighting) this.h.stage.battle.hop(who);
    else this.h.stage.field.hop(who);
  }
}
