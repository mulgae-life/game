"""곁 사냥터 "모기 늪": 모기, 배부른 모기, 장구벌레, 등에, 잠자리와 왕 피 부자, 은 빨대 노리개.

실행: python3 tools/art/den_mosquito.py [--preview 폴더]
결과: public/assets/mobs_mosquito.png/json(48x48, 다섯 칸씩 다섯 줄. 둘째 줄은 배가 찬 모기다)
      public/assets/boss_bloodrich.png/json(144x128, 일곱 칸씩 두 줄. 둘째 줄은 배가 찬 모습이다)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 장구벌레만 땅에 선다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, polar
from den_belltower import Lord as Swift  # 닿는 네모만 셈해 빠른 Big
from den_silkhouse import blob, inspect, over, part, settle, slab, star4
from mob_kit import WHITE, Pt, Ramp, along, face, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, RED = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["red"]
BRASS, LEAF, HEAL, FOX, FIRE, ROSE = P["brass"], P["leaf"], P["heal"], P["fox"], P["fire"], P["rose"]
STEEL, NIGHT, TEAL, BLUE, WATER, FF = P["steel"], P["night"], P["teal"], P["blue"], P["water"], P["foxfire"]
GLOW = P["glow"][0]

FW = FH = 48
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄
KW, KH = 144, 128
KFOOT = 125  # 왕의 발바닥 외곽선이 놓이는 줄
# 왕은 x=62를 몸의 가운데로 잡고 그린 뒤 오른쪽으로 민다. 찌르기만 밀지 않아 빨대가 앞으로 길게 나간다
KSHIFT = {"idle": 16, "breathe": 16, "ready": 14, "strike": 0, "cast": 8, "hurt": 14, "drop": 16}

# 모기 집안(모기와 피 부자)이 함께 쓰는 빛깔
MOZ = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
MOZ_FACE = [NIGHT[3], NIGHT[4], STEEL[3]]  # 감은 눈의 먹선이 보이게 얼굴은 몸보다 밝다
SILVER = [STEEL[2], STEEL[3], STEEL[4], WHITE]
GLASS = [WATER[3], WATER[4], FF[3], WHITE]
JUICE = [RED[1], RED[2], RED[3], GLOW]  # 피가 아니라 석류즙
WING = [STEEL[2], STEEL[3], STEEL[4], WHITE]


# ================================================================ 함께 쓰는 붓
def edge(m: np.ndarray, dx: int, dy: int) -> np.ndarray:
    """dx, dy 쪽 이웃이 빈 가장자리"""
    p = np.pad(m, 1)
    return m & ~np.roll(p, (-dy, -dx), (0, 1))[1:-1, 1:-1]


def core(m: np.ndarray) -> np.ndarray:
    """가장자리 한 줄을 뺀 안쪽"""
    return m & ~(edge(m, 1, 0) | edge(m, -1, 0) | edge(m, 0, 1) | edge(m, 0, -1))


def hover(a: Big, air: int) -> Big:
    """땅에서 air px 띄운다. 띄우느라 머리가 칸 밖으로 잘리면 멈춘다"""
    b = settle(a, FOOT)
    top = int(np.nonzero(b._alpha().any(1))[0].min())
    assert top >= air, f"칸보다 {air - top}px 크다"
    b.cv = b.cv.shift(0, -air)
    return b


def leaf_wing(a: Big, root: Pt, tip: Pt, w: float, ramp: Ramp = WING) -> None:
    """좁고 맑은 날개"""
    dx, dy = tip[0] - root[0], tip[1] - root[1]
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n

    def at(t: float, s: float) -> Pt:
        return (root[0] + dx * t - uy * s, root[1] + dy * t + ux * s)

    m = a.puff(a.shape([root, at(0.35, -w * 0.7), at(0.75, -w), tip, at(0.8, w * 0.8), at(0.4, w * 0.6)]), ramp, 4, sep=INK, full=True, bias=0.16)
    a.line([at(0.1, 0), at(0.5, 0), at(0.86, 0)], ramp[0], core(m))
    a.line([at(0.5, 0), at(0.78, w * 0.6)], ramp[0], core(m))


def shank(a: Big, pts: Sequence[Pt], far: bool = False, r: float = 0.75, socks: Sequence[float] = (0.45, 0.8)) -> None:
    """흰 띠를 두른 실다리"""
    rr = [r] * len(pts)
    m = part(a, pts, rr, [NIGHT[2] if far else NIGHT[3]])
    _, t = along(a, pts, rr)
    for k in socks:
        paint(a, m & (np.abs(t - k) < 0.07), IV[2] if far else IV[3])


def tube(a: Big, pts: Sequence[Pt], r: float = 0.95, tip: float = 0.6, collar: float = 0.24) -> None:
    """은빛 대롱. 모기도 장구벌레도 같은 놋쇠 고리를 낀다"""
    rr = [r] * (len(pts) - 1) + [tip]
    m = part(a, pts, rr, SILVER[1:], 0.1)
    _, t = along(a, pts, rr)
    if collar:
        paint(a, m & (np.abs(t - collar) < 0.06), BRASS[2])


def gauge(a: Big, m: np.ndarray, marks: Sequence[tuple[Pt, Pt]], c: str) -> None:
    """배에 그은 눈금. 얼마나 빨았는지 헤아린다"""
    for p, q in marks:
        a.line([p, q], c, m)


# ================================================================ 모기
MOZ_C = {"k": INK, "w": WHITE, "p": ROSE[2], "m": RED[0], "n": STEEL[4]}
CLERK = [
    ".kkkk.kkkk.",
    "kwwwwkwwwwk",
    "kkkwwkkkwwk",
    "kkkwwkkkwwk",
    ".wwww.wwww.",
    "...........",
]
CLERK_SHUT = [
    "...........",
    ".nnnn.nnnn.",
    "nnnnnnnnnnn",
    "kkkkk.kkkkk",
    ".k..k.k..k.",
    "...........",
]
CLERK_SHARP = [
    "kkk.....kkk",
    "kwwkk.kkwwk",
    "kkkwwkkkwwk",
    "kkkwwkkkwwk",
    ".wwww.wwww.",
    "...........",
]
CLERK_OUCH = [
    "nnnnn.nnnnn",
    "kknnnnnnnkk",
    "nnkknnnkknn",
    "nnnkknkknnn",
    "nnkknnnkknn",
    "kknnnnnnnkk",
]
BLISS = [
    "...........",
    "..kk...kk..",
    ".k..k.k..k.",
    "k....k....k",
    "...........",
    "pp.......pp",
]
BLISS_SHUT = [
    "...........",
    "...........",
    "k...k.k...k",
    ".kkk...kkk.",
    "...........",
    "pp.......pp",
]
# 부른 배로 느긋하게 노린다. 눈꺼풀을 밝게 두지 않으면 검은 안경으로 보인다
BLISS_SHARP = [
    ".nnnn.nnnn.",
    "nnnnnnnnnnn",
    "kkkkk.kkkkk",
    "kkkww.kkkww",
    ".wwww..wwww",
    "pp.......pp",
]


def brush(a: Big, p: Pt, deg: float, ln: float = 8) -> None:
    """귀에 꽂은 붓. deg 쪽이 붓끝"""
    q = polar(p, deg, ln)
    part(a, [p, q], [0.8, 0.8], [LACQ[3], LACQ[4]])
    part(a, [q, polar(q, deg, 2), polar(q, deg, 4.4)], [1.3, 1.3, 0.5], [IV[2], IV[3]])
    a.line([polar(q, deg, 3), polar(q, deg, 5)], INK)


def horns(a: Big, x: float, y: float, tips: Sequence[Pt]) -> None:
    """가는 더듬이"""
    for i, (dx, dy) in enumerate(tips):
        s = 1.8 if i else -2
        part(a, [(x + s, y - 5), (x + s + dx * 0.4, y - 5 + dy * 0.7), (x + s + dx, y - 5 + dy)], [0.6] * 3, [NIGHT[4]])


def moz_head(a: Big, x: float, y: float, rows: Sequence[str], tips: Sequence[Pt] = ((-4, -5), (2, -6)), shear: float = 0) -> None:
    horns(a, x, y, tips)
    blob(a, x, y, 6.6, 6.2, MOZ_FACE, bias=0.3)
    face(a, x - 0.6, y + 0.4, rows, MOZ_C, shear)


def waistcoat(a: Big, x: float, y: float, rx: float = 4.6, ry: float = 4.8, rot: float = 0) -> None:
    """피 부자 댁의 석류빛 배자"""
    m = blob(a, x, y, rx, ry, RED[:3], rot, 0.1)
    a.line([(x - 3, y - 4), (x - 1.6, y), (x - 2, y + 5)], IV[3], m)


def flask(a: Big, pts: Sequence[Pt], rr: Sequence[float], shine: Sequence[Pt], marks: Sequence[tuple[Pt, Pt]]) -> None:
    """빈 유리병 배"""
    m = part(a, pts, rr, GLASS[:2], 0.5)
    paint(a, edge(m, -1, 0) | edge(m, 0, -1), WHITE)
    paint(a, edge(m, 1, 0) | edge(m, 0, 1), FF[3])
    gauge(a, core(m), marks, WATER[2])
    a.line(shine, WHITE, m)


def gnat(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        leaf_wing(a, (27, 18 + b), ((42, 5), (46, 13))[f], 2.8, WING[:3])
        leaf_wing(a, (28, 19 + b), ((46, 13), (45, 23))[f], 2.8)
        shank(a, [(26, 24 + b), (32, 21 + b), (37, 26 + b), (41, 34 + b)], True)
        shank(a, [(24, 24 + b), (21, 28 + b), (24, 32 + b), (21, 35 + b)])
        flask(a, [(26, 23 + b), (29, 27.6 + b), (32, 32 + b)], [2.2, 4.2, 3], [(27, 27 + b), (28, 30 + b)], [((30, 28 + b), (33, 26 + b)), ((32, 32 + b), (35, 30 + b))])
        waistcoat(a, 24, 21 + b)
        shank(a, [(21, 23 + b), (15, 26 + b), (18, 31 + b)])
        moz_head(a, 18, 13 + b, CLERK_SHUT if f else CLERK, ((-7, -2), (-2, -5)) if f else ((-4, -5), (2, -6)))
        tube(a, [(13.4, 17 + b), (8, 20 + b), (3, 24 + b * 2)])
        brush(a, (22.4, 10 + b), 48 - f * 8, 5)
    elif f == 2:
        # 두 손으로 흰 수건을 쥐고 대롱을 닦는다
        leaf_wing(a, (31, 19), (42, 5), 2.8, WING[:3])
        leaf_wing(a, (32, 20), (46, 13), 2.8)
        shank(a, [(30, 25), (36, 23), (41, 27), (45, 34)], True)
        shank(a, [(28, 25), (25, 29), (28, 32), (25, 36)])
        flask(a, [(30, 24), (33, 28), (36, 32)], [2.2, 4.4, 3.2], [(31, 27), (32, 30)], [((34, 28), (37, 26)), ((36, 32), (39, 30))])
        waistcoat(a, 28, 22)
        moz_head(a, 23, 13, CLERK_SHARP, ((-1, -6), (5, -6)))
        tube(a, [(18.6, 17), (11, 18), (3, 18)])
        brush(a, (25, 12), 30, 8)
        shank(a, [(24, 23), (18, 27), (13, 21)], True)
        slab(a, [(8, 15), (13, 15), (14, 21), (12, 25), (10, 22), (7, 23)], [IV[1], IV[3], WHITE], 2)
        shank(a, [(26, 25), (20, 31), (13, 28), (11, 20)])
    elif f == 3:
        # 온몸이 침 한 자루가 되어 콕 찌른다
        leaf_wing(a, (28, 19), (31, 4), 2.8, WING[:3])
        leaf_wing(a, (29, 19), (41, 6), 2.8)
        shank(a, [(30, 26), (33, 30), (40, 30), (46, 33)], True)
        shank(a, [(28, 26), (29, 32), (36, 34), (42, 36)])
        flask(a, [(31, 23), (37, 23), (43, 21)], [2.2, 4.2, 3.2], [(35, 21), (38, 20.6)], [((37, 24), (38, 27)), ((41, 22), (42, 25))])
        waistcoat(a, 28, 23, rot=-50)
        shank(a, [(25, 27), (20, 32), (14, 31)])
        moz_head(a, 22, 23, CLERK_SHARP, ((-1, -7), (3, -7)))
        tube(a, [(17, 27), (9, 28.4), (1.6, 29.6)], collar=0.2)
        brush(a, (26, 20), 34, 6)
    else:
        # 대롱이 꼬깃꼬깃 접히고 붓이 날아간다
        leaf_wing(a, (28, 17), (41, 5), 2.8, WING[:3])
        leaf_wing(a, (28, 19), (45, 15), 2.8)
        shank(a, [(27, 24), (34, 24), (38, 29), (45, 27)], True)
        shank(a, [(26, 25), (31, 31), (37, 31), (39, 36)])
        shank(a, [(22, 25), (17, 31), (18, 36)])
        flask(a, [(26, 24), (26, 28), (24, 33)], [2.2, 4.4, 3.2], [(24, 27), (23, 31)], [((26, 29), (29, 30)), ((24, 33), (27, 34))])
        waistcoat(a, 25, 22)
        moz_head(a, 20, 13, CLERK_OUCH, ((-7, -1), (5, -5)))
        tube(a, [(15.6, 17), (10, 18), (12.4, 22.4), (6, 22), (8, 27), (3, 28)], collar=0.12)
        shank(a, [(22, 23), (14, 29), (8, 33)])
    a = hover(a, 8)
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < FW - 1) & (a.yy > 0)
    if f == 2:
        star4(a.cv, 4, 9, WHITE, 2)
    elif f == 3:
        for q in ([(4, 21), (8, 22)], [(3, 35), (7, 33)]):
            a.line(q, BRASS[3], clear)
    elif f == 4:
        over(a, lambda c: brush(c, (9, 12), 140, 4))
        star4(a.cv, 45, 8, BRASS[3])
    return a


def lantern(a: Big, x: float, y: float, rx: float, ry: float, slosh: float = 0, rot: float = 0) -> None:
    """석류즙이 가득 찬 배. 밝은 유리 테 안에서 등불처럼 빛난다. slosh는 기운 물낯"""
    m = blob(a, x, y, rx, ry, JUICE[:3], rot, 0.06)
    a.ell(x - rx * 0.16, y + ry * 0.12, rx * 0.56, ry * 0.5, [RED[2], RED[3]], bias=0.2, clip=m)
    # 가득 차고 남은 좁은 빈자리
    top = m & (a.yy < y - ry * 0.7 + (a.xx - x) * slosh)
    paint(a, top, WATER[4])
    paint(a, m & ~top & np.roll(top, 1, 0), RED[3])
    paint(a, edge(m, -1, 0) | edge(m, 0, -1), WHITE)
    paint(a, edge(m, 1, 0) | edge(m, 0, 1), ROSE[2])
    a.line([(x - rx * 0.66, y - ry * 0.1), (x - rx * 0.56, y - ry * 0.42), (x - rx * 0.36, y - ry * 0.6)], WHITE, m)
    a.stamp(x - 1, y - ry * 0.46, [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1)], GLOW)
    gauge(a, core(m), [((x + rx * 0.5, y + k * ry), (x + rx, y + k * ry)) for k in (-0.36, 0.02, 0.4)], RED[0])


def gnat_full(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f * 2
        leaf_wing(a, (26, 15 + b), ((36, 3), (44, 8))[f], 2.8, WING[:3])
        leaf_wing(a, (28, 16 + b), ((46, 7), (46, 18))[f], 2.8)
        for q in ([(22, 34), (20, 37), (22, 40)], [(29, 35), (30, 38), (28, 41)], [(35, 33), (39, 36), (38, 39)]):
            shank(a, [(x + f, y + b * 0.5) for x, y in q], socks=(0.55,))
        lantern(a, 29 + f, 26 + b, 12.4 + f * 0.8, 11 - f * 0.4)
        waistcoat(a, 22, 18 + b, 4.4, 4.4)
        moz_head(a, 16, 12 + b, BLISS_SHUT if f else BLISS, ((-7, -2), (-2, -4)) if f else ((-4, -4), (2, -4)))
        tube(a, [(11.4, 16 + b), (7, 20 + b), (3, 25 + b)])
        brush(a, (20.4, 9.6 + b), 42, 5)
        # 부른 배를 쓰다듬는다
        shank(a, [(20, 20 + b), (15, 26 + b), (21, 29 + b - f * 2)], socks=(0.4,))
    elif f == 2:
        # 출렁 뒤로 실어 두었다가 배의 무게로 밀고 나간다
        leaf_wing(a, (30, 16), (36, 3), 2.8, WING[:3])
        leaf_wing(a, (31, 17), (45, 5), 2.8)
        for q in ([(24, 34), (20, 37), (24, 40)], [(31, 36), (31, 39), (28, 41)], [(38, 34), (42, 36), (40, 40)]):
            shank(a, q, socks=(0.55,))
        lantern(a, 32, 27, 13, 11, 0.24)
        waistcoat(a, 25, 19, 4.4, 4.4)
        moz_head(a, 20, 13, BLISS_SHARP, ((-1, -5), (4, -5)))
        tube(a, [(15.4, 17.4), (10, 16), (3, 11)])
        brush(a, (24.4, 10.4), 50, 5)
        shank(a, [(23, 22), (17, 27), (10, 25)], True, socks=(0.4,))
        shank(a, [(24, 24), (18, 32), (11, 30)], socks=(0.4,))
    elif f == 3:
        leaf_wing(a, (28, 16), (29, 4), 2.8, WING[:3])
        leaf_wing(a, (30, 16), (41, 4), 2.8)
        for q in ([(27, 34), (30, 38), (36, 39)], [(35, 34), (39, 37), (45, 37)]):
            shank(a, q, socks=(0.55,))
        lantern(a, 34, 26, 12, 11, -0.26, -14)
        waistcoat(a, 24, 21, 4.4, 4.4, -40)
        moz_head(a, 18, 18, BLISS_SHARP, ((-1, -7), (3, -7)))
        shank(a, [(23, 24), (18, 30), (11, 31)], socks=(0.4,))
        tube(a, [(13, 22), (8, 25), (1.8, 28.4)], collar=0.2)
        brush(a, (21, 15), 24, 7)
    else:
        # 배가 물주머니처럼 출렁여 몸이 딸려 간다
        leaf_wing(a, (25, 16), (33, 4), 2.8, WING[:3])
        leaf_wing(a, (27, 17), (43, 9), 2.8)
        for q in ([(20, 34), (14, 36), (17, 40)], [(29, 36), (27, 39), (31, 41)], [(38, 32), (43, 35), (45, 32)]):
            shank(a, q, socks=(0.55,))
        lantern(a, 29, 27, 14, 10, 0.34, 12)
        waistcoat(a, 21, 19, 4.4, 4.4)
        moz_head(a, 17, 13, CLERK_OUCH, ((-7, -1), (5, -5)))
        tube(a, [(12.6, 17), (7, 18), (9.4, 22), (4, 23)], collar=0.2)
        shank(a, [(19, 21), (12, 26), (7, 30)], socks=(0.4,))
    a = hover(a, (4, 4, 4, 6, 4)[f])
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < FW - 1) & (a.yy > 0)
    if f == 3:
        for q in ([(4, 21), (8, 22)], [(3, 36), (7, 34)]):
            a.line(q, BRASS[3], clear)
    elif f == 4:
        def splash(c: Big) -> None:
            for x, y in ((43, 13), (3, 33), (43, 3)):
                c.cv.grid(x, y, [".r.", ".r.", "rlr", "ror", ".r."], {"r": RED[2], "o": RED[3], "l": GLOW})

        over(a, splash)
    return a


# ================================================================ 장구벌레
JELLY = [WATER[2], TEAL[2], WATER[4], FF[3]]
KID_C = {"k": INK, "w": WHITE, "p": ROSE[2], "m": RED[0], "t": ROSE[1]}
KID = [
    ".kkk...kkk.",
    "kwwwk.kwwwk",
    "kkkwk.kkkwk",
    "kkkwk.kkkwk",
    ".kkk...kkk.",
    "p.........p",
]
KID_SHUT = [
    "...........",
    "...........",
    ".kkk...kkk.",
    "k...k.k...k",
    "...........",
    "p.........p",
]
KID_STRAIN = [
    "...........",
    "kk.......kk",
    "..kkk.kkk..",
    "kk.......kk",
    "...........",
    "pp.......pp",
]
KID_GO = [
    "kk.......kk",
    ".kkk...kkk.",
    "kkkwk.kkkwk",
    "kkkwk.kkkwk",
    ".kkk...kkk.",
    "p.........p",
]
KID_OUCH = [
    "...........",
    "kk.......kk",
    "..kk...kk..",
    "....k.k....",
    "..kk...kk..",
    "kk.......kk",
]


def larva(a: Big, pts: Sequence[Pt], rr: Sequence[float], cuts: Sequence[float]) -> np.ndarray:
    """마디 진 맑은 몸. 가운데로 속줄이 비친다"""
    m = part(a, pts, rr, JELLY[:3], 0.16)
    _, t = along(a, pts, rr)
    gut = along(a, pts, [0.6] * len(pts))[0]
    paint(a, gut & m & (np.floor(t * 30) % 3 != 0), TEAL[1])
    for k in cuts:
        paint(a, m & (np.abs(t - k) < 0.022), WATER[2])
    paint(a, (edge(m, -1, 0) | edge(m, 0, -1)), FF[3])
    return m


def fan_tail(a: Big, x: float, y: float, deg: float) -> None:
    """꽁무니의 숨털"""
    for t in (-40, 0, 40):
        part(a, [(x, y), polar((x, y), deg + t, 4.6)], [0.9, 0.6], [WATER[3], WATER[4]])


def swim_ring(a: Big, x: float, y: float, rx: float, ry: float, rot: float = 0, near: bool | None = None, r: float = 2.6) -> None:
    """붉고 흰 물놀이 튜브. near로 몸 앞뒤를 나눠 그린다"""
    t0, t1 = (0, 360) if near is None else (180, 360) if near else (0, 180)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = []
    for t in np.linspace(t0, t1, 17):
        u, v = math.cos(math.radians(t)) * rx, -math.sin(math.radians(t)) * ry
        pts.append((x + u * c - v * s, y + u * s + v * c))
    rr = [r] * len(pts)
    m = part(a, pts, rr, [RED[1], RED[2], RED[3]], 0.1)
    _, t = along(a, pts, rr)
    n = 3 if near is not None else 6
    stripe = m & ((t * n + 0.25) % 1.0 < 0.5)
    ramp = [IV[2], IV[3], WHITE]
    for i, col in enumerate(RED[1:]):
        px = np.array(a.cv.im)
        paint(a, stripe & (px == rgba(col)).all(-1), ramp[i])


def kid_head(a: Big, x: float, y: float, rows: Sequence[str], shear: float = 0) -> None:
    """머리만 크고 솜털 두 가닥이 섰다"""
    for s, dx in ((-2, -2), (2, 2)):
        part(a, [(x + s, y - 5), (x + s + dx, y - 9)], [0.6, 0.6], [WATER[4]])
    m = blob(a, x, y, 7.4, 6.4, JELLY, bias=0.24)
    paint(a, edge(m, -1, 0) | edge(m, 0, -1), WHITE)
    face(a, x - 0.8, y + 0.4, rows, KID_C, shear)


def snorkel(a: Big, pts: Sequence[Pt]) -> None:
    """입에 문 숨대롱. 붉은 끝을 달아야 담배로 보이지 않는다"""
    rr = [1] * len(pts)
    m = part(a, pts, rr, SILVER[1:], 0.1)
    _, t = along(a, pts, rr)
    paint(a, m & (np.abs(t - 0.14) < 0.06), BRASS[2])
    paint(a, m & (t > 0.84), RED[2])


def wriggler(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        s = f * 2
        swim_ring(a, 25, 35, 9, 3, 0, False)
        larva(a, [(19, 28 + f), (27, 30 + f), (26, 36), (19, 40), (24, 43), (34, 42), (40, 38 - s * 0.5), (40 + s, 32 - s)], [4.4, 4.6, 4.4, 3.4, 2.8, 2.8, 2.6, 2], (0.16, 0.3, 0.44, 0.56, 0.68, 0.8, 0.9))
        fan_tail(a, 40 + s, 31 - s, 80 - f * 30)
        swim_ring(a, 25, 35, 9, 3.4, 0, True)
        kid_head(a, 16, 27 + f, KID_SHUT if f else KID)
        snorkel(a, [(11, 31 + f), (6.6, 32 + f), (5, 28 + f), (5, 20 + f * 2)])
    elif f == 2:
        # 몸을 용수철처럼 배배 꼬아 눌렀다
        larva(a, [(22, 33), (30, 35), (29, 38), (16, 38), (14, 41), (24, 43), (36, 43), (43, 38), (42, 29.6), (37, 26.4)], [4, 3.6, 3, 2.8, 2.8, 2.8, 2.8, 2.5, 2.2, 1.8], (0.11, 0.21, 0.31, 0.41, 0.51, 0.61, 0.71, 0.81, 0.91))
        fan_tail(a, 36.4, 26, 160)
        swim_ring(a, 23, 37, 10, 3, 0, True)
        kid_head(a, 20, 30, KID_STRAIN)
        snorkel(a, [(15, 34), (10.6, 35), (9, 31), (9, 24)])
    elif f == 3:
        # 튕겨 나가 머리로 들이받는다
        larva(a, [(14, 26), (22, 28), (30, 32), (36, 37), (42, 42)], [5, 4.4, 3.8, 3, 2], (0.2, 0.36, 0.52, 0.68, 0.84))
        fan_tail(a, 43, 42, -30)
        swim_ring(a, 26.6, 30.4, 3.2, 7.4, 28)
        kid_head(a, 11.6, 25, KID_GO)
        snorkel(a, [(8, 30), (4, 32), (2.6, 27), (3, 22)])
    else:
        # 튜브가 튀어 올라 머리에 끼었다
        larva(a, [(24, 30), (26, 36), (20, 40), (24, 43), (34, 42), (38, 37), (36, 31)], [4.6, 4.4, 3.4, 2.8, 2.8, 2.6, 2], (0.16, 0.3, 0.44, 0.58, 0.72, 0.86))
        fan_tail(a, 36, 30, 110)
        swim_ring(a, 21, 20.4, 7.2, 2.2, -10, False, 2)
        kid_head(a, 21, 29, KID_OUCH)
        swim_ring(a, 21, 20.6, 7.4, 2.2, -10, True, 2)
        snorkel(a, [(16, 32), (11, 34), (6, 30), (3, 32)])
    a = settle(a, FOOT)
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < FW - 1) & (a.yy > 0)
    if f in (0, 1):
        # 점만 찍으면 담배 연기로 보여 테를 두른 물방울로 그린다
        over(a, lambda c: c.cv.grid(3, (11, 7)[f], [".ll.", "lwhl", "lhhl", ".ll."], {"l": FF[2], "h": FF[3], "w": WHITE}))
    elif f == 2:
        for q in ([(5, 40), (3, 42)], [(46, 25), (47, 23)], [(36, 23), (37, 20)]):
            a.line(q, WHITE, clear)
    elif f == 3:
        for q in ([(34, 26), (42, 29)], [(24, 40), (31, 43)], [(1, 36), (4, 34)]):
            a.line(q, WHITE, clear)
    elif f == 4:
        a.cv.dots([(3, 23), (3, 24), (8, 25), (8, 26), (12, 21), (12, 22)], BLUE[4])
        star4(a.cv, 38, 20, BRASS[3])
    return a


# ================================================================ 등에
TAFFY = [FOX[2], BRASS[3], FIRE[4]]
HIDE = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
FLY_C = {"k": INK, "w": WHITE, "m": RED[0], "t": ROSE[1], "g": HEAL[1], "l": HEAL[2], "h": HEAL[3], "y": BRASS[3]}


def fly_eye(a: Big, x: float, y: float, rx: float, ry: float, look: Pt | None = (-1.6, 0.4), lid: float = 0) -> None:
    """크고 푸른 겹눈. 성긴 그물 무늬 위에 흰 점과 눈동자를 얹는다"""
    m = blob(a, x, y, rx, ry, [LEAF[1], HEAL[1], HEAL[2], HEAL[3]], bias=0.02)
    paint(a, core(m) & ((a.xx + a.yy) % 4 == 0) & ((a.xx - a.yy) % 4 == 0), LEAF[1])
    if look is None:
        cx, cy = a.ip(x, y)
        s = 1 if rx > 5 else -1
        # 푸른 눈에 바로 그으면 먹선이 묻힌다
        a.ell(x, y, rx * 0.72, ry * 0.72, [WHITE], clip=m)
        a.cv.dots([(cx + s * (abs(j) - 1) + k, cy + j) for j in range(-3, 4) for k in (0, 1)], INK)
        return
    a.ell(x + look[0], y + look[1], rx * 0.56, ry * 0.5, [WHITE], clip=m)
    a.cv.rect(*a.ip(x + look[0] * 1.7 - 0.5, y + look[1] - 0.6), 2, 3, INK)
    if lid:
        p = m & (a.yy < y - ry + lid)
        paint(a, p, HEAL[2])
        paint(a, p & (edge(m, -1, 0) | edge(m, 0, -1)), HEAL[3])
        paint(a, m & ~p & np.roll(p, 1, 0), INK)
        paint(a, m & (a.yy > y - ry + lid + 1) & (lid > ry), HEAL[1])


def shears(a: Big, x: float, y: float, deg: float, gape: float) -> None:
    """손잡이가 큰 엿가위. (x, y)는 두 날이 엇갈린 못"""
    for s in (-1, 1):
        tip = polar((x, y), deg + s * gape, 9)
        part(a, [(x, y), polar((x, y), deg + s * gape * 0.8, 5), tip], [1.5, 1.6, 0.8], SILVER[:3], 0.1)
        h = polar((x, y), deg + 180 + s * (gape + 14), 5)
        part(a, [polar(h, t, 2.1) for t in range(0, 361, 45)], [0.75] * 9, SILVER[:3])
        a.stamp(*h, [(0, 0), (0, 1)], INK)
    a.px([(x, y)], INK)


def fly_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    part(a, pts, [1.5] * len(pts), HAIR[1:3] if far else HAIR[1:])
    blob(a, *pts[-1], 2.1, 2, HAIR[1:3] if far else HAIR[1:], bias=0.2)


def fly_body(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """두툼한 줄무늬 배"""
    m = part(a, pts, rr, HIDE, 0.1)
    _, t = along(a, pts, rr)
    for i, c in enumerate(HIDE):
        src = (np.array(a.cv.im) == rgba(c)).all(-1)
        paint(a, m & src & ((t * 3.4 + 0.1) % 1.0 < 0.4) & (t > 0.2), [PAPER[0], PAPER[1], PAPER[2], PAPER[3]][i])


def tray(a: Big, x: float, y: float, rot: float = 0, full: bool = True) -> None:
    """목에 건 엿판. 가래엿이 놓였다"""
    a.pose(rot, (0, 0), (x, y))
    # 위에서 내려다본 판. 가래엿 사이에 먹선을 넣으면 뭉개져 나무 빛으로 가른다
    m = slab(a, [(-9, -5.4), (9, -5.4), (10, -2), (-10, -2)], [LACQ[1]], 2)
    if full:
        for i in (-7, -3, 1, 5):
            a.poly([(i, -5), (i + 2, -5), (i + 2, -2), (i, -2)], FIRE[4])
            a.line([(i, -5), (i, -2)], WHITE, m)
    slab(a, [(-10, -1.6), (10, -1.6), (9, 2), (-9, 2)], [LACQ[2], LACQ[3], LACQ[4]], 2)
    a.pose()


def fly_head(a: Big, x: float, y: float, mood: str) -> None:
    """겹눈이 얼굴의 거의 다다"""
    for s in (-1, 1):
        part(a, [(x + s, y - 5), (x + s * 2, y - 8), (x + s * 5, y - 10)], [0.8, 0.7, 0.8], HAIR[2:])
    blob(a, x, y + 1, 8, 7.4, HAIR[1:], bias=0.1)
    if mood == "bite":
        m = blob(a, x - 4, y + 7, 6, 5, [RED[0]])
        a.ell(x - 3, y + 10, 4, 2.4, [ROSE[1]], clip=m)
        a.line([(x - 8, y + 4), (x + 1, y + 4)], WHITE, m)
    else:
        blob(a, x - 3, y + 6.8, 5.4, 3.4, PAPER[1:], bias=0.4)
    lid = {"sly": 3, "shut": 7, "bite": 0, "ouch": 0, "keen": 2}[mood]
    look = None if mood == "ouch" else (-1.6, 0.8)
    fly_eye(a, x + 4.6, y - 1.6, 5.6, 6, look, lid)
    fly_eye(a, x - 5.4, y - 1.2, 4.6, 5.6, look, lid)
    if mood in ("sly", "shut", "keen"):
        a.grid(x - 7, y + 6, ["k......k", ".kkkkkk.", "..mmm..."], FLY_C)
    elif mood == "ouch":
        blob(a, x - 3, y + 7, 2.4, 1.6, [RED[0]])


def goo(a: Big, pts: Sequence[Pt], r: float = 1) -> None:
    """늘어진 엿 한 가닥. 끝에 방울이 맺힌다"""
    part(a, pts, [r] * (len(pts) - 1) + [r * 1.6], TAFFY, 0.1)


def horsefly(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        leaf_wing(a, (33, 17 + b), ((42, 3), (46, 10))[f], 4, WING[:3])
        leaf_wing(a, (34, 19 + b), ((46, 11), (45, 24))[f], 4)
        fly_body(a, [(31, 23 + b), (36, 27 + b), (41, 32 + b)], [6.4, 6.8, 3.4])
        fly_arm(a, [(22, 25 + b), (14, 27 + b), (8, 22 + b)], True)
        shears(a, 7, 15 + b, 98, 16 + f * 14)
        fly_head(a, 25, 12 + b, "shut" if f else "sly")
        # 어깨끈
        a.line([(29, 20 + b), (30, 29 + b)], RED[2])
        tray(a, 23, 31 + b)
        fly_arm(a, [(33, 24 + b), (36, 30 + b), (31, 32 + b)])
        goo(a, [(19.4, 20 + b), (17, 22 + b), (17, 26 + b * 2)], 0.8)
    elif f == 2:
        # 엿가위를 활짝 벌려 철컥거린다
        leaf_wing(a, (34, 18), (44, 4), 4, WING[:3])
        leaf_wing(a, (35, 20), (46, 14), 4)
        fly_body(a, [(32, 24), (37, 28), (42, 32)], [6.4, 6.8, 3.4])
        fly_head(a, 27, 14, "keen")
        a.line([(31, 22), (32, 29)], RED[2])
        tray(a, 26, 32, -4)
        fly_arm(a, [(24, 27), (17, 28), (11, 23)], True)
        shears(a, 9, 16, 98, 40)
        fly_arm(a, [(34, 26), (37, 31), (32, 34)])
        goo(a, [(21.4, 22), (19, 24), (19, 28)], 0.8)
    elif f == 3:
        # 두 팔을 벌려 와락 껴안고 문다
        leaf_wing(a, (31, 16), (38, 3), 4, WING[:3])
        leaf_wing(a, (33, 18), (46, 8), 4)
        fly_body(a, [(27, 22), (34, 23), (42, 24)], [6.4, 6.8, 3.4])
        tray(a, 34, 32, 14)
        a.line([(26, 25), (28, 30)], RED[2])
        fly_arm(a, [(20, 20), (10, 21), (4, 14)], True)
        fly_head(a, 21, 15, "bite")
        fly_arm(a, [(27, 26), (18, 33), (6, 30)])
        for p, ds in (((4, 14), (100, 150)), ((6, 30), (150, 200))):
            for d in ds:
                part(a, [polar(p, d, 1.6), polar(p, d, 3.6)], [0.8, 0.7], HAIR[2:])
        goo(a, [(12, 24), (10.4, 26)], 0.8)
    else:
        # 제 엿이 얼굴과 손에 들러붙었다
        leaf_wing(a, (31, 18), (43, 4), 4, WING[:3])
        leaf_wing(a, (33, 20), (46, 15), 4)
        fly_body(a, [(28, 23), (33, 28), (36, 33)], [6.4, 6.8, 3.4])
        fly_head(a, 24, 13, "ouch")
        fly_arm(a, [(21, 25), (12, 26), (5, 19)], True)
        fly_arm(a, [(30, 25), (39, 28), (43, 21)])
        goo(a, [(15, 14), (10, 17), (5, 17)], 1.2)
        tray(a, 24, 32, -10, False)
        shears(a, 8, 28, 215, 16)
    a = hover(a, 8)
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < FW - 1) & (a.yy > 0)
    if f == 2:
        for q in ([(3, 8), (1, 6)], [(16, 4), (18, 2)], [(3, 16), (1, 17)]):
            a.line(q, WHITE, clear)
    elif f == 3:
        for q in ([(4, 20), (2, 19)], [(4, 24), (1, 25)]):
            a.line(q, WHITE, clear)
    elif f == 4:
        star4(a.cv, 6, 6, BRASS[3])
        star4(a.cv, 13, 3, BRASS[3])
    return a


# ================================================================ 잠자리
SKY = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
MOSS = [LEAF[2], LEAF[3], LEAF[4], BRASS[3]]
RUN_C = {"k": INK, "w": WHITE, "t": ROSE[1], "m": RED[0], "l": BRASS[3]}
RUNNER = [
    ".kkkk.kkkk.",
    "kwwwwkwwwwk",
    "kkkwwkkkwwk",
    "kkkwwkkkwwk",
    ".kkkk.kkkk.",
    "...........",
    ".kwwwwwk...",
    "..kkkkk....",
]
RUNNER_SHUT = [
    "...........",
    ".llll.llll.",
    "lllllllllll",
    "kkkkk.kkkkk",
    ".k..k.k..k.",
    "...........",
    ".kwwwwwk...",
    "..kkkkk....",
]
RUNNER_KEEN = [
    "kkk.....kkk",
    "kwwkk.kkwwk",
    "kkkwwkkkwwk",
    "kkkwwkkkwwk",
    ".kkkk.kkkk.",
    "...........",
    ".kwkwkwk...",
    "..kkkkk....",
]
RUNNER_OUCH = [
    ".kkkk.kkkk.",
    "kwkwkkkwkwk",
    "kwwkwkwkwwk",
    "kwkwkkkwkwk",
    ".kkkk.kkkk.",
    "..kkkk.....",
    ".kmttmk....",
    "..kkkk.....",
]


def pennant(a: Big, foot: Pt, top: Pt, tip: Pt, wave: float = 0) -> None:
    """등에 꽂은 붉은 삼각 깃발"""
    part(a, [foot, top], [0.8, 0.8], [DIRT[3], DIRT[5]])
    low = (foot[0] + (top[0] - foot[0]) * 0.42, foot[1] + (top[1] - foot[1]) * 0.42)
    mid = ((top[0] + tip[0]) / 2, (top[1] + tip[1]) / 2 - wave)
    mid2 = ((low[0] + tip[0]) / 2, (low[1] + tip[1]) / 2 - wave)
    m = slab(a, [top, mid, tip, mid2, low], RED[1:], 3)
    paint(a, edge(m, 0, 1) & (a.xx < tip[0] - 1), BRASS[3])


def long_tail(a: Big, pts: Sequence[Pt], r: float = 2.4) -> None:
    rr = [r * 1.2] + [r] * (len(pts) - 2) + [r * 0.9]
    m = part(a, pts, rr, SKY, 0.06)
    _, t = along(a, pts, rr)
    for k in (0.24, 0.42, 0.6, 0.78):
        paint(a, m & (np.abs(t - k) < 0.025), BLUE[0])
    paint(a, m & (t > 0.9), BRASS[2])


def visor(a: Big, x: float, y: float, rot: float = 0) -> None:
    """이마의 바람막이. 놋쇠 테를 두른 맑은 판"""
    a.pose(rot, (0, 0), (x, y))
    m = slab(a, [(-5, 1), (-10, -4), (-9, -7.4), (-2, -6), (3, -1)], [FF[1], FF[2]], 3, False, 0.3)
    paint(a, edge(m, -1, 0) | edge(m, 0, -1) | edge(m, 1, 0) | edge(m, 0, 1), BRASS[3])
    a.line([(-6.4, -5), (-2.4, -1)], WHITE, core(m))
    # 뒤통수로 돌려 맨 가죽 끈
    part(a, [(-6, 1), (0, -0.6), (6.6, 2.6)], [1, 1, 1], LACQ[2:])
    blob(a, -5, 0.8, 1.4, 1.4, BRASS[2:])
    a.pose()


def run_head(a: Big, x: float, y: float, rows: Sequence[str], shield: tuple[float, float, float] = (0, -5, 0)) -> None:
    blob(a, x, y, 7, 6.6, MOSS, bias=0.08)
    face(a, x + 0.2, y + 1, rows, RUN_C)
    visor(a, x + shield[0], y + shield[1] - 0.8, shield[2])


def spotted(a: Big, root: Pt, tip: Pt, w: float = 3.6, far: bool = False) -> None:
    """잠자리 날개. 끝에 짙은 점이 박혔다"""
    leaf_wing(a, root, tip, w, WING[:3] if far else WING)
    x, y = root[0] + (tip[0] - root[0]) * 0.82, root[1] + (tip[1] - root[1]) * 0.82
    a.ell(x, y, 1.5, 1.5, [FOX[1]])


def twig(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    part(a, pts, [1] * len(pts), LEAF[1:3] if far else MOSS[1:3])


def dragonfly(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 위아래 날개를 벌려 긴 꼬리가 사이로 드러나게 한다
        spotted(a, (22, 19 + b), ((29, 2), (35, 4))[f], 3.4, True)
        spotted(a, (25, 19 + b), ((41, 3), (45, 9))[f], 3.2)
        long_tail(a, [(22, 23 + b), (30, 24 + b), (38, 22 + b), (45, 18 + b * 3)])
        pennant(a, (22, 20 + b), (20, 5 + b), (36, 8 + b * 4), 1 - f * 3)
        blob(a, 20, 22 + b, 5.6, 5, MOSS, bias=0.1)
        spotted(a, (21, 26 + b), ((27, 36), (30, 36))[f], 2.8, True)
        spotted(a, (23, 26 + b), ((40, 35.6), (43, 33))[f], 3)
        twig(a, [(20, 26 + b), (19, 31 + b), (15, 35 + b)], True)
        twig(a, [(17, 26 + b), (12, 31 + b), (5, 30 + b - f * 3)])
        run_head(a, 11, 18 + b, RUNNER_SHUT if f else RUNNER)
    elif f == 2:
        # 꽁무니를 말아 넣고 뒤로 물러나 튀어 나갈 때를 잰다
        spotted(a, (31, 18), (35, 2), 3.4, True)
        spotted(a, (33, 19), (46, 7), 3.4)
        long_tail(a, [(32, 23), (41, 25), (42, 32), (35, 34), (27, 33)])
        pennant(a, (31, 20), (27, 5), (42, 11), -1)
        blob(a, 30, 22, 6, 5.2, MOSS, bias=0.1)
        spotted(a, (33, 23), (46, 24), 3)
        twig(a, [(29, 26), (24, 32), (19, 33)], True)
        twig(a, [(26, 25), (22, 30), (16, 28)])
        run_head(a, 21, 18, RUNNER_KEEN, (0, -4.6, 6))
    elif f == 3:
        # 화살처럼 곧게 지나간다
        spotted(a, (22, 19), (36, 9), 3, True)
        spotted(a, (25, 21), (44, 14), 3)
        long_tail(a, [(21, 23), (30, 23), (38, 23), (45.6, 22)])
        pennant(a, (20, 20), (22, 6), (43, 4), 2)
        blob(a, 19, 22, 6.4, 5, MOSS, bias=0.1)
        spotted(a, (24, 25), (42, 33), 3)
        twig(a, [(18, 26), (23, 31), (29, 31)], True)
        twig(a, [(14, 25), (8, 29), (2, 27)])
        run_head(a, 11, 19, RUNNER_KEEN, (0, -5, -6))
    else:
        # 제 깃발이 얼굴에 감겨 한쪽 눈을 가렸다
        spotted(a, (26, 18), (27, 2), 3.4, True)
        spotted(a, (28, 19), (42, 6), 3.4)
        long_tail(a, [(26, 23), (33, 28), (40, 26), (42, 20), (45, 22)])
        blob(a, 24, 22, 6, 5.4, MOSS, bias=0.1)
        spotted(a, (26, 25), (37, 35), 3)
        twig(a, [(25, 27), (24, 32), (19, 35)], True)
        twig(a, [(21, 26), (16, 32), (10, 30)])
        run_head(a, 15, 18, RUNNER_OUCH, (-1, -6, -14))
        m = slab(a, [(15, 21), (15, 14), (19, 10), (26, 10), (26, 20), (20, 22), (18, 27)], RED[1:], 4)
        a.line([(18, 20), (24, 14)], RED[1], core(m))
        part(a, [(25, 8), (28, 21)], [0.8, 0.8], [DIRT[3], DIRT[5]])
    a = hover(a, (8, 8, 8, 9, 8)[f])
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < FW - 1) & (a.yy > 0)
    if f == 3:
        for q in ([(35, 35), (45, 35)], [(41, 9), (46, 9)], [(43, 29), (46, 29)]):
            a.line(q, WHITE, clear)
    elif f == 2:
        for q in ([(8, 30), (4, 30)], [(10, 35), (6, 36)]):
            a.line(q, WHITE, clear)
    elif f == 4:
        star4(a.cv, 4, 26, BRASS[3])
        star4(a.cv, 45, 12, BRASS[3])
    return a


# ================================================================ 왕 피 부자
FACE = [NIGHT[3], NIGHT[4], STEEL[3], STEEL[4]]
SILK = [RED[0], RED[1], ROSE[1], ROSE[2]]  # 석류빛 비단. 배에 찬 즙보다 분홍빛이 돌아 서로 갈린다
VEST = [LEAF[0], LEAF[1], LEAF[2], LEAF[3]]
JACKET = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
JACKET_FAR = [BRASS[0], BRASS[1], BRASS[2]]
FUR = [IV[1], IV[2], IV[3], WHITE]
CAP = [P["purple"][0], P["purple"][1], P["purple"][2], P["purple"][3]]
COVER = [DIRT[2], DIRT[3], PAPER[1], PAPER[2]]
LADY_C = {"k": INK, "w": WHITE, "l": ROSE[1], "h": ROSE[2], "b": BLUE[4]}

# 눈은 왼쪽 눈의 꼴이다. 오른쪽 눈은 속눈썹이 바깥을 보게 뒤집는다
EYES = {
    "sly": [
        "...hhhhhh..",
        "..hllllllh.",
        ".kkkkkkkkkl",
        "kkwkkkwwkkk",
        "k.wkkkwwwk.",
        "k.wwkkwwk..",
        "...kkkkk...",
    ],
    "smile": [
        "...........",
        "...hhhhh...",
        "..hkkkkkh..",
        ".kkkkkkkkk.",
        "kkk.....kkk",
        "kk.......kk",
        "k..........",
    ],
    "sharp": [
        "..hhhhhhh..",
        ".hllllllllh",
        "kkkkkkkkkkk",
        "k.kkkwwwwkk",
        "k.kkkwwwwk.",
        "...wwwwwk..",
        "....kkkk...",
    ],
    "tight": [
        "kk.........",
        "kkkk.......",
        "..kkkk.....",
        "....kkkkk..",
        "..kkkk.....",
        "kkkk.......",
        "kk.........",
    ],
    "panic": [
        "...kkkkk...",
        ".kkwwwwwkk.",
        ".kwwwwwwwk.",
        "kwwwwwwwwwk",
        "kwwwkkwwwwk",
        "kwwwkkwwwwk",
        "kwwwwwwwwwk",
        ".kwwwwwwwk.",
        ".kkwwwwwkk.",
        "...kkkkk...",
    ],
}


def rich_eye(a: Big, x: float, y: float, mood: str, right: bool) -> None:
    rows = EYES[mood]
    # 곁눈질하는 눈동자까지 뒤집히면 사시가 되므로 눈동자가 있는 눈은 속눈썹만 옮긴다
    if right and mood in ("smile", "tight"):
        rows = [r[::-1] for r in rows]
    elif right and mood != "panic":
        rows = ["." + r[1:-1] + "k" if r[0] == "k" else r for r in rows]
    face(a, x, y, rows, LADY_C)


def straw(a: Big, pts: Sequence[Pt], r: float = 1.6, joints: Sequence[float] = (), pleat: float | None = None) -> None:
    """은 빨대. joints는 놋쇠 고리, pleat는 구부러지는 주름의 자리"""
    rr = [r] * (len(pts) - 1) + [r * 0.7]
    m = part(a, pts, rr, SILVER, 0.08)
    _, t = along(a, pts, rr)
    for k in joints:
        paint(a, m & (np.abs(t - k) < 0.022), BRASS[2])
        paint(a, m & (np.abs(t - k - 0.03) < 0.012), BRASS[3])
    if pleat is not None:
        for i in range(-2, 3):
            paint(a, m & (np.abs(t - pleat - i * 0.055) < 0.014), STEEL[1])


def rich_head(a: Big, x: float, y: float, mood: str, horns: str = "up", rot: float = 0) -> None:
    """조바위를 쓴 모기 마님. 대롱은 따로 그린다"""
    keep = a.ang, a.piv, a.off
    base = a.at(x, y)
    a.pose(rot + math.degrees(keep[0]), (0, 0), base)
    shape = {
        "up": ([(-7, -15), (-13, -23), (-22, -27), (-30, -24)], [(5, -17), (9, -25), (16, -29), (24, -27)]),
        "sway": ([(-7, -15), (-15, -22), (-25, -23), (-32, -17)], [(3, -17), (8, -25), (17, -28), (25, -23)]),
        "back": ([(-5, -16), (-3, -25), (5, -30), (14, -30)], [(5, -16), (11, -24), (20, -27), (29, -24)]),
        "shock": ([(-7, -15), (-13, -21), (-21, -19), (-25, -27)], [(7, -17), (13, -24), (19, -21), (25, -29)]),
        "limp": ([(-7, -15), (-17, -20), (-26, -14), (-27, -3)], [(4, -17), (14, -23), (25, -17), (27, -5)]),
    }[horns]
    for i, q in enumerate(shape):
        rr = [1.2] * len(q)
        m = part(a, q, rr, MOZ[1:] if i else MOZ[:3])
        _, t = along(a, q, rr)
        for k in (0.45, 0.72):
            paint(a, m & (np.abs(t - k) < 0.05), IV[3])
        blob(a, *q[-1], 2.2, 2.2, BRASS[1:], bias=0.1)
    m = blob(a, 0, 0, 17, 14.6, FACE, bias=0.2)
    for s, x0 in ((-1, -13), (1, 10)):
        a.ell(x0, 7.4, 3, 2, [ROSE[2]], clip=m)
    # 조바위. 이마 위만 덮고 뺨 쪽으로 내려온다
    c = a.puff(a.shape([(-17, -5), (-16, -13), (-8, -20), (3, -21.6), (13, -18), (18.6, -9), (19.6, 2), (15.4, 8), (13, 0), (8, -7), (-2, -9.4), (-11, -8)]), CAP, 9, sep=INK, full=True, bias=0.02)
    for px, py in ((-9, -14), (2, -16), (11, -12), (16, -2)):
        cx, cy = a.ip(px, py)
        a.cv.dots([(cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)], BRASS[2])
        a.cv.px(cx, cy, BRASS[3])
    a.limb([(-17, -4), (-11, -7), (-2, -8.6), (8, -6), (13, 1), (14.6, 8.4)], [2.4] * 6, FUR, sep=INK, full=True, bias=0.12, fur=(0.16, 14))
    # 이마의 옥과 산호 술
    blob(a, -3, -8.6, 2.8, 2.8, [TEAL[1], TEAL[2], TEAL[3]], bias=0.14)
    part(a, [(3, -21), (3, -24)], [1.2, 1.2], BRASS[2:])
    blob(a, 3, -25, 2.8, 2.4, RED[1:], bias=0.1)
    if mood == "sharp":
        dy = 1
    else:
        dy = 0
    rich_eye(a, -9.6, 0.4 + dy, mood, False)
    rich_eye(a, 3.6, 0.2 + dy, mood, True)
    if mood == "panic":
        a.limb([(13.6, 9), (14, 13)], [1, 1.9], [BLUE[3], BLUE[4]], sep=INK, full=True)
        blob(a, -2, 11, 2.6, 1.8, [RED[0]])
    elif mood == "tight":
        blob(a, -1.6, 10.6, 3, 2.2, [RED[0]])
    else:
        a.line([tuple(q) for q in spline([(-2, 11.6), (2, 11), (7, 7.4)], 10)], INK)
    # 살빛 주둥이. 이것 없이 은 대롱만 꽂으면 담배를 문 것으로 보인다
    part(a, [(-6.4, 9.6), (-12, 11.4), (-17.4, 13.4)], [3.9, 3, 2], FACE, 0.1)
    a.ang, a.piv, a.off = keep


def rich_hand(a: Big, x: float, y: float, degs: Sequence[float], far: bool = False, ln: float = 9) -> None:
    """손가락마다 보석 반지를 꼈다"""
    c = FACE[:2] if far else FACE[:3]
    gems = (RED[3], TEAL[3], WHITE, BLUE[4])
    for i, d in enumerate(degs):
        part(a, [(x, y), polar((x, y), d, ln * 0.6), polar((x, y), d, ln)], [1.8, 1.7, 1.3], c, 0.1)
    blob(a, x, y, 3.9, 3.6, c, bias=0.1)
    for i, d in enumerate(degs):
        q = polar((x, y), d, ln * 0.62)
        u = math.radians(d + 90)
        for k in (-1.4, -0.7, 0, 0.7, 1.4):
            a.px([(q[0] + math.cos(u) * k, q[1] - math.sin(u) * k)], BRASS[3] if k < 0.6 else BRASS[2])
        a.px([q], gems[i % 4])


def rich_grip(a: Big, x: float, y: float, deg: float, far: bool = False, thumb: float = 62) -> None:
    """가지런히 모아 짚은 손. 손가락을 벌리면 작은 화면에서 뭉개진다"""
    c = FACE[:2] if far else FACE[:3]
    u = math.radians(deg)
    ux, uy = math.cos(u), -math.sin(u)
    part(a, [(x, y), polar((x, y), deg + thumb, 7)], [2, 1.5], c, 0.1)
    roots = [(x - uy * k, y + ux * k) for k in (-3.6, 0, 3.6)]
    for (fx, fy), ln in zip(roots, (8, 9.4, 8)):
        part(a, [(fx, fy), (fx + ux * ln, fy + uy * ln)], [1.5, 1.4], c, 0.1)
    blob(a, x, y, 4.6, 4.6, c, bias=0.1)
    for (fx, fy), gem in zip(roots, (RED[3], TEAL[3], WHITE)):
        qx, qy = fx + ux * 6, fy + uy * 6
        a.line([(qx + uy * 1.2, qy - ux * 1.2), (qx - uy * 1.2, qy + ux * 1.2)], BRASS[3])
        a.px([(qx, qy)], gem)


def rich_sleeve(a: Big, sh: Pt, el: Pt, wr: Pt, far: bool = False) -> None:
    """통통한 비단 소매와 털 끝동"""
    m = part(a, [sh, el, wr], [6, 7, 5], JACKET_FAR if far else JACKET, 0)
    ux, uy = wr[0] - el[0], wr[1] - el[1]
    n = math.hypot(ux, uy) or 1
    ux, uy = ux / n, uy / n
    a.fold([(el[0] - uy * 4, el[1] + ux * 4), (el[0] + ux * 5, el[1] + uy * 5)], m, JACKET, 1)
    a.limb([(wr[0] - uy * 4.4, wr[1] + ux * 4.4), (wr[0] + uy * 4.4, wr[1] - ux * 4.4)], [2.6, 2.6], FUR[:3] if far else FUR, sep=INK, full=True, bias=0.1, fur=(0.16, 4))


def jar(a: Big, x: float, y: float, rx: float, ry: float, full: bool, slosh: float = 0) -> None:
    """유리항아리 배. 눈금이 있어 얼마나 거두었는지 보인다"""
    # 반지름이 꼭 떨어지면 양옆에 한 점이 삐져나온다
    m = blob(a, x, y, rx - 0.3, ry, [WATER[3], WATER[4], WATER[4], FF[3]], bias=0.12)
    inner = core(core(m))
    if full:
        top = y - ry * 0.66
        surf = top + (a.xx - x) * slosh
        juice = inner & (a.yy > surf)
        lay = Big(a.w, a.h)
        lay.ell(x, y + 1, rx - 1, ry - 1, [RED[0], RED[1], RED[2], RED[3]], bias=0.1)
        px = np.array(lay.cv.im)
        for c in RED:
            paint(a, juice & (px == rgba(c)).all(-1), c)
        # 등불처럼 속에서 비치는 빛
        a.ell(x - rx * 0.2, y + ry * 0.08, rx * 0.44, ry * 0.4, [RED[2], RED[3]], clip=juice, bias=0.1)
        half = rx * 0.7
        lens = inner & (np.hypot((a.xx - x) / half, (a.yy - surf) / 3.4) <= 1)
        paint(a, lens, RED[3])
        paint(a, lens & (np.hypot((a.xx - x + 2) / (half * 0.8), (a.yy - surf) / 2) <= 1), ROSE[2])
        for bx, by, r in ((0.3, -0.2, 2), (0.05, 0.24, 1.5), (-0.44, 0.28, 1.4), (0.46, 0.1, 1.2)):
            cx, cy = x + bx * rx, y + by * ry
            a.ell(cx, cy, r, r, [ROSE[2]], clip=juice)
            a.px([(cx - 0.6, cy - 0.6)], GLOW)
    else:
        # 뒤쪽 치마허리가 유리 너머로 비친다
        back = [(x + math.cos(t) * rx * 0.92, y + ry * 0.36 - math.sin(t) * ry * 0.28) for t in np.linspace(0, math.pi, 7)]
        a.limb(back, [1.1] * 7, [WATER[3]], clip=inner)
        # 바닥에 조금 남은 즙
        lens = inner & (np.hypot((a.xx - x) / (rx * 0.6), (a.yy - (y + ry * 0.62 + (a.xx - x) * slosh)) / 4.4) <= 1)
        paint(a, lens, RED[2])
        paint(a, lens & (a.yy < y + ry * 0.58 + (a.xx - x) * slosh), RED[3])
    paint(a, edge(m, -1, 0) | edge(m, 0, -1), WHITE)
    paint(a, edge(m, 1, 0) | edge(m, 0, 1), FF[2] if not full else ROSE[2])
    # 눈금
    for i, k in enumerate((-0.44, -0.26, -0.08, 0.1, 0.28)):
        x1 = x + rx * math.sqrt(max(0, 1 - k * k)) - 3
        a.line([(x1 - (6 if i % 2 else 10), y + k * ry), (x1, y + k * ry)], RED[0] if full else WATER[1], inner)
    # 유리의 윤기
    arc = [(x + math.cos(math.radians(t)) * rx * 0.76, y - math.sin(math.radians(t)) * ry * 0.76) for t in (196, 176, 156, 138)]
    a.limb(arc, [1, 1.9, 1.9, 1], [WHITE], clip=inner)
    a.limb([(x + math.cos(math.radians(t)) * rx * 0.76, y - math.sin(math.radians(t)) * ry * 0.76) for t in (126, 118)], [1.2, 1.2], [WHITE], clip=inner)


def gown(a: Big, x: float, y: float, rx: float, ry: float, hw: float, base: float, sway: float = 0) -> None:
    """배 밑을 받쳐 두른 치마. 위쪽 선이 배를 따라 휜다"""
    top = [(x - rx * 0.93, y + ry * 0.4), (x - rx * 0.7, y + ry * 0.68), (x - rx * 0.28, y + ry * 0.84), (x + rx * 0.28, y + ry * 0.84), (x + rx * 0.7, y + ry * 0.68), (x + rx * 0.93, y + ry * 0.4)]
    n = 6
    hem = [(x + hw * (1 - 2 * i / (n * 2)) + sway, base - 2.4 + 2.6 * (1 - (1 - i / n) ** 2) + (1.4 if i % 2 else -0.8)) for i in range(n * 2 + 1)]
    mid = y + ry * 0.4 + (base - y - ry * 0.4) * 0.5
    m = a.puff(a.shape([*top, (x + (rx + hw) / 2 + sway * 0.4, mid), *hem, (x - (rx + hw) / 2 + sway * 0.4, mid)], True, 5), SILK, 11, sep=INK, full=True, bias=0)
    for i in range(1, n * 2, 2):
        u = i / n - 1
        yt = y + ry * (0.86 - 0.44 * u * u)
        a.fold([(x + u * rx * 0.86, yt + 2), (x + u * (rx + hw) * 0.5 + sway * 0.4, (yt + base) / 2 + 2), (x + u * hw * 0.98 + sway, base)], m, SILK, 1.5)
    # 밑단의 금박 띠
    a.limb([(p[0], p[1] - 5) for p in hem], [1.5] * len(hem), BRASS[1:3], sep=RED[0], full=True, clip=m)
    a.limb([(p[0], p[1] - 5.4) for p in hem], [0.6] * len(hem), [BRASS[3]], clip=m)
    for i in range(2, n * 2 - 1, 2):
        u = i / n - 1
        cx, cy = a.ip(x + u * (rx + hw) * 0.53 + sway * 0.6, y + ry * (0.86 - 0.44 * u * u) + (base - y - ry * 0.86) * 0.46)
        a.cv.dots([(cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)], BRASS[3])
        a.cv.px(cx, cy, RED[2])
    a.limb(top, [2] * len(top), BRASS[1:], sep=INK, full=True, bias=0.1)


def fur_vest(a: Big, x: float, y: float, low: float = 14, w: float = 18) -> None:
    """털 달린 배자. (x, y)는 목 아래"""
    m = a.puff(a.shape([(x - w * 0.6, y - 6), (x + w * 0.6, y - 6), (x + w, y + 1), (x + w * 0.9, y + low), (x, y + low + 3), (x - w * 0.9, y + low), (x - w, y + 1)]), VEST, 8, sep=INK, full=True, bias=0.06)
    # 금실 무늬
    for px, py in ((x - 10, y + 5), (x + 10, y + 4)):
        cx, cy = a.ip(px, py)
        a.cv.dots([(cx - 2, cy), (cx + 2, cy), (cx, cy - 2), (cx, cy + 2), (cx - 1, cy - 1), (cx + 1, cy + 1), (cx + 1, cy - 1), (cx - 1, cy + 1)], BRASS[2])
    a.limb([(x - 2, y - 4), (x - 3, y + low + 1)], [2.4, 2.4], FUR, sep=INK, full=True, bias=0.1, fur=(0.16, 5), clip=m)
    a.limb([(x - w * 0.94, y + low - 0.6), (x - w * 0.4, y + low + 2), (x + w * 0.4, y + low + 2), (x + w * 0.94, y + low - 0.6)], [2.8] * 4, FUR, sep=INK, full=True, bias=0.12, fur=(0.14, 11))
    # 호박 단추
    blob(a, x - 2.4, y + 4, 2.3, 2.1, FIRE[1:4], bias=0.1)


def scarf_fur(a: Big, x: float, y: float) -> None:
    a.limb([(x - 14, y - 2), (x - 6, y + 2.4), (x + 6, y + 2.4), (x + 14, y - 2)], [3.4, 4, 4, 3.4], FUR, sep=INK, full=True, bias=0.12, fur=(0.12, 9))


def ledger(a: Big, x: float, y: float, rot: float = 0) -> None:
    """두꺼운 장부. 누런 표지에 붉은 실로 꿰맸다"""
    a.pose(rot, (0, 0), (x, y))
    m = slab(a, [(-13, -10), (8, -14), (8, 14), (-13, 17)], FUR[:3], 2)
    for k in range(-12, -7, 2):
        a.line([(k, -9), (k, 16)], IV[1], m)
    c = slab(a, [(-7, -14), (12, -14), (12, 14), (-7, 14)], COVER, 4)
    slab(a, [(-4, -11), (1, -11), (1, 0), (-4, 0)], [IV[2], IV[3]], 2)
    a.stamp(-2, -8, [(0, 0), (0, 2), (0, 4)], RED[2])
    a.line([(8, -14), (8, 14)], RED[2], c)
    for k in (-10, -4, 2, 8):
        a.line([(8, k), (12, k)], RED[2], c)
    a.pose()


def open_book(a: Big, x: float, y: float, rot: float = 0, k: float = 1) -> None:
    """펼친 장부. 글자 대신 줄과 붉은 셈표만 있다"""
    a.pose(rot, (0, 0), (x, y))
    slab(a, [(-18 * k, -9 * k), (0, -6 * k), (18 * k, -9 * k), (18 * k, 11 * k), (0, 14 * k), (-18 * k, 11 * k)], COVER, 3)
    for s in (-1, 1):
        m = slab(a, [(0, -7 * k), (s * 9 * k, -10.4 * k), (s * 16 * k, -9.6 * k), (s * 16 * k, 8.6 * k), (s * 9 * k, 8 * k), (0, 11.4 * k)], [IV[2], IV[3], WHITE], 3)
        for i in range(3):
            u = (3.4 + i * 4.4) * k
            for j in range(4):
                p = (s * u, (-5.4 + j * 3.6 - i * 0.7) * k)
                a.stamp(*p, [(0, 0), (1, 0)] if (i + j) % 3 else [(0, 0), (1, 1)], RED[2] if (i * 2 + j + (s > 0)) % 4 == 0 else HAIR[2])
        a.line([(s * 0.6, -6 * k), (s * 0.6, 11 * k)], IV[1], m)
    a.pose()


def goblet(a: Big, x: float, y: float) -> None:
    """석류즙이 찰랑이는 잔. 흰 잔에 붉은 물낯만 얹으면 버섯으로 보여 잔까지 붉게 비친다"""
    part(a, [(x, y - 3), (x, y)], [1.1, 1.1], BRASS[2:])
    m = slab(a, [(x - 4, y - 10), (x + 4, y - 10), (x + 3, y - 5), (x + 1, y - 3.4), (x - 1, y - 3.4), (x - 3, y - 5)], [RED[1], RED[2], RED[3]], 3)
    paint(a, m & (a.yy < y - 9), GLOW)
    a.line([(x - 3, y - 8), (x - 2, y - 6)], WHITE, m)


def sheet_of(a: Big, x: float, y: float, rot: float, w: float = 5.4, h: float = 7) -> None:
    """흩날리는 장부 종이 한 장"""
    a.pose(rot, (0, 0), (x, y))
    m = slab(a, [(-w, -h), (w * 0.8, -h * 0.8), (w, h), (-w * 0.7, h * 0.86)], [IV[2], IV[3], WHITE], 3)
    for i, k in enumerate((-0.45, 0.05, 0.5)):
        a.line([(-w * 0.5, h * k), (w * 0.45, h * k + 0.6)], RED[2] if i == 1 else HAIR[3], m)
    a.pose()


def wee_wings(a: Big, x: float, y: float, flick: float = 0) -> None:
    """날 수 없을 만큼 작은 날개"""
    leaf_wing(a, (x, y), (x + 17, y - 18 + flick), 4.6, WING[:3])
    leaf_wing(a, (x + 1, y + 2), (x + 23, y - 5 + flick * 1.4), 4.6)


def shoes(a: Big, x: float, y: float, gap: float = 13) -> None:
    for s in (-1, 1):
        blob(a, x + s * gap - 4, y, 6, 3.2, [LEAF[1], LEAF[3], LEAF[4]], bias=0.1)
        blob(a, x + s * gap - 8.4, y - 1, 1.6, 1.5, RED[1:], bias=0.1)


def rich(name: str, full: bool) -> Big:
    a = Swift(KW, KH)
    rx, ry, by, hw = (36, 28, 83, 45) if full else (30, 25, 84, 39)
    # 찬 배는 양옆으로 불거져 팔도 그만큼 벌어진다
    w = rx - 30
    base = 121
    eye = {"idle": "sly", "breathe": "smile", "ready": "sharp", "strike": "sharp", "cast": "smile", "hurt": "tight", "drop": "panic"}[name]
    if name in ("idle", "breathe"):
        b = 0 if name == "idle" else 1
        wee_wings(a, 78, 50 + b, b * 5)
        shoes(a, 62, 122)
        ledger(a, 102 + w, 88 + b, 10)
        jar(a, 62, by + b, rx + b * 0.6, ry, full, b * 0.04)
        gown(a, 62, by + b, rx, ry, hw, base, b * 2)
        rich_sleeve(a, (46, 60 + b), (29 - w, 66 + b), (25 - w, 77 + b), True)
        fur_vest(a, 60, 57 + b, 8, 17)
        # 부른 배를 짚어 얼마나 찼는지 가늠한다
        rich_grip(a, 29 - w, 84 + b * 2, -8, True)
        rich_sleeve(a, (76, 60 + b), (99 + w * 0.7, 61 + b), (112 + w * 0.7, 74 + b))
        rich_grip(a, 113 + w * 0.7, 82 + b, 196, thumb=-62)
        scarf_fur(a, 58, 50 + b)
        rich_head(a, 54, 34 + b, eye, "sway" if b else "up")
        straw(a, [(37, 47.4 + b), (27, 50 + b), (19, 52 + b), (14 - b * 2, 61 + b)], joints=(0.03,), pleat=0.5)
    elif name == "ready":
        # 장부를 펼쳐 놓고 갚을 것을 손가락으로 짚는다
        wee_wings(a, 88, 52, 3)
        shoes(a, 74, 122)
        jar(a, 76, by, rx, ry, full)
        gown(a, 76, by, rx, ry, hw, base, -1)
        fur_vest(a, 70, 58, 8, 17)
        rich_sleeve(a, (56, 62), (42, 72), (32, 86), True)
        # 손바닥은 책 뒤에서 받치고 엄지만 앞으로 나온다
        blob(a, 28, 94, 9, 5.6, FACE[:3], bias=0.1)
        open_book(a, 26, 79, -8)
        part(a, [(24, 94), (23.4, 90), (24, 86)], [2, 1.9, 1.6], FACE[:2], 0.1)
        a.line([(22, 90), (25, 90)], BRASS[3])
        rich_sleeve(a, (87, 62), (88, 77), (66, 80))
        rich_hand(a, 58, 80, (228, 262, 295), ln=6)
        rich_hand(a, 58, 80, (174,), ln=15)
        scarf_fur(a, 68, 52)
        rich_head(a, 63, 37, eye, "back", -5)
        straw(a, [(47, 51.6), (38, 52), (30, 48), (24, 39)], joints=(0.03,), pleat=0.5)
    elif name == "strike":
        # 빨대를 창처럼 쥐고 길게 찌른다
        wee_wings(a, 94, 58, -3)
        shoes(a, 76, 122, 17)
        ledger(a, 115 + w * 0.5, 90, 14)
        jar(a, 78 + w * 0.4, by + 2, rx, ry - 1, full, -0.12)
        gown(a, 78 + w * 0.4, by + 2, rx, ry - 1, hw, base, 4)
        fur_vest(a, 70, 62, 7, 17)
        rich_sleeve(a, (86, 64), (105, 64), (116, 77))
        rich_grip(a, 118, 85, 200, thumb=-62)
        scarf_fur(a, 66, 57)
        rich_head(a, 63, 43, eye, "back", -14)
        straw(a, [(48.6, 60.4), (33, 62), (18, 63.6), (2.4, 65)], 2.4, joints=(0.02, 0.34, 0.66))
        # 손으로 빨대를 받치면 피리를 부는 것으로 보여, 아래로 뻗어 움켜쥐려는 손을 그린다
        rich_sleeve(a, (58, 70), (45, 82), (31, 80), True)
        rich_hand(a, 24, 80, (140, 168, 196, 225), True)
    elif name == "cast":
        wee_wings(a, 90, 52, -4)
        shoes(a, 72, 122)
        ledger(a, 111 - w * 0.3, 88, 10)
        jar(a, 74 - w * 0.5, by, rx, ry, full)
        gown(a, 74 - w * 0.5, by, rx, ry, hw, base)
        fur_vest(a, 69, 57, 8, 17)
        rich_sleeve(a, (55, 61), (45, 76), (33, 87), True)
        scarf_fur(a, 67, 50)
        rich_head(a, 63, 34, eye, "sway")
        straw(a, [(46, 47.4), (37, 50.4), (29, 46), (25, 36)], joints=(0.03,), pleat=0.52)
        # 고쳐 준다며 내미는 붉은 잔
        for gx in (14, 25, 36):
            goblet(a, gx, 73)
        m = blob(a, 25, 79, 22, 4.4, BRASS, bias=0.1)
        a.line([(8, 78), (24, 76), (40, 77)], BRASS[3], m)
        for gx in (19, 30):
            goblet(a, gx, 80)
        rich_hand(a, 27, 87,(62, 92, 122, 155), True, 7)
        rich_sleeve(a, (85, 60), (105 - w * 0.3, 63), (116, 77))
        rich_grip(a, 117, 85, 196, thumb=-62)
    elif name == "hurt":
        a.pose(7, (64, 122), (2, 0))
        wee_wings(a, 80, 58, 6)
        a.pose()
        shoes(a, 64, 122, 15)
        ledger(a, 107, 82, 24)
        jar(a, 66, by, rx + 1, ry - 1, full, 0.2)
        gown(a, 66, by, rx, ry, hw, base, -4)
        fur_vest(a, 67, 58, 8, 17)
        rich_sleeve(a, (83, 61), (103, 60), (114, 73))
        rich_grip(a, 116, 81, 200, thumb=-62)
        rich_sleeve(a, (52, 62), (34, 68), (20, 60), True)
        rich_hand(a, 16, 53, (45, 80, 115, 150), True)
        scarf_fur(a, 68, 52)
        rich_head(a, 67, 36, eye, "shock", 9)
        # 빨대가 꼬깃꼬깃 접혔다
        straw(a, [(48.6, 47.6), (39, 45), (42, 53), (32, 49), (34, 57), (26, 53), (25, 60)], 1.5)
    else:
        # 장부를 놓치고 주저앉아 종이를 줍는다
        y = 92 if full else 94
        wee_wings(a, 84, 64, 5)
        jar(a, 68, y, rx, ry - 2, full, 0.06)
        gown(a, 68, y, rx, ry - 2, 52, 123, 0)
        fur_vest(a, 67, 69, 7, 17)
        scarf_fur(a, 66, 62)
        rich_head(a, 62, 47, eye, "limp", -4)
        straw(a, [(46, 61.4), (39, 64),(34, 70), (35, 80)], joints=(0.03,), pleat=0.5)
        open_book(a, 23, 113, -6, 0.86)
        # 두 팔을 허우적거리며 종이를 쫓는다
        rich_sleeve(a, (53, 74), (33, 78), (18, 86), True)
        rich_hand(a, 14, 93, (215, 250, 285, 320), True)
        rich_sleeve(a, (83, 73), (102, 77), (112, 63))
        rich_hand(a, 114, 56, (45, 80, 115, 150))
    a = settle(a, KFOOT)
    flourish(a, name)
    a.cv = a.cv.shift(KSHIFT[name], 0)
    return a


def flourish(a: Big, name: str) -> None:
    """몸 밖의 움직임"""
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < KW - 1) & (a.yy > 0)
    if name == "ready":
        for d in (150, 180, 210):
            a.line([polar((10, 74), d, 3), polar((10, 74), d, 7)], BRASS[3], clear)
    elif name == "strike":
        for q in ([(6, 54), (24, 52)], [(14, 46), (30, 44)], [(4, 73), (18, 71)]):
            a.line(q, WHITE, clear)
    elif name == "cast":
        for x, y in ((8, 52), (45, 60), (18, 44)):
            star4(a.cv, x, y, RED[3], 1)
    elif name == "hurt":
        for x, y in ((12, 30), (112, 30), (34, 14)):
            star4(a.cv, x, y, BRASS[3], 2)
    elif name == "drop":
        def papers(c: Big) -> None:
            for x, y, r in ((14, 40, -24), (29, 18, 18), (97, 22, -16), (117, 34, 30), (8, 70, 14)):
                sheet_of(c, x, y, r)

        over(a, papers)


KING_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "drop")


# ================================================================ 노리개
def charm() -> Cv:
    """붉은 끈을 맨 은 대롱. 24x24"""
    a = Big(24, 24)
    # 목이 꺾이는 주름을 넣어야 대롱이 아니라 빨대로 읽힌다
    pts, rr = [(6, 21), (9, 13), (11.4, 6.4), (20, 3.4)], [1.7] * 4
    m = part(a, pts, rr, SILVER, 0.1)
    _, t = along(a, pts, rr)
    for k in (0.54, 0.62, 0.7):
        paint(a, m & (np.abs(t - k) < 0.022), STEEL[1])
    paint(a, m & (t < 0.05), BRASS[2])
    paint(a, m & (t > 0.97), STEEL[0])
    x, y = 9, 13.4
    part(a, [(x, y), (13, 17), (12.4, 20), (14.6, 21.6)], [0.9] * 4, RED[1:3])
    part(a, [(x, y), (15, 15), (17, 18), (20, 19)], [0.9] * 4, RED[2:])
    for deg in (190, 8):
        c = polar((x, y), deg, 4.4)
        part(a, [polar(c, deg + 180 + d, 2.6) for d in np.linspace(0, 360, 9)], [0.9] * 9, RED[2:], 0.1)
    blob(a, x, y, 2.1, 2.1, RED[2:], bias=0.2)
    return a.outline().cv


MOBS: dict[str, Callable[[int], Big]] = {
    "gnat": gnat,
    "gnat+1": gnat_full,
    "wriggler": wriggler,
    "horsefly": horsefly,
    "dragonfly": dragonfly,
}
# 땅에서 뜬 높이. 배가 찬 모기는 무거워 낮게 난다
AIR = {"gnat": (8, 14), "gnat+1": (4, 8), "horsefly": (8, 14), "dragonfly": (8, 14)}


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    lord = [[rich(n, full).cv for n in KING_COLS] for full in (False, True)]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet(lord, KW, KH), charm().im
    # 검사에 걸린 칸도 눈으로 보아야 하므로 미리보기를 먼저 뽑는다
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        lo, hi = AIR.get(n, (0, 0))
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, (FOOT - hi, FOOT - lo))
    for row in lord:
        for n, cv in zip(KING_COLS, row):
            inspect(f"bloodrich {n}", cv, (KFOOT, KFOOT))
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(lord[0][0].im)[:, :, 3])[0].min())
    cols = {c: i for i, c in enumerate(KING_COLS)}
    save(small, "mobs_mosquito.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_bloodrich.png", {"fw": KW, "fh": KH, "ox": 62 + KSHIFT["idle"], "oy": KFOOT + 1, "tall": KFOOT + 1 - top, "rows": [cols, cols]})


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """4배와 1배 그림, 검은 윤곽, 노리개를 밝은 바탕과 어두운 바탕에 모은다"""
    light, dark = "#606c3c", "#30281f"
    k = 3
    page = Image.new("RGBA", (big.width * k, small.height * 4 + big.height * k + big.height + 16), rgba(dark))

    def put(im: Image.Image, x: int, y: int, n: int, bg: str) -> None:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        page.paste(cell.resize((im.width * n, im.height * n), Image.Resampling.NEAREST), (x, y))

    def black(im: Image.Image) -> Image.Image:
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.paste(Image.new("RGBA", im.size, rgba(INK)), (0, 0), im.getchannel("A"))
        return out

    put(small, 0, 0, 4, light)
    put(small, 970, 0, 4, dark)
    put(icon, 1950, 10, 10, light)
    put(icon, 2200, 10, 10, dark)
    put(icon, 2460, 10, 1, light)
    put(small, 1950, 270, 1, light)
    put(small, 2200, 270, 1, dark)
    put(black(small), 1950, 520, 2, light)
    y = small.height * 4 + 8
    put(big.crop((0, 0, big.width, KH)), 0, y, k, light)
    put(big.crop((0, KH, big.width, KH * 2)), 0, y + KH * k, k, dark)
    y += big.height * k + 8
    put(big, 0, y, 1, light)
    put(big, big.width, y, 1, dark)
    put(black(big), big.width * 2, y, 1, light)
    to.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(to / "all.png")


if __name__ == "__main__":
    main()
