"""떡 찧는 토끼의 대화창 얼굴.

실행: python3 tools/art/face_moonhare.py [--preview 폴더]
결과: public/assets/face_moonhare.png(72x72, normal·smile), sheets/faces_moonmill.json(표정 순서)
색과 장식은 몸 그림(den_moonmill.py의 왕)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FF, FI, IV, N, PA, RED, ROSE, ST, TE, WHITE, XX, YY, Bust, Mask, area, oval, put
from pix import INK, PAL

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

GLOW = PAL["glow"][0]
PUR = PAL["purple"]
FUR = [ST[2], ST[3], ST[4], WHITE]
CLOTH = [IV[1], IV[2], IV[3], WHITE]
RICE = [IV[1], IV[2], IV[3]]
PINK = [ROSE[1], ROSE[2]]
JOGORI = [BR[1], BR[2], BR[3], FI[4], WHITE]
JADE = [TE[1], TE[2], TE[3], FF[3]]
WOOD = [DI[0], DI[1], DI[2], DI[3], DI[4]]
ENDGRAIN = [PA[1], PA[2], PA[3], IV[3]]
RIBBON = [RED[1], RED[2], RED[3]]
INNER = (XX > 0) & (XX < N - 1) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

EYE = {"K": INK, "w": WHITE, "v": ST[4], "V": ST[3], "D": RED[0], "d": RED[1], "r": RED[2], "R": RED[3], "g": ST[1], "p": ROSE[2], "b": BL[4], "B": BL[3]}
# 붉고 큰 눈. 눈동자가 왼쪽으로 쏠리고 아래에 물기가 고였다
SORRY = [
    ".....KKKKKK....",
    "...KKKKKKKKKK..",
    "..KKDDDDDDwKKK.",
    ".KKDDDDDDDDwwKK",
    ".KDwwwDKKDDwwwK",
    "KKdwwwKKKKddwwK",
    "KddwwwKKKKddwwK",
    "KddddKKKKKddwwK",
    "KrrddKKKKwrrwwK",
    "KrrrrdKKwwrrwvK",
    "KRrrrrrrrrrwwvK",
    ".KRRrrrrrRRwvK.",
    ".KwRRRRRRRwvvK.",
    "..KKwwRRwwvKK..",
    "....KKKKKKK....",
]
SORRY_FAR = [
    "...KKKKK...",
    ".KKKKKKKKK.",
    ".KDDDDDDwKK",
    "KDwwDKKDDwK",
    "KdwwKKKKdwK",
    "KdwwKKKKdwK",
    "KddKKKKKdwK",
    "KrrdKKKwrwK",
    "KrrrdKwwrvK",
    "KRrrrrrrRvK",
    ".KRRRRRRwK.",
    ".KwwRRwwvK.",
    "..KKKKKKK..",
]
# 활짝 웃어 감긴 눈
GLAD = [
    "....KKKKKK....",
    "..KKKKKKKKKK..",
    ".KKKKKKKKKKKK.",
    "KKKK......KKKK",
    "KKK........KKK",
    "KK..........KK",
]
GLAD_FAR = [
    "...KKKK...",
    ".KKKKKKKK.",
    "KKKK..KKKK",
    "KK......KK",
    "KK......KK",
]
TEAR = ["...K...", "..KbK..", "..KbK..", ".KwbbK.", "KwwbbBK", "KwbbbBK", "KbbbBBK", ".KBBBK.", "..KKK.."]
TEAR_FAR = ["..K..", ".KbK.", ".KbK.", "KwbBK", "KwbBK", "KbBBK", ".KKK."]


class Hare(Bust):
    def form(self, m: Mask, *args, **kw) -> Mask:
        return super().form(m & INNER, *args, **kw)


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> At:
    """(cx, cy) 둘레로 기울여 옮기는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


def near(p: Pt) -> tuple[int, int]:
    return round(p[0]), round(p[1])


