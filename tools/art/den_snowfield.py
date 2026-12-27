"""눈 벌판의 몹 넷(펭귄, 물범, 나그네쥐, 순록)과 왕 매머드, 노리개.

실행: python3 tools/art/den_snowfield.py [--preview 폴더]
결과: public/assets/mobs_snowfield.png/json(48x48, 다섯 칸씩 네 줄),
      boss_mammoth.png/json(176x144, 한 줄)
모두 왼쪽을 본다. 발바닥 외곽선은 몹 y=45, 왕 y=141.
"""
from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, along, face, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
DIRT, PAPER, IV, BRASS, ROCK = P["dirt"], P["paper"], P["ivory"], P["brass"], P["rock"]
RED, ROSE, STEEL, SKIN, TEAL = P["red"], P["rose"], P["steel"], P["skin"], P["teal"]
FOX, LACQ, BLUE, HAIR = P["fox"], P["lacquer"], P["blue"], P["hair"]
PURPLE, NIGHT, FF = P["purple"], P["night"], P["foxfire"]

FW = FH = 48
FOOT = 45  # 발바닥 외곽선이 놓이는 줄

SNOW = [STEEL[3], STEEL[4], WHITE]
WOOL = [IV[1], IV[2], IV[3], WHITE]


# ================================================================ 함께 쓰는 붓
class Rig(Big):
    """부위를 부위에 매달 수 있게 자세를 겹쳐 쌓는 붓. 굵은 선은 닿는 네모만 잘라 셈해 빠르다"""

    def __init__(self, w: int, h: int) -> None:
        super().__init__(w, h)
        self.stack: list[tuple[float, Pt, Pt]] = []

    def push(self, deg: float = 0, piv: Pt = (0, 0), off: Pt = (0, 0)) -> None:
        self.stack.append((math.radians(deg), piv, off))
        self.ang += math.radians(deg)

    def pop(self) -> None:
        self.ang -= self.stack.pop()[0]

    def at(self, x: float, y: float) -> Pt:
        for t, piv, off in reversed(self.stack):
            c, s = math.cos(t), math.sin(t)
            dx, dy = x - piv[0], y - piv[1]
            x, y = piv[0] + c * dx - s * dy + off[0], piv[1] + s * dx + c * dy + off[1]
        return x, y

    def limb(self, pts: Sequence[Pt], radii: Sequence[float], ramp: Ramp, sep: str | None = None, bias: float = 0, clip: np.ndarray | None = None, **kw: object) -> np.ndarray:
        q = [self.at(*p) for p in pts]
        # 곡선이 점 바깥으로 부푸는 몫까지 넉넉히 잡는다
        pad = max(radii) + 4 + 0.2 * max(math.hypot(u[0] - v[0], u[1] - v[1]) for u, v in zip(q, q[1:]))
        x0, y0 = max(0, int(min(p[0] for p in q) - pad)), max(0, int(min(p[1] for p in q) - pad))
        x1, y1 = min(self.w, int(max(p[0] for p in q) + pad) + 1), min(self.h, int(max(p[1] for p in q) + pad) + 1)
        full = np.zeros((self.h, self.w), bool)
        if x1 <= x0 or y1 <= y0:
            return full
        sub = Big(x1 - x0, y1 - y0)
        sub.cv.im = self.cv.im.crop((x0, y0, x1, y1))
        cut = None if clip is None else clip[y0:y1, x0:x1]
        full[y0:y1, x0:x1] = Big.limb(sub, [(p[0] - x0, p[1] - y0) for p in q], radii, ramp, sep=sep, bias=bias, clip=cut, **kw)
        self.cv.im.paste(sub.cv.im, (x0, y0))
        return full


def part(a: Big, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, bias: float = 0, clip: np.ndarray | None = None) -> np.ndarray:
    return a.limb(pts, rr, ramp, sep=INK, full=True, bias=bias, clip=clip)


def blob(a: Big, x: float, y: float, rx: float, ry: float, ramp: Ramp, rot: float = 0, bias: float = 0) -> np.ndarray:
    return a.ell(x, y, rx, ry, ramp, rot=rot, sep=INK, full=True, bias=bias)


def slab(a: Big, pts: Sequence[Pt], ramp: Ramp, r: float = 4, smooth: bool = True, bias: float = 0) -> np.ndarray:
    return a.puff(a.shape(pts, smooth), ramp, r, sep=INK, full=True, bias=bias)


def over(a: Big, draw: Callable[[Rig], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Rig(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = BLUE[4]) -> None:
    """외곽선 없는 움직임 선. 칸 가장자리 한 줄은 비운다. 눈밭에서 묻히지 않게 흰빛 대신 하늘빛을 쓴다"""
    inside = (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, inside)


def star(a: Big, *spots: Pt, c: str = BRASS[3]) -> None:
    for x, y in spots:
        a.cv.dots([(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], c)


def flake(a: Big, *spots: Pt) -> None:
    """눈송이. 가운데가 빈 열십자라야 반짝이는 별과 다르게 보인다"""
    for x, y in spots:
        a.cv.dots([(x, y - 2), (x, y + 2), (x - 2, y), (x + 2, y), (x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1)], BLUE[4])
        a.cv.px(x, y, WHITE)


def sweat(a: Big, x: int, y: int) -> None:
    a.cv.grid(x, y, ["..k..", ".kbk.", "kwbbk", "kbbbk", ".kkk."], {"k": INK, "b": BLUE[4], "w": WHITE})


def snowpuff(a: Big, items: Sequence[tuple[float, float, float]]) -> None:
    """뭉게뭉게 이어진 눈가루. 외곽선을 먼저 모두 깔아야 한 덩어리로 보인다"""
    def draw(c: Rig) -> None:
        for sep in (INK, None):
            for x, y, r in items:
                c.ell(x, y, r, r * 0.9, SNOW, sep=sep, full=True, bias=0.1)

    over(a, draw)


def knit(a: Big, pts: Sequence[Pt], w: float, ramp: Ramp, alt: Ramp, step: float = 7, ph: float = 0, cut: bool = False) -> None:
    """줄무늬를 넣어 짠 목도리. cut이면 끝을 가위로 뭉텅 자른 듯 반듯하게 끊는다"""
    (qx, qy), (ex, ey) = a.at(*pts[-2]), a.at(*pts[-1])
    n = math.hypot(ex - qx, ey - qy) or 1
    ux, uy = (ex - qx) / n, (ey - qy) / n
    clip = (a.xx - ex) * ux + (a.yy - ey) * uy <= 0.2 if cut else None
    m = part(a, pts, [w] * len(pts), ramp, clip=clip)
    ln = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:]))
    _, t = along(a, pts, [w] * len(pts))
    on = m & (((t * ln + ph) % step) < step * 0.4)
    px = np.array(a.cv.im)
    for c, d in zip(ramp, alt):
        paint(a, on & (px == rgba(c)).all(-1), d)


# ================================================================ 펭귄
COAT = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
BELLY = [STEEL[3], IV[3], WHITE]
SCARF = [RED[0], RED[1], RED[2], RED[3]]
STRIPE = [IV[1], IV[2], IV[3], WHITE]
MITT = [BRASS[1], BRASS[2], BRASS[3]]
FEET = [FOX[1], FOX[2], FOX[3]]
PEN_C = {"k": INK, "w": WHITE, "y": FOX[3], "o": FOX[2], "d": FOX[1], "r": ROSE[2], "m": RED[0], "t": RED[3], "n": NIGHT[2]}

PEN = [
    "..kk......kk..",
    ".kwwk....kwwk.",
    ".kwkk....kwkk.",
    ".kkkk.kk.kkkk.",
    "..kk.kyyk.kk..",
    "rr..kyyyyk..rr",
    "rr..koodok..rr",
    ".....kkkk.....",
]
PEN_BLINK = [
    "..............",
    "..............",
    "..kk......kk..",
    ".k..k.kk.k..k.",
    ".....kyyk.....",
    "rr..kyyyyk..rr",
    "rr..koodok..rr",
    ".....kkkk.....",
]
PEN_MAD = [
    "kkk........kkk",
    ".kkkk....kkkk.",
    ".kwwkk..kkwwk.",
    ".kwkk.kk.kwkk.",
    "..kk.kyyk.kk..",
    "rr..kyyyyk..rr",
    "rr..koodok..rr",
    ".....kkkk.....",
]
PEN_YELL = [
    "kkk........kkk",
    ".kkkk....kkkk.",
    ".kwwkk..kkwwk.",
    ".kwkkkkkkkwkk.",
    "..kkkyyyykkk..",
    "rr.kyyyyyyk.rr",
    "rr.kkmmmmkk.rr",
    "....kmttmk....",
    "....kooodk....",
    ".....kkkk.....",
]
PEN_OUCH = [
    ".kk........kk.",
    "...kk....kk...",
    ".kk........kk.",
    "......kk......",
    "....kkyykk....",
    "rr.kyyyyyyk.rr",
    "rr.kkmmmmkk.rr",
    "....kmttmk....",
    "....kooodk....",
    ".....kkkk.....",
]


def mitten(a: Big, x: float, y: float, rot: float = 0, ramp: Ramp = MITT, k: float = 1) -> None:
    """벙어리장갑. rot 0이면 손끝이 아래를 본다"""
    a.push(rot, (x, y))
    part(a, [(x - 2.2 * k, y + 0.4), (x - 3.8 * k, y + 1.4)], [1.3 * k, 1.1 * k], ramp)
    part(a, [(x, y), (x, y + 2.4 * k)], [2.6 * k, 2.5 * k], ramp, 0.05)
    part(a, [(x - 1.7 * k, y - 2.4 * k), (x + 1.7 * k, y - 2.4 * k)], [1.1, 1.1], [IV[2], WHITE])
    a.pop()


def fray(a: Big, x: float, y: float, dx: float, dy: float) -> None:
    """잘린 목도리 끝에서 풀려 나온 실. (dx, dy)는 실이 늘어지는 쪽"""
    n = math.hypot(dx, dy)
    ux, uy = -dy / n, dx / n
    for i, u in enumerate((-2, 0, 2)):
        p, k = (x + ux * u, y + uy * u), (1, 0.4, 0.7)[i]
        streak(a, [[p, (p[0] + dx * k, p[1] + dy * k)]], WHITE if i % 2 else RED[3])


def penguin_front(a: Big, x: float, top: float, low: float, rows: Sequence[str], look: float = -1.6) -> None:
    """마주 선 몸통. 등과 정수리는 검푸르고 얼굴과 배가 희다"""
    h = low - top
    m = slab(a, [(x, top), (x + 8, top + h * 0.07), (x + 11, top + h * 0.3), (x + 13.4, top + h * 0.68), (x + 10, low - 1), (x, low), (x - 10, low - 1), (x - 13.4, top + h * 0.68), (x - 11, top + h * 0.3), (x - 8, top + h * 0.07)], COAT, 8)
    v = a.ell(x + look, top + h * 0.72, 10, h * 0.34, BELLY, clip=m, bias=0.15)
    a._sep(v, NIGHT[1], True)
    for s in (-1, 1):
        a.ell(x + look + s * 4.4, top + h * 0.33, 5.4, 5.8, [WHITE], clip=m)
    # 귀 언저리의 노란 깃
    a.ell(x + 9, top + h * 0.42, 1.6, 3, [BRASS[2], BRASS[3]], clip=m)
    a.ell(x - 10, top + h * 0.42, 1.2, 3, [BRASS[2], BRASS[3]], clip=m)
    face(a, x + look, top + h * 0.35, rows, PEN_C)


def web(a: Big, x: float, y: float = 43, s: int = -1) -> None:
    """물갈퀴 발"""
    m = part(a, [(x + 2 * -s, y - 0.6), (x + 3 * s, y)], [1.5, 1.7], FEET, 0.1)
    a.line([(x + 2 * s, y), (x + 2 * s, y + 2)], FOX[0], m)


