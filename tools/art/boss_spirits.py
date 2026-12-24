"""보스 도깨비 대장과 저승사자.

실행: python3 tools/art/boss_spirits.py
결과: public/assets/boss_dokkaebi.png/json(128x112, 9칸), public/assets/boss_reaper.png/json(96x112, 6칸)
모두 왼쪽을 본다. 발바닥 외곽선은 y=109.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

from mobs import _L, WHITE, Art, Pt, Ramp, fire_ball, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
IV, SKIN, HAIR, RED, BRASS = P["ivory"], P["skin"], P["hair"], P["red"], P["brass"]
GROUND = 109


class Big(Art):
    """큰 몸을 그리는 도구. 아무 모양이나 부풀려 명암을 넣고, 옷 주름을 눌러 새긴다"""

    def shape(self, pts: Sequence[Pt], smooth: bool = True, n: int = 10) -> np.ndarray:
        q = [self.at(*p) for p in pts]
        if smooth:
            m = len(q)
            out = []
            for i in range(m):
                p0, p1, p2, p3 = (np.array(q[(i + k) % m]) for k in (-1, 0, 1, 2))
                for t in np.linspace(0, 1, n, endpoint=False):
                    out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t**2 + (3 * p1 - p0 - 3 * p2 + p3) * t**3))
            q = [tuple(v) for v in out]
        im = Image.new("1", (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon([(math.floor(x + 0.5), math.floor(y + 0.5)) for x, y in q], fill=1)
        return np.array(im)

    def puff(
        self, m: np.ndarray, ramp: Ramp, r: float = 8, sep: str | None = None, bias: float = 0, full: bool = False
    ) -> np.ndarray:
        """가장자리에서 r px 안쪽까지 둥글게 부푼 면으로 보고 명암을 넣는다"""
        pad = np.pad(m, 1)
        ring = ~pad & (np.roll(pad, 1, 0) | np.roll(pad, -1, 0) | np.roll(pad, 1, 1) | np.roll(pad, -1, 1))
        ey, ex = np.nonzero(ring)
        yy, xx = np.nonzero(m)
        if not len(yy):
            return m
        d = np.hypot(yy[:, None] + 1 - ey[None], xx[:, None] + 1 - ex[None]).min(1)
        k = 1 - np.minimum(d / r, 1)
        hgt = np.zeros((self.h + 2, self.w + 2))
        hgt[yy + 1, xx + 1] = r * np.sqrt(1 - k**2)
        for _ in range(2):
            hgt = (hgt * 2 + np.roll(hgt, 1, 0) + np.roll(hgt, -1, 0) + np.roll(hgt, 1, 1) + np.roll(hgt, -1, 1)) / 6
        gy, gx = np.gradient(hgt)
        nz = 1 / np.sqrt(gx**2 + gy**2 + 1)
        lum = ((-gx * _L[0] - gy * _L[1] + _L[2]) * nz)[1:-1, 1:-1]
        self._sep(m, sep, full)
        self._put(m, self._tidy(m, self._tone(lum, len(ramp), bias)), ramp)
        return m

    def tone(self, m: np.ndarray, ramp: Ramp, d: int) -> None:
        """이미 칠한 ramp 색을 d단계 밝히거나 어둡게 한다"""
        a = np.array(self.cv.im)
        src = a.copy()
        for i, c in enumerate(ramp):
            a[m & (src == rgba(c)).all(-1)] = rgba(ramp[min(len(ramp) - 1, max(0, i + d))])
        self.cv.im = Image.fromarray(a, "RGBA")
        self.cv.d = ImageDraw.Draw(self.cv.im)

    def wedge(self, pts: Sequence[Pt], w: float, end: float = 0.4) -> np.ndarray:
        """한쪽으로 가늘어지는 선"""
        n = len(pts) - 1
        s = spline([(*self.at(*p), w + (end - w) * i / n) for i, p in enumerate(pts)])
        d = np.hypot(self.xx[..., None] - s[:, 0], self.yy[..., None] - s[:, 1])
        return (d <= np.maximum(s[:, 2], 0.72)).any(-1)

    def fold(self, pts: Sequence[Pt], m: np.ndarray, ramp: Ramp, w: float = 1.2, d: int = -1) -> None:
        """옷 주름. 어두운 골 왼쪽에 밝은 마루를 붙인다"""
        g = self.wedge(pts, w) & m
        lit = np.roll(g, -1, 1) & m & ~g
        self.tone(g, ramp, d)
        if d < 0 and w >= 1:
            self.tone(lit, ramp, 1)

    def tufts(self, items: Sequence[tuple[Pt, Pt, Pt, float]], ramp: Ramp, sep: str | None = INK, bias: float = 0) -> None:
        """(뿌리, 중간, 끝, 굵기) 털 뭉치"""
        for r, c, t, w in items:
            self.limb([r, c, t], [w, w * 0.85, 0.5], ramp, sep=sep, full=True, bias=bias)

    def band(self, pts: Sequence[Pt], w: float, ramp: Ramp, sep: str | None = INK, clip: np.ndarray | None = None) -> np.ndarray:
        return self.limb(pts, [w] * len(pts), ramp, sep=sep, full=True, clip=clip)


# ================================================================ 도깨비 대장
DS = SKIN
DH = [HAIR[0], P["dirt"][0], P["dirt"][1], P["dirt"][2]]
DJ = P["teal"]  # 저고리
DP = [P["dirt"][3], P["paper"][1], P["paper"][2], P["paper"][3]]  # 바지
CAP = P["night"][:4]  # 감투
STRAW = [P["dirt"][1], P["dirt"][3], P["dirt"][4], P["dirt"][5]]
WOOD = P["dirt"][:5]


@dataclass(frozen=True)
class Leg:
    hip: Pt
    knee: Pt
    ankle: Pt
    toe: float = 0  # 발끝이 들린 각도
    r: float = 10.5


@dataclass(frozen=True)
class Dok:
    head: Pt
    lean: float
    off: Pt
    far_leg: Leg
    near_leg: Leg
    far_arm: tuple[Pt, Pt]  # 팔꿈치, 주먹
    near_arm: tuple[Pt, Pt]
    club: tuple[Pt, float, float, str]  # 쥔 곳, 각도(위가 90, 왼쪽이 180), 길이 비율, 그리는 순서
    mood: str = "smile"
    cap: tuple[float, float, float] = (0, 0, 0)
    puff: float = 0
    hands: str = ""  # belt: 상대 샅바를 잡는다, palm: 먼 손을 편다, both: 두 손으로 방망이를 쥔다
    coins: tuple[tuple[int, int, int], ...] = ()
    dust: bool = False  # 방망이가 땅에 부딪혀 흙이 튄다


def polar(p: Pt, deg: float, r: float) -> Pt:
    t = math.radians(deg)
    return (p[0] + math.cos(t) * r, p[1] - math.sin(t) * r)


def dok_club(a: Big, p: Pt, deg: float, k: float = 1) -> None:
    """옹이가 울퉁불퉁한 통나무 방망이. 잎 하나가 돋아 있다"""

    def q(t: float, s: float = 0) -> Pt:
        return polar(polar(p, deg, t * (k if t > 0 else 1)), deg + 90, s)

    for t, s, r in ((21, 5.2, 2.8), (31, -7, 3), (39, 7, 2.8)):
        a.ell(*q(t, s), r, r, WOOD, sep=INK, full=True)
    m = a.limb([q(-9), q(4), q(14), q(26), q(37), q(43)], [2.6, 2.6, 3.8, 6.8, 7.8, 6.4], WOOD, sep=INK, full=True)
    a.ell(*q(-9), 3.2, 3.2, WOOD, sep=INK, full=True)
    # 나뭇결과 옹이
    for s, t0, t1 in ((-2.4, 14, 27), (2.2, 19, 33), (-4.6, 27, 40)):
        a.tone(a.wedge([q(t0, s), q((t0 + t1) / 2, s * 1.25), q(t1, s * 1.1)], 0.6) & m, WOOD, -1)
    for t, s, r in ((24, -1.5, 2.3), (35, 2.6, 3), (41, -3, 2)):
        a.ell(*q(t, s), r, r, WOOD[1:], sep=WOOD[0], full=True, bias=0.1)
        a.px([q(t, s)], WOOD[0])
        a.px([(q(t, s)[0] + 1, q(t, s)[1])], WOOD[1])
    # 손잡이에 감은 새끼줄
    for t in (-6, -3.5, -1, 1.5, 4, 6.5):
        a.line([q(t, -2.6), q(t + 1.6, 2.6)], STRAW[2])
    # 새순
    lx, ly = q(39, -8 if 120 < deg < 300 else 9.5)
    a.limb([(lx, ly), (lx + 1, ly - 3)], [0.6, 0.6], [P["leaf"][2]])
    a.limb([(lx + 1, ly - 3), (lx + 4, ly - 5), (lx + 7, ly - 5)], [0.8, 1.9, 0.6], P["leaf"][2:], sep=None)


def dok_fist(a: Big, x: float, y: float, flip: bool = False) -> None:
    """주먹. 손가락 마디 네 개가 왼쪽에 보인다"""
    a.ell(x, y, 6, 5.6, DS, sep=INK, full=True, bias=0.1)
    s = 1 if flip else -1
    for j in (-2, 0, 2):
        a.line([(x + s * 5, y + j + 0.4), (x + s * 2, y + j + 0.4)], DS[0])
    a.limb([(x - s * 1, y - 3.4), (x + s * 2.6, y - 3.8)], [1.6, 1.3], DS[1:], sep=DS[0])


def dok_palm(a: Big, x: float, y: float) -> None:
    """활짝 편 손"""
    for dx, dy in ((-7, -2), (-5, -7), (0, -8.4), (4.6, -6.4)):
        a.limb([(x, y), (x + dx, y + dy)], [2.4, 1.7], DS, sep=INK, full=True, bias=0.1)
    a.ell(x, y, 5, 4.8, DS, bias=0.1)
    a.limb([(x + 2, y + 1), (x + 7, y - 1)], [2, 1.5], DS, sep=DS[0], bias=0.1)
    a.line([(x - 2, y + 1), (x + 1, y + 2)], DS[1])


def dok_leg(a: Big, g: Leg, far: bool, patch: bool = True) -> None:
    # 종아리와 짚신
    sk = DS[:3] if far else DS
    kx, ky = g.knee
    ax, ay = g.ankle
    a.limb([(kx, ky + 1), ((kx + ax) / 2 + 1, (ky + ay) / 2), (ax, ay)], [5.6, 5.8, 3.8], sk, sep=INK, full=True)
    for i, (dx, t) in enumerate(((-2, 0.45), (1, 0.6), (-1, 0.8), (2, 0.35))):
        hx, hy = kx + (ax - kx) * t + dx, ky + (ay - ky) * t + 1
        a.px([(hx, hy), (hx - (i % 2), hy + 1)], DS[0])
    keep = a.ang, a.piv, a.off
    a.pose(0 if g.toe > 40 else g.toe, (ax, ay))
    if g.toe > 40:
        # 이쪽으로 들린 짚신 바닥
        for i in (-3.2, 0, 3.2):
            a.ell(ax - 3 + i, ay - 9.6 + abs(i) * 0.3, 2, 2.4, sk, sep=INK, full=True)
        sole = a.shape([(ax - 9, ay - 6), (ax - 3, ay - 10), (ax + 3, ay - 6), (ax + 2, ay + 1), (ax + 2, ay + 6), (ax - 3, ay + 8), (ax - 7, ay + 5), (ax - 8, ay)])
        a.puff(sole, STRAW, 5, sep=INK, full=True)
        for j in range(-8, 8, 3):
            a.tone(a.poly_mask([(ax - 10, ay + j + 1), (ax + 4, ay + j - 1), (ax + 4, ay + j - 1)]) & sole, STRAW, -1)
        a.ang, a.piv, a.off = keep
        dok_pants(a, g, far, patch)
        return
    foot = a.shape([(ax + 5, ay - 1), (ax + 6, ay + 4), (ax - 13, ay + 4), (ax - 15, ay + 2), (ax - 11, ay - 1), (ax - 4, ay - 3)])
    a.puff(foot, sk, 4, sep=INK, full=True)
    st = STRAW[:3] if far else STRAW
    sole = foot & a.shape([(ax - 17, ay + 2), (ax + 8, ay + 2), (ax + 8, ay + 6), (ax - 17, ay + 6)], False)
    a._put(sole, np.zeros(sole.shape, int), [st[-1]])
    a.line([(ax - 14, ay + 4), (ax + 6, ay + 4)], st[0])
    for i in range(-13, 6, 3):
        a.px([(ax + i, ay + 3)], st[1])
    # 뒤축과 앞총
    heel = foot & a.shape([(ax + 2, ay - 2), (ax + 8, ay - 2), (ax + 8, ay + 3), (ax + 1, ay + 3)], False)
    a._put(heel, np.zeros(heel.shape, int), [st[-1]])
    a.line([(ax + 2, ay - 1), (ax + 1, ay + 2)], st[0])
    for i in (-9, -5):
        a.line([(ax + i - 1, ay + 1), (ax + i + 2, ay - 3)], st[-1])
        a.line([(ax + i, ay + 1), (ax + i + 3, ay - 3)], st[0])
    a.line([(ax - 12, ay + 1), (ax + 1, ay + 1)], st[0])
    a.ang, a.piv, a.off = keep
    dok_pants(a, g, far, patch)


def dok_pants(a: Big, g: Leg, far: bool, patch: bool) -> None:
    """무릎까지 걷어 올린 바지"""
    kx, ky = g.knee
    ax, ay = g.ankle
    hx, hy = g.hip
    pr = DP[:3] if far else DP
    m = a.limb([(hx, hy), ((hx + kx) / 2 - 0.5, (hy + ky) / 2), (kx, ky)], [g.r, g.r + 0.4, g.r - 2], pr, sep=INK, full=True)
    dx, dy = (kx - hx) * 0.5 + (ax - kx), (ky - hy) * 0.5 + (ay - ky)
    ln = math.hypot(dx, dy) or 1
    ux, uy = dx / ln, dy / ln
    if far and patch:
        q = m & a.shape([(hx - 9, hy - 1), (hx - 2, hy), (hx - 3, hy + 7), (hx - 10, hy + 6)], False)
        a._put(q, np.zeros(q.shape, int), [DJ[1]])
        a.tone(q & np.roll(~q, 1, 1), DJ, 1)
        edge = q & ~(np.roll(q, 1, 0) & np.roll(q, -1, 0) & np.roll(q, 1, 1) & np.roll(q, -1, 1))
        a._put(edge & ((a.xx + a.yy) % 2 == 0), np.zeros(q.shape, int), [DJ[0]])
    for s in (-0.45, 0.1, 0.55):
        w = g.r * s
        a.fold([(kx - uy * w, ky + ux * w), (kx - ux * 6 - uy * w * 1.1, ky - uy * 6 + ux * w * 1.1)], m, pr, 1.0)
    if g.toe > 40 and not far:
        # 앉으면서 엉덩이 쪽으로 몰린 주름
        for p in ([(hx + 5, hy - 7), (hx - 3, hy - 3), (hx - 6, hy + 3)], [(hx + 8, hy + 1), (hx + 1, hy + 4), (hx - 3, hy + 8)], [(hx - 6, hy - 8), (hx - 9, hy - 4)]):
            a.fold(p, m, pr, 1.1)
    w = g.r - 1.4
    c = (kx + ux * 2.6, ky + uy * 2.6)
    a.band([(c[0] - uy * w, c[1] + ux * w), (c[0] + ux * 1.6, c[1] + uy * 1.6), (c[0] + uy * w, c[1] - ux * w)], 2.4, pr, sep=DP[0])


def dok_arm(a: Big, sh: Pt, el: Pt, hd: Pt, far: bool) -> None:
    jr = DJ[:3] if far else DJ
    a.limb([el, ((el[0] + hd[0]) / 2, (el[1] + hd[1]) / 2), hd], [5.8, 6, 4.6], DS, sep=INK, full=True)
    for t, s in ((0.45, -1), (0.6, 1.5), (0.7, -1.8)):
        a.px([(el[0] + (hd[0] - el[0]) * t + s, el[1] + (hd[1] - el[1]) * t + 1)], DS[0])
    m = a.limb([sh, ((sh[0] + el[0]) / 2, (sh[1] + el[1]) / 2), el], [9.4, 8.4, 7.6], jr, sep=INK, full=True)
    dx, dy = el[0] - sh[0], el[1] - sh[1]
    ln = math.hypot(dx, dy) or 1
    ux, uy = dx / ln, dy / ln
    # 어깨에서 흘러내린 주름과 팔꿈치에 몰린 주름
    for t0, s0, t1, s1, w in ((2, 5, 13, 1.5, 1.2), (ln - 9, -6.5, ln - 2, -1, 1.1), (ln - 4, 7, ln - 9, 2, 1.1), (ln + 2, 6.5, ln - 1, 0.5, 0.9)):
        a.fold([(sh[0] + ux * t0 - uy * s0, sh[1] + uy * t0 + ux * s0), (sh[0] + ux * t1 - uy * s1, sh[1] + uy * t1 + ux * s1)], m, jr, w)
    # 걷어붙인 소매 끝
    fx, fy = hd[0] - el[0], hd[1] - el[1]
    fl = math.hypot(fx, fy) or 1
    fx, fy = fx / fl, fy / fl
    c = (el[0] + fx * 4.4, el[1] + fy * 4.4)
    a.band([(c[0] - fy * 5.8, c[1] + fx * 5.8), (c[0] + fx * 1.2, c[1] + fy * 1.2), (c[0] + fy * 5.8, c[1] - fx * 5.8)], 2, IV[1:3] if far else IV[1:], sep=INK)


def dok_torso(a: Big, d: Dok) -> None:
    """a.pose가 이미 걸려 있다. 좌표는 서 있는 몸 기준"""
    b = d.puff
    body = a.limb([(69, 51), (65, 63), (65, 70)], [18.5, 21.5 + b, 19.5 + b], DS, sep=INK, full=True, bias=-0.02)
    # 가슴과 배
    a.tone(a.wedge([(50, 58), (56, 61), (61, 58)], 0.8) & body, DS, -1)
    a.px([(54, 72), (54, 73), (55, 74)], DS[0])
    for x, y in ((54, 55), (57, 57), (55, 60), (52, 57), (58, 54), (56, 64), (55, 67)):
        a.px([(x, y), (x - 1, y + 1)], DS[0])
    # 앞섶이 벌어진 저고리
    near = body & a.shape([(63, 28), (62, 48), (63, 58), (66, 68), (72, 76), (100, 78), (102, 28)], False)
    a.puff(near, DJ, 13, sep=INK, full=False, bias=-0.02)
    far = body & a.shape([(54, 28), (50, 48), (47, 58), (45, 70), (43, 78), (30, 78), (30, 28)], False)
    if d.lean > -15:
        a.puff(far, DJ, 9, bias=-0.1)
    for p, w in (([(84, 76), (80, 66), (82, 58)], 1.5), ([(76, 77), (72, 68), (71, 62)], 1.3), ([(88, 66), (84, 60), (80, 58)], 1.1)):
        a.fold(p, near, DJ, w)
    # 깃과 동정
    for p in ([(63, 38), (62, 48), (63, 58), (66, 68), (72, 77)], [(54, 38), (50, 48), (47, 58), (45, 70)])[: 1 if d.lean < -15 else 2]:
        a.limb(p, [2.2] * len(p), IV[1:], sep=INK, full=True, clip=body, bias=0.1)


def twist(a: Big, pts: Sequence[Pt], w: Sequence[float], step: int) -> None:
    """꼬아 감은 샅바. 비스듬한 골이 되풀이된다"""
    m = a.limb(pts, w, RED, sep=INK, full=True)
    s = spline([a.at(*p) for p in pts], 24)
    keep = a.ang, a.piv, a.off
    a.pose()
    for i in range(step, len(s) - 4, step):
        (x0, y0), (x1, y1) = s[i - 3], s[min(len(s) - 1, i + 3)]
        ln = math.hypot(x1 - x0, y1 - y0) or 1
        ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
        x, y = s[i]
        a.tone(a.wedge([(x - uy * 3.4 + ux * 2, y + ux * 3.4 + uy * 2), (x + uy * 3.4 - ux * 2, y - ux * 3.4 - uy * 2)], 0.3, 0.3) & m, RED, -1)
    a.ang, a.piv, a.off = keep


def dok_satba(a: Big, d: Dok) -> None:
    b = d.puff
    twist(a, [(46 - b, 75), (52, 82), (65, 86), (79, 84), (87, 77)], [2.8, 3.4, 3.8, 3.6, 3], 13)


def dok_thigh_band(a: Big, g: Leg) -> None:
    """허벅지에 두른 샅바 고리와 허리로 이어지는 매듭"""
    (hx, hy), (kx, ky) = g.hip, g.knee
    ln = math.hypot(kx - hx, ky - hy) or 1
    ux, uy = (kx - hx) / ln, (ky - hy) / ln
    cx, cy = hx + (kx - hx) * 0.6, hy + (ky - hy) * 0.6
    w = g.r - 0.6
    twist(a, [(cx - uy * w, cy + ux * w), (cx + ux * 2.5, cy + uy * 2.5), (cx + uy * w, cy - ux * w)], [2.4, 2.6, 2.4], 12)


def dok_knot(a: Big, x: float, y: float, sway: float = 0, k: float = 1) -> None:
    a.limb([(x + 1, y), (x + 4 + sway, y + 8 * k), (x + 3 + sway * 1.6, y + 16 * k)], [1.8, 2.4, 2.6], RED, sep=INK, full=True)
    a.limb([(x, y), (x - 2 + sway, y + 6 * k), (x - 1 + sway * 1.4, y + 12 * k)], [1.6, 2.2, 2.2], RED, sep=INK, full=True)
    a.ell(x, y, 4, 3.6, RED, sep=INK, full=True)
    a.line([(x - 1, y - 1), (x + 1, y + 1)], RED[0])


def dok_head(a: Big, d: Dok) -> None:
    x, y = d.head
    H = DH
    # 뻗친 머리
    wild = 1 if d.mood in ("roar", "hurt", "dizzy") else 0
    a.tufts(
        [
            ((x - 7, y - 5), (x - 13, y - 3 - wild), (x - 16 - wild * 2, y + 3 - wild * 3), 3.4),
            ((x + 6, y - 5), (x + 15, y - 6 - wild), (x + 21 + wild, y - 2 - wild * 5), 5),
            ((x + 6, y - 1), (x + 16, y - 1), (x + 23 + wild, y + 5 - wild * 5), 5),
            ((x + 6, y + 6), (x + 14, y + 10), (x + 18 + wild, y + 17), 5),
            ((x + 6, y + 3), (x + 15, y + 5), (x + 22 + wild, y + 12 - wild * 4), 5),
        ],
        H,
    )
    a.ell(x + 5, y - 1, 11, 11, H)
    a.ell(x - 1, y, 12.6, 11.6, DS, bias=0.12)
    a.ell(x, y - 10.4, 12.6, 3.4, H)
    # 귀
    a.ell(x + 11.4, y + 1, 3.4, 4.4, DS, sep=INK, full=True)
    a.line([(x + 11, y - 1), (x + 12, y + 1), (x + 11, y + 3)], DS[0])
    # 구레나룻
    a.tufts([((x + 8, y - 6), (x + 8, y - 1), (x + 7, y + 4), 2.2)], H, sep=None)
    # 먼 쪽 구레나룻. 볼과 수염 사이 틈을 메운다
    a.stamp(x, y, [(i, j) for i in (-14, -13, -12) for j in (3, 4, 5)] + [(-13, 2), (-12, 2)], H[1])
    # 수염
    B = H
    a.tufts(
        [
            ((x + 7, y + 6), (x + 13, y + 11), (x + 15, y + 18), 4.4),
            ((x - 9, y + 7), (x - 14, y + 11), (x - 17, y + 16), 3.4),
            ((x + 5, y + 9), (x + 9, y + 16), (x + 9, y + 24), 5),
            ((x - 7, y + 9), (x - 11, y + 16), (x - 12, y + 22), 4.4),
            ((x + 1, y + 10), (x + 3, y + 18), (x + 2, y + 27), 5),
            ((x - 4, y + 10), (x - 5, y + 18), (x - 6, y + 26), 5),
        ],
        B,
        sep=H[0],
        bias=0.05,
    )
    chin = a.shape([(x - 13, y + 5), (x - 7, y + 7), (x + 2, y + 4), (x + 9, y + 1), (x + 11, y + 8), (x + 6, y + 15), (x - 3, y + 17), (x - 11, y + 12)])
    a.puff(chin, B, 7, bias=-0.05)
    for p in ([(x + 6, y + 10), (x + 5, y + 16)], [(x - 8, y + 11), (x - 9, y + 16)], [(x + 1, y + 14), (x, y + 20)], [(x + 9, y + 7), (x + 10, y + 12)]):
        a.tone(a.wedge(p, 0.6), B, -1)
    # 입
    mx, my = x - 4, y + 10
    m = d.mood
    if m in ("laugh", "roar"):
        rows = 8 if m == "roar" else 7
        for j in range(rows):
            w = (6, 6, 6, 5, 5, 4, 2)[j] if m == "laugh" else (6, 7, 7, 7, 6, 6, 5, 3)[j]
            a.stamp(mx, my, [(i, j) for i in range(-w, w + 1)], INK)
            if 0 < j < rows - 1:
                a.stamp(mx, my, [(i, j) for i in range(-w + 1, w)], WHITE if j == 1 or (m == "roar" and j == 6) else RED[0] if j < 4 else RED[2])
        a.stamp(mx, my, [(-2, 1), (2, 1)], IV[2])
    elif m in ("grit", "strain"):
        a.stamp(mx, my, [(i, j) for j in range(4) for i in range(-6, 6)], INK)
        a.stamp(mx, my, [(i, j) for j in (1, 2) for i in range(-5, 5)], WHITE)
        a.stamp(mx, my, [(i, j) for j in (1, 2) for i in (-3, 0, 3)], IV[1])
    elif m == "hold":
        # 꾹 다문 입
        a.stamp(mx, my, [(i, 1) for i in range(-5, 6)] + [(-6, 0), (6, 0)], INK)
        a.stamp(mx, my, [(i, 2) for i in range(-3, 4)], P["rose"][1])
    elif m not in ("smile", "breathe"):
        a.stamp(mx, my, [(i, j) for j, w in enumerate((2, 3, 3, 3, 2)) for i in range(-w, w + 1)], INK)
        a.stamp(mx, my, [(i, j) for j in (2, 3) for i in range(-2, 3)], RED[1])
        a.stamp(mx, my, [(-1, 1), (0, 1)], WHITE)
    # 콧수염
    for p in ([(x - 5, y + 6.5), (x - 10, y + 8), (x - 15, y + 5)], [(x - 4, y + 6.5), (x + 2, y + 8), (x + 8, y + 6.4)]):
        a.limb(p, [1.8, 1.8, 0.6], H[1:], sep=H[1], full=True, bias=0.15)
    if m in ("smile", "breathe"):
        # 입꼬리가 콧수염 위로 올라오는 함박웃음
        a.grid(x - 12, y + 7, [
            "kk.............kk",
            "kwk...........kwk",
            ".kwwkkkkkkkkkwwk.",
            ".kwwwwwwwwwwwwwk.",
            "..kwwtwwtwwtwwk..",
            "...kkrrrrrrrkk...",
            ".....kkkkkkk.....",
        ], {"k": INK, "w": WHITE, "t": IV[2], "r": RED[1]})
    # 볼과 딸기코
    a.stamp(x, y, [(5, 1), (6, 1), (7, 1)], SKIN[1])
    a.stamp(x, y, [(-11, 3), (-10, 3), (2, 2), (3, 2), (4, 2), (3, 3), (4, 3)], P["rose"][2])
    a.ell(x - 6, y + 3.4, 3.9, 3.3, [SKIN[1], P["rose"][2], P["rose"][2], SKIN[3]], sep=SKIN[0], full=True, bias=0.0)
    # 눈
    e = INK
    if m in ("smile", "breathe", "roar", "grit", "hold"):
        for ex, w in ((-12, 4), (-1, 5)):
            q = x + ex, y - 3
            a.stamp(*q, [(i, -1) for i in range(w)] + [(-1, 0), (w, 0)], e)
            a.stamp(*q, [(i, j) for i in range(w) for j in range(3)], WHITE)
            a.stamp(*q, [(i, j) for i in range(w - 2) for j in range(3)], e)
            a.stamp(*q, [(w - 3, 0)], WHITE)
            if m in ("smile", "breathe"):
                # 웃느라 밀려 올라온 아래 눈꺼풀
                a.stamp(*q, [(i, 3) for i in range(w)], SKIN[1])
                a.stamp(*q, [(w, 2), (w + 1, 1), (-1, 2)], SKIN[1])
    elif m == "laugh":
        for ex, w in ((-11, 3), (0, 5)):
            a.stamp(x + ex, y - 3, [(-1, 1), (-1, 2), (w, 1), (w, 2)] + [(i, 0) for i in range(w)], e)
    elif m in ("hurt", "strain"):
        a.stamp(x - 11, y - 3, [(0, -1), (1, 0), (2, 1), (1, 2), (0, 3)], e)
        a.stamp(x, y - 3, [(4, -1), (3, 0), (2, 0), (1, 1), (0, 1), (2, 2), (3, 2), (4, 3)], e)
    else:
        for ex in (-13, -1):
            a.grid(x + ex, y - 5, [".eeee.", "ewwwwe", "eweewe", "ewewwe", "eweee.", "eww...", ".eeee."], {"e": e, "w": WHITE})
    # 눈썹
    kind = m in ("smile", "breathe", "laugh")
    bd = {"roar": (2.4, 0), "grit": (2.4, 0), "hold": (1.4, 0), "strain": (2, 0), "hurt": (-1, 2), "dizzy": (-1, 1), "laugh": (-1.4, -1)}.get(m, (0, 0))
    a.limb([(x - 6.4, y - 5.6 - kind + bd[0]), (x - 9, y - 7 - kind * 0.6), (x - 14, y - 6 + bd[1])], [1.0, 1.4, 0.6], H[:2], sep=None)
    a.limb([(x - 1.4, y - 5.6 - kind + bd[0]), (x + 3, y - 7.2 - kind * 0.6), (x + 8, y - 5.6 + bd[1])], [1.0, 1.5, 0.6], H[:2], sep=None)
    # 감투: 앞이 낮고 뒤가 높은 두 단
    cx, cy, rot = d.cap
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x + 6, y - 10), (cx, cy - 1))
    back = a.shape([(x - 3, y - 11), (x - 2, y - 24), (x + 1, y - 27), (x + 10, y - 27), (x + 13, y - 23), (x + 14, y - 10)], False)
    a.puff(back, CAP, 4, sep=INK, full=True, bias=-0.12)
    front = a.shape([(x - 12, y - 9), (x - 11, y - 16), (x - 8, y - 19), (x + 3, y - 20), (x + 6, y - 17), (x + 9, y - 9), (x - 2, y - 8)], False)
    a.puff(front, CAP, 5, sep=INK, full=True, bias=-0.12)
    a.line([(x + 9, y - 10), (x + 13, y - 11)], CAP[0])
    a.line([(x - 11, y - 10), (x - 2, y - 9), (x + 8, y - 10)], CAP[0])
    a.ang, a.piv, a.off = keep


def dok(d: Dok) -> Big:
    a = Big(128, 112)
    up = (d.lean, (68, 80), d.off)

    def world(p: Pt) -> Pt:
        a.pose(*up)
        r = a.at(*p)
        a.pose()
        return r

    p, deg, k, layer = d.club
    front = d.hands in ("belt", "both")  # 먼 팔도 몸 앞으로 나온다
    if layer == "back":
        dok_club(a, p, deg, k)
    if not front:
        dok_arm(a, world((52, 50)), *d.far_arm, True)
    fell = d.mood == "dizzy"

    def legs() -> None:
        dok_leg(a, d.far_leg, True, d.lean > -15)
        dok_leg(a, d.near_leg, False)
        dok_thigh_band(a, d.near_leg)

    if not fell:
        legs()
    a.pose(*up)
    dok_torso(a, d)
    dok_satba(a, d)
    a.pose()
    if fell:
        legs()
    dok_knot(a, *world((87, 77)), sway={"roar": 6, "hurt": 3, "dizzy": 5, "grit": 4}.get(d.mood, 1), k={"dizzy": 0.4, "hold": 0.75, "strain": 0.7}.get(d.mood, 1))
    if front:
        dok_arm(a, world((52, 50)), *d.far_arm, True)
    if d.hands == "palm":
        dok_palm(a, *d.far_arm[1])
    elif d.hands != "belt":
        dok_fist(a, *d.far_arm[1])
    if layer == "mid":
        dok_club(a, p, deg, k)
    dok_head(a, d)
    if layer == "front":
        dok_club(a, p, deg, k)
    if d.hands == "belt":
        (fx, fy), (nx, ny) = d.far_arm[1], d.near_arm[1]
        for (hx, hy), k in (((fx, fy), 13), ((nx, ny), 16)) if d.mood != "hold" else ():
            a.limb([(hx - 1, hy + 2), (hx - 3, hy + k * 0.6), (hx - 1, hy + k)], [2, 2.5, 2.9], RED, sep=INK, full=True)
        twist(a, [(fx, fy), ((fx + nx) / 2, (fy + ny) / 2 + 2.4), (nx, ny)], [2.4, 2.8, 2.4], 11)
        dok_fist(a, fx, fy)
    dok_arm(a, world((85, 52)), *d.near_arm, False)
    dok_fist(a, *d.near_arm[1])
    return a


def coin(a: Big, x: int, y: int, w: int) -> None:
    """네모난 구멍이 난 엽전. w는 뒤집히는 폭"""
    a.ell(x, y, w, 3.4, BRASS[1:], sep=None)
    if w > 2:
        a.px([(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)], INK)


STAND_FAR = Leg((57, 81), (48, 91), (49, 104))
STAND_NEAR = Leg((77, 81), (84, 92), (84, 104))
IDLE = Dok(
    head=(57, 36), lean=0, off=(0, -4), far_leg=STAND_FAR, near_leg=STAND_NEAR,
    far_arm=((35, 59), (44, 73)), near_arm=((97, 65), (81, 64)), club=((81, 64), 50, 1, "mid"),
)
DOK_FRAMES: list[Dok] = [
    IDLE,
    replace(IDLE, head=(57, 37), off=(0, -3), puff=1, far_arm=((34, 60), (43, 74)), near_arm=((98, 66), (81, 65)), club=((81, 65), 49, 1, "mid")),
    # 앞으로 쏠림: 몸이 거의 눕고 뒷다리가 쭉 뻗는다
    Dok(
        head=(38, 51), lean=-40, off=(7, 3), mood="grit", hands="belt",
        far_leg=Leg((56, 86), (38, 90), (38, 104)), near_leg=Leg((82, 85), (100, 91), (112, 99), -20),
        far_arm=((28, 76), (12, 71)), near_arm=((60, 73), (36, 77)), club=((86, 72), 54, 0.95, "back"),
    ),
    # 내려치기: 온몸을 던져 땅을 친다
    Dok(
        head=(55, 50), lean=-34, off=(17, 3), mood="roar", hands="both", cap=(3, -2, 10), dust=True,
        far_leg=Leg((66, 86), (53, 91), (53, 104)), near_leg=Leg((94, 85), (109, 91), (117, 99), -20),
        far_arm=((44, 76), (42, 81)), near_arm=((72, 72), (51, 76)), club=((49, 77), 213, 1, "mid"),
    ),
    # 뚝딱
    Dok(
        head=(58, 42), lean=2, off=(0, 0), mood="laugh", hands="palm",
        far_leg=Leg((57, 84), (46, 91), (44, 104)), near_leg=Leg((78, 84), (90, 92), (90, 104)),
        far_arm=((32, 62), (24, 46)), near_arm=((107, 62), (106, 45)), club=((106, 45), 80, 0.82, "mid"),
        coins=((12, 30, 3), (25, 22, 2), (36, 13, 3), (10, 60, 2)),
    ),
    # 맞음
    Dok(
        head=(78, 39), lean=18, off=(8, -1), mood="hurt", cap=(5, -3, 20), hands="palm",
        far_leg=Leg((66, 82), (52, 87), (42, 100), 24), near_leg=Leg((86, 82), (95, 91), (93, 104)),
        far_arm=((48, 46), (36, 30)), near_arm=((111, 68), (100, 78)), club=((100, 78), 62, 1, "mid"),
    ),
    # 버티고 섬: 다리를 넓게 벌리고 몸을 곧게 세운다
    Dok(
        head=(64, 38), lean=0, off=(5, -1), mood="hold", hands="belt", puff=1.5,
        far_leg=Leg((60, 85), (38, 89), (32, 104)), near_leg=Leg((84, 85), (105, 90), (110, 104)),
        far_arm=((36, 64), (50, 70)), near_arm=((108, 66), (82, 72)), club=((92, 72), 60, 1, "back"),
    ),
    # 뒤로 뺌: 엉덩이를 빼고 앞발 뒤축으로 버틴다
    Dok(
        head=(90, 46), lean=30, off=(8, 2), mood="strain", hands="belt",
        far_leg=Leg((66, 88), (47, 93), (28, 101), 24), near_leg=Leg((86, 86), (101, 93), (98, 104)),
        far_arm=((54, 60), (32, 66)), near_arm=((80, 77), (52, 76)), club=((106, 76), 76, 0.95, "back"),
    ),
    # 엉덩방아: 두 발이 번쩍 들린다
    Dok(
        head=(86, 51), lean=18, off=(14, 16), mood="dizzy", cap=(4, -2, 18),
        far_leg=Leg((74, 94), (54, 82), (36, 68), 50, 10), near_leg=Leg((88, 97), (64, 95), (42, 90), 48, 10),
        far_arm=((58, 58), (56, 40)), near_arm=((117, 82), (113, 99)), club=((40, 100), 178, 0.72, "back"), hands="palm",
    ),
]


def dok_frame(d: Dok) -> Big:
    a = dok(d)
    for c in d.coins:
        coin(a, *c)
    if d.dust:
        for x, y, r in ((4, 94, 2), (9, 84, 1.4), (30, 103, 2.6), (24, 106, 2.4), (36, 98, 1.5), (4, 105, 2.4), (18, 79, 1.2)):
            a.ell(x, y, r, r * 0.9, P["dirt"][1:5], sep=None, bias=0.1)
    a.outline()
    return a


# ================================================================ 저승사자
RB = [P["void"][0], P["night"][0], P["night"][1], P["night"][2]]  # 도포
RL = P["night"][1:]  # 깃
LIN = P["purple"][:3]  # 도포 안감
PALE = [IV[0], IV[1], IV[2], IV[3]]
PP = P["paper"]

# 핏기 없는 얼굴. 처진 눈과 눈 밑 그늘, 먹 묻은 입술
R_FACE = {
    "calm": [
        "...gggggggggHHHHHH",
        "..gtttttttttttHHHH",
        "..tttttttttttttHHH",
        "..WWWWWWWWWWWWtHHH",
        "..WWeWWWWeeeWWWtHH",
        "..eeWWWWWWWWeeWtHH",
        "..WWWWWWWWWWWWWtHH",
        "..eeeWWWWeeeeeWtHH",
        "..weWWWWWweewWeWsH",
        "..vvWWWWWvvvvWWtWs",
        ".WWWWWWWWWvvWWWtts",
        "WWWWWWWWWWWWWWWsst",
        ".WWtWWWWWWWWWWss..",
        ".ttWWWWWWWWWWWss..",
        "..WWWWWWWWWWWss...",
        "..kkkkkWWWWWWst...",
        "..WkkkkgWWWWst....",
        "...WWWWggWWsst....",
        "...WWWWWWWsst.....",
        "....WWWWWsst......",
        ".....ssssst.......",
    ],
}


def _face(base: str, rows: dict[int, str]) -> list[str]:
    f = list(R_FACE[base])
    for i, t in rows.items():
        f[i] = t
    return f


R_FACE["call"] = _face("calm", {
    14: "..WkkkWWWWWWWss...", 15: "..kRRRkWWWWWWst...", 16: "..kRRRkkWWWWst....", 17: "..kkRRkWWWWsst....", 18: "...WWWgWWWsst.....",
})
R_FACE["stern"] = _face("calm", {
    4: "..eeWWWWWWWeeeWtHH", 5: "..WWeeWWeeeWWWWtHH", 7: "..eeeeWWeeeeeeWtHH", 14: "..WkkkkkWWWWWss...", 15: "..kwwwwkWWWWWst...", 16: "..kkkkkkWWWWst....",
})
R_FACE["glow"] = _face("stern", {
    8: "..fccWWWWcffcceWsH", 9: "..vccWWWWcccvWWtWs", 14: "..WkkkkkWWWWWss...", 15: "..kRRRRkkWWWWst...", 16: "..kRRRRkWWWWst....", 17: "...kkkkWWWWsst....",
})
R_FACE["ouch"] = _face("calm", {
    4: "..WWWeWWWeeWWWWtHH", 5: "..eeeWWWWWWeeeWtHH", 7: "..eWWWWWWWWWeeWtHH", 8: "..WeeWWWWeeeWWeWsH", 9: "..eWWWWWWWWWeeWtWs",
    14: "...kkkWWWWWWWss...", 15: "..kRRRkWWWWWWst...", 16: "..kRRRkWWWWWst....", 17: "...kkkWWWWWsst....",
})
R_LEG = {
    "H": HAIR[0], "g": IV[0], "t": IV[1], "s": IV[2], "W": IV[3], "e": INK, "w": WHITE, "v": P["purple"][3],
    "k": P["night"][0], "R": RED[0], "c": P["foxfire"][2], "f": P["foxfire"][3],
}


@dataclass(frozen=True)
class Reap:
    ax: float = 50  # 몸 중심
    b: float = 0
    lean: float = 0
    head: Pt = (0, 0)
    mood: str = "calm"
    hat: tuple[float, float, float] = (0, 0, 0)
    flare: tuple[float, float] = (0, 0)  # 밑단이 왼쪽·오른쪽으로 벌어지는 폭
    act: str = "write"
    feet: tuple[float, float] = (0, 0)
    tail: tuple[float, float] = (0, 0)  # 뒷머리와 갓끈이 날리는 폭, 들리는 높이


def drape(a: Big, rows: Sequence[tuple[float, float, float]], ramp: Ramp, folds: float, ph: float, wave: float = 0) -> np.ndarray:
    """(왼쪽, 오른쪽, y)를 잇는 긴 옷자락. 주름은 허리에서 모이고 아래로 퍼진다"""
    s = spline(rows, 30)
    m = np.zeros((a.h, a.w), bool)
    idx = np.zeros((a.h, a.w), int)
    y0, y1 = rows[0][2], rows[-1][2]
    for y in range(int(y0), int(y1) + 5):
        dx = -math.sin(a.ang) * min(0, y - a.piv[1] - a.off[1])
        xl, xr = np.interp(y, s[:, 2], s[:, 0]) + dx, np.interp(y, s[:, 2], s[:, 1]) + dx
        t = (y - y0) / (y1 - y0)
        for x in range(math.ceil(xl), math.floor(xr) + 1):
            u = (x - xl) / max(1, xr - xl)
            if y > y1 + wave * math.sin(u * math.pi * folds) * 1.0:
                continue
            w = (u * folds + ph + 0.12 * math.sin(t * 4 + u * 3)) % 1.0
            v = 2 if w < 0.42 else 1
            if w > 0.8:
                v = 0
            if t < 0.12:
                v = 1
            if w < 0.16 and u < 0.62 and t > 0.1:
                v = 3
            if u > 0.7:
                v = max(0, v - 1)
            if x > xr - 2:
                v = 2
            m[y, x] = True
            idx[y, x] = v
    a._sep(m, INK, True)
    a._put(m, a._tidy(m, idx), ramp)
    return m


def shoe(a: Big, x: float, y: float) -> None:
    """코가 들린 검은 목화. 흰 밑창"""
    m = a.shape([(x + 7, y - 6), (x + 7, y + 1), (x - 6, y + 1), (x - 10, y - 1), (x - 11, y - 5), (x - 8, y - 4), (x - 3, y - 6)]) & (a.yy <= y + 1)
    a.puff(m, HAIR[:3], 4, sep=INK, full=True, bias=-0.1)
    a.line([(x - 10, y - 1), (x - 7, y + 1), (x + 7, y + 1)], IV[2])


def gat(a: Big, x: float, y: float, rot: float = 0) -> None:
    """넓은 갓. x, y는 양태 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    G = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]
    a.ell(x, y, 24, 4.6, G, sep=INK, full=True, bias=-0.16)
    # 양태 테두리에 걸린 빛과 말총 결
    a.line([(x - 23, y), (x - 18, y - 3), (x - 9, y - 4)], HAIR[3])
    a.line([(x - 9, y - 4), (x + 9, y - 4), (x + 18, y - 3), (x + 23, y)], HAIR[2])
    for i in (-19, -15, -11, 12, 16, 20):
        a.line([(x + i, y + 1), (x + i * 0.72, y - 1)], HAIR[2] if i < 0 else HAIR[1])
    a.line([(x - 18, y + 3), (x, y + 4), (x + 18, y + 3)], HAIR[1])
    m = a.shape([(x - 8, y), (x - 6.5, y - 16), (x + 6.5, y - 16), (x + 8, y), (x, y + 1)], False)
    a.puff(m, G, 5, sep=INK, full=True, bias=-0.06)
    a.line([(x - 4, y - 14), (x - 5, y - 5)], HAIR[3])
    a.line([(x - 5, y - 16), (x + 5, y - 16)], HAIR[2])
    # 보랏빛 갓 띠
    band = m & a.shape([(x - 12, y - 4), (x + 12, y - 4), (x + 12, y - 1), (x - 12, y - 1)], False)
    a._put(band, np.zeros(band.shape, int), [LIN[1]])
    a._put(band & (a.xx < a.at(x - 3, y)[0]), np.zeros(band.shape, int), [LIN[2]])
    a.ang, a.piv, a.off = keep


