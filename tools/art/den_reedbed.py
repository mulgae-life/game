"""곁 사냥터 "갈대밭": 알락해오라기, 소금쟁이, 물거미, 뻐꾸기, 맡긴 알, 뻐꾸기 새끼와 왕 학 선비, 학 소매 노리개.

실행: python3 tools/art/den_reedbed.py [--preview 폴더]
결과: public/assets/mobs_reedbed.png/json(48x48, 다섯 칸씩 여섯 줄)
      public/assets/boss_cranescholar.png/json(128x144, 여덟 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, face, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, RED = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["red"]
FIRE, ROSE, BRASS, LEAF = P["fire"], P["rose"], P["brass"], P["leaf"]
BLUE, STEEL, NIGHT, TEAL, WATER, FF = P["blue"], P["steel"], P["night"], P["teal"], P["water"], P["foxfire"]

FW = FH = 48
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄
KW, KH = 128, 144
KFOOT = 141  # 왕의 발바닥 외곽선이 놓이는 줄
KING_X = 72  # 왕의 딛고 선 발


# ================================================================ 함께 쓰는 붓
def part(a: Big, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, bias: float = 0) -> np.ndarray:
    """검은 테를 두른 덩어리"""
    return a.limb(pts, rr, ramp, sep=INK, full=True, bias=bias)


def blob(a: Big, x: float, y: float, rx: float, ry: float, ramp: Ramp, rot: float = 0, bias: float = 0) -> np.ndarray:
    return a.ell(x, y, rx, ry, ramp, rot=rot, sep=INK, full=True, bias=bias)


def slab(a: Big, pts: Sequence[Pt], ramp: Ramp, r: float = 4, smooth: bool = False, bias: float = 0) -> np.ndarray:
    return a.puff(a.shape(pts, smooth), ramp, r, sep=INK, full=True, bias=bias)


def over(a: Big, draw: Callable[[Big], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선. 그림 위와 칸 가장자리 한 줄은 비운다"""
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, clear)


def star4(a: Big, x: int, y: int, c: str = BRASS[3], n: int = 1) -> None:
    a.cv.dots([(x + i, y) for i in range(-n, n + 1)] + [(x, y + i) for i in range(-n, n + 1)], c)


def drop(a: Big, x: int, y: int) -> None:
    """물방울"""
    a.cv.grid(x, y, [".k.", "kwk", "kbk", ".k."], {"k": INK, "w": WHITE, "b": BLUE[4]})


def mix(p: Pt, q: Pt, k: float) -> Pt:
    return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)


REED = [LEAF[2], LEAF[3], LEAF[4]]
PLUME = [DIRT[2], PAPER[1], PAPER[2], PAPER[3]]


def plume(a: Big, root: Pt, pts: Sequence[Pt], w: float, ramp: Ramp = PLUME) -> None:
    """갈대 이삭. 가운데가 굵고 끝이 처지며, 결을 어긋나게 그어 보풀이 인 것처럼 보인다"""
    q = [root, *pts]
    m = a.limb(q, [w * 0.5, *([w] * (len(pts) - 1)), 0.6], ramp, sep=INK, full=True, bias=0.08, fur=(0.24, len(q) * 2.0))
    s = spline(q, 8)
    for i in range(3, len(s) - 2, 5):
        x, y = s[i]
        a.line([(x, y), (x + w * 0.7, y + w * 0.9)], ramp[0], m)


def blade(a: Big, root: Pt, mid: Pt, tip: Pt, w: float = 1.5, ramp: Ramp = REED) -> None:
    """갈대 잎"""
    part(a, [root, mid, tip], [w * 0.6, w, 0.5], ramp)


# ================================================================ 알락해오라기
BUFF = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IV[3]]
UMBER = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
SHIN = [BRASS[0], BRASS[1], BRASS[2]]
BILL_Y = [BRASS[1], BRASS[2], BRASS[3]]
BIT_C = {"k": INK, "w": WHITE, "y": BRASS[2], "p": RED[3], "b": BLUE[4], "l": PAPER[3], "d": DIRT[1]}
# 눈 하나씩. 부리가 하늘을 보니 부리 양옆의 두 눈이 턱밑에서 옆을 살핀다
# 눈테를 먹색으로 두르면 색안경으로 보여 밤색으로 두른다
BIT = [".dddd.", "dwwwwd", "dkkwwd", "dkkwwd", ".dddd."]
BIT_ROLL = [".dddd.", "dwwwwd", "dwwkkd", "dwwkkd", ".dddd."]
BIT_SHUT = [".llll.", "llkkll", "lkkkkl", "kkllkk", ".llll."]
BIT_STAB = ["...kkk", ".kkkd.", "kkkwwd", "dkkwwd", ".dddd."]
BIT_OUCH = ["k.k", ".k.", "k.k"]


def reed(a: Big, foot: Pt, mid: Pt, top: Pt, lean: Pt, leaf: int = 1) -> None:
    """이삭이 달린 갈대 한 줄기. lean은 이삭이 처지는 방향"""
    part(a, [foot, mid, top], [0.85, 0.85, 0.75], REED)
    q = mix(foot, mid, 0.55)
    blade(a, q, (q[0] + leaf * 3.5, q[1] - 5), (q[0] + leaf * 6, q[1] - 7), 1.2)
    plume(a, top, [(top[0] + lean[0] * 0.4, top[1] + lean[1] * 0.75), (top[0] + lean[0], top[1] + lean[1])], 1.9)


def bit_leg(a: Big, hip: Pt, foot: Pt, far: bool = False) -> None:
    c = SHIN[:2] if far else SHIN
    x, y = foot
    part(a, [(x + 2, y), (x - 4, y)], [0.7, 0.8], c)
    part(a, [hip, foot], [1.1, 0.9], c)


def bit_streaks(a: Big, m: np.ndarray, lines: Sequence[Sequence[Pt]]) -> None:
    """세로줄. 갈대 틈에 서면 몸이 사라지게 해 주는 무늬"""
    for ln in lines:
        a.line([tuple(p) for p in spline(ln, 8)], DIRT[1], m)


def bit_wing(a: Big, sh: Pt, el: Pt, tip: Pt, far: bool = False) -> None:
    """갈대 줄기를 감아쥔 날개. 끝깃 셋이 손가락 노릇을 한다"""
    c = UMBER[:3] if far else UMBER
    d = 1 if tip[0] > el[0] else -1
    for k in (-1.6, 0.4, 2.2):
        part(a, [el, (tip[0], tip[1] + k), (tip[0] + d * 1.6, tip[1] + k - 0.8)], [1.4, 1.1, 0.7], c)
    m = part(a, [sh, el], [2.8, 2.6], c)
    a.line([mix(sh, el, 0.3), (el[0], el[1] + 1)], DIRT[4], m)


def bit_head(a: Big, x: float, y: float, deg: float, rows: Sequence[str], ln: float = 10, tuft: Pt = (5, -7)) -> None:
    """deg는 부리가 향하는 쪽"""
    crest = (x - math.cos(math.radians(deg)) * 2 + 2, y - 2)
    t = (crest[0] + tuft[0], crest[1] + tuft[1])
    part(a, [crest, mix(crest, t, 0.4)], [0.8, 0.7], REED)
    plume(a, mix(crest, t, 0.35), [mix(crest, t, 0.75), t], 1.7)
    m = blob(a, x, y, 6.6, 5.4, BUFF[1:], bias=0.05)
    level = deg > 150
    a.ell(x + (2 if level else 0), y - 4, 6.4, 3, [HAIR[1], HAIR[2]], clip=m)
    ux, uy = math.sin(math.radians(deg)), math.cos(math.radians(deg))
    out = 5.6 if rows is BIT_SHUT else 4.6
    for d in (-1, 1) if rows is not BIT_OUCH else ():
        ex, ey = (x + 1 + d * 3.2, y - 1) if level else (x + d * out * ux + 0.5, y + 1 + d * out * uy)
        face(a, ex, ey, rows, BIT_C)
    # 부리는 두 눈 사이의 얼굴에서 바로 돋는다. 정수리에 얹으면 고깔모자로 보인다
    b = (x - 3, y + 2) if level else polar((x, y), deg, -2.6)
    ln += 1 if level else 6
    m = part(a, [b, polar(b, deg, ln * 0.45), polar(b, deg, ln)], [2.1, 1.6, 0.5], BILL_Y)
    a.line([polar(b, deg, 1), polar(b, deg, ln - 2)], BRASS[0], m)
    if rows is BIT_OUCH:
        # 질끈 감은 눈은 부리에 가리면 읽히지 않는다
        for d in (-1, 1):
            blob(a, x + d * 5.4, y + 1.4, 3, 2.8, BUFF[2:])
            face(a, x + d * 5.4, y + 1.4, rows, BIT_C)


def bittern(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        s = f * 4
        reed(a, (40, 44), (40.4, 28), (39 + f * 2, 14 + f), (3 + f, -9 + f * 3))
        bit_leg(a, (27, 37), (28, 44), True)
        bit_leg(a, (22, 37), (21, 44))
        part(a, [(29, 34), (34, 40)], [2.8, 1.5], UMBER)
        # 목이 몸통만큼 굵으면 올빼미로 보인다. 어깨 위로는 가늘고 길게 뺀다
        m = part(a, [(25, 35.6), (25.2, 32), (24.6 + f * 0.6, 26), (24 + s * 0.4, 20), (23 + s * 0.6, 13)], [5.4, 5.8, 3.2, 2.8, 2.8], BUFF)
        bit_streaks(a, m, (
            [(23.4 + f, 19), (22, 29), (22, 37)], [(26 + f, 19), (25, 28), (25, 40)], [(28, 29), (28.4, 37)],
        ))
        bit_head(a, 23 + s * 0.7, 12.4 + f, 98 - f * 20, BIT_ROLL if f else BIT, 8,(6 + f * 2, -6 + f * 3))
        reed(a, (8, 44), (8, 28), (8.6 + s, 14), (-4 + s * 1.6, -9), -1)
        bit_wing(a, (30, 30), (35, 31.6), (40, 27))
        bit_wing(a, (19.6, 30), (14, 31.6), (8, 27))
    elif f == 2:
        # 바람에 눕는 갈대 흉내. 온몸이 활처럼 휘고 눈까지 감았다
        reed(a, (36, 44), (37.6, 34), (43, 22), (2.6, 6))
        bit_leg(a, (22, 38), (24, 44), True)
        bit_leg(a, (17, 38), (16, 44))
        part(a, [(23, 35), (29, 40)], [3, 1.6], UMBER)
        m = part(a, [(19, 36), (18.4, 31.6), (18.6, 26), (22, 20), (28, 15)], [5.6, 6, 3.8, 3, 3], BUFF)
        bit_streaks(a, m, ([(24, 17), (17.4, 25), (15.4, 32), (16, 38)], [(26, 19), (20, 26), (18.6, 32), (19, 40)], [(21.6, 30), (22, 37)]))
        bit_head(a, 29, 15, 66, BIT_SHUT, 10, (9, 2))
        reed(a, (5, 44), (4.6, 30), (10, 16), (8, -5), 1)
        bit_wing(a, (25, 27), (32, 31), (37, 30))
        bit_wing(a, (14, 28), (10, 32), (5, 29))
    elif f == 3:
        # 접었던 목이 용수철처럼 튀어 나간다
        reed(a, (32, 32), (38, 22), (42, 12), (2.6, -7))
        bit_leg(a, (36, 37), (41, 44), True)
        bit_leg(a, (32, 38), (25, 44))
        part(a, [(38, 33), (45, 38)], [3, 1.4], UMBER)
        neck = [(33, 29), (35, 21), (30, 15), (25, 19), (25, 26), (20, 29), (16, 24), (14, 21)]
        body = part(a, [(38, 33), (34, 33), (31, 31)], [5, 6.4, 5], BUFF)
        bit_streaks(a, body, ([(28, 30), (33, 33), (40, 34)], [(29, 34), (33, 36), (39, 37)]))
        m = part(a, neck, [4.2, 3.4, 3, 2.9, 2.9, 2.9, 3, 3.6], BUFF)
        for d in (-1.2, 1.2):
            bit_streaks(a, m, ([(x + d, y + d * 0.6) for x, y in neck],))
        bit_wing(a, (36, 30), (35, 33), (32, 31))
        bit_head(a, 14, 19, 184, BIT_STAB, 9, (8, -5))
    else:
        # 갈대는 부러지고 목이 주름상자처럼 접혔다
        part(a, [(40, 44), (40, 30)], [0.85, 0.85], REED)
        part(a, [(40, 30), (45, 36)], [0.85, 0.75], REED)
        plume(a, (43, 34), [(45, 38), (44, 42)], 1.8)
        bit_leg(a, (28, 38), (32, 44), True)
        bit_leg(a, (22, 38), (17, 44))
        part(a, [(29, 35), (35, 41)], [3, 1.6], UMBER)
        m = part(a, [(25, 36), (25, 31)], [6.4, 6.4], BUFF)
        bit_streaks(a, m, ([(21, 28), (21, 38)], [(25, 28), (25, 40)], [(29, 28), (29, 38)]))
        for y, d in ((26, 1.4), (23, -1.4), (20, 1.4)):
            part(a, [(22 + d, y), (28 + d, y)], [1.8, 1.8], BUFF[1:])
        bit_head(a, 24, 14, 104, BIT_OUCH, 7, (8, -1))
        bit_wing(a, (20, 31), (13, 28), (8, 23))
        bit_wing(a, (30, 31), (36, 27), (40, 24))
        part(a, [(7, 28), (9, 17)], [0.85, 0.85], REED)
        part(a, [(9, 17), (4, 21)], [0.85, 0.75], REED)
        plume(a, (6, 19.6), [(3.4, 23), (3.6, 28)], 1.8)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(14, 8), (20, 6), (25, 8)], [(3, 11), (8, 9)]])
    elif f == 3:
        streak(a, [[(3, 13), (8, 11)], [(2, 28), (9, 30)], [(8, 34), (15, 35)]])
    elif f == 4:
        for x, y in ((12, 8), (36, 6), (17, 4)):
            star4(a, x, y)
    return a


