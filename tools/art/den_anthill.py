"""곁 사냥터 "개미 둑": 일개미, 병정개미, 불개미, 개미귀신, 개미알과 여왕개미, 더듬이 노리개.

실행: python3 tools/art/den_anthill.py
결과: public/assets/mobs_anthill.png(48x48, 다섯 칸씩 한 줄에 한 종), public/assets/boss_antqueen.png(144x112 여섯 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, build, drape
from mob_kit import WHITE, Art, Pt, Ramp, along, check, face, paint, spline
from pix import INK, PAL, Cv, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"]
RED, FIRE, FOX, ROSE, BRASS = P["red"], P["fire"], P["fox"], P["rose"], P["brass"]
LEAF, NIGHT, STEEL, ROCK, BLUE = P["leaf"], P["night"], P["steel"], P["rock"], P["blue"]

EYE = {"k": INK, "w": WHITE, "r": ROSE[1], "m": RED[0], "t": ROSE[2]}


# ---------------------------------------------------------------- 개미가 함께 쓰는 것
def feeler(a: Art, root: Pt, elbow: Pt, tip: Pt, c: Ramp) -> None:
    """한 번 꺾인 더듬이. 끝이 곤봉처럼 굵다"""
    a.limb([root, elbow], [0.8, 0.8], c[:2], sep=INK, full=True)
    a.limb([elbow, tip], [0.8, 1.5], c, sep=INK, full=True)


def leg(a: Art, hip: Pt, knee: Pt, foot: Pt, c: Ramp, r: float = 1.4) -> None:
    """마디에서 각지게 꺾이는 다리"""
    x, y = foot
    a.limb([knee, foot, (x - 1.4, y + 0.2)], [r * 0.9, r * 0.75, r * 0.7], c, sep=INK, full=True)
    a.limb([hip, knee], [r * 1.15, r], c, sep=INK, full=True)


def gaster(a: Art, x: float, y: float, rx: float, ry: float, c: Ramp, rot: float = 0) -> np.ndarray:
    """마디 진 꽁무니"""
    m = a.ell(x, y, rx, ry, c, rot=rot, sep=INK, full=True)
    t = math.radians(rot)
    u = (a.xx - x) * math.cos(t) + (a.yy - y) * math.sin(t)
    v = -(a.xx - x) * math.sin(t) + (a.yy - y) * math.cos(t)
    for k in (-0.3, 0.22, 0.66):
        d = u - rx * (k + 0.22 * (1 - (v / ry) ** 2))
        paint(a, m & (np.abs(d) < 0.5), c[0])
    return m


def drops(a: Art, pts: Sequence[Pt], c: str, lit: str) -> None:
    for x, y in pts:
        a.cv.grid(int(x) - 2, int(y) - 3, ["..k..", ".kck.", "klcck", "klcck", ".kkk."], {"k": INK, "c": c, "l": lit})


# ---------------------------------------------------------------- 일개미
SOIL = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
SOIL_FAR = [DIRT[0], DIRT[1]]
GRAIN = [IV[1], IV[2], IV[3], WHITE]
SASH = [BLUE[1], BLUE[2], BLUE[3]]

WORK = [
    ".wwww...wwww..",
    "wwwwww.wwwwww.",
    "wkkwww.wkkwww.",
    "wkkwww.wkkwww.",
    "wkkwww.wkkwww.",
    ".wwww...wwww..",
    "r............r",
    "...k....k.....",
    "....kkkk......",
]
WORK_PUFF = [
    "kk........kkk.",
    ".wkk....kkww..",
    "wwwww..wwwwww.",
    "wkkww..wkkwww.",
    "wkkww..wkkwww.",
    ".www....wwww..",
    "r............r",
    "..kkkkkkkk....",
    "..kwkwwkwk....",
    "..kkkkkkkk....",
]
WORK_YELL = [
    "kk........kkk.",
    ".wkk....kkww..",
    "wwwww..wwwwww.",
    "wkkww..wkkwww.",
    ".kkw....kkww..",
    "..kkkkkkk....r",
    ".kwwwwwwwk....",
    ".kmmmmmmmk....",
    "..kmtttmk.....",
    "...kkkkk......",
]
WORK_HURT = [
    "kk..k...k..kk.",
    "..kk.....kk...",
    "kk..k...k..kk.",
    "..............",
    "r..kkkkkk....r",
    "..kmmmmmmk....",
    "..kkttttkk....",
    "....kttk......",
    ".....kk.......",
]


def grain(a: Art, x: float, y: float, rot: float, rx: float = 19, ry: float = 8.4) -> None:
    """쌀알. 한쪽 모서리에 쌀눈이 박혔다"""
    m = a.ell(x, y, rx, ry, GRAIN, rot=rot, sep=INK, full=True, bias=0.12)
    t = math.radians(rot)

    def on(u: float, v: float) -> Pt:
        return (x + u * math.cos(t) - v * math.sin(t), y + u * math.sin(t) + v * math.cos(t))

    for v, u0, u1 in ((-0.1, -0.1, 0.6), (0.42, -0.3, 0.35)):
        a.line([on(rx * u0, ry * v), on(rx * u1, ry * v)], IV[2], m)
    a.ell(*on(-rx * 0.82, ry * 0.42), rx * 0.24, ry * 0.5, [PAPER[1], PAPER[2], PAPER[3]], rot=rot - 24, sep=PAPER[0], full=True, clip=m)


def ant_head(a: Art, x: float, y: float, rows: Sequence[str], tail: float = 0) -> None:
    """머리띠를 두른 머리. tail은 띠 자락이 날리는 정도"""
    # 턱 밑으로 삐져나온 작은 집게턱
    for dx, s in ((-6, 1), (2.6, -1)):
        a.limb([(x + dx, y + 5), (x + dx - s * 0.6, y + 8), (x + dx + s * 2, y + 9.6)], [1.4, 1.3, 0.5], [DIRT[1], DIRT[3], DIRT[5]], sep=INK, full=True)
    a.limb([(x + 6, y - 3), (x + 10, y - 2 - tail), (x + 13, y + 1 - tail * 2)], [1.2, 1.5, 1.8], SASH, sep=INK, full=True)
    m = a.ell(x, y, 8.4, 7.8, SOIL, sep=INK, full=True, bias=0.12)
    band = m & (a.yy >= y - 6.4) & (a.yy < y - 3.2)
    a._put(band, (a.xx < x + 3).astype(int) + (a.yy < y - 5), SASH)
    paint(a, m & (a.yy >= y - 3.2) & (a.yy < y - 2.2), DIRT[0])
    a.ell(x - 1, y + 2.6, 6.8, 5, [DIRT[2], DIRT[3], DIRT[4]], clip=m & (a.yy >= y - 2.2), bias=0.2)
    face(a, x - 0.4, y + 2, rows, EYE)


def ant(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        b = f
        feeler(a, (9, 24 + b), (3.6, 20.6 + b), (2.6, 28 + b * 2), SOIL)
        leg(a, (26, 36 + b), (30, 37), (31, 43.4), SOIL_FAR, 1.1)
        leg(a, (20, 35 + b), (18, 38), (18, 43.4), SOIL_FAR, 1.1)
        a.limb([(14, 26 + b), (10, 20 + b), (10, 17 + b)], [1.5] * 3, SOIL_FAR, sep=INK, full=True)
        gaster(a, 36, 35.4 + b * 0.5, 8.4, 6, SOIL, 14)
        a.limb([(20, 33 + b), (25, 35 + b), (28, 35 + b)], [4.2, 3.4, 1.8], SOIL, sep=INK, full=True)
        leg(a, (26, 36 + b), (36, 38.6), (38, 43.4), SOIL, 1.2)
        leg(a, (22, 36 + b), (25, 39), (25, 43.4), SOIL, 1.2)
        grain(a, 24, 11.6 + b, -5)
        ant_head(a, 15, 26 + b, WORK)
        a.limb([(23, 33 + b), (31, 28 + b), (30, 19 + b)], [1.7, 1.6, 1.5], SOIL, sep=INK, full=True)
    elif f == 2:
        # 뒤로 쏠린 쌀알에 끌려가며 종종걸음 친다
        feeler(a, (10, 26), (4.4, 22), (2.6, 29), SOIL)
        leg(a, (24, 38), (32, 38), (35, 42.4), SOIL_FAR)
        leg(a, (20, 37), (14, 37), (9, 41), SOIL_FAR)
        a.limb([(16, 28), (12, 22), (13, 17)], [1.5] * 3, SOIL_FAR, sep=INK, full=True)
        gaster(a, 35, 34, 8.4, 6, SOIL, -14)
        a.limb([(20, 35), (25, 36.4), (28, 35.6)], [4.2, 3.4, 1.8], SOIL, sep=INK, full=True)
        leg(a, (25, 38), (28, 41), (25, 43.4), SOIL)
        leg(a, (21, 38), (17, 41), (12, 43.4), SOIL)
        grain(a, 27, 13, 14)
        ant_head(a, 16, 28.4, WORK_PUFF, 1)
        a.limb([(23, 35), (32, 31), (32, 23)], [1.7, 1.6, 1.5], SOIL, sep=INK, full=True)
    elif f == 3:
        # 쌀알을 앞으로 내리찍는다
        feeler(a, (27, 11), (21, 5), (15, 8), SOIL)
        gaster(a, 39.4, 26, 6.6, 5.4, SOIL, 50)
        leg(a, (34, 30), (42, 35), (43, 43.4), SOIL_FAR, 1.2)
        a.limb([(30, 25), (34, 29), (37, 27)], [4.2, 3.6, 1.8], SOIL, sep=INK, full=True)
        leg(a, (32, 31), (36, 37), (33, 43.4), SOIL, 1.2)
        grain(a, 14.4, 34, -28, 13.6, 8)
        ant_head(a, 28, 16, WORK_YELL, 3)
        a.limb([(31, 25), (28, 31), (21, 30)], [1.7, 1.6, 1.5], SOIL, sep=INK, full=True)
    else:
        # 제 쌀알에 깔린다
        feeler(a, (15, 27), (6, 24), (3, 30), SOIL)
        a.limb([(20, 37), (10, 40), (4, 37)], [1.4] * 3, SOIL_FAR, sep=INK, full=True)
        gaster(a, 36, 37, 8.6, 5.4, SOIL, 8)
        a.limb([(21, 37), (26, 38), (29, 37.6)], [4.2, 3.4, 1.8], SOIL, sep=INK, full=True)
        leg(a, (26, 40), (35, 42), (42, 43.4), SOIL)
        ant_head(a, 18, 33.4, WORK_HURT, -1)
        grain(a, 26, 17.6, 16)
        a.limb([(24, 38), (28, 42), (23, 43.2)], [1.7, 1.6, 1.5], SOIL, sep=INK, full=True)
    a.outline()
    if f == 2:
        drops(a, [(4, 15)], BLUE[3], WHITE)
    elif f == 3:
        chip = {"k": INK, "w": WHITE, "s": IV[2]}
        a.cv.grid(1, 21, [".kk.", "kwsk", ".kk."], chip).grid(6, 14, [".k.", "kwk", ".k."], chip)
    elif f == 4:
        drops(a, [(4, 19)], BLUE[3], WHITE)
    return a


# ---------------------------------------------------------------- 병정개미
IRON = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
IRON_FAR = [NIGHT[1], NIGHT[2]]
HORN = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
BLADE = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]

STERN = [
    "kkkk........kkkkk",
    ".kkkkk....kkkkkk.",
    "..kkkkk..kkkkk...",
    ".kwwwkk..kkwwwwk.",
    ".kkkwwk..kkkwwwk.",
    ".kkkwwk..kkkwwwk.",
    "..kkkk....kkkkk..",
]
# 어두운 얼굴이라 찡그린 눈은 밝은 줄로 긋는다
STERN_HURT = [
    "ww..........ww..",
    ".www......www...",
    "...ww....ww.....",
    ".www......www...",
    "ww..........ww..",
    "................",
    "....kkkkkk......",
    "...kttttttk.....",
    "....kkkkkk......",
]


def leaf_shield(a: Art, x: float, y: float, rot: float, rx: float = 8.4, ry: float = 12, stem: float = 3.4) -> None:
    """잎자루를 손잡이로 쥔 나뭇잎 방패"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    if stem:
        a.limb([(0, ry - 2), (0.6, ry + stem)], [1, 1], BLADE[:2], sep=INK, full=True)
    m = a.poly([(0, -ry), (rx * 0.55, -ry * 0.66), (rx, -ry * 0.1), (rx * 0.86, ry * 0.5), (rx * 0.3, ry * 0.92), (0, ry),
                (-rx * 0.3, ry * 0.92), (-rx * 0.86, ry * 0.5), (-rx, -ry * 0.1), (-rx * 0.55, -ry * 0.66)], BLADE[2], sep=INK, full=True)
    x0, y0 = a.at(0, 0)
    c, s = math.cos(a.ang), math.sin(a.ang)
    u = (a.xx - x0) * c + (a.yy - y0) * s
    v = -(a.xx - x0) * s + (a.yy - y0) * c
    paint(a, m & (u < -0.6) & (v < ry * 0.5), BLADE[3])
    paint(a, m & (u > rx * 0.55), BLADE[1])
    for k in (-0.5, -0.05, 0.4):
        for q in (-1, 1):
            a.line([(0, ry * (k + 0.24)), (q * rx * 0.8, ry * (k - 0.06))], BLADE[1] if q < 0 else BLADE[0], m)
    a.line([(0, -ry + 1), (0, ry)], P["leaf"][0], m)
    # 벌레 먹은 자리
    a.stamp(rx * 0.4, -ry * 0.36, [(0, 0), (1, 0), (0, 1), (1, 1)], INK)
    a.ang, a.piv, a.off = keep


