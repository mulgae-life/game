"""잉어 폭포의 몹 넷(연어, 쏘가리, 가물치, 전기뱀장어)과 왕 등용문 잉어, 왕의 노리개.

실행: python3 tools/art/den_carpfalls.py [--preview 폴더]
결과: public/assets/mobs_carpfalls.png/json(48x48, 다섯 칸씩 여섯 줄. 둘째 줄은 붉게 물든 연어, 여섯째 줄은 불이 켜진 뱀장어다),
      public/assets/boss_carpking.png/json(144x144, 네 줄. 웅덩이, 폭포 중턱, 꼭대기 아래, 용)
칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 바닥 외곽선은 칸 높이 - 3.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import _L, WHITE, Pt, Ramp, face, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
DIRT, PAPER, IV, BRASS, RED, LACQ = P["dirt"], P["paper"], P["ivory"], P["brass"], P["red"], P["lacquer"]
ROSE, NIGHT, TEAL, FIRE, BLUE, STEEL = P["rose"], P["night"], P["teal"], P["fire"], P["blue"], P["steel"]
WATER, FF, FOX, LEAF, PUR = P["water"], P["foxfire"], P["fox"], P["leaf"], P["purple"]
GLOW = P["glow"][0]

FW = FH = 48
FOOT = 45
KW = KH = 144
KFOOT = 141


# ================================================================ 함께 쓰는 붓
def over(a: Big, draw: Callable[[Big], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def dash(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선. 칸 가장자리 한 줄은 비운다"""
    inside = (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, inside)


def star(a: Big, x: int, y: int, c: str = BRASS[3]) -> None:
    a.cv.dots([(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], c)


def drop(a: Big, x: int, y: int, k: int = 0) -> None:
    """물방울"""
    rows = [[".w.", "wbb", "bbb", ".b."],["..k..", ".kwk.", "kwbbk", "kbbbk", ".kkk."]][k]
    a.cv.grid(x, y, rows, {"k": WATER[1], "w": WHITE, "b": WATER[4]})


def zap(a: Big, pts: Sequence[Pt]) -> None:
    """불꽃 한 줄기. 노란 테 안에 흰 심"""
    over(a, lambda c: (c.line(pts, FIRE[3]), c.line([(x + 1, y) for x, y in pts], FIRE[4])))


def swap(a: Big, m: np.ndarray, src: Ramp, dst: Ramp) -> None:
    """명암 단계는 두고 빛깔만 바꾼다"""
    px = np.array(a.cv.im)
    old = px.copy()
    for s, d in zip(src, dst):
        px[m & (old == rgba(s)).all(-1)] = rgba(d)
    a.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)


@dataclass
class Tube:
    """굽은 몸통의 좌표계. run은 머리에서 잰 길이, u는 등(-1)에서 배(+1)"""

    mask: np.ndarray
    run: np.ndarray
    u: np.ndarray
    r: np.ndarray
    s: np.ndarray
    tan: np.ndarray
    total: float

    def spot(self, t: float, u: float) -> Pt:
        """길이 비율 t, 옆자리 u인 점"""
        i = min(len(self.s) - 1, int(t * (len(self.s) - 1)))
        x, y, r = self.s[i]
        tx, ty = self.tan[i]
        return (float(x - ty * u * r), float(y + tx * u * r))

    def heading(self, t: float) -> float:
        tx, ty = self.tan[min(len(self.s) - 1, int(t * (len(self.s) - 1)))]
        return math.degrees(math.atan2(-ty, tx))


def lay(a: Big, pts: Sequence[Pt], radii: Sequence[float]) -> Tube:
    s = spline([(*a.at(*p), r) for p, r in zip(pts, radii, strict=True)])
    g = np.gradient(s[:, :2], axis=0)
    tan = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    step = np.r_[0, np.cumsum(np.hypot(*np.diff(s[:, :2], axis=0).T))]
    dx, dy = a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]
    k = np.hypot(dx, dy) / np.maximum(s[:, 2], 0.55)
    j = k.argmin(-1)
    pick = lambda v: np.take_along_axis(v, j[..., None], -1)[..., 0]
    side = (tan[j, 0] * pick(dy) - tan[j, 1] * pick(dx)) / np.maximum(s[j, 2], 0.55)
    return Tube(pick(k) <= 1, step[j], np.clip(side, -1, 1), s[j, 2], s, tan, float(step[-1]))


def scales(a: Big, t: Tube, m: np.ndarray, ramps: Sequence[Ramp], ln: float, wide: float) -> None:
    """꼬리 쪽으로 겹친 비늘. 테만 한 단계 어둡게 새긴다"""
    w = np.arcsin(t.u) * np.maximum(t.r, 6) / wide
    row = np.floor(w)
    y = (w - row) * 2 - 1
    x = (t.run / ln + 0.5 * (row % 2) - (1 - 0.5 * y**2)) % 1.0
    for ramp in ramps:
        a.tone(m & (x < 0.95 / ln), ramp, -1)


def crest(
    a: Big, t: Tube, t0: float, t1: float, tall: Callable[[float], float], ramp: Ramp, n: int = 7, lean: float = 0.4,
    side: int = -1, spiky: float = 0.3,
) -> None:
    """등지느러미. spiky는 살 사이가 파이는 정도"""
    base, tip = [], []
    for i in range(n * 2 + 1):
        f = i / (n * 2)
        k = t0 + (t1 - t0) * f
        j = min(len(t.s) - 1, int(k * (len(t.s) - 1)))
        x, y, r = t.s[j]
        tx, ty = t.tan[j]
        nx, ny = -ty * side, tx * side
        h = tall(f) * (1 if i % 2 == 0 else 1 - spiky)
        base.append((x + nx * r * 0.7, y + ny * r * 0.7))
        tip.append((x + nx * (r + h) + tx * h * lean, y + ny * (r + h) + ty * h * lean))
    keep = a.ang, a.piv, a.off
    a.pose()
    m = a.puff(a.shape([*tip, *base[::-1]], False), ramp, 4, sep=INK, full=True, bias=0.12)
    for i in range(0, n * 2 + 1, 2):
        a.line([base[i], tip[i]], ramp[0], m)
        if a.w > 60:
            a.line([(base[i][0] - 1, base[i][1]), (tip[i][0] - 1, tip[i][1])], ramp[-1], m)
    a.ang, a.piv, a.off = keep


def fan(
    a: Big, x: float, y: float, deg: float, ln: float, half: float, ramp: Ramp, notch: float = 0.62, n: int = 6, root: float = 2.0
) -> np.ndarray:
    """꼬리지느러미. deg는 뻗는 쪽, half는 벌어진 각도의 절반, notch는 가운데가 파인 정도"""
    tips = []
    for i in range(n * 2 + 1):
        v = i / n - 1
        r = ln * (notch + (1 - notch) * abs(v) ** 0.9) * (1 if i % 2 == 0 else 0.9)
        tips.append(polar((x, y), deg + half * v, r))
    b0, b1 = polar((x, y), deg - 90, root), polar((x, y), deg + 90, root)
    m = a.puff(a.shape([b0, *tips, b1], False), ramp, max(2.6, ln * 0.2), sep=INK, full=True, bias=0.12)
    for i in range(2, n * 2 - 1, 2):
        a.line([polar((x, y), deg, ln * 0.12), tips[i]], ramp[0], m)
    return m


def land(a: Big) -> Big:
    """외곽선을 두르고 맨 아래 줄을 바닥에 맞춘다"""
    a = finish(a, FOOT)
    low = int(np.nonzero(a._alpha())[0].max())
    a.cv = a.cv.shift(0, FOOT - low)
    return a


def gown(a: Big, pts: Sequence[Pt], ramp: Ramp, folds: Sequence[Sequence[Pt]] = (), smooth: bool = False, r: float = 5) -> np.ndarray:
    """옷 한 벌. folds는 주름"""
    m = a.puff(a.shape(pts, smooth), ramp, r, sep=INK, full=True, bias=0.1)
    for f in folds:
        a.line(f, ramp[0], m)
    return m


# 눈동자를 앞쪽 테에 붙이고 흰자를 한 덩어리로 둔다. 흰자가 둘로 갈리면 눈이 넷으로 보인다
GLARE = ["kk.......kk", "kkkk...kkkk", "kwwkkkkkwwk", "kkkwwkkkwwk", "kkkwwkkkwwk", ".kkkk.kkkk."]


# ================================================================ 연어
SILVER = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
BLUSH = [RED[0], RED[1], RED[2], RED[3]]
COAT = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
WRAP = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
SAL_FIN = [STEEL[0], STEEL[2], STEEL[3]]
SAL_C = {"k": INK, "w": WHITE, "p": ROSE[2], "m": RED[0], "t": ROSE[2], "s": STEEL[4], "o": RED[3]}
SAL_EYE = {
    "look": [".kkkk.kkkk.", "kwwwwkwwwwk", "kkkwwkkkwwk", "kkkwwkkkwwk", "kwwwwkwwwwk", ".kkkk.kkkk."],
    "blink": ["...........", ".sss...sss.", "sssss.sssss", "ksssk.ksssk", ".kkk...kkk.", "..........."],
    "hard": GLARE,
    "ouch": [".www...www.", "kkwww.wwwkk", "wwkkw.wkkww", "kkwww.wwwkk", ".www...www."],
    "wild": GLARE,
    "wildshut": ["kkk.....kkk", "..kkk.kkk..", ".ooo...ooo.", "ooooo.ooooo", "kkkkk.kkkkk", ".kkk...kkk."],
}


def sal_tail(a: Big, x: float, y: float, deg: float, ln: float, wild: bool) -> None:
    fan(a, x, y, deg, ln, 62, [RED[0], RED[1], RED[2]] if wild else SAL_FIN, 0.5, 4, 2.2)


def sal_head(a: Big, x: float, y: float, rot: float, eye: str, mouth: str, wild: bool = False) -> None:
    """뾰족한 주둥이. 붉게 물들면 등이 솟고 아래턱이 갈고리로 굽는다"""
    keep = a.ang, a.piv, a.off
    x, y = a.at(x, y)
    a.pose(math.degrees(keep[0]) + rot, (x, y))
    skin = BLUSH if wild else SILVER
    jaw = [ROSE[0], RED[3], FOX[3], GLOW] if wild else [STEEL[3], STEEL[4], WHITE]
    open_ = mouth in ("open", "yell")
    # 목덜미로 이어진 등지느러미
    t = lay(a, [(x - 4, y - 4), (x + 5, y - 2), (x + 11, y + 6)], [3, 5, 4])
    crest(a, t, 0.3, 1.0, lambda f: 5 if wild else 3.6, [RED[0], RED[1], RED[2]] if wild else SAL_FIN, 3, 0.7)
    if wild:
        # 갈고리로 굽어 올라온 아래턱
        d = 3 if open_ else 0
        a.limb([(x + 4, y + 5), (x - 7, y + 8 + d), (x - 14, y + 7 + d), (x - 16.4, y + 1 + d)], [4, 2.8, 2.4, 1], jaw, sep=INK, full=True)
        if open_:
            a.poly([(x - 1, y + 4), (x - 12, y + 3), (x - 12, y + 7), (x - 3, y + 8)], RED[0])
            a.line([(x - 4, y + 7), (x - 10, y + 7.4)], ROSE[2])
        m = a.puff(a.shape([(x - 14, y + 3.4), (x - 12.6, y - 2), (x - 6, y - 6.4), (x + 2, y - 10), (x + 10, y - 7), (x + 12, y + 1), (x + 8, y + 8), (x, y + 6), (x - 8, y + 3.4)]), skin, 6, sep=INK, full=True, bias=0.06)
        a.px([(x - 13, y + 4), (x - 13, y + 5), (x - 9, y + 4)], WHITE)
    else:
        if open_:
            a.puff(a.shape([(x + 2, y + 3), (x - 9, y + 6), (x - 8, y + 9), (x, y + 10), (x + 6, y + 6)]), jaw, 4, sep=INK, full=True)
            a.poly([(x + 1, y + 3), (x - 9, y + 3), (x - 7, y + 6.6), (x, y + 8)], RED[0])
            a.line([(x - 6, y + 6), (x, y + 7)], ROSE[2])
        m = a.puff(a.shape([(x - 14, y + 2), (x - 9, y - 3), (x - 2, y - 7), (x + 6, y - 6.6), (x + 10, y), (x + 8, y + 6), (x + 1, y + 7), (x - 9, y + 5)]), skin, 6, sep=INK, full=True, bias=0.06)
    # 등은 짙고 배는 희다
    back = a.shape([(x - 16, y - 1), (x - 7, y - 3), (x + 2, y - 4.6), (x + 7, y - 2), (x + 10, y + 5), (x + 20, y), (x + 8, y - 14), (x - 12, y - 10)])
    swap(a, m & back, skin, [LACQ[0], RED[0], RED[1], RED[2]] if wild else [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]])
    if not wild:
        swap(a, m & a.shape([(x - 16, y + 2), (x - 4, y + 3), (x + 8, y + 4), (x + 8, y + 10), (x - 14, y + 10)], False), skin, [STEEL[3], STEEL[4], WHITE, WHITE])
        if not open_:
            a.line([(x - 14, y + 2), (x - 8, y + 3.4), (x - 5, y + 2.4)], INK, m)
    for u, v in ((3, -6), (6, -4), (-1, -5)):
        a.px([(x + u, y + v)], RED[0] if wild else NIGHT[1])
    # 아가미
    a.line([(x + 6, y - 3), (x + 8, y + 1), (x + 5, y + 6)], RED[0] if wild else STEEL[1], m)
    a.line([(x + 7, y - 2), (x + 9, y + 1), (x + 7, y + 4)], ROSE[1], m)
    ex, ey = a.at(x - 1.6, y - 1.4)
    cx, cy = a.at(x + 3, y + 3.6)
    a.pose()
    face(a, ex, ey, SAL_EYE[eye], SAL_C)
    if not wild:
        a.stamp(cx, cy, [(0, 0), (1, 0), (2, 0)], ROSE[2])
    a.ang, a.piv, a.off = keep