def beads(a: Big, pts: Sequence[Pt]) -> None:
    """갓끈. 호박 구슬과 옥구슬을 번갈아 꿴다"""
    seen: list[tuple[int, int]] = []
    for q in spline(pts, 40):
        p = a.ip(*q)
        if not seen or abs(p[0] - seen[-1][0]) + abs(p[1] - seen[-1][1]) >= 3:
            seen.append(p)
    for x, y in seen:
        a.cv.rect(x - 1, y - 1, 4, 4, INK)
    for i, (x, y) in enumerate(seen):
        r = BRASS if i % 2 == 0 else P["teal"]
        a.cv.rect(x, y, 2, 2, r[2])
        a.cv.px(x + 1, y + 1, r[1])


def back_hair(a: Big, x: float, y: float, t: Pt) -> None:
    """등 뒤로 풀어 내린 머리"""
    for dx, w, ln in ((0, 3.6, 27), (-3, 2.6, 22)):
        a.limb([(x + dx, y), (x + dx + 3 + t[0] * 0.4, y + ln * 0.5 - t[1] * 0.3), (x + dx + 2 + t[0], y + ln - t[1])], [w, w, 0.7], HAIR[:3], sep=INK, full=True, bias=-0.12)


def r_sleeve(a: Big, pts: Sequence[Pt], cuff: tuple[Pt, Pt], ramp: Ramp, folds: Sequence[Sequence[Pt]], smooth: bool = False) -> np.ndarray:
    """넓은 소매. cuff는 소매 입구의 위아래 끝"""
    m = a.puff(a.shape(pts, smooth), [*ramp, P["night"][3]], 9, sep=INK, full=True, bias=-0.13)
    for f in folds:
        a.fold(f, m, ramp, 1.2)
    (x0, y0), (x1, y1) = cuff
    a.limb([(x0, y0), (x1, y1)], [1.5, 1.5], IV[1:], sep=INK, full=True)
    return m


