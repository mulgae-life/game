"""제목 글씨. 큰 붓글씨 "금수강산"과 붉은 낙관 "섭종전야".

실행: python3 tools/art/title_logo.py [--preview 폴더]
결과: public/assets/title_logo.png
- title_scene.py가 이 파일을 불러 쓰므로 여기서는 title_scene을 부르지 않는다
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from mob_kit import spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save
from world import fbm, rng

LW, LH = 230, 88
IVORY, PAPER, BRASS = PAL["ivory"], PAL["paper"], PAL["brass"]
RED, LACQ, VOID = PAL["red"], PAL["lacquer"], PAL["void"]
WHITE = "#ffffff"
AROUND = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1))

# 획 = (붓이 지나는 점과 굵기, 마른 붓 자국이 시작되는 비율). 비율이 1보다 크면 마르지 않는다
Stroke = tuple[list[tuple[float, float, float]], float]
WET = 9.0


def put(cv: Cv, mask: np.ndarray, c: str) -> None:
    a = np.array(cv.im)
    a[mask] = rgba(c)
    cv.im = Image.fromarray(a, "RGBA")
    cv.d = ImageDraw.Draw(cv.im)


def moved(m: np.ndarray, dx: int, dy: int) -> np.ndarray:
    """마스크를 옮긴다. 빈 곳은 거짓"""
    h, w = m.shape
    out = np.zeros_like(m)
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def ring(cx: float, cy: float, rx: float, ry: float, r: float) -> Stroke:
    """이응. 왼쪽 위에서 붓을 대고 돌아온다"""
    pts = []
    for i in range(15):
        a = math.radians(-128 - i * 26.5)
        k = r * (1.0 + 0.30 * math.cos(math.radians(i * 26.5 - 60)))
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a), k))
    return pts, WET


GLYPHS: list[tuple[int, list[Stroke]]] = [
    (5, [  # 금
        ([(7, 10, 2.2), (11, 7, 3.9), (24, 6, 2.6), (35, 4, 4.2), (38, 8, 4.0), (36, 17, 3.2), (33, 26, 1.0)], WET),
        ([(0, 34, 2.0), (4, 36, 4.2), (19, 34, 2.7), (36, 31, 3.6), (47, 30, 2.6)], WET),
        ([(8, 46, 2.2), (10, 50, 4.0), (11, 60, 3.2), (12, 73, 2.8)], WET),
        ([(12, 49, 2.2), (23, 48, 2.4), (34, 46, 4.0), (36, 51, 4.0), (35, 61, 3.2), (34, 74, 2.6)], WET),
        ([(12, 71, 2.6), (23, 70, 2.4), (34, 69, 2.6)], WET),
    ]),
    (54, [  # 수
        ([(22, 2, 2.4), (25, 6, 4.5), (21, 17, 3.4), (13, 27, 2.4), (2, 34, 0.7)], WET),
        ([(22, 16, 1.9), (28, 22, 3.1), (37, 28, 4.3), (42, 30, 2.2)], WET),
        ([(-1, 43, 2.0), (3, 45, 4.4), (19, 43, 2.8), (37, 40, 3.7), (49, 39, 2.8)], 0.70),
        ([(23, 44, 2.6), (25, 51, 4.0), (25, 60, 3.3), (24, 69, 2.4), (22, 75, 0.7)], WET),
    ]),
    (104, [  # 강
        ([(1, 14, 2.2), (5, 11, 3.9), (14, 10, 2.6), (22, 8, 4.0), (24, 12, 3.8), (20, 22, 3.0), (13, 31, 2.2), (3, 38, 0.7)], WET),
        ([(34, 0, 2.6), (37, 5, 5.2), (37, 18, 3.5), (36, 32, 2.8), (35, 42, 0.8)], WET),
        ([(38, 21, 2.6), (43, 20, 2.8), (48, 18, 3.4)], WET),
        ring(23, 61, 14.5, 11.0, 3.3),
    ]),
    (153, [  # 산
        ([(14, 6, 2.4), (17, 10, 4.3), (13, 20, 3.3), (7, 29, 2.3), (-3, 37, 0.7)], WET),
        ([(13, 19, 1.9), (18, 25, 3.0), (25, 31, 4.2), (29, 33, 2.1)], WET),
        ([(35, 0, 2.6), (38, 5, 5.4), (38, 18, 3.6), (37, 34, 2.8), (36, 46, 0.8)], WET),
        ([(39, 23, 2.6), (43, 22, 2.8), (46, 20.5, 3.3)], WET),
        ([(6, 47, 2.3), (9, 51, 4.1), (9, 61, 3.3), (13, 70, 3.9), (26, 71, 2.9), (40, 69, 3.5), (52, 67, 3.4)], WET),
    ]),
]

# 마지막 획이 부서진 조각: x, y, 크기, 색(0 글자 면, 1 청록, 2 분홍). 끝으로 갈수록 잘고 성기다
CRUMB_FROM = (189, 56)
CRUMBS = (
    (189, 73, 4, 0), (189, 77, 4, 0), (193, 71, 4, 0), (193, 75, 4, 2), (197, 76, 4, 0), (201, 73, 4, 1),
    (194, 64, 3, 1), (200, 67, 3, 0), (203, 81, 3, 0), (208, 71, 3, 0), (209, 77, 3, 2),
    (209, 65, 2, 0), (215, 74, 3, 0), (216, 68, 2, 1), (216, 81, 2, 0), (222, 77, 2, 2), (223, 70, 2, 0),
)

SEAL = (
    ("...##.....##.", "...##.....##.", "...##..#####.", "..####....##.", ".##..##...##.", "##....##..##.",
     ".............", "..##......##.", "..##......##.", "..##########.", "..##......##.", "..##########."),
    (".###########.", ".....###.....", "...###.###...", ".###.....###.", "......##.....", "......##.....",
     "#############", ".............", "....#####....", "...##...##...", "...##...##...", "....#####...."),
    (".########.##.", "....##....##.", "....##..####.", "...####...##.", "..##..##..##.", ".##....##.##.",
     "..........##.", "..##......##.", "..##.........", "..##.........", "..##.........", "..##########."),
    (".........##..", "..####...##..", ".##..##..##..", "##....##.####", "##....##.##..", "##....##.##..",
     "##....##.##..", "##....##.####", ".##..##..##..", "..####...##..", ".........##..", ".........##.."),
)


def brush(mask: np.ndarray, dry: np.ndarray, st: Stroke, ox: float, oy: float, seed: int) -> None:
    """기울어진 붓끝으로 한 획을 긋는다. dry에는 마른 붓이 비운 줄을 남긴다"""
    pts, from_t = st
    h, w = mask.shape
    y, x = np.mgrid[0:h, 0:w].astype(float)
    s = spline([(px + ox, py + oy, r * 0.92) for px, py, r in pts], 24)
    r = np.maximum(s[:, 2], 0.5)
    dx, dy = x[..., None] - s[:, 0], y[..., None] - s[:, 1]
    # 붓끝은 오른쪽 위로 기운 타원이라 가로획보다 세로획이 굵다
    u, v = dx * 0.80 - dy * 0.60, dx * 0.60 + dy * 0.80
    k = np.hypot(u / 1.24, v / 0.74) / r
    j = k.argmin(-1)
    kk = np.take_along_axis(k, j[..., None], -1)[..., 0]
    wob = (fbm(x, y, 5, 5, seed, 2) - 0.5) * 0.22
    m = kk + wob <= 1
    t = j / (len(s) - 1)
    g = np.gradient(s[:, :2], axis=0)
    g /= np.maximum(np.hypot(g[:, 0], g[:, 1]), 1e-6)[:, None]
    side = -np.take_along_axis(dx, j[..., None], -1)[..., 0] * g[j, 1] + np.take_along_axis(dy, j[..., None], -1)[..., 0] * g[j, 0]
    lane = rng(seed).random(40)[np.clip(np.round(side + 20).astype(int), 0, 39)]
    gone = m & (t > from_t + lane * 0.42) & (lane < 0.60)  # 끝에서 붓이 갈라진다
    dry[m] = False
    mask |= m
    dry |= gone


def scatter(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """마지막 획의 끝을 네모난 점으로 바꾼다. 청록 칸, 분홍 칸, 떨어져 나온 칸을 돌려준다"""
    x0, y0 = CRUMB_FROM
    mask[y0:, x0:] = False
    tint = np.zeros((3, *mask.shape), bool)
    loose = np.zeros_like(mask)
    for x, y, k, c in CRUMBS:
        mask[y:y + k, x:x + k] = True
        tint[c, y:y + k, x:x + k] = True
        loose[y:y + k, x:x + k] = k < 4 and x > CRUMB_FROM[0] + 3
    return tint[1], tint[2], loose


def seal() -> Cv:
    """세로 낙관. 위에서 아래로 읽는다"""
    gw, gh = len(SEAL[0][0]), len(SEAL[0])
    w, h = gw + 4, (gh + 2) * len(SEAL) + 2
    cv = Cv(w + 2, h + 3)
    cv.rect(1, 1, w, h, RED[2])
    for x, y in ((1, 1), (w, 1), (1, h), (w, h)):
        cv.px(x, y, None)
    cv.rect(2, h, w - 2, 1, RED[1]).rect(w, 2, 1, h - 2, RED[1])
    cv.rect(2, 1, w - 3, 1, RED[3]).rect(1, 2, 1, h - 3, RED[3])
    for i, g in enumerate(SEAL):
        y = 3 + i * (gh + 2)
        cv.grid(3, y, g, {"#": IVORY[3]})
    under = Cv(cv.w, cv.h)
    m = np.array(cv.im)[:, :, 3] > 0
    ink = moved(m, 0, 2)
    for q in AROUND[:4]:
        ink |= moved(m, *q)
    put(under, ink, INK)
    put(under, moved(m, 0, 1), LACQ[0])
    return under.paste(cv, 0, 0)


def title_logo() -> Cv:
    cv = Cv(LW, LH)
    mask, dry = np.zeros((LH, LW), bool), np.zeros((LH, LW), bool)
    for g, (ox, strokes) in enumerate(GLYPHS):
        one, gone = np.zeros_like(mask), np.zeros_like(mask)
        for i, st in enumerate(strokes):
            brush(one, gone, st, ox, 6, 1000 + g * 20 + i)
        halo = np.zeros_like(mask)
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                halo |= moved(one, dx, dy)
        mask = mask & ~halo | one  # 앞 글자와 닿는 자리는 틈을 낸다
        dry |= gone
    mask &= ~dry
    cyan, pink, loose = scatter(mask)
    y, x = np.mgrid[0:LH, 0:LW]
    # 글자 면: 위는 달빛, 아래로 갈수록 놋쇠빛
    # 결은 가로로만 흔든다. 세로로도 흔들면 한 획 안에서 밝은 색이 아래에 다시 나온다
    n = fbm(x.astype(float), np.zeros((LH, LW)), 14, 5, 1101, 2) - 0.5
    lev = np.clip(np.floor(4.0 - (y / LH) ** 1.6 * 3.1 + n * 0.5), 0, 3).astype(int)
    for i, c in enumerate((BRASS[2], BRASS[3], PAPER[3], IVORY[3])):
        put(cv, mask & (lev == i), c)
    put(cv, mask & ~moved(mask, 0, 1) & ~moved(mask, 1, 0), WHITE)
    put(cv, mask & ~moved(mask, 0, 1) & (lev < 3) & moved(mask, 1, 0), IVORY[3])
    low = mask & ~moved(mask, 0, -1) & ~loose
    put(cv, low & (lev >= 2), PAPER[2])
    put(cv, low & (lev < 2), BRASS[1])
    put(cv, cyan, VOID[3])
    put(cv, pink, VOID[4])
    # 두께와 외곽선
    heavy = mask & ~loose  # 떨어진 조각까지 두꺼우면 그늘이 면을 덮어 때처럼 보인다
    thick = moved(mask, 1, 1) | moved(mask, 0, 1) | moved(heavy, 1, 2) | moved(heavy, 0, 2)
    ink = np.zeros_like(mask)
    for m in (mask, thick):
        for q in AROUND:
            ink |= moved(m, *q)
    under = Cv(LW, LH)
    put(under, ink, INK)
    put(under, thick & ~moved(mask, 0, 1), LACQ[0])
    put(under, moved(mask, 0, 1) | moved(mask, 1, 1), LACQ[2])
    under.paste(cv, 0, 0)
    under.paste(seal(), 209, 2)
    return under


def main() -> None:
    im = title_logo().im
    if bad := off_palette(im):
        raise SystemExit(f"title_logo.png: 공용 색 밖 {bad}")
    if (alphas := set(np.unique(np.array(im)[:, :, 3]).tolist())) != {0, 255}:
        raise SystemExit(f"title_logo.png: 알파 {sorted(alphas)}")
    save(im, "title_logo.png")
    if "--preview" in sys.argv:
        to = Path(sys.argv[sys.argv.index("--preview") + 1])
        preview(im, to / "night.png", 4, bg=PAL["night"][1])
    print("저장: title_logo.png", im.size, im.getbbox())


if __name__ == "__main__":
    main()
