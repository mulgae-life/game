"""바퀴 대왕의 대화창 얼굴.

실행: python3 tools/art/face_roachking.py [--preview 폴더]
결과: public/assets/face_roachking.png(72x72, normal·flip), sheets/faces_granary.json
색과 장식은 몸 그림(den_granary.py의 바퀴 대왕)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FOX, HA, IV, LA, PA, RED, ROSE, ST, WHITE, XX, YY, Bust, Mask, area, grow, oval, put
from pix import INK, PAL

Pt = tuple[float, float]
At = Callable[..., tuple[float, ...]]
GLOW = PAL["glow"][0]
STRAW = [DI[1], DI[2], DI[4], DI[5]]
CHINA = [ST[2], IV[2], IV[3], WHITE]
SHELL = LA
CLAW = FOX

LEG = {"K": INK, "w": WHITE, "v": IV[2], "l": LA[2], "L": LA[3], "o": LA[4], "a": FOX[2], "s": LA[3], "b": IV[3], "u": BL[3]}
# 거만하게 내리깐 눈
NEAR = [
    "....KKKKKKKK.....",
    "..KKLLLLLLllKK...",
    ".KLoooLLLLLlllK..",
    "KLooLLLLLLLllllK.",
    "KKKKKKKKKKKKKKKKK",
    "KwwKKKKKwwwwwwwKK",
    "KwKwwKKKwwwwwwK.K",
    ".KKwKKKKwwwwwvK..",
    "..KKKKKwwwwvKK...",
    "....KKKKKKKK.....",
]
FAR = [
    "...KKKKKK..",
    ".KKLLLLLlK.",
    "KLooLLLLllK",
    "KLoLLLLLllK",
    "KKKKKKKKKKK",
    "KwKKKKwwwwK",
    "KKwwKKwwwK.",
    ".KwKKKwwvK.",
    "..KKKwwKK..",
    "...KKKK....",
]
# 거적 속에서 내다보는 새끼
PEEK = [
    "...KKKKKK...",
    ".KKbbubbbKK.",
    "KbbubububbvK",
    "KKKKKKKKKKKK",
    "KawwaaawwasK",
    "KawKaaawKasK",
    "KaaaaaaaassK",
    "KaaKKKKaassK",
    "KaaaKKaaassK",
]


def turn(rot: float, piv: Pt, to: Pt) -> At:
    """머리에서 잰 자리를 rot도만큼 돌려 화면에 옮긴다. 셋째 값(모서리 표시)은 그대로 넘긴다"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def at(x: float, y: float, *k: float) -> tuple[float, ...]:
        dx, dy = x - piv[0], y - piv[1]
        return (to[0] + c * dx - s * dy, to[1] + s * dx + c * dy, *k)

    return at


def feeler(b: Bust, pts: Sequence[Pt], far: bool = False) -> None:
    """기름이 자르르한 더듬이. 마디마다 한 단계 어둡다"""
    r = np.linspace(2.7, 1.2, len(pts)).tolist()
    c = SHELL[:3] if far else SHELL[1:]
    m = b.form(b.strand(pts, r), c, 3, 0.08, INK, soft=1)
    s = np.array(pts, float)
    for t in np.linspace(0, len(s) - 1, 10)[1:-1]:
        x, y = (np.interp(t, range(len(s)), s[:, k]) for k in (0, 1))
        b.step(m & (np.hypot(XX - x, YY - y) < 1), SHELL, -1)


