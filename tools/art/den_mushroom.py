"""곁 사냥터 "버섯 굴": 말불버섯, 광대버섯, 곰팡이, 노루궁뎅이버섯과 왕 영지 영감, 포자 주머니 노리개.

실행: python3 tools/art/den_mushroom.py [--preview 폴더]
결과: public/assets/mobs_mushroom.png/json(48x48, 다섯 칸씩 네 줄)
      public/assets/boss_reishi.png/json(128x112, 여섯 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

from boss_kit import GROUND, Big, polar
from boss_kit import check as check_king
from mob_kit import WHITE, Pt, Ramp, along, check as check_mobs, done as finish, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, SKIN, LACQ = P["ivory"], P["hair"], P["dirt"], P["paper"], P["skin"], P["lacquer"]
RED, FIRE, FOX, ROSE, BRASS, ROCK = P["red"], P["fire"], P["fox"], P["rose"], P["brass"], P["rock"]
LEAF, BLUE, TEAL, STEEL, WATER, PURPLE = P["leaf"], P["blue"], P["teal"], P["steel"], P["water"], P["purple"]
GLOW = P["glow"][0]
FOOT = 45  # 발바닥 외곽선이 놓이는 줄
SPORE = [PAPER[0], BRASS[2], BRASS[3]]


def settle(a: Big, foot: int = FOOT) -> Big:
    """외곽선을 두르고 가장 낮은 점을 바닥 줄에 맞춘다"""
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


def cloudlet(a: Big, items: Sequence[tuple[float, float, float]], ramp: Ramp) -> None:
    """겹친 동그라미로 만든 김이나 포자 구름"""
    for x, y, r in items:
        a.ell(x, y, r, r * 0.92, ramp, sep=ramp[0], full=True, bias=0.12)


# ---------------------------------------------------------------- 말불버섯
BALL = [PAPER[0], PAPER[2], PAPER[3], IV[3]]
MAD = [RED[0], RED[1], RED[2], RED[3]]
VEST = [TEAL[0], TEAL[1], TEAL[2]]
BUTTON = [".kkk.", "kbbck", "kbcak", "kcaak", ".kkk."]
BUTTON_C = {"k": INK, "b": BRASS[3], "c": BRASS[2], "a": BRASS[1]}
PUFF_C = {"k": INK, "w": WHITE, "m": RED[0], "t": ROSE[2], "r": ROSE[1]}
HOLD = [
    "kk........kk..",
    "kkkk....kkkkk.",
    ".wwkk..kkwww..",
    ".wkkw..wkkww..",
    ".wkkw..wkkww..",
    "..ww....www...",
    "..............",
    ".....kk.......",
    "....kmmk......",
    ".....kk.......",
]
BURST = [
    "kkk........kkk..",
    ".kkkk....kkkkk..",
    ".wwwkk..kkwwww..",
    "wwwwww..wwwwwww.",
    "wwkwww..wwkwwww.",
    "wwwwww..wwwwwww.",
    ".wwww....wwwww..",
    "................",
    "...kkkkkkkk.....",
    "..kwkwkwkwwk....",
    "...kkkkkkkk.....",
]
BUMP = [
    "kk.......kk..",
    ".kkk...kkkk..",
    "..kkk.kkkk...",
    ".wkkw.wkkww..",
    ".wkkw.wkkww..",
    "..ww...www...",
    ".kkkkkkkkk...",
    ".kwwwwwwwk...",
    "..kmmmmmk....",
    "...kkkkk.....",
]
PFFT = [
    "kk..kk..kk..kk",
    "..kk......kk..",
    "kk..kk..kk..kk",
    "..............",
    "...kkkkkk.....",
    "..kmmmmmmk....",
    "...kktttk.....",
    ".....ktk......",
    "......k.......",
]


def warts(a: Big, m: np.ndarray, x: float, y: float, rx: float, ry: float, c: str, lit: str) -> None:
    """정수리에 돋은 좁쌀 돌기"""
    for u, v in ((-0.5, -0.6), (-0.16, -0.78), (0.2, -0.72), (0.5, -0.5), (0.02, -0.5), (0.76, -0.22), (0.36, -0.28), (-0.74, -0.34)):
        px, py = a.ip(x + u * rx, y + v * ry)
        if m[min(47, max(0, py)), min(47, max(0, px))]:
            a.cv.px(px, py, lit)
            a.cv.dots([(px + 1, py), (px, py + 1)], c)


def pore(a: Big, x: float, y: float, ramp: Ramp, open_: bool = False) -> None:
    """포자가 새어 나오는 꼭대기 구멍"""
    r = 3.4 if open_ else 2.6
    a.limb([(x, y + 3), (x, y - 1.6)], [r + 1.4, r], ramp, sep=ramp[0], full=True)
    a.ell(x, y - 2.4, r - 0.4, 1.3 if open_ else 0.9, [INK])


def stub(a: Big, pts: Sequence[Pt], ramp: Ramp, shoe: bool = False) -> None:
    """짧은 팔다리. 발에는 짚신을 신었다"""
    a.limb(pts, [2.2] * len(pts), ramp, sep=INK, full=True)
    if shoe:
        sandal(a, *pts[-1])


def sandal(a: Big, x: float, y: float) -> None:
    a.limb([(x + 1.4, y + 0.8), (x - 2.8, y + 1)], [2, 1.9], [DIRT[1], DIRT[3], DIRT[5]], sep=INK, full=True)
    a.px([(x - 1, y), (x - 2, y)], RED[2])


def vest(a: Big, m: np.ndarray, x: float, y: float, rx: float, ry: float, gap: float, snapped: bool = False, far: bool = True) -> None:
    """터질 듯한 조끼. gap은 벌어진 앞섶의 반폭, far는 먼 쪽 앞섶도 보이는지"""
    x0, y0 = a.at(x, y)
    c, s = math.cos(a.ang), math.sin(a.ang)
    u = ((a.xx - x0) * c + (a.yy - y0) * s) / rx
    v = (-(a.xx - x0) * s + (a.yy - y0) * c) / ry
    front = -0.22
    top = 0.2 + 0.5 * np.clip(np.abs(u - front) - gap, 0, 1) * -0.9
    k = np.abs(u - front) - gap - 0.28 * np.clip(v - 0.3, 0, 1) * (0.4 if not snapped else 1.6)
    body = m & (v > top) & (k > 0) & (far | (u > front))
    idx = np.where(u > 0.45, 0, np.where(u < -0.7, 2, 1))
    idx = np.where((v > 0.72) & (idx > 0), idx - 1, idx)
    a._sep(body, INK, True)
    a._put(body, idx, VEST)
    paint(a, body & (k < 0.09), BRASS[2])
    if not snapped:
        # 배를 가로질러 겨우 채운 단추
        a.line([(x + (front - gap - 0.05) * rx, y + 0.5 * ry), (x + (front + gap + 0.05) * rx, y + 0.5 * ry)], INK)
        bx, by = a.ip(x + front * rx, y + 0.5 * ry)
        a.cv.grid(bx - 2, by - 2, BUTTON, BUTTON_C)


def cheeks(a: Big, pts: Sequence[tuple[float, float, float]], ramp: Ramp) -> None:
    for x, y, r in pts:
        a.ell(x, y, r, r * 0.86, ramp, sep=ramp[0], full=True, bias=0.16)


def puffball(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        x, y, rx, ry = 24, 27 + b * 0.5, 15 + b, 14.5
        stub(a, [(31, 38), (32, 42)], BALL[:3], True)
        stub(a, [(11, 31 + b), (6, 34 - b), (5, 31 - b)], BALL[:3])
        pore(a, x + 2, y - ry - 0.4, BALL)
        m = a.ell(x, y, rx, ry, BALL, sep=INK, full=True)
        warts(a, m, x, y, rx, ry, BALL[0], WHITE)
        vest(a, m, x, y, rx, ry, 0.3)
        cheeks(a, [(12.6 - b, 27 + b, 4.6), (28.4 + b, 27 + b, 5)], [ROSE[1], ROSE[2], GLOW])
        face(a, 20.6, 24 + b, HOLD, PUFF_C)
        sandal(a, 18.6, 42)
        stub(a, [(36, 32 + b), (40, 35 - b), (37, 38 - b)], BALL)
    elif f == 2:
        # 두 배로 부풀어 새빨개진다. 단추가 튕겨 나간다
        x, y, rx, ry = 24, 26, 18.6, 17.4
        stub(a, [(33, 41), (34, 43)], MAD[:3], True)
        stub(a, [(9, 26), (4.4, 21)], MAD[:3])
        pore(a, x + 2, y - ry + 0.4, MAD, True)
        m = a.ell(x, y, rx, ry, MAD, sep=INK, full=True, bias=0.08)
        warts(a, m, x, y, rx, ry, MAD[1], FOX[3])
        vest(a, m, x, y, rx, ry, 0.44, True)
        cheeks(a, [(9.6, 26, 5.4), (30, 26, 6.2)], [RED[2], RED[3], FOX[3]])
        face(a, 19.6, 20.4, BURST, PUFF_C)
        sandal(a, 17, 43)
        stub(a, [(39, 27), (43.4, 22)], MAD)
    elif f == 3:
        # 배를 내밀고 날아가 들이받는다
        x, y, rx, ry = 20.4, 26, 18, 15.6
        stub(a, [(34, 18), (40, 14), (43, 16)], BALL[:3])
        a.pose(24, (x, y))
        pore(a, x + 3, y - ry, BALL)
        a.pose()
        stub(a, [(30, 38), (37, 40), (42, 38)], BALL[:3], True)
        a.pose(24, (x, y))
        m = a.ell(x, y, rx, ry, BALL, sep=INK, full=True)
        warts(a, m, x, y, rx, ry, BALL[0], WHITE)
        vest(a, m, x, y, rx, ry, 0.42, True, far=False)
        a.pose()
        cheeks(a, [(14, 19.6, 3.6), (30.6, 26.4, 4.6)], [ROSE[1], ROSE[2], GLOW])
        face(a, 23, 20.4, BUMP, PUFF_C, shear=-0.2)
        # 배꼽
        a.stamp(7, 30, [(0, 0), (1, 1), (2, 0)], BALL[0])
        stub(a, [(24, 40), (31, 43.4), (36, 43.4)], BALL, True)
        stub(a, [(37.4, 29), (41, 26), (43, 30)], BALL)
    else:
        # 바람 빠진 공처럼 쭈그러든다
        stub(a, [(12, 38), (6, 36), (4, 32)], BALL[:3])
        a.limb([(30, 27), (35, 21), (34, 15)], [6, 4, 3], BALL, sep=INK, full=True)
        a.ell(33.8, 12.6, 2.6, 1.4, [INK])
        m = a.puff(a.shape([(7, 36), (11, 26), (20, 21), (30, 22), (38, 28), (42, 36), (40, 42), (28, 44), (14, 44), (8, 42)]), BALL, 9, sep=INK, full=True)
        for q in ([(35, 26), (31, 30), (33, 35)], [(30, 22), (32, 26)], [(38, 33), (36, 38)]):
            a.line(q, BALL[0], m)
        vest(a, m, 25, 32, 18, 12, 0.5, True)
        face(a, 21, 31, PFFT, PUFF_C)
        sandal(a, 13, 43.4)
        sandal(a, 31, 43.4)
        stub(a, [(37, 34), (42, 36), (43.4, 40.4)], BALL)
    settle(a)

    def extra(b: Big) -> None:
        if f == 2:
            cloudlet(b, [(18, 5, 2), (34, 5, 2.4), (39, 9.4, 1.6)], [STEEL[2], STEEL[4], WHITE])
        elif f == 4:
            cloudlet(b, [(36, 9, 2.6), (31, 6, 3.4), (39, 4.6, 3), (25, 3.8, 2.2)], SPORE)

    over(a, extra)
    if f == 2:
        a.cv.grid(1, 36, BUTTON, BUTTON_C)
        a.cv.line([(7, 35), (9, 33)], WHITE)
    elif f == 3:
        a.cv.line([(1, 14), (4, 17)], BRASS[3]).line([(3, 41), (5, 39)], BRASS[3])
        for y0 in (18, 33):
            a.cv.line([(43, y0), (46, y0)], IV[3])
    elif f == 4:
        a.cv.dots([(20, 9), (45, 9), (42, 12), (22, 13), (28, 12)], BRASS[3])
    return a


# ---------------------------------------------------------------- 광대버섯
CAP = [RED[0], RED[1], RED[2], RED[3]]
SILK = [IV[0], IV[2], IV[3], WHITE]
SILK_FAR = [IV[1], IV[2], IV[3]]
JACKET = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
TROU = [BRASS[1], BRASS[2], BRASS[3]]
MASK_C = {"k": INK, "w": WHITE, "m": RED[0], "r": RED[2], "L": FOX[3], "B": FOX[2], "s": FOX[1], "S": FOX[0], "g": GLOW}
# 웃는 눈과 매부리코를 깎은 나무탈. 턱은 따로 달렸다
GRIN = [
    "....kkkkkkkkk....",
    "..kkgLLLLLBBBkk..",
    ".kgLLLLrLLLBBBsk.",
    ".kLkkkLLLkkkkBsk.",
    "kLkkkkkLLkkkkkBsk",
    "kLkgLLkLLkLLLkBsk",
    "kLLLLLggLBLLBBBsk",
    "kLLLLgLLLBBBBBBsk",
    "krrLLgLLLBsBrrrsk",
    "krrLgLLLLBsBrrrsk",
    "kLLkLLLBBssBkrssk",
    ".kLkkSSSSSBkkBsk.",
    ".kLLkkkkkkkkBssk.",
    "..kkwmmwmmwkkkk..",
    "...kBkkkkkkBsk...",
    "....kLLBBBsSk....",
    ".....kkkkkkk.....",
]
SHY = [
    ".kk....kk..",
    "k.........k",
    "...........",
    ".kk....kk..",
    ".kk....kk..",
    "rr......rr.",
    "....kk.....",
    "...kmmk....",
    "....kk.....",
]


def red_cap(a: Big, x: float, y: float, rx: float = 17, ry: float = 9.6, rot: float = 0) -> None:
    """흰 점이 난 붉은 갓. (x, y)는 갓 밑동 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    x0, y0 = a.at(x, y)
    c, s = math.cos(a.ang), math.sin(a.ang)
    u = (a.xx - x0) * c + (a.yy - y0) * s
    v = -(a.xx - x0) * s + (a.yy - y0) * c
    low = 1.6 - 2.2 * (u / rx) ** 2 + 0.6
    m = a.puff((np.hypot(u / rx, v / ry) <= 1) & (v <= low), CAP, 9, sep=INK, full=True, bias=0.02)
    for px, py, r in ((-0.62, -0.26, 2), (-0.2, -0.62, 2.5), (0.36, -0.58, 2.1), (0.14, -0.14, 2.2), (0.7, -0.16, 1.7), (-0.3, -0.02, 1.4)):
        a.ell(x + px * rx, y + py * ry, r * 1.15, r * 0.9, [IV[2], IV[3], WHITE], sep=CAP[0], full=True, clip=m, bias=0.25)
    a.ang, a.piv, a.off = keep


