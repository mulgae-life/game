"""보스 외엄니(늙은 멧돼지)와 서생원(갓 쓴 쥐).

실행: python3 tools/art/boss_beasts.py
결과: public/assets/boss_tusk.png/json(112x96, 7칸), boss_ratlord.png/json(96x96, 6칸 x 2줄)
모두 왼쪽을 본다. 발바닥 외곽선은 y=90.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from mob_kit import _L, Art, Pt, Ramp, spline
from pix import INK, PAL, off_palette, rgba, save, sheet

P = PAL
WHITE = "#ffffff"
IV, ROCK, HAIR, SKIN, DIRT, LEAF = P["ivory"], P["rock"], P["hair"], P["skin"], P["dirt"], P["leaf"]
RED, BRASS, PAPER = P["red"], P["brass"], P["paper"]
FLOOR = 89  # 발바닥의 마지막 칠. 외곽선이 y=90에 놓인다

Fur = tuple[float, float, float, float]
# (흐르는 각도, 길이, 반폭, 간격, 그늘이 지는 비율, 씨앗)
Coat = tuple[float | Callable[[float, float], float], float, float, float, float, int]


def _hash(a: np.ndarray, b: np.ndarray, seed: int) -> np.ndarray:
    """정수 격자마다 0~1의 고정된 값"""
    v = np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453
    return v - np.floor(v)


def _clump(mask: np.ndarray, idx: np.ndarray, turns: int = 2) -> np.ndarray:
    """잔 얼룩을 없애고 명암을 덩어리로 모은다. 같은 색 이웃이 적은 픽셀은 이웃의 다수를 따른다"""
    n = int(idx.max()) + 1
    for _ in range(turns):
        cnt = []
        for c in range(n):
            on = np.pad((mask & (idx == c)).astype(int), 1)
            cnt.append(sum(np.roll(on, (j, i), (0, 1)) for j in (-1, 0, 1) for i in (-1, 0, 1) if i or j)[1:-1, 1:-1])
        c3 = np.array(cnt)
        own = np.take_along_axis(c3, idx[None], 0)[0]
        idx = np.where(mask & (own < 3), c3.argmax(0), idx)
    return idx


class Beast(Art):
    """여러 덩어리를 한 몸으로 이어 명암을 넣는 그리기 도구"""

    def tufts(self, fur: Fur) -> np.ndarray:
        """털 결. fur=(흐르는 각도, 길이, 굵기, 세기). 결을 따라 뾰족해지는 값(-세기~세기)"""
        ang, ln, wd, amp = fur
        t = math.radians(ang) + self.ang
        ox, oy = self.at(*self.piv)
        dx, dy = self.xx - ox, self.yy - oy
        u = dx * math.cos(t) + dy * math.sin(t)
        v = -dx * math.sin(t) + dy * math.cos(t)
        row = np.floor(v / wd)
        s = u / ln + _hash(row, row * 0, 3)
        col = np.floor(s)
        f = s - col
        side = np.abs(v / wd - row - 0.5) * 2
        return amp * (1.0 - 1.5 * f - 0.5 * side + (_hash(row, col, 7) - 0.5) * 0.9)

    def coat(self, mask: np.ndarray, idx: np.ndarray, c: Coat) -> np.ndarray:
        """털 뭉치. 뿌리의 명암을 결 방향으로 끌어내려 명암 경계를 털끝 모양으로 만든다"""
        flow, ln, wd, step, edge, seed = c
        n = int(max(self.w, self.h) / step) + 2
        roots = []
        for j in range(-2, n):
            for i in range(-2, n):
                k = np.array([float(i)]), np.array([float(j)])
                r = [float(_hash(*k, seed + t)[0]) for t in range(4)]
                x, y = (i + (j % 2) * 0.5 + (r[0] - 0.5) * 0.7) * step, (j + (r[1] - 0.5) * 0.7) * step
                gx, gy = self.ip(x, y)
                if 0 <= gx < self.w and 0 <= gy < self.h and mask[gy, gx]:
                    roots.append((gy, gx, x, y, r[2], r[3]))
        out = idx.copy()
        for gy, gx, x, y, r2, r3 in sorted(roots, reverse=True):
            t = math.radians(flow(x, y) if callable(flow) else flow)
            size = 0.75 + 0.5 * r2
            dx, dy = math.cos(t) * ln * size, math.sin(t) * ln * size
            px, py = -math.sin(t) * wd, math.cos(t) * wd
            tone = int(idx[gy, gx])
            m = self.poly_mask([(x + px, y + py), (x - px, y - py), (x + dx, y + dy)]) & mask
            if r3 < edge and tone > 0:
                low = self.poly_mask([(x + px * 2, y + py * 2), (x, y), (x + dx * 1.15, y + dy * 1.15)]) & mask & ~m
                out[low & (out >= tone)] = tone - 1
            out[m] = tone
        return self._tidy(mask, out)

    def mass(
        self,
        parts: Sequence[tuple],
        ramp: Ramp,
        sep: str | None = None,
        full: bool = False,
        bias: float = 0,
        fur: Fur | None = None,
        blend: float = 0.22,
        coat: "Coat | None" = None,
        clip: np.ndarray | None = None,
        shade: Callable[[np.ndarray, np.ndarray], np.ndarray] | None = None,
    ) -> np.ndarray:
        """parts: ('e', cx, cy, rx, ry, 회전, 높이) 또는 ('l', 점들, 반지름들, 높이)"""
        hs, ns = [], []
        mask = np.zeros((self.h, self.w), bool)
        for p in parts:
            if p[0] == "e":
                _, cx, cy, rx, ry, rot, z = p
                x0, y0 = self.at(cx, cy)
                a = math.radians(rot) + self.ang
                dx, dy = self.xx - x0, self.yy - y0
                u = (dx * math.cos(a) + dy * math.sin(a)) / rx
                v = (-dx * math.sin(a) + dy * math.cos(a)) / ry
                k = np.hypot(u, v)
                nx = u * math.cos(a) - v * math.sin(a)
                ny = u * math.sin(a) + v * math.cos(a)
                r: np.ndarray | float = min(rx, ry)
            else:
                _, pts, radii, z = p
                s = spline([(*self.at(*q), rr) for q, rr in zip(pts, radii, strict=True)])
                rr = np.maximum(s[:, 2], 0.55)
                dx = self.xx[..., None] - s[:, 0]
                dy = self.yy[..., None] - s[:, 1]
                kk = np.hypot(dx, dy) / rr
                j = kk.argmin(-1)
                r = rr[j]
                k = np.take_along_axis(kk, j[..., None], -1)[..., 0]
                nx = np.take_along_axis(dx, j[..., None], -1)[..., 0] / r
                ny = np.take_along_axis(dy, j[..., None], -1)[..., 0] / r
            m = k <= 1.0
            mask |= m
            nz = np.sqrt(np.clip(1 - k**2, 0, 1))
            hs.append(np.where(m, z + r * nz, -1e3))
            ns.append((nx, ny, nz))
        if clip is not None:
            mask &= clip
        top = np.max(hs, axis=0)
        w = [np.exp(np.clip((h - top) * blend, -60, 0)) * (h > -999) for h in hs]
        nx, ny, nz = (sum(wi * n[i] for wi, n in zip(w, ns)) for i in range(3))
        ln = np.sqrt(nx**2 + ny**2 + nz**2)
        ln = np.where(ln == 0, 1, ln)
        lum = (nx * _L[0] + ny * _L[1] + nz * _L[2]) / ln + bias
        if fur:
            lum = lum + self.tufts(fur)
        if shade:
            lum = lum + shade(self.xx, self.yy)
        self._sep(mask, sep, full)
        idx = _clump(mask, self._tidy(mask, self._tone(lum, len(ramp), 0)))
        self._put(mask, self.coat(mask, idx, coat) if coat else idx, ramp)
        return mask

    def fill(self, m: np.ndarray, c: str) -> None:
        self._put(m, np.zeros(m.shape, int), [c])

    def spikes(self, pts: Sequence[tuple[float, float, float, float, float]], c: str, shade: str, sep: str | None = None) -> None:
        """털 뭉치. (뿌리 x, y, 끝 방향 dx, dy, 반폭). 오른쪽 면은 한 단계 어둡다"""
        for x, y, dx, dy, w in pts:
            ln = math.hypot(dx, dy) or 1
            px, py = -dy / ln * w, dx / ln * w
            if px > 0:
                px, py = -px, -py
            self.poly([(x + px, y + py), (x - px, y - py), (x + dx, y + dy)], shade, sep=sep)
            self.poly([(x + px, y + py), (x - px * 0.2, y - py * 0.2), (x + dx, y + dy)], c)


# ---------------------------------------------------------------- 외엄니
BOAR = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
BOAR_LIT = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
BOAR_FAR = [ROCK[0], DIRT[0], DIRT[1]]
GREY = [ROCK[2], ROCK[4], ROCK[5], IV[2]]
HOOF = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]


def hoof(a: Beast, x: float, y: float, far: bool = False, ang: float = 0) -> None:
    """갈라진 발굽. x, y는 발목 아래 가운데"""
    keep = (a.ang, a.piv, a.off)
    if ang:
        a.pose(ang, (x, y))
    a.poly([(x - 4, y - 1), (x + 4, y - 1), (x + 4, y + 4), (x - 6, y + 4), (x - 6, y + 2)], HOOF[1 if far else 2])
    if not far:
        a.poly([(x + 1, y), (x + 4, y), (x + 4, y + 4), (x + 1, y + 4)], HOOF[1])
        a.line([(x - 4, y), (x - 1, y)], HOOF[3])
        a.line([(x - 5, y + 1), (x - 3, y + 1)], HOOF[3])
    a.line([(x - 1, y + 1), (x - 2, y + 4)], INK)
    a.ang, a.piv, a.off = keep


def boar_leg(a: Beast, pts: Sequence[Pt], r: Sequence[float], far: bool = False, ang: float = 0) -> None:
    ramp = BOAR_FAR if far else BOAR
    a.mass([("l", pts, r, 0)], ramp, sep=INK if far else DIRT[0], coat=(78, 6, 1.3, 4, 0.2, 5), bias=-0.05)
    x, y = pts[-1]
    a.spikes([(x + 2.4, y - 1.5, 3.4, 3.4, 1.5)], ramp[1], ramp[0])
    hoof(a, x, y + 1, far, ang)


def moss(a: Beast, body: np.ndarray, spans: Sequence[tuple[float, float, float]], seed: int) -> None:
    """등에 얹힌 이끼. spans는 (시작 x, 끝 x, 두께). 몸 윗선을 따라 덮는다"""
    top = np.where(body.any(0), body.argmax(0), 999)
    m = np.zeros_like(body)
    ox = a.at(*a.piv)[0] - a.piv[0]
    for x0, x1, d in spans:
        for x in range(a.w):
            u = (x - ox - x0) / (x1 - x0)
            if not 0 <= u <= 1 or top[x] == 999:
                continue
            e = math.sqrt(max(0.0, 1 - (2 * u - 1) ** 2))
            drip = 0.62 + 0.38 * math.sin((x - ox) * 1.25 + seed) * math.cos((x - ox) * 0.47 + seed)
            dep = d * e * drip
            lift = 1 + (1 if e > 0.55 and math.sin((x - ox) * 0.9 + seed) > -0.2 else 0)
            m[max(0, int(top[x] - lift)) : int(top[x] + dep) + 1, x] = True
    a._sep(m, DIRT[0], False)
    up = np.zeros_like(m, int)
    run = np.zeros(a.w, int)
    for y in range(a.h):
        run = np.where(m[y], run + 1, 0)
        up[y] = run
    gx, gy = np.floor((a.xx - ox) / 2.0), np.floor(a.yy / 2.0)
    n = _hash(gx, gy, seed)
    idx = np.where(up <= 2, 4, np.where(up <= 4, 3, 2))
    idx = idx - (n < 0.34).astype(int)
    low = m & ~np.roll(m, -2, 0)
    idx = np.where(low, 1, idx)
    a._put(m, a._tidy(m, np.clip(idx, 0, 4)), LEAF)


def arrow(a: Beast, x: float, y: float, ang: float, ln: float, whole: bool) -> None:
    """박힌 화살. whole이 아니면 깃 없이 부러져 있다"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    q = lambda t, o=0.0: (x + c * t - s * o, y + s * t + c * o)
    a.poly([q(-2, -1), q(ln, -1), q(ln, 1), q(-2, 1)], DIRT[2], sep=INK, full=True)
    a.line([q(0, -0.6), q(ln, -0.6)], PAPER[2])
    if whole:
        for o, c1, c2 in ((-1, RED[3], RED[2]), (1, RED[2], RED[1])):
            a.poly([q(ln - 9, o), q(ln - 6, o * 4), q(ln + 1, o * 4), q(ln - 1, o)], c1)
            a.line([q(ln - 5, o * 3), q(ln - 6, o)], c2)
            a.line([q(ln - 2, o * 3), q(ln - 3, o)], c2)
    else:
        a.px([q(ln + 1, -1), q(ln + 2, -1), q(ln + 1, 1)], PAPER[3])