# ================================================================ 소금쟁이
SLATE = P["purple"]
WIRE = [SLATE[1], SLATE[2], SLATE[3]]
WIRE_FAR = [SLATE[0], SLATE[1], SLATE[2]]
TUTU = [ROSE[1], ROSE[2], P["glow"][0], WHITE]
SKATE_C = {"k": INK, "w": WHITE, "p": ROSE[2], "m": RED[0], "t": ROSE[1], "l": SLATE[4], "b": SLATE[0]}
SKATE = [
    "k....k....k",
    ".kkkk.kkkk.",
    ".wwww.wwww.",
    ".kkww.kkww.",
    ".kkww.kkww.",
    ".kkww.kkww.",
    "p.........p",
    "...kkkk....",
]
SKATE_SHUT = [
    "...........",
    "...........",
    "...........",
    "k...k.k...k",
    ".kkk...kkk.",
    "...........",
    "p...kk....p",
    "...........",
]
SKATE_KICK = [
    "kk......kk.",
    ".kkkk.kkk..",
    ".wwkk.kkww.",
    ".kkww.kkww.",
    ".kkww.kkww.",
    "...........",
    "p.kkkkkk..p",
    "..kwwwwk...",
    "...kkkk....",
]
SKATE_OUCH = [
    "kkll..llkk",
    "llkk..kkll",
    "kkll..llkk",
    "..........",
    "p.kkkkk..p",
    ".kmmmmmk..",
    ".kmtttmk..",
    "..kkkkk...",
]


def ripple(a: Big, x: float, w: float, h: float = 1.9, y: float = 43.2) -> None:
    """발끝이 누른 동그란 물결"""
    m = blob(a, x, y, w, h, [WATER[2], WATER[3]])
    a.line([(x - w * 0.7, y - h * 0.3), (x - w * 0.2, y - h * 0.8)], WHITE, m)
    a.line([(x - w * 0.4, y + h * 0.6), (x + w * 0.5, y + h * 0.6)], WATER[4], m)


def shank(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """실처럼 긴 다리. 무릎에 마디가 하나 있다"""
    c = WIRE_FAR if far else WIRE
    for p, q in zip(pts, pts[1:]):
        part(a, [p, q], [0.95, 0.8], c)
    for p in pts[1:-1]:
        blob(a, *p, 1.3, 1.3, c)


def tutu(a: Big, x: float, y: float, w: float, h: float, rot: float = 0, flare: float = 0) -> None:
    """허리에 두른 짧은 치마. 밑단이 물결친다"""
    a.pose(rot, (x, y))
    n = 5
    hem = [(x + w - 2 * w * i / (n * 2), y + h - flare * abs(i / n - 1) * 3 + (1.2 if i % 2 else -0.6)) for i in range(n * 2 + 1)]
    m = slab(a, [(x - 3, y - 1.4), (x + 3, y - 1.4), *hem], TUTU, 3, bias=0.12)
    for i in range(1, n * 2, 2):
        hx, hy = hem[i]
        a.line([(x + (hx - x) * 0.45, y + (hy - y) * 0.4), (hx, hy)], ROSE[0], m)
    a.limb([(x - 3, y - 1), (x + 3, y - 1)], [1, 1], [IV[2], WHITE])
    a.pose()


def skate_head(a: Big, x: float, y: float, rows: Sequence[str], sway: float = 0) -> None:
    for d in (-1, 1):
        part(a, [(x + d * 2, y - 5), (x + d * 4 + sway, y - 9), (x + d * 8 + sway * 1.6, y - 9.6)], [0.7, 0.7, 0.6], WIRE)
    blob(a, x, y, 7, 6.2, SLATE[1:], bias=0.1)
    # 올림머리를 묶은 리본
    for d in (-1, 1):
        part(a, [(x + 3, y - 6), (x + 3 + d * 3, y - 8), (x + 3 + d * 3.2, y - 5.4), (x + 3, y - 6)], [0.7, 1, 0.9, 0.7], RED[2:])
    face(a, x - 0.8, y + 0.8, rows, SKATE_C)


def strider(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        up = f * 5
        ripple(a, 7 - b, 5 + b)
        ripple(a, 23, 4.4 + b)
        ripple(a, 37 + b, 5 + b)
        # 한 다리를 뒤로 높이 들어 멋을 부린다
        shank(a, [(28, 28 + b), (36, 22 + b + up * 0.4), (45, 13 + up)], True)
        shank(a, [(27, 30 + b), (34, 27 + b), (37, 42)], True)
        shank(a, [(25, 31 + b), (28, 36), (23, 42)])
        part(a, [(21, 25 + b), (25, 28 + b), (30, 29 + b)], [3, 3.4, 2.2], SLATE)
        tutu(a, 26, 28.6 + b, 7, 4.4, -14, b)
        shank(a, [(22, 29 + b), (13, 26 + b), (7, 42)])
        # 뒤로 든 다리와 나란하면 한 가닥으로 뭉쳐 보여 팔은 위로 치켜든다
        part(a, [(23, 26 + b), (29, 25 + b), (32, 20), (31 + b, 13 + b)], [1, 0.9, 0.9, 0.8], WIRE)
        part(a, [(19, 27 + b), (14, 28 + b), (10, 24 + b * 2)], [1, 0.9, 0.8], WIRE)
        skate_head(a, 18, 18 + b, SKATE_SHUT if b else SKATE, b * 2)
    elif f == 2:
        # 네 다리를 한데 꼬고 제자리에서 돈다
        ripple(a, 24, 13, 2.6, 42.4)
        ripple(a, 24, 6, 1.4, 42)
        shank(a, [(25, 31), (29, 36), (24.6, 42)], True)
        shank(a, [(23, 31), (19, 37), (23.4, 42)], True)
        shank(a, [(26, 31), (31, 34), (25, 38)])
        shank(a, [(22, 31), (27, 37), (23, 42)])
        part(a, [(24, 23), (24, 31)], [3.2, 3], SLATE)
        tutu(a, 24, 28, 12, 2.6, 0, 0.6)
        for d in (-1, 1):
            part(a, [(24 + d * 2, 24), (24 + d * 9, 17), (24 + d * 4, 6), (24, 4)], [1, 0.9, 0.9, 0.8], WIRE)
        skate_head(a, 24, 17, SKATE_SHUT)
    elif f == 3:
        # 미끄러져 들어가 발끝으로 찬다
        ripple(a, 30, 8, 2)
        shank(a, [(31, 30), (39, 30), (45, 38)], True)
        shank(a, [(32, 28), (39, 22), (46, 20)], True)
        shank(a, [(28, 31), (33, 36), (29, 42)])
        part(a, [(31, 23), (29, 27), (26, 30)], [3, 3.4, 2.6], SLATE)
        shank(a, [(25, 30), (14, 28), (2.6, 24)])
        tutu(a, 27, 29, 7, 4.4, 34, 0.6)
        part(a, [(33, 24), (38, 20), (42, 14)], [1, 0.9, 0.8], WIRE)
        part(a, [(27, 24), (22, 25), (18, 21)], [1, 0.9, 0.8], WIRE)
        skate_head(a, 30, 16, SKATE_KICK, 3)
    else:
        # 다리가 저마다 달아나 일자로 주저앉았다
        ripple(a, 24, 15, 3, 42)
        shank(a, [(27, 36), (36, 33), (45, 41)], True)
        shank(a, [(27, 34), (35, 26), (43, 27)], True)
        shank(a, [(21, 36), (12, 33), (3, 41)])
        shank(a, [(21, 34), (13, 26), (5, 27)])
        part(a, [(24, 29), (24, 37)], [3.2, 3.2], SLATE)
        tutu(a, 24, 35, 10, 4, 0, 1)
        part(a, [(21, 30), (15, 23), (13, 17)], [1, 0.9, 0.8], WIRE)
        part(a, [(27, 30), (33, 23), (35, 17)], [1, 0.9, 0.8], WIRE)
        skate_head(a, 24, 23, SKATE_OUCH, 0)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(8, 26), (6, 30), (9, 34)], [(40, 26), (42, 30), (39, 34)], [(10, 38), (16, 40)], [(38, 38), (32, 40)]])
    elif f == 3:
        streak(a, [[(8, 34), (18, 35)], [(6, 39), (16, 40)], [(3, 18), (6, 16)], [(2, 30), (5, 32)]])
    elif f == 4:
        for x, y in ((7, 18), (39, 17), (17, 6)):
            drop(a, x, y)
    return a


