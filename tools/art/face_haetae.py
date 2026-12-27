"""탑지기 해태의 대화창 얼굴.

실행: python3 tools/art/face_haetae.py [--preview 폴더]
결과: public/assets/face_haetae.png(72x72, normal·proud), sheets/faces_lanternyard.json
색과 장식은 몸 그림(den_lanternyard.py의 탑지기 해태)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from faces_boss import BL, BR, FI, IV, PA, RED, ROSE, TE, WHITE, XX, YY, Bust, Mask, area, curve, oval, put, scales
from pix import INK, PAL

At = Callable[..., tuple[float, ...]]
Pt = Sequence[float]
COAT = [BL[1], BL[2], BL[3], BL[4]]
COAT_FAR = [BL[0], BL[1], BL[2]]
MANE = [TE[0], TE[1], TE[2], TE[3], PAL["heal"][3]]
IVORY = [PA[0], PA[2], PA[3], IV[3], WHITE]
CHEST = [PA[0], PA[2], PA[3], PAL["glow"][0]]
BRASS = [*BR, FI[4]]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

# 소용돌이는 곡선으로 그으면 뭉개져 한 점씩 찍는다. 앞의 값은 이 무늬를 쓰는 가장 작은 반지름
SWIRLS = (
    (6.3, [
        "..dddd...",
        ".d....d..",
        "d......d.",
        "d..ddd..d",
        "d.d...d.d",
        "d.d.d.d.d",
        "..d..d..d",
        "...d...d.",
        "....ddd..",
    ]),
    (5.2, [
        "..ddd..",
        ".d...d.",
        "d..d..d",
        "d.d.d.d",
        "..d...d",
        "...ddd.",
        ".......",
    ]),
    (0, [
        ".ddd..",
        "d...d.",
        "d.d..d",
        "d.dd.d",
        ".d...d",
        "..ddd.",
    ]),
)


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> At:
    """머리를 (cx, cy) 둘레로 돌리고 옮기는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


