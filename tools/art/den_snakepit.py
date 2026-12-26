"""곁 사냥터 뱀 또아리 굴의 몹 넷(살모사, 유혈목이, 도마뱀, 뱀알)과 허물, 왕 업구렁이, 노리개.

실행: python3 tools/art/den_snakepit.py [--preview 폴더]
결과: public/assets/mobs_snakepit.png/json(48x48, 다섯 칸씩 다섯 줄)
      public/assets/boss_housesnake.png/json(128x112, 첫 줄 여섯 칸, 둘째 줄 네 칸)
몹 칸: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Iterable, Sequence

import numpy as np

from boss_kit import GROUND, Big, polar
from boss_kit import check as check_king
from boss_serpent import Knot, Tube
from mob_kit import WHITE, Art, Pt, Ramp, along, check as check_mobs, done as finish, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, save, sheet

P = PAL
DIRT, PAPER, IV, ROSE, RED, BRASS = P["dirt"], P["paper"], P["ivory"], P["rose"], P["red"], P["brass"]
BLUE, STEEL, TEAL, HEAL, FOX, ROCK, HAIR = P["blue"], P["steel"], P["teal"], P["heal"], P["fox"], P["rock"], P["hair"]
LEAF, LACQ, PURPLE, NIGHT, FIRE, SKIN = P["leaf"], P["lacquer"], P["purple"], P["night"], P["fire"], P["skin"]
GLOW = P["glow"][0]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄
CREAM = [PAPER[0], PAPER[2], PAPER[3]]
STRAW = [DIRT[2], DIRT[3], DIRT[4], DIRT[5]]

Mark = Callable[["Body", np.ndarray, np.ndarray, np.ndarray], Iterable[tuple[np.ndarray, Ramp]]]


class Body(Tube):
    """뱀의 몸통. 비늘 선 대신 큼직한 무늬를 얹는다"""

    def skin(
        self, hide: Ramp, belly: Ramp, mark: Mark | None = None, bias: float = 0.04, plate: float = 4.5, sep: str | None = INK, clip: np.ndarray | None = None
    ) -> np.ndarray:
        a, i = self.a, self.i
        m = self.mask if clip is None else self.mask & clip
        u, r, al = self.u[i], self.r[i], self.al
        lum = self.n @ np.array([-0.52, -0.70, 0.49]) + bias
        shade = self._shadow(m)
        idx = np.where(shade, -1, 0) + a._tidy(m, a._tone(lum, len(hide), 0))
        idx = np.maximum(idx, 0)
        a._sep(m, sep, True)
        a._put(m, idx, hide)
        if mark:
            for on, ramp in mark(self, u, al * r, r):
                a._put(m & on, np.minimum(idx, len(ramp) - 1), ramp)
        under = m & (np.abs(al) > math.pi - self.half)
        bi = a._tone(lum + 0.12, len(belly), 0)
        gap = (u - 0.2 * np.abs(math.pi - np.abs(al)) * r) % plate < 1
        bi = np.maximum(np.where(gap & (r > 2.4), bi - 1, bi) - shade, 0)
        a._put(under, bi, belly)
        paint(a, self._cut(m), INK)
        return m


def ring(cx: float, cy: float, rad: float, r: float, deg: float, flat: float = 0.2, roll: float = -0.6) -> Knot:
    """똬리 위의 한 점. 90도가 앞, 270도가 뒤. roll이 음수면 등이 보는 쪽으로 눕는다"""
    t = math.radians(deg)
    return Knot(cx + rad * math.cos(t), cy + rad * flat * math.sin(t), rad * math.sin(t), r, (0, 1, roll))


def way(pts: Sequence[Pt], rr: Sequence[float], z: float | Sequence[float] = 0, belly: Sequence[float] = (-0.9, 0.3, 0.3)) -> list[Knot]:
    zz = [z] * len(pts) if isinstance(z, (int, float)) else z
    return [Knot(x, y, k, r, tuple(belly)) for (x, y), r, k in zip(pts, rr, zz, strict=True)]


def done(a: Art) -> Art:
    """외곽선을 두르고 가장 낮은 점을 발바닥 줄에 맞춘다"""
    finish(a)
    low = int(np.nonzero(a._alpha().any(1))[0].max())
    a.cv = a.cv.shift(0, FOOT - low)
    return a


def wince(a: Art, x: float, y: float, s: int, n: int = 2, c: str = INK) -> None:
    """질끈 감은 눈. s가 1이면 >, -1이면 <"""
    a.stamp(x, y, [(s * (n - 1 - abs(j)), j) for j in range(-n, n + 1)] + [(s * (n - 2 - abs(j)), j) for j in range(-n, n + 1) if n > 2], c)


def specks(a: Art, pts: Sequence[tuple[int, int, int]], hi: str, lo: str) -> None:
    """튀는 부스러기. 셋째 값이 2면 큰 것"""
    for x, y, n in pts:
        g = [".k.", "kak", ".k."] if n == 1 else [".kk.", "kaak", "kabk", ".kk."]
        a.cv.grid(x, y, g, {"k": INK, "a": hi, "b": lo})


def sweat(a: Art, x: int, y: int) -> None:
    a.cv.grid(x, y, ["..k..", ".kbk.", "kwbbk", "kbbdk", ".kkk."], {"k": INK, "b": BLUE[4], "w": WHITE, "d": BLUE[3]})


# ---------------------------------------------------------------- 살모사
VIP = [LACQ[0], LACQ[1], DIRT[2], DIRT[3], DIRT[4]]
VIP_MARK = [HAIR[0], LACQ[0], LACQ[0], LACQ[1], LACQ[1]]
HOOD = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3]]
POT = [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]


def lozenge(t: Body, u: np.ndarray, v: np.ndarray, r: np.ndarray) -> Iterable[tuple[np.ndarray, Ramp]]:
    """등을 따라 늘어선 마름모"""
    d = np.abs((u + 2) % 11 - 5.5) / 5.6 + np.abs(v) / np.maximum(r, 1)
    yield (d < 1.0) & (r > 2), VIP_MARK
    yield (d < 0.3) & (r > 3), [LACQ[2], LACQ[3], LACQ[4], LACQ[4], LACQ[4]]


def poison(a: Art, x: float, y: float, rot: float = 0, cork: bool = True) -> None:
    """독이 든 호리병"""
    a.pose(rot, (0, 0), (x, y))
    if cork:
        a.limb([(0, -5), (0, -7)], [1.2, 1.2], [DIRT[1], DIRT[3]], sep=INK, full=True)
    a.ell(0, 3.4, 4.6, 4.2, POT, sep=INK, full=True)
    a.ell(0, -2.8, 2.9, 2.6, POT, sep=INK, full=True)
    a.limb([(-2.2, 0), (2.2, 0)], [0.8, 0.8], RED[1:3])
    a.pose()
    a.stamp(*_at(0, 3.4, rot, x, y), [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], INK)


def _at(px: float, py: float, rot: float, x: float, y: float) -> Pt:
    t = math.radians(rot)
    return x + px * math.cos(t) - py * math.sin(t), y + px * math.sin(t) + py * math.cos(t)


def hood_tails(a: Art, x: float, y: float, ends: Sequence[Pt]) -> None:
    for ex, ey in ends:
        a.limb([(x, y), (x + ex * 0.5, y + ey * 0.5 - 0.8), (x + ex, y + ey)], [1.2, 1.7, 1.4], HOOD, sep=INK, full=True, bias=0.1)
    a.ell(x, y, 2, 2, HOOD, sep=INK, full=True, bias=0.15)


def viper_head(a: Big, x: float, y: float, mood: str, tilt: float = 0) -> None:
    """세모난 머리. 뒤통수가 넓고 주둥이가 뾰족하다"""
    a.pose(tilt, (0, 0), (x, y))
    c = {"k": INK, "y": BRASS[3], "o": BRASS[2], "w": WHITE, "m": RED[0], "l": LACQ[1]}
    top = -7.4 if mood == "bite" else -8
    if mood == "bite":
        # 턱이 빠질 듯 벌어진 입
        a.puff(a.shape([(6, 3), (2, 10), (-6, 14.4), (-10, 13), (-5, 6), (0, 0)]), CREAM, 4, sep=INK, full=True)
        a.poly([(6, 2), (3, 8), (-6, 12), (-8, 10), (-11, 0), (-4, -3)], RED[0], sep=INK, full=True)
        a.limb([(3, 5), (-2, 8), (-7, 8.6)], [1.6, 1.5, 0.8], [ROSE[1], ROSE[2]])
    m = a.shape([(-13.4, 1), (-9, -3), (-2, -7), (6, top - 1), (12.6, -5), (13.4, 3), (8, 7.4 if mood != "bite" else 4), (-2, 5.6 if mood != "bite" else 1.6), (-11, 3.6 if mood != "bite" else 1.8)])
    a.puff(m, VIP, 5, sep=INK, full=True, bias=0.06)
    if mood != "bite":
        paint(a, a.poly_mask([(-14, 2.4), (-6, 4), (4, 5), (14, 3), (12, 10), (-14, 10)]) & m, CREAM[1])
        a.line([(-13, 2), (-6, 4), (3, 4.4), (9, 2.4)], INK, m)
    # 두건. 이마를 덮고 뒤통수에서 묶는다
    h = a.shape([(-7.6, -5), (-1, -9.4), (7, -10.6), (13.6, -6.6), (14.4, 1), (10, 0), (6, -4), (-1, -4.6)])
    a.puff(h, HOOD, 4, sep=INK, full=True, bias=0.12)
    a.line([(-6, -5), (0, -5), (6, -4.6), (11, 0)], NIGHT[4], h)
    a.px([(-11, 0)], INK)
    if mood == "bite":
        for fx, n in ((-9.6, 5), (-3.6, 4)):
            bx, by = a.ip(fx, 1.4)
            a.cv.grid(bx - 1, by, ["kwwk"] * (n - 1) + [".kwk", "..k."], c)
        a.grid(-5, -4, ["kk...", "ykkk.", "yykk.", ".yy.."], c)
        a.grid(2, -4, ["..kkk", "kkkyk", "ykyyk", ".yyk."], c)
    elif mood == "doze":
        a.grid(-7, -2, ["....", "k..k", "kkkk"], c)
        a.grid(1, -2, [".....", "k...k", "kkkkk"], c)
    elif mood == "hurt":
        a.grid(-9, -4, ["kk...", ".kkk.", "...kk", ".kkk.", "kk..."], c)
        a.grid(0, -3, ["...kk", ".kkk.", "kk...", ".kkk.", "...kk"], c)
    else:
        a.grid(-7, -3, ["kkkk.", "llllk", "ykkyk", ".yyk."], c)
        a.grid(1, -3, [".kkkk", "klllll", "kykkyy", ".yyyy."], c)
    a.pose()


def viper(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 제 몸을 베개 삼아 머리를 얹고 존다
        k = [Knot(45, 32 + b * 0.5, 4, 1, (0, 1, -0.4)), Knot(42.4, 38, 8, 2.6, (0, 1, -0.4))]
        k += [ring(26, 38.6, 13.4, 5, d, roll=-2.6) for d in (40, 90, 140, 180, 225, 270, 315)]
        k += [ring(26, 35.6 + b * 0.4, 11, 5.2, 360, roll=-1.6), ring(25, 32.4 + b, 9, 5.2, 420, roll=-1.6), ring(23, 31 + b, 8, 5, 480, roll=-1.6)]
        Body(a, k).skin(VIP, CREAM, lozenge)
        hood_tails(a, 32, 20 + b, [(8, -3 + b), (8.4, 3 + b)])
        viper_head(a, 19, 24 + b, "doze" if b else "sly")
        poison(a, 38, 34 + b * 0.6, -10)
    elif f == 2:
        # 입을 한껏 벌리고 몸을 뒤로 당긴다
        k = [Knot(3.6, 33, 6, 1, (0, 1, -0.4)), Knot(6, 38, 10, 2.6, (0, 1, -0.4))]
        k += [ring(25, 38.6, 13.4, 5, d, roll=-2.6) for d in (140, 90, 40, 0, -45, -90, -135)]
        k += [ring(26, 35, 9, 5.2, -180, roll=-1.6), ring(28, 33, 8, 5.2, -270, roll=-1.6)]
        k += way([(37, 28), (38, 20), (31, 16)], [5, 4.8, 4.6], (4, 2, 4), (-0.8, 0.5, -0.1))
        Body(a, k).skin(VIP, CREAM, lozenge)
        hood_tails(a, 38, 13, [(4, -5), (6, 0)])
        viper_head(a, 24, 16.6, "bite", 14)
        poison(a, 24, 34, 8)
    elif f == 3:
        # 용수철처럼 튀어 올라 문다
        k = [Knot(20, 41, 2, 1, (0, 1, -1)), Knot(25, 41, 4, 2.6, (0, 1, -1))]
        k += [ring(33, 39.6, 7.6, 4.4, d, roll=-1.6) for d in (100, 40, -20, -90, -150)]
        k += way([(31, 35), (39.6, 30), (36, 22), (27, 18), (18, 17)], [4.7, 4.8, 5, 5, 4.6], (8, 6, 4, 4, 4), (-0.5, 0.9, -0.5))
        Body(a, k).skin(VIP, CREAM, lozenge)
        hood_tails(a, 27, 10, [(7, -4), (8.6, 0.6)])
        viper_head(a, 15.4, 16, "bite", -8)
        poison(a, 38, 32, -30)
    else:
        # 제 몸에 매듭이 지고 호리병 마개가 빠진다
        k = [Knot(5, 31, 8, 1, (0, 1, -0.4)), Knot(9, 37, 10, 2.8, (0, 1, -0.4))]
        k += [Knot(x, y, z, r, (0, 1, -1.6)) for x, y, z, r in ((18, 40, 9, 4.8), (30, 39, 6, 5), (38, 34, 0, 5), (33, 28, -5, 5), (23, 31, -2, 5), (18, 36, 14, 5), (25, 35, 18, 5), (30, 28, 6, 4.8), (30, 22, 2, 4.4))]
        Body(a, k).skin(VIP, CREAM, lozenge)
        hood_tails(a, 35, 11, [(5, -5), (8, -1)])
        viper_head(a, 22.6, 17, "hurt", 10)
        a.limb([(14, 20), (11, 22), (10, 26)], [1, 1.3, 1.4], [RED[2], RED[3]], sep=INK, full=True)
        poison(a, 38, 32, 128, False)
    done(a)
    if f in (0, 1):
        a.cv.dots([(4, 26 + f), (3, 26 + f), (2, 25 + f), (2, 27 + f)], RED[2])
    elif f == 4:
        specks(a, [(43, 38, 1), (41, 20, 1)], HEAL[2], HEAL[1])
        a.cv.grid(3, 7, ["..k..", ".kyk.", "kyyyk", ".kyk.", "..k.."], {"k": INK, "y": BRASS[3]})
    return a


# ---------------------------------------------------------------- 유혈목이
KEEL = [LEAF[0], TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
YOLK = [BRASS[1], BRASS[3], FIRE[4]]


def motley(t: Body, u: np.ndarray, v: np.ndarray, r: np.ndarray) -> Iterable[tuple[np.ndarray, Ramp]]:
    """붉은 띠와 검은 점이 번갈아 온다"""
    k = u % 11
    yield (k < 3.6) & (r > 1.6), [RED[0], RED[1], RED[2], RED[2], RED[3]]
    yield (k > 6) & (k < 8.4) & (np.abs(v) < r * 1.2) & (r > 1.6), [INK, INK, NIGHT[1], NIGHT[1], NIGHT[2]]


def clown_hat(a: Big, x: float, y: float, rot: float, bend: float = 0) -> None:
    """방울 술이 달린 고깔. (x, y)는 챙 가운데"""
    a.pose(rot, (0, 0), (x, y))
    m = a.shape([(-5, 1), (-1.8, -4.4), (0.4 + bend * 0.6, -7.6), (2 + bend, -7.6), (2.6, -4), (5, 1), (0, 2.4)], False)
    a.puff(m, IV, 4, sep=INK, full=True, bias=0.16)
    a.limb([(-5.6, 1), (0, 2.4), (5.6, 1)], [1.2, 1.3, 1.2], RED[1:], sep=INK, full=True)
    for px, py, c in ((-1.6, -2.2, BLUE), (1.8, -4, BRASS)):
        a.ell(px, py, 1.4, 1.4, [c[2]])
    a.ell(1.4 + bend, -7.4, 2.3, 2.2, BRASS[1:], sep=INK, full=True)
    a.pose()


def jingle(a: Art, x: float, y: float) -> None:
    """꼬리 끝의 놋방울과 끈"""
    a.ell(x, y, 3.6, 3.5, BRASS, sep=INK, full=True, bias=0.12)
    a.stamp(x, y, [(-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1), (0, 2)], INK)


def ruff(a: Art, x: float, y: float, rot: float) -> None:
    """목에 두른 색동 주름 깃"""
    a.pose(rot, (0, 0), (x, y))
    for i, c in enumerate((RED, BLUE, BRASS, RED, BLUE)):
        a.ell(-6 + i * 3, abs(i - 2) * -0.7 + 0.8, 2, 2.6, c[1:4], sep=INK, full=True, bias=0.1)
    a.pose()


KEEL_C = {"k": INK, "w": WHITE, "r": RED[2], "m": RED[0], "t": ROSE[2], "p": ROSE[2]}
KEEL_FACE = {
    "sly": [
        ".kk.....kkk.",
        "kwwk...kwwwk",
        "kkkw..wkkkww",
        "kkkw..wkkkww",
        ".ww....wwww.",
        "rr........rr",
        ".k......k...",
        "..kkkkkk....",
    ],
    "wink": [
        "............",
        ".kk.....kkk.",
        "k..k...k...k",
        "............",
        "............",
        "rr........rr",
        ".kkkkkkkk...",
        "..ktttk.....",
        "...kkk......",
    ],
    "grin": [
        "kk........kk",
        ".kkw....wkk.",
        "wkkw..wwkkww",
        "wkkw..wwkkww",
        ".ww....wwww.",
        "rkkkkkkkkkrr",
        ".kwkwwkwwk..",
        "..kkkkkkk...",
    ],
    "yell": [
        "kk........kk",
        ".kkw....wkk.",
        "wkkw..wwkkww",
        "wkkw..wwkkww",
        ".ww....wwww.",
        "rkkkkkkkkkrr",
        ".kmmmmmmk...",
        ".kmtttmk....",
        "..kkkkk.....",
    ],
    "dizzy": [
        ".kkk....kkk.",
        "kwwwk..kwwwk",
        "kwkwk..kwkwk",
        "kwwkk..kwwkk",
        ".kww....kww.",
        "rr........rr",
        "..kk..kk....",
        ".k..kk..k...",
    ],
}


def keel_head(a: Big, x: float, y: float, mood: str, tilt: float = 0) -> None:
    a.pose(tilt, (0, 0), (x, y))
    m = a.shape([(-9.4, 2), (-7.4, -3.4), (-1, -6.4), (6, -5), (8.4, 0), (6.4, 4.6), (0, 6.4), (-7, 5.4)])
    a.puff(m, KEEL[1:], 5, sep=INK, full=True, bias=0.16)
    paint(a, a.poly_mask([(-10, 3), (0, 4), (8, 1), (8, 9), (-10, 9)]) & m, YOLK[1])
    a.pose()
    rows = KEEL_FACE[mood]
    a.grid(x - 7, y - 4, rows, KEEL_C)


def keelback(f: int) -> Big:
    a = Big(48, 48)
    side = (-0.95, 0.1, 0.3)
    if f in (0, 1):
        s = -1 if f else 1  # 좌우로 흔들흔들 춤춘다
        tail = way([(42 + s, 18 + f), (43, 26), (42, 34), (37, 40), (28, 41)], [1.2, 1.7, 2.4, 3.2, 3.8], 2, (0.3, 0.9, -0.3))
        body = way([(17, 40.6), (12.6, 36), (18 + s, 31), (26 + s * 1.6, 28), (26 + s, 22), (20 - s, 19)], [4.2, 4.3, 4.2, 4, 3.8, 3.6], (4, 6, 6, 4, 2, 4), side)
        Body(a, tail + body).skin(KEEL, YOLK, motley)
        jingle(a, 42 + s, 15.4 + f)
        ruff(a, 20.4 - s, 25.4 + f, 6 - s * 6)
        keel_head(a, 18 - s, 18 + f, "wink" if f else "sly", -s * 4)
        clown_hat(a, 21.4 - s, 10.6 + f, 9 - s * 5, -s * 1.2)
    elif f == 2:
        # 몸을 낮추고 꼬리 방울을 곧추세워 흔든다
        tail = way([(38, 9), (36, 17), (39, 25), (41, 33), (37, 40), (28, 41)], [1.2, 1.7, 2.2, 2.8, 3.4, 3.9], 2, (0.6, 0.7, -0.2))
        body = way([(16, 41), (10, 38), (13, 32.6), (22, 32), (27, 29), (22, 25)], [4.3, 4.3, 4.3, 4.2, 4, 3.6], (6, 8, 8, 6, 4, 6), side)
        Body(a, tail + body).skin(KEEL, YOLK, motley)
        jingle(a, 38, 7)
        ruff(a, 19.4, 31, 2)
        keel_head(a, 16.6, 23.6, "grin")
        clown_hat(a, 20, 16.2, 9, 1.6)
    elif f == 3:
        # 팽이처럼 돌며 꼬리로 후려친다
        tail = way([(5, 15), (9, 22), (18, 25), (29, 25), (37, 30), (36, 38), (27, 41)], [1.3, 2, 2.7, 3.3, 3.8, 4, 4], (24, 22, 20, 14, 6, 2, 2), (0, 0.9, -0.5))
        body = way([(18, 40), (18, 35), (27, 32.6), (34, 28), (34, 23)], [4, 4, 4, 3.8, 3.6], (4, 0, -4, -4, -2), side)
        Body(a, body[::-1] + tail[::-1]).skin(KEEL, YOLK, motley)
        jingle(a, 5, 12)
        ruff(a, 34, 25.4, 8)
        keel_head(a, 32, 18, "yell", 8)
        clown_hat(a, 35.6, 10.8, 13, 0)
    else:
        # 제 장단에 어지러워 몸이 갈지자로 꺾인다
        tail = way([(43, 35), (41, 40), (35, 41.4), (27, 41)], [1.2, 2, 3, 3.8], 0, (0.2, 0.9, -0.3))
        body = way([(18, 39), (22, 34), (33, 33), (36, 28), (28, 25), (22, 22)], [4, 4, 4, 4, 3.8, 3.6], (2, 4, 6, 6, 4, 4), side)
        Body(a, tail + body).skin(KEEL, YOLK, motley)
        jingle(a, 43, 32)
        ruff(a, 24.4, 26, 18)
        keel_head(a, 23, 18.6, "dizzy", 12)
        clown_hat(a, 13, 11, -40, -1)
    done(a)
    if f == 2:
        for q in ([(31, 3), (29, 6), (31, 9)], [(44, 3), (46, 6), (44, 9)]):
            a.cv.line(q, BRASS[3])
    elif f == 3:
        a.cv.line([(11, 9), (15, 11), (19, 14)], WHITE).line([(2, 22), (4, 27), (9, 31)], WHITE).line([(6, 34), (10, 37)], IV[2])
    elif f == 4:
        star = {"k": INK, "y": BRASS[3]}
        for x, y in ((34, 8), (38, 17)):
            a.cv.grid(x, y, ["..k..", ".kyk.", "kyyyk", ".kyk.", "..k.."], star)
    return a


# ---------------------------------------------------------------- 도마뱀
LIZ = [FOX[0], FOX[1], FOX[2], FOX[3]]
LIZ_FAR = [LACQ[0], FOX[0], FOX[1]]
COAT = [IV[0], IV[1], IV[2], IV[3]]
AZURE = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
WRAP = [PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3]]


def liz_tail(a: Art, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """떼어 주고 달아날 파란 꼬리"""
    m = a.limb(pts, rr, AZURE, sep=INK, full=True, bias=0.06)
    _, t = along(a, pts, rr)
    paint(a, m & ((t * len(pts) * 1.6) % 1 < 0.26) & (t < 0.86), BLUE[1])


def liz_leg(a: Art, hip: Pt, knee: Pt, ankle: Pt, far: bool = False, toe: float = 0) -> None:
    """걷어 올린 바지와 맨발"""
    c = LIZ_FAR if far else LIZ
    a.limb([knee, ankle], [1.8, 1.4], c, sep=INK, full=True)
    x, y = ankle
    for dx, dy in ((-4.4, 0.6 + toe), (-2.4, 1.2 + toe * 0.6), (1.4, 1)):
        a.limb([(x, y), (x + dx, y + dy)], [1.2, 0.9], c, sep=INK if dx == -4.4 else None, full=True)
    a.limb([hip, knee], [3.4, 3], [DIRT[0], DIRT[1], DIRT[2]] if far else [DIRT[0], DIRT[1], DIRT[2], DIRT[3]], sep=INK, full=True)


def liz_arm(a: Art, pts: Sequence[Pt], far: bool = False) -> None:
    """소매를 걷은 팔. 손가락 셋"""
    c = LIZ_FAR if far else LIZ
    a.limb([pts[1], pts[2]], [1.6, 1.3], c, sep=INK, full=True)
    a.ell(*pts[2], 1.9, 1.8, c, sep=INK, full=True)
    a.limb(pts[:2], [2.6, 2.4], COAT[:3] if far else COAT, sep=INK, full=True)


def peddler_hat(a: Big, x: float, y: float, rot: float) -> None:
    """목화송이 둘을 단 패랭이"""
    a.pose(rot, (0, 0), (x, y))
    m = a.shape([(-12, 1.6), (-6, -1.4), (0, -2.2), (6, -1.4), (12, 1.6), (6, 2.8), (0, 3.2), (-6, 2.8)], n=5)
    a.puff(m, STRAW, 4, sep=INK, full=True, bias=0.12)
    for i in (-9, -6, -3, 0, 3, 6, 9):
        a.line([(i, 3), (i * 0.7, 0)], STRAW[1] if i < 0 else STRAW[0], m)
    c = a.shape([(-5.6, 0), (-4.4, -4), (0, -5.4), (4.4, -4), (5.6, 0), (0, 1.2)])
    a.puff(c, STRAW, 4, sep=STRAW[0], full=True, bias=0.12)
    a.line([(-6, 0), (0, 1), (6, 0)], INK, m | c)
    # 솜은 뒤통수 쪽에 몰아 달아 눈알처럼 보이지 않게 한다
    for q in (4.4, 0):
        for px, py, r in ((4.6, -3, 2.2), (8, -2.4, 2), (6.6, -5, 2)):
            a.ell(px, py, r + q * 0.2, r + q * 0.2, [INK] if q else [IV[1], IV[2], IV[3], WHITE], bias=0.1)
    a.pose()


def pack(a: Big, x: float, y: float, rot: float = 0, k: float = 1) -> None:
    """보자기 봇짐. 위에서 귀를 맞춰 묶었다"""
    a.pose(rot, (0, 0), (x, y))
    for s in (-1, 1):
        a.limb([(0, -6 * k), (s * 4, -9 * k)], [1.8, 1], WRAP, sep=INK, full=True, bias=0.1)
    m = a.shape([(-8 * k, 1), (-6 * k, -5 * k), (0, -6.6 * k), (6 * k, -5 * k), (8 * k, 1), (5.4 * k, 6 * k), (0, 7 * k), (-5.4 * k, 6 * k)])
    a.puff(m, WRAP, 6, sep=INK, full=True, bias=0.06)
    a.line([(-0.6, -5 * k), (-3.4 * k, -1), (-4 * k, 3 * k)], WRAP[0], m)
    a.line([(0.6, -5 * k), (3.4 * k, -1), (3.4 * k, 4 * k)], WRAP[0], m)
    a.ell(0, -6 * k, 1.9, 1.7, WRAP, sep=INK, full=True, bias=0.2)
    # 기운 자리
    a.poly([(-1.6 * k, k), (2 * k, 1.6 * k), (1.4 * k, 5 * k), (-2 * k, 4.4 * k)], BRASS[2])
    a.pose()


LIZ_C = {"k": INK, "w": WHITE, "m": RED[0], "t": ROSE[2], "c": GLOW}
LIZ_EYES = {
    # 눈동자가 뒤를 흘끔거린다
    "back": ([".www.", "wwwww", "wwkkw", "wwkkw", ".www."], [".wwww.", "wwwwww", "wwwkkw", "wwwkkw", ".wwww."]),
    "peek": ([".www.", "wwwww", "wkkww", "wkkww", ".www."], [".wwww.", "wwwwww", "wkkwww", "wkkwww", ".wwww."]),
    "keen": (["kk...", "wkkk.", "wkkww", "wkkww", ".www."], ["...kk.", ".kkkww", "wkkwww", "wkkwww", ".wwww."]),
    "wide": ([".www.", "wwwww", "wwkww", "wwwww", ".www."], [".wwww.", "wwwwww", "wwkkww", "wwwwww", ".wwww."]),
}


def liz_head(a: Big, x: float, y: float, eyes: str, mouth: str, tilt: float = 0) -> None:
    """납작하고 긴 주둥이. 눈이 머리 위로 툭 튀어나왔다"""
    a.pose(tilt, (0, 0), (x, y))
    if mouth == "yell":
        a.puff(a.shape([(3, 2), (0, 7), (-7, 9), (-10, 7), (-6, 2)]), [LIZ[1], LIZ[2], GLOW], 3, sep=INK, full=True)
        a.poly([(3, 1), (0, 5), (-8, 7), (-10, 1)], RED[0], sep=INK, full=True)
        a.limb([(-1, 4.6), (-6, 5.8)], [1.3, 1], [ROSE[1], ROSE[2]])
    m = a.shape([(-12.6, 1.6), (-10, -2), (-4, -4), (2, -6), (7, -4), (8.6, 1), (5, 5), (-2, 4.8 if mouth != "yell" else 2.4), (-10, 4.6 if mouth != "yell" else 2.4)])
    a.puff(m, LIZ, 5, sep=INK, full=True, bias=0.08)
    if mouth != "yell":
        paint(a, a.poly_mask([(-14, 2.6), (-4, 3.4), (5, 1.6), (8, 7), (-14, 7)]) & m, GLOW)
        if mouth == "grit":
            a.line([(-12, 2), (-4, 2), (4, 1)], INK, m)
            a.line([(-11, 3), (-4, 3), (3, 2)], WHITE, m)
            a.px([(-9, 3), (-6, 3), (-3, 3), (0, 3)], INK)
            a.line([(-11, 4), (-4, 4), (3, 3)], INK, m)
        else:
            a.line([(-12, 2), (-8, 3), (-5, 2), (-2, 3), (1, 2), (4, 0)], INK, m)
    a.px([(-11, 0)], INK)
    # 등줄 무늬
    a.line([(6, -3), (7, 1)], LIZ[0], m)
    for (ex, ey, r), rows in zip(((-5, -4.6, 3), (2.4, -4.8, 3.5)), LIZ_EYES[eyes]):
        a.ell(ex, ey, r + 0.6, r + 0.4, LIZ, sep=INK, full=True, bias=0.1)
        bx, by = a.ip(ex, ey)
        a.cv.grid(bx - len(rows[0]) // 2, by - 2, rows, LIZ_C)
    a.pose()


def liz_body(a: Big, neck: Pt, hip: Pt) -> None:
    """저고리와 봇짐 끈"""
    mid = ((neck[0] + hip[0]) / 2, (neck[1] + hip[1]) / 2)
    m = a.limb([neck, mid, hip], [4.4, 5.6, 5.2], COAT, sep=INK, full=True, bias=0.04)
    a.limb([(hip[0] - 5, hip[1] + 1), (hip[0], hip[1] + 2.4), (hip[0] + 5, hip[1] + 0.6)], [1.1] * 3, RED[1:], clip=a._alpha())
    a.line([(neck[0] - 3, neck[1] - 1), (mid[0] - 1, mid[1] + 1), (hip[0] - 3, hip[1])], IV[0], m)


def lizard(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 엉거주춤 내빼려다 뒤를 돌아본다
        liz_tail(a, [(27, 35 + b * 0.6), (34, 39), (41, 38), (45, 32 + b), (42, 28 + b)], [3.4, 3, 2.3, 1.5, 0.6])
        liz_leg(a, (22, 35 + b * 0.6), (16, 37), (13, 42), True, -1.4)
        pack(a, 33, 25 + b, 14)
        liz_leg(a, (27, 36 + b * 0.6), (30, 39), (28, 42))
        liz_arm(a, [(20, 25 + b), (15, 29 + b), (11, 27 + b)], True)
        liz_body(a, (21, 23 + b), (24.4, 33 + b * 0.6))
        a.poly([(24, 21 + b), (27, 23 + b), (19, 31 + b), (17, 29 + b)], WRAP[2], sep=INK, full=True)
        liz_head(a, 18, 16 + b, "peek" if b else "back", "wavy")
        peddler_hat(a, 24, 7.2 + b, 20)
        liz_arm(a, [(25, 26 + b), (26, 31 + b), (20, 30 + b)])
    elif f == 2:
        # 봇짐을 등 뒤로 한껏 돌린다
        liz_tail(a, [(23, 36), (30, 40), (38, 41), (44, 38)], [3.4, 2.8, 2, 0.7])
        liz_leg(a, (21, 36), (13, 37), (10, 42), True)
        liz_arm(a, [(25, 27), (32, 27), (36, 24)], True)
        pack(a, 36.4, 22, 40)
        liz_leg(a, (25, 37), (29, 38), (26, 42))
        liz_body(a, (25, 25), (23.4, 34))
        liz_head(a, 20, 19.6, "keen", "grit", 4)
        peddler_hat(a, 26, 11.6, 24)
        liz_arm(a, [(28, 28), (33, 32), (37, 28)])
    elif f == 3:
        # 온몸으로 봇짐을 휘두른다
        liz_tail(a, [(31, 35), (38, 33), (43, 27), (44, 20)], [3.4, 2.8, 2, 0.7])
        liz_leg(a, (31, 36), (37, 38), (41, 42), True)
        liz_arm(a, [(22, 27), (16, 27), (13, 29)], True)
        liz_leg(a, (26, 36), (20, 38), (20, 42))
        liz_body(a, (24, 26), (29, 34))
        liz_head(a, 24, 18, "keen", "yell", -4)
        peddler_hat(a, 30.4, 10.6, 28)
        pack(a, 11.4, 32, -62, 1)
        liz_arm(a, [(26, 29), (21, 32), (16, 31)])
    else:
        # 꼬리를 떼어 놓고 펄쩍 뛴다
        liz_leg(a, (21, 27), (14, 27), (8, 28), True, -1.6)
        liz_leg(a, (27, 28), (33, 31), (36, 28), False, 1.4)
        liz_arm(a, [(20, 19), (13, 18), (9, 14)], True)
        a.ell(29, 27, 2.6, 2.6, [ROSE[0], ROSE[1], ROSE[2]], sep=INK, full=True)
        liz_body(a, (21, 17), (25, 26))
        liz_head(a, 18, 13, "wide", "yell", 8)
        liz_arm(a, [(25, 19), (32, 18), (35, 13)])
        peddler_hat(a, 33, 9, 30)
        # 남은 꼬리는 저 혼자 꿈틀댄다
        liz_tail(a, [(26, 41), (31, 38.6), (36, 42), (41, 40), (44, 35)], [3, 2.9, 2.3, 1.6, 0.6])
        a.ell(25, 41, 1.5, 2.2, [ROSE[1], ROSE[2]])
        pack(a, 10, 40, -14, 0.62)
    done(a)
    if f == 0:
        sweat(a, 3, 7)
    elif f == 1:
        sweat(a, 3, 10)
    elif f == 3:
        a.cv.line([(4, 15), (2, 19), (2, 23)], WHITE).line([(9, 14), (6, 18), (6, 21)], IV[2])
    elif f == 4:
        a.cv.line([(29, 33), (30, 35)], WHITE).line([(35, 34), (34, 36)], WHITE).line([(23, 34), (24, 36)], WHITE)
    return a


# ---------------------------------------------------------------- 뱀알
SHELL = [PAPER[1], PAPER[3], GLOW, WHITE]
BABY = [LEAF[2], HEAL[1], HEAL[2], HEAL[3]]


def nest(a: Big, back: bool, sag: float = 0) -> None:
    """볏짚 둥지. 갓난것이 있다고 고추를 꿴 금줄을 둘렀다"""
    if back:
        a.ell(24, 38, 15.4, 4.6, [DIRT[0], DIRT[1], DIRT[2]], bias=-0.1)
        for x, dx in ((11, -3), (16, -1.6), (32, 2), (37, 3.4)):
            a.limb([(x, 37), (x + dx, 32.4)], [1, 0.5], STRAW[1:], sep=INK, full=True)
        return
    m = a.shape([(7.4, 36.4), (12, 38.6), (24, 39.8 + sag), (36, 38.6), (40.6, 36.4), (39, 41), (34, 44), (24, 44.6), (14, 44), (9, 41)])
    a.puff(m, STRAW, 5, sep=INK, full=True, bias=0.1)
    for i in range(12):
        x = 10 + i * 2.6
        a.line([(x, 37 + (i * 5) % 3), (x + (-2 if i % 2 else 2.4), 44)], STRAW[(i * 3) % 2], m)
    for p, q in (((9, 39), (4.6, 36.6)), ((39, 39), (43.4, 36)), ((12, 42), (7, 43.4)), ((36, 42), (41.4, 43.6))):
        a.limb([p, q], [1, 0.5], STRAW[1:], sep=INK, full=True)
    r = a.limb([(9.4, 39.6), (17, 41.6), (24, 42.2), (31, 41.6), (38.6, 39.6)], [1.1] * 5, [PAPER[0], PAPER[2], PAPER[3]], sep=DIRT[0], full=True)
    paint(a, r & ((a.xx + a.yy) % 3 == 0), DIRT[1])
    for x, y in ((16, 42), (31, 42)):
        a.cv.grid(x - 1, y - 1, [".g.", "krk", "krk", "RRk", ".k."], {"k": INK, "g": HEAL[1], "r": RED[2], "R": RED[1]})


def crack(a: Art, pts: Sequence[Pt]) -> None:
    a.line(pts, INK)


def snakeegg(f: int) -> Big:
    a = Big(48, 48)
    c = {"k": INK, "p": ROSE[2], "w": WHITE, "m": RED[0], "t": ROSE[1], "y": BRASS[3]}
    nest(a, True)

    def egg(cx: float, cy: float, rx: float, ry: float, rot: float, dent: float = 0) -> np.ndarray:
        """말랑해서 한쪽이 살짝 눌린 알"""
        a.pose(rot, (cx, cy))
        m = a.shape([(cx - rx, cy + 1), (cx - rx * 0.76, cy - ry * 0.7), (cx - rx * 0.1, cy - ry), (cx + rx * 0.6, cy - ry * 0.8 + dent), (cx + rx, cy), (cx + rx * 0.8, cy + ry * 0.7), (cx, cy + ry), (cx - rx * 0.8, cy + ry * 0.76)])
        a.pose()
        a.puff(m, SHELL, 9, sep=INK, full=True, bias=-0.02)
        for x, y in ((0.55, -0.45), (0.72, 0.1), (0.3, -0.72), (-0.45, -0.62), (0.42, 0.3)):
            a.ell(cx + rx * x, cy + ry * y, 1.2, 1, [PAPER[1]], clip=m)
        return m

    if f in (0, 1):
        b = f
        egg(24, 32 + b * 0.8, 10.6 + b * 0.5, 9.4 - b * 0.6, -14, 1)
        a.grid(16, 29 + b, ["k..k....k..k", ".kk......kk.", "pp........pp", ".....kk....."], c)
        nest(a, False)
    elif f == 2:
        # 껍데기를 뚜껑처럼 들고 내다본다
        saw = [(x, 33 if i % 2 else 30.6) for i, x in enumerate(range(8, 42, 3))]

        def half(end: Sequence[Pt]) -> np.ndarray:
            return a.shape([(14, 32), (16.4, 24.6), (23, 20.6), (30.4, 22.4), (34, 31), (32, 38), (24, 41), (16, 38)]) & a.poly_mask([*saw, *end])

        a.ell(24, 29, 9.2, 7.4, BABY, sep=INK, full=True, bias=0.1)
        a.grid(17, 25, [".ww...www.", "wkkw.wkkww", "wkkw.wkkww", ".ww...www."], c)
        a.puff(half([(42, 48), (6, 48)]), SHELL, 9, sep=INK, full=True)
        a.pose(17, (24, 28), (2, -8))
        lid = half([(42, 0), (6, 0)])
        a.pose()
        a.puff(lid, SHELL, 7, sep=INK, full=True, bias=0.04)
        crack(a, [(28, 33), (30, 35), (28, 37)])
        nest(a, False)
    elif f == 3:
        # 머리만 쑥 뽑아 문다
        cup = a.shape([(18, 33), (20, 25), (28, 21), (36, 25), (38.4, 33), (36, 39), (28, 42), (20, 39)])
        a.ell(28.4, 29, 9.4, 3, [INK])
        t = Body(a, way([(29, 36), (31, 28), (27, 20.4), (19, 18), (13, 19)], [3.8, 3.8, 3.9, 4, 4], (0, 2, 6, 8, 10), (-0.7, 0.6, 0.2)))
        t.skin(BABY, YOLK, lambda s, u, v, r: [((u % 6 < 2) & (np.abs(v) < r * 1.3), [LEAF[1], LEAF[2], HEAL[1], HEAL[1]])])
        a.puff(cup & a.poly_mask([*((x, 32.6 if i % 2 else 29.4) for i, x in enumerate(range(15, 46, 3))), (45, 48), (12, 48)]), SHELL, 9, sep=INK, full=True)
        a.puff(a.shape([(17, 25), (12, 31), (5, 32), (5, 29), (9, 24)]), YOLK, 3, sep=INK, full=True)
        a.poly([(17, 23), (12, 29), (5, 29.6), (4, 22)], RED[0], sep=INK, full=True)
        a.limb([(12, 26), (7, 28)], [1.3, 0.9], [ROSE[1], ROSE[2]])
        h = a.shape([(3, 21), (5, 16), (11, 13), (18, 14), (21, 19), (18, 24), (10, 23.6), (4, 23.6)])
        a.puff(h, BABY, 5, sep=INK, full=True, bias=0.12)
        a.grid(5, 23, ["ww", "w."], c)
        a.grid(5, 15, ["kk.....kk.", "wkk..wkkww", "wkkw.wkkww", ".ww...www."], c)
        a.px([(4, 20)], INK)
        # 정수리에 얹힌 껍데기 조각
        g = a.poly([(10, 14), (11, 9), (16, 7), (21, 10), (21, 15.6), (18, 14), (16, 16), (13, 13.4)], SHELL[2], sep=INK, full=True)
        paint(a, g & (a.xx > 17), SHELL[0])
        paint(a, g & (a.xx < 15) & (a.yy < 11), WHITE)
        nest(a, False)
    else:
        egg(25, 33.6, 12.4, 7.6, 6, 3)
        wince(a, 19, 31.6, 1, 3)
        wince(a, 29, 32, -1, 3)
        a.grid(21, 34, [".kkkk.", "kmttmk", ".kkkk."], c)
        crack(a, [(23, 26), (25, 28), (23, 30), (25, 32)])
        nest(a, False, 1)
    done(a)
    if f == 2:
        a.cv.grid(18, 29, [".kkk.", "krrk.", "krrk.", "krrk.", "krRrk", "rk.kr"], {"r": RED[2], "R": RED[1], "k": INK})
        a.cv.line([(9, 20), (11, 22)], WHITE).line([(39, 20), (37, 22)], WHITE)
    elif f == 3:
        specks(a, [(38, 20, 2), (35, 13, 1), (42, 28, 1)], WHITE, SHELL[0])
    elif f == 4:
        for x, y, dx, dy in ((5, 30, -3, -3), (42, 29, 3, -3), (12, 23, -2, -4), (36, 22, 2, -4)):
            b2 = Art(48, 48)
            b2.limb([(x, y), (x + dx, y + dy)], [0.9, 0.6], STRAW[1:])
            a.cv.paste(b2.outline().cv, 0, 0)
    return a


# ---------------------------------------------------------------- 허물
FILM = [STEEL[2], STEEL[3], STEEL[4], WHITE]
HOLLOW = [NIGHT[1], NIGHT[2]]


def lace(t: Body, u: np.ndarray, v: np.ndarray, r: np.ndarray) -> Iterable[tuple[np.ndarray, Ramp]]:
    """성긴 비늘 그물. 몸이 가늘어 곡면을 따라가면 얼룩이 되므로 화면에 반듯하게 놓는다"""
    p, q = (t.a.xx + t.a.yy) % 6, (t.a.xx - t.a.yy) % 6
    yield ((p < 1) | (q < 1)) & (r > 2.4), [STEEL[1], STEEL[2], STEEL[3], STEEL[3]]


def ribbon(a: Big, top: Sequence[Pt], ends: Sequence[Pt], w: float = 4) -> None:
    """바람에 나풀대는 얇은 자락. top은 흐르는 길, ends는 끝단의 갈라진 모양을 정하는 점들"""
    s = spline(top, 6)
    d = np.gradient(s, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
    k = np.linspace(w * 0.5, w * 0.42, len(s))[:, None]
    m = a.poly([*map(tuple, s + n * k), *ends, *map(tuple, (s - n * k)[::-1])], FILM[2], sep=INK, full=True)
    a.line([tuple(p) for p in s + n * (k - 1)], FILM[3], m)
    a.line([tuple(p) for p in s - n * (k - 1)], FILM[1], m)


def tear(a: Big, x: float, y: float, k: float = 1) -> None:
    """너덜너덜하게 찢긴 자리. 빈 속이 들여다보인다. k는 가로 배율"""
    pts = [(-7, 0), (-5, -3), (-3, -1.4), (0, -4), (2, -2), (6, -3), (7, 1), (4, 3), (2, 1.6), (-1, 4), (-4, 2)]
    m = a.poly([(x + i * k, y + j) for i, j in pts], HOLLOW[0], sep=INK, full=True)
    paint(a, m & (a.yy > y), HOLLOW[1])


def husk_tail(a: Big, x: float, y: float) -> None:
    """똬리 뒤로 말려 올라간 꼬리 껍질"""
    Body(a, way([(x - 10, y + 8), (x - 2, y + 6), (x + 1.6, y), (x - 1, y - 5)], [4.4, 3.8, 2.6, 0.8], 0, (-0.5, 0.8, 0.2))).skin(FILM, FILM[1:], lace, bias=0.2)


def film_head(a: Big, x: float, y: float, mood: str, tilt: float = 0) -> None:
    """왕의 머리에서 벗겨진 껍질. 긴 주둥이와 남바위 자국까지 남았고 눈은 뻥 뚫렸다"""
    a.pose(tilt, (0, 0), (x, y))
    if mood == "gape":
        j = a.shape([(5, 2), (4, 9), (-3, 13), (-11, 12), (-9, 4)])
        a.puff(j, FILM, 4, sep=INK, full=True, bias=0.05)
        a.poly([(4, 1), (1, 8), (-8, 10), (-13, 0)], NIGHT[2], sep=INK, full=True)
        a.line([(3, 7), (-3, 9), (-9, 10)], NIGHT[3])
    low = 2.4 if mood == "gape" else 8
    m = a.shape([(-13.6, 1.6), (-11, -4), (-5, -8), (2, -11), (9, -9), (13, -3), (13.6, 6), (11.6, 11), (7, 10.6), (3, low), (-6, low), (-12, min(low, 6))])
    a.puff(m, FILM, 5, sep=INK, full=True, bias=0.12)
    fx, fy = a.at(-4, 1)
    g = (((a.xx + a.yy) % 6 < 1) | ((a.xx - a.yy) % 6 < 1)) & m
    a.tone(g & (np.hypot((a.xx - fx) / 11, (a.yy - fy) / 7) > 1), FILM, -1)
    # 남바위의 털 자국
    trim = [(-8, -5), (0, -6), (6, -3.4), (7.6, 3), (8.4, 10)]
    a.limb(trim, [1.6] * 5, [STEEL[3], WHITE], clip=m, sep=STEEL[2], full=True, bias=0.3)
    if mood == "hurt":
        a.line([(-12, 4), (-9, 5), (-6, 4), (-3, 5), (0, 4), (3, 5)], INK, m)
        a.pose()
        wince(a, x - 7, y - 1, 1, 2)
        wince(a, x + 1, y, -1, 2)
        return
    if mood != "gape":
        a.line([(-13, 3), (-9, 4), (-5, 3), (-1, 5), (3, 4)], INK, m)
        a.line([(-8, 5), (-5, 4), (-1, 6)], NIGHT[3], m)
    k = 1.2 if mood == "gape" else 1
    for ex, rx in ((-7.4, 1.9), (0.6, 2.3)):
        a.ell(ex, -0.8, rx * k + 1, (2.4 * k) + 1, [WHITE])
        a.ell(ex, -0.8, rx * k, 2.4 * k, HOLLOW, bias=-0.35)
    a.pose()


def husk_coil(a: Big, cx: float, cy: float, rad: float, r: float, turn: Sequence[float], z: float = 0) -> Body:
    """얇은 껍질 한 바퀴. 앞면 너머로 뒤쪽 테두리가 비친다"""
    t = Body(a, [ring(cx, cy, rad, r, d) for d in turn])
    m = t.skin(FILM, FILM[1:], lace, bias=0.2)
    d = np.hypot((a.xx - cx) / (rad + r * 0.4), (a.yy - cy - r * 0.35) / (rad * 0.2 + r * 0.3))
    a.tone(m & (np.abs(d - 1) < 0.05) & (a.yy > cy) & (a.xx % 4 < 3), FILM, -1)
    return t


LOOP = (20, 60, 90, 130, 180, 230, 280, 330)


def slough(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        s = f * 2
        husk_tail(a, 41 + f, 30 + f)
        husk_coil(a, 23, 38, 14, 5.4, LOOP)
        k = [ring(24, 33.6, 9.4, 5, d) for d in (370, 420, 450, 500)]
        k += [Knot(18, 29, -6, 4.8, (-0.6, 0.6, 0.2)), Knot(25 + f, 27, -8, 4.8, (-0.9, 0.2, 0.2)), Knot(26 + s * 0.6, 21, -2, 4.8, (-0.9, 0.2, 0.3)), Knot(22 + s * 0.6, 16, 2, 4.8, (-0.7, 0.6, 0.3))]
        Body(a, k).skin(FILM, FILM[1:], lace, bias=0.2)
        tear(a, 22, 34)
        film_head(a, 18 + s, 14 + f, "hush", -3 + s * 2)
        ribbon(a, [(29 + s * 0.6, 11), (35, 10 + f), (40, 6 + s)], [(43, 6 + s), (40.6, 4 + s)], 3.4)
    elif f == 2:
        # 바람을 머금고 뒤로 부푼다
        husk_tail(a, 42, 33)
        husk_coil(a, 23, 38, 14.8, 5.4, LOOP)
        k = [ring(26, 33.6, 10.4, 5.4, d) for d in (370, 420, 450, 500)]
        k += [Knot(22, 28, -6, 5, (-0.6, 0.6, 0.2)), Knot(33, 28, -4, 5, (-0.9, 0.2, 0.2)), Knot(32, 22, 2, 5, (-0.7, 0.6, 0.3))]
        Body(a, k).skin(FILM, FILM[1:], lace, bias=0.2)
        tear(a, 21, 35.6)
        film_head(a, 26, 20, "hush", 12)
        ribbon(a, [(37, 15), (41, 11), (40, 6)], [(41, 4), (39, 5.4)], 3.6)
    elif f == 3:
        # 홑이불처럼 활짝 펴져 덮친다
        husk_coil(a, 32, 39.4, 8, 4.6, (10, 90, 150, 220, 300))
        ribbon(a, [(23, 18), (22, 27), (25, 34)], [(24, 38), (27, 35), (29, 38)], 6)
        ribbon(a, [(31, 17), (31, 25), (33, 31)], [(33, 35), (35, 32), (37, 34)], 6)
        k = [Knot(39, 34, 0, 5, (-0.6, 0.6, 0.2)), Knot(40, 24, 2, 5.4, (-0.8, 0.5, 0.2)), Knot(33, 15, 4, 5.8, (-0.4, 0.9, 0.2)), Knot(22, 12, 6, 5.8, (-0.1, 0.9, 0.2))]
        Body(a, k).skin(FILM, FILM[1:], lace, bias=0.2)
        tear(a, 39.4, 25, 0.5)
        film_head(a, 15, 17, "gape", -12)
        ribbon(a, [(24, 8), (30, 6), (35, 8)], [(39, 7), (36, 6), (38, 4)], 3.6)
    else:
        # 가운데가 쭉 찢어진다
        husk_tail(a, 42, 32)
        husk_coil(a, 23, 38, 14, 5.4, LOOP)
        Body(a, [ring(24, 34, 9.4, 5, d) for d in LOOP]).skin(FILM, FILM[1:], lace, bias=0.2)
        a.ell(24, 31.6, 9, 3, HOLLOW, sep=INK, full=True, bias=-0.35)
        a.poly([(14, 32), (15, 25), (18, 28), (20, 23), (23, 29), (25, 33), (19, 35)], FILM[2], sep=INK, full=True)
        a.poly([(27, 34), (29, 28), (32, 25), (32, 29), (35, 27), (34, 33), (30, 35)], FILM[1], sep=INK, full=True)
        a.poly([(25, 18), (35, 15), (39, 19), (37, 21), (38, 25), (34, 22.6), (33, 27), (30, 22), (27, 24)], FILM[2], sep=INK, full=True)
        film_head(a, 26, 13, "hurt", 14)
        ribbon(a, [(37, 13), (41, 11), (42, 7)], [(43, 4.4), (41, 6)], 3.4)
    done(a)
    if f == 4:
        for x, y in ((7, 17), (11, 22), (41, 24)):
            a.cv.grid(x, y, [".kk.", "kabk", "kbk.", ".k.."], {"k": INK, "a": WHITE, "b": STEEL[3]})
    return a


# ================================================================ 업구렁이
FW, FH, OX = 128, 112, 68
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
MILK = [PAPER[0], PAPER[2], PAPER[3], GLOW]
TENDER = [ROSE[1], ROSE[2], SKIN[3], GLOW, WHITE]  # 막 허물을 벗은 살
TENDER_UNDER = [ROSE[2], SKIN[3], GLOW, WHITE]
TENDER_HEAD = [*TENDER[:4], GLOW]  # 흰자위가 살빛에 묻히지 않게 머리에는 흰빛을 뺀다
SILK = [NIGHT[1], BLUE[1], BLUE[2], BLUE[3]]
FUR = [IV[0], IV[1], IV[2], IV[3], WHITE]
HEAD = 1.16  # 머리를 그린 좌표에 곱하는 배율


class King(Big):
    """머리만 배율을 곱해 그리는 캔버스"""

    k = 1.0

    def at(self, x: float, y: float) -> Pt:
        return super().at(x * self.k, y * self.k)

    def limb(self, pts: Sequence[Pt], radii: Sequence[float], ramp: Ramp, **kw) -> np.ndarray:
        return super().limb(pts, [r * self.k for r in radii], ramp, **kw)

    def ell(self, cx: float, cy: float, rx: float, ry: float, ramp: Ramp, **kw) -> np.ndarray:
        return super().ell(cx, cy, rx * self.k, ry * self.k, ramp, **kw)


def coins(edge: Ramp, face_: Ramp, hole: str) -> Mark:
    """엽전 무늬. 둥근 테와 네모난 구멍"""

    def mark(t: Body, u: np.ndarray, v: np.ndarray, r: np.ndarray) -> Iterable[tuple[np.ndarray, Ramp]]:
        d = np.full(u.shape, 99.0)
        sq = np.full(u.shape, 99.0)
        for row in (-1, 0, 1):
            du = (u + (8.5 if row else 0)) % 17 - 8.5
            dv = v - row * 12
            d = np.minimum(d, np.hypot(du, dv))
            sq = np.minimum(sq, np.maximum(np.abs(du), np.abs(dv)))
        big = r > 7.6
        yield (d < 6.1) & big, edge
        yield (d < 5) & big, face_
        yield (sq < 2.6) & big, edge
        yield (sq < 1.5) & big, [hole] * len(edge)
        # 가늘어지는 꼬리에는 띠만 남는다
        yield (u % 7 < 2) & ~big & (r > 1.6), edge

    return mark


OLD_COIN = coins([DIRT[0], FOX[0], FOX[0], FOX[1], FOX[1]], [BRASS[0], FOX[1], FOX[2], FOX[3], FOX[3]], DIRT[0])
NEW_COIN = coins([ROSE[0], ROSE[1], ROSE[2], ROSE[2], SKIN[3]], [ROSE[1], ROSE[2], SKIN[3], GLOW, WHITE], ROSE[2])


def sack(a: Big, x0: float, x1: float, y: float, h: float, ties: Sequence[float]) -> None:
    """누인 쌀가마니. 배가 부르고 양 끝 귀가 비죽하다. ties는 새끼줄을 두른 자리(0~1)"""
    for x, s in ((x0 + 3, -1), (x1 - 3, 1)):
        a.limb([(x, y - h + 4), (x + s * 3, y - h + 0.6)], [2.4, 1.2], STRAW[:3], sep=INK, full=True)
    mid = (x0 + x1) / 2
    m = a.shape([(x0 + 3, y - h + 3), (mid - (x1 - x0) * 0.2, y - h), (mid + (x1 - x0) * 0.2, y - h), (x1 - 3, y - h + 3), (x1, y - h * 0.45), (x1 - 3, y - 1), (mid, y + 1), (x0 + 3, y - 1), (x0, y - h * 0.45)])
    a.puff(m, STRAW, 10, sep=INK, full=True, bias=0.06)
    weave = (np.floor(a.xx / 3) + np.floor(a.yy / 2)) % 2 == 0
    a.tone(m & weave, STRAW, -1)
    for k in ties:
        x = x0 + (x1 - x0) * k
        bow = (k - 0.5) * 6
        r = a.limb([(x, y - h - 0.6), (x + bow, y - h * 0.5), (x, y + 1)], [1.6] * 3, [PAPER[0], PAPER[2], PAPER[3]], sep=INK, full=True)
        paint(a, r & ((a.xx + a.yy) % 4 == 0), DIRT[2])


def bed(a: Big) -> None:
    """깔고 앉은 쌀가마니 둘과 터진 자리로 새어 나온 쌀"""
    clip = a.yy < GROUND
    sack(a, 63, 124, 108, 21, (0.4, 0.83))
    sack(a, 5, 66, 108, 21, (0.17, 0.6))
    a.ell(18, 98, 3.4, 4, [DIRT[0]], sep=INK, full=True)
    rice = [IV[1], IV[2], IV[3], WHITE]
    m = a.shape([(18, 97), (21, 99), (23, 103), (30, 106), (32, 111), (3, 111), (6, 106), (13, 103), (15, 99)], n=6) & clip
    a.puff(m, rice, 5, sep=INK, full=True, bias=0.16)
    for x, y in ((17, 100), (19, 103), (13, 105), (16, 107), (23, 107), (9, 107), (27, 107), (20, 106)):
        a.cv.px(x, y, IV[1]).px(x + 1, y, IV[2])
    paint(a, a.yy >= GROUND, None)


def keys(a: Big, x: float, y: float, sway: float = 0) -> None:
    """곳간 열쇠 꾸러미. (x, y)는 고리 가운데"""
    for deg, n, side in ((-36, 14, 1), (18, 15, -1)):
        a.pose(deg - sway, (0, 0), (x, y + 4))
        bits = [([(0, 0), (0, n)], [1.3, 1.3]), *(([(0, dy), (side * 3.6, dy)], [1, 1]) for dy in (n - 6, n - 2))]
        for ink in (True, False):
            for pts, rr in bits:
                a.limb(pts, rr, STEEL[2:], sep=INK if ink else None, full=ink, bias=0.05)
    a.pose()
    d = np.hypot(a.xx - x, a.yy - y)
    paint(a, d < 6.6, INK)
    paint(a, d < 2.5, GOLD[2])  # 고리 속으로 비치는 몸
    band = (d > 3.4) & (d < 5.6)
    paint(a, band, BRASS[2])
    paint(a, band & (a.xx - x + a.yy - y < -2), BRASS[3])
    paint(a, band & (a.xx - x + a.yy - y > 4), BRASS[1])


def cord(a: Big, pts: Sequence[Pt]) -> None:
    m = a.limb(pts, [1.8] * len(pts), RED[1:], sep=INK, full=True)
    _, t = along(a, pts, [1.8] * len(pts))
    paint(a, m & ((t * 9 + a.yy * 0.1) % 1 < 0.3), RED[0])


KING_C = {"k": INK, "w": WHITE, "s": IV[2], "l": BRASS[1], "o": BRASS[2]}
SHY_C = KING_C | {"l": ROSE[1], "o": ROSE[2]}
KING_EYES = {
    # 눈꺼풀이 반쯤 내려온 느긋한 눈. 왼쪽이 먼 눈
    "calm": (
        ["..oooooo..", ".oooooooo.", "llllllllll", "kkkkkkkkkk", "wkkkkkwwwk", "wkwkkkwwwk", "wkkkkkwwww", ".wkkkwwww.", "..wwwwww.."],
        ["..ooooooo..", ".ooooooooo.", "lllllllllll", "kkkkkkkkkkk", "kwwkkkkkwww", "wwwkwkkkwww", "wwwkkkkkwww", ".wwwkkkwww.", "..wwwwwww.."],
    ),
    "smile": (
        ["..........", "...kkkk...", ".kkkkkkkk.", "kkk....kkk", "kk......kk"],
        ["...........", "...kkkkk...", ".kkkkkkkkk.", "kkk.....kkk", "kk.......kk"],
    ),
    "keen": (
        ["kk........", "kkkkk.....", "wwkkkkkk..", "wkkkkkkkkk", "wkwkkkwwww", "wkkkkkwwww", ".wkkkwwww.", "..wwwww..."],
        [".........kk", "......kkkkk", "...kkkkkkww", "kkkkkkkkwww", "wwwkwkkkwww", "wwwkkkkkwww", ".wwwkkkwww.", "...wwwww..."],
    ),
    # 눈길을 아래로 피한다
    "away": (
        [".......kk.", "....kkk...", "..........", "...kkkkkk.", "..kwwwwwwk", ".kwwwwwwww", ".kwwwwkkkk", ".kwwwwkwkk", ".kwwwwkkkk", "..wwwwwkk.", "...ssssss."],
        [".kk........", "...kkk.....", "...........", "..kkkkkkk..", ".kwwwwwwwk.", "kwwwwwwwwwk", "kwwwwwkkkkk", "kwwwwwkwkkk", "kwwwwwkkkkk", ".wwwwwwkkw.", "..sssssss.."],
    ),
    "ouch": (
        ["kk........", "kkkkk.....", "..kkkkkk..", ".....kkkk.", "..kkkkkk..", "kkkkk.....", "kk........"],
        [".........kk", "......kkkkk", "...kkkkkk..", "..kkkk.....", "...kkkkkk..", "......kkkkk", ".........kk"],
    ),
}


def cap(a: Big) -> None:
    """남바위. 이마와 귀, 뒷목을 덮고 털로 가를 둘렀다. 머리의 자세를 그대로 따른다"""
    m = a.shape([(-14, -10), (-10, -17), (0, -21), (11, -20), (20, -13), (24, -1), (25, 12), (22, 20), (15, 19), (15, 8), (13, -5), (4, -11), (-6, -11.6)])
    a.puff(m, SILK, 10, sep=INK, full=True, bias=0.08)
    # 금실로 놓은 꽃
    for x, y in ((12, -14), (20.4, 3)):
        for t in range(0, 360, 90):
            a.ell(*polar((x, y), t + 45, 2.1), 1.2, 1.2, [BRASS[2], BRASS[3]], clip=m)
        a.px([(x, y)], RED[2])
    trim = spline([(-14.4, -9.4), (-7, -11.8), (3, -11.4), (11.6, -6.4), (15, 4), (15.6, 13), (18, 19), (23.4, 20.4)])
    arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(trim, axis=0).T))])
    # 털 뭉치를 줄줄이 이어 가장자리가 보송보송하게
    puffs = [(np.interp(d, arc, trim[:, 0]), np.interp(d, arc, trim[:, 1]), 3.0 if i % 2 else 2.5) for i, d in enumerate(np.linspace(0, arc[-1], 19))]
    for x, y, r in puffs:
        a.ell(x, y, r + 0.9, r + 0.9, [INK])
    for x, y, r in puffs:
        a.ell(x, y, r, r, FUR[1:], bias=0.12)
    # 이마 위로 늘어진 붉은 술과 구슬
    t = a.limb([(-4, -20), (-8.6, -19.4), (-12.4, -15.4)], [0.9, 1.9, 2.8], RED[1:], sep=INK, full=True)
    a.line([(-6, -20), (-10, -18), (-13, -14)], RED[1], t)
    a.line([(-6, -19), (-9, -17), (-11, -13)], RED[1], t)
    a.ell(-3.6, -20.6, 2.2, 2.1, TEAL[1:], sep=INK, full=True, bias=0.15)


def king_head(a: King, x: float, y: float, eyes: str, mouth: str, tilt: float = 0, hide: Ramp = GOLD, under: Ramp = MILK, blush: bool = False, hat: float = 0, lift: Pt = (0, 0)) -> None:
    """후덕한 머리. 볼이 처지고 턱이 두 겹이다. (x, y)는 머리 가운데, lift는 남바위가 들린 거리"""
    a.k = HEAD
    a.pose(tilt, (0, 0), (x, y))
    wide = mouth in ("bite", "wail")
    if wide:
        d = 22 if mouth == "bite" else 15
        jaw = a.shape([(12, 4), (9, d - 3), (-2, d + 3), (-15, d + 4), (-21, d), (-14, 8)])
        a.puff(jaw, under, 7, sep=INK, full=True, bias=0.04)
        a.poly([(10, 4), (6, d - 4), (-4, d), (-16, d + 0.6), (-20, 5)], RED[0], sep=INK, full=True)
        a.limb([(4, d - 5), (-5, d - 3.4), (-13, d - 3)], [3, 2.8, 2], [ROSE[0], ROSE[1], ROSE[2]], bias=0.1)
    else:
        jaw = a.shape([(-21, 4), (-19, 12), (-11, 17), (0, 18.6), (11, 16.6), (17, 9), (15, 0), (-10, 0)])
        a.puff(jaw, under, 8, sep=INK, full=True, bias=0.04)
        a.line([(-10, 14.6), (-2, 16), (7, 14.6)], under[0], jaw)
    low = 6 if wide else 8
    m = a.shape([(-24, 1), (-23, -5), (-17, -11), (-8, -15), (2, -17), (13, -13), (18, -4), (19, 5), (14, 8 if wide else 11), (4, low + 1.6), (-8, low + 1), (-18, low), (-23, 5.4)])
    a.puff(m, hide, 12, sep=None if not wide else INK, full=wide, bias=0.02)
    if wide:
        for tx, n in ((-17, 6), (-2, 5)) if mouth == "bite" else ():
            bx, by = a.ip(tx, low - 0.4)
            a.cv.grid(bx - 2, by, ["kwwwk"] * (n - 3) + ["kwwsk", ".kwk.", "..k.."], KING_C)
    else:
        lip = {
            "smile": [(-23, 3), (-18, 8), (-9, 10.4), (1, 9.4), (8, 5), (12, -1)],
            "wavy": [(-22, 7), (-18, 5), (-13, 8), (-8, 6), (-3, 9), (3, 7), (9, 7)],
            "pout": [(-21, 8), (-14, 6.4), (-6, 7), (2, 9.6), (9, 9)],
        }[mouth]
        # 입술 아래는 턱의 살빛이다
        s = [tuple(v) for v in spline(lip, 8)]
        chin = a.poly_mask([*s, (20, 12), (0, 24), (-26, 14)]) & m
        a._put(chin, np.where(a.xx > x + 8, 1, 2), under)
        a.line(s, INK)
        a.line([(u, v + 1) for u, v in s[4:-8]], INK)
        if mouth == "smile":
            a.line([(10, -2), (13, -2), (14, 0)], INK, m)
    # 콧구멍
    a.px([(-21, -2), (-20, -2), (-16, -3), (-15, -3)], hide[0])
    # 볼
    for px, py, r in ((7.6, 2.6, 4.4),) if blush else ((8.4, 3, 3.4), (-20.6, 2.4, 2)):
        a.ell(px, py, r, r * 0.6, [ROSE[2] if blush else FOX[2]], clip=m)
        if blush:
            a.stamp(px, py, [(-3, 1), (-2, 0), (-1, -1), (0, 1), (1, 0), (2, -1)], RED[2])
    for (ex, ey), rows in zip(((-15, -5.4), (0.6, -5.4)), KING_EYES[eyes]):
        bx, by = a.ip(ex, ey + (1.6 if eyes == "away" else 0))
        a.cv.grid(bx - 5, by - len(rows) // 2, rows, SHY_C if blush else KING_C)
    a.pose(tilt + hat, (0, 0), (x + lift[0], y + lift[1]))
    cap(a)
    a.pose()
    a.k = 1.0


LOW = [ring(64, 80, 37.4, 11, d, 0.18) for d in (20, 55, 90, 130, 180)]  # 아랫바퀴의 앞쪽


def coil(a: Big, neck: Sequence[Knot], hide: Ramp, under: Ramp, mark: Mark, b: float = 0, lean: float = 0, tail: bool = True) -> None:
    """가마니 위에 두 바퀴 감은 몸. neck은 윗바퀴에서 이어지는 목"""
    if tail:
        Body(a, [Knot(x, y, z, r, (0, 1, -0.4)) for x, y, z, r in ((118, 60 + b, 0, 1.4), (122, 68 + b, 2, 3), (118, 77, 6, 5), (108, 84, 10, 7))]).skin(hide, under, mark)
    k = [*LOW, *(ring(64, 80, 37.4, 11, d, 0.18) for d in (230, 280))]
    k += [ring(66 + lean * 0.5, 74 + b * 0.5, 31, 11, 330)]
    k += [ring(66 + lean, 68 + b, 24, 10.6, d) for d in (375, 415, 450, 490, 535)]
    k += [Knot(58 + lean, 62 + b, -14, 10.4, (-0.4, 0.8, 0.2))]
    Body(a, [*k, *neck]).skin(hide, under, mark)


FRONT = (-0.86, 0.28, 0.42)


def rise(pts: Sequence[tuple[float, float, float]], r: float = 10) -> list[Knot]:
    return [Knot(x, y, z, r, FRONT) for x, y, z in pts]


def peel(a: Big, pts: Sequence[Pt], seam: Ramp = FILM) -> np.ndarray:
    """벗겨진 허물 조각. 비늘 그물만 남아 얇다"""
    m = a.shape(pts, False)
    a.puff(m, seam, 5, sep=INK, full=True, bias=0.2)
    a.tone(m & (((a.xx + a.yy) % 7 < 1) | ((a.xx - a.yy) % 7 < 1)), seam, -1)
    return m


def king(f: int) -> King:
    a = King(FW, FH)
    b = 1 if f == 1 else 0
    bed(a)
    if f in (0, 1):
        coil(a, rise([(74, 58 + b, -8), (80, 48 + b, -2), (72, 40 + b, 4)]), GOLD, MILK, OLD_COIN, b * 0.6)
        cord(a, [(54, 50 + b), (64, 57 + b), (77, 56 + b), (87, 48 + b)])
        king_head(a, 60, 30 + b, "smile" if b else "calm", "smile")
        keys(a, 65, 60 + b, b * 3)
    elif f == 2:
        # 목을 뒤로 한껏 당겨 겨눈다
        coil(a, rise([(72, 60, -8), (92, 56, -2), (97, 45, 0), (90, 38, 4)]), GOLD, MILK, OLD_COIN, 1, 4)
        cord(a, [(76, 50), (84, 57), (95, 57), (105, 50)])
        king_head(a, 86, 32, "keen", "pout", 9)
        keys(a, 85, 61, 16)
    elif f == 3:
        # 길게 뻗어 문다
        coil(a, rise([(78, 52, -8), (74, 38, -2), (56, 36, 4), (42, 45, 8)]), GOLD, MILK, OLD_COIN, 0, -2)
        cord(a, [(50, 27), (59, 36), (59, 47), (52, 56)])
        king_head(a, 32, 47, "keen", "bite", -6)
        keys(a, 58, 57, -30)
    elif f == 4:
        # 몸을 비틀어 허물을 벗는다. 벗겨진 머리 껍질이 뒤로 늘어진다
        Body(a, [Knot(x, y, 0, r, (-0.5, 0.8, 0.2)) for x, y, r in ((86, 58, 9.4), (99, 50, 8), (108, 41, 7), (111, 32, 6))]).skin(FILM, FILM[1:], lace, bias=0.2)
        film_head(a, 108, 27, "hush", 24)
        coil(a, rise([(74, 62, -8)]), GOLD, MILK, OLD_COIN, 0, 2)
        Body(a, rise([(74, 70, 20), (88, 58, 20), (84, 48, 20), (72, 40, 20)], 9.6)).skin(TENDER, TENDER_UNDER, NEW_COIN)
        # 바나나 껍질처럼 젖혀져 똬리 위로 늘어진 자락
        peel(a, [(62, 62), (56, 60), (47, 66), (42, 75), (50, 73), (53, 81), (59, 74), (66, 84), (71, 75), (79, 85), (83, 75), (91, 82), (93, 72), (102, 74), (99, 64), (95, 59), (88, 62), (78, 66), (68, 65)])
        king_head(a, 60, 33, "ouch", "wavy", -12, TENDER_HEAD, TENDER_UNDER, True, 14, (3, -3))
    else:
        coil(a, rise([(74, 59, -8), (90, 54, -2), (93, 45, 2), (87, 39, 4)]), GOLD, MILK, OLD_COIN, 1, 5)
        cord(a, [(74, 51), (82, 57), (94, 56), (103, 48)])
        king_head(a, 82, 33, "ouch", "wail", 15, hat=9)
        keys(a, 80, 62, 38)
    a.outline()
    if f == 5:
        # 엉덩방아에 튀어 오른 쌀알
        specks(a, [(14, 78, 2), (7, 86, 1), (24, 68, 1), (33, 50, 1), (118, 46, 2)], WHITE, IV[2])
    return a


def bare(f: int) -> King:
    """막 허물을 벗은 네 칸. 꼬리로 배를 가린다"""
    a = King(FW, FH)
    b = 1 if f == 1 else 0
    bed(a)
    skin = (TENDER, TENDER_UNDER, NEW_COIN)

    def hug(pts: Sequence[Pt]) -> None:
        """아랫바퀴 뒤에서 넘어와 배를 가린 꼬리"""
        clip = ~Body(a, LOW).mask
        Body(a, [Knot(x, y, 60, r, (0, 1, -0.4)) for (x, y), r in zip([(109, 86), *pts], (8, 7.6, 7, 6.4, 5.4, 4, 1.6), strict=True)]).skin(*skin, clip=clip)

    if f in (0, 1):
        coil(a, rise([(74, 58 + b, -8), (80, 48 + b, -2), (72, 40 + b, 4)]), *skin, b * 0.6, tail=False)
        hug([(110, 73), (100, 64 + b), (86, 62 + b), (72, 65 + b), (58, 63 + b), (49, 55 + b)])
        king_head(a, 60, 30 + b, "away", "wavy", 4 + b, TENDER_HEAD, TENDER_UNDER, True, 8)
    elif f == 2:
        coil(a, rise([(78, 52, -8), (74, 38, -2), (56, 36, 4), (42, 45, 8)]), *skin, 0, -2, tail=False)
        hug([(110, 72), (102, 60), (90, 54), (78, 54), (68, 60), (60, 69)])
        king_head(a, 32, 47, "ouch", "bite", -6, TENDER_HEAD, TENDER_UNDER, True, 4)
    else:
        coil(a, rise([(74, 59, -8), (90, 54, -2), (93, 45, 2), (87, 39, 4)]), *skin, 1, 5, tail=False)
        hug([(112, 74), (106, 65), (94, 62), (80, 65), (66, 63), (56, 54)])
        king_head(a, 82, 33, "ouch", "wail", 15, TENDER_HEAD, TENDER_UNDER, True, 12)
    a.outline()
    return a


KING_ROWS: Sequence[tuple[Callable[[int], King], Sequence[str]]] = (
    (king, ("idle", "breathe", "ready", "strike", "cast", "hurt")),
    (bare, ("idle", "breathe", "strike", "hurt")),
)


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """비단처럼 접어 붉은 매듭으로 묶은 허물"""
    a = Big(24, 24)
    # 접힌 자락 밖으로 늘어진 꼬리
    a.limb([(17, 14), (20.6, 16), (20, 19.6), (16.6, 21.4)], [2.4, 2.2, 1.5, 0.5], FILM, sep=INK, full=True, bias=0.1)
    # 켜켜이 접은 몸
    m = a.shape([(4, 7), (19, 7), (21, 9), (21, 14), (19, 16), (4, 16), (2, 14), (2, 9)], False)
    a.puff(m, FILM, 4, sep=INK, full=True, bias=0.3)
    a.tone(m & (((a.xx + a.yy) % 4 < 1) | ((a.xx - a.yy) % 4 < 1)), FILM, -1)
    for y in (10, 13):
        a.line([(3, y), (20, y)], FILM[0], m)
        a.line([(3, y + 1), (16, y + 1)], WHITE, m)
    # 앞으로 늘어진 빈 머리
    a.puff(a.shape([(1, 18), (3, 14.6), (7, 13.6), (10, 15.6), (10, 19), (7, 21), (3, 20.6)]), FILM, 3, sep=INK, full=True, bias=0.24)
    a.px([(4, 17), (4, 16), (7, 17), (7, 16)], NIGHT[1])
    a.px([(2, 19), (3, 19), (4, 19), (5, 19)], FILM[0])
    # 노리개 끈과 매듭
    a.poly([(13, 6), (14, 6), (14, 15), (13, 15)], RED[2], sep=STEEL[1], full=True)
    a.cv.grid(8, 1, [
        ".....rr.....",
        "....r..r....",
        "....R..r....",
        ".oo..Rr..rr.",
        "orroRyyRrrrr",
        "r..ryYgyr..R",
        "RrrRygGyRrRR",
        ".RR.RyyR.RR.",
        "...rR..rR...",
        "..rrR..RrR..",
        "..rR....rR..",
    ], {"r": RED[2], "R": RED[1], "o": RED[3], "y": BRASS[2], "Y": BRASS[3], "g": BRASS[2], "G": BRASS[1]})
    return a.outline().cv


# ---------------------------------------------------------------- 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "viper": viper,
    "keelback": keelback,
    "lizard": lizard,
    "snakeegg": snakeegg,
    "slough": slough,
}


def main() -> None:
    im = sheet([[draw(f).cv for f in range(5)] for draw in MOBS.values()], 48, 48)
    frames = [[draw(f) for f in range(len(cols))] for draw, cols in KING_ROWS]
    big = sheet([[a.cv for a in row] for row in frames], FW, FH)
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        icon = charm().im
        for bg, c in (("grass", "#606c3c"), ("cave", "#30281f")):
            preview(im, out / f"mobs_{bg}.png", 4, c, (48, 48))
            preview(big, out / f"king_{bg}.png", 2, c, (FW, FH))
            preview(icon, out / f"charm_{bg}.png", 12, c)
    check_mobs("mobs_snakepit", im)
    for (draw, _), row in zip(KING_ROWS, frames):
        check_king(draw.__name__, row)
    assert not off_palette(big), f"공용 색 밖 {off_palette(big)}"
    save(im, "mobs_snakepit.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    top = int(np.nonzero(np.array(frames[0][0].cv.im)[:, :, 3])[0].min())
    save(big, "boss_housesnake.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for _, cols in KING_ROWS],
    })


if __name__ == "__main__":
    main()