# ================================================================ 물거미
SUIT = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
SUIT_FAR = [NIGHT[0], NIGHT[1], NIGHT[2]]
# 주홍으로 밝히면 호박이나 감으로 보인다
TAN = [LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
GOURD = [DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
DIVER_C = {"k": INK, "w": WHITE, "p": ROSE[1], "m": RED[0], "t": ROSE[2], "l": P["fox"][2], "d": LACQ[0]}
# 큰 눈 둘 위에 작은 눈 넷이 활처럼 늘어서고, 입에 엄니가 달려야 사람이 아니라 거미로 보인다
DIVER = [
    "...kk..kk...",
    "kk.kw..kw.kk",
    "kw........kw",
    ".wwww..wwww.",
    ".kkww..kkww.",
    ".kkww..kkww.",
    ".wwww..wwww.",
    "pp.ddkkdd.pp",
    "...dwddwd...",
    "....w..w....",
]
DIVER_BLINK = [
    "...kk..kk...",
    "kk.kw..kw.kk",
    "kw........kw",
    "..ll....ll..",
    ".llll..llll.",
    "kllllkkllllk",
    ".kkkk..kkkk.",
    "pp.ddkkdd.pp",
    "...dwddwd...",
    "....w..w....",
]
DIVER_PUFF = [
    "....kk..kk....",
    ".kk.kw..kw.kk.",
    ".kw........kw.",
    "..............",
    ".kk.......kk..",
    "...kk...kk....",
    ".kk.......kk..",
    "..............",
    ".ppp..kk..ppp.",
    "ppppkkmmkkpppp",
    "ppppp.kk.ppppp",
    ".ppp.w..w.ppp.",
]
DIVER_YANK = [
    "...kk..kk...",
    "kk.kw..kw.kk",
    "kwk......kkw",
    ".wwkk..kkww.",
    ".wkkw..wkkw.",
    ".wkkw..wkkw.",
    "p.wwkkkkww.p",
    "..kwmmmmwk..",
    "...kmttmk...",
    "....kkkk....",
]
DIVER_OUCH = [
    "...kk..kk...",
    "kk.kw..kw.kk",
    "kw........kw",
    ".wwww..wwww.",
    ".wwww..wwww.",
    ".wkww..wwkw.",
    ".wwww..wwww.",
    "............",
    "p..kkkkkk..p",
    "...kwmmwk...",
    "...kmttmk...",
    "....kkkk....",
]


def helmet(a: Big, x: float, y: float, r: float, rows: Sequence[str], fr: float = 8.6, dx: float = -0.5) -> None:
    """머리에 쓴 공기 방울. 반투명 대신 밝은 테와 물빛 띠, 흰 반짝임으로 비치는 것을 나타낸다"""
    m = blob(a, x, y, r, r, [WATER[4]])
    d = np.hypot(a.xx - x, a.yy - y)
    paint(a, m & (d > r - 1.3), FF[3])
    paint(a, m & (d > r - 1.3) & (a.xx + a.yy > x + y + r * 0.7), WATER[3])
    a.ell(x + dx, y + 1.4, fr, fr * 0.92, TAN, sep=WATER[2], full=True, bias=0.12)
    face(a, x + dx - 0.3, y + 2, rows, DIVER_C)
    # 유리 같은 반짝임
    a.line([(x - r * 0.72, y - r * 0.2), (x - r * 0.55, y - r * 0.56), (x - r * 0.24, y - r * 0.78)], WHITE, m)
    a.px([(x + r * 0.66, y + r * 0.52)], WHITE)


def crook(a: Big, hand: Pt, deg: float, ln: float, back: float = 6, side: int = 1) -> None:
    """긴 자루 갈고리. deg는 쇠가 달린 쪽"""
    t = polar(hand, deg, ln)
    part(a, [polar(hand, deg + 180, back), t], [1, 1], [LACQ[2], LACQ[4]])
    q = polar(t, deg, 4)
    e = polar(q, deg + side * 100, 5)
    part(a, [polar(t, deg + 180, 1), polar(t, deg, 2.4), polar(q, deg + side * 55, 3), e, polar(e, deg + side * 175, 3)], [1.2, 1.2, 1.1, 1, 0.6], STEEL[2:])


def dive_leg(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    part(a, pts, [1.7, 1.5, 1.1], SUIT_FAR if far else SUIT)
    x, y = pts[-1]
    part(a, [(x + 1.4, y), (x - 2, y)], [1, 1], [TEAL[1], TEAL[2]] if far else [TEAL[1], TEAL[2], TEAL[3]])


def float_net(a: Big, x: float, y: float, rot: float = 0) -> None:
    """등에 멘 뒤웅박과 거기 매단 그물 자루"""
    a.pose(rot, (x, y))
    m = blob(a, x + 1, y + 11, 5.4, 6, [DIRT[1], DIRT[2]])
    paint(a, m & ((a.xx + a.yy).astype(int) % 4 == 0), PAPER[3])
    paint(a, m & ((a.xx - a.yy).astype(int) % 4 == 0), PAPER[2])
    part(a, [(x - 4, y + 5.4), (x + 5.6, y + 5.4)], [1, 1], [PAPER[1], PAPER[3]])
    blob(a, x + 0.8, y - 5, 3, 3, GOURD, bias=0.1)
    part(a, [(x + 1, y - 8), (x + 2.6, y - 9.6)], [0.8, 0.7], [HAIR[1], HAIR[2]])
    # 박을 새끼줄로 얽어맸다. 줄이 없으면 과일로 보인다
    g = blob(a, x, y, 5.4, 5, GOURD, bias=0.1)
    a.line([(x - 6, y - 1), (x, y + 1.6), (x + 6, y - 1)], DIRT[1], g)
    a.line([(x - 1, y - 5), (x - 3, y), (x - 2, y + 5)], DIRT[1], g)
    a.line([(x + 1, y - 5), (x + 3, y), (x + 2, y + 5)], DIRT[1], g)
    a.pose()


def diver_body(a: Big, x: float, y: float) -> None:
    """검은 물옷을 입은 배와 가슴. 허리에 납덩이 띠를 둘렀다"""
    m = blob(a, x + 6, y + 1, 7.4, 7, SUIT, rot=20, bias=0.08)
    a.line([(x + 6, y - 4), (x + 10, y + 1), (x + 9, y + 6)], NIGHT[3], m)
    blob(a, x, y, 5.4, 5.8, SUIT, bias=0.1)
    part(a, [(x - 4.6, y + 3), (x, y + 4.2), (x + 5, y + 3)], [0.9, 1, 0.9], [IV[1], IV[3]])
    a.px([(x - 2.4, y + 3.6), (x + 0.6, y + 4.2), (x + 3.4, y + 3.8)], RED[2])


def fishspider(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        float_net(a, 39, 24 + b * 2, b * 5)
        dive_leg(a, [(31, 35 + b), (37, 37 + b), (40, 44)], True)
        dive_leg(a, [(23, 36 + b), (20, 39), (19, 44)], True)
        diver_body(a, 23, 33 + b)
        dive_leg(a, [(29, 37 + b), (32, 39), (31, 44)])
        dive_leg(a, [(20, 36 + b), (14, 38), (12, 44)])
        crook(a, (8, 34 + b), 96 + b * 5, 13, 7, 1)
        part(a, [(19, 31 + b), (13, 35 + b), (8, 34 + b)], [1.8, 1.7, 1.6], SUIT)
        helmet(a, 23, 17 + b, 11.6 + b * 0.4, DIVER_BLINK if b else DIVER)
    elif f == 2:
        # 볼이 터지도록 숨을 담고 갈고리를 뒤로 뺀다
        crook(a, (41, 26), 70, 9, 9, 1)
        dive_leg(a, [(30, 38), (37, 39), (40, 44)], True)
        dive_leg(a, [(22, 38), (19, 41), (20, 44)], True)
        diver_body(a, 23, 36)
        dive_leg(a, [(29, 39), (33, 41), (31, 44)])
        dive_leg(a, [(20, 39), (13, 40), (11, 44)])
        part(a, [(27, 34), (35, 33), (41, 27)], [1.8, 1.7, 1.6], SUIT)
        part(a, [(19, 35), (12, 35), (8, 31)], [1.8, 1.7, 1.6], SUIT)
        helmet(a, 23, 18, 13.6, DIVER_PUFF, 11.2)
    elif f == 3:
        # 갈고리로 걸어 제 쪽으로 홱 당긴다
        float_net(a, 41, 18, 24)
        dive_leg(a, [(37, 34), (42, 37), (45, 43)], True)
        dive_leg(a, [(30, 36), (28, 40), (24, 44)], True)
        diver_body(a, 30, 31)
        dive_leg(a, [(36, 36), (38, 40), (36, 44)])
        dive_leg(a, [(28, 35), (20, 38), (16, 44)])
        # 자루가 손 앞으로 넉넉히 나와야 쇠고리가 손에서 돋은 것으로 보이지 않는다
        part(a, [(33, 32), (31, 37), (27, 34.6)], [1.7, 1.6, 1.5], SUIT)
        crook(a, (21, 32), 177, 11, 11, 1)
        helmet(a, 27, 17, 11.6, DIVER_YANK)
        part(a, [(28, 30), (26, 35), (20.6, 32.4)], [1.8, 1.7, 1.6], SUIT)
    else:
        # 방울이 터져 맨얼굴이 흠뻑 젖었다
        dive_leg(a, [(31, 37), (39, 37), (43, 43)], True)
        dive_leg(a, [(23, 38), (20, 41), (21, 44)], True)
        crook(a, (40, 26), 84, 6, 9, -1)
        diver_body(a, 24, 35)
        dive_leg(a, [(29, 39), (33, 42), (31, 44)])
        dive_leg(a, [(21, 38), (13, 38), (8, 42)])
        part(a, [(20, 33), (13, 31), (10, 25)], [1.8, 1.7, 1.6], SUIT)
        part(a, [(28, 33), (36, 31), (39, 25)], [1.8, 1.7, 1.6], SUIT)
        fuzz(a, 24, 21, 9.4, 8.8, 13, 0.1, TAN, 0, 0.12)
        face(a, 23.6, 22.6, DIVER_OUCH, DIVER_C)
        # 깨진 방울 조각이 사방에 남았다
        for t in (20, 62, 118, 160):
            part(a, [(24 + math.cos(math.radians(t + k)) * 14.4, 21 - math.sin(math.radians(t + k)) * 14.4) for k in (-11, 0, 11)], [0.7, 1.4, 0.7], [WATER[4], FF[3]])
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(5, 10), (8, 12)], [(4, 17), (7, 17)], [(38, 5), (40, 3)]])
    elif f == 3:
        streak(a, [[(4, 22), (12, 21)], [(3, 40), (11, 40)], [(8, 17), (13, 16)]])
    elif f == 4:
        for x, y in ((22, 2), (7, 5), (38, 5), (2, 16)):
            drop(a, x, y)
    return a


# ================================================================ 뻐꾸기
SMOKE = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
SMOKE_FAR = [STEEL[0], STEEL[0], STEEL[1], STEEL[2]]
VEST = [IV[1], IV[2], IV[3], WHITE]
SKY = [BLUE[3], BLUE[4], BLUE[4]]
TRUNK = [LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
FEET = [BRASS[1], BRASS[2], BRASS[3]]
CUC_C = {"k": INK, "w": WHITE, "g": NIGHT[1], "s": NIGHT[4], "y": BRASS[3], "p": RED[3], "m": RED[0], "l": STEEL[4]}
SHADES = [
    "kkkkkkkkkkkk",
    "kgsgkkgsgggk",
    "kggsgkggsggk",
    ".kggk.kggggk",
    "..kk...kkkk.",
]
# 안경을 부리 끝으로 내리고 뒤를 살핀다
SNEAK = [
    ".kkkk.kkkkk.",
    "kwwwwkwwwwwk",
    "kwwkkkwwwkkk",
    "kkkkkkkkkkkk",
    "kgsgkkgsgggk",
    "kggsgkggsggk",
    ".kkkk..kkkk.",
]
SHADES_OUCH = [
    "k.k...kkkk..",
    ".k...kwwwwk.",
    "k.k..kwkkwk.",
    ".....kwwwwk.",
    "......kkkk..",
]


def egg(a: Big, x: float, y: float, r: float, rot: float = 0, spots: Sequence[Pt] = ()) -> np.ndarray:
    """하늘빛 바탕에 밤색 점이 난 알. 위가 조금 뾰족하다"""
    a.pose(rot, (x, y))
    edge = []
    for t in np.linspace(0, math.tau, 20, endpoint=False):
        up = -math.sin(t)
        edge.append((x + math.cos(t) * r * (1 - 0.13 * up), y - up * r * (1.2 if up > 0 else 1.04)))
    m = slab(a, edge, SKY, r * 0.9, False, 0.05)
    # 자세가 돌아도 빛은 늘 왼쪽 위에서 온다
    paint(a, m & (np.hypot((a.xx - x + r * 0.42) / 0.8, a.yy - y + r * 0.5) < r * 0.36), STEEL[4])
    for k, (u, v) in enumerate(spots or ((-0.4, 0.3), (0.2, -0.5), (0.45, 0.25), (-0.3, -0.35), (0.05, 0.6))):
        cx, cy = a.ip(x + u * r, y + v * r)
        # 큰 알의 반짝이는 자리에 점이 겹치면 외눈으로 보인다
        if r > 8 and math.hypot((cx - x + r * 0.42) / 0.8, cy - y + r * 0.5) < r * 0.36 + 1:
            continue
        # 점의 크기가 고르면 물방울무늬 천으로 보인다
        dot = (((0, 0), (1, 0), (0, 1), (1, 1)), ((0, 0), (1, 0)), ((0, 0), (1, 0), (0, 1)))[k % 3] if r > 8 else ((0, 0), (0, 1))[: 1 + k % 2]
        for i, j in dot:
            if 0 <= cx + i < a.w and 0 <= cy + j < a.h and m[cy + j, cx + i]:
                a.cv.px(cx + i, cy + j, LACQ[2])
    a.pose()
    return m


def suitcase(a: Big, x: float, y: float, rot: float = 0, w: float = 7, h: float = 5) -> None:
    """바퀴 없는 여행 가방. 온갖 고장의 딱지가 붙었다"""
    a.pose(rot, (x, y))
    part(a, [(x - 2.6, y - h), (x - 2.4, y - h - 2.6), (x + 2.4, y - h - 2.6), (x + 2.6, y - h)], [0.8] * 4, [HAIR[1], HAIR[2]])
    m = slab(a, [(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)], TRUNK, 3, bias=0.1)
    a.line([(x - w, y - h * 0.2), (x + w, y - h * 0.2)], LACQ[0], m)
    for sx in (-1, 1):
        for sy in (-1, 1):
            a.px([(x + sx * w, y + sy * h), (x + sx * (w - 1), y + sy * h), (x + sx * w, y + sy * (h - 1))], BRASS[2])
    a.px([(x, y - h * 0.2), (x, y - h * 0.2 + 1)], BRASS[3])
    a.px([(x - 4, y + 1.6), (x - 3, y + 1.6), (x - 4, y + 2.6), (x - 3, y + 2.6)], TEAL[3])
    a.px([(x + 3, y + 1.6), (x + 4, y + 1.6), (x + 3, y + 2.6)], IV[3])
    a.pose()


def sunhat(a: Big, x: float, y: float, rot: float = 0) -> None:
    """챙 넓은 모자. (x, y)는 챙 가운데"""
    a.pose(rot, (x, y))
    blob(a, x, y, 12.4, 2.7, VEST, bias=0.1, rot=0)
    m = slab(a, [(x - 5.6, y + 0.6), (x - 5, y - 5), (x - 2, y - 6.6), (x + 1, y - 5.6), (x + 4, y - 6.4), (x + 6, y - 4), (x + 6, y + 0.6)], VEST, 4, True, 0.08)
    band = m & a.poly_mask([(x - 8, y - 1.8), (x + 8, y - 1.8), (x + 8, y), (x - 8, y)])
    paint(a, band, RED[2])
    a.pose()


def cuc_tail(a: Big, root: Pt, tip: Pt) -> None:
    """길고 흰 점이 박힌 꽁지"""
    for k in (3.4, -0.6):
        t = (tip[0], tip[1] + k)
        m = part(a, [root, mix(root, t, 0.6), t], [2, 2.2, 1.4], SMOKE_FAR if k > 0 else SMOKE)
        for u in (0.55, 0.78, 1):
            p = mix(root, t, u)
            a.line([p, (p[0] + 0.6, p[1] + 1)], WHITE, m)


def cuc_body(a: Big, x: float, y: float) -> None:
    m = blob(a, x + 1, y, 8.4, 9.6, SMOKE, rot=-8)
    v = a.ell(x - 1.6, y + 1.4, 6, 8, VEST, clip=m, rot=-8, bias=0.1)
    for k in (-2.4, 1, 4.4):
        a.line([(x - 8, y + k), (x - 2, y + k + 1.4), (x + 4, y + k + 0.4)], STEEL[1], v)


def cuc_wing(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """손처럼 쓰는 날개. 끝깃이 세 갈래"""
    c = SMOKE_FAR if far else SMOKE
    p, q = pts[-2], pts[-1]
    d = math.degrees(math.atan2(p[1] - q[1], q[0] - p[0]))
    for k in (-30, 0, 30):
        part(a, [q, polar(q, d + k, 3.4)], [1.3, 0.8], c)
    part(a, pts, [2.8, *([2.4] * (len(pts) - 2)), 1.8], c)


def cuc_leg(a: Big, hip: Pt, foot: Pt) -> None:
    x, y = foot
    part(a, [(x + 2.4, y), (x - 3, y)], [0.8, 0.9], FEET)
    part(a, [hip, foot], [1.1, 1], FEET)


def cuc_head(a: Big, x: float, y: float, rows: Sequence[str], gape: float = 0, dy: float = 0) -> None:
    blob(a, x, y, 7.4, 6.8, SMOKE[1:] + [STEEL[4]], bias=0.04)
    if gape:
        part(a, [(x - 5, y + 3), (x - 10, y + 3.4 + gape)], [1.6, 0.6], [HAIR[0], HAIR[1]])
        a.poly([(x - 6, y + 1), (x - 11, y + 2), (x - 9, y + 2.6 + gape), (x - 5, y + 3.4)], RED[1], sep=INK, full=True)
    m = part(a, [(x - 5, y + 1.8), (x - 9, y + 1.8), (x - 12.4, y + 3.8)], [2, 1.6, 0.6], [BRASS[1], BRASS[2], BRASS[3]])
    paint(a, m & (a.xx < x - 9.6), HAIR[1])
    # 능글맞은 입꼬리
    if not gape:
        a.line([(x - 9, y + 3.4), (x - 5, y + 4), (x - 2.6, y + 2.6)], INK)
    face(a, x - 1.6, y - 0.6 + dy, rows, CUC_C)


def cuckoo(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        cuc_tail(a, (30, 31 + b), (44, 20 + b * 6))
        cuc_leg(a, (27, 37), (28, 44))
        cuc_leg(a, (21, 37), (20, 44))
        cuc_body(a, 23, 29 + b)
        cuc_head(a, 21, 16 + b, SHADES)
        sunhat(a, 22, 10 + b, 6 - b * 3)
        egg(a, 11, 32 + b, 5.2, -8 - b * 6)
        cuc_wing(a, [(19, 28 + b), (17, 35 + b), (11, 36 + b)])
        suitcase(a, 37, 38 + b * 0.6, 0)
        cuc_wing(a, [(29, 25 + b), (34, 28 + b), (36.4, 31 + b)])
    elif f == 2:
        # 뒤를 살피며 알을 슬쩍 떠넘긴다
        cuc_tail(a, (33, 33), (45, 27))
        suitcase(a, 40, 40, 0, 5.6, 4)
        cuc_leg(a, (30, 38), (32, 44))
        cuc_leg(a, (24, 38), (22, 44))
        cuc_body(a, 27, 31)
        cuc_wing(a, [(23, 29), (17, 26), (11, 27)], True)
        cuc_head(a, 26, 18, SNEAK, 0, 0)
        sunhat(a, 27, 9.6, -4)
        egg(a, 7.4, 32, 5.6, 10)
        cuc_wing(a, [(25, 32), (19, 37), (12, 37)])
    elif f == 3:
        # 여행 가방을 휘둘러 후려친다
        cuc_tail(a, (36, 31), (45, 38))
        egg(a, 40, 24, 5, 14)
        cuc_leg(a, (35, 36), (40, 44))
        cuc_leg(a, (29, 37), (23, 44))
        cuc_body(a, 31, 29)
        cuc_wing(a, [(35, 28), (39, 32), (42, 27)])
        cuc_head(a, 26, 17, SHADES, 2.6)
        sunhat(a, 30, 9, 16)
        suitcase(a, 11, 34.6, -28, 7.4, 5.4)
        cuc_wing(a, [(28, 28), (22, 31), (15.6, 27.4)])
    else:
        # 떠넘기려던 알이 제 머리에 얹히고 가방이 터졌다
        cuc_tail(a, (32, 34), (44, 29))
        cuc_leg(a, (29, 38), (34, 43))
        cuc_leg(a, (22, 38), (16, 43))
        cuc_body(a, 25, 31)
        cuc_wing(a, [(20, 29), (13, 27), (9, 21)], True)
        cuc_wing(a, [(30, 29), (36, 26), (39, 20)])
        cuc_head(a, 24, 20, SHADES_OUCH, 3)
        egg(a, 25, 9, 5.4, 10)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(3, 22), (2, 20)], [(8, 22), (8, 19)], [(13, 21), (14, 19)]])
    elif f == 3:
        streak(a, [[(3, 22), (7, 16), (13, 12)], [(8, 23), (12, 18)]])
    elif f == 4:
        # 열린 가방에서 빨랫감이 쏟아지고 색안경 한 알이 튄다
        def luggage(c: Big) -> None:
            slab(c, [(33, 38), (45, 38), (46, 30), (34, 30)], [PAPER[1], PAPER[2]], 3)
            part(c, [(35, 38), (34, 33), (31, 35)], [1.5, 1.6, 1.3], [TEAL[1], TEAL[2], TEAL[3]])
            part(c, [(41, 38), (41, 33), (44, 34.6)], [1.5, 1.6, 1.4], [IV[1], IV[3], WHITE])
            m = slab(c, [(32, 38), (45, 38), (45, 44), (32, 44)], TRUNK, 3, bias=0.1)
            c.line([(32, 38), (45, 38)], LACQ[0], m)
            c.px([(32, 44), (33, 44), (32, 43), (45, 44), (44, 44), (45, 43)], BRASS[2])
            c.px([(36, 41), (37, 41), (36, 42), (37, 42)], TEAL[3])

        over(a, luggage)
        a.cv.grid(3, 28, [".kkkk.", "kgsggk", "kggsgk", ".kggk.", "..kk.."], CUC_C)
        for x, y in ((14, 6), (37, 8), (6, 14)):
            star4(a, x, y)
    return a


# ================================================================ 맡긴 알
STRAW = [DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
EGG_C = {"k": INK, "y": FIRE[3], "w": WHITE, "o": FIRE[2], "h": HAIR[0], "p": ROSE[2], "m": RED[0]}
EGG_SPOTS = ((-0.62, 0.06), (0.1, -0.86), (0.5, -0.5), (0.14, 0.12), (0.62, 0.5), (-0.62, 0.5), (0.02, -0.4), (0.66, 0))
# 금 사이의 어둠에서 노란 눈이 내다본다
GLARE = [
    "..k.....k....k..",
    "khkk.k.khk..khkk",
    "hhhhkhkhhhkkhhhh",
    "hyyyhhhhhhhyyyhh",
    "hykkyhhhhhykkyhh",
    "khyyyhhkhhhyyyhk",
    "k.khhkk.kkhhkk.k",
    "...kk.....kk....",
]
# 구를 때는 리본이 가운데를 가르니 눈 둘을 앞쪽에 바짝 모은다
GLARE_ROLL = [
    ".k...k...k.",
    "khk.khk.khk",
    "hhhkhhhkhhh",
    "hyyyhhhyyyh",
    "hykkyhhykkh",
    "hyyyhhhyyyh",
    ".khhkhkhhk.",
    "..kk...kk..",
]


def cushion(a: Big, x: float, y: float, w: float = 15, h: float = 3.6) -> None:
    """갈대를 엮은 방석"""
    m = blob(a, x, y, w, h, STRAW)
    for i in range(-int(w), int(w), 4):
        a.line([(x + i, y - h), (x + i + 3, y + h)], DIRT[2], m)
        a.line([(x + i + 1, y - h), (x + i + 4, y + h)], PAPER[3], m)
    for d in (-1, 1):
        # 끝을 치켜올리면 나룻배로 보인다
        blade(a, (x + d * (w - 2), y + 1), (x + d * (w + 1), y + 0.6), (x + d * (w + 3), y + 1.4), 0.9, [PAPER[0], PAPER[2]])


def ribbon(a: Big, m: np.ndarray, x: float, y: float, r: float, rot: float, sway: float = 0, note: bool = True) -> None:
    """알을 묶은 붉은 리본과 쪽지. 쪽지에는 글자 대신 물결줄과 새 발자국이 있다"""
    a.pose(rot, (x, y))
    a.limb([(x - r - 1, y + 2.6), (x, y + 5), (x + r + 1, y + 2.6)], [1.4] * 3, RED[1:], clip=m, sep=RED[0], full=True)
    kx, ky = x + 2, y + 4.4
    if note:
        part(a, [(kx, ky), (kx + 4, ky + 3), (kx + 7 + sway, ky + 4)], [0.7] * 3, RED[1:3])
        card = slab(a, [(kx + 5 + sway, ky + 2), (kx + 13 + sway, ky + 1), (kx + 14 + sway, ky + 8), (kx + 6 + sway, ky + 9)], [PAPER[2], PAPER[3], IV[3]], 3, bias=0.3)
        for k in (3.4, 5.6):
            a.line([(kx + 7 + sway, ky + k + 0.6), (kx + 9 + sway, ky + k), (kx + 11 + sway, ky + k + 0.4)], BLUE[2] if k < 4 else RED[2], card)
    for d in (-1, 1):
        part(a, [(kx, ky), (kx + d * 3.4, ky - 3), (kx + d * 4.6, ky + 0.6), (kx, ky)], [0.8, 1.3, 1.2, 0.8], RED[1:])
    blob(a, kx, ky, 1.4, 1.3, RED[2:])
    a.pose()


def shell_bit(a: Big, x: float, y: float, rot: float) -> None:
    """튀는 껍데기 조각"""
    def go(c: Big) -> None:
        c.pose(rot, (x, y))
        c.poly([(x - 2.4, y - 1.4), (x + 2.4, y - 1), (x - 0.6, y + 2.2)], BLUE[4])
        c.px([(x - 1, y - 1)], WHITE)
    over(a, go)


def cuckooegg(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1, 2):
        cushion(a, 24, 41)
        rot = (4, -7, 0)[f]
        x, y, r = (23.5, 23, 24)[f], 29.6 + (f == 1) * 0.4, 10.6 + (f == 2) * 0.4
        m = egg(a, x, y, r, rot, EGG_SPOTS)
        if f == 2:
            face(a, x - 0.5, y - 4, GLARE, EGG_C)
        ribbon(a, m, x, y, r, rot, (0, 2.4, 1)[f])
        # 방석이 알 밑동을 감싼다
        front = Big(FW, FH)
        cushion(front, 24, 42, 13, 2.6)
        a.cv.paste(front.cv, 0, 0)
    elif f == 3:
        # 껍데기째 데굴데굴 구른다
        cushion(a, 38, 42, 8, 2.4)
        m = egg(a, 18, 31, 11.6, -80, EGG_SPOTS)
        face(a, 13, 30, GLARE_ROLL, EGG_C, -0.2)
        ribbon(a, m, 18, 31, 11.6, -80, 0, False)
        part(a, [(25, 28), (30, 22), (35, 22)], [0.7] * 3, RED[1:3])
        slab(a, [(34, 18), (42, 16), (44, 23), (36, 25)], [PAPER[2], PAPER[3], IV[3]], 3, bias=0.3)
        a.line([(37, 20), (41, 19)], BLUE[2])
        a.line([(37.6, 22), (41, 21.4)], RED[2])
    else:
        cushion(a, 24, 41)
        x, y, r = 24.6, 29.6, 10.6
        m = egg(a, x, y, r, 9, EGG_SPOTS)
        # 정수리가 날아가 솜털 머리와 놀란 눈이 드러났다
        hole = a.shape([(14, 27), (17, 24.6), (19, 27), (22, 24), (25, 27), (28, 24), (31, 27), (35, 25), (36, 14), (13, 14)], False) & m
        paint(a, hole, None)
        back = Big(FW, FH)
        back.ell(x, 25, 9.4, 3, [NIGHT[1]])
        fuzz(back, x, 21, 8, 6.4, 12, 0.18, DOWN)
        a.under(back)
        for d in (-1, 1):
            cx, cy = a.ip(x - 0.5 + d * 3.4, 20)
            a.cv.grid(cx - 2, cy - 2, [".kkk.", "kyyyk", "kykyk", "kyyyk", ".kkk."], EGG_C)
        ribbon(a, m & ~hole, x, y, r, 9, 1)
        front = Big(FW, FH)
        cushion(front, 24, 42, 13, 2.6)
        a.cv.paste(front.cv, 0, 0)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(11, 20), (8, 18)], [(16, 14), (15, 11)], [(33, 14), (34, 11)], [(37, 20), (40, 18)]])
    elif f == 3:
        streak(a, [[(32, 30), (44, 30)], [(32, 34), (41, 34)]])
        a.cv.dots([(3, 41), (4, 41), (2, 37)], DIRT[5])
    elif f == 4:
        for x, y, r in ((10, 16, 20), (38, 14, 60), (24, 7, 10), (5, 27, 80), (43, 24, 30)):
            shell_bit(a, x, y, r)
    return a


