"""곁 사냥터 "벌집 언덕": 일벌, 호박벌, 말벌, 벌애벌레와 왕 여왕벌, 노리개 꿀단지.

실행: python3 tools/art/den_beehill.py [--preview 폴더]
결과: public/assets/mobs_beehill.png/json(48x48, 다섯 칸씩 네 줄), boss_beequeen.png/json(112x112, 6칸)
칸: 몹은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 왕은 QUEEN_COLS. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import GROUND, Big, polar
from mob_kit import WHITE, Art, Pt, Ramp, along, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
BRASS, FIRE, FOX, HAIR, STEEL, LACQ = P["brass"], P["fire"], P["fox"], P["hair"], P["steel"], P["lacquer"]
RED, ROSE, IV, DIRT, PAPER, BLUE, SKIN = P["red"], P["rose"], P["ivory"], P["dirt"], P["paper"], P["blue"], P["skin"]
GOLD = [FOX[1], FOX[2], FIRE[3], BRASS[3]]  # 벌의 노란 털
SOOT = [INK, HAIR[0], HAIR[1], HAIR[2]]  # 검은 줄과 더듬이
WAX = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
HONEY = [FIRE[2], FIRE[3], FIRE[4]]
FW = FH = 48


# ---------------------------------------------------------------- 함께 쓰는 붓
def wing(a: Art, root: Pt, tip: Pt, r: float, far: bool = False, end: float = 0.75) -> None:
    """얇은 날개. 뿌리는 좁고 끝이 둥글다. 맥 두 줄만 긋는다"""
    dx, dy = tip[0] - root[0], tip[1] - root[1]
    mid = (root[0] + dx * 0.6, root[1] + dy * 0.6)
    c = [STEEL[2], STEEL[3]] if far else [STEEL[3], STEEL[4], WHITE]
    m = a.limb([root, mid, tip], [0.8, r, r * end], c, sep=INK, full=True)
    n = math.hypot(dx, dy)
    vx, vy = -dy / n * r * 0.45, dx / n * r * 0.45
    vein = STEEL[1] if far else STEEL[2]
    a.line([root, (root[0] + dx * 0.55 + vx, root[1] + dy * 0.55 + vy), (root[0] + dx * 0.86 + vx, root[1] + dy * 0.86 + vy)], vein, m)
    if r > 3:
        a.line([(root[0] + dx * 0.4, root[1] + dy * 0.4), (root[0] + dx * 0.8 - vx, root[1] + dy * 0.8 - vy)], vein, m)


def belly(a: Art, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, dark: Ramp, bands: Sequence[tuple[float, float]], sep: str = INK) -> np.ndarray:
    """줄무늬 배. bands는 길이 방향 0~1에서 검은 띠의 (시작, 끝)"""
    m = a.limb(pts, rr, ramp, sep=sep, full=True)
    _, t = along(a, pts, rr)
    for t0, t1 in bands:
        on = m & (t >= t0) & (t < t1)
        px = np.array(a.cv.im)
        for c, d in zip(ramp, dark, strict=True):
            paint(a, on & (px == rgba(c)).all(-1), d)
    return m


def sting(a: Art, root: Pt, tip: Pt, w: float = 1.6) -> None:
    a.limb([root, tip], [w, 0.5], [STEEL[1], STEEL[3], WHITE], sep=INK, full=True)


def feeler(a: Art, pts: Sequence[Pt], knob: float = 1.5) -> None:
    """끝이 둥근 더듬이"""
    a.limb(pts, [0.7] * len(pts), [HAIR[1]])
    a.ell(*pts[-1], knob, knob, [HAIR[0], HAIR[2]], sep=INK, full=True)


def leg(a: Art, pts: Sequence[Pt]) -> None:
    a.limb(pts, [0.9] * (len(pts) - 1) + [1.2], [HAIR[1], HAIR[2]], sep=INK, full=True)


def fuzz(
    a: Art, x: float, y: float, rx: float, ry: float, ramp: Ramp, n: int, depth: float = 0.1, ph: float = 0, sep: str | None = INK, bias: float = 0
) -> np.ndarray:
    """가장자리가 털처럼 삐죽한 둥근 덩어리"""
    x0, y0 = a.at(x, y)
    u, v = (a.xx - x0) / rx, (a.yy - y0) / ry
    k = np.hypot(u, v)
    saw = (np.arctan2(v, u) / (2 * math.pi) * n + ph) % 1.0
    m = k <= 1 + depth * (1 - 2 * saw)
    a._sep(m, sep, True)
    kk = np.minimum(k, 1)
    lum = u * -0.507 + v * -0.683 + np.sqrt(1 - kk**2) * 0.478
    # 털결. 같은 자리에 같은 무늬가 나오도록 좌표에서 뽑는다
    tuft = ((a.xx * 2 + a.yy * 3) % 7 < 2) & (a.yy % 2 == 0)
    a._put(m, a._tidy(m, a._tone(lum - tuft * 0.16, len(ramp), bias)), ramp)
    return m


def finish(a: Art) -> None:
    """외곽선을 두르고, 둥근 덩어리의 맨 끝에 한 점만 솟은 혹을 깎는다. 침처럼 가는 끝은 그대로 둔다"""
    a.outline()
    px = np.pad(np.array(a.cv.im), ((2, 2), (2, 2), (0, 0)))
    ink, on = (px == rgba(INK)).all(-1), px[:, :, 3] > 0
    for y, x in np.argwhere(ink):
        near = [(dy, dx) for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)) if on[y + dy, x + dx]]
        if len(near) != 1:
            continue
        dy, dx = near[0]
        qy, qx = y + dy, x + dx
        ry, rx = qy + dy, qx + dx
        if ink[qy, qx] or not (ink[qy + dx, qx + dy] and ink[qy - dx, qx - dy]):
            continue
        if on[ry + dx, rx + dy] and on[ry - dx, rx - dy] and not (ink[ry + dx, rx + dy] or ink[ry - dx, rx - dy]):
            a.cv.im.putpixel((int(x) - 2, int(y) - 2), (0, 0, 0, 0))
            a.cv.im.putpixel((int(qx) - 2, int(qy) - 2), rgba(INK))


def drop(a: Art, x: int, y: int, big: bool = False) -> None:
    """튀는 꿀방울"""
    rows = [".kk.", "kFYk", "kyFk", ".kk."] if big else [".k.", "kYk", ".k."]
    a.cv.grid(x, y, rows, {"k": INK, "Y": FIRE[4], "F": FIRE[3], "y": FIRE[2]})


# ---------------------------------------------------------------- 일벌
BEE = [
    "...............",
    "..kkk.....kkkk.",
    ".kwwkk...kwwkkk",
    ".kwwkk...kwwkkk",
    ".kkkkk...kkkkkk",
    ".kkkkk...kkkkkk",
    ".kkkbk...kkkkbk",
    "..kkk.....kkkk.",
    ".rr..........rr",
    ".r..k....k...r.",
    ".....kkkk......",
    "...............",
]
BEE_GRIT = [
    ".kk.........kk.",
    "..kkk.....kkk..",
    "...kkk...kkk...",
    ".kkkkk...kkkkk.",
    ".kwwkk...kwwkkk",
    ".kwwkk...kwwkkk",
    ".kkkkk...kkkkkk",
    ".kkkbk...kkkkbk",
    "..kkk.....kkkk.",
    ".rr..........rr",
    ".r..kkkkkkk..r.",
    "....kwkwkwk....",
    "....kkkkkkk....",
]
BEE_HURT = [
    "...............",
    "...............",
    ".kk.........kk.",
    "...kk.....kk...",
    ".....k...k.....",
    "...kk.....kk...",
    ".kk.........kk.",
    "...............",
    ".rr..kkkkk...rr",
    ".r..kmmmmmk..r.",
    "....kmtttmk....",
    ".....kkkkk.....",
]
FACE_C = {"k": INK, "w": WHITE, "b": FOX[1], "r": ROSE[2], "m": RED[0], "t": ROSE[1]}


def crock(a: Art, x: float, y: float, rot: float = 0) -> None:
    """등에 진 꿀단지. x, y는 단지 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    a.ell(0, 1, 7.4, 6.8, LACQ[1:], sep=INK, full=True)
    a.limb([(-3.6, 7), (3.6, 7)], [1, 1], LACQ[1:3])
    # 새끼줄 테
    a.line([(-6.6, 3), (0, 4.6), (6.6, 3)], DIRT[1])
    a.line([(-6.6, 2), (0, 3.6), (6.6, 2)], DIRT[5])
    a.limb([(-5, -5.4), (5, -5.4)], [1.6, 1.6], LACQ[1:], sep=INK, full=True)
    # 넘친 꿀
    a.limb([(-4.4, -7), (4.4, -7)], [1.4, 1.4], HONEY, sep=INK, full=True)
    a.limb([(-3, -6), (-3, -2)], [1.3, 1.1], HONEY)
    a.limb([(1.4, -6), (1.4, -4)], [1.1, 0.9], HONEY)
    a.ang, a.piv, a.off = keep


