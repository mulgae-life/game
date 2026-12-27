"""곁 사냥터 "악어 강": 악어, 악어새, 하마, 이빨고기와 왕 강 건너 악어, 악어 눈물 노리개.

실행: python3 tools/art/den_crocriver.py [--preview 폴더]
결과: public/assets/mobs_crocriver.png/json(48x48, 다섯 칸씩 여섯 줄. 다섯째, 여섯째 줄은 수가 줄어든 이빨고기다)
      public/assets/boss_weepcroc.png/json(160x128. 첫 줄은 강가에 엎드린 모습, 둘째 줄은 누군가를 물 밑에 누른 모습)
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

from boss_kit import Big, finish, plug, polar
from den_graveyard import Quick
from mob_kit import WHITE, Pt, Ramp, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, ROCK, LEAF, GRASS = P["ivory"], P["hair"], P["dirt"], P["paper"], P["rock"], P["leaf"], P["grass"]
RED, ROSE, FOX, BRASS, SKIN = P["red"], P["rose"], P["fox"], P["brass"], P["skin"]
STEEL, BLUE, NIGHT, FF, WATER, PUR = P["steel"], P["blue"], P["night"], P["foxfire"], P["water"], P["purple"]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

LG = {
    "k": INK, "w": WHITE, "i": IV[2], "I": IV[1], "y": BRASS[3], "b": BLUE[4], "B": BLUE[3],
    "e": STEEL[4], "g": LEAF[4], "G": LEAF[2], "h": NIGHT[4], "s": STEEL[3], "n": NIGHT[2], "r": RED[1], "p": ROSE[2],
}


# ---------------------------------------------------------------- 함께 쓰는 붓
def over(a: Big, draw: Callable[[Big], object]) -> None:
    """외곽선을 두른 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    b = Big(a.w, a.h)
    draw(b)
    a.cv.paste(b.outline().cv, 0, 0)


def part(a: Big, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, bias: float = 0, **kw) -> np.ndarray:
    return a.limb(pts, rr, ramp, sep=INK, full=True, bias=bias, **kw)


def blob(a: Big, x: float, y: float, rx: float, ry: float, ramp: Ramp, rot: float = 0, bias: float = 0, **kw) -> np.ndarray:
    return a.ell(x, y, rx, ry, ramp, rot, sep=INK, full=True, bias=bias, **kw)


def slab(a: Big, pts: Sequence[Pt], ramp: Ramp, r: float = 4, smooth: bool = True, bias: float = 0) -> np.ndarray:
    return a.puff(a.shape(pts, smooth, 8), ramp, r, sep=INK, full=True, bias=bias)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선. 칸 가장자리 한 줄은 비운다"""
    inside = (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, inside)


def star(a: Big, *spots: tuple[int, int]) -> None:
    for x, y in spots:
        a.cv.grid(x, y, ["..k..", ".kyk.", "kywyk", ".kyk.", "..k.."], LG)


def drip(a: Big, *spots: tuple[int, int]) -> None:
    for x, y in spots:
        a.cv.grid(x, y, ["..k..", ".kwk.", "kwbbk", "kbbBk", ".kkk."], LG)


def bubble(a: Big, *spots: tuple[int, int, int]) -> None:
    """속이 빈 거품. n은 지름"""
    rows = {
        3: [".kkk.", "kwwsk", "kwssk", "kssbk", ".kkk."],
        2: [".kk.", "kwsk", "ksbk", ".kk."],
        5: ["..kkk..", ".kwwsk.", "kwwsssk", "kwssssk", "ksssbbk", ".ksbbk.", "..kkk.."],
    }
    for x, y, n in spots:
        a.cv.grid(x, y, rows[n], LG)


# ---------------------------------------------------------------- 악어
CROC = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
CROC_FAR = [LEAF[0], LEAF[1], LEAF[2]]
CREAM = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
HATS = [PAPER[0], PAPER[2], BRASS[3], P["fire"][4]]
VEST = [IV[1], IV[2], IV[3], WHITE]
WOOD = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]

C_EYE = [
    ".kkkk.kkkkk.",
    "kggggkgggggk",
    "kwwwwkwwwwwk",
    "kwkkwkwkkwwk",
    "kwkkwkwkkwwk",
    ".kkkk.kkkkk.",
]
C_SHUT = [
    ".kkkk.kkkkk.",
    "kggggkgggggk",
    "kggggkgggggk",
    "kggggkgggggk",
    "kkkkkkkkkkkk",
    ".GGGG.GGGGG.",
]
C_KEEN = [
    ".kkkk.kkkkk.",
    "kkkggkggkkkk",
    "kwwkkkkkwwwk",
    "kwkkwkwkkwwk",
    "kwwwwkwwwwwk",
    ".kkkk.kkkkk.",
]
C_SHOCK = [
    ".kkkk.kkkkk.",
    "kwwwwkwwwwwk",
    "kwwwwkwwwwwk",
    "kwwkwkwkwwwk",
    "kwwwwkwwwwwk",
    ".kkkk.kkkkk.",
]


def straw_hat(a: Big, x: float, y: float, rot: float = 0) -> None:
    """챙 넓은 밀짚모자. (x, y)는 챙 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    # 끝이 해져 올이 삐져나와야 안전모가 아니라 짚으로 보인다
    for i, d in ((-13.4, 0.8), (13.4, 0.8)):
        a.line([(x + i * 0.7, y), (x + i, y + d)], PAPER[2])
    m = blob(a, x, y, 12, 2.5, HATS, bias=0.2)
    c = slab(a, [(x - 6, y - 1), (x - 5.6, y - 4.4), (x - 3, y - 5.6), (x + 3, y - 5.6), (x + 5.6, y - 4.4), (x + 6, y - 1), (x, y - 0.2)], HATS, 4)
    # 엇갈려 엮은 짚
    paint(a, (m | c) & ((a.xx.astype(int) + 2 * a.yy.astype(int)) % 5 == 0), PAPER[1])
    a._sep(c, INK, True)
    k = (a.xx - a.at(x, y)[0]) * math.sin(-a.ang) + (a.yy - a.at(x, y)[1]) * math.cos(a.ang)
    paint(a, c & (k > -3) & (k < -0.8), RED[2])
    a.ang, a.piv, a.off = keep


def oar(a: Big, grip: Pt, deg: float, up: float, down: float) -> None:
    """짧은 노. deg 쪽이 넓적한 물갈퀴"""
    p, q = polar(grip, deg + 180, down), polar(grip, deg, up)
    part(a, [p, q], [1.2, 1.2], WOOD, 0.2)
    part(a, [p, polar(p, deg, 2)], [1.9, 1.7], [DIRT[1], DIRT[2], DIRT[3]], 0.2)
    b = polar(q, deg, 8)
    m = part(a, [polar(q, deg, -1), polar(q, deg, 3), b], [1.6, 3.2, 3.2], [DIRT[2], DIRT[3], DIRT[4], DIRT[5]], 0.1)
    a.line([q, polar(q, deg, 7)], DIRT[2], m)
    # 물에 젖은 끝
    end = polar(q, deg, 6)
    ux, uy = math.cos(math.radians(deg)), -math.sin(math.radians(deg))
    wet = (a.xx - a.at(*end)[0]) * ux + (a.yy - a.at(*end)[1]) * uy > 0
    a.tone(m & wet, [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]], -1)


def croc_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, gape: float = 0, low: float = 0, hat: tuple[float, float, float] | None = (2, -9.4, 3)) -> None:
    """몸의 절반인 턱. (x, y)는 두개골 가운데, gape는 위턱이 들리는 각도, low는 아래턱이 내려가는 각도"""
    a.pose(rot + low * -1, (x + 3, y + 4))
    jaw = part(a, [(x + 4, y + 4), (x - 6, y + 6.4), (x - 17.4, y + 6)], [4.6, 3.8, 3.4], CREAM, 0.1)
    if gape or low:
        tongue = part(a, [(x + 1, y + 3.4), (x - 7, y + 3.6), (x - 12, y + 3)], [2.6, 2, 1.6], [ROSE[0], ROSE[1], ROSE[2]], 0.1)
        for i in (-19, -15.6, -12.2, -8.8):
            a.poly([(x + i - 1.2, y + 4), (x + i + 1.4, y + 4), (x + i, y + 0.4)], WHITE)
        # 턱 사이의 입속. 두 턱을 잇는 볼
        a.pose()
        hx, hy = x + 3, y + 4
        m = a.shape([(hx + 2, hy), polar((hx, hy), 180 + low - rot, 13), polar((hx, hy), 180 + low * 0.4 - gape * 0.4 - rot, 8.4), polar((hx, hy), 180 - gape - rot, 15)], False)
        paint(a, m & ~tongue & ~jaw, RED[0])
    a.pose(rot + gape, (x + 3, y + 4))
    skull = blob(a, x + 1, y, 8.4, 7.4, CROC, bias=0.1)
    sn = a.limb([(x + 1, y + 0.6), (x - 9, y + 0.6), (x - 17, y - 0.6)], [6, 4.4, 4.2], CROC, sep=INK, full=True, bias=0.12)
    a.limb([(x + 1, y - 0.4), (x - 7, y + 0.4)], [6.4, 4], CROC, clip=skull | sn, bias=0.12)
    # 코끝의 혹과 콧구멍
    n = blob(a, x - 18.6, y - 3.6, 2.8, 2.2, CROC, bias=0.25)
    a.stamp(x - 19, y - 3.6, [(0, 0), (1, 0)], INK)
    a.line([(x - 15, y - 4), (x - 8, y - 3)], WHITE, sn & ~n)
    for i, j in ((4, 3), (6, 0), (2, 5)):
        a.stamp(x + i, y + j, [(0, 0), (1, 0)], LEAF[2])
    if gape or low:
        for i, h in ((-19.4, 4), (-15.6, 3), (-12, 3.4), (-8.4, 1.6)):
            a.poly([(x + i - 1.4, y + 3.8), (x + i + 1.4, y + 3.8), (x + i, y + 3.8 + h)], WHITE, sep=None)
    else:
        # 볼까지 올라간 웃음. 맞물린 이빨이 가득하다
        g = a.shape([(x - 21, y + 2.4), (x - 10, y + 3), (x + 1, y + 2.4), (x + 6, y - 1), (x + 7.4, y + 0.4), (x + 3, y + 6), (x - 8, y + 6.6), (x - 20.6, y + 6.4)], False)
        a._sep(g, INK, True)
        paint(a, g, WHITE)
        cx, cy = a.ip(x - 21, y + 4)
        for px in range(cx, cx + 29):
            t = abs((px - cx) % 4 - 2)
            col = np.zeros_like(g)
            yy = cy + 1 - t // 1 + (0 if px < cx + 20 else -(px - cx - 20) // 3)
            if 0 <= yy < a.h and 0 <= px < a.w:
                col[yy, px] = True
            paint(a, col & g, INK)
    face(a, x - 2, y - 4.4, eyes, LG)
    # 눈이 챙을 가르면 챙이 떠 있는 토막으로 보인다. 모자를 나중에 눌러씌운다
    if hat:
        hx, hy = a.at(x + hat[0], y + hat[1])
        a.pose()
        straw_hat(a, hx, hy, rot + gape + hat[2])
    a.pose()


def croc_tail(a: Big, pts: Sequence[Pt], ridge: Sequence[float] = ()) -> None:
    rr = np.interp(np.linspace(0, 1, len(pts)), [0, 1], [5.4, 0.8]).tolist()
    s = spline([(*p, r) for p, r in zip(pts, rr)], 16)
    # 등줄기의 톱니. 몸과 꼬리 사이가 좁으면 부스러기로 보이므로 자리를 골라 세운다
    for t in ridge:
        i = int(t * (len(s) - 1))
        (x, y, r), (x2, y2, _) = s[i], s[min(len(s) - 1, i + 3)]
        n = math.hypot(x2 - x, y2 - y) or 1
        ux, uy = (x2 - x) / n, (y2 - y) / n
        a.poly([(x - ux * 2, y - uy * 2), (x + uy * (r + 2.4), y - ux * (r + 2.4)), (x + ux * 2, y + uy * 2)], LEAF[1], sep=INK, full=True)
    part(a, pts, rr, CROC, 0.05)
    for t in (0.3, 0.5, 0.7):
        x, y, _ = s[int(t * (len(s) - 1))]
        a.stamp(x, y, [(0, 0), (1, 0)], LEAF[2])


