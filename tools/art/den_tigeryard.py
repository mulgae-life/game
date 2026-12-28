"""산군의 뜰의 몹 넷(굴각, 이올, 육혼, 곶감)과 왕 산군, 왕의 노리개.

실행: python3 tools/art/den_tigeryard.py [--preview 폴더]
결과: public/assets/mobs_tigeryard.png/json(48x48, 다섯 칸씩 네 줄),
      public/assets/boss_sangun.png/json(176x160. 첫 줄은 앉은 모습 여섯 칸, 둘째 줄은 엎드린 모습 세 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 바닥 외곽선은 칸 높이 - 3.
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
from den_testroom import arc, blob, dash, part, slab, star
from mob_kit import WHITE, Pt, Ramp, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
DIRT, PAPER, IV, BRASS, RED, LACQ = P["dirt"], P["paper"], P["ivory"], P["brass"], P["red"], P["lacquer"]
ROSE, NIGHT, TEAL, FIRE, BLUE, STEEL = P["rose"], P["night"], P["teal"], P["fire"], P["blue"], P["steel"]
FOX, LEAF, PUR, HAIR, SKIN, FF = P["fox"], P["leaf"], P["purple"], P["hair"], P["skin"], P["foxfire"]
GLOW = P["glow"][0]

FOOT = 45
KW, KH = 176, 160
KFOOT = 157

# 넋의 몸. 푸른 달빛이 밴 잿빛
SOUL = [STEEL[1], NIGHT[4], STEEL[3], STEEL[4]]
SOUL_FAR = [NIGHT[3], STEEL[1], NIGHT[4]]
IRON = [HAIR[0], STEEL[0], STEEL[1], STEEL[2]]
STEELY = [STEEL[1], STEEL[2], STEEL[3], WHITE]


# ================================================================ 함께 쓰는 붓
def over(a: Big, draw: Callable[[Big], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def fade(a: Big, rows: Sequence[int], x0: int = 0, x1: int = 48) -> None:
    """연기처럼 흩어지는 아랫도리. 외곽선까지 한 줄씩 비워야 창살이 아니라 옅어진 것으로 보인다"""
    for y in rows:
        for x in range(x0, x1):
            a.cv.px(x, y, None)


def band(a: Big, pts: Sequence[Pt], w: float = 2) -> None:
    """목에 맨 호랑이 줄무늬 띠"""
    m = a.limb(pts, [w] * len(pts), [FOX[1], FOX[2], FOX[3]], sep=INK, full=True, bias=0.1)
    s = spline([a.at(*p) for p in pts], 16)
    acc = 0.0
    for p, q in zip(s, s[1:]):
        acc += math.hypot(*(q - p))
        if acc >= 3.6:
            acc = 0
            t = np.hypot(a.xx - q[0], (a.yy - q[1]) * 0.3) < 0.8
            paint(a, t & m, INK)


# ================================================================ 굴각
SNOUT = [ROSE[0], ROSE[1], ROSE[2], GLOW]
PIG = {"k": INK, "w": WHITE, "n": NIGHT[3], "s": STEEL[4]}
PIG_EYE = {
    # 눈길이 솥 바닥에 꽂혀 있다
    "look": ["kkk...kkkk.", "kwwk..kwwwk", "kkwk..kkkwk", "kkwk..kkkwk", ".kk....kkk."],
    "shut": ["...........", "...........", "k..k..k...k", "kkkk..kkkkk", ".kk....kkk."],
    "mad": ["kk.......kk", "kkkk..kkkkk", "kkwk..kkkwk", "kkwk..kkkwk", ".kk....kkk."],
    # 솥전 그늘에 묻히지 않게 밝은 바탕을 함께 찍는다
    "ouch": ["kkkssssskkk", ".skkkskkks.", "..sskskss..", ".skkkskkks.", "kkkssssskkk"],
}


def pot(a: Big, x: float, y: float, rot: float = 0, k: float = 1, open_: bool = True) -> None:
    """무쇠솥. (x, y)는 솥전의 가운데. 아가리는 위로 열렸다. open_이 아니면 바닥 쪽에서 본 모습"""
    keep = a.ang, a.piv, a.off
    q = a.at(x, y)
    a.pose(math.degrees(keep[0]) + rot, (0, 0), q)
    m = slab(a, [(-11 * k, -7 * k), (-13.4 * k, -1 * k), (-12 * k, 5 * k), (-7 * k, 9.6 * k), (0, 11 * k), (7 * k, 9.6 * k), (12 * k, 5 * k), (13.4 * k, -1 * k), (11 * k, -7 * k)], IRON, 7 * k, True, 0.12)
    # 무쇠에 걸린 달빛
    a.limb([(-9.4 * k, 2.6 * k), (-7.4 * k, 6.4 * k)], [1, 0.8], [STEEL[3]], clip=m)
    part(a, [(-15 * k, -0.6 * k), (0, 1.6 * k), (15 * k, -0.6 * k)], [1.7, 1.9, 1.7], IRON, 0.2)
    a.line([(-14 * k, -1.4 * k), (-4 * k, 0.4 * k)], STEEL[3])
    if open_:
        rim_ = a.ell(0, -7 * k, 11.8 * k, 4.4 * k, [STEEL[1], STEEL[2], STEEL[3]], sep=INK, full=True, bias=0.1)
        a.ell(0, -6.8 * k, 10 * k, 3.1 * k, [INK], clip=rim_)
        a.px([(-6 * k, -6 * k), (5 * k, -6.6 * k), (7 * k, -7 * k), (2 * k, -5 * k)], IV[3])
    else:
        # 엎어 놓은 솥의 아가리 테
        a.line([(-10.4 * k, -6.4 * k), (10.4 * k, -6.4 * k)], STEEL[2], m)
    a.ang, a.piv, a.off = keep


def trotter(a: Big, x: float, y: float, deg: float) -> None:
    """두 갈래 굽"""
    q = polar((x, y), deg, 1.6)
    blob(a, x, y, 3.2, 3, SOUL, bias=0.12)
    part(a, [q, polar(q, deg, 1.8)], [2.6, 2], [HAIR[1], HAIR[2], HAIR[3]], 0.1)
    a.line([polar(q, deg, 0.4), polar(q, deg, 3.6)], INK)


def spoon(a: Big, p: Pt, deg: float, ln: float = 14) -> None:
    """놋숟가락. p는 자루 끝, deg 쪽이 입"""
    q = polar(p, deg, ln)
    part(a, [p, q], [0.8, 0.8], [BRASS[1], BRASS[2]], 0.2)
    blob(a, *polar(q, deg, 2.4), 3.6, 2.6, BRASS[1:], rot=-deg, bias=0.15)


def pig_head(a: Big, x: float, y: float, rot: float, eyes: str, mouth: str = "", lick: Sequence[Pt] = (), stuck: bool = True) -> None:
    """lick은 혀가 지나는 자리"""
    keep = a.ang, a.piv, a.off
    q = a.at(x, y)
    tilt = math.degrees(keep[0]) + rot
    a.pose(tilt, (0, 0), q)
    part(a, [(-5, -7), (-10, -10), (-12.6, -4)], [2.8, 3, 1.3], SOUL_FAR, 0.05)
    blob(a, 0, 0, 11.4, 9.4, SOUL, bias=0.12)
    m = part(a, [(5, -7), (11, -8), (14.4, 0)], [3.2, 3.8, 1.5], SOUL, 0.05)
    a.limb([(8, -5.4), (11, -5), (12.6, -1.4)], [1, 1.6, 0.6], [ROSE[1]], clip=m)
    if stuck:
        # 귀에 붓처럼 꽂았다
        spoon(a, (1, -6), 20 - rot, 9)
    if mouth == "yell":
        j = slab(a, [(-11, 4), (-1, 5), (-2, 12), (-7, 13.6), (-11, 11)], SOUL, 3, bias=0.05)
        c = a.shape([(-10, 5), (-2, 6), (-3.4, 10.4), (-7, 12), (-9.6, 10)], False) & j
        paint(a, c, RED[0])
        a.ell(-6, 10.4, 2.8, 1.7, [ROSE[1], ROSE[2]], clip=c)
    if lick:
        a.pose()
        part(a, lick, [2.3] * (len(lick) - 1) + [2.6], [ROSE[0], ROSE[1], ROSE[2]], 0.12)
        s = spline(lick, 10)
        a.line([tuple(s[2]), tuple(s[len(s) // 2])], ROSE[0])
        a.pose(tilt, (0, 0), q)
    blob(a, -9, 2.4, 5, 4.6, SNOUT, bias=0.06)
    a.stamp(-10.6, 1.6, [(0, 0), (0, 1), (3, 0), (3, 1)], INK)
    a.stamp(-1.4, 4, [(0, 0), (1, 0), (2, 0), (1, 1)], ROSE[2])
    if mouth == "pout":
        a.line([(-6, 8), (-4, 7), (-2, 8)], INK)
    ex = a.at(-3.4, -4.4)
    a.pose()
    if eyes != "hid":
        face(a, ex[0], ex[1], PIG_EYE[eyes], PIG)
    a.ang, a.piv, a.off = keep


def pig_body(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    m = part(a, pts, rr, SOUL, 0.02)
    # 볼록한 배. 솥을 다 비웠는데 아직 고프다
    a.limb([(pts[0][0] - rr[0] * 0.5, pts[0][1] + 2), (pts[1][0] - rr[1] * 0.4, pts[1][1])], [rr[0] * 0.6, rr[1] * 0.5], [STEEL[3], STEEL[4], WHITE], clip=m, bias=0.05)


def gulgak(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        pig_body(a, [(33, 26 + b), (35, 32 + b * 0.5), (36, 38), (39.6, 42), (43.4, 41.6 - b), (45, 37 - b * 2)], [11.8, 9, 4.2, 2.8, 2, 0.8])
        pot(a, 17, 33.6 + b * 0.4, 0, 0.96)
        # 먼 앞발은 솥전을 넘겨 잡는다
        trotter(a, 5.6, 29.4 + b * 0.4, 265)
        part(a, [(40, 25 + b), (42, 32 + b), (34, 37 + b)], [4, 4, 3.4], SOUL, 0.05)
        trotter(a, 30, 37 + b, 170)
        band(a, [(22, 26 + b), (31, 28.4 + b), (40, 23 + b)], 2.1)
        pig_head(a, 27 - b, 17.4 + b * 1.6, b * -5, "shut" if b else "look", "", [(18, 23.6 + b * 1.6), (14 - b * 2, 25.6 + b * 1.6), (12 + b * 8, 28.2 + b)])
    elif f == 2:
        # 솥을 머리 위로 치켜든다
        pig_body(a, [(27, 28), (28, 32), (30, 38), (35, 42), (41, 41.4), (44, 36)], [11.4, 8.4, 4.4, 2.8, 2, 0.8])
        part(a, [(16, 29), (8, 24), (7.6, 15)], [3.6, 3.4, 3], SOUL_FAR, 0.05)
        band(a, [(16, 31.4), (25, 34), (35, 30)], 2.1)
        pig_head(a, 22, 24, 0, "hid", "yell", stuck=False)
        pot(a, 22, 10.2, -5, 0.85)
        # 솥에 가려지지 않게 눈을 내려 찍는다
        face(a, 23, 23, PIG_EYE["mad"], PIG)
        trotter(a, 7.4, 12.6, 80)
        part(a, [(35, 31), (40.4, 24), (38, 15)], [4, 3.6, 3], SOUL, 0.05)
        trotter(a, 37, 12, 95)
    elif f == 3:
        # 솥을 휘둘러 앞을 친다
        pig_body(a, [(33, 25), (36, 31), (37, 38), (40, 42), (44, 40), (45, 36)], [11, 8.4, 4.2, 2.8, 1.8, 0.8])
        band(a, [(23, 23), (32, 24.6), (40, 18)], 2.1)
        # 둥근 바닥이 앞으로 가게 휘두른다
        part(a, [(28, 22), (23, 24), (19, 22)], [3.4, 3.2, 3], SOUL_FAR, 0)
        pot(a, 14.6, 31, 74, 0.98)
        pig_head(a, 30, 14, -10, "mad", "yell")
        part(a, [(40, 26), (35, 34), (26, 37)], [4.2, 3.8, 3.2], SOUL, 0.05)
        trotter(a, 22.6, 37.6, 170)
    else:
        # 솥을 뒤집어썼다
        pig_body(a, [(27, 28), (28, 32), (30, 38), (35, 42), (41, 41.4), (43, 36)], [11.4, 8.4, 4.4, 2.8, 2, 0.8])
        part(a, [(16, 31), (8, 29), (6.6, 21)], [3.6, 3.4, 3], SOUL_FAR, 0.05)
        band(a, [(16, 33), (25, 35.4), (35, 31)], 2.1)
        pig_head(a, 23, 26, 0, "hid", "yell", stuck=False)
        pot(a, 24, 11.4, 176, 0.88, False)
        face(a, 23.6, 23, PIG_EYE["ouch"], PIG)
        trotter(a, 7, 18.4, 80)
        part(a, [(36, 32), (43, 28), (41.6, 19)], [4, 3.6, 3], SOUL, 0.05)
        trotter(a, 41, 16.4, 100)
    plug(a, 3)
    a = finish(a, FOOT)
    fade(a, (39, 41, 43), 32 if f in (0, 1, 3) else 20)
    if f == 1:
        dash(a, [[(4, 19), (6, 16)], [(9, 16), (9, 13)]])
    elif f == 2:
        dash(a, [[(2, 7), (4, 10)], [(43, 4), (41, 7)], [(45, 11), (42, 12)]])
    elif f == 3:
        dash(a, [arc(22, 22, 20, 18, 118, 170), arc(23, 24, 17, 15, 130, 165)])
        dash(a, [[(1, 40), (4, 42)], [(3, 45), (6, 44)]], BRASS[3])
    elif f == 4:
        over(a, lambda c: spoon(c, (4, 12), 60, 7))
        star(a, 41, 5)
        star(a, 45, 11, WHITE, 1)
    return a


# ================================================================ 이올
APE = [NIGHT[3], NIGHT[4], STEEL[3], STEEL[4]]
APE_FAR = [NIGHT[2], NIGHT[3], NIGHT[4]]
APE_HOOD = [NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3]]  # 살빛 얼굴이 도드라지게 머리털만 한 단계 짙다
BARK = [DIRT[0], LACQ[2], DIRT[2], DIRT[3]]
MUG = [ROSE[1], ROSE[2], SKIN[3], GLOW]
MUG_C = {"k": INK, "w": WHITE, "r": ROSE[0], "e": RED[0], "t": ROSE[1]}
APE_FACE = {
    "far": [".kkk.kkk.", "wkk.kkw..", "wkk.kkw..", ".........", "..kk.....", ".........", "k....k...", ".kkkk...."],
    "shut": [".........", ".........", "kkk.kkk..", ".........", "..kk.....", ".........", "k....k...", ".kkkk...."],
    "wink": ["kk....kk.", ".kkk.kkk.", ".wkk.....", ".wkk.kkk.", "..kk.....", ".........", "kwwwwk...", ".kkkk...."],
    "mad": ["kk....kk.", "wkkk.kkkw", "wkk..kkw.", ".........", "..kk.....", "kkkkkk...", "keeeek...", ".kkkk...."],
    "ouch": ["kk.....kk", ".kk...kk.", "kk.....kk", ".........", "..kkkk...", ".keeeek..", ".kettek..", "..kkkk..."],
}


def twig(a: Big, x: float, y: float, rot: float = 0, snapped: bool = False) -> None:
    """이올이 매달린 솔가지. 뿌리도 줄기도 없이 허공에 떠 있다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    part(a, [(x - 9, y + 0.6), (x, y), (x + (3 if snapped else 8), y - 0.6)], [1.4, 1.6, 1.3], BARK, 0.1)
    for dx, rays in ((-8, (165, 195, 225, 255)), (6, (15, -15, -45, -75)))[: 1 if snapped else 2]:
        tips = [polar((x + dx, y), t, 6.4) for t in rays]
        m = np.zeros((a.h, a.w), bool)
        for q in tips:
            m |= a.wedge([(x + dx, y), q], 1.5, 0.7)
        a._sep(m, INK, True)
        paint(a, m, LEAF[1])
        for q in tips:
            a.line([(x + dx, y), q], LEAF[4] if dx < 0 else LEAF[3], m)
    a.ang, a.piv, a.off = keep