# ---------------------------------------------------------------- 옷과 소품
def coat(b: Bust) -> None:
    """옅은 노란 저고리. 흰 동정과 옥빛 깃"""
    m = b.form(area((8, 82, 1), (13, 68), (22, 60), (36, 57), (52, 58), (62, 62), (68, 70), (70, 82, 1)), JOGORI, 11, 0.02, INK)
    for q in ([(60, 63), (58, 69), (60, 76)], [(65, 67), (64, 74)]):
        b.line(q, JOGORI[0], m)
        b.line([(x - 1, y) for x, y in q], JOGORI[3], m)
    b.form(b.strand([(55, 57), (48, 65), (38, 74)], [3.6, 3.4, 3]), JADE, 3.4, 0.06, INK, soft=1)
    b.form(b.strand([(53, 57), (46, 64), (37, 72)], [1.7, 1.7, 1.6]), CLOTH[1:], 2, 0.2, INK, soft=1)
    b.form(b.strand([(27, 58), (31, 65), (36, 72)], [1.7, 1.7, 1.6]), CLOTH[1:], 2, 0.2, INK, soft=1)


def bow(b: Bust, x: float, y: float) -> None:
    """붉은 고름의 고"""
    b.form(b.strand([(x, y), (x + 1, y + 10)], [2, 2.6]), RIBBON, 2.6, 0.05, INK, soft=1)
    b.form(oval(x + 5.6, y - 1, 5, 3.2, -14), RIBBON, 3, 0.1, INK, soft=1)
    b.form(oval(x, y, 2.8, 2.8), RIBBON, 2.8, 0.15, INK, soft=1)


def maul(b: Bust) -> None:
    """품에 안은 떡메의 머리. 때리는 면이 왼쪽을 본다"""
    m = b.form(area((12, 57, 1), (34, 57, 1), (38, 62), (39, 70), (38, 82, 1), (12, 82, 1)), WOOD, 9, 0.06, INK)
    for y in (62, 66, 70):
        b.line([(20, y), (30, y + 0.6), (39, y)], WOOD[1], m)
    b.line([(24, 60), (32, 60)], WOOD[4], m)
    r = b.form(b.strand([(22, 55.6), (24, 65), (23, 78)], [2.4, 2.4, 2.4]), PA[:3], 2.6, 0.1, INK, soft=1)
    b.fill(r & (np.floor(YY) % 4 < 1), PA[0])
    d = b.form(oval(11.4, 68, 9.6, 11.4), ENDGRAIN, 8, 0.14, INK)
    for k in (0.8, 0.5):
        b.fill(d & oval(11.4, 68, 9.6 * k, 11.4 * k) & ~oval(11.4, 68, 9.6 * k - 1.1, 11.4 * k - 1.1), DI[4])
    b.line([(17, 60), (15, 63)], DI[3], d)


def cake(b: Bust, x: float, y: float, r: float) -> None:
    """둥글넓적한 흰 떡. 가운데에 사과의 꽃점이 찍혔다"""
    # 흰 털손과 갈리도록 털보다 누르스름하다
    b.form(oval(x, y, r, r * 0.76, -6), RICE, 7, 0.16, INK)
    i, j = near((x, y - 1))
    for u, v in ((0, -2), (0, 2), (-2, 0), (2, 0)):
        b.px(PUR[3], (i + u, j + v), (i + u + 1, j + v), (i + u, j + v + 1), (i + u + 1, j + v + 1))
    b.px(BR[2], (i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1))


def paw(b: Bust, x: float, y: float, r: float, lines: Sequence[Sequence[Pt]]) -> None:
    m = b.form(oval(x, y, r, r * 0.92), FUR, r, 0.24, INK, soft=2)
    for q in lines:
        b.line(q, ST[2], m)


# ---------------------------------------------------------------- 머리
def ear(b: Bust, pts: Sequence[Pt], w: Sequence[float], inner: Sequence[Pt], iw: Sequence[float], bias: float) -> None:
    m = b.form(b.strand(pts, w), FUR, 7, bias, INK)
    q = b.strand(inner, iw) & m
    b.form(q, PINK, 4, 0.25, soft=1)


def skull(b: Bust, h: At) -> Mask:
    m = area(*(h(*q) for q in ((14.6, 20), (28, 13), (43, 13.6), (54, 21), (58.6, 33), (58.6, 44), (52, 54), (39, 58.4), (25, 58.4), (14.6, 53), (10, 43), (10, 29))))
    return b.form(m, FUR, 15, 0.24, INK)