def bowl(b: Bust, at: At) -> None:
    """이가 빠져 왕관 꼴이 된 사발. (0, 0)은 굽의 가운데"""
    def poly(*pts: Pt) -> Mask:
        return area(*(at(x, y, 1) for x, y in pts))

    wall = poly((-17, -9), (-15, -15), (-8, -13), (-2, -16), (5, -13), (11, -15.4), (17, -9))
    b.sep(wall, INK)
    b.fill(wall, IV[0])
    m = poly((-7, -1), (-13, -4), (-17, -9), (-18.4, -16), (-13, -11.4), (-10, -14.4), (-6.4, -13.4), (-3, -8), (0.6, -14.4), (5, -13.6),
             (8, -9.4), (11.4, -15), (14.4, -11.4), (18.4, -15.4), (17, -9), (13, -4), (7, -1))
    b.form(m, CHINA, 13, 0.14, INK)
    foot = poly((-7.4, -2), (7.4, -2), (6.4, 2), (-6.4, 2))
    b.form(foot, CHINA[:3], 3, 0.1, INK, soft=1)
    b.line([at(-12, -3.4), at(0, -2.2), at(12, -3.4)], BL[3], m)
    b.line([at(-14.4, -5.4), at(0, -4), at(14.4, -5.4)], BL[2], m)
    for x, y in ((-11.4, -8.4), (3.6, -8), (12, -8.6)):
        cx, cy = (round(v) for v in at(x, y))
        b.px(BL[2], (cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1))
        b.px(BR[3], (cx, cy))
    # 금과 금을 물린 놋쇠 꺾쇠
    b.line([at(-3, -8), at(-5, -6), at(-3, -4), at(-5.4, -1.4)], ST[0], m)
    b.line([at(-7.4, -4), at(-0.6, -3.6)], BR[1], m)
    for x in (-7.4, -0.6):
        cx, cy = (round(v) for v in at(x, -3.8))
        b.px(BR[3], (cx, cy))


def straw(b: Bust, m: Mask, hub: Pt, gap: float, n: float, off: float = 0) -> None:
    """목에서 부챗살로 늘어지는 거적. 가로로 새끼를 엮었다"""
    b.form(m, STRAW, 10, 0.02, INK)
    ang, rad = np.arctan2(YY - hub[1], XX - hub[0]), np.hypot(XX - hub[0], YY - hub[1])
    k = np.floor(ang * n)
    b.step(m & (k % 3 == 0), STRAW, -1)
    b.step(m & (k % 7 == 1), STRAW, 1)
    row = (rad - off) % gap
    b.fill(m & (row < 1.1), DI[0])
    b.fill(m & (row >= 1.1) & (row < 2.2) & (k % 2 == 0), PA[3])


def rope(b: Bust, pts: Sequence[Pt], knot: Pt, sway: float) -> None:
    """거적을 여민 새끼줄, 엽전, 붉은 술"""
    m = b.form(b.strand(pts, [2.3] * len(pts)), [DI[3], DI[5], PA[3]], 3, 0.08, INK, soft=1)
    b.fill(m & (np.floor(XX + YY) % 5 < 1.5), DI[2])
    x, y = knot
    b.form(b.strand([(x, y), (x + sway, y + 2), (x + sway * 1.4, y + 10)], [2, 2.6, 3.4]), RED, 4, 0.04, INK, soft=1)
    b.form(oval(x, y, 5.6, 5.6), BR, 4.6, 0.08, INK, soft=2)
    b.fill((abs(XX - round(x)) <= 1) & (abs(YY - round(y)) <= 1), INK)


def claw(b: Bust, arm: Sequence[Pt], tips: Sequence[Pt], r: float = 3.4) -> None:
    """버둥거리는 앞발. 가시 돋은 팔뚝에 갈고리 발가락"""
    (ax, ay), (hx, hy) = arm[0], arm[-1]
    n = math.hypot(hx - ax, hy - ay)
    ux, uy = (hx - ax) / n, (hy - ay) / n
    for t in (0.35, 0.62) if n > 20 else ():
        x, y = ax + (hx - ax) * t, ay + (hy - ay) * t
        for s in (-1, 1):
            b.form(b.strand([(x, y), (x + s * uy * 5 + ux * 3, y - s * ux * 5 + uy * 3)], [1.7, 0.5]), SHELL[1:4], 2, 0.05, INK, soft=1)
    b.form(b.strand(arm, [r + 0.8, r, r - 0.6]), SHELL[:4], 4, 0.04, INK, soft=2)
    for tx, ty in tips:
        b.form(b.strand([(hx, hy), ((hx + tx) / 2 + (tx - hx) * 0.12, (hy + ty) / 2), (tx, ty)], [2.6, 2.3, 0.9]), CLAW, 3, 0.08, INK, soft=1)
    b.form(oval(hx, hy, 3.2, 3.2), CLAW, 3, 0.1, soft=1)


