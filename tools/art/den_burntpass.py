"""불탄 고개의 몹 넷(불도마뱀, 재두루미, 숯등걸, 방아벌레)과 왕 불타는 호랑이의 노리개.

실행: python3 tools/art/den_burntpass.py [--preview 폴더]
결과: public/assets/mobs_burntpass.png/json(48x48, 다섯 칸씩 다섯 줄. 넷째 줄은 숯등걸이 쓰러져 남긴 불씨다).
      왕은 tiger_flametiger.py가 그린다. 여기서 함께 불러 boss_flametiger.png/json도 다시 뽑는다
칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 발바닥 외곽선은 y=45.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

import tiger_flametiger
from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, check, face, paint, spline
from pix import INK, OUT, PAL, Cv, off_palette, preview, save, sheet

P = PAL
DIRT, PAPER, IV, BRASS, ROCK = P["dirt"], P["paper"], P["ivory"], P["brass"], P["rock"]
RED, ROSE, NIGHT, STEEL, TEAL = P["red"], P["rose"], P["night"], P["steel"], P["teal"]
FOX, LACQ, BLUE, HAIR, LEAF, FIRE = P["fox"], P["lacquer"], P["blue"], P["hair"], P["leaf"], P["fire"]

FOOT = 45  # 발바닥 외곽선이 놓이는 줄


# ================================================================ 함께 쓰는 붓
def over(a: Big, draw: Callable[[Big], None]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선"""
    for ln in lines:
        a.line(ln, c)


def flame(a: Big, tongues: Sequence[tuple[Pt, Pt, Pt, float]], ramp: Ramp = FIRE[1:]) -> None:
    """(뿌리, 중간, 끝, 굵기) 불의 혀를 한 덩어리로 묶는다. 안쪽 층일수록 짧고 밝다"""
    for k, c in enumerate(ramp):
        m = np.zeros((a.h, a.w), bool)
        reach, thick = (1, 0.8, 0.58, 0.36)[k], (1, 0.68, 0.4, 0.2)[k]
        for r, q, t, w in tongues:
            s = spline([(*a.at(*r), w), (*a.at(*q), w * 0.86), (*a.at(*t), 0.4)])
            s = s[: max(2, int(len(s) * reach))]
            u = np.linspace(1, 0.3, len(s)) if k else np.ones(len(s))
            d = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1])
            m |= (d <= np.maximum(s[:, 2] * thick * u, 0.55)).any(-1)
        if k == 0:
            a._sep(m, INK, True)
        paint(a, m, c)


def ember(a: Big, x: int, y: int, big: bool = False) -> None:
    """튀는 불똥. 그림 밖에 뜨므로 테를 스스로 두른다"""
    if big:
        a.cv.grid(x, y, [".kk.", "kfyk", "kyok", ".kk."], {"k": INK, "f": FIRE[4], "y": FIRE[3], "o": FIRE[2]})
    else:
        a.cv.dots([(x, y)], FIRE[3])
        a.cv.dots([(x, y + 1)], FIRE[2])


SMOKE = [ROCK[3], ROCK[5], IV[2]]


def puffs(a: Big, items: Sequence[tuple[float, float, float]], ramp: Ramp = SMOKE) -> None:
    """(x, y, 반지름) 뭉게뭉게 이어진 재와 연기"""
    for x, y, r in items:
        a.ell(x, y, r, r * 0.92, ramp, sep=INK, full=True, bias=0.08)
    for x, y, r in items:
        a.ell(x + r * 0.1, y + r * 0.1, r * 0.8, r * 0.74, ramp, bias=0.08)


# ================================================================ 불도마뱀
SCALE = [RED[0], RED[1], RED[2], RED[3]]
SCALE_FAR = [LACQ[0], RED[0], RED[1]]
BELLY = [FOX[2], FOX[3], PAPER[3]]
GLOVE = [IV[1], IV[2], IV[3], WHITE]
IRON = [STEEL[0], STEEL[0], STEEL[1], STEEL[2]]
YAM = [ROSE[0], ROSE[1], ROSE[2]]
SCARF = [BRASS[1], BRASS[2], BRASS[3]]
FUR = [PAPER[0], PAPER[2], PAPER[3], IV[3]]
NEWT_C = {"k": INK, "w": WHITE, "r": RED[0], "t": ROSE[2], "p": RED[3], "y": BRASS[3]}

NEWT = [
    "..www...wwww.",
    ".wwwww.wwwwww",
    ".wkkww.wkkwww",
    ".wkkww.wkkwww",
    "..www...wwww.",
]
NEWT_BLINK = [
    ".............",
    "..kkk...kkkk.",
    ".kk.kk.kk..kk",
    ".............",
    ".............",
]
NEWT_BLOW = [
    ".kkk....kkkk.",
    ".wwkkk.kkkwww",
    ".wkkww.wkkwww",
    ".wkkww.wkkwww",
    "..www...wwww.",
]
NEWT_MAD = [
    "kkk.......kkk",
    ".kkkk...kkkk.",
    ".wwkkk.kkkwww",
    ".wwkww.wkkwww",
    "..www...wwww.",
]
NEWT_OUCH = [
    "kk.......kk",
    ".kkk...kkk.",
    "...kk.kk...",
    ".kkk...kkk.",
    "kk.......kk",
]


def yam(a: Big, x: float, y: float, deg: float, bitten: bool = False, r: float = 2.4) -> None:
    """군고구마. bitten이면 끝을 까서 노란 속이 보인다"""
    p, q = polar((x, y), deg + 180, r * 1.3), polar((x, y), deg, r * 1.3)
    a.limb([p, (x, y), q], [r * 0.6, r, r * 0.6], YAM, sep=INK, full=True)
    if bitten:
        c = polar((x, y), deg, r * 1.1)
        a.ell(*c, r * 0.86, r * 0.86, [FIRE[3], BRASS[3], FIRE[4]], sep=ROSE[0], full=True)


def stove(a: Big, x: float, y: float, rot: float = 0, heat: float = 0, yams: bool = True) -> None:
    """등에 진 무쇠 화로. (x, y)는 몸통 가운데. heat는 솟는 불의 높이"""
    a.pose(rot, (0, 0), (x, y))
    if heat:
        flame(a, [((-3, -5), (-4.6, -5 - heat * 0.5), (-2.4, -5 - heat * 0.8), 2.6), ((3, -5), (4.6, -5 - heat * 0.5), (5, -5 - heat * 0.72), 2.6), ((0, -5), (-0.6, -5 - heat * 0.6), (1.6, -5 - heat), 3.6)])
    if yams:
        yam(a, -4, -6.4, 112)
        yam(a, 4.2, -6.4, 62)
        yam(a, 0.4, -7.4, 84, True, 2.7)
    m = a.puff(a.shape([(-6.6, -4), (6.6, -4), (7.4, 1), (5, 6), (-5, 6), (-7.4, 1)], n=6), IRON, 5, sep=INK, full=True, bias=0.05)
    a.limb([(-6.8, -4.6), (6.8, -4.6)], [1.5, 1.5], BRASS[1:], sep=INK, full=True)
    # 아궁이로 비치는 속불
    a.ell(0.4, 1.6, 3.5, 2.7, [FIRE[1], FIRE[2]], sep=INK, full=True, clip=m)
    a.ell(0.4, 2.2, 2.2, 1.6, [FIRE[3]], clip=m)
    a.px([(0, 2), (1, 2)], FIRE[4])
    a.pose()