def boar_eye(a: Beast, x: float, y: float, eye: str) -> None:
    """o 노려봄, x 질끈 감음, s 빙글빙글"""
    if eye == "o":
        a.stamp(x, y, [(-3, 1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 1), (2, 2), (-3, 2), (-2, 3), (-1, 3), (0, 3), (1, 3)], INK)
        a.stamp(x, y, [(-2, 1), (0, 1), (1, 1), (-2, 2), (0, 2), (1, 2)], BRASS[2])
        a.stamp(x, y, [(-1, 1), (-1, 2)], INK)
        a.stamp(x, y, [(0, 1), (-2, 1)], BRASS[3])
        a.stamp(x, y, [(-1, 4), (0, 4), (1, 4)], DIRT[0])
    elif eye == "x":
        a.stamp(x, y, [(-4, -1), (-3, -1), (-3, 0), (-2, 0), (-1, 0), (-1, 1), (0, 1), (1, 1), (0, 2), (1, 2), (2, 2), (-1, 3), (0, 3), (-1, 4), (-2, 4), (-3, 4), (-3, 5), (-4, 5)], INK)
        a.stamp(x, y, [(4, 1), (5, 0), (4, 3), (5, 4)], DIRT[0])
    else:
        bx, by = a.ip(x, y)
        a.cv.grid(
            bx - 5, by - 3,
            ["..kkkkk..", ".kwwwwwk.", "kwkkkkwwk", "kwkwwwkwk", "kwkwkwkwk", "kwkwkkkwk", "kwwkwwwwk", ".kwwwwwk.", "..kkkkk.."],
            {"k": INK, "w": IV[3]},
        )


STUMP = [
    "k.k..k.....",
    "wkwkkwk....",
    "wdwdwwk....",
    "wwdwwyk....",
    "wwwwwyykk..",
    "kwwwwwwyykk",
    ".kywwwwwwyk",
    "..kkyyyyydk",
    "....kkkkkk.",
]
STUMP_C = {"k": INK, "w": PAPER[3], "y": PAPER[1], "d": DIRT[1]}