def bee_head(a: Art, x: float, y: float, rows: Sequence[str], sway: float = 0) -> None:
    for x0, bx, ex, ey in ((-3, -5, -9, -10), (4, 5, 1, -12.4)):
        feeler(a, [(x + x0, y - 7), (x + bx + sway * 0.5, y - 11), (x + ex + sway, y + ey)])
    a.ell(x, y, 8.6, 7.8, GOLD, sep=INK, full=True, bias=0.12)
    # 흰 머릿수건. 매듭은 뒤에 있다
    a.limb([(x + 7, y - 4), (x + 11, y - 6 + sway * 0.2)], [1.4, 1.9], [*IV[2:], WHITE], sep=INK, full=True)
    a.limb([(x + 7, y - 3.4), (x + 11, y - 2)], [1.3, 1.6], IV[1:3], sep=INK, full=True)
    m = a.limb([(x - 7, y - 4.4), (x, y - 6.6), (x + 7.4, y - 4)], [1.8, 2.2, 1.9], [*IV[1:], WHITE], sep=INK, full=True, bias=0.3)
    a.line([(x - 4, y - 4), (x + 1, y - 5), (x + 6, y - 3)], IV[1], m)
    face(a, x - 0.6, y + 1.6, rows, FACE_C)


BEE_BANDS = ((0.24, 0.42), (0.58, 0.76), (0.9, 1.01))


def strap(a: Art, pts: Sequence[Pt]) -> None:
    a.limb(pts, [0.8] * len(pts), [DIRT[4], DIRT[5]], sep=INK, full=True)