def newt_head(a: Big, x: float, y: float, rows: Sequence[str], mode: str, s: int = 1, tilt: float = 0) -> None:
    """넓적한 도마뱀 머리. s가 -1이면 뒤를 돌아본다"""
    a.pose(tilt, (x, y))
    if mode == "spit":
        # 턱이 빠지게 벌린 입
        a.limb([(x + s * 3, y + 5), (x - s * 4, y + 11), (x - s * 10, y + 12)], [4, 3, 2.2], BELLY, sep=INK, full=True)
    skull = a.ell(x + s * 0.6, y, 9, 7, SCALE, sep=INK, full=True, bias=0.06)
    lift = -2.4 if mode == "spit" else 0
    if mode == "spit":
        a.poly([(x - s * 11, y + 2), (x + s * 2, y + 3), (x + s * 3, y + 7), (x - s * 9, y + 11.4)], LACQ[0], sep=INK, full=True)
        a.ell(x - s * 5, y + 8.6, 3, 1.3, [FIRE[1], FIRE[2]])
    m = a.limb([(x, y + 1.6), (x - s * 5, y + 2 + lift), (x - s * 9, y + 2.4 + lift)], [6, 5, 3.8], SCALE, bias=0.1)
    a.stamp(x - s * 11, y + 0.6 + lift, [(0, 0)], INK)
    a.stamp(x - s * 8.4, y - 0.4 + lift, [(0, 0)], INK)
    if mode == "spit":
        for u in (7.4, 4.4):
            a.stamp(x - s * u, y + 5, [(0, 0), (s, 0), (0, 1)], WHITE)
    elif mode == "blow":
        a.ell(x - s * 3.6, y + 5, 5, 4.2, [RED[2], RED[3], FOX[3]], sep=RED[0], full=True, bias=0.2)
        a.ell(x - s * 12, y + 4.4, 2.2, 2.2, [RED[1], RED[3]], sep=INK, full=True)
        a.stamp(x - s * 13, y + 4, [(0, 0), (0, 1)], INK)
    elif mode == "stuff":
        yam(a, x - s * 11, y + 4, 180 if s > 0 else 0, True, 3.2)
        a.line([(x - s * 7, y + 1), (x - s * 6, y + 4), (x - s * 7, y + 7)], INK)
    else:
        jaw = a.shape([(x - s * 12.6, y + 3.4), (x - s * 5, y + 4.6), (x + s * 5, y + 2.8), (x + s * 5, y + 8), (x - s * 5, y + 8.6), (x - s * 12, y + 6.4)], n=6)
        paint(a, jaw & (m | skull), FOX[3])
        a.line([(x - s * 12.4, y + 3), (x - s * 7, y + 4.4), (x - s * 1, y + 4.2), (x + s * 3.4, y + 1.8)], INK)
        a.stamp(x + s * 4, y + 1, [(0, 0)], INK)
    face(a, x - s * 2.6, y - 0.6 + lift * 0.5, [r[::s] for r in rows], NEWT_C)
    # 귀덮개가 달린 털벙거지
    a.ell(x + s * 2, y - 8, 6.8, 5, [DIRT[0], DIRT[1], DIRT[2], DIRT[3]], sep=INK, full=True, clip=(a.yy - a.at(x, y - 6)[1]) < 1, bias=0.08)
    a.limb([(x + s * 8.4, y - 4), (x + s * 9.4, y), (x + s * 8.8, y + 3.6)], [2.4, 2.7, 2], FUR, sep=INK, full=True)
    a.limb([(x - s * 5, y - 5.8 + lift * 0.4), (x + s * 2, y - 7), (x + s * 8.8, y - 5.6)], [1.7, 1.9, 2], FUR, sep=INK, full=True)
    a.pose()


def newt_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """목장갑을 낀 팔"""
    a.limb(pts, [2.8, 2.4, 2], SCALE_FAR if far else SCALE, sep=INK, full=True)
    x, y = pts[-1]
    a.ell(x, y, 2.9, 2.5, GLOVE[:3] if far else GLOVE, sep=INK, full=True, bias=0.1)
    d = polar((0, 0), math.degrees(math.atan2(pts[-2][1] - y, x - pts[-2][0])), 1)
    a.limb([(x - d[0] * 2.6 - d[1] * 2, y - d[1] * 2.6 + d[0] * 2), (x - d[0] * 2.6 + d[1] * 2, y - d[1] * 2.6 - d[0] * 2)], [0.8, 0.8], [RED[1]], sep=INK)


def newt_leg(a: Big, hip: Pt, foot: Pt, far: bool = False) -> None:
    x, y = foot
    c = SCALE_FAR if far else SCALE
    a.limb([(x + 1, y), (x - 3, y + 0.4)], [2, 1.7], c, sep=INK, full=True)
    a.limb([hip, ((hip[0] + x) / 2 + 2, (hip[1] + y) / 2), (x + 1, y - 0.6)], [4.4, 3.2, 2], c, sep=INK, full=True)
    a.stamp(x - 4, y + 0.4, [(0, 0), (2, 0)], c[0])


def newt_body(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """배가 노란 통통한 몸. 등에 노란 점이 박혔다"""
    m = a.limb(pts, rr, SCALE, sep=INK, full=True)
    a.limb([(p[0] - r * 0.62, p[1] + r * 0.3) for p, r in zip(pts, rr)], [r * 0.66 for r in rr], BELLY, clip=m, bias=0.1)


def scarf(a: Big, x: float, y: float, w: float, fly: Pt) -> None:
    a.limb([(x + w * 0.6, y), (x + w * 0.6 + fly[0] * 0.5, y + fly[1] * 0.4), (x + w * 0.6 + fly[0], y + fly[1])], [1.8, 2, 1.8], SCARF, sep=INK, full=True)
    a.limb([(x - w, y - 0.6), (x, y + 1.4), (x + w, y - 1)], [2, 2.3, 2], SCARF, sep=INK, full=True)


def firelizard(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f + 3
        t = [(30, 41), (37, 42.6), (42.6, 41), (44, 36), (43.4, 32)]
        a.limb(t, [4.4, 3.4, 2.6, 2, 1.5], SCALE, sep=INK, full=True)
        flame(a, [((43.4, 32), (42, 28), (42 + f, 24), 2), ((43.6, 31), (45 - f, 25), (43.4 + f, 18 + f), 2.6)])
        newt_leg(a, (21, 38), (16, 43), True)
        stove(a, 32, 27.4 + b, 5)
        newt_body(a, [(17, 27 + b), (19.4, 32 + b * 0.6), (23, 38)], [5.4, 6.4, 6])
        a.line([(24, 24 + b), (16, 35 + b * 0.5)], DIRT[1])
        a.line([(23, 24 + b), (15, 35 + b * 0.5)], DIRT[4])
        newt_leg(a, (26, 38.8), (24, 43))
        newt_head(a, 15.6, 17 + b, NEWT_BLINK if f else NEWT, "grin")
        scarf(a, 17, 26 + b, 4, (5, 6))
        # 따끈한 군고구마를 내민다
        yam(a, 5.4, 30 + b, 104, True, 3)
        newt_arm(a, [(20, 30 + b), (15, 35.6 + b), (7.6, 34 + b)])
    elif f == 2:
        # 등 뒤의 화로에 볼을 부풀려 바람을 분다
        # 꼬리 끝의 불은 화로 밑을 데운다
        a.limb([(24, 41.4), (31, 43), (37, 42.6)], [4, 2.6, 1.7], SCALE, sep=INK, full=True)
        stove(a, 37.4, 30, 4, 15)
        flame(a, [((37, 42.6), (39.6, 41), (38.4, 36.6), 2.4), ((38, 43), (43, 42), (42.4, 38), 1.9)])
        newt_leg(a, (18, 39), (10, 43), True)
        newt_body(a, [(17, 29), (18, 33), (21, 38)], [5.6, 6.6, 6.4])
        newt_leg(a, (22, 39), (20, 43))
        newt_head(a, 15, 20, NEWT_BLOW, "blow", -1, 4)
        scarf(a, 15.6, 30, 5, (-9, 5))
        newt_arm(a, [(18, 32), (22, 36), (27, 33)])
    elif f == 3:
        # 앞으로 뛰어 엎드리며 불씨를 뱉는다
        a.limb([(35, 35), (41, 34), (44.6, 28), (42, 22)], [4.4, 3.4, 2.4, 1.6], SCALE, sep=INK, full=True)
        flame(a, [((42, 22), (39.6, 17), (41, 13), 2.2), ((42, 21), (45, 15), (42.6, 7), 3)])
        newt_leg(a, (33, 37), (41, 43), True)
        newt_arm(a, [(22, 32), (16, 38), (12, 42)], True)
        stove(a, 34, 21.6, 14, 7)
        newt_body(a, [(22, 27), (27, 32), (33, 36)], [5.4, 6.4, 5.6])
        a.line([(29, 25), (23, 37)], DIRT[1])
        a.line([(28, 25), (22, 37)], DIRT[4])
        newt_leg(a, (33, 37), (34, 43))
        newt_head(a, 18.4, 17, NEWT_MAD, "spit", 1, -4)
        scarf(a, 22, 27, 3.6, (6, 8))
        newt_arm(a, [(25, 33), (22, 38), (19, 42)])
    else:
        # 화로가 엎어지고 튀어나온 고구마가 입을 틀어막는다
        a.limb([(28, 42), (36, 43), (43, 41), (45, 35)], [4, 3, 2.4, 1.6], SCALE, sep=INK, full=True)
        newt_leg(a, (22, 39), (13, 41), True)
        stove(a, 37.4, 32, 66, 0, False)
        newt_body(a, [(22, 28), (22, 32), (23, 38.4)], [5.6, 6.6, 6.4])
        newt_leg(a, (24, 40), (16, 43))
        newt_arm(a, [(18, 30), (11, 32), (7, 28)], True)
        newt_head(a, 20.6, 19, NEWT_OUCH, "stuff", 1, 10)
        scarf(a, 22, 28.4, 4, (6, -1))
        newt_arm(a, [(26, 31), (33, 27), (35.6, 20)])
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(26, 18), (29, 15)], [(25, 14), (27, 12)]], WHITE)
        ember(a, 32, 8)
        ember(a, 44, 6)
    elif f == 3:
        over(a, lambda c: flame(c, [((4, 25.6), (6, 25), (9, 23.6), 3.2)]))
        for x, y, big in ((1, 31, True), (4, 16, False), (1, 19, False), (6, 35, False)):
            ember(a, x, y, big)
    elif f == 4:
        over(a, lambda c: yam(c, 41, 13, 30))
        over(a, lambda c: yam(c, 7, 9, 130, True))
    return a


