"""곁 사냥터 "거미 숲": 깡충거미, 무당거미, 땅거미, 새끼거미, 실뭉치와 길쌈 어멈, 실타래 노리개.

실행: python3 tools/art/den_spiderwood.py [--preview 폴더]
결과: public/assets/mobs_spiderwood.png/json(48x48, 다섯 칸씩 한 줄에 한 종), public/assets/boss_weaver.png/json(여섯 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import GROUND, Big, build, finish, polar
from mob_kit import WHITE, Pt, Ramp, along, check, face, paint, spline
from pix import INK, PAL, Cv, preview, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"]
RED, FIRE, FOX, ROSE, BRASS = P["red"], P["fire"], P["fox"], P["rose"], P["brass"]
STEEL, ROCK, BLUE, PURPLE, TEAL, LEAF = P["steel"], P["rock"], P["blue"], P["purple"], P["teal"], P["leaf"]
GLOW = P["glow"][0]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

SILK = [STEEL[2], STEEL[3], STEEL[4], WHITE]  # 거미줄
WOOD = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]


# ---------------------------------------------------------------- 함께 쓰는 것
def dash(a: Big, pts: Sequence[tuple[float, float, float, float]], c: str = IV[3]) -> None:
    """빠르기를 보이는 짧은 줄"""
    for x0, y0, x1, y1 in pts:
        a.limb([(x0, y0), (x1, y1)], [0.6, 0.6], [c])


def bits(a: Big, pts: Sequence[tuple[int, int]], c: str, d: str) -> None:
    """튀어 오른 부스러기. 외곽선까지 스스로 그린다"""
    for x, y in pts:
        a.cv.grid(x, y, [".kk.", "kcck", "kcdk", ".kk."], {"k": INK, "c": c, "d": d})


def stars(a: Big, pts: Sequence[tuple[int, int]]) -> None:
    for x, y in pts:
        a.cv.grid(x, y, ["..k..", ".kyk.", "kywyk", ".kyk.", "..k.."], {"k": INK, "y": BRASS[3], "w": WHITE})


def strand(a: Big, pts: Sequence[Pt], c: Ramp = (STEEL[3],), r: float = 0.6, sep: str | None = INK) -> None:
    """실 한 가닥"""
    a.limb(pts, [r] * len(pts), c, sep=sep, full=True)


def ringed(a: Big, pts: Sequence[Pt], rr: Sequence[float], c: Ramp, bands: Ramp, n: float, duty: float = 0.4, sep: str | None = INK) -> np.ndarray:
    """마디마다 띠를 두른 다리"""
    m = a.limb(pts, rr, c, sep=sep, full=True)
    _, t = along(a, pts, rr)
    on = m & ((t * n) % 1 < duty)
    for i, col in enumerate(c):
        px = np.array(a.cv.im)
        hit = on & (px[:, :, :3] == [int(col[k : k + 2], 16) for k in (1, 3, 5)]).all(-1)
        paint(a, hit, bands[min(i, len(bands) - 1)])
    return m


# ---------------------------------------------------------------- 깡충거미
FUZZ = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
FUZZ_FAR = [BLUE[0], BLUE[1], BLUE[2]]
SOCK = [IV[1], IV[2], IV[3], WHITE]


def hop_leg(a: Big, pts: Sequence[Pt], far: bool = False, toe: float = -2.6) -> None:
    """무릎이 솟은 다리. 흰 마디와 흰 버선발"""
    x, y = pts[-1]
    sock = SOCK[:3] if far else SOCK
    a.limb([(x, y), (x + toe, y + 0.3)], [1.6, 1.3], sock, sep=INK, full=True)
    ringed(a, pts, [1.9, 1.7, 1.5][-len(pts):], FUZZ_FAR if far else FUZZ, sock, 3.2, 0.3)


def hop_paw(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    ringed(a, pts, [1.7, 1.6, 1.6][-len(pts):], FUZZ_FAR if far else FUZZ, SOCK[:3] if far else SOCK, 3.2, 0.3)
    x, y = pts[-1]
    a.ell(x, y, 2.1, 2, SOCK[:3] if far else SOCK, sep=INK, full=True)


def rump(a: Big, x: float, y: float, rx: float = 8, ry: float = 7, rot: float = 0) -> None:
    """붉은 하트 무늬가 있는 동그란 배"""
    m = a.ell(x, y, rx, ry, FUZZ, rot=rot, sep=INK, full=True)
    u, v = a.ip(x + 1, y - 2)
    for i, j in ((-2, -1), (-1, -1), (1, -1), (2, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):
        if m[v + j, u + i]:
            a.cv.px(u + i, v + j, RED[3] if j < 0 else RED[2])


def orb_eye(a: Big, x: int, y: int, big: bool = True) -> None:
    """온통 까만 눈동자에 빛이 두 점 맺힌 거미 눈"""
    lg = {"k": INK, "w": WHITE, "n": BLUE[1], "u": BLUE[3], "i": IV[3]}
    rows = [
        "..iiii..",
        ".ikkkki.",
        "ikwwkkki",
        "ikwwkkni",
        "ikkkknni",
        "ikkkwnni",
        ".iknnni.",
        "..iiii..",
    ] if big else [".ii.", "iwki", "ikki", ".ii."]
    a.cv.grid(x, y, rows, lg)


def hop_head(a: Big, x: float, y: float, mood: str) -> None:
    """얼굴의 절반이 눈이다. (x, y)는 머리 가운데"""
    # 정수리에 짧게 뻗친 털
    for i, d in ((-1.6, 112), (3.4, 62), (1, 88)):
        a.limb([(x + i, y - 7), polar((x + i, y - 7), d, 5.4)], [1.6, 0.5], FUZZ[1:], sep=INK, full=True)
    m = a.puff(a.shape([(x - 14, y + 1), (x - 11, y - 7), (x - 2, y - 9), (x + 9, y - 8), (x + 14, y - 1), (x + 12, y + 6), (x + 4, y + 9.4), (x - 6, y + 9), (x - 12, y + 6)]), FUZZ, 9, sep=INK, full=True, bias=0.06)
    # 흰 턱수염
    b = m & (a.yy > a.at(x, y + 5)[1])
    paint(a, b, IV[3])
    paint(a, b & (np.floor(a.xx) % 3 == 0) & (a.yy > a.at(x, y + 6)[1]), IV[1])
    u, v = a.ip(x, y)
    if mood in ("wide", "keen"):
        orb_eye(a, u - 11, v - 4)
        orb_eye(a, u - 2, v - 4)
        for i in (-14, 7):
            orb_eye(a, u + i, v - 5, False)
    elif mood == "blink":
        a.cv.grid(u - 11, v - 1, ["k.....k..k.....k", ".k...k....k...k.", "..kkk......kkk.."], {"k": INK})
        # 큰 눈을 감아도 작은 눈은 뜨고 있다
        for i in (-14, 7):
            orb_eye(a, u + i, v - 5, False)
    else:
        a.cv.grid(u - 11, v - 4, [
            "..iiii....iiii..",
            ".iwwwwi..iwwwwi.",
            "iwkkkkwiiwkkkkwi",
            "iwkwwkwiiwkwwkwi",
            "iwkwkkwiiwkkwkwi",
            "iwkwwwwiiwwwwkwi",
            ".iwkkki..ikkkwi.",
            "..iiii....iiii..",
        ], {"k": INK, "w": WHITE, "i": IV[2]})
        for i in (-14, 7):
            a.cv.grid(u + i, v - 5, ["k..k", ".kk.", "k..k"], {"k": INK})
    if mood == "keen":
        a.cv.grid(u - 11, v - 6, ["kk............kk", ".kkkk......kkkk.", "...kkkk..kkkk..."], {"k": INK})
    # 볼과 옥빛 어금니
    for i in (-12, 6):
        a.cv.dots([(u + i + d, v + 4) for d in (0, 1, 2)], ROSE[2])
    if mood == "ouch":
        a.cv.grid(u - 5, v + 4, [".kkk.", "kmmmk", "kttmk", ".kkk."], {"k": INK, "m": RED[0], "t": ROSE[2]})
    elif mood == "keen":
        a.cv.grid(u - 6, v + 4, ["kkkkkkk", "kTwwwTk", ".TkkkT."], {"k": INK, "w": WHITE, "T": TEAL[2]})
    else:
        a.cv.grid(u - 5, v + 4, ["kkkkk", ".TkT.", ".T.T."], {"k": INK, "T": TEAL[2]})


def jegi(a: Big, x: int, y: int, turn: int = 0) -> None:
    """엽전에 한지 술을 단 제기"""
    lg = {"k": INK, "w": IV[3], "d": IV[1], "r": RED[2], "R": RED[3], "b": BRASS[2], "y": BRASS[3]}
    rows = [
        ".k.kk.k..",
        "kRkwwkRk.",
        "krkwdkrwk",
        "kwrwdrwdk",
        ".kwrrrdk.",
        "..kwrdk..",
        ".kkkkkkk.",
        "kyybkbbbk",
        ".kkkkkkk.",
    ]
    if turn:
        rows = [
            "...k..kk.",
            "k.kwkkRk.",
            "wkkwwkrwk",
            "kwwkwdrdk",
            ".kwrrrdk.",
            "..kwrdk..",
            ".kkkkkkk.",
            "kybbkbybk",
            ".kkkkkkk.",
        ]
    a.cv.grid(x, y, rows, lg)


def jumper(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        # 한 발로 제기를 차올린다
        b = f
        hop_leg(a, [(37, 32), (44, 30), (44.4, 43)], True)
        rump(a, 37.4, 28 + b * 0.6, 7.6, 6.6)
        hop_leg(a, [(21, 31), (17, 36), (19, 43)], True)
        hop_head(a, 24, 23.6 + b, "blink" if b else "wide")
        hop_leg(a, [(32, 31 + b), (37, 32), (36.6, 43)])
        hop_leg(a, [(26, 32), (28.6, 37), (28, 43)])
        # 균형을 잡는 팔. 몸 앞에서 뻗어야 꼬리로 보이지 않는다
        hop_paw(a, [(34, 30 + b), (42.6, 27 + b), (43.4, 18 + b * 2)])
        # 차는 다리
        ringed(a, [(18, 32), (11, 36), (5.6, 31 - b)], [1.9, 1.8, 1.6], FUZZ, SOCK, 3.2, 0.3)
        a.limb([(7, 32 - b), (2.6, 29 - b)], [1.8, 1.5], SOCK, sep=INK, full=True)
    elif f == 2:
        # 무릎을 접어 납작 웅크린다. 무릎이 머리보다 높다
        hop_leg(a, [(32, 38), (42, 23), (45, 43)], True)
        rump(a, 36, 36.6, 8, 6)
        hop_leg(a, [(17, 38), (5.6, 24), (5, 43)], True)
        hop_head(a, 24, 34, "keen")
        hop_leg(a, [(34, 42), (39.6, 34), (39.4, 43)])
        hop_leg(a, [(14, 42), (9.4, 35), (11, 43)])
        for i in (18, 29):
            a.ell(i, 43, 2.6, 1.8, SOCK, sep=INK, full=True)
    elif f == 3:
        # 높이 떠서 두 발로 내리찍는다
        hop_leg(a, [(33, 20), (41, 19), (45, 11)], True, 1)
        hop_paw(a, [(16, 13), (9, 12), (5, 5)], True)
        rump(a, 37, 14.6, 8, 7, -30)
        hop_leg(a, [(22, 25), (15, 29), (9, 38)], True, -2.4)
        hop_head(a, 24, 17.6, "keen")
        hop_leg(a, [(28, 26), (26, 34), (17, 41.6)], toe=-3)
        # 뒷다리는 뒤로 뻗친다
        hop_leg(a, [(33, 25), (37, 31), (43, 33)], toe=2)
    else:
        # 제 다리에 걸려 엉덩방아를 찧고 제기를 이마에 맞는다
        hop_leg(a, [(20, 38), (10, 37), (4, 31)], True, -0.6)
        rump(a, 36, 37, 8.6, 6.6)
        hop_paw(a, [(34, 30), (42, 27), (43, 18)], True)
        hop_leg(a, [(33, 40), (41, 41), (45, 34)], True, 0.4)
        hop_head(a, 25, 28.6, "ouch")
        hop_paw(a, [(14, 31), (7, 26), (8, 17)])
        hop_leg(a, [(24, 39), (15, 41.6), (8, 40.6)], toe=-1.8)
        hop_leg(a, [(30, 40), (35, 43), (28, 43)])
    a = finish(a, FOOT)
    if f in (0, 1):
        jegi(a, 1, 13 if f == 0 else 5, f)
    elif f == 2:
        jegi(a, 20, 10)
    elif f == 3:
        dash(a, [(29, 34, 33, 28.6), (24, 43, 27, 39), (9, 32, 12, 28)])
    else:
        jegi(a, 21, 8, 1)
        stars(a, [(13, 8), (34, 9)])
    return a


# ---------------------------------------------------------------- 무당거미
GOLD = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
SILVER = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
HAT = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
NET_C = {"k": INK, "w": WHITE, "l": STEEL[1], "m": RED[0], "t": ROSE[2], "p": ROSE[1], "y": BRASS[3]}
SALT = [
    "kkkkk..kkkkk",
    "kwwkk..kwwkk",
    "kwwkk..kwwkk",
    ".kkk....kkk.",
    "p..........p",
    "..k......k..",
    "...kkkkkk...",
]
SALT_BLINK = [
    "............",
    "............",
    "kkkkk..kkkkk",
    ".kkk....kkk.",
    "p..........p",
    "..k......k..",
    "...kkkkkk...",
]
SALT_HO = [
    "kk........kk",
    "kkkk....kkkk",
    "kwkkk..kkkwk",
    "kwwkk..kwwkk",
    ".kkkkkkkkkk.",
    "..kwwwwwwk..",
    "..kmmmmmmk..",
    "...kttttk...",
    "....kkkk....",
]
SALT_HURT = [
    "kk........kk",
    "..kk....kk..",
    "kk........kk",
    "............",
    "p..kkkkkk..p",
    "..kmttttmk..",
    "...kkkkkk...",
]


def sail_arm(a: Big, pts: Sequence[Pt]) -> None:
    """그물을 다루는 팔. 손끝만 은빛이다"""
    ringed(a, pts, [1.5] * len(pts), [HAIR[0], HAIR[1], HAIR[2]], [BRASS[1], BRASS[2], BRASS[3]], 2.6, 0.4)
    x, y = pts[-1]
    a.ell(x, y, 2.2, 2, SILVER[1:], sep=INK, full=True, bias=0.2)


def stilts(a: Big, pts: Sequence[Pt], far: bool = False, r: float = 1.5) -> None:
    """길고 가는 다리. 검은 바탕에 노란 마디"""
    if far:
        ringed(a, pts, [r] * len(pts), [HAIR[0], HAIR[1]], [BRASS[0], BRASS[1]], 3.4, 0.36)
    else:
        ringed(a, pts, [r] * len(pts), [HAIR[0], HAIR[1], HAIR[2]], [BRASS[1], BRASS[2], BRASS[3]], 3.4, 0.4)
    x, y = pts[-1]
    a.ell(x - 0.4, y, r + 0.4, r + 0.2, [HAIR[0], HAIR[1], HAIR[2]], sep=INK, full=True)


def stripes(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """노랑과 검정과 청록이 번갈아 도는 긴 배"""
    m = a.limb(pts, rr, GOLD, sep=INK, full=True, bias=0.04)
    _, t = along(a, pts, rr)
    k = (t * 3 + 0.1) % 1
    for lo, hi, r in ((0.30, 0.50, [HAIR[0], HAIR[0], HAIR[1], HAIR[1]]), (0.50, 0.76, [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]), (0.76, 0.98, [HAIR[0], HAIR[0], HAIR[1], HAIR[1]])):
        px = np.array(a.cv.im)
        on = m & (k >= lo) & (k < hi)
        for i, c in enumerate(GOLD):
            paint(a, on & (px[:, :, :3] == [int(c[j : j + 2], 16) for j in (1, 3, 5)]).all(-1), r[i])
    paint(a, m & (t > 0.97), HAIR[1])


def straw_hat(a: Big, x: float, y: float, rot: float = 0) -> None:
    """올이 풀린 밀짚모자. (x, y)는 챙의 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    for i, d in ((-14.6, 200), (-11, 214), (13, -28), (15, -12)):
        a.limb([(i * 0.9, 0), polar((i * 0.9, 0), d, 4)], [0.9, 0.5], [HAT[2]], sep=INK, full=True)
    m = a.ell(0, 0, 15, 3.6, HAT, sep=INK, full=True, bias=0.05)
    for i in (-11, -7, 8, 12):
        a.line([(i, 1.6), (i * 0.7, -1)], HAT[0], m)
    c = a.puff(a.shape([(-7.6, -1), (-7, -6), (-3, -8.4), (3, -8.4), (7, -6), (7.6, -1), (0, 0.6)]), HAT, 5, sep=INK, full=True, bias=0.05)
    a.line([(-3, -7), (-4, -3)], HAT[1], c)
    a.line([(3, -7), (4, -3)], HAT[0], c)
    for i, j in ((-7.6, 0), (7.6, 0)):
        a.line([(i, -2.4 + j), (0, -1), (-i, -2.4 + j)], TEAL[1], c)
    a.line([(-7, -3.2), (0, -2), (7, -3.2)], TEAL[2], c)
    a.ang, a.piv, a.off = keep