def hansam(a: Big, arm: Sequence[Pt], flow: Sequence[Pt], far: bool = False, end: float = 4.6) -> None:
    """색동을 댄 팔과, 손을 덮고 길게 흐르는 흰 한삼. flow는 손목에서 소매 끝까지의 흐름, end는 끝의 반폭"""
    # 팔
    rr = [2.6] * len(arm)
    m = a.limb(arm, rr, [IV[0], IV[2]], sep=INK, full=True)
    _, t = along(a, arm, rr)
    hues = (RED[1], BRASS[1], BLUE[2]) if far else (RED[2], BRASS[2], BLUE[3])
    for i in range(6):
        # 손목 끝은 한삼과 같은 흰색이라야 천 밖으로 색점이 남지 않는다
        paint(a, m & (t >= i / 6) & (t <= (i + 1) / 6), hues[i % 3] if i < 5 else IV[2])
    # 천. 손목에서 모인 주름이 끝으로 퍼진다
    s = spline([a.at(*p) for p in flow], 24)
    n = len(s)
    g = np.gradient(s, axis=0)
    g /= np.maximum(np.hypot(g[:, 0], g[:, 1]), 1e-6)[:, None]
    dx, dy = a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]
    j = np.hypot(dx, dy).argmin(-1)
    dx, dy = (np.take_along_axis(d, j[..., None], -1)[..., 0] for d in (dx, dy))
    k = j / (n - 1)
    r = 2.3 + (end - 2.3) * k**0.8
    q = (dx * g[j, 1] - dy * g[j, 0]) / r
    past = dx * g[j, 0] + dy * g[j, 1]
    m = (np.abs(q) <= 1) & (np.abs(past) < 0.8 + 1.0 * (np.sin(q * 6) > 0)) & ((j > 0) | (np.hypot(dx, dy) < 2.4))
    ramp = SILK_FAR if far else SILK
    fold = (np.abs(q - 0.42) * r < 0.5) | ((np.abs(q + 0.32) * r < 0.5) & (k > 0.45))
    lit = -g[j, 1] * q * 0.7 + g[j, 0] * q * 0.7
    idx = np.where(lit > 0.45, 1, np.where(lit < -0.1, 3, 2)) - (fold & (k > 0.2))
    a._sep(m, INK, True)
    a._put(m, np.clip(idx, 0, len(ramp) - 1), ramp)


def beoseon(a: Big, hip: Pt, x: float, y: float = 43, toe: float = 0) -> None:
    """통 넓은 바지와 코가 들린 흰 버선"""
    a.limb([(x + 1, y), (x - 2, y + 0.4), (x - 4, y - 1 - toe)], [1.9, 1.7, 0.6], SILK, sep=INK, full=True)
    a.limb([hip, ((hip[0] + x) / 2 + 0.6, (hip[1] + y) / 2), (x + 1, y - 3)], [3, 3.4, 2.2], TROU, sep=INK, full=True)


def tumbler(a: Big, neck: Pt, hip: Pt) -> None:
    """옥색 저고리와 붉은 띠"""
    a.limb([neck, ((neck[0] + hip[0]) / 2 + 0.4, (neck[1] + hip[1]) / 2), hip], [4, 4.8, 5], JACKET, sep=INK, full=True)
    a.limb([(hip[0] - 4.6, hip[1] - 1), (hip[0], hip[1]), (hip[0] + 4.6, hip[1] - 1)], [1.2] * 3, RED[1:], sep=INK, full=True)


def ruff(a: Big, x: float, y: float, rot: float = 0) -> None:
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    for i in (-6, 6, -3, 3, 0):
        a.ell(x + i, y + 1.4 - abs(i) * 0.14, 2.3, 2.6, SILK[1:], sep=IV[0], full=True, bias=0.05)
    a.ang, a.piv, a.off = keep


def noggin(a: Big, x: float, y: float) -> None:
    """탈 뒤로 보이는 허연 머리와 탈을 묶은 끈"""
    m = a.ell(x, y, 8.6, 8.4, [IV[1], IV[2], IV[3]], sep=INK, full=True)
    a.line([(x, y - 1), (x + 9, y - 2)], RED[2], m)


def mask(a: Big, x: float, y: float) -> None:
    face(a, x, y, GRIN, MASK_C)