# ================================================================ 재두루미
ASHY = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
ASHY_FAR = [NIGHT[2], STEEL[0], STEEL[1]]
NAPE = [STEEL[3], IV[3], WHITE]
SHIN = [LACQ[1], ROSE[0], ROSE[1]]
BILL = [BRASS[0], BRASS[1], PAPER[1]]
KERCH = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
TWIG = [DIRT[1], DIRT[2], DIRT[4]]


def broom(a: Big, top: Pt, bind: Pt, ln: float, spread: float, n: int = 7, bend: float = 0) -> None:
    """기다란 싸리비. bind에서 자루의 반대쪽으로 가지가 벌어진다"""
    d = math.degrees(math.atan2(top[1] - bind[1], bind[0] - top[0]))
    order = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))
    for i in order:
        u = i / (n - 1) * 2 - 1
        t = polar(bind, d + spread * u, ln * (1 - 0.1 * abs(u) + 0.08 * (i % 2)))
        mid = polar(bind, d + spread * u * 0.7 + bend, ln * 0.5)
        a.limb([polar(bind, d + 90, u), mid, t], [1.3, 1.5, 0.7], [TWIG[0], TWIG[1]] if i % 2 else [DIRT[2], DIRT[3], DIRT[5]], sep=DIRT[0], full=True)
    a.limb([top, bind], [1.1, 1.2], [LACQ[2], LACQ[3], LACQ[4]], sep=INK, full=True)
    a.limb([polar(bind, d + 90, 2), polar(bind, d - 90, 2)], [1.2, 1.2], [RED[1], RED[2]], sep=INK, full=True)
    a.limb([polar(polar(bind, d, 3), d + 90, 2.6), polar(polar(bind, d, 3), d - 90, 2.6)], [0.7, 0.7], [PAPER[3]])


CRANE_C = {"k": INK, "y": BRASS[3], "r": RED[2], "R": RED[1], "w": WHITE}
CRANE_EYE = [
    ".rrrrr.",
    "rrkkkkk",
    "rrykyrr",
    "RryyyrR",
    ".RrrrR.",
]
CRANE_BLINK = [
    ".rrrrr.",
    "rrrrrrr",
    "rrkkkrr",
    "RrrrrrR",
    ".RrrrR.",
]
CRANE_MAD = [
    ".krrrr.",
    "rkkkrrr",
    "rrykkkr",
    "RryyyrR",
    ".RrrrR.",
]
CRANE_OUCH = [
    ".kkrrr.",
    "rrrkkrr",
    "rrrrkkr",
    "rrrkkrR",
    ".kkrrR.",
]


def crane_head(a: Big, x: float, y: float, rows: Sequence[str], tilt: float = 0, gape: float = 0, towel: bool = True, fly: Pt = (6, 3)) -> None:
    """붉은 눈가와 곧은 부리. 머릿수건은 뒤에서 묶었다"""
    a.pose(tilt, (x, y))
    if towel:
        for q in (fly, (fly[0] - 1.6, fly[1] + 3)):
            a.limb([(x + 4.4, y - 1), (x + 4.4 + q[0] * 0.6, y - 1 + q[1] * 0.3), (x + 4.4 + q[0], y - 1 + q[1])], [1.1, 1.7, 1], KERCH[:3], sep=INK, full=True)
    if gape:
        a.limb([(x - 2, y + 2.4), (x - 7, y + 2.6 + gape * 0.6), (x - 12, y + 2 + gape)], [2, 1.3, 0.5], BILL, sep=INK, full=True)
        a.poly([(x - 3, y + 1), (x - 9, y + 1), (x - 8, y + 1.4 + gape * 0.6), (x - 3, y + 3)], RED[1])
    a.limb([(x - 3, y + 1.2), (x - 8, y + 1.4), (x - 13.4, y + 1.8)], [2.4, 1.7, 0.6], BILL, sep=INK, full=True)
    if not gape:
        a.line([(x - 4, y + 2.4), (x - 12, y + 2.4)], BRASS[0])
    a.ell(x, y, 5, 4.6, NAPE, sep=INK, full=True, bias=0.1)
    if towel:
        m = a.ell(x + 0.6, y - 1.6, 5.8, 4.6, KERCH, sep=INK, full=True, clip=(a.yy - a.at(x, y - 1.4)[1]) < (a.xx - a.at(x, y)[0]) * 0.24, bias=0.05)
        a.stamp(x - 2, y - 4, [(0, 0), (3, -1), (5, 1), (2, 1)], WHITE)
        a.ell(x + 5.4, y - 0.6, 1.4, 1.4, KERCH[1:], sep=INK, full=True)
        del m
    face(a, x - 1, y + 1.2, rows, CRANE_C)
    a.pose()