def r_hand(a: Big, x: float, y: float, fingers: Sequence[Pt] = ()) -> None:
    """마르고 긴 손. fingers는 손바닥에서 손끝까지의 방향과 길이"""
    for dx, dy in fingers:
        a.limb([(x + dx * 0.2, y + dy * 0.2), (x + dx * 0.6, y + dy * 0.6 - 0.4), (x + dx, y + dy)], [1.2, 0.9, 0.5], PALE[2:], sep=INK, full=True)
    a.ell(x, y, 2.8, 2.6, PALE[1:], sep=INK, full=True, bias=0.1)
    for dx, dy in fingers:
        a.line([(x + dx * 0.1, y + dy * 0.1), (x + dx * 0.5, y + dy * 0.5)], IV[3])


def brush(a: Big, x: float, y: float, deg: float, ln: float = 17, w: float = 1.9) -> None:
    """x, y는 붓을 쥔 곳. deg 쪽이 붓끝"""
    b, t = polar((x, y), deg + 180, ln * 0.55), polar((x, y), deg, ln * 0.45)
    a.limb([b, t], [1.1, 1.1], P["lacquer"][1:4], sep=INK, full=True)
    tip = w * 4
    a.limb([t, polar(t, deg, tip * 0.4), polar(t, deg, tip)], [w, w, 0.5], [IV[1], IV[2]], sep=INK, full=True)
    a.limb([polar(t, deg, tip * 0.45), polar(t, deg, tip)], [w * 0.85, 0.5], [INK])


