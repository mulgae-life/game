"""종이 호랑이의 대화창 얼굴.

실행: python3 tools/art/face_papertiger.py [--preview 폴더]
결과: public/assets/face_papertiger.png(72x72, normal·pup), sheets/faces_foldroom.json
색과 장식은 몸 그림(den_foldroom.py의 첫 줄과 구겨진 셋째 줄)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from faces_boss import BR, FOX, HA, IV, LA, P, PA, RED, ROSE, SK, WHITE, XX, YY, Bust, Mask, area, curve, grow, oval, put
from pix import INK

Pt = tuple[float, float]
Pane = tuple[Sequence[Pt], str]
GLOW = P["glow"][0]
CREAM = [IV[1], IV[2], IV[3], WHITE]
TAPE = [PA[1], PA[2], PA[3]]


# ---------------------------------------------------------------- 종이를 다루는 붓
def poly(*pts: Pt) -> Mask:
    """모서리가 모두 뾰족한 면"""
    return area(*((x, y, 1) for x, y in pts))


def fold(b: Bust, panes: Sequence[Pane], edge: str | None = INK, clip: Mask | None = None) -> Mask:
    """한 장으로 이어진 면들. 바깥에만 선을 두르고 면끼리는 빛깔로 가른다"""
    ms = [poly(*pts) if clip is None else poly(*pts) & clip for pts, _ in panes]
    whole = np.logical_or.reduce(ms)
    if edge:
        b.sep(whole, edge)
    for m, (_, c) in zip(ms, panes, strict=True):
        b.fill(m, c)
    return whole


def crease(b: Bust, p: Pt, q: Pt, m: Mask, lit: str = IV[3], dim: str = FOX[1]) -> None:
    """접은 금. 밝은 선 곁에 어두운 선이 붙는다"""
    dx, dy = (1, 0) if abs(q[1] - p[1]) > abs(q[0] - p[0]) else (0, 1)
    b.line([(p[0] + dx, p[1] + dy), (q[0] + dx, q[1] + dy)], dim, m)
    b.line([p, q], lit, m)


def spike(b: Bust, p: Pt, q: Pt, tip: Pt, lit: str, dim: str) -> None:
    """반으로 접어 세운 갈기 한 장. p 쪽이 밝다"""
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    m = fold(b, [((p, q, tip), dim), ((p, mid, tip), lit)])
    b.line([mid, (mid[0] + (tip[0] - mid[0]) * 0.75, mid[1] + (tip[1] - mid[1]) * 0.75)], WHITE if lit == IV[3] else FOX[3], m)


def crayon(b: Bust, pts: Sequence[Pt], w: float, seed: int, clip: Mask) -> None:
    """크레파스로 문지른 줄무늬. 결이 비고 끝이 삐져나간다"""
    rng = np.random.default_rng(seed)
    ok = clip & ~(b.a == np.array([0x18, 0x10, 0x10, 255], np.uint8)).all(-1)
    m = b.strand(pts, [w, w * 0.9, w * 0.5]) & ok
    b.fill(m, HA[0])
    lane, step = (XX + YY).astype(int), (XX - YY).astype(int) // 4
    b.fill(m & (lane % 5 == seed % 5) & (step % 2 == 0), HA[2])
    # 덧칠하다 삐져나간 획
    s = curve(pts)
    n = len(s)
    zig: list[Pt] = []
    for i in range(0, n, max(2, n // 9)):
        a, c = s[max(0, i - 1)], s[min(n - 1, i + 1)]
        d = math.hypot(*(c - a)) or 1
        k = (1 if len(zig) % 2 else -1) * (w * (1 - 0.4 * i / n) + rng.uniform(0.6, 2))
        zig.append((s[i][0] - (c[1] - a[1]) / d * k, s[i][1] + (c[0] - a[0]) / d * k))
    for a, c in zip(zig, zig[1:]):
        b.line([a, c], HA[0], ok)


def tape(b: Bust, p: Pt, q: Pt, w: float) -> None:
    """이음매에 붙인 테이프. 끝이 톱니로 뜯겼고 밑의 줄무늬가 뿌옇게 비친다"""
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / n, (q[1] - p[1]) / n

    def at(u: float, v: float) -> Pt:
        return (p[0] + ux * u - uy * v, p[1] + uy * u + ux * v)

    teeth = [at((1.4 if i % 2 else 0), -w + i * w / 2) for i in range(5)]
    ends = [at(n - (1.4 if i % 2 else 0), w - i * w / 2) for i in range(5)]
    m = poly(*teeth, *ends)
    dark = b.a[:, :, :3].astype(int).sum(-1) < 260
    b.sep(m, PA[0])
    b.fill(m, TAPE[2])
    b.fill(m & dark, TAPE[1])
    b.line([at(1, w - 0.6), at(n - 1, w - 0.6)], TAPE[1], m)
    for u in (0.3, 0.68):
        b.line([at(n * u + 1.4, -w), at(n * u - 1, w)], WHITE, m)


def scissor(b: Bust, base: Sequence[Pt], tips: Sequence[tuple[float, float, float]]) -> Mask:
    """가위로 오린 이 한 줄. tips는 (이 끝의 x, 이 끝의 y, 다음 골의 x). base의 두 점을 잇는 선에서 자란다"""
    (x0, y0), (x1, y1) = base
    root = lambda x: y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    up = tips[0][1] < y0
    pts: list[Pt] = [(x0, y0)]
    for tx, ty, gx in tips:
        pts += [(tx, ty), (gx, root(gx) + (-1.6 if up else 1.6))]
    pts.append((x1, y1))
    m = poly(*pts)
    b.sep(m, INK)
    b.fill(m, WHITE)
    for tx, ty, gx in tips:
        g = (gx, root(gx) + (-1.6 if up else 1.6))
        b.fill(poly((tx, ty), g, (gx - (gx - tx) * 0.62, root(gx))), IV[2], m)
    return m


def eye(b: Bust, paper: Sequence[Pt], at: Pt, rx: float, ry: float) -> None:
    """오려 붙인 눈. 흰 종이 위에 노란 동그라미와 검은 눈동자"""
    m = poly(*paper)
    b.sep(m, INK)
    b.fill(m, WHITE)
    b.fill(m & ~np.roll(m, (-2, -2), (0, 1)), IV[2])
    x, y = at
    b.fill(oval(x, y, rx, ry), BR[0], m)
    b.form(oval(x, y, rx - 1, ry - 1), BR[1:], rx, 0.06, clip=m, soft=1)
    b.fill(oval(x - 0.4, y, rx * 0.48, ry * 0.56), INK, m)
    b.grid(round(x - rx * 0.44), round(y - ry * 0.24), ["ww", "ww"], {"w": WHITE})
    b.px(BR[3], (round(x + rx * 0.5), round(y + ry * 0.55)))


def crane(b: Bust, x: float, y: float) -> None:
    """등에 앉은 종이학. (x, y)는 몸 가운데"""
    at = lambda *pts: [(x + u * 0.86, y + v * 0.94) for u, v in pts]
    fold(b, [(at((3, -3), (12, -10), (7, 2)), ROSE[1]), (at((3, -3), (12, -10), (6, -2)), ROSE[2])])
    fold(b, [(at((-3, -2), (6, -23), (9, 0)), SK[2]), (at((-3, -2), (6, -23), (3, -1)), GLOW)])
    fold(b, [(at((-8, -4), (-3, -4), (-4, -13), (-8, -12)), ROSE[2])])
    fold(b, [(at((-9, -5), (9, -3), (1, 5)), ROSE[1]), (at((-9, -5), (0, -4), (1, 5)), GLOW)])
    fold(b, [(at((-8, -14), (-14, -10), (-7, -10)), FOX[3])])
    fold(b, [(at((-9, -13), (-6, -17), (-1, -14), (-2, -9), (-8, -9)), GLOW), (at((-1, -14), (-2, -9), (-4, -9), (-4, -13)), ROSE[2])])
    b.px(INK, (round(x - 5), round(y - 13)), (round(x - 5), round(y - 12)))


def glue(b: Bust, x: float, y: float, ln: float) -> None:
    """이음매에서 흘러 굳은 풀"""
    m = b.strand([(x, y), (x + 0.4, y + ln)], [0.7, 1.6])
    b.sep(m, IV[0])
    b.fill(m, IV[3])
    b.fill(m & ~np.roll(m, (1, 1), (0, 1)), WHITE)


# ---------------------------------------------------------------- 종이 탈
MANE: list[tuple[Pt, Pt, Pt, bool]] = [
    # 뿌리 둘, 끝, 흰 뒷면인가
    ((9, 20), (14, 14), (3, 9), False), ((8, 30), (9, 21), (1, 22), False), ((9, 40), (8, 31), (1, 33), True),
    ((20, 14), (28, 13), (21, 1), False), ((29, 14), (40, 13), (36, 1), False), ((41, 13), (49, 16), (51, 6), True),
    ((55, 22), (59, 29), (69, 13), False), ((57, 28), (60, 35), (68, 25), True), ((57, 33), (59, 43), (71, 35), False),
    ((56, 42), (55, 51), (69, 47), True), ((52, 47), (48, 57), (66, 59), False),
]


def torso(b: Bust) -> None:
    """목과 어깨. 면마다 빛깔이 한 단계씩 다르다"""
    m = fold(b, [
        (((34, 58), (52, 49), (67, 58), (70, 74), (34, 74)), FOX[2]),
        (((52, 49), (67, 58), (70, 74), (58, 74)), FOX[1]),
        (((34, 58), (52, 49), (46, 74), (34, 74)), FOX[1]),
        (((52, 49), (58, 74), (46, 74)), FOX[3]),
    ])
    crease(b, (52, 49), (58, 74), m)
    for i, (pts, w) in enumerate((([(70, 61), (64, 64), (59, 63)], 1.8), ([(72, 69), (66, 71), (61, 70)], 1.6), ([(45, 63), (50, 66), (54, 65)], 1.7))):
        crayon(b, pts, w, 40 + i, m)
    tape(b, (50, 60), (62, 56), 2.8)
    fold(b, [(((8, 74), (15, 62), (38, 60), (42, 74)), FOX[0]), (((15, 62), (38, 60), (26, 74), (16, 74)), FOX[1])])


def normal() -> Bust:
    b = Bust()
    for p, q, tip, white in sorted(MANE, key=lambda s: not s[3]):
        spike(b, p, q, tip, *((IV[3], IV[1]) if white else (FOX[2], FOX[0])))
    torso(b)
    # 귀
    fold(b, [(((10, 20), (10, 9), (17, 5), (24, 10), (22, 18)), FOX[0]), (((10, 20), (10, 9), (17, 5)), FOX[1])])
    fold(b, [(((13, 19), (13, 12), (17, 9), (21, 13), (20, 18)), ROSE[0]), (((13, 19), (13, 12), (17, 9)), ROSE[1])], ROSE[0])
    fold(b, [(((40, 16), (43, 7), (53, 4), (58, 12), (57, 24)), FOX[1]), (((40, 16), (43, 7), (53, 4), (50, 9)), FOX[3])])
    fold(b, [(((45, 16), (47, 11), (53, 8), (55, 14), (54, 21)), ROSE[0]), (((45, 16), (47, 11), (53, 8), (52, 18)), ROSE[1])], ROSE[0])
    # 아래턱
    fold(b, [(((43, 44), (50, 45), (47, 62), (39, 67)), IV[1])])
    glue(b, 47, 50, 5)
    throat = fold(b, [(((8, 48), (44, 46), (42, 64), (12, 65)), RED[0]), (((12, 49), (40, 48), (38, 55), (14, 55)), LA[0])])
    fold(b, [(((15, 66), (19, 58.6), (30, 57.6), (38, 65)), ROSE[1]), (((19, 58.6), (30, 57.6), (26, 66)), ROSE[2])], RED[0], throat)
    fold(b, [
        (((11, 64), (43, 61), (40, 68), (34, 72), (17, 72)), IV[1]),
        (((11, 64), (43, 61), (33, 68), (15, 69)), IV[3]),
    ])
    scissor(b, ((12, 65), (37, 62.6)), ((14.4, 58.6, 18), (20.6, 61.6, 23.6), (26, 60.6, 29), (33, 57.6, 36)))
    # 얼굴의 면
    m = fold(b, [
        (((18, 15), (43, 12), (56, 22), (60, 38), (52, 52), (14, 50), (8, 37), (11, 24)), FOX[2]),
        (((18, 15), (11, 24), (8, 37), (16, 32)), FOX[3]),
        (((18, 15), (31, 13.6), (30, 30), (25, 30)), FOX[3]),
        (((31, 13.6), (43, 12), (36, 30), (30, 30)), FOX[3]),
        (((43, 12), (56, 22), (46, 28)), FOX[2]),
        (((56, 22), (60, 38), (46, 28)), FOX[1]),
        (((60, 38), (46, 28), (46, 40)), FOX[2]),
        (((60, 38), (52, 52), (38, 51), (42, 40)), IV[1]),
        (((60, 38), (42, 40), (47, 46)), IV[3]),
        (((8, 37), (16, 32), (14, 50)), FOX[1]),
    ])
    crease(b, (18, 15), (25, 30), m)
    crease(b, (43, 12), (36, 30), m)
    crease(b, (56, 22), (46, 28), m, FOX[3], FOX[0])
    for i, (pts, w) in enumerate((
        ([(61, 25), (55, 26), (49, 24)], 1.5), ([(62, 32), (57, 33), (52, 31.6)], 1.6), ([(60, 41), (57, 42.6), (54, 42.6)], 1),
        ([(7, 28), (9.6, 28.6)], 1),
    )):
        crayon(b, pts, w, 80 + i, m)
    # 이마의 임금 왕 자. 획이 삐뚤고 한 번씩 덧칠했다
    for pts in ([(22, 16), (30, 17), (39, 14)], [(25, 20), (31, 20.6), (36, 18.6)], [(26, 24.6), (30, 25), (35, 23)], [(30.6, 15), (30, 25)]):
        b.fill(b.strand(pts, [0.9, 1.1, 0.7]), HA[0], m)
    b.line([(21, 18), (24, 15), (26, 18), (28, 15)], HA[0], m)
    b.line([(34, 17), (37, 13), (38, 17), (41, 14)], HA[0], m)
    # 콧등과 주둥이 상자
    fold(b, [(((25, 28), (36, 28), (42, 40), (18, 40)), FOX[2]), (((25, 28), (30, 28), (28, 40), (18, 40)), FOX[3])], None)
    box = fold(b, [
        (((5, 40), (17, 36), (41, 36), (46, 41), (44, 50), (6, 50)), IV[3]),
        (((5, 40), (17, 36), (41, 36), (37, 41), (8, 42)), WHITE),
        (((41, 36), (46, 41), (44, 50), (37, 50), (37, 41)), IV[1]),
    ])
    b.fill(poly((25, 45), (37, 41), (37, 50), (30, 50)), IV[2], box)
    for x, y in ((9, 45), (12, 47), (16, 44), (29, 45), (33, 47), (35, 44)):
        b.px(HA[2], (x, y))
    b.line([(23, 44), (23, 49)], INK)
    fold(b, [(((14, 35), (33, 35), (23, 46)), ROSE[0]), (((14, 35), (33, 35), (22, 39)), ROSE[2]), (((14, 35), (22, 39), (23, 46)), ROSE[1])])
    # 눈
    eye(b, ((9, 27), (13, 23), (20, 25), (24, 31), (21, 36), (12, 36)), (14.6, 30.4), 5, 5.4)
    eye(b, ((33, 31), (38, 24), (48, 21), (54, 27), (51, 35), (38, 37)), (41, 31), 6.2, 5.8)
    for pts, w in (([(7, 21), (15, 23), (25, 31)], [1.4, 1.9, 1.5]), ([(31, 31), (41, 22), (55, 16.4)], [1.5, 2, 1.3])):
        b.fill(b.strand(pts, w), INK)
        b.line([(x, y - 1) for x, y in pts], HA[2])
    # 오려 붙인 윗니와 이를 붙인 테이프
    scissor(b, ((6, 49), (43, 49)), ((9.4, 61, 13), (15, 53.6, 18), (21, 55.6, 24), (26.6, 53, 29), (31.6, 55, 34.6), (39, 62, 43)))
    tape(b, (38, 46), (52, 43), 3)
    return b


# ---------------------------------------------------------------- 구겨진 종이 위의 강아지
ROUND = [
    "..KKKK..",
    ".KKKKKK.",
    "KKwwKKKK",
    "KwwwKKKK",
    "KwwwKKKK",
    "KKwKKKhK",
    "KKKKKwhK",
    "KKKKKhhK",
    ".KKKhhK.",
    "..KKKK..",
]
ROUND_FAR = [
    "..KKK..",
    ".KKKKK.",
    "KKwwKKK",
    "KwwwKKK",
    "KwwwKKK",
    "KKKKKhK",
    "KKKKwhK",
    "KKKhhKK",
    ".KKKKK.",
    "..KKK..",
]
DOG_EYE = {"K": INK, "w": WHITE, "h": HA[2]}


def heap(b: Bust) -> None:
    """와락 구겨진 종이 호랑이. 눈 하나와 이가 옆으로 누워 있다"""
    for p, q, tip, white in (
        ((8, 58), (15, 48), (2, 44), True), ((3, 66), (6, 56), (1, 55), False), ((44, 50), (52, 48), (48, 37), True),
        ((61, 56), (66, 62), (70, 50), False),
    ):
        spike(b, p, q, tip, *((IV[3], IV[1]) if white else (FOX[2], FOX[0])))
    m = fold(b, [
        (((3, 74), (5, 62), (12, 51), (24, 47), (40, 50), (50, 46), (62, 52), (68, 62), (70, 74)), FOX[2]),
        (((3, 74), (5, 62), (12, 51), (20, 60)), FOX[3]),
        (((12, 51), (24, 47), (33, 57), (20, 60)), FOX[2]),
        (((24, 47), (40, 50), (33, 57)), FOX[3]),
        (((3, 74), (20, 60), (26, 74)), FOX[2]),
        (((20, 60), (33, 57), (26, 74)), FOX[1]),
        (((33, 57), (40, 50), (44, 62), (38, 74), (26, 74)), FOX[3]),
        (((40, 50), (50, 46), (44, 62)), FOX[1]),
        (((62, 52), (68, 62), (70, 74), (60, 74)), FOX[1]),
    ])
    crease(b, (20, 60), (26, 74), m)
    crease(b, (40, 50), (44, 62), m)
    crease(b, (12, 51), (20, 60), m, FOX[3], FOX[0])
    crease(b, (20, 60), (33, 57), m, IV[2], FOX[0])
    for i, (pts, w) in enumerate((
        ([(3, 65), (9, 64), (14, 66)], 1.6), ([(27, 60), (31, 65), (30, 72)], 1.8), ([(47, 46), (49, 51), (46, 55)], 1.7), ([(70, 66), (66, 69), (65, 74)], 1.6),
    )):
        crayon(b, pts, w, 130 + i, m)
    eye(b, ((43, 58), (54, 53), (66, 60), (63, 71), (47, 71)), (55, 63), 6.4, 6)
    b.fill(b.strand([(43, 56), (55, 51), (67, 58)], [1.4, 2, 1.2]), INK)
    b.line([(43, 55), (55, 50), (67, 57)], HA[2])
    scissor(b, ((14, 66), (43, 64)), ((17, 75, 20), (23, 71.4, 26), (29, 73, 32), (35, 70.4, 37.4), (40, 75, 43)))
    tape(b, (38, 63), (48, 61), 2.6)


def paw(b: Bust, x: float, y: float) -> None:
    b.form(oval(x, y, 7, 5), CREAM, 5, 0.16, INK)
    for dx in (-2.4, 1.6):
        b.line([(x + dx, y + 1), (x + dx, y + 4)], IV[0])


def pup() -> Bust:
    b = Bust()
    heap(b)
    crane(b, 60, 45)
    dog = puppy()
    m = np.roll(dog.on, -3, 0)
    b.sep(m, INK)
    b.a[m] = np.roll(dog.a, -3, 0)[m]
    # 놀라서 뜬 줄
    for p, q in (((49, 7), (52, 4)), ((52, 13), (56, 12))):
        b.line([p, q], WHITE)
    return b


def puppy() -> Bust:
    """하룻강아지. 털이 짧고 얼굴이 둥글고 귀가 접혔다"""
    b = Bust()
    b.form(area((13, 55, 1), (14, 42), (36, 42), (37, 55, 1), (25, 58)), CREAM, 10, -0.16, INK)
    # 짧은 털의 둥근 머리
    skull = area((5.6, 31), (8, 21), (16, 14.6), (26, 13.4), (36, 17), (41.4, 26), (41.4, 36), (35, 44), (24, 47), (13, 44.6), (6.6, 39))
    b.form(skull, CREAM, 17, 0.12, INK)
    b.form(oval(18.6, 38, 11, 7.4), CREAM[1:], 8, 0.22, clip=skull)
    b.fill(oval(9, 39, 2.6, 2), ROSE[2], skull)
    b.fill(oval(35.4, 39, 3.8, 2.4), ROSE[2], skull)
    b.grid(8, 24, ROUND_FAR, DOG_EYE)
    b.grid(24, 24, ROUND, DOG_EYE)
    # 치켜올린 눈썹. 어리둥절하다
    b.fill(b.strand([(11.4, 21), (13, 20), (15.4, 20.4)], [0.7, 0.9, 0.7]), PA[0], skull)
    b.fill(b.strand([(23.6, 19.6), (26.4, 17.6), (30, 18.4)], [0.7, 1, 0.8]), PA[0], skull)
    b.form(area((13, 34), (17, 32.6), (21.4, 34), (20, 37.4), (17, 38.6), (14, 37.4)), HA[:3], 4, 0.05, INK)
    b.px(WHITE, (14, 34), (15, 34))
    # 조그맣게 벌어진 입
    b.line([(12, 41), (14, 42), (16, 41), (17, 40), (18, 41), (20, 42), (22, 41)], INK)
    b.grid(15, 42, ["KrrrK", "KpqpK", ".KKK."], {"K": INK, "r": RED[0], "p": ROSE[1], "q": ROSE[2]})
    # 접힌 귀. 앞의 것은 아주 접혔고 먼 것은 밑동이 조금 섰다
    b.form(area((17, 15, 1), (12, 10.6), (6, 11.6), (2.4, 19), (2, 28), (4.6, 32), (8, 27), (10, 20)), PA, 5, 0.08, INK)
    b.form(area((27, 13, 1), (35, 9.4), (43, 13), (47, 22), (46.4, 33), (42, 36), (38.6, 29), (34, 21)), PA, 6, 0.05, INK)
    b.fill(b.strand([(29, 13), (35, 18), (40, 27)], [0.6, 1.2, 0.5]), PA[0], b.on & ~grow(~b.on))
    paw(b, 13, 53)
    paw(b, 34, 54)
    return b


def main() -> None:
    put("papertiger", [("normal", normal), ("pup", pup)], book="faces_foldroom")


if __name__ == "__main__":
    main()
