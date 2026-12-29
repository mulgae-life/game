"""줄달음 길. 쥐불통, 쥐포, 쌀가마, 쥐덫과 왕 먼저 뛰는 쥐.

실행: python3 tools/art/den_dashlane.py [--preview 폴더]
결과: public/assets/mobs_dashlane.png(48x48, 5칸 x 7줄), boss_dashrat.png(144x128, 6칸 x 3줄).
몹의 줄: 쥐불통, 쥐포, 쌀가마, 옆구리가 터진 쌀가마, 두 군데 터진 쌀가마, 쥐덫, 제 발을 문 쥐덫. 왼쪽을 본다.
왕의 줄: 내달릴 채비, 숨 고르기, 대자로 뻗음. charm()은 기운의 아이콘 24x24를 돌려준다.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from den_ballalley import grow
from den_trickfair import flow, tape
from den_yarnyard import blob, cord, drop, look, over, part, slab, star, streak
from mob_kit import WHITE, Pt, Ramp, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet
from tiger_clocktiger import Rig

P = PAL
IV, BRASS, RED, BLUE, ROSE, SKIN = P["ivory"], P["brass"], P["red"], P["blue"], P["rose"], P["skin"]
FOX, HAIR, ROCK, STEEL = P["fox"], P["hair"], P["rock"], P["steel"]
PAPER, DIRT, LACQ, FIRE = P["paper"], P["dirt"], P["lacquer"], P["fire"]

FW = FH = 48
FOOT = 45

LG = {
    "k": INK, "w": WHITE, "i": IV[2], "I": IV[3], "y": FIRE[4], "Y": FIRE[3], "o": FIRE[2], "O": FIRE[1], "p": ROSE[2], "P": ROSE[1],
    "r": RED[2], "d": RED[0], "l": PAPER[3], "s": STEEL[3], "S": STEEL[4], "b": BLUE[4], "g": SKIN[2],
}


def dust(a: Big, spots: Sequence[tuple[float, float, float]], ramp: Ramp = (PAPER[1], PAPER[3], IV[3])) -> None:
    """먼지나 재 뭉치 (x, y, 크기). 몸 뒤에 깔지 않고 빈 자리에 놓는다"""
    def draw(c: Rig) -> None:
        for x, y, r in spots:
            # 칸 밖과 땅 밑으로 나가지 않게 당긴다
            x, y = min(x, a.w - 3 - 1.55 * r), min(y, a.h - 4 - 0.95 * r)
            # 동그라미 하나면 알로 보이므로 셋을 뭉친다
            for u, v, k in ((0.9, 0.35, 0.62), (-0.9, 0.4, 0.6), (0, -0.1, 0.9)):
                c.ell(x + u * r, y + v * r, r * k, r * k * 0.9, ramp, bias=0.15)

    over(a, draw)


# ================================================================ 쥐불통
TIN = [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
CFACE = {
    # 구멍 셋이 얼굴이다. 구멍 속은 불빛이라 눈동자만 검다
    "glad": [
        ".kkkk...kkkk.", "kyyyyk.kyyyyk", "kkkyyk.kkkyyk", "kkkYYk.kkkYYk", "koYYok.koYYok", ".kkkk...kkkk.",
        ".............", ".kkkkkkkkkkk.", ".kyyyyyyyyyk.", "..kYYYYYYYk..", "...kkoookk...", ".....kkk.....",
    ],
    "laugh": [
        ".............", "..kkk...kkk..", ".kkykk.kkykk.", "kkyyykkkyyykk", "kk...kkkk..kk", ".............",
        ".kkkkkkkkkkk.", ".kyyyyyyyyyk.", ".kYYYYYYYYYk.", "..kYYYYYYYk..", "...kkoookk...", ".....kkk.....",
    ],
    "mad": [
        "kk.........kk", "kkkk.....kkkk", "kyykkk.kkkyyk", "kkkyyk.kkkyyk", "kkkYYk.kkkYYk", ".kkkk...kkkk.",
        ".............", ".kkkkkkkkkkk.", ".kykykykykyk.", ".kYYYYYYYYYk.", "..kkkkkkkkk..",
    ],
    "roar": [
        "kk.........kk", "kkkk.....kkkk", "kyykkk.kkkyyk", "kkkyyk.kkkyyk", ".kkkk...kkkk.",
        "..kkkkkkkkk..", ".kyyyyyyyyyk.", "kyyyyyyyyyyyk", "kYYYYYYYYYYYk", ".koYYYYYYYok.", "..kkkkkkkkk..",
    ],
    "ouch": [
        "kk.......kk..", ".kkk...kkk...", "..kkk.kkk....", ".kkk...kkk...", "kk.......kk..",
        ".............", "...kkkkk.....", "..kkOOOkk....", "..kOkkkOk....", "..kkkkkkk....",
    ],
}


def flame(a: Rig, x: float, y: float, h: float, w: float, lean: float = 0) -> None:
    """끝이 휘는 불꽃 하나. 바깥에서 안으로 갈수록 밝다"""
    for c, k in ((FIRE[1], 1.0), (FIRE[2], 0.8), (FIRE[3], 0.56), (FIRE[4], 0.32)):
        a.limb([(x, y - w * 0.2), (x + lean * 0.1, y - h * 0.42 * k), (x + lean * k, y - h * k)], [w * k, w * 0.8 * k, 0.4], [c])


def wire(a: Rig, pts: Sequence[Pt]) -> None:
    a.limb(pts, [0.8] * len(pts), [STEEL[2], STEEL[4]], sep=INK, full=True, bias=0.3)


def tin(a: Rig, mood: str, lit: bool = True) -> None:
    """깡통. (0, 0)이 한가운데. 옆구리가 움푹 찌그러졌다"""
    m = slab(a, [(-12, -8), (12, -8), (12.6, -4), (11, 0), (12.2, 5), (11.4, 9), (5, 10.8), (-5, 10.8), (-11, 9), (-11.8, 4), (-10.4, 0), (-12.6, -4)], TIN, 9, False, 0.02)
    # 둥근 옆면을 따라 도는 테
    for y, d in ((-4.6, -1), (-3.6, 1), (8.4, -1)):
        a.tone(a.wedge([(-13, y), (0, y + 2), (13, y)], 0.5, 0.5) & m, TIN, d)
    # 불에 그을린 밑동과 녹
    a.swap(m & a.shape([(4, 12), (13, 2), (14, 12)], False), TIN, [HAIR[0], HAIR[1], LACQ[1], LACQ[3], LACQ[4]])
    a.swap(m & a.shape([(-13, 5), (-8, 9), (-6, 12), (-13, 12)], False), TIN, [HAIR[0], HAIR[1], LACQ[1], LACQ[3], LACQ[4]])
    # 못으로 뚫은 잔구멍
    for x, y in ((-10, -2), (8.6, -2.6), (9, 3), (-9.6, 5.4), (6.6, 7), (-5, 7.6)):
        a.stamp(x, y, [(-1, 0), (0, -1), (1, -1), (2, 0), (2, 1), (-1, 1), (0, 2), (1, 2)], INK)
        a.stamp(x, y, [(0, 0), (1, 0), (0, 1), (1, 1)], FIRE[2] if lit else HAIR[1])
        if lit:
            a.stamp(x, y, [(0, 0)], FIRE[4])
    look(a, -1.6, 2.6, CFACE[mood], LG if lit else {**LG, "O": LACQ[2]})


def brim(a: Rig, hot: bool = True) -> None:
    """위로 벌어진 아가리"""
    a.ell(0, -8.4, 12.4, 3.4, [STEEL[2], STEEL[3], STEEL[4]], sep=INK, full=True)
    a.ell(0, -8.2, 10, 2, [FIRE[1] if hot else HAIR[0]])


def embercan(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        # 추처럼 좌우로 까딱인다
        s = 1 if f else -1
        a.push(s * 9, (0, 0), (23.6 - s * 1.4, 25))
        wire(a, [(-12, -7), (-12, -13), (-7, -18.6), (0, -20.6), (7, -18.6), (12, -13), (12, -7)])
        brim(a)
        flame(a, -5, -8, 7 + f * 2, 3.4, -s * 1.6)
        flame(a, 5, -8, 8 - f * 2, 3.4, -s * 1.6)
        flame(a, 0, -7.6, 10.4 + f, 4, -s * 2)
        tin(a, "laugh" if f else "glad")
        a.pop()
        a = finish(a, FOOT)
        for x, y in ((9, 9), (38, 5)) if not f else ((8, 5), (37, 10)):
            a.cv.dots([(x, y), (x, y - 1)], FIRE[3])
        if f:
            streak(a, [[(3, 24), (2, 28)], [(5, 33), (7, 35)]])
    elif f == 2:
        # 철사를 팽팽히 당겨 뒤로 젖혔다
        a.push(27, (0, 0), (24.6, 23.6))
        wire(a, [(-12, -7), (-4, -15), (3.4, -23.6)])
        wire(a, [(12, -7), (9, -15), (4.4, -23.6)])
        brim(a)
        flame(a, -4, -8, 7, 3.4, 3)
        flame(a, 4.6, -8, 9, 3.8, 4)
        tin(a, "mad")
        a.pop()
        a = finish(a, FOOT)
        streak(a, [[(8, 24), (7, 29), (9, 34)], [(3, 26), (3, 31)], [(13, 37), (16, 39)]])
    elif f == 3:
        # 불꼬리를 끌며 앞으로 휘돌아 나온다
        for c, k in ((FIRE[1], 1.0), (FIRE[2], 0.76), (FIRE[3], 0.5), (FIRE[4], 0.26)):
            a.limb([(17, 24), (28, 32), (37, 27), (41, 17), (39, 7)], [10 * k, 8 * k, 5.6 * k, 3.4 * k, 0.5], [c])
            a.limb([(30, 32), (38, 34), (44, 30)], [5 * k, 3 * k, 0.5], [c])
            a.limb([(36, 22), (42, 21), (45, 13)], [4 * k, 2.4 * k, 0.5], [c])
        a.push(-30, (0, 0), (15.6, 23))
        wire(a, [(-12, -7), (-3, -12), (8, -22.6)])
        wire(a, [(12, -7), (10, -14), (8.6, -22.6)])
        brim(a)
        tin(a, "roar")
        a.pop()
        a = finish(a, FOOT)
        streak(a, [[(1, 10), (3, 12)], [(6, 5), (7, 8)], [(2, 36), (4, 34)]], BRASS[3])
        for x, y in ((45, 6), (33, 8), (45, 37)):
            a.cv.dots([(x, y), (x, y + 1)], FIRE[3])
    else:
        # 뚜껑이 벌컥 열리고 재만 풀썩 난다
        a.push(-8, (0, 0), (24, 27))
        wire(a, [(-12, -6), (-17, -2), (-19, 4), (-16, 9)])
        wire(a, [(12, -7), (18, -8), (20, -2), (16, 2)])
        a.push(-58, (0, 0), (9.6, -9))
        lid = blob(a, 9.6, 0, 10, 6, [STEEL[1], STEEL[2], STEEL[3], STEEL[4]], bias=0.1)
        for k, d in ((0.78, -1), (0.62, 1), (0.4, -1)):
            x0, y0 = a.at(9.6, 0)
            q = np.hypot(((a.xx - x0) * math.cos(a.ang) + (a.yy - y0) * math.sin(a.ang)) / 10, (-(a.xx - x0) * math.sin(a.ang) + (a.yy - y0) * math.cos(a.ang)) / 6)
            a.tone(lid & (np.abs(q - k) < 0.07), STEEL, d)
        a.pop()
        brim(a, False)
        for x, y, r in ((-5, -11, 4), (3, -12, 4.4), (-1, -17, 4.8), (-9, -17, 3)):
            a.ell(x, y, r, r * 0.9, [IV[0], IV[1], IV[2]], bias=0.05, sep=HAIR[2], full=True)
        tin(a, "ouch", False)
        a.pop()
        a = finish(a, FOOT)
        for x, y in ((7, 14), (10, 9), (25, 3), (29, 7), (5, 20)):
            a.cv.dots([(x, y), (x + 1, y)], IV[1])
        star(a, 4, 9)
        star(a, 44, 27)
    return a


# ================================================================ 쥐포
JERK = [LACQ[2], LACQ[3], LACQ[4], SKIN[2]]
BACKSIDE = [LACQ[4], SKIN[2], FOX[3]]  # 말려 올라간 가장자리의 안쪽
CHAR = LACQ[0]
STRAW = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
PEYE = {
    "gape": ["..kkkkk..", ".kwwwwwk.", "kwwwwwwwk", "kwwkkwwwk", "kwwkkwwwk", "kwwwwwwwk", ".kwwwwwk.", "..kkkkk.."],
    "blink": ["..kkkkk..", ".klllllk.", "klllllllk", "kkllllllk", "klkkkkkkk", "klllllllk", ".klllllk.", "..kkkkk.."],
    "mad": ["kkk......", "kkkkkk...", "kwwwkkkkk", "kwkkwwwkk", "kwkkwwwwk", "kwwwwwwwk", ".kwwwwwk.", "..kkkkk.."],
    "ouch": ["..kkkkk..", ".klllllk.", "kkklllllk", "kllkkkllk", "kllllkklk", "kllkkkllk", "kkklllllk", ".klllllk.", "..kkkkk.."],
}


def hide(a: Rig, pts: Sequence[Pt], smooth: bool = False) -> np.ndarray:
    """얇은 포. 부풀리면 과자로 보이므로 가장자리만 살짝 꺾는다"""
    m = slab(a, pts, JERK, 4, smooth, 0.0)
    return m


def fibers(a: Rig, m: np.ndarray, p: Pt, q: Pt, n: int = 5, w: float = 7) -> None:
    """등뼈 자국과 거기서 양옆으로 빗겨 갈라진 살결"""
    a.tone(a.wedge([p, q], 0.5, 0.5) & m, JERK, -1)
    ln = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
    for i in range(n):
        t = (i + 0.6) / n * ln
        for s in (-1, 1):
            x, y = p[0] + ux * t - uy * s * 2, p[1] + uy * t + ux * s * 2
            a.tone(a.wedge([(x, y), (x - uy * s * w - ux * 3, y + ux * s * w - uy * 3)], 0.5, 0.5) & m, JERK, -1)


def grill(a: Rig, m: np.ndarray, x: float, y: float, deg: float = 0) -> None:
    """석쇠에 구운 자국 세 줄"""
    a.push(deg, (0, 0), (x, y))
    for k in (-4, 0, 4):
        a.fill(a.wedge([(k - 1.6, 3), (k + 1.6, -3)], 0.95, 0.95) & m, CHAR)
    a.pop()


def curl(a: Rig, pts: Sequence[Pt]) -> None:
    """말려 올라간 자락의 안쪽"""
    slab(a, pts, BACKSIDE, 3, False, 0.12)


def tailfin(a: Rig, x: float, y: float, deg: float, k: float = 1) -> None:
    """꼬리지느러미. deg는 벌어진 쪽"""
    a.push(deg, (0, 0), (x, y))
    m = slab(a, [(0, -2), (6 * k, -6 * k), (8.6 * k, -5 * k), (6.6 * k, 0), (8.6 * k, 5 * k), (6 * k, 6 * k), (0, 2)], JERK, 3, False, -0.1)
    for u in (-3, 0, 3):
        a.tone(a.wedge([(1.4, u * 0.3), (7 * k, u * k)], 0.5, 0.5) & m, JERK, -1)
    a.pop()


def rope(a: Rig, pts: Sequence[Pt], w: float = 1.7, ramp: Ramp = STRAW) -> None:
    cord(a, pts, w, ramp, 3, bias=0.15)


def tuft(a: Rig, x: float, y: float, degs: Sequence[float], ln: float = 4) -> None:
    """새끼줄 끝에서 풀린 짚"""
    for d in degs:
        a.limb([(x, y), polar((x, y), d, ln)], [0.9, 0.6], [PAPER[1], PAPER[3]], sep=INK, full=True)


def fishjerky(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f
        a.push(-4 + b * 7, (0, 0), (23, 44))
        # 꼬리로 선다
        tailfin(a, 0, -4.4, 90, 0.8)
        m = hide(a, [
            (1, -34), (5, -32), (8, -28.6), (11, -27.4), (15, -21 - b), (15.4, -18 - b), (11.6, -13), (8, -11), (4, -5.4), (-1, -4), (-5, -7), (-8, -11),
            (-12.4, -13.6), (-15.6, -18), (-15, -21), (-10, -26), (-7.6, -29.4), (-3, -32.4),
        ])
        fibers(a, m, (3.4, -33), (0.6, -5), 6, 9)
        grill(a, m, -1, -27.4, 8)
        # 말려 올라간 네 귀퉁이. 넓게 말면 포가 아니라 물고기로 보인다
        curl(a, [(9.6, -26.8 - b), (15.6, -20.6 - b), (15.8, -17 - b), (11, -13 - b), (11 - b * 1.6, -20)])
        curl(a, [(-3.6, -32.2), (1, -35 - b * 0.6), (5.6, -31.6), (0.6, -30 + b)])
        curl(a, [(-13.4, -13.4), (-7, -9.4), (-9, -13.6 - b)])
        # 꾹 다문 입
        look(a, -8.4, -13.8, [".gggg.", "gkkkkg", ".gggg."], LG)
        look(a, -5.4, -20, PEYE["blink" if b else "gape"], LG)
        rope(a, [(-7.6, -10.4), (-3, -7.8), (3, -7.8), (8.4, -11)], 1.9)
        rope(a, [(8, -10.4), (13, -6 - b * 3), (17, -7 - b * 5)], 1.6)
        tuft(a, 17, -7 - b * 5, (40, 0, -40), 3.4)
        a.pop()
    elif f == 2:
        # 제 몸을 두루마리처럼 돌돌 말았다. 옆에서 본 소용돌이로 그리면 달팽이로 보인다
        a.push(10, (0, 0), (25, 44))
        tailfin(a, 0, -4, 90, 0.86)
        m = a.board([(-8, -29), (9, -29), (9.6, -6), (4, -3), (-4, -3), (-8.6, -6)], JERK, 8, 0.04)
        for y in (-10, -15, -20, -25):
            a.tone(a.wedge([(-1, y - 1), (9, y)], 0.5, 0.5) & m, JERK, -1)
        for k in (-26, -21.6, -17.2):
            a.fill(a.wedge([(2, k + 2), (9, k)], 0.95, 0.95) & m, CHAR)
        # 겉자락의 들린 끝
        curl(a, [(8.6, -29), (12.6, -27), (12.8, -9), (9, -6)])
        # 위에서 보이는 말린 결
        blob(a, 0.8, -29.4, 9.4, 4.2, [SKIN[2], FOX[3]], bias=0.1)
        e = np.zeros((FH, FW), bool)
        for t in np.linspace(0, 1.55 * math.pi, 40):
            u, v = a.ip(0.8 + (6.4 - t * 0.5) * math.cos(t), -29.4 + (2.4 - t * 0.12) * math.sin(t))
            e[v, u] = True
        a.fill(e, LACQ[2])
        a.line([(-0.4, -29.4), (2, -29.4)], LACQ[2])
        look(a, -3.4, -19.6, PEYE["mad"], LG)
        look(a, -4, -13, [".gggg.", "gkkkkg", ".gggg."], LG)
        rope(a, [(-8.6, -9.4), (0, -6.8), (9.4, -9.4)], 1.9)
        tuft(a, -9.4, -9.4, (150, 190, 230), 3.6)
        a.pop()
    elif f == 3:
        # 말렸던 몸이 채찍처럼 펴지며 꼬리가 먼저 닿는다
        tailfin(a, 9, 32, 160, 1.2)
        m = hide(a, [(9, 29.6), (15, 27), (20, 20), (24, 12), (31, 6), (35, 6), (40, 9), (45, 16), (45.4, 20), (41, 27), (35, 31), (29, 31), (23, 30), (17, 32.6), (9, 34.6)])
        fibers(a, m, (38, 12), (13, 31), 7, 7)
        grill(a, m, 34.6, 10.4, 24)
        curl(a, [(40, 9), (45.6, 15.6), (46, 20.6), (41, 27), (41.6, 18)])
        curl(a, [(23.6, 12.6), (31, 5.6), (28.6, 13), (21.6, 18)])
        look(a, 32, 18.4, PEYE["mad"], LG)
        look(a, 30, 26.2, [".kkkk.", "kddddk", "kddtdk", ".kkkk."], {**LG, "t": ROSE[1]})
        rope(a, [(20, 19.4), (21.4, 25), (25, 31)], 1.8)
        rope(a, [(25, 30), (30, 37), (36, 38)], 1.6)
        tuft(a, 36, 38, (20, -10, -40), 3.6)
    else:
        # 허리가 접혀 머리가 앞으로 푹 꺾였다
        a.push(0, (0, 0), (27, 44))
        tailfin(a, 0, -4.4, 90, 0.8)
        m = hide(a, [(-9, -20), (0, -23), (12, -22), (15, -17), (9, -11), (4, -5.4), (-1, -4), (-5, -8), (-10, -14)])
        fibers(a, m, (3, -22), (1, -5), 4, 8)
        curl(a, [(11, -22), (15.6, -17), (11, -12), (10.6, -17.6)])
        rope(a, [(-7.6, -10.4), (-3, -7.8), (3, -7.8), (8.4, -11)], 1.9)
        rope(a, [(8, -10.4), (13, -9), (14, -4)], 1.6)
        tuft(a, 14, -4, (-60, -90, -120), 3)
        # 접힌 머리는 거꾸로 매달린다
        h = hide(a, [(-11, -23), (-4, -25.4), (6, -25), (8, -22), (3, -17), (0, -13), (-5, -7), (-11, -4), (-14, -6), (-17, -9), (-20, -15), (-17, -20)])
        fibers(a, h, (2, -23), (-11, -5), 4, 8)
        ridge = h & ~np.roll(h, 2, 0) & (a.xx > a.at(-12, 0)[0])
        a.fill(ridge, SKIN[2])
        grill(a, h, -9, -8.6, 214)
        look(a, -7, -15.6, PEYE["ouch"], LG)
        look(a, -13.4, -17.6, [".gggg.", "gkkkkg", ".gggg."], LG)
        curl(a, [(-15, -7), (-11, -3.4), (-6, -6.4), (-10.6, -8.4)])
        a.pop()
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(8, 15), (10, 17)], [(17, 11), (18, 14)], [(5, 24), (8, 25)], [(41, 17), (39, 19)]])
    elif f == 3:
        streak(a, [[(5, 14), (10, 9), (17, 5)], [(2, 19), (4, 16)]])
        streak(a, [[(1, 41), (3, 39)], [(8, 42), (8, 40)], [(14, 40), (13, 38)]], BRASS[3])
    elif f == 4:
        star(a, 10, 12)
        star(a, 41, 12)
        streak(a, [[(24, 13), (24, 16)], [(30, 12), (29, 15)]])
    return a


# ================================================================ 쌀가마
SACK = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
SACK_DARK = [DIRT[1], DIRT[2], PAPER[0], PAPER[1]]
HEMP = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
RICE = [IV[2], IV[3], WHITE]
SEYE = {
    # 짚을 벌린 틈으로 눈만 내다본다
    "peek": [".kkkkkkkkkkk.", "kkwwwkkkwwwkk", "kwwwwwkwwwwwk", "kwkkwwkwkkwwk", "kwkkwwkwkkwwk", "kwwwwwkwwwwwk", "kkwwwkkkwwwkk", ".kkkkkkkkkkk."],
    "shut": ["..kkk...kkk..", ".klllkkklllk.", "klllllklllllk", "klllllklllllk", "kkkkkkkkkkkkk", ".klllkkklllk.", "..kkk...kkk.."],
    "mad": ["kk.........kk", "kkkk.....kkkk", "kwwkkk.kkkwwk", "kkkwwk.kkkwwk", "kkkwwk.kkkwwk", "kwwwwk.kwwwwk", ".kkkk...kkkk."],
    # 구르는 칸은 얼굴이 이쪽을 크게 본다
    "charge": [
        "kk...............kk", "kkkkk.........kkkkk", ".kkkkkkk...kkkkkkk.", ".kwwkkkkk.kkkkkwwk.", ".kkkkwwwk.kkkkwwwk.", ".kkwkwwwk.kkwkwwwk.", ".kkkkwwwk.kkkkwwwk.",
        "..kwwwwk...kwwwwk..", "...kkkk.....kkkk...", "...................", "....kkkkkkkkkkk....", "....kwwkwwkwwkk....", "....kddddddddk.....", ".....kkkkkkkk......",
    ],
    "panic": ["..kkk...kkk..", ".kwwwkkkwwwk.", "kwwwwwkwwwwwk", "kwwkwwkwwkwwk", "kwwwwwkwwwwwk", "kwwwwwkwwwwwk", ".kwwwkkkwwwk.", "..kkk...kkk.."],
    "dread": ["..kkk...kkk..", ".kwwwkkkwwwk.", "kwwwwwkwwwwwk", "kwwwwwkwwwwwk", "kwkwwwkwkwwwk", ".kwwwkkkwwwk.", "..kkk...kkk.."],
    "ouch": ["kk.......kk.", "kkk.....kkk.", ".kkk...kkk..", "..kk...kk...", ".kkk...kkk..", "kkk.....kkk.", "kk.......kk."],
}


def sack_leg(a: Rig, x: float, y: float, tx: float, ty: float, far: bool = False) -> None:
    """(x, y)에서 나와 (tx, ty)에 닿는 짧은 다리. 짚신을 신었다"""
    part(a, [(x, y), ((x + tx) / 2 - 0.6, (y + ty) / 2), (tx, ty - 1.6)], [2.3, 2, 1.8], [DIRT[0], LACQ[1]] if far else [LACQ[1], LACQ[3], LACQ[4]])
    part(a, [(tx + 1.4, ty - 1), (tx - 2, ty - 1)], [1.7, 1.6], [DIRT[2], DIRT[3]] if far else STRAW[1:], 0.1)


def sack_end(a: Rig, x: float, y: float, rx: float, ry: float, mood: str, rot: float = 0, at: Pt = (0, 0)) -> None:
    """짚을 가운데로 꺾어 틀어막은 마개. 얼굴이 된다"""
    a.push(rot, (0, 0), (x, y))
    # 나이테처럼 동그라미를 두르면 통나무로 보인다. 테두리로 짚 끝이 삐져나오고 결이 가운데로 모인다
    for i in range(18):
        t = math.tau * (i + 0.5) / 18
        k = (1.03 if rx > 10 else 1.07) + 0.04 * (i * 7 % 3)
        a.limb([(rx * 0.9 * math.cos(t), ry * 0.9 * math.sin(t)), (rx * k * math.cos(t + 0.06), ry * k * math.sin(t + 0.06))], [0.9, 0.6], [SACK[1 + i % 3]])
    m = blob(a, 0, 0, rx, ry, SACK, bias=0.12)
    x0, y0 = a.at(0, 0)
    dx, dy = a.xx - x0, a.yy - y0
    c, s = math.cos(a.ang), math.sin(a.ang)
    u, v = (dx * c + dy * s) / rx, (-dx * s + dy * c) / ry
    r, t = np.hypot(u, v), np.arctan2(v, u)
    n = 16 if rx > 10 else 13
    k = (t / math.tau * n + r * 0.7) % 1.0
    a.tone(m & (k < 0.34) & (r > 0.3), SACK, -1)
    a.fill(m & (k > 0.6) & (k < 0.8) & (r > 0.62) & (r < 0.94) & (v < 0.5), BRASS[3])
    a.pop()
    look(a, x + at[0], y + at[1], SEYE[mood], LG)


def hoop(a: Rig, m: np.ndarray, x: float, y0: float, y1: float, bow: float, w: float = 1.9) -> np.ndarray:
    """가마를 조여 맨 새끼줄. 배의 굽이를 따라 왼쪽으로 휜다"""
    pts = [(x, y0), (x - bow, y0 * 0.7 + y1 * 0.3), (x - bow, y0 * 0.3 + y1 * 0.7), (x, y1)]
    g = a.limb(pts, [w] * 4, HEMP, sep=INK, full=True, clip=grow(m), bias=0.1)
    a.tone(g & (((a.yy * 1.0 + a.xx * 0.8) % 3.4) < 1.1), HEMP, -1)
    return g


def weave(a: Rig, m: np.ndarray, x0: float, x1: float, y0: float, y1: float) -> None:
    """길게 뉘어 엮은 짚. 가운데 볼록한 굽이를 따라 벌어진다"""
    rng = np.random.default_rng(7)
    lanes = 7
    for i in range(1, lanes):
        k = i / lanes
        x = x0
        while x < x1:
            ln = 3 + rng.random() * 4
            u = (x - x0) / (x1 - x0)
            y = y0 + (y1 - y0) * k
            bulge = (k - 0.5) * 3 * math.sin(math.pi * u)
            q = a.wedge([(x, y + bulge), (x + ln, y + bulge)], 0.5, 0.5) & m
            if i in (2, 4) and rng.random() < 0.55:
                a.fill(q, BRASS[3])
            else:
                a.tone(q, SACK, -1 if i % 3 else 1)
            x += ln + 1.6 + rng.random() * 2


def wisps(a: Rig, spots: Sequence[tuple[float, float, float, float]]) -> None:
    """삐져나온 지푸라기 (x, y, 각도, 길이)"""
    for x, y, d, ln in spots:
        a.limb([(x, y), polar((x, y), d, ln)], [0.7, 0.5], [PAPER[2]])


def tear(a: Rig, x: float, y: float) -> None:
    """옆구리에 터진 구멍. 속의 흰 쌀이 비친다"""
    for d in (140, 50):
        a.limb([(x, y), polar((x, y), d, 5)], [1, 0.6], [PAPER[2], PAPER[3]], sep=DIRT[1], full=True)
    # 구멍이 온통 검으면 쌀 줄기와 합쳐져 두건 쓴 유령으로 보인다. 위쪽만 그늘지고 쌀이 그득하다
    a.ell(x, y, 3.6, 3.2, [HAIR[0]])
    a.ell(x, y + 0.8, 3, 2.4, RICE, bias=0.2)


def pour(a: Big, x: float, y: float, foot: float, heap: float, sway: float = 0) -> None:
    """구멍에서 쏟아지는 쌀 줄기와 바닥에 쌓인 더미. heap은 더미의 반 폭"""
    def draw(c: Rig) -> None:
        # 구멍에서 가늘게 나와 더미로 퍼진다. 굵기가 고르면 기둥으로 보인다
        h = heap * 0.62
        c.puff(c.shape([
            (x - 1.1, y + 0.6), (x + 1.1, y + 0.6), (x + 1.2 + sway, (y + foot - h) / 2), (x + 1.4 + sway, foot - h + 0.4), (x + heap * 0.62, foot - h * 0.55), (x + heap, foot),
            (x - heap, foot), (x - heap * 0.62, foot - h * 0.55), (x - 1.6 + sway, foot - h + 0.4), (x - 1.2 + sway, (y + foot - h) / 2),
        ], False), RICE, 4, bias=0.15)

    over(a, draw)
    # 알알이 떨어지는 쌀
    h = heap * 0.62
    for i, (u, v) in enumerate(((-0.6, 0.2), (0.1, 0.6), (0.5, 0.3), (-0.2, 0.15), (-0.3, 0.75), (0.7, 0.1))):
        a.cv.px(int(x + u * heap), int(foot - v * h), IV[1] if i % 2 else IV[2])
    n = int(foot - h - y)
    for j in range(1, n, 3):
        a.cv.px(int(x - 0.4 + sway * min(1, j / n) - (j % 2)), int(y + j + 1), IV[1])


def sack(a: Rig, k: float, sag: float, mood: str, holes: int = 0, snap: bool = False, face_y: float = 0) -> list[Pt]:
    """누운 쌀가마. (0, 0)은 배 밑의 가운데. k는 배부른 정도, sag는 등이 꺼진 깊이. 구멍 자리를 돌려준다"""
    h = 26 * k
    m = a.shape([
        (-12, -h * 0.97), (-6, -h - 0.6 + sag * 0.15), (3, -h - 1 + sag), (11, -h - 0.4 + sag * 0.9), (18, -h * 0.94 + sag * 0.3), (21, -h * 0.5), (18, -h * 0.05), (4, 0.6), (-6, 0.4), (-12, -h * 0.04),
    ])
    a.puff(m, SACK, 11, sep=INK, full=True, bias=0.02)
    weave(a, m, -8, 21, -h + sag * 0.7, 0)
    # 오른쪽 끝을 틀어막은 짚
    a.tone(m & (a.xx > a.at(18.6, 0)[0]), SACK, -1)
    for i, x in enumerate((-3.4, 6, 15)):
        if snap and i == 1:
            continue
        top = -h + (sag * (0.6, 1, 0.55)[i])
        hoop(a, m, x + 1, top - 1, 0.6, 3)
    # 구멍은 땅에서 떨어져 있어야 줄기가 가늘게 떨어지는 것이 보인다
    spots = [(1.6, (-h + sag * 0.8) * 0.64), (11, (-h + sag * 0.85) * 0.6)][:holes]
    for p in spots:
        tear(a, *p)
    sack_end(a, -11.6, -h * 0.5, 7.4, h * 0.5, mood, 0, (0.4, -1 + face_y))
    return [a.at(*p) for p in spots]


def ricesack_any(f: int, holes: int) -> Big:
    a = Rig(FW, FH)
    k = (1, 0.92, 0.86)[holes]
    sag = (0, 1.6, 8)[holes]
    calm = ("peek", "peek", "panic")[holes]
    spots: list[Pt] = []
    if f in (0, 1):
        b = f
        # 숨을 내쉬면 다리가 벌어지고 배가 처진다
        y = 40 + b * 1.4
        sack_leg(a, 18, 38, 20 + b, 44, True)
        sack_leg(a, 34, 38, 38 + b, 44, True)
        a.push(0, (0, 0), (24, y))
        wisps(a, [(-9, -26 * k + b, 130, 4), (6, -27 * k + sag, 70, 4 + b), (19, -22 * k, 30, 4)])
        spots = sack(a, k * (0.96 if b else 1), sag, "shut" if b and holes < 2 else ("dread" if b else calm), holes, face_y=b)
        a.pop()
        sack_leg(a, 13, 40, 11 - b, 44)
        sack_leg(a, 29, 40, 28 - b, 44)
    elif f == 2:
        # 네 다리를 모으고 바짝 움츠려 뒤로 물러앉는다
        sack_leg(a, 25, 39, 24, 44, True)
        sack_leg(a, 35, 39, 39, 44, True)
        a.push(9, (0, 0), (24, 41))
        wisps(a, [(-9, -26 * k, 130, 4), (6, -27 * k + sag, 70, 4), (19, -22 * k, 30, 4)])
        spots = sack(a, k * 0.95, sag, "mad", holes)
        a.pop()
        sack_leg(a, 19, 38, 17, 44)
        sack_leg(a, 31, 40, 31, 44)
    elif f == 3:
        # 옆으로 데굴 굴러 온다. 마개가 이쪽을 보고 다리가 바큇살처럼 돈다
        r = 15.4 * k + 0.6
        cx, cy = 20.6, 44 - r - 2.4
        for d, far in ((100, True), (10, True), (190, False), (280, False)):
            p, q = polar((cx, cy), d, r - 2), polar((cx, cy), d + 9, r + 4)
            part(a, [p, q], [2.2, 1.8], [LACQ[1], LACQ[2]] if far else [LACQ[1], LACQ[3], LACQ[4]])
            part(a, [q, polar(q, d + 96, 3)], [1.8, 1.6], [DIRT[2], DIRT[3]] if far else STRAW[1:])
        side = a.shape([polar((cx + 13, cy - 4), t, r * 0.94) for t in range(-110, 71, 20)] + [polar((cx, cy), t, r) for t in range(70, -111, -20)], False)
        a.puff(side, SACK, 9, sep=INK, full=True, bias=-0.05)
        for i in (3.4, 9.4):
            g = a.limb([(cx + i + (r - 0.6) * math.cos(t), cy - i * 0.3 - (r - 0.6) * math.sin(t)) for t in np.linspace(-1.3, 1.3, 7)], [1.5] * 7, HEMP, sep=INK, full=True, clip=grow(side))
            a.tone(g & ((a.yy + a.xx) % 3 < 1), HEMP, -1)
        sack_end(a, cx, cy, r, r, "charge", 40, (-1.4, -0.4))
        for p in [(cx + 8, cy + 9), (cx + 15, cy - 1)][:holes]:
            tear(a, *p)
            spots.append(p)
    else:
        sack_leg(a, 19, 38, 23, 44, True)
        sack_leg(a, 35, 37, 42, 41, True)
        a.push(6, (0, 0), (23.4, 40.6))
        # 가운데 새끼줄이 튕겨 뱃살이 불룩 터져 나온다
        spots = sack(a, k, sag * 0.7, "ouch", holes, True)
        a.pop()
        sack_leg(a, 13, 39, 7, 42)
        sack_leg(a, 29, 41, 31, 44)
        y = 13 + sag * 0.7
        rope(a, [(30, y + 3), (27, y - 3), (31, y - 8), (37, y - 7), (38, y - 3)], 1.7, HEMP)
        tuft(a, 38, y - 3, (-50, -90, -130), 3.4)
    plug(a, 3)
    a = finish(a, FOOT)
    heap = (0, 7, 7.6)[holes]
    if f < 3 or f == 4:
        for i, (x, y) in enumerate(spots):
            pour(a, x, y, 44, heap - i * 1.4, -0.6 if f == 1 else 0.4)
    elif f == 3 and holes:
        # 구르며 흩뿌린 쌀알
        for x, y in [(37, 43), (42, 40), (40, 36), (45, 35), (33, 42)][: 1 + 2 * holes]:
            if not a._alpha()[y - 1 : y + 2, x - 1 : x + 2].any():
                a.cv.grid(x - 1, y - 1, [".kk.", "kwIk", ".kk."], LG)
    if holes == 2 and f in (0, 1):
        drop(a, 2, 12 + f * 3)
    if f == 0:
        pass
    elif f == 1:
        streak(a, [[(1, 31), (2, 34)]] if holes == 2 else [[(1, 27), (2, 31)], [(1, 35), (3, 38)]])
    elif f == 2:
        streak(a, [[(6, 13), (9, 15)], [(3, 20), (6, 21)], [(45, 26), (46, 29)]])
    elif f == 3:
        streak(a, [[(3, 14), (7, 8), (13, 5)], [(1, 20), (2, 17)]])
        streak(a, [[(1, 41), (3, 39)], [(40, 43), (46, 43)]], BRASS[3])
    else:
        star(a, 13, 6)
        star(a, 44, 20)
    return a


def ricesack(f: int) -> Big:
    return ricesack_any(f, 0)


def ricesack1(f: int) -> Big:
    return ricesack_any(f, 1)


def ricesack2(f: int) -> Big:
    return ricesack_any(f, 2)


# ================================================================ 쥐덫
WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
WOOD_TOP = [DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
IRON = [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
BEAN = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
TEYE = {
    # 위의 두 줄은 용수철 눈썹이다. 눈이 작으면 눈썹과 한 덩이로 뭉친다
    "keen": ["kSksSkk.kSksSkk", "SksSkSk.SksSkSk", ".kkkkk...kkkkk.", "kwwwwwk.kwwwwwk", "kwkkwwk.kwkkwwk", "kwkkwwk.kwkkwwk", "kwwwwwk.kwwwwwk", ".kkkkk...kkkkk."],
    "shut": ["kSksSkk.kSksSkk", "SksSkSk.SksSkSk", ".kkkkk...kkkkk.", "klllllk.klllllk", "klllllk.klllllk", "kkkkkkk.kkkkkkk", "klllllk.klllllk", ".kkkkk...kkkkk."],
    "mad": ["kSkk.......kkSk", "SksSkk...kkSksS", ".kkSksk.kskSkk.", "kwkkkSk.kSkkkwk", "kwkkwkk.kkkkwwk", "kwkkwwk.kwkkwwk", "kwwwwwk.kwwwwwk", ".kkkkk...kkkkk."],
    "teary": ["...kkSk.kSkk...", ".kSkskS.SkskSk.", "kSkkkk...kkkkSk", "kwwwwwk.kwwwwwk", "kwwkwwk.kwwkwwk", "kwwwwwk.kwwwwwk", "kbbbbbk.kbbbbbk", ".kkkkk...kkkkk."],
    "squint": ["...kkSk.kSkk...", ".kSkskS.SkskSk.", "kSkkkk...kkkkSk", "kkllllk.kllllkk", "klkkllk.kllkklk", "klllkkk.kkklllk", "klkkllk.kllkklk", "kkllllk.kllllkk", ".kkkkk...kkkkk."],
}


def jaw(a: Rig, w: float, h: float, y: float, n: int = 5, ln: float = 4.4, r: float = 1.6, lean: float = 0) -> None:
    """쇠 톱니 턱 한 짝. (0, y)를 가운데로 h만큼 솟은 반고리. h가 음수면 앞으로 눕는다. 이빨은 안쪽을 본다"""
    s = 1 if h > 0 else -1
    pts = [(w * math.cos(t) + lean * math.sin(t), y - h * math.sin(t)) for t in np.linspace(0, math.pi, 11)]
    for i in range(n):
        t = math.pi * (i + 0.8) / (n + 0.6)
        x0, y0 = w * math.cos(t) + lean * math.sin(t), y - h * math.sin(t)
        # 이빨 끝이 모두 한 점을 보면 톱니가 아니라 별로 보인다. 아래쪽으로 세운다
        tx, ty = x0 * 0.86 + (-x0 * ln / 40), y0 + s * ln * (0.55 + 0.45 * math.sin(t))
        ex, ey = 2.0 * math.sin(t) + 0.6, 2.0 * math.cos(t)
        a.board([(x0 - ex, y0 - ey * s), (x0 + ex, y0 + ey * s), (tx, ty)], [STEEL[2], STEEL[3], STEEL[4]], 2, 0.2)
    a.limb(pts, [r] * 11, IRON, sep=INK, full=True, bias=0.12)


def plank(a: Rig, w: float = 16.6, warp: float = 0) -> None:
    """발밑 널. 윗면과 앞면이 보인다. (0, 0)이 앞면 아래 가운데"""
    top = a.board([(-w + 2.4, -8.6), (w - 1.4, -8.6 - warp), (w + 0.6, -4 - warp), (-w, -4)], WOOD_TOP, 3, 0.1)
    for y, x0, x1 in ((-7, -10, -2), (-5.6, -14, -6), (-6.6, 4, 12), (-5, 7, 14)):
        a.tone(a.wedge([(x0, y), (x1, y)], 0.5, 0.5) & top, WOOD_TOP, -1)
    front = a.board([(-w, -4), (w + 0.6, -4 - warp), (w + 0.6, 0.4 - warp), (-w, 0.4)], WOOD, 2, 0)
    a.tone(a.wedge([(-w + 3, -1.6), (-w + 12, -1.6)], 0.5, 0.5) & front, WOOD, -1)
    a.tone(a.wedge([(w - 10, -2), (w - 3, -2)], 0.5, 0.5) & front, WOOD, -1)
    for x in (-w + 1.6, w - 1.6):
        a.px([(x, -2)], STEEL[4])


def trap_leg(a: Rig, x: float, y: float, tx: float, ty: float, toe: float = 180) -> None:
    part(a, [(x, y), ((x + tx) / 2, (y + ty) / 2), (tx, ty - 1.4)], [1.7, 1.6, 1.6], WOOD[1:])
    p = (tx, ty - 1)
    part(a, [polar(p, toe + 180, 0.8), polar(p, toe, 3)], [1.9, 1.8], [LACQ[2], LACQ[4], FOX[2]], 0.1)


def coil(a: Rig, p: Pt, q: Pt, n: int, w: float) -> None:
    """용수철. 앞으로 도는 줄만 밝다"""
    ln = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
    ux, uy = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
    for front in (False, True):
        for i in range(n):
            u0, u1 = ((i, i + 0.6) if front else (i + 0.6, i + 1.0))
            k = 1 if front else -1
            u0, u1 = u0 / n * ln, u1 / n * ln
            a.limb(
                [(p[0] + ux * u0 - uy * w * k, p[1] + uy * u0 + ux * w * k), (p[0] + ux * u1 + uy * w * k, p[1] + uy * u1 - ux * w * k)],
                [0.8, 0.8], [STEEL[3], STEEL[4]] if front else [STEEL[1]], sep=INK, full=True,
            )


def bait(a: Rig, pts: Sequence[Pt], w: float = 3.6) -> None:
    """혀처럼 늘어뜨린 노란 콩메주"""
    m = part(a, pts, [w * 0.7, w, w], BEAN, 0.05)
    for x, y in pts[1:]:
        a.stamp(x - 1, y - 1, [(0, 0), (2, 1), (0, 2)], BRASS[1])
    a.line([pts[0], pts[1]], BRASS[1], m)


def trap_eyes(a: Rig, x: float, y: float, mood: str) -> None:
    """턱 위에 얹힌 두 눈과 용수철 눈썹"""
    look(a, x, y - 1, TEYE[mood], LG)


def mousetrap(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f
        trap_leg(a, 17, 39, 15 - b, 44)
        trap_leg(a, 31, 39, 31 + b, 44)
        a.push(0, (0, 0), (24, 39 + b))
        plank(a)
        coil(a, (-14, -7), (-9, -7), 3, 1.8)
        coil(a, (10, -7), (15, -7), 3, 1.8)
        jaw(a, 14.4, 17 - b * 2.4, -7.4, 5, 5, lean=1)
        bait(a, [(0, -9), (-1, -4), (-1.6, 0.6 + b * 2.4)])
        jaw(a, 14.8, -4, -7, 5, 3.6)
        bait(a, [(-0.6, -4), (-1.2, -1), (-1.6, 0.6 + b * 2.4)])
        trap_eyes(a, 1, -24.6 + b * 2.4, "shut" if b else "keen")
        a.pop()
    elif f == 2:
        # 턱을 뒤로 한껏 젖혀 벌린다
        trap_leg(a, 18, 39, 13, 44)
        trap_leg(a, 32, 39, 35, 44)
        a.push(7, (0, 0), (25, 40))
        plank(a)
        coil(a, (-15, -7), (-9, -7), 3, 2)
        coil(a, (10, -7), (16, -7), 3, 2)
        jaw(a, 15.6, 21, -7.4, 6, 5.6, lean=4)
        bait(a, [(0, -9), (-2, -5), (-3, -1)])
        jaw(a, 16.4, -6, -6.4, 6, 4)
        trap_eyes(a, 4, -28.6, "mad")
        a.pop()
    elif f == 3:
        # 튀어 올라 덥석 문다
        trap_leg(a, 28, 34, 35, 41, 230)
        trap_leg(a, 36, 28, 44, 33, 240)
        a.push(-24, (0, 0), (25, 33))
        plank(a)
        coil(a, (-15, -7), (-9, -7), 3, 2)
        coil(a, (10, -7), (16, -7), 3, 2)
        jaw(a, 15, 17, -7.4, 6, 5.4, lean=-7)
        bait(a, [(0, -9), (-3, -6), (-8, -3)])
        jaw(a, 16, -5, -6.6, 6, 4.4)
        trap_eyes(a, -4, -25, "mad")
        a.pop()
    else:
        # 용수철이 튕겨 나와 턱이 기우뚱 빠졌다
        trap_leg(a, 17, 39, 12, 43, 150)
        trap_leg(a, 31, 39, 33, 44)
        a.push(6, (0, 0), (24, 39.6))
        plank(a)
        coil(a, (11, -8), (18, -25), 6, 2.4)
        coil(a, (-15, -7), (-9, -7), 3, 1.8)
        a.push(-22, (-14, -7.4), (0, 0))
        jaw(a, 14, 13, -7.4, 5, 5)
        trap_eyes(a, -1, -20.6, "squint")
        a.pop()
        bait(a, [(2, -8), (4, -4), (6, 1)])
        jaw(a, 14.8, -4, -7, 5, 3.6)
        a.pop()
    plug(a, 1)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(3, 14), (6, 16)], [(9, 6), (11, 9)], [(43, 8), (40, 10)]])
    elif f == 3:
        streak(a, [[(1, 14), (3, 17)], [(1, 40), (4, 38)], [(9, 43), (10, 41)]], BRASS[3])
        streak(a, [[(24, 42), (29, 44)], [(38, 43), (43, 44)], [(40, 12), (44, 16)]])
    elif f == 4:
        star(a, 7, 9)
        star(a, 34, 7)
    return a


def mousetrap1(f: int) -> Big:
    """턱이 닫힌 채 제 발을 물었다"""
    a = Rig(FW, FH)

    def shut_body(rot: float, at: Pt, mood: str, toe: float = 0, gap: float = 0) -> None:
        a.push(rot, (0, 0), at)
        plank(a, 15)
        coil(a, (10, -7), (16, -7), 3, 2)
        a.poly([(-13, -13), (0, -12 - gap), (10, -11), (14, -8), (13, -5), (-13, -5)], INK)
        # 앞으로 뻗은 발이 이빨 사이에 물려 벌겋게 부었다. 발가락이 턱 밖으로 비어져 나온다
        for i, (u, v) in enumerate(((-19, -14.6), (-20.4, -11.4), (-20, -8.2))):
            blob(a, u, v + toe * (1 - i * 0.4), 1.9, 1.7, [RED[2], RED[3], SKIN[2]], bias=0.2)
        part(a, [(-3, -7.6), (-9, -9), (-15.6, -9.4 + toe * 0.4)], [2.2, 3.2, 4.8], [RED[1], RED[2], RED[3], SKIN[2]], 0.08)
        for x in (-13.4, -9, -4.6, 0, 4.6, 9, 13):
            # 위아래 이빨이 맞물렸다
            y = -11.4 + abs(x) * 0.16 - (x < -6) * 2.4
            a.board([(x - 2, y - 1.4), (x + 2, y - 1.4), (x, y + 3.6)], [STEEL[2], STEEL[3], STEEL[4]], 2, 0.2)
        a.limb([(14.8, -8), (10, -11.4), (0, -12.6 - gap), (-9, -14.4), (-13.6, -13)], [1.6, 1.7, 1.8, 1.8, 1.6], IRON, sep=INK, full=True, bias=0.12)
        jaw(a, 15, -2.4, -6.4, 6, 3.4)
        trap_eyes(a, 2.4, -18.4 - gap, mood)
        a.pop()

    if f in (0, 1):
        b = f
        trap_leg(a, 32, 39, 31, 44)
        shut_body(3 - b * 6, (26, 39 - b), "squint" if b else "teary", b * 1.6)
    elif f == 2:
        trap_leg(a, 32, 40, 32, 44)
        shut_body(12, (26, 40), "squint", -1, 1.6)
    elif f == 3:
        # 물린 채로 깡충 뛰어 널로 들이받는다
        trap_leg(a, 34, 30, 41, 38, 250)
        shut_body(-16, (24, 34), "mad", 1)
    else:
        trap_leg(a, 34, 37, 43, 35, 60)
        shut_body(14, (25, 41), "squint", 2, 2)
    plug(a, 1)
    a = finish(a, FOOT)
    if f == 0:
        drop(a, 16, 20)
        drop(a, 34, 21)
    elif f == 1:
        drop(a, 13, 17)
        drop(a, 37, 24)
        streak(a, [[(2, 30), (4, 32)], [(3, 41), (5, 39)]], BRASS[3])
    elif f == 2:
        drop(a, 11, 12)
        streak(a, [[(3, 22), (5, 25)], [(8, 18), (9, 21)], [(43, 26), (45, 24)]])
    elif f == 3:
        streak(a, [[(24, 42), (30, 43)], [(35, 42), (40, 43)]])
        streak(a, [[(1, 20), (3, 23)], [(1, 41), (4, 39)]], BRASS[3])
    else:
        star(a, 8, 15)
        star(a, 45, 13)
        star(a, 24, 9)
    return a


MOBS = {
    "embercan": embercan, "fishjerky": fishjerky, "ricesack": ricesack, "ricesack+1": ricesack1, "ricesack+2": ricesack2,
    "mousetrap": mousetrap, "mousetrap+1": mousetrap1,
}
HANG = {"embercan": 16}


# ================================================================ 왕: 먼저 뛰는 쥐
KW, KH, KFOOT = 144, 128, 125
OX = 74
COLS = [
    ["idle", "breathe", "ready", "strike", "cast", "hurt"],
    ["idle", "breathe", "ready", "strike", "cast", "hurt"],
    ["idle", "breathe", "hurt"],
]
FUR = [ROCK[0], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
FUR_FAR = [ROCK[0], ROCK[1], ROCK[2], ROCK[3]]
MILK = [IV[0], IV[1], IV[2], IV[3], WHITE]
PINK = [ROSE[0], ROSE[1], ROSE[2], SKIN[3]]
PINK_FAR = [ROSE[0], ROSE[0], ROSE[1], ROSE[2]]
SHORTS = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
SHORTS_FAR = [BLUE[0], BLUE[0], BLUE[1], BLUE[2]]
SANDAL = [DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
SANDAL_FAR = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]

BAND = [RED[1], RED[2], RED[2]]

KG = {"k": INK, "w": WHITE, "l": SKIN[3], "g": SKIN[2], "f": ROCK[2], "i": IV[2]}
# (먼 눈, 가까운 눈). 감은 눈은 밝은 눈꺼풀을 깔고 긋는다
KEYES = {
    "keen": (
        ["..kkkk.", ".kwwwwk", "kwwwwwk", "kwwwwwk", "kkkkwwk", "kwkkwwk", "kkkkwwk", "kkkkwwk", "kwwwwwk", ".kwwwwk", "..kkkk."],
        ["...kkkkk...", ".kkwwwwwkk.", ".kwwwwwwwk.", "kwwwwwwwwwk", "kwkkkkwwwwk", "kkkwkkkwwwk", "kkkkkkkwwwk", "kkkkkkkwwwk", "kwkkkkwwwwk", ".kwwwwwwwk.", ".kkwwwwwkk.", "...kkkkk..."],
    ),
    "mad": (
        [".......", "kk.....", "kkkk...", "kwwkkkk", "kkkkwwk", "kwkkwwk", "kkkkwwk", "kkkkwwk", "kwwwwwk", ".kwwwwk", "..kkkk."],
        ["...........", ".........kk", "......kkkkk", "..kkkkkwwwk", "kkkkkkwwwwk", "kkkwkkkwwwk", "kkkkkkkwwwk", "kkkkkkkwwwk", "kwkkkkwwwwk", ".kwwwwwwwk.", ".kkwwwwwkk.", "...kkkkk..."],
    ),
    "tired": (
        [".......", ".......", "..kkkk.", ".kllllk", "klllllk", "kkkkkkk", "kkkkwwk", "kkkkwwk", "kwwwwwk", ".kkkkk."],
        ["...........", "...........", "...kkkkk...", ".kklllllkk.", "klllllllllk", "klllllllllk", "kkkkkkkkkkk", "kwkkkkwwwwk", "kwkkkkwwwwk", ".kwwwwwwwk.", "..kkkkkkk.."],
    ),
    "shut": (
        [".......", ".......", "..kkkk.", ".kllllk", "klllllk", "klllllk", "kklllkk", "klkkklk", ".kllllk", "..kkkk."],
        ["...........", "...........", "...kkkkk...", ".kklllllkk.", "klllllllllk", "klllllllllk", "kklllllllkk", "klkkkkkkklk", "kllklklkllk", ".kklllllkk.", "...kkkkk..."],
    ),
    "ouch": (
        [".......", ".kkkkk.", "klllllk", "kkklllk", "klkkklk", "kllkkkk", "klkkklk", "kkklllk", "klllllk", ".kkkkk."],
        ["...........", "..kkkkkkk..", ".klllllllk.", "klllllllkkk", "klllllkkklk", "kllkkkklllk", "kllkkkklllk", "klllllkkklk", "klllllllkkk", ".klllllllk.", "..kkkkkkk.."],
    ),
}


@dataclass(frozen=True)
class Dash:
    """왕의 자세. 모두 칸의 좌표다. 발은 (복사뼈의 x, 발끝의 기울기[, 복사뼈의 y])이고 y가 없으면 땅을 딛는다"""

    chest: Pt
    hip: Pt
    head: Pt
    nod: float
    near_arm: tuple[Pt, Pt]
    far_arm: tuple[Pt, Pt]
    hands: tuple[str, str]
    near_leg: tuple[Pt, tuple[float, ...]]
    far_leg: tuple[Pt, tuple[float, ...]]
    tail: tuple[Pt, ...]
    ear: float = 34  # 귀가 가리키는 쪽
    eyes: str = "keen"
    mouth: str = "shut"
    band: tuple[Pt, Pt] = ((24, -6), (22, 4))  # 머리띠 두 가닥의 끝
    wheel: bool = False
    swell: float = 0
    slack: float = 0  # 가슴에서 등이 굽은 정도
    tag: float = 0  # 헝겊 패를 엉덩이 쪽으로 민 거리
    lick: float = 1  # 빼문 혀의 길이


def graft(a: Rig, m: np.ndarray, was: np.ndarray, body: np.ndarray, root: Pt, reach: float) -> None:
    """팔다리가 몸에서 나오는 자리의 먹선을 지워 이어 붙인다"""
    x, y = a.at(*root)
    ring = grow(m) & ~m & body & (np.hypot(a.xx - x, a.yy - y) < reach)
    px = np.array(a.cv.im)
    px[ring] = was[ring]
    a.cv.im = Image.fromarray(px, "RGBA")
    a.cv.paste(Cv(a.w, a.h), 0, 0)


def hairs(a: Rig, m: np.ndarray, pts: Sequence[Pt], w: float, ramp: Ramp, seed: int, n: int) -> None:
    """덩어리의 길이를 따라 눕는 짧은 털"""
    rng = np.random.default_rng(seed)
    s = spline([a.at(*p) for p in pts], 24)
    g = np.gradient(s, axis=0)
    g /= np.maximum(np.hypot(g[:, 0], g[:, 1]), 1e-6)[:, None]
    deep = m & np.roll(m, 2, 0) & np.roll(m, -2, 0) & np.roll(m, 2, 1) & np.roll(m, -2, 1)
    keep = a.stack, a.ang
    a.stack, a.ang = [], 0.0
    for _ in range(n):
        i = int(rng.integers(2, len(s) - 2))
        k = (rng.random() * 2 - 1) * w
        x, y = s[i][0] - g[i][1] * k, s[i][1] + g[i][0] * k
        ln = 3 + rng.random() * 3
        a.tone(a.wedge([(x, y), (x + g[i][0] * ln, y + g[i][1] * ln)], 0.6, 0.5) & deep, ramp, -1 if rng.random() < 0.6 else 1)
    a.stack, a.ang = keep


SOLE = ((-15, 6), (-14.6, 2.6), (-11, 1.4), (-7.6, 4), (1, 4.6), (4, 1.6), (7.6, 1), (9, 5), (7.6, 9.4), (-12, 9.4))


def ankle_y(rot: float) -> float:
    """발끝을 rot만큼 기울여 땅을 디딜 때 복사뼈의 높이"""
    t = math.radians(rot)
    return KFOOT - 1 - max(x * math.sin(t) + y * math.cos(t) for x, y in SOLE)


def straw_shoe(a: Rig, far: bool = False) -> None:
    """짚신. (0, 0)이 복사뼈"""
    ramp = SANDAL_FAR if far else SANDAL
    m = slab(a, SOLE, ramp, 5, False, 0.06)
    # 가로로 촘촘히 감은 짚
    for i, x in enumerate(range(-13, 9, 3)):
        a.tone(a.wedge([(x, 10), (x + 1.4, 3)], 0.5, 0.5) & m, ramp, -1)
    a.tone(a.wedge([(-13, 7.4), (8, 7.4)], 0.5, 0.5) & m, ramp, -1)


def foot(a: Rig, x: float, y: float, rot: float, far: bool = False, bare: bool = False) -> None:
    """발. (x, y)가 복사뼈이고 rot이 음수면 발끝을 디디고 뒤꿈치를 든다"""
    a.push(rot, (0, 0), (x, y))
    skin = PINK_FAR if far else PINK
    if bare:
        for i in range(4):
            blob(a, -13.6 - (i % 2) * 0.8 + i * 0.6, 7.4 - i * 2.8, 2.5, 2, skin, bias=0.1)
        part(a, [(1, 1), (-4, 4), (-9, 4)], [4.6, 5, 5.2], skin, 0.04)
    else:
        part(a, [(1, 0), (-5, 3.6), (-9, 5)], [4.2, 4.4, 3.4], skin, 0.04)
        straw_shoe(a, far)
        # 발등을 가로지르는 짚 총
        for p, q in (((-9.6, 2.4), (-2, -2.6)), ((-6.6, 4.6), (1, 0.4))):
            a.limb([p, q], [0.9, 0.9], [DIRT[2]] if far else [PAPER[3]], sep=DIRT[0], full=True)
    a.pop()


def ankle_cord(a: Rig, x: float, y: float, deg: float, far: bool = False, fly: float = 0) -> None:
    """발목에 맨 붉은 끈"""
    a.push(deg, (0, 0), (x, y))
    c = RED[:3] if far else RED[1:]
    if not far:
        for u, v in ((9, -3 - fly), (8, 2 - fly)):
            part(a, [(3, 0), (u * 0.7, v * 0.5 - 0.6), (u, v)], [1.2, 1.2, 0.9], c)
    a.limb([(-4, 0), (0, 0.8), (4, 0)], [1.7, 1.7, 1.7], c, sep=INK, full=True)
    if not far:
        blob(a, 4, 0, 1.9, 1.9, c, bias=0.2)
    a.pop()


def rat_leg(a: Rig, hip: Pt, knee: Pt, shoe: tuple[float, ...], far: bool = False, body: np.ndarray | None = None, bare: bool = False, fly: float = 0, cut: float = 0.64) -> None:
    """반바지 밑으로 나온 길고 마른 다리"""
    ax, rot = shoe[0], shoe[1]
    ay = shoe[2] if len(shoe) > 2 else ankle_y(rot)
    foot(a, ax, ay, rot, far, bare)
    ramp = FUR_FAR if far else FUR
    shin = part(a, [knee, ((knee[0] + ax) / 2 + 1.6, (knee[1] + ay) / 2), (ax, ay - 1)], [5.6, 4.8, 3.4], ramp, 0.02)
    if not far:
        hairs(a, shin, [knee, (ax, ay - 1)], 2.6, FUR, 5, 5)
    t = math.degrees(math.atan2(ay - knee[1], ax - knee[0])) - 90
    k = 0.86
    if not bare:
        ankle_cord(a, knee[0] + (ax - knee[0]) * k + 0.4, knee[1] + (ay - knee[1]) * k, t, far, fly)
    was = np.array(a.cv.im)
    ham = part(a, [((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2), knee], [8, 5.8], ramp, 0.04)
    graft(a, ham, was, shin, knee, 10)
    was = np.array(a.cv.im)
    # 바짓단은 허벅지 가운데서 반듯하게 끝난다
    c = SHORTS_FAR if far else SHORTS
    u = (knee[0] - hip[0], knee[1] - hip[1])
    end = (hip[0] + u[0] * cut, hip[1] + u[1] * cut)
    ln = math.hypot(*u) or 1
    d = ((a.xx - end[0]) * u[0] + (a.yy - end[1]) * u[1]) / ln
    pts, rr = [hip, ((hip[0] + end[0]) / 2, (hip[1] + end[1]) / 2 - 0.6), end], [11.4, 11, 9.8]
    m = a.limb(pts, rr, c, sep=INK, full=True, clip=d < 0, bias=0.04)
    hem = m & (d > -3)
    paint(a, hem & (d > -2.4), IV[1] if far else IV[3])
    paint(a, hem & (np.abs(d + 2.4) < 0.6), c[0])
    if not far:
        for v in (-5, 3):
            nx, ny = -u[1] / ln, u[0] / ln
            a.fold([(hip[0] + nx * v * 0.6 + u[0] * 0.2, hip[1] + ny * v * 0.6 + u[1] * 0.2), (end[0] + nx * v, end[1] + ny * v)], m & ~hem, SHORTS, 1)
    if body is not None:
        graft(a, m, was, body, hip, 15)


def rat_hand(a: Rig, x: float, y: float, kind: str, deg: float, far: bool = False) -> None:
    """분홍 앞발. deg는 팔이 뻗은 쪽(위가 90도)"""
    c = PINK_FAR if far else PINK
    p = polar((x, y), deg, 3)
    if kind == "ground":
        for i, u in enumerate((5, 0, -5)):
            part(a, [(x + u * 0.5, y - 1), (x + u - 4, y + 2.6), (x + u - 8, y + 3.4)], [1.9, 1.8, 1.5], c, 0.1)
        blob(a, x, y, 4.8, 4.2, c, bias=0.06)
        return
    if kind == "grip":
        # 무릎을 감싸 쥔 손. 손가락이 무릎 앞으로 넘어간다
        for i, (u, v) in enumerate(((-6.4, -1.4), (-6, 2.4), (-3.6, 5.4))):
            part(a, [p, (p[0] + u * 0.7, p[1] + v - 1), (p[0] + u, p[1] + v + 1.4)], [2.2, 2, 1.7], c, 0.12)
        blob(a, *p, 4.6, 4.2, c, bias=0.08)
        return
    fan = {"open": (58, 24, -8, -44), "claw": (40, 14, -12, -58), "limp": (24, 4, -16, -40)}[kind]
    ln = {"open": 9.4, "claw": 9.6, "limp": 8}[kind]
    for d in fan:
        tip = polar(p, deg + d, ln)
        bend = polar(p, deg + d, ln * 0.6)
        if kind == "limp":
            tip = (tip[0], tip[1] + 3)
        part(a, [p, bend, tip], [2, 1.9, 1.5], c, 0.12)
        if kind == "claw":
            a.limb([tip, polar(tip, deg + d, 2.6)], [0.9, 0.5], [IV[3]], sep=INK, full=True)
    blob(a, *p, 4.8, 4.6, c, bias=0.06)
    a.ell(p[0] - 0.6, p[1] + 0.4, 2, 1.7, c[1:3])


def rat_arm(a: Rig, root: Pt, elbow: Pt, wrist: Pt, kind: str, far: bool = False) -> None:
    was = np.array(a.cv.im)
    deg = math.degrees(math.atan2(elbow[1] - wrist[1], wrist[0] - elbow[0]))
    if kind != "grip":
        rat_hand(a, *wrist, kind, deg, far)
    ramp = FUR_FAR if far else FUR
    m = part(a, [root, elbow, wrist], [7, 5, 3.4], ramp, 0.02)
    if not far:
        hairs(a, m, [root, elbow, wrist], 3, FUR, 9, 9)
    # 손목에 감은 흰 헝겊
    u = (wrist[0] - elbow[0], wrist[1] - elbow[1])
    ln = math.hypot(*u) or 1
    q = (elbow[0] + u[0] * 0.78, elbow[1] + u[1] * 0.78)
    w = (-u[1] / ln * 4.4, u[0] / ln * 4.4)
    a.limb([(q[0] - w[0], q[1] - w[1]), (q[0] + w[0], q[1] + w[1])], [2.2, 2.2], [IV[0], IV[1]] if far else [IV[1], IV[3], WHITE], sep=INK, full=True)
    if kind == "grip":
        rat_hand(a, *wrist, kind, deg, far)
    if not far:
        # 털끼리 만나는 어깨만 잇는다. 흰 패나 입과 만나는 선은 남겨야 앞뒤가 보인다
        furry = np.zeros_like(m)
        for c in FUR[1:]:
            furry |= (was == rgba(c)).all(-1)
        graft(a, m, was, furry, root, 9)


def rat_tail(a: Rig, pts: Sequence[Pt]) -> None:
    """길고 가는 분홍 꼬리. 고리 무늬가 촘촘하다"""
    n = len(pts)
    m = part(a, pts, [4.2 - 2.8 * i / (n - 1) for i in range(n)], PINK, 0.06)
    run, _, _ = flow(a, pts)
    a.tone(m & (run % 5 < 1.1), PINK, -1)


def axis(d: Dash) -> tuple[Pt, Pt]:
    """몸통의 길이 방향과 등 쪽 방향"""
    u = (d.hip[0] - d.chest[0], d.hip[1] - d.chest[1])
    ln = math.hypot(*u) or 1
    u = (u[0] / ln, u[1] / ln)
    return u, (u[1], -u[0])


def rat_torso(a: Rig, d: Dash) -> np.ndarray:
    """마른 몸통. 머리에서 엉덩이로 갈 때 왼쪽이 등이다"""
    u, v = axis(d)
    mid = ((d.chest[0] + d.hip[0]) / 2 + v[0] * d.slack, (d.chest[1] + d.hip[1]) / 2 + v[1] * d.slack)
    pts = [d.chest, mid, d.hip]
    m = part(a, pts, [14.6 + d.swell, 12 + d.swell * 0.5, 13], FUR, 0.03)
    run, side, _ = flow(a, pts)
    hairs(a, m, pts, 10, FUR, 11, 22)
    t = run / (math.hypot(d.hip[0] - d.chest[0], d.hip[1] - d.chest[1]) + 1)
    belly = m & (side < -2.4 + 1.3 * np.sin(run * 1.3))
    a.swap(belly, FUR, MILK)
    # 갈비가 비치는 마른 배
    for k in (0.3, 0.44, 0.58):
        a.tone(belly & (np.abs(t - k) < 0.022) & (np.abs(side) < 9), MILK, -1)
    pants = m & (t > 0.74)
    a.swap(pants, FUR, [BLUE[0], *SHORTS])
    a.swap(pants, MILK, [BLUE[0], *SHORTS])
    paint(a, m & (np.abs(t - 0.75) < 0.06), IV[3])
    paint(a, m & (np.abs(t - 0.81) < 0.02), INK)
    return m


def tag(a: Rig, d: Dash, body: np.ndarray, flap: float = 0, front: bool = False) -> None:
    """등에 묶은 흰 헝겊 패. 글자 자리에 점 하나. front면 배 쪽으로 돌아가 있다"""
    u, v = axis(d)
    if front:
        v = (-v[0], -v[1])

    def at(s: float, t: float) -> Pt:
        s += d.tag
        return d.chest[0] + u[0] * s + v[0] * t, d.chest[1] + u[1] * s + v[1] * t

    # 어깨를 돌아 가슴에서 묶은 끈
    for s, e in ((-6, -10), (14, 6)):
        tape(a, [at(s, 4), at((s + e) / 2, -6), at(e, -15)], 1.5, [IV[0], IV[1], IV[2], IV[3]], clip=grow(body))
    m = slab(a, [at(-9, 17.6), at(4, 19), at(17, 18.4), at(29, 17 + flap), at(29.6, 6 + flap * 0.6), at(28, -7 + flap * 0.3), at(12, -6), at(-7, -8), at(-10, 5)], [IV[1], IV[2], IV[3], WHITE], 6, False, 0.16)
    # 가장자리의 박음질
    edge = m & ~(np.roll(m, 3, 0) & np.roll(m, -3, 0) & np.roll(m, 3, 1) & np.roll(m, -3, 1))
    rim = edge & np.roll(m, 2, 0) & np.roll(m, -2, 0) & np.roll(m, 2, 1) & np.roll(m, -2, 1)
    paint(a, rim & ((a.xx + a.yy) % 4 < 2), RED[2])
    a.fold([at(-6, 14), at(0, 6), at(-2, 0)], m, [IV[1], IV[2], IV[3], WHITE], 1)
    a.fold([at(26, 13 + flap), at(21, 5), at(23, -2)], m, [IV[1], IV[2], IV[3], WHITE], 1)
    a.ell(*at(10.4, 5.6), 5, 5, [INK])


def rat_ear(a: Rig, x: float, y: float, deg: float, far: bool = False) -> None:
    """커다랗고 둥근 분홍 귀"""
    k = 0.86 if far else 1
    c = polar((x, y), deg, 11 * k)
    part(a, [(x, y), polar((x, y), deg, 5)], [5, 6.4], FUR_FAR if far else FUR)
    blob(a, *c, 13.4 * k, 10.6 * k, FUR_FAR if far else FUR, rot=-deg, bias=0.06)
    q = polar((x, y), deg, 11.6 * k)
    m = a.ell(*q, 10.4 * k, 7.8 * k, [PINK_FAR[2] if far else PINK[1]], rot=-deg, sep=ROSE[0], full=True)
    # 귓속은 오목하다. 볼록하게 밝히면 구슬로 보이므로 빛 쪽 테두리 밑이 어둡고 반대쪽이 밝다
    x0, y0 = a.at(*q)
    c, s = math.cos(a.ang - math.radians(deg)), math.sin(a.ang - math.radians(deg))

    def bowl(shift: float) -> np.ndarray:
        """빛의 방향으로 민 같은 타원의 바깥"""
        dx, dy = a.xx - x0 - shift * 0.6, a.yy - y0 - shift * 0.8
        return ((dx * c + dy * s) / (10.4 * k)) ** 2 + ((-dx * s + dy * c) / (7.8 * k)) ** 2 > 1

    a.fill(m & bowl(3.4), PINK[0])
    if not far:
        a.fill(m & bowl(-4.6), PINK[2])
        a.fill(m & bowl(-1.6), PINK[3])


def maw(a: Rig, drop_: float, tongue: Sequence[Pt] | None = None) -> None:
    """벌린 입. 머리보다 먼저 그려 아래턱만 드러난다"""
    k = drop_
    part(a, [(8, 9), (-2, 12 + k * 0.8), (-14, 14 + k), (-21, 12.6 + k)], [4.6, 4.4, 3.8, 3], MILK[:4])
    m = a.shape([(-26, 10), (2, 8), (2, 12), (-3, 11 + k * 0.7), (-13, 12 + k), (-22, 10.6 + k)])
    a._sep(m, INK, True)
    a.fill(m, RED[0])
    a.ell(-11, 12 + k * 0.86, 8, 3.4, [ROSE[1], ROSE[2]], clip=m, bias=0.1)
    a.board([(-20.6, 12.6 + k), (-15.6, 13 + k), (-16.4, 8 + k), (-20.4, 7.6 + k)], [IV[2], IV[3], WHITE], 2, 0.2)


def rat_head(a: Rig, d: Dash, slip: float = 0) -> list[list[Pt]]:
    """왼쪽을 보는 긴 얼굴. 수염을 그을 자리를 칸의 좌표로 돌려준다"""
    a.push(d.nod, (0, 0), d.head)
    rat_ear(a, 2, -10, d.ear + 16, True)
    wide = {"yell": 15, "bite": 12, "pant": 8, "ouch": 9}.get(d.mouth, 0)
    # 머리띠의 두 가닥. 귀 너머까지 길게 날려야 띠로 보인다
    for i, ((x, y), w) in enumerate(zip(d.band, (3, 3.2))):
        wave = 4 if i else -4
        q = [(15, -5 + slip), (15 + (x - 15) * 0.36, -5 + (y + 5) * 0.36 + wave), (15 + (x - 15) * 0.7, -5 + (y + 5) * 0.7 - wave), (x, y)]
        g = tape(a, q, w, BAND)
        a.fill(a.wedge([(u, v - 1.6) for u, v in q], 0.5, 0.5) & g, RED[3])
    if wide:
        maw(a, wide)
    puffed = 5 if d.mouth == "puff" else 0
    m = slab(a, [
        (-31, 5), (-27, 0.6), (-19, -3), (-12, -7.6), (-5, -13.4), (4, -16), (12, -13.6), (17, -6), (17.6, 3), (13, 11), (5, 15 + puffed * 0.5), (-6, 14.6 + puffed),
        (-16, 12.6 + puffed * 0.6), (-26, 11.6), (-31, 9),
    ], FUR, 13, True, 0.06)
    pale = m & a.shape([(-34, 7), (-24, 6), (-15, 6.4), (-7, 9), (2, 8), (9, 11), (12, 20), (-8, 24), (-34, 16)])
    a.swap(pale, FUR, MILK)
    if puffed:
        # 숨을 가득 문 볼
        blob(a, -10, 11.6, 11, 9, [IV[1], IV[2], IV[3], WHITE], bias=0.08, sep=ROCK[1])
        a.ell(-8, 13, 5, 3.6, [ROSE[2], SKIN[3]])
    # 콧등의 털과 뺨의 털
    for q in ([(-20, 0), (-16, -2)], [(-15, 1), (-11, -1)], [(10, 4), (13, 7)], [(8, 8), (11, 11)], [(2, 10.6), (6, 13)]):
        a.tone(a.wedge(q, 0.7, 0.5) & m, FUR, -1)
        a.tone(a.wedge(q, 0.7, 0.5) & m, MILK, -1)
    b = blob(a, -31, 5, 4, 3.6, PINK, bias=0.1)
    a.stamp(-32.6, 3.4, [(0, 0), (1, 0)], WHITE)
    a.stamp(-30, 6.4, [(0, 0), (1, 0)], ROSE[0])
    # 앞니 둘
    if d.mouth != "puff":
        for x in (-24.6, -20.6):
            a.board([(x - 2, 11), (x + 2, 11), (x + 1.6, 17), (x - 1.6, 17)], [IV[2], IV[3], WHITE], 2, 0.2)
    lip = {
        "shut": [(-28, 11), (-22, 11.6), (-14, 11.6), (-8, 9.6), (-5, 6.6)], "grit": [(-28, 11), (-20, 12), (-12, 12), (-6, 9), (-4, 5)],
        "puff": [(-28, 11), (-24, 12), (-19, 11.4)],
    }.get(d.mouth)
    if lip:
        a.line([tuple(p) for p in spline(lip, 8)], INK)
    else:
        a.line([tuple(p) for p in spline([(-28, 11), (-20, 11.8), (-10, 11.6), (-1, 9)], 8)], INK)
    # 이마를 동인 붉은 머리띠
    q = [(-13, -5.4 + slip), (-6, -9 + slip), (4, -10 + slip), (13, -8 + slip), (18, -4 + slip)]
    g = tape(a, q, 3.2, BAND, clip=grow(m))
    a.fill(a.wedge([(x, y - 1.8) for x, y in q], 0.5, 0.5) & g, RED[3])
    blob(a, 17, -5 + slip, 3.4, 3.2, RED[1:], bias=0.15)
    far, near = KEYES[d.eyes]
    look(a, -14.6, 0.4, far, KG)
    look(a, -3.6, 0.6, near, KG)
    if d.mouth == "pant":
        # 옆으로 빼문 긴 혀
        k = d.lick
        t = part(a, [(-13, 15), (-15.6, 15 + 7 * k), (-15, 15 + 15 * k + d.swell), (-15.6, 15 + 19 * k + d.swell)], [3.4, 4.2, 4.6, 3.8], [ROSE[1], ROSE[2], SKIN[3]], 0.05)
        a.line([(-14.4, 18), (-15.6, 15 + 9 * k), (-15.2, 15 + 15 * k + d.swell)], ROSE[0], t)
    rat_ear(a, 10, -10, d.ear)
    out = [[a.at(*p) for p in q] for q in (((-20, 6), (-27, 0), (-35, -6)), ((-24, 8), (-32, 11), (-39, 12)), ((-18, 12), (-25, 19), (-33, 23)))]
    a.pop()
    return out


def wheel(a: Rig, cx: float, cy: float) -> None:
    """너무 빨라 여럿으로 보이는 다리. 모두 엉덩이에서 바큇살처럼 뻗는다"""
    for i, k in enumerate((150, 30, 90, 330, 210, 270)):
        far = i < 3
        knee = polar((cx, cy), k + 20, 19)
        an = polar((cx, cy), k, 30)
        rat_leg(a, polar((cx, cy), k + 10, 2), knee, (an[0], -(k + 90) % 360, an[1]), far, cut=0.3)


def runner(d: Dash) -> tuple[Rig, list[list[Pt]]]:
    a = Rig(KW, KH)
    u, v = axis(d)
    rat_tail(a, d.tail)

    def joint(s: float, t: float, base: Pt) -> Pt:
        return base[0] + u[0] * s + v[0] * t, base[1] + u[1] * s + v[1] * t

    if d.wheel:
        wheel(a, 97, 85)
    else:
        rat_leg(a, joint(1, 1, d.hip), *d.far_leg, True)
    rat_arm(a, joint(0, -4, d.chest), *d.far_arm, d.hands[1], True)
    part(a, [joint(-2, 2, d.chest), ((d.chest[0] + d.head[0]) / 2 + 4, (d.chest[1] + d.head[1]) / 2 + 1), (d.head[0] + 6, d.head[1] + 3)], [11, 9.4, 9], FUR)
    body = rat_torso(a, d)
    if not d.wheel:
        rat_leg(a, joint(0, -1, d.hip), *d.near_leg, False, body)
    tag(a, d, body, 3 if d.wheel else 0)
    whiskers = rat_head(a, d, 0)
    rat_arm(a, joint(2, -5, d.chest), *d.near_arm, d.hands[0])
    return a, whiskers


SET = Dash(
    chest=(60, 76), hip=(97, 63), head=(41, 62), nod=4, near_arm=((57, 100), (52, 119)), far_arm=((74, 101), (71, 119)), hands=("ground", "ground"),
    near_leg=((79, 90), (98, -26)), far_leg=((111, 92), (128, -44)), tail=((106, 56), (118, 47), (124, 34), (133, 25), (140, 28)), slack=3,
    band=((47, -29), (49, -17)), tag=6,
)
HUFF = Dash(
    chest=(70, 60), hip=(97, 82), head=(47, 55), nod=-8, near_arm=((71, 84), (83, 95)), far_arm=((57, 84), (60, 96)), hands=("grip", "grip"),
    near_leg=((84, 100), (97, 0)), far_leg=((62, 101), (70, 0)), tail=((106, 84), (117, 98), (122, 114), (132, 121), (140, 117)),
    ear=-14, eyes="tired", mouth="pant", band=((35, 0), (31, 9)), slack=5, tag=8,
)
POSES: dict[tuple[int, str], Dash] = {
    (0, "idle"): SET,
    # 엉덩이가 들썩이고 꼬리가 채찍처럼 휜다
    (0, "breathe"): replace(SET, hip=(97, 58), head=(41, 65), chest=(60, 78), nod=0, tail=((106, 51), (117, 40), (120, 26), (128, 16), (138, 18)), band=((45, -38), (50, -27)), ear=28),
    (0, "ready"): replace(
        SET, chest=(58, 87), hip=(97, 66), head=(41, 80), nod=-6, near_arm=((66, 107), (50, 119)), far_arm=((80, 108), (70, 119)), near_leg=((76, 97), (100, -30)), far_leg=((110, 96), (129, -48)),
        tail=((106, 59), (119, 54), (126, 40), (120, 27), (128, 18)), ear=12, eyes="mad", mouth="grit", band=((44, -34), (48, -23)), tag=11,
    ),
    (0, "strike"): replace(
        SET, chest=(62, 64), hip=(97, 78), head=(43, 48), nod=-4, near_arm=((42, 84), (20, 88)), far_arm=((52, 96), (32, 107)), hands=("claw", "claw"), wheel=True,
        tail=((106, 66), (118, 54), (128, 56), (140, 46)), ear=6, eyes="mad", mouth="bite", band=((50, -13), (47, -2)), slack=2,
    ),
    # 두 팔을 번쩍 든다. 먼 팔은 머리 뒤로 올라가 이마 위로 손이 나온다
    (0, "cast"): replace(
        SET, chest=(76, 60), hip=(84, 84), head=(60, 43), nod=16, near_arm=((102, 52), (110, 30)), far_arm=((56, 38), (44, 18)), hands=("open", "open"),
        near_leg=((95, 101), (106, 0)), far_leg=((68, 102), (68, 0)), tail=((94, 84), (110, 92), (124, 84), (128, 68), (138, 62)), ear=52, eyes="mad", mouth="yell", band=((44, -24), (47, -12)), swell=1.4, tag=2,
    ),
    (0, "hurt"): replace(
        # 외치는 칸과 갈리게 두 팔을 앞으로 허우적댄다
        SET, chest=(86, 60), hip=(88, 86), head=(74, 42), nod=26, near_arm=((66, 74), (47, 76)), far_arm=((62, 60), (42, 54)), hands=("open", "open"),
        near_leg=((66, 92), (48, 46, 100)), far_leg=((96, 104), (98, 0)), tail=((98, 86), (114, 96), (126, 88), (122, 74), (132, 66)), ear=70, eyes="ouch", mouth="ouch", band=((40, -30), (45, -18)), tag=0,
    ),
    (1, "idle"): HUFF,
    (1, "breathe"): replace(HUFF, chest=(70, 55), head=(47, 48), nod=-2, swell=2.6, near_arm=((72, 80), (83, 95)), far_arm=((58, 80), (60, 96)), ear=-26, eyes="shut", tail=((106, 84), (118, 97), (125, 109), (134, 113), (140, 106)), band=((37, -3), (33, 7))),
    # 숨을 있는 대로 들이마신다
    (1, "ready"): replace(
        HUFF, chest=(78, 58), hip=(92, 84), head=(60, 41), nod=12, near_arm=((104, 70), (95, 86)), far_arm=((58, 76), (70, 86)), near_leg=((92, 103), (102, 0)), far_leg=((72, 103), (74, 0)),
        ear=-6, eyes="shut", mouth="puff", swell=4, band=((36, 18), (29, 25)), tag=0,
    ),
    # 발이 꼬이며 앞으로 엎어지듯 후려친다
    (1, "strike"): replace(
        HUFF, chest=(64, 70), hip=(97, 80), head=(47, 57), nod=-10, near_arm=((44, 92), (22, 104)), far_arm=((58, 98), (42, 110)), hands=("claw", "limp"), near_leg=((82, 102), (78, 0)), far_leg=((110, 100), (127, -38)),
        tail=((106, 73), (118, 62), (128, 68), (139, 60)), ear=10, eyes="tired", slack=3, band=((46, -10), (44, 1)), tag=4,
    ),
    (1, "cast"): replace(
        HUFF, chest=(74, 60), hip=(95, 84), head=(54, 46), nod=10, near_arm=((102, 52), (106, 30)), far_arm=((60, 84), (62, 97)), hands=("limp", "grip"), near_leg=((87, 103), (99, 0)), far_leg=((64, 102), (70, 0)),
        ear=-10, eyes="shut", mouth="yell", swell=2, band=((44, -17), (46, -6)),
    ),
    (1, "hurt"): replace(
        HUFF, chest=(86, 64), hip=(91, 90), head=(74, 47), nod=24, near_arm=((68, 80), (49, 84)), far_arm=((64, 66), (44, 66)), hands=("open", "limp"), near_leg=((70, 98), (54, 40, 105)), far_leg=((99, 107), (102, 0)),
        tail=((101, 90), (116, 100), (128, 94), (132, 80), (139, 76)), ear=40, eyes="ouch", mouth="pant", band=((40, -24), (44, -12)), tag=0,
    ),
}


def sprawl(name: str) -> tuple[Rig, list[list[Pt]]]:
    """결승선 너머에 대자로 뻗었다. 비스듬히 내려다본 모습이라 먼 팔다리가 위로 간다.
    머리는 오른쪽에 둔다. 왼쪽에 두면 턱이 하늘을 본다"""
    a = Rig(KW, KH)
    b = 1 if name == "breathe" else 0
    h = 1 if name == "hurt" else 0
    d = replace(
        HUFF, chest=(83, 102 - b * 2), hip=(50, 105), head=(104, 91 - h * 3), nod=46 - h * 8, swell=b * 3, slack=-b * 1.6, ear=20 - b * 8 + h * 26,
        eyes="ouch" if h else "shut", mouth="pant", band=((12, -37), (4, -33)), tag=4, lick=0.5 + b * 0.12,
    )
    rat_tail(a, [(52, 98), (48, 86), (54, 74 - b * 2), (49, 62 - b * 5 - h * 4), (40, 62 - b * 8 - h * 6)])
    rat_leg(a, (50, 99), (36, 88 - h * 4), (22, 78, 82 - h * 8), True)
    rat_arm(a, (80, 94), (75, 78 - h * 3), (66, 62 - h * 4), "open", True)
    part(a, [(86, 101), (94, 100), (102, 98)], [10, 9, 8.6], FUR)
    body = rat_torso(a, d)
    tag(a, replace(d, chest=(d.chest[0] - 4, d.chest[1] + 1)), body, 0, True)
    rat_leg(a, (51, 110), (35, 113 - h * 4), (19, 80, 113 - h * 8), False, body, True)
    whiskers = rat_head(a, d)
    rat_arm(a, (88, 109), (103, 117), (119, 119), "limp", False)
    # 벗겨진 짚신 한 짝. 총과 붉은 끈이 풀려 있어야 신으로 보인다
    a.push(-h * 16, (0, 0), (72, 115 - h * 6))
    part(a, [(4, 2), (10, -2), (13, 3)], [1.3, 1.2, 1], RED[1:])
    for p, q in (((-10, 2.6), (-3.6, -3)), ((-6, 4), (0.4, -1.6))):
        a.limb([p, q], [0.9, 0.9], [PAPER[3]], sep=INK, full=True)
    straw_shoe(a)
    a.pop()
    return a, whiskers


def sweat(a: Big, spots: Sequence[Pt]) -> None:
    """굵은 땀방울"""
    for x, y in spots:
        a.cv.grid(int(x), int(y), ["..k..", ".kwk.", ".kwk.", "kwwbk", "kwbbk", "kbbbk", ".kkk."], {"k": INK, "w": WHITE, "b": BLUE[4]})


def flourish(a: Big, row: int, name: str) -> None:
    """외곽선을 두른 뒤에 얹는 먼지, 땀, 별"""
    if name == "strike":
        # 바퀴가 된 다리 둘레의 바람과 뒤로 이는 먼지
        if row == 0:
            streak(a, [[(134, 74), (138, 86), (136, 98)], [(110, 46), (122, 52), (130, 62)], [(62, 100), (66, 110), (74, 118)]])
            dust(a, [(134, 118, 6)])
        streak(a, [[(4, 30), (14, 26)], [(6, 38), (12, 36)]] if row == 0 else [[(10, 78), (4, 90), (3, 100)], [(17, 82), (12, 90)]])
        streak(a, [[(3, 100), (7, 97)], [(10, 106), (13, 101)]] if row == 0 else [[(4, 118), (9, 113)], [(16, 122), (18, 116)]], BRASS[3])
    elif name == "hurt":
        spots = [[(20, 40), (24, 88), (116, 14)], [(24, 46), (30, 100), (116, 24)], [(84, 58), (124, 60), (50, 46)]][row]
        for i, (x, y) in enumerate(spots):
            star(a, x, y, n=2 if i == 0 else 1)
    if row == 0:
        if name in ("idle", "breathe", "ready"):
            n = {"idle": 0, "breathe": 1, "ready": 3}[name]
            dust(a, [(137, 121, 3.2 + n * 0.8)] if n < 3 else [(136, 119, 5.4)])
            if n == 3:
                streak(a, [[(56, 52), (62, 46)], [(70, 48), (74, 42)], [(8, 68), (14, 70)]])
        elif name == "cast":
            streak(a, [[(16, 36), (8, 32)], [(14, 46), (4, 47)], [(16, 56), (8, 61)]])
    elif row == 1:
        sweat(a, {"idle": [(20, 30), (80, 26)], "breathe": [(14, 36), (86, 20)], "ready": [(30, 14)], "strike": [(24, 28), (92, 30)], "cast": [(20, 18), (78, 12)], "hurt": [(22, 78)]}[name])
        if name == "breathe":
            dust(a, [(10, 84, 4.6)], (IV[2], IV[3], WHITE))
        elif name == "ready":
            streak(a, [[(4, 40), (12, 42), (18, 48)], [(3, 60), (12, 58), (18, 54)]])
        elif name == "cast":
            streak(a, [[(10, 54), (3, 52)], [(9, 63), (2, 65)]])
    elif name == "breathe":
        dust(a, [(89, 54, 4.4)], (IV[2], IV[3], WHITE))


def dashrat(row: int, name: str) -> Big:
    a, whiskers = sprawl(name) if row == 2 else runner(POSES[row, name])
    plug(a, 5)
    b = finish(a, KFOOT)
    inside = (b.xx > 0) & (b.xx < KW - 1) & (b.yy > 0) & (b.yy < KFOOT)
    for q in whiskers:
        b.line([tuple(p) for p in spline(q, 12)], IV[3], inside)
    flourish(b, row, name)
    return b


# ================================================================ 기운의 아이콘
def charm() -> Cv:
    """짚신 한 짝과 뒤로 이는 먼지. 24x24"""
    a = Rig(24, 24)
    # 옆에서 보면 부리로 보인다. 비스듬히 위에서 내려다봐 발 넣는 구멍을 드러낸다
    a.push(-26, (0, 0), (9.2, 9.6))
    sole = [(-8, 0.6), (-6.6, -3.2), (-2.6, -4.4), (2.6, -3.8), (6.8, -4), (8.4, -1), (8, 2.6), (4.4, 4), (-2.6, 4.6), (-6.8, 3.4)]
    slab(a, [(x + 1, y + 2.4) for x, y in sole], [DIRT[1], DIRT[2], PAPER[0]], 4, True, -0.1)
    m = slab(a, sole, SANDAL[1:], 4, True, 0.16)
    for x in (-6.4, -4.2):
        a.tone(a.wedge([(x, -4), (x - 1, 0), (x, 4)], 0.5, 0.5) & m, SANDAL, -2)
    a.ell(2.2, 0, 4.8, 2.4, [DIRT[0]], clip=m)
    a.ell(2.8, 0.6, 3.6, 1.3, [DIRT[2]], clip=m)
    # 코에서 양옆으로 벌어진 붉은 총
    for s in (-1, 1):
        a.fill(a.wedge([(-4.2, 0), (-0.6, s * 3)], 0.9, 0.8) & m, RED[2])
    a.px([(-4.2, 0)], RED[3])
    a.pop()
    a = a.outline()
    # 먼지를 신 밑에 두면 바퀴로 보인다. 뒤축 뒤에 뭉치로 둔다
    over(a, lambda c: [c.ell(x, y, r, r * 0.92, [IV[1], IV[3], WHITE], bias=0.15) for x, y, r in ((19.8, 14.6, 1.7), (19.4, 17.6, 2.2), (17, 17, 2.4))])
    streak(a, [[(4, 20), (12, 20)], [(9, 22), (15, 22)]])
    return a.cv


def gallery(out: Path, mobs: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """흙길, 풀밭, 굴 바탕의 확대와 1배, 검은 윤곽. all.png는 모두를 한 장에 모은 것"""
    heroes = Image.open(Path(__file__).resolve().parents[2] / "public" / "assets" / "heroes_battle.png").convert("RGBA").crop((0, 0, 64, 256))
    one = Image.new("RGBA", (KW * 6, 344 + KH * 3), (0, 0, 0, 0))
    one.alpha_composite(mobs, (4, 4))
    one.alpha_composite(mobs.crop((0, 0, 48, 336)), (270, 4))
    one.alpha_composite(icon, (350, 20))
    one.alpha_composite(heroes, (420, 40))
    one.alpha_composite(big, (0, 344))
    for tag_, bg in (("road", "#a07c50"), ("field", "#606c3c"), ("cave", "#30281f")):
        preview(mobs.crop((0, 0, 240, 96)), out / f"m1_{tag_}.png", 6, bg)
        preview(mobs.crop((0, 96, 240, 240)), out / f"m2_{tag_}.png", 6, bg)
        preview(mobs.crop((0, 240, 240, 336)), out / f"m3_{tag_}.png", 6, bg)
        for r in range(3):
            preview(big.crop((0, KH * r, KW * 3, KH * (r + 1))), out / f"k{r}a_{tag_}.png", 4, bg)
            preview(big.crop((KW * 3, KH * r, KW * 6, KH * (r + 1))), out / f"k{r}b_{tag_}.png", 4, bg)
        preview(one, out / f"one_{tag_}.png", 1, bg)
        preview(icon, out / f"icon_{tag_}.png", 12, bg)
    preview(one, out / "all.png", 2, "#606c3c")
    dark = np.array(one)
    dark[dark[:, :, 3] > 0] = rgba(INK)
    preview(Image.fromarray(dark, "RGBA"), out / "silhouette.png", 1, IV[2])


def inspect(name: str, cv: Cv, foot: int, hang: int = 0) -> None:
    """반투명, 가장자리 잘림, 발바닥 높이를 본다. hang은 떠 있어도 되는 높이"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    assert not ((edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)).any(), f"{name}: 가장자리 잘림"
    low = int(np.nonzero(px[:, :, 3])[0].max())
    assert foot - hang <= low <= foot, f"{name}: 발바닥 {low}, 기대 {foot}"


def main() -> None:
    rows = [[draw(f).cv for f in range(5)] for draw in MOBS.values()]
    mobs = sheet(rows, FW, FH)
    kings = [[dashrat(r, n) for n in cols] for r, cols in enumerate(COLS)]
    big = sheet([[a.cv for a in row] for row in kings], KW, KH)
    icon = charm()
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), mobs, big, icon.im)
    for name, row in zip(MOBS, rows):
        for f, cv in enumerate(row):
            inspect(f"{name} {f}", cv, FOOT, HANG.get(name, 0) or (8 if f == 3 else 0))
    for r, (row, cols) in enumerate(zip(kings, COLS)):
        for n, a in zip(cols, row):
            inspect(f"dashrat {r} {n}", a.cv, KFOOT)
    for im in (mobs, big, icon.im):
        assert not off_palette(im), off_palette(im)
    save(mobs, "mobs_dashlane.png", {"fw": FW, "fh": FH, "rows": list(MOBS)})
    top = int(np.nonzero(np.array(kings[0][0].cv.im)[:, :, 3])[0].min())
    save(big, "boss_dashrat.png", {
        "fw": KW, "fh": KH, "ox": OX, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
