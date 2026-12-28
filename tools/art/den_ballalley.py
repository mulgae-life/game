"""곁 사냥터 "짚공 골목": 누렁이, 베개, 지우개, 부침개와 왕 공 무는 개, 잇자국 난 짚공 아이콘.

실행: python3 tools/art/den_ballalley.py [--preview 폴더]
결과: public/assets/mobs_ballalley.png(48x48, 다섯 칸씩 여섯 줄. 둘째 줄은 떡 앞의 누렁이, 여섯째 줄은 한쪽이 익은 부침개)
      public/assets/boss_balldog.png(176x144, 세 줄. 빈 입 여섯 칸, 공을 문 여섯 칸, 뻗은 세 칸)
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
from den_yarnyard import blob, drop, look, over, part, slab, star, streak
from mob_kit import WHITE, Pt, Ramp, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet
from tiger_clocktiger import Rig

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, FOX = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["fox"]
RED, ROSE, BRASS, BLUE, TEAL, HEAL = P["red"], P["rose"], P["brass"], P["blue"], P["teal"], P["heal"]
STEEL, NIGHT, FIRE, LEAF = P["steel"], P["night"], P["fire"], P["leaf"]

FW = FH = 48
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

LG = {
    "k": INK, "w": WHITE, "i": IV[2], "I": IV[3], "g": IV[1], "r": RED[2], "d": RED[0], "t": ROSE[2], "T": ROSE[1],
    "b": BLUE[4], "B": BLUE[3], "y": BRASS[3], "n": LACQ[2], "a": FOX[1], "o": FOX[2], "O": FOX[3], "s": PAPER[2], "S": PAPER[1],
}
SNOW = [IV[1], IV[2], IV[3], WHITE]
SAEK = [RED[2], BRASS[3], BLUE[3], WHITE, TEAL[2]]
SAEK_DIM = [RED[1], BRASS[1], BLUE[2], IV[2], TEAL[1]]
STRAW = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]


def grow(m: np.ndarray) -> np.ndarray:
    p = np.pad(m, 1)
    return (p | np.roll(p, 1, 0) | np.roll(p, -1, 0) | np.roll(p, 1, 1) | np.roll(p, -1, 1))[1:-1, 1:-1]


def crumbs(a: Big, pts: Sequence[tuple[int, int]], rows: Sequence[str]) -> None:
    for x, y in pts:
        a.cv.grid(x, y, rows, LG)


# ================================================================ 누렁이
YEL = [FOX[1], FOX[2], FOX[3], P["fire"][4]]
YEL_FAR = [FOX[0], FOX[1], FOX[2]]
CREST = [LACQ[3], FOX[1], FOX[2]]  # 접힌 귀. 머리보다 한 단계 짙어야 귀로 읽힌다
YEYE = {
    # 골목을 지키는 매서운 눈
    "guard": ["kkk...kk.", ".kkk.kkkk", "wwkk.wkkw", "wkkw.wkkw", ".ww...ww."],
    "shut": [".........", ".........", "kkkk.kkkk", ".kk...kk.", "........."],
    "keen": ["kk.....kk", "wkkk.kkkw", "wkkw.wkkw", "wkkw.wkkw", ".ww...ww."],
    "bite": ["kkk...kkk", "wkkk.kkkw", "wwkk.wkkw", ".ww...ww."],
    "yelp": ["kk.....kk", "..kk.kk..", "..kk.kk..", "kk.....kk"],
    # 떡 앞에서 반짝이는 눈
    "awe": [".aa....aa.", "..........",".kk....kk.", "kwwk..kwwk", "kwkk..kwkk", "kkkk..kkkk", "kkwk..kkwk", ".kk....kk."],
    "beg": ["..a....a..", ".a......a.", "..........",".kk....kk.", "kwwk..kwwk", "kwkk..kwkk", "kkkk..kkkk", "kkwk..kkwk", ".kk....kk."],
    "melt": ["...........", "..kk...kk..", ".k..k.k..k.", ".k..k.k..k."],
}


def ydog_paw(a: Rig, x: float, y: float, far: bool = False) -> None:
    part(a, [(x + 0.6, y), (x - 1.4, y + 0.3)], [2.2, 2.0], [IV[0], IV[1], IV[2]] if far else SNOW[1:], 0.1)


def ydog_leg(a: Rig, pts: Sequence[Pt], far: bool = False, rr: Sequence[float] = (3.4, 2.4, 2.1)) -> None:
    part(a, pts, list(rr)[: len(pts)] if len(pts) == 3 else [rr[0], rr[2]], YEL_FAR if far else YEL, 0.02)
    ydog_paw(a, *pts[-1], far)


def ydog_head(a: Rig, x: float, y: float, mood: str, mouth: str = "shut", rot: float = 0, back: float = 0, fold: float = 0) -> None:
    """(x, y)는 머리통 가운데. back은 선 귀가 뒤로 눕는 정도, fold는 접힌 귀가 들썩이는 정도"""
    a.push(rot, (x, y))

    def h(u: float, v: float) -> Pt:
        return x + u, y + v

    slab(a, [h(-7.6, -3), h(-7 + back, -13 + back * 0.5), h(-0.6, -6)], YEL, 3, False, -0.1)
    a.poly([h(-5.8, -5), h(-6 + back, -10 + back * 0.5), h(-2.8, -6)], ROSE[1])
    if mouth in ("bite", "yelp"):
        ln = 5.4 if mouth == "bite" else 3
        # 아래턱이 귀밑에서 떨어지며 입속이 훤히 보인다
        part(a, [h(0, 6), h(-5, 7.6 + ln), h(-9.6, 8 + ln)], [3.6, 2.6, 2], SNOW, 0.05)
        q = a.shape([h(-12.4, 4), h(-1, 4), h(0, 6.4), h(-4.4, 6.8 + ln), h(-10, 7.2 + ln)], False)
        a._sep(q, INK, True)
        paint(a, q, RED[0])
        a.ell(*h(-6.4, 6.6 + ln), 3.6, 2, [ROSE[1], ROSE[2]], clip=q, bias=0.2)
    m = blob(a, x, y, 9.4, 8.2, YEL, bias=0.06)
    # 볼과 주둥이의 흰 털
    if mouth not in ("bite", "yelp"):
        a.swap(m & (np.hypot((a.xx - a.at(*h(-4, 6))[0]) / 8, (a.yy - a.at(*h(-4, 6))[1]) / 4.6) < 1), YEL, SNOW)
    s = a.limb([h(-4.6, 3.4), h(-9.4, 3.5)], [3.9, 3.5], SNOW, sep=FOX[2], full=True, bias=0.1)
    if mouth == "shut":
        a.line([h(-12, 6.4), h(-8, 6.8), h(-4.4, 5.4)], INK, m | s)
    elif mouth == "drool":
        a.line([h(-12, 5.6), h(-8, 7), h(-4, 5)], INK, m | s)
    elif mouth == "bite":
        a.line([h(-12, 7), h(-7, 7.6), h(-2, 6.8)], INK)
        for u in (-11, -4):
            a.px([h(u, 7.4), h(u + 1, 7.4), h(u, 8.4), h(u + 1, 8.4), h(u + 0.4, 9.4)], WHITE)
        a.px([h(-9.4, 10.6), h(-9.4, 11.4)], WHITE)
    a.pop()
    a.cv.grid(a.ip(*h(-13.4, 0.4))[0], a.ip(*h(-13.4, 0.4))[1], ["kkkk", "kwkk", ".kk."], LG)
    a.push(rot, (x, y))
    # 반쯤 서다가 앞으로 꺾인 귀. 통째로 늘어뜨리면 모자로 보인다
    slab(a, [h(3.4, -5.6), h(5.4, -11 - fold), h(9.4, -10.6 - fold), h(10.4, -2.6)], YEL_FAR, 3, False, 0.1)
    # 꺾인 끝은 세모로 뾰족해야 한다. 네모나면 머리에 얹은 상자로 보인다
    slab(a, [h(4.4, -12 - fold), h(8, -12.6 - fold), h(10.6, -10.6 - fold), h(6.6, -7 - fold), h(0.8 - fold * 2.4, -3.6 - fold * 2.4)], CREST, 3, False, 0.15)
    a.pop()
    look(a, x - 2.6, y - 1.4, YEYE[mood], LG)


def ydog_collar(a: Rig, pts: Sequence[Pt], tag: Pt, swing: float = 0) -> None:
    """새끼줄 목걸이와 나무 이름표"""
    m = part(a, pts, [1.7] * len(pts), STRAW, 0.1)
    paint(a, m & ((a.xx.astype(int) + a.yy.astype(int)) % 3 == 0), DIRT[2])
    x, y = tag
    a.push(swing, tag)
    b = a.board([(x - 2.4, y + 0.6), (x + 2.4, y + 0.6), (x + 2.4, y + 6), (x - 2.4, y + 6)], [LACQ[2], LACQ[3], LACQ[4]], 2, 0.1)
    a.line([(x - 1, y + 2.6), (x, y + 3.4), (x + 1, y + 2.6)], PAPER[3], b)
    a.pop()


def ydog_tail(a: Rig, pts: Sequence[Pt]) -> None:
    part(a, pts, [2.4, 2.9, 2.7, 1.5], YEL, 0.05)


def yellowdog(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f
        ydog_tail(a, [(37, 28), (42.6, 24), (43 - b * 2, 17), (38 + b * 4, 14.6 - b * 2)])
        ydog_leg(a, [(24, 34), (24, 42.4)], True)
        ydog_leg(a, [(33, 34), (33.4, 42.4)], True)
        m = part(a, [(20, 31 + b), (28, 32 + b * 0.6), (36, 31)], [6.6, 6, 6.4], YEL, 0.02)
        a.swap(m & (a.yy > 34 + b), YEL, SNOW)
        ydog_leg(a, [(19, 35), (17.6, 42.4)])
        ydog_leg(a, [(38, 33), (40.6, 38), (38.8, 42.4)], False, (5, 2.8, 2.1))
        part(a, [(20, 30 + b), (17, 25 + b)], [6, 6.6], YEL)
        ydog_collar(a, [(12.6, 32 + b), (18, 34.4 + b), (23.6, 30 + b), (25, 25 + b)], (17, 33 + b), b * 14)
        ydog_head(a, 15, 21.6 + b * 1.6, "shut" if b else "guard", fold=b * 0.6)
    elif f == 2:
        # 앞발을 낮추고 엉덩이를 든다
        ydog_tail(a, [(38, 24), (42.6, 18), (41, 11), (36, 9)])
        ydog_leg(a, [(24, 38), (16, 42.4)], True)
        ydog_leg(a, [(34, 32), (35, 42.4)], True)
        m = part(a, [(21, 36), (30, 32), (37, 27)], [6, 6, 6.6], YEL, 0.02)
        a.swap(m & (a.yy > 45 - a.xx * 0.36), YEL, SNOW)
        ydog_leg(a, [(20, 40), (9.4, 42.4)])
        ydog_leg(a, [(39, 30), (42.4, 37), (40.4, 42.4)], False, (5, 2.8, 2.1))
        ydog_collar(a, [(14, 38), (20, 40), (25, 36), (26, 31)], (22, 38), -14)
        ydog_head(a, 16, 28.6, "keen", "shut", 0, 1.4)
    elif f == 3:
        # 뛰어올라 문다
        ydog_tail(a, [(37, 27), (42, 28), (45, 24), (44, 19)])
        ydog_leg(a, [(24, 27), (14, 33), (8, 32)], True)
        ydog_leg(a, [(34, 32), (41, 37), (42.6, 41)], True)
        m = part(a, [(22, 22), (29, 26), (35, 31)], [6.6, 6.2, 6], YEL, 0.02)
        a.swap(m & (a.yy > 12 + a.xx * 0.62), YEL, SNOW)
        ydog_leg(a, [(21, 28), (13, 38), (7, 39.4)])
        ydog_leg(a, [(34, 34), (31, 40), (35, 42.6)], False, (5, 2.8, 2.1))
        ydog_collar(a, [(16, 28), (21, 29), (26, 24), (26, 18)], (24, 27), -30)
        ydog_head(a, 18.4, 15.6, "bite", "bite", -6, 5, 1.4)
    else:
        # 꼬리를 배 밑으로 말고 깨갱
        ydog_leg(a, [(25, 36), (27, 42.4)], True)
        ydog_leg(a, [(33, 36), (31, 42.4)], True)
        m = part(a, [(22, 31), (29, 29), (36, 33)], [6.4, 6.2, 6.6], YEL, 0.02)
        a.swap(m & (a.yy > 34), YEL, SNOW)
        ydog_leg(a, [(20, 36), (15, 42.4)])
        ydog_leg(a, [(38, 36), (41.6, 40), (40, 42.4)], False, (5, 2.8, 2.1))
        ydog_tail(a, [(41, 34), (40.6, 40), (33, 40.6), (27, 37.4)])
        part(a, [(21, 30), (19, 24)], [6, 6.4], YEL)
        ydog_collar(a, [(15, 31), (20, 33.4), (25.6, 29), (27, 24)], (20, 32), 24)
        ydog_head(a, 18, 20, "yelp", "yelp", 12, 5, -1)
    plug(a, 3)
    b2 = finish(a, FOOT)
    if f == 1:
        streak(b2, [[(46, 11), (46, 15)], [(33, 10), (35, 8)]])
    elif f == 2:
        streak(b2, [[(2, 24), (4, 26)], [(1, 31), (3, 31)], [(45, 9), (43, 6)], [(35, 4), (37, 4)]])
    elif f == 3:
        streak(b2, [[(35, 12), (42, 15)], [(33, 17), (38, 19)], [(17, 44), (25, 44)]])
        streak(b2, [[(1, 15), (3, 17)], [(3, 9), (5, 12)]], BRASS[3])
    elif f == 4:
        star(b2, 5, 10)
        star(b2, 38, 12)
        drop(b2, 31, 14)
    return b2


def yellowdog1(f: int) -> Big:
    """떡 앞의 누렁이. 얌전히 앉아 넋을 놓았다"""
    a = Rig(FW, FH)
    # (머리, 기울기, 꼬리 끝, 앞발)
    hx, hy, rot = ((18, 20, 16), (17, 21.4, -10), (17, 19.6, 16), (15, 21.6, 10), (20, 19.6, 8))[f]
    tail: list[Pt] = {
        0: [(34, 40), (40, 40), (44, 35), (42, 30)], 1: [(34, 40), (40, 42), (44.6, 41), (45, 37)],
        2: [(34, 40), (39, 38), (41, 32), (38, 28)], 3: [(34, 40), (40, 42), (44.6, 41), (45, 37)], 4: [(34, 41), (39, 42.6), (43, 42), (45, 39)],
    }[f]
    ydog_tail(a, tail)
    ydog_leg(a, [(23, 32), (22.6, 42.4)], True)
    body = slab(a, [(17, 25), (25, 23), (32, 29), (36, 37), (34, 44), (22, 44), (17, 38), (15, 31)], YEL, 9, True, 0.04)
    a.swap(body & (a.xx < 21 + (a.yy - 28) * 0.1) & (a.yy > 26), YEL, SNOW)
    # 접어 앉은 뒷다리
    part(a, [(31, 38), (29, 39)], [6, 5.4], YEL, 0.04)
    ydog_paw(a, 26, 42.4)
    if f in (0, 1, 4):
        ydog_leg(a, [(18, 33), (16.6, 42.4)] if f != 4 else [(18, 33), (12, 35), (8, 32)])
    # 이름표를 오른쪽으로 비켜 달아 입에서 떨어지는 침과 떼어 놓는다
    ydog_collar(a, [(12.6, 30), (17, 32), (23, 30.6), (27.4, 26)], (20.6 if f != 1 else 19, 31), rot * 0.6)
    ydog_head(a, hx, hy, {0: "awe", 1: "melt", 2: "awe", 3: "beg", 4: "yelp"}[f], "yelp" if f == 4 else "drool", rot, 0 if f != 4 else 5, 0.6 if f == 2 else 0)
    if f == 2:
        ydog_leg(a, [(18, 34), (12, 35.4), (9.6, 32)])
    elif f == 3:
        ydog_leg(a, [(18, 34), (11, 35.4), (4.6, 33.4)])
    plug(a, 3)
    b2 = finish(a, FOOT)

    def drool(c: Rig) -> None:
        x, y = {0: (9, 26), 1: (8, 29), 2: (8, 25), 3: (5, 26)}[f]
        ln = {0: 10, 1: 8, 2: 4, 3: 4}[f]
        c.line([(x, y), (x, y + ln)], BLUE[4])
        c.cv.rect(x, y + ln, 2, 2, BLUE[4])
        c.cv.px(x, y + ln, WHITE)

    if f != 4:
        over(b2, drool)
        # 도는 꼬리
        streak(b2, [[(46, 30), (45, 27), (42, 25)], [(38, 44), (41, 44)]] if f in (0, 2) else [[(46, 33), (44, 30)], [(38, 36), (41, 37)]])
        star(b2, 5 if f != 3 else 3, 12 if f != 1 else 14, WHITE)
        if f in (0, 2):
            star(b2, 32, 9, WHITE)
    else:
        star(b2, 6, 8)
        star(b2, 38, 14)
        crumbs(b2, [(4, 25), (1, 19)], [".k.", "kbk", "kbk", ".k."])
    return b2


# ================================================================ 베개
CRIM = [RED[0], RED[1], RED[2], RED[3]]
QUILT = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
PFACE = {
    "sleep": ["k..k...k..k", "kkkk...kkkk", ".kk.....kk.", "...........", "tt.kkkkk.tt", "tt.kdddk.tt", "...kdttk...", "....kkkb...", "......b...."],
    "snore": ["...........", "kkkk...kkkk", ".kk.....kk.", "...........", "tt..kkk..tt", "tt..kdk..tt", "....kkk....", "...........", "..........."],
    "puff": ["k..k...k..k", "kkkk...kkkk", ".kk.....kk.", "ttt.....ttt", "ttttkkktttt", "ttttkdktttt", ".tt.kkk.tt."],
    "flop": ["k..k...k..k", "kkkk...kkkk", ".kk.....kk.", "...........", "ttkkkkkkktt", "ttkdddddktt", "..kddttdk..", "...kkkkk..."],
    "burst": [".kkk..kkk.", "kwwwkkwwwk", "kwkwkkwkwk", "kwwwkkwwwk", ".kkk..kkk.", "t..kkkk..t", "...kddk...", "....kk...."],
}


def pillow_end(a: Rig, x: float, y: float, rx: float, ry: float) -> None:
    """색동 베갯모"""
    def square(d: float) -> list[Pt]:
        w, h, c = rx - d, ry - d, max(0.0, 1.6 - d * 0.5)
        return [(x - w, y - h + c), (x - w + c, y - h), (x + w - c, y - h), (x + w, y - h + c), (x + w, y + h - c), (x + w - c, y + h), (x - w + c, y + h), (x - w, y + h - c)]

    # 둥글면 통나무로, 가운데를 희게 비우면 놀이패로 보인다. 모난 테 안을 색동 줄로 채운다
    slab(a, square(0), [BRASS[1], BRASS[3]], 4, False, 0.2)
    m = a.shape(square(1.2), False)
    x0, y0 = a.at(x, y)
    u = (a.xx - x0) * math.cos(a.ang) + (a.yy - y0) * math.sin(a.ang)
    v = -(a.xx - x0) * math.sin(a.ang) + (a.yy - y0) * math.cos(a.ang)
    k = np.floor((v + ry) / (ry * 2) * 7).astype(int) % 5
    for i in range(5):
        a.fill(m & (k == i), SAEK[i])
        a.fill(m & (k == i) & (u > rx * 0.45), SAEK_DIM[i])


def pillow(a: Rig, x: float, y: float, w: float, h: float, mood: str, puffed: float = 0, sag: float = 0) -> np.ndarray:
    """(x, y)는 가운데, w와 h는 반 폭과 반 높이. puffed는 배가 부푼 정도"""
    p = puffed
    m = slab(a, [
        (x - w, y - h * 0.86), (x - w * 0.5, y - h - p * 0.7 + sag), (x, y - h - p + sag), (x + w * 0.5, y - h - p * 0.7 + sag), (x + w + 1, y - h * 0.98), (x + w + 1.6, y),
        (x + w + 1, y + h * 0.96), (x + w * 0.5, y + h + p * 0.5), (x, y + h + p * 0.6), (x - w * 0.5, y + h + p * 0.5), (x - w, y + h * 0.86), (x - w - 1, y),
    ], SNOW, 9, True, 0.1)
    # 양 끝의 다홍 천과 흰 베갯잇의 솔기
    for s in (-1, 1):
        u = a.at(x + s * w * 0.68, y)[0]
        side = m & ((a.xx - u) * s + ((a.yy - a.at(x, y)[1]) / h) ** 2 * 1.4 > 0)
        a.swap(side, SNOW, CRIM)
        edge = m & grow(side) & ~side
        paint(a, edge, IV[1])
    # 베갯잇 주름
    for u, v, du, dv in ((-0.5, -0.75, 3, 2), (0.42, -0.8, -3, 2), (-0.5, 0.75, 3, -2), (0.45, 0.72, -4, -2)):
        a.line([(x + w * u, y + h * v), (x + w * u + du, y + h * v + dv)], IV[2], m)
    pillow_end(a, x - w + 1.4, y, 5.4, h * 0.9)
    look(a, x + 1.4, y + 0.6, PFACE[mood], LG)
    return m


def cape(a: Rig, pts: Sequence[Pt]) -> None:
    """누빈 이불보 망토"""
    m = slab(a, pts, QUILT, 6, True, 0.1)
    p, q = (a.xx + a.yy).astype(int) % 8, (a.xx - a.yy).astype(int) % 8
    a.tone(m & ((p == 0) | (q == 0)), QUILT, -1)
    paint(a, m & (p == 4) & (q == 4), BRASS[3])
    hem = m & ~(np.roll(m, -1, 0) & np.roll(m, -1, 1) & np.roll(m, 1, 0) & np.roll(m, 1, 1))
    paint(a, hem, RED[3])


def pillow_foot(a: Rig, x: float, y: float) -> None:
    part(a, [(x + 1, y), (x - 1, y)], [2.2, 2], CRIM[1:], 0.1)


def pillowling(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f
        cape(a, [(12, 20 - b * 2), (26, 17 - b * 3), (40, 20 - b * 2), (45, 29), (46 - b, 41), (38, 43), (20, 42), (11, 32)])
        pillow_foot(a, 15, 42.4)
        pillow_foot(a, 30, 42.4)
        pillow(a, 23, 32 - b * 0.6, 16.4 - b * 0.8, 10 + b * 0.6, "snore" if b else "sleep", b * 3)
    elif f == 2:
        # 한껏 부풀었다
        cape(a, [(10, 14), (26, 8), (41, 14), (45.6, 28), (46, 41), (38, 43), (20, 42), (8, 32)])
        pillow_foot(a, 16, 42.4)
        pillow_foot(a, 31, 42.4)
        pillow(a, 23.4, 28.6, 15.4, 12.4, "puff", 5)
    elif f == 3:
        # 공중에서 배로 덮친다
        a.push(-16, (22, 24))
        cape(a, [(18, 10), (30, 4), (42, 1), (47, 10), (44, 22), (36, 30), (18, 26)])
        pillow_foot(a, 39, 34)
        pillow_foot(a, 28, 36)
        pillow(a, 21, 24, 17, 10, "flop", 1.4)
        a.pop()
    else:
        # 솔기가 터져 메밀껍질이 쏟아진다
        cape(a, [(14, 24), (27, 24), (41, 22), (46, 30), (46, 41), (38, 43), (20, 42), (12, 36)])
        pillow_foot(a, 13, 42.4)
        pillow_foot(a, 32, 42.4)
        a.push(6, (23, 34))
        m = pillow(a, 23, 33, 16.6, 9.4, "burst", 0, 2.4)
        # 솔기가 벌어져 속이 수북이 넘친다
        rip = a.shape([(26, 20), (28, 26), (31, 27.4), (32.6, 31), (35, 27), (39, 26), (38, 20)], False) & m
        a._sep(rip, INK, True)
        paint(a, rip, LACQ[1])
        for u, v in ((29, 25), (31, 23.6), (33, 25.4), (35, 23.4), (32.6, 28)):
            blob(a, u, v, 1.7, 1.5, [LACQ[3], LACQ[4], FOX[2]], bias=0.1)
        a.pop()
    plug(a, 3)
    b2 = finish(a, FOOT)
    if f == 0:
        crumbs(b2, [(33, 11), (38, 5)], [".kk.", "kwbk", "kbbk", ".kk."])
    elif f == 1:
        crumbs(b2, [(34, 5)], [".kkk.", "kwwbk", "kwbbk", "kbbbk", ".kkk."])
    elif f == 2:
        streak(b2, [[(3, 14), (5, 16)], [(12, 6), (13, 9)], [(35, 5), (34, 8)], [(43, 10), (41, 12)]])
    elif f == 3:
        streak(b2, [[(6, 2), (9, 8)], [(12, 1), (14, 6)], [(1, 9), (4, 13)]])
        streak(b2, [[(3, 44), (9, 43)], [(14, 44), (20, 44)]], BRASS[3])
    elif f == 4:
        husks = [".k.", "knk", "kok", ".k."]
        crumbs(b2, [(29, 12), (36, 7), (22, 6), (41, 14), (32, 3), (14, 13)], husks)
        crumbs(b2, [(3, 41), (43, 41)], [".kk.", "knok", ".kk."])
    return b2


# ================================================================ 지우개
CHALK = [IV[1], IV[2], IV[3], WHITE]
CHALK_SIDE = [IV[0], IV[1], IV[2]]
BAND = [BLUE[1], BLUE[2], BLUE[3]]
RFACE = {
    "fuss": ["kkk.....kk", "..kk..kkk.", "wkkw..wkkw", "wkkw..wkkw", "..........", "...kkkk...", "..k....k.."],
    "shut": ["..........", "kkk....kkk", "..kk..kk..", "kkkk..kkkk", "..........", "...kkkk..."],
    "aim": ["kk......kk", ".kkk..kkk.", "wwkk..wwkk", "wwkk..wwkk", "..........", "...kkkkk.."],
    "rub": ["kkk....kkk", ".kkkkkkkk.", "wkkw..wkkw", ".ww....ww.", "..kkkkkk..", "..kwwwwk..", "..kkkkkk.."],
    "bent": ["kk......kk", "..kk..kk..", "kk......kk", "..........", "..kkkkkk..", ".kddttddk.", "..kkkkkk.."],
}


def brush_tool(a: Rig, x: float, y: float, rot: float) -> None:
    """지운 가루를 쓰는 솔. (x, y)는 쥔 자리, 털은 왼쪽 아래로 난다"""
    a.push(rot, (0, 0), (x, y))
    m = slab(a, [(-10, 1), (-1.6, 1), (-0.6, 7.4), (-3, 6.4), (-5, 7.8), (-7, 6.4), (-9, 7.8), (-11, 6)], [PAPER[1], PAPER[2], PAPER[3]], 4, False, 0.1)
    for u in (-8.4, -6, -3.6):
        a.line([(u, 3), (u - 0.6, 6.4)], DIRT[3], m)
    a.board([(-11, -2), (-0.6, -2), (-0.6, 1.4), (-11, 1.4)], [LACQ[1], LACQ[2], LACQ[3]], 2, 0.1)
    part(a, [(-1, -0.4), (5, -0.4)], [1.4, 1.5], [LACQ[2], LACQ[3], LACQ[4]], 0.1)
    a.pop()


def block(a: Rig, mood: str, x: float = 22, foot: float = 43.4, h: float = 29, w: float = 17) -> None:
    """지우개 몸. x는 앞면 가운데"""
    l, r, t = x - w / 2, x + w / 2, foot - h
    sd = 5.4
    side = slab(a, [(r - 3, t + 1), (r + sd - 1.6, t - 1.4), (r + sd, t + 1), (r + sd, foot - 2.4), (r + sd - 1.4, foot - 1), (r - 3, foot)], CHALK_SIDE, 4, False, -0.02)
    front = slab(a, [(l + 4, t), (r - 1, t), (r, t + 1.4), (r, foot - 1), (r - 1, foot), (l + 1, foot), (l, foot - 1), (l, t + 6), (l + 1, t + 2.4)], CHALK, 5, False, 0.12)
    top = a.shape([(l + 4, t), (l + 9.4, t - 3), (r + sd - 3, t - 3), (r + sd - 1.4, t - 1.4), (r - 1, t + 0.4)], False)
    a._sep(top, INK, True)
    paint(a, top, WHITE)
    a.line([(l + 5, t), (r - 1, t)], IV[2])
    # 닳아서 때가 탄 귀퉁이
    worn = front & (np.hypot(a.xx - a.at(l, t)[0], a.yy - a.at(l, t)[1]) < 6.6)
    a.tone(worn, CHALK, -2)
    a.px([(l + 5, t + 4), (l + 3, t + 6), (l + 7, t + 1)], IV[0])
    # 파란 종이 띠
    y0 = foot - h * 0.42
    for q, ramp, d in ((front, BAND, 0), (side, [BLUE[0], BLUE[1], BLUE[2]], 1)):
        lay = a.poly_mask([(l - 3, y0), (r, y0), (r + sd + 3, y0 - 2.4), (r + sd + 3, foot + 3), (l - 3, foot + 3)])
        a.puff(grow(q & lay) & (q | grow(q)) & lay, ramp, 4, sep=INK, full=True, bias=0.1 if not d else -0.05)
    for v, c in ((3, WHITE), (4, WHITE), (6, BRASS[3])):
        a.line([(l, y0 + v), (r - 0.4, y0 + v)], c, front | side)
        a.line([(r + 1, y0 + v), (r + sd, y0 + v - 2.2)], IV[2] if c == WHITE else BRASS[2], side)
    a.line([(r + 0.2, y0 + 1), (r + 0.2, foot - 1)], BLUE[0], front | side)
    look(a, x - 0.6, t + 8.4, RFACE[mood], LG)


def r_arm(a: Rig, pts: Sequence[Pt]) -> None:
    part(a, pts, [1.9] * (len(pts) - 1) + [2.5], CHALK, 0.1)


DUST = ["kkk.", "kiwk", ".kkk"]


def rubber(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f
        a.push(b * 3, (24, 44))
        r_arm(a, [(33, 30), (37.4, 33), (35, 37)])
        block(a, "shut" if b else "fuss", h=29 - b * 1.4, w=17 + b)
        r_arm(a, [(14, 31), (9, 33), (9, 29 + b * 4)])
        a.pop()
        brush_tool(a, 10, 29 + b * 5, 62 - b * 50)
        blob(a, 9.4, 29 + b * 4.6, 2.4, 2.3, CHALK, bias=0.1)
    elif f == 2:
        # 몸을 비스듬히 세워 모서리를 겨눈다
        a.push(20, (28, 43))
        r_arm(a, [(33, 28), (38, 26), (37, 21)])
        block(a, "aim", 23, 43)
        a.pop()
        a.push(20, (28, 43))
        r_arm(a, [(15, 31), (10, 30), (10, 25)])
        a.pop()
        brush_tool(a, 17, 21, 108)
        blob(a, 17.4, 20.6, 2.4, 2.3, CHALK, bias=0.1)
    elif f == 3:
        # 온몸으로 문지르며 밀고 나온다
        a.push(-30, (20, 43))
        r_arm(a, [(31, 30), (36, 28), (38, 23)])
        block(a, "rub", 21, 43, 28)
        a.pop()
        r_arm(a, [(12, 34), (6, 36), (4, 41)])
        a.push(-30, (20, 43))
        x, y = a.at(38, 23)
        a.pop()
        brush_tool(a, x, y, -150)
        blob(a, x, y, 2.4, 2.3, CHALK, bias=0.1)
    else:
        # 허리가 반으로 휘었다
        bend = [(16, 46), (15.6, 34), (19, 25.6), (27, 23.4), (34.6, 28), (37, 36)]
        s = spline(bend, 20)
        t = np.gradient(s, axis=0)
        t /= np.hypot(t[:, 0], t[:, 1])[:, None]
        n = np.stack([-t[:, 1], t[:, 0]], 1)
        out = [(p[0] + q[0] * -8, p[1] + q[1] * -8) for p, q in zip(s, n)]
        inn = [(p[0] + q[0] * 6.6, p[1] + q[1] * 6.6) for p, q in zip(s, n)]
        m = slab(a, [(x, min(y, 45)) for x, y in inn[::5] + [inn[-1]] + [out[-1]] + out[::-5]], CHALK, 7, False, 0.1)
        # 바깥 모서리를 따라 꺾인 윗면. 이 면이 있어야 네모난 토막으로 보인다
        lip = a.shape([*out[::5], out[-1], *[(p[0] + q[0] * -4.6, p[1] + q[1] * -4.6) for p, q in zip(s, n)][::-5]], False) & m
        paint(a, lip, WHITE)
        paint(a, m & grow(lip) & ~lip, IV[1])
        tail = m & (np.hypot(a.xx - out[-1][0], a.yy - out[-1][1]) < 7)
        a.tone(tail, CHALK, -2)
        k = len(s) // 4
        low = a.shape([(5, 47), out[0], *out[:k:4], out[k], inn[k], *inn[k::-4], (27, 47)], False) & m
        a.puff(low, BAND, 5, sep=INK, full=True, bias=0.05)
        for d, c in ((3, WHITE), (5, BRASS[3])):
            a.line([out[k - d], inn[k - d]], c, low)
        # 접힌 안쪽의 잔주름
        for i in (k + 6, k + 11, k + 16):
            a.line([(inn[i][0], inn[i][1]), (inn[i][0] - n[i][0] * 3, inn[i][1] - n[i][1] * 3)], IV[1], m)
        r_arm(a, [(10, 33), (4.6, 30), (4.6, 24)])
        r_arm(a, [(22, 36), (27, 38.6), (30, 42)])
        look(a, 22.6, 24.6, RFACE["bent"], LG)
    plug(a, 3)
    b2 = finish(a, FOOT)
    if f in (0, 1):
        crumbs(b2, [(3, 42), (37, 42), (42, 40)] if not f else [(1, 42), (36, 42), (42, 42)], DUST)
        if f:
            streak(b2, [[(1, 36), (3, 38)], [(3, 33), (5, 35)]])
    elif f == 2:
        crumbs(b2, [(5, 42), (10, 42)], DUST)
        streak(b2, [[(8, 13), (10, 16)], [(5, 20), (8, 21)], [(39, 12), (41, 10)]])
    elif f == 3:
        # 지나온 자리가 희게 지워졌다
        clear = ~b2._alpha() & (b2.xx < 47) & (b2.yy < 45)
        for y, x0, x1 in ((44, 22, 46), (43, 24, 46), (42, 26, 44), (41, 27, 46), (40, 29, 42), (39, 30, 45), (37, 32, 40)):
            b2.line([(x0, y), (x1, y)], WHITE, clear)
        crumbs(b2, [(41, 33), (36, 30)], DUST)
        streak(b2, [[(1, 30), (3, 32)], [(1, 36), (1, 38)]], BRASS[3])
    else:
        brush = Rig(FW, FH)
        brush_tool(brush, 13, 9, 24)
        b2.cv.paste(brush.outline().cv, 0, 0)
        star(b2, 38, 11)
        star(b2, 27, 8)
        crumbs(b2, [(43, 42), (42, 19)], DUST)
    return b2


# ================================================================ 부침개
RAW = [PAPER[1], PAPER[3], IV[3], WHITE]
RAW_RIM = [PAPER[0], PAPER[1], PAPER[2]]
FRIED = [LACQ[2], LACQ[4], FOX[1], FOX[2]]
FRIED_RIM = [LACQ[0], LACQ[1], LACQ[2]]
CHIVE = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
CFACE = {
    "doze": ["kkkk...kkkk", "sssss.sssss", "wwkkw.wwkkw", ".www...www.", "...........", "....kkk...."],
    "shut": ["...........", "sssss.sssss", "kkkkk.kkkkk", ".kkk...kkk.", "...........", "....kk....."],
    "heave": ["kk.......kk", ".kkk...kkk.", "wwkkw.wwkkw", ".www...www.", "...........", "...kkkkk..."],
    "slap": ["kk.......kk", ".kkk...kkk.", "wkkw...wkkw", ".ww.....ww.", "..kkkkkkk..", "..kddtddk..", "...kkkkk..."],
    "fold": ["kkww.wwkk", "wwkw.wkww", "kkww.wwkk", ".........", "..kkkkk..", "...kdk..."],
    "wide": [".kkk...kkk.", "kwwwk.kwwwk", "kwkkk.kwkkk", "kwkkk.kwkkk", ".kkk...kkk.", "...........", "...kkkkk...", "...kdtdk...", "....kkk...."],
    "blink": ["...........", "k...k.k...k", ".kkk...kkk.", "...........", "...kkkkk...", "...kdtdk...", "....kkk...."],
    "sizzle": ["kk.......kk", "wkkk...kkkw", "wkkww.wwkkw", "wwwww.wwwww", "...........", "..kwkwkwk..", "..kkkkkkk.."],
}
Curve = tuple[tuple[Pt, ...], ...]


def chive(a: Rig, pts: Sequence[Pt], hot: np.ndarray, w: float = 1.3) -> None:
    """파 한 가닥. 끝을 뾰족하게 하면 무청으로 보여 반듯하게 자른다. hot은 함께 익어 짙어진 자리"""
    m = a.limb(pts, [w] * len(pts), CHIVE[1:], bias=0.1)
    a.tone(m & hot, CHIVE, -1)
    x, y = pts[-1]
    a.px([(x, y), (x + 1, y)], HEAL[3])


def batter(a: Rig, pts: Sequence[Pt], depth: Pt, greens: Curve, drips: Sequence[tuple[float, float, float, float]], cooked: float | None, slant: float = 0.2) -> np.ndarray:
    """넓적한 반죽. depth는 두께가 보이는 쪽, greens는 밑에서 위로 나란히 눕혀 가장자리 밖까지 삐져나온 파,
    drips는 가장자리를 넘어 흐르는 반죽 (x, 위, 아래, 굵기), cooked는 익은 쪽과 갈리는 x"""
    def brown(m: np.ndarray) -> np.ndarray:
        return m & (a.xx + (a.yy - 30) * slant + np.sin(a.yy * 0.9) * 1.2 < (cooked if cooked is not None else -99))

    dx, dy = depth
    rim = a.shape([(x + dx, y + dy) for x, y in pts])
    a.puff(rim, RAW_RIM, 5, sep=INK, full=True, bias=-0.05)
    a.swap(brown(rim), RAW_RIM, FRIED_RIM)
    # 둥글게 부풀리면 만두나 무로 보인다. 테두리만 살짝 꺾어 납작한 판으로 둔다
    m = a.puff(a.shape(pts), RAW, 4, sep=PAPER[0], full=True, bias=0.02)
    b = brown(m)
    a.swap(b, RAW, FRIED)
    if cooked is not None:
        # 눌은 자국과 바삭한 가장자리
        ring = m & ~(np.roll(m, 2, 0) & np.roll(m, 2, 1) & np.roll(m, -2, 0) & np.roll(m, -2, 1))
        a.tone(brown(ring), FRIED, -1)
        spots = (np.sin(a.xx * 1.7 + a.yy * 0.6) + np.sin(a.yy * 1.9 - a.xx * 0.7) > 1.45)
        a.tone(b & spots, FRIED, -1)
        paint(a, m & grow(b) & ~b, FOX[3])
    for x, y0, y1, w in drips:
        a.limb([(x, y0), (x, (y0 + y1) / 2 + 0.6), (x, y1)], [w * 1.5, w * 0.85, w * 1.2], RAW, bias=0.2)
        a.px([(x - w * 0.4, y1 - 0.4)], WHITE)
    for g in greens:
        chive(a, g, brown(m))
    return m


def chili(a: Rig, pts: Sequence[Pt]) -> None:
    for x, y in pts:
        a.stamp(x, y, [(0, 0), (1, 0), (2, 0), (0, 1), (2, 1), (0, 2), (1, 2), (2, 2)], RED[2])
        a.stamp(x, y, [(1, 1)], RED[3])


def disc(cx: float, cy: float, rx: float, ry: float, rot: float, wob: float = 0.05, ph: float = 0) -> list[Pt]:
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = []
    for i in range(16):
        t = i / 16 * math.tau
        k = 1 + wob * math.sin(t * 5 + ph)
        u, v = math.cos(t) * rx * k, math.sin(t) * ry * k
        out.append((cx + u * c - v * s, cy + u * s + v * c))
    return out


IRON = [HAIR[0], STEEL[0], STEEL[1], STEEL[2]]


def pan_back(a: Rig) -> None:
    """부침개가 선 번철. 무엇인지는 이 그릇이 있어야 읽힌다"""
    blob(a, 23, 40, 21, 3.4, IRON[:2], bias=-0.2)


def pan_front(a: Rig) -> None:
    """번철의 앞턱. 몸의 아랫자락을 가린다"""
    lip = [(23 + 21.4 * math.cos(t), 39.6 + 2.4 * math.sin(t)) for t in np.linspace(0, math.pi, 13)]
    m = slab(a, [*lip, (4, 43), (9, 46), (37, 46), (42, 43)], IRON, 4, False, 0.05)
    edge = m & ~np.roll(m, 1, 0)
    paint(a, edge, STEEL[2])
    paint(a, edge & (a.xx < 17), STEEL[3])


def spill(a: Rig, spots: Sequence[tuple[float, float, float, float]]) -> None:
    """번철 턱을 넘어 흐른 반죽 (x, 위, 아래, 굵기)"""
    for x, y0, y1, w in spots:
        m = a.limb([(x, y0), (x, (y0 + y1) / 2 + 0.6), (x, y1)], [w * 1.2, w * 0.9, w * 1.2], RAW, bias=0.2)
        paint(a, grow(m) & ~m & (a.yy > 39), INK)
        a.px([(x - w * 0.4, y1 - 0.4)], WHITE)


def pancake_any(f: int, done: bool) -> Big:
    a = Rig(FW, FH)
    cook = lambda x: x if done else None
    if f in (0, 1):
        b = f
        pan_back(a)
        batter(
            a, disc(23, 28 + b * 1.4, 20.4, 12.6 - b * 0.8, -7 if done else 7, 0.035), (0.6, 2.2),
            (
                ((4.6, 32 + b), (5.6, 25 + b), (8.6, 17 + b * 3)), ((12.4, 36 + b), (13.6, 27 + b), (16, 18 + b), (15.4 - b * 2, 11 + b * 3)),
                ((22, 21 + b), (23.4, 14 + b), (27 + b, 8 + b * 3)), ((31.6, 37 + b), (32, 28 + b), (34, 18 + b), (37 + b, 12 + b * 3)),
                ((39, 34 + b), (39.6, 27 + b), (42.6, 20 + b * 3)),
            ),
            [], cook(24),
        )
        pan_front(a)
        # 덜 익은 반죽은 번철 턱을 넘어 흐른다
        spill(a, [(29, 38, 41 + b, 1.4), (36, 34, 41 + b * 1.6, 1.9)] if done else [(8, 35, 41 + b * 1.6, 1.8), (18, 38, 42 + b, 1.4), (27, 38, 40 + b * 2, 1.7), (37, 34, 42 + b, 2)])
        chili(a, [(34, 28 + b), (8, 28 + b)])
        look(a, 22.6, 28 + b * 1.4, CFACE[("blink" if b else "wide") if done else ("shut" if b else "doze")], LG)
    elif f == 2:
        # 몸을 활처럼 휘어 튕길 힘을 모은다
        pan_back(a)
        batter(
            a, [(6, 22), (13, 17), (22, 15), (32, 15), (39, 19), (43, 27), (43, 36), (39, 41), (35, 38), (30, 34), (23, 33), (16, 35), (11, 42 if done else 40), (5, 41 if done else 39), (3, 31)], (1, 2.6),
            (
                ((6.6, 36), (6.4, 27), (4.6, 20), (3, 14)), ((14, 33), (14, 25), (13, 16), (10.6, 9)), ((22.6, 17), (23, 11), (24, 4)),
                ((32, 32), (32, 24), (33, 15), (36.6, 8)), ((40, 38), (39.6, 28), (40.6, 20), (44, 13)),
            ),
            [(30, 33, 37, 1.4)] + ([(16, 33, 37, 1.4)] if not done else []), cook(23),
        )
        pan_front(a)
        spill(a, [(39, 37, 42, 1.9)] if done else [(7, 37, 42, 1.9), (39, 37, 42, 1.9)])
        chili(a, [(35, 25), (9, 28)])
        look(a, 23, 24, CFACE["sizzle" if done else "heave"], LG)
    elif f == 3:
        # 번철에서 펄럭 튀어나와 덮친다. 한쪽 자락이 먼저 내리꽂힌다
        pan_back(a)
        pan_front(a)
        batter(
            a, [(4, 13), (11, 8), (20, 6), (29, 6), (37, 9), (43, 15), (45, 22), (40, 23), (36, 27), (32, 26), (28, 31), (22, 32), (17, 38), (10, 40), (4, 36), (2, 28), (5, 21)], (0.8, 2.8),
            (
                ((6, 36), (6, 27), (9, 17), (15, 8), (17, 2)), ((12, 36), (15, 30), (17, 27.6)), ((22, 14), (25, 9), (29, 3)),
                ((25, 28), (29, 22), (33, 13), (39, 5)), ((36, 24), (39, 18), (45, 11)),
            ),
            [(35, 24, 31, 1.8), (24, 29, 34, 1.6), (42, 21, 27, 1.6)], cook(22), -0.2,
        )
        chili(a, [(34, 17), (3, 29)])
        look(a, 19.4, 21, CFACE["slap"], LG)
    else:
        # 위쪽 반이 제 얼굴 위로 철퍼덕 접혔다. 반달로 세워 접으면 다른 음식으로 보인다
        pan_back(a)
        batter(
            a, [(2.6, 31), (4, 26), (9, 22), (24, 21), (38, 22), (43, 26), (44, 31), (42, 37), (34, 41), (23, 42), (12, 41), (5, 37)], (0.4, 2),
            (((6, 38), (5.4, 31), (8, 25)), ((40, 38), (41, 31), (39, 25))), [], cook(23),
        )
        look(a, 23, 35.4, CFACE["fold"], LG)
        # 접혀 내려온 자락의 뒷면. 가장자리의 파가 앞머리처럼 늘어진다
        for q in (((12, 26), (11, 31), (8, 34)), ((18, 28), (16.6, 33), (14.6, 37)), ((30, 28), (31, 33), (33.4, 36)), ((35, 26), (36.6, 30), (39, 33))):
            chive(a, q, a.xx < (23 if done else 0))
        back = [PAPER[0], PAPER[2], PAPER[3], IV[3]]
        flap = a.shape([(8, 21), (9, 20), (24, 18.6), (38, 20), (39, 21), (37, 25), (32, 28.6), (24, 30), (15, 28.6), (10, 25)])
        a.puff(flap, back, 4, sep=INK, full=True, bias=0.1)
        if done:
            hot = flap & (a.xx < 23 + np.sin(a.yy) * 1.2)
            a.swap(hot, back, LACQ[1:5])
        pan_front(a)
        spill(a, [(36, 37, 42, 1.8)] if done else [(9, 37, 42, 1.8), (30, 39, 42.6, 1.6), (37, 37, 41, 1.6)])
    plug(a, 3)
    b2 = finish(a, FOOT)
    if done and f < 3:
        # 김
        x0 = (6, 7, 6)[f]
        y0 = (15, 14, 12)[f]
        streak(b2, [[(x0, y0), (x0 + 1, y0 - 2), (x0, y0 - 4), (x0 + 1, y0 - 6)], [(x0 + 7, y0 - 4), (x0 + 6, y0 - 6), (x0 + 7, y0 - 8), (x0 + 6, y0 - 10)]])
    if f == 3:
        streak(b2, [[(2, 5), (5, 8)], [(9, 2), (11, 5)], [(38, 31), (38, 36)], [(43, 29), (43, 35)]])
    elif f == 4:
        star(b2, 31, 13)
        star(b2, 41, 17)
        crumbs(b2, [(24, 11)], [".kk.", "kwIk", ".kk."] if not done else [".kk.", "kOok", ".kk."])
    return b2


def pancake(f: int) -> Big:
    return pancake_any(f, False)


def pancake1(f: int) -> Big:
    return pancake_any(f, True)


MOBS = {"yellowdog": yellowdog, "yellowdog+1": yellowdog1, "pillowling": pillowling, "rubber": rubber, "pancake": pancake, "pancake+1": pancake1}


# ================================================================ 왕: 공 무는 개
KW, KH, KFOOT = 176, 144, 141
OX = 96
COLS = [
    ["idle", "breathe", "ready", "strike", "cast", "hurt"],
    ["idle", "breathe", "ready", "strike", "cast", "hurt"],
    ["idle", "breathe", "hurt"],
]
BLACK = [P["void"][0], NIGHT[0], HAIR[0], STEEL[0], STEEL[1]]
BLACK_FAR = [P["void"][0], NIGHT[0], NIGHT[0], HAIR[0], HAIR[0]]
TAN = [FOX[0], LACQ[3], FOX[1], FOX[2], FOX[3]]
TAN_FAR = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[3]]
MILK = [IV[0], IV[1], IV[2], IV[3], WHITE]
MILK_FAR = [HAIR[2], IV[0], IV[1], IV[1], IV[2]]
BALL = [DIRT[2], DIRT[3], PAPER[1], PAPER[2], PAPER[3]]
Joint = tuple[float, float, float]

KG = {"k": INK, "w": WHITE, "b": FOX[1], "B": FOX[2], "l": FOX[3], "L": FOX[2], "D": FOX[1], "i": IV[2], "y": BRASS[3]}
# 검은 얼굴에 먹선을 그으면 묻히므로 감은 눈은 누런 눈꺼풀을 깔고 긋는다. 앞이 가까운 눈, 뒤가 먼 눈
KEYES = {
    "calm": (
        ["..kkkkkk..", ".kwwwwwwk.", "kwwkkkkwwk", "kwkwwkkkwk", "kwkwwkkkwk", "kwkkkkkkwk", "kwkkbbkkwk", "kwwkBBkwwk", ".kwwwwwwk.", "..kkkkkk.."],
        ["..kkkk..", ".kwwwwk.", "kwkkkwwk", "kkwwkkwk", "kkwwkkwk", "kkkkkkwk", "kkkbbkwk", "kwkBBwwk", ".kwwwwk.", "..kkkk.."],
    ),
    "spark": (
        ["..kkkkkk..", ".kwwwwwwk.", "kwkkkkkkwk", "kkkwwwkkkk", "kkkwwwkkkk", "kkkwwwkkkk", "kkkkkkwwkk", "kkbkkkwwkk", "kkBbbbkkkk", "kwkBBBkkwk", ".kwwwwwwk.", "..kkkkkk.."],
        ["..kkkk..", ".kwwwwk.", "kkkkkkwk", "kkwwkkkk", "kkwwkkkk", "kkwwkkkk", "kkkkkwkk", "kbkkkkkk", "kBbbbkkk", "kwBBBkwk", ".kwwwwk.", "..kkkk.."],
    ),
    "glad": (
        ["...kkkk...", ".kkllllkk.", "kllllllllk", "klllkklllk", "kllkkkkllk", "klkkllkklk", "kkklLLLkkk", ".kLLLLLLk.", "..kkkkkk.."],
        ["..kkkk..", ".kllllk.", "kllllllk", "kllkkllk", "klkkkklk", "kkkllkkk", "kkLLLLkk", ".kkkkkk."],
    ),
    "wince": (
        ["..kkkkkk..", ".kllllllk.", "klkklllllk", "kllkkkkllk", "kllllkkkkk", "kllkkkkllk", "klkkLLLLLk", ".kLLLLLLk.", "..kkkkkk.."],
        ["..kkkk..", ".kllllk.", "kllllkkk", "kllkkklk", "kkkkkllk", "klLkkkLk", "kLLLLkkk", ".kLLLLk.", "..kkkk.."],
    ),
    "keen": (
        ["......llll", "...lllLLLL", ".llLLLkkkk", "lLLkkkkwwk", "kkkkkkwwwk", "kwkwwkkwwk", "kwkkkkkwwk", "kwkkbBkwwk", ".kwwwwwwk.", "..kkkkkk.."],
        ["lll.....", "LLLLll..", "kkkkLLll", "kwwkkkLL", "kwkkkkkk", "kwwwkkwk", "kkkkkkwk", "kwkbBkwk", ".kwwwwk.", "..kkkk.."],
    ),
    "beat": (
        ["..kkkkkk..", ".kllllllk.", "klllllllLk", "kLLLLLLLLk", "kkkkkkkkkk", "kwkkwkkwwk", "kwkkkkkwwk", ".kwkkkwwk.", "..kkkkkk.."],
        ["..kkkk..", ".kllllk.", "kllllLLk", "kLLLLLLk", "kkkkkkkk", "kkkwkkwk", "kkkkkkwk", ".kkkkwk.", "..kkkk.."],
    ),
}


@dataclass(frozen=True)
class Limb:
    pts: tuple[Joint, ...]
    paw: Pt  # 발바닥 가운데
    rot: float = 0
    pads: bool = False  # 발바닥을 이쪽으로 펴 보인다


@dataclass(frozen=True)
class Pose:
    body: tuple[Pt, ...]
    pale: tuple[Pt, ...]  # 흰 가슴과 배가 차지하는 자리
    head: Pt
    nf: Limb
    ff: Limb
    nh: Limb
    fh: Limb
    tail: tuple[Joint, ...]
    collar: tuple[Pt, ...]
    bell: tuple[float, float, float]
    tilt: float = 0
    eyes: str = "calm"
    mouth: str = "smile"
    ears: float = 0  # 뒤로 눕는 각도
    tongue: float = 0  # 혀가 쏠리는 쪽
    ball: float | None = None  # 문 공이 도는 각도


def zig(a: Big, m: np.ndarray, amp: float = 1.6) -> np.ndarray:
    """영역의 가장자리를 털끝처럼 들쭉날쭉하게 밀어낸다"""
    wob = np.sin(a.xx * 1.25 + a.yy * 0.35) + 0.6 * np.sin(a.xx * 0.55 - a.yy * 1.1)
    up, down = m.copy(), m.copy()
    for i in range(1, 4):
        up |= np.roll(m, -i, 0) & (wob * amp > i)
        down &= ~(~np.roll(m, i, 0) & (wob * amp < -i))
    return np.where(wob > 0, up, down)


def straw_ball(a: Rig, x: float, y: float, r: float, rot: float = 0, bands: Sequence[Pt] = ((0.35, 0.12), (1.75, -0.12), (2.6, 0.62))) -> np.ndarray:
    """새끼줄로 동여맨 짚공. (x, y)는 가운데, bands는 새끼줄마다 (감은 방향, 가운데에서 벗어난 정도)"""
    for t in (20, 75, 130, 200, 250, 318) if r > 11 else (112, 190, 262):
        p, q = polar((x, y), t + rot, r - 1), polar((x, y), t + rot + 9, r + 3.4)
        a.limb([p, q], [0.9, 0.5], [PAPER[1], PAPER[3]])
    m = blob(a, x, y, r, r, BALL, bias=0.2)
    x0, y0 = a.at(x, y)
    base = math.radians(rot) + a.ang
    # 짚 가닥의 결
    for i, k in enumerate((-0.78, -0.4, 0.05, 0.45, 0.82)):
        t = base + 0.5
        u = ((a.xx - x0) * math.cos(t) + (a.yy - y0) * math.sin(t)) / r
        v = (-(a.xx - x0) * math.sin(t) + (a.yy - y0) * math.cos(t)) / r
        g = m & (np.abs(u - k * np.sqrt(np.clip(1 - v**2, 0, 1))) * r < 0.6) & ((v * r + i * 3).astype(int) % 7 < 5)
        a.tone(g, BALL, -1)
    wide = max(1.5, r * 0.13)
    for t, k in bands:
        t += base
        u = ((a.xx - x0) * math.cos(t) + (a.yy - y0) * math.sin(t)) / r
        v = (-(a.xx - x0) * math.sin(t) + (a.yy - y0) * math.cos(t)) / r
        d = (u - k * np.sqrt(np.clip(1 - v**2, 0, 1))) * r
        b = m & (np.abs(d) < wide)
        paint(a, m & (np.abs(d) < wide + 1.1) & ~b, DIRT[0])
        # 볏짚보다 짙은 새끼줄. 비슷한 빛이면 털실 뭉치로 보인다
        lit = (a.xx - x0) * 0.6 + (a.yy - y0) * 0.8 < r * 0.35
        paint(a, b, FOX[1])
        paint(a, b & lit, FOX[2])
        paint(a, b & ((v * r + d * 1.1) % 4 < 1.2), LACQ[2])
    return m


def paw(a: Rig, g: Limb, far: bool) -> None:
    ramp = MILK_FAR if far else MILK
    x, y = g.paw
    if g.pads:
        a.push(g.rot, g.paw)
        blob(a, x, y, 10.6, 10, ramp, bias=0.1)
        for u, v in ((-6.4, -5.6), (-2, -8.4), (3, -7.6), (6.8, -3.6)):
            blob(a, x + u, y + v, 3.4, 3.6, ramp, bias=0.15, sep=IV[0])
            a.ell(x + u, y + v, 1.7, 2, [ROSE[0], ROSE[1]] if far else [ROSE[1], ROSE[2]], bias=0.3)
        a.ell(x, y + 2.4, 5, 3.8, [ROSE[0], ROSE[1]] if far else [ROSE[0], ROSE[1], ROSE[2]], bias=0.2)
        a.pop()
        return
    a.push(g.rot, (x, y - 6))
    slab(a, [(x - 12, y - 3), (x - 10, y - 9.6), (x - 2, y - 12.6), (x + 6, y - 11), (x + 9.4, y - 5), (x + 9, y + 1), (x - 11, y + 1)], ramp, 7, True, 0.1)
    for u in (-6.4, -0.8):
        a.line([(x + u, y - 1), (x + u - 0.6, y - 4), (x + u + 0.6, y - 6)], ramp[0])
    a.pop()


def dog_leg(a: Rig, g: Limb, body: np.ndarray | None, far: bool = False) -> None:
    """검은 어깨에서 누런 털을 지나 흰 발로 물드는 다리. 몸과 겹치는 위쪽은 먹선을 지워 이어 붙인다"""
    was = np.array(a.cv.im)
    paw(a, g, far)
    ramp = BLACK_FAR if far else BLACK
    pts, rr = [p[:2] for p in g.pts], [p[2] for p in g.pts]
    m = part(a, pts, rr, ramp, 0.02)
    s = spline([(*a.at(*p), r) for p, r in zip(pts, rr)])
    t = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]).argmin(-1) / (len(s) - 1)
    t = t + 0.035 * np.sin(a.xx * 1.3 + a.yy * 0.5)
    a.swap(m & (t > 0.4), ramp, TAN_FAR if far else TAN)
    a.swap(m & (t > 0.58), TAN_FAR if far else TAN, MILK_FAR if far else MILK)
    # 발목과 발 사이의 먹선을 지운다
    foot = grow(m) & ~m & (t > 0.9) & (np.hypot(a.xx - a.at(*g.paw)[0], a.yy - a.at(*g.paw)[1] + (0 if g.pads else 6)) < 9)
    paint(a, foot, (MILK_FAR if far else MILK)[2])
    if body is not None:
        ring = grow(m) & ~m & body
        x, y, r = g.pts[0]
        px = np.array(a.cv.im)
        top = ring & (a.yy < a.at(x, y - r * 0.1)[1])
        px[top] = was[top]
        a.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
        paint(a, ring & ~top, NIGHT[0])


def dog_tail(a: Rig, pts: Sequence[Joint]) -> None:
    """말려 올라간 꼬리. 안쪽은 희다"""
    q, r = [p[:2] for p in pts], [p[2] for p in pts]
    n = len(q)
    m = a.limb(q, r, BLACK, sep=INK, full=True, fur=(0.09, 15), bias=0.06)
    s = spline([a.at(*p) for p in q], 30)
    t = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]).argmin(-1) / (len(s) - 1)
    t = t + 0.03 * np.sin(a.xx * 1.1 + a.yy * 0.9)
    a.swap(m & (t > 0.52), BLACK, TAN)
    a.swap(m & (t > 0.64), TAN, MILK)
    # 털결은 꼬리가 감긴 굽이를 따라 흐른다
    for i, k in enumerate((-0.45, 0.1, 0.5)):
        lane = []
        for j in range(n):
            x0, y0 = q[max(0, j - 1)]
            x1, y1 = q[min(n - 1, j + 1)]
            ln = math.hypot(x1 - x0, y1 - y0) or 1
            lane.append((q[j][0] - (y1 - y0) / ln * r[j] * k, q[j][1] + (x1 - x0) / ln * r[j] * k))
        for ramp in (BLACK, TAN, MILK):
            a.tone(a.wedge(lane[i % 2 : n - 1 + i % 2], 0.6, 0.5) & m, ramp, -1 if i else 1)


def collar(a: Rig, d: Pose, body: np.ndarray) -> None:
    """색동 목줄과 커다란 방울. 목 너머로 튀어나온 끝은 잘라야 뒤로 돌아간 것으로 보인다"""
    rr = [5.4] * len(d.collar)
    m = a.limb(d.collar, rr, [IV[1], IV[3]], sep=INK, full=True, bias=0.1, clip=grow(body))
    s = spline([a.at(*p) for p in d.collar], 40)
    t = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]).argmin(-1)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])[t]
    side = np.array(a.cv.im)[:, :, 2] < 200
    for i in range(int(run.max() // 7) + 1):
        b = m & (run >= i * 7) & (run < i * 7 + 7)
        paint(a, b, SAEK[i % 5])
        paint(a, b & side, SAEK_DIM[i % 5])
    x, y, sw = d.bell
    a.push(sw, (x, y))
    part(a, [(x, y - 1), (x, y + 4)], [2.6, 2.2], CRIM[1:], 0.1)
    b = blob(a, x, y + 13, 10.4, 10, [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]], bias=0.04)
    for v, c in ((11.4, BRASS[0]), (12.4, BRASS[3]), (14.4, BRASS[0])):
        a.line([(x - 11, y + v + 1), (x - 4, y + v + 2), (x + 4, y + v + 2), (x + 11, y + v + 1)], c, b)
    a.ell(x, y + 18, 2.2, 1.8, [INK], clip=b)
    a.line([(x, y + 18), (x, y + 23)], INK, b)
    a.px([(x - 5, y + 7), (x - 4, y + 7), (x - 5, y + 8), (x - 6, y + 9)], WHITE)
    a.pop()


def dog_ear(a: Rig, p: Pt, deg: float, ln: float, far: bool) -> None:
    """선 귀. p는 귀뿌리, deg는 끝이 가리키는 쪽"""
    w = 7.6 if not far else 6.4
    l, r, t = polar(p, deg + 90, w), polar(p, deg - 90, w), polar(p, deg, ln)
    bl, br = polar(polar(p, deg, ln * 0.5), deg + 90, w * 0.82), polar(polar(p, deg, ln * 0.5), deg - 90, w * 0.78)
    m = slab(a, [polar(l, deg, -5), l, bl, t, br, r, polar(r, deg, -5)], BLACK, 7, False, -0.04 if far else 0.08)
    q = a.shape([polar(p, deg + 90, w * 0.5), polar(polar(p, deg, ln * 0.5), deg + 90, w * 0.42), polar(p, deg, ln * 0.78), polar(polar(p, deg, ln * 0.45), deg - 90, w * 0.4), polar(p, deg - 90, w * 0.5)], False) & m
    paint(a, grow(q) & m, TAN[1] if far else TAN[2])
    a.puff(q, [ROSE[0], ROSE[1]] if far else [ROSE[0], ROSE[1], ROSE[2]], 4, bias=0.1)


def tongue(a: Rig, pts: Sequence[Pt], w: float = 6) -> None:
    n = len(pts)
    m = part(a, pts, [w * 0.86] + [w] * (n - 1), [ROSE[0], ROSE[1], ROSE[2], P["skin"][3]], 0.1)
    a.line(pts[:-1] + [((pts[-1][0] + pts[-2][0]) / 2, (pts[-1][1] + pts[-2][1]) / 2)], ROSE[0], m)


def dog_head(a: Rig, d: Pose) -> None:
    """머리. (x, y)는 머리통 가운데이고 코끝은 왼쪽으로 뻗는다"""
    x, y = d.head
    a.push(d.tilt, (x, y))

    def h(u: float, v: float) -> Pt:
        return x + u, y + v

    dog_ear(a, h(-9, -17), 98 - d.ears, 21, True)
    drop = {"smile": 9, "bark": 17, "bite": 14, "yelp": 9, "pant": 3, "ball": 16, "shut": 0}[d.mouth]
    dog_ear(a, h(12, -14), 77 - d.ears, 28, False)

    def jaw() -> None:
        """벌어진 아래턱과 입속. 입꼬리가 볼 안쪽까지 올라가야 웃는 얼굴이 된다"""
        j = part(a, [h(5, 11), h(-11, 17 + drop * 0.8), h(-25, 16 + drop)], [8, 6.6, 5], MILK, 0.05)
        paint(a, grow(j) & ~j & m, IV[1])
        c =a.shape([h(-35, 9), h(-14, 6), h(2, 1), h(6, 4), h(3, 12), h(-6, 15 + drop * 0.7), h(-16, 16 + drop), h(-27, 13 + drop)], False)
        a._sep(c, INK, True)
        paint(a, c, RED[0])
        if d.mouth in ("bark", "bite", "yelp"):
            t = a.ell(*h(-14, 14 + drop), 11, 5, [ROSE[0], ROSE[1], ROSE[2]], clip=c, bias=0.2)
            a.line([h(-22, 13 + drop), h(-8, 12 + drop)], ROSE[0], t)
            for u, v in ((-26, 12.4), (-7, 12)):
                slab(a, [h(u - 2, v + drop + 1), h(u, v + drop - 5.4), h(u + 2, v + drop + 1)], [IV[2], WHITE], 3, False, 0.2)
            if d.mouth == "yelp":
                tongue(a, [h(-12, 20), h(-21, 25), h(-28, 33), h(-31, 42)], 5)
        elif d.mouth in ("smile", "pant"):
            k = d.tongue
            tongue(a, [h(-12, 13), h(-16, 22), h(-18 + k * 0.5, 31), h(-18 + k, 39)] if d.mouth == "smile" else [h(-14, 13), h(-21, 20), h(-31, 24), h(-40 - k, 24.6)], 5.6)
    m = a.shape([h(-6, -24), h(8, -23), h(19, -16), h(25, -4), h(25, 5), h(29, 12), h(22, 14), h(24, 21), h(15, 18), h(11, 24), h(2, 19), h(-10, 18), h(-20, 13), h(-24, 4), h(-23, -8), h(-17, -18)], n=10)
    a.puff(m, BLACK, 17, sep=INK, full=True, bias=0.04)
    # 볼은 누렇고 주둥이로 갈수록 희다
    a.swap(zig(a, m & a.shape([h(30, 6), h(20, 6), h(12, 3), h(2, 4), h(-8, 0), h(-30, 0), h(-30, 28), h(30, 28)], False), 1.1), BLACK, TAN)
    a.swap(zig(a, m & a.shape([h(13, 14), h(6, 9), h(-2, 7), h(-8, 0), h(-30, -2), h(-30, 28), h(10, 28)], False), 1.1), TAN, MILK)
    # 이마에서 콧등으로 내려오는 흰 줄
    a.swap(m & a.shape([h(-9, -26), h(-4, -26), h(-5, -14), h(-4, -2), h(-2, 6), h(-18, 6), h(-13, -4), h(-9, -14)], False), BLACK, MILK)
    if drop:
        jaw()
    if d.mouth == "ball":
        straw_ball(a, *h(-28, 21), 19.4, d.ball or 0)
        # 공을 문 볼에서 아래턱까지 한 덩어리로 그린다. 볼과 턱을 따로 둥글리면 닭다리로 보인다
        was = np.array(a.cv.im)
        j = a.shape([
            h(-5, 2), h(4, -1), h(16, 1), h(24, 7), h(27, 16), h(23, 27), h(13, 37), h(0, 43.6), h(-14, 46), (h(-23, 45)), h(-28, 41), h(-25, 37.6),
            h(-14, 36.6), h(-6, 32), h(-4, 24), h(-5, 13),
        ])
        a.puff(j, TAN, 13, sep=INK, full=True, bias=0.06)
        a.swap(zig(a, j & a.shape([h(-40, 60), h(-40, -6), h(-1, -6), h(4, 6), h(6, 18), h(10, 26), h(8, 34), h(10, 60)], False), 1.1), TAN, MILK)
        # 볼 위쪽은 먹선을 지워 얼굴에 잇는다
        px = np.array(a.cv.im)
        top = grow(j) & ~j & m & (a.yy < a.at(*h(0, 9))[1])
        px[top] = was[top]
        a.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
        # 입꼬리와 공에 눌려 생긴 볼의 주름
        a.limb([h(-3, 18), h(2, 20), h(7, 15)], [0.7, 1, 0.5], [LACQ[1]])
        a.limb([h(16, 8), h(19, 14), h(17.4, 21)], [0.5, 0.9, 0.5], [TAN[1]], clip=j)
    # 주둥이
    up = 3 if d.mouth == "ball" else 0
    s = a.shape([h(-40, 1 - up), h(-36, -5 - up), h(-26, -7 - up), h(-14, -4), h(-4, 1), h(-3, 6), h(-10, 11), h(-22, 12 - up), h(-34, 11 - up), h(-40, 7 - up)])
    a.puff(s, MILK, 11, sep=INK, full=True, bias=0.1)
    # 볼과 만나는 뒤쪽은 먹선 대신 그늘로 잇는다
    paint(a, grow(s) & ~s & m & (a.yy < a.at(*h(0, 1 if drop else 12))[1]), IV[2])
    if d.mouth == "ball":
        for u in (-31, -13):
            slab(a, [h(u - 2.4, 8), h(u + 2.4, 8), h(u, 13.6)], [IV[2], WHITE], 3, False, 0.2)
    if d.mouth in ("bark", "bite", "yelp"):
        for u in (-34, -12):
            slab(a, [h(u - 2.4, 10), h(u + 2.4, 10.4), h(u - 0.4, 16.4)], [IV[2], WHITE], 3, False, 0.2)
    if d.mouth == "shut":
        a.limb([h(-37, 9), h(-28, 13), h(-14, 13), h(-3, 7), h(0, 2)], [0.6] * 5, [INK])
    elif d.mouth in ("smile", "pant"):
        a.limb([h(3, 1), h(7, 2), h(8, 5)], [0.7] * 3, [LACQ[1]])
    # 수염 자리
    a.px([h(-22, 4 - up), h(-18, 7 - up), h(-24, 8 - up), h(-15, 3 - up)], IV[1])
    n = blob(a, *h(-37, -2.4 - up), 6.6, 5, [INK, HAIR[0], HAIR[1], HAIR[2]], -8, 0.05)
    a.ell(*h(-39, -4.6 - up), 1.8, 1, [WHITE], clip=n)
    a.line([h(-37, 3 - up), h(-37, 8 - up)], IV[1], s)
    # 눈 위의 누런 점 둘
    lift = {"spark": 2, "glad": 1, "wince": -1.4, "keen": -1, "beat": 0}.get(d.eyes, 0)
    a.ell(*h(8, -13.4 - lift), 5.4, 3.5, TAN[1:], rot=14, clip=m, bias=0.1)
    a.ell(*h(-17, -13.6 - lift), 3.9, 3.1, TAN[1:], rot=-12, clip=m, bias=0.1)
    near, far = KEYES[d.eyes]
    p, q = a.at(*h(5.6, -4.4)), a.at(*h(-15.4, -5.4))
    a.pop()
    keep = a.stack, a.ang
    a.stack, a.ang = [], 0.0
    look(a, *q, far, KG)
    look(a, *p, near, KG)
    a.stack, a.ang = keep


def calm(a: Big, m: np.ndarray, ramp: Ramp, r: int = 4) -> None:
    """비스듬한 등에 생기는 톱니 명암을 둘레의 평균으로 고른다"""
    px = np.array(a.cv.im)
    idx = sum(i * (px == rgba(c)).all(-1) for i, c in enumerate(ramp)) * m

    def box(q: np.ndarray) -> np.ndarray:
        s = np.pad(q.astype(float), ((r + 1, r), (r + 1, r))).cumsum(0).cumsum(1)
        n = 2 * r + 1
        return s[n:, n:] - s[:-n, n:] - s[n:, :-n] + s[:-n, :-n]

    a._put(m, np.rint(box(idx) / np.maximum(box(m), 1)).astype(int), ramp)


def torso(a: Rig, d: Pose) -> np.ndarray:
    m = a.shape(d.body, n=10) & (a.yy < KFOOT)
    a.puff(m, BLACK, 24, sep=INK, full=True, bias=0.06)
    calm(a, m, BLACK)
    pale = m & a.shape(d.pale)
    up = pale.copy()
    for _ in range(5):
        up = grow(up)
    a.swap(zig(a, up & m, 1.3), BLACK, TAN)
    a.swap(zig(a, pale, 1.3), TAN, MILK)
    return m


def pelt(a: Rig, p0: Pt, p1: Pt, m: np.ndarray) -> None:
    """목에서 엉덩이(p0에서 p1)까지의 털결. 매끈한 검은 덩어리로 남지 않게 세 가닥씩 모아 긋는다"""
    deep = m.copy()
    for _ in range(5):
        deep &= ~grow(~deep)
    (x1, y1), (x0, y0) = p0, p1
    ln = math.hypot(x0 - x1, y0 - y1)
    ux, uy = (x0 - x1) / ln, (y0 - y1) / ln
    # (등을 따라 간 정도, 등에서 내려온 정도)
    for s, t in ((0.02, 10), (0.3, 18), (0.36, 4), (0.62, 12), (0.1, 27), (0.86, -2), (1.12, 6), (1.0, 20), (1.24, 20), (0.56, 28)):
        x, y = x1 + ux * ln * s, y1 + uy * ln * s + t
        for i, k in enumerate((3, 5, 3)):
            p = (x + i * 3, y + (i == 1) * 1.4)
            a.tone(a.wedge([p, (p[0] + k * 0.5, p[1] + k * 0.45), (p[0] + k, p[1] + k * 0.6)], 0.6, 0.5) & deep, BLACK, 1 if t < 15 else -1)


def hound(d: Pose) -> Rig:
    a = Rig(KW, KH)
    dog_tail(a, d.tail)
    dog_leg(a, d.fh, None, True)
    dog_leg(a, d.ff, None, True)
    m = torso(a, d)
    dog_leg(a, d.nh, m)
    dog_leg(a, d.nf, m)
    pelt(a, d.body[2], d.nh.pts[0][:2], m)
    collar(a, d, m)
    dog_head(a, d)
    plug(a, 10)
    return a


STAND = Pose(
    body=((78, 42), (86, 54), (98, 62), (114, 64), (132, 60), (146, 65), (153, 79), (149, 98), (132, 107), (108, 110), (84, 113), (64, 108), (50, 95), (46, 78), (50, 58), (62, 44)),
    pale=((36, 50), (60, 54), (66, 74), (74, 92), (96, 100), (124, 98), (142, 104), (140, 124), (60, 124), (36, 104)),
    head=(55, 45),
    nf=Limb(((68, 94, 15), (64, 114, 9.6), (63, 128, 8)), (60, 141)),
    ff=Limb(((86, 100, 13), (87, 116, 8.6), (86, 128, 7.2)), (83, 139)),
    nh=Limb(((135, 86, 20), (132, 106, 13), (144, 119, 8.6), (142, 130, 7.6)), (139, 141)),
    fh=Limb(((118, 98, 14), (114, 112, 10), (121, 121, 8), (119, 130, 7)), (116, 139)),
    tail=((146, 72, 8), (158, 58, 10), (159, 40, 11.4), (146, 29, 10.6), (134, 36, 8.4), (138, 48, 3.4)),
    collar=((42, 72), (50, 82), (64, 85), (78, 77), (87, 63), (97, 52)),
    bell=(56, 84, 0),
)

POSES: dict[str, Pose] = {
    "idle": STAND,
    "breathe": replace(
        STAND, head=(54, 48), tilt=-3, eyes="glad", tongue=5, bell=(56, 86, 14), collar=((42, 75), (50, 85), (64, 87), (78, 79), (87, 64), (97, 53)),
        tail=((145, 72, 8), (158, 66, 10), (163, 50, 9), (160, 34, 10.4), (148, 25, 8.4), (142, 35, 3.4)),
    ),
    "ready": Pose(
        body=((66, 72), (82, 72), (100, 70), (118, 60), (136, 54), (150, 62), (155, 78), (149, 94), (132, 103), (112, 114), (92, 128), (70, 134), (52, 130), (42, 118), (40, 102), (48, 84)),
        pale=((30, 96), (56, 100), (72, 108), (92, 110), (114, 100), (136, 92), (150, 100), (130, 120), (100, 140), (30, 140)),
        head=(46, 82), tilt=-3, eyes="spark", tongue=-3,
        nf=Limb(((72, 116, 13), (54, 130, 9.4), (38, 133, 8)), (28, 141)),
        ff=Limb(((84, 118, 12), (72, 131, 8.4), (62, 132, 7)), (54, 139)),
        nh=Limb(((139, 78, 20), (136, 102, 13), (149, 117, 8.6), (147, 130, 7.6)), (144, 141)),
        fh=Limb(((122, 90, 14), (118, 110, 10), (126, 121, 8), (124, 130, 7)), (121, 139)),
        tail=((147, 62, 8), (160, 50, 10), (162, 33, 11.4), (149, 21, 10.6), (136, 27, 8.4), (140, 39, 3.4)),
        collar=((36, 104), (46, 114), (62, 114), (76, 102), (83, 84), (85, 62)),
        bell=(58, 112, -14),
    ),
    "strike": Pose(
        body=((74, 30), (88, 40), (104, 54), (122, 66), (138, 76), (150, 90), (151, 106), (140, 116), (122, 116), (102, 110), (82, 102), (66, 90), (56, 74), (54, 56), (62, 38)),
        pale=((44, 50), (66, 58), (76, 74), (94, 92), (118, 104), (140, 110), (130, 126), (80, 120), (44, 90)),
        head=(58, 38), tilt=-2, eyes="keen", mouth="bite", ears=24,
        nf=Limb(((76, 82, 14), (54, 96, 10), (36, 106, 9)), (25, 111), -62, True),
        ff=Limb(((66, 74, 12), (46, 80, 9), (28, 80, 8)), (16, 80), -78, True),
        nh=Limb(((139, 98, 18), (130, 115, 12.6), (146, 124, 8.6), (149, 131, 7.6)), (146, 141)),
        fh=Limb(((124, 104, 13), (114, 119, 10), (126, 126, 8), (128, 131, 7)), (125, 139)),
        tail=((147, 88, 8), (160, 78, 9.4), (165, 62, 9.4), (156, 50, 9), (146, 57, 7), (150, 67, 3.4)),
        collar=((50, 64), (56, 74), (70, 76), (82, 66), (90, 51), (100, 39)),
        bell=(68, 74, 30),
    ),
    "cast": replace(
        STAND, head=(60, 42), tilt=20, eyes="glad", mouth="bark", ears=12, bell=(54, 86, -8),
        body=((84, 40), (88, 54), (98, 62), (114, 64), (132, 60), (146, 65), (153, 79), (149, 98), (132, 107), (108, 110), (84, 113), (62, 108), (46, 95), (41, 78), (48, 58), (66, 42)),
        collar=((44, 76), (52, 84), (66, 86), (80, 76), (90, 63), (101, 52)),
        tail=((146, 72, 8), (157, 57, 10), (156, 38, 11.4), (143, 28, 10.6), (131, 36, 8.4), (136, 48, 3.4)),
    ),
    "hurt": replace(
        STAND, head=(68, 42), tilt=14, eyes="wince", mouth="yelp", ears=-46, bell=(60, 84, 34),
        body=((90, 42), (92, 54), (100, 62), (114, 65), (132, 63), (146, 68), (153, 81), (149, 98), (132, 107), (108, 110), (84, 113), (64, 108), (51, 95), (48, 78), (56, 58), (72, 44)),
        nf=Limb(((68, 94, 15), (50, 104, 9.6), (40, 116, 8)), (34, 127), 24),
        tail=((147, 76, 8), (160, 84, 9), (163, 100, 9), (155, 114, 8), (146, 122, 5)),
        collar=((48, 76), (56, 84), (70, 86), (84, 77), (95, 63), (106, 51)),
    ),
}


def hold(name: str) -> Pose:
    """짚공을 문 모습. 신이 나서 눈과 꼬리가 달라진다"""
    d = POSES[name]
    eyes = {"idle": "spark", "breathe": "glad", "ready": "spark", "strike": "keen", "cast": "glad", "hurt": "wince"}[name]
    spin = {"idle": 0, "breathe": 24, "ready": -10, "strike": 40, "cast": 10, "hurt": -30}[name]
    x, y = d.head
    if name in ("ready", "strike"):
        # 숙인 턱에 방울이 가려지지 않게 내려 단다
        bx, by, sw = d.bell
        d = replace(d, bell=(bx + 5, by + 4, sw) if name == "ready" else (bx + 4, by + 9, sw))
    return replace(d, eyes=eyes, mouth="ball", ball=spin, head=(x + 5, y - (1 if name != "ready" else 4)), tilt=d.tilt + (4 if name != "cast" else 2))


def flop(name: str) -> Rig:
    """지쳐 배를 깔고 뻗었다. 공은 코앞에 있다"""
    a = Rig(KW, KH)
    b = {"idle": 0, "breathe": 4, "hurt": -2}[name]
    d = replace(
        STAND,
        body=((78, 112), (92, 100 - b * 0.6), (108, 95 - b), (126, 94 - b), (144, 100 - b * 0.6), (155, 113), (158, 128), (154, 143), (120, 146), (86, 146), (72, 138), (72, 124)),
        pale=((60, 122), (82, 124), (104, 131), (140, 132), (164, 134), (164, 150), (60, 150)),
        head=(68, 111 - (b > 0)), tilt=-2, eyes="beat", mouth="pant", ears=-34, tongue=b * 0.8,
        collar=((106, 120), (107, 111), (105, 98), (102, 84)), bell=(105, 112, -10),
    )
    if name == "hurt":
        d = replace(d, head=(72, 102), tilt=12, eyes="wince", mouth="yelp", ears=-50)
    tail: tuple[Joint, ...] = ((148, 112, 7), (160, 116, 8), (165, 127, 7.4), (163, 135, 5))
    if name == "breathe":
        tail = ((150, 111, 7), (162, 108, 8), (167, 97, 8), (160, 90, 5))
    dog_tail(a, tail)
    dog_leg(a, Limb(((96, 128, 10), (84, 134, 8), (70, 134, 7)), (60, 139)), None, True)
    m = torso(a, d)
    # 옆으로 뻗은 뒷다리
    dog_leg(a, Limb(((140, 122, 16), (128, 134, 10), (116, 134, 7.6)), (107, 141)), m)
    dog_leg(a, Limb(((118, 126, 11), (106, 135, 8.4), (92, 134, 7.6)), (80, 141)) if name != "hurt" else Limb(((112, 124, 11), (90, 130, 8.4), (74, 126, 7.6)), (62, 131), 10), m)
    pelt(a, (110, 98 - b), (140, 108 - b), m)
    collar(a, d, m)
    dog_head(a, d)
    plug(a, 10)
    return a


def snaps(a: Big, x: float, y: float, r0: float, r1: float, degs: Sequence[float], c: str = WHITE) -> None:
    """한 점에서 퍼지는 짧은 선"""
    streak(a, [[polar((x, y), t, r0), polar((x, y), t, r1)] for t in degs], c)


def straws(a: Big, spots: Sequence[tuple[float, float, float]]) -> None:
    """튄 지푸라기"""
    def draw(c: Rig) -> None:
        for x, y, t in spots:
            c.limb([polar((x, y), t, 3), polar((x, y), t + 180, 3)], [0.6, 0.6], [PAPER[3]])

    over(a, draw)


def flourish(a: Big, row: int, name: str) -> None:
    if row < 2:
        if name == "breathe":
            streak(a, [[(172, 26), (173, 34), (172, 42)], [(138, 14), (146, 11), (154, 12)]])
        elif name == "ready":
            streak(a, [[(171, 22), (173, 32)], [(134, 9), (142, 6), (150, 6)]])
            snaps(a, 46, 82, 50, 56, (112, 150, 128))
            straws(a, ((8, 138, 30), (14, 133, -20)) if row else ())
        elif name == "strike":
            streak(a, [[(100, 20), (116, 32)], [(110, 14), (130, 30)], [(126, 14), (138, 24)]])
            snaps(a, 20, 96, 26, 31, (118, 136, 230, 250), BRASS[3])
            streak(a, [[(96, 139), (108, 139)], [(154, 125), (164, 130)]])
        elif name == "cast":
            x, y = (12, 26) if not row else (10, 34)
            for r in (0, 5, 10) if not row else (4,):
                pts = [polar((34, 44), t, 24 + r) for t in np.linspace(140, 178, 9)]
                streak(a, [[p for p in pts if p[0] > 1]], BRASS[3] if r % 2 else WHITE)
            if row:
                # 공에 막혀 새어 나온 김
                snaps(a, x + 22, y + 10, 30, 35, (100, 80, 215, 235))
                straws(a, ((10, 22, 40), (22, 12, 70), (6, 40, 10)))
        elif name == "hurt":
            star(a, 36, 14, n=2)
            star(a, 112, 30, n=2)
            streak(a, [[(24, 104), (18, 100)], [(22, 116), (15, 116)]])
            if row:
                straws(a, ((16, 40, 30), (10, 56, -20), (22, 26, 60)))
    elif name == "breathe":
        for x, y, r in ((21, 104, 3.4), (14, 99, 2.4)):
            over(a, lambda c, x=x, y=y, r=r: c.ell(x, y, r, r * 0.9, [IV[2], IV[3], WHITE], bias=0.1))
    elif name == "hurt":
        star(a, 44, 58, n=2)
        star(a, 118, 74, n=2)
        streak(a, [[(8, 134), (8, 138)], [(16, 135), (16, 139)], [(24, 134), (24, 138)]])


def rest_ball(name: str) -> Rig:
    c = Rig(KW, KH)
    y = {"idle": 126.6, "breathe": 126.6, "hurt": 112}[name]
    # 새끼줄 셋이 똑바로 서면 글자 A로 읽힌다
    straw_ball(c, 16.4, y, 13.4, {"idle": 0, "breathe": 0, "hurt": 135}[name])
    return c


def balldog(row: int, name: str) -> Big:
    if row == 2:
        a = flop(name)
        base = finish(rest_ball(name), KFOOT)
        base.cv.paste(finish(a, KFOOT).cv, 0, 0)
        a = base
    else:
        a = finish(hound(POSES[name] if row == 0 else hold(name)), KFOOT)
    flourish(a, row, name)
    return a


# ================================================================ 기운의 아이콘
def charm() -> Cv:
    """잇자국이 난 짚공. 24x24"""
    a = Rig(24, 24)
    for p, q in (((4, 6), (1.6, 3)), ((3, 16), (0.8, 17.6)), ((7, 20), (5, 22.4)), ((18, 19), (20.6, 21.4))):
        a.limb([p, q], [0.8, 0.5], [PAPER[2], PAPER[3]])
    m = blob(a, 11.5, 12.2, 9.7, 9.7, BALL, bias=0.2)
    # 짚의 결과 가는 새끼줄 둘. 왕의 공처럼 굵게 감으면 이 크기에서는 도토리로 보인다
    for q in (((5, 9), (6, 6), (9, 4)), ((13, 11), (16, 11), (19, 12)), ((14, 20), (17, 18), (19, 15)), ((4, 13), (3.4, 16), (5, 18)), ((11, 7), (13, 7), (14, 8))):
        a.tone(a.wedge(q, 0.6, 0.5) & m, BALL, -1)
    for q in (((1, 11), (7, 14.6), (14, 16), (22, 14)), ((10, 1), (8.4, 8), (8.6, 15), (11, 23))):
        rope = a.wedge(q, 1.3, 1.3) & m
        paint(a, np.roll(rope, 1, 0) & m & ~rope, DIRT[1])
        paint(a, rope, FOX[2])
        paint(a, rope & ((a.xx + a.yy).astype(int) % 3 == 0), LACQ[3])
    # 한 입 물었던 자국. 이빨 자리가 오목하고 뜯긴 단면에 밝은 지푸라기가 드러난다. 위쪽을 물면 하트로 보인다
    bite = np.zeros((24, 24), bool)
    for x, y, r in ((20, 5, 2.4), (17.4, 8.6, 2.6), (20.6, 11.4, 2.2), (22, 8, 3)):
        bite |= np.hypot(a.xx - x, a.yy - y) <= r
    inner = grow(bite) & ~bite & a._alpha()
    px = np.array(a.cv.im)
    px[bite] = 0
    b = Rig(24, 24)
    b.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
    paint(b, inner, PAPER[3])
    return b.outline().cv


# ================================================================ 검사와 저장
def inspect(name: str, cv: Cv, foot: int, hang: int = 0) -> None:
    """반투명, 가장자리 잘림, 발바닥 높이를 본다. hang은 떠 있어도 되는 높이"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    assert not ((edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)).any(), f"{name}: 가장자리 잘림"
    low = int(np.nonzero(px[:, :, 3])[0].max())
    assert foot - hang <= low <= foot, f"{name}: 발바닥 {low}, 기대 {foot}"