def mesh(a: Big, m: np.ndarray, gap: float = 8, ph: float = 0, lit: str = WHITE, dim: str = STEEL[3], edge: bool = True) -> None:
    """그물코. 바탕은 비워 두지 않고 어두운 빛으로 깔아 윤곽이 남게 한다"""
    a._sep(m, INK, True)
    paint(a, m, STEEL[0])
    u, v = np.floor(a.xx + a.yy + ph), np.floor(a.xx - a.yy + ph)
    paint(a, m & ((u % gap == 0) | (v % gap == 0)), dim)
    paint(a, m & (u % gap == 0) & (v % gap == 0), lit)
    if edge:
        p = np.pad(m, 1)
        paint(a, m & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]), lit)


def floats(a: Big, pts: Sequence[Pt], c: Ramp = (RED[1], RED[2], RED[3])) -> None:
    """그물 가장자리의 부표"""
    for x, y in pts:
        a.ell(x, y, 2, 1.9, c, sep=INK, full=True, bias=0.1)


def salt_head(a: Big, x: float, y: float, rows: Sequence[str], hat: tuple[float, float, float] | None = (0, 0, 0)) -> None:
    a.ell(x, y, 8.2, 7.4, SILVER, sep=INK, full=True, bias=0.16)
    # 흰 솜털 턱
    a.ell(x - 1, y + 7, 6, 3.6, [IV[2], IV[3]], clip=np.hypot((a.xx - a.at(x, y)[0]) / 8.2, (a.yy - a.at(x, y)[1]) / 7.4) <= 1)
    if hat:
        straw_hat(a, x + 1 + hat[0], y - 6 + hat[1], hat[2])
    face(a, x - 1.4, y + 1.6, rows, NET_C)


