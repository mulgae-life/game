"""곁 사냥터 "공룡 골": 갈퀴발톱, 볏공룡, 갑옷공룡, 익룡과 왕 폭군 도마뱀, 술래 깃발 노리개.

실행: python3 tools/art/den_dinovale.py [--preview 폴더]
결과: public/assets/mobs_dinovale.png/json(48x48, 다섯 칸씩 네 줄)
      public/assets/boss_tyrant.png/json(176x144. 첫 줄은 등을 돌리고 세는 술래, 둘째 줄은 돌아본 술래)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 왕의 첫 줄만 오른쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from den_crocriver import blob, drip, over, part, slab, star, streak
from den_graveyard import Quick
from mob_kit import _L, WHITE, Pt, Ramp, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
IV, DIRT, PAPER, ROCK = P["ivory"], P["dirt"], P["paper"], P["rock"]
RED, ROSE, FOX, BRASS, SKIN, LACQ, FIRE = P["red"], P["rose"], P["fox"], P["brass"], P["skin"], P["lacquer"], P["fire"]
STEEL, BLUE, TEAL, WATER, PUR = P["steel"], P["blue"], P["teal"], P["water"], P["purple"]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

LG = {
    "k": INK, "w": WHITE, "i": IV[2], "I": IV[1], "y": BRASS[3], "Y": BRASS[2], "b": BLUE[3], "B": BLUE[2],
    "e": STEEL[4], "s": STEEL[3], "S": STEEL[2], "r": RED[2], "R": RED[1], "p": ROSE[2], "o": FOX[2], "d": DIRT[2], "D": DIRT[3],
}


# ---------------------------------------------------------------- 갈퀴발톱
RAP = [FOX[0], FOX[1], FOX[2], FOX[3]]
RAP_FAR = [LACQ[1], FOX[0], FOX[1]]
CREAM = [PAPER[1], PAPER[2], PAPER[3], IV[3]]
QUILL = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
CLAW = [IV[1], IV[2], IV[3], WHITE]
RL = {**LG, "l": FOX[3], "L": FOX[2]}

# 눈동자를 한가운데 두면 네모난 안경으로 보인다. 모두 앞쪽 테에 붙인다
R_EYE = [
    ".kkkk.kkkk.",
    "kLLLLkLLLLk",
    "kkkwwkkkwwk",
    "kkkwwkkkwwk",
    "kwwwwkwwwwk",
    ".kkkk.kkkk.",
]
R_SHUT = [
    ".kkkk.kkkk.",
    "kllllklllLk",
    "kllllklllLk",
    "kkkkkkkkkkk",
    ".LLLL.LLLL.",
]
R_WINK = [
    "......kkkkk",
    ".kkkk.kwwwwk",
    "kllllkwwwwwk",
    "kkkkkkwkkwwk",
    "kllllkwkkwwk",
    ".kkkk.kwwwk.",
    ".......kkk..",
]
R_MAD = [
    "kk.......kk",
    "kLkk...kkLk",
    "kwLLkkkLLwk",
    "kkkwwkkkwwk",
    "kkkwwkkkwwk",
    "kwwwwkwwwwk",
    ".kkkk.kkkk.",
]
# 질끈 감은 눈. 테를 두르면 숫자나 안경으로 보인다
R_OUCH = [
    ".wwww...wwww.",
    "wkwwwwkwwwwkw",
    "wwkkwwkwwkkww",
    "wwwwkwkwkwwww",
    "wwkkwwkwwkkww",
    "wkwwwikiwwwkw",
    ".iiii...iiii.",
]
WHISTLE = [
    "kkkk..",
    "kwesk.",
    "kekSsk",
    ".kesSk",
    "..kkk.",
]


def feather(a: Big, root: Pt, tip: Pt, w: float = 1.8, ramp: Ramp = QUILL, end: str = IV[3]) -> None:
    """끝이 흰 깃 하나"""
    mid = ((root[0] + tip[0]) / 2, (root[1] + tip[1]) / 2 + 0.5)
    part(a, [root, mid, tip], [w * 0.7, w, 0.7], ramp, 0.12, tip=([end], 0.8))


def sickle(a: Big, p: Pt, deg: float, k: float = 1) -> None:
    """낫 같은 발톱. p는 뿌리, deg는 솟는 쪽이고 끝은 앞으로 휜다"""
    q = [p]
    for turn, ln in ((0, 2.4), (32, 2.8), (66, 3), (104, 3.4)):
        q.append(polar(q[-1], deg + turn, ln * k))
    # 뿌리를 어둡게 두지 않으면 흰 양말로 보인다
    part(a, q, [1.5 * k, 1.45 * k, 1.25 * k, 0.9 * k, 0.4], [ROCK[1], ROCK[3], ROCK[4], ROCK[5]], 0.1, tip=(CLAW, 0.2))


def claw_leg(a: Big, pts: Sequence[Pt], toe: float = 180, claw: float = 104, far: bool = False, k: float = 1) -> None:
    """pts는 엉덩이, 무릎, 발목, 발"""
    c = RAP_FAR if far else RAP
    hip, knee, ankle, foot = pts
    part(a, [ankle, foot], [1.7, 1.6], c, 0.1)
    part(a, [knee, ankle], [2.7, 1.7], c, 0.1)
    part(a, [hip, knee], [5, 2.9], c, 0.08)
    part(a, [foot, polar(foot, toe, 5.4)], [1.7, 1.3], c, 0.2)
    sickle(a, polar(foot, toe, 2), claw, k)


def raptor_arm(a: Big, pts: Sequence[Pt], plume: Sequence[Pt], fingers: Sequence[float], far: bool = False) -> None:
    c = RAP_FAR if far else RAP
    s, e, h = pts
    for i, t in enumerate(plume):
        u = i / max(1, len(plume) - 1)
        feather(a, (h[0] + (e[0] - h[0]) * (0.3 + u * 0.7), h[1] + (e[1] - h[1]) * (0.3 + u * 0.7)), t)
    part(a, [s, e, h], [2.3, 1.8, 1.5], c, 0.15)
    for d in fingers:
        part(a, [h, polar(h, d, 3.8)], [1.2, 0.6], c, 0.2)


def tape(a: Big, pts: Sequence[Pt]) -> None:
    """눈금이 있는 줄자"""
    part(a, pts, [1.5] * len(pts), [BRASS[2], BRASS[3], FIRE[4]], 0.25)
    s = spline([a.at(*p) for p in pts], 24)
    acc = 0.0
    for p, q in zip(s, s[1:]):
        acc += math.hypot(*(q - p))
        if acc >= 3:
            acc = 0
            a.cv.px(math.floor(q[0] + 0.5), math.floor(q[1] + 0.5), INK)


def raptor_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, gape: float = 0, perk: float = 0) -> None:
    """좁고 긴 주둥이. (x, y)는 두개골 가운데"""
    a.pose(rot, (x, y))
    for i, (tx, ty) in enumerate(((9.6, -8.4), (12.4, -3.6), (11, 1.4))):
        feather(a, (x + 2.6, y - 2.6 + i * 1.6), (x + tx, y + ty - perk * (1 - i * 0.3)), 2)
    if gape:
        jaw = part(a, [(x - 1, y + 3), (x - 6, y + 4 + gape * 0.7), (x - 11, y + 4 + gape)], [2.4, 1.7, 1], RAP, 0)
        m = a.shape([(x - 1, y + 1), (x - 12, y + 2.6), (x - 10.6, y + 3.4 + gape), (x - 2, y + 5)], False)
        paint(a, m & ~jaw, RED[0])
        part(a, [(x - 3, y + 3.6), (x - 8, y + 3 + gape * 0.8)], [1.2, 0.8], [ROSE[1], ROSE[2]], 0.2)
    sk = blob(a, x, y, 6, 5.2, RAP, bias=0.12)
    sn = a.limb([(x - 1, y + 1), (x - 7, y + 1.6), (x - 12.6, y + 2.4)], [4, 3, 2.2], RAP, sep=INK, full=True, bias=0.18)
    a.limb([(x + 0.6, y + 0.4), (x - 5, y + 1.2)], [4.4, 3], RAP, clip=sk | sn, bias=0.14)
    if not gape:
        a.line([(x - 13, y + 3.6), (x - 6, y + 4.2), (x - 2, y + 3), (x, y + 1.6)], INK, sk | sn)
        a.limb([(x - 11, y + 5), (x - 4, y + 5)], [0.9, 0.9], CREAM[1:3], clip=sk | sn)
    else:
        for i in (-10, -7, -4):
            a.stamp(x + i, y + 4, [(0, 0), (0, 1)], WHITE)
    a.stamp(x - 13, y + 1, [(0, 0)], INK)
    face(a, x - 1.4, y - 2.6, eyes, RL)
    a.pose()


def raptor_body(a: Big, chest: Pt, hip: Pt, neck: Pt) -> None:
    m = part(a, [chest, ((chest[0] + hip[0]) / 2, (chest[1] + hip[1]) / 2 + 0.6), hip], [4.8, 5.6, 5.6], RAP, 0.02)
    n = a.limb([chest, ((chest[0] + neck[0]) / 2 - 1, (chest[1] + neck[1]) / 2), neck], [4.4, 3.4, 3.2], RAP, sep=INK, full=True, bias=0.06)
    a.limb([chest, hip], [4, 4.6], RAP, clip=m, bias=0.02)
    # 가슴에서 배로 이어지는 흰 자리와 등의 줄무늬
    dx, dy = hip[0] - chest[0], hip[1] - chest[1]
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    a.limb([(neck[0] - 2.4, neck[1] + 2), (chest[0] - uy * -1 - 3.2, chest[1] + 2), (hip[0] - uy * 4 - 1, hip[1] + ux * 4.4)], [1.6, 2.8, 2.4], CREAM, clip=m | n, bias=0.12)
    for t in (0.2, 0.55, 0.9):
        px, py = chest[0] + dx * t, chest[1] + dy * t
        a.limb([(px + uy * 6, py - ux * 6), (px + uy * 1.6, py - ux * 1.6)], [1, 0.5], [LACQ[2]], clip=m)


def raptor_tail(a: Big, pts: Sequence[Pt], fan: Sequence[Pt]) -> None:
    for t in fan:
        feather(a, pts[-1], t, 2)
    m = part(a, pts, np.linspace(4, 1.3, len(pts)).tolist(), RAP, 0.05)
    s = spline(pts, 20)
    for t in (0.25, 0.5, 0.75):
        x, y = s[int(t * (len(s) - 1))]
        a.limb([(x, y - 4), (x, y)], [0.9, 0.5], [LACQ[2]], clip=m)


def clawdino(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        raptor_tail(a, [(33, 26), (39, 26), (43, 22 - b), (44, 16 - b * 2)], [(39 - b, 9 - b * 2), (43 - b, 6 - b), (46, 11 - b * 2)])
        # 틀렸다고 까딱거리는 손가락
        raptor_arm(a, [(21, 23 + b), (14, 26 + b), (9 - b, 21 - b)], [], (100 + b * 34, 200), True)
        claw_leg(a, [(27, 28), (20, 34), (22, 39), (17, 43.4)], far=True, k=0.95)
        raptor_body(a, (23, 21.6 + b), (31, 26 + b * 0.5), (18, 14 + b * 2))
        claw_leg(a, [(32, 28 + b * 0.5), (30, 35), (37, 39), (33, 43.4)], k=1.05)
        raptor_head(a, 17, 10 + b * 2, R_SHUT if b else R_EYE, perk=b * 2)
        tape(a, [(23, 16 + b * 2), (20.4, 18 + b * 2), (24, 21 + b), (26, 26 + b)])
        # 몸통을 가로지르는 팔은 선이 뒤엉키므로 앞으로 모은다
        raptor_arm(a, [(23.6, 24 + b), (21, 30 + b), (13, 30 + b * 2)], [(16, 36 + b), (20, 37 + b), (25, 36 + b)], (160, 215))
        a.cv.grid(15, 20 + b * 2, WHISTLE, LG)
    elif f == 2:
        # 한쪽 눈을 감고 발톱 끝으로 빈틈을 겨눈다
        raptor_tail(a, [(35, 31), (41, 31), (45, 25), (44, 18)], [(39, 12), (43, 9), (46, 13)])
        claw_leg(a, [(34, 31), (31, 37), (37, 40), (33, 43.4)], far=True)
        raptor_body(a, (28, 24), (34, 30), (25, 15))
        raptor_head(a, 25, 11, R_WINK, 4, perk=2)
        tape(a, [(30, 17), (27, 20), (29, 25), (31, 32)])
        claw_leg(a, [(33, 31), (24, 30), (19, 36), (12, 32)], 160, 96, k=1.3)
        raptor_arm(a, [(32, 25), (38, 30), (33, 34)], [(39, 39), (43, 35)], (170, 210))
        a.cv.grid(21, 21, WHISTLE, LG)
    elif f == 3:
        # 뛰어올라 위에서 아래로 긋는다
        raptor_tail(a, [(36, 24), (41, 22), (44, 17), (45, 12)], [(40, 6), (44, 4), (46, 8)])
        claw_leg(a, [(35, 25), (40, 31), (35, 35), (39, 39)], 200, 110, True, 0.9)
        raptor_body(a, (27, 19), (34, 24), (22, 14))
        raptor_head(a, 21, 11, R_MAD, 2, 4, 3)
        tape(a, [(27, 15), (25, 18), (28, 21), (30, 24)])
        claw_leg(a, [(33, 26), (25, 25), (22, 32), (15, 31)], 176, 100, k=1.65)
        raptor_arm(a, [(31, 20), (36, 15), (41, 14)], [(42, 27), (38, 26)], (340, 30))
        a.cv.grid(19, 21, WHISTLE, LG)
    else:
        # 두 발톱이 줄자에 걸려 엉덩방아를 찧는다
        raptor_tail(a, [(36, 39), (41, 41), (44.6, 39), (45, 34)], [(40, 30), (43.6, 27), (46.4, 29)])
        raptor_arm(a, [(26, 26), (19, 26), (15, 20)], [(18, 32), (22, 32)], (90, 130, 170), True)
        claw_leg(a, [(31, 36), (23, 32), (17, 35), (11, 33)], 110, 60, True, 0.9)
        raptor_body(a, (28, 26), (33, 37), (25, 19))
        raptor_head(a, 25, 14, R_OUCH, 12, 3, perk=-3)
        claw_leg(a, [(33, 38), (24, 37), (19, 42), (12, 42)], 110, 60)
        raptor_arm(a, [(31, 27), (38, 25), (41, 17)], [(45.4, 22), (43, 26)], (50, 90, 130))
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(3, 14), (3, 18)], [(1, 16), (5, 16)]])
    elif f == 3:
        streak(a, [[(10, 4), (5, 9), (2, 16), (1, 23)], [(11, 4), (6, 9), (3, 16), (2, 23)], [(8, 9), (5, 14), (4, 20)]])
        streak(a, [[(22, 43), (28, 43)], [(18, 41), (21, 41)]], IV[3])
    elif f == 4:
        over(a, lambda c: tape(c, [(19, 31), (16.4, 36), (19, 42.6)]))
        star(a, (3, 13), (38, 3))
    return a


# ---------------------------------------------------------------- 볏공룡
DUCK = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
DUCK_FAR = [BRASS[0], BRASS[0], BRASS[1]]
BILL = [FOX[1], FOX[3], P["glow"][0], IV[3]]
COAT = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
HOT = [RED[1], RED[2], RED[3], FOX[3]]
CL = {**LG, "l": BRASS[3], "L": BRASS[2]}

C_EYE = [
    ".kkkk.kkkkk.",
    "kLLLLkLLLLLk",
    "kkkwwkkkwwwk",
    "kkkwwkkkwwwk",
    "kwwwwkwwwwwk",
    ".kkkk.kkkkk.",
]
C_SHUT = [
    ".kkkk.kkkkk.",
    "kllllkllllLk",
    "kllllkllllLk",
    "kkkkkkkkkkkk",
    ".LLLL.LLLLL.",
]
C_TIGHT = R_OUCH
C_MAD = [
    "kk........kk",
    "kLkk....kkLk",
    "kwLLkkkkLLwk",
    "kkkwwkkkwwwk",
    "kkkwwkkkwwwk",
    "kwwwwkwwwwwk",
    ".kkkk.kkkkk.",
]
C_WIDE = [
    ".kkkk.kkkkk.",
    "kwwwwkwwwwwk",
    "kwwwwkwwwwwk",
    "kwwkwkwkwwwk",
    "kwwwwkwwwwwk",
    ".kkkk.kkkkk.",
]


def horn(a: Big, pts: Sequence[Pt], r: float, bell: tuple[float, float, float], hot: bool = False, plugged: bool = False) -> None:
    """뒤통수에서 말려 올라 앞을 보는 나팔 볏. bell은 나팔 입의 반지름 둘과 기울기"""
    n = len(pts)
    rr = [r * 1.15] + [r] * (n - 3) + [r * 1.25, bell[1] * 0.86]
    m = part(a, pts, rr, HOT if hot else DUCK, 0.05, tip=(HOT, 0.42 if not hot else 0))
    s = spline(pts, 20)
    # 놋쇠 관의 이음매
    for t in (0.34, 0.56):
        i = int(t * (len(s) - 1))
        (x, y), (x2, y2) = s[i], s[i + 2]
        d = math.hypot(x2 - x, y2 - y) or 1
        nx, ny = -(y2 - y) / d, (x2 - x) / d
        a.limb([(x + nx * r * 1.3, y + ny * r * 1.3), (x - nx * r * 1.3, y - ny * r * 1.3)], [0.9, 0.9], [FIRE[4]], clip=m)
    x, y = pts[-1]
    blob(a, x, y, bell[0] + 1, bell[1], [RED[2], RED[3], FOX[3], FIRE[4]], bell[2], 0.2)
    a.ell(x - 0.5, y, bell[0], bell[1] - 1.4, [RED[0]], bell[2])
    if plugged:
        # 놀이터에서 굴러온 줄무늬 공
        q = blob(a, x - 1, y, 4.8, 4.8, [IV[2], IV[3], WHITE], bias=0.2)
        a.limb([(x - 3, y - 6), (x - 0.6, y), (x - 2.4, y + 6)], [1.2] * 3, [BLUE[2], BLUE[3]], clip=q)
        a._sep(q, INK, True)


def duck_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, gape: float = 0, cheek: float = 0) -> None:
    a.pose(rot, (x, y))
    if gape:
        jaw = part(a, [(x - 2, y + 4), (x - 7, y + 5 + gape * 0.8), (x - 11.4, y + 5 + gape)], [2.4, 2, 1.8], BILL, 0)
        m = a.shape([(x - 1, y + 2), (x - 12, y + 3), (x - 11, y + 4 + gape), (x - 3, y + 6 + gape * 0.4)], False)
        paint(a, m & ~jaw, RED[0])
        part(a, [(x - 4, y + 5), (x - 9, y + 4 + gape * 0.8)], [1.6, 1.2], [ROSE[1], ROSE[2]], 0.2)
    blob(a, x, y, 6.6, 6, DUCK, bias=0.14)
    # 끝이 넓적하게 벌어진 오리 주둥이
    m = slab(a, [(x - 2, y - 0.4), (x - 7, y + 0.8), (x - 11.6, y - 0.4), (x - 13.6, y + 1.6), (x - 13, y + 4.2), (x - 8, y + 5), (x - 2, y + 5.2), (x + 0.4, y + 2.4)], BILL, 3, bias=0.12)
    if not gape:
        a.line([(x - 13, y + 3.6), (x - 7, y + 3.6), (x - 1, y + 4), (x + 1, y + 2)], FOX[1], m)
    a.stamp(x - 9, y + 1, [(0, 0), (1, 0)], INK)
    if cheek:
        blob(a, x + 2, y + 4.4, 4 + cheek, 3.4 + cheek, [RED[2], RED[3], FOX[3], SKIN[3]], bias=0.05)
    else:
        a.ell(x + 2.6, y + 3, 2, 1.4, [RED[3]])
    face(a, x - 0.4, y - 3.4, eyes, CL)
    a.pose()


def epaulet(a: Big, x: float, y: float, rot: float = 0) -> None:
    """금술이 늘어진 견장"""
    a.pose(rot, (x, y))
    for i in (-4, -2, 0, 2, 4):
        a.limb([(x + i, y + 1), (x + i * 1.15, y + 4.6)], [0.95, 0.8], [BRASS[2], FIRE[4]] if i % 4 else [BRASS[3]], sep=INK, full=True)
    blob(a, x, y, 5.4, 2.3, [RED[1], RED[2], RED[3]], bias=0.2)
    a.pose()


def baton(a: Big, p: Pt, deg: float, up: float = 14, down: float = 6) -> None:
    """금빛 공이 달린 지휘봉. p는 쥔 자리"""
    part(a, [polar(p, deg + 180, down), polar(p, deg, up)], [0.95, 0.95], [IV[2], WHITE], 0.3)
    blob(a, *polar(p, deg, up + 1), 2.6, 2.6, [BRASS[1], BRASS[2], BRASS[3], FIRE[4]], bias=0.15)
    blob(a, *polar(p, deg + 180, down), 1.4, 1.4, [BRASS[1], BRASS[3]], bias=0.15)


def duck_body(a: Big, x: float, y: float, rx: float = 8.6, ry: float = 8.8, lean: float = 0) -> None:
    m = blob(a, x, y, rx, ry, DUCK, lean, 0.02)
    j = m & (a.yy < y + ry * 0.5 + (a.xx - x) * 0.1)
    a.puff(j, COAT, 7, bias=0.08)
    edge = j & ~np.roll(j, -1, 0)
    paint(a, edge, BRASS[2])
    # 앞섶의 금줄과 단추
    for i, k in enumerate((-4, -1, 2)):
        a.line([(x - rx + 1, y + k), (x - rx * 0.24, y + k + 0.6)], BRASS[2], j)
        a.stamp(x - rx * 0.24, y + k + 0.6, [(0, 0), (0, 1), (1, 0), (1, 1)], BRASS[3])


def duck_leg(a: Big, hip: Pt, foot: Pt, far: bool = False, toe: float = 0) -> None:
    c = DUCK_FAR if far else DUCK
    x, y = foot
    part(a, [hip, (x + 1, y - 3), (x, y)], [4.2, 2.8, 2], c, 0.2)
    part(a, [(x + 1.6, y), (x - 4, y - toe)], [1.7, 1.7], BILL[:3] if not far else c, 0.3)
    a.stamp(x - 3, y - toe, [(0, 1)], INK)


def duck_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    part(a, pts, [2.8, 2.6, 2.4][: len(pts)], [BLUE[0], BLUE[1], BLUE[2]] if far else COAT, 0.12)
    x, y = pts[-1]
    blob(a, x, y, 2.5, 2.4, DUCK_FAR if far else DUCK, bias=0.2)


def crestdino(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        part(a, [(32, 37), (40, 41), (45, 37 - b), (45 - b, 30 - b * 3)], [5, 3.6, 2.2, 0.9], DUCK, 0)
        duck_leg(a, (25, 38), (22, 43), True)
        duck_leg(a, (34, 38), (35, 43))
        horn(a, [(18, 18 + b), (27, 18 + b), (36, 16 + b), (38, 10 + b), (33, 7 + b), (25 - b, 8 + b)], 2.5, (2.2, 5.4 + b * 0.4, 6))
        part(a, [(27, 30 + b), (20, 25 + b)], [5, 4.6], DUCK, 0)
        duck_body(a, 29, 32 + b * 0.5, ry=8.2 + b * 0.5)
        duck_head(a, 17, 21.4 + b, C_SHUT if b else C_EYE)
        baton(a, (15, 37), 156 + b * 32, 9, 4)
        duck_arm(a, [(32, 30 + b), (27, 37), (17, 37)])
        epaulet(a, 32, 27 + b, 6)
    elif f == 2:
        # 볼과 볏이 붉게 부푼다
        part(a, [(33, 38), (41, 42), (45, 39), (46, 33)], [5, 3.6, 2.2, 0.9], DUCK, 0)
        duck_leg(a, (27, 39), (22, 43), True)
        duck_leg(a, (34, 39), (36, 43))
        horn(a, [(21, 19), (29, 20), (38, 18), (41, 11), (35, 7), (26, 8.4)], 3.9, (2.6, 6.8, 8), True)
        part(a, [(28, 31), (22, 26)], [5, 4.6], DUCK, 0)
        duck_body(a, 30, 34, 10, 8.8)
        duck_head(a, 19, 23.4, C_TIGHT, 4, 0, 2)
        baton(a, (17, 38), 172, 11, 4)
        duck_arm(a, [(33, 31), (28, 38), (19, 38)])
        epaulet(a, 34, 28, 10)
    elif f == 3:
        # 몸을 앞으로 던지며 나팔을 터뜨린다
        part(a, [(35, 33), (42, 32), (45, 26), (45, 20)], [5, 3.6, 2.2, 0.9], DUCK, 0)
        duck_leg(a, (29, 36), (20, 43), True)
        duck_leg(a, (36, 36), (39, 43))
        horn(a, [(24, 18), (32, 18), (40, 15), (41, 9), (36, 6.4), (26, 9)], 2.9, (3.2, 8, 10), True)
        part(a, [(29, 29), (23, 25)], [5, 4.8], DUCK, 0)
        duck_body(a, 32, 32, 9.4, 8.2, -14)
        duck_head(a, 21, 23.4, C_MAD, -2, 5)
        baton(a, (14, 38), 196, 9, 5)
        duck_arm(a, [(34, 29), (28, 37), (16, 38)])
        epaulet(a, 34, 26, 4)
    else:
        # 공이 볏에 박혀 소리가 볼로 몰린다
        part(a, [(33, 38), (41, 42), (45, 38), (44, 31)], [5, 3.6, 2.2, 0.9], DUCK, 0)
        duck_leg(a, (26, 38), (19, 42), True, 2)
        duck_leg(a, (33, 39), (32, 43))
        horn(a, [(21, 19), (29, 19), (38, 17), (40, 11), (35, 8), (26, 9)], 3.4, (2.4, 6, 8), True, True)
        duck_arm(a, [(25, 31), (16, 36), (9, 34)], True)
        part(a, [(28, 31), (22, 26)], [5, 4.6], DUCK, 0)
        duck_body(a, 30, 34)
        duck_head(a, 19, 23.4, C_WIDE, 8, 0, 3.4)
        duck_arm(a, [(34, 31), (41, 31), (43, 25)])
        epaulet(a, 34, 28, 12)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(14, 4), (17, 6)], [(12, 11), (16, 11)], [(31, 1), (31, 2)]], RED[3])
    elif f == 3:
        for i, r in enumerate((6, 9.4, 12.6)):
            c = [polar((21 - i * 1.6, 9), t, r) for t in np.linspace(180 - 46, 180 + 46, 12)]
            streak(a, [c], (WHITE, FIRE[4], BRASS[3])[i])
            streak(a, [[(x + 1, y) for x, y in c]], (WHITE, FIRE[4], BRASS[3])[i])
    elif f == 4:
        over(a, lambda c: baton(c, (6, 40), 60, 4, 4))
        star(a, (9, 6))
        drip(a, (2, 12))
    return a


# ---------------------------------------------------------------- 갑옷공룡
ANK = [PUR[1], PUR[2], PUR[3], PUR[4]]
ANK_FAR = [PUR[0], PUR[1], PUR[2]]
IRON = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
FORGE = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
AL = {**LG, "l": PUR[4], "L": PUR[3]}

A_EYE = [
    ".kkkk.kkkk.",
    "kLLLLkLLLLk",
    "kkkwwkkkwwk",
    "kkkwwkkkwwk",
    "kwwwwkwwwwk",
    ".kkkk.kkkk.",
]
A_SHUT = [
    ".kkkk.kkkk.",
    "kllllkllllk",
    "kllllkllllk",
    "kkkkkkkkkkk",
    ".LLLL.LLLL.",
]
A_MAD = R_MAD
A_DIZZY = [
    ".kkkkk.kkkkk.",
    "kwwwwwkwwwwwk",
    "kwkkkwkwkkkwk",
    "kwkwkwkwkwkwk",
    "kwkwwwkwkwwwk",
    "kwwkkwkwwkkwk",
    ".kkkkk.kkkkk.",
]


def nail(a: Big, x: float, y: float) -> None:
    """등딱지에 박힌 놋쇠 못대가리"""
    a.stamp(x, y, [(1, 2), (2, 1), (2, 2), (0, 2)], INK)
    a.stamp(x, y, [(0, 0), (1, 0), (0, 1)], BRASS[3])
    a.stamp(x, y, [(1, 1)], BRASS[1])


def anvil_shell(a: Big, x: float, y: float, w: float = 14, h: float = 15, rot: float = 0) -> None:
    """(x, y)는 등딱지 밑단의 가운데"""
    a.pose(rot, (x, y))
    m = slab(a, [(x - w, y), (x - w + 1, y - h * 0.5), (x - w * 0.55, y - h * 0.9), (x, y - h), (x + w * 0.55, y - h * 0.88), (x + w - 1, y - h * 0.5), (x + w, y), (x, y + 1.6)], IRON, 9, bias=0.04)
    # 두드려 이어 붙인 철판의 금
    for i in (-0.36, 0.36):
        a.line([(x + w * i * 0.7, y - h - 1), (x + w * i * 1.1, y - h * 0.5), (x + w * i * 1.2, y + 2)], STEEL[0], m)
    a.line([(x - w, y - h * 0.4), (x, y - h * 0.44), (x + w, y - h * 0.4)], STEEL[0], m)
    for j, xs in ((0.74, (-0.42, 0.0, 0.42)), (0.24, (-0.7, -0.2, 0.2, 0.68))):
        for i in xs:
            nail(a, x + w * i - 0.5, y - h * j - 0.5)
    # 밑단을 두른 두꺼운 테
    part(a, [(x - w - 0.4, y + 0.6), (x, y + 1.8), (x + w + 0.4, y + 0.6)], [1.9, 1.9, 1.9], FORGE, 0.05)
    a.pose()


def maul(a: Big, x: float, y: float, rot: float, k: float = 1) -> None:
    """꼬리 끝의 쇠망치. rot 0이면 자루가 아래로 난다"""
    a.pose(rot, (x, y))
    w, h = 7.4 * k, 4.4 * k
    m = slab(a, [(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)], FORGE, 4, False, 0.02)
    for s in (-1, 1):
        q = slab(a, [(x + s * (w + 0.6), y - h - 1), (x + s * (w - 2.4), y - h - 1), (x + s * (w - 2.4), y + h + 1), (x + s * (w + 0.6), y + h + 1)], [STEEL[2], STEEL[3], STEEL[4], WHITE], 3, False, 0.1)
        m |= q
    # 자루를 감아 죈 놋쇠 띠
    a.line([(x - 1, y - h), (x - 1, y + h)], BRASS[1], m)
    a.line([(x, y - h), (x, y + h)], BRASS[2], m)
    a.line([(x + 1, y - h), (x + 1, y + h)], BRASS[1], m)
    a.pose()


def ank_leg(a: Big, x: float, y: float, far: bool = False, lift: float = 0) -> None:
    c = ANK_FAR if far else ANK
    part(a, [(x + 0.6, y - 7), (x, y - 1.4 - lift)], [3.6, 3.2], c, 0.02)
    for i in (-2.4, 0, 2.4):
        a.stamp(x + i, y - lift + 0.4, [(0, 0), (0, 1)], IV[3] if not far else IV[1])


def apron(a: Big, x: float, y: float, w: float = 5, h: float = 10, sway: float = 0) -> None:
    """목에 건 가죽 앞치마. 밑단이 둥글거나 끈이 길면 가방으로 보인다"""
    for q in ([(x - 3, y + 1), (x - 5.4, y - 3)], [(x + 2.4, y + 1), (x - 0.6, y - 4.4)]):
        a.limb(q, [0.8] * len(q), [FOX[2]], sep=INK, full=True, clip=a._alpha())
    q = [(x - w + 1.4, y), (x + w - 1.4, y), (x + w + sway, y + h), (x - w + sway, y + h)]
    m = a.shape(q, False)
    a._sep(m, INK, True)
    paint(a, m, LACQ[3])
    paint(a, m & (a.xx < x - w * 0.3 + sway * 0.5), LACQ[4])
    paint(a, m & (a.xx > x + w * 0.62 + sway * 0.5), LACQ[2])
    # 밑단의 바늘땀과 주머니의 솔기
    a.line([(x - w + sway, y + h - 1), (x + w + sway, y + h - 1)], LACQ[2], m)
    hem = m & (a.yy > a.ip(x, y + h - 1)[1] - 1)
    paint(a, hem & (a.xx % 2 == 0) & (a.yy < a.ip(x, y + h)[1]), FOX[3])
    if h > 7:
        a.line([(x - 2.4, y + 3), (x - 2, y + 6), (x + 2.6, y + 6), (x + 3, y + 3)], LACQ[1], m)
        a.line([(x - 2, y + 3), (x + 2, y + 3)], FOX[3], m)


def ank_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, gape: float = 0) -> None:
    a.pose(rot, (x, y))
    # 뒤통수의 쇠뿔
    part(a, [(x + 3, y - 3), (x + 7.4, y - 6.6)], [2.2, 0.7], FORGE, 0.1)
    if gape:
        part(a, [(x, y + 4), (x - 6, y + 4 + gape)], [2.8, 2], ANK, -0.05)
        paint(a, a.shape([(x, y + 1), (x - 7, y + 2.6), (x - 6, y + 3 + gape), (x, y + 5)], False), RED[0])
    m = blob(a, x, y, 6.8, 5.8, ANK, bias=0.34)
    # 뭉툭한 부리
    b = slab(a, [(x - 5, y - 0.6), (x - 8.4, y + 1.4), (x - 8, y + 4), (x - 3, y + 4.6), (x - 1.6, y + 1.6)], [STEEL[1], STEEL[2], STEEL[3]], 2.6, bias=0.1)
    a.stamp(x - 6, y + 1.4, [(0, 0)], INK)
    a.line([(x - 2, y + 4), (x + 3, y + 3)], INK, m & ~b)
    # 볼에 묻은 검댕
    a.stamp(x + 3, y + 1, [(0, 0), (1, 0), (1, 1)], PUR[1])
    face(a, x - 0.4, y - 2.4, eyes, AL)
    a.pose()


def clubdino(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        maul(a, 37 - b * 3, 14 + b, -24 - b * 8)
        part(a, [(37, 37), (44, 36), (45, 28), (41 - b * 1.6, 19 + b)], [4, 3, 2.4, 2], ANK, 0)
        for x in (14, 33):
            ank_leg(a, x, 43, True)
        ank_leg(a, 38, 43)
        anvil_shell(a, 28, 37 + b * 0.6, 13, 14 - b * 0.6)
        ank_leg(a, 22, 43)
        # 거북으로 보이지 않게 목을 길게 뺀다
        part(a, [(20, 36), (15, 32 + b), (11.4, 22 + b * 2)], [4.8, 4, 3.4], ANK, 0.08)
        apron(a, 17, 32 + b, 6, 8.4 - b, b * 0.8)
        ank_head(a, 10, 19 + b * 2.4, A_SHUT if b else A_EYE)
    elif f == 2:
        # 꼬리를 머리 위로 한껏 치켜든다
        maul(a, 28, 7.4, -4, 1.12)
        part(a, [(38, 39), (45, 36), (45, 25), (39, 16), (29, 12)], [4, 3.2, 2.6, 2.2, 2], ANK, 0)
        for x in (14, 34):
            ank_leg(a, x, 43, True)
        ank_leg(a, 39, 43)
        anvil_shell(a, 28, 39, 13.6, 13)
        ank_leg(a, 22, 43)
        part(a, [(19, 38), (13, 37), (10, 34)], [4.6, 4, 3.8], ANK, 0)
        apron(a, 17, 34.4, 6, 6.6)
        ank_head(a, 10, 32, A_MAD, -4)
    elif f == 3:
        # 엉덩이를 들이대며 꼬리로 내리친다
        for x in (24, 39):
            ank_leg(a, x, 43, True)
        part(a, [(35, 30), (39, 24), (37, 19)], [4.6, 4, 3.8], ANK, 0)
        anvil_shell(a, 32, 37, 12.6, 14, 8)
        for x in (30, 43):
            ank_leg(a, x, 43)
        # 꼬리는 망치의 옆구리에 박혀야 자루로 보인다
        part(a, [(23, 33), (23, 20), (17.4, 15), (14, 24), (10, 35)], [4.2, 3.2, 2.6, 2.4, 2.2], ANK, 0.05)
        maul(a, 8, 36.6, 90, 1.05)
        ank_head(a, 34, 15, A_MAD, 0, 3)
    else:
        # 제 망치가 등딱지를 울렸다
        part(a, [(38, 37), (45, 34), (45, 24), (39, 17), (34, 17)], [4, 3, 2.4, 2, 2], ANK, 0)
        for x in (14, 33):
            ank_leg(a, x, 43, True)
        ank_leg(a, 38, 43, lift=1)
        anvil_shell(a, 28, 38, 14, 13)
        maul(a, 30, 19, 84)
        ank_leg(a, 23, 43)
        part(a, [(20, 37), (15, 32), (12, 24)], [4.8, 4, 3.6], ANK, 0.08)
        apron(a, 17, 32, 6, 8.4, 1.4)
        ank_head(a, 11, 21, A_DIZZY, 10)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(11, 3), (15, 5)], [(9, 9), (14, 9)], [(12, 16), (16, 13)]])
    elif f == 3:
        streak(a, [[(9, 10), (5, 15), (3, 22)], [(6, 9), (2, 14), (1, 19)]])
    elif f == 4:
        streak(a, [[(20, 12), (17, 9)], [(26, 9), (25, 5)], [(35, 9), (37, 5)]], BRASS[3])
        star(a, (1, 6))
    return a


# ---------------------------------------------------------------- 익룡
PTE = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
BEAK = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
COMB = [RED[0], RED[1], RED[2], RED[3]]
PANE = [IV[1], IV[2], IV[3]]
TL = {**LG, "l": BLUE[4], "L": BLUE[3]}

P_EYE = [
    ".kkkk.kkkk.",
    "kwwwwkwwwwk",
    "kkkwwkkkwwk",
    "kkkwwkkkwwk",
    "kwwwwkwwwwk",
    ".kkkk.kkkk.",
]
P_SHUT = A_SHUT
P_MAD = R_MAD
P_OUCH = R_OUCH


def wing(a: Big, shoulder: Pt, wrist: Pt, tips: Sequence[Pt], hip: Pt, dim: bool = False) -> None:
    """부챗살이 손목에서 퍼지는 종이 날개. tips는 바깥에서 몸 쪽으로 놓인 살 끝"""
    ends = [*tips, hip]
    total = np.zeros((a.h, a.w), bool)
    fold = np.zeros_like(total)
    for i, (p, q) in enumerate(zip(ends, ends[1:])):
        # 살과 살 사이의 종이는 가운데가 안으로 우묵하다
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        mid = (mx + (wrist[0] - mx) * 0.2, my + (wrist[1] - my) * 0.2)
        total |= a.poly_mask([wrist, p, mid, q] + ([shoulder] if i == len(ends) - 2 else []))
        # 접힌 면마다 한쪽이 그늘진다
        fold |= a.poly_mask([wrist, mid, q])
    a._sep(total, INK, True)
    paint(a, total, PANE[1] if dim else PANE[2])
    paint(a, total & fold, PANE[0] if dim else PANE[1])
    # 연처럼 끝에 두른 붉은 띠
    edge = total & ~(np.roll(total, -1, 0) & np.roll(total, -2, 0))
    paint(a, edge, RED[1] if dim else RED[2])
    for t in tips[1:]:
        a.line([wrist, t], DIRT[2], total)
    part(a, [wrist, tips[0]], [1.4, 0.7], PTE, 0.1)
    part(a, [shoulder, wrist], [2.2, 1.7], PTE, 0.1)
    # 손목에 남은 작은 손가락
    blob(a, *wrist, 1.8, 1.7, BEAK, bias=0.1)


def reel(a: Big, x: float, y: float, rot: float = 0) -> None:
    """연줄을 감은 얼레. (x, y)는 실이 감긴 자리의 가운데이고 자루가 아래로 난다"""
    a.pose(rot, (x, y))
    slab(a, [(x - 1, y + 2), (x + 1, y + 2), (x + 1, y + 6), (x - 1, y + 6)], [DIRT[1], DIRT[3], DIRT[4]], 2, False, 0.2)
    m = slab(a, [(x - 2, y - 2), (x + 2, y - 2), (x + 2, y + 2), (x - 2, y + 2)], [IV[2], IV[3], WHITE], 2, False, 0.3)
    for j in (-1, 1):
        a.line([(x - 2, y + j), (x + 2, y + j)], IV[1], m)
    for j in (-3, 3):
        part(a, [(x - 3, y + j), (x + 3, y + j)], [0.9, 0.9], [DIRT[2], DIRT[3], DIRT[4]], 0.3)
    a.pose()


def ribbon(a: Big, pts: Sequence[Pt], ramp: Ramp) -> None:
    """연 꼬리"""
    part(a, pts, [1.2, 1.4, 1.3, 0.8][: len(pts)], ramp, 0.2)


def ptero_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, gape: float = 0) -> None:
    a.pose(rot, (x, y))
    part(a, [(x + 1, y - 2), (x + 9, y - 5), (x + 17, y - 5.6)], [3.2, 2.2, 0.8], COMB, 0.1)
    if gape:
        part(a, [(x - 2, y + 2.6), (x - 9, y + 3 + gape * 0.6), (x - 17, y + 2.4 + gape)], [2, 1.5, 0.6], BEAK, -0.05)
        paint(a, a.shape([(x - 2, y + 1), (x - 13, y + 2), (x - 11, y + 2 + gape * 0.6), (x - 3, y + 3.4)], False) & ~a._alpha(), RED[0])
    m = blob(a, x, y, 5.8, 5, PTE, bias=0.14)
    b = part(a, [(x - 1.6, y + 1.4), (x - 10, y + 1.4), (x - 19.4, y + 2.4)], [2.8, 2, 0.7], BEAK, 0.15)
    if not gape:
        a.line([(x - 18, y + 2.8), (x - 8, y + 2.6), (x - 2, y + 3)], BRASS[0], b)
    a.stamp(x - 7, y + 0.4, [(0, 0), (1, 0)], INK)
    a.ell(x + 2.6, y + 2, 1.4, 1, [ROSE[2]], clip=m & ~b)
    face(a, x - 0.4, y - 2.2, eyes, TL)
    a.pose()


def ptero_body(a: Big, top: Pt, low: Pt) -> None:
    m = part(a, [top, low], [4.6, 3.6], PTE, 0.02)
    a.limb([(top[0] - 1.4, top[1] + 1), (low[0] - 1, low[1])], [3, 2.4], CREAM, clip=m, bias=0.1)


def ptero_foot(a: Big, hip: Pt, foot: Pt) -> None:
    part(a, [hip, foot], [1.4, 1.2], PTE, 0.1)
    x, y = foot
    part(a, [(x + 0.6, y), (x - 2.4, y + 0.6)], [1.1, 0.9], BEAK, 0.1)


RIB = ([RED[1], RED[2], RED[3]], [BRASS[1], BRASS[2], BRASS[3]], [TEAL[1], TEAL[2], TEAL[3]])


def pterosaur(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 연 꼬리는 뒤로 흘려야 한다. 아래로 내리면 다리로 보인다
        for i, r in enumerate(RIB):
            j = i * 3.6
            ribbon(a, [(25, 25), (32, 26 + j - b), (39, 25.4 + j + b * 2), (45, 28 + j - b * 1.6)], r)
        u = 7 - b * 7
        wing(a, (21, 16), (11, 13.4 + b * 2), [(1.6, 26 - u), (5, 32 - u), (12, 31 - u * 0.6)], (21, 24))
        wing(a, (27, 16), (36, 12 + b * 2), [(46, 24 - u), (43, 30 - u), (35, 30 - u * 0.6)], (27, 24))
        ptero_body(a, (24, 16 + b), (24, 24))
        ptero_foot(a, (22, 25), (19, 29 + b))
        a.limb([(17, 30 + b), (13, 32), (10, 30 + b)], [0.6] * 3, [IV[3]], sep=INK, full=True)
        ptero_head(a, 23, 8.4 + b * 1.6, P_SHUT if b else P_EYE)
        reel(a, 10, 30 + b, 0)
    elif f == 2:
        # 두 날개를 뒤로 한껏 젖혀 접는다
        for i, r in enumerate(RIB):
            ribbon(a, [(29, 28), (35, 29 + i * 2.6), (40, 29 + i * 3), (45, 31 + i * 3)], r)
        # 부리를 숙여야 볏이 위로 서서 날개와 겹치지 않는다
        wing(a, (27, 19), (36, 11), [(41, 1.6), (45, 4), (46, 10)], (30, 22), True)
        wing(a, (26, 20), (37, 18), [(46, 12), (46.4, 20), (42, 27)], (30, 29))
        ptero_body(a, (24, 20), (28, 27))
        ptero_foot(a, (26, 28), (22, 32))
        a.limb([(20, 33), (17, 34), (13, 31)], [0.6] * 3, [IV[3]], sep=INK, full=True)
        ptero_head(a, 21, 16, P_MAD, -12)
        reel(a, 12, 31, 0)
    elif f == 3:
        # 날개를 앞으로 쳐 바람을 민다
        for i, r in enumerate(RIB):
            ribbon(a, [(35, 22), (39, 17 + i * 3), (42, 19 + i * 3), (45.4, 16 + i * 4)], r)
        wing(a, (28, 17), (21, 13), [(9, 13), (6, 18), (8, 24)], (30, 23), True)
        ptero_body(a, (29, 17), (35, 23))
        ptero_foot(a, (34, 25), (36, 31))
        a.limb([(37, 31), (39, 33), (42, 33)], [0.6] * 3, [IV[3]], sep=INK, full=True)
        wing(a, (30, 20), (23, 22), [(8, 25), (8, 32), (15, 36)], (33, 27))
        ptero_head(a, 27, 9, P_MAD, 6, 4)
        reel(a, 42, 31, 0)
    else:
        for i, r in enumerate(RIB):
            ribbon(a, [(28, 30), (35, 31 + i * 1.6), (40, 28 + i * 3), (45, 30 + i * 3)], r)
        # 두 날개가 몸통에 묶여 멍석처럼 말렸다
        ptero_foot(a, (22, 31), (20, 36))
        ptero_foot(a, (27, 31), (27, 36))
        m = slab(a, [(17, 18), (31, 18), (34.6, 25), (32, 33), (16, 33), (13.4, 25)], PANE, 9, bias=0.12)
        paint(a, m & ~np.roll(m, -2, 0), RED[2])
        for x in (-1, 1):
            a.line([(24 + x * 5, 18), (24 + x * 7, 25), (24 + x * 5, 33)], DIRT[2], m)
        # 겹쳐 여민 날개 자락
        a.line([(28, 17), (24, 25), (22, 34)], INK, m)
        for x in (-1, 1):
            part(a, [(24 + x * 3, 16.6), (24 + x * 9, 20)], [2, 1.6], PTE, 0.1)
        part(a, [(24, 14), (24, 17.6)], [3.6, 3], PTE, 0.05)
        ptero_head(a, 23, 10, P_OUCH, 6)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(4, 6), (8, 8)], [(2, 14), (7, 15)]])
    elif f == 3:
        streak(a, [[(1, 15), (5, 14)], [(1, 20), (4, 20)], [(1, 27), (6, 28)], [(1, 32), (6, 33)]])
    elif f == 4:
        # 몸과 부리를 칭칭 감은 연줄
        def wound(c: Big) -> None:
            for q in ([(13, 23), (24, 25), (34, 22)], [(14, 28), (24, 30), (34, 27)], [(34, 22), (40, 18), (41, 10)]):
                c.limb(q, [0.7] * len(q), [WHITE], sep=INK, full=True)
            # 부리도 묶여 벌리지 못한다
            c.limb([(9, 7), (10, 13)], [0.7] * 2, [WHITE], sep=INK, full=True)
            for t in ((5, 15), (13, 17)):
                c.limb([(10, 13), t], [0.7] * 2, [WHITE], sep=INK, full=True)

        over(a, wound)
        over(a, lambda c: reel(c, 42, 8, 180))
        star(a, (3, 1), (3, 24))
    return a


MOBS: dict[str, Callable[[int], Big]] = {
    "clawdino": clawdino,
    "crestdino": crestdino,
    "clubdino": clubdino,
    "pterosaur": pterosaur,
}

# 뛰어오른 갈퀴발톱은 땅에서 떨어지고, 익룡은 떠 있다
AIR: dict[str, dict[int, tuple[int, int]]] = {
    "clawdino": {3: (0, 6)},
    "pterosaur": {f: (6, 14) for f in range(5)},
}


# ================================================================ 왕: 폭군 도마뱀
FW, FH = 176, 144
KFOOT = FH - 3
OX = 88  # 몸무게가 실리는 가로 자리. 첫 줄은 좌우가 뒤집히므로 칸의 한가운데로 둔다
TYR = [WATER[0], WATER[1], WATER[2], WATER[3], WATER[4]]
TYR_FAR = [WATER[0], WATER[0], WATER[1], WATER[2]]
PLATE = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IV[3]]
CLOTH = [RED[0], RED[1], RED[2], RED[3]]
TUFT = [FOX[0], FOX[1], FOX[2], FOX[3]]
FANP = [IV[1], IV[2], IV[3], WHITE]
Limb3 = tuple[Pt, Pt, Pt]


@dataclass(frozen=True)
class Fan:
    hand: Pt
    deg: float  # 자루가 뻗는 쪽
    ln: float  # 손에서 부채 가운데까지
    r: float = 13


@dataclass(frozen=True)
class Pose:
    head: Pt
    body: tuple[Pt, ...]
    neck: tuple[tuple[float, float, float], ...]
    scarf: tuple[Pt, ...]
    knot: Pt
    tail: tuple[Pt, ...]
    near: tuple[Pt, Pt]  # 어깨, 팔꿈치. 손은 부채가 정한다
    far: tuple[Pt, Pt]
    fan: Fan
    far_fan: Fan
    leg: Limb3  # 엉덩이, 무릎, 발목
    far_leg: Limb3
    note: Pt
    tilt: float = 0  # 양수면 주둥이를 든다
    gape: float = 0
    drop: float = 0
    eyes: str = "glare"
    mouth: str = "grin"
    toe: float = 0  # 앞발이 들린 각도
    flap: float = 0  # 보자기 끝이 날린 정도


def scales(a: Big, m: np.ndarray, w: float = 13, h: float = 9) -> None:
    """드문드문 난 비늘 자국. 가장자리는 비운다"""
    inner = m.copy()
    for j, i in ((3, 0), (-3, 0), (0, 3), (0, -3)):
        inner &= np.roll(m, (j, i), (0, 1))
    row = np.floor(a.yy / h)
    du = (a.xx + (row % 2) * w / 2) % w - w / 2
    dv = a.yy - row * h
    a.tone(inner & (np.abs(dv - (h - 3 - (du / 2.4) ** 2)) < 0.6) & (np.abs(du) < 2.6), TYR, -1)


def plume(a: Big, x: float, y: float, deg: float, ln: float, w: float = 3) -> None:
    """등줄기를 따라 난 짧은 깃"""
    t = polar((x, y), deg, ln)
    part(a, [(x, y), polar((x, y), deg + 8, ln * 0.55), t], [w, w * 0.9, 0.6], TUFT, 0.08)


def hand_fan(a: Big, f: Fan) -> None:
    """손바닥을 그린 둥근 부채"""
    # 가운데가 정수이고 반지름이 정수가 아니어야 둥근 테에 꼭지가 튀어나오지 않는다
    cx, cy = polar(f.hand, f.deg, f.ln)
    c = (float(round(cx)), float(round(cy)))
    part(a, [polar(f.hand, f.deg + 180, 5), polar(c, f.deg + 180, f.r - 2)], [1.6, 1.6], [DIRT[1], DIRT[3], DIRT[4]], 0.2)
    m = blob(a, *c, f.r + 0.4, f.r + 0.4, FANP, bias=0.3)
    # 붉은 종이로 두른 테
    x, y = a.at(*c)
    d = np.hypot(a.xx - x, a.yy - y)
    # 정수에서 자르면 흰 바탕이 상하좌우로 한 점씩 튀어나온다
    paint(a, m & (d > f.r - 2.3), RED[2])
    paint(a, m & (d > f.r - 2.3) & (a.xx + a.yy > x + y + f.r * 0.5), RED[1])
    # 크레용으로 그린 손바닥
    keep = a.ang, a.piv, a.off
    a.pose(90 - f.deg, c)
    k = f.r / 14
    cx, cy = c
    ink = m & (d < f.r - 2)
    # 손가락 사이가 비어야 손으로 읽힌다. 넷이 아니라 셋과 엄지로 줄인다
    a.ell(cx + 0.6 * k, cy + 4 * k, 4.9 * k, 4.4 * k, [ROSE[1]], clip=ink)
    for bx, dx, dy in ((-3, -5.2, -5), (0.6, 0.6, -8.4), (4.2, 6.2, -5)):
        a.limb([(cx + bx * k, cy + 2 * k), (cx + dx * k, cy + dy * k)], [1.7 * k, 1.6 * k], [ROSE[1]], clip=ink)
    a.limb([(cx - 2 * k, cy + 5 * k), (cx - 8.4 * k, cy + 2.4 * k)], [1.6 * k, 1.5 * k], [ROSE[1]], clip=ink)
    a.ell(cx + 1 * k, cy + 4.6 * k, 2.2 * k, 1.8 * k, [ROSE[2]], clip=ink)
    a.ang, a.piv, a.off = keep


def king_hand(a: Big, p: Pt, deg: float, far: bool = False) -> None:
    """자루를 감아쥔 두 손가락"""
    c = TYR_FAR if far else TYR[1:]
    blob(a, *p, 4.4, 4, c, bias=0.12)
    for s in (-1, 1):
        q = polar(polar(p, deg, s * 2.2), deg + 90, 1)
        t = polar(q, deg + 90, 3.6)
        part(a, [q, t], [1.7, 1.5], c, 0.15)
        part(a, [t, polar(t, deg + 90, 2.4)], [1.2, 0.5], CLAW[:3], 0.2)


def stub_arm(a: Big, pts: tuple[Pt, Pt], f: Fan, far: bool = False) -> None:
    """우스꽝스럽게 짧은 팔"""
    part(a, [*pts, f.hand], [5.4, 4.6, 3.4], TYR_FAR if far else TYR[1:], 0.05)


def king_foot(a: Big, x: float, y: float, far: bool = False, toe: float = 0) -> None:
    """(x, y)는 발목 밑. 발가락 셋이 왼쪽으로 뻗는다"""
    keep = a.ang, a.piv, a.off
    a.pose(toe, (x + 4, y))
    c = TYR_FAR if far else TYR
    for dx, dy in ((-13, -1.6), (-17, 1.4), (-10, 3)):
        t = (x + dx, y + dy)
        part(a, [(x, y - 1), t], [5, 3.6], c, 0.06)
        # 발톱은 발가락 위에 얹어야 보인다
        part(a, [(t[0] - 1, t[1] - 0.6), (t[0] - 6.6, t[1] + 1.4)], [2.7, 0.7], CLAW[:3] if far else CLAW, 0.12)
    part(a, [(x + 4, y - 2), (x - 4, y - 0.6)], [5.6, 5], c, 0.04)
    a.ang, a.piv, a.off = keep


def king_leg(a: Big, pts: Limb3, far: bool = False, toe: float = 0) -> None:
    hip, knee, ankle = pts
    c = TYR_FAR if far else TYR
    part(a, [knee, ankle], [8.4, 6], c, 0.02)
    king_foot(a, ankle[0], ankle[1] + 4, far, toe)
    m = part(a, [hip, ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2), knee], [18, 15, 9.4], c, 0.02)
    if not far:
        scales(a, m)


def sticky(a: Big, x: float, y: float, rot: float = 12) -> None:
    """등에 붙은 쪽지. '언젠가 공룡도 나오면 좋겠다'. 글은 물결줄로만 적는다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    m = a.shape([(x - 7, y - 6), (x + 7, y - 6), (x + 7, y + 4), (x + 4, y + 7), (x - 7, y + 7)], False)
    a._sep(m, INK, True)
    paint(a, m, BRASS[3])
    paint(a, a.shape([(x - 7, y - 6), (x + 7, y - 6), (x + 7, y - 4), (x - 7, y - 4)], False) & m, BRASS[2])
    a.poly([(x + 7, y + 4), (x + 4, y + 7), (x + 4, y + 4)], BRASS[1])
    for j, n in ((-1.4, 9), (1.6, 9), (4.6, 5)):
        a.line([(x - 5 + i, y + j + (0.5 if i % 4 < 2 else -0.5)) for i in range(0, n + 1)], DIRT[1], m)
    a.ang, a.piv, a.off = keep