# ================================================================ 뻐꾸기 새끼
DOWN = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
FLUFF = [STEEL[2], STEEL[3], STEEL[4], WHITE]
CHEEK = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
CHICK_C = {"k": INK, "y": FIRE[3], "w": WHITE, "p": ROSE[2], "b": BLUE[4], "l": STEEL[3]}
CHICK = [
    ".kkkk....kkkk.",
    "kyyyyk..kyyyyk",
    "kykkyk..kykkyk",
    "kykkyk..kykkyk",
    "kyyyyk..kyyyyk",
    ".kkkk....kkkk.",
]
CHICK_SHUT = [
    "..............",
    ".kkkk....kkkk.",
    "k....k..k....k",
    "..............",
    "..............",
]
CHICK_SLY = [
    "kkk......kkk",
    "..kkkkkkk...",
    "kyyyykyyyyk.",
    "kkkyykkkyyk.",
    ".kkkk.kkkk..",
    "............",
]
CHICK_CRY = [
    "..kk......kk..",
    "kk..........kk",
    "..............",
    "kkk........kkk",
    "..kkk....kkk..",
    "kkk........kkk",
]


def fuzz(a: Big, cx: float, cy: float, rx: float, ry: float, n: int, depth: float, ramp: Ramp, rot: float = 0, bias: float = 0) -> np.ndarray:
    """솜털이 부스스한 덩어리"""
    pts = []
    for i in range(n * 2):
        t = i / (n * 2) * math.tau + math.radians(rot)
        k = 1 + depth if i % 2 else 1
        pts.append((cx + math.cos(t) * rx * k, cy + math.sin(t) * ry * k))
    return slab(a, pts, ramp, min(rx, ry), False, bias)