def glyphs(a: Big, x: float, y: float, n: int, seed: int) -> None:
    """세로로 적힌 이름 한 줄. 한 글자가 2x3 안쪽"""
    for i in range(n):
        k = (seed * 7 + i * 5) % 4
        a.stamp(x, y + i * 3.6, [[(0, 0), (1, 0), (0, 1), (1, 2)], [(0, 0), (1, 1), (0, 2), (1, 2)], [(1, 0), (0, 1), (1, 1), (0, 2)], [(0, 0), (1, 0), (1, 1), (0, 2)]][k][:4], INK)


def reap(d: Reap) -> Big:
    a = Big(96, 112)
    x, b = d.ax, d.b
    up = (d.lean, (x, 84), (0, b))
    fl, fr = d.flare
    a.pose(*up)
    hx, hy = a.at(x - 11 + d.head[0], 23 + d.head[1])
    hx, hy = round(hx), round(hy)
    a.pose()

    shoe(a, x + 9 + d.feet[1], 107)
    shoe(a, x - 9 + d.feet[0], 107)
    a.pose(*up)
    # 먼 소매
    far_arm(a, d)
    # 도포 몸판
    body = drape(
        a,
        [(x - 7, x + 9, 41), (x - 13, x + 13, 47), (x - 12, x + 12, 60), (x - 14 - fl * 0.2, x + 15 + fr * 0.2, 78), (x - 18 - fl * 0.6, x + 20 + fr * 0.6, 95), (x - 20 - fl, x + 22 + fr, 103)],
        RB, 5, 0.15, 1.4,
    )
    # 앞섶: 흰 속옷이 드러나는 갈라진 자락
    a.tone(a.wedge([(x - 1, 62), (x - 3 - fl * 0.2, 82), (x - 5 - fl * 0.5, 104)], 1.2, 1.4) & body, RB, -3)
    slit = a.shape([(x - 6 - fl * 0.2, 82), (x - 4 - fl * 0.2, 82), (x - 5 - fl * 0.5, 104), (x - 12 - fl * 0.7, 104)], False) & body
    a.puff(slit, PALE[:3], 6)
    # 깃
    v = a.shape([(x - 7, 38), (x + 5, 38), (x - 3, 54)], False) & body
    a._put(v, np.zeros(v.shape, int), [IV[2]])
    a.limb([(x + 6, 41), (x + 1, 49), (x - 7, 60)], [1.9, 1.9, 1.8], RL, sep=INK, full=True, clip=body)
    a.line([(x + 4, 41), (x - 1, 49), (x - 7, 57)], IV[3], body)
    a.limb([(x - 8, 42), (x - 6, 48), (x - 3, 53)], [1.4, 1.5, 1.2], RL, sep=INK, full=True, clip=body)
    # 붉은 세조대와 술
    a.limb([(x - 13, 60), (x - 2, 62), (x + 13, 59)], [1.5, 1.7, 1.5], RED, sep=INK, full=True, clip=body)
    sw = fr * 0.35
    kx = x - 9
    for dx, ln in ((0, 25), (4, 20)):
        a.limb([(kx + dx - 1, 62), (kx + dx + sw * 0.4, 62 + ln * 0.6), (kx + dx + sw, 62 + ln)], [0.9, 0.9, 0.9], RED[1:3], sep=INK, full=True)
        a.limb([(kx + dx + sw, 62 + ln), (kx + dx + sw * 1.3, 69 + ln)], [1.5, 1.9], RED[:3], sep=INK, full=True)
    a.ell(kx + 1, 62, 2.8, 2.3, RED, sep=INK, full=True)
    # 목과 머리
    a.pose()
    a.poly([(hx + 6, hy + 15), (hx + 14, hy + 12), (hx + 15, hy + 20), (hx + 11, hy + 23), (hx + 8, hy + 21)], IV[1])
    back_hair(a, hx + 17, hy + 9, d.tail)
    a.ell(hx + 14, hy + 6, 4.6, 9, HAIR[:2])
    a.grid(hx, hy, R_FACE[d.mood], R_LEG)
    if d.hat[2]:
        # 갓이 비뚤어져 상투가 드러난다
        a.ell(hx + 9, hy + 1, 8.6, 4, HAIR[:3], sep=INK, full=True)
    gx, gy, rot = d.hat
    tx, ty = d.tail
    beads(a, [(hx + 13, hy + 12), (hx + 13 + tx * 0.3, hy + 21 - ty * 0.2), (hx + 11 + tx * 0.7, hy + 30 - ty * 0.5)])
    gat(a, hx + 9 + gx, hy - 3 + gy, rot)
    a.pose(*up)
    near_arm(a, d)
    a.pose()
    return a


