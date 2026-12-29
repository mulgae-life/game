import type Phaser from 'phaser';
import type { DenId, RegionId, StoryRegion } from '../core/types';
import { denOf } from '../data/dens';
import { isDen } from '../data/floors';

/** 떠다니는 것 하나. 자리는 화면에서 잰 도트 */
interface Mote {
  x: number;
  y: number;
  vx: number;
  vy: number;
  size: number;
  color: number;
  /** 깜박이는 때가 서로 다르게 한다 */
  phase: number;
}

interface Kind {
  count: number;
  colors: number[];
  size: [number, number];
  vx: [number, number];
  vy: [number, number];
  /** 좌우로 흔들리는 폭 */
  sway: number;
  /** 밝아졌다 어두워지는 빠르기. 0이면 늘 보인다 */
  blink: number;
  alpha: number;
  /** 네모 대신 그리는 모양. 빗줄기는 길게, 안개는 납작하게 */
  streak?: 'rain' | 'mist';
}

const POLLEN: Kind = { count: 16, colors: [0xf0e8d8, 0xf0d870], size: [1, 2], vx: [4, 12], vy: [-3, 5], sway: 6, blink: 0.4, alpha: 0.85 };
const DUST: Kind = { count: 14, colors: [0x806858, 0xa08868], size: [1, 1], vx: [-2, 2], vy: [6, 16], sway: 2, blink: 0, alpha: 0.6 };
const FIREFLY: Kind = { count: 14, colors: [0xf0d870, 0xb8d860], size: [2, 2], vx: [-7, 7], vy: [-6, 4], sway: 10, blink: 1.5, alpha: 0.95 };

const KINDS: Record<StoryRegion | 'day' | 'night', Kind> = {
  day: POLLEN,
  night: FIREFLY,
  meadow: POLLEN,
  ratden: DUST,
  foxden: { count: 12, colors: [0x60ccd8, 0x98d0b8], size: [1, 2], vx: [-4, 4], vy: [-12, -4], sway: 8, blink: 1.1, alpha: 0.9 },
  goblin: { ...FIREFLY, colors: [0x60ccd8, 0xf0d870, 0xe87848] },
  haunt: { count: 18, colors: [0x98a0b8, 0x687090], size: [2, 5], vx: [3, 10], vy: [-1, 1], sway: 3, blink: 0.5, alpha: 0.45, streak: 'mist' },
  lake: { count: 40, colors: [0x6888a8, 0x98b8c8], size: [1, 1], vx: [-18, -12], vy: [90, 130], sway: 0, blink: 0, alpha: 0.6, streak: 'rain' },
  void: { count: 22, colors: [0xf0e8d8, 0x60ccd8, 0xc83c8c, 0x687090], size: [2, 4], vx: [0, 0], vy: [-26, -8], sway: 0, blink: 2.4, alpha: 0.9 },
};