def bee(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        b = f
        wing(a, (28, 14 + b), (42, 6 + b * 5), 3.6, True)
        wing(a, (27, 14 + b), (31, 5 + b * 2), 4)
        sting(a, (33, 34.6 + b), (41, 36.4 + b), 1.8)
        crock(a, 35, 18 + b)
        belly(a, [(18, 26 + b), (23, 31 + b), (33, 34 + b)], [5, 6, 2.4], GOLD, SOOT, BEE_BANDS)
        leg(a, [(18, 32 + b), (15.4, 36 + b), (12, 36 + b)])
        strap(a, [(28, 20 + b), (24, 26 + b), (19, 29 + b)])
        bee_head(a, 15, 17 + b, BEE)
        leg(a, [(20, 28 + b), (14, 31 + b), (9, 29 + b)])
    elif f == 2:
        # 꽁무니를 치켜들고 침을 겨눈다
        wing(a, (30, 14), (43, 11), 3.4, True)
        wing(a, (28, 14), (37, 5), 4)
        crock(a, 35, 18, 12)
        sting(a, (39, 31), (43.4, 25), 1.8)
        belly(a, [(19, 28), (27, 33), (38, 32)], [5, 5.8, 2.6], GOLD, SOOT, BEE_BANDS)
        leg(a, [(22, 33), (18, 37), (14, 36.4)])
        strap(a, [(29, 21), (25, 27), (21, 31)])
        bee_head(a, 14, 20, BEE_GRIT, 5)
        leg(a, [(20, 31), (14, 33), (8, 31)])
    elif f == 3:
        wing(a, (34, 14), (42, 5), 3.8, True)
        wing(a, (32, 13), (33, 4.4), 3.6)
        crock(a, 38, 21, 14)
        sting(a, (11, 30), (2, 28), 2.2)
        belly(a, [(28, 24), (21, 31), (12, 30)], [5, 6, 3], GOLD, SOOT, BEE_BANDS)
        leg(a, [(26, 33), (30, 37), (34, 36)])
        bee_head(a, 23, 16, BEE_GRIT, 4)
        leg(a, [(28, 27), (33, 31.6), (38, 31)])
    else:
        wing(a, (30, 18), (42.6, 28), 3.2, True)
        wing(a, (30, 14), (39, 7), 3.6)
        sting(a, (34, 34.4), (40, 36), 1.8)
        crock(a, 36, 20, 34)
        belly(a, [(21, 26), (26, 32), (34, 34)], [5, 5.8, 2.4], GOLD, SOOT, BEE_BANDS)
        leg(a, [(22, 33), (17, 36.4), (12, 34)])
        leg(a, [(20, 28), (13, 30), (8, 27)])
        bee_head(a, 20, 17, BEE_HURT, -4)
    finish(a)
    if f == 2:
        drop(a, 44, 19)
    if f == 4:
        drop(a, 42, 11, True)
        drop(a, 4, 12)
        drop(a, 7, 32)
    a.cv = a.cv.shift(0, -1)
    return a


# ---------------------------------------------------------------- 호박벌
AMBER = [FOX[1], FOX[2], FIRE[3], BRASS[3]]
BROWN = [DIRT[0], DIRT[0], DIRT[1], DIRT[2]]
IRON = [HAIR[0], STEEL[0], STEEL[1], STEEL[2]]

# 굵은 흰 눈썹과 콧수염이 과묵한 문지기 같다
BUMBLE = [
    ".vvvv.....vvvvv.",
    "vvvvvv...vvvvvvv",
    "vv..vv...vv...vv",
    "..kkkk...kkkkk..",
    ".kwwkk...kwwkkk.",
    ".kwwkk...kwwkkk.",
    ".kkkkk...kkkkkk.",
    "..kkk.....kkkk..",
    "......kkk.......",
    "...vvvvkvvvvv...",
    ".vvvvvvvvvvvvvv.",
    "vvv..kkkkkk..vvv",
    "v..............v",
]
BUMBLE_ANGRY = [
    "vv...........vv.",
    "vvvvv.....vvvvv.",
    "..vvvv...vvvv...",
    ".kkkkk...kkkkkk.",
    ".kwwkk...kwwkkk.",
    ".kwwkk...kwwkkk.",
    ".kkkkk...kkkkkk.",
    "..kkk.....kkkk..",
    "......kkk.......",
    "...vvvvkvvvvv...",
    ".vvkkkkkkkkkkvv.",
    "vv.kwwkwwkwwk.vv",
    "v..kkkkkkkkkk..v",
]
BUMBLE_HURT = [
    "................",
    "www.........www.",
    "kkwww.....wwwkk.",
    "..kkww...wwkk...",
    ".wwwkk...kkwww..",
    "wwkkk.....kkkww.",
    "kk...........kk.",
    "......kkk.......",
    "...vvvvkvvvvv...",
    ".vvvvvvvvvvvvvv.",
    "vv...kmmmmk...vv",
    ".....kttttk.....",
    "......kkkk......",
]
BUMBLE_C = {"k": INK, "w": WHITE, "v": PAPER[3], "m": RED[0], "t": ROSE[1]}


def lid(a: Art, x: float, y: float, rx: float, ry: float, rot: float = 0, turn: float = -0.3) -> None:
    """무쇠 솥뚜껑. turn은 꼭지가 가운데에서 비낀 만큼(폭의 비율)"""
    m = a.ell(x, y, rx, ry, IRON, rot, sep=INK, full=True)
    # 테두리 안쪽의 둥근 홈
    a.ell(x + rx * turn * 0.4, y, rx * 0.7, ry * 0.76, [STEEL[0], STEEL[1], STEEL[2]], rot, sep=HAIR[0], full=True, clip=m, bias=0.1)
    t = math.radians(rot)
    kx, ky = x + rx * turn * math.cos(t), y + rx * turn * math.sin(t)
    a.ell(kx, ky, 2.5, 2.8, [STEEL[1], STEEL[3], STEEL[4]], rot, sep=INK, full=True)


def bumble_body(a: Art, x: float, y: float, sx: float = 1, sy: float = 1) -> None:
    """뒤에서부터 흰 꽁무니, 갈색 띠와 노란 띠, 목둘레의 노란 털"""
    coat = [DIRT[0], DIRT[0], DIRT[1], DIRT[2]]
    fuzz(a, x + 6 * sx, y + 3 * sy, 10.4 * sx, 10.4 * sy, [IV[1], IV[2], IV[3], WHITE], 22, 0.06, bias=0.3)
    fuzz(a, x + 2.4 * sx, y + 2.4 * sy, 11 * sx, 11.6 * sy, coat, 24, 0.06, 0.3, DIRT[0])
    fuzz(a, x - 1.4 * sx, y + 1 * sy, 11.4 * sx, 12.4 * sy, AMBER, 24, 0.06, 0.6, DIRT[0], 0.42)
    fuzz(a, x - 5.6 * sx, y + 0.4 * sy, 10.6 * sx, 12 * sy, coat, 24, 0.06, 0.3, DIRT[0])
    fuzz(a, x - 7.6 * sx, y - 1 * sy, 10 * sx, 10.4 * sy, AMBER, 20, 0.09, 0.1, DIRT[0], 0.42)


def bumble_head(a: Art, x: float, y: float, rows: Sequence[str], sway: float = 0) -> None:
    for x0, bx, ex, ey in ((-3, -5, -8, -10), (4, 6, 4, -12.4)):
        feeler(a, [(x + x0, y - 6), (x + bx + sway * 0.5, y - 9), (x + ex + sway, y + ey)], 1.6)
    fuzz(a, x, y, 9.6, 8.6, [DIRT[0], DIRT[1], DIRT[2], DIRT[3]], 20, 0.08, 0.2, bias=0.1)
    face(a, x - 0.6, y + 1.2, rows, BUMBLE_C)


def mitt(a: Art, pts: Sequence[Pt], far: bool = False) -> None:
    a.limb(pts, [2.1] * (len(pts) - 1) + [2.6], BROWN[1:] if far else [DIRT[0], DIRT[1], DIRT[2]], sep=INK, full=True)


def bumble(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        b = f
        wing(a, (33, 13 + b), (42.6, 9 + b * 4), 3, True)
        wing(a, (31, 12 + b), (36, 4.4 + b * 2), 3.4)
        mitt(a, [(34, 32 + b), (35, 34 + b)], True)
        bumble_body(a, 29, 22 + b)
        mitt(a, [(25, 33 + b), (24, 34.4 + b)])
        bumble_head(a, 23, 15 + b, BUMBLE)
        lid(a, 9, 25 + b, 7, 11.4)
        mitt(a, [(27, 29 + b), (21, 30.4 + b), (15.4, 28 + b)])
    elif f == 2:
        wing(a, (36, 16), (44, 14), 2.8, True)
        wing(a, (35, 15), (41.6, 7), 3.4)
        mitt(a, [(38, 32), (40, 34)], True)
        bumble_body(a, 30, 24, 0.96, 0.94)
        mitt(a, [(30, 34), (31, 34.4)])
        bumble_head(a, 25, 19, BUMBLE_ANGRY, 4)
        lid(a, 13, 27, 7.6, 10.4)
        mitt(a, [(30, 30), (25, 31.6), (20, 30)])
    elif f == 3:
        wing(a, (34, 13), (43.6, 15), 2.8, True)
        wing(a, (33, 12), (42, 6), 3.4)
        mitt(a, [(36, 29), (41, 32)], True)
        bumble_body(a, 29, 21, 1, 0.94)
        mitt(a, [(30, 31), (35, 34)])
        bumble_head(a, 23, 15, BUMBLE_ANGRY, 5)
        lid(a, 6.6, 23, 5.6, 14, 6, -0.4)
        mitt(a, [(27, 28), (19, 30), (11, 28)])
    else:
        # 솥뚜껑이 튕겨 와 제 머리에 얹혔다
        wing(a, (36, 17), (43, 21), 2.8, True)
        wing(a, (36, 16), (43, 14), 3)
        mitt(a, [(35, 34), (38, 34.4)], True)
        bumble_body(a, 29, 25, 0.98, 0.88)
        mitt(a, [(25, 34), (21, 34.4)])
        bumble_head(a, 23, 20, BUMBLE_HURT)
        mitt(a, [(18, 29), (12, 29), (8, 25)])
        mitt(a, [(33, 28), (38, 29), (41, 26)])
        a.ell(26, 4.4, 2.5, 2.4, [STEEL[1], STEEL[3], STEEL[4]], sep=INK, full=True)
        a.ell(24.6, 13, 12, 6.6, IRON, 8, sep=INK, full=True, clip=a.yy < 13 + (a.xx - 24.6) * 0.14)
        a.limb([(10.6, 11.6), (24.4, 14), (38, 15.4)], [1.2, 1.3, 1.2], [STEEL[0], STEEL[1], STEEL[2]], sep=INK, full=True)
    finish(a)
    if f == 3:
        for p in ([(1, 5), (3, 7)], [(1, 40), (3, 38)]):
            a.cv.line(p, FIRE[4])
    return a


# ---------------------------------------------------------------- 말벌
HORNET = [FIRE[0], FIRE[1], FIRE[2], FIRE[3]]
RAG = [RED[0], RED[1], RED[2], RED[3]]

WASP = [
    "...yyyyyyyyy...",
    ".yyyyyoyyyyyyo.",
    "kkkyyyoyyykkkoo",
    "kRrkkyyyykkRrrk",
    "kRwrrkyykrrwrrk",
    "krrrrkyykrrrrrk",
    ".krrkyyyykrrrk.",
    ".okkyyyyyykkko.",
    "..oyykyykyyoo..",
    "..kkkyyyykkko..",
    ".kbbkkyykkbbk..",
    ".kbk.kkkk.kbbk.",
    "..kbk....kbbk..",
    "...kk....kkk...",
]
WASP_BITE = WASP[:9] + [
    ".kkkyyyyyykkk..",
    "kbbkkkkkkkkbbk.",
    "kbk.kmmmmk.kbbk",
    "kbk..kkkk...kbk",
    ".k...........k.",
]
WASP_HURT = [
    "...yyyyyyyyy...",
    ".yyyyyoyyyyyyo.",
    "yyyyyyoyyyyyyoo",
    "ykkyyyyyyyykkyo",
    "yyykkyyyykkyyyo",
    "yyyyykyykyyyyyo",
    ".yykkyyyykkyyo.",
    ".kkyyyyyyyykko.",
    "..oyyyyyyyyoo..",
    "..kkkkkkkkkko..",
    ".kbkkmmmmkkbk..",
    "kbk.kttttk.kbk.",
    "kk...kkkk...kk.",
]
WASP_C = {"y": FIRE[3], "o": FIRE[2], "k": INK, "r": RED[1], "R": RED[2], "w": WHITE, "b": FIRE[1], "m": RED[0], "t": ROSE[1]}
WASP_BANDS = ((0.12, 0.24), (0.38, 0.5), (0.64, 0.76), (0.88, 1.01))


def wasp_head(a: Art, x: float, y: float, rows: Sequence[str], sway: float = 0) -> None:
    # 머리카락으로 보이지 않게 다리와 같은 주홍으로 가늘게 꺾는다
    for x0, bx, ex, ey in ((-3, -6, -13, -6.6), (3, 5, 12, -8.4)):
        a.limb([(x + x0, y - 5), (x + bx + sway * 0.4, y - 10), (x + ex + sway, y + ey)], [0.7, 0.8, 0.5], [FIRE[1], FIRE[2]], sep=INK, full=True)
    face(a, x, y, rows, WASP_C, rim=14)


def scarf(a: Art, x: float, y: float, tails: Sequence[Sequence[Pt]]) -> None:
    """해진 붉은 목도리"""
    for t in tails:
        a.limb(t, [1.6, 2.2, 0.6], RAG, sep=INK, full=True)
    a.limb([(x - 4, y), (x, y + 1.4), (x + 4.4, y)], [1.8, 2.0, 1.8], RAG, sep=INK, full=True)


def claw(a: Art, pts: Sequence[Pt], far: bool = False) -> None:
    """끝이 뾰족한 팔"""
    n = len(pts)
    a.limb(pts, [1.5] * (n - 1) + [0.5], [HAIR[0], HAIR[1]] if far else [FIRE[0], FIRE[1], FIRE[2]], sep=INK, full=True)


def wasp(f: int) -> Art:
    a = Art(48, 48)
    if f in (0, 1):
        b = f
        wing(a, (26, 17 + b), (45, 13 + b * 5), 2.6, True, 0.6)
        wing(a, (25, 16 + b), (42, 4 + b * 4), 3, end=0.6)
        sting(a, (24, 34 + b * 0.6), (17, 35 + b * 0.6), 1.8)
        belly(a, [(29, 24 + b), (34, 28 + b), (32, 33 + b), (24, 34 + b * 0.6)], [1, 4.4, 4, 1.6], HORNET, SOOT, WASP_BANDS)
        claw(a, [(25, 23 + b), (28, 29 + b), (24, 31 + b)], True)
        a.ell(24, 20 + b, 4.6, 5, HORNET, 30, sep=INK, full=True)
        claw(a, [(20, 21 + b), (13, 25 + b), (8, 21 + b)], True)
        scarf(a, 21, 16 + b, [[(25, 16 + b), (30, 18 + b), (35, 21 - b)], [(25, 17 + b), (29, 21 + b), (32, 25 - b)]])
        wasp_head(a, 16, 12 + b, WASP)
        claw(a, [(23, 22 + b), (18, 28 + b), (12, 26 + b)])
    elif f == 2:
        wing(a, (30, 14), (45, 5), 2.6, True, 0.6)
        wing(a, (29, 13), (36, 4), 2.8, end=0.6)
        sting(a, (30, 34), (23, 32), 2)
        belly(a, [(32, 23), (39, 25), (39, 32), (31, 34)], [1, 4.6, 4.2, 1.8], HORNET, SOOT, WASP_BANDS)
        a.ell(27, 19, 4.6, 5, HORNET, 40, sep=INK, full=True)
        claw(a, [(23, 21), (13, 21), (8, 14)], True)
        scarf(a, 24, 16, [[(28, 15), (34, 16), (40, 14)], [(28, 17), (33, 20), (38, 19)]])
        wasp_head(a, 20, 13, WASP_BITE, -4)
        claw(a, [(26, 22), (19, 26), (13, 22)])
        claw(a, [(29, 23), (28, 29), (23, 29)])
    elif f == 3:
        wing(a, (35, 14), (43.6, 15), 2.4, True, 0.6)
        wing(a, (35, 12), (43, 4), 2.8, end=0.6)
        sting(a, (10, 32), (3, 37), 2)
        belly(a, [(27, 20), (21, 23), (15, 28), (9, 33)], [1, 4.4, 4.2, 2], HORNET, SOOT, WASP_BANDS)
        claw(a, [(31, 21), (28, 29), (32, 33)], True)
        a.ell(31, 17, 4.8, 4.6, HORNET, -20, sep=INK, full=True)
        scarf(a, 32, 13, [[(36, 13), (41, 17), (45, 22)], [(36, 15), (39, 20), (41, 26)]])
        wasp_head(a, 26, 12, WASP_BITE, -2)
        claw(a, [(34, 20), (36, 27), (40, 29)])
    else:
        wing(a, (32, 18), (44, 25), 2.4, True, 0.6)
        wing(a, (32, 16), (45, 15), 2.8, end=0.6)
        sting(a, (34, 34), (40, 35.4), 1.8)
        belly(a, [(29, 23), (24, 28), (27, 33), (34, 34)], [1, 4.2, 4, 1.6], HORNET, SOOT, WASP_BANDS)
        a.ell(29, 19, 4.6, 5, HORNET, -20, sep=INK, full=True)
        claw(a, [(26, 21), (17, 22), (12, 18)], True)
        scarf(a, 27, 16, [[(31, 15), (36, 11), (41, 10)], [(31, 16), (37, 15), (42, 16)]])
        wasp_head(a, 23, 12, WASP_HURT, -3)
        claw(a, [(29, 22), (20, 27), (13, 26)])
    finish(a)
    if f == 3:
        for p in ([(9, 40), (6, 43)], [(1, 31), (1, 34)]):
            a.cv.line(p, WHITE)
    return a


# ---------------------------------------------------------------- 벌애벌레
MILK = [PAPER[1], PAPER[3], P["glow"][0], IV[3]]
CAP = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]

GRUB = [
    "k....k...k....k",
    ".k..k.....k..k.",
    "..kk.......kk..",
    "...............",
    ".rr..........rr",
    "..rr..kkk...rr.",
    "......kmk......",
    ".......k.......",
]
GRUB_WAKE = [
    "...............",
    ".kkkkk...kkkkkk",
    "..kwkk....kwkk.",
    "...kk......kk..",
    ".rr..........rr",
    ".rr..kk.kk..rr.",
    "....k..k..k....",
    "...............",
]
GRUB_SPIT = [
    "...............",
    "...............",
    ".kk.......kkk..",
    "...kk...kk.....",
    ".kk.......kkk..",
    ".kkkkk.......rr",
    "kmmmmmk......rr",
    "kmttttk........",
    ".kkkkk.........",
]
GRUB_HURT = [
    ".kkk.......kkk.",
    "kwwwk.....kwwwk",
    "kwkwk.....kwkwk",
    "kwwwk.....kwwwk",
    ".kkk.......kkk.",
    ".rr..kkkkk...rr",
    ".rr.kmmmmmk.rr.",
    "....kmtttmk....",
    ".....kkkkk.....",
]


def hexa(x: float, y: float, r: float, squash: float = 1) -> list[Pt]:
    return [(x + math.cos(math.radians(t)) * r, y + math.sin(math.radians(t)) * r * squash) for t in range(0, 360, 60)]


def cradle(a: Big, x: float, y: float) -> None:
    """벌집 한 칸을 떼어 만든 요람. 밑에 흔들다리가 붙었다"""
    a.limb([(x - 15, y + 14.6), (x - 8, y + 17), (x, y + 17.6), (x + 8, y + 17), (x + 15, y + 14.6)], [1.3] * 5, DIRT[1:5], sep=INK, full=True)
    # 두께가 보이게 뒤로 물린 판
    a.puff(a.shape(hexa(x + 3, y - 0.6, 16, 1), False), [FOX[1], *WAX[:2]], 5, sep=INK, full=True, bias=-0.3)
    a.puff(a.shape(hexa(x, y, 16.4, 1), False), WAX, 4, sep=BRASS[0], full=True)
    a.poly(hexa(x, y, 12.4, 1), LACQ[0], sep=BRASS[0], full=True)


def grub_body(a: Art, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """마디 진 통통한 몸"""
    m = a.limb(pts, rr, MILK[:3], sep=INK, full=True)
    _, t = along(a, pts, rr)
    for t0 in (0.2, 0.42, 0.64, 0.86):
        paint(a, m & (t > t0) & (t < t0 + 0.05), PAPER[0])


def grub_head(a: Art, x: float, y: float, rows: Sequence[str], cap: Sequence[Pt] | None) -> None:
    a.ell(x, y, 8.6, 7.6, MILK, sep=INK, full=True, bias=0.16)
    face(a, x - 0.6, y + 2.8, rows, FACE_C)
    if cap:
        nightcap(a, x, y, cap)


def nightcap(a: Art, x: float, y: float, cap: Sequence[Pt]) -> None:
    """잠모자. cap은 꼭대기에서 방울까지 (머리 기준)"""
    pts = [(x + 0.6, y - 5.6), *[(x + p, y + q) for p, q in cap]]
    rr = [5.6, 3.8, 2.4, 1.4][: len(pts)]
    clip = a.yy < a.at(x, y - 4)[1]
    m = a.limb(pts, rr, CAP, sep=INK, full=True, clip=clip | (a.xx > a.at(x + 8, y)[0]))
    _, t = along(a, pts, rr)
    paint(a, m & ((t * 4.4) % 1.0 > 0.62), IV[3])
    a.limb([(x - 6.8, y - 4), (x, y - 5.4), (x + 7.2, y - 3.6)], [1.4, 1.6, 1.4], [*IV[1:], WHITE], sep=INK, full=True, bias=0.3)
    a.ell(*pts[-1], 2.3, 2.3, [*IV[1:], WHITE], sep=INK, full=True)


Z = ["wwwww", "...w.", "..w..", ".w...", "wwwww"]


def zed(a: Art, x: int, y: int, big: bool = False) -> None:
    c = Cv(a.w, a.h).grid(x, y, Z if big else ["www", ".w.", "www"], {"w": WHITE})
    a.cv.paste(c.outline(INK), 0, 0)


def paws(a: Art, *at: Pt) -> None:
    for x, y in at:
        a.ell(x, y, 1.9, 1.6, MILK[:3], sep=INK, full=True)


def grub(f: int) -> Art:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        cradle(a, 27, 26)
        grub_body(a, [(33, 32), (28, 34), (22, 33)], [4.6, 5.4 + b * 0.3, 5])
        grub_head(a, 17.6, 28 + b, GRUB, [(7, -10 + b), (13, -8 + b), (16, -2 + b)])
        # 자는 동안 부푸는 콧방울
        r = 1.6 + b * 1.4
        a.ell(12 - b, 34.4 + b, r, r, [BLUE[4], WHITE], sep=INK, full=True)
        paws(a, (20.6, 37 + b * 0.4), (27, 37.4 + b * 0.4))
    elif f == 2:
        a.pose(-7, (27, 44), (0, -0.4))
        cradle(a, 27, 26)
        grub_body(a, [(33, 32), (28, 34), (23, 31)], [4.6, 5.4, 5.4])
        grub_head(a, 20, 23, GRUB_WAKE, [(4, -11), (11, -13), (16.4, -10.6)])
        paws(a, (13, 34), (26, 35))
    elif f == 3:
        a.pose(-5, (27, 44), (1, -0.4))
        cradle(a, 28, 26)
        grub_body(a, [(34, 33), (28, 34), (22, 29)], [4.6, 5.6, 5.6])
        grub_head(a, 18, 23, GRUB_SPIT, [(8, -9), (14, -7), (19, -2)])
        paws(a, (15, 33), (26, 34))
    else:
        a.pose(11, (27, 44), (-1.4, -0.8))
        cradle(a, 25, 26)
        grub_body(a, [(31, 33), (26, 34), (21, 30)], [4.6, 5.4, 5.4])
        grub_head(a, 17, 24, GRUB_HURT, None)
        paws(a, (9.4, 32), (28.4, 28.6))
        a.pose()
        nightcap(a, 14, 12, [(6, -7), (11, -6), (15, -1)])
    a.pose()
    finish(a)
    if f in (0, 1):
        zed(a, 3, 17 - f)
        zed(a, 6, 8 - f, True)
    if f == 3:
        b = Art(48, 48)
        b.limb([(4, 26), (5, 26.4), (9, 25)], [3, 3, 0.9], WAX)
        b.outline()
        a.cv.paste(b.cv, 0, 0)
        drop(a, 1, 33)
        drop(a, 7, 32)
    return a


# ================================================================ 여왕벌
PU = P["purple"]
QW, QH = 112, 112
SILK = [PU[0], PU[1], PU[2], PU[3]]  # 자주 저고리
COMB = [FOX[0], FOX[1], FOX[2], FOX[2]]  # 치마의 벌집 칸
WALL = [FOX[1], FIRE[3], BRASS[3], FIRE[4]]  # 칸을 나누는 밀랍 벽
PEARL = [IV[1], IV[2], IV[3], WHITE]
PAW = [HAIR[1], HAIR[2], HAIR[3], DIRT[4]]

QUEEN_FACE = {
    "calm": [
        "k...................kk",
        ".kkkkk.....kkkkkkkkk..",
        "kuuuuuk...kuuuuuuuukk.",
        "kkkkkkk...kkkkkkkkkk..",
        "kwwkkkk...kwwwkkkkkk..",
        "kwwkkpk...kwwwkkkkpk..",
        "kkkkppk...kkkkkkkppk..",
        ".kkppk.....kkkkpppk...",
        "..kkk.......kkkkkk....",
        "......................",
        "RR................RR..",
        "RR...k.......k....RR..",
        "......krrkrrk.........",
        ".......kRRRk..........",
        "........kkk...........",
    ],
    "stern": [
        "kkk................kkk",
        "kuukkk..........kkkuuk",
        "kkuuukkk.....kkkuuuukk",
        ".kkkkkkk.....kkkkkkkkk",
        ".kwwkkkk.....kwwkkkkk.",
        ".kwwkkpk.....kwwkkkpk.",
        "..kkkppk.....kkkkkppk.",
        "...kkkk.......kkkkkk..",
        "......................",
        "RR................RR..",
        "RR...rrrrkrrrr....RR..",
        "....kmwmmmmmwmk.......",
        ".....kRRRRRRRk........",
        "......kkkkkkk.........",
    ],
    "call": [
        "......................",
        "...kkk........kkkkk...",
        "..kkkkk......kkkkkkk..",
        ".kkuuukk....kkuuuuukkk",
        "kkuuuuukk..kkuuuuuuukk",
        "kk.....kk..kk.......kk",
        "......................",
        "RR.....kkkkkkkk....RR.",
        "RR....kmmmmmmmmk...RR.",
        "......kmmmmmmmmk......",
        "......kmmttttmmk......",
        ".......kmttttmk.......",
        "........kkkkkk........",
    ],
    "ouch": [
        "kk...............kkk..",
        ".kkk...........kkk....",
        "...kkk.......kkk......",
        ".....kk.....kk........",
        "...kkk.......kkk......",
        ".kkk...........kkk....",
        "kk...............kkk..",
        "......................",
        "RR...kkkkkkkk.....RR..",
        "RR..kmmmmmmmmk....RR..",
        "....kmmmmmmmmk........",
        "....kmtttttmmk........",
        ".....kkkkkkkk.........",
    ],
}
QUEEN_C = {"k": INK, "w": WHITE, "b": FOX[1], "u": PU[3], "p": PU[2], "R": RED[3], "r": RED[2], "m": RED[0], "t": ROSE[1]}


@dataclass(frozen=True)
class Queen:
    waist: Pt = (56, 62)
    b: float = 0
    lean: float = 0
    head: Pt = (-8, -28)  # 허리에서 잰 머리 자리
    nod: float = 0
    mood: str = "calm"
    gut: tuple[tuple[float, float, float], ...] = ((0, 0, 9), (5, 13, 16), (19, 24, 13.6), (37, 27, 4))  # 허리에서 잰 배의 줄기와 굵기
    tip: Pt = (47, 28)
    hem: float = 0.56  # 치마가 덮는 데까지
    wings: tuple[Pt, Pt] = ((36, -46), (46, -18))
    fan: tuple[float, float, float, float] = (-29, 2, 104, 130)  # 자루 끝에서 잰 자리, 방향, 펼친 각
    far: tuple[Pt, ...] = ((-6, -13), (-15, -8), (-25, 1))
    near: tuple[Pt, ...] = ((8, -12), (16, 0), (2, 5))
    pin: float = 0  # 떨잠이 기운 각도


def comb(a: Big, m: np.ndarray, pts: Sequence[Pt], rr: Sequence[float], size: float = 8.4) -> None:
    """배의 굴곡을 따라 휘는 벌집 무늬"""
    s = spline([(*a.at(*p), r) for p, r in zip(pts, rr, strict=True)])
    j = (np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]) / np.maximum(s[:, 2], 0.55)).argmin(-1)
    d = np.gradient(s[:, :2], axis=0)
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s[:, :2], axis=0).T))])
    dx, dy = a.xx - s[j, 0], a.yy - s[j, 1]
    u = run[j] + dx * d[j, 0] + dy * d[j, 1]
    r = np.maximum(s[j, 2], 1)
    v = np.arcsin(np.clip((dx * -d[j, 1] + dy * d[j, 0]) / r, -1, 1)) * r * 0.9
    # 육각 격자의 두 이웃 중심까지 거리가 비슷한 곳이 벽이다
    best = np.full((2, *u.shape), 1e9)
    col = size * math.sqrt(3) / 2
    for i in range(-6, 14):
        for k in range(-8, 9):
            e = np.hypot(u - i * col, v - (k + (i % 2) * 0.5) * size)
            best[1] = np.where(e < best[0], best[0], np.minimum(best[1], e))
            best[0] = np.minimum(best[0], e)
    wall = m & (best[1] - best[0] < 1.25)
    px = np.array(a.cv.im)
    lit = np.zeros(m.shape, int)
    for i, c in enumerate(COMB):
        lit[(px == rgba(c)).all(-1)] = i
    shade = np.clip(np.round((dx * -0.6 + dy * -0.75) / r * 1.7 + 1.5), 0, 3).astype(int)
    a._put(wall, shade, WALL)