def rope(a: Big, pts: Sequence[Pt], w: float = 1.5) -> None:
    m = a.limb(pts, [w] * len(pts), RED[1:], sep=INK, full=True)
    s = spline([a.at(*p) for p in pts], 40)
    acc = 0.0
    for p, q in zip(s, s[1:]):
        acc += math.hypot(*(q - p))
        if acc >= 3:
            acc = 0
            t = np.zeros_like(m)
            cx, cy = math.floor(q[0] + 0.5), math.floor(q[1] + 0.5)
            for i in (-1, 0, 1):
                if 0 <= cy - i < a.h and 0 <= cx + i < a.w:
                    t[cy - i, cx + i] = True
            a._put(t & m, np.zeros(m.shape, int), [RED[0]])


def ring(cx: float, cy: float, rx: float, ry: float, t0: float = 0, t1: float = 360) -> list[Pt]:
    return [(cx + math.cos(math.radians(t)) * rx, cy - math.sin(math.radians(t)) * ry) for t in np.linspace(t0, t1, 13)]


def far_arm(a: Big, d: Reap) -> None:
    x = d.ax
    R = RB
    if d.act == "write":
        r_sleeve(a, [(x - 6, 44), (x - 13, 49), (x - 22, 62), (x - 25, 66), (x - 22, 84), (x - 14, 85), (x - 7, 70)], ((x - 25, 67), (x - 22, 84)), R, [[(x - 15, 83), (x - 14, 66)]])
    elif d.act == "call":
        r_sleeve(a, [(x - 6, 44), (x - 13, 48), (x - 20, 57), (x - 25, 62), (x - 22, 85), (x - 14, 88), (x - 7, 70)], ((x - 25, 63), (x - 22, 85)), R, [[(x - 17, 85), (x - 15, 66)]])
    elif d.act == "rope":
        r_sleeve(a, [(x - 4, 42), (x - 14, 36), (x - 24, 33), (x - 24, 45), (x - 18, 62), (x - 10, 66), (x - 5, 58)], ((x - 25, 34), (x - 24, 46)), R, [[(x - 17, 60), (x - 18, 44)], [(x - 11, 64), (x - 11, 48)]])
    elif d.act == "spread":
        m = r_sleeve(a, [(x - 4, 43), (x - 14, 41), (x - 26, 34), (x - 36, 29), (x - 40, 44), (x - 38, 62), (x - 31, 77), (x - 26, 73), (x - 21, 80), (x - 15, 72), (x - 8, 74)], ((x - 36, 30), (x - 37, 34)), R,
                     [[(x - 31, 75), (x - 30, 56), (x - 25, 42)], [(x - 21, 78), (x - 19, 60), (x - 16, 48)], [(x - 12, 72), (x - 11, 58)]])
        q = a.shape([(x - 36, 32), (x - 32, 42), (x - 32, 58), (x - 33, 74), (x - 40, 60), (x - 42, 44)]) & m
        a.puff(q, LIN, 5, sep=INK, full=True)
        a.limb([(x - 35, 32), (x - 31, 43), (x - 30, 58), (x - 32, 75)], [1.2] * 4, IV[1:], sep=INK, full=True, clip=m)
        r_hand(a, x - 38, 27, [(-5.4, -3), (-3.4, -7), (0.6, -8), (4, -5.4)])
    elif d.act == "reel":
        r_sleeve(a, [(x - 5, 43), (x - 13, 42), (x - 25, 36), (x - 29, 57), (x - 22, 66), (x - 14, 63), (x - 7, 64)], ((x - 25, 36), (x - 29, 56)), R, [[(x - 21, 64), (x - 18, 48)]])
        r_hand(a, x - 30, 38, [(-7, -2), (-5, -6), (-1, -7.4), (-6, 2)])