def nest_hat(a: Big, x: float, y: float, rot: float = 0) -> None:
    """모자처럼 뒤집어쓴 작은 둥지"""
    a.pose(rot, (x, y))
    for p, q in (((-6, -2), (-11, -6)), ((3, -5), (6, -9)), ((8, 0), (13, -3)), ((-2, -5), (-4, -9)), ((-9, 1), (-13, 2))):
        part(a, [(x + p[0], y + p[1]), (x + q[0], y + q[1])], [0.9, 0.6], [DIRT[2], DIRT[4]])
    m = slab(a, [(x - 10, y + 2), (x - 8, y - 3), (x - 3, y - 5.6), (x + 4, y - 5.4), (x + 8, y - 3), (x + 10, y + 2), (x + 5, y + 3.4), (x - 5, y + 3.4)], [DIRT[0], DIRT[1], DIRT[2], DIRT[3]], 5, True)
    for p, q, c in (((-8, 0), (0, -4), DIRT[4]), ((-6, 2), (6, -3), DIRT[4]), ((-2, 3), (8, -1), DIRT[4]), ((-7, -2), (3, 2), DIRT[0]), ((0, -5), (9, 1), DIRT[0])):
        a.line([(x + p[0], y + p[1]), (x + q[0], y + q[1])], c, m)
    part(a, [(x + 7, y - 2), (x + 11, y - 6)], [1.3, 0.6], REED)
    a.pose()


def maw(a: Big, x: float, y: float, w: float, h: float, rot: float = 0) -> None:
    """몸의 절반인 입. 노란 부리 테 안이 온통 주홍빛"""
    a.pose(rot, (x, y))
    lip = a.shape([(x - w, y - h * 0.1), (x - w * 0.6, y - h * 0.9), (x, y - h), (x + w * 0.7, y - h * 0.8), (x + w, y), (x + w * 0.6, y + h * 0.86), (x, y + h), (x - w * 0.66, y + h * 0.8)])
    a.puff(lip, [FIRE[2], FIRE[3], BRASS[3], FIRE[4]], 3, sep=INK, full=True, bias=0.1)
    k = 1.9
    hole = a.shape([(x - w + k, y - h * 0.05), (x - w * 0.55, y - h * 0.9 + k), (x, y - h + k), (x + w * 0.6, y - h * 0.8 + k), (x + w - k, y), (x + w * 0.55, y + h * 0.86 - k), (x, y + h - k), (x - w * 0.6, y + h * 0.8 - k)])
    paint(a, hole, RED[1])
    a._sep(hole, RED[0], True)
    a.ell(x + 1, y - h * 0.25, w * 0.6, h * 0.45, [RED[0]], clip=hole)
    a.ell(x, y + h * 0.62, w * 0.6, h * 0.42, [RED[2], RED[3]], clip=hole, bias=0.2)
    a.line([(x, y + h * 0.4), (x, y + h * 0.8)], RED[1], hole)
    a.pose()


def stub(a: Big, pts: Sequence[Pt], r: float = 2.6) -> None:
    """덜 자란 날개"""
    part(a, pts, [r] * (len(pts) - 1) + [1.2], DOWN)


def chick_foot(a: Big, x: float, y: float = 43.6) -> None:
    for d in (-3, 0, 3):
        part(a, [(x, y - 1), (x + d - 1, y)], [1.1, 1], [P["fox"][1], P["fox"][2], P["fox"][3]])


