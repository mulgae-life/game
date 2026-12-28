"""점 보는 돼지의 대화창 얼굴.

실행: python3 tools/art/face_lotpig.py [--preview 폴더]
결과: public/assets/face_lotpig.png(72x72, normal·gulp), sheets/faces_fortuneyard.json(표정 순서)
색과 장식은 몸 그림(den_fortuneyard.py의 왕)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FF, FI, HA, IV, LA, N, PA, RED, ROSE, SK, TE, WHITE, XX, YY, Bust, Mask, area, grow, oval, put
from pix import INK, PAL

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

GLOW = PAL["glow"][0]
PINK = [ROSE[1], ROSE[2], SK[3], GLOW]
DISC = [ROSE[2], SK[3], GLOW]
ROBE = [TE[0], TE[1], TE[2], TE[3], FF[3]]
VEST = [PA[1], PA[2], PA[3], IV[3], WHITE]
COLLAR = [IV[2], IV[3], WHITE]
SPOON = [BR[0], BR[1], BR[2], BR[3], FI[4]]
JADE = [TE[1], TE[2], TE[3], FF[3]]
STICK = [DI[2], DI[4], DI[5], PA[3]]
INNER = (XX > 0) & (XX < N - 1) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

EYE = {"K": INK, "w": WHITE, "v": IV[2], "p": GLOW, "q": SK[3], "m": ROSE[2], "t": ROSE[1], "r": ROSE[0]}
# 볼이 밀어 올려 초승달이 된 눈. 곧게 감으면 조는 얼굴이 되므로 눈동자에 빛을 남긴다
SMILE = [
    ".....KKKKKK.....",
    "...KKKKKKKKKK...",
    "..KKKKKKKKKwwKK.",
    ".KKwwKKKKKKwwwKK",
    "KKKwwKKKKKKwwwwK",
    "KKKKKKKKKKKwwwKK",
    "KKKKmmmmmmKKKKKK",
    "KK.mqqqqqqqmm.KK",
    "..m..........m..",
]
SMILE_FAR = [
    "...KKKKK...",
    ".KKKKKKKKK.",
    ".KKKKKKwwK.",
    "KKwwKKKwwwK",
    "KKwwKKKwwwK",
    "KKKKKKKKwKK",
    "KKmmmmmKKKK",
    "K.qqqqqqm.K",
]
# 동그랗게 뜬 눈에 눈동자는 콩알만 하다
ROUND = [
    "....KKKKKK....",
    "..KKwwwwwwKK..",
    ".KwwwwwwwwwwK.",
    ".KwwwwwwwwwwK.",
    "KwwwKKKKwwwwwK",
    "KwwKKwKKKwwwwK",
    "KwwKKwKKKwwwwK",
    "KwwKKKKKKwwwvK",
    "KwwwKKKKwwwwvK",
    ".KwwwwwwwwwvK.",
    ".KvwwwwwwwvvK.",
    "..KKvvvvvvKK..",
    "....KKKKKK....",
]
ROUND_FAR = [
    "...KKKK...",
    ".KKwwwwKK.",
    ".KwwwwwwK.",
    "KwwwwwwwwK",
    "KwKKKwwwwK",
    "KKKwKKwwwK",
    "KKKwKKwwwK",
    "KKKKKKwwvK",
    "KwKKKwwwvK",
    ".KwwwwwvK.",
    ".KKvvvvKK.",
    "...KKKK...",
]


class Swine(Bust):
    def form(self, m: Mask, *args, **kw) -> Mask:
        return super().form(m & INNER, *args, **kw)


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> At:
    """(cx, cy) 둘레로 기울여 옮기는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