def boar_head(a: Beast, gape: float = 0, eye: str = "o", stuck: bool = False, ear: float = 0) -> None:
    """머리. 고정 좌표에 그리고 자세 변환으로 옮긴다. gape는 턱이 벌어진 각도, ear는 귀가 뒤로 눕는 정도"""
    ca, sa = math.cos(math.radians(gape)), math.sin(math.radians(gape))

    def jaw(x: float, y: float) -> Pt:
        """턱관절(37, 62)을 축으로 내린 점"""
        dx, dy = x - 37, y - 62
        return 37 + ca * dx + sa * dy, 62 - sa * dx + ca * dy

    # 먼 귀
    a.mass([("l", [(32, 41), (30 + ear * 0.6, 34), (31 + ear, 28 + ear * 0.3)], [4, 3.2, 0.8], 0)], BOAR_FAR, sep=INK, full=True)
    # 아래턱과 입속
    a.mass([("l", [(39, 63), jaw(26, 69), jaw(12, 69.4)], [9, 4.8, 3], 0)], BOAR[:3], sep=INK, full=True, bias=-0.1)
    if gape:
        a.poly([(38, 58), (10, 65), jaw(9.6, 67), jaw(18, 68), jaw(30, 67)], RED[0], sep=INK, full=True)
    if gape > 12:
        a.mass([("l", [jaw(31, 64), jaw(22, 64.6), jaw(14, 63.4)], [2.4, 2.4, 1.6], 0)], [RED[1], RED[2], P["rose"][1]])
        for x in (11, 15):
            a.poly([jaw(x, 68), jaw(x + 2.6, 68), jaw(x + 1, 63.6)], IV[3])
    # 목덜미 털
    a.spikes([(50, 45, 9, 5, 4), (51, 51, 8, 9, 4), (47, 59, 7, 10, 4)], DIRT[1], DIRT[0])
    # 머리통과 주둥이
    head = a.mass(
        [
            ("e", 37, 50, 15, 15, 0, 2),
            ("l", [(33, 53), (21, 59.5), (9, 63.5)], [12, 8.2, 6.4], 2),
            ("e", 38, 60, 11, 10, 0, 4),
            ("e", 28, 47.5, 8, 5, -24, 9),
        ],
        BOAR_LIT, sep=DIRT[0], full=True, coat=(lambda x, y: -8 if x < 24 else 34, 7, 1.4, 4.2, 0.22, 11), bias=-0.12,
    )
    # 코
    a.mass([("e", 5.8, 63.5, 3.4, 6.8, -16, 0)], [SKIN[0], SKIN[1], SKIN[2]], sep=INK, full=True)
    a.stamp(5, 61, [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)], INK)
    a.stamp(6, 66, [(0, 0), (1, 0), (1, 1)], INK)
    # 콧등 주름
    for x, y, n in ((11, 57.6, 4), (14, 56.6, 5)):
        a.line([(x, y), (x + 1, y + n)], DIRT[1], head)
    if gape > 12:
        for x in (12, 16):
            a.poly([(x, 68.6), (x + 2.6, 68), (x + 1.6, 72)], IV[3])
    a.line([(11, 69.6), (22, 68), (30, 64), (33, 60)] if gape < 13 else [(11, 69.6), (22, 68), (30, 67), (34, 70)], INK)
    # 부러진 먼 엄니. 엄니는 아래턱에 달려 있어 입을 벌리면 함께 내려간다
    if not stuck:
        x, y = jaw(8, 70)
        a.grid(x - 6, y - 4, STUMP, STUMP_C)
    # 볼수염: 귀밑에서 턱끝까지 한 줄로 이어진다
    back = [(52, 52, 6, 7, 3), (50, 57, 6, 9, 3.2), (46, 62, 5, 10, 3.2), (41, 66, 3, 10, 3.2), (35, 68, 1, 9, 3)]
    a.spikes(back, GREY[1], GREY[0], sep=DIRT[0])
    a.spikes([(x - 3, y - 1.6, dx * 0.9, dy * 0.8, w * 0.9) for x, y, dx, dy, w in back], GREY[2], GREY[1])
    # 가까운 엄니. 울부짖을 때는 앞으로 기울어 입속이 보인다
    fw = 7 if gape > 12 else 0
    t = [jaw(28, 66.4), jaw(20.4, 69.4), jaw(15.4 - fw * 0.5, 61), jaw(17 - fw, 47 + fw * 0.7)] if not stuck else [(28, 65), (21, 65), (14, 70), (9, 80)]
    a.mass([("l", t, [3.4, 3.7, 2.9, 0.7], 0)], IV, sep=INK, full=True, bias=0.12)
    a.line([jaw(26.4, 64), jaw(27, 68)], PAPER[0])
    a.line([jaw(23.6, 66), jaw(24, 71)], PAPER[0])
    # 가까운 귀
    a.mass([("l", [(46, 42), (48 + ear * 0.6, 35 + ear * 0.2), (53 + ear, 28.6 + ear * 0.6)], [4.4, 4.2, 0.7], 0)], BOAR, sep=INK, full=True, bias=-0.05)
    a.mass([("l", [(46.4, 41), (48.4 + ear * 0.6, 35.6 + ear * 0.2), (51.4 + ear, 31.6 + ear * 0.6)], [1.8, 1.8, 0.6], 0)], [SKIN[0], SKIN[1]])
    # 찢긴 자국
    a.poly([(54 + ear * 0.8, 34 + ear * 0.6), (50.6 + ear * 0.7, 35 + ear * 0.4), (53 + ear * 0.7, 37 + ear * 0.6)], DIRT[0])
    # 눈과 센 눈썹
    boar_eye(a, 28, 51, eye)
    if eye == "o":
        roar = 4 if gape > 12 else 0
        a.spikes([(27 + roar * 0.4, 48 - roar * 0.5, -7, 3.6 + roar, 2), (31, 47 - roar * 0.5, -7, 5.4 + roar, 2.4), (35, 46.6 - roar * 0.5, -5, 5.4 + roar, 2.4)], GREY[2], GREY[1], sep=DIRT[0])
    else:
        a.spikes([(27, 45, -7, 0.6, 2), (31, 44.6, -6, 1.4, 2.2), (35, 45, -5, 2.4, 2.2)], GREY[2], GREY[1], sep=DIRT[0])


def cloud(a: Beast, pts: Sequence[tuple[float, float, float]], ramp: Ramp) -> None:
    """김과 흙먼지. 둥근 덩이를 겹쳐 한 뭉치로 만든다. 외곽선을 두른 뒤에 얹는다"""
    for x, y, r in pts:
        a.mass([("e", x, y, r, r, 0, 0)], ramp, bias=0.12)


def clods(a: Beast, pts: Sequence[tuple[int, int, int]]) -> None:
    """튀는 흙덩이. (x, y, 크기)"""
    for x, y, n in pts:
        a.poly([(x, y), (x + n, y), (x + n, y + n), (x, y + n)], DIRT[1])
        a.px([(x, y), (x + 1, y)], DIRT[3])


# 다리는 (엉덩이·무릎·발목 점, 발굽 각도). 머리와 몸은 (각도, 옮김)
BOAR_POSE: list[dict] = [
    dict(ff=([(41, 62), (38, 74), (35, 84)], 0), fh=([(81, 62), (82, 74), (77, 84)], 0), nf=([(51, 60), (51, 73), (48, 84)], 0), nh=([(88, 60), (95, 74), (91, 84)], 0)),
    dict(body=(0, (0, 1)), head=(0, (0, 2)), ff=([(41, 63), (38, 74), (35, 84)], 0), fh=([(81, 63), (82, 74), (77, 84)], 0), nf=([(51, 61), (51, 73), (48, 84)], 0), nh=([(88, 61), (95, 74), (91, 84)], 0)),
    dict(body=(-3, (2, 1)), head=(-10, (10, 4)), ff=([(44, 63), (39, 74), (37, 84)], 0), fh=([(82, 62), (85, 74), (80, 84)], 0), nf=([(55, 61), (54, 74), (64, 80)], -38), nh=([(89, 60), (97, 74), (94, 84)], 0), ear=5),
    dict(body=(-4, (-3, -2)), head=(-14, (-4, -4)), ff=([(44, 62), (53, 72), (62, 75)], -60), fh=([(80, 60), (82, 72), (88, 81)], -30), nf=([(48, 60), (37, 73), (27, 82.4)], 24), nh=([(85, 57), (95, 69), (104, 77)], -42), ear=10, gape=7, wind=1),
    dict(body=(5, (2, 0)), head=(30, (8, 0)), ff=([(42, 60), (36, 73), (32, 84)], 0), fh=([(83, 62), (85, 74), (80, 84)], 0), nf=([(52, 58), (51, 72), (47, 84)], 0), nh=([(89, 60), (97, 74), (93, 84)], 0), gape=46),
    dict(body=(7, (3, 0)), head=(17, (10, -3)), ff=([(44, 60), (35, 69), (27, 72)], 25), fh=([(83, 62), (86, 74), (82, 84)], 0), nf=([(54, 58), (55, 72), (53, 84)], 0), nh=([(89, 60), (98, 74), (95, 84)], 0), ear=6, gape=12, eye="x"),
    dict(body=(-12, (0, 0)), head=(-26, (3, 3)), ff=([(45, 68), (39, 76), (33, 84)], 0), fh=([(83, 58), (92, 68), (102, 70)], -60), nf=([(53, 64), (62, 75), (60, 84)], 0), nh=([(88, 58), (95, 73), (91, 84)], 0), ear=3, eye="s", stuck=True),
]
# 갈기 한 올마다 (뿌리 x, y, 높이)
RIDGE = ((35, 31, 8), (39, 26, 10), (44, 22, 12), (49, 19, 13), (54, 17.6, 13), (59, 17.4, 12), (64, 18.6, 10), (69, 21, 7))


