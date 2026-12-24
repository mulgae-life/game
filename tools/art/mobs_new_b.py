"""새 몹 여섯 종: 달걀귀신, 처녀귀신, 그슨대, 물귀신, 참게, 자라.

실행: python3 tools/art/mobs_new_b.py
결과: public/assets/mob_<id>.png (48x48 다섯 칸. 그슨대만 48x72 다섯 칸 세 줄)
열: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

from mobs import WHITE, Art, Pt, Ramp, spline
from pix import INK, PAL, off_palette, rgba, save, sheet

P = PAL
IV = P["ivory"]
HAIR = P["hair"]
SKIN = P["skin"]
NIGHT = P["night"]
WATER = P["water"]
VOID = P["void"]
PURPLE = P["purple"]
LEAF = P["leaf"]
STEEL = P["steel"]
DIRT = P["dirt"]
RED = P["red"]

FOOT = 45  # 48칸에서 발바닥 외곽선이 놓이는 줄
FOOT_TALL = 69  # 72칸(그슨대)에서 같은 줄


# ---------------------------------------------------------------- 공용 손질
def flat(a: Art, m: np.ndarray, c: str) -> None:
    a._put(m, np.zeros(m.shape, int), [c])


def edge_at(pts: Sequence[Pt], ys: np.ndarray) -> np.ndarray:
    """옆선. y마다 x 하나"""
    s = spline(pts)
    return np.interp(ys, s[:, 1], s[:, 0])


def cloth(
    a: Art,
    left: Sequence[Pt],
    right: Sequence[Pt],
    ramp: Ramp,
    folds: float,
    ph: float = 0,
    hem: Callable[[float], float] | None = None,
    sep: str | None = None,
) -> np.ndarray:
    """두 옆선 사이를 채우는 치마. 주름은 허리에서 모여 밑단으로 벌어진다.
    hem(u)는 가로 위치 0~1에서 밑단을 얼마나 잘라 낼지 돌려준다"""
    y0, y1 = math.ceil(left[0][1]), math.floor(left[-1][1])
    ys = np.arange(y0, y1 + 1)
    xl, xr = edge_at(left, ys), edge_at(right, ys)
    m = np.zeros((a.h, a.w), bool)
    idx = np.zeros((a.h, a.w), int)
    for y, l, r in zip(ys, xl, xr):
        t = (y - y0) / max(1, y1 - y0)
        for x in range(math.ceil(l), math.floor(r) + 1):
            if not (0 <= x < a.w and 0 <= y < a.h):
                continue
            u = (x - l) / max(1.0, r - l)
            if hem and y > y1 - hem(u):
                continue
            w = (u * folds + ph + 0.12 * math.sin(t * 3)) % 1.0
            v = 3 if u < 0.5 else 2 if u < 0.78 else 1
            if w > 0.72 and t > 0.1:
                v -= 1
            if w > 0.88 and t > 0.3:
                v -= 1
            m[y, x] = True
            idx[y, x] = max(0, v)
    a._sep(m, sep)
    a._put(m, a._tidy(m, idx), ramp)
    return m


def rim(a: Art, m: np.ndarray, lit: str, dim: str | None = None, low: float = 999) -> None:
    """어두운 몸이 굴 바닥에 묻히지 않게 가장자리에 빛을 두른다. low 아래 줄은 건너뛴다"""
    p = np.pad(m, 1)
    up, left = ~p[:-2, 1:-1], ~p[1:-1, :-2]
    down, right = ~p[2:, 1:-1], ~p[1:-1, 2:]
    if dim:
        flat(a, m & (down | right) & (a.yy < low), dim)
    flat(a, m & (up | left) & ~right & (a.yy < low), lit)


def done(a: Art) -> Art:
    """부위 사이에 난 한 점짜리 구멍을 메우고 외곽선을 두른다"""
    solid = np.pad(a._alpha(), 1)
    hole = ~solid[1:-1, 1:-1] & solid[:-2, 1:-1] & solid[2:, 1:-1] & solid[1:-1, :-2] & solid[1:-1, 2:]
    for y, x in np.argwhere(hole):
        a.cv.im.putpixel((int(x), int(y)), a.cv.im.getpixel((int(x) + 1, int(y))))
    return a.outline()


def sleeve(
    a: Art, p: Sequence[Pt], r: Sequence[float], ramp: Ramp, sep: str | None, inner: str, fold: float = 1.0
) -> np.ndarray:
    """끝이 반듯하게 잘린 통소매. inner는 소매 속 그늘"""
    (qx, qy), (ex, ey) = a.at(*p[-2]), a.at(*p[-1])
    n = math.hypot(ex - qx, ey - qy)
    ux, uy = (ex - qx) / n, (ey - qy) / n
    d = (a.xx - ex) * ux + (a.yy - ey) * uy
    if sep:
        a.limb(p, r, [inner], clip=d <= 1.3, sep=sep, full=True)
    else:
        a.limb(p, r, [inner], clip=d <= 1.3)
    m = a.limb(p, r, ramp, clip=d <= 0.3, bias=0.12)
    if fold:
        # 팔꿈치에서 끝동으로 흐르는 주름
        s = 1 if uy * 0.4 + ux < 0.2 else -1
        for k in (0.1, 0.55):
            ox, oy = -uy * r[-1] * k * s, ux * r[-1] * k * s
            sx, sy = (qx + ex) / 2 + ox * 0.6, (qy + ey) / 2 + oy * 0.6
            a.line([(sx, sy), (ex + ox, ey + oy)], ramp[1 if k > 0.3 else -2], m)
    return m


def bag(
    a: Art, elbow: Pt, wrist: Pt, drop: float, lean: float, ramp: Ramp, sep: str, inner: str, full: bool = True, rag: float = 0
) -> np.ndarray:
    """팔뚝 아래로 늘어지는 한복 배래. 밑은 둥글고 소매 끝은 트였다.
    drop은 늘어진 길이, lean은 밑단이 쏠리는 쪽, rag는 해진 깊이"""
    (ex, ey), (wx, wy) = elbow, wrist
    top = spline([elbow, ((ex + wx) / 2, (ey + wy) / 2 - 0.8), wrist], 12)
    low = spline(
        [
            (wx + lean, wy + drop),
            ((ex + wx) / 2 + lean * 0.8, (ey + wy) / 2 + drop * 0.98),
            (ex + lean * 0.4, ey + drop * 0.6),
            (ex, ey + 1),
        ],
        12,
    )
    pts = [(float(x), float(y)) for x, y in [*top, *low]]
    m = a.poly_mask(pts)
    n = math.hypot(wx - ex, wy - ey) or 1
    u = ((a.xx - ex) * (wx - ex) + (a.yy - ey) * (wy - ey)) / n**2
    v = a.yy - (ey + (wy - ey) * np.clip(u, 0, 1))
    if rag:
        m &= v < drop - rag * (0.5 + 0.5 * np.sin(a.xx * 1.9 + a.yy * 0.4))
    a._sep(m, sep, full)
    # 위는 밝고, 팔꿈치에서 밑단으로 부챗살 주름이 진다
    w = np.arctan2(v, np.abs(u) * n + 2.5)
    r = np.hypot(v, np.abs(u) * n + 2.5)
    idx = np.where(w < 0.95, 3, 2)
    idx = np.where((np.abs(w - 0.6) * r < 0.45) & (r > 7), 2, idx)
    idx = np.where((np.abs(w - 0.95) * r < 0.5) & (r > 5), 1, idx)
    edge = ~np.roll(m, -1, axis=0)
    idx = np.where(edge, 1, idx)
    a._put(m, a._tidy(m, idx), ramp)
    # 트인 소매 끝의 그늘
    s = 1 if wx < ex else -1
    mouth = m & ~(np.roll(m, s, axis=1) & np.roll(m, 2 * s, axis=1)) & (v > 1.6)
    flat(a, mouth, inner)
    return m


def reramp(a: Art, m: np.ndarray, src: Ramp, dst: Ramp) -> None:
    """명암은 두고 색만 바꾼다. 살갗 위에 옷을 입힐 때 쓴다"""
    px = np.array(a.cv.im)
    old = px.copy()
    for s, d in zip(src, dst, strict=True):
        hit = m & (old == rgba(s)).all(-1)
        px[hit] = rgba(d)
    a.cv.im = Image.fromarray(px, "RGBA")
    a.cv.d = ImageDraw.Draw(a.cv.im)


# ---------------------------------------------------------------- 달걀귀신
def egg(f: int) -> Art:
    a = Art(48, 48)
    W = IV
    SH = [P["paper"][1], P["paper"][2], P["paper"][3], P["glow"][0], WHITE]
    ROPE = [P["paper"][0], P["paper"][2]]
    sp = IV[0]
    b = 1 if f == 1 else 0

    def face(x: float, y: float, r: float = 1.0, rot: float = 0) -> np.ndarray:
        """위가 좁은 달걀. 이목구비는 없고 매끈한 윤만 돈다"""
        t = math.radians(rot)
        dx, dy = a.xx - x, a.yy - y
        v = (-dx * math.sin(t) + dy * math.cos(t)) / (8.8 * r)
        u = (dx * math.cos(t) + dy * math.sin(t)) / (6.8 * r * (1 + 0.17 * v))
        k = np.hypot(u, v)
        m = k <= 1
        a._sep(m, INK, True)
        # 빛 자리에서 멀어지는 동심원 명암과 오른쪽 아래의 되비침
        q = np.hypot(u + 0.34, (v + 0.36) * 0.92)
        idx = np.select([q < 0.62, q < 0.98, q < 1.22], [3, 2, 1], 0)
        idx = np.where((k > 0.86) & (idx == 0), 1, idx)
        a._put(m, a._tidy(m, idx), SH)
        gx, gy = (u + 0.4) / 0.24, (v + 0.44) / 0.2
        flat(a, m & (np.hypot(gx, gy) <= 1), WHITE)
        return m

    def torso(p: Sequence[Pt], collar: Sequence[Pt], knot: Pt, tail: Pt) -> None:
        m = a.poly(p, W[2], sep=sp)
        xs = [q[0] for q in p]
        mid = (min(xs) + max(xs)) / 2
        flat(a, m & (a.xx < mid + 1), W[3])
        flat(a, m & (a.xx > max(xs) - 2.5), W[1])
        a.line([(x + 1, y) for x, y in collar], W[1], m)
        a.line(collar, sp, m)
        # 고름
        a.line([knot, tail], sp)
        a.line([(knot[0] - 1, knot[1]), (tail[0] - 2, tail[1] - 2)], W[1])

    def rope(x0: float, x1: float, y: float, end: Pt) -> None:
        a.line([(x0, y + 1), (x1, y + 1)], ROPE[0])
        a.line([(x0, y), (x1, y)], ROPE[1])
        a.limb([(x0 + 3, y + 1), ((x0 + 3 + end[0]) / 2, (y + end[1]) / 2 + 1), end], [0.8, 0.7, 0.9], ROPE)

    def arm(p: Sequence[Pt], drop: float, lean: float, far: bool = False) -> None:
        """어깨, 팔꿈치, 손목. 손은 소매 속에 감춰져 보이지 않는다"""
        c = [sp, W[0], W[1], W[2]] if far else W
        a.limb(p, [2.5, 2.8, 1.4], c, sep=INK, full=True)
        bag(a, p[1], p[2], drop, lean, c, INK, sp)
        a.limb(p, [2.5, 2.8, 1.4], c, bias=0.2)

    if f in (0, 1):
        sleeve(a, [(18, 25 + b), (14.6, 31 + b), (13, 39 + b)], [2.2, 3, 3.8], W[:3], None, sp)
        a.limb([(17, 43), (11.5, 43.4)], [1.4, 1], [W[1], W[3]])
        cloth(a, [(17.6, 32), (16, 37), (13.4, 44)], [(29, 32), (32, 37), (35, 44)], W, 4.6, 0.12)
        torso(
            [(19, 22 + b), (26, 22 + b), (30.6, 25 + b), (30, 33), (17.4, 33), (16.6, 26 + b)],
            [(25, 22 + b), (20, 28 + b), (18, 32)], (21, 28 + b), (20, 31 + b),
        )
        rope(17, 30, 32, (19, 40))
        sleeve(a, [(28, 26 + b), (31, 32 + b), (31.6, 40.4 + b)], [2.6, 3.6, 4.8], W, sp, sp)
        a.limb([(22, 21 + b), (22.4, 23 + b)], [2.4, 2.4], SH[:2], sep=sp, full=True)
        face(20.6, 12.8 + b, 1, -10)
    elif f == 2:
        a.limb([(20, 43), (13.5, 43.4)], [1.4, 1], [W[1], W[3]])
        cloth(a, [(19, 32), (17, 37), (15, 44)], [(31, 32), (35, 37), (40, 44)], W, 4.6, 0.3)
        torso([(17, 24), (25, 22), (31, 25), (32, 33), (19, 33), (16.6, 28)], [(24, 22), (20, 28), (20, 32)], (21, 28), (22, 31))
        rope(19, 32, 32, (25, 40))
        arm([(19, 26), (14, 24), (7, 19)], 13, 1.5, True)
        a.limb([(21, 22), (22, 24)], [2.4, 2.4], SH[:2], sep=sp, full=True)
        face(19, 13.4, 1, -14)
        arm([(29, 26), (25, 27.4), (12.4, 19.6)], 16, 3)
    elif f == 3:
        arm([(29, 28), (35, 25), (43, 19)], 10, 2, True)
        a.limb([(20, 43), (13.5, 43.4)], [1.4, 1], [W[1], W[3]])
        cloth(a, [(24, 33), (21, 38), (17, 44)], [(35, 33), (38, 38), (43, 44)], W, 4.6, 0.2)
        torso([(22, 27), (28, 24), (34, 27), (36, 34), (24, 34)], [(27, 25), (25, 31), (25, 34)], (27, 30), (30, 32))
        rope(24, 36, 33, (32, 40))
        a.limb([(27.4, 27.4), (23, 26), (15, 20)], [2.8, 2.2, 2.4], SH[:4], sep=INK, full=True)
        for x, y in ((24, 24), (21.6, 23)):
            a.line([(x, y), (x - 1.6, y + 4)], SH[0])
        arm([(32, 28), (36.6, 31), (44, 27)], 12, 1)
        face(11.6, 15.4, 1.34, -24)
    else:
        arm([(26, 27), (19, 24), (10, 21)], 11, -1.6, True)
        a.limb([(20, 43), (14.5, 43.4)], [1.4, 1], [W[1], W[3]])
        cloth(a, [(21, 33), (19, 38), (17, 44)], [(33, 33), (35, 38), (38, 44)], W, 4.6, 0.2)
        torso([(24, 24), (32, 23), (36, 27), (33.6, 34), (21, 34), (22, 28)], [(30, 23), (25, 29), (22, 33)], (26, 29), (23, 32))
        rope(21, 34, 33, (18, 39))
        a.limb([(30, 21), (29, 24)], [2.4, 2.4], SH[:2], sep=sp, full=True)
        m = face(32, 13, 1, 20)
        a.line([(31, 4), (29, 7), (32, 9), (29, 12), (31, 15), (30, 17)], SKIN[0], m)
        a.line([(32, 9), (36, 10), (37, 12)], SKIN[0], m)
        a.line([(29, 12), (27, 13)], SKIN[0], m)
        arm([(33, 28), (27.6, 30.6), (16, 28)], 11, -2)
    return done(a)


# ---------------------------------------------------------------- 처녀귀신
GHOST = [STEEL[1], STEEL[2], IV[2], IV[3]]  # 흰 소복. 그늘만 차갑다
M_FACE = [
    "...HHHHHH...",
    "..HhkkhHHHH.",
    ".HhkkhhhHHHH",
    ".HhkhhhhHHHH",
    "HhWWhhkhhHHH",
    "HWWWWhkhhHHH",
    "HWWWWhhkhHHH",
    "HeeeWHhkhHHH",
    ".WreWHhkhHHH",
    ".WWWwHhkhHHH",
    ".WWWwHhkhHHH",
    ".WrrwHhkhHHH",
    "..WwtHhhHHH.",
    "...tHHhhHHH.",
]
M_CRY = M_FACE[:7] + ["HeWeWHhkhHHH", ".erewHhkhHHH", ".WWWwHhkhHHH", ".WRRwHhkhHHH", ".RRRwHhhhHHH", ".RRRtHhhHHH.", "..wtHHhhHHH."]
M_HURT = M_FACE[:7] + ["HeWWWHhkhHHH", ".WeewHhkhHHH", ".WWWwHhkhHHH", ".WrRwHhkhHHH", ".WRRwHhhhHHH"] + M_FACE[12:]
M_C = {
    "H": HAIR[0], "h": HAIR[1], "k": HAIR[2], "W": WHITE, "w": STEEL[4], "t": STEEL[3],
    "e": INK, "r": RED[2], "R": RED[0],
}


def maiden(f: int) -> Art:
    a = Art(48, 48)
    W = GHOST
    HR = [HAIR[0], HAIR[0], HAIR[1], HAIR[1]]
    sp = W[0]
    SK = [STEEL[2], STEEL[4], WHITE]
    b = 1 if f == 1 else 0

    def rag(seed: float) -> Callable[[float], float]:
        return lambda u: 1.0 + 1.1 * math.sin(u * 13 + seed) + 0.6 * math.sin(u * 29 + seed * 2)

    def hair(p: Sequence[Pt], r: Sequence[float], sep: str | None = None) -> None:
        """머리 타래. 결 한 줄을 얹는다"""
        m = a.limb(p, r, HR, sep=sep, full=sep is not None, bias=0.16)
        a.line([(x - 0.4, y - q * 0.35) for (x, y), q in zip(p[:-1], r)], HAIR[2], m)

    def foot(x: float, y: float, dx: float = -2, far: bool = False) -> None:
        """발끝을 늘어뜨린 맨발"""
        c = [STEEL[1], STEEL[2], STEEL[3]] if far else SK
        a.limb([(x, y - 2), (x, y + 2), (x + dx * 0.4, y + 4), (x + dx, y + 6.4)], [1.5, 1.3, 1.6, 0.7], c, sep=INK, full=True)

    def hand(x: float, y: float, far: bool = False, lift: float = 0) -> None:
        """축 늘어진 손. 손가락 셋이 갈라져 보인다. lift가 음수면 손끝이 위로 솟는다"""
        c = [STEEL[1], STEEL[2], STEEL[3]] if far else SK
        a.limb([(x + 1.6, y), (x - 0.6, y + 1)], [1.5, 1.6], c, sep=INK, full=True)
        for i, (dx, dy) in enumerate(((-3, 4.4), (-1, 5.6), (1, 4.6))):
            if lift < 0:
                a.line([(x - 1 + i, y), (x + dx + 0.6, y + 1 - dy)], c[2 if i == 0 else 1])
            else:
                a.line([(x - 1 + i, y + 2), (x + dx, y + 1 + dy - lift)], c[2 if i == 0 else 1])

    def arm(p: Sequence[Pt], drop: float, lean: float, far: bool = False) -> None:
        c = [INK, W[0], W[1], W[2]] if far else W
        a.limb(p, [2.3, 2.6, 1.7], c, sep=INK, full=True)
        bag(a, p[1], p[2], drop, lean, c, INK, W[0], rag=2.6)
        a.limb(p, [2.3, 2.6, 1.7], c, bias=0.2)

    def torso(p: Sequence[Pt], lit: float, collar: Sequence[Pt]) -> None:
        t = a.poly(p, W[2], sep=sp)
        flat(a, t & (a.xx < lit), W[3])
        a.line(collar, sp, t)

    def skirt(left: Sequence[Pt], right: Sequence[Pt], ph: float, seed: float) -> None:
        cloth(a, left, right, W, 3.6, ph, rag(seed), INK)

    if f in (0, 1):
        hair([(27, 9 + b), (31, 17 + b), (32, 25 + b), (35, 32)], [4.6, 5, 4, 0.7])
        foot(28, 29.6, -2, True)
        foot(22.4, 29.6)
        sleeve(a, [(20, 18 + b), (16.4, 22 + b), (12.6, 24.6 + b)], [2, 2.4, 3], [W[0], W[1], W[2]], None, W[0], fold=0)
        hand(10.4, 26 + b, True)
        skirt([(19.4, 21 + b), (18, 26), (15.6, 32.4)], [(29, 21 + b), (32, 26), (36.6, 32.4)], 0.1, 0.6)
        torso([(20, 15 + b), (27, 15 + b), (30, 18 + b), (29, 23 + b), (19, 23 + b), (18, 18 + b)], 25, [(23, 15 + b), (20, 19 + b), (19, 22 + b)])
        a.line([(19, 22 + b), (28, 22 + b)], W[1])
        # 가까운 손은 긴 소매 속에 있다
        sleeve(a, [(28.4, 18 + b), (30, 22 + b), (30.4, 27 + b)], [2.1, 2.3, 3], W, INK, W[0], fold=0.8)
        a.grid(16, 2 + b, M_FACE, M_C)
        hair([(24.4, 13 + b), (25, 18 + b), (23.6, 26 + b)], [2, 1.7, 0.6])
    elif f == 2:
        hair([(25, 9), (32, 13), (38, 16), (45, 15)], [4.6, 4, 2.6, 0.6])
        hair([(25, 11), (31, 18), (37, 23), (45, 24)], [4.6, 4.4, 3, 0.6])
        foot(37, 29.4, 3, True)
        foot(31.6, 30, 3)
        skirt([(18, 20), (20.4, 25), (25, 33)], [(28, 20), (33, 25), (42, 33)], 0.1, 1.4)
        arm([(20, 18), (14, 18), (8, 15)], 8, 3, True)
        hand(5.6, 15, True, 1)
        torso([(18, 15), (26, 15), (30, 18), (30, 23), (19, 23), (17, 18)], 23, [(22, 15), (19, 19), (19, 22)])
        arm([(27, 18.6), (20.6, 22), (12.4, 20)], 9, 3)
        hand(9.6, 20.4, lift=1)
        a.grid(13, 2, M_FACE, M_C)
        hair([(22, 13), (25, 18), (29, 24)], [2, 1.8, 0.6])
    elif f == 3:
        hair([(29, 8), (36, 9), (41, 5), (46, 6)], [4, 2.6, 1.6, 0.6])
        hair([(29, 11), (36, 14), (41, 12), (46, 15)], [4.4, 3, 1.8, 0.6])
        foot(31, 29.6, 2, True)
        foot(26, 29.4, 2)
        skirt([(23, 20), (21.4, 25), (19.6, 33)], [(32, 20), (34, 25), (37.6, 33)], 0.1, 2.0)
        torso([(22, 15), (30, 15), (33, 18), (32, 23), (22, 23), (21, 18)], 28, [(26, 15), (23, 19), (22, 22)])
        arm([(31, 18.4), (36, 21.6), (42, 18.6)], 11, 1)
        a.limb([(43, 18), (44.6, 16)], [1.4, 1.4], SK, sep=INK, full=True)
        for q in ((43, 13), (45, 13)):
            a.line([(44, 15), q], SK[1])
        for p, r in (
            ([(23, 5), (16, 4), (10, 7), (3, 3)], [2.4, 2, 1.5, 0.6]),
            ([(23, 14), (16, 13), (10, 15), (2, 11)], [2, 1.8, 1.4, 0.6]),
            ([(25, 17), (18, 20), (10, 19), (2, 22)], [2, 1.9, 1.5, 0.6]),
            ([(26, 18), (21, 25), (13, 25), (5, 30)], [2, 2, 1.6, 0.6]),
        ):
            hair(p, r, INK)
        a.grid(18, 2, M_CRY, M_C)
        hair([(27, 13), (28, 18), (26, 23)], [2, 1.8, 0.8])
    else:
        hair([(31, 10), (33, 18), (31, 25), (25, 31)], [4.4, 5, 3.6, 0.7])
        foot(27, 29.6, -3, True)
        foot(21, 29.4, -3)
        skirt([(25, 20), (21.4, 25), (16.4, 34)], [(34, 20), (35, 25), (33, 34)], 0.1, 0.2)
        arm([(27, 18), (21, 16), (13, 12)], 9, -1, True)
        hand(10.6, 11, True, -1)
        torso([(25, 15), (32, 15), (35, 18), (34, 23), (24, 23), (24, 18)], 29, [(28, 15), (26, 19), (25, 22)])
        arm([(32.4, 19), (25, 21.6), (16.6, 19)], 9, -1)
        hand(13.8, 18.6, lift=-1)
        a.grid(23, 3, M_HURT, M_C)
        hair([(32, 14), (32, 19), (29, 26)], [2, 1.8, 0.6])
    return done(a)


# ---------------------------------------------------------------- 그슨대
def shade(f: int, s: int) -> Art:
    """s는 커진 단계 0~2. 어깨가 벌어지고 팔이 길어진다"""
    a = Art(48, 72)
    D = [VOID[0], VOID[1], VOID[2], PURPLE[1]]
    HT = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3]]
    LIT = NIGHT[3]
    base = FOOT_TALL - 1
    b = 1 if f == 1 else 0
    cx = {0: 25, 1: 25, 2: 25, 3: 25, 4: 28}[f]
    sh = [7, 10.5, 14][s]
    hw = [10, 12.5, 15][s]
    hh = [7, 9, 11][s]
    ty = base - [34, 48, 64][s] + b + ({2: 2, 3: 3, 4: 2}.get(f, 0)) * (1 + s) // 2
    sy = ty + hh + [8, 9, 11][s]
    k = [1, 1.45, 1.95][s]

    def arm(p: Sequence[Pt], r: Sequence[float], aim: float, far: bool = False, big: float = 1.0) -> None:
        """길고 굵은 팔과 갈고리손. aim은 손가락이 향하는 각도(0이 왼쪽, 90이 아래)"""
        c = D[:3] if far else [VOID[1], VOID[2], VOID[2], PURPLE[1]]
        lit = NIGHT[2] if far else LIT
        ex, ey = p[-1]
        q = 1.5 * k**0.7 * big
        tips: list[Pt] = []
        nf = 3 if s == 0 else 4
        claw = np.zeros((a.h, a.w), bool)
        for i in range(nf):
            t = math.radians(aim + (i - (nf - 1) / 2) * [40, 34, 32][s])
            ln = ([3.6, 4.2, 4.2][s] + (0.8 if 0 < i < nf - 1 else 0)) * k**0.8 * big
            dx, dy = -math.cos(t), math.sin(t)
            # 마디가 안으로 굽는다
            tt = math.radians(aim + (i - (nf - 1) / 2) * 12)
            mx, my = ex + dx * ln * 0.62, ey + dy * ln * 0.62
            zx, zy = mx - math.cos(tt) * ln * 0.55, my + math.sin(tt) * ln * 0.55
            claw |= a.limb([(ex, ey), (mx, my), (zx, zy)], [1.2 + s * 0.2, 0.9 + s * 0.2, 0.5], [c[1], c[1], lit], sep=INK if s else None, full=True)
            tips.append((zx, zy))
        m = a.limb(p, r, c, sep=INK, full=True, bias=-0.22)
        m |= a.ell(ex, ey, q, q, c, bias=-0.1)
        rim(a, m | claw, lit)
        a.px(tips, NIGHT[3] if far else NIGHT[4])

    def wisp(x: float, y: float, h: float, lean: float, w: float) -> np.ndarray:
        """밑단에서 흘러내리는 어둠 한 가닥"""
        return a.limb([(x, y), (x + lean * 0.4, y + h * 0.5), (x + lean, y + h)], [w, w * 0.8, 0.5], D[:3])

    ph = [0, 1, 2.4, 3.6, 5][f]
    al = [13, 22, 32][s]
    ar = [2, 2.8, 3.8][s], [1.9, 2.5, 3.2][s], [1.7, 2.3, 3][s]
    if f in (0, 1):
        arm([(cx - sh + 2, sy + 1), (cx - sh - 1.6 - s * 0.6, sy + al * 0.4), (cx - sh - 1.4 + s * 0.6, sy + al * 0.74)], ar, 76, True)
    elif f == 2:
        arm([(cx - sh + 3, sy + 2), (cx - sh - 1, sy + al * 0.34), (cx - sh - 2.4 + s, sy + al * 0.62)], ar, 50, True)
    elif f == 4:
        arm([(cx - sh + 2, sy + 1), (cx - sh - 4 + s * 0.5, sy + 3), (cx - sh - 7 + s * 1.6, sy - 4 - s)], ar, -60, True)

    # 등 뒤로 새어 나오는 어둠
    bw = [7, 9.6, 12][s]
    foot = {3: 28, 4: 25}.get(f, 26)
    for i, (u, ln) in enumerate(((0.46, 7.4), (0.76, 8.4))[:s]):
        y = sy + (base - 8 - sy) * u
        x = cx + (foot - cx) * u + sh * (1 - u) + bw * 0.86 * u - 2
        ln *= 0.72 + 0.17 * s
        ln = min(ln + 0.8 * math.sin(ph * 2 + i * 2), 44.6 - x)
        if ln > 1:
            a.limb([(x - 1, y + 2), (x + ln * 0.55, y - ln * 0.2), (x + ln * 0.9, y - ln * 1.1)], [3 + s * 0.6, 1.8 + s * 0.4, 0.5], D[:3])

    # 몸: 넓은 어깨에서 자락으로 흘러내리다 밑에서 풀어진다
    wy = sy + (base - sy) * 0.5
    hem = base - [7, 9, 11][s]
    left = [(cx - sh * 0.45, sy - 3 - s), (cx - sh * 0.95, sy), (cx - sh * 0.98, sy + 3), (foot - bw * 0.84, wy), (foot - bw * 0.92, hem)]
    right = [(cx + sh * 0.45, sy - 3 - s), (cx + sh * 0.95, sy), (cx + sh * 0.98, sy + 3), (foot + bw * 0.84, wy), (foot + bw * 0.92, hem)]
    n = [4, 5, 6][s]
    tail = np.zeros((a.h, a.w), bool)
    for i in range(n):
        u = i / (n - 1)
        x = foot - bw * 0.72 + u * bw * 1.44
        lean = (0.4 + u * 2.4 + 1.1 * math.sin(ph + i * 2.1)) * (0.8 + s * 0.25)
        w = bw * 1.5 / n
        full = base - hem + 2.4
        ln = full if i in (1, n - 2) else full * (0.62 + 0.14 * math.sin(i * 2.7 + ph))
        tail |= wisp(x, hem - 2.4, ln, min(lean, 45 - x), w)
    ys = np.arange(sy - 3 - s, hem + 1)
    m = np.zeros((a.h, a.w), bool)
    idx = np.zeros((a.h, a.w), int)
    for y, l, r in zip(ys, edge_at(left, ys), edge_at(right, ys)):
        for x in range(math.ceil(l), math.floor(r) + 1):
            u = (x - l) / max(1.0, r - l)
            t = (y - ys[0]) / (len(ys) - 1)
            # 결이 어깨에서 밑단으로 휘어 내린다
            w = math.sin(u * 8 + t * 4 + ph) + 0.6 * math.sin(u * 15 - t * 6 + ph * 0.7)
            v = 2.7 - u * 2.5 - t * 0.8 + 0.5 * w
            m[y, x] = True
            idx[y, x] = min(3, max(1 if t > 0.72 + 0.1 * math.sin(x * 1.3) else 0, round(v)))
    a._put(m, a._tidy(m, a._tidy(m, idx)), D)
    rim(a, m | tail, LIT, VOID[2], base - 2)
    # 머리와 삿갓
    hx, hy = cx - 1.5 - s * 0.5, ty + hh + 2
    if f == 3:
        hx -= 2 + s
    a.ell(hx, hy, [5, 6, 7.4][s], [5, 6, 7.4][s], [VOID[0], VOID[0], VOID[1]], sep=INK, full=True)
    a.pose({2: -5, 3: -10, 4: 15}.get(f, -3), (hx, hy), (0, 0))
    dip = 1.4 + s * 0.5
    curve = [(hx + hw * q, ty + hh - 0.6 + dip * (1 - q * q)) for q in (1, 0.7, 0.35, 0, -0.35, -0.7, -1)]
    hat = a.poly_mask([(hx - 1, ty), (hx + 1, ty), (hx + hw * 0.5, ty + hh * 0.42), *curve, (hx - hw * 0.5, ty + hh * 0.42)])
    ca, sa = math.cos(a.ang), math.sin(a.ang)
    lx = ((a.xx - hx) * ca + (a.yy - hy) * sa) / hw
    ly = (-(a.xx - hx) * sa + (a.yy - hy) * ca + hy - ty) / hh
    a._sep(hat, INK, True)
    # 살대마다 빛 받는 면과 그늘 면이 번갈아 나온다
    ray = lx / np.maximum(0.12, ly)
    a._put(hat, np.select([ray < -0.45, ray < 0.15, ray < 0.7], [3, 2, 1], 0), HT)
    for u in (-0.8, -0.45, -0.1, 0.3, 0.7):
        a.line([(hx + hw * u * 0.2, ty + hh * 0.25), (hx + hw * u, ty + hh + dip * (1 - u * u))], HT[1] if u < -0.2 else HT[0], hat)
    for q in (0.45, 0.75):
        ring = hat & (np.abs(ly - q - 0.12 * (1 - lx * lx)) < 0.5 / hh) & ((np.floor(ray * 9) % 2) == 0)
        flat(a, ring, HT[1])
    # 해진 챙
    low = hat & ~np.roll(hat, -1, axis=0)
    flat(a, low, NIGHT[1])
    rim_top = hat & ~np.roll(hat, 1, axis=0) & (a.xx < hx + 1)
    flat(a, rim_top, NIGHT[4])
    a.pose()

    # 눈: 챙 그늘 속에서 희게 빛난다
    ex, ey = round(hx - 2 - s * 0.4), round(hy + [1, 2, 3][s])
    gap = [4, 5, 6][s]
    if f == 4:
        L_, R_ = [(-1, -1), (0, 0), (1, -1)], [(-1, -1), (0, 0), (1, -1)]
    elif s == 0:
        L_, R_ = [(-1, 0), (0, 0), (0, 1)], [(0, 0), (-1, 0), (-1, 1)]
    elif s == 1:
        L_, R_ = [(-1, 0), (0, 0), (0, 1), (1, 1)], [(1, 0), (0, 0), (0, 1), (-1, 1)]
    else:
        L_, R_ = [(-2, -1), (-1, 0), (-1, -1), (0, 0), (0, 1), (1, 1), (1, 0)], [(2, -1), (1, 0), (1, -1), (0, 0), (0, 1), (-1, 1), (-1, 0)]
    if f == 3:
        L_, R_ = [*L_, *((x, y + 1) for x, y in L_)], [*R_, *((x, y + 1) for x, y in R_)]
    for o, pts in ((-gap // 2, L_), (gap // 2 + 1, R_)):
        a.stamp(ex + o, ey, pts, WHITE)

    # 가까운 팔
    if f in (0, 1):
        arm([(cx + sh - 2, sy + 2), (cx + sh + 1 + s * 0.2, sy + al * 0.42), (cx + sh - 2.4 - s, sy + al * 0.78)], ar, 80)
    elif f == 2:
        # 한 팔을 삿갓 위로 치켜든다
        arm([(cx + sh - 2.4, sy + 2), (cx + sh + 2.4 - s * 0.6, sy - 1), (cx + sh + 1.6 - s * 0.9, sy - 8 - s * 4.4)], ar, -70, big=1.1)
    elif f == 3:
        ty2 = [sy + 7, sy + 13, sy + 21][s]
        w = [ar[0] + 0.3, ar[1] + 0.8 + s * 0.2, ar[2] + 1 + s * 0.3]
        arm([(cx + sh - 2.4, sy + 2), (cx + 1, sy + 6 + s * 2), (9 + s * 2.6, ty2)], w, 24, big=1.35)
    else:
        arm([(cx + sh - 2, sy + 2), (cx + sh + 2 - s, sy + 7 + s), (cx + sh + 2 - s * 1.4, sy + 12 + 3 * s)], ar, 96)
    return done(a)


# ---------------------------------------------------------------- 물귀신
def drowned(f: int) -> Art:
    a = Art(48, 48)
    B = [WATER[1], WATER[2], WATER[3], WATER[4]]
    RAG = [HAIR[2], IV[0], IV[1], IV[2]]
    HR = [NIGHT[0], NIGHT[1], NIGHT[2]]
    sp = WATER[0]
    b = 1 if f == 1 else 0
    dry = a.yy < 41.5

    def pool() -> None:
        a.ell(23.5, 40, 20.4, 4.4, [WATER[1], WATER[2]], bias=0.12)
        a.line([(7, 39), (13, 38)], WATER[3])
        a.line([(36, 38), (40, 39)], WATER[3])
        a.line([(10, 42), (15, 43)], WATER[3])

    def ring(x: float, w: float) -> None:
        """몸이 물을 가르는 자리의 물결"""
        a.line([(x - w - 2, 40), (x - w, 41), (x - w * 0.5, 42), (x + w * 0.5, 42), (x + w, 41), (x + w + 2, 40)], WATER[4])
        a.line([(x - w * 0.5, 43), (x + w * 0.7, 43)], WATER[3])

    def hand(x: float, y: float, tips: Sequence[Pt], far: bool = False, big: float = 1) -> None:
        for dx, dy in tips:
            a.limb([(x, y), (x + dx * 0.6, y + dy * 0.5), (x + dx, y + dy)], [1.3 * big, 1.0 * big, 0.6], B[:3] if far else B[1:], sep=None if far else sp, full=not far)
        a.ell(x, y, 1.8 * big, 1.6 * big, B[:3] if far else B[1:])

    def torso(p: Sequence[Pt], r: Sequence[float], tear: Sequence[Pt]) -> None:
        m = a.limb(p, r, B, sep=sp, clip=dry)
        reramp(a, a.poly_mask(tear) & m, B, RAG)

    def head(x: float, y: float, mouth: int = 0, eye: str = "o", sway: float = 0) -> None:
        # 뒤로 붙은 젖은 머리
        a.limb([(x + 2, y - 3), (x + 6, y + 3), (x + 7 + sway, y + 14)], [5.4, 4, 1], HR, sep=INK, full=True)
        a.limb([(x + 3, y), (x + 3 + sway, y + 10)], [4, 0.8], HR)
        # 얼굴
        a.ell(x, y + 0.4, 5.2, 6.4, B, sep=INK, full=True)
        a.limb([(x - 2, y + 4), (x - 2.4, y + 6)], [2.6, 1.8], B[1:])
        # 이마를 덮은 앞머리와 타래
        a.limb([(x - 3, y - 5), (x + 1, y - 6), (x + 5, y - 2)], [2.4, 3, 3], HR)
        for p in ([(x - 4, y - 5), (x - 5.4, y - 1), (x - 5.4, y + 4)], [(x - 1, y - 5), (x - 1.6, y - 1.4)], [(x + 3, y - 4), (x + 3.4, y + 4), (x + 2 + sway * 0.5, y + 10)]):
            a.limb(p, [1.8, 1.3, 0.6] if len(p) == 3 else [1.6, 0.6], HR)
        a.line([(x - 2, y - 7), (x + 3, y - 6), (x + 6, y - 1)], NIGHT[3])
        if eye == "o":
            a.stamp(x, y, [(-4, 0), (-3, 0), (-4, 1), (-3, 1), (0, 0), (1, 0), (0, 1), (1, 1)], INK)
            a.stamp(x, y, [(-4, 1), (0, 1)], P["brass"][3])
            a.stamp(x, y, [(-3, 2), (1, 2)], WATER[1])
        else:
            a.stamp(x, y, [(-4, 0), (-3, 1), (0, 1), (1, 0)], INK)
        if mouth:
            a.ell(x - 1.6, y + 4.2, 1.5, mouth, [INK])
            a.stamp(x - 1.6, y + 5 - mouth, [(-1, 0), (1, 0)], IV[2])
        else:
            a.stamp(x, y, [(-4, 4), (-3, 4), (-2, 4), (-1, 4), (0, 4)], B[2])
            a.stamp(x, y, [(-3, 5), (-2, 5), (-1, 5), (0, 6)], WATER[0])
            a.stamp(x, y, [(-2, 6), (-1, 6)], B[3])

    def weed(p: Sequence[Pt], leaves: Sequence[Pt]) -> None:
        """몸에 걸린 물풀"""
        a.limb(p, [0.8] * len(p), [LEAF[2]])
        for x, y in leaves:
            a.px([(x, y), (x - 1, y + 1)], LEAF[3])
            a.px([(x - 1, y)], LEAF[4])

    pool()
    if f in (0, 1):
        a.limb([(18, 27 + b), (11, 30 + b), (9, 36)], [2.6, 2, 1.6], B[:3], sep=sp)
        hand(8.6, 36, [(-2.6, 1.4), (-1, 3), (1.4, 2.6)], True)
        torso([(28, 42), (26.4, 34 + b * 0.5), (24, 27 + b)], [7.4, 6.2, 6.8], [(23, 20), (40, 18), (40, 44), (29, 44), (26, 38), (27, 34), (24, 31), (24, 26)])
        for y in (31, 33, 35):
            a.line([(20, y + b), (23, y + 1 + b)], WATER[2])
        head(19, 15 + b)
        a.limb([(30, 27 + b), (35, 32 + b), (30, 38)], [3, 2.2, 1.7], B, sep=sp, full=True)
        reramp(a, a.poly_mask([(26, 20), (40, 20), (40, 31 + b), (36, 30 + b), (34, 33 + b), (30, 31 + b)]), B, RAG)
        ring(27, 9)
        hand(28.6, 38.6, [(-3.4, 0.4), (-3, 2.2), (-0.8, 3)])
        weed([(29, 23 + b), (33, 25 + b), (35, 29 + b), (36, 35 + b)], [(34, 27 + b), (36, 31 + b), (37, 34 + b)])
        weed([(17, 7 + b), (21, 7 + b), (24, 10 + b)], [(20, 6 + b), (24, 9 + b)])
    elif f == 2:
        torso([(29, 42), (27, 36), (25, 33)], [7.4, 6.8, 6.6], [(24, 26), (40, 24), (40, 44), (29, 44), (26, 38), (25, 32)])
        head(19, 24)
        ring(27, 9)
        a.limb([(31, 33), (36, 35), (33, 40)], [3, 2.2, 1.7], B, sep=sp, full=True)
        reramp(a, a.poly_mask([(27, 28), (42, 28), (42, 35), (37, 36), (34, 38), (30, 36)]), B, RAG)
        hand(31, 40, [(-3.4, 0.4), (-3, 2.2), (-0.8, 2.6)])
        a.limb([(16, 37), (12, 36), (9.6, 38.6)], [1.6, 1.8, 1.5], B[1:], sep=sp, full=True)
        hand(9.4, 38.6, [(-3.6, 0), (-3, 2.4), (-0.6, 3)])
        weed([(17, 16), (21, 16), (24, 19)], [(20, 15), (24, 18)])
        weed([(30, 30), (34, 31), (37, 35)], [(34, 30), (37, 34)])
    elif f == 3:
        torso([(31, 42), (28, 34), (24, 29)], [7.4, 6.2, 6.8], [(24, 21), (40, 20), (42, 44), (32, 44), (28, 38), (27, 33), (24, 31)])
        for y in (34, 36):
            a.line([(23, y), (26, y + 1)], WATER[2])
        a.limb([(24, 31), (17, 33), (12, 38)], [2.4, 2, 1.7], B[:3], sep=sp, full=True)
        hand(11.4, 38.6, [(-3, 1), (-1.6, 2.4), (1, 2.4)], True)
        a.limb([(23, 23), (25, 29)], [2.8, 3.4], B, bias=-0.2)
        head(21, 17, 2.4, sway=4)
        m = a.limb([(31, 29.6), (21, 31.6), (11, 26.6)], [3.6, 3, 2.3], B, sep=sp, full=True)
        reramp(a, m & a.poly_mask([(25, 24), (40, 22), (40, 36), (27, 36), (28, 33), (24, 31)]), B, RAG)
        hand(8.4, 25, [(-3, -5.6), (-6, -3), (-6, 1.2), (-2.6, 5.4)], big=1.35)
        ring(30, 9)
        weed([(17, 32), (16, 34), (17, 37)], [(17, 34), (17, 36)])
        weed([(19, 9), (23, 9), (26, 12)], [(22, 8), (26, 11)])
    else:
        a.limb([(25, 28), (17, 27), (12, 21)], [2.6, 2, 1.6], B[:3], sep=sp)
        hand(11.6, 20, [(-3, -2), (-1, -4), (1.6, -3)], True)
        torso([(27, 42), (29, 34), (30, 28)], [7.4, 6.2, 6.6], [(31, 20), (44, 18), (42, 44), (30, 44), (28, 38), (31, 33), (29, 28)])
        for y in (32, 34):
            a.line([(25, y), (28, y + 1)], WATER[2])
        head(29, 16, 2, "x")
        a.limb([(35, 29), (39, 34), (37, 40)], [2.8, 2.1, 1.7], B, sep=sp, full=True)
        reramp(a, a.poly_mask([(32, 22), (45, 22), (45, 32), (41, 33), (38, 35), (35, 32)]), B, RAG)
        ring(27, 9)
        weed([(27, 8), (31, 8), (34, 11)], [(30, 7), (34, 10)])
        a.px([(14, 34), (9, 31), (41, 29)], WATER[4])
    return done(a)


# ---------------------------------------------------------------- 참게
def crab(f: int) -> Art:
    a = Art(48, 48)
    ROCK = P["rock"]
    S = [ROCK[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
    L = [DIRT[0], P["lacquer"][2], P["lacquer"][3]]
    C = [P["lacquer"][1], P["lacquer"][2], P["lacquer"][3], P["lacquer"][4], P["fox"][3]]
    TIP = [IV[1], IV[2], IV[3], IV[3], WHITE]
    BELLY = [P["paper"][0], P["paper"][1], P["paper"][3]]
    b = 1 if f == 1 else 0

    def leg(p: Sequence[Pt], far: bool = False) -> None:
        a.limb(p, [2, 1.9, 1.5, 0.6], L[:2] if far else L, sep=INK, full=True)

    def claw(x: float, y: float, ang: float, k: float, gap: float) -> None:
        """집게. ang은 벌어진 쪽 방향(0이 위). k는 크기"""
        a.pose(ang, (x, y), (0, 0))
        a.limb([(x + 2.4 * k, y - 1.6 * k), (x + (4.4 + gap) * k, y - 5.4 * k), (x + (1.6 + gap) * k, y - 10 * k)], [2.2 * k, 1.9 * k, 0.6], C, sep=INK, full=True, tip=(TIP, 0.7))
        a.limb([(x, y + 1.4 * k), (x - 0.8 * k, y - 3 * k)], [3.8 * k, 4.4 * k], C, sep=INK, full=True)
        a.limb([(x - 2.4 * k, y - 4 * k), (x - (3.8 + gap * 0.4) * k, y - 8 * k), (x - (0.6 + gap * 0.4) * k, y - 12.4 * k)], [2.9 * k, 2.2 * k, 0.6], C, tip=(TIP, 0.7))
        if k > 1:
            # 참게는 집게에 털 뭉치가 난다
            for dx, dy in ((-2.4, 0.6), (-0.6, 1.6), (1.2, 1.0), (-1.4, -1.0), (0.6, -0.6)):
                a.line([(x + dx * k, y + dy * k), (x + (dx + 0.2) * k, y + (dy + 1.6) * k)], DIRT[0])
            a.px([(x + (1.6 + i * 0.3) * k, y - (4.6 + i * 1.5) * k) for i in range(2)], IV[2])
        a.pose()

    def arm(p: Sequence[Pt], r: Sequence[float]) -> None:
        a.limb(p, r, C, sep=INK, full=True)

    cx = {2: 26, 3: 29, 4: 27}.get(f, 26)
    cy = {0: 32, 1: 33, 2: 33, 3: 32, 4: 33}[f]
    tilt = {3: -10, 4: 10}.get(f, 0)
    # 다리: 옆으로 기는 몹이라 양쪽으로 벌어진다
    st = {2: (2, -2, 2), 3: (1, 0, 0), 4: (-1, 1, -1)}.get(f, (0, 0, 0))
    for i in range(3):
        fx = cx + 9 + i * 4 + st[i] * 0.5
        leg([(cx + 5 + i * 2, cy + 3), (min(cx + 10 + i * 3, 43.6), cy - 1 + i * 1.0), (min(fx, 44) + 1, cy + 6), (min(fx, 44), 44)], i == 2)
    for i in range(3):
        fx = cx - 9 - i * 4.4 + st[i]
        leg([(cx - 5 - i * 2, cy + 3), (cx - 11 - i * 3, cy + 1 + i * 0.6), (fx - 1.4, cy + 7), (max(fx, 3), 44)], i == 2)

    # 몸통
    a.pose(tilt, (cx, cy), (0, 0))
    a.ell(cx - 0.4, cy + 2.4, 10.4, 6, BELLY, sep=INK, full=True)
    m = a.ell(cx, cy - 1, 12.4, 8, S, sep=INK, full=True, clip=a.poly_mask([(cx - 16, cy - 12), (cx + 16, cy - 12), (cx + 16, cy + 1), (cx + 10, cy + 3), (cx - 10, cy + 3), (cx - 16, cy + 1)]), bias=0.1)
    # 등딱지 골과 가장자리 톱니
    a.line([(cx - 6, cy - 4), (cx - 3, cy - 2), (cx + 3, cy - 2), (cx + 6, cy - 4)], S[1], m)
    a.line([(cx - 3, cy - 2), (cx - 4, cy + 1)], S[1], m)
    a.line([(cx + 3, cy - 2), (cx + 4, cy + 1)], S[1], m)
    for dx in (-10, -7, 7, 10):
        a.px([(cx + dx, cy - 1), (cx + dx - 1, cy)], S[4] if dx < 0 else S[3])
    # 입
    for i in (-1, 1):
        # 맞물린 턱다리 한 쌍과 배마디 골
        a.poly([(cx - 0.5 + i * 0.5, cy + 4), (cx - 0.5 + i * 4, cy + 4), (cx - 0.5 + i * 3, cy + 7), (cx - 0.5 + i * 0.5, cy + 7)], C[2 if i < 0 else 1], sep=INK, full=True)
        a.line([(cx - 0.5 + i * 3.5, cy + 4), (cx - 0.5 + i * 1.5, cy + 4)], C[3 if i < 0 else 2])
        a.line([(cx - 0.5 + i * 6.5, cy + 4), (cx - 0.5 + i * 6, cy + 6)], BELLY[0])
    for dx in (-9, -8, -6, -5, -3, -2, 0, 1, 3, 4):
        a.px([(cx + dx, cy + 2)], S[4] if dx < 0 else S[3])
    a.pose()
    # 눈
    for i, ex in enumerate((cx - 4, cx + 3)):
        ey = cy - 12 + (i * -1 if f == 3 else i if f == 4 else 0)
        a.limb([(ex, cy - 7.4), (ex - 0.4, ey + 1)], [1.3, 1], C[1:3], sep=INK, full=True)
        if f == 4:
            a.ell(ex - 0.4, ey, 2, 1.8, C[1:4], sep=INK, full=True)
            a.stamp(ex, ey, [(-2, 0), (-1, 0), (0, 0)], INK)
        else:
            a.ell(ex - 0.5, ey - 0.5, 2.05, 2.05, HAIR[:3], sep=INK, full=True)
            a.stamp(ex, ey, [(0, -1), (-1, 0), (0, 0)], INK)
            a.stamp(ex, ey, [(-1, -1)], WHITE)

    if f in (0, 1):
        arm([(cx + 9, cy), (cx + 14, cy - 2), (cx + 14.6, cy - 7)], [1.8, 1.7, 1.5])
        claw(cx + 14, cy - 9 + b, 6, 0.62, 0.8)
        arm([(cx - 9, cy), (cx - 15, cy - 1), (cx - 16, cy - 6)], [2.4, 2.4, 2.2])
        claw(cx - 14.6, cy - 12, -4, 1.22, 0.7)
    elif f == 2:
        arm([(cx + 9, cy), (cx + 14, cy + 1), (cx + 14, cy - 4)], [1.8, 1.7, 1.5])
        claw(cx + 13.4, cy - 6, -10, 0.62, 0.8)
        arm([(cx - 9, cy), (cx - 15, cy - 4), (cx - 13, cy - 11)], [2.4, 2.4, 2.2])
        claw(cx - 12, cy - 15.4, 12, 1.2, 1.8)
    elif f == 3:
        arm([(cx + 9, cy), (cx + 13, cy - 5), (cx + 11, cy - 10)], [1.8, 1.7, 1.5])
        claw(cx + 10.6, cy - 12, 12, 0.62, 1.0)
        arm([(cx - 6, cy - 1), (cx - 10, cy - 7), (cx - 13, cy - 4)], [2.6, 2.8, 3])
        claw(cx - 11, cy + 0.6, -106, 1.36, 1.5)
    else:
        arm([(cx + 9, cy), (cx + 13.4, cy - 2), (cx + 13, cy - 7)], [1.8, 1.7, 1.5])
        claw(cx + 12.6, cy - 9, 16, 0.62, 1.2)
        arm([(cx - 9, cy), (cx - 15, cy), (cx - 15.6, cy - 5)], [2.4, 2.4, 2.2])
        claw(cx - 14.6, cy - 8, -29, 1.2, 0.2)
    return done(a)


# ---------------------------------------------------------------- 자라
def turtle(f: int) -> Art:
    a = Art(48, 48)
    G = P["grass"]
    S = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
    RIM = [P["rock"][1], G[1], G[2], G[4], G[5]]
    K = [LEAF[0], G[1], G[3], G[4], G[5]]
    KF = K[:3]
    TH = [P["paper"][0], P["paper"][1], P["paper"][3]]
    b = 1 if f == 1 else 0

    def shell(x: float, y: float, tilt: float = 0) -> None:
        """가죽 같은 납작한 등딱지. 단단한 가운데를 무른 치마가 둘러싼다"""
        t = math.radians(tilt)
        dx, dy = a.xx - x, a.yy - y
        u = (dx * math.cos(t) + dy * math.sin(t)) / 14.8
        v = -dx * math.sin(t) + dy * math.cos(t)
        k = np.hypot(u, v / np.where(v < 0, 7.8, 4.4))
        m = k <= 1
        lum = -0.52 * u - 0.7 * v / 7.8 + 0.49 * np.sqrt(np.clip(1 - k**2, 0, 1))
        a._sep(m, INK, True)
        a._put(m, a._tidy(m, a._tone(lum, 5, 0.06)), RIM)
        q = np.hypot(u / 0.76, (v + 1.7) / np.where(v + 1.7 < 0, 5.3, 3.3))
        disc = q <= 1
        lum = -0.5 * u - 0.75 * (v + 1.7) / 5.3 + 0.49 * np.sqrt(np.clip(1 - q**2, 0, 1))
        a._put(disc, a._tidy(disc, a._tone(lum, 5, 0.0)), S)
        edge = disc & ~np.roll(disc, -1, axis=0)
        flat(a, edge, S[0])
        a.pose(tilt, (x, y), (0, 0))
        # 등뼈를 따라 돋은 잔 돌기와 치마의 점무늬
        for i, (px_, py_) in enumerate(((-6, -4), (-1, -5), (4, -4), (-4, -1), (2, -1), (7, -2))):
            a.px([(x + px_, y + py_), (x + px_ + 1, y + py_)], S[1])
            a.px([(x + px_, y + py_ - 1)], S[4] if i < 4 else S[3])
        for px_, py_ in ((-12, 1), (-8, 2.4), (-3, 3), (3, 3), (8, 2.2), (12, 0.6)):
            a.px([(x + px_, y + py_)], RIM[4] if px_ < 4 else RIM[3])
        a.pose()

    def belly(x: float, y: float, tilt: float = 0) -> None:
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        a.limb([(x - 9 * c, y + 4 - 9 * s), (x + 9 * c, y + 4 + 9 * s)], [2.4, 2.4], TH[:2], sep=INK, full=True)

    def leg(p: Sequence[Pt], far: bool = False, up: float = 0) -> None:
        """물갈퀴 달린 넓적한 발"""
        c = KF if far else K
        a.limb(p, [2.8, 2.4, 1.8], c, sep=INK, full=True)
        ex, ey = p[-1]
        a.limb([(ex + 1, ey), (ex - 2.6, ey + 0.4 - up)], [1.6, 1.4], c if far else K[1:])
        if not far:
            a.px([(ex - 2, ey), (ex, ey)], K[1])
        for i in range(3):
            a.px([(ex - 4 + i * 2, ey + 1 - (up if i == 0 else 0))], IV[1] if far else IV[3])

    def neck(p: Sequence[Pt], r: Sequence[float]) -> None:
        m = a.limb(p, r, K, sep=INK, full=True)
        a.limb([(x - q * 0.5, y + q * 0.5) for (x, y), q in zip(p, r)], [q * 0.45 for q in r], TH[:2], clip=m)
        # 접힌 살 주름
        c = spline(p)
        for t in (0.25, 0.45, 0.65):
            i = int(t * (len(c) - 1))
            (x0, y0), (x1, y1) = c[max(0, i - 3)], c[min(len(c) - 1, i + 3)]
            n = math.hypot(x1 - x0, y1 - y0) or 1
            nx, ny = -(y1 - y0) / n, (x1 - x0) / n
            a.line([(c[i][0] - nx * 0.4, c[i][1] - ny * 0.4), (c[i][0] - nx * 3 if nx < 0 else c[i][0] + nx * 3, c[i][1] - ny * 3 if nx < 0 else c[i][1] + ny * 3)], K[1], m)

    def head(x: float, y: float, ang: float = 0, gape: float = 0, eye: str = "o") -> None:
        a.pose(ang, (x, y), (0, 0))
        if gape:
            a.poly([(x + 2, y + 1), (x - 6, y + 1), (x - 6.4, y + 1.6 + gape), (x + 1, y + 3)], P["lacquer"][0], sep=INK, full=True)
            a.limb([(x + 2, y + 2.6), (x - 2, y + 2.6 + gape * 0.8), (x - 7, y + 2 + gape)], [2, 1.5, 0.8], K[1:4], sep=INK, full=True)
            a.limb([(x, y + 1 + gape * 0.5), (x - 4, y + 0.6 + gape * 0.75)], [0.9, 0.7], [RED[2]])
        a.limb([(x + 3, y + 0.6), (x - 1.4, y)], [3.8, 3.7], K, sep=INK, full=gape > 0)
        a.limb([(x - 2, y + 0.8), (x - 5.4, y + 1)], [3, 1.9], K)
        # 대롱처럼 튀어나온 코
        a.limb([(x - 5, y + 0.4), (x - 8.6, y - 0.4)], [1.4, 1], K[1:])
        a.px([(x - 9, y - 1)], K[0])
        if gape:
            a.line([(x - 6, y + 3), (x + 1, y + 3)], TH[2])
            a.px([(x - 6, y + 4), (x - 4, y + 4)], WHITE)
        else:
            # 두툼한 입술
            a.line([(x - 6, y + 3), (x - 2, y + 4), (x + 2, y + 3)], TH[2])
            a.line([(x - 6, y + 2), (x - 2, y + 3), (x + 2, y + 2)], K[0])
        a.line([(x + 2, y - 1), (x + 5, y)], P["brass"][2])
        a.pose()
        if eye == "o":
            a.stamp(x, y, [(-4, -2), (-3, -3), (-2, -3), (-1, -2), (-1, -1), (-4, -1)], K[0])
            a.stamp(x, y, [(-3, -2), (-2, -2), (-3, -1), (-2, -1)], P["brass"][3])
            a.stamp(x, y, [(-3, -2), (-3, -1)], INK)
        elif eye == "v":
            a.stamp(x, y, [(-4, -3), (-3, -2), (-2, -2), (-1, -1), (0, -1)], K[0])
            a.stamp(x, y, [(-3, -1), (-2, -1)], P["brass"][3])
            a.stamp(x, y, [(-3, -1)], INK)

    if f in (0, 1):
        a.limb([(43, 39), (46, 41)], [1.4, 0.6], K[1:4])
        leg([(38, 38), (42, 41), (43, 43)], True)
        leg([(25, 39), (27, 42), (26, 43)], True)
        neck([(22, 37), (17, 34 + b * 0.5), (17, 28 + b), (15, 23 + b)], [3.8, 3.6, 3, 2.8])
        belly(31, 35 + b)
        leg([(39, 37), (38.6, 40), (36.4, 43)])
        leg([(23, 37), (17.6, 40), (15.4, 43)])
        shell(31, 35 + b)
        head(14, 21 + b)
    elif f == 2:
        a.limb([(43, 38), (46, 37)], [1.4, 0.6], K[1:4])
        leg([(39, 38), (43, 41), (44, 43)], True)
        leg([(27, 39), (29, 42), (29, 43)], True)
        neck([(24, 36), (17, 37), (13, 33), (17, 29)], [3.8, 3.6, 3.2, 3])
        belly(31.4, 35)
        leg([(38, 37), (36, 40), (33.6, 43)])
        leg([(23, 37), (14.6, 40), (11, 43)])
        shell(31.4, 35)
        head(16, 27, 4, eye="v")
    elif f == 3:
        a.limb([(44, 40), (46, 41)], [1.2, 0.6], K[1:4])
        leg([(40, 39), (43, 42), (44, 43)], True)
        leg([(28, 37), (25, 40), (23, 43)], True)
        neck([(28, 34), (22.6, 28), (17.4, 21), (13, 17)], [3.8, 3.4, 3, 2.8])
        belly(32, 35.4, 9)
        leg([(39, 38), (40, 41), (38.6, 43)])
        leg([(25, 36), (19, 36.4), (15, 34)], up=1)
        shell(32, 35.4, 9)
        head(13, 16.6, 12, 7, "v")
    else:
        belly(27, 38)
        shell(27, 38)
        # 등딱지 밑으로 코끝과 겁먹은 눈, 발톱만 남긴다
        a.limb([(14.6, 41), (21, 40.4)], [2.6, 3], [INK])
        a.limb([(18, 42), (14, 41.6), (10.4, 40.8)], [2.6, 2, 1.1], K, full=True)
        a.line([(12, 43), (17, 43)], TH[2])
        a.line([(15, 40), (17, 41), (15, 42)], INK)
        for x in (24, 35):
            a.limb([(x + 1, 43), (x - 1.4, 43.2)], [1.6, 1.3], K[1:], sep=INK, full=True)
            a.px([(x - 3, 44), (x - 1, 44), (x + 1, 44)], IV[3])
    return done(a)


# ---------------------------------------------------------------- 묶기와 검사
MOBS: dict[str, tuple[int, list[Callable[[int], Art]]]] = {
    "egg": (48, [egg]),
    "maiden": (48, [maiden]),
    "shade": (72, [lambda f, s=s: shade(f, s) for s in range(3)]),
    "drowned": (48, [drowned]),
    "crab": (48, [crab]),
    "turtle": (48, [turtle]),
}
# 떠 있는 몹의 땅과 발 사이 간격
FLOAT = {"maiden": (8, 14)}


def build(name: str) -> Image.Image:
    fh, rows = MOBS[name]
    return sheet([[fn(f).cv for f in range(5)] for fn in rows], 48, fh)


def check(name: str, im: Image.Image) -> None:
    """크기, 공용 색, 반투명, 가장자리 잘림, 발바닥 높이"""
    fh, rows = MOBS[name]
    assert im.size == (240, fh * len(rows)), f"{name} 크기 {im.size}"
    assert not off_palette(im), f"{name} 공용 색 밖 {off_palette(im)}"
    px = np.array(im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name} 반투명 픽셀"
    ink = np.array(rgba(INK))
    ground = FOOT_TALL if fh == 72 else FOOT
    for r in range(len(rows)):
        for c in range(5):
            cell = px[r * fh : (r + 1) * fh, c * 48 : (c + 1) * 48]
            solid = cell[:, :, 3] > 0
            fill = solid & (cell != ink).any(-1)
            rim_ = np.ones_like(fill)
            rim_[1:-1, 1:-1] = False
            at = f"{name} {r}줄 {c}번"
            assert not (fill & rim_).any(), f"{at} 가장자리 잘림 {np.argwhere(fill & rim_)[:4].tolist()}"
            low = int(np.nonzero(solid.any(1))[0].max())
            if name in FLOAT:
                lo, hi = FLOAT[name]
                assert lo <= ground - low <= hi, f"{at} 뜬 높이 {ground - low}"
            else:
                assert low == ground, f"{at} 발바닥 {low}, 기대 {ground}"


def main() -> None:
    done = {name: build(name) for name in MOBS}
    for name, im in done.items():
        check(name, im)
    for name, im in done.items():
        save(im, f"mob_{name}.png")


if __name__ == "__main__":
    main()
