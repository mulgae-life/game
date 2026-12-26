"""몹을 그리는 스크립트가 함께 쓰는 붓. 이 파일은 그림을 만들지 않는다."""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

WHITE = "#ffffff"
Pt = tuple[float, float]
Ramp = Sequence[str]

# 왼쪽 위 앞에서 오는 빛
_L = np.array([-0.52, -0.70, 0.49])
_L = _L / np.linalg.norm(_L)

DIRT, PAPER, BLUE, FF = PAL["dirt"], PAL["paper"], PAL["blue"], PAL["foxfire"]


def spline(pts: Sequence[Sequence[float]], n: int = 40) -> np.ndarray:
    """캣멀롬 곡선. 좌표와 반지름을 함께 보간한다"""
    a = np.array(pts, float)
    if len(a) == 2:
        t = np.linspace(0, 1, n * 2)[:, None]
        return a[0] * (1 - t) + a[1] * t
    q = np.vstack([2 * a[0] - a[1], a, 2 * a[-1] - a[-2]])
    out = []
    for i in range(1, len(q) - 2):
        p0, p1, p2, p3 = q[i - 1 : i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(
                0.5
                * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t**2 + (3 * p1 - p0 - 3 * p2 + p3) * t**3)
            )
    out.append(a[-1])
    return np.array(out)