def shank(a: Big, hip: Pt, knee: Pt, foot: Pt, far: bool = False, flat: bool = True) -> None:
    """가는 다리. 무릎이 뒤로 꺾인다"""
    c = SHIN[:2] if far else SHIN
    a.limb([hip, ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2)], [2.6, 1.6], ASHY_FAR if far else ASHY, sep=INK, full=True)
    a.limb([((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2), knee, foot], [1.1, 1.4, 1], c, sep=INK, full=True)
    x, y = foot
    if flat:
        a.limb([(x + 2.4, y), (x - 4.4, y)], [0.8, 0.9], c, sep=INK, full=True)
    else:
        for d in (130, 180, 230):
            a.limb([foot, polar(foot, d, 5)], [0.8, 0.8], [c[-1]], sep=INK, full=True)
        a.ell(x, y, 1.3, 1.3, [c[-1]])


def crane_body(a: Big, x: float, y: float, rot: float, tail: float = 0) -> None:
    """달걀 같은 몸과 뒤로 처진 꽁지깃"""
    a.pose(rot, (x, y))
    for dx, dy, w in ((14, 1 + tail, 2), (15, 4.6 + tail, 2), (13, 8 + tail, 2)):
        a.limb([(x + 4, y), (x + 9, y + dy * 0.5), (x + dx, y + dy)], [3, w * 1.2, 0.8], ASHY_FAR, sep=INK, full=True)
    a.ell(x, y, 9.6, 6.6, ASHY, sep=INK, full=True, bias=0.04)
    a.pose()


def crane_wing(a: Big, root: Pt, tips: Sequence[Pt], grip: Pt | None = None) -> None:
    """날개. grip이면 앞깃으로 자루를 감아쥔다"""
    for i, t in enumerate(tips):
        p = (root[0] + i * 0.6, root[1] + i * 0.4)
        a.limb([p, ((p[0] + t[0]) / 2, (p[1] + t[1]) / 2 - 0.6), t], [2.6, 2.4, 0.9], ASHY, sep=INK, full=True, tip=([NIGHT[1], NIGHT[2], NIGHT[3]], 0.7), bias=0.08)
    if grip:
        q = ((root[0] + grip[0]) / 2 + 1, max(root[1], grip[1]) + 1.6)
        a.limb([root, q, grip], [3, 2.5, 1.8], [STEEL[1], STEEL[2], STEEL[3], STEEL[4]], sep=INK, full=True)
        for d in (110, 180, 240):
            a.limb([grip, polar(grip, d, 2.8)], [1.3, 0.7], [NIGHT[2], NIGHT[3]], sep=INK, full=True)


def crane_neck(a: Big, pts: Sequence[Pt]) -> None:
    """앞은 잿빛, 뒷목은 희다"""
    n = len(pts)
    m = a.limb(pts, [2.6 + 1.2 * i / (n - 1) for i in range(n)], NAPE, sep=INK, full=True, bias=0.15)
    a.limb([(p[0] - 2 - 0.6 * i / (n - 1), p[1] + 0.6) for i, p in enumerate(pts[1:], 1)], [1.6 + 1.4 * i / (n - 1) for i in range(1, n)], [STEEL[1], STEEL[2]], clip=m)


def ashcrane(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        shank(a, (30, 32), (33, 37), (32.4, 43.6), True)
        shank(a, (24, 32), (24.4, 37.6), (20.8, 43.6))
        crane_body(a, 28, 27 + b, 16)
        # 자루가 목 앞을 지나면 목이 토막 나 보이므로 목 뒤로 뺀다
        broom(a, (32.4, 5 + b * 0.6), (14, 29), 15.4, 24)
        crane_neck(a, [(19.4, 10 + b), (20, 16 + b), (21, 24 + b)])
        crane_wing(a, (25, 25 + b), [(35, 32 + b), (31, 33 + b)], (17, 24.6 + b * 0.4))
        crane_head(a, 19, 8.6 + b, CRANE_BLINK if b else CRANE_EYE)
    elif f == 2:
        # 비를 방망이처럼 어깨에 메고 무릎을 굽힌다
        shank(a, (33, 34), (38, 38), (35, 43.6), True)
        shank(a, (25, 35), (28, 39.4), (22, 43.6))
        broom(a, (13, 36), (30, 17), 16, 24)
        crane_body(a, 29, 31, 8)
        crane_neck(a, [(17, 18), (18.6, 23), (21.4, 28)])
        crane_wing(a, (26, 28), [(38, 34), (35, 37)], (17, 32))
        crane_head(a, 16.4, 16, CRANE_MAD, 4)
    elif f == 3:
        # 비로 재를 쓸어 앞에 뿌린다
        shank(a, (34, 27), (40, 33), (43, 43.6), True)
        shank(a, (30, 28), (28, 36), (31, 43.6))
        for tips in ([(44, 9), (40, 5), (35, 4)],):
            crane_wing(a, (32, 20), tips)
        crane_body(a, 32, 23, 2, -3)
        crane_neck(a, [(15, 14), (20, 17), (26, 21)])
        broom(a, (43, 17), (18.4, 33), 15, 24, bend=14)
        crane_wing(a, (29, 24), [(38, 30)], (22.6, 30))
        crane_head(a, 14.4, 11.6, CRANE_MAD, -6, 3, fly=(8, -3))
    else:
        # 뒤집어쓴 재에 재채기를 한다
        broom(a, (44, 41.4), (22, 42.4), 9, 20)
        shank(a, (31, 32), (33, 37.6), (32, 43.6), True)
        shank(a, (25, 33), (20, 36), (14, 33), flat=False)
        crane_wing(a, (33, 24), [(45, 17), (46, 22), (43, 27)])
        crane_body(a, 29, 27, 24)
        crane_neck(a, [(21, 13), (23, 18), (23, 25)])
        crane_wing(a, (24, 25), [(12, 26), (13, 22), (15, 18)])
        crane_head(a, 21, 11.6, CRANE_OUCH, 14, 4, towel=False)
        puffs(a, [(17, 7.4, 1.9), (26.6, 8, 2.4), (24.6, 5.4, 3), (20.4, 5, 3.2)])
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(24, 4), (27, 2)], [(21, 8), (23, 6)]], WHITE)
    elif f == 3:
        over(a, lambda c: puffs(c, [(3.4, 24, 2.4), (9.6, 25.4, 2.6), (12.4, 29.6, 2.4), (6, 29, 4.2), (3.2, 34, 2.4)]))
        # 재 속에 남은 불씨
        for x, y in ((6, 29), (10, 26), (4, 33)):
            ember(a, x, y)
        a.cv.dots([(13, 21), (15, 24), (1, 39), (2, 42), (9, 21)], IV[2])
    elif f == 4:
        over(a, lambda c: (c.limb([(36, 6), (39, 7), (42, 5)], [1.6, 2.4, 1.4], KERCH, sep=INK, full=True), c.limb([(41, 6), (44, 9)], [1.4, 0.9], KERCH)))
        a.cv.dots([(6, 13), (3, 16), (7, 18), (2, 20), (31, 9), (13, 3)], IV[2])
    return a


# ================================================================ 숯등걸
CHAR = [INK, HAIR[0], STEEL[0], STEEL[1]]  # 숯의 푸르스름한 윤기
CHAR_ARM = [HAIR[0], STEEL[0], STEEL[1]]
ASHEN = [IV[0], IV[1], IV[2], IV[3]]
SPROUT = [LEAF[2], LEAF[3], LEAF[4]]

LOG_C = {"k": INK, "y": FIRE[3], "f": FIRE[4], "o": FIRE[2], "w": IV[3], "g": IV[1], "G": IV[2], "r": FIRE[1]}
LOG = [
    ".www........www.",
    "wwwwGw....wwwwGw",
    "GwkkkkG..GwkkkkG",
    ".kfffyk..kfffyk.",
    ".kfkkyk..kfkkyk.",
    ".kykkyk..kykkyk.",
    "..kkkk....kkkk..",
]
LOG_BLINK = [
    "................",
    ".www........www.",
    "wwwwGw....wwwwGw",
    "GwwwwGw..GwwwwGG",
    ".kkkkkk..kkkkkk.",
    ".yooooy..yooooy.",
    "..kkkk....kkkk..",
]
LOG_HOT = [
    "ww............ww",
    "wwwG.........Gww",
    "GwwwwG.....GwwwG",
    ".kkwwwG...Gwwkkk",
    ".kffkkk...kkkffk",
    "..kfffk...kfffk.",
    "...kkk.....kkk..",
]
LOG_OUCH = [
    "ww...........www",
    "wwwG.......Gwwww",
    ".yy.........yy..",
    "..yyy.....yyy...",
    "....yy...yy.....",
    "..yyy.....yyy...",
    ".yy.........yy..",
]