def penguin(f: int) -> Rig:
    a = Rig(48, 48)
    if f in (0, 1):
        b = f
        x, top = 27, 15 + b * 1.6
        # 뒤쪽 지느러미팔
        part(a, [(x + 10, 31 + b), (x + 15, 34 - b), (x + 16 + b, 36 - b * 3)], [3, 2.8, 2.2], COAT[:3])
        mitten(a, x + 16.6 + b, 36.6 - b * 4, -20 - b * 40)
        penguin_front(a, x, top, 42, PEN_BLINK if b else PEN)
        web(a, x - 6)
        web(a, x + 6)
        # 잘린 목도리 끝을 옆 친구에게 내민다
        part(a, [(x - 11, 35 + b), (x - 15, 37 + b), (x - 18, 33 + b)], [3, 2.8, 2.2], COAT)
        knit(a, [(x + 11, 27.6 + b), (x + 4, 31 + b), (x - 5, 31.4 + b), (x - 12, 31.6 + b), (x - 18.4, 30 + b * 0.6), (x - 21.4 + b * 1.4, 33), (x - 21.6 + b * 4, 40)], 2.4, SCARF, STRIPE, 7, 0, True)
        mitten(a, x - 18.4, 30 + b, 160)
    elif f == 2:
        # 가슴을 바닥에 붙이고 엉덩이를 치켜든다
        web(a, 41, 42.6, 1)
        part(a, [(40, 25), (45, 19)], [2.4, 1], COAT[:3])
        m = part(a, [(36, 28), (28, 32.6), (17, 35.6)], [10, 9.4, 8], COAT, 0.05)
        v = a.limb([(35, 39), (27, 42), (16, 43)], [5.6, 6, 4.6], BELLY, clip=m, bias=0.2)
        a._sep(v, NIGHT[1], True)
        part(a, [(34, 36), (35, 41)], [2.2, 1.8], FEET)
        web(a, 35, 43)
        knit(a, [(23, 25), (26, 18), (33, 13), (31, 6)], 2.3, SCARF, STRIPE, 8, 3, True)
        part(a, [(26, 35), (32, 33), (37, 28)], [3, 2.6, 2.2], COAT)
        mitten(a, 38.4, 26.4, -140)
        k = a.ell(14.6, 32.6, 10.6, 10, COAT, sep=INK, full=True)
        for s in (-1, 1):
            a.ell(12.4 + s * 4.4, 33.6, 5.4, 5.8, [WHITE], clip=k)
        a.ell(23.6, 35, 1.6, 3, [BRASS[2], BRASS[3]], clip=k)
        face(a, 12.4, 34.4, PEN_MAD, PEN_C)
        knit(a, [(23.6, 26), (26, 32), (25.4, 38), (21, 42)], 2.4, SCARF, STRIPE, 8)
    elif f == 3:
        # 배썰매. 온몸이 납작한 썰매가 되어 날아간다
        knit(a, [(25, 27), (32, 22), (38, 25), (45, 18)], 2.3, SCARF, STRIPE, 8, 3, True)
        for y in (33, 38):
            part(a, [(37, y + 1), (42, y)], [1.8, 1.4], FEET)
            part(a, [(43.4, y - 2), (44, y + 1)], [1.5, 1.6], FEET)
        m = part(a, [(37, 36.4), (27, 34.6), (17, 32)], [5.6, 8.6, 8], COAT, 0.05)
        v = a.limb([(38, 42), (26, 42.4), (15, 39)], [3.4, 4.6, 5], BELLY, clip=m, bias=0.2)
        a._sep(v, NIGHT[1], True)
        part(a, [(25, 33), (31, 29), (37, 28.6)], [3, 2.6, 2.2], COAT)
        mitten(a, 38, 28.4, -90)
        k = a.ell(14, 27.6, 10.6, 10, COAT, sep=INK, full=True)
        for s in (-1, 1):
            a.ell(11.6 + s * 4.4, 28.6, 5.4, 5.8, [WHITE], clip=k)
        a.ell(23, 30, 1.6, 3, [BRASS[2], BRASS[3]], clip=k)
        face(a, 11.6, 30, PEN_YELL, PEN_C)
        knit(a, [(24, 23), (26.4, 28), (25.4, 34), (20, 38)], 2.4, SCARF, STRIPE, 8)
    else:
        # 뒤집혀 네 발을 버둥거린다
        m = slab(a, [(8, 36), (12, 29), (22, 26), (34, 27), (41, 33), (41, 41), (34, 44.6), (16, 44.6), (9, 42)], COAT, 8)
        v = a.ell(31, 30, 12, 9, BELLY, clip=m, bias=0.2)
        a._sep(v, NIGHT[1], True)
        for x, s in ((29, -1), (38, 1)):
            part(a, [(x, 28), (x + s * 2, 21), (x + s * 1 - 2, 17)], [2, 1.6, 1.6], FEET)
            part(a, [(x + s - 4, 17.6), (x + s + 2, 15)], [1.5, 1.7], FEET)
        part(a, [(12, 32), (7, 25), (5, 19)], [2.8, 2.6, 2], COAT[:3])
        mitten(a, 5.4, 15.6, 190)
        k = a.ell(15, 34, 11, 10, COAT, sep=INK, full=True)
        for s in (-1, 1):
            a.ell(13.6 + s * 4.6, 34, 5.4, 6, [WHITE], clip=k)
        face(a, 13.6, 35, PEN_OUCH, PEN_C)
        part(a, [(35, 38), (41, 36), (43, 31)], [2.6, 2.4, 2], COAT)
        mitten(a, 43, 28, 200)
        knit(a, [(24, 43), (27.4, 37), (26, 29), (20, 21), (22, 13), (17, 7)], 2.3, SCARF, STRIPE, 7, 2, True)
    plug(a, 2)
    a = finish(a, FOOT)
    # 실은 외곽선을 두른 뒤에 그어야 포크로 보이지 않는다
    fray(a, *((5.4, 41.6, 0, 2.6), (9.4, 41.6, 1, 2.6), (31, 4, -0.6, -2.4), (46, 16.6, 1, -2.4), (15.6, 5.6, -1.6, -2))[f])
    if f == 2:
        streak(a, [[(3, 22), (5, 25)], [(8, 18), (9, 21)], [(42, 12), (45, 10)], [(44, 25), (46, 24)]])
        snowpuff(a, ((3.4, 43, 1.6), (6.4, 42, 2)))
    elif f == 3:
        snowpuff(a, ((3.4, 38, 2.2), (5, 41.4, 3), (10, 42.4, 2.4), (15, 43.2, 1.6)))
        streak(a, [[(30, 44), (45, 44)], [(38, 42), (46, 42)], [(30, 17), (40, 15)]])
        flake(a, (3, 18), (40, 11))
    elif f == 4:
        star(a, (8, 7), (33, 9))
        streak(a, [[(1, 13), (1, 10)], [(11, 14), (12, 11)]])
        streak(a, [[(45, 18), (46, 15)], [(28, 13), (26, 11)]])
    return a


# ================================================================ 물범
HIDE = [STEEL[2], STEEL[3], STEEL[4], WHITE]
HIDE_FAR = [STEEL[1], STEEL[2], STEEL[3]]
HAT = [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]
IRON = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
BOWL = [BLUE[2], BLUE[3], BLUE[4]]
SEAL_C = {"k": INK, "w": WHITE, "b": STEEL[0], "r": ROSE[2], "g": STEEL[2], "m": RED[0], "t": ROSE[2]}

SEAL = [
    ".kkk.....kkk.",
    "kwwkk...kwwkk",
    "kwkkk...kwkkk",
    "kkkkk...kkkkk",
    "kkkbk...kkkbk",
    ".kkk.....kkk.",
]
SEAL_BLINK = [
    ".............",
    ".............",
    ".kkk.....kkk.",
    "k...k...k...k",
    "k...k...k...k",
    ".............",
]
SEAL_PUFF = [
    "kk.........kk",
    ".kkkk...kkkk.",
    "kwwkk...kkwwk",
    "kwkkk...kwkkk",
    "kkkbk...kkkbk",
    ".kkk.....kkk.",
]
SEAL_OUCH = [
    "kk.........kk",
    "..kkk...kkk..",
    "....k...k....",
    "..kkk...kkk..",
    "kk.........kk",
]


def spots(a: Big, m: np.ndarray, pts: Sequence[tuple[float, float, float]]) -> None:
    """점박이 무늬. 가장자리에 걸친 것은 잘린다"""
    for x, y, r in pts:
        a.ell(x, y, r, r * 0.75, [STEEL[1], STEEL[2]], clip=m, bias=0.1)


def shaver(a: Big, x: float, y: float, turn: float | None, rot: float = 0) -> None:
    """얼음 가는 틀. (x, y)는 받침 가운데, turn은 손잡이가 돌아간 자리(-1~1). None이면 손잡이를 뺀다"""
    a.push(rot, (x, y))
    part(a, [(x + 5, y), (x + 5.4, y - 8), (x + 4, y - 12), (x - 1, y - 12.4)], [1.6, 1.5, 1.5, 1.5], IRON)
    # 틀에 끼운 얼음덩이
    m = slab(a, [(x - 4.4, y - 7), (x + 2, y - 7), (x + 2, y - 1), (x - 4.4, y - 1)], [FF[2], FF[3], WHITE], 2, False, 0.1)
    a.line([(x - 3, y - 3), (x, y - 6)], WHITE, m)
    part(a, [(x - 1, y - 14), (x - 1, y - 8.4)], [1.1, 1.1], STEEL[1:4])
    part(a, [(x - 6, y), (x + 6, y)], [1.4, 1.4], IRON)
    if turn is not None:
        part(a, [(x - 1, y - 15), (x - 1 + turn * 6, y - 15.4)], [1.1, 1.1], STEEL[1:4])
        blob(a, x - 1 + turn * 6.4, y - 17, 1.6, 1.8, RED[1:])
    a.pop()


def ice_bowl(a: Big, x: float, y: float, rot: float = 0, heap: float = 1) -> None:
    """빙수 그릇. (x, y)는 그릇 입의 가운데. heap은 얼음이 쌓인 높이"""
    a.push(rot, (x, y))
    if heap:
        m = slab(a, [(x - 5.6, y + 1), (x - 4.6, y - 2.6 * heap), (x, y - 5.6 * heap), (x + 4.6, y - 2.6 * heap), (x + 5.6, y + 1)], [BLUE[4], STEEL[4], WHITE], 4, bias=0.2)
        # 붉은 꿀과 팥
        a.ell(x - 0.4, y - 4.8 * heap, 3.4, 2.2, [RED[2], RED[3]], clip=m, bias=0.1)
        a.px([(x - 3, y - 2), (x + 2, y - 2)], RED[2])
        a.px([(x - 1, y), (x + 1, y - 0.4), (x + 3, y)], RED[0])
        blob(a, x + 0.6, y - 6.6 * heap, 1.5, 1.4, RED[2:])
    m = slab(a, [(x - 7, y), (x + 7, y), (x + 5, y + 4.6), (x + 2, y + 6), (x - 2, y + 6), (x - 5, y + 4.6)], BOWL, 3, False, 0.1)
    a.line([(x - 5, y + 3), (x - 3, y + 2), (x - 1, y + 3), (x + 1, y + 2), (x + 3, y + 3), (x + 5, y + 2)], WHITE, m)
    a.pop()


def bobble_hat(a: Big, x: float, y: float, rot: float = 0, flop: float = 0) -> None:
    """방울 모자. (x, y)는 접단 가운데"""
    a.push(rot, (x, y))
    m = slab(a, [(x - 8, y), (x - 7, y - 5), (x - 1, y - 8.4), (x + 5, y - 7), (x + 8, y)], HAT, 5, bias=0.05)
    for u in (-4, 0, 4):
        a.line([(x + u * 1.3, y), (x + u * 0.8, y - 4), (x + 1, y - 8)], HAT[0], m)
    part(a, [(x - 8, y), (x, y + 0.8), (x + 8, y)], [1.8] * 3, WOOL[1:])
    blob(a, x + 2 + flop, y - 10 + abs(flop) * 0.5, 3, 2.8, WOOL)
    a.pop()