/** 곁 사냥터에만 떠다니는 것 */
const DENS: Partial<Record<DenId, Kind>> = {
  beehill: { ...POLLEN, count: 26, colors: [0xf0d870, 0xf0b048, 0xf0e8d8], vy: [-6, 3] },
  frogpond: { count: 12, colors: [0xd8f0e8, 0x98d0b8], size: [1, 2], vx: [-3, 3], vy: [-10, -3], sway: 5, blink: 0.9, alpha: 0.8 },
  ricefield: { ...POLLEN, count: 18, colors: [0xe0b858, 0xf0d870], vx: [8, 18], vy: [2, 8] },
  // 억새 씨, 꽃잎, 이슬, 낙엽, 빛나는 꽃가루, 구름, 반딧불이
  wolfden: { count: 18, colors: [0xd8d8d0, 0xa8a8a0], size: [1, 1], vx: [14, 26], vy: [-3, 4], sway: 4, blink: 0, alpha: 0.7 },
  deerwood: { count: 18, colors: [0xf0a8b8, 0xf0e8d8], size: [1, 2], vx: [-7, 3], vy: [7, 15], sway: 12, blink: 0, alpha: 0.85 },
  spiderwood: { count: 16, colors: [0xd8e8f0, 0x98b8c8], size: [1, 1], vx: [-1, 1], vy: [-2, 2], sway: 3, blink: 1.4, alpha: 0.9 },
  chestnut: { count: 16, colors: [0xe0883c, 0xc85028, 0xf0c048], size: [2, 3], vx: [-10, 2], vy: [13, 24], sway: 16, blink: 0, alpha: 0.9 },
  flowerbed: { ...POLLEN, count: 26, colors: [0xf0d870, 0xf0a0c0], vy: [-7, 2], blink: 0.9 },
  cliffnest: { count: 12, colors: [0xe8e0f0, 0xc0b0d8], size: [2, 5], vx: [12, 26], vy: [-1, 1], sway: 2, blink: 0.4, alpha: 0.4, streak: 'mist' },
  ginsengvale: FIREFLY,
  // 깃털, 댓잎, 송홧가루, 반딧불이, 불티
  owlwood: { count: 14, colors: [0xe0e8f8, 0xa8b8d8], size: [1, 2], vx: [-5, 5], vy: [4, 10], sway: 14, blink: 0, alpha: 0.85 },
  bamboo: { count: 14, colors: [0x98d0b8, 0x64a878], size: [1, 2], vx: [-16, -4], vy: [10, 20], sway: 12, blink: 0, alpha: 0.9 },
  pinepass: { ...POLLEN, count: 24, colors: [0xf0d870, 0xe8c050], vx: [10, 22], vy: [-2, 4] },
  cicadavale: FIREFLY,
  burntpass: { count: 22, colors: [0xfcc038, 0xf07c18, 0xc83c10], size: [1, 2], vx: [-4, 8], vy: [-26, -10], sway: 6, blink: 1.8, alpha: 0.9 },
  // 안개, 달빛 받은 먼지, 실오라기, 금빛 먼지, 연등의 불빛, 향불
  graveyard: { count: 20, colors: [0x98d0b8, 0x7ca8a0], size: [3, 6], vx: [4, 12], vy: [-1, 1], sway: 3, blink: 0.5, alpha: 0.45, streak: 'mist' },
  oldhouse: { ...DUST, count: 18, colors: [0x90b4e8, 0xa08868] },
  silkhouse: { count: 16, colors: [0xf0e8d8, 0xe0d0f0], size: [1, 2], vx: [-4, 4], vy: [2, 7], sway: 12, blink: 0.6, alpha: 0.85 },
  belltower: { ...DUST, count: 18, colors: [0xd0a838, 0x806858] },
  lanternyard: { count: 20, colors: [0xf0a8b8, 0xf0d870, 0x98d0b8, 0x90b4e8], size: [1, 2], vx: [-4, 4], vy: [-10, -3], sway: 8, blink: 0.8, alpha: 0.9 },
  shrine: { count: 14, colors: [0xfcc038, 0xe87848], size: [1, 2], vx: [-3, 3], vy: [-14, -5], sway: 8, blink: 1.4, alpha: 0.85 },
  // 등빛 받은 날벌레, 물안개, 바다의 반짝임, 물보라, 갈대 솜털, 쌀가루
  mosquito: { count: 18, colors: [0xe87848, 0xf0d870], size: [1, 2], vx: [-8, 8], vy: [-7, 5], sway: 16, blink: 1.2, alpha: 0.9 },
  crocriver: { count: 16, colors: [0xa8dcd4, 0x90b4e8], size: [3, 6], vx: [5, 13], vy: [-1, 1], sway: 3, blink: 0.5, alpha: 0.4, streak: 'mist' },
  mudflat: { count: 18, colors: [0x90b4e8, 0xe0c0f0], size: [1, 1], vx: [-2, 2], vy: [-2, 2], sway: 3, blink: 1.6, alpha: 0.95 },
  carpfalls: { count: 26, colors: [0xa8dcd4, 0xf0e8d8], size: [1, 2], vx: [-6, 6], vy: [-14, 8], sway: 8, blink: 0.9, alpha: 0.85 },
  reedbed: { count: 22, colors: [0xf0e8d8, 0xccc4b4], size: [1, 2], vx: [10, 22], vy: [-4, 3], sway: 10, blink: 0, alpha: 0.85 },
  watermill: { ...DUST, count: 20, colors: [0xf0e8d8, 0xccc4b4], vy: [4, 11], sway: 8 },
  // 불똥과 녹가루, 고사리 홀씨, 눈송이, 모래바람, 별가루, 종이 조각. 덜 그린 들판에는 하늘문의 깨진 조각이 그대로 떠다닌다
  scrapyard: { count: 18, colors: [0xfcc038, 0xe87848, 0x9c5030], size: [1, 1], vx: [-3, 3], vy: [4, 14], sway: 4, blink: 1.2, alpha: 0.9 },
  dinovale: { ...POLLEN, count: 20, colors: [0xb8d860, 0xf0d870], vy: [-7, 2], blink: 0.8 },
  snowfield: { count: 30, colors: [0xf8f8ff, 0xa8c0e0, 0x7c9cc8], size: [1, 3], vx: [-9, 3], vy: [14, 28], sway: 14, blink: 0, alpha: 0.9 },
  dunes: { count: 26, colors: [0xf8e8b8, 0xb88848], size: [1, 2], vx: [26, 48], vy: [-2, 4], sway: 4, blink: 0, alpha: 0.75 },
  cloudsea: { count: 20, colors: [0xfff0c0, 0xf8f8ff], size: [1, 2], vx: [-6, 6], vy: [-5, 5], sway: 8, blink: 1.3, alpha: 0.95 },
  testroom: { count: 14, colors: [0xf0e8d8, 0xf0d870, 0x98d0b8, 0xf0a8b8], size: [2, 3], vx: [-6, 6], vy: [6, 14], sway: 12, blink: 0, alpha: 0.85 },
  // 색종이 조각, 달빛 받은 눈
  foldroom: { count: 18, colors: [0xf0a8b8, 0xf0d870, 0xf0e8d8, 0xb084c8], size: [2, 3], vx: [-6, 6], vy: [5, 12], sway: 16, blink: 0, alpha: 0.9 },
  tigeryard: { count: 24, colors: [0xf8f8ff, 0xa8c0e0], size: [1, 2], vx: [-6, 2], vy: [6, 15], sway: 12, blink: 0.5, alpha: 0.9 },
  // 바람에 날리는 마른 풀잎, 볕 속의 먼지, 짚 부스러기, 털실 보풀
  kitehill: { count: 20, colors: [0xf0d8a0, 0xf0f0f8, 0xe8a078], size: [1, 2], vx: [30, 54], vy: [-5, 4], sway: 6, blink: 0, alpha: 0.85 },
  longporch: { ...DUST, count: 16, colors: [0xf8e0a8, 0xe0b878] },
  yutfield: { count: 22, colors: [0xf0d078, 0xc89048], size: [1, 2], vx: [16, 34], vy: [-6, 5], sway: 8, blink: 0, alpha: 0.85 },
  yarnyard: { count: 16, colors: [0xf8f0e0, 0xf0a8b8, 0xa8c8f0], size: [1, 2], vx: [-7, 7], vy: [-6, 4], sway: 16, blink: 0, alpha: 0.9 },
  // 난전에 날리는 색종이, 새벽 어스름의 깃털, 굴러다니는 지푸라기, 굴뚝에서 오르는 불티와 김
  trickfair: { count: 18, colors: [0xf0d870, 0xe87858, 0x98d0b8, 0xf0e8d8], size: [2, 3], vx: [-8, 10], vy: [5, 13], sway: 15, blink: 0, alpha: 0.85 },
  roostyard: { count: 14, colors: [0xf0e8d8, 0xc8a078, 0xa8c0e0], size: [2, 3], vx: [-6, 6], vy: [3, 9], sway: 18, blink: 0, alpha: 0.75 },
  ballalley: { count: 18, colors: [0xf0d078, 0xc89048], size: [1, 2], vx: [10, 26], vy: [-6, 5], sway: 8, blink: 0, alpha: 0.85 },
  fortuneyard: { count: 18, colors: [0xf8c878, 0xf0e8d8, 0xe89058], size: [1, 2], vx: [-4, 5], vy: [-13, -5], sway: 10, blink: 0.4, alpha: 0.85 },
  // 달음질에 이는 흙먼지, 풀밭의 홀씨, 고개의 눈발, 달에 떠 있는 떡가루
  dashlane: { count: 22, colors: [0xf0d8a0, 0xc89048], size: [1, 2], vx: [22, 44], vy: [-5, 4], sway: 6, blink: 0, alpha: 0.8 },
  bellhill: { count: 16, colors: [0xf8f8e0, 0xf0d078], size: [1, 2], vx: [4, 14], vy: [-7, 3], sway: 14, blink: 0, alpha: 0.85 },
  ricepass: { count: 26, colors: [0xf8f8ff, 0xa8c0e0], size: [1, 2], vx: [-10, -2], vy: [7, 17], sway: 12, blink: 0, alpha: 0.9 },
  moonmill: { count: 22, colors: [0xf8f8ff, 0xf8e8b8], size: [1, 2], vx: [-5, 5], vy: [-4, 4], sway: 14, blink: 0.6, alpha: 0.9 },
};