def ape_hand(a: Big, x: float, y: float) -> None:
    blob(a, x, y, 2.5, 2.3, MUG, bias=0.05)
    a.stamp(x, y, [(0, 0), (0, 1)], ROSE[0])


def ape_head(a: Big, x: float, y: float, rot: float, look: str) -> None:
    keep = a.ang, a.piv, a.off
    q = a.at(x, y)
    a.pose(math.degrees(keep[0]) + rot, (0, 0), q)
    for ex in (-8.6, 9.4):
        blob(a, ex, 0.4, 3.7, 3.9, APE[1:], bias=0.05)
        a.ell(ex, 0.6, 2.2, 2.5, [ROSE[1], ROSE[2]], bias=0.2)
    # 정수리에 뻗친 털 세 가닥
    for t in (118, 92, 66):
        part(a, [polar((1, 0), t, 6), polar((1, 0), t, 9.6)], [1.2, 0.5], APE_HOOD, 0.1)
    m = blob(a, 0.4, -0.2, 8, 7.4, APE_HOOD, bias=0.1)
    # 원숭이 얼굴은 이마에서 두 쪽으로 갈라지고 주둥이가 앞으로 불거진다
    a.ell(-3.4, -1, 3.2, 3.7, MUG, clip=m, bias=0.2)
    a.ell(2.2, -1, 3.2, 3.7, MUG, clip=m, bias=0.15)
    a.ell(-2.8, 3.7, 6.6, 4.1, MUG, bias=0.2)
    c = a.at(-2, 1)
    a.pose()
    face(a, c[0], c[1], APE_FACE[look], MUG_C)
    a.ang, a.piv, a.off = keep


def trap(a: Big, x: float, y: float, deg: float = 270, gape: float = 1, k: float = 1) -> None:
    """톱니 달린 덫. (x, y)는 두 턱이 물린 돌쩌귀, deg는 벌어진 쪽. gape 0이면 철컥 닫혔다"""
    o = (x, y)
    wide = 12 + 34 * gape
    if gape > 0.3:
        # 벌린 속을 어둡게 채워야 흰 이가 도드라진다
        a.poly([o, *(polar(o, deg + s * u, r * k) for s, u, r in ((1, wide + 26, 5), (1, wide * 0.9, 10), (-1, wide * 0.9, 10), (-1, wide + 26, 5)))], INK)
    for s in (1, -1):
        jaw = [o, polar(o, deg + s * (wide + 26), 5.4 * k), polar(o, deg + s * (wide + 6), 9.6 * k), polar(o, deg + s * wide * 0.72, 12 * k)]
        # 이를 먼저 그려 턱의 쇠테에 박히게 한다. 두 턱의 이가 엇갈려야 맞물린다
        for r in ((6.4, 10) if s > 0 else (4.6, 8.4)):
            b, t = polar(o, deg + s * (wide + 8), r * k), polar(o, deg + s * (wide + 8), r * k)
            t = (t[0] - (b[0] - polar(o, deg, r * k)[0]) * 0.8, t[1] - (b[1] - polar(o, deg, r * k)[1]) * 0.8)
            a.limb([b, t], [1.5, 0.4], [STEEL[4], WHITE])
        part(a, jaw, [1.2, 1.4, 1.4, 1], STEELY[:3], 0.15)
    blob(a, x, y, 2, 2, [RED[1], RED[2], RED[3]], bias=0.15)


CORD = [PAPER[1], PAPER[3]]


def cord(a: Big, pts: Sequence[Pt], w: float = 0.9, ramp: Ramp = CORD) -> None:
    a.limb(pts, [w] * len(pts), ramp, sep=INK, full=True, bias=0.2)


def ape_body(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    m = part(a, pts, rr, APE, 0.02)
    a.limb([(p[0] - r * 0.4, p[1]) for p, r in zip(pts[:2], rr[:2])], [r * 0.55 for r in rr[:2]], [STEEL[3], STEEL[4], WHITE], clip=m, bias=0.05)


def iol(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 솔가지를 축으로 살랑살랑 흔들린다
        a.pose(b * 5, (33, 3))
        cord(a, [(30, 27), (38, 30), (43, 25), (41, 18), (37, 20)], 1.3, APE[1:])
        twig(a, 34, 3.4, b * -5)
        ape_body(a, [(26, 23), (27, 27), (28, 31.4), (31, 35), (36, 34.6), (38, 31)], [5.4, 4.4, 2.8, 2, 1.4, 0.6])
        # 풀어 온 덫과 끈
        trap(a, 21, 29.4, 206 + b * 12, 0.6, 0.86)
        cord(a, [(31, 28), (35, 31), (32, 33.4), (30, 29)], 0.8)
        cord(a, [(20, 26.4), (26, 29), (32, 26.8)], 1.1, [RED[1], RED[2], RED[3]])
        band(a, [(21, 21.4), (26, 23), (31, 20.4)], 1.6)
        part(a, [(30, 21), (36, 15), (34, 6)], [2.4, 2.1, 1.9], APE, 0.05)
        ape_head(a, 23, 14, -4, "shut" if b else "far")
        ape_hand(a, 34, 4)
        # 이마에 손을 대고 멀리 본다
        part(a, [(20, 23), (9, 21.6), (10.6, 12)], [2.2, 2, 1.8], APE, 0.05)
        part(a, [(11, 10), (16, 8.4), (19, 9)], [1.8, 1.6, 1.2], MUG, 0.1)
        a.pose()
    elif f == 2:
        # 꼬리로 매달려 두 손으로 매듭을 쥐고 당긴다
        cord(a, [(31, 28), (39, 27), (42, 18), (40, 8), (36, 3.6), (33, 6.4)], 1.5, APE[1:])
        twig(a, 35, 3.6)
        ape_body(a, [(27, 24), (28, 28), (29, 32), (32, 35.4), (37, 35), (39, 31)], [5.4, 4.6, 2.8, 2, 1.4, 0.6])
        band(a, [(22, 22.4), (27, 24), (32, 21.4)], 1.6)
        trap(a, 33, 26, 290, 0.45, 0.72)
        ape_head(a, 23, 15, -6, "wink")
        cord(a, [(4, 27), (11, 25.4), (18, 27)], 1.1, [RED[1], RED[2], RED[3]])
        part(a, [(22, 24), (13, 22), (6, 26)], [2.2, 2, 1.8], APE_FAR, 0.05)
        blob(a, 11.4, 26, 2.4, 2, [RED[1], RED[2], RED[3]], bias=0.1)
        cord(a, [(12, 28), (10, 32), (13, 35)], 0.8, [RED[1], RED[2], RED[3]])
        ape_hand(a, 5, 27)
        part(a, [(30, 24), (27, 30), (20, 28)], [2.4, 2.1, 1.9], APE, 0.05)
        ape_hand(a, 18, 27.6)
    elif f == 3:
        # 몸을 크게 휘둘러 덫을 던진다
        cord(a, [(33, 24), (41, 22), (44, 14), (41, 6), (37, 4)], 1.5, APE[1:])
        twig(a, 36, 4.6)
        ape_body(a, [(27, 22), (32, 26), (36, 30), (41, 33), (45, 31)], [5.4, 4.6, 3.2, 2, 0.8])
        band(a, [(22, 22.4), (27, 21), (30, 17)], 1.6)
        part(a, [(30, 20), (35, 14), (33, 8)], [2.4, 2.1, 1.9], APE, 0.05)
        ape_hand(a, 33, 7)
        ape_head(a, 22, 14, -10, "mad")
        cord(a, [(17, 27), (14, 31), (9, 31)], 0.9, [RED[1], RED[2], RED[3]])
        part(a, [(25, 24), (20, 28), (17, 26)], [2.4, 2.1, 1.9], APE, 0.05)
        ape_hand(a, 16.6, 27)
        trap(a, 13, 30, 172, 0.6, 1.0)
    else:
        # 제 끈에 감기고 제 덫에 꼬리를 물렸다
        ape_body(a, [(24, 23), (25, 28), (26, 32), (29, 35.2), (34, 35), (36, 31.6)], [5.4, 4.8, 2.8, 2, 1.4, 0.6])
        twig(a, 40, 5, 38, True)
        cord(a, [(29, 29), (37, 30), (41, 24), (40, 18)], 1.5, APE[1:])
        part(a, [(20, 23), (13, 25), (17, 28)], [2.3, 2.1, 1.9], APE_FAR, 0.05)
        part(a, [(29, 23), (34, 26), (29, 28.4)], [2.4, 2.2, 1.9], APE, 0.05)
        for y in (24.4, 28):
            cord(a, [(15.4, y - 1), (24, y + 1.6), (33.4, y - 1.6)], 1.0, [RED[1], RED[2], RED[3]])
        cord(a, [(16, 27), (10, 29), (8, 24), (4, 25)], 0.9, [RED[1], RED[2], RED[3]])
        ape_head(a, 23, 13.6, 8, "ouch")
        trap(a, 41, 12.6, 262, 0.15, 0.9)
    plug(a, 3)
    a = finish(a, 37)
    # 몸을 뻗은 공격 칸은 아랫도리가 얇아 맨 밑줄이 점으로 남으므로 함께 비운다
    fade(a, (31, 33, 35, 36, 37) if f == 3 else (31, 33, 35), 34 if f == 3 else 24)
    if f == 1:
        dash(a, [[(7, 15), (4, 14)], [(8, 11), (5, 8)]])
    elif f == 2:
        dash(a, [[(2, 20), (4, 22)], [(1, 32), (3, 31)]])
    elif f == 3:
        dash(a, [[(2, 21), (4, 24)], [(1, 27), (3, 28)], [(8, 20), (8, 23)]], BRASS[3])
    elif f == 4:
        star(a, 9, 9)
        star(a, 45, 26)
    return a


# ================================================================ 육혼
MYNA = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3]]
BEAK = [FIRE[1], FIRE[2], FIRE[3]]
WATTLE = [BRASS[1], BRASS[2], BRASS[3]]
MYNA_C = {"k": INK, "w": WHITE, "y": BRASS[3], "n": NIGHT[4], "g": STEEL[3]}
MYNA_EYE = {
    "look": [".www.", "wwkkw", "wwkkw", "wwwww", ".www."],
    "shut": [".....", "ggggg", "kkkkk", ".nnn.", "....."],
    "big": ["..www..", ".wwwww.", "wwkkwww", "wwkkwww", "wwkkwww", ".wwwww.", "..www.."],
    "mad": ["nn...", "wnnn.", "wkkwn", "wkkww", ".www."],
    "ouch": ["w...w", ".w.w.", "..w..", ".w.w.", "w...w"],
}