def near_arm(a: Big, d: Reap) -> None:
    x = d.ax
    if d.act == "write":
        # 펼친 명부를 받쳐 들고 이름을 적는다
        ox, oy = x - 40, 58
        a.poly([(ox - 1, oy + 2), (ox + 11, oy - 1), (ox + 23, oy + 2), (ox + 23, oy + 15), (ox + 11, oy + 13), (ox - 1, oy + 15)], P["lacquer"][2], sep=INK, full=True)
        a.poly([(ox, oy + 1), (ox + 10, oy - 2), (ox + 10, oy + 10), (ox, oy + 13)], PP[3])
        a.poly([(ox + 12, oy - 2), (ox + 22, oy + 1), (ox + 22, oy + 13), (ox + 12, oy + 10)], PP[2])
        a.line([(ox + 11, oy - 1), (ox + 11, oy + 11)], PP[0])
        for c in range(3):
            glyphs(a, ox + 2 + c * 3, oy + 2 - c, 3, c)
        glyphs(a, ox + 19, oy + 2, 3, 5)
        a.ell(ox + 13, oy + 16, 4, 3.4, PALE[1:], sep=INK, full=True, bias=0.1)
        a.limb([(ox + 12, oy + 15), (ox + 10, oy + 10)], [1.6, 1.1], PALE[2:], sep=INK, full=True, bias=0.2)
        r_sleeve(a, [(x + 7, 43), (x + 13, 46), (x + 18, 58), (x + 17, 74), (x + 11, 84), (x, 83), (x - 5, 74), (x - 6, 58), (x + 1, 57), (x + 5, 53)],
                 ((x - 6, 56), (x - 2, 82)), RB, [[(x + 9, 83), (x + 10, 68), (x + 11, 56)], [(x + 3, 82), (x + 4, 70)]])
        brush(a, x - 14, 54, 214, 20, 1.2)
        r_hand(a, x - 12, 54, [(-5, -0.4), (-4.4, 2.8)])
    elif d.act == "call":
        # 병풍처럼 접힌 명부가 땅까지 펼쳐진다
        ox = x - 44
        for i in range(5):
            y = 60 + i * 8.6
            s0, s1 = (0, -4) if i % 2 == 0 else (-4, 0)
            a.poly([(ox + s0, y), (ox + s0 + 16, y), (ox + s1 + 16, y + 8.6), (ox + s1, y + 8.6)], PP[3] if i % 2 == 0 else PP[2], sep=INK if i == 0 else PP[0], full=i == 0)
            for c in range(4):
                glyphs(a, ox + (s0 + s1) / 2 + 2 + c * 3.4, y + 1.5, 2, c + i * 3)
        # 붉은 도장
        a.stamp(ox + 9, 97, [(i, j) for i in range(4) for j in range(4)], RED[2])
        a.stamp(ox + 9, 97, [(1, 1), (2, 2)], PP[3])
        a.limb([(ox - 1, 59), (ox + 17, 59)], [1.6, 1.6], P["lacquer"][1:4], sep=INK, full=True)
        r_hand(a, ox + 17, 60, [(-5, -2), (-5, 1)])
        r_sleeve(a, [(x + 7, 43), (x + 13, 47), (x + 16, 58), (x + 9, 72), (x - 4, 80), (x - 13, 77), (x - 17, 52), (x - 6, 53), (x + 1, 49)],
                 ((x - 17, 53), (x - 13, 77)), RB, [[(x - 4, 79), (x - 2, 64), (x + 3, 54)], [(x + 6, 74), (x + 7, 62)]])
        brush(a, x - 24, 53, 168, 20)
        r_hand(a, x - 21, 54, [(-5, -1.6), (-4.6, 1.6)])
    elif d.act == "rope":
        hx, hy = a.at(x - 29, 37)
        nx, ny = a.at(x - 1, 70)
        keep = a.ang, a.piv, a.off
        a.pose()
        rope(a, [(hx, hy), (hx + 6, hy + 14), (hx + 16, hy + 22), (nx, ny)])
        rope(a, ring(11, 38, 9, 6.6, -30, 330))
        rope(a, [(hx, hy), (hx - 4, hy - 1), (19, 41)])
        a.ell(19, 41, 2.8, 2.6, RED[1:], sep=INK, full=True)
        for k in (0, 4):
            rope(a, ring(nx - 3 + k, ny + 9, 5, 9))
        a.ang, a.piv, a.off = keep
        r_hand(a, x - 29, 37, [(-5, -4.4), (-6, -1.6), (-5.4, 1.4)])
        r_sleeve(a, [(x + 7, 43), (x + 14, 47), (x + 22, 60), (x + 23, 78), (x + 15, 88), (x + 7, 84), (x + 2, 66), (x + 8, 60)],
                 ((x + 2, 66), (x + 7, 84)), RB, [[(x + 15, 86), (x + 15, 70), (x + 13, 58)]])
        r_hand(a, x - 2, 70, [(-3, 4), (0.6, 5)])
    elif d.act == "spread":
        m = r_sleeve(a, [(x + 5, 43), (x + 16, 41), (x + 28, 34), (x + 37, 29), (x + 42, 44), (x + 40, 62), (x + 34, 79), (x + 28, 74), (x + 22, 82), (x + 16, 74), (x + 9, 76), (x + 7, 58)], ((x + 37, 30), (x + 38, 34)), RB,
                     [[(x + 33, 77), (x + 31, 56), (x + 27, 42)], [(x + 22, 80), (x + 20, 60), (x + 17, 48)], [(x + 13, 74), (x + 12, 58)]])
        q = a.shape([(x + 37, 32), (x + 34, 42), (x + 34, 58), (x + 35, 76), (x + 41, 62), (x + 43, 44)]) & m
        a.puff(q, LIN, 5, sep=INK, full=True)
        a.limb([(x + 36, 32), (x + 33, 43), (x + 32, 58), (x + 34, 77)], [1.2] * 4, IV[1:], sep=INK, full=True, clip=m)
        r_hand(a, x + 39, 27, [(5.4, -3), (3.4, -7), (-0.6, -8), (-4, -5.4)])
    elif d.act == "reel":
        r_sleeve(a, [(x + 7, 43), (x + 13, 46), (x + 18, 58), (x + 17, 74), (x + 11, 84), (x, 83), (x - 5, 72), (x - 6, 54), (x + 1, 55), (x + 5, 53)],
                 ((x - 6, 55), (x - 2, 80)), RB, [[(x + 9, 83), (x + 10, 68), (x + 11, 56)], [(x + 3, 82), (x + 4, 70)]])
        r_hand(a, x - 10, 56, [(-4, -4.4), (-5.4, -1.4), (-1, -5)])