def toadstool(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 한 팔은 들고 한 팔은 늘어뜨린 춤사위
        hansam(a, [(20, 32 + b), (13, 30 + b), (9.4, 23 + b)], [(9, 21.6 + b), (6.4, 25 + b), (6, 31 + b), (6.6 - b, 39 + b)], True)
        beoseon(a, (28, 38), 32)
        beoseon(a, (23, 38), 21)
        tumbler(a, (25, 31 + b), (25.6, 37))
        ruff(a, 24, 29.6 + b)
        noggin(a, 26.6, 20 + b)
        mask(a, 21.4, 21.6 + b)
        red_cap(a, 25, 11.4 + b)
        hansam(a, [(30, 32 + b), (34.6, 36 + b), (38, 33 + b)], [(38.4, 32 + b), (41, 34 + b), (41.6, 38), (42 + b, 43)], end=4)
    elif f == 2:
        # 두 소매를 가슴 앞에 모으고 한 발을 든다
        beoseon(a, (30, 38), 32)
        beoseon(a, (25, 37), 17, 39.4, 1)
        tumbler(a, (28, 31), (28.4, 37))
        ruff(a, 27, 28.4)
        noggin(a, 29.6, 20)
        mask(a, 25, 22)
        red_cap(a, 28, 12.6, rot=6)
        hansam(a, [(23, 33), (15, 34), (10.6, 27)], [(10, 25.6), (6.6, 28), (5.6, 34), (5.6, 41)], True, end=4)
        hansam(a, [(33, 32), (25, 36.4), (15.6, 31)], [(14.6, 29.6), (13, 34), (13.4, 39), (14, 44)], end=4)
    elif f == 3:
        # 소매를 크게 휘둘러 포자를 뿌린다
        hansam(a, [(28, 31), (34, 29), (38, 25)], [(38, 25), (42, 21), (42, 14), (39, 6)], True, end=4.4)
        beoseon(a, (30, 37), 39, 42)
        beoseon(a, (24, 38), 15, 43, 1)
        tumbler(a, (23, 31), (27, 37))
        ruff(a, 22.6, 29, -8)
        noggin(a, 26.4, 19.6)
        mask(a, 21.4, 22)
        red_cap(a, 24.4, 12.4, rot=-9)
        hansam(a, [(26, 33), (19, 37), (12, 35)], [(12, 35), (6.6, 31), (5.4, 22), (6.4, 11)], end=4.4)
    else:
        # 탈이 벗겨져 수줍은 맨얼굴이 드러난다
        hansam(a, [(25, 32), (18, 33), (13, 30)], [(12.6, 29), (8.4, 31), (6.4, 36), (6, 42)], True, end=4)
        beoseon(a, (31, 38), 37, 42)
        beoseon(a, (26, 38), 22, 43, 2)
        tumbler(a, (28, 31), (28.6, 37))
        ruff(a, 27.6, 28.4, 8)
        a.ell(27, 20, 9, 8.6, [IV[1], IV[2], IV[3], WHITE], sep=INK, full=True, bias=0.2)
        face(a, 25, 21, SHY, {"k": INK, "r": ROSE[2], "m": RED[0]})
        red_cap(a, 29, 11.6, rot=12)
        hansam(a, [(33, 32), (38, 31), (39.4, 24)], [(39.6, 23), (42.6, 25), (42.4, 31), (41.6, 38)], end=4)
    settle(a)
    if f == 3:
        over(a, lambda b: cloudlet(b, [(5, 8, 3), (10, 5, 2.4), (4, 42, 2.4)], SPORE))
        a.cv.dots([(11, 11), (13, 7), (1, 13), (9, 43), (1, 38), (15, 3)], BRASS[3])
    elif f == 4:
        # 돌리면 줄이 깨지므로 두 줄마다 한 칸씩 밀어 기울인다
        for j, row in enumerate(GRIN):
            a.cv.grid(j // 6, 8 + j, [row], MASK_C)
        a.cv.line([(14, 10), (17, 6), (14, 3)], RED[2])
        a.cv.dots([(1, 5), (5, 3), (3, 27)], WHITE)
    return a


# ---------------------------------------------------------------- 곰팡이
FUZZ = [BLUE[2], BLUE[3], BLUE[4], STEEL[4]]
FUZZ_FAR = [BLUE[1], BLUE[2], BLUE[3]]
WRAP = [ROSE[0], ROSE[1], ROSE[2], GLOW]
MOLD_C = {"k": INK, "w": WHITE, "m": RED[0], "t": ROSE[2], "r": ROSE[2], "b": BLUE[2], "l": BLUE[4]}
DOZE = [
    "bbbbb....bbbbb",
    "bbbbb....bbbbb",
    "kkkkk....kkkkk",
    ".wkkw....wkkw.",
    "r............r",
    "rr...kk.....rr",
    "....k..k......",
]
YAWN = [
    ".............",
    "kk.......kk..",
    "..kk...kk....",
    "kk.......kk..",
    "...kkkkk.....",
    "..kmmmmmk....",
    ".kmmmmmmmk...",
    ".kmmmmmmmk...",
    ".kmmttttmk...",
    "..ktttttk....",
    "...kkkkk.....",
]
BLOW = [
    "kk.......kk..",
    ".kkk...kkkk..",
    ".wwkk.kkwww..",
    ".wkkw.wkkww..",
    "..ww...www...",
    "r..kkk....rr.",
    "..kmmmk..rrr.",
    ".kmmmmmk.....",
    "..kmmmk......",
    "...kkk.......",
]
FLAT = [
    "kk...kk..kk...kk",
    "..kkk......kkk..",
    "kk...kk..kk...kk",
    "................",
    "....kk..kk..k...",
    "...k..kk..kk....",
]


def tuft(a: Big, items: Sequence[tuple[float, float, float]], ramp: Ramp = FUZZ, seed: int = 3) -> np.ndarray:
    """솜뭉치. 겹친 동그라미의 가장자리에 솜털을 세운다"""
    whole = np.zeros((a.h, a.w), bool)
    for x, y, r in items:
        whole |= np.hypot(a.xx - a.at(x, y)[0], a.yy - a.at(x, y)[1]) <= r
    # 바닥에 닿은 쪽은 납작하다. 둥근 채로 두면 밑에 한 점짜리 꼭지가 매달린다
    flat = a.yy < FOOT
    whole &= flat
    a._sep(whole, INK, True)
    for x, y, r in items:
        a.ell(x, y, r, r, ramp, bias=0.06, clip=flat)
    # 뭉치 안의 곱슬한 결
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(whole)
    for _ in range(len(xs) // 38):
        i = int(rng.integers(len(xs)))
        x, y = int(xs[i]), int(ys[i])
        dark = rng.random() < 0.4
        for dx, dy in ((0, 0), (1, 1), (2, 0)) if dark else ((0, 1), (1, 0), (2, 1)):
            if 0 <= x + dx < a.w and 0 <= y + dy < a.h and whole[y + dy, x + dx]:
                q = np.zeros_like(whole)
                q[y + dy, x + dx] = True
                a.tone(q, ramp, -1 if dark else 1)
    return whole


def spikes(a: Big, pts: Sequence[tuple[Pt, Pt]]) -> None:
    """솜 위로 솟은 홀씨 대. 끝에 동그란 머리가 달렸다"""
    for p, q in pts:
        a.limb([p, q], [0.6, 0.6], [BLUE[3]], sep=INK, full=True)
        a.ell(*q, 1.7, 1.7, [TEAL[1], TEAL[2], TEAL[3]], sep=INK, full=True)


def patchwork(a: Big, m: np.ndarray, folds: Sequence[Sequence[Pt]] = ()) -> None:
    """헌 조각 보자기의 무늬. 조각마다 빛깔이 다르고 실밥이 보인다"""
    px = np.array(a.cv.im)
    lvl = np.zeros(m.shape, int)
    for i, c in enumerate(WRAP):
        lvl[(px[:, :, :3] == [int(c[j : j + 2], 16) for j in (1, 3, 5)]).all(-1)] = i
    u, v = a.xx + a.yy * 0.35, a.yy - a.xx * 0.3
    cell = (np.floor(u / 11) + 2 * np.floor(v / 10)).astype(int) % 3
    a._put(m & (cell == 1), lvl, [PAPER[0], PAPER[1], PAPER[2], PAPER[3]])
    a._put(m & (cell == 2), lvl, [PURPLE[1], PURPLE[2], PURPLE[2], PURPLE[3]])
    seam = ((np.floor(u) % 11 == 0) | (np.floor(v) % 10 == 0)) & ((a.xx + a.yy) % 2 == 0)
    paint(a, m & seam, ROSE[0])
    for q in folds:
        a.line(q, ROSE[0], m)


def bundle(a: Big, pts: Sequence[Pt], folds: Sequence[Sequence[Pt]] = (), r: float = 7) -> np.ndarray:
    m = a.puff(a.shape(pts), WRAP, r, sep=INK, full=True, bias=0.05)
    patchwork(a, m, folds)
    return m


def bow(a: Big, x: float, y: float) -> None:
    """턱밑에서 묶은 매듭"""
    a.grid(x - 5, y - 2, [
        "..kk...kk..",
        ".kaak.kabk.",
        "kabbkakbbck",
        ".kbbkbkbck.",
        "..kkakkkk..",
        "..kbk.kbk..",
        ".kbck..kck.",
        "..kk....k..",
    ], {"k": INK, "a": WRAP[3], "b": WRAP[2], "c": WRAP[1]})


def mold(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        spikes(a, [((14, 20 + b), (12, 14 + b)), ((19, 18 + b), (20, 11 + b)), ((26, 19 + b), (28, 13 + b))])
        bundle(a, [(12, 21 + b), (20, 16.6 + b), (31, 18 + b), (39, 26 + b), (44, 37), (45, 43), (34, 44), (20, 44), (14, 32)],
               [[(38, 27), (34, 34), (35, 43)], [(32, 21), (30, 28)], [(42, 35), (40, 42)]])
        tuft(a, [(26, 39, 5), (9, 39, 5.4), (17, 40, 5.4), (8.4, 32 + b, 5.6), (24, 32 + b, 6), (20, 26 + b, 6.4), (12, 26 + b, 6.4), (16, 32 + b, 9)])
        # 이마를 덮은 보자기 끝
        m = a.puff(a.shape([(7, 25 + b), (12, 18.4 + b), (20, 16 + b), (28, 19 + b), (33, 27 + b), (31, 37), (28, 32 + b), (24, 24 + b), (17, 21.6 + b), (11, 23 + b)]), WRAP, 5, sep=INK, full=True, bias=0.1)
        patchwork(a, m)
        face(a, 14.6, 30.6 + b, DOZE, MOLD_C)
        bow(a, 19, 38 + b)
    elif f == 2:
        # 기지개를 켜며 숨을 한껏 들이마신다
        spikes(a, [((16, 12), (13, 6)), ((22, 10), (23, 4)), ((28, 13), (31, 6))])
        bundle(a, [(20, 24), (30, 21), (37, 27), (43, 36), (45, 43), (34, 44), (20, 44), (15, 34)],
               [[(36, 29), (33, 36), (35, 43)], [(41, 36), (39, 42)]])
        tuft(a, [(7, 15, 3.6), (9.4, 20, 4), (37, 15, 3.8), (34, 20, 4.2), (12, 39, 6), (26, 39, 6), (12, 31, 7), (28, 30, 7), (16, 20, 7.6), (27, 20, 7.6), (21, 16, 7.4), (20, 27, 10)])
        face(a, 19.6, 21.6, YAWN, MOLD_C)
        m = a.puff(a.shape([(11, 33), (18, 36), (26, 35), (33, 29), (37, 32), (33, 39), (24, 42), (14, 40)]), WRAP, 5, sep=INK, full=True, bias=0.1)
        patchwork(a, m)
        bow(a, 15, 37)
    elif f == 3:
        # 앞으로 쏟아지며 솜털을 불어 날린다
        spikes(a, [((27, 14), (28, 7)), ((21, 16), (18, 9)), ((33, 17), (37, 11))])
        bundle(a, [(30, 18), (37, 15), (44, 19), (42, 25), (45, 32), (44, 42), (33, 44), (26, 38), (25, 27)],
               [[(37, 18), (34, 27), (37, 42)], [(42, 27), (40, 36)]])
        tuft(a, [(20, 40, 5), (30, 39, 6), (31, 24, 7), (33, 32, 7), (19, 20, 6.4), (26, 19, 6.6), (16, 27, 7), (22, 34, 7.6), (24, 27, 10)])
        face(a, 19.6, 26.4, BLOW, MOLD_C)
        bow(a, 29, 36)
    else:
        # 납작 눌리고 보자기가 벗겨진다
        tuft(a, [(6.4, 41, 4), (42, 40.6, 4.4), (13, 38, 6), (36, 37.4, 6.4), (20, 35, 7), (30, 34.6, 7.4), (24, 39, 6.4)])
        spikes(a, [((12, 33), (7, 29)), ((38, 32), (43, 28))])
        face(a, 23, 37, FLAT, MOLD_C)
    settle(a)
    if f == 3:
        def fluff(b: Big) -> None:
            for x, y, r in ((9, 24, 3), (4, 31, 3.4), (4, 18, 2.4), (10, 34, 2.3), (9, 13, 1.8)):
                b.ell(x, y, r, r, FUZZ[1:], sep=BLUE[2], full=True, bias=0.1)
        over(a, fluff)
        a.cv.dots([(1, 24), (13, 20), (1, 38), (12, 39), (5, 10)], BLUE[4])
    elif f == 4:
        def loose(b: Big) -> None:
            bundle(b, [(9, 21), (13, 12), (22, 6), (32, 6.6), (39, 13), (41, 23), (35, 19), (30, 23), (24, 18), (17, 22), (14, 18)], r=6,
                   folds=[[(20, 8), (17, 20)], [(27, 7), (29, 21)], [(34, 10), (38, 19)]])
            for x, y, r in ((6, 17, 2.3), (9, 24, 1.6), (44, 24, 1.8)):
                b.ell(x, y, r, r, FUZZ[1:], sep=BLUE[2], full=True, bias=0.1)
        over(a, loose)
    return a


# ---------------------------------------------------------------- 노루궁뎅이버섯
MANE = [IV[1], IV[2], IV[3], WHITE]
COAT = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
HAND = [SKIN[1], SKIN[2], SKIN[3]]
CLAY = [LACQ[0], LACQ[1], LACQ[3], LACQ[4]]
SAGE_C = {"k": INK, "w": WHITE, "s": SKIN[2], "S": SKIN[3], "d": SKIN[1], "n": ROSE[2], "N": ROSE[1], "r": ROSE[2], "m": RED[0], "i": IV[2], "I": IV[1]}
KIND = [
    "...SSSSSSSS...",
    ".wwwSSSSwwwww.",
    "wwwwwSSwwwwwww",
    "wIkkISSIkkkIww",
    "w.SSnnnSSSS.ww",
    "wrrSnnNSSrr..w",
    "...wwwwwwww..w",
    "..wwwwwwwwww..",
    ".ww...ww..ww..",
]
FOCUS = [
    "...SSSSSSSS...",
    "wwwSSSSSSwwww.",
    ".wwwwSSwwwwww.",
    "wwkkwSSwkkwww.",
    "..kkSnnnkkS.ww",
    ".rrSnnNSSrr..w",
    "...wwkkwwww..w",
    "..wwkmmkwwww..",
    ".ww..kk...ww..",
]
SHOUT = [
    "ww.SSSSSS..www",
    ".wwwSSSSwwwww.",
    "..wwwSSwwww...",
    "..kkwSSwkkw...",
    ".SkkSnnnkkSS..",
    ".rrSnnNSSrr...",
    ".wwwwwwwwwww..",
    "ww.kkkkkk.www.",
    "...kmmmmk.....",
    "....kttk......",
    ".....kk.......",
]
SCALD = [
    "ww..........ww",
    ".wwSSSSSSSww..",
    "..SSSSSSSSS...",
    ".kkSkSSSkSkk..",
    ".SSkSnnnSkSS..",
    ".kkSnnNnnSkk..",
    ".wwwwwwwwwww..",
    "ww.kkkkkkk.ww.",
    "...kmtttmk....",
    "....kkkkk.....",
]


def strands(a: Big, rows: Sequence[tuple[float, float, float, int, float, float]], sway: float = 0) -> None:
    """고드름처럼 늘어진 수염. 아랫줄부터 (왼쪽, 오른쪽, 뿌리 높이, 가닥 수, 길이, 굵기)"""
    for j, (x0, x1, y, n, ln, w) in enumerate(rows):
        order = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))
        mid = (x0 + x1) / 2
        for i in order:
            x = x0 + (x1 - x0) * i / max(1, n - 1)
            k = ln * (1 - 0.2 * ((i * 3 + j) % 3) / 2)
            dx = (x - mid) * 0.14 + sway * k / 20
            a.limb([(x, y), (x + dx * 0.4, y + k * 0.55), (x + dx, y + k)], [w, w * 0.95, 0.6], MANE, sep=IV[0], full=True, bias=0.02)


def tanggeon(a: Big, x: float, y: float, rot: float = 0) -> None:
    """앞이 낮고 뒤가 높은 말총 탕건"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    H = [HAIR[0], HAIR[0], HAIR[1]]
    m = a.shape([(x - 6, y), (x - 5, y - 5), (x, y - 5), (x, y - 8), (x + 7, y - 8), (x + 8, y)], False)
    # 기울이면 모서리에 한 점짜리 뿔이 솟는다
    for _ in range(2):
        q = np.pad(m, 1).astype(int)
        m &= (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) > 1
    a.puff(m, H, 4, sep=INK, full=True, bias=0.05)
    a.line([(x + 1, y - 2), (x + 1, y - 7), (x + 6, y - 7)], HAIR[2])
    a.line([(x - 4, y - 2), (x - 4, y - 4), (x - 1, y - 4)], HAIR[2])
    a.limb([(x - 6.4, y), (x + 8.2, y)], [1.1, 1.1], [HAIR[0], HAIR[2]], sep=INK, full=True)
    a.ang, a.piv, a.off = keep


def pot(a: Big, x: float, y: float, rot: float = 0, lid: bool = True) -> None:
    """한지를 덮어 묶은 약탕관. 손잡이가 옆으로 났다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    a.limb([(x + 5, y - 1), (x + 9.4, y - 3)], [1.5, 1.7], CLAY, sep=INK, full=True)
    a.limb([(x - 5, y - 1), (x - 7.6, y - 3.4)], [1.4, 1], CLAY, sep=INK, full=True)
    a.ell(x, y, 6.4, 5.4, CLAY, sep=INK, full=True, bias=0.04)
    if lid:
        a.ell(x, y - 4.6, 5.2, 2, [PAPER[1], PAPER[2], PAPER[3]], sep=INK, full=True)
        a.line([(x - 5, y - 2.6), (x, y - 2), (x + 5, y - 2.6)], RED[2])
    else:
        a.ell(x, y - 4.6, 6, 2.6, CLAY[2:], sep=INK, full=True)
        a.ell(x, y - 5, 4.6, 1.5, [INK])
    a.ang, a.piv, a.off = keep


def helmet(a: Big, x: float, y: float, rot: float) -> None:
    """거꾸로 뒤집어쓴 약탕관. 바닥이 위로 오고 아가리 테가 이마를 두른다"""
    a.pose(rot, (x, y))
    a.limb([(x + 6, y + 1), (x + 12, y - 1.6)], [1.7, 2], CLAY, sep=INK, full=True)
    a.limb([(x - 5.6, y + 5), (x + 5.6, y + 5)], [2.2, 2.2], CLAY[1:], sep=INK, full=True)
    a.ell(x, y - 0.6, 9, 6.6, CLAY, sep=INK, full=True, bias=0.06)
    a.limb([(x - 3.6, y - 7), (x + 3.6, y - 7)], [0.9, 0.9], CLAY[1:], sep=INK, full=True)
    # 묶은 끈이 풀려 한지가 너덜거린다
    a.poly([(x - 7, y + 3), (x - 12, y + 4), (x - 13, y + 9), (x - 9, y + 7.6)], PAPER[3], sep=INK, full=True)
    a.line([(x - 7, y + 3), (x - 1, y + 4.4), (x + 7, y + 3)], RED[2])
    a.pose()


def paper_fan(a: Big, x: float, y: float, deg: float, r: float = 7) -> None:
    """둥근 부채. (x, y)는 손, deg는 부채가 향하는 쪽"""
    c = polar((x, y), deg, r + 4)
    a.limb([polar((x, y), deg + 180, 2), polar((x, y), deg, r)], [0.9, 0.9], DIRT[1:4], sep=INK, full=True)
    m = a.ell(*c, r, r * 0.9, [PAPER[1], PAPER[2], PAPER[3]], rot=-deg, sep=INK, full=True, bias=0.1)
    root = polar((x, y), deg, 3)
    for t in (-26, 0, 26):
        a.line([root, polar(root, deg + t, r * 2.2)], PAPER[0], m)
    # 태극 대신 버섯 도장
    q = a.ip(*polar(c, deg, 0.6))
    a.cv.grid(q[0] - 2, q[1] - 2, [".rr.", "rrrr", ".RR."], {"r": RED[2], "R": RED[1]})


def coat_arm(a: Big, sh: Pt, el: Pt, hd: Pt, far: bool = False) -> None:
    a.limb([el, hd], [1.6, 1.7], HAND[:2] if far else HAND, sep=INK, full=True)
    a.ell(*hd, 2.3, 2.2, HAND[:2] if far else HAND, sep=INK, full=True, bias=0.1)
    a.limb([sh, el], [2.8, 3.4], COAT[:3] if far else COAT, sep=INK, full=True)


def sage_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, hat: bool = True) -> None:
    a.ell(x, y, 10.4, 9.4, MANE, sep=INK, full=True, bias=0.3)
    for i, (dx, dy) in enumerate(((9, -2), (10, 2), (-9.6, 0), (8, -6), (-8, -4.6))):
        a.limb([(x + dx * 0.8, y + dy), (x + dx * 1.06, y + dy + 3), (x + dx * 1.12, y + dy + 7)], [2, 1.7, 0.6], MANE, sep=IV[0], full=True)
    a.ell(x - 2.4, y + 0.4, 7, 6, [SKIN[1], SKIN[2], SKIN[3]], sep=IV[1], full=True, bias=0.3)
    face(a, x - 2, y + 1, rows, SAGE_C)
    if hat:
        tanggeon(a, x - 0.4, y - 7.4, rot)


def hericium(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        coat_arm(a, (18, 28 + b), (14, 31 + b), (15.4, 33 + b), True)
        strands(a, [(17, 39, 33, 8, 11, 2.6), (17, 38, 28 + b, 7, 12, 2.8), (18, 37, 23 + b, 6, 13, 3)])
        strands(a, [(18, 30, 24 + b, 5, 19 - b, 2.8)])
        pot(a, 9, 33 + b)
        sage_head(a, 26, 20 + b, KIND)
        coat_arm(a, (35, 28 + b), (39, 32 + b), (40, 28 + b * 2))
        paper_fan(a, 40, 28 + b * 2, 84 + b * 8, 5.4)
        # 약탕관 손잡이와 부채 자루를 쥔 손
        for hx, hy in ((19, 30 + b), (40, 29.4 + b * 2)):
            a.ell(hx, hy, 2.4, 2.1, HAND, sep=INK, full=True, bias=0.1)
    elif f == 2:
        # 쪼그리고 앉아 화로를 부친다
        strands(a, [(23, 41.6, 35, 8, 9, 2.6), (23, 40.6, 31, 7, 11, 2.8), (24, 39.6, 27, 6, 12, 3)], 1)
        strands(a, [(24, 35, 29, 5, 14, 2.6)])
        sage_head(a, 31.4, 20.6, FOCUS, 6)
        # 화로
        a.limb([(4.6, 43.4), (6, 41)], [1.3, 1.4], ROCK[1:4], sep=INK, full=True)
        a.limb([(15.4, 43.4), (14, 41)], [1.3, 1.4], ROCK[1:4], sep=INK, full=True)
        a.puff(a.shape([(3, 34), (17, 34), (15.4, 41.4), (4.6, 41.4)], False), ROCK[1:5], 5, sep=INK, full=True)
        a.ell(10, 37.6, 3.6, 2, [FIRE[1], FIRE[2], FIRE[3]], sep=INK, full=True)
        for x, h in ((5, 4), (10, 5.4), (15, 4)):
            a.limb([(x, 34), (x - 1, 34 - h)], [1.8, 0.6], [FIRE[1], FIRE[2], FIRE[3]], sep=INK, full=True)
        pot(a, 10, 26)
        coat_arm(a, (39, 32), (34, 37), (28, 37))
        paper_fan(a, 28, 37, 168, 4.6)
    elif f == 3:
        # 몸을 던져 뜨거운 약을 끼얹는다
        coat_arm(a, (35, 25), (39.6, 20), (39.4, 15), True)
        paper_fan(a, 39.4, 15, 80, 4.4)
        strands(a, [(22, 39, 33, 7, 10, 2.6), (20, 37, 28, 7, 13, 2.8), (19, 34, 24, 6, 14, 3)], 6)
        strands(a, [(18, 30, 25, 5, 16, 2.8)], 9)
        sage_head(a, 27, 19, SHOUT, -8)
        pot(a, 13.4, 24, -76, False)
        coat_arm(a, (32, 30), (25, 32), (18.4, 28.6))
    else:
        # 약탕관을 머리에 뒤집어쓴다
        coat_arm(a, (17, 28), (12, 25), (9, 19), True)
        strands(a, [(14, 38, 34, 8, 10, 2.6), (15, 37, 29, 7, 12, 2.8), (17, 35, 25, 6, 13, 3)], -2)
        strands(a, [(17, 29, 25, 5, 17, 2.8)], -2)
        sage_head(a, 25, 22, SCALD, 0, False)
        # 남은 약이 이마 옆으로 흘러내린다
        a.limb([(17.4, 15), (15.6, 18), (15.4, 21), (15.4, 24)], [1.6, 1.5, 1.2, 2], FOX, sep=INK, full=True)
        a.limb([(32, 15), (33, 17), (33.4, 20)], [1.6, 1.2, 1.8], FOX, sep=INK, full=True)
        helmet(a, 25.6, 9.4, 9)
        coat_arm(a, (34, 28), (40, 26), (43, 20))
    settle(a)

    def extra(b: Big) -> None:
        if f in (0, 1):
            cloudlet(b, [(8 - f, 22 - f, 1.8), (11 + f, 16 - f, 2.4), (7 - f, 9 - f, 3)], [STEEL[3], STEEL[4], WHITE])
        elif f == 2:
            cloudlet(b, [(8, 16, 2.4), (13, 11, 2.8), (6, 7, 3.2), (14, 3.8, 2.4)], [STEEL[3], STEEL[4], WHITE])
        elif f == 3:
            # 부챗살로 갈라져 쏟아진다
            m = b.shape([(9, 24), (5, 22.6), (1.6, 28), (1.4, 36), (4, 33), (4.6, 41), (7.6, 35), (9.4, 43), (10.6, 35), (13, 38.6), (12.4, 32), (10, 28)])
            b.puff(m, [FOX[0], FOX[1], FOX[2], FOX[3]], 4, bias=0.05)
            b.line([(6, 24), (4, 27), (3, 32)], GLOW, m)
            for x, y, r in ((2.4, 41, 1.5), (7, 41.6, 1.3), (15, 42.4, 1.6)):
                b.ell(x, y, r, r * 1.2, FOX[1:])
            cloudlet(b, [(4, 17, 2.4), (9, 12, 2.8), (4, 7, 2.6)], [STEEL[3], STEEL[4], WHITE])
        else:
            cloudlet(b, [(12, 5, 2.4), (39, 6, 2.6)], [STEEL[3], STEEL[4], WHITE])

    over(a, extra)
    return a


MOBS: dict[str, Callable[[int], Big]] = {"puffball": puffball, "toadstool": toadstool, "mold": mold, "hericium": hericium}


# ================================================================ 영지 영감
KW, KH = 128, 112
SHELF = [LACQ[0], RED[0], RED[1], RED[2], RED[3], FOX[3], PAPER[3]]
ROBE = [WATER[0], WATER[1], WATER[2], WATER[3], WATER[4]]
ROBE_FAR = [WATER[0], WATER[1], WATER[2], WATER[3]]
FLESH = [SKIN[1], SKIN[2], SKIN[3], GLOW]
SNOW = [IV[1], IV[2], IV[3], WHITE]
MIST = [STEEL[2], STEEL[3], STEEL[4], WHITE]
WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[4]]


def shelf(a: Big, x: float, y: float, rx: float, ry: float, rot: float = 0, thick: float = 2, seed: float = 0, root: float = 0) -> None:
    """옻칠한 듯 윤이 나는 영지 한 층. 나이테가 뿌리에서 테두리로 밝아진다. root는 뿌리가 옆으로 치우친 정도"""
    keep = a.ang, a.piv, a.off
    x0, y0 = a.at(x, y)
    t = math.radians(rot) + a.ang
    dx, dy = a.xx - x0, a.yy - y0
    u = (dx * math.cos(t) + dy * math.sin(t)) / rx
    v = (-dx * math.sin(t) + dy * math.cos(t)) / ry
    th = np.arctan2(v, u)
    # 가장자리가 물결친다
    wave = 1 + 0.035 * np.sin(th * 7 + seed) + 0.025 * np.sin(th * 4 + seed * 2)
    k = np.hypot(u, v) / wave
    top = k <= 1
    under = np.zeros_like(top)
    for i in range(1, math.ceil(thick) + 1):
        under |= np.roll(top, i, 0)
    a._sep(under | top, INK, True)
    low = under & ~top
    a._put(low, np.where(u < 0, 2, np.where(u < 0.6, 1, 0)), [PAPER[0], PAPER[2], PAPER[3]])
    # 입술 같은 테 밑으로 주름살이 보여야 떡이 아니라 갓으로 읽힌다
    gill = low & ~np.roll(top, 1, 0)
    paint(a, gill, DIRT[1])
    paint(a, gill & (a.xx % 3 == 0), DIRT[3])
    # 나이테. 빛을 등진 쪽은 한 단계 어둡다
    fan = np.hypot((u - root) * 0.9, v + 0.5) / (1.32 + abs(root) * 0.5)
    q = 0.4 * k + 0.6 * fan
    # 두 줄은 테와 테 사이의 골이다
    idx = np.array([0, 1, 2, 1, 3, 2, 4])[np.digitize(q, [0.2, 0.36, 0.52, 0.575, 0.72, 0.765])]
    idx = np.where((k > 0.93) & (v > -0.5), 5, idx)
    idx = np.where((u * 0.7 + v * 0.35 > 0.42), idx - 1, idx)
    idx = np.where((u * 0.7 + v * 0.35 > 0.72) & (idx > 1), idx - 1, idx)
    a._put(top, a._tidy(top, np.clip(idx, 0, 5)), SHELF)
    # 옻칠의 윤기
    ln = math.radians(0)
    for r0, a0, a1, c, w in ((0.66, 188, 262, WHITE, 0.8 if rx > 14 else 0.6), (0.66, 274, 288, GLOW, 0.6)):
        pts = []
        for d in np.linspace(a0, a1, 7):
            g = math.radians(d) + ln
            cu, cv = math.cos(g) * r0 * rx, math.sin(g) * r0 * ry
            pts.append((x0 + cu * math.cos(t) - cv * math.sin(t), y0 + cu * math.sin(t) + cv * math.cos(t)))
        a.pose()
        a.limb(pts, [0.5, *[w] * 5, 0.5], [c], clip=top)
        a.ang, a.piv, a.off = keep


def shroom(a: Big, x: float, y: float, h: float, r: float, kind: int, look: str = "", lean: float = 0) -> None:
    """발밑에 돋는 작은 버섯. look을 주면 얼굴이 있다"""
    cap = ([RED[0], RED[1], RED[2], RED[3]], [DIRT[1], DIRT[2], DIRT[3], DIRT[5]], [BRASS[0], BRASS[1], BRASS[2], BRASS[3]], [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]])[kind]
    tx, ty = x + lean, y - h
    a.limb([(x, y), (x + lean * 0.4, y - h * 0.5), (tx, ty)], [r * 0.52, r * 0.42, r * 0.4], [IV[1], IV[2], IV[3]], sep=INK, full=True, clip=a.yy < GROUND)
    m = a.puff((np.hypot((a.xx - tx) / r, (a.yy - ty) / (r * 0.95)) <= 1) & (a.yy <= ty + 1), cap, r * 0.8, sep=INK, full=True, bias=0.05)
    if kind in (0, 3) and r > 3:
        for dx, dy in ((-0.45, -0.3), (0.2, -0.6), (0.5, -0.15)):
            paint(a, m & (np.hypot(a.xx - tx - dx * r, a.yy - ty - dy * r) < 0.9), WHITE)
    if look and h > 5:
        cx, cy = a.ip(x + lean * 0.5, y - h * 0.5)
        if look == "open":
            a.cv.dots([(cx - 2, cy), (cx + 1, cy)], INK).px(cx - 1, cy + 2, RED[2])
        else:
            a.cv.dots([(cx - 2, cy), (cx - 1, cy), (cx + 1, cy), (cx + 2, cy)], INK)