def plaque(a: Big, x: float, y: float, rot: float = 0, k: int = 0) -> None:
    """나무 이름표. (x, y)는 구멍. 이름 자리에는 물결줄만 있다"""
    keep = a.ang, a.piv, a.off
    q = a.at(x, y)
    a.pose(rot, (0, 0), (round(q[0]), round(q[1])))
    m = a.shape([(-2, -1), (2, -1), (2, 6), (-2, 6)], False)
    a._sep(m, INK, True)
    paint(a, m, (PAPER[3], DIRT[5], PAPER[2])[k % 3])
    a.line([(2, 0), (2, 6), (-1, 6)], DIRT[4], m)
    a.px([(0, 0)], RED[2])
    a.px([(-1, 2), (0, 3), (1, 2), (-1, 5), (0, 4)], DIRT[1])
    a.ang, a.piv, a.off = keep


def myna_head(a: Big, x: float, y: float, rot: float, eye: str, gape: float = 0) -> None:
    keep = a.ang, a.piv, a.off
    q = a.at(x, y)
    a.pose(math.degrees(keep[0]) + rot, (0, 0), q)
    for t, n in ((118, 10), (96, 10.4), (74, 9.2)):
        part(a, [polar((0, 0), t, 6), polar((-1.4, 0), t, n)], [1.8, 0.6], MYNA, 0.1)
    if gape:
        a.poly([(-5, 0), (-15, -3 - gape), (-15, 3 + gape), (-5, 5)], RED[0])
        part(a, [(-5, 4), (-9, 5 + gape * 0.6), (-14.4, 5 + gape)], [2.4, 2, 0.7], BEAK[:2], 0.05)
        a.limb([(-5, 3), (-11, 3 + gape * 0.4)], [1.3, 1], [ROSE[1], ROSE[2]])
        part(a, [(-5, 0), (-10, -1 - gape * 0.7), (-15.6, -1.4 - gape)], [2.8, 2.4, 0.7], BEAK, 0.1)
    m = blob(a, 0, 0, 8, 7.4, MYNA, bias=0.06)
    a.ell(-2.4, -4, 3.6, 1.8, [PUR[1], NIGHT[4]], clip=m, bias=0.1)
    if not gape:
        part(a, [(-5.6, 0.6), (-10, 1), (-14.4, 3)], [3.2, 2.5, 0.8], BEAK, 0.1)
        a.line([(-13, 3), (-9, 2.4), (-6, 2.4)], FIRE[0])
    # 눈 뒤에서 목덜미로 늘어진 노란 볏띠
    part(a, [(2.4, 2), (6.4, 0.6), (8.4, 3.4), (7.4, 6.6)], [1.5, 1.8, 2, 1.2], WATTLE, 0.15)
    c = a.at(-2, -0.6)
    a.pose()
    face(a, c[0], c[1], MYNA_EYE[eye], MYNA_C)
    a.ang, a.piv, a.off = keep