REAPER_FRAMES = [
    Reap(),
    Reap(b=1, tail=(0, -1)),
    Reap(ax=52, mood="call", act="call", head=(-1, 1)),
    Reap(ax=65, lean=-12, head=(2, -1), mood="stern", act="rope", flare=(6, 5), feet=(-14, 8), tail=(9, 12)),
    Reap(ax=48, mood="glow", act="spread", flare=(7, 7), tail=(3, 6)),
    Reap(ax=54, lean=9, mood="ouch", act="reel", head=(0, 2), hat=(4, -2, 15), flare=(5, 0), feet=(-3, 2), tail=(-5, 5)),
]


def reaper_frame(d: Reap) -> Big:
    a = reap(d)
    if d.act == "reel":
        # 놓친 명부와 붓
        a.poly([(9, 80), (22, 76), (26, 88), (13, 93)], P["lacquer"][1], sep=INK, full=True)
        a.poly([(9, 78), (21, 74), (25, 86), (13, 90)], PP[3], sep=INK, full=True)
        for i in range(4):
            a.line([(12 + i * 3, 80 - i), (14.5 + i * 3, 87 - i)], INK)
        brush(a, 18, 62, 215)
    a.outline()
    if d.act == "spread":
        for x, y, h in ((25, 17, 12), (76, 20, 13), (66, 8, 7)):
            fire_ball(a, x, y, h)
    return a


