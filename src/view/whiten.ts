import type Phaser from 'phaser';

/** 흰빛으로 옮길 때의 그늘과 빛. 외곽선보다 밝은 색만 옮긴다 */
const [SHADE, LIGHT] = [[138, 136, 170], [255, 255, 250]] as const;
const INK = 0.11;
/** 본디 빛깔을 남기는 몫. 줄무늬와 눈이 뭉개지지 않는다 */
const OWN = 0.14;
/** 1보다 작을수록 밝은 쪽으로 몰린다 */
const LEAN = 0.6;
const lumOf = (d: Uint8ClampedArray, i: number): number => (0.3 * d[i]! + 0.59 * d[i + 1]! + 0.11 * d[i + 2]!) / 255;

/** 한 몹의 자리를 흰빛으로 옮긴다. 어두운 몹도 희게 보이도록, 밝기가 아니라 그 몹 안에서 몇째로 밝은지로 옮긴다 */
function bleach({ data: d }: ImageData): void {
  const dyed = Array.from({ length: d.length / 4 }, (_, k) => k * 4).filter((i) => d[i + 3]! > 0 && lumOf(d, i) >= INK);
  const rank = new Map(dyed.map((i) => lumOf(d, i)).sort((a, z) => z - a).map((lum, k) => [lum, dyed.length - 1 - k]));
  for (const i of dyed) {
    const t = (rank.get(lumOf(d, i))! / dyed.length) ** LEAN;
    for (let c = 0; c < 3; c++) d[i + c] = d[i + c]! * OWN + (SHADE[c]! + (LIGHT[c]! - SHADE[c]!) * t) * (1 - OWN);
  }
}

/** 몹의 그림을 흰빛으로 옮긴 장을 만들어 그 이름을 돌려준다. 칸의 나눔은 본디 그림과 같다 */
export function whiten(scene: Phaser.Scene, sheet: string): string {
  const { textures } = scene;
  const key = `${sheet}~white`;
  if (textures.exists(key)) return key;
  const from = textures.get(sheet);
  const { width, height } = from.source[0]!;
  const tex = textures.createCanvas(key, width, height);
  if (!tex) throw new Error(`흰 몹의 그림을 만들 수 없습니다: ${sheet}`);
  tex.context.drawImage(from.getSourceImage() as HTMLImageElement, 0, 0);
  const frames = from.getFrameNames().map((name) => [name, from.get(name)] as const);
  // 한 줄이 한 몹이다
  for (const [y, tall] of new Map(frames.map(([, f]) => [f.cutY, f.cutHeight]))) {
    const px = tex.context.getImageData(0, y, width, tall);
    bleach(px);
    tex.context.putImageData(px, 0, y);
  }
  for (const [name, f] of frames) {
    tex.add(name, 0, f.cutX, f.cutY, f.cutWidth, f.cutHeight);
  }
  tex.refresh();
  return key;
}