def crack(a: Big, pts: Sequence[Pt], w: float, m: np.ndarray, hot: int = 0) -> None:
    """속불이 새는 틈. hot이면 속이 더 희다"""
    a._put(a.wedge(pts, w + 0.7, 0.72) & m, np.zeros(m.shape, int), [FIRE[1]])
    a._put(a.wedge(pts, w, 0.3) & m, np.zeros(m.shape, int), [FIRE[2 + (hot > 0)]])
    if w > 1.1:
        a._put(a.wedge(pts[:-1] if len(pts) > 2 else pts, w * 0.4, 0.2) & m, np.zeros(m.shape, int), [FIRE[3 + (hot > 0)]])


def sprout(a: Big, x: float, y: float, lean: float = 0, droop: float = 0) -> None:
    """정수리에 돋은 새싹"""
    tip = (x + lean, y - 5.4 + droop)
    a.limb([(x, y + 1), (x + lean * 0.3, y - 3), tip], [0.8, 0.8, 0.8], [LEAF[3], LEAF[4]], sep=INK, full=True)
    for s in (-1, 1):
        q = (tip[0] + s * 5.4, tip[1] - 2.6 + droop * 1.4)
        mid = (tip[0] + s * 3, tip[1] - 2.8 + droop * 0.5)
        m = a.limb([tip, mid, q], [0.8, 2.1, 0.5], SPROUT, sep=INK, full=True, bias=0.14)
        a.line([tip, mid], P["heal"][3], m)


def twig_arm(a: Big, pts: Sequence[Pt], fingers: Sequence[float]) -> None:
    """숯이 된 나뭇가지 팔. 손끝이 아직 발갛다"""
    for d in fingers:
        q = polar(pts[-1], d, 3.4)
        a.limb([pts[-1], q], [1.2, 0.8], CHAR_ARM, sep=INK, full=True)
        a.px([q], FIRE[2])
    a.limb(pts, [2.5, 2, 1.7], CHAR_ARM, sep=INK, full=True, bias=0.1)


def roots(a: Big, x: float, items: Sequence[tuple[float, float]], y: float = 43.6) -> None:
    """발 노릇을 하는 뿌리. (시작, 끝)은 x에서 잰 거리"""
    for p, q in items:
        a.limb([(x + p, y - 5), (x + (p + q) / 2, y - 1.4), (x + q, y)], [3.4, 2.6, 1.2], CHAR, sep=INK, full=True, bias=0.05)


def trunk(a: Big, x: float, y: float, k: float = 1.0, low: float = 0) -> np.ndarray:
    """그루터기 몸통. (x, y)는 밑동 가운데. 타다 만 윗동은 들쭉날쭉하고 재가 하얗게 앉았다.
    k는 부푼 정도, low는 윗동을 주저앉히는 깊이"""
    top = [(-10.6, -24), (-10, -29.6), (-7, -26), (-4, -28.4), (0, -25.4), (4, -29), (6.6, -26), (9, -31.6), (11, -25)]
    pts = [(-14.4, 0), (-12.4 * k, -6), (-11.2 * k, -15), *[(u * (1 + (k - 1) * 0.5), v * (1 + (k - 1) * 0.4) + low) for u, v in top], (12 * k, -15), (13 * k, -6), (15, 0)]
    m = a.puff(a.shape([(x + u, y + v) for u, v in pts], False), CHAR, 9, sep=INK, full=True, bias=-0.04)
    # 거북 등처럼 갈라진 숯의 결
    for u, v0, v1 in ((-7, -22, -14), (8.4, -24, -15), (10.6, -11, -3), (-10.4, -11, -3), (-4, -7, -1), (6, -6, -1)):
        a._put(a.wedge([(x + u * k, y + v0), (x + (u + 0.8) * k, y + (v0 + v1) / 2), (x + (u - 0.2) * k, y + v1)], 0.4, 0.3) & m, np.zeros(m.shape, int), [INK])
    # 윗동에 앉은 재
    up = np.zeros_like(m)
    up[1:] = m[:-1]
    up2 = np.zeros_like(m)
    up2[2:] = m[:-2]
    c, s = math.cos(a.ang), math.sin(a.ang)
    x0, y0 = a.at(x, y)
    v = -(a.xx - x0) * s + (a.yy - y0) * c - low
    paint(a, m & ~up2 & (v < -20), IV[1])
    paint(a, m & ~up & (v < -20), IV[2])
    edge = np.zeros_like(m)
    edge[:, 1:] = m[:, :-1]
    paint(a, m & ~edge & (v >= -20) & (v < -3), STEEL[2])
    # 그늘진 쪽도 어두운 바탕에 묻히지 않게 한다
    far = np.zeros_like(m)
    far[:, :-1] = m[:, 1:]
    paint(a, m & ~far & (v < -3), STEEL[0])
    return m


def beard(a: Big, x: float, y: float, sway: float = 0, k: float = 1) -> None:
    """재가 엉긴 수염"""
    for dx, tx, ln, w in ((-5, -6.4, 5.4, 2.2), (5.4, 7, 5.4, 2.2), (-2.4, -2.4, 7.4, 2.4), (2.8, 3, 7.2, 2.4), (0.2, 0.2, 8.4, 2.4)):
        a.limb([(x + dx, y), (x + (dx + tx) / 2 + sway * 0.4, y + ln * k * 0.6), (x + tx + sway, y + ln * k)], [w, w * 0.9, 0.5], ASHEN, sep=IV[0], full=True, bias=0.1)