FRUIT = [
    "...rr..yy...",
    ".rrRRryYYy..",
    ".rRrrryYyyv.",
    "rrrrrryyyvVv",
    "drrrdyyyyvvv",
]


def basket(a: Big, x: float, y: float, rot: float = 0, full: bool = True) -> None:
    """과일 바구니. (x, y)는 손잡이 꼭대기"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    a.limb([(x - 6, y + 9), (x - 5, y + 2.4), (x, y), (x + 5, y + 2.4), (x + 6, y + 9)], [0.8] * 5, [DIRT[3], DIRT[5]], sep=INK, full=True)
    if full:
        for u, v, r, c in ((0.6, 5.4, 3.4, [BRASS[1], BRASS[2], BRASS[3]]), (4.4, 7, 2.5, [PUR[1], PUR[2], PUR[3]]), (-3.6, 6.6, 3.4, RED[1:])):
            a.ell(x + u, y + v, r, r, c, sep=INK, full=True, bias=0.12)
        a.px([(x - 3.4, y + 3), (x - 2.4, y + 2)], LEAF[3])
    m = a.puff(a.shape([(x - 7.4, y + 9), (x + 7.4, y + 9), (x + 5.4, y + 15), (x - 5.4, y + 15)], False), [DIRT[1], DIRT[2], DIRT[3], DIRT[5]], 4, sep=INK, full=True, bias=0.1)
    for i in range(-7, 8):
        for j in range(3):
            if (i + j * 2) % 4 == 0:
                a.px([(x + i, y + 11 + j)], DIRT[1])
    a.line([(x - 7, y + 9), (x + 7, y + 9)], DIRT[5], m)
    a.ang, a.piv, a.off = keep


def gift(a: Big, x: float, y: float, rot: float = 0, k: float = 1) -> None:
    """보자기로 싼 선물. (x, y)는 매듭. 매듭의 두 귀가 토끼처럼 선다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    m = a.puff(a.shape([(x - 5.6 * k, y + 2.6), (x + 5.6 * k, y + 2.6), (x + 6.6 * k, y + 5), (x + 6.2 * k, y + 13 * k), (x - 6.2 * k, y + 13 * k), (x - 6.6 * k, y + 5)], False), WRAP, 5, sep=INK, full=True, bias=0.04)
    a.line([(x - 6 * k, y + 5), (x, y + 2.6), (x + 6 * k, y + 5)], BRASS[1], m)
    for u, v in ((-3, 8), (2.6, 7), (0, 11)):
        a.px([(x + u * k, y + v * k)], RED[2])
        a.px([(x + u * k + 1, y + v * k)], RED[2])
    for s in (-1, 1):
        a.limb([(x, y + 1.6), (x + s * 3.4, y - 1.4), (x + s * 5.6, y + 0.6)], [1.2, 2, 0.7], [ROSE[0], ROSE[1], ROSE[2]], sep=INK, full=True)
    a.ell(x, y + 1.6, 1.9, 1.7, [ROSE[1], ROSE[2]], sep=INK, full=True)
    a.ang, a.piv, a.off = keep


def sal_hand(a: Big, x: float, y: float, wild: bool = False, r: float = 2.3) -> None:
    """물건을 쥔 지느러미 손"""
    a.ell(x, y, r, r * 0.92, BLUSH[1:] if wild else [STEEL[2], STEEL[3], STEEL[4]], sep=INK, full=True, bias=0.16)


def sal_arm(a: Big, pts: Sequence[Pt], wild: bool = False, far: bool = False) -> None:
    """소매. 붉게 물들면 소매가 터져 팔뚝이 드러난다"""
    c = COAT[:3] if far else COAT
    if wild:
        a.limb(pts, [3, 3.4, 2.4], BLUSH, sep=INK, full=True, bias=0.05)
        # 끝이 톱니처럼 뜯긴 소매
        (x0, y0), (x1, y1) = pts[0], pts[1]
        n = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        rag = [(x0 + ux * d - uy * s, y0 + uy * d + ux * s) for d, s in (
            (-3.4, -2), (-1, -4), (n * 0.6, -4.4), (n * 0.3, -2.2), (n * 0.85, 0), (n * 0.35, 2), (n * 0.7, 4.4), (-1, 4), (-3.4, 2))]
        a.puff(a.shape(rag, False), c, 4, sep=INK, full=True, bias=0.1)
        return
    a.limb(pts, [2.6, 3, 3], c, sep=INK, full=True, bias=0.05)
    a.ell(*pts[-1], 2.6, 2.4, [IV[2], IV[3]], sep=INK, full=True)


def sal_trunk(a: Big, x: float, top: float, low: float, wild: bool = False) -> None:
    """두루마기를 걸친 몸통. x는 몸 가운데, low는 밑단. 붉게 물들면 앞이 터지고 밑단이 해졌다"""
    h = low - top
    if not wild:
        m = gown(a, [(x - 6, top), (x + 6, top - 1), (x + 9, top + h * 0.45), (x + 11, low - 1), (x + 5, low + 0.6), (x - 3, low), (x - 10, low - 0.6), (x - 8, top + h * 0.45)], COAT)
        a.line([(x + 3, top + 6), (x + 5, low)], BLUE[1], m)
        a.line([(x - 5, top + 9), (x - 7, low)], BLUE[1], m)
        # 흰 깃과 붉은 고름
        a.line([(x + 1, top), (x - 4, top + 6), (x - 5, top + 8)], WHITE, m)
        a.line([(x + 2, top), (x - 3, top + 6), (x - 4, top + 8)], IV[2], m)
        a.line([(x - 3, top + 7), (x - 1, top + 11)], RED[2], m)
        a.line([(x - 2, top + 7), (x - 2, top + 12)], RED[2], m)
        return
    hem = []
    n = 9
    for i in range(n):
        f = i / (n - 1)
        hem.append((x + 13 - f * 26, low - (0 if i % 2 == 0 else 5) - abs(f - 0.5) * 2))
    m = gown(a, [(x - 9, top + 1), (x + 9, top - 1), (x + 13, top + h * 0.4), *hem, (x - 11, top + h * 0.45)], COAT)
    # 터진 앞섶으로 붉은 가슴이 나온다
    c = a.puff(a.shape([(x - 7, top), (x + 1, top), (x + 2, top + h * 0.3), (x - 1, top + h * 0.8), (x - 6, top + h * 0.62), (x - 9, top + h * 0.3)], False) & m, BLUSH, 5, sep=INK, full=True)
    swap(a, c & (a.xx < a.at(x - 3, 0)[0]), BLUSH, [ROSE[0], ROSE[1], RED[3], ROSE[2]])
    a.line([(x + 6, top + 4), (x + 9, top + 9)], INK, m)
    a.line([(x + 7, top + 9), (x + 9, top + 7)], IV[3], m)


def salmon(f: int, wild: bool = False) -> Big:
    a = Big(FW, FH)
    w = wild
    look, shut = ("wild", "wildshut") if w else ("look", "blink")
    if f in (0, 1):
        b = f
        # 꼬리로 선다. 숨을 쉴 때마다 꼬리 끝이 까딱인다
        # 짐을 바닥에서 띄워야 밑에 펼친 꼬리지느러미가 발이 아니라 꼬리로 보인다
        sal_tail(a, 25.4, 36, -90 + b * 14, 10, w)
        a.limb([(25, 29), (25.4, 37.4)], [6.4, 3.6] if w else [5.4, 3], BLUSH if w else SILVER, sep=INK, full=True)
        gift(a, 39 + b, (22 if w else 24) + b * 2, b * 8)
        sal_arm(a, [(30, (18 if w else 21) + b), (37, (22 if w else 25) + b), (38, (22 if w else 24) + b * 2)], w)
        sal_trunk(a, 25, (18 if w else 19) + b, 34 if w else 32, w)
        if w:
            a.limb([(28, 14 + b), (33, 17 + b), (33, 23 + b)], [5, 5, 3], COAT, sep=INK, full=True)
        sal_head(a, 21 if w else 21.6, (12 if w else 14) + b * 1.4, 0, shut if b else look, "shut", w)
        basket(a, 9 - b, (23 if w else 24) + b * 1.6, b * -8)
        sal_arm(a, [(19, (22 if w else 22) + b), (14, (25 if w else 25) + b), (10 - b, (24 if w else 25) + b * 1.6)], w)
        sal_hand(a, 9 - b, (23 if w else 24.4) + b * 1.6, w)
        sal_hand(a, 39 + b, (23 if w else 25) + b * 2, w)
    elif f == 2:
        # 꼬리를 용수철처럼 접고 선물을 끌어안는다
        d = -4 if w else 0
        a.limb([(27, 34 + d), (35, 38), (31, 42), (22, 42), (15, 41)], [6, 5, 4, 3, 2.4], BLUSH if w else SILVER, sep=INK, full=True)
        fan(a, 14, 41, 160, 9, 54, [RED[0], RED[1], RED[2]] if w else SAL_FIN, 0.5, 4, 2)
        sal_trunk(a, 27, 23 + d, 37 + d * 0.5, w)
        gift(a, 39, 23 + d, 14)
        sal_arm(a, [(32, 25 + d), (38, 30 + d), (38, 26 + d)], w)
        sal_hand(a, 39, 24.6 + d, w)
        sal_head(a, 21, 19 + d, -10, "wild" if w else "hard", "shut", w)
        basket(a, 11, 25 + d, -6)
        sal_arm(a, [(21, 27 + d), (16, 31 + d), (12, 27 + d)], w)
        sal_hand(a, 11, 25.6 + d, w)
    elif f == 3:
        # 뛰어오르며 보따리를 휘두른다
        d = -2 if w else 0
        a.limb([(34, 30), (40, 37), (41, 41)], [6, 4, 2.6], BLUSH if w else SILVER, sep=INK, full=True)
        fan(a, 41, 40, -70, 7, 66, [RED[0], RED[1], RED[2]] if w else SAL_FIN, 0.5, 4, 2)
        a.pose(-34, (30, 26))
        sal_trunk(a, 31, 18 + d, 35, w)
        a.pose()
        basket(a, 41, 9, 24)
        sal_arm(a, [(30, 20), (36, 16), (39, 11)], w, True)
        sal_hand(a, 41, 9.6, w)
        sal_head(a, 21, 15 + d, -14, "wild" if w else "hard", "open", w)
        gift(a, 10, 26, 38, 1.14)
        sal_arm(a, [(26, 26), (18, 29), (12, 26)], w)
        sal_hand(a, 10.6, 26, w)
    else:
        # 제 바구니를 뒤집어썼다
        d = -4 if w else 0
        sal_tail(a, 27, 38, -72, 8.6, w)
        a.pose(12, (26, 42))
        sal_trunk(a, 26, 23 + d, 39, w)
        a.pose()
        sal_arm(a, [(34, 27 + d), (40, 27 + d), (42, 22 + d)], w)
        sal_hand(a, 42.4, 20 + d, w)
        sal_arm(a, [(21, 27 + d), (13, 29 + d), (9, 25 + d)], w, True)
        sal_hand(a, 8, 23 + d, w)
        sal_head(a, 24, 20 + d, 16, "ouch", "yell", w)
        a.pose(12, (27, 14 + d))
        # 뒤집힌 바구니. 손잡이가 턱끈처럼 늘어진다
        q = a.puff(a.shape([(19, 14 + d), (21.6, 6 + d), (32.4, 6 + d), (35, 14 + d)], False), [DIRT[1], DIRT[2], DIRT[3], DIRT[5]], 4, sep=INK, full=True, bias=0.1)
        a.line([(19, 13.4 + d), (35, 13.4 + d)], DIRT[5], q)
        for i in range(-7, 8, 3):
            a.px([(27 + i, 9 + d), (28 + i, 11 + d)], DIRT[1])
        a.pose()
    plug(a, 2)
    a = land(a)
    if f == 1:
        drop(a, 4, 5 if w else 13)
    elif f == 2:
        dash(a, [[(41, 41), (45, 39)], [(41, 44), (46, 44)], [(4, 15), (7, 18)], [(38, 10), (41, 7)]])
    elif f == 3:
        dash(a, [[(3, 22), (6, 15), (11, 10)], [(1, 27), (3, 25)]])
        dash(a, [[(30, 43), (34, 42)], [(26, 40), (31, 38)]], IV[3])
    elif f == 4:
        def loose(c: Big) -> None:
            c.ell(8, 9, 3.45, 3.45, RED[1:], bias=0.1)
            c.px([(9, 5), (10, 4)], LEAF[3])
            c.ell(41, 7, 3.45, 3.45, [BRASS[1], BRASS[2], BRASS[3]], bias=0.1)
            c.ell(5, 36, 2.5, 2.5, [PUR[1], PUR[2], PUR[3]], bias=0.1)
        over(a, loose)
        over(a, lambda c: gift(c, 40, 31, 16, 0.9))
        star(a, 16, 5)
    return a