# ---------------------------------------------------------------- 머리의 장식
def hat(b: Bust, a: At) -> None:
    """검은 정자관. 말총으로 엮은 산 모양이 세 겹이다. a의 원점이 이마에 닿는 자리다"""
    o, ux = a(0, 0), a(1, 0)
    c, s = ux[0] - o[0], ux[1] - o[1]
    u, v = (XX - o[0]) * c + (YY - o[1]) * s, -(XX - o[0]) * s + (YY - o[1]) * c
    gx, gy = np.floor(u + 0.5), np.floor(v + 0.5)
    half = [(0.88, 0), (0.95, 0.5), (1.22, 1.08), (0.84, 0.96), (0.5, 0.84), (0.2, 1.0)]
    for w, h, y0 in ((8.8, 6.6, -12.4), (12.8, 7.6, -6.6), (17, 9.6, 0)):
        pts = [(-w * p, y0 - h * q, 1) for p, q in half] + [(0, y0 - h * 1.2, 1)] + [(w * p, y0 - h * q, 1) for p, q in reversed(half)]
        m = area(*(a(*p) for p in [*pts, (w * 0.86, y0 + 4, 1), (-w * 0.86, y0 + 4, 1)])) & INNER
        b.sep(m, INK)
        lit = u < w * 0.34
        b.fill(m & lit, HA[1])
        b.fill(m & ~lit, HA[0])
        # 성긴 결. 비스듬히 어긋난 점으로 찍어야 벽돌이나 그물로 보이지 않는다
        knot = m & (gy % 3 == 0) & ((gx + gy) % 4 == 0)
        b.fill(knot & lit, HA[0])
        b.fill(knot & ~lit, HA[1])
        b.fill(m & ~np.roll(m, 2, 0), HA[2])
        b.fill(m & ~np.roll(m, 1, 0) & lit, HA[3])
        b.fill(m & ~np.roll(m, 1, 1), HA[2])
        b.fill(m & (np.abs(u) < 0.6) & (v < y0 - h * 0.35), HA[2])
    band = b.form(b.strand([a(-18, 1), a(-8, 2.6), a(6, 2.8), a(18.4, 0.6)], [2.3, 2.5, 2.5, 2.2]), [HA[0], HA[1], HA[2]], 2.4, 0.02, INK, soft=1)
    b.line([a(-17, 0), a(-8, 1.4), a(2, 1.6)], HA[3], band)
    x, y = a(-7, 2.6)
    b.form(oval(x, y, 3.2, 3), JADE, 3, 0.16, INK, soft=1)
    b.px(WHITE, (round(x) - 1, round(y) - 1))


def ear(b: Bust, pts: Sequence[Pt], inner: Sequence[Pt], bias: float = 0) -> None:
    """앞으로 접힌 귀"""
    m = b.form(area(*pts), PINK, 7, bias, INK, soft=2)
    q = area(*inner) & m
    b.fill(q, ROSE[1])
    b.fill(q & ~np.roll(q, 1, 0) & ~np.roll(q, 1, 1), ROSE[0])


def spoon(b: Bust, c: Pt, foot: Pt) -> None:
    """어깨에 기댄 놋숟가락. c는 오목한 속의 가운데"""
    ln = math.hypot(c[0] - foot[0], c[1] - foot[1])
    ux, uy = (c[0] - foot[0]) / ln, (c[1] - foot[1]) / ln
    deg = math.degrees(math.atan2(uy, ux))
    b.form(b.strand([foot, c], [2.4, 2]), SPOON[1:], 2.4, 0.08, INK, soft=1)
    m = b.form(oval(*c, 12, 8.4, deg), SPOON, 6, 0.06, INK, soft=2)
    # 오목한 속은 빛이 거꾸로 앉는다
    d = oval(c[0] + 0.3, c[1] + 0.2, 9.2, 5.8, deg) & m
    b.fill(d, BR[2])
    b.fill(d & ~oval(c[0] + 1.6, c[1] + 2, 9, 5.6, deg), BR[1])
    b.fill(d & ~oval(c[0] - 1.4, c[1] - 1.8, 9, 5.6, deg), BR[3])
    b.fill(oval(c[0] + 1.6, c[1] + 1, 2.6, 1.2, deg + 14) & d, FI[4])


# ---------------------------------------------------------------- 소품과 옷
def lot(b: Bust, p: Pt, q: Pt, w: float = 1.7) -> None:
    """점괘 막대. q가 붉은 끝"""
    ln = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
    run, side = (XX - p[0]) * ux + (YY - p[1]) * uy, -(XX - p[0]) * uy + (YY - p[1]) * ux
    m = (run >= 0) & (run <= ln) & (np.abs(side) <= w) & INNER
    b.form(m, STICK, 2, 0.08, INK, soft=1)
    for c, r in zip(STICK, (RED[1], RED[1], RED[2], RED[3])):
        b.a[m & (run > ln - 4.4) & (b.a == _rgb(c)).all(-1)] = _rgb(r)
    b.fill(m & (np.abs(run - ln + 6) < 0.6), DI[1])


def _rgb(c: str) -> np.ndarray:
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)] + [255], np.uint8)


