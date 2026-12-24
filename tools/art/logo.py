"""제목 로고. 갈무리 도트 글꼴을 두 배로 키우고 금속 명암과 외곽선을 입힌다."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT / 'node_modules/galmuri/dist/Galmuri11-Bold.ttf'
TEXT = '사냥터 맛보기'
SCALE = 3


def rgba(c):
    c = c.lstrip('#')
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def main():
    font = ImageFont.truetype(str(FONT), 12)
    x0, y0, x1, y1 = font.getbbox(TEXT)
    small = Image.new('L', (x1 + 2, y1 + 2), 0)
    ImageDraw.Draw(small).text((1, 1), TEXT, font=font, fill=255)
    small = small.point(lambda v: 255 if v > 127 else 0)
    small = small.crop(small.getbbox())
    m = small.resize((small.width * SCALE, small.height * SCALE), Image.NEAREST)
    w, h = m.width + 8, m.height + 11
    on = lambda x, y: 0 <= x < m.width and 0 <= y < m.height and m.getpixel((x, y)) > 0

    gold = [rgba('#fcf0b8'), rgba('#f0d870'), rgba('#d0a838'), rgba('#a07820')]
    red = [rgba('#80301c'), rgba('#5c1c14')]
    ink = rgba('#181010')
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    # 아래로 두께를 준 옻칠 옆면
    for d in range(4, 0, -1):
        for y in range(m.height):
            for x in range(m.width):
                if on(x, y):
                    out.putpixel((x + 4, y + 3 + d), red[1] if d > 2 else red[0])
    # 글자 면: 위에서 아래로 밝은 놋쇠에서 어두운 놋쇠로
    for y in range(m.height):
        for x in range(m.width):
            if not on(x, y):
                continue
            t = y / m.height
            c = gold[1] if t < 0.45 else gold[2]
            if not on(x, y - 1) or not on(x - 1, y):
                c = gold[0]
            elif not on(x, y + 1) or not on(x + 1, y):
                c = gold[3]
            out.putpixel((x + 4, y + 3), c)
    # 두 픽셀 외곽선
    edge = out.copy()
    for y in range(h):
        for x in range(w):
            if out.getpixel((x, y))[3]:
                continue
            near = any(
                0 <= x + i < w and 0 <= y + j < h and out.getpixel((x + i, y + j))[3]
                for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2) if abs(i) + abs(j) < 4
            )
            if near:
                edge.putpixel((x, y), ink)
    edge.save(ROOT / 'public/assets/logo.png')
    print('logo.png', edge.size)


if __name__ == '__main__':
    main()
