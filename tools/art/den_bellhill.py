"""워낭 언덕. 송아지, 소쿠리, 워낭, 천자문과 왕 귀 닫은 소, 풀을 문 워낭 아이콘.

실행: python3 tools/art/den_bellhill.py [--preview 폴더]
결과: public/assets/mobs_bellhill.png(48x48, 다섯 칸씩 여섯 줄. 둘째 줄은 나동그라진 송아지, 넷째 줄은 가득 찬 소쿠리)
      public/assets/boss_deafox.png(192x144, 세 줄. 귀를 덮은 여섯 칸, 한쪽 귀를 세운 여섯 칸, 주저앉은 세 칸)
몹의 칸은 서기, 숨쉬기, 준비, 공격, 맞음. 모두 왼쪽을 본다. charm()은 기운의 아이콘 24x24를 돌려준다.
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
from den_ballalley import calm, crumbs, grow, inspect, zig
from den_fortuneyard import local
from den_yarnyard import blob, look, over, part, slab, star, streak
from den_yutfield import DUST, puffs
from mob_kit import WHITE, Pt, Ramp, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet
from tiger_clocktiger import Rig

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, FOX = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["fox"]
RED, ROSE, BRASS, BLUE, SKIN, GLOW = P["red"], P["rose"], P["brass"], P["blue"], P["skin"], P["glow"][0]
LEAF, FIRE = P["leaf"], P["fire"]

FW = FH = 48
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

LG = {
    "k": INK, "w": WHITE, "i": IV[2], "I": IV[3], "g": IV[1], "G": IV[0], "r": RED[2], "R": RED[3], "d": RED[0], "t": ROSE[2], "T": ROSE[1],
    "y": BRASS[3], "Y": BRASS[2], "o": FOX[2], "O": FOX[3], "u": LACQ[4], "s": PAPER[2], "S": PAPER[3], "b": BLUE[3], "B": BLUE[4],
}
HOOF = [HAIR[0], HAIR[1], HAIR[2]]
MILK = [IV[2], IV[3], WHITE]


# ================================================================ 송아지
CALF = [LACQ[4], FOX[2], FOX[3], GLOW]
CALF_FAR = [LACQ[2], LACQ[3], LACQ[4]]
MUZZLE = [PAPER[2], PAPER[3], IV[3], WHITE]
NOSE = [ROSE[1], ROSE[2], GLOW]
CEYE = {
    # 긴 속눈썹이 바깥으로 뻗은 동그란 눈
    "nosy": ["k.k.......k.k", "kkkk.....kkkk", "kkkkk...kkkkk", "kwwkk...kwwkk", "kwwkk...kwwkk", "kkkwk...kkkwk", ".kkk.....kkk."],
    "sniff": [".............", ".............", ".............", "k...k...k...k", "kk.kk...kk.kk", ".kkk.....kkk.", "k...........k"],
    "mad": ["kk.........kk", "kkkk.....kkkk", "kkkkk...kkkkk", "kwwkk...kwwkk", "kkkkk...kkkkk", ".kkk.....kkk."],
    "ouch": ["kk.........kk", ".kkk.....kkk.", "...kk...kk...", ".kkk.....kkk.", "kk.........kk"],
    # 두 눈동자가 따로 논다
    "dizzy": [".kkk......kkk.", "kwwwk....kwwwk", "kkkwk....kwwwk", "kkkwk....kwkkk", "kwwwk....kwkkk", ".kkk......kkk."],
    "dizzy2": [".kkk......kkk.", "kwwwk....kkkwk", "kwwwk....kkkwk", "kwkkk....kwwwk", "kwkkk....kwwwk", ".kkk......kkk."],
}


def calf_leg(a: Rig, pts: Sequence[Pt], far: bool = False, toe: Pt = (-0.8, 0)) -> None:
    """무릎이 불거진 가는 다리"""
    rr = [2.7, 1.9, 1.4] if len(pts) == 3 else [2.4, 1.4]
    m = part(a, pts, rr, CALF_FAR if far else CALF, 0.02)
    x, y = pts[-1]
    if not far:
        a.swap(m & (np.hypot(a.xx - a.at(x, y)[0], a.yy - a.at(x, y)[1]) < 5), CALF, MUZZLE)
    part(a, [(x + 0.3, y), (x + toe[0], y + toe[1])], [1.8, 1.8], HOOF[:2] if far else HOOF, 0.1)


def calf_tail(a: Rig, pts: Sequence[Pt]) -> None:
    part(a, pts, [1.4] + [1.0] * (len(pts) - 1), CALF[:3], 0.05)
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    n = math.hypot(x1 - x0, y1 - y0) or 1
    part(a, [(x1, y1), (x1 + (x1 - x0) / n * 3.4, y1 + (y1 - y0) / n * 3.4)], [2.2, 1], [LACQ[1], LACQ[2], LACQ[3]], 0.1)


def small_bell(a: Rig, x: float, y: float, rot: float = 0) -> None:
    """목에 단 작은 워낭"""
    a.push(rot, (x, y))
    m = a.board([(x - 2, y), (x + 2, y), (x + 3, y + 5.4), (x - 3, y + 5.4)], [BRASS[2], BRASS[3]], 2, 0.1)
    a.px([(x - 1, y + 1.4)], WHITE)
    a.line([(x - 3, y + 5), (x + 3, y + 5)], BRASS[1], m)
    a.line([(x + 1.6, y + 1), (x + 2.4, y + 4)], BRASS[1], m)
    a.px([(x, y + 6.4), (x - 0.6, y + 6.4)], RED[2])
    a.pop()


def calf_head(a: Rig, x: float, y: float, mood: str, mouth: str = "shut", rot: float = 0, sniff: float = 0, flap: float = 0, bump: bool = False) -> None:
    """(x, y)는 머리통 가운데. sniff는 코를 내민 정도, flap은 귀가 들린 정도"""
    a.push(rot, (x, y))

    def h(u: float, v: float) -> Pt:
        return x + u, y + v

    # 먼 귀가 짙으면 모자의 술로 보인다
    part(a, [h(-6, -3), h(-10.4, -4.6 - flap * 0.6), h(-13, -3.6 - flap)], [1.8, 2.2, 0.8], [LACQ[3], LACQ[4], FOX[2]])
    if bump:
        # 큰 혹. 머리통 뒤에서 솟아야 얹은 공으로 보이지 않는다
        part(a, [h(0.6, -6), h(0.6, -10.4)], [5, 4], [RED[1], RED[2], RED[3], ROSE[2]], 0.08)
    m = blob(a, *h(0, -0.4), 9.4, 9, CALF, bias=0.08)
    if bump:
        # 혹과 머리통 사이의 먹선을 지워 부어오른 살로 잇는다
        lx, ly = local(a)
        root = (np.hypot((lx - x - 0.6) / 3.9, (ly - y + 7.6) / 2.6) < 1) & a._alpha()
        paint(a, root, RED[3])
        paint(a, root & (ly > y - 7.4), FOX[3])
        # 엇갈려 붙인 반창고
        a.stamp(*h(1, -10.4), [(-2, -2), (-1, -1), (0, 0), (1, 1), (2, 2), (2, -2), (1, -1), (-1, 1), (-2, 2)], WHITE)
    else:
        # 이마의 흰 별 무늬
        a.swap(m & a.shape([h(-2.4, -9), h(2, -9), h(0.8, -5), h(-0.2, 0), h(-1.2, -5)], False), CALF, MUZZLE)
    # 아직 안 난 뿔 자리의 붕대
    for u, v in ((-4.4, -9.6), (5.4, -9.4)) if not bump else ((-6.8, -7.4), (7.4, -7)):
        blob(a, *h(u, v), 2.7, 2.5, MILK, bias=0.15)
        # 비스듬히 감은 자국. 촘촘히 찍으면 공으로 보인다
        a.stamp(*h(u, v), [(-2, 0), (-1, 0), (0, -1), (1, -1), (-1, 2), (0, 1), (1, 1), (2, 0)], IV[1])
    # 가까운 귀
    e = slab(a, [h(7.4, -4.4), h(11, -6.4 - flap), h(15.6, -4.6 - flap * 1.6), h(16.6, -2 - flap * 1.4), h(12.4, 0.4 - flap * 0.4), h(8, 0)], CALF, 3, True, 0.05)
    paint(a, a.wedge([h(9.6, -2.6), h(14.6, -2.6 - flap * 1.3)], 1.1, 0.6) & e, ROSE[2])
    s = sniff
    if mouth == "open":
        blob(a, *h(-4.6, 11), 4.4, 3, MUZZLE[:3])
        q = a.ell(*h(-5, 10), 3.8, 2.6, [RED[0]], sep=INK, full=True)
        a.ell(*h(-5, 11.6), 2.6, 1.4, [ROSE[2]], clip=q)
    # 주둥이의 먹선이 눈과 붙으면 눈이 뭉개진다. 볼과는 짙은 털빛으로 가른다
    z = a.limb([h(-1.6, 6.4), h(-6.4 - s, 6.6)], [4.6, 4.2], MUZZLE, sep=LACQ[3], full=True, bias=0.08)
    if mouth == "tongue":
        t = part(a, [h(-3, 10), h(-4, 13.4)], [1.6, 1.9], [ROSE[1], ROSE[2]], 0.2)
        a.line([h(-3.2, 11), h(-3.8, 13)], ROSE[1], t)
    if mouth != "open":
        a.line([h(-7 - s, 9.4), h(-4, 9.8), h(-0.6, 8.4)], INK, z)
    # 크고 젖은 코
    n = a.ell(*h(-7.8 - s, 4.6), 4.2, 3.4, NOSE, sep=ROSE[0], full=True, bias=0.12)
    a.stamp(*h(-9.8 - s, 5), [(0, 0), (0, 1)], INK)
    a.stamp(*h(-6.4 - s, 5.2), [(0, 0), (0, 1)], INK)
    a.stamp(*h(-9.4 - s, 2.6), [(0, 0), (1, 0), (2, 0)], WHITE)
    a.line([h(-8 - s, 7.4), h(-8 - s, 8.4)], ROSE[1], n)
    a.pop()
    look(a, *a.at(x + 0.4, y - 2), CEYE[mood], LG)


def calf(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f
        calf_tail(a, [(40, 22), (44, 24 - b), (43.4 + b, 30 - b * 5)])
        # 네 다리를 벌려 디뎌야 후들거리는 긴 다리가 보인다
        calf_leg(a, [(27, 27), (28.6, 34.4), (27.6, 42.6)], True)
        calf_leg(a, [(35, 27), (33.4, 34), (34, 42.6)], True)
        m = part(a, [(24, 24 + b), (30, 24.6 + b * 0.4), (37, 23.4)], [5.8, 5, 5.8], CALF, 0.02)
        a.swap(m & (a.yy > 27.4 + b), CALF, MUZZLE)
        calf_leg(a, [(22, 27), (19.4, 34.6), (20.4, 42.6)])
        calf_leg(a, [(39, 25), (41.6, 34), (41, 42.6)])
        part(a, [(23, 24.6 + b), (20, 21.6 + b)], [5.6, 5.6], CALF)
        part(a, [(14.6, 28 + b), (19, 30 + b), (25, 27 + b), (27, 22 + b)], [1.3] * 4, [RED[1], RED[2], RED[3]], 0.1)
        small_bell(a, 16.6, 29.6 + b, b * 22 - 6)
        calf_head(a, 16.4 - b * 1.2, 18.6 + b * 1.4, "sniff" if b else "nosy", sniff=b * 1.8, flap=b * 2.4)
    elif f == 2:
        # 머리를 낮추고 앞발로 땅을 긁는다
        calf_tail(a, [(40, 19), (43, 15), (41.6, 10)])
        calf_leg(a, [(27, 31), (29, 37), (27.4, 42.6)], True)
        calf_leg(a, [(35, 27), (33.4, 35), (35, 42.6)], True)
        m = part(a, [(24, 29.6), (31, 26), (37, 23)], [6, 5.2, 6], CALF, 0.02)
        a.swap(m & (a.yy > 44 - a.xx * 0.45), CALF, MUZZLE)
        calf_leg(a, [(39, 26), (42, 34.6), (41, 42.6)])
        calf_leg(a, [(22, 33), (14, 37.6), (12.4, 42.6)])
        part(a, [(23, 30), (19, 29)], [5.6, 5.6], CALF)
        part(a, [(17, 37), (22, 37), (26, 33), (26, 27)], [1.3] * 4, [RED[1], RED[2], RED[3]], 0.1)
        small_bell(a, 23, 35.6, 0)
        calf_head(a, 15, 26, "mad", rot=-10, flap=-1.4)
    elif f == 3:
        # 이마부터 날아가 들이받는다
        calf_tail(a, [(39, 25), (43, 23), (45, 19)])
        calf_leg(a, [(28, 30), (31.4, 35), (27.6, 39.4)], True)
        calf_leg(a, [(35, 30), (40, 34), (44, 36.6)], True, (1.4, 0.4))
        m = part(a, [(21, 26), (28, 26), (35, 27)], [6, 5.6, 6], CALF, 0.02)
        a.swap(m & (a.yy > 29.4), CALF, MUZZLE)
        # 앞다리는 가슴 밑으로 접어 뛴다. 앞으로 뻗으면 큰 머리에 가려 토막으로 보인다
        calf_leg(a, [(24, 31), (25.4, 38), (19.6, 42.4)])
        calf_leg(a, [(36, 31), (39, 38), (43.4, 42)], False, (1.4, 0.4))
        part(a, [(21, 26), (17, 25)], [5.8, 6], CALF)
        part(a, [(21, 34), (25, 31), (26, 25), (24, 20)], [1.3] * 4, [RED[1], RED[2], RED[3]], 0.1)
        small_bell(a, 25, 31, -18)
        calf_head(a, 14, 24, "mad", "open", -36, flap=2)
    else:
        # 앞다리와 뒷다리가 저마다 꼬였다
        calf_tail(a, [(40, 27), (43, 23), (41, 19), (44, 16)])
        calf_leg(a, [(20, 32), (25, 37), (29.4, 42.4)], True)
        calf_leg(a, [(37, 31), (33, 37), (30, 41)], True)
        m = part(a, [(22, 29), (30, 30), (36.6, 28)], [6, 5.6, 6.2], CALF, 0.02)
        a.swap(m & (a.yy > 32.4), CALF, MUZZLE)
        calf_leg(a, [(26, 32), (21, 37), (15.4, 42.4)])
        calf_leg(a, [(33, 32), (37, 37), (41.4, 42.4)], False, (1.4, 0))
        part(a, [(22, 28), (20, 23)], [5.6, 5.6], CALF)
        part(a, [(15.4, 29), (20, 31.4), (25, 28), (27, 23)], [1.3] * 4, [RED[1], RED[2], RED[3]], 0.1)
        small_bell(a, 21, 32, 34)
        calf_head(a, 18, 19.4, "ouch", "tongue", 12, flap=4)
    plug(a, 2)
    b2 = finish(a, FOOT)
    if f == 1:
        streak(b2, [[(1, 21), (2, 20)], [(1, 27), (2, 28)], [(46, 24), (46, 28)]])
    elif f == 2:
        crumbs(b2, [(5, 40), (17, 41)], [".kk.", "ksSk", "ksSk", ".kk."])
        streak(b2, [[(3, 16), (5, 18)], [(8, 11), (9, 14)], [(45, 12), (46, 16)]])
    elif f == 3:
        streak(b2, [[(1, 11), (3, 13)], [(6, 7), (7, 10)], [(1, 30), (3, 29)]], BRASS[3])
        streak(b2, [[(30, 15), (38, 16)], [(34, 11), (43, 12)], [(20, 44), (28, 44)]])
    elif f == 4:
        star(b2, 4, 8)
        star(b2, 36, 11)
    return b2


def calf1(f: int) -> Big:
    """이마를 찧고 엉덩방아를 찧었다. 별 셋이 머리 위를 돈다"""
    a = Rig(FW, FH)
    hx, hy, rot = ((20.4, 23, -5), (23, 23.6, 7), (17.6, 24.6, -12), (13, 32, -20), (23, 26, 14))[f]
    if f in (0, 1, 2):
        calf_tail(a, [(35, 41), (40, 42), (43.4 + f % 2, 39 - f % 2 * 3)])
        calf_leg(a, [(17, 33), (14, 37), (11, 41)] if f == 2 else [(18, 33), (14.6, 37), (12.6, 42)], True)
        m = slab(a, [(16, 28), (25, 26), (32, 30), (36, 37), (35, 44), (18, 44), (14.6, 37)], CALF, 9, True, 0.04)
        a.swap(m & (np.hypot((a.xx - 21) / 7, (a.yy - 37) / 8) < 1), CALF, MUZZLE)
        # 통통한 엉덩이에서 앞으로 뻗은 뒷다리. 발굽 바닥이 보인다
        part(a, [(31.6, 38.4), (25, 41.2)], [5.8, 3], CALF, 0.04)
        blob(a, 21, 41.4, 2.6, 3, HOOF, bias=0.1)
        a.line([(21, 40), (21, 43)], HAIR[0])
        # 앞발은 힘없이 배에 늘어졌다. 등 쪽에 버티면 멜빵으로 보인다
        sw = (0, 1, -1)[f]
        calf_leg(a, [(27, 30), (27.4 + sw, 33.6), (24.4 + sw, 36.4)])
        part(a, [(15, 32), (20, 34), (27, 31)], [1.3] * 3, [RED[1], RED[2], RED[3]], 0.1)
        small_bell(a, 20 + f % 2, 34, f % 2 * 20 - 8)
    elif f == 3:
        # 비틀거리다 앞으로 철퍼덕 엎어진다
        calf_tail(a, [(39, 30), (43, 27), (42, 22)])
        calf_leg(a, [(25, 38), (19, 41), (13, 42.4)], True)
        calf_leg(a, [(37, 36), (42, 39), (44, 42)], True)
        m = part(a, [(22, 36), (29, 34), (36, 32)], [6, 6.2, 6.6], CALF, 0.02)
        a.swap(m & (a.yy > 38), CALF, MUZZLE)
        calf_leg(a, [(36, 35), (33, 40), (38, 42.6)], False, (1.4, 0))
        calf_leg(a, [(23, 40), (15, 42), (6, 42.6)])
        part(a, [(20, 42), (25, 38), (25, 31)], [1.3] * 3, [RED[1], RED[2], RED[3]], 0.1)
    else:
        # 벌렁 넘어가 네 다리가 들렸다
        calf_tail(a, [(38, 41), (42, 42), (45, 39)])
        calf_leg(a, [(33, 34), (36, 28), (34, 22)], True, (0, -1.4))
        m = slab(a, [(17, 31), (27, 30), (37, 32), (41, 38), (38, 44), (18, 44), (14, 38)], CALF, 9, True, 0.04)
        a.swap(m & (np.hypot((a.xx - 29) / 9, (a.yy - 34) / 5.6) < 1), CALF, MUZZLE)
        calf_leg(a, [(36, 37), (41, 32), (42, 26)], False, (0.4, -1.4))
        calf_leg(a, [(18, 36), (11, 38), (5.6, 35)], False, (-0.6, -1.4))
        part(a, [(15, 36), (21, 39), (28, 36)], [1.3] * 3, [RED[1], RED[2], RED[3]], 0.1)
        small_bell(a, 21, 38, 30)
    calf_head(a, hx, hy, ("dizzy", "dizzy2", "dizzy", "ouch", "ouch")[f], "tongue" if f != 3 else "open", rot, flap=(-3, 0, -2, 3, 4)[f], bump=True)
    plug(a, 2)
    b2 = finish(a, FOOT)
    # 셋이 혹 둘레를 돈다. 칸마다 자리가 밀린다
    ring = (
        ((3, 7), (17, 0), (32, 5)), ((9, 1), (26, 0), (37, 9)), ((0, 10), (10, 1), (27, 4)), ((0, 9), (13, 7), (28, 11)), ((11, 5), (24, 1), (39, 5)),
    )[f]
    crumbs(b2, ring, ["...k...", "..kyk..", "kkyyykk", "kyyyyyk", ".kyyyk.", "kyykyyk", "kkk.kkk"])
    if f == 3:
        streak(b2, [[(1, 27), (3, 28)], [(28, 22), (36, 21)], [(26, 18), (32, 17)]])
    return b2


# ================================================================ 소쿠리
BAMB = [DIRT[2], DIRT[4], PAPER[2], PAPER[3]]
HOOP = [LACQ[2], LACQ[4], FOX[2], FOX[3]]
WEYE = {
    # 눈꺼풀을 반쯤 내리고 흘긋거리는 눈. 둘레를 검게 메우면 검은 안경으로 보인다
    "greedy": [".kkkkk...kkkkk.", "kSSSSSk.kSSSSSk", "kkkkkkk.kkkkkkk", "kkkwwwk.kkkwwwk", "kkkwwwk.kkkwwwk", "kwwwwwk.kwwwwwk", ".kkkkk...kkkkk."],
    "right": [".kkkkk...kkkkk.", "kSSSSSk.kSSSSSk", "kkkkkkk.kkkkkkk", "kwwwkkk.kwwwkkk", "kwwwkkk.kwwwkkk", "kwwwwwk.kwwwwwk", ".kkkkk...kkkkk."],
    "wide": [".kkkkk...kkkkk.", "kwwwwwk.kwwwwwk", "kwkkwwk.kwkkwwk", "kwkkwwk.kwkkwwk", "kwwwwwk.kwwwwwk", ".kkkkk...kkkkk."],
    "snap": ["kkk.........kkk", ".kkkkk...kkkkk.", "kwwkkkk.kkkkwwk", "kwkkwwk.kwwkkwk", ".kwwwk...kwwwk.", "..kkk.....kkk.."],
    "bliss": ["...SSS.....SSS...", "..SkkkS...SkkkS..", ".SkkkkkS.SkkkkkS.", ".kkSSSkk.kkSSSkk.", ".kSS.SSk.kSS.SSk.", "tt.............tt", "tt...kk...kk...tt", "......kkkkk......"],
    "bliss2": ["...SSS.....SSS...", "..SkkkS...SkkkS..", ".SkkkkkS.SkkkkkS.", ".kkSSSkk.kkSSSkk.", ".kSS.SSk.kSS.SSk.", "tt...kkkkkkk...tt", "tt...kdttdk....tt", "......kkkk......."],
    "strain": ["kk...........kk", ".kkk.......kkk.", "...kkk...kkk...", ".kkk.......kkk.", "kk...........kk"],
    "ouch": ["kkSSkk...kkSSkk", "SkkkkS...SkkkkS", "SSkkSS...SSkkSS", "SkkkkS...SkkkkS", "kkSSkk...kkSSkk", "...............", "tt...kkkkk...tt", "tt...kdddk...tt", ".....kdttk.....", "......kkk......"],
}


def weave(a: Rig, m: np.ndarray, x: float, y: float, w: float, ramp: Ramp) -> None:
    """엮은 대오리. 가로 오리가 두 칸씩 떠오르고 줄마다 어긋난다. w는 아가리의 반 폭"""
    lx, ly = local(a)
    u = np.clip((lx - x) / w, -1, 1)
    # 둥근 옆면을 따라 줄이 아래로 처지고, 가장자리로 갈수록 칸이 좁아진다
    row = (ly - y - 3.4 * np.sqrt(1 - u**2)) / 3.0
    col = np.arcsin(u) * w / 6.0 + 40 + (np.floor(row).astype(int) % 2) * 0.5
    # 떠오른 오리마다 아래와 오른쪽에 짙은 골을 두어야 돌담이나 빵 껍질로 보이지 않는다
    a.tone(m & (row % 1 < 0.34) & (col % 1 < 0.7), ramp, 1)
    paint(a, m & (col % 1 > 0.7), ramp[1])
    paint(a, m & (row % 1 > 0.66), ramp[0])
    paint(a, m & (col % 1 > 0.7) & (row % 1 > 0.66), DIRT[1])


def hoop(a: Rig, x: float, y: float, rx: float, ry: float, t0: float, t1: float) -> None:
    """테두리 대. 댕댕이덩굴로 칭칭 감은 자국이 있다"""
    pts = [(x + math.cos(t) * rx, y + math.sin(t) * ry) for t in np.linspace(math.radians(t0), math.radians(t1), 11)]
    m = part(a, pts, [1.9] * 11, HOOP, 0.1)
    lx, _ = local(a)
    u = np.arcsin(np.clip((lx - x) / rx, -1, 1)) * rx
    paint(a, m & ((u + 60) % 5 < 1.3), LACQ[1])


def gem(a: Rig, x: float, y: float, r: float, ramp: Ramp) -> None:
    # 가운데를 도트에 맞춰야 꼭지에 혹이 나지 않는다
    (x, y), keep, ang = a.ip(x, y), a.stack, a.ang
    a.stack, a.ang = [], 0.0
    blob(a, x, y, r, r, ramp, bias=0.12)
    a.stamp(x - r * 0.4, y - r * 0.5, [(0, 0), (1, 0), (0, 1)], WHITE)
    a.stack, a.ang = keep, ang


GEMS = ([RED[1], RED[2], RED[3], ROSE[2]], [BLUE[2], BLUE[3], BLUE[4], WHITE], [BRASS[1], BRASS[2], BRASS[3], FIRE[4]])


def basket(a: Rig, x: float, y: float, eye: str, w: float = 17.4, h: float = 17, lip: float = 4.6, full: float = -1, tongue: float = 0, eye_y: float = 9.4) -> None:
    """(x, y)는 아가리 가운데. full은 구슬이 솟은 높이로 음수면 비었다"""
    hoop(a, x, y, w, lip, 180, 360)
    hole = a.ell(x, y, w - 0.6, lip, [DIRT[0]])
    # 속 바닥에도 엮은 결이 희미하게 보인다
    lx, ly = local(a)
    paint(a, hole & (ly < y - 0.4) & ((lx + 60) % 5 < 1.2), DIRT[1])
    paint(a, hole & (ly > y + lip * 0.35), INK)
    if full >= 0:
        for (u, v, r), c in zip(((0, -5.6, 4.6), (-9, -2.8, 4.6), (9, -2.8, 4.6)), (GEMS[2], GEMS[0], GEMS[1])):
            gem(a, x + u, y + v - full, r, c)
    n = 9
    top = [(x + math.cos(t) * w, y + math.sin(t) * lip) for t in np.linspace(0, math.pi, n)]
    swell = 1 if full >= 0 else 0
    bowl = [*top, (x - w - swell * 0.6, y + h * 0.36), (x - w * 0.8, y + h * 0.76), (x - w * 0.52, y + h), (x + w * 0.52, y + h), (x + w * 0.8, y + h * 0.76), (x + w + swell * 0.6, y + h * 0.36)]
    m = slab(a, bowl, BAMB, 9, False, 0.1)
    weave(a, m, x, y, w, BAMB)
    hoop(a, x, y, w, lip, 0, 180)
    if tongue:
        # 속에서 나와 테두리를 넘어 늘어진 혀
        # 넓적하고 가운데 골이 져야 혀로 보인다
        k = y + 9.6 + tongue * 1.2
        t = slab(a, [(x - 11, y + 0.6), (x - 8, y - 0.6), (x - 4, y + 0.6), (x - 3.4, y + 4), (x - 3, k - 2.6), (x - 5.4, k), (x - 9, k), (x - 11.8, k - 2.6), (x - 11.6, y + 4)], [ROSE[1], ROSE[2], GLOW], 4, False, -0.2)
        a.line([(x - 7.4, y + 1), (x - 7.4, k - 3)], ROSE[0], t)
    look(a, *a.at(x + (5 if tongue else 0), y + eye_y), WEYE[eye], LG)


def dome(a: Rig, x: float, y: float, eye: str, w: float = 17.4, h: float = 16, lip: float = 4) -> None:
    """엎어진 소쿠리. (x, y)는 바닥에 닿은 아가리 가운데"""
    hoop(a, x, y, w, lip, 180, 360)
    low = [(x + math.cos(t) * w, y + math.sin(t) * lip) for t in np.linspace(math.pi, 0, 9)]
    m = slab(a, [*low, (x + w, y - h * 0.4), (x + w * 0.8, y - h * 0.78), (x + w * 0.5, y - h), (x - w * 0.5, y - h), (x - w * 0.8, y - h * 0.78), (x - w, y - h * 0.4)], BAMB, 9, False, 0.1)
    weave(a, m, x, y - h, w, BAMB)
    hoop(a, x, y, w, lip, 0, 180)
    look(a, *a.at(x - 1, y - h * 0.42), WEYE[eye], LG)


def wfoot(a: Rig, pts: Sequence[Pt], toe: Pt = (-2.4, 0)) -> None:
    """대쪽 다리에 짚신 한 짝"""
    part(a, pts, [1.7] * len(pts), [DIRT[1], DIRT[2], DIRT[4]], 0.05)
    x, y = pts[-1]
    part(a, [(x + 0.8, y), (x + toe[0], y + toe[1])], [2, 2.2], [RED[0], RED[1], RED[2]], 0.15)


def wicker_any(f: int, full: bool) -> Big:
    a = Rig(FW, FH)
    k = 0.0 if full else -1.0
    if f in (0, 1):
        b = f
        wfoot(a, [(18, 38), (17, 42.4)])
        wfoot(a, [(30, 38), (31, 42.4)])
        a.push((b * 5 - 2) if not full else b * -4 + 2, (24, 40))
        basket(a, 24, 21 + b * 1.6,("bliss2" if b else "bliss") if full else ("right" if b else "greedy"), w=17.4 + b * 0.6, h=16 - b, full=k if not full else b * -1.6 + 1.6, tongue=0 if full else 1.4 + b * 1.4)
        a.pop()
    elif f == 2:
        # 뒤로 한껏 젖혀 아가리를 벌린다
        wfoot(a, [(22, 38), (18, 42.4)])
        wfoot(a, [(31, 38), (34, 42.4)])
        a.push(20, (28, 40))
        basket(a, 21, 22.8, "wide" if not full else "bliss", w=16.6, h=17, lip=7, full=1.4 if full else -1, tongue=2 if not full else 0, eye_y=12)
        a.pop()
    elif f == 3:
        # 몸을 뒤집어 덮친다. 아가리가 앞을 보고 다리는 뒤로 들린다
        wfoot(a, [(31, 18), (37, 13), (41, 11)], (0.6, -2.4))
        wfoot(a, [(35, 27), (41, 25), (44, 22)], (0.6, -2.4))
        a.push(-112, (24, 26))
        basket(a, 24, 14.6, "snap", w=16.6, h=18, lip=8, full=3 if full else -1, eye_y=13)
        a.pop()
    else:
        wfoot(a, [(18, 28), (15, 22), (16, 17)], (-2.4, -0.6))
        wfoot(a, [(31, 28), (35, 23), (33, 17)], (2.4, -0.6))
        a.push(-4, (24, 44))
        dome(a, 24, 40, "ouch")
        a.pop()
    plug(a, 2)
    b2 = finish(a, FOOT)
    if full:
        if f == 4:
            # 담은 것을 다 쏟았다
            over(b2, lambda c: (gem(c, 5.6, 11, 3.6, GEMS[0]), gem(c, 24, 7, 3.6, GEMS[2]), gem(c, 42, 13, 3.6, GEMS[1])))
        elif f < 3:
            star(b2, *((5, 11), (43, 12), (6, 7))[f], WHITE)
            star(b2, *((41, 7), (7, 8), (44, 12))[f], BRASS[3])
            streak(b2, [[(24, 5), (24, 7)]] if f == 0 else [[(12, 10), (13, 12)]])
    if f == 1 and not full:
        streak(b2, [[(2, 24), (2, 28)], [(46, 26), (46, 30)]])
    elif f == 2:
        streak(b2, [[(3, 20), (5, 22)], [(1, 28), (4, 28)]])
    elif f == 3:
        streak(b2, [[(1, 8), (3, 10)], [(1, 41), (3, 39)]], BRASS[3])
        streak(b2, [[(24, 4), (31, 6)], [(39, 33), (45, 32)], [(35, 39), (42, 38)]])
    elif f == 4 and not full:
        star(b2, 6, 13)
        star(b2, 43, 11)
        streak(b2, [[(23, 12), (24, 9), (26, 9)]])
    return b2


def wicker(f: int) -> Big:
    return wicker_any(f, False)


def wicker1(f: int) -> Big:
    return wicker_any(f, True)


# ================================================================ 워낭
GOLD = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
GOLD_SIDE = [BRASS[0], BRASS[1], BRASS[2]]
HIDE_BELT = [LACQ[0], LACQ[1], LACQ[2], LACQ[3]]
BEYE = {
    "chat": [".kkkk..kkkk.", "kwwwwkkwwwwk", "kwkkwkkwkkwk", "kwkkwkkwkkwk", "kwwwwkkwwwwk", ".kkkk..kkkk.", "TT........TT"],
    "wink": ["............", ".yyyy..kkkk.", "yyyyyykwwwwk", "ykkkkykwkkwk", "kyyyykkwkkwk", "......kwwwwk", "TT.....kkkk."],
    "keen": ["kk........kk", ".kkk....kkk.", "kkkkk..kkkkk", "kwkwk..kwkwk", "kwwwk..kwwwk", ".kkk....kkk.", "TT........TT"],
    "yell": ["kk........kk", "kkkk....kkkk", "kwwkkkkkkwwk", "kkkwwkkkkwwk", "kkkwwkkkkwwk", ".kkkk..kkkk."],
    "shake": [".kkkk..kkkk.", "kwwwwkkwwwwk", "kwwkwkkwkwwk", "kwwwwkkwwwwk", "kwwwwkkwwwwk", ".kkkk..kkkk.", "TT........TT"],
}


def bell(a: Rig, x: float, y: float, eye: str, clap: float = 0, gape: float = 4, tug: float = 0) -> None:
    """네모난 쇠방울. (x, y)는 어깨의 가운데. clap은 추가 쏠린 쪽, gape는 입을 벌린 정도, tug는 띠가 늘어난 길이"""
    # 머리 위로 선 가죽 띠
    part(a, [(x - 4.4, y + 1), (x - 6, y - 4), (x, y - 8 - tug), (x + 6, y - 4), (x + 4.4, y + 1)], [1.6, 1.8, 2, 1.8, 1.6], HIDE_BELT, 0.05)
    # 네모난 고리쇠와 바늘땀. 민 고리만 있으면 과자로 보인다
    a.px([(x - 6, y - 3), (x - 3.6, y - 7 - tug * 0.6), (x, y - 8 - tug), (x + 6, y - 2)], PAPER[3])
    a.grid(x + 3, y - 8.4 - tug * 0.5, ["kkkkk", "kwyYk", "kyyYk", "kYYYk", "kkkkk"], LG)
    # 밑에서 올려다본 아가리가 그대로 수다스러운 입이다. 테를 끊어 입을 내면 테가 두 다리로 보인다
    g = gape
    a.board([(x - 11.6, y + 15), (x + 12.6, y + 13), (x + 13, y + 17 + g * 0.5), (x + 9, y + 18.6 + g), (x - 8, y + 18.6 + g), (x - 12, y + 17.4)], GOLD[:3], 3, 0.1)
    w = a.shape([(x - 10.6, y + 15), (x + 11.6, y + 13), (x + 11.4, y + 15.6 + g * 0.5), (x + 8, y + 16.8 + g), (x - 7, y + 16.8 + g), (x - 10.8, y + 16.4)], False)
    a._sep(w, INK, True)
    paint(a, w, RED[0])
    # 옆면을 붙여야 둥근 종이 아니라 모난 쇠방울로 보인다
    a.board([(x + 4, y + 1), (x + 8.4, y - 0.4), (x + 12.4, y + 13.6), (x + 7, y + 16)], GOLD_SIDE, 3, 0.02)
    a.board([(x - 7.4, y + 1.4), (x + 5, y + 1.4), (x + 7.6, y + 16), (x - 10.6, y + 16)], GOLD, 5, 0.04)
    t = a.shape([(x - 7.4, y + 1.4), (x - 4.6, y - 1), (x + 8.4, y - 0.8), (x + 5, y + 1.8)], False)
    a._sep(t, INK, True)
    paint(a, t, FIRE[4])
    # 아가리 테
    a.board([(x - 11.6, y + 13.4), (x + 7.8, y + 13.4), (x + 8.6, y + 17), (x - 12.6, y + 17)], GOLD, 2, 0.15)
    a.board([(x + 7.8, y + 13.4), (x + 12.8, y + 11), (x + 13.6, y + 14), (x + 8.6, y + 17)], GOLD_SIDE, 2, 0.1)
    # 혀처럼 늘어진 추. 속에서 가늘게 나와 끝이 둥글고 무겁다
    c = clap
    t = slab(a, [
        (x - 4, y + 18), (x + 1, y + 18), (x + 1.6 + c * 0.6, y + 17 + g), (x + 3 + c, y + 20 + g), (x + 1 + c, y + 23.4 + g), (x - 4 + c, y + 23.4 + g), (x - 6 + c, y + 20 + g), (x - 4.6 + c * 0.6, y + 17 + g),
    ], [ROSE[1], ROSE[2], GLOW], 4, False, -0.05)
    a.line([(x - 1.6, y + 18), (x - 1.6 + c * 0.6, y + 17.6 + g), (x - 1.6 + c, y + 20.6 + g)], ROSE[0], t)
    look(a, *a.at(x - 1.4, y + 7.6), BEYE[eye], LG)


def cowbell(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        a.push(7 - f * 15, (24, 3))
        bell(a, 24, 11.6 - f, "wink" if f else "chat", clap=1.4 - f * 4.4, gape=2.4 + f * 2.8)
        a.pop()
    elif f == 2:
        # 뒤로 크게 기울어 힘을 모은다. 추가 반대로 처진다
        a.push(-32, (24, 21), (-1, 1))
        bell(a, 24, 12, "keen", clap=4, gape=2, tug=1)
        a.pop()
    elif f == 3:
        a.push(50, (24, 21), (-3, 3))
        bell(a, 24, 11, "yell", clap=-3, gape=6.4, tug=3)
        a.pop()
    else:
        a.push(4, (24, 20))
        bell(a, 24, 11, "shake", clap=2, gape=4.4)
        a.pop()
    trim(a)
    plug(a, 2)
    b2 = finish(a, FOOT)
    if f == 0:
        streak(b2, [[(7, 32), (6, 34)], [(10, 35), (9, 37)]], BRASS[3])
    elif f == 1:
        streak(b2, [[(39, 32), (41, 34)], [(8, 12), (6, 16), (6, 20)]])
        streak(b2, [[(36, 35), (37, 37)]], BRASS[3])
    elif f == 2:
        streak(b2, [[(44, 12), (46, 17), (46, 22)], [(38, 7), (41, 9)], [(16, 36), (20, 39)]])
    elif f == 3:
        streak(b2, [[(16, 43), (26, 43), (35, 39), (41, 33)], [(24, 39), (31, 37), (36, 32)]])
        streak(b2, [[(1, 12), (3, 14)], [(7, 6), (8, 9)], [(1, 41), (3, 39)]], BRASS[3])
    else:
        # 온몸이 떨려 물결 둘이 번진다
        for x0, s in ((6, -1), (41, 1)):
            for d in (0, 4):
                pts = [(x0 + s * d + (1 if (i % 2) else -1), 10 + d * 0.6 + i * 4) for i in range(7 - d // 2)]
                streak(b2, [pts], BRASS[3] if d else WHITE)
    return b2


# ================================================================ 천자문
PAGE = [PAPER[2], PAPER[3], IV[3], WHITE]
COVER = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
PEYE = {
    # 점줄 눈썹 아래로 졸린 눈
    "drone": [
        ".kk.kk......kk.kk.", "kkk.kk.k..k.kk.kkk", "..................", "bbbbbbb....bbbbbbb", "kkkkkkk....kkkkkkk", "kwkkkwk....kwkkkwk", ".kwkwk......kwkwk.", "..kkk........kkk..",
        "tt..............tt", "tt..k..kk.kk..k.tt", "....k.k..k..k.k...", ".....k.........k..",
    ],
    "nod": [
        "..................", ".kk.kk......kk.kk.", "kkk.kk.k..k.kk.kkk", "..................", "kbbbbbk....kbbbbbk", "kbbbbbk....kbbbbbk", ".kkkkk......kkkkk.", "..................",
        "tt....kkkkkk....tt", "tt....kddddk....tt", "......kdttdk......", ".......kkkk.......",
    ],
    "read": [
        "kk.k..........k.kk", ".kk.kk......kk.kk.", "....kkk....kkk....", "kkkkkkk....kkkkkkk", "kwkkwwk....kwkkwwk", "kwkkwwk....kwkkwwk", ".kkkkk......kkkkk.", "..................",
        "tt..kkkkkkkk....tt", "tt..kddddddk....tt", "....kddttddk......", ".....kkkkkk.......",
    ],
    "yell": [
        "kk.k..........k.kk", ".kk.kk......kk.kk.", "....kkk....kkk....", "kkkkkkk....kkkkkkk", "kwkkwwk....kwkkwwk", ".kkkkk......kkkkk.", "....kkkkkkkkkk....", "tt.kkwwwwwwwwkk.tt",
        "tt.kddddddddddk.tt", "....kddttttddk....", ".....kkkkkkkk.....",
    ],
}


def ink_dots(a: Rig, m: np.ndarray, pts: Sequence[Pt], c: str) -> None:
    """글자 대신 찍은 점. m 밖은 찍지 않는다"""
    q = np.zeros_like(m)
    for p in pts:
        x, y = a.ip(*p)
        if 0 <= x < a.w and 0 <= y < a.h:
            q[y, x] = True
    paint(a, q & m, c)


def tome(a: Rig, x: float, y: float, eye: str | None, fold: float = 0) -> None:
    """펼친 책. (x, y)는 책등 가운데, fold는 두 쪽이 오므려진 정도"""
    w = 14.4 - fold
    up = fold * 0.5

    def leaf(s: int, g: float) -> list[Pt]:
        return [
            (x, y - 10.4 - g), (x + s * w * 0.28, y - 13 - g - up), (x + s * w * 0.62, y - 13.6 - g - up), (x + s * (w + g), y - 12 - g - up * 2),
            (x + s * (w + g), y + 10.6 + g - up), (x + s * w * 0.62, y + 9.4 + g), (x + s * w * 0.28, y + 9.8 + g), (x, y + 12.4 + g),
        ]

    for s in (1, -1):
        c = slab(a, leaf(s, 3), COVER, 4, False, 0.12 if s < 0 else -0.05)
        # 표지 테두리를 꿰맨 흰 실
        lx, ly = local(a)
        paint(a, c & (np.abs(np.abs(lx - x) - w - 2) < 0.6) & ((ly + 60) % 4 < 2), IV[3])
    for s in (1, -1):
        m = slab(a, leaf(s, 0), PAGE, 7, False, 0.16 if s < 0 else 0.02)
        lx, ly = local(a)
        d = np.abs(lx - x)
        # 책장이 겹겹이 쌓인 옆면과 가운데 골의 그늘
        paint(a, m & (d > w - 1.4), PAPER[1])
        paint(a, m & (d > w - 2.4) & (d <= w - 1.4), WHITE)
        paint(a, m & (d < 1.4), PAPER[1])
        # 얼굴 위아래로 남은 글줄
        for u in (4, 7, 10):
            ink_dots(a, m, [(x + s * u, y - 11 + j) for j in range(3)] + [(x + s * u, y + 6.6 + j) for j in range(3)], IV[1])
    # 책등에 드러난 붉은 실
    for v in (-8, -4, 6, 10):
        a.line([(x - 1, y + v), (x + 1, y + v)], RED[2])
    if eye:
        look(a, *a.at(x, y - 1), PEYE[eye], LG)


def scholar_arm(a: Rig, pts: Sequence[Pt], deg: float, baton: bool = True) -> None:
    """표지와 같은 천의 팔. 작은 붓을 지휘봉처럼 든다"""
    x, y = pts[-1]
    if baton:
        a.push(deg, (x, y))
        part(a, [(x, y + 4), (x, y - 6)], [0.9, 0.9], [LACQ[2], LACQ[4], FOX[2]], 0.1)
        part(a, [(x, y - 6.6), (x, y - 9), (x - 0.4, y - 12)], [1.6, 1.8, 0.6], [HAIR[0], HAIR[1], HAIR[3]], 0.1)
        a.pop()
    part(a, pts, [1.9] * len(pts), COVER[1:], 0.1)
    blob(a, x, y, 2.2, 2.1, [PAPER[2], PAPER[3], WHITE], bias=0.1)


def sheet_of(a: Rig, x: float, y: float, rot: float, w: float = 9, h: float = 12) -> None:
    """날아가는 책장 한 장"""
    a.push(rot, (x, y))
    m = slab(a, [(x - w / 2, y - h / 2 + 1), (x, y - h / 2 - 0.6), (x + w / 2, y - h / 2 + 1), (x + w / 2, y + h / 2 + 1), (x, y + h / 2 - 0.6), (x - w / 2, y + h / 2 + 1)], PAGE, 4, False, 0.14)
    for u in (-2, 1):
        ink_dots(a, m, [(x + u, y - 3 + j) for j in range(7) if j != 3], IV[0])
    a.pop()


def primer(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f
        scholar_arm(a, [(15, 28 + b * 0.6), (9, 31 + b), (6.4, 26 - b)], -10 + b * 40)
        a.push(-2 + b * 4, (29, 22))
        tome(a, 28.6, 21 + b * 1.6, "nod" if b else "drone", b * 1.2)
        a.pop()
    elif f == 2:
        # 책장 한 장을 천천히 넘긴다
        scholar_arm(a, [(15, 26), (9, 25), (7, 19)], 12)
        a.push(4, (28, 22))
        tome(a, 27, 24, "read")
        m = slab(a, [(36.4, 12), (38, 6), (41, 2.6), (45, 4), (44.4, 13), (43, 24), (39, 33.6), (37, 24)], PAGE, 5, False, 0.1)
        ink_dots(a, m, [(41 - j * 0.1, 7 + j) for j in range(20) if j % 5 not in (2, 4)], IV[0])
        a.pop()
    elif f == 3:
        # 책장이 부채꼴로 잇달아 날아간다
        a.push(-12, (30, 24))
        tome(a, 31, 22.4, "yell", 0.6)
        a.pop()
        for x, y, r in ((13, 7.6, 24), (8, 15.6, -4), (7, 25.6, -30)):
            sheet_of(a, x, y, r)
        scholar_arm(a, [(22, 34), (16, 36.6), (13.4, 35.4)], -78)
    else:
        # 책장이 홱 뒤집혀 얼굴을 덮었다
        scholar_arm(a, [(12, 26), (6.4, 25), (4, 20)], 0, False)
        scholar_arm(a, [(40, 26), (44, 23), (44, 17)], 0, False)
        a.push(7, (26, 22))
        tome(a, 25, 22, None)
        m = slab(a, [(9, 15), (15, 10.4), (22, 9.4), (30, 10), (38, 6), (43, 9), (39.6, 25), (33, 30), (25, 28.6), (16, 31), (9.6, 28)], PAGE, 6, False, 0.1)
        ink_dots(a, m, [(x, 13 + j) for x in (13, 34, 37) for j in range(14) if j % 5 not in (2, 4)], IV[1])
        a.pop()
        # 종이에 눌린 얼굴 자국과 밑으로 비어져 나온 입
        look(a, 24, 18.6, ["kk..........kk", ".kkk......kkk.", "...kkk..kkk...", ".kkk......kkk.", "kk..........kk"], LG)
        look(a, 22, 30.6, [".kkkkkkkk.", "kddddddddk", "kddttttddk", ".kkkkkkkk."], LG)
    trim(a)
    plug(a, 2)
    b2 = finish(a, FOOT)
    if f == 1:
        streak(b2, [[(2, 12), (3, 9), (6, 7)]])
    elif f == 2:
        streak(b2, [[(25, 6), (28, 3), (32, 1)], [(2, 28), (4, 30)]])
    elif f == 3:
        streak(b2, [[(3, 4), (5, 6)], [(1, 10), (2, 11)], [(1, 20), (1, 22)], [(2, 36), (3, 35)]], BRASS[3])
        streak(b2, [[(23, 4), (30, 3)], [(41, 40), (45, 38)]])
    elif f == 4:
        star(b2, 5, 11)
        star(b2, 14, 5)
    return b2


def trim(a: Rig) -> None:
    """이웃이 하나뿐인 점을 지운다. 외곽선을 두르면 가시로 보인다"""
    q = np.pad(a._alpha(), 1).astype(int)
    lone = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) < 2
    px = np.array(a.cv.im)
    px[lone] = 0
    b = Rig(a.w, a.h)
    b.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
    a.cv = b.cv


MOBS = {"calf": calf, "calf+1": calf1, "wicker": wicker, "wicker+1": wicker1, "cowbell": cowbell, "primer": primer}
FLOAT = {"cowbell", "primer"}


# ================================================================ 왕: 귀 닫은 소
KW, KH, KFOOT = 192, 144, 141
OX = 90  # 몸의 가운데보다 조금 왼쪽. 좁은 화면에서 머리가 앞사람을 덮지 않게 한다
COLS = [
    ["idle", "breathe", "ready", "strike", "cast", "hurt"],
    ["idle", "breathe", "ready", "strike", "cast", "hurt"],
    ["idle", "breathe", "hurt"],
]
ROCK = P["rock"]
HIDE = [LACQ[1], FOX[0], FOX[1], LACQ[4], FOX[2]]
EAR = [LACQ[0], LACQ[1], LACQ[1], FOX[0], LACQ[3]]  # 몸보다 짙어야 축 늘어진 귀가 목덜미에 묻히지 않는다
HIDE_FAR = [LACQ[0], DIRT[0], LACQ[1], FOX[0], FOX[0]]
SOCK = [FOX[0], FOX[1], FOX[2], FOX[3], PAPER[3]]
SOCK_FAR = [DIRT[0], LACQ[1], FOX[0], LACQ[3], LACQ[3]]
PALE = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IV[3]]
HORN = [ROCK[2], ROCK[3], ROCK[4], ROCK[5], IV[3]]
SNOUT = [SKIN[0], SKIN[1], SKIN[2], SKIN[3], GLOW]
GREY = [IV[0], IV[1], IV[2], IV[3], WHITE]
STRAW = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IV[3]]
CLAW = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
PETAL = [ROSE[0], ROSE[1], ROSE[2], GLOW]
STEM = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
KGOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
Joint = tuple[float, float, float]

KG = {"k": INK, "w": WHITE, "l": FOX[3], "L": FOX[2], "D": FOX[1], "b": FOX[1], "B": FOX[2], "i": IV[2]}
# (가까운 눈, 먼 눈)
KEYES = {
    "sleepy": (
        ["..kkkkkkkk..", ".kllllllllk.", "kllllllllllk", "kLLLLLLLLLLk", "kkkkkkkkkkkk", "kwkkbkkwwwwk", ".kkkkkkwwwk.", "..kkkkkkkk.."],
        ["..kkkkkk..", ".kllllllk.", "kllllllllk", "kLLLLLLLLk", "kkkkkkkkkk", "kkkbkkwwwk", ".kkkkkwwk.", "..kkkkkk.."],
    ),
    "shut": (
        ["..kkkkkkkk..", ".kllllllllk.", "kllllllllllk", "kllllllllllk", "kkLLLLLLLLkk", ".kkkLLLLkkk.", "..kkkkkkkk..", ".k..k..k..k."],
        ["..kkkkkk..", ".kllllllk.", "kllllllllk", "kllllllllk", "kkLLLLLLkk", ".kkkLLkkk.", "..kkkkkk..", ".k..kk..k."],
    ),
    "wide": (
        ["..kkkkkkkk..", ".kwwwwwwwwk.", "kwkkkkkwwwwk", "kkkwwkkkwwwk", "kkkwwkkkwwwk", "kkkkkkkkwwwk", "kkbbkkkkwwwk", "kwkBBbkwwwwk", ".kwwwwwwwwk.", "..kkkkkkkk.."],
        ["..kkkkkk..", ".kwwwwwwk.", "kkkkkwwwwk", "kkwwkkwwwk", "kkwwkkwwwk", "kkkkkkwwwk", "kbbkkkwwwk", "kkBbkwwwwk", ".kwwwwwwk.", "..kkkkkk.."],
    ),
    "soft": (
        ["..kkkkkkkk..", ".kllllllllk.", "kkkkkkkkkkkk", "kwkkwwkkwwwk", "kwkkwwkkwwwk", "kwkkkkkkwwwk", "kwkbbkkkwwwk", ".kwkkkkwwwk.", "..kkkkkkkk.."],
        ["..kkkkkk..", ".kllllllk.", "kkkkkkkkkk", "kkkwwkkwwk", "kkkwwkkwwk", "kkkkkkkwwk", "kkbbkkkwwk", ".kkkkkwwk.", "..kkkkkk.."],
    ),
    "keen": (
        ["kkkk........", "klllkkkkkk..", "kLLLllllllk.", ".kkkkLLLLllk", "kwwkkkkkLLLk", "kwkkwkkwkkkk", ".kwkkkkwwwk.", "..kkkkkkkk.."],
        ["......kkkk", "..kkkklllk", ".kllllLLLk", "kLLLkkkkk.", "kkkkkkwwwk", "kkwkkwwwk.", ".kkkkwwk..", "..kkkkk..."],
    ),
    "wince": (
        [".........kkk", "......kkkkkk", "...kkkkkk...", "kkkkkk......", "kkkkkk......", "...kkkkkk...", "......kkkkkk", ".........kkk"],
        ["kkk.......", "kkkkkk....", "...kkkkkk.", "......kkkk", "......kkkk", "...kkkkkk.", "kkkkkk....", "kkk......."],
    ),
}


@dataclass(frozen=True)
class Leg:
    pts: tuple[Joint, ...]
    hoof: Pt  # 발바닥 가운데
    rot: float = 0


@dataclass(frozen=True)
class Pose:
    body: tuple[Pt, ...]
    head: Pt
    nf: Leg
    ff: Leg
    nh: Leg
    fh: Leg
    tail: tuple[Pt, ...]
    collar: tuple[Pt, ...]
    bell: tuple[float, float, float]
    mat: tuple[float, float, float]  # 멍석의 윗변 왼쪽 자리와 기운 각도
    tilt: float = 0
    eyes: str = "sleepy"
    mouth: str = "chew"
    jaw: float = 0  # 되새김질로 턱이 옆으로 간 정도
    ear: float = 0  # 늘어진 귀가 들려 벌어진 각도
    prick: bool = False
    grass: float = 0  # 문 풀이 흔들린 정도


class Yard(Rig):
    """왕의 큰 칸에서는 곡선마다 칸 전체를 재면 몇 분이 걸린다. 곡선이 지나는 네모만 잘라 잰다"""

    def limb(self, pts, radii, ramp, sep=None, bias=0, clip=None, tip=None, full=False, bands=None, fur=None):  # type: ignore[override]
        q = np.array([self.at(*p) for p in pts])
        r = max(radii) * 1.3 + 6
        x0, y0 = (max(0, int(v - r)) for v in q.min(0))
        x1, y1 = int(min(self.w, q[:, 0].max() + r)), int(min(self.h, q[:, 1].max() + r))
        out = np.zeros((self.h, self.w), bool)
        if x1 <= x0 or y1 <= y0:
            return out
        c = Rig(x1 - x0, y1 - y0)
        c.cv.im = self.cv.im.crop((x0, y0, x1, y1))
        moved = [(float(x - x0), float(y - y0)) for x, y in q]
        out[y0:y1, x0:x1] = c.limb(moved, radii, ramp, sep, bias, None if clip is None else clip[y0:y1, x0:x1], tip, full, bands, fur)
        px = np.array(self.cv.im)
        px[y0:y1, x0:x1] = np.array(c.cv.im)
        self.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
        return out

    def wedge(self, pts, w, end=0.4):  # type: ignore[override]
        q = np.array([self.at(*p) for p in pts])
        r = w + 5
        x0, y0 = (max(0, int(v - r)) for v in q.min(0))
        x1, y1 = int(min(self.w, q[:, 0].max() + r)), int(min(self.h, q[:, 1].max() + r))
        out = np.zeros((self.h, self.w), bool)
        if x1 > x0 and y1 > y0:
            out[y0:y1, x0:x1] = Rig(x1 - x0, y1 - y0).wedge([(x - x0, y - y0) for x, y in q], w, end)
        return out


def ox_hoof(a: Rig, x: float, y: float, rot: float, far: bool) -> None:
    """둘로 갈라진 발굽"""
    a.push(rot, (x, y - 6))
    r = CLAW[:3] if far else CLAW
    slab(a, [(x - 1, y - 8), (x + 7, y - 8), (x + 8.6, y + 1), (x - 1.6, y + 1)], r, 5, False, -0.05)
    m = slab(a, [(x - 7.4, y - 8), (x + 0.4, y - 8), (x + 0.6, y + 1), (x - 10.4, y + 1), (x - 9.4, y - 3)], r, 5, False, 0.12)
    a.line([(x - 9, y - 2), (x, y - 2)], r[1], m)
    a.pop()


def ox_leg(a: Rig, g: Leg, body: np.ndarray | None, far: bool = False) -> np.ndarray:
    """굵은 다리. 몸과 겹치는 위쪽은 먹선을 지워 이어 붙인다"""
    was = np.array(a.cv.im)
    ox_hoof(a, *g.hoof, g.rot, far)
    ramp = HIDE_FAR if far else HIDE
    pts, rr = [p[:2] for p in g.pts], [p[2] for p in g.pts]
    m = part(a, pts, rr, ramp, 0.02)
    s = spline([(*a.at(*p), r) for p, r in zip(pts, rr)])
    t = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]).argmin(-1) / (len(s) - 1)
    t = t + 0.03 * np.sin(a.xx * 1.3 + a.yy * 0.5)
    a.swap(m & (t > 0.66), ramp, SOCK_FAR if far else SOCK)
    if body is not None:
        ring = grow(m) & ~m & body
        x, y, r = g.pts[0]
        px = np.array(a.cv.im)
        top = ring & (a.yy < a.at(x, y - r * 0.1)[1])
        px[top] = was[top]
        a.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
        paint(a, ring & ~top, HIDE[0])
    return m


def ox_tail(a: Rig, pts: Sequence[Pt]) -> None:
    n = len(pts)
    part(a, pts, [4.4 - 2 * i / (n - 1) for i in range(n)], HIDE, 0.05)
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    ln = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    for k, w in ((-0.4, 3.6), (0.4, 3.6), (0, 4.4)):
        vx, vy = ux - uy * k, uy + ux * k
        part(a, [(x1 - ux * 3, y1 - uy * 3), (x1 + vx * 7, y1 + vy * 7), (x1 + ux * 17 - uy * k * 6, y1 + uy * 17 + ux * k * 6)], [2.6, w, 0.6], [HAIR[0], LACQ[0], LACQ[1], LACQ[2]], 0.1)


def straw_mat(a: Rig, d: Pose, body: np.ndarray) -> None:
    """등에 덮은 덕석. 등의 굽이를 따라 흘러내리고 배 밑으로 새끼줄을 돌려 맸다"""
    x, y, r = d.mat
    a.push(r, (x + 26, y + 10))
    # 배를 감은 새끼줄
    g = a.limb([(x + 30, y + 40), (x + 28, y + 62), (x + 32, y + 90)], [2.6] * 3, [DIRT[2], DIRT[4], DIRT[5]], sep=INK, full=True, clip=body)
    paint(a, g & ((a.xx.astype(int) + a.yy.astype(int)) % 4 == 0), DIRT[1])
    for i in range(14):
        # 아랫단에 삐져나온 짚
        u = x - 3 + i * 4.2
        a.limb([(u, y + 44), (u + 0.6 * (-1) ** i, y + 50 + (i * 7) % 4)], [1.7, 0.7], [PAPER[0], PAPER[2], PAPER[3]], sep=INK, full=True)
    m = slab(a, [(x, y - 1), (x + 10, y + 1), (x + 24, y + 4), (x + 38, y + 5), (x + 50, y + 5), (x + 56, y + 18), (x + 57, y + 45), (x + 40, y + 48), (x + 20, y + 48), (x - 5, y + 46), (x - 6, y + 24), (x - 3, y + 8)], STRAW, 13, True, 0.08)
    lx, ly = local(a)
    u, v = lx - x, ly - y - 0.0016 * (lx - x - 26) ** 2
    # 줄마다 엇갈려 누운 짚과 세로로 죈 날줄
    k = np.floor((v + 100) / 5).astype(int)
    a.tone(m & ((u + 200 + np.where(k % 2 == 0, v, -v) * 0.9) % 5 < 1.3), STRAW, -1)
    a.tone(m & ((v + 100) % 5 < 1), STRAW, -1)
    for c in (8, 26, 44):
        w = m & (np.abs(u - c) < 1.4)
        paint(a, w, DIRT[3])
        paint(a, w & ((v + 100) % 4 < 1.6), DIRT[1])
        paint(a, w & ((v + 100) % 4 > 3), DIRT[5])
    # 쪽빛 헝겊으로 감친 단
    deep = m.copy()
    for _ in range(3):
        deep &= ~grow(~deep)
    hem = m & ~deep
    a.swap(hem, [*STRAW, DIRT[1], DIRT[3], DIRT[5]], [BLUE[0], BLUE[1], BLUE[2], BLUE[3], BLUE[3], BLUE[1], BLUE[1], BLUE[1]])
    paint(a, hem & ((a.xx.astype(int) * 2 + a.yy.astype(int) * 3) % 13 == 0), IV[2])
    a.pop()


def king_bell(a: Rig, d: Pose, body: np.ndarray) -> None:
    """굵은 가죽 목줄과 커다란 놋 워낭"""
    m = a.limb(d.collar, [4.4] * len(d.collar), [LACQ[0], LACQ[1], LACQ[2], LACQ[3]], sep=INK, full=True, bias=0.1, clip=grow(body))
    s = spline([a.at(*p) for p in d.collar], 40)
    for i in range(14, len(s) - 6, 24):
        a.ell(float(s[i][0]), float(s[i][1]), 1.5, 1.5, [BRASS[1], BRASS[3]], clip=m)
    x, y, sw = d.bell
    a.push(sw, (x, y))
    part(a, [(x - 5, y + 4), (x - 5, y - 2), (x + 5, y - 2), (x + 5, y + 4)], [1.8] * 4, [LACQ[1], LACQ[2], LACQ[3]], 0.1)
    # 추
    part(a, [(x - 1, y + 20), (x - 1, y + 27)], [2, 2.4], [ROCK[0], ROCK[1], ROCK[2]], 0.1)
    blob(a, x - 1, y + 28.6, 4, 3.4, [ROCK[0], ROCK[1], ROCK[2], ROCK[4]], bias=0.1)
    a.board([(x + 5, y + 2), (x + 10, y + 0.6), (x + 16, y + 21), (x + 9, y + 25)], KGOLD[:3], 4, 0.05)
    b = a.board([(x - 9, y + 2.4), (x + 6, y + 2.4), (x + 10, y + 25), (x - 14, y + 25)], KGOLD, 7, 0.04)
    t = a.shape([(x - 9, y + 2.4), (x - 5, y - 0.6), (x + 10.4, y - 0.6), (x + 6, y + 2.8)], False)
    a._sep(t, INK, True)
    paint(a, t, FIRE[4])
    a.board([(x - 14.6, y + 21), (x + 10, y + 21), (x + 11, y + 25.6), (x - 15.4, y + 25.6)], KGOLD, 3, 0.12)
    a.board([(x + 10, y + 21), (x + 16, y + 17.4), (x + 17, y + 21.4), (x + 11, y + 25.6)], KGOLD[:4], 3, 0.05)
    # 새긴 풀잎 무늬
    for q in (((-2, 18), (-2, 9)), ((-2, 14), (-6, 10)), ((-2, 14), (2, 10))):
        a.line([(x + u, y + v) for u, v in q], BRASS[1], b)
    a.nail(x - 7.6, y + 4.6)
    a.nail(x + 3.6, y + 4.6)
    a.px([(x - 8.6, y + 9), (x - 9, y + 11), (x - 9.4, y + 13)], WHITE)
    a.pop()


def ox_horn(a: Rig, pts: Sequence[Pt], far: bool) -> None:
    """닳은 큰 뿔. 밑동에 나이테가 지고 끝이 뭉툭하다"""
    rr = [6.8, 6.4, 5.2, 3.2] if not far else [6.2, 5.8, 4.8, 3]
    m = part(a, pts, rr, HORN[:4] if far else HORN, 0.06)
    s = spline([a.at(*p) for p in pts], 30)
    t = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]).argmin(-1) / (len(s) - 1)
    a.swap(m & (t > 0.8), HORN, [HAIR[0], HAIR[1], HAIR[2], HAIR[3], ROCK[4]])
    for k in (0.1, 0.19, 0.28, 0.4, 0.54):
        a.tone(m & (np.abs(t - k) < 0.014), HORN, -1)


def grow_in(m: np.ndarray, n: int) -> np.ndarray:
    """가장자리에서 n칸 안쪽"""
    for _ in range(n):
        m = m & ~grow(~m)
    return m


def ox_ear(a: Rig, d: Pose, h, far: bool) -> None:
    """축 늘어져 귓구멍을 덮은 귀. d.ear만큼 들린다"""
    s = -1 if far else 1
    a.push(-s * d.ear, h(s * 17, -8))
    pts = [h(s * 15, -11), h(s * 24, -11), h(s * 33, -2), h(s * 36, 13), h(s * 31, 32), h(s * 27, 34), h(s * 21, 24), h(s * 17.6, 8), h(s * 15.6, -1)]
    m = slab(a, pts, EAR, 9, True, 0.04 if far else 0.12)
    # 접힌 골과 가장자리를 두른 옅은 솜털
    a.tone(a.wedge([h(s * 20, -5), h(s * 25, 6), h(s * 27, 24)], 1.2, 0.5) & m, EAR, -1)
    rim = m & ~grow_in(m, 2) & (local(a)[1] > d.head[1] + 2)
    a.swap(zig(a, rim, 0.6) & m, EAR, SOCK_FAR if far else [FOX[0], FOX[1], FOX[1], FOX[2], FOX[3]])
    a.pop()


def ox_prick(a: Rig, d: Pose, h) -> None:
    """쫑긋 선 귀. 분홍 속이 이쪽을 본다"""
    a.push(d.ear, h(17, -8))
    m = slab(a, [h(13, -8), h(11, -20), h(14, -34), h(23, -47), h(31, -35), h(33, -21), h(27, -9), h(20, -4)], EAR, 7, True, 0.12)
    q = a.shape([h(18, -12), h(15.4, -21), h(17.4, -32), h(22.8, -42), h(27.4, -33), h(28.4, -21), h(24, -12)]) & m
    paint(a, grow(grow(q)) & ~q & m, FOX[3])
    a.puff(q, [ROSE[0], ROSE[1], ROSE[2], GLOW], 6, bias=0.05)
    for u in (17, 20.4, 23.4):
        part(a, [h(u, -7), h(u - 0.6, -13), h(u + 0.6, -20)], [2, 1.7, 0.5], PALE[1:], 0.1, sep=PAPER[0])
    a.pop()


def flower(a: Rig, x: float, y: float, r: float = 3.2) -> None:
    """귀에 꽂은 분홍 꽃 한 줄기"""
    for t in (90, 162, 234, 306, 18):
        blob(a, *polar((x, y), t, r * 1.15), r, r, PETAL, bias=0.12, sep=ROSE[0])
    blob(a, x, y, r * 0.75, r * 0.75, [BRASS[2], BRASS[3]], bias=0.1, sep=LACQ[2])


def ox_head(a: Rig, d: Pose) -> None:
    """(x, y)는 이마 아래 두 눈 사이. 얼굴은 거의 앞을 보고 코만 왼쪽으로 조금 돌았다"""
    x, y = d.head
    a.push(d.tilt, (x, y))

    def h(u: float, v: float) -> Pt:
        return x + u, y + v

    ox_horn(a, [h(-11, -17), h(-26, -19), h(-37, -26), h(-41, -38)], True)
    ox_horn(a, [h(11, -17), h(27, -20), h(39, -28), h(43, -41)], False)
    ox_ear(a, d, h, True)
    open_ = d.mouth in ("moo", "yelp")
    j, dy = d.jaw, {"chew": 0, "still": 0, "moo": 11, "yelp": 8}[d.mouth]
    # 아래턱
    jaw = slab(a, [h(-23 + j, 30), h(-9 + j, 34), h(6 + j, 28), h(8 + j, 36 + dy * 0.8), h(1 + j, 44 + dy), h(-10 + j, 46 + dy), h(-20 + j, 43 + dy), h(-25 + j, 36 + dy * 0.8)], PALE, 8, True, -0.05)
    # 한 덩어리로 늘어진 허연 턱수염. 가닥마다 먹선을 두르면 발톱으로 보인다
    for i, (u, ln) in enumerate(((-15, 7), (-4, 7), (-12, 10), (-6.6, 10), (-9.4, 13))):
        a.limb([h(u + j, 43.4 + dy), h(u + j - 0.4, 45.6 + dy), h(-9 + j + (u + 9.4) * 0.5, 42 + dy + ln)], [2.6, 2.2, 0.6], GREY[:4], sep=INK if not i else IV[1], full=True, bias=0.1)
    if open_:
        c = a.shape([h(-24, 28), h(6, 28), h(4 + j, 33 + dy * 0.7), h(-4 + j, 37 + dy), h(-16 + j, 37 + dy), h(-21 + j, 33 + dy * 0.7)])
        a._sep(c, INK, True)
        paint(a, c, RED[0])
        a.ell(*h(-8 + j, 35 + dy), 9, 5, [ROSE[0], ROSE[1], ROSE[2]], clip=c, bias=0.2)
        # 소는 아랫니만 있다. 한 줄로 이어 그려야 턱에 박힌 이로 보인다
        t = a.board([h(-17 + j, 32.4 + dy), h(-3 + j, 32.4 + dy), h(-4 + j, 37 + dy), h(-16 + j, 37 + dy)], [IV[3], WHITE], 2, 0.3, clip=c)
        for u in (-13.4, -10, -6.6):
            a.line([h(u + j, 33 + dy), h(u + j, 37 + dy)], IV[1], t)
    m = a.shape([h(-14, -20), h(0, -23), h(14, -20), h(20, -10), h(20, 3), h(16, 14), h(11, 24), h(0, 32), h(-14, 32), h(-22, 22), h(-22, 6), h(-21, -10)], n=10)
    a.puff(m, HIDE, 17, sep=INK, full=True, bias=0.05)
    calm(a, m, HIDE, 3)
    # 눈가와 콧등의 옅은 털
    for u, v, rx, ry in ((7.4, -1, 10, 8), (-13, -1, 8, 7.4)):
        a.swap(zig(a, m & (np.hypot((local(a)[0] - x - u) / rx, (local(a)[1] - y - v) / ry) < 1), 0.7), HIDE, SOCK)
    a.tone(a.wedge([h(-4, 4), h(-5, 12), h(-6, 18)], 1.6, 1) & m, HIDE, 1)
    # 볼의 주름
    for q in (((17, 6), (13, 12), (12, 19)), ((13, 5), (10, 10), (9, 15))):
        a.tone(a.wedge([h(*p) for p in q], 0.9, 0.5) & m, HIDE, -1)
    # 주둥이
    s = a.shape([h(-27, 17), h(-17, 13), h(-3, 13), h(8, 17), h(12, 25), h(8, 33), h(-3, 37), h(-17, 37), h(-27, 33), h(-31, 25)])
    a.puff(s, PALE, 11, sep=INK, full=True, bias=0.06)
    paint(a, grow(s) & ~s & m & (local(a)[1] < y + 15), FOX[0])
    n = a.shape([h(-26, 17), h(-17, 14.6), h(-4, 14.6), h(4, 17), h(5, 23), h(-1, 27), h(-9, 29), h(-19, 28), h(-27, 24)]) & s
    a.puff(n, SNOUT, 8, sep=SKIN[0], full=True, bias=0.1)
    for u, r in ((-21.6, -24), (-1.6, 24)):
        q = a.ell(*h(u, 21.4), 4.2, 3, [INK], rot=r, clip=n)
        paint(a, np.roll(grow(q), 1, 0) & n & ~grow(q), GLOW)
    a.stamp(*h(-15, 16.6), [(0, 0), (1, 0), (2, 0), (0, 1), (6, 0), (7, 0)], WHITE)
    a.line([h(-11, 28), h(-11, 34)], PAPER[0], s)
    for u, v in ((-25, 29), (-21, 32), (3, 29), (0, 32), (6, 27)):
        a.px([h(u, v)], PAPER[0])
    if d.mouth in ("chew", "still"):
        # 입에 문 풀
        g = d.grass
        for p, q, r, k in (((-20, 36), (-30, 37), (-37, 32), 1.3), ((-18, 37), (-28, 42), (-36, 44), 1.4), ((-15, 37), (-22, 45), (-27, 52), 1.3)):
            if d.mouth == "still":
                q, r = (q[0] * 0.8 - 2, q[1] + 3), (r[0] * 0.66 - 4, r[1] + 9)
            part(a, [h(*p), h(q[0] + g * 0.4, q[1] - g * 0.5), h(r[0] + g, r[1] - g)], [k, k, 0.6], STEM, 0.1)
        # 씹는 볼
        if d.mouth == "chew":
            lx, ly = local(a)
            a.tone((np.hypot((lx - x - 11 - j * 0.6) / 5, (ly - y - 14) / 5) < 1) & m & ~grow(s), HIDE, 1)
    elif d.mouth == "yelp":
        t = part(a, [h(-14 + j, 36 + dy), h(-19 + j, 42 + dy), h(-19 + j, 50 + dy)], [4.4, 4.8, 4], [ROSE[0], ROSE[1], ROSE[2]], 0.15)
        a.line([h(-15 + j, 38 + dy), h(-18 + j, 43 + dy), h(-18 + j, 48 + dy)], ROSE[0], t)
    # 두 뿔 사이의 허연 곱슬머리
    curls = (
        ((-6, -22), (-14, -21), (-18, -14), 3), ((7, -22), (14, -21), (17, -14), 3), ((-4, -23), (-11, -18), (-12, -10), 3), ((5, -23), (11, -18), (10, -10), 3),
        ((-2, -24), (-6, -17), (-5, -9), 2.8), ((3, -24), (6, -17), (4, -11), 2.8), ((0, -24), (1, -17), (-2, -5), 3),
    )
    # 뿌리는 한 뭉치로 덮고 끝만 갈라야 마늘 쪽으로 보이지 않는다
    for q in curls:
        part(a, [h(*p) for p in q[:3]], [q[3], q[3] * 0.9, 0.6], GREY[:4], 0.08)
    for q in curls:
        a.limb([h(*p) for p in q[:3]], [q[3], q[3] * 0.85, 0.6], GREY[:4], sep=IV[0], bias=0.1)
    a.ell(*h(0.6, -23), 8, 3, GREY[1:], bias=0.1)
    # 처진 눈썹
    lift = {"wide": 5, "soft": 3, "keen": -1, "wince": 1}.get(d.eyes, 0)
    near, far = KEYES[d.eyes]
    p, q = a.at(*h(7.6, 0)), a.at(*h(-13.6, 0))
    for u0, u1, u2, v in ((2, 8, 16, -1), (-8, -14, -20, -1)):
        part(a, [h(u0, -7 - lift + v), h(u1, -9.4 - lift + v), h(u2, -5 - lift * 0.8 + v)], [1.6, 2.6, 0.8], GREY[1:], 0.1)
    keep, a.stack, ang, a.ang = a.stack, [], a.ang, 0.0
    look(a, *q, far, KG)
    look(a, *p, near, KG)
    a.stack, a.ang = keep, ang
    if d.prick:
        ox_prick(a, d, h)
    else:
        ox_ear(a, d, h, False)
    # 귀뿌리에 꽂은 꽃 한 줄기. 잎은 뒤로 늘어진다
    fx, fy = (20, -11) if not d.prick else (13, -13)
    part(a, [h(fx, fy), h(fx + 6, fy + 3), h(fx + 11, fy + 1)], [1.2, 2.4, 0.5], STEM, 0.1)
    part(a, [h(fx, fy), h(fx + 3, fy + 7), h(fx + 7, fy + 12)], [1, 2, 0.5], STEM, 0.05)
    flower(a, *h(fx, fy))
    a.pop()


def fleece(a: Rig, m: np.ndarray, spots: Sequence[Pt]) -> None:
    """몸의 굽이를 따라 세 가닥씩 누운 털결"""
    deep = m.copy()
    for _ in range(4):
        deep &= ~grow(~deep)
    for i, (x, y) in enumerate(spots):
        for k, ln in enumerate((3, 5, 3)):
            p = (x + k * 3, y + (k == 1) * 1.4)
            a.tone(a.wedge([p, (p[0] + ln * 0.3, p[1] + ln * 0.6), (p[0] + ln * 0.8, p[1] + ln)], 0.6, 0.5) & deep, HIDE, 1 if i % 2 else -1)


STAND = Pose(
    body=((70, 42), (84, 36), (98, 32), (114, 35), (134, 38), (154, 38), (170, 45), (178, 60), (177, 82), (167, 102), (146, 110), (120, 113), (96, 115), (76, 110), (62, 96), (54, 78), (56, 56)),
    head=(50, 56),
    nf=Leg(((86, 94, 16), (83, 116, 10), (84, 130, 7.8)), (82, 141)),
    ff=Leg(((106, 100, 13), (107, 117, 9), (106, 130, 7.2)), (105, 139)),
    nh=Leg(((159, 82, 22), (154, 106, 14), (166, 120, 9), (163, 131, 7.8)), (161, 141)),
    fh=Leg(((138, 98, 15), (134, 113, 11), (142, 122, 8.4), (140, 131, 7.2)), (138, 139)),
    tail=((174, 52), (183, 62), (184, 82), (182, 100)),
    collar=((56, 98), (66, 106), (78, 104), (87, 90), (90, 70), (88, 48), (84, 34)),
    bell=(73, 102, 0),
    mat=(110, 31, 0),
)

DEAF: dict[str, Pose] = {
    "idle": STAND,
    "breathe": replace(STAND, head=(49, 58), jaw=6, eyes="shut", grass=5, ear=3, bell=(73, 103, 8), tail=((174, 52), (184, 48), (187, 34), (180, 24))),
    "ready": Pose(
        body=((62, 58), (78, 46), (96, 37), (114, 37), (134, 38), (154, 38), (170, 45), (178, 60), (177, 82), (167, 102), (146, 110), (120, 114), (96, 118), (74, 120), (56, 112), (46, 96), (48, 74)),
        head=(48, 82), tilt=-8, eyes="keen", mouth="chew", jaw=-3, ear=6,
        nf=Leg(((82, 100, 16), (66, 114, 10), (70, 126, 7.8)), (64, 134), 20),
        ff=STAND.ff, nh=STAND.nh, fh=STAND.fh,
        tail=((174, 52), (184, 52), (187, 68), (182, 82)),
        collar=((60, 118), (74, 122), (86, 114), (92, 96), (92, 74), (86, 50), (80, 42)),
        bell=(92, 104, -10), mat=(112, 32, 0),
    ),
    "strike": Pose(
        body=((72, 52), (88, 42), (104, 40), (120, 44), (138, 50), (154, 56), (168, 64), (176, 78), (172, 96), (160, 108), (140, 112), (118, 112), (98, 114), (80, 116), (64, 108), (56, 92), (60, 70)),
        head=(58, 80), tilt=-34, eyes="keen", mouth="moo", ear=30,
        nf=Leg(((82, 98, 16), (58, 114, 10), (42, 122, 7.8)), (31, 131), 40),
        ff=Leg(((100, 102, 13), (84, 120, 9), (70, 128, 7.2)), (62, 138), 14),
        nh=Leg(((156, 88, 21), (154, 108, 13), (170, 120, 9), (174, 131, 7.6)), (173, 141), -8),
        fh=Leg(((138, 98, 15), (136, 114, 11), (148, 123, 8.4), (151, 131, 7)), (150, 139), -8),
        tail=((172, 72), (182, 66), (187, 52), (184, 38)),
        collar=((74, 118), (86, 118), (96, 106), (100, 88), (98, 66), (92, 46), (86, 40)),
        bell=(94, 108, -28), mat=(118, 39, 10),
    ),
    "cast": replace(
        STAND,
        body=((66, 56), (80, 44), (96, 36), (114, 37), (134, 38), (154, 38), (170, 45), (178, 60), (177, 82), (167, 102), (146, 110), (120, 114), (96, 118), (74, 118), (56, 108), (46, 92), (50, 72)),
        head=(58, 74), tilt=30, eyes="shut", mouth="moo", ear=34,
        nf=Leg(((84, 98, 16), (78, 117, 10), (76, 130, 7.8)), (74, 141)),
        tail=((174, 52), (184, 58), (187, 76), (186, 92)),
        collar=((62, 114), (74, 120), (86, 112), (92, 94), (92, 72), (86, 50), (80, 40)),
        bell=(94, 102, 30), mat=(112, 32, 0),
    ),
    "hurt": replace(
        STAND,
        body=((80, 38), (90, 35), (102, 34), (116, 37), (134, 40), (154, 40), (170, 47), (178, 62), (177, 84), (167, 104), (146, 111), (120, 114), (96, 116), (76, 111), (62, 97), (58, 78), (64, 54)),
        head=(64, 55), tilt=16, eyes="wince", mouth="yelp", ear=48,
        nf=Leg(((82, 94, 16), (62, 108, 10), (50, 120, 7.8)), (43, 130), 26),
        tail=((174, 54), (182, 48), (181, 36), (180, 24)),
        collar=((60, 100), (70, 108), (82, 106), (92, 92), (96, 72), (96, 50), (94, 36)),
        bell=(76, 104, 26), mat=(114, 33, 3),
    ),
}


def heed(name: str) -> Pose:
    """누군가의 말에 한쪽 귀가 섰다. 씹기를 멈추고 고개를 들어 돌아본다"""
    d = DEAF[name]
    x, y = d.head
    if name in ("idle", "breathe"):
        b = name == "breathe"
        return replace(
            d, prick=True, head=(54, 52 + b * 1.6), tilt=8 - b * 5, eyes="soft" if b else "wide", mouth="still", jaw=0, grass=b * -2, ear=b * 9, bell=(74, 101 + b, b * -6),
            tail=((174, 52), (183, 62), (184, 82), (182, 100)) if not b else ((174, 52), (184, 60), (186, 76), (180, 90)),
        )
    if name == "ready":
        return replace(d, prick=True, head=(50, 80), tilt=0, eyes="soft", mouth="still", jaw=0, ear=6)
    if name == "strike":
        return replace(d, prick=True, eyes="wide", ear=26)
    if name == "cast":
        return replace(d, prick=True, eyes="soft", ear=-14)
    return replace(d, prick=True, ear=-10)


def ox(d: Pose) -> Rig:
    a = Yard(KW, KH)
    ox_tail(a, d.tail)
    ox_leg(a, d.fh, None, True)
    ox_leg(a, d.ff, None, True)
    m = a.shape(d.body, n=10) & (a.yy < KFOOT)
    a.puff(m, HIDE, 30, sep=INK, full=True, bias=0.06)
    calm(a, m, HIDE, 6)
    ox_leg(a, d.nh, m)
    ox_leg(a, d.nf, m)
    x, y = d.nh.pts[0][:2]
    fleece(a, m, ((x - 4, y - 2), (x + 4, y + 10), (x - 18, y + 14), (x - 34, y + 18), (x - 52, y + 16), (x - 60, y - 6), (x - 66, y + 4), (x - 58, y - 30)))
    straw_mat(a, d, m)
    king_bell(a, d, m)
    ox_head(a, d)
    plug(a, 10)
    return a


def ox_sit(name: str) -> Rig:
    """앞다리를 접고 주저앉아 눈을 감고 되새김질한다"""
    b = {"idle": 0, "breathe": 1, "hurt": 0}[name]
    a = Yard(KW, KH)
    d = replace(
        STAND,
        body=((74, 78), (88, 68), (102, 64 - b), (118, 66 - b), (138, 68 - b), (156, 71), (171, 80), (180, 96), (182, 116), (178, 134), (168, 143), (120, 144), (84, 144), (68, 136), (60, 120), (62, 98)),
        head=(50, 81 + b * 1.6), eyes="shut", jaw=b * 6, grass=b * 4, ear=b * 3,
        collar=((62, 130), (74, 134), (86, 126), (93, 108), (94, 88), (90, 74), (86, 67)), bell=(88, 113, b * 4), mat=(112, 62 - b, 2),
    )
    if name == "hurt":
        d = replace(d, head=(58, 80), tilt=12, eyes="wince", mouth="yelp", ear=44, bell=(90, 112, 18))
    ox_tail(a, {0: ((176, 98), (185, 108), (186, 120), (182, 126)), 1: ((176, 98), (185, 96), (187, 84), (182, 74))}[b] if name != "hurt" else ((176, 98), (184, 92), (182, 82), (181, 72)))
    m = a.shape(d.body, n=10) & (a.yy < KFOOT)
    a.puff(m, HIDE, 26, sep=INK, full=True, bias=0.06)
    calm(a, m, HIDE)
    # 옆으로 접어 깐 뒷다리와 가슴 밑에 접은 앞다리
    ox_leg(a, Leg(((156, 116, 22), (140, 131, 10), (126, 134, 7)), (118, 141)), m)
    ox_leg(a, Leg(((92, 118, 14), (76, 130, 9), (62, 133, 7.6)), (50, 140), 0), m)
    fleece(a, m, ((154, 112), (164, 122), (138, 116), (120, 124), (106, 82)))
    straw_mat(a, d, m)
    king_bell(a, d, m)
    ox_head(a, d)
    plug(a, 10)
    return a


def blades(a: Big, spots: Sequence[tuple[float, float, float]]) -> None:
    """날리는 풀잎"""
    def draw(c: Rig) -> None:
        for x, y, t in spots:
            c.limb([polar((x, y), t, 4), polar((x, y), t + 100, 1.2), polar((x, y), t + 180, 4)], [0.6, 1.3, 0.6], [LEAF[3], LEAF[4]])

    over(a, draw)


def arc(x: float, y: float, r: float, t0: float, t1: float) -> list[Pt]:
    return [polar((x, y), t, r) for t in np.linspace(t0, t1, max(3, int(abs(t1 - t0) / 6)))]


def ox_marks(a: Big, row: int, name: str) -> None:
    """움직임 선, 흙먼지, 풀잎"""
    if row == 2:
        if name == "breathe":
            puffs(a, ((9, 102, 3.6), (5, 96, 2.4)))
        elif name == "hurt":
            star(a, 12, 36, n=2)
            star(a, 120, 44, n=2)
            blades(a, ((10, 118, 30), (22, 126, -30), (6, 106, 80)))
        return
    if row == 1 and name in ("idle", "breathe"):
        # 귓가에 닿는 말소리
        for r in (0, 5) if name == "idle" else (0, 5, 10):
            streak(a, [arc(82, 20, 25 + r, -8, 32)], BRASS[3] if r % 2 else WHITE)
    elif name == "breathe":
        streak(a, [[(12, 88), (9, 91), (9, 95)], [(74, 92), (77, 95)]])
        streak(a, [arc(182, 40, 11, 40, -60)])
    elif name == "ready":
        puffs(a, ((44, 136, 4), (37, 138, 3), (50, 138, 3)), DUST)
        puffs(a, ((10, 98, 3.6), (6, 92, 2.4)))
        streak(a, [[(20, 46), (24, 52)], [(30, 40), (32, 46)], [(187, 88), (189, 98)]])
    elif name == "strike":
        puffs(a, ((120, 137, 4.4), (128, 138, 3.4), (112, 138, 3)), DUST)
        streak(a, [[(128, 22), (150, 32)], [(140, 18), (166, 30)], [(120, 30), (128, 34)]])
        streak(a, [[(2, 50), (8, 55)], [(16, 38), (20, 45)], [(34, 30), (36, 37)], [(3, 88), (9, 85)]], BRASS[3])
        blades(a, ((8, 116, 40), (16, 100, -20), (22, 137, 10)))
    elif name == "cast":
        # 뿔이 쓸고 간 큰 부채꼴
        clear = ~a._alpha() & (a.xx > 0) & (a.yy > 0) & (a.yy < KFOOT)
        for pts, w in ((arc(70, 76, 67, 178, 246), 1.8), (arc(72, 78, 60, 206, 244), 1.0), (arc(70, 76, 67, 156, 108), 1.8), (arc(72, 78, 60, 150, 116), 1.0)):
            paint(a, a.wedge(pts, w, 0.5) & clear, WHITE)
        blades(a, ((8, 34, 50), (20, 12, 20), (56, 10, -30), (8, 128, 70), (44, 124, 10), (62, 134, 100)))
    elif name == "hurt":
        star(a, 24, 14, n=2)
        star(a, 124, 20, n=2)
        blades(a, ((14, 90, 40), (24, 104, -20), (8, 104, 80)))
        streak(a, [[(30, 112), (24, 108)], [(28, 124), (21, 124)]])


def deafox(row: int, name: str) -> Big:
    a = finish(ox_sit(name) if row == 2 else ox(DEAF[name] if row == 0 else heed(name)), KFOOT)
    ox_marks(a, row, name)
    return a


# ================================================================ 기운의 아이콘
def charm() -> Cv:
    """풀 한 줄기를 문 놋 워낭. 24x24"""
    a = Rig(24, 24)
    a.push(8, (11, 4))
    a.limb([(7, 7.6), (6.6, 4), (11, 2.6), (15.4, 4), (15, 7.6)], [1.3] * 5, HIDE_BELT[1:], bias=0.1)
    a.board([(14, 8), (17, 7), (20, 16), (16.6, 18)], GOLD_SIDE, 2, 0.05)
    b = a.board([(6, 8), (14, 8), (16.6, 18), (3.4, 18)], KGOLD, 5, 0.06)
    a.line([(6, 8), (14, 8), (17, 7)], FIRE[4], b)
    a.line([(6.6, 8), (5.6, 13)], WHITE, b)
    a.line([(11, 8.4), (11, 12)], BRASS[1], b)
    a.line([(9, 9), (11, 11), (13, 9)], BRASS[1], b)
    # 아가리로 풀 줄기를 지그시 문다
    q = a.shape([(4.6, 18), (5.4, 14.6), (10, 13.8), (14.4, 14.6), (15.4, 18)], False) & b
    paint(a, q, RED[0])
    a.pop()
    a.limb([(14, 18), (17, 20.6), (21, 21.2)], [0.8, 1.7, 0.6], STEM[2:], sep=INK, full=True, bias=0.1)
    a.limb([(21, 17), (14, 17.4), (5, 19)], [0.7, 0.8, 0.8], STEM[2:], sep=INK, full=True, bias=0.1)
    flower(a, 4.2, 19, 1.6)
    return a.outline().cv


# ================================================================ 검사와 저장
def gallery(out: Path, mobs: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """풀밭과 굴 바탕, 1배와 확대, 검은 윤곽. all.png는 모두를 한 장에 모은 것"""
    heroes = Image.open(Path(__file__).resolve().parents[2] / "public" / "assets" / "heroes_battle.png").convert("RGBA").crop((0, 0, 64, 256))
    one = Image.new("RGBA", (KW * 6, 300 + KH * 3), (0, 0, 0, 0))
    one.alpha_composite(mobs, (4, 4))
    one.alpha_composite(icon, (270, 20))
    one.alpha_composite(heroes, (320, 20))
    one.alpha_composite(big.crop((0, 0, KW * 2, KH)), (400, 60))
    one.alpha_composite(big, (0, 300))
    for tag, bg in (("field", "#606c3c"), ("cave", "#30281f")):
        preview(mobs, out / f"mobs_{tag}.png", 6, bg)
        preview(big.crop((0, 0, KW * 3, KH * 3)), out / f"king_a_{tag}.png", 3, bg)
        preview(big.crop((KW * 3, 0, KW * 6, KH * 2)), out / f"king_b_{tag}.png", 3, bg)
        preview(one, out / f"one_{tag}.png", 1, bg)
        preview(icon, out / f"icon_{tag}.png", 10, bg)
    preview(one, out / "all.png", 2, "#606c3c")
    dark = np.array(one)
    dark[dark[:, :, 3] > 0] = rgba(INK)
    preview(Image.fromarray(dark, "RGBA"), out / "silhouette.png", 1, IV[2])


def main() -> None:
    rows = [[draw(f).cv for f in range(5)] for draw in MOBS.values()]
    mobs = sheet(rows, FW, FH)
    kings = [[deafox(r, n) for n in cols] for r, cols in enumerate(COLS)]
    big = sheet([[a.cv for a in row] for row in kings], KW, KH)
    icon = charm().im
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), mobs, big, icon)
    for name, row in zip(MOBS, rows):
        for f, cv in enumerate(row):
            inspect(f"{name} {f}", cv, FOOT, 16 if name in FLOAT else 8 if f == 3 else 0)
    for r, (row, cols) in enumerate(zip(kings, COLS)):
        for n, a in zip(cols, row):
            inspect(f"deafox {r} {n}", a.cv, KFOOT)
    for im in (mobs, big, icon):
        assert not off_palette(im), off_palette(im)
    save(mobs, "mobs_bellhill.png", {"fw": FW, "fh": FH, "rows": list(MOBS)})
    top = int(np.nonzero(np.array(kings[0][0].cv.im)[:, :, 3])[0].min())
    save(big, "boss_deafox.png", {
        "fw": KW, "fh": KH, "ox": OX, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