def jar(b: Bust, x: float, y: float, lots: Sequence[tuple[Pt, Pt]]) -> None:
    """소반 위 점괘통의 아가리. (x, y)는 앞턱의 가운데"""
    b.sep(oval(x, y - 3, 10.4, 3.6) & INNER, INK)
    b.fill(oval(x, y - 3, 10.4, 3.6) & INNER, RED[1])
    b.fill(oval(x, y - 2.6, 8.4, 2.2) & INNER, INK)
    for p, q in lots:
        lot(b, p, q)
    front = area((x - 10.4, y - 3, 1), (x - 5, y, 1), (x + 5, y, 1), (x + 10.4, y - 3, 1), (x + 10.4, y + 20, 1), (x - 10.4, y + 20, 1)) & INNER
    b.sep(front, INK)
    b.fill(front, LA[1])
    b.fill(front & (XX < x - 5), RED[1])
    b.fill(front & (XX > x + 5), LA[0])
    lip = y - 3 + np.clip((10.4 - np.abs(XX - x)) / 5.4, 0, 1) * 3
    for d, c in ((0, BR[3]), (1, BR[3]), (2, BR[2]), (3, BR[1])):
        b.fill(front & (np.floor(YY - lip) == d), c)
    b.fill(front & (np.abs(np.abs(XX - x) - 5) < 0.5) & (YY - lip >= 4), INK)


def robe(b: Bust) -> None:
    """도포의 어깨, 흰 저고리, 동정"""
    back = area((2, 80, 1), (6, 68), (15, 61), (34, 57), (54, 57), (65, 63), (69.6, 80, 1))
    m = b.form(back, ROBE, 12, 0.04, INK)
    for ln in ([(58, 60), (62, 66), (63, 74)], [(53, 60), (56, 67), (56, 74)]):
        b.line(ln, ROBE[1], m)
        b.line([(x - 1, y) for x, y in ln], ROBE[3], m)
    v = b.form(area((20, 58, 1), (48, 58, 1), (41, 80, 1), (23, 80, 1)), VEST, 10, 0.06, INK)
    b.line([(26, 66), (27, 74)], VEST[1], v)
    for pts in ([(18, 57), (20, 65), (23, 78)], [(51, 56), (45, 65), (41, 78)]):
        b.form(b.strand(pts, [2.6, 2.6, 2.4]), COLLAR, 2.4, 0.1, INK, soft=1)

def snout(b: Bust, x: float, y: float, rot: float = -5) -> None:
    """둥근 판이 이쪽을 보는 들창코. 콧등의 주름이 판을 떠받친다"""
    b.form(oval(x + 6, y - 0.4, 12.6, 10, rot), PINK, 9, 0.02, INK)
    d = b.form(oval(x, y, 10.8, 9.6, rot), DISC, 7, 0.16, INK, soft=2)
    b.fill(d & ~oval(x + 0.2, y - 0.8, 9.8, 8.8, rot) & (YY > y), ROSE[2])
    for k in (-3.8, 3.8):
        n = oval(x + k, y + 0.2, 2, 3.7, 6) & d
        b.fill(n, ROSE[0])
        b.fill(n & ~np.roll(n, 1, 1) & (YY < y + 2), INK)
        b.fill(np.roll(n, 1, 1) & ~n & d, WHITE if k < 0 else GLOW)
    b.fill(oval(x - 4.4, y - 6, 2.6, 1.1, -24) & d, WHITE)


def head(b: Bust, puffed: bool = False) -> Mask:
    """턱살이 두 겹인 머리"""
    # 턱과 턱 사이를 먹선으로 자르면 목도리로 보인다. 살빛 그늘로 가른다
    chin = b.form(area((12, 50), (13, 59), (22, 65.6), (36, 67.4), (50, 64), (57, 55), (54, 44)), PINK, 8, 0.14, INK)
    pts = [(12, 28), (20, 20), (34, 18), (48, 21), (55, 29), (57.4, 41), (55, 51), (45, 58), (28, 59.4), (15, 56.6), (8.6, 49), (8.6, 36)]
    m = area(*pts) & INNER
    rim = np.roll(m, 1, 0) & ~m & chin
    b.fill(grow(m) & ~m & b.on & ~chin & (YY < 50), INK)
    b.form(m, PINK, 13, 0.16)
    b.fill(rim | (np.roll(m, 2, 0) & ~m & chin & (XX > 24) & (XX < 46)), ROSE[1])
    b.fill(np.roll(m, 1, 0) & ~m & chin & (XX > 38), ROSE[0])
    return m