class Art:
    """덩어리 단위로 그리는 캔버스. 부위마다 빛 방향에 맞춘 단계 명암을 넣는다"""

    def __init__(self, w: int, h: int):
        self.cv = Cv(w, h)
        self.w, self.h = w, h
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(float)
        self.ang, self.piv, self.off = 0.0, (0.0, 0.0), (0.0, 0.0)

    # ---- 자세 변환
    def pose(self, ang: float = 0, piv: Pt = (24, 40), off: Pt = (0, 0)) -> "Art":
        self.ang, self.piv, self.off = math.radians(ang), piv, off
        return self

    def at(self, x: float, y: float) -> Pt:
        c, s = math.cos(self.ang), math.sin(self.ang)
        dx, dy = x - self.piv[0], y - self.piv[1]
        return (self.piv[0] + c * dx - s * dy + self.off[0], self.piv[1] + s * dx + c * dy + self.off[1])

    def ip(self, x: float, y: float) -> tuple[int, int]:
        a, b = self.at(x, y)
        return (math.floor(a + 0.5), math.floor(b + 0.5))

    # ---- 내부
    def _alpha(self) -> np.ndarray:
        return np.array(self.cv.im)[:, :, 3] > 0

    def _put(self, mask: np.ndarray, idx: np.ndarray, ramp: Ramp) -> None:
        a = np.array(self.cv.im)
        for i, c in enumerate(ramp):
            a[mask & (idx == i)] = rgba(c)
        self.cv.im = Image.fromarray(a, "RGBA")
        self.cv.d = ImageDraw.Draw(self.cv.im)

    @staticmethod
    def _tidy(mask: np.ndarray, idx: np.ndarray) -> np.ndarray:
        """홀로 떨어진 명암 픽셀을 이웃 색으로 맞춘다"""
        h, w = mask.shape
        out = idx.copy()
        for y, x in zip(*np.nonzero(mask)):
            nb = [
                idx[y + j, x + i]
                for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if 0 <= x + i < w and 0 <= y + j < h and mask[y + j, x + i]
            ]
            if nb and idx[y, x] not in nb:
                out[y, x] = max(set(nb), key=nb.count)
        return out

    def _sep(self, mask: np.ndarray, color: str | None, full: bool = False) -> None:
        """먼저 그린 부위와 만나는 오른쪽·아래 경계에 그늘선을 넣는다"""
        if color is None:
            return
        a = self._alpha() & ~mask
        m = np.zeros_like(mask)
        m[1:, :] |= mask[:-1, :]
        m[:, 1:] |= mask[:, :-1]
        if full:
            m[:-1, :] |= mask[1:, :]
            m[:, :-1] |= mask[:, 1:]
        m &= a
        # 이어지지 않는 한 점짜리 선은 얼룩으로 보이므로 뺀다
        pad = np.pad(m, 1).astype(int)
        near = sum(np.roll(pad, (j, i), (0, 1)) for j in (-1, 0, 1) for i in (-1, 0, 1) if i or j)[1:-1, 1:-1]
        self._put(m & (near > 0), np.zeros(mask.shape, int), [color])

    @staticmethod
    def _tone(lum: np.ndarray, n: int, bias: float) -> np.ndarray:
        cuts = {1: [], 2: [0.25], 3: [0.05, 0.62], 4: [-0.12, 0.38, 0.84], 5: [-0.3, 0.12, 0.52, 0.88]}[n]
        return sum(((lum + bias > c).astype(int) for c in cuts), np.zeros(lum.shape, int))

    # ---- 부위
    def limb(
        self,
        pts: Sequence[Pt],
        radii: Sequence[float],
        ramp: Ramp,
        sep: str | None = None,
        bias: float = 0,
        clip: np.ndarray | None = None,
        tip: tuple[Ramp, float] | None = None,
        full: bool = False,
        bands: tuple[Ramp, float, float] | None = None,
        fur: tuple[float, float] | None = None,
    ) -> np.ndarray:
        """굵기가 변하는 곡선 덩어리. tip=(색, 시작비율)이면 끝부분 색이 바뀐다.
        fur=(깊이, 개수)면 가장자리가 털처럼 들쭉날쭉해진다"""
        q = [(*self.at(*p), r) for p, r in zip(pts, radii, strict=True)]
        s = spline(q)
        r = np.maximum(s[:, 2], 0.55)
        dx = self.xx[..., None] - s[:, 0]
        dy = self.yy[..., None] - s[:, 1]
        k = np.hypot(dx, dy) / r
        j = k.argmin(-1)
        kk = np.take_along_axis(k, j[..., None], -1)[..., 0]
        nx = np.take_along_axis(dx, j[..., None], -1)[..., 0] / r[j]
        ny = np.take_along_axis(dy, j[..., None], -1)[..., 0] / r[j]
        mask = kk <= (1.0 if fur is None else 1.0 + fur[0] * (1 - 2 * ((j / (len(s) - 1) * fur[1]) % 1.0)))
        if clip is not None:
            mask &= clip
        lum = nx * _L[0] + ny * _L[1] + np.sqrt(np.clip(1 - kk**2, 0, 1)) * _L[2]
        self._sep(mask, sep, full)
        idx = self._tidy(mask, self._tone(lum, len(ramp), bias))
        self._put(mask, idx, ramp)
        t = j / (len(s) - 1)
        if tip:
            zig = 0.05 * ((np.floor((nx * 0.9 + ny * 0.6 + 2) * 2.2) % 2) * 2 - 1)
            self._put(mask & (t > tip[1] + zig), np.minimum(idx, len(tip[0]) - 1), tip[0])
        if bands:
            # 등 쪽에만 도는 무늬
            on = ((t * bands[1]) % 1.0 < bands[2]) & (ny * 1.0 + nx * 0.2 < 0.35)
            self._put(mask & on, idx, bands[0])
        return mask

    def ell(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        ramp: Ramp,
        rot: float = 0,
        sep: str | None = None,
        bias: float = 0,
        clip: np.ndarray | None = None,
        full: bool = False,
    ) -> np.ndarray:
        x0, y0 = self.at(cx, cy)
        a = math.radians(rot) + self.ang
        dx, dy = self.xx - x0, self.yy - y0
        u = (dx * math.cos(a) + dy * math.sin(a)) / rx
        v = (-dx * math.sin(a) + dy * math.cos(a)) / ry
        k = np.hypot(u, v)
        mask = k <= 1.0
        if clip is not None:
            mask &= clip
        nx = u * math.cos(a) - v * math.sin(a)
        ny = u * math.sin(a) + v * math.cos(a)
        lum = nx * _L[0] + ny * _L[1] + np.sqrt(np.clip(1 - k**2, 0, 1)) * _L[2]
        self._sep(mask, sep, full)
        self._put(mask, self._tidy(mask, self._tone(lum, len(ramp), bias)), ramp)
        return mask

    def poly_mask(self, pts: Sequence[Pt]) -> np.ndarray:
        im = Image.new("1", (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon([self.ip(*p) for p in pts], fill=1)
        return np.array(im)

    def poly(self, pts: Sequence[Pt], c: str, sep: str | None = None, full: bool = False) -> np.ndarray:
        m = self.poly_mask(pts)
        self._sep(m, sep, full)
        self._put(m, np.zeros(m.shape, int), [c])
        return m

    def line(self, pts: Sequence[Pt], c: str, clip: np.ndarray | None = None) -> None:
        im = Image.new("1", (self.w, self.h), 0)
        ImageDraw.Draw(im).line([self.ip(*p) for p in pts], fill=1)
        m = np.array(im)
        if clip is not None:
            m &= clip
        self._put(m, np.zeros(m.shape, int), [c])

    def px(self, pts: Sequence[Pt], c: str) -> None:
        for p in pts:
            self.cv.px(*self.ip(*p), c)

    def stamp(self, x: float, y: float, pts: Sequence[tuple[int, int]], c: str) -> None:
        """자세가 기울어도 눈과 이빨 모양은 흐트러지지 않게 기준점만 옮겨 찍는다"""
        bx, by = self.ip(x, y)
        self.cv.dots([(bx + i, by + j) for i, j in pts], c)

    def grid(self, x: float, y: float, rows: Sequence[str], legend: dict[str, str]) -> None:
        self.cv.grid(*self.ip(x, y), rows, legend)

    def outline(self) -> "Art":
        self.cv.outline(INK)
        return self

    def under(self, other: "Art") -> None:
        """other를 뒤에 깐다"""
        base = other.cv.copy()
        base.paste(self.cv, 0, 0)
        self.cv = base


# ---------------------------------------------------------------- 얼굴과 무늬
def paint(a: Art, mask: np.ndarray, c: str) -> None:
    a._put(mask, np.zeros(mask.shape, int), [c])


def along(a: Art, pts: Sequence[Pt], radii: Sequence[float]) -> tuple[np.ndarray, np.ndarray]:
    """limb과 같은 모양의 영역과, 길이 방향 위치(0~1)"""
    s = spline([(*a.at(*p), r) for p, r in zip(pts, radii, strict=True)])
    d = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]) / np.maximum(s[:, 2], 0.55)
    return d.min(-1) <= 1, d.argmin(-1) / (len(s) - 1)