def gown(a: Big, d: Queen) -> None:
    """벌집 무늬 치마가 덮은 큰 배와 그 끝의 침"""
    wx, wy = d.waist
    pts = [(wx + x, wy + y) for x, y, _ in d.gut]
    rr = [r for *_, r in d.gut]
    sting(a, pts[-1], (wx + d.tip[0], wy + d.tip[1]), 3)
    body = a.limb(pts, rr, GOLD, sep=INK, full=True)
    _, t = along(a, pts, rr)
    px = np.array(a.cv.im)
    for t0, t1 in ((0.0, 0.7), (0.78, 0.86), (0.94, 1.01)):
        on = body & (t >= t0) & (t < t1)
        for c, k in zip(GOLD, SOOT, strict=True):
            paint(a, on & (px == rgba(c)).all(-1), k)
    # 치마는 배보다 조금 넓다
    wide = [r + 1.6 for r in rr]
    cover, t = along(a, pts, wide)
    frill = cover & (t >= d.hem - 0.02) & (t < d.hem + 0.075)
    skirt = cover & (t < d.hem)
    a.puff(frill, PEARL, 4, sep=INK, full=True, bias=0.1)
    a.puff(skirt, COMB, 15, sep=INK, full=True, bias=0.05)
    comb(a, skirt, pts, wide)