def charstump(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        # 쪼그려 앉은 듯 납작하다. 달아오르면 벌떡 솟는다
        b = f + 4
        roots(a, 24, ((-8, -19), (9, 19), (0, 3)))
        sprout(a, 24.6, 15.4 + b, f * 0.8)
        m = trunk(a, 24, 42 + f * 0.4, 1.06 + f * 0.02, 4 + f * 0.6)
        # 틈은 눈과 떨어져 있어야 눈이 묻히지 않는다
        crack(a, [(32, 15 + b), (34.6, 19 + b), (33, 23 + b), (35, 27 + b)], 1.2, m)
        b = f
        crack(a, [(21, 33), (24, 37), (21.6, 41.6)], 2.4 + b * 0.5, m, b)
        crack(a, [(24, 37), (29, 35)], 1.5 + b * 0.4, m, b)
        crack(a, [(36, 30), (33.4, 34), (35, 40)], 1.1, m)
        crack(a, [(12.6, 29), (14, 33)], 1, m)
        beard(a, 22, 31.4 + b, 0, 0.72)
        a.ell(21.6, 30 + b, 2.6, 2.1, [HAIR[1], HAIR[2], ROCK[3]], sep=INK, full=True)
        face(a, 22, 24.4 + b, LOG_BLINK if b else LOG, LOG_C)
        # 제 배의 틈에 손을 쬔다
        twig_arm(a, [(12.4, 30 + b), (9, 36 + b), (15, 38.6 + b)], (30, -14))
        twig_arm(a, [(35.6, 30 + b), (39.4, 36 + b), (32, 38.6 + b)], (150, 194))
    elif f == 2:
        # 틈이 벌어지며 온몸이 달아오른다
        roots(a, 24, ((-9, -20), (10, 20), (0, 3)))
        flame(a, [((17, 14), (13.6, 9), (16.4, 2.4), 3.2), ((33, 14), (36.4, 9), (33.6, 1.4), 3.4)])
        m = trunk(a, 24, 42, 1.16)
        for q, w in (([(17, 13.4), (13, 17), (12.6, 24)], 1.2), ([(32, 13), (36, 18), (35, 26)], 1.5), ([(10.4, 28), (14.4, 32), (12, 38)], 1.5), ([(38, 29), (34, 33), (36, 39)], 1.5), ([(24, 31), (21, 37), (24, 42)], 2.6), ([(21, 37), (17, 36)], 1.4), ([(23, 38), (29, 35)], 1.6)):
            crack(a, q, w, m, 1)
        beard(a, 23, 27.4, 0, 0.8)
        a.ell(22.6, 26, 2.8, 2.1, [HAIR[1], HAIR[2], ROCK[3]], sep=INK, full=True)
        face(a, 23, 20.6, LOG_HOT, LOG_C)
        twig_arm(a, [(10.6, 30), (5, 27), (4.4, 20)], (60, 100, 140))
        twig_arm(a, [(37.6, 30), (43, 27), (43.4, 20)], (40, 80, 120))
        sprout(a, 24.6, 14, 1.4, 0)
    elif f == 3:
        # 몸을 던져 들이받는다
        for p, q in (((27, 36), (41, 41)), ((31, 34), (44, 35)), ((23, 38), (33, 44))):
            a.limb([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 - 1), q], [3.4, 2.6, 1.1], CHAR, sep=INK, full=True)
        twig_arm(a, [(33, 22), (40, 18), (43, 12)], (40, 90))
        a.pose(-32, (26, 38), (3, -1))
        m = trunk(a, 26, 40, 1.04)
        for q, w in (([(33, 13), (35, 19), (33, 24)], 1.4), ([(24, 31), (21, 36), (24, 40)], 2.2), ([(22, 36), (29, 33)], 1.4), ([(37, 28), (34, 32), (36, 37)], 1.2)):
            crack(a, q, w, m, 1)
        sprout(a, 26, 14, 4, 1.4)
        a.pose()
        # 얼굴은 기울이지 않아야 또렷하다
        cx, cy = 15.6, 24.6
        beard(a, cx + 1, cy + 6.4, 5, 0.9)
        a.ell(cx - 0.6, cy + 6.8, 5, 3.4, [RED[0]], sep=INK, full=True)
        a.ell(cx - 0.6, cy + 8, 3, 1.6, [FIRE[2], FIRE[3]])
        for dx in (-4, -1, 2):
            a.stamp(cx + dx, cy + 4.6, [(0, 0), (1, 0)], IV[3])
        a.ell(cx - 1, cy + 3, 2.8, 2, [HAIR[1], HAIR[2], ROCK[3]], sep=INK, full=True)
        face(a, cx, cy - 2, LOG_HOT, LOG_C, shear=0.3)
        twig_arm(a, [(21, 36), (15, 40), (9, 39)], (150, 190, 230))
    else:
        # 숯 껍질이 떨어져 나가고 새싹이 풀이 죽는다
        roots(a, 27, ((-7, -14), (8, 16), (0, 4)))
        a.pose(12, (27, 42))
        m = trunk(a, 27, 42, 0.98)
        sprout(a, 27, 14.4, -4, 3)
        # 떨어져 나간 자리에 생나무 살이 드러난다
        a.puff(a.shape([(32, 27), (38, 25), (41, 31), (38, 37), (33, 35)], n=6) & m, [DIRT[1], DIRT[3], DIRT[5]], 5, sep=INK, full=True)
        crack(a, [(24, 34), (27, 38), (25, 41)], 1, m)
        beard(a, 24, 29.4, -3, 0.9)
        a.ell(23.4, 30, 3.4, 3, [RED[0]], sep=INK, full=True)
        a.ell(23.4, 31.4, 2.2, 1.2, [ROSE[1]])
        a.ell(23, 26, 2.6, 2, [HAIR[1], HAIR[2], ROCK[3]], sep=INK, full=True)
        a.pose()
        face(a, 25.4, 21, LOG_OUCH, LOG_C, shear=-0.2)
        twig_arm(a, [(16, 27), (9, 26), (6, 20)], (70, 110, 150))
        twig_arm(a, [(39, 30), (44, 26), (43.6, 19)], (60, 100))
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        ember(a, 11, 6)
        ember(a, 38, 5)
        ember(a, 9, 12, True)
    elif f == 3:
        for x, y, big in ((1, 14, True), (4, 9, False), (1, 26, False), (2, 32, True), (7, 6, True), (5, 43, False)):
            ember(a, x, y, big)
        streak(a, [[(40, 25), (46, 23)], [(42, 30), (46, 29)]], IV[3])
    elif f == 4:
        for x, y, r in ((8, 34, 2.2), (4, 40, 1.8), (43, 38, 2)):
            over(a, lambda c, x=x, y=y, r=r: c.poly([(x - r, y), (x, y - r), (x + r, y - r * 0.2), (x + r * 0.4, y + r)], HAIR[1]))
            a.cv.px(int(x), int(y - r + 1), ROCK[3])
        a.cv.dots([(5, 30), (10, 38), (2, 35), (12, 42), (46, 33), (7, 44), (40, 42), (45, 43)], ROCK[4])
    return a


PEEP = [
    ".kkk....kkk.",
    "kfffk..kfffk",
    "kfkkk..kfkkk",
    "kykkk..kykkk",
    ".kkk....kkk.",
]
PEEP_SHUT = [
    "............",
    ".kkk....kkk.",
    "kyyyk..kyyyk",
    ".kkk....kkk.",
    "............",
]


def coal(a: Big, pts: Sequence[Pt], ash: float = 0) -> np.ndarray:
    """무너져 쌓인 숯 조각 하나. ash는 윗면에 앉은 재의 두께"""
    m = a.puff(a.shape(pts, False), CHAR, 5, sep=INK, full=True, bias=0.02)
    for k, c in ((1, IV[2]), (2, IV[1])):
        up = np.zeros_like(m)
        up[k:] = m[:-k]
        if ash >= k:
            paint(a, m & ~up & (a.yy < min(y for _, y in pts) + 5), c)
    return m


def cinders(f: int) -> Big:
    """숯등걸이 쓰러진 자리. 숯 조각 사이에서 눈만 말똥거리다가, 불씨가 살아나면 다시 타오른다"""
    a = Big(48, 48)
    glow = (0, 1, 2, 2, 0)[f]
    if glow:
        flame(a, [((20, 34), (17.6, 29), (20, 27.4 - glow * 3), 2 + glow * 0.8), ((30, 35), (32.4, 31), (30.4, 29.6 - glow * 3), 1.6 + glow * 0.8)])
    gap = 3 if f == 4 else 0
    m = coal(a, [(16, 34), (21, 28.6 - gap), (28, 27.6 - gap), (33, 33), (30, 40), (18, 40)], 2)
    crack(a, [(28, 29), (30, 33), (28.6, 38)], 1.4, m, glow)
    sprout(a, 24.6, 28 - gap, f in (1, 2) and 0.8 or 0, 1.6 if f == 4 else 0)
    left = coal(a, [(7 - gap, 43), (8 - gap, 36.6), (13 - gap, 33.4), (18 - gap, 38), (18 - gap, 43.6)], 1)
    crack(a, [(10 - gap, 36), (13 - gap, 39), (11.6 - gap, 43)], 1.3, left, glow)
    right = coal(a, [(29 + gap, 43.6), (30 + gap, 37), (36 + gap, 33.6), (40.6 + gap, 38), (41 + gap, 43)], 1)
    crack(a, [(37.6 + gap, 35), (34.6 + gap, 39), (37 + gap, 43)], 1.3, right, glow)
    # 조각 사이의 어둠에서 속불이 샌다
    a.ell(23.6, 40, 8.4, 4.4, [FIRE[0], FIRE[1]] if glow == 0 else [FIRE[1], FIRE[2]], sep=INK, full=True)
    a.ell(23.6, 40.2, 6.8, 3.2, [INK])
    if f == 4:
        face(a, 23.6, 39.6, LOG_OUCH[1:6], LOG_C)
    else:
        a.cv.grid(18, 38, PEEP_SHUT if f == 1 else PEEP, LOG_C)
    front = coal(a, [(15, 44), (18, 41.6), (22, 43), (26, 41.8), (31, 44)], 1)
    crack(a, [(20, 42), (22, 44)], 0.8, front, glow)
    plug(a, 3)
    a = finish(a, FOOT)
    for x, y, big in {1: ((13, 27, False), (35, 28, False)), 2: ((12, 24, True), (37, 22, False), (27, 17, False)), 3: ((12, 24, True), (37, 22, False), (27, 17, False))}.get(f, ()):
        ember(a, x, y, big)
    if f == 4:
        a.cv.dots([(3, 34), (8, 29), (15, 24), (33, 24), (41, 29), (45, 35)], ROCK[4])
    return a


