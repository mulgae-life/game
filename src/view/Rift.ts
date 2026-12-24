import type Phaser from 'phaser';
import { hash } from './ground';

const CELL = 8;
/** 가운데에서 좌우로, 위로 벌어진 정도(칸) */
const WIDE = 17;
const HIGH = 12;
const GLOW = [0x60ccd8, 0xc83c8c, 0xf0e8d8, 0x687090];

interface Hole {
  x: number;
  y: number;
  /** 열리는 차례. 0이 먼저다 */
  turn: number;
  edge: number;
}

/** 북쪽 하늘에 열린 하늘문. 풍경이 네모난 칸으로 떨어져 나가고 그 자리가 깜박인다 */
export class Rift {
  private readonly holes: Hole[] = [];
  private time = 0;

  /** open은 열린 정도(0~1) */
  constructor(
    private readonly g: Phaser.GameObjects.Graphics,
    x: number,
    y: number,
    private open: number,
  ) {
    for (let j = 0; j < HIGH; j++) for (let i = -WIDE; i <= WIDE; i++) {
      // 가운데에서 둥글게 번지고, 가장자리로 갈수록 듬성듬성 떨어져 나간다
      const far = Math.hypot(i / WIDE, j / HIGH);
      if (far > 1 || hash(i * 7 + 3, j * 13 + 5) < (far - 0.45) * 1.7) continue;
      this.holes.push({ x: x + i * CELL, y: y - j * CELL, turn: far * 0.85 + hash(i, j) * 0.15, edge: GLOW[Math.floor(hash(j, i) * GLOW.length)]! });
    }
  }

  widen(open: number): void {
    this.open = open;
  }

  update(delta: number): void {
    this.time += delta / 1000;
    this.g.clear();
    for (const h of this.holes) {
      if (h.turn > this.open) continue;
      const beat = 0.5 + 0.5 * Math.sin(this.time * 2.2 + h.turn * 40);
      this.g.fillStyle(0x100c1a, 0.92).fillRect(h.x, h.y, CELL, CELL);
      // 막 떨어져 나간 칸은 환하게 빛난다
      const fresh = this.open < 1 && this.open - h.turn < 0.1;
      if (fresh || beat > 0.86) this.g.fillStyle(h.edge, fresh ? 1 : 0.8).fillRect(h.x + 1, h.y + 1, CELL - 2, CELL - 2);
      else if (h.turn * 97 % 1 < 0.12) this.g.fillStyle(h.edge, 0.35 + beat * 0.4).fillRect(h.x + 3, h.y + 3, 2, 2);
    }
  }
}