# ================================================================ 쏘가리
GOLD = [DIRT[1], BRASS[1], BRASS[2], BRASS[3]]
PALE = [DIRT[2], PAPER[1], PAPER[3], GLOW]
SPINE = [LACQ[2], FOX[1], FOX[2], FOX[3]]
CLERK = {"k": INK, "w": WHITE, "g": BRASS[1], "m": RED[0], "t": ROSE[2], "l": FIRE[4]}
CLERK_EYE = {
    # 반쯤 내리깔고 표를 훑는다
    "fussy": [".llll.llll.", "lllllklllll", "kkkkkkkkkkk", "kkkwwkkkwwk", "kwwwwkwwwwk", ".kkkk.kkkk."],
    "blink": ["...........", ".llll.llll.", "lllllklllll", "kllllkllllk", ".kkkk.kkkk.", "..........."],
    "glare": GLARE,
    "ouch": [".wwww..wwww.", "kkwwwwwwwwkk", "wwkkwwwwkkww", "wwkkwwwwkkww", "kkwwwwwwwwkk", ".wwww..wwww."],
}


def punch(a: Big, x: float, y: float, rot: float = 0, gap: float = 3) -> None:
    """표에 구멍을 뚫는 집게. (x, y)는 두 손잡이가 만나는 못, 왼쪽이 무는 쪽"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    st = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
    for s in (1, -1):
        a.limb([(x, y), (x + 5, y + s * (1 + gap * 0.5)), (x + 9, y + s * (0.6 + gap * 0.7))], [1.4, 1.5, 1.2], RED[1:], sep=INK, full=True)
        a.limb([(x, y), (x - 5, y + s * (1 + gap)), (x - 9, y + s * (0.4 + gap * 0.5))], [2, 2.3, 1.3], st, sep=INK, full=True, bias=0.1)
    a.ell(x, y, 1.7, 1.7, BRASS[2:], sep=INK, full=True)
    a.ang, a.piv, a.off = keep


def tickets(a: Big, x: float, y: float, rot: float = 0, n: int = 3) -> None:
    """부채처럼 편 표 뭉치. (x, y)는 쥔 자리"""
    keep = a.ang, a.piv, a.off
    for i in range(n):
        a.pose(rot + (i - (n - 1) / 2) * 24, (x, y))
        m = a.poly([(x - 2.6, y - 11), (x + 2.6, y - 11), (x + 2.6, y), (x - 2.6, y)], [IV[3], WHITE][i % 2], sep=INK, full=True)
        a.line([(x - 3, y - 8), (x + 3, y - 8)], TEAL[2], m)
        # 구멍이 하나씩 뚫렸다
        a.px([(x, y - 5)], INK)
    a.ang, a.piv, a.off = keep


SPOTS = ((25, 19, 2.5), (32, 24, 2.5), (18, 17, 1.5), (26, 27, 2.5), (36, 30, 2.5), (30, 32, 1.5), (11, 20, 1.5))


def perch_fins(a: Big, up: float, sway: float = 0, stubs: Sequence[int] = ()) -> None:
    """등에 부채처럼 선 가시. up은 선 정도(0~1). stubs는 받은 표를 꿰어 둔 가시의 번호"""
    roots = [(15, 20), (19, 17), (23.4, 16), (28, 16.6), (32, 19), (35, 22.6)]
    dirs, tips = [], []
    for i, (x, y) in enumerate(roots):
        d = 122 - i * (20 - 2 * up) + sway - (1 - up) * 30
        dirs.append(d)
        tips.append(polar((x, y), d, (8.6 + 5 * up) * (1.0 if i not in (0, 5) else 0.82)))
    web: list[Pt] = []
    for i, t in enumerate(tips):
        web.append(((t[0] * 5 + roots[i][0]) / 6, (t[1] * 5 + roots[i][1]) / 6))
        if i < 5:
            k = 0.6
            web.append(tuple((t[j] + tips[i + 1][j]) / 2 * k + (roots[i][j] + roots[i + 1][j]) / 2 * (1 - k) for j in (0, 1)))
    a.puff(a.shape([*web, (35, 26), (14, 25)], False), [SPINE[1], SPINE[2], SPINE[2]], 4, sep=INK, full=True, bias=0.06)
    for i, (r, t) in enumerate(zip(roots, tips)):
        a.limb([r, t], [1, 0.5], [LACQ[2]])
        a.px([t], WHITE)
        if i in stubs:
            c = polar(r, dirs[i], (8.6 + 5 * up) * 0.62)
            f, s = math.radians(dirs[i] + 14), math.radians(dirs[i] + 104)
            q = [(c[0] + math.cos(f) * u * 1.8 + math.cos(s) * v * 3, c[1] - math.sin(f) * u * 1.8 - math.sin(s) * v * 3) for u, v in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
            m = a.poly(q, IV[3], sep=INK, full=True)
            a.line([q[1], q[2]], TEAL[2], m)
            a.limb([c, t], [0.6, 0.5], [LACQ[2]])


def perch(a: Big, eye: str, mouth: str, up: float, sway: float = 0, tail: float = 0, stubs: Sequence[int] = (3,)) -> None:
    """등이 굽은 넓적한 몸. 얼굴과 몸이 한 덩어리다"""
    fan(a, 38, 28, 16 + tail, 8.8, 50, [SPINE[1], SPINE[2], SPINE[3]], 0.8, 4, 2.6)
    perch_fins(a, up, sway, stubs)
    m = a.puff(a.shape([(5, 27), (9, 19), (17, 14.6), (26, 13.6), (34, 18), (39, 26), (41, 32), (36, 37), (26, 41), (15, 40), (8, 35)]), GOLD, 10, sep=INK, full=True, bias=0.06)
    b = m & a.shape([(4, 30), (14, 33), (22, 34), (34, 35), (38, 44), (4, 44)], False)
    swap(a, b, GOLD, PALE)
    for x, y, r in SPOTS:
        q = a.ell(x, y, r, r, [DIRT[0], DIRT[1]], clip=m)
        if r > 2:
            paint(a, q & (np.hypot(a.xx - a.at(x, y)[0], a.yy - a.at(x, y)[1]) < 1), BRASS[1])
    # 아래턱이 위턱보다 나온 심술궂은 입
    if mouth == "shut":
        a.limb([(6, 31.6), (13, 34), (20, 32)], [1.8, 2.6, 1.4], PALE[1:], sep=INK, full=True)
        a.line([(4, 30), (11, 31.6), (19, 30), (21, 28.6)], INK)
        a.px([(8, 30), (12, 30.6)], WHITE)
    elif mouth == "grit":
        a.puff(a.shape([(4, 29), (20, 29), (20, 35), (6, 35)], False), [INK], 3)
        for i in range(5):
            a.poly([(6 + i * 3, 30), (7.2 + i * 3, 30), (7.2 + i * 3, 33.6), (6 + i * 3, 33.6)], WHITE)
        a.line([(5, 32), (20, 32)], INK)
    else:
        a.puff(a.shape([(3, 28), (12, 28), (21, 28), (20, 35), (12, 39), (5, 36)]), PALE, 3, sep=INK, full=True)
        a.puff(a.shape([(4, 29), (12, 29), (20, 29), (18, 34), (12, 36.6), (6, 34)]), [RED[0]], 3)
        a.ell(12, 34, 4, 1.8, [ROSE[1], ROSE[2]])
        for x in (6, 17):
            a.px([(x, 29), (x + 1, 29), (x, 30)], WHITE)
    e = a.at(13.4, 24)
    keep = a.ang, a.piv, a.off
    a.pose()
    face(a, *e, CLERK_EYE[eye], CLERK)
    a.ang, a.piv, a.off = keep


def perch_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    c = GOLD[:3] if far else GOLD
    a.limb(pts, [2.6] * (len(pts) - 1) + [2.2], c, sep=INK, full=True, bias=0.08)


def perch_hand(a: Big, x: float, y: float) -> None:
    a.ell(x, y, 2.6, 2.3, GOLD[1:], sep=INK, full=True, bias=0.2)


def flipper(a: Big, x: float, y: float, s: int = -1, ramp: Ramp = SPINE) -> None:
    """발 노릇을 하는 배지느러미"""
    m = a.puff(a.shape([(x + 2, y - 5), (x - 2, y - 5), (x - 5 * (1 if s < 0 else 0.5), y), (x + 5 * (1 if s > 0 else 0.5), y)], False), ramp, 3, sep=INK, full=True, bias=0.1)
    for u in (-1.6, 1):
        a.line([(x, y - 4), (x + u * 1.6 + s, y)], ramp[0], m)


def mandarin(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        flipper(a, 17, 44)
        flipper(a, 31, 44, 1)
        a.pose(0, (24, 40), (1, b * 1.4))
        perch(a, "blink" if b else "fussy", "shut", 0.55 - b * 0.55, 0, -b * 16)
        a.pose()
        tickets(a, 37, 40 + b, 30 + b * 10, 2)
        perch_arm(a, [(28, 33 + b), (30, 39 + b), (36, 40 + b)])
        perch_hand(a, 37, 40 + b)
        punch(a, 9, 38 + b, 8, 0.8 + b * 2.4)
        perch_arm(a, [(24, 36 + b), (22, 41), (17, 39.6 + b)])
        perch_hand(a, 16, 39 + b)
    elif f == 2:
        # 등가시를 모두 곤두세운다
        flipper(a, 15, 44)
        flipper(a, 34, 44, 1)
        a.pose(-6, (24, 40), (1, 2))
        perch(a, "glare", "grit", 1, 6, 14)
        a.pose()
        tickets(a, 39, 41, 34, 2)
        perch_arm(a, [(29, 35), (32, 40), (38, 41)])
        perch_hand(a, 39, 41)
        punch(a, 10, 40.4, 20, 4)
        perch_arm(a, [(25, 38), (23, 43), (18, 43)])
        perch_hand(a, 17.4, 42.4)
    elif f == 3:
        # 몸을 내던지며 집게로 꽉 찍는다
        flipper(a, 34, 44, 1)
        a.limb([(28, 36), (24, 41)], [3, 2.4], GOLD, sep=INK, full=True)
        flipper(a, 23, 44, 1)
        a.pose(-4, (30, 40), (5, -1))
        perch(a, "glare", "open", 0.7, -14, 20)
        a.pose()
        tickets(a, 43, 22, 30)
        perch_arm(a, [(36, 28), (40, 27), (43, 23)], True)
        perch_hand(a, 43, 22)
        perch_arm(a, [(30, 38), (24, 41), (19, 38)])
        punch(a, 11, 36, 14, 0.4)
        perch_hand(a, 19, 38)
    else:
        # 제 집게로 제 아랫입술을 집었다. 눈을 가리지 않게 밑에서 문다
        flipper(a, 20, 44, -1)
        flipper(a, 33, 44, 1)
        a.pose(8, (24, 40), (2, -3))
        perch(a, "ouch", "open", 0.1, -30, -20, ())
        a.pose()
        punch(a, 7.4, 38, 84, 0.2)
        perch_arm(a, [(23, 37), (20, 42), (12, 43)])
        perch_hand(a, 10.4, 42.4)
        perch_arm(a, [(33, 36), (40, 33), (43, 27)])
        perch_hand(a, 43, 25)
    plug(a, 2)
    a = land(a)
    if f == 2:
        dash(a, [[(3, 16), (6, 19)], [(42, 13), (45, 10)], [(10, 9), (12, 12)]])
    elif f == 3:
        dash(a, [[(1, 30), (4, 32)], [(1, 43), (4, 40)], [(6, 28), (7, 31)]], BRASS[3])
        dash(a, [[(44, 38), (47, 38)], [(42, 42), (47, 42)]])
    elif f == 4:
        for x, y, r in ((9, 10, -30), (36, 10, 36)):
            over(a, lambda c, x=x, y=y, r=r: tickets(c, x, y + 4, r, 1))
        star(a, 26, 4)
    return a


# ================================================================ 가물치
SCALE = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3]]
SCALE_LIT = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
JACKET = [IV[1], IV[2], IV[3], WHITE]
SKIRT = [LACQ[1], RED[1], RED[2], RED[3]]
JAR = [LACQ[0], LACQ[1], LACQ[3], LACQ[4]]
MOM = {"k": INK, "w": WHITE, "y": BRASS[3], "Y": BRASS[2], "m": RED[0], "t": ROSE[2], "n": NIGHT[4], "p": ROSE[1]}
# 눈썹 없이도 매서운 노란 눈
MOM_EYE = {
    "stern": ["nn.......nn", "kknn...nnkk", "kykkn.nkkyk", "kykyk.kykyk", "kykyk.kykyk", ".kkk...kkk."],
    "blink": ["nn.......nn", "nnnn...nnnn", "nnnnn.nnnnn", "knnnk.knnnk", ".kkk...kkk.", "..........."],
    "glare": ["nnn.....nnn", "kkknn.nnkkk", "kykkknkkkyk", "kykyk.kykyk", ".kkk...kkk.", "..........."],
    "ouch": [".www...www.", "kkwww.wwwkk", "wwkkw.wkkww", "kkwww.wwwkk", ".www...www."],
}
FRY_C = {"k": INK, "w": WHITE, "o": FOX[2], "O": FOX[1], "l": FOX[3], "m": RED[0]}
# 노란 몸에 붉은 지느러미는 병아리로, 흰자 없는 눈은 해골로 보인다
FRY = {
    "a": ["...lo..", "..looO.", "wwowwoO", "kwokwoO", "oooooOO", "lkkklO.", ".lllO.."],
    "b": ["...lo..", "..looO.", "ooooooO", "kkokkoO", "oooooOO", "lkkklO.", ".lllO.."],
    "o": ["...lo..", "..looO.", "wwowwoO", "wkowkoO", "ommmoOO", "lmmmlO.", ".lllO.."],
}


def fry(a: Big, x: float, y: float, kind: str = "a") -> None:
    """물동이에서 고개를 내민 새끼. 따로 외곽선을 둘러 서로 엉기지 않게 한다"""
    c = Cv(a.w, a.h).grid(round(x) - 3, round(y) - 3, FRY[kind], FRY_C).outline()
    a.cv.paste(c, 0, 0)


def jar(a: Big, x: float, y: float, rot: float = 0, kids: str = "aab", lift: Sequence[float] = (0, 0, 0)) -> None:
    """새끼가 든 물동이. (x, y)는 바닥 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    a.ell(x, y - 7.6, 9.4, 2.6, [WATER[2], WATER[3]], sep=INK, full=True)
    spots = [a.at(x + u, y - 10.6 - k) for u, k in zip((-6.6, 6.6, 0), (lift[0], lift[2], lift[1]))]
    for (u, v), k in zip(spots, (kids[0], kids[2], kids[1])):
        fry(a, u, v, k)
    m = a.puff(a.shape([(x - 10, y - 6.4), (x + 10, y - 6.4), (x + 10.4, y - 3.4), (x + 6.6, y), (x - 6.6, y), (x - 10.4, y - 3.4)]), JAR, 5, sep=INK, full=True, bias=0.06)
    a.limb([(x - 10, y - 6.8), (x, y - 5.8), (x + 10, y - 6.8)], [1.2, 1.2, 1.2], JAR[1:], sep=INK, full=True, bias=0.2)
    a.line([(x - 8, y - 3.4), (x - 7, y - 2)], FOX[3], m)
    a.ang, a.piv, a.off = keep


