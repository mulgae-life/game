"""운영자의 시험장의 몹 넷(시험용 다람쥐, 이름 없음, 붙여넣기, 나중에 그릴 몹)과 왕 보스_최종_진짜최종, 왕의 노리개.

실행: python3 tools/art/den_testroom.py [--preview 폴더]
결과: public/assets/mobs_testroom.png/json(48x48, 다섯 칸씩 네 줄), public/assets/boss_finalking.png/json(176x160, 한 줄 일곱 칸)
칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 바닥 외곽선은 칸 높이 - 3.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, face, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet
from tiger_clocktiger import Rig

P = PAL
DIRT, PAPER, IV, BRASS, RED, LACQ = P["dirt"], P["paper"], P["ivory"], P["brass"], P["red"], P["lacquer"]
ROSE, NIGHT, TEAL, FIRE, BLUE, STEEL = P["rose"], P["night"], P["teal"], P["fire"], P["blue"], P["steel"]
FOX, LEAF, PUR, HAIR, ROCK, HEAL = P["fox"], P["leaf"], P["purple"], P["hair"], P["rock"], P["heal"]
GLOW = P["glow"][0]

FW = FH = 48
FOOT = 45
KW, KH = 176, 160
KFOOT = 157


# ================================================================ 함께 쓰는 붓
def part(a: Big, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, bias: float = 0) -> np.ndarray:
    return a.limb(pts, rr, ramp, sep=INK, full=True, bias=bias)


def blob(a: Big, x: float, y: float, rx: float, ry: float, ramp: Ramp, rot: float = 0, bias: float = 0) -> np.ndarray:
    return a.ell(x, y, rx, ry, ramp, rot=rot, sep=INK, full=True, bias=bias)


def slab(a: Big, pts: Sequence[Pt], ramp: Ramp, r: float = 4, smooth: bool = False, bias: float = 0) -> np.ndarray:
    return a.puff(a.shape(pts, smooth), ramp, r, sep=INK, full=True, bias=bias)


def over(a: Big, draw: Callable[[Big], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Rig(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def dash(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선. 칸 가장자리 한 줄은 비운다"""
    inside = (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, inside)


def star(a: Big, x: int, y: int, c: str = BRASS[3], n: int = 1) -> None:
    for i in range(-n, n + 1):
        a.cv.px(x + i, y, c).px(x, y + i, c)


def arc(x: float, y: float, rx: float, ry: float, t0: float, t1: float, n: int = 14) -> list[Pt]:
    return [(x + math.cos(math.radians(t)) * rx, y - math.sin(math.radians(t)) * ry) for t in np.linspace(t0, t1, n)]


def grow(m: np.ndarray, diagonal: bool = True) -> np.ndarray:
    p = np.pad(m, 1)
    out = p.copy()
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            if diagonal or not (i and j):
                out |= np.roll(p, (j, i), (0, 1))
    return out[1:-1, 1:-1]


def sketch(a: Big, strokes: Sequence[Sequence[Pt]], fills: Sequence[np.ndarray] = (), w: float = 0.95, soft: Sequence[Sequence[Pt]] = ()) -> None:
    """연필 밑그림. 짙은 선 둘레에 오려 낸 종이 테를 둘러 어느 바탕에서도 보이게 한다.
    soft는 비껴 그은 둘째 선"""
    core = np.zeros((a.h, a.w), bool)
    thin = np.zeros_like(core)
    for s in strokes:
        core |= a.wedge(s, w, w)
    for s in soft:
        thin |= a.wedge(s, 0.6, 0.6)
    body = np.zeros_like(core)
    for f in fills:
        body |= f
    paint(a, grow(core | thin | body), WHITE)
    paint(a, thin, STEEL[3])
    paint(a, core, STEEL[1])


# ================================================================ 시험용 다람쥐
CLOTH = [FOX[0], FOX[1], FOX[2], FOX[3]]
CREAM = [PAPER[1], PAPER[3], GLOW]
PLUSH = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
SACK = [DIRT[1], DIRT[2], DIRT[4]]
POLE = [DIRT[1], DIRT[3], DIRT[5]]
DOLL = {"k": INK, "B": BLUE[4], "b": BLUE[3], "d": BLUE[2], "R": RED[3], "r": RED[2], "e": RED[1], "n": ROSE[0], "t": PAPER[3]}
# 짝이 안 맞는 단추 눈. 실이 지나는 구멍 둘을 비스듬히 뚫어야 눈동자가 아니라 단추로 보인다
GRIN = ["k...............k", "kk..k..nn..k...kk", "..kkkkkkkkkkkkk..", ".....k..k..k....."]
# 모서리를 두 점씩 깎아야 주사위가 아니라 둥근 단추다
BLUE_EYE = ["..kkk..", ".kBBbk.", "kBkbbbk", "kBbbbdk", "kbbbkdk", ".kbddk.", "..kkk.."]
RED_EYE = ["..kkkk..", ".kRRRrk.", "kRRrrrrk", "kRkrrrrk", "krrrrkek", "krrrrrek", ".krreek.", "..kkkk.."]


TARGET = ["...kkkkk...", "..kwwwwwk..", ".kwrrrrrwk.", "kwrrwwwrrwk", "kwrwwwwwrsk", "kwrwwrwwrsk", "kwrwwwwwrsk", "kwrrwwwrrsk", ".kwrrrrrsk.", "..kwwsssk..", "...kkkkk..."]


def bullseye(a: Big, x: float, y: float) -> None:
    face(a, *a.at(x, y), TARGET, {"k": INK, "w": WHITE, "s": IV[2], "r": RED[2]})