def whiskers(b: Bust, at: At) -> None:
    """말아 올린 검은 입수염"""
    for s, k in ((-1, 0.84), (1, 1.0)):
        p = [at(28 + s, 40), at(28 + s * 11 * k, 43), at(28 + s * 21 * k, 40), at(28 + s * 25.4 * k, 32.6), at(28 + s * 22.6 * k, 29.4)]
        m = b.form(b.strand(p, [3.2, 4, 3, 1.7, 0.8]), HA[:3], 4, 0.06, INK, soft=1)
        for d in (-1, 1.4):
            b.line([at(28 + s * 3, 40.4 + d), at(28 + s * 11 * k, 43 + d), at(28 + s * 20 * k, 40 + d)], HA[0] if d > 0 else HA[3], m)


def head(b: Bust, at: At) -> Mask:
    def shape(*pts: Sequence[float]) -> Mask:
        return area(*(at(*p) for p in pts))

    m = shape((9, 34), (11, 24), (19, 17), (32, 14.6), (46, 16), (56, 24), (60, 36), (57, 49), (47, 57), (32, 60), (17, 57), (8, 49), (6.4, 41))
    b.form(m, FOX, 13, 0.06, INK)
    # 빗어 붙인 정수리와 뒤통수의 딱지
    cap = shape((4, 30), (13, 25), (24, 21.6), (36, 23), (46, 29), (50.4, 40), (49, 50), (43, 60), (66, 64), (70, 10), (34, 4), (6, 10)) & m
    b.sep(cap, LA[0], m)
    b.form(cap, SHELL, 9, 0.06)
    # 턱 옆은 볼의 그늘에 든다
    b.step(shape((40, 47, 1), (54, 44, 1), (52, 64, 1), (38, 64, 1)), SHELL, -1, cap)
    b.fill(b.strand([at(15, 21.6), at(23, 18.6), at(31, 18)], [0.6, 1.4, 0.6]), FOX[3], cap)
    b.fill(b.strand([at(18, 20), at(23, 18.4)], [0.5, 0.8]), GLOW, cap)
    return m


def grin(b: Bust, at: At, face: Mask, wide: float) -> None:
    """금니가 보이는 큰 입. wide는 턱이 벌어진 정도"""
    def shape(*pts: Sequence[float]) -> Mask:
        return area(*(at(*p) for p in pts))

    m = shape((11, 43, 1), (28, 46), (46, 42.4, 1), (43.6, 50 + wide * 0.6), (36, 55 + wide), (27, 56 + wide), (17, 54 + wide), (12, 49 + wide * 0.5)) & grow(face)
    b.sep(m, INK)
    b.fill(m, RED[0])
    b.form(oval(*at(27, 57 + wide)[:2], 9, 5), [ROSE[0], ROSE[1], ROSE[2]], 5, 0.12, clip=m)
    teeth = shape((8, 38, 1), (28, 38, 1), (48, 36, 1), (45.4, 47.6, 1), (37, 50), (27, 51), (17, 50), (11, 47.4, 1)) & m
    b.fill(grow(teeth) & m, INK)
    b.fill(teeth, WHITE)
    for x, d in ((14, -0.4), (18, -0.2), (23, 0), (28, 0), (33, 0.1), (38, 0.3), (42, 0.5)):
        b.line([at(x, 42), at(x + d, 51)], IV[1], teeth)
    gold = shape((18.6, 40, 1), (22.6, 40, 1), (22.6, 52, 1), (18.6, 52, 1)) & teeth
    b.fill(gold, BR[2])
    gx, gy = (round(v) for v in at(20, 47.4))
    b.px(BR[3], (gx, gy), (gx, gy + 1))


