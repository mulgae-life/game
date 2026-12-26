"""두 발로 서는 주인이 함께 쓰는 붓과 뼈대. boss_bear.py와 boss_crow.py가 쓴다.

모두 왼쪽을 본다. 발바닥 외곽선은 y=109.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw

from mob_kit import _L, Art, Pt, Ramp, done, spline
from pix import INK, PAL, off_palette, rgba, save, sheet

P = PAL
IV, HAIR, RED, BRASS = P["ivory"], P["hair"], P["red"], P["brass"]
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


def plug(a: Big, most: int) -> None:
    """부위 사이에 갇힌 작은 틈을 둘레에서 가장 흔한 색으로 메운다"""
    open_ = ~a._alpha()
    seen = np.zeros_like(open_)
    for y0, x0 in np.argwhere(open_):
        if seen[y0, x0]:
            continue
        seen[y0, x0] = True
        blob = [(int(y0), int(x0))]
        edge: list[tuple[int, ...]] = []
        for y, x in blob:
            for j, i in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if not (0 <= j < a.h and 0 <= i < a.w):
                    continue
                if not open_[j, i]:
                    edge.append(a.cv.im.getpixel((i, j)))
                elif not seen[j, i]:
                    seen[j, i] = True
                    blob.append((j, i))
        if len(blob) <= most:
            a.cv.dots([(x, y) for y, x in blob], max(sorted(set(edge)), key=edge.count))


def finish(a: Big, foot: int) -> Big:
    """바닥선 아래와 칸 가장자리 한 줄을 비우고 외곽선을 두른다. 가장자리를 비워야 외곽선이 끊기지 않는다"""
    px = np.array(a.cv.im)
    px[foot:] = px[0] = px[:, 0] = px[:, -1] = 0
    b = Big(a.w, a.h)
    b.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
    done(b)
    return b


# ================================================================ 다리와 소품
@dataclass(frozen=True)
class Leg:
    hip: Pt
    knee: Pt
    ankle: Pt
    toe: float = 0  # 발끝이 들린 각도
    r: float = 10.5


def polar(p: Pt, deg: float, r: float) -> Pt:
    t = math.radians(deg)
    return (p[0] + math.cos(t) * r, p[1] - math.sin(t) * r)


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


def coin(a: Big, x: int, y: int, w: int) -> None:
    """네모난 구멍이 난 엽전. w는 뒤집히는 폭"""
    a.ell(x, y, w, 3.4, BRASS[1:], sep=None)
    if w > 2:
        a.px([(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)], INK)


# ================================================================ 도포와 갓
LIN = P["purple"][:3]  # 도포 안감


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


def r_sleeve(a: Big, pts: Sequence[Pt], cuff: tuple[Pt, Pt], ramp: Ramp, folds: Sequence[Sequence[Pt]], smooth: bool = False) -> np.ndarray:
    """넓은 소매. cuff는 소매 입구의 위아래 끝"""
    m = a.puff(a.shape(pts, smooth), [*ramp, P["night"][3]], 9, sep=INK, full=True, bias=-0.13)
    for f in folds:
        a.fold(f, m, ramp, 1.2)
    (x0, y0), (x1, y1) = cuff
    a.limb([(x0, y0), (x1, y1)], [1.5, 1.5], IV[1:], sep=INK, full=True)
    return m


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