def doll_head(a: Big, x: float, y: float, rot: float = 0, loose: bool = False) -> None:
    keep = a.ang, a.piv, a.off
    q = a.at(x, y)
    tilt = math.degrees(keep[0]) + rot
    a.pose(tilt, (0, 0), q)
    for ex, s in ((-7, -1), (8, 1)):
        part(a, [(ex, -3), (ex + s * 3.6, -8.4)], [2.8, 1.5], CLOTH[:3])
        a.line([(ex + s * 1.4, -5), (ex + s * 2.8, -7.4)], ROSE[1])
    m = blob(a, 0.4, 0, 10, 8, CLOTH)
    m |= blob(a, -6, 3.2, 5.2, 4.4, CLOTH, bias=0.1) | blob(a, 7, 3.4, 5.6, 4.6, CLOTH, bias=0.1)
    a.ell(0.4, 0.4, 9, 7.4, CLOTH, bias=0.1)
    a.ell(-1, 4.4, 9.6, 3.7, CREAM, clip=m, bias=0.2)
    # 도토리깍정이 대신 씌운 마대 모자
    c = slab(a, [(-9.4, -4), (-8, -7), (-3, -9.4), (4, -9.4), (9, -7.4), (10.4, -4)], SACK, 4, bias=0.1)
    for i in range(-9, 11):
        for j in range(-11, -4):
            if j % 2 == 0 and (i + j // 2) % 2 == 0:
                bx, by = a.ip(i, j)
                if 0 <= by < a.h and 0 <= bx < a.w and c[by, bx]:
                    a.cv.px(bx, by, DIRT[1])
    a.line([(-9, -4), (10, -4)], PAPER[2], c)
    # 모자에 덧댄 조각 천과 실밥
    paint(a, a.shape([(3, -8), (6, -8), (6, -6), (3, -6)], False) & c, TEAL[2])
    a.px([(3, -8), (6, -6)], PAPER[3])
    a.pose(0, (0, 0), a.off)
    t = math.radians(tilt)
    put = lambda u, v: (u * math.cos(t) - v * math.sin(t), u * math.sin(t) + v * math.cos(t))
    face(a, *put(-0.6, 5.8), GRIN, DOLL, shear=-math.tan(t) * 0.5)
    face(a, *put(4.6, -0.6), RED_EYE, DOLL)
    if loose:
        # 단추가 떨어져 나간 자리의 실밥
        ex, ey = put(-6.2, -0.4)
        a.px([(ex - 1, ey - 1), (ex + 1, ey + 1), (ex + 1, ey - 1), (ex - 1, ey + 1), (ex, ey)], INK)
    else:
        face(a, *put(-6.2, -0.4), BLUE_EYE, DOLL)
    a.ang, a.piv, a.off = keep


def doll_tail(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    m = part(a, pts, rr, PLUSH)
    s = [a.at(*p) for p in pts]
    q = spline([(x, y) for x, y in s], 14)
    # 등솔기의 시침질
    for i, (x, y) in enumerate(q):
        if i % 9 < 5:
            u, v = math.floor(x + 0.5), math.floor(y + 0.5)
            if 0 <= u < a.w and 0 <= v < a.h and m[v, u]:
                a.cv.px(u, v, PAPER[2])


def mitt(a: Big, x: float, y: float, r: float = 2.9) -> None:
    blob(a, x, y, r, r, CREAM, bias=0.1)


def doll_arm(a: Big, pts: Sequence[Pt], r: float = 2.4, hand: float = 2.9) -> None:
    part(a, pts, [r] * len(pts), CLOTH)
    (x, y), (u, v) = pts[-1], pts[-2]
    mitt(a, x, y, hand)
    # 손목을 묶은 실
    n = math.hypot(x - u, y - v) or 1
    cx, cy = x - (x - u) / n * hand, y - (y - v) / n * hand
    a.line([(cx + (y - v) / n * 1.6, cy - (x - u) / n * 1.6), (cx - (y - v) / n * 1.6, cy + (x - u) / n * 1.6)], RED[1])


def stand(a: Big, x: float) -> None:
    """바닥에 못 박은 받침"""
    m = slab(a, [(x - 10, 41.6), (x + 9, 41.6), (x + 10, 44), (x - 11, 44)], POLE, 2, bias=0.1)
    a.line([(x - 8, 43), (x - 2, 43)], DIRT[1], m)
    a.px([(x - 7, 42), (x + 6, 42)], STEEL[4])


def dummy(f: int) -> Big:
    a = Big(FW, FH)

    def body(cx: float) -> None:
        # 두 다리가 막대 양옆에 대롱대롱 매달린다
        for u in (29 + cx, 18.4 + cx):
            part(a, [(u, 32), (u - 0.6, 35.4)], [2.4, 2.2], CLOTH[:3])
            a.ell(u - 0.8, 36, 2, 1.3, CREAM)
        blob(a, 24 + cx, 27, 7.8, 7.4, CLOTH)
        bullseye(a, 22.6 + cx, 27.4)

    if f in (0, 1):
        b = f
        stand(a, 25)
        a.pose(b * 4, (25, 43))
        doll_tail(a, [(30, 32), (37, 35), (42.4, 30), (41 , 23 + b), (39, 17 + b * 2), (42 , 12.6 + b * 2), (45 - b * 2, 15 + b * 3)], [2.4, 3.4, 4, 3.8, 3.2, 2.4, 1.2])
        part(a, [(25, 42), (25, 24), (25, 3)], [2, 2, 2], POLE)
        part(a, [(2, 24.6 + b * 2), (6, 24.6 + b * 2)], [1.3, 1.3], POLE)
        doll_arm(a, [(30, 24.6), (35, 25), (39, 25 - b)])
        body(0)
        doll_arm(a, [(18, 24.6), (12, 24.8), (7, 24.4 + b * 2)])
        doll_head(a, 22.4, 14.6, b * -5)
        a.pose()
    elif f == 2:
        # 막대가 활처럼 휘도록 뒤로 젖힌다
        stand(a, 20)
        a.pose(26, (26, 34), (1, 1))
        doll_tail(a, [(30, 32), (36, 37), (41, 35), (42, 29), (40, 24)], [2.4, 3.2, 3.6, 2.8, 1.4])
        a.pose()
        part(a, [(20, 42), (22, 33), (29, 18), (40, 5)], [2, 2, 1.9, 1.8], POLE)
        a.pose(26, (26, 34), (1, 1))
        doll_arm(a, [(30, 24), (35, 21), (38, 17)])
        body(0)
        doll_arm(a, [(18, 24), (12, 21), (8.6, 16)])
        doll_head(a, 22.4, 14.6, -8)
        a.pose()
    elif f == 3:
        # 앞으로 튕기며 팔을 휘두른다
        stand(a, 36)
        part(a, [(37, 42), (35, 33), (28, 18), (16, 5)], [2, 2, 1.9, 1.8], POLE)
        a.pose(-24, (30, 34), (3, 1))
        doll_tail(a, [(30, 32), (37, 34), (43, 30), (44, 23), (41, 18)], [2.4, 3.2, 3.8, 3, 1.4])
        doll_arm(a, [(30, 24), (36, 22), (40, 18)])
        body(0)
        a.pose()
        doll_arm(a, [(22, 27), (13, 31), (6, 34)], 2.8, 4.2)
        a.pose(-24, (30, 34), (3, 1))
        doll_head(a, 22.4, 14.6, 8)
        a.pose()
    else:
        stand(a, 24)
        a.pose(12, (24, 43))
        doll_tail(a, [(29, 32), (36, 34), (41, 28), (40, 21), (42, 15)], [2.4, 3.4, 4, 3, 1.4])
        part(a, [(24, 42), (24, 24), (25, 3)], [2, 2, 2], POLE)
        doll_arm(a, [(29, 24), (35, 21), (38, 17)])
        body(-1.4)
        # 옆구리 솔기가 터졌다
        a.line([(15.6, 23), (17, 26), (15.4, 28), (17, 31)], INK)
        doll_arm(a, [(17, 23.6), (12, 21), (6, 24)])
        doll_head(a, 21, 14.6, 0, True)
        a.pose()
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [[(6, 14), (10, 8)], [(3, 22), (4, 17)], [(12, 40), (8, 38)]])
    elif f == 3:
        dash(a, [arc(20, 34, 18, 9, 190, 262), arc(22, 35, 13, 6, 200, 250)])
        dash(a, [[(1, 26), (3, 29)], [(1, 43), (4, 40)]], BRASS[3])
    elif f == 4:
        def fluff(c: Big) -> None:
            for x, y, r in ((18, 35, 2.4), (14, 36, 3), (19, 30, 2.8), (11, 32, 2.8), (15, 31, 3.6)):
                c.ell(x, y, r, r, [IV[1], IV[2], IV[3], WHITE], bias=0.25, sep=IV[1])
            c.ell(5, 38, 2.4, 2, [IV[2], IV[3], WHITE], bias=0.2)
        over(a, fluff)
        # 실 한 가닥에 매달린 단추 눈
        a.line([(19, 14), (14, 13), (10, 13), (6, 16)], RED[2])
        a.cv.grid(2, 16, BLUE_EYE, DOLL)
        star(a, 9, 6)
        star(a, 44, 6)
    return a


# ================================================================ 이름 없음
BAG = [DIRT[3], PAPER[1], PAPER[2], PAPER[3]]
FUZZ = [PUR[1], PUR[2], PUR[3]]
BEAR = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
FROG = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
BUNNY = [IV[2], IV[3], WHITE]
PLUME = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
QUILL = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
HOLE = {"k": INK, "w": WHITE, "p": PUR[4], "q": PUR[3], "e": DIRT[2]}
# 감은 눈은 구멍 테를 종이 빛깔로 눌러야 안경이 아니라 눈꺼풀로 보인다
SHUT = ["..eeee..", ".eppppe.", "eppppppe", "kqppppqk", "kkkqqkkk", ".kkkkkk.", "...ee..."]
PEEK = {
    "look": (["..kkkk..", ".kkwwwk.", "kkkkwwwk", "kkkkwwwk", "kkkkwwwk", ".kkwwwk.", "..kkkk.."],) * 2,
    "shut": (SHUT, SHUT),
    # 봉투를 고쳐 쓰며 한쪽 눈으로 구멍을 맞춰 본다
    "tug": (SHUT, ["..kkkk..", ".kkkkww.", "kkkkkwwk", "kwkkkwwk", "kwwwwwwk", ".kwwwwk.", "..kkkk.."]),
    "mad": (["..k.....", ".kkkk...", "kkkkkkk.", "kkkwwwkk", "kkkwwwwk", ".kkwwwk.", "..kkkk.."],
            [".....k..", "...kkkk.", ".kkkkkkk", "kkkkwwwk", "kkkwwwwk", ".kkwwwk.", "..kkkk.."]),
    "wide": (["..kkkk..", ".kwwwwk.", "kwwwwwwk", "kwwkkwwk", "kwwkkwwk", ".kwwwwk.", "..kkkk.."],) * 2,
}


def paper_bag(a: Big, x: float, y: float, rot: float, eyes: str, crush: float = 0) -> None:
    """눈구멍을 뚫은 종이봉투. (x, y)는 봉투 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    if crush:
        pts = [(-11, 9), (-13, 2), (-9, -3), (-12, -8), (-5, -7), (-1, -12), (4, -8), (11, -10), (10, -4), (13, 1), (10, 5), (12, 10), (7, 8), (3, 11), (-2, 8), (-6, 11)]
    else:
        pts = [(-11, 9.4), (-12, 0), (-11, -10), (-8, -8), (-5, -10.6), (-2, -8.6), (2, -10.8), (5, -8.6), (8, -10.4), (11.6, -8), (12, 0), (11.6, 9.4), (8, 7.4), (5, 9.8), (1, 7.4), (-3, 9.8), (-7, 7.4)]
    m = slab(a, pts, BAG, 5, bias=0.12)
    if crush:
        for ln in ([(-12, 2), (-5, 0), (-2, -5), (-1, -11)], [(-2, -5), (4, -2), (12, 1)], [(-5, 0), (-3, 9)], [(4, -2), (5, 9)], [(4, -8), (5, -3)]):
            a.line(ln, DIRT[3], m)
            a.line([(u - 1, v + 1) for u, v in ln], GLOW, m)
    else:
        # 접힌 옆면은 그늘지고, 가운데 접은 금에 빛이 걸린다
        paint(a, m & a.shape([(8, -14), (13, -14), (13, 13), (8.4, 13)], False), DIRT[4])
        a.line([(8, -12), (8.4, 10)], DIRT[3], m)
        a.line([(-10, -6), (7, -6)], PAPER[1], m)
        a.line([(-10, -5), (7, -5)], GLOW, m)
        a.line([(-8, 8), (-4, 5)], PAPER[1], m)
    le, re = PEEK[eyes]
    spots = ((-6.6, -2.6), (4.8, 4.2)) if crush else ((-6.6, 0.8), (3.4, 0.8))
    at = [a.at(*p) for p in spots]
    a.pose()
    face(a, *at[0], le, HOLE)
    face(a, *at[1], re, HOLE)
    a.ang, a.piv, a.off = keep


def bear_hand(a: Big, x: float, y: float, r: float, deg: float) -> None:
    """발톱이 난 곰 손. deg는 손가락이 뻗는 쪽"""
    for k in (-44, -15, 15, 44):
        p, q = polar((x, y), deg + k, r * 0.9), polar((x, y), deg + k * 0.9, r * 1.62)
        part(a, [p, q], [1.4, 0.6], [IV[2], IV[3]])
    blob(a, x, y, r, r * 0.94, BEAR, bias=0.08)
    for k in (-44, -15, 15, 44):
        a.ell(*polar((x, y), deg + k, r * 0.72), r * 0.34, r * 0.34, BEAR[1:], bias=0.2)


def frog_hand(a: Big, x: float, y: float, deg: float) -> None:
    for k in (-42, 0, 42):
        q = polar((x, y), deg + k, 3.4)
        part(a, [(x, y), q], [1, 1.1], FROG[1:])
    blob(a, x, y, 1.7, 1.7, FROG[1:])


def bird_tail(a: Big, x: float, y: float, base: float, spread: float, ln: float = 14) -> None:
    for i in (0, 2, 1, 3):
        d = base + (i - 1.5) * spread
        # 칸 오른쪽 끝에 닿지 않는 만큼만 뻗는다
        n = min(ln, (43.6 - x) / max(0.2, math.cos(math.radians(d))))
        q = lambda k, bend=0.0: polar((x, y), d + bend, n * k)
        # 가는 깃대에서 둥글게 부풀었다가 끝이 뾰족해야 대롱이 아니라 깃이다
        ramp, dim = (PLUME, TEAL[0]) if i % 2 else (QUILL, BLUE[0])
        part(a, [q(0), q(0.45, 4), q(0.78, 1), q(1.12)], [0.9, 1.5, 3.2, 0.7], ramp, bias=0.08)
        a.line([q(0.3, 4), q(0.62, 2)], dim)
        # 깃 끝의 눈알 무늬
        a.stamp(*q(0.8, 1), [(0, 0), (1, 0), (0, 1), (1, 1)], BRASS[3])


def bun_foot(a: Big, x: float, y: float = 42.4, rot: float = 0) -> None:
    blob(a, x, y, 5.4, 2.2, BUNNY, rot=rot)
    a.stamp(x - 4, y, [(0, 0), (2, 0)], ROSE[2])


def name_tag(a: Big, x: float, y: float) -> None:
    """비어 있는 이름표"""
    m = a.shape([(x - 5, y - 3), (x + 5, y - 3), (x + 5, y + 4), (x - 5, y + 4)], False)
    a._sep(m, INK, True)
    paint(a, m, WHITE)
    paint(a, m & a.shape([(x - 6, y - 4), (x + 6, y - 4), (x + 6, y - 2), (x - 6, y - 2)], False), RED[2])
    a.line([(x + 5, y - 1), (x + 5, y + 4), (x - 4, y + 4)], IV[2], m)


def nono(a: Big, x: float, y: float, rot: float = 0) -> None:
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    a.limb([(x, y - 3), (x, y + 2)], [7.4, 9], FUZZ, sep=INK, full=True, fur=(0.09, 7))
    a.px([(x + 5, y + 5), (x + 6, y + 5), (x - 6, y + 6), (x + 3, y + 8)], PUR[1])
    name_tag(a, x - 1.4, y + 1.4)
    a.ang, a.piv, a.off = keep


def seam_x(a: Big, x: float, y: float) -> None:
    """이어 붙인 자리의 굵은 실밥"""
    a.stamp(x, y, [(-1, -1), (1, 1), (1, -1), (-1, 1), (0, 0)], IV[3])


def noname(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        bird_tail(a, 32, 38, 34 + b * 9, 24, 23)
        bun_foot(a, 30)
        part(a, [(30, 28 + b), (35.6, 31 + b), (34.6, 34 + b)], [1.9, 1.7, 1.5], FROG)
        nono(a, 24, 32 + b * 0.6)
        frog_hand(a, 34.4, 35.4 + b, 240)
        bun_foot(a, 20)
        part(a, [(17.6, 28 + b), (11, 31 + b), (9, 36 + b)], [3, 3.4, 3.6], BEAR)
        bear_hand(a, 8.6, 37.4 + b, 4.8, 262)
        seam_x(a, 15.6, 28.6 + b)
        paper_bag(a, 21.4, 18 + b * 1.6, b * -3, "shut" if b else "look")
    elif f == 2:
        # 두 손으로 봉투를 고쳐 쓴다
        bird_tail(a, 32, 39, 28, 21, 18)
        bun_foot(a, 31)
        nono(a, 24, 34)
        bun_foot(a, 19)
        paper_bag(a, 23.6, 18.6, 9, "tug")
        part(a, [(31, 31), (38.4, 31), (38, 25)], [1.9, 1.8, 1.6], FROG)
        frog_hand(a, 37.4, 23.4, 130)
        part(a, [(17, 32), (8, 34), (6.4, 28)], [3, 3.4, 3.2], BEAR)
        bear_hand(a, 7.6, 25.4, 4.4, 58)
        seam_x(a, 15.4, 32.4)
    elif f == 3:
        bird_tail(a, 33, 35, 26, 26, 16)
        part(a, [(33, 36), (38, 41)], [3, 2.6], FUZZ)
        bun_foot(a, 40, 42.4)
        nono(a, 30, 31, -14)
        part(a, [(34, 26), (40, 23), (42, 19)], [1.9, 1.8, 1.6], FROG)
        frog_hand(a, 42.4, 17.6, 80)
        bun_foot(a, 22)
        paper_bag(a, 27, 16, -11, "mad")
        part(a, [(26, 29), (19, 31), (13, 30)], [3.4, 4.2, 4.6], BEAR)
        bear_hand(a, 9.6, 29, 6.8, 186)
        seam_x(a, 25, 28.6)
    else:
        bird_tail(a, 32, 38, 30, 32, 21)
        bun_foot(a, 33, 41.6, -16)
        nono(a, 25, 33, 8)
        bun_foot(a, 18, 41.4, 14)
        part(a, [(32, 28), (38, 27), (41, 22)], [1.9, 1.8, 1.6], FROG)
        frog_hand(a, 41.4, 20.6, 80)
        part(a, [(18, 29), (11, 31), (8, 27)], [3, 3.4, 3.4], BEAR)
        bear_hand(a, 7.4, 25, 4.8, 104)
        paper_bag(a, 25, 17.4, 6, "wide", 1)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [[(5, 9), (8, 12)], [(12, 3), (13, 5)], [(40, 9), (43, 6)]])
    elif f == 3:
        dash(a, [arc(20, 24, 17, 17, 118, 168), arc(20, 26, 13, 14, 122, 160)])
        dash(a, [[(2, 41), (6, 38)], [(12, 43), (13, 40)]], BRASS[3])
    elif f == 4:
        star(a, 6, 9)
        star(a, 43, 9)
        dash(a, [[(12, 3), (14, 6)], [(35, 3), (33, 5)]])
    return a


# ================================================================ 붙여넣기
GRUB = [LEAF[2], LEAF[3], LEAF[4], LEAF[4], HEAL[3]]
GRUB_FAR = [LEAF[2], LEAF[3], LEAF[4]]
LIMB = [LEAF[3], LEAF[4], LEAF[4]]
TUB = [LACQ[1], LACQ[3], LACQ[4]]
PASTE = [IV[2], IV[3], WHITE]
BRISTLE = [PAPER[0], PAPER[2], PAPER[3]]
BUG = {"k": INK, "w": WHITE, "r": RED[1], "p": ROSE[2], "o": ROSE[1]}
BUG_FACE = {
    "eager": ["..kkkk...kkkkk..", ".kwwwwk.kwwwwwk.", "kwwwwwwkwwwwwwwk", "kwkkwwwkwkkkwwwk", "kkwkkwwkkwkkkwwk", "kkkkkwwkkkkkkwwk", "kwkkwwwkwkkkwwwk", ".kwwwwk.kwwwwwk.", "..kkkk...kkkkk..", "................", ".k..........k...", ".kkkkkkkkkkkk...", "..kwwwwwwwwk....", "...krroorrk.....", "....kkkkkk......"],
    "blink": ["................", "................", "................", "..kkkk...kkkkk..", ".kk..kk.kk...kk.", "................", "................", "................", "................", "................", ".k..........k...", ".kkkkkkkkkkkk...", "..kwwwwwwwwk....", "...krroorrk.....", "....kkkkkk......"],
    # 눈썹의 바깥 끝은 둥근 머리 안에 둔다. 넘치면 머리 옆에 검은 덩어리로 남는다
    "hard": ["...kk......kkkk.", "..kkkk....kkkk..", "...kkkk..kkkk...", "kkwwkkkkkkkwwwkk", "kkwkkwwkkwkkkwwk", "kkkkkwwkkkkkkwwk", "kwkkwwwkwkkkwwwk", ".kwwwwk.kwwwwwk.", "..kkkk...kkkkk..", "................", ".kkkkkkkkkkkk...", ".kwwkwwkwwkwk...", ".kkkkkkkkkkkk...", ".kwwkwwkwwkwk...", ".kkkkkkkkkkkk..."],
    "yell": ["...kk......kkkk.", "...kkkk..kkkk...", ".kwwwkkkkkwwwwk.", "kwkkwwwkwkkkwwwk", "kkwkkwwkkwkkkwwk", "kwkkwwwkwkkkwwwk", ".kwwwwk.kwwwwwk.", "..kkkk...kkkkk..", ".kkkkkkkkkkkk...", ".kwwwwwwwwwwk...", ".krrrrrrrrrrk...", "..krrooooorrk...", "..kroooooork....", "...kkoooork.....", ".....kkkk......."],
    "ouch": ["................", "kkk..........kkk", "..kkk......kkk..", "....kkk..kkk....", "..kkk......kkk..", "kkk..........kkk", "................", "................", "....kkkkkk......", "...krrrrrrk.....", "..krrrrrrrrk....", "..krroooorrk....", "..kroooooork....", "...kkkkkkkk.....", "................"],
}
MAN = ["..www..", "..www..", "...w...", "wwwwwww", "..www..", "..www..", ".ww.ww."]


def tub(a: Big, x: float, y: float, rot: float = 0, spill: bool = False) -> None:
    """등에 멘 풀통. (x, y)는 아가리 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    m = slab(a, [(-6.6, 0), (6.6, 0), (5.4, 13), (-5.4, 13)], TUB, 5, bias=0.1)
    for v in (4, 10):
        a.line([(-7, v), (7, v)], BRASS[2], m)
        a.line([(-7, v + 1), (7, v + 1)], BRASS[0], m)
    blob(a, 0, -0.6, 7.2, 2.6, PASTE, bias=0.2)
    for u, ln in ((-4, 4), (1.4, 6), (4.6, 3)):
        a.limb([(u, 0), (u, ln)], [1.2, 1], PASTE[1:])
    a.ang, a.piv, a.off = keep


def paste_brush(a: Big, x: float, y: float, deg: float, ln: float = 14, w: float = 6, tall: float = 7) -> None:
    """풀비. (x, y)는 자루 끝, deg는 솔이 있는 쪽. 솔은 자루보다 훨씬 넓다"""
    q = lambda d, s=0.0: polar(polar((x, y), deg, d), deg + 90, s)
    part(a, [q(0), q(ln)], [1.5, 1.5], POLE)
    m = slab(a, [q(ln, w * 0.8), q(ln, -w * 0.8), q(ln + tall, -w), q(ln + tall, w)], BRISTLE, 3, bias=0.1)
    for s in (-0.6, -0.2, 0.2, 0.6):
        a.line([q(ln + 2, w * s * 0.86), q(ln + tall, w * s)], PAPER[0], m)
    # 묶은 자리
    slab(a, [q(ln - 1, w * 0.86), q(ln - 1, -w * 0.86), q(ln + 1.6, -w * 0.86), q(ln + 1.6, w * 0.86)], [LACQ[1], LACQ[2], LACQ[3]], 2)
    # 끝에 묻은 풀
    slab(a, [q(ln + tall - 2.4, w), q(ln + tall - 1, w * 0.4), q(ln + tall - 3, 0), q(ln + tall - 1, -w * 0.5), q(ln + tall - 2.4, -w), q(ln + tall + 1.4, -w), q(ln + tall + 2, 0), q(ln + tall + 1.4, w)], PASTE, 3, bias=0.2)


def men(a: Big, pts: Sequence[tuple[float, float]]) -> None:
    """손을 맞잡은 똑같은 종이 인형"""
    c = Big(a.w, a.h)
    for x, y in pts:
        c.grid(x - 3, y - 3, MAN, {"w": WHITE})
    m = c._alpha()
    paint(a, grow(m, False) & ~m, INK)
    paint(a, m, WHITE)


def bug_head(a: Big, x: float, y: float, mood: str, sway: float = 0) -> None:
    # 길고 가는 더듬이가 있어야 풀벌레로 보인다
    if mood == "ouch":
        for s in (-1, 1):
            part(a, [(x + s * 6, y - 7), (x + s * 12, y - 9), (x + s * 15 + sway, y - 3)], [0.8, 0.7, 0.6], LIMB)
    else:
        part(a, [(x + 4, y - 7), (x + 9 + sway * 0.4, y - 12), (x + 18 + sway, y - 11.6 + sway)], [0.8, 0.7, 0.6], GRUB_FAR)
        part(a, [(x - 1, y - 7), (x - 0.6 + sway * 0.4, y - 11.6), (x - 7 + sway, y - 13.4 + sway * 0.6)], [0.8, 0.7, 0.6], LIMB)
    blob(a, x, y, 10.4, 9, GRUB[:4], bias=0.06)
    a.stamp(x - 4, y - 7, [(0, 0), (1, 0), (2, 0), (-1, 1)], HEAL[3])
    a.stamp(x + 6, y + 3, [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1)], ROSE[2])
    face(a, x - 1.6, y + 0.4, BUG_FACE[mood], BUG)


