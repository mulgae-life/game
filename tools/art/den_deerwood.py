"""곁 사냥터 "사슴 숲": 고라니, 노루, 사슴벌레, 사슴, 꽃봉오리 셋과 왕 꽃뿔 사슴, 꽃가지 노리개.

실행: python3 tools/art/den_deerwood.py [--preview 폴더]
결과: public/assets/mobs_deerwood.png/json(48x48, 다섯 칸씩 한 줄에 한 종), boss_flowerstag.png/json(144x128, 여섯 칸과 네 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 발바닥 외곽선은 몹 y=45, 왕 y=125.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, along, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"]
RED, FIRE, FOX, ROSE, BRASS = P["red"], P["fire"], P["fox"], P["rose"], P["brass"]
STEEL, ROCK, BLUE, PURPLE, TEAL = P["steel"], P["rock"], P["blue"], P["purple"], P["teal"]
SKIN, LEAF, GRASS, HEAL, NIGHT = P["skin"], P["leaf"], P["grass"], P["heal"], P["night"]
GLOW = P["glow"][0]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

HOOF = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]
CREAM = [PAPER[1], PAPER[2], IV[3], WHITE]
HANJI = [IV[1], IV[2], IV[3], WHITE]


# ---------------------------------------------------------------- 함께 쓰는 것
def dash(a: Big, pts: Sequence[tuple[float, float, float, float]], c: str = IV[3]) -> None:
    """빠르기를 보이는 짧은 줄"""
    for x0, y0, x1, y1 in pts:
        a.limb([(x0, y0), (x1, y1)], [0.6, 0.6], [c])


def drops(a: Big, pts: Sequence[tuple[int, int]]) -> None:
    """눈물과 땀. 외곽선까지 스스로 그린다"""
    for x, y in pts:
        a.cv.grid(x, y, [".kk.", "kwbk", "kbbk", ".kk."], {"k": INK, "w": WHITE, "b": BLUE[3]})


def shin(a: Big, pts: Sequence[Pt], r: Sequence[float], fur: Ramp, hoof: float = 0.82) -> None:
    """발굽이 달린 팔다리"""
    a.limb(pts, r, fur, sep=INK, full=True, tip=(HOOF, hoof))


# ---------------------------------------------------------------- 고라니
WD = [DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
WD_FAR = [DIRT[1], DIRT[2], DIRT[3]]
KNIT = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
DOE = {"k": INK, "w": WHITE, "p": ROSE[2], "b": BLUE[3], "B": BLUE[4], "d": DIRT[2]}
DOE_CALM = ["kkk....kkkkk", "wkkk...wwkkkk", "kkkk...wkkkk", "kkkk...kkkkk", ".kk.....kkk.", "p..........pp"]
DOE_BLINK = ["............", "............", "k..k...k...k", ".kk.....kkk.", "............", "p..........pp"]
DOE_GULP = ["kk.........kk", ".kkk....kkkk.", "wkkk...wwkkk.", "kkkk...wkkkk.", ".kk.....kkk.."]
DOE_SHUT = ["k.......k...", ".kk......kk.", "...k...k....", ".kk......kk.", "k.......k..."]
DOE_CRY = [".kk......kk.", "k..........k", "wwk....wwkkw", "wkk....wkkkw", "bBb....bBBbb", ".b......bb.."]


def horn(a: Big, x: float, y: float, deg: float, ln: float = 13, w: float = 5.4, crush: bool = False) -> None:
    """한지를 만 나팔. (x, y)는 쥔 좁은 쪽, deg는 나팔 입 쪽"""
    p, q = (x, y), polar((x, y), deg, ln)
    n = deg + 90
    if crush:
        pts = [polar(p, n, 1.6), polar(polar(p, deg, ln * 0.4), n, 1), polar(polar(p, deg, ln * 0.55), n, 4), polar(q, n, w), polar(q, n, -w * 0.7), polar(polar(p, deg, ln * 0.6), n, -1), polar(polar(p, deg, ln * 0.4), n, -3), polar(p, n, -1.6)]
    else:
        pts = [polar(p, n, 1.6), polar(q, n, w), polar(q, n, -w), polar(p, n, -1.6)]
    m = a.puff(a.shape(pts, False), HANJI, 5, sep=INK, full=True, bias=0.05)
    # 말린 종이의 결과 붉은 끈
    a.line([polar(p, deg, 3), polar(polar(p, deg, ln), n, -w * 0.3)], IV[1], m)
    c = polar(p, deg, ln * 0.34)
    a.line([polar(c, n, 4), polar(c, n, -4)], RED[2], m)
    if not crush:
        a.ell(*q, 1.9, w, [IV[0], IV[1]], rot=-deg, sep=INK, full=True)


def wd_ear(a: Big, x: float, y: float, rot: float, far: bool = False) -> None:
    """잎 모양의 긴 귀. 동그라면 곰이나 쥐로, 뾰족하면 여우로 보인다"""
    ux, uy = math.sin(math.radians(rot)), -math.cos(math.radians(rot))
    a.limb([(x - ux * 4.5, y - uy * 4.5), (x + ux, y + uy), (x + ux * 5, y + uy * 5)], [1.9, 3.7, 1.7], WD_FAR if far else WD, sep=INK, full=True)
    a.limb([(x - ux * 3, y - uy * 3), (x + ux * 0.8, y + uy * 0.8), (x + ux * 4, y + uy * 4)], [0.9, 1.9, 0.8], [ROSE[1], ROSE[2]])


def fang(a: Big, x: float, y: float, ln: float = 5) -> None:
    a.limb([(x, y), (x + 0.2, y + ln * 0.6), (x + 1.2, y + ln)], [1.05, 0.9, 0.5], [IV[3], WHITE], sep=INK, full=True)


def wd_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, droop: float = 0, puffed: bool = False, sob: bool = False) -> None:
    """입을 다문 얌전한 얼굴. 긴 송곳니 둘이 비죽 나온다"""
    a.pose(rot, (x, y))
    wd_ear(a, x - 6, y - 8 + droop * 0.6, -30 - droop * 7, True)
    wd_ear(a, x + 8.6, y - 6.6 + droop, 48 + droop * 9)
    a.ell(x, y, 8.4, 7.4, WD, sep=INK, full=True, bias=0.05)
    fang(a, x - 9.4, y + 5, 4.4)
    a.ell(x - 6.4, y + 3.6, 5 + puffed, 3.3 + puffed * 0.8, [DIRT[4], PAPER[2], PAPER[3]], sep=DIRT[2], bias=0.1)
    fang(a, x - 4, y + 5, 5)
    a.stamp(x - 11, y + 0.8, [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (1, 2)], INK)
    a.stamp(x - 11, y + 0.8, [(0, 0)], STEEL[3])
    if sob:
        a.stamp(x - 9, y + 6, [(0, 1), (1, 0), (2, 1), (3, 0), (4, 1), (5, 0)], INK)
    elif not puffed:
        a.stamp(x - 8, y + 4.6, [(0, 0), (1, 1), (2, 1), (3, 0)], INK)
    else:
        a.stamp(x - 10, y + 5, [(0, 0), (1, 0)], INK)
    face(a, x - 0.4, y - 0.8 - puffed * 0.6, eyes, DOE)
    a.pose()


def scarf(a: Big, x: float, y: float, w: float, tail: Sequence[Pt]) -> None:
    """줄무늬 털목도리"""
    rr = [2.3] * (len(tail) - 1) + [2.9]
    t = a.limb(tail, rr, KNIT, sep=INK, full=True)
    _, k = along(a, tail, rr)
    paint(a, t & ((k * 4.4 + 0.3) % 1 < 0.3), IV[3])
    m = a.limb([(x - w, y - 0.6), (x, y + 1.4), (x + w, y - 1)], [2.6, 3, 2.6], KNIT, sep=INK, full=True)
    paint(a, m & (np.floor(a.xx - x + 40) % 5 == 0), IV[3])


def waterdeer(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        shin(a, [(23.6, 34), (22.6, 39), (21, 43.4)], [2.2, 1.4, 1.8], WD_FAR)
        a.limb([(30, 32 + b * 0.5), (34, 30.6 + b * 0.5)], [2, 1.2], CREAM[1:], sep=INK, full=True)
        a.limb([(25, 25 + b), (26, 32)], [4.6, 5], WD, sep=INK, full=True)
        a.ell(22.8, 30 + b * 0.5, 3, 4.6, CREAM[1:])
        shin(a, [(28, 33), (30, 38), (28, 43.4)], [3, 1.5, 1.8], WD)
        # 두 손으로 나팔을 얌전히 모아 쥐었다
        horn(a, 19, 32.6 + b, 186, 13, 5)
        shin(a, [(21, 27 + b), (17, 29.6 + b), (17, 32.4 + b)], [1.7, 1.6, 1.8], WD_FAR, 0.7)
        shin(a, [(29, 27 + b), (29, 31.6 + b), (21, 33 + b)], [2, 1.8, 2], WD, 0.8)
        scarf(a, 25, 23.6 + b, 5.4, [(30, 24 + b), (34, 28 + b), (34.6, 34 + b * 1.4)])
        wd_head(a, 24, 14 + b, DOE_BLINK if b else DOE_CALM)
    elif f == 2:
        # 숨을 한껏 들이켜 가슴이 부푼다
        shin(a, [(24, 38), (22, 41), (20, 43.4)], [2.4, 1.6, 1.9], WD_FAR)
        shin(a, [(32, 38), (34, 41), (34, 43.4)], [2.6, 1.7, 1.9], WD)
        a.ell(26.6, 30, 11.6, 10.4, WD, sep=INK, full=True)
        a.ell(22.6, 31, 7.6, 7.6, CREAM, bias=0.05)
        shin(a, [(35, 26), (41, 28), (43, 23)], [2, 1.7, 1.9], WD, 0.78)
        horn(a, 42, 25, 86, 13, 4.2)
        shin(a, [(18, 27), (12, 30), (15, 34)], [1.7, 1.6, 1.9], WD_FAR, 0.78)
        scarf(a, 28, 21.8, 5.6, [(33, 23), (36, 26), (38, 32)])
        wd_head(a, 27, 13, DOE_GULP, 14, 3, True)
    elif f == 3:
        # 얼굴이 통째로 입이 된다
        shin(a, [(31, 36), (37, 39), (42, 43)], [2.4, 1.7, 1.9], WD_FAR)
        shin(a, [(29, 36), (27, 40), (24, 43.4)], [2.6, 1.7, 1.9], WD)
        a.limb([(33, 33), (38, 34)], [2, 1.2], CREAM[1:], sep=INK, full=True)
        a.limb([(28, 25), (31, 35)], [5.4, 5.8], WD, sep=INK, full=True)
        a.limb([(25, 28), (27, 35)], [2.6, 3], CREAM[1:])
        shin(a, [(33, 27), (39, 28), (43, 34)], [2, 1.7, 1.9], WD, 0.78)
        scarf(a, 29, 25, 5, [(33, 25), (39, 22), (44, 24)])
        wd_ear(a, 24, 5.6, 18, True)
        wd_ear(a, 34.4, 9, 62)
        a.ell(25.6, 14, 9.6, 8.6, WD, sep=INK, full=True, bias=0.05)
        g = a.ell(16.4, 20.6, 9.6, 10.6, CREAM[1:], rot=14, sep=INK, full=True)
        o = a.ell(15.4, 21, 7.4, 8.6, [RED[0]], rot=14, sep=INK, full=True)
        a.ell(16.4, 27, 5.4, 4.2, [ROSE[1], ROSE[2]], clip=o)
        a.ell(16.8, 19.6, 1.6, 2, [RED[1]], clip=o)
        fang(a, 11.6, 13.2, 6.4)
        fang(a, 20, 13.8, 6.4)
        a.stamp(12, 9, [(0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (2, 1), (3, 1), (1, 2), (2, 2)], INK)
        a.stamp(12, 9, [(0, 0), (1, 0)], STEEL[3])
        face(a, 26, 9.6, DOE_SHUT, DOE)
        shin(a, [(24, 28), (20, 34), (13, 35)], [1.8, 1.7, 1.9], WD, 0.78)
        horn(a, 13, 35, 196, 9, 4.4)
    else:
        # 소리도 못 내고 눈물만 또르르
        shin(a, [(24, 37), (23, 40), (25, 43.4)], [2.4, 1.6, 1.9], WD_FAR)
        shin(a, [(30, 37), (31, 40), (29, 43.4)], [2.6, 1.7, 1.9], WD)
        a.limb([(28, 27), (27.4, 36)], [5.2, 6], WD, sep=INK, full=True)
        a.ell(23.6, 33, 3.4, 5, CREAM[1:])
        horn(a, 12, 41, 160, 10, 4, True)
        shin(a, [(23, 29), (19, 34), (20, 38)], [1.7, 1.6, 1.8], WD_FAR, 0.76)
        shin(a, [(32, 29), (35, 34), (33, 38)], [2, 1.7, 1.9], WD, 0.76)
        scarf(a, 27, 26, 5.4, [(32, 27), (36, 30), (37, 38)])
        wd_head(a, 26, 17, DOE_CRY, 6, 4, False, True)
    a = finish(a, FOOT)
    if f == 3:
        for r in (0, 1, 2):
            x = 6 - r * 2.2
            q = [(x + 1.6 - abs(t) * 0.1 + (abs(t) / 9) ** 2 * 2, 20 + t) for t in range(-7 - r * 2, 8 + r * 2, 2)]
            a.limb(q, [0.6] * len(q), [[BRASS[3], WHITE, BRASS[3]][r]], clip=(a.xx > 0) & (np.array(a.cv.im)[:, :, 3] == 0))
    elif f == 4:
        drops(a, [(8, 23), (12, 31), (39, 20)])
    return a


# ---------------------------------------------------------------- 노루
ROE = [LACQ[2], SKIN[0], SKIN[1], SKIN[2]]
ROE_FAR = [LACQ[1], LACQ[2], SKIN[0]]
VEST = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]  # 흰 엉덩이와 갈리는 노란 조끼
SNOUT = [DIRT[4], PAPER[2], PAPER[3]]  # 흰 눈이 묻히지 않게 눈보다 어둡다
SHY = {"k": INK, "w": WHITE, "p": ROSE[2], "b": BLUE[3], "m": RED[0]}
# 뒤를 돌아보므로 오른쪽이 먼 눈이다
SHY_LOOK = [".kkk..kkk.", "kwwwkkwwwk", "wwwwwkwwww", "wwwkkkwwkk", "wwwkkkwwkk", "kwwwkkwwwk", ".kkk..kkk."]
SHY_BLINK = ["..........", "..........", "..........", "k...k.k..k", "kkkkk.kkkk", ".kkk...kk.", ".........."]
SHY_SET = ["kk......kk", "kkkk..kkkk", "wwkkkkkkww", "wkkwwkwkkw", "wkkwwkwkkw", "kwwwkkwwwk", ".kkk..kkk."]
SHY_HURT = ["ww......ww", "kwwk..kwwk", "..ww..ww..", "kwwk..kwwk", "ww......ww"]


def roe_antler(a: Big, x: float, y: float, s: float, far: bool = False) -> None:
    """한 뼘짜리 세 가닥 뿔"""
    c = [DIRT[1], DIRT[2], DIRT[3]] if far else [DIRT[2], DIRT[4], PAPER[3]]
    a.limb([(x, y), (x + s, y - 4), (x + s * 2, y - 8)], [1.3, 1.1, 0.6], c, sep=INK, full=True)
    a.limb([(x + s, y - 4), (x + s * 3.6, y - 6)], [1, 0.6], c, sep=INK, full=True)


def roe_head(a: Big, x: float, y: float, rows: Sequence[str], s: int = 1, rot: float = 0, mouth: str = "", ear: float = 0) -> None:
    """s는 주둥이 쪽. 1이면 뒤(오른쪽)를 본다"""
    a.pose(rot, (x, y))
    roe_antler(a, x + s * 3.4, y - 6, s * 0.7, True)
    a.limb([(x + s * 5, y - 5), (x + s * 8, y - 8 + ear), (x + s * 10.4, y - 9 + ear * 2)], [1.6, 2, 0.7], ROE_FAR, sep=INK, full=True)
    a.ell(x, y, 7.6, 7, ROE, sep=INK, full=True, bias=0.06)
    a.ell(x + s * 5.6, y + 3.4, 4.6, 3.4, SNOUT, sep=SKIN[0], bias=0.05)
    a.stamp(x + s * 9 - 1, y + 1.4, [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)], INK)
    a.stamp(x + s * 9 - 1, y + 1.4, [(0, 0)], STEEL[3])
    # 질끈 맨 머리띠
    m = np.hypot((a.xx - a.at(x, y)[0]) / 7.6, (a.yy - a.at(x, y)[1]) / 7) <= 1.02
    a.limb([(x - 8, y - 3.6), (x, y - 5), (x + 8, y - 3.8)], [1.5, 1.5, 1.5], RED[1:], clip=m)
    roe_antler(a, x - s * 0.6, y - 6, -s * 0.7)
    a.limb([(x - s * 6, y - 3), (x - s * 10, y - 6 + ear), (x - s * 13, y - 6.4 + ear * 2)], [1.8, 2.4, 0.7], ROE, sep=INK, full=True)
    a.limb([(x - s * 7.4, y - 4), (x - s * 11, y - 6 + ear * 1.4)], [0.8, 0.8], [ROSE[2]])
    if mouth == "huff":
        a.stamp(x + s * 5, y + 5, [(-1, 0), (0, 0), (1, 0), (0, 1)], RED[0])
    elif mouth == "yell":
        a.ell(x + s * 5, y + 6, 2.6, 2.4, [RED[0], ROSE[1]], sep=INK, full=True)
    else:
        a.stamp(x + s * 5 - 2, y + 5, [(0, 1), (1, 0), (2, 1), (3, 0)], INK)
    face(a, x + s * 1.4, y + 0.2, rows, SHY)
    a.pose()


def band_tail(a: Big, x: float, y: float, tips: Sequence[Pt]) -> None:
    """머리띠 끝자락"""
    for t in tips:
        a.limb([(x, y), ((x + t[0]) / 2, (y + t[1]) / 2 - 1), t], [1.2, 1.4, 1.2], RED[1:], sep=INK, full=True)


def roe_body(a: Big, pts: Sequence[Pt], r: Sequence[float], rump: Pt, rr: float) -> None:
    """민소매 옷을 입은 몸통과 흰 엉덩이"""
    a.ell(*rump, rr, rr * 0.94, ROE, sep=INK, full=True)
    a.limb(pts, r, VEST, sep=INK, full=True, bias=0.04)


def roe(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 몸은 앞으로 달아나고 눈은 뒤를 본다
        shin(a, [(24, 35), (17, 36), (15, 41.6)], [2.6, 1.8, 1.9], ROE_FAR)
        roe_body(a, [(21, 25 + b), (26, 32 + b * 0.5)], [5, 5.4], (31, 34), 6)
        a.ell(33.8, 33.6, 4, 4.6, CREAM[1:], sep=SKIN[0])
        a.limb([(34, 30), (37, 27.6 - b)], [1.4, 0.9], ROE, sep=INK, full=True)
        shin(a, [(30, 37), (34, 40), (31, 43.4)], [3, 1.9, 1.9], ROE)
        a.limb([(13, 42.6), (16, 43.4)], [1.4, 1.4], [HAIR[0]], sep=None)
        shin(a, [(18, 25 + b), (12, 27 + b), (8, 23 + b)], [1.7, 1.5, 1.8], ROE_FAR, 0.78)
        a.limb([(21.4, 21), (21.4, 23 + b)], [2.6, 2.2], ROE)
        roe_head(a, 22, 15 + b, SHY_BLINK if b else SHY_LOOK, 1)
        band_tail(a, 14.6, 12 + b, [(7, 13 + b), (8, 17 + b * 1.6)])
        shin(a, [(24, 26 + b), (30, 28 + b), (27, 32 + b)], [1.9, 1.6, 1.8], ROE, 0.78)
    elif f == 2:
        # 제자리에서 무릎을 번갈아 치켜든다
        roe_body(a, [(24, 23), (26, 30)], [5, 5.4], (28.6, 32), 6)
        a.ell(31.8, 31.6, 3.8, 4.4, CREAM[1:], sep=SKIN[0])
        a.limb([(32, 28), (35, 25)], [1.4, 0.9], ROE, sep=INK, full=True)
        shin(a, [(28, 35), (30, 39), (28, 43.4)], [3, 1.9, 1.9], ROE)
        shin(a, [(23, 33), (15, 30), (14, 37)], [2.8, 2, 1.9], ROE)
        shin(a, [(29, 23), (36, 23), (37, 17)], [1.9, 1.6, 1.8], ROE_FAR, 0.78)
        a.limb([(24, 18), (24, 20)], [2.6, 2.2], ROE)
        roe_head(a, 24, 12, SHY_SET, -1, 0, "huff", -1)
        band_tail(a, 31, 9, [(38, 5), (39, 10)])
        shin(a, [(21, 24), (14, 25), (12, 20)], [1.9, 1.6, 1.8], ROE, 0.78)
    elif f == 3:
        # 뒤로 돌아 두 뒷발을 한꺼번에 내지른다
        shin(a, [(38, 32), (41, 37), (38, 43.4)], [1.8, 1.6, 1.9], ROE_FAR, 0.8)
        shin(a, [(24, 22), (14, 16), (4, 13)], [3, 2, 2.2], ROE_FAR, 0.86)
        roe_body(a, [(27, 24), (37, 29)], [5.6, 5], (23.6, 22.6), 6.6)
        a.ell(21, 21.6, 4.6, 5.4, CREAM[1:], sep=SKIN[0])
        a.limb([(22, 17), (24, 12)], [1.5, 0.9], ROE, sep=INK, full=True)
        shin(a, [(24, 27), (14, 24), (4, 23)], [3.4, 2.1, 2.3], ROE, 0.86)
        shin(a, [(36, 32), (33, 38), (31, 43.4)], [2, 1.7, 1.9], ROE, 0.8)
        roe_head(a, 37, 21, SHY_SET, -1, 8, "yell", 2)
        band_tail(a, 44, 19, [(45.6, 12), (46, 24)])
    else:
        # 제 발에 걸려 엎어진다. 엉덩이만 하늘로 솟는다
        shin(a, [(32, 26), (40, 24), (43, 16)], [2.8, 1.9, 2], ROE_FAR)
        roe_body(a, [(20, 36), (27, 31)], [5, 5.6], (31.6, 28), 6.8)
        a.ell(34, 25.6, 4.6, 4.6, CREAM[1:], sep=SKIN[0])
        a.limb([(33, 21.6), (34, 17)], [1.5, 0.9], ROE, sep=INK, full=True)
        shin(a, [(32, 32), (37, 37), (34, 43.4)], [3, 1.9, 1.9], ROE)
        shin(a, [(21, 38), (24, 42), (30, 43)], [1.8, 1.6, 1.8], ROE_FAR, 0.78)
        roe_head(a, 15, 34, SHY_HURT, -1, -12, "yell", 3)
        shin(a, [(20, 38), (15, 42), (7, 43)], [1.9, 1.7, 1.8], ROE, 0.78)
        band_tail(a, 22, 30, [(23, 22), (27, 24)])
    a = finish(a, FOOT)
    if f in (0, 1):
        drops(a, [(38, 8 + f), (36, 17 + f * 2)][: 2 - f])
    elif f == 2:
        dash(a, [(8, 42, 11, 40), (19, 44, 21, 42), (36, 42, 39, 44)])
    elif f == 3:
        a.cv.grid(1, 9, ["w.y.w", ".www.", "ywwwy", ".www."], {"w": WHITE, "y": BRASS[3]})
        dash(a, [(9, 8, 15, 11), (9, 29, 15, 29), (6, 32, 11, 31)])
    elif f == 4:
        dash(a, [(1, 23, 3, 26), (11, 15, 11, 18)])
    return a


# ---------------------------------------------------------------- 사슴벌레
JET = [NIGHT[1], STEEL[0], STEEL[0], STEEL[1]]  # 굴 바탕에 묻히지 않게 쇳빛으로 윤을 낸 검정
JET_FAR = [NIGHT[0], NIGHT[1], STEEL[0]]
TUSK = [LACQ[0], LACQ[1], LACQ[2], LACQ[3]]
TUSK_FAR = [LACQ[0], LACQ[0], LACQ[1]]
GUARD = {"k": INK, "y": BRASS[3], "b": BRASS[2], "w": WHITE, "h": IV[2], "H": IV[3], "r": RED[2], "m": RED[0]}
GUARD_FACE = ["HHh.....hHH", "HHHHk.kHHHH", "kkkkk.kkkkk", "ykkyk.ykkyk", "ykkyk.ykkyk", ".yyk...yyk."]
GUARD_BLINK = ["...........", "HHh.....hHH", "HHHHk.kHHHH", "kkkkk.kkkkk", "bbbbk.bbbbk", ".kkk...kkk."]
GUARD_MAD = ["HHk.....kHH", "HHHHk.kHHHH", "kkHHHkHHHkk", "yykkkkkkkyy", "yykyk.kykyy", ".yyk...kyy."]
GUARD_HURT = ["HHHk...kHHH", "...........", "yy.......yy", "..yy...yy..", "...yk.ky...", "..yy...yy..", "yy.......yy"]


def jaw(a: Big, pts: Sequence[Pt], r: float, teeth: Sequence[tuple[Pt, Pt]], far: bool = False) -> None:
    """가지 뿔처럼 이가 난 큰 집게"""
    c = TUSK_FAR if far else TUSK
    for p, q in teeth:
        a.limb([p, q], [2.1, 0.7], c, sep=INK, full=True)
    n = len(pts)
    m = a.limb(pts, [r * (1 - 0.62 * (i / (n - 1)) ** 1.6) for i in range(n)], c, sep=INK, full=True, bias=0.05)
    if not far:
        # 윤이 나는 등줄기
        q = [((3 * p[0] + pts[min(i + 1, n - 1)][0]) / 4 - 0.8, (3 * p[1] + pts[min(i + 1, n - 1)][1]) / 4 - 0.6) for i, p in enumerate(pts)]
        a.limb(q[1:-1], [0.6] * (n - 2), [LACQ[4]], clip=m)


def claw_leg(a: Big, pts: Sequence[Pt], far: bool = False, r: float = 2.2) -> None:
    """마디 끝이 갈라진 딱정벌레 다리"""
    c = JET_FAR if far else JET
    x, y = pts[-1]
    a.limb([(x, y), (x - 3.6, y + 0.4)], [1.4, 1], c, sep=INK, full=True)
    a.limb([(x, y), (x + 2.4, y + 0.6)], [1.3, 0.9], c, sep=INK, full=True)
    a.limb(pts, [r] + [r * 0.72] * (len(pts) - 1), c, sep=INK, full=True)
    a.ell(*pts[1], 1.6, 1.6, [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True)


def elytra(a: Big, pts: Sequence[Pt], shine: Sequence[Pt], seam: Sequence[Pt]) -> None:
    m = a.puff(a.shape(pts, n=8), JET, 7, sep=INK, full=True, bias=0.04)
    a.line(seam, INK, m)
    a.line([(x + 1, y) for x, y in seam], STEEL[2], m)
    a.limb(shine, [0.7, 1.3, 0.7], [IV[1], IV[3]], clip=m, bias=0.4)


def guard_belly(a: Big, x: float, y: float, rx: float, ry: float, sash: float) -> None:
    """마디 진 가슴갑옷과 붉은 허리띠, 나무패"""
    m = a.ell(x, y, rx, ry, [LACQ[0], LACQ[1], LACQ[2], LACQ[3]], sep=INK, full=True)
    for k in (-0.35, 0.72):
        a.line([(x - rx, y + ry * k - 1), (x, y + ry * k + 1), (x + rx, y + ry * k - 1)], LACQ[0], m)
    a.limb([(x - rx, y + sash), (x, y + sash + 1.6), (x + rx, y + sash)], [1.6, 1.8, 1.6], RED[1:], sep=INK, full=True, clip=m)


def tag(a: Big, x: float, y: float) -> None:
    """허리에 찬 문지기의 나무패"""
    a.grid(x, y, [".kkk.", "kPPpk", "kPdpk", "kPPpk", "kPdpk", ".kkk."], {"k": INK, "P": PAPER[3], "p": PAPER[1], "d": LACQ[1]})


def guard_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, dx: float = 2) -> None:
    """넓적하고 모난 머리에 놋쇠 테를 둘렀다. dx는 얼굴이 앞 집게의 뿌리를 비켜나는 폭"""
    a.pose(rot, (x, y))
    m = a.puff(a.shape([(x - 9, y - 5), (x - 4, y - 7), (x + 5, y - 7), (x + 10, y - 4), (x + 10.4, y + 4), (x + 6, y + 7.4), (x - 5, y + 7.4), (x - 10, y + 3)]), JET, 6, sep=INK, full=True, bias=0.06)
    a.limb([(x - 9, y - 4.4), (x, y - 6), (x + 10, y - 4)], [1.3, 1.4, 1.3], BRASS[1:], sep=INK, clip=m)
    a.line([(x + 6, y + 6), (x + 9, y + 2)], STEEL[2], m)
    face(a, x + dx, y + 0.8, rows, GUARD)
    a.pose()


def feeler(a: Big, pts: Sequence[Pt]) -> None:
    """팔꿈치처럼 꺾이고 끝이 빗살인 더듬이"""
    a.limb(pts, [0.9] * len(pts), [HAIR[1], HAIR[3]], sep=INK, full=True)
    a.ell(*pts[-1], 1.9, 1.5, [BRASS[1], BRASS[2]], sep=INK, full=True)


def stagbeetle(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        claw_leg(a, [(26, 37), (22, 40), (20, 43)], True)
        elytra(a, [(29, 19 + b), (37, 20 + b), (43, 27 + b), (44, 35), (40, 41), (32, 41), (27, 34)], [(37, 23 + b), (40.6, 27 + b), (41.6, 33)], [(30, 20 + b), (35, 30), (37, 41)])
        guard_belly(a, 28, 32 + b * 0.5, 7.4, 8, 3.4)
        claw_leg(a, [(33, 38), (36, 40), (34, 43)])
        tag(a, 30, 36 + b)
        # 문빗장처럼 앞을 막은 두 집게
        jaw(a, [(26, 18 + b), (32, 12 + b), (31, 6 + b), (24, 3.4 + b)], 2.9, [((32, 10 + b), (26, 10.6 + b))], True)
        guard_head(a, 23, 22 + b, GUARD_BLINK if b else GUARD_FACE)
        feeler(a, [(32, 20 + b), (37, 16 + b), (41, 17 + b * 2)])
        jaw(a, [(16, 26 + b), (7, 23 + b), (4.4, 14 + b), (8, 6 + b), (15, 3.6 + b)], 3.5, [((5, 15 + b), (11, 14.6 + b)), ((6.6, 9 + b), (12, 10 + b))])
        # 배 앞에서 맞잡은 두 손
        a.limb([(34, 28 + b), (36, 33 + b), (28, 34 + b)], [2.2, 1.9, 1.7], JET, sep=INK, full=True)
        a.limb([(21, 30 + b), (19, 34 + b), (26, 35 + b)], [1.8, 1.7, 1.7], JET, sep=INK, full=True)
        a.ell(27, 34.6 + b, 2.4, 2, JET[1:], sep=INK, full=True)
    elif f == 2:
        # 몸을 낮추고 집게를 쩍 벌린다
        claw_leg(a, [(27, 38), (21, 40), (18, 43)], True)
        elytra(a, [(30, 24), (39, 24), (45, 31), (45.6, 38), (40, 42), (32, 42), (27, 37)], [(39, 27), (42.6, 31), (43.4, 36)], [(31, 25), (36, 33), (38, 42)])
        guard_belly(a, 29, 35, 7.4, 6.6, 2.4)
        claw_leg(a, [(34, 39), (40, 40), (39, 43)])
        jaw(a, [(27, 22), (36, 17), (38, 9), (32, 3)], 2.9, [((38, 11), (31, 12))], True)
        guard_head(a, 24, 27, GUARD_MAD)
        feeler(a, [(33, 25), (39, 21), (43, 22)])
        jaw(a, [(17, 31), (7, 31), (2.6, 23), (4, 14), (11, 9)], 3.5, [((3.6, 22), (10, 22)), ((4, 16), (10, 17))])
        a.limb([(34, 32), (40, 35), (36, 38)], [2.2, 1.9, 1.8], JET, sep=INK, full=True)
        a.ell(35.6, 38, 2.4, 2.2, JET[1:], sep=INK, full=True)
        a.limb([(21, 34), (15, 37)], [1.8, 1.8], JET, sep=INK, full=True)
        a.ell(14.4, 37.4, 2.4, 2.2, JET[1:], sep=INK, full=True)
    elif f == 3:
        # 집어 올려 메다꽂는다
        claw_leg(a, [(34, 34), (40, 38), (43, 43)], True)
        elytra(a, [(27, 11), (36, 8), (44, 13), (45.6, 23), (42, 32), (34, 33), (28, 25)], [(37, 11), (42, 15), (43.4, 22)], [(28, 13), (36, 21), (41, 32)])
        guard_belly(a, 28, 26, 7, 7.6, 3.4)
        claw_leg(a, [(29, 34), (28, 39), (25, 43)])
        jaw(a, [(23, 28), (24, 36), (18, 41), (10, 40.6)], 2.9, [((21.6, 38.6), (18, 34))], True)
        guard_head(a, 20, 21, GUARD_MAD, -26)
        feeler(a, [(26, 14), (25, 8), (29, 5)])
        jaw(a, [(13, 21), (4.6, 24), (2.4, 32), (5, 40), (11, 43)], 3.5, [((3.4, 31), (9, 31)), ((4.4, 37), (10.4, 36))])
        a.limb([(33, 22), (38, 26), (36, 32)], [2.2, 1.9, 1.7], JET, sep=INK, full=True)
        a.ell(35.6, 32.6, 2.4, 2.2, JET[1:], sep=INK, full=True)
    else:
        # 제 집게끼리 엉키고, 등딱지가 튀어 속날개가 삐져나온다
        a.limb([(33, 24), (41, 16), (43, 7)], [2.6, 3.4, 1.4], [STEEL[2], STEEL[3], STEEL[4], WHITE], sep=INK, full=True)
        a.limb([(34, 27), (43, 25), (45, 20)], [2.4, 2.8, 1.2], [STEEL[1], STEEL[2], STEEL[3]], sep=INK, full=True)
        claw_leg(a, [(26, 37), (19, 39), (15, 37)], True)
        elytra(a, [(32, 25), (39, 26), (45, 32), (45, 38), (40, 41), (32, 41), (28, 35)], [(40, 29), (43, 33), (43, 37)], [(33, 26), (36, 33), (38, 41)])
        guard_belly(a, 28, 34, 7.4, 7.4, 3.4)
        claw_leg(a, [(32, 39), (35, 41), (33, 43)])
        tag(a, 36, 37)
        guard_head(a, 26, 24, GUARD_HURT, 10)
        a.ell(23, 29.6, 2.4, 1.6, [RED[0], ROSE[1]], sep=INK, full=True)
        jaw(a, [(30, 18), (28, 10), (18, 9), (10, 14)], 2.9, [((26, 9), (25, 4)), ((18, 9), (16, 4))], True)
        jaw(a, [(18, 26), (10, 22), (10, 13), (17, 7), (24, 4)], 3.3, [((9.4, 18), (4, 16)), ((13, 10), (8, 7))])
        a.limb([(34, 30), (40, 27), (38, 21)], [2.2, 1.8, 1.6], JET, sep=INK, full=True)
        a.limb([(20, 33), (13, 32), (10, 28)], [1.8, 1.7, 1.6], JET, sep=INK, full=True)
    a = finish(a, FOOT)
    if f == 3:
        b = Big(48, 48)
        dash(b, [(4, 14, 7, 9), (9, 11, 13, 7), (1.4, 21, 2.4, 16)])
        c = b.cv
        c.paste(a.cv, 0, 0)
        a.cv = c
    elif f == 4:
        for x, y in ((4, 6), (33, 5)):
            a.cv.grid(x - 2, y - 2, ["..y..", ".ywy.", "..y.."], {"y": BRASS[2], "w": BRASS[3]})
    return a


# ---------------------------------------------------------------- 사슴
STAG = [LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
STAG_FAR = [LACQ[0], LACQ[1], LACQ[2]]
COAT = [TEAL[0], TEAL[0], TEAL[1], TEAL[2]]
ANTLER = [DIRT[2], DIRT[4], DIRT[5], PAPER[3]]
ANTLER_FAR = [DIRT[1], DIRT[2], DIRT[3]]
STERN = {"k": INK, "w": WHITE, "p": ROSE[2], "h": IV[3]}


def spots(a: Big, pts: Sequence[Pt]) -> None:
    for x, y in pts:
        a.stamp(x, y, [(0, 0), (1, 0), (0, 1), (1, 1)], IV[3])


def lantern(a: Big, x: float, y: float, sway: float = 0, lit: bool = True) -> None:
    """뿔에 건 작은 등. (x, y)는 매단 자리"""
    a.limb([(x, y), (x + sway, y + 3)], [0.6, 0.6], [INK])
    a.grid(x - 3 + sway, y + 3, ["..kkk..", ".kbbbk.", "kryyrrk", "kywyyrk", "kywyyrk", "kryyrrk", ".kbbbk.", "..krk..", "...r..."], {
        "k": INK, "b": BRASS[1], "r": FIRE[2] if lit else RED[1], "y": FIRE[3] if lit else RED[2], "w": FIRE[4] if lit else RED[3],
    })


def stag_antler(a: Big, x: float, y: float, rot: float, far: bool = False, k: float = 1) -> Pt:
    """앞으로 뻗은 줄기에서 가지가 위로 솟는 뿔. (x, y)는 뿌리, 등을 걸 자리를 돌려준다"""
    c = ANTLER_FAR if far else ANTLER
    a.pose(rot, (0, 0), (x, y))
    for q in ([(-4, -3), (-3, -7), (-4.4, -12)], [(-10.4, -3.6), (-10, -8), (-11.6, -12.6)]):
        a.limb([(u * k, v * k) for u, v in q], [1.4, 1.2, 0.6], c, sep=INK, full=True)
    a.limb([(u * k, v * k) for u, v in ((0, 0), (-5, -3.4), (-11, -3.4), (-15, -5), (-17.6, -9))], [1.8, 1.7, 1.5, 1.2, 0.6], c, sep=INK, full=True)
    tip = a.at(-14 * k, -3 * k)
    a.pose()
    return tip


def stag_head(a: Big, x: float, y: float, rot: float, eye: str, horns: float = 0, hang: float | None = 0) -> None:
    """턱을 당기고 뿔을 앞세운 옆얼굴"""
    a.pose(rot, (0, 0), (x, y))
    fr, nr, br, er = a.at(-3, -5.4), a.at(1.4, -6), a.at(5, -3.4), a.at(-1.4, -1)
    muzzle, nose, lip = a.at(-7, 3), a.at(-11.6, 4), a.at(-9, 6)
    a.pose()
    stag_antler(a, fr[0] + 4, fr[1] - 1.6, horns + 4, True, 0.9)
    a.pose(rot, (0, 0), (x, y))
    a.limb([(4, -3), (9, -5), (13, -4)], [1.8, 2.3, 0.7], STAG, sep=INK, full=True)
    a.limb([(6, -3.6), (10.4, -4.4)], [0.8, 0.8], [ROSE[1]])
    a.limb([(1, 0), (-4, 2), (-8.4, 4)], [6.6, 5, 3.4], STAG, sep=INK, full=True, bias=0.05)
    a.limb([(-7.6, 5), (-9.6, 4.6)], [2.6, 2.4], CREAM[1:], bias=0.05)
    a.pose()
    a.stamp(nose[0], nose[1] - 1, [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (0, 2)], INK)
    a.stamp(nose[0], nose[1] - 1, [(1, 0)], STEEL[3])
    spots(a, [(br[0] + 0.6, br[1] + 2), (br[0] - 2.6, br[1] + 5)])
    ex, ey = er
    rows = {
        "stern": ["kkkk...", "wwkkkk.", "wwkkwkk", "kwwwkk."],
        "blink": [".......", "kk.....", "..kkkkk", "...k..."],
        "fierce": ["kkk....", "wkkkkk.", "wwkkwkk", ".www..."],
        "dizzy": [".k.....", "khhkk..", ".kkhhk.", "...khhk", ".kkhhk.", "khhkk..", ".k....."],
    }[eye]
    a.grid(ex - 3, ey - 2, rows, STERN)
    tip = stag_antler(a, *nr, horns, False)
    if hang is not None:
        lantern(a, tip[0], tip[1] + 0.6, hang)


def sheath(a: Big, x: float, y: float, deg: float, ln: float = 17) -> None:
    """칼이 없는 칼집. (x, y)는 아가리, deg는 끝 쪽"""
    p, q = (x, y), polar((x, y), deg, ln)
    a.limb([p, polar(p, deg, ln * 0.5), q], [2, 2, 1.6], [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]], sep=INK, full=True)
    for d in (1, ln * 0.45, ln - 0.5):
        c = polar(p, deg, d)
        a.limb([polar(c, deg + 90, 1.4), polar(c, deg - 90, 1.4)], [1, 1], BRASS[1:], sep=None)
    a.ell(*polar(p, deg, -1), 1, 1.8, [INK], rot=-deg)


def pauldron(a: Big, x: float, y: float, rot: float = 0) -> None:
    """놋쇠 테를 두른 어깨 가리개. 호위 무사의 차림이다"""
    a.pose(rot, (0, 0), (x, y))
    m = a.puff(a.shape([(-4, -4.6), (1, -5.4), (5, -3), (6, 2), (4.6, 5), (0, 4), (-4.6, 5), (-6, 0)]), COAT[1:] + [TEAL[3]], 5, sep=INK, full=True)
    a.limb([(-5.4, 4.4), (0, 3.2), (5, 4.4)], [1, 1, 1], BRASS[1:], clip=m)
    a.pose()


def deer(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        shin(a, [(27, 36), (22, 39), (20, 43.4)], [2.8, 1.9, 2], STAG_FAR)
        a.limb([(39, 32), (42.6, 30 + b)], [1.8, 1], CREAM[1:], sep=INK, full=True)
        m = a.limb([(27, 26 + b), (32, 27 + b * 0.6), (34, 32)], [5.4, 6.4, 5.4], COAT, sep=INK, full=True, bias=0.05)
        a.limb([(29, 34 + b * 0.5), (35, 34 + b * 0.4), (40, 30 + b * 0.4)], [1.4, 1.5, 1.4], RED[1:], sep=INK, full=True, clip=m)
        shin(a, [(35, 35.6 + b * 0.4), (39, 39.4), (36.6, 43.4)], [4.6, 2, 2], STAG)
        spots(a, [(34, 33), (37, 35), (33, 37)])
        sheath(a, 31, 30 + b, -12, 14)
        a.limb([(24, 22 + b), (29, 24 + b)], [4.8, 5.4], STAG, sep=INK, full=True)
        shin(a, [(30.6, 25.6 + b), (29, 33 + b), (21, 35 + b)], [3.6, 2.4, 2], STAG, 0.84)
        spots(a, [(29, 31 + b)])
        pauldron(a, 31.4, 25 + b, 8)
        stag_head(a, 22, 25 + b, -14, "blink" if b else "stern", -4, b)
    elif f == 2:
        # 턱이 땅에 닿도록 낮춘다
        shin(a, [(28, 38), (22, 40), (24, 43.4)], [2.8, 1.9, 2], STAG_FAR)
        a.limb([(42, 27), (45, 23)], [1.8, 1], CREAM[1:], sep=INK, full=True)
        m = a.limb([(29, 32), (35, 30), (39, 31)], [5.4, 6.4, 6], COAT, sep=INK, full=True, bias=0.05)
        a.limb([(34, 37), (39, 35), (43, 30)], [1.4, 1.5, 1.4], RED[1:], sep=INK, full=True, clip=m)
        shin(a, [(39, 34), (44, 39), (40, 43.4)], [4.8, 2, 2], STAG)
        spots(a, [(38, 31), (41, 34), (37, 36)])
        sheath(a, 32, 27, 14, 13)
        a.limb([(24, 32), (31, 29)], [4.8, 5.4], STAG, sep=INK, full=True)
        shin(a, [(32, 31), (31, 39), (23, 42)], [3.6, 2.3, 2], STAG, 0.84)
        spots(a, [(31, 36)])
        pauldron(a, 32.6, 30.6, 4)
        stag_head(a, 22, 34, -20, "fierce", -16, -1)
    elif f == 3:
        # 뿔에 걸어 뒤로 넘긴다
        shin(a, [(33, 36), (39, 39), (43, 43)], [2.8, 1.9, 2], STAG_FAR)
        a.limb([(38, 33), (42.4, 34)], [1.8, 1], CREAM[1:], sep=INK, full=True)
        m = a.limb([(25, 22), (29, 27), (33, 33)], [5.4, 6.4, 6], COAT, sep=INK, full=True, bias=0.05)
        a.limb([(25, 33), (31, 34), (38, 30)], [1.4, 1.5, 1.4], RED[1:], sep=INK, full=True, clip=m)
        sheath(a, 31, 33, 4, 14)
        shin(a, [(29, 35), (21, 37), (18, 43.4)], [4.4, 2.3, 2], STAG)
        spots(a, [(29, 33), (26, 36), (22, 36)])
        a.limb([(20, 17), (25, 22)], [4.8, 5.4], STAG, sep=INK, full=True)
        shin(a, [(29, 24), (37, 27), (42, 20)], [3.6, 2.4, 2], STAG, 0.84)
        spots(a, [(36, 25)])
        pauldron(a, 29.4, 23.6, -30)
        stag_head(a, 18, 24, 18, "fierce", 32, 4)
    else:
        # 등이 떨어져 콧등에 씌워졌다
        shin(a, [(27, 37), (24, 40), (26, 43.4)], [2.8, 1.9, 2], STAG_FAR)
        m = a.limb([(28, 25), (31, 29), (32, 35)], [5.4, 6.4, 6], COAT, sep=INK, full=True, bias=0.05)
        a.limb([(25, 34), (31, 36), (39, 33)], [1.4, 1.5, 1.4], RED[1:], sep=INK, full=True, clip=m)
        shin(a, [(34, 36), (39, 39), (43, 41)], [4.4, 2, 2], STAG)
        spots(a, [(33, 34), (36, 36), (32, 37)])
        sheath(a, 35, 30, 28, 11)
        a.limb([(26, 20), (28, 24)], [4.8, 5.4], STAG, sep=INK, full=True)
        stag_head(a, 25, 21, 10, "dizzy", 16, None)
        lantern(a, 13.4, 16, 0)
        shin(a, [(32, 27), (40, 28), (41, 18)], [3.4, 2.3, 2], STAG, 0.84)
        spots(a, [(39, 26)])
        pauldron(a, 32.6, 26, -36)
        shin(a, [(24, 29), (17, 33), (11, 28)], [2.6, 2.1, 1.9], STAG_FAR, 0.8)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [(6, 18, 6, 14), (4, 16, 8, 16)], WHITE)
    elif f == 3:
        dash(a, [(2, 30, 3, 24), (6, 32, 7, 26)])
    return a


# ---------------------------------------------------------------- 꽃봉오리
TWIG = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
CAMEL = [RED[0], RED[1], RED[2], RED[3]]
PEONY = [IV[2], IV[3], WHITE, WHITE]
LILY = [FOX[2], FIRE[3], BRASS[3], FIRE[4]]
DARKLEAF = [LEAF[0], HEAL[0], HEAL[1], HEAL[2]]
SOFTLEAF = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
BLADE = [LEAF[1], GRASS[3], GRASS[5], LEAF[4]]


def leaf(a: Big, pts: Sequence[Pt], w: float, ramp: Ramp, r0: float = 0.9) -> None:
    """잎자루에서 배가 부르고 끝이 뾰족한 잎"""
    n = len(pts)
    rr = [r0 + (w - r0) * math.sin(math.pi * min(1, (i + 0.35) / (n - 0.3))) for i in range(n)]
    rr[-1] = 0.5
    m = a.limb(pts, rr, ramp, sep=INK, full=True, bias=0.05)
    a.line(pts[:-1] + [((pts[-1][0] + pts[-2][0]) / 2, (pts[-1][1] + pts[-2][1]) / 2)], ramp[0], m)


def petal(a: Big, x: float, y: float, deg: float, ln: float, w: float, ramp: Ramp, point: bool = False, bias: float = 0) -> None:
    p, q = polar((x, y), deg, ln * 0.5), polar((x, y), deg, ln)
    a.limb([(x, y), p, q], [w * 0.5, w, 0.6 if point else w * 0.8], ramp, sep=ramp[0] if point else INK, full=True, bias=bias)


def broken_twig(a: Big, x: float, y: float, s: float = 1) -> None:
    """떨어진 가지 토막. 이것이 발이다"""
    m = a.limb([(x - 9, y - 1), (x, y), (x + 8 * s, y - 0.6)], [1.7, 2, 1.8], TWIG, sep=INK, full=True)
    a.limb([(x + 5 * s, y - 1), (x + 9 * s, y - 5)], [1.2, 0.8], TWIG, sep=INK, full=True)
    a.ell(x - 9.4, y - 1, 1, 1.7, [PAPER[2]])
    a.line([(x - 4, y), (x + 1, y + 0.6)], DIRT[1], m)


BUD = {"k": INK, "w": WHITE, "p": ROSE[2], "r": ROSE[1], "m": RED[0], "y": BRASS[3], "d": RED[0], "o": FOX[1]}


def redbud(f: int) -> Big:
    """뾰족한 동백. 불같은 성미가 자는 얼굴에도 남아 있다"""
    a = Big(48, 48)
    broken_twig(a, 24, 43)
    if f in (0, 1, 2):
        b = f if f < 2 else 0
        k = 1 if f == 2 else 0
        leaf(a, [(28, 36), (33, 33 + b), (38, 34 + b), (42 + k, 38 + b - k * 8)], 3.6, DARKLEAF)
        a.limb([(24, 42), (24, 38)], [1.8, 1.8], SOFTLEAF[:3], sep=INK, full=True)
        if k:
            petal(a, 19, 33, 128, 13, 4, CAMEL, True)
            petal(a, 30, 33, 48, 14, 4, CAMEL, True, -0.2)
        m = a.puff(a.shape([(24, 15 + b + k), (28, 21 + b), (33, 27 + b), (33.4, 33 + b * 0.6), (30, 38), (24, 39.6), (18, 38), (14.6, 33 + b * 0.6), (15, 27 + b), (20, 21 + b)]), CAMEL, 9, sep=INK, full=True, bias=0.05)
        # 소용돌이로 겹친 꽃잎 끝
        a.line([(24, 16 + b), (27, 21 + b), (26, 25 + b)], RED[0], m)
        a.line([(18, 24 + b), (22, 23 + b), (26, 25 + b), (31, 24 + b)], RED[0], m)
        for q in ([(17, 39), (15, 36), (15.4, 33.6)], [(22, 40), (21, 37.4), (22, 35.6)], [(28, 40), (28.6, 37), (28, 35)], [(31, 38.6), (33.4, 36), (33, 33)]):
            a.limb(q, [2, 1.8, 0.5], DARKLEAF[1:], sep=INK, full=True)
        rows = [["kk......kk", ".kkk..kkk.", "..........", ".kkk..kkk.", "p........p", "...kkk...."],
                ["kk......kk", ".kkk..kkk.", "..........", ".kkk..kkk.", "p........p", "....kk...."],
                [".........k", "kk....kkkk", "wkkk.kkwww", "wwkk..kkww", "p........p", "..kkkk...."]][f]
        face(a, 23, 30 + b, rows, BUD)
        leaf(a, [(19, 37), (14, 34 + b), (10, 36 + b), (6 - k, 40 + b - k * 9)], 3.6, DARKLEAF)
    elif f == 3:
        # 활짝 핀다
        a.limb([(24, 42), (24, 36)], [1.8, 1.8], SOFTLEAF[:3], sep=INK, full=True)
        leaf(a, [(28, 38), (34, 38), (39, 35), (44, 30)], 3.6, DARKLEAF)
        leaf(a, [(20, 38), (14, 38), (9, 35), (4, 30)], 3.6, DARKLEAF)
        for d in (54, 126, 198, -18, 270):
            petal(a, 24, 25, d, 13.4, 7.4, CAMEL)
        a.ell(23.6, 25, 9, 8.6, [FOX[2], BRASS[2], BRASS[3]], sep=INK, full=True)
        for i in range(12):
            x, y = polar((23.6, 25), i * 30, 7.4)
            a.stamp(x, y, [(0, 0)], FIRE[4])
            a.stamp(x + 1, y + 1, [(0, 0)], FOX[1])
        face(a, 23, 25, ["kk......kk", "wkkk..kkkw", "wwkk..wkkw", ".wk....wk.", "p........p", "..kkkkkk..", "..kwwwwk..", "...kkkk..."], BUD)
    else:
        a.limb([(24, 42), (26, 33), (22, 26), (17, 27)], [1.8, 1.7, 1.6, 1.6], SOFTLEAF[:3], sep=INK, full=True)
        leaf(a, [(27, 36), (32, 36), (36, 39), (38, 42)], 3.2, DARKLEAF)
        a.pose(-112, (24, 28), (-8, 2))
        m = a.puff(a.shape([(24, 15), (28, 20), (33, 26), (33.4, 32), (30, 37), (24, 38.6), (18, 37), (14.6, 32), (15, 26), (20, 20)]), CAMEL, 9, sep=INK, full=True, bias=0.05)
        a.line([(18, 23), (22, 22), (26, 24), (31, 23)], RED[0], m)
        for q in ([(17, 38), (15, 35), (15.4, 32)], [(24, 39), (24, 36), (24, 34)], [(31, 37.6), (33.4, 35), (33, 32)]):
            a.limb(q, [2, 1.8, 0.5], DARKLEAF[1:], sep=INK, full=True)
        c = a.at(24, 27)
        a.pose()
        face(a, c[0], c[1], ["k..k..k..k", ".kk....kk.", "k..k..k..k", "..........", "p..mmm...p", "...mmm...."], BUD)
        leaf(a, [(21, 28), (24, 21), (30, 19), (35, 20)], 3, DARKLEAF)
    return finish(a, FOOT)


def folded_peony(a: Big, b: float) -> None:
    """겹겹이 오므린 둥근 꽃송이"""
    blush = [ROSE[1], ROSE[2], GLOW]
    for x, y, rx, ry, rot, c in (
        (24, 22, 6, 5.4, 0, blush), (18.6, 24.6, 6.6, 7.4, -24, PEONY[:3]), (29.4, 24.6, 6.6, 7.4, 24, [IV[1], IV[2], IV[3]]),
        (15.6, 30, 5, 7.4, 6, PEONY[:3]), (32.6, 30, 5, 7.4, -6, [IV[1], IV[2], IV[3]]),
    ):
        a.ell(x, y + b, rx, ry, c, rot=rot, sep=INK, full=True)
    a.ell(24, 31 + b * 0.8, 10.6, 8.4 - b * 0.3, PEONY[1:], sep=ROSE[1], full=True, bias=-0.05)


def whitebud(f: int) -> Big:
    """둥근 작약. 두 잎을 모아 쥐고 잔다"""
    a = Big(48, 48)
    broken_twig(a, 24, 43)
    if f in (0, 1, 2):
        b = f if f < 2 else 0
        k = 1 if f == 2 else 0
        leaf(a, [(28, 37), (35, 36 + b), (40, 38 + b), (43, 42)] if not k else [(29, 37), (36, 34), (41, 30), (44, 25)], 3.2, SOFTLEAF)
        a.limb([(24, 42), (24, 38)], [2, 2], SOFTLEAF[:3], sep=INK, full=True)
        if k:
            for d in (150, 118, 62, 30):
                petal(a, 24, 29, d, 13.6, 5, PEONY)
        folded_peony(a, b)
        a.limb([(13.6, 34 + b * 0.5), (18, 38.6), (24, 39.6), (30, 38.6), (34.6, 34 + b * 0.5)], [1, 2.2, 2.4, 2.2, 1], SOFTLEAF, sep=INK, full=True)
        rows = [["k...k..k...k", ".kkk....kkk.", "............", "pp........pp", ".....kk....."],
                ["k...k..k...k", ".kkk....kkk.", "............", "pp........pp", "....kkk....."],
                ["............", ".kkk....kkk.", "kwwkk..kwwkk", ".kkk....kkk.", "pp...kk...pp"]][f]
        face(a, 23, 29.6 + b, rows, BUD)
        if k:
            leaf(a, [(19, 38), (12, 35), (7, 31), (3.4, 26)], 3.2, SOFTLEAF)
        else:
            leaf(a, [(15, 36 + b), (11, 38 + b), (15, 40), (21, 38 + b)], 2.6, SOFTLEAF)
            leaf(a, [(33, 36 + b), (36, 39 + b), (30, 40), (24, 38 + b)], 2.6, SOFTLEAF)
    elif f == 3:
        a.limb([(24, 42), (24, 36)], [2, 2], SOFTLEAF[:3], sep=INK, full=True)
        leaf(a, [(28, 38), (34, 39), (40, 38), (45, 34)], 3, SOFTLEAF)
        leaf(a, [(20, 38), (14, 39), (8, 38), (3, 34)], 3, SOFTLEAF)
        for r, w, n, ph in ((13.6, 5.6, 9, 10), (9.6, 5.4, 7, 30)):
            for i in range(n):
                petal(a, 24, 23, ph + i * 360 / n, r, w, PEONY if r > 11 else [ROSE[2], GLOW, WHITE])
        a.ell(23.6, 23.6, 8.4, 7.6, [GLOW, WHITE], sep=INK, full=True, bias=0.4)
        face(a, 23, 23.6, [".kkk....kkk.", "k...k..k...k", "............", "pp.k....k.pp", "...kkkkkk...", "....kmmk....", ".....kk....."], BUD)
    else:
        a.limb([(24, 42), (22, 34), (26, 28)], [2, 1.8, 1.8], SOFTLEAF[:3], sep=INK, full=True)
        leaf(a, [(21, 36), (15, 35), (10, 38), (8, 42)], 3, SOFTLEAF)
        a.pose(68, (24, 28), (6, 4))
        folded_peony(a, -2)
        a.limb([(14, 32), (18, 36), (24, 37), (30, 36), (34, 32)], [1, 2.2, 2.4, 2.2, 1], SOFTLEAF, sep=INK, full=True)
        c = a.at(24, 26)
        a.pose()
        face(a, c[0], c[1], ["k..k....k..k", ".kk......kk.", "k..k....k..k", "............", "pp..kmmk..pp", ".....kk....."], BUD)
    return finish(a, FOOT)


def lily_leaves(a: Big, back: bool, k: float = 0) -> None:
    """뿌리에서 활처럼 휘는 긴 잎"""
    for q in ([[(26, 42), (32, 32), (38, 29 - k), (43, 33 - k * 3)], [(24, 42), (29, 30), (33, 24 - k), (39, 24 - k * 2)]] if back else [[(22, 42), (16, 33), (11, 31 - k), (6, 36 - k * 3)]]):
        leaf(a, q, 2.1, BLADE, 1.4)


def lily_spindle(a: Big, pts: Sequence[Pt]) -> None:
    """가는 밑동에서 위로 부푼 긴 봉오리. 밑은 풀빛, 끝은 주홍이라 바나나로 보이지 않는다"""
    rr = [1.6, 3.6, 6, 0.6]
    m = a.limb(pts, rr, LILY, sep=INK, full=True, bias=0.04)
    _, t = along(a, pts, rr)
    q = spline(pts, 12)
    for c, lit, on in ((FIRE[2], FIRE[3], t > 0.78), (FIRE[1], FIRE[2], t > 0.89), (LEAF[3], LEAF[4], t < 0.24)):
        paint(a, m & on, c)
        paint(a, m & on & (a.xx < np.interp(t, np.linspace(0, 1, len(q)), q[:, 0])), lit)
    # 감긴 꽃잎의 이음매
    for t0, t1, s0, s1 in ((0.8, 0.98, 0.7, 0.1), (0.8, 0.92, -0.6, 0.2)):
        line = []
        for k in np.linspace(0, 1, 7):
            u = t0 + (t1 - t0) * k
            x, y = (float(np.interp(u, np.linspace(0, 1, len(q)), q[:, n])) for n in (0, 1))
            w = float(np.interp(u, np.linspace(0, 1, 4), rr))
            line.append((x + w * (s0 + (s1 - s0) * k), y))
        a.line(line, FOX[1], m)


def goldbud(f: int) -> Big:
    """길쭉한 원추리. 하품을 달고 산다"""
    a = Big(48, 48)
    broken_twig(a, 24, 43)
    if f in (0, 1, 2):
        b = f if f < 2 else 0
        k = 1 if f == 2 else 0
        lily_leaves(a, True, k * 3 - b)
        a.limb([(24, 42), (24.6, 36)], [1.7, 1.7], BLADE[:3], sep=INK, full=True)
        if k:
            petal(a, 21, 25, 116, 12, 2.4, LILY, True)
            petal(a, 27, 25, 58, 12, 2.4, LILY, True, -0.2)
        # 옆 가지에 달린 어린 봉오리
        a.limb([(25, 40), (32, 36 + b * 0.5), (36, 29 + b)], [1.4, 1.4, 1.4], SOFTLEAF[1:], sep=INK, full=True)
        a.limb([(36, 28 + b), (37.4, 23 + b), (38 - k, 17 + b)], [1.7, 2.7, 0.6], LILY[:3], sep=INK, full=True, tip=(FIRE[1:3], 0.8))
        a.limb([(36, 29.4 + b), (36.4, 27 + b)], [1.6, 1.5], SOFTLEAF[2:])
        lily_spindle(a, [(24.6, 41), (24.8, 34 + b * 0.5), (24, 24.6 + b), (22.6, 13.6 + b * 1.4)])
        rows = [["kkk..kkk", "........", "p..kk..p", "...kk..."], ["........", "kkk..kkk", "p..kk..p", "..kmmk..", "...kk..."], ["k......k", ".kk..kk.", "wkw..wkw", "p......p", "..kkkk.."]][f]
        face(a, 24.4, 26.4 + b, rows, BUD)
        lily_leaves(a, False, k * 3 - b)
    elif f == 3:
        lily_leaves(a, True, 4)
        lily_leaves(a, False, 4)
        a.limb([(24, 42), (24.6, 32)], [1.7, 1.7], BLADE[:3], sep=INK, full=True)
        a.limb([(24.6, 36), (24, 28)], [2.4, 6], LILY, sep=INK, full=True)
        # 여섯 갈래로 젖혀진 나팔
        for d in (90, 34, 146, 200, -20):
            tip = polar((24, 21), d, 17 if d != 90 else 15)
            a.limb([(24, 22), polar((24, 21), d + (6 if d < 90 else -6 if d > 90 else 0), 10), (tip[0], tip[1] + (3 if d != 90 else 0))], [3.6, 3.6, 0.6], LILY, sep=INK, full=True)
        a.ell(24, 22, 7.6, 7, [FIRE[2], FIRE[3], BRASS[3]], sep=INK, full=True, bias=0.1)
        for dx in (-3, 0, 3):
            a.line([(24 + dx * 0.6, 16), (24 + dx, 12.6 + abs(dx) * 0.4)], FIRE[2])
            a.stamp(24 + dx, 11.6 + abs(dx) * 0.4, [(0, 0), (0, 1)], FOX[0])
        face(a, 23.6, 22.4, ["kkk..kkk", "........", "pkkkkkkp", ".kmmmmk.", ".kmrrmk.", "..kkkk.."], BUD)
    else:
        lily_leaves(a, True, -3)
        a.limb([(24, 42), (25, 32), (20, 26), (15, 28)], [1.7, 1.6, 1.6, 1.6], BLADE[:3], sep=INK, full=True)
        a.limb([(24, 40), (29, 36), (33, 38)], [1.2, 1.1, 1], BLADE[:3], sep=INK, full=True)
        a.limb([(33, 38), (36, 40), (38, 43)], [1.6, 2.2, 0.6], LILY[:3], sep=INK, full=True)
        lily_spindle(a, [(17, 24), (13, 29), (11.4, 35), (13, 44)])
        face(a, 11.6, 33, ["k.k..k.k", ".k....k.", "k.k..k.k", "p..mm..p", "...mm..."], BUD)
    return finish(a, FOOT)


# ================================================================ 왕: 꽃뿔 사슴
KW, KH, KX = 144, 128, 84


class Wide(Big):
    """큰 칸에서 limb을 칠할 때 둘레만 잘라 셈한다. 결과는 같고 훨씬 빠르다"""

    def limb(self, pts: Sequence[Pt], radii: Sequence[float], ramp: Ramp, sep: str | None = None, bias: float = 0,
             clip: np.ndarray | None = None, tip: tuple[Ramp, float] | None = None, full: bool = False,
             bands: tuple[Ramp, float, float] | None = None, fur: tuple[float, float] | None = None) -> np.ndarray:
        q = np.array([self.at(*p) for p in pts])
        # 곡선이 점 밖으로 부풀 수 있어 넉넉히 두른다
        pad = max(radii) * 1.4 + 4 + float(np.abs(np.diff(q, axis=0)).max()) * 0.3
        x0, y0 = (max(0, math.floor(v - pad)) for v in q.min(0))
        x1, y1 = (min(n, math.ceil(v + pad)) for v, n in zip(q.max(0), (self.w, self.h)))
        out = np.zeros((self.h, self.w), bool)
        if x1 <= x0 or y1 <= y0:
            return out
        sub = Big(x1 - x0, y1 - y0)
        sub.cv.paste(self.cv.im.crop((x0, y0, x1, y1)), 0, 0)
        sub.ang, sub.piv, sub.off = self.ang, self.piv, (self.off[0] - x0, self.off[1] - y0)
        out[y0:y1, x0:x1] = sub.limb(pts, radii, ramp, sep, bias, None if clip is None else clip[y0:y1, x0:x1], tip, full, bands, fur)
        self.cv.im.paste(sub.cv.im, (x0, y0))
        return out


KFOOT = 125
FUR = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
FUR_FAR = [ROCK[0], DIRT[0], DIRT[1], DIRT[2]]
MANE = [IV[0], IV[1], IV[2], IV[3], WHITE]
MANE_FAR = [IV[0], IV[1], IV[2]]
BARK = [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
BARK_FAR = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
MOSS = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]

BLOOM = {
    "red": [
        "...kkkkk...", "..krRRrrk..", ".krRRkrrrk.", "krRRrkrrrdk", "kRRkyyyrrdk", "krkyYwYykdk",
        "krryYYyrrdk", "krrkyykrrdk", ".krrrkrrdk.", "..kddkddk..", "...kkkkk...",
    ],
    "white": [
        "...kkk.kkk...", "..kwwwkwwwk..", ".kwwwwkwwwik.", "kwwpwwwwwpwik", "kwwwppwppwwik", ".kwwpPyPpwik.",
        "kwwwwyYywwwik", "kwwwpPyPpwwik", "kwiwppwppwiik", ".kiwwwwwwiik.", "..kiiikiiik..", "...kkk.kkk...",
    ],
    "gold": [
        "....kkk....", "...kYYyk...", ".kkkYYykkk.", "kYYykykyyyk", "kYYyooyyygk", ".kyyoeoygk.",
        "..kyyooyk..", ".kYyykyygk.", ".kYygkkygk.", "..kkk.kkk..",
    ],
}
BLOOM_C = {
    "k": INK, "r": RED[2], "R": RED[3], "d": RED[1], "y": BRASS[2], "Y": BRASS[3], "w": WHITE, "i": IV[2],
    "p": ROSE[2], "P": ROSE[1], "o": FIRE[2], "g": BRASS[1], "e": FOX[0],
}
FALLING = {
    "red": [
        ".....k.....", "....kRk....", "...kRrrk...", "..kRRrrdk..", ".kRRrrrddk.", ".kRrrrrrdk.", "kRrkrrrkrdk",
        "krrrkkkrrdk", "kgrrrrrrgdk", "kGgkgrgkgGk", ".kkGgGgGkk.", "...kkkkk...",
    ],
    "white": [
        "...kkkkk...", ".kkwwkwwkk.", "kwwwwkwwwik", "kwwwwwwwwik", "kwkwwwwkwik", "kwwkwwkwwik", "kpwwwwwwpik",
        "kGwwwwwwiGk", ".kGGwwwGGk.", "..kkGGGkk..", "....kkk....",
    ],
    "gold": [
        ".kk.k.kk.", "kYYkYkyyk", ".kkYYykk.", "..kYyyk..", "..kYyyk..", ".kYyyygk.", ".kYyyygk.", ".kkyykyk.", ".kYkkygk.",
        ".kYyyygk.", "..kGGGk..", "...kGk...", "....k....",
    ],
}


def bloom(a: Big, x: float, y: float, kind: str) -> None:
    g = BLOOM[kind]
    a.grid(x - len(g[0]) // 2, y - len(g) // 2, g, BLOOM_C)


def loose_petals(a: Big, pts: Sequence[tuple[int, int, str]]) -> None:
    """흩날리는 꽃잎 한 장"""
    c = {"r": (RED[3], RED[2]), "w": (WHITE, IV[2]), "y": (BRASS[3], BRASS[2])}
    for i, (x, y, k) in enumerate(pts):
        g = [[".kkk.", "kaabk", ".kabk", "..kk."], [".kk..", "kaak.", "kabbk", ".kkk."], ["..kk.", ".kaak", "kabk.", ".kk.."]][i % 3]
        a.cv.grid(x, y, g, {"k": INK, "a": c[k][0], "b": c[k][1]})


# 뿔은 정수리를 원점으로 하는 나무다. (점들, 굵기)
BOUGHS = (
    ([(13, -11), (24, -15), (34, -13), (42, -19)], (3.2, 2.6, 2, 0.9)),
    ([(26, -15), (31, -22), (37, -26)], (2, 1.6, 0.8)),
    ([(16, -20), (24, -27), (27, -34)], (2.4, 1.9, 0.8)),
    ([(15, -24), (8, -29), (6, -35)], (2, 1.6, 0.8)),
    ([(4, 2), (12, -9), (16, -20), (15, -32)], (4.6, 3.8, 2.8, 1)),
)
BOUGHS_FAR = (
    ([(-12, -10), (-23, -12), (-32, -9), (-40, -15)], (3, 2.4, 1.9, 0.9)),
    ([(-25, -12), (-31, -19), (-38, -23)], (2, 1.6, 0.8)),
    ([(-17, -19), (-25, -26), (-29, -33)], (2.3, 1.8, 0.8)),
    ([(-16, -24), (-9, -28), (-7, -34)], (2, 1.5, 0.8)),
    ([(-4, 2), (-11, -8), (-17, -19), (-17, -32)], (4.4, 3.6, 2.6, 1)),
)
FLOWERS = (
    (-40, -15, "red"), (-32, -8, "gold"), (-37, -24, "white"), (-28, -33, "red"), (-22, -13, "white"), (-17, -32, "gold"), (-24, -23, "gold"),
    (-7, -34, "white"), (-14, -20, "red"), (6, -35, "red"), (1, -26, "gold"), (15, -32, "white"), (27, -33, "gold"), (37, -26, "red"),
    (24, -23, "red"), (42, -18, "white"), (32, -14, "gold"), (13, -20, "white"), (22, -13, "red"),
)
SPRIGS = (
    (-40, -15, 232), (-32, -8, 262), (-37, -24, 150), (-28, -33, 130), (-22, -9, 260), (-7, -34, 70), (15, -32, 80), (37, -26, 40),
    (42, -18, 0), (34, -12, 300), (20, -10, 280), (27, -34, 60), (-15, -28, 100),
)


def antlers(a: Big, x: float, y: float, rot: float, full: bool, sway: float = 0) -> None:
    """나무처럼 자란 뿔. full이면 꽃이 만발하고, 아니면 잎 한 장만 남는다"""
    a.pose(rot, (0, 0), (x, y))
    for boughs, c in ((BOUGHS_FAR, BARK_FAR), (BOUGHS, BARK)):
        for pts, rr in boughs:
            m = a.limb(pts, rr, c, sep=INK, full=True, bias=0.05)
            a.line([mix(pts[0], pts[1], 0.4), mix(pts[1], pts[2], 0.3)], c[0], m)
    if full:
        for u, v, d in SPRIGS:
            a.pose(rot, (0, 0), (x, y))
            u, v = a.at(u + sway * v * -0.03, v)
            a.pose()
            q = [(u, v), polar((u, v), d - rot, 5), polar((u, v), d - rot - 8, 10)]
            leaf(a, q, 2.8, [LEAF[1], LEAF[2], LEAF[3], LEAF[4]])
        a.pose(rot, (0, 0), (x, y))
        for u, v, k in FLOWERS:
            bloom(a, u + sway * v * -0.03, v, k)
    else:
        leaf(a, [(-40, -15), (-43, -11), (-42, -5)], 2.4, [FOX[0], FOX[1], FOX[2]])
    a.pose()


def mix(p: Pt, q: Pt, k: float) -> Pt:
    return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)


def king_leg(a: Big, pts: Sequence[Pt], far: bool = False, thigh: float = 9, lift: float = 0) -> None:
    """(엉덩이나 어깨, 무릎, 발목, 발굽). 발목에 흰 털이 덮인다. lift는 발굽이 들린 각도"""
    c = FUR_FAR if far else FUR
    hip, knee, ankle, (x, y) = pts
    clip = a.yy < KFOOT
    for d, ln, w in ((200, 7, 2.7), (184, 4, 3)):
        a.limb([(x + 1, y), polar((x, y), d - lift, ln)], [3.2, w * 0.8], [HAIR[0], HAIR[1], HAIR[2]], sep=INK, full=True, clip=clip)
    a.limb([knee, ankle, (x + 1, y - 2)], [3.8, 2.8, 3], c, sep=INK, full=True)
    a.limb([hip, mix(hip, knee, 0.55), knee], [thigh, thigh * 0.66, 3.9], c, sep=INK, full=True)
    if thigh > 10 and not far:
        for u, v, w in ((-3, -3, 1.8), (3, 1, 1.6), (-4, 5, 1.4), (2, 9, 1.2)):
            a.ell(hip[0] + u, hip[1] + v, w, w * 0.9, [DIRT[4]])
    for dx in (3.4, 0, -2.6):
        a.limb([(ankle[0] + dx * 0.7, ankle[1] - 1), (mix(ankle, (x, y), 0.6)[0] + dx * 1.2, y - 1.4)], [1.8, 0.6], MANE_FAR if far else MANE[1:4], sep=INK if dx > 3 else None, full=True, clip=clip)


def trunk(a: Big, x: float, y: float, rot: float, bird: str = "sit", hop: float = 0) -> None:
    """등에 이끼가 덮이고 엉덩이 위에 새 둥지가 얹힌 몸통. (x, y)는 배의 가운데"""
    a.pose(rot, (0, 0), (x, y))
    # 짧은 꼬리
    a.limb([(29, -8), (35, -8), (38, -3)], [3.4, 3.8, 1], MANE[1:], sep=INK, full=True)
    m = a.puff(a.shape([(-29, -4), (-23, -16), (-8, -18), (8, -16), (22, -18), (31, -11), (33, 0), (28, 11), (14, 14), (-6, 17), (-22, 14)]), FUR, 14, sep=INK, full=True, bias=0.04)
    for u, v, w in ((4, -2, 2), (12, 2, 1.6), (0, 6, 1.5), (19, -5, 1.8), (9, 8, 1.3), (-6, 1, 1.5)):
        a.ell(u, v, w, w * 0.9, [DIRT[5]], clip=m)
    # 이끼
    g = a.shape([(-22, -17), (-8, -21), (8, -19), (22, -21), (31, -14), (33, -6), (28, -8), (25, -2), (20, -9), (14, -10), (11, -3), (7, -10), (0, -11), (-3, -5), (-8, -11), (-16, -10), (-20, -13)], False)
    g = a.puff(g, MOSS, 6, sep=INK, full=True, bias=0.05)
    paint(a, g & ((a.xx * 3 + a.yy * 5) % 11 == 0), LEAF[4])
    paint(a, g & ((a.xx * 5 + a.yy * 2) % 13 == 0), LEAF[1])
    for u, d in ((-14, 100), (-9, 70), (29, 40)):
        a.limb([(u, -18), polar((u, -18), d, 6)], [0.8, 0.8], SOFTLEAF[1:3], sep=INK, full=True)
        a.ell(*polar((u, -18), d, 7), 1.6, 1.4, SOFTLEAF[2:], sep=INK, full=True)
    # 새 둥지
    nx, ny = a.at(13, -24)
    a.pose(rot + (12 if bird == "fly" else 0), (0, 0), (nx, ny))
    if bird != "fly":
        chick(a, -1, -9.6 - hop, bird)
    else:
        for u in (-3, 3):
            a.ell(u, -3.4, 3, 3.6, [TEAL[2], TEAL[3], WHITE], sep=INK, full=True)
    straw = np.random.default_rng(5)
    for i in range(11):
        u = -12 + i * 2.4
        a.limb([(u * 0.8, 1 + straw.uniform(-2, 2)), (u * 1.16, -1.6 + straw.uniform(-3, 1.6))], [0.9, 0.6], [DIRT[2], DIRT[4]], sep=INK, full=True)
    n = a.puff(a.shape([(-12, -3), (12, -3), (11, 3), (6, 6.4), (-6, 6.4), (-11, 3)]), [DIRT[0], DIRT[1], DIRT[3], DIRT[4]], 5, sep=INK, full=True)
    for i in range(16):
        u, v = straw.uniform(-10, 9), straw.uniform(-2.4, 5)
        a.line([(u, v), (u + straw.uniform(3, 6), v + straw.uniform(-2, 2))], [DIRT[5], DIRT[1], DIRT[3]][i % 3], n)
    a.pose()


CHICK = {
    "sit": ["....k.k...", "...kYkYk..", "..kyyyyyk.", ".kykyyyyyk", "ookyykyyyk", ".kppyyyyyk", ".kwwwyyyk.", ".kwwwwyyk."],
    "sing": ["....k.k...", "...kYkYk..", "o.kyyyyyk.", "ookkyyyyyk", ".okyyykyyk", "ookppyyyyk", ".kwwwyyyk.", ".kwwwwyyk."],
    "hide": ["..........", "..........", "....k.k...", "...kYkYk..", "..kyyyyyk.", ".kwkywkyyk", ".kkkykkyyk", ".kpyoypyyk"],
    "gift": ["...kkk....", "..krRrk...", "..kRyrk...", "..krrrk...", "..kyyyyyk.", ".kykyyyyyk", "ookyykyyyk", ".kppyyyyyk", ".kwwwyyyk."],
}
CHICK_C = {"k": INK, "y": TEAL[2], "Y": TEAL[3], "o": FIRE[2], "p": ROSE[2], "w": IV[3], "r": RED[2], "R": RED[3]}
CHICK_FLY = ["kk........kk", "kYk.k.k..kYk", "kyYkYkYkkYyk", ".kyyyyyyyyk.", "..kkwkywkkk.", "..kykkykkyk.", "..kpyooypk..", "...kwwwwk...", "....kwwk....", "....o..o...."]


def chick(a: Big, x: float, y: float, kind: str) -> None:
    g = CHICK[kind]
    a.grid(x - 5, y - len(g) + 5, g, CHICK_C)


def mane(a: Big, top: Pt, base: Pt, sway: float = 0, ln: float = 34) -> None:
    """도포 자락처럼 늘어진 목털. 아래 겹부터 얹는다"""
    a.limb([top, mix(top, base, 0.5), base], [12, 14, 15], MANE_FAR + [IV[3]], sep=INK, full=True)
    for t, n, w, k, spread in ((0.92, 6, 4.6, 1.0, 6.4), (0.5, 5, 4.6, 0.82, 6.2), (0.12, 4, 4.4, 0.66, 6)):
        c = mix(top, base, t)
        for i in range(n):
            j = [0, n - 1, 1, n - 2, 2, n - 3][i] if n > 4 else [3, 0, 2, 1][i]
            u = (j - (n - 1) / 2) * spread
            L = ln * k * (1 - 0.05 * abs(j - (n - 1) / 2) ** 1.6)
            q = [(c[0] + u * 0.8, c[1] - 2), (c[0] + u + sway * 0.3, c[1] + L * 0.5), (c[0] + u * 1.12 + sway, c[1] + L)]
            m = a.limb(q, [w, w * 0.92, 0.6], MANE, sep=IV[0] if 0 < j < n - 1 else INK, full=True, bias=0.08 - 0.06 * j)
            a.line([(q[0][0] + 1, q[0][1] + L * 0.3), (q[1][0] + 1, q[1][1] + 2)], IV[1], m)


def cord(a: Big, c: Pt, w: float, sway: float = 0) -> None:
    """목털을 도포처럼 여민 술띠와 두루마리"""
    x, y = c
    for dx, ln in ((-2, 15), (3, 11)):
        t = (x + dx + sway, y + ln)
        a.limb([(x, y), t], [1.1, 1.1], RED[1:], sep=INK, full=True)
        a.limb([t, (t[0] + sway * 0.3, t[1] + 6)], [1.8, 2.8], RED[1:], sep=INK, full=True)
    a.limb([(x - w, y - 5), (x - w * 0.4, y - 0.6), (x, y), (x + w * 0.6, y - 1.6), (x + w, y - 7)], [1.7] * 5, RED[1:], sep=INK, full=True)
    # 시를 적은 두루마리
    a.limb([(x - 6 + sway * 0.4, y + 3), (x + 6 + sway * 0.4, y + 1)], [3.3, 3.3], [PAPER[1], PAPER[2], PAPER[3], WHITE], sep=INK, full=True)
    for u in (-7.4, 7.4):
        a.ell(x + u + sway * 0.4, y + 2 - u * 0.16, 1.5, 2.4, LACQ[2:], sep=INK, full=True)
    a.limb([(x + sway * 0.4, y - 1.4), (x + 0.4 + sway * 0.4, y + 5)], [1, 1], RED[1:3])


KEYES = {
    "verse": (["k.....k", "kk...kk", ".kkkkk.", "..k.k.."], ["k......k", "kk....kk", ".kkkkkk.", "..k..k.."]),
    "stern": (["kkk....", "wkkkkk.", "wkkkwkk", "wkkkww.", ".www..."], [".....kkk", ".kkkkkkw", "kkwkkkww", ".wwkkkww", "..wwwww."]),
    "joy": (["..kkk..", ".kk.kk.", "kk...kk", "k.....k"], ["..kkkk..", ".kk..kk.", "kk....kk", "k......k"]),
    "tight": (["kk.....", ".kkk...", "...kkk.", ".kkk...", "kk....."], ["......kk", "...kkk..", ".kkk....", "...kkk..", "......kk"]),
    "shy": ([".kkkkk.", "kwwwwwk", "wwwwkkw", "wwwwkkw", ".wwwkw."], [".kkkkkk.", "kwwwwwwk", "wwwwwkkw", "wwwwwkkw", ".wwwwkw."]),
    "shyblink": ([".......", ".kkkkk.", "kkkkkkk", "..k.k.."], ["........", ".kkkkkk.", "kkkkkkkk", "..k..k.."]),
}


def king_head(a: Big, x: float, y: float, rot: float, eyes: str, mouth: str, blush: bool = False, brow: float = 0, sway: float = 0, ear: float = 0) -> None:
    """눈썹과 수염이 허연 늙은 얼굴"""
    a.pose(rot, (0, 0), (x, y))
    # 귀. 뒤에 붓을 꽂았다
    a.limb([(-7, -5), (-14, -7 + ear), (-21, -4 + ear * 2)], [3.4, 4.4, 1], FUR_FAR[1:], sep=INK, full=True)
    p, q = (10, -2), (30, -15)
    a.limb([p, q], [1.4, 1.4], [LACQ[2], LACQ[4], FOX[3]], sep=INK, full=True)
    a.limb([(30, -15), (33, -17), (37.6, -21.4)], [2.4, 2.8, 0.6], [IV[1], IV[3], WHITE], sep=INK, full=True)
    a.limb([(35, -18.8), (37.6, -21.4)], [1.7, 0.6], [INK])
    a.limb([(12, -4), (20, -5 + ear), (29, 0 + ear * 2)], [3.8, 5.2, 1.1], FUR, sep=INK, full=True)
    a.limb([(15, -3.6), (21, -3.6 + ear), (26, -1 + ear * 1.6)], [1.6, 2.4, 0.8], [ROSE[0], ROSE[1], ROSE[2]])
    # 턱수염
    for u, v, s_, w in ((-15, 14, -3, 2.8), (-5, 13, 4, 2.8), (-10, 15, 0, 3.6)):
        ln = 22 if w > 3 else 15
        m = a.limb([(u, v - 3), (u + s_ * 0.6 + sway * 0.4, v + ln * 0.5), (u + s_ + sway, v + ln)], [w, w * 0.9, 0.6], MANE[1:], sep=INK, full=True)
        a.line([(u, v + 2), (u + s_ * 0.6 + sway * 0.4, v + ln * 0.5)], IV[1], m)
    a.ell(3, -1, 13.6, 12.4, FUR, sep=INK, full=True, bias=0.08)
    m = a.limb([(0, 2), (-9, 6), (-15, 8)], [11, 8.8, 7.4], FUR, bias=0.12)
    c = a.limb([(-3, 13), (-11, 13), (-18, 11)], [4, 6, 5], [DIRT[4], PAPER[2], PAPER[3], IV[3]], clip=m, bias=0.05)
    # 콧등의 흰 줄
    a.limb([(-1, -9), (-6, -2), (-13, 2)], [1.4, 2.4, 2], [DIRT[4], DIRT[5]], clip=m | c | a._alpha())
    a.ell(-20.4, 4.4, 4, 3.2, [INK, HAIR[0], HAIR[1]], sep=INK, full=True)
    a.px([(-22, 3), (-21, 3)], STEEL[4])
    # 볼털
    for p0, p1, p2 in (((14, 0), (17, 5), (22, 9)), ((12, 4), (15, 10), (18, 16)), ((8, 7), (9, 13), (10, 19))):
        a.limb([p0, p1, p2], [2.6, 2.6, 0.6], MANE[1:], sep=INK, full=True)
    a.pose()
    lg = {"k": INK, "w": WHITE}
    a.pose(rot, (0, 0), (x, y))
    for (ex, ey), rows, w in zip(((-9.6, 0.4), (4.6, 0.4)), KEYES[eyes], (7, 8)):
        bx, by = a.ip(ex, ey)
        a.cv.grid(bx - w // 2, by - len(rows) // 2, rows, lg)
    if blush:
        for u, v in ((-13, 4.6), (6, 4.8)):
            a.stamp(u, v, [(i, j) for i in range(5) for j in range(3) if (i + j) % 2 == 0 or j == 1], ROSE[2])
    if mouth == "calm":
        a.line([(-21, 9.6), (-17, 11.4), (-11, 12.4), (-6, 10.6)], INK)
    elif mouth == "wry":
        a.line([(-20, 11.6), (-18, 10), (-15, 12), (-12, 10), (-9, 12), (-6, 10)], INK)
    elif mouth == "set":
        a.line([(-21, 12.6), (-15, 10.4), (-7, 12.6)], INK)
    else:
        w, h = (5.4, 5) if mouth == "sing" else (6.6, 5.6)
        g = a.ell(-13, 13.4, w, h, [RED[0]], rot=-12, sep=INK, full=True)
        a.ell(-13, 17, w * 0.7, 3, [ROSE[1], ROSE[2]], clip=g)
    # 늘어진 흰 눈썹
    for q in ([(-7, -7 - brow * 0.4), (-11, -9), (-16, -7 + brow), (-19.6, -1 + brow)], [(1, -8 - brow * 0.4), (7, -10), (13.6, -8 + brow), (18.6, -1 + brow)]):
        a.limb(q, [1.3, 2, 1.8, 0.6], MANE[1:], sep=INK, full=True)
    a.pose()


def dirt_kick(a: Big, pts: Sequence[tuple[float, float, float]]) -> None:
    for x, y, r in pts:
        a.ell(x, y, r, r * 0.82, [DIRT[2], DIRT[3], DIRT[4], DIRT[5]], sep=INK, full=True)


def fallen(a: Big) -> None:
    """발치에 수북이 진 꽃잎"""
    rng = np.random.default_rng(11)
    ramps = (RED[1:], [IV[2], IV[3], WHITE], BRASS[1:])
    for row, (y, n) in enumerate(((KFOOT - 4.6, 15), (KFOOT - 1.6, 26))):
        for i in range(n):
            x = 7 + (i + (0.5 if row == 0 else 0)) * 130 / n + float(rng.uniform(-1.6, 1.6))
            # 위 겹은 드문드문 쌓여 무더기로 보인다
            if row == 0 and i % 4 == 3:
                continue
            a.ell(x, y - float(rng.uniform(0, 1)), 3.3, 2, ramps[int(rng.integers(3))], rot=float(rng.uniform(-30, 30)), sep=INK, full=True)


def flowerstag(name: str, full: bool = True) -> Big:
    a = Wide(KW, KH)
    b = 1 if name == "breathe" else 0
    still = name in ("idle", "breathe")
    if not full and still:
        fallen(a)
    if still or name == "cast":
        king_leg(a, [(70, 92), (72, 107), (71, 117), (68, 122)], True)
        king_leg(a, [(100, 90), (103, 105), (99, 116), (96, 122)], True, 10)
        trunk(a, 86, 82 + b, 0, ("sing" if name == "cast" else "sit") if full else "gift", 1 - b)
        king_leg(a, [(109, 85 + b * 0.5), (116, 104), (112, 116), (109, 122)], False, 11)
        if name == "cast":
            king_leg(a, [(62, 92), (48, 98), (46, 109), (41, 113)], False, 8, 20)
        else:
            king_leg(a, [(64, 91 + b * 0.5), (62, 107), (61, 117), (58, 122)], False, 8)
        hx, hy, rot = {"idle": (44, 55, 0), "breathe": (44, 56, 0), "cast": (50, 56, 11)}[name]
        if not full:
            hy += 4
        antlers(a, hx + 5, hy - 10, {"cast": 11}.get(name, 0) + (0 if full else -5), full, 3 if name == "cast" else b * 0.8)
        mane(a, (hx + (8 if name == "cast" else 10), hy + 6), (62, 83 + b), -7 if name == "cast" else b, 34)
        cord(a, (58, 86 + b), 14, -6 if name == "cast" else b * 0.6)
        eyes, mouth = {"idle": ("verse", "calm"), "breathe": ("verse", "calm"), "cast": ("joy", "sing")}[name] if full else (("shyblink" if b else "shy"), "wry")
        king_head(a, hx, hy, rot, eyes, mouth, not full, 0 if full else -1.4, 0, 0 if full else 4)
    elif name == "ready":
        king_leg(a, [(82, 93), (84, 108), (82, 117), (79, 122)], True)
        king_leg(a, [(112, 88), (120, 103), (116, 116), (113, 122)], True, 10)
        trunk(a, 96, 83, -5, "hide")
        king_leg(a, [(119, 84), (129, 101), (126, 115), (123, 122)], False, 11)
        antlers(a, 57, 60, -13, full, -2)
        # 앞발로 땅을 긁는다
        king_leg(a, [(70, 96), (54, 98), (50, 110), (45, 114)], False, 8, 24)
        mane(a, (59, 76), (74, 87), 7, 28)
        cord(a, (71, 92), 13, 4)
        king_head(a, 48, 70, -13, "stern", "set", False, 2)
        dirt_kick(a, [(62, 121, 3), (68, 119, 2), (72, 122, 2.4), (64, 114, 1.5)])
    elif name == "strike":
        king_leg(a, [(82, 96), (74, 108), (63, 116), (58, 122)], True)
        king_leg(a, [(112, 86), (127, 97), (131, 110), (134, 118)], True, 10, -30)
        trunk(a, 94, 84, -9, "hide")
        king_leg(a, [(117, 84), (130, 100), (134, 113), (136, 121)], False, 12, -20)
        king_leg(a, [(78, 97), (84, 111), (76, 118), (72, 122)], False, 8)
        antlers(a, 56, 75, -44, full, 0)
        mane(a, (62, 86), (74, 90), 15, 25)
        cord(a, (76, 97), 11, 8)
        king_head(a, 51, 88, -34, "stern" if full else "tight", "set" if full else "shout", not full, 2, 8, 3)
    else:
        king_leg(a, [(74, 92), (66, 100), (56, 103), (50, 100)], True, 9, 40)
        king_leg(a, [(102, 92), (98, 107), (104, 116), (102, 122)], True, 10)
        trunk(a, 90, 84, 9, "fly")
        king_leg(a, [(112, 94), (122, 107), (117, 117), (114, 122)], False, 12)
        king_leg(a, [(68, 92), (74, 107), (66, 117), (62, 122)], False, 8)
        antlers(a, 58, 48, 17, full, 5)
        mane(a, (62, 64), (68, 82), -8, 32)
        cord(a, (62, 86), 14, -7)
        king_head(a, 51, 58, 13, "tight", "shout", not full, -2, -5, -4)
    plug(a, 20)
    a = finish(a, KFOOT)
    if name == "cast":
        for x, y, k in ((3, 52, "red"), (118, 28, "gold"), (17, 74, "white"), (3, 92, "gold"), (15, 106, "red")):
            a.cv.grid(x, y, FALLING[k], {**BLOOM_C, "g": LEAF[3], "G": LEAF[4]})
        loose_petals(a, [(20, 60, "w"), (112, 46, "r"), (3, 74, "y"), (22, 92, "r"), (128, 50, "w")])
        # 뿔이 흔들린 자취
        for q in ([(4, 40), (2, 32), (5, 24)], [(9, 38), (7, 32), (9, 27)], [(121, 24), (119, 16), (114, 9)], [(126, 21), (124, 13), (119, 6)]):
            dash(a, [(*q[0], *q[1]), (*q[1], *q[2])], WHITE)
    elif name == "hurt":
        a.cv.grid(124, 30, CHICK_FLY, CHICK_C)
        if full:
            loose_petals(a, [(10, 40, "r"), (18, 60, "w"), (6, 74, "y"), (118, 16, "w"), (126, 52, "r"), (28, 78, "r"), (14, 96, "w"), (116, 8, "y")])
    elif name == "strike" and full:
        loose_petals(a, [(64, 32, "r"), (78, 40, "w"), (74, 22, "y"), (90, 48, "r")])
    if not full and still:
        a.cv.grid(13, 50 + b * 2, ["..k..", ".kbk.", "kwbbk", "kbbbk", ".kkk."], {"k": INK, "w": WHITE, "b": BLUE[3]})
    return a


COLS = (("idle", "breathe", "ready", "strike", "cast", "hurt"), ("idle", "breathe", "strike", "hurt"))


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """꽃가지. 붉은 꽃과 흰 꽃이 핀 짧은 가지. 24x24"""
    a = Big(24, 24)
    a.limb([(4, 21), (9, 15), (15, 10), (19, 3)], [1.5, 1.4, 1.2, 0.7], TWIG, sep=INK, full=True)
    a.limb([(11, 13), (17, 14), (20, 17)], [1.1, 1, 0.6], TWIG, sep=INK, full=True)
    leaf(a, [(8, 16), (11, 20), (16, 21.4)], 2.2, DARKLEAF)
    leaf(a, [(14, 10), (11, 6), (12, 2.4)], 2.2, DARKLEAF)
    a.ell(19, 3.6, 1.8, 2.2, CAMEL, rot=30, sep=INK, full=True)
    bloom(a, 7, 10, "red")
    bloom(a, 18, 14, "white")
    return a.outline().cv


# ---------------------------------------------------------------- 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "waterdeer": waterdeer, "roe": roe, "stagbeetle": stagbeetle, "deer": deer,
    "redbud": redbud, "whitebud": whitebud, "goldbud": goldbud,
}


def show(out: Path, rows: Sequence[Sequence[Cv]], kings: Sequence[Sequence[Cv]]) -> None:
    """풀밭과 굴 바탕에 4배로 모아 보고, 1배로도 본다"""
    mobs = sheet(rows, 48, 48)
    flat = [c for row in kings for c in row]
    king = sheet([flat[:3], flat[3:6], flat[6:8], flat[8:]], KW, KH)
    one = Image.new("RGBA", (mobs.width + 32 + king.width, max(mobs.height, king.height)), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 0))
    one.alpha_composite(charm().im, (4, mobs.height + 8))
    one.alpha_composite(king, (mobs.width + 32, 0))
    for name, bg in (("grass", "#606c3c"), ("cave", "#30281f")):
        preview(one, out / f"deerwood_{name}.png", 4, bg)
        preview(one, out / f"deerwood_{name}_1x.png", 1, bg)


def main() -> None:
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        check(name, sheet([row], 48, 48))
        rows.append(row)
    save(sheet(rows, 48, 48), "mobs_deerwood.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    kings = [[flowerstag(n, i == 0).cv for n in cols] for i, cols in enumerate(COLS)]
    for i, row in enumerate(kings):
        for n, cv in zip(COLS[i], row):
            px = np.array(cv.im)
            edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
            assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"flowerstag {i} {n}: 반투명 픽셀"
            assert not ((edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)).any(), f"flowerstag {i} {n}: 가장자리 잘림"
            assert int(np.nonzero(px[:, :, 3])[0].max()) == KFOOT, f"flowerstag {i} {n}: 발바닥"
    im = sheet(kings, KW, KH)
    assert not off_palette(im), off_palette(im)
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(im, "boss_flowerstag.png", {
        "fw": KW, "fh": KH, "ox": KX, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), rows, kings)


if __name__ == "__main__":
    main()