def blush(b: Bust, h: At, m: Mask) -> None:
    b.fill(oval(*h(49, 45), 5.6, 3.8, -6) & m, ROSE[2])
    for i in (-2.4, 0.8):
        x, y = h(49 + i, 45)
        b.line([(x, y + 1.8), (x + 2, y - 1.8)], ROSE[1], m)
    b.fill(oval(*h(12.4, 45), 3, 3) & m, ROSE[2])


def muzzle(b: Bust, h: At, grin: bool) -> None:
    """볼록한 두 뺨과 분홍 코, 큼직한 앞니 둘"""
    if grin:
        q = area(*(h(*p) for p in ((14, 49, 1), (26, 51), (40, 48, 1), (39, 56), (33, 61.6), (24, 62), (16.4, 57)))) & INNER
        b.sep(q, INK)
        b.fill(q, RED[0])
        b.form(oval(*h(26, 61), 8.4, 4.4), PINK, 4, 0.1, clip=q, soft=1)
    for x, rx, ry in ((36, 9.6, 7), (20, 8, 6.6)):
        x, y = h(x, 45)
        b.form(oval(x, y, rx, ry), FUR, 7, 0.34, ST[3], soft=2)
    x, y = near(h(27.6, 44))
    b.fill((XX >= x - 3) & (XX <= x + 3) & (YY >= y - 2) & (YY <= y + 2), WHITE)
    tx, ty = near(h(23.6, 49.6))
    b.grid(tx, ty, ["KKKKKKKKK", "KwwwgwwwK", "KwwwgwwwK", "KwwwgwwwK", "KwwwgwwvK", "KwwvgwvvK", ".KKKKKKK."], EYE)
    # 코 밑에서 갈라진 입술선
    if grin:
        b.line([h(11.6, 47), h(15, 51), h(21, 52), h(27.6, 48.6)], INK)
        b.line([h(27.6, 48.6), h(35, 52), h(41, 50.6), h(45, 45.6)], INK)
    else:
        b.line([h(13.6, 52.6), h(17.6, 51), h(22.6, 51.4), h(27.6, 48.6)], INK)
        b.line([h(27.6, 48.6), h(33, 51.4), h(39, 51), h(43.4, 53)], INK)
    b.line([h(27.6, 42), h(27.6, 49)], INK)
    nx, ny = near(h(27.6, 39))
    b.grid(nx - 5, ny - 3, [
        "..KKKKKKK..",
        ".KnwwnnnnK.",
        ".KnwnnnppK.",
        ".KpnnnppqK.",
        "..KpnppqK..",
        "...KpqqK...",
        "....KKK....",
    ], {"K": ROSE[0], "w": WHITE, "n": GLOW, "p": ROSE[2], "q": ROSE[1]})
    for p, q in ((h(46, 40.4), h(56, 38)), (h(45, 50), h(55, 52))):
        b.line([p, q], ST[2])


def brow(b: Bust, pts: Sequence[Pt], w: float) -> None:
    b.fill(b.strand(pts, [w * 0.7, w, w * 0.6]), ST[1])
    b.line([(x, y - 1) for x, y in pts[:2]], ST[2], b.strand(pts, [w * 0.7, w, w * 0.6]))


def hood(b: Bust, h: At) -> None:
    """이마에 질끈 두른 흰 두건. 단은 옥빛이다"""
    m = b.form(area(*(h(*q) for q in ((9.4, 26.6, 1), (9.4, 19), (17, 10.6), (30, 6), (44, 7), (54.6, 13), (59.4, 22), (58.6, 27, 1), (46, 22.8), (32, 21.4), (19.6, 23)))), CLOTH, 9, 0.1, INK)
    # 매듭으로 모이는 주름. 어두운 골 위에 밝은 마루를 붙인다
    for q in ([(56, 17), (45, 12), (35, 10.6)], [(55, 20), (43, 16.4), (28, 16)], [(12, 21.6), (17, 16.6), (24, 14)]):
        g = b.strand([h(x, y) for x, y in q], [1.4, 1, 0.5]) & m
        b.step(np.roll(g, -1, 0) & m & ~g, CLOTH, 1)
        b.step(g, CLOTH, -1)
    low = m & ~np.roll(m, -2, 0) & (YY > h(30, 14)[1])
    b.fill(low, TE[2])
    b.fill(low & np.roll(low, -1, 0), TE[3])