def bug_foot(a: Big, x: float, y: float = 42.6) -> None:
    part(a, [(x + 1.6, y - 2), (x + 0.6, y), (x - 2.4, y + 0.2)], [2, 1.9, 1.7], LIMB)


def bug_body(a: Big, x: float, y: float) -> None:
    blob(a, x, y, 11, 9.4, GRUB)


def bug_hand(a: Big, x: float, y: float) -> None:
    blob(a, x, y, 2.2, 2.1, [LEAF[4], HEAL[3]], bias=0.1)


def copypaste(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        tub(a, 38.6, 17 + b, 8 + b * 3)
        # 짧게 접힌 뒷다리는 몸 뒤에 둔다. 앞에 겹치면 허리의 종이 인형이 가린다
        part(a, [(43, 30 + b), (42.6, 36), (41, 42.8)], [1.5, 1.2, 1.4], GRUB_FAR)
        part(a, [(34, 38), (39, 34 + b * 0.5), (43, 29.6 + b)], [3.4, 2.8, 1.5], LIMB)
        bug_foot(a, 32)
        bug_foot(a, 21)
        bug_body(a, 27, 31.6 + b * 0.6)
        men(a, [(19, 36 + b), (26, 37 + b), (33, 36 + b)])
        # 솔이 얼굴에 닿으면 눈과 한 덩어리가 되므로 한 칸 떼어 놓는다
        paste_brush(a, 6.6, 40 - b, 93 + b * 6, 17, 4.6, 7)
        bug_head(a, 23, 22 + b * 1.6, "blink" if b else "eager", b * 2.4)
        part(a, [(17, 31 + b), (12, 34 + b), (8, 33 - b)], [1.8, 1.7, 1.6], LIMB)
        bug_hand(a, 7.4, 32.4 - b)
    elif f == 2:
        tub(a, 35.4, 20.6, 4)
        bug_foot(a, 34)
        bug_foot(a, 19)
        bug_body(a, 27, 34)
        part(a, [(33, 33), (40, 31), (43, 25)], [1.8, 1.7, 1.6], LIMB)
        part(a, [(17, 35), (8, 32), (5, 26)], [1.8, 1.7, 1.6], LIMB)
        bug_head(a, 23, 29, "hard")
        bug_hand(a, 43, 24)
        bug_hand(a, 5, 25)
    elif f == 3:
        tub(a, 41.4, 12, 18)
        part(a, [(45, 28), (45, 35), (43, 42.8)], [1.5, 1.2, 1.4], GRUB_FAR)
        part(a, [(37, 36), (42, 33), (45, 28)], [3.4, 2.8, 1.5], LIMB)
        bug_foot(a, 29, 41)
        bug_body(a, 32, 28)
        men(a, [(27, 35), (34, 34), (41, 31)])
        paste_brush(a, 21, 30.7, 184, 10, 9, 7)
        bug_head(a, 27, 17, "yell", 4)
        part(a, [(30, 27), (25, 29), (20, 31)], [2, 1.9, 1.7], LIMB)
        bug_hand(a, 18.6, 31.4)
    else:
        slab(a, [(3, 43), (6, 39), (14, 38), (24, 40), (34, 38), (43, 39), (46, 43), (44, 45), (5, 45)], PASTE, 3, True, bias=0.2)
        tub(a, 38.6, 21, 24)
        bug_body(a, 27, 32)
        part(a, [(33, 32), (40, 34), (43, 39)], [1.8, 1.7, 1.6], LIMB)
        part(a, [(18, 34), (10, 35), (6, 39)], [1.8, 1.7, 1.6], LIMB)
        bug_head(a, 23, 27.4, "ouch", -2)
        # 제 풀비를 머리에 쓰고 풀이 이마로 흘렀다. 질끈 감은 눈은 가리지 않는다
        slab(a, [(13, 22), (15, 17.6), (24, 15.4), (31, 17.6), (33.4, 23), (31, 20), (26, 19.4), (23, 22), (21, 19.4), (16, 19.4)], PASTE, 3, bias=0.2)
        paste_brush(a, 25, 2, 264, 8, 6, 5)
        # 녹은 치즈처럼 늘어진 풀 가닥
        for pts in ([(14, 36), (13, 39), (14, 42)], [(30, 32), (33, 37), (31, 42)], [(6, 38), (8, 42)], [(42, 38), (40, 42)]):
            part(a, pts, [1.7, 0.9, 1.9][: len(pts)], PASTE)
        a.ell(18, 42, 5, 2, PASTE)
        a.ell(32, 42, 5, 2, PASTE)
        a.ell(8, 42, 4, 2, PASTE)
        a.ell(40, 42, 4, 2, PASTE)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        men(a, [(5, 19), (8, 12), (14, 7), (21, 5), (28, 5), (35, 7), (41, 12), (43, 19)])
    elif f == 3:
        dash(a, [arc(26, 26, 24, 24, 118, 156), arc(26, 26, 20, 20, 124, 150)])
        over(a, lambda c: [c.ell(x, y, r, r, PASTE, bias=0.2) for x, y, r in ((4, 41, 2), (13, 40, 1.8), (9, 42, 1.6))])
    elif f == 4:
        star(a, 6, 12)
        star(a, 12, 6)
    return a


# ================================================================ 나중에 그릴 몹
LEAD = {"k": STEEL[0], "g": STEEL[2], "w": WHITE, "b": BLUE[3], "p": ROSE[2], "r": RED[2]}
SCRAWL = {
    "calm": ["kkk...kkkk.", "...........", ".kk....kk..", ".kk....kk..", ".kk....kk..", "...........", "p.........p", "k.......k..", ".kk...kk...", "...kkk....."],
    "blink": ["kkk...kkkk.", "...........", "...........", ".kk....kk..", "k..k..k..k.", "...........", "p.........p", "..kkkkk....", "..k...k....", "...kkk....."],
    "brave": ["kk.......kk", ".kkk...kkk.", "...........", "..kk..kk...", "..kk..kk...", "...........", ".kkkkkkkk..", ".kwkwkwkk..", ".kkkkkkkk..", "..........."],
    "tongue": ["...........", "kk.....kkk.", "..kk..k...k", "kk....k.k.k", "......k...k", ".......kkk.", ".kkkkkk....", "....rrk....", "....rr.....", "..........."],
    "dizzy": [".kkk...kkk.", "k...k.k...k", "k.k.k.k.k.k", "k..kk.k..kk", ".k.....k...", "...........", "..kk.kk.k..", ".k..k..k.k.", "...........", "..........."],
}


def ringed(x: float, y: float, r: float, t0: float, over_: float = 24) -> list[Pt]:
    """한 번에 휙 그려 끝이 조금 엇나간 동그라미"""
    n = 16
    out = []
    for i in range(n + 1):
        t = t0 + (360 + over_) * i / n
        k = r * (1 + 0.05 * math.sin(math.radians(t * 2)) + 0.05 * (i / n - 0.5))
        out.append((x + math.cos(math.radians(t)) * k, y - math.sin(math.radians(t)) * k * 0.96))
    return out


def sticky(a: Big, x: float, y: float, rot: float) -> None:
    """붙임쪽지. 아래 귀가 말려 올라왔다"""
    def draw(c: Big) -> None:
        c.pose(rot, (x, y))
        m = c.shape([(x - 5, y - 5), (x + 5, y - 5), (x + 5, y + 3), (x + 2, y + 6), (x - 5, y + 6)], False)
        paint(c, m, BRASS[3])
        paint(c, m & c.shape([(x - 6, y - 6), (x + 6, y - 6), (x + 6, y - 4), (x - 6, y - 4)], False), BRASS[2])
        c.poly([(x + 5, y + 3), (x + 2, y + 3), (x + 2, y + 6)], FIRE[4])
        for v in (-1, 2):
            for u in range(-3, 3 if v < 0 else 1):
                c.px([(x + u, y + v + (abs(u) % 2))], BLUE[2])
    over(a, draw)


def stub_pencil(a: Big, x: float, y: float, deg: float, ln: float = 12) -> None:
    """꽁무니에 지우개가 달린 연필. deg는 심이 있는 쪽"""
    def draw(c: Big) -> None:
        q = lambda d: polar((x, y), deg, d)
        c.limb([q(-ln * 0.5), q(ln * 0.5)], [1.6, 1.6], [BRASS[1], BRASS[2], BRASS[3]])
        c.limb([q(ln * 0.5), q(ln * 0.5 + 3)], [1.5, 0.5], [PAPER[3]])
        c.px([q(ln * 0.5 + 3)], INK)
        c.limb([q(-ln * 0.5 - 1), q(-ln * 0.5 - 2.4)], [1.6, 1.6], [ROSE[1], ROSE[2]])
        c.limb([q(-ln * 0.5), q(-ln * 0.5 + 0.6)], [1.6, 1.6], [STEEL[3]])
    over(a, draw)


def scrawl_face(a: Big, x: float, y: float, mood: str) -> None:
    face(a, x, y, SCRAWL[mood], LEAD)


def disc(a: Big, x: float, y: float, r: float) -> np.ndarray:
    return np.hypot(a.xx - x, a.yy - y) <= r


def todo(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        hx, hy = 23 - b, 16 + b * 2
        neck = (24, 26 + b * 1.4)
        sketch(
            a,
            [ringed(hx, hy, 9.4, 60), [neck, (24.6, 30 + b), (24.4, 34)], [(24.4, 34), (20, 38), (19.4, 43), (15.6, 43)], [(24.4, 34), (29, 38), (29.6, 43), (26, 43)],
             [(24.4, 28 + b), (17, 31 + b), (11.6, 28 - b * 2)], [(24.4, 28 + b), (32, 28.6 + b), (33, 32), (26.6, 32.6)], [(hx + 1, hy - 9), (hx + 2, hy - 11.4 - b * 0.6), (hx + 6 - b * 8, hy - 11 - b)]],
            [disc(a, hx, hy, 9)],
            soft=[ringed(hx + 0.8, hy + 0.6, 8.2, 200, -80)],
        )
        scrawl_face(a, hx - 1.6, hy + 0.6, "blink" if b else "calm")
        stub_pencil(a, 10, 26 - b * 2, 104 + b * 14)
        sticky(a, 37 , 21 + b, 6 + b * 8)
    elif f == 2:
        # 연필을 거꾸로 쥐고 제 팔을 지운다
        hx, hy = 26, 17
        sketch(
            a,
            [ringed(hx, hy, 9.4, 60), [(26, 27), (26, 32), (26, 35)], [(26, 35), (19, 37), (20, 43), (16, 43)], [(26, 35), (32, 37), (32, 43), (28, 43)],
             [(26, 30), (20, 32)], [(26, 30), (34, 33), (33, 25), (23, 28)], [(hx + 1, hy - 9), (hx + 3, hy - 12.4), (hx + 6, hy - 11.4)]],
            [disc(a, hx, hy, 9)],
            soft=[ringed(hx + 0.8, hy + 0.6, 8.2, 200, -80)],
        )
        scrawl_face(a, hx - 1.6, hy + 0.6, "tongue")
    elif f == 3:
        # 팔의 선 하나가 쭉 늘어난다
        hx, hy = 27, 15
        sketch(
            a,
            [ringed(hx, hy, 9.4, 60), [(30, 24), (33, 29), (35, 33)], [(35, 33), (29, 36), (27, 43), (23, 43)], [(35, 33), (40, 37), (44, 42), (41, 43)],
             [(32, 28), (22, 30), (12, 28.6), (3, 29.4)], [(9, 25), (3, 29.4), (9, 34)], [(32, 28), (39, 27), (43, 31)], [(hx + 1, hy - 9), (hx + 4, hy - 12), (hx + 8, hy - 10)]],
            [disc(a, hx, hy, 9)],
            soft=[ringed(hx + 0.8, hy + 0.6, 8.2, 200, -80)],
        )
        scrawl_face(a, hx - 1.8, hy + 0.6, "brave")
        sticky(a, 41, 12, 16)
        dash(a, [[(9, 21), (15, 21)], [(12, 35), (22, 35)], [(16, 38), (22, 38)]])
    else:
        # 몸을 이루던 선이 실뭉치로 엉켰다
        hx, hy = 22, 14
        sketch(
            a,
            [ringed(hx, hy, 9.4, 60), [(33, 34), (40, 31), (43, 25)], [(13, 35), (6, 32), (4, 26)], [(17, 41), (12, 43.4), (8, 42)], [(30, 40), (36, 43.4), (40, 41)], [(hx + 1, hy - 9), (hx - 1, hy - 11.6), (hx - 5, hy - 12)]],
            [disc(a, hx, hy, 9), disc(a, 23, 34, 10)],
        )
        # 기울기가 서로 다른 고리를 겹쳐야 소용돌이가 아니라 실뭉치로 보인다
        ball = disc(a, 23, 34, 10.4)
        for rx, ry, rot, c in ((10, 4, 20, STEEL[2]), (10, 5, 100, STEEL[2]), (9.6, 9.6, 0, STEEL[1]), (10, 3.4, 60, STEEL[1]), (10, 5.6, -35, STEEL[1])):
            t = math.radians(rot)
            loop = [(23 + u * math.cos(t) - v * math.sin(t), 34 + u * math.sin(t) + v * math.cos(t)) for u, v in arc(0, 0, rx, ry, 0, 360, 30)]
            a.line(loop, c, ball)
        scrawl_face(a, hx - 1, hy + 0.8, "dizzy")
        sticky(a, 39, 12, 34)
        star(a, 6, 14)
        star(a, 9, 6)
    if f == 2:
        stub_pencil(a, 19, 27.6, 20)
        sticky(a, 40, 14, -10)
        # 지워지다 만 팔과 지우개 가루
        for x, y in ((16, 33), (13, 33), (10, 32), (7, 30)):
            a.cv.rect(x - 1, y - 1, 3, 3, WHITE).rect(x, y, 1 + (x % 2), 1, STEEL[2])
        for x, y in ((15, 38), (11, 36), (8, 39), (13, 41), (5, 35)):
            a.cv.rect(x, y, 2, 1, ROSE[2])
        dash(a, [[(10, 24), (13, 21)], [(6, 26), (8, 23)]])
    # 맨 아래 선을 발바닥 줄에 맞춘다
    low = int(np.nonzero(a._alpha())[0].max())
    a.cv = a.cv.shift(0, FOOT - low)
    return a


# ================================================================ 보스_최종_진짜최종: 재료
SCROLL = [IV[1], IV[2], IV[3], WHITE]
CARD = [DIRT[1], DIRT[3], DIRT[4], DIRT[5]]
CARD_SIDE = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
PALE = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
PALE_SIDE = [DIRT[1], DIRT[2], PAPER[0], PAPER[1]]
# 상자와 빛깔이 갈려야 나무가 아니라 테이프로 읽힌다
TAPE = [STEEL[3], STEEL[4], WHITE]
PELT = [HAIR[0], ROCK[1], ROCK[2], ROCK[3]]
SHELL = [RED[0], RED[1], RED[2], RED[3]]
SKIN = [PUR[0], PUR[1], PUR[2], PUR[3]]
GOLD = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]


def tape(a: Rig, p: Pt, q: Pt, w: float = 2.6, ramp: Ramp = TAPE) -> None:
    """손으로 뜯어 붙인 테이프. 양 끝이 톱니다"""
    ln = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
    ux, uy = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
    nx, ny = -uy, ux
    end = lambda c, s: [(c[0] + nx * w * k + ux * s * j, c[1] + ny * w * k + uy * s * j) for k, j in ((1, 0), (0.5, w * 0.6), (0, 0), (-0.5, w * 0.6), (-1, 0))]
    m = a.shape([*end(q, 1), *end(p, -1)[::-1]], False)
    a._sep(m, STEEL[1], True)
    a._put(m, np.full(m.shape, 1), ramp)
    # 위아래로 명암을 주면 널빤지가 된다. 납작한 면에 비스듬한 빛줄기만 긋는다
    x0, y0 = a.at(*p)
    x1, y1 = a.at(*q)
    u = ((a.xx - x0) * (x1 - x0) + (a.yy - y0) * (y1 - y0)) / ln
    v = (-(a.xx - x0) * (y1 - y0) + (a.yy - y0) * (x1 - x0)) / ln
    k = (u + v * 0.9) % 17
    paint(a, m & (k > 4) & (k < 8), ramp[2])
    paint(a, m & (k > 9.2) & (k < 10.4), ramp[2])
    paint(a, m & (k > 14) & (k < 15.2), ramp[0])


def waves(a: Rig, lines: Sequence[tuple[Pt, Pt]], m: np.ndarray, c: str = STEEL[2], amp: float = 1) -> None:
    """글을 적을 자리의 물결줄"""
    for (x0, y0), (x1, y1) in lines:
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 2))
        pts = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n + (amp if i % 2 else 0)) for i in range(n + 1)]
        a.line(pts, c, m)


