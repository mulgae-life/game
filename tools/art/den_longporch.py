"""긴 대청마루. 뱀 할머니 집에 얹혀사는 몹 넷과 문제 내는 뱀.

실행: python3 tools/art/den_longporch.py [--preview 폴더]
결과: public/assets/mobs_longporch.png(48x48, 5칸 x 5줄), boss_riddlesnake.png(160x144, 7칸 x 1줄).
몹의 줄: 능구렁이, 비단뱀, 뱀딸기, 익은 뱀딸기, 뱀주사위. 왼쪽을 본다.
charm()은 기운의 아이콘 24x24를 돌려준다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Iterable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from boss_serpent import Knot
from den_foldroom import Rig, arc, dash, flat, inspect, stamp_grid, star
from den_snakepit import Body, ring, way
from mob_kit import WHITE, Pt, Ramp, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
IV, BRASS, RED, BLUE, ROSE, SKIN = P["ivory"], P["brass"], P["red"], P["blue"], P["rose"], P["skin"]
FOX, HEAL, PUR, TEAL, HAIR, LEAF = P["fox"], P["heal"], P["purple"], P["teal"], P["hair"], P["leaf"]
PAPER, LACQ, FIRE, STEEL, DIRT, NIGHT = P["paper"], P["lacquer"], P["fire"], P["steel"], P["dirt"], P["night"]
GLOW = P["glow"][0]

FW = FH = 48
FOOT = 45
KW, KH = 160, 144
KFOOT = 141

EYE = {
    "k": INK, "w": WHITE, "r": RED[2], "m": RED[0], "t": ROSE[2], "p": ROSE[1], "g": GLOW, "y": BRASS[3], "o": BRASS[2],
    "i": IV[2], "b": BLUE[4], "s": SKIN[2], "d": IV[1],
}


# ================================================================ 함께 쓰는 붓
def crumbs(a: Big, pts: Sequence[tuple[int, int]], hi: str, lo: str) -> None:
    """외곽선을 두른 작은 부스러기"""
    for x, y in pts:
        a.cv.grid(x, y, [".kk.", "kaak", "kabk", ".kk."], {"k": INK, "a": hi, "b": lo})


def note(a: Big, x: int, y: int) -> None:
    """휘파람 소리"""
    a.cv.grid(x, y, ["..kkkk", "..kwwk", "..kwkk", ".kkwk.", "kwwwk.", "kwwkk.", ".kkk.."], {"k": INK, "w": WHITE})


# ================================================================ 능구렁이
SLY = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
SLY_BAND = [INK, INK, HAIR[0], HAIR[1], HAIR[1]]
SLY_BELLY = [PAPER[0], PAPER[2], PAPER[3]]
ROBE = [TEAL[1], TEAL[2], TEAL[3], STEEL[4]]

SLY_FACE = {
    # 눈동자가 늘 뒤로 쏠려 있다
    "sly": ["kkkkk..kkkkkk", "wwwkk..wwwwkk", "wwwkk..wwwwkk", "wwwkk..wwwwkk", ".www....wwww."],
    "peek": [".............", "kkkkk..kkkkkk", "kkkkk..kkkkkk", "wwwkk..wwwwkk", ".wwkk...wwwkk"],
    "up": [".www....wwww.", "wwkkk..wwwkkk", "wwkkk..wwwkkk", "wwwww..wwwwww", ".www....wwww."],
    "wild": ["kkkkk..kkkkkk", "wwwkk..wwwwkk", "wwwkk..wwwwkk", "wwwkk..wwwwkk", ".www....wwww."],
    "ouch": [".www....wwww.", "wwwww..wwwwww", "wkkww..wwkkww", "wkkww..wwkkww", ".www....wwww."],
}


def bands(t: Body, u: np.ndarray, v: np.ndarray, r: np.ndarray) -> Iterable[tuple[np.ndarray, Ramp]]:
    yield (u % 9.5 < 3.6) & (r > 1.8), SLY_BAND


def yakgwa(a: Rig, x: float, y: float, rot: float = 0) -> None:
    """꽃 모양 약과"""
    a.push(rot, (0, 0), (x, y))
    whole = np.zeros((a.h, a.w), bool)
    for t in range(0, 360, 60):
        q = a.at(*polar((0, 0), t, 3.1))
        whole |= np.hypot(a.xx - q[0], a.yy - q[1]) <= 2.3
    whole |= np.hypot(a.xx - a.at(0, 0)[0], a.yy - a.at(0, 0)[1]) <= 3.4
    a.puff(whole, [FOX[0], FOX[1], FOX[2], FOX[3]], 3, sep=INK, full=True, bias=0.16)
    for t in range(0, 360, 60):
        a.px([polar((0, 0), t, 3)], FOX[0])
    a.px([(0, 0)], FOX[0])
    a.pop()


def sly_head(a: Rig, x: float, y: float, rot: float, mood: str, mouth: str) -> None:
    a.push(rot, (0, 0), (x, y))
    if mouth == "bite":
        a.puff(a.shape([(8, 1), (8, 9), (1, 15), (-8, 17), (-12, 13), (-7, 5)]), SLY_BELLY, 4, sep=INK, full=True, bias=0.1)
        a.poly([(6, 1), (5, 8), (-1, 12.6), (-9, 14), (-9, 1)], RED[0], sep=INK, full=True)
        a.limb([(2, 8.6), (-3, 11), (-7, 12)], [1.8, 2, 1.2], [ROSE[1], ROSE[2]])
    m = a.shape([(-11, 1), (-9.6, -4), (-3, -7), (5, -6.6), (9.6, -2.6), (9.6, 3), (5, 6.4 if mouth != "bite" else 4), (-3, 7 if mouth != "bite" else 3), (-9, 5.4 if mouth != "bite" else 3.4)])
    a.puff(m, SLY, 5, sep=INK, full=True, bias=0.16)
    # 뒤통수의 검은 띠와 정수리의 줄
    a.swap(m & a.shape([(5, -8), (8, -8), (11, 0), (9, 5), (6, 3), (7.4, -2)]), SLY, SLY_BAND)
    if mouth != "bite":
        lip = a.poly_mask([(-12, 2.4), (-4, 3.4), (4, 2.4), (9, -0.4), (10, 8), (-12, 9)]) & m
        a._put(lip, np.where(a.yy > a.at(0, 4.6)[1], 1, 2), SLY_BELLY)
    a.px([(-10, 0)], LACQ[0])
    stamp_grid(a, 0, -2, SLY_FACE[mood], EYE)
    if mouth == "smirk":
        a.line([(-10, 3), (-3, 4), (4, 3), (7, 0)], INK)
        a.px([(7, -1), (8, -1)], INK)
    elif mouth == "whistle":
        stamp_grid(a, -8, 5, [".kkk.", "kkmkk", "kkmkk", ".kkk."], EYE)
    elif mouth == "wail":
        stamp_grid(a, -3, 5, [".kkkkkkk.", "kmmmmmmmk", "kmmttmmk.", ".kkkkkk.."], EYE)
    elif mouth == "bite":
        for tx in (-8, -0.6):
            bx, by = a.ip(tx, 4)
            a.cv.grid(bx - 1, by, ["www", "wwi", ".w."], EYE)
    a.pop()


def robe(a: Rig, pts: Sequence[Pt], cuff: Sequence[Pt], collar: Sequence[Pt], folds: Sequence[Sequence[Pt]]) -> None:
    """어깨에 걸친 도포. cuff는 늘어진 소매의 네 귀"""
    m = a.puff(a.shape(pts), ROBE, 6, sep=INK, full=True, bias=0.08)
    for f in folds:
        a.line(f, ROBE[0], m)
        a.line([(x + 1, y) for x, y in f], ROBE[2], m)
    s = a.puff(a.shape(cuff, False), ROBE, 4, sep=INK, full=True, bias=0.16)
    # 소매 끝의 트인 속과 흰 끝동
    a.line([cuff[-2], cuff[-1]], WHITE, s)
    a.limb(collar, [1.2] * len(collar), [IV[2], WHITE], sep=INK, full=True)


def slysnake(f: int) -> Big:
    a = Rig(FW, FH)
    side = (-0.9, 0.3, 0.3)

    def coils(cx: float, dy: float, neck: Sequence[Knot], tail: Sequence[Pt], lean: float = 0) -> None:
        k = way(tail, [1.3, 2.2, 3.4, 4.6][: len(tail)], (-12, -10, -6, -2)[: len(tail)], (0.7, 0.5, -0.3))
        k += [ring(cx, 36.6, 14.4, 5.1, d, 0.2) for d in (20, 60, 90, 130, 180, 230, 285)]
        k += [ring(cx - 1 + lean, 31 + dy, 10, 4.8, d, 0.2) for d in (340, 395, 450, 500, 550)]
        Body(a, [*k, *neck], half=44).skin(SLY, SLY_BELLY, bands)

    if f in (0, 1):
        b = f
        coils(24, b * 0.6, way([(26, 26 + b), (25, 23 + b)], [4.4, 4.2], (-6, -4), side), [(40 + b * 2, 15 + b * 2), (44, 21 + b), (43, 29), (41, 35)])
        yakgwa(a, 39 + b * 3, 12 + b * 2, b * 20)
        robe(a, [(19, 24 + b), (26, 19 + b), (34, 23 + b), (38, 31), (39, 38), (31, 38), (25, 33), (21, 30)],
             [(23, 28 + b), (30, 29 + b), (31, 40), (22, 40)], [(17, 27 + b), (21, 30 + b), (27, 28 + b)], [[(32, 27 + b), (35, 36)]])
        sly_head(a, 15, 21.6 + b, 4 - b * 3, "peek" if b else "sly", "smirk")
    elif f == 2:
        coils(25, 0, way([(29, 26), (26, 19), (22, 16)], [4.6, 4.4, 4.2], (-6, -2, 0), side), [(38, 23), (43, 23), (43.6, 29), (41, 36)], 1)
        robe(a, [(22, 24), (26, 19), (34, 22), (40, 30), (41, 38), (33, 38), (27, 33), (23, 30)],
             [(24, 28), (31, 29), (32, 40), (23, 40)], [(19, 25), (24, 29), (31, 26)], [[(34, 27), (37, 36)]])
        yakgwa(a, 40, 20)
        sly_head(a, 18, 14.6, 8, "up", "whistle")
    elif f == 3:
        # 고개를 휙 틀어 엉뚱한 하늘을 문다. 눈은 여전히 딴 데를 본다
        coils(27, 0, way([(33, 25), (31, 18), (23, 18), (17, 22)], [4.6, 4.6, 4.4, 4.2], (-6, 0, 4, 6), side), [(41, 17), (43.6, 24), (43, 31), (41, 36)], 2)
        yakgwa(a, 40, 13)
        robe(a, [(26, 22), (32, 16), (38, 21), (42, 30), (42, 38), (35, 38), (30, 33), (27, 29)],
             [(28, 27), (35, 28), (37, 39), (28, 40)], [(24, 23), (28, 27), (35, 23)], [[(37, 26), (39, 36)]])
        sly_head(a, 14.6, 14, 24, "wild", "bite")
    else:
        coils(24, 0, way([(30, 25), (31, 18), (27, 15)], [4.6, 4.4, 4.2], (-6, -2, 0), side), [(43, 22), (43.6, 27), (43, 32), (41, 37)], 3)
        robe(a, [(26, 27), (32, 24), (38, 27), (41, 33), (42, 41), (35, 41), (30, 37), (27, 33)],
             [(27, 31), (34, 32), (36, 42), (26, 42)], [(23, 28), (28, 32), (35, 29)], [[(37, 30), (39, 39)]])
        sly_head(a, 23, 15, 14, "ouch", "wail")
        yakgwa(a, 7, 33, 24)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        note(a, 1, 8)
        note(a, 5, 0)
    elif f == 3:
        dash(a, [arc(20, 24, 17, 20, 25, 68)])
        dash(a, [[(1, 33), (3, 31)], [(5, 36), (6, 33)]], BRASS[3])
    elif f == 4:
        crumbs(a, [(2, 23), (13, 39)], FOX[3], FOX[1])
        star(a, 38, 9)
    return a


# ================================================================ 비단뱀
FAIR = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
FAIR_DARK = [LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
CUT = 12.4  # 비단 한 필의 길이
BOLTS: list[tuple[Ramp, str]] = [
    ([RED[0], RED[1], RED[2], RED[2], RED[3]], "peony"),
    ([BLUE[0], BLUE[1], BLUE[2], BLUE[3], BLUE[3]], "cloud"),
    ([FOX[0], FOX[1], FOX[2], FOX[2], FOX[3]], "lattice"),
    ([PUR[0], PUR[1], PUR[2], PUR[2], PUR[3]], "peony"),
    ([TEAL[0], TEAL[1], TEAL[1], TEAL[2], TEAL[2]], "cloud"),
]
LIT = [[ROSE[2], GLOW, WHITE], [BLUE[3], BLUE[4], WHITE], [LACQ[1], LACQ[1], LACQ[2]], [PUR[3], PUR[4], WHITE], [TEAL[2], TEAL[3], STEEL[4]]]


def weave(kind: str, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """비단 무늬. x는 필의 가운데에서 잰 길이, y는 등에서 잰 폭. 1배에서 뭉개지지 않게 큰 무늬 하나씩만 둔다"""
    if kind == "peony":
        row = np.floor(y / 6.4 + 0.5)
        return np.hypot((x + 2.6 * (row % 2)) % 11 - 5.5, y - row * 6.4) < 1.7
    if kind == "cloud":
        return (np.abs(x + 0.9 * np.sin(y * 0.9)) - 2.1) ** 2 < 0.72
    return np.abs(np.abs(x) + np.abs((y + 4.6) % 9.2 - 4.6) - 3.4) < 0.72


def bolts(t: Body, u: np.ndarray, v: np.ndarray, r: np.ndarray) -> Iterable[tuple[np.ndarray, Ramp]]:
    n = np.floor(u / CUT).astype(int) % len(BOLTS)
    d = u % CUT
    for i, (ramp, kind) in enumerate(BOLTS):
        yield n == i, ramp
        x = d - CUT / 2 - 0.9
        yield (n == i) & weave(kind, x + (5.5 if kind == "peony" else 0), v), [ramp[2], *LIT[i], LIT[i][-1]]
        # 필과 필 사이. 감긴 그늘 곁에 흰 심이 보인다
        yield (n == i) & (d > CUT - 1), [ramp[0]] * 5
    yield (d < 1.8), [IV[1], IV[2], IV[3], WHITE, WHITE]


SILK_FACE = {
    "proud": ["k..........k", "kkkkk..kkkkk", "wkkwk..wkkwk", "wkkw...wkkww", ".ww.....www."],
    "blink": ["............", "............", "k..k..k...kk", ".kk....kkk..", "............"],
    "show": ["kk.k..kk..kk", "kkkk..kkkkk.", "wkkw..wkkkw.", "wkkw..wkkkw.", ".ww....www.."],
    "wild": ["kk........kk", ".kkk....kkk.", "wkkw..wkkww.", "wkkw..wkkww.", ".ww....www.."],
    "dizzy": ["kk.kk..kk.kk", ".kkk....kkk.", "..k......k..", ".kkk....kkk.", "kk.kk..kk.kk"],
}


def jokduri(a: Rig, x: float, y: float, rot: float) -> None:
    """검푸른 비단 족두리. (x, y)는 밑변 가운데. 갈색으로 그리면 구운 빵으로 보인다"""
    rows = [
        "......k......",
        ".....kyk.....",
        "....kyyok....",
        "..kkkkkkkkk..",
        ".kaabbbbbbdk.",
        "kaabbbrrbbbdk",
        "kabgbrrmmbgdk",
        "kabbbbmmbbbdk",
        ".kabbbbbbbdk.",
        "..kyyyyyook..",
        "..kkkkkkkkk..",
    ]
    cx, cy = a.at(x, y)
    a.cv.grid(round(cx + math.sin(math.radians(rot)) * 4) - 6, round(cy) - 9, rows, {
        "k": INK, "y": BRASS[3], "o": BRASS[2], "a": NIGHT[3], "b": NIGHT[2], "d": NIGHT[1], "g": TEAL[3], "r": RED[3], "m": RED[2],
    })


def silk_head(a: Rig, x: float, y: float, rot: float, mood: str, mouth: str, hat: bool = True) -> None:
    a.push(rot, (0, 0), (x, y))
    if mouth == "yell":
        a.puff(a.shape([(7, 1), (6, 9), (-1, 13), (-9, 12.6), (-13, 8.4), (-7, 3)]), [IV[1], IV[2], IV[3]], 4, sep=INK, full=True)
        a.poly([(5, 1), (3, 8), (-2, 10.6), (-10, 10.4), (-9, 1)], RED[0], sep=INK, full=True)
        a.limb([(1, 7.6), (-4, 8.8), (-8, 8.6)], [1.4, 1.6, 1], [ROSE[1], ROSE[2]])
    elif mouth != "wavy":
        # 날름거리는 혀
        a.stamp(-12, 2, [(0, 0), (-1, 0), (-2, -1), (-2, 1)], RED[2])
    open_ = mouth == "yell"
    m = a.shape([(-12, 1), (-10.4, -2), (-5, -5), (3, -6), (8.6, -2), (8.4, 3), (3, 6 if not open_ else 3.6), (-6, 5.4 if not open_ else 3.4), (-11, 4 if not open_ else 3)])
    a.puff(m, FAIR, 5, sep=INK, full=True, bias=0.14)
    if not open_:
        a._put(a.poly_mask([(-13, 2.4), (-5, 3.4), (3, 2.6), (10, 0), (10, 8), (-13, 8)]) & m, np.where(a.yy > a.at(0, 4.4)[1], 1, 2), [IV[1], IV[2], IV[3]])
    # 눈 뒤로 흐르는 밤색 얼룩
    a.swap(m & a.shape([(4, -7), (9, -5), (11, 1), (8, 2), (6, -1)]), FAIR, FAIR_DARK)
    a.px([(-10, 0)], LACQ[1])
    stamp_grid(a, 0, -1.4, SILK_FACE[mood], EYE)
    # 볼에 찍은 연지
    a.stamp(5, 2, [(0, 0), (1, 0), (0, 1), (1, 1)], RED[2])
    if mouth == "smile":
        a.stamp(-3, 3, [(-7, 0), (-6, 0), (-5, 1), (-4, 1), (-3, 1), (-2, 1), (-1, 1), (0, 1), (1, 0), (2, 0), (3, -1)], INK)
    elif mouth == "wavy":
        a.stamp(-3, 3, [(-6, 0), (-5, 1), (-4, 1), (-3, 0), (-2, 0), (-1, 1), (0, 1), (1, 0), (2, 0), (3, 1)], INK)
    elif mouth == "yell":
        for tx in (-8, -1.4):
            bx, by = a.ip(tx, 4)
            a.cv.grid(bx - 1, by, ["ww", "wi"], EYE)
    if hat:
        jokduri(a, 1.4, -5, 4)
    a.pop()


def tape(a: Rig, pts: Sequence[Pt], w: float = 1.3) -> None:
    """목에 건 줄자. 눈금이 있다"""
    m = a.limb(pts, [w] * len(pts), [IV[2], IV[3], WHITE], sep=INK, full=True)
    s = spline([a.at(*p) for p in pts], 24)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    for d in np.arange(2.0, run[-1], 2.6):
        x, y = np.interp(d, run, s[:, 0]), np.interp(d, run, s[:, 1])
        q = (math.floor(x + 0.5), math.floor(y + 0.5))
        if m[min(a.h - 1, q[1]), min(a.w - 1, q[0])]:
            a.cv.px(*q, RED[2])


def bolt_end(a: Rig, x: float, y: float, r: float, ramp: Ramp) -> None:
    """두루마리로 감긴 꼬리 끝. 소용돌이 단면이 보인다"""
    a.ell(x, y, r, r, [ramp[1], ramp[2], ramp[3]], sep=INK, full=True, bias=0.2)
    a.line([polar((x, y), t, r * 0.62 * (1 - t / 900)) for t in range(-60, 480, 40)], IV[3])
    a.px([(x, y)], ramp[0])


def cloth_sheet(a: Rig, pts: Sequence[Pt], i: int, folds: Sequence[tuple[Pt, Pt]] = ()) -> np.ndarray:
    """펼친 비단 한 폭"""
    ramp, kind = BOLTS[i]
    m = a.puff(a.shape(pts, False), ramp[1:], 4, sep=INK, full=True, bias=0.16)
    ox, oy = a.at(0, 0)
    if kind == "peony":
        # 넓게 펼친 폭에서는 꽃잎과 꽃술까지 보인다
        for j, y in enumerate(range(8, a.h, 6)):
            for x in range(3 + j % 2 * 4, a.w, 8):
                for q, c in (((0, -1), LIT[i][1]), ((-1, 0), LIT[i][1]), ((1, 0), LIT[i][0]), ((0, 1), LIT[i][0]), ((0, 0), BRASS[3])):
                    sx, sy = x + q[0], y + q[1]
                    if 0 <= sx < a.w and 0 <= sy < a.h and m[sy, sx]:
                        a.cv.px(sx, sy, c)
    else:
        on = m & weave(kind, (a.xx - ox + 60) % 11, a.yy - oy + 60)
        a.swap(on, ramp[1:], [LIT[i][0], *LIT[i]])
    for p, q in folds:
        a.line([p, q], ramp[0], m)
        a.line([(p[0] + 1, p[1]), (q[0] + 1, q[1])], ramp[3], m)
    return m


def silkpython(f: int) -> Big:
    a = Rig(FW, FH)
    up = (0, 1, -0.5)
    if f in (0, 1):
        b = f
        pts = [(37, 39), (42, 34), (42, 25 - b), (36, 18 - b * 2), (30, 24 - b), (28, 33), (22, 39.4), (13, 38), (8, 32 + b), (12, 26 + b), (17, 21 + b * 2)]
        rr = [4.2, 4.6, 4.8, 5, 5, 5, 5, 5, 4.8, 4.6, 4.2]
        Body(a, way(pts, rr, (0, 0, 0, 0, 2, 4, 6, 8, 8, 6, 4), (-0.7, 0.6, -0.5)), half=1).skin(BOLTS[0][0], FAIR, bolts)
        bolt_end(a, 36, 38.6, 5.2, BOLTS[2][0])
        tape(a, [(20, 22 + b), (17, 27 + b), (11, 26 + b), (9 - b, 31 + b), (9 - b * 3, 37)])
        silk_head(a, 14, 18 + b * 2, -4 * b, "blink" if b else "proud", "smile")
    elif f == 2:
        # 꼬리로 비단 한 폭을 펼쳐 자랑한다
        pts = [(45, 9), (45, 20), (43, 31), (38, 38), (28, 39.6), (17, 39.6), (8, 37), (8, 31), (15, 28)]
        Body(a, way(pts, [2.2, 3, 4, 4.6, 5, 5, 5, 4.8, 4.4], (0, 0, 0, 0, 2, 4, 6, 8, 8), (-0.3, 0.8, -0.5)), half=1).skin(BOLTS[0][0], FAIR, bolts)
        cloth_sheet(a, [(22, 5), (43, 5), (42, 14), (44, 23), (42, 31), (24, 31), (25, 22), (22, 14)], 0, [((29, 6), (30, 31)), ((37, 6), (36, 31))])
        a.limb([(20, 5), (45, 5)], [1.4, 1.4], [DIRT[2], DIRT[4], DIRT[5]], sep=INK, full=True)
        tape(a, [(18, 28), (14, 33), (8, 31), (6, 37)])
        silk_head(a, 13, 24, 6, "show", "smile")
    elif f == 3:
        # 고리를 한 바퀴 크게 돌려 감으며 뻗는다. 바퀴가 둘이면 토막으로 끊겨 보인다
        pts = [(44, 33), (43, 39), (34, 40), (25, 36), (20, 27), (23, 16), (32, 11), (40, 17), (40, 27), (32, 32), (22, 31), (14, 29)]
        rr = [3, 4.2, 4.6, 4.8, 4.8, 4.8, 4.8, 4.8, 4.8, 4.8, 4.6, 4.4]
        Body(a, way(pts, rr, (0, 0, 0, 0, 0, 1, 2, 4, 7, 10, 12, 12), (0, 1, -0.4)), half=1).skin(BOLTS[0][0], FAIR, bolts)
        silk_head(a, 14, 22, 4, "wild", "yell")
    else:
        # 비단이 다 풀려 가느다란 맨몸만 남았다
        cloth_sheet(a, [(25, 33), (36, 28), (46, 33), (45, 40), (46, 44), (24, 44), (27, 39)], 1, [((33, 32), (31, 44)), ((40, 31), (41, 44))])
        Body(a, way([(43, 19), (39, 24), (33, 22), (30, 28), (33, 34), (27, 38), (19, 36), (20, 29), (25, 24), (22, 19)],
                    [1, 1.5, 2, 2.4, 2.6, 2.7, 2.7, 2.6, 2.6, 2.6], (0, 0, 2, 2, 4, 6, 8, 8, 8, 8), (-0.8, 0.5, 0.2)), half=30).skin(FAIR, [SKIN[2], GLOW, WHITE])
        cloth_sheet(a, [(3, 37), (11, 34), (21, 38), (30, 36), (33, 44), (2, 44)], 0, [((10, 36), (8, 44)), ((21, 39), (24, 44))])
        bolt_end(a, 6, 39, 4.6, BOLTS[2][0])
        cloth_sheet(a, [(28, 21), (34, 20), (35, 27), (32, 34), (34, 40), (27, 40), (29, 32), (27, 27)], 3)
        silk_head(a, 20, 16, 12, "dizzy", "wavy", False)
        jokduri(a, 11, 10, 0)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        star(a, 5, 9, WHITE)
        star(a, 16, 5, BRASS[3])
    elif f == 3:
        dash(a, [[(2, 9), (4, 11)], [(1, 38), (3, 36)], [(9, 41), (10, 39)]], BRASS[3])
    elif f == 4:
        star(a, 34, 8)
        star(a, 5, 21)
    return a


# ================================================================ 뱀딸기
RAW = [LEAF[3], LEAF[4], HEAL[3], HEAL[3], WHITE]
RIPE = [RED[0], RED[1], RED[2], RED[2], RED[3]]
STEM = [LEAF[1], LEAF[2], LEAF[3]]
LEAVES = [LEAF[0], LEAF[1], LEAF[2], LEAF[3]]
BERRY_FACE = {
    "sulk": ["kk.........kk", ".kkk.....kkk.", "wkkkk...kkkkw", "wwkkw...wkkww", ".www.....www."],
    "shut": [".............", "kk.........kk", ".kkk.....kkk.", "...kk...kk...", "............."],
    "glare": ["kkk.......kkk", "wkkkk...kkkkw", "wwkkk...kkkww", "wwkkw...wkkww", ".www.....www."],
    "bump": ["kk.........kk", ".kkkk...kkkk.", "...kkk.kkk...", ".kkk.....kkk.", "............."],
    "sour": ["k..k.....k..k", ".kk.......kk.", "..kk.....kk..", ".kk.......kk.", "k..k.....k..k"],
    "glad": [".kkk.....kkk.", "kwwkk...kwwkk", "kwwkk...kwwkk", "kkkkk...kkkkk", ".kkk.....kkk."],
    "beam": [".............", ".kkk.....kkk.", "k...k...k...k", ".............", "............."],
}


def serrate(a: Rig, x: float, y: float, deg: float, ln: float, w: float, ramp: Ramp = LEAVES) -> None:
    """톱니 잎 한 장"""
    side = []
    for s in (1, -1):
        edge = []
        for i, k in enumerate((0.12, 0.3, 0.36, 0.56, 0.62, 0.8, 0.86)):
            wide = w * math.sin(math.pi * min(1, k * 0.92 + 0.1)) * (1.16 if i % 2 else 0.86)
            p = polar((x, y), deg, ln * k)
            edge.append(polar(p, deg + 90 * s, wide))
        side.append(edge)
    m = a.puff(a.shape([(x, y), *side[0], polar((x, y), deg, ln), *side[1][::-1]], False), ramp, 2.6, sep=INK, full=True, bias=0.14)
    a.line([(x, y), polar((x, y), deg, ln * 0.8)], ramp[0], m)


def leaf_hat(a: Rig, x: float, y: float, rot: float, wild: float = 0) -> None:
    """톱니 잎 모자. 꼭지 덩굴이 뱀처럼 고개를 들었다"""
    a.push(rot, (0, 0), (x, y))
    a.limb([(0, -1), (1, -4.6), (4, -6.4), (6.4, -4.4), (4.6, -2.8)], [1.2, 1.1, 1, 0.9, 0.7], STEM, sep=INK, full=True)
    serrate(a, 1, -1, 4 + wild, 11.6, 2.9)
    serrate(a, -1, -1, 176 - wild, 11.6, 2.9)
    serrate(a, 1, -1, -52 + wild * 0.6, 6, 2.2)
    serrate(a, -1, -1, 232 - wild * 0.6, 6, 2.2)
    a.pop()


def berry(a: Rig, x: float, y: float, rx: float, ry: float, ripe: bool, mood: str, mouth: str, rot: float = 0, puffed: bool = False, lift: float = 0) -> None:
    """lift는 팔짱 낀 팔이 입을 가리지 않게 얼굴을 올리는 정도"""
    ramp = RIPE if ripe else RAW
    a.push(rot, (0, 0), (x, y))
    # 부풀린 볼은 윤곽에 그대로 드러난다
    half = [(0, -1), (0.62, -0.84), (0.98, -0.28), (1.13 if puffed else 0.96, 0.24), (0.8 if puffed else 0.72, 0.7), (0.38, 0.95), (0, 1)]
    m = a.shape([(u * rx, v * ry) for u, v in half] + [(-u * rx, v * ry) for u, v in half[-2:0:-1]])
    a.puff(m, ramp, min(rx, ry) * 0.9, sep=INK, full=True, bias=0.02 if ripe else 0.08)
    # 오톨도톨한 씨. 얼굴 자리는 비운다
    for j, row in enumerate((-0.62, 0.62, 0.88, -0.2, 0.24)):
        n = 5 if j % 2 else 4
        for i in range(n):
            u = (i + 0.5) / n * 2 - 1
            if row in (-0.2, 0.24) and abs(u) < 0.75:
                continue
            px, py = a.ip(u * rx * math.sqrt(max(0, 1 - row * row * 0.8)), row * ry)
            if 0 < px < a.w and 0 < py < a.h and m[py, px]:
                a.cv.px(px, py, BRASS[3] if ripe else LEAF[2])
                if ripe and m[min(a.h - 1, py + 1), px]:
                    a.cv.px(px, py + 1, RED[0])
    if ripe:
        a.stamp(-rx * 0.52, -ry * 0.62, [(0, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (-1, 2)], WHITE)
    stamp_grid(a, -1.6, -ry * 0.06 - lift, BERRY_FACE[mood], EYE)
    rows = {
        "pout": [".kkk.", "k...k"], "tight": ["kkkkk"], "smile": ["k.....k", "kkkkkkk", ".kmmmk.", "..kkk.."], "yell": ["kkkkkkk", "kwwwwwk", "kmmmmmk", ".kttk.."],
        "sour": [".kkk.", "kk.kk", "k.k.k"], "open": [".kkk.", "kmmmk", "kttk.", ".kk.."],
    }[mouth]
    stamp_grid(a, -1.6, ry * (0.36 if puffed else 0.46) - lift, rows, EYE)
    # 볼
    c = ROSE[2] if ripe else LEAF[4] if not puffed else HEAL[3]
    if ripe:
        for s in (-1, 1):
            a.stamp(-1.6 + s * rx * 0.62, ry * 0.32, [(0, 0), (1, 0), (-1, 0)], c)
    a.pop()


def twig(a: Rig, pts: Sequence[Pt], mitt: bool = True) -> None:
    """가는 줄기 팔과 잎 손"""
    a.limb(pts, [1.2] * len(pts), STEM, sep=INK, full=True)
    if mitt:
        a.ell(*pts[-1], 2.3, 2.1, [LEAF[2], LEAF[3], LEAF[4]], sep=INK, full=True)


def berry_foot(a: Rig, x: float, y: float) -> None:
    a.ell(x, y, 3.2, 1.9, [LEAF[1], LEAF[2], LEAF[3]], sep=INK, full=True, bias=0.1)


def folded(a: Rig, x: float, y: float) -> None:
    """팔짱. 두 팔이 가위표로 엇갈리고 팔꿈치가 몸 밖으로 나온다. 밑이 둥글면 벌린 입으로 보인다"""
    rows = [
        "..kkk.............kkk..",
        ".khhhkk.........kkhhhk.",
        ".khhhkLkkk...kkkLkhhhk.",
        "kkkkkddLLLkkkLLLddkkkkk",
        "kLLLLkkddLLLLLddkkLLLLk",
        "kdLLLLLLLLkLLLkLLLLLLdk",
        ".kdddddkkk.kkk.kkddddk.",
        "..kkkkk..........kkkk..",
    ]
    a.cv.grid(round(x) - 11, round(y) - 4, rows, {"k": INK, "L": LEAF[3], "d": LEAF[2], "h": LEAF[4]})


def snakeberry(f: int, ripe: bool = False) -> Big:
    a = Rig(FW, FH)
    rx, ry = (12.6, 11.8) if ripe else (10.4, 9.8)
    cx, cy = 24, 43 - ry
    if f in (0, 1):
        b = f
        for x in (19, 29):
            berry_foot(a, x, 43)
        if ripe:
            twig(a, [(33, 30 + b), (40, 27 - b), (43, 22 - b * 4)])
            twig(a, [(15, 30 + b), (8, 27 - b), (5, 22 - b * 4)])
        berry(a, cx, cy + b, rx + b * 0.6, ry - b, ripe, ("beam" if b else "glad") if ripe else ("shut" if b else "sulk"), "smile" if ripe else "pout", puffed=not ripe, lift=0 if ripe else 2)
        if not ripe:
            folded(a, cx, cy + b + ry * 0.6)
        leaf_hat(a, cx + 1, cy + b * 1.6 - ry - 0.4, 3 + b * 3, (12 if b else 6) if ripe else -8 * b)
    elif f == 2:
        berry_foot(a, 25, 43)
        berry_foot(a, 34, 43)
        twig(a, [(37, 34), (43, 36), (44, 31)])
        berry(a, cx + 5, cy + 1, rx + 0.6, ry - 0.8, ripe, "beam" if ripe else "glare", "open" if ripe else "tight", 14, puffed=not ripe)
        twig(a, [(22, 38), (17, 40), (15, 36)] if not ripe else [(20, 34), (15, 38), (13, 33)])
        leaf_hat(a, cx + 9, cy - ry + 2.6, 17, 0)
    elif f == 3:
        # 머리부터 들이받는다
        for leg in ([(25, 28), (34, 29), (41, 26)], [(24, 33), (32, 37), (40, 38)]):
            a.limb(leg, [1.2] * 3, STEM, sep=INK, full=True)
            a.ell(*leg[-1], 2, 3, [LEAF[1], LEAF[2], LEAF[3]], sep=INK, full=True, bias=0.1)
        twig(a, [(27, 20), (33, 14), (39, 12)])
        berry(a, 18, 27, rx + 1, ry - 0.6, ripe, "glad" if ripe else "bump", "yell", -16, puffed=not ripe)
        twig(a, [(20, 35), (25, 40), (31, 42)])
        leaf_hat(a, 16, 27 - ry + 1.6, -18, 16)
    else:
        # 신맛에 온몸이 쪼그라든다
        k = 0.84
        for x in (19, 30):
            berry_foot(a, x, 43)
        twig(a, [(31, 32), (36, 28), (34, 23)])
        twig(a, [(16, 32), (11, 28), (13, 23)])
        berry(a, cx, 43 - ry * k, rx * k, ry * k, ripe, "sour", "sour")
        m = a._alpha()
        for p, q in (((17, 38), (19, 40)), ((30, 37), (28, 40)), ((23, 40), (24, 42))):
            a.line([p, q], (RIPE if ripe else RAW)[0], m)
        leaf_hat(a, cx + 1, 43 - ry * k * 2 + 0.6, 0, 18)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [[(42, 41), (46, 41)], [(40, 44), (46, 44)]])
    elif f == 3:
        dash(a, [[(42, 20), (46, 19)], [(43, 32), (46, 32)], [(38, 44), (44, 44)]])
        dash(a, [[(2, 18), (4, 20)], [(1, 25), (3, 25)], [(2, 32), (4, 30)]], BRASS[3])
    elif f == 4:
        dash(a, [[(6, 34), (8, 35)], [(6, 40), (8, 39)], [(41, 34), (39, 35)], [(41, 40), (39, 39)]])
    return a


# ================================================================ 뱀주사위
LIME = [HEAL[0], HEAL[1], HEAL[2], HEAL[2], HEAL[3]]
LIME_BELLY = [BRASS[1], BRASS[3], FIRE[4]]
DICE_FACE = {
    "sly": ["............", "kkkkk..kkkkk", "kkwwk..kkwwk", ".kkk....kkk.", "............"],
    "wink": ["............", "............", "k...k..k...k", ".kkk....kkk.", "............"],
    "keen": ["kk........kk", "kkkk....kkkk", "wwkkw..wwkkw", ".www....www.", "............"],
    "yell": ["kk........kk", ".kkkk..kkkk.", "wkkkw..wkkkw", "wkkww..wkkww", ".www....www."],
    "flat": ["kkkkk..kkkkk", "kwkwk..kwkwk", "kwwkk..kwwkk", "kwkwk..kwkwk", ".kkk....kkk."],
}


def chevrons(t: Body, u: np.ndarray, v: np.ndarray, r: np.ndarray) -> Iterable[tuple[np.ndarray, Ramp]]:
    """등을 따라 늘어선 짙은 점"""
    yield (u % 6.4 < 2.4) & (np.abs(v) < r * 0.62) & (r > 1.6), [TEAL[0], TEAL[0], TEAL[1], TEAL[1], TEAL[1]]


PIPS: dict[int, list[Pt]] = {
    1: [(0, 0)], 2: [(-0.5, -0.5), (0.5, 0.5)], 3: [(-0.56, -0.56), (0, 0), (0.56, 0.56)],
    4: [(-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5), (0.5, 0.5)],
    5: [(-0.56, -0.56), (0.56, -0.56), (0, 0), (-0.56, 0.56), (0.56, 0.56)],
}


def die(a: Rig, x: float, y: float, s: float, rot: float, front: int, top: int, right: int, up: float = 0) -> None:
    """상아 주사위. (x, y)는 앞면 가운데, s는 앞면 반 변. up은 점 묶음을 위로 당기는 정도"""
    a.push(rot, (0, 0), (x, y))
    d = s * 0.62
    F = [(-s, -s), (s, -s), (s, s), (-s, s)]
    T = [(-s, -s), (-s + d, -s - d), (s + d, -s - d), (s, -s)]
    R = [(s, -s), (s + d, -s - d), (s + d, s - d), (s, s)]
    whole = a.poly_mask(F) | a.poly_mask(T) | a.poly_mask(R)
    # 모서리를 한 점씩 둥글린다
    q = np.pad(whole, 1).astype(int)
    near = q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]
    whole &= near > 2
    a._sep(whole, INK, True)
    paint(a, whole & a.poly_mask(F), IV[3])
    paint(a, whole & a.poly_mask(R), IV[1])
    paint(a, whole & a.poly_mask(T), WHITE)
    a.line([F[0], F[1]], WHITE, whole)
    a.line([F[1], F[2]], IV[2], whole)
    a.line([F[3], F[2]], IV[2], whole)
    a.line([(-s + 1, s - 1), (s - 1, s - 1)], IV[2], whole)
    for u, v in PIPS[front]:
        a.stamp(u * s, v * s - up, [(-1, -1), (0, -1), (-1, 0), (0, 0)] if s < 9 else [(-1, -1), (0, -1), (-1, 0), (0, 0), (1, -1), (1, 0), (-1, 1), (0, 1), (1, 1)][:4], INK if front != 1 else RED[2])
    for u, v in PIPS[top]:
        px, py = u * s + d / 2 - v * d * 0.5, -s - d / 2 + v * d * 0.5
        a.stamp(px, py, [(-1, 0), (0, 0), (-1, -1), (0, -1)] if top == 1 else [(-1, 0), (0, 0)], RED[2] if top == 1 else INK)
    for u, v in PIPS[right]:
        px, py = s + d / 2 + u * d * 0.5, v * s - d / 2 - u * d * 0.5
        a.stamp(px, py, [(0, 0), (0, -1)], INK)
    a.pop()


def sandal(a: Rig, x: float, y: float, rot: float) -> None:
    """이마에 부적처럼 붙인 짚신. 옆에서 본 신이라야 신으로 읽힌다"""
    rows = [
        "............kk.",
        "...kkkk....kyak",
        "..kydydkkkkkaak",
        ".kdydydymmmkabk",
        "kydydydykkkkabk",
        "kaaaaaaaaaaaabk",
        "kabababababbbbk",
        ".kbbbbbbbbbbbk.",
        "..kkkkkkkkkkk..",
    ]
    im = Cv(15, 9).grid(0, 0, rows, {"k": INK, "m": LACQ[0], "d": DIRT[2], "y": FIRE[4], "a": PAPER[2], "b": PAPER[0]}).im
    a.cv.paste(im.rotate(-rot, Image.Resampling.NEAREST, expand=True) if rot else im, round(a.at(x, y)[0]) - 7, round(a.at(x, y)[1]) - 5)


def dice_head(a: Rig, x: float, y: float, rot: float, mood: str, mouth: str, shoe: bool = True) -> None:
    a.push(rot, (0, 0), (x, y))
    if mouth == "yell":
        a.puff(a.shape([(6, 1), (5, 7), (-1, 10), (-8, 9.6), (-10.6, 6), (-6, 2)]), LIME_BELLY, 3, sep=INK, full=True)
        a.poly([(4, 1), (3, 5.6), (-2, 8), (-8, 7.6), (-8, 1)], RED[0], sep=INK, full=True)
        a.limb([(1, 5.6), (-3, 6.6), (-6, 6.4)], [1.2, 1.3, 0.9], [ROSE[1], ROSE[2]])
    m = a.shape([(-9.4, 1.6), (-7.8, -2.6), (-2, -5), (4, -4.8), (7.6, -1), (7, 3), (2, 5 if mouth != "yell" else 3), (-6, 4.8 if mouth != "yell" else 3)])
    a.puff(m, LIME[1:], 4, sep=INK, full=True, bias=0.14)
    if mouth != "yell":
        a._put(a.poly_mask([(-10, 2.6), (-2, 3.4), (5, 2), (8, 0), (8, 7), (-10, 7)]) & m, np.where(a.yy > a.at(0, 4)[1], 1, 2), LIME_BELLY)
    stamp_grid(a, -0.6, -0.4, DICE_FACE[mood], EYE)
    if mouth == "grin":
        a.stamp(-1, 2, [(-7, 0), (-6, 1), (-5, 1), (-4, 1), (-3, 1), (-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1), (3, 0), (4, -1)], INK)
        a.stamp(-1, 2, [(-3, 2), (-2, 2)], WHITE)
    elif mouth == "wail":
        stamp_grid(a, -2, 4, [".kkkkk.", "kmmmmmk", ".kkkkk."], EYE)
    if shoe:
        # 붉은 끈으로 이마에 동여맸다
        a.line([(-7, -2.6), (-2, -3.4), (4, -3.2), (8, -1)], RED[2], m)
        sandal(a, 0.6, -5.6, 0)
    a.pop()


def dicesnake(f: int) -> Big:
    a = Rig(FW, FH)
    side = (-0.8, 0.5, 0.3)
    if f in (0, 1):
        b = f
        # 뒤로 돌아가는 몸을 먼저 깔고, 앞으로 도는 몸은 주사위 위에 얹는다
        back = way([(40, 38), (43, 30 + b), (41, 21 + b), (34, 15 + b), (26, 14 + b), (20, 17 + b)], [3.4, 3.4, 3.3, 3.2, 3.2, 3.2], 0, (-0.7, 0.7, -0.7))
        Body(a, back, half=40).skin(LIME, LIME_BELLY, chevrons)
        die(a, 23, 31, 9.4, 0, 5, 1, 2, 1)
        front = way([(5, 26 - b * 3), (5, 32 - b), (8, 38), (15, 41), (25, 41), (34, 40.6), (40, 37)], [1.2, 2, 2.8, 3.3, 3.4, 3.4, 3.4], (6, 6, 8, 10, 10, 8, 4), (0, 1, -0.6))
        Body(a, front, half=40).skin(LIME, LIME_BELLY, chevrons)
        dice_head(a, 13, 17 + b * 1.6, -4 - b * 3, "wink" if b else "sly", "grin")
    elif f == 2:
        k = [ring(25, 38.6, 12.6, 3.6, d, 0.2) for d in (-30, 0, 45, 90, 140, 190, 240, 290)]
        # 목은 똬리 뒤에서 곧장 올라온다. 한 바퀴 더 돌리면 주사위 밑이 엉킨 끈으로 보인다
        k += way([(31, 33), (25, 29.6), (18, 28)], [3.6, 3.6, 3.4], (-6, 0, 6), (0, 1, -0.7))
        tail = way([(26, 5), (34, 3), (41, 6), (43, 14), (42, 24), (40, 33), (38, 38)], [1.2, 1.8, 2.3, 2.7, 3, 3.3, 3.5], -4, (0.6, 0.6, -0.2))
        Body(a, tail[4:] + k, half=40).skin(LIME, LIME_BELLY, chevrons)
        Body(a, tail[:6], half=30).skin(LIME, LIME_BELLY, chevrons)
        die(a, 27, 13.6, 7.4, -8, 4, 1, 3)
        Body(a, way([(42, 16), (37, 20), (29, 21.6), (21, 20)], [2.6, 2.6, 2.2, 1.2], 0, (0, 1, 0)), half=30).skin(LIME, LIME_BELLY, chevrons)
        dice_head(a, 14, 27, -4, "keen", "grin")
    elif f == 3:
        Body(a, way([(45, 24), (45, 31), (41, 38), (33, 41), (28, 37), (32, 30), (34, 23), (31, 17)], [1.2, 2, 2.9, 3.4, 3.5, 3.5, 3.4, 3.2], (0, 0, 0, 0, 2, 4, 4, 4), (0.7, 0.6, 0.1)), half=40).skin(LIME, LIME_BELLY, chevrons)
        die(a, 14, 30.4, 8.6, -24, 5, 1, 3)
        dice_head(a, 28, 14, 4, "yell", "yell")
    else:
        Body(a, way([(41, 20), (43, 27), (41, 34), (36, 39)], [1.2, 2, 2.8, 3.4], 0, (0.4, 0.8, 0)), half=40).skin(LIME, LIME_BELLY, chevrons)
        Body(a, way([(41, 37), (38, 40.4), (31, 41), (21, 41), (14, 40.4)], [3.2, 3.4, 3.6, 3.5, 3.2], 0, (0, 1, -0.6)), half=40).skin(LIME, LIME_BELLY, chevrons)
        die(a, 26, 26, 9.4, 12, 5, 1, 2)
        dice_head(a, 10.6, 38, 4, "flat", "wail", False)
        sandal(a, 9, 24, 90)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [[(12, 6), (14, 8)], [(9, 13), (12, 13)]])
    elif f == 3:
        dash(a, [arc(14, 30, 13, 15, 100, 150), [(2, 44), (8, 44)], [(17, 44), (24, 44)]])
        dash(a, [[(1, 40), (3, 38)], [(2, 19), (4, 20)]], BRASS[3])
    elif f == 4:
        star(a, 5, 11)
        star(a, 44, 9)
        dash(a, [[(14, 16), (14, 12)], [(20, 11), (20, 8)]])
    return a


# ================================================================ 문제 내는 뱀
HIDE = [PUR[0], PUR[1], PUR[2], PUR[3], PUR[4]]
SILVER = [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
UNDER = [PAPER[0], PAPER[2], PAPER[3], GLOW]  # 흰머리와 같은 빛이면 턱이 머릿수건으로 보인다
QUILT = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
GREY = [IV[1], IV[2], IV[3], WHITE]
FILM = [STEEL[2], STEEL[3], STEEL[4], WHITE]
KCENTER = 88


class Coil(Body):
    """비늘 테두리를 새긴 큰 몸통"""

    def scaled(self, bias: float = 0.0) -> np.ndarray:
        a, i = self.a, self.i
        m = self.skin(HIDE, UNDER, gems, bias=bias, plate=6)
        side = np.hypot(self.t[i][..., 0], self.t[i][..., 1])
        big = (self.r[i] > 5) & (side > 0.4) & (self.n[..., 2] > 0.24) & (np.abs(self.al) < math.pi - self.half - 0.1)
        g = self._scales() & big & m
        a.tone(g, HIDE, -1)
        a.tone(g, SILVER, -1)
        return m


def gems(t: Body, u: np.ndarray, v: np.ndarray, r: np.ndarray) -> Iterable[tuple[np.ndarray, Ramp]]:
    """등을 따라 늘어선 은빛 마름모. 속은 자줏빛"""
    d = np.abs(u % 23 - 11.5) / 9.5 + np.abs(v) / (r * 0.78)
    yield (d < 1) & (r > 6), SILVER
    yield (d < 0.56) & (r > 6), [PUR[0], ROSE[0], ROSE[0], ROSE[1], ROSE[2]]
    yield (u % 8 < 2.6) & (r <= 6) & (r > 2), SILVER


def thimble(a: Rig, x: float, y: float, rot: float) -> None:
    """꼬리 끝에 낀 골무"""
    a.push(rot, (0, 0), (x, y))
    # 붉고 뾰족하면 입술연지로 보인다
    m = a.puff(a.shape([(-5, 4), (-5.4, -1), (-3.8, -5), (0, -6.4), (3.8, -5), (5.4, -1), (5, 4)]), BRASS, 5, sep=INK, full=True, bias=0.16)
    a.line([(-6, 3), (6, 3)], RED[2], m)
    a.line([(-6, 2), (6, 2)], IV[3], m)
    a.stamp(0, -2, [(0, -1), (-1, 0), (1, 0), (0, 1)], RED[2])
    a.stamp(0, -2, [(0, 0)], WHITE)
    a.pop()


def coils(a: Rig, neck: Sequence[tuple[float, float, float, float]], tail: Sequence[tuple[float, float, float]] | None, b: float = 0, lean: float = 0) -> None:
    """두 바퀴 감은 몸. neck은 (x, y, z, 굵기), tail은 끝에서 몸 쪽으로 (x, y, 굵기)"""
    k = [Knot(x, y, -30, r, (0.3, 0.4, -1)) for x, y, r in tail] if tail else []
    # 등을 보는 쪽으로 눕혀 마름모가 온전히 보인다
    k += [ring(KCENTER, 118, 44, 14, d, 0.18, -1.7) for d in ((-22, 0, 45, 90, 135, 180, 225, 270) if tail else (0, 45, 90, 135, 180, 225, 270))]
    k += [ring(KCENTER + 2 + lean, 103 + b, 32, 13, d, 0.19, -1.7) for d in (322, 365, 405, 450, 495, 540, 590)]
    k += [Knot(x, y, z, r, (-0.9, 0.3, 0.35)) for x, y, z, r in neck]
    Coil(a, k, 5, 50).scaled()


def brazier(a: Rig, ph: int = 0) -> None:
    """놋화로. 재 속에 숯불이 살아 있고 밤이 익는다"""
    for x, t in ((11, -1), (39, 1)):
        a.limb([(x, 128), (x + t * 2, 135), (x + t * 4, 139)], [3.4, 2.8, 2.6], BRASS[:3], sep=INK, full=True)
    a.limb([(25, 131), (25, 139)], [3.4, 2.8], BRASS, sep=INK, full=True)
    m = a.puff(a.shape([(5, 114), (45, 114), (43, 124), (36, 131), (25, 133), (14, 131), (7, 124)]), BRASS, 11, sep=INK, full=True, bias=0.02)
    # 배에 두른 두 줄과 고리
    for y in (120, 122):
        a.line([(5, y), (15, y + 3), (25, y + 4), (35, y + 3), (45, y)], BRASS[0 if y == 120 else 3], m)
    a.ell(25, 113.4, 22, 5.6, BRASS[1:], sep=INK, full=True, bias=0.3)
    pit = a.ell(25, 113, 18.6, 4, [IV[0], IV[1]], bias=0.2)
    a._sep(pit, BRASS[0], True)
    for i, (x, y, r) in enumerate(((14, 112.6, 4), (21, 110.6, 4.4), (29, 110.4, 4.6), (36, 112.4, 4), (25, 113.6, 4))):
        a.ell(x, y, r, r * 0.8, [FIRE[0], FIRE[1], FIRE[2], FIRE[3] if (i + ph) % 2 else FIRE[4]], sep=INK, full=True, bias=0.16)
        a.stamp(x, y, [(-1, 1), (0, 1), (1, 0)], FIRE[0])
    # 부젓가락. 밤 둘을 좌우로 고르게 놓으면 눈으로 보이므로 왼쪽으로 몬다
    for x, t in ((38, 0), (41, 3)):
        a.limb([(x - 4, 112), (x + t, 95)], [1.1, 1.1], [STEEL[1], STEEL[2], STEEL[3]], sep=INK, full=True)
        a.ell(x + t, 94, 1.7, 1.6, BRASS[1:], sep=INK, full=True)
    for x, y in ((13, 109), (24, 107)):
        m = a.puff(a.shape([(x - 5, y + 1), (x - 3.4, y - 2), (x, y - 5), (x + 3.4, y - 2), (x + 5, y + 1), (x + 2.6, y + 3.4), (x - 2.6, y + 3.4)]), LACQ[1:], 3, sep=INK, full=True, bias=0.12)
        # 밤 밑동과 칼집
        paint(a, m & (a.yy > y + 1.4), DIRT[4])
        a.stamp(x, y - 2, [(0, 0), (0, 1), (0, 2), (1, 1)], PAPER[3])


def film_mark(a: Rig, m: np.ndarray, x: np.ndarray, y: np.ndarray) -> None:
    """허물에 남은 비늘 그물"""
    a.tone(m & (((x + y) % 8 < 1) | ((x - y) % 8 < 1)), FILM, -1)


def swirl(a: Rig, x: float, y: float, r: float) -> None:
    """두루마리의 단면"""
    a.ell(x, y, r, r, FILM[1:], sep=INK, full=True, bias=0.1)
    a.line([polar((x, y), t, r * 0.72 * (1 - (t + 60) / 760)) for t in range(-60, 640, 30)], STEEL[1])


def scroll(a: Rig, dy: float = 0) -> None:
    """곁에 둔 허물 두루마리. 끝자락이 조금 펴져 점무늬가 보인다"""
    a.push(0, (0, 0), (-2, dy))
    m = a.puff(a.shape([(92, 139), (99, 129), (120, 127), (132, 139), (132, 142), (92, 142)], False), FILM, 4, sep=INK, full=True, bias=0.2)
    film_mark(a, m, a.xx, a.yy * 1.6)
    for x, y in ((101, 133), (106, 133), (111, 133), (99, 137), (109, 137), (114, 137)):
        a.stamp(x, y, [(0, 0), (1, 0), (0, 1), (1, 1)], RED[1])
    m = a.limb([(121, 132.6), (138, 130.6), (152, 128.8)], [7.4, 7.6, 7.4], FILM, sep=INK, full=True, bias=0.02)
    film_mark(a, m, a.xx, a.yy + a.xx * 0.1)
    for x, y in ((136, 131), (139, 131)):
        a.line([(x, y - 9), (x + 1.4, y), (x + 1, y + 9)], RED[2] if x == 136 else RED[1], m)
    a.limb([(138, 130), (134, 134), (133, 138)], [1.4, 1.6, 1], RED[1:], sep=INK, full=True)
    a.limb([(138, 130), (143, 133), (145, 137)], [1.4, 1.6, 1], RED[1:], sep=INK, full=True)
    a.ell(138, 130, 2.2, 2, RED[1:], sep=INK, full=True)
    swirl(a, 120, 132.6, 7.4)
    a.pop()


def vest(a: Rig, rot: float = 0, off: Pt = (0, 0), b: float = 0) -> None:
    """누비 배자. 세로로 촘촘히 누비고 흰 털로 가를 둘렀다"""
    a.push(rot, (90, 104), off)
    m = a.puff(a.shape([(74, 74 + b), (84, 73 + b), (96, 70 + b), (107, 65 + b), (116, 76 + b), (120, 89 + b), (121, 103), (109, 111), (90, 114), (71, 111), (61, 104), (63, 91 + b), (67, 80 + b)]), QUILT, 15, sep=INK, full=True, bias=0.04)
    for x0, x1, x2 in ((72, 67, 66), (77, 73, 72), (90, 91, 91), (95, 98, 99), (100, 105, 107), (105, 111, 114)):
        pts = spline([(x0, 66 + b), (x1, 88 + b * 0.5), (x2, 113)], 24)
        line = [tuple(p) for p in pts]
        a.line(line, QUILT[0], m)
        # 땀이 한 땀씩 밝게 보인다
        for i in range(2, len(line) - 2, 5):
            q = (line[i][0] + 1, line[i][1])
            if m[a.ip(*q)[::-1]]:
                a.px([q], QUILT[3])
    fur: list[tuple[float, float, float]] = []

    def trim(pts: Sequence[Pt], r: float) -> None:
        s = spline(pts, 30)
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
        for i, d in enumerate(np.arange(0, run[-1] + 0.1, r * 1.25)):
            fur.append((float(np.interp(d, run, s[:, 0])), float(np.interp(d, run, s[:, 1])), r if i % 2 else r * 0.86))

    trim([(62, 104), (72, 111), (90, 114), (109, 111), (121, 103)], 2.9)
    trim([(83, 74 + b), (82, 90 + b * 0.5), (81, 112)], 2.6)
    trim([(73, 73 + b), (81, 75 + b), (91, 73 + b), (101, 69 + b), (108, 63 + b)], 3.3)
    for x, y, r in fur:
        a.ell(x, y, r + 1, r + 1, [INK])
    for x, y, r in fur:
        a.ell(x, y, r, r, [IV[1], IV[2], IV[3], WHITE], bias=0.14)
    # 호박 단추
    for y in (86, 97):
        a.limb([(76, y + b * 0.5), (88, y + b * 0.5)], [1, 1], RED[1:3], sep=INK, full=True)
        a.ell(82, y + b * 0.5, 3, 2.8, FOX, sep=INK, full=True, bias=0.14)
        a.stamp(81, y - 1 + b * 0.5, [(0, 0)], WHITE)
    a.pop()


GRAN_EYE = {
    "warm": (["....kkkk....", "..kkkkkkkk..", ".kkkk..kkkk.", "kkk......kkk", "kk........kk", "............", "............"],) * 2,
    # 두루마리를 슬쩍 훔쳐본다
    "steal": (["............", "...kkkkkk...", ".kkppppppkk.", "kpppppppppkk", "kkkkkkkkkkkk", "kwwwwwkkkkkk", "kwwwwwkkwwkk", ".kwwwwkkkkk.", "..kkkkkkkk.."],) * 2,
    "spark": (["...kkkkkk...", ".kkkkkkkkkk.", "kkwkkkkkkwkk", "kwkkwwkkkkwk", "kwkwwwkkkkwk", "kwkkwwkkkkwk", "kwkkkkkwwkwk", "kwwkkkkwkwwk", ".kwwwkkwwwk.", "..kkkkkkkk.."],) * 2,
    "keen": (["kkk.........", "kkkkkk......", ".kkkkkkkk...", "kwwkkkkkkk..", "kwkkkkkwkkk.", "kwkkwwkwwwkk", "kwkkkkkwwwwk", ".kwkkkwwwwk.", "..kkkkkkkk.."], [".........kkk", "......kkkkkk", "...kkkkkkkk.", "..kkkkkkkwwk", ".kkwkkkkkwwk", "kwwkkwwkwwwk", "kwwkkkkkwwwk", ".kwwkkkwwwk.", "..kkkkkkkk.."]),
    "read": (["............", "...kkkkkk...", ".kkppppppkk.", "kppppppppppk", "kpppppppppkk", "kkkkkkkkkkkk", "kwwkkkkkwwwk", ".kwkkwwkwwk.", "..kkkkkkkk.."],) * 2,
    "ouch": (["kk..........", "kkkk........", "..kkkkk.....", ".....kkkkk..", "........kkk.", ".....kkkkk..", "..kkkkk.....", "kkkk........", "kk.........."], ["..........kk", "........kkkk", ".....kkkkk..", "..kkkkk.....", ".kkk........", "..kkkkk.....", ".....kkkkk..", "........kkkk", "..........kk"]),
    "shock": (["...kkkkkk...", ".kkwwwwwwkk.", ".kwwwwwwwwk.", "kwwwwwwwwwwk", "kwwwwkkwwwwk", "kwwwkkkkwwwk", "kwwwwkkwwwwk", "kwwwwwwwwwwk", ".kwwwwwwwwk.", ".kkwwwwwwkk.", "...kkkkkk..."],) * 2,
}
LID = {**EYE, "p": PUR[4]}


def lens(a: Rig, x: float, y: float, r: float, glint: bool = True) -> None:
    """금테 안경알. 테만 두르고 속은 비운다"""
    cx, cy = a.at(x, y)
    d = np.hypot(a.xx - cx, a.yy - cy)
    if abs(a.ang) > 0.2:
        # 비뚤어진 안경알은 입과 턱에 걸친다. 속을 비우면 뒤엉킨 얼룩이 된다
        paint(a, d <= r, PUR[2])
        paint(a, (d <= r) & (a.yy > cy + r * 0.3), PUR[1])
    paint(a, (d <= r + 1.5) & (d > r - 1.6), INK)
    paint(a, (d <= r + 0.6) & (d > r - 0.7), BRASS[2])
    paint(a, (d <= r + 0.6) & (d > r - 0.7) & (a.xx + a.yy < cx + cy - r * 0.5), BRASS[3])
    if glint:
        for k in (0, 1):
            a.line([(x - r * 0.5 + k, y + 1), (x + k, y - r * 0.5)], WHITE)
        a.line([(x + 1, y + r * 0.45), (x + r * 0.5, y)], WHITE)


def glasses(a: Rig, dx: float, dy: float, rot: float, glint: bool = True, r: float = 6.6) -> None:
    a.push(rot, (-10, 4), (dx, dy))
    # 귀 쪽으로 넘어가는 다리. 비뚤어지면 벗겨져 아래로 처진다
    a.limb([(5, 6), (15, 2), (25, 0)] if abs(rot) < 15 else [(5, 7), (11, 13), (18, 15)], [1, 1, 1], BRASS[1:], sep=INK, full=True)
    lens(a, -21, 6, r, glint)
    lens(a, -2, 6, r, glint)
    a.limb([(-14, 5), (-11.5, 3.6), (-9, 5)], [0.8, 0.8, 0.8], BRASS[2:], sep=INK, full=True)
    a.pop()


def pin(a: Rig, dx: float = 0, dy: float = 0, rot: float = 0) -> None:
    """은비녀. 머리는 매화 한 송이다. 둥글기만 하면 숟가락으로 보인다"""
    a.push(rot, (36, 2), (dx, dy))
    a.limb([(22, 15), (36, 3), (51, -11)], [1.2, 1.7, 1.8], [STEEL[1], STEEL[3], STEEL[4], WHITE], sep=INK, full=True, bias=0.1)
    c = (54, -13.6)
    petals = [polar(c, t, 4.2) for t in range(45, 405, 72)]
    for x, y in petals:
        a.ell(x, y, 3.9, 3.9, [INK])
    for x, y in petals:
        a.ell(x, y, 2.9, 2.9, [STEEL[2], STEEL[3], STEEL[4], WHITE], bias=0.12)
    a.ell(*c, 2.3, 2.3, RED[1:], sep=STEEL[1], full=True, bias=0.15)
    a.pop()


def tresses(a: Rig, m: np.ndarray, lines: Sequence[Sequence[Pt]]) -> None:
    """빗어 넘긴 결. 어두운 골만 긋는다. 밝은 줄까지 겹치면 감은 천으로 보인다"""
    for ln in lines:
        a.line([tuple(p) for p in spline(ln, 10)], IV[1], m)


def granny(a: Rig, x: float, y: float, rot: float, eyes: str, mouth: str, specs: tuple[float, float, float] = (0, 0, 0), stick: tuple[float, float, float] = (0, 0, 0), loose: bool = False) -> None:
    """뱀 할머니의 머리. (x, y)는 머리 가운데"""
    a.push(rot, (0, 0), (x, y))
    wide = mouth == "bite"
    # 쪽 찐 머리와 비녀는 머리 뒤에 있다
    pin(a, *stick)
    bun = a.ell(35, 3, 11.4, 11, GREY, sep=INK, full=True, bias=0.05)
    # 틀어 올린 쪽. 결이 가운데로 감긴다
    tresses(a, bun, [[polar((36, 3), t, 8.4 * (1 - (t + 30) / 620)) for t in range(-30, 480, 40)], [(24, -2), (30, -7), (38, -8)]])
    if wide:
        a.puff(a.shape([(21, 6), (22, 22), (10, 34), (-9, 39.6), (-26, 37), (-30, 29), (-18, 14)]), UNDER, 9, sep=INK, full=True, bias=0)
        a.poly([(17, 6), (17, 20), (7, 30), (-9, 34.6), (-24, 33), (-26, 8)], RED[0], sep=INK, full=True)
        # 혀끝을 먼저 깔아야 혀 가운데에 외곽선이 남지 않는다
        a.limb([(-14, 30), (-24, 28.4), (-32, 31)], [2.4, 2, 1.2], [ROSE[0], ROSE[1], ROSE[2]], sep=INK, full=True)
        a.limb([(9, 23), (-3, 29), (-19, 29.4)], [4, 4.6, 2.4], [ROSE[0], ROSE[1], ROSE[2]], bias=0.1)
    else:
        jaw = a.puff(a.shape([(-31, 6), (-29, 17), (-20, 23), (-4, 25.6), (12, 24), (23, 16), (24, 4), (-10, 2)]), UNDER, 9, sep=INK, full=True, bias=0.02)
        # 겹쳐진 턱
        a.line([(-16, 21), (-4, 22), (9, 20), (17, 15)], UNDER[0], jaw)
    low = 14 if wide else 16
    m = a.shape([(-34, 5), (-32, -3), (-25, -9), (-15, -15), (-2, -19), (13, -19), (24, -13), (29, -2), (27, 9), (17, low), (0, low + (0 if wide else 1)), (-18, low - 1), (-30, low - 3)])
    a.puff(m, HIDE, 14, sep=INK if wide else None, full=wide, bias=0.08)
    if not wide:
        lip = {
            "smile": [(-34, 7), (-28, 12), (-17, 15), (-2, 15), (11, 12), (19, 6)],
            "sly": [(-33, 11), (-24, 13), (-12, 13.6), (2, 14.4), (13, 12), (19, 6)],
            "ask": [(-33, 9), (-27, 13), (-16, 15.6), (-2, 16), (11, 13), (19, 6)],
            "wavy": [(-32, 12), (-26, 10), (-20, 14), (-13, 11), (-6, 15), (1, 12), (8, 15), (16, 10)],
        }[mouth]
        s = [tuple(v) for v in spline(lip, 10)]
        chin = a.poly_mask([*s, (24, 7), (30, 10), (24, 24), (0, 30), (-38, 24)]) & m
        a._put(chin, np.where(a.yy > a.at(0, 14)[1], 1, 2), UNDER)
        if mouth in ("ask", "wavy"):
            # 살짝 벌린 입. 금니 하나
            gap = [(-20, 14.6), (-10, 16), (2, 15.6), (8, 13.6), (4, 19), (-6, 21.6), (-15, 20)] if mouth == "ask" else [(-14, 11), (-6, 15), (1, 12), (6, 14), (3, 20), (-5, 22), (-12, 19)]
            a.poly(gap, RED[0], sep=INK, full=True)
            a.limb([(-9, 19.4), (-2, 19)], [1.8, 1.6], [ROSE[1], ROSE[2]])
            a.stamp(-13, 16, [(0, 0), (1, 0), (0, 1), (1, 1)], BRASS[3])
        a.line(s, INK)
    else:
        for tx, c in ((-23, BRASS[2]), (2, IV[2])):
            bx, by = a.ip(tx, 13)
            a.cv.grid(bx - 3, by, ["kwwwwk", "kwwwwk", "kwwwsk", ".kwwk.", ".kwsk.", "..kk.."], {"k": INK, "w": WHITE if c == IV[2] else BRASS[3], "s": c})
    a.px([(-31, 2), (-30, 2), (-27, 0), (-26, 0)], HIDE[0])
    # 볼과 눈가의 주름
    a.ell(13, 6.4, 4.4, 2.6, [ROSE[2]], clip=m)
    a.stamp(12.6, 6, [(-2, 1), (-1, 0), (1, 1), (2, 0)], ROSE[1])
    if not wide:
        # 볼 뒤로 말려 올라간 입꼬리
        a.line([(s[-1][0] - 2, s[-1][1] + 2), (s[-1][0] + 1, s[-1][1] - 1), (s[-1][0] + 1, s[-1][1] - 3)], INK, m)
    # 흰머리. 이마 위 가르마에서 양쪽으로 갈라 빗어 쪽으로 모은다. 이마가 세모로 드러나야 머리카락으로 읽힌다
    back = a.shape([(-9, -21), (-4, -26), (8, -28), (20, -24), (29, -14), (33, -3), (28, 5), (23, 0), (18, -7), (9, -13), (0, -17)])
    a.puff(back, GREY, 10, sep=INK, full=True, bias=0.06)
    tresses(a, back, [[(-7, -21), (6, -17), (18, -9), (27, 2)], [(-7, -22), (8, -21), (21, -13), (30, 0)], [(-6, -24), (10, -25), (24, -17), (32, -4)]])
    side = a.shape([(-9, -21), (-5, -25), (-13, -24), (-21, -18), (-26, -10), (-22, -10), (-15, -15)])
    a.puff(side, GREY, 5, sep=INK, full=True, bias=0.1)
    tresses(a, side, [[(-8, -22), (-16, -18), (-23, -11)]])
    if loose:
        a.limb([(-12, -22), (-22, -25), (-29, -20), (-28, -15)], [1.5, 1.4, 1.2, 0.8], GREY, sep=INK, full=True)
        a.limb([(6, -26), (2, -32), (-4, -33)], [1.5, 1.2, 0.8], GREY, sep=INK, full=True)
    glasses(a, *specs, glint=eyes != "shock", r=8.4 if eyes == "shock" else 6.6)
    for (ex, ey), rows in zip(((-21, 6), (-2, 6)) if eyes == "shock" else ((-16, -6), (3, -7)), GRAN_EYE[eyes]):
        if eyes == "shock":
            stamp_grid(a, ex + specs[0], ey + specs[1], rows, LID)
        else:
            stamp_grid(a, ex, ey, rows, LID)
    if eyes == "warm":
        # 웃을 때 접히는 눈가
        for p, q in (((11, -8), (13, -9)), ((11, -5), (14, -5)), ((-25, -5), (-26, -4))):
            a.line([p, q], HIDE[1], m)
    a.pop()


SHEET_KIT = {"k": INK, "r": RED[1], "o": RED[2]}


def unrolled(a: Rig) -> None:
    """활짝 펼친 허물 두루마리. 답 자리에는 점무늬뿐이다"""
    s = spline([(149, 46), (131, 56), (108, 82), (80, 92), (52, 88.6), (22, 97)], 40)
    h = 15.0
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    up, dn = [(x, y - h) for x, y in s], [(x, y + h) for x, y in s]
    m = a.poly_mask([*up, *dn[::-1]])
    a._sep(m, INK, True)
    order = np.argsort(s[:, 0])
    mid = np.interp(a.xx, s[order, 0], s[order, 1])
    u = np.interp(a.xx, s[order, 0], run[order])
    slope = np.interp(a.xx, s[order, 0], np.gradient(s[:, 1], run)[order])
    # 굽이진 자리마다 빛이 갈린다
    a._put(m, np.where(slope > 0.62, 1, np.where(slope > 0.1, 2, 3)), FILM)
    v = a.yy - mid
    film_mark(a, m, u, v)
    for d in (-h + 2, h - 2):
        paint(a, m & (np.abs(v - d) < 0.8), RED[1])
    # 점무늬 석 줄. 글자를 대신한다
    n = 0
    for k in np.arange(16, run[-1] - 8, 9.0):
        x, y = np.interp(k, run, s[:, 0]), np.interp(k, run, s[:, 1])
        for j, c in ((-6, 0), (0, 1), (6, 2)):
            n += 1
            if (n * 7) % 5 == 0:
                continue
            a.cv.grid(round(x) - 1, round(y) + j - 1, [["rr", "rr"], ["kkk", "k.k", "kkk"], ["ook", "ook"]][(n + c) % 3], SHEET_KIT)
    for (x, y), r in zip((s[0], s[-1]), (3.2, 5.4)):
        a.limb([(x, y - h - 1), (x, y + h + 1)], [r, r], FILM, sep=INK, full=True)
        for e in (-1, 1):
            a.ell(x, y + e * (h + 3), r * 0.8, 2, LACQ[1:], sep=INK, full=True, bias=0.1)


TAIL = [(147, 57, 3.4), (150, 66, 4.6), (145, 78, 6.2), (141, 90, 8.2), (145, 103, 10.6)]


def riddlesnake(name: str) -> Big:
    a = Rig(KW, KH)
    if name in ("idle", "breathe"):
        b = 1.0 if name == "breathe" else 0.0
        tail = TAIL if not b else [(133, 58, 3.4), (140, 64, 4.6), (143, 77, 6.2), (141, 90, 8.2), (145, 103, 10.6)]
        coils(a, [(100, 88 + b, -12, 12.4), (100, 74 + b, -4, 12), (88, 62 + b, 4, 11.6), (76, 56 + b, 8, 11)], tail, b)
        thimble(a, *((148, 53, 16) if not b else (128.6, 55, -52)))
        scroll(a)
        vest(a, 0, (0, 0), b)
        granny(a, 60, 41 + b * 1.6, -5 + b * 4, "steal" if b else "warm", "sly" if b else "smile")
        brazier(a, int(b))
    elif name == "ready":
        # 꼬리를 손가락처럼 세워 문제를 낸다
        coils(a, [(100, 86, -12, 12.4), (103, 70, -4, 12), (92, 56, 4, 11.6), (78, 50, 8, 11)], [(138, 23, 3.4), (139, 34, 4.8), (142, 52, 6.4), (143, 72, 8.2), (145, 94, 10.4)], 0, 1)
        thimble(a, 137.6, 18, -4)
        scroll(a)
        vest(a, 2, (2, -3))
        granny(a, 62, 37, -10, "spark", "ask", (-1, 1, 0))
        brazier(a)
    elif name == "strike":
        coils(a, [(106, 86, -12, 12.4), (112, 68, -4, 12), (100, 54, 4, 12), (80, 54, 10, 12), (62, 60, 14, 11.6)], [(152, 66, 3.4), (146, 74, 4.8), (148, 84, 6.4), (143, 94, 8.4), (145, 104, 10.6)], 0, 5)
        thimble(a, 153, 61, 30)
        scroll(a)
        vest(a, 3, (10, 2))
        brazier(a)
        granny(a, 43, 60, -2, "keen", "bite", (0, -2, -3))
    elif name == "cast":
        coils(a, [(100, 86, -12, 12.4), (100, 72, -4, 12), (88, 58, 4, 11.6), (76, 50, 8, 11)], [(150, 34, 3.4), (154, 46, 4.8), (151, 60, 6.4), (145, 76, 8.4), (145, 96, 10.6)], 0)
        vest(a)
        brazier(a)
        unrolled(a)
        thimble(a, 147.6, 27, -16)
        granny(a, 62, 37, -3, "read", "ask", (0, 1, 0))
    elif name == "hurt":
        coils(a, [(104, 88, -12, 12.4), (112, 76, -4, 12), (104, 62, 4, 11.6), (92, 56, 8, 11)], [(153, 74, 3.4), (149, 82, 4.8), (150, 90, 6.4), (145, 97, 8.4), (146, 106, 10.6)], 1, 4)
        thimble(a, 153.6, 69, 10)
        scroll(a)
        vest(a, 6, (6, 1))
        granny(a, 78, 43, 13, "ouch", "wavy", (-3, 1, -28), (3, -5, -16), True)
        brazier(a, 1)
    else:
        # 정답에 말문이 막혀 제 꼬리로 입을 막는다
        coils(a, [(100, 90, -12, 12.4), (102, 78, -4, 12), (90, 68, 4, 11.6), (78, 62, 8, 11)], None, 1)
        vest(a, 0, (0, 3), 2)
        granny(a, 62, 45, 3, "shock", "sly", (3, -10, 0), (0, -2, -8), True)
        brazier(a, 1)
        Coil(a, [Knot(x, y, 60, r, (0.1, 0.6, -1)) for x, y, r in ((37, 62, 4.6), (50, 66, 6.4), (68, 66, 7.8), (90, 69, 9.6), (112, 78.5, 11.2), (130, 94, 12.4), (134, 110, 13), (124, 121, 13.4))], 5, 40).scaled()
        thimble(a, 32, 60.6, -76)
        scroll(a)
    plug(a, 6)
    a = finish(a, KFOOT)
    if name == "ready":
        dash(a, [[(127, 14), (123, 11)], [(126, 22), (121, 22)], [(148, 13), (152, 9)], [(150, 22), (155, 22)], [(138, 7), (138, 3)]], BRASS[3])
        star(a, 14, 30, WHITE, 2)
        star(a, 22, 14, BRASS[3])
    elif name == "strike":
        dash(a, [arc(64, 60, 58, 46, 100, 140), arc(64, 60, 52, 40, 104, 138)])
    elif name == "cast":
        for x, y, c in ((22, 68, BRASS[3]), (10, 60, WHITE), (12, 40, BRASS[3]), (131, 30, BRASS[3]), (98, 7, WHITE), (24, 20, WHITE)):
            star(a, x, y, c, 2 if c == WHITE else 1)
    elif name == "hurt":
        star(a, 30, 22, BRASS[3], 2)
        star(a, 40, 8, WHITE)
        dash(a, [[(28, 40), (22, 38)], [(30, 50), (24, 52)]])
    elif name == "hush":
        dash(a, [[(24, 30), (18, 26)], [(34, 18), (30, 12)], [(20, 42), (13, 42)]])
        a.cv.grid(90, 12, ["...k...", "..kbk..", "..kbk..", ".kbbbk.", "kbwbbbk", "kbwbbdk", ".kbbdk.", "..kkk.."], {"k": INK, "b": BLUE[4], "w": WHITE, "d": BLUE[3]})
    return a


# ================================================================ 기운의 아이콘
def charm() -> Cv:
    """뱀의 허물 한 조각에 꽂은 은비녀. 24x24"""
    a = Rig(24, 24)
    # 허물에 자줏빛이 남아야 은비녀와 갈린다. 아래 끝은 찢겨 들쭉날쭉하다
    m = a.puff(a.shape([(2, 5), (8, 3), (14, 5), (21, 4), (20, 12), (21, 18), (18, 22), (16, 18.6), (13, 22), (10, 18.6), (7, 22), (4, 19), (2, 21), (3.4, 13)], False), [PUR[2], PUR[3], PUR[4], PUR[4]], 4, sep=INK, full=True, bias=0.16)
    # 기와처럼 겹친 비늘
    for j, y in enumerate(range(4, 22, 4)):
        for x in range(j % 2 * 3 - 1, 26, 6):
            for i, k in ((-2, 0), (-1, 1), (0, 2), (1, 1), (2, 0)):
                if 0 <= x + i < 24 and y + k < 24 and m[y + k, x + i]:
                    a.cv.px(x + i, y + k, PUR[2] if k == 2 else PUR[3])
    a.limb([(3, 21), (9, 14), (15, 8)], [0.8, 1.3, 1.4], [STEEL[1], STEEL[2], STEEL[4], WHITE], sep=INK, full=True, bias=0.1)
    # 매화 머리. 이 크기에서는 꽃잎을 한 점씩 찍어야 다섯 장으로 보인다
    a.cv.grid(11, 1, [
        "....kkk....", "...kwwsk...", ".kkkwwskkk.", "kwwskwskwsk", "kwwwrorwssk", ".kkkorrkkk.", "..kwsrwsk..", ".kwwskwwsk.", ".kwsk.kssk.", "..kk...kk..",
    ], {"k": INK, "w": WHITE, "s": STEEL[3], "r": RED[2], "o": RED[3]})
    return finish(a, 23).cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "slysnake": slysnake, "silkpython": silkpython, "snakeberry": snakeberry, "snakeberry+1": lambda f: snakeberry(f, True), "dicesnake": dicesnake,
}
COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "hush")


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모으고 낱장으로도 크게 뽑는다"""
    light, dark = "#606c3c", "#30281f"

    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    to.mkdir(parents=True, exist_ok=True)
    page = Image.new("RGBA", (big.width * 2, small.height * 5 + big.height * 6 + 50), rgba(dark))
    page.paste(flat(small, 4, light), (0, 0))
    x = small.width * 4 + 10
    page.paste(flat(small, 4, dark), (x, 0))
    y, x = small.height * 4 + 10, 0
    page.paste(flat(big, 2, dark), (0, y))
    y += big.height * 2 + 10
    page.paste(flat(big, 2, light), (0, y))
    y += big.height * 2 + 10
    page.paste(flat(big, 1, light), (0, y))
    page.paste(flat(black(big), 1, light), (big.width, y))
    y += big.height + 10
    for im, k, bg in ((small, 1, light), (small, 1, dark), (black(small), 1, light), (icon, 9, light), (icon, 9, dark), (icon, 1, dark)):
        cell = flat(im, k, bg)
        page.paste(cell, (x, y))
        x += cell.width + 10
    page.convert("RGB").save(to / "all.png")
    flat(small, 6, "#606c3c").convert("RGB").save(to / "mobs.png")
    flat(small, 6, "#30281f").convert("RGB").save(to / "mobs_dark.png")
    for s in range(0, len(COLS), 2):
        flat(big.crop((s * KW, 0, min(len(COLS), s + 2) * KW, KH)), 5, "#30281f" if s % 4 == 0 else "#606c3c").convert("RGB").save(to / f"king_{s}.png")


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    kings = [riddlesnake(n).cv for n in COLS]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet([kings], KW, KH), charm().im
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            # 몸을 던지는 공격 칸은 바닥에서 조금 떠도 된다
            inspect(f"{n} {f}", cv, FOOT, 6 if f == 3 else 0)
    for n, cv in zip(COLS, kings):
        inspect(f"riddlesnake {n}", cv, KFOOT)
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0].im)[:, :, 3])[0].min())
    save(small, "mobs_longporch.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_riddlesnake.png", {
        "fw": KW, "fh": KH, "ox": 84, "oy": KFOOT + 1, "tall": KFOOT + 1 - top, "rows": [{c: i for i, c in enumerate(COLS)}],
    })


if __name__ == "__main__":
    main()