GAZE = {
    # 눈꺼풀이 반쯤 내려온 그윽한 눈
    "calm": ["kkkkkkk", "sssssss", "kkkkkkk", ".wkkkw.", "..kkw.."],
    "keen": ["kk.....", "kkkkk..", ".wkkkkk", ".wkkkw.", "..kkw.."],
    "joy": ["..kkk..", ".kk.kk.", "kk...kk", "k.....k"],
    "hurt": ["kk....", ".kkk..", "...kkk", ".kkk..", "kk...."],
}
EYE_C = {"k": INK, "w": WHITE, "s": SKIN[2]}


def brows(a: Big, x: float, y: float, sway: float, lift: float) -> None:
    """뺨을 지나 가슴까지 흐르는 흰 눈썹. lift는 치켜뜬 정도"""
    for sx, out, w in ((-6.4, -1, 2.2), (6, 1, 2.6)):
        pts = [(x + sx - out * 2.6, y - 5 - lift * 0.4), (x + sx + out * 3, y - 6.6 - lift), (x + sx + out * 9, y - 3.6 - lift * 1.3), (x + sx + out * 11.6 + sway * 0.4, y + 7 - lift * 1.6), (x + sx + out * 11 + sway, y + 19 - lift * 2.2)]
        m = a.limb(pts, [1.1, w * 0.85, w, w * 0.8, 0.5], SNOW, sep=INK, full=True, bias=0.12)
        a.line([(px, py + 0.8) for px, py in pts[1:]], IV[1], m)