DOK_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "lean", "back", "fall")
REAP_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt")


def check(name: str, frames: Sequence[Big]) -> None:
    """프레임마다 반투명, 잘림, 발바닥 높이를 본다"""
    ink = rgba(INK)
    for i, a in enumerate(frames):
        px = np.array(a.cv.im)
        assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name} {i}: 반투명 픽셀"
        rim = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
        cut = (rim[:, 3] > 0) & (rim != ink).any(-1)
        assert not cut.any(), f"{name} {i}: 가장자리 잘림 {int(cut.sum())}px"
        low = int(np.nonzero(px[:, :, 3])[0].max())
        assert low == GROUND, f"{name} {i}: 발바닥 y={low}, 기대 {GROUND}"


def build(name: str, frames: Sequence[Big], cols: Sequence[str], fw: int, fh: int, ox: int) -> None:
    assert len(frames) == len(cols), f"{name}: 프레임 수 {len(frames)}, 이름 수 {len(cols)}"
    check(name, frames)
    im = sheet([[a.cv for a in frames]], fw, fh)
    assert im.size == (fw * len(cols), fh), f"{name} 크기 {im.size}"
    assert not off_palette(im), f"{name} 팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(frames[0].cv.im)[:, :, 3])[0].min())
    save(im, f"{name}.png", {
        "fw": fw, "fh": fh, "ox": ox, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)}],
    })


def main() -> None:
    build("boss_dokkaebi", [dok_frame(d) for d in DOK_FRAMES], DOK_COLS, 128, 112, 66)
    build("boss_reaper", [reaper_frame(d) for d in REAPER_FRAMES], REAP_COLS, 96, 112, 50)


if __name__ == "__main__":
    main()