def curl(a: Rig, x: float, y: float, r: float, s: int = 1) -> None:
    """옆에서 본 두루마리 말이. 가운데 붉은 축이 박혔다"""
    m = blob(a, x, y, r, r * 0.94, SCROLL, bias=0.05)
    a.line([(x + s * math.cos(t) * k, y + math.sin(t) * k) for t, k in ((i * 0.5, 2.6 + (r - 3.4) * i / 20) for i in range(21))], IV[1], m)
    a.ell(x, y, 2.4, 2.4, RED[1:], sep=INK, full=True)


def cape(a: Rig, k: float = 0) -> None:
    """등 뒤로 흘러 땅에 끌리는 두루마리. 고친 자리마다 붉은 줄을 그었다. k는 자락이 펄럭인 정도"""
    m = a.puff(a.shape([
        (54, 72), (80, 66), (108, 70), (118, 84), (125 + k, 102), (131 + k, 122), (140 + k * 0.6, 137), (154, 144), (164, 145),
        (164, 155), (142, 155.6), (118, 153), (94, 149), (66, 147), (48, 142), (46 - k, 122), (50, 96),
    ]), SCROLL, 8, sep=INK, full=True)
    for pts in ([(110, 78), (116 + k, 104), (120 + k, 128), (130, 150)], [(100, 80), (106, 110), (108, 134), (112, 150)]):
        a.fold(pts, m, SCROLL, 1.4)
    inside = m & a._alpha()
    waves(a, [((112, 88), (118 + k * 0.4, 88)), ((112, 95), (121 + k * 0.6, 95)), ((112, 102), (120 + k * 0.7, 102)), ((112, 109), (124 + k, 109)), ((112, 116), (126 + k, 116)), ((112, 123), (124 + k, 123)),
              ((116, 130), (130 + k, 130)), ((120, 137), (134, 137)), ((126, 144), (146, 144)), ((130, 150), (154, 150))], inside)
    for p, q in (((110, 103), (124 + k, 101)), ((114, 131), (134 + k, 129))):
        a.line([p, q], RED[2], inside)
    curl(a, 163, 147.4, 8.6)