def mom_head(a: Big, x: float, y: float, rot: float, eye: str, mouth: str) -> None:
    """납작하고 넓은 머리. 입이 귀밑까지 찢어졌다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    fan(a, x + 9, y + 2, -8 - rot, 7.4, 48, SCALE_LIT[1:], 0.9, 3, 2.4)
    m = a.puff(a.shape([(x - 15, y + 1.6), (x - 10, y - 4), (x - 2, y - 6.6), (x + 8, y - 6), (x + 12, y), (x + 9, y + 6.6), (x - 2, y + 7.6), (x - 12, y + 5.6)]), SCALE, 6, sep=INK, full=True, bias=0.2)
    # 비단뱀 같은 얼룩과 뺨의 줄
    for u, v, r in ((8, -4, 2.2), (9.6, 1.4, 2), (4, -6.4, 1.8)):
        a.ell(x + u, y + v, r, r * 0.8, [NIGHT[0]], clip=m)
        a.px([(x + u - 1, y + v - r - 0.2), (x + u, y + v - r - 0.2)], NIGHT[4])
    chin = m & a.shape([(x - 17, y + 3), (x + 2, y + 4), (x + 7, y + 10), (x - 14, y + 10)], False)
    swap(a, chin, SCALE, [IV[0], IV[1], IV[2], IV[3]])
    if mouth == "shut":
        a.line([(x - 14, y + 3), (x - 6, y + 4.4), (x + 3, y + 3.6), (x + 5, y + 5)], INK, m)
    elif mouth == "grit":
        a.poly([(x - 13, y + 2.4), (x + 3, y + 2.4), (x + 3, y + 6), (x - 11, y + 6)], INK)
        for i in range(5):
            a.px([(x - 11 + i * 3, y + 3), (x - 10 + i * 3, y + 3), (x - 11 + i * 3, y + 5), (x - 10 + i * 3, y + 5)], WHITE)
    else:
        a.puff(a.shape([(x - 14, y + 3), (x - 4, y + 2.6), (x + 4, y + 4), (x + 1, y + 9), (x - 6, y + 11), (x - 12, y + 9)]), [RED[0]], 3, sep=INK, full=True)
        a.ell(x - 5, y + 8.6, 4, 1.8, [ROSE[1], ROSE[2]])
        a.px([(x - 11, y + 4), (x - 11, y + 5), (x + 0, y + 4), (x + 0, y + 5), (x - 7, y + 4)], WHITE)
    e = a.at(x - 2.6, y - 1.6)
    a.pose()
    face(a, *e, MOM_EYE[eye], MOM)
    a.ang, a.piv, a.off = keep


def bare_arm(a: Big, pts: Sequence[Pt], roll: float = 0.42) -> None:
    """걷어붙인 소매와 검은 팔뚝"""
    a.limb(pts, [3.2, 3, 2.4], SCALE_LIT, sep=INK, full=True, bias=0.06)
    s = spline(pts, 20)
    n = int(len(s) * roll)
    e = s[n]
    a.limb([tuple(s[0]), tuple(s[n // 2]), tuple(e)], [3.4, 3.8, 3.8], JACKET, sep=INK, full=True)
    d = s[min(len(s) - 1, n + 2)] - s[max(0, n - 2)]
    d = d / max(1e-6, float(np.hypot(*d)))
    a.limb([(e[0] - d[1] * 3.2, e[1] + d[0] * 3.2), (e[0] + d[1] * 3.2, e[1] - d[0] * 3.2)], [1.5, 1.5], [RED[1], RED[2], RED[3]], sep=INK, full=True)


def fist(a: Big, x: float, y: float) -> None:
    a.ell(x, y, 2.7, 2.5, SCALE_LIT[1:], sep=INK, full=True, bias=0.16)


def mom_body(a: Big, x: float, top: float, low: float, tail: float = 0) -> None:
    """저고리와 치마. 치마 뒤로 얼룩진 꼬리가 나온다"""
    a.limb([(x + 4, low - 9), (x + 12, low - 3), (x + 17, low - 4 - tail)], [5, 3.6, 2.4], SCALE_LIT, sep=INK, full=True)
    fan(a, x + 16, low - 4 - tail, 24 + tail * 5, 6.4, 60, SCALE_LIT, 0.92, 4, 2)
    h = low - top
    m = gown(a, [(x - 7, top + h * 0.42), (x + 8, top + h * 0.42), (x + 11, top + h * 0.72), (x + 13, low), (x - 12, low), (x - 10, top + h * 0.72)], SKIRT)
    for u, v in ((-4, -7), (0, -1), (4, 6), (7, 10)):
        a.line([(x + u, top + h * 0.5), (x + v, low)], SKIRT[0], m)
    a.line([(x - 12, low - 1), (x + 13, low - 1)], IV[3], m)
    j = gown(a, [(x - 6, top), (x + 7, top), (x + 9, top + h * 0.3), (x + 8, top + h * 0.52), (x - 7, top + h * 0.52), (x - 8, top + h * 0.3)], JACKET)
    a.line([(x + 2, top), (x - 4, top + h * 0.5)], RED[2], j)
    a.line([(x + 3, top), (x - 3, top + h * 0.5)], RED[1], j)


def snakehead(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        mom_body(a, 23, 27 + b, 44.6, b * 4)
        jar(a, 22, 15.4 + b, 0, "aaa" if not b else "bab", (0, 0.6, 0) if not b else (1.6, -1, 1.6))
        # 한 손은 물동이, 한 손은 허리
        bare_arm(a, [(30, 29 + b), (38, 25 + b), (35, 13 + b)], 0.4)
        fist(a, 33.6, 11 + b)
        mom_head(a, 21, 21.6 + b, 0, "blink" if b else "stern", "shut")
        bare_arm(a, [(16, 31.6 + b), (8, 35 + b), (13, 39)], 0.4)
        fist(a, 14, 39.4)
    elif f == 2:
        # 물동이를 두 손으로 꽉 잡고 몸을 낮춘다
        mom_body(a, 25, 29, 44.6, 2)
        jar(a, 23, 18.6, -4, "bbb", (-2.4, -2.4, -2.4))
        mom_head(a, 22, 25, -6, "glare", "grit")
        bare_arm(a, [(33, 33), (42, 28), (35, 16)], 0.36)
        fist(a, 34, 14)
        bare_arm(a, [(16, 35), (5, 29), (11, 17)], 0.34)
        fist(a, 12, 15)
    elif f == 3:
        # 물동이는 뒤로 돌려 안고 머리부터 들이받는다
        a.limb([(34, 36), (41, 41), (44, 38)], [5, 3.4, 2.2], SCALE_LIT, sep=INK, full=True)
        fan(a, 43, 38, 50, 6, 60, SCALE_LIT, 0.9, 4, 2)
        a.pose(-46, (28, 40))
        gown(a, [(21, 28), (35, 27), (39, 36), (43, 45), (20, 46), (18, 37)], SKIRT, [[(26, 30), (24, 45)], [(31, 30), (34, 45)]])
        gown(a, [(21, 15), (34, 15), (36, 24), (35, 30), (20, 30), (19, 23)], JACKET)
        a.pose()
        jar(a, 34, 19, 18, "aoa", (1, 1.6, 0))
        bare_arm(a, [(24, 27), (33, 28), (39, 22)], 0.4)
        fist(a, 40, 20)
        mom_head(a, 14.6, 28, -12, "glare", "grit")
        bare_arm(a, [(22, 34), (17, 41), (24, 43)], 0.42)
        fist(a, 25, 42.6)
    else:
        # 물동이가 기울어 새끼들이 튀어 오른다
        a.pose(8, (24, 44))
        mom_body(a, 25, 26, 44, 5)
        a.pose()
        jar(a, 29, 17, 30, "ooo", (2, 2, 0))
        bare_arm(a, [(33, 32), (41, 33), (43, 26)], 0.4)
        fist(a, 43, 24)
        mom_head(a, 22, 23.6, 10, "ouch", "open")
        bare_arm(a, [(17, 35), (8, 36), (4.6, 28)], 0.36)
        fist(a, 4.6, 26)
    plug(a, 2)
    a = land(a)
    if f == 2:
        dash(a, [[(2, 20), (5, 22)], [(3, 11), (6, 14)], [(43, 10), (46, 7)]])
    elif f == 3:
        dash(a, [[(2, 20), (5, 23)], [(1, 27), (1, 31)], [(3, 39), (6, 36)]], BRASS[3])
        drop(a, 18, 9)
        drop(a, 44, 28)
    elif f == 4:
        drop(a, 13, 8, 1)
        drop(a, 5, 14)
        star(a, 10, 4)
    return a


# ================================================================ 전기뱀장어
SLICK = [WATER[0], WATER[1], WATER[2], WATER[3], WATER[4]]
EEL_BELLY = [FOX[0], FOX[1], FOX[2], FOX[3], GLOW]
HOT = [FOX[1], FIRE[2], FIRE[3], BRASS[3], FIRE[4]]
HOT_BELLY = [FIRE[2], FIRE[3], FIRE[4], FIRE[4], WHITE]
EEL_C = {"k": INK, "w": WHITE, "l": WATER[3], "m": RED[0], "t": ROSE[2], "b": BLUE[3], "y": FIRE[4]}
EEL_EYE = {
    # 불이 꺼져 졸린 눈
    "sleepy": [".llll.llll.", "lllllklllll", "kkkkkkkkkkk", "kkkwwkkkwwk", "kwwwwkwwwwk", ".kkkk.kkkk."],
    "blink": [".lll...lll.", "lllll.lllll", "lllll.lllll", "klllk.klllk", ".kkk...kkk."],
    "hard": GLARE,
    "wide": [".kkk..kkk.", "kwwwkkwwwk", "kwkwkkwkwk", "kwwwkkwwwk", ".kkk..kkk."],
    "shut": ["..........", ".kk....kk.", "k..k..k..k", "..........", ".........."],
    "ouch": [".www...www.", "kkwww.wwwkk", "wwkkw.wkkww", "kkwww.wwwkk", ".www...www."],
}


def bulb(a: Big, x: float, y: float, deg: float, lit: int, big: bool = False) -> None:
    """꼬마전구. lit은 0이면 꺼졌고 아니면 빛깔 번호"""
    glass = [[STEEL[1], STEEL[2], STEEL[4]], [FIRE[2], FIRE[3], WHITE], [RED[2], RED[3], GLOW], [FF[1], FF[2], FF[3]]][lit]
    r = 3.6 if big else 2.4 if lit else 2.1
    a.limb([(x, y), polar((x, y), deg, r * 1.1)], [1.7, 1.7] if big else [1, 1], [BRASS[0], BRASS[1], BRASS[2]], sep=INK, full=True)
    # 목이 잘록한 유리알
    c = polar((x, y), deg, r * 2.1)
    a.limb([polar((x, y), deg, r * 1.2), c], [r * 0.55, r], glass, sep=INK, full=True, bias=0.05)
    if big:
        a.px([(c[0] - 2, c[1] - 1), (c[0] - 1, c[1] - 2)], WHITE)
        # 속에 필라멘트를 찍으면 글자나 해골로 읽히므로 비워 둔다


def eel_body(a: Big, pts: Sequence[Pt], radii: Sequence[float], hot: bool, wraps: Sequence[float], sides: Sequence[int], paddle: float) -> None:
    """매끈한 몸통과 납작한 꼬리. wraps는 전깃줄이 감긴 자리"""
    skin, belly = (HOT, HOT_BELLY) if hot else (SLICK, EEL_BELLY)
    t = lay(a, pts, radii)
    # 배를 따라 이어진 띠 같은 지느러미가 꼬리에서 납작한 노로 벌어진다
    x, y, _ = t.s[-1]
    d = t.heading(1)
    tip = polar((float(x), float(y)), d, paddle)
    # 가운데가 넓고 끝이 뾰족한 지느러미. 끝이 뭉툭하면 벙어리장갑으로 보인다
    mid, w = polar((x, y), d, paddle * 0.55), paddle * 0.52
    m = a.puff(a.shape([polar((x, y), d + 90, 2.4), polar(mid, d + 90, w), polar(tip, d, paddle * 0.42), polar(mid, d - 90, w), polar((x, y), d - 90, 2.4)]), skin[:4], 3, sep=INK, full=True, bias=0.05)
    a.line([(x, y), polar(tip, d, paddle * 0.2)], skin[0], m)
    # 살은 뿌리에서 부챗살로 편다. 가운데 줄기에서 갈라지면 나뭇잎이 된다
    for s in (1, -1):
        a.line([polar((x, y), d + s * 40, paddle * 0.2), polar((x, y), d + s * 25, paddle * 0.95)], skin[1], m)
    a.limb(pts, radii, skin, sep=INK, full=True, bias=0.02)
    swap(a, t.mask & (t.u > 0.42), skin, belly)
    # 젖은 윤기
    paint(a, t.mask & (np.abs(t.u + 0.5) < 0.13) & ((t.run // 5) % 3 != 2), WHITE if hot else WATER[4])
    for i, (k, s) in enumerate(zip(wraps, sides)):
        # 검은 줄이면 몸이 마디로 끊겨 보인다. 붉은 전깃줄을 비스듬히 감는다
        a.line([t.spot(k - 0.045, -1), t.spot(k - 0.01, -0.3), t.spot(k + 0.01, 0.4), t.spot(k + 0.045, 1)], RED[2], t.mask)
        z = t.spot(k, s * 0.3)
        bulb(a, *z, t.heading(k) + (90 if s < 0 else -90), 0 if not hot else 1 + i % 3)


def eel_head(a: Big, x: float, y: float, rot: float, eye: str, mouth: str, hot: bool, beard: float, lamp: bool = True) -> None:
    """넓적한 머리. 정수리에 큰 전구를 얹었다. beard는 수염이 선 정도"""
    a.pose(rot, (x, y))
    skin, belly = (HOT, HOT_BELLY) if hot else (SLICK, EEL_BELLY)
    if lamp:
        bulb(a, x + 2, y - 6.6, 84, 1 if hot else 0, True)
    m = a.puff(a.shape([(x - 11, y + 1), (x - 9, y - 4.4), (x - 2, y - 7), (x + 6, y - 6), (x + 10, y), (x + 7, y + 6), (x - 2, y + 7), (x - 9, y + 5)]), skin, 6, sep=INK, full=True, bias=0.06)
    swap(a, m & a.shape([(x - 14, y + 4), (x + 2, y + 4), (x + 9, y + 1), (x + 9, y + 10), (x - 14, y + 10)], False), skin, belly)
    if mouth == "shut":
        a.line([(x - 10, y + 2.6), (x - 5, y + 3.6), (x + 2, y + 3)], INK, m)
    elif mouth == "grit":
        a.line([(x - 10, y + 2), (x + 3, y + 2)], INK, m)
        a.line([(x - 9, y + 3), (x + 2, y + 3)], WHITE, m)
        a.line([(x - 9, y + 4), (x + 2, y + 4)], INK, m)
        a.px([(x - 6, y + 3), (x - 3, y + 3), (x, y + 3)], INK)
    else:
        a.puff(a.shape([(x - 11, y + 2), (x - 3, y + 1.6), (x + 4, y + 2), (x + 1, y + 8), (x - 5, y + 9.4), (x - 10, y + 7)]), [RED[0]], 3, sep=INK, full=True)
        a.ell(x - 4, y + 7, 3.4, 1.6, [ROSE[1], ROSE[2]])
        a.px([(x - 9, y + 3), (x - 4, y + 3), (x + 1, y + 3)], WHITE)
    # 수염. 꺼졌을 때는 축 처지고 전기가 오르면 하늘로 선다
    for u, s in ((-10, 1), (-2, -1)):
        q = [(x + u, y + 2), (x + u - 3 * s, y + 4 - beard * 6), (x + u - 2.4 * s, y + 10 - beard * 19)]
        if u == -2:
            if beard > 0.5:
                continue
            q = [(x + 1, y + 4), (x + 1.6, y + 8), (x - 0.4, y + 12)]
        a.limb(q, [0.9, 0.8, 0.6], HOT[2:] if hot else [WATER[3], WATER[4]], sep=INK, full=True)
    if beard > 0.5 and mouth != "grit":
        a.limb([(x - 11, y + 3), (x - 14, y + 1), (x - 14.6, y - 5)], [0.9, 0.8, 0.6], HOT[2:] if hot else [WATER[3], WATER[4]], sep=INK, full=True)
    e = a.at(x - 1.6, y - 1.8)
    a.pose()
    c = dict(EEL_C, l=WATER[4])
    face(a, *e, EEL_EYE[eye], c)


def eel(f: int, hot: bool = False) -> Big:
    a = Big(FW, FH)
    look = "wide" if hot else "sleepy"
    beard = 1.0 if hot else 0.0
    if f in (0, 1):
        b = f
        pts = [(18, 18 + b), (29, 15 + b * 1.4), (37, 21 + b), (36, 32), (27, 38.6), (17, 38 - b * 3)]
        eel_body(a, pts, [6, 6.2, 6.2, 5.8, 4.8, 3], hot, (0.24, 0.42, 0.6, 0.78), (-1, -1, 1, 1), 10)
        eel_head(a, 16, 19 + b * 2, 0, ("shut" if hot else "blink") if b else look, "open" if hot and not b else "shut", hot, beard - b * 0.12)
    elif f == 2:
        # 몸을 움츠려 떨며 불꽃을 튀긴다
        pts = [(18, 23), (29, 20), (37, 25), (36, 34), (27, 39), (18, 36), (12, 38)]
        eel_body(a, pts, [6, 6.6, 6.6, 5.8, 5, 4, 2.8], hot, (0.2, 0.38, 0.56, 0.74), (-1, -1, 1, 1), 8)
        eel_head(a, 17, 23, -8, "hard", "grit", hot, 1.0 if hot else 0.6)
    elif f == 3:
        # 뒷몸으로 버티고 납작한 꼬리를 앞으로 휘감는다
        pts = [(34, 15), (40, 22), (39, 33), (29, 39.4), (17, 38), (8, 30), (7, 19)]
        eel_body(a, pts, [6, 6, 6, 5.6, 4.8, 3.8, 2.8], hot, (0.2, 0.4, 0.58, 0.76), (-1, 1, 1, 1), 13)
        eel_head(a, 30, 18, 4, "hard", "open", hot, 0.3)
    else:
        # 합선이 나서 뻣뻣하게 뒤로 젖혀졌다
        pts = [(23, 18), (33, 19), (38, 27), (34, 36), (24, 39), (15, 36)]
        eel_body(a, pts, [6, 6.2, 6.2, 5.6, 4.6, 3], hot, (0.24, 0.42, 0.6, 0.78), (-1, -1, 1, 1), 10)
        eel_head(a, 23, 19, 20, "ouch", "open", hot, 0.3, False)
    plug(a, 2)
    a = land(a)
    if hot and f in (0, 1):
        dash(a, [[(5, 5), (8, 8)], [(28, 2), (28, 4)], [(43, 8), (46, 5)], [(2, 28), (5, 28)], [(20, 28), (23, 30)]] if f == 0 else [[(3, 9), (6, 11)], [(24, 1), (24, 3)], [(41, 6), (43, 3)], [(6, 31), (9, 30)], [(24, 29), (26, 27)]], FIRE[4])
    if f == 2:
        for q in ([(4, 13), (7, 16), (4, 18), (7, 21)], [(43, 10), (41, 13), (44, 14), (42, 17)]):
            zap(a, q)
    elif f == 3:
        for q in ([(16, 5), (13, 9), (17, 10), (14, 14)],) + (([(4, 36), (7, 39), (4, 41), (6, 43)],) if hot else ()):
            zap(a, q)
    elif f == 4:
        def burst(c: Big) -> None:
            bulb(c, 11, 12, 140, 0, True)
        over(a, burst)
        for x, y, r in ((30, 8, 2.6), (34, 4, 1.8)):
            over(a, lambda c, x=x, y=y, r=r: c.ell(x, y, r, r * 0.9, [IV[1], IV[2], IV[3]]))
        star(a, 6, 22)
        star(a, 42, 5)
    return a


# ================================================================ 등용문 잉어: 물
FOAM = [WATER[3], WATER[4], FF[3], WHITE]


def foam(a: Big, items: Sequence[tuple[float, float, float]]) -> None:
    """흰 물거품 송이. 외곽선은 송이 전체의 둘레에만 두른다"""
    m = np.zeros((a.h, a.w), bool)
    # 반지름이 정수면 원의 네 끝에 한 점이 튀어나온다. 송이마다 크기도 조금씩 다르게 한다
    items = [(x, y - (i % 3 == 1) * 1.4, math.floor(r * (1.2 if i % 2 else 0.95)) + 0.45) for i, (x, y, r) in enumerate(items)]
    for x, y, r in items:
        m |= np.hypot(a.xx - x, a.yy - y) <= r
    a._sep(m, INK, True)
    for x, y, r in items:
        a.ell(x, y, r, r, FOAM[1:], bias=0.3, clip=m)


def pool(a: Big, x: float, rx: float, ph: float = 0) -> np.ndarray:
    """폭포 아래 물웅덩이"""
    m = a.ell(x, 131.6, rx, 9.2, [WATER[1], WATER[2]], sep=INK, full=True, bias=0.3)
    for k, c in ((0.82, WATER[3]), (0.6, WATER[4])):
        q = np.hypot((a.xx - x) / (rx * k), (a.yy - 130.6) / (9 * k))
        w = np.abs(q - 1) < 0.07 + 0.03 * np.sin(a.xx * 0.5 + ph)
        paint(a, m & w & (np.sin(a.xx * 0.21 + ph * 2 + k * 9) > -0.3), c)
    return m


def jet(a: Big, x: float, top: float, w0: float, w1: float, ph: float) -> None:
    """바닥까지 이어진 흰 물기둥. 결이 세로로 흐른다"""
    y = a.yy
    f = np.clip((y - top) / (132 - top), 0, 1)
    half = w0 + (w1 - w0) * f**2 + 1.3 * np.sin(y * 0.42 + ph)
    u = (a.xx - x) / np.maximum(half, 1)
    m = (np.abs(u) <= 1) & (y >= top) & (y <= 134)
    a._sep(m, INK, True)
    v = np.sin(u * 8.4 + 0.5 * np.sin(y * 0.13 + ph) + ph)
    idx = np.where(v > 0.35, 3, np.where(v > -0.45, 2, 1))
    # 빠르게 떨어지는 물이라 결이 군데군데 끊긴다
    idx = np.where((np.sin(y * 0.33 + np.floor(u * 4) * 2.1 + ph * 3) > 0.82), 3, idx)
    idx = np.where(np.abs(u) > 0.84, 0, idx)
    idx = np.where((u < -0.62) & (u > -0.84), 3, idx)
    a._put(m, a._tidy(m, idx), FOAM)


def splash(a: Big, pts: Sequence[tuple[int, int, int]]) -> None:
    for x, y, k in pts:
        drop(a, x, y, k)


def surge(a: Big, x: float, y: float, h: float, s: int = 1, k: float = 1) -> None:
    """솟구쳐 앞으로 말리는 물벼락. (x, y)는 밑동, s가 1이면 왼쪽으로 말린다"""
    def q(u: float, v: float) -> Pt:
        return (x + s * u * k, y - v * h)
    m = a.puff(a.shape([q(12, 0), q(12, 0.36), q(8, 0.7), q(-2, 0.94), q(-14, 1), q(-23, 0.88), q(-25, 0.7), q(-20, 0.64), q(-17, 0.74), q(-11, 0.76), q(-8, 0.62), q(-10, 0.34), q(-14, 0)]), [WATER[1], WATER[2], WATER[3], WATER[4]], 9, sep=INK, full=True, bias=0.1)
    for u0, u1 in ((5, 0), (-1, -6)):
        a.limb([q(u0, 0.04), q(u0, 0.4), q(u1, 0.72), q(u1 - 8, 0.86)], [1, 1.3, 1.2, 0.5], [WATER[4], FF[3]], clip=m)
    foam(a, [(*q(-23, 0.72), 4.2 * k), (*q(-25, 0.84), 4.4 * k), (*q(-19, 0.94), 4.6 * k), (*q(-11, 1), 4 * k), (*q(-28, 0.76), 2.6 * k), (*q(-18, 0.66), 2.6 * k)])


# ================================================================ 등용문 잉어: 몸
KOI = [RED[0], RED[1], RED[2], RED[3], FOX[3]]
MILK = [IV[1], IV[2], IV[3], WHITE, WHITE]
FINS = [RED[1], RED[2], RED[3], FOX[3]]
MANE = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
HORN = [DIRT[2], PAPER[1], PAPER[3], GLOW]
CLOTH = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
BAND = [IV[1], IV[2], IV[3], WHITE]


def orb(a: Big, x: float, y: float, r: float, kind: str, s: int, skin: Ramp) -> None:
    """눈. s는 바깥쪽이라 왼쪽 눈이 -1"""
    if kind in ("shut", "happy"):
        m = a.ell(x, y, r, r * 0.9, skin, sep=INK, full=True, bias=0.3)
        d = 1 if kind == "shut" else -1
        for k in (0, 1):
            a.line([(x - r + 1, y + k), (x - r * 0.4, y + d * 2 + k), (x + r * 0.4, y + d * 2 + k), (x + r - 1, y + k)], INK, m)
        return
    if kind == "ouch":
        a.ell(x, y, r, r, [IV[2], IV[3]], sep=INK, full=True, bias=0.3)
        for k in (0, 1):
            a.line([(x + s * (r - 2), y - r * 0.6 + k), (x - s * (r - 2.4), y + k), (x + s * (r - 2), y + r * 0.6 + k)], INK)
        return
    m = a.ell(x, y, r, r, [IV[2], WHITE, WHITE], sep=INK, full=True, bias=0.4)
    if kind == "spin":
        a.line([polar((x, y), t * 38, 0.6 + t * (r - 1.6) / 18) for t in range(19)], INK)
        return
    look = {"set": (-1.8, 0), "up": (-1.4, -1.6), "mad": (-2, 0.8), "calm": (-1.6, 0.2)}[kind]
    c = (x + look[0], y + look[1])
    a.ell(*c, r * 0.52, r * 0.58, [INK], clip=m)
    a.px([(c[0] - 1, c[1] - 2), (c[0], c[1] - 2), (c[0] - 1, c[1] - 1)], WHITE)
    if kind != "calm":
        # 안쪽으로 내리꽂힌 눈꺼풀
        cut = y - r * (0.34 if kind != "mad" else 0.2) - (a.xx - x) * (0.42 * s)
        paint(a, m & (a.yy < cut), skin[2])
        paint(a, m & (np.abs(a.yy - cut) < 0.8), INK)


def bundle(a: Big, x: float, y: float, rot: float = 0) -> None:
    """젖은 책 보따리. 보자기 위로 책 등이 비죽 나왔다. (x, y)는 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    # 두께와 길이가 다른 책 세 권
    for u, v, w, c in ((-0.6, -9, 13, BLUE), (1.4, -14, 11, LACQ), (-2.4, -19, 9, TEAL)):
        a.poly([(x + u - w, y + v - 2), (x + u + w, y + v - 2), (x + u + w, y + v + 2.6), (x + u - w, y + v + 2.6)], c[2], sep=INK, full=True)
        a.line([(x + u - w, y + v - 2), (x + u + w, y + v - 2)], c[3])
        # 책장은 왼쪽이 트이고 오른쪽 책등에서 막힌다
        for k in (0, 1, 2):
            a.line([(x + u - w, y + v + k - 0.6), (x + u + w - 4, y + v + k - 0.6)], [PAPER[3], PAPER[2], PAPER[3]][k])
    m = a.puff(a.shape([(x - 14, y - 7), (x - 5, y - 9), (x + 5, y - 9), (x + 14, y - 7), (x + 16, y + 3), (x + 11, y + 11), (x, y + 13), (x - 11, y + 11), (x - 16, y + 3)]), CLOTH, 8, sep=INK, full=True, bias=0.06)
    for p in ([(x - 2, y - 3), (x - 9, y + 4), (x - 11, y + 10)], [(x + 2, y - 3), (x + 9, y + 4), (x + 12, y + 9)], [(x, y - 2), (x - 1, y + 5), (x - 2, y + 11)]):
        a.fold(p, m, CLOTH, 1)
    for s in (-1, 1):
        a.limb([(x, y - 3), (x + s * 6, y - 7), (x + s * 11, y - 3)], [2, 3.4, 1], CLOTH, sep=INK, full=True, bias=0.12)
    a.ell(x, y - 3, 3.45, 3.2, CLOTH, sep=INK, full=True, bias=0.16)
    a.ang, a.piv, a.off = keep