def croc_hand(a: Big, x: float, y: float, far: bool = False, fingers: Sequence[float] = ()) -> None:
    c = CROC_FAR if far else CROC
    for d in fingers:
        part(a, [(x, y), polar((x, y), d, 4)], [1.5, 1], c, 0.1)
    blob(a, x, y, 2.8, 2.6, c, bias=0.16)


def croc_arm(a: Big, pts: Sequence[Pt], far: bool = False, fingers: Sequence[float] = ()) -> None:
    part(a, pts, [2.5, 2.3, 2][: len(pts)], CROC_FAR if far else CROC, 0.1)
    croc_hand(a, *pts[-1], far, fingers)


def croc_leg(a: Big, hip: Pt, foot: Pt, far: bool = False, lift: float = 0) -> None:
    c = CROC_FAR if far else CROC
    x, y = foot
    part(a, [hip, (x + 1, y - 3), (x, y)], [4.4, 3.2, 2.2], c, 0.05)
    part(a, [(x + 1, y), (x - 4, y + 0.4 - lift)], [2, 1.8], c, 0.15)


def croc_body(a: Big, top: Pt, low: Pt, belt: bool = True) -> None:
    m = part(a, [top, low], (6.4, 7.6), CROC, -0.05)
    (x0, y0), (x1, y1) = top, low
    # 흰 배자와 붉은 허리띠
    a.limb([(x0 - 3.4, y0 + 1), (x1 - 4, y1 - 1)], [4, 5.4], CREAM, clip=m, bias=0.12)
    vx = a.shape([(x0 - 3, y0 - 6), (x0 + 7.4, y0 - 6), (x1 + 9, y1 + 2), (x1 - 2, y1 + 3), (x0 - 2.4, y0 + 5)], False) & m
    a._sep(vx, INK, True)
    a.puff(vx, VEST, 5, bias=0.1)
    if belt:
        a.limb([(x1 - 8, y1 + 2), (x1, y1 + 4), (x1 + 8, y1 + 2)], [1.8] * 3, RED[1:], sep=INK, full=True, clip=m)


def croc(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        croc_tail(a, [(33, 37), (39, 42 - b), (44, 40 - b), (45.4, 32 - b * 2), (43 - b * 2, 26 - b)])
        croc_leg(a, (27, 37), (24, 43), True)
        croc_leg(a, (34, 38), (34, 43))
        croc_body(a, (31, 26 + b), (31, 35))
        oar(a, (25, 34 + b), 52, 21.6, 9)
        croc_head(a, 23, 17 + b * 2, C_SHUT if b else C_EYE)
        croc_arm(a, [(36, 28 + b), (34, 34 + b), (25, 33 + b)])
    elif f == 2:
        # 노를 땅에 짚고 몸을 낮춘 채 입을 떡 벌린다
        croc_tail(a, [(35, 38), (41, 42), (45, 38), (45, 30), (41, 25)])
        croc_leg(a, (28, 39), (23, 43), True)
        croc_leg(a, (37, 39), (37, 43))
        croc_body(a, (33, 31), (34, 37))
        croc_head(a, 26, 23, C_KEEN, 0, 22, 14, (3.4, -11, 0))
        oar(a, (40, 30), 90, 14, 14)
        croc_arm(a, [(36, 32), (38, 35), (40, 29)])
    elif f == 3:
        # 몸을 던져 덥석 문다
        croc_tail(a, [(35, 29), (41, 31), (45, 36), (44, 42)])
        croc_leg(a, (32, 30), (33, 38), True, -1)
        croc_body(a, (28, 22), (36, 29), False)
        croc_leg(a, (37, 31), (39, 39), False, -1)
        croc_arm(a, [(27, 26), (18, 35), (9, 40)], True, (150, 185, 220))
        croc_head(a, 25, 18, C_KEEN, 0, 30, 22, (4.4, -10.6, 0))
        croc_arm(a, [(34, 25), (30, 35), (21, 41)], False, (150, 185, 220))
    else:
        # 제 노가 입에 끼어 다물지 못한다
        croc_tail(a, [(34, 38), (40, 42), (45, 39), (46, 32), (44, 27)])
        croc_leg(a, (28, 38), (22, 42), True, 3)
        croc_leg(a, (35, 39), (35, 43))
        croc_body(a, (32, 28), (33, 36))
        croc_head(a, 26, 21, C_SHOCK, 6, 26, 20, None)
        croc_arm(a, [(36, 30), (41, 28), (43, 23)], False, (60, 100, 140))
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 3:
        # 칸이 꽉 차 빈 곳은 몸 밑뿐이다
        streak(a, [[(25, 45), (34, 45)], [(11, 45), (15, 45)]])
    elif f == 4:
        over(a, lambda c: oar(c, (11, 25), 86, 5, 9))
        over(a, lambda c: straw_hat(c, 33, 8, 22))
        drip(a, (18, 5))
        star(a, (1, 2))
    return a


# ---------------------------------------------------------------- 악어새
PLOV = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
BUFF = [FOX[2], FOX[3], SKIN[3], P["glow"][0]]
SHANK = [STEEL[1], STEEL[2], STEEL[3]]  # 더 밝으면 흰 장화로 보인다
BRUSH = [RED[1], RED[2], RED[3]]

# 검은 띠 속에 흰 동그라미를 먼저 놓아야 눈이 색안경으로 보이지 않는다
V_EYE = [
    ".wwwwww..",
    "kkkkkkkkk",
    "kwwwwkkkk",
    "kwkkwwkkk",
    "kwkkwwkkk",
    "kwwwwkkk.",
]
V_SHUT = [
    ".wwwwww..",
    "kkkkkkkkk",
    "kwwwwkkkk",
    "kwwwwwkkk",
    "kkkkkkkkk",
    "kwwwwkkk.",
]
V_MAD = [
    "ww.......",
    "kkwwwkkkk",
    "kwkkkwkkk",
    "kwwkkwkkk",
    "kwkkkwkkk",
    "kwwwwkkk.",
]
V_OUCH = [
    ".wwwwww..",
    "kwkkkwkkk",
    "kkwkwkkkk",
    "kkkwkkkkk",
    "kkwkwkkkk",
    "kwkkkwkk.",
]


def toothbrush(a: Big, p: Pt, deg: float, ln: float = 22, foam: float = 0, side: int = 1) -> None:
    """제 키만 한 칫솔. p는 자루 끝, deg 쪽이 머리다. side는 솔이 난 쪽"""
    q = polar(p, deg, ln)
    part(a, [p, q], [1.4, 1.2], BRUSH, 0.25)
    h = polar(q, deg, 6)
    n = deg + 90 * side
    # 솔을 먼저 깔고 머리판을 덮는다
    m = part(a, [polar(polar(q, deg, 0.6), n, 3), polar(h, n, 3)], [2.4, 2.4], [IV[2], WHITE], 0.2)
    ux, uy = math.cos(math.radians(deg)), -math.sin(math.radians(deg))
    t = (a.xx - a.at(*q)[0]) * ux + (a.yy - a.at(*q)[1]) * uy
    paint(a, m & (np.floor(t + 0.5).astype(int) % 3 == 0), FF[2])
    part(a, [q, h], [1.4, 1.4], BRUSH, 0.25)
    if foam:
        for i, j, r in ((0, 4, 2.4), (5, 5.4, 3), (8, 2, 2.2), (2.4, 7, 2)):
            blob(a, *polar(polar(q, deg, i), n, j), r * foam, r * foam, [FF[2], STEEL[4], WHITE], bias=0.4)


def plover_leg(a: Big, hip: Pt, foot: Pt, knee: float = 1.4, toe: float = 0) -> None:
    x, y = foot
    part(a, [hip, ((hip[0] + x) / 2 + knee, (hip[1] + y) / 2), foot], [0.8, 0.7, 0.7], SHANK, 0.3)
    part(a, [(x + 1.6, y), (x - 3.4, y - toe)], [0.9, 0.8], SHANK, 0.3)


def plover_body(a: Big, x: float, y: float, rot: float = 0) -> None:
    a.pose(rot, (x, y))
    part(a, [(x + 4, y - 1), (x + 10, y + 0.6), (x + 14, y + 0.4)], [3, 2.2, 1.2], PLOV, -0.1)
    a.stamp(x + 13, y, [(0, 0), (1, 0)], INK)
    m = blob(a, x, y, 7.6, 6.6, BUFF, bias=0.12)
    # 흰 앞자락. 주머니에 솜뭉치를 넣었다
    b = a.shape([(x - 9, y - 6), (x - 1, y - 5), (x + 1.6, y + 1), (x, y + 8), (x - 9, y + 7)], False) & m
    a._sep(b, INK, True)
    paint(a, b, IV[3])
    paint(a, b & (a.yy > a.at(x, y + 3)[1]), IV[2])
    a.pose()


def cotton(a: Big, x: float, y: float) -> None:
    for i, j, r in ((-2.4, 0.4, 2), (1.6, 0, 2.2)):
        blob(a, x + i, y + j, r, r, [IV[2], WHITE], bias=0.5)
    a.stamp(x - 3, y + 2, [(i, 0) for i in range(7)], ROSE[1])


def plover_wing(a: Big, pts: Sequence[Pt], r: float = 3.2) -> None:
    part(a, pts, [r, r * 0.9, r * 0.45], PLOV, 0.12)
    a.stamp(*pts[-1], [(0, 0), (1, 0)], WHITE)


def plover_head(a: Big, x: float, y: float, eyes: Sequence[str], open_: float = 0) -> None:
    beak = [FOX[1], FOX[2], FOX[3]]
    if open_:
        part(a, [(x - 4, y + 3), (x - 9, y + 3 + open_)], [1.7, 0.7], beak, 0.1)
    part(a, [(x - 4, y + 2), (x - 11.4, y + 2.6 - open_ * 0.5)], [2.1, 0.7], beak, 0.2)
    m = blob(a, x, y, 7, 6.4, [IV[2], IV[3], WHITE], bias=0.2)
    # 정수리의 검은 깃과, 눈을 지나 뒷목으로 이어지는 검은 띠
    paint(a, m & (a.yy < y - 3), NIGHT[0])
    a.line([(x - 3, y - 5), (x + 1, y - 5.6)], NIGHT[2], m)
    paint(a, m & (a.xx > x + 3) & (a.yy < y + 3), NIGHT[0])
    face(a, x - 0.6, y - 0.4, eyes, LG)


def plover(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        plover_leg(a, (29, 31), (26, 44), 1.8)
        plover_leg(a, (34, 31), (34, 44), 1.8)
        plover_body(a, 31, 27.6 + b, -8 + b * 8)
        plover_head(a, 26, 19 + b * 2, V_SHUT if b else V_EYE)
        cotton(a, 26, 28.6 + b)
        toothbrush(a, (9 - b, 44), 90 - b * 2, 20)
        plover_wing(a, [(35, 24.6 + b), (30, 32.4 + b), (11, 31 + b)], 2.6)
    elif f == 2:
        # 거품이 부글부글 오르도록 솔을 비빈다
        plover_leg(a, (30, 37), (27, 44), 3)
        plover_leg(a, (35, 37), (37, 44), 3)
        plover_body(a, 33, 33.6, 8)
        plover_head(a, 29, 25.6, V_MAD)
        cotton(a, 29, 35)
        toothbrush(a, (14, 44), 96, 18, 1)
        plover_wing(a, [(37, 31), (32, 38), (16, 38)], 2.6)
        plover_wing(a, [(28, 34), (22, 34), (15, 32)], 2.2)
    elif f == 3:
        # 칫솔을 앞세워 북북 문지른다
        plover_leg(a, (33, 33), (42, 42), -1)
        plover_leg(a, (29, 34), (27, 44))
        plover_wing(a, [(34, 24), (39, 16), (45, 11)], 3)
        plover_body(a, 31, 28, 16)
        plover_head(a, 24, 19, V_MAD, 3)
        cotton(a, 28, 30)
        toothbrush(a, (30, 38), 172, 17, 1.05, 1)
        plover_wing(a, [(34, 27), (31, 34), (20, 35)], 2.6)
    else:
        # 제 거품을 뒤집어쓰고 엉덩방아를 찧는다
        plover_leg(a, (26, 38), (14, 37), 0, 4)
        plover_leg(a, (30, 42), (16, 44), 0, 4)
        plover_body(a, 31, 37, -14)
        plover_wing(a, [(35, 34), (41, 30), (44, 23)], 2.7)
        # 머리에 다 얹으면 요리사 모자로 보인다. 한쪽으로 흘러내리게 하고 턱수염처럼 붙인다
        plover_head(a, 27, 27, V_OUCH, 2.6)
        for x, y, r in ((35, 25, 2.4), (33.6, 21.4, 3), (30, 34.6, 2.4), (25.6, 34.4, 2.8), (28, 38, 2.2)):
            blob(a, x, y, r, r, [FF[2], STEEL[4], WHITE], bias=0.4)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        bubble(a, (2, 13, 3), (2, 27, 2), (16, 15, 2))
    elif f == 3:
        bubble(a, (4, 23, 3), (14, 20, 2), (1, 41, 2))
        streak(a, [[(4, 31), (1, 33)], [(12, 43), (16, 45)]])
    elif f == 4:
        over(a, lambda c: toothbrush(c, (12, 24), 128, 9, 0, -1))
        star(a, (38, 14))
        bubble(a, (18, 14, 2), (4, 32, 3))
    return a


# ---------------------------------------------------------------- 하마
HIP = [NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3]]
HIP_FAR = [NIGHT[1], NIGHT[2], NIGHT[3]]
PINK = [ROSE[1], ROSE[2], SKIN[3], P["glow"][0]]
TOWEL = [IV[1], IV[2], IV[3], WHITE]
GOURD = [DIRT[3], BRASS[2], BRASS[3], P["fire"][4]]

H_EYE = [
    ".kkkk.kkkkk.",
    "kssssksssssk",
    "kkkkkkkkkkkk",
    "kwkkwkwkkwwk",
    "kwkkwkwkkwwk",
    "kwwwwkwwwwwk",
    ".kkkk.kkkkk.",
]
H_SHUT = [
    ".kkkk.kkkkk.",
    "kssssksssssk",
    "kssssksssssk",
    "kssssksssssk",
    "kkkkkkkkkkkk",
    ".hhhh.hhhhh.",
]
H_WIDE = [
    ".kkkk.kkkkk.",
    "kwwwwkwwwwwk",
    "kwwwwkwwwwwk",
    "kwkwwkwwkwwk",
    "kwwwwkwwwwwk",
    ".kkkk.kkkkk.",
]
H_TIGHT = [
    ".kkkk.kkkkk.",
    "kssssksssssk",
    "kskkskskkksk",
    "kksskkkssskk",
    "kssssksssssk",
    ".kkkk.kkkkk.",
]
H_YAWN = [
    ".kkk.kkkk.",
    "keeekeeeek",
    "kkkkkkkkkk",
    ".eee.eeee.",
]


def roll_towel(a: Big, x: float, y: float, rot: float = 0) -> None:
    """돌돌 말아 머리에 얹은 수건"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    m = part(a, [(x - 5, y), (x + 5, y - 0.4)], [3.3, 3.3], TOWEL, 0.1)
    for i in (-0.4, 2.8):
        a.line([(x + i, y - 5), (x + i + 1, y + 5)], BLUE[3], m)
    c = blob(a, x - 5.6, y, 3.1, 3.3, TOWEL, bias=0.2)
    a.line([(x - 7, y - 1), (x - 5, y - 2), (x - 4, y), (x - 6, y + 1)], IV[0], c)
    a.ang, a.piv, a.off = keep


def dipper(a: Big, x: float, y: float, rot: float = 0, r: float = 6) -> None:
    """박을 반으로 쪼갠 바가지"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    part(a, [(x + r - 1, y - 1), (x + r + 4, y - 2.4)], [1.6, 1.3], GOURD, 0)
    m = blob(a, x, y, r, r * 0.94, GOURD, clip=((a.yy - a.at(x, y)[1]) * math.cos(math.radians(rot)) - (a.xx - a.at(x, y)[0]) * math.sin(math.radians(rot))) > -1.4)
    blob(a, x, y - 1.2, r, 1.7, [DIRT[1], DIRT[2]])
    a.line([(x - 3, y + 2), (x - 2, y + 4)], WHITE, m)
    a.ang, a.piv, a.off = keep


def tucked(a: Big, x: float, y: float) -> None:
    """겨드랑이에 낀 바가지. 속을 보이면 빵처럼 보여 둥근 등을 보인다"""
    part(a, [(x - 3, y - 3), (x - 8.4, y - 7)], [2, 1.5], GOURD, 0)
    m = blob(a, x, y, 6, 5.6, GOURD, bias=0.02)
    a.line([(x - 4, y - 1), (x - 2, y - 3)], WHITE, m)
    a.stamp(x + 1, y + 1, [(0, 0), (1, 0), (0, 1)], DIRT[2])


def hippo_foot(a: Big, x: float, y: float, far: bool = False) -> None:
    c = HIP_FAR if far else HIP
    part(a, [(x + 1, y - 5), (x, y - 1.6)], [4.4, 3.8], c, 0)
    for i in (-3, 0, 3):
        a.stamp(x + i - 1, y + 0.6, [(0, 0), (1, 0)], IV[2] if far else IV[3])


def hippo_body(a: Big, x: float, y: float, rx: float, ry: float) -> None:
    m = blob(a, x, y, rx, ry, HIP, bias=0.06)
    a.ell(x - rx * 0.34, y + ry * 0.1, rx * 0.66, ry * 0.86, PINK, clip=m, sep=NIGHT[2], full=True, bias=-0.06)
    # 허리에 두른 목욕 수건
    t = a.shape([(x - rx - 1, y + ry * 0.36), (x, y + ry * 0.54), (x + rx + 1, y + ry * 0.3), (x + rx + 1, y + ry + 2), (x - rx - 1, y + ry + 2)], False) & m
    a._sep(t, INK, True)
    a.puff(t, TOWEL, 5, bias=0.14)
    s = a.shape([(x - rx - 1, y + ry * 0.66), (x, y + ry * 0.84), (x + rx + 1, y + ry * 0.6), (x + rx + 1, y + ry * 0.76), (x, y + ry), (x - rx - 1, y + ry * 0.82)], False) & t
    paint(a, s, BLUE[3])


def hippo_arm(a: Big, pts: Sequence[Pt], r: float = 3.8, far: bool = False) -> None:
    part(a, pts, [r, r * 0.92, r * 0.8][: len(pts)], HIP_FAR if far else HIP, 0.08)
    x, y = pts[-1]
    a.stamp(x - 2, y + 1, [(0, 0), (2, 0)], NIGHT[2])


def hippo_ear(a: Big, x: float, y: float, far: bool = False) -> None:
    blob(a, x, y, 2.6, 2.8, HIP_FAR if far else HIP, bias=0.1)
    a.ell(x - 0.2, y + 0.4, 1.2, 1.4, [ROSE[1]])


def hippo_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, flare: float = 0, puffed: float = 0) -> None:
    """네모난 큰 주둥이가 얼굴의 앞을 다 차지한다"""
    a.pose(rot, (x, y))
    hippo_ear(a, x - 5, y - 8.6, True)
    blob(a, x, y - 1, 9.4, 9, HIP, bias=0.12)
    hippo_ear(a, x + 8.6, y - 6)
    q = puffed
    # 주둥이가 살빛이면 코 큰 사람으로 보인다. 위는 몸빛으로 두고 아래턱만 분홍이다
    slab(a, [(x - 18, y + 5), (x - 6, y + 6), (x + 4 + q, y + 4), (x + 5 + q, y + 10), (x - 3, y + 13.6 + q * 0.5), (x - 13, y + 13), (x - 18, y + 10)], PINK, 6, bias=0.0)
    m = slab(a, [(x - 19.4, y + 4), (x - 17, y - 1.4), (x - 11, y - 1.6), (x - 3, y + 0.4), (x + 4 + q, y + 1.4), (x + 6.4 + q, y + 5), (x + 2 + q, y + 8), (x - 5, y + 9.4), (x - 14, y + 9.4), (x - 18.6, y + 8)], HIP, 6, bias=0.22)
    for i in (-15.4, -9.6):
        blob(a, x + i, y - 1.6, 2.4 + flare * 0.6, 2 + flare * 0.5, HIP, bias=0.35)
        a.ell(x + i - 0.2, y - 1.6, 1.2 + flare * 0.6, 1 + flare * 0.5, [ROSE[0]])
    if not q:
        for i in (-15.4, -5):
            a.poly([(x + i, y + 10.4), (x + i + 2.4, y + 10.4), (x + i + 1.2, y + 7)], WHITE, sep=INK, full=True)
    # 발그레한 볼
    a.ell(x + 1.6 + q * 0.6, y + 4.4, 2.6, 1.7, [ROSE[2]], clip=m)
    face(a, x - 1.6, y - 4.6, eyes, LG)
    a.pose()


