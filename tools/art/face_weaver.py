"""길쌈 어멈의 대화창 얼굴.

실행: python3 tools/art/face_weaver.py [--preview 폴더]
결과: public/assets/face_weaver.png(72x72, normal·measure), sheets/faces_spiderwood.json
색과 장식은 몸 그림(den_spiderwood.py의 길쌈 어멈)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FOX, HA, IV, LA, RED, ROSE, ST, TE, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, grow, oval, put
from pix import INK, PAL

Pt = tuple[float, float]
At = Callable[..., tuple[float, ...]]
PU = PAL["purple"]
HIDE = PU[1:]
HIDE_FAR = PU[:3]
BUN = [HA[0], HA[0], HA[1], HA[2]]
WOODEN = [LA[1], LA[2], LA[3], LA[4], FOX[3]]
SILK = [IV[1], IV[2], WHITE, WHITE]
INNER = (XX > 0) & (XX < 71)  # 칸 가장자리에 외곽선이 설 자리를 남긴다


def turn(rot: float, to: Pt) -> At:
    """얼굴 가운데에서 잰 자리를 rot도 돌려 화면에 옮긴다. 셋째 값(모서리 표시)은 그대로 넘긴다"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return lambda x, y, *k: (to[0] + c * x - s * y, to[1] + s * x + c * y, *k)


def shuttle(b: Bust, c: Pt, deg: float, k: float) -> None:
    """비녀 노릇을 하는 베틀의 북. 가운데에 실꾸리가 들었다"""
    at = turn(deg, c)

    def shape(*pts: Sequence[float]) -> Mask:
        return area(*(at(x * k, y * k, *q) for x, y, *q in pts))

    m = shape((-13, 0, 1), (-7, -3.8), (0, -4.8), (7, -3.8), (13, 0, 1), (7, 3.8), (0, 4.8), (-7, 3.8))
    b.form(m, WOODEN, 6, 0.06, INK, soft=2)
    for s in (-1, 1):
        b.fill(b.strand([at(s * 11.4 * k, 0), at(s * 13 * k, 0)], [1.3, 0.5]), ST[4], m)
    h = shape((-6.4, 0), (-3.6, -2.6), (3.6, -2.6), (6.4, 0), (3.6, 2.6), (-3.6, 2.6))
    b.fill(grow(h), LA[0], m)
    b.fill(h, IV[3])
    b.fill(h & ~shape((-7, -1), (-3.6, -3.4), (3.6, -3.4), (6, -1), (3.6, 1.6), (-3.6, 1.6)), IV[2])
    for i in (-4, -1.4, 1.2, 3.8):
        b.line([at((i - 0.7) * k, -4 * k), at((i + 0.7) * k, 4 * k)], IV[1], h)


def hair(b: Bust, at: At) -> None:
    """쪽 찐 머리. 얼굴보다 먼저 그린다"""
    knot = area(*(at(x, y) for x, y in [(16, -8), (24, -15), (33, -13), (38, -2), (36, 11), (27, 16), (17, 9)]))
    b.form(knot, HA, 11, 0.02, INK)
    for q in ([(23, -14), (32, -3), (26, 14)], [(29, -13), (36, -1), (31, 13)]):
        b.line([at(x, y)[:2] for x, y in q], HA[0], knot)
    shuttle(b, at(29.4, 0)[:2], -58 + math.degrees(math.atan2(at(1, 0)[1] - at(0, 0)[1], 1)), 1.34)
    dome = area(*(at(x, y) for x, y in [(-22, -8), (-15, -21), (-1, -26.6), (13, -23.4), (23, -11), (25, 2), (21, 13), (4, 12), (-18, 6)]))
    b.form(dome, BUN, 14, 0.08, INK)
    # 참빗으로 빗어 넘긴 결
    for q, c in (([(-10, -17), (-3, -21), (4, -23)], HA[3]), ([(-5, -17), (2, -20.4)], HA[3]), ([(6, -13), (12, -18), (16, -19)], HA[3]), ([(16, -2), (21, -8)], HA[3]),
                 ([(11, -9), (17, -14)], HA[0]), ([(1, -16.4), (9, -21)], HA[0]), ([(19, 5), (23, 0)], HA[2])):
        b.line([at(x, y)[:2] for x, y in q], c, dome)