def whisker(a: Big, pts: Sequence[Pt], w: float = 1.5) -> None:
    """수염. 밝은 상아빛으로 곧게 내리면 바다코끼리의 엄니로 보이므로 짙은 빛으로 말아 올린다"""
    a.limb(pts, [w, *[w * 0.9] * (len(pts) - 2), 0.8], [FOX[1], FOX[2], FOX[3]], sep=INK, full=True)


def ribbon(a: Big, pts: Sequence[Pt]) -> None:
    """머리띠의 납작한 끝자락. 끝으로 갈수록 넓어지고 제비 꼬리로 갈라진다"""
    s = spline(pts, 8)
    g = np.gradient(s, axis=0)
    g = g / np.linalg.norm(g, axis=1, keepdims=True)
    w = np.linspace(1.6, 3.8, len(s))[:, None]
    n = np.stack([-g[:, 1], g[:, 0]], 1) * w
    e = s[-1] - g[-1] * 4
    m = a.puff(a.shape([*map(tuple, s + n), tuple(e), *map(tuple, (s - n)[::-1])], False), BAND, 3, sep=INK, full=True, bias=0.1)
    a.line([tuple(p) for p in s[2:-4]], BAND[1], m)


def antler(a: Big, x: float, y: float, k: float, far: bool) -> None:
    """k가 작으면 갓 돋은 뿔, 크면 가지 친 뿔"""
    c = HORN[:3] if far else HORN
    if k < 0.6:
        a.limb([(x, y), (x + 3, y - 5), (x + 7, y - 8)], [3.4, 2.6, 1], c, sep=INK, full=True)
        return
    a.limb([(x + 6, y - 9), (x + 3, y - 15), (x + 5, y - 20)], [2, 1.8, 0.7], c, sep=INK, full=True)
    a.limb([(x, y), (x + 5, y - 8), (x + 14, y - 13), (x + 24, y - 13)], [3.6, 3, 2.3, 0.8], c, sep=INK, full=True)
    a.limb([(x + 14, y - 13), (x + 18, y - 19)], [1.8, 0.7], c, sep=INK, full=True)