def orbweaver(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 어깨에 둘러멘 그물
        n = a.shape([(28, 19 + b), (36, 16 + b), (42, 20 + b), (45, 29 + b), (44, 37 + b), (38, 39 + b), (33, 33 + b), (29, 26 + b)])
        mesh(a, n, 8, b)
        floats(a, [(45, 27 + b), (43.6, 35 + b), (38, 39 + b)])
        stilts(a, [(26, 28 + b), (35, 26 + b), (38, 34), (38.6, 43)], True)
        stilts(a, [(18, 26 + b), (9, 25 + b), (6.4, 34), (6, 43)], True)
        stripes(a, [(23, 24 + b), (23, 31 + b), (25, 39 + b * 0.6)], [4.6, 6.4, 2.8])
        stilts(a, [(26, 24 + b), (31.6, 28 + b), (31, 36), (29.6, 43)])
        stilts(a, [(19, 24 + b), (13, 28 + b), (14, 36), (14.6, 43)])
        salt_head(a, 21.6, 17.4 + b, SALT_BLINK if b else SALT, (0, -1, 0))
        # 그물 자락을 쥔 손
        sail_arm(a, [(28, 25 + b), (35, 25 + b), (34, 18 + b)])
    elif f == 2:
        # 그물을 머리 위로 돌린다
        stilts(a, [(26, 32), (36, 28), (40, 36), (41, 43)], True)
        stilts(a, [(19, 32), (9, 29), (6, 36), (5, 43)], True)
        stripes(a, [(24, 30), (24, 35), (28, 41)], [4.6, 6.0, 2.6])
        stilts(a, [(27, 30), (33, 33), (33, 39), (32, 43)])
        stilts(a, [(20, 30), (14, 33), (14, 39), (13, 43)])
        n = a.shape([(3, 9), (10, 4), (24, 2.4), (38, 4), (45, 9), (40, 13.6), (24, 15), (8, 13.6)])
        mesh(a, n, 8, 2)
        floats(a, [(3.4, 9), (12, 13.6), (24, 15), (36, 13.6), (44.4, 9)])
        sail_arm(a, [(15, 31), (6, 24), (9, 14)])
        sail_arm(a, [(31, 30), (42, 24), (39, 14)])
        salt_head(a, 22, 25.4, SALT_HO, (0, 0.6, 4))
    elif f == 3:
        # 몸을 실어 그물을 던진다
        stilts(a, [(30, 27), (39, 26), (43, 34), (45, 43)], True)
        stilts(a, [(26, 30), (20, 33), (20, 38), (20, 43)], True)
        stripes(a, [(30, 23), (35, 28), (40, 33)], [4.6, 6.2, 3])
        stilts(a, [(31, 28), (35, 34), (33, 39), (33, 43)])
        salt_head(a, 27.4, 17, SALT_HO, (1.4, 0, 14))
        n = a.shape([(18, 23), (13, 15), (5, 10), (2.4, 20), (2, 30), (4, 39), (11, 35), (16, 29)])
        mesh(a, n, 8, 1)
        floats(a, [(5, 10), (2.8, 18), (2.4, 28), (4.4, 38)])
        sail_arm(a, [(30, 26), (24, 30), (15.6, 28)])
        a.ell(15, 14, 2.2, 2, SILVER[1:], sep=INK, full=True, bias=0.2)
    else:
        # 제가 던진 그물을 제가 뒤집어쓴다
        stilts(a, [(28, 30), (38, 31), (42, 25), (44, 18)], True)
        stilts(a, [(20, 30), (11, 32), (6, 27), (4, 21)], True)
        stripes(a, [(25, 26), (26, 33), (29, 39)], [4.6, 6.4, 3.6])
        stilts(a, [(28, 33), (36, 36), (36, 40), (39, 43)])
        stilts(a, [(21, 33), (14, 36), (14, 40), (9, 43)])
        salt_head(a, 23, 21, SALT_HURT, None)
        # 얼굴이 비치게 코만 두른다
        n = a.shape([(8, 28), (11, 17), (18, 11), (27, 11), (35, 17), (39, 29), (31, 32), (23, 30), (15, 32)])
        u, v = np.floor(a.xx + a.yy), np.floor(a.xx - a.yy)
        eyes = (np.abs(a.xx - 21.6) < 7) & (np.abs(a.yy - 22.4) < 5)
        thread = n & ((u % 8 == 0) | (v % 8 == 0)) & ~eyes
        paint(a, thread, IV[3])
        a.limb([(8, 28), (15, 32), (23, 30), (31, 32), (39, 29)], [0.8] * 5, [STEEL[3], IV[3]], sep=INK, full=True)
        floats(a, [(8, 28), (15, 32), (31, 32), (39, 29)])
        straw_hat(a, 27, 9, -16)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [(1, 3, 4, 1.4), (44, 1.4, 46.4, 3)])
    elif f == 3:
        dash(a, [(10, 5, 15, 8), (10, 42, 14, 39)])
    elif f == 4:
        bits(a, [(6, 7), (41, 8)], HAT[3], HAT[1])
    return a


