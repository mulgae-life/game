"""곁 사냥터 "밤나무 골": 밤송이, 밤바구미, 어치, 새끼 멧돼지, 둘째·셋째 알밤과 알밤 삼 형제, 밤 가시 노리개.

실행: python3 tools/art/den_chestnut.py [--preview 폴더]
결과: public/assets/mobs_chestnut.png/json(48x48, 다섯 칸씩 한 줄에 한 종),
      public/assets/boss_nutbros.png/json(첫 줄은 밤송이에 든 삼 형제, 둘째 줄은 밖으로 나온 첫째)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

from boss_kit import GROUND, Big, finish, polar
from boss_kit import check as check_king
from mob_kit import WHITE, Pt, Ramp, along, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"]
RED, FOX, ROSE, BRASS, STEEL = P["red"], P["fox"], P["rose"], P["brass"], P["steel"]
BLUE, TEAL, LEAF, WATER = P["blue"], P["teal"], P["leaf"], P["water"]
GLOW = P["glow"][0]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

NUT = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]  # 윤이 나는 밤색
PALE = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], GLOW]  # 알밤의 밑동. NUT와 단계가 하나씩 맞는다
LIMB = [LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
LIMB_FAR = [LACQ[0], LACQ[1], LACQ[2]]
GREEN = ([LEAF[0], LEAF[1], LEAF[2]], [LEAF[2], LEAF[3], LEAF[4], BRASS[3]], LEAF[0])  # 풋밤송이: 속, 가시, 그늘
GOLD = ([DIRT[0], DIRT[1], BRASS[0]], [BRASS[0], BRASS[1], BRASS[2], BRASS[3]], DIRT[0])  # 다 익은 밤송이


# ---------------------------------------------------------------- 함께 쓰는 것
def swap(a: Big, m: np.ndarray, src: Ramp, dst: Ramp) -> None:
    """m 안의 src 색을 같은 단계의 dst 색으로 바꾼다. 명암을 이어 받은 채 빛깔만 갈린다"""
    px = np.array(a.cv.im)
    out = px.copy()
    for s, d in zip(src, dst):
        out[m & (px == rgba(s)).all(-1)] = rgba(d)
    lay(a, out)


def lay(a: Big, px: np.ndarray) -> None:
    """고친 픽셀로 캔버스를 바꾼다"""
    a.cv.im = Image.fromarray(px, "RGBA")
    a.cv.d = ImageDraw.Draw(a.cv.im)


def local(a: Big, x: float, y: float) -> tuple[np.ndarray, np.ndarray]:
    """(x, y)를 원점으로 하고 자세만큼 기울어진 좌표"""
    ox, oy = a.at(x, y)
    c, s = math.cos(a.ang), math.sin(a.ang)
    dx, dy = a.xx - ox, a.yy - oy
    return dx * c + dy * s, -dx * s + dy * c


def thorn(a: Big, p: Pt, d: Pt, ln: float, w: float, lum: float, c: Ramp, sep: str | None) -> None:
    """밤 가시 하나. 빛을 받는 옆면이 한 단계 밝다"""
    (x, y), (u, v) = p, d
    k = min(len(c) - 2, max(0, int((lum + 0.55) * 2.4)))
    tip = (x + u * ln, y + v * ln)
    q, r = (x - v * w, y + u * w), (x + v * w, y - u * w)
    if (q[0] - r[0]) * -0.52 + (q[1] - r[1]) * -0.7 < 0:
        q, r = r, q
    a.poly([q, tip, r], c[k], sep=sep)
    a.line([q, tip], c[k + 1])


def orb(
    a: Big, cx: float, cy: float, rx: float, ry: float, ring: int, n: int, ln: float, w: float,
    coat: tuple[Ramp, Ramp, str] = GOLD, turn: float = 0, keep: Callable[[float, float], bool] | None = None,
    reach: Callable[[float], float] = lambda deg: 1.0,
) -> np.ndarray:
    """가시 돋친 공. ring은 둘레의 가시 수, n은 앞면의 가시 수. keep이 거짓인 자리에는 돋지 않는다.
    reach(각도)는 그쪽 둘레 가시의 길이 배수다"""
    body, c, dark = coat
    # 공이 기울어도 빛은 왼쪽 위에서 온다
    lu, lv = -0.52 * math.cos(a.ang) - 0.7 * math.sin(a.ang), 0.52 * math.sin(a.ang) - 0.7 * math.cos(a.ang)
    for i in range(ring):
        t = turn + math.tau * i / ring
        u, v = math.cos(t), math.sin(t)
        k = reach(math.degrees(math.atan2(-v, u)) % 360) * (1.0 if i % 2 else 0.82)
        thorn(a, (cx + rx * u * 0.93, cy + ry * v * 0.93), (u, v), ln * k + 1, w * 1.1, lu * u + lv * v, c, dark)
    m = a.ell(cx, cy, rx, ry, body, sep=dark, full=True)
    for i in range(n):
        z = (i + 0.6) / n
        r = math.sqrt(1 - z * z)
        t = turn + i * 2.399963
        u, v = math.cos(t), math.sin(t)
        x, y = cx + rx * u * r * 0.94, cy + ry * v * r * 0.94
        if keep and not keep(x, y):
            continue
        thorn(a, (x, y), (u, v), ln * (0.34 + 0.6 * r), w, (lu * u + lv * v) * r + 0.3 * z, c, dark)
    return m


SHAPE = [(0.0, -1.0), (0.12, -0.94), (0.36, -0.87), (0.7, -0.71), (0.94, -0.46), (1.0, -0.24), (0.84, -0.06), (0.42, 0.0)]


def nut(
    a: Big, x: float, y: float, w: float, h: float, clip: np.ndarray | None = None, low: float = 0.27, depth: float = 6, bias: float = 0.04
) -> np.ndarray:
    """알밤. (x, y)는 밑동의 가운데, w는 반폭. 끝이 뾰족하고 밑동은 베이지색이다"""
    # 뾰족한 끝에 남은 털
    for i, s in enumerate((-0.1, 0.1, 0.0)):
        ln = h * (0.1 if i < 2 else 0.14)
        a.limb([(x, y - h * 0.95), (x + s * h * 0.9, y - h - ln)], [max(0.8, h * 0.016), 0.5], PALE[1:4], sep=INK, full=True)
    m = a.shape([(x + u * w, y + v * h) for u, v in SHAPE] + [(x - u * w, y + v * h) for u, v in SHAPE[:0:-1]])
    if clip is not None:
        m &= clip
    a.puff(m, NUT, depth, sep=INK, full=True, bias=bias)
    lx, ly = local(a, x, y)
    edge = -h * (low + 0.05 * np.cos(lx / w * math.pi)) - np.sin(lx * 1.7) * h * 0.008
    base = m & (ly > edge)
    swap(a, base, NUT, PALE)
    paint(a, base & (ly <= edge + 1), LACQ[1])
    return m


def shine(a: Big, m: np.ndarray, pts: Sequence[Pt], r: float) -> None:
    """매끈한 껍질에 맺힌 빛"""
    a.limb(pts, [r * 0.6, r, r * 0.6][: len(pts)], [FOX[3], GLOW], clip=m, bias=0.3)


def arm(a: Big, pts: Sequence[Pt], r: float = 1.6, fist: float = 2.4, far: bool = False) -> None:
    c = LIMB_FAR if far else LIMB
    a.limb(pts, [r] * len(pts), c, sep=INK, full=True)
    a.ell(*pts[-1], fist, fist * 0.94, c, sep=INK, full=True, bias=0.12)


def foot(a: Big, hip: Pt, at: Pt, r: float = 1.7, step: float = 3.4, far: bool = False, c: Ramp | None = None) -> None:
    """짧은 다리와 앞을 보는 발"""
    c = c or (LIMB_FAR if far else LIMB)
    x, y = at
    a.limb([hip, (x, y - 0.6)], [r * 0.85, r * 0.8], c, sep=INK, full=True)
    a.limb([(x + 0.6, y), (x - step, y + 0.2)], [r * 0.9, r], c, sep=INK, full=True)


def sprite(a: Big, x: int, y: int, rows: Sequence[str], lg: dict[str, str]) -> None:
    a.cv.grid(x, y, rows, lg)


def bits(a: Big, pts: Sequence[tuple[int, int]], c: str, d: str) -> None:
    """튀는 부스러기. 외곽선까지 스스로 그린다"""
    for i, (x, y) in enumerate(pts):
        a.cv.grid(x, y, [[".kk.", "kcck", "kcdk", ".kk."], [".kkk.", "kccdk", ".kkk."]][i % 2], {"k": INK, "c": c, "d": d})


def dash(a: Big, pts: Sequence[tuple[float, float, float, float]], c: str = IV[3]) -> None:
    for x0, y0, x1, y1 in pts:
        a.limb([(x0, y0), (x1, y1)], [0.6, 0.6], [c])


def star(a: Big, x: int, y: int) -> None:
    a.cv.grid(x, y, ["..k..", ".kyk.", "kywyk", ".kyk.", "..k.."], {"k": INK, "y": BRASS[3], "w": WHITE})


def spark(a: Big, x: int, y: int) -> None:
    """왕의 칸에 쓰는 큰 별"""
    a.cv.grid(x, y, ["...k...", "..kyk..", ".kkykk.", "kyywyyk", ".kkykk.", "..kyk..", "...k..."], {"k": INK, "y": BRASS[3], "w": WHITE})


# ---------------------------------------------------------------- 밤송이
HUG = {"k": INK, "w": WHITE, "p": ROSE[2], "P": ROSE[1], "m": RED[0], "t": ROSE[1], "b": BLUE[3]}
HUG_FACE = [
    ".kkk...kkk.",
    "kwwkk.kwwkk",
    "kwwkk.kwwkk",
    "kkkwk.kkkwk",
    ".kkk...kkk.",
    "pp.......pp",
    "PP.k.k.k.PP",
    "....k.k....",
]
HUG_BLINK = [
    "...........",
    "...........",
    "k...k.k...k",
    ".kkk...kkk.",
    "...........",
    "pp.......pp",
    "PP.k...k.PP",
    "....kkk....",
]
HUG_GRIT = [
    "k.........k",
    ".kk.....kk.",
    ".kwkk.kkwk.",
    ".kwkk.kkwk.",
    "..kk...kk..",
    "PPkkkkkkkPP",
    "PPkwkwkwkPP",
    "..kkkkkkk..",
]
HUG_JOY = [
    ".kkk...kkk.",
    "k...k.k...k",
    "...........",
    "PP.......PP",
    "PPkkkkkkkPP",
    "..kmmmmmk..",
    "..kmtttmk..",
    "...kkkkk...",
]
HUG_HURT = [
    "k..k...k..k",
    ".kk.....kk.",
    "k..k...k..k",
    "bb.......bb",
    "bP..kkk..Pb",
    "b..kmmmk..b",
    "...kmtmk...",
    "...k.k.k...",
]


def cotton(a: Big, x: float, y: float) -> None:
    """찔리지 말라고 가시 끝에 꽂은 솜"""
    a.ell(x, y, 2.9, 2.8, [IV[1], IV[2], IV[3], WHITE], sep=INK, full=True, bias=0.1)


def burr(f: int) -> Big:
    a = Big(48, 48)
    cx, cy, r, ln = 25.0, 27.6, 10.6, 5.8
    if f in (0, 1):
        cy += f
        ry = r - f * 0.5
        arm(a, [(34, 31 + f), (40, 31 + f), (42.6, 26 + f)], 1.4, 2.3, True)
        foot(a, (21, 39), (20, 43.4))
        foot(a, (29, 39), (30, 43.4))
        orb(a, cx, cy, r, ry, 14, 20, ln, 2.1, GREEN, 0.1)
        for t in (62, 118, 8):
            cotton(a, *polar((cx, cy), t, r + ln - 0.4))
        a.ell(cx - 2, cy + 2, 8.4, 7.2, [PAPER[1], PAPER[2], PAPER[3], GLOW], sep=INK, full=True, bias=0.1)
        face(a, cx - 3, cy + 2.4, HUG_BLINK if f else HUG_FACE, HUG)
        arm(a, [(15, 34 + f), (9, 34 + f), (5.6, 29 + f)], 1.4, 2.3)
    elif f == 2:
        # 가시를 곤두세우느라 솜이 톡톡 빠진다
        cy = 29.4
        foot(a, (20, 40), (18, 43.4))
        foot(a, (31, 40), (32, 43.4))
        orb(a, cx, cy, 11, 9.6, 15, 22, 9, 2.1, GREEN, 0.05)
        a.ell(cx - 2, cy + 1.6, 8.4, 6.8, [PAPER[1], PAPER[2], PAPER[3], GLOW], sep=INK, full=True, bias=0.1)
        face(a, cx - 3, cy + 1.8, HUG_GRIT, HUG)
        arm(a, [(15, 35), (12, 38), (16, 39.4)], 1.4, 2.2)
        arm(a, [(35, 35), (38, 38), (34, 39.4)], 1.4, 2.2)
    elif f == 3:
        # 두 팔을 활짝 벌리고 뛰어든다
        cx, cy = 26, 25
        arm(a, [(32, 18), (36, 10), (34, 5)], 1.5, 2.5, True)
        foot(a, (30, 34), (38, 38), step=-3)
        foot(a, (24, 35), (25, 43.4))
        orb(a, cx, cy, r, r, 14, 20, ln, 2.1, GREEN, 0.3)
        cotton(a, *polar((cx, cy), 20, r + ln + 0.4))
        a.ell(cx - 4, cy + 1, 8.4, 7.4, [PAPER[1], PAPER[2], PAPER[3], GLOW], sep=INK, full=True, bias=0.1)
        face(a, cx - 5, cy + 1.4, HUG_JOY, HUG)
        arm(a, [(17, 18), (9, 15), (4, 9)], 1.5, 2.5)
        arm(a, [(18, 33), (11, 36), (4, 35)], 1.5, 2.5)
    else:
        # 가시가 뭉텅 빠져 민둥해진 자리를 감싸고 운다
        cx, cy = 26, 30
        foot(a, (20, 40), (14, 41))
        foot(a, (31, 40), (34, 43.4))
        orb(a, cx, cy, r, 10.4, 14, 20, ln, 2.1, GREEN, 0.2, reach=lambda d: 0.05 if 40 < d < 130 else 1.0,
            keep=lambda x, y: y > cy - 5)
        a.ell(cx - 2, cy + 2, 8.4, 7, [PAPER[1], PAPER[2], PAPER[3], GLOW], sep=INK, full=True, bias=0.1)
        face(a, cx - 3, cy + 2, HUG_HURT, HUG)
        arm(a, [(16, 30), (12, 22), (19, 19)], 1.4, 2.3)
        arm(a, [(36, 30), (39, 22), (32, 18.6)], 1.4, 2.3)
    a = finish(a, FOOT)
    if f == 2:
        for x, y in ((4, 18), (40, 15), (21, 2)):
            sprite(a, x, y, [".kkk.", "kwwwk", "kwwik", ".kkk."], {"k": INK, "w": WHITE, "i": IV[2]})
    elif f == 3:
        for x, y in ((7, 22), (15, 3)):
            sprite(a, x, y, [".k.k.", "krkrk", "krrrk", ".krk.", "..k.."], {"k": INK, "r": RED[3]})
    elif f == 4:
        for q in ([(8, 8), (11, 13)], [(20, 6), (20, 11)], [(33, 6), (30, 11)], [(43, 11), (39, 14)]):
            a.limb(q, [1.5, 1.5], [INK])
            a.limb(q, [0.6, 0.6], [LEAF[4], BRASS[3]])
    return a


# ---------------------------------------------------------------- 밤바구미
HUSK = [DIRT[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3]]  # 살빛으로 보이지 않게 누런 벌레 껍질로
HUSK_FAR = [DIRT[0], BRASS[0], BRASS[1]]
BIT = [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
VEST = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
LINEN = [IV[1], IV[2], IV[3], WHITE]
WOODY = {"k": INK, "w": WHITE, "h": HAIR[1], "p": ROSE[1]}
WOOD_FACE = ["kkkk..kkkkk", ".kkkk.kkkk.", "kwwwk.kwwwk", "kwkkk.kwkkk", ".kwwk.kwwk.", "..kk...kk.."]
WOOD_BLINK = ["kkkk..kkkkk", "...........", "...........", "k...k.k...k", ".kkk...kkk.", "..........."]
WOOD_AIM = ["kkk.....kkk", ".kkkk.kkkkk", "......kwwwk", "kkkkk.kwkkk", ".......kkk.", "..........."]
WOOD_HURT = ["kk.......kk", ".kkk...kkk.", "...kk.kk...", ".kkk...kkk.", "kk.......kk", "..........."]


def auger(a: Big, pts: Sequence[Pt], phase: float = 0, r: float = 2.7) -> None:
    """나사송곳 코. 골이 비스듬히 감기고 끝은 뾰족하다"""
    n = len(pts)
    rr = [r, *np.linspace(r, r * 0.62, n - 2).tolist(), 0.5]
    m = a.limb(pts, rr, BIT, sep=INK, full=True, bias=0.05)
    s = spline([(*a.at(*p), q) for p, q in zip(pts, rr)])
    seg = np.hypot(*np.diff(s[:, :2], axis=0).T)
    d = np.concatenate([[0], np.cumsum(seg)])
    dx, dy = a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]
    j = np.hypot(dx, dy).argmin(-1)
    j1 = np.minimum(j + 1, len(s) - 1)
    tx, ty = s[j1, 0] - s[j1 - 1, 0], s[j1, 1] - s[j1 - 1, 1]
    ln = np.hypot(tx, ty) + 1e-6
    side = ((a.xx - s[j, 0]) * -ty + (a.yy - s[j, 1]) * tx) / ln
    k = (d[j] + side * 0.7 + phase * 4) % 4
    paint(a, m & (k < 1.1), BIT[0])


def kerchief(a: Big, x: float, y: float, rot: float = 0) -> None:
    """이마에 질끈 동여맨 무명 수건. 정수리는 드러난다. (x, y)는 이마 가운데"""
    a.pose(rot, (x, y))
    for q in ([(x + 7, y - 2), (x + 12, y - 5)], [(x + 7, y - 1), (x + 12.4, y + 2)]):
        a.limb(q, [1.2, 1.7], LINEN[:3], sep=INK, full=True)
    m = a.limb([(x - 7.4, y), (x, y - 1.8), (x + 7, y - 1)], [1.9, 2.1, 1.7], LINEN, sep=INK, full=True, bias=0.1)
    # 수건의 쪽빛 줄
    for u in (-5, 3):
        a.line([(x + u, y - 4.4), (x + u + 0.8, y + 2)], BLUE[3], m)
    a.pose()


def feeler(a: Big, pts: Sequence[Pt]) -> None:
    """콧등에서 꺾여 올라간 더듬이. 끝이 곤봉처럼 뭉툭하다"""
    a.limb(pts, [0.8] * len(pts), HUSK[:3], sep=INK, full=True)
    a.ell(*pts[-1], 1.7, 1.5, HUSK[1:4], sep=INK, full=True, bias=0.2)


def square(a: Big, x: float, y: float, rot: float) -> None:
    """허리춤에 꽂은 곱자. (x, y)는 꺾인 곳"""
    a.pose(rot, (0, 0), (x, y))
    a.poly([(-1, -1), (6, -1), (6, 1), (1, 1), (1, 16), (-1, 16)], LACQ[4], sep=INK, full=True)
    a.line([(-1, -1), (6, -1)], RED[3])
    a.line([(-1, -1), (-1, 16)], RED[3])
    a.px([(1, 4), (1, 7), (1, 10), (4, 1)], LACQ[1])
    a.pose()


def inkpot(a: Big, x: int, y: int) -> None:
    """먹통. 줄을 감은 바퀴와 먹물 담은 칸"""
    sprite(a, x, y, ["kkkkkkkk.", "kLLLkkkk.", "kLykLlllk", "kLyyklllk", "kLLLklddk", ".kkkkkkk."], {"k": INK, "L": LACQ[4], "l": LACQ[3], "d": LACQ[2], "y": BRASS[3]})


def carapace(a: Big, x: float, y: float, rx: float, ry: float, rot: float) -> None:
    """굽은 등의 딱지. 톱밥 같은 점이 박혔다"""
    m = a.ell(x, y, rx, ry, [LACQ[0], LACQ[1], LACQ[2], LACQ[3]], rot=rot, sep=INK, full=True, bias=0.06)
    a.pose(rot, (0, 0), (x, y))
    a.line([(-rx * 0.9, -ry * 0.1), (0, -ry * 0.24), (rx * 0.9, -ry * 0.1)], LACQ[0], m)
    a.pose()
    for i, j in ((-0.3, -0.55), (0.2, -0.4), (0.45, 0.1), (0.1, 0.45), (-0.05, 0.05)):
        a.stamp(x + rx * i, y + ry * j, [(0, 0), (1, 0)], PAPER[1])


def carpenter_head(a: Big, x: float, y: float, rows: Sequence[str], feel: Sequence[Sequence[Pt]], rot: float = 0, dy: float = 1) -> None:
    for q in feel:
        feeler(a, [(x + u, y + v) for u, v in q])
    a.ell(x, y - 1, 7.6, 8, HUSK, sep=INK, full=True, bias=0.16)
    face(a, x - 1.6, y + dy, rows, WOODY)
    kerchief(a, x + 0.6, y - 3.2, rot)


def smock(a: Big, pts: Sequence[Pt], r: Sequence[float]) -> None:
    """등거리와 허리띠"""
    m = a.limb(pts, r, VEST, sep=INK, full=True)
    _, t = along(a, pts, r)
    paint(a, m & (t > 0.66) & (t < 0.8), LACQ[0])
    a.limb([pts[-1], (pts[-1][0], pts[-1][1] + 0.6)], [r[-1] * 0.95] * 2, [IV[0], IV[1], IV[2], IV[3]], clip=m & (t >= 0.8))


def grip(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    c = HUSK_FAR if far else HUSK[:4]
    a.limb(pts, [1.6] * len(pts), c, sep=INK, full=True)
    a.ell(*pts[-1], 2.2, 2.1, c, sep=INK, full=True, bias=0.12)


def nutweevil(f: int) -> Big:
    a = Big(48, 48)
    shoe = [HAIR[0], HAIR[1], HAIR[2]]
    if f in (0, 1):
        b = f + 2
        square(a, 40, 6 + b, 6)
        carapace(a, 34.4, 23 + b, 7.6, 11, -18)
        foot(a, (25, 38), (23.4, 43.4), 1.8, 3.4, c=shoe)
        smock(a, [(27, 18 + b), (30, 26 + b * 0.7), (28.6, 35)], [5, 6.6, 6])
        foot(a, (31, 38), (32.4, 43.4), 1.8, 3.4, c=shoe)
        grip(a, [(23, 22 + b), (17, 28 + b), (11, 25.6 + b)], True)
        auger(a, [(19, 14 + b), (13, 16 + b), (8, 22 + b), (5.4, 30 + b), (4.6, 38 + b)])
        carpenter_head(a, 24, 11.6 + b, WOOD_BLINK if f else WOOD_FACE, [[(-5, 1), (-11, -2), (-13 + f, -7.4)]])
        inkpot(a, 22, 32)
        grip(a, [(32, 23 + b), (37.4, 28 + b), (32.6, 32 + b)])
    elif f == 2:
        # 코를 크랭크처럼 붙잡고 돌돌 돌린다
        square(a, 39.4, 11, 6)
        carapace(a, 36, 27, 7.4, 10, -14)
        foot(a, (28, 39), (24, 43.4), 1.8, 3.4, c=shoe)
        smock(a, [(30, 23), (32, 30), (31, 36)], [5, 6.8, 6])
        foot(a, (34, 39), (36, 43.4), 1.8, 3.4, c=shoe)
        auger(a, [(22, 21), (16, 22), (10, 22.4), (3, 22.6)], 0.5)
        carpenter_head(a, 27, 17.4, WOOD_AIM, [[(-5, 1), (-10, -3), (-9, -9)]], 4)
        inkpot(a, 25, 33)
        grip(a, [(28, 29), (20, 30), (15.6, 24)])
    elif f == 3:
        square(a, 40, 12, 36)
        carapace(a, 36, 24, 6.8, 10, -52)
        foot(a, (36, 33), (40, 39), 1.8, -3, c=shoe)
        smock(a, [(26, 25), (32, 28), (36, 32)], [5, 6.6, 5.6])
        foot(a, (32, 35), (31, 43.4), 1.8, 3.4, c=shoe)
        inkpot(a, 32, 30)
        grip(a, [(27, 30), (22, 36), (16, 35)], True)
        auger(a, [(17, 25.6), (12, 26), (6, 26.6), (1, 27)], 0.25, 3)
        carpenter_head(a, 21, 23, WOOD_AIM, [[(-3, -3), (-6, -9), (-1, -13)]], -6)
        grip(a, [(33, 25), (37, 19), (42.6, 21)])
    else:
        # 코가 용수철처럼 말리고 연장이 쏟아진다
        carapace(a, 36, 27, 7.4, 10.4, 14)
        foot(a, (28, 38), (21, 41), 1.8, 3.4, c=shoe)
        smock(a, [(32, 20), (32, 28), (31, 36)], [5, 6.6, 6])
        foot(a, (34, 39), (36, 43.4), 1.8, 3.4, c=shoe)
        grip(a, [(28, 24), (21, 27), (18, 33)], True)
        q = [(23, 16), (16, 18), (10, 15), (12, 9.6), (17, 12), (14.6, 19), (8, 22), (4, 19)]
        auger(a, q, 0, 2.2)
        carpenter_head(a, 28, 14, WOOD_HURT, [[(-2, -4), (-4, -10), (0, -11)]], 14, 2.4)
        grip(a, [(37, 24), (42, 20), (43, 13)])
    a = finish(a, FOOT)
    if f == 2:
        for q in ([(6, 14), (3.4, 18)], [(12, 14), (9, 17)], [(4, 27), (7, 31)], [(10, 28), (12, 32)]):
            dash(a, [(*q[0], *q[1])])
    elif f == 3:
        bits(a, [(2, 17), (8, 14), (3, 34), (10, 38)], DIRT[5], DIRT[3])
    elif f == 4:
        inkpot(a, 5, 36)
        star(a, 18, 2)
    return a


# ---------------------------------------------------------------- 어치
PLUME = [P["rock"][2], P["rock"][3], P["rock"][4], P["rock"][5]]
CREAM = [PAPER[1], PAPER[2], PAPER[3], IV[3]]
RUST = [LACQ[2], FOX[0], FOX[1], FOX[2]]
DUSK = [P["night"][0], P["night"][1], P["night"][2], P["night"][3]]
BEAK = [STEEL[0], STEEL[1], STEEL[2]]
JAY = {"k": INK, "w": WHITE, "s": P["water"][4], "p": ROSE[1], "m": RED[0], "t": ROSE[2], "c": IV[3]}
JAY_FACE = [
    "kk....kkkk",
    "..k..k....",
    "kkkk.kkkkk",
    "kwkk.kwwkk",
    "kwkk.kwwkk",
    ".kk...kkk.",
]
JAY_WINK = [
    "kk....kkkk",
    "..k..k....",
    "kkkk......",
    "kwkk.kkkkk",
    "kwkk.....k",
    ".kk.......",
]
JAY_GIGGLE = [
    "..........",
    ".kk....kk.",
    "kkkk..kkkk",
    "k..k..k..k",
    "........pp",
    "..........",
]
JAY_SLASH = [
    "k.......kk",
    "kkk...kkk.",
    ".kkk.kkkkk",
    "kwkk.kwwkk",
    ".kk...kkk.",
    "..........",
]
JAY_HURT = [
    ".kkk..kkk.",
    "kwwwkkwwwk",
    "kkwwkkwwkk",
    "kwwwkkwwwk",
    ".kkk..kkk.",
]


def crest(a: Big, x: float, y: float, up: float = 0) -> None:
    """빗어 넘긴 머리깃. up이 크면 곤두선다"""
    for i, (dx, dy) in enumerate(((13, 2), (12, -2), (9, -4.8))):
        t = (x + dx - up * (0.5 + i * 0.3), y + dy - up * 0.8)
        a.limb([(x, y + 2), ((x + t[0]) / 2 + 1, (y + t[1]) / 2 - 1.6), t], [3, 2.2, 0.5], [INK, *RUST[1:]] if i % 2 else RUST, sep=INK, full=True)


def jay_head(a: Big, x: float, y: float, rows: Sequence[str], gape: float = 0, up: float = 0) -> None:
    crest(a, x + 2, y - 4, up)
    if gape:
        a.limb([(x - 5, y + 3), (x - 9, y + 4 + gape * 0.6), (x - 12, y + 3 + gape)], [2.4, 1.6, 0.5], BEAK, sep=INK, full=True)
    m = a.ell(x, y, 7, 6.8, RUST, sep=INK, full=True, bias=0.1)
    a.ell(x - 3, y + 5, 7, 5, [IV[1], IV[2], IV[3], WHITE], clip=m, bias=0.2)
    a.limb([(x - 5, y + 2.4), (x - 8, y + 2.6), (x - 13, y + 4 - gape * 0.5)], [2.7, 2.2, 0.5], BEAK, sep=INK, full=True)
    # 부리 밑에서 뺨으로 흐르는 검은 수염 무늬
    a.limb([(x - 4, y + 3.6), (x + 0.4, y + 5.6)], [1.3, 1.1], [DUSK[0], DUSK[1]], clip=m)
    face(a, x - 0.8, y - 0.4, rows, JAY)


def jay_leg(a: Big, hip: Pt, at: Pt, far: bool = False, up: bool = False) -> None:
    c = [LACQ[1], LACQ[2]] if far else [LACQ[2], LACQ[3]]
    x, y = at
    a.limb([hip, at], [1.4, 0.9], c, sep=INK, full=True)
    for dx, dy in (((-3.4, -2), (-1, -3.4), (2, -2)) if up else ((-4, 0), (0, 0), (2.4, 0))):
        a.limb([at, (x + dx, y + dy)], [0.8, 0.7], c, sep=INK, full=True)


def quills(a: Big, root: Pt, tips: Sequence[Pt], w: float = 2.1) -> None:
    """검고 끝이 흰 긴 깃"""
    for i, t in enumerate(tips):
        p = [root, ((root[0] + t[0]) / 2, (root[1] + t[1]) / 2 - 0.6), t]
        a.limb(p, [w, w, w * 0.6], DUSK[1:] if i % 2 else DUSK, sep=INK, full=True, tip=([IV[1], IV[2], IV[3], WHITE], 0.86))


def akimbo(a: Big, sx: float, sy: float, b: float = 0) -> None:
    """허리에 얹은 날개. 팔꿈치가 뒤로 튀어나오고 깃 끝이 꼬리 위로 늘어진다"""
    pts = [(sx - 2.6, sy), (sx + 1, sy - 3), (sx + 7, sy + 1 + b), (sx + 10, sy + 6 + b), (sx + 9.6, sy + 13), (sx + 6.6, sy + 20), (sx + 4.4, sy + 15), (sx + 1, sy + 10), (sx - 2, sy + 5)]
    m = a.puff(a.shape(pts, n=8), DUSK, 5, sep=INK, full=True, bias=0.05)
    d = np.hypot(a.xx - sx + 2, a.yy - sy + 3)
    a.ell(sx + 1, sy, 6.4, 5.4, PLUME, clip=m, bias=0.15)
    # 검은 줄이 진 푸른 깃
    blue = m & (d > 9) & (d < 14.4)
    paint(a, blue, BLUE[3])
    paint(a, blue & (d < 10.4), BLUE[4])
    t = np.degrees(np.arctan2(a.yy - sy + 3, a.xx - sx + 2))
    paint(a, blue & (np.floor(t / 7) % 2 == 0), BLUE[1])
    paint(a, m & (d > 14.4) & (d < 16), WHITE)
    for q in ([(sx + 7, sy + 13), (sx + 6.4, sy + 19)], [(sx + 4.6, sy + 12), (sx + 5.4, sy + 17)]):
        a.line(q, DUSK[3], m & (d > 16))


def jay_body(a: Big, pts: Sequence[Pt], r: Sequence[float]) -> None:
    a.limb(pts, r, PLUME, sep=INK, full=True, bias=0.06)
    (x0, y0), (x1, y1) = pts[0], pts[1]
    m = along(a, pts, r)[0]
    a.limb([(x0 - 2, y0), (x1 - 3, y1 + 1), (pts[-1][0] - 2, pts[-1][1] + 2)], [3.4, 4.6, 3.4], CREAM, clip=m, bias=0.1)
    # 가슴의 깃 결
    for i, j in ((-3, 0), (0, 2), (-4, 4), (-1, 6)):
        a.stamp(x1 + i, y1 + j - 2, [(0, 0), (1, 1), (2, 0)], PAPER[1])


def mirror(a: Big, x: float, y: float, cord: Sequence[Pt], crack: bool = False) -> None:
    """목에 건 손거울"""
    a.limb(cord, [0.7] * len(cord), RED[1:3])
    a.limb([(x, y + 3), (x, y + 6)], [0.9, 1.1], LACQ[2:], sep=INK, full=True)
    a.ell(x, y, 3.6, 3.6, BRASS[1:], sep=INK, full=True)
    a.ell(x, y, 2.4, 2.4, [WATER[3], WATER[4]], bias=0.2)
    a.stamp(x, y, [(-1, 0), (0, -1)], WHITE)
    if crack:
        a.stamp(x, y, [(-2, -2), (-1, -1), (0, 0), (1, 0), (0, 1), (-1, 2), (2, -1)], INK)


def stick(a: Big, hand: Pt, tip: Pt) -> None:
    """접은 부채"""
    m = a.limb([hand, tip], [1.3, 2.1], [PAPER[0], PAPER[2], PAPER[3]], sep=INK, full=True)
    _, t = along(a, [hand, tip], [1.3, 2.1])
    paint(a, m & (t < 0.3), LACQ[2])
    a.line([(hand[0] * 0.6 + tip[0] * 0.4, hand[1] * 0.6 + tip[1] * 0.4), tip], RED[2], m)


def openfan(a: Big, x: float, y: float, deg: float, r: float = 13, spread: float = 62) -> None:
    """펼친 부채. (x, y)는 사북"""
    n = 7
    p = [polar((x, y), deg - spread + 2 * spread * i / (n - 1), r) for i in range(n)]
    m = a.poly([(x, y), *p], PAPER[3], sep=INK, full=True)
    d = np.hypot(a.xx - x, a.yy - y)
    paint(a, m & (d > r * 0.72), RED[2])
    paint(a, m & (d > r * 0.72) & (d < r * 0.8), RED[1])
    for q in p[1:-1]:
        a.line([(x, y), q], PAPER[0], m & (d <= r * 0.72))
        a.line([(x, y), q], RED[1], m & (d > r * 0.72))
    a.line([(x, y), p[0]], LACQ[1])
    a.line([(x, y), p[-1]], LACQ[1])


def wingarm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """팔처럼 쓰는 앞날개. 끝깃 셋이 손가락이다"""
    c = PLUME[:3] if far else PLUME
    a.limb(pts, [2.4, 2.4, 2][: len(pts)], c, sep=INK, full=True)
    x, y = pts[-1]
    a.ell(x, y, 2.4, 2.4, [BLUE[1], BLUE[2], BLUE[3]] if far else [BLUE[2], BLUE[3], BLUE[4]], sep=INK, full=True)


def jay(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        quills(a, (31, 30 + b), [(41, 39 + b * 0.6), (38, 41 + b * 0.6)], 2.2)
        jay_leg(a, (27, 34), (28.6, 44), True)
        jay_leg(a, (22, 35), (20, 44))
        jay_body(a, [(24, 20 + b), (24, 26 + b), (26.4, 31 + b * 0.4)], [5, 7, 5.4])
        jay_head(a, 21, 13 + b, JAY_WINK if b else JAY_FACE, 0, b)
        mirror(a, 20.4, 29.4 + b, [(17, 21 + b), (20, 25 + b), (26, 20 + b)])
        akimbo(a, 29, 20 + b, b * 0.6)
        stick(a, (9.6, 27 + b), (5 - b, 13 + b))
        wingarm(a, [(17.4, 24 + b), (13, 28 + b), (9.6, 26 + b)])
    elif f == 2:
        # 부채로 부리를 가리고 킥킥거린다
        quills(a, (34, 33), [(43, 41), (40, 43)], 2.2)
        jay_leg(a, (30, 37), (32, 44), True)
        jay_leg(a, (25, 38), (22, 44))
        jay_body(a, [(27, 24), (27, 30), (29.4, 34.6)], [5, 7, 5.4])
        jay_head(a, 24, 17, JAY_GIGGLE, 0, 3)
        mirror(a, 26, 34, [(21, 25), (25, 30), (29, 24)])
        akimbo(a, 32, 24)
        openfan(a, 13.6, 35.4, 86, 15, 58)
        wingarm(a, [(21, 30), (18, 36), (13.6, 35.4)])
    elif f == 3:
        # 접은 부채를 칼처럼 내지른다
        quills(a, (37, 27), [(44.6, 31), (44.6, 27)], 2.2)
        jay_leg(a, (34, 32), (43, 37), True, True)
        jay_leg(a, (29, 33), (28, 44))
        jay_body(a, [(24, 24), (29, 26), (35, 28)], [5, 6.8, 5])
        # 뒤로 치켜든 날개
        m = a.puff(a.shape([(28, 24), (29, 16), (34, 8), (43, 3), (45, 8), (44, 15), (39, 22), (33, 27)], n=8), DUSK, 5, sep=INK, full=True, bias=0.05)
        d = np.hypot(a.xx - 29, a.yy - 25)
        a.ell(31, 23, 6, 6, PLUME, clip=m, bias=0.15)
        paint(a, m & (d > 8) & (d < 13), BLUE[3])
        paint(a, m & (d > 8) & (d < 13) & (np.floor(np.degrees(np.arctan2(a.yy - 25, a.xx - 29)) / 8) % 2 == 0), BLUE[1])
        paint(a, m & (d > 13) & (d < 14.6), WHITE)
        for q in ([(36, 15), (42, 6)], [(38, 17), (44, 10)]):
            a.line(q, DUSK[3], m & (d > 14.6))
        jay_head(a, 20, 17.6, JAY_SLASH, 5, 0)
        mirror(a, 28, 34, [(20, 25), (26, 30)])
        stick(a, (13, 29.6), (3.4, 32))
        wingarm(a, [(23, 27), (18, 30), (12.6, 29.6)])
    else:
        # 거울이 깨지고 혀를 빼문다
        quills(a, (32, 34), [(42, 41), (39, 43)], 2.2)
        jay_leg(a, (30, 37), (33, 44), True)
        jay_leg(a, (24, 37), (16, 40), False, True)
        jay_body(a, [(28, 22), (27, 29), (28.4, 33.6)], [5, 7, 5.4])
        m = a.puff(a.shape([(31, 24), (36, 20), (43, 13), (46, 17), (45.6, 25), (40, 30), (34, 30)], n=8), DUSK, 5, sep=INK, full=True, bias=0.05)
        d = np.hypot(a.xx - 31, a.yy - 26)
        a.ell(33, 25, 4, 4.4, PLUME, clip=m, bias=0.15)
        paint(a, m & (d > 6) & (d < 9.6), BLUE[3])
        paint(a, m & (d > 6) & (d < 9.6) & (np.floor(np.degrees(np.arctan2(a.yy - 26, a.xx - 31)) / 13) % 2 == 0), BLUE[1])
        paint(a, m & (d > 9.6) & (d < 11), WHITE)
        jay_head(a, 27, 14.8, JAY_HURT, 6, 1.4)
        a.limb([(19, 18), (16.4, 22)], [1.2, 1.3], [ROSE[1], ROSE[2]], sep=INK, full=True)
        mirror(a, 24, 30, [(23, 22), (25, 26), (31, 22)], True)
        wingarm(a, [(22, 26), (15, 28), (9.6, 25)])
    a = finish(a, FOOT)
    if f == 3:
        dash(a, [(3, 23, 8, 22), (2, 26, 7, 25.4), (6, 37, 11, 36)])
    elif f == 4:
        lg = {"k": INK, "b": BLUE[3], "B": BLUE[4], "d": BLUE[1], "p": PAPER[3], "r": RED[2]}
        sprite(a, 3, 9, ["..kkk", ".kBbk", "kBdk.", "kbk..", ".k..."], lg)
        sprite(a, 42, 4, ["kkk..", "kBbk.", ".kdbk", "..kk."], lg)
        sprite(a, 3, 32, ["kkk....", "krpkk..", ".kkppk.", "...kkkk"], lg)
    return a


# ---------------------------------------------------------------- 새끼 멧돼지
BOAR = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
BOAR_FAR = [HAIR[0], DIRT[0], DIRT[1]]
HOOF = [HAIR[0], HAIR[1]]
BOWL = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
PIG = {"k": INK, "w": WHITE, "p": ROSE[1], "m": RED[0], "t": ROSE[2]}
PIG_FACE = ["kk......kk", ".kkk..kkk.", "kwwk..kwwk", "kwkk..kwkk", ".kk....kk."]
PIG_BLINK = ["kk......kk", ".kkk..kkk.", "..........", "kkkk..kkkk", ".........."]
PIG_MAD = ["kk......kk", "kkkk..kkkk", "kwkk..kkwk", "kwwk..kwwk", ".kk....kk."]
PIG_HURT = [".kkk..kkk.", "kwwwkkwwwk", "kkwwkkwwkk", "kwwwkkwwwk", ".kkk..kkk."]


def trotter(a: Big, hip: Pt, at: Pt, far: bool = False) -> None:
    c = BOAR_FAR if far else BOAR
    a.limb([hip, at], [2.8, 1.9], c, sep=INK, full=True)
    x, y = at
    a.limb([(x - 1, y), (x + 0.8, y)], [1.4, 1.4], HOOF, sep=INK, full=True)


def piggy_body(a: Big, pts: Sequence[Pt], r: Sequence[float]) -> None:
    """등을 따라 흐르는 크림색 줄무늬"""
    m = a.limb(pts, r, BOAR, sep=INK, full=True, bias=0.04)
    s = spline([(*p, q) for p, q in zip(pts, r)])
    for k in (-0.62, -0.18, 0.26):
        line = []
        for i in range(4, len(s) - 4, 3):
            (x0, y0), (x1, y1) = s[i - 1, :2], s[i + 1, :2]
            ln = math.hypot(x1 - x0, y1 - y0) or 1
            line.append((s[i, 0] - (y1 - y0) / ln * s[i, 2] * k, s[i, 1] + (x1 - x0) / ln * s[i, 2] * k))
        keep = np.floor(a.xx + a.yy * 0.4 + k * 10) % 9 > 1.5
        a.line(line, PAPER[3] if k < 0.2 else DIRT[5], m & keep)


def curl(a: Big, x: float, y: float, k: float = 1) -> None:
    a.limb([(x, y), (x + 3.4, y - 2), (x + 3, y - 5.4 * k), (x + 0.6, y - 4 * k), (x + 3, y - 1)], [1, 0.9, 0.9, 0.8, 0.6], BOAR[1:], sep=INK, full=True)


def tub(a: Big, x: float, y: float, rot: float = 0) -> None:
    """투구처럼 엎어 쓴 함지박. (x, y)는 아래 테두리의 가운데"""
    a.pose(rot, (0, 0), (x, y))
    a.poly([(-4.4, -7), (-4.4, -9.6), (4.4, -9.6), (4.4, -7)], LACQ[3], sep=INK, full=True)
    a.line([(-4.4, -9.6), (4.4, -9.6)], FOX[2])
    m = a.puff(a.shape([(-10, 0), (-9.8, -3.4), (-7.6, -6.6), (-4.4, -8), (4.4, -8), (7.6, -6.6), (9.8, -3.4), (10, 0)], False), BOWL, 6, sep=INK, full=True, bias=0.16)
    # 끌로 파낸 자국
    for u, v in ((-6.6, -3.4), (-4, -5.6), (-1.6, -3.4), (1.4, -5.6), (3.4, -3.4)):
        a.line([(u, v), (u + 1.6, v)], LACQ[1], m)
    a.line([(-9.6, 0), (9.6, 0)], FOX[2], m)
    a.line([(-9.6, -1), (9.6, -1)], LACQ[1], m)
    a.pose()


def pig_ear(a: Big, x: float, y: float, tx: float, ty: float) -> None:
    a.limb([(x, y), ((x + tx) / 2 + 0.6, (y + ty) / 2 + 0.6), (tx, ty)], [2.4, 2.2, 0.6], BOAR[1:], sep=INK, full=True)


def muzzle(a: Big, x: float, y: float, gape: float = 0) -> None:
    """앞으로 뭉툭한 코와 작은 엄니 하나"""
    if gape:
        a.ell(x + 3, y + 4, 4, gape, [RED[0]], sep=INK, full=True)
        a.ell(x + 3, y + 4 + gape * 0.5, 2.4, gape * 0.4, [ROSE[1]])
    a.limb([(x + 4, y), (x, y)], [4, 3.8], [DIRT[1], DIRT[2], DIRT[3], DIRT[4]], sep=INK, full=True)
    a.ell(x - 2, y, 2.6, 3.8, [ROSE[0], ROSE[1], ROSE[2]], sep=INK, full=True, bias=0.2)
    a.stamp(x - 2, y, [(-1, -1), (-1, 0), (1, -1), (1, 0)], RED[0])
    a.limb([(x + 3.4, y + 2.6), (x + 2.6, y - 0.4)], [0.9, 0.5], [IV[3], WHITE], sep=INK, full=True)


def strap(a: Big, pts: Sequence[Pt]) -> None:
    """함지박을 턱에 묶은 새끼줄"""
    a.limb(pts, [0.7] * len(pts), [PAPER[0], PAPER[1]], sep=DIRT[0])


def piglet(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        curl(a, 41, 32 + b)
        trotter(a, (24, 38), (22, 42.6), True)
        trotter(a, (36, 37), (35.4, 42.6), True)
        piggy_body(a, [(20, 32 + b), (29, 32 + b * 0.6), (37, 34)], [7, 8.4, 6.6])
        trotter(a, (20, 39), (17, 42.6))
        trotter(a, (38, 38), (40, 42.6))
        a.ell(16, 31 + b, 8.8, 8.4, BOAR[1:], sep=INK, full=True, bias=0)
        muzzle(a, 8.4, 36 + b)
        face(a, 14.8, 30.4 + b, PIG_BLINK if b else PIG_FACE, PIG)
        pig_ear(a, 23, 27 + b, 30, 24 + b * 2)
        strap(a, [(24, 26 + b), (22.6, 33 + b), (18, 38 + b)])
        tub(a, 17, 24.4 + b, 7)
    elif f == 2:
        # 앞발로 땅을 긁고 콧김을 뿜는다
        curl(a, 41.4, 25, 1.1)
        trotter(a, (27, 38), (26, 42.6), True)
        trotter(a, (38, 34), (37, 42.6), True)
        piggy_body(a, [(22, 35), (31, 31), (39, 30)], [7, 8.4, 6.6])
        trotter(a, (40, 35), (42, 42.6))
        trotter(a, (22, 40), (28, 41.6))
        a.ell(18, 34, 8.8, 8.2, BOAR[1:], sep=INK, full=True, bias=0)
        muzzle(a, 10.4, 38.6)
        face(a, 16.6, 33.4, PIG_MAD, PIG)
        pig_ear(a, 25, 30, 32, 25)
        strap(a, [(26, 28), (25, 35), (20.4, 40.6)])
        tub(a, 18, 27.4, -3)
    elif f == 3:
        # 함지박을 앞세워 온몸으로 들이받는다
        curl(a, 42, 21, 1.2)
        trotter(a, (31, 32), (24, 39), True)
        trotter(a, (39, 28), (43.4, 35), True)
        piggy_body(a, [(19, 29), (29, 26), (38, 25)], [7, 8.2, 6.4])
        trotter(a, (25, 33), (17, 41))
        trotter(a, (37, 30), (41.6, 39))
        a.ell(16, 28.6, 8.6, 8.2, BOAR[1:], sep=INK, full=True, bias=0)
        muzzle(a, 10.4, 35.4, 3)
        face(a, 16.6, 29.6, PIG_MAD, PIG)
        pig_ear(a, 23, 24, 30, 18)
        strap(a, [(20, 19), (23, 28), (19, 36)])
        tub(a, 12, 23, -38)
    else:
        # 엉덩방아를 찧고 함지박이 눈까지 내려온다
        curl(a, 38, 40, 0.8)
        piggy_body(a, [(24, 26), (28, 32), (31, 37)], [6.6, 8, 7.4])
        trotter(a, (26, 40), (17, 42), True)
        trotter(a, (33, 41), (27, 42.6))
        trotter(a, (20, 31), (11, 28), True)
        trotter(a, (32, 28), (41, 24))
        a.ell(21, 22, 8.8, 8, BOAR[1:], sep=INK, full=True, bias=0)
        face(a, 19.4, 22, PIG_HURT, PIG)
        muzzle(a, 13.4, 26.6, 3.4)
        pig_ear(a, 29, 19, 36, 21)
        tub(a, 24, 13.6, 26)
    a = finish(a, FOOT)
    if f == 2:
        for x, y in ((1, 41), (0, 32)):
            sprite(a, x, y - 1, [".kkk", "kwwk", ".kkk"] if y < 40 else [".kk.", "kwwk", ".kk."], {"k": INK, "w": WHITE})
        bits(a, [(34, 41), (30, 37)], DIRT[4], DIRT[2])
    elif f == 3:
        star(a, 1, 12)
        dash(a, [(36, 13, 44, 12), (39, 17, 46, 16)])
    elif f == 4:
        star(a, 6, 11)
        star(a, 38, 9)
    return a


# ---------------------------------------------------------------- 둘째 알밤과 셋째 알밤
BRO = {"k": INK, "w": WHITE, "p": LACQ[4], "m": RED[0], "t": ROSE[1], "b": BLUE[4], "B": BLUE[3]}
SEC_FACE = [
    "kk.......kk",
    ".kkk...kkk.",
    ".wkkk.wkkk.",
    ".wkkw.wkkw.",
    "..ww...ww..",
    "p.........p",
    "..kkkkkkk..",
    "..kwwkwwk..",
    "...kkkkk...",
]
SEC_BLINK = [
    "...........",
    "kk.......kk",
    ".kkk...kkk.",
    "...........",
    ".kkkk.kkkk.",
    "p.........p",
    "..kkkkkkk..",
    "..kwwkwwk..",
    "...kkkkk...",
]
SEC_ROAR = [
    "kk.......kk",
    ".kkk...kkk.",
    ".wkkk.wkkk.",
    ".wkkw.wkkw.",
    ".kkkkkkkk..",
    "kwwwwwwwwk.",
    "kmmmmmmmmk.",
    ".kmttttmk..",
    "..kkkkkk...",
]
SEC_HURT = [
    "ww.......ww",
    "kkww...wwkk",
    "ww.k...k.ww",
    "kk.......kk",
    "p.kkkkkkk.p",
    "..kwkwkwk..",
    "..kkkkkkk..",
]
THI_FACE = [
    "..k.....k..",
    "kk.......kk",
    ".www...www.",
    "wwkkw.wwkkw",
    "wkkkw.wkkkw",
    ".www...www.",
    "p..B......p",
    "..bB.kk....",
    "..bbk..k...",
    "..b........",
]
THI_BLINK = [
    "..k.....k..",
    "kk.......kk",
    "...........",
    "...........",
    "k...k.k...k",
    ".kkk...kkk.",
    "p..B......p",
    "...B.kk....",
    "....k..k...",
    "...........",
]
THI_PUFF = [
    "kk.......kk",
    "..k.....k..",
    ".kkk...kkk.",
    "k...k.k...k",
    "...........",
    "pp.B.....pp",
    "pp.bB.kk.pp",
    "..bbbkmmk..",
    "..bbb.kk...",
    "...b.......",
]
THI_WAIL = [
    "ww.......ww",
    "..ww...ww..",
    "ww.......ww",
    "b.........b",
    "b.kkkkkkk.b",
    "..kmmmmmk..",
    "..kmtttmk..",
    "...kkkkk...",
]


def band(a: Big, m: np.ndarray, x: float, y: float, w: float, h: float, at: float, c: Ramp, tail: Sequence[Sequence[Pt]], thick: float = 1.5) -> None:
    """알밤의 머리띠. at은 밑동에서 잰 높이의 비율이고, 뒤로 끈이 날린다"""
    for q in tail:
        a.limb([(x + w * 0.72 + u, y - h * at + v) for u, v in q], [thick * 0.8, thick, thick * 0.9][: len(q)], c, sep=INK, full=True)
    lx, ly = local(a, x, y)
    mid = -h * at + 0.14 * h * (1 - (lx / w) ** 2) * 0.9
    b = m & (np.abs(ly - mid) <= thick + 0.4)
    a._sep(b, INK, True)
    a._put(b, np.where(ly < mid - thick * 0.3, len(c) - 1, len(c) - 2) - (lx > w * 0.4), c)


def nut2(f: int) -> Big:
    a = Big(48, 48)
    red = [RED[0], RED[1], RED[2], RED[3]]
    tail = [[(0, 0), (5, -3), (9, -1)], [(0, 1), (5, 2), (8, 6)]]
    if f in (0, 1):
        b = f
        foot(a, (20, 39), (18, 43.2), 1.9)
        foot(a, (29, 39), (30, 43.2), 1.9)
        arm(a, [(34, 29 + b), (39, 33 + b), (37, 27 + b)], 1.7, 3.2, True)
        m = nut(a, 24.6, 41, 11.6 + b * 0.4, 25 - b, bias=0.08)
        shine(a, m, [(16, 29.4 + b), (17.4, 26.6 + b)], 0.9)
        band(a, m, 24.6, 41, 11.6, 25 - b, 0.8, red, tail, 1.2)
        face(a, 22.6, 32 + b, SEC_BLINK if b else SEC_FACE, BRO)
        arm(a, [(14, 32 + b), (9, 35 + b), (9, 29 + b)], 1.7, 3.3)
    elif f == 2:
        # 주먹을 뒤로 당겨 힘을 싣는다
        foot(a, (22, 40), (17, 43.2), 1.9)
        foot(a, (33, 40), (36, 43.2), 1.9)
        a.pose(9, (28, 42))
        m = nut(a, 28, 41.6, 12.2, 24, bias=0.08)
        shine(a, m, [(18.6, 30.4), (20, 27.4)], 0.9)
        band(a, m, 28, 41.6, 12.2, 24, 0.8, red, [[(0, 0), (2, -4), (3, -8)], [(0, 1), (3, -1), (5, -4)]], 1.2)
        a.pose()
        face(a, 25.6, 32.4, SEC_FACE, BRO)
        arm(a, [(17, 34), (11, 36), (13, 30)], 1.7, 3)
        arm(a, [(38, 33), (43, 36), (42, 30)], 1.8, 3.9)
    elif f == 3:
        foot(a, (32, 37), (42, 41), 1.9, -3)
        foot(a, (24, 39), (20, 43.2), 1.9)
        arm(a, [(37, 28), (43, 24), (40, 19)], 1.7, 3, True)
        a.pose(-16, (27, 40))
        m = nut(a, 27, 40, 11.8, 25, bias=0.08)
        band(a, m, 27, 40, 11.8, 25, 0.82, red, [[(0, 0), (5, 1), (9, 5)], [(0, 1), (4, 4), (6, 9)]], 1.2)
        a.pose()
        face(a, 21.6, 30, SEC_ROAR, BRO)
        arm(a, [(20, 34), (13, 33.6), (6.4, 31)], 2, 5)
    else:
        # 눈이 감기고 껍질에 금이 간다
        foot(a, (23, 39), (16, 40), 1.9)
        foot(a, (32, 39), (34, 43.2), 1.9)
        arm(a, [(36, 29), (42, 26), (42, 20)], 1.7, 2.8, True)
        a.pose(13, (28, 41))
        m = nut(a, 28, 41, 11.8, 24.6, bias=0.08)
        band(a, m, 28, 41, 11.8, 24.6, 0.78, red, [[(0, 0), (4, 3), (4, 8)]], 1.2)
        a.pose()
        a.line([(35, 18), (33, 20), (35, 22)], PALE[4], m)
        face(a, 26, 33, SEC_HURT, BRO)
        arm(a, [(18, 31), (11, 31), (7, 26)], 1.7, 2.8)
    a = finish(a, FOOT)
    if f == 3:
        dash(a, [(40, 31, 46, 30), (41, 35, 46, 34.4)])
        star(a, 1, 21)
    elif f == 4:
        star(a, 11, 13)
        bits(a, [(41, 9), (22, 9)], LACQ[4], LACQ[2])
    return a


PACK = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]


def physic(a: Big, x: float, y: float, r: float = 6, rot: float = 0) -> None:
    """약 보따리. 매듭 틈으로 약첩과 약초 잎이 삐져나온다"""
    a.pose(rot, (x, y))
    a.limb([(x - 2, y - r * 0.8), (x - 4.6, y - r - 3.6)], [1.6, 0.6], [LEAF[2], LEAF[3], LEAF[4]], sep=INK, full=True)
    a.poly([(x + 0.4, y - r - 3.6), (x + 5, y - r - 2.4), (x + 4, y - r + 1.6), (x - 0.4, y - r + 1)], PAPER[3], sep=INK, full=True)
    a.line([(x + 2.8, y - r - 3), (x + 1.8, y - r + 1)], RED[2])
    m = a.ell(x, y, r, r * 0.88, PACK, sep=INK, full=True, bias=0.06)
    a.line([(x - 1, y - r), (x - r * 0.55, y + r * 0.3)], TEAL[0], m)
    a.line([(x + 1, y - r), (x + r * 0.5, y + r * 0.2)], TEAL[0], m)
    for s in (-1, 1):
        a.limb([(x, y - r * 0.8), (x + s * 3.6, y - r - 0.4)], [1.1, 1.4], PACK[1:], sep=INK, full=True)
    a.pose()


def nut3(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        foot(a, (21, 41), (19.4, 43.4), 1.6, 3)
        foot(a, (28, 41), (29, 43.4), 1.6, 3)
        m = nut(a, 26, 42, 10.8 + b * 0.4, 20 - b, low=0.22, bias=0.08)
        shine(a, m, [(20, 27.4 + b), (21.6, 25.6 + b)], 0.8)
        face(a, 25, 31.4 + b, THI_BLINK if b else THI_FACE, BRO)
        physic(a, 14.4, 39.4 + b * 0.4, 4.6, -14)
        arm(a, [(33, 36 + b), (29, 40), (20, 40)], 1.4, 2.1)
    elif f == 2:
        # 보따리를 머리 위로 쳐들고 콧물을 들이켠다
        foot(a, (22, 41), (19, 43.4), 1.6, 3)
        foot(a, (30, 41), (32, 43.4), 1.6, 3)
        arm(a, [(34, 34), (39, 27), (33, 20)], 1.4, 2.1, True)
        m = nut(a, 26, 42.2, 11.2, 19.6, low=0.22, bias=0.08)
        shine(a, m, [(18, 32), (20, 28.6)], 0.9)
        face(a, 24.4, 33.4, THI_PUFF, BRO)
        physic(a, 27, 15, 5.6, 10)
        arm(a, [(17, 34), (13, 27), (20, 19)], 1.4, 2.1)
    elif f == 3:
        # 눈을 질끈 감고 보따리를 휘두른다
        foot(a, (30, 38), (38, 41), 1.6, -3)
        foot(a, (25, 40), (22, 43.4), 1.6, 3)
        arm(a, [(34, 29), (40, 27), (42, 22)], 1.4, 2.1, True)
        a.pose(-15, (27, 40))
        m = nut(a, 27, 40, 10.6, 20.4, low=0.22, bias=0.08)
        shine(a, m, [(20.4, 28), (22, 25.4)], 0.8)
        a.pose()
        face(a, 22.4, 30, THI_WAIL, BRO)
        physic(a, 11.4, 32, 5.6, -64)
        arm(a, [(19, 34), (15, 36), (12, 33)], 1.5, 2.2)
    else:
        # 뾰족한 끝으로 거꾸로 서서 팽이처럼 돈다
        arm(a, [(34, 32), (40, 31), (43, 27)], 1.4, 2.1, True)
        foot(a, (22, 21), (17, 16), 1.6, 2.4)
        foot(a, (29, 21), (33, 15.6), 1.6, 2.4)
        a.pose(172, (25, 31.6))
        nut(a, 25, 42, 10.8, 20.4, low=0.22, bias=0.08)
        a.pose()
        face(a, 24.6, 30, THI_WAIL[::-1], BRO)
        arm(a, [(16, 32), (9, 32), (5, 28)], 1.4, 2.1)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [(10, 13, 14, 15), (12, 7, 16, 10), (42, 11, 39, 13)])
    elif f == 3:
        dash(a, [(4, 19, 9, 21), (2, 23, 6, 24)])
    elif f == 4:
        c = Big(48, 48)
        physic(c, 37, 11.6, 4.6, 24)
        a.cv.paste(c.outline().cv, 0, 0)
        for x, y in ((5, 12), (24, 4)):
            sprite(a, x, y, ["kkkkk", "kpppk", "krrrk", "kppdk", "kkkkk"], {"k": INK, "p": PAPER[3], "d": PAPER[1], "r": RED[2]})
    return a


# ================================================================ 알밤 삼 형제
FW, FH, OX = 128, 112, 64
FUZZ = [PAPER[1], PAPER[2], PAPER[3], IV[3]]  # 밤송이 안쪽의 보드라운 털
SASH = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
BANDS = [RED[0], RED[1], RED[2], RED[3]]
NET = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]

EYES = {
    "tight": ["kk.....", ".kkk...", "...kkk.", "....kkk", "...kkk.", ".kkk...", "kk....."],
    "swirl": [".kkkkk.", "kwwwwwk", "kwkkkwk", "kwkwkwk", "kwkwwwk", "kwwkkkk", ".kkkkk."],
}


def king_eye(a: Big, x: float, y: float, mood: str, s: int, k: float = 1) -> None:
    """눈 하나. s는 왼쪽이 -1, 오른쪽이 1. mood에 따라 뜨거나 감는다"""
    bx, by = a.ip(x, y)
    if mood in EYES:
        rows = EYES[mood]
        if s > 0 and mood == "tight":
            rows = [r[::-1] for r in rows]
        a.cv.grid(bx - 3, by - 3, rows, {"k": INK, "w": WHITE})
        return
    if mood in ("shut", "joy"):
        d = -1 if mood == "joy" else 1
        w = 4 if k >= 1 else 3
        for i in range(-w, w + 1):
            j = round((1 - (i / w) ** 2) * 2.6) * d
            a.cv.dots([(bx + i, by + j), (bx + i, by + j + 1)], INK)
        return
    rx, ry = 4.6 * k, (5 if mood != "half" else 4.2) * k
    keep = a.ang, a.piv, a.off
    a.pose()
    m = a.ell(bx, by, rx, ry, [INK])
    m = a.ell(bx, by, rx - 1, ry - 1, [WHITE])
    a.ell(bx - 1.1 * k, by + (0.6 if mood != "up" else -1), 2.1 * k, 2.7 * k, [INK], clip=m)
    a.cv.px(bx - 2, by - 1, WHITE)
    if mood == "half":
        paint(a, (np.hypot((a.xx - bx) / rx, (a.yy - by) / ry) <= 1) & (a.yy < by - 1), LACQ[3])
        a.cv.rect(bx - math.floor(rx), by - 1, 2 * math.floor(rx) + 1, 1, INK)
    if mood == "tear":
        a.cv.dots([(bx - 1, by + 3), (bx, by + 3), (bx + 1, by + 3), (bx + 2, by + 2)], BLUE[4])
    a.ang, a.piv, a.off = keep


def brow(a: Big, x: float, y: float, s: int, slant: float, ln: float, w: float) -> None:
    """눈썹. slant가 크면 안쪽이 내려가 성나 보인다"""
    a.limb([(x - s * ln * 0.5, y + slant), (x + s * ln * 0.5, y - slant)], [w, w * 0.7], [INK])


def mouth(a: Big, x: float, y: float, kind: str, k: float = 1) -> None:
    if kind == "firm":
        a.limb([(x - 5 * k, y + 1), (x, y), (x + 5 * k, y + 1)], [0.8] * 3, [INK])
    elif kind == "smile":
        a.limb([(x - 5 * k, y - 1), (x, y + 1.4), (x + 5 * k, y - 1.6)], [0.8] * 3, [INK])
    elif kind == "sob":
        a.limb([(x - 4 * k, y + 1.4), (x - 2 * k, y - 0.4), (x, y + 1.2), (x + 2 * k, y - 0.4), (x + 4 * k, y + 1.4)], [0.8] * 5, [INK])
    elif kind == "grit":
        m = a.shape([(x - 7 * k, y - 2.6 * k), (x + 7 * k, y - 2.6 * k), (x + 6 * k, y + 3 * k), (x - 6 * k, y + 3 * k)], False)
        a._sep(m, INK, True)
        paint(a, m, WHITE)
        lx, ly = local(a, x, y)
        paint(a, m & ((np.floor(lx + 80) % 4 == 0) | (np.abs(ly) < 0.5)), IV[1])
    else:
        rx, ry = {"shout": (6.4, 6.6), "yelp": (5, 4.6), "grin": (7, 4.6)}[kind]
        m = a.ell(x, y, rx * k, ry * k, [RED[0]], sep=INK, full=True)
        lx, ly = local(a, x, y)
        if kind == "grin":
            m2 = m & (ly < -1.4 * k)
            paint(a, m2, PALE[0])
        paint(a, m & (ly > -ry * k * 0.95) & (ly < -ry * k * 0.42), WHITE)
        a.ell(x, y + ry * k * 0.75, rx * k * 0.7, ry * k * 0.5, [ROSE[1], ROSE[2]], clip=m)


def blush(a: Big, x: float, y: float, m: np.ndarray) -> None:
    bx, by = a.ip(x, y)
    for i, j in ((0, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1)):
        if 0 <= bx + i < a.w and 0 <= by + j < a.h and m[by + j, bx + i]:
            a.cv.px(bx + i, by + j, ROSE[1])


# 형제마다 눈, 눈썹, 입. 칸마다 바뀐다
MOODS = {
    "idle": (("open", "grit"), ("half", "firm"), ("tear", "sob")),
    "breathe": (("open", "grin"), ("shut", "firm"), ("shut", "sob")),
    "ready": (("open", "grin"), ("open", "grit"), ("up", "yelp")),
    "strike": (("swirl", "shout"), ("swirl", "shout"), ("swirl", "yelp")),
    "cast": (("open", "shout"), ("joy", "grin"), ("tear", "shout")),
    "hurt": (("tight", "grit"), ("tight", "yelp"), ("tight", "shout")),
    "guard": (("open", "grit"), ("open", "grit"), ("tear", "sob")),
}


def bro(a: Big, who: int, x: float, y: float, w: float, h: float, mood: str, clip: np.ndarray | None = None, rot: float = 0, dx: float = 0, low: float = 0.27, eye: float = 0.45, tie: float = 0.74) -> np.ndarray:
    """형제 하나. who는 0이 둘째, 1이 첫째, 2가 셋째. dx는 얼굴이 쏠린 쪽, eye와 tie는 눈과 머리띠의 높이"""
    base = a.ang, a.piv, a.off
    below = np.array(a.cv.im)
    if rot or not a.ang:
        a.pose(rot, (x, y))
    m = nut(a, x, y, w, h, clip, low=low, depth=w * 0.52, bias=0.06)
    for u in (-0.5, 0.05, 0.55):
        a.line([(x + u * w * 0.3, y - h * 0.9), (x + u * w * 0.9, y - h * 0.62)], LACQ[1], m)
    if w > 24:
        # 넓은 이마에서는 눈썹에 걸리지 않게 망건 위에만 빛을 얹는다
        shine(a, m, [(x - w * 0.42, y - h * 0.83), (x - w * 0.18, y - h * 0.91)], w * 0.06)
    else:
        shine(a, m, [(x - w * 0.66, y - h * 0.52), (x - w * 0.5, y - h * 0.68), (x - w * 0.3, y - h * 0.77)], w * 0.07)
    k = min(1.36, w / 17)
    eyes, lips = MOODS[mood][who]
    fx, fy = x + dx, y - h * eye
    gap = w * 0.38
    if who == 0:
        band(a, m, x, y, w, h, tie, BANDS, [[(0, 0), (6, -4), (10, -2)]] if clip is None else [], 1.7)
    elif who == 1:
        # 머리털을 가지런히 묶은 망건과 옥관자
        band(a, m, x, y, w, h, tie, NET, [], max(1.8, w * 0.075))
        a.ell(x + dx, y - h * (tie - 0.12), w * 0.1, w * 0.1, [TEAL[2], TEAL[3]], sep=INK, full=True, bias=0.3)
    for s in (-1, 1):
        ex, ey = fx + s * gap, fy
        king_eye(a, ex, ey, eyes, s, k * (1.08 if who == 2 else 1))
        if who == 0:
            brow(a, ex, ey - 6.4 * k, s, 2.2 * k if eyes != "shut" else 1, 8 * k, 1.5)
        elif who == 1:
            brow(a, ex, ey - (6.6 if w < 24 else 5.8) * k, s, {"firm": 0.6, "grit": 1.8}.get(lips, -0.6), 10 * k, 1.9 * max(1, w / 24))
        else:
            brow(a, ex, ey - 7.2 * k, s, -1.6 * k, 6 * k, 1)
        blush(a, fx + s * gap * 1.62 - 1, fy + 6 * k, m)
    mouth(a, fx - 0.6, fy + (9.6 if clip is not None else 10.4 if w < 24 else 9) * k, lips, k)
    if who == 2:
        # 콧물
        nx, ny = a.ip(fx - 1, fy + 5)
        a.cv.grid(nx - 1, ny, ["BB.", "bB.", "bbB", "bbB", ".b."], {"b": BLUE[4], "B": BLUE[3]})
    if clip is not None:
        # 틈 아래로 내려간 얼굴을 가린다
        px = np.array(a.cv.im)
        px[~clip] = below[~clip]
        lay(a, px)
    a.ang, a.piv, a.off = base
    return m


def lens(a: Big, cx: float, cy: float, w: float, up: float, down: float) -> np.ndarray:
    """밤송이가 벌어진 틈. 가장자리는 톱니처럼 뜯겼다"""
    pts = []
    for i in range(13):
        t = math.pi * i / 12
        pts.append((cx - math.cos(t) * w, cy - math.sin(t) ** 0.8 * up))
    for i in range(1, 12):
        t = math.pi * i / 12
        pts.append((cx + math.cos(t) * w, cy + math.sin(t) ** 0.8 * down))
    return a.shape(pts, False)


def tiny_feet(a: Big, xs: Sequence[tuple[float, float]], y: float = 107, far: bool = False) -> None:
    for x, lift in xs:
        foot(a, (x + 1, y - 9), (x, y - 0.4 - lift), 2.4, 4.4, far)


def burr_trio(name: str) -> Big:
    a = Big(FW, FH)
    if name == "cast":
        return split_open()
    b = 1 if name == "breathe" else 0
    cx, cy, rx, ry, ang = 65.0, 58.0 + b, 43.0, 41.0 - b, 0.0
    if name == "ready":
        cx, cy, rx, ry, ang = 71, 62, 43, 39, 13
    elif name == "strike":
        cx, cy, rx, ry, ang = 57, 59, 43, 41, -52
    elif name == "hurt":
        cx, cy, rx, ry, ang = 68, 60, 44, 38, 9
    ox, oy = cx, cy - ry * 0.09
    piv = (cx, cy)
    if name != "strike":
        lifts = {"ready": (0, 3, 0, 4, 0, 2), "hurt": (8, 2, 0, 0, 3, 9)}.get(name, (0, 0, 0, 0, 2 - b * 2, 3 - b * 2))
        tiny_feet(a, [(cx - 24, lifts[0]), (cx - 15, lifts[1]), (cx - 3, lifts[2]), (cx + 8, lifts[3]), (cx + 19, lifts[4]), (cx + 27, lifts[5])])
    a.pose(ang, piv)
    w, up, down = 38, 24, 24
    lx, ly = a.xx, a.yy
    hole = lens(a, ox, oy, w, up, down)
    ln = {"ready": 11.4, "hurt": 9}.get(name, 9.4)
    # 바닥에 닿는 쪽 가시는 눌려 짧다
    down_deg = (270 + ang) % 360
    orb(a, cx, cy, rx, ry, 38, 120, ln, 2.5, GOLD, 0.07,
        reach=lambda d: 0.55 if name != "strike" and abs((d - down_deg + 180) % 360 - 180) < 52 else 1.0)
    # 벌어진 틈과 안쪽 털
    a._sep(hole, INK, True)
    a.puff(hole, FUZZ, 6, bias=-0.2)
    inner = lens(a, ox, oy + 1, w - 4, up - 4, down - 3)
    paint(a, inner, LACQ[0])
    # 앞 가장자리 위로만 머리가 나온다
    u, v = local(a, ox, oy)
    lip = np.where(np.abs(u) < w - 3, np.sqrt(np.clip(1 - (u / (w - 3)) ** 2, 0, 1)) ** 0.8 * (down - 3.4), -99)
    clip = v < lip
    m = {"idle": (0, 0, 0), "breathe": (1, 1, 1), "ready": (2, 1, 0), "hurt": (-2, 0, -2), "strike": (0, 0, 0)}[name]
    face_ = {"eye": 0.52, "tie": 0.79}
    bro(a, 2, ox + 24, oy + 27 + m[2], 14.4, 42, name, clip, dx=0.6, **face_)
    bro(a, 0, ox - 23, oy + 27 + m[0], 15.6, 45, name, clip, dx=-2.4, **face_)
    bro(a, 1, ox + 1, oy + 29 + m[1], 17.6, 56, name, clip, dx=-1, **face_)
    # 앞 가장자리의 털과 그 위로 솟은 가시
    edge = hole & ~clip
    a._sep(edge, INK, True)
    a.puff(edge, FUZZ, 3, bias=0.1)
    for i in range(15):
        t = (i + 0.5) / 15 * 2 - 1
        x, y = ox + t * (w + 1), oy + math.sqrt(max(0, 1 - t * t)) ** 0.8 * (down + 1.6)
        c, s = a.at(x, y), (t * 0.9, 1 - abs(t) * 0.4)
        thorn(a, (x, y), s, 7.4, 2.4, -0.1 - t * 0.4, GOLD[1], GOLD[2])
    # 가장자리를 붙잡은 손들
    r = 3.4
    if name in ("idle", "breathe"):
        # 둘째는 첫째의 볼을 밀고, 셋째는 가장자리에 매달린다
        q = 1 if b else 0
        arm(a, [(ox - 31, oy + 18 + b), (ox - 21, oy + 19 + b), (ox - 14 + q, oy + 13 + b)], 2.6, 3.8)
        arm(a, [(ox + 9, oy + 25 + b), (ox + 10, oy + 22 + b)], 2.6, r)
        for i, j in ((21, 19), (31, 14)):
            arm(a, [(ox + i, oy + j + 3 + b), (ox + i, oy + j + b)], 2, 2.8)
    elif name == "ready":
        for i, j in ((-31, 14), (-17, 20), (-3, 23), (9, 22), (21, 18), (32, 12)):
            arm(a, [(ox + i, oy + j + 2), (ox + i, oy + j)], 2.2, r if i < 15 else 2.8)
    elif name == "hurt":
        arm(a, [(ox - 28, oy + 10), (ox - 40, oy + 2), (ox - 46, oy - 10)], 2.6, 4)
        arm(a, [(ox + 28, oy + 8), (ox + 40, oy - 2), (ox + 43, oy - 14)], 2.3, 3.2)
        arm(a, [(ox + 3, oy + 25), (ox + 5, oy + 22)], 2.6, r)
    else:
        arm(a, [(ox - 30, oy + 13), (ox - 37, oy + 24), (ox - 31, oy + 32)], 2.6, 4)
        arm(a, [(ox + 31, oy + 9), (ox + 41, oy + 14), (ox + 44, oy + 4)], 2.3, 3.2)
    a.pose()
    a = finish(a, GROUND)
    if name == "strike":
        roll_marks(a)
    elif name == "hurt":
        needles(a, [(12, 22, 140), (30, 11, 110), (104, 11, 60), (116, 24, 30), (12, 56, 175)])
        spark(a, 74, 1)
    elif name == "ready":
        puffs(a, [(14, 104, 4.4), (22, 106, 3), (8, 107, 2.4)])
        for q in ([(118, 30), (123, 42), (124, 54)], [(8, 34), (4, 46), (4, 58)]):
            a.limb(q, [0.8] * 3, [IV[2]])
    return a


def needles(a: Big, items: Sequence[tuple[float, float, float]], ln: float = 9) -> None:
    """부러져 튀는 가시. 외곽선까지 스스로 그린다"""
    for x, y, deg in items:
        c = Big(a.w, a.h)
        u, v = polar((0, 0), deg, 1)
        thorn(c, (x, y), (u, v), ln, 1.8, 0.3, GOLD[1], None)
        a.cv.paste(c.outline().cv, 0, 0)


def puffs(a: Big, spots: Sequence[tuple[float, float, float]]) -> None:
    """흙먼지"""
    c = Big(a.w, a.h)
    for x, y, r in spots:
        c.ell(x, y, r, r * 0.86, [DIRT[3], DIRT[4], DIRT[5]], sep=INK, full=True, bias=0.1)
    px = np.array(c.cv.im)
    px[GROUND:] = 0
    lay(c, px)
    a.cv.paste(c.outline().cv, 0, 0)


def roll_marks(a: Big) -> None:
    """구르는 자국과 흙먼지"""
    puffs(a, [(96, 104, 5), (105, 102, 6), (114, 105, 4), (121, 107, 2.4)])
    for y, x0, x1 in ((26, 104, 120), (40, 111, 125), (56, 114, 124), (72, 112, 125), (86, 106, 118)):
        a.limb([(x0, y), (x1, y)], [0.9, 0.9], [IV[3]])
    needles(a, [(12, 96, 160), (10, 86, 175)], 7)


def petal(a: Big, back: Sequence[Pt], fuzz: Sequence[Pt], ln: float = 7, gap: float = 4.4) -> None:
    """갈라져 젖혀진 밤송이 한 쪽. 속살 바깥으로 난 테두리에 가시가 빽빽하다"""
    m = a.shape(back)
    inner = a.shape(fuzz)
    q = spline([(*p, 0) for p in [*back, back[0]]], 16)[:, :2]
    step = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    n = int(step[-1] / gap)
    cx, cy = np.mean(fuzz, axis=0)
    a.puff(m, GOLD[0], 7, sep=INK, full=True)
    for shift, k in ((0.0, 1.0), (0.5, 0.75)):
        for i in range(n):
            j = int(np.searchsorted(step, (i + shift) * gap))
            j = min(max(j, 1), len(q) - 2)
            x, y = q[j]
            tx, ty = q[j + 1] - q[j - 1]
            t = math.hypot(tx, ty) or 1
            u, v = ty / t, -tx / t
            if (x - cx) * u + (y - cy) * v < 0:
                u, v = -u, -v
            # 안쪽 줄은 테두리에서 조금 들어와 난다
            x, y = x - u * (1.4 + shift * 5), y - v * (1.4 + shift * 5)
            thorn(a, (x, y), (u, v), ln * k, 2.3, -0.52 * u - 0.7 * v, GOLD[1], GOLD[2])
    a.puff(inner, FUZZ, 7, sep=INK, full=True, bias=-0.02)


def split_open() -> Big:
    """밤송이가 네 쪽으로 쩍 벌어지고 셋이 튀어나온다"""
    a = Big(FW, FH)
    # 등 뒤로 젖혀진 넓은 한 쪽. 둘로 나누면 토끼 귀로 보인다
    petal(a, [(64, 92), (38, 80), (25, 54), (28, 33), (44, 20), (64, 14), (84, 20), (100, 33), (103, 54), (90, 80)],
          [(64, 90), (42, 76), (31, 54), (34, 38), (47, 27), (64, 22), (81, 27), (94, 38), (97, 54), (86, 76)])
    # 셋이 빠져나온 빈자리
    a.puff(a.shape([(64, 88), (46, 74), (38, 54), (42, 40), (64, 31), (86, 40), (90, 54), (82, 74)]), [LACQ[0], LACQ[0], LACQ[1]], 6, sep=LACQ[0], full=True)
    # 양옆으로 젖혀진 쪽
    petal(a, [(60, 100), (36, 103), (15, 96), (9, 80), (16, 70), (34, 74), (60, 84)],
          [(58, 96), (38, 97), (21, 90), (16, 80), (20, 76), (34, 79), (58, 88)])
    petal(a, [(68, 100), (92, 103), (113, 96), (119, 80), (112, 70), (94, 74), (68, 84)],
          [(70, 96), (90, 97), (107, 90), (112, 80), (108, 76), (94, 79), (70, 88)])
    # 앞쪽으로 늘어진 한 쪽
    petal(a, [(42, 90), (64, 84), (86, 90), (88, 98), (78, 103), (64, 104), (50, 103), (40, 98)],
          [(46, 90), (64, 86), (82, 90), (82, 96), (74, 99), (64, 100), (54, 99), (46, 96)], 6)
    # 셋이 저마다 만세를 부른다
    arm(a, [(111, 62), (119, 53), (121, 43)], 2.3, 3.2, True)
    foot(a, (100, 82), (103, 91), 2.3, 4)
    foot(a, (93, 82), (91, 92), 2.3, 4)
    bro(a, 2, 97, 84, 14.6, 38, "cast", rot=11, dx=1)
    arm(a, [(17, 64), (8, 55), (9, 43)], 2.6, 4.4, True)
    foot(a, (28, 82), (25, 92), 2.4, 4)
    foot(a, (37, 82), (39, 91), 2.4, 4)
    bro(a, 0, 32, 84, 16, 44, "cast", rot=-10, dx=-3)
    for i in (-1, 1):
        arm(a, [(64 + i * 15, 64), (64 + i * 18, 53), (64 + i * 15, 40)], 2.8, 4.4)
    foot(a, (58, 86), (54, 97), 2.8, 5)
    foot(a, (72, 86), (74, 97), 2.8, 5)
    bro(a, 1, 64, 89, 20.6, 60, "cast", dx=-2)
    a = finish(a, GROUND)
    needles(a, [(13, 30, 155), (18, 13, 130), (115, 30, 25), (110, 13, 50)])
    return a


# ---------------------------------------------------------------- 밖으로 나온 첫째
def shield(a: Big, x: float, y: float, rot: float = 0, k: float = 1, squash: float = 1) -> None:
    """쪼개진 밤송이 껍데기 방패. 오른쪽으로 안쪽 털이 두툼하게 보인다"""
    a.pose(rot, (x, y))
    rx, ry = 17 * k * squash, 30 * k
    a.ell(x + 8.4 * k, y, rx * 0.98, ry * 0.97, FUZZ, sep=INK, full=True, bias=0.1)
    orb(a, x, y, rx, ry, 26, 50, 8.6 * k, 2.5, GOLD, 0.12, keep=lambda u, v: u < x + rx * 0.62,
        reach=lambda d: 0.0 if d < 72 or d > 288 else 1.0)
    a.pose()


def eldest(name: str) -> Big:
    a = Big(FW, FH)
    b = 1 if name == "breathe" else 0
    x, y, w, h, rot = 79.0, 103.0, 33.0, 80.0 - b * 2, 0.0
    if name == "ready":
        x, y, w, h, rot = 85, 104, 34, 70, 7
    elif name == "strike":
        x, y, w, h, rot = 86, 100, 31, 80, -21
    elif name == "hurt":
        x, y, w, h, rot = 78, 102, 33, 76, 13
    # 발
    ft = {"strike": ((66, 0), (113, 7)), "hurt": ((52, 6), (90, 0)), "ready": ((65, 0), (101, 0))}.get(name, ((65, 0), (95, 0)))
    for (fx, lift), hip in zip(ft, (x - 14, x + 13)):
        foot(a, (hip, 98), (fx, 105.4 - lift), 4.2, 7.4)
        # 짚신
        a.limb([(fx + 3, 107 - lift), (fx - 8, 107 - lift)], [1.4, 1.4], [PAPER[0], PAPER[2]], sep=INK, full=True)
    if name == "hurt":
        arm(a, [(106, 62), (118, 52), (117, 38)], 4.6, 6.4, True)
    mood = {"ready": "guard", "strike": "ready"}.get(name, name)
    m = bro(a, 1, x, y, w, h, mood, rot=rot, dx={"hurt": -2, "ready": -4, "strike": -3}.get(name, -5), low=0.17, eye=0.51, tie=0.82)
    # 쪽빛 허리띠
    a.pose(rot, (x, y))
    lx, ly = local(a, x, y)
    mid = -h * (0.17 + 0.05 * np.cos(lx / w * math.pi))
    belt = m & (np.abs(ly - mid) <= 2.6)
    a._sep(belt, INK, True)
    a._put(belt, np.where(ly < mid - 0.6, 3, 2) - (lx > w * 0.45).astype(int) - (lx > w * 0.8), SASH)
    kx, ky = x + 9, y - h * 0.21
    for q in ([(kx, ky), (kx - 3, ky + 7), (kx - 2, ky + 12)], [(kx, ky), (kx + 5, ky + 5), (kx + 6, ky + 10)]):
        a.limb(q, [1.6, 2.4, 2.8], SASH, sep=INK, full=True)
    a.ell(kx, ky, 3.4, 3, SASH, sep=INK, full=True, bias=0.1)
    a.pose()
    if name == "hurt":
        a.line([(97, 32), (92, 38), (97, 43), (91, 49), (94, 54)], INK, m)
        a.line([(98, 32), (93, 38), (98, 43), (92, 49), (95, 54)], PALE[4], m)
    # 방패와 팔
    if name in ("idle", "breathe"):
        shield(a, 32, 73 + b)
        arm(a, [(54, 72 + b), (50, 78 + b), (47, 74 + b)], 4.4, 5.6)
        arm(a, [(106, 66 + b), (117, 76 + b), (105, 84 + b)], 4.8, 6.4)
    elif name == "ready":
        # 몸을 낮추고 방패를 바짝 당겨 뒤에 숨는다
        shield(a, 40, 72, 4, 1.13)
        arm(a, [(68, 82), (64, 88), (58, 82)], 4.4, 5.8)
        arm(a, [(110, 76), (118, 85), (111, 93)], 4.8, 6.6)
    elif name == "strike":
        # 팔을 뻗어 방패를 앞으로 밀친다
        arm(a, [(104, 58), (115, 54), (118, 64)], 4.8, 6.2)
        shield(a, 23, 62, -16, 1.0, 0.8)
        arm(a, [(70, 88), (56, 87), (41, 76)], 4.4, 6)
    else:
        shield(a, 30, 78, -30, 0.92)
        arm(a, [(55, 64), (46, 54), (45, 42)], 4.6, 6.2)
    a = finish(a, GROUND)
    if name == "strike":
        for y0, x0, x1 in ((24, 94, 108), (36, 104, 120), (80, 110, 124), (92, 114, 125)):
            a.limb([(x0, y0), (x1, y0)], [0.9, 0.9], [IV[3]])
        puffs(a, [(94, 105, 4), (118, 106, 3)])
    elif name == "hurt":
        needles(a, [(11, 36, 140), (24, 34, 110), (46, 28, 75)])
        spark(a, 106, 12)
        spark(a, 58, 8)
    elif name == "ready":
        puffs(a, [(17, 105, 4), (10, 107, 2.4)])
    return a


COLS = (("idle", "breathe", "ready", "strike", "cast", "hurt"), ("idle", "breathe", "ready", "strike", "hurt"))


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """밤 가시. 벌어진 밤송이 조각에 알밤 하나가 앉고 붉은 끈을 달았다. 24x24"""
    a = Big(24, 24)
    for x, y, deg in ((5, 12, 168), (5.6, 15.4, 200), (8, 17.4, 232), (12, 18.4, 270), (15.4, 17.4, 308), (17.6, 15.4, 340), (18, 12, 12)):
        u, v = polar((0, 0), deg, 1)
        thorn(a, (x, y), (u, v), 4, 2.2, 0.1 - 0.52 * u - 0.3 * v, GOLD[1], None)
    a.puff(a.shape([(3, 10), (4, 15.6), (8, 19.4), (12, 20), (16, 19.4), (20, 15.6), (21, 10), (12, 14)]), GOLD[1][:3], 4, sep=DIRT[0], full=True)
    for x, y, deg in ((6.6, 16.6, 225), (10, 18, 255), (14, 18, 285), (17.4, 16.6, 315)):
        u, v = polar((0, 0), deg, 1)
        thorn(a, (x, y), (u, v), 3, 1.6, 0.3, GOLD[1], DIRT[0])
    for q in ([(12, 5.4), (9.4, 2.6), (12, 1.4)], [(12, 5.4), (14.6, 2.6), (12, 1.4)]):
        a.limb(q, [0.6] * 3, [RED[2], RED[3]])
    m = nut(a, 12, 16.4, 7, 11, low=0.2, depth=4, bias=0.1)
    shine(a, m, [(7.6, 11.8), (9.4, 8.8)], 0.9)
    lip = a.shape([(3, 9.6), (4.6, 14), (8, 16.4), (12, 17), (16, 16.4), (19.4, 14), (21, 9.6), (17.6, 13), (12, 14.8), (6.4, 13)])
    a.puff(lip, FUZZ, 3, sep=INK, full=True, bias=0.05)
    return a.outline().cv


# ---------------------------------------------------------------- 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "burr": burr, "nutweevil": nutweevil, "jay": jay, "piglet": piglet, "nut2": nut2, "nut3": nut3,
}
AIR = {"burr": (0, 6), "piglet": (0, 5)}


def show(out: Path, rows: Sequence[Sequence[Cv]], kings: Sequence[Sequence[Cv]]) -> None:
    """풀밭과 굴 바탕에 4배로, 1배로 모아 본다"""
    mobs, king = sheet(rows, 48, 48), sheet([kings[0][:3], kings[0][3:], kings[1][:3], kings[1][3:]], FW, FH)
    one = Image.new("RGBA", (mobs.width + 32 + king.width, max(mobs.height, king.height)), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 0))
    one.alpha_composite(charm().im, (mobs.width + 4, 4))
    one.alpha_composite(king, (mobs.width + 32, 0))
    for name, bg in (("grass", "#606c3c"), ("cave", "#30281f")):
        preview(one, out / f"chestnut_{name}.png", 4, bg)
        preview(one, out / f"chestnut_{name}_1x.png", 1, bg)
        preview(mobs, out / f"mobs_{name}.png", 4, bg)
        preview(king, out / f"king_{name}.png", 4, bg)
    preview(charm().im, out / "charm.png", 12, "#30281f")
    dark = np.array(mobs)
    dark[dark[:, :, 3] > 0] = rgba(INK)
    preview(Image.fromarray(dark, "RGBA"), out / "silhouette.png", 2, "#ccc4b4")


def main() -> None:
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        check(name, sheet([row], 48, 48), air={3: AIR.get(name, (0, 3))})
        rows.append(row)
    small = sheet(rows, 48, 48)

    kings = [[burr_trio(n) for n in COLS[0]], [eldest(n) for n in COLS[1]]]
    for i, row in enumerate(kings):
        check_king(f"nutbros {i}", row)
    big = sheet([[a.cv for a in row] for row in kings], FW, FH)
    assert not off_palette(big), off_palette(big)
    top = int(np.nonzero(np.array(kings[0][0].cv.im)[:, :, 3])[0].min())

    save(small, "mobs_chestnut.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_nutbros.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), rows, [[a.cv for a in row] for row in kings])


if __name__ == "__main__":
    main()
