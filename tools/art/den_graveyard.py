"""곁 사냥터 "공동묘지": 하이에나, 독수리, 송장벌레, 갈까마귀와 왕 웃는 하이에나, 하이에나 이빨 노리개.

실행: python3 tools/art/den_graveyard.py [--preview 폴더]
결과: public/assets/mobs_graveyard.png/json(48x48, 다섯 칸씩 네 줄)
      public/assets/boss_laughing.png/json(144x128. 첫 줄은 홀쭉한 모습, 둘째 줄은 배가 부른 모습)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from den_wolfden import dash, fluff
from mob_kit import WHITE, Pt, Ramp, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, ROCK = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["rock"]
RED, FIRE, FOX, ROSE, BRASS, SKIN = P["red"], P["fire"], P["fox"], P["rose"], P["brass"], P["skin"]
STEEL, BLUE, NIGHT = P["steel"], P["blue"], P["night"]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
LG = {
    "k": INK, "w": WHITE, "i": IV[2], "I": IV[1], "y": BRASS[3], "b": BLUE[4], "B": BLUE[3], "l": DIRT[5], "s": SKIN[3],
}


# ---------------------------------------------------------------- 함께 쓰는 것
def over(a: Big, draw: Callable[[Big], None]) -> None:
    """외곽선을 두른 그림 위에 따로 외곽선을 두른 것을 얹는다"""
    b = Big(a.w, a.h)
    draw(b)
    a.cv.paste(b.outline().cv, 0, 0)


def star(a: Big, *spots: tuple[int, int]) -> None:
    for x, y in spots:
        a.cv.grid(x, y, ["..k..", ".kyk.", "kywyk", ".kyk.", "..k.."], LG)


def tear(a: Big, *spots: tuple[int, int]) -> None:
    for x, y in spots:
        a.cv.grid(x, y, ["..k..", ".kwk.", "kwbbk", "kbbBk", ".kkk."], LG)


def hem_cut(a: Big, m: np.ndarray, y: float, seed: int) -> np.ndarray:
    """올이 풀린 삼베 밑단. y 아래를 들쭉날쭉하게 자른다"""
    cut = np.random.default_rng(seed).integers(0, 3, a.w)
    return m & (a.yy < y - cut[None, :])


# ---------------------------------------------------------------- 하이에나
HYE = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
HYE_FAR = [DIRT[0], DIRT[1], DIRT[2]]
MANE = [HAIR[0], LACQ[1], LACQ[2], LACQ[3]]
MUZ = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
HEMP = [PAPER[0], PAPER[2], PAPER[3], IV[3]]
HEMP_FAR = [PAPER[0], PAPER[1], PAPER[2]]
STRAW = [DIRT[2], BRASS[1], BRASS[2]]

HY_EYE = [
    ".......kk.",
    "kk...kkk..",
    "..........",
    "kkkk.kkkkk",
    "kwwk.kwwwk",
    "kkwk.kkwwk",
    "kkwk.kkwwk",
    ".kk...kkk.",
]
HY_SHUT = [
    ".......kk.",
    "kk...kkk..",
    "..........",
    ".kk...kkk.",
    "kllk.klllk",
    "l..l.l...l",
]
HY_MAD = [
    "kk......kk",
    ".kkk..kkk.",
    "..........",
    ".kk...kkk.",
    "kllk.klllk",
]
HY_OUCH = [
    "kk.....kk",
    ".kkk.kkk.",
    "...k.k...",
    ".kkk.kkk.",
    "kk.....kk",
]


def spots(a: Big, m: np.ndarray, pts: Sequence[Pt], c: str = HAIR[0]) -> None:
    for i, (x, y) in enumerate(pts):
        bx, by = a.ip(x, y)
        s = np.zeros_like(m)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)) if i % 2 else ((0, 0), (1, 0), (0, 1), (1, 1), (2, 1)):
            if 0 <= by + dy < a.h and 0 <= bx + dx < a.w:
                s[by + dy, bx + dx] = True
        paint(a, s & m, c)


def mourner_cap(a: Big, x: float, y: float) -> None:
    """삼베 두건. 요리사 모자로 보이지 않게 낮고 뾰족하게 접어 뒤로 넘겼다. (x, y)는 앞이마"""
    m = a.poly([(x - 4.4, y + 1), (x - 1.4, y - 6), (x + 9, y - 7.4), (x + 5, y + 1)], PAPER[2], sep=INK, full=True)
    a.poly([(x - 4.4, y + 1), (x - 1.4, y - 6), (x + 3, y)], PAPER[3])
    a.line([(x - 4.4, y), (x - 1.4, y - 6), (x + 9, y - 7.4)], IV[3], m)
    a.line([(x - 1, y - 5), (x + 3, y)], PAPER[0], m)
    a.line([(x + 8, y - 6.4), (x + 4.6, y)], PAPER[1], m)
    r = a.limb([(x - 5.4, y + 1.2), (x, y + 0.2), (x + 6, y + 1)], [1.3] * 3, STRAW, sep=INK, full=True)
    paint(a, r & ((a.xx + a.yy) % 3 == 0), DIRT[1])


def hyena_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, gape: float = 0, puffed: float = 0, grin: bool = False) -> None:
    """넓고 짧은 검은 주둥이와 둥근 귀. puffed는 볼이 부푸는 정도"""
    a.pose(rot, (x, y))
    a.ell(x - 6.4, y - 8, 3.4, 4, HYE_FAR, sep=INK, full=True)
    a.ell(x - 6.6, y - 7.6, 1.6, 2.2, [HAIR[1]])
    fluff(a, [((x + 5, y - 2), (x + 16, y - 4), 3), ((x + 6, y + 2), (x + 15.4, y + 3), 3.2), ((x + 5, y + 5), (x + 13, y + 9), 3)], MANE)
    skull = a.ell(x, y, 8.8, 7.8, HYE, sep=INK, full=True, bias=0.3)
    if gape:
        low = (x - 8.4, y + 5 + gape)
        a.limb([(x + 1, y + 5), (x - 3.4, y + 6 + gape * 0.7), low], [3.6, 3, 2.4], MUZ, sep=INK, full=True)
        g = a.poly([(x - 12.6, y + 3), (x + 1.6, y + 3), (x + 1.4, y + 6), (x - 2, y + 5 + gape * 0.8), (low[0], low[1] - 1.4), (low[0] - 1.6, low[1] - 2)], RED[0], sep=INK, full=True)
        a.limb([(x - 1.6, y + 6 + gape * 0.4), (low[0] + 1.6, low[1] - 1.8)], [2.2, 1.7], [ROSE[1], ROSE[2]], clip=g)
        for i in (0.4, 3.4):
            a.stamp(low[0] - 0.6 + i, low[1] - 2 - i * 0.2, [(0, 0), (0, -1)], WHITE)
    # 입을 다물면 주둥이가 눈 아래로 처져야 코와 눈이 한 덩어리로 뭉치지 않는다
    d = 0 if gape else 2
    muz = a.limb([(x - 2.6, y + 2.6 + d), (x - 7, y + 2.4 + d), (x - 10, y + 2 + d)], [4.8, 4.4, 3.8], MUZ, sep=INK if gape else HAIR[0], full=True, bias=0.06)
    a.limb([(x + 1, y - 1.4), (x - 4.4, y - 1 + d * 0.5), (x - 7, y - 0.8 + d)], [3.4, 2.6, 1.2], HYE, clip=muz | skull, bias=0.3)
    a.ell(x - 12.8, y - 0.2 + d, 2.3, 1.9, [INK], sep=INK)
    a.stamp(x - 13.4, y - 1 + d, [(0, 0)], IV[1])
    if grin:
        # 손으로 가려도 볼까지 새어 나오는 웃음
        g = a.shape([(x - 11, y + 5.6), (x - 4, y + 5.8), (x + 2.6, y + 2.8), (x + 6.4, y - 1.6), (x + 6.6, y + 2), (x + 3, y + 7), (x - 4, y + 9.6), (x - 11, y + 8.6)], n=8)
        a._sep(g, INK, True)
        paint(a, g, WHITE)
        paint(a, g & (a.yy > a.at(x, y + 7)[1]), IV[2])
        paint(a, g & (a.xx.astype(int) % 3 == 0), HAIR[1])
    if gape:
        for i, h in ((-11.4, 2), (-8.4, 1), (-5.6, 2), (-3, 1)):
            a.stamp(x + i, y + 5.8 - (i + 11) * 0.05, [(0, j) for j in range(h)] + [(1, 0)], WHITE)
    spots(a, skull, [(x + 3.6, y + 0.6), (x + 6, y + 3.4), (x + 2, y + 4.6)])
    if puffed:
        a.ell(x + 1.4, y + 6, 3.4 + puffed, 3 + puffed * 0.8, HYE, sep=INK, full=True, bias=0.3)
        a.stamp(x, y + 5, [(0, 0), (1, 0), (3, 0), (4, 0), (0, 1), (3, 1)], ROSE[2])
    mourner_cap(a, x - 0.6, y - 7.6)
    a.ell(x + 8, y - 6, 4.6, 5, HYE, sep=INK, full=True, bias=0.2)
    a.ell(x + 8, y - 5.4, 2.6, 3.2, [ROSE[0], ROSE[1]])
    a.ell(x + 8.4, y - 4.6, 1.4, 2, [HAIR[1]])
    face(a, x - 2.4, y - 1.8, eyes, LG)
    a.pose()


def hyena_hand(a: Big, x: float, y: float, fingers: Sequence[float], ln: float = 3.6, far: bool = False) -> None:
    c = HYE_FAR if far else HYE
    for d in fingers:
        a.limb([(x, y), polar((x, y), d, ln + 1.4)], [1.6, 1.1], c, sep=INK, full=True, bias=0.1)
    a.ell(x, y, 2.9, 2.7, c, sep=INK, full=True, bias=0.12)


def hyena_arm(a: Big, sh: Pt, el: Pt, hd: Pt, fingers: Sequence[float], ln: float = 3.6, far: bool = False) -> None:
    """팔꿈치까지 오는 삼베 소매. 얼룩진 팔뚝이 드러나야 하이에나로 읽힌다"""
    fur, c = (HYE_FAR, HEMP_FAR) if far else (HYE, HEMP)
    n = math.hypot(hd[0] - el[0], hd[1] - el[1]) or 1
    ux, uy = (hd[0] - el[0]) / n, (hd[1] - el[1]) / n
    arm = a.limb([el, hd], [2.9, 2.5], fur, sep=INK, full=True, bias=0.16)
    spots(a, arm, [(el[0] + ux * n * t + uy * s, el[1] + uy * n * t - ux * s) for t, s in ((0.48, 0.6), (0.8, -0.8))])
    end = (el[0] + ux * 2.6, el[1] + uy * 2.6)
    d = (a.xx - a.at(*end)[0]) * ux + (a.yy - a.at(*end)[1]) * uy
    m = a.limb([sh, el, end], [3.6, 3.6, 4], c, sep=INK, full=True, clip=d < 0.6, bias=0.2)
    paint(a, m & (d > -0.8), PAPER[0])
    a.line([(sh[0] + 1, sh[1] + 1), ((sh[0] + el[0]) / 2 + 1, (sh[1] + el[1]) / 2 + 1)], c[1], m)
    hyena_hand(a, *hd, fingers, ln, far)


def hyena_leg(a: Big, hip: Pt, hock: Pt, foot: Pt, far: bool = False, toe: Pt = (-3.4, 0.4)) -> None:
    c = HYE_FAR if far else HYE
    x, y = foot
    a.limb([foot, (x + toe[0], y + toe[1])], [2, 1.9], MUZ[:3], sep=INK, full=True, bias=0.1)
    m = a.limb([hip, hock, foot], [3.8, 2.6, 2], c, sep=INK, full=True, bias=0.16)
    spots(a, m, [(hock[0] - 0.6, hock[1] - 0.6), ((hip[0] + hock[0]) / 2 - 2, (hip[1] + hock[1]) / 2 + 1)])


def hyena_coat(a: Big, pts: Sequence[Pt], hem: float, belt: Sequence[Pt], seed: int = 2) -> None:
    """누런 삼베 상복. 어깨가 높고 엉덩이로 처진다"""
    m = hem_cut(a, a.shape(pts, n=8), hem, seed)
    a.puff(m, HEMP, 8, sep=INK, full=True, bias=0.08)
    # 성긴 베의 올
    a.tone(m & (a.xx % 4 == 1) & ((a.yy + a.xx // 4) % 3 == 0), HEMP, -1)
    r = a.limb(belt, [1.3] * len(belt), STRAW, sep=INK, full=True)
    paint(a, r & ((a.xx + a.yy) % 3 == 0), DIRT[1])


def stub_tail(a: Big, pts: Sequence[Pt]) -> None:
    a.limb(pts, [1.8, 2.2, 2.4, 0.6][-len(pts):], HYE, sep=INK, full=True, tip=(MANE, 0.5), fur=(0.18, 8))


def hyena(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        stub_tail(a, [(36, 35), (41, 35 - b), (43, 38 - b * 2), (43, 42 - b * 3)])
        hyena_leg(a, (24, 37), (22, 40), (23, 43), True)
        hyena_leg(a, (34, 37), (36.6, 40), (34, 43))
        fluff(a, [((25, 20 + b), (33, 13 + b), 3), ((29, 23 + b), (38, 18 + b), 3.2), ((32, 27), (41, 24), 3)], MANE)
        hyena_coat(a, [(14, 27 + b), (21, 19 + b), (31, 21 + b), (37, 28), (40, 35), (39, 41), (28, 42), (19, 41), (16, 34)], 41, [(17, 34 + b * 0.5), (27, 36), (38.4, 33.4)])
        # 숨을 쉴 때마다 웃음을 참느라 고개가 들썩인다
        hyena_head(a, 18, 17 + b * 2, HY_SHUT if b else HY_EYE, grin=True)
        hyena_arm(a, (30, 27 + b), (24, 36 + b), (9.4, 26.6 + b * 2), (72, 100, 128), 3.6)
    elif f == 2:
        # 웃음을 삼키느라 온몸이 공처럼 웅크러든다
        stub_tail(a, [(38, 36), (42, 32), (43, 26), (45, 21)])
        hyena_leg(a, (26, 38), (23, 41), (22, 43), True)
        hyena_leg(a, (36, 38), (39, 41), (36, 43))
        fluff(a, [((26, 24), (33, 15), 3), ((30, 26), (39, 19), 3.2), ((34, 30), (43, 26), 3)], MANE)
        hyena_coat(a, [(15, 31), (22, 24), (33, 24), (39, 30), (41, 36), (40, 42), (28, 43), (19, 42), (16, 37)], 42, [(17, 38), (28, 39.6), (40, 36)])
        hyena_head(a, 20, 21, HY_MAD, 4, puffed=3.4)
        hyena_arm(a, (34, 30), (28, 39), (12, 31.6), (100, 130, 160), 3.4)
    elif f == 3:
        # 참던 웃음이 터지며 그대로 달려들어 문다
        stub_tail(a, [(39, 28), (43, 24), (45, 18), (44, 12)])
        hyena_leg(a, (34, 31), (40, 35), (44, 39), True, (-2, 2.4))
        hyena_leg(a, (31, 34), (32, 40), (35, 43))
        hyena_arm(a, (26, 20), (14, 13), (6, 6.4), (100, 140, 180), 3, True)
        fluff(a, [((28, 15), (36, 8), 3), ((32, 18), (41, 13), 3.2), ((35, 22), (44, 19), 3)], MANE)
        hyena_coat(a, [(20, 24), (26, 14), (35, 17), (41, 24), (42, 32), (36, 38), (27, 37), (21, 32)], 37, [(23, 32), (32, 32), (40, 27)])
        hyena_head(a, 20, 15, HY_SHUT, -4, gape=9)
        hyena_arm(a, (31, 26), (22, 34), (10, 36.6), (150, 185, 220), 4)
    else:
        # 웃다가 사레가 들려 엉덩방아를 찧는다
        stub_tail(a, [(38, 39), (43, 39), (45, 35), (44, 30)])
        hyena_leg(a, (26, 39), (18, 38), (11, 39), True, (-1.6, -3.4))
        fluff(a, [((32, 22), (40, 14), 3), ((35, 26), (44, 21), 3.2)], MANE)
        hyena_coat(a, [(20, 29), (26, 22), (36, 23), (42, 31), (43, 39), (40, 44), (28, 44.6), (20, 43)], 45, [(20, 38), (31, 40), (42, 36)])
        hyena_leg(a, (30, 41), (22, 42), (15, 42.4), False, (-1.4, -3.6))
        hyena_arm(a, (26, 30), (14, 32), (6, 26), (80, 120, 160), 3, True)
        hyena_head(a, 23, 18, HY_OUCH, 12, gape=6)
        # 뒤로 넘어가다 한 손으로 땅을 짚는다
        hyena_arm(a, (35, 29), (41, 34), (42, 41), (200, 235, 270), 2.4)
    a = finish(a, FOOT)
    if f in (0, 1):
        tear(a, (27, 18) if f == 0 else (29, 24))
    elif f == 2:
        tear(a, (28, 20))
        dash(a, [(3, 15, 5, 18), (2, 24, 5, 24), (8, 9, 9, 12)])
    elif f == 3:
        tear(a, (32, 6), (37, 1))
        dash(a, [(1, 14, 3, 15), (1, 21, 4, 21), (2, 28, 4, 27)], BRASS[3])
    else:
        tear(a, (36, 3), (5, 8))
    return a


# ---------------------------------------------------------------- 독수리
PLUME = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
PLUME_FAR = [HAIR[0], HAIR[1], ROCK[2]]
TUMMY = [HAIR[2], ROCK[3], ROCK[4], ROCK[5]]
BALD = [SKIN[0], ROSE[1], ROSE[2], SKIN[3]]
HORN = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
NAPKIN = [IV[1], IV[2], IV[3], WHITE]

# 눈꺼풀이 잿빛이면 검은 안경으로 읽힌다. 살빛 눈꺼풀이 반쯤 내려와야 거만해 보인다
VUL_EYE = [
    "kkkk..kkkkk.",
    ".ssss.sssss.",
    "kkkkk.kkkkkk",
    "kwkkk.kwwkkk",
    ".www...wwww.",
]
VUL_BLINK = [
    "kkkk..kkkkk.",
    ".ssss.sssss.",
    ".ssss.sssss.",
    "kssskkssssk.",
    ".kkk..kkkk..",
]
VUL_KEEN = [
    ".kkk..kkkk.",
    "kwwwkkwwwwk",
    "kykwkkykkwk",
    "kwwwkkwwwwk",
    ".kkk..kkkk.",
]
VUL_AIM = [
    "kkk.....kkk",
    ".kkkk.kkkk.",
    ".kkwk.kkwwk",
    "..kk...kkk.",
]
VUL_CROSS = [
    ".kkk..kkkk.",
    "kwwwkkwwwwk",
    "kwwkkkkkwwk",
    "kwwwkkwwwwk",
    ".kkk..kkkk.",
]


def sticks(a: Big, grip: Pt, deg: float, ln: float, open_: float, back: float = 7) -> None:
    """끝을 놋쇠로 감싼 긴 젓가락 한 벌. open_은 두 끝이 벌어진 각도"""
    for d in (open_, -open_):
        p, q = polar(grip, deg + 180 + d * 0.6, back), polar(grip, deg + d, ln)
        a.limb([p, q], [0.95, 0.8], [LACQ[2], LACQ[3], LACQ[4]], sep=INK, full=True, bias=0.3)
        a.limb([polar(q, deg + 180 + d, 4), q], [0.8, 0.7], [BRASS[2], BRASS[3]], bias=0.3)


def talon(a: Big, x: float, y: float, far: bool = False, up: float = 0) -> None:
    c = [ROCK[2], ROCK[3]] if far else [ROCK[2], ROCK[4], ROCK[5]]
    a.limb([(x + 2, y - 5), (x, y)], [1.3, 1.3], c, sep=INK, full=True)
    for dx, dy in ((-4.6, 0.4 - up), (-1.6, 0.8 - up * 0.6), (3, 0.6)):
        a.limb([(x, y - 0.4), (x + dx, y + dy)], [1.2, 1], c, sep=INK, full=True)


def bow(a: Big, x: float, y: float, k: float = 1, fly: float = 0) -> None:
    """목 뒤에서 묶은 턱받이 끈"""
    for dx, dy in ((6 * k, -4 * k + fly), (6.6 * k, 2.6 * k + fly)):
        a.limb([(x, y), (x + dx * 0.6, y + dy * 0.8), (x + dx, y + dy)], [0.9, 2 * k, 1.5 * k], NAPKIN, sep=INK, full=True)
    a.ell(x, y, 1.6, 1.6, NAPKIN, sep=INK, full=True)


def napkin(a: Big, pts: Sequence[Pt], stain: Pt) -> None:
    m = a.puff(a.shape(pts, n=8), NAPKIN, 6, sep=INK, full=True, bias=0.12)
    n = len(pts)
    a.line([((p[0] * 5 + stain[0]) / 6, (p[1] * 5 + stain[1]) / 6) for p in pts[1 : n - 1]], BLUE[3], m)
    # 이미 한 상 받고 온 얼룩
    a.stamp(*stain, [(0, 0), (1, 0), (0, 1), (3, -2)], FOX[2])


def vulture_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, gape: float = 0) -> None:
    """벗어진 머리에 남은 털 세 가닥. 부리는 갈고리처럼 굽었다"""
    a.pose(rot, (x, y))
    for dx, dy in ((2, -8.4), (5, -8), (7.4, -6)):
        a.limb([(x + 1.6, y - 4), (x + dx, y + dy)], [0.8, 0.5], PLUME[1:3], sep=INK, full=True)
    skull = a.ell(x, y, 7, 6.2, BALD, sep=INK, full=True, bias=0.1)
    if gape:
        a.limb([(x - 3, y + 4), (x - 7, y + 4 + gape), (x - 10, y + 4.4 + gape)], [2.2, 1.8, 0.8], HORN, sep=INK, full=True)
        a.poly([(x - 10, y + 3), (x - 2, y + 3), (x - 4, y + 3.4 + gape), (x - 8, y + 3 + gape)], RED[0])
        a.limb([(x - 4, y + 4 + gape * 0.5), (x - 8, y + 3 + gape * 0.8)], [1.2, 0.8], [ROSE[1]])
    b = a.limb([(x - 4.6, y + 1.4), (x - 9.4, y + 1.6), (x - 12.4, y + 4), (x - 12.4, y + 7.4)], [3.4, 2.9, 2, 0.5], HORN, sep=INK, full=True, bias=0.12)
    a.limb([(x - 4.6, y - 2), (x - 5.6, y + 4.6)], [1.6, 1.4], [ROSE[0], ROSE[1], ROSE[2]], clip=b | skull)
    a.px([(x - 7, y + 0.6)], INK)
    if not gape:
        a.line([(x - 10, y + 4.2), (x - 6, y + 4), (x - 3, y + 5)], INK)
    a.stamp(x + 3.6, y + 2.4, [(0, 0), (1, 0), (0, 1)], ROSE[1])
    face(a, x - 0.6, y - 1.2, eyes, LG)
    a.pose()


def ruff(a: Big, x: float, y: float, rot: float = 0) -> None:
    """목둘레의 희끗한 깃"""
    a.pose(rot, (x, y))
    fluff(a, [((x + d * 0.3, y), (x + d, y + h), 2.8) for d, h in ((8, -5), (10, -1), (9, 4), (-7, 0), (-6, 5), (4, 7), (-1, 7))], [ROCK[3], ROCK[4], ROCK[5], IV[2]], bias=0.1)
    a.pose()


def neck_v(a: Big, pts: Sequence[Pt]) -> None:
    a.limb(pts, [3.8, 3.2, 3.4], BALD, sep=INK, full=True, bias=-0.05)
    s = spline(pts, 8)
    for i in range(3, len(s) - 3, 4):
        a.px([(s[i][0] - 1, s[i][1]), (s[i][0], s[i][1])], ROSE[1])


def wing_v(a: Big, sh: Pt, el: Pt, hd: Pt, feathers: Sequence[Pt] = (), far: bool = False) -> None:
    """팔처럼 쓰는 날개. feathers는 팔꿈치 아래로 늘어지는 깃 끝"""
    c = PLUME_FAR if far else PLUME
    for i, t in enumerate(feathers):
        k = i / max(1, len(feathers) - 1)
        q = (el[0] + (sh[0] - el[0]) * k * 0.7, el[1] + (sh[1] - el[1]) * k * 0.7)
        a.limb([q, ((q[0] + t[0]) / 2 + 0.6, (q[1] + t[1]) / 2), t], [2.6, 2.4, 0.9], c, sep=INK, full=True)
    a.limb([sh, el], [4.6, 3.8], c, sep=INK, full=True, bias=0.1)
    a.limb([el, hd], [3.6, 2.4], c, sep=INK, full=True, bias=0.1)
    # 깃이 손가락처럼 갈라진 끝
    dx, dy = hd[0] - el[0], hd[1] - el[1]
    d = math.degrees(math.atan2(-dy, dx))
    for t in (-38, 0, 38):
        a.limb([hd, polar(hd, d + t, 4.4)], [1.7, 1], c, sep=INK, full=True, bias=0.15)


def belly_v(a: Big, x: float, y: float, rx: float, ry: float, rot: float = 0) -> None:
    m = a.ell(x, y, rx, ry, PLUME, rot, sep=INK, full=True, bias=0.05)
    b = a.ell(x - rx * 0.28, y + ry * 0.14, rx * 0.76, ry * 0.86, TUMMY, rot, clip=m, sep=HAIR[0], full=True, bias=0.02)
    for i, (u, v) in enumerate(((-0.6, 0.3), (-0.2, 0.55), (0.2, 0.35), (-0.4, 0.75), (0.05, 0.8))):
        px, py = x + rx * u, y + ry * v
        a.line([(px - 1, py), (px, py + 1), (px + 1, py)], HAIR[2], b)


def vulture(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        for x1, y1 in ((45, 40), (43, 43)):
            a.limb([(36, 33), (x1, y1)], [3, 1.4], PLUME[:3], sep=INK, full=True)
        talon(a, 24, 43, True)
        talon(a, 33, 43)
        belly_v(a, 28, 30 + b * 0.6, 12.4, 11.4)
        neck_v(a, [(27, 21 + b), (24, 16 + b), (21, 11 + b)])
        ruff(a, 28, 20 + b)
        napkin(a, [(19, 21 + b), (25, 20 + b), (30, 21 + b), (31, 30 + b), (27, 39 + b), (19, 38.4 + b), (15.4, 30 + b)], (20, 36 + b))
        bow(a, 33, 19.4 + b, 0.8, -b * 1.4)
        sticks(a, (18, 29.6 + b), 160 + b * 3, 16, 10 - b * 6, 8)
        wing_v(a, (36, 24 + b), (37, 35 + b), (22, 31 + b), [(43, 40), (40, 42), (45, 35)])
        vulture_head(a, 20, 9.6 + b, VUL_BLINK if b else VUL_EYE)
    elif f == 2:
        # 젓가락을 물고 두 날개로 턱받이를 질끈 고쳐 맨다
        for x1, y1 in ((46, 40), (44, 43)):
            a.limb([(37, 34), (x1, y1)], [3, 1.4], PLUME[:3], sep=INK, full=True)
        talon(a, 22, 43, True)
        talon(a, 34, 43)
        belly_v(a, 28, 31.4, 13, 11)
        neck_v(a, [(27, 23), (24, 19), (20, 16)])
        wing_v(a, (22, 25), (13, 21), (24, 21), (), True)
        ruff(a, 28, 22)
        napkin(a, [(18, 24), (25, 22), (31, 23), (31, 30), (26, 38), (18, 37), (14.6, 31)], (20, 32))
        bow(a, 35, 20, 1.25, -1)
        vulture_head(a, 19, 14, VUL_KEEN, 6)
        sticks(a, (11, 19), 196, 9, 1.6, 9)
        wing_v(a, (36, 27), (43, 24), (37, 17.4), [(46, 33), (43, 36)])
    elif f == 3:
        # 목을 길게 빼고 젓가락을 콕 집는다
        for x1, y1 in ((46, 25), (46, 29)):
            a.limb([(38, 29), (x1, y1)], [3, 1.4], PLUME[:3], sep=INK, full=True)
        talon(a, 40, 43, True)
        talon(a, 28, 43)
        belly_v(a, 33, 30, 11.6, 10.4, -20)
        wing_v(a, (36, 22), (42, 14), (45, 7), [(46, 20), (45, 24)], True)
        neck_v(a, [(31, 23), (25, 20), (18, 15)])
        ruff(a, 32, 23, -20)
        napkin(a, [(22, 26), (28, 22), (34, 24), (34, 31), (29, 37), (22, 38), (19, 32)], (25, 31))
        bow(a, 37, 21, 0.9, -2)
        vulture_head(a, 15.4, 12, VUL_AIM, -4, gape=4.4)
        sticks(a, (16, 32), 172, 14, 6, 9)
        wing_v(a, (36, 28), (30, 35), (18, 31), [(36, 41), (39, 39)])
    else:
        # 제 젓가락에 부리를 집힌다
        for x1, y1 in ((46, 38), (45, 42)):
            a.limb([(37, 35), (x1, y1)], [3, 1.4], PLUME[:3], sep=INK, full=True)
        talon(a, 20, 42, True, 5)
        talon(a, 33, 43)
        belly_v(a, 30, 32, 12.4, 11, 14)
        wing_v(a, (24, 25), (15, 27), (9, 34), (), True)
        neck_v(a, [(30, 24), (30, 19), (27, 15)])
        ruff(a, 31, 23, 14)
        napkin(a, [(22, 25), (28, 23), (34, 25), (35, 31), (32, 38), (24, 38), (19, 32)], (25, 32))
        bow(a, 37, 21, 1, 2)
        vulture_head(a, 26, 13, VUL_CROSS, 10)
        wing_v(a, (37, 27), (43, 24), (43, 15), [(46, 32), (45, 35)])
        # 두 가락 사이에 부리가 끼어야 집힌 것으로 읽힌다
        for q in ((6.4, 11), (19, 14)):
            a.limb([(9, 36), q], [0.95, 0.8], [LACQ[2], LACQ[3], LACQ[4]], sep=INK, full=True, bias=0.3)
            a.limb([polar(q, math.degrees(math.atan2(q[1] - 36, 9 - q[0])), 4), q], [0.8, 0.7], [BRASS[2], BRASS[3]], bias=0.3)
        for t in (60, 95, 130):
            a.limb([(9, 34), polar((9, 34), t, 4)], [1.7, 1], PLUME_FAR, sep=INK, full=True, bias=0.15)
    a = finish(a, FOOT)
    if f == 1:
        dash(a, [(1, 22, 2, 25)], WHITE)
    elif f == 2:
        dash(a, [(42, 9, 44, 6), (44, 13, 46, 11), (37, 8, 37, 5)])
    elif f == 3:
        dash(a, [(1, 22, 3, 24), (1, 36, 3, 34), (6, 20, 7, 23)], BRASS[3])
    elif f == 4:
        star(a, (3, 3), (36, 2))
    return a


# ---------------------------------------------------------------- 송장벌레
SHELL = [INK, HAIR[0], HAIR[1], STEEL[1]]
CHIT = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[4]]
CHIT_FAR = [NIGHT[0], NIGHT[1], NIGHT[1]]
AMBER = [FOX[0], FOX[1], FOX[2], FIRE[3]]
MUG = [ROCK[2], ROCK[4], ROCK[5], IV[2]]

BUR_EYE = [
    "wwww..wwww",
    "wkkw..wkkw",
    "wkkw..wkkw",
    ".ww....ww.",
]
BUR_SHUT = [
    ".ww....ww.",
    "w..w..w..w",
]
BUR_MAD = [
    "w........w",
    "www....www",
    "wkkw..wkkw",
    ".wkw..wkw.",
]
BUR_OUCH = [
    ".www...www.",
    "wkkkw.wkkkw",
    "wkwkw.wkwkw",
    "wkkkw.wkkkw",
    ".www...www.",
]


def handbell(a: Big, x: float, y: float, rot: float = 0, tongue: float | None = 0, open_: bool = False) -> None:
    """상여 앞에서 흔드는 놋쇠 요령. (x, y)는 쥔 손. rot 0이면 종이 아래를 본다. tongue은 추가 쏠린 정도, open_이면 종의 속이 보인다"""
    a.pose(rot, (0, 0), (x, y))
    a.limb([(0, -5), (0, 4)], [1.2, 1.3], GOLD[:3], sep=INK, full=True)
    a.ell(0, -6, 1.9, 1.7, GOLD[1:], sep=INK, full=True)
    if tongue is not None:
        a.ell(tongue, 13.6, 1.7, 1.7, GOLD[:3], sep=INK, full=True)
    m =a.puff(a.shape([(-2.4, 3.6), (2.4, 3.6), (4, 7.6), (5.8, 12.4), (-5.8, 12.4), (-4, 7.6)], False), GOLD, 4, sep=INK, full=True, bias=0.12)
    a.line([(-3.6, 8), (3.6, 8)], BRASS[0], m)
    a.line([(-5.6, 12), (5.6, 12)], BRASS[3], m)
    if open_:
        a.ell(0, 12.6, 6.2, 2.3, [BRASS[2]], sep=INK, full=True)
        a.ell(0, 12.8, 4.8, 1.4, [HAIR[0]])
        a.ell(tongue, 14, 1.5, 1.5, GOLD[2:], sep=INK, full=True)
    a.pose()


def bug_arm(a: Big, pts: Sequence[Pt], far: bool = False, r: float = 1.9) -> None:
    """손이 주황이면 더듬이 끝과 헷갈리고 놋쇠 요령에 묻힌다"""
    c = CHIT_FAR if far else CHIT
    a.limb(pts, [r + 0.3, r, r - 0.2][: len(pts)], c, sep=INK, full=True, bias=0.12)
    a.ell(*pts[-1], r + 0.5, r + 0.4, MUG[:3] if far else MUG[1:], sep=INK, full=True, bias=0.1)


def bug_foot(a: Big, hip: Pt, knee: Pt, foot: Pt, far: bool = False) -> None:
    c = CHIT_FAR if far else CHIT
    x, y = foot
    a.limb([foot, (x - 3, y + 0.3)], [1.5, 1.3], c, sep=INK, full=True, bias=0.1)
    a.limb([hip, knee, foot], [2.4, 2, 1.5], c, sep=INK, full=True, bias=0.1)


def thorax(a: Big, p: Pt, q: Pt) -> None:
    """삼베 배자를 걸친 몸통. 줄무늬 배를 드러내면 꿀벌로 읽힌다"""
    m = a.limb([p, q], [5.8, 6.2], HEMP, sep=INK, full=True, bias=0)
    x, y = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    # 엇갈려 여민 깃과 새끼줄 허리띠
    a.line([(p[0] - 4, p[1] - 2), (x, y + 1), (q[0], q[1] + 6)], PAPER[0], m)
    a.line([(p[0] + 4, p[1] - 3), (x, y + 1)], PAPER[0], m)
    r = a.limb([(q[0] - 7, q[1] + 0.4), (q[0], q[1] + 2), (q[0] + 7, q[1] + 0.4)], [1.2] * 3, STRAW, clip=m, sep=INK, full=True)
    paint(a, r & ((a.xx + a.yy) % 3 == 0), DIRT[1])


def shell(a: Big, x: float, y: float, rot: float, rx: float = 12.4, ry: float = 10) -> None:
    """주황 띠 둘을 두른 검은 딱지. 짧은 딱지 밖으로 배 마디가 나온다"""
    a.pose(rot, (x, y))
    for i, r in ((2, 4), (1, 5.6), (0, 7)):
        a.ell(x + rx * 0.72 + i * 2.6, y + 1 + i * 0.6, 3.6, r, [HAIR[1], HAIR[2], HAIR[3]], sep=INK, full=True)
    m = a.ell(x, y, rx, ry, SHELL, sep=INK, full=True, bias=0.05)
    u, v = (a.xx - a.at(x, y)[0]), (a.yy - a.at(x, y)[1])
    c, s = math.cos(a.ang), math.sin(a.ang)
    p, q = (u * c + v * s) / rx, (-u * s + v * c) / ry
    zig = np.abs(((q * 2.4 + 9) % 2) - 1) * 0.12
    lum = -q * 0.7 - p * 0.3
    # 띠가 넓으면 검은 딱지가 아니라 벌의 배로 보인다
    for lo, hi in ((-0.46, -0.2), (0.32, 0.56)):
        on = m & (p > lo + zig) & (p < hi + zig - 0.05)
        a._put(on, sum((lum > t).astype(int) for t in (-0.35, 0.1, 0.5)), AMBER)
    a.limb([(x - rx * 0.4, y - ry * 0.62), (x + rx * 0.24, y - ry * 0.7)], [0.7, 0.5], [NIGHT[4]], clip=m)
    a.line([(x - rx, y + ry * 0.34), (x + rx, y + ry * 0.42)], INK, m)
    a.pose()


def burier_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, sing: float = 2, sway: float = 0, tails: float = 0) -> None:
    """검은 얼굴에 잿빛 주둥이. 더듬이 끝이 몽둥이처럼 굵다. sing은 벌린 입의 높이"""
    a.pose(rot, (x, y))
    for x1, y1 in ((-9 + sway, -10), (3 + sway, -13)):
        a.limb([(x - 1, y - 5), (x + x1 * 0.8, y + y1 * 0.8 - 1), (x + x1, y + y1)], [0.9, 0.8, 0.8], CHIT[1:], sep=INK, full=True)
        # 송장벌레의 더듬이 끝은 납작한 판이 겹친 부채꼴이다
        m = a.limb([(x + x1 - 2, y + y1 + 0.6), (x + x1 + 1.2, y + y1 - 0.6)], [1.4, 2.3], AMBER[1:], sep=INK, full=True)
        a.line([(x + x1 - 0.6, y + y1 - 4), (x + x1 + 0.6, y + y1 + 4)], AMBER[0], m)
    # 흰 머리띠의 매듭과 두 끝
    for dx, dy in ((12, -2 + tails), (11, 3 + tails)):
        a.limb([(x + 6, y - 3), (x + dx * 0.8, y + dy - 1), (x + dx, y + dy)], [1.4, 1.5, 1.2], NAPKIN, sep=INK, full=True)
    m = a.ell(x, y, 8, 7.2, CHIT, sep=INK, full=True, bias=0)
    a.limb([(x - 7.6, y - 4), (x, y - 5.2), (x + 7.6, y - 2.6)], [1.5] * 3, NAPKIN, clip=m, bias=0.1)
    a.line([(x - 7.6, y - 2.2), (x, y - 3.4), (x + 7.6, y - 0.8)], INK, m)
    a.ell(x - 3, y + 4.2 + sing * 0.3, 4.6, 2.8 + sing * 0.7, MUG, sep=INK, full=True, bias=0.05)
    a.ell(x - 3.2, y + 4.4 + sing * 0.4, 2.8, 0.9 + sing * 0.62, [RED[0]], sep=INK, full=True)
    if sing > 1.6:
        a.ell(x - 3, y + 4.6 + sing * 0.8, 1.6, sing * 0.3, [ROSE[1]])
    face(a, x - 2, y - 0.4, eyes, LG)
    a.pose()


def burier(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        bug_foot(a, (22, 37), (18, 40), (20, 43), True)
        bug_foot(a, (30, 38), (33, 40), (30, 43))
        shell(a, 33.6, 28 + b * 0.6, 34)
        thorax(a, (20, 28 + b), (23.6, 36.4))
        burier_head(a, 20, 19 + b, BUR_SHUT if b else BUR_EYE, sing=1 + b * 2.4, sway=b * 1.4, tails=-b * 1.6)
        handbell(a, 8, 28 + b, 10 - b * 20, 1.4 - b * 2.8)
        bug_arm(a, [(17, 29 + b), (13, 31.6 + b), (8, 28 + b)], r=1.7)
        bug_arm(a, [(26, 29 + b), (31, 34 + b), (25, 36.6 + b * 0.5)])
    elif f == 2:
        # 요령을 머리 위로 높이 쳐든다
        bug_foot(a, (22, 38), (17, 40), (17, 43), True)
        bug_foot(a, (32, 38), (37, 40), (35, 43))
        shell(a, 33, 32, 24)
        thorax(a, (21, 31), (24, 37.6))
        burier_head(a, 18, 25, BUR_MAD, 8, sing=0.4, sway=-1, tails=2)
        bug_arm(a, [(16, 33), (10, 36), (6, 31)], True)
        handbell(a, 36, 18, 190, 1.4, True)
        bug_arm(a, [(27, 32), (34, 28), (36, 18)])
    elif f == 3:
        # 요령을 휘둘러 치며 앞소리를 내지른다
        bug_foot(a, (32, 35), (39, 38), (43, 43), True)
        bug_foot(a, (28, 36), (24, 40), (23, 43))
        shell(a, 34, 24, 10)
        thorax(a, (23, 27), (29, 33))
        burier_head(a, 21, 18, BUR_MAD, -6, sing=5, sway=4, tails=-3)
        handbell(a, 18, 33, 76, -2.4, True)
        bug_arm(a, [(28, 28), (25, 35), (18, 33)])
    else:
        # 요령을 뒤집어써 머리가 울린다
        bug_foot(a, (26, 38), (18, 38), (13, 41), True)
        bug_foot(a, (32, 40), (26, 42), (20, 43))
        shell(a, 35, 31, 34)
        thorax(a, (24, 31), (27, 38))
        burier_head(a, 22, 24, BUR_OUCH, 6, sing=2.6, sway=0, tails=3)
        handbell(a, 23.4, 7.4, 6, None)
        bug_arm(a, [(19, 32), (10, 31), (6, 24)], True)
        bug_arm(a, [(30, 31), (39, 28), (42, 19)])
    a = finish(a, FOOT)
    if f == 1:
        dash(a, [(1, 34, 1, 38), (15, 37, 15, 40)], BRASS[3])
    elif f == 2:
        dash(a, [(26, 3, 28, 6), (45, 3, 43, 6), (46, 12, 44, 11)], BRASS[3])
    elif f == 3:
        dash(a, [(1, 24, 3, 27), (6, 23, 7, 26), (1, 43, 3, 42)], BRASS[3])
        dash(a, [(38, 6, 44, 5), (42, 10, 46, 10)])
    elif f == 4:
        for s in (-1, 1):
            q = [(22 + s * 10, 8), (22 + s * 12, 11), (22 + s * 11, 14)]
            a.limb(q, [0.6] * 3, [BRASS[3]], clip=~a._alpha())
        star(a, (3, 10), (41, 5))
    return a


# ---------------------------------------------------------------- 갈까마귀
JET = [NIGHT[0], HAIR[0], HAIR[1], STEEL[1]]
JET_FAR = [NIGHT[0], HAIR[0], HAIR[1]]
NAPE = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
POST = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
HIDE = [LACQ[0], LACQ[2], LACQ[3], LACQ[4]]

JAK_EYE = [
    "www..wwww",
    "wkw..wkkw",
    "wkw..wkkw",
    ".w....ww.",
]
JAK_BLINK = [
    ".www..www.",
    "w..w.w...w",
]
JAK_MAD = [
    "w.......w",
    "ww....www",
    "wkw..wkkw",
    "wkw..wkkw",
    ".w....ww.",
]
JAK_OUCH = [
    "ww.....ww",
    "..ww.ww..",
    "ww.....ww",
]


def letter(a: Big, x: float, y: float, rot: float = 0, k: float = 1, card: bool = False) -> None:
    """부고를 담은 검은 봉투. 흰 테와 붉은 봉인이 있어야 몸빛에 묻히지 않는다"""
    a.pose(rot, (0, 0), (x, y))
    w, h = 6 * k, 4.2 * k
    if card:
        a.poly([(-w + 2, -h - 4), (w - 2, -h - 4), (w - 2, 0), (-w + 2, 0)], IV[3], sep=INK, full=True)
        a.line([(-w + 4, -h - 2), (w - 4, -h - 2)], IV[1])
    # 기울면 선이 끊겨 톱니처럼 보이므로 테를 면 두 겹으로 낸다
    a.poly([(-w, -h), (w, -h), (w, h), (-w, h)], IV[2], sep=INK, full=True)
    m = a.poly([(-w + 1, -h + 1), (w - 1, -h + 1), (w - 1, h - 1), (-w + 1, h - 1)], HAIR[1])
    a.line([(-w + 1, -h + 1), (0, h * 0.3), (w - 1, -h + 1)], IV[1], m)
    a.stamp(0, h * 0.2, [(-1, 0), (0, 0), (0, -1), (-1, -1)], RED[2])
    a.stamp(0, h * 0.2, [(-1, -1)], RED[3])
    a.pose()


def pouch(a: Big, x: float, y: float, rot: float = 0, n: int = 3) -> None:
    """봉투가 삐져나온 가죽 가방"""
    a.pose(rot, (0, 0), (x, y))
    for i, (dx, d) in enumerate(((-3.4, -14), (3.4, 16), (0.4, 2))[:n]):
        c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
        for w, top, col, edge in ((3, -7, IV[2], INK), (2, -6, HAIR[1], None)):
            a.poly([(dx + u * c - v * s, -4 + u * s + v * c) for u, v in ((-w, 2), (-w, top), (w, top), (w, 2))], col, sep=edge, full=True)
        a.stamp(dx, -6.4, [(0, 0), (0, 1)], RED[2])
    m = a.puff(a.shape([(-7, -3.4), (7, -3.4), (7.6, 3), (5.4, 5.6), (-5.4, 5.6), (-7.6, 3)], False), HIDE, 4, sep=INK, full=True, bias=0.1)
    a.poly([(-7, -3.4), (7, -3.4), (4.6, 0.8), (-4.6, 0.8)], LACQ[2], sep=LACQ[0], full=True)
    a.line([(-6, -3), (6, -3)], LACQ[4], m)
    a.stamp(0, 1, [(-1, -1), (0, -1), (-1, 0), (0, 0)], BRASS[3])
    a.pose()


def postcap(a: Big, x: float, y: float, rot: float = 0) -> None:
    """챙이 앞으로 나온 배달부 모자"""
    a.pose(rot, (0, 0), (x, y))
    a.puff(a.shape([(-6, 0), (-7.6, -4.6), (0, -6.4), (8, -4.4), (6.4, 0.4)]), POST, 4, sep=INK, full=True, bias=0.12)
    a.limb([(-6.4, 0.2), (0, 0.8), (6.8, 0.2)], [1.3] * 3, [RED[1], RED[2]], sep=INK, full=True)
    a.limb([(-3, 1.8), (-7, 2), (-11, 3.2)], [1.4, 1.3, 0.7], [HAIR[0], HAIR[2], STEEL[2]], sep=INK, full=True)
    a.stamp(-1, -3.4, [(0, 0), (1, 0), (0, 1), (1, 1)], BRASS[3])
    a.pose()


def jackdaw_wing(a: Big, root: Pt, tips: Sequence[Pt], far: bool = False) -> None:
    c = JET_FAR if far else JET
    for i, t in enumerate(tips):
        mx, my = (root[0] + t[0]) / 2, (root[1] + t[1]) / 2
        a.limb([root, (mx, my), t], [3.2, 3, 0.9], c, sep=INK, full=True, bias=0.14)
    a.limb([root, ((root[0] * 2 + tips[0][0]) / 3, (root[1] * 2 + tips[0][1]) / 3)], [3.6, 3], c, sep=INK, full=True, bias=0.2)


def jackdaw_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, gape: float = 0, hat: tuple[float, float, float] = (0.6, -6.4, 0)) -> None:
    a.pose(rot, (x, y))
    a.ell(x + 5, y + 3, 6.6, 6.4, NAPE, sep=INK, full=True, bias=0.1)
    m = a.ell(x, y, 7.4, 6.8, JET, sep=INK, full=True, bias=0.1)
    # 뒤통수에서 목덜미까지 잿빛
    a.limb([(x + 6, y - 5), (x + 6.4, y + 1), (x + 3, y + 7)], [2.6, 3, 2.4], NAPE[:3], clip=m, bias=0)
    if gape:
        a.limb([(x - 5, y + 5), (x - 10, y + 5 + gape)], [2.2, 0.8], HORN[:3], sep=INK, full=True)
        a.poly([(x - 5, y + 3.4), (x - 11, y + 3.4), (x - 9, y + 4 + gape), (x - 5, y + 5.4)], RED[2])
    # 부리가 눈보다 낮아야 잿빛 부리에 흰자가 묻히지 않는다
    a.limb([(x - 5, y + 3.6), (x - 9.4, y + 3.8), (x - 12.8, y + 5)], [2.5, 1.9, 0.6], HORN, sep=INK, full=True, bias=0.16)
    face(a, x - 0.8, y, eyes, LG)
    hx, hy = a.at(x + hat[0], y + hat[1])
    a.pose()
    postcap(a, hx, hy, rot + hat[2])


def claw_b(a: Big, *feet: Pt) -> None:
    for x, y in feet:
        a.limb([(x + 1, y - 3), (x, y)], [1, 0.9], HORN[1:3], sep=INK, full=True)
        a.limb([(x + 0.6, y), (x - 2.4, y + 0.6)], [0.9, 0.7], HORN[1:3], sep=INK, full=True)


def jackdaw(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f * 2
        for x1, y1 in ((44, 27 + b), (43, 30 + b)):
            a.limb([(32, 23 + b), (x1, y1)], [3, 1.4], JET[:3], sep=INK, full=True)
        jackdaw_wing(a, (24, 18 + b), [(17, 5), (22, 3), (27, 5)] if f == 0 else [(9, 27), (11, 31), (15, 32)], True)
        claw_b(a, (18, 30 + b), (21, 31.6 + b))
        a.ell(27, 22 + b, 8.4, 8, JET, 20, sep=INK, full=True, bias=0.05)
        a.limb([(21, 19 + b), (27, 24 + b), (33, 27 + b)], [0.9] * 3, HIDE[1:], sep=INK, full=True)
        jackdaw_head(a, 18, 15 + b, JAK_BLINK if f else JAK_EYE)
        pouch(a, 30, 28 + b, 4 - f * 8)
        jackdaw_wing(a, (30, 18 + b), [(38, 3), (43, 7), (45, 13)] if f == 0 else [(44, 34), (46, 29), (46, 24)])
    elif f == 2:
        # 가방에서 봉투를 하나 꺼내 높이 든다
        for x1, y1 in ((45, 28), (43, 31)):
            a.limb([(33, 25), (x1, y1)], [3, 1.4], JET[:3], sep=INK, full=True)
        # 먼 날개를 턱 밑으로 뻗으면 수염처럼 뭉치므로 몸 뒤에 접어 둔다
        claw_b(a, (18, 31), (21.4, 33))
        a.ell(28, 24, 8.4, 8, JET, 10, sep=INK, full=True, bias=0.05)
        a.limb([(22, 21), (28, 26), (34, 29)], [0.9] * 3, HIDE[1:], sep=INK, full=True)
        jackdaw_head(a, 20, 18, JAK_MAD, 8)
        pouch(a, 32, 30, -4, 2)
        letter(a, 35, 6, 12)
        jackdaw_wing(a, (31, 21), [(36, 11), (40, 12), (44, 16)])
    elif f == 3:
        # 얼굴 앞에 봉투를 들이민다
        for x1, y1 in ((46, 17), (46, 21)):
            a.limb([(34, 21), (x1, y1)], [3, 1.4], JET[:3], sep=INK, full=True)
        jackdaw_wing(a, (30, 15), [(33, 3), (38, 3), (43, 6)], True)
        claw_b(a, (36, 31), (41, 30))
        a.ell(31, 21, 9.4, 7, JET, -10, sep=INK, full=True, bias=0.05)
        a.limb([(25, 21), (31, 24), (37, 25)], [0.9] * 3, HIDE[1:], sep=INK, full=True)
        jackdaw_head(a, 23, 15, JAK_MAD, -4, gape=3.4)
        pouch(a, 36, 28, -22, 2)
        letter(a, 8, 27, -6, 1.15, True)
        jackdaw_wing(a, (28, 23), [(15, 28), (17, 31), (21, 33)])
    else:
        # 가방이 뒤집혀 봉투가 쏟아진다
        for x1, y1 in ((45, 23), (44, 27)):
            a.limb([(33, 23), (x1, y1)], [3, 1.4], JET[:3], sep=INK, full=True)
        jackdaw_wing(a, (22, 20), [(8, 14), (7, 19), (10, 24)], True)
        claw_b(a, (20, 33), (26, 35))
        a.ell(27, 24, 8.6, 8, JET, 30, sep=INK, full=True, bias=0.05)
        a.limb([(22, 22), (28, 26), (34, 28)], [0.9] * 3, HIDE[1:], sep=INK, full=True)
        jackdaw_head(a, 22, 16, JAK_OUCH, 14, gape=3, hat=(1, -9, 14))
        pouch(a, 35, 30, 50, 1)
        jackdaw_wing(a, (31, 20), [(39, 7), (43, 10), (45, 15)])
    a = finish(a, FOOT)
    if f == 0:
        dash(a, [(4, 24, 7, 27), (3, 30, 7, 31)])
    elif f == 1:
        dash(a, [(36, 15, 37, 11), (41, 18, 43, 14)])
    elif f == 2:
        dash(a, [(25, 2, 27, 5), (45, 3, 43, 5)], BRASS[3])
    elif f == 3:
        dash(a, [(1, 13, 3, 16), (9, 12, 9, 15), (1, 38, 3, 36)], BRASS[3])
    elif f == 4:
        over(a, lambda c: letter(c, 8, 27.4, -24, 0.86))
        over(a, lambda c: letter(c, 19, 35.4, 12, 0.86))
        star(a, (2, 4))
    return a


MOBS: dict[str, Callable[[int], Big]] = {"hyena": hyena, "vulture": vulture, "burier": burier, "jackdaw": jackdaw}
AIR: dict[str, dict[int, tuple[int, int]] | tuple[int, int]] = {"jackdaw": (0, 16)}


def mob_rows() -> list[list[Cv]]:
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        check(name, sheet([row], 48, 48), air=AIR.get(name, (0, 0)))
        rows.append(row)
    return rows


# ================================================================ 웃는 하이에나
FW, FH, OX = 144, 128, 74
GROUND = FH - 3


class Quick(Big):
    """긴 곡선이 닿는 네모 안만 계산하는 캔버스. 결과는 Big과 같고, 큰 칸에서 열 배쯤 빠르다"""

    def _box(self, s: np.ndarray, pad: np.ndarray | float) -> tuple[slice, slice]:
        x0, x1 = int((s[:, 0] - pad).min()), int((s[:, 0] + pad).max()) + 2
        y0, y1 = int((s[:, 1] - pad).min()), int((s[:, 1] + pad).max()) + 2
        return slice(min(max(0, y0), self.h - 1), max(1, min(self.h, y1))), slice(min(max(0, x0), self.w - 1), max(1, min(self.w, x1)))

    def limb(self, pts: Sequence[Pt], radii: Sequence[float], ramp: Ramp, *args, clip: np.ndarray | None = None, fur: tuple[float, float] | None = None, **kw) -> np.ndarray:
        s = spline([(*self.at(*p), r) for p, r in zip(pts, radii, strict=True)])
        box = self._box(s, np.maximum(s[:, 2], 0.55) * (1 + (fur[0] if fur else 0)) + 3)
        whole = np.zeros((self.h, self.w), bool)
        b = Big(box[1].stop - box[1].start, box[0].stop - box[0].start)
        b.xx, b.yy, b.ang, b.piv, b.off = self.xx[box], self.yy[box], self.ang, self.piv, self.off
        b.cv.im = self.cv.im.crop((box[1].start, box[0].start, box[1].stop, box[0].stop))
        whole[box] = b.limb(pts, radii, ramp, *args, clip=None if clip is None else clip[box], fur=fur, **kw)
        self.cv.im.paste(b.cv.im, (box[1].start, box[0].start))
        return whole

    def wedge(self, pts: Sequence[Pt], w: float, end: float = 0.4) -> np.ndarray:
        n = len(pts) - 1
        s = spline([(*self.at(*p), w + (end - w) * i / n) for i, p in enumerate(pts)])
        box = self._box(s, np.maximum(s[:, 2], 0.72) + 2)
        whole = np.zeros((self.h, self.w), bool)
        d = np.hypot(self.xx[box][..., None] - s[:, 0], self.yy[box][..., None] - s[:, 1])
        whole[box] = (d <= np.maximum(s[:, 2], 0.72)).any(-1)
        return whole


KF = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
KF_FAR = [DIRT[0], DIRT[0], DIRT[1], DIRT[2]]
KBELLY = [DIRT[2], DIRT[3], DIRT[4], DIRT[5], PAPER[3]]
KMUZ = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
KMANE = [HAIR[0], LACQ[0], LACQ[1], LACQ[2], LACQ[3]]
KH = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IV[3]]
KH_FAR = [DIRT[2], PAPER[0], PAPER[1], PAPER[2]]
KSTRAW = [DIRT[1], BRASS[1], BRASS[2], BRASS[3]]
CLAW = [IV[1], IV[2], IV[3]]

KE = {**LG, "d": DIRT[1], "e": DIRT[5]}
E_COLD = [
    "kkkkkkk...kkkkkkkkk",
    ".kkkkkk..kkkkkkkkk.",
    ".kddddk..kdddddddk.",
    ".kddddk..kdddddddk.",
    ".kkkkkk..kkkkkkkkk.",
    ".kwkkwk..kwwkkwwwk.",
    "..kwwk....kwwwwwk..",
    "..dkkd....dkkkkkd..",
    "...dd.......ddd....",
]
E_LID = [
    "kkkkkkk...kkkkkkkkk",
    ".kkkkkk..kkkkkkkkk.",
    "..eeee....eeeeeee..",
    ".eeeeee..eeeeeeeee.",
    ".keeeek..keeeeeeek.",
    "..kkkk....kkkkkkk..",
    "...dd.......ddd....",
]
E_FIX = [
    "kkkk...........kkkk",
    "kkkkkkk.....kkkkkkk",
    "..kkkkkk...kkkkkkkk",
    ".kwwwwwk...kwwwwwwk",
    ".kwykkwk...kwykkwwk",
    ".kwkkkwk...kwkkkwwk",
    ".kwwwwwk...kwwwwwwk",
    "..kkkkk.....kkkkkk.",
]
E_JOY = [
    "...kkk.......kkkk...",
    "..kkkkk.....kkkkkk..",
    ".kkeeekk...kkeeeekk.",
    "kkeeeeekk.kkeeeeeekk",
    "keeeeeeek.keeeeeeeek",
]
E_PAIN = [
    "kkk..........kkk",
    "kkkkk......kkkkk",
    "..kkkkk..kkkkk..",
    "....kkk..kkk....",
    "..kkkkk..kkkkk..",
    "kkkkk......kkkkk",
    "kkk..........kkk",
]


def lay(a: Big, x: float, y: float, rows: Sequence[str]) -> None:
    """고개가 기울어도 눈 모양은 흐트러지지 않게 가운데만 옮겨 찍는다"""
    cx, cy = a.ip(x, y)
    a.cv.grid(cx - len(rows[0]) // 2, cy - len(rows) // 2, rows, KE)


def blotch(a: Big, m: np.ndarray, seed: int, gap: int = 9, r: float = 2.3) -> None:
    """몸에 흩어진 얼룩. 외곽선에 붙으면 뭉개져 보이므로 안쪽에만 찍는다"""
    q = np.pad(m, 2)
    core = m.copy()
    for j, i in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        core &= np.roll(q, (j, i), (0, 1))[2:-2, 2:-2]
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(m)
    s = np.zeros_like(m)
    for j, y in enumerate(range(int(ys.min()), int(ys.max()) + 1, gap)):
        for x in range(int(xs.min()) + (j % 2) * gap // 2, int(xs.max()) + 1, gap):
            cx, cy = x + rng.uniform(-2, 2), y + rng.uniform(-2, 2)
            u, v = r * rng.uniform(0.75, 1.25), r * rng.uniform(0.6, 1)
            s |= np.hypot((a.xx - cx) / u, (a.yy - cy) / v) <= 1
    paint(a, s & core, HAIR[0])
    paint(a, s & core & ~np.roll(s, 1, 0), LACQ[0])


def weave(a: Big, m: np.ndarray, ramp: Ramp) -> None:
    """성글게 짠 베의 올"""
    a.tone(m & (a.xx % 4 == 0) & ((a.yy + (a.xx // 4) * 2) % 4 < 2), ramp, -1)


def twine(a: Big, pts: Sequence[Pt], w: float = 2.2) -> None:
    m = a.limb(pts, [w] * len(pts), KSTRAW, sep=INK, full=True)
    paint(a, m & ((a.xx + a.yy).astype(int) % 4 == 0), DIRT[1])


# ---------------------------------------------------------------- 제사상에서 집어 온 것들
def yugwa(a: Big, x: float, y: float, rot: float = 0, pink: bool = False) -> None:
    """튀밥을 입힌 길쭉한 유과"""
    m = a.ell(x, y, 5.6, 3.9, [ROSE[1], ROSE[2], P["glow"][0], IV[3]] if pink else [IV[1], IV[2], IV[3], WHITE], rot, sep=INK, full=True, bias=0.12)
    rng = np.random.default_rng(int(x * 3 + y))
    paint(a, m & (rng.random(m.shape) < 0.12), ROSE[1] if pink else PAPER[1])


def gotgam(a: Big, x: float, y: float, rot: float = 0) -> None:
    """흰 분이 앉은 납작한 곶감"""
    a.ell(x, y, 5, 4.6, [LACQ[1], LACQ[3], FOX[1], FOX[2]], rot, sep=INK, full=True, bias=0.05)
    a.stamp(x, y, [(-3, -1), (-2, -2), (1, 2), (2, 0), (-1, 1)], IV[3])
    a.stamp(x, y, [(0, 0), (1, 0), (0, -1), (-1, 0), (0, 1)], LACQ[0])


def treats(a: Big, pts: Sequence[Pt], n: int = 7, jig: float = 0) -> None:
    """염주처럼 꿴 유과와 곶감"""
    a.limb(pts, [0.9] * len(pts), RED[1:3], sep=INK, full=True)
    s = spline(pts, 30)
    for i in range(n):
        t = 0.05 + 0.9 * i / (n - 1)
        k = int(t * (len(s) - 1))
        (x0, y0), (x1, y1) = s[max(0, k - 4)], s[min(len(s) - 1, k + 4)]
        d = math.degrees(math.atan2(y1 - y0, x1 - x0))
        x, y = s[k][0], s[k][1] + (jig if i % 2 else -jig)
        if i % 2:
            gotgam(a, x, y, d)
        else:
            yugwa(a, x, y, d + 80, i % 4 == 0)


def bowl(a: Big, x: float, y: float, k: float = 1, rot: float = 0, rice: float = 0, front: bool = False) -> None:
    """놋그릇. (x, y)는 아가리의 가운데. rice는 담긴 밥의 높이, front면 앞면만 그려 속에 든 것을 가린다"""
    a.pose(rot, (0, 0), (x, y))
    w = 15 * k
    G = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
    a.limb([(-w * 0.42, 14 * k), (w * 0.42, 14 * k)], [2.2 * k, 2.2 * k], G[:3], sep=INK, full=True)
    if not front:
        a.ell(0, 0, w, 4.4 * k, [BRASS[0], BRASS[0], BRASS[1]], sep=INK, full=True)
    if rice:
        m = a.ell(0, 0, w * 0.9, rice, [IV[1], IV[2], IV[3], WHITE], sep=INK, full=True, bias=0.1)
        rng = np.random.default_rng(6)
        paint(a, m & (rng.random(m.shape) < 0.1), IV[1])
    m = a.puff(a.shape([(-w, 0), (-w * 0.5, 3.4 * k), (w * 0.5, 3.4 * k), (w, 0), (w * 0.94, 6 * k), (w * 0.6, 12.6 * k), (-w * 0.6, 12.6 * k), (-w * 0.94, 6 * k)]), G, 7 * k, sep=INK, full=True, bias=0.08)
    a.line([(-w * 0.9, 5.4 * k), (-w * 0.4, 8 * k), (w * 0.4, 8 * k), (w * 0.9, 5.4 * k)], BRASS[1], m)
    a.limb([(-w * 0.7, 5 * k), (-w * 0.5, 10 * k)], [1, 0.8], [WHITE], clip=m)
    a.pose()


# ---------------------------------------------------------------- 몸
def kpaw(a: Big, x: float, y: float, deg: float, far: bool = False, spread: float = 26, ln: float = 6, r: float = 6.4) -> None:
    c = KMUZ[:3] if far else KMUZ
    clip = a.yy < GROUND
    for t in (-spread * 1.5, -spread * 0.5, spread * 0.5, spread * 1.5):
        p, q = polar((x, y), deg + t, r + ln - 3), polar((x, y), deg + t, r + ln + 1.6)
        a.limb([p, q], [1.6, 0.5], CLAW, sep=INK, full=True, clip=clip)
        a.limb([(x, y), polar((x, y), deg + t, r + ln - 3)], [3, 2.6], c, sep=INK, full=True, clip=clip, bias=0.05)
    a.ell(x, y, r, r * 0.92, c, sep=INK, full=True, clip=clip, bias=0.08)


def karm(a: Big, sh: Pt, el: Pt, hd: Pt, deg: float, far: bool = False, spread: float = 26, ln: float = 6, seed: int = 4) -> None:
    c = KF_FAR if far else KF
    kpaw(a, *hd, deg, far, spread, ln)
    f = a.limb([el, hd], [7, 5], c, sep=INK, full=True, bias=0.04)
    m = a.limb([sh, el], [9.4, 7.2], c, sep=INK, full=True, bias=0.04)
    a.ell(*el, 6.6, 6.4, c, clip=m | f, bias=0.04)
    if not far:
        blotch(a, m | f, seed, 8, 2)
    # 손목 쪽으로 갈수록 검어진다
    a.limb([(el[0] * 0.3 + hd[0] * 0.7, el[1] * 0.3 + hd[1] * 0.7), hd], [6, 6], KMUZ[:3] if far else KMUZ, clip=f, bias=0.05)


def kleg(a: Big, hip: Pt, knee: Pt, ankle: Pt, far: bool = False, kick: float = 0, r: float = 12) -> None:
    """삼베 잠방이를 입은 다리. kick이면 발끝이 들린다"""
    c, h = (KF_FAR, KH_FAR) if far else (KF, KH)
    x, y = ankle
    clip = a.yy < GROUND
    d = 180 - kick
    q = polar((x, y), d, 9)
    for t in (-22, 0, 22):
        p = polar(q, d + t, 4)
        a.limb([p, polar(p, d + t * 0.6 + 14, 3.6)], [1.8, 0.8], CLAW, sep=INK, full=True, clip=clip)
    m = a.limb([(x + 2, y), q], [4.6, 5.4], KMUZ[:3] if far else KMUZ, sep=INK, full=True, clip=clip, bias=0.06)
    for t in (-26, 20):
        a.line([polar(q, d + t, 1), polar(q, d + t, 5)], INK, m)
    a.limb([knee, (x, y)], [7, 4.8], c, sep=INK, full=True, clip=clip)
    m = a.limb([hip, knee], [r, r * 0.76], h, sep=INK, full=True, clip=clip, bias=-0.04)
    weave(a, m, h)
    a.fold([(hip[0] - 2, hip[1]), ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2 + 2), knee], m, h, 1.2)


def torso(a: Big, pts: Sequence[Pt], rr: Sequence[float], pale: Sequence[tuple[Pt, float, float]], ribs: Pt | None = None) -> np.ndarray:
    m = a.limb(pts, rr, KF, sep=INK, full=True, bias=-0.02, clip=a.yy < GROUND)
    blotch(a, m, 7, 10, 2.6)
    for (x, y), rx, ry in pale:
        a.ell(x, y, rx, ry, KBELLY, clip=m, sep=KF[1], full=True, bias=0)
    if ribs:
        # 홀쭉하게 꺼진 배와 드러난 갈비 골
        x, y = ribs
        for i in range(3):
            a.line([(x - 9 + i * 2, y + i * 6), (x - 2 + i * 2, y + 2 + i * 6), (x + 5 + i, y - 1 + i * 6)], DIRT[2], m)
    return m


def gown(a: Big, pts: Sequence[Pt], folds: Sequence[Sequence[Pt]], hem: Sequence[Pt] = (), far: bool = False) -> np.ndarray:
    """어깨에 걸친 삼베 두루마기. hem을 주면 그 선을 따라 풀린 올이 늘어진다"""
    c = KH_FAR if far else KH
    if hem:
        rng = np.random.default_rng(12)
        s = spline(hem, 16)
        for i in range(0, len(s), 5):
            x, y = s[i]
            a.limb([(x, y - 1), (x + rng.uniform(-1.4, 1.4), y + rng.uniform(2, 5))], [1.5, 0.6], c[1:], sep=INK, full=True, clip=a.yy < GROUND)
    m = a.shape(pts) & (a.yy < GROUND)
    a.puff(m, c, 12, sep=INK, full=True, bias=0)
    weave(a, m, c)
    for f in folds:
        a.fold(f, m, c, 1.5)
    return m


def loose_sleeve(a: Big, pts: Sequence[Pt], r: Sequence[float] = (6.4, 8.4, 10.4)) -> None:
    """팔을 꿰지 않아 빈 채로 늘어진 소매"""
    q = spline([(*p, w) for p, w in zip(pts, r)], 14)
    (x0, y0, _), (x1, y1, w) = q[-6], q[-1]
    n = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    d = (a.xx - x1) * ux + (a.yy - y1) * uy
    m = a.limb(pts, r, KH, sep=INK, full=True, clip=d < 1.4, bias=0.02)
    weave(a, m, KH)
    a.fold([pts[0], ((pts[0][0] + pts[1][0]) / 2 - 2, (pts[0][1] + pts[1][1]) / 2), (pts[1][0] + 1, pts[1][1]), (x1 - uy * 2, y1 + ux * 2)], m, KH, 1.3)
    # 속이 나뭇빛이면 통나무로 읽힌다. 어두운 삼베 안감에 접어 박은 단을 붙인다
    paint(a, m & (np.abs(d + 5) < 0.6), PAPER[0])
    rot = math.degrees(math.atan2(-ux, uy))
    a.ell(x1, y1, w, 3, [PAPER[2]], rot, sep=INK, full=True)
    a.ell(x1, y1 + 0.4, w - 1.6, 1.7, [DIRT[0], DIRT[2]], rot)


def ktail(a: Big, pts: Sequence[Pt]) -> None:
    a.limb(pts, list(np.interp(np.linspace(0, 1, len(pts)), [0, 0.5, 0.8, 1], [3.4, 4, 6, 0.6])), KF, sep=INK, full=True, tip=(KMANE, 0.5), fur=(0.2, 14), clip=a.yy < GROUND)


def crest(a: Big, edge: Sequence[Pt], out: Pt, ln: float = 14, step: int = 7, seed: int = 5) -> None:
    """목에서 등으로 곤두선 갈기. 뒤에서부터 깔아 앞의 털이 위로 온다"""
    rng = np.random.default_rng(seed)
    s = spline(edge, 20)
    for i in range(len(s) - 1, -1, -step):
        x, y = s[i]
        # 등으로 갈수록 짧고 가늘어야 끝이 지느러미처럼 잘려 보이지 않는다
        t = 1 - 0.5 * i / len(s)
        g = ln * rng.uniform(0.7, 1.25) * t
        k = rng.uniform(-0.3, 0.3)
        # 고슴도치의 가시로 보이지 않게 뿌리는 서고 끝은 뒤로 눕힌다
        ox, oy = out[0] - k * out[1], out[1] + k * out[0]
        tip = (x + ox * g + 9 * t, y + oy * g * 0.8 + 2 + 3 * (1 - t))
        a.limb([(x, y), (x + ox * g * 0.6 + 1, y + oy * g * 0.75), tip], [5 * t, 3.4 * t, 0.5], KMANE, sep=LACQ[0], full=True, bias=0.12)


# ---------------------------------------------------------------- 머리
def fangs(a: Big, m: np.ndarray, pitch: int = 6) -> None:
    """맞물린 이빨. 칸마다 위아래의 한가운데를 따라 톱니 금을 긋는다"""
    paint(a, m, IV[3])
    for x in range(a.w):
        ys = np.nonzero(m[:, x])[0]
        if len(ys) < 3:
            continue
        top, low = int(ys.min()), int(ys.max())
        half = (low - top) / 2
        z = (abs((x % pitch) - pitch / 2) - pitch / 4) * min(1.5, half * 0.32)
        c = math.floor((top + low) / 2 + z + 0.5)
        col = np.zeros_like(m)
        col[c, x] = True
        paint(a, col & m, INK)
        col = np.zeros_like(m)
        col[c + 1 : low + 1, x] = True
        paint(a, col & m, IV[2])
        a.cv.px(x, top, WHITE) if m[top, x] and half > 2 else None


def king_head(a: Big, x: float, y: float, rot: float, eyes: Sequence[str], mouth: str = "grin", sniff: bool = False, full: bool = False) -> None:
    """넓고 짧은 주둥이와 둥근 귀. (x, y)는 두개골의 가운데"""
    a.pose(rot, (x, y))
    # 이마에서 뒷목으로 넘어가는 갈기
    a.limb([(x + 6, y - 12), (x + 17, y - 2), (x + 13, y + 12)], [9, 13, 8], KMANE, sep=INK, full=True)
    fluff(a, [
        ((x + 8, y - 12), (x + 36, y - 17), 5), ((x + 12, y - 6), (x + 41, y - 5), 5.4), ((x + 13, y), (x + 40, y + 6), 5.4), ((x + 12, y + 6), (x + 36, y + 17), 5.4),
        ((x + 10, y + 10), (x + 28, y + 26), 5), ((x + 5, y + 12), (x + 17, y + 30), 4.6),
    ], KMANE, 0.16, 0.05, LACQ[0])
    # 두 귀 사이에서 앞으로 쏟아진 앞머리
    fluff(a, [((x + 6, y - 13), (x + 14, y - 31), 4.6), ((x + 1, y - 13), (x + 2, y - 30), 4.6), ((x - 3, y - 13), (x - 10, y - 25), 4)], KMANE, -0.22, 0.05)
    far = a.ell(x - 13, y - 15, 6.6, 7.6, KF_FAR, rot=-14, sep=INK, full=True)
    a.ell(x - 13.4, y - 14, 3.4, 4.4, [HAIR[0], HAIR[1]], clip=far)
    gape = {"laugh": 19, "yelp": 12, "roar": 15}.get(mouth, 0)
    if gape:
        low = (x - 20, y + 11 + gape)
        a.limb([(x + 5, y + 10), (x - 7, y + 12 + gape * 0.66), low], [9, 7, 5.6], KMUZ, sep=INK, full=True)
        g = a.shape([(x - 28, y + 8), (x - 12, y + 7), (x + 7, y + 3), (x + 9, y + 8), (x + 1, y + 12 + gape * 0.3), (x - 7, y + 10 + gape * 0.7), (low[0] + 2, low[1] - 3), (low[0] - 4, low[1] - 4)], False)
        a._sep(g, INK, True)
        paint(a, g, RED[0])
        a.limb([(x - 1, y + 12 + gape * 0.22), (x - 10, y + 9 + gape * 0.58), (low[0] + 3, low[1] - 5)], [4.4, 4.6, 3.6], ROSE, clip=g, bias=0.12)
        for t, h in ((0.0, 6), (0.24, 3.4), (0.46, 3.4), (0.68, 3)):
            bx, by = low[0] - 1 + 17 * t, low[1] - 3 - gape * 0.42 * t
            a.poly([(bx - 1.8, by), (bx + 1.8, by), (bx, by - h)], WHITE)
    skull = a.shape([(x - 16, y - 2), (x - 13, y - 13), (x - 2, y - 17), (x + 10, y - 15), (x + 18, y - 5), (x + 19, y + 7), (x + 11, y + (14 if gape else 17)), (x - 2, y + (12 if gape else 19)), (x - 12, y + (9 if gape else 15))])
    a.puff(skull, KF, 12, sep=INK, full=True, bias=0.12)
    blotch(a, skull & (a.xx > a.at(x + 4, y)[0]), 15, 8, 1.9)
    muz = a.shape([(x - 4, y - 5), (x - 16, y - 5), (x - 26, y - 5), (x - 31, y), (x - 30, y + 8), (x - 25, y + (9 if gape else 15)), (x - 12, y + (9 if gape else 18)), (x + 1, y + (7 if gape else 16)), (x + 4, y + 5)])
    a.puff(muz, KMUZ, 9, sep=HAIR[0], full=True, bias=0.04)
    # 콧등까지 내려온 누런 털
    a.limb([(x + 4, y - 7), (x - 9, y - 5), (x - 20, y - 5)], [7.4, 5.4, 2], KF, clip=muz | skull, bias=0.2)
    for i, j in ((-24, 4), (-20, 6), (-17, 3)):
        a.stamp(x + i, y + j, [(0, 0)], ROCK[4])
    n = 1.25 if sniff else 1
    a.ell(x - 29, y - 4, 5.2 * n, 4.2 * n, [INK, HAIR[0], HAIR[1]], sep=INK, full=True)
    a.stamp(x - 32, y - 7, [(0, 0), (1, 0), (2, 0), (0, 1)], STEEL[3])
    if sniff:
        # 벌름거리는 콧구멍
        a.ell(x - 31, y - 2.4, 1.8, 1.5, [ROSE[0]])
        a.ell(x - 26, y - 2.4, 1.8, 1.5, [ROSE[0]])
    if mouth == "grin":
        g = a.shape([(x - 29, y + 6.4), (x - 18, y + 7), (x - 6, y + 6), (x + 6, y + 1), (x + 15, y - 8), (x + 14.6, y - 1), (x + 9, y + 8), (x - 2, y + 14.4), (x - 15, y + 16), (x - 26, y + 13)]) & (muz | skull)
        a._sep(g, INK, True)
        fangs(a, g)
        a.line([(x + 13, y - 11), (x + 17.4, y - 8)], INK)
    elif mouth == "chew":
        for d in (0, 0.8):
            a.line([(x - 26, y + 9 + d), (x - 12, y + 10.4 + d), (x, y + 6 + d), (x + 8, y - 1 + d)], INK)
    else:
        for t, h in ((0.0, 7), (0.17, 3.6), (0.33, 3.6), (0.5, 5), (0.68, 3.4), (0.84, 3)):
            bx, by = x - 26 + 29 * t, y + 8 - t * 1.6
            a.poly([(bx - 2, by), (bx + 2, by), (bx, by + h)], WHITE)
        a.line([(x + 6, y + 3), (x + 12, y - 4)], INK)
    # 볼에 붙은 부스러기
    if full:
        a.stamp(x - 4, y + 3, [(0, 0), (1, 0), (0, 1), (6, -3), (-8, 1), (-7, 1)], WHITE)
    ear = a.ell(x + 12, y - 17, 8.6, 9.2, KF, rot=12, sep=INK, full=True, bias=0.12)
    a.ell(x + 12, y - 15.6, 5.4, 6.4, [ROSE[0], ROSE[0], ROSE[1]], rot=12, clip=ear)
    a.ell(x + 12.6, y - 13, 3, 4.4, [HAIR[1]], rot=12, clip=ear)
    lay(a, x - 7, y - 7, eyes)
    a.pose()


def lean(name: str) -> Big:
    """홀쭉한 모습"""
    a = Quick(FW, FH)
    b = 1 if name == "breathe" else 0
    if name in ("idle", "breathe"):
        ktail(a, [(104, 104), (116, 104), (125, 98 - b), (129, 86 - b * 3)])
        kleg(a, (78, 100), (68, 108), (72, 119.4), True)
        karm(a, (58, 68 + b), (42, 84 + b), (33, 96 - b * 3), 150, True, 20, 3)
        bowl(a, 24, 82 - b * 3, 0.9, 14 - b * 12)
        crest(a, [(62, 34 + b), (78, 32 + b), (94, 42 + b)], (0.35, -0.95), 13)
        torso(a, [(66, 60 + b), (75, 80 + b), (84, 96)], [19, 10.6, 13], [((62, 78 + b), 14, 26)], (70, 78 + b))
        kleg(a, (90, 101), (86, 109), (92, 119.4))
        twine(a, [(68, 94), (80, 98), (99, 94)])
        # 꼬르륵거리는 빈 배를 만지는 손. 홀쭉한 허리가 드러나야 배부른 모습과 갈린다
        karm(a, (92, 64 + b), (97, 84 + b), (80, 88 + b * 2), 178, False, 24, 3)
        gown(a, [(58, 50 + b), (68, 39 + b), (84, 36 + b), (100, 46 + b), (111, 66 + b), (117, 92), (119, 111), (108, 114), (98, 110), (92, 92), (88, 76 + b), (78, 64 + b), (64, 60 + b)],
             [[(96, 56), (106, 80), (110, 112)], [(88, 60), (98, 86), (103, 112)]], [(118, 108), (108, 113), (99, 110)])
        loose_sleeve(a, [(90, 56 + b), (96 + b, 74 + b), (97 + b * 5, 92)])
        treats(a, [(56, 58 + b), (52, 70 + b), (62, 79 + b), (75, 73 + b), (81, 60 + b)], 7, b * 0.8)
        king_head(a, 46, 43 + b * 2, 0, E_LID if b else E_COLD)
    elif name == "ready":
        # 냄새를 맡고 목을 길게 뺀다
        ktail(a, [(108, 98), (120, 94), (127, 82), (124, 68)])
        kleg(a, (92, 98), (82, 108), (86, 119.4), True)
        karm(a, (62, 78), (46, 90), (40, 106), 230, True, 20, 4)
        crest(a, [(66, 46), (84, 42), (102, 54)], (0.35, -0.95), 16)
        torso(a, [(66, 72), (80, 84), (94, 96)], [19, 14, 14], [((66, 90), 16, 18)], (72, 88))
        kleg(a, (100, 101), (98, 109), (106, 119.4))
        twine(a, [(80, 100), (92, 104), (108, 94)])
        karm(a, (72, 80), (60, 98), (44, 98), 190, False, 26, 5)
        gown(a, [(56, 62), (68, 50), (86, 46), (104, 56), (117, 74), (125, 96), (128, 112), (116, 114), (106, 104), (100, 90), (92, 80), (80, 74), (64, 72)],
             [[(100, 64), (113, 86), (119, 112)], [(92, 66), (106, 90), (111, 108)]], [(127, 110), (117, 113), (107, 105)])
        loose_sleeve(a, [(94, 66), (104, 82), (104, 100)])
        treats(a, [(54, 72), (52, 86), (64, 92), (77, 86), (82, 72)], 6)
        king_head(a, 44, 56, 14, E_FIX, "grin", True)
    elif name == "strike":
        # 몸을 던져 앞발로 내리친다
        ktail(a, [(116, 88), (127, 84), (133, 72), (129, 60)])
        kleg(a, (104, 90), (108, 104), (120, 119.4), True)
        karm(a, (74, 64), (92, 42), (98, 24), 80, True, 30, 5)
        crest(a, [(68, 40), (84, 36), (102, 42)], (0.45, -0.9), 16)
        torso(a, [(70, 68), (86, 78), (102, 88)], [19, 15, 14], [((74, 86), 15, 16)], (78, 84))
        kleg(a, (98, 94), (86, 106), (88, 119.4))
        twine(a, [(88, 98), (100, 100), (113, 84)])
        gown(a, [(62, 52), (76, 40), (94, 36), (112, 38), (128, 34), (136, 44), (132, 58), (122, 70), (108, 74), (94, 70), (78, 66)],
             [[(90, 46), (110, 52), (132, 46)], [(92, 58), (110, 64), (126, 58)]], [])
        loose_sleeve(a, [(102, 50), (116, 60), (130, 74)], (6.4, 7.4, 7.4))
        treats(a, [(62, 72), (58, 86), (72, 93), (86, 84), (88, 70)], 6)
        king_head(a, 50, 50, -6, E_FIX, "roar")
        karm(a, (74, 72), (56, 94), (29, 112), 200, False, 30, 8)
    elif name == "cast":
        # 배를 잡고 뒤로 넘어갈 듯 웃는다
        ktail(a, [(104, 106), (118, 108), (129, 102), (134, 90)])
        kleg(a, (78, 102), (62, 100), (52, 106), True, 40)
        crest(a, [(88, 40), (102, 44), (112, 56)], (0.75, -0.66), 15)
        torso(a, [(82, 62), (82, 80), (88, 98)], [19, 14, 14], [((74, 82), 13, 24)], (76, 78))
        kleg(a, (92, 103), (88, 110), (94, 119.4))
        twine(a, [(73, 97), (86, 101), (102, 95)])
        karm(a, (70, 70), (56, 82), (70, 90), -10, True, 22, 3)
        gown(a, [(80, 50), (92, 42), (106, 46), (118, 60), (126, 80), (130, 104), (126, 114), (114, 112), (106, 96), (100, 80), (94, 70), (84, 62)],
             [[(108, 60), (118, 82), (122, 112)], [(100, 62), (110, 86), (115, 110)]], [(129, 108), (122, 114), (112, 109)])
        loose_sleeve(a, [(106, 58), (118, 72), (127, 88)], (6.4, 7.6, 8))
        treats(a, [(66, 64), (64, 74), (76, 80), (90, 74), (94, 62)], 6, 1.6)
        karm(a, (96, 72), (100, 88), (82, 91), 180, False, 22, 3)
        # 배꼽을 잡고 웃을 때도 눈은 웃지 않는다. 눈까지 웃는 것은 먹을 때뿐이다
        king_head(a, 70, 40, 32, E_COLD, "laugh")
    elif name == "hurt":
        ktail(a, [(106, 106), (120, 107), (130, 100), (131, 88)])
        kleg(a, (80, 102), (62, 106), (50, 102), True, 58)
        karm(a, (66, 66), (48, 72), (34, 60), 120, True, 32, 6)
        crest(a, [(82, 38), (98, 40), (110, 52)], (0.6, -0.8), 17)
        torso(a, [(80, 62), (82, 80), (90, 98)], [19, 14, 14], [((74, 82), 13, 24)], (75, 78))
        kleg(a, (94, 103), (90, 110), (98, 119.4))
        twine(a, [(74, 96), (88, 101), (104, 95)])
        gown(a, [(74, 50), (88, 41), (104, 45), (117, 58), (127, 78), (133, 98), (130, 110), (118, 110), (108, 96), (100, 80), (92, 70), (80, 62)],
             [[(106, 58), (118, 80), (126, 108)], [(98, 62), (110, 84), (116, 106)]], [(132, 102), (126, 110), (114, 106)])
        loose_sleeve(a, [(104, 56), (118, 66), (130, 70)], (6.4, 7.6, 7.4))
        treats(a, [(62, 62), (56, 72), (68, 82), (84, 76), (92, 62)], 6, 2.4)
        king_head(a, 66, 43, 16, E_PAIN, "yelp")
        karm(a, (94, 72), (110, 82), (122, 70), 60, False, 32, 6)
    else:
        # 그릇에 머리를 박고 먹는다
        ktail(a, [(112, 94), (124, 88), (130, 76), (125, 64)])
        kleg(a, (96, 102), (82, 110), (84, 119.4), True)
        crest(a, [(74, 58), (90, 54), (108, 64)], (0.4, -0.92), 15)
        torso(a, [(72, 84), (88, 88), (102, 98)], [18, 15, 14], [((78, 100), 14, 12)])
        kleg(a, (106, 103), (100, 110), (110, 119.4))
        twine(a, [(90, 104), (102, 106), (116, 95)])
        gown(a, [(62, 74), (74, 62), (92, 58), (110, 66), (122, 82), (130, 100), (132, 113), (120, 116), (110, 106), (104, 94), (94, 88), (80, 86), (66, 84)],
             [[(104, 74), (117, 94), (124, 114)], [(94, 74), (110, 96), (115, 110)]], [(131, 111), (121, 115), (111, 107)])
        loose_sleeve(a, [(98, 76), (106, 90), (104, 104)])
        bowl(a, 33, 97, 1.75, 0, 12)
        king_head(a, 56, 81, -30, E_JOY, "chew")
        bowl(a, 33, 97, 1.75, 0, 0, True)
        # 뺏길세라 그릇을 끌어안은 팔
        karm(a, (78, 92), (76, 108), (59, 110), 180, False, 22, 5)
    plug(a, 4)
    a = finish(a, GROUND)
    flourish(a, name)
    return a


def paunch(a: Big, x: float, y: float, rx: float, ry: float, rot: float = 0) -> None:
    """산처럼 부푼 배"""
    clip = a.yy < GROUND
    m = a.ell(x, y, rx, ry, KF, rot, sep=INK, full=True, bias=0, clip=clip)
    blotch(a, m, 7, 10, 2.8)
    p = a.ell(x - rx * 0.2, y + ry * 0.08, rx * 0.78, ry * 0.88, KBELLY, rot, clip=m, sep=KF[1], full=True, bias=0.1)
    nx, ny = x - rx * 0.4, y + ry * 0.34
    a.line([(nx - 2, ny - 2), (nx + 2, ny + 2)], DIRT[1], p)
    a.line([(nx - 2, ny + 2), (nx + 2, ny - 2)], DIRT[1], p)
    a.line([(x - rx * 0.7, y + ry * 0.62), (x - rx * 0.3, y + ry * 0.76), (x + rx * 0.2, y + ry * 0.74)], DIRT[3], p)


def stuffed(name: str) -> Big:
    """실컷 먹어 배가 부른 모습"""
    a = Quick(FW, FH)
    b = 1 if name == "breathe" else 0
    if name in ("idle", "breathe"):
        ktail(a, [(108, 108), (120, 108), (129, 101 - b), (132, 90 - b * 3)])
        kleg(a, (60, 108), (50, 111), (50, 119.4), True, r=11)
        crest(a, [(66, 34 + b), (82, 32 + b), (98, 42 + b)], (0.35, -0.95), 13)
        gown(a, [(62, 48 + b), (72, 38 + b), (88, 36 + b), (104, 46 + b), (116, 66 + b), (123, 90), (125, 111), (114, 115), (100, 112), (92, 90), (84, 60)],
             [[(104, 58), (114, 84), (118, 114)]], [(124, 108), (114, 114), (102, 112)])
        paunch(a, 70 - b, 87 + b * 0.6, 34 + b * 2.4, 29)
        kleg(a, (92, 109), (90, 112), (96, 119.4), r=11)
        twine(a, [(50, 107), (68, 114), (88, 111), (101, 100)])
        karm(a, (90, 62 + b), (101, 80 + b), (86, 88 + b), 180, False, 24, 4)
        gown(a, [(80, 46 + b), (92, 42 + b), (103, 50 + b), (109, 64 + b), (106, 74 + b), (96, 74 + b), (84, 66 + b), (78, 56 + b)], [[(92, 50), (98, 62), (100, 74)]])
        loose_sleeve(a, [(102, 60 + b), (112 + b, 76 + b), (114 + b * 5, 94)], (6.4, 7.4, 8))
        treats(a, [(60, 60 + b), (58, 70 + b), (70, 78 + b), (84, 72 + b), (88, 60 + b)], 6, b * 0.8)
        king_head(a, 50, 42 + b * 2, 2, E_LID if b else E_COLD, full=True)
        karm(a, (48, 70 + b), (29, 80 + b), (39, 93 + b * 2), -20, True, 22, 3)
    elif name == "ready":
        # 배가 불러도 냄새를 따라 목을 뺀다. 배가 앞서 나가 바닥에 닿을 듯하다
        ktail(a, [(110, 102), (123, 98), (130, 86), (127, 72)])
        kleg(a, (100, 104), (92, 111), (92, 119.4), True, r=11)
        karm(a, (62, 74), (42, 84), (31, 98), 230, True, 20, 4)
        crest(a, [(68, 44), (86, 40), (104, 52)], (0.35, -0.95), 16)
        gown(a, [(60, 58), (72, 47), (90, 43), (108, 53), (121, 72), (128, 95), (130, 112), (119, 115), (106, 111), (98, 92), (86, 68)],
             [[(104, 62), (117, 86), (123, 113)]], [(129, 110), (119, 114), (108, 110)])
        paunch(a, 76, 91, 33, 27, 8)
        kleg(a, (102, 109), (102, 112), (109, 119.4), r=11)
        twine(a, [(55, 110), (72, 117), (92, 114), (106, 102)])
        gown(a, [(82, 52), (94, 48), (105, 56), (111, 70), (107, 80), (96, 79), (85, 71), (79, 61)], [[(94, 56), (100, 68), (102, 80)]])
        loose_sleeve(a, [(103, 66), (114, 82), (116, 100)], (6.4, 7.4, 8))
        treats(a, [(60, 70), (58, 80), (71, 87), (85, 81), (90, 68)], 6)
        king_head(a, 46, 53, 14, E_FIX, "grin", True, full=True)
        karm(a, (90, 72), (100, 88), (84, 95), 180, False, 24, 4)
    elif name == "eat":
        # 부른 배 위로 그릇을 끌어안고 머리를 박는다
        ktail(a, [(112, 98), (125, 93), (132, 80), (127, 66)])
        kleg(a, (102, 104), (94, 112), (96, 119.4), True, r=11)
        crest(a, [(76, 54), (92, 50), (110, 60)], (0.4, -0.92), 15)
        gown(a, [(64, 70), (76, 58), (94, 54), (112, 62), (125, 79), (132, 99), (134, 113), (122, 116), (110, 112), (102, 94), (90, 76)],
             [[(108, 70), (121, 92), (127, 114)]], [(133, 111), (122, 115), (112, 111)])
        paunch(a, 84, 95, 32, 25, 6)
        kleg(a, (108, 110), (108, 113), (116, 119.4), r=11)
        twine(a, [(64, 114), (82, 119), (100, 116), (112, 105)])
        loose_sleeve(a, [(104, 72), (114, 86), (113, 102)], (6.4, 7.4, 8))
        bowl(a, 33, 97, 1.75, 0, 12)
        king_head(a, 56, 79, -30, E_JOY, "chew", full=True)
        bowl(a, 33, 97, 1.75, 0, 0, True)
        # 뺏길세라 그릇을 끌어안은 팔
        karm(a, (84, 88), (80, 106), (60, 110), 180, False, 22, 5)
    elif name == "strike":
        # 부른 배를 앞세워 온몸으로 내리누른다
        ktail(a, [(110, 96), (124, 92), (131, 80), (128, 66)])
        kleg(a, (102, 100), (108, 110), (118, 119.4), True, r=11)
        crest(a, [(72, 34), (88, 30), (106, 40)], (0.45, -0.9), 16)
        karm(a, (84, 52), (98, 34), (100, 18), 80, True, 30, 5)
        gown(a, [(66, 46), (80, 36), (98, 34), (116, 38), (130, 40), (137, 54), (134, 72), (124, 86), (110, 84), (96, 76), (80, 62)],
             [[(94, 44), (114, 54), (134, 60)], [(98, 58), (114, 70), (128, 78)]], [])
        paunch(a, 72, 86, 32, 27, 12)
        kleg(a, (92, 106), (84, 112), (88, 119.4), r=11)
        twine(a, [(50, 104), (68, 113), (88, 109), (102, 94)])
        loose_sleeve(a, [(108, 54), (120, 64), (131, 80)], (6.4, 7.4, 7.4))
        treats(a, [(62, 62), (60, 74), (74, 82), (88, 74), (90, 60)], 6)
        king_head(a, 52, 44, -8, E_FIX, "roar", full=True)
        karm(a, (74, 68), (46, 88), (25, 112), 200, False, 30, 8)
    elif name == "cast":
        ktail(a, [(108, 108), (122, 110), (132, 103), (136, 91)])
        kleg(a, (62, 108), (46, 106), (36, 108), True, 44, r=11)
        crest(a, [(94, 40), (106, 44), (116, 56)], (0.75, -0.66), 15)
        gown(a, [(82, 50), (96, 42), (110, 46), (122, 60), (130, 80), (133, 102), (130, 114), (116, 114), (106, 100), (98, 70)],
             [[(112, 60), (122, 82), (126, 112)]], [(132, 106), (126, 114), (112, 112)])
        paunch(a, 78, 88, 33, 27)
        kleg(a, (98, 109), (96, 112), (102, 119.4), r=11)
        twine(a, [(54, 107), (74, 113), (94, 110), (108, 99)])
        treats(a, [(70, 60), (66, 68), (78, 76), (92, 71), (98, 60)], 6, 1.8)
        king_head(a, 74, 38, 32, E_COLD, "laugh", full=True)
        karm(a, (54, 74), (40, 86), (54, 94), -10, True, 22, 3)
        karm(a, (102, 68), (113, 84), (94, 94), 185, False, 22, 3)
    else:
        ktail(a, [(110, 106), (124, 107), (132, 99), (133, 87)])
        kleg(a, (62, 108), (46, 108), (36, 100), True, 62, r=11)
        crest(a, [(88, 36), (102, 38), (114, 50)], (0.6, -0.8), 17)
        gown(a, [(78, 50), (92, 41), (108, 45), (121, 58), (131, 78), (136, 98), (132, 111), (120, 112), (108, 98), (96, 70)],
             [[(110, 58), (122, 80), (129, 108)]], [(135, 102), (128, 111), (114, 108)])
        karm(a, (60, 64), (44, 66), (30, 54), 120, True, 32, 6)
        paunch(a, 78, 88, 31, 28, -10)
        kleg(a, (98, 109), (98, 112), (104, 119.4), r=11)
        twine(a, [(52, 104), (72, 113), (92, 111), (107, 99)])
        treats(a, [(64, 62), (58, 70), (72, 80), (88, 74), (96, 62)], 6, 2.4)
        king_head(a, 68, 41, 18, E_PAIN, "yelp", full=True)
        karm(a, (100, 68), (116, 76), (126, 62), 60, False, 32, 6)
    plug(a, 4)
    a = finish(a, GROUND)
    flourish(a, name, True)
    return a


def streaks(a: Big, lines: Sequence[Sequence[Pt]], c: str = IV[3], w: float = 0.8) -> None:
    for q in lines:
        a.limb(q, [w] * len(q), [c], clip=~a._alpha())


def flourish(a: Big, name: str, full: bool = False) -> None:
    """외곽선을 두른 뒤에 얹는 움직임과 튀는 것"""
    if name == "ready":
        streaks(a, [[(4, 60), (7, 56), (5, 52), (8, 47)], [(12, 26), (10, 22), (13, 18), (11, 14)], [(3, 40), (6, 36), (4, 31), (7, 26)]])
    elif name == "strike":
        streaks(a, [[(60, 12), (40, 20), (24, 36), (14, 56), (12, 76)], [(48, 8), (30, 20), (15, 38), (6, 58), (5, 72)]], WHITE, 1)
        over(a, lambda c: [c.ell(x, y, r, r * 0.84, [DIRT[3], DIRT[4], DIRT[5]], sep=INK, full=True, bias=0.1, clip=c.yy < GROUND) for x, y, r in ((6, 122, 3), (12, 119, 4.4), (46, 122, 4.4), (53, 122.6, 2.6))])
    elif name == "cast":
        x0 = 4 if full else 0
        for x, y, r in ((24 + x0, 30, 1), (14 + x0, 44, 0.8), (112 + x0, 22, 1), (122 + x0, 34, 0.8)):
            over(a, lambda c: drop(c, x, y, r))
        for r in (26, 33):
            streaks(a, [[polar((44 + x0, 44), t, r) for t in range(158, 204, 11)]], BRASS[3])
    elif name == "hurt":
        over(a, lambda c: yugwa(c, 20, 34, 30, True))
        over(a, lambda c: gotgam(c, 32, 14, 20))
        over(a, lambda c: yugwa(c, 122, 26, -30))
        star(a, (104, 6), (8, 84), (134, 48))
    elif name == "eat":
        over(a, lambda c: gotgam(c, 14, 74, 20))
        for x, y in ((8, 84), (22, 66), (30, 78), (4, 66), (17, 87), (62, 48)):
            a.cv.grid(x, y, [".kk.", "kwwk", "kwik", ".kk."], LG)


def drop(a: Big, x: float, y: float, k: float = 1) -> None:
    """웃다가 튄 눈물"""
    a.limb([(x, y - 5 * k), (x, y)], [0.5, 3.4 * k], [BLUE[3], BLUE[4], WHITE], bias=0.1)


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """하이에나 이빨. 삼베 끈에 꿴 누런 이빨. 24x24"""
    a = Big(24, 24)
    rope_ = [DIRT[2], DIRT[4], PAPER[3]]
    a.limb([(11, 7), (4, 5.6), (2.6, 2.6)], [0.9] * 3, rope_, sep=INK, full=True, bias=0.1)
    a.limb([(15, 7), (20, 5.6), (21.4, 2.6)], [0.9] * 3, rope_, sep=INK, full=True, bias=0.1)
    # 밑동은 굵고 끝은 왼쪽으로 휜 송곳니
    m = a.puff(a.shape([(8, 5), (13, 3.6), (18, 5), (19, 10), (17, 15), (12, 19.6), (5, 21.6), (8.4, 17), (9.4, 13), (8, 9)]), [BRASS[1], PAPER[1], PAPER[3], IV[3], WHITE], 6, sep=INK, full=True, bias=0.12)
    a.line([(15, 10), (14, 14), (11, 17)], PAPER[1], m)
    # 이빨을 두 번 감은 끈
    for y in (6.4, 9):
        a.limb([(7.6, y), (13, y + 1), (18.6, y)], [1] * 3, rope_, sep=INK, full=True, bias=0.1)
    return a.outline().cv


def king_rows() -> list[list[Big]]:
    return [[lean(n) for n in COLS[0]], [stuffed(n) for n in COLS[1]]]


# 두 모습이 같은 자세를 갖춘다. 배가 부른 뒤에도 냄새를 맡고 또 먹는다
COLS = (("idle", "breathe", "ready", "strike", "cast", "hurt", "eat"),) * 2


def check_king(name: str, frames: Sequence[Big]) -> None:
    """boss_kit의 검사는 바닥선이 109로 정해져 있어 이 칸의 바닥으로 다시 본다"""
    ink = rgba(INK)
    for i, a in enumerate(frames):
        px = np.array(a.cv.im)
        assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name} {i}: 반투명 픽셀"
        edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
        cut = (edge[:, 3] > 0) & (edge != ink).any(-1)
        assert not cut.any(), f"{name} {i}: 가장자리 잘림 {int(cut.sum())}px"
        low = int(np.nonzero(px[:, :, 3])[0].max())
        assert low == GROUND, f"{name} {i}: 발바닥 y={low}, 기대 {GROUND}"


def show(out: Path, mobs: Image.Image, king: Image.Image) -> None:
    """풀밭과 굴 바탕에 4배와 1배로 모아 본다"""
    one = Image.new("RGBA", (FW * 5, 192 + FH * 4), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 0))
    one.alpha_composite(charm().im, (260, 12))
    # 줄마다 일곱 칸이라 넷과 셋으로 나눈다
    for i in range(2):
        one.alpha_composite(king.crop((0, FH * i, FW * 4, FH * (i + 1))), (0, 192 + FH * 2 * i))
        one.alpha_composite(king.crop((FW * 4, FH * i, FW * 7, FH * (i + 1))), (0, 192 + FH * (2 * i + 1)))
    for name, bg in (("field", "#606c3c"), ("cave", "#30281f")):
        preview(one, out / f"graveyard_{name}.png", 4, bg)
        preview(one, out / f"graveyard_{name}_1x.png", 1, bg)
        preview(mobs, out / f"mobs_{name}.png", 6, bg)
    preview(charm().im, out / "charm.png", 12, "#30281f")
    dark = np.array(one)
    dark[dark[:, :, 3] > 0] = rgba(INK)
    preview(Image.fromarray(dark, "RGBA"), out / "silhouette.png", 2, "#ccc4b4")


def main() -> None:
    small = sheet(mob_rows(), 48, 48)
    kings = king_rows()
    for i, row in enumerate(kings):
        check_king(f"laughing {i}줄", row)
    big = sheet([[a.cv for a in row] for row in kings], FW, FH)
    for im in (big, charm().im):
        assert not off_palette(im), off_palette(im)
    top = int(np.nonzero(np.array(kings[0][0].cv.im)[:, :, 3])[0].min())
    save(small, "mobs_graveyard.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_laughing.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big)


if __name__ == "__main__":
    main()