def feather_fan(a: Big, x: float, y: float, deg: float, spread: float, ln: float = 25) -> None:
    """깃털 부채. x, y는 손잡이를 쥔 곳, deg는 가운데 깃이 가리키는 쪽"""
    n = 7 if spread > 60 else 5
    root = polar((x, y), deg, 5)
    order = sorted(range(n), key=lambda i: -abs(i - n // 2))
    for i in order:
        g = deg + (i / (n - 1) - 0.5) * spread
        k = ln - abs(i - n // 2) * 0.9
        w = 4.2 if n > 5 else 3.2
        pts = [root, polar(root, g, k * 0.6), polar(root, g, k)]
        rr = [1.2, w, w * 0.7]
        m = a.limb(pts, rr, PEARL, sep=INK, full=True, bias=0.1)
        _, t = along(a, pts, rr)
        paint(a, m & (t > 0.74), PU[3])
        paint(a, m & (t > 0.88), PU[2])
        a.line([root, polar(root, g, k * 0.72)], IV[1], m)
    a.limb([polar((x, y), deg + 180, 6), root], [1.4, 1.4], BRASS, sep=INK, full=True)
    a.ell(*root, 3.4, 3.4, BRASS, sep=INK, full=True)
    a.ell(*root, 1.4, 1.4, RED[1:3])


def silk_arm(a: Big, d: Queen, pts: Sequence[Pt], far: bool = False) -> None:
    """배래가 늘어진 자주 소매와 흰 끝동. 끝점이 손이다"""
    wx, wy = d.waist
    s, e, h = [(wx + x, wy + y) for x, y in pts]
    ln = math.hypot(h[0] - e[0], h[1] - e[1])
    ux, uy = (h[0] - e[0]) / ln, (h[1] - e[1]) / ln
    c = (h[0] - ux * 5, h[1] - uy * 5)
    a.limb([c, (h[0] + ux * 1.4, h[1] + uy * 1.4)], [2.2, 2.8], PAW[:3] if far else PAW, sep=INK, full=True)
    # 소매의 둥근 끝이 손을 덮지 않게 끝동보다 짧게 끝낸다
    m = a.limb([s, e, (c[0] - ux * 3.5, c[1] - uy * 3.5)], [4.4, 5.8, 5.4], SILK[:3] if far else SILK, sep=INK, full=True)
    # 팔꿈치에서 끝동으로 흐르는 주름
    a.fold([(e[0] - uy * 1.5, e[1] + ux * 1.5), (c[0] - uy * 2, c[1] + ux * 2)], m, SILK, 0.8)
    a.limb([(c[0] - uy * 5, c[1] + ux * 5), (c[0] + uy * 5, c[1] - ux * 5)], [1.7, 1.7], PEARL, sep=INK, full=True)


def tremble_pin(a: Big, x: float, y: float, r: float, rot: float = 0) -> None:
    """떨잠. 꽃 모양 놋쇠판 위에서 구슬 달린 용수철이 떤다"""
    for g, k in ((60, 5), (95, 6.6), (130, 5)):
        p = polar((x, y), g - rot, r + k)
        a.line([(x, y), p], BRASS[1])
        a.ell(*p, 1.5, 1.5, [RED[2], RED[3]] if g == 95 else PEARL[2:], sep=INK, full=True)
    for g in range(0, 360, 60):
        a.ell(*polar((x, y), g + 30 - rot, r * 0.62), r * 0.5, r * 0.5, BRASS[1:], sep=BRASS[0], full=True)
    a.ell(x, y, r * 0.52, r * 0.52, RED[1:], sep=BRASS[0], full=True)


def queen_head(a: Big, d: Queen) -> None:
    x, y = d.waist[0] + d.head[0], d.waist[1] + d.head[1]
    keep = a.ang, a.piv, a.off
    x, y = a.at(x, y)
    a.pose(d.nod, (x, y))
    H = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]
    for pts in ([(x - 6, y - 14), (x - 14, y - 22), (x - 22, y - 24), (x - 27, y - 19)], [(x + 2, y - 18), (x - 2, y - 27), (x - 10, y - 30), (x - 16, y - 26)]):
        a.limb(pts, [1.2] * 4, [HAIR[1], HAIR[2], HAIR[3]], sep=INK, full=True)
        a.ell(*pts[-1], 2.4, 2.4, BRASS[1:], sep=INK, full=True)
    # 뒤로 늘어진 쪽
    a.ell(x + 12, y + 2, 6.4, 8, H, sep=INK, full=True)
    fuzz(a, x, y, 12.8, 11.8, GOLD, 24, 0.05, 0.3, bias=0.16)
    face(a, x, y + 2.6, QUEEN_FACE[d.mood], QUEEN_C)
    a.ell(x - 4, y - 5.4, 1.5, 1.5, [RED[2]])
    # 굵게 땋아 얹은 가체
    for i, g in enumerate((200, 182, 160, 20, 42, 64, 138, 88, 114)):
        p = (x + 2 + math.cos(math.radians(g)) * 13, y - 13 - math.sin(math.radians(g)) * 6)
        a.ell(*p, 6.2, 5.2, H, -30, sep=INK, full=True, bias=0.05)
        a.line([(p[0] - 4, p[1] - 1), (p[0] - 1, p[1] - 3.4)], HAIR[3])
    for i, (dx, dy) in enumerate(((-7, -10), (1, -11.4), (9, -10))):
        a.ell(x + dx, y + dy, 5.4, 3.8, H, -20, sep=INK, full=True, bias=0.08)
        a.line([(x + dx - 3, y + dy - 1), (x + dx, y + dy - 2.4)], HAIR[3])
    # 놋쇠 비녀
    a.limb([(x + 12, y + 3), (x + 20, y + 1)], [1.3, 1.3], BRASS, sep=INK, full=True)
    a.ell(x + 21, y + 0.6, 2.6, 2.6, PEARL, sep=INK, full=True)
    a.limb([(x + 21, y + 4), (x + 21, y + 10)], [1, 1.3], RED[1:], sep=INK, full=True)
    tremble_pin(a, x - 3 + d.pin * 0.1, y - 14, 5, d.pin)
    tremble_pin(a, x + 13 + d.pin * 0.1, y - 12, 4.2, d.pin + 26)
    a.ang, a.piv, a.off = keep


def queen(d: Queen) -> Big:
    a = Big(QW, QH)
    a.pose(d.lean, d.waist, (0, d.b))
    wx, wy = d.waist
    back = (wx + 8, wy - 12)
    for i, (t, r) in enumerate(((d.wings[1], 7), (d.wings[0], 9))):
        wing(a, back, (wx + t[0], wy + t[1]), r, i == 0, 0.7)
    fx, fy, deg, spread = d.fan
    silk_arm(a, d, d.far, True)
    feather_fan(a, wx + fx, wy + fy, deg, spread)
    hx, hy = wx + d.far[-1][0], wy + d.far[-1][1]
    a.ell(hx, hy, 3, 2.7, PAW, sep=INK, full=True)
    gown(a, d)
    # 저고리
    m = a.puff(a.shape([(wx - 5, wy - 18), (wx + 7, wy - 18), (wx + 12, wy - 11), (wx + 9, wy + 1), (wx, wy + 3), (wx - 9, wy + 1), (wx - 10, wy - 10)]), SILK, 7, sep=INK, full=True)
    a.limb([(wx + 6, wy - 16), (wx - 1, wy - 9), (wx - 8, wy - 4)], [1.7, 1.7, 1.5], PEARL, sep=INK, full=True, clip=m)
    a.limb([(wx - 9, wy + 1), (wx, wy + 3), (wx + 9, wy + 1)], [1.6, 1.8, 1.6], BRASS, sep=INK, full=True)
    # 고름
    for dx, ln in ((-5, 17), (-1, 13)):
        a.limb([(wx - 3, wy - 5), (wx + dx, wy + ln * 0.5), (wx + dx - 1, wy + ln)], [1.2, 1.7, 1.5], RED[1:], sep=INK, full=True)
    # 목둘레의 털
    for dx, dy, rx in ((5, -16, 8), (-3, -14, 8.4)):
        fuzz(a, wx + dx, wy + dy, rx, 5.2, PEARL, 13, 0.14, 0.2, INK, 0.2)
    queen_head(a, d)
    silk_arm(a, d, d.near)
    a.pose()
    return a


QUEEN_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt")
QUEEN = (
    Queen(),
    Queen(b=1, wings=((40, -40), (47, -11)), fan=(-29, 2, 108, 134)),
    Queen(waist=(62, 60), lean=6, mood="stern", head=(-10, -26), gut=((0, 0, 9), (8, 13, 16), (22, 23, 13), (34, 18, 5)), tip=(38, 9),
          wings=((22, -50), (38, -36)), fan=(-31, -8, 176, 38), far=((-6, -13), (-16, -10), (-27, -8)), near=((8, -12), (15, 0), (1, 5))),
    Queen(waist=(73, 56), lean=-4, mood="stern", head=(-9, -25), gut=((0, 0, 9), (-2, 19, 16), (-20, 31, 13), (-42, 28, 5)), tip=(-62, 24),
          wings=((22, -40), (34, -18)), fan=(21, 7, -82, 34), far=((-4, -12), (0, -6), (4, 0)), near=((8, -12), (18, -7), (21, 5))),
    Queen(waist=(60, 62), mood="call", nod=4, wings=((38, -50), (46, -22)), fan=(-29, -20, 140, 132),
          far=((-6, -13), (-17, -11), (-28, -18)), near=((8, -12), (22, -8), (30, -20))),
    Queen(waist=(64, 61), lean=10, mood="ouch", nod=8, head=(-7, -27), gut=((0, 0, 9), (0, 14, 16), (10, 28, 13.6), (26, 34, 4)), tip=(34, 37),
          wings=((36, -20), (36, 4)), fan=(-31, -4, 205, 76), far=((-6, -13), (-17, -12), (-28, -6)), near=((8, -12), (18, -8), (12, -20)), pin=24),
)
BABY = [
    "....kkk.kkk....",
    "...kwwwkwwwk...",
    "...kwwwkwwwk...",
    ".kkkkwwkwwkk...",
    "kyyyykkkkykkk..",
    "ykkyyykyykyykk.",
    "ykkyyykyykyykwk",
    "ryyyykkyykyykk.",
    ".kkkkkkkkkkkk..",
]
BABY_C = {"k": INK, "y": FIRE[3], "w": STEEL[4], "r": ROSE[1]}
PLUCK = ["..kkk.", ".kWWWk", "kWWWWk", "kWWWk.", "kPPk..", ".kk..."]


def queen_frame(i: int) -> Big:
    a = queen(QUEEN[i])
    finish(a)
    if QUEEN_COLS[i] == "cast":
        for x, y in ((2, 64), (8, 82), (24, 97)):
            a.cv.grid(x, y, BABY, BABY_C)
    if QUEEN_COLS[i] == "hurt":
        for x, y in ((6, 40), (14, 88), (100, 30)):
            a.cv.grid(x, y, PLUCK, {"k": INK, "W": IV[3], "P": PU[3]})
    return a


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """꿀단지"""
    a = Art(24, 24)
    # 꿀을 뜨던 나무 숟가락
    a.limb([(13, 6), (18.6, 1.6)], [1.2, 1.2], DIRT[2:], sep=INK, full=True)
    a.ell(11.5, 14.8, 9, 7, LACQ[1:], sep=INK, full=True, bias=0.1)
    a.limb([(8.6, 20.6), (14.4, 20.6)], [1.4, 1.4], LACQ[1:3])
    a.stamp(4, 13, [(0, 0), (0, 1), (1, -1), (1, 0)], SKIN[2])
    a.limb([(5.4, 8.2), (17.6, 8.2)], [1.5, 1.5], LACQ[1:], sep=INK, full=True, bias=0.1)
    a.ell(11.5, 6.4, 5.2, 2.6, HONEY, sep=INK, full=True, bias=0.1)
    # 넘쳐흐른 꿀
    for x, y in ((8.4, 14), (12.4, 11)):
        a.limb([(x, 7.6), (x, y)], [1.2, 1.5], HONEY, sep=INK, full=True)
    a.limb([(8, 7), (13, 7)], [1.2, 1.2], HONEY)
    # 벌집 무늬 쪽지
    a.cv.grid(14, 13, [".kkk.", "kYFFk", "kFFyk", "kFyyk", ".kkk."], {"k": INK, "Y": FIRE[4], "F": FIRE[3], "y": FIRE[2]})
    a.outline()
    return a.cv


# ---------------------------------------------------------------- 저장
MOBS: dict[str, Callable[[int], Art]] = {"bee": bee, "bumble": bumble, "wasp": wasp, "grub": grub}


def check_cells(name: str, cells: Sequence[Cv], air: tuple[int, int]) -> None:
    """칸마다 반투명, 잘림, 아래 끝(air 사이)을 본다"""
    for f, cv in enumerate(cells):
        px = np.array(cv.im)
        assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name} {f}: 반투명 픽셀"
        edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
        cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
        assert not cut.any(), f"{name} {f}: 가장자리 잘림 {int(cut.sum())}px"
        low = int(np.nonzero(px[:, :, 3])[0].max())
        assert air[0] <= low <= air[1], f"{name} {f}: 아래 끝 {low}, 기대 {air}"


# 떠 있는 종은 바닥선(45)에서 뜬 채로 오르내린다. 말벌은 내리꽂을 때만 바닥에 가까워진다
AIR = {"bee": (36, 38), "bumble": (37, 40), "wasp": (37, 43), "grub": (45, 45)}


def main() -> None:
    rows = {name: [draw(f).cv for f in range(5)] for name, draw in MOBS.items()}
    for name, cells in rows.items():
        check_cells(name, cells, AIR[name])
    king = [queen_frame(i).cv for i in range(len(QUEEN_COLS))]
    check_cells("beequeen", king, (GROUND - 10, GROUND - 3))
    mobs, boss = sheet(list(rows.values()), FW, FH), sheet([king], QW, QH)
    for name, im in (("mobs_beehill", mobs), ("boss_beequeen", boss), ("charm", charm().im)):
        assert not off_palette(im), f"{name}: 공용 색 밖 {off_palette(im)}"
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), mobs, boss)
    top = int(np.nonzero(np.array(king[0].im)[:, :, 3])[0].min())
    save(mobs, "mobs_beehill.png", {"fw": FW, "fh": FH, "rows": list(MOBS)})
    save(boss, "boss_beequeen.png", {
        "fw": QW, "fh": QH, "ox": 56, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(QUEEN_COLS)}],
    })