def beard(a: Big, x: float, y: float, sway: float, ln: float) -> None:
    """허리까지 내려오는 흰 수염 가닥"""
    for dx, k, w in ((-10, 0.44, 2.6), (10, 0.46, 2.8), (-6.4, 0.72, 3.2), (7, 0.7, 3.2), (3.6, 0.9, 3.6), (-2.6, 0.94, 3.6), (0.6, 1.0, 4)):
        q = [(x + dx, y), (x + dx * 1.05 + sway * 0.3, y + ln * k * 0.5), (x + dx * 0.6 + sway, y + ln * k)]
        m = a.limb(q, [w, w * 1.05, 0.5], SNOW, sep=IV[0], full=True, bias=0.06)
        a.line([(q[0][0] + 0.6, q[0][1] + 3), (q[1][0] + 0.6, q[1][1]), (q[2][0], q[2][1] - 4)], IV[2], m)


def reishi_head(a: Big, x: float, y: float, mood: str, mouth: str = "", sway: float = 0, lift: float = 0, ln: float = 46, tiers: Sequence[tuple[float, float, float]] = ((0, 0, 0),) * 3) -> None:
    """(x, y)는 얼굴 가운데. tiers는 갓의 층마다 (옆으로 밀린 거리, 기운 각도, 튀어 오른 높이)"""
    a.ell(x, y, 13.6, 13, FLESH, sep=INK, full=True, bias=0.1)
    # 버섯 살결 같은 이마 주름
    a.line([(x - 6, y - 8), (x, y - 9), (x + 5, y - 8)], SKIN[2])
    for dx, r in ((-8.6, 2.6), (6, 3)):
        a.ell(x + dx, y + 4.6, r, r * 0.7, [ROSE[2]])
    beard(a, x - 1.6, y + 9, sway, ln)
    if mouth == "open":
        m = a.shape([(x - 7.6, y + 9), (x + 4, y + 9), (x + 3, y + 14), (x - 2, y + 17), (x - 6.6, y + 14)])
        a._sep(m, INK, True)
        paint(a, m, RED[0])
        a.ell(x - 2, y + 15, 3.4, 2, [ROSE[1], ROSE[2]], clip=m)
    elif mouth == "wail":
        m = a.ell(x - 2, y + 12.4, 5, 3.4, [RED[0]], sep=INK, full=True)
        paint(a, m & (a.yy < a.at(x, y + 10.6)[1]), WHITE)
    # 콧수염
    for out, w in ((-1, 2.4), (1, 2.8)):
        up = 3 if mouth else 0
        a.limb([(x - 3 + out * 1, y + 7.4), (x - 3 + out * 6, y + 9 - up * 0.6), (x - 3 + out * 11, y + 13 - up)], [1.8, w, 0.5], SNOW, sep=INK, full=True, bias=0.1)
    a.ell(x - 4, y + 4, 3.8, 3.2, [ROSE[0], ROSE[1], ROSE[2], GLOW], sep=SKIN[0], full=True, bias=0.05)
    for dx, flip in ((-9.6, False), (4.4, True)):
        rows = GAZE[mood]
        # 질끈 감은 눈은 코와 콧수염에 걸리지 않게 올린다
        face(a, x + dx, y - (2.4 if mood == "hurt" else 0.6), [r[::-1] for r in rows] if flip and mood in ("keen", "hurt") else rows, EYE_C)
    # 층층이 얹힌 갓. 아래층부터 쌓는다
    for (dx, rot, up), (ty, rx, ry, sd) in zip(tiers, ((-17, 28, 8, 0.4), (-25, 20, 7, 2.2), (-32.4, 12, 5.6, 4.1))):
        shelf(a, x + 1.6 + dx, y + ty - up, rx, ry, rot, 3, sd)
    dx, rot, up = tiers[2]
    # 꼭대기에 새로 돋은 어린 영지
    a.ell(x + 1.6 + dx + rot * 0.1, y - 37 - up, 4.2, 3.2, [RED[0], RED[1], RED[2], RED[3], FOX[3]], sep=INK, full=True, bias=0.08)
    # 질끈 감은 눈을 눈썹이 가리지 않게 바깥으로 비킨다
    brows(a, x - 1.6 - (1.6 if mood == "hurt" else 0), y, 0 if mood == "hurt" else sway, lift)


