"""외다리 닭의 대화창 얼굴.

실행: python3 tools/art/face_dawncock.py [--preview 폴더]
결과: public/assets/face_dawncock.png(72x72, normal·glad), sheets/faces_roostyard.json(표정 순서)
색과 장식은 몸 그림(den_roostyard.py의 왕)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, FOX, IV, LA, N, RED, ROSE, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, oval, put
from pix import INK, PAL

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

PU = PAL["purple"]
CREST = [RED[0], RED[1], RED[2], RED[3]]
MASK = [RED[0], RED[1], RED[2], RED[3]]
HORN = [BR[1], FOX[2], FI[3], BR[3], FI[4]]
GILT = [BR[0], BR[1], BR[2], BR[3], FI[4]]
AMBER = [FOX[0], FOX[1], FOX[2], FI[3], BR[3]]
BAY = [LA[0], LA[1], LA[2], LA[3], LA[4]]
VANE = [FOX[0], FOX[1], FOX[2], FOX[3]]
TOWEL = [IV[1], IV[2], IV[3], WHITE]
BOARD = [DI[1], DI[2], DI[3], DI[4], DI[5]]
INNER = (XX > 0) & (XX < 71) & (YY > 0) & (YY < 72)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

EYE = {"K": INK, "w": WHITE, "v": IV[2], "l": ROSE[2], "m": PAL["glow"][0], "d": ROSE[1], "b": PU[1], "B": PU[2]}
# 밤을 백다섯 번 새운 눈. 무거운 눈꺼풀이 반을 덮었다
TIRED = [
    "....KKKKKKK....",
    "..KKlmmmmllKK..",
    ".KlmmmllllllkK.",
    "KllllllllllldKK",
    "KKKKKKKKKKKKKKK",
    "KwwKKKKKKwwwwwK",
    "KwwKwwKKKwwwwvK",
    ".KwKwKKKKwwwvK.",
    "..KKKKKKKKKKK..",
    ".bbBBBBBBBBbbb.",
    "..bbbbbbbbbbb..",
    "....bbbbbbb....",
]
TIRED_FAR = [
    "..KKKKK..",
    ".KmmmllK.",
    "KmllllldK",
    "KKKKKKKKK",
    "KwKKKKwwK",
    "KwKwKKwwK",
    ".KKKKKwK.",
    "..KKKKK..",
    ".bBBBBbb.",
    "..bbbbb..",
]
# 제 소리에 제가 놀라 동그래진 눈
ROUND = [
    "....KKKKKK....",
    "..KKwwwwwwKK..",
    ".KwwwwwwwwwwK.",
    ".KwwKKKKKwwwK.",
    "KwwKKKKKKKwwwK",
    "KwwKwwwKKKwwwK",
    "KwwKwwwKKKwwwK",
    "KwwKwwKKKKwwvK",
    "KwwKKKKKwKwwvK",
    ".KwwKKKKKwwvK.",
    ".KwwwwwwwwvvK.",
    "..KKwwwvvvKK..",
    "..bbKKKKKKbb..",
    "...bbbbbbbb...",
]
ROUND_FAR = [
    "...KKKK...",
    ".KKwwwwKK.",
    ".KwwwwwwK.",
    "KwKKKKwwwK",
    "KKKKKKKwwK",
    "KKwwKKKwwK",
    "KKwwKKKwvK",
    "KKKKKwKwvK",
    ".KKKKKwvK.",
    ".KKwwvvKK.",
    "..bKKKKb..",
    "...bbbb...",
]


class Fowl(Bust):
    def form(self, m: Mask, *args, **kw) -> Mask:
        return super().form(m & INNER, *args, **kw)


def turn(cx: float, cy: float, deg: float) -> At:
    """(cx, cy)를 원점으로 deg만큼 돌린 자리. 양수면 부리가 들린다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + c * x - s * y, cy + s * x + c * y, *k)