def collar(a: Rig) -> None:
    """목에 두른 두루마리의 위쪽 말이"""
    m = part(a, [(52, 73), (80, 74), (108, 71)], [5, 5, 5], SCROLL)
    a.line([(54, 76), (80, 77), (106, 74)], IV[1], m)
    for x, y in ((48, 73), (112, 70.6)):
        blob(a, x, y, 3.2, 4, RED[1:], bias=0.1)
        blob(a, x + (-2.6 if x < 80 else 2.6), y, 1.8, 2.2, GOLD[:3])


def bird_wing(a: Rig, x: float, y: float, deg: float, spread: float = 1) -> None:
    """크고 어엿한 새 날개. deg는 맨 앞 깃이 뻗는 쪽"""
    n = 7
    for i in range(n - 1, -1, -1):
        d = deg - i * 13.5 * spread
        ln = 58 - i * 4.6
        r = polar((x, y), d - 4, 8)
        part(a, [r, polar(polar((x, y), d, ln * 0.55), d + 90, 3), polar((x, y), d, ln)], [3, 6.2, 3], QUILL, bias=0.05)
        a.limb([polar((x, y), d, ln * 0.9), polar((x, y), d, ln)], [2.4, 2], [IV[3], WHITE])
        a.line([polar((x, y), d, ln * 0.4), polar((x, y), d, ln * 0.84)], QUILL[0])
    for i in range(5, -1, -1):
        d = deg + 3 - i * 15 * spread
        part(a, [polar((x, y), d, 6), polar((x, y), d, 30 - i * 2)], [4, 5], SCROLL, bias=0.05)
    blob(a, x + 2, y - 2, 8, 7, SCROLL)


def bat_wing(a: Rig, x: float, y: float, deg: float = 0) -> None:
    """반대쪽에 단 조그만 박쥐 날개"""
    a.push(deg, (x, y))
    tips = [(x - 22, y - 42), (x - 40, y - 30), (x - 46, y - 10), (x - 34, y + 6)]
    web = [(x, y - 6), (x - 9, y - 30), tips[0], (x - 29, y - 32), tips[1], (x - 38, y - 18), tips[2], (x - 35, y - 3), tips[3], (x - 18, y + 4), (x, y + 8)]
    slab(a, web, SKIN[:3], 6)
    for t in tips[1:]:
        part(a, [(x - 12, y - 26), ((x - 12 + t[0]) / 2 - 2, (y - 26 + t[1]) / 2), t], [1.4, 1.2, 0.6], SKIN[1:])
    part(a, [(x, y), (x - 10, y - 14), (x - 12, y - 28), tips[0]], [3.4, 2.8, 2.4, 0.8], SKIN[1:])
    a.pop()


# ---------------------------------------------------------------- 종이 상자 몸
def box_body(a: Rig, flaps: bool = True) -> None:
    """크기가 다른 상자 둘을 테이프로 이었다"""
    # 아래 상자. 뚜껑이 열려 치마처럼 벌어졌다
    if flaps:
        a.board([(99, 129), (109, 125), (114, 136), (103, 140)], PALE_SIDE, 2)
    a.board([(98, 112), (110, 108), (110, 127), (99, 132)], PALE_SIDE, 3)
    m = a.board([(57, 114), (99, 112), (99, 132), (59, 133)], PALE, 4, 0.1)
    if flaps:
        a.board([(58, 130), (78, 130), (75, 141), (53, 140)], PALE, 2, -0.1)
        a.board([(80, 130), (99, 129), (104, 140), (83, 141)], PALE, 2, -0.1)
    a.line([(62, 125), (74, 124)], PALE[0], m)
    # 위 상자
    a.board([(99, 71), (113, 76), (113, 110), (101, 117)], CARD_SIDE, 3)
    m = a.board([(53, 74), (100, 71), (102, 117), (55, 120)], CARD, 5, 0.1)
    a.line([(60, 88), (60, 108)], CARD[1], m)
    # 위로 세워 두라는 화살표 도장
    for x in (89, 96):
        a.stamp(x, 104, [(0, -4), (-1, -3), (0, -3), (1, -3), (-2, -2), (-1, -2), (0, -2), (1, -2), (2, -2), (0, -1), (0, 0), (0, 1), (0, 2)], LACQ[2])
    a.line([(86, 109), (99, 108)], LACQ[2], m)
    # 테이프
    tape(a, (77, 75), (79, 112), 3.2)
    tape(a, (54, 115), (104, 112), 3)
    chest_note(a, 91, 88)


def chest_note(a: Rig, x: float, y: float) -> None:
    """가슴에 붙은 붙임쪽지"""
    a.push(-6, (x, y))
    m = a.shape([(x - 7, y - 7), (x + 6, y - 7), (x + 6, y + 4), (x + 2, y + 8), (x - 7, y + 8)], False)
    a._sep(m, INK, True)
    paint(a, m, BRASS[3])
    paint(a, m & a.shape([(x - 8, y - 8), (x + 8, y - 8), (x + 8, y - 5), (x - 8, y - 5)], False), BRASS[2])
    a.poly([(x + 6, y + 4), (x + 2, y + 4), (x + 2, y + 8)], FIRE[4])
    waves(a, [((x - 5, y - 3), (x + 4, y - 3)), ((x - 5, y + 1), (x + 4, y + 1)), ((x - 5, y + 5), (x, y + 5))], m, BLUE[2])
    a.pop()