def bead(b: Bust, c: Pt, shine: bool) -> None:
    """이마의 작은 눈. 구슬처럼 까맣다"""
    x, y = round(c[0]), round(c[1])
    b.fill(oval(x, y + 1, 2.3, 2.3), HIDE[1])
    b.fill(oval(x, y, 2.3, 2.3), INK)
    b.px(WHITE, (x - 1, y - 1))
    if shine:
        b.px(WHITE, (x, y - 1), (x - 1, y))
        b.px(PU[2], (x + 1, y + 1))


def smile_eye(b: Bust, at: At, x: float, y: float, w: float) -> None:
    """곱게 휜 실눈"""
    lid = area(*(at(x + u * w, y + v, *k) for u, v, *k in [(-1, 2, 1), (-0.5, -2.6), (0.1, -3.4), (0.6, -2.4), (1, 2, 1), (0, -1)]))
    b.fill(lid, HIDE[3])
    b.fill(b.strand([at(x + u * w, y + v)[:2] for u, v in [(-1, 2.6), (-0.55, -0.6), (0.05, -1.6), (0.6, -0.6), (1, 2.6)]], [0.7, 1.1, 1.3, 1.1, 0.7]), INK)
    # 눈꼬리의 속눈썹
    b.line([at(x + w * 0.8, y + 1)[:2], at(x + w + 2, y - 1.4)[:2]], INK)


# 반짝이는 눈동자. 금빛이 밑에 고인다
IRIS_NEAR = [
    "..KKKKK..",
    ".KKwKKKK.",
    "KKKwKKKKK",
    "KwwwwwKKK",
    "KKKwKKKKK",
    "KKKwKKKKK",
    "KKKKKKKKK",
    "KKbbbbbwK",
    "KbyyyyybK",
    ".KyyyyyK.",
    "..KKKKK..",
]
IRIS_FAR = [
    ".KKKKK.",
    "KKwKKKK",
    "KKwKKKK",
    "wwwwwKK",
    "KKwKKKK",
    "KKwKKKK",
    "KKKKKKK",
    "KbbbbwK",
    "KyyyyyK",
    ".KKKKK.",
]