def cloud_staff(a: Big, foot: Pt, top: Pt) -> None:
    """옹이 진 나무 지팡이. 머리는 뭉게구름 모양이다"""
    (x0, y0), (x1, y1) = foot, top
    ux, uy = x1 - x0, y1 - y0
    n = math.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    nx, ny = -uy, ux
    m = a.limb([foot, (x0 + ux * n * 0.35 + nx * 1.4, y0 + uy * n * 0.35 + ny * 1.4), (x0 + ux * n * 0.7 - nx * 1.2, y0 + uy * n * 0.7 - ny * 1.2), top], [1.9, 2.2, 2.2, 2.4], WOOD, sep=INK, full=True)
    for k in (0.2, 0.52, 0.8):
        a.ell(x0 + ux * n * k + nx * 1.6, y0 + uy * n * k + ny * 1.6, 1.6, 1.6, WOOD, sep=WOOD[0], full=True)
    paint(a, m & ((np.floor(a.xx * nx + a.yy * ny) % 4) == 0) & ((np.floor(a.xx * ux + a.yy * uy) % 9) < 5), WOOD[1])

    def on(along_: float, side: float) -> Pt:
        return (x1 + ux * along_ + nx * side, y1 + uy * along_ + ny * side)

    clip = a.yy < GROUND
    # 구름 세 송이. 양옆은 고사리처럼 말렸다
    a.ell(*on(9.6, 0), 7.6, 7.6, MIST, sep=INK, full=True, clip=clip, bias=0.14)
    a.line([on(12.6, -3.6), on(14, 0), on(12.6, 3.6)], STEEL[2])
    for s in (-1, 1):
        cu, cv = 4, s * 7.4
        a.ell(*on(cu, cv), 5.8, 5.8, MIST, sep=INK, full=True, clip=clip, bias=0.14)
        turn = [on(cu + math.cos(g) * q, cv + s * math.sin(g) * q) for g, q in ((-1.9 + i * 0.62, 4.4 - i * 0.34) for i in range(12))]
        a.line(turn, BLUE[2], clip)
    a.limb([on(-1.4, -4), on(-0.6, 0), on(-1.4, 4)], [1.9] * 3, BRASS, sep=INK, full=True, clip=clip)
    a.ell(*on(-0.4, 0), 2.6, 2.6, RED[:4], sep=INK, full=True, clip=clip)