def boar(f: int) -> Beast:
    a = Beast(112, 96)
    q = BOAR_POSE[f]
    bang, boff = q.get("body", (0, (0, 0)))
    hang, hoff = q.get("head", (0, (0, 0)))
    wind = q.get("wind", 0)
    boar_leg(a, *q["ff"][:1], [8, 5, 3.6], True, q["ff"][1])
    boar_leg(a, *q["fh"][:1], [9, 4.6, 3.4], True, q["fh"][1])

    def on_body() -> None:
        a.pose(bang, (70, 56), boff)

    on_body()
    # 꼬리
    if f in (3, 6):
        a.limb([(98, 44), (102, 38), (101, 31)], [2, 1.3, 1], BOAR[:2])
        a.spikes([(101, 32, 2 + wind * 3, -7, 2)], HAIR[2], HAIR[1])
    else:
        tx = 106 - boff[0]
        a.limb([(97, 45), (103, 45), (tx, 50), (tx - 0.6, 57)], [2, 1.5, 1.3, 1], BOAR[:2])
        a.spikes([(tx - 0.6, 57, 0.6, 8, 2)], HAIR[3], HAIR[2])
    body = a.mass(
        [
            ("e", 57, 42, 24, 26, -8, 4),
            ("e", 48, 55, 18, 20, 0, 6),
            ("e", 70, 50, 24, 21, 0, 0),
            ("e", 87, 54, 15, 20, 8, 5),
        ],
        BOAR_LIT, sep=INK, full=True, coat=(lambda x, y: 62 - 0.35 * (x - 50), 9, 1.7, 5, 0.3, 21), bias=-0.12, blend=0.16,
    )
    a.spikes([(x, 67.5, 5, 6, 2.6) for x in (56, 62, 68, 74)], DIRT[1], DIRT[0])
    # 갈기: 뒷줄과 앞줄. 달릴 때는 뒤로 눕는다
    lean = lambda x, n: ((x - 48) * 0.28 + wind * n * 0.8, -n * (1 - 0.3 * wind))
    a.spikes([(x + 3, y + 1, lean(x, n)[0] + 1, lean(x, n)[1], 3) for x, y, n in RIDGE[1:-1]], HAIR[2], HAIR[1])
    a.mass([("l", [(34, 35), (40, 29), (50, 23), (60, 22), (69, 25)], [2.4, 3.6, 4.6, 4.4, 2.4], 0)], HAIR[1:], bias=-0.1)
    a.spikes([(x + 1, y + 7, 5, 6 + n * 0.3, 3) for x, y, n in RIDGE[2:]], HAIR[2], HAIR[1])
    a.spikes([(x, y + 3, lean(x, n)[0] - 1 + wind * 2, lean(x, n)[1], 3) for x, y, n in RIDGE], HAIR[3], HAIR[2])
    a.spikes([(37, 39, -5, -4, 3)], HAIR[3], HAIR[2])
    # 어깨 털 뭉치
    a.spikes([(60, 38, 7, 8, 3), (65, 46, 6, 9, 3), (64, 55, 5, 9, 3)], DIRT[2], DIRT[1])
    a.spikes([(56, 34, 6, 7, 2.6), (59, 46, 6, 8, 2.6)], DIRT[3], DIRT[2])
    moss(a, body, [(79, 90, 9), (83, 102, 10)], 2)
    arrow(a, 74, 28, -54 + 14 * wind, 21, True)
    arrow(a, 89, 36, -75, 9, False)
    # 옛 상처
    for dx in (0, 4):
        a.line([(84 + dx, 56), (88 + dx, 63)], SKIN[1], body)
        a.line([(85 + dx, 56), (89 + dx, 63)], DIRT[0], body)
    a.pose()
    boar_leg(a, *q["nh"][:1], [14, 5.4, 3.8], False, q["nh"][1])
    boar_leg(a, *q["nf"][:1], [11, 6, 4.2], False, q["nf"][1])
    a.pose(hang, (46, 50), hoff)
    boar_head(a, q.get("gape", 0), q.get("eye", "o"), q.get("stuck", False), q.get("ear", 0))
    a.pose()
    if f == 2:
        clods(a, [(74, 76, 2), (77, 71, 2), (71, 72, 1), (73, 86, 2)])
    if f == 6:
        # 땅에 박힌 엄니와 솟은 흙
        a.fill(a._alpha() & (a.yy > FLOOR), INK)
        a._put(a.yy > FLOOR, np.zeros(a.yy.shape, int), [None])
        a.mass([("e", 16, 90, 14, 8, 0, 0), ("e", 28, 91, 12, 6, 0, 0), ("e", 8, 90, 7, 5, 0, 0)], DIRT[:4], sep=INK, full=True, clip=a.yy <= FLOOR, fur=(60, 5, 3, 0.2))
        for q0 in ([(12, 83), (9, 86), (5, 86)], [(24, 86), (29, 84), (33, 87)], [(17, 85), (18, 88)]):
            a.line(q0, DIRT[0])
        clods(a, [(4, 74, 2), (9, 68, 2), (2, 81, 1), (36, 80, 2)])
    if f == 3:
        clods(a, [(107, 66, 2), (101, 62, 1), (72, 80, 1), (90, 74, 2)])
    a.outline()
    if f == 2:
        cloud(a, [(12, 74, 1.4), (9.4, 76, 2.2), (6.4, 79, 3), (4.6, 84, 3.6), (9.4, 85.6, 2.6)], [IV[1], IV[2], IV[3]])
    if f == 3:
        cloud(a, [(106, 86, 3), (100, 84, 3.8), (94, 86, 2.6), (62, 87, 2.2), (67, 85.4, 3.4), (74, 84, 4.6), (80, 86.6, 2.6)], [DIRT[2], DIRT[4], DIRT[5]])
    if f == 6:
        for x, y in ((11, 41), (21, 29), (5, 54)):
            star(a, x, y)
    return a


def star(a: Beast, x: int, y: int) -> None:
    """머리 위를 도는 별"""
    a.cv.grid(x - 3, y - 3, ["...k...", "..kyk..", ".kywyk.", "kywwyyk", ".kyyyk.", "..kyk..", "...k..."], {"k": INK, "y": BRASS[2], "w": BRASS[3]})