/** 굴에는 흙먼지가 날리고, 나머지는 딸린 땅의 공기를 함께 쓴다 */
function kindOf(where: RegionId | 'day' | 'night'): Kind {
  if (where === 'day' || where === 'night' || !isDen(where)) return KINDS[where];
  const { shape, land } = denOf(where);
  return DENS[where] ?? (shape === 'cave' ? DUST : KINDS[land]);
}

const between = ([a, b]: [number, number]): number => a + Math.random() * (b - a);

/** 화면에 떠다니는 꽃가루, 반딧불이, 비. 지역마다 다르다 */
export class Air {
  private motes: Mote[] = [];
  private kind: Kind = POLLEN;
  private time = 0;
  /** 거꾸로 솟는 시간이 남은 만큼(초) */
  private upward = 0;

  constructor(
    private readonly g: Phaser.GameObjects.Graphics,
    private readonly size: () => { w: number; h: number },
  ) {}

  set(place: RegionId | 'day' | 'night', calm: boolean): void {
    this.kind = kindOf(place);
    const { w, h } = this.size();
    const n = calm ? Math.floor(this.kind.count / 3) : this.kind.count;
    this.motes = Array.from({ length: n }, () => ({
      x: Math.random() * w, y: Math.random() * h, vx: between(this.kind.vx), vy: between(this.kind.vy), size: Math.round(between(this.kind.size)),
      color: this.kind.colors[Math.floor(Math.random() * this.kind.colors.length)]!, phase: Math.random() * Math.PI * 2,
    }));
  }