def king_tail(a: Big, pts: Sequence[Pt]) -> None:
    n = len(pts)
    rr = np.interp(np.linspace(0, 1, n), [0, 0.35, 0.7, 1], [20, 13, 7, 1.8]).tolist()
    s = spline([(*p, r) for p, r in zip(pts, rr)], 20)
    for t in (0.3, 0.44, 0.58, 0.72, 0.86):
        i = int(t * (len(s) - 1))
        (x, y, r), (x2, y2, _) = s[i], s[min(len(s) - 1, i + 3)]
        d = math.degrees(math.atan2(-(y2 - y), x2 - x))
        plume(a, *polar((x, y), d + 90, r * 0.7), d + 52, r * 0.5 + 7, 2.8)
    m = part(a, pts, rr, TYR, 0, clip=a.yy < KFOOT, bands=(TYR[:1] + TYR[:4], 8, 0.34))
    # 꼬리 밑의 흰 배
    a.limb([(x - 1, y + r * 0.72) for x, y, r in s[:: max(1, len(s) // 6)]], [max(0.6, r * 0.42) for _, _, r in s[:: max(1, len(s) // 6)]], PLATE, clip=m, bias=-0.1)


def king_eye(a: Big, x: float, y: float, r: float, kind: str, s: int) -> None:
    """s는 가까운 눈이 1, 먼 눈이 -1. 자세와 상관없이 똑바로 그린다"""
    if kind in ("glare", "scan", "fierce", "roar"):
        m = blob(a, x, y, r, r, [WHITE])
        paint(a, m & (np.hypot(a.xx - x, a.yy - y) > r - 1.4) & (a.yy > y + 1), STEEL[3])
        pr = r * {"glare": 0.4, "scan": 0.46, "fierce": 0.42, "roar": 0.26}[kind]
        px = x - r * 0.34 if kind != "scan" else x + r * 0.3
        py = y + (r * 0.1 if kind != "roar" else 0)
        a.ell(px, py, pr, pr * 1.1, [INK], clip=m)
        if pr > 2.4:
            a.stamp(px - 1.4, py - 1.8, [(0, 0), (1, 0), (0, 1)], WHITE)
        if kind in ("fierce", "scan"):
            lid = m & (a.yy < y - r * 0.24 - (a.xx - x) * (0.4 * s if kind == "fierce" else 0))
            paint(a, lid, TYR[3])
            paint(a, m & ~lid & np.roll(lid, 1, 0), INK)
    elif kind == "ouch":
        blob(a, x, y, r, r, [TYR[3], TYR[4]], bias=0.2)
        d = r * 0.5
        for o in (0, 1):
            a.line([(x + d * s, y - d + o), (x - d * s, y + o), (x + d * s, y + d + o)], INK)
    else:
        m = blob(a, x, y, r, r, [WHITE])
        q = [polar((x, y), t * 640, r * (0.12 + 0.72 * t)) for t in np.linspace(0, 1, 40)]
        a.line(q, INK, m)


def king_brow(a: Big, x: float, y: float, s: int, slant: float, k: float) -> None:
    """slant가 양수면 안쪽이 내려온 성난 눈썹"""
    a.limb([(x - 8 * s * k, y + 3 * slant), (x, y - 0.6), (x + 8 * s * k, y - 2 * slant)], [2.6 * k, 2.6 * k, 1.2], TUFT, sep=INK, full=True, bias=0.05)


def fang(a: Big, x: float, y: float, h: float, w: float = 2.6) -> None:
    """h가 음수면 아래턱에서 솟은 이"""
    a.poly([(x - w, y), (x + w, y), (x + w * 0.1, y + h)], IV[3], sep=INK, full=True)
    a.line([(x - w * 0.4, y), (x, y + h * 0.7)], WHITE)


def king_head(a: Big, d: Pose) -> None:
    """산만 한 머리. (x, y)는 두개골 가운데"""
    x, y = d.head
    piv = (x + 13, y + 9)
    open_ = d.gape + d.drop > 6
    a.pose(d.tilt + d.gape, piv)
    for i, (dx, dy, deg, ln) in enumerate(((20, -13, 28, 14), (14, -18, 52, 16), (7, -20, 78, 13))):
        plume(a, x + dx, y + dy, deg, ln, 3.6)
    # ---- 아래턱
    a.pose(d.tilt - d.drop, piv)
    jaw = slab(a, [(x + 20, y + 4), (x + 20, y + 16), (x + 9, y + 25), (x - 10, y + 25), (x - 28, y + 24), (x - 41, y + 20), (x - 45, y + 13), (x - 40, y + 8), (x - 16, y + 7)], TYR, 9, bias=0)
    a.limb([(x + 6, y + 24), (x - 14, y + 24), (x - 40, y + 21)], [5, 4.6, 3.4], PLATE, clip=jaw, bias=0)
    if open_:
        tongue = part(a, [(x + 5, y + 10), (x - 14, y + 9), (x - 31, y + 10)], [7, 6, 4.2], [ROSE[0], ROSE[1], ROSE[2]], 0.12)
        a.line([(x, y + 7), (x - 30, y + 9)], ROSE[0], tongue)
        # 입속을 먼저 칠하고 이를 얹는다. 나중에 칠하면 목의 흰 배가 이빨 조각처럼 비친다
        a.pose()
        up, lo = 180 - d.tilt - d.gape, 180 - d.tilt + d.drop
        m = a.shape([(piv[0] + 3, piv[1]), polar(piv, lo - 4, 40), polar(piv, (up + lo) / 2, 27), polar(piv, up + 2, 44)], False)
        paint(a, m & ~tongue & ~jaw, RED[0])
        a.ell(piv[0] - 8, piv[1] - 1, 8, 7, [INK], clip=m & ~tongue & ~jaw)
        a.pose(d.tilt - d.drop, piv)
        # 조금만 벌린 입에서는 위아래 이가 겹쳐 톱니로 뭉친다
        for i, h in ((-41, -8), (-33, -10), (-24, -8), (-15, -8), (-6, -6)) if d.gape + d.drop > 16 else ():
            fang(a, x + i, y + 11, h, 3)
    # ---- 위턱
    a.pose(d.tilt + d.gape, piv)
    lip = 14 if not open_ else 11
    m = slab(a, [(x - 51, y - 1), (x - 48, y - 10), (x - 40, y - 14), (x - 30, y - 11), (x - 20, y - 13), (x - 10, y - 21), (x + 4, y - 23), (x + 17, y - 18), (x + 26, y - 6), (x + 27, y + 6), (x + 20, y + lip), (x + 8, y + lip), (x - 4, y + 9), (x - 20, y + 9), (x - 36, y + 10), (x - 46, y + 9), (x - 51, y + 5)], TYR, 12, bias=0.06)
    scales(a, m & (a.xx > a.at(x + 2, y)[0]))
    for i, j in ((21, -4), (22, 3)):
        a.limb([(x + i + 5, y + j - 3), (x + i - 4, y + j)], [1.6, 0.6], [TYR[1]], clip=m)
    # 콧등의 혹과 콧구멍
    # 콧구멍을 혹 한가운데에 뚫으면 작은 눈으로 보인다
    a.limb([(x - 47, y - 9), (x - 40, y - 12), (x - 33, y - 9)], [4, 4.4, 2], TYR, clip=m, bias=0.18)
    for i, j in ((-46, -6), (-39, -7)):
        a.limb([(x + i, y + j), (x + i + 2.6, y + j - 1.6)], [1, 1], [TYR[0]], clip=m)
    if not open_:
        a.line([(x - 34, y - 9), (x - 28, y - 7), (x - 20, y - 9)], TYR[4], m)
    # 콧등에 붙인 반창고
    for q in ([(x - 31, y - 5), (x - 21, y + 2)], [(x - 22, y - 6), (x - 30, y + 3)]):
        part(a, q, [1.9, 1.9], [SKIN[1], SKIN[2], SKIN[3]], 0.2)
    a.stamp(x - 26, y - 2, [(0, 0), (-1, 0), (0, 1)], SKIN[1])
    a.ell(x + 8, y + 3, 5, 3, [ROSE[1]], clip=m)
    # ---- 입
    if open_:
        for i, h in ((-47, 9), (-39, 11), (-30, 8), (-12, 9), (-3, 7)):
            fang(a, x + i, y + 8, h, 3.1)
    elif d.mouth == "grin":
        q = [(x - 50, y + 9), (x - 36, y + 11), (x - 20, y + 9.6), (x - 4, y + 11), (x + 8, y + 9), (x + 14, y + 3)]
        a.limb(q, [1.3] * len(q), [INK])
        # 이 하나가 빠졌다
        for i, j, h in ((-45, 9.6, 8), (-36, 10.4, 9), (-27, 9.8, 7), (-9, 10, 8), (0, 10, 6)):
            fang(a, x + i, y + j, h, 2.9)
    else:
        q = [(x - 49 + i * 6, y + 10 + (2.2 if i % 2 else -1.8)) for i in range(10)]
        a.limb(q, [1.2] * len(q), [INK])
        for i, h in ((-43, 7), (-19, 7)):
            fang(a, x + i, y + 10, h, 2.6)
    # ---- 눈. 가린 눈은 그리지 않는다
    if d.eyes == "hid":
        a.pose()
        return
    near, far = a.at(x - 3, y - 14), a.at(x - 20, y - 16)
    a.pose()
    king_eye(a, far[0], far[1], 7.4, d.eyes, -1)
    king_eye(a, near[0], near[1], 9.2, d.eyes, 1)
    slant = {"glare": 1, "fierce": 1.3, "scan": 0.4, "roar": 1.2}.get(d.eyes, -1)
    king_brow(a, far[0] - 1, far[1] - 8.6, -1, slant, 0.8)
    king_brow(a, near[0] + 1, near[1] - 10.4, 1, slant, 1)


def king_scarf(a: Big, d: Pose) -> None:
    """목에 두른 붉은 조각보"""
    kx, ky = d.knot
    for dx, dy in ((-9, 13 - d.flap), (3, 16 - d.flap * 0.6)):
        slab(a, [(kx - 2, ky), (kx + 3, ky), (kx + dx + 5, ky + dy - 1), (kx + dx, ky + dy + 2), (kx + dx - 4, ky + dy - 2)], CLOTH, 4, False, 0.12)
    m = slab(a, d.scarf, CLOTH, 7, bias=0.08)
    # 빛깔이 다른 조각 둘과 바늘땀
    xs, ys = [p[0] for p in d.scarf], [p[1] for p in d.scarf]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    for i, j, r, c in ((4, -3, 5, BRASS[2]), (15, 7, 4.4, BLUE[3])):
        q = a.shape([(cx + i - r, cy + j - r * 0.7), (cx + i + r * 0.8, cy + j - r), (cx + i + r, cy + j + r * 0.7), (cx + i - r * 0.8, cy + j + r)], False) & m
        a._sep(q, RED[0], True)
        paint(a, q, c)
        paint(a, q & (a.yy - a.xx > cy + j - cx - i + r * 0.6), {BRASS[2]: BRASS[1], BLUE[3]: BLUE[2]}[c])
    blob(a, kx, ky, 4.6, 4.2, CLOTH, bias=0.12)
    a.line([(kx - 1, ky - 2), (kx, ky + 2)], RED[0])


def king_body(a: Big, d: Pose) -> None:
    m = a.shape(d.body, n=10) & (a.yy < KFOOT)
    top = min(d.body, key=lambda p: p[1])
    # 등을 따라 난 깃
    q = spline(d.body, 12)
    n = len(d.body)
    for i in range(3, 7):
        x0, y0 = d.body[i % n]
        x1, y1 = d.body[(i + 1) % n]
        if y1 < y0 or x1 < x0 - 2 or y0 > top[1] + 44:
            continue
        for t in (0.15, 0.6):
            deg = math.degrees(math.atan2(-(y1 - y0), x1 - x0))
            plume(a, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, deg + 48, 11, 3.2)
    a.puff(m, TYR, 20, sep=INK, full=True, bias=0.02)
    scales(a, m)
    # 등에서 옆구리로 흐르는 줄무늬
    for i in range(3, 7):
        x0, y0 = d.body[i % n]
        a.tone(a.wedge([(x0 + 3, y0 - 2), (x0 - 8, y0 + 7), (x0 - 20, y0 + 10)], 3, 0.5) & m, TYR, -1)
    # 흰 배
    b = d.body
    c = a.shape([(b[1][0] - 4, b[1][1]), (b[1][0] + 12, b[1][1] + 6), (b[0][0] + 22, b[0][1] + 6), (b[-1][0] + 26, b[-1][1] + 4), (b[-2][0] + 8, b[-2][1] + 10), (b[-1][0] - 14, b[-1][1] + 10), (b[0][0] - 14, b[0][1])]) & m
    a._sep(c, TYR[0], True)
    a.puff(c, PLATE, 10, bias=-0.02)
    y0, y1 = int(b[1][1]) + 4, int(b[-2][1])
    for y in range(y0, y1, 8):
        a.limb([(b[0][0] - 14, y), (b[0][0] + 6, y + 3), (b[0][0] + 26, y)], [0.7] * 3, [PAPER[1]], clip=c)


def king(d: Pose) -> Big:
    a = Quick(FW, FH)
    king_tail(a, d.tail)
    king_leg(a, d.far_leg, True)
    hand_fan(a, d.far_fan)
    stub_arm(a, d.far, d.far_fan, True)
    king_hand(a, d.far_fan.hand, d.far_fan.deg, True)
    king_body(a, d)
    pts, rr = [p[:2] for p in d.neck], [p[2] for p in d.neck]
    m = part(a, pts, rr, TYR, 0.0)
    a.limb([(x - r * 0.62, y + r * 0.2) for (x, y), r in zip(pts, rr)], [r * 0.6 for r in rr], PLATE, clip=m, bias=-0.05)
    king_leg(a, d.leg, False, d.toe)
    sticky(a, *d.note)
    king_scarf(a, d)
    if d.eyes == "hid":
        king_head(a, d)
        hand_fan(a, d.fan)
        stub_arm(a, d.near, d.fan)
    else:
        hand_fan(a, d.fan)
        stub_arm(a, d.near, d.fan)
        king_head(a, d)
    king_hand(a, d.fan.hand, d.fan.deg)
    plug(a, 6)
    return a


LOOK = Pose(
    head=(62, 45),
    body=((66, 92), (70, 74), (82, 60), (98, 58), (113, 68), (124, 86), (127, 108), (112, 124), (84, 122), (68, 110)),
    neck=((92, 78, 18), (86, 64, 17), (76, 52, 16)),
    scarf=((68, 77), (80, 72), (94, 62), (103, 56), (112, 68), (121, 84), (106, 82), (92, 84), (78, 86)),
    knot=(71, 81),
    tail=((114, 106), (136, 122), (154, 118), (164, 102), (163, 85)),
    near=((82, 93), (77, 100)),
    far=((70, 90), (62, 95)),
    fan=Fan((66, 98), 214, 20),
    far_fan=Fan((54, 90), 176, 22, 12),
    leg=((104, 110), (95, 122), (98, 131)),
    far_leg=((80, 114), (68, 124), (70, 131)),
    note=(113, 97),
)
HIDE = replace(
    LOOK, eyes="hid", mouth="grin",
    fan=Fan((66, 90), 98, 60, 14), far_fan=Fan((54, 88), 100, 62, 13),
    near=((82, 94), (75, 99)),
)

ROWS: list[dict[str, Pose]] = [
    {
        "idle": HIDE,
        "breathe": replace(HIDE, head=(62, 47), drop=9, tail=((114, 106), (136, 124), (152, 130), (164, 132), (173, 134))),
        "hurt": replace(
            HIDE, head=(56, 47), tilt=-3, mouth="wavy", flap=8,
            tail=((114, 104), (134, 108), (148, 94), (154, 76), (152, 58)),
            fan=Fan((61, 92), 98, 60, 14), far_fan=Fan((49, 90), 100, 62, 13),
        ),
    },
    {
        "idle": LOOK,
        "breathe": replace(
            LOOK, head=(62, 47), eyes="scan", tail=((114, 106), (136, 123), (155, 122), (167, 109), (170, 92)),
            fan=Fan((66, 100), 222, 20), far_fan=Fan((54, 92), 186, 22, 12),
        ),
        "strike": replace(
            LOOK, head=(51, 62), tilt=-4, gape=32, drop=22, eyes="fierce", flap=8,
            neck=((94, 84, 18), (84, 74, 18), (70, 66, 16)),
            tail=((114, 104), (136, 108), (152, 96), (160, 78), (156, 60)),
            fan=Fan((74, 108), 236, 19), far_fan=Fan((60, 108), 196, 20, 12),
        ),
        "cast": replace(
            LOOK, head=(74, 50), tilt=22, gape=14, drop=26, eyes="roar", toe=20, flap=6,
            leg=((104, 106), (88, 111), (84, 118)),
            fan=Fan((66, 99), 208, 34), far_fan=Fan((52, 92), 172, 29, 12),
            tail=((114, 106), (136, 118), (154, 110), (163, 93), (160, 76)),
        ),
        "hurt": replace(
            LOOK, head=(70, 46), tilt=14, eyes="ouch", mouth="wavy", flap=9,
            fan=Fan((66, 101), 226, 20), far_fan=Fan((50, 92), 178, 23, 12),
            tail=((114, 106), (137, 112), (153, 100), (158, 82), (151, 66)),
        ),
    },
]


def dropped() -> Big:
    """벌렁 넘어져 짧은 팔다리를 버둥거린다. 배가 위로 간다"""
    a = Quick(FW, FH)
    clip = a.yy < KFOOT
    king_tail(a, [(120, 124), (140, 132), (156, 126), (166, 112), (166, 95)])

    def kick(hip: Pt, knee: Pt, ankle: Pt, deg: float, far: bool) -> None:
        c = TYR_FAR if far else TYR
        part(a, [knee, ankle], [8.4, 6], c, 0.02)
        for t in (-34, 0, 34):
            q = polar(ankle, deg + t, 13)
            part(a, [ankle, q], [5, 3.8], c, 0.06)
            part(a, [polar(ankle, deg + t, 13.4), polar(ankle, deg + t, 20)], [2.7, 0.7], CLAW[:3] if far else CLAW, 0.12)
        # 발바닥
        blob(a, *ankle, 6.4, 6, c, bias=0.06)
        a.ell(*ankle, 3.6, 3.2, [ROSE[0], ROSE[1]] if far else [ROSE[1], ROSE[2]])
        m = part(a, [hip, ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2), knee], [18, 14, 9], c, 0.02)
        if not far:
            scales(a, m)

    kick((120, 108), (120, 88), (114, 74), 112, True)
    # 땅에 눌린 등의 깃
    for x in (78, 90, 102, 114, 126):
        plume(a, x, 132, 300, 10, 3)
    m = a.shape([(66, 126), (70, 108), (84, 97), (104, 94), (124, 99), (136, 114), (134, 130), (116, 138), (84, 138)], n=10) & clip
    a.puff(m, TYR, 18, sep=INK, full=True)
    scales(a, m)
    b = a.shape([(64, 116), (74, 102), (88, 95), (104, 92), (120, 96), (128, 108), (112, 114), (88, 115), (74, 122)], n=10) & m
    a._sep(b, TYR[0], True)
    a.puff(b, PLATE, 10, bias=0.04)
    for x in range(80, 124, 9):
        a.limb([(x - 1, 90), (x + 2, 104), (x, 118)], [0.7] * 3, [PAPER[1]], clip=b)
    kick((128, 118), (142, 98), (146, 82), 70, False)
    sticky(a, 119, 124, -14)
    # 짧은 두 팔이 허공을 젓는다
    def flail(pts: Limb3, deg: float, far: bool) -> None:
        part(a, pts, [5.4, 4.6, 3.6], TYR_FAR if far else TYR[1:], 0.05)
        king_hand(a, pts[-1], deg, far)

    flail(((99, 100), (103, 88), (100, 78)), 70, True)
    slab(a, [(54, 114), (68, 100), (84, 102), (90, 118), (86, 136), (66, 138), (54, 130)], CLOTH, 7, bias=0.06)
    q = a.shape([(77, 122), (86, 121), (86, 131), (78, 132)], False)
    a._sep(q, RED[0], True)
    paint(a, q, BRASS[2])
    king_head(a, replace(LOOK, head=(56, 108), tilt=16, gape=6, drop=9, eyes="dizzy"))
    flail(((97, 113), (103, 103), (100, 93)), 40, False)
    plug(a, 6)
    return a


def puff_dust(a: Big, spots: Sequence[tuple[float, float, float]]) -> None:
    for x, y, r in spots:
        blob(a, x, y, r, r * 0.86, [PAPER[1], PAPER[2], PAPER[3]], bias=0.15)


def flourish(a: Big, row: int, name: str) -> None:
    """외곽선을 두른 뒤에 얹는 움직임 선과 먼지. 첫 줄은 뒤집기 전의 자리다"""
    white = lambda *ls: streak(a, ls, IV[3])
    if row == 0 and name == "breathe":
        # 꼬리 끝으로 땅을 톡톡 친다
        white([(160, 118), (164, 114)], [(168, 120), (168, 113)], [(173, 121), (174, 117)])
    elif row == 0 and name == "hurt":
        star(a, (131, 62), (140, 48), (124, 46))
        drip(a, (96, 20), (102, 30), (94, 8))
        white([(128, 74), (134, 78)], [(130, 86), (138, 87)], [(134, 58), (138, 60)])
    elif name == "strike":
        white([(6, 20), (3, 30), (3, 40)], [(12, 16), (8, 26)], [(112, 30), (124, 26)], [(116, 38), (132, 34)], [(120, 46), (134, 44)])
    elif name == "cast":
        for r in (30, 38, 46):
            c = [polar((52, 50), t, r) for t in np.linspace(146, 202, 14)]
            streak(a, [c, [(x + 1, y) for x, y in c]], (WHITE, FIRE[4], BRASS[3])[(r - 30) // 8])
        over(a, lambda c: puff_dust(c, [(30, 135, 5), (38, 137, 3.4), (112, 135, 5), (120, 137, 3.4)]))
        white([(82, 134), (81, 139)], [(90, 135), (90, 139)], [(98, 134), (100, 139)])
    elif name == "hurt":
        star(a, (8, 24), (20, 8), (120, 26))
        drip(a, (112, 14), (124, 40))
    elif name == "drop":
        over(a, lambda c: hand_fan(c, Fan((26, 62), 116, 20, 13)))
        over(a, lambda c: hand_fan(c, Fan((96, 54), 60, 20, 12)))
        white([(32, 70), (34, 76)], [(26, 72), (27, 78)], [(90, 60), (87, 65)], [(128, 54), (132, 60)], [(162, 70), (166, 76)], [(158, 60), (163, 64)])
        star(a, (58, 68), (70, 60))
        over(a, lambda c: puff_dust(c, [(8, 136, 4.6), (16, 138, 3), (160, 138, 3)]))


COLS = (("idle", "breathe", "hurt"), ("idle", "breathe", "strike", "cast", "hurt", "drop"))


def tyrant(row: int, name: str) -> Cv:
    # 첫 줄은 오른쪽을 본다. 빛을 뒤집어 그린 뒤 좌우를 바꿔야 빛이 여전히 왼쪽 위에서 온다
    if row == 0:
        _L[0] *= -1
    try:
        a = finish(dropped() if name == "drop" else king(ROWS[row][name]), KFOOT)
        flourish(a, row, name)
    finally:
        if row == 0:
            _L[0] *= -1
    return a.cv.flip() if row == 0 else a.cv


def king_rows() -> list[list[Cv]]:
    return [[tyrant(i, n) for n in cols] for i, cols in enumerate(COLS)]


# ================================================================ 노리개
def charm() -> Cv:
    """술래 깃발. 막대에 맨 작은 붉은 깃발. 24x24"""
    a = Big(24, 24)
    slab(a, [(7, 5), (11, 5), (13, 4), (18, 4), (21, 5), (19, 10), (21, 15), (18, 14), (13, 14), (11, 15), (7, 15)], CLOTH, 4, False, 0.16)
    # 가운데에 찍은 손바닥
    a.grid(10, 6, ["..w.w.", "w.w.w.", "w.w.ww", "wwwww.", ".www..", ".www.."], {"w": IV[3]})
    part(a, [(5.4, 21), (6, 4)], [1.3, 1.2], [DIRT[1], DIRT[3], DIRT[4]], 0.2)
    blob(a, 6, 3.4, 1.9, 1.9, BRASS, bias=0.15)
    # 자루에 묶은 실
    for y in (7, 13):
        a.stamp(6, y, [(-1, 0), (0, 0), (1, 0), (2, 0)], IV[3])
    return a.outline().cv


# ================================================================ 검사와 저장
def check_king(name: str, c: Cv) -> None:
    """boss_kit의 검사는 바닥선이 109로 정해져 있어 이 칸의 바닥으로 다시 본다"""
    px = np.array(c.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    low = int(np.nonzero(px[:, :, 3])[0].max())
    assert low == KFOOT, f"{name}: 발바닥 y={low}, 기대 {KFOOT}"


def show(out: Path, mobs: Image.Image, big: Image.Image) -> None:
    """풀밭과 굴 바탕에 모아 본다"""
    one = Image.new("RGBA", (FW * 3, 192 + FH * 3), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 0))
    one.alpha_composite(charm().im, (300, 24))
    one.alpha_composite(big.crop((0, 0, FW * 3, FH)), (0, 192))
    one.alpha_composite(big.crop((0, FH, FW * 3, FH * 2)), (0, 192 + FH))
    one.alpha_composite(big.crop((FW * 3, FH, FW * 6, FH * 2)), (0, 192 + FH * 2))
    for name, bg in (("field", "#606c3c"), ("cave", "#30281f")):
        preview(one, out / f"dinovale_{name}.png", 3, bg)
        preview(one, out / f"dinovale_{name}_1x.png", 1, bg)
        preview(mobs, out / f"mobs_{name}.png", 5, bg)
    preview(charm().im, out / "charm.png", 12, "#30281f")
    dark = np.array(one)
    dark[dark[:, :, 3] > 0] = rgba(INK)
    preview(Image.fromarray(dark, "RGBA"), out / "silhouette.png", 2, "#ccc4b4")


def main() -> None:
    rows = [[draw(f).cv for f in range(5)] for draw in MOBS.values()]
    mobs = sheet(rows, 48, 48)
    kings = king_rows()
    big = sheet(kings, FW, FH)
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), mobs, big)
    for name, row in zip(MOBS, rows):
        check(name, sheet([row], 48, 48), air=AIR.get(name, (0, 0)))
    for i, row in enumerate(kings):
        for n, c in zip(COLS[i], row):
            check_king(f"tyrant {i}줄 {n}", c)
    for im in (big, charm().im):
        assert not off_palette(im), off_palette(im)
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(mobs, "mobs_dinovale.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_tyrant.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