# ---------------------------------------------------------------- 서생원
RFUR = [ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
RLIT = [ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
PINK = [SKIN[0], SKIN[1], SKIN[2], SKIN[3]]
ROBE = [IV[0], IV[1], IV[2], IV[3]]
ROBE_FAR = [IV[0], IV[0], IV[1], IV[2]]
GAT = [HAIR[0], HAIR[1], HAIR[2]]


def foot(a: Beast, x: float, y: float = 86, ang: float = 0) -> None:
    """분홍 맨발. x는 발목"""
    keep = (a.ang, a.piv, a.off)
    if ang:
        a.pose(ang, (x, y))
    a.mass([("l", [(x + 3, y), (x - 3, y + 1), (x - 9, y + 1.6)], [3, 2.6, 1.8], 0)], PINK[:3], sep=INK, full=True)
    for i in (0, 3, 6):
        a.line([(x - 10 + i, y + 1), (x - 10 + i, y + 3)], PINK[0])
        a.px([(x - 11 + i, y + 3)], IV[3])
    a.ang, a.piv, a.off = keep


def paw(a: Beast, x: float, y: float, d: Sequence[Pt], claw: float = 0) -> None:
    """손. d는 손가락 끝의 방향들. claw가 있으면 손톱이 그만큼 길다"""
    a.mass([("e", x, y, 3, 2.8, 0, 0)], PINK, sep=INK, full=True)
    for i, j in d:
        a.limb([(x, y), (x + i, y + j)], [1.2, 1], PINK[1:], sep=PINK[0])
        if claw:
            n = math.hypot(i, j)
            a.line([(x + i * (1 + 1 / n), y + j * (1 + 1 / n)), (x + i * (1 + claw / n), y + j * (1 + claw / n))], IV[3])


def sleeve(a: Beast, sh: Pt, el: Pt, wr: Pt, bag: float, swing: float = 0, ramp: Ramp = ROBE) -> None:
    """넓은 도포 소매. bag은 늘어진 깊이, swing은 늘어진 끝이 밀리는 정도"""
    mx, my = (el[0] + wr[0]) / 2, (el[1] + wr[1]) / 2
    m = a.mass(
        [
            ("l", [sh, el, wr], [6.4, 6.6, 4.4], 3),
            ("l", [el, (mx + swing * 0.6, my + bag * 0.75), (wr[0] + swing + 1.4, wr[1] + bag)], [5.6, 5, 2.6], 0),
            ("l", [wr, (wr[0] + swing + 1.4, wr[1] + bag)], [3.6, 2.6], 0),
        ],
        ramp, sep=INK, full=True, bias=0.06,
    )
    # 늘어진 주름
    a.line([(el[0], el[1] + 3), (mx + swing * 0.4, my + bag * 0.5), (wr[0] + swing + 3, wr[1] + bag * 0.9)], ramp[1], m)
    a.line([(el[0] + 2, el[1] - 2), (mx + 1, my + 2)], ramp[1], m)
    # 소매 입구
    dx = -1 if wr[0] <= el[0] else 1
    a.line([(wr[0] + dx * 3, wr[1] - 1), (wr[0] + swing + dx * 0.6, wr[1] + bag)], ramp[0], m)


def gat(a: Beast, x: float, y: float, ang: float = 0) -> None:
    """갓. x, y는 양태 가운데"""
    a.pose(ang, (x, y))
    brim = a.poly_mask([(x + 25.4 * math.cos(t), y + 4.6 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)])
    a._sep(brim, INK, True)
    a.fill(brim, HAIR[1])
    a.fill(brim & ((np.floor(a.xx) + np.floor(a.yy) * 2) % 4 == 0), HAIR[2])
    a.line([(x - 24, y + 1), (x - 16, y + 3.2), (x - 4, y + 4.2), (x + 6, y + 4.2)], HAIR[3], brim)
    a.line([(x + 7, y + 4.2), (x + 18, y + 2.8)], HAIR[2], brim)
    top = y - 15
    cr = a.poly_mask([(x - 9, y), (x - 6.6, top), (x + 6.6, top), (x + 9, y), (x + 5, y + 1.6), (x - 5, y + 1.6)])
    a._sep(cr, INK, True)
    q = a.at(x, y)
    u = ((a.xx - q[0]) * math.cos(a.ang) + (a.yy - q[1]) * math.sin(a.ang)) / 8.4
    a._put(cr, np.where(u < -0.7, 1, np.where(u < -0.42, 2, np.where(u < 0.36, 1, 0))), GAT)
    a.line([(x - 4.4, top + 2), (x - 5.4, y - 2)], HAIR[3], cr)
    a.ell(x, top, 6.4, 1.7, [HAIR[1], HAIR[2]], sep=INK, full=True)
    a.line([(x - 9, y - 1), (x - 4, y + 0.8), (x + 4, y + 0.8), (x + 9, y - 1)], INK, cr)
    a.pose()


def gat_back(a: Beast, x: float, y: float, ang: float) -> None:
    """벗겨져 갓끈으로 등에 매달린 갓. 윗면이 뒤를 보고, 양태 한쪽이 찢겼다"""
    a.pose(ang, (x, y))
    t = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    brim = a.poly_mask([(x + 21 * math.cos(k), y + 10 * math.sin(k)) for k in t])
    brim &= ~a.poly_mask([(x + 24, y - 1), (x + 12, y + 2), (x + 17, y + 11), (x + 24, y + 11)])
    a._sep(brim, INK, True)
    a.fill(brim, HAIR[1])
    a.fill(brim & ((np.floor(a.xx) + np.floor(a.yy) * 2) % 4 == 0), HAIR[2])
    rim = brim & ~a.poly_mask([(x + 19.6 * math.cos(k), y + 1 + 9.4 * math.sin(k)) for k in t])
    a.fill(rim, HAIR[3])
    cr = a.poly_mask([(x - 8, y), (x - 6, y - 12), (x + 6, y - 12), (x + 8, y), (x + 5, y + 2.6), (x - 5, y + 2.6)])
    a._sep(cr, INK, True)
    u = ((a.xx - a.at(x, y)[0]) * math.cos(a.ang) + (a.yy - a.at(x, y)[1]) * math.sin(a.ang)) / 8
    a._put(cr, np.where(u < -0.7, 1, np.where(u < -0.35, 2, np.where(u < 0.3, 1, 0))), GAT)
    a.ell(x, y - 12, 6, 2.6, [HAIR[1], HAIR[2]], sep=INK, full=True)
    a.pose()


def fan(a: Beast, x: float, y: float, d0: float, d1: float, r: float) -> None:
    """합죽선. d0~d1은 벌어진 각도(왼쪽이 180, 위가 270)"""
    pt = lambda d, k: (x + math.cos(math.radians(d)) * k, y + math.sin(math.radians(d)) * k)
    LQ = P["lacquer"]
    if d1 - d0 < 20:
        c, s = math.cos(math.radians(d0)), math.sin(math.radians(d0))
        q = lambda k, o: (x + c * k - s * o, y + s * k + c * o)
        a.poly([q(-3, -1.4), q(r, -3.4), q(r, 3.4), q(-3, 1.4)], LQ[2], sep=INK, full=True)
        a.poly([q(r * 0.4, -0.8), q(r + 1.4, -2), q(r + 0.4, 0), q(r + 1.4, 2), q(r * 0.4, 0.8)], PAPER[3])
        a.line([q(r * 0.5, 0), q(r, 0)], PAPER[0])
        a.line([q(-2, -1.2), q(r - 1, -3)], LQ[4])
        return
    m = a.poly([(x, y), *(pt(d0 + (d1 - d0) * i / 12, r) for i in range(13))], LQ[1], sep=INK, full=True)
    dist = np.hypot(a.xx - x, a.yy - y)
    th = np.degrees(np.arctan2(a.yy - y, a.xx - x)) % 360
    n = max(4, round((d1 - d0) / 14))
    k = np.floor((th - d0) / (d1 - d0) * n)
    paper = m & (dist > r * 0.42)
    a._put(paper, np.where(k % 2 == 0, 1, 0), [PAPER[2], PAPER[3]])
    a._put(paper & (dist < r * 0.42 + 1), np.zeros(m.shape, int), [PAPER[0]])
    for i in range(n + 1):
        a.line([(x, y), pt(d0 + (d1 - d0) * i / n, r * 0.4)], LQ[3], m)
    if d1 - d0 < 90:
        return
    # 난초 한 포기
    c = d0 + (d1 - d0) * 0.45
    b0 = pt(c, r * 0.5)
    for dd, kk in ((-16, 0.92), (4, 0.95), (22, 0.86)):
        a.line([b0, pt(c + dd * 0.4, r * 0.72), pt(c + dd, r * kk)], LEAF[1], m)
    a.px([pt(c + 13, r * 0.7), pt(c + 14, r * 0.78)], RED[2])


def nail(a: Beast, pts: Sequence[tuple[float, float, int]], big: bool = True) -> None:
    """깎은 손톱 조각. 셋째 값이 1이면 뒤집힌다"""
    for x, y, v in pts:
        g = [".kkkk.", "kwwwwk", "kwkkpk", ".k..k."] if big else [".ww.", "w..w"]
        a.grid(x, y, g[::-1] if v else g, {"w": IV[3], "k": INK, "p": PAPER[2]})


def rat_eye(a: Beast, x: float, y: float, eye: str) -> None:
    if eye == "smug":
        a.stamp(x, y, [(-4, 1), (-3, 0), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (3, 1), (-3, 1), (-2, 1), (-1, 1), (-3, 2), (-2, 2), (-1, 2), (-2, 3), (-1, 3), (0, 3), (1, 3)], INK)
        a.stamp(x, y, [(0, 1), (1, 1), (2, 1), (0, 2), (1, 2)], WHITE)
        a.stamp(x, y, [(-3, 1)], WHITE)
    elif eye == "narrow":
        a.stamp(x, y, [(-4, 0), (-3, 0), (-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1), (3, 0), (-3, 1), (-2, 3), (-1, 3), (0, 3), (1, 3)], INK)
        a.stamp(x, y, [(-2, 2), (-1, 2), (1, 2), (2, 2)], P["fire"][3])
        a.stamp(x, y, [(0, 2), (-3, 2)], INK)
    elif eye == "happy":
        a.stamp(x, y, [(-4, 3), (-4, 2), (-3, 1), (-2, 0), (-1, 0), (0, 0), (1, 1), (2, 2), (2, 3), (-3, 2), (1, 2), (-2, 1), (-1, 1), (0, 1)], INK)
    elif eye == "x":
        a.stamp(x, y, [(-4, -1), (-3, -1), (-3, 0), (-2, 0), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 2), (2, 2), (-1, 3), (0, 3), (1, 3), (-3, 4), (-2, 4), (-1, 4), (-4, 5), (-3, 5)], INK)
        a.stamp(x, y, [(4, 0), (5, -1), (4, 4), (5, 5)], ROCK[1])
    else:  # fierce는 노란 눈, rage는 붉은 눈
        hot = eye == "rage"
        a.stamp(x, y, [(-5, -2), (-4, -2), (-4, -1), (-3, -1), (-2, 0), (-1, 0), (0, 0), (1, 1), (2, 1), (3, 1), (-5, -1), (-5, 0), (-5, 1), (-5, 2), (-4, 3), (-3, 4), (-2, 4), (-1, 4), (0, 4), (1, 3), (2, 2)], INK)
        a.stamp(x, y, [(-4, 0), (-3, 0), (-4, 1), (-3, 1), (-2, 1), (-1, 1), (0, 1), (-4, 2), (-3, 2), (-2, 2), (-1, 2), (0, 2), (1, 2), (-3, 3), (-2, 3), (-1, 3), (0, 3)], RED[2] if hot else BRASS[3])
        a.stamp(x, y, [(0, 1), (0, 2), (-1, 3)], P["fire"][3] if hot else BRASS[2])
        a.stamp(x, y, [(-4, 0)], WHITE)
        a.stamp(x, y, [(-2, 1), (-2, 2), (-2, 3)], INK)


def rat_head(a: Beast, eye: str, mouth: float = 0, wild: bool = False) -> np.ndarray:
    """머리. 갓은 따로 얹는다. 눈은 (42, 34)"""
    # 먼 귀
    if wild:
        a.mass([("e", 42, 21, 5, 7.6, -28, 0)], [ROCK[1], ROCK[2]], sep=INK, full=True)
        a.mass([("e", 41.6, 21.6, 2.6, 5, -28, 0)], [SKIN[0], SKIN[1]])
    if mouth:
        a.poly([(48, 42), (31, 43), (33, 43 + mouth), (40, 46 + mouth), (49, 48)], RED[0], sep=INK, full=True)
        a.mass([("l", [(50, 46), (42, 46 + mouth), (34, 44 + mouth)], [4.6, 3, 1.8], 0)], RFUR[:3], sep=INK, full=True)
        a.mass([("l", [(44, 45 + mouth * 0.5), (37, 43 + mouth * 0.8)], [2, 1.4], 0)], [RED[1], RED[2]])
        a.poly([(33, 42 + mouth), (36, 42 + mouth), (35, 39 + mouth)], WHITE)
    if wild:
        a.spikes([(61, 34, 9, 0, 3), (62, 39, 9, 4, 3), (58, 44, 8, 7, 3)], RFUR[1], RFUR[0])
    m = a.mass(
        [
            ("e", 51, 34, 12.6, 12, 0, 2),
            ("l", [(48, 36), (39, 38), (29, 40.6)], [10, 7, 3], 2),
            ("e", 48, 42, 9, 6.4, 0, 5),
        ],
        RFUR, sep=INK, full=True, coat=(lambda x, y: 8 if x < 40 else 32, 6, 1.2, 3.8, 0.2, 31),
    )
    # 밝은 주둥이와 볼
    a.mass([("l", [(44, 44), (36, 43), (29, 42.6)], [4.4, 3, 2], 0)], RLIT, clip=m)
    a.line([(29, 44), (36, 45), (43, 47), (47, 45)] if not mouth else [(30, 43.6), (40, 44.6), (48, 43)], INK, m)
    # 코와 앞니
    a.mass([("e", 27, 39.6, 2.4, 2.2, 0, 0)], PINK[1:], sep=INK, full=True)
    a.grid(30, 44, ["www", "wsw", "wsw", "wsw"][: 4 if mouth or wild else 3], {"w": IV[3], "s": PAPER[0]})
    # 수염 뿌리
    a.px([(34, 40), (36, 42), (37, 39)], ROCK[1])
    # 귀
    if wild:
        a.mass([("e", 66, 27, 6.4, 10, 48, 0)], RFUR[:3], sep=INK, full=True)
        a.mass([("e", 65.4, 28, 3.8, 7, 48, 0)], PINK[:3])
        a.poly([(73, 23), (69, 23), (71, 27)], ROCK[0])
    else:
        a.mass([("e", 63, 35, 6.6, 7.4, 10, 0)], RFUR[:3], sep=INK, full=True)
        a.mass([("e", 62.4, 36, 4, 4.8, 10, 0)], PINK[:3])
    rat_eye(a, 41, 33, eye)
    if eye in ("smug", "happy"):
        a.stamp(41, 29, [(-3, 1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 1)], ROCK[0])
    return m


def topknot(a: Beast, skull: np.ndarray) -> None:
    """갓 밑에 숨어 있던 망건과 흐트러진 상투"""
    hr = [HAIR[0], HAIR[1], HAIR[2]]
    a.mass([("l", [(42, 27), (48, 22), (55, 21), (62, 26)], [1.4, 3.6, 4, 2], 0)], hr, sep=INK, full=True, bias=-0.25)
    # 뒤로 삐친 머리카락
    a.limb([(59, 21), (64, 16), (70, 15)], [1.6, 1.2, 0.6], hr[:2])
    a.limb([(57, 19), (61, 12), (66, 10)], [1.6, 1.1, 0.6], hr[:2])
    # 옆으로 기운 상투
    a.mass([("l", [(53, 20), (54, 15)], [3, 2.2], 0)], hr, sep=INK, full=True, bias=-0.2)
    a.mass([("l", [(55, 13), (57.4, 10), (54.6, 7.4), (52, 9.6)], [2.8, 2.8, 2.4, 1.6], 0)], hr, sep=INK, full=True, bias=-0.05)
    a.line([(51, 15.6), (56, 16.6)], RED[3])
    a.line([(51, 16.6), (56, 17.6)], RED[1])
    # 망건 띠와 관자
    for d, c in ((0, HAIR[0]), (1, HAIR[3]), (2, HAIR[0])):
        a.line([(40.6, 27.4 + d), (47, 24.6 + d), (55, 24 + d), (62, 27 + d)], c, skull)
    a.stamp(57, 24, [(0, 0), (1, 0), (0, 1), (1, 1)], BRASS[2])


def beads(a: Beast, pts: Sequence[Pt]) -> None:
    """갓끈의 호박 구슬"""
    c = spline(pts, 16)
    a.line([(float(x), float(y)) for x, y in c], P["lacquer"][0])
    seg = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    for d in np.arange(1.5, seg[-1], 3.4):
        x, y = c[int(np.searchsorted(seg, d))]
        a.stamp(x, y, [(0, 0), (1, 0), (0, 1), (1, 1)], P["fire"][1])
        a.stamp(x, y, [(0, 0)], P["fire"][3])


CURL = [[(34, 41), (29, 46), (23, 48), (17, 46.4), (14.6, 42.4), (16.6, 38.8), (20, 39), (21, 42), (18.6, 43)], [(36, 42), (31, 48), (29, 54)], [(38, 40), (45, 40), (54, 43)], [(38, 42), (45, 44), (53, 49)]]
WILD = [[(34, 40), (26, 35), (19, 34)], [(34, 41), (28, 42), (22, 44)], [(38, 40), (47, 38), (57, 40)], [(38, 42), (46, 45), (56, 49)]]


def whiskers(a: Beast, sets: Sequence[Sequence[Pt]]) -> None:
    """외곽선을 두른 뒤에 얹는 가는 수염"""
    for i, q in enumerate(sets):
        a.line([(float(x), float(y)) for x, y in spline(q, 30)], IV[3] if i < 2 and len(sets) > 2 else IV[2])


def rat_robe(a: Beast, open_: bool) -> None:
    """도포 입은 몸통. 몸 좌표에서 단은 y=83"""
    lx, ly = a.at(52, 83)
    hem: np.ndarray = a.yy <= ly + (a.xx - lx) * math.tan(a.ang) + np.round(1.2 * np.sin((a.xx - lx) * 0.45))
    m = a.mass(
        [
            ("e", 53, 53, 14, 13, 0, 2),
            ("e", 48, 65, 21, 18, 0, 6),
            ("l", [(50, 66), (51, 82)], [20, 21.5], 0),
            ("l", [(64, 60), (71, 82)], [10, 8], 0),
        ],
        ROBE, sep=INK, full=True, clip=hem, bias=0.2,
    )
    # 단에서 올라오는 주름
    for x0, y0, x1 in ((34, 74, 32), (45, 78, 44), (57, 73, 58), (64, 65, 68), (70, 70, 75)):
        a.line([(x0, y0), ((x0 + x1) / 2, (y0 + 84) / 2), (x1, 85)], IV[1], m)
        a.line([(x0 + 1, y0 + 3), ((x0 + x1) / 2 + 1, (y0 + 84) / 2), (x1 + 1, 85)], IV[0], m)
    # 때 묻은 단과 기운 자리
    low = m & ~np.roll(m, -2, 0)
    a._put(low, (np.floor(a.xx / 3) % 3 > 0).astype(int), [PAPER[0], IV[1]])
    pt = a.poly_mask([(66, 72), (72, 71), (73, 77), (67, 78)]) & m
    a.fill(pt, PAPER[1])
    a.line([(66, 72), (72, 71)], PAPER[2], pt)
    a.px([(65, 74), (65, 76), (74, 73), (74, 75), (69, 70), (70, 79)], IV[0])
    if not open_:
        for d, c in ((0, IV[0]), (1, IV[3]), (2, WHITE), (3, IV[0])):
            a.line([(53 - d, 42), (43 - d, 51), (37 - d, 58)], c, m)
        a.line([(41, 44), (45, 49)], IV[0], m)
        # 세조대
        for d, c in ((0, RED[3]), (1, RED[2]), (2, RED[0])):
            a.line([(26, 55 + d), (36, 58 + d), (50, 59 + d), (62, 56 + d), (70, 53 + d)], c, m)
        cord(a, 37, 59)
        return
    # 풀어진 앞섶 사이로 드러난 털배
    gap = a.poly_mask([(38, 42), (54, 42), (57, 54), (58, 66), (54, 86), (33, 86), (31, 70), (33, 56)]) & m
    a._sep(gap, INK, True)
    a.mass([("e", 47, 64, 18, 20, 0, 2), ("e", 45, 48, 12, 10, 0, 0)], RFUR, clip=gap, coat=(76, 7, 1.4, 4.4, 0.25, 41), bias=0.05)
    a.mass([("e", 42, 66, 10, 14, 0, 0)], RLIT, clip=gap, coat=(76, 7, 1.4, 4.4, 0.25, 43), bias=-0.05)
    a.spikes([(42, 50, -2, 8, 2.6), (47, 50, 0, 9, 2.6), (51, 48, 2, 8, 2.4)], RFUR[3], RFUR[2])
    a.stamp(38, 69, [(0, 0), (1, 1), (0, 1)], ROCK[1])
    edge = np.roll(gap, 1, 1) & ~gap & m & (a.xx > a.at(48, 60)[0])
    a.fill(edge, IV[3])
    for d, c in ((0, RED[2]), (1, RED[1])):
        a.line([(59 + d, 58), (64 + d, 57), (71 + d, 54)], c, m)
    cord(a, 60, 58, 5)


def cord(a: Beast, x: float, y: float, sway: float = 0) -> None:
    """허리끈 매듭과 술"""
    for k, (dx, ln) in enumerate(((-1, 13), (4, 10))):
        a.limb([(x + k, y + 1), (x + dx * 0.7 + sway * 0.4, y + ln * 0.5), (x + dx + sway, y + ln)], [0.9, 0.8, 0.8], RED[1:3], sep=RED[0])
        a.spikes([(x + dx + sway, y + ln, sway * 0.2, 6, 1.8)], RED[2], RED[1], sep=RED[0])
    a.mass([("e", x, y, 2.8, 2.3, 0, 0)], RED[1:], sep=RED[0], full=True)


def nail_sheet(a: Beast) -> None:
    """손톱을 모아 둔 종이"""
    a.poly([(38, 60), (56, 57), (58, 61), (40, 65)], PAPER[1], sep=INK, full=True)
    a.line([(40, 64), (57, 61)], PAPER[0])
    nail(a, [(42, 59, 0), (47, 58, 1), (45, 61, 0), (50, 59, 0)], False)


CLAW = [(-4, -2), (-5, 1), (-3, 4)]
UP = [(-3, -4), (0, -5), (3, -4)]
Arm = tuple[Pt, Pt, Pt, float, float]
# 줄마다 여섯 자세. body·head는 (각도, 옮김), near·far는 (어깨, 팔꿈치, 손목, 소매 깊이, 쏠림)
RAT_POSE: list[list[dict]] = [
    [
        dict(near=((62, 51), (71, 61), (61, 67), 8, 3), far=((42, 52), (34, 63), (28, 54), 10, 3)),
        dict(body=(0, (0, 1)), head=(0, (0, 2)), near=((62, 52), (71, 62), (61, 68), 8, 3), far=((42, 53), (34, 64), (28, 55), 10, 3)),
        dict(body=(3, (3, 0)), head=(-4, (5, 1)), near=((63, 51), (53, 62), (39, 56), 13, 2), eye="narrow"),
        dict(body=(-10, (-4, 0)), head=(-6, (-12, 3)), feet=(36, 68), near=((49, 56), (38, 65), (25, 63), 10, 9), eye="fierce", mouth=6),
        dict(body=(3, (1, 0)), head=(20, (3, 1)), near=((62, 51), (71, 61), (61, 64), 9, 3), far=((40, 53), (27, 57), (17, 44), 9, 5), eye="happy", mouth=8),
        dict(body=(8, (3, 0)), head=(12, (9, 2)), near=((66, 53), (75, 53), (82, 45), 10, -3), far=((44, 52), (33, 54), (24, 47), 11, 4), feet=(42, 62), eye="x", mouth=5),
    ],
    [
        dict(body=(-5, (0, 0)), head=(-6, (-6, 5)), near=((62, 55), (71, 65), (58, 68), 9, 4), far=((38, 55), (28, 62), (18, 57), 11, 4), mouth=7),
        dict(body=(-5, (0, 1)), head=(-6, (-6, 7)), near=((62, 56), (71, 67), (58, 70), 9, 4), far=((38, 56), (28, 63), (18, 59), 11, 4), mouth=7),
        dict(body=(4, (2, 1)), head=(-6, (0, 5)), near=((66, 52), (78, 44), (77, 30), 12, -5), far=((40, 56), (28, 62), (18, 62), 9, 4), mouth=6),
        dict(body=(-13, (-3, 0)), head=(-10, (-13, 7)), feet=(34, 70), near=((48, 58), (36, 67), (22, 73), 8, 12), far=((34, 52), (24, 48), (14, 38), 10, 9), mouth=10),
        dict(body=(2, (1, 0)), head=(16, (3, 3)), near=((62, 54), (60, 65), (47, 60), 11, 4), far=((38, 56), (28, 65), (18, 64), 8, 4), mouth=9),
        dict(body=(9, (3, 0)), head=(14, (9, 3)), near=((66, 54), (75, 54), (82, 46), 11, -3), far=((44, 53), (33, 55), (24, 48), 11, 4), feet=(42, 62), eye="x", mouth=7),
    ],
]


def ratlord(row: int, f: int) -> Beast:
    a = Beast(96, 96)
    q = RAT_POSE[row][f]
    wild = row == 1
    b = 1 if f == 1 else 0
    bang, boff = q.get("body", (0, (0, 0)))
    hang, hoff = q.get("head", (0, (0, 0)))
    eye = q.get("eye", "rage" if wild else "smug")
    body = lambda: a.pose(bang, (52, 84), boff)
    head = lambda: a.pose(hang, (50, 44), hoff)
    near: Arm = q["near"]
    far: Arm | None = q.get("far")

    # 꼬리
    if f == 3:
        a.limb([(70, 81), (81, 80), (88, 72), (86, 62), (91, 55)], [3.6, 2.8, 2.2, 1.6, 0.8], PINK[:3])
    elif wild and f > 1:
        a.limb([(68, 82), (79, 87), (89, 86), (92, 80), (88, 76)], [3.6, 2.8, 2, 1.4, 0.8], PINK[:3])
    elif wild or f == 5:
        a.limb([(68, 82), (80, 86), (89, 79), (87, 69), (91, 61)], [3.6, 2.8, 2.2, 1.6, 0.8], PINK[:3])
    else:
        a.limb([(68, 82), (80, 87), (89, 82), (88, 72 + b), (82, 68 + b), (84, 62 + b)], [3.6, 2.8, 2.2, 1.8, 1.3, 0.8], PINK[:3])
    fx = q.get("feet", (46, 62))
    foot(a, fx[1])
    foot(a, fx[0])
    # 등에 매달린 부서진 갓
    if wild:
        gx, gy = a.pose(bang, (52, 84), boff).at(74, 50)
        gat_back(a, min(gx, 74), gy, 62 + bang * 0.6)
    # 먼 팔
    if far:
        sleeve(a, *far, ROBE_FAR)
    body()
    rat_robe(a, wild)
    head()
    if not wild and f != 5:
        beads(a, [(60, 40), (57, 47), (50, 52), (44, 49), (41, 45)])
    skull = rat_head(a, eye, q.get("mouth", 0), wild)
    if wild:
        topknot(a, skull)
    else:
        gx, gy = a.at(50, 23)
        if f == 5:
            gat(a, gx + 2, gy - 1.6, 20)
        else:
            gat(a, gx, gy, -4 + hang * 0.9)
    a.pose()
    # 손과 소품
    if not wild:
        if f in (0, 1):
            fan(a, 57, 67 + b, 128, 186, 21)
            sleeve(a, *near)
            paw(a, 57, 67 + b, [(-3, -2), (-4, 0), (-3, 2)])
            paw(a, 26, 50 + b, [(-2, -4), (0, -4), (-4, -1)])
        elif f == 2:
            sleeve(a, *near)
            fan(a, 36, 55, 150, 286, 23)
            paw(a, 37, 55, [(-3, 1), (-3, -2)])
        elif f == 3:
            fan(a, 21, 62, 158, 214, 18)
            sleeve(a, *near)
            paw(a, 20, 62, [(-3, -2), (-4, 0), (-3, 2)])
        elif f == 4:
            nail_sheet(a)
            sleeve(a, *near)
            paw(a, 57, 64, [(-4, -1), (-4, 1)])
            paw(a, 17, 39, [(3, -3), (4, 0), (0, -4)])
        else:
            sleeve(a, *near)
            paw(a, 84, 41, UP)
            paw(a, 21, 43, UP)
            fan(a, 17, 70, 215, 215, 16)
    else:
        nx, ny = near[2]
        wx, wy = far[2]
        if f == 4:
            # 먼 손에 손톱을 한 움큼 쥐고 가까운 손으로 입에 쑤셔 넣는다
            a.grid(8, 55, ["...ww...w..", ".w...ww..w.", "..wwwppww..", ".wppwwwppw.", "wwwwppwwwpw"], {"w": IV[3], "p": PAPER[1]})
            paw(a, wx - 4, wy - 1, [(-5, -2), (-4, 1), (4, -3)], 2)
            sleeve(a, *near)
            paw(a, nx - 4, ny - 4, [(-4, -3), (-5, -1), (-1, -5)], 2)
        elif f == 2:
            paw(a, wx - 4, wy - 1, CLAW, 4)
            sleeve(a, *near)
            paw(a, nx, ny - 5, [(-5, -3), (-2, -5), (2, -5)], 4)
        elif f == 5:
            sleeve(a, *near)
            paw(a, 84, 42, UP, 3)
            paw(a, 21, 44, UP, 3)
        else:
            paw(a, wx - 4, wy - 3, [(-5, -3), (-5, 0), (-3, 3)], 4)
            sleeve(a, *near)
            if f == 3:
                paw(a, nx - 4, ny + 1, CLAW, 5)
            else:
                paw(a, nx - 5, ny + 1, [(-4, -2), (-5, 1), (-3, 4)], 4)
    a.outline()
    if not wild and f == 4:
        nail(a, [(20, 28, 1), (24, 34, 0), (28, 41, 1)])
    if wild and f == 4:
        nail(a, [(22, 47, 1), (27, 51, 0)])
    head()
    whiskers(a, WILD if wild or f == 5 else CURL if f < 2 else CURL[2:])
    a.pose()
    return a


# ---------------------------------------------------------------- 검사와 저장
def check(im: Image.Image, fw: int, fh: int, name: str) -> None:
    """규격에 어긋나면 멈춘다"""
    bad = off_palette(im)
    assert not bad, f"{name} 공용 색에 없는 색 {bad}"
    px = np.array(im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name} 반투명 픽셀"
    ink = (px[:, :, :3] == rgba(INK)[:3]).all(-1)
    for j in range(im.height // fh):
        for i in range(im.width // fw):
            cell = (slice(j * fh, (j + 1) * fh), slice(i * fw, (i + 1) * fw))
            on = px[cell][:, :, 3] > 0
            body = on & ~ink[cell]
            assert not (body[0].any() or body[-1].any() or body[:, 0].any() or body[:, -1].any()), f"{name} {j}줄 {i}칸 가장자리 잘림"
            low = int(np.nonzero(on.any(1))[0][-1])
            assert low == FLOOR + 1, f"{name} {j}줄 {i}칸 발바닥 y={low}, 기대 {FLOOR + 1}"


def export(rows: Sequence[Sequence[Beast]], name: str, ox: int, keys: Sequence[str]) -> None:
    fw, fh = rows[0][0].w, rows[0][0].h
    im = sheet([[x.cv for x in row] for row in rows], fw, fh)
    assert im.size == (fw * len(keys), fh * len(rows)), f"{name} 크기 {im.size}"
    check(im, fw, fh, name)
    top = int(np.nonzero(np.array(rows[0][0].cv.im)[:, :, 3].any(1))[0][0])
    frames = {k: i for i, k in enumerate(keys)}
    save(im, f"{name}.png", {"fw": fw, "fh": fh, "ox": ox, "oy": FLOOR + 2, "tall": FLOOR + 2 - top, "rows": [frames] * len(rows)})


def main() -> None:
    six = ("idle", "breathe", "ready", "strike", "cast", "hurt")
    export([[boar(f) for f in range(7)]], "boss_tusk", 64, (*six, "stun"))
    export([[ratlord(r, f) for f in range(6)] for r in range(2)], "boss_ratlord", 50, six)


if __name__ == "__main__":
    main()