def show(folder: Path, mobs: Image.Image, boss: Image.Image) -> None:
    """풀밭과 굴 바탕, 네 배와 한 배, 검은 윤곽을 한 장에 모은다"""
    half = Image.new("RGBA", (QW * 3, QH * 2))
    for i in range(6):
        half.paste(boss.crop((i * QW, 0, (i + 1) * QW, QH)), (i % 3 * QW, i // 3 * QH))
    icon = charm().im
    line = Image.new("RGBA", (QW * 6, QH + 200))
    line.alpha_composite(boss)
    line.alpha_composite(mobs, (0, QH + 4))
    shade = Image.composite(Image.new("RGBA", mobs.size, rgba(INK)), Image.new("RGBA", mobs.size), mobs.getchannel("A"))
    line.alpha_composite(shade, (250, QH + 4))
    line.alpha_composite(icon, (510, QH + 20))
    line.alpha_composite(icon.resize((96, 96), Image.Resampling.NEAREST), (550, QH + 20))
    parts: list[Image.Image] = []
    for k, (im, bg, n) in enumerate(((half, "#606c3c", 4), (mobs, "#606c3c", 4), (mobs, "#30281f", 4), (half, "#30281f", 2), (line, "#606c3c", 1), (line, "#30281f", 1))):
        preview(im, folder / f"part{k}.png", n, bg)
        parts.append(Image.open(folder / f"part{k}.png"))
    q, m, dark_m, dark_q, l1, l2 = parts
    out = Image.new("RGB", (q.width + 8 + m.width, q.height + l1.height + dark_q.height + 16), "#181010")
    out.paste(q, (0, 0))
    out.paste(m, (q.width + 8, 0))
    out.paste(dark_m, (q.width + 8, m.height + 8))
    out.paste(l1, (0, q.height + 8))
    out.paste(l2, (l1.width + 4, q.height + 8))
    out.paste(dark_q, (0, q.height + l1.height + 16))
    out.save(folder / "all.png")


if __name__ == "__main__":
    main()