# ---------------------------------------------------------------- 팔
def king_paw(a: Rig, x: float, y: float, r: float, deg: float) -> None:
    for k in (-50, -17, 17, 50):
        p, q = polar((x, y), deg + k, r * 0.86), polar((x, y), deg + k * 0.86, r * 1.5)
        part(a, [p, polar((x, y), deg + k * 0.95, r * 1.2), q], [r * 0.2, r * 0.17, 0.6], [IV[1], IV[2], IV[3]], bias=0.1)
    blob(a, x, y, r, r * 0.94, PELT, bias=0.04)
    for k in (-50, -17, 17, 50):
        blob(a, *polar((x, y), deg + k, r * 0.74), r * 0.3, r * 0.3, PELT, bias=0.1)
    a.ell(x, y, r * 0.66, r * 0.62, PELT, bias=0.04)


def bear_arm(a: Rig, pts: Sequence[Pt], r: float, deg: float, k: float = 1) -> None:
    """상자에 테이프로 붙인 곰 팔"""
    m = a.limb(pts, [9 * k, 10 * k, 9.4 * k], PELT, sep=INK, full=True, fur=(0.07, 11))
    # 결을 따라 누운 털
    s = spline(pts, 12)
    for i in range(4, len(s) - 3, 5):
        x, y = s[i]
        for u in (-4, 2):
            a.tone(a.wedge([(x + u, y - 1), (x + u - 1, y + 3)], 0.6, 0.4) & m, PELT, 1 if u < 0 else -1)
    king_paw(a, *pts[-1], r, deg)
    (x, y), (u, v) = pts[0], pts[1]
    n = math.hypot(u - x, v - y)
    ux, uy = (u - x) / n, (v - y) / n
    tape(a, (x + ux * 4 - uy * 10 * k, y + uy * 4 + ux * 10 * k), (x + ux * 4 + uy * 10 * k, y + uy * 4 - ux * 10 * k), 2.6)


def claw(a: Rig, x: float, y: float, deg: float, gape: float = 0, k: float = 1) -> None:
    """가재 집게. deg 0이면 위를 본다"""
    a.push(deg, (0, 0), (x, y))
    a.push(gape, (6 * k, -4 * k))
    b = a.puff(a.shape([(u * k, v * k) for u, v in ((3, 0), (3, -10), (7, -20), (12, -29), (15, -22), (16, -10), (12, 1))]), SHELL, 5, sep=INK, full=True, bias=0.02)
    a.fill(a.shape([(u * k, v * k) for u, v in ((3, -9), (6, -13), (6, -9))], False) & b, IV[3])
    a.pop()
    a.push(-gape * 0.4, (-2 * k, 0))
    m = a.puff(a.shape([(u * k, v * k) for u, v in ((-11, 6), (-15, -6), (-14, -20), (-7, -32), (3, -38), (3, -28), (0, -20), (2, -10), (8, 0), (6, 9), (-4, 11))]), SHELL, 9, sep=INK, full=True, bias=0.08)
    for u, v in ((-1.4, -21), (-0.6, -15)):
        a.fill(a.shape([((u + i) * k, (v + j) * k) for i, j in ((-2, -2), (2, 0), (-2, 2))], False) & m, IV[3])
    for u, v in ((-8, -8), (-4, -2), (-9, -16), (-2, 5)):
        a.stamp(u * k, v * k, [(0, 0), (1, 0), (0, 1)], RED[0])
    a.line([(-11 * k, -14 * k), (-9 * k, -22 * k), (-5 * k, -28 * k)], FOX[3])
    a.pop()
    a.pop()


def claw_arm(a: Rig, pts: Sequence[Pt], deg: float, gape: float = 0, k: float = 1) -> None:
    """마디진 가재 팔"""
    for p, q, r in ((pts[0], pts[1], 5.4), (pts[1], pts[2], 6)):
        part(a, [p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), q], [r * 0.8, r, r * 0.86], SHELL, bias=0.04)
        a.stamp((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, [(0, 0), (1, 1)], RED[0])
    claw(a, *pts[2], deg, gape, k)
    (x, y), (u, v) = pts[0], pts[1]
    n = math.hypot(u - x, v - y)
    ux, uy = (u - x) / n, (v - y) / n
    tape(a, (x + ux * 3 - uy * 6, y + uy * 3 + ux * 6), (x + ux * 3 + uy * 6, y + uy * 3 - ux * 6), 2.2)


# ---------------------------------------------------------------- 가면
FACE = [(-21, -15), (-11, -23), (6, -24), (19, -18), (24, -4), (21, 10), (11, 21), (-4, 24), (-17, 18), (-23, 5), (-24.6, -7)]
MASKS = {
    "white": (SCROLL, [IV[0], IV[1], IV[2]], ROSE[2], HAIR[0]),
    "red": (SHELL, [LACQ[0], RED[0], RED[1]], FOX[3], INK),
    "teal": ([TEAL[0], TEAL[1], TEAL[2], TEAL[3]], [NIGHT[1], TEAL[0], TEAL[1]], ROSE[2], NIGHT[1]),
}


def mask_eye(a: Rig, x: float, y: float, r: float, s: int, mood: str, ramp: Ramp) -> None:
    if mood == "shut":
        # 눈꺼풀이 흰자보다 한 단계 어두워야 뜬 눈으로 보이지 않는다
        m = a.ell(x, y, r, r * 0.92, ramp[-3:-1], sep=INK, full=True, bias=0.3)
        for d in (0, 1):
            a.line([(x - r + 1, y + d), (x - r * 0.4, y + 2 + d), (x + r * 0.4, y + 2 + d), (x + r - 1, y + d)], INK, m)
        return
    if mood == "ouch":
        a.ell(x, y, r, r, [FIRE[4], WHITE], sep=INK, full=True, bias=0.4)
        for d in (0, 1):
            a.line([(x + s * (r - 2), y - r * 0.6 + d), (x - s * (r - 2.6), y + d), (x + s * (r - 2), y + r * 0.6 + d)], INK)
        return
    m = a.ell(x, y, r, r, [IV[3], WHITE], sep=INK, full=True, bias=0.5)
    u, v, k = {"smug": (-1.8, 0.8, 0.5), "read": (-0.6, 2.2, 0.46), "wild": (-1.6, 0, 0.36), "glee": (-1.4, -1.6, 0.52)}[mood]
    a.ell(x + u, y + v, r * k, r * k * 1.1, [INK], clip=m)
    a.px([(x + u - 1, y + v - 2), (x + u, y + v - 2), (x + u - 1, y + v - 1)], WHITE)
    if mood in ("smug", "read"):
        # 반쯤 내려온 눈꺼풀. 눈동자 위쪽을 살짝 덮어야 거만해 보인다
        cx, cy = a.at(x, y)
        cut = cy - r * (0.24 if mood == "smug" else 0.05)
        paint(a, m & (a.yy < cut), ramp[-2])
        paint(a, m & (np.abs(a.yy - cut) < 0.8), INK)


def mask(a: Rig, x: float, y: float, rot: float, kind: str, mood: str = "smug", mouth: str = "grin", peek: float = 0) -> None:
    """peek는 앞의 가면에 가린 얼굴이 옆으로 내다보도록 눈을 민 정도"""
    ramp, back, dot, brow = MASKS[kind]
    a.push(rot, (0, 0), (x, y))
    if kind == "white":
        for u, v, r in ((-19, -18, 7), (18, -20, 8)):
            blob(a, u, v, r, r, ramp)
            a.ell(u - 0.4, v + 0.4, r - 3, r - 3, ROSE[1:], bias=0.2)
    elif kind == "red":
        # 소뿔
        for s, u in ((-1, -15), (1, 15)):
            part(a, [(u, -17), (u + s * 10, -20), (u + s * 14, -30), (u + s * 10, -37)], [5, 4.6, 3, 0.8], [PAPER[0], PAPER[2], PAPER[3], GLOW])
            a.line([(u + s * 8, -23), (u + s * 11, -17)], PAPER[0])
            a.line([(u + s * 11, -26), (u + s * 15, -23)], PAPER[0])
    else:
        for s, u in ((-1, -14), (1, 14)):
            m = slab(a, [(u - 7, -15), (u + s * 5, -34), (u + 8, -14)], ramp, 4)
            a.fill(a.shape([(u - 3, -17), (u + s * 4, -28), (u + 4, -16)], False) & m, ROSE[1])
    # 뒤로 물러난 두께가 있어야 얼굴이 아니라 가면으로 보인다
    slab(a, [(u + 2.6, v + 1.6) for u, v in FACE], back, 4, True)
    m = slab(a, FACE, ramp, 9, True, 0.04)
    if kind == "white":
        # 주둥이가 도드라져야 광대가 아니라 짐승으로 보인다
        a.ell(-7, 11, 15, 9.6, [IV[2], IV[3], WHITE], clip=m, bias=0.2)
        a.line(arc(-7, 11, 15, 9.6, 20, 160), IV[1], m)
        for u, v in ((-3, -20), (-4, -16)):
            a.line([(u - 3, v), (u, v + 2), (u + 4, v)], STEEL[2], m)
    elif kind == "red":
        for v in (-14, -10):
            a.line([(-6, v), (-2, v + 2), (3, v)], RED[0], m)
    else:
        a.fill(a.shape([(-5, -22), (-2, -12), (2, -22)], False) & m, BRASS[3])
        for u, v in ((19, -8), (20, -3), (18, 14), (15, -13)):
            a.stamp(u, v, [(0, 0), (1, 0), (0, 1), (1, 1)], TEAL[0])
    # 볼연지
    for u, v, r in ((-17, 7, 3.4), (16, 6, 4.4)):
        a.ell(u, v, r, r, [dot], clip=m)
        a.stamp(u - r * 0.4, v - r * 0.5, [(0, 0)], WHITE)
    king_mouth(a, m, mouth)
    # 짐승 코
    slab(a, [(-13, 2.4), (-10, 0.8), (-3, 0.8), (-0.6, 2.4), (-2, 6), (-6, 8.4), (-10, 7)], [HAIR[0], HAIR[1], HAIR[2]], 3, True)
    a.stamp(-10, 2.6, [(0, 0), (1, 0), (2, 0)], HAIR[3])
    mask_eye(a, -13, -4, 5.4, -1, mood, ramp)
    mask_eye(a, 6 + peek, -5, 5.8 if peek else 6.8, 1, mood, ramp)
    # 붓으로 그은 두꺼운 눈썹
    up = {"smug": 0, "read": 1, "shut": -1, "wild": -2, "glee": -3, "ouch": 1}[mood]
    if mood in ("wild", "ouch"):
        s = 1 if mood == "wild" else -1
        lb, rb = [(-21, -11 - s * 3), (-14, -13), (-7, -10 + s * 3)], [(-1, -10 + s * 3), (7, -14), (17, -15 - s * 3)]
    else:
        lb, rb = [(-21, -10 + up), (-16, -13.6 + up), (-8, -12 + up)], [(-1, -13 + up), (7, -18 + up), (17, -15 + up)]
    rb = [(u + peek * 0.5, v) for u, v in rb]
    for pts in (lb, rb):
        # 옆으로 민 눈썹이 가면 밖으로 삐져나가지 않게 한다
        a.fill(a.wedge(pts, 2.6, 0.9) & (m if peek else True), brow)
    a.pop()


def king_mouth(a: Rig, m: np.ndarray, kind: str) -> None:
    if kind == "grin":
        # 한쪽 입꼬리가 볼까지 치켜 올라간 웃음
        t = a.puff(a.shape([(-16.6, 11.8), (-8, 13), (2, 12.6), (11, 10.6), (16, 7), (14, 11), (8, 15.6), (0, 17.6), (-9, 17.4), (-15, 14.6)]), [WHITE], 2, sep=INK, full=True)
        for u in (-11, -5, 1, 7):
            a.line([(u, 11), (u, 18)], IV[1], t)
        a.line([(-16, 14.4), (-4, 15.4), (8, 13.4), (15, 9)], INK, t)
        a.fill(a.shape([(1.8, 10), (6.4, 10), (6.4, 15), (1.8, 15)], False) & t, BRASS[3])
        a.line([(-16, 14.4), (-4, 15.4), (8, 13.4), (15, 9)], INK, t)
    elif kind in ("roar", "wail"):
        t = a.puff(a.shape([(-15.4, 12.8), (-7, 12.4), (4, 12), (12.4, 10), (12, 15), (7, 20.6), (-3, 23), (-12, 20)]), [RED[0]], 2, sep=INK, full=True)
        a.ell(-2, 21, 7.4, 3.6, ROSE[1:], clip=t)
        up = a.shape([(-17, 8), (14, 6), (14, 13 if kind == "roar" else 9), (-17, 15.6 if kind == "roar" else 11)], False) & t
        a.fill(up, WHITE)
        for u in (-9, -3, 3, 8):
            a.line([(u, 9), (u, 16)], IV[1], up)
    else:
        a.line([(-17, 13), (-10, 16), (0, 16.6), (9, 14), (15, 8)], INK, m)
        a.line([(-17, 14), (-10, 17), (0, 17.6), (9, 15), (15, 9)], INK, m)
        a.line([(-12, 19), (-2, 20.4), (6, 19)], IV[1], m)


def crown(a: Rig, x: float, y: float, rot: float) -> None:
    """색종이를 오려 이은 왕관. 이음매를 테이프로 붙였다"""
    a.push(rot, (0, 0), (x, y))
    m = a.board([(-19, 0), (-21, -14), (-13, -7), (-10, -19), (-3, -8), (1, -22), (6, -8), (13, -18), (15, -7), (23, -13), (20, 0), (10, 2), (-9, 2)], GOLD, 4, 0.06)
    a.line([(-19, -3), (-8, -1), (10, -1), (20, -3)], BRASS[1], m)
    for u, v, c in ((-10, -5, RED[2]), (1, -6, BLUE[3]), (12, -5, HEAL[2])):
        a.ell(u, v, 2.3, 2.3, [c], sep=BRASS[0], full=True)
        a.stamp(u - 1, v - 1, [(0, 0)], WHITE)
    tape(a, (-16, -6), (-15, 0), 2)
    a.pop()


# ---------------------------------------------------------------- 밑그림 다리
def king_legs(a: Big, legs: Sequence[tuple[Pt, Pt, float]]) -> None:
    """색을 못 칠한 다리와 발. (엉덩이, 발목, 발의 기울기)"""
    lines: list[Sequence[Pt]] = []
    fills, soft = [], []
    for (hx, hy), (x, y), rot in legs:
        q = lambda u, v: (x + u * math.cos(rot) - v * math.sin(rot), y + u * math.sin(rot) + v * math.cos(rot))
        lines += [[(hx - 6, hy), ((hx + x) / 2 - 6.6, (hy + y) / 2), q(-6, 0)], [(hx + 6, hy), ((hx + x) / 2 + 6.6, (hy + y) / 2), q(6, 1)]]
        foot = [q(-6, 0), q(-14, 2), q(-17.6, 6), q(-15, 9.4), q(0, 10), q(9, 9.4), q(10, 5), q(6, 1)]
        lines.append(foot)
        lines += [[q(-12, 5.6), q(-12.6, 9)], [q(-7.6, 5.6), q(-8, 9)]]
        soft += [[q(-3, 3), q(3, -5)], [q(1, 4.6), q(5, -1)], [q(-6, -5), q(4, -6.6)]]
        fills += [a.shape(foot), a.shape([(hx - 6, hy), (hx + 6, hy), q(6, 2), q(-6, 2)], False)]
    sketch(a, lines, fills, 1.0, soft)


# ================================================================ 보스_최종_진짜최종: 칸
KING_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "fix")
STAND = (((68, 138), (65, 145), 0.0), ((94, 138), (95, 145), 0.0))