def popped(b: Bust, at: At, x: float, y: float, r: float) -> None:
    """놀라 튀어나온 눈. 눈동자가 콩알만 하다"""
    cx, cy = at(x, y)[:2]
    b.form(oval(cx, cy, r + 2, r + 2), FOX[:3], 3, 0, soft=1)
    m = b.form(oval(cx, cy, r, r), [IV[1], IV[2], WHITE], 5, 0.3, INK, soft=1)
    b.fill(oval(cx - r * 0.36, cy + 0.2, 2.5, 2.8), INK, m)
    b.px(WHITE, (round(cx - r * 0.36) - 1, round(cy) - 1))


def nook(b: Bust, x: int, y: int) -> None:
    """거적 틈에 숨은 새끼"""
    hole = area((x - 2, y + 11, 1), (x - 1, y + 2), (x + 6, y - 2), (x + 12, y + 1), (x + 13, y + 11, 1))
    b.fill(hole & (XX < 71), INK)
    b.grid(x, y, PEEK, LEG)


def normal() -> Bust:
    b = Bust()
    at = turn(0, (0, 0), (0, 2))
    feeler(b, [(50, 22), (55, 12), (63, 9), (68, 17), (68.6, 32)], True)
    m = area((1.6, 74, 1), (3, 64), (10, 57), (24, 53), (46, 52), (58, 55), (67, 62), (70, 74, 1))
    straw(b, m, (34, 20), 9, 44, 2)
    face = head(b, at)
    rope(b, [(4, 62), (18, 65.4), (33, 67), (48, 64.4), (64, 57)], (34, 66), 8)
    grin(b, at, face, 0)
    whiskers(b, at)
    b.grid(32, 28, NEAR, LEG)
    b.grid(11, 29, FAR, LEG)
    feeler(b, [(18, 23), (15, 12), (9, 6), (4, 11), (2.6, 23)])
    bowl(b, turn(3, (0, 0), (35, 18)))
    nook(b, 52, 63)
    return b


def flip() -> Bust:
    b = Bust()
    at = turn(24, (32, 40), (38, 43))
    feeler(b, [(60, 34), (66, 26), (60, 18), (67, 11), (63, 3.6)], True)
    m = area((1.6, 74, 1), (3, 66), (10, 59), (24, 54), (46, 54), (60, 57), (68, 65), (70, 74, 1))
    straw(b, m, (34, 20), 9, 44, 2)
    face = head(b, at)
    rope(b, [(6, 62), (16, 66), (28, 68), (44, 68), (62, 63)], (25, 67), 8)
    grin(b, at, face, 1)
    whiskers(b, at)
    # 질끈 감은 눈
    for p in ([(23.4, 23.6), (32, 28)], [(32, 28), (24.4, 32.2)]):
        b.fill(b.strand(p, [1.4, 1.2]), INK)
    popped(b, at, 41, 29, 7)
    feeler(b, [at(20, 22)[:2], (37, 13), (44, 15), (47, 6), (54, 7)])
    # 튀는 땀
    b.grid(2, 25, ["KK....", "KdKK..", ".KwdK.", ".KwddK", ".KdduK", "..KKK."], {**LEG, "d": BL[4]})
    bowl(b, turn(-9, (0, 0), (21.6, 18)))
    claw(b, [(6.4, 74), (7, 61), (7.6, 50)], [(3, 42), (8.6, 40), (14.4, 44)])
    claw(b, [(58, 78), (62, 70), (63.6, 62)], [(57, 53), (63.6, 50.6), (69, 55)])
    return b


if __name__ == "__main__":
    put("roachking", [("normal", normal), ("flip", flip)], book="faces_granary")
