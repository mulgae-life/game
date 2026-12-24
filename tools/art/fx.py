"""전투 기술 효과 애니메이션 → public/assets/fx.png, fx.json

- 효과 하나가 가로 띠 하나. 띠를 세로로 쌓는다.
- 외곽선 없음. 밝은 심지와 어두운 가장자리로 덩어리를 만든다.
- 반투명 없음. 사라질 때는 조각과 점으로 흩어진다.
- 여백(M)을 두고 그린 뒤 잘라내며, 여백에 남은 픽셀 수로 잘림을 검사한다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pix import PAL, off_palette, preview, rgba, save  # noqa: E402

M = 24
WHITE = "#ffffff"
P = PAL

BLADE = [P["steel"][1], P["steel"][2], P["steel"][3], P["steel"][4], WHITE]
AURA = [P["blue"][1], P["blue"][2], P["blue"][3], P["blue"][4], P["steel"][4], WHITE]
FIRE = [P["lacquer"][0], *P["fire"], WHITE]
EMBER = [P["lacquer"][0], P["fire"][0], P["fire"][1], P["fire"][2], P["fire"][3]]
BLOOD = [P["lacquer"][0], P["red"][0], P["red"][1], P["red"][2], P["red"][3], P["fire"][4]]
RED = [P["red"][0], P["red"][1], P["red"][2], P["red"][3], P["skin"][3]]
BLUE = [P["blue"][0], P["blue"][1], P["blue"][2], P["blue"][3], P["blue"][4]]
MANA = [P["blue"][0], P["blue"][2], P["blue"][3], P["blue"][4], WHITE]
FOX = [P["foxfire"][0], P["foxfire"][1], P["foxfire"][2], P["foxfire"][3], WHITE]
HEAL = [P["heal"][0], P["heal"][1], P["heal"][2], P["heal"][3], WHITE]
GOLD = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4], WHITE]
CURSE = [P["purple"][0], P["purple"][1], P["purple"][2], P["purple"][3], P["purple"][4]]
BOLT = [P["brass"][0], P["brass"][1], P["fire"][3], P["fire"][4], WHITE]
SMOKE = [P["rock"][2], P["ivory"][0], P["ivory"][1], P["ivory"][2]]
DUST = [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]

Pt = tuple[float, float]


# ---------- 바탕 도구 ----------

class Fx:
    """여백이 있는 도트 화판. 값의 장(field)을 색 단계로 끊어 찍는다"""

    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        self.a = np.zeros((h + 2 * M, w + 2 * M, 4), np.uint8)
        yy, xx = np.mgrid[-M : h + M, -M : w + M]
        self.X, self.Y = xx.astype(float), yy.astype(float)

    def fill(self, mask: np.ndarray, c: str) -> None:
        self.a[mask] = rgba(c)

    def put(self, v: np.ndarray, ramp: Sequence[str], th: Sequence[float]) -> None:
        """v가 th[k]를 넘는 곳을 ramp[k]로 칠한다. 뒤로 갈수록 밝다"""
        for c, t in zip(ramp, th):
            self.fill(v > t, c)

    def cut(self, mask: np.ndarray) -> None:
        self.a[mask] = 0

    def clean(self, least: int = 4) -> None:
        """작은 부스러기 제거. 의도한 불티는 이 뒤에 찍는다"""
        on = self.a[..., 3] > 0
        seen = np.zeros_like(on)
        for y0, x0 in zip(*np.nonzero(on)):
            if seen[y0, x0]:
                continue
            seen[y0, x0] = True
            stack, comp = [(y0, x0)], []
            while stack:
                y, x = stack.pop()
                comp.append((y, x))
                for j, i in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= j < on.shape[0] and 0 <= i < on.shape[1] and on[j, i] and not seen[j, i]:
                        seen[j, i] = True
                        stack.append((j, i))
            if len(comp) < least:
                for y, x in comp:
                    self.a[y, x] = 0

    def px(self, x: float, y: float, c: str) -> None:
        self.a[int(round(y)) + M, int(round(x)) + M] = rgba(c)

    def spark(self, x: float, y: float, size: int, ramp: Sequence[str]) -> None:
        """불티. 1=점, 2=두 칸 덩이, 3=십자, 4=네 갈래 별"""
        lo, mid, hi = ramp[0], ramp[len(ramp) // 2], ramp[-1]
        if size == 1:
            self.px(x, y, mid)
        elif size == 2:
            for i, j, c in ((0, 0, hi), (1, 0, mid), (0, 1, mid), (1, 1, lo)):
                self.px(x + i, y + j, c)
        else:
            arm = size - 2
            for k in range(arm, 0, -1):
                for i, j in ((k, 0), (-k, 0), (0, k), (0, -k)):
                    self.px(x + i, y + j, mid if k == arm else ramp[-2])
            if size == 4:
                for i, j in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                    self.px(x + i, y + j, lo)
            self.px(x, y, hi)

    def out(self) -> tuple[Image.Image, int]:
        core = self.a[M:-M, M:-M]
        lost = int((self.a[..., 3] > 0).sum() - (core[..., 3] > 0).sum())
        return Image.fromarray(core.copy(), "RGBA"), lost


def noise(f: Fx, seed: int, sx: float, sy: float | None = None, ox: float = 0, oy: float = 0) -> np.ndarray:
    """0~1 값 노이즈. sx, sy는 덩어리 크기(px)"""
    sy = sy or sx
    g = np.random.default_rng(seed).random((64, 64))
    u, v = (f.X + ox) / sx + 100, (f.Y + oy) / sy + 100
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    n = lambda p, q: g[(j + q) % 64, (i + p) % 64]  # noqa: E731
    return (n(0, 0) * (1 - a) + n(1, 0) * a) * (1 - b) + (n(0, 1) * (1 - a) + n(1, 1) * a) * b


def holes(f: Fx, seed: int, size: float) -> np.ndarray:
    """흩어질 때 뚫는 구멍용 노이즈. 격자가 수직·수평으로 드러나지 않게 기울인다"""
    g = Fx.__new__(Fx)
    g.X, g.Y = f.X * 0.88 + f.Y * 0.47, f.Y * 0.88 - f.X * 0.47
    return noise(g, seed, size)


def tube(f: Fx, pts: Sequence[Pt], ws: Sequence[float], X: np.ndarray | None = None, Y: np.ndarray | None = None) -> np.ndarray:
    """굵기가 변하는 획. 심지 1, 가장자리 0, 바깥 음수"""
    X = f.X if X is None else X
    Y = f.Y if Y is None else Y
    v = np.full(X.shape, -9.0)
    for (x, y), w in zip(pts, ws):
        if w > 0.25:
            v = np.maximum(v, 1 - np.hypot(X - x, Y - y) / w)
    return v


def dense(pts: Sequence[Pt], step: float = 0.5) -> list[Pt]:
    """꺾은선을 촘촘한 점으로"""
    res: list[Pt] = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(np.hypot(x1 - x0, y1 - y0) / step))
        res += [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(n)]
    return res + [pts[-1]]


def bez(a: Pt, b: Pt, c: Pt, n: int = 60) -> list[Pt]:
    return [
        ((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * b[0] + t * t * c[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * b[1] + t * t * c[1])
        for t in np.linspace(0, 1, n)
    ]


def ws(n: int, fn: Callable[[float], float]) -> list[float]:
    return [fn(t) for t in np.linspace(0, 1, n)]


def spindle(w: float, peak: float = 0.5) -> Callable[[float], float]:
    """양 끝이 뾰족하고 peak에서 가장 굵은 획"""
    return lambda t: w * (t / peak if t < peak else (1 - t) / (1 - peak)) ** 0.75


def polar(cx: float, cy: float, r: float, deg: float, sq: float = 1.0) -> Pt:
    return cx + r * cos(radians(deg)), cy + r * sin(radians(deg)) * sq


def flames(f: Fx, cx: float, cy: float, specs: Sequence[tuple[float, float, float]], curl: float, core: float,
           X: np.ndarray | None = None, Y: np.ndarray | None = None, start: float = 0.0) -> np.ndarray:
    """가운데서 뻗는 불꽃 혀 묶음. specs = (각도, 길이, 굵기)"""
    v = tube(f, [(cx, cy)], [core], X, Y)
    for deg, ln, w in specs:
        a = polar(cx, cy, ln * start, deg)
        m = polar(cx, cy, ln * (0.55 + start * 0.3), deg + curl * 0.35)
        e = polar(cx, cy, ln, deg + curl)
        pts = bez(a, m, e, 40)
        fn = (lambda t, w=w: w * (1 - t) ** 0.7) if start == 0 else spindle(w, 0.35)
        v = np.maximum(v, tube(f, pts, ws(40, fn), X, Y))
    return v


def cloud(f: Fx, puffs: Sequence[tuple[float, float, float]], ramp: Sequence[str], seed: int, group: int = 4, warp: float = 5) -> None:
    """왼쪽 위에서 빛을 받는 연기. 몇 덩이씩 명암을 합쳐 구슬처럼 보이지 않게 한다"""
    X = f.X + (noise(f, seed, 5) - 0.5) * warp
    Y = f.Y + (noise(f, seed + 1, 5) - 0.5) * warp
    for g in range(0, len(puffs), group):
        for c, k, o in zip(ramp, (1.0, 0.82, 0.58, 0.28), (0.0, 0.16, 0.3, 0.44)):
            m = np.zeros(f.X.shape, bool)
            for x, y, r in puffs[g : g + group]:
                m |= np.hypot(X - x + r * o, Y - y + r * o * 1.15) < r * k
            f.fill(m, c)


def ring(f: Fx, cx: float, cy: float, rx: float, ry: float, w: float, ramp: Sequence[str], th: Sequence[float],
         a0: float = 0, a1: float = 360) -> None:
    n = int((rx + ry) * 5)
    pts = [(cx + rx * cos(radians(a)), cy + ry * sin(radians(a))) for a in np.linspace(a0, a1, n)]
    f.put(tube(f, pts, [w] * n), ramp, th)


# ---------- 베기 ----------

def crescent(f: Fx, cx: float, cy: float, r: float, a0: float, a1: float, w: float, peak: float, ramp: Sequence[str], seed: int = 1) -> None:
    """바깥 날은 희고 안쪽으로 결이 갈라지는 초승달"""
    ang = np.degrees(np.arctan2(f.Y - cy, f.X - cx))
    t = ((ang - a0) % 360) / (a1 - a0)
    ok = t <= 1
    tt = np.clip(t, 1e-3, 1 - 1e-3)
    wid = w * np.where(tt < peak, tt / peak, (1 - tt) / (1 - peak)) ** 0.7
    steps = np.random.default_rng(seed).random(24)[(np.clip(t, 0, 0.999) * 16).astype(int)]
    wid = wid * (0.78 + 0.3 * steps)
    u = (r - np.hypot(f.X - cx, f.Y - cy)) / np.maximum(wid, 0.6)
    ok &= (u >= 0) & (u <= 1)
    for c, lim in zip(ramp, (1.0, 0.84, 0.68, 0.5, 0.36)):
        f.fill(ok & (u <= lim), c)


def slash() -> list[Fx]:
    fs = [Fx(48, 48) for _ in range(4)]
    crescent(fs[0], 17, 25, 22, -100, 5, 12, 0.8, BLADE, 3)
    crescent(fs[1], 17, 24, 22.5, -112, 84, 16, 0.6, BLADE, 4)
    fs[1].spark(41, 36, 3, BLADE)
    crescent(fs[2], 18, 24, 22.5, -80, 98, 9, 0.7, BLADE, 5)
    fs[2].cut(noise(fs[2], 8, 5, 5) < 0.3)
    fs[2].clean(5)
    crescent(fs[3], 19, 24, 22.5, -35, 100, 4.5, 0.7, BLADE[:4], 6)
    fs[3].cut(noise(fs[3], 12, 4, 4) < 0.52)
    fs[3].clean(3)
    for x, y, s in ((40, 12, 1), (43, 28, 2), (33, 43, 1), (24, 45, 1)):
        fs[3].spark(x, y, s, BLADE[:4])
    return fs


def bigslash() -> list[Fx]:
    fs = [Fx(128, 48) for _ in range(6)]
    # 머리 위치, 꼬리 위치, 굵기
    keys = [(38, 3, 9), (84, 3, 13), (118, 5, 16), (121, 60, 10)]
    th = [0, 0.18, 0.36, 0.52, 0.66, 0.78]
    for k, (hx, tx, w) in enumerate(keys):
        f = fs[k]
        Y = f.Y + (noise(f, 20 + k, 16, 6) - 0.5) * 2
        ln = hx - tx
        v = tube(f, bez((tx, 25), (tx + ln * 0.6, 23), (hx, 24), 160), ws(160, spindle(w * 0.72, 0.8)), None, Y)
        # 앞머리의 반달 검기
        hw = 14 if k == 3 else w
        arc = [polar(hx - hw * 1.5, 24, hw * 1.5, a) for a in np.linspace(-72, 72, 70)]
        v = np.maximum(v, tube(f, arc, ws(70, spindle(w * 0.36, 0.5))))
        # 위아래로 갈라져 따라가는 결
        if k < 3:
            for j, (dy, a, b) in enumerate(((-9, 0.15, 0.7), (9, 0.3, 0.82), (-14, 0.45, 0.8), (14, 0.08, 0.5))):
                if k == 0 and j > 1:
                    continue
                d = dy * w / 16
                seg = bez((tx + ln * a, 24 + d * 1.15), (tx + ln * (a + b) / 2, 24 + d), (tx + ln * b, 24 + d * 0.8), 80)
                v = np.maximum(v, tube(f, seg, ws(80, spindle(max(1.3, w * 0.15), 0.75))))
        f.put(v, AURA, th)
    # 몸통이 여러 가닥으로 찢어져 앞으로 빠져나간다. (시작 x, 끝 x, y, 굵기)
    tears = {
        3: ((8, 74, 23, 4.2), (30, 104, 17, 3.4), (22, 98, 31, 3.6), (12, 56, 13, 2), (40, 84, 37, 2), (4, 40, 29, 2)),
        4: ((44, 100, 23, 3.4), (72, 121, 18, 3), (64, 116, 30, 3.2), (30, 66, 28, 2), (56, 92, 12, 1.8), (80, 112, 37, 1.8)),
        5: ((84, 117, 21, 2.2), (62, 92, 28, 1.8), (98, 122, 32, 1.9), (46, 66, 19, 1.5), (90, 108, 12, 1.4)),
    }
    for k, rows in tears.items():
        for x0, x1, y, w in rows:
            fs[k].put(tube(fs[k], bez((x0, y + 0.6), ((x0 + x1) / 2, y), (x1, y - (y - 24) * 0.15), 120), ws(120, spindle(w, 0.75))),
                      AURA if k < 5 else AURA[:5], th)
    fs[0].put(flames(fs[0], 10, 24, [(-60, 14, 3), (60, 14, 3), (180, 8, 3), (-120, 9, 2), (120, 9, 2)], 0, 6), AURA, th)
    for x, y, s in ((60, 10, 1), (92, 38, 2), (104, 9, 2), (30, 36, 1)):
        fs[2].spark(x, y, s, AURA)
    for x, y, s in ((76, 9, 2), (112, 40, 2), (48, 37, 1), (100, 6, 1)):
        fs[3].spark(x, y, s, AURA)
    for x, y, s in ((92, 12, 2), (112, 36, 1), (70, 34, 1), (44, 24, 1)):
        fs[4].spark(x, y, s, AURA)
    for x, y, s in ((108, 14, 1), (118, 33, 1), (88, 31, 1), (64, 22, 1)):
        fs[5].spark(x, y, s, AURA[1:4])
    return fs


CUTS = [(-38, 0, 2, 44, 5), (34, -3, -2, 43, 5), (82, 4, 0, 42, 4.6), (-8, 0, 6, 45, 5), (-66, -6, 0, 42, 4.6), (12, 2, -8, 44, 5)]


def dance() -> list[Fx]:
    def cut_line(f: Fx, i: int, w: float, ramp: Sequence[str], th: Sequence[float], grow: float = 1.0) -> None:
        deg, ox, oy, ln, _ = CUTS[i]
        c = (48 + ox, 48 + oy)
        a, b = polar(*c, ln, deg + 180), polar(*c, ln * (2 * grow - 1), deg)
        bow = polar(*c, 7 if i % 2 else -7, deg + 90)
        f.put(tube(f, bez(a, bow, b, 130), ws(130, spindle(w, 0.62))), ramp, th)

    fs = [Fx(96, 96) for _ in range(8)]
    th = [0, 0.2, 0.36, 0.5, 0.64]
    for k in range(6):
        f = fs[k]
        for i in range(k + 1):
            age = k - i
            if age >= 1:
                cut_line(f, i, max(2.0, 3.8 - age * 0.5), BLADE[:4] if age < 3 else BLADE[:3], [0, 0.25, 0.5, 0.7])
        if k >= 2:
            f.cut((holes(f, 40, 6) < 0.22) & (np.hypot(f.X - 48, f.Y - 48) > 16))
            f.clean(4)
        cut_line(f, k, CUTS[k][4] + 1, BLADE, th)
        deg, ox, oy, ln, _ = CUTS[k]
        f.spark(*polar(48 + ox, 48 + oy, ln - 7, deg + 9), 3, BLADE)
        f.spark(*polar(48 + ox, 48 + oy, ln * 0.55, deg - 14), 2, BLADE)
    f = fs[6]
    v = tube(f, [(48, 48)], [15])
    for i, (deg, ox, oy, ln, _) in enumerate(CUTS):
        c = (48 + ox, 48 + oy)
        pts = bez(polar(*c, ln, deg + 180), polar(*c, 7 if i % 2 else -7, deg + 90), polar(*c, ln, deg), 130)
        v = np.maximum(v, tube(f, pts, ws(130, spindle(7.2, 0.5))))
    f.put(v, BLADE, [0, 0.18, 0.34, 0.48, 0.62])
    for d in range(15, 360, 45):
        f.spark(*polar(48, 48, 34, d), 4 if d % 2 else 3, BLADE)
    f = fs[7]
    for i in range(6):
        cut_line(f, i, 2.0, BLADE[:4], [0, 0.25, 0.5, 0.75])
    r = np.hypot(f.X - 48, f.Y - 48)
    f.cut((holes(f, 44, 5) < 0.5) | (r < 17))
    f.clean(3)
    for d, rr, s in ((20, 14, 2), (100, 10, 1), (160, 17, 2), (230, 12, 1), (290, 19, 2), (330, 8, 1)):
        f.spark(*polar(48, 48, rr, d), s, BLADE)
    return fs


def claw() -> list[Fx]:
    fs = [Fx(48, 48) for _ in range(4)]
    ramp = [P["red"][0], P["red"][1], P["red"][2], P["ivory"][3], WHITE]
    # 오른쪽 위에서 왼쪽 아래로 긁는다
    marks = [((29, 3), (18, 13), (5, 32)), ((39, 5), (28, 21), (11, 42)), ((45, 16), (38, 30), (23, 45))]
    for k, (t0, t1, w) in enumerate(((0, 0.55, 3.6), (0, 1, 4.8), (0, 1, 3.8), (0.1, 1, 2.4))):
        f = fs[k]
        for m in marks:
            pts = bez(*m, 100)[int(t0 * 100) : int(t1 * 100)]
            peak = 0.8 if k == 0 else 0.45
            r, th = (ramp, [0, 0.2, 0.36, 0.5, 0.68]) if k < 2 else (ramp[:4], [0, 0.3, 0.52, 0.8]) if k == 2 else (ramp[:3], [0, 0.3, 0.6])
            f.put(tube(f, pts, ws(len(pts), spindle(w, peak))), r, th)
        if k == 3:
            f.cut(holes(f, 52, 4) < 0.5)
            f.clean(4)
    for x, y, s in ((6, 38, 2), (13, 45, 1), (34, 41, 2), (20, 35, 1)):
        fs[1].spark(x, y, s, ramp[1:4])
    for x, y, s in ((4, 41, 1), (15, 45, 1), (29, 45, 2), (8, 24, 1), (38, 36, 1)):
        fs[2].spark(x, y, s, ramp[:3])
    for x, y, s in ((5, 44, 1), (18, 46, 1), (36, 42, 1)):
        fs[3].spark(x, y, s, ramp[:3])
    return fs


def bite() -> list[Fx]:
    dark, sh, mid, lt = P["rock"][0], P["ivory"][0], P["ivory"][1], P["ivory"][3]
    # (중심 x, 반폭, 길이). 송곳니가 가장 길다
    upper = [(6, 3, 8), (13.5, 4.4, 18), (21, 3.2, 9), (28, 3.2, 9), (35.5, 4.4, 18), (43, 3, 8)]
    lower = [(9.5, 3.2, 10), (18, 3.6, 13), (24.5, 3, 8), (31, 3.6, 13), (39.5, 3.2, 10)]

    def jaw(f: Fx, base: float, up: bool, fade: bool = False) -> None:
        """턱 하나. base는 가운데 잇몸 선이고 양 끝이 몸 쪽으로 휜다"""
        s = 1 if up else -1
        arch = np.abs(f.X - 24) / 24
        gum = base + s * arch**2 * 7
        d = (gum - f.Y) * s
        if not fade:
            on = (arch < 0.95) & (d > -1.5) & (d < 4.6 - arch**2 * 3.4)
            f.fill(on, P["lacquer"][0])
            f.fill(on & (d > 0.5) & (d < 3.4 - arch**2 * 3), P["red"][1])
        for cx, hw, ln in upper if up else lower:
            b = base + s * (abs(cx - 24) / 24) ** 2 * 7
            u = (f.Y - b) * s / ln
            c = cx + (24 - cx) * 0.12 * np.clip(u, 0, 1) ** 2
            for grow, inner in ((1.0, False), (0.0, True)):
                half = hw * np.clip(1 - np.clip(u, 0, 1) ** 1.5, 0, 1) + grow
                on = (np.abs(f.X - c) <= half) & (u >= 0) & (u <= 1 + grow / ln)
                if not inner:
                    f.fill(on, dark)
                    continue
                q = (f.X - c) / np.maximum(half, 0.5)
                f.fill(on, mid if fade else sh)
                f.fill(on & (q < 0.62), P["ivory"][2] if fade else mid)
                f.fill(on & (q < 0.3), P["ivory"][2] if fade else lt)
                f.fill(on & (q < -0.1) & (q > -0.8) & (u > 0.12) & (u < 0.75), lt if fade else WHITE)

    fs = [Fx(48, 48) for _ in range(4)]
    jaw(fs[0], 8, True)
    jaw(fs[0], 39, False)
    jaw(fs[1], 11, True)
    jaw(fs[1], 36, False)
    f = fs[2]
    # 맞물리는 순간 튀는 충격
    rays = [(0, 23), (180, 23), (28, 21), (152, 21), (-28, 21), (208, 21), (62, 23), (118, 23), (-62, 23), (-118, 23), (90, 20), (-90, 20)]
    f.put(flames(f, 24, 24, [(a, r, 3.2) for a, r in rays], 0, 14, None, None, 0.45), BLOOD[1:], [0, 0.2, 0.4, 0.6, 0.8])
    jaw(f, 32, False)
    jaw(f, 16, True)
    f = fs[3]
    jaw(f, 31, False, True)
    jaw(f, 17, True, True)
    f.cut(holes(f, 68, 5) < 0.56)
    f.clean(6)
    for d, r, s in ((10, 21, 2), (60, 20, 1), (130, 19, 2), (200, 20, 1), (250, 18, 1), (310, 20, 2)):
        f.spark(*polar(24, 24, r, d), s, BLOOD[1:4])
    return fs


# ---------- 전사의 큰 기술 ----------

def taegeuk() -> list[Fx]:
    fs = [Fx(96, 96) for _ in range(8)]
    C = 47.5
    th = [0, 0.16, 0.34, 0.54, 0.74]

    def comma_arms(f: Fx, r: float, w: float, rot: float, span: float, r_in: float) -> None:
        """서로 꼬리를 무는 붉은 기운과 푸른 기운"""
        for ramp, off in ((BLUE, 180), (RED, 0)):
            pts = [polar(C, C, r_in + (r - r_in) * t, rot + off - span * (1 - t)) for t in np.linspace(0, 1, 120)]
            f.put(tube(f, pts, ws(120, lambda t: w * (0.12 + 0.88 * t**1.2))), ramp, th)

    def disc(f: Fx, R: float, rot: float, tongue: float, glow: float) -> None:
        # 회전 반대쪽으로 눕는 불꽃 테
        for i in range(12):
            a = rot + i * 30
            half = (i * 30) % 360
            ramp = RED if half < 180 else BLUE
            pts = bez(polar(C, C, R - 3, a), polar(C, C, R + tongue * 0.7, a - 14), polar(C, C, R + tongue * (1 if i % 2 else 0.72), a - 34), 40)
            f.put(tube(f, pts, ws(40, lambda t: 6.5 * (1 - t) ** 0.8)), ramp[:4], [0, 0.2, 0.42, 0.7])
        x, y = (f.X - C) / R, (f.Y - C) / R
        c, s = cos(radians(rot)), sin(radians(rot))
        x, y = x * c + y * s, -x * s + y * c
        r = np.hypot(x, y)
        inside = r <= 1
        red = ((y > 0) & (np.hypot(x - 0.5, y) > 0.5)) | (np.hypot(x + 0.5, y) <= 0.5)
        # 경계선까지의 거리
        g1 = np.where(x < 0, np.abs(np.hypot(x + 0.5, y) - 0.5), 9)
        g2 = np.where(x >= 0, np.abs(np.hypot(x - 0.5, y) - 0.5), 9)
        near = np.where(x < 0, np.where(y <= 0, g1, 9), np.where(y >= 0, g2, 9)) * R
        for m, ramp, hx in ((red, RED, -0.5), (~red, BLUE, 0.5)):
            d = np.hypot(x - hx, y)
            swirl = 0.10 * np.sin(d * 17 + np.arctan2(y, x - hx) * 1.0)
            v = 1 - d * 0.62 + swirl
            on = inside & m
            f.fill(on, ramp[0])
            f.fill(on & (r < 1 - 1.6 / R), ramp[1])
            for k, t in ((2, 0.36), (3, 0.72 - glow), (4, 0.93 - glow)):
                f.fill(on & (r < 1 - 2.6 / R) & (v > t), ramp[k])
        f.fill(inside & (near < 1.7), P["brass"][3])
        f.fill(inside & (near < 0.9), WHITE)

    comma_arms(fs[0], 17, 9, 20, 150, 5)
    comma_arms(fs[1], 25, 13, 110, 230, 3)
    for d in (60, 240, 330):
        fs[1].spark(*polar(C, C, 34, d), 2, GOLD)
    disc(fs[2], 27, 200, 11, 0.0)
    disc(fs[3], 33, 300, 13, 0.06)
    for d in range(10, 360, 72):
        fs[3].spark(*polar(C, C, 43, d), 3 if d % 144 == 10 else 2, GOLD)

    # 터짐: 붉은 팔과 푸른 팔이 번갈아 휘며 뻗는다
    def blast(f: Fx, R: float, w: float, rot: float, start: float, curl: float, nth: Sequence[float], warp: float) -> None:
        X = f.X + (noise(f, 70, 7) - 0.5) * warp
        Y = f.Y + (noise(f, 71, 7) - 0.5) * warp
        arms = [flames(f, C, C, [(rot + off + i * 60, R * (1 if i % 2 else 0.88), w) for i in range(6)], curl, 1, X, Y, start) for off in (30, 0)]
        for ramp, mine, other in ((BLUE, arms[0], arms[1]), (RED, arms[1], arms[0])):
            f.put(np.where(mine >= other, mine, -9), ramp, nth)

    f = fs[4]
    blast(f, 47, 12, 10, 0.0, 50, [0, 0.14, 0.32, 0.55, 0.8], 5)
    f.put(flames(f, C, C, [(d, 30 if d % 90 else 40, 6) for d in range(0, 360, 45)], 14, 21), GOLD, [0, 0.1, 0.2, 0.3, 0.42, 0.55])
    f = fs[5]
    blast(f, 48, 14, 34, 0.26, 56, [0, 0.12, 0.3, 0.52, 0.76], 6)
    f.put(flames(f, C, C, [(d, 22, 5) for d in range(20, 380, 60)], 20, 10), GOLD, [0, 0.14, 0.28, 0.42, 0.56, 0.72])
    for d in range(0, 360, 60):
        f.spark(*polar(C, C, 40, d + 12), 3, GOLD)
    f = fs[6]
    blast(f, 48, 9, 52, 0.55, 40, [0, 0.2, 0.42, 0.7, 0.95], 7)
    f.cut(holes(f, 74, 6) < 0.36)
    f.clean(6)
    for d, r, s in ((15, 20, 2), (80, 27, 3), (150, 16, 2), (205, 30, 2), (260, 22, 3), (320, 28, 2)):
        f.spark(*polar(C, C, r, d), s, GOLD)
    f = fs[7]
    blast(f, 48, 5, 66, 0.72, 30, [0, 0.3, 0.6, 2, 2], 7)
    f.cut(holes(f, 75, 5) < 0.5)
    f.clean(4)
    for i, (d, r) in enumerate(((0, 38), (50, 30), (95, 41), (140, 28), (185, 39), (230, 33), (280, 42), (325, 29))):
        f.spark(*polar(C, C, r, d), 2 if i % 3 else 1, RED if i % 2 else BLUE[1:])
    return fs


def shard(f: Fx, x: float, y: float, size: float, rot: float, seed: int) -> None:
    """금이 간 길쭉한 파편. 왼쪽 위 모서리가 달아올라 있다"""
    g = np.random.default_rng(seed)
    pts = [polar(x, y, size * k * g.uniform(0.9, 1.1), rot + a) for a, k in ((0, 1.0), (75, 0.6), (165, 0.85), (255, 0.62))]
    on = np.ones(f.X.shape, bool)
    lit = np.zeros(f.X.shape, bool)
    for i in range(4):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % 4]
        nx, ny = y1 - y0, x0 - x1
        d = -((f.X - x0) * nx + (f.Y - y0) * ny) / max(0.1, float(np.hypot(nx, ny)))
        on &= d >= 0
        if nx + ny < 0:
            lit |= d < 1.2
    f.fill(on, P["lacquer"][0])
    f.fill(on & ((f.X - x) + (f.Y - y) < size * 0.5), P["lacquer"][1])
    f.fill(on & ((f.X - x) + (f.Y - y) < 0), P["lacquer"][3])
    f.fill(on & lit, P["fire"][3])
    if size >= 6:
        nx, ny = (pts[0][1] - pts[2][1]) / size, (pts[2][0] - pts[0][0]) / size
        zig = [(pts[0][0] + (pts[2][0] - pts[0][0]) * t + nx * q, pts[0][1] + (pts[2][1] - pts[0][1]) * t + ny * q) for t, q in ((0, 0), (0.35, 1), (0.6, -1), (1, 0))]
        dp = dense(zig)
        f.fill(on & (tube(f, dp, [0.72] * len(dp)) > 0) & ~lit, P["lacquer"][0])


def cracks(f: Fx, cx: float, cy: float, r: float, w: float, seed: int, ramp: Sequence[str], th: Sequence[float], n: int = 9) -> None:
    """가운데서 뻗는 들쭉날쭉한 금"""
    g = np.random.default_rng(seed)
    v = np.full(f.X.shape, -9.0)
    for i in range(n):
        d = i * 360 / n + g.uniform(-10, 10)
        ln = r * (1 if i % 2 else 0.72)
        pts = [(cx, cy)] + [polar(cx, cy, ln * t, d + g.uniform(9, 16) * (1 if j % 2 else -1)) for j, t in enumerate((0.25, 0.5, 0.75, 1.0))]
        dp = dense(pts)
        v = np.maximum(v, tube(f, dp, ws(len(dp), lambda t: w * (1 - t) ** 0.6 + 0.5)))
        fork = dense([pts[2], polar(cx, cy, ln * 0.85, d + 24 * (1 if i % 2 else -1))])
        v = np.maximum(v, tube(f, fork, ws(len(fork), lambda t: w * 0.5 * (1 - t) + 0.5)))
    f.put(v, ramp, th)


def lastblow() -> list[Fx]:
    fs = [Fx(96, 96) for _ in range(8)]
    C = 48
    # 왼쪽에서 몸을 던져 들어온다
    f = fs[0]
    v = tube(f, bez((3, 56), (24, 50), (50, 48), 100), ws(100, spindle(11, 0.88)), None, f.Y + (noise(f, 80, 9, 4) - 0.5) * 4)
    for y0, y1, w in ((40, 42, 2.6), (64, 55, 3), (32, 38, 1.8), (71, 60, 1.8)):
        v = np.maximum(v, tube(f, bez((8, y0), (26, (y0 + y1) / 2), (46, y1), 70), ws(70, spindle(w, 0.7))))
    f.put(v, BLOOD, [0, 0.18, 0.36, 0.54, 0.7, 0.82])
    f = fs[1]
    cracks(f, C, C, 38, 4, 81, BLOOD[:5], [0, 0.2, 0.4, 0.6, 0.8])
    f.put(flames(f, C, C, [(d, 34 if d % 90 == 0 else 22, 5.5) for d in range(0, 360, 45)], 0, 15), FIRE[1:], [0, 0.12, 0.24, 0.36, 0.48, 0.6])

    def boom(f: Fx, R: float, seed: int, ramp: Sequence[str], th: Sequence[float], hole: float) -> None:
        g = np.random.default_rng(seed)
        X = f.X + (noise(f, seed, 8) - 0.5) * 7
        Y = f.Y + (noise(f, seed + 1, 8) - 0.5) * 7
        v = tube(f, [(C, C)], [R * 0.8], X, Y)
        for i in range(11):
            d = i * 360 / 11 + g.uniform(-8, 8)
            v = np.maximum(v, tube(f, [polar(C, C, R * 0.62, d)], [R * g.uniform(0.32, 0.42)], X, Y) * 0.72)
        if hole:
            r = np.hypot(X - C, Y - C)
            v = np.where(r < hole, -1, v)
        f.put(v, ramp, th)

    f = fs[2]
    boom(f, 30, 83, BLOOD, [0, 0.13, 0.27, 0.42, 0.56, 0.7], 0)
    cracks(f, C, C, 45, 3.2, 81, FIRE[2:], [0, 0.3, 0.5, 0.7, 0.85])
    f = fs[3]
    boom(f, 43, 85, BLOOD, [0, 0.12, 0.26, 0.42, 0.55, 0.66], 0)
    cracks(f, C, C, 42, 3, 88, [P["lacquer"][0], P["lacquer"][0]], [0, 0.3], 7)
    f.put(flames(f, C, C, [(d, 24, 5) for d in range(15, 375, 60)], 0, 13), FIRE[3:], [0, 0.18, 0.36, 0.52])
    # 파편 (각도, 거리 비율, 크기)
    flying = [(12, 0.97, 12), (66, 0.95, 9.5), (118, 0.95, 11), (172, 0.96, 12.5), (222, 1.0, 9.5), (268, 0.95, 11), (318, 1.0, 10.5)]

    def shards(f: Fx, r: float, turn: float, scale: float, drop: float = 0) -> None:
        for i, (d, k, s) in enumerate(flying):
            x, y = polar(C, C, r * k, d + turn * 0.12)
            shard(f, x, min(y + drop, 94 - s * scale), s * scale, d + turn * (1 if i % 2 else -1), 90 + i)

    def torn(f: Fx, R: float, w: float, start: float, seed: int, ramp: Sequence[str], th: Sequence[float], gone: float) -> None:
        """가운데가 비면서 바깥으로 찢겨 나가는 불길"""
        X = f.X + (noise(f, seed, 8) - 0.5) * 8
        Y = f.Y + (noise(f, seed + 1, 8) - 0.5) * 8
        f.put(flames(f, C, C, [(i * 30 + 6, R * (1 if i % 2 else 0.82), w) for i in range(12)], 6, 1, X, Y, start), ramp, th)
        f.cut(holes(f, seed + 2, 7) < gone)
        f.clean(8)

    shards(fs[3], 32, 0, 0.85)
    torn(fs[4], 45, 11, 0.24, 86, BLOOD, [0, 0.14, 0.3, 0.48, 0.68, 0.86], 0.2)
    shards(fs[4], 36, 35, 1.0)
    for d in range(20, 380, 60):
        fs[4].spark(*polar(C, C, 12, d), 2, FIRE[2:])
    torn(fs[5], 45, 8.5, 0.45, 86, BLOOD[:5], [0, 0.18, 0.4, 0.62, 0.84], 0.36)
    shards(fs[5], 37, 75, 0.9)
    torn(fs[6], 45, 6, 0.66, 86, BLOOD[:4], [0, 0.25, 0.5, 0.8], 0.5)
    shards(fs[6], 38, 120, 0.72, 3)
    shards(fs[7], 39, 160, 0.42, 7)
    for d, r in ((30, 24), (70, 33), (110, 29), (170, 20), (205, 34), (250, 27), (300, 18)):
        fs[7].spark(*polar(C, C, r, d), 2 if d % 4 else 1, EMBER)
    return fs


# ---------- 연기 ----------

def smoke() -> list[Fx]:
    # 프레임마다 (x, y, 반지름), 뒤에서 앞으로
    keys = [
        [(24, 27, 8), (15, 33, 7), (34, 34, 8), (27, 38, 7), (16, 40, 6)],
        [(26, 16, 9), (14, 21, 8), (36, 24, 8), (22, 27, 11), (9, 34, 7), (38, 36, 8), (17, 39, 8), (28, 40, 7)],
        [(28, 11, 8), (16, 14, 9), (35, 19, 9), (9, 25, 8), (26, 23, 12), (38, 32, 7), (11, 37, 9), (25, 37, 9.5), (36, 40, 6)],
        [(31, 9, 7), (17, 11, 6), (40, 21, 5), (8, 24, 6), (25, 21, 8), (38, 34, 6), (12, 38, 5), (25, 37, 5)],
        [(35, 8, 4.5), (15, 9, 4), (41, 24, 3), (7, 25, 3.5), (25, 17, 3.5), (37, 37, 3), (13, 36, 2.5)],
    ]
    fs = []
    for k, ps in enumerate(keys):
        f = Fx(48, 48)
        cloud(f, ps, SMOKE, 100, 3, 5 if k < 4 else 3)
        fs.append(f)
    for x, y in ((28, 27), (20, 41), (30, 5), (44, 14), (6, 16)):
        fs[4].spark(x, y, 1, SMOKE)
    return fs


def poof() -> list[Fx]:
    fs = [Fx(48, 48) for _ in range(5)]
    f = fs[0]
    f.put(flames(f, 24, 29, [(d + 8, (17, 11, 14)[i % 3], 5) for i, d in enumerate(range(0, 360, 36))], 0, 10), DUST, [0, 0.2, 0.4, 0.62])
    cloud(fs[1], [(17, 19, 8), (31, 20, 9), (10, 29, 7), (39, 30, 6), (24, 26, 11), (15, 36, 7), (33, 37, 7), (24, 39, 6)], DUST, 106, 3)
    cloud(fs[2], [(14, 14, 7), (28, 10, 8), (37, 18, 7), (8, 25, 5), (42, 30, 5), (10, 36, 7), (36, 38, 7), (23, 40, 6)], DUST, 107, 3)
    cloud(fs[3], [(13, 9, 5), (31, 6, 4.5), (42, 15, 4.5), (5, 24, 3.5), (43, 31, 3), (8, 39, 4.5), (38, 41, 4), (22, 43, 3)], DUST, 108, 3, 4)
    for x, y, s in ((19, 25, 2), (27, 22, 1), (30, 30, 2), (22, 32, 1)):
        fs[2].spark(x, y, s, DUST)
    for x, y, s in ((20, 16, 2), (33, 20, 1), (16, 31, 1), (31, 34, 2)):
        fs[3].spark(x, y, s, DUST)
    cloud(fs[4], [(10, 6, 2.6), (43, 11, 2.4), (6, 40, 2.4), (41, 42, 2)], DUST, 109, 4, 2)
    for x, y, s in ((30, 4, 2), (3, 22, 1), (45, 28, 1), (22, 45, 2), (18, 12, 1), (35, 35, 1)):
        fs[4].spark(x, y, s, DUST)
    return fs


# ---------- 기운 ----------

def drain() -> list[Fx]:
    fs = [Fx(64, 64) for _ in range(6)]
    C = 32
    ramp = [P["lacquer"][0], P["red"][0], P["red"][1], P["red"][2], P["red"][3], P["fire"][4]]
    th = [0, 0.18, 0.36, 0.54, 0.74, 0.9]
    # 바깥 반지름, 안쪽 반지름, 굵기, 가운데 구슬
    keys = [(28, 17, 4.6, 0), (28, 8, 5.6, 4), (28, 4, 6, 7), (24, 3, 5.6, 9), (17, 3, 4.6, 8), (0, 0, 0, 5)]
    for k, (ro, ri, w, orb) in enumerate(keys):
        f = fs[k]
        if w:
            v = np.full(f.X.shape, -9.0)
            for i in range(4):
                a0 = i * 90 + k * 47
                span = 80 + (ro - ri) * 6
                pts = [polar(C, C, ro + (ri - ro) * t**0.85, a0 + span * t) for t in np.linspace(0, 1, 110)]
                v = np.maximum(v, tube(f, pts, ws(110, spindle(w * (1 if i % 2 else 0.75), 0.5))))
            f.put(v, ramp, th)
        if orb:
            f.put(tube(f, [(C, C)], [orb]), ramp, [0, 0.12, 0.26, 0.42, 0.56, 0.7])
        # 끌려 들어가는 핏방울
        for i in range(7 if k < 4 else 4):
            r = (29 - k * 4 - (i % 3) * 5)
            if r > 5:
                f.spark(*polar(C, C, r, i * 51 + k * 40 + 20), 2 if i % 2 else 1, ramp[1:5])
    for d, r in ((20, 9), (110, 11), (200, 8), (290, 12)):
        fs[5].spark(*polar(C, C, r, d), 1, ramp)
    return fs


def firebolt() -> list[Fx]:
    fs = [Fx(48, 48) for _ in range(6)]
    f = fs[0]
    Y = f.Y + (noise(f, 110, 7, 4) - 0.5) * 5
    v = tube(f, bez((3, 21), (15, 25), (27, 24), 60), ws(60, lambda t: 1.5 + 9.5 * t**1.3), None, Y)
    f.put(v, FIRE, [0, 0.12, 0.26, 0.42, 0.58, 0.72, 0.86])

    def pop(f: Fx, R: float, core: float, seed: int, ramp: Sequence[str], th: Sequence[float], hole: float, n: int = 9) -> None:
        g = np.random.default_rng(seed)
        X = f.X + (noise(f, seed, 6) - 0.5) * 5
        Y = f.Y + (noise(f, seed + 1, 6) - 0.5) * 5
        v = flames(f, 24, 24, [(i * 360 / n + g.uniform(-9, 9), R * g.uniform(0.8, 1), R * 0.3) for i in range(n)], 16, core, X, Y, 0.3 if hole else 0)
        if hole:
            v = np.where(np.hypot(X - 24, Y - 24) < hole, -1, v)
        f.put(v, ramp, th)

    pop(fs[1], 19, 14, 112, FIRE, [0, 0.08, 0.18, 0.28, 0.38, 0.48, 0.58], 0, 8)
    pop(fs[2], 23, 20, 114, FIRE, [0, 0.1, 0.24, 0.4, 0.55, 0.7, 0.84], 0)
    pop(fs[3], 23, 20, 116, FIRE[:5], [0, 0.1, 0.24, 0.4, 0.62], 8)
    fs[3].cut(holes(fs[3], 118, 5) < 0.25)
    fs[3].clean(5)
    pop(fs[4], 23, 21, 116, FIRE[:4], [0, 0.12, 0.3, 0.5], 13)
    fs[4].cut(holes(fs[4], 119, 5) < 0.5)
    fs[4].clean(4)
    for d, r, s in ((20, 21, 2), (140, 20, 2), (260, 21, 2)):
        fs[2].spark(*polar(24, 24, r, d), s, FIRE[2:])
    for d, r, s in ((0, 10, 2), (75, 8, 1), (160, 12, 2), (250, 9, 1), (310, 16, 2)):
        fs[4].spark(*polar(24, 22, r, d), s, EMBER)
    for i, (d, r) in enumerate(((10, 18), (55, 12), (100, 17), (150, 20), (205, 15), (255, 19), (300, 11), (335, 20))):
        fs[5].spark(*polar(24, 21, r, d), 2 if i % 2 else 1, EMBER)
    return fs


def shock() -> list[Fx]:
    fs = [Fx(48, 64) for _ in range(5)]
    th = [0, 0.22, 0.42, 0.62, 0.8]

    def coil(f: Fx, cy: float, rx: float, ry: float, tilt: float, w: float, seed: int, front: bool) -> None:
        g = np.random.default_rng(seed)
        pts = []
        n = 9
        a0, a1 = (-8, 188) if front else (180, 360)
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            j = g.uniform(1.8, 3.6) * (1 if i % 2 else -1)
            x = 24 + rx * cos(radians(a))
            x += g.uniform(-1.6, 1.6) if 0 < i < n else 0
            pts.append((x, cy + ry * sin(radians(a)) + tilt * (x - 24) + (j if 0 < i < n else 0)))
        dp = dense(pts)
        if front:
            f.put(tube(f, dp, ws(len(dp), lambda t: w * (0.65 + 0.35 * sin(pi * t)))), BOLT, th)
        else:
            f.put(tube(f, dp, [w * 0.55] * len(dp)), BOLT[:3], [0, 0.3, 0.6])

    def bolt(f: Fx, pts: Sequence[Pt], w: float) -> None:
        dp = dense(pts)
        f.put(tube(f, dp, ws(len(dp), lambda t: w * (1 - t * 0.75))), BOLT, th)

    sets = [
        [(28, 15, 5, -0.12, 2.6)],
        [(20, 16, 5, 0.14, 2.6), (39, 17, 5, -0.14, 3.0)],
        [(16, 16, 5, -0.16, 2.8), (32, 19, 6, 0.14, 3.6), (48, 17, 5, -0.12, 3.0)],
        [(18, 13, 4, 0.16, 2.4), (32, 14, 5, -0.14, 2.8), (46, 13, 4, 0.12, 2.4)],
        [(22, 14, 4, -0.1, 1.7), (42, 14, 4, 0.1, 1.7)],
    ]
    for k, s in enumerate(sets):
        for front in (False, True):
            for i, (cy, rx, ry, tilt, w) in enumerate(s):
                coil(fs[k], cy, rx, ry, tilt, w, 130 + k * 7 + i, front)
    bolt(fs[0], [(30, 5), (22, 10), (29, 12), (20, 21), (26, 23), (19, 34)], 4)
    bolt(fs[1], [(20, 3), (26, 9), (20, 11), (25, 18)], 2.6)
    bolt(fs[2], [(41, 30), (44, 24), (41, 22), (45, 15)], 2)
    bolt(fs[2], [(7, 34), (3, 40), (6, 42), (3, 49)], 2)
    bolt(fs[3], [(24, 34), (21, 40), (26, 42), (22, 52)], 2.2)
    f = fs[4]
    f.cut(holes(f, 139, 5) < 0.45)
    f.clean(4)
    for k, ps in {1: ((6, 12, 3), (42, 27, 3), (8, 52, 2)), 2: ((6, 8, 3), (40, 7, 4), (42, 57, 3), (10, 58, 2)),
                  3: ((5, 26, 3), (43, 38, 3), (36, 8, 2), (10, 56, 2)), 4: ((8, 14, 1), (40, 20, 2), (12, 50, 2), (37, 52, 1), (24, 32, 3))}.items():
        for p in ps:
            fs[k].spark(*p, BOLT)
    return fs


def mpup() -> list[Fx]:
    fs = [Fx(48, 64) for _ in range(6)]
    th = [0, 0.2, 0.42, 0.64, 0.84]
    # 줄기 (x, 최고 높이, 굵기, 휘는 위상)
    stems = [(10, 30, 3.6, 0), (38, 34, 3.6, 2), (17, 46, 4.6, 1.2), (31, 50, 4.6, 3.4), (24, 54, 5.6, 5)]
    keys = [(0, 0.28, 12), (0, 0.62, 18), (0, 1.0, 20), (0.22, 1.0, 19), (0.55, 1.05, 16), (0.86, 1.08, 0)]
    for k, (lo, hi, rr) in enumerate(keys):
        f = fs[k]
        if rr:
            ring(f, 24, 57, rr, 4, 2.0 if k < 4 else 1.5, MANA if k < 4 else MANA[:3], [0, 0.25, 0.45, 0.65, 0.85], 180, 360)
        v = np.full(f.X.shape, -9.0)
        for x, h, w, ph in stems:
            pts = [(x + 2.6 * sin(t * 5.5 + ph - k * 1.1) * (0.3 + t), 57 - h * t) for t in np.linspace(lo, min(hi, 1.05), 70)]
            fn = (lambda t, w=w: w * (1 - t) ** 0.55) if lo == 0 else spindle(w * (0.95 if k == 3 else 0.7 if k == 4 else 0.5), 0.4)
            v = np.maximum(v, tube(f, pts, ws(70, fn)))
        f.put(v, MANA, th)
        if rr:
            ring(f, 24, 57, rr, 4, 2.2 if k < 4 else 1.5, MANA if k < 4 else MANA[:3], [0, 0.25, 0.45, 0.65, 0.85], 0, 180)
        if k == 4:
            f.cut(holes(f, 141, 5) < 0.36)
            f.clean(4)
    dots = {0: ((14, 46, 1), (35, 44, 2)), 1: ((8, 32, 2), (40, 28, 2), (24, 18, 1)), 2: ((6, 22, 3), (42, 18, 3), (13, 7, 2), (35, 4, 1)),
            3: ((8, 14, 3), (40, 10, 3), (24, 45, 2), (12, 36, 1)), 4: ((8, 8, 2), (39, 5, 2), (16, 30, 1), (33, 38, 1), (42, 22, 1)),
            5: ((12, 12, 1), (36, 14, 2), (20, 24, 1), (41, 6, 1), (8, 22, 1), (29, 30, 1))}
    for k, ps in dots.items():
        for p in ps:
            fs[k].spark(*p, MANA[1:])
    return fs


def hellfire() -> list[Fx]:
    fs = [Fx(96, 128) for _ in range(9)]
    base = 115.0

    def pillar(f: Fx, k: int, top: float, hw: float, flare: float, bottom: float, ramp: Sequence[str], th: Sequence[float]) -> None:
        """아래에서 위로 흐르는 불기둥. 결은 세로로 긴 노이즈가 만든다"""
        H = base - top
        s = (base - f.Y) / H
        cs = np.clip(s, 0, 1)
        scroll = k * 17
        n = noise(f, 151, 8, 20, oy=scroll) * 0.65 + noise(f, 152, 4.5, 11, oy=scroll * 1.3) * 0.35
        sway = 48 + (1 + 5 * cs) * np.sin(s * 4.6 - k * 1.5)
        dx = f.X - sway
        body = hw * (0.8 + 0.2 * np.sin(cs * 2.6 + 0.4)) * np.clip(1 - cs**2.2, 0, 1) ** 0.6
        wide = body + flare * np.exp(-cs * H / 9)
        v = 1.0 - np.abs(dx) / np.maximum(wide, 0.5) + (n - 0.5) * 0.7
        v = np.where(s > 1, -9, v)
        # 밑동에서 타고 오르는 혀와 꼭대기에서 갈라지는 혀. (좌우 자리, 시작 높이, 끝 높이, 굵기)
        for i, (ox, h0, h1, w) in enumerate(((-1.0, 0.0, 0.3, 0.28), (0.98, 0.0, 0.36, 0.28), (-0.9, 0.02, 0.5, 0.32), (0.88, 0.04, 0.58, 0.32), (-0.8, 0.2, 0.72, 0.32), (0.8, 0.26, 0.8, 0.32), (-0.34, 0.5, 0.93, 0.32), (0.3, 0.52, 0.98, 0.3), (0.0, 0.55, 1.0, 0.34))):
            h1 -= 0.05 * ((i * 2 + k) % 3)
            pts = []
            for t in np.linspace(0, 1, 60):
                h = h0 + (h1 - h0) * t
                pts.append((48 + ox * hw * (1 + 0.1 * sin(pi * t) - 0.22 * t * (h1 > 0.4)) + (1 + 5 * h) * sin(h * 4.6 - k * 1.5) + 3 * t * sin(t * 6 + i * 2 - k), base - H * h))
            lick = tube(f, pts, ws(60, lambda t: hw * w * min(1, 0.5 + t * 2) * (1 - t) ** 0.7))
            v = np.maximum(v, lick * 0.95 + (n - 0.5) * 0.35)
        # 발밑은 둥근 바닥
        rim = max(hw + flare * 0.9, 1)
        v = np.where((f.Y < 2) | (np.abs(f.X - 47.5) > 45), -9, v)
        floor = base + 8.4 * np.sqrt(np.clip(1 - ((f.X - 48) / rim) ** 2, 0, 1))
        v = np.where((f.Y > floor) | (np.abs(f.X - 48) > 46), -9, v)
        if bottom < base:
            v = np.where(f.Y > bottom + (n - 0.5) * 50, -9, v)
        f.put(v, ramp, th)

    th = [0, 0.13, 0.3, 0.5, 0.7, 0.9, 1.08]
    # 갈라진 땅에서 새어 나오는 불빛
    ring(fs[0], 48, 115, 36, 8, 4, FIRE[:6], [0, 0.2, 0.4, 0.6, 0.75, 0.9])
    pillar(fs[0], 0, 78, 24, 10, base, FIRE, th)
    for k, (top, hw, flare) in {1: (46, 27, 15), 2: (14, 28, 16), 3: (4, 31, 13), 4: (3, 32, 12), 5: (3, 32, 11)}.items():
        pillar(fs[k], k, top, hw, flare, base, FIRE, th)
    pillar(fs[6], 6, 3, 30, 12, 92, FIRE[:6], [0, 0.17, 0.38, 0.6, 0.84, 1.05])
    fs[6].cut(noise(fs[6], 156, 8, 15) < 0.26)
    pillar(fs[7], 7, 3, 25, 10, 62, FIRE[:5], [0, 0.2, 0.44, 0.72, 0.95])
    fs[7].cut(noise(fs[7], 157, 8, 14) < 0.42)
    for f in fs[:8]:
        f.clean(9)
    # 꺼져 가는 바닥 불. (x, y, 높이 비율)
    low = ((14, 114, 0.5), (24, 117, 1.0), (33, 121, 0.6), (43, 117, 1.25), (54, 119, 0.8), (62, 117, 1.1), (72, 119, 0.65), (82, 114, 0.45))
    for k, h, w in ((6, 30, 7), (7, 19, 5.5), (8, 10, 3.6)):
        v = np.full(fs[k].X.shape, -9.0)
        for i, (x, y, q) in enumerate(low):
            if k == 8 and i % 3 == 0:
                continue
            lean = (3, -2, 4, -3)[(i + k) % 4]
            pts = bez((x, y), (x + lean, y - h * q * 0.5), (x - lean * 0.6, y - h * q), 40)
            v = np.maximum(v, tube(fs[k], pts, ws(40, lambda t: w * (0.6 + 0.4 * q) * (1 - t) ** 0.7)))
        fs[k].put(v, FIRE[:6] if k < 8 else FIRE[:4], [0, 0.16, 0.34, 0.56, 0.78, 0.92])
    embers = {0: ((30, 98, 2), (66, 94, 2), (48, 74, 1)), 1: ((18, 78, 2), (78, 72, 2), (34, 48, 1), (64, 44, 2)),
              2: ((16, 58, 2), (80, 50, 3), (28, 24, 2), (70, 18, 2)), 3: ((9, 70, 3), (86, 60, 2), (12, 28, 2), (84, 22, 3)),
              4: ((6, 48, 2), (89, 40, 3), (8, 92, 2), (88, 84, 2)), 5: ((8, 34, 3), (88, 26, 2), (7, 74, 2), (89, 66, 2)),
              6: ((12, 20, 2), (84, 14, 2), (14, 60, 2), (82, 52, 2), (48, 96, 2)),
              7: ((18, 12, 2), (78, 24, 2), (24, 46, 1), (72, 62, 2), (44, 84, 2), (58, 94, 1)),
              8: ((26, 14, 1), (62, 8, 2), (40, 34, 2), (74, 42, 1), (30, 62, 2), (56, 70, 1), (68, 88, 2), (36, 98, 1), (50, 50, 1), (18, 84, 1))}
    for k, ps in embers.items():
        for p in ps:
            fs[k].spark(*p, EMBER)
    return fs


def heal() -> list[Fx]:
    fs = [Fx(48, 64) for _ in range(6)]
    th = [0, 0.22, 0.44, 0.66, 0.86]
    # 알갱이 줄이 나선을 그리며 내려와 몸을 감는다. (시작 높이, 끝 높이, 알갱이 크기)
    keys = [(3, 24, 3.1), (4, 42, 3.5), (7, 58, 3.9), (22, 60, 3.6), (40, 60, 2.8), (0, 0, 0)]
    for k, (y0, y1, w) in enumerate(keys):
        f = fs[k]
        if not w:
            continue
        strands = [(HEAL, 0.0), (GOLD[:5], 2 * pi / 3), (HEAL, 4 * pi / 3)]
        for front in (False, True):
            for ramp, ph in strands:
                for y in np.arange(y1, y0, -6.4):
                    a = ph + k * 0.9 + y / 10.5
                    if (sin(a) > 0) != front:
                        continue
                    t = (y - y0) / (y1 - y0)
                    r = w * (0.62 + 0.38 * t) * (1 if front else 0.7)
                    x, yy = 24 + 17 * cos(a), min(y + 2.5 * sin(a), 59)
                    # 꼬리는 지나온 나선 쪽으로 눕는다
                    b = a - 0.2
                    tail = (24 + 17 * cos(b), yy - 3.2)
                    grain = tube(f, dense([(x, yy), tail]), ws(len(dense([(x, yy), tail])), lambda q: r * (1 - q)))
                    f.put(grain, ramp if front else ramp[:3], th if front else [0, 0.3, 0.6])
    # 알갱이 (x, y, 크기, 금빛 여부)
    grains = {
        0: ((24, 6, 4, 1), (14, 22, 3, 0), (34, 24, 3, 1), (24, 30, 2, 0)),
        1: ((23, 14, 4, 0), (9, 40, 3, 1), (38, 43, 3, 0), (26, 47, 2, 1), (40, 8, 2, 0)),
        2: ((24, 24, 4, 1), (7, 18, 3, 0), (41, 28, 3, 1), (24, 44, 4, 0), (12, 6, 2, 1), (38, 8, 2, 0)),
        3: ((24, 12, 3, 0), (9, 10, 2, 1), (39, 14, 3, 0), (24, 34, 4, 1), (7, 28, 3, 0), (41, 44, 3, 1), (16, 50, 2, 0)),
        4: ((14, 22, 3, 1), (35, 18, 3, 0), (24, 36, 3, 0), (8, 40, 2, 1), (41, 34, 2, 0), (28, 8, 1, 1)),
        5: ((12, 34, 2, 0), (35, 30, 2, 1), (24, 46, 3, 0), (9, 54, 1, 1), (39, 52, 2, 0), (20, 20, 1, 1), (30, 57, 1, 0)),
    }
    for k, ps in grains.items():
        for x, y, s, g in ps:
            fs[k].spark(x, y, s, GOLD if g else HEAL)
    return fs


GLYPH = [
    ".....##.....",
    ".##########.",
    ".....##.....",
    "..########..",
    "..#......#..",
    "..#.####.#..",
    "..#......#..",
    "..########..",
    "....#..#....",
    "...##..##...",
    ".###....###.",
    ".#........#.",
]


def curse() -> list[Fx]:
    """머리 위 부적 문양이 내려와 고리로 몸을 조인다"""
    fs = [Fx(48, 64) for _ in range(6)]
    th = [0, 0.22, 0.44, 0.66, 0.86]

    def glyph(f: Fx, cy: int, c: str) -> None:
        for dx, dy, col in ((1, 1, CURSE[0]), (0, 0, c)):
            for j, row in enumerate(GLYPH):
                for i, ch in enumerate(row):
                    if ch == "#":
                        f.px(18 + i + dx, cy - 6 + j + dy, col)

    def seal(f: Fx, cy: float, r: float, spike: float, w: float, turn: float) -> None:
        """가시 돋친 둥근 테"""
        v = tube(f, [polar(24, cy, r, a) for a in np.linspace(0, 360, 220)], [w] * 220)
        for i in range(8):
            a = i * 45 + turn
            pts = dense([polar(24, cy, r, a), polar(24, cy, r + spike, a + 10)])
            v = np.maximum(v, tube(f, pts, ws(len(pts), lambda t: 2.8 * (1 - t) + 0.4)))
        f.put(v, CURSE, th)

    # 몸을 감는 띠: 뒤쪽은 어둡고 앞쪽은 밝다
    def bands(f: Fx, ys: Sequence[float], rx: float, ry: float, w: float, front: bool) -> None:
        for i, y in enumerate(ys):
            tilt = 3 if i % 2 else -3
            pts = [(24 + rx * cos(a), y + ry * sin(a) + tilt * cos(a)) for a in np.linspace(0 if front else pi, pi if front else 2 * pi, 90)]
            f.put(tube(f, pts, [w if front else w * 0.7] * 90), CURSE if front else CURSE[:3], th if front else [0, 0.35, 0.7])

    seal(fs[0], 17, 11, 3, 2.4, 0)
    glyph(fs[0], 17, CURSE[3])
    seal(fs[1], 18, 14, 4, 3.0, 12)
    glyph(fs[1], 18, CURSE[4])
    # 내려앉으며 테가 띠로 풀린다
    bands(fs[2], (30, 44), 19, 5, 2.6, False)
    seal(fs[2], 23, 13, 5, 3.0, 24)
    bands(fs[2], (30, 44), 19, 5, 2.6, True)
    glyph(fs[2], 23, CURSE[4])
    bands(fs[3], (18, 32, 46), 18, 5, 3.4, False)
    bands(fs[3], (18, 32, 46), 18, 5, 3.4, True)
    fs[3].put(tube(fs[3], [(24, 32)], [11.5]), CURSE[:3], [0, 0.1, 0.22])
    glyph(fs[3], 32, CURSE[4])
    f = fs[4]
    bands(f, (21, 32, 43), 12, 4, 3.2, False)
    f.put(flames(f, 24, 32, [(d, 21 if d % 90 == 0 else 15, 4) for d in range(0, 360, 45)], 0, 10), [*CURSE, WHITE], [0, 0.12, 0.26, 0.42, 0.58, 0.72])
    bands(f, (21, 43), 12, 4, 3.2, True)
    f = fs[5]
    ring(f, 24, 32, 17, 17, 2.4, CURSE[:4], [0, 0.3, 0.55, 0.8])
    f.cut(holes(f, 171, 5) < 0.52)
    f.clean(4)
    for x, y, s in ((24, 32, 3), (12, 14, 2), (36, 12, 1), (8, 46, 1), (38, 50, 2), (22, 54, 1), (30, 24, 1)):
        f.spark(x, y, s, CURSE)
    for k, ps in {0: ((8, 30, 1), (40, 32, 2)), 1: ((6, 38, 2), (41, 36, 2), (24, 40, 1)), 2: ((8, 50, 2), (39, 52, 2))}.items():
        for p in ps:
            fs[k].spark(*p, CURSE)
    return fs


def vajra() -> list[Fx]:
    """범종 모양 기운"""
    fs = [Fx(64, 80) for _ in range(6)]
    CX = 31.5

    def half(s: np.ndarray, W: float) -> np.ndarray:
        s = np.clip(s, 0, 1)
        dome = np.sqrt(np.clip(1 - (1 - np.clip(s / 0.2, 0, 1)) ** 2, 0, 1))
        return W * dome * (0.80 + 0.2 * np.sin(np.clip(s, 0, 1) * 2.0))

    def bell(f: Fx, top: float, bot: float, W: float, mode: str, sheen: float = 0) -> None:
        s = (f.Y - top) / (bot - top)
        hw = half(s, W)
        u = (f.X - CX) / np.maximum(hw, 0.5)
        lip = bot - 0 + 2.4 * np.sqrt(np.clip(1 - u**2, 0, 1))
        on = (s >= 0) & (f.Y <= lip) & (np.abs(u) <= 1)
        edge = hw - np.abs(f.X - CX)
        sy = np.clip(s, 0, 1)
        bow = sy - 0.02 * (1 - u**2)
        band = np.zeros(on.shape, bool)
        for a, b in ((0.2, 0.27), (0.86, 0.95)):
            band |= (bow > a) & (bow < b)
        # 연꽃 자리: 가운데 둥근 문양
        cy = top + (bot - top) * 0.62
        d = np.hypot(f.X - CX, f.Y - cy)
        lotus = d < W * 0.27
        petal = d < W * 0.27 * (0.72 + 0.28 * np.cos(np.arctan2(f.Y - cy, f.X - CX) * 8))
        # 젖꼭지 장식 아홉 개씩 두 칸
        stud = np.zeros(on.shape, bool)
        for sx in (-1, 1):
            for i in range(3):
                for j in range(2):
                    x0 = CX + sx * W * (0.26 + i * 0.2)
                    y0 = top + (bot - top) * (0.35 + j * 0.09)
                    stud |= (np.abs(f.X - round(x0) - 0.5) < 1) & (np.abs(f.Y - round(y0) - 0.5) < 1)
        if mode == "solid":
            v = 1 - np.abs(u + 0.32) * 0.95
            f.fill(on, GOLD[0])
            for c, t in ((GOLD[1], 0.12), (GOLD[2], 0.38), (GOLD[3], 0.62), (GOLD[4], 0.82), (GOLD[5], 0.93)):
                f.fill(on & (v > t), c)
            f.fill(on & band, GOLD[1])
            f.fill(on & band & (v > 0.45), GOLD[2])
            f.fill(on & lotus, GOLD[1])
            f.fill(on & petal, GOLD[4])
            f.fill(on & (d < 1.8), GOLD[1])
            f.fill(on & stud, GOLD[1])
        else:
            t = 3.4 if mode == "bright" else 2.4
            f.fill(on & ((edge < t) | (s * (bot - top) < 2) | (f.Y > lip - t)), GOLD[1])
            f.fill(on & (edge < t - 0.9) & (edge > 0.4), GOLD[3])
            f.fill(on & (edge < 1.8) & (edge > 0.7) & (u < 0), WHITE if mode == "bright" else GOLD[4])
            f.fill(on & band, GOLD[2])
            f.fill(on & band & (u < 0.2) & (u > -0.8), GOLD[3])
            f.fill(on & petal & (d > 2.4), GOLD[2] if mode != "bright" else GOLD[3])
            f.fill(on & stud, GOLD[3])
            # 둥근 몸통을 타고 흐르는 빛
            if sheen:
                for du, s0, s1, tk in ((0, 0.3, 0.83, 0.05), (0.13, 0.46, 0.78, 0.025), (-0.03, 0.06, 0.17, 0.05)):
                    f.fill(on & (np.abs(u - sheen - du) < tk) & (sy > s0) & (sy < s1), GOLD[4])
        # 용뉴(고리)
        for a in ((-3, 0), (-3, -1), (-3, -2), (-2, -3), (-1, -4), (0, -4), (1, -4), (2, -3), (3, -2), (3, -1), (3, 0)):
            x, y = CX + 0.5 + a[0], top + a[1]
            f.px(x, y, GOLD[3] if a[0] <= 0 else GOLD[1])
            f.px(x - (1 if a[0] > 0 else -1 if a[0] < 0 else 0), y, GOLD[2])

    bell(fs[0], 7, 36, 17, "line")
    for x, y0, y1 in ((16, 42, 54), (24, 44, 62), (32, 42, 58), (40, 44, 64), (48, 42, 52)):
        fs[0].put(tube(fs[0], dense([(x, y0), (x, y1)]), [1.2] * 99), GOLD[1:4], [0, 0.3, 0.7])
    bell(fs[1], 6, 56, 23, "bright", -0.6)
    bell(fs[2], 6, 73, 28, "solid")
    bell(fs[3], 6, 73, 28, "bright", -0.66)
    bell(fs[4], 6, 73, 28, "line", 0.6)
    bell(fs[5], 6, 73, 28, "line")
    fs[5].cut(holes(fs[5], 181, 6) < 0.52)
    fs[5].clean(4)
    for x, y, s in ((5, 24, 4), (59, 16, 4), (59, 52, 3), (4, 60, 3)):
        fs[2].spark(x, y, s, GOLD)
    for x, y, s in ((5, 40, 3), (58, 30, 3), (50, 10, 2)):
        fs[3].spark(x, y, s, GOLD)
    for x, y, s in ((8, 20, 1), (57, 40, 2), (5, 56, 2), (32, 40, 3), (46, 22, 1)):
        fs[5].spark(x, y, s, GOLD)
    return fs


# ---------- 여우불 ----------

def wisp(f: Fx, x: float, y: float, r: float, tx: float, ty: float) -> np.ndarray:
    """물방울 모양 도깨비불. (tx, ty)는 꼬리가 향하는 곳까지의 차이"""
    bend = (x + tx * 0.35 - ty * 0.22, y + ty * 0.55 + tx * 0.22)
    pts = bez((x, y), bend, (x + tx, y + ty), 40)
    return tube(f, pts, ws(40, lambda t: r * (1 - t) ** 0.9))


def orbit(f: Fx, cx: float, cy: float, rx: float, ry: float, n: int, rot: float, r: float, trail: float) -> np.ndarray:
    v = np.full(f.X.shape, -9.0)
    for i in range(n):
        a = rot + i * 360 / n
        rad = radians(a)
        x, y = cx + rx * cos(rad), cy + ry * sin(rad)
        v = np.maximum(v, wisp(f, x, y, r, 0, -r * 2.1))
        if trail:
            pts = [(cx + rx * cos(radians(a - t)), cy + ry * sin(radians(a - t))) for t in np.linspace(0, trail, 60)]
            v = np.maximum(v, tube(f, pts, ws(60, lambda t: r * 0.72 * (1 - t))) * 0.6)
    return v


def foxfire() -> list[Fx]:
    fs = [Fx(48, 48) for _ in range(6)]
    th = [0, 0.18, 0.4, 0.62, 0.82]
    fs[0].put(orbit(fs[0], 24, 27, 14, 11, 3, -90, 6, 40), FOX, th)
    fs[1].put(orbit(fs[1], 24, 27, 14, 11, 3, -20, 6.6, 75), FOX, th)
    fs[2].put(np.maximum(orbit(fs[2], 24, 27, 9, 7, 3, 50, 7.4, 90), tube(fs[2], [(24, 26)], [9])), FOX, th)

    def pop(f: Fx, R: float, w: float, core: float, start: float, seed: int, ramp: Sequence[str], nth: Sequence[float]) -> None:
        X = f.X + (noise(f, seed, 6) - 0.5) * 4
        Y = f.Y + (noise(f, seed + 1, 6) - 0.5) * 4
        f.put(flames(f, 24, 24, [(i * 45 + 8, R * (1 if i % 2 else 0.8), w) for i in range(8)], 34, core, X, Y, start), ramp, nth)

    pop(fs[3], 23, 7, 16, 0, 192, FOX, [0, 0.14, 0.32, 0.5, 0.66])
    pop(fs[4], 23, 5, 1, 0.45, 194, FOX, [0, 0.22, 0.5, 0.8, 0.95])
    fs[4].cut(holes(fs[4], 196, 5) < 0.3)
    fs[4].clean(4)
    for d, r, s in ((30, 8, 2), (150, 10, 3), (270, 7, 2)):
        fs[4].spark(*polar(24, 23, r, d), s, FOX)
    for i, (d, r) in enumerate(((0, 18), (45, 12), (95, 19), (140, 14), (190, 19), (240, 11), (285, 19), (330, 15))):
        fs[5].spark(*polar(24, 21, r, d), 2 if i % 2 else 1, FOX[:4])
    return fs


def foxstorm() -> list[Fx]:
    fs = [Fx(128, 96) for _ in range(8)]
    CX, CY = 64, 50
    th = [0, 0.18, 0.4, 0.62, 0.82]
    keys = [(49, 32, 8, 0, 8.5, 26), (49, 33, 8, 26, 9, 38), (43, 28, 8, 58, 9, 46), (28, 18, 8, 98, 10, 60)]
    for k, (rx, ry, n, rot, r, trail) in enumerate(keys):
        f = fs[k]
        v = orbit(f, CX, CY, rx, ry, n, rot, r, trail)
        if k:
            v = np.maximum(v, orbit(f, CX, CY, rx * 0.5, ry * 0.5, 4, -rot * 1.6 + 20, r * 0.75, trail * 1.4))
        if k == 3:
            v = np.maximum(v, tube(f, [(CX, CY)], [20]))
        f.put(v, FOX, th)

    # 아홉 꼬리처럼 갈라지는 폭발
    def tails(f: Fx, R: float, w: float, core: float, start: float, rot: float, warp: float) -> np.ndarray:
        X = (f.X - CX) / 1.36 + CX + (noise(f, 201, 8) - 0.5) * warp
        Y = f.Y + (noise(f, 202, 8) - 0.5) * warp
        return flames(f, CX, 48, [(rot + i * 40, R * (1 if i % 2 else 0.88), w) for i in range(9)], 38, core, X, Y, start)

    fs[4].put(tails(fs[4], 40, 12, 32, 0, -90, 5), FOX, [0, 0.13, 0.3, 0.48, 0.66])
    fs[5].put(tails(fs[5], 46, 12, 1, 0.3, -72, 6), FOX, [0, 0.16, 0.38, 0.6, 0.8])
    for d in range(0, 360, 60):
        fs[5].spark(*polar(CX, 48, 16, d, 0.7), 4 if d % 120 else 3, FOX)
    fs[6].put(tails(fs[6], 46, 8, 1, 0.55, -58, 7), FOX, [0, 0.24, 0.52, 0.8, 0.95])
    fs[6].cut(holes(fs[6], 204, 6) < 0.4)
    fs[6].clean(6)
    g = np.random.default_rng(205)
    for k, n in ((6, 9), (7, 18)):
        for i in range(n):
            r = g.uniform(0.35, 0.95)
            a = i * 360 / n + g.uniform(-10, 10)
            fs[k].spark(CX + 57 * r * cos(radians(a)), 46 + 41 * r * sin(radians(a)), (2, 1, 3)[i % 3] if k == 6 else (2, 1)[i % 2], FOX[:4])
    f = fs[7]
    v = np.full(f.X.shape, -9.0)
    for x, y in ((22, 34), (104, 30), (64, 18), (36, 70), (92, 72)):
        v = np.maximum(v, wisp(f, x, y, 3.4, 0, -7))
    f.put(v, FOX[:4], [0, 0.25, 0.5, 0.75])
    return fs


# ---------- 레벨업 ----------

def levelup() -> list[Fx]:
    fs = [Fx(64, 80) for _ in range(7)]
    # 빛줄기 (x, 높이, 굵기)
    beams = [(6, 24, 1.8), (11, 46, 2.6), (18, 34, 2.2), (25, 60, 3.6), (33, 68, 4.4), (41, 52, 3.2), (47, 36, 2.2), (53, 48, 2.6), (58, 26, 1.8)]
    rth = [0, 0.18, 0.36, 0.54, 0.7, 0.85]
    # 고리 반지름, 고리 굵기, 빛줄기 아래, 위 비율, 굵기 배율
    keys = [(13, 3.4, 0, 0.16, 1.0), (22, 3.8, 0, 0.5, 1.0), (26, 4.0, 0, 0.88, 1.0), (27, 4.0, 0, 1.0, 1.25), (28, 3.0, 0.2, 1.0, 0.9), (29, 2.0, 0.55, 1.0, 0.6), (0, 0, 0, 0, 0)]
    for k, (r, w, lo, hi, m) in enumerate(keys):
        f = fs[k]
        if not r:
            continue
        ring(f, 32, 70, r, r * 0.19, w * 0.8, GOLD[:5], rth, 180, 360)
        for x, h, bw in beams:
            if abs(x - 32) > r:
                continue
            y0, y1 = 70 - h * lo, 70 - h * hi
            fn = (lambda t, q=bw * m: q * (1 - t) ** 0.55) if lo == 0 else spindle(bw * m, 0.45)
            f.put(tube(f, dense([(x, y0), (x, y1)]), ws(len(dense([(x, y0), (x, y1)])), fn)), GOLD[1:], [0, 0.2, 0.42, 0.6, 0.78])
        # 줄기 사이로 먼저 솟는 가는 빛
        if 1 <= k <= 4:
            for i, (x, y) in enumerate(((8, 40), (15, 26), (21, 14), (29, 8), (37, 10), (44, 20), (50, 12), (56, 34))):
                top = y + (3 - k) * 11 + (i % 3) * 3
                if top > 5 and top < 56:
                    f.put(tube(f, dense([(x, top), (x, top + 9)]), ws(len(dense([(x, top), (x, top + 9)])), spindle(1.3, 0.4))), GOLD[2:5], [0, 0.35, 0.7])
        ring(f, 32, 70, r, r * 0.19, w, GOLD, rth, 0, 180)
        if k == 5:
            f.cut(holes(f, 213, 5) < 0.42)
            f.clean(4)
    sp = {0: ((22, 60, 2), (42, 58, 3)), 1: ((12, 48, 3), (52, 46, 3), (32, 28, 2)), 2: ((10, 34, 4), (54, 30, 4), (18, 14, 3), (46, 10, 3)),
          3: ((7, 24, 4), (57, 20, 4), (16, 8, 3), (49, 5, 3), (28, 40, 2)), 4: ((9, 14, 3), (55, 12, 4), (20, 22, 2), (45, 28, 3), (27, 60, 2)),
          5: ((12, 10, 2), (52, 7, 3), (22, 34, 2), (43, 44, 2), (33, 56, 1)), 6: ((14, 12, 1), (50, 9, 2), (24, 22, 1), (40, 30, 2), (31, 8, 3), (18, 44, 1), (46, 56, 1), (32, 48, 1))}
    for k, ps in sp.items():
        for p in ps:
            fs[k].spark(*p, GOLD)
    return fs


# ---------- 내보내기 ----------

EFFECTS: list[tuple[str, Callable[[], list[Fx]], int]] = [
    ("slash", slash, 14), ("bigslash", bigslash, 14), ("taegeuk", taegeuk, 12), ("lastblow", lastblow, 12), ("dance", dance, 14),
    ("smoke", smoke, 9), ("drain", drain, 11), ("firebolt", firebolt, 13), ("shock", shock, 12), ("mpup", mpup, 10),
    ("hellfire", hellfire, 12), ("heal", heal, 10), ("curse", curse, 9), ("vajra", vajra, 9), ("foxfire", foxfire, 11),
    ("foxstorm", foxstorm, 11), ("claw", claw, 14), ("bite", bite, 11), ("levelup", levelup, 10), ("poof", poof, 11),
]


def build() -> tuple[Image.Image, dict[str, dict[str, int]], dict[str, list[int]]]:
    rows, meta, lost, y = [], {}, {}, 0
    for name, fn, fps in EFFECTS:
        frames = [f.out() for f in fn()]
        w, h = frames[0][0].size
        strip = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
        for i, (im, _) in enumerate(frames):
            assert im.getbbox(), f"빈 프레임: {name} {i}"
            strip.paste(im, (i * w, 0))
        rows.append(strip)
        meta[name] = {"x": 0, "y": y, "w": w, "h": h, "frames": len(frames), "fps": fps}
        lost[name] = [n for _, n in frames]
        y += h
    im = Image.new("RGBA", (max(r.width for r in rows), y), (0, 0, 0, 0))
    for r, m in zip(rows, meta.values()):
        im.paste(r, (0, m["y"]))
    return im, meta, lost


def main() -> None:
    im, meta, lost = build()
    bad = off_palette(im)
    assert not bad, f"공용 색이 아님: {bad}"
    clipped = {k: v for k, v in lost.items() if any(v)}
    assert not clipped, f"프레임 밖으로 잘림: {clipped}"
    save(im, "fx.png", meta)
    print(f"fx.png {im.width}x{im.height}, 효과 {len(meta)}개")
    if len(sys.argv) > 1:  # 미리보기 폴더를 주면 효과별 확대본을 만든다
        for name, m in meta.items():
            strip = im.crop((0, m["y"], m["w"] * m["frames"], m["y"] + m["h"]))
            for tag, bg in (("dark", "#241c1c"), ("grass", "#4c5c2c")):
                preview(strip, Path(sys.argv[1]) / f"fx_{name}_{tag}.png", 3 if m["w"] >= 96 else 4, bg, (m["w"], m["h"]))


if __name__ == "__main__":
    main()