def blush(b: Bust, x: float, y: float, m: Mask) -> None:
    b.fill(oval(x, y, 5.4, 3.4, -8) & m, ROSE[2])
    for i in (-2, 1):
        b.line([(x + i, y + 1.4), (x + i + 2, y - 1.6)], ROSE[1], m)


def drop(b: Bust, x: int, y: int) -> None:
    b.grid(x, y, ["..K..", "..K..", ".KbK.", ".KbK.", "KbbbK", "KwbbK", "KwbnK", ".KKK."], {"K": INK, "b": BL[4], "n": BL[3], "w": WHITE})


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    """눈웃음에 두 턱"""
    b = Swine()
    spoon(b, (62, 13), (46, 80))
    robe(b)
    ear(b, [(14, 23), (7, 24), (2.4, 31), (2, 40), (5.6, 43), (10, 37), (15, 31)], [(8, 28), (5, 33), (5, 39), (9, 34)], -0.08)
    m = head(b)
    blush(b, 47, 45, m)
    b.grid(32, 30, SMILE, EYE)
    b.grid(12, 28, SMILE_FAR, EYE)
    b.line([(34, 28), (45, 28)], ROSE[0])
    # 입은 코 밑에서 볼까지 길게 말려 올라간다
    b.line([(12, 55), (24, 57), (35, 54.6), (43, 48)], INK, m)
    b.line([(17, 57), (25, 58), (35, 56)], ROSE[1], m)
    b.line([(41, 46.6), (43.6, 47.4), (45, 50)], INK)
    snout(b, 14, 45)
    ear(b, [(46, 22), (54, 19), (62, 23), (66.6, 33), (66, 44), (62, 46), (56.6, 39), (50, 32)], [(56, 26), (62, 31), (63, 40), (58, 34)], 0.04)
    hat(b, turn(0, 0, 0, 32, 21))
    jar(b, 11, 69, [((8, 68), (3.6, 57)), ((14, 68), (18.6, 58)), ((11, 68), (11, 55))])
    return b


def gulp() -> Bust:
    """점괘 막대를 막 삼켰다. 볼이 불룩하고 눈이 동그랗다"""
    b = Swine()
    spoon(b, (62, 13), (46, 80))
    robe(b)
    ear(b, [(14, 23), (7, 20), (2, 23), (1.6, 31), (5, 35), (10, 34), (15, 31)], [(8, 24), (5, 26), (5, 31), (9, 30)], -0.08)
    head(b)
    ch = b.form(area((32, 43), (43, 38), (55, 39.6), (62.6, 48), (60, 59), (49, 64), (36, 62), (30, 53)), PINK, 13, 0.14, ROSE[1])
    for x in (47, 50, 53):
        b.line([(x, 51), (x + 2, 48)], ROSE[1], ch)
    b.fill(oval(41, 45, 3.4, 1.5, -26) & ch, WHITE)
    b.grid(31, 25, ROUND, EYE)
    b.grid(12, 26, ROUND_FAR, EYE)
    # 막대를 문 채로 그리면 궐련으로 보인다. 입은 꾹 다물고, 무엇을 삼켰는지는 베어 문 막대로 알린다
    b.line([(17, 57), (20, 58.4), (23, 57), (26, 58.6), (29, 57), (31, 58)], INK)
    b.line([(20, 60.4), (24, 60), (28, 60.6)], ROSE[0])
    snout(b, 14, 45)
    ear(b, [(46, 22), (55, 17), (64, 19), (69, 28), (68, 37), (63.6, 39), (57, 35), (50, 31)], [(57, 23), (64, 26), (65, 34), (59, 30)], 0.04)
    hat(b, turn(6, 0, 0, 33, 20.4))
    jar(b, 11, 69, [((8, 68), (3.6, 57))])
    b.grid(9, 57, ["...K...", ".KKlK..", ".KlmKK.", ".KlmmsK", ".KlmmsK", ".KlmmsK", ".KlmmsK", ".KlmmsK", ".KlmmsK"], {"K": INK, "l": STICK[3], "m": STICK[2], "s": STICK[1]})
    drop(b, 3, 5)
    return b


def main() -> None:
    put("lotpig", [("normal", normal), ("gulp", gulp)], book="faces_fortuneyard")


if __name__ == "__main__":
    main()
