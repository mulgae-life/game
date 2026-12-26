"""곁 사냥터 두더지 굴의 몹 넷(지렁이, 땅강아지, 굼벵이, 풍뎅이)과 왕 두더지 영감, 노리개.

실행: python3 tools/art/den_molehill.py [--preview 폴더]
결과: public/assets/mobs_molehill.png/json(48x48, 다섯 칸씩 네 줄)
      public/assets/boss_moleking.png/json(112x112, 제 모습과 둔갑 넷이 한 줄씩)
칸: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

from boss_kit import GROUND, Big, polar, ring
from boss_kit import check as check_king
from mob_kit import WHITE, Art, Pt, Ramp, along, check as check_mobs, done as finish, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, save, sheet

P = PAL
DIRT, PAPER, IV, ROSE, RED, BRASS = P["dirt"], P["paper"], P["ivory"], P["rose"], P["red"], P["brass"]
BLUE, STEEL, TEAL, HEAL, FOX, ROCK, HAIR = P["blue"], P["steel"], P["teal"], P["heal"], P["fox"], P["rock"], P["hair"]
GLOW = P["glow"][0]
FOOT = 45  # 발바닥 외곽선이 놓이는 줄


def chain(a: Art, pts: Sequence[Pt], radii: Sequence[float], gap: float, ramp: Ramp, line: str, bias: float = 0) -> list[tuple[float, float, float]]:
    """마디 진 몸. 끝에서 머리 쪽으로 둥근 마디를 겹쳐 쌓는다. 첫 마디만 먹선으로 떼어 놓는다"""
    s = spline([(*a.at(*p), r) for p, r in zip(pts, radii, strict=True)])
    a.limb(pts, [r + 0.2 for r in radii], ramp, sep=INK, full=True, bias=bias)
    whole, _ = along(a, pts, [r + 0.2 for r in radii])
    keep = a.ang, a.piv, a.off
    a.pose()
    out, acc = [], gap
    for p, q in zip(s, s[1:]):
        acc += math.hypot(q[0] - p[0], q[1] - p[1])
        if acc >= gap:
            acc = 0
            a.ell(q[0], q[1], q[2], q[2], ramp, bias=bias)
            ring_ = np.abs(np.hypot(a.xx - q[0], a.yy - q[1]) - q[2] - 0.6) < 0.5
            # 마디 골은 꼬리 쪽 반원에만 진다
            back = (a.xx - q[0]) * (q[0] - p[0]) + (a.yy - q[1]) * (q[1] - p[1]) < -0.2 * q[2]
            paint(a, ring_ & back & whole, line)
            out.append((float(q[0]), float(q[1]), float(q[2])))
    a.ang, a.piv, a.off = keep
    return out


def done(a: Art) -> Art:
    """외곽선을 두르고 가장 낮은 점을 발바닥 줄에 맞춘다"""
    finish(a)
    low = int(np.nonzero(a._alpha().any(1))[0].max())
    a.cv = a.cv.shift(0, FOOT - low)
    return a


# ---------------------------------------------------------------- 지렁이
WORM = [ROSE[0], ROSE[1], ROSE[2], GLOW]
WORM_C = {"k": INK, "w": WHITE, "l": ROSE[1], "r": ROSE[1], "m": RED[0], "t": RED[2], "g": P["leaf"][3], "G": P["leaf"][4]}
# 반쯤 감긴 눈과 입에 문 풀잎
LAZY = [
    ".lll...lll.",
    "lllll.lllll",
    "kkkkk.kkkkk",
    "wkkw..wkkw.",
    ".ww....ww..",
    "...........",
    "k.......k..",
    ".kkkkkkk...",
]
SPRUNG = [
    "k........k.",
    "kkk....kkk.",
    "wkkk..kkkw.",
    "wkkw..wkkw.",
    ".ww....ww..",
    "..kkkkkk...",
    ".kwwwwwwk..",
    ".kmmttmmk..",
    "..kkkkkk...",
]
DIZZY = [
    "kk.....kk..",
    "..k...k....",
    "kk.....kk..",
    "...........",
    ".kk..kk....",
    "k..kk..k...",
]


def sash(a: Art, x: float, y: float, r: float, ang: float, sway: float = 0) -> None:
    """허리띠. 매듭 끝 두 가닥이 앞으로 늘어진다"""
    a.pose(ang, (x, y))
    a.limb([(x - r, y - 0.6), (x, y + 1), (x + r, y - 0.6)], [1.9, 2.0, 1.9], BLUE[1:4], sep=INK, full=True)
    a.pose()
    kx, ky = x - r * 0.45 * math.cos(math.radians(ang)), y + 1 - r * 0.45 * math.sin(math.radians(ang))
    a.limb([(kx, ky), (kx - 1.6 + sway, ky + 4), (kx - 2.6 + sway * 1.6, ky + 7)], [1.2, 1.4, 1.3], BLUE[1:4], sep=INK, full=True)
    a.limb([(kx, ky), (kx + 2 + sway * 0.6, ky + 3.4), (kx + 2.4 + sway, ky + 5.6)], [1.2, 1.3, 1.2], BLUE[1:3], sep=INK, full=True)
    a.ell(kx, ky, 2, 2, BLUE[2:5], sep=INK, full=True)


def straw(a: Art, x: float, y: float, dx: float = -6, dy: float = -3) -> None:
    a.line([(x, y), (x + dx * 0.6, y + dy * 0.3), (x + dx, y + dy)], P["leaf"][4])
    a.px([(x + dx, y + dy - 1), (x + dx - 1, y + dy - 1)], HEAL[2])


def worm(f: int) -> Art:
    a = Art(48, 48)
    b = 1 if f == 1 else 0
    if f in (0, 1):
        chain(a, [(43.4, 36 - b), (40.4, 40.4), (32, 40.6), (24, 39.6), (18.6, 36), (20, 29.6 + b), (26, 24 + b), (25, 16 + b), (20, 11 + b)],
              [1.2, 2.6, 3.6, 4.4, 5.4, 5.6, 5.4, 5.6, 6.2], 4, WORM, ROSE[0], 0.1)
        sash(a, 21.6, 29.6 + b, 5.6, -28)
        face(a, 18, 11 + b, LAZY, WORM_C)
        straw(a, 13, 14 + b)
    elif f == 2:
        # 용수철처럼 몸을 똬리 튼다
        chain(a, [(44, 33), (42, 39), (33, 40), (18, 39.6), (15, 36), (24, 33), (34, 32), (36, 27), (29, 25), (23, 21.4)],
              [1.2, 2.6, 4, 4.4, 4.4, 4.8, 5, 5, 5.4, 6.2], 4, WORM, ROSE[0], 0.1)
        sash(a, 35, 30, 5, -70, 2)
        face(a, 21, 20.4, LAZY, WORM_C)
        straw(a, 16, 23.4)
    elif f == 3:
        # 몸을 채찍처럼 휘어 머리로 때린다
        chain(a, [(45, 33), (43.4, 39), (37, 40.4), (33.4, 34), (34, 25), (30, 15), (20, 13), (12, 19), (9.6, 27)],
              [1.2, 2.8, 4.2, 5, 5, 5, 5, 5.2, 6.6], 4, WORM, ROSE[0], 0.1)
        sash(a, 33.8, 28, 5.2, -4, 4)
        face(a, 8.6, 27.4, SPRUNG, WORM_C)
        a.line([(17, 25), (22, 20)], IV[3])
        a.line([(18, 31), (26, 23)], IV[2])
    else:
        # 접힌 자처럼 마디마디 꺾인다
        chain(a, [(45, 38), (38, 41), (28, 38.6), (22, 34), (31, 29), (36, 24), (28, 19), (27, 11)],
              [1.4, 3, 4.6, 5, 5, 5, 5.2, 6.4], 4, WORM, ROSE[0], 0.1)
        sash(a, 29, 30, 5.6, 58, 3)
        face(a, 26, 11, DIZZY, WORM_C)
        straw(a, 12, 14, -5, 2)
    return done(a)


# ---------------------------------------------------------------- 땅강아지
PUP = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
PUP_FAR = [DIRT[0], DIRT[1], DIRT[2]]
TAN = [DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
SHIELD = [DIRT[1], FOX[1], FOX[2], FOX[3]]
PUP_C = {"k": INK, "w": WHITE, "t": ROSE[2], "T": ROSE[1], "m": RED[0], "c": DIRT[5], "d": DIRT[3], "e": DIRT[4]}
WOOF = [
    ".....kk...kkk..",
    "....kwwk.kwwkk.",
    "....kwkk.kwkkk.",
    "....kkkk.kkkkk.",
    ".kkkckkccckkk..",
    "kwkkkccccccccd.",
    "kkkkkcccccccd..",
    ".kkkccccccckd..",
    "..cckcccckkdd..",
    "...cckkkkmdd...",
    "....cktTtk.....",
    ".....kttk......",
    "......kk.......",
]
GRR = [
    ".....k....k....",
    ".....kkk.kkk...",
    ".....wkkkkkkw..",
    ".....wkkw.kkw..",
    ".kkkccwwcccww..",
    "kwkkkccccccccd.",
    "kkkkkcccccccd..",
    ".kkkcccccccckd.",
    "..kwkkwkkwkkdd.",
    "..kmmmmmmmkdd..",
    "...kwkkwkkdd...",
    "....kkkkddd....",
]
YELP = [
    "....ckkccccckkc",
    "....ccckccckcc.",
    "....ckkccccckk.",
    "....cccccccccc.",
    ".kkkcccccccccd.",
    "kwkkkccccccccd.",
    "kkkkkcccccccd..",
    ".kkkcckkkkccd..",
    "..ccckmmmmkdd..",
    "...cckmttmkd...",
    "....cckkkkd....",
]


def shovel(a: Art, x: float, y: float, ang: float, far: bool = False) -> None:
    """삽 같은 앞발. (x, y)는 손목, ang은 발톱이 향하는 쪽(왼쪽이 0)"""
    c = [DIRT[1], DIRT[2], DIRT[3]] if far else TAN
    a.pose(ang, (0, 0), (x, y))
    for dy in (-3.6, -1.2, 1.2, 3.6):
        k = 8.6 if abs(dy) < 2 else 7.4
        a.limb([(-4, dy), (-k, dy * 1.25)], [1.5, 0.6], IV[1:3] if far else IV[1:], sep=INK, full=True)
    a.ell(-2.8, 0, 4, 5, c, sep=INK, full=True)
    a.pose()


def limb2(a: Art, pts: Sequence[Pt], far: bool = False, r: float = 1.8) -> None:
    a.limb(pts, [r, r * 0.9, r * 0.8][: len(pts)], PUP_FAR if far else PUP, sep=INK, full=True)


def cricket_tail(a: Art, root: Pt, tip: Pt, wag: float) -> None:
    """마디 진 꽁무니와 털 달린 꼬리수염 두 가닥"""
    for k in (-1, 1):
        a.limb([tip, (tip[0] + 1.6 + wag * 0.4 + k, tip[1] - 5), (tip[0] + wag + k * 3, tip[1] - 9)], [1, 0.9, 0.6], TAN[:3], sep=INK, full=True)


def pup_feeler(a: Art, pts: Sequence[Pt], far: bool = False) -> None:
    """강아지 귀처럼 늘어진 마디 더듬이"""
    rr = [1.1, 1.0, 1.0, 0.8]
    m = a.limb(pts, rr, [FOX[1]] if far else [FOX[1], FOX[2], FOX[3]], sep=INK, full=True)
    _, t = along(a, pts, rr)
    paint(a, m & ((t * 8) % 1.0 < 0.3), FOX[0])


def shield(a: Art, x: float, y: float, rot: float) -> None:
    """목덜미를 덮은 넓은 등판"""
    m = a.ell(x, y, 8, 6.6, SHIELD, rot=rot, sep=INK, full=True)
    a.pose(rot, (0, 0), (x, y))
    a.line([(5, -4), (6.4, 0), (5, 4)], SHIELD[0], m)
    a.pose()


def pup_head(a: Art, x: float, y: float, rows: Sequence[str], flop: float = 0) -> None:
    """flop는 귀처럼 늘어진 더듬이가 들리는 정도"""
    pup_feeler(a, [(x + 1, y - 6), (x - 2, y - 11 - flop * 0.6), (x - 8, y - 11 - flop), (x - 12, y - 6 - flop * 1.6)], True)
    a.ell(x + 0.6, y - 0.6, 8, 7.4, PUP, sep=INK, full=True)
    face(a, x - 1.4, y + 1.4, rows, PUP_C)
    pup_feeler(a, [(x + 4, y - 6), (x + 8, y - 12 - flop * 0.6), (x + 16, y - 10 - flop), (x + 19, y - 1 - flop * 1.6)])


def collar(a: Art, x: float, y: float, ang: float, r: float = 6, ring: float = 0) -> None:
    a.pose(ang, (x, y))
    a.limb([(x - r, y - 1), (x, y + 0.8), (x + r, y - 1)], [1.5] * 3, RED[1:], sep=INK, full=True)
    a.pose()
    bx, by = x - 2 + ring, y + 4
    a.ell(bx, by, 2.7, 2.7, BRASS[1:], sep=INK, full=True)
    a.px([(bx - 1, by + 1), (bx, by + 1), (bx + 1, by + 1)], INK)


def wing(a: Art, pts: Sequence[Pt]) -> None:
    """날지도 못하는 짧은 날개"""
    m = a.limb(pts, [2.8, 3, 0.8], [DIRT[3], DIRT[4], DIRT[5]], sep=INK, full=True)
    a.line([pts[0], pts[-1]], DIRT[2], m)


def rump(a: Art, pts: Sequence[Pt], radii: Sequence[float]) -> None:
    chain(a, pts, radii, 3.4, [DIRT[2], DIRT[3], DIRT[4], DIRT[5]], DIRT[1], 0.05)


def molecricket(f: int) -> Art:
    a = Art(48, 48)
    b = 1 if f == 1 else 0
    if f in (0, 1):
        # 강아지처럼 앉아 꼬리를 친다
        cricket_tail(a, (40, 34), (42 - b, 31), 1.4 - b * 5)
        shovel(a, 23, 40.4, 0, True)
        limb2(a, [(24, 30 + b), (25, 36), (23, 40)], True, 2.2)
        rump(a, [(40, 34), (37, 38), (30, 34 + b), (24, 28 + b)], [2.6, 5.4, 7, 7])
        a.limb([(37, 43), (30, 43.2)], [1.7, 1.7], PUP, sep=INK, full=True)
        a.ell(35.6, 38.6, 4.8, 4.8, PUP, sep=INK, full=True)
        wing(a, [(27, 26 + b), (32, 28 + b), (37, 31)])
        shield(a, 23, 26 + b, 46)
        shovel(a, 14, 40, 0)
        limb2(a, [(20, 30 + b), (18, 35 + b), (14, 39)], False, 2.6)
        collar(a, 18.4, 26 + b, 14, 6)
        pup_head(a, 16, 17 + b, WOOF)
    elif f == 2:
        # 앞은 엎드리고 꽁무니를 치켜든다
        cricket_tail(a, (38, 20), (41, 17), -3)
        limb2(a, [(36, 30), (41, 36), (38, 43)], True, 2)
        shovel(a, 21, 40.4, 0, True)
        rump(a, [(41, 20), (37, 25), (30, 31), (22, 35)], [2.8, 5.2, 6.6, 6.4])
        limb2(a, [(33, 33), (36, 38), (32, 43)], False, 2)
        wing(a, [(28, 27), (33, 23), (38, 19)])
        shield(a, 23.4, 31, -30)
        shovel(a, 12, 40, 0)
        limb2(a, [(22, 38), (17, 39)], False, 2.6)
        collar(a, 18, 34, 60, 5, -1)
        pup_head(a, 14.6, 28.6, WOOF, -1)
    elif f == 3:
        cricket_tail(a, (42, 26), (43, 24), 0)
        limb2(a, [(36, 34), (42, 38), (43, 43)], True, 2)
        limb2(a, [(22, 22), (14, 17), (11, 15)], True, 2.4)
        shovel(a, 11, 14, 30, True)
        rump(a, [(43.6, 27), (39, 30), (32, 30), (25, 27)], [2.4, 5, 6.6, 6.6])
        limb2(a, [(34, 34), (31, 39), (35, 43)], False, 2)
        wing(a, [(30, 24), (36, 23), (42, 22)])
        shield(a, 26.6, 24, 14)
        collar(a, 22.4, 26, 40, 6, -1)
        pup_head(a, 20.6, 17.6, GRR, 1)
        limb2(a, [(25, 32), (18, 34), (12, 36)], False, 2.8)
        shovel(a, 12, 36, -14)
        # 파헤친 흙
        for x, y in ((1, 21), (7, 25)):
            a.cv.grid(x, y, [".kkk.", "keedk", "keddk", "kddck", ".kkk."], {"k": INK, "d": DIRT[3], "e": DIRT[5], "c": DIRT[2]})
    else:
        cricket_tail(a, (40, 35), (43, 33), 0)
        limb2(a, [(24, 28), (18, 26), (13, 23)], True, 2.2)
        shovel(a, 13, 22, 50, True)
        rump(a, [(43, 36), (39, 38.6), (33, 34), (28, 29)], [2.8, 5, 6.8, 7])
        limb2(a, [(35, 39), (31, 43)], False, 2)
        limb2(a, [(31, 37), (24, 39), (21, 36)], False, 2)
        wing(a, [(32, 27), (38, 28), (43, 26)])
        shield(a, 29, 26, 24)
        limb2(a, [(26, 32), (20, 34), (16, 32)], False, 2.6)
        shovel(a, 15, 32, 24)
        collar(a, 25, 27, -10, 6, 3)
        pup_head(a, 24.6, 17.4, YELP, 2)
    return done(a)


# ---------------------------------------------------------------- 굼벵이
GRUB = [PAPER[1], PAPER[3], IV[3], WHITE]
GRUB_LINE = PAPER[0]
AMB = [FOX[0], FOX[1], FOX[2], FOX[3]]
GRUB_C = {"k": INK, "w": WHITE, "l": FOX[1], "r": RED[2], "m": RED[0], "t": ROSE[2], "z": FOX[0]}
BORED = [
    "zzz....zzz.",
    "lllll.lllll",
    "kkkkk.kkkkk",
    ".wkk...wkk.",
    "...........",
    "...kkkk....",
    "..k....k...",
]
PEEVED = [
    "kk......kk.",
    ".kkk..kkk..",
    "wkkk.wkkkk.",
    ".wkw..wkw..",
    "...........",
    "..kkkkk....",
    ".k.....k...",
]
BONK = [
    "kk.....kk..",
    "..k...k....",
    "kk.....kk..",
    "...........",
    "...kkkk....",
    "..kmmmmk...",
    "..kmttmk...",
    "...kkkk....",
]


def pillow(a: Art, x: float, y: float, ang: float = 0) -> None:
    """수놓은 모를 댄 베개. (x, y)는 가운데"""
    a.pose(ang, (x, y))
    a.limb([(x - 3, y), (x + 6, y)], [4.2, 4.2], [IV[1], IV[2], IV[3]], sep=INK, full=True)
    a.line([(x + 3, y - 3), (x + 3, y + 3)], IV[1])
    m = a.poly([(x - 8, y - 4), (x - 1, y - 4), (x - 1, y + 4), (x - 8, y + 4)], RED[2], sep=INK, full=True)
    a.poly([(x - 6, y - 2), (x - 3, y - 2), (x - 3, y + 2), (x - 6, y + 2)], BLUE[2])
    a.px([(x - 5, y), (x - 4, y), (x - 5, y - 1), (x - 4, y + 1)], BRASS[3])
    a.line([(x - 8, y - 4), (x - 1, y - 4)], RED[3], m)
    a.pose()


def grub_leg(a: Art, pts: Sequence[Pt]) -> None:
    a.limb(pts, [1.5, 1.3, 1.0][: len(pts)], AMB[:3], sep=INK, full=True)


def grub_head(a: Art, x: float, y: float, rows: Sequence[str]) -> None:
    a.ell(x, y, 7, 6.6, AMB, sep=INK, full=True, bias=0.15)
    face(a, x - 1, y + 0.6, rows, GRUB_C)


def whitegrub(f: int) -> Art:
    a = Art(48, 48)
    b = 1 if f == 1 else 0
    if f in (0, 1):
        pillow(a, 12, 40.4)
        chain(a, [(26, 41.4), (34, 40), (40, 35 + b), (37, 27 + b), (29, 25 + b), (21, 28.6 + b)], [3, 4.6, 6, 7.8, 8.8, 7.4], 5, GRUB, GRUB_LINE, 0.1)
        a.ell(26, 41, 3, 3, [ROCK[4], IV[1], IV[2]])
        grub_leg(a, [(31, 35 + b), (29, 40 + b), (26, 40.4 + b)])
        grub_leg(a, [(27, 34 + b), (24, 38.6 + b), (21, 38 + b)])
        grub_head(a, 13, 29 + b, BORED)
        # 볼을 괸 앞다리
        grub_leg(a, [(23, 34 + b), (20.6, 36.4), (18, 33 + b)])
    elif f == 2:
        chain(a, [(17, 40), (26, 40), (34, 37), (37.6, 30), (34, 22), (25, 19)], [3.2, 4.4, 6.4, 7.6, 8, 7], 5, GRUB, GRUB_LINE, 0.1)
        pillow(a, 20, 33, -74)
        grub_head(a, 19, 18, PEEVED)
        grub_leg(a, [(29, 26), (24, 28), (20, 27)])
        grub_leg(a, [(30, 32), (26, 35), (21, 34)])
    elif f == 3:
        # 머리로 꼬리를 쫓듯 몸을 말고 앞으로 구른다
        chain(a, [(16, 40), (24, 40.4), (33, 38), (37.4, 31), (35, 23), (28, 18.8), (19, 20.6)], [2.6, 4.6, 6.2, 7, 7.4, 7.4, 6.6], 5, GRUB, GRUB_LINE, 0.1)
        grub_leg(a, [(29, 27), (25, 30), (21, 33)])
        grub_leg(a, [(31, 31), (27, 35), (22, 37)])
        grub_head(a, 13, 28, PEEVED)
        for arc in ([(6, 18), (9, 13), (15, 9)], [(38, 11), (43, 15), (46, 21)]):
            a.line(arc, IV[3])
    else:
        pillow(a, 11, 10, -20)
        chain(a, [(43, 29), (41, 36), (35, 38.4), (28, 36), (25, 29)], [2.8, 5, 6, 7.4, 7.6], 5, GRUB, GRUB_LINE, 0.1)
        for p in ([(27, 33), (22, 36), (18, 34)], [(31, 37), (26, 41), (22, 40)]):
            grub_leg(a, p)
        grub_head(a, 24, 23, BONK)
    return done(a)


# ---------------------------------------------------------------- 풍뎅이
SHEEN = [TEAL[0], HEAL[0], HEAL[1], HEAL[2], HEAL[3]]
BELLY = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
SHIN = [TEAL[0], HEAL[0], HEAL[1]]
BUG_C = {"k": INK, "w": WHITE, "r": ROSE[2], "m": RED[0], "t": ROSE[1], "g": HEAL[0]}
PROUD = [
    "kkkk..kkkk.",
    "wwkk..kkwww",
    "wwkk..kkwww",
    ".ww....www.",
    "...........",
    ".k.....k...",
    "..kkkkk....",
]
CHARGE = [
    "kk.....kk..",
    ".kkk.kkk...",
    "wwkk.kkww..",
    ".ww...ww...",
    ".kkkkkkk...",
    ".kwkwkwk...",
    "..kkkkk....",
]
FLIP = [
    "kk.....kk..",
    "..k...k....",
    "kk.....kk..",
    "...........",
    "..kkkkk....",
    ".kmmtmmk...",
    "..kkkkk....",
]


def fan(a: Art, x: float, y: float, out: int, far: bool = False, dy: float = 0) -> None:
    """옆으로 꺾여 끝이 세 겹 부채인 더듬이. 위로 갈라지면 뿔로 보인다. out은 뻗는 쪽"""
    c = [FOX[0], FOX[1]] if far else [FOX[1], FOX[2], FOX[3]]
    ex, ey = x + out * 5, y - 5 + dy
    a.limb([(x, y), (x + out * 1.6, y - 5 + dy * 0.6), (ex, ey)], [0.8, 0.8, 0.8], c[:2], sep=INK, full=True)
    m = a.ell(ex + out * 1.4, ey + 1, 2.7, 2.5, c, sep=INK, full=True)
    a.line([(ex + out * 1.4, ey - 1), (ex + out * 1.4, ey + 4)], c[0], m)


def hindwing(a: Art, x: float, y: float, rx: float, ry: float, rot: float) -> None:
    """딱지 밑으로 한 겹 비어져 나온 속날개. 등딱지가 거북과 갈린다"""
    m = a.ell(x, y, rx, ry, [STEEL[2], STEEL[3], STEEL[4]], rot=rot, sep=INK, full=True, bias=0.25)
    a.pose(rot, (0, 0), (x, y))
    for t in (0, 22, 44, 66):
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        a.line([(c * rx * 0.8, s * ry * 0.8), (c * rx, s * ry)], STEEL[1], m)
    a.pose()


def shell(a: Art, x: float, y: float, rx: float, ry: float, rot: float = 0) -> None:
    """초록 금속빛 딱지. 골 하나와 고약 붙인 금"""
    m = a.ell(x, y, rx, ry, SHEEN, rot=rot, sep=INK, full=True, bias=-0.06)
    a.pose(rot, (0, 0), (x, y))
    a.line([(-rx * 0.1, -ry), (rx * 0.12, 0), (-rx * 0.1, ry)], TEAL[0], m)
    a.line([(-rx * 0.1 + 1, -ry), (rx * 0.12 + 1, 0), (-rx * 0.1 + 1, ry)], HEAL[2], m)
    # 창처럼 맺힌 빛
    a.limb([(-rx * 0.62, -ry * 0.1), (-rx * 0.42, -ry * 0.56)], [0.9, 1.2], [WHITE], clip=m)
    a.pose()


def patch(a: Art, x: float, y: float, ang: float) -> None:
    a.pose(ang, (x, y))
    a.poly([(x - 3, y - 2), (x + 3, y - 2), (x + 3, y + 2), (x - 3, y + 2)], PAPER[3], sep=INK, full=True)
    a.px([(x - 2, y), (x, y - 1), (x, y + 1), (x + 2, y)], PAPER[0])
    a.pose()


def bug_arm(a: Art, pts: Sequence[Pt], far: bool = False, r: float = 1.7) -> None:
    a.limb(pts, [r] * len(pts), SHIN[:2] if far else SHIN, sep=INK, full=True)
    a.ell(*pts[-1], r + 0.7, r + 0.7, [FOX[0], FOX[1]] if far else FOX[1:3], sep=INK, full=True)


def beetle(f: int) -> Art:
    a = Art(48, 48)
    b = 1 if f == 1 else 0
    if f in (0, 1):
        fan(a, 18, 12 + b, 1, True)
        fan(a, 13, 12 + b, -1)
        bug_arm(a, [(16, 27 + b), (9, 29 + b), (8, 34 + b)], True)
        bug_arm(a, [(27, 38), (28, 41), (26, 43)], True, 2)
        hindwing(a, 30.4, 29.4 + b, 12.6, 13.6, 14)
        shell(a, 28, 27 + b, 13, 14, 14)
        patch(a, 34, 23 + b, 24)
        m = a.ell(20, 31 + b, 8.4, 9.6, BELLY, rot=10, sep=INK, full=True)
        for y0 in (30, 34, 38):
            a.line([(12, y0 + b), (20, y0 + 1.4 + b), (28, y0 - 1 + b)], DIRT[0], m)
        bug_arm(a, [(19, 39), (19, 41), (16, 43)], False, 2)
        a.ell(20, 22 + b, 8.6, 4.8, SHEEN, rot=10, sep=INK, full=True)
        a.ell(15.6, 16.6 + b, 7.4, 6.6, SHEEN, sep=INK, full=True)
        face(a, 14.4, 17.2 + b, PROUD, BUG_C)
        # 허리에 얹은 앞발
        bug_arm(a, [(24, 25 + b), (30, 30 + b), (24, 34 + b)])
    elif f == 2:
        fan(a, 15, 20, 1, True)
        fan(a, 10, 20, -1)
        bug_arm(a, [(26, 38), (31, 41), (29, 43)], True, 2)
        hindwing(a, 30.4, 31, 15, 11.4, 6)
        shell(a, 28, 29, 15, 12, 6)
        patch(a, 34, 25, 14)
        a.ell(18, 34, 7.6, 7.6, BELLY, sep=INK, full=True)
        bug_arm(a, [(20, 39), (22, 42), (18, 43)], False, 2)
        a.ell(17, 27, 8, 5.4, SHEEN, rot=-20, sep=INK, full=True)
        a.ell(12.6, 25, 7, 6.4, SHEEN, sep=INK, full=True)
        face(a, 11.4, 25.6, CHARGE, BUG_C)
        bug_arm(a, [(19, 32), (16, 37), (11, 36)])
    elif f == 3:
        # 고개를 박고 딱지를 앞세운다
        bug_arm(a, [(32, 34), (40, 38), (43, 42)], True, 2)
        bug_arm(a, [(27, 36), (32, 41), (36, 43)], False, 2)
        a.ell(27, 33, 9, 6.4, BELLY, rot=-16, sep=INK, full=True)
        hindwing(a, 22.4, 25.6, 16, 13, -24)
        shell(a, 19, 24, 16, 13.4, -24)
        patch(a, 25, 17, -18)
        a.ell(13, 35.6, 6.6, 6, SHEEN, sep=INK, full=True)
        face(a, 12, 36, CHARGE, BUG_C)
        for x0, y0, n in ((37, 14, 7), (39, 21, 7), (38, 28, 5)):
            a.line([(x0, y0), (x0 + n, y0)], IV[2])
    else:
        # 뒤집혀 버둥거린다
        for p in ([(25, 27), (24, 19), (28, 14)], [(36, 28), (39, 21), (44, 19)]):
            bug_arm(a, p, True, 1.4)
        shell(a, 28, 33.4, 16, 11, 0)
        m = a.ell(28, 29.6, 13.4, 6.4, BELLY, sep=INK, full=True)
        for x0 in (23, 28, 33):
            a.line([(x0, 23), (x0 + 1.6, 30), (x0, 37)], DIRT[0], m)
        for p in ([(21, 28), (16, 21), (19, 14)], [(29, 27), (33, 19), (31, 12)], [(37, 30), (42, 27), (41, 33)]):
            bug_arm(a, p, False, 1.4)
        a.ell(11, 31, 7.4, 6.8, SHEEN, sep=INK, full=True)
        face(a, 10.6, 31.4, FLIP, BUG_C)
        fan(a, 12, 36, -1, False, 8)
    return done(a)


MOBS: dict[str, Callable[[int], Art]] = {"worm": worm, "molecricket": molecricket, "whitegrub": whitegrub, "beetle": beetle}


# ================================================================ 두더지 영감
FIRE, LEAF = P["fire"], P["leaf"]
PINK = [ROSE[0], ROSE[1], ROSE[2], GLOW]
NAIL = [IV[1], IV[2], IV[3]]
SIDE = 112


@dataclass(frozen=True)
class Skin:
    """둔갑하면 바뀌는 색 한 벌"""

    fur: Ramp
    muz: Ramp
    vest: Ramp
    trim: Ramp
    sleeve: Ramp
    pants: Ramp
    hand: Ramp
    nose: Ramp


MOLE = Skin(ROCK[1:], ROCK[2:] + [PAPER[3]], BLUE[:4], [PAPER[0], PAPER[2], PAPER[3]], IV, [HAIR[2], *IV[1:]], PINK, PINK)
SOL = Skin(FIRE[1:], [FIRE[2], FIRE[3], FIRE[4], WHITE], RED, BRASS[1:], [FOX[1], FOX[2], FOX[3], FIRE[4]], [FOX[0], FOX[1], FOX[2], FOX[3]], [RED[1], RED[2], RED[3], FOX[3]], [RED[1], RED[2], RED[3], FOX[3]])
PUFF = [STEEL[2], STEEL[3], STEEL[4], WHITE]
NIMBUS = Skin(PUFF, PUFF, PUFF, PUFF, PUFF, PUFF, PINK, PINK)
GALE = [TEAL[1], TEAL[2], TEAL[3], HEAL[3]]
WIND = Skin(GALE, GALE, GALE, GALE, GALE, GALE, PINK, PINK)
STONE = [HAIR[1], IV[0], IV[1], IV[2]]
BUDDHA = Skin(STONE, STONE, STONE, STONE, STONE, STONE, STONE, PINK)


def plain(a: Big, m: np.ndarray, c: str) -> None:
    a._put(m, np.zeros(m.shape, int), [c])


# ---------------------------------------------------------------- 손발과 소품
def spade(a: Big, x: float, y: float, deg: float, ramp: Ramp, nail: Ramp = NAIL, k: float = 1.0, mud: bool = True) -> None:
    """삽 같은 앞발. (x, y)는 손바닥 가운데, deg는 발톱이 향하는 쪽(위 90, 왼쪽 180)"""
    for t in (-62, 62, -31, 31, 0):
        b, e = polar((x, y), deg + t, 7 * k), polar((x, y), deg + t * 0.8, (17 if abs(t) < 40 else 14.6) * k)
        m = a.limb([b, polar((x, y), deg + t * 0.92, 11.6 * k), e], [2.6 * k, 2.4 * k, 0.6], nail, sep=INK, full=True)
        if mud:
            # 흙이 낀 발톱 끝
            tip = np.hypot(a.xx - a.at(*e)[0], a.yy - a.at(*e)[1]) < 2.2
            plain(a, m & tip, DIRT[2])
    a.ell(x, y, 7.4 * k, 9.4 * k, ramp, rot=-deg, sep=INK, full=True, bias=0.05)
    # 발가락 마디
    for t in (-62, 62, -31, 31, 0):
        a.ell(*polar((x, y), deg + t, 6.6 * k), 2.9 * k, 2.9 * k, ramp, sep=ramp[0], full=True, bias=0.05)
    a.ell(*polar((x, y), deg + 180, 1.6 * k), 5 * k, 5.6 * k, ramp, rot=-deg, bias=0.05)


def foot(a: Big, x: float, ramp: Ramp = PINK, far: bool = False, y: float = 104.6, ang: float = 0) -> None:
    """맨발. ang은 발끝이 들린 각도"""
    a.pose(ang, (x + 5, y))
    m = a.shape([(x + 8, y - 4), (x + 9, y + 2), (x + 6, y + 3.6), (x - 8, y + 3.6), (x - 11, y + 0.6), (x - 7, y - 3), (x, y - 5)])
    a.puff(m, ramp[:3] if far else ramp, 5, sep=INK, full=True, bias=-0.05)
    for i in (-7, -3, 1):
        a.line([(x + i, y - 1), (x + i - 1, y + 3)], ramp[0], m)
        a.px([(x + i - 2, y + 2), (x + i - 2, y + 3), (x + i - 3, y + 3)], NAIL[2])
    a.pose()


def pipe(a: Big, mouth_: Pt, deg: float, ln: float = 27) -> Pt:
    """곰방대. 대통 자리를 돌려준다"""
    b = polar(mouth_, deg, ln)
    a.limb([mouth_, polar(mouth_, deg, ln * 0.3)], [1.2, 1.2], BRASS[1:], sep=INK, full=True)
    a.limb([polar(mouth_, deg, ln * 0.3), b], [1.2, 1.2], P["lacquer"][1:4], sep=INK, full=True)
    a.limb([polar(mouth_, deg, ln * 0.84), b], [1.5, 1.7], BRASS[1:], sep=INK, full=True)
    a.limb([(b[0], b[1] + 1.6), (b[0] - 0.4, b[1] - 3)], [2.6, 3.2], BRASS, sep=INK, full=True)
    a.ell(b[0] - 0.4, b[1] - 4.8, 2.4, 1.2, [FIRE[1], FIRE[3]])
    return b[0], b[1] - 5


def smoke(a: Big, x: float, y: float, f: int) -> None:
    for i, (dx, dy, r) in enumerate(((0, -4, 1.8), (-2.4, -10, 2.6), (1, -17, 3.4))):
        a.ell(x + dx + (f if i % 2 else -f), y + dy, r, r * 0.9, [IV[1], IV[2], IV[3]], sep=IV[1], full=True)


def charm_slip(a: Big, x: float, y: float, ang: float) -> None:
    """던진 부적. 노란 종이에 붉은 글씨"""
    a.pose(ang, (x, y))
    a.poly([(x - 4, y - 7), (x + 4, y - 7), (x + 4, y + 7), (x - 4, y + 7)], BRASS[3], sep=INK, full=True)
    a.line([(x + 4, y - 7), (x + 4, y + 7)], BRASS[2])
    for q in ([(x - 2, y - 5), (x + 2, y - 5)], [(x, y - 5), (x, y - 1)], [(x - 2, y - 2), (x + 2, y - 2)], [(x - 2, y + 1), (x + 2, y + 1), (x + 2, y + 3), (x - 2, y + 3), (x - 2, y + 5), (x + 2, y + 5)]):
        a.line(q, RED[2])
    a.pose()


def star(a: Big, x: int, y: int, c: str = BRASS[3], mid: str = WHITE) -> None:
    a.cv.grid(x - 3, y - 3, ["...k...", "..kck..", ".kccck.", "kccwcck", ".kccck.", "..kck..", "...k..."], {"k": INK, "c": c, "w": mid})


def clod(a: Big, x: int, y: int, big: bool = False) -> None:
    lg = {"k": INK, "a": DIRT[4], "b": DIRT[2], "c": DIRT[1]}
    a.cv.grid(x, y, ["..kkk.", ".kaabk", "kaabbk", "kbbbck", ".kcck.", "..kk.."] if big else [".kk.", "kabk", "kbck", ".kk."], lg)


# ---------------------------------------------------------------- 얼굴
def lens(a: Big, cx: float, cy: float, r: float, skin: Skin, mood: str, near: bool) -> None:
    """돋보기알 하나. 눈이 커다랗게 비친다"""
    a.ell(cx, cy, r + 1.7, r + 1.7, BRASS[1:], sep=INK, full=True, bias=0.15)
    a.ell(cx, cy, r + 0.3, r + 0.3, [INK])
    g = a.ell(cx, cy, r - 0.5, r - 0.5, [STEEL[4]])
    x, y = a.at(cx, cy)
    plain(a, g & ((a.xx - x) + (a.yy - y) < r * 0.6), WHITE)
    ix, iy = a.ip(cx, cy)
    if mood in ("hurt", "joy"):
        n = 3 if near else 2
        if mood == "joy":
            pts = [(i, abs(i) - 1) for i in range(-n, n + 1)] + [(i, abs(i)) for i in range(-n, n + 1)]
        else:
            s = 1 if near else -1
            pts = [(s * (abs(j) - 1), j) for j in range(-n, n + 1)] + [(s * (abs(j)), j) for j in range(-n, n + 1)]
        a.cv.dots([(ix + i, iy + j) for i, j in pts], INK)
        return
    if mood == "glow":
        plain(a, g, FIRE[4])
        a.ell(cx, cy, r * 0.5, r * 0.5, [WHITE])
        return
    lid, slope = {"calm": (-1.4, 0), "keen": (-1.6, 0.42), "wide": (-9, 0), "peek": (-0.4, 0), "doze": (1.6, 0)}[mood]
    dx = -1 if mood != "peek" else -2
    if mood != "doze":
        a.cv.rect(ix + dx - 1, iy - 1, 3, 4, INK)
        a.cv.px(ix + dx - 1, iy - 1, WHITE)
        if mood == "wide":
            a.cv.rect(ix + dx - 1, iy - 2, 3, 1, INK)
    line_ = y + lid + (-slope if near else slope) * (a.xx - x)
    plain(a, g & (a.yy < line_), skin.fur[2])
    plain(a, g & (np.abs(a.yy - line_) <= 0.5), INK)


def visage(a: Big, x: float, y: float, skin: Skin, mood: str, mouth: str = "shut", stache: Sequence[Pt] | None = None, brow: float = 0) -> None:
    """주둥이, 돋보기안경, 콧수염. 무엇으로 둔갑해도 이 셋은 남는다. (x, y)는 머리 가운데"""
    # 안경다리
    a.limb([(x + 11, y - 4.4), (x + 20, y - 2)], [1, 1], BRASS[1:3], sep=INK, full=True)
    m = a.limb([(x - 2, y + 6), (x - 13, y + 7), (x - 24, y + 5)], [10, 8.8, 5.6], skin.muz, sep=skin.fur[0], full=True, bias=0.12)
    # 주둥이 주름
    a.line([(x - 17, y), (x - 16, y + 3)], skin.muz[1], m)
    a.line([(x - 20, y + 1), (x - 19, y + 4)], skin.muz[1], m)
    a.ell(x - 28, y + 3.6, 5.6, 5, skin.nose, sep=INK, full=True, bias=0.05)
    nx, ny = a.ip(x - 30.6, y + 5)
    a.cv.dots([(nx, ny), (nx, ny + 1), (nx + 4, ny), (nx + 4, ny + 1)], INK)
    if mouth == "open":
        # 벌린 입이 보이게 수염이 위로 들린다
        m = a.shape([(x - 20, y + 12), (x - 5, y + 12), (x - 4, y + 19), (x - 10, y + 23.6), (x - 17, y + 20)])
        a._sep(m, INK, True)
        plain(a, m, RED[0])
        a.ell(x - 11, y + 21, 4.8, 3, [RED[2], ROSE[2]], clip=m)
        plain(a, m & ~np.roll(m, 3, 0) & (np.abs(a.xx - a.at(x - 14, y)[0]) < 2.6), WHITE)
        stache = stache or ((0, 13), (-37, 15))
    if mouth == "blow":
        # 잔뜩 부푼 볼
        q = 10.6 if mood == "keen" else 9
        a.ell(x + 2, y + 12, q, q * 0.92, skin.muz, sep=skin.fur[0], full=True, bias=0.16)
        a.ell(x + 5, y + 15.4, 3, 1.8, [ROSE[1], ROSE[2]])
    # 콧수염
    near, far = stache or ((-7, 22), (-34, 20))
    s = [IV[1], IV[2], IV[3], WHITE]
    for (tx, ty), (rx, ry), w in ((far, (-24, 10), 2.8), (near, (-21, 10), 3.4)):
        # 뿌리에서 부풀었다가 끝이 말리는 팔자수염
        ex, ey = x + tx, y + ty
        mx, my = x + rx + (tx - rx) * 0.55, y + ry + (ty - ry) * 0.28
        m = a.limb([(x + rx, y + ry), (mx, my), (ex, ey)], [w * 0.75, w, 0.5], s, sep=INK, full=True, bias=0.05)
        a.line([(x + rx, y + ry + 1), (mx, my + 1), (ex, ey)], IV[1], m)
    if mouth == "blow":
        a.ell(x - 18, y + 14.4, 4.2, 4, skin.muz, sep=INK, full=True)
        a.ell(x - 19, y + 14.4, 2.2, 2.2, [INK])
    # 안경. 코다리가 주둥이를 건넌다
    a.limb([(x - 8, y - 5), (x - 4.6, y - 7), (x - 1, y - 5)], [1, 1, 1], BRASS[1:], sep=INK, full=True)
    lens(a, x - 12.4, y - 5, 5.4, skin, mood, False)
    lens(a, x + 5, y - 4.4, 6.6, skin, mood, True)
    # 흰 눈썹
    for bx, w, d in ((x - 12.6, 4.4, 1), (x + 6, 6, -1)):
        a.limb([(bx - w, y - 12.6 - brow * d * 0.8), (bx, y - 14.6), (bx + w, y - 12.6 + brow * d * 0.8), (bx + w + 2, y - 9.6 + brow * d)], [1.2, 2.2, 1.8, 0.5], s, sep=INK, full=True)


def topknot(a: Big, x: float, y: float, loose: bool = False) -> None:
    """상투와 말총 망건. loose면 상투가 풀려 흩날린다. (x, y)는 머리 가운데"""
    s = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
    if loose:
        for p in ([(x + 3, y - 16), (x - 2, y - 25), (x - 10, y - 27)], [(x + 4, y - 16), (x + 3, y - 27), (x - 1, y - 33)], [(x + 6, y - 16), (x + 11, y - 26), (x + 19, y - 28)], [(x + 7, y - 15), (x + 17, y - 21), (x + 25, y - 18)]):
            a.limb(p, [2.8, 2.6, 0.5], s, sep=INK, full=True, bias=0.2)
    else:
        m = a.limb([(x + 4, y - 19), (x + 4, y - 24), (x + 5, y - 28)], [3.6, 5.4, 4], s, sep=INK, full=True, bias=0.12)
        for dx in (-1.6, 1.8):
            a.line([(x + 4 + dx, y - 30), (x + 4 + dx * 1.6, y - 25), (x + 4 + dx, y - 20)], HAIR[0], m)
        a.limb([(x - 0.4, y - 19.6), (x + 8.4, y - 19.4)], [1.5, 1.5], RED[1:], sep=INK, full=True)
        # 동곳
        a.ell(x + 4.6, y - 31.4, 1.7, 1.7, P["teal"][1:], sep=INK, full=True)
    top = np.hypot((a.xx - a.at(x, y)[0]) / 21, (a.yy - a.at(x, y)[1]) / 18.6) <= 1
    m = a.limb([(x - 17, y - 11), (x - 5, y - 16.4), (x + 8, y - 15.6), (x + 20, y - 7)], [2.6, 2.8, 2.8, 2.4], [HAIR[0], HAIR[1], HAIR[2]], sep=INK, full=True, clip=top)
    ax, ay = a.ip(x, y)
    # 비치는 말총 그물
    a.tone(m & (((a.xx - ax) + (a.yy - ay)) % 4 == 0) & ((a.yy - ay) % 2 == 0), HAIR, 1)


# ---------------------------------------------------------------- 몸
@dataclass(frozen=True)
class Stand:
    """팔은 (팔꿈치, 앞발, 발톱이 향하는 각도)"""

    head: Pt = (54, 35)
    lean: float = 0
    off: Pt = (0, 0)
    far_arm: tuple[Pt, Pt, float] = ((33, 66), (25, 62), 150)
    near_arm: tuple[Pt, Pt, float] = ((92, 70), (76, 78), 190)
    feet: tuple[float, float] = (48, 76)
    mood: str = "calm"
    mouth: str = "shut"
    tilt: float = 0
    brow: float = 0


def sleeve_arm(a: Big, sh: Pt, arm: tuple[Pt, Pt, float], skin: Skin, far: bool) -> None:
    """저고리 소매를 걷어 올린 팔과 흙 묻은 앞발"""
    el, hd, deg = arm
    a.limb([el, hd], [6.6, 6], skin.fur[:-1] if far else skin.fur, sep=INK, full=True, bias=-0.05)
    r = skin.sleeve[:3] if far else skin.sleeve
    m = a.limb([sh, ((sh[0] + el[0]) / 2, (sh[1] + el[1]) / 2), el], [9, 9.4, 8.4], r, sep=INK, full=True)
    dx, dy = el[0] - sh[0], el[1] - sh[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    for t0, s0, t1, s1 in ((n - 7, -6, n, 0), (n - 2, 6, n - 8, 1), (2, 4, 9, 1)):
        a.fold([(sh[0] + ux * t0 - uy * s0, sh[1] + uy * t0 + ux * s0), (sh[0] + ux * t1 - uy * s1, sh[1] + uy * t1 + ux * s1)], m, r, 1.1)
    fx, fy = hd[0] - el[0], hd[1] - el[1]
    n = math.hypot(fx, fy) or 1
    fx, fy = fx / n, fy / n
    c = (el[0] + fx * 5, el[1] + fy * 5)
    a.band([(c[0] - fy * 7, c[1] + fx * 7), (c[0] + fx * 1.4, c[1] + fy * 1.4), (c[0] + fy * 7, c[1] - fx * 7)], 2.1, r[-3:], sep=INK)
    spade(a, *hd, deg, skin.hand[:-1] if far else skin.hand)


def trunk(a: Big, skin: Skin, puff: float = 0) -> None:
    """조끼를 걸친 둥근 배. 좌표는 똑바로 선 몸 기준"""
    body = a.limb([(63, 50), (61, 62), (62, 73)], [19, 25 + puff, 23.6 + puff], skin.vest, sep=INK, full=True, bias=-0.06)
    # 깃 사이로 보이는 저고리
    v = body & a.shape([(38, 40), (72, 38), (62, 54), (51, 66), (43, 56)], False)
    a.puff(v, skin.sleeve, 8, bias=0.05)
    a.line([(64, 46), (53, 57), (50, 64)], skin.sleeve[1], v)
    a.limb([(72, 38), (64, 52), (51.6, 66), (50, 78), (51, 94)], [1.9] * 5, skin.trim, sep=INK, full=True, clip=body)
    a.limb([(36, 46), (42, 57), (49, 66)], [1.9] * 3, skin.trim, sep=INK, full=True, clip=body)
    for y in (73, 82):
        a.ell(54.6, y, 2.5, 2.5, BRASS, sep=INK, full=True)
    for p, w in (([(84, 66), (77, 72), (70, 73)], 1.4), ([(84, 84), (76, 82), (68, 84)], 1.3), ([(40, 80), (43, 86), (46, 88)], 1.1), ([(62, 90), (64, 84), (63, 78)], 1.1)):
        a.fold(p, body & ~v, skin.vest, w)
    # 굴을 파다 묻은 흙
    for q in ([(66, 62), (71, 60), (73, 64), (69, 67)], [(40, 72), (44, 70), (45, 75), (41, 78)], [(78, 88), (84, 84), (85, 88), (80, 92)]):
        m = body & ~v & a.shape(q)
        plain(a, m, DIRT[2])
        plain(a, m & (a.yy + a.xx * 0.3 > sum(p[1] + p[0] * 0.3 for p in q) / 4 + a.off[1]), DIRT[1])


def pouch(a: Big, x: float, y: float, sway: float = 0) -> None:
    """허리에 찬 복주머니"""
    a.line([(x, y - 6), (x + sway, y)], BRASS[2])
    a.ell(x + sway, y + 4.6, 5, 4.8, RED, sep=INK, full=True)
    a.limb([(x + sway - 2.6, y), (x + sway + 2.6, y)], [1.3, 1.3], BRASS[1:], sep=INK, full=True)
    a.px([(x + sway - 1, y + 4), (x + sway, y + 3), (x + sway + 1, y + 4), (x + sway, y + 5)], BRASS[3])


def world(a: Big, up: tuple[float, Pt, Pt], p: Pt) -> Pt:
    a.pose(*up)
    r = a.at(*p)
    a.pose()
    return r


def breeches(a: Big, d: Stand, skin: Skin) -> None:
    up = (d.lean, (62, 86), d.off)
    for i, x in enumerate((d.feet[1], d.feet[0])):
        far = i == 0
        foot(a, x, skin.hand, far)
        hx, hy = world(a, up, (72 if far else 54, 87))
        m = a.limb([(hx, hy), ((hx + x + 4) / 2, 92), (x + 3.4, 96)], [12.4, 10.2, 7.4], skin.pants[:3] if far else skin.pants, sep=INK, full=True)
        for x0 in (-3, 6):
            a.fold([(x + x0 + (hx - x) * 0.4, 91), (x + x0 * 0.6 + 2, 98)], m, skin.pants, 1)
        # 대님
        a.limb([(x - 4, 100.4), (x + 3, 101.4), (x + 10, 100)], [1.4] * 3, BLUE[1:4] if skin is MOLE else skin.trim, sep=INK, full=True)


def skull(a: Big, d: Stand, skin: Skin) -> None:
    x, y = d.head
    m = a.ell(x, y, 21, 18.6, skin.fur, sep=INK, full=True, bias=-0.02)
    # 벨벳 같은 털결
    rng = np.random.default_rng(5)
    for _ in range(15):
        px, py = x + rng.integers(4, 18), y + rng.integers(4, 15)
        a.tone(a.wedge([(px, py), (px + 1.6, py + 3)], 0.6) & m, skin.fur, 1)


def mole(d: Stand, skin: Skin = MOLE, knot: bool = True, mane: Callable[[Big], None] | None = None, before: Callable[[Big], None] | None = None, mid: Callable[[Big], None] | None = None) -> Big:
    a = Big(SIDE, SIDE)
    up = (d.lean, (62, 86), d.off)
    if before:
        before(a)
    sleeve_arm(a, world(a, up, (44, 52)), d.far_arm, skin, True)
    breeches(a, d, skin)
    a.pose(*up)
    trunk(a, skin)
    pouch(a, 67, 88, d.lean * -0.12)
    a.pose()
    if mane:
        mane(a)
    x, y = d.head
    a.pose(d.tilt, (x, y + 10))
    skull(a, d, skin)
    if knot:
        topknot(a, x, y, d.mood == "hurt")
    visage(a, x, y, skin, d.mood, d.mouth, brow=d.brow)
    a.pose()
    if mid:
        mid(a)
    sleeve_arm(a, world(a, up, (80, 54)), d.near_arm, skin, False)
    return a


def own(f: int) -> Big:
    """제 모습"""
    if f in (0, 1):
        def puffing(a: Big) -> None:
            a.pose()
            smoke(a, *pipe(a, (38, 48 + f), 202), f)
        a = mole(Stand(head=(54, 35 + f), off=(0, f), far_arm=((32, 68 + f), (24, 65 + f), 118), near_arm=((92, 69 + f), (78, 75 + f), 184)), mid=puffing)
    elif f == 2:
        a = mole(Stand(head=(60, 36), lean=6, off=(0, 0), far_arm=((36, 68), (24, 74), 200), near_arm=((95, 40), (90, 22), 100), mood="keen", brow=-2, tilt=6, feet=(46, 80)),
                 mid=lambda a: smoke(a, *pipe(a, (44, 49), 196, 24), 1))
    elif f == 3:
        a = mole(Stand(head=(46, 42), lean=-20, off=(-2, 1), far_arm=((24, 72), (17, 86), 250), near_arm=((58, 76), (39, 92), 244), mood="keen", mouth="open", brow=-2, tilt=-8, feet=(56, 88)))
        for x, y, g in ((1, 92, False), (3, 101, True), (21, 101, True), (2, 78, False), (47, 100, False), (28, 74, False)):
            clod(a, x, y, g)
    elif f == 4:
        a = mole(Stand(head=(57, 36), lean=3, far_arm=((25, 53), (14, 28), 105), near_arm=((95, 58), (96, 40), 80), mood="joy", mouth="open", brow=1, tilt=4))
        for x, y, g in ((8, 72, -24), (36, 10, 10), (100, 12, 26)):
            charm_slip(a, x, y, g)
        for x, y in ((20, 84), (48, 5), (84, 10)):
            star(a, x, y)
    else:
        a = mole(Stand(head=(64, 38), lean=12, off=(2, 0), far_arm=((32, 60), (16, 42), 112), near_arm=((96, 67), (94, 51), 66), mood="hurt", mouth="open", brow=2, tilt=14, feet=(44, 78)))
        pipe(a, (22, 76), 150, 18)
    return a


# ---------------------------------------------------------------- 해
CORONA = [RED[1], FIRE[1], FIRE[2], FIRE[3], FIRE[4]]


def corona(cx: float, cy: float, r: float, ln: float, ph: float, n: int = 13, droop: bool = False) -> Callable[[Big], None]:
    """얼굴 둘레의 불꽃 갈기. ph는 불꽃이 휘는 방향"""
    def draw(a: Big) -> None:
        m = np.zeros((a.h, a.w), bool)
        for i in range(n):
            t = 360 * i / n + ph * 8
            k = ln * (1 if i % 2 else 0.66)
            if droop:
                k *= 0.75 if i % 3 else 0.3
            p = [polar((cx, cy), t, r - 6), polar((cx, cy), t + 6 * ph, r + k * 0.5), polar((cx, cy), t + 18 * ph, r + k)]
            m |= a.wedge(p, 7.4, 0.4)
        m |= np.hypot(a.xx - cx, a.yy - cy) < r
        a._sep(m, INK, True)
        d = np.hypot(a.xx - cx, a.yy - cy) - r
        q = np.pad(m, 1)
        oy, ox = np.nonzero(~q & (np.roll(q, 1, 0) | np.roll(q, -1, 0) | np.roll(q, 1, 1) | np.roll(q, -1, 1)))
        e = np.hypot(a.xx[..., None] + 1 - ox, a.yy[..., None] + 1 - oy).min(-1) - np.maximum(d, 0) * 0.08
        a._put(m, a._tidy(m, sum((e > c).astype(int) for c in (1.3, 2.8, 4.6, 7))), CORONA)
    return draw


def ember(a: Big, x: int, y: int) -> None:
    a.cv.grid(x, y, ["..k..", ".krk.", ".krk.", "kroyk", "koyyk", ".kkk."], {"k": INK, "r": FIRE[1], "o": FIRE[2], "y": FIRE[4]})


def sun(f: int) -> Big:
    if f in (0, 1):
        a = mole(Stand(head=(54, 40 + f), off=(0, f), far_arm=((30, 74 + f), (24, 84 + f), 230), near_arm=((92, 72 + f), (88, 84 + f), 300), mood="keen", brow=-2), SOL, False,
                 corona(56, 41 + f, 23, 13 + f * 1.4, 1 if f else -1))
        for x, y in ((6, 62 - f * 4), (100, 54 - f * 5)):
            ember(a, x, y)
    elif f == 2:
        a = mole(Stand(head=(54, 42), far_arm=((25, 73), (17, 63), 125), near_arm=((93, 64), (95, 49), 80), mood="glow", mouth="open", brow=-2), SOL, False, corona(56, 43, 25, 14.6, 1, 15))
        for x, y in ((3, 82), (12, 92), (102, 66), (3, 18)):
            ember(a, x, y)
    else:
        a = mole(Stand(head=(62, 42), lean=10, off=(2, 0), far_arm=((32, 64), (16, 48), 112), near_arm=((96, 71), (94, 57), 66), mood="hurt", mouth="open", brow=2, tilt=12, feet=(44, 78)), SOL, False,
                 corona(63, 43, 22, 11, -1, 13, True))
        smoke(a, 26, 28, 0)
        smoke(a, 98, 34, 1)
    return a


# ---------------------------------------------------------------- 구름
def billow(a: Big, puffs: Sequence[tuple[float, float, float]], ramp: Ramp = PUFF) -> None:
    for x, y, r in puffs:
        a.ell(x, y, r, r * 0.92, ramp, sep=ramp[0], full=True, bias=0.12)


def drop(a: Big, x: int, y: int) -> None:
    a.cv.grid(x, y, ["..k..", ".kbk.", ".kbk.", "kwbbk", "kbbdk", ".kkk."], {"k": INK, "b": BLUE[4], "w": WHITE, "d": BLUE[3]})


def bolt(a: Big, x: float, y: float, k: float = 1) -> None:
    a.poly([(x + 4 * k, y), (x - 3 * k, y + 9 * k), (x + 1 * k, y + 9 * k), (x - 4 * k, y + 19 * k), (x + 7 * k, y + 6 * k), (x + 3 * k, y + 6 * k), (x + 8 * k, y)], BRASS[3], sep=INK, full=True)
    a.line([(x + 6 * k, y + 1), (x + 3 * k, y + 6 * k)], WHITE)


def cloud(f: int) -> Big:
    a = Big(SIDE, SIDE)
    b = 1 if f == 1 else 0
    cx, cy = (61, 40) if f == 3 else (54, 37 if f == 2 else 40 + b)
    k = 1.03 if f == 2 else 1
    # 구름 밑으로 비어져 나온 발은 둔갑하지 못했다
    foot(a, 78, PINK, True, 104.6)
    foot(a, 50, PINK, False, 104.6)
    a.limb([(52, 90), (54, 99)], [6, 5], MOLE.fur, sep=INK, full=True)
    a.limb([(80, 90), (82, 99)], [6, 5], MOLE.fur[:3], sep=INK, full=True)
    ox, oy = (1, 0) if f == 3 else (-1, -5) if f == 2 else (0, b)
    back = [(20, 74, 12), (95, 72, 12.4), (32, 58, 13), (90, 54, 15), (76, 40, 16), (36, 42, 13), (56, 26, 17), (74, 28, 13), (62, 60, 18)]
    front = [(24, 86, 9.6), (100, 84, 8.6), (86, 88, 11.6), (68, 90, 12), (46, 90, 12), (34, 78, 13.6), (84, 74, 14), (58, 76, 19)]
    if f == 3:
        back = [(20, 74, 9), (90, 74, 13), (36, 60, 10), (90, 54, 11), (78, 40, 15), (40, 44, 9), (57, 28, 13), (74, 30, 10), (62, 60, 18)]
    a._sep(np.zeros((a.h, a.w), bool), None)
    m = np.zeros((a.h, a.w), bool)
    for x, y, r in back + front:
        m |= np.hypot((a.xx - 56 - ox - (x - 56) * k), (a.yy - 64 - oy - (y - 64) * k) / 0.92) <= r * k
    a._sep(m, INK, True)
    billow(a, [(56 + ox + (x - 56) * k, 64 + oy + (y - 64) * k, r * k) for x, y, r in back + front])
    # 비 머금은 아랫배
    a.tone(m & (a.yy > 88 + oy), PUFF, -1)
    a.ell(cx, cy, 21, 18.6, PUFF, sep=PUFF[0], full=True, bias=0.14)
    if f == 2:
        # 쳐든 손이 코와 수염을 가리지 않게 먼저 그린다
        billow(a, [(18, 56, 8), (12, 50, 6), (20, 47, 5.4)])
    visage(a, cx, cy, NIMBUS, {2: "keen", 3: "hurt"}.get(f, "calm"), "open" if f > 1 else "shut", brow={2: -2, 3: 2}.get(f, 0))
    if f in (0, 1):
        billow(a, [(28, 72 + b, 8), (22, 68 + b, 5.6), (30, 66 + b, 5)])
        billow(a, [(82, 70 + b, 9.4), (74, 74 + b, 7), (78, 79 + b, 5.6)])
        for x, y in ((14, 96), (30, 99), (64, 97), (100, 95)):
            drop(a, x, y + b * 3)
    elif f == 2:
        billow(a, [(94, 56, 9), (100, 49, 6), (92, 46, 6)])
        for x, y in ((8, 88), (36, 96), (64, 95), (96, 100), (103, 90)):
            drop(a, x, y)
        bolt(a, 22, 84, 1.1)
        bolt(a, 90, 83, 1.1)
    else:
        billow(a, [(92, 66, 9), (98, 60, 6)])
        for x, y, r in ((10, 40, 5), (17, 35, 3.4), (8, 62, 3.4), (22, 22, 4)):
            a.ell(x, y, r, r * 0.9, PUFF, sep=INK, full=True)
    return a


# ---------------------------------------------------------------- 바람
def swirl(a: Big, rows: Sequence[tuple[float, float, float, float]], ph: float) -> None:
    """회오리 몸. (가운데 x, y, 가로 반지름, 세로 반지름)을 아래에서 위로 쌓는다"""
    for i, (x, y, rx, ry) in enumerate(rows):
        m = a.ell(x, y, rx, ry, GALE, sep=INK if i == 0 else TEAL[0], full=True, bias=0.05)
        # 휘감기는 줄기
        for t0, c in ((ph + i * 70, WHITE), (ph + i * 70 + 150, TEAL[1])):
            arc = ring(x, y, rx * 0.82, ry * 0.62, 190 + (t0 % 60), 290 + (t0 % 60))
            plain(a, a.wedge(arc, 1.0, 0.5) & m, c)


def gust(a: Big, pts: Sequence[Pt], w: float = 2.2) -> None:
    a.limb(pts, [0.6, *[w] * (len(pts) - 2), w * 0.6], [TEAL[2], TEAL[3], STEEL[4]], sep=INK, full=True)


def leaf(a: Big, x: int, y: int, flip: bool = False) -> None:
    rows = ["....kkk", "..kkgGk", ".kgGdGk", "kgGdGk.", "kGdGk..", ".kkk..."]
    a.cv.grid(x, y, [r[::-1] for r in rows] if flip else rows, {"k": INK, "g": LEAF[4], "G": LEAF[3], "d": LEAF[2]})


def wind(f: int) -> Big:
    a = Big(SIDE, SIDE)
    b = 1 if f == 1 else 0
    s = -1 if b else 1
    if f == 3:
        rows = [(58, 104, 7, 4), (66, 97, 13, 6), (56, 88, 19, 8), (70, 77, 24, 9.6), (60, 64, 26, 11)]
        cx, cy = 64, 38
    else:
        rows = [(60, 105, 6, 3.6), (57 + s, 99, 11, 5.4), (61 - s, 91, 17, 7), (58 + s, 81, 23, 8.6), (62 - s, 70, 28, 10), (58 + s, 58 + b, 31, 11.4)]
        cx, cy = 54, 36 + b
    # 몸통에서 풀려 나온 바람 꼬리
    gust(a, [(84, 66), (100, 60 + s), (107, 68), (101, 74), (97, 69)], 2.4)
    gust(a, [(34, 80), (16, 82 - s), (9, 75), (15, 70), (19, 75)], 2.2)
    # 회오리 속에서 빠져나온 발
    a.limb([(66, 95), (80, 93)], [5, 4.4], MOLE.fur[:3], sep=INK, full=True)
    for t in (-46, -16, 14, 44):
        p = polar((86, 88), 24 + t, 8)
        a.limb([p, polar((86, 88), 24 + t, 12)], [1.4, 0.6], NAIL, sep=INK, full=True)
        a.ell(*p, 2.7, 2.7, PINK, sep=INK, full=True)
    a.ell(86, 88, 7.6, 6.6, PINK, rot=-24, sep=INK, full=True)
    a.ell(85.4, 88.6, 4.2, 3.4, [ROSE[2], GLOW], rot=-24, bias=0.2)
    swirl(a, rows, 20 + b * 30 + f * 10)
    if f == 2:
        # 볼에 모은 바람을 한꺼번에 내뿜는다
        cy = 40
    a.limb([(cx + 14, cy - 8), (cx + 26, cy - 14), (cx + 38, cy - 10 + b * 2)], [6, 4, 0.6], GALE, sep=INK, full=True)
    a.limb([(cx + 12, cy - 2), (cx + 28, cy - 4), (cx + 42, cy + 2 - b * 2)], [7, 4.4, 0.6], GALE, sep=INK, full=True)
    a.limb([(cx + 2, cy - 14), (cx + 14, cy - 22), (cx + 28, cy - 22 + b)], [6, 4, 0.6], GALE, sep=INK, full=True)
    a.ell(cx, cy, 21, 18.6, GALE, sep=INK, full=True, bias=0.05)
    mood = {2: "keen", 3: "hurt"}.get(f, "calm")
    visage(a, cx, cy, WIND, mood, "open" if f == 3 else "blow", stache=((2, 17), (-38, 13)) if f < 2 else ((4, 9), (-37, 7)) if f == 2 else None, brow={2: -2, 3: 2}.get(f, 0))
    if f == 2:
        gust(a, [(30, 54), (18, 54), (8, 48), (4, 41), (10, 38), (12, 44)], 2.4)
        gust(a, [(31, 57), (20, 62), (9, 62), (3, 67), (9, 71), (12, 66)], 2.4)
        gust(a, [(30, 55), (18, 58), (4, 56)], 1.8)
        for x, y in ((14, 30), (20, 74), (4, 82)):
            leaf(a, x, y, x % 4 == 0)
    else:
        for x, y in (((14, 52 + b * 2), (99, 94 - b * 3), (24, 94 - b * 2)) if f < 2 else ((12, 40), (18, 96), (100, 96), (94, 12))):
            leaf(a, x, y, x % 4 == 0)
    return a


# ---------------------------------------------------------------- 돌부처
def moss(a: Big, m: np.ndarray, pts: Sequence[tuple[float, float, float]]) -> None:
    """돌에 낀 이끼. 위는 밝고 아래로 흘러내린다"""
    for x, y, r in pts:
        q = a.ell(x, y, r, r * 0.6, LEAF[2:5], clip=m, bias=0.2)
        for i in (-0.5, 0.1, 0.6):
            a.line([(x + r * i, y), (x + r * i, y + r * (0.7 + (i > 0) * 0.4))], LEAF[2], m & ~q)


def buddha(f: int) -> Big:
    a = Big(SIDE, SIDE)
    tilt = 7 if f == 3 else 0
    cx, cy = (57, 42)
    if f == 2:
        # 광배
        for r, c in ((40, BRASS[2]), (35, BRASS[3]), (31, FIRE[4])):
            m = np.hypot(a.xx - cx - 2, a.yy - cy) < r
            # 콧수염과 팔 사이로 조각이 새지 않게 왼쪽 아래를 비운다
            plain(a, m & (a.yy < 88) & ~((a.xx < 38) & (a.yy > 46)), c)
        for i in range(16):
            t = math.radians(i * 22.5 + 8)
            a.line([(cx + 2 + math.cos(t) * 32, cy + math.sin(t) * 32), (cx + 2 + math.cos(t) * 38, cy + math.sin(t) * 38)], BRASS[1])
    a.pose(tilt, (60, 100))
    # 바위 하나를 통째로 깎은 몸
    m = a.shape([(37, 56), (46, 50), (72, 50), (82, 57), (86, 78), (90, 97), (30, 97), (33, 78)], False)
    a.puff(m, STONE, 10, sep=INK, full=True, bias=0.02)
    for p in ([(80, 58), (62, 72), (40, 78)], [(83, 66), (66, 79), (38, 85)], [(85, 75), (70, 86), (42, 92)], [(86, 86), (76, 92), (64, 95)]):
        a.fold(p, m, STONE, 1.2)
    # 무릎에 얹은 손과 치켜든 손
    if f == 2:
        a.limb([(40, 62), (30, 68), (20, 62)], [7, 6.6, 5.6], STONE, sep=INK, full=True)
        spade(a, 16, 56, 110, STONE, STONE[1:], 0.9, False)
    else:
        a.limb([(42, 62), (38, 74), (42, 78)], [7, 6.6, 5.6], STONE, sep=INK, full=True)
        # 벌린 입 밑으로 손을 내린다
        spade(a, 42, 79 if f == 3 else 73, 96, STONE, STONE[1:], 0.72, False)
    a.limb([(80, 62), (86, 78), (72, 87)], [7.4, 7.6, 6], STONE, sep=INK, full=True)
    spade(a, 66, 88, 184, STONE, STONE[1:], 0.72, False)
    # 길게 늘어진 귀와 머리
    x, y = cx, cy
    a.limb([(x + 18, y - 4), (x + 21, y + 6), (x + 19, y + 15)], [4, 3.6, 4], STONE, sep=INK, full=True)
    h = a.shape([(x - 19, y - 14), (x + 18, y - 14), (x + 20, y + 4), (x + 13, y + 17), (x - 8, y + 18), (x - 19, y + 8)])
    a.puff(h, STONE, 9, sep=INK, full=True, bias=0.03)
    mood = {1: "peek", 2: "glow", 3: "hurt"}.get(f, "doze")
    visage(a, x, y, BUDDHA, mood, "open" if f == 3 else "shut", brow={3: 2}.get(f, 0))
    # 넓적한 돌갓
    a.pose(tilt + (9 if f == 3 else 0), (60, 60), (0, 1 if f == 1 else -3 if f == 3 else 0))
    c = a.shape([(x - 10, y - 21), (x - 7, y - 29), (x + 9, y - 29), (x + 12, y - 21)], False)
    a.puff(c, STONE, 5, sep=INK, full=True)
    g = a.shape([(x - 28, y - 21), (x + 28, y - 21), (x + 30, y - 15), (x - 30, y - 15)], False)
    a.puff(g, STONE, 4, sep=INK, full=True)
    a.line([(x - 26, y - 20), (x + 26, y - 20)], STONE[3], g)
    moss(a, g | c, [(x - 20, y - 20, 7), (x + 18, y - 21, 8), (x + 2, y - 29, 6)])
    a.pose(tilt, (60, 100))
    moss(a, m, [(79, 57, 7), (36, 88, 6)])
    a.pose()
    # 연꽃 받침. 꽃잎이 가운데로 갈수록 앞에 온다
    base = a.shape([(24, 103), (96, 103), (92, 109), (28, 109)], False)
    a.puff(base, STONE, 5, sep=INK, full=True)
    for x, w in ((23, -7), (97, 7), (36, -4), (84, 4), (48, -2), (72, 2), (60, 0)):
        q = a.shape([(x + w, 92), (x + 5 + w * 0.6, 96), (x + 8 + w * 0.2, 101), (x + 5, 108), (x - 5, 108), (x - 8 + w * 0.2, 101), (x - 5 + w * 0.6, 96)], False)
        a.puff(q, STONE, 5, sep=INK, full=True, bias=0.05)
        # 꽃잎 끝의 도톰한 테와 가운데 골
        a.line([(x - 6 + w * 0.2, 101), (x - 3.4 + w * 0.6, 97), (x + w * 0.9, 94)], STONE[3], q)
        a.line([(x + w * 0.5, 99), (x, 106)], STONE[0], q)
        base |= q
    moss(a, base, [(33, 98, 6), (88, 99, 6), (61, 97, 4)])
    a.pose(tilt, (60, 100))
    crack = [[(76, 68), (79, 72), (77, 76), (81, 80)], [(52, 92), (55, 95), (53, 98)]]
    if f == 3:
        crack += [[(x + 14, y - 12), (x + 10, y - 8), (x + 15, y), (x + 11, y + 6)], [(56, 64), (61, 69), (57, 74), (63, 80)], [(70, 60), (66, 66)]]
    for p in crack:
        a.line(p, INK)
    a.pose()
    if f == 3:
        for x0, y0 in ((8, 44), (100, 40), (14, 70), (102, 72), (20, 26)):
            a.cv.grid(x0, y0, ["..kkk.", ".kaabk", "kaabbk", "kbbck.", ".kkk.."], {"k": INK, "a": IV[2], "b": IV[1], "c": IV[0]})
    if f == 1:
        # 숨을 참느라 나는 땀
        a.cv.grid(82, 30, ["..k..", ".kbk.", "kwbbk", "kbbdk", ".kkk."], {"k": INK, "b": BLUE[4], "w": WHITE, "d": BLUE[3]})
    return a


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """돌부처 조각. 붉은 끈을 꿰었다"""
    c = Cv(24, 24)
    lg = {"k": INK, "d": STONE[0], "a": STONE[1], "b": STONE[2], "c": STONE[3], "w": IV[3], "r": RED[2], "R": RED[1], "o": RED[3], "G": LEAF[4], "g": LEAF[3], "h": LEAF[2]}
    c.grid(1, 0, [
        ".........kkkk.........",
        "........krookk........",
        "........kRkkRk........",
        ".......kkkrRkkk.......",
        "......kcccRrbbak......",
        ".kkkkkkccbbbbaakkkkkk.",
        "kccGGGcccbbbbbbgGgbaak",
        "kaahghaaaaaaaaadhgaadk",
        ".kkkkhkkkkkkkkkkkhkkk.",
        "...kakccccrbbbbakak...",
        "...kbkccccbbbbbakak...",
        "...kbkckkkbbkkkakak...",
        "...kbkcccbabbbaakak...",
        "...kakcwwwawwwaakdk...",
        "....kkwwkbbkwwadkk....",
        "......kwbkkkbwdk......",
        "....kkkkabbaadkkkk....",
        "...kccbbkkkkkkbbaak...",
        "..kccbaaabccbaaGgaak..",
        "..kcbbbakcbckbgghadk..",
        "..kcbaabkbcbkaahaaadk.",
        "..kbaaaaakkkaaaaadkk..",
        "...kkaadkkkkkdaakk....",
        ".....kkk.....kkk......",
    ], lg)
    return c


# ---------------------------------------------------------------- 저장
FORMS: Sequence[tuple[Callable[[int], Big], Sequence[str]]] = (
    (own, ("idle", "breathe", "ready", "strike", "cast", "hurt")),
    *((form, ("idle", "breathe", "cast", "hurt")) for form in (sun, cloud, wind, buddha)),
)


def main() -> None:
    im = sheet([[draw(f).cv for f in range(5)] for draw in MOBS.values()], 48, 48)
    frames = [[draw(f) for f in range(len(cols))] for draw, cols in FORMS]
    for row in frames:
        for a in row:
            a.outline()
            low = int(np.nonzero(a._alpha().any(1))[0].max())
            a.cv = a.cv.shift(0, GROUND - low)
    king = sheet([[a.cv for a in row] for row in frames], SIDE, SIDE)
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        icon = charm().im
        for bg, c in (("grass", "#606c3c"), ("cave", "#30281f")):
            preview(im, out / f"mobs_{bg}.png", 4, c, (48, 48))
            preview(king, out / f"king_{bg}.png", 3, c, (SIDE, SIDE))
            preview(icon, out / f"charm_{bg}.png", 12, c)
    check_mobs("mobs_molehill", im)
    for (draw, _), row in zip(FORMS, frames):
        check_king(draw.__name__, row)
    assert not off_palette(king), f"공용 색 밖 {off_palette(king)}"
    save(im, "mobs_molehill.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    top = int(np.nonzero(np.array(frames[0][0].cv.im)[:, :, 3])[0].min())
    save(king, "boss_moleking.png", {
        "fw": SIDE, "fh": SIDE, "ox": 60, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for _, cols in FORMS],
    })


if __name__ == "__main__":
    main()