def hippo(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        hippo_foot(a, 24, 43, True)
        hippo_foot(a, 36, 43)
        hippo_arm(a, [(20, 27 + b), (15, 32 + b), (17, 37 + b)], 3.4, True)
        hippo_body(a, 30, 31 + b * 0.6, 13.6 + b * 0.6, 12)
        hippo_head(a, 24, 17.4 + b * 2, H_SHUT if b else H_EYE)
        roll_towel(a, 27, 4.8 + b * 2.2, -4 + b * 10)
        hippo_arm(a, [(39, 23 + b), (44, 30 + b), (41, 36 + b)], 3.4)
        tucked(a, 35.6, 32.6 + b)
        hippo_arm(a, [(43, 35 + b), (37, 37.4 + b)], 2.8)
    elif f == 2:
        # 콧구멍을 벌름거리며 숨을 길게 들이켠다. 배가 빵빵해진다
        hippo_foot(a, 23, 43, True)
        hippo_foot(a, 37, 43)
        hippo_body(a, 30, 30, 15.6, 13.2)
        hippo_head(a, 27, 18, H_TIGHT, 10, 1, 2)
        roll_towel(a, 33, 5.2, 14)
        hippo_arm(a, [(41, 24), (45, 31), (43, 37)], 3)
        tucked(a, 38, 33)
        hippo_arm(a, [(44, 36), (39, 38.4)], 2.6)
    elif f == 3:
        yawn(a)
    else:
        hippo_foot(a, 25, 43, True)
        hippo_arm(a, [(20, 28), (12, 28), (7, 23)], 3.4, True)
        hippo_foot(a, 38, 43)
        hippo_body(a, 31, 32, 13.4, 11.4)
        hippo_head(a, 26, 18, H_WIDE, 8)
        hippo_arm(a, [(39, 25), (44, 21), (44, 14)], 3.4)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(1, 8), (5, 11)], [(1, 17), (4, 17)], [(3, 27), (6, 24)]])
    elif f == 4:
        # 바가지가 수건을 치고 떨어진다
        over(a, lambda c: roll_towel(c, 33, 7, 28))
        over(a, lambda c: dipper(c, 9, 38, 158, 5.2))
        star(a, (17, 1))
        drip(a, (1, 28), (17, 38))
    return a