def glad_eye(b: Bust, c: Pt, rx: float, ry: float, iris: Sequence[str]) -> None:
    """반짝반짝 빛나는 눈. 눈동자는 왼쪽을 본다"""
    cx, cy = (round(v) for v in c)
    ball = oval(cx, cy, rx, ry)
    b.fill(grow(ball), INK)
    b.fill(ball, WHITE)
    b.fill(ball & ~oval(cx - 0.8, cy - 1.2, rx, ry), ST[4])
    keep = b.a.copy()
    b.grid(cx - round(rx), cy - len(iris) // 2, iris, {"K": INK, "w": WHITE, "b": BR[2], "y": BR[3]})
    b.a[~grow(ball)] = keep[~grow(ball)]
    # 도톰한 윗눈꺼풀과 속눈썹
    b.fill((oval(cx, cy - 0.8, rx + 1.2, ry + 1.2) & ~oval(cx, cy + 0.8, rx + 1, ry + 0.8)) & (YY < cy - 2), INK)
    x, y = cx + round(rx), cy - round(ry)
    b.fill(b.strand([(x - 1, y + 3), (x + 2, y + 1)], [0.9, 0.5]), INK)


def head(b: Bust, at: At, mood: str) -> None:
    m = area(*(at(x, y) for x, y in [(-22, 2), (-17, -11), (-6, -17), (6, -14), (14, -5), (19.6, 6), (18, 17), (6, 24), (-9, 24), (-21.6, 18), (-25.4, 9)]))
    b.form(m, HIDE, 17, 0.17, INK)
    for x, y in ((-14.8, -8), (-8.8, -12), (-1, -12), (6, -8.6)) if mood == "measure" else ((-16, -5.4), (-10, -10.4), (-1.4, -11), (7, -6.6)):
        bead(b, at(x, y)[:2], mood == "measure")
    # 연지
    for x, y, rx, ry in ((-20.4, 11, 3, 2.6), (12, 11, 4.4, 2.6)):
        u, v = (round(k) for k in at(x, y))
        b.fill(b.fill(oval(u, v, rx, ry), ROSE[1], m) & oval(u - 0.6, v - 0.6, rx, ry), ROSE[2])
    if mood == "normal":
        smile_eye(b, at, -14, 2, 5)
        smile_eye(b, at, 5, 2, 6.4)
        b.fill(b.strand([at(x, y)[:2] for x, y in [(-15.4, 11.6), (-13, 14.6), (-8, 16.2), (-1, 16), (4, 14.4), (7, 11)]], [0.6, 0.9, 1, 1, 0.9, 0.6]), INK)
        b.line([at(-8, 20.6)[:2], at(-4, 21)[:2], at(0, 20.6)[:2]], HIDE[0])
        for x in (-9.6, 0):
            fx, fy = (round(v) for v in at(x, 17.4))
            b.grid(fx - 1, fy, ["wwwK", "KwwK", ".KK."] if x < -5 else ["KwwwK", ".KwK.", "..K.."], {"K": INK, "w": WHITE})
    else:
        glad_eye(b, at(-14, 3)[:2], 4.8, 5.4, IRIS_FAR)
        glad_eye(b, at(4, 2.4)[:2], 6.4, 5.8, IRIS_NEAR)
        o = area(*(at(*p) for p in [(-16, 12, 1), (-5, 13.6), (8, 11, 1), (6, 17.4), (-1, 21.2), (-8.6, 21.2), (-14.4, 17.4)]))
        b.fill(grow(o), INK)
        b.fill(o, RED[0])
        c = at(-4, 21)
        b.form(oval(c[0], c[1], 6, 3.4), [ROSE[1], ROSE[2]], 3, 0.1, clip=o, soft=1)
        for x in (-12, 3):
            t = area(*(at(x + u, 10 + v, 1) for u, v in [(-2.4, 0), (2.4, 0), (0.4, 7)]))
            b.fill(grow(t) & o, INK)
            b.fill(t & o, WHITE)


def hand(b: Bust, wrist: Pt, palm: Pt, tips: Sequence[tuple[Pt, Pt]], c: Ramp = HIDE, cap: tuple[int, Ramp] | None = None) -> None:
    """손. tips는 (마디, 끝). cap은 골무를 낀 손가락의 차례와 빛깔"""
    b.form(b.strand([wrist, palm], [4, 3.6]), c, 5, 0.05, INK, soft=1)
    for i, (j, t) in enumerate(tips):
        b.form(b.strand([palm, j, t], [2.6, 2.3, 1.8]), c, 3, 0.08, INK, soft=1)
        if cap and cap[0] == i:
            a = ((j[0] + t[0]) / 2, (j[1] + t[1]) / 2)
            b.form(b.strand([a, t], [2.9, 2.6]), cap[1], 3, 0.1, INK, soft=1)
    b.form(oval(*palm, 4, 3.8), c, 4, 0.08, soft=1)


def cuff(b: Bust, p: Pt, q: Pt, r: float, far: bool = False) -> None:
    b.form(b.strand([p, q], [r, r]), [LA[0], RED[0]] if far else RED[:3], 4, 0.05, INK, INNER, 1)


def coat(b: Bust, dy: float = 0) -> None:
    """노랑 저고리의 어깨와 흰 동정, 다홍 고름"""
    for p in ([(18, 64), (6, 64), (1, 76)], [(50, 62), (64, 60), (69, 74)]):
        b.form(b.strand([(x, y + dy) for x, y in p], [5, 6, 5]) & INNER, [BR[0], BR[0], BR[1]], 5, 0.05, INK)
    m = area((9, 76, 1), (11, 63 + dy), (20, 55 + dy), (46, 53 + dy), (58, 58 + dy), (63, 66 + dy), (64, 76, 1))
    b.form(m, BR, 11, 0.06, INK)
    b.line([(54, 63 + dy), (56, 68), (55, 74)], BR[0], m)
    b.line([(17, 63 + dy), (16, 68), (17, 74)], BR[1], m)
    for q in ([(19, 54 + dy), (24, 60 + dy), (31, 68 + dy)], [(46, 53 + dy), (39, 60 + dy), (29, 68 + dy)]):
        b.form(b.strand(q, [2.5, 2.5, 2.3]), SILK, 3, 0.02, INK, clip=m, soft=1)
    for q in ([(30, 69 + dy), (36, 76)], [(30, 69 + dy), (25, 76)]):
        b.form(b.strand(q, [2, 2.6]), RED[1:], 3, 0.05, INK, soft=1)
    b.form(oval(30, 68.6 + dy, 3.4, 2.8), RED[1:], 3, 0.1, INK, soft=1)


def reel(b: Bust, c: Pt, rot: float) -> None:
    """푸른 실을 감은 실패"""
    at = turn(rot, c)
    w = area(*(at(x, y, 1) for x, y in [(-6, -9), (6, -9), (5, -5), (5, 5), (6, 9), (-6, 9), (-5, 5), (-5, -5)]))
    b.form(w, DI[2:], 3, 0.05, INK, soft=1)
    y = area(*(at(x, y) for x, y in [(-6.6, -5), (6.6, -5), (7.6, 0), (6.6, 5), (-6.6, 5), (-7.6, 0)]))
    b.form(y, BL[1:], 5, 0.06, INK, soft=1)
    for v in (-2.6, 0.4, 3.4):
        b.line([at(-8, v + 1.4)[:2], at(8, v - 1.4)[:2]], BL[1], y)


def tape(b: Bust, pts: Sequence[Pt]) -> None:
    """붉은 눈금이 있는 노란 줄자"""
    m = b.strand(pts, [2.4] * len(pts))
    b.sep(m, INK)
    b.fill(m, BR[3])
    s = curve(pts, n=40)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    d = np.gradient(s, axis=0)
    i = np.hypot(XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]).argmin(-1)
    side = (d[i, 0] * (YY - s[i, 1]) - d[i, 1] * (XX - s[i, 0])) / np.hypot(d[i, 0], d[i, 1])
    b.fill(m & (side > 1.2), BR[2])
    for n, t in enumerate(np.arange(2, run[-1] - 1, 4)):
        x, y, u, v = (np.interp(t, run, c) for c in (s[:, 0], s[:, 1], d[:, 0], d[:, 1]))
        q = math.hypot(u, v)
        u, v = -v / q, u / q
        e = 1 if n % 2 else -1
        b.line([(x - u * 3, y - v * 3), (x + u * e, y + v * e)], RED[1], m)