def seal_muzzle(a: Big, x: float, y: float, mouth: str = "shut", curl: float = 0) -> None:
    """주둥이. 큰 코 밑에 상인다운 팔자수염을 길렀다"""
    if mouth == "wail":
        q = blob(a, x, y + 6, 4.4, 4, [RED[0]])
        a.ell(x, y + 8.4, 3, 1.8, [ROSE[1], ROSE[2]], clip=q)
    for s in (-1, 1):
        a.ell(x + s * 3, y + 1.6, 3.8, 3.2, [IV[2], WHITE], sep=STEEL[2], full=True, bias=0.3)
    if mouth == "blow":
        q = blob(a, x - 2, y + 5.6, 3.4, 3.4, [RED[0]])
        a.ell(x - 1.4, y + 8, 2.4, 1.6, [ROSE[1], ROSE[2]], clip=q)
    # 끝이 말려 올라간 수염. 점으로 찍어야 양쪽이 고르다
    up = {True: STACHE, False: STACHE_DOWN}[curl >= 0]
    a.cv.grid(*a.ip(x - 8, y - (0 if curl < 0 else 1) - (curl > 1)), up, {"k": INK, "h": LACQ[2], "l": LACQ[4]})
    a.cv.grid(*a.ip(x - 2, y - 1.4), ["kkkkk", "kwwkk", ".kkk."], {"k": INK, "w": STEEL[3]})


STACHE = [
    ".kk...........kk.",
    "klk...........klk",
    "khlk..kk.kk..kllk",
    ".khllklhkllklhhk.",
    "..khhhhkkkhhhhk..",
    "...kkkk...kkkk...",
]
STACHE_DOWN = [
    ".................",
    ".................",
    "....kkkk.kkkk....",
    "..kkllhhkllhhkk..",
    ".kllhhkk.kkhhhhk.",
    "klhkk.......kkhhk",
    "khk...........khk",
    ".k.............k.",
]


def seal_flipper(a: Big, pts: Sequence[Pt], r: Sequence[float] = (3, 3.2, 1.8), far: bool = False) -> None:
    part(a, pts, r, HIDE_FAR if far else HIDE)


def seal_tail(a: Big, x: float, y: float, up: float) -> None:
    """부채처럼 벌어진 두 갈래 꼬리지느러미"""
    for s in (0, 1):
        m = part(a, [(x - 4, y + 1), (x + 0.6, y - 4 - up + s * 3), (x + (0.6 if s == 0 else 3.4), y - 10 - up * 1.4 + s * 6)], [3, 2.8, 1.8], HIDE_FAR if s == 0 else HIDE)
        a.line([(x + 1, y - 4 - up + s * 3), (x + 1 + s * 2, y - 9 - up + s * 6)], STEEL[1], m)


def seal(f: int) -> Rig:
    a = Rig(48, 48)
    if f in (0, 1):
        b = f
        seal_tail(a, 42, 40, b * 3)
        shaver(a, 37, 27 + b, -0.9 if b else 0.8, 4)
        m = part(a, [(21, 33 + b), (30, 35 + b * 0.6), (40, 40)], [11, 9.6, 4], HIDE)
        spots(a, m, ((32, 30, 2.6), (38, 35, 2.2), (28, 36, 2), (34, 39, 2.4), (28, 43, 2)))
        # 틀을 등에 멘 끈
        a.line([(29, 25 + b), (27, 32 + b), (29, 43)], TEAL[0], m)
        a.line([(30, 25 + b), (28, 32 + b), (30, 43)], TEAL[2], m)
        k = blob(a, 19, 25.4 + b * 1.6, 11, 10.4, HIDE, bias=0.05)
        spots(a, k, ((28.4, 23 + b, 1.8), (27.6, 29 + b, 1.6)))
        bobble_hat(a, 20, 16.6 + b * 1.6, 5, b * 3)
        face(a, 17.6, 22.6 + b * 1.6, SEAL_BLINK if b else SEAL, SEAL_C)
        seal_muzzle(a, 16.4, 27 + b * 1.6, curl=b * 1.6)
        ice_bowl(a, 8.4, 39 + b * 0.6, 0, 0.74)
        seal_flipper(a, [(21, 38), (17, 42), (11, 42.6)])
    elif f == 2:
        # 숨을 한껏 들이켜 볼이 머리보다 크다
        seal_tail(a, 43, 40, 3)
        shaver(a, 37, 26, 0.5, 8)
        m = part(a, [(25, 33), (33, 35), (41, 40)], [10.6, 9.4, 4], HIDE)
        spots(a, m, ((35, 30, 2.4), (40, 36, 2), (36, 39, 2.4)))
        a.line([(35, 26), (34, 33), (35, 43)], TEAL[0], m)
        a.line([(36, 26), (35, 33), (36, 43)], TEAL[2], m)
        blob(a, 21, 26, 10, 9.6, HIDE)
        k = blob(a, 21, 30.4, 15.4, 8.8, HIDE, bias=0.1)
        for x in (10, 31.4):
            a.ell(x, 31, 3.2, 2.4, [ROSE[2]], clip=k)
        a.ell(21, 22, 8, 5, [STEEL[4], WHITE], bias=0.2)
        bobble_hat(a, 22, 17.4, 8, 1)
        face(a, 19.6, 23, SEAL_PUFF, SEAL_C)
        seal_muzzle(a, 18.6, 28, curl=-1)
        ice_bowl(a, 10, 39.4, 0, 0.7)
        seal_flipper(a, [(24, 39), (19, 42.6), (13, 43)])
    elif f == 3:
        # 가슴을 세우고 목을 쭉 뺀다. 그릇은 옆구리로 비켜 둔다
        seal_tail(a, 43, 39, 4)
        shaver(a, 38, 28, -0.6, 8)
        m = part(a, [(25, 27), (28, 35), (41, 40)], [8.4, 9.4, 4], HIDE)
        spots(a, m, ((34, 32, 2.4), (39, 38, 2), (20, 38, 2.2)))
        a.line([(35, 29), (33, 34), (35, 43)], TEAL[0], m)
        a.line([(36, 29), (34, 34), (36, 43)], TEAL[2], m)
        seal_flipper(a, [(22, 36), (18, 41), (14, 43)])
        k = blob(a, 23, 20.4, 10.4, 9.2, HIDE, bias=0.05)
        spots(a, k, ((32, 18, 1.8), (31, 24, 1.6)))
        bobble_hat(a, 24.6, 13.6, 10, 3)
        face(a, 21, 18.6, SEAL_PUFF, SEAL_C)
        seal_muzzle(a, 18.4, 22.6, "blow", 3)
        ice_bowl(a, 28.6, 38.4, 0, 0.8)
        seal_flipper(a, [(39, 37), (37, 42), (32, 43)])
    else:
        # 빙수를 뒤집어썼다
        seal_tail(a, 43, 40, 6)
        # 날아가는 모자와 뭉치지 않게 손잡이는 뺐다
        shaver(a, 37.4, 29.6, None, 16)
        m = part(a, [(22, 34), (30, 36), (40, 40)], [10.6, 9.4, 4], HIDE)
        spots(a, m, ((33, 32, 2.4), (39, 37, 2), (34, 40, 2.4)))
        blob(a, 18, 28.4, 11.4, 11, HIDE, bias=0.05)
        face(a, 17, 27.4, SEAL_OUCH, SEAL_C)
        seal_muzzle(a, 16, 31, "wail", -4)
        # 머리를 타고 흘러내리는 얼음과 꿀
        q = slab(a, [(5.4, 25), (7, 17), (18, 13.6), (29, 17), (30.6, 26), (28, 23), (25, 25), (22, 20.6), (17, 22), (12, 20.6), (9, 27)], [BLUE[4], STEEL[4], WHITE], 4, bias=0.2)
        a.limb([(20, 15), (26, 18), (26, 23)], [2, 1.7, 1], [RED[2], RED[3]], clip=q)
        a.limb([(12, 15), (9, 19), (8.4, 24)], [1.7, 1.5, 0.9], [RED[2], RED[3]], clip=q)
        a.push(172, (18, 13))
        w = slab(a, [(11, 14), (25, 14), (23, 18.6), (20, 20), (16, 20), (13, 18.6)], BOWL, 3, False, 0.1)
        a.line([(13, 17), (15, 16), (17, 17), (19, 16), (21, 17), (23, 16)], WHITE, w)
        a.pop()
        # 물갈퀴가 벌린 입을 가리지 않게 아래에서 뻗는다
        seal_flipper(a, [(13, 43), (6, 40.4), (3, 34)], (2.6, 2.6, 1.6))
        seal_flipper(a, [(27, 39), (32, 42), (36, 43)], (2.8, 2.6, 1.6))
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(1, 26), (4, 27)], [(1, 31), (3, 31)], [(1, 36), (4, 35)]])
        flake(a, (4, 20))
    elif f == 3:
        breath(a)
    elif f == 4:
        over(a, lambda c: bobble_hat(c, 35.6, 12, 14, -1))
        streak(a, [[(27, 9), (26, 5)], [(30, 5), (29, 2)]])
        star(a, (4, 10))
    return a


def breath(a: Big) -> None:
    """부채꼴로 퍼지는 찬 입김"""
    # 뭉게구름에 외곽선을 두르면 팔로 보인다. 끝이 말린 바람 줄기로 그린다
    for pts, w in (
        ([(11, 26), (7.6, 24.4), (3.6, 21.4), (3, 17), (6.4, 16)], 2.1),
        ([(11, 29), (6, 28.6), (2.4, 29)], 2.2),
        ([(11, 32), (7.6, 33), (3.6, 35), (2.8, 38.4), (5, 40)], 2.1),
    ):
        a.limb(pts, np.interp(np.linspace(0, 1, len(pts)), [0, 0.5, 1], [1.2, w, 0.7]).tolist(), [BLUE[3], BLUE[4], FF[3]], bias=0.05)
    flake(a, (4, 9), (9, 42))


# ================================================================ 나그네쥐
FUR = [FOX[0], FOX[1], FOX[2], FOX[3]]
CREAM = [PAPER[1], PAPER[2], PAPER[3]]
CAP = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
PACK = [RED[0], RED[1], RED[2], RED[3]]
LEM_C = {"k": INK, "w": WHITE, "r": RED[3], "p": ROSE[1], "m": RED[0], "o": FOX[0], "i": IV[2]}

# 앞사람의 뒤통수만 보는 멍한 눈
LEM = [
    ".kkkk.kkkk.",
    "kwwwwkwwwwk",
    "kkkwwkkkwwk",
    "kkkwwkkkwwk",
    ".kkkkkkkkk.",
    "rr.kppk..rr",
    "rr..kk...rr",
    "...kwwk....",
    "....kk.....",
]
LEM_BLINK = [
    "...........",
    "...........",
    ".kkkk.kkkk.",
    "k....k....k",
    "...........",
    "rr.kppk..rr",
    "rr..kk...rr",
    "...kwwk....",
    "....kk.....",
]
LEM_SEEK = [
    ".kkkk.kkkk.",
    "kwwwwkwwwwk",
    "kwwwwkwwwwk",
    "kkkwwkkkwwk",
    ".kkkkkkkkk.",
    "rr.kppk..rr",
    "...kkkkk...",
    "...kmmmk...",
    "....kkk....",
]
# 넘어지면서도 앞만 보는 얼굴
LEM_STIFF = [
    ".kkkk.kkkk.",
    "kwwwwkwwwwk",
    "kwkkwkwkkwk",
    "kwkkwkwkkwk",
    "kwwwwkwwwwk",
    ".kkkk.kkkk.",
    "rr.kppk..rr",
    "rr.......rr",
    "..kkkkkkk..",
    "...kwwk....",
    "....kk.....",
]
LEM_SHUT = [
    "kk.......kk",
    "..kkk.kkk..",
    "....k.k....",
    "..kkk.kkk..",
    "kk.kppk..kk",
    "rrkkkkkkkrr",
    "..kwkwkwk..",
    "..kkkkkkk..",
]