# ---------------------------------------------------------------- 땅거미
CLAY = [ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
SOIL = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
MOSS = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
VEST = [LEAF[0], LEAF[1], LEAF[2], LEAF[3]]
DUSK = {"k": INK, "w": WHITE, "y": BRASS[3], "Y": BRASS[2], "l": ROCK[2], "p": ROSE[1], "m": RED[0], "t": ROSE[2], "i": IV[3], "d": IV[1]}
DUSK_FACE = [
    "..ky.....ky...",
    "..kk.....kk...",
    ".iii......iii.",
    "iiiiii..iiiiii",
    ".kkkkk..kkkkk.",
    ".lkyyl..lkyyl.",
    "..yyy....yyy..",
    "......kk......",
    "...iiikkiii...",
    "..iiikkkkiii..",
    ".ii..iddi..ii.",
]
DUSK_BLINK = [
    "..ky.....ky...",
    "..kk.....kk...",
    "..............",
    ".iii......iii.",
    "iiiiii..iiiiii",
    ".lllll..lllll.",
    ".kkkkk..kkkkk.",
    "......kk......",
    "...iiikkiii...",
    "..iiikkkkiii..",
    ".ii..iddi..ii.",
]
DUSK_RAGE = [
    "..ky.....ky...",
    "ii.........ii.",
    "iiiii...iiiii.",
    ".kkkkk.kkkkk..",
    ".yykyy.yykyy..",
    "..yyy...yyy...",
    "...iiiiiiii...",
    ".iikkkkkkkkii.",
    "ii.kwkwwkwk.ii",
    "i..kmmmmmmk..i",
    "...kmttttmk...",
    "....kkkkkk....",
]
DUSK_HURT = [
    ".iiii....iiii.",
    "iik..k..k..kii",
    "...kk....kk...",
    "..k..k..k..k..",
    "......kk......",
    "...iiikkiii...",
    ".iiikkkkkkiii.",
    "ii..kmttmk..ii",
    ".....kkkk.....",
]


def tuft(a: Big, x: float, y: float, k: float = 1, turn: float = 0) -> None:
    """풀 한 포기"""
    for d, n in ((128, 5), (92, 7), (58, 5.4)):
        a.limb([(x, y), polar((x, y), d + turn, n * k)], [1.2, 0.4], MOSS[1:], sep=INK, full=True)


def lid(a: Big, x: float, y: float, rot: float, rx: float = 18, ry: float = 6, thick: float = 3, hoop: float = 0) -> None:
    """둥근 널문. 가장자리에 이끼가 끼었다. (x, y)는 윗면 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    a.ell(0, thick, rx, ry, [DIRT[0], DIRT[1]], sep=INK, full=True)
    for i in np.linspace(thick - 1, 1, max(1, int(thick) - 1)):
        a.ell(0, i, rx, ry, [DIRT[0], DIRT[1]])
    whole = a.ell(0, 0, rx, ry, [DIRT[2], DIRT[3], DIRT[4]], sep=INK, full=True, bias=0.12)
    # 테를 두르고 안쪽에 널빤지를 길이로 댔다
    a.ell(0, 0, rx - 1.6, ry - 1.2, [DIRT[1]])
    m = a.ell(0, 0, rx - 2.4, ry - 1.8, [DIRT[2], DIRT[3], DIRT[4]], bias=0.05)
    for j in (-0.36, 0.36):
        a.line([(-rx, ry * j), (rx, ry * j)], DIRT[1], m)
    for i in (-0.52, 0.52):
        a.line([(rx * i, -ry), (rx * i, ry)], STEEL[1], m)
        a.line([(rx * i + 1, -ry), (rx * i + 1, ry)], STEEL[0], m)
        for j in (-0.5, 0.5):
            a.stamp(rx * i, ry * j, [(0, 0)], STEEL[3])
    for i, j, r in ((-0.94, 0.3, 3), (0.96, 0.1, 3)):
        a.ell(rx * i, ry * j, r, r * 0.6, MOSS[1:], clip=whole)
    # 문고리
    a.ell(0, 0, 2.6, 1.8, [STEEL[0], STEEL[1], STEEL[2]], sep=INK, full=True)
    q = [(math.cos(math.radians(t)) * 3.4, -3 - hoop - math.sin(math.radians(t)) * (3 + hoop)) for t in range(-90, 271, 30)]
    a.limb(q, [1] * len(q), [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True)
    a.ang, a.piv, a.off = keep


def burrow(a: Big, draw: Callable[[], None], back: Callable[[], None] | None = None) -> None:
    """흙둔덕과 구멍. 뒤쪽 턱, 몸, 앞쪽 턱의 차례로 덮는다"""
    m = a.shape([(2, 44), (6, 38), (14, 34.6), (26, 33.6), (38, 35), (44, 39), (46, 44), (40, 46), (24, 47), (8, 46)])
    a.puff(m, SOIL, 6, sep=INK, full=True, bias=0.04)
    hole = a.ell(24, 38, 16, 4, [INK])
    if back:
        back()
    paint(a, hole, INK)
    body = Big(a.w, a.h)
    keep, a.cv = a.cv, body.cv
    draw()
    top = np.array(a.cv.im)
    a.cv = keep
    # 앞 턱 아래로 내려간 몸은 감춘다
    front = 38 + 4 * np.sqrt(np.clip(1 - ((a.xx - 24) / 16) ** 2, 0, 1))
    top[(a.yy > front) | ((np.abs(a.xx - 24) > 16) & (a.yy > 37))] = 0
    solid = top[:, :, 3] > 0
    near = np.zeros_like(solid)
    for d, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
        near |= np.roll(solid, d, ax)
    paint(a, near & ~solid & a._alpha() & (a.yy <= front), INK)
    a.cv.paste(Image.fromarray(top, "RGBA"), 0, 0)
    # 앞 턱의 빛과 자갈
    r = m & (np.abs(a.yy - front - 1) < 0.8) & (np.abs(a.xx - 24) < 16)
    paint(a, r, SOIL[3])
    a.px([(9, 43), (10, 43), (30, 44), (38, 42), (39, 42)], SOIL[0])
    a.px([(17, 44), (18, 44), (35, 44)], DIRT[4])


def lamp(a: Big, x: float, y: float, sway: float = 0, lit: bool = True) -> None:
    """자루에 매단 초롱. (x, y)는 고리"""
    c = [FIRE[2], FIRE[3], FIRE[4], WHITE] if lit else [ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
    a.pose(sway, (x, y))
    a.line([(x, y), (x, y + 3)], INK)
    if lit:
        a.limb([(x, y + 13), (x, y + 16)], [0.9, 0.6], [RED[2], RED[3]], sep=INK, full=True)
    # 통이 아니라 등으로 보이게 배를 둥글리고 살은 배를 따라 휜다
    m = a.ell(x, y + 8, 4.9, 4.9, c, sep=INK, full=True, bias=0.24)
    for s_ in (-1, 1):
        a.line([(x + s_, y + 4), (x + s_ * 2.4, y + 8), (x + s_, y + 12)], c[1], m)
    for j in (3.4, 12.6):
        a.limb([(x - 2, y + j), (x + 2, y + j)], [0.9, 0.9], [RED[1], RED[2]], sep=INK, full=True)
    a.pose()


def dusk_arm(a: Big, pts: Sequence[Pt], claw: float | None = None, far: bool = False, r: float = 1.9) -> None:
    c = CLAY[:3] if far else CLAY[:4]
    x, y = pts[-1]
    if claw is not None:
        for t in (-34, 0, 34):
            a.limb([(x, y), polar((x, y), claw + t, 5.6)], [1.3, 0.4], [IV[2], IV[3], WHITE], sep=INK, full=True)
    ringed(a, pts, [r, r * 0.9, r * 1.1][-len(pts):], c, [FOX[0], FOX[1]] if far else [FOX[0], FOX[1], FOX[2]], 3, 0.34)


def dusk_head(a: Big, x: float, y: float, rows: Sequence[str]) -> None:
    a.ell(x, y, 10.4, 8.8, CLAY[:4], sep=INK, full=True, bias=0.04)
    face(a, x - 1.2, y, rows, DUSK)


def vest(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    a.limb(pts, rr, VEST, sep=INK, full=True, bias=0.06)


def trapdoor(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f

        def peek() -> None:
            vest(a, [(21, 33 + b), (22, 41)], [8.4, 9.4])
            a.line([(18, 36 + b), (17, 42)], BRASS[2])
            dusk_head(a, 23, 27 + b, DUSK_BLINK if b else DUSK_FACE)

        burrow(a, peek, lambda: lid(a, 26.6, 15.4 + b, 31, 19.4, 7.4, 4))
        # 뚜껑을 받친 손, 문턱을 짚은 손, 초롱을 든 손
        dusk_arm(a, [(30, 36 + b), (39, 35 + b), (38, 27 + b)])
        for i in (21, 30):
            dusk_arm(a, [(i, 37 + b), (i + 1, 41)], r=1.7)
            a.px([(i - 0.4, 42), (i + 1.4, 42)], IV[3])
        a.limb([(5.6, 23 + b), (15, 34 + b)], [0.8, 0.8], [DIRT[2], DIRT[4]], sep=INK, full=True)
        dusk_arm(a, [(18, 38 + b), (12, 38.4 + b), (12.4, 32 + b)])
        lamp(a, 6.4, 23 + b, -8 if b else 0)
        tuft(a, 43.6, 40, 0.8, -10)
        tuft(a, 3.6, 43, 0.6, 10)
    elif f == 2:
        burrow(a, lambda: None)
        # 문틈으로 불빛이 샌다
        a.ell(24, 38.4, 17, 5.6, [FIRE[2], FIRE[3]], sep=INK, full=True)
        lid(a, 24, 32.6, 0, 18, 6.2, 3, 2)
        tuft(a, 43, 41, 0.9, -8)
        tuft(a, 5, 42, 0.8, 8)
    elif f == 3:
        def leap() -> None:
            vest(a, [(20, 22), (26, 30), (25, 42)], [7, 8.4, 8])

        burrow(a, leap, lambda: lid(a, 35, 20, 76, 17, 7, 4))
        dusk_arm(a, [(18, 24), (9, 19), (7, 9.6)], 112, True)
        dusk_arm(a, [(20, 31), (13, 37), (7, 36)], 176, True)
        dusk_head(a, 20.6, 17.4, DUSK_RAGE)
        dusk_arm(a, [(27, 25), (17, 30), (7, 24)], 172)
        dusk_arm(a, [(28, 31), (34, 35), (38, 31)], 60)
        tuft(a, 4, 43, 0.7, 8)
    else:
        def bonk() -> None:
            vest(a, [(23, 34), (24, 42)], [9, 9.6])
            dusk_head(a, 22, 29.4, DUSK_HURT)

        burrow(a, bonk)
        dusk_arm(a, [(14, 38), (9, 30), (9, 23)], 100)
        dusk_arm(a, [(32, 38), (39, 31), (40, 23)], 76)
        lid(a, 24, 14.6, -8, 18, 5.6, 3)
        lamp(a, 7, 30, 16, False)
        tuft(a, 43, 42, 0.7, -8)
    a = finish(a, FOOT)
    if f == 2:
        bits(a, [(3, 30), (41, 27), (12, 24)], DIRT[4], DIRT[2])
    elif f == 3:
        bits(a, [(12, 42), (43, 36), (0, 13)], DIRT[4], DIRT[2])
    elif f == 4:
        stars(a, [(36, 3), (14, 3)])
    return a


# ---------------------------------------------------------------- 새끼거미
PEACH = [ROSE[0], ROSE[1], ROSE[2], GLOW]
MITE = {"k": INK, "w": WHITE, "p": RED[3], "m": RED[0], "t": ROSE[1]}
MITE_FACE = [".kkk...kkk.", "kwwkk.kwwkk", "kwkkk.kwkkk", "kkkkk.kkkkk", ".kkk...kkk.", "p...kkk...p"]
MITE_BLINK = ["...........", "...........", "k...k.k...k", ".kkk...kkk.", "...........", "p...kkk...p"]
MITE_BRAVE = ["kk.......kk", ".kkk...kkk.", "kwwkk.kwwkk", "kkkkk.kkkkk", ".kkk...kkk.", "p.kwkwkwk.p"]
MITE_BITE = ["kk.......kk", ".kkk...kkk.", "kwkkk.kwkkk", ".kkkkkkkkk.", ".kwwkmkwwk.", ".kwkmmmkwk.", ".kmmtttmmk.", "..kkkkkkk.."]
MITE_HURT = ["k.k.....k.k", ".k.......k.", "k.k.kkk.k.k", "...kmmmk...", "p..kttmk..p", "....kkk...."]


def acorn(a: Big, x: float, y: float, rot: float = 0) -> None:
    """도토리깍정이 모자. (x, y)는 테두리 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    a.limb([(0, -4.6), (1.4, -7)], [0.9, 0.8], WOOD[:3], sep=INK, full=True)
    m = a.puff(a.shape([(-7.4, 0), (-5.6, -3.6), (0, -5.4), (5.6, -3.6), (7.4, 0), (0, 1)]), [DIRT[1], DIRT[2], DIRT[3], DIRT[4]], 4, sep=INK, full=True)
    paint(a, m & ((np.floor(a.xx) + np.floor(a.yy)) % 3 == 0), DIRT[1])
    a.ang, a.piv, a.off = keep


def canopy(a: Big, x: float, y: float, w: float, h: float, rot: float = 0, sag: float = 0) -> list[Pt]:
    """거미줄로 짠 낙하산. 실이 묶이는 자리를 돌려준다"""
    a.pose(rot, (0, 0), (x, y))
    hem = [(-w + 2 * w * i / 4, 0) for i in range(5)]
    pts: list[Pt] = [(-w, 0), (-w * 0.9, -h * 0.55), (-w * 0.45, -h * 0.94), (0, -h), (w * 0.45, -h * 0.94), (w * 0.9, -h * 0.55), (w, 0)]
    for i in range(4, 0, -1):
        (x1, _), (x0, _) = hem[i], hem[i - 1]
        pts += [((x0 + x1) / 2 + w * 0.08, -h * 0.2 + sag), ((x0 + x1) / 2 - w * 0.08, -h * 0.2 + sag)]
        if i > 1:
            pts.append((x0, 0))
    m = a.puff(a.shape(pts, False), SILK, 7, sep=INK, full=True, bias=0.1)
    # 살을 따라 내려오는 솔기와 가로로 도는 실
    for i, (hx, _) in enumerate(hem[1:-1]):
        a.line([(0, -h), (hx * 0.86, -h * 0.55), (hx, 0)], STEEL[1] if i == 2 else STEEL[2], m)
    for k in (0.42, 0.74):
        a.line([(-w * (0.5 + k * 0.5), -h * (1 - k)), (-w * 0.3, -h * (1.1 - k)), (w * 0.3, -h * (1.1 - k)), (w * (0.5 + k * 0.5), -h * (1 - k))], STEEL[2], m)
    out = [a.at(hx, 0) for hx, _ in hem]
    a.pose()
    return out


def mite(a: Big, x: float, y: float, rows: Sequence[str], legs: Sequence[tuple[Pt, Pt]], cap: tuple[float, float, float] | None = (0, 0, 0)) -> None:
    """콩알만 한 몸. legs는 몸에서 잰 (무릎, 발끝)"""
    n = len(legs) // 2
    # 옆으로 뻗은 다리 한 쌍을 더해 여섯을 채운다
    for s_ in (-1, 1):
        a.limb([(x + s_ * 6, y + 2), (x + s_ * 11.4, y - 0.6), (x + s_ * 12.6, y + 5)], [1.0, 0.9, 0.7], PEACH[:2], sep=INK, full=True)
    for i, (k, t) in enumerate(legs):
        root = (x + (-3 if i < n else 3), y + 2)
        a.limb([root, (x + k[0], y + k[1]), (x + t[0], y + t[1])], [1.0, 1.0, 0.8], PEACH[1:3], sep=INK, full=True)
    a.ell(x, y, 8, 7.2, PEACH, sep=INK, full=True, bias=0.2)
    if cap:
        acorn(a, x + 0.4 + cap[0], y - 5 + cap[1], cap[2])
    face(a, x - 0.8, y + 1.6, rows, MITE)


def spiderling(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        # 바람을 타고 흔들린다
        b = f
        x, y = (23, 28) if b == 0 else (25, 29)
        c = canopy(a, 23.6 if b == 0 else 24.6, 18 + b, 15, 9.6, -2.6 if b else 2.6)
        for i, p in enumerate(c):
            strand(a, [p, (x - 7.6, y - 3) if i < 2 else (x + 7.6, y - 3) if i > 2 else (x, y - 8)], (IV[2],), 0.5)
        mite(a, x, y, MITE_BLINK if b else MITE_FACE, [((-10, 0), (-8.6, -5)), ((-8, 6), (-10 + b * 2, 7.6)), ((10, 0), (8.6, -5)), ((8, 6), (8 + b * 2, 8))])
    elif f == 2:
        # 줄을 당겨 다리를 오므리고 바람을 가득 담는다
        c = canopy(a, 25, 17.4, 19, 11.6, 0, 0.6)
        x, y = 25, 28.6
        for i, p in enumerate(c):
            strand(a, [p, (x - 7, y - 4) if i < 2 else (x + 7, y - 4) if i > 2 else (x, y - 8)], (IV[2],), 0.5)
        mite(a, x, y, MITE_BRAVE, [((-10, -2), (-7, -6)), ((-7, 6), (-2.4, 7)), ((10, -2), (7, -6)), ((7, 6), (2.4, 7))])
    elif f == 3:
        # 낙하산째 내리꽂아 깨문다
        c = canopy(a, 35, 14, 11, 9.4, 40)
        x, y = 15, 30
        for i, p in enumerate(c):
            strand(a, [p, (x + 1, y - 6) if i < 2 else (x + 7, y - 2) if i > 2 else (x + 4, y - 7)], (IV[2],), 0.5)
        mite(a, x, y, MITE_BITE, [((-10, -5), (-12, -10)), ((-9, 5), (-13, 7)), ((10, -3), (12, -6)), ((6, 8), (2, 10))], (1, -0.6, 10))
    else:
        # 낙하산이 뒤집혀 줄에 칭칭 감긴다
        x, y = 23, 29
        m = a.shape([(20, 22), (10, 16), (6, 6), (12, 9), (16, 5), (21, 9), (26, 5), (30, 9), (37, 6), (34, 16), (27, 22)], False)
        a.puff(m, SILK[:3], 6, sep=INK, full=True)
        for p in ((12, 9), (21, 9), (30, 9)):
            a.line([p, (23.6, 22)], STEEL[1], m)
        a.line([(10, 14), (22, 17), (34, 14)], STEEL[1], m)
        mite(a, x, y, MITE_HURT, [((-10, -2), (-11, -7)), ((-9, 4), (-11, 8)), ((10, -2), (12, -7)), ((8, 5), (10, 9))], None)
        strand(a, [(15, 25), (22, 23.6), (31, 25)], (IV[3],))
        strand(a, [(17, 35), (23, 36), (30, 34)], (IV[3],))
        acorn(a, 39.6, 20, 34)
    a = finish(a, 47)
    if f == 3:
        dash(a, [(33, 34, 37, 31), (28, 40, 32, 37)])
    elif f == 4:
        stars(a, [(2, 19)])
    return a


# ---------------------------------------------------------------- 실뭉치
WRAP = [STEEL[2], IV[2], IV[3], WHITE]


def cocoon(a: Big, pts: Sequence[Pt], seed: int, turns: int = 13, slack: float = 0) -> np.ndarray:
    """실을 비스듬히 겹쳐 감은 뭉치. slack은 실이 들뜬 정도"""
    m = a.puff(a.shape(pts), WRAP, 13, sep=INK, full=True, bias=0.0)
    ys, xs = np.nonzero(m)
    y0, y1 = ys.min(), ys.max()
    rng = np.random.default_rng(seed)
    for i in range(turns):
        y = y0 + 2 + (y1 - y0 - 4) * i / (turns - 1)
        tilt = (4.5 if i % 2 else -3.6) + rng.random() * 2 - 1
        bow = 2.4 + rng.random() * 1.4
        q = [(4, y - tilt), (24, y + bow), (44, y + tilt)]
        g = np.zeros_like(m)
        s = spline([(*a.at(*p), 1) for p in q], 40)
        for u, v, _ in s:
            iu, iv = math.floor(u + 0.5), math.floor(v + 0.5)
            if 0 <= iu < a.w and 0 <= iv < a.h:
                g[iv, iu] = True
        lit = np.roll(g, -1, 0) & m & ~g
        a.tone(g & m, WRAP, -1)
        a.tone(lit, WRAP, 1)
        if i % 4 == 1:
            paint(a, g & m, STEEL[1])
    return m


def foot(a: Big, root: Pt, heel: Pt, toe: Pt) -> None:
    """실뭉치에서 삐져나온 바짓가랑이와 버선발, 짚신. 바지가 어두워야 흰 실과 갈린다"""
    a.limb([heel, toe], [3, 2.6], [IV[1], IV[2], IV[3], WHITE], sep=INK, full=True)
    ankle = (heel[0] + (root[0] - heel[0]) * 0.3, heel[1] + (root[1] - heel[1]) * 0.3)
    a.limb([root, ankle], [3.6, 2.9], P["night"][2:], sep=INK, full=True)
    a.limb([(ankle[0], ankle[1] - 2.4), (ankle[0], ankle[1] + 2.4)], [0.7, 0.7], [RED[2]], sep=INK, full=True)
    dx, dy = toe[0] - heel[0], toe[1] - heel[1]
    n = math.hypot(dx, dy) or 1
    nx, ny = dy / n, -dx / n
    if ny < 0:
        nx, ny = -nx, -ny
    p, q = (heel[0] + nx * 2 - dx / n, heel[1] + ny * 2 - dy / n), (toe[0] + nx * 1.8 + dx / n, toe[1] + ny * 1.8 + dy / n)
    a.limb([p, q], [1.4, 1.4], [PAPER[0], PAPER[2], PAPER[3]], sep=INK, full=True)
    mid = ((heel[0] + toe[0]) / 2, (heel[1] + toe[1]) / 2)
    a.line([(mid[0] - nx * 2.4, mid[1] - ny * 2.4), (mid[0] + nx * 1.6, mid[1] + ny * 1.6)], PAPER[0])


def bobbin(f: int) -> Big:
    a = Big(48, 48)
    if f == 0:
        foot(a, (20, 38), (8, 39), (7, 29))
        cocoon(a, [(27, 3.6), (34, 6.4), (40, 16), (41.6, 28), (38, 40), (31, 44.4), (22, 44.4), (17, 40), (14, 28), (15, 16), (21, 6.4)], 3)
        strand(a, [(38, 40), (43, 42), (46, 38)], (IV[3],))
    elif f == 1:
        # 꿈틀거리며 배가 불룩해지고 발끝을 까딱인다
        foot(a, (20, 38), (8, 39.6), (5.4, 31))
        cocoon(a, [(26, 4.6), (34, 7), (40, 17), (43.4, 29), (40, 40), (32, 44.4), (22, 44.4), (16, 40), (13, 30), (14.6, 17), (19, 7.6)], 3)
        strand(a, [(40, 41), (44, 42.6), (46.4, 40)], (IV[3],))
    elif f == 2:
        # 더 조여들어 허리가 잘록하다
        foot(a, (20, 38), (8, 37.4), (7.8, 26.6))
        cocoon(a, [(27, 1.6), (35, 4), (38.6, 11), (34, 21), (34.6, 26), (40, 35), (36, 43.6), (27, 44.4), (19, 43.6), (15, 36), (19.6, 26), (20, 21), (15.4, 11), (19, 4)], 3, 15)
        for y in (21, 24.6):
            a.limb([(19, y), (27, y + 2), (35, y)], [1.0, 1.1, 1.0], [RED[1], RED[2], RED[3]], sep=INK, full=True)
        a.limb([(35, 22), (41, 18), (46, 19)], [0.8, 0.8, 0.7], [RED[2], RED[3]], sep=INK, full=True)
    elif f == 3:
        # 몸을 튕기며 실을 사방으로 쏜다
        foot(a, (22, 37), (9.4, 40), (5.6, 31.4))
        cocoon(a, [(19, 3), (28, 3), (37, 11), (42, 25), (41, 37), (35, 43.6), (26, 44.4), (19, 41), (16, 30), (13, 17), (14, 8)], 3)
        for q in ([(16, 11), (9, 12), (2, 6)], [(15, 18), (8, 20), (1.4, 16)], [(16, 25), (9, 27), (2, 24)], [(35, 9), (39, 8), (44, 2)], [(41, 20), (44, 19), (46, 13)]):
            strand(a, q, (STEEL[3], WHITE), 0.9)
    else:
        # 실이 풀려 안에서 두 눈이 깜박인다
        foot(a, (21, 37), (7.6, 35), (7.2, 25))
        m = cocoon(a, [(28, 5), (36, 8), (41, 18), (42, 30), (38, 41), (31, 44.4), (22, 44.4), (16, 40), (13, 29), (15, 17), (21, 8)], 3)
        h = a.poly_mask([(18, 18), (25, 15), (36, 16), (39, 21), (33, 25), (21, 26), (16, 23)]) & m
        a._sep(h, INK, True)
        paint(a, h, INK)
        for i in (22, 30):
            a.stamp(i, 20, [(0, -1), (1, -1), (2, -1), (0, 0), (2, 0), (0, 1), (1, 1), (2, 1)], WHITE)
        for q in ([(18, 18), (10, 14), (6, 20), (2, 15)], [(37, 22), (42, 26), (44, 21), (46, 25)], [(29, 6), (33, 1.6), (38, 5), (43, 2)], [(38, 40), (43, 38), (46, 42)], [(22, 26), (23, 31), (27, 32), (26, 37)]):
            strand(a, q, (STEEL[3], WHITE), 0.9)
    a = finish(a, FOOT)
    if f == 2:
        for x, y in ((6, 12), (42, 8), (42, 27)):
            a.cv.grid(x, y, [".k..", "kuk.", "kwuk", ".kk."], {"k": INK, "u": BLUE[4], "w": WHITE})
    return a


# ================================================================ 길쌈 어멈
FW, FH, OX = 144, 112, 76
HIDE = [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]  # 살빛
HIDE_FAR = [PURPLE[0], PURPLE[1], PURPLE[2]]
PLUM = [PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3]]  # 배
TOP = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]  # 노랑 저고리
TOP_FAR = [BRASS[0], BRASS[0], BRASS[1]]
SKIRT = [TEAL[0], TEAL[0], TEAL[1], TEAL[2]]
APRON = [IV[1], IV[2], IV[3], WHITE]
BUN = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]
YARN = [RED[0], RED[1], RED[2], RED[3]]
OAK = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]