def gallery(out: Path, mobs: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """풀밭과 굴 바탕, 1배와 확대, 검은 윤곽. all.png는 모두를 한 장에 모은 것"""
    heroes = Image.open(Path(__file__).resolve().parents[2] / "public" / "assets" / "heroes_battle.png").convert("RGBA").crop((0, 0, 64, 256))
    one = Image.new("RGBA", (KW * 6, 300 + KH * 3), (0, 0, 0, 0))
    one.alpha_composite(mobs, (4, 4))
    one.alpha_composite(mobs.crop((0, 0, 48, 288)), (260, 4))
    one.alpha_composite(icon, (330, 20))
    one.alpha_composite(heroes, (380, 20))
    one.alpha_composite(big, (0, 300))
    for tag, bg in (("field", "#606c3c"), ("cave", "#30281f")):
        preview(mobs, out / f"mobs_{tag}.png", 5, bg)
        preview(big.crop((0, 0, KW * 3, KH * 3)), out / f"king_a_{tag}.png", 3, bg)
        preview(big.crop((KW * 3, 0, KW * 6, KH * 2)), out / f"king_b_{tag}.png", 3, bg)
        preview(one, out / f"one_{tag}.png", 1, bg)
        preview(icon, out / f"icon_{tag}.png", 10, bg)
    preview(one, out / "all.png", 2, "#606c3c")
    dark = np.array(one)
    dark[dark[:, :, 3] > 0] = rgba(INK)
    preview(Image.fromarray(dark, "RGBA"), out / "silhouette.png", 1, IV[2])


def main() -> None:
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        for f, cv in enumerate(row):
            inspect(f"{name} {f}", cv, FOOT, 8 if f == 3 else 0)
        rows.append(row)
    mobs = sheet(rows, FW, FH)
    assert not off_palette(mobs), off_palette(mobs)
    save(mobs, "mobs_ballalley.png", {"fw": FW, "fh": FH, "rows": list(MOBS)})
    kings = [[balldog(r, n) for n in cols] for r, cols in enumerate(COLS)]
    big = sheet([[a.cv for a in row] for row in kings], KW, KH)
    icon = charm()
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        gallery(out, mobs, big, icon.im)
    for r, (row, cols) in enumerate(zip(kings, COLS)):
        for n, a in zip(cols, row):
            inspect(f"balldog {r} {n}", a.cv, KFOOT)
    for im in (big, icon.im):
        assert not off_palette(im), off_palette(im)
    top = int(np.nonzero(np.array(kings[0][0].cv.im)[:, :, 3])[0].min())
    save(big, "boss_balldog.png", {
        "fw": KW, "fh": KH, "ox": OX, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