def tress(a: Big, x: float, y: float, items: Sequence[tuple[float, float, float]]) -> None:
    """금빛 갈기. (각도, 길이, 휨)"""
    for d, ln, bend in items:
        p, q = polar((x, y), d, ln * 0.55), polar((x, y), d + bend, ln)
        a.limb([(x, y), p, q], [5, 4.6, 0.6], MANE, sep=INK, full=True, bias=0.05)


@dataclass
class Look:
    """한 칸의 자세"""

    spine: Sequence[Pt]
    radii: Sequence[float]
    head: tuple[float, float, float]
    eye: str
    mouth: str
    tail: tuple[float, float, float, float] | None
    bag: tuple[float, float, float] | None
    strap: Sequence[Pt] | None
    near: Sequence[Pt]
    far: Sequence[Pt]
    near_deg: float = 150
    far_deg: float = 150
    sway: float = 0
    fin: tuple[float, float, float] = (0.2, 0.74, 13)
    pelvic: tuple[float, float] | None = (0.62, -20)
    fan_first: bool = True
    marks: Sequence[tuple[float, float, float, float]] = field(default=((0.3, -0.5, 0.09, 0.42), (0.6, -0.2, 0.08, 0.5), (0.84, -0.6, 0.07, 0.5)))


def carp_head(a: Big, x: float, y: float, rot: float, eye: str, mouth: str, horn: float = 0, sway: float = 0) -> None:
    """붉은 이마, 흰 볼, 두툼한 입술. (x, y)는 머리 가운데. horn이 0보다 크면 뿔이 난다"""
    a.pose(rot, (x, y))
    dragon = horn >= 1
    if dragon:
        tress(a, x + 12, y - 4, ((62, 30, -18), (38, 36, -20), (12, 38, -16), (-14, 34, -18), (-40, 28, -18)))
    # 머리띠 끝자락이 뒤로 날린다
    for dy, s in ((5, -1), (0, 1)):
        ribbon(a, [(x + 17, y - 9 + dy * 0.4), (x + 26, y - 13 + dy * 1.4 + sway * 0.2), (x + 38, y - 12 + dy * 2.6 + sway * 0.6 * s)])
    if horn:
        antler(a, x - 8, y - 15, horn, True)
    # 뺨 뒤에 귀처럼 펼친 지느러미
    fan(a, x + 15, y + 6, -14 - rot - sway * 2, 15, 40, FINS, 0.86, 4, 4)
    m = a.puff(a.shape([(x - 30, y + 5), (x - 26, y - 4), (x - 14, y - 14), (x + 3, y - 19), (x + 15, y - 15), (x + 22, y - 4), (x + 20, y + 9), (x + 10, y + 17), (x - 6, y + 18), (x - 21, y + 14)]), KOI, 14, sep=INK, full=True, bias=0.02)
    low = m & a.shape([(x - 34, y + 1), (x - 22, y + 1), (x - 6, y + 5), (x + 5, y + 5), (x + 8, y + 1), (x + 10, y + 8), (x + 6, y + 24), (x - 34, y + 24)])
    swap(a, low, KOI, MILK)
    # 아가미 덮개. 붉은 속살이 한 줄 비친다
    g = [(x + 8, y - 10), (x + 14, y - 1), (x + 12, y + 9), (x + 4, y + 17)]
    paint(a, a.wedge([(u + 2, v) for u, v in g], 1.2, 0.8) & m, ROSE[1])
    paint(a, a.wedge(g, 0.8, 0.8) & m, RED[0])
    if horn:
        antler(a, x + 5, y - 16, horn, False)
    # 입
    lip = [ROSE[0], ROSE[1], ROSE[2], GLOW]
    x -= 4
    if mouth == "smile":
        # 입꼬리만 올린 의젓한 웃음
        a.puff(a.shape([(x - 27, y + 7), (x - 21, y + 3), (x - 12, y + 4), (x - 3, y + 3), (x + 1, y + 5), (x - 4, y + 11), (x - 13, y + 14.6), (x - 23, y + 13)]), lip, 5, sep=INK, full=True, bias=0.16)
        a.line([(x - 26, y + 8), (x - 18, y + 9.6), (x - 8, y + 8.4), (x - 1, y + 4.6)], INK)
        for u in (-20, -9):
            a.poly([(x + u - 1.6, y + 9), (x + u + 2, y + 9), (x + u, y + 13)], WHITE, sep=INK, full=True)
    elif mouth == "grit":
        a.puff(a.shape([(x - 27, y + 6), (x - 22, y + 2.4), (x - 13, y + 3), (x - 5, y + 5), (x - 3, y + 10), (x - 9, y + 15), (x - 19, y + 15.6), (x - 26, y + 12)]), lip, 5, sep=INK, full=True, bias=0.1)
        t = a.puff(a.shape([(x - 24, y + 6), (x - 14, y + 6), (x - 7, y + 7.6), (x - 8, y + 11.4), (x - 15, y + 12.6), (x - 23, y + 11.4)], False), [WHITE], 3, sep=INK, full=True)
        a.line([(x - 25, y + 9), (x - 6, y + 9.4)], INK, t)
        for u in (-20, -15.4, -11):
            a.line([(x + u, y + 5), (x + u, y + 13)], IV[0], t)
        a.line([(x - 25, y + 9), (x - 6, y + 9.4)], INK, t)
    elif mouth in ("roar", "wail"):
        d = 4 if mouth == "roar" else 2
        a.puff(a.shape([(x - 28, y + 5), (x - 21, y + 0.6), (x - 11, y + 1), (x - 2, y + 4), (x - 1, y + 12), (x - 7, y + 18 + d), (x - 18, y + 19 + d), (x - 26, y + 14 + d * 0.5)]), lip, 5, sep=INK, full=True, bias=0.1)
        t = a.puff(a.shape([(x - 24, y + 6.4), (x - 15, y + 4), (x - 6, y + 6), (x - 4.6, y + 12), (x - 9, y + 15 + d), (x - 18, y + 15.6 + d), (x - 23, y + 12 + d * 0.5)]), [RED[0]], 3, sep=INK, full=True)
        a.ell(x - 13, y + 15 + d, 6.6, 4, [ROSE[1], ROSE[2]], clip=t)
        if mouth == "roar":
            for u in (-21, -9):
                a.poly([(x + u - 2, y + 5), (x + u + 2.4, y + 5), (x + u, y + 10)], WHITE)
    else:
        # 헤벌어진 입과 늘어진 혀
        a.puff(a.shape([(x - 26, y + 7), (x - 18, y + 3), (x - 8, y + 4), (x - 3, y + 9), (x - 8, y + 15), (x - 19, y + 16)]), lip, 5, sep=INK, full=True, bias=0.1)
        a.ell(x - 14, y + 9.6, 7, 3.4, [RED[0]], sep=INK, full=True)
        a.limb([(x - 16, y + 10), (x - 19, y + 17), (x - 18, y + 21)], [3, 3.2, 2.6], [ROSE[1], ROSE[2]], sep=INK, full=True)
    # 턱수염 두 가닥
    v = 6 if mouth in ("roar", "wail") else 0
    # 앞 가닥은 앞으로, 뒤 가닥은 뺨 밑으로 말려 올라간다. 칸 밖으로 나가지 않는 만큼만 뻗는다
    rx, ry = x - 23, y + 12 + v * 0.5
    k = max(0.4, min(1.35 if dragon else 1, (a.at(rx, ry)[0] - 5) / 12))
    sw = sway * 0.5
    whisker(a, [(rx, ry), (rx - 6 * k, ry + 7 * k), (rx - 11 * k, ry + 4 * k + sw), (rx - 10 * k, ry - 4 * k + sw)], 1.5)
    k = 1.35 if dragon else 1
    rx, ry = x - 7, y + 14 + v * 0.8
    whisker(a, [(rx, ry), (rx + 1, ry + 7 * k), (rx + 8 * k, ry + 11 * k + sw), (rx + 13 * k, ry + 6 * k + sw)], 1.5)
    x += 4
    # 이마를 질끈 맨 머리띠와 붉은 점
    b = a.limb([(x - 24, y - 7),(x - 12, y - 11.6), (x + 3, y - 14), (x + 17, y - 11)], [2.8, 3.2, 3.2, 2.8], BAND, sep=INK, full=True, clip=m)
    a.ell(x - 9, y - 12.4, 2.6, 2.6, [RED[2]], clip=b)
    a.limb([(x + 17, y - 10), (x + 21, y - 8)], [3, 3], BAND, sep=INK, full=True)
    # 콧구멍
    a.px([(x - 25, y), (x - 24, y)], RED[0])
    l, h = a.at(x - 12.6, y - 2.6), a.at(x + 2.4, y - 2)
    # 볼에 붙인 반창고
    a.limb([(x + 5, y + 9.4), (x + 10, y + 7.4)], [1.7, 1.7], [PAPER[1], PAPER[2], PAPER[3]], sep=INK, full=True)
    a.px([(x + 7, y + 9), (x + 8, y + 8)], DIRT[3])
    a.pose()
    orb(a, *l, 5.2, eye, -1, KOI)
    orb(a, *h, 6.4, eye, 1, KOI)


