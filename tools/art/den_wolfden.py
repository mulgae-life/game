"""곁 사냥터 "늑대 골": 늑대, 흰늑대, 들개, 승냥이와 왕 애꾸 늑대, 늑대 목걸이 노리개.

실행: python3 tools/art/den_wolfden.py [--preview 폴더]
결과: public/assets/mobs_wolfden.png/json(48x48, 다섯 칸씩 네 줄)
      public/assets/boss_oneeye.png/json(144x112, 여섯 칸씩 두 줄. 둘째 줄은 안대가 벗겨진 성난 모습)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import GROUND, Big, finish, polar
from boss_kit import check as check_king
from mob_kit import WHITE, Pt, Ramp, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"]
RED, FIRE, FOX, ROSE, BRASS = P["red"], P["fire"], P["fox"], P["rose"], P["brass"]
STEEL, ROCK, BLUE, NIGHT, TEAL = P["steel"], P["rock"], P["blue"], P["night"], P["teal"]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
ROPE = [PAPER[1], PAPER[3], IV[3]]
EYE = {"k": INK, "w": WHITE, "y": BRASS[3], "o": BRASS[2], "r": ROSE[2], "b": BLUE[3], "m": RED[0], "t": ROSE[1]}


# ---------------------------------------------------------------- 함께 쓰는 것
def fluff(a: Big, items: Sequence[tuple[Pt, Pt, float]], ramp: Ramp, bend: float = 0, bias: float = 0, sep: str = INK) -> None:
    """(뿌리, 끝, 굵기) 털 뭉치. bend는 끝이 휘는 정도"""
    for (x0, y0), (x1, y1), w in items:
        mx, my = (x0 + x1) / 2 - (y1 - y0) * bend, (y0 + y1) / 2 + (x1 - x0) * bend
        a.limb([(x0, y0), (mx, my), (x1, y1)], [w, w * 0.8, 0.5], ramp, sep=sep, full=True, bias=bias)


def dash(a: Big, lines: Sequence[tuple[float, float, float, float]], c: str = IV[3]) -> None:
    for x0, y0, x1, y1 in lines:
        a.limb([(x0, y0), (x1, y1)], [0.6, 0.6], [c])


def ear(a: Big, l: Pt, tip: Pt, r: Pt, ramp: Ramp, inner: str, far: bool = False) -> None:
    """쫑긋한 귀. 앞쪽 변에 빛이 든다"""
    m = a.poly([l, tip, r], ramp[0 if far else 1], sep=INK, full=True)
    a.line([l, tip], ramp[1 if far else -1], m)
    cx, cy = (l[0] + r[0]) / 2, (l[1] + r[1]) / 2
    a.poly([((l[0] + cx) / 2, (l[1] + cy) / 2), (tip[0] * 0.6 + cx * 0.4, tip[1] * 0.6 + cy * 0.4), ((r[0] + cx * 2) / 3, (r[1] + cy * 2) / 3)], inner)


def flop(a: Big, x: float, y: float, ramp: Ramp, flat: float = 0) -> None:
    """끝이 앞으로 꺾여 덮인 귀. 귓속이 왼쪽에 남아야 모자로 보이지 않는다"""
    k = flat * 0.7
    a.poly([(x - 1, y - 5), (x + 1.4 + k, y - 12 + k), (x + 7 + k, y - 12 + k), (x + 8, y - 3)], ramp[1], sep=INK, full=True)
    a.poly([(x + 1.4 + k * 0.6, y - 6), (x + 2.6 + k, y - 11 + k), (x + 5 + k, y - 11 + k), (x + 5, y - 5)], ROSE[0])
    m = a.poly([(x + 2 + k, y - 13 + k), (x + 7.4 + k, y - 13 + k), (x + 10.6 + k, y - 9 + k), (x + 8 + k, y - 5 + k)], ramp[2], sep=INK, full=True)
    a.line([(x + 2 + k, y - 13 + k), (x + 7.4 + k, y - 13 + k), (x + 10.6 + k, y - 9 + k)], ramp[3], m)


def stick(a: Big, x: float, y: float, rows: Sequence[str], legend: dict[str, str]) -> None:
    """글자 지도 소품을 (x, y)가 왼쪽 위가 되게 얹는다.
    테두리의 k는 몸에 겹친 자리에만 찍는다. 밖은 마무리의 외곽선이 두르므로 겹치면 선이 두 겹이 된다"""
    bx, by = a.ip(x, y)
    under = a._alpha()
    n = max(map(len, rows))
    g = [" " * (n + 2), *(f" {r:<{n}} ".replace(".", " ") for r in rows), " " * (n + 2)]
    for j in range(1, len(g) - 1):
        for i in range(1, n + 1):
            c, px, py = g[j][i], bx + i - 1, by + j - 1
            if c not in legend or not (0 <= px < a.w and 0 <= py < a.h):
                continue
            edge = " " in (g[j - 1][i], g[j + 1][i], g[j][i - 1], g[j][i + 1])
            if c != "k" or not edge or under[py, px]:
                a.cv.px(px, py, legend[c])


def snout(
    a: Big, x: float, y: float, coat: Ramp, pale: Ramp, eyes: Sequence[str], ln: float = 9, gape: float = 0,
    rx: float = 8.2, ry: float = 7.2, smile: float = 0, eye_at: Pt = (-2, -1), teeth: bool = False, legend: dict[str, str] = EYE,
    lick: bool = False,
) -> np.ndarray:
    """개과의 머리. 둥근 이마에서 주둥이가 왼쪽으로 나온다. gape는 벌린 입의 높이"""
    skull = a.ell(x, y, rx, ry, coat, sep=INK, full=True, bias=0.08)
    a.ell(x - 1.6, y + ry * 0.72, rx * 0.86, ry * 0.66, pale, clip=skull, bias=0.2)
    lift = -min(2.4, gape * 0.24)
    tip = (x - ln - 3, y + 3.2 + lift)
    if gape:
        # 아래턱을 먼저 깔고 그 위에 입속과 위턱을 얹는다
        low = (x - ln * 0.86 - 1, y + 4.6 + gape)
        a.limb([(x - 1, y + 5.4), ((x - 1 + low[0]) / 2, (y + 6.4 + low[1]) / 2), low], [3.4, 2.7, 1.9], pale, sep=INK, full=True)
        g = a.poly([(tip[0] + 1.4, tip[1] + 2), (x - 0.6, y + 4), (x + 0.6, y + 6.4), (low[0] + 1, low[1] - 1.4), (low[0], low[1] - 1.8)], RED[0], sep=INK, full=True)
        a.limb([(x - 2.6, y + 5.4 + gape * 0.34), (low[0] + 2.6, low[1] - 2)], [1.9, 1.5], [ROSE[1], ROSE[2]], clip=g)
        for i in range(2):
            a.stamp(low[0] + 0.4 + i * 4, low[1] - 1.8 - i * gape * 0.2, [(0, 0), (0, -1)], WHITE)
    m = a.limb([(x - 2.6, y + 2.6 + lift * 0.3), (x - ln * 0.66, y + 2.6 + lift * 0.8), tip], [4.4, 3.7, 2.6], pale, sep=coat[0], full=True, bias=0.16)
    a.limb([(x + 1, y - 1.6), (x - ln * 0.6, y + 0.2 + lift * 0.8), (tip[0] + 2, tip[1] - 1.6)], [3, 2, 1], coat, clip=m | skull, bias=0.16)
    if gape:
        for i in range(max(2, int(ln / 3.4))):
            t = i / max(1, int(ln / 3.4) - 1)
            a.stamp(tip[0] + 1 + (ln - 3) * t, tip[1] + 2.4 + t * 1.6, [(0, 0), (1, 0), (0, 1)] if i % 2 == 0 else [(0, 0)], WHITE)
    else:
        q = [(tip[0] + 0.4, tip[1] + 1.4), (x - ln * 0.55, y + 5), (x - 1.4, y + 4.8 - smile)]
        a.line(q, INK)
        if smile:
            a.px([(x - 0.4, y + 4 - smile)], INK)
        if teeth:
            for i in range(3):
                a.stamp(tip[0] + 2.4 + i * 3, tip[1] + 2.4, [(0, 0)] if i else [(0, 0), (0, 1)], WHITE)
    if lick:
        a.limb([(tip[0] + 5, tip[1] + 2.6), (tip[0] + 3, tip[1] + 6.4)], [1.3, 1.7], [ROSE[1], ROSE[2]], sep=INK, full=True)
    a.stamp(tip[0] - 1.6, tip[1] - 1.8, [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (1, 2)], INK)
    a.stamp(tip[0] - 1.6, tip[1] - 1.8, [(0, 0)], STEEL[1])
    face(a, x + eye_at[0], y + eye_at[1], eyes, legend)
    return skull


def paw(a: Big, x: float, y: float, ramp: Ramp, claws: Sequence[Pt] = (), r: float = 2.6) -> None:
    for dx, dy in claws:
        a.limb([(x + dx * 0.4, y + dy * 0.4), (x + dx, y + dy)], [1.2, 0.5], [IV[2], WHITE], sep=INK, full=True)
    a.ell(x, y, r, r * 0.94, ramp, sep=INK, full=True, bias=0.12)


def hind(a: Big, hip: Pt, hock: Pt, foot: Pt, ramp: Ramp, r: float = 3.4, toe: float = 3.4) -> None:
    """뒷다리. 허벅지는 굵고 발목은 가늘다. foot은 뒤꿈치"""
    x, y = foot
    a.limb([foot, (x - toe, y + 0.3)], [1.9, 1.7], ramp, sep=INK, full=True, bias=0.05)
    a.limb([hip, hock, foot], [r, r * 0.66, 1.7], ramp, sep=INK, full=True)
    a.px([(x - toe - 0.4, y + 1)], INK)


def tail(a: Big, pts: Sequence[Pt], r: float, ramp: Ramp, tip: tuple[Ramp, float] | None = None, wild: bool = False) -> None:
    rr = [r * k for k in np.interp(np.linspace(0, 1, len(pts)), [0, 0.45, 0.78, 1], [0.5, 1, 0.86, 0.12])]
    a.limb(pts, rr, ramp, sep=INK, full=True, tip=tip, fur=(0.2, 14) if wild else (0.09, 7))


# ---------------------------------------------------------------- 늑대
ASH = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
ASH_FAR = [STEEL[0], STEEL[1], STEEL[1]]  # 더 어두우면 굴 바닥에 묻힌다
MUZ = [IV[1], IV[2], IV[3]]
PELT = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
WOOL = [PAPER[1], PAPER[2], PAPER[3]]

WOLF_EYE = [
    "kk.....kkk",
    ".kkk.kkkk.",
    ".yky..kyyy",
    "..yy..kyy.",
]
WOLF_BLINK = [
    "kk.....kkk",
    ".kkk.kkkk.",
    "..........",
    ".kkk..kkkk",
]
WOLF_MEAN = [
    "kk......kk",
    ".kkk..kkk.",
    ".ykkk.kkyy",
    "..yy..kyy.",
]
WOLF_OUCH = [
    ".kkk..kkkk.",
    "kwwwkkwwwwk",
    "kwkwkkwwkwk",
    "kwwwkkwwwwk",
    ".kkk..kkkk.",
]


HORN_UP = [
    ".kkkk.....kk.",
    "kgggGk...kddk",
    "kdddkGk..kGGk",
    "kkddkGkkkkcsk",
    ".kwwcrrcccsk.",
    "..kcccrrssSk.",
    "...kkcsssSk..",
    ".....kkkkk...",
]
HORN_LOW = [
    "..kkkkk......",
    ".kgggkkkk....",
    "kgdddkwrkk...",
    "kgddkwwcrckk.",
    "kGdkcccssscGk",
    ".kGkssSkkkGdk",
    "..kkkkk..kddk",
    "..........kk.",
]


def horn(a: Big, x: float, y: float, rot: float = 0) -> None:
    """허리에 찬 뿔피리. (x, y)는 가운데. 왼쪽이 나팔, 오른쪽 끝이 부는 쪽. rot이면 끝이 아래로 숙는다"""
    rows = HORN_LOW if rot else HORN_UP
    stick(a, x - len(rows[0]) // 2, y - len(rows) // 2, rows, {"k": INK, "g": GOLD[3], "G": GOLD[2], "d": HAIR[1], "r": RED[2], "w": WHITE, "c": IV[3], "s": PAPER[2], "S": PAPER[1]})


def vest(a: Big, pts: Sequence[Pt], hem: Sequence[tuple[Pt, Pt]]) -> None:
    """털조끼. 밑단과 어깨에서 양털이 비어져 나온다"""
    fluff(a, [(p, q, 1.9) for p, q in hem], WOOL)
    m = a.puff(a.shape(pts, n=8), PELT, 6, sep=INK, full=True, bias=0.06)
    rng = np.random.default_rng(4)
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    for _ in range(7):
        x, y = rng.uniform(x0 + 2, x1 - 2), rng.uniform(y0 + 2, y1 - 2)
        a.tone(a.wedge([(x, y), (x + 0.6, y + 2)], 0.5) & m, PELT, 1)


def wolf_head(a: Big, x: float, y: float, eyes: Sequence[str], tilt: float = 0, flat: float = 0, **kw) -> None:
    """한쪽 귀가 접힌 잿빛 머리. flat은 귀가 뒤로 눕는 정도"""
    a.pose(tilt, (x, y))
    ear(a, (x - 6, y - 4), (x - 4.4 + flat, y - 13 + flat * 0.7), (x + 1, y - 6), ASH, HAIR[1], True)
    fluff(a, [((x + 4, y + 2), (x + 11, y + 3.4), 2.8), ((x + 3, y + 5), (x + 8, y + 7.6), 2.6), ((x, y + 6), (x + 2, y + 9), 2.2)], ASH)
    flop(a, x, y, ASH, flat)
    snout(a, x, y, ASH, MUZ, eyes, **kw)
    a.pose()


def wolf_arm(a: Big, pts: Sequence[Pt], claws: Sequence[Pt], far: bool = False) -> None:
    c = ASH_FAR if far else ASH
    paw(a, *pts[-1], c, claws, 2.8)
    a.limb(pts, [3, 2.5, 2.3], c, sep=INK, full=True)
    paw(a, *pts[-1], c, (), 2.8)


HANG = [(-2.6, 3.6), (0, 4.6), (2.4, 3.8)]


def wolf(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        tail(a, [(30, 33), (37, 32 + b * 0.5), (42, 36), (42, 42.6)], 4.8, ASH, ([HAIR[0], HAIR[1]], 0.72))
        hind(a, (21, 33), (17, 38), (17, 43), ASH_FAR)
        wolf_arm(a, [(16, 26 + b), (9.6, 29 + b), (7.4, 33.6 + b)], HANG, True)
        a.limb([(21, 26 + b), (25, 33)], [7.6, 6], ASH, sep=INK, full=True)
        hind(a, (29, 34), (32.6, 38), (30, 43), ASH, 3.8)
        vest(a, [(14, 23 + b), (22, 20 + b), (31, 22 + b), (34, 28 + b), (33.4, 35), (24, 36.6), (17, 35), (14, 29 + b)],
             [((18, 34), (15.6, 38)), ((22, 35), (21, 39)), ((26, 35), (26.4, 39.4)), ((30, 34.6), (32, 38.6))])
        a.limb([(16, 33), (24, 34.6), (33.4, 32.8)], [1.3] * 3, LACQ[2:], sep=INK, full=True)
        horn(a, 24, 37)
        # 가까운 손은 허리에 걸쳤다
        wolf_arm(a, [(30, 25 + b), (37, 29.6 + b), (32.4, 33)], [])
        a.limb([(26.4, 22.6 + b), (30, 22.4 + b), (33.6, 25 + b)], [1.7, 2.1, 1.8], WOOL, sep=INK, full=True)
        wolf_head(a, 17, 18.6 + b, WOLF_BLINK if b else WOLF_EYE, smile=1.4)
    elif f == 2:
        # 네발로 엎드려 등을 세우고 으르렁거린다
        tail(a, [(37, 33), (42, 29), (44, 22), (42, 15)], 4.6, ASH, ([HAIR[0], HAIR[1]], 0.72), True)
        hind(a, (35, 35), (40, 39), (37, 43), ASH_FAR)
        wolf_arm(a, [(20, 34), (15, 38), (12, 42)], [(-3.6, 0.6), (-3, 1.8)], True)
        a.limb([(20, 33), (28, 31), (36, 34)], [7, 7.4, 6], ASH, sep=INK, full=True)
        hind(a, (36, 36), (33, 40), (36, 43), ASH, 4)
        vest(a, [(18, 27), (25, 23), (32, 24), (37, 28), (37, 35), (30, 38), (22, 39), (17, 35)],
             [((36, 28), (40.6, 27)), ((37, 32), (41, 32)), ((34, 25), (38, 22)), ((28, 37), (28, 41)), ((23, 38), (22, 42))])
        horn(a, 32, 37)
        wolf_head(a, 15, 27, WOLF_MEAN, 6, 3, gape=2.6)
        wolf_arm(a, [(26, 33), (24, 39), (19, 42)], [(-3.8, 0.4), (-3.4, 1.8)])
    elif f == 3:
        # 온몸을 던져 덮친다
        tail(a, [(36, 27), (41, 24), (44, 17), (42, 9)], 4.4, ASH, ([HAIR[0], HAIR[1]], 0.72))
        hind(a, (34, 30), (40, 34), (45, 33), ASH_FAR, 3.6, -1)
        wolf_arm(a, [(21, 20), (13, 12), (6.6, 8)], [(-4, -2.4), (-4.4, 0.8), (-1, -4)], True)
        a.limb([(20, 23), (28, 25), (35, 29)], [7.4, 7.4, 5.8], ASH, sep=INK, full=True)
        hind(a, (34, 32), (38, 38), (43, 41), ASH, 4, -1)
        vest(a, [(20, 16), (28, 17), (35, 21), (38, 28), (34, 35), (27, 34), (20, 31), (16, 24)],
             [((36, 24), (41, 24)), ((36, 29), (41, 31)), ((32, 34), (34, 39)), ((27, 33), (26, 38))])
        horn(a, 32, 35, 1)
        wolf_head(a, 18, 18, WOLF_MEAN, 4, 4, gape=9, ln=9.4)
        wolf_arm(a, [(25, 28), (18, 34), (10, 36)], [(-4.4, -1), (-4, 1.8), (-1.6, 4)])
    else:
        # 튀어 오른 뿔피리가 제 입에 물려 삑 소리가 난다
        tail(a, [(32, 36), (39, 38), (43, 33), (45, 26)], 5, ASH, ([HAIR[0], HAIR[1]], 0.72), True)
        hind(a, (26, 36), (22, 40), (20, 43), ASH_FAR)
        wolf_arm(a, [(19, 27), (12, 28), (7, 24)], [(-3.6, -2), (-3.8, 1), (-1, -4)], True)
        a.limb([(24, 27), (28, 35)], [7.4, 6.2], ASH, sep=INK, full=True)
        hind(a, (31, 37), (35, 41), (31, 43), ASH)
        vest(a, [(18, 23), (27, 20), (34, 24), (36, 31), (35, 37), (27, 39), (21, 37), (18, 30)],
             [((23, 37), (21, 41)), ((28, 38), (28, 42)), ((33, 36), (36, 40)), ((35, 30), (39, 32))])
        a.limb([(20, 35), (27, 37), (35.4, 34)], [1.2] * 3, LACQ[2:], sep=INK, full=True)
        wolf_arm(a, [(32, 27), (39, 25), (42, 19)], [(-1.6, -4.2), (1.6, -4.2), (3.6, -2)])
        wolf_head(a, 23, 17, WOLF_OUCH, 12, 5, ln=7.6)
        horn(a, 8, 22)
    a = finish(a, FOOT)
    if f == 2:
        puffs(a, [(3, 38), (0, 34)])
    elif f == 3:
        dash(a, [(29, 4, 36, 6), (33, 1, 40, 3)], IV[3])
    elif f == 4:
        toot(a, 1, 5)
    return a


def puffs(a: Big, pts: Sequence[tuple[int, int]]) -> None:
    """콧김"""
    for x, y in pts:
        a.cv.grid(x, y, [".kk.", "kwwk", "kwsk", ".kk."], {"k": INK, "w": WHITE, "s": STEEL[3]})


def toot(a: Big, x: int, y: int) -> None:
    """삑 소리가 나는 음표"""
    a.cv.grid(x, y, ["..kkk.", "..kykk", "..kyyk", "..kykk", ".kkyk.", "kyyyk.", "kyyyk.", ".kkk.."], {"k": INK, "y": BRASS[3]})


# ---------------------------------------------------------------- 흰늑대
SNOW = [STEEL[2], STEEL[3], STEEL[4], WHITE]
SNOW_FAR = [STEEL[1], STEEL[2], STEEL[3]]
SNOW_MUZ = [STEEL[3], STEEL[4], WHITE]
BOOT = [HAIR[0], HAIR[1], HAIR[2]]
BAND = [RED[0], RED[1], RED[2], RED[3]]

CHIEF_EYE = [
    "kkk....kkkk",
    "..kk..kk...",
    ".kkw..kkkww",
    ".bkw..wbkw.",
]
CHIEF_BLINK = [
    "kkkk..kkkkk",
    "..kk..kk...",
    ".kkk..kkkk.",
]
CHIEF_BLOW = [
    "kk......kkk",
    ".kkk..kkkk.",
    ".bkw..wbkw.",
]
CHIEF_OUCH = [
    "kk.......kk",
    ".kkk...kkk.",
    "...kk.kk...",
    ".kkk...kkk.",
    "kk.......kk",
]


def whistle(a: Big, x: float, y: float, rot: float = 0) -> None:
    """놋쇠 호루라기. (x, y)는 부는 쪽 끝"""
    a.pose(rot, (0, 0), (x, y))
    a.limb([(0, 0), (-3, 0)], [1.1, 1.1], GOLD[2:], sep=INK, full=True)
    a.ell(-4.4, 1.4, 2.4, 2.3, GOLD[1:], sep=INK, full=True, bias=0.1)
    a.px([(-4.4, 1.4)], INK)
    a.pose()


def cord(a: Big, pts: Sequence[Pt]) -> None:
    a.limb(pts, [0.6] * len(pts), [RED[2]], sep=INK, full=True)


def armband(a: Big, p: Pt, q: Pt, r: float) -> None:
    """팔을 두른 붉은 완장. 흰 줄이 하나 갔다"""
    m = a.limb([p, q], [r, r], BAND[1:], sep=INK, full=True)
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dy) or 1
    c = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    a.line([(c[0] - dy / n * r, c[1] + dx / n * r), (c[0] + dy / n * r, c[1] - dx / n * r)], WHITE, m)


def booted(a: Big, hip: Pt, knee: Pt, foot: Pt, far: bool = False) -> None:
    """목 긴 가죽신을 신은 곧은 다리"""
    x, y = foot
    c, b = (SNOW_FAR, BOOT[:2]) if far else (SNOW, BOOT)
    a.limb([hip, knee], [3.6, 2.7], c, sep=INK, full=True)
    a.limb([foot, (x - 3.6, y + 0.3)], [2, 1.7], b, sep=INK, full=True)
    a.limb([knee, foot], [2.5, 2.1], b, sep=INK, full=True)


def chief_head(a: Big, x: float, y: float, eyes: Sequence[str], tilt: float = 0, flat: float = 0, **kw) -> None:
    a.pose(tilt, (x, y))
    ear(a, (x - 6, y - 4), (x - 6 + flat, y - 13.6 + flat * 0.8), (x + 0.6, y - 6), SNOW, ROSE[1], True)
    ear(a, (x - 0.4, y - 6), (x + 5 + flat, y - 15 + flat * 0.8), (x + 7.6, y - 3), SNOW, ROSE[2])
    snout(a, x, y, SNOW, SNOW_MUZ, eyes, **kw)
    a.pose()


def mane(a: Big, x: float, y: float, sway: float = 0) -> None:
    """가슴을 덮은 흰 갈기"""
    fluff(a, [((x + 5, y - 2), (x + 11 + sway, y + 3), 3), ((x + 3, y), (x + 7.4 + sway, y + 7.4), 3), ((x - 1, y), (x + 1.6 + sway * 0.6, y + 9), 3.2), ((x - 4, y - 1), (x - 4 + sway * 0.4, y + 7), 2.8)], SNOW, sep=STEEL[2])


def whitewolf(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 꼬리까지 곧추세웠다
        tail(a, [(29, 33), (36, 35), (40, 28), (39, 18 + b), (41, 10 + b)], 4.6, SNOW)
        booted(a, (20, 33), (18, 37), (18, 42.6), True)
        booted(a, (27, 33), (28, 37), (28, 42.6))
        a.limb([(20, 24 + b), (24, 31)], [7.4, 5.4], SNOW, sep=INK, full=True)
        # 등 뒤로 돌린 두 팔
        a.limb([(27, 24 + b), (33, 28 + b), (31, 33 + b)], [3.3, 2.7, 2.3], SNOW, sep=INK, full=True)
        armband(a, (29.6, 25.6 + b), (31.6, 27 + b), 3.3)
        paw(a, 31, 33.4 + b, SNOW, (), 2.6)
        a.limb([(19, 33), (24, 34), (29.6, 33)], [1.4] * 3, BOOT, sep=INK, full=True)
        a.px([(20, 33), (21, 33), (20, 34), (21, 34)], GOLD[2])
        mane(a, 18, 22 + b)
        cord(a, [(12, 20 + b), (14, 26 + b), (19, 28.6 + b), (25, 22 + b)])
        whistle(a, 17, 28 + b, -60)
        chief_head(a, 19, 14.6 + b, CHIEF_BLINK if b else CHIEF_EYE, 13, ln=8.4, smile=-1)
    elif f == 2:
        # 앞발로 가리키며 볼이 터지도록 호루라기를 분다
        tail(a, [(33, 34), (39, 35), (43, 28), (41, 19), (44, 12)], 4.6, SNOW, None, True)
        booted(a, (23, 33), (20, 37), (19, 42.6), True)
        booted(a, (31, 33), (32, 37), (33, 42.6))
        a.limb([(25, 25), (28, 31)], [7.8, 5.6], SNOW, sep=INK, full=True)
        a.limb([(22, 34), (27, 35), (33, 33.6)], [1.4] * 3, BOOT, sep=INK, full=True)
        mane(a, 23, 24)
        chief_head(a, 24, 17, CHIEF_BLOW, -4, ln=7.6, rx=8.6)
        # 부푼 볼
        a.ell(23.6, 23, 4.8, 3.8, [STEEL[3], STEEL[4], WHITE], sep=STEEL[1], full=True, bias=0.2)
        a.px([(23, 23), (24, 23), (25, 23), (23, 24), (24, 24)], ROSE[2])
        cord(a, [(11, 25), (15, 30), (23, 29)])
        whistle(a, 13.4, 24, 0)
        a.limb([(31, 26), (37, 22), (36.6, 14)], [3.3, 2.7, 2.3], SNOW, sep=INK, full=True)
        armband(a, (33, 25), (35.6, 23), 3.3)
        paw(a, 37, 10.6, SNOW, (), 3.6)
        a.line([(35.6, 7.6), (35.6, 10)], STEEL[2])
        a.line([(38, 7.6), (38, 10)], STEEL[2])
    elif f == 3:
        # 큰 앞발이 머리 위에서 내려꽂힌다
        tail(a, [(35, 32), (41, 31), (44, 24), (43, 15)], 4.4, SNOW)
        booted(a, (32, 33), (37, 37), (41, 42.6), True)
        booted(a, (26, 34), (22, 37), (21, 42.6))
        a.limb([(24, 24), (30, 31)], [7.6, 5.6], SNOW, sep=INK, full=True)
        a.limb([(24.6, 34.6), (30, 35), (35, 32)], [1.4] * 3, BOOT, sep=INK, full=True)
        mane(a, 21, 23, 3)
        cord(a, [(17, 24), (22, 30), (29, 30), (34, 34)])
        whistle(a, 34, 33, 200)
        chief_head(a, 22, 15, CHIEF_BLOW, -10, 2, gape=6, ln=8)
        a.limb([(30, 26), (21, 33), (11, 36)], [3.8, 3.4, 3], SNOW, sep=INK, full=True)
        armband(a, (27, 28.6), (24.8, 30.4), 3.7)
        paw(a, 8, 37.6, SNOW, [(-6, 1), (-5.6, 4), (-3, 6.4), (0.6, 6.6)], 4.6)
        a.line([(5, 39), (6, 41)], STEEL[2])
        a.line([(8, 40), (8.4, 42)], STEEL[2])
    else:
        # 튀어 오른 호루라기에 제 이마를 맞고 완장이 흘러내린다
        tail(a, [(32, 35), (39, 38), (44, 34), (44, 27)], 4.8, SNOW, None, True)
        booted(a, (22, 34), (17, 37), (13, 41), True)
        booted(a, (29, 34), (30, 38), (30, 42.6))
        a.limb([(27, 26), (28, 32)], [7.4, 5.6], SNOW, sep=INK, full=True)
        a.limb([(20, 28), (14, 31), (8.6, 28)], [3, 2.6, 2.3], SNOW_FAR, sep=INK, full=True)
        paw(a, 8, 27, SNOW_FAR, (), 2.6)
        a.limb([(23, 35), (28, 36), (33, 34.4)], [1.4] * 3, BOOT, sep=INK, full=True)
        mane(a, 25, 24, -2)
        chief_head(a, 27, 18, CHIEF_OUCH, 14, 5, gape=4, ln=8)
        a.limb([(33, 27), (39, 28), (42, 22)], [3.3, 2.7, 2.3], SNOW, sep=INK, full=True)
        armband(a, (40, 26.4), (41, 24.6), 3.2)
        paw(a, 42.4, 20.4, SNOW, (), 2.8)
        cord(a, [(30, 27), (16, 24), (8, 16), (12, 8)])
        whistle(a, 13.4, 7.6, 24)
    a = finish(a, FOOT)
    if f == 2:
        for q in ([(5, 13), (3, 11)], [(3, 18), (0.6, 17.4)], [(3, 25), (0.8, 26.4)], [(9, 11), (8, 8)]):
            a.limb(q, [1.6] * 2, [INK])
            a.limb(q, [0.6] * 2, [BRASS[3]])
    elif f == 3:
        for q in ([(17, 7), (7, 14), (3, 27)], [(20, 3), (9, 8), (4, 17)]):
            a.limb(q, [0.4, 1.3, 0.4], [IV[3], WHITE])
    elif f == 4:
        star(a, 17, 0)
    return a


def star(a: Big, x: int, y: int) -> None:
    a.cv.grid(x, y, ["..k..", ".kyk.", "kywyk", ".kyk.", "..k.."], {"k": INK, "y": BRASS[3], "w": WHITE})


# ---------------------------------------------------------------- 들개
MUTT = [DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
MUTT_FAR = [DIRT[1], DIRT[2], DIRT[3]]
MUTT_MUZ = [PAPER[2], PAPER[3], IV[3]]
PATCH = [DIRT[0], DIRT[1], DIRT[2]]

DOG_SNIFF = [
    ".kk...kkk.",
    "kwwk.kwwwk",
    "kkwk.kkwwk",
    "kkwk.kkwwk",
]
DOG_BLISS = [
    "...........",
    "...........",
    ".kkk..kkkk.",
    "k...kk....k",
]
DOG_MEAN = [
    "kk......kk.",
    ".kkk..kkk..",
    ".kkww.kkww.",
    "..ww..www..",
]


# 위의 좁은 테가 굽이다. 챙이 튀어나오면 모자로 보이므로 옆선을 곧게 내리고, 아가리에 말라붙은 밥풀을 남긴다
BOWL = [
    "....kkkkkkkkk.....",
    "....k33322211k....",
    "....k21100000k....",
    "...kk0000000kkkk..",
    ".kk3332222211k01k.",
    ".k33w332222k0k11k.",
    "k333w3322222k0k11k",
    "k3333332222221110k",
    "k2222222221111100k",
    "k0000000000000000k",
    "k3322wws222221111k",
    "kkkkkkwwkkkkkkkkkk",
    "......kk..........",
]
SPOON = [
    "........kkkk.",
    ".......kwCCck",
    ".......kCCcck",
    ".......kCccsk",
    "......kksssk.",
    ".....kCkkkk..",
    "....kCsk.....",
    "...kCsk......",
    "..kCsk.......",
    ".kCsk........",
    "kCsk.........",
]
BRONZE = {"k": INK, "0": GOLD[0], "1": GOLD[1], "2": GOLD[2], "3": GOLD[3], "w": WHITE, "C": STEEL[4], "c": STEEL[3], "s": STEEL[2]}


def bowl(a: Big, x: float, y: float, spoon: bool = True) -> None:
    """찌그러진 놋 밥그릇. (x, y)는 아가리 가운데이고 엎어 썼다. 귀 옆에 숟가락을 꽂았다"""
    a.pose()
    if spoon:
        stick(a, x + 4, y - 14, SPOON, BRONZE)
    stick(a, x - 9, y - 11, BOWL, BRONZE)


def leash(a: Big, pts: Sequence[Pt]) -> None:
    """끊어져 끝이 풀린 밧줄"""
    x, y = pts[-1]
    px, py = pts[-2]
    n = math.hypot(x - px, y - py) or 1
    ux, uy = (x - px) / n, (y - py) / n
    for s in (-0.9, 0, 0.9):
        a.limb([(x, y), (x + ux * 3.4 - uy * s * 2.4, y + uy * 3.4 + ux * s * 2.4)], [0.7, 0.5], ROPE[1:], sep=INK, full=True)
    m = a.limb(pts, [1.4] * len(pts), ROPE, sep=INK, full=True)
    paint(a, m & ((a.xx + a.yy) % 3 == 0), DIRT[2])


def dog_leg(a: Big, hip: Pt, knee: Pt, foot: Pt, far: bool = False, sock: bool = False) -> None:
    c = MUTT_FAR if far else MUTT
    x, y = foot
    s = MUTT_MUZ if sock else c
    a.limb([foot, (x - 2.6, y + 0.3)], [1.8, 1.6], s, sep=INK, full=True)
    a.limb([hip, knee, foot], [3, 2.1, 1.7], c, sep=INK, full=True, tip=(MUTT_MUZ, 0.72) if sock else None)


def dog_head(a: Big, x: float, y: float, eyes: Sequence[str], tilt: float = 0, swing: float = 0, hat: Pt | None = (1.6, -6), **kw) -> None:
    """귀가 늘어지고 눈가에 얼룩이 있다"""
    a.pose(tilt, (x, y))
    a.limb([(x - 5, y - 3), (x - 8 - swing * 0.4, y + 1), (x - 8 - swing, y + 5)], [1.8, 2.4, 1.4], PATCH, sep=INK, full=True)
    kw.setdefault("ln", 8.4)
    kw.setdefault("eye_at", (-2, 0.6))
    snout(a, x, y, MUTT, MUTT_MUZ, eyes, **kw)
    a.limb([(x + 5, y - 4), (x + 9.4 + swing * 0.5, y), (x + 9 + swing, y + 6.4)], [2.2, 3.2, 1.8], PATCH, sep=INK, full=True, bias=0.1)
    if hat:
        hx, hy = a.at(x + hat[0], y + hat[1])
        bowl(a, hx, hy)
    a.pose()


def wilddog(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 짧게 말려 올라간 꼬리
        a.limb([(39, 25), (44, 21), (43, 15), (38, 14), (37, 18)], [2, 2.8, 2.8, 2.2, 1.2], MUTT, sep=INK, full=True, fur=(0.09, 7), tip=(MUTT_MUZ, 0.7))
        dog_leg(a, (24, 32), (23, 37), (23, 43), True)
        dog_leg(a, (38, 31), (42, 37), (40, 43), True)
        a.limb([(23, 30 + b), (30, 28), (37, 27.6)], [6, 5.4, 5.8], MUTT, sep=INK, full=True, bias=0.05)
        a.ell(33, 24, 5, 4, PATCH, clip=a._alpha() & (a.yy > 22))
        # 배가 홀쭉해 갈비가 비친다
        for x in (27, 29.6, 32.2):
            a.line([(x, 29), (x - 0.6, 32)], MUTT[0], a._alpha())
        dog_leg(a, (24, 33 + b * 0.5), (22, 38), (21.6, 43), sock=True)
        dog_leg(a, (37, 31), (35.6, 37), (37, 43), sock=True)
        a.limb([(20, 25 + b), (24, 30 + b), (22, 37 + b)], [1.6] * 3, ROPE, sep=INK, full=True)
        leash(a, [(25, 33 + b), (29, 36), (28, 40), (32, 42.6)])
        dog_head(a, 15, 32.6 + b, DOG_BLISS if b else DOG_SNIFF, -10, b, ln=8.4)
    elif f == 2:
        # 앞몸을 바짝 낮추고 엉덩이를 치켜든다
        a.limb([(40, 23), (45, 18), (43, 11), (38, 11), (38, 15)], [2, 2.8, 2.8, 2.2, 1.2], MUTT, sep=INK, full=True, fur=(0.2, 12), tip=(MUTT_MUZ, 0.7))
        dog_leg(a, (38, 30), (43, 36), (41, 43), True)
        dog_leg(a, (24, 38), (18, 42), (12, 43), True)
        a.limb([(23, 36), (31, 31), (38, 27)], [6, 5.6, 6], MUTT, sep=INK, full=True, bias=0.05)
        a.ell(34, 24, 5, 4, PATCH, clip=a._alpha() & (a.xx + a.yy > 52))
        for x in (28.6, 31.2, 33.8):
            a.line([(x, 32), (x + 0.4, 35)], MUTT[0], a._alpha())
        dog_leg(a, (38, 30), (35, 36), (37, 43), sock=True)
        dog_leg(a, (25, 39), (22, 42.6), (14.6, 43), sock=True)
        a.limb([(22, 26), (26, 32), (23, 38)], [1.6] * 3, ROPE, sep=INK, full=True)
        leash(a, [(26, 34), (30, 38), (28, 41), (33, 42.6)])
        dog_head(a, 16, 31, DOG_MEAN, 4, 2, (0.6, -7), gape=2.4, eye_at=(-2, 1.4))
    elif f == 3:
        # 땅을 훑듯 미끄러져 발목을 문다
        a.limb([(41, 27), (44.6, 22), (44, 15), (40, 12.6)], [2, 2.7, 2.4, 1.2], MUTT, sep=INK, full=True, fur=(0.09, 7), tip=(MUTT_MUZ, 0.7))
        dog_leg(a, (40, 33), (44, 38), (45, 43), True)
        dog_leg(a, (24, 37), (18, 41), (11, 43), True)
        a.limb([(24, 33), (32, 32), (40, 31)], [5.8, 5, 5.4], MUTT, sep=INK, full=True, bias=0.05)
        a.ell(35, 28, 5, 3.6, PATCH, clip=a._alpha() & (a.yy > 26))
        dog_leg(a, (39, 34), (38, 39), (42, 43), sock=True)
        dog_leg(a, (26, 37), (24, 42), (18, 43), sock=True)
        leash(a, [(26, 27), (31, 23), (36, 22)])
        a.limb([(25, 26), (28, 31), (25, 37)], [1.6] * 3, ROPE, sep=INK, full=True)
        dog_head(a, 17, 31, DOG_MEAN, -4, 4, (3, -7.4), gape=7, ln=10, eye_at=(-2, 1))
    else:
        # 밥그릇이 눈까지 내려앉아 앞이 안 보인다
        a.limb([(35, 39), (41, 40), (45, 35)], [2.2, 2.8, 1.2], MUTT, sep=INK, full=True, fur=(0.2, 9), tip=(MUTT_MUZ, 0.7))
        dog_leg(a, (28, 40), (20, 39), (13, 42), True)
        a.limb([(24, 28), (28, 34), (31, 38.6)], [5.6, 6.2, 5.8], MUTT, sep=INK, full=True, bias=0.05)
        a.ell(34, 33, 3.6, 4.6, PATCH, clip=a._alpha())
        dog_leg(a, (32, 39.6), (27, 41), (20, 43), sock=True)
        leash(a, [(28, 28), (35, 27), (39, 21), (44, 20)])
        dog_head(a, 21, 20, ["."], 6, 5, None, ln=8, lick=True)
        bowl(a, 21, 20, False)
        stick(a, 34, 3, SPOON, BRONZE)
        # 밥그릇을 벗으려고 앞발을 휘젓는다
        dog_leg(a, (24, 31), (17, 33), (11, 30), sock=True)
    a = finish(a, FOOT)
    if f in (0, 1):
        # 킁킁
        for q in ([(1.6, 34), (1.6, 32)], [(5, 33), (5, 31)]) if f == 0 else ([(1.6, 32), (1.6, 30)], [(5, 31), (5, 29)]):
            a.limb(q, [0.6] * 2, [IV[3]])
    elif f == 3:
        dash(a, [(34, 6, 42, 5), (37, 9, 43, 9)], IV[3])
    elif f == 4:
        star(a, 5, 8)
        for q in ([(17, 6), (15, 3)], [(24, 5), (24, 1)], [(31, 8), (34, 5)]):
            a.limb(q, [1.6] * 2, [INK])
            a.limb(q, [0.6] * 2, [BRASS[3]])
    return a


# ---------------------------------------------------------------- 승냥이
RUST = [LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
RUST_FAR = [LACQ[0], LACQ[1], LACQ[2]]
CREAM = [FOX[2], FOX[3], P["glow"][0]]
WRAP = [IV[1], IV[2], IV[3]]
CYAN = [TEAL[1], TEAL[2], TEAL[3]]
SOCKS = [HAIR[0], HAIR[1], HAIR[2]]

DASH_EYE = [
    "kk......kk",
    ".kkk..kkk.",
    ".ykk..ykky",
    "..k...kky.",
]
DASH_BLINK = [
    "kk......kk",
    ".kkk..kkk.",
    "..........",
    ".kkk..kkkk",
]
DASH_X = [
    "k..k..k..k",
    ".kk....kk.",
    ".kk....kk.",
    "k..k..k..k",
]


def gaiter(a: Big, knee: Pt, foot: Pt, ramp: Ramp, toe: Pt = (-3, 0.3)) -> None:
    """각반을 감은 정강이와 검은 발"""
    x, y = foot
    a.limb([foot, (x + toe[0], y + toe[1])], [1.8, 1.5], SOCKS, sep=INK, full=True)
    m = a.limb([knee, foot], [2.1, 1.8], WRAP, sep=INK, full=True)
    dx, dy = x - knee[0], y - knee[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    for t in np.arange(1.6, n, 2.6):
        cx, cy = knee[0] + ux * t, knee[1] + uy * t
        a.line([(cx - uy * 2 - ux, cy + ux * 2 - uy), (cx + uy * 2 + ux, cy - ux * 2 + uy)], IV[0], m)


def racer_leg(a: Big, hip: Pt, knee: Pt, foot: Pt, far: bool = False, r: float = 3.2, toe: Pt = (-3, 0.3)) -> None:
    c = RUST_FAR if far else RUST
    gaiter(a, knee, foot, c, toe)
    # 가까운 허벅지는 먹선으로 떼면 몸에서 따로 노는 덩어리가 된다
    a.limb([hip, knee], [r, r * 0.7], c, sep=INK if far else RUST[0], full=True)


def racer_head(a: Big, x: float, y: float, eyes: Sequence[str], tilt: float = 0, flat: float = 0, **kw) -> None:
    """둥근 귀와 뒤로 빗겨 넘긴 볼털"""
    a.pose(tilt, (x, y))
    for (ex, ey), far in (((x - 4 + flat * 0.6, y - 7 + flat * 0.4), True), ((x + 4 + flat, y - 7.4 + flat * 0.5), False)):
        a.ell(ex, ey, 3, 4, RUST_FAR if far else RUST, rot=8 + flat * 9, sep=INK, full=True)
        a.ell(ex - 0.4, ey + 0.4, 1.4, 2.3, [HAIR[1]] if far else [FOX[3]], rot=8 + flat * 9)
    fluff(a, [((x + 3, y + 1), (x + 11, y + 1), 2.6), ((x + 2, y + 4), (x + 9, y + 5.4), 2.6)], RUST)
    kw.setdefault("ln", 8)
    snout(a, x, y, RUST, CREAM, eyes, rx=7.4, ry=6.4, **kw)
    a.pose()


def sash(a: Big, p: Pt, q: Pt, end: Pt, droop: float = 0) -> None:
    """허리에 질끈 맨 띠. end는 뒤로 날리는 자락의 끝"""
    for d in (0, 3.4):
        a.limb([p, ((p[0] + end[0]) / 2, (p[1] + end[1]) / 2 - 1.4 + d * 0.5), (end[0] - d * 0.6, end[1] + d + droop)], [1, 1.2, 1.4], CYAN, sep=INK, full=True)
    a.limb([p, ((p[0] + q[0]) / 2 + 1, (p[1] + q[1]) / 2), q], [1.5] * 3, CYAN, sep=INK, full=True)


def streak(a: Big, pts: Sequence[Pt], r: float = 3.6) -> None:
    """몸보다 긴 꼬리. 끝이 검다"""
    tail(a, pts, r, RUST, (SOCKS, 0.62))


def dhole(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 두 손을 금에 짚고 엉덩이를 든 출발 자세
        streak(a, [(34, 22 - b), (41, 20 - b), (43.6, 13), (42, 6 + b), (36, 3 + b)], 3.6)
        racer_leg(a, (34, 26 - b), (42, 32), (43, 42.6), True)
        racer_leg(a, (19, 32), (13, 37), (8, 43), True, 2.4)
        a.limb([(20, 31 + b), (27, 27), (33, 23 - b)], [5.4, 5, 5.8], RUST, sep=INK, full=True, bias=0.06)
        a.limb([(18, 35 + b), (25, 33), (31, 29)], [1.6, 2, 1], CREAM, clip=a._alpha())
        sash(a, (25, 22), (30, 32), (31, 14 + b), 1)
        racer_leg(a, (34, 25 - b), (30, 34), (33, 42.6), r=4.6)
        racer_leg(a, (21, 33 + b), (19.6, 38), (15, 43), r=2.6)
        racer_head(a, 14, 25 + b, DASH_BLINK if b else DASH_EYE, 2, 2, smile=1)
    elif f == 2:
        # 용수철처럼 바짝 움츠려 뒷발에 힘을 모은다
        streak(a, [(39, 35), (43, 31), (44, 22), (42, 13)], 4)
        racer_leg(a, (35, 38), (41, 38), (42, 43), True)
        racer_leg(a, (20, 37), (13, 39), (7, 43), True, 2.4)
        a.limb([(21, 35), (28, 31), (35, 34)], [5.4, 6.4, 6.2], RUST, sep=INK, full=True, bias=0.06)
        a.limb([(19, 39), (26, 38), (31, 39)], [1.6, 2, 1], CREAM, clip=a._alpha())
        sash(a, (30, 24.6), (30, 38), (39, 17), 1)
        racer_leg(a, (36, 36), (28, 37), (34, 43), r=4.6)
        racer_leg(a, (22, 37), (20, 40), (13, 43), r=2.6)
        racer_head(a, 15, 30, DASH_EYE, -2, 5, teeth=True)
    elif f == 3:
        # 납작하게 뻗어 스쳐 지나가며 할퀸다
        streak(a, [(36, 28), (41, 27), (45, 23), (46, 17)], 3.4)
        racer_leg(a, (34, 31), (40, 36), (45, 38), True, toe=(1, -2))
        racer_leg(a, (20, 32), (21, 38), (27, 41), True, 2.4, toe=(2.6, 0.4))
        a.limb([(19, 30), (27, 29.6), (35, 29.6)], [5.4, 4.6, 5], RUST, sep=INK, full=True, bias=0.06)
        a.limb([(17, 34), (25, 34), (31, 33)], [1.6, 1.6, 1], CREAM, clip=a._alpha())
        sash(a, (29, 24.6), (29, 34), (39, 20))
        racer_leg(a, (34, 32), (37, 39), (43, 43), r=3.8, toe=(1.4, 0.2))
        racer_head(a, 19, 21, DASH_EYE, 4, 5, gape=6)
        for d in ((-5.4, -1), (-5.4, 1.6), (-3.4, 4)):
            a.limb([(9, 38), (9 + d[0], 38 + d[1])], [1.3, 0.5], [IV[2], WHITE], sep=INK, full=True)
        racer_leg(a, (22, 32), (17, 36), (9, 38), r=2.8, toe=(-1.4, 0.2))
    else:
        # 풀린 각반에 제 발이 걸려 코를 박는다
        streak(a, [(33, 17), (35, 10), (41, 7), (46, 10)], 3.6)
        racer_leg(a, (32, 22), (40, 20), (45, 25), True, toe=(0.6, -2.4))
        racer_leg(a, (18, 36), (10, 38), (5, 35), True, 2.4, toe=(-2, -1.6))
        a.limb([(20, 35), (28, 30), (32, 21)], [5.4, 5, 5.8], RUST, sep=INK, full=True, bias=0.06)
        a.limb([(20, 38), (28, 35), (35, 27)], [1.6, 2, 1], CREAM, clip=a._alpha())
        sash(a, (25, 25), (32, 32), (18, 20))
        racer_leg(a, (33, 23), (39, 29), (37, 36), r=4, toe=(-1, 2.4))
        a.limb([(37, 34), (41, 38), (36, 41), (42, 43), (46, 41)], [1.2] * 5, WRAP, sep=INK, full=True)
        racer_leg(a, (24, 37), (29, 41), (34, 43), r=2.6, toe=(3, 0.2))
        racer_head(a, 16, 36, DASH_X, -16, 5, ln=7)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [(3, 20, 5, 23), (8, 16, 9, 19)], IV[3])
    elif f == 3:
        dash(a, [(28, 15, 38, 14), (27, 11, 34, 10)], IV[3])
        for q in ([(9, 30), (3, 32), (0.8, 38)], [(4, 43), (10, 43.8), (16, 42)]):
            a.limb(q, [0.4, 1.2, 0.4], [IV[3], WHITE])
    elif f == 4:
        star(a, 3, 24)
        star(a, 26, 7)
    return a


# ---------------------------------------------------------------- 애꾸 늑대
FW, FH, OX = 144, 112, 66
GRIZ = [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]  # 늙어 희끗한 털
GRIZ_FAR = [STEEL[0], STEEL[0], STEEL[1], STEEL[2]]
FROST = [IV[1], IV[2], IV[3], WHITE]  # 주둥이와 눈썹과 수염
BEAR = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
STRAP = [LACQ[0], LACQ[1], LACQ[2], LACQ[3]]
HIDE = [HAIR[0], LACQ[0], LACQ[1], LACQ[2]]  # 안대
CLAW = [IV[1], IV[3], WHITE]
SILVER = [STEEL[1], STEEL[2], STEEL[3], WHITE]
PATINA = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]


def fur(a: Big, m: np.ndarray, ramp: Ramp, seed: int, flow: Pt = (1, 4), gap: int = 7) -> None:
    """털끝을 짧게 찍는다. 자리는 자세를 따라 돈다"""
    rng = np.random.default_rng(seed)
    lit, dim = np.zeros(m.shape, bool), np.zeros(m.shape, bool)
    for j, y in enumerate(range(0, a.h, gap - 1)):
        for x in range((j % 2) * gap // 2, a.w, gap):
            jx, jy, go = rng.integers(-1, 2), rng.integers(-1, 2), rng.random()
            for t in (0, 0.34, 0.67, 1) if go < 0.62 else ():
                px, py = a.ip(x + jx + flow[0] * t, y + jy + flow[1] * t)
                if 0 <= px < a.w and 0 <= py < a.h:
                    (lit if go < 0.36 else dim)[py, px] = True
    a.tone(lit & m, ramp, 1)
    a.tone(dim & m, ramp, -1)


def shag(a: Big, edge: Sequence[Pt], out: Pt, ramp: Ramp, seed: int, ln: float = 7, step: float = 5, w: float = 3, sep: str = INK) -> None:
    """자락 끝의 들쭉날쭉한 털. 몸을 칠하기 전에 깐다"""
    rng = np.random.default_rng(seed)
    s = spline(edge, 24)
    n = max(2, int(sum(math.hypot(*(q - p)) for p, q in zip(s, s[1:])) / step))
    for i in range(n + 1):
        x, y = s[int(i / n * (len(s) - 1))]
        g = ln * (0.7 + 0.6 * rng.random())
        k = rng.random() * 0.5 - 0.25
        a.limb([(x, y), (x + (out[0] + k * out[1]) * g, y + (out[1] - k * out[0]) * g)], [w, 0.5], ramp, sep=sep, full=True, clip=a.yy < GROUND)


def bell(a: Big, x: float, y: float, r: float = 4.6, ramp: Ramp = GOLD, rot: float = 0, cow: bool = False) -> None:
    """빼앗은 방울. (x, y)는 매단 고리"""
    a.pose(rot, (0, 0), (x, y))
    a.limb([(0, -1), (0, 1.4)], [1.2, 1.2], ramp[1:], sep=INK, full=True)
    if cow:
        m = a.shape([(-2.6, 1.6), (2.6, 1.6), (4.6, 9), (-4.6, 9)], False)
        a.puff(m, ramp, 4, sep=INK, full=True, bias=0.06)
        a.line([(-4, 7.4), (4, 7.4)], ramp[0], m)
        a.ell(0, 10, 1.6, 1.6, ramp[1:], sep=INK, full=True)
    else:
        a.ell(0, r + 1, r, r, ramp, sep=INK, full=True, bias=0.08)
        a.line([(-r + 0.6, r + 1.4), (r - 0.6, r + 1.4)], ramp[0])
        a.stamp(0, r + 2.6, [(-1, 0), (0, 0), (0, 1), (0, 2)], INK)
        a.stamp(-r * 0.5, r * 0.6, [(0, 0), (1, 0), (0, 1)], WHITE)
    a.pose()


BELLS = [(4.0, SILVER, False), (4.8, GOLD, False), (0, PATINA, True), (5.4, GOLD, False), (4.0, PATINA, False)]


def necklace(a: Big, pts: Sequence[Pt], swing: float = 0, seed: int = 0, only: Sequence[int] = (0, 1, 2, 3, 4)) -> None:
    """가죽끈에 줄줄이 꿴 방울"""
    a.limb(pts, [1.5] * len(pts), STRAP[1:], sep=INK, full=True)
    s = spline(pts, 20)
    rng = np.random.default_rng(seed)
    for i in only:
        r, c, cow = BELLS[i]
        x, y = s[int((0.1 + 0.2 * i) * (len(s) - 1))]
        bell(a, x, y + 1, r, c, swing * (0.5 + rng.random()), cow)


def talons(a: Big, x: float, y: float, deg: float, ln: float, spread: float = 26, r: float = 5) -> None:
    """발가락과 발톱. deg는 발가락이 향하는 쪽"""
    for t in (-spread * 1.5, -spread * 0.5, spread * 0.5, spread * 1.5):
        p, q = polar((x, y), deg + t, r), polar((x, y), deg + t, r + ln)
        a.limb([p, q], [1.9, 0.5], CLAW, sep=INK, full=True, clip=a.yy < GROUND)


def king_paw(a: Big, x: float, y: float, deg: float, far: bool = False, ln: float = 6.4, spread: float = 26, r: float = 6.6) -> None:
    c = GRIZ_FAR if far else GRIZ
    talons(a, x, y, deg, ln, spread, r + 0.6)
    clip = a.yy < GROUND
    a.ell(x, y, r, r * 0.92, c, sep=INK, full=True, bias=0.05, clip=clip)
    for t in (-spread * 1.5, -spread * 0.5, spread * 0.5, spread * 1.5):
        a.ell(*polar((x, y), deg + t, r * 0.72), 2.6, 2.6, c, sep=c[0], bias=0.1, clip=clip)


def king_arm(a: Big, pts: Sequence[Pt], deg: float, far: bool = False, point: bool = False, spread: float = 26, ln: float = 6.4) -> None:
    """가죽 토시를 찬 긴 팔. point면 발톱 하나로 가리킨다"""
    c = GRIZ_FAR if far else GRIZ
    p, q, h = pts
    dx, dy = h[0] - q[0], h[1] - q[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    side = 1 if uy > 0.3 else -1
    # 팔꿈치 뒤로 뻗친 털
    fluff(a, [((q[0], q[1]), (q[0] - ux * 5 + uy * 9 * side, q[1] - uy * 5 - ux * 9 * side), 3.4), ((q[0] + ux * 4, q[1] + uy * 4), (q[0] + uy * 10 * side, q[1] - ux * 10 * side + 2), 2.8)], c)
    if point:
        x, y = h
        a.limb([h, (x + ux * 10, y + uy * 10)], [3, 2.2], c, sep=INK, full=True)
        a.limb([(x + ux * 10, y + uy * 10), (x + ux * 19, y + uy * 19 + 1)], [2.2, 0.5], CLAW, sep=INK, full=True)
        a.ell(x, y, 6.4, 6, c, sep=INK, full=True, bias=0.05)
        for i in range(3):
            a.ell(x - 1 + ux * 2, y + 1 + i * 2.6, 3.2, 1.9, c, sep=c[0], full=True, bias=0.1)
    else:
        king_paw(a, *h, deg, far, ln, spread)
    m = a.limb([p, q], [10, 7.4], c, sep=INK, full=True, bias=-0.04)
    fur(a, m, c, 5)
    a.limb([q, h], [7.2, 5.4], c, sep=INK, full=True)
    # 토시
    b0, b1 = (q[0] + dx * 0.34, q[1] + dy * 0.34), (q[0] + dx * 0.72, q[1] + dy * 0.72)
    w = a.limb([b0, b1], [7.2, 6.4], STRAP[:3] if far else STRAP, sep=INK, full=True, clip=((a.xx - b0[0]) * ux + (a.yy - b0[1]) * uy > -1) & ((a.xx - b1[0]) * ux + (a.yy - b1[1]) * uy < 1))
    for t in (0.42, 0.56, 0.68):
        cx, cy = q[0] + dx * t, q[1] + dy * t
        a.line([(cx - uy * 6 - ux * 2, cy + ux * 6 - uy * 2), (cx + uy * 6 + ux, cy - ux * 6 + uy)], STRAP[0], w)


def king_leg(a: Big, hip: Pt, knee: Pt, ankle: Pt, far: bool = False, kick: float = 0) -> None:
    """굵은 허벅지와 짐승의 발목. kick이면 발끝이 들린다"""
    c = GRIZ_FAR if far else GRIZ
    x, y = ankle
    clip = a.yy < GROUND
    d = 180 + kick
    q = polar((x, y), d, 11)
    talons(a, *polar((x, y), d, 9), d, 5, 20, 5)
    a.limb([(x, y), q], [5, 5.4], c, sep=INK, full=True, clip=clip, bias=0.05)
    for t in (-24, 24):
        p0, p1 = polar(q, d + t, 1), polar(q, d + t, 5)
        a.line([p0, p1], c[0])
    a.limb([knee, ((knee[0] + x) / 2 + 3, (knee[1] + y) / 2), (x, y)], [8, 5.6, 4.8], c, sep=INK, full=True, clip=clip)
    m = a.limb([hip, knee], [15, 9.6], c, sep=INK, full=True, bias=-0.02, clip=clip)
    fur(a, m, c, 8)


def coat_layers(a: Big, m: np.ndarray, neck: Pt, seed: int, gap: float = 12, amp: float = 8, teeth: float = 8) -> None:
    """목에서 부챗살로 누운 털을 여러 겹으로 나눈다. 겹마다 털끝은 밝고 그 바로 밑은 그늘진다"""
    rng = np.random.default_rng(seed)
    dx, dy = a.xx - neck[0], a.yy - neck[1]
    rad, ang = np.hypot(dx, dy), np.arctan2(dy, dx) + math.pi
    left = m.copy()
    last = np.full(m.shape, -99.0)
    lit, dim, line = np.zeros_like(m), np.zeros_like(m), np.zeros_like(m)
    for k in range(1, 14):
        u = ang * teeth + k * 0.5
        n = np.floor(u).astype(int)
        f = u - n
        skew = np.where(f < 0.62, f / 0.62, (1 - f) / 0.38)
        edge = k * gap + rng.uniform(-3, 3, 80)[n % 80] + amp * skew
        here = left & (rad < edge)
        lit |= here & (edge - rad < 3.2) & (edge - rad >= 1)
        line |= here & (edge - rad < 1) & (rad > 8)
        dim |= here & (rad - last < 3)
        left &= ~here
        last = edge
    a.tone(lit, BEAR, 1)
    a.tone(dim | line, BEAR, -1)


def cape(a: Big, pts: Sequence[Pt], hems: Sequence[tuple[Sequence[Pt], Pt]], mad: bool = False, seed: int = 3) -> np.ndarray:
    """곰 가죽 망토. pts의 앞 여섯 점이 등줄기다. 성나면 털끝까지 곤두선다"""
    for i, (edge, out) in enumerate(hems):
        shag(a, edge, out, BEAR[1:], seed + i, 10 if mad else 7, 5.4)
    # 등줄기의 털. 등을 따라 눕되 끝만 들려야 가장자리가 사슬처럼 보이지 않는다
    s = spline(pts[1:6], 24)
    for i in range(6, len(s) - 6, 9):
        (x0, y0), (x1, y1) = s[i - 4], s[i + 4]
        n = math.hypot(x1 - x0, y1 - y0) or 1
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        x, y = s[i]
        g = 11 if mad else 8
        a.limb([(x - uy * -1.5, y - ux * -1.5), (x + ux * g * 0.5 + uy * 1.6, y + uy * g * 0.5 - ux * 1.6), (x + ux * g + uy * 3.6, y + uy * g - ux * 3.6)], [3.6, 2.8, 0.5], BEAR[1:], sep=INK, full=True)
    m = a.shape(pts)
    a.puff(m, BEAR, 13, sep=INK, full=True)
    coat_layers(a, m, (pts[0][0], pts[0][1] - 4), seed)
    # 목둘레의 밝은 깃털
    x1, y1 = pts[1]
    lap = [(x1 - 3, y1 - 1), (x1 + 6, y1 + 8), (x1 + 9, y1 + 20), (pts[-1][0] + 8, pts[-1][1] - 2)]
    shag(a, lap, (0.75, 0.65), WOOL, seed + 9, 9, 4.6, 4, PAPER[0])
    return m


def bear_mask(a: Big, x: float, y: float, rot: float = 0) -> None:
    """망토의 어깨에 걸린 곰 머리. 눈은 실로 꿰맸다. 이것이 없으면 등이 고슴도치로 보인다"""
    a.pose(rot, (x, y))
    for s in (-1, 1):
        a.ell(x + s * 8.6, y - 8, 4.4, 4.4, BEAR, sep=INK, full=True, bias=0.1)
        a.ell(x + s * 8.4, y - 7.6, 2.2, 2.2, [DIRT[3], DIRT[4]], bias=0.1)
    m = a.ell(x, y, 12.4, 10, BEAR, sep=INK, full=True, bias=0.16)
    fur(a, m, BEAR, 31, (0.6, 2.6), 5)
    # 가죽만 남아 아래턱이 없고 윗니가 드리운다
    for s in (-1, 1):
        a.limb([(x + s * 3.6, y + 7), (x + s * 3.8, y + 12)], [1.7, 0.5], CLAW, sep=INK, full=True)
    a.ell(x, y + 4.4, 6.6, 4.8, WOOL, sep=INK, full=True, bias=0.05)
    a.ell(x, y + 1.4, 2.8, 1.9, [INK, HAIR[1]], bias=-0.2)
    a.line([(x, y + 3), (x, y + 6)], INK)
    for s in (-1, 1):
        a.stamp(x + s * 6.6, y - 2.6, [(-2, -2), (-1, -1), (0, 0), (1, 1), (2, 2), (2, -2), (1, -1), (-1, 1), (-2, 2)], INK)
        a.stamp(x + s * 6.6, y - 2.6, [(-1, -1), (0, 0), (1, 1), (1, -1), (-1, 1)], PAPER[3])
    a.pose()


def hackles(a: Big, edge: Sequence[Pt], out: Pt, seed: int = 12, ln: float = 11) -> None:
    """목덜미와 등에 곤두선 털"""
    shag(a, edge, (out[0] + 0.45, out[1]), GRIZ, seed, ln, 4.4, 5.4, GRIZ[0])


def bear_paw(a: Big, pts: Sequence[Pt]) -> None:
    """앞으로 여민 곰 가죽의 앞발"""
    x, y = pts[-1]
    (px, py) = pts[-2]
    d = math.degrees(math.atan2(-(y - py), x - px))
    talons(a, x, y, d, 4.4, 24, 3.4)
    m = a.limb(pts, [5.4] * (len(pts) - 1) + [4.8], BEAR, sep=INK, full=True, bias=0.06)
    fur(a, m, BEAR, 2, (1, 3), 5)


# 먼 눈과 가까운 눈
E1 = {"k": INK, "w": WHITE, "y": BRASS[3], "o": BRASS[2], "R": RED[2], "D": RED[0], "F": FIRE[3], "f": RED[3], "s": ROSE[1], "S": ROSE[2]}
SLY = ["kkkkkkk.", "yykkkykk", ".ykkkyy.", "..yyyy.."]
SHUT = ["........", "kk....kk", ".kkkkkk.", "........"]
GLARE = ["kk......", "kkkkk...", "yykkkkk.", "yykkkykk", ".yyyyy.."]
FLINCH = ["kk......", ".kkkk...", "...kkkk.", ".kkkk...", "kk......"]
# 흉터가 세로로 지나는 붉은 눈
SCAR = [
    ".......SS...",
    ".......SS...",
    "k......SS.kk",
    "......SSkkkk",
    ".kkkkkSkkkk.",
    "kfFFkkkFFfk.",
    "kRFFkkkFFRk.",
    ".kRRFFFRRk..",
    "..kkRRRkk...",
    "....SSk.....",
    "....SS......",
    "...SS.......",
]
SCAR_SHUT = [
    ".......SS...",
    ".......SS...",
    ".......SS.kk",
    "......SSkkk.",
    "....kkSkk...",
    "..kkkkk.....",
    "....kkkkk...",
    ".....SSkkkk.",
    "....SS....kk",
    "....SS......",
    "...SS.......",
]


def lay_eye(a: Big, x: float, y: float, rows: Sequence[str]) -> None:
    """고개가 기울어도 눈 모양은 흐트러지지 않게 가운데만 옮겨 찍는다"""
    cx, cy = a.ip(x, y)
    a.cv.grid(cx - len(rows[0]) // 2, cy - len(rows) // 2, rows, E1)


def beard(a: Big, x: float, y: float, k: float = 1) -> None:
    """턱 밑으로 뾰족하게 모인 흰 수염"""
    m = a.shape([(x - 26, y + 9), (x - 23, y + 17 * k), (x - 21, y + 16 * k), (x - 17, y + 25 * k), (x - 13, y + 18 * k), (x - 9, y + 21 * k), (x - 3, y + 9)], False)
    a.puff(m, FROST, 6, sep=INK, full=True)
    for i, h in ((-20, 15), (-16, 20), (-11, 16)):
        a.line([(x + i, y + 10), (x + i + 1, y + h * k)], FROST[0], m)


def king_head(a: Big, x: float, y: float, tilt: float, eye: Sequence[str], mouth: str, mad: bool, flat: float = 0) -> None:
    """희끗한 갈기에 묻힌 큰 머리. (x, y)는 두 눈 뒤쪽 가운데. mad면 안대가 없다"""
    a.pose(tilt, (x, y))
    # 갈기. 겉둘레만 먹선으로 떼고 안쪽 결은 옅게 둔다
    up = -6 if mad else 0
    a.limb([(x + 5, y - 6), (x + 9, y + 3), (x + 2, y + 15)], [13, 15, 9], GRIZ, sep=INK, full=True)
    fluff(a, [
        ((x + 6, y - 6), (x + 24, y - 12 + up * 1.4), 5), ((x + 8, y), (x + 29, y - 2 + up), 6), ((x + 8, y + 5), (x + 28, y + 9 + up * 0.6), 6),
        ((x + 6, y + 9), (x + 23, y + 19 + up * 0.3), 6), ((x + 1, y + 11), (x + 13, y + 26), 6), ((x - 5, y + 10), (x + 2, y + 28), 5.4),
    ], GRIZ, 0.1)
    # 귀. 가까운 쪽은 싸우다 찢겼다
    ear(a, (x - 13, y - 8), (x - 15 + flat, y - 27 + flat * 0.9), (x - 2, y - 13), GRIZ_FAR, HAIR[1], True)
    pts = [(x + 0, y - 13), (x + 5 + flat, y - 21 + flat * 0.6), (x + 8 + flat, y - 30 + flat), (x + 11 + flat, y - 23 + flat * 0.9), (x + 9.4 + flat * 0.7, y - 21 + flat * 0.7), (x + 14 + flat * 0.8, y - 18 + flat * 0.7), (x + 15, y - 6)]
    m = a.shape(pts, False)
    a.puff(m, GRIZ, 6, sep=INK, full=True)
    a.poly([(x + 4, y - 13), (x + 8 + flat * 0.8, y - 24 + flat * 0.8), (x + 11, y - 11)], ROSE[0], sep=GRIZ[1], full=True)
    fluff(a, [((x + 3, y - 10), (x + 7 + flat * 0.4, y - 18 + flat * 0.4), 1.8)], GRIZ[2:], sep=GRIZ[1])

    gape = {"bite": 17, "yelp": 9, "howl": 8}.get(mouth, 0)
    skull = a.shape([(x - 15, y - 2), (x - 12, y - 11), (x - 2, y - 15), (x + 9, y - 13), (x + 16, y - 5), (x + 17, y + 6), (x + 11, y + 14), (x, y + 16), (x - 10, y + 13)])
    lift = -gape * 0.2
    nose = (x - 31, y + 3 + lift)
    if gape:
        low = (x - 25, y + 9 + gape)
        jaw = a.limb([(x + 1, y + 9), (x - 10, y + 11 + gape * 0.6), low], [7.4, 5.6, 3.8], FROST, sep=INK, full=True)
        fur(a, jaw, FROST, 3, (-1, 3), 6)
        beard(a, x + 1, y + gape * 0.86, 0.8)
        g = a.poly([(nose[0] + 3, nose[1] + 4), (x - 3, y + 5), (x + 4, y + 9), (x - 8, y + 9 + gape * 0.55), (low[0] + 2, low[1] - 2), (low[0] - 1.4, low[1] - 3)], RED[0], sep=INK, full=True)
        a.limb([(x - 5, y + 9 + gape * 0.36), (x - 14, y + 7.4 + gape * 0.66), (low[0] + 4, low[1] - 4)], [3.4, 3.4, 2.6], ROSE, clip=g, bias=0.1)
        for t, h in () if mouth == "howl" else ((0.04, 5), (0.24, 3), (0.42, 3), (0.6, 2.4)):
            bx, by = low[0] + 1 + (x - 6 - low[0]) * t, low[1] - 2 - gape * 0.42 * t
            a.poly([(bx - 1.4, by), (bx + 1.4, by), (bx, by - h)], WHITE)
    a.puff(skull, GRIZ, 11, sep=INK, full=True, bias=0.08)
    fur(a, skull & (a.yy < a.at(x, y - 4)[1]), GRIZ, 11, (2, 3), 6)
    # 볼털
    fluff(a, [((x + 6, y + 4), (x + 18, y + 8 + up * 0.5), 3.4), ((x + 4, y + 8), (x + 14, y + 16 + up * 0.4), 3.6), ((x - 1, y + 10), (x + 6, y + 21), 3.2)], GRIZ[1:], 0.12, sep=GRIZ[0])
    if not gape:
        beard(a, x, y)
    muz = a.shape([(x - 5, y - 5 + lift * 0.2), (x - 16, y - 3 + lift * 0.6), (x - 27, y - 1 + lift), (x - 32, y + 3 + lift), (x - 31, y + 8 + lift), (x - 22, y + 11 + lift * 0.6), (x - 10, y + (12 if not gape else 8)), (x + 1, y + (11 if not gape else 8)), (x + 5, y + 5)])
    a.puff(muz, FROST, 8, sep=GRIZ[0], full=True, bias=0.06)
    a.limb([(x + 2, y - 5), (x - 12, y - 4 + lift * 0.5), (x - 24, y - 0.4 + lift)], [6, 4.4, 1.6], GRIZ, clip=muz | skull, bias=0.1)
    for i, j in ((-22, 5), (-18, 7), (-15, 4)):
        a.stamp(x + i, y + j + lift * 0.6, [(0, 0)], IV[0])
    # 콧잔등의 묵은 흉터
    a.line([(x - 18, y - 5 + lift * 0.5), (x - 13, y + 3 + lift * 0.4)], ROSE[2], muz)
    a.line([(x - 14, y - 5 + lift * 0.5), (x - 18, y + 1 + lift * 0.4)], ROSE[2], muz)
    a.ell(nose[0] + 0.6, nose[1], 4, 3.6, [INK, HAIR[0], HAIR[1]], sep=INK, full=True)
    a.stamp(nose[0] - 1.4, nose[1] - 2, [(0, 0), (1, 0), (0, 1)], STEEL[3])

    if mouth == "smirk":
        # 한쪽 입꼬리만 볼까지 올라간다
        for d in (0, 0.8):
            a.line([(x - 28, y + 8.4 + d * 0.5), (x - 18, y + 9.8 + d), (x - 10, y + 7.6 + d), (x - 5, y + 2 + d)], INK)
        a.line([(x - 7, y + 0.6), (x - 3, y + 2.4)], INK)
        a.poly([(x - 20.6, y + 9.6), (x - 17.4, y + 9.6), (x - 19, y + 13.4)], WHITE, sep=INK, full=True)
        a.poly([(x - 12.6, y + 9), (x - 9.6, y + 8), (x - 10.4, y + 11.6)], WHITE, sep=INK, full=True)
    elif mouth == "stare":
        for d in (0, 0.8):
            a.line([(x - 28, y + 9 + d), (x - 18, y + 7.6 + d), (x - 9, y + 8.4 + d), (x - 4, y + 11 + d)], INK)
        a.poly([(x - 21, y + 8.4), (x - 17.6, y + 8.4), (x - 19, y + 12.4)], WHITE, sep=INK, full=True)
    elif mouth == "snarl":
        g = a.shape([(x - 29, y + 6), (x - 21, y + 3), (x - 11, y + 4), (x - 3, y + 7), (x + 2, y + 13), (x - 3, y + 13), (x - 10, y + 11.6), (x - 20, y + 12.4), (x - 28, y + 11)]) & (muz | skull)
        a._sep(g, INK, True)
        paint(a, g, WHITE)
        c, s = math.cos(a.ang), math.sin(a.ang)
        mx, my = a.at(x - 14, y + 8.6)
        u, v = (a.xx - mx) * c + (a.yy - my) * s, -(a.xx - mx) * s + (a.yy - my) * c
        zig = np.abs((u % 5) - 2.5) * 1.1 - 1.4 + u * 0.12
        paint(a, g & (np.abs(v - zig) < 0.75), INK)
        paint(a, g & (v > zig + 2.6), IV[2])
        # 주둥이에 잡힌 주름
        for i in (-20, -15, -10):
            a.line([(x + i, y - 1.6), (x + i + 2, y + 1)], IV[0])
    else:
        for t, h in () if mouth == "howl" else ((0.0, 7), (0.18, 3.4), (0.34, 3), (0.5, 4.4), (0.66, 3)):
            bx, by = nose[0] + 5 + (x - 3 - nose[0] - 5) * t, nose[1] + 4.6 + (y + 6 - nose[1] - 4.6) * t
            a.poly([(bx - 1.6, by), (bx + 1.6, by), (bx, by + h)], WHITE)
    if eye in (SHUT, FLINCH):
        a.ell(x - 11.6, y - 2.4, 6, 4, GRIZ[3:], clip=skull | muz, bias=0.4)
    lay_eye(a, x - 12, y - (2 if eye in (SHUT, FLINCH) else 4), eye)
    # 흰 눈썹
    brow = {True: [(x - 18, y - 8), (x - 12, y - 7), (x - 6, y - 3.6)], False: [(x - 18, y - 6.6), (x - 13, y - 9.6), (x - 7, y - 8.6)]}[(mad or mouth == "stare") and eye == GLARE]
    a.limb(brow, [1.2, 1.9, 0.8], FROST[1:], sep=INK, full=True)
    if not mad:
        a.limb([(x - 7, y - 12), (x + 2, y - 7), (x + 12, y + 1), (x + 17, y + 6)], [1.3] * 4, HIDE[:3], sep=INK, full=True)
        p = a.shape([(x - 3, y - 7), (x + 4, y - 9), (x + 10, y - 5), (x + 9, y + 1), (x + 4, y + 4), (x - 2, y + 1)])
        a.puff(p, HIDE, 5, sep=INK, full=True, bias=0.05)
        for i, j in ((-1, -4), (3, -6), (7, -4), (7, 0), (3, 2), (0, 0)):
            a.stamp(x + i, y + j, [(0, 0)], LACQ[3])
    else:
        lay_eye(a, x + 4, y - 4, SCAR_SHUT if eye in (FLINCH, SHUT) else SCAR)
    a.pose()


def king_tail(a: Big, pts: Sequence[Pt], mad: bool) -> None:
    rr = [7, 10, 9.6, 7, 0.8][-len(pts):]
    m = a.limb(pts, rr, GRIZ, sep=INK, full=True, fur=(0.2, 20) if mad else (0.1, 11), tip=(FROST, 0.74), bias=-0.04, clip=a.yy < GROUND)
    fur(a, m, GRIZ, 21, (4, 2), 7)


def body(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> np.ndarray:
    m = a.limb(pts, rr, GRIZ, sep=INK, full=True, bias=-0.08, clip=a.yy < GROUND)
    fur(a, m, GRIZ, 9)
    return m


def oneeye(name: str, mad: bool) -> Big:
    a = Big(FW, FH)
    b = 1 if name == "breathe" else 0
    if name in ("idle", "breathe") and not mad:
        # 한 팔을 무릎에 걸치고 느긋하게 버틴다
        king_tail(a, [(102, 92), (113, 99), (125, 100), (133, 94), (137, 83 + b)], False)
        king_leg(a, (84, 88), (66, 88), (70, 104), True)
        king_arm(a, [(54, 66 + b), (38, 82 + b * 0.5), (32, 101)], 200, True)
        body(a, [(62, 62 + b), (80, 68 + b * 0.5), (98, 86)], [20, 22, 19])
        king_leg(a, (100, 90), (82, 84), (90, 104))
        king_arm(a, [(78, 64 + b), (86, 79 + b), (63, 82 + b)], 222)
        cape(a, [(50, 44 + b), (60, 32 + b), (76, 25 + b), (94, 28 + b), (110, 42 + b), (121, 64 + b), (126, 88), (117, 95), (106, 90), (98, 80 + b), (92, 70 + b), (78, 66 + b), (62, 62 + b)],
             [([(125, 84), (120, 95), (108, 91), (98, 80 + b)], (0.1, 1)), ([(96, 76 + b), (88, 69 + b), (76, 66 + b), (64, 62 + b)], (-0.2, 1))])
        bear_mask(a, 90, 45 + b, 8)
        bear_paw(a, [(74, 58 + b), (70, 66 + b), (68, 73 + b)])
        necklace(a, [(36, 60 + b), (46, 69 + b), (58, 70 + b), (70, 62 + b)], 0)
        king_head(a, 44, 42 + b, 0, SHUT if b else SLY, "smirk", False)
    elif name in ("idle", "breathe"):
        # 네발로 버티고 온몸의 털을 세운다
        king_tail(a, [(110, 84), (124, 78), (132, 64), (130 + b, 46)], True)
        king_leg(a, (90, 86), (76, 92), (80, 104), True)
        king_arm(a, [(52, 68 + b), (34, 80 + b), (24, 101)], 200, True, spread=30, ln=8)
        body(a, [(60, 66 + b), (80, 64 + b * 0.5), (102, 82)], [19, 22, 18])
        king_leg(a, (104, 86), (94, 88), (106, 104))
        king_arm(a, [(74, 70 + b), (78, 88 + b * 0.5), (62, 101)], 200, spread=30, ln=8)
        hackles(a, [(54, 40 + b), (68, 28 + b), (86, 24 + b), (106, 34 + b), (118, 50 + b)], (0.4, -1))
        cape(a, [(50, 46 + b), (60, 34 + b), (76, 27 + b), (94, 29 + b), (112, 42 + b), (124, 60 + b), (128, 80), (117, 86), (106, 80), (96, 74 + b), (86, 72 + b), (74, 68 + b), (60, 64 + b)],
             [([(126, 74), (122, 86), (108, 82), (96, 74 + b)], (0.3, 1)), ([(94, 74 + b), (86, 72 + b), (74, 68 + b), (62, 64 + b)], (0, 1))], True)
        bear_mask(a, 91, 48 + b, 8)
        necklace(a, [(32, 66 + b), (42, 76 + b), (54, 77 + b), (68, 68 + b)], 14, 3)
        king_head(a, 42, 50 + b, -4, GLARE, "snarl", True)
    elif name == "ready":
        # 몸을 일으켜 발톱으로 한 사람을 가리킨다
        if mad:
            king_tail(a, [(108, 88), (122, 84), (132, 70), (130, 50)], True)
        else:
            king_tail(a, [(106, 92), (120, 98), (132, 92), (137, 78)], False)
        king_leg(a, (86, 88), (70, 90), (72, 104), True)
        king_arm(a, [(62, 68), (50, 84), (44, 101)], 200, True)
        body(a, [(70, 62), (84, 70), (98, 87)], [20, 21, 18])
        king_leg(a, (100, 90), (86, 88), (98, 104))
        if mad:
            hackles(a, [(68, 30), (82, 20), (98, 22), (114, 38), (124, 56)], (0.4, -1))
        cape(a, [(60, 40), (70, 28), (84, 21), (100, 25), (115, 42), (125, 66), (130, 90), (119, 95), (108, 88), (100, 76), (92, 68), (80, 64), (68, 60)],
             [([(128, 84), (122, 95), (110, 89), (100, 78)], (0.2, 1)), ([(98, 74), (90, 68), (80, 65), (70, 60)], (0, 1))], mad)
        bear_mask(a, 101, 42, 14)
        necklace(a, [(54, 62), (58, 80), (72, 84), (86, 66)], 0 if not mad else -14, only=(1, 2, 3))
        king_head(a, 58, 37, -5, GLARE, "snarl" if mad else "stare", mad)
        king_arm(a, [(82, 64), (62, 76), (36, 74)], 180, point=True)
    elif name == "strike":
        # 망토를 날리며 덮쳐 문다
        king_tail(a, [(110, 78), (122, 85), (132, 79), (136, 65)], mad)
        king_leg(a, (98, 78), (100, 94), (110, 104), True)
        king_arm(a, [(56, 54), (40, 36), (22, 26)], 160, True, spread=30, ln=8)
        body(a, [(62, 62), (84, 66), (104, 74)], [19, 19, 16])
        king_leg(a, (106, 78), (116, 92), (131, 104))
        if mad:
            hackles(a, [(62, 38), (78, 28), (94, 23), (108, 18)], (0.5, -1))
        cape(a, [(54, 44), (66, 33), (84, 26), (103, 20), (118, 10), (129, 13), (125, 26), (130, 40), (120, 50), (106, 58), (90, 62), (74, 64), (60, 60)],
             [([(120, 11), (129, 13), (126, 26), (130, 40), (122, 49)], (1, 0.1)), ([(118, 51), (106, 58), (90, 63), (74, 64)], (0.4, 1))], mad)
        bear_mask(a, 100, 39, -14)
        king_head(a, 44, 52, 2, GLARE, "bite", mad, 7)
        king_arm(a, [(74, 70), (58, 88), (36, 96)], 186, spread=30, ln=8)
        # 달려드는 바람에 방울이 어깨 뒤로 날린다
        necklace(a, [(56, 70), (68, 73), (80, 72), (94, 64)], -60, 1, (1, 2, 3))
    elif name == "cast":
        # 고개를 젖혀 달을 보고 운다
        king_tail(a, [(100, 94), (116, 99), (130, 94), (138, 80)], mad)
        king_leg(a, (82, 90), (62, 92), (66, 104), True)
        king_arm(a, [(56, 68), (46, 84), (38, 101)], 200, True)
        body(a, [(66, 60), (76, 72), (92, 88)], [19, 21, 19])
        king_leg(a, (96, 91), (80, 90), (92, 104))
        if mad:
            hackles(a, [(82, 38), (98, 38), (112, 50), (122, 68)], (0.7, -0.7))
        cape(a, [(60, 48), (74, 38), (90, 36), (106, 44), (118, 62), (128, 84), (130, 98), (119, 100), (106, 92), (98, 80), (90, 70), (78, 66), (66, 64)],
             [([(130, 92), (124, 101), (110, 95), (98, 82)], (0.2, 1)), ([(96, 78), (88, 70), (78, 67), (68, 64)], (0, 1))], mad)
        bear_mask(a, 102, 60, 26)
        king_arm(a, [(78, 68), (72, 86), (58, 101)], 200)
        king_head(a, 66, 40, 50, SHUT, "howl", mad, 4)
        necklace(a, [(46, 58), (52, 70), (64, 75), (78, 66)], 24, 2)
    else:
        # 뒤로 나가떨어지며 방울이 튄다
        king_tail(a, [(104, 93), (114, 101), (125, 101), (132, 95), (136, 86)], True)
        king_leg(a, (86, 88), (66, 86), (52, 88), True, -52)
        king_arm(a, [(62, 62), (44, 60), (32, 46)], 110, True, spread=32)
        body(a, [(76, 62), (86, 72), (96, 88)], [20, 21, 19])
        king_leg(a, (98, 91), (80, 92), (86, 104))
        if mad:
            hackles(a, [(80, 32), (96, 26), (112, 36), (122, 52)], (0.6, -0.8))
        cape(a, [(66, 46), (76, 34), (92, 28), (108, 34), (122, 50), (131, 70), (133, 90), (122, 94), (112, 86), (104, 76), (96, 68), (84, 66), (72, 62)],
             [([(133, 84), (126, 95), (113, 88), (104, 78)], (0.4, 1)), ([(102, 74), (94, 68), (84, 66), (74, 62)], (0, 1))], mad)
        bear_mask(a, 108, 50, 24)
        king_head(a, 70, 40, 14, FLINCH, "yelp", mad, 9)
        necklace(a, [(54, 62), (64, 72), (76, 72), (88, 62)], -30, 5, (1, 3))
        king_arm(a, [(92, 62), (110, 62), (120, 44)], 70, spread=32)
    a = finish(a, GROUND)
    if name == "cast":
        moon(a, 30, 8, mad)
    elif name == "hurt":
        for x, y, r, c, rot in ((58, 7, 4, SILVER, 40), (16, 66, 4, PATINA, -50), (24, 88, 4, GOLD, 20)):
            loose(a, x, y, r, c, rot)
    elif name == "strike":
        for q in ([(4, 40), (2, 50), (4, 60)], [(10, 36), (7, 44)], [(30, 8), (40, 5)], [(48, 14), (60, 9)]):
            a.limb(q, [0.6] * len(q), [IV[3]])
    return a


def loose(a: Big, x: float, y: float, r: float, c: Ramp, rot: float) -> None:
    """떨어져 나온 방울"""
    b = Big(a.w, a.h)
    bell(b, x, y, r, c, rot)
    a.cv.paste(b.outline().cv, 0, 0)


def moon(a: Big, x: float, y: float, mad: bool) -> None:
    """입에서 퍼지는 울음"""
    for r in (10, 16, 22):
        q = [polar((x + 8, y + 6), t, r) for t in range(158, 236, 8)]
        a.limb(q, [1.6] * len(q), [INK], clip=a.xx > 0)
        a.limb(q, [0.6] * len(q), [(RED[3] if mad else BRASS[3])], clip=a.xx > 1)


KING_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt")


def save_king(rows: Sequence[Sequence[Big]]) -> Image.Image:
    for i, r in enumerate(rows):
        check_king(f"boss_oneeye {i}줄", r)
    im = sheet([[a.cv for a in r] for r in rows], FW, FH)
    assert not off_palette(im), off_palette(im)
    top = int(np.nonzero(np.array(rows[0][0].cv.im)[:, :, 3])[0].min())
    save(im, "boss_oneeye.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(KING_COLS)} for _ in rows],
    })
    return im


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """늑대 목걸이. 이빨과 방울을 꿴 가죽끈. 24x24"""
    a = Big(24, 24)
    loop = [(5, 14), (2.6, 9), (5, 4), (11.5, 2.4), (18, 4), (20.4, 9), (18, 14)]
    a.limb(loop, [1.1] * 7, STRAP[1:], sep=INK, full=True)
    a.limb([(5, 13), (8, 15.4), (11.5, 16), (15, 15.4), (18, 13)], [1.2] * 5, STRAP[1:], sep=INK, full=True)
    for x, y, d, n in ((5, 14, 250, 6), (18, 14, 290, 6), (8, 15.6, 260, 6.4), (15, 15.6, 280, 6.4)):
        a.limb([(x, y), polar((x, y), d, n * 0.6), polar((x, y), d - 8 if d < 270 else d + 8, n)], [1.9, 1.6, 0.5], [IV[1], IV[3], WHITE], sep=INK, full=True)
    bell(a, 11.5, 14.6, 3.6, GOLD)
    return a.outline().cv


# ---------------------------------------------------------------- 저장
MOBS: dict[str, Callable[[int], Big]] = {"wolf": wolf, "whitewolf": whitewolf, "wilddog": wilddog, "dhole": dhole}


def show(out: Path, mobs: Image.Image, king: Image.Image) -> None:
    """풀밭과 굴 바탕에 4배와 1배로 모아 본다"""
    half = Image.new("RGBA", (FW * 3, FH * 4), (0, 0, 0, 0))
    for r in range(2):
        for h in range(2):
            half.alpha_composite(king.crop((h * FW * 3, r * FH, (h + 1) * FW * 3, (r + 1) * FH)), (0, (r * 2 + h) * FH))
    one = Image.new("RGBA", (max(mobs.width + 32, half.width), mobs.height + half.height), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 0))
    one.alpha_composite(charm().im, (mobs.width + 4, 4))
    one.alpha_composite(half, (0, mobs.height))
    for name, bg in (("field", "#606c3c"), ("cave", "#30281f")):
        preview(one, out / f"wolfden_{name}.png", 4, bg)
        preview(one, out / f"wolfden_{name}_1x.png", 1, bg)


def main() -> None:
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        check(name, sheet([row], 48, 48), air={3: (0, 6)})
        rows.append(row)
    mobs = sheet(rows, 48, 48)
    save(mobs, "mobs_wolfden.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    king = save_king([[oneeye(n, mad) for n in KING_COLS] for mad in (False, True)])
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), mobs, king)


if __name__ == "__main__":
    main()
