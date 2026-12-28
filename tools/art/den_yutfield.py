"""곁 사냥터 "윷판 벌판": 조랑말, 윷가락, 말뚝이, 말미잘과 왕 윷 던지는 말, 말방울 노리개.

실행: python3 tools/art/den_yutfield.py [--preview 폴더]
결과: public/assets/mobs_yutfield.png/json(48x48, 다섯 칸씩 다섯 줄. 셋째 줄은 엎어진 윷가락이다)
      public/assets/boss_yuthorse.png/json(176x160, 한 줄 일곱 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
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
from den_crocriver import star, streak
from den_snowfield import Rig, blob, over, part, slab
from mob_kit import WHITE, Pt, Ramp, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, ROCK, LACQ = P["ivory"], P["hair"], P["dirt"], P["paper"], P["rock"], P["lacquer"]
RED, ROSE, FOX, BRASS, SKIN, GLOW = P["red"], P["rose"], P["fox"], P["brass"], P["skin"], P["glow"]
BLUE, LEAF, TEAL, WATER = P["blue"], P["leaf"], P["teal"], P["water"]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

LG = {
    "k": INK, "w": WHITE, "i": IV[2], "I": IV[3], "y": BRASS[3], "Y": BRASS[2], "p": ROSE[2], "P": ROSE[1], "r": RED[2], "o": RED[3],
    "m": RED[0], "h": HAIR[2], "b": LACQ[3], "B": LACQ[4], "d": LACQ[2], "e": PAPER[3], "E": PAPER[2], "s": SKIN[2], "n": BLUE[4],
}
STRAW = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]


def tuft(a: Big, pts: Sequence[Pt], w: float, ramp: Ramp, bias: float = 0.05, sep: str | None = INK) -> np.ndarray:
    """뿌리는 굵고 끝이 뾰족한 털 뭉치"""
    n = len(pts)
    return a.limb(pts, [max(0.5, w * (1 - 0.9 * (i / (n - 1)) ** 1.5)) for i in range(n)], ramp, sep=sep, full=True, bias=bias)


# ================================================================ 조랑말
BAY = [LACQ[2], LACQ[3], LACQ[4], FOX[2]]
BAY_FAR = [LACQ[0], LACQ[1], LACQ[2]]
CREAM = [PAPER[1], PAPER[2], PAPER[3], IV[3]]
MEALY = [SKIN[1], SKIN[2], SKIN[3], GLOW[0]]
ONGGI = [ROCK[0], ROCK[1], ROCK[2], ROCK[4]]
HOOF = [HAIR[0], HAIR[1], HAIR[2]]
PAD = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]

PONY = [
    "kkk....",
    "kkkkkkk",
    "kwkkwwk",
    "kwkkwwk",
    ".kwwwk.",
    "..kkk..",
]
PONY_SHUT = [
    ".......",
    ".BBBBB.",
    "BBBBBBB",
    "kBBBBBk",
    "kkkkkkk",
    ".......",
]
PONY_MAD = [
    "kk.....",
    "kkkkk..",
    "kwwkkkk",
    "kwkkwwk",
    ".kwwwk.",
    "..kkk..",
]
# 뒤를 흘겨보는 눈. 오른쪽을 보는 머리에 뒤집어 찍는다
PONY_BACK = [
    "kk.....",
    "kkkkk..",
    "kwwkkkk",
    "kwwwkkk",
    ".kwwkk.",
    "..kkk..",
]


def onggi(a: Rig, x: float, y: float, rot: float = 0, k: float = 1, lid: bool = True) -> None:
    """작은 옹기. (x, y)는 배의 가운데"""
    a.push(rot, (x, y))
    m = slab(a, [(x - 3.6 * k, y - 6 * k), (x - 6.2 * k, y - 1 * k), (x - 5 * k, y + 4 * k), (x - 3 * k, y + 6 * k), (x + 3 * k, y + 6 * k), (x + 5 * k, y + 4 * k), (x + 6.2 * k, y - 1 * k), (x + 3.6 * k, y - 6 * k)], ONGGI, 5, bias=0.02)
    # 손가락으로 훑은 물결무늬
    a.line([(x - 5 * k, y), (x - 3 * k, y + 1.4), (x - 1 * k, y), (x + 1 * k, y + 1.4), (x + 3 * k, y), (x + 5 * k, y + 1.4)], ROCK[3], m)
    # 오짓물의 윤기
    a.px([(x - 3 * k, y - 4), (x - 2 * k, y - 4), (x - 3 * k, y - 3), (x - 3 * k, y - 2)], IV[2])
    part(a, [(x - 3.6 * k, y - 6.6 * k), (x + 3.6 * k, y - 6.6 * k)], [1.4 * k, 1.4 * k], ONGGI[1:], 0.1)
    if lid:
        part(a, [(x - 2 * k, y - 8.6 * k), (x + 2 * k, y - 8.6 * k)], [1.3, 1.3], STRAW[1:], 0.1)
    a.pop()


def pony_leg(a: Rig, pts: Sequence[Pt], far: bool = False, toe: Pt = (-1.6, 0)) -> None:
    n = len(pts)
    part(a, pts, [3.4, 2.7, 2.6][:n] if n == 3 else [3.2, 2.6], BAY_FAR if far else BAY, 0.02)
    x, y = pts[-1]
    r = 2.9 if toe[0] < -2 else 2.4  # 내지른 굽은 크게
    part(a, [(x, y), (x + toe[0], y + toe[1])], [r, r - 0.1], HOOF, 0.1 if not far else -0.1)


def pony_head(a: Rig, x: float, y: float, eye: Sequence[str] | None, s: int = 1, rot: float = 0, mouth: str = "shut", fly: float = 0) -> None:
    """(x, y)는 이마 가운데. s가 -1이면 오른쪽을 본다. fly는 앞머리가 날리는 정도"""
    a.push(rot, (x, y))

    def h(u: float, v: float) -> Pt:
        return x + s * u, y + v

    part(a, [h(-0.6, -5), h(-1.4, -11)], [2.4, 0.9], BAY_FAR)
    if mouth == "yell":
        blob(a, *h(-7, 10.4), 4.4, 2.8, MEALY[:3])
        q = a.shape([h(-12, 6), h(-3, 5), h(-3.4, 10), h(-10, 10.4)], False)
        a._sep(q, INK, True)
        paint(a, q, RED[0])
        a.ell(*h(-6.6, 9.6), 2.8, 1.3, [ROSE[2]])
    m = part(a, [h(1, -0.6), h(-4, 2), h(-9, 4.6)], [7.8, 6.4, 5], BAY, 0.04)
    a.ell(*h(-10.6, 5.6), 5, 5, MEALY, clip=m, bias=0.2)
    a.px([h(-11.4, 3.4), h(-11.4, 4.4)], INK)
    if mouth == "yell":
        a.px([h(-9, 9.4), h(-8, 9.4), h(-6, 9.4), h(-5, 9.4)], WHITE)
    elif mouth == "huff":
        a.line([h(-12, 7.4), h(-9, 6.6), h(-6, 7.6)], INK, m)
    else:
        a.line([h(-13, 7), h(-9, 7.6), h(-5.6, 6)], INK, m)
    if eye:
        p = a.ip(*h(0.8, -0.6))
        rows = eye if s > 0 else [r[::-1] for r in eye]
        a.cv.grid(p[0] - 3, p[1] - 3, rows, LG)
    # 먼 쪽 눈을 통째로 덮은 앞머리
    tuft(a, [h(3, -8), h(-1, -9.6 - fly), h(-6, -7 - fly), h(-9.4 - fly * 0.6, -1 - fly * 1.6)], 3.4, CREAM)
    tuft(a, [h(3.6, -8.4), h(0, -8), h(-4, -4.6 - fly * 0.6), h(-5.6 - fly, 1.4 - fly)], 3, CREAM, 0.12)
    # 귀는 갈기 위에 그려야 보인다
    if eye:
        part(a, [h(4.6, -6.4), h(6, -10), h(6.6, -13.6)], [2.5, 2.1, 0.8], BAY, 0.12)
        a.px([h(5.4, -10), h(5.4, -9), h(5, -8)], ROSE[2])
    a.pop()


def pony_mane(a: Rig, items: Sequence[Sequence[Pt]], w: float = 3.6) -> None:
    for q in items:
        tuft(a, q, w, CREAM)


def packs(a: Rig, m: np.ndarray, x: float, y: float) -> None:
    """등에 깐 쪽빛 담요. 옹기 둘레로 넉넉히 비져나와야 담요로 보인다"""
    r = a.shape([(x - 8.6, y - 8), (x + 7, y - 8), (x + 7.8, y + 5), (x - 8.4, y + 5)], False) & m
    a.puff(r, PAD, 4, sep=INK, full=True, bias=0.05)
    paint(a, r & ~np.roll(r, -1, 0), BRASS[3])


def pony(f: int) -> Big:
    a = Rig(48, 48)
    if f in (0, 1):
        b = f
        tuft(a, [(37, 26), (42, 25 - b * 2), (43.4 - b, 31 - b * 3), (42 + b * 2, 39 - b * 5)], 3.4, CREAM)
        pony_leg(a, [(24, 35), (24, 42.6)], True)
        pony_leg(a, [(34, 35), (34, 42.6)], True)
        onggi(a, 30, 19.4 + b * 1.4, 8, 0.84)
        m = part(a, [(22, 30 + b * 0.7), (30, 31 + b * 0.7), (36, 30)], [7, 7, 7], BAY, 0.02)
        packs(a, m, 33, 30 + b * 0.6)
        pony_leg(a, [(20, 35), (18.6, 42.6)])
        pony_leg(a, [(39, 34), (39.4, 42.6)])
        onggi(a, 33.6, 28 + b * 1.2, 6 - b * 8, 0.78)
        part(a, [(20, 30 + b), (18, 24 + b)], [6.6, 6.4], BAY)
        pony_mane(a, [[(21, 13 + b), (25.4, 16 + b), (25.4, 22 + b), (27, 28 + b)], [(20, 16 + b), (22.4, 22 + b), (20.6, 29 + b), (22 - b, 35 + b)]])
        pony_head(a, 16.4, 20.4 + b * 1.6, PONY_SHUT if b else PONY)
    elif f == 2:
        # 뒤로 돌기 직전. 앞을 낮추고 엉덩이를 치켜든다
        tuft(a, [(37, 23), (41.4, 17), (43.6, 11), (41, 6)], 3.6, CREAM)
        pony_leg(a, [(25, 37), (22, 42.6)], True)
        pony_leg(a, [(34, 33), (37, 42.6)], True)
        onggi(a, 30, 17.6, -14, 0.84)
        m = part(a, [(22, 34), (30, 31), (36.6, 28)], [6.8, 7, 7.4], BAY, 0.02)
        a.push(-14, (33, 30))
        packs(a, m, 33, 30)
        a.pop()
        pony_leg(a, [(20, 38), (15, 42.6)])
        pony_leg(a, [(39, 33), (42.4, 42.6)])
        onggi(a, 34, 28.6, -10, 0.78)
        pony_mane(a, [[(23, 20), (27.4, 22), (27.4, 28), (30, 33)], [(21, 23), (24, 30), (22, 36), (25, 40)]])
        pony_head(a, 16.4, 27, PONY_MAD, 1, -4, "huff")
    elif f == 3:
        # 엉덩이를 돌려 두 뒷발을 내지른다. 뒤를 흘겨본다
        tuft(a, [(18, 16), (17, 9), (21, 4), (27, 5)], 3.4, CREAM)
        pony_leg(a, [(20, 19), (13, 15), (7, 13)], True, (-2.4, -0.8))
        pony_leg(a, [(36, 34), (38.6, 42.6)], True, (1.6, 0))
        onggi(a, 28.6, 12, 30, 0.8)
        m = part(a, [(19, 22), (26, 26), (32, 31)], [7.6, 7, 6.8], BAY, 0.02)
        a.push(32, (24, 25))
        packs(a, m, 25, 25)
        a.pop()
        pony_leg(a, [(17, 27), (10, 27.6), (5.4, 26)], False, (-2.4, -0.2))
        pony_leg(a, [(31, 36), (31, 42.6)], False, (1.6, 0))
        onggi(a, 25, 25.4, 34, 0.74)
        pony_mane(a, [[(35, 24), (31, 20), (32.6, 14), (38, 12)], [(34, 27), (30, 29), (29, 35), (26.6, 39)]])
        pony_head(a, 34, 26, PONY_BACK, -1, 36, "shut", 2)
    else:
        # 옹기가 머리에 씌어 앞이 안 보인다
        tuft(a, [(38, 29), (43, 25), (42, 19), (46, 15)], 3.4, CREAM)
        pony_leg(a, [(24, 36), (26, 42.6)], True, (1.4, 0))
        pony_leg(a, [(35, 36), (33, 42.6)], True)
        m = part(a, [(23, 32), (30, 32.6), (36.4, 32)], [7, 7, 7], BAY, 0.02)
        packs(a, m, 33, 32)
        pony_leg(a, [(20, 37), (15.6, 42.2)], False, (-2, -0.6))
        pony_leg(a, [(39, 36), (42.6, 42.6)], False, (1.4, 0))
        onggi(a, 35, 30, 24, 0.78)
        part(a, [(20, 32), (18, 27)], [6.6, 6], BAY)
        pony_mane(a, [[(22, 24), (26, 26), (26, 32), (28, 36)], [(20, 26), (22, 31), (21, 36), (23.6, 40)]])
        # 옹기 밑으로 주둥이만 나왔다
        pony_head(a, 16.6, 24.4, None, 1, 6, "yell")
        a.push(-14, (16, 17))
        j = slab(a, [(10, 8), (7.4, 14), (8.6, 24), (12, 25.6), (22, 25.6), (25.4, 24), (26.4, 14), (23, 8), (17, 6.6)], ONGGI, 7, bias=0.04)
        a.line([(8, 16), (11, 18), (14, 16), (17, 18), (20, 16), (23, 18), (26, 16)], ROCK[3], j)
        a.line([(11, 11), (11, 14)], ROCK[5], j)
        part(a, [(7.6, 25.4), (25.6, 25.4)], [1.7, 1.7], ONGGI[1:], 0.1)
        a.pop()
    plug(a, 2)
    b2 = finish(a, FOOT)
    if f == 2:
        streak(b2, [[(3, 20), (6, 22)], [(5, 14), (8, 17)], [(46, 20), (46, 25)]])
    elif f == 3:
        streak(b2, [[(1, 5), (4, 8)], [(9, 4), (9, 8)], [(1, 33), (4, 31)], [(9, 36), (9, 32)]], BRASS[3])
        streak(b2, [[(1, 19), (9, 20)], [(12, 33), (17, 34)]])
    elif f == 4:
        star(b2, (2, 4), (30, 6))
        streak(b2, [[(28, 13), (31, 11)], [(1, 17), (4, 18)]])
    return b2


# ================================================================ 윷가락
BIRCH = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
FLAT = [PAPER[2], PAPER[3], IV[3], IV[3]]
TWIG = [DIRT[1], DIRT[2], DIRT[3]]
CORD = [RED[1], RED[2], RED[3]]

YUT = [
    "kkk..kkkk",
    "kkw..kkww",
    "kkw..kkww",
    "kkw..kkww",
    ".........",
    "p.k...k.p",
    "...kkk...",
]
YUT_SHUT = [
    ".........",
    "k.k..k..k",
    ".k....kk.",
    ".........",
    "p.k...k.p",
    "...kkk...",
]
YUT_KEEN = [
    "kk.....kk",
    "kkkk.kkkk",
    "kkw..kkww",
    "kkw..kkww",
    ".........",
    ".kkkkkk..",
    ".kwkwkk..",
]
YUT_YELL = [
    "kk.....kk",
    "kkkk.kkkk",
    "kkw..kkww",
    "kkw..kkww",
    ".........",
    ".kkkkkk..",
    ".kwwwwk..",
    ".kmppmk..",
    "..kkkk...",
]


def yut_arm(a: Rig, pts: Sequence[Pt]) -> None:
    part(a, pts, [1.3] * len(pts), TWIG, 0.1)
    blob(a, *pts[-1], 2.1, 2, [PAPER[2], PAPER[3], IV[3]], bias=0.2)


def yut_leg(a: Rig, pts: Sequence[Pt], toe: Pt = (-1.8, 0)) -> None:
    """짚신을 신은 가는 다리"""
    part(a, pts, [1.4] * len(pts), TWIG, 0)
    x, y = pts[-1]
    part(a, [(x, y), (x + toe[0], y + toe[1])], [1.8, 1.8], [BRASS[1], BRASS[2], BRASS[3]], 0.05)


def bark_marks(a: Rig, m: np.ndarray, spine: np.ndarray, r: float) -> None:
    """껍질눈. 몸의 굽이를 따라 가로로 짧게 튼 자국"""
    for i, (t, u, w) in enumerate(((0.1, -0.1, 3), (0.24, 0.5, 2), (0.34, -0.45, 2), (0.47, 0.25, 3), (0.62, -0.3, 3), (0.8, 0.45, 2), (0.9, -0.1, 3))):
        j = int(t * (len(spine) - 1))
        k = min(len(spine) - 2, j)
        dx, dy = spine[k + 1] - spine[k]
        n = math.hypot(dx, dy) or 1
        px, py = -dy / n, dx / n
        cx, cy = spine[j][0] - px * u * r, spine[j][1] - py * u * r
        x0, y0, x1, y1 = cx - px * w / 2, cy - py * w / 2, cx + px * w / 2, cy + py * w / 2
        im = Rig(a.w, a.h)
        im.line([(x0, y0), (x1, y1)], INK)
        paint(a, im._alpha() & m, DIRT[0] if i % 2 else HAIR[0])
        im = Rig(a.w, a.h)
        im.line([(x0 + dx / n, y0 + dy / n), (x1 + dx / n, y1 + dy / n)], INK)
        paint(a, im._alpha() & m, DIRT[3])


def yut_body(a: Rig, pts: Sequence[Pt], back: bool = False, side: Pt = (1, 0), brands: bool = True) -> np.ndarray:
    """박달나무를 반 가른 가락. 젖히면 희고 납작한 배, 엎으면 둥근 껍질이 보인다.
    side는 배에서 껍질 쪽으로 가는 방향"""
    n = len(pts)
    sx, sy = side
    s = spline([a.at(*p) for p in pts], 24)
    # 두 끝을 톱으로 자른 듯 반듯하게 끊는다. 둥글면 나뭇가락으로 보이지 않는다
    clip = np.ones((a.h, a.w), bool)
    ends = []
    for p, q in ((s[0], s[3]), (s[-1], s[-4])):
        ux, uy = (q - p) / np.hypot(*(q - p))
        dx, dy = a.xx - p[0], a.yy - p[1]
        clip &= ~((dx * ux + dy * uy < 0) & (np.hypot(dx, dy) < 12))
        k = 1 if -uy * sx + ux * sy > 0 else -1
        ends.append((p, (ux, uy), (-uy * k, ux * k)))
    (px, py), (ux, uy), (nx, ny) = ends[0]
    lid = lambda u, v: (px + nx * u + ux * v, py + ny * u + uy * v)
    if back:
        # 껍질 뒤로 흰 배가 가장자리에 조금 보인다
        part(a, [(x - sx * 1.6, y - sy * 1.6) for x, y in pts], [5.4] * n, FLAT, 0.3, clip=clip)
        m = part(a, [(x + sx * 1.6, y + sy * 1.6) for x, y in pts], [6.2] * n, BIRCH, 0.08, clip=clip)
        bark_marks(a, m, s + np.array([sx * 1.6, sy * 1.6]), 6)
        cap = a.shape([lid(-6.6, 0), lid(7.4, 0), lid(5.8, 1.6), lid(1.4, 2.6), lid(-3.4, 1.4)], False)
    else:
        m = part(a, [(x + sx * 1.8, y + sy * 1.8) for x, y in pts], [5.6] * n, BIRCH, -0.05, clip=clip)
        f = a.limb([(x - sx, y - sy) for x, y in pts], [5.5] * n, FLAT, sep=DIRT[1], full=True, bias=0.3, clip=clip)
        # 나뭇결
        for v, t0, t1 in ((3.2, 0.3, 0.62), (-4, 0.55, 0.95), (3.8, 0.74, 0.97)):
            q = s[int(t0 * (len(s) - 1)) : int(t1 * (len(s) - 1))]
            a.line([(x + nx * v, y + ny * v) for x, y in q[::8]], PAPER[2], f)
        m = m | f
        cap = a.shape([lid(-6.4, 0), lid(-4.6, -1.4), lid(-1, -2.4), lid(3, -2.4), lid(6, -1.4), lid(7.2, 0)], False)
    # 윗면에 드러난 나이테
    a._sep(cap, DIRT[1], True)
    paint(a, cap, PAPER[1])
    a.line([lid(-2, 0.6 if back else -0.8), lid(3.6, 0.6 if back else -0.8)], PAPER[3], cap)
    # 네 형제가 똑같이 맨 붉은 머리띠
    x, y = px + ux * (6.4 if back else 3.6), py + uy * (6.4 if back else 3.6)
    part(a, [(x - nx * 9, y - ny * 9), (x + nx * 0.6 + ux * 0.6, y + ny * 0.6 + uy * 0.6), (x + nx * 10, y + ny * 10)], [1.3] * 3, CORD, 0.1, clip=m & ~cap)
    if back:
        # 뒤로 묶은 매듭에서 두 끝이 등줄기로 길게 늘어진다
        kx, ky = x + nx * 1.6, y + ny * 1.6
        for v, ln in ((-1.6, 12), (2, 9)):
            part(a, [(kx, ky), (kx + nx * v + ux * ln * 0.5, ky + ny * v + uy * ln * 0.5), (kx + nx * v * 1.5 + ux * ln, ky + ny * v * 1.5 + uy * ln)], [1, 1.3, 1.3], CORD, 0.1)
        blob(a, kx, ky, 2.2, 1.9, CORD[1:], bias=0.1)
        return m
    kx, ky = x + nx * 8.4, y + ny * 8.4
    for v in (-1.4, 2.4):
        tuft(a, [(kx, ky), (kx + nx * 3 + ux * (v + 1), ky + ny * 3 + uy * (v + 1)), (kx + nx * 6 + ux * (v * 1.8 + 2), ky + ny * 6 + uy * (v * 1.8 + 2))], 1.5, CORD)
    if brands:
        # 불에 지진 무늬 셋
        for t in (0.66, 0.79, 0.92):
            x, y = s[int(t * (len(s) - 1))]
            cx, cy = math.floor(x - sx * 0.8 + 0.5), math.floor(y - sy * 0.8 + 0.5)
            a.cv.grid(cx - 2, cy - 1, ["bk.kb", ".bkb.", "bk.kb"], {"k": INK, "b": LACQ[4]})
    return m


def yutstick(f: int) -> Big:
    a = Rig(48, 48)
    if f in (0, 1):
        b = f
        yut_leg(a, [(27, 37), (28, 43)])
        yut_arm(a, [(29, 25 + b), (35, 28 + b * 0.6), (32 + b * 3, 32 - b * 5)])
        yut_body(a, [(24, 10.6 + b * 1.6), (24, 25 + b), (24, 39.4)])
        yut_leg(a, [(20.6, 40.4), (20, 43)])
        face(a, 23.6, 20.6 + b * 1.4, YUT_SHUT if b else YUT, LG)
        yut_arm(a, [(18.6, 25 + b), (12.6, 28 + b * 0.6), (15.6 - b * 4, 32 - b * 5)])
    elif f == 2:
        # 활처럼 뒤로 휘어 튕길 힘을 모은다
        yut_leg(a, [(24, 38), (29, 43)])
        yut_arm(a, [(26, 28), (33, 32), (38, 28)])
        yut_body(a, [(34, 11), (28, 18), (24, 28), (23, 39)], side=(0.9, 0.35))
        yut_leg(a, [(20, 40), (16, 43)])
        face(a, 25.6, 21.6, YUT_KEEN, LG, -0.34)
        yut_arm(a, [(18, 31), (12, 34), (10, 28)])
    elif f == 3:
        # 팽이처럼 돌며 온몸으로 후려친다
        yut_leg(a, [(30, 34), (37, 33), (42, 30)], (0.6, -1.8))
        yut_leg(a, [(25.6, 36), (25.4, 43)])
        yut_arm(a, [(24, 24), (31, 19), (37, 18)])
        yut_body(a, [(14, 10), (20.6, 23), (28, 38)], side=(0.88, -0.48), brands=False)
        face(a, 18, 21.6, YUT_YELL, LG, 0.4)
        a.cv.grid(22, 32, ["bk.kb", ".bkb.", "bk.kb"], {"k": INK, "b": LACQ[4]})
        yut_arm(a, [(18, 30), (11, 34), (4.6, 31)])
    else:
        # 벌렁 누워 도르르 굴러간다
        yut_leg(a, [(35, 34), (39, 29), (43, 30)], (1.2, -1.4))
        yut_arm(a, [(20, 32), (22, 26), (18, 22)])
        yut_body(a, [(9.6, 36.4), (24, 36.4), (38.4, 36.4)], side=(0, 1), brands=False)
        yut_leg(a, [(38, 38), (43, 38)], (0.8, -1.8))
        # 옆으로 누운 얼굴
        a.cv.grid(18, 31, [
            ".kkk......",
            "kwwwk.....",
            "kwkwk.kkk.",
            ".kkk.kmmmk",
            ".....kmppk",
            ".kkk.kmmmk",
            "kwkwk.kkk.",
            "kwwwk.....",
            ".kkk......",
        ], LG)
        for x in (30, 35):
            a.cv.grid(x - 1, 33, ["kbk", "bkb", "kbk"], {"k": INK, "b": LACQ[4]})
    plug(a, 2)
    c = finish(a, FOOT)
    if f == 2:
        streak(c, [[(41, 8), (43, 11), (44, 15)], [(37, 5), (40, 6)], [(12, 12), (10, 16)]])
    elif f == 3:
        streak(c, [[(3, 21), (2, 16), (4, 9), (8, 5)], [(24, 9), (30, 11), (35, 14)], [(33, 40), (39, 38), (44, 35)]])
        streak(c, [[(1, 35), (3, 37)], [(1, 25), (3, 24)]], BRASS[3])
    elif f == 4:
        star(c, (5, 20), (30, 17))
        streak(c, [[(40, 43), (46, 43)], [(42, 24), (46, 22)]])
    return c


def yutback(f: int) -> Big:
    """엎어진 쪽. 둥근 껍질 등이 이쪽을 보고, 어깨 너머로 눈 하나만 흘긋 본다"""
    a = Rig(48, 48)

    def peek(x: float, y: float, rows: Sequence[str]) -> None:
        # 눈이 놓일 볼을 껍질 밖으로 조금 내민다. 먹선을 두르면 공이 붙은 것으로 보인다
        a.ell(x + 0.4, y, 3.4, 4, [PAPER[3], IV[3]], bias=0.5)
        a.cv.grid(*a.ip(x - 3, y - 2), rows, LG)

    glance = ["kkkkkk", ".kkww.", ".kkww.", "......"]
    shut = ["......", "k....k", ".kkkk.", "......"]
    keen = [".kk...", "..kkkk", ".kkww.", "..kk.."]
    if f in (0, 1):
        b = f
        yut_leg(a, [(21, 37), (20, 43)])
        yut_body(a, [(24, 9.4 + b * 1.6), (24, 25 + b), (24, 39.4)], True)
        peek(15.6, 19 + b * 1.6, shut if b else glance)
        yut_leg(a, [(28, 40.4), (28.6, 43)])
        # 뒷짐을 졌다
        yut_arm(a, [(16, 27 + b), (13 - b, 31 + b), (16, 34), (23, 33 - b)])
        yut_arm(a, [(32, 27 + b), (36 + b, 31 + b), (33, 34), (27.6, 33.4 - b)])
    elif f == 2:
        # 무릎을 굽히고 등을 낮춰 버틴다
        yut_leg(a, [(20, 39), (14, 43)])
        yut_body(a, [(30, 14), (25, 27), (24, 40)], True, (1, 0.2))
        peek(17.4, 24, keen)
        yut_leg(a, [(28, 40), (34, 43)], (1.8, 0))
        yut_arm(a, [(18, 32), (10, 32), (9, 38)])
        yut_arm(a, [(32, 30), (39, 31), (40, 37)])
    elif f == 3:
        # 둥근 등으로 들이받는다
        yut_leg(a, [(33, 34), (39, 38), (43, 41)], (1.6, 0.6))
        yut_body(a, [(11, 13), (20, 25), (29, 37)], True, (0.75, -0.62))
        peek(9, 25, keen)
        yut_leg(a, [(28, 38), (27, 43)])
        yut_arm(a, [(20, 32), (13, 36), (8, 33)])
        yut_arm(a, [(29, 24), (35, 20), (40, 22)])
    else:
        # 앞으로 고꾸라졌다. 껍질이 단단해 멀쩡하지만 일어나지 못한다
        yut_leg(a, [(36, 34), (39, 28), (36, 24)], (-0.6, -1.8))
        yut_arm(a, [(20, 32), (18, 26), (13, 23)])
        yut_body(a, [(9.4, 36), (24, 36), (39, 36)], True, (0, -1))
        peek(25.6, 40, [".kkkk.", "kwwwwk", "kwkkwk", ".kkkk."])
        yut_leg(a, [(38, 34), (44, 30), (43, 25)], (-0.4, -1.8))
        yut_arm(a, [(32, 37), (34.6, 41), (38, 42)])
    plug(a, 2)
    c = finish(a, FOOT)
    if f == 2:
        streak(c, [[(8, 18), (6, 15)], [(14, 13), (13, 10)], [(39, 16), (42, 13)]])
    elif f == 3:
        streak(c, [[(3, 12), (6, 15)], [(8, 6), (10, 10)], [(1, 20), (3, 21)]], BRASS[3])
        streak(c, [[(29, 11), (37, 14)], [(34, 28), (43, 29)], [(38, 33), (45, 34)]])
    elif f == 4:
        star(c, (5, 18), (24, 22))
        streak(c, [[(44, 18), (46, 15)], [(33, 19), (31, 16)]])
    return c


# ================================================================ 말뚝이
POST = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
TAL = [RED[0], RED[1], RED[2], RED[3]]
FELT = [INK, HAIR[0], HAIR[1], HAIR[2]]
LINEN = [IV[1], IV[2], IV[3], WHITE]
LEATHER = [DIRT[2], DIRT[4], DIRT[5]]  # 붉은 코에 묻히지 않게 밝은 가죽


def post(a: Rig, x: float, top: float) -> np.ndarray:
    """땅에 박힌 말뚝"""
    m = slab(a, [(x - 6, top), (x + 8.4, top), (x + 8, 34), (x + 7, 46), (x - 5, 46), (x - 5.6, 34)], [DIRT[1], DIRT[3], DIRT[4], DIRT[5]], 5, False, 0.15)
    a.line([(x - 2, top + 2), (x - 2.4, 36), (x - 1.6, 44)], DIRT[1], m)
    a.line([(x + 5, top + 4), (x + 4.6, 26), (x + 5, 44)], DIRT[2], m)
    a.ell(x + 0.4, 37, 1.5, 2, [DIRT[0]], clip=m)
    return m


def soil(a: Rig, x: float) -> None:
    """말뚝이 박힌 자리에 솟은 흙과 풀"""
    m = slab(a, [(x - 12, 46), (x - 9, 43.4), (x - 4, 42.8), (x + 2, 43.6), (x + 7, 42.8), (x + 11, 43.6), (x + 13, 46)], [ROCK[1], ROCK[2], ROCK[3], ROCK[4]], 3, bias=0.05)
    a.px([(x - 6, 43), (x + 3, 44), (x + 8, 43)], ROCK[1])
    for u, s in ((-9, -1), (9, 1)):
        for d in (-1.6, 0.6, 2.4):
            tuft(a, [(x + u, 44), (x + u + d * s, 41), (x + u + d * s * 1.8, 38.4 + abs(d))], 1.1, LEAF[2:5], sep=INK)


def reins(a: Rig, x: float, y: float, sway: float = 0) -> None:
    """목에 여러 겹 두른 고삐 줄. 끝이 늘어진다"""
    part(a, [(x + 3, y + 3), (x + 4 + sway * 0.4, y + 8), (x + 3 + sway, y + 13)], [1.2, 1.1, 1.3], STRAW[1:], 0.1)
    for j, w in ((3.4, 7), (0, 7.8)):
        m = part(a, [(x - w, y + j - 0.6), (x, y + j + 1), (x + w, y + j - 0.6)], [1.8] * 3, STRAW, 0.1)
        paint(a, m & ((a.xx.astype(int) + a.yy.astype(int)) % 4 == 0), PAPER[0])


def felt_hat(a: Rig, x: float, y: float, rot: float = 0, tail: float = 0) -> None:
    """검은 벙거지. (x, y)는 챙의 가운데"""
    a.push(rot, (x, y))
    # 꼭대기에 단 붉은 상모
    for d in (0, 2.4, 4.6):
        tuft(a, [(x + 1, y - 6.8), (x + 4 + d * 0.6, y - 8.8 + d * 0.5), (x + 8 + tail * 0.4, y - 8.6 + d + tail * 0.4), (x + 10 + tail * 0.6, y - 5 + d * 1.2 + tail)], 1.7, CORD, sep=INK)
    m = slab(a, [(x - 6.6, y), (x - 6, y - 5), (x - 2.6, y - 7.6), (x + 2.6, y - 7.6), (x + 6, y - 5), (x + 6.6, y)], FELT, 5, bias=0.08)
    a.line([(x - 4, y - 5), (x - 1, y - 6)], HAIR[3], m)
    b = blob(a, x, y, 12, 2.8, FELT, bias=0.02)
    a.line([(x - 11, y), (x - 7, y - 2), (x + 4, y - 2)], HAIR[3], b)
    a.line([(x - 6, y - 2.4), (x, y - 1.6), (x + 6, y - 2.4)], BRASS[2], m)
    a.px([(x + 1, y - 8.4)], BRASS[3])
    a.pop()


# 휘어 웃는 눈구멍. 흰 테를 두르고 그 속에 눈동자가 구른다
TAL_EYE = [
    "kkk.....kkkk..",
    "IIIk...IIIIkk.",
    "wkkwI.IwkkwwI.",
    "wkkwI.IwkkwwI.",
    ".kkk...kkkkk..",
]
TAL_SHUT = [
    "..............",
    ".III....IIII..",
    "IkkkI..IkkkkI.",
    "k...k..k....k.",
    "..............",
]


def tal(a: Rig, x: float, y: float, eyes: Sequence[str], rot: float = 0, laugh: float = 1, s: int = 1) -> None:
    """붉은 나무탈. (x, y)는 두 눈 사이. s가 -1이면 뒤통수 쪽으로 돌아간 탈이다"""
    a.push(rot, (x, y))

    def h(u: float, v: float) -> Pt:
        return x + s * u, y + v

    lo = laugh * 2 - 1.6  # 턱이 길면 말뚝을 다 가린다
    # 탈의 두께. 몸과 따로인 판때기로 보이게 한다
    slab(a, [h(-6, -8), h(4, -9.4), h(10.4, -6), h(10.8, 4), h(8, 10 + lo), h(0, 12.4 + lo), h(-6, 9 + lo)], [LACQ[0], LACQ[1], LACQ[2]], 3, bias=0.1)
    m = slab(a, [h(-8.4, -8), h(0, -9.6), h(7.6, -7.4), h(9, 0), h(7.4, 8 + lo * 0.8), h(0, 11.6 + lo), h(-7, 9 + lo * 0.8), h(-10, 0)], TAL, 6, bias=0.12)
    # 껄껄 웃는 입. 입꼬리가 광대까지 올라간다
    q = a.shape([h(-7, 6.4), h(-1, 7.4), h(4, 6), h(7.6, 2.6), h(7, 7.4 + lo * 0.6), h(3, 10 + lo * 0.9), h(-2, 10.4 + lo), h(-6, 9 + lo * 0.8)], False) & m
    a._sep(q, INK, True)
    paint(a, q, INK)
    if laugh > 0.5:
        a.ell(*h(0, 10.4 + lo), 4, 1.8, [RED[2]], clip=q)
    for u, v in ((-4, 7), (-1, 7.6), (2, 7)):
        tx, ty = a.ip(*h(u, v))
        a.cv.rect(tx, ty, 2, 2, WHITE)
    # 혹
    for u, v, r in ((8.6, -0.4, 1.8), (4.6, 2.4, 1.4)):
        a.ell(*h(u, v), r, r, [RED[2], RED[3], GLOW[0]], sep=RED[0], full=True, bias=0.1)
    rows = eyes if s > 0 else [r[::-1] for r in eyes]
    face(a, *h(-0.4, -3.6), rows, LG)
    # 커다란 매부리코. 두 눈 사이에서 시작해 눈을 가리지 않게 아래로 굽는다
    part(a, [h(-2.6, 0.2), h(-8, 1.9), h(-11.6, 5.4), h(-10, 8.6)], [1.2, 2.6, 2.7, 1.3], TAL, 0.15)
    a.pop()


def lash(a: Rig, pts: Sequence[Pt]) -> None:
    n = len(pts)
    a.limb(pts, [1.2 - 0.6 * i / (n - 1) for i in range(n)], LEATHER, sep=INK, full=True, bias=0.2)


def crop(a: Rig, p: Pt, deg: float, ln: float = 8) -> Pt:
    """채찍 자루. 끝점을 돌려준다"""
    q = polar(p, deg, ln)
    part(a, [polar(p, deg + 180, 3), q], [1.4, 1.3], [BRASS[0], BRASS[1], BRASS[2]], 0.1)
    return q


def linen_arm(a: Rig, pts: Sequence[Pt], far: bool = False) -> None:
    part(a, pts, [3, 3, 2.8][: len(pts)], LINEN[:3] if far else LINEN, 0.05)
    x, y = pts[-1]
    x0, y0 = pts[-2]
    n = math.hypot(x - x0, y - y0) or 1
    blob(a, x + (x - x0) / n * 2.4, y + (y - y0) / n * 2.4, 2.4, 2.3, POST, bias=0.15)


def stakemask(f: int) -> Big:
    a = Rig(48, 48)
    x = 28  # 말뚝은 탈보다 오른쪽에 서서 탈 뒤로 나뭇결이 보인다
    if f in (0, 1):
        b = f
        post(a, x, 10)
        linen_arm(a, [(x + 5, 33), (x + 11, 34 + b), (x + 9, 38)], True)
        soil(a, x)
        reins(a, x, 32 + b * 0.4, b * -3)
        q = crop(a, (11, 39 + b * 0.6), 150 - b * 26, 5)
        lash(a, [q, (3.4 + b, 34 - b * 2), (2.4, 38 - b * 2), (4, 42), (9, 43.4), (14, 43)])
        linen_arm(a, [(x - 5, 34), (x - 10, 38 + b * 0.4), (13.6, 38.6 + b * 0.6)])
        tal(a, x - 8, 21.4 + b * 1.4, TAL_SHUT if b else TAL_EYE, b * -5, 1 - b * 0.3)
        felt_hat(a, x - 3.4, 11.6 + b * 1.6, 4 - b * 6, b * 5)
    elif f == 2:
        # 채찍을 뒤로 한껏 젖힌다
        a.push(6, (x, 44))
        post(a, x, 10)
        a.pop()
        q = crop(a, (42, 22), 80, 6)
        lash(a, [q, (44, 11), (41, 5), (36, 4), (35, 8), (39, 11), (44.4, 19), (44.4, 30), (41.6, 37)])
        linen_arm(a, [(33, 34), (39, 33), (41.6, 26)], True)
        soil(a, x)
        a.push(6, (x, 44))
        reins(a, x, 32, 3)
        linen_arm(a, [(x - 5, 34), (x - 13, 34), (x - 14, 38)])
        tal(a, x - 8, 20.4, TAL_EYE, 6, 0.3)
        felt_hat(a, x - 3.4, 10.6, 8, -3)
        a.pop()
    elif f == 3:
        # 온몸을 기울여 채찍을 휘두른다. 줄이 머리 위에서 넘어와 앞을 후려친다
        x = 32
        a.push(-14, (x, 44))
        post(a, x, 10)
        linen_arm(a, [(x + 5, 33), (x + 11, 30), (x + 11, 24)], True)
        a.pop()
        soil(a, x)
        a.push(-14, (x, 44))
        reins(a, x, 32, 5)
        tal(a, x - 7, 21, TAL_EYE, -2, 1.3)
        felt_hat(a, x - 1.6, 10, 9, 5)
        a.pop()
        q = crop(a, (10, 40), 148, 4)
        a.limb([q, (2.8, 33), (6, 26), (2.6, 18), (6.4, 11), (4, 5)], [1.7, 1.6, 1.5, 1.4, 1.2, 0.8], LEATHER, sep=INK, full=True, bias=0.2)
        linen_arm(a, [(27, 38), (19, 41.4), (13, 40.6)])
    else:
        # 탈이 뒤통수로 돌아가 나무 맨얼굴이 드러났다
        x = 22
        tal(a, x + 9, 19, TAL_EYE, -8, 0.8, -1)
        linen_arm(a, [(x + 5, 33), (x + 12, 34), (x + 16, 30)], True)
        soil(a, x)
        m = slab(a, [(x - 7, 9), (x + 5, 9), (x + 6, 20), (x + 5, 46), (x - 5.6, 46), (x - 7.4, 20)], POST, 6, False, 0.12)
        a.line([(x + 3, 24), (x + 2.4, 42)], DIRT[1], m)
        a.line([(x - 5, 28), (x - 4.6, 40)], DIRT[1], m)
        soil(a, x)
        reins(a, x - 0.4, 31.6, -4)
        # 나무 맨얼굴. 옹이가 코다
        a.cv.grid(x - 7, 15, [
            ".kkkk.kkkk.",
            "kwwwwkwwwwk",
            "kwkkwkwkkwk",
            "kwkkwkwkkwk",
            "kwwwwkwwwwk",
            ".kkkk.kkkk.",
            "p...kk...p.",
            "....kk.....",
            "...kkkk....",
            "..kmmmmk...",
            "..kmppmk...",
            "...kkkk....",
        ], LG)
        # 탈을 맨 끈이 이마를 가로지른다
        part(a, [(x - 8, 12), (x - 1, 13), (x + 6, 12)], [1, 1, 1], CORD, 0.1)
        felt_hat(a, x - 0.6, 11, -8, 6)
        linen_arm(a, [(x - 5, 33), (x - 12, 34), (x - 15, 30)])
        q = crop(a, (39, 41), 160, 5)
        lash(a, [q, (30, 41), (33, 43.4), (42, 43.6)])
    plug(a, 2)
    c = finish(a, FOOT)
    if f == 2:
        streak(c, [[(5, 20), (3, 17)], [(9, 11), (7, 8)], [(2, 29), (5, 30)]])
    elif f == 3:
        streak(c, [[(1, 5), (1, 8)], [(3, 1), (3, 2)], [(7, 3), (9, 1)], [(9, 7), (12, 8)]], BRASS[3])
        streak(c, [[(40, 14), (44, 18)], [(43, 11), (46, 14)]])
    elif f == 4:
        star(c, (4, 15), (42, 6))
        streak(c, [[(1, 24), (3, 22)], [(43, 24), (46, 22)]])
    return c


# ================================================================ 말미잘
TENT = [ROSE[0], ROSE[1], ROSE[2], GLOW[0]]
TENT_FAR = [ROSE[0], ROSE[0], ROSE[1]]
POLYP = [ROSE[1], ROSE[2]]
PLANK = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
POND = [WATER[2], WATER[3], WATER[4], WHITE]

MIZ = [
    "k..k...k...k",
    ".kkkk.kkkkk.",
    ".kkw...kkww.",
    "..k.....kk..",
    "pp........pp",
    "....k..k....",
    ".....kk.....",
]
MIZ_SHUT = [
    "............",
    "............",
    "k...k.k....k",
    ".kkk...kkkk.",
    "pp........pp",
    ".....kk.....",
    ".....kk.....",
]
MIZ_MAD = [
    "kk........kk",
    "k.kk....kk.k",
    ".kkkk.kkkkk.",
    ".kkw...kkww.",
    "..k.....kk..",
    "pp..kkkk..pp",
    "...kwkkwk...",
]
MIZ_YELL = [
    "kk........kk",
    "..kk....kk..",
    ".kkkk.kkkkk.",
    ".kkw...kkww.",
    "....kkkk....",
    "pp.kmmmmk.pp",
    "...kmppmk...",
    "....kkkk....",
]


def tentacle(a: Rig, pts: Sequence[Pt], far: bool = False, w: float = 2.1) -> None:
    """끝이 봉긋한 촉수"""
    n = len(pts)
    part(a, pts, [w * (1 - 0.35 * i / (n - 1)) for i in range(n)], TENT_FAR if far else TENT[:3], 0.02)
    blob(a, *pts[-1], w * 0.95, w * 0.95, [ROSE[2], SKIN[3], WHITE] if not far else [ROSE[1], ROSE[2]], bias=0.15)


def paper_ear(a: Rig, x: float, y: float, rot: float = 0, k: float = 1) -> None:
    """종이로 오린 말 귀. (x, y)는 밑동"""
    a.push(rot, (x, y))
    k *= 0.86
    # 고양이 귀로 보이지 않게 밑동은 좁고 가운데가 부푼 버들잎 꼴로 오린다
    m = a.shape([(x - 1.8 * k, y), (x - 3.4 * k, y - 4.6 * k), (x - 2.6 * k, y - 8 * k), (x - 0.6 * k, y - 12.4 * k), (x + 2 * k, y - 8.6 * k), (x + 3 * k, y - 4.6 * k), (x + 1.8 * k, y)], False)
    a._sep(m, INK, True)
    paint(a, m, IV[3])
    # 가운데를 한 번 접은 금
    fold = (a.xx - a.at(x, y)[0]) * math.cos(a.ang) + (a.yy - a.at(x, y)[1]) * math.sin(a.ang)
    paint(a, m & (fold > 0.2), IV[1])
    paint(a, m & (np.abs(fold + 1) < 0.6) & (a.yy > a.at(x, y - 8 * k)[1]), RED[3])
    # 귀를 붙인 밥풀
    a.px([(x - 1, y - 0.4), (x, y - 0.4), (x + 1, y - 0.4)], WHITE)
    a.pop()


def trough_back(a: Rig, x: float = 24, y: float = 32) -> None:
    blob(a, x, y, 18, 4, [DIRT[0], DIRT[1]])
    a.ell(x, y + 0.6, 16, 3, POND[1:3], bias=0.1)


def trough_front(a: Rig, x: float = 24, y: float = 32, wave: float = 0) -> None:
    """통나무를 파낸 구유의 앞면"""
    # 물이 테두리에 찰랑인다
    w = a.shape([(x - 16.6, y + 1.4), (x - 10, y + wave), (x - 4, y + 1), (x + 3, y + 0.4 - wave), (x + 10, y + 1), (x + 16.6, y + 0.6), (x + 16.6, y + 5), (x - 16.6, y + 5)], False)
    paint(a, w, POND[1])
    paint(a, w & ~np.roll(w, 1, 0), POND[2])
    m = slab(a, [(x - 19, y + 2.6), (x + 19, y + 2.6), (x + 17, y + 9), (x + 15, y + 10), (x - 15, y + 10), (x - 17, y + 9)], PLANK, 5, False, 0.05)
    a.line([(x - 15, y + 8.4), (x - 4, y + 7.6), (x + 2, y + 8.6)], DIRT[1], m)
    a.line([(x + 5, y + 6), (x + 15, y + 6)], DIRT[1], m)
    a.line([(x - 13, y + 6.4), (x - 7, y + 6)], DIRT[4], m)
    part(a, [(x - 18.6, y + 3), (x, y + 3.8), (x + 18.6, y + 3)], [1.7] * 3, PLANK[1:] + [DIRT[5]], 0.1)
    # 옹이
    a.ell(x + 10, y + 8, 2, 1.2, [DIRT[1]], clip=m)


def anemone(f: int) -> Big:
    a = Rig(48, 48)
    a.push(0, (0, 0), (0, 3))
    if f in (0, 1):
        b = f
        trough_back(a)
        # 뒤로 넘긴 갈기
        for q in ([(22, 17 + b), (18, 12 + b), (13, 12 + b * 2)], [(26, 17 + b), (30, 10 + b), (37, 9 + b * 2), (41, 13 + b * 3)], [(28, 20 + b), (36, 15 + b), (43, 19 + b * 2), (45 - b, 25 + b * 2)]):
            tentacle(a, q, True)
        paper_ear(a, 17, 16 + b, -14 - b * 10)
        part(a, [(21, 34), (20.4, 25 + b)], [9, 9.4 - b * 0.2], POLYP, 0.05)
        for q in ([(22, 16.4 + b), (26, 10 + b), (31, 9.6 + b), (34, 13 + b * 2)], [(27, 19 + b), (34, 14.6 + b), (39, 18 + b), (40 - b, 24 + b * 2)], [(29, 23 + b), (35, 22 + b), (39, 26 + b), (38 + b * 2, 31 - b)], [(29, 28 + b), (33, 28 + b), (34 - b, 32 + b * 0.4)]):
            tentacle(a, q)
        # 이마로 흘러내린 앞머리
        tentacle(a, [(23, 16.4 + b), (18, 14 + b), (13, 17 + b), (11 - b, 21.4 + b)])
        paper_ear(a, 24, 15.6 + b, 10 + b * 8)
        face(a, 18.6, 25 + b, MIZ_SHUT if b else MIZ, LG)
        trough_front(a, wave=b)
    elif f == 2:
        # 촉수를 모두 곤두세운다
        trough_back(a)
        for t in (150, 122, 96, 70, 44, 20):
            p = polar((23, 26), t, 7)
            tentacle(a, [p, polar((23, 26), t - 3, 13), polar((23, 26), t + 2, 19.6)], True)
        part(a, [(23, 34), (23, 27)], [9.4, 9.6], POLYP, 0.05)
        for t in (136, 108, 82, 57, 32, 8):
            p = polar((23, 26), t, 9)
            tentacle(a, [p, polar((23, 26), t + 3, 14), polar((23, 26), t - 2, 18)])
        # 촉수에 묻히지 않게 귀를 맨 앞에 세운다
        paper_ear(a, 16.4, 20, -24)
        paper_ear(a, 28.4, 19.6, 24)
        face(a, 21.4, 27, MIZ_MAD, LG)
        trough_front(a)
    elif f == 3:
        # 몸을 내밀고 촉수를 길게 뻗어 쏜다
        trough_back(a)
        for q in ([(34, 17), (40, 13), (44, 17), (44, 23)], [(35, 22), (41, 21), (43, 26)]):
            tentacle(a, q, True)
        tentacle(a, [(26, 15), (18, 7), (10, 9), (3.4, 5)], True, 2.4)
        paper_ear(a, 28, 14, 16)
        part(a, [(30, 34), (27, 24)], [9, 9.2], POLYP, 0.05)
        for q in ([(32, 16), (37, 10), (42, 11), (44, 15)], [(35, 21), (40, 20), (40, 26)]):
            tentacle(a, q)
        paper_ear(a, 34, 16, 32)
        face(a, 27.4, 24.4, MIZ_YELL, LG)
        tentacle(a, [(24, 16), (17, 13), (10, 17), (3, 14)], w=2.4)
        tentacle(a, [(20, 29), (14, 25), (9, 28), (3.2, 24)], w=2.4)
        trough_front(a, wave=1)
    else:
        # 다 움츠러들어 구유 위로 꼭지만 남았다
        trough_back(a)
        for u in (-7, -2.4, 2.4, 7):
            blob(a, 23 + u, 22 - (7 - abs(u)) * 0.4, 2.2, 2.4, TENT_FAR)
        part(a, [(23, 36), (23, 30)], [9.4, 8.8], POLYP, 0.05)
        for u, v in ((-6, 0), (-2, -1.4), (2.2, -1.4), (6.2, 0)):
            blob(a, 23 + u, 22.6 + v, 2, 2.2, [ROSE[2], SKIN[3], WHITE], bias=0.1)
        face(a, 22.6, 28.6, ["kk........kk", "..kk....kk..", "kk........kk", "pp..kkkk..pp", "....kmmk....", "....kkkk...."], LG)
        paper_ear(a, 12.6, 27, -58, 0.9)
        paper_ear(a, 33, 25, 74, 0.9)
        trough_front(a, wave=-1)
    plug(a, 2)
    c = finish(a, FOOT)
    if f == 2:
        streak(c, [[(3, 26), (1, 24)], [(4, 18), (2, 15)], [(43, 24), (46, 23)]])
    elif f == 3:
        streak(c, [[(1, 3), (1, 5)], [(6, 3), (5, 5)], [(1, 12), (2, 13)], [(6, 13), (8, 13)], [(1, 21), (1, 23)], [(6, 22), (8, 23)], [(1, 31), (2, 33)]], BRASS[3])
    elif f == 4:
        over(c, lambda q: [blob(q, x, y, r, r, [POND[1], POND[2], WHITE], bias=0.1) for x, y, r in ((9, 14, 1.8), (17, 11, 2.4), (28, 8, 1.7), (38, 13, 2))])
        star(c, (1, 4), (41, 3))
    return c


MOBS = {"pony": pony, "yutstick": yutstick, "yutstick+1": yutback, "stakemask": stakemask, "anemone": anemone}


# ================================================================ 왕: 윷 던지는 말
FW, FH, KFOOT = 176, 160, 157
OX = 98
COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "upset")
COAT = [IV[0], IV[1], IV[2], IV[3], WHITE]
COAT_FAR = [HAIR[2], IV[0], IV[1], IV[2]]
MUK = [INK, HAIR[0], HAIR[0], HAIR[1], HAIR[2]]  # 먹 얼룩
MANE = [INK, HAIR[0], HAIR[1], HAIR[2]]
KHOOF = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
IRON = P["steel"]
SNOUT = [SKIN[1], SKIN[2], SKIN[3], GLOW[0]]
MAT = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
SAEK = [RED[2], BRASS[3], BLUE[3], WHITE, TEAL[2]]  # 색동
SAEK_DIM = [RED[1], BRASS[1], BLUE[2], IV[2], TEAL[1]]
Joint = tuple[float, float, float]


@dataclass(frozen=True)
class Leg:
    pts: tuple[Joint, ...]
    hoof: Pt  # 발바닥 가운데
    rot: float = 0


@dataclass(frozen=True)
class Pose:
    body: tuple[Pt, ...]  # 목덜미부터 배까지 한 바퀴
    head: Pt
    nf: Leg
    ff: Leg
    nh: Leg
    fh: Leg
    tail: tuple[Pt, ...]
    crest: tuple[tuple[Pt, ...], ...]  # 땋은 갈기 가닥
    rope: tuple[Pt, ...]
    mat: tuple[float, float, float] | None  # 멍석 가운데와 기운 각도
    spots: tuple[tuple[Pt, ...], ...]
    tilt: float = 0
    eyes: str = "calm"
    mouth: str = "smirk"
    ears: float = 0  # 뒤로 젖힌 각도
    swing: float = 0
    turn: tuple[float, Pt, Pt] = (0, (0, 0), (0, 0))  # 몸통을 통째로 돌리는 각도, 축, 옮김
    sticks: bool = True
    lead: bool = False  # 가까운 앞다리를 맨 앞에 그린다


def remap(a: Big, m: np.ndarray, src: Ramp, dst: Ramp) -> None:
    """명암을 살린 채 색만 바꾼다"""
    px = np.array(a.cv.im)
    old = px.copy()
    for c, d in zip(src, dst):
        px[m & (old == rgba(c)).all(-1)] = rgba(d)
    a.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)


def grow(m: np.ndarray) -> np.ndarray:
    p = np.pad(m, 1)
    return (p | np.roll(p, 1, 0) | np.roll(p, -1, 0) | np.roll(p, 1, 1) | np.roll(p, -1, 1))[1:-1, 1:-1]


def even_light(a: Big, m: np.ndarray, r: int = 4) -> None:
    """등고선이 꺾인 자리에 생기는 톱니를 고른다. 가장 밝은 두 단계의 경계를 둘레의 다수로 다시 정한다"""
    px = np.array(a.cv.im)
    w, i = (m & (px == rgba(COAT[4])).all(-1)), (m & (px == rgba(COAT[3])).all(-1))

    def near(q: np.ndarray) -> np.ndarray:
        s = np.pad(q.astype(int), ((r + 1, r), (r + 1, r))).cumsum(0).cumsum(1)
        n = 2 * r + 1
        return s[n:, n:] - s[:-n, n:] - s[n:, :-n] + s[:-n, :-n]

    lit = near(w) > near(i)
    paint(a, i & lit, COAT[4])
    paint(a, w & ~lit, COAT[3])


def hoof_sole(a: Rig, x: float, y: float, rx: float, ry: float, far: bool = False) -> None:
    """이쪽으로 뒤집힌 발바닥. 편자가 보여야 말굽으로 읽힌다"""
    m = blob(a, x, y, rx, ry, KHOOF[:2] if far else KHOOF[:3], bias=0.05)
    # 터진 쪽을 아래로 둔다. 옆으로 두면 글자로 보인다
    u = [(x - rx + 2.2, y + ry * 0.62)] + [(x - math.cos(t) * (rx - 2), y - math.sin(t) * (ry - 2.4)) for t in np.linspace(0, math.pi, 11)] + [(x + rx - 2.2, y + ry * 0.62)]
    a.limb(u, [1.4] * len(u), [IRON[1], IRON[2]] if far else [IRON[2], IRON[3], IRON[4]], sep=INK, full=True, bias=0.1, clip=m)
    a.px([u[1], u[4], u[8], u[-2]], INK)


def big_hoof(a: Rig, x: float, y: float, rot: float, far: bool) -> None:
    """말굽과 그 위를 덮은 긴 털"""
    a.push(rot, (x, y - 8))
    m = slab(a, [(x - 6, y - 11), (x + 5.4, y - 11), (x + 7.4, y + 1), (x - 10.4, y + 1)], KHOOF[:3] if far else KHOOF, 5, False, 0.08)
    a.line([(x - 10, y - 1), (x + 7, y - 1)], HAIR[0] if far else HAIR[1], m)
    ramp = COAT_FAR if far else COAT[1:]
    for u, v, ln in ((6, 0.8, 7.4), (-6.4, -0.6, 6), (3, 0.4, 8.6), (-3, -0.2, 7.6), (0, 0, 9.4)):
        tuft(a, [(x + u * 0.7, y - 15), (x + u * 0.95 + v, y - 12), (x + u * 1.25 + v * 1.6, y - 15 + ln)], 3.4, ramp, 0.02, IV[0] if far else IV[1])
    a.pop()


def big_leg(a: Rig, g: Leg, body: np.ndarray | None, far: bool = False) -> np.ndarray:
    """다리. 몸과 겹치는 위쪽은 먹선 대신 잿빛 선으로 이어 붙은 살로 보이게 한다"""
    was = np.array(a.cv.im)
    ramp = COAT_FAR if far else COAT
    m = part(a, [p[:2] for p in g.pts], [p[2] for p in g.pts], ramp, -0.02)
    if body is not None:
        ring = grow(m) & ~m & body
        x, y, r = g.pts[0]
        px = np.array(a.cv.im)
        top = ring & (a.yy < a.at(x, y - r * 0.2)[1])
        px[top] = was[top]
        a.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
        paint(a, ring & ~top, IV[0])
    big_hoof(a, *g.hoof, g.rot, far)
    return m


def braid(a: Rig, pts: Sequence[Pt], k: int, w: float = 4.8) -> None:
    """색동 댕기를 넣어 땋은 갈기 한 가닥. k는 첫 빛깔"""
    keep = a.stack, a.ang
    q = [a.at(*p) for p in pts]
    a.stack, a.ang = [], 0.0
    s = spline(q, 30)
    acc, last, knots = 0.0, s[0], []
    for p in s:
        acc += math.hypot(*(p - last))
        last = p
        if not knots or acc >= 4:
            acc = 0.0
            knots.append(p)
    n = len(knots)
    # 넓적한 댕기 자락. 끝이 제비초리로 갈라진다
    (x0, y0), (x1, y1) = knots[-2], knots[-1]
    d = math.degrees(math.atan2(-(y1 - y0), x1 - x0))
    c = k % 5
    for off, ln in ((-20, 15), (12, 17)):
        t, e, v = polar((x1, y1), d + off * 0.5, ln * 0.5), polar((x1, y1), d + off, ln), polar((x1, y1), d + off, ln - 3)
        slab(a, [polar((x1, y1), d + 90, 1.4), polar(t, d + 90, 3), polar(e, d + 90, 3.8), v, polar(e, d - 90, 3.8), polar(t, d - 90, 3), polar((x1, y1), d - 90, 1.4)], [SAEK_DIM[c], SAEK[c]], 3, False, 0.1)
    # 머리 가닥과 댕기 가닥이 좌우로 엇갈려 눕는다. 한 줄로 꿰면 구슬 목걸이로 보인다
    for i in range(n - 1, -1, -1):
        x, y = knots[i]
        x2, y2 = knots[i + 1] if i < n - 1 else (2 * x - knots[i - 1][0], 2 * y - knots[i - 1][1])
        d = math.degrees(math.atan2(y2 - y, x2 - x))
        r = w * (1 - 0.3 * i / max(1, n - 1))
        s1 = 1 if i % 2 else -1
        j = (k + i // 2) % 5
        ramp = [SAEK_DIM[j], SAEK[j]] if i % 2 else MANE[1:]
        p = polar((x, y), -d - 90 * s1, r * 0.42)
        blob(a, *p, r * 1.1, r * 0.68, ramp, d - s1 * 42, 0.15)
    blob(a, x1, y1, 3.6, 3, [SAEK_DIM[c], SAEK[c]], bias=0.15)
    a.stack, a.ang = keep


def jingle(a: Rig, x: float, y: float, rot: float = 0, k: float = 1) -> None:
    """말방울. (x, y)는 매단 자리"""
    a.push(rot, (x, y))
    part(a, [(x, y), (x, y + 3 * k)], [1.2, 1.2], CORD, 0.1)
    m = blob(a, x, y + 8.6 * k, 6 * k, 5.8 * k, BRASS, bias=0.1)
    a.line([(x - 6 * k, y + 8.4 * k), (x + 6 * k, y + 8.4 * k)], BRASS[0], m)
    a.line([(x, y + 10 * k), (x, y + 13 * k)], INK, m)
    a.px([(x - 1, y + 10 * k), (x + 1, y + 10 * k)], INK)
    a.px([(x - 3 * k, y + 5 * k), (x - 2 * k, y + 5 * k), (x - 3 * k, y + 6 * k)], WHITE)
    a.pop()


def yut_piece(a: Rig, x: float, y: float, rot: float, ln: float = 30, back: bool = False) -> None:
    """던지는 윷가락 하나. (x, y)는 가운데"""
    a.push(rot, (x, y))
    h = ln / 2
    if back:
        m = part(a, [(x, y - h + 3), (x, y + h - 3)], [3.8, 3.8], BIRCH, 0.05)
        for v in (-0.5, -0.1, 0.35, 0.7):
            a.line([(x - 1.6, y + v * h), (x + 1.6, y + v * h)], DIRT[0], m)
    else:
        part(a, [(x + 1.4, y - h + 3), (x + 1.4, y + h - 3)], [3.6, 3.6], BIRCH, 0)
        m = a.limb([(x - 0.6, y - h + 3), (x - 0.6, y + h - 3)], [3.3, 3.3], FLAT, sep=DIRT[1], full=True, bias=0.3)
        for v in (-0.5, 0, 0.5):
            for u, w in ((-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)):
                paint(a, m & (np.abs(a.xx - a.ip(x - 0.6, y + v * h)[0] - u) < 0.5) & (np.abs(a.yy - a.ip(x - 0.6, y + v * h)[1] - w) < 0.5), LACQ[1])
    a.pop()


def mat_weave(a: Rig, m: np.ndarray, x: float, y: float, w: float, h: float) -> None:
    """짚으로 엮은 결. 세로 날줄 몇 가닥과 가로로 누운 짚"""
    straw_ticks(a, m, int(x - w), int(y - h), int(x + w) + 1, int(y + h) + 1)


def straw_ticks(a: Rig, m: np.ndarray, x0: int, y0: int, x1: int, y1: int) -> None:
    """펼친 멍석의 결. 줄마다 엇갈려 누운 짚이라야 벽돌로 보이지 않는다"""
    for i, x in enumerate(range(x0, x1, 5)):
        s = 1 if i % 2 else -1
        for y in range(y0, y1, 4):
            a.line([(x, y + (1 + s)), (x + 3, y + (1 - s))], PAPER[1], m)


def mat_roll(a: Rig, x: float, y: float, rot: float = 0, ln: float = 25, r: float = 11) -> None:
    """둘둘 만 멍석. (x, y)는 가운데, 왼쪽 끝에 말린 결이 보인다"""
    a.push(rot, (x, y))
    m = slab(a, [(x - ln, y - r), (x + ln, y - r), (x + ln + 3, y - r * 0.5), (x + ln + 4, y), (x + ln + 3, y + r * 0.5), (x + ln, y + r), (x - ln, y + r)], MAT, r * 0.95, False, 0.05)
    mat_weave(a, m & (a.yy > a.at(x, y - r * 0.5)[1]), x, y, ln + 4, r)
    e = blob(a, x - ln, y, 6, r, [PAPER[0], PAPER[1], PAPER[2]], bias=0.1)
    # 말린 결
    s = [(x - ln + math.cos(t) * (0.6 + t * 0.32), y + math.sin(t) * (0.8 + t * 0.6)) for t in np.linspace(0, 5 * math.pi, 40)]
    a.line(s, DIRT[1], e)
    for u in (-0.42, 0.55):
        b = a.shape([(x + ln * u - 2.4, y - r - 2), (x + ln * u + 2.4, y - r - 2), (x + ln * u + 2.4, y + r + 2), (x + ln * u - 2.4, y + r + 2)], False) & m
        a._sep(b & m, INK, True)
        paint(a, b, RED[2])
        paint(a, b & (a.yy > a.at(x, y + r * 0.3)[1]), RED[1])
        paint(a, b & (a.yy < a.at(x, y - r * 0.6)[1]), RED[3])
    for u, v in ((ln + 4, -4), (ln + 4, 3), (ln + 3, 7)):
        a.line([(x + u, y + v), (x + u + 4, y + v + 1)], PAPER[3])
    a.pop()


# (가까운 눈, 먼 눈)
KE = {"k": INK, "w": WHITE, "b": FOX[1], "B": FOX[2], "e": IV[2], "E": IV[3], "i": IV[1]}
KEYES = {
    "calm": (
        ["...kkkkkkk....", ".kkeeeeeeekk..", "keeeeeeeeeeekk", "kkkkkkkkkkkkkk", ".kkbbkkwwwwk..", ".kwbkkkwwwk...", "..kwkkwwkk....", "...kkkkk......"],
        ["..kkkk...", ".keeeekk.", "keeeeeeek", "kkkkkkkkk", "kbkkwwwk.", "kbkkwwk..", ".kkkkk..."],
    ),
    "shut": (
        ["..............", "..............", "k............k", "kk..........kk", ".kkkk....kkkk.", "...kkkkkkkk...", ".............."],
        [".........", ".........", "k.......k", "kk.....kk", ".kkkkkkk.", "...kkk...", "........."],
    ),
    "glare": (
        ["kkkk..........", "kkkkkkk.......", ".kkkkkkkkkk...", ".kwbbkkkkkkkk.", ".kwbkkwwwwwkk.", "..kwkkwwwwk...", "...kkkkkkk...."],
        [".......kk", "....kkkkk", "..kkkkkk.", "kkkkkwwk.", "kbkkwwk..", "kbkkwk...", ".kkkk...."],
    ),
    "joy": (
        ["...kkkkkk.....", ".kkkkkkkkkk...", "kkwwwwwwwwkk..", "kwwbbkwwwwwkk.", "kwbbkkkwwwwwk.", "kwbbwkkwwwwwk.", "kwwbkkwwwwwk..", ".kkwwwwwwkk...", "...kkkkkk....."],
        ["..kkkkk..", ".kkwwwkk.", "kwbkwwwk.", "kbbkkwwk.", "kbwkkwwk.", "kwbkwwwk.", ".kwwwwk..", "..kkkk..."],
    ),
    "wince": (
        ["kkk...........", ".kkkkk........", "....kkkkkk....", "........kkkkk.", "....kkkkkk....", ".kkkkk........", "kkk..........."],
        ["......kkk", "...kkkkk.", "kkkkk....", "kkk......", "kkkkk....", "...kkkkk.", "......kkk"],
    ),
    # 어이가 없어 점만 남은 눈
    "blank": (
        ["..kkkkkkkk....", ".keeeeeeeekk..", "kkkkkkkkkkkkk.", "kwwwwwwwwwwwk.", "kwwwkkwwwwwwk.", "kwwwkkwwwwwwk.", ".kwwwwwwwwkk..", "..kkkkkkkk...."],
        ["..kkkkk..", ".keeeeek.", "kkkkkkkkk", "kwwwwwwwk", "kwkkwwwwk", "kwkkwwwwk", ".kwwwwwk.", "..kkkkk.."],
    ),
}


def king_ear(a: Rig, base: Pt, deg: float, ln: float, far: bool) -> None:
    b, t = polar(base, deg, ln * 0.5), polar(base, deg, ln)
    part(a, [base, b, t], [4.4, 5, 0.8], MUK[1:] if not far else COAT_FAR, 0.05)
    a.limb([polar(base, deg, 3), b, polar(base, deg, ln * 0.78)], [1.6, 2.4, 0.6], [ROSE[0], ROSE[1], ROSE[2]], bias=0.05)


def king_head(a: Rig, d: Pose) -> None:
    """머리. (x, y)는 두개골 가운데이고 코끝은 왼쪽 아래로 뻗는다"""
    x, y = d.head
    a.push(d.tilt, (x, y))

    def h(u: float, v: float) -> Pt:
        return x + u, y + v

    king_ear(a, h(-6, -14), 108 - d.ears, 19, True)
    drop = {"smirk": 0, "shut": 0, "flat": 0, "huff": 0, "grit": 0, "neigh": 13, "yelp": 9, "grin": 5}[d.mouth]
    if drop:
        # 아래턱과 입속
        blob(a, *h(-22, 19 + drop), 12, 7, COAT[1:], -14 - drop * 0.6, 0.05)
        c = a.shape([h(-36, 14), h(-12, 14), h(-6, 14), h(-10, 18 + drop * 0.6), h(-20, 21 + drop), h(-31, 20 + drop * 0.9)], False)
        a._sep(c, INK, True)
        paint(a, c, RED[0])
        t = a.ell(*h(-20, 19 + drop), 9, 5, [ROSE[0], ROSE[1], ROSE[2]], clip=c, bias=0.15)
        a.line([h(-28, 17 + drop), h(-16, 17 + drop)], ROSE[0], t)
        for u in (-29, -25):
            part(a, [h(u, 21 + drop), h(u + 1, 17 + drop)], [2, 1.7], [IV[2], WHITE], 0.2)
    m = a.shape([h(-4, -18), h(8, -16), h(16, -7), h(17, 5), h(11, 16), h(0, 19), h(-11, 17), h(-22, 21), h(-33, 20), h(-40, 12), h(-39, 3), h(-31, -4), h(-20, -8), h(-13, -14)], n=10)
    a.puff(m, COAT, 14, sep=INK, full=True, bias=0.05)
    # 볼의 굽이
    a.tone(a.wedge([h(4, 17), h(9, 9), h(7, 2)], 0.9, 0.5) & m, COAT, -1)
    # 이마에서 볼로 흐른 먹 얼룩
    spot = a.shape([h(8, -20), h(4, -8), h(9, -2), h(10, 6), h(16, 9), h(22, 0), h(18, -14)]) & m
    remap(a, spot, COAT, MUK)
    # 살빛 콧등
    s = a.ell(*h(-36, 11), 13, 13, SNOUT, clip=m, bias=0.15)
    paint(a, grow(s) & ~s & m, IV[2])
    if d.mouth in ("neigh", "grin", "grit"):
        # 드러난 윗니
        lo = 14 if d.mouth != "grit" else 13
        for u in (-32, -28, -24, -20, -16):
            q = a.shape([h(u - 2, lo), h(u + 2, lo), h(u + 1.6, lo + 5.6), h(u - 1.6, lo + 5.6)], False)
            a._sep(q, INK, True)
            paint(a, q, WHITE)
            paint(a, q & (a.xx > a.at(*h(u + 0.6, 0))[0]), IV[3])
    if d.mouth == "smirk":
        a.limb([h(-34, 17), h(-24, 16), h(-14, 13), h(-9, 7)], [0.6] * 4, [INK])
        a.limb([h(-11, 5), h(-8, 7), h(-7, 10)], [0.6] * 3, [INK])
        a.line([h(-24, 18), h(-16, 16)], IV[1], m)
    elif d.mouth in ("shut", "huff"):
        a.limb([h(-35, 17), h(-24, 15), h(-13, 15)], [0.6] * 3, [INK])
    elif d.mouth == "flat":
        a.limb([h(-34, 16), h(-26, 15), h(-19, 17), h(-12, 15.4)], [0.6] * 4, [INK])
    # 콧구멍
    big = 1.35 if d.mouth in ("huff", "neigh") else 1
    for u, v, r in ((-31, 6, 3), (-38.4, 7, 1.7)):
        a.ell(*h(u, v), r * big, 2.6 * big, [INK], rot=-24, clip=m)
        a.line([h(u - r * 0.8, v - 3 * big), h(u + r, v - 3.4 * big)], SKIN[1], m)
    # 눈
    near, far = KEYES[d.eyes]
    p, q = a.at(*h(-1, -3)), a.at(*h(-19.6, -7.4))
    keep = a.stack, a.ang
    a.stack, a.ang = [], 0.0
    face(a, *q, far, KE)
    face(a, *p, near, KE)
    a.stack, a.ang = keep
    # 붓으로 그은 눈썹
    lift = {"calm": (0, 2), "shut": (-1, 1), "glare": (-3, 1), "joy": (4, 4), "wince": (-1, 2), "blank": (2, 5)}[d.eyes]
    a.limb([h(-7, -9 - lift[0]), h(0, -12 - lift[1]), h(7, -11 - lift[1] * 0.6)], [1.1, 2, 0.8], [INK, HAIR[1]], bias=-0.1)
    a.limb([h(-23, -12 - lift[0]), h(-19, -14.6 - lift[1] * 0.8), h(-15, -14 - lift[1] * 0.6)], [0.8, 1.6, 0.7], [INK, HAIR[1]], bias=-0.1)
    king_ear(a, h(8, -14), 76 - d.ears, 21, False)
    # 두 귀 사이에서 흘러내린 앞머리
    w = abs(d.swing) * 0.3 + (3 if d.eyes == "joy" else 0)
    if d.eyes == "calm":
        # 가라앉은 앞머리와 이마 사이로 배경이 점점이 비치지 않게 속을 채운다
        tuft(a, [h(-6, -17), h(-12, -16), h(-17, -13), h(-20, -9)], 3.4, MANE, -0.1)
    for q in ([h(4, -17), h(-4, -23), h(-14, -21 - w), h(-22, -13 - w * 2)], [h(6, -17), h(0, -20), h(-8, -18), h(-14, -9 - w)], [h(6, -16), h(4, -17), h(-2, -15), h(-5, -8)]):
        tuft(a, q, 4, MANE, 0.12)
    a.pop()


def king_tail(a: Rig, d: Pose) -> None:
    """꼬리. 뿌리에 댕기를 매었다"""
    p = d.tail
    n = len(p)
    r = np.interp(np.linspace(0, 1, n), [0, 0.35, 0.7, 1], [4.4, 7.4, 6.6, 1]).tolist()
    for dx, dy, k in ((5, 3, 0.7), (-5, 1, 0.75)):
        part(a, [(x + dx * i / (n - 1), y + dy * i / (n - 1)) for i, (x, y) in enumerate(p)], [v * k for v in r], MANE, 0)
    m = part(a, p, r, MANE, 0.08)
    s = spline([a.at(*q) for q in p], 20)
    for u in (-2.6, 1.4):
        a.stack, keep, ang, a.ang = [], a.stack, a.ang, 0.0
        a.line([(q[0] + u, q[1]) for q in s[len(s) // 4 : -len(s) // 6 : 6]], HAIR[3] if u < 0 else HAIR[0], m)
        a.stack, a.ang = keep, ang
    x, y = p[1]
    for u, c in ((-3.4, 0), (0, 1), (3.4, 2)):
        x0, y0 = p[0]
        t = 1 + u * 0.09
        cx, cy = x0 + (x - x0) * t, y0 + (y - y0) * t
        ang = math.atan2(y - y0, x - x0)
        nx, ny = -math.sin(ang), math.cos(ang)
        part(a, [(cx - nx * 6.4, cy - ny * 6.4), (cx + nx * 6.4, cy + ny * 6.4)], [2, 2], [SAEK_DIM[c], SAEK[c]], 0.1)


def ink_spots(a: Rig, d: Pose, m: np.ndarray) -> None:
    for pts in d.spots:
        q = a.shape(pts) & m
        remap(a, q, COAT, MUK)
        # 튄 먹방울
        x = sum(p[0] for p in pts) / len(pts)
        y = sum(p[1] for p in pts) / len(pts)
        w = max(p[0] for p in pts) - x
        for t, k, r in ((205, 1.35, 1.6), (160, 1.3, 1.1), (330, 1.35, 1.3)):
            remap(a, a.ell(*polar((x, y), t, w * k), r, r, [INK], clip=np.zeros_like(m)) | (np.hypot(a.xx - a.at(*polar((x, y), t, w * k))[0], a.yy - a.at(*polar((x, y), t, w * k))[1]) <= r) & m, COAT, MUK)


def girth(a: Rig, x: float, y0: float, y1: float, clip: np.ndarray) -> None:
    """멍석을 배에 매는 색동 띠. 배의 굽이를 따라 휜다"""
    step = 5.0
    n = int((y1 - y0) / step)
    bow = lambda y: x - 4 * math.sin(math.pi * (y - y0) / (y1 - y0))
    m = a.shape([(bow(y) - 5, y) for y in np.linspace(y0, y1, 9)] + [(bow(y) + 5, y) for y in np.linspace(y1, y0, 9)], False) & clip
    a._sep(m, INK, True)
    for i in range(n + 1):
        y = y0 + i * step
        s = a.shape([(x - 14, y + 1), (x - 4, y - 0.6), (x + 10, y + 0.6), (x + 10, y + step + 0.6), (x - 4, y + step - 0.6), (x - 14, y + step + 1)], False) & m
        c = i % 5
        paint(a, s, SAEK[c] if i < n * 0.62 else SAEK_DIM[c])
        paint(a, s & (a.xx > a.at(bow(y) + 2.6, y)[0]), SAEK_DIM[c])


def king(d: Pose) -> Rig:
    a = Rig(FW, FH)
    a.push(*d.turn)
    king_tail(a, d)
    a.pop()
    big_leg(a, d.fh, None, True)
    big_leg(a, d.ff, None, True)
    a.push(*d.turn)
    body = a.shape(d.body, n=10)
    a.puff(body, COAT, 26, sep=INK, full=True, bias=0.04)
    even_light(a, body)
    a.pop()
    legs = shin = big_leg(a, d.nh, body)
    if not d.lead:
        legs = legs | big_leg(a, d.nf, body)
    a.push(*d.turn)
    ink_spots(a, d, body | legs)
    if d.mat:
        x, y, r = d.mat
        a.push(r, (x, y))
        girth(a, x - 12, y + 6, y + 72, body & ~shin)
        if d.sticks:
            for i, (u, t) in enumerate(((6, 24), (11, 34), (16, 46), (20, 60))):
                yut_piece(a, x + u + 6, y - 14 + i * 2.4, t, 30, i % 2 == 1)
        a.pop()
        mat_roll(a, x, y, r)
    a.pop()
    if d.lead:
        ink_spots(a, replace(d, spots=()), big_leg(a, d.nf, body))
    a.push(*d.turn)
    # 목 앞에서 잘라야 반대쪽으로 돌아간 것으로 보인다. 자르지 않으면 끝이 뭉툭하게 튀어나온다
    m = part(a, d.rope, [3.4] * len(d.rope), CORD, 0.05, clip=grow(grow(body)))
    s = spline([a.at(*p) for p in d.rope], 30)
    a.pop()
    for i in range(8, len(s) - 4, 9):
        (x0, y0), (x1, y1) = s[i - 4], s[i + 4]
        n = math.hypot(x1 - x0, y1 - y0) or 1
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        x, y = s[i]
        paint(a, a.wedge([(x - uy * 4 + ux * 2, y + ux * 4 + uy * 2), (x + uy * 4 - ux * 2, y - ux * 4 - uy * 2)], 0.4, 0.4) & m, RED[1])
    for i, t in enumerate((0.2, 0.46, 0.72)):
        x, y = s[int(t * (len(s) - 1))]
        jingle(a, x, y + 2, d.swing * (1, -0.8, 1.2)[i], (1, 1.16, 1)[i])
    a.push(*d.turn)
    # 정수리 뒤. 비워 두면 흰 목덜미가 혹처럼 머리 뒤로 솟는다
    x, y = d.body[0]
    tuft(a, [(x - 8, y + 6), (x + 2, y - 1), (x + 11 + d.swing * 0.1, y + 2)], 6.4, MANE, 0.05)
    for i, q in enumerate(d.crest):
        # 목덜미에 선 갈기털
        x, y = q[0]
        tuft(a, [(x - 4, y + 3), (x + 1, y - 5), (x + 8 + d.swing * 0.1, y - 5)], 5, MANE, 0.1)
    for i, q in enumerate(d.crest):
        braid(a, q, i * 2)
    king_head(a, d)
    a.pop()
    plug(a, 8)
    return a


STAND = Pose(
    body=((72, 24), (80, 38), (87, 54), (98, 65), (112, 69), (128, 66), (144, 68), (155, 79), (157, 96), (150, 112), (132, 121), (108, 125), (84, 124), (62, 119), (48, 105), (43, 88), (45, 72), (45, 56), (50, 40), (60, 26)),
    head=(55, 39),
    nf=Leg(((65, 104, 15), (60, 128, 9.6), (58, 142, 7.4)), (56, 157)),
    ff=Leg(((80, 110, 13), (82, 130, 8.6), (80, 142, 6.8)), (78, 156)),
    nh=Leg(((139, 98, 21), (138, 116, 15), (149, 131, 9), (145, 143, 7.4)), (143, 157)),
    fh=Leg(((122, 110, 15), (120, 122, 11), (125, 133, 8), (121, 143, 6.8)), (119, 156)),
    tail=((152, 78), (161, 83), (163, 104), (158, 124), (164, 142)),
    crest=(((92, 54), (99, 68), (96, 82), (99, 93)), ((84, 42), (88, 57), (82, 70), (84, 82)), ((74, 30), (75, 44), (67, 57), (67, 72))),
    rope=((41, 78), (46, 93), (60, 103), (78, 102), (93, 90), (99, 68)),
    mat=(127, 57, 0),
    spots=(((134, 76), (148, 74), (160, 84), (160, 100), (150, 108), (142, 98), (130, 94)), ((98, 100), (112, 96), (118, 106), (110, 118), (96, 116))),
)

POSES: dict[str, Pose] = {
    "idle": STAND,
    "breathe": replace(
        STAND, head=(54, 42), eyes="shut", tilt=-3, swing=18,
        tail=((152, 78), (161, 75), (163, 59), (157, 43), (164, 27)),
    ),
    "ready": Pose(
        body=((54, 64), (70, 62), (86, 66), (100, 70), (114, 70), (130, 65), (146, 66), (157, 78), (159, 96), (152, 112), (134, 121), (110, 126), (88, 128), (68, 124), (54, 114), (42, 106), (36, 92), (42, 74)),
        head=(43, 88), tilt=-10, eyes="glare", mouth="huff", ears=-34, swing=-12,
        nf=Leg(((70, 108, 15), (48, 124, 9.6), (34, 134, 7.4)), (24, 146), 34),
        ff=Leg(((84, 112, 13), (84, 131, 8.6), (80, 142, 6.8)), (78, 156)),
        nh=Leg(((141, 97, 21), (140, 116, 15), (152, 131, 9), (149, 143, 7.4)), (147, 157)),
        fh=Leg(((124, 110, 15), (122, 122, 11), (127, 133, 8), (123, 143, 6.8)), (121, 156)),
        tail=((153, 76), (162, 73), (163, 57), (157, 44), (163, 28)),
        crest=(((90, 65), (96, 80), (92, 94), (96, 106)), ((76, 61), (82, 78), (78, 92), (80, 106)), ((62, 62), (68, 78), (64, 94), (66, 108))),
        rope=((37, 98), (48, 109), (64, 114), (82, 108), (96, 94), (100, 70)),
        mat=(126, 57, -3),
        spots=(((136, 74), (150, 72), (162, 82), (162, 98), (152, 106), (144, 96), (132, 92)), ((102, 102), (114, 98), (120, 108), (112, 120), (100, 118))),
    ),
    "strike": Pose(
        body=((58, 40), (74, 46), (90, 56), (106, 60), (122, 56), (138, 50), (152, 54), (160, 68), (158, 86), (146, 100), (126, 110), (104, 118), (84, 120), (66, 114), (52, 104), (44, 88), (42, 70), (46, 52)),
        head=(49, 60), tilt=-6, eyes="glare", mouth="neigh", ears=-30, swing=24, lead=True,
        nf=Leg(((68, 100, 17), (44, 116, 11), (32, 137, 8.4)), (28, 157)),
        ff=Leg(((76, 106, 13), (54, 108, 9), (36, 113, 7)), (18, 124), 56),
        nh=Leg(((144, 80, 21), (142, 102, 15), (156, 122, 9), (156, 141, 7.4)), (155, 157), -8),
        fh=Leg(((128, 94, 15), (126, 112, 11), (134, 127, 8), (132, 142, 6.8)), (131, 156), -8),
        tail=((154, 58), (163, 52), (162, 36), (155, 26), (161, 12)),
        crest=(((92, 56), (101, 46), (103, 34), (111, 26)), ((81, 49), (89, 40), (88, 29), (95, 21)), ((69, 42), (77, 34), (75, 26), (80, 20))),
        rope=((42, 92), (54, 104), (72, 106), (88, 94), (97, 78), (98, 60)),
        mat=(128, 41, -14),
        spots=(((138, 58), (152, 56), (164, 68), (162, 84), (152, 90), (146, 80), (134, 76)), ((98, 92), (112, 88), (118, 98), (108, 112), (94, 110))),
    ),
    "cast": replace(
        STAND,
        body=((52, 38), (66, 44), (82, 56), (98, 66), (112, 69), (128, 66), (144, 68), (155, 79), (157, 96), (150, 112), (132, 121), (108, 125), (84, 124), (62, 119), (46, 106), (38, 90), (34, 74), (36, 58), (42, 44)),
        head=(38, 62), tilt=-24, eyes="joy", mouth="grin", swing=-16, sticks=False, lead=True,
        turn=(30, (138, 100), (-14, 17)),
        nf=Leg(((72, 82, 15), (48, 86, 9.6), (37, 100, 7.4)), (28, 114), 26),
        ff=Leg(((64, 72, 13), (39, 66, 8.6), (26, 72, 6.8)), (15, 78), 58),
        nh=Leg(((124, 112, 21), (112, 126, 15), (130, 139, 9.6), (126, 147, 7.4)), (122, 157)),
        fh=Leg(((136, 118, 15), (142, 130, 11), (154, 139, 8), (151, 147, 6.8)), (148, 156)),
        tail=((152, 86), (164, 91), (165, 76), (157, 62), (160, 46)),
        crest=(((88, 58), (98, 66), (99, 78), (107, 86)), ((76, 50), (87, 58), (86, 70), (93, 80)), ((62, 43), (74, 50), (74, 62), (81, 72))),
        rope=((34, 82), (44, 98), (60, 104), (78, 99), (92, 86), (99, 68)),
    ),
    "hurt": replace(
        STAND,
        body=((92, 26), (92, 42), (92, 56), (100, 66), (112, 69), (128, 66), (144, 68), (155, 79), (157, 96), (150, 112), (132, 121), (108, 125), (84, 124), (62, 119), (48, 105), (45, 88), (53, 71), (60, 55), (65, 38), (74, 24)),
        head=(74, 38), tilt=34, eyes="wince", mouth="yelp", ears=-24, swing=-26,
        nf=Leg(((65, 104, 15), (44, 112, 9.6), (36, 126, 7.4)), (30, 139), 22),
        tail=((152, 78), (161, 81), (163, 66), (156, 54), (163, 38)),
        crest=(((96, 60), (106, 70), (104, 84), (110, 94)), ((94, 46), (108, 52), (110, 66), (118, 72)), ((92, 32), (104, 32), (112, 42), (122, 42))),
        mat=(126, 56, 8),
    ),
}


def fallen() -> Rig:
    """멍석이 풀려 발에 감기고 배를 깔았다"""
    a = Rig(FW, FH)
    d = replace(
        STAND,
        head=(63, 103), tilt=-5, eyes="blank", mouth="flat", ears=-40, swing=0, mat=None,
        tail=((152, 122), (160, 111), (164, 122), (161, 136), (164, 150)),
        body=((76, 84), (90, 86), (102, 98), (116, 102), (130, 100), (146, 104), (157, 116), (161, 132), (156, 148), (140, 157), (106, 158), (84, 157), (68, 150), (60, 136), (60, 118), (66, 98)),
        crest=(((99, 95), (108, 104), (105, 116), (108, 126)), ((91, 88), (98, 100), (93, 114), (95, 124)), ((82, 84), (87, 98), (81, 112), (82, 122))),
        rope=((58, 126), (63, 137), (76, 142), (92, 138), (104, 126), (108, 106)),
        spots=(((142, 106), (152, 108), (163, 122), (163, 136), (153, 136), (147, 124), (140, 118)),),
    )
    king_tail(a, d)
    big_leg(a, Leg(((132, 138, 13), (146, 146, 9), (153, 147, 7)), (163, 147), -80), None, True)
    # 바닥에 길게 풀린 멍석
    m = slab(a, [(4, 157), (8, 152), (30, 150), (120, 149), (150, 151), (158, 157)], MAT, 5, False, 0.15)
    mat_weave(a, m, 80, 154, 78, 5)
    big_leg(a, Leg(((80, 128, 13), (60, 130, 8.6), (44, 132, 7)), (34, 140), 80), None, True)
    body = a.shape(d.body, n=10) & (a.yy < KFOOT)
    a.puff(body, COAT, 24, sep=INK, full=True, bias=0.04)
    even_light(a, body)
    legs = big_leg(a, Leg(((139, 130, 19), (134, 146, 11), (142, 150, 8)), (154, 154), -86), body)
    ink_spots(a, d, body | legs)
    # 등에 남은 말이에서 옆구리로 주르르 풀려 내린 자락
    m = slab(a, [(112, 96), (142, 94), (143, 112), (139, 130), (144, 157), (108, 157), (107, 138), (113, 116)], MAT, 7, True, 0.1)
    straw_ticks(a, m, 104, 98, 148, 158)
    # 양쪽 가장자리를 감친 단과, 배를 넘으며 접힌 그늘
    hem = m & (~np.roll(m, 3, 1) | ~np.roll(m, -3, 1))
    paint(a, hem, RED[2])
    paint(a, hem & (a.yy.astype(int) % 4 == 0), RED[1])
    paint(a, hem & ~np.roll(m, -3, 1), RED[1])
    a.tone(a.wedge([(108, 137), (124, 141), (140, 133)], 1.6, 0.6) & m & ~hem, MAT, -1)
    a.tone(m & ~hem & (a.yy > 151), MAT, -1)
    mat_roll(a, 127, 95, -3, 17, 8)
    big_leg(a, Leg(((86, 134, 14), (62, 145, 9), (42, 146, 7.4)), (24, 153), 86), body)
    # 두 앞발이 멍석에 통째로 말렸다. 말린 끝으로 굽만 삐져나온다
    mat_roll(a, 56, 144, 0, 15, 12)
    big_hoof(a, 28, 139, 74, True)
    hoof_sole(a, 19, 131.4, 6.4, 8, True)
    big_hoof(a, 27, 154, 88, False)
    hoof_sole(a, 16.6, 146.8, 7.6, 9)
    s = part(a, d.rope, [3.4] * len(d.rope), CORD, 0.05, clip=grow(grow(body)))
    paint(a, s & ((a.xx.astype(int) - a.yy.astype(int)) % 8 < 2), RED[1])
    for i, (x, y) in enumerate(((66, 138), (84, 141), (102, 129))):
        jingle(a, x, y - (2 if i < 2 else 0), (20, -10, 14)[i], 0.86)
    for q in d.crest:
        x, y = q[0]
        tuft(a, [(x - 4, y + 3), (x + 1, y - 5), (x + 8, y - 6)], 5, MANE, 0.1)
    for i, q in enumerate(d.crest):
        braid(a, q, i * 2)
    king_head(a, d)
    plug(a, 8)
    # 던지지도 못한 윷가락이 머리 위로 쏟아졌다
    yut_piece(a, 78, 78, 66, 30)
    yut_piece(a, 158, 98, -52, 28, True)
    return a


def puffs(a: Big, spots: Sequence[Joint], ramp: Ramp = (IV[2], IV[3], WHITE)) -> None:
    """한 덩어리로 뭉친 김이나 흙먼지"""
    def draw(c: Rig) -> None:
        for sep in (INK, None):
            for x, y, r in spots:
                c.ell(x, y, r, r * 0.86, ramp, sep=sep, full=True, bias=0.12)

    over(a, draw)


DUST = (DIRT[3], DIRT[4], DIRT[5])


def flourish(a: Big, name: str) -> None:
    if name == "breathe":
        puffs(a, ((8, 62, 3.4), (4, 57, 2.4)))
    elif name == "ready":
        puffs(a, ((6, 112, 3.6), (4, 106, 2.4)))
        puffs(a, ((40, 153, 4), (47, 154, 3), (34, 155, 2)), DUST)
    elif name == "strike":
        # 내리밟은 자리가 갈라지고 흙덩이가 튄다
        puffs(a, ((9, 151, 6), (6, 145, 4), (15, 154, 3.4)), DUST)
        puffs(a, ((46, 152, 5.4), (53, 148, 3.6), (58, 154, 3)), DUST)

        def clods(c: Rig) -> None:
            for x, y, r in ((5, 132, 2.2), (16, 137, 1.6), (56, 134, 2.4), (64, 142, 1.7), (50, 124, 1.5)):
                blob(c, x, y, r, r * 0.9, [DIRT[1], DIRT[2], DIRT[3]], bias=0.1)

        over(a, clods)
        streak(a, [[(20, 24), (12, 38), (8, 54), (7, 66)], [(27, 16), (23, 21)], [(14, 46), (13, 58)]])
    elif name == "cast":
        def fly(c: Rig) -> None:
            for x, y, r, back in ((17, 14, 58, False), (98, 11, -62, True), (124, 24, 26, False), (158, 32, -46, True)):
                yut_piece(c, x, y, r, 28, back)
        over(a, fly)
        star(a, (140, 6), (4, 34))
        streak(a, [[(14, 26), (15, 31)], [(20, 23), (22, 27)], [(116, 42), (114, 48)], [(150, 48), (148, 54)]])
    elif name == "hurt":
        star(a, (28, 20), (44, 8))
        streak(a, [[(18, 84), (12, 80)], [(20, 96), (13, 97)], [(24, 74), (20, 68)]])


def yuthorse(name: str) -> Big:
    a = finish(fallen() if name == "upset" else king(POSES[name]), KFOOT)
    flourish(a, name)
    return a


# ================================================================ 노리개
def charm() -> Cv:
    """색동 댕기를 맨 말방울. 24x24"""
    a = Rig(24, 24)
    # 색동 댕기 두 자락
    for s, order in ((-1, (1, 2, 3, 0, 4)), (1, (3, 4, 1, 2, 0))):
        m = slab(a, [(11.5 + s * 1, 4), (11.5 + s * 6, 5.6), (11.5 + s * 9.6, 10), (11.5 + s * 10, 17.4), (11.5 + s * 8.2, 15.4), (11.5 + s * 6, 17.4), (11.5 + s * 5.6, 11), (11.5 + s * 2, 8)], [IV[2], IV[3]], 3, False)
        t = np.hypot((a.xx - 11.5) * 0.9, a.yy - 5)
        for i, c in enumerate(order):
            q = m & (t >= 2.6 + i * 2.5) & ((t < 5.1 + i * 2.5) | (i == 4))
            paint(a, q, SAEK[c])
            paint(a, q & (np.roll(~m, -1, 1) | np.roll(~m, -1, 0)), SAEK_DIM[c])
    m = blob(a, 11.5, 14.4, 6.8, 6.6, BRASS, bias=0.08)
    a.line([(4, 14), (19, 14)], BRASS[0], m)
    a.line([(4, 15), (19, 15)], BRASS[3], m)
    a.cv.grid(10, 16, [".kk.", "kkkk", ".kk.", ".kk."], LG)
    a.px([(8, 10), (9, 10), (8, 11), (7, 11)], WHITE)
    # 고를 낸 매듭
    for s, c in ((-1, 0), (1, 2)):
        blob(a, 11.5 + s * 3.6, 4.4, 3.4, 2.6, [SAEK_DIM[c], SAEK[c]], s * 20, 0.15)
    blob(a, 11.5, 5, 1.9, 2.2, [BRASS[2], BRASS[3]], bias=0.1)
    return a.outline().cv


# ================================================================ 검사와 저장
def check_king(name: str, a: Big) -> None:
    """boss_kit의 검사는 바닥선이 109로 정해져 있어 이 칸의 바닥으로 다시 본다"""
    px = np.array(a.cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    low = int(np.nonzero(px[:, :, 3])[0].max())
    assert low == KFOOT, f"{name}: 발바닥 y={low}, 기대 {KFOOT}"


def show(out: Path, mobs: Image.Image, big: Image.Image) -> None:
    """풀밭과 굴 바탕에 모아 본다"""
    one = Image.new("RGBA", (FW * 4, 250 + FH * 2), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 4))
    one.alpha_composite(charm().im, (260, 20))
    one.alpha_composite(big.crop((0, 0, FW * 4, FH)), (0, 250))
    one.alpha_composite(big.crop((FW * 4, 0, FW * 7, FH)), (0, 250 + FH))
    for name, bg in (("field", "#606c3c"), ("cave", "#30281f")):
        preview(one, out / f"yutfield_{name}.png", 3, bg)
        preview(one, out / f"yutfield_{name}_1x.png", 1, bg)
    dark = np.array(one)
    dark[dark[:, :, 3] > 0] = rgba(INK)
    preview(Image.fromarray(dark, "RGBA"), out / "silhouette.png", 2, "#ccc4b4")


def main() -> None:
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        check(name, sheet([row], 48, 48))
        rows.append(row)
    mobs = sheet(rows, 48, 48)
    kings = [yuthorse(n) for n in COLS]
    for n, a in zip(COLS, kings):
        check_king(f"yuthorse {n}", a)
    big = sheet([[a.cv for a in kings]], FW, FH)
    for im in (big, charm().im):
        assert not off_palette(im), off_palette(im)
    top = int(np.nonzero(np.array(kings[0].cv.im)[:, :, 3])[0].min())
    save(mobs, "mobs_yutfield.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_yuthorse.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(COLS)}],
    })
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), mobs, big)


if __name__ == "__main__":
    main()