def chick(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f * 1.6
        chick_foot(a, 18)
        chick_foot(a, 31)
        fuzz(a, 40, 34 + b, 4, 3.4, 5, 0.3, DOWN)
        fuzz(a, 25, 30 + b * 0.6, 15.4 + b * 0.4, 12.4, 15, 0.1, DOWN)
        fuzz(a, 24, 17 + b, 11.6, 9.4, 12, 0.12, DOWN, 8)
        m = a.ell(22, 38, 9.6, 6, FLUFF[:3], bias=0.1)
        for x, y in ((16, 38), (22, 40), (28, 38)):
            a.line([(x - 2, y), (x, y + 1), (x + 2, y)], STEEL[1], m)
        stub(a, [(37, 25 + b), (41, 29 + b), (42, 33 - b)])
        stub(a, [(11, 28 + b), (7, 31 + b), (5, 35 - b * 1.6)])
        maw(a, 20.4, 27 + b, 12.4 - f * 1.4, 7.6 - f * 2.4)
        face(a, 21, 16 + b, CHICK_SHUT if f else CHICK, CHICK_C)
        nest_hat(a, 25, 7.6 + b, 3 - f * 6)
    elif f == 2:
        # 돌아서서 엉덩이를 들이민다
        chick_foot(a, 24)
        chick_foot(a, 36)
        fuzz(a, 33, 22, 12, 11, 13, 0.12, DOWN)
        stub(a, [(41, 26), (45, 30), (44, 34)])
        m = fuzz(a, 21, 30, 15, 12, 16, 0.1, DOWN, 0, 0.04)
        del m
        rump(a, 14, 30, 9.6, 9)
        nest_hat(a, 34, 7.8, 8)
        face(a, 29, 18, CHICK_SLY, CHICK_C)
        part(a, [(27, 23.4), (24, 24), (22, 25.4)], [1.8, 1.6, 0.7], [FIRE[2], FIRE[3], BRASS[3]])
        a.line([(28, 24.6), (23, 25)], INK)
        stub(a, [(34, 29), (33, 34), (28.6, 35)])
    elif f == 3:
        # 엉덩이로 밀쳐 낸다
        chick_foot(a, 33)
        part(a, [(38, 36), (43, 40)], [2, 1.4], [P["fox"][1], P["fox"][2]])
        chick_foot(a, 43)
        fuzz(a, 34, 21, 11, 10, 12, 0.12, DOWN)
        stub(a, [(41, 24), (45, 20), (45, 14)])
        fuzz(a, 21, 29, 16.6, 12.6, 17, 0.1, DOWN, 0, 0.04)
        rump(a, 12, 29, 10, 10)
        nest_hat(a, 34.6, 7.6, 14)
        face(a, 30, 17.6, CHICK_SLY, CHICK_C)
        maw(a, 28.6, 24, 6, 3.4, -6)
        stub(a, [(35, 28), (32, 33), (36, 36)])
    else:
        # 주저앉아 발을 구르며 떼를 쓴다
        fuzz(a, 25, 32, 15.4, 11, 15, 0.1, DOWN)
        fuzz(a, 25, 19, 11.6, 9, 12, 0.12, DOWN, 8)
        nest_hat(a, 27, 8, 12)
        maw(a, 24, 29, 11.4, 7.8)
        face(a, 24.4, 17, CHICK_CRY, CHICK_C)
        stub(a, [(11, 30), (6, 28), (4, 23)])
        stub(a, [(38, 30), (43, 28), (44, 23)])
        # 눈물이 양옆으로 분수처럼 솟는다
        for d in (-1, 1):
            part(a, [(24.4 + d * 7, 18), (24.4 + d * 12, 13), (24.4 + d * 17, 14), (24.4 + d * 19.4, 19)], [1, 1.3, 1.3, 0.8], [BLUE[3], BLUE[4], WHITE])
        for x, d in ((14, -1), (35, 1)):
            part(a, [(x, 38), (x + d * 4, 40)], [2.6, 2.4], DOWN)
            for t in (-34, 0, 34):
                q = (x + d * 5, 40)
                part(a, [q, polar(q, 90 - d * 62 + t, 4)], [1.2, 1], [P["fox"][1], P["fox"][2], P["fox"][3]])
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(3, 18), (6, 16)], [(8, 14), (12, 13)], [(3, 41), (5, 43)]])
    elif f == 3:
        for ln in ([(2, 14), (5, 17)], [(9, 10), (10, 14)], [(2, 43), (5, 41)]):
            streak(a, [ln], BRASS[3])
        streak(a, [[(20, 12), (24, 13)], [(17, 8), (23, 9)]])
    elif f == 4:
        for x, y in ((3, 8), (42, 8)):
            drop(a, x, y)
    return a


def rump(a: Big, x: float, y: float, rx: float, ry: float) -> None:
    """솜털 엉덩이와 짧은 꽁지. 두 볼기를 따로 부풀려야 배가 아니라 엉덩이로 읽힌다"""
    fuzz(a, x + rx * 0.46, y + 0.6, rx * 0.6, ry * 0.86, 9, 0.1, CHEEK, 0, 0.1)
    fuzz(a, x - rx * 0.46, y + 0.6, rx * 0.6, ry * 0.86, 9, 0.1, CHEEK, 0, 0.16)
    # 꽁지가 두 볼기 사이에서 부채로 서야 바위나 알이 아니라 엉덩이가 된다
    r = (x, y - ry * 0.3)
    for d in (44, -44, 0):
        t = polar(r, 90 + d, ry * 0.95)
        m = part(a, [r, mix(r, t, 0.6), t], [1.3, 1.9, 0.9], DOWN[:3])
        a.line([mix(r, t, 0.85), t], WHITE, m)


MOBS: dict[str, Callable[[int], Big]] = {
    "bittern": bittern, "strider": strider, "fishspider": fishspider, "cuckoo": cuckoo, "cuckooegg": cuckooegg, "chick": chick,
}


# ================================================================ 학 선비
SILK = [IV[1], IV[2], IV[3], WHITE]
SILK_FAR = [IV[0], IV[1], IV[2], IV[3]]
# 황새 어른의 남빛 깃과 갈리게 먹빛에 가깝게 한다. 굴에서 묻히지 않을 만큼만 밝힌다
TRIM = [INK, NIGHT[0], NIGHT[1], STEEL[0]]
SHANK = [HAIR[0], STEEL[0], STEEL[0], STEEL[1]]
HORN = [DIRT[2], PAPER[0], PAPER[1], PAPER[2]]
CANE = [LEAF[2], LEAF[3], LEAF[4], PAPER[2]]
CRANE_C = {"k": INK, "w": WHITE, "s": IV[1], "l": IV[2]}
CRANE_EYES = {
    # 눈을 내리깐 채 상대의 발끝만 본다
    "calm": ["..kkkkk..", ".kllllkk.", "klllllllk", "kkkkkkkkk", ".wkkkww..", "..kkkw..."],
    "shut": [".........", ".........", "k.......k", "kk.....kk", ".kkkkkkk.", "..k.k.k.."],
    "keen": ["kkk......", ".kkkkkk..", "kwwkkkkkk", "kwwkkkwwk", ".kwkkkwk.", "..kkkkk.."],
    "glad": ["...kkk...", "..kkkkk..", ".kk...kk.", "kk.....kk", ".........", "........."],
    "ouch": ["kkk......", "..kkk....", "....kkk..", "....kkk..", "..kkk....", "kkk......"],
}


def crane_leg(a: Big, hip: Pt, joint: Pt, foot: Pt, far: bool = False, toes: str = "flat") -> None:
    """길고 검은 다리. 새의 발목은 뒤로 꺾인다. toes는 디딘 발(flat)과 늘어진 발(hang)"""
    c = SHANK[:3] if far else SHANK
    x, y = foot
    ends = [((x + 6, y), 1.2), ((x - 6, y + 0.3), 1.4), ((x - 12, y + 0.3), 1.4)] if toes == "flat" else [((x + 1, y + 8), 1.2), ((x - 4, y + 8), 1.3), ((x - 8, y + 5), 1.3)]
    for t, w in ends:
        part(a, [foot, t], [1.5, w * 0.8], c)
    part(a, [hip, joint], [2, 1.7], c)
    part(a, [joint, foot], [1.7, 1.5], c)
    blob(a, *joint, 2.6, 2.4, c)


def bustle(a: Big, x: float, y: float, sway: float = 0, spread: float = 1) -> None:
    """등 뒤로 늘어진 검은 깃. 학은 꽁지가 아니라 날개의 셋째 깃이 검다"""
    for i, (d, ln) in enumerate(((-34, 25), (-47, 30), (-60, 32), (-73, 30), (-86, 26))):
        d = -60 + (d + 60) * spread + sway
        t = polar((x, y), d, ln)
        m = part(a, [(x, y), polar((x, y), d + 16, ln * 0.55), t], [3, 3.4, 0.8], TRIM)
        a.line([polar((x, y), d + 14, ln * 0.4), polar((x, y), d + 5, ln * 0.85)], STEEL[1] if i < 3 else STEEL[0], m)


def ink_edge(a: Big, m: np.ndarray, w: int) -> None:
    """옷자락 밑단에 두른 검은 단"""
    band = m & ~np.roll(m, -w, 0)
    paint(a, band, TRIM[1])
    paint(a, band & np.roll(m, 1 - w, 0), TRIM[3])


def gown(a: Big, org: Pt, rot: float, sway: float = 0, h: float = 62) -> None:
    """학창의. 목 뿌리가 원점이고 아래로 h px. 깃과 섶과 밑단에 검은 단을 댔다"""
    a.pose(rot, (0, 0), org)
    s = sway
    hem = [(19 + s, h - 1), (13 + s, h - 3), (8 + s, h), (2 + s, h - 2), (-3 + s, h + 1), (-9 + s, h - 1), (-14 + s, h + 1), (-19 + s, h - 2)]
    m = a.puff(a.shape([
        (-7, -2), (1, -5), (9, -2), (14, 5), (14, 18), (15, 34), (17 + s * 0.4, 50), *hem, (-16 + s * 0.4, 48), (-13, 34), (-11, 20), (-13, 7),
    ]), SILK, 11, sep=INK, full=True, bias=0.04)
    for p in ([(9, 24), (10 + s * 0.3, 42), (13 + s, h)], [(3, 25), (3 + s * 0.3, 44), (4 + s, h)], [(-9, 26), (-11 + s * 0.3, 44), (-14 + s, h)]):
        a.fold(p, m, SILK, 1.3)
    ink_edge(a, m, 4)
    # 섶을 따라 내려가는 검은 단
    a.limb([(-3, 20), (-4 + s * 0.3, 42), (-5 + s, h)], [1.8, 1.9, 2], TRIM[:3], sep=INK, full=True, clip=m)
    a.limb([(-8, -1), (-5, 5), (-2, 10)], [1.6] * 3, TRIM[:3], sep=INK, full=True, clip=m)
    a.limb([(8, -3), (2, 8), (-8, 18)], [2.1] * 3, TRIM[:3], sep=INK, full=True, clip=m)
    a.line([(5, -3), (0, 6), (-9, 15)], WHITE, m)
    # 허리의 가는 끈
    part(a, [(-12, 21), (0, 23), (15, 20)], [1.2, 1.3, 1.2], BLUE[1:4])
    a.pose()


def jade_ring(a: Big, org: Pt, rot: float, sway: float = 0, u: float = -7) -> None:
    """허리에 찬 옥고리와 붉은 술. u는 띠에 매단 자리"""
    a.pose(rot, (0, 0), org)
    x, y = a.at(u, 24)
    a.pose()
    part(a, [(x, y - 1), (x + sway * 0.4, y + 5)], [0.8, 0.8], RED[1:3])
    cx, cy = x + sway * 0.6, y + 9
    m = blob(a, cx, cy, 4.4, 4.4, TEAL[1:], bias=0.1)
    # 구멍을 어둡게 메우면 눈알로 보인다. 옷이 비치게 한다
    hole = np.hypot(a.xx - cx, a.yy - cy) <= 1.7
    paint(a, hole & m, IV[2])
    a._sep(hole & m, TEAL[1], True)
    part(a, [(cx, cy + 5), (cx + sway * 0.6, cy + 13)], [1, 1.9], RED[1:])