# ================================================================ 방아벌레
SHELL = [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[4]]
PLATE = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[5]]
UNDER = [DIRT[3], DIRT[4], DIRT[5]]
LEGS = [HAIR[0], HAIR[1], HAIR[2]]
LEGS_FAR = [HAIR[0], HAIR[1]]
WOOD = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
DOUGH = [IV[2], IV[3], WHITE]
SASH = [TEAL[0], TEAL[1], TEAL[2]]

CLICK_C = {"k": INK, "w": WHITE, "r": ROSE[2], "m": RED[0], "t": ROSE[1], "d": DIRT[0]}
CLICK = [
    ".kk....kkk.",
    "k..........",
    ".www..wwww.",
    ".kkw..kkww.",
    ".kkw..kkww.",
    "r.........r",
    "...kkkk....",
]
CLICK_BLINK = [
    ".kk....kkk.",
    "k..........",
    "...........",
    ".kkk..kkkk.",
    ".k.k..k..k.",
    "r.........r",
    "...kkkk....",
]
CLICK_MAD = [
    "kk.......kk",
    ".kkk...kkk.",
    ".kwk...kwk.",
    ".kkw...wkk.",
    "...........",
    "..kwwwwk...",
    "..kkkkkk...",
]
CLICK_OUCH = [
    "kk......kk",
    ".kkk..kkk.",
    "...kkkk...",
    ".kkk..kkk.",
    "kk......kk",
    "..........",
    "..........",
]


def pestle(a: Big, p: Pt, q: Pt, w: float = 3.8, dough: bool = True) -> None:
    """허리가 잘록한 절굿공이. p가 찧는 쪽이고 떡이 묻었다"""
    lerp = lambda k: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
    m = a.limb([lerp(k) for k in (0, 0.2, 0.42, 0.58, 0.8, 1)], [w, w, w * 0.5, w * 0.5, w * 0.9, w * 0.86], WOOD, sep=INK, full=True)
    if dough:
        a.ell(*lerp(-0.02), w * 1.16, w * 0.9, DOUGH, sep=PAPER[0], full=True, bias=0.1)
    del m