def fin_arm(a: Big, pts: Sequence[Pt], deg: float, far: bool = False, claw: bool = False) -> None:
    """지느러미 팔. 끝이 네 갈래 손가락이다"""
    c = KOI[:4] if not far else [RED[0], RED[1], RED[1], RED[2]]
    hx, hy = pts[-1]
    tips = FINS if not far else [RED[1], RED[2], RED[3]]
    for d in (-46, 46, -16, 16):
        q = polar((hx, hy), deg + d, 9.4 if abs(d) < 30 else 8)
        if claw:
            a.limb([q, polar(q, deg + d * 0.8, 4)], [1.7, 0.5], [BRASS[2], BRASS[3], FIRE[4]], sep=INK, full=True)
        a.limb([(hx, hy), q], [2.8, 2.5], tips, sep=INK, full=True, bias=0.1)
    a.limb(pts, [6.4, 5.8, 4.4], c, sep=INK, full=True, bias=0.05)


def carp(a: Big, k: Look, horn: float = 0) -> None:
    dragon = horn >= 1
    # 꼭대기에 가까워지면 지느러미부터 금빛으로 물든다
    fins = MANE[1:] if dragon else [FOX[1], FOX[2], BRASS[3], FIRE[4]] if horn else FINS
    t = lay(a, k.spine, k.radii)
    if k.far:
        fin_arm(a, k.far, k.far_deg, True, dragon)
    if k.tail and k.fan_first:
        fan(a, *k.tail, 56, fins, 0.52, 6, 4)
    crest(a, t, k.fin[0], k.fin[1], lambda f: k.fin[2] * (0.45 + 0.75 * math.sin(math.pi * min(1, f * 0.8 + 0.2))), fins, 8 if not dragon else 17, 0.5, spiky=0.3 if not dragon else 0.62)
    m = a.limb(k.spine, k.radii, KOI, sep=INK, full=True, bias=0.02)
    f = t.run / t.total
    white = np.zeros_like(m)
    for c, u, rl, ru in k.marks:
        # 둘레가 들쭉날쭉해야 비늘에 물든 얼룩으로 보인다
        white |= np.hypot((f - c) / rl, (t.u - u) / ru) + 0.1 * np.sin(t.run * 0.5 + t.u * 5) < 1
    swap(a, m & white, KOI, MILK)
    belly = m & (t.u > 0.46)
    scales(a, t, m & ~belly, (KOI, MILK), 8, 7.2)
    if dragon:
        swap(a, belly, KOI, [FOX[1], FOX[3], PAPER[3], GLOW, WHITE])
        swap(a, belly, MILK, [FOX[1], FOX[3], PAPER[3], GLOW, WHITE])
        paint(a, belly & (t.run % 6 < 1), FOX[1])
        paint(a, m & (np.abs(t.u - 0.46) < 0.05), BRASS[1])
    else:
        swap(a, belly, KOI, MILK)
    if k.tail and not k.fan_first:
        fan(a, *k.tail, 56, fins, 0.52, 6, 4)
    if k.pelvic:
        px, py = t.spot(k.pelvic[0], 0.6)
        fan(a, px, py, t.heading(k.pelvic[0]) + k.pelvic[1], 13, 34, fins, 0.9, 3, 2.4)
    if k.strap:
        a.limb(k.strap, [2.4] * len(k.strap), CLOTH, sep=INK, full=True, clip=m)
    if k.bag:
        bundle(a, *k.bag)
    carp_head(a, *k.head, k.eye, k.mouth, horn, k.sway)
    if k.near:
        fin_arm(a, k.near, k.near_deg, False, dragon)


KOI_R = (17, 20, 17, 12, 7)


# ---------------------------------------------------------------- 첫 줄: 물웅덩이
def in_pool(name: str) -> Big:
    a = Big(KW, KH)
    pool(a, 72, 66, 1.4 if name == "breathe" else 0)
    ring: Sequence[tuple[float, float, float]] = ((66, 131, 4), (72, 133, 4.6), (80, 134, 5), (89, 133, 4.6), (96, 131, 4), (60, 130, 3), (102, 130, 3))
    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        carp(a, Look(
            spine=[(62, 48 + b), (78, 68 + b), (84, 92), (80, 114), (84, 128)], radii=KOI_R,
            head=(52, 40 + b * 2, 2), eye="shut" if b else "set", mouth="grit",
            tail=(112, 134, 62 - b * 22, 25), bag=(104, 58 + b * 2, 14), strap=[(98, 44), (82, 58), (68, 76), (60, 90)],
            near=[(76, 74 + b), (62, 90 + b), (47, 84 + b * 3)], far=[(56, 66 + b), (42, 76 + b), (31, 68 + b * 3)],
            near_deg=140, far_deg=130, sway=b * 6,
        ))
        foam(a, ring)
        foam(a, [(106, 133, 3.4), (112, 134.6, 4), (118, 133, 3)])
    elif name == "ready":
        # 꼬리를 둘둘 감아 용수철로 삼는다
        carp(a, Look(
            spine=[(64, 62), (82, 78), (96, 96), (84, 114), (56, 116), (38, 108)], radii=(17, 20, 18, 14, 10, 6),
            head=(54, 56, -8), eye="mad", mouth="grit",
            tail=(36, 106, 118, 22), bag=(108, 68, 24), strap=[(104, 58), (86, 70), (72, 86), (66, 98)],
            near=[(80, 86), (72, 104), (54, 100)], far=[(56, 76), (42, 86), (30, 80)], near_deg=170, far_deg=150,
            pelvic=None, sway=-4, fin=(0.14, 0.6, 14),
        ))
        foam(a, [(64, 130, 4), (72, 132, 5), (82, 132.6, 5.4), (92, 131, 4.6), (100, 129, 3.6), (56, 129, 3.4)])
    elif name == "strike":
        # 몸을 틀며 꼬리로 후려친다
        carp(a, Look(
            spine=[(94, 56), (106, 80), (94, 104), (66, 106), (44, 92)], radii=KOI_R,
            head=(84, 48, -8), eye="mad", mouth="roar",
            tail=(40, 88, 158, 34), bag=(124, 58, 20), strap=[(120, 48), (108, 62), (94, 78), (88, 92)],
            near=[(104, 78), (112, 96), (126, 100)], far=[(88, 72), (74, 78), (64, 70)], near_deg=-20, far_deg=140,
            pelvic=None, sway=8, fin=(0.2, 0.66, 13), fan_first=False,
        ))
        foam(a, [(78, 130, 4), (86, 132, 5), (96, 132, 5.6), (106, 131, 5), (114, 129, 3.6), (92, 126, 4), (102, 126, 4)])
    elif name == "cast":
        surge(a, 33, 134, 104)
        surge(a, 124, 134, 66, -1, 0.56)
        carp(a, Look(
            spine=[(72, 52), (86, 72), (90, 94), (84, 114), (88, 128)], radii=KOI_R,
            head=(66, 44, 14), eye="mad", mouth="roar",
            tail=None, bag=(112, 64, 18), strap=[(106, 48), (90, 62), (78, 80), (70, 94)],
            near=[(84, 76), (66, 88), (52, 76)], far=[(66, 68), (52, 60), (46, 46)], near_deg=120, far_deg=110, sway=9,
        ))
        foam(a, ring)
        foam(a, [(16, 134, 4), (25, 135, 5), (35, 135, 5), (45, 133.6, 4), (116, 134, 3), (123, 134, 4), (131, 133, 3)])
    elif name == "hurt":
        carp(a, Look(
            spine=[(80, 56), (92, 76), (88, 97), (76, 114), (82, 128)], radii=KOI_R,
            head=(74, 48, 26), eye="ouch", mouth="wail",
            tail=(108, 134, 30, 25), bag=(117, 68, 38), strap=[(110, 56), (96, 66), (82, 82), (74, 96)],
            near=[(86, 80), (70, 96), (50, 98)], far=[(68, 72), (46, 72), (32, 56)], near_deg=190, far_deg=115, sway=-8,
        ))
        foam(a, ring)
        foam(a, [(102, 133, 3.4), (108, 134.6, 4), (114, 133, 3)])
    else:
        # 뒤집혀 떠올라 흰 배를 보인다
        # 바로 선 몸을 그려 위아래로 뒤집는다. 그동안 빛도 아래에서 비추어야 뒤집은 뒤에 위가 밝다
        c = Big(KW, KH)
        _L[1] *= -1
        try:
            carp(c, Look(
                spine=[(54, 94), (76, 92), (97, 92), (112, 102), (120, 116)], radii=KOI_R,
                head=(42, 94, 6), eye="spin", mouth="loll",
                tail=(121, 118, -62, 20), bag=None, strap=None,
                near=[(70, 98), (62, 118), (46, 122)], far=[(52, 100), (38, 120), (22, 118)], near_deg=196, far_deg=200,
                pelvic=(0.62, -30), sway=5, fin=(0.3, 0.6, 7),
            ))
        finally:
            _L[1] *= -1
        # y가 200 - y로 옮겨 가도록 57줄 내린다
        body = Image.new("RGBA", (KW, KH + 57), (0, 0, 0, 0))
        body.alpha_composite(c.cv.im.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (0, 57))
        a.cv.paste(body.crop((0, 0, KW, KH)), 0, 0)
        # 보따리는 배 위에 얹혔다
        bundle(a, 92, 82, 8)
        foam(a, [(17, 130, 3), (24, 132, 4), (32, 133, 5), (41, 133, 5), (50, 133, 5), (59, 134, 4), (67, 134, 5), (76, 134, 5), (85, 133, 5), (94, 133, 5), (103, 132, 4), (111, 131, 4), (118, 129, 3)])
    plug(a, 8)
    a = finish(a, KFOOT)
    if name == "idle":
        splash(a, [(122, 76, 0), (128, 90, 0), (16, 118, 0)])
    elif name == "breathe":
        splash(a, [(122, 86, 0), (128, 102, 0), (20, 121, 0)])
    elif name == "strike":
        a.limb([(6, 62), (4, 84), (12, 106)], [0.6, 1.4, 0.6], [WHITE])
        a.limb([(16, 52), (26, 48), (38, 50)], [0.6, 1.2, 0.5], [WHITE])
        splash(a, [(18, 112, 1), (30, 118, 0), (44, 122, 1), (10, 50, 0), (54, 76, 0)])
    elif name == "cast":
        splash(a, [(6, 60, 1), (40, 18, 1), (52, 6, 0), (28, 10, 0), (118, 34, 1), (132, 56, 0), (96, 10, 0), (16, 76, 0)])
    elif name == "hurt":
        splash(a, [(36, 34, 1), (28, 90, 0), (122, 36, 1), (110, 24, 0), (30, 112, 1)])
        star(a, 44, 24)
        star(a, 104, 14)
    elif name == "fall":
        splash(a, [(8, 96, 1), (132, 118, 1), (64, 64, 0), (130, 66, 0), (12, 72, 0)])
        for x, y in ((8, 66), (26, 58), (46, 58)):
            star(a, x, y)
    return a