def quill(b: Bust, root: Pt, tip: Pt, w: float, ramp: Ramp, bend: float = 0) -> None:
    """깃 하나. 가운데로 밝은 깃대가 지나고 아래쪽 깃가지가 어둡다. bend는 휜 정도"""
    (x0, y0), (x1, y1) = root, tip
    ln = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    mid = ((x0 + x1) / 2 - uy * bend, (y0 + y1) / 2 + ux * bend)
    low = (x0 + (x1 - x0) * 0.78 - uy * bend * 0.7, y0 + (y1 - y0) * 0.78 + ux * bend * 0.7)
    m = b.form(b.strand([root, mid, low, tip], [w * 0.8, w, w * 0.62, 0.3]), ramp, w, 0.06, INK, soft=1)
    s = curve([root, mid, low])
    side = (XX - mid[0]) * -uy + (YY - mid[1]) * ux
    b.step(m & (side * (1 if ux > 0 else -1) > w * 0.35), ramp, -1)
    b.line([tuple(q) for q in s[:: max(1, len(s) // 5)]], ramp[-1], m)


def plumage(b: Bust, rows: Sequence[tuple[Sequence[Pt], Sequence[Pt], float]], bend: float = 0) -> None:
    """뿌리와 끝을 짝지은 깃의 켜. 금빛과 주황을 번갈아 놓는다"""
    for j, (roots, tips, w) in enumerate(rows):
        for i, (p, q) in enumerate(zip(roots, tips, strict=True)):
            quill(b, p, q, w, AMBER[:4] if (i + j) % 2 else GILT[:4], bend)


def chest(b: Bust) -> None:
    """적갈색 가슴 위로 금빛 목깃이 두 켜 내려온다"""
    m = b.form(area((14, 80, 1), (16, 66), (24, 58), (40, 52), (56, 52), (66, 60), (69, 80, 1)), BAY, 12, 0.04, INK)
    row = np.floor(YY / 6)
    u = (XX + (row % 2) * 4) % 8 - 4
    b.step(m & (np.abs(YY - row * 6 - 4.6 + (u / 4) ** 2 * 3.4) < 0.6), BAY, -1)
    plumage(b, [
        # 깃 끝이 칸 안에서 뾰족하게 끝나야 깃으로 읽힌다
        ([(65, 54), (57, 60), (61, 57)], [(69, 70), (57, 74), (63.6, 73)], 4),
        ([(22, 58), (33, 60), (27, 60)], [(17, 70), (30, 74), (23, 73)], 4),
        ([(66, 44), (64, 50)], [(70, 60), (67.4, 64)], 3.8),
    ])
    # 수건 위로 드러난 목
    b.form(area((27, 40), (58, 38), (64, 52), (54, 62), (32, 62), (25, 52)), GILT[:4], 10, -0.06, INK)


def collar(b: Bust) -> None:
    """목을 감은 흰 수건과 매듭, 푸른 줄이 든 두 끝"""
    # 두 끝이 벌어져 사이로 가슴이 보여야 바지로 보이지 않는다
    for (x0, y0), (x1, y1) in (((48, 62), (54, 80)), ((42, 62), (36, 80))):
        m = b.form(b.strand([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2), (x1, y1)], [4, 5.6, 6]), TOWEL, 5, 0.1, INK, soft=1)
        ln = math.hypot(x1 - x0, y1 - y0)
        run = ((XX - x0) * (x1 - x0) + (YY - y0) * (y1 - y0)) / ln
        for k in (5.6, 8.6):
            b.fill(m & (np.abs(run - k) < 0.7), BL[3])
    wrap = b.form(b.strand([(19, 54), (30, 60), (44, 61.4), (58, 56), (66, 46)], [4.4, 5.6, 6.2, 6, 4.6]), TOWEL, 6, 0.06, INK, soft=2)
    for pts in ([(24, 57), (34, 62), (41, 63)], [(49, 63), (58, 59), (66, 51)], [(50, 58), (57, 54.6), (63, 47)]):
        b.line(pts, TOWEL[1], wrap)
        b.line([(x, y + 1) for x, y in pts], TOWEL[3], wrap)
    knot = b.form(oval(45, 62.6, 5.4, 5), TOWEL, 5, 0.14, INK, soft=1)
    b.line([(42, 61), (45, 63), (47, 66)], TOWEL[1], knot)


def sign(b: Bust, x: float, y: float, rot: float) -> None:
    """팻말의 윗귀퉁이. 글자 자리에는 물결줄만 있다. (x, y)는 윗변의 가운데"""
    at = turn(x, y, rot)
    m = b.form(area(at(-16, 0, 1), at(0, -1), at(15, 0, 1), at(16, 12), at(16, 30, 1), at(-16, 30, 1), at(-15, 12)), BOARD, 4, 0.1, INK, soft=1)
    for v, u0, u1 in ((3, -8, 0), (10, -15, 15), (10.8, -15, -4)):
        b.line([at(u0, v), at((u0 + u1) / 2, v - 0.4), at(u1, v)], BOARD[1], m)
    for v in (6.8, 14):
        # 물결은 모서리를 살려야 글씨처럼 보인다
        pts = [at(u, v + (1.5 if i % 2 else -1.5), 1) for i, u in enumerate(range(-11, 13, 3))]
        b.line(pts, INK, m)
    for u in (-12.6, 12.6):
        px, py = (round(q) for q in at(u, 3))
        if m[py, px]:
            b.px(INK, (px, py))


def comb(b: Bust, at: At, perk: float) -> None:
    """끝이 둥근 다섯 갈래 볏. perk는 빳빳이 선 정도"""
    p = perk
    # 뿌리가 한 판으로 두껍게 이어진다. 갈래마다 따로 세우면 소시지로 보인다
    m = area(
        at(-17, -2), at(-18, -10), at(-21, -18 - p), at(-17, -21 - p), at(-13, -17.6, 1),
        at(-11.6, -26 - p), at(-7.6, -28.6 - p), at(-4, -25 - p), at(-2, -18.6, 1),
        at(0.4, -27 - p * 0.6), at(4, -30 - p * 0.4), at(7.4, -27 - p * 0.6), at(9, -18, 1),
        at(13, -24 - p), at(17, -26 - p), at(19, -22 - p), at(17.6, -13.6, 1),
        at(22, -16 - p), at(26, -16 - p), at(26, -11 - p), at(20, -3), at(4, -2),
    )
    b.form(m, CREST, 6, 0.04, INK, soft=2)
    # 갈래마다 뿌리로 흐르는 결
    for u, v, du in ((-16, -10, -2), (-7, -13, -1), (4, -14, 0), (13, -12, 2.4), (19, -7, 4)):
        b.line([at(u + 1.6, v + 3), at(u + 1.8 + du * 0.6, v - 5)], CREST[1], m)
        b.line([at(u - 0.6 + du * 0.4, v - 3), at(u - 1 + du, v - 11)], CREST[3], m)


def beak(b: Bust, at: At, gape: bool) -> None:
    if gape:
        low = area(at(-8, 14), at(-19, 19), at(-29, 20, 1), at(-24, 25), at(-14, 26), at(-5, 21))
        gap = area(at(-8, 4), at(-22, 5), at(-32, 7, 1), at(-27, 20, 1), at(-15, 21), at(-4, 17))
        b.sep(low, INK)
        b.fill(gap, RED[0], INNER)
        b.sep(gap, INK)
        b.form(area(at(-9, 13), at(-17, 12), at(-24, 15), at(-20, 20), at(-8, 19)), ROSE, 4, 0.1, clip=gap, soft=1)
        b.form(low, HORN[:4], 5, 0.06, INK, soft=1)
        up = area(at(-11, -2), at(-19, -7), at(-29, -4), at(-37, 4), at(-37, 10, 1), at(-29, 7), at(-19, 6.6), at(-9, 8), at(-7, 3))
    else:
        b.form(area(at(-9, 9), at(-20, 11), at(-28, 11), at(-24, 16), at(-14, 17), at(-7, 15)), HORN[:4], 5, 0, INK, soft=1)
        up = area(at(-10, 0), at(-18, -4), at(-28, -1), at(-36, 8), at(-36.4, 17, 1), at(-30, 12), at(-19, 10.6), at(-8, 12), at(-7, 5))
    # 낯과 만나는 자리까지 먹선을 두르면 두 눈 사이에 금이 간다
    m = b.form(up, HORN, 8, 0.06, INK, soft=2)
    b.sep(m, RED[0], oval(*at(-6, 0), 10, 11))
    b.line([at(-15, -1.6), at(-19, -2.4), at(-27, 0)] if not gape else [at(-15, -4), at(-19, -5), at(-27, -3)], WHITE, m)
    b.line([at(-23, 3.6), at(-21, 2.6), at(-19, 3.8)], INK, m)
    b.line([at(-22, 4.6), at(-20, 4.4)], HORN[0], m)
    if not gape:
        # 꾹 다물어 처진 입꼬리
        b.line([at(-9, 12.6), at(-6, 14), at(-4.6, 17)], INK)


def wattle(b: Bust, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    m = b.form(b.strand(pts, rr), CREST, 5, 0.02, INK, soft=1)
    (x0, y0), (x1, y1), (x2, y2) = pts
    b.line([(x0 - 1.4, y0 + 2), (x1 - 2, y1), (x2 - 2, y2)], CREST[3], m)
    b.line([(x1 + 1.6, y1 - 1), (x2 + 1.6, y2)], CREST[1], m)


def head(b: Bust, at: At, glad: bool) -> None:
    # 뒤통수의 금빛 깃. 이마까지 올리면 머리띠로 보인다
    b.form(area(at(-2, -10), at(12, -14), at(22, -6), at(23, 6), at(18, 15), at(6, 19), at(-8, 14)), GILT, 12, 0.02, INK)
    puff = 1 if glad else 0
    roots = [at(13, -4), at(14, 1), at(12, 6)]
    tips = [at(28 + puff, 7 - puff), at(28 + puff, 17 - puff), at(24.6, 24)]
    for i in (2, 1, 0):
        quill(b, roots[i], tips[i], 3.8, AMBER[:4] if i % 2 else GILT[:4], -1.6)
    comb(b, at, 1.4 if glad else 0)
    face = b.form(area(at(-16, -4), at(-10, -13), at(2, -15.6), at(13, -11), at(16.4, 1), at(12, 12), at(1, 17), at(-11, 14)), MASK, 13, 0.06, RED[0])
    # 오톨도톨한 살결
    for u, v in ((9, 9), (12, 5), (5, 13), (0, 14), (8, 14), (13, 0), (-3, -11), (3, -12)):
        x, y = (round(q) for q in at(u, v))
        b.step((np.hypot(XX - x, YY - y) < 1.1) & face, MASK, -1)
    if glad:
        for u, v, w in ((9, 11.4, 4.4),):
            x, y = at(u, v)
            b.fill(oval(x, y, w, 2.4), ROSE[1], face)
            b.fill(oval(x - 0.6, y - 0.5, w - 1.2, 1.5), ROSE[2], face)
    b.form(oval(*at(17, 12.4), 4.4, 6), TOWEL, 5, 0.12, INK, soft=1)


def eyes(b: Bust, at: At, glad: bool) -> None:
    for rows, u, v in ((ROUND_FAR, -14, -5), (ROUND, 3.4, -3)) if glad else ((TIRED_FAR, -13, -4), (TIRED, 4, -2.6)):
        x, y = at(u, v)
        b.grid(round(x) - len(rows[0]) // 2, round(y) - len(rows) // 2, rows, EYE)


def normal() -> Bust:
    b = Fowl()
    at = turn(41, 31, 0)
    chest(b)
    collar(b)
    sign(b, 15, 56, -5)
    head(b, at, False)
    beak(b, at, False)
    wattle(b, [at(-13, 17), at(-15, 22), at(-15, 26)], [3, 4.8, 4.4])
    wattle(b, [at(-4, 17), at(-4.4, 23.4), at(-4, 28)], [3, 5.6, 5])
    eyes(b, at, False)
    return b


def glad() -> Bust:
    """소리가 한 톨 나와 제가 놀랐다"""
    b = Fowl()
    at = turn(41, 34, 9)
    chest(b)
    collar(b)
    head(b, at, True)
    beak(b, at, True)
    wattle(b, [at(-10, 25), at(-10, 29), at(-8.6, 32)], [2.6, 4.2, 3.8])
    wattle(b, [at(-1, 21), at(0, 27), at(2, 31)], [3, 5, 4.6])
    eyes(b, at, True)
    # 놀라서 번쩍 든 날개 끝
    for tip in ((17, 59), (2, 63), (11, 55), (5.6, 57)):
        quill(b, (14, 73), tip, 3.6, VANE)
    b.form(area((5, 80, 1), (7, 70), (13, 66), (20, 69), (24, 80, 1)), BAY, 6, 0.1, INK, soft=1)
    b.line([(10, 70), (13, 71.6), (16, 70)], BAY[1])
    # 수염볏 사이로 비친 수건의 흰 점을 덮는다
    speck = b.on & (np.array(b.a[:, :, :3]).min(-1) > 150) & oval(31, 57, 6, 5)
    b.fill(speck, INK)
    # 막 튀어나온 소리 한 톨
    b.grid(3, 6, [
        "...KKKKK.",
        "...KyyyyK",
        "...KyKKoK",
        "...KyK.K.",
        ".KKKyK...",
        "KyyyyK...",
        "KywyoK...",
        "KyyooK...",
        ".KKKK....",
    ], {"K": INK, "y": BR[3], "w": WHITE, "o": BR[2]})
    for x, y in ((1, 19), (14, 9), (7, 2)):
        b.px(FI[4], (x, y))
    return b


def main() -> None:
    put("dawncock", [("normal", normal), ("glad", glad)], book="faces_roostyard")


if __name__ == "__main__":
    main()