def thread(a: Big, pts: Sequence[Pt], c: Ramp = (RED[2], RED[3]), r: float = 0.8) -> None:
    a.limb(pts, [r] * len(pts), c, sep=INK, full=True)


def wheel(a: Big, x: float, y: float, r: float, turn: float, broken: bool = False) -> None:
    """물레. 살 여섯에 줄을 엇걸어 감았다. (x, y)는 굴대"""
    clip = a.yy < GROUND
    # 받침과 기둥. 뒤 기둥이 먼저다
    a.limb([(x + 9, y + 2), (x + 13, GROUND - 5)], [2.2, 2.4], OAK[:4], sep=INK, full=True)
    rim_ = [polar((x, y), turn + 60 * i, r) for i in range(6)]
    for i, p in enumerate(rim_):
        a.limb([(x, y), p], [1.5, 1.5], OAK[1:], sep=INK, full=True)
        # 살 끝의 가로대
        t = turn + 60 * i + 90
        a.limb([polar(p, t, 3.4), polar(p, t, -3.4)], [1.9, 1.9], OAK[1:], sep=INK, full=True)
    for i, p in enumerate(rim_):
        if broken and i in (1, 2):
            continue
        q = rim_[(i + 1) % 6]
        for k in (0.93, 0.99):
            u, v = (x + (p[0] - x) * k, y + (p[1] - y) * k), (x + (q[0] - x) * k, y + (q[1] - y) * k)
            a.limb([u, v], [0.7, 0.7], [PAPER[3]] if k > 0.95 else [PAPER[1]], sep=INK, full=True)
    a.limb([(x - 7, y + 2), (x - 11, GROUND - 5)], [2.2, 2.6], OAK[1:], sep=INK, full=True)
    a.ell(x, y, 4.6, 4.6, OAK[1:], sep=INK, full=True)
    a.ell(x, y, 1.8, 1.8, [BRASS[1], BRASS[3]], sep=INK, full=True)
    # 바닥의 긴 토막
    a.limb([(x - 23, GROUND - 3.6), (x + 21, GROUND - 3.6)], [3, 3], OAK[1:], sep=INK, full=True, clip=clip)
    a.line([(x - 20, GROUND - 4), (x + 2, GROUND - 4)], OAK[1])
    # 왼쪽 끝의 가락과 감기는 다홍 실
    a.limb([(x - 22, GROUND - 4), (x - 22, y + 13)], [1.8, 1.7], OAK[1:], sep=INK, full=True)