def flag(a: Big, p: Pt, q: Pt, wave: float = 0) -> None:
    """단체 깃발. 글자가 있을 자리에 물결줄만 있다. p는 손잡이, q는 깃대 끝"""
    part(a, [p, q], [0.9, 0.9], [DIRT[2], DIRT[4]])
    x, y = q
    m = slab(a, [(x + 1, y + 0.6), (x + 6, y + 0.6 - wave), (x + 12.6, y + 1.4 + wave), (x + 12.6, y + 8.4 + wave), (x + 6, y + 7.6 - wave), (x + 1, y + 7.6)], [BRASS[2], BRASS[3], P["fire"][4]], 3, False, 0.1)
    a.line([(x + 3, y + 4), (x + 5, y + 3 - wave), (x + 7, y + 5 - wave), (x + 9, y + 3), (x + 11, y + 5 + wave)], BLUE[2], m)
    blob(a, x, y - 0.6, 1.4, 1.4, RED[1:])


def lem_pack(a: Big, x: float, y: float, rot: float = 0) -> None:
    """돌돌 만 돗자리를 얹은 배낭"""
    a.push(rot, (x, y))
    slab(a, [(x - 5, y - 6), (x + 3, y - 6), (x + 5.4, y - 1), (x + 5, y + 6), (x - 5, y + 6)], PACK, 4, bias=0.05)
    slab(a, [(x - 1, y), (x + 4.6, y), (x + 4.4, y + 4.4), (x - 1, y + 4.4)], PACK[1:], 2, False)
    a.px([(x + 2, y + 1)], BRASS[3])
    part(a, [(x - 4, y - 7.4), (x + 3, y - 7.4)], [2.2, 2.2], [BLUE[1], BLUE[2], BLUE[3], BLUE[4]])
    a.ell(x + 3.4, y - 7.4, 1, 1.2, [WHITE])
    a.pop()


def lem_cap(a: Big, x: float, y: float, flap: float = 0) -> None:
    """귀 덮개 모자. (x, y)는 이마 가운데"""
    for s in (-1, 1):
        part(a, [(x + s * 8.4, y - 1), (x + s * (9.6 + flap), y + 3 - flap), (x + s * (9 + flap * 1.6), y + 7.4 - flap * 2)], [2, 2.5, 2], CAP)
        a.limb([(x + s * (9.4 + flap * 1.2), y + 4 - flap), (x + s * (9 + flap * 1.6), y + 6.6 - flap * 2)], [1.1, 1], [IV[2], IV[3]])
    slab(a, [(x - 8.6, y), (x - 7.6, y - 4.6), (x, y - 6.6), (x + 7.6, y - 4.6), (x + 8.6, y)], CAP, 4, bias=0.05)
    # 접어 올린 털 챙
    part(a, [(x - 6.4, y - 1), (x, y - 0.6), (x + 6.4, y - 1)], [2.1] * 3, WOOL, 0.05)


def lemming_body(a: Big, x: float, y: float, rows: Sequence[str], flap: float = 0, squash: float = 0) -> None:
    """(x, y)는 발밑 가운데. 배낭과 팔은 따로 그린다"""
    k = squash
    m = slab(a, [(x, y - 21 + k), (x + 7, y - 19 + k), (x + 9.4, y - 11), (x + 9.4, y - 4), (x + 6, y - 0.8), (x - 6, y - 0.8), (x - 9.4, y - 4), (x - 9.4, y - 11), (x - 7, y - 19 + k)], FUR, 7)
    # 등 쪽의 검은 털과 밝은 배
    a.ell(x + 11, y - 8, 4.4, 9, [HAIR[0], HAIR[1]], clip=m)
    a.ell(x - 1.6, y - 1, 6.4, 4.4, CREAM, clip=m, bias=0.1)
    # 흰 주둥이가 있어야 뻐드렁니와 코가 털빛에 묻히지 않는다
    a.ell(x - 1.6, y - 8 + k, 4.6, 3.2, CREAM[1:], clip=m, bias=0.2)
    face(a, x - 1.6, y - 10.6 + k, rows, LEM_C)
    lem_cap(a, x - 0.4, y - 17 + k, flap)


def paw(a: Big, x: float, y: float) -> None:
    blob(a, x, y, 1.8, 1.7, CREAM)


def lem_foot(a: Big, x: float, y: float) -> None:
    part(a, [(x + 1, y), (x - 2.6, y + 0.2)], [1.5, 1.4], CREAM)


def lemming(f: int) -> Rig:
    a = Rig(48, 48)
    if f in (0, 1):
        b = f
        blob(a, 36, 41, 2.8, 2.6, [HAIR[0], HAIR[1], HAIR[2]])
        lem_pack(a, 35, 33 + b * 1.6)
        # 제자리걸음을 하는 발
        lem_foot(a, 21 - b, 43 - (1.6 if b else 0))
        lem_foot(a, 31, 43 - (0 if b else 1.6))
        lemming_body(a, 26, 42.4, LEM_BLINK if b else LEM, b * 1.6, b)
        flag(a, (12, 41), (9.6, 7 + b * 2), b * 1.4 - 0.4)
        # 팔은 배 앞에 낮게 둔다. 뺨을 가리면 얼굴이 뭉개진다
        part(a, [(20, 39.4 + b * 0.6), (16, 40.4 + b * 0.6), (12.4, 37.4 + b)], [1.8, 1.7, 1.5], FUR)
        paw(a, 11.6, 36.4 + b)
    elif f == 2:
        # 까치발로 앞사람의 어깨를 더듬는다
        blob(a, 38, 40, 2.8, 2.6, [HAIR[0], HAIR[1], HAIR[2]])
        lem_pack(a, 37, 32, 6)
        # 깃발은 배낭에 꽂아 두 손을 비웠다
        flag(a, (39, 26), (31.6, 6), 0.6)
        lem_foot(a, 24, 43)
        lem_foot(a, 32, 43)
        lemming_body(a, 28, 42.6, LEM_SEEK, 1, -0.6)
        for y in (30.6, 35.6):
            part(a, [(21, y + 1.6), (14, y + 1), (8, y - 0.6)], [2.1, 1.9, 1.6], FUR)
            for d in (150, 185, 220):
                part(a, [(6.6, y - 0.6), polar((6.6, y - 0.6), d, 2.6)], [1, 0.8], CREAM)
            paw(a, 7, y - 0.6)
    elif f == 3:
        # 눈을 질끈 감고 온몸을 던진다
        flag(a, (35, 22), (29.4, 4), 0.8)
        a.push(-62, (24, 30), (0, 0))
        lem_pack(a, 33.4, 32)
        blob(a, 33, 41, 2.8, 2.6, [HAIR[0], HAIR[1], HAIR[2]])
        for x in (20, 28):
            part(a, [(x, 40), (x, 45), (x - 1, 48)], [2, 1.7, 1.7], CREAM)
        m = slab(a, [(24, 20), (31, 22), (33.4, 31), (33, 38), (29, 42.4), (19, 42.4), (15, 38), (14.6, 31), (17, 22)], FUR, 7)
        a.ell(35, 33, 4.4, 9, [HAIR[0], HAIR[1]], clip=m)
        a.ell(19, 36, 5, 7, CREAM, clip=m, bias=0.1)
        for x in (16, 27):
            part(a, [(x, 30), (x - 3, 22), (x - 4, 14)], [2, 1.9, 1.6], FUR)
            blob(a, x - 4, 12.6, 1.9, 1.9, CREAM)
        a.pop()
        lem_cap(a, 14.6, 19.6, 3)
        k = a.ell(13.6, 25, 9, 7.6, FUR, sep=INK, full=True, bias=0.3)
        a.ell(11, 28.6, 5.6, 4.2, CREAM[1:], clip=k, bias=0.2)
        face(a, 12, 25.6, LEM_SHUT, LEM_C)
        part(a, [(7, 19), (14, 18), (21, 19)], [2.1] * 3, WOOL, 0.05)
    else:
        # 선 자세 그대로 널빤지처럼 넘어간다
        lem_pack(a, 31.4, 24)
        for x in (18.6, 26):
            part(a, [(x, 36), (x, 41.6)], [2.4, 2.1], FUR)
            part(a, [(x + 1, 43.6), (x - 2.6, 43.6)], [1.6, 1.6], CREAM)
        m = slab(a, [(23, 8), (30, 11), (31, 20), (31, 34), (28, 38), (17, 38), (14.4, 34), (14.4, 20), (16, 11)], FUR, 6)
        a.ell(33, 28, 4, 11, [HAIR[0], HAIR[1]], clip=m)
        a.ell(20, 31, 5, 7, CREAM, clip=m, bias=0.1)
        face(a, 21.4, 19, LEM_STIFF, LEM_C)
        lem_cap(a, 22.4, 11.4)
        for x in (14, 30.6):
            part(a, [(x, 25), (x, 29), (x, 33)], [1.8, 1.7, 1.6], FUR)
            paw(a, x, 34.4)
        # 90도로 눕혀야 얼굴의 점이 뭉개지지 않는다
        lying = a.cv.im.transpose(Image.Transpose.ROTATE_270)
        a = Rig(48, 48)
        low = int(np.nonzero(np.array(lying)[:, :, 3])[0].max())
        a.cv.paste(lying, 1, 44 - low)
        over(a, lambda c: flag(c, (12, 21), (21, 5), 1))
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(1, 27), (3, 28)], [(1, 38), (3, 37)], [(20, 44), (17, 42)]])
    elif f == 3:
        streak(a, [[(8, 39), (16, 41)], [(12, 43), (22, 44)], [(1, 37), (3, 38)]])
    elif f == 4:
        streak(a, [[(37, 8), (42, 12), (45, 18)], [(38, 14), (41, 18)], [(3, 24), (6, 22)]])
        star(a, (8, 14))
    return a


