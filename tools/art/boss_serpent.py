"""이무기, 여의주, 용.

실행: python3 tools/art/boss_serpent.py
결과: public/assets/boss_imugi.png(160x128, 7칸), boss_orb.png(48x48, 6칸), boss_dragon.png(160x128, 2칸)과 같은 이름의 json
이무기와 용은 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import NamedTuple, Sequence

import numpy as np
from PIL import Image

from mob_kit import _L, Art, Pt, Ramp, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
WHITE = "#ffffff"
NIGHT, BLUE, TEAL, WATER, IV, BRASS, RED, FIRE = (
    P[k] for k in ("night", "blue", "teal", "water", "ivory", "brass", "red", "fire")
)
V3 = tuple[float, float, float]

FW, FH = 160, 128
FLOOR = 122  # 바닥 외곽선이 놓이는 줄
ORB_FLOOR = 39


class Skin(NamedTuple):
    """이무기와 용의 색 차이"""

    hide: Ramp
    belly: Ramp
    fin: Ramp
    brow: Ramp


IMUGI_SKIN = Skin(
    [NIGHT[0], NIGHT[1], BLUE[1], BLUE[2], BLUE[3]],
    [WATER[1], WATER[2], WATER[3], WATER[4]],
    [TEAL[0], TEAL[1], TEAL[2], TEAL[3]],
    [NIGHT[1], BLUE[2], BLUE[3], BLUE[4]],
)
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
DRAGON_SKIN = Skin(
    [BLUE[0], BLUE[1], BLUE[2], BLUE[3], BLUE[4]],
    [P["paper"][0], P["paper"][1], P["paper"][2], P["paper"][3]],
    GOLD,
    [BRASS[0], BRASS[1], BRASS[2], BRASS[3]],
)


def shave(m: np.ndarray) -> np.ndarray:
    """둥근 끝에 한 점만 튀어나온 픽셀을 깎는다"""
    q = np.pad(m, 1).astype(int)
    near = sum(np.roll(q, d, ax) for ax in (0, 1) for d in (-1, 1))[1:-1, 1:-1]
    return m & (near > 1)


def unit(v: np.ndarray) -> np.ndarray:
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Knot(NamedTuple):
    """몸통이 지나는 점. z는 보는 쪽이 +, belly는 배가 향하는 쪽"""

    x: float
    y: float
    z: float
    r: float
    belly: V3


class Tube:
    """3차원 곡선을 따라가는 몸통. 겹친 순서와 명암을 깊이로 정한다"""

    ROWS = 11  # 몸 한 바퀴를 덮는 비늘 줄 수

    def __init__(self, a: "Beast", knots: Sequence[Knot], step: float = 4.0, half: float = 52):
        s = spline([(k.x, k.y, k.z, k.r, *k.belly) for k in knots], 40)
        # 표본 간격을 고르게 맞춘다
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s[:, :3], axis=0), axis=1))])
        n = max(8, int(arc[-1] / 0.35))
        u = np.linspace(0, arc[-1], n)
        s = np.stack([np.interp(u, arc, s[:, i]) for i in range(7)], 1)
        self.c, self.r, self.u = s[:, :3], np.maximum(s[:, 3], 0.6), u
        self.t = unit(np.gradient(self.c, axis=0))
        b = s[:, 4:]
        self.back = unit(-(b - (b * self.t).sum(1, keepdims=True) * self.t))
        self.side = np.cross(self.t, self.back)
        self.step, self.half = step, math.radians(half)
        self.a = a
        self._raster()

    def _raster(self) -> None:
        h, w = self.a.h, self.a.w
        m = int(2 * math.pi * self.r.max() / 0.4)
        al = np.linspace(-math.pi, math.pi, m, endpoint=False)
        nrm = np.cos(al)[None, :, None] * self.back[:, None] + np.sin(al)[None, :, None] * self.side[:, None]
        pos = self.c[:, None] + nrm * self.r[:, None, None]
        ii, jj = np.nonzero(nrm[..., 2] > -0.02)
        p, q = pos[ii, jj], nrm[ii, jj]
        px, py = np.floor(p[:, 0] + 0.5).astype(int), np.floor(p[:, 1] + 0.5).astype(int)
        ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
        ii, jj, p, q, px, py = ii[ok], jj[ok], p[ok], q[ok], px[ok], py[ok]
        o = np.argsort(p[:, 2], kind="stable")
        self.mask = np.zeros((h, w), bool)
        self.z = np.full((h, w), -1e9)
        self.i = np.zeros((h, w), int)
        self.al = np.zeros((h, w))
        self.n = np.zeros((h, w, 3))
        at = (py[o], px[o])
        self.mask[at], self.z[at], self.i[at], self.al[at], self.n[at] = True, p[o, 2], ii[o], al[jj[o]], q[o]
        self.mask = shave(self.mask)

    def draw(self, skin: Skin, clip: np.ndarray | None = None, bias: float = 0.06, sep: str | None = INK) -> np.ndarray:
        a, i = self.a, self.i
        mask = self.mask if clip is None else self.mask & clip
        u, r, al = self.u[i], self.r[i], self.al
        lum = self.n @ _L + bias
        hide, belly = skin.hide, skin.belly
        on_belly = np.abs(al) > math.pi - self.half
        # 등: 면은 크게 나누고 비늘은 가장자리 선으로만 새긴다. 면까지 비늘마다 바꾸면 얼룩이 된다
        flat = np.hypot(self.t[i][..., 0], self.t[i][..., 1])
        big = (r > 3.4) & (flat > 0.4) & (self.n[..., 2] > 0.26)
        idx = a._tidy(mask, a._tone(lum, len(hide), 0))
        idx = np.where(self._scales() & big, np.maximum(idx - 1, 0), idx)
        # 배: 가로로 이어지는 넓은 판
        bi = a._tone(lum + 0.1, len(belly), 0)
        around = np.sign(al) * (math.pi - np.abs(al)) * r
        fp = ((u - 0.25 * np.abs(around)) / 5.0) % 1.0
        bi = np.where((fp < 0.23 / np.maximum(flat, 0.4)) & (r > 3), np.maximum(bi - 1, 0), bi)
        shade = self._shadow(mask)
        idx = np.where(shade, np.maximum(idx - 1, 0), idx)
        bi = np.where(shade, np.maximum(bi - 1, 0), bi)
        a._sep(mask, sep, True)
        a._put(mask & ~on_belly, idx, hide)
        a._put(mask & on_belly, bi, belly)
        rim = mask & on_belly & (np.abs(al) < math.pi - self.half + 1.1 / r)
        a._put(rim, np.zeros(rim.shape, int), [hide[1]])
        cut = self._cut(mask)
        a._put(cut, np.zeros(cut.shape, int), [INK])
        return mask

    def _scales(self) -> np.ndarray:
        """기와처럼 겹친 비늘의 테두리. 머리 쪽 비늘이 꼬리 쪽 비늘을 덮는다"""
        d = self.step
        u, w = self.u[self.i], (self.al + math.pi) / (2 * math.pi) * self.ROWS
        k0, own, col = np.ceil(u / d), np.full(u.shape, -1.0), np.zeros(u.shape)
        for j in (2, 1, 0):
            k = k0 + j
            half = 0.5 * (k % 2)
            m = np.floor(w - half + 0.5)
            hit = (own < 0) & (((k * d - u) / (2 * d)) ** 2 + ((w - half - m) / 0.52) ** 2 <= 1)
            own, col = np.where(hit, k, own), np.where(hit, m, col)
        out = np.zeros(u.shape, bool)
        for ax in (0, 1):
            for s in (-1, 1):
                q, c = np.roll(own, s, ax), np.roll(col, s, ax)
                out |= np.roll(self.mask, s, ax) & (q > own) & (q - own < 3) | (q == own) & (c > col) & (s > 0)
        return out

    def _cut(self, mask: np.ndarray) -> np.ndarray:
        """앞몸이 뒷몸을 가리는 경계"""
        out = np.zeros_like(mask)
        for ax in (0, 1):
            for d in (-1, 1):
                far = np.abs(np.roll(self.u[self.i], d, ax) - self.u[self.i]) > self.r[self.i] * 1.3
                out |= mask & np.roll(mask, d, ax) & far & (np.roll(self.z, d, ax) > self.z)
        return out

    def _shadow(self, mask: np.ndarray) -> np.ndarray:
        """위에 얹힌 몸이 아래 몸에 드리우는 그늘"""
        out = np.zeros_like(mask)
        for d in range(1, 5):
            zz, uu = np.roll(self.z, d, 0), np.roll(self.u[self.i], d, 0)
            out |= mask & np.roll(mask, d, 0) & (zz > self.z + 1) & (np.abs(uu - self.u[self.i]) > self.r[self.i] * 1.3)
        return out

    def near(self, x: float, y: float, z: float = 0, lo: float = 0) -> float:
        """점에 가장 가까운 자리를 0~1로 돌려준다. lo보다 앞은 찾지 않는다"""
        n = len(self.u)
        j = int(n * lo)
        return (j + float(np.linalg.norm(self.c[j:] - np.array([x, y, z]), axis=1).argmin())) / (n - 1)

    def ridge(self, t0: float, t1: float, n: int, hs: Sequence[float], ramp: Ramp, lean: float = 0.9, dz: float = 0) -> None:
        """등줄기 지느러미. 몸통 뒤로 숨는 자리는 깊이로 가린다"""
        a, m = self.a, len(self.u) - 1
        for i in range(n):
            ia, ib = (min(m, int((t0 + (t1 - t0) * (i + e) / n) * m)) for e in (0, 1.12))
            hh = float(np.interp((i + 0.5) / n, np.linspace(0, 1, len(hs)), hs))
            root = [self.c[j] + self.back[j] * self.r[j] * e for j, e in ((ia, 0.6), (ia, 1.0), (ib, 1.0), (ib, 0.6))]
            tip = self.c[ia] + self.back[ia] * (self.r[ia] + hh) - self.t[ia] * hh * lean
            mid = (root[2] + tip) / 2 - self.back[ib] * hh * 0.16
            clip = ~self.mask | (self.z < self.c[ia, 2] + dz)
            two = [tuple(v[:2]) for v in (*root[:2], tip, mid, *root[2:])]
            pm = a.poly_mask(two) & clip
            a._sep(pm, INK, True)
            a._put(pm, np.zeros(pm.shape, int), [ramp[1]])
            hi = a.poly_mask([two[2], two[3], two[4], two[5]]) & clip
            a._put(hi, np.zeros(hi.shape, int), [ramp[2]])
            a.line([two[2], two[4]], ramp[3], clip)


class Beast(Art):
    """머리와 지느러미를 그리는 도구를 더한 캔버스"""

    k = 1.0

    def head_pose(self, x: float, y: float, ang: float, k: float = 1.0) -> "Beast":
        """(0,0)이 (x,y)로 가고 k배로 커져 ang도만큼 돈다. 양수면 주둥이가 들린다"""
        self.pose(ang, (0, 0), (x, y))
        self.k = k
        return self

    def pose(self, ang: float = 0, piv: Pt = (0, 0), off: Pt = (0, 0)) -> "Beast":
        self.k = 1.0
        super().pose(ang, piv, off)
        return self

    def at(self, x: float, y: float) -> Pt:
        return super().at(x * self.k, y * self.k)

    def limb(self, pts, radii, ramp, **kw) -> np.ndarray:
        return super().limb(pts, [r * self.k for r in radii], ramp, **kw)

    def form(
        self,
        parts: Sequence[tuple[Sequence[Pt], Sequence[float]]],
        ramp: Ramp,
        sep: str | None = None,
        full: bool = True,
        bias: float = 0,
        soft: float = 1.6,
    ) -> np.ndarray:
        """여러 덩어리를 이음매 없이 한 몸으로 합쳐 명암을 넣는다"""
        tot = np.zeros((self.h, self.w))
        n = np.zeros((3, self.h, self.w))
        mask = np.zeros((self.h, self.w), bool)
        for pts, radii in parts:
            s = spline([(*self.at(*p), r * self.k) for p, r in zip(pts, radii, strict=True)])
            r = np.maximum(s[:, 2], 0.55)
            dx, dy = self.xx[..., None] - s[:, 0], self.yy[..., None] - s[:, 1]
            k = np.hypot(dx, dy) / r
            j = k.argmin(-1)[..., None]
            kk = np.take_along_axis(k, j, -1)[..., 0]
            rr = r[j[..., 0]]
            m = kk <= 1
            z = np.sqrt(np.clip(1 - kk**2, 0, 1))
            w = np.where(m, np.exp(z * rr / soft), 0)
            n[0] += w * np.take_along_axis(dx, j, -1)[..., 0] / rr
            n[1] += w * np.take_along_axis(dy, j, -1)[..., 0] / rr
            n[2] += w * z
            tot += w
            mask |= m
        mask = shave(mask)
        n /= np.maximum(tot, 1e-9)
        lum = n[0] * _L[0] + n[1] * _L[1] + n[2] * _L[2]
        self._sep(mask, sep, full)
        self._put(mask, self._tidy(mask, self._tone(lum, len(ramp), bias)), ramp)
        return mask

    def web(self, rays: Sequence[Sequence[Pt]], ramp: Ramp, sep: str | None = INK) -> None:
        """살 사이에 막이 있는 지느러미. 막 끝은 살보다 안으로 팬다"""
        panes = []
        for p, q in zip(rays, rays[1:]):
            dip = [((a[0] * (1 - e) + b[0] * e), (a[1] * (1 - e) + b[1] * e)) for a, b, e in ((p[-1], q[-1], 0.3), (p[-1], q[-1], 0.7))]
            x0, y0 = p[0]
            pull = 0.84
            dip = [(x0 + (x - x0) * pull, y0 + (y - y0) * pull) for x, y in dip]
            panes.append(([*p, *dip, *reversed(q)], [*p, dip[0], ((p[1][0] + q[1][0]) / 2, (p[1][1] + q[1][1]) / 2)]))
        whole = np.zeros((self.h, self.w), bool)
        for full, _ in panes:
            whole |= self.poly_mask(full)
        self._sep(whole, sep, True)
        self._put(whole, np.zeros(whole.shape, int), [ramp[1]])
        for _, half in panes:
            self.poly(half, ramp[2])
        for r in rays:
            self.line(r, ramp[3])

    def fan(self, x: float, y: float, angs: Sequence[float], lens: Sequence[float], ramp: Ramp, sep: str | None = INK, bend: float = 0) -> None:
        """부채 지느러미. 각도는 오른쪽이 0, 위가 90. bend만큼 끝이 휜다"""
        rays = []
        for g, n in zip(angs, lens, strict=True):
            way = [math.radians(g + bend * e * e) for e in (0, 0.35, 0.7, 1)]
            rays.append([(x + math.cos(t) * n * e, y - math.sin(t) * n * e) for t, e in zip(way, (0, 0.35, 0.7, 1))])
        self.web(rays, ramp, sep)

    def strand(self, pts: Sequence[Pt], w: float, ramp: Ramp) -> None:
        """수염 한 가닥"""
        self.limb(pts, [w * 0.8, *np.linspace(w, 0.45, len(pts) - 1)], ramp, sep=INK, full=True)

    def tuft(self, pts: Sequence[Pt], w: float, ramp: Ramp = GOLD) -> None:
        """끝이 뾰족한 갈기 한 뭉치"""
        self.limb(pts, [w * 0.8, w, *np.linspace(w * 0.72, 0.4, len(pts) - 2)], ramp, sep=INK, full=True, bias=0.1)


# ---------------------------------------------------------------- 머리
EYE = [
    ".........KKK",
    "......KKKYYK",
    "..KKKKYYKwYK",
    "KKKoYYYYKYYK",
    ".KKooYYYKYK.",
    "...KKoYYKK..",
    ".....KKKK...",
]
EYE_WIDE = [
    "....KKKKKK..",
    "..KKYYYYwYK.",
    ".KKYYYKKYYYK",
    "KKoYYYKKYYYK",
    ".KKoYYKKYYK.",
    "..KKooYYKK..",
    "....KKKK....",
]
EYE_SHUT = [
    "KKhhhhh....",
    ".KKKhhhhh..",
    "hhKKKKhhhh.",
    "hhhhhKKKKKK",
    "hhKKKKhhhh.",
    ".KKKhhhhh..",
    "KKhhhhh....",
]
EYE_CALM = [
    "......KKKKKK",
    "..KKKKWWWWWK",
    "KKKWWBBKwWWK",
    ".KKWWBKKBWK.",
    "...KKBBBKK..",
    ".....KKK....",
]
EYES = {"o": EYE, "wide": EYE_WIDE, "x": EYE_SHUT, "calm": EYE_CALM}
EYE_C = {"B": P["foxfire"][1], "K": INK, "Y": BRASS[3], "y": BRASS[2], "o": BRASS[1], "W": WHITE, "w": WHITE, "h": BLUE[4]}


def antler(a: Beast, x: float, y: float, ramp: Ramp, far: bool = False) -> None:
    """뒤로 눕고 두 번 갈라진 용의 뿔"""
    a.limb([(x + 5, y - 8), (x + 5, y - 13), (x + 8, y - 18)], [1.8, 1.5, 0.6], ramp, sep=INK, full=True)
    a.limb([(x, y), (x + 5, y - 8), (x + 13, y - 13), (x + 24, y - 15)], [3, 2.4, 2, 0.6], ramp, sep=INK, full=True)
    a.limb([(x + 12, y - 13), (x + 16, y - 17), (x + 18, y - 22)], [1.7, 1.4, 0.6], ramp, sep=None if not far else INK)


def whisker(a: Beast, root: Pt, way: Sequence[Pt], w: float, ramp: Ramp, tilt: float, k: float) -> None:
    """뿌리만 머리에 붙고 나머지는 고개가 젖혀져도 덜 돌아간다"""
    x, y = a.at(*root)
    a.head_pose(x, y, tilt * 0.3, k)
    a.strand([(0, 0), *way], w, ramp)


def head(
    a: Beast,
    x: float,
    y: float,
    tilt: float,
    mouth: float,
    skin: Skin,
    eye: str = "o",
    flare: float = 0,
    sway: float = 0,
    wild: bool = False,
    horned: bool = False,
    k: float = 1.14,
    rise: float = 1,
) -> None:
    """원점은 턱관절. mouth는 턱이 벌어진 각도, wild면 수염이 나부낀다, horned면 용"""
    hide = skin.hide
    up, low = tilt + mouth * 0.35, tilt - mouth * 0.65
    a.head_pose(x, y, up, k)
    whisk = GOLD if horned else IV
    calm = [(-5, 7), (-6 - sway * 0.6, 17), (-2 - sway, 26), (-5 - sway * 1.6, 35)]
    whisker(a, (-28, -5), [(-5, 3), (-6, 11), (-1, 18), (-3, 26)] if wild else calm, 1.1, whisk[:2], tilt, k)
    a.head_pose(x, y, up, k)
    if horned:
        antler(a, -4, -14, GOLD[:3], True)
    else:
        a.limb([(-8, -12), (-7, -17), (-5.6, -21)], [3.2, 2.6, 1.4], [IV[0], IV[1], IV[2]], sep=INK, full=True)
    # 아래턱
    a.head_pose(x, y, low, k)
    for tx, n in ((-20, 5), (-14, 7), (-8, 6)) if low > -30 else ():
        n = n * 1.5 if horned else n
        a.poly([(tx - 2, 7), (tx + 3, 7), (tx + 4, 7 + n)], skin.fin[2], sep=INK, full=True)
        a.line([(tx - 2, 7), (tx + 4, 7 + n)], skin.fin[3])
    a.form([([(5, 1), (-8, 5), (-19, 5), (-25, 3.6)], [7, 4.4, 3.2, 2.2])], skin.belly, sep=INK)
    a.head_pose(x, y, up, k)
    if mouth:
        # 크게 벌리면 앞쪽은 뚫려 보이고 볼 안쪽만 막힌다
        front = -29 if mouth < 20 else -15
        up_in = [a.at(3, -3), a.at(-8, -2), a.at(front, -3)]
        deep_u = a.at(front * 0.62, -1)
        a.head_pose(x, y, low, k)
        low_in = [a.at(front, 3.4), a.at(-8, 3), a.at(4, 2)]
        deep_l = a.at(front * 0.62, 2)
        a.pose()
        bay = [((deep_u[0] + deep_l[0]) / 2, (deep_u[1] + deep_l[1]) / 2)] if mouth >= 20 else []
        a.poly([*up_in, *bay, *low_in], RED[0], sep=INK, full=True)
        a.head_pose(x, y, up, k)
        if mouth >= 20:
            a.limb([(-4, -0.4), (-16, 0), (-27, -0.6)], [1.8, 2, 1.4], [RED[0], RED[1]], sep=INK, full=True)
        a.head_pose(x, y, low, k)
        a.limb([(0, 2), (-9, 0), (-17, -0.6), (-22, -2.4 if mouth >= 20 else 0)], [2.2, 2.4, 1.9, 0.8], [RED[1], RED[2], P["rose"][1]], sep=RED[0])
        for tx, n in ((-24, 6), (-18.5, 4), (-13.5, 4), (-9, 3)) if mouth >= 20 else ((-20.4, 4.6), (-9.5, 2.6)):
            a.poly([(tx - 1.6, 3), (tx + 1.6, 3), (tx - 0.6, 3 - n)], WHITE)
            a.line([(tx + 1.4, 3), (tx - 0.2, 4 - n)], IV[2])
        a.head_pose(x, y, up, k)
    # 머리통과 주둥이
    a.form(
        [
            ([(7, -5), (-2, -9)], [10, 9]),
            ([(-2, -8), (-14, -6.5), (-26, -6)], [8, 5.6, 4.6]),
            ([(-26, -9), (-30, -7.5)], [4.4, 3]),
            ([(-31, -3.4), (-22, -3.2), (-12, -2.4), (-2, -2)], [2.6, 3, 2.6, 4]),
        ],
        hide,
        sep=INK,
        bias=0.08,
    )
    for tx, n in ((-29, 4), (-24, 7.5), (-17, 4), (-11.5, 3.6), (-6.5, 3)):
        w, n = (1.5, n) if mouth else (1.2 if n > 5 else 0.4, n * 0.62)
        a.poly([(tx - w, -0.4), (tx + w, -0.4), (tx + 0.5, n)], WHITE)
        if mouth:
            a.line([(tx + w, 0.6), (tx + 0.6, n - 1)], IV[2])
    # 콧구멍, 콧등 주름, 윗입술
    a.line([(-30, -8), (-28, -9)], hide[0])
    a.line([(-28, -8), (-27, -8)], hide[0])
    a.line([(-22, -9), (-20, -6)], hide[1])
    a.line([(-18, -10), (-16, -7)], hide[1])
    a.line([(-29, -3), (-24, -4), (-17, -4), (-9, -3), (-2, -1)], hide[1])
    # 눈두덩과 눈
    a.form([([(-15, -11), (-8, -14.5), (1, -16), (8, -14)], [1.4, 2.8, 3, 1])], skin.brow, sep=hide[0], bias=0.15)
    a.cv.grid(*a.ip(-15, -13), EYES[eye], EYE_C)
    # 볼 지느러미나 갈기
    if horned:
        for (dx, dy), n in (((5, -13), 15), ((9, -8), 20), ((8, -2), 21), ((5, 3), 17)):
            g = math.radians(28 - dy * -4 + flare)
            ex, ey = dx + math.cos(g) * n, dy - math.sin(g) * n
            a.tuft([(dx - 3, dy), (dx + n * 0.35, dy + 1 - sway * 0.3), (dx + (ex - dx) * 0.7, ey + 3), (ex, ey - 2)], 3)
    else:
        a.fan(6, -4, [62 + flare, 36 + flare * 0.6, 10, -16 - flare * 0.6, -44 - flare], [13, 19, 21, 18, 12], skin.fin)
    a.form([([(4, -10), (7.5, -5), (4, 1)], [1.2, 2.4, 1.4])], hide[1:], sep=hide[0])
    # 뿔
    if horned:
        antler(a, 2, -14, GOLD)
    else:
        a.limb([(3, -15), (5, -21)], [3.6, 2.2], IV, sep=INK, full=True)
        a.limb([(4.6, -20), (5.4, -22.5)], [2.2, 1.4], BRASS[1:])
        a.line([(0, -16), (6, -15)], IV[0])
    # 가까운 수염
    near = whisk[1:]
    if wild:
        whisker(a, (-25, -7), [(-5, -9 * rise), (2, -17 * rise), (14, -18 * rise), (26, -25 * rise), (39, -23 * rise)], 1.3, near, tilt, k)
    else:
        way = [(-4, 7), (-2 - sway * 0.5, 18), (4 - sway, 27), (1 - sway * 2, 38), (7 - sway * 2, 45)]
        whisker(a, (-24, -5), way[:3] if horned else way, 1.3, near, tilt, k)
    a.pose()


# ---------------------------------------------------------------- 물
POOL = (80, 111.6, 77.4, 10)


def ellipse(a: Art, cx: float, cy: float, rx: float, ry: float) -> np.ndarray:
    return shave(((a.xx - cx) / rx) ** 2 + ((a.yy - cy) / ry) ** 2 <= 1)


def pool(a: Beast, ph: int) -> None:
    """몸이 잠긴 물웅덩이. 몸을 따라 물결 고리가 퍼진다"""
    cx, cy, rx, ry = POOL
    flat = np.zeros((a.h, a.w), int)
    m = ellipse(a, cx, cy, rx, ry)
    a._put(m, flat, [WATER[1]])
    a._put(ellipse(a, cx - 0.5, cy - 0.7, rx - 2, ry - 1.4) & m, flat, [WATER[2]])
    ang = np.degrees(np.arctan2((a.yy - cy) / ry, (a.xx - cx) / rx)) % 360
    for i, (k, c, gap, arc) in enumerate(((0.95, WATER[3], 71, 34), (0.86, WATER[1], 83, 40))):
        ring_ = ellipse(a, cx, cy, rx * k, ry * k) & ~ellipse(a, cx, cy + 0.6, rx * k + 1, ry * k - 1)
        a._put(ring_ & m & (a.yy > cy) & ((ang + ph * 11 * (1 if i else -1)) % gap < arc), flat, [c])
    for x, y, w in ((12, 109, 9), (20, 113, 7), (145, 114, 6)):
        a.cv.rect(x + (ph + x) % 3, y, w, 1, WATER[3])


def waterline(a: Beast, cx: float, cy: float, rx: float, ry: float) -> np.ndarray:
    """수면 위쪽만 남기는 마스크"""
    return a.yy < cy + ry * np.sqrt(np.clip(1 - ((a.xx - cx) / rx) ** 2, 0, 1))


def foam(a: Beast, body: np.ndarray, ph: int, below: float = 0) -> None:
    """몸과 수면이 만나는 줄에 이는 물거품. 두께가 들쭉날쭉해야 바느질 자국처럼 보이지 않는다"""
    for x in np.nonzero(body.any(0))[0]:
        x, y = int(x), int(np.nonzero(body[:, x])[0].max())
        if y < below:
            continue
        swell = math.sin(x * 0.31 + ph * 2.1) + 0.7 * math.sin(x * 0.83 - ph * 1.3)
        a.cv.px(x, y, WATER[4] if swell > 0.2 else WATER[2])
        a.cv.px(x, y + 1, WHITE if swell > 0.55 else WATER[4])
        a.cv.px(x, y + 2, WATER[4] if swell > 0.9 else WATER[3] if swell > -0.5 else WATER[1])
        a.cv.px(x, y + 3, WATER[1])


def splash(a: Beast, x: float, y: float, h: float, w: float, lean: float = 0) -> None:
    """뭉게뭉게 솟는 물기둥과 흩어지는 방울. h는 높이, w는 밑동의 반폭, lean은 꼭대기가 쏠리는 거리"""

    def blob(px: float, py: float, r: float) -> tuple[list[Pt], list[float]]:
        return [(px, py), (px + 0.5, py)], [r, r]

    if h > 24:
        spine = [(x + lean * e**1.6 + w * 0.1 * math.sin(e * 7), y - w * 0.4 - (h - w * 0.4) * e) for e in (0, 0.3, 0.6, 0.85, 1)]
        tower = [(spine, [w * 0.56, w * 0.44, w * 0.3, w * 0.2, w * 0.1])]
        for e, side in ((0.36, -1), (0.5, 1), (0.66, -1), (0.8, 1)):
            r = w * (0.34 - 0.24 * e)
            tower.append(blob(x + lean * e**1.6 + w * 0.1 * math.sin(e * 7) + side * w * (0.46 - 0.34 * e), y - h * e, r))
        a.form(tower, [WATER[2], WATER[3], WATER[4], WHITE], sep=INK, bias=0.06, soft=0.9)
    base = [blob(x + dx * w, y - up * w, r * w) for dx, up, r in ((-1.0, 0.02, 0.3), (-0.5, 0.2, 0.4), (0.12, 0.3, 0.44), (0.66, 0.14, 0.38), (1.1, 0.0, 0.26))]
    a.form(base, [WATER[3], WATER[4], WHITE], sep=WATER[1], bias=0.2, soft=0.7)
    a.cv.rect(int(x - w * 1.1), int(y + w * 0.3), int(w * 2.5), 1, WATER[4])
    for dx, up, n in ((-1.2, 0.86, 2), (-0.62, 1.16, 1), (0.6, 1.08, 2), (1.15, 0.8, 1), (-1.6, 0.5, 1), (1.6, 0.42, 1), (-0.95, 0.52, 1)):
        px, py = round(x + dx * w + lean * up), round(y - up * h)
        if not a._alpha()[py - 1 : py + 5, max(0, px - 1) : px + 4].any():
            drops(a, [(px, py, n)])


def drops(a: Beast, pts: Sequence[tuple[int, int, int]]) -> None:
    """튀는 물방울. 셋째 값이 2면 큰 방울"""
    for x, y, n in pts:
        rows = [".a.", "aab", "abb", ".b."] if n == 2 else ["a", "b"]
        a.cv.grid(x, y, rows, {"a": WATER[4], "b": WATER[3]})


# ---------------------------------------------------------------- 이무기
def ring(cx: float, cy: float, rad: float, r: float, deg: float) -> Knot:
    """똬리 위의 한 점. 90도가 앞, 270도가 뒤"""
    t = math.radians(deg)
    return Knot(cx + rad * math.cos(t), cy + rad * 0.2 * math.sin(t), rad * math.sin(t), r, (0.75 * math.cos(t), 1, 0.75 * math.sin(t)))


def tail_fin(a: Beast, x: float, y: float, ang: float, n: float, ramp: Ramp, bend: float = 26) -> None:
    """물속에서 나부끼는 긴 꼬리지느러미"""
    a.fan(x, y, [ang + 44, ang + 24, ang + 5, ang - 15, ang - 36], [n * 0.8, n * 0.96, n * 1.06, n * 0.92, n * 0.72], ramp, bend=bend)


IMUGI: dict[int, dict] = {
    0: {"neck": [(112, 68), (104, 48), (86, 39), (69, 40)], "head": (65, 41, 0, 0), "tail": [(137, 112), (148, 107), (152, 97), (148, 88)], "fin": 88},
    1: {"neck": [(112, 70), (104, 51), (87, 41), (70, 43)], "head": (66, 44, -2, 0), "tail": [(137, 112), (148, 108), (152, 99), (150, 90)], "fin": 80, "sway": 1.5},
    2: {"neck": [(118, 72), (118, 52), (104, 40), (88, 42)], "head": (84, 43, 14, 16), "tail": [(137, 112), (148, 107), (152, 97), (150, 88)], "fin": 78, "sway": -2, "flare": 8, "lean": 4},
    3: {"neck": [(102, 68), (88, 50), (69, 47), (55, 56)], "head": (50, 58, -6, 54), "tail": [(137, 112), (148, 106), (150, 95), (145, 86)], "fin": 102, "flare": 6, "wild": True, "lean": -5, "k": 1.24},
    4: {"neck": [(115, 70), (112, 50), (97, 40), (81, 45)], "head": (77, 45, 26, 54), "tail": [(137, 112), (148, 106), (152, 96), (150, 86)], "fin": 78, "flare": 18, "wild": True, "eye": "wide", "k": 1.2, "lean": 1, "rise": 0.42},
    5: {"neck": [(122, 73), (127, 55), (116, 43), (99, 47)], "head": (95, 48, 30, 30), "tail": [(137, 112), (148, 108), (152, 100), (149, 91)], "fin": 82, "sway": 5, "eye": "x", "flare": -10, "lean": 7},
    6: {"neck": [(119, 72), (120, 53), (108, 41), (92, 44)], "head": (88, 45, -4, 12), "sway": 3, "flare": 6, "lean": 3},
}


def imugi(f: int) -> Beast:
    a = Beast(FW, FH)
    q, sk = IMUGI[f], IMUGI_SKIN
    ph, b, lean = f % 3, 1 if f == 1 else 0, q.get("lean", 0)
    pool(a, ph)
    if "tail" in q:
        tail_fin(a, *q["tail"][-1], q["fin"], 19, sk.fin, 16)
        t = Tube(a, [Knot(x, y, 0, r, (0.6, 0, -1)) for (x, y), r in zip(q["tail"], (7.4, 6.2, 4.4, 2.2))])
        foam(a, t.draw(sk, waterline(a, 146, 107, 24, 3)), ph)
    if f == 4:
        splash(a, 21, 111, 42, 11, -5)
    n = q["neck"]
    # 물속에서 나와 두 바퀴 감고 목으로 솟는다. 윗바퀴는 움직이는 쪽으로 쏠린다
    top = 90 + lean
    coil = [ring(85, 101, 44, 13.2, d) for d in (-50, 0, 45, 90, 135, 180)]
    coil += [ring(86 + lean * 0.4, 95, 36, 12.8, 235), ring(88 + lean * 0.8, 89 + b, 30, 12.4, 300)]
    coil += [ring(top, 86 + b, 28, 12, d) for d in (360, 405, 450, 495, 540)]
    coil += [ring(top, 85 + b, 23, 12, 595), Knot(top + 13, 85 + b, -16, 12.2, (-0.6, 0.5, 0.2))]
    ways: list[V3] = [(-1, 0.2, 0.32), (-0.8, 0.8, 0.32), (0, 1, 0.3), (0, 1, 0.1)]
    neck = [Knot(x, y, z, r, w) for (x, y), z, r, w in zip(n, (-12, -5, 0, 2), (12.2, 11.4, 10.6, 10), ways)]
    t = Tube(a, coil + neck)
    m = t.draw(sk, waterline(a, 84, 105, 62, 9), bias=-0.03)
    foam(a, m, ph, 98)
    t.ridge(t.near(n[0][0], n[0][1] - 1, -12, 0.75), 0.97, 7, [8, 11, 8], sk.fin, 0.7)
    head(a, *q["head"], sk, **{key: q[key] for key in ("eye", "flare", "sway", "wild", "k", "rise") if key in q})
    if f == 3:
        drops(a, [(12, 98, 2), (22, 103, 1)])
    elif f == 4:
        drops(a, [(38, 66, 2), (146, 47, 2)])
    elif f == 5:
        splash(a, 26, 112, 30, 11, -6)
        drops(a, [(6, 80, 1), (44, 76, 1)])
    elif f == 6:
        ts = [(146, 134), (124, 114), (90, 107), (57, 96), (35, 78), (25, 56)]
        rs = (12, 11.5, 10, 8, 6, 3.2)
        tail_fin(a, 25, 57, 100, 25, sk.fin, 34)
        m = Tube(a, [Knot(x, y, 60, r, (0, 1, 0.1)) for (x, y), r in zip(ts, rs)]).draw(sk, waterline(a, 122, 111, 40, 4))
        foam(a, m & (a.xx > 92), ph, 108)
        splash(a, 42, 114, 20, 11, -5)
        drops(a, [(8, 84, 2), (16, 74, 1), (5, 66, 1), (12, 96, 1)])
    a.outline()
    return a


# ---------------------------------------------------------------- 여의주
def ball(a: Beast, cx: float, cy: float, r: float, dark: Ramp, lit: Ramp, fill: float) -> np.ndarray:
    """구슬. fill만큼 아래에서부터 빛이 차 있다"""
    dx, dy = (a.xx - cx) / r, (a.yy - cy) / r
    k = np.hypot(dx, dy)
    m = shave(k <= 1)
    lum = dx * _L[0] + dy * _L[1] + np.sqrt(np.clip(1 - k**2, 0, 1)) * _L[2]
    flat = np.zeros(m.shape, int)
    a._put(m, a._tidy(m, a._tone(lum, len(dark), 0)), dark)
    # 유리 아래쪽 가장자리에 되비친 빛
    a._put(m & (k > 0.8) & (k < 0.93) & (dx + dy > 0.95), flat, [dark[3]])
    if fill > 0:
        level = -1 if fill >= 1 else cy + r - 2 * r * fill
        core = np.hypot(dx + 0.1, dy + 0.1 - (1 - fill) * 0.8)
        a._put(m & (a.yy >= level), sum((core < c).astype(int) for c in (0.98, 0.74, 0.46 * fill)), lit)
        if fill < 1:
            # 차오른 빛의 윗면
            half = math.sqrt(max(0.0, r * r - (level - cy) ** 2))
            top = ellipse(a, cx, level, half, 2.3) & m
            a._put(top, flat, [lit[2]])
            a._put(top & ~ellipse(a, cx, level + 0.9, half, 2.3), flat, [WHITE])
    return m


LIGHT = [BRASS[2], BRASS[3], FIRE[4], WHITE]
GLASS = [NIGHT[0], NIGHT[1], WATER[1], WATER[2], WATER[3]]


def halo(a: Beast, cx: float, cy: float, r: float, h: float, ph: int) -> None:
    """구슬 둘레로 타오르는 빛. h는 불꽃 높이"""
    licks = ((-82, 0.5), (82, 0.5), (-56, 0.8), (57, 0.74), (-29, 0.72), (30, 0.9), (0, 1.0))
    for c, kh, kw in ((FIRE[2], 1.0, 1.0), (FIRE[3], 0.74, 0.8), (FIRE[4], 0.42, 0.55)):
        a.ell(cx, cy, r + 1 + 2.2 * kw, r + 1 + 2.2 * kw, [c])
        for i, (deg, th) in enumerate(licks):
            t, n = math.radians(deg), h * th * kh * (1.12 if (i + ph) % 2 else 0.88)
            sway = 1.8 if (i + ph) % 2 else -1.8
            sx, cs = math.sin(t), math.cos(t)
            # 옆에서 난 불꽃도 끝은 위로 휜다
            way = [(cx + sx * (r + n * e * 0.8) + sway * e * (1 - e) * 2, cy - cs * r - n * e * (0.45 + 0.55 * cs) - n * 0.35 * e * e * (1 - cs)) for e in (0, 0.4, 0.75, 1)]
            a.limb(way, [3.6 * kw, 2.7 * kw, 1.4 * kw, 0.4], [c])


def cradle(a: Beast, cx: float, cy: float, r: float, ph: int) -> None:
    """구슬에 바짝 붙어 받쳐 올리는 물마루. 끝은 물결처럼 바깥으로 말린다"""
    d = (0, 1.2, -1, 0.8, -1.2, 0)[ph]
    parts = []
    for sgn in (-1, 1):
        way, radii = [], [1.5, 2.1, 2.0, 1.5, 0.9]
        for deg, n in zip((86, 58, 32, 10, -8), radii):
            t = math.radians(deg - d * sgn * 2)
            way.append((cx + sgn * math.cos(t) * (r + 0.9 + n), cy + math.sin(t) * (r + 0.9 + n)))
        tip = (way[-1][0] + sgn * 2.4, way[-1][1] - 2.6)
        parts.append(([*way, tip], [*radii, 0.4]))
    a.form(parts, [WATER[1], WATER[2], WATER[3], WATER[4]], sep=INK, bias=0.16, soft=1.0)
    for x0, n in ((-9, 7), (3, 6)):
        a.cv.rect(int(cx + x0 + d), 35, n, 1, WATER[4])
        a.cv.rect(int(cx + x0 + d) + 1, 36, n, 1, WATER[3])


def twinkle(a: Beast, pts: Sequence[tuple[int, int]]) -> None:
    for x, y in pts:
        a.cv.dots([(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], FIRE[4])
        a.cv.px(x, y, WHITE)


def orb(f: int) -> Beast:
    a = Beast(48, 48)
    cx, cy, r = 23.5, 21.5, 11.0
    flat = np.zeros((48, 48), int)
    if 1 < f < 5:
        halo(a, cx, cy, r, (0, 0, 4, 7, 10)[f], f)
    # 받치는 물
    a._put(ellipse(a, cx, 35, 18.4, 3.4), flat, [WATER[1]])
    a._put(ellipse(a, cx, 34.6, 16, 2.4), flat, [WATER[2]])
    a.cv.rect(9 + f % 2, 36, 5, 1, WATER[3])
    a.cv.rect(33 - f % 2, 36, 5, 1, WATER[3])
    if f == 5:
        broken(a, cx, cy + 3, r)
        return a
    a._put(ellipse(a, cx, cy, r + 0.9, r + 0.9), flat, [INK])
    ball(a, cx, cy, r, GLASS, LIGHT, f / 4)
    if f < 3:
        a.stamp(cx, cy, [(-3, -8), (-4, -8), (-5, -7), (-6, -6), (-6, -7), (-7, -5), (-7, -4), (-8, -3)], WATER[4] if f == 0 else WHITE)
    cradle(a, cx, cy, r, f)
    if f == 1:
        twinkle(a, [(40, 12)])
    elif f == 3:
        twinkle(a, [(4, 13), (43, 9)])
    elif f == 4:
        twinkle(a, [(4, 10), (43, 13), (4, 27), (40, 3), (44, 29)])
    return a


def broken(a: Beast, cx: float, cy: float, r: float) -> None:
    """두 쪽으로 벌어진 여의주. 틈에서 남은 빛이 샌다"""
    src = Beast(48, 48)
    whole = ball(src, cx, cy, r, GLASS, LIGHT, 0)
    src.stamp(cx, cy, [(-3, -8), (-4, -8), (-5, -7), (-6, -6), (-6, -7), (-7, -5), (-7, -4)], WATER[4])
    crack = [(3, -13), (0, -8), (4, -4), (0, 1), (3, 6), (0, 13)]
    left = src.poly_mask([(cx - 14, cy - 13), *[(cx + x, cy + y) for x, y in crack], (cx - 14, cy + 13)])
    for pts in ([(0, 1), (-4, -1), (-6, 3), (-11, 2)], [(-4, -1), (-5, -5)], [(-6, 3), (-5, 8)], [(0, 1), (5, 2), (7, -2), (11, -3)], [(5, 2), (7, 7)]):
        src.line([(cx + x, cy + y) for x, y in pts], INK, whole)
        src.line([(cx + x, cy + y + 1) for x, y in pts], FIRE[3], whole)
    # 틈으로 솟는 빛
    for c, k in ((FIRE[2], 1.0), (FIRE[3], 0.72), (FIRE[4], 0.42)):
        a.limb([(cx + 1, cy + 6), (cx + 3, cy - 2), (cx + 2.6, cy - 10), (cx + 1, cy - 15)], [2 * k, 5.6 * k, 3.4 * k, 0.5], [c])
    art = np.array(src.cv.im)
    for part, turn, (dx, dy) in ((whole & ~left, -11, (2, 1)), (whole & left, 4, (-1, 1))):
        piece = art.copy()
        piece[~part] = 0
        im = Image.fromarray(piece, "RGBA").rotate(turn, Image.Resampling.NEAREST, center=(cx, cy + r))
        one = Beast(48, 48)
        one.cv.paste(im, dx, dy)
        a._sep(one._alpha(), INK, True)
        a.cv.paste(one.cv, 0, 0)
    for x, y, rows in ((40, 6, ["..b", ".bc", "bcd", ".d."]), (7, 9, ["b.", "cb", "dc"]), (44, 17, ["b", "d"]), (15, 4, ["b.", "cd"])):
        a.cv.grid(x, y, rows, {"b": WATER[4], "c": WATER[3], "d": WATER[1]})
    froth = [([(cx + x, 35.2), (cx + x + 0.5, 35.2)], [n, n]) for x, n in ((-13, 1.8), (-8.5, 2.6), (-3.5, 2.2), (1, 1.8), (6, 2.4), (11, 2.6), (14.5, 1.6))]
    a.form(froth, [WATER[3], WATER[4], WHITE], sep=WATER[1], bias=0.15, soft=0.7)


# ---------------------------------------------------------------- 용
def foot(a: Beast, x: float, y: float, skin: Skin, far: bool = False) -> None:
    """앞으로 셋, 뒤로 하나 난 네 발가락. (x, y)는 발목"""
    ramp = skin.hide[:4] if far else skin.hide[1:]
    claw = IV[1] if far else IV[3]
    for tx, ty, sgn in ((x + 5.5, y + 1.4, 1), (x + 0.5, y + 1.6, -1), (x - 4.2, y + 1.6, -1), (x - 8.8, y + 1.4, -1)):
        a.poly([(tx + sgn * 1, ty - 1.4), (tx + sgn * 5.4, ty + 2.4), (tx + sgn * 1, ty + 2.4)], claw, sep=INK, full=True)
        a.ell(tx, ty, 2.7, 2.3, ramp, sep=INK, full=True)
    a.limb([(x + 3, y - 1), (x - 3, y - 1), (x - 7, y)], [2.8, 3, 1.8], ramp)


def talon(a: Beast, x: float, y: float, way: float, skin: Skin, far: bool = False) -> None:
    """허공에서 활짝 편 발. way는 발이 향하는 각도, 오른쪽이 0이고 위가 90"""
    ramp = skin.hide[:4] if far else skin.hide[1:]
    for da, n in ((165, 4.5), (46, 6), (-40, 6), (4, 7)):
        g = math.radians(way + da)
        ux, uy = math.cos(g), -math.sin(g)
        dip = 1.2 if abs(da) < 90 else 0.4
        tip = (x + ux * n, y + uy * n)
        a.limb([tip, (tip[0] + ux * 2.4, tip[1] + uy * 2.4 + dip * 0.4), (tip[0] + ux * 4.4, tip[1] + uy * 4.4 + dip)], [1.6, 1.2, 0.5], IV[1:3] if far else IV[2:], sep=INK, full=True)
        a.limb([(x, y), tip], [2.2, 1.9], ramp, sep=INK, full=True)
    a.ell(x, y, 3, 3, ramp)


def leg(a: Beast, pts: Sequence[Pt], rs: Sequence[float], skin: Skin, far: bool = False, way: float | None = None) -> None:
    """허벅지에서 발목까지. 팔꿈치에 금빛 털이 난다. way를 주면 땅을 딛지 않고 발을 편다"""
    ramp = skin.hide[:3] if far else skin.hide
    if way is None:
        foot(a, *pts[-1], skin, far)
    else:
        talon(a, *pts[-1], way, skin, far)
    kx, ky = pts[1]
    a.tuft([(kx, ky), (kx + 5, ky - 1), (kx + 9, ky - 3), (kx + 13, ky - 7)], 2.6, GOLD[:3] if far else GOLD)
    a.tuft([(kx, ky + 2), (kx + 4, ky + 3), (kx + 8, ky + 3), (kx + 12, ky)], 2.4, GOLD[:3] if far else GOLD)
    dapple(a, a.limb(pts, rs, ramp, sep=INK, full=True), ramp, pts[0], rs[0])


def dapple(a: Beast, m: np.ndarray, ramp: Ramp, at: Pt, r: float) -> None:
    """허벅지와 어깨에 얹는 비늘 자국"""
    p = a.cv.im.load()
    prev = {rgba(c): ramp[max(0, i - 1)] for i, c in enumerate(ramp)}
    for j in range(-3, 5):
        for i in range(-3, 4):
            x, y = round(at[0] + i * 6 + (j % 2) * 3), round(at[1] + j * 3)
            for dx, dy in ((1, -1), (0, 0), (0, 1), (1, 2)):
                q = (x + dx, y + dy)
                if 0 <= q[0] < a.w and 0 <= q[1] < a.h and m[q[1], q[0]] and math.hypot(q[0] - at[0], (q[1] - at[1]) * 0.7) < r * 0.86 and p[q] in prev:
                    p[q] = rgba(prev[p[q]])


def mane(a: Beast, t: Tube, t0: float, t1: float, n: int, w: float, sway: float) -> None:
    """목덜미를 따라 뒤로 흐르는 갈기"""
    m = len(t.u) - 1
    for i in range(n):
        j = int((t0 + (t1 - t0) * i / (n - 1)) * m)
        c, b, d, r = t.c[j], t.back[j], -t.t[j], t.r[j]
        ln = w * (1.0, 0.72, 0.88)[i % 3]
        q = [c + b * r * 0.55, c + b * (r + ln * 0.2) + d * ln * 0.35, c + b * (r + ln * 0.3) + d * ln * 0.75, c + b * (r + ln * (0.5 + sway)) + d * ln * 1.1]
        a.tuft([(v[0], v[1]) for v in q], 3.6)


def flare_tail(a: Beast, x: float, y: float, ang: float, n: float, bend: float = -24) -> None:
    """불꽃처럼 나부끼는 꼬리 갈기. 가닥이 모두 같은 바람을 탄다"""
    for da, k in ((78, 0.52), (-70, 0.5), (52, 0.74), (-46, 0.72), (27, 0.92), (-22, 0.94), (3, 1.12)):
        p = [(x, y)]
        for e in (0.36, 0.72, 1.0):
            g = math.radians(ang + da + bend * (1.5 * e - 1) * (1 if e > 0.5 else 0.4) - da * 0.3 * e)
            p.append((x + math.cos(g) * n * k * e, y - math.sin(g) * n * k * e))
        a.tuft(p, 2.9)


def cloud(a: Beast, x: float, y: float, k: float) -> None:
    """소용돌이무늬가 있는 구름"""
    a.pose(0, (0, 0), (x, y))
    a.k = k
    puffs = [([(-17, 0), (16, 0)], [2.6, 2.2]), ([(-10, -3), (-9, -3)], [4.6, 4.6]), ([(0, -6), (1, -6)], [6.2, 6.2]), ([(10, -2.6), (11, -2.4)], [4.2, 4])]
    a.form(puffs, [IV[1], IV[2], IV[3], WHITE], sep=INK, bias=0.2)
    for cx, cy, r in ((0, -5, 3.4), (-10, -2.4, 2.4), (10, -2, 2.2)):
        a.line([(cx + math.cos(t) * r * (1 - t / 9), cy + math.sin(t) * r * (1 - t / 9)) for t in np.linspace(-2.6, 3.6, 9)], IV[1])
    a.pose()


def grip(a: Beast, x: float, y: float, r: float, skin: Skin, arm: Sequence[Pt], rs: Sequence[float]) -> None:
    """네 발가락으로 여의주를 감싸 든 앞발. arm은 어깨, 팔꿈치, 손목"""
    ramp = skin.hide[1:]
    palm = (x + 3, y + r + 2.6)
    ex, ey = arm[1]
    a.tuft([(ex, ey), (ex + 5, ey), (ex + 10, ey - 2), (ex + 14, ey - 6)], 2.6)
    a.tuft([(ex, ey + 2), (ex + 5, ey + 4), (ex + 9, ey + 4), (ex + 13, ey + 1)], 2.4)
    for c, k in ((BRASS[1], 1.42), (FIRE[3], 1.22)):
        a.ell(x, y, r * k, r * k, [c])
    fore = (ex * 0.62 + arm[2][0] * 0.38, ey * 0.62 + arm[2][1] * 0.38 - 0.6)
    m = a.limb([arm[0], arm[1], fore, arm[2], palm], [rs[0], rs[1] - 0.4, rs[1] + 0.2, rs[2] - 0.3, 3], skin.hide, sep=INK, full=True)
    dapple(a, m, skin.hide, arm[0], rs[0])
    dapple(a, m, skin.hide, (fore[0], fore[1] - 1), 5.4)
    a._sep(ball(a, x, y, r, GLASS, [BRASS[2], FIRE[3], BRASS[3], FIRE[4]], 1), BRASS[1], True)
    a.stamp(x, y, [(-3, -4), (-4, -3), (-2, -4)], WHITE)
    a.limb([(palm[0] + 3, palm[1]), (x - 3, y + r + 1.6)], [3, 2.4], ramp, sep=INK, full=True)
    # 바깥 두 발가락은 구슬 옆을 감싸고 안쪽 두 발가락은 앞을 받친다
    for root, knuckle, tip, claw in (
        ((x + 5, y + r + 1), (x + r + 1.6, y + r * 0.6), (x + r + 1.4, y), (x + r - 1.6, y - 4)),
        ((x - 4, y + r + 1), (x - r - 0.6, y + r * 0.7), (x - r - 0.8, y + 0.8), (x - r + 1.6, y - 3)),
        ((x + 3.4, y + r + 1), (x + 3.8, y + r * 0.7), (x + 3.4, y + r * 0.46), (x + 2, y - 0.4)),
        ((x - 1.6, y + r + 1), (x - 2.2, y + r * 0.74), (x - 2.2, y + r * 0.52), (x - 1.6, y + 0.4)),
    ):
        a.limb([tip, ((tip[0] + claw[0]) / 2, (tip[1] + claw[1]) / 2 - 0.4), claw], [1.5, 1.2, 0.5], IV[2:], sep=P["lacquer"][0], full=True)
        a.limb([root, knuckle, tip], [2.1, 2.1, 1.7], ramp, sep=INK, full=True)


def dragon(f: int) -> Beast:
    a = Beast(FW, FH)
    sk = DRAGON_SKIN
    if f == 0:
        spine = [
            Knot(68, 42, 4, 9.2, (0, 1, 0.3)), Knot(82, 49, 2, 9.6, (-0.8, 0.7, 0.3)), Knot(84, 64, 0, 10.4, (-1, -0.1, 0.35)),
            Knot(76, 80, 0, 11.4, (-1, 0.1, 0.35)), Knot(81, 95, 0, 11.6, (-0.4, 1, 0.3)), Knot(96, 88, -3, 11, (0.5, 1, 0.3)),
            Knot(112, 78, -6, 10.8, (0, 1, 0.3)), Knot(128, 88, -8, 11, (-0.6, 1, 0.3)), Knot(142, 88, -10, 8.8, (0.4, 1, 0.3)),
            Knot(149, 73, -10, 6.6, (1, 0.2, 0.3)), Knot(143, 58, -10, 5, (0.9, -0.5, 0.3)), Knot(142, 46, -10, 3.2, (1, 0, 0.3)),
        ]
        leg(a, [(90, 96), (99, 107), (89, 117)], [6, 4, 3], sk, True)
        leg(a, [(134, 92), (143, 105), (136, 117)], [7, 4.4, 3], sk, True)
        flare_tail(a, 142, 47, 104, 24)
        t = Tube(a, spine[::-1])
        t.draw(sk, bias=0.02)
        t.ridge(0.08, t.near(149, 76, -10), 4, [5, 7, 8], sk.fin, 0.6)
        t.ridge(t.near(126, 86, -8), 0.8, 7, [7, 10, 9], sk.fin, 0.6)
        mane(a, t, 0.77, 0.97, 8, 17, 0.1)
        leg(a, [(122, 91), (129, 105), (118, 117)], [8.6, 5, 3.3], sk)
        grip(a, 34, 90, 8, sk, [(74, 83), (77, 101), (52, 104)], [7.8, 5.2, 3.6])
        head(a, 62, 43, 2, 8, sk, horned=True, eye="calm", sway=-1)
    else:
        # 등이 늘 위로 오도록 꺾이는 자리에서 몸을 비튼다
        turn: V3 = (0, 0, -1)
        spine = [
            Knot(60, 41, 4, 9.2, (0, 1, 0.3)), Knot(76, 47, 3, 9.8, (-0.3, 0.9, 0.3)), Knot(94, 43, 2, 10.6, (0.2, 1, 0.3)),
            Knot(113, 32, 0, 11, (0, 1, 0.3)), Knot(133, 37, -2, 11, (-0.8, 0.6, 0.2)), Knot(138, 54, -4, 10.8, turn),
            Knot(124, 66, -6, 10.4, (0.3, 1, 0)), Knot(106, 70, -8, 10, (0, 1, 0.3)), Knot(92, 80, -10, 8.8, (0.6, 0.6, -0.4)),
            Knot(92, 95, -12, 7.8, turn), Knot(106, 104, -12, 6.6, (0, 1, 0.1)), Knot(122, 103, -12, 5.4, (0, 1, 0.3)),
            Knot(131, 102, -12, 4.2, (0.1, 1, 0.3)), Knot(138, 102, -12, 3.2, (0, 1, 0.3)),
        ]
        cloud(a, 143, 13, 0.72)
        cloud(a, 27, 108, 0.95)
        flare_tail(a, 137, 102, 4, 18, 20)
        leg(a, [(98, 82), (76, 90), (67, 101)], [7, 4.4, 2.8], sk, True, 215)
        t = Tube(a, spine[::-1])
        t.draw(sk, bias=0.02)
        t.ridge(0.05, t.near(122, 60, -6), 12, [4, 6, 8, 7], sk.fin, 0.7)
        t.ridge(t.near(140, 42, -3), t.near(102, 34, 1), 6, [6, 9, 8], sk.fin, 0.7)
        mane(a, t, 0.79, 0.97, 8, 15, 0)
        leg(a, [(122, 66), (138, 72), (143, 80)], [7.6, 4.6, 2.8], sk, False, 300)
        grip(a, 34, 78, 7.6, sk, [(82, 54), (79, 74), (54, 88)], [7.4, 5, 3.4])
        head(a, 57, 41, 12, 16, sk, horned=True, eye="calm", sway=-3)
    a.outline()
    return a


# ---------------------------------------------------------------- 내보내기
def check(name: str, frames: Sequence[Cv], floors: Sequence[int | None]) -> None:
    """규격에 어긋나면 멈춘다. floors가 None이면 떠 있는 프레임"""
    for i, (f, floor) in enumerate(zip(frames, floors, strict=True)):
        a = np.array(f.im)
        at = f"{name} {i}번 프레임"
        assert set(np.unique(a[..., 3])) <= {0, 255}, f"{at}: 반투명 픽셀"
        assert not off_palette(f.im), f"{at}: 공용 색에 없는 색 {off_palette(f.im)}"
        body = (a[..., 3] > 0) & (a[..., :3] != rgba(INK)[:3]).any(-1)
        assert not (body[0].any() or body[-1].any() or body[:, 0].any() or body[:, -1].any()), f"{at}: 가장자리에서 잘림"
        low = int(np.nonzero(a[..., 3].any(1))[0].max())
        if floor is None:
            assert low <= FLOOR - 8, f"{at}: 떠 있어야 하는데 맨 아래가 y={low}"
        else:
            assert low == floor, f"{at}: 발바닥 y={low}, 기대 {floor}"


def tall(f: Cv, floor: int) -> int:
    return floor + 1 - int(np.nonzero(np.array(f.im)[..., 3].any(1))[0].min())


def export(name: str, frames: Sequence[Cv], ox: int, floors: Sequence[int | None], order: Sequence[str]) -> None:
    check(name, frames, floors)
    w, h = frames[0].w, frames[0].h
    im = sheet([list(frames)], w, h)
    assert im.size == (w * len(order), h), f"{name} 크기 {im.size}"
    floor = next(v for v in floors if v is not None)
    meta = {"fw": w, "fh": h, "ox": ox, "oy": floor + 1, "tall": tall(frames[0], floor), "rows": [{k: i for i, k in enumerate(order)}]}
    save(im, f"{name}.png", meta)


def main() -> None:
    export("boss_imugi", [imugi(i).cv for i in range(7)], 80, [FLOOR] * 7, ["idle", "breathe", "ready", "strike", "cast", "hurt", "tail"])
    export("boss_orb", [orb(i).outline().cv for i in range(6)], 24, [ORB_FLOOR] * 6, ["glow0", "glow1", "glow2", "glow3", "glow4", "crack"])
    export("boss_dragon", [dragon(i).cv for i in range(2)], 88, [FLOOR, None], ["idle", "fly"])


if __name__ == "__main__":
    main()