def spindle(a: Big, x: float, y: float) -> None:
    """가락에 도톰하게 감긴 실"""
    a.limb([(x - 7, y), (x + 9, y - 1)], [0.9, 0.8], [STEEL[2], STEEL[4]], sep=INK, full=True)
    m = a.puff(a.shape([(x - 4.6, y - 1), (x - 1, y - 4), (x + 3, y - 3.6), (x + 6, y - 1), (x + 3, y + 3), (x - 1, y + 3.6)]), YARN, 4, sep=INK, full=True, bias=0.05)
    for i in (-2, 1, 4):
        a.line([(x + i - 1, y - 4), (x + i, y + 4)], RED[0], m)


def shuttle(a: Big, x: float, y: float, deg: float, k: float = 1) -> None:
    """베틀의 북. 배처럼 뾰족하고 가운데에 실꾸리가 들었다"""
    keep = a.ang, a.piv, a.off
    a.pose(-deg, (0, 0), (x, y))
    a.ell(0, 0, 13 * k, 4 * k, [INK])
    m = a.puff(a.shape([(-13 * k, 0), (-7 * k, -3.6 * k), (0, -4.4 * k), (7 * k, -3.6 * k), (13 * k, 0), (7 * k, 3.6 * k), (0, 4.4 * k), (-7 * k, 3.6 * k)]), [LACQ[1], LACQ[2], LACQ[3], LACQ[4], FOX[3]], 5, sep=INK, full=True, bias=0.05)
    h = a.shape([(-5 * k, 0), (-3 * k, -2 * k), (3 * k, -2 * k), (5 * k, 0), (3 * k, 2 * k), (-3 * k, 2 * k)]) & m
    a._sep(h, INK, True)
    paint(a, h, IV[3])
    for i in (-2, 0, 2):
        a.line([(i * k - 1, -3 * k), (i * k, 3 * k)], IV[1], h)
    for s_ in (-1, 1):
        a.px([(s_ * 12 * k, 0), (s_ * 11 * k, 0)], STEEL[4])
    a.ang, a.piv, a.off = keep


def scissors(a: Big, x: float, y: float, deg: float, gape: float = 16) -> None:
    """무쇠 가위. (x, y)는 쥔 자리"""
    piv = polar((x, y), deg, 9)
    for s_ in (1, -1):
        c = polar((x, y), deg + s_ * 64, 4.4)
        q = [(c[0] + math.cos(math.radians(t)) * 3, c[1] + math.sin(math.radians(t)) * 3) for t in range(0, 361, 45)]
        a.limb(q, [1] * len(q), STEEL[1:4], sep=INK, full=True)
        a.limb([polar(c, deg - s_ * 20, 3), piv], [1.2, 1.4], STEEL[1:4], sep=INK, full=True)
        a.limb([piv, polar(piv, deg + s_ * gape, 9), polar(piv, deg + s_ * gape * 0.8, 17)], [2.1, 1.9, 0.6], STEEL[1:], sep=INK, full=True)
    a.ell(*piv, 1.5, 1.5, [BRASS[2], BRASS[3]], sep=INK, full=True)


def reel(a: Big, x: float, y: float, rot: float = 0, c: Ramp = (BLUE[1], BLUE[2], BLUE[3], BLUE[4])) -> None:
    """실을 감는 실패"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    a.poly([(-5, -8), (5, -8), (4, -5), (4, 5), (5, 8), (-5, 8), (-4, 5), (-4, -5)], DIRT[4], sep=INK, full=True)
    a.line([(-4, -7), (4, -7)], DIRT[5])
    m = a.puff(a.shape([(-6, -4), (6, -4), (6.6, 0), (6, 4), (-6, 4), (-6.6, 0)], False), list(c), 4, sep=INK, full=True, bias=0.05)
    for j in (-2, 0.4, 2.8):
        a.line([(-7, j + 1), (7, j - 1)], c[0], m)
    a.ang, a.piv, a.off = keep


def weaver_arm(a: Big, pts: Sequence[Pt], fingers: float, far: bool = False, open_: bool = False, cap: str | None = None) -> None:
    """저고리 소매를 걷은 팔. cap은 손끝에 낀 골무의 빛깔"""
    c = HIDE_FAR if far else HIDE
    p, q, h = pts
    x, y = h
    for i, t in enumerate((-38, 0, 38) if open_ else (-26, 4, 34)):
        tip = polar(h, fingers + t, 8 if open_ else 6)
        a.limb([h, tip], [1.9, 1.5], c, sep=INK, full=True)
        if cap and i == 1:
            a.ell(*tip, 2.6, 2.4, {"red": YARN[1:], "teal": TEAL[1:]}[cap], sep=INK, full=True)
    a.limb([q, h], [2.9, 2.5], c, sep=INK, full=True)
    a.ell(x, y, 3.4, 3.2, c, bias=0.08)
    # 소매는 팔꿈치를 덮고 자줏빛 끝동을 댔다
    m = ((q[0] * 2.4 + x) / 3.4, (q[1] * 2.4 + y) / 3.4)
    a.limb([q, m], [4.6, 4.4], [LACQ[0], RED[0]] if far else [RED[0], RED[1], RED[2]], sep=INK, full=True)
    a.limb([p, q], [5.4, 4.6], TOP_FAR if far else TOP, sep=INK, full=True)


def hind(a: Big, x: float, y: float, k: float = 1, rot: float = 0) -> None:
    """산만 한 배. 등에 꽃을 수놓은 듯한 무늬가 있다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    # 배 끝의 방적돌기
    a.limb([(20, 7), (28.4, 9)], [4.6, 2], PLUM[1:], sep=INK, full=True)
    # 가장자리의 솜털. 몸보다 먼저 그려 끝만 내민다
    for t in range(-60, 121, 18):
        u, v = 26.4 * k * math.cos(math.radians(t)), -25.6 * math.sin(math.radians(t))
        a.limb([(u * 0.94, v * 0.94), (u * 1.09, v * 1.09 + 0.8)], [2.2, 0.5], PLUM[1:3], sep=INK, full=True)
    m = a.puff(a.shape([(-26 * k, 6), (-24 * k, -12), (-12 * k, -23), (4 * k, -26), (19 * k, -20), (27 * k, -5), (26 * k, 11), (15 * k, 23), (-4 * k, 27), (-20 * k, 21)]), PLUM, 17, sep=INK, full=True, bias=0.05)
    # 모란을 수놓은 듯한 무늬
    cx, cy = 5 * k, -5
    for i in range(6):
        t = 30 + i * 60
        px, py = polar((cx, cy), t, 9.4)
        a.ell(px, py, 6.6, 4.6, [ROSE[0], ROSE[1], ROSE[2]], rot=-t, sep=PURPLE[0], full=True, clip=m, bias=0.02)
        a.line([polar((cx, cy), t, 6), polar((cx, cy), t, 12)], ROSE[0], m)
    a.ell(cx, cy, 5, 5, [BRASS[1], BRASS[2], BRASS[3]], sep=PURPLE[0], full=True, clip=m)
    a.line([(cx - 2, cy), (cx + 2, cy)], BRASS[0], m)
    a.line([(cx, cy - 2), (cx, cy + 2)], BRASS[0], m)
    for t in range(0, 360, 60):
        u, v = polar((cx, cy), t, 16.4)
        a.ell(u, v, 1.9, 1.9, [PAPER[3], GLOW], sep=PURPLE[0], full=True, clip=m)
    a.ang, a.piv, a.off = keep


def gown(a: Big, x: float, y: float, lean: float = 0) -> None:
    """앉은 치마와 앞치마. (x, y)는 허리 가운데"""
    clip = a.yy < GROUND
    # 치마 밑으로 나온 버선코
    for fx in (x - 21, x - 10):
        a.limb([(fx + 6, 106.4), (fx, 106.6), (fx - 4.6, 104)], [3, 3, 1.2], [IV[1], IV[2], IV[3], WHITE], sep=INK, full=True, clip=clip)
    m = a.shape([(x - 11, y - 3), (x + 12, y - 3), (x + 22, y + 12), (x + 29, 96), (x + 31, 107), (x + 16, 110), (x - 10, 109), (x - 22, 106), (x - 24, 94), (x - 18, y + 12)]) & clip
    a.puff(m, SKIRT, 13, sep=INK, full=True, bias=0.05)
    for d, e in ((15, 25),):
        a.fold([(x + d * 0.6, y + 4), (x + d, y + 18), (x + e, 107)], m, SKIRT, 1.3)
    # 무릎까지 덮은 앞치마
    p = a.shape([(x - 11, y - 2), (x + 7, y - 2), (x + 11, y + 14), (x + 12, 98), (x + 1, 102), (x - 13, 101), (x - 21, 96), (x - 18, y + 12)]) & m
    a.puff(p, APRON, 11, sep=INK, full=True, bias=0.0)
    for d, e in ((-6, -12), (2, 3)):
        a.fold([(x + d * 0.6, y + 2), (x + d, y + 14), (x + e, 100)], p, APRON, 1.1)
    # 주머니에 꽂은 바늘겨레와 줄자
    k = a.shape([(x - 9, y + 16), (x + 5, y + 16), (x + 5, y + 27), (x - 2, y + 29), (x - 9, y + 27)], False) & p
    a._sep(k, IV[0], True)
    paint(a, k, IV[2])
    a.line([(x - 9, y + 18), (x + 5, y + 18)], RED[2], k)
    a.limb([(x - 1, y + 15), (x + 2, y + 23), (x - 1, y + 32)], [1.5, 1.5, 1.5], [BRASS[2], BRASS[3]], sep=INK, full=True)
    for j in (17, 20, 23, 26, 29):
        a.px([(x + (1.4 if 18 < j < 28 else 0), y + j)], RED[1])
    # 허리끈
    a.limb([(x - 12, y - 1), (x, y + 1), (x + 13, y - 1)], [2, 2, 2], YARN[1:], sep=INK, full=True)