# ---------------------------------------------------------------- 갈기
def curl(b: Bust, p: Pt, r: float, start: float, s: int = 1) -> None:
    """소용돌이로 말린 털 한 송이. start는 무늬를 돌린 각도(90도 단위로 내림), s는 감기는 쪽"""
    m = oval(p[0], p[1], r, r) & INNER
    b.form(m, MANE[1:], r, 0.02, INK, soft=1)
    rows = next(rows for least, rows in SWIRLS if r >= least)
    for _ in range(int(start // 90) % 4):
        rows = ["".join(c) for c in zip(*rows[::-1])]
    if s < 0:
        rows = [row[::-1] for row in rows]
    x, y = round(p[0] - (len(rows[0]) - 1) / 2), round(p[1] - (len(rows) - 1) / 2)
    b.grid(x, y, rows, {"d": MANE[0]})


def mane(b: Bust, h: At) -> None:
    """얼굴을 두른 갈기. 바깥 송이부터 그린다"""
    for x, y, r, start, s in (
        (36, 15, 5.8, 200, -1), (44, 10.6, 7.3, 200, -1), (55.4, 16, 7.7, 150, 1), (61, 28, 7.7, 120, -1), (61.4, 42, 7.4, 60, 1), (56, 54, 7.3, 20, -1),
        (3.4, 35, 4.6, 200, 1), (8, 23, 4.6, 160, -1),
        (47, 22, 6.4, 170, 1), (54, 35, 6.7, 110, 1), (53, 46.6, 6.4, 60, -1), (46, 56, 6.4, 10, 1),
    ):
        curl(b, h(x, y), r, start, s)


def beard(b: Bust, h: At) -> None:
    for x, y, r, start, s in ((38, 59, 5.6, 330, 1), (10, 57, 4.4, 240, -1), (29, 61, 5.4, 300, -1), (18.6, 60.6, 5.4, 240, 1)):
        curl(b, h(x, y), r, start, s)


# ---------------------------------------------------------------- 몸과 방울
def body(b: Bust) -> None:
    """가까운 어깨, 배딱지, 붉은 목띠"""
    chest = area((16, 76, 1), (17, 60), (30, 56), (46, 60), (48, 76, 1))
    b.form(chest, CHEST, 12, 0, INK)
    for y in (65, 70):
        b.line([(36, y + 1), (42, y), (48, y - 3)], PA[0], chest)
    near = area((45, 76, 1), (46, 65), (52, 58), (61, 58), (68, 65), (69.4, 76, 1)) & INNER
    b.form(near, COAT, 11, 0.02, INK)
    scales(b, near, COAT, 8, 5)
    b.form(b.strand([(12, 58), (22, 64), (36, 65), (50, 58)], [3.4] * 4), RED, 3.6, 0.05, INK, soft=1)


def bell(b: Bust, x: float, y: float) -> None:
    """목에 건 큰 놋쇠 방울"""
    b.form(b.strand([(x, y - 9), (x, y - 7)], [2.4, 2.4]), BR, 2.4, 0.1, INK, soft=1)
    m = b.form(oval(x, y, 9, 8.8), BRASS, 9, 0.02, INK)
    for d, c in ((0, BR[0]), (1, BR[0]), (2, BR[3])):
        b.line([(x - 9, y + 0.6 + d), (x, y + 2.8 + d), (x + 9, y + 0.6 + d)], c, m if d < 2 else m & (XX < x + 1))
    b.fill(b.strand([(x - 1, y + 5), (x - 1, y + 9)], [1.6, 0.9]), INK, m)
    i, j = round(x), round(y)
    b.px(WHITE, (i - 5, j - 4), (i - 4, j - 5), (i - 5, j - 5), (i - 4, j - 4), (i - 3, j - 5))


# ---------------------------------------------------------------- 금줄과 앞발
def straw(b: Bust, pts: Sequence[Pt], w: float = 2.2) -> None:
    """왼새끼로 꼰 금줄"""
    m = b.strand(pts, [w] * len(pts)) & INNER
    b.form(m, PA, w, 0.05, INK, soft=1)
    s = curve(pts, n=40)
    acc = 0.0
    for p, q in zip(s, s[1:]):
        step = math.hypot(*(q - p))
        acc += step
        if acc >= 4 and step:
            acc = 0
            ux, uy = (q - p) / step
            b.line([(q[0] - uy * w - ux * 1.4, q[1] + ux * w - uy * 1.4), (q[0] + uy * w + ux * 1.4, q[1] - ux * w + uy * 1.4)], PA[0], m)


def fist(b: Bust) -> None:
    """금줄을 감아쥔 먼 앞발"""
    straw(b, [(8, 65), (4, 58), (4.4, 51)], 2)
    b.form(b.strand([(9, 80), (9, 67)], [6.6, 7]) & INNER, COAT_FAR, 7, 0.12, INK)
    straw(b, [(1, 67.4), (9, 70), (17, 68.4)], 1.9)
    b.form(oval(9.4, 62.6, 7.2, 4.8) & INNER, COAT_FAR, 6, 0.1, INK)
    for x, y in ((14.4, 62), (9.4, 60.8), (4.4, 62)):
        b.form(oval(x, y, 2.9, 3.7) & INNER, COAT, 3.4, 0.04, INK, soft=1)


def stroke(b: Bust) -> None:
    """수염을 쓰다듬는 앞발. 손목에는 금줄을 가지런히 감았다"""
    arm = b.strand([(5, 80), (8, 70), (10, 66)], [7, 6.4, 6]) & INNER
    b.form(arm, COAT_FAR, 7, 0.12, INK)
    straw(b, [(1, 69.6), (8, 71.4), (15, 70.4)], 1.9)
    b.form(oval(8.4, 63.6, 6.8, 6.2) & INNER, COAT_FAR, 7, 0.14, INK)
    for x, y in ((15, 68), (17, 63), (14, 58)):
        i, j = round(x), round(y)
        b.grid(i + 4, j - 2, ["KKK..", "wwwK.", "wwwwK", "vvvK.", "KKK.."], {"K": INK, "w": WHITE, "v": IV[2]})
        b.form(oval(x, y, 3.8, 2.8), COAT, 3, 0.2, INK, soft=1)


# ---------------------------------------------------------------- 머리
def ear(b: Bust, h: At, droop: float = 0) -> None:
    q = [h(44, 27), h(52, 20 + droop * 0.5), h(58, 9 + droop)]
    b.form(b.strand(q, [5.4, 5.2, 0.7]), COAT, 5, 0.04, INK, soft=1)
    q = [h(46, 26), h(52, 20.4 + droop * 0.5), h(56.6, 12 + droop)]
    b.form(b.strand(q, [2.6, 2.6, 0.5]), ROSE[:2], 3, 0.1, soft=1)


def horn(b: Bust, h: At) -> None:
    """이마에 솟은 외뿔. 밑동에 마디가 졌다"""
    m = b.strand([h(26, 24), h(22, 15), h(21, 8), h(24.4, 1.6)], [5.8, 4.8, 3.2, 0.5]) & INNER
    b.form(m, IVORY, 5, -0.12, INK, soft=1)
    for x, y, w in ((24.4, 19.6, 6.4), (22.4, 15, 5.6), (21.4, 10.6, 4.6)):
        b.line([h(x - w, y - 1.4), h(x, y + 1), h(x + w, y - 1.4)], PA[0], m)


def skull(b: Bust, h: At) -> None:
    jaw = oval(*h(22, 50.6), 18, 7.8)
    b.form(jaw, COAT, 8, -0.04, INK)
    m = area(*(h(*q) for q in ((5, 38), (8, 27), (17, 21), (30, 19.4), (43, 22), (51, 30), (52, 40), (47, 49), (37, 54.4), (22, 55), (9, 52))))
    b.form(m, COAT, 15, 0.04, INK)
    x, y = h(39, 0)
    scales(b, m & (XX > x + 5) & (YY > h(0, 24)[1]), COAT, 7, 5)
    # 주둥이
    b.form(oval(*h(33, 45), 14.6, 8.8), COAT, 9, 0.18, clip=m)
    b.form(oval(*h(11, 45), 9.6, 8.6), COAT, 8, 0.2, INK)


def nose(b: Bust, h: At) -> None:
    """납작하고 큰 코"""
    b.form(b.strand([h(23, 27), h(20.6, 37)], [3.6, 5.4]), COAT, 5, 0.18, soft=1)
    m = area(*(h(*q) for q in ((6.6, 41), (9, 37.4), (14, 36.4), (20, 33.6), (26, 36), (31.4, 37.4), (34, 41), (31, 45), (25, 44.6), (20, 46.4), (14, 44.6), (9, 44.8))))
    b.form(m, COAT, 6, 0.16, soft=1)
    b.form(oval(*h(19.4, 38.4), 6.6, 4.4), COAT[1:], 5, 0, clip=m, soft=1)
    x, y = (round(v) for v in h(17, 39))
    b.px(WHITE, (x, y), (x + 1, y), (x + 2, y), (x - 1, y + 1), (x, y + 1))
    # 콧방울과 코밑만 선으로 가른다. 콧등은 이마로 이어진다
    b.line([h(*q) for q in ((8, 37.4), (6, 40.6), (8.6, 45), (14, 44.8), (20, 45.8), (25, 44.8), (31.6, 45), (34, 42.6))], INK)
    for x in (12.6, 27):
        b.fill(oval(*h(x, 42.4), 2.6, 1.5), INK)


def fang(b: Bust, h: At, x: float, y: float, w: float, ln: float) -> None:
    m = area(h(x - w / 2, y, 1), h(x + w / 2, y, 1), h(x + w / 4, y + ln * 0.62), h(x, y + ln, 1), h(x - w / 4, y + ln * 0.62))
    b.sep(m, INK)
    b.fill(m, WHITE)
    b.fill(m & (XX > h(x, y)[0] + w * 0.22), IV[2])


def firm(b: Bust, h: At) -> None:
    """가지런한 이를 드러내고 꾹 다문 입"""
    top = [h(6, 46.6), h(13, 48.6), h(20, 49.2), h(28, 48.4), h(35, 45.6)]
    m = area(*((*q, 1) if i in (0, 4) else q for i, q in enumerate(top)), h(35, 51, 1), h(28, 54), h(20, 54.8), h(13, 54.2), h(7, 52, 1))
    b.sep(m, INK)
    b.fill(m, WHITE)
    b.fill(m & (XX > h(28, 0)[0]), IV[3])
    for x in (12.4, 16.6, 20.8, 25, 29.2):
        b.line([h(x, 46), h(x, 51), h(x, 56)], IV[1], m)
    b.fill(b.strand([h(35, 47), h(40, 43.4), h(42, 39)], [1.2, 1.1, 0.6]), INK)
    fang(b, h, 8, 47.4, 5, 9)
    fang(b, h, 33, 46.6, 5.4, 10)


def smug(b: Bust, h: At) -> None:
    """입꼬리가 귀밑까지 올라간 다문 입. 송곳니 끝만 나왔다"""
    b.form(b.strand([h(13, 53), h(20, 53.4), h(28, 53)], [1.6, 2.4, 1.4]), COAT[1:3], 3, 0.1, soft=1)
    b.fill(b.strand([h(5.4, 46.6), h(8.4, 49.6), h(14, 50.8), h(19.6, 48.8), h(26, 51), h(35, 49.4), h(41.4, 43), h(42.6, 37.4)], [0.6, 1, 1, 0.8, 1, 1.1, 1, 0.7]), INK)
    fang(b, h, 10, 50.6, 4, 5)
    fang(b, h, 32.6, 50.6, 4.4, 5)


def eye(b: Bust, p: Pt, r: float, look: Pt, iris: float) -> Mask:
    """부리부리한 통방울눈. 금빛 테가 둘렸다"""
    m = oval(p[0], p[1], r, r)
    b.sep(m, INK)
    b.form(m, [IV[2], WHITE], r, 0.3)
    x, y = p[0] + look[0], p[1] + look[1]
    b.fill(oval(x, y, iris, iris), BR[1], m)
    b.fill(oval(x + 0.3, y + 0.5, iris - 0.8, iris - 0.8), BR[2], m)
    b.fill(oval(x + 0.4, y + 1.6, iris - 2, iris - 2.4), BR[3], m)
    b.fill(oval(x, y, iris * 0.52, iris * 0.58), INK, m)
    i, j = round(x), round(y)
    b.px(WHITE, (i - 2, j - 2), (i - 1, j - 2), (i - 2, j - 1), (i - 1, j - 1))
    return m


def content(b: Bust, p: Pt, r: float) -> None:
    """흐뭇한 눈. 웃느라 볼이 밑에서 밀어 올린다"""
    m = eye(b, p, r, (-1.8, -r * 0.2), r * 0.6)
    x, y = p
    low = [(x - r - 1, y + r * 0.84), (x - r * 0.5, y + r * 0.3), (x + r * 0.4, y + r * 0.26), (x + r + 1, y + r * 0.78)]
    down = area(*((*q, 1) if i in (0, 3) else q for i, q in enumerate(low)), (x + r + 1, y + r + 2, 1), (x - r - 1, y + r + 2, 1))
    b.form(down & (m | (oval(x, y, r + 1.2, r + 1.2) & (YY > y + r * 0.4))), COAT[1:], 4, 0.2, soft=1)
    b.fill(b.strand(low, [0.7, 1, 1, 0.7]), INK, oval(x, y, r + 1, r + 1))


def brow(b: Bust, pts: Sequence[Pt], r: Sequence[float], tip: Pt, size: float, start: float, s: int) -> None:
    """구름처럼 말린 눈썹"""
    b.form(b.strand(pts, r) & INNER, MANE, max(r), 0.1, INK, soft=1)
    curl(b, tip, size, start, s)


def forelock(b: Bust, h: At) -> None:
    curl(b, h(25.6, 25), 4.8, 120, 1)


def normal() -> Bust:
    b = Bust()
    h = turn(0, 28, 40, 1.6)
    mane(b, h)
    body(b)
    ear(b, h)
    beard(b, h)
    skull(b, h)
    firm(b, h)
    nose(b, h)
    eye(b, h(35.4, 33), 7.8, (-2.2, 0.4), 4.6)
    eye(b, h(12.6, 33), 6.4, (-1.4, 0.4), 4.2)
    brow(b, [h(27.4, 29), h(35, 26.4), h(43, 23)], [2.8, 3.6, 3], h(45.6, 21), 4.6, 0, 1)
    brow(b, [h(20.6, 29), h(14, 26.4), h(8, 23.4)], [2.6, 3.2, 2.4], h(6.6, 20.6), 4, 180, -1)
    horn(b, h)
    forelock(b, h)
    bell(b, 30, 66)
    fist(b)
    return b


def proud() -> Bust:
    b = Bust()
    h = turn(5, 28, 44, 1.6, 0)
    mane(b, h)
    body(b)
    ear(b, h, 5)
    beard(b, h)
    skull(b, h)
    smug(b, h)
    nose(b, h)
    content(b, h(35.4, 32), 8.2)
    content(b, h(12.6, 32), 6.6)
    p = h(46, 42)
    b.fill(oval(*p, 4.2, 2.6), ROSE[1])
    b.fill(oval(p[0] - 0.6, p[1] - 0.4, 2.8, 1.4), ROSE[2])
    brow(b, [h(28, 24), h(35, 20.6), h(43, 23)], [2.4, 3.2, 2.8], h(46, 25), 4.4, 0, 1)
    brow(b, [h(20, 24), h(13.6, 21), h(8, 23)], [2.4, 2.8, 2.2], h(5.6, 25), 3.8, 180, -1)
    horn(b, h)
    forelock(b, h)
    bell(b, 35.6, 67)
    stroke(b)
    return b


def main() -> None:
    put("haetae", [("normal", normal), ("proud", proud)], book="faces_lanternyard")


if __name__ == "__main__":
    main()