def face(a: Art, x: float, y: float, rows: Sequence[str], legend: dict[str, str], shear: float = 0, rim: int = 0) -> None:
    """글자 지도 얼굴을 (x, y)가 가운데가 되게 찍는다.
    shear는 몸이 기운 만큼 줄마다 밀기,
    rim은 뒤에 그린 부위와 섞이지 않게 테를 두를 위쪽 줄 수"""
    cx, cy = a.ip(x, y)
    h = len(rows)
    left, top = cx - max(map(len, rows)) // 2, cy - h // 2
    if rim:
        layer = Cv(a.w, a.h).grid(left, top, rows, legend)
        r = np.array(layer.copy().outline().im)[:, :, 3] > 0
        r &= (np.array(layer.im)[:, :, 3] == 0) & a._alpha() & (a.yy < top + rim)
        paint(a, r, INK)
    for j, row in enumerate(rows):
        a.cv.grid(left + math.floor((h / 2 - j) * shear + 0.5), top + j, [row], legend)


# ---------------------------------------------------------------- 옷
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
        paint(a, m & (down | right) & (a.yy < low), dim)
    paint(a, m & (up | left) & ~right & (a.yy < low), lit)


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
    paint(a, mouth, inner)
    return m


# ---------------------------------------------------------------- 불꽃과 새끼줄
def _flat(a: Art, x: float, y: float, h: float, w: float, lean: float, c: str) -> None:
    pts = [(*a.at(x, y), w), (*a.at(x + lean * 0.15, y - h * 0.4), w * 0.75), (*a.at(x + lean, y - h), 0.3)]
    s = spline(pts)
    d = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]) / np.maximum(s[:, 2], 0.5)
    m = d.min(-1) <= 1
    a._put(m, np.zeros(m.shape, int), [c])


def fire_ball(a: Art, x: float, y: float, h: float) -> None:
    """푸른 여우불"""
    for c, k in ((FF[0], 1.0), (FF[1], 0.82), (FF[2], 0.58), (FF[3], 0.34)):
        _flat(a, x, y - (1 - k) * 0.5, h * k, h * 0.33 * k, 2 * k, c)


BLAZE = [BLUE[2], FF[1], FF[2], FF[3], WHITE]


def blaze(a: Art, strokes: Sequence[tuple[Sequence[Pt], Sequence[float]]], core: Pt, cuts: Sequence[float] = (1.2, 2.8, 4.8, 8.0)) -> np.ndarray:
    """불길 여러 갈래를 합친 뒤 가장자리에서 안으로 갈수록 밝힌다. core에 가까울수록 더 밝다"""
    m = np.zeros((a.h, a.w), bool)
    for pts, rr in strokes:
        m |= along(a, pts, rr)[0]
    # 도형 반올림으로 혼자 튀어나온 점을 없앤다
    q = np.pad(m, 1).astype(int)
    m &= (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) > 1
    oy, ox = np.nonzero(~np.pad(m, 1))
    d = np.hypot(a.xx[..., None] + 1 - ox, a.yy[..., None] + 1 - oy).min(-1)
    d = d - np.hypot((a.xx - core[0]) * 0.8, a.yy - core[1]) * 0.12 + 0.7
    a._put(m, a._tidy(m, sum((d > c).astype(int) for c in cuts)), BLAZE)
    return m