def palm(a: Big, x: float, y: float, deg: float, far: bool = False, grip: bool = False) -> None:
    """손. deg는 손가락이 향하는 쪽"""
    c = FLESH[:3] if far else FLESH
    if grip:
        a.ell(x, y, 4.6, 4.2, c, sep=INK, full=True, bias=0.1)
        for i in (-1.6, 1):
            p = polar((x, y), deg, i)
            a.line([polar(p, deg + 90, 0.4), polar(p, deg + 90, 3.4)], SKIN[1])
        return
    for t in (-44, -15, 14, 46):
        a.limb([polar((x, y), deg + t, 2), polar((x, y), deg + t, 7.4)], [1.6, 1.2], c, sep=INK, full=True)
    a.ell(x, y, 4.2, 4, c, sep=INK, full=True, bias=0.1)


def wide_sleeve(a: Big, sh: Pt, wr: Pt, drop: float, lean: float, far: bool = False) -> None:
    """옥색 도포의 넓은 소매. 손목 아래로 배래가 늘어진다"""
    ramp = ROBE_FAR if far else ROBE
    (sx, sy), (wx, wy) = sh, wr
    m = a.shape([(sx - 3, sy - 6), ((sx + wx) / 2, (sy + wy) / 2 - 7), (wx, wy - 5), (wx + lean * 0.3, wy + 4), (wx + lean, wy + drop), ((sx + wx) / 2 + lean * 0.7, (sy + wy) / 2 + drop * 0.86), (sx + 4, sy + 9)])
    a.puff(m, ramp, 9, sep=INK, full=True, bias=-0.02)
    for k in (0.3, 0.62):
        px, py = sx + (wx - sx) * k, sy + (wy - sy) * k
        a.fold([(px, py), (px + lean * 0.4, py + drop * 0.4), (wx + lean * 0.8, wy + drop * (0.55 + k * 0.4))], m, ramp, 1.2)
    # 소매 끝의 흰 동정과 금빛 줄
    a.limb([(wx, wy - 4.6), (wx + lean * 0.4, wy + drop * 0.45), (wx + lean, wy + drop - 1)], [1.7] * 3, [IV[1], IV[2], IV[3]], sep=INK, full=True)


def robe(a: Big, lean: float = 0, drop: float = 0, sway: float = 0, knot: bool = True) -> None:
    """붉은 띠를 맨 옥색 도포. lean은 어깨가 왼쪽으로 쏠린 거리, drop은 웅크린 깊이, sway는 자락이 날리는 거리.
    knot은 띠의 매듭. 소매에 거의 가려 붉은 얼룩으로만 남는 칸에서는 뺀다"""
    def on(*pts: Pt) -> list[Pt]:
        out = []
        for x, y in pts:
            k = (103 - y) / 51
            out.append((x - lean * k + sway * (1 - k) * (x > 70), y + drop * k))
        return out

    for x in (51, 79):
        # 코가 들린 태사혜
        m = a.puff(a.shape([(x + 7, 98), (x + 7, 107), (x + 3, 108), (x - 6, 108), (x - 11, 103.4), (x - 4, 101)]), [HAIR[0], HAIR[1], HAIR[2], HAIR[3]], 5, sep=INK, full=True, bias=0.1)
        paint(a, m & (a.yy >= 107), IV[2])
        a.line([(x - 9, 104), (x - 5, 103), (x - 2, 105)], BRASS[2], m)
    low = on((103, 98.6), (92, 102), (78, 101.4), (64, 103), (50, 101.6), (37, 99.4))
    pts = [*on((54, 52), (88, 52), (95, 70), (99, 88)), *low, *on((42, 86), (47, 68))]
    m = a.puff(a.shape(pts), ROBE, 13, sep=INK, full=True, bias=-0.04)
    for q, w in (([(84, 74), (89, 88), (93, 103)], 1.9), ([(77, 78), (80, 90), (82, 103)], 1.5), ([(50, 76), (47, 90), (44, 102)], 1.6), ([(58, 80), (56, 92), (56, 104)], 1.2)):
        a.fold(on(*q), m, ROBE, w)
    # 앞섶과 금실 밑단
    a.limb(on((67, 56), (69, 78), (69, 106)), [1.8, 1.8, 2], [IV[1], IV[2], IV[3]], sep=ROBE[0], full=True, clip=m)
    rim_ = m & ~np.roll(m, -2, 0)
    paint(a, rim_, BRASS[2])
    paint(a, rim_ & (a.xx > 74), BRASS[1])
    a.limb(on((44, 74), (60, 78), (78, 78), (97, 73)), [2.6] * 4, RED, sep=INK, full=True, clip=m)
    if not knot:
        return
    for q in (((81, 79), (83, 88), (81, 97)), ((81, 79), (88, 87), (89, 94))):
        a.limb(on(*q), [1.6, 2.2, 1.8], RED, sep=INK, full=True)
    a.ell(*on((81, 78))[0], 3.4, 3, RED, sep=INK, full=True)


def specks(a: Big, pts: Sequence[tuple[int, int]], big: Sequence[tuple[int, int]] = ()) -> None:
    """흩날리는 포자"""
    for x, y in big:
        a.cv.grid(x - 2, y - 2, [".kkk.", "kybbk", "kbbak", "kbaak", ".kkk."], {"k": INK, "y": FIRE[4], "b": BRASS[3], "a": BRASS[2]})
    a.cv.dots(pts, BRASS[3])


KING_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt")


def shoulders(a: Big, far: bool, dx: float = 0, dy: float = 0, slip: float = 0) -> None:
    """어깨에 층층이 돋은 영지. 뿌리는 목 쪽에 있다"""
    if far:
        shelf(a, 42 + dx, 66 + dy, 12, 5, -10 - slip * 0.6, 3, 1.3, 0.6)
        shelf(a, 46 + dx, 58 + dy, 15.6, 6.4, -7 - slip, 3, 3.3, 0.5)
    else:
        shelf(a, 98 + dx, 71 + dy, 13, 5.4, 11 + slip * 0.6, 3, 5.2, -0.6)
        shelf(a, 93 + dx, 62 + dy, 17.6, 7.2, 8 + slip, 3, 0.9, -0.5)