# ================================================================ 순록
DEER = [ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
DEER_FAR = [ROCK[1], ROCK[2], ROCK[3]]
MANE = [IV[2], IV[3], WHITE]
HORN = [DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
HORN_FAR = [DIRT[1], DIRT[2], DIRT[3]]
RUG = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
# 굵은 코도 붉은 갈색이라 귀마개까지 붉으면 코가 셋으로 보인다
MUFF = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
GLOVE = [RED[1], RED[2], RED[3]]
DEER_C = {"k": INK, "w": WHITE, "l": IV[2]}

# 흰자가 다 드러난 겁먹은 눈
STAG = [
    "...kk.kk...",
    ".kk.....kk.",
    "...........",
    ".kkkk.kkkk.",
    "kwwwwkwwwwk",
    "kwkkwkwkkwk",
    "kwkkwkwkkwk",
    "kwwwwkwwwwk",
    ".kkkk.kkkk.",
]
STAG_BLINK = [
    "...kk.kk...",
    ".kk.....kk.",
    "...........",
    ".kkkk.kkkk.",
    "kllllkllllk",
    "kllllkllllk",
    "kkkkkkkkkkk",
    ".kkkk.kkkk.",
    "...........",
]
STAG_ALERT = [
    ".kkkk.kkkk.",
    "kwwwwkwwwwk",
    "kwwwwkwwwwk",
    "kwwkwkwwkwk",
    "kwwwwkwwwwk",
    "kwwwwkwwwwk",
    ".kkkk.kkkk.",
]
STAG_RUN = [
    ".kkkk.kkkk.",
    "kkkllklllkk",
    "kllkkkkkllk",
    "kkkllklllkk",
    ".kkkk.kkkk.",
]


def palm(a: Big, x: float, y: float, s: int, k: float, rot: float, far: bool = False) -> None:
    """주걱처럼 넓은 뿔. (x, y)는 뿌리, s는 벌어지는 쪽"""
    a.push(rot, (x, y))
    pts = ((-1.2, 0), (1.6, 0), (5, -2.6), (9.6, -4), (14.6, -4.4), (12.4, -7), (16, -11), (12, -10.6), (11.6, -15.4), (8.4, -12), (5.6, -16), (4.8, -11), (1.4, -13), (1.8, -7.6), (-1, -4))
    slab(a, [(x + s * u * k, y + v * k) for u, v in pts], HORN_FAR if far else HORN, 4, False, 0.06)
    # 이마 앞으로 뻗은 가지
    part(a, [(x, y - 2 * k), (x - s * 3 * k, y - 5 * k), (x - s * 3 * k, y - 8 * k)], [1.4, 1.2, 0.7], HORN_FAR if far else HORN)
    a.pop()


def peg(a: Big, x: float, y: float) -> None:
    """빨래집게"""
    a.cv.grid(*a.ip(x - 1.5, y - 2), ["kkkk", "kyok", "kyok", "kwwk", "kyok", "kkkk"], {"k": INK, "y": PAPER[3], "o": PAPER[1], "w": STEEL[3]})


def muffs(a: Big, x: float, y: float, rot: float = 0) -> None:
    """귀마개. (x, y)는 집게에 집힌 띠의 꼭대기"""
    a.push(rot, (x, y))
    part(a, [(x - 3, y + 5), (x - 2.6, y + 1.4), (x, y), (x + 2.6, y + 1.4), (x + 3, y + 5)], [0.8] * 5, STEEL[2:4])
    for s in (-1, 1):
        blob(a, x + s * 3.2, y + 6.4, 2.6, 2.8, MUFF)
    a.pop()


def bell(a: Big, x: float, y: float) -> None:
    blob(a, x, y, 4, 4, BRASS)
    a.line([(x - 3, y + 1), (x + 3, y + 1)], BRASS[0])
    a.stamp(x, y + 2, [(0, 0), (0, 1), (-1, 0)], INK)


def deer_leg(a: Big, pts: Sequence[Pt], far: bool = False, toe: Pt = (-0.8, 1.8)) -> None:
    part(a, pts, [2.9, 2, 1.7][: len(pts)], DEER_FAR if far else DEER)
    x, y = pts[-1]
    part(a, [(x, y), (x + toe[0], y + toe[1])], [2, 2.4], [HAIR[0], HAIR[1]] if far else [HAIR[0], HAIR[1], HAIR[2]])


def ruff(a: Big, pts: Sequence[Pt], drop: float = 1) -> None:
    """목을 두른 흰 갈기. 끝이 들쭉날쭉하다"""
    m = slab(a, pts, MANE, 6)
    n = len(pts)
    cx, cy = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    for i in range(0, n, 1):
        x, y = pts[i]
        if y > cy:
            part(a, [(cx + (x - cx) * 0.6, cy + (y - cy) * 0.6), (x, y), (x - 0.6, y + 2.4 * drop)], [2.2, 1.8, 0.6], MANE)
    for u, v in ((-2, -1), (2, 1), (-1, 4)):
        a.line([(cx + u, cy + v), (cx + u - 1, cy + v + 3)], IV[1], m)


def deer_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, ear: float = 0, mouth: str = "shut", horn: float = 0, plow: bool = False) -> None:
    """(x, y)는 이마 가운데. ear는 귀가 선 정도, horn은 뿔이 뒤로 누운 각도. plow면 두 뿔을 앞으로 눕혀 가래처럼 민다"""
    a.push(rot, (x, y))
    if plow:
        palm(a, x + 1, y - 7, 1, 0.9, -84, True)
    else:
        palm(a, x - 3, y - 5, -1, 0.82, horn, True)
        palm(a, x + 4, y - 5, 1, 0.98, horn)
    for s in (1,) if plow else (-1, 1):
        part(a, [(x + s * 6, y - 2), (x + s * (10 - ear * 2), y - 2 - ear * 5), (x + s * (13 - ear * 4), y + 1 - ear * 9)], [1.6, 2, 0.7], DEER_FAR if s < 0 else DEER)
    blob(a, x, y, 7.4, 6.8, DEER, bias=0.05)
    if mouth == "yell":
        q = blob(a, x - 3.4, y + 11, 4.8, 4.6, [RED[0]])
        a.ell(x - 3.4, y + 14, 3.4, 1.8, [ROSE[2]], clip=q)
    a.limb([(x - 1, y + 2), (x - 4, y + 6)], [5.4, 5], DEER)
    blob(a, x - 4, y + 7.4, 6, 4, [IV[1], IV[2], IV[3]], bias=0.05)
    # 굵은 코
    n = blob(a, x - 6.6, y + 5, 3.6, 2.8, [LACQ[1], LACQ[2], LACQ[3], LACQ[4]])
    a.stamp(x - 8, y + 4, [(0, 0), (1, 0)], WHITE)
    paint(a, n & (a.yy > a.at(x, y + 6.4)[1]), LACQ[1])
    if mouth == "shut":
        a.stamp(x - 5, y + 9.4, [(0, 0), (1, 1), (2, 0), (3, 1), (4, 0)], INK)
    q = a.at(x - 1, y - 0.4)
    if plow:
        palm(a, x - 2, y - 4, -1, 0.94, -34)
    a.pop()
    face(a, *q, rows, DEER_C)


def rug(a: Big, x: float, y: float, rot: float = 0) -> None:
    """눈송이를 짜 넣은 등 담요"""
    a.push(rot, (x, y))
    m = slab(a, [(x - 5, y - 5.6), (x + 5, y - 5.6), (x + 6, y + 4), (x - 6, y + 4)], RUG, 4, False, 0.05)
    a.stamp(x, y - 1, [(0, -2), (0, 2), (-2, 0), (2, 0), (-1, -1), (1, -1), (-1, 1), (1, 1)], WHITE)
    for u in range(-5, 7, 2):
        a.line([(x + u, y + 3), (x + u, y + 4)], BRASS[3], m)
    a.pop()


def reindeer(f: int) -> Rig:
    a = Rig(48, 48)
    if f in (0, 1):
        b = f
        # 무릎이 맞닿게 떠는 다리
        deer_leg(a, [(29, 32), (30, 38), (27.6 - b, 42)], True)
        deer_leg(a, [(37, 32), (36, 38), (34.6 + b, 42)], True)
        part(a, [(43, 25 + b), (46, 24 - b * 2)], [2.4, 1.6], WOOL)
        part(a, [(27, 29 + b), (33, 29.6 + b), (39, 29 + b * 0.6)], [6, 5.6, 5.8], DEER)
        rug(a, 35, 28 + b, 2)
        deer_leg(a, [(24, 33), (22.4, 38), (20 + b, 42)])
        deer_leg(a, [(41, 32), (39.6, 37.6), (42 - b, 42)])
        ruff(a, [(17, 22 + b), (25, 19 + b), (29, 24 + b), (28, 30 + b), (22, 33 + b), (16, 31 + b), (14, 26 + b)])
        deer_head(a, 18, 19 + b * 1.4, STAG_BLINK if b else STAG, 0, 0.1 - b * 0.5)
        part(a, [(14, 31 + b), (20, 33 + b), (28, 31 + b)], [1.2] * 3, RED[1:])
        bell(a, 17, 34.4 + b)
        muffs(a, 5.4 + b * 0.4, 12 + b, b * -16)
        peg(a, 5.8, 10 + b)
        mitten(a, 35.4 - b, 17.6 + b, b * 26, GLOVE)
        peg(a, 34, 11.6 + b)
    elif f == 2:
        # 작은 소리에 귀가 서고 앞발이 들린다
        deer_leg(a, [(37, 35), (40, 39), (38, 42)], True)
        part(a, [(45, 31), (46.6, 27)], [2, 1.4], WOOL)
        part(a, [(28, 28), (34, 32), (39, 34)], [6.2, 6.2, 6.4], DEER)
        rug(a, 35.6, 30, 28)
        deer_leg(a, [(26, 31), (19, 32), (18, 37)], True, (0.4, 2))
        deer_leg(a, [(41, 37), (44, 40), (43.6, 42)])
        ruff(a, [(18, 22), (26, 19), (30, 24), (29, 31), (24, 35), (18, 33), (15, 28)])
        deer_leg(a, [(26, 34), (17, 38), (11, 35)], False, (-1.4, 1.6))
        deer_head(a, 20, 19.4, STAG_ALERT, 6, 1.1, horn=8)
        part(a, [(16, 32), (21, 34), (28, 31)], [1.2] * 3, RED[1:])
        bell(a, 21, 37)
        muffs(a, 7.4, 11, 18)
        peg(a, 7.4, 9.4)
        mitten(a, 40, 18, -24, GLOVE)
        peg(a, 38, 12.6)
    elif f == 3:
        # 고개를 처박고 내달린다. 눈은 감았다
        deer_leg(a, [(29, 32), (19, 38), (10, 39.4)], True, (-2, 0.6))
        deer_leg(a, [(40, 30), (44, 34), (45, 38)], True, (0.4, 2))
        part(a, [(43, 23), (46, 20)], [2.2, 1.4], WOOL)
        part(a, [(30, 28), (36, 28), (40, 27)], [6, 5.8, 5.8], DEER)
        rug(a, 37, 26, -6)
        deer_leg(a, [(29, 33), (26, 39), (21, 42)], False, (-1.6, 1.4))
        deer_leg(a, [(41, 30), (39, 36), (43, 41)], False, (0.8, 2))
        ruff(a, [(20, 23), (28, 20), (33, 25), (32, 31), (26, 35), (20, 33), (18, 28)])
        # 뿔을 앞으로 눕혀 가래처럼 민다
        part(a, [(22, 35), (27, 35), (33, 30)], [1.2] * 3, RED[1:])
        bell(a, 31, 36)
        deer_head(a, 24, 28, STAG_RUN, -6, -0.4, plow=True)
        # 집게에 매달린 장갑이 바람에 뒤로 날린다
        mitten(a, 30, 12.6, -74, GLOVE)
        peg(a, 24.6, 12)
    else:
        # 네 발이 다 뜨게 놀란다
        deer_leg(a, [(28, 30), (20, 35), (8, 36)], True, (-2, -0.6))
        deer_leg(a, [(39, 26), (43, 28), (44.6, 33)], True, (0.6, 2))
        part(a, [(43, 19), (45, 14)], [2.2, 1.4], WOOL)
        part(a, [(29, 25), (35, 25), (40, 23)], [6, 5.8, 5.6], DEER)
        rug(a, 36, 22, -10)
        deer_leg(a, [(29, 31), (23, 38), (15, 41)], False, (-2, 0.6))
        deer_leg(a, [(39, 27), (38, 34), (41, 39)], False, (1, 2))
        ruff(a, [(22, 19), (29, 17), (32, 21), (32, 27), (28, 31), (22, 28), (19, 24)], 1.2)
        deer_head(a, 20, 18.6, STAG_ALERT, 4, 0.7, "yell", 2)
        part(a, [(23, 29), (27, 30), (32, 26)], [1.2] * 3, RED[1:])
        bell(a, 29, 34)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(44, 20), (46, 17)], [(42, 8), (45, 6)], [(2, 24), (5, 25)], [(4, 30), (6, 29)]])
    elif f == 3:
        streak(a, [[(40, 14), (46, 13)], [(38, 18), (45, 17)], [(30, 44), (36, 44)]])
        snowpuff(a, ((45, 42, 1.8), (33, 42.6, 2)))
    elif f == 4:
        over(a, lambda c: mitten(c, 30, 41.6, 84, GLOVE))
        over(a, lambda c: muffs(c, 41, 3, 20))
        sweat(a, 1, 22)
        streak(a, [[(18, 43), (21, 41)], [(36, 44), (41, 44)]])
    return a


# ================================================================ 매머드
KW, KH, KFOOT = 176, 144, 141
COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "buried")
SHAG = [LACQ[0], DIRT[0], DIRT[1], SKIN[0], SKIN[1]]
SHAG_FAR = [ROCK[0], LACQ[0], DIRT[0], DIRT[1]]
TUSK = [PAPER[1], PAPER[3], IV[3], WHITE]
TUSK_FAR = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
DRIFT = [NIGHT[4], BLUE[4], STEEL[4], WHITE]
ICE = [BLUE[3], BLUE[4], FF[3], WHITE]
HOOP = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]


@dataclass(frozen=True)
class Foot:
    at: Pt
    rot: float = 0
    lift: bool = False  # 땅에서 뗀 발은 설피를 매단 채 들린다