def strawring(a: Big, x: float, y: float, rot: float = 0) -> None:
    """짐을 일 때 받치는 짚 똬리"""
    a.pose(rot, (x, y))
    m = a.ell(x, y, 6.4, 3.4, [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True, bias=0.1)
    for dx in (-5, -2, 1, 4):
        a.line([(x + dx + 1, y + 0.6), (x + dx, y + 4)], BRASS[0], m)
    a.ell(x, y - 1.2, 3.2, 1.1, [INK])
    a.pose()


def feeler(a: Big, pts: Sequence[Pt]) -> None:
    """톱니 진 더듬이"""
    a.limb(pts, [0.8] * len(pts), [DIRT[1]], sep=INK, full=True)
    s = spline(pts, 6)
    for i in range(3, len(s), 5):
        a.stamp(s[i][0], s[i][1], [(0, -1), (1, -1)], DIRT[2])


def bug_leg(a: Big, pts: Sequence[Pt], far: bool = False, r: float = 1.5) -> None:
    a.limb(pts, [r, r * 0.9, r * 0.7][: len(pts)] if len(pts) < 4 else [r, r, r * 0.9, r * 0.7], LEGS_FAR if far else LEGS, sep=INK, full=True)


def wingcase(a: Big, root: Pt, tail: Pt, w: float, belly: int = 0) -> np.ndarray:
    """길쭉하고 납작한 딱지날개. 나란한 골이 진다. belly는 배가 보이는 쪽(-1 또는 1)"""
    lerp = lambda k: (root[0] + (tail[0] - root[0]) * k, root[1] + (tail[1] - root[1]) * k)
    n = math.hypot(tail[0] - root[0], tail[1] - root[1])
    nx, ny = -(tail[1] - root[1]) / n, (tail[0] - root[0]) / n
    m = a.limb([lerp(0), lerp(0.35), lerp(0.72), lerp(1)], [w * 0.92, w, w * 0.8, w * 0.22], SHELL, sep=INK, full=True)
    for k in (-0.42, 0.08, 0.56):
        a.line([(lerp(0.02)[0] + nx * w * k, lerp(0.02)[1] + ny * w * k), (lerp(0.5)[0] + nx * w * k, lerp(0.5)[1] + ny * w * k), (lerp(0.92)[0] + nx * w * k * 0.3, lerp(0.92)[1] + ny * w * k * 0.3)], SHELL[0], m)
    if belly:
        c = [(lerp(k)[0] + nx * w * 0.72 * belly * v, lerp(k)[1] + ny * w * 0.72 * belly * v) for k, v in ((0.02, 1), (0.4, 1), (0.78, 0.8))]
        a.limb(c, [w * 0.56, w * 0.6, w * 0.4], UNDER, clip=m, sep=DIRT[0])
        for k in (0.2, 0.42, 0.62):
            p = lerp(k)
            a.line([(p[0] + nx * w * 0.36 * belly, p[1] + ny * w * 0.36 * belly), (p[0] + nx * w * belly, p[1] + ny * w * belly)], DIRT[2], m)
    return m


def shield(a: Big, x: float, y: float, rot: float, w: float = 7, h: float = 5.4) -> None:
    """앞가슴 방패. 뒤쪽 두 귀퉁이가 뾰족하다. rot 0이면 머리가 위"""
    a.pose(rot, (x, y))
    a.puff(a.shape([(x - w * 0.7, y - h), (x + w * 0.7, y - h), (x + w, y), (x + w * 1.14, y + h * 1.2), (x + w * 0.6, y + h * 0.6), (x - w * 0.6, y + h * 0.6), (x - w * 1.14, y + h * 1.2), (x - w, y)], False), PLATE, 5, sep=INK, full=True, bias=0.05)
    a.pose()


def click_head(a: Big, x: float, y: float, rows: Sequence[str], tilt: float = 0, r: float = 6.6) -> None:
    a.pose(tilt, (x, y))
    a.ell(x, y, r + 0.4, r - 0.4, [DIRT[1], DIRT[2], DIRT[3], DIRT[5]], sep=INK, full=True, bias=0.1)
    a.pose()
    face(a, x - 0.8, y + 0.6, rows, CLICK_C)


def clickbeetle(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        bug_leg(a, [(26, 36), (20, 39), (19, 44)], True)
        wingcase(a, (25, 27 + b), (43, 41.6), 7.8, 1)
        a.limb([(25, 37 + b * 0.5), (31, 34 + b * 0.5), (36, 27.6 + b * 0.5)], [1.7] * 3, SASH, sep=INK, full=True)
        shield(a, 23.6, 25.4 + b, 44, 7.4, 4.8)
        bug_leg(a, [(30, 38), (27, 41), (29, 44)])
        feeler(a, [(24, 15 + b), (30, 11 + b), (36, 15 + b)])
        feeler(a, [(20, 13 + b), (22, 8.6 + b), (28, 7.6 + b)])
        click_head(a, 20, 20 + b, CLICK_BLINK if b else CLICK, -4, 7)
        strawring(a, 21, 13.2 + b, 4)
        pestle(a, (6.6, 40), (6.6, 13), 3.9)
        # 허리가 잘록한 데를 두 손으로 끌어안았다
        bug_leg(a, [(22, 34 + b), (14, 35 + b), (6, 29.4 + b)], False, 1.6)
        bug_leg(a, [(19, 28.6 + b), (13, 29 + b), (6.6, 25 + b)], False, 1.6)
    elif f == 2:
        # 등을 대고 벌렁 누워 몸을 활처럼 당긴다
        feeler(a, [(9, 35), (5, 32), (2, 34)])
        wingcase(a, (24, 38), (45, 33), 6.6, -1)
        a.limb([(31, 31), (33, 36), (32.6, 42.6)], [1.6] * 3, SASH, sep=INK, full=True)
        shield(a, 22, 38, -84, 6, 4.4)
        bug_leg(a, [(40, 31), (42.6, 26.4), (46, 27)], True, 1.3)
        bug_leg(a, [(35, 31), (37.6, 24), (42, 21.6)], False, 1.4)
        click_head(a, 13, 36.6, CLICK_MAD, 0, 6.8)
        strawring(a, 5, 40, -76)
        pestle(a, (6, 21), (31, 21), 3.7)
        bug_leg(a, [(27, 34), (26, 28), (21, 21)], False, 1.5)
        bug_leg(a, [(21, 34), (20, 28), (17, 21)], False, 1.5)
    elif f == 3:
        # 튕겨 올라 온 체중으로 내리찧는다
        bug_leg(a, [(34, 17), (40, 21), (45, 19)], True, 1.3)
        wingcase(a, (28, 17), (45, 6), 7, 1)
        a.limb([(36, 20.4), (34.6, 14), (30, 8)], [1.6] * 3, SASH, sep=INK, full=True)
        shield(a, 26.4, 18.6, 58, 6.8, 4.6)
        bug_leg(a, [(33, 20), (36, 26), (42, 28)], False, 1.3)
        feeler(a, [(23, 11), (27, 6), (25, 2)])
        feeler(a, [(18, 11), (16, 6), (20, 2.4)])
        click_head(a, 20, 17.6, CLICK_MAD, -8, 6.8)
        strawring(a, 20, 11, -4)
        pestle(a, (6.4, 40), (8.6, 14), 4.2)
        bug_leg(a, [(28, 25), (19, 31), (7.8, 29.4)], False, 1.6)
        bug_leg(a, [(23, 24), (16, 27.4), (8, 25)], False, 1.6)
    else:
        # 떡이 얼굴에 붙어 늘어난다
        bug_leg(a, [(29, 37), (23, 38), (18, 42)], True)
        wingcase(a, (31, 29), (43, 42.4), 7.4, 1)
        a.limb([(29.6, 38), (34.4, 35), (38.4, 29)], [1.7] * 3, SASH, sep=INK, full=True)
        shield(a, 30, 27, 40, 7, 4.8)
        bug_leg(a, [(33, 38), (29, 40.6), (28, 44)])
        feeler(a, [(31, 15), (37, 13), (41, 17)])
        feeler(a, [(28, 14), (28, 8), (34, 6)])
        click_head(a, 27, 20, CLICK_OUCH, 10, 7.2)
        pestle(a, (6.6, 19), (5.8, 40), 3.9, dough=False)
        # 코에서 공이까지 떡이 늘어진다
        a.limb([(7, 17), (14, 23.6), (22, 23)], [3, 1.4, 2.4], DOUGH, sep=INK, full=True)
        a.ell(23, 23, 3.4, 2.8, DOUGH, sep=PAPER[0], full=True)
        bug_leg(a, [(27, 32), (18, 35), (6.6, 31)], False, 1.6)
        bug_leg(a, [(35, 28), (42, 25), (43, 19)], False, 1.6)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(19, 14), (19, 11)], [(12, 14), (10, 11)], [(26, 14), (28, 11)]], WHITE)
    elif f == 3:
        over(a, lambda c: [c.ell(x, y, r, r * 0.7, DOUGH) for x, y, r in ((15.4, 36, 1.7), (17.6, 42, 2), (20.6, 38, 1.3))])
        streak(a, [[(31, 32), (34, 36)], [(37, 32), (40, 36)]], WHITE)
    elif f == 4:
        over(a, lambda c: strawring(c, 16, 7, -24))
        streak(a, [[(38, 7), (40, 5)], [(43, 10), (46, 9)]], WHITE)
    return a


# ================================================================ 노리개
def charm() -> Cv:
    """호랑이 불씨. 범의 귀와 무늬를 한 놋쇠 화로에 불씨 하나가 살아 있다. 24x24"""
    a = Big(24, 24)
    flame(a, [((9.4, 9.4), (8, 7.4), (8.4, 5), 1.8), ((11.6, 9.4), (9.8, 5.2), (13, 0.6), 3.4), ((14, 9.4), (15.2, 7.4), (15, 5), 1.6)])
    for x in (3.6, 19.4):
        a.ell(x, 8, 2.7, 2.7, BRASS[1:], sep=INK, full=True)
        a.ell(x, 8, 1.2, 1.2, [LACQ[1]])
    for x in (6, 17):
        a.limb([(x, 18), (x + (x - 11.5) * 0.24, 21.6)], [1.7, 1.2], BRASS[:3], sep=INK, full=True)
    a.puff(a.shape([(3, 11), (20, 11), (19.8, 16.6), (15.6, 20), (7.4, 20), (3.6, 16.6)], n=6), BRASS[1:], 5, sep=INK, full=True, bias=0.12)
    a.limb([(3, 10.6), (11.5, 11), (20, 10.6)], [1.4, 1.5, 1.4], [BRASS[2], BRASS[3], FIRE[4]], sep=INK, full=True)
    # 범의 이마 글자와 볼 줄무늬
    a.cv.grid(4, 15, ["kk...kkkkk...kk", ".......k.......", "kkk..kkkkk..kkk", ".......k.......", ".....kkkkk....."], {"k": LACQ[0]})
    return a.outline().cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {"firelizard": firelizard, "ashcrane": ashcrane, "charstump": charstump, "charstump+1": cinders, "clickbeetle": clickbeetle}


def main() -> None:
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        check(name, sheet([row], 48, 48), air={3: (0, 3)})
        rows.append(row)
    mobs = sheet(rows, 48, 48)
    save(mobs, "mobs_burntpass.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    assert not off_palette(charm().im), off_palette(charm().im)
    tiger_flametiger.main()
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        king = Image.open(OUT / "boss_flametiger.png").convert("RGBA")
        one = Image.new("RGBA", (max(mobs.width + 32, king.width), mobs.height + king.height), (0, 0, 0, 0))
        one.alpha_composite(mobs, (0, 0))
        one.alpha_composite(charm().im, (mobs.width + 4, 4))
        one.alpha_composite(king, (0, mobs.height))
        for tag, bg in (("field", "#606c3c"), ("cave", "#30281f")):
            preview(one, out / f"burntpass_{tag}.png", 2, bg)
            preview(one, out / f"burntpass_{tag}_1x.png", 1, bg)
            preview(one.crop((0, 0, mobs.width + 32, mobs.height)), out / f"mobs_{tag}.png", 4, bg)


if __name__ == "__main__":
    main()