def wide_sleeve(a: Big, sh: Pt, el: Pt, wr: Pt, drop_: Pt, far: bool = False, r: float = 6) -> None:
    """팔 길이만큼 늘어지는 넓은 소매. drop_은 소매 입구가 늘어진 방향과 길이. 입구에 검은 단이 넓다"""
    c = SILK_FAR if far else SILK
    ux, uy = wr[0] - sh[0], wr[1] - sh[1]
    n = math.hypot(ux, uy) or 1
    s = 1 if (-uy * drop_[0] + ux * drop_[1]) > 0 else -1
    nx, ny = -uy / n * s, ux / n * s
    low = (wr[0] + drop_[0], wr[1] + drop_[1])
    back = (el[0] + nx * r * 0.9 + drop_[0] * 0.62, el[1] + ny * r * 0.9 + drop_[1] * 0.62)
    m = a.shape([(sh[0] - nx * r * 0.8, sh[1] - ny * r * 0.8), (el[0] - nx * r * 0.6, el[1] - ny * r * 0.6), wr, mix(wr, low, 0.5), low, back, (sh[0] + nx * r, sh[1] + ny * r)])
    a.puff(m, c, 9, sep=INK, full=True, bias=0.03)
    for k, w in ((0.3, 1.2), (0.66, 1.4)):
        q = mix(wr, low, k)
        a.fold([mix(sh, el, 0.5 + k * 0.3), mix(mix(el, back, k), q, 0.4), mix(mix(el, back, k), q, 0.8)], m, c, w)
    # 검은 단. 두 겹으로 그어 안쪽에 흰 실선 하나를 남긴다
    a.limb([wr, mix(wr, low, 0.5), low], [2.8] * 3, TRIM[:3] if far else TRIM, sep=INK, full=True, clip=m | _halo(m))
    k = 4.6 / (math.hypot(el[0] - wr[0], el[1] - wr[1]) or 1)
    ox, oy = (el[0] - wr[0]) * k, (el[1] - wr[1]) * k
    a.line([(wr[0] + ox, wr[1] + oy), (low[0] + ox, low[1] + oy)], IV[0] if far else IV[1], m)


def _halo(m: np.ndarray) -> np.ndarray:
    """둘레 한 줄"""
    return np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)


def quill_hand(a: Big, x: float, y: float, fingers: Sequence[float], far: bool = False, ln: float = 7) -> None:
    """소매 끝으로 나온 흰 깃 손가락"""
    c = SILK_FAR if far else SILK
    for d in fingers:
        part(a, [(x, y), polar((x, y), d, ln * 0.6), polar((x, y), d, ln)], [1.7, 1.7, 0.8], c)
    blob(a, x, y, 2.8, 2.6, c)


def long_reed(a: Big, grip: Pt, deg: float, fore: float, back: float, sway: float = 0, side: int = 1, leaves: Sequence[tuple[float, float]] = ((0.2, 18), (0.55, 16))) -> None:
    """칼 대신 든 갈대 한 줄기. deg는 이삭 쪽, side는 이삭이 쏠려 처지는 쪽"""
    b, t = polar(grip, deg + 180, back), polar(grip, deg, fore)
    # 잎은 가늘고 길어야 한다. 짧고 넓으면 채소로 보인다
    for i, (k, ln) in enumerate(leaves):
        p, d = mix(grip, t, k), side * (-1) ** i
        blade(a, p, polar(p, deg + d * 24, ln * 0.55), polar(p, deg + d * 34, ln), 1.3)
    m = part(a, [b, grip, t], [1.2, 1.2, 0.9], CANE[:3])
    for k in (0.3, 0.75):
        a.line([polar(mix(grip, t, k), deg + 90, 1), polar(mix(grip, t, k), deg - 90, 1)], PAPER[2], m)
    # 이삭은 한쪽으로 쏠린 긴 술이다
    axis = [t, polar(t, deg, 6), polar(t, deg + side * 4, 12), polar(t, deg + side * 12, 18)]
    axis = [(x + sway * (i / 3) ** 2, y + (i / 3) ** 2 * 1.5) for i, (x, y) in enumerate(axis)]
    s = spline(axis, 10)
    base = Big(a.w, a.h)
    for i in range(1, len(s) - 2, 4):
        ln = 4 + 5.4 * math.sin(math.pi * (0.2 + 0.7 * i / len(s)))
        p = (float(s[i][0]), float(s[i][1]))
        for d, k in ((side * 38, 1.0), (-side * 26, 0.6)):
            q = polar(p, deg + d, ln * k)
            base.limb([p, polar(p, deg + d * 0.7, ln * k * 0.5), (q[0] + sway * 0.4, q[1] + 1)], [1.3, 1.3, 0.5], PLUME[: 3 if k < 1 else 4], sep=DIRT[2])
    base.limb(axis, [1, 1.3, 1.2, 0.6], PLUME[1:])
    a.cv.paste(base.outline().cv, 0, 0)


