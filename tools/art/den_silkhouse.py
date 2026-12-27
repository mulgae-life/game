"""곁 사냥터 "누에 치던 집": 누에, 번데기, 불나방, 뽕나무와 왕 누에 부인, 붉은 실 노리개.

실행: python3 tools/art/den_silkhouse.py [--preview 폴더]
결과: public/assets/mobs_silkhouse.png/json(48x48, 다섯 칸씩 네 줄)
      public/assets/boss_silklady.png/json(128x128, 일곱 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 불나방은 떠 있다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, along, face, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, RED = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["red"]
FOX, FIRE, ROSE, BRASS, LEAF = P["fox"], P["fire"], P["rose"], P["brass"], P["leaf"]
BLUE, STEEL, PURPLE, NIGHT, TEAL, FF = P["blue"], P["steel"], P["purple"], P["night"], P["teal"], P["foxfire"]
GLOW = P["glow"][0]

FW = FH = 48
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄
KW = KH = 128
KFOOT = 125  # 왕의 발바닥 외곽선이 놓이는 줄


# ================================================================ 함께 쓰는 붓
def over(a: Big, draw: Callable[[Big], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def part(a: Big, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, bias: float = 0) -> np.ndarray:
    """검은 테를 두른 덩어리"""
    return a.limb(pts, rr, ramp, sep=INK, full=True, bias=bias)


def blob(a: Big, x: float, y: float, rx: float, ry: float, ramp: Ramp, rot: float = 0, bias: float = 0) -> np.ndarray:
    return a.ell(x, y, rx, ry, ramp, rot=rot, sep=INK, full=True, bias=bias)


def slab(a: Big, pts: Sequence[Pt], ramp: Ramp, r: float = 4, smooth: bool = False, bias: float = 0) -> np.ndarray:
    return a.puff(a.shape(pts, smooth), ramp, r, sep=INK, full=True, bias=bias)


def rings(a: Big, m: np.ndarray, pts: Sequence[Pt], rr: Sequence[float], cuts: Sequence[float], c: str, w: float = 0.03) -> None:
    """몸통을 가로지르는 마디 선. cuts는 길이 방향 위치(0~1)"""
    _, t = along(a, pts, rr)
    for k in cuts:
        paint(a, m & (np.abs(t - k) < w), c)


def shifted(p: Pt, q: Pt, k: float = 1) -> Pt:
    return (p[0] + q[0] * k, p[1] + q[1] * k)


def star4(a: Cv, x: int, y: int, c: str = BRASS[3], n: int = 1) -> None:
    a.dots([(x + i, y) for i in range(-n, n + 1)] + [(x, y + i) for i in range(-n, n + 1)], c)


def heart(a: Cv, x: int, y: int, c: str = RED[2], lit: str = RED[3]) -> None:
    a.grid(x, y, [".kk.kk.", "kclkcck", "kccccck", ".kccck.", "..kck..", "...k..."], {"k": INK, "c": c, "l": lit})


def settle(a: Big, foot: int = FOOT) -> Big:
    """부위 사이의 틈을 메우고, 외곽선을 두르고, 가장 낮은 점을 바닥 줄에 맞춘다"""
    plug(a, 5)
    b = finish(a, a.h - 1)
    low = int(np.nonzero(b._alpha().any(1))[0].max())
    b.cv = b.cv.shift(0, foot - low)
    return b


# ================================================================ 누에
SILK = [IV[1], IV[2], IV[3], WHITE]
SILK_FAR = [IV[1], IV[2], IV[2]]
TAPE = [BRASS[1], BRASS[2], BRASS[3]]
BABY = {"k": INK, "w": WHITE, "p": ROSE[2], "m": RED[0], "t": ROSE[1], "b": DIRT[1]}
EAGER = [
    ".bb.....bb.",
    "...........",
    ".kk....kkk.",
    "kwwk..kwwkk",
    "kwkk..kwkkk",
    "kkkk..kkkkk",
    ".kk....kkk.",
    "p..k..k...p",
    "....kk.....",
]
EAGER_SHUT = [
    ".bb.....bb.",
    "...........",
    "...........",
    "...........",
    "k..k..k...k",
    ".kk....kkk.",
    "...........",
    "p...kk....p",
    "....kk.....",
]
SPIN = [
    "bb.......bb",
    "..b.....b..",
    ".kk....kkk.",
    "kwkk..kwkkk",
    "kkkk..kkkkk",
    ".kk....kkk.",
    "pp.kkkk..pp",
    "pp.kmmk..pp",
    "...kkkk....",
]
HEAVE = [
    "bb......bb.",
    "..bb..bb...",
    ".kkk..kkk..",
    "kwkk..kwkk.",
    "kkkk..kkkk.",
    "...........",
    "p.kkkkkk..p",
    "..kmmmmk...",
    "..kmttmk...",
    "...kkkk....",
]
YELP = [
    "kk......kk.",
    "..kk..kk...",
    "kk......kk.",
    "...........",
    "p..kkkk...p",
    "...kmmk....",
    "...kttk....",
    "....kk.....",
]


def thimble(a: Big, x: float, y: float, rot: float = 0) -> None:
    """골무 모자. (x, y)는 챙 가운데"""
    a.pose(rot, (0, 0), (x, y))
    slab(a, [(-5.4, 0), (-4.2, -7), (-2.4, -8.6), (2.4, -8.6), (4.2, -7), (5.4, 0)], STEEL[1:], 4, bias=0.05)
    # 바늘을 받치는 오목한 자국
    for j in range(3):
        a.px([(i + (j % 2) - 2, -6.4 + j * 2) for i in (-1, 1, 3, 5)], STEEL[1])
    part(a, [(-6, 0.4), (0, 1), (6, 0.4)], [1.2] * 3, BRASS[1:])
    a.pose()


def tape(a: Big, pts: Sequence[Pt], r: float = 1.5) -> None:
    """눈금이 찍힌 줄자"""
    m = part(a, pts, [r] * len(pts), TAPE)
    _, t = along(a, pts, [r] * len(pts))
    n = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:])) / 3
    s = t * n % 1.0
    paint(a, m & (s > 0.72), BRASS[0])


def yarn(a: Big, x: float, y: float, r: float, turn: float = 0) -> None:
    """감은 실타래"""
    m = blob(a, x, y, r, r, [STEEL[2], STEEL[3], STEEL[4], WHITE], bias=0.1)
    for i in range(-3, 4):
        k = i * r * 0.36
        a.pose(turn + 38, (x, y))
        a.line([(x - r, y + k - 1), (x, y + k + 1), (x + r, y + k - 1)], BLUE[3], m & (a.xx + a.yy > x + y - r * 0.9))
    a.pose(turn - 50, (x, y))
    for k in (-0.3, 0.1, 0.5):
        a.line([(x - r, y + k * r), (x + r, y + k * r)], STEEL[3], m & (a.xx + a.yy < x + y - r * 0.2))
    a.pose()


def filament(a: Big, pts: Sequence[Pt], c: Ramp = (IV[3], WHITE)) -> None:
    part(a, pts, [0.7] * len(pts), c)


def paw(a: Big, pts: Sequence[Pt], far: bool = False, r: float = 2.4) -> None:
    """짤막한 앞발"""
    part(a, pts, [r] * (len(pts) - 1) + [r * 1.08], SILK_FAR if far else SILK, 0.04)


def grub(a: Big, pts: Sequence[Pt], rr: Sequence[float], cuts: Sequence[float] = (0.2, 0.36, 0.52, 0.67, 0.81)) -> np.ndarray:
    """통통한 마디 몸. 꽁무니에 작은 뿔이 있다"""
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    part(a, [(x1, y1), (x1 + ux * 3 + 1, y1 + uy * 3 - 2.4)], [1.5, 0.6], [FOX[1], FOX[2], FOX[3]])
    m = part(a, pts, rr, SILK, 0.04)
    rings(a, m, pts, rr, cuts, IV[1], 0.02)
    return m


def crescents(a: Big, m: np.ndarray, spots: Sequence[Pt]) -> None:
    """누에 등의 반달무늬"""
    for x, y in spots:
        a.line([(x - 1.4, y + 1), (x, y - 0.6), (x + 1.6, y + 0.6)], DIRT[3], m)


def baby_head(a: Big, x: float, y: float, rows: Sequence[str], hat: float | None = 0) -> None:
    blob(a, x, y, 9, 7.8, SILK, bias=0.08)
    face(a, x - 1.4, y + 0.8, rows, BABY)
    if hat is not None:
        thimble(a, x + 1.4, y - 6.4, hat)


def silkworm(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        paw(a, [(15, 34 + b), (9, 33 + b), (7, 29 - b * 2)], True)
        q = [(20, 26 + b), (25, 34.6 + b * 0.4), (34, 38.6), (41, 38 - b), (43, 33 - b * 3)]
        m = grub(a, q, [7, 8.6, 6, 4.4, 2.4])
        crescents(a, m, ((31, 34 + b), (26, 28 + b)))
        for x in (20, 27, 34):
            blob(a, x, 42, 2.8, 2.5, SILK, bias=0.1)
        # 목에 건 줄자. 한쪽 끝은 손에 쥐었다
        tape(a, [(26, 31 + b), (28, 36 + b), (27 + b * 2, 41)])
        tape(a, [(11, 29 + b), (18, 32.6 + b), (27, 30 + b)])
        baby_head(a, 17, 23 + b, EAGER_SHUT if b else EAGER, 8 - b * 4)
        tape(a, [(14, 32 + b), (12, 37 + b), (12 - b * 3, 42)])
        paw(a, [(22, 34 + b), (17, 37.6 + b), (13, 35.6 + b)])
    elif f == 2:
        # 입에서 뽑은 실을 치켜든 손에 감는다
        q = [(24, 27), (29, 35), (36, 39), (42, 37), (43, 31)]
        m = grub(a, q, [7, 8.6, 5.6, 4, 2.2])
        crescents(a, m, ((34, 34.4), (31, 29)))
        for x in (24, 31, 37):
            blob(a, x, 42, 2.8, 2.5, SILK, bias=0.1)
        tape(a, [(31, 31), (33, 36), (31, 41)])
        tape(a, [(16, 31), (22, 34), (31, 30)])
        paw(a, [(18, 34), (11, 29), (8, 20)], True)
        baby_head(a, 22, 24, SPIN, 14)
        filament(a, [(19.4, 27.6), (14, 32), (6, 31), (3.4, 22), (7, 14.6)])
        # 엄지를 세운 둥근 손과, 손목에 불룩하게 감긴 실
        paw(a, [(10, 9), (13.6, 5)], r=1.5)
        blob(a, 7.6, 8.4, 4.4, 3.8, SILK, bias=0.1)
        for x in (5.4, 8):
            a.line([(x, 5), (x, 6.4)], IV[1])
        m = blob(a, 8, 16, 6, 4.4, [BLUE[3], BLUE[4], STEEL[4], WHITE], bias=0.1)
        for k in (-2.4, 0.2, 2.8):
            a.line([(2, 15.4 + k), (8, 17 + k), (14, 15.4 + k)], BLUE[2], m)
        paw(a, [(26, 35), (20, 39), (14, 37.6)])
    elif f == 3:
        # 온몸을 뻗어 큰 실타래를 던진다
        q = [(24, 24), (31, 30), (36, 37), (41, 39), (43.4, 35)]
        m = grub(a, q, [7, 7.8, 5.6, 3.8, 2])
        crescents(a, m, ((37, 31), (33, 26)))
        for x in (32, 38):
            blob(a, x, 41.6, 2.8, 2.9, SILK, bias=0.1)
        paw(a, [(27, 30), (31, 24), (37, 20)], True)
        tape(a, [(30, 28), (37, 24), (42, 27)])
        tape(a, [(17, 27), (23, 31), (31, 27)])
        baby_head(a, 22, 20, HEAVE, -6)
        filament(a, [(15, 34), (18, 40), (10, 43), (7, 38)])
        paw(a, [(25, 31), (20, 33), (15, 33)])
        yarn(a, 8, 34, 6.4)
    else:
        # 제 실에 감기고 골무가 튀어 오른다
        paw(a, [(14, 32), (8, 28), (5, 22)], True)
        q = [(21, 27), (26, 35), (34, 39), (41, 37), (43, 31)]
        m = grub(a, q, [7, 8.8, 6, 4.2, 2.2])
        crescents(a, m, ((33, 34),))
        for x in (21, 28, 35):
            blob(a, x, 42, 2.8, 2.5, SILK, bias=0.1)
        tape(a, [(12, 30), (19, 33.6), (28, 30)])
        baby_head(a, 19, 24, YELP, None)
        for r in ([(13, 36), (22, 40), (34, 33)], [(15, 40), (24, 36), (33, 40)], [(9, 20), (18, 17.4), (29, 22)]):
            filament(a, r, (STEEL[3], STEEL[4]))
        filament(a, [(29, 22), (35, 20), (36, 14), (40, 16)], (STEEL[3], STEEL[4]))
        paw(a, [(27, 33), (33, 28), (36, 24)])
    a = settle(a)
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < FW - 1) & (a.yy > 0)
    if f == 2:
        for q in ([(17, 9), (19, 7)], [(17, 13), (18, 13)]):
            a.line(q, WHITE, clear)
    elif f == 3:
        a.line([polar((8, 34), t, 11) for t in range(96, 160, 9)], WHITE, clear)
    elif f == 4:
        over(a, lambda c: thimble(c, 21, 12, 24))
        star4(a.cv, 8, 12)
        star4(a.cv, 34, 6, WHITE)
    return a


# ================================================================ 번데기
GLAZE = LACQ
GLAZE_FAR = [LACQ[0], LACQ[1], LACQ[2]]
CONE = [PAPER[1], PAPER[3], IV[3], WHITE]
PROUD = {"k": INK, "w": WHITE, "p": RED[3], "m": RED[0], "t": ROSE[1]}
SMUG = [
    ".......kkk.",
    "......k...k",
    "kkkk.......",
    "......kkkk.",
    "kkkkk.wkkww",
    "wkkww.wkkww",
    ".www...www.",
    "p.........p",
    ".k.....kk..",
    "..kkkkk....",
]
SMUG_SHUT = [
    "kkkk...kkkk",
    "...........",
    ".www...www.",
    "wwwww.wwwww",
    "kkkkk.kkkkk",
    "p.........p",
    "..kkkkkkk..",
    "...kwwwk...",
    "....kkk....",
]
SQUASH = [
    "kk.......kk",
    ".kkk...kkk.",
    "wkkww.wkkww",
    "wkkww.wkkww",
    "...........",
    ".kkkkkkkkk.",
    ".kwkwkwkwk.",
    ".kkkkkkkkk.",
]
RAM = [
    "kk.....kk..",
    ".kkk.kkkk..",
    "wkkw.wkkww.",
    "wkkw.wkkww.",
    "...........",
    "p.kkkkkk..p",
    "..kwwwwk...",
    "..kmttmk...",
    "...kkkk....",
]
DAZED = [
    ".kkk...kkk.",
    "kwwwk.kwwwk",
    "kwkwk.kwkwk",
    "kwwwk.kwwwk",
    ".kkk...kkk.",
    "p.........p",
    "..kk.kk.kk.",
    ".k..k..k...",
]


def cone(a: Big, x: float, y: float, rot: float = 0, w: float = 11.4, h: float = 13) -> np.ndarray:
    """헌 종이를 만 고깔. (x, y)는 아가리 가운데. 붉은 줄무늬는 과자 봉지로 보여 넣지 않는다"""
    a.pose(rot, (0, 0), (x, y))
    m = slab(a, [(-w, -1), (0, 1), (w, -2.4), (w * 0.24, h), (-w * 0.2, h)], CONE, 5, bias=-0.04)
    # 글자 대신 물 바랜 줄
    for j in range(3, int(h), 3):
        a.line([(-w, j - 1), (w * 0.3, j + 1)], IV[1], m & ((a.xx.astype(int) + j) % 5 > 0))
    # 겹쳐 만 자락
    s = a.shape([(w * 0.3, -1), (w, -2.4), (w * 0.24, h), (-w * 0.1, h)], False) & m
    paint(a, s, PAPER[3])
    a.line([(w * 0.3, 0), (-w * 0.1, h)], PAPER[0], m)
    a.pose()
    return m


def husk(a: Big, pts: Sequence[Pt], rr: Sequence[float], cuts: Sequence[float], gloss: Sequence[tuple[Pt, Pt]], w: float = 0.028) -> np.ndarray:
    """반질반질한 주름 몸. 골 아래에 밝은 마루를 붙여 윤을 낸다"""
    m = part(a, pts, rr, GLAZE, 0.2)
    rings(a, m, pts, rr, [k + w * 1.9 for k in cuts], FOX[2], w * 0.8)
    rings(a, m, pts, rr, cuts, LACQ[0], w)
    for p, q in gloss:
        a.line([p, q], WHITE, m)
    return m


def feelers(a: Big, x: float, y: float, sway: float = 0) -> None:
    """끝이 동그란 짧은 더듬이. 없으면 빵으로 보인다. (x, y)는 이마 위"""
    for dx, c in ((5, GLAZE_FAR), (0, GLAZE[1:])):
        tip = (x + dx - 4 + sway, y - 5)
        part(a, [(x + dx, y + 1), (x + dx - 0.6, y - 3), tip], [0.9, 0.8, 0.8], c)
        blob(a, *tip, 1.7, 1.6, c, bias=0.1)


def noodle(a: Big, pts: Sequence[Pt], far: bool = False, r: float = 1.7) -> None:
    """가는 팔과 둥근 주먹"""
    # 앞팔은 배보다 밝아야 팔짱이 묻히지 않는다
    c = GLAZE_FAR if far else [LACQ[3], LACQ[4], FOX[2]]
    part(a, pts, [r] * len(pts), c)
    blob(a, *pts[-1], r + 0.7, r + 0.6, c, bias=0.1)


def pupa(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        # 가슴을 내밀고 팔짱을 꼈다. 허리를 깊이 굽히면 빵이나 새우로 보인다
        b = f
        q = [(30, 42), (31.4, 36.4 + b * 0.3), (28.4, 30.8 + b * 0.6), (22, 26.6 + b)]
        feelers(a, 19, 19 + b, b * -1.6)
        husk(a, q, [5.4, 8, 9.2 + b * 0.5, 9], (0.16, 0.3, 0.44, 0.58, 0.74), [((33, 24.6 + b), (36, 27.6 + b)), ((38.4, 32.6 + b), (38.4, 34.6 + b))], 0.022)
        face(a, 20, 26 + b, SMUG_SHUT if b else SMUG, PROUD)
        cone(a, 29.4, 37, 2, 12, 9.4)
        noodle(a, [(34, 35 + b), (28, 38.6 + b), (20, 36.4 + b)], True)
        noodle(a, [(17, 34 + b), (23, 38.6 + b), (32, 35.8 + b)])
    elif f == 2:
        # 주름을 바싹 접어 납작해졌다
        q = [(35, 42), (37, 37), (32, 34), (21, 34.6)]
        feelers(a, 17, 26, 1)
        husk(a, q, [6, 8, 8.8, 9.6], (0.1, 0.22, 0.34, 0.46, 0.58, 0.7), [((33, 26.6), (37, 28.6)), ((43, 35), (43, 36))], 0.026)
        face(a, 19.4, 33.8, SQUASH, PROUD)
        cone(a, 35, 40, 3, 10.4, 7)
        noodle(a, [(13, 38), (9, 39.4), (8, 43)])
        noodle(a, [(27, 40), (25, 43), (20, 43.4)])
    elif f == 3:
        # 고깔을 딛고 용수철처럼 뻗어 이마로 박는다
        noodle(a, [(28, 18), (34, 12), (41, 10)], True)
        q = [(38, 36), (37, 27), (28, 20), (14, 24)]
        feelers(a, 12, 15, 2)
        husk(a, q, [5.4, 6.4, 7, 8.8], (0.16, 0.27, 0.38, 0.49, 0.6, 0.71, 0.82), [((31, 15), (34, 17)), ((39, 23), (40, 26))], 0.018)
        face(a, 12.4, 24.6, RAM, PROUD)
        cone(a, 37.6, 34, 4, 8.6, 10)
        noodle(a, [(25, 27), (28, 33), (24, 37)])
    else:
        # 고깔이 머리로 뒤집히고 맨 꽁무니가 드러난다
        noodle(a, [(15, 30), (8, 28), (5, 22)], True)
        q = [(26, 41), (25, 36), (24, 29)]
        husk(a, q, [5, 8.6, 9.6], (0.2, 0.46), [((31, 25), (32, 28))], 0.04)
        face(a, 22.6, 28.4, DAZED, PROUD)
        noodle(a, [(33, 31), (40, 28), (42, 22)])
        a.pose()
        over(a, lambda c: cone(c, 26, 21.4, 192, 10.4, 12))
    a = settle(a)
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < FW - 1) & (a.yy > 0)
    if f == 0:
        star4(a.cv, 43, 21, WHITE, 2)
    elif f == 1:
        star4(a.cv, 44, 25, WHITE)
    elif f == 2:
        for q in ([(8, 27), (5, 25)], [(27, 20), (27, 16)], [(38, 22), (40, 19)]):
            a.line(q, WHITE, clear)
    elif f == 3:
        for q in ([(1, 14), (3, 16)], [(1, 34), (3, 32)], [(8, 9), (9, 12)]):
            a.line(q, BRASS[3], clear)
    elif f == 4:
        star4(a.cv, 9, 11)
        star4(a.cv, 40, 11, WHITE)
    return a


# ================================================================ 불나방
DUST = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
FLUFF = [PAPER[0], PAPER[1], PAPER[3], GLOW]
CHAR = [HAIR[0], HAIR[1]]
POET = {"k": INK, "w": WHITE, "p": ROSE[2], "m": RED[0], "t": ROSE[1], "r": RED[2], "l": RED[3]}
DREAM = [
    ".kk.....kk..",
    "k..........k",
    ".kkk...kkkk.",
    "kwwkk.kwwkkk",
    "kwkkk.kwkkkk",
    "kkkwk.kkkkwk",
    ".kkk...kkkk.",
    "p....k.....p",
    "...kk.......",
]
DREAM_SHUT = [
    ".kk.....kk..",
    "k..........k",
    "............",
    "............",
    "kkkkk.kkkkkk",
    ".k.k...k.k..",
    "pp........pp",
    "....kkk.....",
]
RECITE = [
    ".kk.....kk..",
    "k..........k",
    "............",
    ".kkk...kkkk.",
    "k...k.k....k",
    "............",
    "pp.kkkk...pp",
    "...kmmk.....",
    "....kk......",
]
SMITTEN = [
    "rr.rr.rr.rr.",
    "rlrrr.rlrrr.",
    "rrrrr.rrrrr.",
    ".rrr...rrr..",
    "..r.....r...",
    "p.kkkkkkk..p",
    "..kwwwwwk...",
    "..kmmttmk...",
    "...kkkkk....",
]
SOB = [
    "kk.......kk.",
    "..kk...kk...",
    "kkkk...kkkk.",
    "...........",
    "p..kkkkk...p",
    "...kmmmk....",
    "...kmtmk....",
    "....kkk.....",
]


def scorched(a: Big, root: Pt, pts: Sequence[Pt], spot: tuple[float, float, float] | None, far: bool = False, seed: int = 0, burnt: float = 2.4) -> None:
    """끝이 그을린 날개. 가장자리에서 burnt px까지 숯이 되고 그 틈에 불씨가 남았다"""
    m = a.shape(pts)
    ramp = DUST[1:4] if far else DUST[1:]
    a.puff(m, ramp, 7, sep=INK, full=True, bias=0.1)
    x0, y0 = a.at(*root)
    oy, ox = np.nonzero(~np.pad(m, 1))
    rim_d = np.hypot(a.yy[..., None] + 1 - oy, a.xx[..., None] + 1 - ox).min(-1)
    ang = np.arctan2(a.yy - y0, a.xx - x0)
    # 몸에 붙은 안쪽은 타지 않는다
    away = np.hypot(a.xx - x0, a.yy - y0) > max(math.hypot(p[0] - root[0], p[1] - root[1]) for p in pts) * 0.5
    jag = burnt + 0.9 * np.sin(ang * 14 + seed)
    # 뿌리에서 퍼지는 맥
    for p in pts[1:-1:2]:
        a.line([root, (root[0] + (p[0] - root[0]) * 0.7, root[1] + (p[1] - root[1]) * 0.7)], ramp[0], m)
    char = m & away & (rim_d <= jag)
    a._put(char, (rim_d > 1.5).astype(int), CHAR)
    glow = m & away & (rim_d > jag) & (rim_d <= jag + 1)
    paint(a, glow & (np.sin(ang * 23 + seed) > -0.2), FIRE[2])
    if spot:
        x, y, r = spot
        a.ell(x, y, r, r, [FOX[3]], clip=m & ~char)
        a.ell(x, y, r * 0.56, r * 0.56, [INK], clip=m & ~char)


def plume(a: Big, pts: Sequence[Pt], r: float = 2) -> None:
    """빗살 더듬이. 굵게 채우면 짐승 귀로 보여 대와 빗살만 그린다"""
    s = spline(pts, 12)
    acc = 1.5
    for p, q in zip(s, s[1:]):
        ux, uy = (q - p) / (math.hypot(*(q - p)) or 1)
        acc += math.hypot(*(q - p))
        if acc >= 3.2:
            acc = 0
            w = r + 1.2
            a.line([tuple(q), (q[0] + ux * w * 0.5, q[1] + w)], PAPER[2])
    a.limb(pts, [0.8, 0.8, 0.7, 0.6], [DIRT[3], PAPER[2]])


def moth_head(a: Big, x: float, y: float, rows: Sequence[str], droop: bool = False) -> None:
    if droop:
        plume(a, [(x - 4, y - 5), (x - 8, y - 9), (x - 12, y - 7), (x - 13, y - 2)])
        plume(a, [(x + 4, y - 5), (x + 8, y - 9), (x + 12, y - 6), (x + 12, y - 1)])
    else:
        plume(a, [(x - 3, y - 5), (x - 6, y - 9.4), (x - 10, y - 11.4), (x - 14, y - 10)])
        plume(a, [(x + 3, y - 5), (x + 5, y - 9.4), (x + 9, y - 11.8), (x + 14, y - 11)])
    blob(a, x, y, 8.4, 7.2, FLUFF, bias=0.1)
    # 시인의 헝클어진 앞머리. 맨머리면 사슴으로 보인다
    a.tufts([((x + 2, y - 6), (x + 1, y - 9), (x + 4, y - 11), 1.8), ((x + 3, y - 6), (x - 1, y - 7.6), (x - 4, y - 5), 1.8)], DUST[1:4], INK, 0.1)
    face(a, x - 0.6, y + 0.8, rows, POET)


def ruff(a: Big, x: float, y: float, w: float = 7) -> None:
    """목을 감싼 털"""
    a.limb([(x - w, y - 1), (x, y + 1.6), (x + w, y - 1)], [2.6, 3.4, 2.6], [IV[1], IV[3], WHITE], sep=INK, full=True, fur=(0.12, 7))


def tail(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    m = part(a, pts, rr, [LACQ[2], LACQ[4], FOX[3]], 0.04)
    rings(a, m, pts, rr, (0.35, 0.6, 0.84), LACQ[1], 0.04)


def claw(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    c = DUST[:3] if far else DUST[1:4]
    part(a, pts, [1.3] * len(pts), c)
    blob(a, *pts[-1], 1.7, 1.6, c, bias=0.1)


def note(a: Big, x: float, y: float, rot: float = 0) -> None:
    """접은 편지. 붉은 하트로 봉했다"""
    a.pose(rot, (0, 0), (x, y))
    m = slab(a, [(-5, -3.6), (5, -3.6), (5, 3.6), (-5, 3.6)], [IV[2], IV[3], WHITE], 2)
    a.line([(-5, -3.6), (0, 0.6), (5, -3.6)], IV[0], m)
    x0, y0 = a.ip(0, 0)
    a.pose()
    a.cv.dots([(x0 - 1, y0 - 1), (x0 + 1, y0 - 1), (x0 - 1, y0), (x0, y0), (x0 + 1, y0), (x0, y0 + 1)], RED[2])


def blossom(a: Big, root: Pt, tip: Pt) -> None:
    """들꽃 한 송이"""
    mid = ((root[0] + tip[0]) / 2 + 1, (root[1] + tip[1]) / 2)
    part(a, [root, mid, tip], [0.8, 0.8, 0.8], [LEAF[3], LEAF[4]])
    x, y = tip
    for t in range(0, 360, 72):
        blob(a, *polar((x, y), t + 18, 2.6), 1.7, 1.7, [BLUE[3], BLUE[4], WHITE], bias=0.2)
    a.ell(x, y, 1.6, 1.6, [BRASS[2], BRASS[3]], bias=0.2)


def firemoth(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        # 날개를 위아래로 젓는다
        d = 0 if f == 0 else 1
        up = 0 if f == 0 else 6
        scorched(a, (19, 21 + d), [(19, 20 + d), (13, 11 + up), (4, 7 + up), (1.6, 14 + up), (4, 21 + up * 0.6), (3, 29 + up * 0.2), (10, 32), (17, 27 + d)], (7, 16 + up * 0.8, 2.4), True, 1)
        scorched(a, (26, 21 + d), [(26, 20 + d), (33, 9 + up), (42, 4 + up), (46, 10 + up), (44, 19 + up * 0.7), (46, 27 + up * 0.3), (38, 34), (29, 28 + d)], (39, 14 + up * 0.8, 3), False, 2)
        tail(a, [(23, 24 + d), (25, 31 + d), (29 - f * 2, 36 + d)], [5, 4.4, 1.6])
        ruff(a, 22.6, 23 + d)
        claw(a, [(27, 26 + d), (31, 29 + d), (34, 26 + d)])
        blossom(a, (34, 28 + d), (36.6, 19.4 + d * 2))
        claw(a, [(33, 28 + d), (34, 26 + d)])
        moth_head(a, 21, 15.6 + d, DREAM_SHUT if f else DREAM)
        claw(a, [(18, 26 + d), (13, 29.4 + d), (9, 27 + d)])
        note(a, 7.4, 25 + d, -12)
        claw(a, [(11, 28.6 + d), (9.6, 27.4 + d)])
    elif f == 2:
        # 날개를 접어 세우고 편지를 펼쳐 읊는다
        scorched(a, (30, 24), [(28, 23), (27, 12), (31, 4), (38, 2.4), (41, 9), (39, 20), (33, 28)], (34, 11, 2.6), True, 3)
        scorched(a, (31, 25), [(30, 24), (35, 13), (43, 7), (46, 13), (45, 22), (44, 31), (36, 33)], (41, 16, 3), False, 4)
        tail(a, [(28, 25), (31, 31), (36, 35)], [5, 4.4, 1.6])
        ruff(a, 26, 24)
        moth_head(a, 24, 16.4, RECITE)
        claw(a, [(29, 27), (33, 31), (28, 31.6)])
        claw(a, [(20, 27), (17, 31), (13, 32)], True)
        m = slab(a, [(2, 20), (13, 22), (15, 35), (4, 34)], [IV[2], IV[3], WHITE], 2)
        # 글자 대신 물결줄과 하트
        for y in (25, 28, 31):
            a.line([(4.4 + (y - 25) * 0.2, y - 0.8), (11.6 + (y - 25) * 0.2, y + 0.4)], ROSE[1], m)
        a.px([(6, 22), (8, 22), (6, 23), (7, 23), (8, 23), (7, 24)], RED[2])
        claw(a, [(16, 31), (14.4, 30)])
    elif f == 3:
        # 날개 끝에 불이 붙은 채 두 팔을 벌려 몸을 던진다
        for q, r in (([(32, 12), (38, 8), (43.6, 5)], (4, 3, 0.7)), ([(37, 18), (41, 14), (45.4, 13)], (4, 2.6, 0.7)), ([(37, 27), (41, 26), (45.4, 23)], (3.6, 2.4, 0.7))):
            part(a, q, r, [FIRE[1], FIRE[2], FIRE[3], FIRE[4]], 0.1)
        scorched(a, (23, 18), [(20, 18), (20, 10), (27, 5), (35, 5), (37, 10), (33, 16), (27, 20)], (29, 11, 2.4), True, 5)
        scorched(a, (26, 22), [(24, 20), (31, 15), (39, 15), (41, 22), (39, 29), (32, 30), (26, 27)], (34, 21, 3), False, 6)
        tail(a, [(24, 24), (29, 30), (33, 36)], [5, 4.2, 1.4])
        ruff(a, 22, 25, 6)
        claw(a, [(15, 25), (7, 23), (3.4, 17)], True)
        moth_head(a, 17, 21, SMITTEN)
        claw(a, [(22, 29), (15, 33), (9, 33)])
        note(a, 7, 32.6, 14)
        claw(a, [(10, 33.6), (9.4, 33)])
    else:
        # 날개에 구멍이 나고 편지가 두 쪽이 났다
        scorched(a, (19, 20), [(19, 19), (12, 16), (3, 18), (2, 25), (5, 31), (12, 32), (17, 27)], None, True, 7, 2)
        scorched(a, (27, 20), [(27, 19), (35, 14), (44, 16), (46, 24), (43, 32), (35, 34), (29, 28)], None, False, 8, 2)
        for x, y, r in ((7, 22, 1.2), (10, 28, 0.9), (41, 20, 1.6), (39, 28, 1.2)):
            blob(a, x, y, r, r, [FIRE[2]])
        tail(a, [(23, 24), (24, 31), (21, 36)], [5, 4.4, 1.6])
        ruff(a, 22.6, 23)
        moth_head(a, 22, 15.6, SOB, True)
        claw(a, [(17, 26), (12, 23), (8, 17)])
        claw(a, [(28, 26), (33, 23), (38, 18)])
    a = settle(a, FOOT - 8)
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < FW - 1) & (a.yy > 0)
    if f == 2:
        heart(a.cv, 6, 6)
        a.cv.dots([(3, 15), (4, 14)], ROSE[2])
    elif f == 3:
        for q in ([(40, 32), (45, 31)], [(37, 36), (42, 35)]):
            a.line(q, WHITE, clear)
    elif f == 4:
        def torn(c: Big) -> None:
            slab(c, [(2, 5), (8, 3), (7, 6), (9, 8), (8, 11), (4, 12)], [IV[2], IV[3], WHITE], 2)
            slab(c, [(39, 3), (45, 5), (44, 12), (38, 11), (40, 8), (38, 6)], [IV[2], IV[3], WHITE], 2)
            c.line([(4, 7), (6, 6)], ROSE[1])
            c.line([(41, 7), (43, 7)], ROSE[1])

        over(a, torn)
        a.cv.dots([(12, 20), (12, 21), (32, 20), (32, 21)], BLUE[4])
    return a


# ================================================================ 뽕나무
BARK = [DIRT[0], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
BARK_FAR = [DIRT[0], DIRT[1], DIRT[2]]
GREEN = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
AUNT = {"k": INK, "w": WHITE, "p": RED[3], "m": RED[0], "t": ROSE[1], "d": DIRT[1]}
JOLLY = [
    ".kkk....kkk.",
    "k..........k",
    ".kkk...kkkk.",
    "kkkww.kkkwwk",
    "kkkww.kkkwwk",
    ".kkk...kkkk.",
    "pp..dd....pp",
    ".kkkkkkkkk..",
    ".kwwwwwwwk..",
    "..kkkkkkk...",
]
JOLLY_SHUT = [
    ".kkk....kkk.",
    "k..........k",
    "............",
    ".kkk...kkkk.",
    "k...k.k....k",
    "............",
    "pp..dd....pp",
    ".kkkkkkkkk..",
    ".kwwwwwwwk..",
    "..kkkkkkk...",
]
BUSTLE = [
    "kk.......kk.",
    "..kk...kk...",
    ".kkk...kkkk.",
    "kkkww.kkkwwk",
    "kkkww.kkkwwk",
    ".kkk...kkkk.",
    "pp..dd....pp",
    "...kkkkk....",
    "...kmmmk....",
    "....kkk.....",
]
HEARTY = [
    ".kk.....kk..",
    "k..k...k..k.",
    ".kkk..kkkk..",
    "k...kk....k.",
    "....dd......",
    "p.kkkkkkk..p",
    "..kwwwwwk...",
    "..kmmmmmk...",
    "..kmtttmk...",
    "...kkkkk....",
]
FLUSTER = [
    "kk........kk",
    "..kk....kk..",
    "....k..k....",
    "..kk....kk..",
    "kk...dd...kk",
    "............",
    "pp.kkkkkk.pp",
    "..kmmmmmmk..",
    "..kmmttmmk..",
    "...kkkkkk...",
]


def leaf(a: Big, x: float, y: float, deg: float, ln: float = 6, w: float = 2.8, ramp: Ramp = GREEN[1:]) -> None:
    """뽕잎. (x, y)는 잎자루, deg는 끝이 향하는 쪽"""
    n = polar((0, 0), deg + 90, 1)
    q = polar((x, y), deg, ln)
    b, c = polar((x, y), deg, ln * 0.28), polar((x, y), deg, ln * 0.66)
    m = slab(a, [(x, y), shifted(b, n, w), shifted(c, n, w * 0.8), q, shifted(c, n, -w * 0.8), shifted(b, n, -w)], ramp, 3, True, 0.06)
    a.line([(x, y), polar((x, y), deg, ln * 0.72)], ramp[0], m)


def loose(a: Big, x: float, y: float, deg: float, ln: float = 8, w: float = 3.4) -> None:
    """흩날리는 뽕잎. 둥글리면 수박으로 보여 끝을 뾰족하게 두고 잎자루를 단다"""
    n = polar((0, 0), deg + 90, 1)
    stalk = polar((x, y), deg + 200, 2.4)
    part(a, [stalk, (x, y)], [0.6, 0.6], [LEAF[4]])

    def at(t: float, s: float) -> Pt:
        return shifted(polar((x, y), deg, ln * t), n, s * w)

    m = slab(a, [at(0, 0), at(-0.06, 0.7), at(0.24, 1), at(0.56, 0.74), at(1, 0), at(0.56, -0.74), at(0.24, -1), at(-0.06, -0.7)], GREEN, 3, bias=0.12)
    a.line([(x, y), polar((x, y), deg, ln * 0.74)], LEAF[1], m)
    for s in (-1, 1):
        a.line([at(0.3, 0), at(0.5, 0.5 * s)], LEAF[2], m)


def heap(a: Big, x: float, y: float, w: float, h: float) -> None:
    """고봉밥처럼 쌓은 뽕잎"""
    for dx, dy, t in ((-0.75, 0.0, 165), (0.75, 0.0, 15), (-0.45, -0.3, 135), (0.45, -0.3, 45), (0.0, -0.55, 90), (-0.3, 0.05, 115), (0.35, 0.05, 65)):
        leaf(a, x + dx * w * 0.5, y + dy * h, t, h * 0.72, h * 0.36)


def berry(a: Big, x: float, y: float, k: float = 1) -> None:
    """오디. 알이 다닥다닥 붙었다"""
    part(a, [(x, y - 3.4 * k), (x, y - 2 * k)], [0.6, 0.6], [LEAF[3]])
    m = part(a, [(x, y - 1.2 * k), (x, y + 1.6 * k)], [2 * k, 1.5 * k], [PURPLE[1], PURPLE[2]])
    x0, y0 = a.ip(x, y)
    a._put(m & ((a.xx + a.yy) % 2 == 0) & (a.xx <= x0) & (a.yy <= y0 + 1), np.zeros(m.shape, int), [PURPLE[3]])


def basket(a: Big, x: float, y: float, rot: float = 0, w: float = 9.6) -> None:
    """싸리 소쿠리. (x, y)는 아가리 가운데"""
    a.pose(rot, (0, 0), (x, y))
    m = slab(a, [(-w, 0), (w, 0), (w * 0.8, 5), (w * 0.5, 7.6), (-w * 0.5, 7.6), (-w * 0.8, 5)], [PAPER[0], PAPER[1], PAPER[2], PAPER[3]], 4)
    u = (a.xx - x) * math.cos(math.radians(rot)) + (a.yy - y) * math.sin(math.radians(rot))
    v = -(a.xx - x) * math.sin(math.radians(rot)) + (a.yy - y) * math.cos(math.radians(rot))
    paint(a, m & ((np.floor(u / 2) + np.floor(v / 2)) % 2 == 0) & (v > 1), DIRT[2])
    part(a, [(-w - 0.4, 0), (0, 0.8), (w + 0.4, 0)], [1.4] * 3, [DIRT[2], PAPER[2], PAPER[3]])
    a.pose()


def bough(a: Big, pts: Sequence[Pt], fingers: Sequence[float], far: bool = False, r: float = 2.2) -> None:
    """가지 팔과 잔가지 손가락"""
    c = BARK_FAR if far else BARK[:4]
    for t in fingers:
        part(a, [pts[-1], polar(pts[-1], t, 4)], [1.2, 0.9], c)
    part(a, pts, [r + 0.4] + [r] * (len(pts) - 2) + [r * 0.8], c)


def trunk(a: Big, top: Pt, base: Pt) -> None:
    """뿌리 발이 벌어진 밑동"""
    (x0, y0), (x1, y1) = top, base
    for s, c in ((9, BARK_FAR), (-10, BARK[:4]), (0, BARK[:4])):
        part(a, [(x1 + s * 0.4, y1 - 4), (x1 + s * 0.8, y1 - 0.6), (x1 + s * 1.2 - 1, y1)], [3, 2.2, 1], c)
    m = part(a, [(x1, y1 - 3), ((x0 + x1) / 2, (y0 + y1) / 2), (x0, y0)], [6.6, 7.4, 9], BARK, 0.02)
    # 나뭇결
    for dx, k, ln in ((4, 0.4, 5), (-3, 0.72, 4), (6, 0.16, 4), (1.6, 0.8, 4)):
        x, y = x0 + (x1 - x0) * k + dx, y0 + (y1 - y0) * k + 1
        a.line([(x, y), (x + 0.6, y + ln)], DIRT[1], m)


def tresses(a: Big, x: float, y: float, sway: float = 0) -> None:
    """수건 밖으로 뻗은 잎 머리"""
    for dx, dy, t, ln in ((7, -4, 30, 8.4), (9, 1, 2, 8.4), (8.4, 5, -30, 8), (3, -5.6, 66, 7), (-4, -5.6, 114, 7), (-8, -2, 158, 6.4)):
        leaf(a, x + dx, y + dy, t + sway, ln, 3.4)


def kerchief(a: Big, x: float, y: float, rot: float = 0) -> None:
    """이마에 질끈 맨 물방울무늬 머릿수건. 매듭은 뒤통수에 있다"""
    a.pose(rot, (0, 0), (x, y))
    for q in ([(9, 1), (13, -2), (16, -1)], [(9, 1), (13, 3), (15, 6)]):
        part(a, q, [1.2, 2, 1], [IV[1], IV[3], WHITE])
    slab(a, [(-10, 1.6), (-9, -4), (-4, -8), (3, -8), (8.6, -4), (10, 1.6), (4, -0.4), (-4, -0.4)], [IV[1], IV[2], IV[3], WHITE], 6, True, 0.05)
    for p in ((-6, -3), (-1, -5.4), (4, -3), (-2, -2), (8, -1)):
        a.px([p, (p[0] + 1, p[1])], RED[2])
    blob(a, 10, 1, 1.8, 1.8, [IV[1], IV[3], WHITE])
    a.pose()


def mulberry(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        tresses(a, 28, 16.6 + b, b * 9)
        bough(a, [(23, 32 + b), (15, 38 + b), (9, 39 + b)], (180,), True)
        trunk(a, (27.6, 22 + b), (30, 44))
        kerchief(a, 27.6, 16.4 + b, -3)
        face(a, 25, 23.6 + b, JOLLY_SHUT if b else JOLLY, AUNT)
        berry(a, 37.6 + b, 29 + b * 2)
        berry(a, 16.6 - b, 24.6 + b * 2)
        heap(a, 11.6, 33.4 + b * 1.6, 16, 8)
        basket(a, 11.6, 34 + b * 1.6, -3)
        bough(a, [(35, 33 + b), (29, 38.6 + b), (20.6, 39.6 + b)], (160, 200))
    elif f == 2:
        # 소쿠리를 번쩍 들어 까분다
        for dx, dy, t in ((8, 0, 10), (8, 4, -24), (-9, 1, 172)):
            leaf(a, 26 + dx, 24 + dy, t, 7, 3)
        bough(a, [(19, 37), (8, 33), (9, 24), (12, 15)], (60, 120), True)
        trunk(a, (25.6, 30), (27, 44))
        kerchief(a, 25.6, 25.4, 4)
        face(a, 23, 32, BUSTLE, AUNT)
        berry(a, 36, 36)
        berry(a, 14.6, 34)
        heap(a, 23, 12, 17, 6.4)
        basket(a, 23, 12.6, -9, 11)
        bough(a, [(32, 38), (42, 33), (41, 22), (35, 13)], (60, 120, 180))
    elif f == 3:
        # 소쿠리를 뒤집어 잎을 폭포처럼 쏟는다
        tresses(a, 31, 17.6, -4)
        bough(a, [(26, 28), (22, 21), (17, 16)], (150, 200), True)
        trunk(a, (30, 22), (34, 44))
        kerchief(a, 30, 16.8, -8)
        face(a, 27, 24.2, HEARTY, AUNT)
        berry(a, 40, 29)
        for x, y, t in ((14, 25, 280), (7, 23, 250), (15, 33, 295), (6, 30, 220), (11, 31, 262), (8, 38, 205), (15, 40, 330), (11, 38, 265)):
            loose(a, x, y, t, 7.4, 3.2)
        berry(a, 9, 37, 0.9)
        berry(a, 15, 32, 0.9)
        basket(a, 9.6, 21, 204, 9)
        bough(a, [(37, 32), (28, 34), (21, 27), (17, 20)], (120, 170))
    else:
        # 소쿠리를 뒤집어썼다
        tresses(a, 28, 19, -20)
        bough(a, [(21, 36), (13, 35), (7, 28)], (90, 130, 170), True)
        trunk(a, (28, 24), (29, 44))
        berry(a, 18, 31)
        face(a, 26.6, 28, FLUSTER, AUNT)
        for x, y, t in ((17, 19, 200), (37, 19, -20)):
            leaf(a, x, y, t, 6, 2.6)
        basket(a, 27, 16.4, 188, 11)
        bough(a, [(35, 37), (41, 35), (43, 28)], (50, 90, 130))
        berry(a, 37.4, 31)
    a = settle(a)
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < FW - 1) & (a.yy > 0)
    if f == 2:
        for q in ([(6, 6), (4, 9)], [(5, 13), (4, 16)], [(38, 5), (40, 8)]):
            a.line(q, WHITE, clear)
        over(a, lambda c: [loose(c, 40, 8, -30, 6, 2.6), loose(c, 3.4, 27, 100, 6, 2.4)])
    elif f == 3:
        for q in ([(1, 13), (2, 9)], [(5, 9), (6, 6)]):
            a.line(q, WHITE, clear)
    elif f == 4:
        over(a, lambda c: [loose(c, 5, 16, 60, 7, 2.8), loose(c, 43, 13, 110, 7, 2.8)])
        star4(a.cv, 14, 6)
    return a


MOBS: dict[str, Callable[[int], Big]] = {"silkworm": silkworm, "pupa": pupa, "firemoth": firemoth, "mulberry": mulberry}
AIR = {"firemoth": (8, 14)}


# ================================================================ 누에 부인
FUR = [IV[1], IV[2], IV[3], WHITE]
JADE = [TEAL[1], TEAL[2], TEAL[3], FF[3]]
JADE_FAR = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
SCALE = [PAPER[1], PAPER[2], PAPER[3], IV[3], WHITE]
SCALE_FAR = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
COMB = [DIRT[2], PAPER[1], PAPER[2], PAPER[3]]
WINE = [ROSE[0], ROSE[0], ROSE[1], ROSE[2]]
LILAC = [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]
SNOW = [STEEL[3], STEEL[4], IV[3], WHITE]


def thread(a: Big, pts: Sequence[Pt], r: float = 0.85, clip: np.ndarray | None = None) -> None:
    """인연의 붉은 실"""
    a.limb(pts, [r] * len(pts), [RED[2], RED[3]], sep=INK, full=True, clip=clip)


def feather(a: Big, pts: Sequence[Pt], w: float = 8) -> None:
    """빗살 더듬이. 속을 채우면 양의 뿔로 보여 빗살을 하나씩 떼어 그린다"""
    s = spline(pts, 20)
    acc, n = 0.0, len(s)
    teeth = []
    for i in range(6, n - 3):
        d = s[i + 1] - s[i]
        ln = math.hypot(*d) or 1
        acc += ln
        if acc >= 4:
            acc = 0
            size = w * math.sin(math.pi * (0.12 + 0.8 * i / n)) ** 0.7
            teeth.append((s[i], d / ln, size))
    for v in (-1, 1):
        for q, (ux, uy), size in teeth:
            tip = (q[0] + (ux * 0.75 - uy * v) * size, q[1] + (uy * 0.75 + ux * v) * size)
            mid = (q[0] + (ux * 0.25 - uy * v * 0.55) * size, q[1] + (uy * 0.25 + ux * v * 0.55) * size)
            a.limb([tuple(q), mid, tip], [1.1, 1, 0.7], COMB[1:], sep=INK, full=True)
    a.limb(pts, [1.6, 1.5, 1.4, 1.2, 0.8], [DIRT[2], DIRT[3], DIRT[4]], sep=INK, full=True)


def mantle(a: Big, root: Pt, pts: Sequence[Pt], spot: tuple[float, float, float] | None, far: bool = False) -> None:
    """누에나방의 흰 날개. 숄처럼 어깨에서 내려온다"""
    ramp = SCALE_FAR if far else SCALE
    m = a.shape(pts)
    a.puff(m, ramp, 13, sep=INK, full=True, bias=0.04)
    (x0, y0) = root
    for p in pts[1:-1]:
        a.line([tuple(q) for q in spline([root, ((x0 + p[0]) / 2 + (p[1] - y0) * 0.05, (y0 + p[1]) / 2 - (p[0] - x0) * 0.05), p], 10)], PAPER[1] if not far else PAPER[0], m)
    # 가장자리를 따르는 물결 띠
    for k, w in ((0.86, 1.2), (0.7, 0.8)):
        q = [(x0 + (p[0] - x0) * k, y0 + (p[1] - y0) * k) for p in pts[1:-1]]
        a.limb(q, [w] * len(q), [PAPER[0], DIRT[4]] if not far else [DIRT[2], DIRT[3]], clip=m)
    if spot is None:
        return
    x, y, r = spot
    a.ell(x, y, r, r * 1.1, [DIRT[2], DIRT[3]], clip=m)
    a.ell(x, y, r * 0.7, r * 0.8, [TEAL[2], TEAL[3]], clip=m)
    a.ell(x + 0.6, y + 0.4, r * 0.44, r * 0.52, [NIGHT[1]], clip=m)
    a.px([(x - 1, y - 1)], WHITE)


def flounce(a: Big, x: float, y: float, w: float, h: float, ramp: Ramp, trim: str, n: int = 7, sway: float = 0, top: float = 8, bloom: tuple[str, str] | None = None) -> None:
    """치마 한 겹. 허리에서 종처럼 퍼지고 밑단은 물결친다. (x, y)는 허리 가운데"""
    def side(s: int, t: float) -> Pt:
        half = top + (w - top) * math.sin(t * math.pi / 2) ** 0.85
        return (x + s * half + sway * t * t, y + h * t)

    left = [side(-1, t) for t in (0, 0.2, 0.42, 0.64, 0.84, 1)]
    right = [side(1, t) for t in (1, 0.84, 0.64, 0.42, 0.2, 0)]
    hem = []
    for i in range(1, n * 2):
        u = i / n - 1
        hem.append((x + u * w + sway, y + h + 4.6 * (1 - u * u) + (2.4 if i % 2 else -0.8)))
    m = a.shape([*left, *hem, *right], True, 5)
    a.puff(m, ramp, 11, sep=INK, full=True, bias=-0.02)
    for i in range(2, n * 2, 2):
        u = i / n - 1
        a.fold([(x + u * w * 0.36 + sway * 0.06, y + h * 0.24), (x + u * w * 0.76 + sway * 0.4, y + h * 0.62), (x + u * w + sway, y + h + 4 * (1 - u * u))], m, ramp, 1.5)
    if bloom:
        # 주름 사이마다 수놓은 꽃 한 송이
        for i in range(1, n * 2, 2):
            u = i / n - 1
            cx, cy = a.ip(x + u * w * 0.97 + sway * 0.9, y + h + 4.6 * (1 - u * u) - 5)
            a.cv.dots([(cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)], bloom[0])
            a.cv.px(cx, cy, bloom[1])
    edge = [left[-1], *hem, right[0]]
    a.limb([(p[0], p[1] - 1.8) for p in edge], [0.8] * len(edge), [trim], clip=m)


def skirts(a: Big, x: float, y: float, h: float, k: float = 1, sway: float = 0) -> None:
    """겹겹의 비단 치마. 겹마다 길이가 고르면 떡시루처럼 보여 흰 겉치마를 길게 덮는다"""
    flounce(a, x, y, 42 * k, h, WINE, BRASS[2], 6, sway)
    flounce(a, x, y, 38 * k, h * 0.8, LILAC, PURPLE[4], 5, sway * 0.8, bloom=(PURPLE[4], BRASS[3]))
    flounce(a, x, y, 33 * k, h * 0.52, SNOW, ROSE[2], 4, sway * 0.6, bloom=(ROSE[2], RED[2]))


def bodice(a: Big, x: float, y: float, flow: float = 0) -> None:
    """옥색 저고리와 긴 붉은 고름. (x, y)는 목 아래"""
    m = slab(a, [(x - 13, y + 1), (x - 6, y - 4), (x + 8, y - 4), (x + 15, y + 2), (x + 13, y + 14), (x + 9, y + 20), (x - 8, y + 20), (x - 12, y + 14)], JADE, 9, True)
    a.limb([(x - 9, y), (x - 2, y + 7), (x + 3, y + 13)], [1.9] * 3, FUR, sep=TEAL[1], full=True, clip=m)
    a.limb([(x + 9, y), (x + 3, y + 7), (x - 3, y + 13)], [1.9] * 3, FUR, sep=TEAL[1], full=True, clip=m)
    for q in ([(x + 1, y + 13), (x - 4 + flow * 0.5, y + 24), (x - 5 + flow, y + 38)], [(x + 2, y + 13), (x + 5 + flow * 0.5, y + 22), (x + 4 + flow, y + 32)]):
        part(a, q, [1.5, 2.2, 2.6], RED[:3])
    part(a, [(x + 1, y + 13), (x + 7, y + 10.6), (x + 10, y + 13)], [1.4, 2.4, 1.4], RED[1:])
    blob(a, x + 1, y + 13, 2.4, 2.2, RED[1:])


FLEECE = [STEEL[3], STEEL[4], WHITE]


def collar(a: Big, x: float, y: float, w: float = 24) -> None:
    """눈처럼 흰 털깃. 아래로 늘어뜨리면 수염으로 보여 몽글몽글한 숄로 두른다"""
    puffs = [(x + u * w, y + 6 - 9 * u * u, 6.8 - abs(u) * 1.2) for u in np.linspace(-1, 1, 8)]
    base = np.zeros((a.h, a.w), bool)
    for px, py, r in puffs:
        cx, cy = a.at(px, py)
        base |= np.hypot(a.xx - cx, a.yy - cy) <= r + 0.6
    a.puff(base, FLEECE, 6, sep=INK, full=True, bias=0.1)
    # 가운데 뭉치가 맨 앞에 온다
    for px, py, r in sorted(puffs, key=lambda p: -abs(p[0] - x)):
        a.ell(px, py, r, r, FLEECE, sep=STEEL[3], full=True, bias=0.16)
        for dx, dy in ((-1.6, 2.4), (1.6, 3.2)):
            a.line([(px + dx, py + dy), (px + dx * 1.3, py + dy + 1.6)], STEEL[3])


def eye(a: Big, x: float, y: float, mood: str, s: int) -> None:
    """먹처럼 검은 눈. s는 왼쪽이 -1, 오른쪽이 1"""
    cx, cy = a.ip(x, y)
    if mood in ("smile", "tight", "shut"):
        for i in range(-5, 6):
            if mood != "tight":
                j = round((1 - (i / 5) ** 2) * 3) if mood == "shut" else 2 - round((1 - (i / 5) ** 2) * 4)
                a.cv.dots([(cx + i, cy + j), (cx + i, cy + j + 1)], INK)
        if mood == "tight":
            for k in (0, 1):
                a.cv.dots([(cx + s * (abs(j) - 2) + k, cy + j) for j in range(-4, 5)], INK)
        if mood in ("smile", "shut"):
            # 속눈썹
            y0 = cy + (3 if mood == "smile" else 0)
            a.cv.dots([(cx + s * 6, y0), (cx + s * 7, y0 - 1 if mood == "smile" else y0 + 1)], INK)
        return
    m = a.ell(x, y, 5.6, 7, [INK], rot=s * 8)
    a.ell(x + 0.6, y + 4, 3.4, 2, [PURPLE[0], PURPLE[1]], clip=m)
    a.cv.rect(cx - 3, cy - 4, 3, 3, WHITE).rect(cx + 1, cy + 1, 2, 2, IV[2])
    if mood in ("narrow", "sad"):
        cut = {"narrow": cy - 1.4 - s * (a.xx - cx) * 0.4, "sad": cy - 2 + s * (a.xx - cx) * 0.4}[mood]
        paint(a, m & (a.yy < cut), IV[3])
        paint(a, m & (a.yy >= cut) & (a.yy < cut + 1.4), INK)
        if mood == "narrow":
            a.cv.rect(cx - 2, cy + 1, 2, 2, WHITE)
    # 위로 말린 속눈썹
    a.cv.dots([(cx + s * 6, cy - 3), (cx + s * 7, cy - 4), (cx + s * 6, cy - 1), (cx + s * 7, cy - 2)], INK)


def lady_head(a: Big, x: float, y: float, mood: str, rot: float = 0, horns: str = "up") -> None:
    """흰 털이 보송한 둥근 얼굴. 입은 없다"""
    keep = a.ang, a.piv, a.off
    base = a.at(x, y)
    a.pose(rot + math.degrees(keep[0]), (0, 0), base)
    shape = {
        "up": ([(-6, -10), (-13, -20), (-23, -27), (-35, -29), (-46, -25)], [(7, -10), (14, -20), (25, -27), (38, -29), (49, -24)]),
        "flick": ([(-6, -10), (-15, -18), (-26, -22), (-38, -20), (-47, -13)], [(7, -10), (16, -18), (28, -22), (40, -19), (49, -11)]),
        "back": ([(-3, -11), (1, -22), (11, -29), (23, -31), (34, -29)], [(9, -9), (18, -16), (30, -18), (41, -14), (49, -6)]),
        "shock": ([(-6, -10), (-9, -21), (-18, -29), (-29, -27), (-33, -18)], [(7, -10), (18, -16), (24, -27), (34, -31), (44, -27)]),
        "limp": ([(-7, -9), (-18, -15), (-28, -11), (-34, 0), (-34, 12)], [(8, -9), (20, -15), (30, -9), (36, 2), (35, 14)]),
    }[horns]
    for q in shape:
        feather(a, q)
    # 뺨과 정수리의 털. 머리 위쪽 옆에는 고양이 귀로 보여 달지 않는다
    a.tufts([(p, q, r, 3.6) for s in (-1, 1) for p, q, r in (((s * 14, 1), (s * 18, 4), (s * 22, 5)), ((s * 12, 6), (s * 17, 10), (s * 20, 12)))], FUR, INK, 0.1)
    a.tufts([((-3, -10), (-6, -16), (-11, -18), 3.4), ((4, -10), (7, -16), (12, -18), 3.4), ((0, -10), (0, -18), (-2, -23), 3.6)], FUR, INK, 0.1)
    blob(a, 0, 0, 17.4, 14.4, FUR, bias=0.16)
    # 붉은 실로 맨 머리 매듭. 낮게 달면 점눈썹을 덮는다
    for s in (-1, 1):
        part(a, [(0, -15), (s * 5, -18), (s * 6, -13), (0, -15)], [1.1, 1.7, 1.5, 1], RED[1:])
    blob(a, 0, -15, 1.9, 1.8, RED[1:])
    # 연지
    for s in (-1, 1):
        a.ell(-2 + s * 12.6, 7.4, 2.8, 1.9, [ROSE[2]])
    for s in (-1, 1):
        eye(a, -2 + s * 7.6, 1.2, mood, s)
    if mood == "sad":
        a.limb([(-13, 7.6), (-13.6, 10.6)], [1, 1.8], [BLUE[3], BLUE[4]], sep=BLUE[2], full=True)
    # 이마의 점눈썹
    d = {"narrow": 1.2, "sad": -1.2, "tight": 1.2}.get(mood, 0)
    for s in (-1, 1):
        a.limb([(-2 + s * 5, -8 + d), (-2 + s * 8.4, -8 - d)], [1.1, 1.1], [DIRT[2]])
    a.ang, a.piv, a.off = keep


def silk_sleeve(a: Big, sh: Pt, el: Pt, wr: Pt, drop: Pt, far: bool = False, r: float = 6.6) -> None:
    """넓은 비단 소매. drop은 소매 입구가 늘어진 방향과 길이"""
    c = JADE_FAR if far else JADE
    ux, uy = wr[0] - sh[0], wr[1] - sh[1]
    n = math.hypot(ux, uy) or 1
    s = 1 if (-uy * drop[0] + ux * drop[1]) > 0 else -1
    nx, ny = -uy / n * s, ux / n * s
    low = shifted(wr, drop)
    m = a.shape([shifted(sh, (nx, ny), -r * 0.8), shifted(el, (nx, ny), -r * 0.62), wr, low, shifted(el, (nx * r * 0.9 + drop[0] * 0.5, ny * r * 0.9 + drop[1] * 0.5)), shifted(sh, (nx, ny), r)])
    a.puff(m, c, 8, sep=INK, full=True, bias=0.02)
    a.fold([shifted(el, (nx, ny), r * 0.1), shifted(shifted(el, (nx, ny), r * 0.5), drop, 0.4), shifted(low, (el[0] - wr[0], el[1] - wr[1]), 0.24)], m, c, 1.3)
    a.fold([shifted(sh, (nx, ny), r * 0.1), shifted(el, (nx, ny), r * 1.1)], m, c, 1.2)
    # 붉은 끝동과 흰 거들지
    a.limb([shifted(wr, drop, 0.03), shifted(wr, drop, 0.97)], [2.6, 2.6], RED[:3], sep=INK, full=True)
    e = (wr[0] - el[0], wr[1] - el[1])
    k = 1.6 / (math.hypot(*e) or 1)
    a.limb([shifted(shifted(wr, drop, 0.03), e, k), shifted(shifted(wr, drop, 0.97), e, k)], [1.4, 1.4], FUR[1:])


def veil(a: Big, b: float) -> None:
    """얼굴 앞으로 들어 올린 소매. 팔꿈치가 아래로 꺾이고 비단이 팔뚝 밑으로 불룩하게 늘어진다"""
    m = a.shape([(42, 51 + b), (54, 58 + b), (66, 61 + b), (76, 60 + b), (84, 66 + b), (85, 75 + b), (79, 82 + b), (69, 88 + b), (58, 89 + b), (48, 77 + b)])
    a.puff(m, JADE, 12, sep=INK, full=True, bias=0.02)
    # 팔꿈치에서 부챗살로 퍼지는 주름. 나란히 그으면 참외로 보인다
    for q in (
        [(80, 70 + b), (68, 69 + b), (54, 64 + b)],
        [(81, 73 + b), (68, 75 + b), (54, 76 + b)],
        [(80, 76 + b), (71, 81 + b), (62, 86 + b)],
    ):
        a.fold(q, m, JADE, 1.4)
    # 수놓은 꽃
    for x, y in ((55, 70 + b), (60, 81 + b), (74, 65 + b)):
        x0, y0 = a.ip(x, y)
        a.cv.dots([(x0 - 1, y0), (x0 + 1, y0), (x0, y0 - 1), (x0, y0 + 1)], WHITE)
        a.cv.px(x0, y0, BRASS[2])
    a.limb([(42, 52 + b), (48, 77 + b)], [2.6, 2.6], RED[:3], sep=INK, full=True)
    a.limb([(40.4, 52.4 + b), (46.4, 77.4 + b)], [1.4, 1.4], FUR[1:])


def hand(a: Big, x: float, y: float, fingers: Sequence[float], far: bool = False, r: float = 3.8) -> None:
    """흰 털 손. fingers는 손가락이 향하는 각도"""
    c = FUR[:3] if far else FUR
    for t in fingers:
        part(a, [(x, y), polar((x, y), t, r * 1.2), polar((x, y), t, r * 1.9)], [2, 1.9, 1.4], c)
    blob(a, x, y, r, r * 0.94, c, bias=0.08)


def needle(a: Big, tail_: Pt, deg: float, ln: float) -> None:
    """돗바늘. tail_은 바늘귀 쪽 끝"""
    q = polar(tail_, deg, ln)
    part(a, [tail_, polar(tail_, deg, ln * 0.5), q], [2.6, 1.9, 0.5], STEEL[1:])
    a.limb([tail_, polar(tail_, deg, ln * 0.9)], [0.6, 0.5], [WHITE])
    a.limb([polar(tail_, deg, 1), polar(tail_, deg, 6)], [1, 1], [INK])


def bow_knot(a: Big, x: float, y: float, k: float = 1) -> None:
    """붉은 실의 고 매듭"""
    for s in (-1, 1):
        part(a, [(x, y), (x + s * 4 * k, y - 3.4 * k), (x + s * 6 * k, y), (x + s * 3 * k, y + 1.6 * k), (x, y)], [0.8] * 5, RED[2:])
    blob(a, x, y, 1.5 * k, 1.4 * k, RED[1:])


def lady(name: str) -> Big:
    a = Big(KW, KH)
    piv = (64, 122)
    if name in ("idle", "breathe"):
        b = 0 if name == "idle" else 1
        s = b * 2
        mantle(a, (48, 60), [(48, 58), (36, 66), (24, 82), (18, 102), (24, 114), (38, 112), (50, 96)], None, True)
        mantle(a, (76, 60), [(74, 58), (90, 64 + b), (106 + s, 82), (115 + s, 104), (110 + s, 116), (94, 114), (78, 98)], (104 + s, 101, 6))
        skirts(a, 64, 78 + b, 40 - b)
        silk_sleeve(a, (50, 66 + b), (37, 76 + b), (22, 70 + b), (2, 21), True)
        bodice(a, 62, 62 + b, s)
        hand(a, 19, 71 + b, (150, 185, 225), True)
        # 손끝에서 늘어진 두 가닥
        thread(a, [(13, 68 + b), (9, 82), (13 - s, 97), (8, 111), (14, 120), (20, 117)])
        thread(a, [(15, 76 + b), (19, 90), (16 + s, 104), (22, 114), (28, 121), (34, 119)])
        collar(a, 60, 56 + b)
        lady_head(a, 56, 40 + b, "smile" if b else "soft", 0, "flick" if b else "up")
        # 소맷자락으로 입가를 가린다
        veil(a, b)
        hand(a, 40, 50 + b, (120, 155), r=3)
    elif name == "ready":
        # 두 손 사이의 실을 얼굴 앞에서 팽팽히 당긴다
        mantle(a, (52, 62), [(52, 60), (38, 70), (28, 86), (22, 104), (30, 115), (42, 112), (54, 98)], None, True)
        mantle(a, (80, 62), [(78, 60), (94, 66), (110, 84), (119, 105), (113, 116), (98, 114), (82, 99)], (107, 102, 6))
        skirts(a, 68, 80, 38, 1.03, 2)
        bodice(a, 66, 65, -3)
        collar(a, 65, 59)
        lady_head(a, 62, 43, "narrow", 4, "back")
        silk_sleeve(a, (54, 69), (36, 76), (24, 58), (9, 20), True)
        silk_sleeve(a, (80, 69), (98, 74), (108, 56), (-9, 21))
        hand(a, 21, 55, (60, 110, 200), True)
        hand(a, 111, 53, (30, 75, 130))
        for d in (0, 7):
            thread(a, [(23, 51 + d), (66, 53 + d), (109, 49 + d)])
        thread(a, [(17, 58), (13, 70), (18, 82), (13, 92)])
        thread(a, [(114, 57), (119, 68), (115, 78), (121, 87)])
    elif name == "strike":
        # 몸을 던지며 긴 바늘을 내지른다
        mantle(a, (74, 52), [(72, 52), (78, 34), (92, 20), (110, 15), (118, 27), (108, 44), (92, 58)], (105, 27, 5), True)
        mantle(a, (82, 62), [(80, 60), (96, 50), (114, 47), (124, 57), (121, 72), (106, 80), (90, 78)], (112, 60, 6))
        skirts(a, 78, 84, 35, 0.94, 5)
        a.pose(-10, (76, 84), (0, 0))
        bodice(a, 70, 66, 14)
        silk_sleeve(a, (80, 72), (94, 78), (102, 64), (9, 17))
        hand(a, 103, 61, (20, 70, 110))
        collar(a, 68, 60)
        lady_head(a, 64, 43, "narrow", 2, "back")
        a.pose()
        # 어깨에서 바늘까지 한 줄로 뻗는다
        silk_sleeve(a, (66, 74), (54, 80), (42, 82), (9, 19))
        needle(a, (52, 81), 186, 49)
        thread(a, [(51, 81), (62, 86), (64, 98), (46, 106), (28, 104), (24, 114), (42, 119)])
        hand(a, 38, 82, (110, 160, 240))
    elif name == "cast":
        # 날개와 두 팔을 활짝 벌려 실을 던진다
        mantle(a, (54, 62), [(54, 60), (42, 44), (26, 32), (11, 32), (6, 46), (9, 62), (18, 76), (14, 90), (26, 100), (46, 86)], (18, 44, 5), True)
        mantle(a, (76, 62), [(76, 60), (88, 44), (103, 32), (117, 32), (121, 46), (118, 62), (110, 76), (115, 91), (102, 101), (84, 88)], (108, 44, 6))
        skirts(a, 66, 80, 38, 1.04)
        silk_sleeve(a, (54, 68), (38, 68), (23, 58), (1, 22), True)
        silk_sleeve(a, (78, 68), (94, 68), (107, 56), (-1, 23))
        bodice(a, 65, 64, 0)
        collar(a, 64, 58)
        lady_head(a, 62, 42, "smile", 0, "up")
        hand(a, 20, 58, (120, 165, 210), True)
        hand(a, 110, 56, (10, 50, 90))
        thread(a, [(15, 60), (5, 72), (14, 84), (30, 80), (28, 94), (12, 104), (4, 116)])
        thread(a, [(113, 51), (122, 64), (112, 82), (92, 88), (96, 102), (112, 108), (122, 117)])
    elif name == "hurt":
        # 소매가 흘러 드러난 얼굴에는 입이 없다
        a.pose(5, piv, (0, 0))
        mantle(a, (50, 60), [(50, 58), (36, 56), (20, 64), (14, 80), (22, 92), (38, 90), (52, 80)], (24, 77, 5), True)
        mantle(a, (78, 60), [(76, 58), (90, 50), (106, 52), (112, 66), (106, 82), (92, 90), (80, 80)], (101, 66, 6))
        skirts(a, 64, 80, 38, 1, -4)
        bodice(a, 63, 64, -8)
        silk_sleeve(a, (50, 68), (34, 64), (24, 50), (-8, 19), True)
        silk_sleeve(a, (78, 68), (92, 62), (100, 46), (9, 18))
        collar(a, 63, 58)
        lady_head(a, 62, 42, "tight", 6, "shock")
        hand(a, 24, 46, (60, 100, 150), True)
        hand(a, 101, 42, (30, 80, 120))
        thread(a, [(23, 42), (12, 46), (16, 58), (6, 64), (12, 76), (8, 84)])
        thread(a, [(101, 38), (106, 28), (112, 34), (107, 46), (111, 56)])
        a.pose()
    else:
        # 제 실에 칭칭 감겨 주저앉았다
        mantle(a, (50, 82), [(50, 80), (34, 84), (18, 98), (10, 114), (22, 121), (40, 118), (54, 108)], None, True)
        mantle(a, (78, 82), [(76, 80), (94, 84), (110, 98), (119, 114), (108, 121), (90, 118), (76, 108)], None)
        skirts(a, 64, 98, 20, 1.18)
        bodice(a, 64, 83, 0)
        # 두 팔이 옆구리에 묶여 손만 까딱인다
        hand(a, 30, 106, (165, 195, 225), True, 4.4)
        hand(a, 98, 106, (15, -15, -45), r=4.4)
        silk_sleeve(a, (52, 88), (44, 96), (34, 98), (9, 13), True)
        silk_sleeve(a, (78, 88), (86, 96), (94, 98), (-9, 13))
        for q in (
            [(41, 93), (54, 99), (74, 97), (88, 91)],
            [(42, 102), (56, 95), (76, 102), (89, 101)],
            [(46, 108), (60, 104), (74, 108), (85, 106)],
        ):
            thread(a, q, 1)
        collar(a, 63, 77)
        lady_head(a, 60, 62, "sad", -7, "limp")
        # 머리에도 한 바퀴 감겼다
        thread(a, [(42, 54), (50, 50), (66, 49), (77, 57)], 1)
        thread(a, [(77, 57), (88, 66), (97, 58), (104, 70), (98, 78)])
        thread(a, [(42, 102), (26, 94), (16, 104), (8, 110), (6, 120), (16, 121)])
        thread(a, [(89, 101), (106, 95), (114, 106), (120, 114), (114, 121)])
        bow_knot(a, 65, 99, 1.5)
    plug(a, 14)
    a = finish(a, KFOOT)
    flourish(a, name)
    return a


def flourish(a: Big, name: str) -> None:
    """몸 밖의 움직임"""
    clear = ~a._alpha() & (a.xx > 0)
    if name == "ready":
        for x, y, t in ((21, 55, 140), (21, 55, 175), (111, 53, 5), (111, 53, 40)):
            a.line([polar((x, y), t, 10), polar((x, y), t, 14)], BRASS[3], clear)
    elif name == "strike":
        for y, x0, x1 in ((70, 6, 26), (76, 12, 24), (95, 6, 26), (101, 12, 24)):
            a.line([(x0, y), (x1, y - 1)], WHITE, clear)
    elif name == "cast":
        for x, y in ((5, 24), (122, 24), (62, 8)):
            star4(a.cv, x, y, RED[3], 1)
    elif name == "hurt":
        for x, y in ((12, 30), (122, 24), (24, 12)):
            star4(a.cv, x, y, BRASS[3], 2)


KING_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "tangled")


# ================================================================ 노리개
def charm() -> Cv:
    """동그란 고를 네 갈래로 낸 붉은 실 매듭. 24x24. 고리 하나에 두 끝이면 가슴에 다는 리본, 세 갈래면 사람으로 보인다"""
    a = Big(24, 24)
    x, y = 11.5, 8.6
    # 물결치며 늘어진 두 끝
    part(a, [(x, y + 2), (x - 2, 16), (x - 1, 18.6), (x - 3.6, 21.6)], [1.1] * 4, RED[1:3])
    part(a, [(x, y + 2), (x + 2, 16), (x + 1.4, 18.6), (x + 4, 21.6)], [1.1] * 4, RED[2:])
    for deg, ramp in ((-38, RED[1:3]), (218, RED[1:3]), (38, RED[2:]), (142, RED[2:])):
        c = polar((x, y), deg, 5.4)
        part(a, [polar(c, deg + 180 + t, 2.9) for t in np.linspace(0, 360, 13)], [1.1] * 13, ramp, 0.1)
    m = blob(a, x, y, 2.8, 2.8, RED[2:], bias=0.2)
    for k in (-2, 1):
        a.line([(x - 3, y + k + 2), (x + 3, y + k - 1)], RED[1], m)
    return a.outline().cv


# ================================================================ 저장
def inspect(name: str, cv: Cv, low: tuple[int, int]) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert low[0] <= y <= low[1], f"{name}: 아래 끝 y={y}, 기대 {low}"


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    lord = [lady(n).cv for n in KING_COLS]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet([lord], KW, KH), charm().im
    # 검사에 걸린 칸도 눈으로 보아야 하므로 미리보기를 먼저 뽑는다
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        lo, hi = AIR.get(n, (0, 0))
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, (FOOT - hi, FOOT - lo))
    for n, cv in zip(KING_COLS, lord):
        inspect(f"silklady {n}", cv, (KFOOT, KFOOT))
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(lord[0].im)[:, :, 3])[0].min())
    save(small, "mobs_silkhouse.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_silklady.png", {
        "fw": KW, "fh": KH, "ox": 62, "oy": KFOOT + 1, "tall": KFOOT + 1 - top, "rows": [{c: i for i, c in enumerate(KING_COLS)}],
    })


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """4배와 1배 그림, 검은 윤곽, 노리개를 밝은 바탕과 어두운 바탕에 모은다"""
    light, dark = "#606c3c", "#30281f"
    page = Image.new("RGBA", (KW * 16, 192 * 4 + KH * 8 + 150), rgba(dark))

    def put(im: Image.Image, x: int, y: int, k: int, bg: str, on: Image.Image = page) -> None:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        on.paste(cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST), (x, y))

    def black(im: Image.Image) -> Image.Image:
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.paste(Image.new("RGBA", im.size, rgba(INK)), (0, 0), im.getchannel("A"))
        return out

    def king_at(i: int) -> Image.Image:
        return big.crop((i * KW, 0, (i + 1) * KW, KH))

    put(small, 0, 0, 4, light)
    put(small, 970, 0, 4, dark)
    for i, (k, bg) in enumerate(((3, light), (3, dark), (1, light))):
        put(icon, 1950, i * 90, k, bg)
    y = 768
    for i in range(len(KING_COLS)):
        put(king_at(i), i % 4 * KW * 4, y + i // 4 * KH * 4, 4, light if (i + i // 4) % 2 == 0 else dark)
    put(icon, 3 * KW * 4 + 120, y + KH * 4 + 110, 12, light)
    y += KH * 8 + 10
    put(big, 0, y, 1, light)
    put(small.crop((0, 0, 240, 96)), 910, y, 1, light)
    put(small.crop((0, 96, 240, 192)), 1160, y, 1, dark)
    for n in range(4):
        put(black(small).crop((0, n * FH, 144, (n + 1) * FH)), 1420 + n % 2 * 150, y + n // 2 * 50, 1, light)
    put(black(big).crop((0, 0, KW * 2, KH)), 1730, y, 1, light)
    to.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(to / "all.png")
    for file, im, k in (("mobs.png", small, 6), ("king.png", big.crop((0, 0, KW * 4, KH)), 4), ("king2.png", big.crop((KW * 4, 0, KW * 7, KH)), 4)):
        one = Image.new("RGBA", (im.width * k, im.height * k))
        put(im, 0, 0, k, dark if file != "mobs.png" else light, one)
        one.convert("RGB").save(to / file)


if __name__ == "__main__":
    main()
