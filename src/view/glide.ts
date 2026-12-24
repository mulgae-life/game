import type Phaser from 'phaser';

type Glide = Phaser.Types.Tweens.TweenBuilderConfig & { duration: number; delay?: number };

/** 움직임을 시작하고 끝날 때까지 기다린다. 다른 움직임이 도중에 끊어도 기다리던 쪽은 제때 풀려난다 */
export function glide(scene: Phaser.Scene, o: Glide): Promise<void> {
  return new Promise((ok) => {
    scene.tweens.add({ ...o, onComplete: () => ok() });
    scene.time.delayedCall((o.delay ?? 0) + o.duration * (o.yoyo ? 2 : 1) + 400, ok);
  });
}
