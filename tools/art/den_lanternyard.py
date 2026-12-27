"""곁 사냥터 "연등 마당": 연등아기, 맹꽁이, 돌사자, 돌거북과 탑지기 해태, 염주 노리개.

실행: python3 tools/art/den_lanternyard.py [--preview 폴더]
결과: public/assets/mobs_lanternyard.png/json(48x48, 다섯 칸씩 한 줄에 한 종),
      public/assets/boss_haetae.png/json(한 줄 일곱 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, polar
from den_chestnut import local
from den_deerwood import Wide
from den_pinepass import dash, over, star
from mob_kit import WHITE, Pt, Ramp, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, ROCK = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["rock"]
RED, FOX, ROSE, BRASS, STEEL, FIRE = P["red"], P["fox"], P["rose"], P["brass"], P["steel"], P["fire"]
BLUE, TEAL, LEAF, HEAL, NIGHT = P["blue"], P["teal"], P["leaf"], P["heal"], P["night"]
GLOW = P["glow"][0]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄
MOSS = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]


# ---------------------------------------------------------------- 함께 쓰는 것
def curl(a: Big, x: float, y: float, r: float, ramp: Ramp, turn: float = 0, s: int = 1, line: str | None = None) -> None:
    """소용돌이로 말린 털 한 송이. s는 감기는 쪽"""
    m = a.ell(x, y, r, r, ramp, sep=INK, full=True, bias=0.16)
    if r < 5:
        # 작은 송이는 곡선으로 그으면 뭉개진다. 한 점씩 찍는다
        rows = [".ddd.", "d...d", "d.d.d", "d.dd.", ".d..."]
        k = int(turn // 90) % 4
        for _ in range(k):
            rows = ["".join(c) for c in zip(*rows[::-1])]
        if s < 0:
            rows = [row[::-1] for row in rows]
        face(a, x, y, rows, {"d": line or ramp[0]})
        return
    q = [polar((x, y), turn + s * t * 470, r * (0.72 - 0.62 * t)) for t in np.linspace(0, 1, 40)]
    a.line(q, line or ramp[0], m)


def moss(a: Big, x: float, y: float, w: float, m: np.ndarray) -> None:
    """위에 앉은 이끼. 아래로 몇 가닥 흘러내린다"""
    a.ell(x, y, w, max(1.3, w * 0.36), MOSS[1:], clip=m, bias=0.1)
    for u, v in ((-0.55, 1.6), (0.1, 2.4), (0.6, 1.4)):
        a.limb([(x + u * w, y), (x + u * w, y + v)], [0.8, 0.5], [MOSS[1], MOSS[2]], clip=m)


def flecks(a: Big, pts: Sequence[tuple[int, int]], c: str, m: np.ndarray) -> None:
    """돌에 박힌 알갱이"""
    for x, y in pts:
        i, j = a.ip(x, y)
        if 0 <= i < a.w and 0 <= j < a.h and m[j, i]:
            a.cv.px(i, j, c)


# ---------------------------------------------------------------- 연등아기
PETAL = [ROSE[1], ROSE[2], ROSE[2], GLOW]
PETAL_FAR = [ROSE[1], ROSE[1], ROSE[2], P["skin"][3]]
LAMP = [FIRE[3], FIRE[4], FIRE[4], WHITE]
PADS = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
BABY = {"k": INK, "w": WHITE, "p": RED[3], "m": RED[0], "t": ROSE[2], "o": FIRE[2], "b": BLUE[3]}
BABY_FACE = [
    ".kk...kk.",
    "kwkk.kwkk",
    "kkkk.kkkk",
    ".kk...kk.",
    "pp.k.k.pp",
    "p...k...p",
]
BABY_BLINK = [
    ".........",
    ".........",
    "k..k.k..k",
    ".kk...kk.",
    "pp.k.k.pp",
    "p...k...p",
]
BABY_PEEK = [
    "kk.....kk",
    ".kkk.kkk.",
    "kwkk.kwkk",
    "kkkk.kkkk",
    ".kk...kk.",
    "pp.kkk.pp",
]
BABY_SHINE = [
    "kk.....kk",
    "..kk.kk..",
    "kk.....kk",
    "p.kkkkk.p",
    "ppkmmmkpp",
    "..kmtmk..",
    "...kkk...",
]
BABY_HURT = [
    "kk.....kk",
    ".kk...kk.",
    "kk.....kk",
    ".........",
    "..kkkk...",
    ".kmttmk..",
    "..kkkk.b.",
]


def petal(a: Big, x: float, y: float, deg: float, ln: float, w: float, ramp: Ramp = PETAL) -> None:
    """꽃잎 한 장. 끝이 뾰족하고 짙다"""
    def s(f: float, q: float) -> Pt:
        u, v = polar((0, 0), deg, 1)
        return (x + u * ln * f - v * w * q, y + v * ln * f + u * w * q)

    m = a.puff(a.shape([s(0, -0.5), s(0.3, -0.94), s(0.52, -0.9), s(0.78, -0.36), s(1.06, 0), s(0.78, 0.36), s(0.52, 0.9), s(0.3, 0.94), s(0, 0.5)], False), ramp, max(2.4, w), sep=INK, full=True, bias=0.12)
    tx, ty = a.at(*s(1, 0))
    near = np.hypot(a.xx - tx, a.yy - ty)
    paint(a, m & (near < ln * 0.24), ROSE[1])


def lamp_flame(a: Big, x: float, y: float, h: float, lean: float = 0) -> None:
    """정수리에서 타는 촛불"""
    for c, k in ((FIRE[1], 1.0), (FIRE[2], 0.8), (FIRE[3], 0.56), (FIRE[4], 0.32)):
        q = [(x, y), (x - lean * 0.2, y - h * 0.4 * k), (x + lean * k, y - h * k)]
        a.limb(q, [h * 0.3 * k, h * 0.26 * k, 0.5], [c], sep=INK if k == 1 else None, full=True)


def tag(a: Big, x: float, y: float, sway: float) -> None:
    """꽃잎 끝에 매단 소원 꼬리표. 글자는 없고 끝이 제비 꼬리로 갈렸다. (x, y)는 매단 자리"""
    u = sway * 0.3
    a.limb([(x, y), (x + u, y + 2.4)], [0.6, 0.6], [RED[2]], sep=INK, full=True)
    m = a.poly([(x - 2 + u, y + 3), (x + 2 + u, y + 3), (x + 2 + sway, y + 11), (x + sway, y + 9), (x - 2 + sway, y + 11)], IV[3], sep=INK, full=True)
    a.line([(x + 2 + u, y + 3), (x + 2 + sway, y + 11)], IV[2], m)
    a.line([(x - 2 + u, y + 4), (x + 2 + u, y + 4)], ROSE[2], m)


def lotus_skirt(a: Big, x: float, y: float, w: float, h: float, ph: float = 0) -> None:
    """물결진 연잎 치마"""
    top, low = [], []
    n = 12
    for i in range(n + 1):
        t = i / n
        u = (t * 2 - 1)
        low.append((x + u * w, y + h - abs(u) ** 2.2 * h * 0.55 + (0.9 if i % 2 else -0.6)))
    top = [(x + w * 0.42, y), (x - w * 0.42, y)]
    m = a.puff(a.shape([*top, *low], False), PADS, 5, sep=INK, full=True, bias=0.12)
    for u in (-0.62, -0.2, 0.24, 0.66):
        a.line([(x + u * w * 0.4, y + 1), (x + (u + ph) * w * 0.94, y + h)], LEAF[1], m)


def tiny_leg(a: Big, hip: Pt, at: Pt, toe: float = -2) -> None:
    a.limb([hip, at], [1.6, 1.5], [FOX[3], GLOW], sep=INK, full=True)
    a.limb([at, (at[0] + toe, at[1] + 0.2)], [1.6, 1.5], PETAL[:3], sep=INK, full=True, bias=0.2)


def lotuslamp(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        tiny_leg(a, (19, 40), (18, 43.2))
        tiny_leg(a, (28, 40), (28, 43.2))
        lotus_skirt(a, 23.4, 35 + b * 0.6, 12.6 + b * 0.6, 7, b * 0.08)
        # 뒤에 둘러선 꽃잎. 숨을 쉬면 벌어진다
        for d in ((14, 166) if not b else (4, 176)):
            petal(a, 23.4, 31 + b, d, 16, 4.6, PETAL_FAR)
        for d in ((46, 134) if not b else (36, 144)):
            petal(a, 23.4, 31 + b, d, 16.4, 5, PETAL_FAR)
        petal(a, 23.4, 29 + b, 90, 12, 5, PETAL_FAR)
        a.ell(23, 28.4 + b, 7.6, 6.6, LAMP, sep=INK, full=True, bias=-0.04)
        lamp_flame(a, 23.4, 22 + b, 6.6 if not b else 6, -2 if not b else 2.4)
        face(a, 22, 28 + b, BABY_BLINK if b else BABY_FACE, BABY)
        for d in ((158, 22) if not b else (166, 14)):
            petal(a, 23.4, 38 + b * 0.6, d, 12, 3.6)
        for d in (138, 42):
            petal(a, 23.4, 39.8 + b * 0.6, d, 9, 3)
        petal(a, 23.4, 41.4 + b * 0.6, 90, 6, 3.4)
        tag(a, 39, 28 + b * 4, 3 if b else 0)
    elif f == 2:
        # 꽃잎을 꼭 오므린 봉오리. 틈으로 눈과 빛이 샌다
        tiny_leg(a, (20, 41), (17, 43.2))
        tiny_leg(a, (28, 41), (30, 43.2))
        lotus_skirt(a, 24, 37, 14, 5.6)
        petal(a, 24, 38, 90, 23, 7, PETAL_FAR)
        petal(a, 18.6, 40, 79, 20, 5.4)
        petal(a, 29.4, 40, 101, 20, 5.4)
        a.ell(24, 30.6, 7.6, 5.8, LAMP, sep=INK, full=True, bias=0.04)
        petal(a, 14.4, 40, 100, 14, 3.4)
        petal(a, 33.6, 40, 80, 14, 3.4)
        petal(a, 19, 42, 112, 8, 3.4)
        petal(a, 29, 42, 68, 8, 3.4)
        petal(a, 24, 42.6, 90, 7, 3.8)
        face(a, 24, 30, BABY_PEEK, BABY)
        tag(a, 38, 27, -1)
    elif f == 3:
        # 온몸을 내밀며 활짝 피어 빛을 뿜는다
        tiny_leg(a, (28, 37), (32, 42.8), 2.4)
        tiny_leg(a, (31, 34), (37, 38), 2.4)
        a.pose(-18, (28, 34))
        lotus_skirt(a, 29, 33, 10, 6)
        a.pose()
        tag(a, 38, 22, 5)
        cx, cy = 20, 26
        for i in range(7):
            t = 116 + i * 360 / 7
            petal(a, *polar((cx, cy), t, 4), t, 14.4, 6, PETAL_FAR)
        for i in range(7):
            t = 90 + i * 360 / 7
            petal(a, *polar((cx, cy), t, 3), t, 11.6, 5)
        a.ell(cx, cy, 8, 7.4, LAMP, sep=INK, full=True, bias=0.3)
        face(a, cx, cy + 0.6, BABY_SHINE, BABY)
    else:
        # 불이 훅 꺼지고 꽃잎이 축 처졌다
        tiny_leg(a, (22, 40), (16, 41.4), -2)
        tiny_leg(a, (29, 40), (31, 43.2), 2)
        tag(a, 38, 34, 4)
        a.pose(10, (26, 40))
        lotus_skirt(a, 25, 35, 12.6, 7)
        petal(a, 25, 30, 62, 15, 4.8, PETAL_FAR)
        petal(a, 24, 30, 122, 14, 4.6, PETAL_FAR)
        for d in (-20, 200):
            petal(a, 25, 31, d, 14, 4.4, PETAL_FAR)
        a.ell(24, 28.6, 7.6, 7, [PAPER[1], PAPER[3], GLOW, WHITE], sep=INK, full=True, bias=0.08)
        face(a, 23.6, 29.4, BABY_HURT, BABY)
        for d in (200, -20):
            petal(a, 25, 37, d, 12, 3.4)
        petal(a, 25, 35, 270, 8, 4)
        a.limb([(24.4, 21.4), (25, 19)], [0.7, 0.6], [HAIR[2]], sep=INK, full=True)
        a.pose()
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [(8, 21, 4, 18), (24, 9, 24, 5), (37, 18, 41, 15)], FIRE[4])
    elif f == 3:
        # 꽃잎 사이로 뻗는 빛살. 꽃잎 끝에 닿으면 더듬이로 보인다
        dash(a, [(20, 1, 20, 3), (5, 8, 8, 11), (35, 8, 32, 11), (2, 41, 5, 38), (39, 13, 43, 10)], FIRE[4], 0.8)
    elif f == 4:
        def loose(c: Big) -> None:
            # 꺼진 심지의 연기와 떨어진 꽃잎
            for x, y, r in ((29, 13, 2.6), (32, 8, 2), (30, 4, 1.4)):
                c.ell(x, y, r, r * 0.9, [IV[1], IV[2], IV[3]], sep=INK, full=True)
            petal(c, 5, 27, 60, 7, 2.4)
        over(a, loose)
    return a


# ---------------------------------------------------------------- 맹꽁이
TOAD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
CROWN = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
ROBE = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
BELLY = [PAPER[1], PAPER[3], GLOW, WHITE]
MOK = [LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
NOVICE = {"k": INK, "w": WHITE, "l": PAPER[3], "d": BRASS[0], "p": RED[3], "m": RED[0], "t": ROSE[1], "T": ROSE[2], "b": BLUE[3]}
# 툭 튀어나온 두 눈. 머리 위로 솟아 개구리붙이인 것을 알린다
NOV_EYE = {
    "calm": ["......", "llllll", "kkkkkk", "wkkwww", "wkkwww", ".wwww."],
    "pray": ["......", "llllll", "llllll", "kllllk", ".kkkk.", "......"],
    "mad": ["......", "kk....", "wkkkk.", "wkkwwk", "wkkwww", ".wwww."],
    "mad2": ["......", "....kk", ".kkkkw", "kwkkww", "wwkkww", ".wwww."],
    "dizzy": [".kkkk.", "k....k", "k.kk.k", "k.k..k", "k..kk.", ".k...."],
}
NOV_MOUTH = {
    "calm": [
        ".......k.k........", "pp..............pp", ".k..............k.", "..kk..........kk..", "....kkkkkkkkkk....",
    ],
    "pray": [
        ".......k.k........", "pp..............pp", ".k....kkkkkk....k.", "..kkkkkmmmmkkkkk..", "......kttttk......", ".......kkkk.......",
    ],
    "puff": [".......k.k........", "..................", "........kk........", ".......kmmk.......", "........kk........"],
    "bump": [
        ".......k.k........", "pk..............kp", ".kkkkkkkkkkkkkkkk.", ".kmmmmmmmmmmmmmmk.", "..kmmtTTTTTTtmmk..", "...kkkTTTTTTkkk...", "......kkkkkk......",
    ],
    "hurt": [
        ".......k.k........", "pk.....kkkk....kp.", ".kkkkkkmmmmkkkkk..", "...kmmTTTTTTmmk...", "....kkkTTTTkkk....", ".......TTTT.......", ".......kTTk.......", "........kk........",
    ],
}


MOKTAK = [
    "..hhoo...",
    ".hhooood.",
    "hoooooodd",
    "ookkkkkod",
    "ollllllkd",
    ".ooooodd.",
    "..dddd...",
]


def moktak(a: Big, x: float, y: float, rot: float = 0) -> None:
    """작은 목탁. 앞에 가로로 트인 입이 있고 뒤에 손잡이가 달렸다"""
    a.pose(rot, (x, y))
    a.limb([(x + 3, y + 1), (x + 7, y + 2)], [1.4, 1.2], MOK[:3], sep=INK, full=True)
    a.pose()
    m = np.zeros((a.h, a.w), bool)
    for j, row in enumerate(MOKTAK):
        for i, ch in enumerate(row):
            px, py = round(x) - 4 + i, round(y) - 3 + j
            if ch != "." and 0 <= px < a.w and 0 <= py < a.h:
                m[py, px] = True
    a._sep(m, INK, True)
    a.cv.grid(round(x) - 4, round(y) - 3, MOKTAK, {"h": FOX[3], "o": MOK[3], "d": MOK[1], "l": MOK[2], "k": INK})


def beater(a: Big, p: Pt, q: Pt) -> None:
    """목탁채. q가 치는 쪽"""
    a.limb([p, q], [0.8, 0.8], [LACQ[3], LACQ[4]], sep=INK, full=True)
    a.ell(*q, 1.8, 1.7, MOK[1:], sep=INK, full=True, bias=0.2)


def webbed(a: Big, x: float, y: float, k: float = 1, ramp: Ramp = TOAD) -> None:
    """짧고 넓적한 발"""
    for dx in (2.4, -0.6, -3.6):
        a.ell(x + dx * k, y, 2.1 * k, 1.5 * k, ramp[1:], sep=INK, full=True, bias=0.1)


def palm(a: Big, x: float, y: float, r: float = 2.3, ramp: Ramp = TOAD) -> None:
    a.ell(x, y, r, r * 0.92, ramp[1:], sep=INK, full=True, bias=0.1)


def cuffed(a: Big, pts: Sequence[Pt], r: Sequence[float], ramp: Ramp = ROBE) -> None:
    """승복 소매"""
    a.limb(pts, r, ramp, sep=INK, full=True, bias=0.05)


def novice_head(a: Big, x: float, y: float, eye: str, mouth_: str, rot: float = 0) -> None:
    """넓적한 얼굴에 파르라니 깎은 정수리. 두 눈은 정수리 양옆에 솟았다"""
    a.pose(rot, (x, y))
    m = a.ell(x, y, 14.4, 8.8, TOAD, sep=INK, full=True, bias=0.1)
    a.ell(x + 0.6, y - 8, 9, 5, CROWN, clip=m, bias=0.1)
    a.ell(x - 1, y + 8.8, 10, 3.6, [PAPER[2], PAPER[3], GLOW], clip=m, bias=0.2)
    # 등에서 이어진 얼룩
    for u, v, r in ((11, -2.4, 2.2), (12.6, 2, 1.5), (8.6, 5, 1.4)):
        a.ell(x + u, y + v, r, r * 0.8, [BRASS[0]], clip=m)
    spots = [a.at(x - 7.6, y - 6), a.at(x + 6.6, y - 6.4)]
    q = a.at(x - 1, y + 3.4)
    a.pose()
    for i, (cx, cy) in enumerate(spots):
        a.ell(cx, cy, 4.9, 4.7, TOAD, sep=INK, full=True, bias=0.16)
        rows = NOV_EYE["mad2" if eye == "mad" and i == 0 else eye]
        face(a, cx - 0.4, cy + 0.4, rows, NOVICE)
    a.px([(spots[0][0] + 6, spots[0][1] - 2), (spots[0][0] + 7, spots[0][1] - 2)], WHITE)
    rows = NOV_MOUTH[mouth_]
    face(a, q[0], q[1] + (len(rows) - 5) * 0.5, rows, NOVICE)


def robe(a: Big, x: float, y: float, rx: float, ry: float, rot: float = 0) -> np.ndarray:
    """배에서 터질 듯 벌어진 승복. 깃은 희고 배꼽께에 기운 자국이 있다"""
    m = a.ell(x, y, rx, ry, ROBE, rot=rot, sep=INK, full=True, bias=0.06)
    a.pose(rot, (x, y))
    a.line([(x - rx * 0.62, y - ry), (x - rx * 0.1, y + ry * 0.1), (x - rx * 0.2, y + ry)], INK, m)
    for k in (0, 1):
        a.line([(x - rx * 0.62 + k - 2, y - ry), (x - rx * 0.1 + k - 2, y + ry * 0.1)], IV[3] if k else IV[2], m)
        a.line([(x + rx * 0.56 + k, y - ry), (x - rx * 0.1 + k, y + ry * 0.1)], IV[3] if k == 0 else IV[2], m)
    a.pose()
    return m


def patch(a: Big, x: int, y: int) -> None:
    """누덕누덕 기운 자리"""
    a.cv.grid(x, y, ["s.s.s", ".bbb.", "sbbbs", ".bbb.", "s.s.s"], {"s": IV[2], "b": NIGHT[3]})


def kaloula(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        webbed(a, 15, 43)
        webbed(a, 34, 43)
        cuffed(a, [(12, 33 + b), (9, 36 + b), (11, 38 + b)], [3, 3, 2.6], ROBE[:3])
        robe(a, 25, 34.6 + b * 0.5, 16.6 + b * 0.8, 8.8 - b * 0.4)
        novice_head(a, 23.4, 23 + b * 1.6, "pray" if b else "calm", "pray" if b else "calm")
        # 왼손에 목탁, 오른손에 채. 숨을 고를 때마다 한 번 두드린다
        moktak(a, 7, 35.6 + b)
        palm(a, 11.4, 39 + b)
        cuffed(a, [(37, 32 + b), (34, 38 + b), (28, 38.4)], [3.4, 3.4, 2.8])
        patch(a, 34, 32 + b)
        beater(a, (24.6, 38), (12.4, 32.4) if b else (17, 29.6))
        palm(a, 24.6, 38.4)
    elif f == 2:
        # 온몸이 풍선처럼 부푼다
        webbed(a, 13, 43)
        webbed(a, 36, 43)
        m = robe(a, 25, 34.6, 19, 9.4)
        a.ell(23, 37, 11, 7, BELLY, sep=INK, full=True, bias=0.1, clip=m)
        a.px([(20, 38), (20, 39)], DIRT[2])
        # 볼은 얼굴과 같은 빛깔에 입 높이로 붙어야 가슴으로 보이지 않는다
        novice_head(a, 24, 24.6, "mad", "puff")
        for x, s in ((11.4, -1), (35.4, 1)):
            a.ell(x, 27, 7.4, 6.2, TOAD, sep=INK, full=True, bias=0.2)
            a.ell(x + s * 1.4, 28.6, 2.6, 1.8, [RED[3]])
        cuffed(a, [(39, 32), (43, 35), (41, 38)], [3, 3, 2.6])
        beater(a, (40, 38), (45, 30))
        palm(a, 40, 38.6)
        cuffed(a, [(9, 35), (5.6, 38)], [3, 2.6], ROBE[:3])
        moktak(a, 6, 40, 20)
    elif f == 3:
        # 배를 앞세워 날아든다
        webbed(a, 35, 43, 1.1)
        a.limb([(31, 36), (36, 40)], [3.4, 2.6], ROBE, sep=INK, full=True)
        a.limb([(22, 38), (15, 42)], [3, 2.2], ROBE[:3], sep=INK, full=True)
        webbed(a, 12.6, 42.4)
        cuffed(a, [(34, 24), (40, 21), (42, 16)], [3.4, 3.2, 2.6])
        m = robe(a, 25, 29.4, 16, 12, 14)
        a.ell(16.4, 30.4, 14, 11, BELLY, sep=INK, full=True, bias=0.06)
        a.px([(10, 32), (10, 33), (11, 34)], DIRT[2])
        novice_head(a, 27.4, 16, "mad", "bump", 8)
        beater(a, (42, 15), (45, 7))
        palm(a, 42, 14.6)
        cuffed(a, [(32, 28), (37, 32), (42, 31)], [3.2, 3, 2.6])
        moktak(a, 42, 27, 130)
    else:
        # 엉덩방아를 찧고 목탁을 머리에 얹었다
        a.limb([(20, 38), (11, 39)], [3.4, 2.6], ROBE, sep=INK, full=True)
        a.limb([(30, 38), (37, 41)], [3.4, 2.6], ROBE[:3], sep=INK, full=True)
        for x, y, d in ((8, 36, 0), (39.6, 41, 0)):
            for u, v in ((-1.4, -2), (-2.4, 0.4), (-1.2, 2.6)):
                a.ell(x + (u if x < 24 else -u), y + v, 2, 1.7, TOAD[1:], sep=INK, full=True)
        robe(a, 25, 36, 15, 8.4)
        patch(a, 30, 37)
        cuffed(a, [(12, 32), (6, 29), (5, 24)], [3, 2.8, 2.4], ROBE[:3])
        palm(a, 5, 21.6)
        cuffed(a, [(37, 32), (42, 29), (43, 24)], [3.2, 3, 2.6])
        palm(a, 43, 21.6)
        novice_head(a, 24, 26, "dizzy", "hurt", 4)
        a.ell(24, 15.6, 3.6, 2.6, [ROSE[1], ROSE[2], GLOW], sep=INK, full=True)
        moktak(a, 23, 10, -14)
    a = finish(a, FOOT)
    if f == 1:
        dash(a, [(4, 28, 2, 25), (7, 27, 7, 24)], FOX[3])
    elif f == 2:
        dash(a, [(6, 19, 3, 16), (42, 18, 45, 15), (24, 11, 24, 8)])
    elif f == 3:
        dash(a, [(37, 37, 45, 37), (40, 41, 46, 41)])
        dash(a, [(5, 17, 3, 14), (4, 42, 2, 44)], BRASS[3])
    elif f == 4:
        star(a, 8, 11)
        star(a, 39, 10)
    return a


# ---------------------------------------------------------------- 돌사자
GRAN = [IV[0], IV[1], IV[2], IV[3]]
GRAN_FAR = [ROCK[2], IV[0], IV[1]]
CURLS = [ROCK[3], ROCK[4], ROCK[5], IV[2]]
SASH = [RED[0], RED[1], RED[2], RED[3]]
LION = {"k": INK, "w": WHITE, "m": RED[0], "t": ROSE[1], "T": ROSE[2], "n": IV[0], "N": IV[2]}
# 허리가 아파 팔자로 처진 눈썹과 납작한 돌코
LION_FACE = [
    "...kk....kk....",
    ".kkk......kkk..",
    "kwwwwk..kwwwwk.",
    "kwkkwk..kwkkwk.",
    ".kkkk....kkkk..",
    "....kkkkk......",
    "...kNnnnnk.....",
    "....kkkkk......",
    ".k.........k...",
    "..kkkkkkkkk....",
    "...kwk.kwk.....",
]
LION_BLINK = [
    "...kk....kk....",
    ".kkk......kkk..",
    "...............",
    "kkkkkk..kkkkkk.",
    ".kkkk....kkkk..",
    "....kkkkk......",
    "...kNnnnnk.....",
    "....kkkkk......",
    ".....kkkk......",
    "....kmmmmk.....",
    ".....kkkk......",
]
LION_GRIT = [
    "kkk........kkk.",
    "kkkkkk..kkkkkk.",
    "kwwkkk..kkkwwk.",
    "kwkkwk..kwkkwk.",
    ".kkkk....kkkk..",
    "....kkkkk......",
    "...kNnnnnk.....",
    ".kkkkkkkkkkkk..",
    ".kwwkwwkwwkwk..",
    ".kwwkwwkwwkwk..",
    "..kkkkkkkkkk...",
]
LION_ROAR = [
    "kkk........kkk.",
    "kkkkkk..kkkkkk.",
    "kwwkkk..kkkwwk.",
    "kwkkwk..kwkkwk.",
    ".kkkkkkkkkkkk..",
    "...kNnnnnk.....",
    ".kkkkkkkkkkkk..",
    ".kwwkmmmmkwwk..",
    ".kwkmtTTtmkwk..",
    "..kmtTTTTtmk...",
    "..kkkkkkkkkk...",
]
LION_HURT = [
    "...............",
    "kkk.......kkk..",
    "..kkk...kkk....",
    "kkk.......kkk..",
    "....kkkkk......",
    "...kNnnnnk.....",
    "..kkkkkkkkkk...",
    ".kmmmmmmmmmmk..",
    ".kmmtTTTTtmk...",
    "..kkkTTTTkk....",
    ".....kTTk......",
    "......kk.......",
]


def ring_pad(a: Big, x: float, y: float, rot: float = 0) -> None:
    """탑을 이던 짚 똬리"""
    a.pose(rot, (x, y))
    m = a.ell(x, y, 7.4, 2.9, [PAPER[0], PAPER[1], PAPER[2], PAPER[3]], sep=INK, full=True, bias=0.05)
    for i in (-5, -2, 1, 4):
        a.line([(x + i + 1.4, y - 2.6), (x + i - 0.6, y + 2.6)], PAPER[0], m)
    a.ell(x, y - 1, 3, 1, [DIRT[0]], clip=m)
    a.pose()


def lion_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, pad: bool = True) -> None:
    """소라처럼 말린 돌 갈기가 얼굴을 두른다. pad는 머리에 얹은 똬리"""
    a.pose(rot, (x, y))
    items = ((9, 8.6, 3.8), (12.6, 2.4, 4), (12, -4.6, 4))
    for i, (u, v, r) in enumerate(items):
        curl(a, x + u, y + v, r, CURLS, 90 * i, 1 if i % 2 else -1, ROCK[2])
    a.ell(x, y, 9.8, 8.8, GRAN, sep=INK, full=True, bias=0.16)
    a.ell(x - 2, y + 4.4, 7.6, 4.8, GRAN[1:], bias=0.22)
    # 이마를 덮은 송이들
    for i, (u, v, r) in enumerate(((8, -8.4, 4), (-7.4, -7.8, 3.6), (0.6, -9.6, 4.2))):
        # 똬리가 날아가면 눌렸던 앞머리가 들린다
        curl(a, x + u, y + v - (0 if pad else 2), r, CURLS, 90 * i, 1 if i % 2 else -1, ROCK[2])
    moss(a, x + 11, y - 8, 4, a._alpha())
    if pad:
        ring_pad(a, x + 0.6, y - 14)
    a.pose()
    face(a, x - 1, y + 1.6, rows, LION)


def stone_paw(a: Big, x: float, y: float, r: float = 3.6, ramp: Ramp = GRAN) -> None:
    """발가락 셋이 새겨진 발. y는 발바닥"""
    a.ell(x, y - r * 0.6, r * 1.25, r * 0.86, ramp, sep=INK, full=True, bias=0.12)
    for u in (-0.5, 0.2):
        a.line([(x + u * r, y - r * 0.5), (x + u * r, y)], IV[0] if ramp is GRAN else ROCK[1])


def stone_limb(a: Big, pts: Sequence[Pt], r: Sequence[float], ramp: Ramp = GRAN) -> np.ndarray:
    return a.limb(pts, r, ramp, sep=INK, full=True, bias=0.06)


def girdle(a: Big, pts: Sequence[Pt], m: np.ndarray, w: float = 2.5) -> None:
    """아픈 허리를 동여맨 붉은 천"""
    q = a.limb(pts, [w] * len(pts), SASH, clip=m, sep=INK, full=True, bias=0.08)
    a.line(pts, RED[1], q)


def bob_tail(a: Big, pts: Sequence[Pt], r: float = 3.8, turn: float = 0) -> None:
    stone_limb(a, pts, [1.8] * len(pts))
    curl(a, *pts[-1], r, CURLS, turn, 1, ROCK[2])


SPECK = [(19, 27), (24, 30), (28, 33), (22, 34), (31, 30), (26, 26), (33, 36), (17, 33)]


def stonelion(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        bob_tail(a, [(34, 38), (39, 39), (42.4, 37.6 + b)], 3.6, b * 90)
        stone_limb(a, [(24, 36), (20, 40)], [4, 3.4], GRAN_FAR)
        stone_paw(a, 19, 44.4, 3.4, GRAN_FAR)
        # 힘없이 늘어진 먼 팔
        stone_limb(a, [(19, 28 + b), (13, 32 + b), (12, 36 + b)], [3.4, 2.8, 2.4], GRAN_FAR)
        a.ell(11.6, 37.4 + b, 3, 2.8, GRAN_FAR, sep=INK, full=True)
        m = stone_limb(a, [(21, 26 + b), (26, 31 + b), (29.6, 36)], [7, 7.4, 7])
        flecks(a, SPECK, IV[1], m)
        stone_limb(a, [(31, 38), (31, 41)], [4.4, 3.8])
        stone_paw(a, 30, 44.4, 4)
        girdle(a, [(20, 40), (28, 37 + b), (37, 31 + b)], m, 3)
        # 한 손으로 허리를 짚었다. 숨을 쉴 때마다 콩콩 두드린다
        stone_limb(a, [(25, 25 + b), (38, 23 + b), (40.4 + b * 2, 28 - b * 2)], [3.6, 3.2, 2.8])
        stone_paw(a, 38 + b * 3, 32.4 - b * 2, 3)
        lion_head(a, 17.4, 21 + b * 1.4, LION_BLINK if b else LION_FACE, -4 if b else 0)
    elif f == 2:
        # 앞발을 번쩍 들고 몸을 젖힌다
        bob_tail(a, [(35, 37), (40, 38), (43, 34)], 3.6, 100)
        stone_limb(a, [(24, 37), (18, 40)], [4, 3.4], GRAN_FAR)
        stone_paw(a, 16, 44.4, 3.4, GRAN_FAR)
        stone_limb(a, [(22, 28), (12, 26), (8, 17)], [3.8, 3.6, 3.4])
        m = stone_limb(a, [(26, 28), (29, 32), (30, 36)], [7, 7.4, 7])
        flecks(a, SPECK, IV[1], m)
        stone_limb(a, [(31, 38), (33, 41)], [4.4, 3.8])
        stone_paw(a, 32, 44.4, 4)
        girdle(a, [(21, 36), (30, 37), (38, 34)], m, 3)
        stone_limb(a, [(29, 26), (39, 26), (38.6, 32)], [3.6, 3.2, 2.8])
        stone_paw(a, 37.4, 35.4, 3)
        lion_head(a, 24.6, 20, LION_GRIT, 8)
        # 치켜든 발바닥
        a.ell(7.4, 12, 5, 4.8, GRAN, sep=INK, full=True, bias=0.14)
        for u, v in ((-3.4, -4), (0.4, -5.2), (4, -3.4)):
            a.ell(7.4 + u, 12 + v, 1.9, 1.9, GRAN, sep=INK, full=True, bias=0.14)
        a.ell(7.2, 13, 2.2, 1.6, [ROSE[1], ROSE[2]])
    elif f == 3:
        # 몸무게를 실어 앞발로 내리누른다
        bob_tail(a, [(38, 34), (42, 31), (43, 25)], 3.6, 0)
        stone_limb(a, [(36, 36), (41, 41)], [4, 3.4], GRAN_FAR)
        stone_paw(a, 41, 44.4, 3.4, GRAN_FAR)
        m = stone_limb(a, [(24, 27), (30, 30), (35, 34)], [7, 7.4, 6.6])
        flecks(a, SPECK, IV[1], m)
        stone_limb(a, [(34, 37), (31, 41)], [4.2, 3.6])
        stone_paw(a, 29, 44.4, 3.8)
        girdle(a, [(28, 40), (31.6, 33), (34, 24)], m, 3)
        stone_limb(a, [(28, 26), (37, 22), (40, 28)], [3.4, 3, 2.6])
        stone_paw(a, 38.6, 31.4, 2.8)
        lion_head(a, 21, 18.6, LION_ROAR, -10)
        stone_limb(a, [(24, 31), (15, 33), (9, 37)], [4, 4, 3.8])
        a.ell(8.6, 40, 6.6, 4.6, GRAN, sep=INK, full=True, bias=0.14)
        for u in (-4.6, -0.4, 3.8):
            a.ell(8.6 + u, 42, 2.4, 2.2, GRAN, sep=INK, full=True, bias=0.14)
    else:
        # 허리가 삐끗했다
        bob_tail(a, [(37, 30), (41, 33), (42, 38)], 3.6, 200)
        stone_limb(a, [(32, 34), (27, 40)], [4, 3.4], GRAN_FAR)
        stone_paw(a, 25, 44.4, 3.4, GRAN_FAR)
        m = stone_limb(a, [(21, 28), (27, 25), (33, 27), (36, 33)], [6.4, 6.8, 7, 6.4])
        flecks(a, SPECK, IV[1], m)
        stone_limb(a, [(37, 36), (38, 41)], [4.2, 3.6])
        stone_paw(a, 37, 44.4, 3.8)
        girdle(a, [(31, 36), (34.4, 28), (35, 18)], m, 3)
        stone_limb(a, [(20, 32), (13, 37), (12, 41)], [3.4, 2.8, 2.4], GRAN_FAR)
        stone_paw(a, 11, 44.4, 2.8, GRAN_FAR)
        lion_head(a, 13.6, 26, LION_HURT, -10, pad=False)
        stone_limb(a, [(23, 29), (29, 33), (33, 24)], [3.2, 3, 2.6])
        a.ell(33.6, 21.6, 3.2, 2.8, GRAN, sep=INK, full=True)
    a = finish(a, FOOT)
    if f == 1:
        dash(a, [(43, 21, 45, 19), (36, 40, 34, 42)])
    elif f == 2:
        dash(a, [(15, 6, 18, 3), (1, 22, 1, 26)])
    elif f == 3:
        # 내리누른 자국
        dash(a, [(4, 18, 4, 30), (9, 14, 9, 27)], WHITE)
    elif f == 4:
        def crack(c: Big) -> None:
            # 허리에서 튀는 번개와 굴러떨어진 똬리
            c.poly([(31, 4), (36, 4), (33.6, 8), (37, 8), (30, 16), (32, 10.4), (29, 10.4)], BRASS[3])
            ring_pad(c, 8, 8, -24)
        over(a, crack)
        star(a, 43, 15)
        star(a, 22, 6)
    return a


# ---------------------------------------------------------------- 돌거북
SLAB = [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
SHELL = [ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
HIDE = [ROCK[2], ROCK[3], ROCK[4], ROCK[5], IV[2]]
HIDE_FAR = [ROCK[1], ROCK[2], ROCK[3]]
TURT = {"k": INK, "w": WHITE, "m": RED[0], "t": ROSE[1], "T": ROSE[2], "n": ROCK[2], "i": IV[3], "b": BLUE[4]}
TURT_FACE = [
    "kkkkkkkkkkkk",
    "kwwwwkkwwwwk",
    "kkkwwkkkkwwk",
    "kkkwwkkkkwwk",
    ".kkkk..kkkk.",
    "...n.n......",
    "............",
    ".k........k.",
    "..kkkkkkkk..",
]
TURT_BLINK = [
    "............",
    ".iiii..iiii.",
    "kiiiikkiiiik",
    ".kkkk..kkkk.",
    "...n.n......",
    "............",
    ".k........k.",
    "..kkkkkkkk..",
]
TURT_DARK = [
    "i.......i",
    ".ii...ii.",
    ".www.www.",
    ".wkw.wkw.",
    ".www.www.",
]
TURT_BITE = [
    "kkkkkkkkkkkk",
    "kwwwwkkwwwwk",
    "kwkkwkkwkkwk",
    "kwwwwkkwwwwk",
    ".kkkk..kkkk.",
    ".n.n........",
]
TURT_HURT = [
    "kk........kk",
    "..kk....kk..",
    "kk........kk",
    "...n.n......",
    ".kkkkkkkkkk.",
    "..kmmTTmmk..",
    "...kkTTkk...",
    "....kTTk....",
    ".....kk.....",
]
# 속을 밝게 채운 뭉게구름. 선으로만 새기면 글자로, 밑에 줄을 더하면 입술로 읽힌다
CLOUD = [
    "...........",
    "....lll....",
    "....lll....",
    ".ll.lll.ll.",
    ".lllllllll.",
    ".sssssssss.",
]


def stele(a: Big, x: float, y: float, rot: float = 0, h: float = 19) -> None:
    """비석. x, y는 밑변 가운데. 글자 자리에 좌우가 같은 구름을 새겼다"""
    a.pose(rot, (x, y))
    m = a.puff(a.shape([(x - 7.4, y), (x - 7.4, y - h + 4), (x - 5, y - h), (x + 5, y - h), (x + 7.4, y - h + 4), (x + 7.4, y)], False), SLAB, 3.4, sep=INK, full=True, bias=0.02)
    # 옆으로 도톰한 두께
    a.line([(x + 7.4, y - h + 4), (x + 7.4, y)], STEEL[0], m)
    # 비석이 기울어도 무늬에 구멍이 나지 않게 화면의 점마다 무늬의 칸을 거꾸로 찾고, 테는 그 둘레에 두른다
    u, v = local(a, x, y - h + 9.6)
    i, j = np.floor(u + 5.5).astype(int), np.floor(v + 4.5).astype(int)
    inside = m & (i >= 0) & (i < 11) & (j >= 0) & (j < len(CLOUD))
    cell = np.array([list(row) for row in CLOUD])[np.where(inside, j, 0), np.where(inside, i, 0)]
    puffy = inside & (cell != ".")
    edge = sum(np.roll(puffy, d, (0, 1)) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))) > 0
    paint(a, m & edge & ~puffy, STEEL[0])
    paint(a, inside & (cell == "l"), STEEL[4])
    paint(a, inside & (cell == "s"), STEEL[3])
    moss(a, x + 3.4, y - h + 1.4, 4, m)
    a.pose()


def carapace(a: Big, x: float, y: float, rx: float = 16, ry: float = 9) -> None:
    """육각 무늬를 새긴 등딱지와 아래로 두른 테"""
    m = a.ell(x, y, rx, ry, SHELL, sep=INK, full=True, bias=0.04)
    for u in (-0.58, 0, 0.58):
        cx = x + u * rx
        a.line([(cx - 4, y - 1), (cx - 2, y - 5), (cx + 2, y - 5), (cx + 4, y - 1), (cx + 2, y + 3), (cx - 2, y + 3), (cx - 4, y - 1)], ROCK[1], m)
    moss(a, x + rx * 0.5, y - ry * 0.7, 3.4, m)
    a.limb([(x - rx + 1, y + 3), (x - rx * 0.5, y + 5.6), (x, y + 6.4), (x + rx * 0.5, y + 5.6), (x + rx - 1, y + 3)], [1.9] * 5, [ROCK[2], ROCK[4], ROCK[5]], sep=INK, full=True, bias=0.1)


def stump(a: Big, x: float, y: float, far: bool = False, top: float = 6) -> None:
    """뭉툭한 돌다리"""
    ramp = HIDE_FAR if far else HIDE
    a.limb([(x + 1, y - top), (x, y - 2.6)], [3.8, 3.8], ramp, sep=INK, full=True, bias=0.06)
    a.ell(x - 0.6, y - 1.8, 4.8, 2.6, ramp, sep=INK, full=True, bias=0.1)
    if not far:
        for u in (-3, -0.4, 2.2):
            a.px([(x + u, y - 0.8)], IV[3])


def snout(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0) -> None:
    """네모지고 넓적한 머리"""
    a.pose(rot, (x, y))
    a.puff(a.shape([(x - 8.4, y - 1), (x - 6, y - 7), (x + 3, y - 7.6), (x + 7.6, y - 3), (x + 7, y + 4), (x, y + 6.4), (x - 7, y + 5.4), (x - 9.4, y + 2)]), HIDE, 5, sep=INK, full=True, bias=0.12)
    a.pose()
    face(a, x - 1.4, y + 0.4, rows, TURT)


def bushy(a: Big, x: float, y: float, slant: float = 1.4, lift: float = 0) -> None:
    """머리 밖으로 삐죽 솟은 짙은 눈썹. (x, y)는 미간"""
    y -= 1.6
    for s in (-1, 1):
        for q, r in (
            ([(x + s * 1.8, y + slant), (x + s * 5, y - lift), (x + s * 8, y - slant * 0.8 - lift)], (1.2, 1.7, 0.7)),
            ([(x + s * 3, y - 0.4), (x + s * 5, y - 2 - lift)], (1.2, 0.6)),
        ):
            a.limb(q, r, [HAIR[0], HAIR[1]], bias=0.1)


def stoneturtle(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        a.limb([(41, 37), (44, 39), (45, 41 - b * 3)], [2.4, 1.8, 0.8], HIDE, sep=INK, full=True)
        stump(a, 21, 44.2, True)
        stump(a, 35, 44.2, True)
        a.limb([(20, 35 + b * 0.5), (13, 31 + b)], [4.4, 4.6], HIDE, sep=INK, full=True)
        stele(a, 30, 28 + b, 0)
        carapace(a, 29.6, 34 + b * 0.6)
        stump(a, 17.4, 44.4)
        stump(a, 40, 44.4)
        snout(a, 10.4, 28 + b * 2.4, TURT_BLINK if b else TURT_FACE)
        bushy(a, 9, 23.4 + b * 3, 1.4 - b * 0.8)
    elif f == 2:
        # 목을 쏙 넣고 어두운 속에서 노려본다
        stump(a, 15, 44.2, True, 3)
        stump(a, 40, 44.4, False, 3)
        stele(a, 29, 30.6, 0)
        carapace(a, 27.4, 36, 18, 8.6)
        a.ell(12, 36.4, 8.6, 6.8, [ROCK[2], ROCK[4], ROCK[5]], sep=INK, full=True)
        a.ell(11.4, 36.6, 7, 5.2, [INK])
        face(a, 11, 36.4, TURT_DARK, TURT)
        stump(a, 22, 44.4, False, 2)
    elif f == 3:
        # 목을 길게 뽑아 덥석 문다
        a.limb([(43, 36), (45, 33)], [2.2, 0.8], HIDE, sep=INK, full=True)
        stump(a, 26, 44.2, True)
        stump(a, 38, 44.2, True)
        stele(a, 36, 29, 9, 18)
        carapace(a, 34, 34, 12.6, 9)
        q = [(27, 34), (22, 27), (17, 21)]
        m = a.limb(q, [4.6, 4.2, 4.4], HIDE, sep=INK, full=True, bias=0.06)
        for x, y in ((25, 31), (22.4, 27.4), (19.6, 24)):
            a.line([(x - 4, y + 2.4), (x + 3.4, y - 2.6)], ROCK[2], m)
        stump(a, 24.6, 44.4)
        stump(a, 42, 44.4)
        # 크게 벌린 입
        a.puff(a.shape([(4, 25), (13, 21), (19, 23), (17, 30), (10, 33.4), (3.4, 31)]), HIDE, 4, sep=INK, full=True)
        a.poly([(3, 17), (17, 17), (17, 24), (11, 28.4), (4, 27.4)], RED[0], sep=INK, full=True)
        a.ell(10.6, 25, 4.4, 2.4, [ROSE[1], ROSE[2]], clip=a.poly_mask([(3, 17), (17, 17), (17, 24), (11, 28.4), (4, 27.4)]))
        a.puff(a.shape([(1.6, 13), (5, 7.4), (14, 6), (20.4, 10), (21, 17), (15, 19), (7, 18.4), (2, 17.4)]), HIDE, 5, sep=INK, full=True, bias=0.12)
        a.cv.grid(4, 19, ["wwwwwwwwwwww", ".www.ww.www.", "..w......w.."], {"w": WHITE})
        a.cv.grid(5, 25, [".w...w.", "wwwwwww"], {"w": WHITE})
        face(a, 11.4, 12.4, TURT_BITE, TURT)
        # 머리 위로 솟으면 뿔이나 귀로 보인다
        bushy(a, 11.4, 8.8, 1.4)
    else:
        # 비석이 앞으로 쏠려 제 머리에 얹혔다
        a.limb([(43, 36), (45, 32)], [2.2, 0.8], HIDE, sep=INK, full=True)
        a.limb([(36, 38), (41, 42)], [4, 3.4], HIDE, sep=INK, full=True)
        a.limb([(27, 39), (30, 43)], [4, 3.2], HIDE_FAR, sep=INK, full=True)
        carapace(a, 31, 35, 14.6, 8.6)
        a.limb([(20, 40), (13, 43)], [3.8, 3], HIDE, sep=INK, full=True)
        stele(a, 23, 28.4, -30, 20)
        snout(a, 11.6, 35, TURT_HURT)
        bushy(a, 10.4, 29.6, -1)
    a = finish(a, FOOT)
    if f == 1:
        # 느긋하게 내쉰 콧김
        dash(a, [(2, 40, 5, 40), (4, 43, 8, 43)])
    elif f == 2:
        dash(a, [(4, 27, 1, 24), (12, 26, 12, 22), (19, 26, 18, 23)])
    elif f == 3:
        dash(a, [(2, 38, 10, 38), (4, 42, 14, 42)])
    elif f == 4:
        star(a, 5, 22)
        star(a, 34, 13)
        dash(a, [(20, 4, 23, 2), (26, 8, 29, 6)])
    return a


# ================================================================ 탑지기 해태
KW, KH = 144, 128
KFOOT = KH - 3  # 발바닥 외곽선
COLS = ["idle", "breathe", "ready", "strike", "cast", "hurt", "stuck"]
COAT = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
COAT_FAR = [BLUE[0], BLUE[1], BLUE[2]]
PLATE = [PAPER[0], PAPER[2], PAPER[3], GLOW]
MANE = [TEAL[0], TEAL[1], TEAL[2], TEAL[3], HEAL[3]]
IVORY = [PAPER[0], PAPER[2], PAPER[3], IV[3], WHITE]
CLAW = [IV[2], IV[3], WHITE]
ROPE = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]


@dataclass(frozen=True)
class Limb:
    pts: tuple[tuple[float, float, float], ...]  # 어깨에서 발목까지 (x, y, 굵기)
    paw: Pt
    toe: float | None = None  # 들린 발끝의 방향. None이면 땅을 딛는다
    grip: bool = False  # 금줄을 쥐었다


@dataclass(frozen=True)
class Beast:
    head: Pt
    spine: tuple[tuple[float, float, float], ...]
    nf: Limb
    ff: Limb
    nh: Limb
    fh: Limb | None
    haunch: tuple[float, float, float]
    tail: tuple[Pt, ...]
    tilt: float = 0  # 음수면 고개를 숙인다
    eyes: str = "glare"
    mouth: str = "firm"
    bell: float = 0  # 방울이 흔들린 정도
    sway: float = 0  # 갈기와 꼬리의 흔들림
    plume: float = 90  # 꼬리 끝 갈기가 뻗는 쪽
    lean: float = 0  # 뿔이 이마에서 더 누운 각도. 고개를 덜 숙이고도 뿔이 앞을 겨눈다
    hang: Pt | None = None  # 방울의 자리. 턱과 앞발에 가리는 자세에서만 따로 적는다
    coils: tuple[float, ...] = (0.52, 0.66, 0.8)  # 먼 앞발에 금줄을 감은 자리. 어깨 0, 발목 1


def scales(a: Big, m: np.ndarray, x: float, y: float, rot: float, ramp: Ramp, w: float = 8, h: float = 5.4) -> None:
    """겹쳐 이은 비늘. 둥근 끝에 그늘이, 그 안쪽에 빛이 걸린다"""
    a.pose(rot, (x, y))
    u, v = local(a, x, y)
    a.pose()
    row = np.floor(v / h)
    du = (u + (row % 2) * w / 2) % w - w / 2
    dv = v - row * h
    edge = h - 0.8 - (du / (w / 2)) ** 2 * h * 0.62
    inner = m.copy()
    for j, i in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        inner &= np.roll(m, (j, i), (0, 1))
    line = inner & (np.abs(dv - edge) < 0.56)
    lit = inner & ~line & (np.abs(dv - edge + 1.2) < 0.6) & (np.abs(du + 0.6) < 1.2)
    a.tone(line, ramp, -1)
    a.tone(lit, ramp, 1)


def big_paw(a: Big, x: float, y: float, far: bool) -> None:
    """두툼한 발. y는 발바닥"""
    r = COAT_FAR if far else COAT
    k = 0.86 if far else 1
    floor = a.yy < KFOOT
    a.ell(x + 1.5, y - 5.4 * k, 10 * k, 6.6 * k, r, sep=r[0], full=True, clip=floor, bias=0.05)
    for dx in (5, -1.8, -8.4):
        a.ell(x + dx * k, y - 3 * k, 4.1 * k, 3.8 * k, r, sep=INK, full=True, clip=floor, bias=0.12)
    for dx in (3, -3.6, -10.4):
        cx, cy = a.ip(x + dx * k, y - 2)
        a.cv.grid(cx - 1, cy, [".w", "ww", "wi"], {"w": IV[2] if far else WHITE, "i": IV[1] if far else IV[2]})


def open_paw(a: Big, x: float, y: float, deg: float, far: bool) -> None:
    """들어 올린 앞발. 발가락을 쫙 편다"""
    r = COAT_FAR if far else COAT
    for t in (-50, -8, 34):
        b = polar((x, y), deg + t, 8)
        a.limb([b, polar(b, deg + t * 0.6, 6.4)], [2, 0.6], CLAW, sep=INK, full=True, bias=0.1)
    for t in (-50, -8, 34):
        a.ell(*polar((x, y), deg + t, 6.6), 4.2, 4.2, r, sep=INK, full=True, bias=0.1)
    a.ell(x, y, 7.4, 7, r, sep=None, bias=0.05)


def fist(a: Big, x: float, y: float, deg: float, far: bool = False) -> None:
    """금줄을 감아쥔 주먹. 손가락이 deg 쪽으로 말린다"""
    r = COAT_FAR if far else COAT
    a.ell(x, y, 7.6, 7, r, sep=INK, full=True, bias=0.08)
    for t in (-46, -4, 38):
        a.ell(*polar((x, y), deg + t, 5.6), 3.4, 3.2, r, sep=INK, full=True, bias=0.34 if far else 0.14)


def leg(a: Big, g: Limb, far: bool, coils: Sequence[float] = (), foot: bool = True) -> None:
    """coils는 팔뚝에 금줄을 감을 자리. foot이 거짓이면 발은 나중에 따로 그린다"""
    ramp = COAT_FAR if far else COAT
    pts, rr = [p[:2] for p in g.pts], [p[2] for p in g.pts]
    m = a.limb(pts, rr, ramp, sep=INK, full=True, bias=-0.02, clip=a.yy < KFOOT)
    if not far:
        ang = math.degrees(math.atan2(pts[-1][1] - pts[0][1], pts[-1][0] - pts[0][0])) - 90
        scales(a, m, *pts[0], ang, ramp, 7, 5)
    # 팔꿈치 뒤에서 말린 털
    kx, ky = pts[len(pts) // 2]
    kr = rr[len(pts) // 2]
    if not far and foot and g.toe is None:
        curl(a, kx + kr * 0.9, ky + 1, 4.4, MANE, 30, 1)
        curl(a, kx + kr * 0.8, ky + 8, 3.4, MANE, 80, -1)
    if coils:
        s = spline(g.pts, 20)
        for t in coils:
            i = min(int(t * (len(s) - 1)), len(s) - 4)
            (x, y, r), (x2, y2, _) = s[i], s[i + 3]
            n = math.hypot(x2 - x, y2 - y) or 1
            ux, uy = (x2 - x) / n, (y2 - y) / n
            e = r + 0.6
            straw(a, [(x - uy * e - ux * 1.6, y + ux * e - uy * 1.6), (x + uy * e + ux * 1.6, y - ux * e + uy * 1.6)], 1.9)
    if not foot:
        return
    if g.grip:
        fist(a, *g.paw, g.toe or 180, far)
    elif g.toe is None:
        big_paw(a, *g.paw, far)
    else:
        open_paw(a, *g.paw, g.toe, far)


def straw(a: Big, pts: Sequence[Pt], w: float = 2.1, clip: np.ndarray | None = None) -> np.ndarray:
    """왼새끼로 꼰 금줄"""
    m = a.limb(pts, [w] * len(pts), ROPE, sep=INK, full=True, clip=clip)
    s = spline(pts, 24)
    acc = 0.0
    for p, q in zip(s, s[1:]):
        acc += math.hypot(*(q - p))
        if acc >= 3.4:
            acc = 0
            n = math.hypot(*(q - p)) or 1
            ux, uy = (q - p) / n
            a.line([(q[0] - uy * w - ux * 1.2, q[1] + ux * w - uy * 1.2), (q[0] + uy * w + ux * 1.2, q[1] - ux * w + uy * 1.2)], PAPER[0], m)
    return m


def charmed(a: Big, p: Pt, kind: str, sway: float = 0, k: float = 1) -> None:
    """금줄에 꽂은 것. 흰 종이, 붉은 고추, 솔가지"""
    x, y = p
    if kind == "paper":
        q = [(x - 2.4, y), (x + 2.4, y), (x + 2.6 + sway, y + 11 * k), (x + sway, y + 9.4 * k), (x - 2.4 + sway, y + 11 * k)]
        m = a.poly(q, IV[3], sep=INK, full=True)
        a.line([(x + 1.6, y + 1), (x + 1.8 + sway, y + 9 * k)], IV[2], m)
        a.line([(x - 2, y + 1), (x - 2 + sway * 0.8, y + 8 * k)], WHITE, m)
    elif kind == "pepper":
        a.limb([(x, y + 1), (x + sway * 0.5 + 0.6, y + 6 * k), (x + sway - 0.8, y + 11 * k)], [2.1, 1.9, 0.6], RED[1:], sep=INK, full=True, bias=0.1)
        a.px([(x, y), (x + 1, y)], LEAF[3])
    else:
        for t in (-124, -90, -56):
            a.limb([(x, y), polar((x + sway * 0.4, y), t, 8 * k)], [1.3, 0.6], LEAF[1:4], sep=INK, full=True)


def on_spine(d: Beast, u: float, v: float) -> tuple[float, float, float]:
    """등뼈를 따라가는 자리. u 0(목)~1(엉덩이), v -1(등)~1(배). 셋째는 등 밖을 향한 각도"""
    s = spline(d.spine, 40)
    i = min(len(s) - 1, max(0, round(u * (len(s) - 1))))
    p, q = s[max(0, i - 8)], s[min(len(s) - 1, i + 8)]
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    tx, ty = (q[0] - p[0]) / n, (q[1] - p[1]) / n
    x, y, r = s[i]
    return x - ty * v * r, y + tx * v * r, math.degrees(math.atan2(tx, ty))


def trunk(a: Big, d: Beast) -> None:
    # 등줄기에 돋은 갈기
    for i, u in enumerate((0.95, 0.76, 0.57, 0.4)):
        x, y, _ = on_spine(d, u, -0.98)
        curl(a, x + d.sway * 0.5, y, 4.8 + 0.5 * i, MANE, 60 + i * 50, 1 if i % 2 else -1)
    m = a.limb([p[:2] for p in d.spine], [p[2] for p in d.spine], COAT, sep=INK, full=True, bias=-0.02)
    x0, y0, _ = d.spine[0]
    x1, y1, _ = d.spine[-1]
    scales(a, m, x0, y0, math.degrees(math.atan2(y1 - y0, x1 - x0)) - 90, COAT)
    # 가슴에서 배로 이어지는 마디진 배딱지
    q = [on_spine(d, u, v)[:2] for u, v in ((0.0, 0.62), (0.25, 0.7), (0.5, 0.8), (0.8, 0.9))]
    b = a.limb(q, [10, 10, 9, 6], PLATE, clip=m, sep=INK, full=True, bias=0.05)
    for u in (0.08, 0.2, 0.32, 0.44, 0.56, 0.68):
        e, g = on_spine(d, u, 0.1)[:2], on_spine(d, u + 0.03, 1.1)[:2]
        a.line([e, g], PAPER[0], b)


def rump(a: Big, d: Beast) -> None:
    x, y, r = d.haunch
    kx, ky, _ = d.nh.pts[1]
    q = [(x, y, r), ((x * 1.1 + kx) / 2.1, (y * 1.1 + ky) / 2.1, r * 0.86), (kx + 2, ky - 2, r * 0.56)]
    m = a.limb([p[:2] for p in q], [p[2] for p in q], COAT, sep=INK, full=True, bias=0.0)
    scales(a, m, x, y, math.degrees(math.atan2(ky - y, kx - x)) - 90, COAT)
    # 넓적다리에 새긴 큰 소용돌이
    n = [polar((x - 1, y), 40 + t * 520, r * (0.62 - 0.52 * t)) for t in np.linspace(0, 1, 40)]
    for w, c in ((1.9, BLUE[1]), (0.8, TEAL[3])):
        a.limb(n[::4] + [n[-1]], [w] * len(n[::4] + [n[-1]]), [c])


def plume(a: Big, d: Beast) -> None:
    """꼬리 끝에 구름처럼 말린 털"""
    pts = [p[:2] for p in d.tail]
    a.limb(pts, np.linspace(6, 4, len(pts)).tolist(), COAT, sep=INK, full=True)
    x, y = pts[-1]
    t = d.plume + d.sway * 3
    # 양옆 가닥은 바깥으로 말리고 가운데 가닥은 불꽃처럼 휜다
    for s, ln in ((-1, 15), (1, 15)):
        q = polar((x, y), t + s * 34, ln * 0.6)
        r = polar(q, t + s * 8, ln * 0.62)
        a.limb([(x, y), q, r], [4.6, 4.8, 3.6], MANE, sep=INK, full=True, bias=0.05)
        curl(a, *polar(r, t + s * 70, 2), 5, MANE, t, s)
    a.limb([(x, y), polar((x, y), t + 8, 11), polar(polar((x, y), t + 8, 11), t - 20, 10), polar(polar((x, y), t + 2, 20), t + 24, 9)], [5, 5.4, 3.8, 0.6], MANE, sep=INK, full=True, bias=0.08)
    curl(a, *polar((x, y), t + 110, 5), 5, MANE, t, 1)
    curl(a, *polar((x, y), t - 110, 5), 5, MANE, t + 90, -1)


# ---------------------------------------------------------------- 머리
def bell(a: Big, x: float, y: float, swing: float) -> None:
    """목에 건 큰 놋쇠 방울"""
    a.pose(-swing, (x, y - 12))
    a.limb([(x, y - 10), (x, y - 6)], [2.4, 2.4], BRASS, sep=INK, full=True)
    m = a.ell(x, y + 1, 9, 8.6, [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]], sep=INK, full=True, bias=0.02)
    a.limb([(x - 9, y + 0.4), (x, y + 2.4), (x + 9, y + 0.4)], [0.8] * 3, [BRASS[0]], clip=m)
    a.limb([(x - 1, y + 5), (x - 1, y + 9)], [1.1, 0.8], [INK], clip=m)
    a.ell(x - 1, y + 5, 1.8, 1.6, [INK], clip=m)
    a.px([(x - 5, y - 3), (x - 4, y - 4), (x - 5, y - 4), (x - 4, y - 3)], WHITE)
    a.pose()


def eyeball(a: Big, x: float, y: float, r: float, look: Pt, pupil: float) -> None:
    """부리부리한 통방울눈. 금빛 테가 둘렸다"""
    m = a.ell(x, y, r, r * 0.98, [WHITE], sep=INK, full=True)
    a.ell(x + look[0], y + look[1], pupil + 1.6, pupil + 1.6, [BRASS[2]], clip=m)
    a.ell(x + look[0], y + look[1], pupil, pupil, [INK], clip=m)
    a.px([(x + look[0] - 1, y + look[1] - 1)], WHITE)


def eyes(a: Big, x: float, y: float, kind: str) -> None:
    near, far = (x + 5, y - 7), (x - 15, y - 7)
    if kind == "glare":
        eyeball(a, *near, 7.4, (-1.4, 0.6), 2.4)
        eyeball(a, *far, 6, (-1, 0.6), 2.4)
    elif kind == "cross":
        # 두 눈동자가 박힌 뿔 쪽으로 몰린다
        eyeball(a, *near, 7.4, (-1.6, -2), 1.6)
        eyeball(a, *far, 6, (2.6, -2), 1.6)
    elif kind == "shut":
        for (cx, cy), r in ((near, 7.4), (far, 6)):
            a.ell(cx, cy, r, r * 0.98, [BLUE[3], BLUE[4]], sep=INK, full=True)
            a.limb([(cx - r + 0.6, cy + 1), (cx, cy + 3.4), (cx + r - 0.6, cy + 1)], [1.1] * 3, [INK])
    else:
        # 질끈 감은 눈
        for (cx, cy), r, s in ((near, 7, -1), (far, 5.4, 1)):
            # 푸른 얼굴에서 갈려 보이게 눈꺼풀은 한 빛깔로 밝힌다
            a.ell(cx, cy, r, r * 0.98, [BLUE[4]], sep=INK, full=True)
            a.limb([(cx - r * 0.55 * s, cy - r * 0.5), (cx + r * 0.5 * s, cy + 0.4)], [1, 1], [INK])
            a.limb([(cx + r * 0.5 * s, cy + 0.4), (cx - r * 0.55 * s, cy + r * 0.6)], [1, 1], [INK])


def brows(a: Big, x: float, y: float, kind: str) -> None:
    """구름처럼 말린 눈썹"""
    up = {"glare": 0, "shut": -1, "cross": -4, "tight": -4}[kind]
    slant = {"glare": 1, "shut": 0.4, "cross": -0.6, "tight": -0.9}[kind]
    for cx, s, k in ((x + 5, 1, 1), (x - 15, -1, 0.82)):
        base = y - 13 + up
        q = [(cx - s * 6 * k, base + 2.4 * slant), (cx, base), (cx + s * 7 * k, base - 2.6 * slant)]
        a.limb(q, [2.6 * k, 3, 3.2 * k], MANE, sep=INK, full=True, bias=0.08)
        curl(a, cx + s * 8.6 * k, base - 3.4 * slant - 1, 3.7 * k, MANE, 0 if s > 0 else 180, s)


def mouth(a: Big, x: float, y: float, kind: str) -> None:
    """넓적한 입. (x, y)는 주둥이 가운데"""
    if kind in ("firm", "grit"):
        # 가지런한 이를 드러내고 꾹 다물었다
        h = 4 if kind == "firm" else 6
        top = [(x - 14, y + 2.4), (x - 7, y + 4.6), (x, y + 5), (x + 7, y + 4.2), (x + 13, y + 1.4)]
        low = [(px, py + h - (1.4 if abs(px - x) > 10 else 0)) for px, py in top]
        m = a.shape([*top, *reversed(low)], False)
        a._sep(m, INK, True)
        paint(a, m, WHITE)
        for u in (-9, -5, -1, 3, 7):
            a.line([(x + u, y), (x + u, y + 14)], IV[1], m)
        # 귀밑까지 올라간 입꼬리
        a.limb([(x + 13, y + 2.4), (x + 18, y - 0.6), (x + 20, y - 4)], [1.1, 1, 0.7], [INK])
        # 위에서 내려온 송곳니
        for u, v in ((-11, 3), (11, 2.4)):
            a.poly([(x + u - 2.4, y + v), (x + u + 2.4, y + v), (x + u + 1, y + v + h + 1), (x + u, y + v + h + 3), (x + u - 1, y + v + h + 1)], WHITE, sep=INK, full=True)
    elif kind == "wavy":
        q = [(x - 14, y + 5), (x - 9, y + 2.4), (x - 4, y + 6), (x + 1, y + 2.4), (x + 6, y + 6), (x + 11, y + 2.4), (x + 15, y + 4)]
        a.limb(q, [1] * len(q), [INK])
        a.poly([(x - 9, y + 3.4), (x - 5, y + 5), (x - 7.6, y + 9)], WHITE, sep=INK, full=True)
    elif kind == "ow":
        # 입꼬리가 처지고 혀가 빠져나왔다
        m = a.shape([(x - 9, y + 5), (x - 1, y + 2.6), (x + 8, y + 3), (x + 13, y + 9), (x + 9, y + 14), (x - 1, y + 15.4), (x - 10, y + 13), (x - 12, y + 9)])
        a._sep(m, INK, True)
        paint(a, m, RED[0])
        for u in (-6, 6):
            a.poly([(x + u - 2, y + 3), (x + u + 2, y + 3), (x + u, y + 8.4)], WHITE)
        t = a.limb([(x + 2, y + 12), (x - 4, y + 15), (x - 9, y + 21)], [4.4, 4.6, 3.8], [ROSE[0], ROSE[1], ROSE[2]], sep=INK, full=True, bias=0.15)
        a.line([(x + 1, y + 13), (x - 4, y + 16), (x - 8, y + 21)], ROSE[0], t)
    else:
        # 속까지 보이게 크게 벌렸다
        m = a.shape([(x - 14, y + 1), (x - 5, y + 2.4), (x + 6, y + 2), (x + 16, y - 2), (x + 14, y + 10), (x + 6, y + 17), (x - 5, y + 18), (x - 12, y + 12)])
        a._sep(m, INK, True)
        paint(a, m, RED[0])
        a.ell(x, y + 14, 9, 6, [RED[2], ROSE[1], ROSE[2]], clip=m, bias=0.1)
        a.line([(x, y + 11), (x + 0.6, y + 17)], ROSE[0], m)
        for u in (-6, -2, 2, 6):
            a.poly([(x + u - 1.6, y + 1), (x + u + 1.6, y + 1), (x + u + 1.6, y + 4.6), (x + u - 1.6, y + 4.6)], WHITE)
            a.line([(x + u + 2, y + 1), (x + u + 2, y + 4.6)], IV[1])
        for u, v in ((-11, 1), (11, 0)):
            a.poly([(x + u - 2, y + v), (x + u + 2.4, y + v), (x + u, y + v + 8)], WHITE, sep=INK, full=True)


def horn(a: Big, x: float, y: float) -> None:
    """이마에 솟은 외뿔. 밑동에 마디가 졌다"""
    q = [(x - 4, y - 15), (x - 8, y - 25), (x - 9, y - 33), (x - 6, y - 41)]
    m = a.limb(q, [5, 4, 2.8, 0.6], IVORY, sep=INK, full=True, bias=0.0)
    for (u, v), w in (((-5, -19), 5), ((-7, -23.4), 4.6), ((-8.4, -28), 4)):
        a.line([(x + u - w, y + v - 1), (x + u, y + v + 0.8), (x + u + w, y + v - 1)], PAPER[0], m)


def head(a: Big, d: Beast) -> None:
    x, y = d.head
    a.pose(d.tilt, (x, y))
    sw = d.sway * 0.5
    # 얼굴을 두른 갈기. 바깥 송이부터 그린다
    outer = ((62, 30, 7), (38, 34, 8), (14, 35, 8), (-10, 33, 8), (-34, 30, 7.4), (-58, 26, 6.6))
    inner = ((76, 21, 6.4), (50, 24, 6.8), (24, 26, 7), (-2, 26, 7), (-28, 24, 7), (-52, 21, 6.4))
    for ring, off in ((outer, 0), (inner, 40)):
        for i, (t, dist, r) in enumerate(ring):
            px, py = polar((x + 1, y - 1), t, dist)
            curl(a, px + sw * (dist / 30), py + (sw * 0.4 if i % 2 else 0), r, MANE, t + 120 + off, 1 if i % 2 else -1)
    # 왼뺨 너머로 비치는 갈기
    for t, dist, r in ((168, 25, 5), (146, 24, 5), (120, 21, 5)):
        curl(a, *polar((x, y), t, dist), r, MANE, t, 1)
    # 귀
    a.limb([(x + 15, y - 12), (x + 23, y - 19), (x + 27, y - 27)], [5, 4.6, 0.8], COAT, sep=INK, full=True)
    a.limb([(x + 17, y - 13), (x + 23, y - 19), (x + 26, y - 24)], [2.4, 2.2, 0.6], [ROSE[0], ROSE[1]])
    # 턱과 수염
    drop = {"roar": 9, "ow": 6, "grit": 2.4}.get(d.mouth, 0)
    for u, v, r in ((-16, 17, 4.4), (-8, 20, 5), (1, 20, 5), (10, 17, 4.6)):
        curl(a, x - 2 + u * 0.9, y + v + drop, r, MANE, 250 + u * 6, 1 if u < 0 else -1)
    a.ell(x - 6, y + 11 + drop, 16.4, 8, COAT, sep=INK, full=True, bias=0.0)
    skull = a.ell(x, y - 2, 23.4, 17.4, COAT, sep=INK, full=True, bias=0.02)
    scales(a, skull & (a.xx > x + 11), x, y, 60, COAT, 7, 5)
    # 주둥이
    a.ell(x + 5, y + 6, 14.6, 8.6, COAT, bias=0.16)
    a.ell(x - 15, y + 6, 11.4, 8.4, COAT, bias=0.16)
    a.pose(d.tilt, d.head)
    mouth(a, x - 7, y + 6, d.mouth)
    # 납작하고 큰 코
    a.limb([(x - 6, y - 11), (x - 8, y - 2)], [4, 5], COAT, bias=0.15)
    for u, r in ((-15, 4.4), (-1.4, 4.8)):
        a.ell(x + u, y + 3, r, 3.6, [BLUE[2], BLUE[3], BLUE[4], BLUE[4]], sep=INK, full=True, bias=0.1)
    a.ell(x - 8.6, y + 1.4, 6.6, 5.4, [BLUE[2], BLUE[3], BLUE[4], WHITE], sep=None, bias=0.02)
    for u in (-14.6, -3):
        a.ell(x + u, y + 4.4, 1.9, 1.3, [INK])
    # 볼에서 뻗은 수염
    eyes(a, x, y, d.eyes)
    brows(a, x, y, d.eyes)
    # 뿔은 이마의 뿌리를 축으로 따로 눕힌다
    hx, hy = a.at(x - 4, y - 15)
    a.pose(d.tilt + d.lean, (hx, hy))
    horn(a, hx + 4, hy + 15)
    a.pose()
    curl(a, hx + 1, hy + 2, 4.4, MANE, 90, 1)


def collar(a: Big, d: Beast) -> None:
    """붉은 목띠"""
    x, y = d.head
    a.pose(d.tilt * 0.5, (x, y))
    a.limb([(x - 14, y + 22), (x - 2, y + 29), (x + 12, y + 28), (x + 24, y + 20)], [3.4] * 4, RED, sep=INK, full=True, bias=0.05)
    p = d.hang or a.at(x - 1, y + 36)
    a.pose()
    bell(a, *p, d.bell)


def beast(d: Beast) -> Wide:
    a = Wide(KW, KH)
    plume(a, d)
    if d.fh:
        leg(a, d.fh, True)
    leg(a, d.ff, True, coils=d.coils)
    trunk(a, d)
    leg(a, d.nh, False, foot=d.nh.toe is not None)
    rump(a, d)
    if d.nh.toe is None:
        big_paw(a, *d.nh.paw, False)
    collar(a, d)
    lifted = d.nf.toe is not None
    if not lifted:
        leg(a, d.nf, False)
    head(a, d)
    if lifted:
        leg(a, d.nf, False)
    return a


IDLE = Beast(
    head=(54, 50),
    spine=((64, 76, 16), (72, 86, 19), (86, 99, 20), (96, 105, 18)),
    nf=Limb(((78, 84, 10), (75, 102, 8), (68, 116, 7)), (62, 124)),
    ff=Limb(((56, 80, 9), (44, 94, 7.6), (28, 90, 6.6)), (22, 86), 160, True),
    nh=Limb(((102, 108, 12), (92, 114, 9), (98, 119, 7)), (89, 124)),
    fh=None,
    haunch=(103, 103, 18),
    tail=((116, 114), (127, 111), (131, 99), (125, 88)),
)
POSES = {
    "idle": IDLE,
    "breathe": replace(
        IDLE, head=(54, 53), eyes="shut", bell=12, sway=2,
        spine=((64, 79, 16), (72, 88, 19.4), (86, 100, 20.4), (96, 105, 18)),
        ff=Limb(((56, 83, 9), (44, 97, 7.6), (28, 93, 6.6)), (22, 89), 160, True),
        tail=((116, 114), (126, 113), (129, 103), (122, 93)), plume=112,
    ),
    # 뿔을 낮추고 앞발로 땅을 긁는다
    "ready": Beast(
        head=(44, 72), tilt=-20, lean=-30, mouth="grit", bell=-8, sway=-1, hang=(57, 107), coils=(0.44, 0.6, 0.76),
        spine=((60, 84, 16), (76, 78, 19), (94, 75, 19), (107, 80, 17)),
        nf=Limb(((76, 90, 11), (74, 106, 8.5), (68, 117, 7)), (62, 124)),
        ff=Limb(((58, 92, 9), (42, 104, 7.5), (30, 113, 6.4)), (24, 124)),
        nh=Limb(((112, 88, 13), (108, 106, 9), (117, 117, 7)), (110, 124)),
        fh=Limb(((100, 90, 12), (92, 108, 8), (95, 117, 6)), (88, 124)),
        haunch=(109, 86, 18), tail=((120, 80), (128, 72), (127, 60)), plume=92,
    ),
    # 몸을 길게 뻗어 뿔로 들이받는다
    "strike": Beast(
        head=(47, 70), tilt=-24, lean=-42, mouth="grit", bell=-14, sway=9, hang=(74, 109), coils=(0.74, 0.86, 0.97),
        spine=((66, 78, 16), (82, 74, 18), (98, 75, 17), (110, 81, 15)),
        nf=Limb(((78, 88, 11), (62, 100, 8.5), (46, 107, 7)), (36, 110), 190),
        ff=Limb(((68, 86, 9), (44, 100, 7), (26, 98, 6)), (18, 96), 176),
        nh=Limb(((112, 88, 12), (120, 103, 9), (131, 113, 6.5)), (129, 124)),
        fh=Limb(((102, 88, 11), (108, 106, 8), (118, 116, 6)), (112, 124)),
        haunch=(110, 84, 16), tail=((120, 74), (128, 67), (127, 55)), plume=70,
    ),
    # 앞발로 땅을 쳐서 금줄을 튕긴다
    "cast": Beast(
        head=(62, 50), tilt=4, mouth="roar", bell=16, sway=2,
        spine=((70, 76, 16), (78, 88, 19), (91, 99, 20), (100, 105, 18)),
        nf=Limb(((84, 86, 11), (74, 106, 9), (60, 116, 7.5)), (53, 124)),
        ff=Limb(((62, 84, 9), (44, 102, 8), (30, 115, 6.5)), (24, 124)),
        nh=Limb(((106, 108, 12), (96, 114, 9), (102, 119, 7)), (92, 124)),
        fh=None, haunch=(107, 103, 18), tail=((119, 113), (129, 107), (131, 93), (126, 82)), plume=100,
    ),
    # 벌렁 젖혀진다
    "hurt": Beast(
        head=(70, 48), tilt=16, eyes="tight", mouth="ow", bell=16, sway=-3, hang=(54, 113), coils=(0.6, 0.74, 0.88),
        spine=((76, 76, 16), (82, 88, 19), (93, 99, 20), (101, 105, 18)),
        nf=Limb(((84, 86, 10), (66, 99, 8.5), (51, 98, 7)), (43, 96), 160),
        ff=Limb(((68, 80, 9), (50, 80, 7.5), (38, 68, 6.5)), (33, 62), 116),
        nh=Limb(((104, 110, 12), (88, 115, 9), (80, 118, 7)), (74, 124)),
        fh=None, haunch=(105, 104, 18), tail=((116, 113), (126, 112), (126, 100)), plume=92,
    ),
    # 뿔이 돌탑에 박혀 뒷발만 버둥거린다
    "stuck": Beast(
        head=(68, 78), tilt=-26, lean=-46, eyes="cross", mouth="wavy", bell=-10, sway=2, hang=(85, 114), coils=(),
        spine=((82, 84, 16), (94, 76, 17), (106, 66, 16), (113, 61, 14)),
        nf=Limb(((90, 94, 10), (72, 108, 8), (54, 108, 7)), (46, 106), 180),
        ff=Limb(((80, 94, 9), (64, 110, 7), (58, 117, 6)), (52, 124)),
        nh=Limb(((114, 70, 12), (122, 88, 8.5), (127, 99, 6.5)), (127, 107), -70),
        fh=Limb(((104, 80, 11), (106, 100, 8), (110, 115, 6)), (106, 124)),
        haunch=(112, 68, 15), tail=((120, 54), (128, 48), (128, 38)), plume=100,
    ),
}


def pagoda(a: Big) -> None:
    """뿔이 박힌 돌탑. 이끼가 앉고 금이 갔다"""
    ramp = [ROCK[2], IV[0], IV[1], IV[2], IV[3]]

    def slab(x0: float, y0: float, x1: float, y1: float, lip: float = 0) -> np.ndarray:
        return a.puff(a.shape([(x0 + lip, y0), (x1 - lip, y0), (x1, y1), (x0, y1)], False), ramp, 5, sep=INK, full=True, bias=-0.02)

    m = slab(1, 112, 41, 125)
    m |= slab(6, 58, 36, 112)
    top = slab(1, 46, 42, 58, 7)
    a.line([(3, 54), (41, 54)], IV[0], top)
    knob = a.ell(21, 41, 8, 6, ramp, sep=INK, full=True)
    a.line([(13, 42), (29, 42)], IV[0], knob)
    # 몸돌에 새긴 문
    a.line([(13, 108), (13, 82), (29, 82), (29, 108)], IV[0])
    a.line([(14, 108), (14, 83), (28, 83)], IV[3])
    a.ell(26, 96, 1.6, 1.6, [IV[0]])
    # 뿔이 박힌 자리에서 갈라진 금
    for q in ([(36, 70), (28, 68), (24, 62), (18, 60)], [(36, 74), (29, 78), (25, 76), (19, 80)], [(28, 68), (22, 71), (15, 70)], [(29, 78), (28, 86)]):
        a.line(q, INK, m)
    rng = np.random.default_rng(4)
    for _ in range(46):
        x, y = int(rng.integers(3, 40)), int(rng.integers(48, 124))
        a.tone(m & (a.xx == x) & (a.yy == y), ramp, -1)
    moss(a, 12, 47, 8, top)
    moss(a, 34, 113, 6, a._alpha() & (a.xx < 41) & (a.yy > 111))


def puffs(a: Big, items: Sequence[tuple[float, float, float]]) -> None:
    """흙먼지"""
    def draw(c: Big) -> None:
        for x, y, r in items:
            c.ell(x, y, r, r * 0.84, [PAPER[1], PAPER[2], PAPER[3], GLOW], sep=INK, full=True, clip=c.yy < KFOOT, bias=0.1)
        px = np.array(c.cv.im)
        px[0] = px[:, 0] = px[:, -1] = 0
        c.cv.im = Image.fromarray(px, "RGBA")
    over(a, draw)


def grit(a: Big, pts: Sequence[Pt]) -> None:
    """튀는 돌 부스러기"""
    def draw(c: Big) -> None:
        for x, y in pts:
            c.ell(x, y, 1.6, 1.3, [ROCK[4], IV[2]])
    over(a, draw)


def line_rope(a: Big, b: float) -> None:
    """쥔 주먹에서 드리워 땅에 반듯하게 놓은 금줄. 주먹 위로 끝동이 비어져 나온다"""
    straw(a, [(30, 71 + b), (24, 75 + b), (22, 86 + b), (20, 92 + b), (18 - b, 101), (17 - b * 1.6, 111), (21, 119.6), (32, 121.6), (46, 121.6), (60, 121.6)])
    for x, y, kind in ((13, 95, "paper"), (24, 96, "pepper"), (24, 107, "paper"), (12, 108, "pine")):
        charmed(a, (x - b, y + b), kind, -b * 1.6, 1)


def haetae(name: str) -> Big:
    d = POSES[name]
    a = beast(d)
    if name in ("idle", "breathe"):
        b = 1.6 if name == "breathe" else 0
        line_rope(a, b)
        # 줄은 두 발 밑을 지난다
        big_paw(a, *d.nf.paw, False)
        fist(a, *d.ff.paw, 160, True)
    elif name == "stuck":
        pagoda(a)
    a = finish(a, KFOOT)
    commotion(a, name)
    return a


def commotion(a: Big, name: str) -> None:
    """외곽선을 두른 뒤에 얹는 금줄과 먼지, 자국"""
    if name == "ready":
        puffs(a, [(38, 121, 4), (44, 119, 2.8), (12, 122, 3)])
        grit(a, [(8, 114), (5, 119)])
        dash(a, [(8, 104, 14, 106), (6, 110, 12, 111)])
    elif name == "strike":
        dash(a, [(34, 122, 60, 122), (46, 118, 62, 118), (66, 123, 86, 123)], WHITE, 0.8)
        # 뿔끝에서 갈라지는 바람
        dash(a, [(4, 38, 12, 43), (2, 46, 8, 48), (3, 60, 9, 58)], WHITE, 0.8)
        puffs(a, [(139, 121, 3), (98, 121, 3.6), (92, 123, 2)])
    elif name == "cast":
        def lash(c: Big) -> None:
            straw(c, [(24, 116), (10, 104), (7, 88), (17, 76), (22, 62), (12, 48), (8, 34)])
            for p, k, s in (((8, 96), "paper", -2), ((16, 78), "pepper", 3), ((20, 66), "paper", 3), ((13, 50), "pine", 0), ((9, 37), "paper", -3)):
                charmed(c, p, k, s, 0.9)
        over(a, lash)
        puffs(a, [(6, 121, 4), (13, 122, 3), (38, 121, 4), (70, 122, 3)])
        grit(a, [(4, 110), (18, 112)])
    elif name == "hurt":
        def loose(c: Big) -> None:
            # 손에서 풀려 구불구불 떨어진다. 고리를 지으면 올가미로 보인다
            straw(c, [(36, 76), (24, 77), (12, 82), (8, 92), (18, 101), (20, 110), (8, 116), (6, 121)])
            charmed(c, (8, 88), "paper", -2, 0.8)
            charmed(c, (20, 104), "pepper", 3, 0.8)
        over(a, loose)
        for x, y in ((24, 36), (120, 40), (112, 24)):
            star(a, x, y)
    elif name == "stuck":
        grit(a, [(6, 36), (36, 36), (45, 52)])
        for x, y in ((100, 38), (108, 32), (50, 48)):
            a.grid(x, y, ["..k..", ".kbk.", "kbbbk", "kbwbk", ".kkk."], {"k": INK, "b": BLUE[4], "w": WHITE})
        dash(a, [(138, 96, 141, 92), (139, 108, 142, 110)], WHITE, 0.8)


# ================================================================ 노리개
def charm() -> Cv:
    """염주. 구슬 하나만 붉다. 24x24"""
    a = Big(24, 24)
    # 아래 구슬에 매단 금빛 술
    a.cv.grid(9, 18, ["..yd..", "..od..", ".yood.", "yoyodo", "ykykod"], {"y": BRASS[3], "o": BRASS[2], "d": BRASS[1], "k": INK})
    wood = {"w": FOX[3], "h": LACQ[4], "r": LACQ[3], "d": LACQ[1]}
    for x, y in ((10, 1), (15, 3), (18, 7), (16, 12), (5, 3), (2, 7), (4, 12)):
        a.cv.grid(x, y, [".hr.", "hwrr", "rrrd", ".dd."], wood)
    a.cv.grid(9, 13, [".hhr.", "hwhrr", "hhrrd", "rrrdd", ".rdd."], {"w": GLOW, "h": RED[3], "r": RED[2], "d": RED[1]})
    # 구슬 사이로 보이는 끈
    a.cv.dots([(14, 3), (9, 3), (18, 6), (5, 7), (18, 11), (4, 11), (14, 15), (8, 15)], DIRT[2])
    return a.outline().cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "lotuslamp": lotuslamp, "kaloula": kaloula, "stonelion": stonelion, "stoneturtle": stoneturtle,
}


def inspect_king(name: str, cv: Cv) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    low = int(np.nonzero(px[:, :, 3])[0].max())
    assert low == KFOOT, f"{name}: 발바닥 y={low}, 기대 {KFOOT}"


def show(out: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"
    out.mkdir(parents=True, exist_ok=True)
    page = Image.new("RGBA", (KW * 12, 192 * 4 + KH * 12 + KH * 2 + 20), rgba(dark))

    def put(im: Image.Image, x: int, y: int, k: int, bg: str) -> None:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        page.paste(cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST), (x, y))

    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    put(small, 0, 0, 4, light)
    put(small.crop((0, 0, 96, 192)), 970, 0, 4, dark)
    for i, (k, bg) in enumerate(((7, light), (7, dark), (1, light))):
        put(icon, 1380, i * 176, k, bg)
    for i in range(3):
        put(big.crop((KW * 3 * i, 0, KW * 3 * (i + 1), KH)), 0, 768 + i * KH * 4, 4, dark if i == 1 else light)
    y = 768 + KH * 12 + 10
    put(big, 0, y, 1, light)
    put(black(big), 0, y + KH, 1, light)
    for i, (im, bg) in enumerate(((small, light), (small, dark), (black(small), light))):
        put(im, KW * 7 + 10 + i * 245, y, 1, bg)
    page.convert("RGB").save(out / "all.png")
    for i in range(4):
        preview(big.crop((KW * 2 * i, 0, KW * 2 * (i + 1), KH)), out / f"king_{i}.png", 5, dark if i == 1 else light)
    for name, bg in (("grass", light), ("cave", dark)):
        preview(small, out / f"mobs_{name}.png", 6, bg)


def main() -> None:
    small = sheet([[draw(f).cv for f in range(5)] for draw in MOBS.values()], 48, 48)
    kings = [haetae(n).cv for n in COLS]
    big, icon = sheet([kings], KW, KH), charm().im
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    check("mobs_lanternyard", small)
    for n, cv in zip(COLS, kings):
        inspect_king(f"haetae {n}", cv)
    for n, im in (("boss_haetae", big), ("charm", icon)):
        assert not off_palette(im), f"{n}: 팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0].im)[:, :, 3])[0].min())
    save(small, "mobs_lanternyard.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_haetae.png", {
        "fw": KW, "fh": KH, "ox": 76, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(COLS)}],
    })


if __name__ == "__main__":
    main()
