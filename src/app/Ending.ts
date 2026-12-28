import { carve } from '../core/deeds';
import { cleared, flagged, goTown, landsHere, leader, nextLoop, raiseFlag, type Run } from '../core/run';
import { songOf } from '../core/story';
import { TOWN_START } from '../data/town';
import { isCalm } from '../settings';
import { creditsScreen } from '../ui/creditsScreen';
import { againWindow, cutOffWindow, queueWindow } from '../ui/oldWindows';
import type { Host } from './host';

interface Desk extends Host {
  /** 지금 자리를 다시 펼친다 */
  show(): void;
}

/**
 * 마지막 주인을 잡은 뒤. 첫 바퀴에는 자정을 함께 세고, 끊긴 연결을 다시 잇고, 아침을 맞는다.
 * 본 장면은 깃발로 남으므로 도중에 창을 닫아도 그다음부터 이어진다.
 */
export class Ending {
  constructor(private readonly h: Desk) {}

  async run(): Promise<void> {
    const { run, shell } = this.h;
    if (!cleared(run)) throw new Error('아직 끝나지 않은 이야기입니다');
    if (run.loop === 0) await this.midnight(run);
    // 올라가는 글에 오늘 밤의 기록까지 싣는다
    carve(run);
    this.h.save();
    await this.credits(false);
    nextLoop(run);
    this.h.save();
    await shell.cover(true, 300);
    shell.setDark(false);
    shell.setLast(false);
    // 마을에 선 길동무의 그림까지 받아 둔다
    await this.h.prepare(landsHere(run));
    this.h.show();
    await shell.cover(false, 600);
    shell.log.add(`${leader(run).name}의 ${run.loop + 1}일째가 시작됐다`, 'gold');
    // 다음 날 아침의 이야기에 새로 생긴 곳의 소식이 이어진다
    while (await this.h.story.play({ at: 'town' }));
  }

  /** 비석에서 만든 이야기를 다시 본다 */
  async replay(): Promise<void> {
    await this.credits(true);
    this.h.sound.music(songOf(this.h.run));
  }

  private async credits(again: boolean): Promise<void> {
    const { run, shell, sound, settings, stage } = this.h;
    sound.music('ending');
    await creditsScreen(shell.root, run, { calm: isCalm(settings), sfx: (n) => sound.play(n), covered: (on) => stage.show(on ? 'none' : 'field'), again });
  }

  private async midnight(run: Run): Promise<void> {
    const { shell, sound, story } = this.h;
    shell.setLast(true);
    if (!flagged(run, 'scene:ending')) {
      await shell.cover(true, 600);
      goTown(run);
      run.pos = { ...TOWN_START };
      // 이긴 순간부터 흐르던 곡이 자정까지 이어진다
      this.h.show();
      this.h.save();
      await shell.cover(false, 900);
      await story.play({ at: 'ending' });
    } else {
      sound.music(null);
      shell.setDark(true);
    }
    if (!flagged(run, 'scene:silence')) {
      await wait(1400);
      sound.jingle('notice');
      await cutOffWindow();
      await story.play({ at: 'silence' });
    }
    if (!flagged(run, 'reconnected')) {
      await againWindow();
      sound.play('login');
      await queueWindow(isCalm(this.h.settings), (n) => sound.play(n));
      raiseFlag(run, 'reconnected');
      this.h.save();
    }
    if (!flagged(run, 'scene:morning')) {
      goTown(run);
      this.h.show();
      // 새로 그린 지도도 장면이 밝힐 때까지는 어둡게 둔다
      await shell.cover(true, 0);
      sound.play('login');
      await story.play({ at: 'morning' });
      await wait(400);
    }
  }
}

const wait = (ms: number): Promise<void> => new Promise((ok) => setTimeout(ok, ms));
