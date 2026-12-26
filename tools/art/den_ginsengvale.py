"""곁 사냥터 "심마니 골": 동자삼, 도라지, 옻나무, 까치살모사, 산삼 잎과 왕 천 년 산삼, 산삼 뿌리 노리개.

실행: python3 tools/art/den_ginsengvale.py [--preview 폴더]
결과: public/assets/mobs_ginsengvale.png/json(48x48, 다섯 칸씩 다섯 줄)
      public/assets/boss_oldginseng.png/json(112x112, 여덟 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Iterable, Sequence

import numpy as np

from boss_kit import GROUND, Big, polar
from boss_kit import check as check_king
from den_snakepit import Body, Knot, ring, way
from mob_kit import WHITE, Pt, Ramp, check as check_mobs, done as finish, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, RED = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["red"]
FIRE, ROSE, BRASS, ROCK, LEAF, BLUE = P["fire"], P["rose"], P["brass"], P["rock"], P["leaf"], P["blue"]
STEEL, PURPLE, NIGHT = P["steel"], P["purple"], P["night"]
GLOW = P["glow"][0]
FOOT = 45  # 발바닥 외곽선이 놓이는 줄

ROOT = [DIRT[3], DIRT[5], PAPER[3], GLOW]
ROOT_FAR = [DIRT[2], DIRT[4], DIRT[5]]
GREEN = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
GREEN_FAR = [LEAF[0], LEAF[1], LEAF[2]]
SOIL = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]


# ================================================================ 함께 쓰는 붓
def settle(a: Big, foot: int = FOOT) -> Big:
    """외곽선을 두르고 가장 낮은 점을 바닥 줄에 맞춘다"""
    # 칸 맨 아랫줄까지 칠한 채로 두르면 발밑 외곽선이 빠진다
    a.cv.im.paste((0, 0, 0, 0), (0, a.h - 1, a.w, a.h))
    finish(a)
    low = int(np.nonzero(a._alpha().any(1))[0].max())
    a.cv = a.cv.shift(0, foot - low)
    return a


def over(a: Big, draw: Callable[[Big], None]) -> None:
    """외곽선을 두른 그림 위에 따로 외곽선을 두른 효과를 얹는다"""
    b = Big(a.w, a.h)
    draw(b)
    b.outline()
    a.cv.paste(b.cv, 0, 0)


def sweat(a: Cv, x: int, y: int) -> None:
    a.grid(x, y, ["..k..", ".kbk.", "kwbbk", "kbbdk", ".kkk."], {"k": INK, "b": BLUE[4], "w": WHITE, "d": BLUE[3]})


def leaflet(a: Big, p: Pt, deg: float, ln: float, w: float, ramp: Ramp = GREEN, vein: str | None = None, curl: float = 0) -> None:
    """작은 잎 하나. curl은 잎끝이 휘는 각도"""
    mid = polar(p, deg, ln * 0.5)
    tip = polar(mid, deg + curl, ln * 0.5)
    m = a.limb([p, mid, tip], [0.6, w, 0.4], ramp, sep=LEAF[0], full=True)
    if vein:
        a.line([polar(p, deg, ln * 0.15), mid, polar(mid, deg + curl, ln * 0.25)], vein, m)


def palmate(a: Big, root: Pt, p: Pt, deg: float, ln: float, w: float, ramp: Ramp = GREEN, vein: str | None = LEAF[4], spread: float = 42, curl: float = 0) -> None:
    """산삼 잎. 잎자루 끝에서 다섯 갈래로 벌어진다. curl이 양수면 갈래 끝이 바깥으로 처진다"""
    a.limb([root, p], [0.7, 0.7], [LEAF[2]], sep=LEAF[0], full=True)
    for i, k in ((-2, 0.6), (2, 0.6), (-1, 0.88), (1, 0.88), (0, 1.0)):
        leaflet(a, p, deg + i * spread, ln * k, w * (0.8 + 0.2 * k), ramp, vein, curl * i)


BERRY = [RED[1], RED[2], RED[3]]


def berries(a: Big, x: float, y: float, r: float, items: Sequence[Pt]) -> None:
    """붉은 열매 뭉치. items는 r을 단위로 잰 자리"""
    for dx, dy in items:
        a.ell(x + dx * r, y + dy * r, r, r, BERRY, sep=RED[0], full=True, bias=0.1)
    for dx, dy in items:
        a.px([(x + dx * r - r * 0.35, y + dy * r - r * 0.4)], FIRE[4] if r > 1.6 else RED[3])


def hairs(a: Big, items: Sequence[Sequence[Pt]], c: str = DIRT[4]) -> None:
    """잔뿌리"""
    for q in items:
        a.line([tuple(v) for v in spline(q, 8)], c)


# ================================================================ 동자삼
BOY_C = {"k": INK, "w": WHITE, "r": ROSE[2], "m": RED[0], "t": ROSE[2], "b": DIRT[2]}
SHY = [
    "..kk.....kk..",
    ".k.........k.",
    ".wkk....wwkk.",
    ".wkk....wwkk.",
    ".wkk....wwkk.",
    "r.w......ww.r",
    "rr..kk.....rr",
    ".............",
]
BLINK = [
    "..kk.....kk..",
    ".k.........k.",
    ".............",
    ".kkk....kkkk.",
    ".............",
    "r...........r",
    "rr..kk.....rr",
    ".............",
]
FLEE = [
    ".kk.......kk.",
    "k...........k",
    "wwkk....wwwkk",
    "wwkk....wwwkk",
    "wwww....wwwww",
    ".ww..kkk.www.",
    "r...kmmmk...r",
    "....kkkkk....",
]
BONK = [
    "kk........kk.",
    ".kkk....kkk..",
    ".wkk....kkww.",
    ".wkk....kkww.",
    "r...........r",
    "rr.kkkkkk..rr",
    "...kwwwwk....",
    "....kkkk.....",
]
WAH = [
    "kk.........kk",
    "..kk.....kk..",
    "kk.........kk",
    "b...kkkkk...b",
    "b..kmmmmmk..b",
    "b..kmtttmk..b",
    "....kkkkk....",
]


def tuft(a: Big, x: float, y: float, deg: float = 90, ln: float = 6, sway: float = 0) -> None:
    """머리에 돋은 산삼 잎과 열매. deg는 줄기가 향하는 쪽"""
    top = polar((x, y), deg, 2)
    a.limb([(x, y + 1), top], [1.3, 1], [LEAF[2], LEAF[3]], sep=INK, full=True)
    for t, k in ((22, 0.86), (-22, 0.86), (46, 0.9), (-46, 0.9), (76, 1.25), (-76, 1.25)):
        leaflet(a, polar(top, deg + t, 1.4), deg + t + sway, ln * k, 2, GREEN if abs(t) != 22 else GREEN_FAR, LEAF[4] if abs(t) != 22 else None)
    berries(a, *polar(top, deg, 0.6), 1.7, ((-0.9, 0.2), (0.9, 0.2), (0, -0.9)))


def root_limb(a: Big, pts: Sequence[Pt], r: float, ramp: Ramp = ROOT, fork: Sequence[float] = (-34, 30), ln: float = 3.4) -> None:
    """뿌리 팔다리. 끝이 가늘어지며 잔뿌리로 갈라진다"""
    n = len(pts) - 1
    tip, before = pts[-1], pts[-2]
    d = math.degrees(math.atan2(before[1] - tip[1], tip[0] - before[0]))
    for t in fork:
        a.limb([polar(tip, d, -1.5), polar(tip, d + t, ln)], [1.0, 0.5], ramp, sep=INK, full=True)
    a.limb(pts, [r + (1.1 - r) * i / n for i in range(n + 1)], ramp, sep=INK, full=True)


def boy(a: Big, x: float, y: float, rows: Sequence[str], squash: float = 0) -> None:
    """이마가 불룩하고 아래로 가늘어지는 인삼 몸통. (x, y)는 얼굴 가운데"""
    for sx, q in ((-1, 1), (1, 1.6)):
        hairs(a, [[(x + sx * 6, y + 2), (x + sx * 8.8, y + 2 + q), (x + sx * 9.8, y - 0.6 + q)], [(x + sx * 5, y + 4), (x + sx * 7.4, y + 5.4), (x + sx * 8, y + 7.4)]], DIRT[4])
    m = a.limb([(x, y - 5 + squash), (x, y - 0.6), (x + 0.3, y + 4), (x + 0.6, y + 9 - squash)], [3.4, 7.2, 5.4, 3.8], ROOT, sep=INK, full=True, bias=0.06)
    # 삼의 이마에 도는 가락지 주름
    for dy, w in ((-6.8, 4), (-5, 6)):
        a.line([(x - w, y + dy - 0.4 + squash), (x, y + dy + 0.8 + squash), (x + w, y + dy - 0.4 + squash)], DIRT[3], m)
    c, sn = math.cos(a.ang), math.sin(a.ang)
    x0, y0 = a.at(x, y)
    u, v = (a.xx - x0) * c + (a.yy - y0) * sn, -(a.xx - x0) * sn + (a.yy - y0) * c
    on = m & (v > 5.6) & (v < 10.4 - squash)
    a._sep(on, INK, True)
    a._put(on, np.where(u < -2, 2, np.where(u < 3, 2, 1)), RED)
    paint(a, on & (v < 6.6), IV[3])
    paint(a, on & (np.abs(u + 1.6) < 0.7), BRASS[3])
    face(a, x - 0.6, y + 0.8, rows, BOY_C, shear=-sn * 0.6)


def rootling(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        root_limb(a, [(27, 36 + b), (32, 37.6 + b), (35, 33.6 + b)], 1.9, ROOT_FAR)
        root_limb(a, [(26, 39), (28, 41.4), (32, 43.6)], 2.4)
        root_limb(a, [(22, 39), (20.6, 41.4), (16, 43.6)], 2.4)
        tuft(a, 24, 23.4 + b, 90 + b * 4, 6, b * 3)
        boy(a, 24, 30 + b, BLINK if b else SHY)
        root_limb(a, [(19.6, 37.6 + b), (15, 39.4 + b), (12, 35.6 + b)], 1.8)
    elif f == 2:
        # 뒤꿈치를 들고 달아날 채비를 한다. 발이 여럿으로 보인다
        a.pose(12, (25, 38))
        root_limb(a, [(29, 34), (34, 32), (36, 27)], 1.9, ROOT_FAR)
        for q in ([(27, 38), (33, 39), (37, 36)], [(26, 38), (31, 41), (35, 41)]):
            root_limb(a, q, 2.2, ROOT_FAR)
        for q in ([(22, 38), (16, 38.6), (12.6, 36)], [(23, 38), (19, 42), (15, 43)], [(24, 38), (24, 42), (21, 45)]):
            root_limb(a, q, 2.2)
        tuft(a, 25, 21.4, 78)
        boy(a, 25, 28, FLEE)
        root_limb(a, [(20.6, 34), (15, 33), (12, 28)], 1.9)
        a.pose()
    elif f == 3:
        # 몸을 날려 정수리로 콩 받는다
        a.pose(-66, (22, 30))
        root_limb(a, [(20, 38), (16, 42), (18, 47)], 2.4, ROOT_FAR)
        root_limb(a, [(25, 38), (28, 43), (25, 48)], 2.4)
        root_limb(a, [(19, 34), (13, 37), (12, 42)], 1.9, ROOT_FAR)
        tuft(a, 22, 20.6, 84)
        boy(a, 22, 27, BONK)
        root_limb(a, [(26, 34), (31, 37), (32, 42)], 1.9)
        a.pose()
    else:
        # 엉덩방아를 찧고 엉엉 운다
        root_limb(a, [(29, 35), (34, 32), (36, 26)], 1.9, ROOT_FAR)
        a.pose(9, (24, 40))
        tuft(a, 25, 21.4, 108, 6, 10)
        boy(a, 25, 28, WAH)
        a.pose()
        root_limb(a, [(27, 41.4), (33, 43), (38, 39.6)], 2.2)
        root_limb(a, [(20, 41.4), (14, 43), (9, 39.6)], 2.2)
        root_limb(a, [(19.4, 35), (13.6, 33), (11, 27)], 1.9)
    settle(a)
    if f == 2:
        sweat(a.cv, 8, 17)
        for q in ([(6, 40), (3, 41)], [(7, 44), (4, 44)], [(42, 40), (45, 41)]):
            a.cv.line(q, PAPER[3])
        over(a, lambda b: [b.ell(x, y, r, r, [PAPER[1], PAPER[2], PAPER[3]], clip=b.yy < FOOT) for x, y, r in ((41, 43.4, 2), (45, 42.4, 1.4), (9.6, 44, 1.4))])
    elif f == 3:
        for q in ([(3, 14), (5, 16)], [(1, 23), (2, 23)], [(3, 36), (5, 34)]):
            a.cv.line(q, BRASS[3])
        for y0 in (22, 38):
            a.cv.line([(43, y0), (46, y0)], IV[3])
    elif f == 4:
        over(a, lambda b: berries(b, 38, 18, 1.6, ((0, 0),)))
        over(a, lambda b: berries(b, 32, 12, 1.6, ((0, 0),)))
        a.cv.dots([(11, 21), (9, 23), (10, 24), (39, 23), (41, 25), (40, 26)], BLUE[4])
    return a


# ================================================================ 도라지
WHITE_ROOT = [IV[1], IV[2], IV[3], WHITE]
WHITE_FAR = [IV[0], IV[1], IV[2]]
PETAL = [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]
SING_C = {"k": INK, "w": WHITE, "r": ROSE[2], "m": RED[0], "t": ROSE[2], "l": RED[2], "p": PURPLE[2]}
PROUD = [
    "kk.....kkk",
    "..........",
    "kkk...kkkk",
    ".wk...wkk.",
    "r........r",
    "...ll.....",
]
PROUD_SHUT = [
    "kk.....kkk",
    "..........",
    "..........",
    "kkk...kkkk",
    "r........r",
    "...ll.....",
]
AHEM = [
    ".k......k.",
    "k...kk...k",
    "..........",
    ".kk...kkk.",
    "k..k.k...k",
    "rr..ll..rr",
    "...lkkl...",
    "....ll....",
]
HIGH_C = [
    "kk......kk",
    ".kkk..kkk.",
    ".wk....wk.",
    "r........r",
    ".lkkkkkl..",
    ".lmmmmml..",
    ".lmtttml..",
    "..lllll...",
]
OFFKEY = [
    "kk.....kk.",
    "..kk.kk...",
    "kk.....kk.",
    "r........r",
    "...lkkkl..",
    "..lkttkl..",
    "...lkkl...",
]


def star(a: Big, x: float, y: float, rot: float = 0, k: float = 1) -> None:
    """머리에 쓴 별 모양 도라지꽃. 앞의 두 꽃잎은 이마로 늘어진다"""
    def on(t: float, r: float) -> Pt:
        d = math.radians(t + rot)
        return (x + math.cos(d) * r * k, y - math.sin(d) * r * k * 0.86)

    # (꽃잎이 향하는 쪽, 길이, 밝기)
    for t, ln, lit in ((90, 10.4, 0.1), (20, 17.6, -0.1), (160, 17.6, 0.16), (306, 9.4, -0.16), (234, 9.4, 0.06)):
        m = a.shape([on(t, 0), on(t - 34, 6.4), on(t - 17, ln * 0.62), on(t, ln), on(t + 17, ln * 0.62), on(t + 34, 6.4)], False)
        a.puff(m, PETAL, 5, sep=PURPLE[0], full=True, bias=lit)
        a.line([on(t, 3), on(t, ln * 0.74)], PURPLE[1], m)
    # 암술도 다섯 갈래 별이다. 동그랗게 그리면 외눈으로 보인다
    cx, cy = a.ip(x, y)
    a.cv.dots([(cx, cy - 2), (cx, cy - 1), (cx - 2, cy), (cx - 1, cy), (cx + 1, cy), (cx + 2, cy), (cx - 1, cy + 1), (cx + 1, cy + 1)], WHITE)
    a.cv.px(cx, cy, BRASS[3])


def handbell(a: Big, hand: Pt, top: Pt, deg: float, r: float = 5) -> None:
    """꽃대에 매달린 꽃 종. deg는 종이 벌어진 쪽"""
    a.limb([hand, ((hand[0] + top[0]) / 2 + 0.6, (hand[1] + top[1]) / 2), top], [0.9, 0.9, 0.8], [LEAF[2], LEAF[3]], sep=INK, full=True)
    end = polar(top, deg, r * 1.7)
    a.limb([end, polar(end, deg, 2.6)], [1, 1.3], [BRASS[1], BRASS[3]], sep=INK, full=True)
    c, n = math.cos(math.radians(deg)), -math.sin(math.radians(deg))

    def on(u: float, v: float) -> Pt:
        return (top[0] + c * u - n * v, top[1] + n * u + c * v)

    m = a.shape([on(-0.6, -1.2), on(r * 0.7, -r * 0.62), on(r * 1.3, -r * 0.66), on(r * 2, -r * 1.15), on(r * 1.6, -r * 0.4), on(r * 2.05, 0), on(r * 1.6, r * 0.4), on(r * 2, r * 1.15), on(r * 1.3, r * 0.66), on(r * 0.7, r * 0.62), on(-0.6, 1.2)], False)
    a.puff(m, PETAL, r * 0.9, sep=INK, full=True, bias=0.06)
    a.line([on(r * 0.5, 0.2), on(r * 1.7, 0.2)], PURPLE[1], m)
    a.ell(*top, 1.7, 1.4, [LEAF[2], LEAF[3]], sep=INK, full=True)


def basket(a: Big, x: float, y: float, rot: float = 0, full: bool = True) -> None:
    """꽃망울을 담은 싸리 바구니. (x, y)는 바구니 아가리 가운데"""
    a.pose(rot, (x, y))
    a.limb([(x - 5, y), (x - 4, y - 6), (x, y - 8), (x + 4, y - 6), (x + 5, y)], [0.8] * 5, [DIRT[2], DIRT[4]], sep=INK, full=True)
    if full:
        for dx, dy, r in ((-3, -1, 2.2), (3, -1, 2.2), (0, -2.2, 2.4)):
            a.ell(x + dx, y + dy, r, r, PETAL[1:], sep=INK, full=True)
    m = a.shape([(x - 6.4, y), (x + 6.4, y), (x + 5, y + 6.4), (x - 5, y + 6.4)], False)
    a.puff(m, [DIRT[2], DIRT[3], DIRT[4], DIRT[5]], 4, sep=INK, full=True)
    paint(a, m & ((np.floor(a.xx / 2) + np.floor(a.yy / 2)) % 2 == 0) & (a.yy > a.at(x, y + 1)[1]), DIRT[2])
    a.limb([(x - 6, y), (x + 6, y)], [1.1, 1.1], [DIRT[3], DIRT[5]], sep=INK, full=True)
    a.pose()


JACKET = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]


def singer_arm(a: Big, sh: Pt, el: Pt, hd: Pt, far: bool = False) -> None:
    root_limb(a, [el, hd], 1.7, WHITE_FAR if far else WHITE_ROOT, (-30, 26), 2.6)
    a.limb([sh, el], [2.4, 3], JACKET[:3] if far else JACKET, sep=INK, full=True)


def singer_body(a: Big, neck: Pt, hip: Pt) -> None:
    """풀빛 저고리와 허리까지 이어진 흰 뿌리"""
    (nx, ny), (hx, hy) = neck, hip
    a.limb([(nx, ny), ((nx + hx) / 2, (ny + hy) / 2), (hx, hy)], [3, 3.6, 4.4], WHITE_ROOT, sep=INK, full=True)
    m = a.limb([(nx, ny + 1), ((nx * 2 + hx) / 3, (ny * 2 + hy) / 3 + 1)], [3.4, 4.6], JACKET, sep=INK, full=True)
    a.line([(nx - 1.6, ny - 1), (nx - 0.4, ny + 4)], IV[3], m)
    a.limb([(nx - 1.4, ny + 3), (nx - 2.6, ny + 8)], [1, 0.9], [PURPLE[2], PURPLE[3]], sep=INK, full=True)


def singer_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, k: float = 1, up: float = 8.6) -> None:
    a.ell(x, y, 8, 7.4, WHITE_ROOT, sep=INK, full=True, bias=0.2)
    for s in (-1, 1):
        a.limb([(x + s * 7, y + 1), (x + s * 8.6, y + 5), (x + s * 7.4, y + 9)], [1.5, 1.4, 0.5], WHITE_ROOT[:3], sep=INK, full=True)
    face(a, x - 0.6, y + 2, rows, SING_C)
    star(a, x + 0.4, y - up, rot, k)


def bellflower(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        singer_arm(a, (20, 32 + b), (15.6, 34 + b), (12, 32 + b), True)
        # 다리를 꼬고 선다
        root_limb(a, [(26, 36 + b), (26, 40), (18, 43.4)], 2.6, WHITE_FAR, (-20, 24), 3)
        root_limb(a, [(21, 36 + b), (24, 40), (30, 43.6)], 2.8, WHITE_ROOT, (-24, 20), 3)
        singer_body(a, (23, 30 + b), (24, 36 + b))
        singer_head(a, 23, 24 + b, PROUD_SHUT if b else PROUD, b * 2)
        handbell(a, (11, 33 + b), (8, 25 + b), 264 + b * 8, 4)
        singer_arm(a, (27, 32 + b), (32, 33 + b), (36, 29.6 + b))
        basket(a, 38, 36 + b, 0)
    elif f == 2:
        # 가슴에 손을 얹고 목을 가다듬는다
        singer_arm(a, (22, 32), (16, 35), (12, 37), True)
        root_limb(a, [(29, 38), (31, 40.6), (36, 43.4)], 2.6, WHITE_FAR, (-20, 24), 3)
        root_limb(a, [(23, 38), (21, 40.6), (16, 43.6)], 2.8, WHITE_ROOT, (-24, 20), 3)
        handbell(a, (13, 37), (9.6, 32), 250, 4)
        singer_body(a, (25, 31), (26, 37))
        basket(a, 38, 37, 6)
        singer_head(a, 26, 25, AHEM, -8)
        singer_arm(a, (30, 32), (34, 36), (25, 34))
    elif f == 3:
        # 온몸을 내밀며 꽃 종을 흔든다
        root_limb(a, [(34, 36), (39, 39), (43, 43)], 2.6, WHITE_FAR, (-20, 24), 3)
        root_limb(a, [(30, 36), (27, 40), (22, 43.6)], 2.8, WHITE_ROOT, (-24, 20), 3)
        basket(a, 38.4, 30, -22)
        singer_arm(a, (32, 30), (37, 27), (40, 22), True)
        singer_body(a, (28, 30), (32, 36))
        singer_head(a, 27, 23.4, HIGH_C, 6)
        singer_arm(a, (24, 32), (19, 35), (15, 32.6))
        handbell(a, (15, 33), (16.4, 25), 186, 5)
    else:
        # 음이 엇나가 다리가 꼬이고 꽃이 벗겨질 듯 돌아간다
        singer_arm(a, (21, 32), (14, 32), (10, 27), True)
        root_limb(a, [(29, 37), (22, 39), (15, 35)], 2.6, WHITE_FAR, (-20, 24), 3)
        root_limb(a, [(24, 37), (29, 40), (25, 43.6)], 2.8, WHITE_ROOT, (-24, 20), 3)
        singer_body(a, (24, 31), (27, 36))
        singer_head(a, 23, 26, OFFKEY, 24, 0.94, 13.4)
        singer_arm(a, (28, 32), (34, 32), (38, 27))
    settle(a)
    if f == 2:
        a.cv.line([(12, 25), (10, 24)], IV[3]).line([(11, 28), (9, 29)], IV[3])
    elif f == 3:
        clear = ~a._alpha()
        for r, c in ((5, PURPLE[4]), (8.6, PURPLE[3])):
            pts = [polar((10.4, 27), t, r) for t in np.linspace(140, 226, 7)]
            a.line(pts, c, clear)
    elif f == 4:
        over(a, lambda b: basket(b, 37, 37, 74, False))
        over(a, lambda b: [b.ell(x, y, 1.8, 1.8, PETAL[1:]) for x, y in ((31, 42.6), (43, 30), (42, 16))])
    return a


# ================================================================ 옻나무
# 옻나무 껍질은 희끗한 잿빛이다
BARK = [ROCK[2], ROCK[3], ROCK[4], ROCK[5], IV[2]]
BARK_FAR = [ROCK[1], ROCK[2], ROCK[3]]
MAPLE = [RED[0], RED[1], RED[2], RED[3]]
MAPLE_FAR = [LACQ[0], RED[0], RED[1]]
TAR = [HAIR[0], LACQ[0], LACQ[1]]
SMOCK = [IV[0], IV[1], IV[2], IV[3]]
SAP_C = {"k": INK, "w": WHITE, "y": BRASS[3], "m": RED[0], "r": RED[2], "t": ROSE[2], "i": IV[3]}
GRUMPY = [
    "kkkk..kkkkk",
    ".kkkk.kkkk.",
    ".wkk...wkkw",
    ".wkk...wkkw",
    "..w.....ww.",
    "...........",
    "...........",
    "...........",
    "...kkkk....",
]
GRUMPY_LOW = [
    "kkkk..kkkkk",
    ".kkkk.kkkk.",
    ".kkk...kkkk",
    ".wkk...wkkw",
    "..w.....ww.",
    "...........",
    "...........",
    "...........",
    "...kkkk....",
]
STEADY = [
    "...........",
    "kkkk..kkkkk",
    ".kkkk.kkkk.",
    ".kkw...kkww",
    "..w.....ww.",
    "...........",
    "..kkkkkk...",
    "...krrk....",
    "....kk.....",
]
FLING = [
    "kk.......kk",
    ".kkkk.kkkk.",
    ".wkkk.kkkw.",
    ".wkk...kkw.",
    "...........",
    ".kkkkkkkk..",
    ".kmmmmmmk..",
    ".kmttttmk..",
    "..kkkkkk...",
]
ITCHY = [
    "kk.......kk",
    "..kk...kk..",
    "kk..r....kk",
    ".r.......r.",
    "..kk..kk...",
    ".k..kk..k..",
    ".........r.",
    "r...r......",
]


def frond(a: Big, pts: Sequence[Pt], w: float, far: bool = False) -> None:
    """옻나무의 깃꼴 겹잎. 잎줄기 양쪽으로 작은 잎이 짝지어 붙는다"""
    ramp = MAPLE_FAR if far else MAPLE
    s = spline(pts, 16)
    n = len(s) - 1
    ln = sum(math.hypot(*(s[i + 1] - s[i])) for i in range(n))
    k = max(3, round(ln / 3.4))
    for i in range(1, k + 1):
        j = round(n * i / k)
        q, p = s[j], s[max(0, j - 3)]
        d = math.degrees(math.atan2(p[1] - q[1], q[0] - p[0]))
        g = w * (0.7 + 0.5 * math.sin(math.pi * min(1, i / k * 0.9 + 0.1)))
        if i == k:
            leaflet_red(a, tuple(q), d, g, ramp)
        else:
            leaflet_red(a, tuple(q), d - 62, g, ramp)
            leaflet_red(a, tuple(q), d + 62, g, ramp)
    a.line([tuple(q) for q in s], LACQ[4] if not far else LACQ[2])


def leaflet_red(a: Big, p: Pt, deg: float, ln: float, ramp: Ramp) -> None:
    a.limb([p, polar(p, deg, ln * 0.5), polar(p, deg, ln)], [0.7, 1.5, 0.5], ramp, sep=LACQ[0], full=True, bias=0.08)


def lac_brush(a: Big, hand: Pt, deg: float, back: float = 7, fore: float = 5, dry: float = 2.5, half: float = 3.4) -> Pt:
    """넓적한 옻솔. dry는 옻이 묻지 않은 털의 길이, half는 솔의 반폭. 붓끝 자리를 돌려준다"""
    h = polar(hand, deg, fore)
    a.limb([polar(hand, deg + 180, back), h], [1.2, 1.4], [DIRT[2], DIRT[4], DIRT[5]], sep=INK, full=True)
    n = polar((0, 0), deg + 90, half)
    e = polar(h, deg, 3.5 + dry)
    m = a.poly_mask([(h[0] + n[0] * 0.8, h[1] + n[1] * 0.8), (e[0] + n[0], e[1] + n[1]), polar(e, deg, 1.4), (e[0] - n[0], e[1] - n[1]), (h[0] - n[0] * 0.8, h[1] - n[1] * 0.8)])
    a.puff(m, [DIRT[3], DIRT[5], PAPER[3]], 3, sep=INK, full=True)
    wet = m & ((a.xx - h[0]) * (e[0] - h[0]) + (a.yy - h[1]) * (e[1] - h[1]) > dry * (3.5 + dry))
    paint(a, wet, LACQ[0])
    paint(a, wet & (a.xx < e[0] - 0.6), LACQ[1])
    a.limb([(h[0] + n[0] * 0.8, h[1] + n[1] * 0.8), (h[0] - n[0] * 0.8, h[1] - n[1] * 0.8)], [1.1, 1.1], [BRASS[1], BRASS[3]], sep=INK, full=True)
    return e


def pail(a: Big, x: float, y: float, rot: float = 0, h: float = 9) -> None:
    """옻이 넘쳐흐르는 나무통. (x, y)는 아가리 가운데, h는 깊이"""
    a.pose(rot, (x, y))
    m = a.shape([(x - 6, y), (x + 6, y), (x + 5, y + h), (x - 5, y + h)], False)
    a.puff(m, [DIRT[1], DIRT[2], DIRT[3], DIRT[4]], 5, sep=INK, full=True)
    for dx in (-2, 2):
        a.line([(x + dx * 1.1, y + 1), (x + dx, y + h)], DIRT[1], m)
    a.line([(x - 6, y + h - 3), (x + 6, y + h - 3)], STEEL[2], m)
    a.ell(x, y, 6.6, 2.2, [DIRT[3], DIRT[5]], sep=INK, full=True)
    a.ell(x, y, 5.2, 1.5, [LACQ[0]])
    a.px([(x - 3, y), (x - 2, y)], LACQ[3])
    # 흘러내린 옻
    a.limb([(x - 4, y + 1), (x - 4.2, y + 5)], [1.1, 1.3], TAR[:2])
    a.px([(x - 4.4, y + 5)], IV[2])
    a.pose()


def trunk(a: Big, top: Pt, low: Pt, r0: float = 6.6, r1: float = 7.6) -> np.ndarray:
    """옹이 진 나무 몸통과 옻이 묻은 앞치마"""
    (tx, ty), (lx, ly) = top, low
    m = a.limb([top, ((tx + lx) / 2, (ty + ly) / 2), low], [r0, r0 * 1.02, r1], BARK, sep=INK, full=True, bias=-0.04)
    # 세로로 튼 껍질
    for dx, y0, y1 in ((-4.6, -4, -1), (4.8, -3, 2), (5.4, 6, 10), (-5, 8, 12), (1.6, 10, 13), (-1.4, 11, 13), (0, -6, -4)):
        a.line([(tx + dx, ty + y0), (tx + dx, ty + y1)], ROCK[3], m)
    return m


def smock(a: Big, m: np.ndarray, x: float, y: float, h: float) -> None:
    """앞치마. m 안쪽에만 입힌다"""
    on = m & (a.yy >= y) & (a.yy <= y + h)
    idx = np.where(a.xx < x - 2, 3, np.where(a.xx < x + 4, 2, 1))
    a._put(on, idx, SMOCK)
    paint(a, on & (a.yy < y + 1), LACQ[2])
    # 튀어서 흘러내린 옻 얼룩
    for dx, dy, w, ln in ((-5, 2, 2, 2), (-4, 4, 1, 2), (2, 2, 2, 1), (1, 3, 4, 2), (2, 5, 2, 1), (2, 6, 1, 2)):
        paint(a, on & (a.xx >= x + dx) & (a.xx < x + dx + w) & (a.yy >= y + dy) & (a.yy < y + dy + ln), LACQ[0])


def twig_arm(a: Big, pts: Sequence[Pt], far: bool = False, fingers: Sequence[float] = (), grip: bool = False) -> None:
    ramp = BARK_FAR if far else BARK
    a.limb(pts, [2.2, 2, 1.7][: len(pts)], ramp, sep=INK, full=True)
    x, y = pts[-1]
    for t in fingers:
        a.limb([(x, y), polar((x, y), t, 4.6)], [1.1, 0.8], ramp, sep=INK, full=True)
    a.ell(x, y, 2.3, 2.2, ramp, sep=INK, full=True, bias=0.08)
    (sx, sy), (ex, ey) = pts[0], pts[1]
    a.limb([pts[0], (sx * 0.35 + ex * 0.65, sy * 0.35 + ey * 0.65)], [2.8, 2.9], SMOCK[:3] if far else SMOCK, sep=INK, full=True)


def feet(a: Big, x: float, y: float = 43.4, step: float = 0) -> None:
    """땅을 움켜쥔 뿌리 발"""
    for x0, x1, x2 in ((x + 4, x + 9 + step, x + 13 + step), (x - 4, x - 8 - step, x - 12 - step), (x, x + 1, x + 2)):
        a.limb([(x0, y - 4), (x1, y - 1), (x2, y)], [2.8, 2.1, 0.8], BARK, sep=INK, full=True)


def crown(a: Big, x: float, y: float, items: Sequence[tuple[float, float, float, bool]], w: float = 4.6) -> None:
    """붉은 잎 머리. (끝점까지의 x, y, 휘어 오르는 높이, 뒤쪽인지)"""
    for dx, dy, up, far in items:
        frond(a, [(x, y), (x + dx * 0.5, y + dy * 0.5 - up), (x + dx, y + dy)], w, far)


def lacquer(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        crown(a, 25, 17 + b, ((10, -7, 1, True), (-9, -7, 1, True), (12, -2 + b, 4, True)), 4.4)
        feet(a, 25)
        m = trunk(a, (25, 20.6 + b), (25, 38.4), 6.8, 7.8)
        smock(a, m, 25, 34 + b, 7)
        face(a, 23.6, 25 + b, GRUMPY_LOW if b else GRUMPY, SAP_C)
        # 잔가지 코
        a.limb([(23.4, 25.6 + b), (20.4, 26.8 + b)], [1.4, 0.9], BARK[2:], sep=ROCK[1], full=True)
        crown(a, 25, 16 + b, ((-15, 4 + b, 6, False), (13, -3, 4, False), (0, -7, 0, False)), 4.6)
        # 가까이 오지 말라고 손을 내젓는다
        twig_arm(a, [(19, 32 + b), (13, 34 + b), (8 - b, 29 + b)], False, (58 + b * 14, 92 + b * 14, 126 + b * 14, 172))
        pail(a, 39, 37, 0, 7)
        # 솔은 붉은 잎 앞으로 치켜든다
        lac_brush(a, (37.6, 29.6 + b), 74, 4, 6.4, 4.4, 2.6)
        a.line([(40, 15 + b), (40, 19 + b)], LACQ[0])
        twig_arm(a, [(31, 32 + b), (36, 34 + b), (37.6, 30 + b)])
    elif f == 2:
        # 통에 솔을 푹 담그고 웅크린다
        crown(a, 30, 17, ((7, -9, 1, True), (-8, -9, 1, True), (13, 8, 5, True)), 4.4)
        feet(a, 29)
        m = trunk(a, (29, 21), (29, 39), 6.8, 8)
        smock(a, m, 29, 32, 9)
        face(a, 27.4, 24.6, STEADY, SAP_C)
        crown(a, 29, 16, ((-14, 3, 6, False), (12, 2, 5, False), (0, -9, 0, False)), 4.6)
        lac_brush(a, (11, 26), -96, 8, 4)
        pail(a, 10, 34)
        twig_arm(a, [(23, 31), (18, 31), (12, 27)])
        twig_arm(a, [(35, 31), (30, 37), (18, 37)])
    elif f == 3:
        # 솔을 휘둘러 옻을 뿌린다
        crown(a, 26, 16, ((13, -4, 5, True), (-5, -8, 1, True), (14, 7, 6, True)), 4.4)
        twig_arm(a, [(35, 30), (39, 28), (41, 24)], True)
        pail(a, 39.4, 26, 14)
        feet(a, 29, 43.4, 2)
        a.pose(-14, (29, 42))
        m = trunk(a, (29, 18), (29, 38))
        a.pose()
        smock(a, m, 28, 32, 9)
        face(a, 23.6, 23.4, FLING, SAP_C, shear=-0.2)
        crown(a, 24, 15, ((-11, -2, 4, False), (13, -5, 4, False), (15, 2, 6, False), (2, -8, 0, False)), 4.6)
        lac_brush(a, (13, 28), 218, 6, 2)
        twig_arm(a, [(23, 31), (18, 33), (14, 28)])
    else:
        # 제 옻이 올라 온몸을 긁는다
        crown(a, 26, 17, ((10, -7, 1, True), (-9, -7, 1, True)), 4.4)
        a.limb([(29, 39), (35, 39), (38, 34)], [3, 2.4, 1.2], BARK, sep=INK, full=True)
        feet(a, 22)
        a.pose(9, (24, 42))
        m = trunk(a, (24, 20), (24, 38))
        a.pose()
        smock(a, m, 25, 33, 9)
        face(a, 25, 24.4, ITCHY, SAP_C)
        crown(a, 27, 16.4, ((-15, -3, 3, False), (14, -3, 3, False), (0, -9, 0, False)), 4.6)
        twig_arm(a, [(19, 32), (12, 30), (17, 23)], False, (20, 50, -10))
        twig_arm(a, [(32, 30), (38, 32), (32, 36)], False, (150, 180, 210))
    settle(a)
    if f == 3:
        def splat(b: Big) -> None:
            goo = [LACQ[0], LACQ[1], LACQ[2]]
            b.puff(b.shape([(19, 5), (10, 7), (4, 14), (1.6, 23), (4, 34), (10, 33), (8, 25), (9, 17), (13, 10)]), goo, 3)
            for q, r in (([(5, 32), (4, 36), (4, 40)], [1.4, 0.9, 1.4]), ([(3, 15), (1.6, 11)], [1.2, 1.2])):
                b.limb(q, r, goo)
            for x, y, r in ((5, 6, 1.8), (12, 3, 1.8), (9, 41, 1.8), (14, 38, 1.8)):
                b.ell(x, y, r, r, goo)
        over(a, splat)
        a.cv.dots([(8, 10), (7, 11), (6, 13), (4, 20), (4, 21), (5, 27)], IV[3])
    elif f == 4:
        for q in ([(8, 17), (6, 15)], [(7, 21), (4, 21)], [(42, 34), (45, 33)], [(41, 38), (44, 40)]):
            a.cv.line(q, IV[3])
        over(a, lambda b: leaflet_red(b, (41, 17), 40, 5, MAPLE))
        over(a, lambda b: leaflet_red(b, (3, 34), 60, 5, MAPLE))
    return a


# ================================================================ 까치살모사
PIE = [NIGHT[0], HAIR[0], NIGHT[1], NIGHT[2], NIGHT[3]]
PIE_LIT = [STEEL[2], STEEL[3], STEEL[4], WHITE]
PIT_C = {"k": INK, "y": BRASS[3], "w": WHITE, "r": RED[2]}
SNAKE_EYE = {
    "shrewd": ["www....", "..wwww.", "kkkkkk.", "yykkyy.", ".ykky.."],
    "count": ["www....", "..wwww.", ".......", "yyyyyy.", "......."],
    "wide": ["ww....", ".www..", "kyyyk.", "kykyk.", "kyyyk.", ".kkk.."],
    "hurt": ["ww....", ".wwk..", "..wwk.", ".wwk..", "ww...."],
}


def pied(t: Body, u: np.ndarray, v: np.ndarray, r: np.ndarray) -> Iterable[tuple[np.ndarray, Ramp]]:
    """까치처럼 검은 등에 굵은 흰 띠"""
    yield ((u + 3 + np.abs(v) * 0.25) % 13 < 4.4) & (r > 2), PIE_LIT


def abacus(a: Big, x: float, y: float, rot: float = 0, slide: int = 0, spill: int = 0) -> None:
    """작은 주판. slide는 튕긴 알의 자리, spill은 빠진 알의 수"""
    a.pose(rot, (x, y))
    m = a.shape([(x - 8, y - 5), (x + 8, y - 5), (x + 8, y + 5), (x - 8, y + 5)], False)
    a._sep(m, INK, True)
    paint(a, m, DIRT[4])
    a.poly([(x - 6.6, y - 3.6), (x + 6.6, y - 3.6), (x + 6.6, y + 3.6), (x - 6.6, y + 3.6)], HAIR[0])
    a.line([(x - 8, y + 5), (x + 8, y + 5), (x + 8, y - 5)], DIRT[2])
    n = 0
    for i, dx in enumerate((-5, -2, 1, 4)):
        a.line([(x + dx + 0.5, y - 3), (x + dx + 0.5, y + 3)], DIRT[2])
        for k in range(3):
            n += 1
            if n % 3 == 0 and n // 3 <= spill:
                continue
            up = -3 if (k == 0 or (i + slide) % 3 == k) else 0
            by = y + 3 - (2 - k) * 2 + up * (k == 0) * 0.34
            c = RED[2] if (i * 3 + k) % 4 == 0 else BRASS[3]
            a.line([(x + dx, by), (x + dx + 1, by)], c)
    a.line([(x - 6, y - 1), (x + 6, y - 1)], DIRT[3])
    a.pose()


def pit_head(a: Big, x: float, y: float, mood: str, gape: float = 0, rot: float = 0) -> None:
    """화살촉처럼 넓적한 머리. (x, y)는 머리 가운데, gape는 벌린 각도. 귀 자리에 붓을 꽂았다"""
    jaw = [(x - 11, y + 3), (x - 4, y + 6.6), (x + 4, y + 8), (x + 9, y + 5), (x + 8, y + 1), (x, y + 1)]
    # 목 쪽 축을 따라 아래턱만 돌린다
    a.pose(rot + (-gape if gape else 0), (x + 6, y + 3))
    if gape:
        m = a.puff(a.shape(jaw), PIE_LIT, 4, sep=INK, full=True)
        a.limb([(x - 8, y + 3.6), (x - 2, y + 4), (x + 5, y + 3)], [1.6, 2.4, 2.6], [RED[0], RED[1], ROSE[1]], clip=m)
        a.limb([(x - 7.6, y + 3), (x - 7.8, y + 0.4)], [1, 0.5], [IV[2], WHITE], sep=INK, full=True)
    else:
        a.puff(a.shape(jaw), PIE_LIT, 4, sep=INK, full=True)
    a.pose(rot, (x + 6, y + 3))
    if gape:
        # 입안
        a.pose(rot - gape * 0.5, (x + 6, y + 3))
        a.ell(x + 2, y + 3, 5, 3.4, [RED[0]])
        a.pose(rot, (x + 6, y + 3))
        for dx, ln in ((-9.6, 6), (-6, 5)):
            a.limb([(x + dx, y + 2), (x + dx + 0.6, y + 2 + ln)], [1.3, 0.5], [IV[2], WHITE], sep=INK, full=True)
    top = a.shape([(x - 12.6, y + 1), (x - 11, y - 2.6), (x - 5, y - 6), (x + 2, y - 8), (x + 9, y - 6.6), (x + 12, y - 1), (x + 9, y + 3.4), (x, y + 3), (x - 10, y + 3.6)])
    m = a.puff(top, PIE, 6, sep=INK, full=True, bias=0.06)
    # 흰 뺨 띠와 열을 느끼는 콧구멍
    a.limb([(x - 1, y + 2.6), (x + 5, y + 1.4), (x + 11, y - 1)], [0.9, 1.5, 1.7], PIE_LIT, clip=m)
    a.px([(x - 11, y - 0.6)], IV[2])
    a.stamp(x - 8, y - 1, [(0, 0), (1, 0)], INK)
    face(a, x - 1.6, y - 2.4, SNAKE_EYE[mood], PIT_C)
    a.pose()


def quill(a: Big, x: float, y: float, deg: float) -> None:
    """머리에 꽂은 붓"""
    a.limb([(x, y), polar((x, y), deg, 7)], [0.9, 0.9], [DIRT[2], DIRT[4]], sep=INK, full=True)
    t = polar((x, y), deg, 7)
    a.limb([t, polar(t, deg, 2), polar(t, deg, 5)], [1.5, 1.7, 0.5], [IV[1], IV[3]], sep=INK, full=True)
    a.px([polar(t, deg, 4), polar(t, deg, 5)], INK)


def pitviper(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        k = [Knot(9, 25 + b, 12, 1, (0, 1, -0.4)), Knot(4.6, 30, 12, 2, (0, 1, -0.4)), Knot(7, 37, 12, 3, (0, 1, -0.4))]
        k += [ring(25, 39, 14, 4.8, d, roll=-2.6) for d in (140, 100, 60, 20, -20, -60, -100, -140, -180)]
        k += [ring(27, 35, 9, 5, d, roll=-1.6) for d in (150, 90, 30)]
        k += way([(37, 29 + b), (35, 21 + b), (29, 16 + b)], [5, 5, 4.6], (4, 3, 4), (-0.9, 0.2, 0.5))
        Body(a, k).skin(PIE, PIE_LIT, pied)
        quill(a, 30, 11 + b, 20)
        pit_head(a, 19, 15 + b, "count" if b else "shrewd")
        abacus(a, 14, 33, -8, b)
    elif f == 2:
        # 몸을 뒤로 당겨 입을 벌리고 꼬리 끝으로 주판알을 튕긴다
        k = [Knot(13, 22, 12, 1, (0, 1, -0.4)), Knot(6, 24, 12, 1.8, (0, 1, -0.4)), Knot(3.6, 32, 12, 2.6, (0, 1, -0.4)), Knot(8, 38, 12, 3.2, (0, 1, -0.4))]
        k += [ring(26, 39, 14, 4.8, d, roll=-2.6) for d in (140, 100, 60, 20, -20, -60, -100, -140, -180)]
        k += [ring(28, 35, 9, 5, d, roll=-1.6) for d in (150, 90, 30)]
        k += way([(39.6, 28), (39.6, 19), (34, 14)], [5, 5, 4.6], (4, 3, 4), (-0.9, 0.2, 0.5))
        Body(a, k).skin(PIE, PIE_LIT, pied)
        quill(a, 32, 11, 26)
        pit_head(a, 23.6, 14.6, "wide", 26, 14)
        abacus(a, 17, 32, -14, 2)
    elif f == 3:
        # 일곱을 다 세고 크게 문다
        k = [Knot(40, 14, 4, 1, (0, 1, -0.4)), Knot(43.4, 20, 4, 1.8, (0, 1, -0.4)), Knot(42.6, 27, 2, 2.8, (0, 1, -0.4))]
        k += [ring(33, 39.6, 9, 4.6, d, roll=-1.6) for d in (-30, 30, 90, 150, 210)]
        k += way([(33, 32), (36, 24), (31, 16), (22, 15)], [4.8, 5, 5, 4.6], (8, 8, 8, 8), (-0.6, 0.8, 0.2))
        Body(a, k).skin(PIE, PIE_LIT, pied)
        abacus(a, 36, 12, 16, 1)
        quill(a, 19, 13, 40)
        pit_head(a, 14, 19, "wide", 44, 6)
    else:
        # 셈이 틀려 제 몸에 매듭이 진다
        k = [Knot(42, 24, 8, 1, (0, 1, -0.4)), Knot(43, 31, 8, 2.2, (0, 1, -0.4)), Knot(39, 38, 8, 3.4, (0, 1, -0.4))]
        k += [Knot(x, y, z, r, (0, 1, -1.6)) for x, y, z, r in ((30, 41, 9, 4.6), (18, 40, 6, 4.8), (11, 34, 0, 4.8), (17, 28, -5, 4.8), (27, 31, -2, 4.8), (32, 36, 14, 4.8), (25, 35, 18, 4.8), (21, 27, 8, 4.6), (24, 20, 3, 4.4))]
        Body(a, k).skin(PIE, PIE_LIT, pied)
        quill(a, 34, 14, 40)
        pit_head(a, 24, 16, "hurt", 24, -10)
    settle(a)

    def beads(b: Big, pts: Sequence[Pt]) -> None:
        for i, (x, y) in enumerate(pts):
            b.ell(x, y, 1.6, 1.3, [BRASS[1], BRASS[3]] if i % 3 else [RED[1], RED[3]])

    if f == 2:
        over(a, lambda b: beads(b, ((10, 12), (4, 15))))
        a.cv.line([(12, 16), (13, 18)], IV[3]).line([(6, 19), (7, 20)], IV[3])
    elif f == 3:
        for q in ([(2, 6), (4, 9)], [(8, 3), (9, 6)], [(1, 38), (4, 36)]):
            a.cv.line(q, WHITE)
    elif f == 4:
        over(a, lambda b: abacus(b, 10, 10, -38, 0, 3))
        over(a, lambda b: beads(b, ((29, 4), (42, 14), (5, 23), (45, 20), (3, 28))))
    return a


# ================================================================ 산삼 잎
def mound(a: Big, x: float, y: float, w: float, h: float, seed: int = 2, hole: float = 0) -> np.ndarray:
    """갓 판 흙무더기. 흙덩이와 잔돌이 섞였다. hole은 가운데 구덩이의 반폭"""
    pts = [(x - w, y), (x - w * 0.86, y - h * 0.4), (x - w * 0.5, y - h * 0.82), (x - w * 0.1, y - h), (x + w * 0.4, y - h * 0.86), (x + w * 0.82, y - h * 0.46), (x + w, y)]
    m = a.shape([*pts, (x, y + h * 0.3)]) & (a.yy < y)
    a.puff(m, SOIL, h * 0.8, sep=INK, full=True, bias=0.02)
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(m & (a.yy > y - h * 0.8))
    for _ in range(max(4, len(xs) // 26)):
        i = int(rng.integers(len(xs)))
        c = [DIRT[4], DIRT[0], DIRT[1]][int(rng.integers(3))]
        paint(a, m & (np.abs(a.yy - ys[i]) < 1) & (a.xx >= xs[i]) & (a.xx < xs[i] + 2), c)
    if hole:
        a.ell(x, y - h * 0.72, hole, hole * 0.34, [DIRT[3], DIRT[3]], sep=INK, full=True)
        a.ell(x, y - h * 0.7, hole * 0.86, hole * 0.24, [INK])
    return m


def clods(a: Big, items: Sequence[tuple[float, float, float]]) -> None:
    for x, y, r in items:
        r = max(r, 1.9)  # 더 작으면 외곽선이 마름모로 보인다
        a.ell(x, y, r, r * 0.86, SOIL[1:], sep=INK, full=True, bias=0.06)


def plant(a: Big, x: float, y: float, k: float, sway: float = 0, droop: float = 0, lift: float = 0) -> None:
    """땅 위로 나온 산삼. droop은 잎이 처진 각도, lift는 잎자루가 선 각도"""
    top = (x + sway * 0.6, y - 9 * k)
    a.limb([(x, y), ((x + top[0]) / 2 + 0.4, (y + top[1]) / 2), top], [1.4, 1.1, 1], [LEAF[2], LEAF[3], LEAF[4]], sep=INK, full=True)
    for d, r, ramp in ((58, 4.6, GREEN_FAR), (122, 4.6, GREEN_FAR), (22, 7, GREEN), (158, 7, GREEN)):
        e = d + (lift if d < 90 else -lift)
        p = polar(top, e, r * k)
        aim = e - (18 + droop if d < 90 else -18 - droop)
        palmate(a, top, (p[0] + sway * 0.3, p[1]), aim, 9.4 * k, 2 * k, ramp, LEAF[4] if ramp is GREEN else None, 40, 0)
    berries(a, top[0] + sway * 0.3, top[1] - 5.4 * k, 2 * k, ((-1, 0.4), (1, 0.4), (0, -0.8), (0, 0.9)))


def sprout(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        mound(a, 24, 45, 14, 7)
        plant(a, 24, 39, 0.88, -1 if f == 0 else 1.6, f * 6)
    elif f == 2:
        # 잎을 움츠려 모으고 덜덜 떤다
        mound(a, 24, 45, 14, 8, 2)
        x, top = 24, (24.6, 29)
        a.limb([(x, 39), (x - 1.4, 35), (x + 1.2, 32), top], [1.4, 1.1, 1.1, 1], [LEAF[2], LEAF[3], LEAF[4]], sep=INK, full=True)
        for s in (-1, 1):
            palmate(a, top, (24.6 + s * 3, 27), 90 - s * 4, 9, 1.8, GREEN_FAR, None, 14)
        for s in (-1, 1):
            palmate(a, top, (24.6 + s * 5, 28), 90 - s * 22, 9.4, 2, GREEN, LEAF[4], 24, 0)
        berries(a, 24.6, 27, 2, ((-1, 0.4), (1, 0.4), (0, -0.8), (0, 0.9)))
        clods(a, [(12, 39.6, 1.5), (36, 40, 1.5)])
    elif f == 3:
        # 옻빛 가루가 뒤에서 한 덩이로 피어오른다. 낱낱이 흩으면 열매나 돌로 보인다
        lobes = ((26, 13, 6.4), (15, 17, 5.4), (36, 18, 5.6), (7, 26, 4.4), (42, 27, 4), (9, 34, 5), (38, 35, 4.6), (24, 26, 14))
        cloud = np.any([np.hypot(a.xx - x, a.yy - y) <= r for x, y, r in lobes], 0)
        a.puff(cloud, [LACQ[2], LACQ[3], LACQ[4]], 6, bias=0.1)
        for x, y, r in lobes[:-1]:
            a.line([polar((x, y), t, r - 2) for t in (30, 0, -40, -80)], LACQ[2], cloud)
        rng = np.random.default_rng(11)
        paint(a, cloud & (rng.random(cloud.shape) < 0.07), LACQ[1])
        mound(a, 24, 45, 14, 7)
        plant(a, 25, 39, 1, -2, -20, -10)
    else:
        mound(a, 24, 45, 16, 8, 2, 7)
        clods(a, [(7, 42, 2), (41, 42.4, 1.6)])
    settle(a)
    if f == 2:
        for x, y in ((8, 20), (36, 18), (5, 29), (39, 28)):
            sweat(a.cv, x, y)
        for q in ([(14, 24), (12, 26), (14, 28), (12, 30)], [(35, 25), (37, 27), (35, 29), (37, 31)]):
            a.cv.line(q, WHITE)
    elif f == 3:
        a.cv.dots([(2, 14), (4, 10), (9, 6), (15, 4), (17, 5), (33, 4), (34, 6), (39, 6), (41, 9), (44, 10), (46, 15), (1, 22), (46, 21), (5, 12), (6, 15), (3, 18), (44, 18)], LACQ[4])
    elif f == 4:
        def torn(b: Big) -> None:
            palmate(b, (31, 26), (34, 21), 52, 8.6, 1.9, GREEN, LEAF[4], 40)
            palmate(b, (15, 22), (13, 17), 130, 8, 1.8, GREEN, LEAF[4], 40)
        over(a, torn)
        over(a, lambda b: berries(b, 24, 24, 1.9, ((-0.9, 0.3), (0.9, 0.3), (0, -0.9))))
        over(a, lambda b: clods(b, [(18, 31, 1.6), (31, 33, 1.3), (10, 33, 1.3)]))
    return a


MOBS: dict[str, Callable[[int], Big]] = {"rootling": rootling, "bellflower": bellflower, "lacquer": lacquer, "pitviper": pitviper, "sprout": sprout}


# ================================================================ 천 년 산삼
KW, KH = 112, 112
OLD = [DIRT[2], DIRT[3], DIRT[5], PAPER[3], GLOW]
OLD_FAR = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
# 먼 쪽 팔다리와 섞이지 않게 수염은 잿빛이다
WISP = [ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
STRAW = [DIRT[1], DIRT[2], DIRT[4], DIRT[5]]
KING_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "hide", "pulled")
ELDER_C = {"k": INK, "w": WHITE, "l": DIRT[4], "d": DIRT[2], "e": IV[2]}
LOOK = {
    "wary": ["kkkkkkkk", "llllllll", "kkkkkkkk", "wkkkwwww", "wkkkwwwe", "wkkkwwwe", ".wwwwee."],
    "doze": ["kkkkkkkk", "llllllll", "llllllll", "kkkkkkkk", "wkkkwwwe", "wkkkwwwe", ".wwwwee."],
    "keen": ["kk......", "llkkk...", "wllllkkk", "wkkkllkk", "wkkkwwwe", ".wwwwee."],
    "keen_r": ["......kk", "...kkkll", "kkkllllw", "kkkkllww", "wkkkwwwe", ".wwwwee."],
    "hurt": ["kk.....", ".kkkk..", "...kkkk", "...kkkk", ".kkkk..", "kk....."],
    "dizzy": ["..kkkkk..", ".kwwwwwk.", "kwwkkkwwk", "kwkwwwkwk", "kwkwkwkwk", "kwkwkkkwk", "kwwkwwwwk", ".kwwkkkk.", "..kkkkk.."],
}


def gnarl(a: Big, pts: Sequence[Pt], r: Sequence[float], far: bool = False, every: float = 7, seed: int = 0) -> np.ndarray:
    """구불구불한 뿌리. 굽이마다 마디 주름이 지고 군데군데 잔뿌리가 난다"""
    ramp = OLD_FAR if far else OLD
    s = spline([(*p, q) for p, q in zip(pts, r, strict=True)], 24)
    step = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s[:, :2], axis=0).T))])
    spots = [int(np.searchsorted(step, d)) for d in np.arange(every, step[-1] - 3, every)]
    normal = []
    for i in spots:
        (x0, y0), (x1, y1) = s[max(0, i - 2), :2], s[min(len(s) - 1, i + 2), :2]
        n = math.hypot(x1 - x0, y1 - y0) or 1
        normal.append((-(y1 - y0) / n, (x1 - x0) / n))
    for j, (i, (nx, ny)) in enumerate(zip(spots, normal)):
        if (j + seed) % 2:
            continue
        x, y, q = s[i]
        k = 1 if (j // 2 + seed) % 2 else -1
        a.limb([(x + nx * k * q * 0.7, y + ny * k * q * 0.7), (x + nx * k * (q + 3), y + ny * k * (q + 3) - 1), (x + nx * k * (q + 5), y + ny * k * (q + 5) + 1.6)], [1.2, 0.9, 0.4], ramp[:4], sep=INK, full=True)
    m = a.limb(pts, r, ramp, sep=INK, full=True, bias=0.02)
    for j, (i, (nx, ny)) in enumerate(zip(spots, normal)):
        x, y, q = s[i]
        if q < 2.4:
            continue
        lo, hi = (-1, 0.2) if j % 2 else (-0.3, 1)
        g = a.wedge([(x + nx * q * lo, y + ny * q * lo), (x + nx * q * hi, y + ny * q * hi)], 0.7, 0.5) & m
        a.tone(g, ramp, -1)
    return m


def toes(a: Big, x: float, y: float, items: Sequence[tuple[float, float]], far: bool = False, r: float = 2) -> None:
    """발끝에서 갈라진 잔뿌리"""
    for d, ln in items:
        mid = polar((x, y), d, ln * 0.55)
        a.limb([(x, y), mid, polar(mid, d - 14 if d < 90 else d + 14, ln * 0.5)], [r, r * 0.7, 0.5], OLD_FAR if far else OLD, sep=INK, full=True)


def fist(a: Big, x: float, y: float, fingers: Sequence[float], far: bool = False, r: float = 3.8, ln: float = 8) -> None:
    """뿌리 손. fingers는 손가락이 향하는 쪽"""
    ramp = OLD_FAR if far else OLD
    for t in fingers:
        mid = polar((x, y), t, ln * 0.6)
        a.limb([(x, y), mid, polar(mid, t + 16, ln * 0.45)], [2, 1.5, 0.6], ramp, sep=INK, full=True)
    a.ell(x, y, r, r * 0.94, ramp, sep=INK, full=True, bias=0.06)


def homi(a: Big, hand: Pt, deg: float, back: float = 6, fore: float = 8, flip: int = 1) -> None:
    """심마니가 버리고 간 호미. deg는 날 쪽, flip은 날이 꺾이는 쪽"""
    neck = polar(hand, deg, fore)
    a.limb([polar(hand, deg + 180, back), neck], [2, 1.8], [DIRT[1], DIRT[3], DIRT[4]], sep=INK, full=True)
    e1 = polar(neck, deg, 6)
    e2 = polar(e1, deg + 62 * flip, 5)
    a.limb([neck, e1, e2], [1.2, 1.2, 1.2], STEEL[1:4], sep=INK, full=True)
    d = deg + 118 * flip
    tip, u = polar(e2, d, 13), polar((0, 0), d + 90, 1)
    m = a.shape([(e2[0] + u[0] * 4.6, e2[1] + u[1] * 4.6), tip, (e2[0] - u[0] * 4.6, e2[1] - u[1] * 4.6)], False)
    a.puff(m, STEEL[1:], 4, sep=INK, full=True, bias=0.04)
    a.line([e2, polar(e2, d, 9)], STEEL[1], m)


def mangtae(a: Big, x: float, y: float, k: float = 1, rot: float = 0) -> None:
    """새끼로 엮은 망태. (x, y)는 가운데"""
    keep = a.ang, a.piv, a.off
    if rot:
        a.pose(rot, (x, y))
    a.ell(x, y - 9 * k, 9 * k, 3.4 * k, [DIRT[0], DIRT[1]], sep=INK, full=True)
    m = a.puff(a.shape([(x - 10 * k, y - 8 * k), (x - 5 * k, y - 6.4 * k), (x + 5 * k, y - 6.4 * k), (x + 10 * k, y - 8 * k), (x + 12 * k, y + 2 * k), (x + 7 * k, y + 10 * k), (x - 7 * k, y + 10 * k), (x - 12 * k, y + 2 * k)]), STRAW, 6, sep=INK, full=True)
    x0, y0 = a.at(x, y)
    c, s = math.cos(a.ang), math.sin(a.ang)
    u, v = (a.xx - x0) * c + (a.yy - y0) * s, -(a.xx - x0) * s + (a.yy - y0) * c
    # 그물코
    net = m & (((u + v + 60) % 6 < 1.2) | ((u - v + 60) % 6 < 1.2)) & (v > -5 * k)
    a.tone(net, STRAW, -1)
    a.limb([(x - 10 * k, y - 8 * k), (x, y - 5.4 * k), (x + 10 * k, y - 8 * k)], [1.7] * 3, STRAW, sep=INK, full=True)
    a.ang, a.piv, a.off = keep


def wisps(a: Big, items: Sequence[Sequence[Pt]], w: float = 1.9, ramp: Ramp = WISP) -> None:
    """잔뿌리 수염과 눈썹 가닥"""
    for q in items:
        n = len(q) - 1
        a.limb(q, [w * (1 - 0.72 * i / n) for i in range(n + 1)], ramp, sep=INK, full=True, bias=0.08)


def elder_beard(a: Big, x: float, y: float, sway: float = 0, ln: float = 30, lift: float = 0) -> None:
    """배꼽까지 늘어진 잔뿌리 수염. 아래가 다섯 가닥으로 갈라진다"""
    def on(dx: float, k: float) -> Pt:
        return (x + dx + sway * k, y + ln * k - lift * k * k)

    edge = ((10, -0.06), (11, 0.3), (12.4, 0.62), (7.6, 0.54), (6.6, 0.86), (3, 0.72), (0.4, 1.06), (-2.6, 0.74), (-6, 0.9), (-7, 0.55), (-12, 0.66), (-10.6, 0.3), (-10, -0.06))
    m = a.puff(a.shape([on(*p) for p in edge], False), WISP, 5, sep=INK, full=True, bias=0.04)
    for q in (((-6, 0), (-6.6, 0.3), (-7, 0.56)), ((-2, 0), (-2.4, 0.4), (-2.6, 0.74)), ((2.6, 0), (3, 0.4), (3, 0.72)), ((6.6, 0), (7.4, 0.3), (7.6, 0.54))):
        a.line([on(*p) for p in q], WISP[0], m)
        a.line([on(p[0] - 2, p[1] + 0.06) for p in q[:2]], WISP[3], m)


def ginseng_head(a: Big, x: float, y: float, mood: str, mouth: str = "", sway: float = 0, ln: float = 30, lift: float = 0, brow: float = 0) -> None:
    """얼굴에 얹는 것들. (x, y)는 두 눈 사이. brow는 눈썹이 치켜 올라간 높이"""
    if mouth == "open":
        m = a.shape([(x - 9, y + 11), (x + 5, y + 11), (x + 4, y + 17), (x - 2, y + 20), (x - 8, y + 17)])
        a._sep(m, INK, True)
        paint(a, m, RED[0])
        a.ell(x - 2, y + 18, 4, 2.4, [ROSE[1], ROSE[2]], clip=m)
    # 콧수염
    for out in (-1, 1):
        up = 4 if mouth else 0
        wisps(a, [[(x - 2 + out * 1.6, y + 9.4), (x - 2 + out * 8, y + 11 - up * 0.6), (x - 2 + out * 13 + sway * 0.3, y + 16 - up), (x - 2 + out * 15 + sway * 0.4, y + 22 - up * 2 - lift * 0.4)]], 2.4)
    # 울퉁불퉁한 뿌리 코
    a.limb([(x - 1, y + 3), (x - 4, y + 6.4)], [2.6, 3.8], OLD, sep=INK, full=True, bias=0.1)
    a.ell(x - 6, y + 7, 1.6, 1.2, [ROSE[2]])
    for dx, side in ((-8, 0), (6, 1)):
        rows = LOOK["keen_r"] if side and mood == "keen" else LOOK[mood]
        if side and mood == "hurt":
            rows = [r[::-1] for r in rows]
        face(a, x + dx, y, rows, ELDER_C)
    if mood != "dizzy":
        for out, dx in ((-1, -5), (1, 4)):
            wisps(a, [[(x + dx, y - 4.4 - brow * 0.3), (x + dx + out * 6, y - 7 - brow), (x + dx + out * 11, y - 4 - brow), (x + dx + out * 14 + sway * 0.4, y + 3 - brow * 1.4), (x + dx + out * 13 + sway * 0.6, y + 11 - brow * 1.6)]], 2.5)


Ray = tuple[float, float, float, bool]
CROWN: Sequence[Ray] = ((60, 9, 40, True), (120, 9, 140, True), (90, 8, 90, True), (24, 14, -8, False), (156, 14, 188, False))


def king_crown(a: Big, x: float, y: float, rays: Sequence[Ray] = CROWN, stalk: float = 6, lean: float = 0, size: float = 15, bunch: Pt | None = None) -> None:
    """산삼 잎과 열매 뭉치. rays는 (잎자루 각도, 길이, 잎이 향하는 각도, 뒤쪽인지)"""
    top = (x + lean, y - stalk)
    for d, r, aim, far in rays:
        ln = size * (0.8 if far else 1)
        palmate(a, top, polar(top, d, r), aim, ln, size * 0.225, GREEN_FAR if far else GREEN, LEAF[2] if far else LEAF[4], 40, 5)
    a.limb([(x, y + 3), ((x * 2 + top[0]) / 3 - 0.6, y - stalk * 0.4), top], [3, 2.2, 2], [LEAF[1], LEAF[2], LEAF[3], LEAF[4]], sep=INK, full=True)
    bx, by = bunch or (top[0], top[1] - 6)
    berries(a, bx, by, 3, ((-1.5, 0.5), (1.5, 0.5), (-0.8, -0.8), (0.8, -0.8), (-0.8, 1.5), (0.9, 1.5), (0, 0.3)))


def ginseng(a: Big, x: float, y: float) -> np.ndarray:
    """머리에서 엉덩이까지 한 뿌리. (x, y)는 두 눈 사이"""
    pts = [(x, y - 13), (x, y - 5), (x + 0.4, y + 9), (x + 1.4, y + 22), (x + 1, y + 35), (x + 0.6, y + 43)]
    m = a.limb(pts, [7, 14, 12.4, 15.4, 12.6, 11], OLD, sep=INK, full=True, bias=0.04)
    for dy, w, k in ((-16, 5, 1), (-12.4, 9, 1), (-9, 7, 0.8)):
        a.fold([(x - w, y + dy - 0.6), (x - 1, y + dy + 1.4), (x + w, y + dy - 0.4)], m, OLD, k)
    for p0, p1, p2 in (((-13, 24), (-8, 26), (-4, 25)), ((16, 20), (11, 23), (6, 22)), ((13, 32), (8, 34), (3, 33)), ((-12, 34), (-8, 36), (-5, 35))):
        a.fold([(x + p0[0], y + p0[1]), (x + p1[0], y + p1[1]), (x + p2[0], y + p2[1])], m, OLD, 1)
    for dx, dy in ((9, 14), (-10, 30), (10, 38)):
        a.ell(x + dx, y + dy, 1.8, 1.5, OLD[1:], sep=OLD[1], full=True)
    return m


def thread(a: Big, x: float, y: float, m: np.ndarray, sway: float = 0) -> None:
    """달아나지 못하게 묶었다가 끊긴 붉은 실과 엽전"""
    a.limb([(x - 14, y - 1), (x - 5, y + 2), (x + 6, y + 2), (x + 15, y - 1)], [1.6] * 4, RED[1:], sep=INK, full=True, clip=m)
    for q in ([(x - 8, y + 2), (x - 11 + sway, y + 8), (x - 8 + sway, y + 14)], [(x - 7, y + 2), (x - 5 + sway, y + 8), (x - 6 + sway, y + 12)]):
        a.limb(q, [1.3, 1.2, 1], RED[1:], sep=INK, full=True)
    a.ell(x - 7.6, y + 2.6, 3.6, 3.4, BRASS, sep=INK, full=True)
    cx, cy = a.ip(x - 7.6, y + 2.6)
    a.cv.rect(cx, cy, 2, 2, INK)


def strap(a: Big, x: float, y: float, m: np.ndarray) -> None:
    """어깨에서 허리로 가로지른 망태 끈"""
    a.limb([(x - 12, y + 15), (x + 1, y + 26), (x + 14, y + 38)], [1.7] * 3, STRAW, sep=INK, full=True, clip=m)


def king(name: str) -> Big:
    a = Big(KW, KH)
    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        x, y = 56, 46 + b
        gnarl(a, [(x - 12, y + 20), (32, 74 + b), (24, 78 + b), (21, 70 + b)], [5.4, 4.6, 3.8, 3.2], True, 8, 1)
        homi(a, (21, 67 + b), 98, 8, 8, 1)
        fist(a, 21, 67 + b, (150, 190), True, 4, 5)
        mangtae(a, 84, 82 + b)
        toes(a, 42, 104, ((180, 13), (200, 9), (-20, 9)), True)
        gnarl(a, [(50, 88 + b), (39, 92), (37, 99), (42, 105)], [7.4, 6, 4.6, 3], True, 7, 0)
        toes(a, 70, 104, ((186, 12), (-4, 15), (-24, 9), (206, 8)))
        gnarl(a, [(63, 88 + b), (75, 92), (77, 99), (70, 105)], [8, 6.4, 5, 3.2], False, 7, 1)
        m = ginseng(a, x, y)
        strap(a, x, y, m)
        thread(a, x, y + 40, m, b)
        elder_beard(a, x - 2, y + 13, b * 1.6, 27)
        ginseng_head(a, x, y, "doze" if b else "wary", sway=b)
        # 수염을 쓰다듬는다
        gnarl(a, [(x + 13, y + 20), (x + 23, y + 26), (x + 18, y + 33), (x + 9, y + 31)], [6, 5.2, 4.4, 3.4], False, 8, 0)
        fist(a, x + 7, y + 30, (150, 178, 206), False, 4, 7)
        king_crown(a, x, y - 18, lean=b)
    elif name == "ready":
        # 한 다리를 용수철처럼 감아올린다
        x, y = 66, 50
        gnarl(a, [(x + 12, y + 20), (90, 66), (98, 56), (94, 46)], [5.4, 4.8, 4, 3.2], True, 8, 0)
        fist(a, 94, 44, (60, 90, 120), True, 4, 7)
        mangtae(a, 93, 86)
        toes(a, 74, 104, ((186, 13), (-4, 15), (-24, 9), (206, 8)))
        gnarl(a, [(70, 90), (80, 95), (80, 101), (74, 105)], [8, 6.4, 5, 3.4], False, 7, 1)
        a.pose(8, (68, 92))
        m = ginseng(a, x, y)
        strap(a, x, y, m)
        thread(a, x, y + 40, m, 4)
        elder_beard(a, x - 2, y + 13, 9, 27, 3)
        ginseng_head(a, x, y, "keen", sway=6)
        king_crown(a, x, y - 18, lean=3)
        a.pose()
        coil = [(34 + math.cos(t) * r * 1.08, 80 + math.sin(t) * r) for t, r in ((math.radians(-40 - i * 40), 14.6 - i * 0.86) for i in range(15))]
        gnarl(a, [(62, 88), (54, 82), *coil], [8, 7, *[6 - 0.3 * i for i in range(15)]], False, 7, 0)
        gnarl(a, [(x - 13, y + 20), (42, 64), (34, 58), (27, 52)], [6, 5, 4.2, 3.4], False, 8, 1)
        fist(a, 25, 50, (110, 145, 180), False, 4, 8)
    elif name == "strike":
        # 뿌리 다리를 길게 뻗어 걷어찬다
        gnarl(a, [(78, 70), (92, 70), (100, 62), (98, 51)], [5.4, 4.6, 3.8, 3], True, 8, 0)
        fist(a, 98, 49, (50, 90, 130), True, 3.8, 7)
        mangtae(a, 92, 88, 0.94, -14)
        toes(a, 74, 104, ((186, 13), (-4, 15), (-24, 9), (206, 8)))
        gnarl(a, [(68, 88), (76, 94), (78, 100), (73, 105)], [8, 6.4, 5, 3.4], False, 7, 1)
        a.pose(15, (64, 90))
        m = ginseng(a, 63, 48)
        strap(a, 63, 48, m)
        thread(a, 63, 88, m, 6)
        elder_beard(a, 61, 61, 15, 27, 6)
        ginseng_head(a, 63, 48, "keen", "open", 10, brow=2)
        king_crown(a, 63, 30, lean=3)
        a.pose()
        toes(a, 13, 63, ((140, 11), (172, 11), (205, 11), (238, 9), (106, 8)), False, 2.6)
        gnarl(a, [(62, 88), (48, 86), (35, 76), (24, 70), (13, 63)], [8.6, 7.8, 7, 6, 4.6], False, 7, 0)
        gnarl(a, [(60, 68), (50, 72), (42, 65), (41, 56)], [6, 5, 4.2, 3.2], False, 8, 1)
        fist(a, 41, 54, (70, 100, 130), False, 3.8, 7)
    elif name == "cast":
        # 머리부터 땅속으로 파고든다. 다리만 버둥거린다
        mangtae(a, 97, 97, 0.94, 10)
        dirt = a.yy < 106
        m = a.limb([(57, 72), (57, 80), (56, 104)], [12, 13.4, 16], OLD, sep=INK, full=True, bias=0.04, clip=dirt)
        for q in ([(45, 86), (52, 88), (57, 87)], [(70, 92), (64, 94), (59, 93)]):
            a.fold(q, m, OLD, 1)
        gnarl(a, [(50, 74), (41, 62), (44, 48), (34, 34)], [9, 7, 5.6, 4], True, 7, 0)
        toes(a, 34, 34, ((80, 13), (112, 14), (150, 12), (185, 9)), True)
        gnarl(a, [(63, 74), (76, 64), (74, 49), (86, 38)], [9.6, 7.4, 5.8, 4.2], False, 7, 1)
        toes(a, 86, 38, ((95, 12), (62, 15), (28, 14), (-8, 10)))
        thread(a, 57, 79, m, 0)
        for q, r in (([(41, 101), (32, 92), (22, 90), (16, 96)], (4.8, 4.6, 4, 3)), ([(72, 101), (78, 96), (82, 92)], (4.8, 4.4, 3.4))):
            gnarl(a, q, r, False, 8, 0)
        fist(a, 15, 97, (200, 235, 270), False, 3.8, 7)
        for q in ((22, 109, 19, 10, 5), (84, 109, 21, 11, 7)):
            mound(a, *q)
        mound(a, 54, 109, 32, 11, 9)
    elif name == "hurt":
        x, y = 62, 48
        gnarl(a, [(x - 12, y + 20), (36, 62), (28, 54), (30, 44)], [5.4, 4.6, 3.8, 3.2], True, 8, 1)
        fist(a, 30, 42, (60, 95, 130, 165), True, 3.8, 8)
        mangtae(a, 92, 78, 1, -24)
        gnarl(a, [(54, 88), (42, 90), (32, 86), (26, 78)], [7.6, 6.2, 5, 3.4], True, 7, 0)
        toes(a, 26, 78, ((80, 10), (115, 11), (150, 11), (190, 9)), True)
        toes(a, 70, 104, ((186, 13), (-4, 15), (-24, 9), (206, 8)))
        gnarl(a, [(66, 88), (76, 93), (77, 99), (70, 105)], [8, 6.4, 5, 3.4], False, 7, 1)
        a.pose(11, (66, 92))
        m = ginseng(a, x, y)
        strap(a, x, y, m)
        thread(a, x, y + 40, m, 6)
        elder_beard(a, x - 2, y + 15, -8, 26, 8)
        ginseng_head(a, x, y, "hurt", "open", -6, brow=4)
        king_crown(a, x, y - 18, ((50, 9, 14, True), (124, 9, 150, True), (86, 8, 74, True), (14, 14, -40, False), (158, 14, 212, False)), lean=-4)
        a.pose()
        gnarl(a, [(74, 70), (88, 66), (97, 58), (96, 47)], [6, 5, 4.2, 3.2], False, 8, 0)
        fist(a, 96, 45, (45, 80, 115, 150), False, 4, 8)
    elif name == "hide":
        mangtae(a, 92, 97, 1, 12)
        mound(a, 24, 109, 21, 13, 5)
        mound(a, 80, 109, 18, 9, 7)
        mound(a, 54, 109, 36, 13, 9, 17)
        homi(a, (15, 88), -70, 10, 4, 1)
    else:
        # 머리채를 잡혀 거꾸로 끌려 나온다. 잎은 왼쪽으로 팽팽하고 다리는 하늘로 뻗는다
        mound(a, 86, 109, 23, 11, 7, 12)
        turn: tuple[float, Pt, Pt] = (-146, (56, 27), (-16, 68))
        a.pose(*turn)
        gnarl(a, [(66, 66), (77, 64), (83, 57), (80, 48)], [5.4, 4.6, 3.8, 3], True, 8, 1)
        fist(a, 80, 47, (40, 80, 120, 160), True, 3.8, 7)
        gnarl(a, [(63, 84), (72, 90), (72, 97), (79, 102)], [7.6, 6.2, 5, 3.4], True, 7, 0)
        toes(a, 79, 102, ((-10, 9), (-45, 11), (-85, 10)), True)
        root = a.at(56, 29)
        a.pose()
        a.pose(*turn)
        m = ginseng(a, 56, 44)
        gnarl(a, [(44, 72), (35, 76), (28, 77), (22, 83)], [6, 5, 4.2, 3.2], False, 8, 0)
        fist(a, 22, 84, (230, 265, 300, 195), False, 4, 7)
        thread(a, 56, 82, m, -4)
        gnarl(a, [(50, 85), (42, 91), (47, 99), (40, 106)], [8, 6.6, 5.2, 3.4], False, 7, 1)
        toes(a, 40, 106, ((206, 9), (240, 11), (280, 10)))
        a.pose()
        # 잡아당기는 쪽으로 한 다발이 된 잎
        knot = (root[0] - 12, root[1] - 1)
        for d, ln, far in ((140, 15, True), (220, 13, True), (156, 21, False), (204, 19, False), (180, 24, False)):
            leaflet(a, knot, d, ln, 3.4, GREEN_FAR if far else GREEN, LEAF[2] if far else LEAF[4], (180 - d) * 0.5)
        a.limb([(root[0] + 3, root[1] - 2), (root[0] - 4, root[1]), knot], [3, 2.4, 2.6], [LEAF[1], LEAF[2], LEAF[3], LEAF[4]], sep=INK, full=True)
        berries(a, knot[0] + 2, knot[1] - 3, 2.6, ((-0.9, 0.3), (0.9, 0.3), (0, -0.9)))
        a.pose(*turn)
        a.pose()
        # 뒤집힌 수염은 턱에서 아래로 쏟아진다
        wisps(a, [[(66, 60), (78, 62), (84, 72), (83, 84)], [(66, 63), (76, 68), (79, 78), (75, 90)], [(64, 67), (71, 73), (72, 80), (68, 88)]], 4)
        a.pose(*turn)
        ginseng_head(a, 56, 45, "dizzy", "open", 0, lift=0)
        a.pose()
    return a


def commotion(name: str, a: Big) -> None:
    """외곽선을 두른 뒤에 얹는 땀과 흙, 열매, 움직임을 보이는 선"""
    clear = ~a._alpha()
    if name in ("idle", "breathe"):
        sweat(a.cv, 69, 27 if name == "idle" else 30)
    elif name == "ready":
        for q in ([(14, 74), (12, 82), (14, 90)], [(9, 78), (8, 82), (9, 87)], [(40, 100), (33, 102), (26, 100)]):
            a.line(q, IV[3], clear)
    elif name == "strike":
        for q in ([(10, 46), (20, 52), (30, 59)], [(18, 44), (26, 49), (33, 54)], [(14, 80), (24, 86), (36, 93)], [(8, 84), (15, 88), (22, 92)]):
            a.line(q, IV[3], clear)
    elif name == "cast":
        over(a, lambda b: clods(b, [(28, 78, 2.6), (20, 70, 1.8), (12, 82, 2.2), (34, 86, 1.6), (90, 76, 2.4), (98, 68, 1.8), (100, 80, 1.6), (24, 60, 1.4), (6, 74, 1.4)]))
        for q in ([(20, 30), (17, 36)], [(100, 40), (103, 45)], [(48, 22), (50, 27)], [(72, 26), (70, 31)]):
            a.line(q, IV[3], clear)
    elif name == "hurt":
        over(a, lambda b: [berries(b, x, y, 2.6, ((0, 0),)) for x, y in ((42, 9), (33, 20), (104, 22))])
        sweat(a.cv, 40, 30)
        over(a, lambda b: homi(b, (20, 26), 118, 5, 5, 1))
    elif name == "hide":
        over(a, lambda b: palmate(b, (62, 92), (66, 88), 30, 9, 2.2, GREEN, LEAF[4], 40))
        over(a, lambda b: clods(b, [(46, 86, 2), (38, 80, 1.5), (54, 78, 1.4), (77, 76, 1.5)]))
    elif name == "pulled":
        for q in ([(4, 72), (12, 74), (20, 76)], [(8, 66), (15, 68)], [(6, 102), (14, 100), (22, 98)]):
            a.line(q, IV[3], clear)
        over(a, lambda b: clods(b, [(100, 90, 2.2), (106, 82, 1.6), (70, 98, 1.8), (91, 86, 1.4)]))
        over(a, lambda b: [berries(b, x, y, 2.4, ((0, 0),)) for x, y in ((22, 58), (12, 48))])


def boss() -> list[Big]:
    out = []
    for name in KING_COLS:
        a = settle(king(name), GROUND)
        commotion(name, a)
        out.append(a)
    return out


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """산삼 뿌리. 붉은 끈으로 허리를 묶었다"""
    a = Big(24, 24)
    hairs(a, [[(9, 12), (6, 12.6), (4.6, 15)], [(15.6, 12), (18, 13), (19, 11)], [(8, 19), (6, 18.4), (4, 19.4)], [(17, 19), (19, 18), (20, 19.4)]], DIRT[4])
    for q, r in (([(11, 14), (9.4, 18), (6.4, 21.6)], [2.8, 1.7, 0.6]), ([(13.4, 14), (15, 18), (18, 21.8)], [2.9, 1.8, 0.6])):
        a.limb(q, r, ROOT, sep=DIRT[2], full=True)
    m = a.limb([(12, 8), (12, 10.4), (12.2, 14.4)], [2.4, 4, 3.4], ROOT, sep=DIRT[2], full=True, bias=0.06)
    a.line([(9, 9.4), (12, 10.2), (15, 9.4)], DIRT[3], m)
    a.limb([(12, 9), (12, 6)], [1, 1], [LEAF[2], LEAF[3]], sep=LEAF[0], full=True)
    fan = [
        ".....gG...",
        "....gGGg..",
        ".gg..gGGg.",
        "gGGGg.gGGd",
        ".gGGGGgGgd",
        "...gggggdd",
        "..gGGGGgd.",
        ".gGGgggd..",
        "..gg......",
    ]
    a.cv.grid(1, 1, fan, {"g": LEAF[3], "G": LEAF[4], "d": LEAF[1]})
    a.cv.grid(13, 1, [r[::-1] for r in fan], {"g": LEAF[2], "G": LEAF[3], "d": LEAF[1]})
    berries(a, 11.6, 5, 1.6, ((-0.9, 0.2), (0.9, 0.2), (0, -0.9)))
    tie = m | a.shape([(8, 13), (16, 13), (16, 15), (8, 15)], False)
    paint(a, tie & (np.abs(a.yy - 13.6) < 1.1), RED[2])
    paint(a, tie & (np.abs(a.yy - 13.6) < 1.1) & (a.xx > 13), RED[1])
    a.line([(9, 14), (7, 16), (7, 18)], RED[2])
    a.line([(9, 14), (9, 17)], RED[1])
    a.cv.rect(9, 13, 2, 2, RED[3])
    a.outline()
    return a.cv


def main() -> None:
    im = sheet([[draw(f).cv for f in range(5)] for draw in MOBS.values()], 48, 48)
    frames = boss()
    top = sheet([[a.cv for a in frames]], KW, KH)
    icon = charm().im
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        half = sheet([[a.cv for a in frames[:4]], [a.cv for a in frames[4:]]], KW, KH)
        for bg, c in (("grass", "#606c3c"), ("cave", "#30281f")):
            preview(im, out / f"mobs_{bg}.png", 6, c, (48, 48))
            preview(half, out / f"king_{bg}.png", 4, c, (KW, KH))
            preview(icon, out / f"charm_{bg}.png", 12, c)
            preview(top, out / f"king_{bg}_1x.png", 1, c)
            preview(im, out / f"mobs_{bg}_1x.png", 1, c)
        for j, name in enumerate(MOBS):
            preview(im.crop((0, 48 * j, 240, 48 * j + 48)), out / f"{name}.png", 8, "#606c3c")
    check_mobs("mobs_ginsengvale", im)
    check_king("boss_oldginseng", frames)
    for name, pic in (("boss_oldginseng", top), ("charm", icon)):
        assert not off_palette(pic), f"{name}: 팔레트 밖 색 {off_palette(pic)}"
    save(im, "mobs_ginsengvale.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    head = int(np.nonzero(np.array(frames[0].cv.im)[:, :, 3])[0].min())
    save(top, "boss_oldginseng.png", {
        "fw": KW, "fh": KH, "ox": 56, "oy": GROUND + 1, "tall": GROUND + 1 - head,
        "rows": [{c: i for i, c in enumerate(KING_COLS)}],
    })


if __name__ == "__main__":
    main()