@dataclass(frozen=True)
class Pose:
    body: tuple[float, Pt] = (0, (0, 0))
    head: tuple[float, Pt] = (0, (60, 62))
    trunk: tuple[Pt, ...] = ((-14, 12), (-23, 28), (-26, 46), (-24, 60), (-32, 69), (-41, 63))
    mouth: float = 0  # 아래턱이 벌어진 정도
    eye: str = "drowsy"
    brow: float = 0  # 앞머리가 위로 걷힌 높이
    # 가까운 앞발, 먼 앞발, 가까운 뒷발, 먼 뒷발
    feet: tuple[Foot, Foot, Foot, Foot] = (Foot((82, 128)), Foot((56, 126)), Foot((148, 128)), Foot((124, 126)))
    ear: float = 0
    man: str = "calm"
    man_at: tuple[float, Pt] = (0, (0, 0))
    tail: float = 0


def shag(a: Rig, m: np.ndarray, ramp: Ramp, r: float, seed: int, ln: float = 11, w: float = 3.4, gap: tuple[float, float] = (8, 7), hang: int = 0, sway: float = 0, bias: float = 0) -> np.ndarray:
    """긴 털로 덮인 덩어리. 먼저 둥글게 부풀려 명암을 정하고, 그 명암을 따라 털 뭉치를 아래에서 위로 겹쳐 얹는다.
    hang은 털이 아랫단 밖으로 늘어지는 길이"""
    a.puff(m, ramp, r, sep=INK, full=True, bias=bias)
    px = np.array(a.cv.im)
    tone = np.zeros(m.shape, int)
    for i, c in enumerate(ramp):
        tone[(px == rgba(c)).all(-1)] = i
    clip = m.copy()
    for k in range(1, hang + 1):
        clip[k:] |= m[:-k]
    keep = a.stack, a.ang
    a.stack, a.ang = [], 0.0
    ys, xs = np.nonzero(m)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    rng = random.Random(seed)
    spots = []
    for j in range(int((y1 - y0) / gap[1]) + 1):
        for i in range(int((x1 - x0) / gap[0]) + 2):
            u = x0 + (i + (j % 2) * 0.5 - 0.25) * gap[0] + rng.uniform(-1, 1)
            v = y0 + j * gap[1] + rng.uniform(-1.4, 1.4)
            spots.append((u, v, rng.uniform(-1.6, 1.6), rng.uniform(0.85, 1.25)))
    whole = m.copy()
    top = len(ramp) - 1
    for u, v, bend, k in reversed(spots):
        x, y = int(round(u)), int(round(v))
        if not (0 <= x < a.w and 0 <= y < a.h and m[y, x]):
            continue
        t = int(tone[y, x])
        # 굽은 등을 따라 바깥쪽 털은 바깥으로 눕는다
        lean = (u - (x0 + x1) / 2) / (x1 - x0) * 5 + bend + sway
        # 아랫단에서는 끝이 저마다 다른 높이에서 끝나야 가위로 자른 듯 보이지 않는다
        low = float(np.nonzero(m[:, x])[0].max())
        fall = min(ln * k, max(4, low - v + hang * (0.55 + bend * 0.27)))
        whole |= a.limb([(u, v), (u + lean * 0.3, v + fall * 0.55), (u + lean, v + fall)], [w, w * 0.95, 0.5], [ramp[t], ramp[min(top, t + 1)]], sep=ramp[max(0, t - 1)], full=True, bias=-0.5, clip=clip)
    a._sep(whole, INK, True)
    a.stack, a.ang = keep
    return whole


def icicle(a: Rig, x: float, y: float, ln: float, w: float = 2.2) -> None:
    """고드름. 몸이 기울어도 언제나 아래로 자란다"""
    p = a.at(x, y)
    keep = a.stack, a.ang
    a.stack, a.ang = [], 0.0
    x, y = p
    part(a, [(x, y), (x, y + ln * 0.5), (x, y + ln)], [w, w * 0.8, 0.5], ICE, 0.1)
    a.line([(x - w * 0.4, y), (x - w * 0.4, y + ln * 0.45)], WHITE)
    a.stack, a.ang = keep


def snowshoe(a: Rig, x: float, y: float, far: bool = False) -> None:
    """설피. 휜 나무테에 새끼를 얽었다. (x, y)는 발바닥 가운데"""
    hoop, web_ = (HOOP[:3], PAPER[0]) if far else (HOOP, PAPER[2])
    a.ell(x - 3, y, 19, 5, [ROCK[0]], sep=INK, full=True)
    for u in range(-20, 16, 5):
        a.line([(x + u, y - 5), (x + u + 6, y + 4)], web_, a._alpha() & (((a.xx - a.at(x - 3, y)[0]) / 18) ** 2 + ((a.yy - a.at(x - 3, y)[1]) / 4.4) ** 2 < 1))
        a.line([(x + u + 6, y - 5), (x + u, y + 4)], web_, a._alpha() & (((a.xx - a.at(x - 3, y)[0]) / 18) ** 2 + ((a.yy - a.at(x - 3, y)[1]) / 4.4) ** 2 < 1))
    part(a, [polar_oval(x - 3, y, 18.4, 4.2, t) for t in range(180, 361, 15)], [1.7] * 13, hoop)
    part(a, [polar_oval(x - 3, y, 18.4, 4.2, t) for t in range(0, 181, 15)], [1.5] * 13, hoop)


def polar_oval(x: float, y: float, rx: float, ry: float, deg: float) -> Pt:
    t = math.radians(deg)
    return x + math.cos(t) * rx, y - math.sin(t) * ry


def mam_leg(a: Rig, hip: Pt, f: Foot, far: bool, seed: int) -> None:
    ramp = SHAG_FAR if far else SHAG
    x, y = f.at
    a.push(f.rot, (x, y))
    snowshoe(a, x, y + 7.6, far)
    a.pop()
    hx, hy = hip
    q = (hx + (x - hx) * 0.55 + (3 if f.lift else 0), hy + (y - hy) * 0.55)
    top = polar((x, y), 90 - f.rot, 13.6)
    leg = along(a, [hip, q, top], [14, 12.4, 11.4])[0]
    a.push(f.rot, (x, y))
    sole = a.shape([(x - 11, y - 8), (x + 11, y - 8), (x + 13, y + 4), (x + 10, y + 7.6), (x - 12, y + 7.6), (x - 15, y + 4)])
    pad = a.puff(sole, [ROCK[0], ROCK[1], ROCK[2]] if far else [ROCK[1], ROCK[2], ROCK[3], ROCK[4]], 6, sep=INK, full=True)
    # 발톱이 희고 끈이 붉으면 잇몸과 이빨로 보인다. 발톱은 누렇고 작게, 끈은 새끼줄 빛으로 칠한다
    for u in (-11.4, -5, 1.4):
        a.ell(x + u, y + 6.4, 2.3, 2.4, PAPER[:2] if far else PAPER[1:], sep=INK, full=True, clip=pad)
    # 설피를 발에 동여맨 새끼줄
    cord = PAPER[:2] if far else PAPER[:3]
    part(a, [(x - 14, y - 0.4), (x, y + 0.8), (x + 12.6, y - 0.4)], [1.3] * 3, cord)
    part(a, [(x + 7.6, y), (x + 9, y + 7)], [1.2, 1.2], cord)
    a.pop()
    shag(a, leg, ramp, 11, seed, 13, 2.8, (6, 8), 3)


def snowman(a: Rig, x: float, y: float, kind: str) -> None:
    """등에 탄 작은 눈사람. (x, y)는 엉덩이 자리. 주인보다 먼저 잠이 깼다"""
    arms = {"calm": ((-15, -14), (15, -16)), "up": ((-13, -24), (14, -25)), "hold": ((-14, -5), (14, -5)), "gone": ((-14, -23), (14, -24))}[kind]
    for i, (u, v) in enumerate(arms):
        s = -1 if i == 0 else 1
        part(a, [(x + s * 7, y - 9), (x + u, y + v)], [1.1, 0.9], DIRT[:3])
        part(a, [(x + u - s * 3, y + v + (3 if v < -10 else 0)), (x + u + s * 1.6, y + v + 1.6 * (1 if v < -10 else -2))], [0.9, 0.7], DIRT[:3])
    blob(a, x, y - 7, 10.4, 9.4, DRIFT, bias=0.05)
    a.stamp(x - 2, y - 9, [(0, 0), (1, 0), (0, 1), (1, 1)], INK)
    a.stamp(x - 2, y - 5, [(0, 0), (1, 0), (0, 1), (1, 1)], INK)
    if kind != "gone":
        snow_head(a, x - 0.6, y - 20, "yell" if kind == "up" else "smile")


def snow_head(a: Rig, x: float, y: float, mood: str, rot: float = 0) -> None:
    a.push(rot, (x, y))
    blob(a, x, y, 8.6, 8, DRIFT, bias=0.1)
    # 뒤로 삐딱하게 얹은 양철 양동이. 손잡이가 턱까지 늘어졌다
    a.push(14, (x + 1, y - 6))
    slab(a, [(x - 5.4, y - 6), (x - 3.8, y - 13.4), (x + 5.4, y - 13.4), (x + 7.4, y - 6)], STEEL[:4], 4, False, 0.05)
    part(a, [(x - 6, y - 6), (x + 8, y - 6)], [1.4, 1.4], STEEL[1:])
    a.line([(x - 3, y - 11), (x + 5, y - 11)], STEEL[4])
    a.pop()
    q = a.at(x - 1.6, y + 1.4)
    a.pop()
    rows = {
        "smile": ["kk....kk", "kk....kk", "........", "........", "k......k", ".kk..kk.", "...kk..."],
        "yell": ["kk....kk", "kk....kk", "........", "........", "...kkk..", "...kkk..", "...kkk.."],
        "dizzy": ["k.k..k.k", ".k....k.", "k.k..k.k", "........", "..kkkk..", ".k....k."],
    }[mood]
    # q는 이미 옮긴 자리라 겹쳐 쌓은 자세를 잠시 걷는다
    keep = a.stack, a.ang
    a.stack, a.ang = [], 0.0
    face(a, q[0], q[1] - 0.6, rows, {"k": INK})
    a.stack, a.ang = keep
    a.push(rot, (x, y))
    part(a, [(x - 2, y + 2), (x - 5, y + 2.4), (x - 9, y + 3)], [1.7, 1.3, 0.5], [FOX[1], FOX[2], P["fire"][2]])
    a.pop()


BACK = ((72, 50), (84, 42), (100, 39), (116, 41), (134, 47), (150, 56), (161, 68), (166, 82), (165, 98), (158, 108), (124, 110), (84, 109), (62, 98), (58, 74))


def mam_body(a: Rig, d: Pose) -> None:
    m = a.shape(BACK)
    # 뭉치가 짧고 고르면 비늘로 보인다. 앞머리처럼 굵고 길게 늘어뜨린다
    shag(a, m, SHAG, 26, 7, 32, 4.2, (7.2, 16), 14)
    for x, ln in ((93, 12), (101, 7), (111, 13), (119, 8), (133, 10), (160, 9)):
        icicle(a, x, 112 + (x % 3), ln)
    # 등에 소복이 쌓인 눈. 아랫단이 볼록볼록 흘러내린다
    top = [(80, 44), (90, 37), (102, 34), (118, 36), (136, 41.6), (152, 51), (163, 63)]
    low = [(166, 74), (160, 74), (157, 65), (150, 69), (146, 58), (138, 61), (133, 51), (125, 57), (120, 48), (110, 54), (103, 47), (96, 51), (90, 46), (82, 51)]
    s = slab(a, [*top, *low], DRIFT, 6, bias=0.12)
    for x, y in ((98, 40), (131, 45), (143, 52), (88, 42)):
        a.line([(x, y), (x + 3, y)], BLUE[4], s)
    deg, off = d.man_at
    a.push(deg, (116, 42), off)
    snowman(a, 116, 40.6, d.man)
    a.pop()