def pincer(a: Art, pts: Sequence[Pt], r: float, teeth: Sequence[tuple[Pt, Pt]] = ()) -> None:
    for p, q in teeth:
        a.limb([p, q], [1.2, 0.5], HORN[1:], sep=INK, full=True)
    a.limb(pts, [r, r, r * 0.8, 0.6], HORN, sep=INK, full=True)


def acorn_cap(a: Art, x: float, y: float, rot: float = 0) -> None:
    """도토리 깍정이로 만든 투구"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    a.limb([(0, -4), (1.2, -6)], [1.1, 1.3], [DIRT[1], DIRT[3]], sep=INK, full=True)
    m = a.ell(0, 0, 8.4, 5.4, [DIRT[0], DIRT[1], DIRT[2], DIRT[4]], sep=INK, full=True, clip=a.poly_mask([(-10, -8), (10, -8), (10, 1.4), (-10, 1.4)]))
    paint(a, m & ((a.xx + a.yy) % 3 == 0) & ((a.xx - a.yy) % 3 != 1), DIRT[1])
    a.limb([(-8, 1.9), (8, 1.9)], [1.2] * 2, [DIRT[2], DIRT[4]], sep=INK, full=True)
    a.ang, a.piv, a.off = keep


def big_head(a: Art, x: float, y: float, rows: Sequence[str], bite: float = 0, tilt: float = 0) -> None:
    """몸의 절반인 머리. bite는 집게턱이 벌어진 정도"""
    a.pose(tilt, (0, 0), (x, y))
    pincer(a, [(6, 7), (11 + bite, 12), (8 + bite, 17), (0 + bite, 19)], 2.8, [((7 + bite, 15), (4 + bite, 14))])
    pincer(a, [(-7, 7), (-12 - bite, 12), (-10 - bite, 17), (-3 - bite, 19)], 2.8, [((-9 - bite, 15), (-6 - bite, 14))])
    a.limb([(-3, -2), (4, -1)], [10, 11], IRON, sep=INK, full=True, bias=0.08)
    a.line([(-8, 9), (-6, 7), (2, 7), (4, 9)], INK)
    face(a, -1.6, 1.6, rows, {**EYE, "w": BRASS[3]})
    a.pose()


def soldier(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        b = f
        gaster(a, 38.4, 34 + b * 0.5, 7, 6.4, IRON, 24)
        leg(a, (28, 36), (24, 40), (21, 43), IRON_FAR, 1.8)
        a.limb([(24, 28 + b), (29, 33 + b), (33, 33 + b)], [5, 4.6, 2], IRON, sep=INK, full=True)
        leg(a, (31, 36), (40, 40), (40, 43), IRON, 1.9)
        leg(a, (28, 37), (32, 40), (29, 43), IRON, 1.9)
        feeler(a, (9, 11 + b), (5, 6 + b), (2.6, 12 + b * 2), IRON)
        feeler(a, (24, 11 + b), (31, 5 + b), (35, 9 + b * 2), IRON)
        big_head(a, 16, 21 + b, STERN)
        acorn_cap(a, 17, 9.4 + b, 4)
        leaf_shield(a, 35, 27 + b, 10)
        a.limb([(28, 30 + b), (31, 34 + b), (35, 32 + b)], [1.8] * 3, IRON, sep=INK, full=True)
    elif f == 2:
        # 방패를 앞세우고 웅크린다
        gaster(a, 40, 35, 6.4, 6.4, IRON, 24)
        leg(a, (30, 37), (26, 41), (23, 43), IRON_FAR, 1.8)
        a.limb([(27, 31), (31, 35), (35, 35)], [5, 4.6, 2], IRON, sep=INK, full=True)
        leg(a, (33, 37), (42, 40), (42, 43), IRON, 1.9)
        leg(a, (30, 38), (34, 41), (31, 43), IRON, 1.9)
        feeler(a, (12, 14), (7, 8), (4, 14), IRON)
        feeler(a, (28, 13), (35, 8), (39, 13), IRON)
        big_head(a, 21, 22, STERN)
        acorn_cap(a, 22, 10.4, 4)
        a.limb([(31, 33), (26, 36), (20, 36)], [1.9] * 3, IRON, sep=INK, full=True)
        leaf_shield(a, 13.4, 35.4, -8, 9.4, 8.2, 0)
        a.limb([(20, 36), (15, 36.6)], [1.7, 1.9], IRON, sep=INK, full=True)
        # 방패를 든 팔에 가려지지 않게 가까운 턱을 다시 덮는다
        pincer(a, [(27, 29), (32, 34), (29, 39), (21, 41.4)], 2.8)
    elif f == 3:
        gaster(a, 41, 28, 5.4, 6.4, IRON, 40)
        leg(a, (32, 33), (41, 37), (43, 43), IRON_FAR, 1.8)
        a.limb([(27, 27), (31, 31), (36, 30)], [6, 5.4, 2.4], IRON, sep=INK, full=True)
        leg(a, (30, 34), (35, 39), (32, 43), IRON, 1.9)
        leg(a, (26, 34), (24, 39), (19, 43), IRON, 1.9)
        feeler(a, (28, 9), (34, 5), (39, 8), IRON)
        pincer(a, [(16, 14), (9, 7.4), (3, 11), (2, 19)], 2.9, [((6.4, 9), (9, 13))])
        a.limb([(22, 18), (26, 20)], [10, 11], IRON, sep=INK, full=True, bias=0.08)
        a.ell(14, 21.6, 4, 4.4, [RED[0]], sep=INK, full=True)
        face(a, 22, 17, STERN, {**EYE, "w": BRASS[3]})
        pincer(a, [(19, 27), (12, 32), (5, 29), (2.6, 21.6)], 2.9, [((8, 30), (8, 25.6))])
        acorn_cap(a, 27, 9, 14)
        leaf_shield(a, 39, 20, 24, 6, 10)
    else:
        gaster(a, 39, 35, 6.6, 6.2, IRON, 24)
        leg(a, (30, 36), (24, 40), (19, 42), IRON_FAR, 1.8)
        a.limb([(25, 30), (30, 34), (34, 34)], [5, 4.6, 2], IRON, sep=INK, full=True)
        leg(a, (32, 37), (41, 40), (41, 43), IRON, 1.9)
        leg(a, (29, 38), (33, 41), (30, 43), IRON, 1.9)
        feeler(a, (13, 13), (6, 12), (3, 18), IRON)
        big_head(a, 21, 23, STERN_HURT, -2, 12)
        acorn_cap(a, 21, 9, -24)
        leaf_shield(a, 38.6, 24.6, 34, 6, 9.6)
    return a.outline()


# ---------------------------------------------------------------- 불개미
CHILI = [RED[0], RED[1], RED[2], RED[3]]
CHILI_FAR = [RED[0], RED[1]]
CALYX = [LEAF[1], LEAF[3], LEAF[4]]
ACID = [LEAF[3], LEAF[4], BRASS[3], FIRE[4]]

HOT = [
    "kk.......kkk",
    ".kkk...kkkk.",
    "kwwkk.kkwwwk",
    "kkkwk.kkkwwk",
    "kkkwk.kkkwwk",
    ".kkk...kkkk.",
    "..kkkkkkk...",
    ".kwkwkwkwk..",
    "..kkkkkkk...",
]
HOT_YELL = HOT[:6] + [
    ".kkkkkkkkk..",
    ".kwwwwwwwk..",
    ".kmmmmmmmk..",
    "..kmtttmk...",
    "...kkkkk....",
]
HOT_HURT = [
    "k..k...k..k.",
    ".kk.....kk..",
    "k..k...k..k.",
    "............",
    "...kkkkk....",
    "..kmmmmmk...",
    "..kmtttmk...",
    "...kkkkk....",
]


def chili(a: Art, pts: Sequence[Pt], r: float) -> None:
    """고추 모양 꽁무니. 뿌리에 초록 꼭지가 달렸다"""
    rr = [r * 0.8, r, r * 0.72, 0.9]
    m = a.limb(pts, rr, CHILI, sep=INK, full=True, bias=0.1)
    core, t = along(a, [(x - r * 0.4, y - r * 0.3) for x, y in pts], [0.8] * 4)
    paint(a, m & core & (t > 0.12) & (t < 0.6), FOX[3])
    (x0, y0), (x1, y1) = pts[0], pts[1]
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    for k in (-0.8, 0.8, 0):
        a.limb([(x0 - ux * 2, y0 - uy * 2), (x0 + ux * (3.4 - abs(k)) - uy * r * k, y0 + uy * (3.4 - abs(k)) + ux * r * k)], [1.8, 0.7], CALYX, sep=LEAF[0], full=True)


def hot_head(a: Art, x: float, y: float, rows: Sequence[str]) -> None:
    for dx, s in ((-4.6, 1), (1.6, -1)):
        a.limb([(x + dx, y + 6), (x + dx - s * 0.8, y + 8.4), (x + dx + s * 1.6, y + 10)], [1.6, 1.5, 0.6], [LACQ[1], LACQ[3], LACQ[4]], sep=INK, full=True)
    a.ell(x, y, 8, 7.4, CHILI, sep=INK, full=True, bias=0.1)
    face(a, x - 0.6, y + 1.4, rows, EYE)


def fireant(f: int) -> Art:
    a = Art(48, 48)

    def legs(x: float, y: float, st: Sequence[float]) -> None:
        for hx, kx, s in ((x - 3, -1, st[0]), (x + 5, 1, st[2])):
            leg(a, (hx, y), (hx + kx, y + 3), (hx + kx * 2 + s, 43.4), CHILI_FAR, 1.1)

    def near(x: float, y: float, st: Sequence[float]) -> None:
        for hx, kx, s in ((x - 4, -4, st[0]), (x + 1, 0.6, st[1]), (x + 6, 6, st[2])):
            leg(a, (hx, y), (hx + kx, y + 2.4), (hx + kx * 1.5 + s, 43.4), CHILI, 1.2)

    if f in (0, 1):
        b = f
        legs(25, 34 + b, (0, 0, 0))
        chili(a, [(34, 32 + b), (39, 25 + b), (37, 15 + b), (28, 9 + b)], 6)
        a.limb([(20, 31 + b), (26, 33.4 + b), (32, 33 + b)], [4, 4, 2.2], CHILI, sep=INK, full=True)
        near(25, 35 + b, (0, 0, 0))
        feeler(a, (9, 23 + b), (4, 17 + b), (1.8, 23 + b * 2), CHILI)
        feeler(a, (15, 22 + b), (13, 15 + b), (7.6, 15 + b * 2), CHILI)
        hot_head(a, 13, 29 + b, HOT)
    elif f == 2:
        legs(26, 37, (-2, 0, 1))
        chili(a, [(34, 34), (39.6, 27), (38, 16), (42, 6)], 6)
        a.limb([(21, 36), (27, 37), (33, 36)], [4, 4, 2.2], CHILI, sep=INK, full=True)
        near(26, 38, (-2, 0, 1))
        feeler(a, (11, 26), (6, 20), (2.4, 24), CHILI)
        feeler(a, (17, 25), (16, 18), (11, 16), CHILI)
        hot_head(a, 15, 32, HOT)
    elif f == 3:
        legs(30, 34, (0, 0, 0))
        a.limb([(27, 31), (32, 34), (37, 31)], [4, 4, 2.2], CHILI, sep=INK, full=True)
        near(30, 35, (0, 0, 0))
        chili(a, [(36, 29), (39.6, 19), (32, 9.6), (18, 10)], 5.6)
        feeler(a, (25, 24), (31, 20), (36, 23), CHILI)
        hot_head(a, 22, 28, HOT_YELL)
    else:
        legs(26, 36, (-1, 1, 1))
        chili(a, [(34, 34), (40.4, 31), (41, 22), (35, 17)], 5)
        a.limb([(22, 34), (28, 36), (33, 35)], [4, 4, 2.2], CHILI, sep=INK, full=True)
        near(27, 37, (-3, 0, 1))
        feeler(a, (14, 21), (8, 17), (4, 22), CHILI)
        feeler(a, (19, 20), (22, 13), (28, 14), CHILI)
        hot_head(a, 17, 28, HOT_HURT)
    a.outline()
    if f == 2:
        # 콧김
        c = {"k": INK, "a": WHITE, "b": IV[2]}
        a.cv.grid(23, 16, ["..kkk.", ".kaabk", "kaabbk", ".kkkk."], c).grid(27, 9, [".kk.", "kabk", ".kk."], c)
        a.cv.grid(1, 33, [".kkk.", "kaabk", ".kkk."], c)
    elif f == 3:
        jet = Art(48, 48)
        jet.limb([(15.4, 9.6), (9, 10.4), (5, 16)], [1.1, 2, 3.2], ACID, bias=0.2)
        for x, y, r in ((8.6, 21.6, 1.7), (3.4, 23.6, 1.6), (6.4, 28.4, 1.6), (12.4, 15.6, 1.3)):
            jet.ell(x, y, r, r + 0.4, ACID[1:], bias=0.2)
        a.cv.paste(jet.outline().cv, 0, 0)
    return a


# ---------------------------------------------------------------- 개미귀신
SAND = [DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
HUSK = [ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
FANG = [LACQ[0], LACQ[2], LACQ[3], LACQ[4], FOX[3]]

LURK = [
    "..kkkk......kkkkk..",
    ".kyyyyk....kyyyyyk.",
    ".kyyyyyk..kyyyyyyyk",
    "kkkkkkkk..kkkkkkkkk",
    ".kkyyyyk..kkkyyyyyk",
    ".kkyyyk....kkkyyyk.",
    "..kkkk......kkkkk..",
]
LURK_HURT = [
    ".yy..........yy...",
    "..yyy......yyy....",
    "....yy....yy......",
    "..yyy......yyy....",
    ".yy..........yy...",
]
LUNGE = [
    "kkkk..........kkkkk",
    ".kkkkk......kkkkk..",
    ".kyykkk...kkkkyyyk.",
    ".kykkyk...kyykkyyyk",
    ".kykkyk...kyykkyyyk",
    "..kyyk.....kyyyyyk.",
    "...kk.......kkkkk..",
]
LURK_C = {"k": INK, "y": BRASS[3], "w": WHITE}


def fang(a: Art, pts: Sequence[Pt], r: float, teeth: Sequence[tuple[Pt, Pt]]) -> None:
    """안쪽에 이가 난 낫 모양의 턱"""
    for p, q in teeth:
        a.limb([p, q], [1.3, 0.5], FANG[2:], sep=INK, full=True)
    a.limb(pts, [r, r * 0.95, r * 0.75, 0.6], FANG, sep=INK, full=True)


def pit(a: Art, draw: Callable[[], None], heave: float = 0) -> None:
    """모래 구덩이. draw로 그린 몸은 앞쪽 턱에 가려진다. heave는 모래가 부푼 높이"""
    cx, cy = 24, 38.6
    outer = a.ell(cx, cy, 21.6, 5.9, SAND, bias=0.1)
    a.ell(cx, cy - 1.6, 15.4, 3.2, [DIRT[0], DIRT[1]], bias=-0.5)
    before = np.array(a.cv.im)
    if heave:
        a.ell(cx - 1, cy, 13.6, heave, SAND, sep=DIRT[1], full=True, bias=0.1, clip=a.yy < 44.6)
    draw()
    if not heave:
        k = np.clip(1 - ((a.xx - cx) / 15.4) ** 2, 0, 1)
        front = outer & (a.yy > cy - 1.6 + 3.2 * np.sqrt(k))
        for c in {tuple(v) for v in before[front]}:
            paint(a, front & (before == c).all(-1), "#%02x%02x%02x" % c[:3])
        # 땅속에 든 부분은 지운다
        px = np.array(a.cv.im)
        px[(a.yy > cy) & ~outer] = 0
        a.cv.im.paste(Image.fromarray(px, "RGBA"))
    for i, (x, y) in enumerate(((5, 40), (9, 42), (15, 42), (22, 43), (29, 42), (35, 42), (40, 41), (43, 39), (12, 41), (32, 43))):
        a.px([(x, y)], SAND[0] if i % 2 else PAPER[3])


def sandburst(a: Art, pts: Sequence[tuple[int, int, int]]) -> None:
    for x, y, s in pts:
        g = [".k.", "kak", ".k."] if s == 0 else [".kk.", "kaak", "kbbk", ".kk."]
        a.cv.grid(x, y, g, {"k": INK, "a": DIRT[5], "b": DIRT[3]})


def antlion(f: int) -> Art:
    a = Art(48, 48)

    def bristle(pts: Sequence[tuple[float, float, float, float]]) -> None:
        for x, y, dx, dy in pts:
            a.limb([(x, y), (x + dx, y + dy)], [1.3, 0.4], HUSK[:3], sep=INK, full=True)

    if f in (0, 1):
        b = f

        def lurk() -> None:
            y = b
            fang(a, [(33, 38 + y), (42, 32 + y), (42, 23 + y), (33, 18 + y)], 3, [((40, 30 + y), (35, 29 + y)), ((40, 24 + y), (36, 24 + y))])
            bristle([(17, 30 + y, -2, -4), (22, 28 + y, -1, -5), (28, 28 + y, 2, -5), (32, 31 + y, 4, -3)])
            a.ell(24, 36 + y, 11, 8, HUSK, sep=INK, full=True)
            face(a, 23, 33 + y, LURK, LURK_C)
            fang(a, [(12, 39 + y), (4.4, 33 + y), (4, 24 + y), (13, 18 + y)], 3, [((6, 31 + y), (11, 30 + y)), ((6, 25 + y), (10, 25 + y))])

        pit(a, lurk)
    elif f == 2:
        def hide() -> None:
            # 들썩이는 모래 위로 눈 하나만 살짝 뜬다
            a.line([(14, 36), (18, 34), (23, 33.4)], DIRT[2])
            a.line([(27, 34), (32, 36)], DIRT[2])

        pit(a, hide, 8.4)
    elif f == 3:
        def leap() -> None:
            a.limb([(29, 40), (32, 30), (27, 20)], [8.4, 8.8, 7], HUSK, sep=INK, full=True)

        pit(a, leap)
        for y0, x0, x1 in ((33, 24, 38), (28, 25, 40), (23, 23, 38)):
            a.line([(x0, y0 - 2), ((x0 + x1) / 2, y0), (x1, y0 - 2)], HUSK[0])
        bristle([(37, 18, 5, -4), (39, 24, 5, -2), (39, 30, 5, -1), (30, 13, 3, -5)])
        a.limb([(24, 32), (18, 39)], [1.6, 0.6], HUSK[2:], sep=INK, full=True)
        a.limb([(34, 29), (24, 32)], [2.1, 1.8], HUSK[1:], sep=INK, full=True)
        fang(a, [(15, 12), (9, 4.4), (3.6, 6), (2, 14)], 2.8, [((8, 7), (9, 11))])
        a.ell(13.6, 18.6, 4.6, 5.4, [RED[0], RED[1]], sep=INK, full=True)
        a.ell(22, 16, 9.4, 8.6, HUSK, sep=INK, full=True)
        face(a, 21, 13.6, LUNGE, LURK_C)
        fang(a, [(18, 23), (11, 28), (4.6, 25), (3, 17.4)], 2.8, [((9, 25), (10, 21))])
    else:
        def daze() -> None:
            a.limb([(27, 41), (29, 32), (28, 26)], [8.4, 8.6, 7], HUSK, sep=INK, full=True)
            a.line([(23, 33), (30, 35), (37, 33)], HUSK[0])

        pit(a, daze)
        bristle([(36, 20, 5, -3), (37, 26, 5, 0), (30, 14, 2, -5), (24, 14, -1, -5)])
        fang(a, [(34, 24), (37, 33), (28, 36), (17, 31)], 2.7, [])
        a.ell(28, 21, 10.4, 8.6, HUSK, sep=INK, full=True)
        face(a, 27, 19, LURK_HURT, LURK_C)
        a.ell(25, 26, 3.4, 2.4, [RED[0], ROSE[1]], sep=INK, full=True)
        fang(a, [(20, 25), (13, 31), (18, 36), (29, 33)], 2.7, [])
    a.outline()
    if f == 2:
        sandburst(a, [(11, 25, 1), (30, 24, 0), (35, 28, 1), (20, 22, 0)])
    elif f == 3:
        sandburst(a, [(7, 33, 0), (41, 35, 1), (3, 30, 0), (43, 7, 0)])
    elif f == 4:
        sandburst(a, [(8, 26, 0), (42, 30, 0)])
    return a


# ---------------------------------------------------------------- 개미알
PEARL = [PAPER[1], PAPER[3], P["glow"][0], WHITE]
CALLOW = [FOX[0], FOX[1], FOX[2], FOX[3]]


NAP = ["k..k....k..k.", ".kk......kk..", "r...........r", ".....kk......"]
NAP_WINCE = ["kk.......kk.", "..kk...kk...", "kk.......kk.", "r..kkkk....r", "..kttttk....", "...kkkk....."]
HATCH = [
    "kk.......kkk.",
    ".wkk...kkwww.",
    "wwwww.wwwwwww",
    "wkkww.wkkwwww",
    "wkkww.wkkwwww",
    ".www...wwwww.",
    "..kkkkkkk....",
    ".kwkwkwwwk...",
    ".kmmmmmmmk...",
    "..kktttkk....",
    "....kkk......",
]
STRIPE = [RED[2], BRASS[3], P["teal"][2], IV[3], BLUE[3]]
STRIPE_DIM = [RED[1], BRASS[2], P["teal"][1], IV[2], BLUE[2]]


def swaddle(a: Art, m: np.ndarray, x: float, y: float) -> None:
    """색동 강보. (x, y)는 앞섶이 만나는 자리"""
    x0, y0 = a.at(x, y)
    low = m & (a.yy > y0 - np.abs(a.xx - x0) * 0.34)
    k = np.floor((a.xx - x0 + 100) / 3).astype(int) % 5
    for i in range(5):
        paint(a, low & (k == i), STRIPE[i])
        paint(a, low & (k == i) & (a.xx > x0 + 5), STRIPE_DIM[i])
    paint(a, low & ~np.roll(low, 1, 0), INK)
    a.cv.grid(*a.ip(x - 3, y - 1), ["kkk.kkk", "kRrkRrk", ".kRrrk.", "..krk.."], {"k": INK, "R": RED[3], "r": RED[2]})


def antegg(f: int) -> Art:
    a = Art(48, 48)
    if f == 3:
        # 껍데기가 갈라지며 갓 난 개미가 튀어나온다
        for p in ([(28, 34), (35, 31), (37, 25)], [(28, 37), (37, 36), (40, 41)]):
            a.limb(p, [1.3, 1.3, 0.8], CALLOW, sep=INK, full=True)
        m = a.limb([(25, 33), (25, 36.6)], [7.6, 7.7], PEARL, sep=INK, full=True, clip=a.yy > 32.6 + np.abs((a.xx * 0.5) % 2 - 1) * 2.6)
        swaddle(a, m, 23, 37.4)
        for p in ([(20, 33), (12, 33), (8, 38)], [(19, 30), (10, 28), (4, 32)]):
            a.limb(p, [1.3, 1.3, 0.8], CALLOW, sep=INK, full=True)
        a.ell(20, 26, 8.2, 7.4, CALLOW, sep=INK, full=True, bias=0.24)
        face(a, 18.6, 27.4, HATCH, EYE)
        a.pose(12, (0, 0), (23, 18.6))
        a.ell(0, 1, 7.6, 7, PEARL, sep=INK, full=True, clip=a.yy < 19.4 + np.abs((a.xx * 0.5) % 2 - 1) * 2.4 + (a.xx - 23) * 0.2)
        a.pose()
        a.outline()
        c = {"k": INK, "a": WHITE, "b": PAPER[3]}
        a.cv.grid(7, 18, [".kk.", "kabk", ".kk."], c).grid(36, 15, [".k.", "kak", ".k."], c).grid(10, 11, [".k.", "kbk", ".k."], c)
        return a
    b = 1 if f == 1 else 0
    if f in (2, 4):
        a.pose(-9 if f == 2 else 12, (24, 44), (0, 0))
    m = a.limb([(24, 31.6 + b), (24, 36.2)], [7, 8 + b * 0.3], PEARL, sep=INK, full=True, bias=0.06)
    swaddle(a, m, 22.6, 37)
    if f == 2:
        # 금 사이로 눈 하나가 내다본다
        x, y = a.ip(24, 30)
        a.cv.line([(x - 6, y - 3), (x - 3, y - 1), (x - 4, y + 1), (x, y + 1)], DIRT[1])
        a.cv.line([(x + 2, y - 5), (x + 1, y - 3), (x + 3, y - 1), (x + 5, y + 1)], DIRT[1])
        a.cv.grid(x - 4, y - 1, ["..kkkk..", ".kwwwwk.", "kwkkwwwk", "kwkkwwk.", ".kkkkk.."], EYE)
    elif f == 4:
        face(a, 23, 31, NAP_WINCE, EYE)
        x, y = a.ip(24, 30)
        a.cv.line([(x + 2, y - 4), (x + 4, y - 3), (x + 3, y - 1)], DIRT[1])
    else:
        face(a, 23, 31 + b, NAP, EYE)
    a.pose()
    return a.outline()


# ---------------------------------------------------------------- 여왕개미
TEAL, PURPLE = P["teal"], P["purple"]
CHESTNUT = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
SILK = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], P["glow"][0]]
COAT = [TEAL[0], TEAL[1], TEAL[1], TEAL[2]]
LINING = [PURPLE[0], PURPLE[1], PURPLE[2]]
NAVY = [BLUE[0], BLUE[0], BLUE[1], BLUE[2]]
SHELL = [LACQ[0], LACQ[1], LACQ[2], LACQ[3]]
AMBER = [FOX[0], FOX[1], FOX[2], FOX[3]]

QUEEN_FACE = {
    "calm": [
        "..kkkk......kkkkkk..k.",
        ".kPpppk....kPPppppkk..",
        "kPpppppk..kPPppppppkk.",
        "kkkkkkkk..kkkkkkkkkk..",
        "kwkkwwwk..kwwkkwwwwk..",
        "kwkkwwwk..kwwkkwwwwk..",
        ".kwwwwk....kwwwwwwk...",
        "..kkkk......kkkkkk....",
        "rr.................rr.",
        "r..................r..",
        "......................",
        ".....k.....k..........",
        "......kkkkk...........",
        "......................",
    ],
    "stern": [
        "kk...........kkkkkk.k.",
        "kPkk.......kkPppppkk..",
        "kPppkk...kkPppppppkkk.",
        "kkkpppk..kPppkkkkkkk..",
        "kwkkkkk..kkkkkwwwwwk..",
        "kwkkwwk..kwkkkwwwwwk..",
        ".kwwwk....kwwwwwwwk...",
        "..kkk......kkkkkkk....",
        "rr.................rr.",
        "r..................r..",
        "......................",
        "......kkkkk...........",
        ".....k.....k..........",
        "......................",
    ],
    "cry": [
        "kk...........kkkkkk.k.",
        "kPkk.......kkPppppkk..",
        "kPppkk...kkPppppppkkk.",
        "kwkkppk..kPpkkwwwwkk..",
        "kwkkwwk..kwwkkwwwwwk..",
        "kwwwwwk..kwwwwwwwwwk..",
        ".kwwwk....kwwwwwwwk...",
        "..kkk......kkkkkkk....",
        "r....kkkkkkk.......rr.",
        "....kwwwwwwwk......r..",
        "....kmmmmmmmk.........",
        ".....kmtttmk..........",
        "......kkkkk...........",
        "......................",
    ],
    "strain": [
        "..kkkk......kkkkkk....",
        ".kPpppk....kPPppppk...",
        "kPpppppk..kPPpppppppk.",
        "kppppkkk..kkkkppppppk.",
        "kkkkkppk..kpppkkkkkkk.",
        "...kkkk....kkkk.......",
        "......................",
        "rrr................rrr",
        "rrr...............rrr.",
        ".....kkkkkk...........",
        "....kwwkwwwk..........",
        ".....kkkkkk...........",
        "......................",
        "......................",
    ],
    "hurt": [
        "......................",
        "ww..............www...",
        ".wwww........wwww.....",
        "...www....wwww........",
        ".wwww........wwww.....",
        "ww..............www...",
        "......................",
        "rr.................rr.",
        "r....kkkkkk........r..",
        "....kmmmmmmk..........",
        "....kmttttmk..........",
        ".....kkkkkk...........",
        "......................",
        "......................",
    ],
}
QUEEN_C = {"k": INK, "w": WHITE, "p": PURPLE[2], "P": PURPLE[3], "r": RED[2], "m": RED[0], "t": ROSE[2]}


def belly(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """알로 팽팽한 배. 마디 사이가 불룩하고, 등에는 밤색 마디판이 띄엄띄엄 남았고, 옆구리로 속의 알이 비친다"""
    s = spline([(*a.at(*p), q) for p, q in zip(pts, rr, strict=True)])
    walk = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s[:, :2], axis=0).T))])
    ring = 15.5
    s[:, 2] *= 0.95 + 0.075 * np.abs(np.sin((walk / ring - 0.12) * math.pi))
    dx, dy = a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]
    k = np.hypot(dx, dy) / s[:, 2]
    j = k.argmin(-1)
    m = k.min(-1) <= 1
    a.puff(m, SILK, 15, sep=INK, full=True, bias=0.06)
    d = np.gradient(s[:, :2], axis=0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None]
    ox = np.take_along_axis(dx, j[..., None], -1)[..., 0]
    oy = np.take_along_axis(dy, j[..., None], -1)[..., 0]
    v = (d[j, 0] * oy - d[j, 1] * ox) / s[j, 2]  # -1이 등, 1이 배
    w = ((walk[j] + 2.4 * v**2) / ring) % 1.0
    # 마디 사이의 골. 굽은 안쪽에서 서로 엇갈리지 않게 등에서 옆구리까지만 긋는다
    seam = np.zeros_like(m)
    for at in np.arange(ring * 1.12, walk[-1] - 4, ring):
        for u in np.linspace(-1, 0.45, 60):
            n = min(len(s) - 1, int(np.searchsorted(walk, at - 2.4 * u**2)))
            x, y = s[n, 0] - d[n, 1] * u * s[n, 2], s[n, 1] + d[n, 0] * u * s[n, 2]
            if 0 <= y < a.h - 1 and 0 <= x < a.w - 1:
                seam[int(y + 0.5), int(x + 0.5)] = True
    a.tone(m & seam, SILK, -1)
    # 속에 비치는 알. 마디마다 하나씩, 자리를 어긋나게 둔다
    for i, at in enumerate(np.arange(ring * 1.62, walk[-1] - ring * 0.7, ring)):
        n = int(np.searchsorted(walk, at))
        q = (0.42, 0.08)[i % 2] * s[n, 2]
        x, y = s[n, 0] - d[n, 1] * q, s[n, 1] + d[n, 0] * q
        rot = math.degrees(math.atan2(d[n, 1], d[n, 0]))
        size = s[n, 2] / 17
        e = a.ell(x, y, 5.4 * size, 4 * size, [SILK[1]], rot=rot, clip=m)
        a.ell(x - 0.4, y - 0.4, 4.4 * size, 3 * size, [SILK[4], WHITE], rot=rot, clip=e, bias=-0.3)
    plate = m & (v < -0.12 - 0.5 * ((w - 0.12 - 0.5) / 0.3) ** 2) & (np.abs(w - 0.62) < 0.27)
    im = np.array(a.cv.im)
    now = im.copy()
    for c, q in zip(SILK, [HAIR[0], LACQ[0], LACQ[1], LACQ[2], LACQ[3]], strict=True):
        im[plate & (now == rgba(c)).all(-1)] = rgba(q)
    a.cv.im.paste(Image.fromarray(im, "RGBA"))


def basket(a: Big, x: float, y: float, eggs: Sequence[tuple[float, float, float]]) -> None:
    """알 바구니. eggs는 (dx, dy, 기운 각도)"""
    a.ell(x, y - 12, 15, 4, [DIRT[0]], sep=INK, full=True)
    for dx, dy, rot in eggs:
        a.ell(x + dx, y + dy, 4.6, 6, PEARL, rot=rot, sep=INK, full=True)
        a.stamp(x + dx - 1, y + dy - 1, [(-2, 0), (2, 0)], INK)
        a.stamp(x + dx - 1, y + dy - 1, [(-3, 1), (3, 1)], ROSE[2])
    m = a.puff(a.shape([(x - 15, y - 12), (x - 7, y - 9.4), (x + 7, y - 9.4), (x + 15, y - 12), (x + 11.6, y), (x - 11.6, y)], False), SAND, 7, sep=INK, full=True)
    row = np.floor((a.yy - y) / 3).astype(int)
    weave = (a.xx.astype(int) + 3 * (row % 2)) % 6
    a.tone(m & (weave == 0), SAND, -1)
    a.tone(m & (weave == 1), SAND, 1)
    a.tone(m & ((a.yy - y) % 3 == 2), SAND, -1)
    a.limb([(x - 15, y - 12), (x - 7, y - 9.6), (x + 7, y - 9.6), (x + 15, y - 12)], [1.5] * 4, [DIRT[1], DIRT[3], DIRT[4]], sep=INK, full=True)


def talon(a: Big, pts: Sequence[Pt], far: bool = False, r: float = 2.7) -> None:
    """마디 진 앞다리. 끝은 두 갈래 발톱이다"""
    c = CHESTNUT[:3] if far else CHESTNUT[1:]
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    for k in (-1, 1):
        a.limb([(x1, y1), (x1 + ux * 3.4 - uy * 3.8 * k, y1 + uy * 3.4 + ux * 3.8 * k), (x1 + ux * 8 - uy * 3 * k, y1 + uy * 8 + ux * 3 * k)],
               [1.7, 1.6, 0.6], [DIRT[2], DIRT[4], PAPER[3]], sep=INK, full=True)
    for p, q, w0, w1 in reversed(list(zip(pts, pts[1:], (r * 1.2, r, r * 0.9), (r, r * 0.8, r * 0.7)))):
        a.limb([p, q], [w0, w1], c, sep=INK, full=True)
    # 두 갈래가 떨어져 보이지 않게 손바닥으로 잇는다
    a.limb([(x1 + ux * 0.6, y1 + uy * 0.6), (x1 + ux * 2.4, y1 + uy * 2.4)], [2.5, 2.4], [DIRT[2], DIRT[4], PAPER[3]])


def sleeve_of(a: Big, pts: Sequence[Pt], cuff: tuple[Pt, Pt], ramp: Ramp, folds: Sequence[Sequence[Pt]] = ()) -> None:
    """장옷 소매와 흰 거들지"""
    m = a.puff(a.shape(pts), [*ramp[:2], ramp[2], ramp[3], TEAL[3]] if ramp is COAT else ramp, 8, sep=INK, full=True, bias=-0.06)
    for q in folds:
        a.fold(q, m, [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], 1.1)
    a.limb(cuff, [2.2, 2.2], IV[1:], sep=INK, full=True)


def queen_head(a: Big, x: float, y: float, mood: str, rot: float = 0, sway: float = 0, jaw: float = 0) -> None:
    """사람 머리카락 대신 껍데기가 쪽처럼 말린 개미 머리와 옥비녀. (x, y)는 머리 가운데"""
    a.pose(rot, (0, 0), (x, y))
    c = [LACQ[1], LACQ[2], LACQ[4]]
    for root, elbow, tip in (((3, -10), (7, -23), (-5 + sway, -28)), ((-6, -10), (-11, -21), (-23 + sway, -17))):
        a.limb([root, elbow], [1.3, 1.1], c[:2], sep=INK, full=True)
        a.limb([elbow, ((elbow[0] + tip[0]) / 2, (elbow[1] + tip[1]) / 2 - 1), tip], [1.2, 1.4, 2.2], c, sep=INK, full=True)
        a.ell(*elbow, 1.9, 1.9, BRASS[1:], sep=INK, full=True)
    # 쪽처럼 말린 뒤통수 껍데기와 비녀
    knob = a.ell(14.6, 5, 7, 6.4, SHELL, sep=INK, full=True, bias=0.06)
    a.limb([(8, 0), (23, 9)], [1.5, 1.5], [TEAL[1], TEAL[2], TEAL[3]], sep=INK, full=True)
    a.ell(24, 9.6, 3, 3, [TEAL[1], TEAL[2], TEAL[3], WHITE], sep=INK, full=True)
    a.ell(14, 6.4, 3.4, 4.2, SHELL[1:], sep=LACQ[0], full=True, clip=knob)
    # 정수리가 둘로 갈라지고 턱으로 갈수록 좁아지는 개미 머리
    m = a.shape([(-4, -10.4), (0, -13.4), (7, -14), (13, -10), (14.4, -3), (11, 4), (5, 9), (-2, 11.4), (-8, 9), (-12, 3), (-14.6, -4), (-13, -10), (-8.6, -13)])
    a.puff(m, SHELL, 11, sep=INK, full=True, bias=0.04)
    a.line([(-4, -10), (-3.6, -6)], LACQ[0])
    a.line([(3, -11.6), (7, -11.6)], LACQ[4])
    a.line([(-10.4, -10), (-8, -11)], LACQ[4])
    a.ell(-3.8, -10, 2.2, 1.8, BRASS[1:], sep=INK, full=True)
    a.ell(-3.4, 6.6, 5.6, 4, [LACQ[2], LACQ[3], LACQ[4]], clip=m, bias=0.1)
    face(a, -1.4, 1.4, QUEEN_FACE[mood], QUEEN_C)
    # 볼에서 뻗어 입 앞에서 마주치는 큰턱
    for px, s in ((-9.8, 1), (4, -1)):
        o = s * jaw
        q = [(px, 6), (px - s * 3.4 - o, 11.4), (px - s * 0.6 - o, 16), (px + s * 5 - o, 17)]
        a.limb([q[2], (px + s * 2.4 - o, 13)], [1.4, 0.5], AMBER, sep=INK, full=True)
        a.limb(q, [2.6, 2.7, 2, 0.6], AMBER, sep=INK, full=True)
    a.pose()


def dust(a: Big, spots: Sequence[tuple[int, int, int]]) -> None:
    """흙먼지와 튀는 돌"""
    c = {"k": INK, "a": PAPER[3], "b": PAPER[2], "c": PAPER[0], "s": ROCK[4], "t": ROCK[2]}
    g = [
        ["...kkkk....", "..kaaabkkk.", "kkaabbbaabk", "kabbbcabbck", ".kkkkkkkkk."],
        [".kkk.", "ksstk", "kstk.", ".kk.."],
        [".k.", "ksk", ".k."],
    ]
    for x, y, i in spots:
        a.cv.grid(x, y, g[i], c)


def antqueen(f: int) -> Big:
    a = Big(144, 112)
    b = 1 if f == 1 else 0
    hx, hy, rot = {0: (37, 33, 0), 1: (37, 34, 0), 2: (45, 32, 6), 3: (34, 45, -14), 4: (38, 35, 4), 5: (45, 34, 15)}[f]
    # 배는 등 뒤로 솟았다가 땅으로 감겨 바구니 위에서 끝난다
    s = {0: 0, 1: 0.7, 4: 1.2}.get(f, 0)
    dy = {2: -2, 3: 2, 5: 2}.get(f, b)
    tip = {4: (101, 82)}.get(f, (100, 88 + b))
    belly(a, [(56, 78), (68, 62 + dy), (88, 49 + dy), (112, 51 + dy), (124, 72 + dy * 0.5), (118, 91), (107, 98 - s), tip],
          [5, 11 + s, 16.4 + s, 18.4 + s, 16.4 + s * 0.6, 12.6 + s, 7.6 + s, 3.6 + s * 0.4])
    eggs = [(-7, -13.6, -16), (6, -13, 14), (-0.6, -15.6, 2)]
    if f == 4:
        eggs = [(-9, -14, -20), (8, -13.6, 18), (-4, -20, -8), (4.4, -19.4, 10), (0, -14.6, 0)]
    elif f == 5:
        eggs = [(6, -13, 24), (-3, -14, -4)]
    basket(a, 83, 106, eggs)

    wx = {2: 50, 3: 47, 5: 51}.get(f, 49)
    nx, ny = hx + 7, hy + 12
    # 먼 앞다리
    if f == 2:
        talon(a, [(nx - 6, ny + 8), (18, 48), (10, 24)], True)
        sleeve_of(a, [(nx - 2, ny + 3), (nx - 14, ny + 4), (19, 42), (13, 49), (24, 62), (nx, ny + 16)], ((11, 45), (21, 40)), COAT[:3])
    elif f == 3:
        talon(a, [(nx - 6, ny + 6), (18, 56), (9, 81)], True, 3)
        sleeve_of(a, [(nx - 2, ny + 3), (nx - 14, ny - 6), (17, 47), (11, 58), (20, 66), (nx, ny + 14)], ((9.6, 55), (19, 65)), COAT[:3])
    elif f == 5:
        talon(a, [(nx - 6, ny + 8), (28, 58), (17, 48)], True)
        sleeve_of(a, [(nx - 2, ny + 3), (nx - 12, ny + 3), (29, 50), (25, 60), (32, 68), (nx, ny + 16)], ((25, 51), (28, 64)), COAT[:3])
    else:
        talon(a, [(nx - 6, ny + 8), (30, 66 + b), (31, 76 + b)], True)
        sleeve_of(a, [(nx - 2, ny + 3), (nx - 12, ny + 6), (27, 62 + b), (28, 72 + b), (36, 73 + b), (nx, ny + 16)], ((29, 74 + b), (38, 72 + b)), COAT[:3])

    # 등에 걸쳐 땅까지 끌리는 장옷 뒷자락
    back = a.puff(a.shape([(nx - 6, ny + 1), (nx + 6, ny), (nx + 15, ny + 8), (wx + 17, 78), (wx + 22, 100), (wx + 23, 107), (wx - 22, 107), (wx - 17, 96), (wx - 10, 76), (nx - 9, ny + 12)]),
                  [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], 11, sep=INK, full=True, bias=-0.1)
    for q in ([(wx + 11, 74), (wx + 13, 90), (wx + 15, 107)], [(wx + 16, 84), (wx + 19, 107)]):
        a.fold(q, back, [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], 1.5)
    # 치마
    top = 66 + b
    skirt = drape(a, [(wx - 9, wx + 6, top), (wx - 13, wx + 8, 84), (wx - 17, wx + 10, 104)], [NAVY[0], NAVY[1], NAVY[2], NAVY[3]], 6, 0.2, 1)
    paint(a, skirt & (a.yy >= 99) & (a.yy < 102), BRASS[1])
    paint(a, skirt & (a.yy >= 99) & (a.yy < 101) & (a.xx < wx), BRASS[2])
    # 치마 밑의 발
    for fx in (wx - 11, wx + 1):
        a.limb([(fx + 3, 105.8), (fx - 3, 106.6)], [1.8, 1.4], CHESTNUT[1:4], sep=INK, full=True)
    # 가슴과 저고리
    a.limb([(nx, ny), (nx - 1, ny + 8), (wx - 1, top)], [5, 8.4, 6.4], IV, sep=INK, full=True)
    a.limb([(nx - 1, ny - 3), (nx - 2, ny + 4)], [4.4, 3.4], CHESTNUT[:4], sep=INK, full=True)
    a.limb([(nx - 6, ny + 3), (nx - 2, ny + 9), (wx, top - 1)], [1.2] * 3, RED[1:3], sep=IV[0])
    a.limb([(nx + 3, ny + 2), (nx - 2, ny + 9)], [1.2] * 2, RED[1:3], sep=IV[0])
    # 장옷 앞섶. 자줏빛 깃과 고름
    for q in ([(nx + 5, ny), (nx + 8, ny + 12), (wx + 9, 78), (wx + 13, 106)], [(nx - 6, ny + 2), (nx - 9, ny + 12), (wx - 12, 78), (wx - 19, 106)]):
        a.limb(q, [1.8, 1.6, 1.6, 1.6], LINING, sep=INK, full=True)

    queen_head(a, hx, hy, ("calm", "calm", "stern", "cry", "strain", "hurt")[f], rot, {2: 5, 3: -1, 5: 8}.get(f, b), {2: 1, 3: 2.6, 5: 1}.get(f, 0))

    # 가까운 앞다리
    if f == 2:
        talon(a, [(nx + 4, ny + 12), (30, 60), (23, 33)])
        sleeve_of(a, [(nx + 6, ny + 2), (nx - 2, ny + 9), (32, 53), (25, 60), (35, 73), (nx + 8, ny + 25), (nx + 14, ny + 10)], ((23, 57), (34, 52)), COAT)
    elif f == 3:
        talon(a, [(nx + 4, ny + 9), (31, 76), (18, 98)], False, 3.2)
        sleeve_of(a, [(nx + 6, ny + 2), (nx - 3, ny + 9), (32, 67), (22, 75), (30, 87), (nx + 6, ny + 27), (nx + 13, ny + 10)], ((21, 73), (29.6, 86)), COAT)
    elif f == 4:
        # 배를 쓸어내리는 손
        talon(a, [(nx + 6, ny + 10), (nx + 18, ny + 17), (nx + 32, ny + 7)])
        sleeve_of(a, [(nx + 6, ny + 2), (nx, ny + 9), (nx + 5, ny + 22), (nx + 18, ny + 28), (nx + 27, ny + 17), (nx + 21, ny + 7), (nx + 13, ny + 4)], ((nx + 20, ny + 7), (nx + 27, ny + 18)), COAT)
    elif f == 5:
        talon(a, [(nx + 6, ny + 10), (nx + 16, ny + 12), (nx + 17, ny - 4)])
        sleeve_of(a, [(nx + 6, ny + 2), (nx + 1, ny + 8), (nx + 6, ny + 20), (nx + 18, ny + 23), (nx + 24, ny + 8), (nx + 14, ny + 4)], ((nx + 12, ny + 5), (nx + 23, ny + 7)), COAT)
    else:
        # 앞섶을 여민 손
        talon(a, [(nx + 6, ny + 10), (nx + 7, ny + 24), (nx - 5, ny + 18)])
        sleeve_of(a, [(nx + 6, ny + 2), (nx, ny + 9), (nx - 2, ny + 15), (nx + 1, ny + 32), (nx + 13, ny + 34), (nx + 17, ny + 20), (nx + 13, ny + 8)], ((nx - 3, ny + 14), (nx + 1, ny + 26)), COAT)
    if f == 4:
        # 막 나온 알
        a.ell(91, 78, 4.4, 5.8, PEARL, rot=-30, sep=INK, full=True)
        a.stamp(90, 77, [(-2, 0), (2, 0)], INK)
        a.stamp(90, 77, [(-3, 1), (3, 1)], ROSE[2])
    elif f == 5:
        a.ell(70, 82, 4.4, 5.8, PEARL, rot=-50, sep=INK, full=True)
        a.stamp(69, 81, [(-2, -1), (-1, 0), (-2, 1), (2, -1), (1, 0), (2, 1)], INK)
    a.outline()
    if f == 3:
        dust(a, [(0, 105, 0), (4, 97, 1), (0, 92, 1), (2, 102, 2), (26, 90, 2)])
    elif f == 4:
        star = {"k": INK, "a": BRASS[3], "b": BRASS[2]}
        for x, y in ((82, 70), (98, 66), (72, 78)):
            a.cv.grid(x, y, ["..k..", ".kak.", "kaaak", ".kbk.", "..k.."], star)
        drops(a, [(18, 30), (55, 22)], BLUE[3], WHITE)
    return a


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """여왕의 더듬이 한 쌍을 옥구슬과 붉은 끈으로 묶었다. 24x24"""
    a = Art(24, 24)
    x = 11.5
    for q in (1, -1):
        a.limb([(x + q, 13), (x + q * 5, 9)], [1.1, 1.1], [LACQ[1], LACQ[3]], sep=INK, full=True)
        m = a.limb([(x + q * 5, 8), (x + q * 6, 4.4), (x + q * 8.4, 2.8)], [1.3, 1.7, 1.9], [LACQ[1], LACQ[2], LACQ[3], LACQ[4]], sep=INK, full=True, bias=0.1)
        # 채찍마디의 골 하나
        a.line([(x + q * 6 - 2, 4), (x + q * 6 + 2, 6)] if q < 0 else [(x + q * 6 - 2, 6), (x + q * 6 + 2, 4)], LACQ[1], m)
        a.ell(x + q * 5, 9, 1.5, 1.5, BRASS[1:], sep=INK, full=True)
    # 구슬 아래 한 가닥으로 모인 술
    m = a.poly([(x - 1.5, 17), (x + 1.5, 17), (x + 2.5, 22), (x - 2.5, 22)], RED[2], sep=INK, full=True)
    a.line([(x - 0.5, 18), (x - 1.5, 22)], RED[3], m)
    a.line([(x + 1.5, 18), (x + 1.5, 22)], RED[1], m)
    a.line([(x - 1.5, 17), (x + 1.5, 17)], BRASS[2], m)
    a.ell(x, 13.5, 2.6, 2.6, [TEAL[1], TEAL[2], TEAL[3], WHITE], sep=INK, full=True)
    return a.outline().cv


# ---------------------------------------------------------------- 저장
MOBS: dict[str, Callable[[int], Art]] = {
    "ant": ant,
    "soldierant": soldier,
    "fireant": fireant,
    "antlion": antlion,
    "antegg": antegg,
}


def main() -> None:
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        check(name, sheet([row], 48, 48))
        rows.append(row)
    save(sheet(rows, 48, 48), "mobs_anthill.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    build("boss_antqueen", [antqueen(f) for f in range(6)], ("idle", "breathe", "ready", "strike", "cast", "hurt"), 144, 112, 64)


if __name__ == "__main__":
    main()