  /** 잠깐 거꾸로 솟게 한다. 비가 하늘로 올라간다 */
  reverse(ms: number): void {
    this.upward = ms / 1000;
  }

  update(delta: number): void {
    const dt = Math.min(0.1, delta / 1000);
    this.time += dt;
    this.upward = Math.max(0, this.upward - dt);
    const fall = this.upward > 0 ? -1.7 : 1;
    const { w, h } = this.size();
    const k = this.kind;
    this.g.clear();
    for (const m of this.motes) {
      m.x += (m.vx + Math.sin(this.time * 1.3 + m.phase) * k.sway) * dt;
      m.y += m.vy * dt * fall;
      if (m.x < -6) m.x = w + 5;
      if (m.x > w + 6) m.x = -5;
      if (m.y < -6) m.y = h + 5;
      if (m.y > h + 6) m.y = -5;
      const a = k.blink === 0 ? k.alpha : k.alpha * (0.5 + 0.5 * Math.sin(this.time * k.blink * 2 + m.phase * 3));
      if (a < 0.08) continue;
      this.g.fillStyle(m.color, a);
      this.g.fillRect(Math.round(m.x), Math.round(m.y), m.size, k.streak === 'rain' ? 5 : k.streak === 'mist' ? 1 : m.size);
    }
  }
}
