import { carve } from '../core/deeds';
import { cleared, flagged, goTown, landsHere, nextLoop, type Run } from '../core/run';
import { songOf } from '../core/story';
import { TOWN_START } from '../data/town';
import { isCalm } from '../settings';
import { creditsScreen } from '../ui/creditsScreen';
import type { Host } from './host';

interface Desk extends Host {
  /** 지금 자리를 다시 펼친다 */
  show(): void;
}

/**
 * 마지막 주인을 이긴 뒤. 첫 바퀴에는 자정을 함께 세고, 캄캄한 가운데 기다리다, 해가 뜨는 것을 본다.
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
    shell.log.add(`새해 ${run.loop + 1}일째가 밝았다`, 'gold');
    // 이튿날 아침의 이야기에 새로 생긴 곳의 소식이 이어진다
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
    if (flagged(run, 'scene:dawn')) return;
    if (!flagged(run, 'scene:eve')) {
      await shell.cover(true, 600);
      goTown(run);
      run.pos = { ...TOWN_START };
      // 이긴 순간부터 흐르던 곡이 자정까지 이어진다
      this.h.show();
      this.h.save();
      this.h.stage.field.seat();
      await shell.cover(false, 900);
      await story.play({ at: 'eve' });
    } else {
      sound.music(null);
      shell.setDark(true);
      this.h.stage.field.seat();
    }
    await story.play({ at: 'hush' });
    await story.play({ at: 'dawn' });
    await wait(400);
  }
}

const wait = (ms: number): Promise<void> => new Promise((ok) => setTimeout(ok, ms));