def normal() -> Bust:
    b = Bust()
    at = turn(0, (30, 30))
    coat(b)
    hair(b, at)
    head(b, at, "normal")
    # 실패를 든 뒤쪽 손
    cuff(b, (66, 78), (64.6, 73), 5, True)
    b.form(b.strand([(64, 70), (57, 64)], [3, 2.2]), HIDE_FAR, 3, 0.08, INK, INNER, 1)
    reel(b, (61.4, 58), 14)
    hand(b, (65, 73), (64.4, 69), [((66.6, 64), (65, 60)), ((62, 65), (60, 62))], HIDE_FAR)
    cuff(b, (15, 78), (13.6, 73), 5)
    hand(b, (13.6, 72), (13, 68), [((19, 65), (17.4, 61.6))])
    # 바늘과 거기 꿴 다홍 실
    thread = b.strand([(15, 61), (20, 62), (22, 66), (19, 69), (20, 76)], [0.9] * 5)
    b.sep(thread, INK)
    b.fill(thread, RED[2])
    b.fill(thread & (YY < 65), RED[3])
    b.form(b.strand([(4, 49), (15, 61)], [0.6, 1.1]), [ST[3], WHITE], 1, 0.1, INK, soft=1)
    hand(b, (13, 69), (12, 67.6), [((7, 65), (9, 60.6)), ((13, 62), (12.4, 57.4))], cap=(1, TE[1:]))
    return b


def measure() -> Bust:
    b = Bust()
    at = turn(4, (30, 30))
    coat(b, 1)
    hair(b, at)
    head(b, at, "measure")
    tape(b, [(62, 61), (68, 64), (67.4, 76)])
    cuff(b, (4, 80), (6, 75), 4.6)
    hand(b, (7, 73), (7.4, 67), [((5, 61), (8, 57))], cap=(0, TE[1:]))
    cuff(b, (62, 80), (62, 75), 4.6)
    hand(b, (62, 73), (62.4, 66), [((64.6, 60), (61, 55))], cap=(0, RED[1:]))
    # 저고리에 드리운 줄자의 그늘
    b.step(b.strand([(12, 66), (22, 68), (42, 68), (58, 64)], [4.4] * 4), BR, -1)
    tape(b, [(13.4, 64), (22, 65.7), (42, 65.7), (56.4, 62)])
    for q in ([(8, 69), (12, 66), (12.6, 61.6)], [(61, 69), (57.4, 66), (57, 60.6)]):
        b.form(b.strand(q, [2.8, 2.4, 1.9]), HIDE, 3, 0.08, INK, soft=1)
    return b


if __name__ == "__main__":
    put("weaver", [("normal", normal), ("measure", measure)], book="faces_spiderwood")