ROPE = [PAPER[0], PAPER[2], PAPER[3]]


def bristles(a: Art, base: tuple[Pt, Pt], tips: Sequence[Pt], bend: float = 0) -> None:
    """싸리 가지 다발. base는 묶인 자리의 양 끝"""
    (x0, y0), (x1, y1) = base
    n = len(tips)
    a.poly([base[0], *[((x0 + x1) / 2 + (t[0] - (x0 + x1) / 2) * 0.72, y0 + (t[1] - y0) * 0.72) for t in tips], base[1]], DIRT[1])
    order = [i for i in range(n) if i % 2] + [i for i in range(n) if i % 2 == 0]
    for i in order:
        u = i / (n - 1)
        bx, by = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        t = tips[i]
        mid = ((bx + t[0]) / 2 + bend * (t[1] - by) * 0.1, (by + t[1]) / 2 + bend)
        c = [DIRT[0], DIRT[1], DIRT[2]] if i % 2 else ([DIRT[2], DIRT[3], DIRT[4]] if u < 0.6 else [DIRT[1], DIRT[2], DIRT[3]])
        a.limb([(bx, by), mid, t], [1.3, 1.25, 0.5], c)


def rope(a: Art, p: Pt, q: Pt) -> None:
    m = a.limb([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.8), q], [1.6, 1.7, 1.6], ROPE, sep=DIRT[0], full=True)
    paint(a, m & ((a.xx + a.yy) % 3 == 0), DIRT[2])


# ---------------------------------------------------------------- 마무리와 검사
def done(a: Art) -> Art:
    """부위 사이에 난 한 점짜리 구멍을 메우고 외곽선을 두른다"""
    solid = np.pad(a._alpha(), 1)
    hole = ~solid[1:-1, 1:-1] & solid[:-2, 1:-1] & solid[2:, 1:-1] & solid[1:-1, :-2] & solid[1:-1, 2:]
    for y, x in np.argwhere(hole):
        a.cv.im.putpixel((int(x), int(y)), a.cv.im.getpixel((int(x) + 1, int(y))))
    return a.outline()


def check(name: str, im: Image.Image, fh: int = 48, air: tuple[int, int] | dict[int, tuple[int, int]] = (0, 0), ground: int | None = None) -> None:
    """크기, 공용 색, 반투명, 가장자리 잘림, 발바닥 높이.
    air는 땅과 발 사이의 간격이고, 칸마다 다르면 칸 번호로 적는다.
    ground는 발바닥 외곽선이 놓이는 줄이다. 적지 않으면 칸 아래에서 셋째 줄이다"""
    assert im.width == 240 and im.height % fh == 0, f"{name} 크기 {im.size}"
    assert not off_palette(im), f"{name} 공용 색 밖 {off_palette(im)}"
    px = np.array(im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name} 반투명 픽셀"
    ink = np.array(rgba(INK))
    base = fh - 3 if ground is None else ground
    for r in range(im.height // fh):
        for c in range(5):
            cell = px[r * fh : (r + 1) * fh, c * 48 : (c + 1) * 48]
            solid = cell[:, :, 3] > 0
            fill = solid & (cell != ink).any(-1)
            fill[1:-1, 1:-1] = False
            at = f"{name} {r}줄 {c}번"
            assert not fill.any(), f"{at} 가장자리 잘림 {np.argwhere(fill)[:4].tolist()}"
            low = int(np.nonzero(solid.any(1))[0].max())
            lo, hi = air.get(c, (0, 0)) if isinstance(air, dict) else air
            assert lo <= base - low <= hi, f"{at} 발바닥 {low}, 땅 {base}"


def bind(file: str, mobs: dict[str, Callable[[int], Art]], air: dict[str, tuple[int, int]] | None = None) -> None:
    """여러 종을 한 줄에 한 종씩 묶어 검사하고 저장한다. 줄마다 누구인지는 이름표에 적는다"""
    rows = {name: [draw(f).cv for f in range(5)] for name, draw in mobs.items()}
    for name, row in rows.items():
        check(name, sheet([row], 48, 48), air=(air or {}).get(name, (0, 0)))
    save(sheet(list(rows.values()), 48, 48), f"{file}.png", {"fw": 48, "fh": 48, "rows": list(mobs)})