def yawn(a: Big) -> None:
    """얼굴이 다 입이 되도록 하품한다"""
    hippo_foot(a, 30, 43, True)
    hippo_foot(a, 40, 43)
    hippo_body(a, 35, 32, 11.4, 11.6)
    # 아래턱
    slab(a, [(2, 29), (6, 27), (24, 27), (31, 24), (33, 31), (28, 39), (18, 42.4), (7, 40), (2, 35)], PINK, 7, bias=0.0)
    # 위턱과 이마
    hippo_ear(a, 27, 4, True)
    slab(a, [(3, 5), (8, 2), (17, 3), (25, 3), (34, 5), (37, 13), (35, 25), (28, 27), (27, 15), (18, 11), (6, 12.6), (2, 9.6)], HIP, 7, bias=0.12)
    m = a.shape([(5, 11), (16, 10.4), (26, 13.4), (30.4, 20), (28.6, 29), (22, 34), (12, 34.6), (4.6, 31), (3, 22)])
    a._sep(m, INK, True)
    paint(a, m, RED[0])
    gum = a.shape([(5, 11), (16, 9.4), (26, 12), (29, 18), (24, 16.6), (15, 14), (5, 15)]) & m
    paint(a, gum, ROSE[0])
    a.ell(16, 31, 11, 6.4, [ROSE[0], ROSE[1], ROSE[2]], clip=m, sep=INK, full=True, bias=0.16)
    a.line([(15, 27), (15, 34)], ROSE[0], m)
    # 뭉툭한 엄니 넷
    for x, y, h in ((6.6, 13, 5), (20.6, 13, 4.4)):
        part(a, [(x, y - 1), (x, y + h)], [1.9, 1.4], [IV[2], WHITE], 0.3)
    for x, y, h in ((6, 32, -6), (24.6, 31, -5)):
        part(a, [(x, y + 1), (x, y + h)], [2, 1.5], [IV[2], WHITE], 0.3)
    # 콧구멍과 질끈 감은 눈
    for x in (5.6, 11):
        blob(a, x, 4.4, 2.6, 2.1, HIP, bias=0.35)
        a.ell(x, 4.4, 1.4, 1.1, [ROSE[0]])
    face(a, 23, 7, H_YAWN, LG)
    a.ell(32.6, 14, 2, 1.6, [ROSE[2]])
    # 고개가 젖혀져 수건이 뒤로 미끄러진다
    roll_towel(a, 38.4, 7, 42)
    hippo_arm(a, [(43, 26), (45, 32), (41, 37)], 3.2)


# ---------------------------------------------------------------- 이빨고기
SCALE = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
CRIM = [RED[0], RED[1], RED[2], RED[3]]

F_EYES = {
    "glare": ["kk....", ".kkkk.", "kwwwwk", "kkkwwk", "kkkwwk", ".kkkk."],
    "small": [".kkk.", "kwwwk", "kkwwk", "kkwwk", ".kkk."],
    "back": [".kkk.", "kwwwk", "kwwkk", "kwwkk", ".kkk."],
    "up": [".kkk.", "kwkkk", "kwkkk", "kwwwk", ".kkk."],
    "down": [".kkk.", "kwwwk", "kkkwk", "kkkwk", ".kkk."],
    "shut": [".kkk.", "keeek", "keeek", "kkkkk", ".kkk."],
    "mad": ["kk...", ".kkkk", "kkwwk", "kkwwk", ".kkk."],
    "ouch": [".kkkkk.", "kkwwwkk", "kwkwkwk", "kwwkwwk", "kwkwkwk", "kkwwwkk", ".kkkkk."],
    "wide": [".kkkk.", "kwwwwk", "kwkwwk", "kwwwwk", "kwwwwk", ".kkkk."],
    "dare": [".kkkkkk.", "kwkwwwwk", "kwwkkwwk", "kwwwwkwk", "kwwkkwwk", "kwkwwwwk", ".kkkkkk."],
}


def tooth_fish(a: Big, x: float, y: float, eye: str, rot: float = 0, k: float = 1.0, gape: float = 0, wag: float = 0, fins: float = 0, shade: bool = False) -> None:
    """아래턱이 나온 작은 물고기. rot은 시계 방향이 양수, fins는 지느러미를 부풀린 정도.
    shade는 뒤에 다른 물고기가 붙어 선 것. 꼬리를 그늘로 눌러야 여럿이 한 마리로 이어진다"""
    fin, vein = (RED[0], RED[1]) if shade else (RED[2], RED[3])

    def draw(c: Big) -> None:
        c.pose(rot, (x, y))
        # 꼬리지느러미
        c.poly([(x + 5 * k, y - 1 * k), (x + 11 * k, y - (4.6 + fins) * k + wag), (x + 9.4 * k, y + wag * 0.6), (x + 11 * k, y + (4.6 + fins) * k + wag), (x + 5 * k, y + 1.4 * k)], fin, sep=INK, full=True)
        c.line([(x + 6 * k, y), (x + 9.6 * k, y - 2.6 * k + wag)], vein)
        # 등과 배의 지느러미
        c.poly([(x - 1.6 * k, y - 4 * k), (x + 1.4 * k, y - (7 + fins * 1.6) * k), (x + 5 * k, y - (6 + fins * 1.4) * k), (x + 5 * k, y - 2 * k)], RED[2], sep=INK, full=True)
        c.line([(x + 1 * k, y - 4 * k), (x + 2 * k, y - (6 + fins * 1.4) * k)], RED[3])
        c.poly([(x + 0 * k, y + 4 * k), (x + 3 * k, y + (6.8 + fins * 1.4) * k), (x + 5 * k, y + 2 * k)], RED[1], sep=INK, full=True)
        m = blob(c, x, y, 7 * k, 5.4 * k, SCALE, bias=0.16)
        c.ell(x - 1 * k, y + 4 * k, 6.6 * k, 3.6 * k, CRIM, clip=m, bias=0.35)
        # 나온 턱과 삐죽한 이
        jx, jy = x - 5.4 * k, y + (2.8 + gape) * k
        if gape:
            c.poly([(x - 7 * k, y - 0.6 * k), (x - 1 * k, y + 0.6 * k), (jx + 4 * k, jy), (jx - 2 * k, jy)], RED[0], sep=INK, full=True)
            for i in (-5.4, -3):
                c.stamp(x + i * k, y + 0.6 * k, [(0, 0), (0, 1)], WHITE)
        c.limb([(x - 0.6 * k, y + 3.4 * k), (jx + 1 * k, jy + 0.6 * k), (jx - 1.4 * k, jy + 0.2 * k)], [2.2 * k, 1.8 * k, 1.5 * k], CRIM, sep=INK, full=True, bias=0.3)
        for i in (-6.6, -4.2, -1.8):
            c.stamp(x + i * k, jy - 1.6 * k, [(0, 0), (0, 1)], WHITE)
        c.stamp(x + 2.6 * k, y - 0.4 * k, [(0, 0), (2, 1), (1, -2)], STEEL[3])
        face(c, x - 2 * k, y - 1.4 * k, F_EYES[eye], LG)
        c.pose()

    over(a, draw)


# (x, y, 눈, 기울기, 크기, 입, 꼬리 흔들림, 지느러미). 뒤의 것부터 그린다.
# 가운데 둘은 꼬리를 안으로 모으고 끝의 둘은 바깥으로 벌려, 다섯의 윤곽이 큰 물고기 한 마리가 된다
Shoal = Sequence[tuple[float, float, str, float, float, float, float, float]]
FIVE: dict[int, Shoal] = {
    0: ((35.8, 26.4, "small", 42, 0.88, 0, 0, 0), (35.8, 14.6, "small", -42, 0.88, 0, 0, 0), (23.6, 27.6, "small", -20, 1.04, 0, 0, -1), (23.6, 13.6, "small", 20, 1.04, 0, 0, -0.4), (11.8, 21, "glare", 0, 1.26, 0, 0, -1)),
    1: ((36, 26, "small", 30, 0.88, 0, 1, 0), (36, 16.6, "small", -30, 0.88, 0, -1, 0), (23.6, 29, "shut", -20, 1.04, 0, 0, -1), (23.6, 13.6, "shut", 20, 1.04, 0, 0, -0.4), (11.8, 22, "glare", 0, 1.26, 1, 0, -1)),
    2: ((36, 24, "mad", 24, 0.88, 0, 0, -1), (36, 16, "mad", -24, 0.88, 0, 0, -1), (25.4, 25.6, "mad", -12, 1.0, 0, 0, -1), (25.4, 14.4, "mad", 12, 1.0, 0, 0, -1), (14, 20, "glare", 0, 1.26, 0, 0, -1)),
    # 큰 입 하나가 벌어진 꼴
    3: ((35, 19.6, "mad", 0, 0.96, 2, 0, 0), (26.8, 29.4, "mad", -34, 0.98, 2, 0, -1), (26.8, 10, "mad", 34, 0.98, 2, 0, -0.6), (12.4, 31.6, "mad", -12, 1.08, 3, 0, -1), (12.4, 8.4, "glare", 14, 1.16, 3, 0, -1)),
    4: ((38.4, 11.6, "ouch", -70, 0.84, 0, 0, -1), (38, 28.4, "ouch", 165, 0.84, 0, 0, -1), (25, 9.6, "ouch", 30, 0.96, 1.6, 0, -1), (24, 29.6, "ouch", -24, 0.96, 1.6, 0, -1), (12, 20, "wide", 10, 1.26, 3, 0, -1)),
}
THREE: dict[int, Shoal] = {
    0: ((29, 25, "up", 40, 1.0, 0, 0, 0), (29, 13.4, "down", -40, 1.0, 0, 0, 0), (15, 19.2, "back", 0, 1.16, 0, 0, 0)),
    1: ((29.6, 25, "small", 30, 1.0, 0, 1, 0), (29.6, 15.4, "back", -30, 1.0, 0, -1, 0), (15, 20.6, "small", 0, 1.16, 1, 0, 0)),
    2: ((31, 25, "mad", 20, 1.0, 0, 0, -1), (31, 16, "mad", -20, 1.0, 0, 0, -1), (19, 20.4, "glare", 0, 1.16, 0, 0, -0.6)),
    3: ((28, 28, "mad", 14, 1.0, 1.6, 0, 0), (28, 13, "mad", -14, 1.0, 1.6, 0, 0), (12.4, 20.6, "glare", 0, 1.24, 3.4, 0, 0.6)),
    4: ((33, 28, "ouch", 165, 0.96, 0, 0, 0), (30, 12.6, "ouch", -50, 0.96, 1.6, 0, 0), (15, 21, "wide", 20, 1.16, 3, 0, 0)),
}


def shoal(rows: dict[int, Shoal], f: int) -> Big:
    a = Big(48, 48)
    # 꼬리를 맡은 맨 뒤의 둘(입을 벌린 다섯에서는 하나)만 꼬리가 밝다. 흩어진 칸에서는 모두 제 빛이다
    tails = 1 if len(rows[f]) == 5 and f == 3 else 2
    for i, (x, y, eye, rot, k, gape, wag, fins) in enumerate(rows[f]):
        tooth_fish(a, x, y, eye, rot, k, gape, wag, fins, shade=f != 4 and i >= tails)
    return a


def piranha(f: int, left: int = 5) -> Big:
    """left는 남은 마릿수"""
    if left == 5:
        a = shoal(FIVE, f)
        if f == 2:
            streak(a, [[(2, 10), (5, 12)], [(2, 31), (5, 29)], [(24, 3), (24, 6)], [(24, 37), (24, 34)]])
        elif f == 4:
            star(a, (2, 6), (14, 33))
    elif left == 3:
        a = shoal(THREE, f)
        if f in (0, 1):
            drip(a, (20, 6 + f * 2))
        elif f == 3:
            streak(a, [[(38, 12), (44, 11)], [(40, 20), (46, 20)], [(38, 29), (44, 30)]])
        elif f == 4:
            star(a, (4, 7), (16, 31))
    else:
        a = Big(48, 48)
        x, y, eye, rot, gape, wag, fins = {
            0: (22, 22, "wide", 0, 0, 0, 1.4),
            1: (22, 23, "back", 0, 1, 1.4, 0.4),
            2: (27, 22, "mad", 10, 0, 0, 2.4),
            3: (17, 21, "dare", -6, 4, 0, 1.4),
            4: (24, 23, "ouch", 172, 0, 0, 1),
        }[f]
        tooth_fish(a, x, y, eye, rot, 1.14, gape, wag, fins)
        if f in (0, 1):
            drip(a, (8, 11 + f * 3), (33, 10 - f * 2))
        elif f == 2:
            drip(a, (12, 10))
            streak(a, [[(13, 20), (15, 21)], [(12, 26), (15, 26)]])
        elif f == 3:
            drip(a, (29, 9))
            streak(a, [[(34, 18), (40, 18)], [(33, 23), (42, 23)], [(34, 28), (39, 28)]])
        else:
            star(a, (10, 12), (34, 14))
    return a