def bodice(a: Big, x: float, y: float, sway: float = 0) -> None:
    """노랑 저고리. (x, y)는 가슴 가운데"""
    m = a.puff(a.shape([(x - 9, y - 11), (x + 9, y - 12), (x + 17, y - 6), (x + 17, y + 6), (x + 13, y + 12), (x - 11, y + 12), (x - 15, y + 5), (x - 15, y - 5)]), TOP, 11, sep=INK, full=True, bias=0.05)
    a.fold([(x + 9, y - 2), (x + 11, y + 5), (x + 9, y + 11)], m, TOP, 1.2)
    # 흰 동정과 다홍 고름
    a.limb([(x - 8, y - 11), (x - 3, y - 2), (x + 1, y + 4)], [1.7, 1.7, 1.5], [IV[2], WHITE], sep=INK, full=True)
    a.limb([(x + 8, y - 12), (x + 1, y - 3), (x - 3, y + 2)], [1.7, 1.7, 1.5], [IV[2], WHITE], sep=INK, full=True)
    a.limb([(x, y + 2), (x + 3 + sway * 0.4, y + 10), (x + 2 + sway, y + 19)], [1.8, 1.9, 2.2], YARN[1:], sep=INK, full=True)
    a.limb([(x - 1, y + 2), (x - 6 + sway * 0.4, y + 8), (x - 7 + sway, y + 14)], [1.7, 1.8, 2.1], YARN[1:], sep=INK, full=True)
    a.ell(x - 1, y + 2, 2.8, 2.3, YARN[1:], sep=INK, full=True)


# 어멈의 눈. 왼쪽이 먼 눈
MOM_EYES = {
    "smile": (["..kkkk...", ".kkkkkk..", "kk....kk.", "k......k."], ["...kkkkk..", ".kkkkkkkk.", "kk......kk", "k........k"]),
    "calm": ([".........", "k......k.", "kkkkkkkk.", "..kkkk..."], ["..........", "k........k", "kkkkkkkkkk", "..kkkkkk.."]),
    "keen": (["kk.......", "kkkkk....", "wkkkkkk..", "wwkywkk..", ".wkkww..."], [".......kkk", "....kkkkkk", "..kkkkkkww", "..kkykwww.", "...kkwww.."]),
    "glad": ([".kkkkkk..", "kwwwwwwk.", "wwkkkwww.", "wwkykwww.", "wwkkkwww.", ".wwwwww.."], ["..kkkkkkk.", ".kwwwwwwwk", ".wwkkkwwww", ".wwkykwwww", ".wwkkkwwww", "..wwwwwww."]),
    "tight": (["kk.......", "..kkk....", "....kkk..", "..kkk....", "kk......."], [".......kkk", "....kkk...", "..kkk.....", "....kkk...", ".......kkk"]),
}