def crane_neck(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """검은 목. 뒤통수에서 등 쪽으로 흰 줄이 내려온다"""
    m = part(a, pts, rr, [*TRIM, STEEL[1]])
    s = spline(pts, 12)
    n = len(s)
    # 머리에 가까운 절반만. 곡선의 바깥쪽을 따라간다
    q = [(float(s[i][0]) + 3.4, float(s[i][1]) - 0.6) for i in range(int(n * 0.45), n, 4)]
    a.limb(q, [1.2, *([2.2] * (len(q) - 1))], SILK, clip=m)


def crane_head(a: Big, x: float, y: float, eye: str, nod: float = 0, gape: float = 0) -> None:
    """옆얼굴. nod가 음수면 부리를 숙인다"""
    a.pose(nod - gape, (0, 0), (x, y))
    a.puff(a.shape([(-5, 2.4), (-18, 3.6), (-31, 4.6), (-18, 6.6), (-5, 6.6)]), HORN[:3], 3, sep=INK, full=True)
    a.pose(nod, (0, 0), (x, y))
    if gape:
        top, base = a.at(-19, 2), a.at(-6, 0)
        a.pose(nod - gape, (0, 0), (x, y))
        low, root = a.at(-19, 4.6), a.at(-7, 6)
        a.pose()
        a.poly([top, mix(mix(top, low, 0.5), mix(base, root, 0.5), 0.5), low, root, base], RED[1], sep=INK, full=True)
        a.pose(nod, (0, 0), (x, y))
    # 뒤통수에서 흘러내린 흰 깃 두 가닥
    for p, q, t in (((6, -3), (13, -3), (19, 2)), ((7, 1), (13, 3), (17, 9))):
        part(a, [p, q, t], [2.2, 2, 0.6], SILK)
    m = blob(a, 0, 0, 10, 8.6, SILK, bias=0.1)
    # 검은 뺨과 멱
    a.puff(a.shape([(-10, 2.6), (-3, 4.2), (3, 4), (7, 7), (4, 10), (-4, 10), (-10, 7)]) & m, TRIM, 5)
    # 붉은 정수리
    # 머리 윤곽 안에만 칠한다. 불룩하게 얹으면 모자로 보인다
    crown = a.shape([(-11, -1.6), (-9, -9), (0, -11), (6, -9.6), (7, -5), (3, -5), (-2, -4.6), (-6, -2.4)]) & m
    a.puff(crown, [RED[1], RED[2], RED[2], RED[3]], 5, bias=0.1)
    a._sep(crown, RED[0], False)
    up = a.puff(a.shape([(-6, -3), (-14, -1.6), (-24, 1), (-33, 4.4), (-24, 4.4), (-14, 3.8), (-6, 3.8)]), HORN, 4, sep=INK, full=True)
    a.line([(-8, -1.4), (-16, 0), (-26, 2.8)], PAPER[3], up)
    a.line([(-11, 0.8), (-14, 1.4)], INK)
    ex, ey = a.at(0.4, -0.6)
    a.pose()
    face(a, ex, ey, CRANE_EYES[eye], CRANE_C)


KING_COLS = ("idle", "breathe", "ready", "strike", "parry", "cast", "hurt", "bow")


def crane(name: str) -> Big:
    a = Big(KW, KH)
    if name in ("idle", "breathe"):
        b = 1.6 if name == "breathe" else 0
        # 왼발은 옷자락 밑으로 접어 올렸다
        crane_leg(a, (66, 104), (52, 114 - b), (66, 121 - b), True, "hang")
        crane_leg(a, (76, 104), (78, 122), (74, 139))
        bustle(a, 84, 82 + b, b * 3)
        wide_sleeve(a, (84, 60 + b), (97, 72 + b), (90, 88 + b), (6, 14), True)
        org = (72, 50 + b)
        gown(a, org, 0, b * 0.8, 62 - b)
        # 앞소매가 섶을 가리는 자세에서는 옥고리를 뒤쪽에 찬다
        jade_ring(a, org, 0, b * 2, 6)
        crane_neck(a, [(72, 56 + b), (77, 45 + b), (72, 35 + b), (65, 26 + b)], [6, 5, 4.6, 5])
        crane_head(a, 62, 21 + b * 1.3, "shut" if b else "calm", -7 - b * 3)
        long_reed(a, (42, 75 + b), 226 - b * 8, 26, 22, -b * 2)
        wide_sleeve(a, (64, 60 + b), (56, 74 + b), (46, 75 + b), (3 + b * 2.4, 33))
        quill_hand(a, 42, 75 + b, (150, 185, 215))
    elif name == "ready":
        # 갈대를 곧추세우고 마음을 고른다
        crane_leg(a, (68, 104), (54, 114), (68, 121), True, "hang")
        crane_leg(a, (78, 104), (80, 122), (76, 139))
        bustle(a, 86, 82, -6, 0.8)
        org = (74, 52)
        wide_sleeve(a, (82, 62), (66, 76), (45, 72), (6, 30), True)
        gown(a, org, 0, 0, 60)
        jade_ring(a, org, 0, 0, 6)
        crane_neck(a, [(74, 58), (79, 48), (74, 38), (68, 30)], [6, 5, 4.6, 5])
        crane_head(a, 67, 25, "shut", -30)
        long_reed(a, (33, 76), 90, 48, 28, 0, 1, ((0.36, 20), (0.16, 13)))
        wide_sleeve(a, (66, 62), (54, 78), (38, 78), (5, 31))
        quill_hand(a, 34, 70, (165, 195), True, 6)
        quill_hand(a, 34, 78, (160, 190, 215), False, 6)
    elif name == "strike":
        # 한 걸음에 몸을 다 싣고 길게 찌른다
        crane_leg(a, (92, 106), (108, 118), (116, 139), True)
        crane_leg(a, (82, 106), (64, 119), (62, 139))
        bustle(a, 98, 84, 32, 0.8)
        wide_sleeve(a, (92, 68), (105, 64), (114, 53), (4, 25), True)
        org = (80, 62)
        gown(a, org, -20, 10, 54)
        jade_ring(a, org, -20, 9)
        crane_neck(a, [(80, 68), (77, 57), (69, 49), (63, 44)], [6, 5, 4.6, 5])
        crane_head(a, 60, 41, "keen", -2)
        long_reed(a, (57, 77), 181, 36, 24, 0, 1, ((0.12, 22), (0.4, 18)))
        wide_sleeve(a, (76, 72), (69, 79), (62, 77), (13, 27))
        quill_hand(a, 57, 77, (150, 180, 210), False, 6)
    elif name == "parry":
        # 갈대는 등 뒤로 돌리고 소매 하나로 받아 흘린다
        crane_leg(a, (70, 104), (56, 114), (70, 121), True, "hang")
        crane_leg(a, (80, 104), (83, 122), (78, 139))
        bustle(a, 90, 82, 10)
        long_reed(a, (108, 72), 98, 38, 30, 0, -1, ((0.3, 20), (0.5, 16)))
        wide_sleeve(a, (88, 62), (97, 73), (105, 71), (0, 24), True)
        quill_hand(a, 109, 71, (0, 40, 160), True, 5)
        org = (77, 52)
        gown(a, org, 5, -3, 60)
        jade_ring(a, org, 5, -4)
        crane_neck(a, [(77, 58), (83, 48), (79, 38), (73, 30)], [6, 5, 4.6, 5])
        crane_head(a, 71, 25, "calm", 0)
        wide_sleeve(a, (68, 62), (50, 66), (32, 52), (-10, 34), False, 7)
        quill_hand(a, 30, 49, (90, 120, 150), False, 7)
    elif name == "cast":
        # 두 소매를 활짝 펴고 춤춘다
        crane_leg(a, (62, 102), (46, 108), (40, 122), True, "hang")
        crane_leg(a, (74, 104), (77, 122), (73, 139))
        bustle(a, 82, 82, 12, 1.3)
        long_reed(a, (113, 46), 104, 24, 26, 0, 1, ((0.4, 14),))
        wide_sleeve(a, (80, 60), (97, 56), (110, 44), (4, 40), True, 7)
        quill_hand(a, 112, 41, (30, 65, 100), True, 6)
        org = (70, 50)
        gown(a, org, 0, 6, 58)
        jade_ring(a, org, 0, 8)
        crane_neck(a, [(70, 56), (76, 46), (74, 36), (69, 28)], [6, 5, 4.6, 5])
        crane_head(a, 67, 24, "glad", 26)
        wide_sleeve(a, (62, 60), (42, 58), (22, 46), (-6, 42), False, 7)
        quill_hand(a, 20, 43, (85, 115, 145), False, 7)
    elif name == "hurt":
        # 외다리로 콩콩 뛰며 뒤로 밀린다
        crane_leg(a, (72, 102), (56, 104), (44, 112), True, "hang")
        crane_leg(a, (82, 104), (91, 121), (84, 139))
        bustle(a, 92, 80, 22, 1.2)
        wide_sleeve(a, (90, 60), (104, 56), (115, 42), (4, 28), True)
        quill_hand(a, 116, 39, (30, 70, 110), True, 6)
        org = (78, 54)
        gown(a, org, 8, -6, 56)
        jade_ring(a, org, 8, -12)
        crane_neck(a, [(78, 60), (87, 50), (85, 40), (78, 32)], [6, 5, 4.6, 5])
        crane_head(a, 76, 28, "ouch", 14, 20)
        wide_sleeve(a, (70, 62), (54, 60), (42, 46), (-8, 30))
        quill_hand(a, 40, 43, (80, 115, 150), False, 7)
    else:
        # 졌다고 깊이 절한다. 두 손으로 부러진 갈대를 받쳐 든다
        crane_leg(a, (84, 108), (92, 122), (90, 139), True)
        crane_leg(a, (94, 108), (104, 122), (100, 139))
        bustle(a, 104, 80, 24, 0.9)
        low = a.puff(a.shape([(76, 78), (92, 72), (106, 80), (110, 98), (113, 117), (104, 115), (97, 118), (90, 115), (82, 118), (76, 115), (76, 98)]), SILK, 11, sep=INK, full=True)
        for p in ([(98, 88), (101, 100), (104, 117)], [(88, 90), (90, 102), (90, 117)]):
            a.fold(p, low, SILK, 1.3)
        ink_edge(a, low, 4)
        # 두 손은 가슴 밑에 모은다. 머리 앞으로 내밀면 손과 부리와 소매가 한데 뭉친다
        wide_sleeve(a, (62, 86), (56, 96), (50, 102), (4, 22), True)
        back = a.puff(a.shape([(104, 92), (108, 82), (100, 72), (86, 67), (70, 68), (58, 74), (52, 84), (58, 94), (74, 98), (90, 98)]), SILK, 11, sep=INK, full=True, bias=0.04)
        a.fold([(96, 74), (88, 84), (90, 96)], back, SILK, 1.2)
        part(a, [(97, 72), (94, 84), (96, 97)], [1.3] * 3, BLUE[1:4])
        a.limb([(68, 69), (62, 78), (62, 92)], [2.1] * 3, TRIM[:3], sep=INK, full=True, clip=back)
        crane_neck(a, [(62, 80), (48, 74), (35, 77), (28, 87)], [6, 5, 4.6, 5])
        crane_head(a, 27, 92, "shut", -58)
        # 꺾인 갈대. 부러진 자리의 결이 일어나고 이삭 쪽이 꺾여 늘어졌다
        part(a, [(47, 134), (45, 118), (44, 101)], [1.2, 1.2, 1.1], CANE[:3])
        long_reed(a, (41, 106), 258, 3, 3, 0, -1, ())
        part(a, [(44, 101), (40.6, 109)], [1.1, 1], CANE[:3])
        for d in (55, 90, 125):
            part(a, [(44, 101), polar((44, 101), d, 5)], [0.8, 0.5], [PAPER[2], PAPER[3]])
        wide_sleeve(a, (74, 90), (68, 106), (53, 113), (9, 20))
        quill_hand(a, 48, 113, (150, 190, 225), False, 6)
    plug(a, 10)
    a = finish(a, KFOOT)
    crane_air(a, name)
    return a


def fluff(a: Big, x: float, y: float) -> None:
    """바람에 날리는 갈대 솜털"""
    a.cv.grid(int(x), int(y), [".ww..", "wwww.", ".ww..", "...d.", "....d"], {"w": IV[3], "d": PAPER[1]})


def crane_air(a: Big, name: str) -> None:
    """몸 밖의 움직임"""
    if name == "ready":
        streak(a, [[(20, 58), (18, 66), (20, 74)], [(46, 44), (48, 50), (46, 56)]])
        for x, y in ((10, 40), (46, 14), (18, 100)):
            fluff(a, x, y)
    elif name == "strike":
        streak(a, [[(4, 62), (30, 63)], [(12, 57), (26, 58)], [(4, 88), (36, 88)], [(14, 94), (30, 94)], [(84, 28), (112, 34)], [(92, 36), (108, 40)]])
    elif name == "parry":
        # 소매가 그린 원
        for r, t0, t1, w in ((27, 100, 262, 2.2), (21, 120, 236, 1.2)):
            over(a, lambda c, r=r, t0=t0, t1=t1, w=w: c.limb([(36 + math.cos(math.radians(t)) * r, 70 - math.sin(math.radians(t)) * r) for t in np.linspace(t0, t1, 12)], [0.6, *([w] * 10), 0.6], [STEEL[4], WHITE]))
        for x, y in ((3, 32), (12, 106), (20, 116)):
            fluff(a, x, y)
    elif name == "cast":
        streak(a, [[(8, 100), (14, 108), (24, 112)], [(120, 96), (114, 106), (104, 110)], [(6, 30), (10, 22), (18, 18)]])
        for x, y in ((30, 14), (90, 12), (6, 112), (112, 118), (28, 126)):
            fluff(a, x, y)
    elif name == "hurt":
        over(a, lambda c: long_reed(c, (22, 82), 100, 26, 26, 0, 1, ((0.2, 14),)))
        for x, y in ((28, 20), (118, 24), (54, 12)):
            star4(a, x, y, BRASS[3], 2)
        for x, y, d in ((16, 124, 30), (116, 106, 120)):
            over(a, lambda c, x=x, y=y, d=d: c.limb([(x, y), polar((x, y), d, 5), polar((x, y), d, 10)], [1, 2, 0.8], SILK))
    elif name == "bow":
        for x, y in ((6, 122), (16, 132)):
            fluff(a, x, y)


# ================================================================ 노리개
def charm() -> Cv:
    """학 소매. 검은 단을 댄 흰 소매 한 자락을 접어 옥빛 끈으로 묶었다. 24x24"""
    a = Big(24, 24)
    # 위는 곧고 아래만 배가 부른 저고리 소매의 꼴. 양쪽이 고르게 벌어지면 종으로 보인다
    m = slab(a, [(5, 3), (13, 3.6), (22, 3), (22, 9.4), (17.6, 10.4), (15, 15), (11, 19.4), (5, 21)], SILK, 6, bias=0.06)
    a.line([(17, 8), (12, 10), (9, 17)], IV[1], m)
    a.line([(16, 10), (13, 13), (11, 17.4)], IV[1], m)
    a.line([(8, 5), (15, 5)], WHITE, m)
    # 소매 입구의 넓은 검은 단. 밖에 흰 줄을 더 두르면 북으로 보인다
    part(a, [(3.8, 3.6), (3.8, 20.2)], [1.9, 1.9], TRIM[1:])
    # 옥빛 끈과 늘어진 매듭
    for t in ((16.4, 19), (21, 18)):
        part(a, [(18.4, 10), t], [0.8, 0.9], TEAL[1:3])
    part(a, [(18.4, 3), (18.4, 9)], [1.1, 1.1], TEAL[1:])
    blob(a, 18.4, 9.6, 1.9, 1.7, TEAL[2:])
    return a.outline().cv


# ================================================================ 저장
def inspect(name: str, cv: Cv, low: tuple[int, int]) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert low[0] <= y <= low[1], f"{name}: 아래 끝 y={y}, 기대 {low}"


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    lord = [crane(n).cv for n in KING_COLS]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet([lord], KW, KH), charm().im
    # 검사에 걸린 칸도 눈으로 보아야 하므로 미리보기를 먼저 뽑는다
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, (FOOT, FOOT))
    for n, cv in zip(KING_COLS, lord):
        inspect(f"cranescholar {n}", cv, (KFOOT, KFOOT))
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(lord[0].im)[:, :, 3])[0].min())
    save(small, "mobs_reedbed.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_cranescholar.png", {
        "fw": KW, "fh": KH, "ox": KING_X, "oy": KFOOT + 1, "tall": KFOOT + 1 - top, "rows": [{c: i for i, c in enumerate(KING_COLS)}],
    })


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """확대한 그림과 1배 그림, 검은 윤곽, 노리개를 밝은 바탕과 어두운 바탕에 모은다"""
    light, dark = "#606c3c", "#30281f"
    to.mkdir(parents=True, exist_ok=True)

    def zoom(im: Image.Image, k: int, bg: str) -> Image.Image:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)

    def black(im: Image.Image) -> Image.Image:
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.paste(Image.new("RGBA", im.size, rgba(INK)), (0, 0), im.getchannel("A"))
        return out

    half = big.width // 2
    rows = [big.crop((0, 0, half, KH)), big.crop((half, 0, big.width, KH))]
    page = Image.new("RGBA", (half * 4, small.height * 4 + KH * 8 + 300), rgba(dark))
    page.paste(zoom(small, 4, light), (0, 0))
    page.paste(zoom(small, 4, dark), (980, 0))
    y = small.height * 4
    for i, r in enumerate(rows):
        page.paste(zoom(r, 4, (light, dark)[i]), (0, y + i * KH * 4))
    y += KH * 8 + 4
    page.paste(zoom(big, 1, light), (0, y))
    page.paste(zoom(big, 1, dark), (0, y + KH + 4))
    page.paste(zoom(small, 1, light), (1030, y))
    page.paste(zoom(small, 1, dark), (1275, y))
    page.paste(zoom(black(small).crop((0, 0, 144, small.height)), 1, light), (1520, y))
    page.paste(zoom(black(big).crop((0, 0, KW * 2, KH)), 1, light), (1670, y))
    for i, (k, bg) in enumerate(((5, light), (3, dark), (1, light))):
        page.paste(zoom(icon, k, bg), (1670 + (0, 125, 200)[i], y + KH + 6))
    page.convert("RGB").save(to / "all.png")
    zoom(small, 6, light).convert("RGB").save(to / "mobs.png")
    for i, r in enumerate(rows):
        zoom(r, 4, (light, dark)[i]).convert("RGB").save(to / f"king{i}.png")


if __name__ == "__main__":
    main()