# ---------------------------------------------------------------- 둘째, 셋째 줄: 물기둥
def on_jet(name: str, lift: int, horn: float) -> Big:
    """lift는 몸의 맨 아래가 바닥에서 뜬 높이"""
    a = Big(KW, KH)
    dy = 56 - lift
    ph = {"idle": 0, "breathe": 1.6, "strike": 0.8, "cast": 2.4, "hurt": 3.2}[name]
    x = {"strike": 84, "hurt": 80}.get(name, 76)
    pool(a, x, 44, ph)
    jet(a, x, 66 + dy, 15 if name != "cast" else 19, 22, ph)
    foam(a, [(x - 24, 134, 3.6), (x - 17, 132.6, 4.6), (x - 8, 134.6, 4.6), (x + 1, 133, 5), (x + 10, 134.6, 4.8), (x + 18, 132.6, 4.6), (x + 25, 134, 3.4)])

    def mv(pts: Sequence[Pt]) -> list[Pt]:
        return [(u, v + dy) for u, v in pts]

    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        look = Look(
            spine=mv([(54, 42 + b), (74, 58 + b), (95, 60), (110, 46), (116, 32)]), radii=(17, 18, 15, 10, 6),
            head=(42, 32 + b * 2 + dy, 12), eye="shut" if b else "up", mouth="grit",
            tail=(117, 30 + dy, 72 - b * 24, 23), bag=(86, 32 + b * 2 + dy, 8), strap=mv([(76, 36), (66, 52), (62, 66), (62, 78)]),
            near=mv([(66, 60 + b), (52, 70 + b), (37, 64 + b * 3)]), far=mv([(44, 54 + b), (28, 60 + b), (16, 50 + b * 4)]),
            near_deg=140, far_deg=120, sway=b * 6, fin=(0.36, 0.84, 10), pelvic=(0.6, -30),
        )
        top = [(56, 74, 4), (64, 77, 5), (74, 79, 5.4), (84, 78, 5.2), (93, 75, 4.4), (99, 71, 3)]
    elif name == "strike":
        look = Look(
            spine=mv([(94, 38), (102, 54), (84, 63), (58, 60), (40, 47)]), radii=(17, 17, 15, 11, 6),
            head=(82, 32 + dy, -6), eye="mad", mouth="roar",
            tail=(38, 46 + dy, 150, 32), bag=(120, 40 + dy, 24), strap=mv([(114, 32), (102, 46), (92, 58), (88, 70)]),
            near=mv([(102, 56), (114, 68), (127, 68)]), far=mv([(84, 54), (70, 56), (60, 46)]), near_deg=-10, far_deg=130,
            sway=8, fin=(0.02, 0.26, 9), pelvic=None, fan_first=False,
        )
        top = [(66, 77, 4), (74, 79, 5), (84, 80, 5.4), (94, 78, 5), (102, 75, 4)]
    elif name == "cast":
        look = Look(
            spine=mv([(60, 42), (78, 58), (98, 60), (112, 48), (118, 36)]), radii=(17, 18, 15, 10, 6),
            head=(52, 32 + dy, 22), eye="mad", mouth="roar",
            tail=(119, 34 + dy, 60, 22), bag=(92, 34 + dy, 14), strap=mv([(82, 38), (72, 52), (68, 66), (68, 78)]),
            near=mv([(72, 60), (56, 74), (38, 74)]), far=mv([(46, 54), (26, 56), (14, 44)]), near_deg=170, far_deg=120,
            sway=10, fin=(0.36, 0.84, 10), pelvic=(0.6, -30),
        )
        top = [(58, 74, 5), (66, 78, 5.6), (76, 80, 6), (87, 79, 5.6), (96, 76, 5), (51, 70, 3.4), (103, 71, 3.6)]
    else:
        look = Look(
            # 뒤로 젖혀지고 꼬리가 축 처진다
            spine=mv([(68, 44), (86, 58), (106, 62), (120, 74), (124, 90)]), radii=(17, 18, 15, 10, 6),
            head=(56, 34 + dy, 24), eye="ouch", mouth="wail",
            tail=(124, 90 + dy, -84, 20), bag=(100, 32 + dy, 34), strap=mv([(90, 38), (80, 54), (76, 68), (76, 80)]),
            near=mv([(78, 62), (62, 76), (44, 80)]), far=mv([(52, 56), (30, 56), (18, 42)]), near_deg=190, far_deg=115,
            sway=-8, fin=(0.42, 0.84, 9), pelvic=None,
        )
        top = [(68, 75, 4), (76, 78, 5), (86, 80, 5.4), (96, 80, 5), (104, 78, 4)]
    if name == "cast":
        # 물기둥 양옆으로 솟는 물벼락
        surge(a, 32, 134, 30 + lift * 0.7, 1, 0.8)
        surge(a, 118, 134, 46 + lift, -1, 0.8)
        foam(a, [(19, 133, 3), (26, 135, 4.6), (36, 135, 4), (44, 133, 3), (106, 133, 3), (114, 135, 4), (124, 134.6, 4.6), (132, 133, 3)])
    carp(a, look, horn)
    foam(a, [(u, v + dy, r) for u, v, r in top])
    plug(a, 8)
    a = finish(a, KFOOT)
    d = dy
    if name == "idle":
        splash(a, [(48, 92 + d, 0), (104, 88 + d, 1), (110, 104 + d // 2, 0)])
    elif name == "breathe":
        splash(a, [(44, 98 + d, 0), (108, 94 + d, 1), (106, 110 + d // 2, 0)])
    elif name == "strike":
        a.limb(mv([(6, 22), (4, 44), (13, 66)]), [0.6, 1.4, 0.6], [WHITE])
        a.limb(mv([(16, 13), (27, 9), (40, 12)]), [0.6, 1.2, 0.5], [WHITE])
        splash(a, [(18, 74 + d, 1), (34, 80 + d, 0), (50, 86 + d, 1), (52, 34 + d, 0)])
    elif name == "cast":
        splash(a, [(6, 76 + d, 1), (30, 72 + d, 0), (20, 106 + d // 2, 1), (128, 68 + d, 1), (116, 104 + d // 2, 0), (10, 18 + d, 0)])
    else:
        splash(a, [(22, 70 + d, 1), (12, 26 + d, 0), (48, 92 + d, 1), (110, 94 + d, 0)])
        star(a, 34, 14 + d)
        star(a, 84, 6 + d)
    return a


# ---------------------------------------------------------------- 넷째 줄: 용
def dragon(name: str) -> Big:
    a = Big(KW, KH)
    b = 2 if name == "breathe" else 0
    # 송이가 서로 겹쳐야 한 덩이 구름이 된다. 떨어져 있으면 구슬로 보인다
    mist = [(15 - b, 136, 4), (22 - b, 134, 6), (31, 133, 7), (41 - b, 135, 7), (51, 132, 8), (62 - b, 135, 7), (72, 134, 7), (83 + b, 135, 7), (93, 132, 8), (104 + b, 135, 7), (114, 133, 7), (123 + b, 135, 5), (130 + b, 136.5, 3)]
    radii = (16, 17, 15, 14, 12.6, 10, 6, 4)
    marks = ((0.2, -0.4, 0.05, 0.6), (0.4, 0, 0.06, 0.5), (0.62, -0.5, 0.06, 0.7), (0.84, 0, 0.05, 0.6))
    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        look = Look(
            spine=[(62, 52 + b), (90, 58 + b), (110, 80), (88, 99), (54, 103), (48, 123), (92, 126), (118, 110)], radii=radii,
            head=(48, 46 + b * 2, 4), eye="happy" if b else "set", mouth="smile",
            tail=(118, 110, 40 - b * 18, 22), bag=(104, 42 + b * 2, 12), strap=[(94, 42), (80, 54), (72, 66), (70, 78)],
            near=[(80, 70 + b), (62, 84 + b), (42, 82 + b * 3)], far=[(56, 66 + b), (34, 76 + b), (18, 66 + b * 3)],
            near_deg=170, far_deg=130, sway=b * 6, fin=(0.08, 0.4, 9), pelvic=None, marks=marks, fan_first=False,
        )
    elif name == "strike":
        # 등을 활처럼 솟구었다가 머리부터 내리꽂는다
        look = Look(
            spine=[(58, 80), (76, 58), (104, 58), (116, 84), (92, 104), (66, 118), (94, 128), (120, 112)], radii=radii,
            head=(42, 82, -10), eye="mad", mouth="roar",
            tail=(119, 112, 32, 21), bag=(92, 36, 4), strap=[(88, 40), (84, 56), (80, 72), (78, 84)],
            near=[(76, 82), (62, 106), (38, 116)], far=[(62, 66), (44, 50), (24, 42)], near_deg=190, far_deg=150,
            sway=8, fin=(0.22, 0.46, 10), pelvic=None, marks=marks, fan_first=False,
        )
    elif name == "cast":
        surge(a, 30, 134, 74, 1, 0.9)
        surge(a, 118, 134, 96, -1, 0.9)
        look = Look(
            spine=[(66, 52), (90, 60), (106, 82), (84, 100), (56, 104), (52, 124), (90, 127), (114, 114)], radii=radii,
            head=(54, 44, 22), eye="mad", mouth="roar",
            tail=(114, 114, 36, 22), bag=(102, 46, 16), strap=[(92, 44), (80, 56), (74, 68), (72, 80)],
            near=[(82, 72), (64, 88), (44, 84)], far=[(58, 66), (36, 66), (18, 50)], near_deg=160, far_deg=115,
            sway=10, fin=(0.1, 0.4, 9), pelvic=None, marks=marks, fan_first=False,
        )
    else:
        # 뒤로 벌렁 넘어가며 꼬리가 앞으로 들린다. 물벼락 칸과 몸의 굽이가 달라야 한다
        look = Look(
            spine=[(86, 54), (106, 64), (114, 86), (98, 108), (72, 118), (44, 116), (26, 102), (20, 84)], radii=radii,
            head=(72, 44, 26), eye="ouch", mouth="wail",
            tail=(20, 82, 96, 24), bag=(120, 50, 40), strap=[(110, 46), (98, 58), (92, 70), (90, 84)],
            near=[(98, 76), (80, 92), (60, 90)], far=[(74, 68), (54, 74), (40, 58)], near_deg=165, far_deg=120,
            sway=-8, fin=(0.1, 0.4, 9), pelvic=None, marks=marks, fan_first=False,
        )
    carp(a, look, 1)
    foam(a, mist)
    plug(a, 8)
    a = finish(a, KFOOT)
    if name == "strike":
        a.limb([(12, 52), (6, 68), (5, 88)], [0.6, 1.4, 0.6], [WHITE])
        splash(a, [(18, 62, 0), (135, 44, 1), (128, 24, 0)])
    elif name == "cast":
        splash(a, [(8, 34, 1), (30, 14, 1), (130, 18, 1), (104, 6, 0), (12, 90, 0), (46, 5, 0)])
    elif name == "hurt":
        splash(a, [(6, 44, 1), (134, 24, 1), (42, 92, 0), (30, 22, 0)])
        star(a, 38, 32)
        star(a, 118, 18)
        star(a, 9, 104)
    return a


KING_COLS = (
    ("idle", "breathe", "ready", "strike", "cast", "hurt", "fall"),
    ("idle", "breathe", "strike", "cast", "hurt"),
    ("idle", "breathe", "strike", "cast", "hurt"),
    ("idle", "breathe", "strike", "cast", "hurt"),
)
KING_ROWS: tuple[Callable[[str], Big], ...] = (
    in_pool, lambda n: on_jet(n, 30, 0), lambda n: on_jet(n, 56, 0.4), dragon,
)


# ================================================================ 노리개
def charm() -> Cv:
    """용 비늘. 금빛 비늘 한 장. 24x24"""
    a = Big(24, 24)
    # 방패꼴. 뿌리에서 자라난 나이테가 겹겹이 진다. 위쪽만 어둡게 가로로 끊으면 도토리로 보인다
    half = (5, 7, 8, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4, 2, 1)

    def grown(s: float) -> np.ndarray:
        v = (a.yy - 6) / s
        return (v >= 0) & (v <= 16) & (np.abs(a.xx - 11.5) / s < np.interp(v, range(17), half))

    left = a.xx < 12
    for s, lit, dim in ((1, BRASS[3], BRASS[2]), (0.78, BRASS[1], BRASS[1]), (0.7, FIRE[4], BRASS[3]), (0.46, BRASS[1], BRASS[1]), (0.38, BRASS[3], BRASS[2])):
        m = grown(s)
        paint(a, m & left, lit)
        paint(a, m & ~left, dim)
    a.px([(4, 11), (4, 12), (4, 13), (5, 9), (5, 10), (7, 12), (7, 13)], WHITE)
    # 뿌리의 구멍에 꿴 붉은 끈
    a.limb([(11.5, 8), (8.4, 4), (11.5, 1.8), (14.6, 4), (11.5, 8)], [0.8] * 5, [RED[2], RED[3]], sep=INK, full=True)
    a = finish(a, 23)
    star(a, 20, 5, WHITE)
    return a.cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "salmon": salmon, "salmon+1": lambda f: salmon(f, True), "mandarin": mandarin,
    "snakehead": snakehead, "eel": eel, "eel+1": lambda f: eel(f, True),
}


def inspect(name: str, cv: Cv, foot: int) -> None:
    """반투명, 잘림, 바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert y == foot, f"{name}: 아래 끝 y={y}, 기대 {foot}"


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"

    def on(im: Image.Image, k: int, bg: str) -> Image.Image:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)

    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    to.mkdir(parents=True, exist_ok=True)
    W = max(small.width * 8 + 10, big.width * 2)
    page = Image.new("RGBA", (W, small.height * 4 + big.height * 3 + 30), rgba(dark))
    page.paste(on(small, 4, light), (0, 0))
    page.paste(on(small, 4, dark), (small.width * 4 + 10, 0))
    y = small.height * 4 + 10
    page.paste(on(big, 2, dark), (0, y))
    y += big.height * 2 + 10
    page.paste(on(big, 1, light), (0, y))
    x = big.width + 10
    for im, bg in ((small, light), (small, dark), (black(small), light)):
        page.paste(on(im, 1, bg), (x, y))
        x += small.width + 10
    page.paste(on(icon, 8, light), (big.width + 10, y + small.height + 10))
    page.paste(on(icon, 1, dark), (big.width + 220, y + small.height + 10))
    page.convert("RGB").save(to / "all.png")
    for i in range(3):
        on(small.crop((0, i * 96, 240, i * 96 + 96)), 6, (light, dark, light)[i]).convert("RGB").save(to / f"mobs_{i}.png")
    for r, cols in enumerate(KING_COLS):
        for s in range(0, len(cols), 3):
            e = min(len(cols), s + 3)
            on(big.crop((s * KW, r * KH, e * KW, r * KH + KH)), 4, dark if r % 2 else light).convert("RGB").save(to / f"king_{r}{s}.png")


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    kings = [[draw(n).cv for n in cols] for draw, cols in zip(KING_ROWS, KING_COLS)]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet(kings, KW, KH), charm().im
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, FOOT)
    for r, (cols, row) in enumerate(zip(KING_COLS, kings)):
        for n, cv in zip(cols, row):
            inspect(f"carpking {r} {n}", cv, KFOOT)
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(small, "mobs_carpfalls.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_carpking.png", {
        "fw": KW, "fh": KH, "ox": 74, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in KING_COLS],
    })


if __name__ == "__main__":
    main()