def mom_head(a: Big, x: float, y: float, eyes: str, mouth: str, tilt: float = 0, pin: bool = True, loose: bool = False) -> None:
    """볼이 통통한 얼굴과 쪽 찐 머리. (x, y)는 얼굴 가운데"""
    a.pose(tilt, (x, y + 12))
    if loose:
        for p, q, r in (((x + 24, y - 5), (x + 31, y - 10), (x + 36, y - 6)), ((x + 27, y), (x + 35, y + 1), (x + 39, y + 7)), ((x + 24, y + 7), (x + 31, y + 12), (x + 31, y + 18))):
            a.limb([p, q, r], [2, 1.5, 0.5], [HAIR[1], HAIR[2], HAIR[3]], sep=INK, full=True)
    b = a.puff(a.shape([(x + 12, y - 4), (x + 18, y - 9), (x + 26, y - 7), (x + 30, y + 1), (x + 27, y + 9), (x + 18, y + 11), (x + 12, y + 5)]), [HAIR[0], HAIR[1], HAIR[2], HAIR[3]], 8, sep=INK, full=True, bias=0.06)
    for k in (2, 5):
        a.line([(x + 14 + k, y - 6), (x + 22 + k * 0.6, y + 1), (x + 15 + k, y + 9)], HAIR[2], b)
    if pin:
        # 비녀 노릇을 하는 베틀의 북
        shuttle(a, *a.at(x + 22, y), 56 - tilt, 1.06)
        a.ang, a.piv, a.off = math.radians(tilt), (x, y + 12), (0.0, 0.0)
    # 뒤통수부터 이마까지 곱게 빗은 머리
    h = a.puff(a.shape([(x - 14, y - 5), (x - 9, y - 14), (x + 1, y - 18), (x + 12, y - 15), (x + 18, y - 5), (x + 16, y + 6), (x + 4, y + 8), (x - 12, y + 4)]), BUN, 10, sep=INK, full=True, bias=0.08)
    m = a.puff(a.shape([(x - 16, y + 1), (x - 12, y - 8), (x - 4, y - 11.4), (x + 4, y - 9), (x + 10, y - 3), (x + 14, y + 4), (x + 12, y + 12), (x + 3, y + 16), (x - 7, y + 16), (x - 16, y + 11), (x - 18, y + 6)]), HIDE, 11, sep=INK, full=True, bias=0.1)
    # 가르마와 머릿결
    for q in ([(x - 6, y - 12), (x, y - 16)], [(x + 5, y - 9), (x + 10, y - 13)], [(x + 12, y - 2), (x + 16, y - 7)]):
        a.line(q, HAIR[3], h & ~m)
    # 이마의 작은 눈 넷. 구슬처럼 까맣다
    for u, v in ((-11, -4.6), (-6, -7.6), (0, -7.8), (5.4, -5.4)):
        a.ell(x + u, y + v, 1.8, 1.7, [INK])
        a.stamp(x + u, y + v, [(-1, -1)], WHITE)
    lg = {"k": INK, "w": WHITE, "y": BRASS[3]}
    for (ex, ey), rows, w in zip(((x - 9.4, y + 1.4), (x + 4.4, y + 1.4)), MOM_EYES[eyes], (9, 10)):
        bx, by = a.ip(ex, ey)
        a.cv.grid(bx - w // 2, by - len(rows) // 2, rows, lg)
    # 연지
    for bx, by in ((x - 14, y + 7), (x + 8.4, y + 7)):
        a.ell(bx, by, 2.6, 2, [ROSE[1], ROSE[2]], clip=m, bias=0.2)
    # 뾰족한 송곳니 둘이 난 입
    lg = {"k": INK, "w": WHITE, "m": RED[0], "t": ROSE[1], "r": RED[2]}
    rows = {
        "smile": ["k........k", "kkkkkkkkkk", ".kw....wk.", "..k....k.."],
        "purse": ["..kkkkkk..", ".krrrrrrk.", "..kkkkkk.."],
        "laugh": ["kkkkkkkkkkkk", "kwwkkkkkkwwk", "kkwmmmmmmwkk", ".kmmmttmmmk.", "..kmttttmk..", "...kkkkkk..."],
        "yelp": ["..kkkkkk..", ".kwmmmmwk.", ".kkmmmmkk.", ".kmmttmmk.", ".kmttttmk.", "..kkkkkk.."],
    }[mouth]
    if mouth == "smile":
        rows = ["k..........k", "kk........kk", ".kkkkkkkkkk.", "..kwk..kwk..", "...k....k..."]
    bx, by = a.ip(x - 3.4, y + 10)
    a.cv.grid(bx - len(rows[0]) // 2, by - len(rows) // 2, rows, lg)
    a.pose()


def yarn_basket(a: Big, x: float, y: float) -> None:
    """바닥에 놓인 실타래 셋"""
    for u, v, r, c in ((9, 0, 5.4, (TEAL[0], TEAL[1], TEAL[2], TEAL[3])), (0, 0.6, 5, YARN)):
        m = a.ell(x + u, y + v, r, r, c, sep=INK, full=True, bias=0.05)
        a.line([(x + u - r, y + v + 1), (x + u + 1, y + v - r)], c[0], m)
        a.line([(x + u - 3, y + v + r), (x + u + r, y + v - 2)], c[0], m)
        a.line([(x + u - r, y + v - 1), (x + u + 2, y + v + r)], c[0], m)


MOM = {
    # 가슴, 얼굴, 눈, 입, 고개
    "idle": ((78, 60), (72, 31), "smile", "smile", 0),
    "breathe": ((78, 61), (72, 32), "calm", "smile", 0),
    "ready": ((80, 60), (76, 32), "glad", "laugh", 5),
    "strike": ((66, 61), (56, 36), "keen", "laugh", -10),
    "cast": ((76, 60), (68, 31), "keen", "smile", -5),
    "hurt": ((82, 62), (80, 35), "tight", "yelp", 12),
}
COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt")


def needle(a: Big, x: float, y: float, deg: float) -> None:
    a.limb([(x, y), polar((x, y), deg, 13)], [0.9, 0.5], [STEEL[3], WHITE], sep=INK, full=True)


def tape(a: Big, pts: Sequence[Pt]) -> None:
    """손에 걸친 줄자"""
    m = a.limb(pts, [1.6] * len(pts), [BRASS[2], BRASS[3]], sep=INK, full=True)
    _, t = along(a, pts, [1.6] * len(pts))
    paint(a, m & ((t * len(pts) * 2.2) % 1 < 0.24), RED[1])


def web(a: Big, x: float, y: float, rx: float, ry: float) -> None:
    """던져진 거미줄. 비스듬히 보여 옆으로 납작하다. 먹선을 먼저 깔아야 실이 만나는 자리가 끊기지 않는다"""
    def at(t: float, k: float) -> Pt:
        return (x + math.cos(math.radians(t)) * rx * k, y - math.sin(math.radians(t)) * ry * k)

    turns = range(0, 361, 45)
    silk: list[tuple[list[Pt], Ramp]] = [([(x, y), at(t, 1.04)], [STEEL[3]]) for t in turns[:-1]]
    for k, c in ((0.56, RED[3]), (1.0, WHITE)):
        # 살과 살 사이의 실은 가운데로 처진다
        silk += [([at(t, k), at(t + 22.5, k * 0.84), at(t + 45, k)], [c]) for t in turns[:-1]]
    for q, _ in silk:
        a.limb(q, [1.2] * len(q), [INK])
    for q, c in silk:
        a.limb(q, [0.6] * len(q), c)


def weaver(name: str) -> Big:
    a = Big(FW, FH)
    b = 1 if name == "breathe" else 0
    (x, y), (hx, hy), eyes, mouth, tilt = MOM[name]
    wx, wy = 28, 78
    turn = {"idle": 0, "breathe": 22, "ready": 40, "strike": 12, "cast": 30, "hurt": 8}[name]
    spool = (wx - 20, wy + 10)  # 가락에서 실이 풀리는 자리
    hind(a, 111, 79 + b * 0.6, 1.02 if b else 1, {"strike": -6, "hurt": 8, "cast": -3}.get(name, 0))
    s1, s2 = (x - 11, y - 4), (x - 11, y + 3)  # 먼 어깨
    n1, n2, n3 = (x + 13, y - 4), (x + 11, y + 4), (x - 6, y + 5)  # 가까운 어깨

    # ---- 등 뒤로 뻗은 먼 팔. 이 팔까지 여섯이다
    q, h, d = {
        "idle": ((104, 45), (114, 21), 70), "breathe": ((104, 46), (114, 23), 70), "ready": ((116, 52), (130, 37), 60),
        "strike": ((98, 46), (112, 32), 40), "cast": ((112, 48), (127, 34), 40), "hurt": ((116, 54), (132, 44), 20),
    }[name]
    far = name in ("strike", "cast", "hurt")
    if not far:
        # 손가락 사이에 끼워 늘어뜨린 줄자. 손이 앞에 와야 쥔 것으로 보인다
        u, v = polar(h, d, 4)
        k = 0.7 if name == "ready" else 1
        tape(a, [(u, v), (u + 6 * k, v), (u + 10 * k, v + 7), (u + 8 * k, v + 14), (u + (12 - b * 2) * k, v + 21)])
    weaver_arm(a, [(x + 7, y - 3), q, h], d, True, far)

    # ---- 물레 뒤에 놓이는 먼 팔
    if name in ("idle", "breathe"):
        scissors(a, 47, 33 + b, 116, 20 if b else 11)
        weaver_arm(a, [s1, (55, 52 + b), (48, 37 + b)], 112, True)
        needle(a, 39, 49 + b, 128)
        thread(a, [(38, 50 + b), (33, 55), (28, 50 + b), (22, 54 + b), (18, 49)], r=0.7)
        weaver_arm(a, [s2, (54, 62 + b), (43, 53 + b)], 150, True)
    elif name == "ready":
        weaver_arm(a, [s1, (52, 44), (47, 21)], 96, True)
        scissors(a, 38, 46, 146, 24)
        weaver_arm(a, [s2, (54, 60), (42, 49)], 150, True)
    elif name == "strike":
        weaver_arm(a, [(x + 2, y - 5), (80, 38), (91, 22)], 60, True, True)
        weaver_arm(a, [s1, (42, 50), (28, 34)], 130, True, True)
    elif name == "cast":
        weaver_arm(a, [s1, (48, 44), (36, 28)], 140, True, True)
        weaver_arm(a, [s2, (50, 58), (36, 48)], 165, True, True)
    else:
        weaver_arm(a, [s1, (59, 44), (53, 24)], 100, True, True)
        weaver_arm(a, [s2, (58, 60), (43, 50)], 150, True, True)
    wheel(a, wx, wy, 23, turn, name == "hurt")
    spindle(a, wx - 20, wy + 11)
    gown(a, {"strike": 76, "hurt": 80}.get(name, 78), 72 + b)
    yarn_basket(a, 122, 103)
    bodice(a, x, y, {"strike": 5, "hurt": -4, "cast": 4}.get(name, 0))

    def face_() -> None:
        mom_head(a, hx, hy, eyes, mouth, tilt, name not in ("strike", "hurt"), name == "hurt")

    if name in ("idle", "breathe"):
        crank = polar((wx, wy), 24 if b else -10, 13)
        a.limb([(wx, wy), crank], [1.8, 1.8], OAK[1:], sep=INK, full=True)
        weaver_arm(a, [n3, (60, 80 + b), (crank[0] + 5, crank[1] + 0.6)], 180, cap="teal")
        reel(a, 117, 41 + b, 14)
        weaver_arm(a, [n1, (106, 63 + b), (113, 49 + b)], 74)
        thread(a, [spool, (22, 68 + b), (42, 62 + b), (62, 70 + b)])
        weaver_arm(a, [n2, (94, 77 + b), (70, 73 + b)], 176, cap="red")
        face_()
    elif name == "ready":
        # 두 팔로 실을 머리 위까지 길게 뽑아 올린다
        weaver_arm(a, [n3, (62, 82), (47, 78)], 180, cap="teal")
        reel(a, 119, 64, 20)
        weaver_arm(a, [n2, (100, 80), (113, 71)], 60)
        face_()
        weaver_arm(a, [n1, (109, 45), (110, 20)], 100, cap="red")
        thread(a, [spool, (22, 52), (44, 13)])
        thread(a, [(44, 13), (78, 7), (111, 12)])
        thread(a, [(111, 12), (118, 14), (119, 22), (124, 25)])
    elif name == "strike":
        # 물레 너머로 몸을 기울여 북을 던진다
        reel(a, 119, 49, 18)
        weaver_arm(a, [n1, (100, 66), (114, 57)], 70)
        weaver_arm(a, [n2, (72, 80), (52, 80)], 178, cap="teal")
        face_()
        thread(a, [(30, 55), (40, 68), (58, 74), (76, 68), (92, 78), (104, 70)])
        weaver_arm(a, [(x + 6, y + 2), (60, 67), (40, 59)], 160, False, True, cap="red")
        shuttle(a, 17, 53, 188, 1.24)
    elif name == "cast":
        # 여섯 손에서 뽑은 실로 거미줄을 짜 확 던진다
        weaver_arm(a, [n2, (98, 78), (114, 68)], 30, False, True)
        weaver_arm(a, [n3, (56, 78), (42, 70)], 160, False, True, cap="teal")
        face_()
        weaver_arm(a, [n1, (106, 42), (102, 19)], 118, False, True, cap="red")
        for q in ([(98, 12), (80, 3), (52, 6), (36, 3), (19, 6)], [(35, 66), (28, 65), (19, 60)]):
            thread(a, q, SILK[1:], 1.0)
        web(a, 17, 33, 15, 28)
    else:
        # 제 실에 제가 엉켜 버둥거린다
        weaver_arm(a, [n3, (62, 82), (47, 74)], 160, False, True, cap="teal")
        weaver_arm(a, [n2, (102, 78), (118, 74)], 10, False, True)
        thread(a, [spool, (24, 70), (44, 84), (66, 74), (86, 82), (104, 66), (88, 54), (64, 62)])
        weaver_arm(a, [n1, (110, 48), (122, 32)], 60, False, True, cap="red")
        face_()
        thread(a, [(58, 48), (72, 55), (92, 50), (106, 40), (116, 44)])
        shuttle(a, 124, 13, -32)
    a = finish(a, GROUND)
    if name == "strike":
        dash(a, [(14, 41, 22, 40), (19, 44, 25, 43)])
    elif name == "hurt":
        stars(a, [(39, 9), (64, 3)])
        for q in ([(30, 52), (34, 44), (28, 40)], [(8, 62), (3, 56), (6, 50)]):
            a.limb(q, [1.6] * 3, [INK])
            a.limb(q, [0.6] * 3, [PAPER[3]])
    elif name == "ready":
        stars(a, [(20, 24)])
    return a


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """실타래. 다홍 실을 감은 실패. 24x24"""
    a = Big(24, 24)
    a.pose(24, (11.5, 11.5))
    a.poly([(5.6, 2), (17.4, 2), (15.6, 6), (15.6, 17), (17.4, 21), (5.6, 21), (7.4, 17), (7.4, 6)], DIRT[3], sep=INK, full=True)
    a.line([(7, 3), (16, 3)], DIRT[5])
    a.line([(7, 20), (16, 20)], DIRT[1])
    m = a.puff(a.shape([(5, 6), (18, 6), (19, 11.5), (18, 17), (5, 17), (4, 11.5)], False), YARN, 6, sep=INK, full=True, bias=0.08)
    for j in (7.6, 10.4, 13.2, 16):
        a.line([(4, j + 0.8), (19, j - 0.8)], RED[0], m)
    a.pose()
    a.limb([(15.4, 17), (18, 21), (21, 19), (20.6, 15.6)], [0.8] * 4, [RED[2], RED[3]], sep=INK, full=True)
    return a.outline().cv


# ---------------------------------------------------------------- 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "jumper": jumper, "orbweaver": orbweaver, "trapdoor": trapdoor, "spiderling": spiderling, "bobbin": bobbin,
}
# 땅과 발 사이의 간격
AIR = {"jumper": {3: (0, 6)}, "spiderling": {0: (6, 14), 1: (6, 14), 2: (6, 14), 3: (2, 14), 4: (4, 14)}}


def show(out: Path, rows: Sequence[Sequence[Cv]], kings: Sequence[Cv]) -> None:
    """풀밭과 굴 바탕에 4배로, 1배로도 모아 본다"""
    mobs, king = sheet(rows, 48, 48), sheet([kings[:3], kings[3:]], FW, FH)
    w, h = max(mobs.width + 32, king.width), mobs.height + king.height
    one = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 0))
    one.alpha_composite(charm().im, (mobs.width + 4, 4))
    one.alpha_composite(king, (0, mobs.height))
    for name, bg in (("grass", "#606c3c"), ("cave", "#30281f")):
        preview(one, out / f"spiderwood_{name}.png", 4, bg)
        preview(one, out / f"spiderwood_{name}_1x.png", 1, bg)


def main() -> None:
    kings = [weaver(n) for n in COLS]
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        check(name, sheet([row], 48, 48), air=AIR.get(name, (0, 0)))
        rows.append(row)
    save(sheet(rows, 48, 48), "mobs_spiderwood.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    build("boss_weaver", kings, COLS, FW, FH, OX)
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), rows, [a.cv for a in kings])


if __name__ == "__main__":
    main()
