"""들짐승 몹 네 종: 메뚜기, 불반디, 싸리도치, 외다리왜가리.

실행: python3 tools/art/mobs_wild.py
결과: public/assets/mob_<id>.png (240x48, 48x48 다섯 칸)
칸: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

from mob_kit import ROPE, WHITE, Art, Pt, along, blaze, bristles, check, face, paint, rope
from pix import INK, PAL, save, sheet

P = PAL
LEAF, HEAL, DIRT, PAPER, BRASS = P["leaf"], P["heal"], P["dirt"], P["paper"], P["brass"]
RED, ROSE, FOX, FF = P["red"], P["rose"], P["fox"], P["foxfire"]
NIGHT, STEEL, BLUE = P["night"], P["steel"], P["blue"]


# ---------------------------------------------------------------- 메뚜기
HOP = [LEAF[1], LEAF[3], LEAF[4], HEAL[3]]
HOP_FAR = [LEAF[0], LEAF[1], LEAF[2]]
HOP_WING = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]

HOPPER = [
    "....WGGGGG....",
    "..WWGGGGGGg...",
    ".kkkGGGGGGGg..",
    ".WGkkkkkkGGgg.",
    "WGkRRrrrrkGgg.",
    "WGkRwwrrrkGggd",
    "WGkRwrrrmkGggd",
    "WGkrrrrmmkGgd.",
    "WGGkrrmmkGggd.",
    ".WGGkkkkGGgd..",
    ".WGGGGGGGgd...",
    ".kkGGkGGgd....",
    "..ykkGggd.....",
    "...yygdd......",
]
HOPPER_HURT = [
    "....WGGGGG....",
    "..WWGGGGGGg...",
    ".WWGGGGGGGGg..",
    ".WGkkGGGkkGgg.",
    "WGGGkkGkkGGgg.",
    "WGGGGkkkGGGggd",
    "WGGGkkGkkGGggd",
    "WGGkkGGGkkGgd.",
    "WGGGGGGGGGggd.",
    ".WGkkkkGGGgd..",
    ".WkmmmmkGgd...",
    "..kmttmkgd....",
    "..ykkkkgd.....",
    "...yygdd......",
]
HOPPER_C = {
    "W": HEAL[3], "G": LEAF[4], "g": LEAF[3], "d": LEAF[2], "k": INK, "r": RED[1], "R": RED[2], "w": WHITE,
    "y": BRASS[3], "m": RED[0], "t": ROSE[1],
}


def feeler(a: Art, pts: Sequence[Pt]) -> None:
    """마디가 보이는 긴 더듬이"""
    rr = [0.9] * len(pts)
    m = a.limb(pts, rr, [DIRT[1]], sep=INK, full=True)
    _, t = along(a, pts, rr)
    paint(a, m & ((t * 6) % 1.0 < 0.55), BRASS[3])


def spring_leg(a: Art, hip: Pt, knee: Pt, ankle: Pt, toe: Pt, far: bool = False, r: float = 4.2) -> None:
    """굵은 넓적다리와 톱니 난 정강이"""
    shin = [DIRT[1], DIRT[2]] if far else [BRASS[1], BRASS[2], BRASS[3]]
    a.limb([ankle, toe], [1.2, 0.9], shin, sep=INK, full=True)
    a.limb([knee, ankle], [1.5, 1.2], shin, sep=INK, full=True)
    dx, dy = ankle[0] - knee[0], ankle[1] - knee[1]
    n = math.hypot(dx, dy)
    # 톱니는 정강이 뒤쪽으로만 난다
    for k in (0.42, 0.62, 0.82):
        x, y = knee[0] + dx * k, knee[1] + dy * k
        a.line([(x + dy / n * 1.8, y - dx / n * 1.8), (x + dy / n * 2.8, y - dx / n * 2.8)], shin[-1])

    def on(t: float) -> Pt:
        return (hip[0] + (knee[0] - hip[0]) * t, hip[1] + (knee[1] - hip[1]) * t)

    pts = [hip, on(0.3), on(0.7), knee]
    m = a.limb(pts, [r * 0.8, r, r * 0.62, 1.7], HOP_FAR if far else HOP, sep=INK, full=True)
    if not far:
        # 넓적다리의 빗살무늬
        core, t = along(a, pts, [r * 0.4, r * 0.5, r * 0.3, 0.4])
        paint(a, m & core & ((t * 7) % 1.0 < 0.34) & (t < 0.8), LEAF[2])


def small_arm(a: Art, pts: Sequence[Pt], far: bool = False) -> None:
    c = [LEAF[1], LEAF[2]] if far else [LEAF[2], LEAF[3], LEAF[4]]
    a.limb(pts, [1.5] * len(pts), c, sep=INK, full=True)
    a.ell(*pts[-1], 1.9, 1.9, [DIRT[2], DIRT[3]] if far else [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True)


def hop_body(a: Art, neck: Pt, waist: Pt, end: Pt, wing: Sequence[Pt]) -> None:
    """등에 접은 날개, 마디 진 배, 허리에 맨 붉은 띠"""
    a.limb(wing, [2.4, 3.0, 2.4, 0.8], HOP_WING, sep=INK, full=True)
    pts = [neck, waist, end]
    rr = [4.4, 4.6, 1.6]
    m = a.limb(pts, rr, [PAPER[0], PAPER[2], PAPER[3]], sep=INK, full=True)
    _, t = along(a, pts, rr)
    paint(a, m & ((t * 9) % 1.0 < 0.24) & (t > 0.4), PAPER[0])
    paint(a, m & (t > 0.4) & (t < 0.52), RED[2])
    paint(a, m & (t >= 0.52) & (t < 0.56), RED[1])


def hopper(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        b = f
        feeler(a, [(18, 9 + b), (23, 6 + b), (30, 7 + b), (36, 12 + b * 2)])
        spring_leg(a, (28, 32), (43, 21 + b), (42, 42.2), (38, 42.8), True, 3.4)
        small_arm(a, [(15, 22 + b), (9, 25 + b), (6, 21 + b)], True)
        hop_body(a, (17, 21 + b), (19, 29 + b), (24, 39), [(23, 18 + b), (28, 24 + b), (33, 31), (37, 37)])
        a.limb([(16, 19 + b), (22, 20.4 + b)], [4.4, 4.0], HOP, sep=INK, full=True)
        spring_leg(a, (25, 33 + b), (38, 16 + b), (32, 42.2), (26, 42.8))
        face(a, 13.6, 13 + b, HOPPER, HOPPER_C)
        feeler(a, [(13, 6 + b), (16, 2.6 + b), (24, 1.6 + b), (32, 4 + b * 2)])
        small_arm(a, [(19, 22 + b), (15, 28 + b), (9.6, 27 + b)])
    elif f == 2:
        feeler(a, [(18, 17), (23, 14), (30, 14), (36, 18)])
        spring_leg(a, (29, 38), (44, 25), (41, 42.2), (37, 42.8), True, 3.4)
        small_arm(a, [(14, 29), (8, 31), (5, 27)], True)
        hop_body(a, (18, 28), (23, 35), (29, 40), [(24, 26), (29, 30), (35, 35), (40, 39)])
        a.limb([(17, 27), (23, 28)], [4.4, 4.0], HOP, sep=INK, full=True)
        spring_leg(a, (26, 37.6), (39, 20), (33, 42.2), (27, 42.8))
        face(a, 13.6, 21, HOPPER, HOPPER_C)
        feeler(a, [(13, 14), (16, 10), (24, 8.6), (32, 11)])
        small_arm(a, [(20, 30), (15, 36), (9.6, 35)])
    elif f == 3:
        feeler(a, [(29, 11), (34, 9), (40, 11), (44, 16)])
        spring_leg(a, (31, 29), (43, 33), (33, 39), (28, 38.4), True, 3.4)
        hop_body(a, (28, 20), (30, 27), (38, 34), [(33, 17), (37, 21), (41, 26), (45, 30)])
        a.limb([(26, 18), (32, 19)], [4.4, 4.0], HOP, sep=INK, full=True)
        spring_leg(a, (28, 30), (15, 26), (4.6, 24.4), (4, 19.6), r=4.6)
        face(a, 23.6, 11, HOPPER, HOPPER_C)
        feeler(a, [(24, 4), (29, 2), (36, 3), (43, 7)])
        small_arm(a, [(30, 21), (36, 23), (40, 19)])
    else:
        feeler(a, [(27, 10), (32, 5), (38, 7), (41, 13)])
        spring_leg(a, (31, 34), (43, 27), (42, 42.2), (38, 42.8), True, 3.4)
        small_arm(a, [(22, 22), (15, 20), (12, 15)], True)
        hop_body(a, (25, 22), (24, 30), (28, 39), [(30, 20), (34, 26), (38, 32), (41, 37)])
        a.limb([(24, 20), (30, 21)], [4.4, 4.0], HOP, sep=INK, full=True)
        spring_leg(a, (29, 34), (39, 19), (34, 42.2), (28, 42.8))
        face(a, 23, 13, HOPPER_HURT, HOPPER_C)
        feeler(a, [(21, 7), (17, 3), (12, 4), (9, 9)])
        small_arm(a, [(26, 24), (19, 27), (14, 24)])
    return a.outline()


# ---------------------------------------------------------------- 불반디
HOOD = [RED[0], RED[1], RED[2], RED[3]]
AMBER = [FOX[1], FOX[2], FOX[3]]

IMP = [
    ".kk........kk.",
    "..kkk....kkk..",
    ".kwwkk..kkwwk.",
    ".kwwwk..kwwwwk",
    ".kkkwk..kkkwwk",
    ".kkkwk..kkkwwk",
    "..kkk....kkkk.",
    "r............r",
    ".kk........kk.",
    "..kkkkkkkkkk..",
    "...kwwmmmmk...",
    "....kttttk....",
    ".....kkkk.....",
]
IMP_TEASE = [
    "..kkk....kkk..",
    ".kwwwk..kk.kk.",
    ".kkkwk........",
    ".kkkwk..kkkkk.",
    ".kwwwk.kk...kk",
    "..kkk.........",
    "r............r",
    ".kkkkkkkkkkkk.",
    "..kwwkwwkwwk..",
    "...kmmttttk...",
    "....kktttttk..",
    "......ktttk...",
    ".......kkk....",
]
IMP_HURT = [
    "..............",
    ".kk........kk.",
    "...kk....kk...",
    ".kkkkk..kkkkk.",
    "...kk....kk...",
    ".kk........kk.",
    "..............",
    "....kkkkkk....",
    "...kmmmmmmk...",
    "...kmttttmk...",
    "....kkkkkk....",
]
IMP_C = {"k": INK, "w": WHITE, "r": RED[2], "m": RED[0], "t": ROSE[1]}


def gauze(a: Art, root: Pt, tip: Pt, r: float, far: bool = False) -> None:
    """얇은 날개. 밝은 판에 맥만 긋는다"""
    mid = (root[0] * 0.4 + tip[0] * 0.6, root[1] * 0.4 + tip[1] * 0.6)
    c = [STEEL[2], STEEL[3]] if far else [STEEL[3], STEEL[4], WHITE]
    m = a.limb([root, mid, tip], [0.8, r, r * 0.6], c, sep=INK, full=True)
    a.line([root, tip], STEEL[1] if far else STEEL[2], m)


def nub(a: Art, pts: Sequence[Pt]) -> None:
    """짧은 팔다리"""
    a.limb(pts, [1.3] * len(pts), [NIGHT[2], NIGHT[4]], sep=INK, full=True)


def imp_body(a: Art, neck: Pt, waist: Pt, end: Pt) -> None:
    """마디 진 배. 꽁무니는 제 불빛에 하얗게 달아올랐다"""
    pts = [neck, waist, end]
    rr = [5.4, 6.4, 4.2]
    m = a.limb(pts, rr, AMBER, sep=BLUE[2], full=True)
    _, t = along(a, pts, rr)
    a._put(m & (t > 0.72), (t > 0.86).astype(int), [FF[2], FF[3]])
    for t0 in (0.3, 0.52, 0.7):
        paint(a, m & (t > t0) & (t < t0 + 0.06), FOX[0])


def imp_head(a: Art, x: float, y: float, rows: Sequence[str], sway: float = 0) -> None:
    """sway는 더듬이가 쏠리는 정도"""
    for root, bend, end in (((-2, -7), (-4.4, -11.4), (-9, -9.4)), ((5, -8), (5, -12), (0.6, -13.6))):
        tip = (x + end[0] + sway, y + end[1])
        a.limb([(x + root[0], y + root[1]), (x + bend[0] + sway * 0.5, y + bend[1]), tip], [0.7] * 3, [NIGHT[4]])
        a.ell(*tip, 1.5, 1.5, [FF[2], FF[3]])
    a.ell(x + 1.6, y - 1, 8.8, 8.4, HOOD, sep=INK, full=True)
    a.ell(x - 0.4, y + 1.2, 7.4, 6.4, AMBER, bias=0.25)
    face(a, x - 0.4, y + 1, rows, IMP_C)


def firefly(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        b = f
        blaze(a, [
            ([(35, 27 + b), (35, 27.1 + b)], [6.8, 6.8]),
            ([(37, 26 + b), (41 + b, 20), (40, 14), (43 - b, 6 + b)], [5.4, 4, 2.4, 0.6]),
            ([(33, 28 + b), (34, 33), (31, 36 - b)], [4, 2, 0.6]),
            ([(39, 28 + b), (43, 25), (45, 19 + b)], [3.4, 1.8, 0.6]),
        ], (34, 27 + b))
        gauze(a, (26, 20 + b), (37, 6 + b * 4), 3.6, True)
        imp_body(a, (22, 21 + b), (26, 26 + b), (33, 27 + b))
        gauze(a, (25, 19 + b), (29, 4 + b * 4), 3.8)
        nub(a, [(25, 30 + b), (24, 34 + b), (21, 34 + b)])
        nub(a, [(20, 27 + b), (15, 30 + b), (12, 28 + b)])
        imp_head(a, 14, 17 + b, IMP)
    elif f == 2:
        blaze(a, [
            ([(35, 25), (35, 25.1)], [6.4, 6.4]),
            ([(36, 23), (41, 20), (45, 13)], [5, 3, 0.6]),
            ([(37, 26), (42, 26), (46, 23)], [5, 2.6, 0.6]),
            ([(35, 28), (40, 31), (45, 31)], [4, 2, 0.6]),
        ], (33, 25))
        gauze(a, (25, 18), (39, 10), 3.4, True)
        imp_body(a, (20, 22), (26, 25), (33, 25))
        gauze(a, (24, 18), (35, 4.4), 3.8)
        nub(a, [(26, 30), (30, 33), (33, 32)])
        nub(a, [(18, 28), (21, 32), (25, 32)])
        imp_head(a, 13, 19, IMP, 5)
    elif f == 3:
        # 몸을 돌려 불붙은 꽁무니를 들이민다
        blaze(a, [
            ([(13, 26), (13, 26.1)], [9.4, 9.4]),
            ([(12, 24), (7, 17), (7, 11), (3, 5)], [7, 4.4, 2.4, 0.6]),
            ([(8, 27), (4, 23), (2.4, 16)], [5, 2.4, 0.6]),
            ([(10, 30), (6, 34), (2.4, 35)], [5, 2.6, 0.6]),
            ([(15, 21), (15, 14), (12, 8)], [4, 2.2, 0.6]),
            ([(15, 31), (13, 34), (9, 37)], [4, 1.8, 0.6]),
        ], (15, 26))
        gauze(a, (31, 20), (43, 7), 3.6, True)
        gauze(a, (32, 23), (44, 17), 3.4)
        imp_body(a, (30, 23), (24, 27), (16, 26))
        nub(a, [(27, 32), (31, 36), (35, 35)])
        nub(a, [(22, 31), (24, 35), (28, 36.4)])
        imp_head(a, 30, 16, IMP_TEASE, 5)
        nub(a, [(33, 25), (38, 28), (41, 25)])
    else:
        blaze(a, [
            ([(37, 31), (37, 31.1)], [4.4, 4.4]),
            ([(39, 30), (42, 26), (41, 21)], [3.4, 2, 0.6]),
            ([(36, 32), (39, 35), (43, 35)], [3, 1.6, 0.6]),
        ], (36, 31))
        gauze(a, (31, 21), (44, 16), 3.2, True)
        imp_body(a, (27, 21), (30, 26), (35, 30))
        gauze(a, (31, 22), (43, 25), 3.0)
        nub(a, [(28, 30), (24, 33), (22, 31)])
        nub(a, [(23, 25), (17, 26), (14, 23)])
        imp_head(a, 22, 17, IMP_HURT, -4)
    a.outline()
    for x, y in {2: [(42, 36)], 4: [(7, 14), (12, 33), (44, 9)]}.get(f, []):
        a.cv.grid(x - 2, y - 2, ["..k..", ".kck.", "kcbck", ".kbk.", "..k.."], {"k": INK, "b": FF[2], "c": FF[3]})
    return a


# ---------------------------------------------------------------- 싸리도치
FUR = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
CREAM = [PAPER[0], PAPER[2], PAPER[3]]
QUILL = [DIRT[0], DIRT[1], DIRT[3], DIRT[4]]

DOCHI = [
    "....fffffffff....",
    "....fffffffffff..",
    "....PPfffPPPfff..",
    "....kkPPPkkkPPff.",
    "...PkwPPPkwwkPPf.",
    "kkPPkkPPPkkwkPPp.",
    "kkkPPPPPPkkkPPPp.",
    "kkPPPPPPPPPrrPpp.",
    ".ssPPkPPPkPrrPp..",
    "..sssPkkkkPPPp...",
    "....sssmtkPpp....",
    "......sspp.......",
]
DOCHI_HURT = DOCHI[:3] + [
    "...kkPPPPPkkPPff.",
    "...PkkPPPkkPPPPf.",
    "kkPkkPPPPPkkPPPp.",
    "kkkPPPPPPPPPPPPp.",
    "kkPPPPPPPPPrrPpp.",
    ".ssPPkkkkkPrrPp..",
    "..ssskmmmkPPPp...",
    "....sskttmkpp....",
    "......skkkp......",
]
DOCHI_C = {
    "f": DIRT[3], "P": PAPER[3], "p": PAPER[1], "s": PAPER[2], "k": INK, "w": WHITE, "r": ROSE[2], "m": RED[0], "t": ROSE[1],
}
# 싸리비의 끝. 묶은 자리가 원점이고 위가 바깥이다
BESOM = [
    (-14, -9), (-11.6, -13), (-8, -13.4), (-5, -16), (-2, -15), (1, -17), (4, -15), (7, -15.4), (9.6, -12.6), (12.4, -11.6), (14, -7.6),
]


def broom_back(a: Art, x: float, y: float, ang: float, tips: Sequence[Pt] = BESOM) -> None:
    """등에 난 싸리 가시 다발. (x, y)는 새끼줄로 묶은 자리, ang은 다발이 선 방향에서 돈 각도"""
    a.pose(ang, (0, 0), (x, y))
    bristles(a, ((-6, 0), (6, 0)), tips)
    m = a.limb([(0, 9), (0, 1)], [8.6, 6.6], QUILL, sep=INK, full=True)
    for i in range(-5, 6, 2):
        a.line([(i * 1.4, 14), (i, 0)], DIRT[1] if i % 4 == 1 else DIRT[4], m)
    rope(a, (-6.6, 0.6), (6.6, 0.6))
    # 군데군데 남은 싸리꽃
    for i in (1, 4, 6, 9):
        x0, y0 = tips[i][0] * 0.8, tips[i][1] * 0.8
        a.stamp(x0, y0, [(0, 0), (1, 0), (0, 1)], ROSE[2])
        a.stamp(x0, y0, [(1, 1)], ROSE[1])
    a.pose()


def spikes(a: Art, x: float, y: float, r: float, angs: Sequence[float], n: float) -> None:
    """(x, y) 둘레 r에서 바깥으로 뻗은 짧은 가시. 각도는 위가 0이고 시계 방향"""
    for i, g in enumerate(angs):
        t = math.radians(g)
        ux, uy = math.sin(t), -math.cos(t)
        a.limb([(x + ux * r, y + uy * r), (x + ux * (r + n), y + uy * (r + n))], [2.0, 0.5], QUILL[1:] if i % 2 else QUILL[:3], sep=DIRT[0])


def dochi_arm(a: Art, pts: Sequence[Pt]) -> None:
    a.limb(pts, [1.8] * len(pts), FUR, sep=INK, full=True)
    a.ell(*pts[-1], 1.8, 1.8, CREAM)


def dochi_foot(a: Art, x: float, y: float = 41.8, far: bool = False) -> None:
    a.limb([(x + 1.4, y), (x - 2, y + 0.2)], [1.8, 1.7], CREAM[:2] if far else CREAM, sep=INK, full=True)


def dochi_trunk(a: Art, x: float, y: float) -> None:
    """둥근 배와 새끼줄 허리띠"""
    a.ell(x, y, 8, 8.4, FUR, sep=INK, full=True)
    a.ell(x - 2.4, y + 0.6, 4.8, 6.6, CREAM)
    rope(a, (x - 7, y + 2.6), (x + 7.2, y + 2.6))
    a.line([(x - 3, y + 4), (x - 4, y + 7)], ROPE[1])
    a.line([(x - 3, y + 4), (x - 1.6, y + 7)], ROPE[0])


def dochi_head(a: Art, x: float, y: float, rows: Sequence[str] = DOCHI) -> None:
    spikes(a, x + 1, y, 5, [100, -34, 74, -10, 48, 14, 32], 6.4)
    a.ell(x + 1, y, 6.6, 6, FUR, sep=INK, full=True)
    face(a, x, y, rows, DOCHI_C)
    a.ell(x + 7, y - 4, 2.6, 2.6, [DIRT[1], DIRT[2], DIRT[3]], sep=INK, full=True)
    a.stamp(x + 7, y - 4, [(0, 0), (-1, 0), (0, 1), (-1, 1)], ROSE[1])


def dochi(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        b = f
        broom_back(a, 29, 20 + b, 36)
        dochi_foot(a, 26, far=True)
        dochi_trunk(a, 21, 33.6 + b * 0.5)
        dochi_foot(a, 17)
        dochi_head(a, 16.4, 21 + b)
        dochi_arm(a, [(25, 30 + b), (29, 33 + b), (26, 36 + b)])
        dochi_arm(a, [(15, 30 + b), (9.6, 32 + b), (7, 28.6 + b)])
    elif f == 2:
        # 한 발을 들고 어깨춤을 춘다
        broom_back(a, 29, 19, 22)
        dochi_arm(a, [(26, 29), (33, 29), (36, 24)])
        dochi_foot(a, 25)
        dochi_trunk(a, 22, 32.6)
        dochi_foot(a, 13, 39)
        dochi_head(a, 18, 20.4)
        dochi_arm(a, [(16, 29), (9, 29), (6, 24)])
    elif f == 3:
        broom_back(a, 18.6, 27, -96,[(x * 0.92, y) for x, y in BESOM])
        dochi_foot(a, 40, far=True)
        dochi_trunk(a, 34, 32.6)
        dochi_foot(a, 31)
        dochi_arm(a, [(38, 30), (42, 32), (44, 28)])
        dochi_head(a, 33, 20)
    else:
        broom_back(a, 31, 22, 46, [(x * 0.92, y * 0.9) for x, y in BESOM])
        dochi_foot(a, 30, far=True)
        dochi_trunk(a, 25, 33.4)
        dochi_foot(a, 19)
        dochi_head(a, 21, 20.6, DOCHI_HURT)
        dochi_arm(a, [(29, 30), (34, 32), (34, 36)])
        dochi_arm(a, [(19, 30), (13, 29), (10, 32)])
    a.outline()
    dust = {"a": PAPER[3], "b": PAPER[2], "c": PAPER[0]}
    if f == 3:
        a.cv.grid(2, 38, [
            "...........bb....",
            "..bb..b...baab..b",
            ".baabbab.baaabc..",
            "bbaaabbbcbaabbcb.",
            ".cbbbcc.cccbbcc.c",
        ], dust)
    elif f == 4:
        # 빠진 싸리 가지
        twig = {"a": DIRT[4], "b": DIRT[2], "k": INK}
        a.cv.grid(3, 11, ["....kk", "..kkak", "kkabk.", "kbkk..", "kk...."], twig).grid(5, 21, ["kkk..", "kaakk", ".kkbk", "...kk"], twig)
    return a


# ---------------------------------------------------------------- 외다리왜가리
HERON = [
    "............nccc..........",
    "..........WWWnnccc........",
    ".........WkWWWWnnncccc....",
    ".........WkkkWWWnnc..ncccc",
    "..yyYYYYWWykkkWWWsnnc...cc",
    "yYYYYyyyWWyykWWWWs..nnc...",
    "..oooyyyyWWWWWWWss........",
    ".....oooo.WWWWWss.........",
    "...........sWWss..........",
]
HERON_HURT = [
    ".................n..nc....",
    "..YY........ncccnn.nc.....",
    "...YYyy...WWWWnnnncc......",
    "....oYYyyWkWWkWWnnc.......",
    "......ooymWkkWWWWsnnccc...",
    "......yymmWkkWWWWs...ncc..",
    "...YYYyymWkWWkWWss........",
    ".YYyyoo...WWWWWss.........",
    "...........sWWss..........",
]
HERON_DIVE = [
    "...............nccc...",
    "..........nccccnncccc.",
    "........WWnnnccc..nccc",
    "......WWWWWWnnnc....cc",
    ".....WkkWWWWWnncc.....",
    ".....WykkkWWWWnc......",
    "....WWyykWWWWWs.......",
    "....yWWWWWWWWs........",
    "...yYyWWWWWss.........",
    "...YYyoWWss...........",
    "..yYyo................",
    "..YYyo................",
    ".yYyo.................",
    ".YYo..................",
    ".Yy...................",
    "yYo...................",
    "yo....................",
]
HERON_C = {"k": INK, "c": NIGHT[1], "n": NIGHT[2],"W": WHITE, "s": STEEL[3], "y": BRASS[2], "Y": BRASS[3], "o": BRASS[1], "m": RED[1]}
PLUME = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
BREAST = [STEEL[2], STEEL[3], STEEL[4]]
NAPE = [STEEL[2], STEEL[3], STEEL[4], WHITE]
SHANK = [BRASS[0], BRASS[1], BRASS[2]]


def stilt(a: Art, hip: Pt, joint: Pt, foot: Pt, air: bool = False) -> None:
    """긴 외다리. 새의 발목은 뒤로 꺾인다. air면 발가락이 아래로 늘어진다"""
    x, y = foot
    for p in ((x - 4, y + 3), (x - 1, y + 4.4), (x + 1.6, y + 3)) if air else ((x - 5.4, y), (x + 3.4, y)):
        a.limb([(x, y), p], [0.9, 0.9], SHANK[:2])
    mid = (hip[0] * 0.55 + joint[0] * 0.45, hip[1] * 0.55 + joint[1] * 0.45)
    a.limb([mid, joint], [1.2, 1.4], SHANK, sep=INK, full=True)
    a.limb([joint, foot], [1.5, 1.1], SHANK, sep=INK, full=True)
    a.limb([hip, mid], [3.6, 1.7], BREAST, sep=INK, full=True)


def tucked_foot(a: Art, x: float, y: float) -> None:
    """배 밑에 접어 넣은 다른 발"""
    a.limb([(x + 5, y - 2), (x, y)], [1.1, 1.0], SHANK, sep=INK, full=True)
    for dx, dy in ((-2.4, 0.6), (-1.6, 2.2), (0.4, 2.8)):
        a.line([(x, y), (x + dx, y + dy)], BRASS[2])


def heron_neck(a: Art, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """앞쪽에 검은 점줄이 든 흰 목"""
    m = a.limb(pts, rr, NAPE, sep=STEEL[2])
    front, t = along(a, [(x - 1, y + 0.4) for x, y in pts], [0.8] * len(pts))
    paint(a, m & front & ((t * 7) % 1.0 < 0.5) & (t > 0.15) & (t < 0.8), STEEL[0])


def heron_body(a: Art, chest: Pt, back: Pt, tail: Pt) -> None:
    """가슴 털, 접은 날개, 검은 칼깃"""
    (x0, y0), (x1, y1), (x2, y2) = chest, back, tail
    a.limb([back, tail], [4, 1.2], [NIGHT[1], NIGHT[2], NIGHT[3]], sep=INK, full=True)
    a.limb([chest, back], [5.4, 5], BREAST, sep=INK, full=True)
    for dx, n in ((-2.6, 4), (0, 6), (2.6, 5)):
        a.limb([(x0 + dx, y0 + 3), (x0 + dx - 1.4, y0 + 4 + n)], [1.6, 0.5], BREAST, sep=STEEL[2])
    m = a.limb([(x0 + 3, y0 - 0.6), (x1, y1 - 0.6), (x2 - 1, y2 - 1)], [3.8, 4.8, 1], PLUME, sep=INK, full=True)
    for k in (1.6, 3.4):
        a.line([(x1 - 4, y1 + k - 1), (x2 - 2, y2 - 2 + k * 0.5)], STEEL[0], m)
    a.limb([(x0 + 2, y0 - 2), (x0 + 5, y0 - 1)], [1.6, 1.4], NIGHT[1:3], clip=m)


def heron_wing(a: Art, root: Pt, wrist: Pt, tips: Sequence[Pt], far: bool = False) -> None:
    """편 날개. 검은 칼깃 위에 잿빛 덮깃을 얹는다"""
    n = len(tips)
    for i in reversed(range(n)):
        k = max(0.0, (i - n * 0.4) / n)
        p = (wrist[0] + (root[0] - wrist[0]) * k, wrist[1] + (root[1] - wrist[1]) * k)
        t = tips[i]
        mid = (p[0] * 0.4 + t[0] * 0.6, p[1] * 0.4 + t[1] * 0.6)
        a.limb([p, mid, t], [1.8, 2.0, 0.9], NIGHT[1:3] if far else NIGHT[1:4], sep=INK, full=True)
        a.limb([p, (p[0] * 0.55 + t[0] * 0.45, p[1] * 0.55 + t[1] * 0.45)], [2.2, 1.7], PLUME[:3] if far else PLUME[1:], sep=STEEL[0])
    a.limb([root, wrist], [3, 1.8], PLUME[:3] if far else PLUME[1:], sep=STEEL[0], full=True)


def heron(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        b = f
        stilt(a, (28, 25 + b), (31, 33), (27, 42.6))
        tucked_foot(a, 22, 30 + b)
        heron_body(a, (22, 19 + b), (30, 22 + b), (42, 28 + b))
        heron_neck(a, [(21, 19 + b), (16.4, 16.4 + b), (20.6, 11.6 + b), (18, 7 + b)], [3.6, 2.5, 2.2, 2.6])
        face(a, 15, 6.4 + b, HERON, HERON_C)
    elif f == 2:
        # 무릎을 접어 몸을 낮추고 목을 당겨 겨눈다
        stilt(a, (30, 33), (40, 36), (27, 42.6))
        heron_body(a, (22, 30), (30, 30.6), (43, 27))
        heron_neck(a, [(20, 30), (15, 28), (20, 22), (18, 18)], [4, 3, 2.6, 2.6])
        face(a, 15, 17.4, HERON, HERON_C)
    elif f == 3:
        heron_wing(a, (28, 16), (22, 8), [(11, 4), (14, 2.4), (18, 1.8), (22, 2)], True)
        stilt(a, (33, 22), (43, 28), (34, 36), True)
        heron_body(a, (25, 19), (32, 20), (44, 21))
        heron_neck(a, [(24, 19), (18, 16), (14, 19), (13, 25)], [4, 3, 2.6, 2.6])
        face(a, 12.6, 32, HERON_DIVE, HERON_C)
        heron_wing(a, (29, 18), (33, 10), [(27, 2.6), (31, 2), (35.4, 2.4), (39.6, 4), (43, 7), (45, 11), (44.6, 15)])
    else:
        stilt(a, (32, 28), (37, 34), (29, 42.6))
        heron_wing(a, (31, 24), (38, 17), [(41, 7), (45, 11), (45, 17), (44, 23)])
        heron_body(a, (27, 24), (34, 26), (43, 34))
        heron_neck(a, [(26, 23), (22, 18), (24, 12), (25, 9)], [3.8, 2.7, 2.3, 2.6])
        face(a, 22.6, 8, HERON_HURT, HERON_C)
        a.cv.grid(6, 24, ["..WW", ".WWs", "Wss.", "s..."], HERON_C)
    return a.outline()


# ---------------------------------------------------------------- 저장
MOBS: dict[str, Callable[[int], Art]] = {
    "hopper": hopper,
    "dokbul": firefly,
    "broom": dochi,
    "onefoot": heron,
}
# 떠 있는 불반디와 뛰어오른 프레임은 발이 바닥선에 닿지 않는다
AIR: dict[str, tuple[int, int] | dict[int, tuple[int, int]]] = {"hopper": {3: (1, 11)}, "onefoot": {3: (1, 7)}, "dokbul": (6, 14)}


def main() -> None:
    done = {}
    for name, draw in MOBS.items():
        im = sheet([[draw(f).cv for f in range(5)]], 48, 48)
        check(name, im, air=AIR.get(name, (0, 0)), ground=44)
        done[name] = im
    for name, im in done.items():
        save(im, f"mob_{name}.png")


if __name__ == "__main__":
    main()