def myna_wing(a: Big, sh: Pt, el: Pt, tip: Pt, spread: float, far: bool = False) -> None:
    """깃 셋을 손가락처럼 쓰는 날개. 가까운 날개는 몸에 묻히지 않게 한 단계 밝다"""
    c = MYNA[:3] if far else [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
    base = math.degrees(math.atan2(-(tip[1] - el[1]), tip[0] - el[0]))
    ln = math.hypot(tip[0] - el[0], tip[1] - el[1])
    for t, k in ((-spread, 0.86), (spread, 0.86), (0, 1.08)):
        q = polar(el, base + t, ln * k)
        part(a, [el, polar(el, base + t * 0.8, ln * k * 0.6), q], [2, 2.1, 0.8], c, 0.05)
        a.line([polar(el, base + t, ln * k * 0.5), polar(el, base + t, ln * k * 0.86)], NIGHT[4])
    part(a, [sh, el], [3.2, 2.6], c, 0.08)


def myna_body(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """까만 몸이 꽁지로 갈수록 푸른 연기가 된다"""
    a.limb(pts, rr, MYNA, sep=INK, full=True, bias=0.04, tip=(SOUL, 0.5))


def moonrim(a: Big) -> None:
    """까만 몸이 굴 바탕에 묻히지 않게 위와 왼쪽 가장자리에 달빛을 두른다. 외곽선을 두른 뒤에 부른다"""
    px = np.array(a.cv.im)
    dark = np.zeros((a.h, a.w), bool)
    for c in MYNA:
        dark |= (px == rgba(c)).all(-1)
    gone = np.pad(px[:, :, 3] == 0, 2, constant_values=True)
    paint(a, dark & (gone[:-4, 2:-2] | gone[2:-2, :-4]), NIGHT[4])


def yukhon(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        myna_wing(a, (32, 20 + b), (37, 17 + b * 3), (45, 9 + b * 8), 20, True)
        plaque(a, 42, 16 + b * 5, -10, 1)
        myna_body(a, [(26, 23 + b), (31, 28 + b), (36, 33), (41, 35 - b), (44, 32 - b)], [8, 6.6, 3, 1.6, 0.7])
        for i, (x, y) in enumerate(((27, 28.4), (33, 26.4))):
            plaque(a, x, y + b, (4, -12)[i] + b * 8, i * 2)
        band(a, [(17, 22 + b), (24, 24 + b), (31, 20 + b)], 1.8)
        myna_head(a, 20, 15 + b, b * 3, "shut" if b else "look", b * 1.4)
        plaque(a, 15, 30 + b, 10 - b * 14, 1)
        myna_wing(a, (20, 27 + b), (13, 28 + b), (6, 20.6 + b), 22)
    elif f == 2:
        # 이름표 하나를 골라 눈앞에 바싹 댄다
        myna_wing(a, (33, 22), (39, 23), (45, 29), 20, True)
        myna_body(a, [(27, 24), (31, 29), (36, 33.4), (41, 35.4), (44, 33)], [8.2, 6.6, 3, 1.6, 0.7])
        for i, (x, y) in enumerate(((28, 30), (34, 27))):
            plaque(a, x, y, (0, -14)[i], i)
        band(a, [(19, 23), (26, 25), (32, 21)], 1.8)
        myna_head(a, 21, 16, -8, "big")
        myna_wing(a, (21, 28), (14, 32), (6, 27), 20)
        over(a, lambda c: plaque(c, 4, 20, 8, 0))
    elif f == 3:
        # 온몸으로 부른다
        a.pose(0, (0, 0), (3, 0))
        myna_wing(a, (33, 20), (37, 14), (40, 4), 24, True)
        plaque(a, 39, 15, -30, 1)
        myna_body(a, [(27, 23), (32, 27), (36, 31), (40, 33), (42.6, 30)], [8, 6.4, 3.2, 1.6, 0.7])
        for i, (x, y) in enumerate(((28, 28), (34, 25))):
            plaque(a, x, y, (-30, -44)[i], i * 2)
        band(a, [(19, 23), (26, 23), (31, 17)], 1.8)
        myna_head(a, 21, 15, 4, "mad", 4)
        myna_wing(a, (22, 27), (15, 31), (8, 34), 24)
    else:
        myna_wing(a, (32, 20), (38, 15), (44, 7), 26, True)
        myna_body(a, [(26, 23), (31, 28), (36, 33), (41, 34.4), (44, 31)], [8, 6.6, 3, 1.6, 0.7])
        band(a, [(17, 22), (24, 24), (31, 20)], 1.8)
        myna_head(a, 21, 15, 14, "ouch", 2.6)
        myna_wing(a, (20, 25), (12, 25), (5, 18), 26)
    plug(a, 3)
    a = finish(a, 37)
    moonrim(a)
    fade(a, (31, 33, 35, 36, 37) if f == 3 else (31, 33, 35), 32)
    if f == 1:
        dash(a, [[(2, 14), (4, 16)], [(1, 19), (3, 19)]])
    elif f == 2:
        dash(a, [[(10, 11), (11, 13)], [(6, 12), (6, 14)]])
    elif f == 3:
        for i, r in enumerate((13, 16, 19)):
            dash(a, [arc(20, 16, r, r - 2, 150 - i * 4, 210 + i * 4)], (WHITE, BRASS[3], STEEL[3])[i])
    elif f == 4:
        def spill(c: Big) -> None:
            for i, (x, y, r) in enumerate(((7, 27, 30), (13, 29, -24), (22, 30, 14), (31, 29, -40), (43, 21, 50))):
                plaque(c, x, y, r, i)
        over(a, spill)
        star(a, 34, 4)
    return a


# ================================================================ 곶감
KAKI = [LACQ[1], LACQ[3], LACQ[4], RED[3], FOX[3]]
FLOUR = [IV[2], IV[3], WHITE]
CALYX = [P["grass"][0], P["grass"][2], P["grass"][4], P["grass"][5]]
KAKI_C = {"k": INK, "w": WHITE, "p": ROSE[2], "r": RED[2], "e": RED[0], "l": IV[2]}
KAKI_FACE = {
    # 눈을 내리깔고 한쪽 입꼬리만 올린다. 눈썹은 꼭지에 가려 얼룩이 되므로 두지 않는다
    "proud": [".............", ".............", ".............", "kkkkk..kkkkkk", ".kkw....kkw..", ".kkw....kkw..", "pp.......k.pp", "pp......k..pp", "....kkkk....."],
    "shut": [".............", ".............", ".............", "k...k..k....k", ".kkk....kkkk.", ".............", "pp.........pp", "pp...kkk...pp", "............."],
    "mad": ["kk.........kk", ".kkkk...kkkk.", "...kk...kk...", "wwkkk..kkkwww", "wwkkk..kkkwww", ".www....wwww.", "....kkkkk....", "pp.keeeeek.pp", "pp.keeeeek.pp", "....kkkkk...."],
    "ouch": ["..kk.....kk..", "kk.........kk", "k..k.....k..k", ".kk.......kk.", ".kk.......kk.", "k..kkkkkkk..k", "...keeeeek...", "pp.keeeeek.pp", "pp.keerrek.pp", "....kkkkk...."],
}


def kaki_body(a: Big, x: float, y: float, rot: float = 0, sq: float = 0) -> None:
    """쪼글쪼글한 몸. (x, y)는 가운데, sq는 눌린 만큼"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    w, h = 13.4 + sq, 10.6 - sq
    m = slab(a, [(x - w * 0.62, y - h * 0.9), (x, y - h), (x + w * 0.66, y - h * 0.9), (x + w, y - h * 0.2), (x + w * 0.95, y + h * 0.5), (x + w * 0.5, y + h * 0.95), (x, y + h), (x - w * 0.56, y + h * 0.95), (x - w * 0.97, y + h * 0.45), (x - w, y - h * 0.25)], KAKI, 9, True, 0.08)
    # 꼭지에서 흘러내린 주름
    for u, v in ((-0.98, 0.5), (0.72, 0.86), (0.94, 0.42), (-0.5, 0.96), (0.36, 0.98)):
        a.tone(a.wedge([(x + u * w * 0.62, y - h * 0.8), (x + u * w * 1.02, y - h * 0.1), (x + u * w * 0.8, y + h * v)], 0.75, 0.5) & m, KAKI, -1)
    # 하얗게 분이 핀 얼굴
    f = a.ell(x - 2.4, y - 0.6, w * 0.72, h * 0.74, FLOUR, clip=m, bias=0.12)
    f |= a.ell(x - 1, y - h * 0.62, w * 0.62, h * 0.4, FLOUR, clip=m, bias=0.2)
    a.px([(x + w * 0.68, y - 4), (x + w * 0.78, y - 1), (x + w * 0.62, y + 5), (x - w * 0.86, y + 4), (x + w * 0.5, y + 7)], IV[3])
    a.ang, a.piv, a.off = keep


def calyx(a: Big, x: float, y: float, rot: float = 0) -> None:
    """갓처럼 얹힌 꼭지. (x, y)는 양태 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    # 네 갈래 꽃받침이 양태가 된다. 옆의 둘은 끝이 말려 올라가고 앞의 둘은 이마를 덮는다
    pts = [(x - 14.6, y - 2.6), (x - 9, y - 1.4), (x - 5, y - 3), (x + 5, y - 3), (x + 9, y - 1.4), (x + 14.6, y - 2.6), (x + 11.6, y + 1.8), (x + 8, y + 2.6), (x + 5, y + 4.6), (x, y + 1.4), (x - 6, y + 4.6), (x - 8, y + 2.6), (x - 11.6, y + 1.8)]
    m = slab(a, pts, CALYX, 4, False, 0.1)
    for q in ([(x - 4, y - 0.6), (x - 12, y - 0.6)], [(x + 4, y - 0.6), (x + 12, y - 0.6)], [(x - 3, y), (x - 6, y + 3)], [(x + 3, y), (x + 5, y + 3)]):
        a.line(q, PAPER[1], m)
    # 짤막한 꼭지에 실을 맸던 자국
    part(a, [(x, y - 2), (x + 0.4, y - 4.6)], [2.6, 2], [DIRT[0], DIRT[1], DIRT[3], DIRT[4]], 0.1)
    a.line([(x - 2, y - 4), (x + 2, y - 4)], PAPER[3])
    a.ang, a.piv, a.off = keep


def kaki_foot(a: Big, x: float, y: float = 42.8, rot: float = 0) -> None:
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    part(a, [(x + 1, y - 4), (x + 0.6, y - 1)], [2, 1.9], KAKI[:4])
    slab(a, [(x + 3, y - 1.6), (x - 1, y - 1.8), (x - 4.6, y), (x - 4.6, y + 2), (x + 3, y + 2)], [HAIR[0], HAIR[1], HAIR[2]], 2, bias=0.1)
    a.ang, a.piv, a.off = keep


def puff(a: Big, x: float, y: float) -> None:
    """분첩"""
    blob(a, x, y, 4.4, 4, [IV[2], IV[3], WHITE], bias=0.2)
    a.line([(x - 3, y + 1), (x + 3, y + 2)], ROSE[2])
    a.px([(x - 1, y - 2), (x + 1, y - 1)], WHITE)


def dust(a: Big, spots: Sequence[tuple[float, float, float]]) -> None:
    for x, y, r in spots:
        blob(a, x, y, r, r * 0.92, [IV[2], IV[3], WHITE, WHITE], bias=0.2)
    for x, y, r in spots:
        a.ell(x, y, r - 0.6, r * 0.92 - 0.6, [IV[2], IV[3], WHITE, WHITE], bias=0.2)


def kaki_arm(a: Big, pts: Sequence[Pt], r: float = 1.9) -> None:
    part(a, pts, [r] * len(pts), KAKI[1:], 0.08)
    blob(a, *pts[-1], r + 0.5, r + 0.4, FLOUR, bias=0.15)


def gotgam(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        cord(a, [(27, 20 + b), (36, 16.6 + b * 2), (43, 22 + b), (41, 30), (45 - b * 4, 37 + b)], 1.0)
        for x in (20, 31):
            kaki_foot(a, x)
        kaki_body(a, 25, 31 + b * 0.8, 0, b * 0.8)
        face(a, 22, 28.6 + b * 2.4, KAKI_FACE["shut" if b else "proud"], KAKI_C)
        # 팔짱. 한 손은 겨드랑이에 끼우고 한 손은 팔뚝에 얹는다
        part(a, [(37, 33 + b), (35, 38 + b), (24, 38.6 + b)], [1.8, 1.9, 1.8], KAKI[1:], 0.08)
        part(a, [(12.6, 33 + b), (15.6, 39 + b), (26, 36.6 + b)], [1.8, 1.9, 1.8], KAKI[1:], 0.08)
        blob(a, 27.6, 35.6 + b, 2.2, 2.4, FLOUR, bias=0.15)
        calyx(a, 25, 21.6 + b * 2, b * -5)
    elif f == 2:
        # 분첩으로 볼을 두드린다
        cord(a, [(28, 18), (36, 15), (42, 22), (39, 30), (43, 38)], 1.0)
        for x in (21, 31):
            kaki_foot(a, x)
        kaki_body(a, 26, 32.4, 4, 1)
        face(a, 23.6, 32, KAKI_FACE["shut"], KAKI_C)
        calyx(a, 27, 22.4, 7)
        kaki_arm(a, [(37, 34), (40, 39), (33, 40)])
        # 손에 든 분통
        slab(a, [(27, 37), (35, 37), (34, 43), (28, 43)], [TEAL[1], TEAL[2], TEAL[3]], 3, bias=0.1)
        a.line([(28, 38), (34, 38)], WHITE)
        kaki_arm(a, [(14, 36), (7, 36), (9, 30)])
        puff(a, 11.4, 28)
    elif f == 3:
        # 온몸을 내밀며 분가루를 퍽 뿌린다
        cord(a, [(32, 13), (40, 12), (44, 20), (42, 27)], 1.0)
        kaki_foot(a, 41, 41.6, -30)
        kaki_foot(a, 28)
        kaki_body(a, 30, 28.4, -10)
        kaki_arm(a, [(41, 29), (45, 24), (43, 19)])
        face(a, 26.6, 28, KAKI_FACE["mad"], KAKI_C)
        calyx(a, 30, 17.4, -12)
        kaki_arm(a, [(20, 33), (15, 33), (13.6, 31)], 2.1)
    else:
        # 씨가 튀어나온다
        kaki_foot(a, 17, 41.8, 24)
        kaki_foot(a, 34, 41.8, -34)
        kaki_body(a, 25, 32, 6, -0.8)
        face(a, 23, 31.4, KAKI_FACE["ouch"], KAKI_C)
        kaki_arm(a, [(12.6, 32), (7, 29), (6, 23)])
        kaki_arm(a, [(37, 33), (42, 31), (43, 25)])
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 1:
        dash(a, [[(8, 21), (9, 19)], [(5, 26), (7, 25)]])
    elif f == 2:
        over(a, lambda c: dust(c, [(4.4, 22, 2.4), (15, 21, 2)]))
        a.cv.dots([(8, 19), (2, 28), (17, 25), (3, 33)], WHITE)
    elif f == 3:
        over(a, lambda c: dust(c, [(9, 25, 4.4), (5, 30, 3.8), (11, 32, 4.6), (6, 37, 3.6), (4, 22, 2.6)]))
        over(a, lambda c: puff(c, 13.4, 28.6))
        a.cv.dots([(2, 17), (7, 17), (12, 18), (2, 41), (9, 42), (14, 40)], WHITE)
        a.cv.dots([(4, 19), (10, 16), (12, 43)], RED[3])
    elif f == 4:
        def seeds(c: Big) -> None:
            for x, y, r in ((4, 12, 40), (12, 7, 100), (13, 16, 160), (42, 18, 60)):
                q = polar((x, y), r, 3)
                part(c, [(x, y), q], [2.1, 0.9], [DIRT[0], DIRT[2], DIRT[4]], 0.1)
            cord(c, [(33, 8), (39, 5), (44, 8)], 1.0)
            calyx(c, 29, 14, 14)
        over(a, seeds)
        star(a, 45, 38)
        star(a, 3, 5, WHITE)
    return a


# ================================================================ 산군
FUR = [STEEL[1], NIGHT[4], STEEL[3], STEEL[4], WHITE]
FUR_FAR = [NIGHT[3], STEEL[1], NIGHT[4], STEEL[3]]
MUZ = [IV[1], IV[2], IV[3], WHITE]
SNOW = [BLUE[4], STEEL[4], WHITE, WHITE]
MARK = NIGHT[1]  # 먹으로 그은 줄무늬
STRAW = [DIRT[2], DIRT[4], PAPER[2], PAPER[3]]
Joint = tuple[float, float, float]


class Quick(Big):
    """큰 칸에서는 붓이 닿는 네모 안만 셈한다"""

    def limb(self, pts, radii, ramp, **kw):  # type: ignore[override]
        q = [self.at(*p) for p in pts]
        r = max(radii) * 1.4 + 6
        x0, x1 = max(0, int(min(p[0] for p in q) - r)), min(self.w, int(max(p[0] for p in q) + r) + 2)
        y0, y1 = max(0, int(min(p[1] for p in q) - r)), min(self.h, int(max(p[1] for p in q) + r) + 2)
        full = np.zeros((self.h, self.w), bool)
        if x1 - x0 < 3 or y1 - y0 < 3:
            return full
        c = Big(x1 - x0, y1 - y0)
        c.cv.im.paste(self.cv.im.crop((x0, y0, x1, y1)), (0, 0))
        clip = kw.pop("clip", None)
        m = Big.limb(c, [(p[0] - x0, p[1] - y0) for p in q], radii, ramp, clip=None if clip is None else clip[y0:y1, x0:x1], **kw)
        self.cv.im.paste(c.cv.im, (x0, y0))
        full[y0:y1, x0:x1] = m
        return full

    def wedge(self, pts, w, end=0.4):  # type: ignore[override]
        n = len(pts) - 1
        return self.trail(pts, [w + (end - w) * i / n for i in range(n + 1)], 0.72)

    def trail(self, pts: Sequence[Pt], rr: Sequence[float], low: float) -> np.ndarray:
        """점마다 굵기가 다른 선이 지나는 자리"""
        s = spline([(*self.at(*p), r) for p, r in zip(pts, rr)], 20)
        m = np.zeros((self.h, self.w), bool)
        for x, y, r in s:
            r = max(r, low)
            x0, x1, y0, y1 = max(0, int(x - r)), int(x + r) + 2, max(0, int(y - r)), int(y + r) + 2
            m[y0:y1, x0:x1] |= np.hypot(self.xx[y0:y1, x0:x1] - x, self.yy[y0:y1, x0:x1] - y) <= r
        return m


@dataclass(frozen=True)
class Leg:
    pts: tuple[Joint, ...]  # 어깨에서 발목까지 (x, y, 굵기)
    paw: Pt
    claw: float | None = None  # 앞발을 편 방향. None이면 땅을 딛는다


@dataclass(frozen=True)
class Pose:
    head: Pt
    torso: tuple[Pt, ...]
    back: tuple[Pt, ...]  # 목덜미에서 엉덩이까지의 등선. 줄무늬가 여기서 흘러내린다
    nf: Leg
    ff: Leg
    haunch: tuple[Joint, ...]
    hind: Leg
    tail: tuple[Joint, ...]
    rope: tuple[Pt, ...]
    bough: tuple[float, float, float]  # 솔가지 뿌리와 기운 각도
    snow: tuple[tuple[float, float, float], ...]
    fh: Leg | None = None
    tilt: float = 0
    yaw: float = 0  # 얼굴이 도는 만큼. 양수면 오른쪽
    pitch: float = 0  # 양수면 위를 본다
    eyes: str = "calm"
    mouth: str = "still"
    swing: float = 0
    lost: bool = False  # 신발 하나가 떨어졌다
    peaks: bool = False
    kite: tuple[float, float] = (0.14, 5)  # 새끼줄에서 연 조각이 달린 자리와 끈 길이. 턱수염에 가리면 옮긴다


def stroke(a: Quick, pts: Sequence[Pt], w: float, m: np.ndarray) -> None:
    """붓으로 그은 줄무늬. 가운데가 굵고 끝이 뾰족하다"""
    n = len(pts)
    rr = [max(0.45, w * math.sin(math.pi * (0.24 + 0.72 * i / (n - 1)))) for i in range(n)]
    paint(a, a.trail(pts, rr, 0.6) & m, MARK)


def king_paw(a: Big, x: float, y: float, far: bool, k: float = 1.24) -> None:
    """눈밭을 딛는 두툼한 발. y는 발바닥"""
    r = FUR_FAR if far else FUR
    k *= 0.92 if far else 1
    fl = a.yy < KFOOT
    a.ell(x + 1.5, y - 5 * k, 9.6 * k, 6.2 * k, r, sep=INK, full=True, clip=fl, bias=0.08)
    for dx in (4.6, -1.8, -8.2):
        a.ell(x + dx * k, y - 2.9 * k, 4 * k, 3.8 * k, r, sep=STEEL[0] if far else STEEL[1], full=True, clip=fl, bias=0.14)
    for dx in (2.6, -3.8, -10.2):
        cx, cy = a.ip(x + dx * k, y - 1.6)
        a.cv.dots([(cx, cy), (cx - 1, cy), (cx - 1, cy + 1), (cx, cy - 1)], HAIR[1])


def claw_paw(a: Big, x: float, y: float, deg: float, k: float = 1.35) -> None:
    """내리치는 앞발"""
    for t in (-50, -17, 17, 50):
        b = polar((x, y), deg + t, 9 * k)
        part(a, [b, polar(b, deg + t * 0.6, 5 * k), polar(b, deg + t * 0.3 - 12, 10 * k)], [2.6 * k, 1.9 * k, 0.6], [IV[1], IV[2], IV[3], WHITE], 0.15)
    for t in (-50, -17, 17, 50):
        blob(a, *polar((x, y), deg + t, 7.8 * k), 4.7 * k, 4.7 * k, FUR, bias=0.1)
    a.ell(x, y, 8.8 * k, 8.4 * k, FUR, bias=0.05)


def king_leg(a: Big, g: Leg, far: bool = False) -> None:
    was = np.array(a.cv.im)
    m = a.limb([p[:2] for p in g.pts], [p[2] for p in g.pts], FUR_FAR if far else FUR, sep=INK, full=True, bias=-0.02, clip=a.yy < KFOOT)
    if g.claw is not None:
        # 들어 올린 앞발의 어깨. 뒤쪽 테를 끊고 등의 줄무늬를 이어야 통나무가 아니라 몸에서 뻗은 다리로 보인다
        x, y, r = g.pts[0]
        turn = np.degrees(np.arctan2(y - a.yy, a.xx - x))
        soft = (np.hypot(a.xx - x, a.yy - y) < r + 2) & ~m & (turn > -60) & (turn < 75) & (was[:, :, 3] > 0)
        px = np.array(a.cv.im)
        px[soft] = was[soft]
        a.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
        for t, ln in ((96, 0.8), (60, 1.0), (24, 1.0), (-12, 0.9)):
            stroke(a, [polar((x, y), t, r * 1.05), polar((x, y), t + 12, r * 0.7), polar((x, y), t + 34, r * (0.7 - 0.34 * ln))], 2.7, m)
    s = spline(g.pts, 20)
    # 팔찌처럼 다리를 감는 줄
    for q, side in ((0.36, 1), (0.5, -1), (0.64, 1), (0.8, -1)):
        i = int(q * (len(s) - 1))
        (x, y, r), (x2, y2, _) = s[i], s[min(len(s) - 1, i + 4)]
        n = math.hypot(x2 - x, y2 - y) or 1
        tx, ty = (x2 - x) / n, (y2 - y) / n
        nx, ny = -ty * side, tx * side
        stroke(a, [(x + nx * (r + 1.5), y + ny * (r + 1.5)), (x + nx * r * 0.4 + tx * 2, y + ny * r * 0.4 + ty * 2), (x - nx * r * 0.3 + tx * 2.4, y - ny * r * 0.3 + ty * 2.4)], 1.7 if far else 2.3, m)
    if g.claw is None:
        king_paw(a, *g.paw, far)
    else:
        claw_paw(a, *g.paw, g.claw)


def king_haunch(a: Big, d: Pose) -> None:
    pts = d.haunch
    m = a.limb([p[:2] for p in pts], [p[2] for p in pts], FUR, sep=INK, full=True, bias=0.0, clip=a.yy < KFOOT)
    x, y, r = pts[0]
    for t, ln in ((100, 0.8), (66, 1.0), (34, 1.0), (2, 0.95), (-30, 0.8)):
        p0 = polar((x, y), t, r * 1.05)
        p1 = polar((x, y), t + 14, r * 0.68)
        p2 = polar((x, y), t + 40, r * (0.68 - 0.36 * ln))
        stroke(a, [p0, p1, p2], 2.9, m)
    kx, ky, kr = pts[-1]
    for u in (0.1, 0.75):
        stroke(a, [(kx - kr * 1.05, ky - kr * 0.4 + u * 9), (kx - kr * 0.4, ky - kr * 0.2 + u * 9), (kx + 2, ky + u * 9 + 1)], 2.1, m)


def king_tail(a: Big, d: Pose) -> None:
    pts = d.tail
    m = a.limb([p[:2] for p in pts], [p[2] for p in pts], FUR, sep=INK, full=True, bias=0.02, clip=a.yy < KFOOT)
    s = spline(pts, 20)
    for q in (0.2, 0.34, 0.48, 0.62, 0.75):
        i = int(q * (len(s) - 1))
        (x, y, r), (x2, y2, _) = s[i], s[min(len(s) - 1, i + 3)]
        n = math.hypot(x2 - x, y2 - y) or 1
        nx, ny = -(y2 - y) / n * (r + 1), (x2 - x) / n * (r + 1)
        paint(a, a.wedge([(x + nx, y + ny), (x + (x2 - x) / n * 1.6, y + (y2 - y) / n * 1.6), (x - nx, y - ny)], 1.7, 1.5) & m, MARK)
    # 먹물을 찍은 듯한 꼬리 끝
    i = int(0.86 * (len(s) - 1))
    tip = (np.hypot(a.xx[..., None] - s[i:, 0], a.yy[..., None] - s[i:, 1]) <= s[i:, 2] + 0.5).any(-1) & m
    src = np.array(a.cv.im)
    for c, dark in zip(FUR, (NIGHT[0], NIGHT[1], NIGHT[1], NIGHT[2], NIGHT[3])):
        paint(a, tip & (src == rgba(c)).all(-1), dark)


def king_torso(a: Big, d: Pose) -> None:
    m = a.shape(d.torso, n=10) & (a.yy < KFOOT)
    a.puff(m, FUR, 26, sep=INK, full=True, bias=0.02)
    s = spline(d.back, 24)
    for i, u in enumerate((0.3, 0.42, 0.54, 0.66, 0.78, 0.9)):
        j = int(u * (len(s) - 1))
        (x, y), (x2, y2) = s[j], s[min(len(s) - 1, j + 4)]
        n = math.hypot(x2 - x, y2 - y) or 1
        tx, ty = (x2 - x) / n, (y2 - y) / n
        nx, ny = -ty, tx  # 몸 안쪽
        ln = 30 if i % 2 else 21
        stroke(a, [(x - nx * 3, y - ny * 3), (x + nx * ln * 0.34 - tx * 2, y + ny * ln * 0.34 - ty * 2), (x + nx * ln * 0.72 - tx * 8, y + ny * ln * 0.72 - ty * 8), (x + nx * ln - tx * 17, y + ny * ln - ty * 17)], 3.2, m)


# ---------------------------------------------------------------- 솔가지와 눈
def needles(a: Big, x: float, y: float, r: float, base: float) -> None:
    """부챗살로 벌어진 솔잎 한 움큼"""
    m = np.zeros((a.h, a.w), bool)
    rays = [base + t for t in range(-100, 101, 20)]
    tip = [polar((x, y), t, r * (1 if i % 2 else 0.82)) for i, t in enumerate(rays)]
    for q in tip:
        m |= a.wedge([(x, y), q], 1.6, 0.5)
    m |= np.hypot(a.xx - a.at(x, y)[0], a.yy - a.at(x, y)[1]) < r * 0.45
    a._sep(m, INK, True)
    paint(a, m, LEAF[1])
    for i, q in enumerate(tip):
        c = LEAF[3] if q[0] + q[1] < x + y else LEAF[2]
        paint(a, a.wedge([polar((x, y), rays[i], r * 0.3), q], 0.6, 0.5) & m, c)


def snow_heap(a: Big, spots: Sequence[Joint]) -> None:
    """소복이 앉은 눈. 겹친 덩이를 한 외곽선으로 묶는다"""
    m = np.zeros((a.h, a.w), bool)
    for x, y, r in spots:
        p = a.at(x, y)
        m |= np.hypot((a.xx - p[0]), (a.yy - p[1]) * 1.5) <= r
    a.puff(m, SNOW, 5, sep=INK, full=True, bias=0.12)


def bough(a: Big, x: float, y: float, rot: float) -> None:
    """어깨에 얹힌 소나무 가지. (x, y)는 뿌리 쪽"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    part(a, [(4, -4), (10, -17), (22, -27)], [2.6, 2.2, 1.6], BARK, 0.05)
    part(a, [(-8, 5), (4, -2), (18, -8), (33, -11), (46, -19)], [4, 3.8, 3.2, 2.4, 1.6], BARK, 0.05)
    part(a, [(28, -10), (39, -4), (48, -5)], [2, 1.7, 1.3], BARK, 0.05)
    for nx, ny, r, b in ((24, -29, 11, 80), (12, -21, 8, 120), (48, -21, 11, 50), (33, -15, 9.4, 88), (50, -5, 9, 6)):
        needles(a, nx, ny, r, b)
    snow_heap(a, [(20, -35, 5), (26, -36.4, 6.4), (31, -34, 4)])
    snow_heap(a, [(45, -28, 5), (51, -28, 5.4)])
    snow_heap(a, [(31, -21, 4.4), (36, -21, 4.4)])
    a.ang, a.piv, a.off = keep


# ---------------------------------------------------------------- 새끼줄에 매단 것들
def straw_rope(a: Big, pts: Sequence[Pt], w: float = 4) -> None:
    m = a.limb(pts, [w] * len(pts), STRAW, sep=INK, full=True, bias=0.05)
    s = spline([a.at(*p) for p in pts], 30)
    keep = a.ang, a.piv, a.off
    a.pose()
    acc = 0.0
    for i in range(1, len(s) - 3):
        acc += math.hypot(*(s[i] - s[i - 1]))
        if acc < 6:
            continue
        acc = 0
        (x, y), (x1, y1) = s[i], s[i + 3]
        n = math.hypot(x1 - x, y1 - y) or 1
        ux, uy = (x1 - x) / n, (y1 - y) / n
        g = a.wedge([(x - uy * w - ux * 2.6, y + ux * w - uy * 2.6), (x, y), (x + uy * w + ux * 2.6, y - ux * w + uy * 2.6)], 0.7, 0.7) & m
        paint(a, g, DIRT[1])
    # 삐져나온 지푸라기
    for t, k in ((0.22, 1), (0.5, -1)):
        i = int(t * (len(s) - 1))
        a.line([tuple(s[i]), (s[i][0] + 4 * k, s[i][1] - w - 2)], PAPER[3])
    a.ang, a.piv, a.off = keep


def bell(a: Big) -> None:
    blob(a, 0, 0, 2.4, 2, BRASS, bias=0.1)
    blob(a, 0, 7, 6.6, 6.4, BRASS, bias=0.08)
    a.line([(-6, 8), (6, 8)], BRASS[0])
    part(a, [(0, 9), (0, 12)], [1, 1], [INK])
    a.ell(0, 9, 1.8, 1.6, [INK])
    a.px([(-3, 3), (-4, 4), (-3, 4), (-2, 3)], WHITE)


def flower_shoe(a: Big) -> None:
    """짝 없는 꽃신"""
    m = slab(a, [(-13, 0), (-10, 4), (-6, 3.4), (-2, 2), (9, 1.4), (11, 5), (10, 10), (-6, 10.4), (-11, 8), (-13, 4)], [RED[0], RED[1], RED[2], RED[3]], 4, False, 0.12)
    # 발이 들어갈 자리가 비어 보여야 운동화가 아니라 꽃신이다
    a.ell(3.6, 2.4, 6, 2.2, [INK], clip=m)
    a.line([(-3, 3.4), (2, 5), (9, 4)], BRASS[3], m)
    a.line([(-10, 8), (-5, 9.4), (10, 9)], IV[3], m)
    a.stamp(-7, 5, [(0, 0), (-1, 1), (1, 1), (0, 2)], BLUE[4])
    a.stamp(-7, 6, [(0, 0)], WHITE)


def big_plaque(a: Big) -> None:
    """누구 것인지 알 수 없게 된 나무패"""
    m = slab(a, [(-4, 0), (0, -2), (4, 0), (4, 15), (-4, 15)], [DIRT[2], DIRT[4], DIRT[5]], 3, False, 0.15)
    a.ell(0, 1.4, 1, 1, [INK], clip=m)
    for y in (5, 9, 12):
        a.px([(-2, y), (-1, y + 1), (0, y), (1, y + 1), (2, y)], DIRT[0])


def kite_scrap(a: Big) -> None:
    """찢긴 방패연 조각"""
    pts = [(-7, 0), (7, -1), (8, 9), (5, 11), (6, 14), (2, 13), (0, 17), (-3, 13), (-7, 15)]
    m = a.shape(pts, False)
    a._sep(m, INK, True)
    paint(a, m, IV[3])
    paint(a, m & (a.xx - a.yy * 0.2 > a.at(4, 6)[0] - a.at(4, 6)[1] * 0.2), IV[2])
    # 아랫도리만 물들인 치마연. 한가운데 붉은 동그라미를 그리면 다른 것으로 보인다
    paint(a, a.shape([(-9, 7), (0, 7), (0, 20), (-9, 20)], False) & m, BLUE[2])
    paint(a, a.shape([(0.6, 7), (10, 7), (10, 20), (0.6, 20)], False) & m, BRASS[2])
    for q in ([(-7, 0), (7, 13)], [(7, -1), (-7, 13)], [(0, 0), (0, 16)]):
        a.line(q, DIRT[2], m)
    a.line([(-7, 0), (7, -1)], DIRT[2], m)


THINGS = {"bell": bell, "shoe": flower_shoe, "tag": big_plaque, "kite": kite_scrap}


def necklace(a: Big, d: Pose) -> None:
    """산에서 주워 온 것들을 꿴 새끼줄"""
    straw_rope(a, d.rope)
    s = spline(d.rope, 30)
    keep = a.ang, a.piv, a.off
    for i, (t, kind, ln) in enumerate(((d.kite[0], "kite", d.kite[1]), (0.36, "bell", 4), (0.56, "tag", 5), (0.76, "shoe", 7))):
        x, y = s[int(t * (len(s) - 1))]
        rot = d.swing * (1 if i % 2 else 0.7) + (4, -3, 5, -6)[i]
        a.pose(rot, (0, 0), (x, y + 3))
        part(a, [(0, 0), (0, ln)], [0.8, 0.8], [RED[1], RED[2]])
        if d.lost and kind == "shoe":
            continue
        a.off = a.at(0, ln)
        THINGS[kind](a)
    a.ang, a.piv, a.off = keep


# ---------------------------------------------------------------- 머리
KEYE = {"k": INK, "t": FF[0], "c": FF[1], "l": FF[2], "v": FF[3], "w": WHITE, "s": STEEL[2]}
# (가까운 눈, 먼 눈). 눈꺼풀을 반쯤 내려 굽어본다
KING_EYE = {
    "calm": (
        ["kkk...........", "kkkkkkkk......", ".kkkkkkkkkkk..", "..kvvkkkwvvkkk", "..kvlkkkkllvkk", "...klckkkclk..", "....kkccckk...", "......kkk....."],
        [".......kk", "...kkkkkk", "kkkkkkkk.", "kvkkwvk..", "kvkkkvk..", "klkkllk..", ".kcclk...", "..kkk...."],
    ),
    # 울 때 질끈 감은 눈. 눈썹에 묻히지 않게 한 줄로만 긋는다
    "howl": (
        ["k...........k", "kkk.......kkk", ".kkkkkkkkkkk.", "...kkkkkkk..."],
        ["k......k", "kkk..kkk", ".kkkkkk.", "..kkkk.."],
    ),
    "soft": (
        ["..............", "..kkkkkkk.....", "kkkkkkkkkkkk..", "k.kvvkkkwvkkkk", "...kclkkllk...", "....kkkkkk....", ".............."],
        [".........", "..kkkkkk.", "kkkkkkkk.", "kvvkkwvk.", ".kclkllk.", "..kkkkk..", "........."],
    ),
    "shut": (
        ["..............", "..............", "kk..........kk", "kkkk......kkk.", "..kkkkkkkkkk..", "....kkkkkk....", ".............."],
        [".........", ".........", "k......kk", "kkk..kkk.", ".kkkkkk..", "..kkkk...", "........."],
    ),
    "glare": (
        ["kkkk..........", "kkkkkkk.......", ".kkkkkkkkk....", ".kvvkkkkkkkk..", ".kvvkkwvvvvkk.", ".kvlkkkvlllvkk", "..kllkklllck..", "...kkccccck...", ".....kkkkk...."],
        [".......kk", ".....kkkk", "..kkkkkk.", "kkkkkkvk.", "kvkkwvvk.", "kvkkkllk.", ".kllcck..", "..kkkk..."],
    ),
    "wince": (
        [".........kkk", "......kkkkk.", "...kkkkk....", "kkkkk.......", "...kkkkk....", "......kkkkk.", ".........kkk"],
        ["kkk......", ".kkkkk...", "...kkkkk.", ".....kkkk", "...kkkkk.", ".kkkkk...", "kkk......"],
    ),
}


def tuft(a: Big, pts: Sequence[Pt], w: float, ramp: Ramp = FUR, bias: float = 0.05, sep: str = INK) -> None:
    n = len(pts)
    a.limb(pts, [w * (1 - 0.86 * (i / (n - 1)) ** 1.4) for i in range(n)], ramp, sep=sep, full=True, bias=bias, clip=a.yy < KFOOT)


def king_head(a: Big, d: Pose) -> None:
    """머리. 얼굴의 이목구비를 yaw와 pitch만큼 옮겨 고개를 돌리고 든다"""
    x, y = d.head
    a.pose(d.tilt, (x, y))
    at = lambda u, v: (x + u, y + v)
    fx, fy = -5 + d.yaw, -d.pitch
    open_, yelp = d.mouth == "roar", d.mouth == "yelp"
    # ---- 귀
    for ex, ey, r in ((-18 - d.yaw * 0.3, -21 + d.pitch * 0.4, 8), (17 - d.yaw * 0.3, -22 + d.pitch * 0.4, 8.8)):
        blob(a, *at(ex, ey), r, r, [INK, NIGHT[1], NIGHT[2], NIGHT[3]], bias=0.05)
        a.ell(*at(ex - 0.6, ey + 1.6), r * 0.62, r * 0.66, [ROSE[0], ROSE[1], ROSE[2]])
        tuft(a, [at(ex + 2, ey + 8), at(ex + 1, ey + 3), at(ex - 2, ey - 1)], 2.4, [STEEL[3], STEEL[4], WHITE], sep=ROSE[0])
    # ---- 볼의 긴 털. 산기슭처럼 층이 진다
    for s, items in ((1, ((17, 0, 34, 1, 38, 6, 7), (18, 8, 34, 13, 37, 21, 7.4), (14, 16, 27, 25, 28, 35, 7.4))), (-1, ((18, 0, 30, 2, 33, 8, 6), (18, 8, 29, 14, 30, 22, 6.4), (13, 16, 22, 26, 22, 34, 6.4)))):
        for x0, y0, x1, y1, x2, y2, w in items:
            tuft(a, [at(s * x0, y0), at(s * x1, y1), at(s * x2, y2)], w)
    # ---- 머리통
    m = a.shape([at(-26, 2), at(-25, -12), at(-14, -23), at(2, -26), at(17, -22), at(26, -10), at(27, 4), at(22, 16), at(10, 24), at(-7, 25), at(-20, 16)], n=10)
    a.puff(m, FUR, 17, sep=INK, full=True, bias=0.08)
    # ---- 볼 줄무늬
    for s in (1, -1):
        k = 1 if s > 0 else 0.8
        # 눈 옆의 줄은 짧게 둔다. 눈꼬리에 닿으면 눈이 멍든 것처럼 뭉친다
        for y0, y1, ln in ((-8, -7, 12 if s > 0 and d.yaw < 6 else 6), (1, 4, 14), (10, 14, 11)):
            e = 28 if s > 0 else 27
            stroke(a, [at(s * e, y0), at(s * (e - ln * 0.5 * k), y0 + 0.5), at(s * (e - ln * k), y1)], 2.5, m)
    # ---- 이마의 산. 봉우리 셋이 이어진다
    cx = fx * 0.8 + 2
    top = -25 + d.pitch * 0.3
    ridge = [at(cx - 15, top + 13), at(cx - 9, top + 5), at(cx - 5, top + 10), at(cx, top + 2), at(cx + 5, top + 10), at(cx + 9.4, top + 5), at(cx + 15.6, top + 13)]
    z = np.zeros_like(m)
    for p, q in zip(ridge, ridge[1:]):
        z |= a.wedge([p, q], 1.5, 1.5)
    paint(a, z & m, MARK)
    # 가운데 봉우리에서 흘러내린 골짜기
    stroke(a, [at(cx, top + 7), at(cx - 0.4, top + 10), at(cx - 0.6, top + 14)], 2, m)
    # ---- 턱수염. 머리가 기울어도 아래로 늘어지고 끝은 바람을 탄다
    bx, by = a.at(*at(fx, 19 - d.pitch * 0.3 + (15 if open_ else 8 if yelp else 0)))
    a.pose()
    sw = d.swing * 0.35
    b = slab(a, [(bx - 9, by - 3), (bx - 11, by + 7), (bx - 9 + sw * 0.4, by + 17), (bx - 4 + sw * 0.8, by + 25), (bx - 2 + sw * 1.4, by + 37), (bx + 3 + sw, by + 26), (bx + 8 + sw * 0.4, by + 18), (bx + 10, by + 7), (bx + 9, by - 3)], MUZ, 7, True, 0.12)
    for u, ln in ((-5.4, 18), (-1.4, 28), (3, 24), (6.4, 15)):
        a.tone(a.wedge([(bx + u, by + 3), (bx + u * 0.95 + sw * 0.3, by + 3 + ln * 0.5), (bx + u * 0.4 + sw, by + 3 + ln)], 0.9, 0.5) & b, MUZ, -1)
    a.pose(d.tilt, (x, y))
    # ---- 주둥이
    if open_:
        blob(a, *at(fx, fy + 26), 13, 10, MUZ, bias=0.05)
        c = a.shape([at(fx - 13, fy + 9), at(fx + 13, fy + 9), at(fx + 12, fy + 23), at(fx + 6, fy + 32), at(fx - 6, fy + 32), at(fx - 12, fy + 23)], n=8)
        a._sep(c, INK, True)
        paint(a, c, RED[0])
        a.ell(*at(fx, fy + 15), 10, 6, [INK], clip=c)
        t = a.ell(*at(fx, fy + 28), 7.6, 6.6, [ROSE[0], ROSE[1], ROSE[2]], clip=c, bias=0.1)
        a.line([at(fx, fy + 23), at(fx, fy + 30)], ROSE[0], t)
        for dx in (-8.4, 8.4):
            part(a, [at(fx + dx, fy + 30), at(fx + dx * 0.95, fy + 23)], [2.2, 0.7], [IV[2], WHITE])
    elif yelp:
        # "아야" 하고 동그랗게 벌린 입
        blob(a, *at(fx, fy + 21), 10, 8, MUZ, bias=0.05)
        c = blob(a, *at(fx, fy + 20), 7.4, 6.8, [RED[0]])
        a.ell(*at(fx, fy + 25), 5.4, 4, [ROSE[1], ROSE[2]], clip=c, bias=0.1)
    else:
        blob(a, *at(fx, fy + 19), 8, 5, MUZ, bias=0.05)
    a.ell(*at(fx + 0.6, fy - 1), 5.6, 10, FUR[1:], clip=m, bias=0.3)
    for dx, rx in ((-7, 8.6), (7.4, 9.2)):
        blob(a, *at(fx + dx, fy + (9.4 if open_ else 11)), rx, 5.2 if open_ else 6.6, MUZ, bias=0.1)
    a.ell(*at(fx, fy + 8), 5, 5, [IV[3], WHITE], bias=0.2)
    if open_:
        for dx in (-8.6, 8.6):
            part(a, [at(fx + dx, fy + 14), at(fx + dx * 0.98, fy + 24)], [2.7, 0.7], [IV[2], WHITE])
    elif yelp:
        for dx in (-5, 5):
            part(a, [at(fx + dx, fy + 16), at(fx + dx, fy + 20.6)], [1.8, 0.7], [IV[2], WHITE])
    else:
        a.line([at(fx, fy + 11), at(fx, fy + 15)], INK)
        for s in (-1, 1):
            a.line([at(fx, fy + 15), at(fx + s * 5, fy + 17), at(fx + s * 10, fy + 15), at(fx + s * 13, fy + 11)], INK)
    # 수염 뿌리의 점
    for s in (-1, 1):
        a.px([at(fx + s * 8, fy + 9), at(fx + s * 11, fy + 11), at(fx + s * 7, fy + 12)], IV[0])
    # ---- 코
    nose = a.shape([at(fx - 5.6, fy + 2), at(fx, fy + 1), at(fx + 5.6, fy + 2), at(fx + 3, fy + 7), at(fx, fy + 9), at(fx - 3, fy + 7)], False)
    a._sep(nose, INK, True)
    paint(a, nose, ROSE[1])
    a.line([at(fx - 4, fy + 2), at(fx + 3, fy + 2)], ROSE[2], nose)
    a.px([at(fx - 3, fy + 5), at(fx + 3, fy + 5)], ROSE[0])
    # ---- 길게 늘어진 콧수염
    # 굵으면 엄니로 보인다. 가는 가닥 둘이 물결치다 끝이 바깥으로 휜다
    for s in (1, -1):
        for v, (x1, y1, x2, y2, x3, y3, x4, y4) in ((9, (10, 1, 19, 8, 21, 20, 28, 27)), (13, (8, 5, 13, 16, 12, 28, 17, 37))):
            p0 = a.at(*at(fx + s * 12, fy + v))
            a.pose()
            tuft(a, [p0, (p0[0] + s * x1, p0[1] + y1), (p0[0] + s * x2 + sw * 0.3, p0[1] + y2), (p0[0] + s * x3 + sw * 0.8, p0[1] + y3), (p0[0] + s * x4 + sw * 1.3, p0[1] + y4)], 1.9, [IV[2], IV[3], WHITE], 0.15)
            a.pose(d.tilt, (x, y))
    # ---- 눈
    near, far = KING_EYE[d.eyes]
    low = 2.6 if d.eyes == "wince" else 0  # 찡그린 눈은 눈썹 밑으로 내려 찍는다
    p, q = a.at(*at(fx + 14, fy - 6 + low)), a.at(*at(fx - 12.4, fy - 6.4 + low))
    a.pose()
    face(a, *p, near, KEYE)
    face(a, *q, far, KEYE)
    # 신선처럼 뻗친 흰 눈썹
    a.pose(d.tilt, (x, y))
    lift = {"calm": 0, "soft": 2, "shut": 2, "glare": -1, "wince": 1, "howl": -2}[d.eyes]
    for s, k in ((1, 1), (-1, 0.82)):
        for q, w in (([(17, -11), (24, -10 - lift), (29, -5 - lift)], 1.7), ([(8, -10.4), (16, -13 - lift), (23, -14 - lift), (29, -12 - lift)], 2.3)):
            tuft(a, [at(fx + s * u * k, fy + v) for u, v in q], w, [IV[2], IV[3], WHITE], 0.15, STEEL[0])
    a.pose()


# ---------------------------------------------------------------- 자세
SIT = Pose(
    head=(58, 45),
    torso=((46, 74), (41, 92), (44, 110), (62, 124), (92, 138), (112, 154), (140, 154), (153, 142), (156, 120), (149, 94), (136, 70), (118, 51), (98, 38), (74, 38), (56, 54)),
    back=((84, 37), (98, 38), (118, 51), (136, 70), (149, 94), (156, 120), (154, 142)),
    ff=Leg(((60, 98, 16), (55, 122, 11.5), (52, 146, 9)), (48, 157)),
    nf=Leg(((87, 94, 20), (82, 120, 13.5), (78, 146, 10.4)), (74, 157)),
    haunch=((128, 122, 27), (116, 132, 22), (108, 140, 16)),
    hind=Leg(((130, 150, 9), (112, 150, 8), (106, 150, 8)), (104, 157)),
    tail=((146, 146, 7.4), (162, 149, 7.4), (168, 136, 7), (160, 124, 6.6), (163, 110, 6), (169, 100, 5)),
    rope=((36, 74), (43, 92), (60, 102), (80, 98), (93, 84), (96, 62)),
    bough=(115, 56, 0),
    snow=((95, 39, 9), (107, 45, 9), (118, 53, 8)),
)

ROWS: list[dict[str, Pose]] = [
    {
        "idle": SIT,
        "breathe": replace(
            SIT, head=(58, 47), eyes="shut", swing=11,
            tail=((146, 146, 7.4), (161, 150, 7.4), (169, 142, 7), (167, 128, 6.6), (157, 118, 6), (152, 107, 5)),
        ),
        "ready": Pose(
            head=(44, 88), eyes="glare", tilt=-4, swing=-12, kite=(0.0, 13),
            torso=((52, 96), (52, 112), (72, 124), (104, 122), (140, 126), (156, 112), (158, 92), (146, 78), (124, 76), (104, 74), (88, 62), (70, 62), (56, 74)),
            back=((58, 68), (74, 61), (90, 64), (106, 74), (126, 76), (147, 79), (159, 96)),
            ff=Leg(((58, 110, 13), (42, 128, 10.5), (32, 146, 9)), (27, 157)),
            nf=Leg(((82, 100, 19), (80, 126, 13), (72, 147, 10.4)), (67, 157)),
            fh=Leg(((122, 112, 15), (110, 130, 11), (112, 148, 8)), (106, 157)),
            haunch=((138, 104, 24), (134, 118, 18), (130, 128, 12.5)),
            hind=Leg(((132, 128, 12), (143, 139, 9), (142, 150, 8)), (136, 157)),
            tail=((154, 96, 7.4), (165, 90, 7.2), (168, 74, 6.8), (160, 60, 6.4), (163, 44, 6), (169, 34, 5)),
            rope=((26, 112), (36, 124), (54, 128), (72, 120), (81, 106), (74, 88)),
            bough=(98, 74, -6),
            snow=((78, 62, 8), (89, 65, 8.4), (100, 73, 7)),
        ),
        "strike": Pose(
            head=(54, 50), eyes="glare", mouth="roar", tilt=-9, swing=22,
            torso=((50, 82), (58, 104), (82, 118), (110, 128), (140, 140), (158, 130), (160, 110), (146, 92), (126, 74), (106, 58), (86, 50), (64, 58)),
            back=((76, 50), (90, 50), (108, 59), (128, 75), (147, 93), (160, 111), (160, 130)),
            ff=Leg(((76, 106, 15), (76, 128, 11), (72, 147, 9)), (68, 157)),
            nf=Leg(((94, 98, 20), (68, 112, 15), (42, 124, 13)), (30, 134), 216),
            fh=Leg(((130, 126, 14), (118, 140, 10), (116, 150, 8)), (110, 157)),
            haunch=((142, 118, 24), (140, 130, 18), (138, 138, 13)),
            hind=Leg(((140, 138, 12), (150, 146, 9), (152, 150, 8)), (146, 157)),
            tail=((156, 112, 7.4), (166, 102, 7), (167, 86, 6.6), (157, 74, 6), (158, 60, 5)),
            rope=((36, 78), (44, 90), (60, 98), (78, 94), (92, 80), (94, 64)),
            bough=(110, 65, 5),
            snow=((92, 51, 8), (103, 56, 8.4), (114, 64, 7)),
        ),
        "cast": replace(
            SIT, head=(59, 46), tilt=12, pitch=4, yaw=3, eyes="howl", mouth="roar", swing=-14, peaks=True, kite=(0.05, 7),
            tail=((146, 146, 7.4), (161, 148, 7.4), (168, 134, 7), (164, 118, 6.6), (168, 104, 6), (164, 92, 5)),
        ),
        "hurt": replace(
            SIT, head=(65, 47), yaw=8, tilt=8, eyes="wince", mouth="yelp", swing=18, lost=True,
            tail=((146, 146, 7.4), (161, 150, 7.2), (170, 138, 6.8), (164, 124, 6.4), (150, 118, 5.8), (146, 108, 5)),
        ),
    },
]
LIE = Pose(
    head=(62, 82), eyes="soft",
    torso=((52, 112), (50, 134), (62, 152), (104, 155), (146, 155), (160, 146), (161, 128), (150, 112), (132, 102), (114, 92), (98, 78), (78, 76), (62, 90)),
    back=((80, 75), (98, 78), (114, 92), (132, 102), (150, 112), (162, 129), (161, 146)),
    ff=Leg(((62, 134, 13), (44, 146, 10), (26, 150, 8.4)), (15, 157)),
    nf=Leg(((92, 130, 19), (74, 146, 12), (54, 150, 9.6)), (40, 157)),
    haunch=((138, 132, 24), (122, 140, 18), (114, 144, 13)),
    hind=Leg(((134, 151, 7), (116, 151, 7), (110, 151, 7)), (104, 157)),
    tail=((152, 146, 7.2), (164, 150, 6.6), (169, 140, 6.2), (163, 131, 5.8), (166, 121, 4.8)),
    rope=((42, 110), (50, 121), (66, 127), (84, 123), (97, 111), (100, 94)),
    bough=(113, 95, 4),
    snow=((94, 79, 8), (105, 85, 8.4), (115, 93, 7)),
)
ROWS.append({
    "idle": LIE,
    "breathe": replace(
        LIE, head=(61, 85), eyes="shut", swing=8,
        tail=((152, 146, 7.2), (163, 151, 6.6), (171, 146, 6), (171, 136, 5.6), (165, 128, 4.8)),
    ),
    "hurt": replace(
        LIE, head=(69, 86), yaw=8, tilt=9, eyes="wince", mouth="yelp", swing=16, lost=True,
        tail=((152, 146, 7.2), (163, 148, 6.6), (168, 134, 6.2), (161, 122, 5.8), (166, 110, 4.8)),
    ),
})


def mountain(a: Big) -> None:
    """울음에 솟은 산 그림자. 먹의 짙고 옅음으로 겹을 나눈다"""
    far = [(2, 104), (6, 66), (15, 34), (21, 46), (32, 12), (60, 30), (84, 14), (103, 3), (114, 20), (126, 9), (142, 34), (154, 27), (164, 58), (173, 104), (120, 116), (60, 116)]
    near = [(94, 104), (112, 62), (124, 48), (134, 58), (148, 42), (160, 72), (173, 106), (130, 116)]
    for pts, c, lit, tops in ((far, NIGHT[2], NIGHT[3], (2, 4, 7, 9, 11)), (near, NIGHT[1], NIGHT[3], (2, 4))):
        m = a.shape(pts, False)
        a._sep(m, INK, True)
        paint(a, m, c)
        # 봉우리마다 왼쪽 비탈에 달빛이 앉는다
        for i in tops:
            x0, y0 = pts[i]
            q = [(x0, y0 - 1), (x0 - 5, y0 + 8), (x0 - 12, y0 + 24), (x0 - 7, y0 + 20), (x0 - 6, y0 + 30), (x0 - 1, y0 + 14), (x0 + 3, y0 + 20)]
            paint(a, a.shape(q, False) & m, lit)
            # 꼭대기의 눈. 굴도 뜰도 어두워 산만으로는 바탕에 묻힌다
            snow = a.shape([(x0, y0 - 1), (x0 - 8, y0 + 15), (x0 - 4, y0 + 10), (x0 - 3, y0 + 16), (x0, y0 + 10), (x0 + 3, y0 + 14), (x0 + 4, y0 + 9), (x0 + 8, y0 + 13)], False) & m
            paint(a, snow, STEEL[3])
            paint(a, snow & (a.xx > x0 + 1), NIGHT[4])
    # 산기슭은 구름에 잠긴다. 그냥 자르면 상자나 창살로 보인다
    px = np.array(a.cv.im)
    px[a.yy >= 94] = 0
    a.cv = Cv(a.w, a.h).paste(Image.fromarray(px, "RGBA"), 0, 0)
    for spots in (((8, 91, 6), (17, 87, 8), (28, 90, 8), (38, 93, 7), (12, 96, 6), (24, 97, 7)), ((144, 92, 8), (156, 88, 9), (167, 93, 6), (150, 97, 7), (162, 98, 6))):
        m = np.zeros((a.h, a.w), bool)
        for x, y, r in spots:
            m |= np.hypot(a.xx - x, (a.yy - y) * 1.25) <= r
        a.puff(m, [NIGHT[3], NIGHT[4], STEEL[3], STEEL[4]], 6, sep=INK, full=True, bias=0.05)


def king(d: Pose) -> Big:
    a = Quick(KW, KH)
    if d.peaks:
        mountain(a)
    king_tail(a, d)
    if d.fh:
        king_leg(a, d.fh, True)
    king_leg(a, d.ff, True)
    king_torso(a, d)
    if d.fh:
        king_leg(a, d.hind)
        king_haunch(a, d)
    else:
        king_haunch(a, d)
        king_leg(a, d.hind)
    snow_heap(a, d.snow)
    bough(a, *d.bough)
    if d.nf.claw is None:
        king_leg(a, d.nf)
        necklace(a, d)
        king_head(a, d)
    else:
        necklace(a, d)
        king_head(a, d)
        king_leg(a, d.nf)
    plug(a, 8)
    return a


def flakes(a: Big, pts: Sequence[tuple[int, int]]) -> None:
    for i, (x, y) in enumerate(pts):
        a.cv.px(x, y, WHITE)
        if i % 2:
            a.cv.dots([(x + 1, y), (x, y + 1), (x + 1, y + 1)], WHITE)


def flourish(a: Big, row: int, name: str) -> None:
    """외곽선을 두른 뒤에 얹는 움직임 선과 눈가루"""
    def shoe(x: float, y: float, rot: float) -> None:
        def draw(c: Big) -> None:
            c.pose(rot, (0, 0), (x, y))
            flower_shoe(c)
        over(a, draw)

    def powder(c: Big, spots: Sequence[Joint]) -> None:
        for x, y, r in spots:
            c.ell(x, y, r, r * 0.8, SNOW, sep=BLUE[4], full=True, bias=0.1)

    if name == "breathe":
        # 가지에서 눈이 조금 흘러내린다
        flakes(a, [(150, 52), (146, 62), (128, 44)] if row == 0 else [(146, 92), (150, 100), (128, 84)])
        if row == 1:
            over(a, lambda c: powder(c, [(16, 100, 4), (10, 95, 3), (6, 101, 2)]))
    elif name == "ready":
        over(a, lambda c: powder(c, [(8, 154, 3), (14, 155, 2.4)]))
        dash(a, [[(4, 76), (8, 82)], [(2, 88), (7, 90)], [(12, 66), (14, 72)]], IV[3])
        flakes(a, [(118, 40), (108, 50), (98, 42), (134, 60)])
    elif name == "strike":
        # 달빛이 밴 발톱 자국 셋
        for r, c, t in ((73, WHITE, 132), (66, FF[3], 138), (59, STEEL[4], 146)):
            q = arc(76, 104, r, r, t, 186, 9)
            paint(a, (a.wedge(q[:5], 0.4, 2) | a.wedge(q[4:], 2, 0.4)) & ~a._alpha() & (a.xx > 0), c)
        over(a, lambda c: powder(c, [(6, 151, 4), (13, 153, 4), (3, 145, 2.4), (46, 153, 4), (54, 154, 3)]))
        flakes(a, [(8, 138, ), (52, 146), (20, 116), (60, 142), (100, 40), (90, 34), (140, 60)])
    elif name == "cast":
        flakes(a, [(8, 24), (22, 14), (12, 52), (74, 8), (150, 12), (166, 40), (6, 78), (96, 12)])
    elif name == "hurt":
        if row == 0:
            shoe(112, 134, 34)
            dash(a, [[(104, 112), (106, 120)], [(114, 108), (115, 118)], [(122, 114), (121, 121)]], STEEL[1])
        else:
            shoe(22, 128, -28)
            dash(a, [[(14, 112), (15, 119)], [(24, 110), (24, 117)], [(33, 116), (32, 122)]], IV[3])
        flakes(a, [(100, 20 + row * 40), (92, 12 + row * 40), (120, 26 + row * 40), (134, 44 + row * 44), (20, 40 + row * 30)])
        star(a, 18, 22 + row * 44, BRASS[3], 2)
        star(a, 30, 12 + row * 44, BRASS[3], 1)


def sangun(row: int, name: str) -> Cv:
    d = ROWS[row][name]
    a = finish(king(d), KFOOT)
    flourish(a, row, name)
    return a.cv


COLS = [list(r) for r in ROWS]


# ================================================================ 노리개
def charm() -> Cv:
    """범 발톱 노리개. 은으로 물린 발톱 둘을 맞대고 푸른 술을 늘였다. 24x24"""
    a = Big(24, 24)
    m = part(a, [(12, 9), (12, 19.8)], [1.6, 2.5], [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], 0.1)
    for x in (11, 13):
        a.line([(x, 15), (x, 22)], BLUE[1], m)
    a.line([(9, 13), (15, 13)], BRASS[3], m)
    for s in (-1, 1):
        part(a, [(12 + s * 5, 6.6), (12 + s * 8.4, 10), (12 + s * 8, 15), (12 + s * 4.6, 19.4)], [2.7, 2.7, 2, 0.5], [IV[1], IV[2], IV[3], WHITE], 0.12)
    part(a, [(12, 1.6), (12, 4)], [0.9, 0.9], [BLUE[2], BLUE[3]])
    # 발톱 뿌리를 은으로 물렸다
    part(a, [(5.6, 7), (12, 5), (18.4, 7)], [2.4, 2.4, 2.4], STEELY, 0.1)
    blob(a, 12, 6, 1.6, 1.6, [FF[0], FF[1], FF[2]], bias=0.2)
    return a.outline().cv


# ================================================================ 검사와 저장
MOBS = {"gulgak": gulgak, "iol": iol, "yukhon": yukhon, "gotgam": gotgam}
AIR = {"iol": (8, 14), "yukhon": (8, 14)}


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
    one = Image.new("RGBA", (KW * 3, 192 + KH * 3), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 0))
    one.alpha_composite(charm().im, (300, 24))
    for i, box in enumerate(((0, 0, KW * 3, KH), (KW * 3, 0, KW * 6, KH), (0, KH, KW * 3, KH * 2))):
        one.alpha_composite(big.crop(box), (0, 192 + KH * i))
    for name, bg in (("field", "#606c3c"), ("cave", "#30281f")):
        preview(one, out / f"tigeryard_{name}.png", 3, bg)
        preview(one, out / f"tigeryard_{name}_1x.png", 1, bg)
        preview(mobs, out / f"mobs_{name}.png", 5, bg)
    preview(big, out / "king.png", 2, "#3c444c")
    preview(charm().im, out / "charm.png", 12, "#30281f")
    dark = np.array(one)
    dark[dark[:, :, 3] > 0] = rgba(INK)
    preview(Image.fromarray(dark, "RGBA"), out / "silhouette.png", 2, "#ccc4b4")


def main() -> None:
    rows = [[draw(f).cv for f in range(5)] for draw in MOBS.values()]
    mobs = sheet(rows, 48, 48)
    kings = [[sangun(i, n) for n in cols] for i, cols in enumerate(COLS)]
    big = sheet(kings, KW, KH)
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), mobs, big)
    for name, row in zip(MOBS, rows):
        check(name, sheet([row], 48, 48), air=AIR.get(name, (0, 0)))
    for i, row in enumerate(kings):
        for n, c in zip(COLS[i], row):
            check_king(f"sangun {i}줄 {n}", c)
    for im in (big, charm().im):
        assert not off_palette(im), off_palette(im)
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(mobs, "mobs_tigeryard.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_sangun.png", {
        "fw": KW, "fh": KH, "ox": 88, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