def reishi(f: int) -> Big:
    a = Big(KW, KH)
    if f in (0, 1):
        b = f
        # 지팡이를 짚고 수염을 쓰다듬는다
        shroom(a, 112, 107, 10, 6, 1, "shut")
        robe(a, 0, b, knot=False)
        wide_sleeve(a, (49, 64 + b), (28, 70 + b), 20, 7, True)
        shoulders(a, True, 0, b)
        cloud_staff(a, (22, 107), (21, 32))
        palm(a, 22, 68 + b, 90, True, True)
        reishi_head(a, 67, 50 + b, "calm", sway=b * 1.4, ln=42)
        wide_sleeve(a, (93, 68 + b), (78, 80 + b), 17, 8)
        palm(a, 73, 76 + b, 170, False, True)
        shoulders(a, False, 0, b)
        for q in ((34, 107, 8 + b * 0.6, 5, 0, "open"), (12, 107, 4.6, 3.6, 2), (104, 107, 5 + b * 0.6, 3.8, 3)):
            shroom(a, *q)
    elif f == 2:
        # 지팡이를 높이 들어 포자를 끌어모은다
        shroom(a, 116, 107, 9, 5.6, 1, "open", -2)
        robe(a, -5, 3)
        wide_sleeve(a, (54, 66), (30, 54), 26, 9, True)
        shoulders(a, True, 6, 3, -8)
        cloud_staff(a, (20, 82), (27, 27))
        palm(a, 24, 53, 100, True, True)
        reishi_head(a, 74, 54, "keen", sway=5, ln=36, tiers=((1, 5, 0), (2.4, 7, 0), (4, 9, 0)))
        shoulders(a, False, 2, 3, 6)
        wide_sleeve(a, (101, 74), (113, 58), 27, 3)
        palm(a, 114, 50, 74)
        for q in ((26, 107, 9, 5, 0, "open", 2), (14, 107, 5, 3.6, 2, "", 1), (40, 107, 4.4, 3.4, 3, "", 1)):
            shroom(a, *q)
    elif f == 3:
        # 온몸을 실어 구름 머리로 땅을 친다
        shroom(a, 116, 107, 10, 5.6, 1, "shut", 2)
        robe(a, 16, 5, 4, knot=False)
        wide_sleeve(a, (44, 72), (38, 82), 17, 8, True)
        shoulders(a, True, -7, 9, 8)
        reishi_head(a, 52, 60, "keen", "open", 12, 1, 34, ((-2, -7, 0), (-5, -9, 0), (-8, -11, 0)))
        cloud_staff(a, (92, 58), (25, 90))
        palm(a, 41, 82.4, 30, True, True)
        wide_sleeve(a, (84, 74), (68, 73), 25, 12)
        palm(a, 62, 72.4, 30, False, True)
        shoulders(a, False, -8, 8, -10)
        shroom(a, 104, 107, 5, 3.8, 3, "", 2)
    elif f == 4:
        # 갓을 털어 포자를 뿌리면 버섯이 쑥쑥 돋는다
        shroom(a, 118, 107, 13, 6.6, 0, "open", 1)
        robe(a, 0, 0)
        wide_sleeve(a, (49, 64), (29, 66), 24, 7, True)
        shoulders(a, True, 0, -1, 6)
        cloud_staff(a, (24, 107), (21, 32))
        palm(a, 23, 64, 90, True, True)
        reishi_head(a, 67, 49, "joy", "open", 2, 3, 42, ((0, 2, 0), (0, -3, 1), (0, 4, 2)))
        shoulders(a, False, -2, -1, -6)
        wide_sleeve(a, (100, 70), (113, 53), 28, 3)
        palm(a, 114, 45, 80)
        for q in ((37, 107, 17, 8, 1, "open", -1), (9, 107, 13, 6.6, 3, "open", 1), (52, 107, 9, 5.4, 0, "open", 0), (103, 107, 10, 5.4, 3, "open", 0), (87, 107, 6, 4, 2)):
            shroom(a, *q)
    else:
        # 갓이 층층이 어긋나고 눈썹이 솟구친다
        shroom(a, 114, 107, 10, 5.6, 1, "shut", 3)
        robe(a, -8, 2, -3)
        cloud_staff(a, (42, 106), (15, 42))
        wide_sleeve(a, (56, 66), (36, 62), 22, 8, True)
        palm(a, 31, 58, 150, True)
        shoulders(a, True, 8, 2, 14)
        reishi_head(a, 76, 55, "hurt", "wail", 8, 7, 36, ((1, 9, 0), (-5, -12, 2), (8, 20, 3)))
        shoulders(a, False, 7, 6, 10)
        wide_sleeve(a, (102, 72), (114, 57), 26, 3)
        palm(a, 115, 49, 62)
        for q in ((23, 107, 9, 5, 0, "shut", -3), (10, 107, 4, 3.4, 2, "", -2), (103, 107, 5, 3.8, 3, "", 3)):
            shroom(a, *q)
    return a


def aura(f: int, a: Big) -> None:
    """외곽선을 두른 뒤에 얹는 포자와 흙먼지"""
    if f == 2:
        specks(a, [(12, 6), (46, 9), (8, 36), (45, 30), (4, 50), (11, 58), (50, 18), (39, 40), (6, 24)], [(8, 14), (47, 24), (10, 46), (42, 5)])
        for q in ([(4, 30), (7, 27)], [(44, 14), (47, 12)], [(13, 41), (15, 38)]):
            a.cv.line(q, FIRE[4])
    elif f == 3:
        def dust(b: Big) -> None:
            for x, y, r in ((36, 103, 4.6), (44, 105, 4), (51, 106, 3), (29, 106, 3.6), (4.6, 105, 3.6), (57, 107, 2)):
                b.ell(x, y, r, r, [PAPER[0], PAPER[2], PAPER[3]], sep=PAPER[0], full=True, clip=b.yy < GROUND)
            for q in ((8, 84, 6, 4.6, 0, "", -2), (21, 74, 5, 4, 2, "", 1)):
                shroom(b, *q)
        over(a, dust)
        specks(a, [(14, 66), (3, 70), (30, 72), (4, 60), (12, 88), (33, 64)], [(13, 72), (28, 62), (4, 90)])
        # 구름 머리가 지나온 궤적. 빈 자리에만 긋는다
        clear = ~a._alpha()
        for r, t0, t1 in ((74, 128, 158), (68, 134, 156), (61, 138, 152)):
            arc = [polar((70, 92), t, r) for t in np.linspace(t0, t1, 9)]
            a.line(arc[:4], IV[1], clear)
            a.line(arc[3:], WHITE, clear)
    elif f == 4:
        over(a, lambda b: cloudlet(b, [(48, 9, 4), (42, 14, 3), (90, 8, 4.4), (97, 13, 3), (34, 45, 3), (99, 44, 3)], SPORE))
        specks(a, [(38, 6), (55, 3), (84, 3), (104, 7), (108, 20), (102, 28), (40, 24), (37, 36), (4, 60), (9, 74), (14, 84), (120, 40), (122, 66), (120, 76), (6, 46), (108, 36)], [(5, 68), (104, 20), (42, 34), (121, 34), (14, 54), (6, 84)])
    elif f == 5:
        over(a, lambda b: cloudlet(b, [(101, 28, 3.4), (107, 23, 4), (114, 27, 3), (48, 22, 3), (42, 18, 2.4)], SPORE))
        specks(a, [(112, 16), (104, 15), (120, 22), (38, 13), (44, 11), (6, 26), (28, 28)], [(118, 14), (34, 22)])


def boss() -> list[Big]:
    out = []
    for f in range(len(KING_COLS)):
        a = settle(reishi(f), GROUND)
        aura(f, a)
        out.append(a)
    return out


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """포자 주머니. 버섯을 수놓은 비단 주머니에서 포자가 샌다"""
    a = Big(24, 24)
    # 매듭 고리
    a.cv.grid(9, 1, [".rrrr.", "r....r", "r....r", ".rrrr.", "..rr.."], {"r": RED[2]})
    # 조인 주둥이
    a.poly([(8, 5), (10, 7), (12, 5), (14, 7), (16, 5), (15, 10), (9, 10)], PURPLE[3])
    a.px([(10, 8), (12, 7), (14, 8)], PURPLE[1])
    m = a.ell(12, 15.4, 8, 6.4, [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]], sep=INK, full=True, bias=0.02)
    a.limb([(8.6, 9.6), (12, 10.2), (15.4, 9.6)], [0.9] * 3, [BRASS[2], BRASS[3]], sep=INK, full=True)
    # 양옆으로 늘어진 술
    for s in (-1, 1):
        x = 2 if s < 0 else 21
        a.cv.line([(12 + s * 4, 10), (x - s, 11), (x, 13)], RED[2])
        a.cv.px(x, 14, BRASS[3])
        a.cv.rect(x if s > 0 else x - 1, 15, 2, 5, RED[2]).rect(x + (1 if s > 0 else 0), 15, 1, 5, RED[1])
    a.cv.grid(8, 12, ["..rrr..", ".rwrrr.", "rrrrwrr", "RRRRRRR", "..iii..", "..iiI..", "..iii.."], {"r": RED[2], "R": RED[0], "w": WHITE, "i": IV[3], "I": IV[1]})
    paint(a, m & (np.hypot(a.xx - 7, a.yy - 11.6) < 1), WHITE)
    a.outline()
    a.cv.dots([(5, 4), (3, 7), (19, 5), (21, 8), (7, 1), (18, 1)], BRASS[3])
    return a.cv


# ---------------------------------------------------------------- 저장
def main() -> None:
    im = sheet([[draw(f).cv for f in range(5)] for draw in MOBS.values()], 48, 48)
    frames = boss()
    king = sheet([[a.cv for a in frames]], KW, KH)
    icon = charm().im
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        half = sheet([[a.cv for a in frames[:3]], [a.cv for a in frames[3:]]], KW, KH)
        for bg, c in (("grass", "#606c3c"), ("cave", "#30281f")):
            preview(im, out / f"mobs_{bg}.png", 6, c, (48, 48))
            preview(half, out / f"king_{bg}.png", 4, c, (KW, KH))
            for j, name in enumerate(MOBS):
                preview(im.crop((0, 48 * j, 240, 48 * j + 48)), out / f"{name}_{bg}.png", 8, c)
            preview(icon, out / f"charm_{bg}.png", 12, c)
    check_mobs("mobs_mushroom", im)
    check_king("boss_reishi", frames)
    for name, pic in (("boss_reishi", king), ("charm", icon)):
        assert not off_palette(pic), f"{name}: 팔레트 밖 색 {off_palette(pic)}"
    save(im, "mobs_mushroom.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    top = int(np.nonzero(np.array(frames[0].cv.im)[:, :, 3])[0].min())
    save(king, "boss_reishi.png", {
        "fw": KW, "fh": KH, "ox": 68, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(KING_COLS)}],
    })


if __name__ == "__main__":
    main()