def mam_tusk(a: Rig, far: bool) -> None:
    if far:
        pts, rr = [(-19, 14), (-29, 30), (-43, 35), (-54, 27), (-56, 13), (-50, 4)], [5, 4.8, 4.4, 3.8, 2.8, 0.8]
    else:
        pts, rr = [(0, 18), (-7, 34), (-23, 43), (-39, 38), (-46, 23), (-41, 9)], [6.4, 6.2, 5.6, 4.8, 3.6, 0.9]
    m = part(a, pts, rr, TUSK_FAR if far else TUSK, 0.04)
    s = spline(pts, 20)
    for i in (14, 22, 30):
        # 자란 결
        (x0, y0), (x1, y1) = s[i - 2], s[i + 2]
        n = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / n, (x1 - x0) / n
        x, y = s[i]
        a.line([(x - nx * 1, y - ny * 1), (x + nx * 6, y + ny * 6)], PAPER[0] if far else PAPER[1], m)
    # 뿌리를 덮은 털
    x, y = pts[0]
    for u in (-5, 5, 0):
        a.limb([(x + u, y - 6), (x + u * 1.1, y), (x + u * 1.2, y + 5)], [3, 3, 0.7], SHAG_FAR[1:] if far else SHAG[1:4], sep=SHAG[0], full=True)


def mam_trunk(a: Rig, pts: Sequence[Pt]) -> None:
    rr = np.interp(np.linspace(0, 1, len(pts)), [0, 0.3, 0.7, 1], [11, 9.4, 6.8, 5]).tolist()
    m = part(a, pts, rr, SHAG, -0.04)
    s = spline(pts, 24)
    n = len(s)
    acc = 0.0
    for i in range(2, n - 3):
        acc += math.hypot(*(s[i] - s[i - 1]))
        if acc < 5.4 or i < n * 0.12:
            continue
        acc = 0
        x, y = s[i]
        dx, dy = s[i + 1] - s[i - 1]
        ln = math.hypot(dx, dy) or 1
        ux, uy = dx / ln, dy / ln
        r = float(np.interp(i / n, np.linspace(0, 1, len(rr)), rr))
        # 코를 가로지르는 주름. 앞쪽 절반만 새긴다
        a.tone(a.wedge([(x - uy * r, y + ux * r), (x + ux * 1.2, y + uy * 1.2), (x + uy * r * 0.5, y - ux * r * 0.5)], 0.8, 0.4) & m, SHAG, -1)
    # 콧구멍과 손가락 같은 코끝
    (x, y), (px_, py_) = pts[-1], s[-6]
    n = math.hypot(x - px_, y - py_) or 1
    ux, uy = (x - px_) / n, (y - py_) / n
    a.ell(x + ux * 2.4, y + uy * 2.4, 3.6, 3, [ROSE[0], ROSE[1]], sep=INK, full=True)
    a.ell(x + ux * 3, y + uy * 3, 1.5, 1.4, [INK])


def mam_eye(a: Rig, x: float, y: float, r: float, kind: str, s: int) -> None:
    """앞머리 밑으로 보이는 눈. s는 바깥쪽"""
    if kind == "shut":
        for d in (0, 1):
            a.line([(x - r, y + d), (x - r * 0.4, y + 2 + d), (x + r * 0.4, y + 2 + d), (x + r, y + d)], INK)
        return
    if kind == "ouch":
        # 기운 머리 위에서 얇은 선 두 줄을 겹치면 사이가 벌어져 점선이 된다
        for v in (-4, 5):
            a.limb([(x + s * r, y + v), (x - s * r * 0.7, y + 0.6)], [1.1, 1.2], [INK])
        return
    m = a.ell(x, y, r, r, [IV[2], IV[3], WHITE], sep=INK, full=True, bias=0.3)
    a.ell(x - 1.6, y + (2 if kind == "drowsy" else 0.6), r * 0.62, r * 0.66, [BRASS[1], BRASS[2]], clip=m)
    a.ell(x - 1.8, y + (2 if kind == "drowsy" else 0.6), r * 0.4, r * 0.46, [INK], clip=m)
    a.stamp(x - 3, y + (1 if kind == "drowsy" else -1), [(0, 0)], WHITE)
    qx, qy = a.at(x, y)
    if kind == "drowsy":
        # 무겁게 내려온 눈꺼풀
        paint(a, m & (a.yy < qy + 0.4), SKIN[2])
        paint(a, m & (np.abs(a.yy - qy - 0.8) < 0.7), INK)
    elif kind == "mean":
        cut = qy - r * 0.35 - (a.xx - qx) * 0.45 * s
        paint(a, m & (a.yy < cut), SKIN[1])
        paint(a, m & (np.abs(a.yy - cut) < 0.8), INK)


def mam_head(a: Rig, d: Pose) -> None:
    deg, c = d.head
    a.push(deg, (0, 0), c)
    mam_tusk(a, True)
    # 벌어진 아래턱
    if d.mouth:
        # 상아에 가리지 않게 상아 위아래로 입 속과 턱이 넘친다
        k = d.mouth
        slab(a, [(-30, 14), (10, 12), (14, 26 + k * 0.6), (6, 38 + k), (-10, 44 + k), (-24, 40 + k), (-33, 28 + k * 0.6)], SHAG, 8)
        g = a.shape([(-28, 15), (6, 14), (9, 26 + k * 0.5), (2, 34 + k), (-10, 39 + k), (-21, 35 + k), (-29, 26 + k * 0.6)])
        a._sep(g, INK, True)
        paint(a, g, RED[0])
        a.ell(-12, 35 + k, 13, 7 + k * 0.3, [ROSE[0], ROSE[1], ROSE[2]], clip=g)
        for u in (-1, 3.4):
            a.poly([(u, 25 + k * 0.6), (u + 3, 25 + k * 0.6), (u + 3, 30 + k * 0.7), (u, 30 + k * 0.7)], IV[3], sep=INK, full=True)
    else:
        slab(a, [(-20, 20), (6, 22), (6, 30), (-4, 35), (-16, 33)], SHAG, 7)
    # 뒤로 붙은 작은 귀
    e = d.ear
    m = a.shape([(16, -14), (30 + e, -16 - e), (37 + e, -4 - e * 0.6), (34 + e, 10), (25, 17), (17, 8)])
    shag(a, m, SHAG, 8, 3, 8, 2.8, (6, 6), 3)
    a.puff(a.shape([(21, -9), (28 + e, -10 - e * 0.8), (31 + e, -2), (28 + e, 7), (23, 9)]), [SKIN[0], SKIN[1], SKIN[2]], 4, sep=SHAG[0], full=True)
    dome = a.shape([(-3, -32), (9, -30), (19, -21), (25, -4), (23, 12), (12, 23), (-8, 25), (-21, 18), (-25, 2), (-21, -17), (-12, -28)])
    shag(a, dome, SHAG, 18, 5, 10, 3.4, (8, 7), 4)
    # 털이 짧은 낯
    a.puff(a.shape([(-22, -6), (-8, -9), (10, -8), (14, 4), (6, 14), (-10, 18), (-22, 12)]), [SKIN[0], SKIN[1], SKIN[2]], 8, bias=-0.06)
    mam_eye(a, -18, -3, 5.4, d.eye, -1)
    mam_eye(a, 3.4, 0, 6.6, d.eye, 1)
    mam_trunk(a, d.trunk)
    mam_tusk(a, False)
    fringe(a, d)
    a.pop()


def fringe(a: Rig, d: Pose) -> None:
    """눈을 덮은 앞머리. 정수리에서 갈라져 내려온다"""
    lift = d.brow
    roots = [(-26, -2), (-21, -6), (15, 0), (20, 3), (-15, -5), (9, -1), (-8, 3), (3, -1), (-3, 1)]
    for i, (x, y) in enumerate(roots):
        tip = (x * (1 + lift * 0.05), y - lift - (1 if i % 2 else 0))
        ramp = SHAG[2:] if x < 4 else SHAG[1:4]
        a.limb([(x * 0.25 - 1, -31), (x * 0.86, -17 - lift * 0.4), tip], [3.6, 4.6, 0.8], ramp, sep=INK if i in (0, 1, 2, 3) else SHAG[0], full=True, bias=-0.05)
    # 정수리에 얹힌 눈과 눈썹에 맺힌 고드름
    slab(a, [(-13, -29), (-8, -35), (0, -38), (8, -35), (13, -28), (7, -29), (3, -25), (-3, -29), (-8, -26)], DRIFT, 4, bias=0.12)
    if d.eye in ("drowsy", "shut"):
        icicle(a, -27, -2, 6, 1.6)
        icicle(a, 16, 0, 9, 1.9)


def mam_tail(a: Rig, sway: float) -> None:
    part(a, [(164, 76), (171, 84 - sway), (170 - sway * 0.3, 97 - sway * 2)], [4, 3, 2], SHAG[:4])
    for u in (-3, 3, 0):
        part(a, [(170 - sway * 0.3, 95 - sway * 2), (170 + u * 0.7, 101 - sway * 2), (169.6 + u, 108 - sway * 2)], [2, 2.2, 0.6], [HAIR[0], HAIR[1], HAIR[2]])


HIPS = ((82, 100), (58, 98), (147, 100), (122, 98))


def mammoth(name: str) -> Rig:
    a = Rig(KW, KH)
    if name == "buried":
        buried(a)
        return a
    d = POSES[name]
    deg, off = d.body
    body = (deg, (130, 104), off)

    def carried(p: Pt) -> Pt:
        a.push(*body)
        q = a.at(*p)
        a.pop()
        return q

    a.push(*body)
    mam_tail(a, d.tail)
    a.pop()
    mam_leg(a, carried(HIPS[3]), d.feet[3], True, 14)
    mam_leg(a, carried(HIPS[1]), d.feet[1], True, 12)
    mam_leg(a, carried(HIPS[2]), d.feet[2], False, 13)
    mam_leg(a, carried(HIPS[0]), d.feet[0], False, 11)
    a.push(*body)
    mam_body(a, d)
    a.pop()
    mam_head(a, d)
    plug(a, 6)
    b = finish(a, KFOOT)
    flair(b, name, d)
    return b


CURL = ((-14, 12), (-28, 22), (-43, 15), (-46, -1), (-35, -10), (-24, -3), (-29, 6))
POSES = {
    "idle": Pose(),
    # 코를 치켜들고 늘어지게 하품한다
    "breathe": Pose(
        body=(0, (0, 1.4)), head=(7, (61, 62)), trunk=((-14, 12), (-28, 13), (-41, 3), (-45, -12), (-38, -24), (-29, -22)), mouth=14, eye="shut",
        ear=1.5, man="hold", man_at=(5, (0, 0)), tail=5,
    ),
    "ready": Pose(
        body=(-4, (2, 3)), head=(-6, (60, 72)), trunk=CURL, eye="mean", brow=4, ear=-1,
        feet=(Foot((78, 117), -24, True), Foot((52, 126)), Foot((151, 128)), Foot((126, 126))), man="hold", man_at=(-6, (0, 0)), tail=-2,
    ),
    "strike": Pose(
        body=(7, (-5, 2)), head=(24, (64, 48)), trunk=((-14, 12), (-29, 8), (-38, -6), (-34, -22), (-24, -30)), mouth=9, eye="mean", brow=5, ear=3,
        feet=(Foot((68, 128)), Foot((44, 111), 18, True), Foot((152, 128)), Foot((130, 126))), man="up", man_at=(9, (2, 0)), tail=8,
    ),
    "cast": Pose(
        body=(13, (-6, 4)), head=(8, (70, 45)), trunk=((-14, 12), (-27, 18), (-42, 12), (-48, -4), (-44, -19)), mouth=9, eye="mean", brow=5, ear=3,
        feet=(Foot((80, 108), -12, True), Foot((46, 104), 12, True), Foot((150, 128)), Foot((126, 126))), man="up", man_at=(5, (0, 0)), tail=9,
    ),
    "hurt": Pose(
        body=(4, (-2, 1)), head=(13, (64, 60)), trunk=((-14, 12), (-28, 22), (-41, 20), (-46, 6), (-40, -8), (-47, -18)), mouth=9, eye="ouch", brow=2, ear=3,
        feet=(Foot((74, 119), 14, True), Foot((58, 126)), Foot((151, 128)), Foot((128, 126))), man="gone", tail=7,
    ),
}


