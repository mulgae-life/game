"""강 건너 악어의 대화창 얼굴.

실행: python3 tools/art/face_weepcroc.py [--preview 폴더]
결과: public/assets/face_weepcroc.png(72x72, normal·real), sheets/faces_crocriver.json(표정 순서)
색과 장식은 den_crocriver.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from faces_boss import BL, BR, HA, IV, LE, P, PA, RED, RO, ROSE, ST, WA, WHITE, XX, YY, Bust, Mask, Ramp, area, grow, oval, put
from pix import INK

Pt = Sequence[float]

HIDE = [LE[0], LE[1], LE[2], LE[3], P["grass"][5]]
HIDE_FAR = [LE[0], LE[0], LE[1], LE[2]]
PLATE = [PA[0], PA[1], PA[2], PA[3], IV[3]]
STONE = [RO[1], RO[2], RO[3], RO[4], RO[5]]
MOSS = [LE[1], LE[2], LE[3], LE[4]]
CREPE = [INK, HA[0], HA[1], HA[2]]
CLOTH = [IV[1], IV[2], IV[3], WHITE]
CHINA = [ST[2], ST[3], ST[4], WHITE]
CLAW = [IV[1], IV[2], IV[3]]
TEAR = [BL[2], BL[3], BL[4], WHITE]
SNOT = [WA[3], WA[4], P["foxfire"][3], WHITE]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

# K 테두리와 눈동자, w 흰자, v 흰자의 그늘, g·G 눈꺼풀, B·b 고인 눈물
EYE = {"K": INK, "w": WHITE, "v": IV[2], "g": LE[4], "G": LE[3], "B": BL[4], "b": BL[3]}
COY = [
    "....KKKKKKKK....",
    "..KKggggggggKK..",
    ".KgggggggggggGK.",
    ".KggggggggggGGK.",
    "KKKKKKgggggggGGK",
    "KwKKKKKKKgggGGGK",
    "KwKKKKKwwKKKKGGK",
    "KwKwwKKwwwwwKKKK",
    "KwKwKKKwwwwwwvvK",
    "KwKKKKKwwwwwvvvK",
    "KBBKKKBBBwwBBBBK",
    ".KBBBBBBBBBBBBK.",
    ".KbbBBBBBBBBbbK.",
    "..KKbbbbbbbbKK..",
    "....KKKKKKKK....",
]
COY_FAR = [
    "...KKKKKK...",
    ".KKggggggKK.",
    ".KggggggggK.",
    "KggggggKKKKK",
    "KggggKKKKwwK",
    "KgKKKKKKwwwK",
    "KKKwwKKwwwvK",
    "KwKwKKKwwwvK",
    "KwKKKKKwwvvK",
    "KBBKKKBBBBBK",
    ".KBBBBBBBbK.",
    "..KbbbbbbK..",
    "...KKKKKK...",
]
WET = [
    ".....KKKKKKK.....",
    "...KKwwKKgggKK...",
    "..KwwwwwwKKgggK..",
    ".KwwKKKKKwwKKggK.",
    ".KwKKKKKKKwwwKgK.",
    "KwKKwwwKKKKwwwKKK",
    "KwKwwwwKKKKwwwwvK",
    "KwKwwwwKKKKwwwwvK",
    "KwKKwwKKKKKwwwvvK",
    "KwKKKKKKwwKwwwvvK",
    "KBKKKKKKwwKwBBvvK",
    "KBwKKKKKKKBBBBBBK",
    ".KBwwKKKKBBBwwBK.",
    ".KBBBwwBBBwwBBBK.",
    "..KbbBBBBBBBbbK..",
    "...KKbbbbbbbKK...",
    ".....KKKKKKK.....",
]
WET_FAR = [
    "....KKKKK....",
    "..KKgKKwwKK..",
    ".KggKwwwwwwK.",
    ".KgKKKKKwwwK.",
    "KKKKKKKKKwwvK",
    "KwKwwwKKKwwvK",
    "KwKwwwKKKwwvK",
    "KwKKwKKKKwvvK",
    "KwKKKKwwKwvvK",
    "KBKKKKwwKBBvK",
    "KBwBBBBBBwBBK",
    ".KBBwwwwBBBK.",
    ".KKbBBBBBbKK.",
    "...KKKKKKK...",
]


def shrink(m: Mask, n: int) -> Mask:
    for _ in range(n):
        m = ~grow(~m)
    return m


# ---------------------------------------------------------------- 몸
def scales(b: Bust, m: Mask, w: int = 10, h: int = 7, off: float = 0) -> None:
    """늙은 가죽의 우둘투둘한 결. 가장자리는 비운다"""
    inner = shrink(m, 2)
    row = np.floor((YY + off) / h)
    du = (XX + (row % 2) * w / 2) % w - w // 2
    dv = YY + off - row * h
    b.step(inner & (dv == 4) & (abs(du) <= 2), HIDE, -1)
    b.step(inner & (dv == 3) & (abs(du) == 3), HIDE, -1)


def boulder(b: Bust, x: float, y: float, r: float, seed: int) -> None:
    """등에서 자란 이끼 낀 바위"""
    rng = np.random.default_rng(seed)
    q = [(x + r * k * math.cos(t), y + r * k * math.sin(t)) for t, k in zip(np.linspace(0, math.tau, 8, endpoint=False), rng.uniform(0.9, 1.12, 8))]
    m = area(*q) & INNER
    b.form(m, STONE, r * 0.9, 0.04, INK)
    b.line([(x - r * 0.1, y), (x + r * 0.25, y + r * 0.4), (x + r * 0.1, y + r * 0.8)], RO[1], m)
    cut = y - r * 0.1 + np.sin(XX * 1.1 + seed) * 1.6 + np.sin(XX * 0.45 + seed * 2) * 1.8
    cap = m & (YY < cut)
    b.form(cap, MOSS, 4, 0.1, soft=1)
    b.fill(cap & ~np.roll(cap, -1, 0), LE[1], m)


def reed(b: Bust, x: float, y: float) -> None:
    for dx, dy in ((-6, -8), (5, -8), (-0.6, -13)):
        b.form(b.strand([(x, y), (x + dx * 0.4, y + dy * 0.6), (x + dx, y + dy)], [1.5, 1.6, 0.6]) & INNER, MOSS[1:], 2, 0.1, INK, soft=1)


def back(b: Bust) -> None:
    """등의 바위와 어깨"""
    reed(b, 62.6, 24)
    boulder(b, 61, 30, 8.6, 7)
    boulder(b, 65, 45, 7, 3)
    m = area((30, 80, 1), (34, 50), (52, 44), (64, 51), (70.4, 62), (71, 80, 1)) & INNER
    b.form(m, HIDE, 12, 0, INK)
    scales(b, m)


def shawl(b: Bust) -> None:
    """목의 흰 멱과 어깨에 걸친 검은 숄"""
    th = area((24, 80, 1), (27, 60), (30, 50), (50, 50), (46, 80, 1))
    b.form(th, PLATE, 9, -0.05, INK)
    for y in (62, 69):
        b.line([(25, y), (31, y + 1.6), (38, y + 1)], PA[0], th)
    m = area((36, 80, 1), (32, 64), (34, 54), (46, 50), (58, 49), (66, 56), (69, 66), (69.4, 80, 1))
    b.form(m, CREPE, 9, 0.14, INK)
    inner = shrink(m, 2)
    x, y = XX.astype(int), YY.astype(int)
    b.fill(inner & (x % 4 == 0) & (y % 4 == 0), HA[3])
    b.fill(inner & (x % 4 == 2) & (y % 4 == 2), HA[2])


# ---------------------------------------------------------------- 얼굴
def fang(b: Bust, x: float, y: float, h: float, w: float = 2.4) -> None:
    """h가 음수면 아래턱에서 솟은 이"""
    m = area((x - w, y, 1), (x + w, y, 1), (x + w * 0.2, y + h, 1))
    b.sep(m, INK)
    b.fill(m, IV[3])
    b.fill(m & (XX > x + w * 0.3), IV[2])
    b.fill(m & (XX < x - w * 0.2), WHITE)


def nostril(b: Bust, x: float, y: float, r: float) -> None:
    b.form(oval(x, y, r, r * 0.86), HIDE, r, 0.16, INK, soft=1)
    b.fill(oval(x - 0.6, y - 0.2, r * 0.48, r * 0.36), INK)


def brow(b: Bust, pts: Sequence[Pt], r: Sequence[float]) -> None:
    b.form(b.strand(pts, r) & INNER, CLOTH, 3, 0.12, INK, soft=1)


def strap(b: Bust, *paths: Sequence[Pt]) -> None:
    """눈물받이 종지를 귀 뒤로 묶은 붉은 끈"""
    for q in paths:
        m = b.strand(q, [1.1] * len(q)) & b.on
        b.sep(m, INK)
        b.fill(m, RED[2])


def teacup(b: Bust, x: float, y: float) -> None:
    m = area((x - 7.4, y, 1), (x - 6.4, y + 4.6), (x - 3, y + 8.2), (x + 3, y + 8.2), (x + 6.4, y + 4.6), (x + 7.4, y, 1))
    b.form(m, CHINA, 5, 0.06, INK)
    b.line([(x - 5.4, y + 4.6), (x, y + 5.6), (x + 5.4, y + 4.6)], BL[2], m)
    rim = oval(x, y, 7.6, 2.4)
    b.sep(rim, ST[1], m)
    b.sep(rim, INK, ~m)
    b.fill(rim, WHITE)
    b.fill(rim & (XX > x + 3) & (YY > y), ST[4])
    b.fill(oval(x, y + 0.2, 5.6, 1.4), BL[4])
    b.fill(oval(x, y + 0.2, 5.6, 1.4) & (YY < y), BL[3])


def stream(b: Bust, pts: Sequence[Pt], r: Sequence[float], ramp: Ramp = TEAR, edge: str = BL[1]) -> Mask:
    return b.form(b.strand(pts, r) & INNER, ramp, 2.6, 0.12, edge, soft=1)


def drop(b: Bust, x: int, y: int) -> None:
    b.grid(x, y, ["..K..", ".KBK.", "KBBbK", "KwBbK", "KBbbK", ".KKK."], {"K": INK, "b": BL[3], "B": BL[4], "w": WHITE})


# ---------------------------------------------------------------- 손수건
def flower(b: Bust, x: int, y: int, c: str, m: Mask) -> None:
    for i, j in ((0, -1), (-1, 0), (1, 0), (0, 1), (1, 1), (-1, -1), (1, -1), (-1, 1), (0, -2), (0, 2), (-2, 0), (2, 0)):
        if 0 <= y + j < 72 and m[y + j, x + i]:
            b.px(c, (x + i, y + j))
    if y < 72:
        b.px(BR[3], (x, y))


def hanky(b: Bust, pts: Sequence[Pt], folds: Sequence[Sequence[Pt]], blooms: Sequence[tuple[int, int, str]]) -> None:
    m = area(*pts) & INNER
    b.form(m, CLOTH, 5, 0.14, INK)
    for q in folds:
        b.line(q, IV[1], m)
    below = np.vstack([m[1:], m[-1:]])
    hem = m & ~(below & np.roll(m, 1, 1) & np.roll(m, -1, 1) & np.roll(m, 1, 0))
    b.fill(hem, ROSE[2])
    for x, y, c in blooms:
        flower(b, x, y, c, m & ~hem)


def fist(b: Bust, x: float, y: float) -> None:
    """손수건을 움켜쥔 주먹. 손가락 셋이 앞으로 감긴다"""
    b.form(b.strand([(x + 6, y + 2), (x + 13, y + 9), (x + 19, y + 18)], [5.4, 6.4, 7]) & INNER, HIDE, 7, 0, INK, soft=1)
    b.form(oval(x + 3, y + 1, 6.6, 6) & INNER, HIDE, 6, 0, INK, soft=1)
    for j in (4.4, 0.4, -3.6):
        nail = b.strand([(x - 4, y + j), (x - 9.4, y + j + 1)], [1.7, 0.9]) & INNER
        b.form(nail, CLAW, 2, 0.2, INK, soft=1)
        b.form(b.strand([(x + 3, y + j - 0.6), (x - 3, y + j)], [2.4, 2.3]) & INNER, HIDE, 3, 0.14, INK, soft=1)


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Bust()
    back(b)
    shawl(b)
    # 아래턱
    jaw = area((5, 42), (5, 50), (11, 55.4), (26, 56), (42, 56.4), (54, 52), (62, 43), (63.4, 32, 1), (58, 32, 1), (40, 42)) & INNER
    b.form(jaw, PLATE, 9, 0, INK)
    # 눈두덩은 두개골 뒤에서 솟는다
    b.form(oval(22, 18.6, 8.6, 9), HIDE_FAR, 8, 0.12, INK)
    skull = area((22, 26), (30, 17), (44, 12), (56, 18), (62, 30), (61.6, 41), (52, 48), (36, 46), (24, 42))
    snout = area((36, 25), (24, 28), (14, 25.6), (5, 25), (1.6, 31), (1.8, 39), (6, 44), (14, 45), (22, 42.6), (34, 45), (46, 44), (48, 32))
    lip = [(2.4, 42), (8, 45), (14, 45.6), (22, 43), (33, 46), (45, 46.6), (54, 43.6), (59, 37), (59.6, 32)]
    # 입꼬리까지 턱의 밝은 살이 따라 올라가야 웃는 입이 또렷하다
    head = (skull | snout) & INNER & ~area((45, 46.6), (54, 43.6), (59, 37), (59.6, 32, 1), (71, 32, 1), (71, 60, 1), (45, 60, 1))
    b.form(head, HIDE, 12, 0.05, INK)
    scales(b, head & (YY > 27), off=2)
    b.line([(11, 28), (16, 30.4), (24, 30)], LE[4], head)
    b.fill(b.strand(lip, [1.1] * len(lip)), INK, head | jaw)
    # 우는 눈과 엇갈리게 도톰히 올라온 웃는 볼
    b.form(oval(52.6, 37.6, 5.4, 5), HIDE[2:], 5, 0.02, clip=head, soft=1)
    b.line([(56.6, 31.6), (59.6, 31), (62, 32.4)], INK, head)
    b.form(oval(53.4, 38, 3, 1.9), [ROSE[1], ROSE[2]], 3, 0.1, clip=head, soft=1)
    for x, y, h in ((7, 45, 7), (30, 46, 6.4), (40, 47, 7), (49, 45, 5.4)):
        fang(b, x, y, h)
    for x, y in ((35, 46.6), (45, 47)):
        fang(b, x, y, -5, 2)
    nostril(b, 13, 24, 3.6)
    nostril(b, 5.6, 26, 4.4)
    # 눈
    b.form(oval(43.4, 20, 10.6, 10.4), HIDE, 9, 0.1, INK)
    b.grid(16, 13, COY_FAR, EYE)
    b.grid(35, 13, COY, EYE)
    brow(b, [(29, 7), (21, 9), (12, 14)], [2.2, 2.6, 1.2])
    brow(b, [(35, 6), (45, 8), (56, 15)], [2.6, 3.4, 1.4])
    strap(b, [(48, 34), (55, 29), (60, 22)], [(36, 34), (32, 30)])
    teacup(b, 42, 33.4)
    stream(b, [(41.6, 27), (41.6, 33)], [1, 1.6])
    stream(b, [(19, 25), (18, 31), (17.6, 35)], [0.9, 1.6, 2.2])
    # 손수건으로 입을 가렸지만 웃음이 옆으로 샌다
    hanky(b, [(1, 37, 1), (7, 40.4), (13, 36, 1), (20, 40), (29, 36.6, 1), (27, 45), (29, 53, 1), (20, 60), (25, 73, 1), (24, 80, 1), (5, 80, 1), (4, 73, 1), (9, 60), (1, 54, 1), (3, 46)],
          [[(9, 47), (12, 57)], [(18, 44), (16, 56)], [(25, 50), (19, 57)], [(8, 66), (6, 71)]], [(6, 45, RED[2]), (14, 43, P["purple"][2]), (22, 46, RED[2]), (14, 51, RED[2])])
    fist(b, 14, 60.6)
    return b


def real() -> Bust:
    b = Bust()
    back(b)
    shawl(b)
    # 울먹이느라 턱이 떨린다. 입꼬리가 처져 웃던 입과 반대로 휜다
    jaw = area((4, 48), (3.4, 56), (10, 61), (27, 60), (43, 61.4), (56, 57), (58, 48), (40, 46)) & INNER
    b.form(jaw, PLATE, 9, 0, INK)
    head = area((22, 24), (30, 17), (44, 11), (56, 17), (62, 30), (61.4, 44), (56, 54), (50, 52), (40, 42), (28, 38), (16, 40), (9, 46.6), (3, 44), (1.4, 37), (1.6, 29), (5, 24), (14, 24), (20, 26)) & INNER
    b.form(head, HIDE, 12, 0.05, INK)
    scales(b, head & (YY > 27), off=2)
    maw = area((9.6, 47.6), (16, 41), (28, 39), (40, 43), (49, 52), (53, 55.6, 1), (43, 53.6), (36, 55), (27, 52.6), (18, 54.6), (10, 53))
    b.sep(maw, INK)
    b.fill(maw, RED[0])
    b.form(oval(30, 54, 12, 5.6, 6), ROSE, 4, 0.1, INK, clip=maw, soft=1)
    for x, y, h in ((23.4, 39.6, 6.4), (31.6, 40, 6.4), (43.6, 46, 5)):
        fang(b, x, y, h)
    for x, y in ((14, 54), (22, 53.6), (39, 54.6)):
        fang(b, x, y, -5, 2)
    b.line([(52, 57), (55, 57.4), (58, 55)], INK, head | jaw)
    b.form(oval(21.6, 16, 8.8, 9.6), HIDE_FAR, 8, 0.12, INK)
    b.form(oval(43.4, 18.6, 11, 10.8), HIDE, 9, 0.1, INK)
    b.grid(15, 9, WET_FAR, EYE)
    b.grid(35, 11, WET, EYE)
    nostril(b, 12.4, 22.6, 3.4)
    nostril(b, 5.6, 25, 4.4)
    brow(b, [(29, 3), (21, 5.4), (12, 11)], [2.2, 2.6, 1.2])
    brow(b, [(35, 3), (45, 5), (57, 13)], [2.6, 3.4, 1.4])
    strap(b, [(48, 34), (55, 29), (61, 22)], [(37, 34), (32, 31)])
    # 종지가 받아 내지 못하고 넘친다
    stream(b, [(49, 25.4), (52.4, 31), (56.6, 38), (56.4, 47), (58.4, 57)], [1.2, 1.8, 2.4, 1.8, 2.8])
    stream(b, [(20, 23), (19, 29), (16, 36), (16, 42)], [1.4, 2.2, 2, 2.6])
    teacup(b, 43, 34)
    stream(b, [(43, 27), (43, 33)], [2.4, 3])
    stream(b, [(36.8, 34.6), (35.8, 37), (36, 42)], [1, 1.2, 1.9])
    stream(b, [(5, 27), (4.6, 34), (6, 41), (5.4, 50)], [1.4, 2.2, 1.7, 2.8], SNOT, WA[1])
    drop(b, 3, 11)
    drop(b, 63, 4)
    # 쥐어짠 손수건
    hanky(b, [(1, 62, 1), (8, 64), (14, 62.4, 1), (26, 65), (26, 80, 1), (1, 80, 1), (4, 70)], [[(12, 65), (14, 72)]], [(8, 68, RED[2])])
    fist(b, 22.6, 68)
    return b


if __name__ == "__main__":
    put("weepcroc", [("normal", normal), ("real", real)], book="faces_crocriver")