MOBS: dict[str, Callable[[int], Big]] = {
    "croc": croc,
    "plover": plover,
    "hippo": hippo,
    "piranha": piranha,
    "piranha+1": lambda f: piranha(f, 3),
    "piranha+2": lambda f: piranha(f, 1),
}


# ================================================================ 왕: 강 건너 악어
FW, FH = 160, 128
KFOOT = FH - 3
OX = 84  # 몸무게가 실리는 가로 자리
HIDE = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], GRASS[5]]
HIDE_FAR = [LEAF[0], LEAF[0], LEAF[1], LEAF[2]]
PLATE = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IV[3]]
STONE = [ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
MOSS = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
CREPE = [INK, HAIR[0], HAIR[1], HAIR[2]]
CLOTH = [IV[1], IV[2], IV[3], WHITE]
CHINA = [STEEL[2], STEEL[3], STEEL[4], WHITE]
POOL = [WATER[1], WATER[2], WATER[3], WATER[4]]


@dataclass(frozen=True)
class Pose:
    head: Pt
    body: tuple[Pt, ...]
    neck: tuple[tuple[float, float, float], ...]
    shawl: tuple[Pt, ...]
    tail: tuple[Pt, ...]
    near: tuple[Pt, ...]  # 어깨, 팔꿈치, 손목
    far: tuple[Pt, ...]
    haunch: tuple[float, float]
    foot: Pt
    rocks: tuple[tuple[float, float, float], ...]
    tilt: float = 0  # 양수면 주둥이를 든다
    gape: float = 0
    drop: float = 0
    eyes: str = "weep"
    mouth: str = "smile"
    cup: bool = True
    hanky: tuple[float, ...] | None = None  # 쥔 자리, 늘어진 각도, 크기
    front: bool = True  # 앞팔을 머리보다 나중에 그린다
    fingers: tuple[float, ...] = (150, 185, 220)
    far_fingers: tuple[float, ...] = (150, 185, 220)
    toes: float = 180
    sway: float = 0  # 등에 난 풀이 쏠린 정도


def hide_marks(a: Big, m: np.ndarray, ramp: Ramp, w: float = 9, h: float = 7) -> None:
    """늙은 가죽의 우둘투둘한 결. 가장자리는 비운다"""
    inner = m.copy()
    for j, i in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        inner &= np.roll(m, (j, i), (0, 1))
    row = np.floor(a.yy / h)
    du = (a.xx + (row % 2) * w / 2) % w - w / 2
    dv = a.yy - row * h
    a.tone(inner & (np.abs(dv - (h - 2 - (du / 3) ** 2)) < 0.6) & (np.abs(du) < 3), ramp, -1)
    a.tone(inner & (np.abs(dv - (h - 4)) < 0.6) & (np.abs(du + 0.6) < 1.1), ramp, 1)


def boulder(a: Big, x: float, y: float, r: float, seed: int) -> None:
    """등에서 자란 이끼 낀 바위"""
    rng = np.random.default_rng(seed)
    q = [polar((x, y), t, r * k) for t, k in zip(range(0, 360, 45), rng.uniform(0.86, 1.14, 8))]
    m = slab(a, q, STONE, r * 0.9, bias=0.06)
    a.line([(x - r * 0.1, y - r * 0.2), (x + r * 0.2, y + r * 0.3), (x + r * 0.1, y + r * 0.7)], ROCK[1], m)
    # 이끼는 위에서 흘러내린다
    cap = np.zeros_like(m)
    cut = y - r * (0.5 if seed % 3 else 0.1) + np.sin(a.xx * 1.1 + seed) * 1.8 + np.sin(a.xx * 0.45 + seed * 2) * 2
    cap |= m & (a.yy < cut)
    a.puff(cap, MOSS, 4, bias=0.12)
    edge = cap & ~np.roll(cap, -1, 0)
    paint(a, edge & m, LEAF[1])


def reed(a: Big, x: float, y: float, sway: float = 0) -> None:
    """등에 뿌리내린 풀 한 포기"""
    for dx, dy, w in ((-6, -8, 1.3), (6, -9, 1.3), (-1, -13, 1.5)):
        part(a, [(x, y), (x + dx * 0.4, y + dy * 0.6), (x + dx + sway, y + dy)], [w, w, 0.6], MOSS[1:], 0.1)


def king_tail(a: Big, pts: Sequence[Pt]) -> None:
    n = len(pts)
    # 굵은 꼬리가 칸의 오른쪽 끝에 눌려 납작해지지 않게 바깥으로 나간 만큼 당긴다
    pts = [(x if x < 138 else 138 + (x - 138) * 0.7, y) for x, y in pts]
    rr = np.interp(np.linspace(0, 1, n), [0, 0.4, 1], [15, 9.4, 1.4]).tolist()
    s = spline([(*p, r) for p, r in zip(pts, rr)], 20)
    for t in (0.3, 0.46, 0.62, 0.78):
        i = int(t * (len(s) - 1))
        (x, y, r), (x2, y2, _) = s[i], s[min(len(s) - 1, i + 3)]
        d = math.hypot(x2 - x, y2 - y) or 1
        ux, uy = (x2 - x) / d, (y2 - y) / d
        h = r + 6
        slab(a, [(x - ux * 4, y - uy * 4), (x + uy * h + ux * 2, y - ux * h + uy * 2), (x + ux * 5, y + uy * 5)], [LEAF[2], LEAF[3], LEAF[4]], 3, False, 0.1)
    m = part(a, pts, rr, HIDE, -0.02, clip=a.yy < KFOOT)
    hide_marks(a, m, HIDE)


def king_hand(a: Big, p: Pt, fingers: Sequence[float], far: bool = False, ln: float = 7) -> None:
    c = HIDE_FAR if far else HIDE
    for d in fingers:
        q = polar(p, d, ln)
        part(a, [q, polar(q, d, 4.6)], [2, 0.7], [IV[1], IV[2], IV[3]], 0.1)
        part(a, [p, q], [3.2, 2.8], c, 0.12)
    blob(a, *p, 6, 5.4, c, bias=0.08)


def king_arm(a: Big, pts: Sequence[Pt], fingers: Sequence[float], far: bool = False) -> None:
    m = part(a, pts, [9, 7.6, 5.6], HIDE_FAR if far else HIDE, 0, clip=a.yy < KFOOT)
    if not far:
        hide_marks(a, m, HIDE)
    king_hand(a, pts[-1], fingers, far)


def flower(a: Big, x: float, y: float, c: str, m: np.ndarray) -> None:
    bx, by = a.ip(x, y)
    for i, j in ((0, -1), (-1, 0), (1, 0), (0, 1), (0, -2), (-2, 0), (2, 0), (0, 2), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        if 0 <= by + j < a.h and 0 <= bx + i < a.w and m[by + j, bx + i]:
            a.cv.px(bx + i, by + j, c)
    a.cv.px(bx, by, BRASS[3])


def hanky(a: Big, x: float, y: float, rot: float, k: float = 1) -> None:
    """꽃무늬 손수건. (x, y)는 쥔 자리이고 거기서 늘어진다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    q = [(x - 3, y - 2), (x + 4, y - 2), (x + 10 * k, y + 7 * k), (x + 13 * k, y + 19 * k), (x + 6 * k, y + 17 * k), (x + 1, y + 23 * k), (x - 5 * k, y + 17 * k), (x - 12 * k, y + 20 * k), (x - 9 * k, y + 8 * k)]
    m = slab(a, q, CLOTH, 5, False, 0.16)
    rimmed = m & ~(np.roll(m, -2, 0) & np.roll(m, 2, 1) & np.roll(m, -2, 1))
    paint(a, rimmed & (a.yy > y - 40), ROSE[2])
    a.line([(x - 1, y + 2), (x - 5 * k, y + 14 * k)], IV[1], m)
    a.line([(x + 2, y + 2), (x + 5 * k, y + 14 * k)], IV[1], m)
    for i, j, c in ((-6, 11, RED[2]), (1, 15, PUR[2]), (7, 11, RED[2]), (0, 6, ROSE[1])):
        flower(a, x + i * k, y + j * k, c, m & ~rimmed)
    a.ang, a.piv, a.off = keep


def teacup(a: Big, x: float, y: float, full: float = 1, rot: float = 0) -> None:
    """눈물을 받는 흰 종지"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    m = slab(a, [(x - 6.4, y), (x - 5, y + 5), (x - 2.4, y + 7.6), (x + 2.4, y + 7.6), (x + 5, y + 5), (x + 6.4, y)], CHINA, 5, False, 0.1)
    a.line([(x - 4, y + 4.4), (x + 4, y + 4.4)], BLUE[2], m)
    blob(a, x, y, 6.4, 2.2, [STEEL[4], WHITE], bias=0.3)
    a.ell(x, y + 0.3, 4.8, 1.3, [BLUE[3], BLUE[4]] if full else [STEEL[2]], bias=0.2)
    a.ang, a.piv, a.off = keep


def king_eye(a: Big, x: float, y: float, r: float, kind: str, s: int) -> None:
    """s는 가까운 눈이 1, 먼 눈이 -1. 자세와 상관없이 똑바로 그린다"""
    LID = [LEAF[3], LEAF[4], GRASS[5]]
    if kind in ("weep", "brim", "wide", "sly"):
        m = blob(a, x, y, r, r, [WHITE])
        pr = {"wide": 1.7, "brim": 3.6}.get(kind, 2.8) * r / 6.4
        px, py = x - (1.6 if kind != "wide" else 0.4), y + (0.4 if kind != "wide" else 0)
        a.ell(px, py, pr, pr * 1.1, [INK], clip=m)
        a.stamp(px - 1.4, py - 1.6, [(0, 0), (1, 0), (0, 1)] if kind != "wide" else [], WHITE)
        if kind != "wide":
            # 그렁그렁 고인 눈물
            paint(a, m & (a.yy > y + r * 0.5), BLUE[4])
            a.stamp(px + 1, py + 1.4, [(0, 0)], BLUE[4])
        if kind in ("weep", "sly"):
            # 바깥으로 처진 눈꺼풀
            t = m & (a.yy < y - r * 0.3 + (a.xx - x) * 0.34 * s)
            paint(a, t, LEAF[4])
            paint(a, m & ~t & np.roll(t, 1, 0), INK)
    elif kind == "shut":
        blob(a, x, y, r, r, [GRASS[5], PAPER[3]], bias=0.1)
        a.limb([(x - r + 1, y + 0.4), (x, y + r * 0.44), (x + r - 1, y + 0.4)], [1] * 3, [INK])
        for i in (-0.6, 0, 0.6):
            a.line([(x + i * r, y + r * 0.4), (x + i * r * 1.3, y + r * 0.72)], INK)
    elif kind == "wail":
        blob(a, x, y, r, r, [GRASS[5], PAPER[3]], bias=0.1)
        a.limb([(x - r + 1.4, y + 1.6), (x, y - r * 0.4), (x + r - 1.4, y + 1.6)], [1.1] * 3, [INK])
    elif kind == "ouch":
        blob(a, x, y, r, r, [GRASS[5], PAPER[3]], bias=0.1)
        d = r * 0.5
        a.line([(x + d * s, y - d - 1), (x - d * s, y), (x + d * s, y + d + 1)], INK)
        a.line([(x + d * s, y - d), (x - d * s + s, y), (x + d * s, y + d)], INK)
    else:
        m = blob(a, x, y, r, r, [WHITE])
        q = [polar((x, y), t * 640, r * (0.12 + 0.72 * t)) for t in np.linspace(0, 1, 40)]
        a.line(q, INK, m)


def king_brow(a: Big, x: float, y: float, s: int, sad: float = 1, k: float = 1) -> None:
    """안쪽이 치켜 올라간 흰 눈썹"""
    a.limb([(x - 7 * s * k, y - 3.4 * sad), (x, y - 1), (x + 8 * s * k, y + 3 * sad)], [2 * k, 2.9 * k, 1.2], [IV[1], IV[2], IV[3], WHITE], sep=INK, full=True, bias=0.16, fur=(0.14, 6))


def fang(a: Big, x: float, y: float, h: float, w: float = 2.2) -> None:
    """h가 음수면 아래턱에서 솟은 이"""
    a.poly([(x - w, y), (x + w, y), (x + w * 0.2, y + h)], IV[3], sep=INK, full=True)
    a.line([(x - w * 0.5, y), (x, y + h * 0.7)], WHITE)


def king_head(a: Big, d: Pose) -> None:
    x, y = d.head
    piv = (x + 8, y + 10)
    open_ = d.gape + d.drop > 6
    puffed = d.mouth == "hold"
    # ---- 아래턱
    a.pose(d.tilt - d.drop, piv)
    jaw = slab(a, [(x + 15, y + 6), (x + 14, y + 18), (x + 2, y + 23), (x - 14, y + 21), (x - 32, y + 21), (x - 44, y + 19), (x - 48, y + 13), (x - 44, y + 9), (x - 20, y + 9), (x, y + 7)], PLATE, 9, bias=-0.02)
    for i in (-38, -28, -18, -8):
        a.line([(x + i, y + 19), (x + i + 2, y + 23)], PAPER[0], jaw)
    if open_:
        a.pose(d.tilt - d.drop, piv)
        tongue = part(a, [(x + 4, y + 9), (x - 14, y + 9), (x - 32, y + 10)], [6, 5, 3.6], [ROSE[0], ROSE[1], ROSE[2]], 0.12)
        a.line([(x, y + 7), (x - 30, y + 9)], ROSE[0], tongue)
        for i, h in ((-44, -9), (-36, -7), (-27, -8), (-18, -6), (-9, -6)):
            fang(a, x + i, y + 11, h, 2.6)
        a.pose()
        up, lo = 180 - d.tilt - d.gape, 180 - d.tilt + d.drop
        m = a.shape([(piv[0] + 3, piv[1]), polar(piv, lo - 4, 36), polar(piv, lo - (d.drop + d.gape) * 0.5, 20), polar(piv, up + 2, 40)], False)
        px = np.array(a.cv.im)
        keep = (px[:, :, :3] == np.array(rgba(IV[3])[:3])).all(-1) | (px[:, :, :3] == 255).all(-1)
        paint(a, m & ~tongue & ~jaw & ~keep, RED[0])
        # 목젖이 보일 만큼 깊다
        a.ell(piv[0] - 7, piv[1] - 1, 7, 6, [INK], clip=m & ~tongue & ~jaw)
    # ---- 위턱
    a.pose(d.tilt + d.gape, piv)
    blob(a, x - 13, y - 14, 7.6, 8.4, HIDE_FAR, bias=0.1)
    skull = slab(a, [(x - 16, y - 6), (x - 8, y - 14), (x + 4, y - 15), (x + 15, y - 8), (x + 20, y + 3), (x + 17, y + 13), (x + 6, y + (16 if not open_ else 12)), (x - 10, y + 11), (x - 18, y + 3)], HIDE, 11, bias=0.04)
    sn = slab(a, [(x + 4, y - 7), (x - 14, y - 6), (x - 30, y - 4), (x - 41, y - 9), (x - 49, y - 5), (x - 51, y + 3), (x - 48, y + 9), (x - 38, y + 10), (x - 24, y + 8), (x - 8, y + 10), (x + 8, y + 9), (x + 14, y + 2)], HIDE, 9, bias=0.06)
    # 두개골과 주둥이 사이의 금을 가죽으로 덮는다
    a.limb([(x + 9, y + 1), (x - 8, y + 1)], [10, 6.6], HIDE, clip=skull | sn, bias=0.02)
    hide_marks(a, (skull | sn) & (a.at(x, y)[0] - 200 < a.xx), HIDE, 11, 8)
    # 젖은 윤기
    a.line([(x - 38, y - 6), (x - 30, y - 2), (x - 20, y - 3)], LEAF[4], sn)
    for i, j, r in ((-39, -10, 3.4), (-46, -8, 4.2)):
        blob(a, x + i, y + j, r, r * 0.84, HIDE, bias=0.2)
        a.ell(x + i - 0.6, y + j - 0.4, r * 0.46, r * 0.34, [INK])
    if puffed:
        blob(a, x - 1, y + 9, 13, 10, HIDE, bias=0.2)
        a.line([(x - 5, y + 4), (x - 1, y + 1.4), (x + 3, y + 1.6)], LEAF[4])
    # ---- 입
    if open_:
        for i, h in ((-46, 10), (-38, 7), (-29, 9), (-20, 7), (-11, 7)):
            fang(a, x + i, y + 8, h, 2.7)
    elif d.mouth == "smile":
        # 웃는 볼이 도톰하게 올라와야 우는 눈과 엇갈려 보인다
        a.limb([(x + 2, y + 5), (x + 11, y + 1), (x + 14, y - 3)], [5, 6, 3], HIDE[2:], clip=skull, bias=0.2)
        q = [(x - 49, y + 8), (x - 38, y + 11), (x - 26, y + 8.6), (x - 12, y + 11.6), (x + 2, y + 11), (x + 12, y + 6), (x + 16, y - 2)]
        a.limb(q, [1.3] * len(q), [INK])
        a.limb([(x + 12.6, y - 3.6), (x + 16, y - 2.4), (x + 19, y - 3.4)], [0.9] * 3, [INK])
        a.ell(x + 9, y + 0.6, 2.8, 1.8, [ROSE[1]], clip=skull)
        for i, j, h in ((-44, 9, 7), (-34, 10.4, 6), (-22, 9, 7), (-11, 11.4, 6), (0, 10.4, 5.4)):
            fang(a, x + i, y + j, h, 2.3)
        for i, j in ((-28, 9), (-16.4, 10.6)):
            fang(a, x + i, y + j, -5, 2)
    else:
        # 울음을 참는 입, 이를 악문 입
        q = [(x - 48 + i * 6, y + 9.6 + (2 if i % 2 else -1.6)) for i in range(7)]
        a.limb(q, [1.1] * len(q), [INK])
        for i, h in ((-42, 6), (-27, 6)):
            fang(a, x + i, y + 10, h, 2.2)
    # ---- 눈
    near, far = a.at(x + 1, y - 13), a.at(x - 14, y - 15)
    b1, b0 = a.at(x + 3, y - 22), a.at(x - 15, y - 23)
    a.pose()
    blob(a, *near, 9.2, 9, HIDE, bias=0.1)
    king_eye(a, far[0], far[1], 5.4, d.eyes, -1)
    king_eye(a, near[0], near[1], 6.8, d.eyes, 1)
    king_brow(a, *b0, -1, 1, 0.8)
    king_brow(a, *b1, 1, 1, 1)
    if d.cup:
        cx, cy = near[0] - 2, near[1] + 11
        # 귀 뒤로 넘긴 붉은 끈
        for q in ([(cx + 6, cy), (cx + 13, cy - 5), (cx + 19, cy - 13)], [(cx - 6, cy), (cx - 9, cy - 4)]):
            a.limb(q, [0.9] * len(q), [RED[2]], clip=a._alpha())
        teacup(a, cx, cy)
        if d.eyes in ("weep", "brim", "shut"):
            a.limb([(cx - 1, cy - 5), (cx - 1, cy - 1)], [1, 1.5], [BLUE[4], WHITE])
        f = (far[0] - 3, far[1] + 7)
        a.limb([(f[0], f[1] - 3), (f[0] - 1, f[1] + 3)], [0.8, 1.9], [BLUE[3], BLUE[4], WHITE], sep=BLUE[1], full=True, bias=0.2)


def crepe(a: Big, pts: Sequence[Pt]) -> None:
    """어깨에 걸친 검은 숄. 밑단에 술이 달렸다"""
    m = a.shape(pts, n=8)
    edge = m & ~np.roll(m, -1, 0)
    # 술은 천 뒤로 나온다
    for y, x in np.argwhere(edge):
        if x % 4 == 1:
            a.limb([(x, y), (x + 0.6, y + 5)], [1.1, 0.8], [HAIR[1], HAIR[2]], sep=INK, full=True)
    a.puff(m, CREPE, 9, sep=INK, full=True, bias=0.12)
    # 코바늘로 뜬 성긴 무늬
    inner = m.copy()
    for j, i in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        inner &= np.roll(m, (j, i), (0, 1))
    paint(a, inner & ((a.xx + a.yy) % 6 == 0) & ((a.xx - a.yy) % 6 == 0), HAIR[3])
    paint(a, inner & ((a.xx + a.yy) % 6 == 3) & ((a.xx - a.yy) % 6 == 3), HAIR[2])


def king_body(a: Big, d: Pose) -> None:
    clip = a.yy < KFOOT
    reed(a, d.rocks[1][0] - 1, d.rocks[1][1] - d.rocks[1][2] + 3, d.sway)
    for i, (x, y, r) in enumerate(d.rocks):
        boulder(a, x, y, r, 3 + i * 4)
    m = a.shape(d.body, n=10) & clip
    a.puff(m, HIDE, 20, sep=INK, full=True, bias=0.0)
    hide_marks(a, m, HIDE)
    # 배딱지
    b = a.shape([(d.body[0][0] - 12, KFOOT - 16), (d.body[0][0] + 30, KFOOT - 11), (d.haunch[0] + 6, KFOOT - 12), (d.haunch[0] + 6, KFOOT + 6), (d.body[0][0] - 14, KFOOT + 6)], False) & m
    a._sep(b, LEAF[0], True)
    a.puff(b, PLATE, 9, bias=-0.1)
    for x in range(int(d.body[0][0]), int(d.haunch[0]), 9):
        a.line([(x + 3, KFOOT - 17), (x, KFOOT)], PAPER[0], b)
    # 어깨 위로 앞줄의 바위가 겹친다
    for i, (x, y, r) in enumerate(d.rocks[::2]):
        boulder(a, x + 5, y + r * 0.9, r * 0.62, 31 + i * 5)
    # 뒷다리
    hx, hy = d.haunch
    fx, fy = d.foot
    for t in (-26, 0, 26):
        q = polar((fx, fy), d.toes + t, 8)
        part(a, [q, polar(q, d.toes + t, 5)], [2.2, 0.7], [IV[1], IV[2], IV[3]], 0.1, clip=clip)
        part(a, [(fx, fy), q], [3.8, 3.2], HIDE, 0.1, clip=clip)
    t = part(a, [(hx, hy), ((hx + fx) / 2 + 4, (hy + fy) / 2 + 3), (fx + 2, fy)], [15, 10, 5], HIDE, 0.02, clip=clip)
    hide_marks(a, t, HIDE)


def king(d: Pose, wet: bool = False) -> Big:
    a = Quick(FW, FH)
    if wet:
        pool(a, False)
    king_tail(a, d.tail)
    king_arm(a, d.far, d.far_fingers, True)
    king_body(a, d)
    pts, rr = [p[:2] for p in d.neck], [p[2] for p in d.neck]
    m = part(a, pts, rr, HIDE, 0.0, clip=a.yy < KFOOT)
    hide_marks(a, m, HIDE)
    # 목에서 가슴으로 이어지는 흰 멱
    th = a.limb([(x - r * 0.5, y + r * 0.1) for (x, y), r in zip(pts, rr)], [r * 0.72 for r in rr], PLATE, clip=m, sep=LEAF[0], full=True, bias=-0.05)
    s = spline(d.neck, 14)
    for i in range(4, len(s), 6):
        x, y, r = s[i]
        a.line([(x - r - 2, y - 2), (x - r * 0.4, y + 2), (x + r * 0.4, y + 1)], PAPER[0], th)
    crepe(a, d.shawl)
    if not d.front:
        king_arm(a, d.near, d.fingers)
    king_head(a, d)
    if d.front:
        if d.hanky:
            hanky(a, *d.hanky)
        king_arm(a, d.near, d.fingers)
    plug(a, 6)
    if wet:
        pool(a, True)
        # 물웅덩이의 둥근 가장자리 밖으로 비어져 나온 배와 꼬리를 지운다
        side = np.clip(1 - ((a.xx - 80) / 77) ** 2, 0, 1)
        px = np.array(a.cv.im)
        px[(a.yy > 116) & (a.yy >= 116 + 9 * np.sqrt(side))] = 0
        # 붙이기는 겹치기만 하므로 새 칸에 옮긴다
        a = Quick(FW, FH)
        a.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
    return a


IDLE = Pose(
    head=(57, 45),
    body=((66, 92), (74, 72), (90, 62), (108, 64), (124, 76), (134, 96), (135, 126), (76, 128), (62, 116)),
    neck=((82, 96, 24), (72, 78, 19), (66, 58, 15)),
    shawl=((60, 66), (74, 58), (88, 62), (98, 78), (102, 98), (90, 104), (78, 98), (66, 88), (56, 78)),
    tail=((122, 108), (138, 116), (149, 108), (153, 92), (149, 76)),
    near=((84, 92), (66, 111), (38, 96)),
    far=((64, 92), (48, 106), (30, 120)),
    haunch=(118, 107),
    foot=(102, 121),
    rocks=((89, 58, 11), (103, 53, 12), (117, 62, 11), (128, 76, 9)),
    hanky=(32, 95, 8),
    fingers=(120, 160, 205),
)
SINK = replace(
    IDLE,
    head=(57, 69),
    body=((52, 104), (64, 86), (86, 75), (108, 77), (126, 88), (138, 104), (140, 126), (56, 128), (46, 116)),
    neck=((82, 106, 22), (74, 96, 18), (67, 82, 15)),
    shawl=((62, 86), (76, 78), (90, 80), (100, 92), (104, 108), (92, 113), (80, 109), (68, 102), (58, 95)),
    tail=((124, 112), (138, 117), (149, 110), (153, 96), (149, 81)),
    near=((86, 104), (66, 108), (36, 103)),
    far=((66, 104), (44, 110), (20, 108)),
    haunch=(120, 111),
    rocks=((86, 71, 11), (100, 66, 12), (115, 74, 11), (127, 87, 9)),
    hanky=(29, 98, 24, 0.8),
    fingers=(130, 170, 210),
)

ROWS: list[dict[str, Pose]] = [
    {
        "idle": IDLE,
        # 손수건으로 눈가를 찍는다
        "breathe": replace(
            IDLE, head=(57, 48), eyes="shut",
            neck=((82, 97, 24.6), (72, 80, 19.4), (66, 61, 15)),
            near=((90, 88), (106, 74), (82, 40)), hanky=(77, 41, 104, 0.62), fingers=(150, 185, 215),
            tail=((122, 108), (137, 117), (149, 111), (155, 96), (155, 81)), sway=3,
        ),
        # 숨을 들이켜 울 참이다
        "ready": replace(
            IDLE, head=(68, 47), tilt=14, eyes="brim", mouth="hold",
            neck=((84, 94, 25), (78, 78, 21), (75, 60, 17)),
            shawl=((66, 68), (80, 59), (94, 62), (103, 78), (106, 98), (94, 104), (82, 99), (71, 90), (62, 80)),
            near=((90, 94), (76, 113), (50, 100)), far=((66, 90), (52, 106), (38, 101)), hanky=(41, 98, 0), fingers=(120, 165, 210), far_fingers=(60, 100, 140),
            tail=((122, 108), (138, 115), (149, 104), (149, 86), (143, 72)), sway=-3,
        ),
        # 우는 척하다 덥석 문다
        "strike": replace(
            IDLE, head=(59, 65), tilt=2, gape=32, drop=24, eyes="sly",
            body=((68, 100), (76, 82), (92, 70), (110, 68), (126, 76), (135, 96), (135, 126), (78, 128), (66, 116)), sway=5,
            neck=((88, 98, 23), (80, 88, 20), (72, 78, 16)),
            shawl=((68, 80), (82, 68), (96, 70), (106, 84), (108, 102), (96, 108), (84, 105), (74, 98), (66, 90)),
            near=((92, 100), (80, 114), (54, 118)), far=((66, 100), (44, 112), (24, 119)), hanky=None, fingers=(160, 185, 212), far_fingers=(160, 185, 212),
            rocks=((92, 65, 11), (106, 59, 12), (119, 66, 11), (129, 78, 9)),
            tail=((122, 106), (138, 109), (149, 97), (151, 80), (147, 64)),
        ),
        # 고개를 젖히고 엉엉 운다
        "cast": replace(
            IDLE, head=(80, 57), tilt=42, gape=16, drop=22, eyes="wail", cup=False,
            neck=((86, 98, 24), (86, 86, 21), (88, 72, 17)),
            shawl=((70, 78), (84, 72), (100, 74), (108, 88), (110, 104), (98, 110), (86, 108), (74, 102), (66, 92)),
            near=((94, 100), (82, 116), (56, 117)), far=((70, 94), (48, 96), (32, 80)), hanky=(30, 74, 24), fingers=(160, 185, 212), far_fingers=(60, 95, 130),
            rocks=((103, 60, 10), (114, 64, 11), (124, 74, 9), (131, 84, 8)),
            tail=((122, 108), (138, 113), (150, 102), (153, 86), (150, 71)),
        ),
        "hurt": replace(
            IDLE, head=(67, 48), tilt=20, gape=8, drop=12, eyes="ouch", cup=False,
            neck=((86, 96, 24), (80, 80, 20), (76, 62, 16)),
            shawl=((68, 70), (82, 61), (96, 65), (105, 80), (108, 100), (96, 106), (84, 101), (73, 92), (64, 82)),
            near=((92, 94), (72, 106), (48, 96)), far=((66, 92), (46, 88), (28, 74)), hanky=None, fingers=(110, 150, 190), far_fingers=(80, 120, 160),
            tail=((122, 108), (139, 112), (150, 101), (152, 84), (146, 69)), sway=6,
        ),
    },
    {
        "idle": SINK,
        "breathe": replace(
            SINK, head=(57, 72), eyes="shut",
            body=((50, 106), (62, 89), (86, 78), (108, 80), (128, 90), (140, 106), (142, 126), (54, 128), (44, 117)),
            rocks=((86, 74, 11), (100, 69, 12), (115, 77, 11), (127, 90, 9)),
            tail=((124, 112), (138, 118), (149, 113), (155, 100), (155, 86)), sway=3, hanky=(29, 101, 14, 0.8),
        ),
        "strike": replace(
            SINK, head=(59, 72), tilt=4, gape=32, drop=18, eyes="sly", hanky=None,
            neck=((88, 106, 22), (80, 98, 19), (72, 86, 16)),
            shawl=((68, 90), (82, 80), (96, 81), (106, 93), (108, 109), (96, 113), (84, 111), (74, 105), (66, 98)),
            near=((90, 106), (78, 114), (52, 116)), far=((66, 106), (44, 112), (24, 114)), fingers=(160, 185, 212), far_fingers=(160, 185, 212),
            tail=((124, 110), (139, 112), (150, 100), (152, 83), (147, 68)), sway=5,
        ),
        "hurt": replace(
            SINK, head=(66, 68), tilt=18, gape=8, drop=12, eyes="ouch", cup=False, hanky=None,
            neck=((88, 106, 22), (82, 96, 19), (76, 82, 16)),
            near=((90, 106), (70, 112), (46, 104)), far=((66, 104), (44, 100), (26, 88)), fingers=(110, 150, 190), far_fingers=(80, 120, 160),
            shawl=((68, 88), (82, 79), (96, 81), (106, 93), (108, 109), (96, 113), (84, 110), (74, 104), (64, 97)),
        ),
        # 밑에 깔린 이가 들썩여 엉덩이가 붕 뜬다
        "spit": replace(
            SINK, head=(72, 50), tilt=10, gape=10, drop=14, eyes="wide", cup=False, hanky=None,
            body=((60, 82), (72, 62), (92, 48), (112, 48), (128, 60), (136, 78), (128, 94), (108, 92), (84, 98), (64, 102), (56, 94)),
            neck=((84, 82, 21), (80, 72, 19), (73, 60, 16)),
            shawl=((66, 66), (80, 56), (94, 57), (104, 69), (107, 85), (95, 90), (83, 88), (72, 82), (63, 75)),
            near=((90, 80), (78, 94), (56, 98)), far=((66, 82), (42, 88), (22, 78)), fingers=(170, 210, 250), far_fingers=(100, 140, 180),
            haunch=(118, 84), foot=(108, 104), toes=200, sway=-7,
            rocks=((90, 46, 11), (104, 40, 12), (119, 46, 11), (130, 58, 9)),
            tail=((124, 82), (140, 84), (151, 72), (152, 55), (146, 41)),
        ),
    },
]


def pool(a: Big, front: bool, up: float = 0) -> None:
    """강물. 뒤쪽 물낯을 먼저 깔고, 몸을 그린 뒤 앞쪽 물이 배를 덮는다"""
    if not front:
        a.ell(80, 116, 77, 8.6, POOL[1:3], sep=INK, full=True, bias=0.1)
        return
    top = 117.6 - up + np.sin(a.xx * 0.33) * 1.1 + np.sin(a.xx * 0.13 + 1) * 1.1
    side = np.abs(a.xx - 80) / 77
    m = (a.yy > top) & (side < 1) & (a.yy < 116 + 9 * np.sqrt(np.clip(1 - side**2, 0, 1)))
    paint(a, m, WATER[1])
    paint(a, m & (a.yy < top + 4), WATER[2])
    paint(a, m & (a.yy < top + 1.4), WATER[4])
    rng = np.random.default_rng(11)
    for _ in range(11):
        x, y = rng.integers(18, 140), rng.integers(120, 124)
        a.line([(x, y), (x + int(rng.integers(3, 8)), y)], WATER[3], m & (a.yy > top + 3))


def froth(a: Big, spots: Sequence[tuple[float, float, float]]) -> None:
    """뽀글거리며 올라온 물거품"""
    for x, y, r in spots:
        m = blob(a, x, y, r, r, [WATER[3], WATER[4], P["foxfire"][3]], bias=0.05)
        if r > 2.4:
            paint(a, m & (np.hypot(a.xx - x, a.yy - y) < r - 1.6) & (a.yy > y - r * 0.3), WATER[3])
        a.stamp(x - r * 0.4, y - r * 0.5, [(0, 0)] if r < 3 else [(0, 0), (1, 0), (0, 1)], WHITE)


def sandal(a: Big, x: float, y: float, rot: float = 0) -> None:
    """물에 뜬 짚신 한 짝. 밑에 누가 깔렸다는 표시다"""
    a.pose(rot, (x, y))
    m = blob(a, x, y, 10, 4.6, [PAPER[0], PAPER[1], PAPER[2], PAPER[3]], bias=0.16)
    a.ell(x + 2.6, y - 0.8, 5.6, 2.4, [INK, DIRT[0]], clip=m)
    # 앞코의 짚 올과 발등을 죄는 붉은 끈
    for i in (-8, -6, -4):
        a.line([(x + i, y - 3), (x + i + 1, y + 3)], PAPER[0], m)
    a.limb([(x - 2, y - 4), (x + 1, y + 1), (x - 1, y + 4)], [0.8] * 3, [RED[2]], clip=m)
    a.pose()


def jet(a: Big, pts: Sequence[Pt], r: float) -> None:
    """솟구치는 눈물 줄기. 굵기가 고르면 호스로 보인다. 꼭대기에서 불룩하고 끝은 가늘게 흩어진다"""
    t = np.linspace(0, 1, len(pts))
    rr = r * np.interp(t, [0, 0.45, 0.75, 1], [0.6, 1.2, 0.9, 0.2])
    # 꼭대기에서 갈라져 나온 물갈기
    s = spline([(*p, k) for p, k in zip(pts, rr)], 20)
    for k, ln in ((0.3, 5), (0.42, 6), (0.56, 6), (0.7, 5)):
        i = int(k * (len(s) - 1))
        (x, y, w), (x2, y2, _) = s[i], s[i + 4]
        d = math.hypot(x2 - x, y2 - y) or 1
        ux, uy = (x2 - x) / d, (y2 - y) / d
        # 휘어 나가는 바깥쪽
        n = 1 if pts[-1][0] > pts[0][0] else -1
        ox, oy = uy * n, -ux * n
        a.limb([(x, y), (x + ox * w + ux * ln * 0.5, y + oy * w + uy * ln * 0.5), (x + ox * (w + 1.6) + ux * ln * 1.4, y + oy * (w + 1.6) + uy * ln * 1.4)], [w * 0.8, 1.5, 0.5], [BLUE[3], BLUE[4], WHITE], bias=0.2)
    a.limb(pts, rr.tolist(), [BLUE[2], BLUE[3], BLUE[4], WHITE], bias=0.12)


def tears(a: Big, spots: Sequence[tuple[float, float, float]]) -> None:
    for x, y, k in spots:
        a.limb([(x, y - 4 * k), (x, y)], [0.5, 2.8 * k], [BLUE[3], BLUE[4], WHITE], bias=0.1)


def rubble(a: Big, x: float, y: float, r: float, seed: int) -> None:
    rng = np.random.default_rng(seed)
    m = slab(a, [polar((x, y), t, r * k) for t, k in zip(range(0, 360, 52), rng.uniform(0.8, 1.15, 7))], [STEEL[0], STEEL[1], STEEL[2], STEEL[3]], r * 0.8, False, 0.1)
    a.line([(x - r * 0.3, y - r * 0.5), (x, y), (x - r * 0.1, y + r * 0.5)], STEEL[0], m)


def gagged() -> Big:
    """돌을 물어 이가 얼얼해 턱을 감싸 쥐고 나뒹군다. 배가 위로 간다"""
    a = Quick(FW, FH)
    clip = a.yy < KFOOT
    king_tail(a, [(128, 106), (142, 116), (153, 108), (154, 94), (146, 86)])
    for i, (x, y, r) in enumerate(((84, 114, 10), (100, 117, 11), (117, 117, 11), (132, 111, 9))):
        boulder(a, x, y, r, 3 + i * 4)
    # 허공을 차는 뒷다리
    def kick(hip: Pt, knee: Pt, foot: Pt, deg: float, far: bool) -> None:
        c = HIDE_FAR if far else HIDE
        for t in (-30, 0, 30):
            q = polar(foot, deg + t, 7.4)
            part(a, [q, polar(q, deg + t, 5)], [2.2, 0.7], [IV[1], IV[2], IV[3]], 0.1)
            part(a, [foot, q], [3.6, 3], c, 0.1)
        m = part(a, [hip, knee, foot], [14, 9.6, 5.6], c, 0.02)
        if not far:
            hide_marks(a, m, HIDE)

    kick((112, 84), (104, 62), (92, 50), 120, True)
    m = a.shape([(62, 112), (66, 90), (84, 76), (106, 73), (126, 82), (136, 98), (132, 112), (112, 117), (84, 118)], n=10) & clip
    a.puff(m, HIDE, 18, sep=INK, full=True)
    hide_marks(a, m, HIDE)
    b = a.shape([(64, 100), (72, 84), (88, 76), (106, 73), (124, 81), (130, 92), (112, 97), (88, 100), (72, 108)], n=10) & m
    a._sep(b, LEAF[0], True)
    a.puff(b, PLATE, 9, bias=0.02)
    for x in range(74, 128, 9):
        a.line([(x - 2, 72), (x + 1, 88), (x - 1, 108)], PAPER[0], b)
    kick((124, 98), (134, 74), (128, 54), 80, False)
    king_arm(a, ((78, 88), (62, 66), (40, 66)), (200, 230, 255), True)
    crepe(a, ((66, 76), (78, 72), (88, 80), (92, 96), (90, 110), (78, 116), (66, 112), (60, 96)))
    king_head(a, replace(IDLE, head=(62, 88), tilt=16, eyes="dizzy", mouth="hold", cup=False))
    # 두 손으로 얼얼한 턱을 감싼다
    king_arm(a, ((82, 104), (64, 116), (40, 105)), (60, 95, 130))
    plug(a, 6)
    return a


def splash(a: Big, x: float, y: float, sprays: Sequence[tuple[float, float, float]]) -> None:
    for dx, dy, r in sprays:
        a.limb([(x, y), (x + dx * 0.4, y + dy * 0.8), (x + dx, y + dy)], [r * 1.5, r, 0.6], [WATER[2], WATER[3], WATER[4], WHITE], sep=INK, full=True, bias=0.1)


def flourish(a: Big, row: int, name: str) -> None:
    """외곽선을 두른 뒤에 얹는 눈물, 물방울, 움직임 선"""
    white = lambda *ls: streak(a, ls, IV[3])
    if name == "ready":
        white([(3, 18), (8, 22), (13, 23)], [(2, 40), (9, 40)], [(4, 62), (9, 58), (14, 57)], [(16, 8), (19, 13)])
        over(a, lambda c: tears(c, [(108, 44, 0.8)]))
    elif name == "strike":
        white([(3, 34), (3, 26), (8, 18)], [(8, 36), (8, 30), (12, 24)])
        if row == 0:
            over(a, lambda c: hanky(c, 118, 20, -50, 0.8))
        over(a, lambda c: tears(c, [(84, 34, 1), (96, 44, 0.8)]))
    elif name == "cast":
        # 줄기는 머리 뒤로 솟는다. 앞에 두면 감은 눈과 눈썹을 다 가린다
        c = Big(a.w, a.h)
        jet(c, [(94, 34), (88, 13), (64, 8), (36, 18), (20, 52)], 3)
        jet(c, [(108, 46), (108, 17), (123, 8), (140, 20), (149, 54)], 3.4)
        jet(c, [(110, 46), (117, 28), (126, 25), (134, 36), (138, 58)], 2)
        a.under(c.outline())
        over(a, lambda c: tears(c, [(19, 62, 1.2), (9, 48, 0.8), (27, 47, 0.8), (150, 66, 1.2), (139, 69, 1), (154, 38, 0.8), (124, 42, 0.8), (46, 26, 0.8)]))
    elif name == "hurt":
        over(a, lambda c: teacup(c, 108, 28 + row * 14, 1, 34))
        over(a, lambda c: tears(c, [(98, 26 + row * 14, 0.9), (120, 34 + row * 14, 1), (124, 22 + row * 14, 0.7)]))
        star(a, (6, 22 + row * 14), (34, 8 + row * 14), (136, 50))
    elif name == "gag":
        over(a, lambda c: [rubble(c, 14, 116, 7.4, 4), rubble(c, 26, 120, 3.6, 6), rubble(c, 5, 121, 2.6, 8)])
        over(a, lambda c: teacup(c, 66, 38, 0, -28))
        over(a, lambda c: tears(c, [(76, 46, 0.9), (52, 44, 0.8)]))
        star(a, (4, 52), (112, 34), (24, 44))
        white([(144, 60), (150, 68), (153, 76)], [(146, 52), (153, 61)], [(104, 40), (100, 36)])
    if row == 1:
        if name == "spit":
            over(a, lambda c: splash(c, 36, 119, [(-20, -20, 3.4), (-9, -28, 3.8), (6, -20, 3.4)]))
            over(a, lambda c: splash(c, 132, 119, [(-8, -18, 3.2), (6, -28, 3.8), (17, -18, 3.2)]))
            over(a, lambda c: froth(c, [(70, 111, 5), (84, 114, 7), (99, 111, 5), (60, 118, 4), (111, 118, 4), (92, 102, 3.4), (77, 102, 2.4), (105, 101, 2)]))
            over(a, lambda c: sandal(c, 14, 20, -52))
            over(a, lambda c: froth(c, [(8, 94, 2.4), (30, 86, 2), (147, 92, 2.4), (126, 96, 2)]))
            white([(8, 36), (7, 44)], [(14, 36), (14, 42)])
        else:
            k = 1 if name == "breathe" else 0
            # 배 옆에서 뽀글거린다
            over(a, lambda c: froth(c, [(56, 116 - k, 4.4 + k * 0.6), (64, 117, 3.4), (47, 118, 3 - k * 0.8), (59, 108 - k * 3, 2.6), (66, 110 - k * 2, 1.8 + k * 0.6)]))
            over(a, lambda c: sandal(c, 14, 117 + k, -6 + k * 10))


COLS = (
    ("idle", "breathe", "ready", "strike", "cast", "hurt", "gag"),
    ("idle", "breathe", "strike", "hurt", "spit"),
)


def weepcroc(row: int, name: str) -> Big:
    a = gagged() if name == "gag" else king(ROWS[row][name], row == 1)
    a = finish(a, KFOOT)
    flourish(a, row, name)
    return a


def king_rows() -> list[list[Big]]:
    return [[weepcroc(i, n) for n in cols] for i, cols in enumerate(COLS)]


# ================================================================ 노리개
def charm() -> Cv:
    """악어 눈물. 은고리에 매단 눈물 모양 유리구슬. 24x24"""
    a = Big(24, 24)
    ring = [polar((12, 6), t, 4) for t in np.linspace(0, 360, 17)]
    a.limb(ring, [0.95] * 17, STEEL[2:], sep=INK, full=True, bias=0.15)
    # 꼭지를 따로 달면 물약병으로 보인다. 뾰족한 끝을 고리에 바로 꿴다
    m = a.limb([(12, 8), (12, 12), (12, 17)], [0.6, 2.4, 5.4], BLUE[1:], sep=INK, full=True, bias=0.06)
    # 유리 속에 갇힌 작은 물방울과 아래쪽으로 새는 빛
    a.limb([(14, 16), (14, 18.4)], [0.5, 1.3], [FF[2], FF[3]], clip=m)
    a.line([(9, 20), (11, 21), (14, 21)], BLUE[4], m)
    a.px([(10, 13), (9, 15), (8, 17), (9, 16), (9, 14), (8, 16)], WHITE)
    return a.outline().cv


# ================================================================ 검사와 저장
# 이빨고기는 떠 있다. 턱을 벌릴 때만 아래턱이 낮게 내려온다
AIR: dict[str, dict[int, tuple[int, int]]] = {
    "croc": {3: (0, 3)},
    "piranha": {f: (3 if f == 3 else 6 if f == 4 else 8, 14) for f in range(5)},
    "piranha+1": {f: (8, 14) for f in range(5)},
    "piranha+2": {f: (8, 14) for f in range(5)},
}


def check_king(name: str, a: Big) -> None:
    """boss_kit의 검사는 바닥선이 109로 정해져 있어 이 칸의 바닥으로 다시 본다"""
    px = np.array(a.cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    low = int(np.nonzero(px[:, :, 3])[0].max())
    assert low == KFOOT, f"{name}: 발바닥 y={low}, 기대 {KFOOT}"


def show(out: Path, mobs: Image.Image, king_: Image.Image) -> None:
    """풀밭과 굴 바탕에 4배와 1배로 모아 본다"""
    one = Image.new("RGBA", (FW * 4, 288 + FH * 4), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 0))
    one.alpha_composite(charm().im, (256, 12))
    # 줄이 길어 넷과 셋으로 나눈다
    for i in range(2):
        one.alpha_composite(king_.crop((0, FH * i, FW * 4, FH * (i + 1))), (0, 288 + FH * 2 * i))
        one.alpha_composite(king_.crop((FW * 4, FH * i, FW * 7, FH * (i + 1))), (0, 288 + FH * (2 * i + 1)))
    for name, bg in (("field", "#606c3c"), ("cave", "#30281f")):
        preview(one, out / f"crocriver_{name}.png", 3, bg)
        preview(one, out / f"crocriver_{name}_1x.png", 1, bg)
        preview(mobs, out / f"mobs_{name}.png", 5, bg)
        preview(king_, out / f"king_{name}.png", 2, bg)
    preview(charm().im, out / "charm.png", 12, "#30281f")
    dark = np.array(one)
    dark[dark[:, :, 3] > 0] = rgba(INK)
    preview(Image.fromarray(dark, "RGBA"), out / "silhouette.png", 2, "#ccc4b4")


def main() -> None:
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        check(name, sheet([row], 48, 48), air=AIR.get(name, (0, 0)))
        rows.append(row)
    mobs = sheet(rows, 48, 48)
    kings = king_rows()
    for i, row in enumerate(kings):
        for n, a in zip(COLS[i], row):
            check_king(f"weepcroc {i}줄 {n}", a)
    big = sheet([[a.cv for a in row] for row in kings], FW, FH)
    for im in (big, charm().im):
        assert not off_palette(im), off_palette(im)
    top = int(np.nonzero(np.array(kings[0][0].cv.im)[:, :, 3])[0].min())
    save(mobs, "mobs_crocriver.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_weepcroc.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), mobs, big)


if __name__ == "__main__":
    main()