def knot(b: Bust, h: At, tails: Sequence[Pt]) -> None:
    x, y = h(56.6, 16)
    for (tx, ty), r in zip(tails, (2.9, 2.7)):
        m = b.form(b.strand([(x, y), ((x + tx) / 2, (y + ty) / 2 - 1), (tx, ty)], [1.8, 3, r]), CLOTH, 3, 0.12, INK, soft=1)
        b.line([(x + 2, y), ((x + tx) / 2 + 1, (y + ty) / 2)], CLOTH[0], m)
    b.form(oval(x, y, 4, 3.8), CLOTH, 4, 0.12, INK, soft=1)
    i, j = near((x, y))
    b.px(CLOTH[0], (i - 1, j - 1), (i, j), (i + 1, j + 1))


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    """귀가 축 처지고 눈썹이 팔자다. 떡메를 안고 미안해한다"""
    b = Hare()
    h = turn(0, 34, 36)
    coat(b)
    bow(b, 44, 67)
    maul(b)
    paw(b, 34, 68, 6.4, [[(28, 66), (32, 66.4)], [(28, 70), (32, 70)]])
    ear(b, [(16, 20), (9.6, 29), (7.6, 41), (8.4, 52)], [4.6, 6, 6.2, 4.2], [(11, 28), (8.4, 40), (8.6, 51)], [1.4, 3.4, 1.8], 0.12)
    m = skull(b, h)
    blush(b, h, m)
    muzzle(b, h, False)
    b.grid(14, 26, SORRY_FAR, EYE)
    b.grid(34, 25, SORRY, EYE)
    brow(b, [(26, 21.4), (21, 23), (15.6, 27)], 1.5)
    brow(b, [(35, 21.4), (43, 22.4), (51, 27)], 1.6)
    hood(b, turn(0, 34, 36, 0, -3))
    ear(b, [(54, 18), (60, 27), (63, 40), (61.6, 55)], [4.6, 6.4, 7.4, 5], [(58.4, 27), (61, 40), (60.4, 53)], [2, 4, 2], 0.2)
    knot(b, turn(0, 34, 36, 0, -2.6), [(67.6, 6), (67, 16)])
    return b


def smile() -> Bust:
    """한쪽 귀가 서고 눈물이 맺힌 채 웃는다. 두 손에 떡을 들었다"""
    b = Hare()
    h = turn(-3, 34, 40, 1, 5)
    coat(b)
    m = skull(b, h)
    blush(b, h, m)
    muzzle(b, h, True)
    b.grid(15, 34, GLAD_FAR, EYE)
    b.grid(35, 32, GLAD, EYE)
    brow(b, [(26, 28.6), (21, 29), (17, 31.6)], 1.3)
    brow(b, [(35, 27.4), (43, 27), (51, 30)], 1.4)
    b.grid(47, 36, TEAR, EYE)
    b.grid(12, 37, TEAR_FAR, EYE)
    hood(b, turn(-3, 34, 40, 1, 2.4))
    ear(b, [(55, 20), (61, 29), (63.6, 42), (62, 57)], [4.6, 6.2, 7, 5], [(59.4, 29), (61.6, 42), (61, 55)], [2, 3.8, 2], 0.2)
    # 선 귀는 두건 앞으로 올라온다. 두건 뒤에 두면 끝만 보여 선 줄 모른다
    ear(b, [(13.6, 25.8), (10.4, 17), (8.8, 10), (11, 4.4)], [5.3, 6.4, 6.2, 3], [(13, 21.6), (10.8, 16), (10, 9.6), (11, 6)], [1.8, 3.2, 3.4, 1.6], 0.14)
    knot(b, turn(-3, 34, 40, 1, 2.6), [(67.6, 6), (67.4, 16)])
    cake(b, 14, 64.6, 10.6)
    paw(b, 4.8, 69, 4.8, [[(5, 67), (8, 67.6)]])
    paw(b, 25.6, 69.4, 5.4, [[(21, 67.4), (24, 68)], [(21, 71), (24, 71)]])
    return b


def main() -> None:
    put("moonhare", [("normal", normal), ("smile", smile)], book="faces_moonmill")


if __name__ == "__main__":
    main()