def head_stack(a: Rig, x: float, y: float, rot: float, mood: str, mouth: str, slide: float = 0, top: str = "white", hat: tuple[float, float, float] | None = (9, -23, 5)) -> None:
    """어긋나게 겹쳐 쓴 가면 셋. slide는 뒤의 가면이 더 밀려난 정도.
    뒤의 두 가면은 눈 한쪽과 입꼬리까지 나와야 두건이 아니라 가면으로 보인다"""
    a.push(rot, (0, 0), (x, y))
    calm = "shut" if mood == "shut" else "smug"
    mask(a, 28 + slide, -7 - slide * 0.4, 13, "teal", calm, peek=10)
    if top == "white":
        mask(a, 14 + slide * 0.5, -3, 4, "red", calm, peek=10)
        mask(a, 0, 0, -7, "white", mood, mouth)
    else:
        mask(a, 11, -1, 0, "red", mood, mouth)
    if hat:
        crown(a, *hat)
    a.pop()


def held_scroll(a: Rig) -> None:
    """펼쳐 든 고친 내역. 줄마다 고친 자국이 붉다"""
    m = slab(a, [(18, 90), (44, 93), (80, 92), (108, 87), (109, 125), (80, 130), (44, 131), (19, 128)], SCROLL, 5, bias=0.1)
    waves(a, [((36, y), (x, y - 1)) for y, x in ((98, 92), (104, 84), (110, 94), (116, 78), (122, 90))], m, STEEL[2])
    for y, x0, x1 in ((98, 34, 62), (110, 52, 96), (116, 34, 70)):
        a.line([(x0, y + 1), (x1, y)], RED[2], m)
        a.line([(x0, y + 2), (x1, y + 1)], RED[2], m)
    a.board([(82, 114), (92, 113), (93, 122), (83, 123)], RED[1:3], 2, sep=None)
    a.line([(85, 116), (90, 116), (90, 120), (85, 120), (85, 118)], GLOW, m)
    for x, y0, y1 in ((18, 86, 131), (109, 84, 128)):
        part(a, [(x, y0 - 4), (x, y0)], [2.2, 2.2], RED[1:])
        part(a, [(x, y1), (x, y1 + 4)], [2.2, 2.2], RED[1:])
        part(a, [(x, y0), (x, (y0 + y1) / 2), (x, y1)], [4.6, 4.6, 4.6], SCROLL)


def barrier(a: Rig, x: float, w: float, lamp: bool) -> None:
    """줄무늬 가림막. x는 왼쪽 끝"""
    for u in (x + 5, x + w - 5):
        a.beam((u, 114), (u - 4, 157), 2, 2, POLE)
        a.beam((u, 114), (u + 4, 157), 2, 2, POLE)
    for y in (117, 134):
        m = a.board([(x, y), (x + w, y), (x + w, y + 10), (x, y + 10)], GOLD, 3, 0.1)
        on = ((a.xx + a.yy) % 14 < 6) & m
        paint(a, on, HAIR[0])
        paint(a, on & ~np.roll(m, 1, 0), HAIR[2])
        for u in (x + 5, x + w - 5):
            a.stamp(u, y + 4, [(0, 0), (1, 0), (0, 1), (1, 1)], STEEL[3])
    if lamp:
        # 철망을 씌운 작업등
        u = x + w / 2
        a.beam((u - 6, 114), (u + 6, 114), 3, 3, [STEEL[0], STEEL[1], STEEL[2]])
        m = a.puff(a.shape([(u - 7, 111), (u - 7, 103), (u - 4, 98), (u + 4, 98), (u + 7, 103), (u + 7, 111)], False), [FIRE[2], FIRE[3], FIRE[4], WHITE], 5, sep=INK, full=True, bias=0.2)
        a.line([(u, 98), (u, 111)], STEEL[1], m)
        a.line([(u - 7, 105), (u + 7, 105)], STEEL[1], m)
        a.beam((u - 3, 96), (u + 3, 96), 1.4, 1.4, [STEEL[1], STEEL[2], STEEL[3]])


def soles(a: Big) -> None:
    """앉아서 내민 발바닥. 발은 여전히 밑그림이다"""
    lines, fills = [], []
    spots = ((63, 145.4), (95, 145.4))
    for x, y in spots:
        lines.append([(x + u, y + v) for u, v in ((-9, 2), (-7, 8), (0, 9.6), (7, 8), (9, 2), (7, -4), (0, -5.6), (-7, -4), (-9, 2))])
        fills.append(disc(a, x, y + 2, 7.6))
        for u, v in ((-7.4, -6), (0, -8.6), (7.4, -6)):
            lines.append(ringed(x + u, y + v, 3.6, 90, 6))
            fills.append(disc(a, x + u, y + v, 3.2))
    sketch(a, lines, fills, 0.8)
    # 발바닥 살이 있어야 얼굴이 아니라 발로 보인다
    for x, y in spots:
        a.ell(x, y + 3, 4.8, 3.4, [STEEL[3]])
        for u, v in ((-7.4, -6), (0, -8.6), (7.4, -6)):
            a.ell(x + u, y + v, 1.4, 1.4, [STEEL[3]])


def scrap(a: Rig, x: float, y: float, rot: float, kind: str) -> None:
    """하늘로 흩어지는 조각"""
    a.push(rot, (0, 0), (x, y))
    if kind == "note":
        m = a.shape([(-6, -6), (6, -6), (6, 6), (-6, 6)], False)
        paint(a, m, BRASS[3])
        paint(a, m & a.shape([(-6, -6), (6, -6), (6, -4), (-6, -4)], False), BRASS[2])
        waves(a, [((-4, -1), (4, -1)), ((-4, 3), (2, 3))], m, BLUE[2])
    elif kind == "sheet":
        m = a.puff(a.shape([(-7, -8), (6, -9), (7, 7), (-6, 8)], False), SCROLL, 3, bias=0.2)
        waves(a, [((-4, -4), (4, -4)), ((-4, 0), (4, 0)), ((-4, 4), (3, 4))], m)
        a.line([(-5, 0), (5, 0)], RED[2], m)
    elif kind == "box":
        a.puff(a.shape([(-8, -5), (3, -7), (8, 1), (4, 7), (-6, 6)], False), CARD, 3, bias=0.1)
        tape(a, (-3, -3), (3, 4), 1.8)
    elif kind == "feather":
        m = a.limb([(-7, 3), (0, -1), (9, -3)], [1.6, 4.6, 1.2], QUILL)
        # 깃가지가 갈라진 틈
        for u, s in ((-2, 1), (3, 1), (1, -1)):
            a.fill(a.shape([(u, -1 + s), (u - 3, s * 7), (u - 0.6, s * 7)], False) & m, BLUE[1])
        a.line([(-12, 5), (-6, 2), (0, -1), (8, -3)], WHITE)
    elif kind == "horn":
        m = a.limb([(-5, 5), (2, 3), (6, -6)], [4, 3.2, 0.7], [PAPER[0], PAPER[2], PAPER[3], GLOW])
        # 잘린 밑동과 마디 금
        a.ell(-6.6, 5.6, 2, 3.4, [LACQ[2], LACQ[3]], rot=20)
        for u, v in ((-1, 5), (2.6, 2.6), (4.6, -1)):
            a.line([(u - 2.4, v - 3), (u + 2, v + 2)], PAPER[0], m)
    elif kind == "button":
        m = a.ell(0, 0, 6.6, 6.6, RED[1:], bias=0.1)
        a.line(arc(0, 0, 4.6, 4.6, 0, 360, 24), RED[0], m)
        a.px([(-2, -2), (1, -2), (-2, 1), (1, 1)], INK)
    a.pop()