def burst(a: Rig, items: Sequence[tuple[float, float, float]]) -> None:
    """발 구름에 터져 오른 눈보라. 둥근 덩이를 합친 뒤 통째로 부풀려야 구슬 목걸이로 보이지 않는다. 바닥선 밑은 자른다"""
    def draw(c: Rig) -> None:
        m = np.zeros((c.h, c.w), bool)
        for x, y, r in items:
            m |= np.hypot(c.xx - x, c.yy - y) <= r
        # 바닥에 닿는 덩이 사이가 패여 검은 틈이 생기지 않게 메운다
        cols = np.nonzero(m[KFOOT - 2])[0]
        m[KFOOT - 4 : KFOOT, cols.min() + 4 : cols.max() - 3] = True
        m &= c.yy < KFOOT
        c.puff(m, DRIFT, 7, bias=0.1)
        for x, y, r in items[::2]:
            if r > 5:
                # 덩이의 아랫배에 진 그늘
                c.tone((np.abs(np.hypot(c.xx - x, c.yy - y) - r * 0.8) < 0.7) & (c.yy > y + r * 0.2) & (c.xx > x - r * 0.3) & m, DRIFT, -1)

    over(a, draw)


def lumps(a: Rig, items: Sequence[tuple[float, float, float]]) -> None:
    """튀어 오른 눈덩이"""
    for x, y, r in items:
        over(a, lambda c, x=x, y=y, r=r: c.ell(x, y, r, r, DRIFT, bias=0.1))


def flair(a: Rig, name: str, d: Pose) -> None:
    """눈가루와 움직임 선"""
    if name == "breathe":
        over(a, lambda c: c.cv.grid(83, 70, ["..k..", ".kbk.", "kwbbk", "kbbbk", ".kkk."], {"k": INK, "b": BLUE[4], "w": WHITE}))
    elif name == "ready":
        burst(a, ((106, 130, 4), (111, 136, 5), (102, 138, 5), (96, 139, 3)))
        streak(a, [[(3, 52), (6, 57)], [(20, 44), (21, 49)], [(66, 132), (73, 136)], [(64, 138), (74, 139)]])
        lumps(a, ((113, 124, 2), (118, 130, 2.6)))
    elif name == "strike":
        # 아래에서 위로 떠올린 자국
        a.limb([(40, 136), (22, 128), (10, 110), (5, 88)], [0.6, 1.9, 2.4, 0.6], [BLUE[4], WHITE], bias=-0.3)
        a.limb([(34, 126), (22, 118), (14, 102)], [0.6, 1.2, 0.6], [BLUE[4]])
        lumps(a, ((8, 128, 2.4), (18, 137, 3), (3.6, 118, 1.6)))
        flake(a, (30, 12), (12, 20))
    elif name == "cast":
        burst(a, (
            (10, 95, 4), (15, 103, 6), (8, 108, 4), (21, 113, 8), (12, 121, 8), (30, 124, 9), (18, 134, 12), (38, 135, 10), (31, 112, 4), (52, 139, 8), (64, 141, 7),
            (78, 139, 8), (90, 134, 9), (101, 126, 9), (108, 114, 7), (115, 125, 7), (112, 136, 10), (117, 104, 5), (122, 97, 3), (95, 120, 4),
            # 덩이 사이에 갇힌 구멍은 눈동자로 보이므로 메운다
            (21, 122, 4.6), (100, 135, 4.6),
        ))
        lumps(a, ((5, 84, 2.4), (22, 92, 2.4), (37, 104, 2.6), (128, 88, 2.4), (104, 100, 2), (58, 126, 2.4), (72, 128, 2)))
    elif name == "hurt":
        over(a, lambda c: snow_head(c, 90, 15, "dizzy", -50))
        streak(a, [[(117, 24), (116, 17), (111, 11), (104, 9)], [(121, 23), (120, 16)]])
        star(a, (70, 10), (6, 54), (28, 28))
        lumps(a, ((104, 27, 1.8), (134, 24, 2)))


def buried(a: Rig) -> None:
    """눈 더미에 파묻혔다. 코끝과 상아 끝, 눈사람만 위로 나왔다"""
    part(a, [(30, 128), (18, 116), (11, 98), (14, 84)], [5, 4.6, 3.4, 0.8], TUSK_FAR, 0.04)
    mam_trunk(a, [(58, 122), (54, 104), (52, 88), (46, 72), (36, 66)])
    part(a, [(48, 136), (34, 126), (25, 108), (28, 92)], [6, 5.6, 4.2, 0.9], TUSK, 0.04)
    hill = a.shape([(4, 146), (6, 134), (14, 121), (26, 117), (40, 113), (52, 101), (64, 93), (74, 78), (92, 63), (112, 58), (130, 63), (146, 78), (158, 98), (168, 116), (172, 134), (172, 146)])
    # 비탈의 윤곽도 울퉁불퉁해야 매끈한 알로 보이지 않는다
    for x, y, r in ((74, 85, 8), (86, 74, 9), (130, 70, 9), (144, 82, 10), (156, 99, 9), (165, 116, 8)):
        hill |= np.hypot(a.xx - x, a.yy - y) <= r
    hill &= (a.xx > 2) & (a.xx < KW - 3)
    a._sep(hill, INK, True)
    a.ell(94, 156, 128, 110, DRIFT, clip=hill, bias=0)
    # 뭉텅뭉텅 쌓인 덩이. 다 이은 테는 알로 보이므로 왼쪽 위의 빛과 오른쪽 아래의 그늘만 초승달로 새긴다
    for x, y, r in ((90, 80, 12), (124, 84, 17), (74, 104, 14), (106, 112, 20), (143, 106, 15), (56, 126, 13), (84, 134, 12), (130, 134, 18), (160, 130, 12), (30, 134, 9)):
        disc, lit, dim = (np.hypot(a.xx - x - d, a.yy - y - d) <= r for d in (0, 3.4, -2.6))
        diag = a.xx - x + a.yy - y
        paint(a, disc & ~lit & hill & (diag < -r * 1.15), WHITE)
        paint(a, disc & ~dim & hill & (diag > r * 0.75), BLUE[4])
        paint(a, disc & (np.hypot(a.xx - x + 1, a.yy - y + 1) > r) & hill & (diag > r * 1.1), NIGHT[4])
    # 뚫고 나온 자리마다 눈이 볼록하다
    for x, y, r in ((17, 121, 5), (24, 119, 3.6), (33, 118, 5.4), (41, 115, 3.6), (51, 104, 5), (60, 100, 5), (46, 109, 3.4)):
        a.ell(x, y, r, r * 0.8, DRIFT, sep=BLUE[3], bias=0.12)
    snowman(a, 112, 64, "up")
    plug(a, 6)
    b = finish(a, KFOOT)
    a.cv = b.cv
    # 막힌 코를 뚫으려고 눈을 내뿜는다
    snowpuff(a, ((8, 61, 3), (15, 50, 3.2), (8, 53, 3.8), (14.6, 57, 5), (21, 60, 3.6), (26, 62, 2.4)))
    lumps(a, ((5, 112, 2.4), (166, 92, 2.4), (171, 104, 1.6), (70, 78, 2), (4, 47, 1.8), (16, 43, 1.6)))
    flake(a, (70, 46), (150, 58), (32, 40))
    streak(a, [[(88, 40), (91, 44)], [(136, 38), (133, 42)]])


# ================================================================ 노리개
def charm() -> Cv:
    """눈송이 무늬를 짜 넣은 짧은 목도리. 한 번 감아 두 끝을 늘어뜨렸다. 24x24"""
    a = Rig(24, 24)
    yarn = BLUE[1:]
    # 목 뒤로 도는 고리
    part(a, [(4.6, 7), (7, 3.4), (12, 2.6), (17, 3.4), (19.4, 7)], [2] * 5, BLUE[:4])
    # 두 끝. 뒤의 것이 짧다
    slab(a, [(13, 9), (18.6, 8), (20.6, 17.6), (15, 18.6)], yarn, 4, False)
    slab(a, [(5, 10), (12, 10), (12, 20), (5, 20)], yarn, 4, False, 0.06)
    part(a, [(4.6, 7), (9, 10.4), (15, 10.4), (19.4, 7)], [2.4, 2.8, 2.8, 2.4], yarn)
    a.stamp(8, 16, [(0, -2), (0, 2), (-2, 0), (2, 0), (-1, -1), (1, -1), (-1, 1), (1, 1)], WHITE)
    a.px([(17, 13), (16, 14), (18, 14), (17, 15)], WHITE)
    a.px([(6, 8), (10, 10), (14, 10), (18, 8)], WHITE)
    a = a.outline()
    # 술은 외곽선 밑으로 삐져나온다
    for x, y in ((5, 21), (7, 21), (9, 21), (11, 21), (16, 19), (18, 19), (20, 18)):
        a.line([(x, y), (x, y + 1)], BLUE[4] if x % 4 == 1 else WHITE)
    return a.cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {"penguin": penguin, "seal": seal, "lemming": lemming, "reindeer": reindeer}


def inspect(name: str, cv: Cv, foot: int) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert y == foot, f"{name}: 아래 끝 y={y}, 기대 {foot}"


LIGHT, DARK, FIELD = "#606c3c", "#30281f", "#dce8ec"  # 풀밭, 굴, 눈밭


def on(im: Image.Image, k: int, bg: str) -> Image.Image:
    cell = Image.new("RGBA", im.size, rgba(bg))
    cell.alpha_composite(im)
    return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """풀밭, 굴, 눈밭 바탕과 1배, 검은 윤곽을 한 장에 모은다"""
    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    to.mkdir(parents=True, exist_ok=True)
    w, h = small.size
    page = Image.new("RGBA", (KW * 7 * 2, h * 4 + KH * 3 + 30), rgba(DARK))
    for i, bg in enumerate((LIGHT, DARK)):
        page.paste(on(small, 4, bg), (i * (w * 4 + 10), 0))
    x = w * 8 + 20
    for i, (k, bg) in enumerate(((10, LIGHT), (10, FIELD), (1, LIGHT), (1, DARK))):
        page.paste(on(icon, k, bg), (x, i * 250 if i < 3 else 530))
    page.paste(on(small, 1, FIELD), (x + 250, 0))
    page.paste(on(black(small), 1, LIGHT), (x + 250, h + 10))
    y = h * 4 + 10
    page.paste(on(big, 2, LIGHT), (0, y))
    page.paste(on(big, 1, FIELD), (0, y + KH * 2 + 10))
    page.paste(on(black(big), 1, LIGHT), (KW * 7, y + KH * 2 + 10))
    page.convert("RGB").save(to / "all.png")
    for name, im, k, bg in (
        ("mobs_light", small, 7, LIGHT), ("mobs_dark", small, 7, DARK), ("mobs_snow", small, 7, FIELD), ("charm", icon, 14, LIGHT),
        ("king_a", big.crop((0, 0, KW * 2, KH)), 5, DARK), ("king_b", big.crop((KW * 2, 0, KW * 4, KH)), 5, FIELD),
        ("king_c", big.crop((KW * 4, 0, KW * 6, KH)), 5, LIGHT), ("king_d", big.crop((KW * 6, 0, KW * 7, KH)), 6, DARK),
    ):
        on(im, k, bg).convert("RGB").save(to / f"{name}.png")


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    kings = [mammoth(n).cv for n in COLS]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet([kings], KW, KH), charm().im
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, FOOT)
    for n, cv in zip(COLS, kings, strict=True):
        inspect(f"mammoth {n}", cv, KFOOT)
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0].im)[:, :, 3])[0].min())
    save(small, "mobs_snowfield.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_mammoth.png", {
        "fw": KW, "fh": KH, "ox": 100, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(COLS)}],
    })


if __name__ == "__main__":
    main()
