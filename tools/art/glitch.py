"""깨진 다람쥐, 박쥐, 여우. mob_x*.png, 48x48 다섯 프레임. 성한 몹의 그림을 어긋나게 겹쳐 만들므로 그쪽을 다시 그리면 다시 돌린다"""
from __future__ import annotations

import json
from collections.abc import Sequence

from PIL import Image

from costumes import WHITE, BLUE, VOID, N, audit
from pix import INK, OUT, PAL, SHEETS, Cv, rgba, save, sheet

FOX = PAL["fox"]
Bands = Sequence[tuple[int, int, int]]
Holes = Sequence[tuple[int, int, int, int]]
# 몹마다 다섯 프레임의 (밀린 줄 y0·y1·dx, 구멍 x·y·w·h). 이름에서 x를 떼면 성한 몹이다. 구멍은 얼굴을 비켜 뚫는다
GLITCH: dict[str, list[tuple[Bands, Holes]]] = {
    "xsquirrel": [
        ([(20, 22, -3), (36, 38, 4)], [(35, 15, 8, 7), (22, 37, 5, 5)]),
        ([(32, 34, 4), (16, 17, -3)], [(37, 26, 7, 8), (9, 36, 4, 4)]),
        ([(33, 35, -4), (6, 8, 3)], [(36, 30, 7, 7), (19, 3, 6, 5)]),
        ([(29, 31, 3), (12, 14, -4)], [(35, 6, 7, 7), (8, 36, 6, 5)]),
        ([(33, 36, -4), (17, 18, 3)], [(36, 31, 7, 7), (19, 37, 5, 5)]),
    ],
    "xbat": [
        ([(25, 27, 3), (12, 13, -3)], [(10, 24, 6, 7), (30, 27, 6, 6)]),
        ([(29, 31, -3), (16, 17, 3)], [(31, 22, 6, 7), (12, 29, 5, 5)]),
        ([(20, 22, 3), (28, 30, -3)], [(6, 15, 7, 7), (37, 20, 6, 6)]),
        ([(8, 10, -4), (24, 26, 3)], [(32, 13, 7, 7), (24, 4, 6, 5)]),
        ([(10, 12, 3), (21, 23, -3)], [(36, 13, 7, 7), (5, 20, 5, 6)]),
    ],
    "xfox": [
        ([(27, 29, -3), (39, 41, 4)], [(27, 29, 8, 7), (38, 18, 5, 6)]),
        ([(33, 35, 3), (22, 23, -3)], [(37, 28, 6, 7), (11, 31, 5, 5)]),
        ([(34, 36, -4), (24, 25, 3)], [(24, 34, 7, 6), (37, 22, 5, 6)]),
        ([(29, 32, 3), (12, 13, -3)], [(28, 30, 7, 7), (40, 12, 5, 6)]),
        ([(33, 36, -4), (24, 26, 3)], [(28, 29, 7, 6), (39, 15, 5, 7)]),
    ],
}


def ghost(im: Image.Image, dx: int, c: str) -> Image.Image:
    """한쪽으로 어긋난 단색 그림자"""
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    mask = Image.new("L", im.size, 0)
    mask.paste(im.getchannel("A"), (dx, 0))
    out.paste(rgba(c), (0, 0), mask)
    return out


def glitch(im: Image.Image, bands: Bands, holes: Holes, i: int) -> Cv:
    w, h = im.size
    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    body.paste(im, (0, 0))
    off = [0] * h
    for y0, y1, dx in bands:
        row = im.crop((0, y0, w, y1 + 1))
        box = row.getbbox()
        if not box:
            continue
        dx = max(dx, 1 - box[0]) if dx < 0 else min(dx, w - 1 - box[2])  # 칸 밖으로 밀리지 않게
        body.paste((0, 0, 0, 0), (0, y0, w, y1 + 1))
        body.paste(row, (dx, y0))
        for y in range(y0, y1 + 1):
            off[y] = dx
    px = body.load()
    ink = rgba(INK)
    # 구멍: 몸 안에서만 뚫리고, 격자와 별이 비친다
    for k, (x0, y0, hw, hh) in enumerate(holes):
        for y in range(y0, y0 + hh):
            for x in range(x0, x0 + hw):
                if not (0 <= x < w and px[x, y][3]) or px[x, y] == ink:
                    continue
                c = VOID[2] if (x - x0) % 4 == 3 or (y - y0) % 4 == 3 else VOID[0]
                if y == y0 or x == x0:
                    c = INK
                px[x, y] = rgba(c)
        for n, c in enumerate((WHITE, BLUE[4])):
            sx, sy = x0 + 1 + (k * 3 + i * 2 + n * 3) % (hw - 1), y0 + 1 + (i * 3 + k + n * 2) % (hh - 1)
            if px[sx, sy] in (rgba(VOID[0]), rgba(VOID[2])):
                px[sx, sy] = rgba(c)
    out = Cv(w, h)
    side = 1 if i % 2 == 0 else -1
    # 어긋난 윤곽: 여느 줄은 2px, 밀린 줄은 3px
    cy, mg = ghost(body, -2 * side, VOID[3]), ghost(body, 2 * side, VOID[4])
    cy2, mg2 = ghost(body, -3 * side, VOID[3]), ghost(body, 3 * side, VOID[4])
    for y in range(h):
        wide = off[y] != 0
        for g in ((cy2, mg2) if wide else (cy, mg)):
            out.im.alpha_composite(g.crop((0, y, w, y + 1)), (0, y))
    out.im.alpha_composite(body)
    # 떨어져 나온 조각
    a = out.im.load()
    n = 0
    for k in range(60):
        x, y = 2 + (k * 17 + i * 13) % (w - 6), 4 + (k * 23 + i * 7) % (h - 14)
        near = [a[x + p, y + q][3] for p in range(-1, 4) for q in range(-1, 4)]
        ring = [a[x + p, y + q][3] for p, q in ((-4, 1), (5, 1), (1, -4), (1, 5)) if 0 <= x + p < w and 0 <= y + q < h]
        if any(near) or not any(ring):
            continue
        size = 3 if n == 0 else 2
        out.rect(x, y, size, size, (VOID[3], VOID[4], FOX[2])[n % 3] if n else VOID[2])
        if n == 0:
            out.rect(x + 1, y + 1, 1, 1, VOID[3])
        n += 1
        if n == 4:
            break
    return out


def whole(name: str) -> Image.Image:
    """성한 몹의 다섯 칸"""
    for p in SHEETS.glob("mobs_*.json"):
        rows = json.loads(p.read_text())["rows"]
        if name in rows:
            y = rows.index(name) * N
            return Image.open(OUT / f"{p.stem}.png").convert("RGBA").crop((0, y, 5 * N, y + N))
    raise SystemExit(f"성한 그림이 없습니다: {name}")


def main() -> None:
    for name, plan in GLITCH.items():
        src = whole(name.removeprefix("x"))
        im = sheet([[glitch(src.crop((i * N, 0, i * N + N, N)), b, h, i) for i, (b, h) in enumerate(plan)]], N, N)
        audit(im, name, N, N, 5, 1, None, [VOID[3], VOID[4]])
        save(im, f"mob_{name}.png")


if __name__ == "__main__":
    main()