def king(name: str) -> Big:
    a = Rig(KW, KH)
    legs = STAND
    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        a.push(0, (0, 0), (0, b * 2))
        bat_wing(a, 58, 80, b * 10)
        bird_wing(a, 114, 76, 68 - b * 9, 0.94 + b * 0.06)
        a.pop()
        cape(a, b * 2)
        a.push(0, (0, 0), (0, b * 2))
        box_body(a)
        claw_arm(a, [(108, 86), (126, 101), (141, 95 + b * 2)], 10 + b * 5, b * 14)
        collar(a)
        head_stack(a, 66, 49 + b * 1, b * -2, "shut" if b else "smug", "grin", b * 1.6)
        bear_arm(a, [(56, 90), (36, 101), (28, 122 + b)], 12, 262)
        a.pop()
    elif name == "ready":
        # 고친 내역을 펼쳐 들고 소리 내어 읽는다
        body = (2, (80, 140), (4, 3))
        a.push(*body)
        bat_wing(a, 58, 80, -12)
        bird_wing(a, 114, 76, 76, 0.8)
        a.pop()
        cape(a, 1)
        a.push(*body)
        box_body(a)
        collar(a)
        head_stack(a, 68, 50, -3, "read", "roar")
        a.pop()
        bear_arm(a, [(56, 92), (32, 90), (18, 100)], 10, 250, 0.86)
        held_scroll(a)
        king_paw(a, 17, 110, 9.6, 2)
        claw_arm(a, [(116, 92), (134, 110), (110, 138)], -6, 12)
    elif name == "strike":
        body = (-15, (84, 140), (10, 0))
        a.push(*body)
        bat_wing(a, 62, 78, 40)
        bird_wing(a, 114, 78, 72, 1.05)
        a.pop()
        cape(a, 6)
        a.push(*body)
        box_body(a)
        claw_arm(a, [(108, 88), (124, 98), (134, 90)], 34, 22)
        collar(a)
        head_stack(a, 74, 49, 9, "wild", "roar", 1)
        a.pop()
        # 어깨에서 크게 돌아 내려온 팔이 몸 앞을 덮친다
        bear_arm(a, [(60, 98), (32, 92), (25, 126)], 19, 262, 1.3)
        legs = (((74, 138), (70, 145), 0.0), ((106, 138), (118, 145), 0.0))
    elif name == "cast":
        a.push(0, (0, 0), (0, 3))
        bat_wing(a, 58, 82, 18)
        bird_wing(a, 114, 80, 44, 0.9)
        a.pop()
        cape(a, 5)
        a.push(0, (0, 0), (0, 3))
        box_body(a)
        collar(a)
        claw_arm(a, [(110, 88), (132, 84), (145, 62)], 8, 26)
        head_stack(a, 66, 54, 3, "glee", "roar", 2)
        bear_arm(a, [(55, 90), (30, 86), (18, 60)], 11, 96)
        a.pop()
    elif name == "hurt":
        body = (9, (84, 140), (4, 0))
        a.push(*body)
        bat_wing(a, 58, 80, 34)
        bird_wing(a, 114, 78, 66, 1.1)
        a.pop()
        cape(a, 3)
        a.push(*body)
        box_body(a)
        claw_arm(a, [(108, 88), (124, 96), (134, 86)], 6, 26)
        collar(a)
        head_stack(a, 66, 52, -4, "ouch", "wail", 0, "red", (16, -26, 14))
        a.pop()
        bear_arm(a, [(58, 90), (38, 104), (20, 96)], 11, 150)
        legs = (((69, 134), (62, 143), 0.3), ((96, 138), (100, 145), 0.0))
    else:
        # 털썩 앉아 손보기를 기다린다
        a.push(0, (0, 0), (0, 17))
        bat_wing(a, 58, 82, -26)
        bird_wing(a, 114, 82, 34, 0.7)
        a.pop()
        slab(a, [(48, 92), (112, 90), (123, 118), (128, 142), (129, 155), (40, 155), (44, 126)], SCROLL, 8, True)
        a.push(0, (0, 0), (0, 21))
        box_body(a, False)
        collar(a)
        claw_arm(a, [(108, 88), (121, 101), (112, 110)], -58, 4, 0.72)
        head_stack(a, 66, 52, -5, "shut", "line")
        bear_arm(a, [(56, 92), (46, 106), (62, 110)], 9, 330, 0.84)
        a.pop()
        barrier(a, 2, 40, True)
        barrier(a, 131, 41, False)
        legs = ()
    plug(a, 8)
    low = Big(KW, KH)
    if legs:
        # 두루마리는 다리 뒤로, 상자는 다리 앞으로 오도록 따로 그려 끼운다
        king_legs(low, legs)
    a = finish(a, KFOOT)
    if legs:
        # 맞을 때는 상자 뚜껑이 들려 정강이가 더 보인다
        show = low._alpha() & (a.yy >= np.where((name == "hurt") & (a.xx < 78), 137, 141))
        px = np.array(a.cv.im)
        px[show] = np.array(low.cv.im)[show]
        a.cv.im = Image.fromarray(px, "RGBA")
        a.cv = a.cv.copy()
    else:
        soles(a)
    king_air(a, name)
    return a


def king_air(a: Big, name: str) -> None:
    """몸에서 떨어져 있는 것과 움직임 선"""
    if name == "ready":
        dash(a, [[(6, 74), (10, 78)], [(14, 68), (16, 73)], [(3, 84), (7, 85)]])
    elif name == "strike":
        blade = a.wedge(arc(62, 86, 56, 66, 118, 150), 0.6, 2.2) | a.wedge(arc(62, 86, 56, 66, 176, 150), 0.6, 2.2)
        paint(a, blade & ~a._alpha() & (a.xx > 0), WHITE)
        dash(a, [arc(60, 88, 46, 56, 134, 158)], IV[2])
        dash(a, [[(2, 132), (5, 137)], [(1, 146), (5, 146)], [(4, 155), (8, 151)], [(38, 153), (42, 156)]], BRASS[3])
    elif name == "cast":
        def fly(c: Big) -> None:
            for it in ((40, 14, -18, "note"), (11, 29, 20, "sheet"), (96, 9, 14, "feather"), (125, 10, -24, "box"), (164, 15, 16, "note"), (146, 12, -8, "button"), (20, 9, 40, "horn"), (163, 44, -14, "sheet")):
                scrap(c, *it)
        over(a, fly)
        dash(a, [[(30, 34), (32, 28)], [(112, 34), (112, 28)], [(4, 44), (5, 38)], [(170, 34), (171, 29)]])
    elif name == "hurt":
        over(a, lambda c: mask(c, 33, 38, -34, "white", "smug", "grin"))
        dash(a, [arc(34, 40, 31, 31, 12, 44), arc(34, 40, 35, 35, 16, 38)])
        star(a, 62, 12, n=2)
        star(a, 6, 74)
        star(a, 166, 20, n=2)
    elif name == "fix":
        dash(a, [[(23, 90), (23, 85)], [(12, 93), (8, 89)], [(34, 93), (38, 89)], [(8, 103), (3, 102)], [(38, 103), (43, 102)]], FIRE[4])


# ================================================================ 노리개
def charm() -> Cv:
    """고친 내역. 붉은 끈으로 묶은 두루마리. 24x24"""
    a = Rig(24, 24)
    # 덜 말린 끝자락에 고친 줄이 보인다
    m = a.puff(a.shape([(6, 15), (17, 7), (20, 13), (10, 21)], False), SCROLL, 3, bias=0.1)
    a.line([(12, 17), (18, 12)], RED[2], m)
    a.line([(12, 19), (18, 14)], STEEL[2], m)
    r = a.limb([(5, 15), (17, 6)], [4.2, 4.2], SCROLL, sep=INK, full=True, bias=0.05)
    a.line([(8, 16), (19, 8)], IV[1], r)
    # 말린 끝
    e = a.ell(4.6, 15.4, 3.8, 4.2, SCROLL[1:], sep=INK, full=True, bias=0.2)
    a.line([(4, 12), (2, 14), (3, 17), (6, 17), (6, 14), (4, 15)], IV[0], e)
    # 끈과 나비매듭
    band = a.shape([(10, 4), (13, 4), (18, 15), (15, 15)], False) & r
    paint(a, band, RED[2])
    paint(a, band & ~np.roll(band, 1, 1), RED[3])
    paint(a, band & ~np.roll(band, -1, 1), RED[1])
    for pts in ([(12, 8), (7.6, 7), (8.6, 3.6), (12, 8)], [(12, 8), (12.6, 3), (16, 4), (12, 8)]):
        a.limb(pts, [0.7] * 4, RED[2:], sep=INK, full=True)
    a.ell(12, 8, 1.3, 1.3, [RED[3]])
    a = finish(a, 23)
    star(a, 20, 3, WHITE)
    return a.cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {"dummy": dummy, "noname": noname, "copypaste": copypaste, "todo": todo}


def inspect(name: str, cv: Cv, foot: int) -> None:
    """반투명, 잘림, 바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert y == foot, f"{name}: 아래 끝 y={y}, 기대 {foot}"


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"

    def on(im: Image.Image, k: int, bg: str) -> Image.Image:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)

    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    to.mkdir(parents=True, exist_ok=True)
    wide = big.width * 2
    page = Image.new("RGBA", (wide, small.height * 4 + big.height * 3 + 20), rgba(dark))
    page.paste(on(small, 4, light), (0, 0))
    page.paste(on(small, 4, dark), (small.width * 4 + 10, 0))
    x = small.width * 8 + 20
    for i, (im, bg) in enumerate(((small, light), (small, dark), (black(small), light))):
        page.paste(on(im, 1, bg), (x, i * (small.height + 10)))
    page.paste(on(icon, 8, light), (x, 3 * (small.height + 10)))
    page.paste(on(icon, 1, dark), (x + 200, 3 * (small.height + 10)))
    y = small.height * 4 + 10
    page.paste(on(big, 2, dark), (0, y))
    page.paste(on(big, 1, light), (0, y + big.height * 2 + 10))
    page.paste(on(black(big), 1, light), (big.width, y + big.height * 2 + 10))
    page.convert("RGB").save(to / "all.png")
    for i, n in enumerate(MOBS):
        row = small.crop((0, i * FH, small.width, i * FH + FH))
        on(row, 6, dark if i % 2 else light).convert("RGB").save(to / f"mob_{n}.png")
    on(small, 6, light).convert("RGB").save(to / "mobs.png")
    for s in range(0, len(KING_COLS), 2):
        e = min(len(KING_COLS), s + 2)
        on(big.crop((s * KW, 0, e * KW, KH)), 4, light if s % 4 else dark).convert("RGB").save(to / f"king_{s}.png")


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    kings = [king(n).cv for n in KING_COLS]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet([kings], KW, KH), charm().im
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, FOOT)
    for n, cv in zip(KING_COLS, kings):
        inspect(f"finalking {n}", cv, KFOOT)
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0].im)[:, :, 3])[0].min())
    save(small, "mobs_testroom.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_finalking.png", {
        "fw": KW, "fh": KH, "ox": 84, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(KING_COLS)}],
    })


if __name__ == "__main__":
    main()
