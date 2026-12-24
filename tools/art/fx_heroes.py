"""새 기술과 합격기의 효과 → public/assets/fx2.png, fx2.json

- 형식과 화판은 fx.py와 같다. 효과 하나가 가로 띠 하나.
- 외곽선 없음, 반투명 없음. 사라질 때는 조각과 점으로 흩어진다.
- 땅에 서는 효과는 바닥선 아래로 8~12px만 남긴다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heroes_battle as hb  # noqa: E402
from fx import (AURA, BLADE, EMBER, FIRE, GOLD, HEAL, M, P, RED, SMOKE, WHITE, Fx, Pt,  # noqa: E402
                bez, dense, flames, holes, noise, polar, spindle, ws)
from pix import off_palette, save  # noqa: E402

VENOM = [P["purple"][0], P["heal"][0], P["heal"][1], P["heal"][2], P["heal"][3], WHITE]
ICE = [P["blue"][1], P["blue"][2], P["blue"][3], P["blue"][4], P["foxfire"][3], WHITE]
HOLY = [P["steel"][1], P["steel"][2], P["steel"][3], P["steel"][4], WHITE]
STORM = [P["night"][1], P["night"][2], P["night"][3], P["night"][4]]
STORM_LIT = [P["night"][2], P["night"][3], P["night"][4], P["steel"][4]]
STONE = [P["rock"][0], P["rock"][2], P["rock"][3], P["rock"][4], P["rock"][5]]
T5 = [0, 0.2, 0.4, 0.6, 0.8]
T6 = [0, 0.17, 0.34, 0.51, 0.68, 0.84]
NONE = -9.0


# ---------- 바탕 도구 ----------

def tube(f: Fx, pts: Sequence[Pt], w: Sequence[float], X: np.ndarray | None = None, Y: np.ndarray | None = None, pad: int = 9) -> np.ndarray:
    """fx.tube와 같은 획. 점 둘레만 계산해 큰 화판에서도 빠르다"""
    moved = X is not None or Y is not None
    X = f.X if X is None else X
    Y = f.Y if Y is None else Y
    v = np.full(X.shape, NONE)
    for (x, y), r in zip(pts, w):
        if r <= 0.25:
            continue
        q = r + (pad if moved else 1)
        s = np.s_[max(0, int(y - q) + M) : max(0, int(y + q) + M + 2), max(0, int(x - q) + M) : max(0, int(x + q) + M + 2)]
        v[s] = np.maximum(v[s], 1 - np.hypot(X[s] - x, Y[s] - y) / r)
    return v


def line(f: Fx, pts: Sequence[Pt], fn: Callable[[float], float] | float) -> np.ndarray:
    d = dense(pts)
    return tube(f, d, [fn] * len(d) if isinstance(fn, (int, float)) else ws(len(d), fn))


def poly(f: Fx, pts: Sequence[Pt]) -> np.ndarray:
    im = Image.new("1", (f.w + 2 * M, f.h + 2 * M))
    ImageDraw.Draw(im).polygon([(round(x) + M, round(y) + M) for x, y in pts], fill=1)
    return np.array(im, bool)


def rim(mask: np.ndarray) -> np.ndarray:
    """덩어리 바깥 1px"""
    g = mask.copy()
    g[1:] |= mask[:-1]
    g[:-1] |= mask[1:]
    g[:, 1:] |= mask[:, :-1]
    g[:, :-1] |= mask[:, 1:]
    return g & ~mask


def warped(f: Fx, seed: int, size: float, amp: float) -> tuple[np.ndarray, np.ndarray]:
    return f.X + (noise(f, seed, size) - 0.5) * amp, f.Y + (noise(f, seed + 1, size) - 0.5) * amp


def tear(f: Fx, seed: int, size: float, gone: float, least: int = 5) -> None:
    """구멍을 뚫어 흩어지게 한다"""
    f.cut(holes(f, seed, size) < gone)
    f.clean(least)


def fray(f: Fx, seed: int, gone: float, least: int = 6) -> None:
    """빛기둥을 세로 결로 풀어 흩는다"""
    f.cut(noise(f, seed, 2.6, 30) * 0.75 + noise(f, seed + 1, 5, 12) * 0.25 < gone)
    f.clean(least)


def dots(f: Fx, ps: Sequence[tuple[float, float, int]], ramp: Sequence[str]) -> None:
    for x, y, s in ps:
        f.spark(x, y, s, ramp)


def arc_ring(f: Fx, cx: float, cy: float, rx: float, ry: float, w: float, ramp: Sequence[str], th: Sequence[float] = T5,
             a0: float = 0, a1: float = 360) -> None:
    n = int((rx + ry) * 4) + 8
    f.put(tube(f, [(cx + rx * cos(radians(a)), cy + ry * sin(radians(a))) for a in np.linspace(a0, a1, n)], [w] * n), ramp, th)


def zigzag(a: Pt, b: Pt, n: int, amp: float, seed: int) -> list[Pt]:
    """a에서 b까지 들쭉날쭉 꺾이는 번개 길"""
    g = np.random.default_rng(seed)
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = float(np.hypot(dx, dy))
    nx, ny = -dy / ln, dx / ln
    res = [a]
    side = 1 if g.random() < 0.5 else -1
    for i in range(1, n):
        t = (i + g.uniform(-0.34, 0.34)) / n
        q = amp * g.uniform(0.3, 1.0) * side
        side = -side
        res.append((a[0] + dx * t + nx * q, a[1] + dy * t + ny * q))
    return res + [b]


def billow(f: Fx, puffs: Sequence[tuple[float, float, float]], ramp: Sequence[str], seed: int, warp: float = 2.2, least: int = 6) -> None:
    """뭉게구름. 뒤(위)에서 앞(아래)으로 둥근 송이를 겹친다. 송이 가장자리에 작은 송이가 돋는다"""
    X, Y = warped(f, seed, 7, warp)
    g = np.random.default_rng(seed)
    bumps = [[(float(g.uniform(150, 390)), float(g.uniform(0.34, 0.5))) for _ in range(4)] for _ in puffs]
    crest = float(np.median([y for _, y, _ in puffs]))
    for (x, y, r), bs in sorted(zip(puffs, bumps), key=lambda p: p[0][1]):
        parts = [(x, y, r)] + ([(*polar(x, y, r * 0.78, a), r * q) for a, q in bs] if r > 5 else [])
        for c, k, o in zip(ramp, (1.0, 0.92, 0.7, 0.36), (0.0, 0.1, 0.27, 0.45)):
            on = np.zeros(X.shape, bool)
            for i, (px, py, pr) in enumerate(parts):
                # 가장 밝은 빛은 위쪽 송이에만 맺힌다
                if k < 0.5 and (i or y > crest):
                    continue
                on |= np.hypot(X - px + pr * o * 0.8, Y - py + pr * o) < pr * k
            f.fill(on, c)
    f.clean(least)


def bolt_path(a: Pt, b: Pt, n: int, amp: float, seed: int) -> list[Pt]:
    """길게 비스듬히 내려오다 짧게 되꺾이는 번개 길"""
    g = np.random.default_rng(seed)
    side = 1 if g.random() < 0.5 else -1
    res = [a]
    for i in range(n):
        t0, t1 = (i + g.uniform(0.62, 0.8)) / n, (i + 1) / n
        q0, q1 = amp * g.uniform(0.6, 1.0) * side, -amp * g.uniform(0.15, 0.6) * side
        for t, q in ((t0, q0), (t1, q1)):
            res.append((a[0] + (b[0] - a[0]) * t + q, a[1] + (b[1] - a[1]) * t))
    return res[:-1] + [b]


def bolt(f: Fx, path: Sequence[Pt], w: Callable[[float], float], ramp: Sequence[str], lims: Sequence[float] = (1, 0.78, 0.58, 0.4)) -> None:
    """모서리가 날카로운 번개. w는 위에서 아래로 가는 굵기(반지름)"""
    p = np.array(path, float)
    d = np.diff(p, axis=0)
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1])[:, None], 1e-6)
    nm = np.stack([-d[:, 1], d[:, 0]], 1)
    joint = [nm[0]]
    for u, v in zip(nm, nm[1:]):
        m = u + v
        m = m / max(float(np.hypot(*m)), 1e-6)
        joint.append(m * min(1.9, 1 / max(0.3, float(m @ u))))
    joint.append(nm[-1])
    r = [w(t) for t in np.linspace(0, 1, len(p))]
    for c, q in zip(ramp, lims):
        on = np.zeros(f.X.shape, bool)
        for i in range(len(p) - 1):
            a, b = joint[i] * r[i] * q, joint[i + 1] * r[i + 1] * q
            on |= poly(f, [p[i] + a, p[i + 1] + b, p[i + 1] - b, p[i] - a])
        f.fill(on, c)


def pyre(f: Fx, cx: float, base: float, H: float, hw: float, k: int, ramp: Sequence[str], th: Sequence[float], seed: int, low: float = 0.45) -> None:
    """발밑에서 타오르는 불길. 양옆이 높고 가운데가 낮아(low) 몸을 가리지 않는다"""
    lean = (base - f.Y) / H
    x = (f.X - cx - 2.5 * lean * np.sin(lean * 5 - k * 1.5)) / hw
    # 위로 갈수록 안쪽으로 오므라든다
    x = x / np.maximum(1 - 0.3 * np.clip(lean, 0, 1) ** 1.5, 0.2)
    tips = noise(f, seed + 2, 5, 900, ox=k * 2.1)
    n = noise(f, seed, 5, 13, oy=k * 12) * 0.65 + noise(f, seed + 1, 3, 7, oy=k * 16) * 0.35
    h = H * (low + (1 - low) * np.clip(np.abs(x) / 0.72, 0, 1) ** 2.2) * (0.62 + 0.62 * tips)
    v = np.minimum(1.12 - ((base - f.Y) / h) + (n - 0.5) * 0.7, (1.05 - np.abs(x)) * 4)
    floor = base + hw * 0.22 * np.sqrt(np.clip(1 - ((f.X - cx) / hw) ** 2, 0, 1))
    v = np.where((f.Y > floor) | (f.Y < 3), NONE, v)
    f.put(v, ramp, th)
    f.clean(6)


def rock(f: Fx, x: float, y: float, r: float, turn: float, seed: int) -> None:
    """모난 돌. 왼쪽 위가 밝다"""
    g = np.random.default_rng(seed)
    n = 6
    pts = [polar(x, y, r * g.uniform(0.75, 1.1), turn + i * 360 / n + g.uniform(-12, 12)) for i in range(n)]
    on = poly(f, pts)
    s = ((f.X - x) + (f.Y - y) * 1.3) / max(r, 1)
    f.fill(rim(on), STONE[0])
    f.fill(on, STONE[1])
    f.fill(on & (s < 0.45), STONE[2])
    f.fill(on & (s < -0.1), STONE[3])
    f.fill(on & (s < -0.75), STONE[4])


GLYPHS = {
    # 부적 글자는 뒤집혀도 같도록 좌우가 대칭인 것만 쓴다
    "king": ["##########", "##########", "....##....", "....##....", ".########.", ".########.", "....##....", "....##....", "##########", "##########"],
    "sky": [".##########.", ".##########.", ".....##.....", ".....##.....", "############", "############", "....####....", "...##..##...",
            "..##....##..", ".##......##.", "##........##"],
}


def glyph(f: Fx, name: str, cx: float, cy: float, c: str, shade: str | None = None, size: int = 1) -> None:
    rows = GLYPHS[name]
    x0, y0 = round(cx - len(rows[0]) * size / 2), round(cy - len(rows) * size / 2)
    for d, col in ((1, shade), (0, c)):
        if col:
            for j in range(len(rows) * size):
                for i in range(len(rows[0]) * size):
                    if rows[j // size][i // size] == "#":
                        f.px(x0 + i + d, y0 + j + d, col)


def seal_floor(f: Fx, cx: float, cy: float, rx: float, ry: float, rot: float, w: float, ramp: Sequence[str]) -> None:
    """바닥에 누운 팔괘 고리"""
    th = T5[: len(ramp)]
    arc_ring(f, cx, cy, rx, ry, w, ramp, th)
    arc_ring(f, cx, cy, rx * 0.6, ry * 0.6, w * 0.7, ramp[:-1], th[:-1])
    for i in range(8):
        a = rot + i * 45
        for j, q in enumerate((0.7, 0.8, 0.9)):
            broken = (0b10110010 >> ((i * 3 + j) % 8)) & 1
            for lo, hi in ((-11, -3), (3, 11)) if broken else ((-11, 11),):
                pts = [(cx + rx * q * cos(radians(a + t)), cy + ry * q * sin(radians(a + t))) for t in np.linspace(lo, hi, 14)]
                for x, y in pts:
                    f.px(x, y, ramp[-2])


def motes(f: Fx, seed: int, k: int, n: int, box: tuple[float, float, float, float], ramps: Sequence[Sequence[str]], top: int = 4, rise: float = 5) -> None:
    """떠오르며 반짝이는 알갱이. rise가 음수면 가라앉는다"""
    g = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    for i in range(n):
        x, y, sp, ph = g.uniform(x0, x1), g.uniform(0, y1 - y0), g.uniform(0.6, 1.3), int(g.integers(0, 4))
        yy = y1 - (y + k * rise * sp) % (y1 - y0)
        xx = min(max(x + 1.6 * sin(k * 0.9 + ph), x0), x1)
        f.spark(xx, yy, min(top, (2, 3, 1, 4)[(ph + k) % 4]), ramps[i % len(ramps)])


def aura(f: Fx, cx: float, g: float, H: float, hw: float, k: int, ramp: Sequence[str], th: Sequence[float], mid: float = 1.0) -> None:
    """발밑에서 타오르는 불꽃 다발. mid는 가운데 불꽃의 키"""
    for i, (d, q, w) in enumerate(((0.0, mid, 7), (-0.5, 0.84, 6.4), (0.52, 0.9, 6.4), (-0.98, 0.56, 5.2), (0.98, 0.62, 5.2), (-0.24, 0.5 * mid, 5.4), (0.3, 0.44 * mid, 5.4))):
        h = H * q * (0.86 + 0.18 * sin(k * 2.1 + i * 1.9))
        n = max(12, int(h * 1.4))
        pts = [(cx + d * hw * (1 - 0.2 * t) + 4.2 * sin(t * 4.4 - k * 1.5 + i * 2) * t, g + (3 if i > 4 else 0) - h * t) for t in np.linspace(0, 1, n)]
        f.put(tube(f, pts, ws(n, lambda t: w * hw / 20 * min(1, 0.7 + t * 1.4) * (1 - t) ** 0.8)), ramp, th)


def beams(f: Fx, cx: float, top: float, bot: float, hw: float, ramp: Sequence[str], th: Sequence[float], seed: int, k: int, open_top: bool = True) -> None:
    """하늘에서 내리는 빛기둥. open_top이면 위쪽이 빛살 가닥으로 풀려 사라진다"""
    s = (f.Y - top) / (bot - top)
    x = np.abs(f.X - cx) / (hw + 0.5)
    strand = noise(f, seed, 2.2, 900)
    broad = noise(f, seed + 1, 6, 900, ox=k * 1.5)
    flow = noise(f, seed + 2, 2.4, 40, oy=-k * 23)
    v = 1.02 - 0.95 * x**2.2 + (flow - 0.5) * 0.5 + (strand - 0.5) * 0.42 + (broad - 0.5) * 0.36
    if open_top:
        head = 0.02 + 0.5 * np.abs(strand - 0.5) + 0.16 * x
        v -= np.clip((head + 0.3 - s) / 0.3, 0, 4) * 0.62
    v = np.where((x > 1) | (s < 0), NONE, v)
    # 기둥 옆에 따로 서는 가는 빛살
    for i, (d, lo, w) in enumerate(((-1.24, 0.2, 1.5), (1.22, 0.1, 1.5), (-1.46, 0.46, 1.1), (1.44, 0.36, 1.1))):
        a = lo + 0.07 * sin(k * 2.2 + i * 2)
        v = np.maximum(v, line(f, [(cx + d * hw, top + (bot - top) * a), (cx + d * hw, bot)], lambda t: (w + hw * 0.03) * min(1, t * 3 + 0.15)) * 0.9)
    v[f.Y > bot + hw * 0.24 * np.sqrt(np.clip(1 - ((f.X - cx) / (hw * 1.5)) ** 2, 0, 1))] = NONE
    f.put(v, ramp, th)
    f.clean(4)


# ---------- 전사 ----------

def roar() -> list[Fx]:
    fs = [Fx(96, 96) for _ in range(9)]
    C = 47.5

    def wave(f: Fx, r: float, w: float, ramp: Sequence[str], seed: int) -> None:
        """소리 고리. 양옆이 굵고 위아래는 실처럼 가늘다"""
        dx, dy = f.X - C, f.Y - C
        ang = np.arctan2(dy, dx)
        shake = 0.35 * np.sin(ang * 7 + seed * 1.7) + 0.25 * np.sin(ang * 12 - seed)
        side = np.clip((np.abs(np.cos(ang)) - 0.2) / 0.6, 0, 1)
        thick = w * (0.2 + 0.8 * side)
        # 바깥 날이 밝고 안쪽으로 번진다
        d = (r + shake) - np.hypot(dx, dy)
        u = np.where(d < 0, NONE, d / np.maximum(thick, 0.8))
        for c, lim in zip(ramp, (1.0, 0.82, 0.62, 0.42, 0.22)):
            f.fill((u >= 0) & (u <= lim), c)

    hot = [P["red"][1], P["red"][2], P["red"][3], P["fire"][4], WHITE]
    rage = [P["red"][0], P["red"][1], P["red"][2], P["red"][3], P["fire"][3]]
    # 뒤에서 타오르는 기세: 길이, 굵기, 비어 있는 정도
    tongues = [(36, 7, 0), (45, 8, 0), (47, 8, 0.12), (47, 7.6, 0.28), (47, 7, 0.42), (47, 6, 0.55), (47, 4.4, 0.68), (47, 3, 0.8)]
    for k, (R, w, start) in enumerate(tongues):
        f = fs[k]
        X, Y = warped(f, 300, 9, 5)
        v = flames(f, C, C, [(i * 20 + 4 + k * 2, R * (1, 0.74, 0.88)[i % 3], w) for i in range(18)], 8, 1 if start else R * 0.42, X, Y, start)
        f.put(v, rage, [0, 0.18, 0.4, 0.64, 0.86])
        if k >= 5:
            tear(f, 303, 6, (0.16, 0.32, 0.46)[k - 5], 5)
    # 고리가 차례로 퍼진다: 프레임마다 (반지름, 굵기)
    rings = [[(17, 8)], [(27, 11)], [(36, 12), (18, 8)], [(43, 10), (28, 11)], [(46, 6), (37, 11), (19, 8)], [(43, 9), (29, 10)], [(46, 5), (37, 8)], [(43, 5.5)], [(46, 3)]]
    for k, rs in enumerate(rings):
        for r, w in rs:
            wave(fs[k], r, w, hot, k)
    for k, (R, w, core) in enumerate(((40, 6, 14), (26, 5, 11), (14, 4, 6))):
        fs[k].put(flames(fs[k], C, C, [(d, R * (1 if d % 90 == 0 else 0.62), w) for d in range(0, 360, 45)], 0, core), FIRE[2:], [0, 0.14, 0.3, 0.46, 0.62])
    tear(fs[7], 307, 7, 0.34, 4)
    tear(fs[8], 309, 6, 0.55, 3)
    for k in range(4, 9):
        for i in range(9):
            fs[k].spark(*polar(C, C, min(42, 24 + (i * 7) % 13 + (k - 4) * 3), i * 40 + 11), (2, 1, 3)[(i + k) % 3] if k < 7 else 1 + i % 2, RED[1:] if i % 2 else EMBER[1:])
    return fs


def quake() -> list[Fx]:
    fs = [Fx(128, 64) for _ in range(10)]
    CX, G = 63.5, 48.0
    trunk = zigzag((4, 54), (124, 53), 14, 3.6, 313)

    def fissure(f: Fx, reach: float, w: float, glow: Sequence[str]) -> None:
        """가운데서 양옆으로 벌어지는 금"""
        d = [p for p in dense(trunk) if abs(p[0] - CX) <= reach]
        v = tube(f, d, [max(0.8, w * (1 - (abs(x - CX) / (reach + 6)) ** 1.6)) for x, _ in d])
        for x0, dx, dy in ((32, -13, 5), (48, -9, 6), (72, 10, 6), (90, 13, 5)):
            if abs(x0 + dx - CX) < reach:
                y0 = min(trunk, key=lambda p: abs(p[0] - x0))[1]
                v = np.maximum(v, line(f, [(x0, y0), (x0 + dx * 0.5, y0 + dy * 0.35), (x0 + dx, y0 + dy)], lambda t: w * 0.45 * (1 - t) + 0.6))
        f.put(v, glow, [0, 0.28, 0.5, 0.72][: len(glow)])

    def slab(f: Fx, x: float, h: float, w: float, lean: float) -> None:
        """땅에서 솟은 판돌"""
        b = G + 4 - abs(x - CX) * 0.03
        tip = (x + lean, b - h)
        left, right, mid = (x - w, b), (x + w, b), (x + lean * 0.3 - w * 0.1, b)
        sl, sr = (x - w * 0.75 + lean * 0.6, b - h * 0.62), (x + w * 0.8 + lean * 0.7, b - h * 0.55)
        whole = poly(f, [left, sl, tip, sr, right])
        f.fill(rim(whole), STONE[0])
        f.fill(whole, STONE[1])
        f.fill(poly(f, [left, sl, tip, mid]) & whole, STONE[3])
        f.fill(line(f, [left, sl, tip], 0.8) > 0, STONE[4])
        f.fill((line(f, [tip, (x + lean * 0.5 + 1, b - h * 0.5), mid], 0.6) > 0) & whole, STONE[2])

    hotline = [P["lacquer"][0], P["fire"][1], P["fire"][3], P["fire"][4]]
    cool = [P["rock"][0], P["lacquer"][0], P["lacquer"][2]]
    slabs = [(63, 40, 8, 3), (46, 32, 7, -8), (81, 33, 7, 9), (31, 22, 6, -9), (98, 23, 6, 9), (18, 13, 5, -6), (111, 14, 5, 6)]
    grow = [(0.4, 3), (1.0, 5), (1.08, 7), (1.0, 7), (0.82, 7), (0.55, 7), (0.28, 5), (0, 0), (0, 0), (0, 0)]
    reach = (34, 54, 60, 60, 60, 60, 60, 58, 52, 40)
    width = (5, 6.4, 6.2, 5.6, 5, 4.2, 3.4, 2.8, 2.1, 1.3)
    dust = [P["dirt"][1], P["rock"][3], P["rock"][4], P["rock"][5]]
    for k, (h, n) in enumerate(grow):
        f = fs[k]
        if k == 0:
            splash_up(f, CX, G + 2, 46, 6, FIRE[2:], 15)
        for x, sh, w, lean in sorted(slabs[:n], key=lambda s: s[1]):
            slab(f, x, sh * h, w, lean * h)
        # 양 끝으로 밀려나는 흙먼지
        if 1 <= k <= 8:
            t = k / 8
            r = 7.4 * (1 - abs(t - 0.45) * 1.2)
            ps = []
            for side in (-1, 1):
                for j in range(3):
                    x = CX + side * min(26 + 34 * t**0.55 + j * 7, 55 - (j % 2) * 5)
                    ps.append((x, G + 2 - r * 0.3 - (j % 2) * 5 * t - 9 * max(0, t - 0.4), max(1.8, r * (1 - 0.14 * j))))
            if k >= 6:
                ps += [(CX + (j - 2.5) * 13, G - 1 - (j % 2) * 4 - (k - 6) * 3, (4.6, 3.8, 2.6)[k - 6]) for j in range(6)]
            billow(f, ps, dust, 330, 2.4)
            if k >= 7:
                tear(f, 341, 6, 0.24 if k == 7 else 0.36, 5)
        fissure(f, reach[k], width[k], hotline if k < 5 else cool)
    # 튀는 돌: (시작 x, 옆 속도, 위 속도, 크기)
    stones = [(58, -1.6, 11.8, 5), (70, 2.4, 11, 4.4), (45, -4.0, 9.4, 4.4), (84, 4.2, 9.4, 4.6), (33, -4.2, 6.8, 3.6), (96, 4.0, 7.2, 3.8), (54, -3.4, 7.6, 3), (75, 3.2, 8.0, 3), (24, -2.4, 5.4, 2.6), (106, 2.2, 5.6, 2.6)]
    for k in range(1, 10):
        for i, (x, vx, vy, r) in enumerate(stones):
            t = k + 0.2
            px, py = x + vx * t, G - 6 - vy * t + 1.42 * t * t
            if py < G + 1 and 6 < px < 122:
                rock(fs[k], px, max(py, r + 2), r * (1 if k < 6 else 0.8), k * 47 * (1 if i % 2 else -1), 320 + i)
            elif py >= G + 1 and k < 9:
                # 땅에 떨어진 자갈
                rock(fs[k], min(max(px, 8), 120), G + 6 + i % 3, 1.8 if k < 8 else 1.2, 0, 320 + i)
    tear(fs[9], 343, 5, 0.36, 2)
    for i in range(10):
        fs[9].spark(12 + i * 11 + (i * 5) % 7, 46 - (i * 7) % 15, 1 + i % 2, dust[1:])
    return fs


def blood() -> list[Fx]:
    fs = [Fx(64, 72) for _ in range(9)]
    CX, G = 31.5, 61.0
    ramp = [P["lacquer"][0], P["red"][0], P["red"][1], P["red"][2], P["red"][3], P["fire"][4]]
    glare = [P["red"][1], P["red"][2], P["red"][3], P["fire"][4], WHITE]
    # 띠의 아래 끝, 위 끝(높이), 굵기
    keys = [(0, 16, 5), (0, 34, 6), (1, 49, 6.4), (7, 53, 6.4), (15, 54, 6), (25, 54, 5.2), (35, 54, 4.2), (44, 55, 3), (0, 0, 0)]
    for k, (lo, hi, w) in enumerate(keys):
        f = fs[k]
        rr = (16, 24, 26, 26, 26, 26, 26, 26, 26)[k]
        rw = (5, 4.6, 4.2, 4, 3.8, 3, 2.2, 1.4, 0)[k]
        if rw:
            arc_ring(f, CX, G, rr, rr * 0.22, rw * 0.8, ramp, T6, 180, 360)
        # 몸을 감싸고 치솟는 핏빛 불길
        H = (30, 50, 56, 56, 55, 50, 40, 26, 0)[k]
        if H:
            pyre(f, CX, G, H + 6, (17, 22, 23, 23, 22, 21, 20, 18)[k], k, ramp, [0, 0.16, 0.36, 0.62, 0.92, 1.16], 350)
            if k > 4:
                tear(f, 353, 6, (0.2, 0.36, 0.5)[k - 5], 6)
        # 불길을 휘감아 오르는 띠 한 가닥
        for front in (False, True):
            if not w:
                break
            runs: list[tuple[list[Pt], list[float]]] = [([], [])]
            for t in np.linspace(0, 1, 260):
                h = lo + (hi - lo) * t
                a = h / 3.9 + 1.2 + k * 0.7
                if (sin(a) > -0.08) != front:
                    if runs[-1][0]:
                        runs.append(([], []))
                    continue
                r = 24 - 9 * (h / 58)
                runs[-1][0].append((CX + r * cos(a), G - 2 - h + r * 0.24 * sin(a)))
                runs[-1][1].append(w * 0.62 * sin(pi * min(1, 0.12 + 0.88 * t)) ** 0.6 * (0.5 + 0.5 * abs(sin(a))) * (1 if front else 0.7))
            for pts, wd in runs:
                f.put(tube(f, pts, wd), ramp if front else ramp[:4], T6 if front else [0, 0.26, 0.5, 0.75])
        if rw:
            arc_ring(f, CX, G, rr, rr * 0.22, rw, ramp, T6, 0, 180)
        if k in (6, 7):
            tear(f, 355, 5, 0.22 if k == 6 else 0.4, 4)
    splash_up(fs[0], CX, G - 2, 44, 7, glare, 14)
    # 위로 빨려 오르는 핏방울
    for k in range(1, 9):
        for i in range(6):
            q = (i * 0.37 + k * 0.17) % 1
            x, y = CX + (27 - 9 * q) * cos(i * 2.4 + k * 0.5), G - 4 - 50 * q
            fs[k].put(line(fs[k], [(x, y - 3), (x, y + 3)], lambda t: 1.8 * (1 - t) ** 0.8), ramp[1:], T5)
        motes(fs[k], 357, k, 5, (5, 8, 58, 56), [ramp[1:]], 3 if k < 8 else 2, 7)
    return fs


def skysplit() -> list[Fx]:
    fs = [Fx(96, 144) for _ in range(10)]
    G = 130.0
    edge = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4], WHITE]
    A, B, BOW = (69.0, 1.0), (40.0, G + 1), 4.0

    def axis(y: np.ndarray | float) -> np.ndarray | float:
        t = np.clip((y - A[1]) / (B[1] - A[1]), 0, 1)
        return A[0] + (B[0] - A[0]) * t + BOW * np.sin(pi * t)

    def blade(f: Fx, y0: float, y1: float, w: float, seed: int, rift: float = 0) -> None:
        """하늘에서 땅까지 곧게 그은 칼자국. rift는 가운데 벌어진 틈의 비율"""
        t = np.clip((f.Y - y0) / (y1 - y0), 0, 1)
        body = np.minimum(1, (t / 0.5) ** 0.7) * np.minimum(1, np.maximum(1 - t, 0) / 0.3) ** 0.5
        d = f.X - axis(f.Y)
        # 칼 지나간 쪽(왼쪽)으로 결이 길게 뜯긴다
        along = noise(f, seed, 1.7, 46, ox=f.Y * 0.21)
        left = np.maximum(w * body * (0.36 + 0.95 * along**1.7), 0.01)
        right = np.maximum(w * body * 0.4, 0.01)
        u = np.where(d < 0, -d / left, d / right)
        on = (f.Y >= y0) & (f.Y <= y1)
        for c, lim in zip(edge, (1.0, 0.84, 0.68, 0.54, 0.42, 0.3)):
            f.fill(on & (u <= lim), c)
        f.fill(on & (np.abs(d) < 0.8) & (body > 0.05), WHITE)
        if rift:
            # 하늘이 갈라진 틈
            half = w * body * rift + (noise(f, seed + 9, 3, 6) - 0.5) * 1.6
            f.fill(on & (np.abs(d) < half), P["brass"][0])
            f.fill(on & (np.abs(d) < half - 1), P["night"][0])

    def streaks(f: Fx, k: int, n: int, w: float) -> None:
        """칼자국과 나란히 떨어져 나가는 빛 가닥"""
        g = np.random.default_rng(362)
        for i in range(n):
            y, s, ln = float(g.uniform(10, 96)), float(g.uniform(0.25, 1)) * (1 if i % 2 else -1), float(g.uniform(18, 40))
            y1 = min(y + ln, G - 6)
            off = s * (13 + 3.6 * k)
            x0, x1 = axis(y) + off, axis(y1) + off
            if min(x0, x1) > 6 and max(x0, x1) < 90:
                f.put(line(f, [(x0, y), (x1, y1)], spindle(w, 0.6)), GOLD[1:], T5)

    blade(fs[0], 1, G - 26, 10, 360)
    fs[0].put(flames(fs[0], float(axis(G - 30)), G - 30, [(d, 26 if d % 90 == 0 else 14, 4) for d in range(0, 360, 45)], 0, 8), GOLD[2:], [0, 0.16, 0.32, 0.48])
    for k, (w, rift) in {1: (17, 0), 2: (21, 0), 3: (19, 0), 4: (15, 0.13), 5: (11, 0.16), 6: (7, 0)}.items():
        f = fs[k]
        streaks(f, k, 5 + k, 2.9 - 0.2 * k)
        blade(f, 1, G + 1, w, 360 + k // 3, rift)
        if k == 5:
            tear(f, 371, 8, 0.14, 6)
        if k == 6:
            tear(f, 372, 7, 0.32, 6)
    streaks(fs[7], 7, 12, 1.9)
    blade(fs[7], 6, G - 4, 4, 362)
    tear(fs[7], 373, 6, 0.46, 5)
    streaks(fs[8], 8, 14, 1.6)
    tear(fs[8], 374, 6, 0.36, 4)
    # 땅에 부딪힌 자리
    for k, (r, w, h) in {1: (25, 5, 44), 2: (36, 6, 50), 3: (42, 5, 40), 4: (43, 4, 24), 5: (43, 2.8, 0), 6: (43, 1.8, 0)}.items():
        arc_ring(fs[k], 47.5, G, r, r * 0.2, w, GOLD, T6)
        if h:
            splash_up(fs[k], 41, G - 1, h, 7, GOLD, h * 0.32)
        if k == 6:
            tear(fs[k], 376, 6, 0.2, 4)
    for k in range(2, 10):
        motes(fs[k], 375, k, 12 if k < 9 else 18, (6, 10, 88, G - 4), [GOLD], 4 if k < 8 else 2, 6)
    return fs


# ---------- 도적 ----------

def venom() -> list[Fx]:
    fs = [Fx(64, 64) for _ in range(9)]
    C = 31.5
    skin = [VENOM[1], VENOM[2], VENOM[3], VENOM[4], WHITE]

    def scythes(f: Fx, r: float, w: float, rot: float, span: float, n: int, seed: int, ramp: Sequence[str]) -> None:
        """몸 둘레를 도는 독 칼날. 바깥 날이 희고 어두운 테를 두른다"""
        for i in range(n):
            a0 = rot + i * 360 / n
            t = ((np.degrees(np.arctan2(f.Y - C, f.X - C)) - a0) % 360) / span
            q = np.clip(t, 1e-3, 1 - 1e-3)
            step = np.random.default_rng(seed + i).random(24)[(np.clip(t, 0, 0.999) * 16).astype(int)]
            wid = w * np.where(q < 0.72, q / 0.72, (1 - q) / 0.28) ** 0.7 * (0.78 + 0.3 * step)
            u = (r - np.hypot(f.X - C, f.Y - C)) / np.maximum(wid, 0.6)
            for c, lim in zip(ramp, (1.0, 0.8, 0.54, 0.3, 0.14)):
                f.fill((t <= 1) & (u >= 0) & (u <= lim), c)

    def edge(f: Fx) -> None:
        on = f.a[..., 3] > 0
        f.fill(rim(on), VENOM[0])

    keys = [(25, 10, 0, 100, 2), (28, 14, 60, 112, 3), (29.5, 15, 118, 112, 3), (29.5, 14, 172, 108, 3), (29.5, 12.5, 224, 104, 3), (29.5, 10.5, 274, 98, 3), (29.5, 7.5, 320, 90, 3), (29.5, 5, 360, 80, 3)]
    for k, (r, w, rot, span, n) in enumerate(keys):
        f = fs[k]
        if 1 <= k <= 5:
            scythes(f, r * 0.54, w * 0.5, -rot * 0.8, 110, 2, 386 + k, skin)
        scythes(f, r, w, rot, span, n, 380 + k, skin)
        if k > 5:
            tear(f, 382, 5, 0.3 if k == 6 else 0.46, 4)
        edge(f)
    fs[0].put(flames(fs[0], C, C, [(d - 20, 25 if d % 90 == 0 else 17, 5) for d in range(0, 360, 45)], 20, 10), VENOM[1:], [0, 0.16, 0.34, 0.5, 0.66])

    def drop(f: Fx, x: float, y: float, r: float) -> None:
        f.put(line(f, [(x, y), (x, y - r * 2.4)], lambda t: r * (1 - t) ** 0.8), VENOM[:5], T5)

    def bubble(f: Fx, x: float, y: float, r: float) -> None:
        d = np.hypot(f.X - x, f.Y - y)
        f.fill(d < r + 0.6, VENOM[0])
        f.fill(d < r - 0.4, VENOM[2])
        f.fill(d < r - 1.4, VENOM[1])
        f.px(x - r * 0.4, y - r * 0.4, VENOM[4])

    # 떨어지는 독방울과 떠오르는 거품
    for k in range(1, 9):
        for i, (x, y0) in enumerate(((12, 42), (25, 45), (40, 46), (52, 40))):
            t = (k + i * 2) % 6
            y = y0 + t * 2.7
            if y < 60 and (k < 8 or i % 2):
                drop(fs[k], x, y, 3.0 - 0.2 * t if k < 7 else 2.0)
        for i, (x, y0) in enumerate(((20, 26), (43, 24), (31, 34), (8, 22), (56, 26))):
            y = y0 - ((k * 3 + i * 5) % 14)
            if y > 5 and (k < 7 or i % 2 == 0):
                bubble(fs[k], x + 2 * sin(k + i), y, 2.2 + (i + k) % 2)
        motes(fs[k], 385, k, 4 if k < 7 else 9, (5, 6, 57, 57), [VENOM[1:]], 3 if k < 8 else 2, 5)
    return fs


def smokescreen() -> list[Fx]:
    fs = [Fx(128, 80) for _ in range(10)]
    G = 73.0
    # 송이마다 (옆으로, 위로, 크기, 늦게 피는 정도)
    puffs = [(-0.1, 1.0, 0.86, 0.1), (0.24, 0.94, 0.8, 0.16), (-0.42, 0.72, 0.86, 0.05), (0.5, 0.68, 0.9, 0.1), (0.05, 0.62, 1.1, 0), (-0.7, 0.4, 0.74, 0.2), (0.78, 0.36, 0.7, 0.24),
             (-0.24, 0.36, 1.1, 0), (0.32, 0.34, 1.08, 0), (-0.98, 0.0, 0.62, 0.3), (1.0, 0.02, 0.58, 0.3), (-0.62, 0.05, 0.92, 0.1), (0.64, 0.02, 0.9, 0.1), (-0.14, 0.0, 1.0, 0), (0.24, -0.02, 0.86, 0)]
    ramp = P["ivory"]
    for k in range(9):
        t = (0.3, 0.6, 0.78, 0.88, 0.94, 0.98, 1.0, 1.0, 1.0)[k]
        size = (11, 15.5, 17, 17, 16, 14, 10.5, 7, 4)[k]
        ps = []
        for i, (d, h, z, late) in enumerate(puffs):
            q = max(0.0, t - late * (1 - t))
            r = size * z * (1 + 0.06 * sin(k * 1.4 + i * 2))
            if k >= 7 and (i * 4 + k) % 5 < k - 6:
                continue
            x = 63.5 + d * 52 * q**0.8 + max(0, k - 4) * 3 * d
            y = G - r * 0.55 - h * 34 * q - max(0, k - 4) * 2.2 * (0.4 + h)
            ps.append((min(max(x, r + 4), 124 - r), max(y, r + 4), max(r, 1.8)))
        billow(fs[k], ps, ramp, 391, 1.6)
        # 바닥은 납작한 타원으로 깎는다
        fl = G + 6 * np.sqrt(np.clip(1 - ((fs[k].X - 63.5) / 62) ** 2, 0, 1))
        fs[k].cut(fs[k].Y > fl)
    f = fs[0]
    f.put(flames(f, 63.5, G - 12, [(-90, 40, 7), (-60, 36, 6), (-120, 36, 6), (-28, 40, 6), (-152, 40, 6), (-4, 44, 5), (-176, 44, 5)], 0, 14), [P["ivory"][1], P["ivory"][3], P["fire"][4], WHITE], [0, 0.18, 0.34, 0.5])
    # 연막 속에서 번뜩이는 칼빛
    for k, x, y in ((2, 44, 42), (3, 84, 34), (4, 58, 50)):
        fs[k].put(line(fs[k], [(x - 12, y + 7), (x + 12, y - 7)], spindle(2.6, 0.6)), BLADE[1:], [0, 0.25, 0.5, 0.7])
        fs[k].spark(x + 4, y - 2, 4, BLADE)
    for k, n in ((1, 6), (2, 8), (6, 8), (7, 14), (8, 18), (9, 20)):
        motes(fs[k], 397, k, n, (6, 12, 121, 74), [ramp[1:]], 2, 4)
    return fs


def vital() -> list[Fx]:
    fs = [Fx(80, 80) for _ in range(9)]
    C = 39.5
    dark = [P["night"][0], P["night"][1], P["night"][2], P["blue"][1]]
    flash = [P["blue"][1], P["blue"][3], P["blue"][4], P["steel"][4], WHITE]

    def gloom(f: Fx, r: float, seed: int) -> None:
        """급소만 남기고 조여 드는 어둠"""
        X, Y = warped(f, seed, 9, 7)
        d = np.hypot(X - C, Y - C)
        for c, q in ((dark[3], 0), (dark[2], 2.2), (dark[1], 5.5), (dark[0], 10)):
            f.fill(d < r - q, c)

    def cross(f: Fx, ln: float, w: float, core: float, ramp: Sequence[str] = flash) -> None:
        v = np.full(f.X.shape, NONE)
        for d, q in ((0, 1), (180, 1), (90, 1), (270, 1), (45, 0.42), (135, 0.42), (225, 0.42), (315, 0.42)):
            v = np.maximum(v, line(f, [(C, C), polar(C, C, ln * q, d)], lambda t, q=q: w * (0.75 if q < 1 else 1) * (1 - t) ** 0.8))
        if core:
            v = np.maximum(v, tube(f, [(C, C)], [core]))
        f.put(v, ramp, [0, 0.18, 0.36, 0.52, 0.68])

    gloom(fs[0], 31, 400)
    cross(fs[0], 38, 3.6, 0)
    for d in range(22, 382, 45):
        fs[0].put(line(fs[0], [polar(C, C, 25, d), polar(C, C, 12, d)], spindle(1.7, 0.7)), flash[1:], [0, 0.3, 0.6, 0.9])
    gloom(fs[1], 34, 402)
    cross(fs[1], 39, 8, 14)
    gloom(fs[2], 35, 404)
    cross(fs[2], 39.5, 11, 20)
    # 붉은 칼집
    fs[2].put(line(fs[2], [polar(C, C, 17, 140), polar(C, C, 17, -40)], spindle(3.6, 0.5)), [P["red"][1], P["red"][2], P["red"][3]], [0, 0.3, 0.6])
    gloom(fs[3], 35, 404)
    tear(fs[3], 407, 9, 0.34, 12)
    fs[3].cut(np.hypot(fs[3].X - C, fs[3].Y - C) < 12)
    cross(fs[3], 39.5, 7, 9)
    gloom(fs[4], 36, 404)
    tear(fs[4], 407, 8, 0.52, 9)
    fs[4].cut(np.hypot(fs[4].X - C, fs[4].Y - C) < 18)
    cross(fs[4], 38, 4.4, 5)
    gloom(fs[5], 37, 404)
    tear(fs[5], 407, 7, 0.64, 6)
    fs[5].cut(np.hypot(fs[5].X - C, fs[5].Y - C) < 23)
    cross(fs[5], 32, 2.8, 3)
    cross(fs[6], 22, 2, 2.4)
    for k in range(3, 9):
        for i in range(8):
            r = 11 + (k - 3) * 5 + (i * 5) % 7
            ramp = [P["red"][0], P["red"][1], P["red"][2], P["red"][3]] if i % 2 else flash
            fs[k].spark(*polar(C, C, min(r, 35), i * 45 + 20 + k * 3), (3, 2, 2, 1)[(i + k) % 4] if k < 7 else 1 + (i % 2 if k == 7 else 0), ramp)
    for i in range(6):
        fs[7].put(line(fs[7], [polar(C, C, 27, i * 60 + 8), polar(C, C, 33, i * 60 + 11)], spindle(1.8, 0.5)), dark[1:], [0, 0.3, 0.6])
    return fs


def shadow() -> list[Fx]:
    """동료에게 쓰면 화면에서 좌우가 뒤집히므로 왼쪽을 보게 그린다"""
    fs = [Fx(96, 80) for _ in range(10)]
    poses = {n: hb.draw_rogue(hb.ROGUE[i]).im for n, i in (("stand", 0), ("ready", 2), ("strike", 3), ("cast", 4))}
    tones = {
        "deep": [P["night"][1], P["blue"][0], P["blue"][1], P["blue"][2]],
        "mid": [P["blue"][0], P["blue"][1], P["blue"][2], P["blue"][3]],
        "lit": [P["blue"][1], P["blue"][3], P["blue"][4], P["steel"][4]],
        "white": [P["blue"][3], P["steel"][4], WHITE, WHITE],
    }
    G = 71

    def ghost(f: Fx, pose: str, x: int, tone: str, gone: float = 0, lift: float = 0, glow: str | None = None) -> None:
        im = np.array(poses[pose])[:, ::-1]
        lum = im[..., :3].astype(float) @ np.array([0.3, 0.59, 0.11])
        box = np.zeros((f.h + 2 * M, f.w + 2 * M))
        on = np.zeros(box.shape, bool)
        y0, x0 = G + 1 - 61 + M, x - 32 + M
        on[y0 : y0 + 64, x0 : x0 + 64] = im[..., 3] > 0
        box[y0 : y0 + 64, x0 : x0 + 64] = lum
        if gone:
            # 발치부터 가로 결로 풀린다
            n = noise(f, 410, 12, 2.4, ox=lift)
            on &= n + (G - f.Y) / 60 * 0.35 > gone
        if glow:
            f.fill(rim(on), glow)
        for c, t in zip(tones[tone], (-1, 40, 90, 170)):
            f.fill(on & (box > t), c)

    def streaks(f: Fx, side: int, k: int, x: float) -> None:
        for i, y in enumerate((26, 37, 48, 60)):
            ln = (13, 18, 11, 15)[(i + k) % 4]
            f.put(line(f, [(x, y), (x + side * ln, y)], spindle(1.8, 0.3)), [P["blue"][1], P["blue"][3], P["blue"][4]], [0, 0.3, 0.65])

    ghost(fs[0], "cast", 48, "white", glow=P["blue"][2])
    for d in range(0, 360, 30):
        fs[0].put(line(fs[0], [polar(48, 44, 25, d, 0.95), polar(48, 44, 35, d, 0.95)], spindle(2.4, 0.35)), AURA[1:], T5)
    # (왼쪽 자세, 왼쪽 x, 오른쪽 자세, 오른쪽 x)
    side = {1: ("ready", 36, "stand", 62), 2: ("ready", 32, "cast", 67), 3: ("ready", 32, "ready", 65), 4: ("ready", 32, "ready", 65), 5: ("stand", 30, "stand", 67), 6: ("stand", 39, "stand", 58)}
    for k, (pa, xa, pb, xb) in side.items():
        f = fs[k]
        if k in (1, 2):
            streaks(f, 1, k, xa + 4)
            streaks(f, -1, k, xb - 4)
        ghost(f, pb, xb, "deep", glow=P["blue"][3])
        ghost(f, pa, xa, "mid", glow=P["blue"][4])
        if k < 6:
            ghost(f, "stand" if k % 2 else "cast", 48, "lit", glow=P["blue"][1])
        else:
            ghost(f, "stand", 48, "white", glow=P["blue"][2])
    ghost(fs[7], "stand", 48, "white", glow=P["blue"][4])
    fs[7].put(flames(fs[7], 48, 44, [(d, 36 if d % 90 == 0 else 28, 3) for d in range(0, 360, 45)], 0, 1, None, None, 0.7), AURA[1:], T5)
    ghost(fs[8], "stand", 48, "lit", 0.52)
    ghost(fs[9], "stand", 48, "mid", 0.8, 5)
    for f in fs[8:]:
        f.clean(3)
    for k in range(1, 10):
        for i in range(6):
            fs[k].spark(48 + 38 * cos(i * 1.9 + k * 0.5), 14 + (i * 17 + (12 - k) * 5) % 54, 1 + (i + k) % 3 if k < 9 else 1 + i % 2, AURA[1:])
    return fs


# ---------- 주술사 ----------

def strike(f: Fx, path: Sequence[Pt], w: float, ramp: Sequence[str], forks: Sequence[tuple[int, float, float]] = (), seed: int = 0, thin: float = 0.55) -> None:
    """벼락 한 줄기. forks = (갈라지는 마디, 옆으로, 아래로)"""
    for i, (n, dx, dy) in enumerate(forks):
        a = path[n]
        end = (min(max(a[0] + dx, 9), f.w - 10), a[1] + dy)
        bolt(f, bolt_path(a, end, 2, 3.5, seed + i), lambda t: max(1.1, w * 0.42) * (1 - t) + 0.5, ramp[1:], (1, 0.7, 0.45, 0.2))
    bolt(f, path, lambda t: w * (thin + (1 - thin) * min(1, t * 1.8)) * min(1, 0.45 + t * 5) * (1 if t < 0.8 else 1 - (t - 0.8) * 2.6), ramp, (1, 0.8, 0.62, 0.46, 0.32)[: len(ramp)])


def crawl(f: Fx, cx: float, cy: float, r: float, w: float, ramp: Sequence[str], seed: int, n: int = 6) -> None:
    """바닥을 타고 퍼지는 전기"""
    g = np.random.default_rng(seed)
    v = np.full(f.X.shape, NONE)
    for i in range(n):
        a = i * 360 / n + g.uniform(-14, 14)
        v = np.maximum(v, line(f, zigzag((cx, cy), polar(cx, cy, r * g.uniform(0.75, 1), a, 0.24), 5, 2.6, seed + i), lambda t: w * (1 - t) + 0.7))
    f.put(v, ramp, T5)


def splash_up(f: Fx, cx: float, cy: float, h: float, w: float, ramp: Sequence[str], core: float, turn: float = 0) -> None:
    """바닥에서 부채꼴로 튀는 빛. 바닥 아래는 납작하게 눌리고 화판 옆을 넘지 않는다"""
    side = min(cx, f.w - 1 - cx) - 3
    specs = []
    for d, q, z in ((-90 + turn, 1, 1), (-64, 0.8, 0.8), (-116, 0.86, 0.8), (-38, 0.86, 0.75), (-142, 0.8, 0.75), (-14, 0.92, 0.6), (-166, 0.92, 0.6)):
        specs.append((d, min(h * q, side / max(0.05, abs(cos(radians(d))))), w * z))
    Y = np.where(f.Y > cy, cy + (f.Y - cy) * 4.2, f.Y)
    f.put(flames(f, cx, cy, specs, 0, core, None, Y), ramp, [0, 0.12, 0.25, 0.38, 0.5, 0.62][: len(ramp)])


def thunder() -> list[Fx]:
    fs = [Fx(64, 144) for _ in range(9)]
    CX, G = 31.5, 130.0
    main = bolt_path((40, 1), (CX, G), 4, 13, 427)
    again = bolt_path((21, 1), (CX, G), 4, 13, 431)
    ramp = [P["brass"][0], P["brass"][1], P["fire"][3], P["fire"][4], WHITE]
    strike(fs[0], main, 6, ramp, [(3, -16, 24)], 422)
    splash_up(fs[0], CX, G - 1, 24, 4, GOLD, 9)
    for k, w in ((1, 9.5), (2, 7.5)):
        strike(fs[k], main, w, ramp, [(1, 22, 30), (3, -24, 32), (4, 24, 28), (6, -18, 24)], 424, 0.6)
    crawl(fs[1], CX, G, 29, 2.6, ramp, 440)
    splash_up(fs[1], CX, G - 1, 38, 7, GOLD, 17)
    arc_ring(fs[2], CX, G, 26, 5.4, 3, GOLD, T6)
    splash_up(fs[2], CX, G - 1, 40, 7, GOLD, 14)
    # 잠깐 가늘어졌다가 다른 길로 한 번 더 친다
    strike(fs[3], main, 4.4, ramp, [(3, -22, 28), (4, 22, 24)], 424)
    tear(fs[3], 443, 6, 0.32, 5)
    crawl(fs[3], CX, G, 29, 2.6, ramp, 446, 7)
    strike(fs[4], again, 9.5, ramp, [(1, -14, 28), (3, 24, 30), (5, -24, 26), (6, 20, 22)], 448, 0.6)
    crawl(fs[4], CX, G, 29, 2.6, ramp, 450)
    splash_up(fs[4], CX, G - 1, 34, 6, GOLD, 15, 4)
    strike(fs[5], again, 5.4, ramp, [(3, 22, 28), (5, -22, 24)], 448)
    tear(fs[5], 453, 7, 0.2, 6)
    arc_ring(fs[5], CX, G, 28, 6, 2.4, GOLD[:5], T5)
    crawl(fs[5], CX, G, 28, 2.2, ramp, 454, 7)
    strike(fs[6], again, 4, ramp[:4])
    tear(fs[6], 455, 6, 0.46, 4)
    crawl(fs[6], CX, G, 27, 1.8, ramp, 456, 6)
    strike(fs[7], again, 2.6, ramp[:4])
    tear(fs[7], 457, 5, 0.6, 3)
    crawl(fs[7], CX, G, 24, 1.3, ramp[:4], 458, 5)
    tear(fs[7], 459, 5, 0.26, 3)
    # 바닥에서 튀어 오르는 불똥
    for k in range(1, 9):
        for i in range(8):
            t = (k + i % 3) % 6 + 0.6
            vx, vy = (i - 3.5) * 1.9, 9 + (i * 5) % 6
            x, y = CX + vx * t, G - 4 - vy * t + 1.5 * t * t
            if 4 < x < 60 and y < G + 4:
                fs[k].spark(x, y, (3, 2, 2, 1)[(i + k) % 4] if k < 7 else 1 + i % 2, ramp)
    return fs


def crystal(f: Fx, x: float, b: float, h: float, w: float, lean: float, gleam: float = 0, split: bool = False) -> None:
    """모난 얼음 기둥. 왼쪽 면이 밝다"""
    if h < 3:
        return
    neck = b - h * 0.7
    tip = (x + lean, b - h)
    bl, br = (x - w * 0.42, b), (x + w * 0.42, b)
    sl, sr = (x - w * 0.5 + lean * 0.7, neck), (x + w * 0.5 + lean * 0.7, neck + h * 0.05)
    ml, mr = (x - w * 0.12 + lean * 0.7, neck + h * 0.07), (x - w * 0.1, b)
    whole = poly(f, [bl, sl, tip, sr, br])
    f.fill(rim(whole), ICE[0])
    f.fill(whole, ICE[2])
    f.fill(poly(f, [bl, sl, tip, ml, mr]) & whole, ICE[3])
    f.fill(poly(f, [sl, tip, ml]) & whole, ICE[4])
    f.fill((line(f, [bl, sl, tip], 0.8) > 0) & whole, ICE[5])
    f.fill((line(f, [tip, ml, mr], 0.62) > 0) & whole, ICE[4])
    f.fill((line(f, [br, sr], 0.8) > 0) & whole, ICE[1])
    if gleam:
        d = (f.Y - (b - h * gleam)) + (f.X - x) * 0.8
        f.fill(whole & (np.abs(d) < 1.8), WHITE)
        f.fill(whole & (np.abs(d - 5) < 0.8), ICE[4])
    if split:
        z = zigzag((x + lean * 0.8 - w * 0.2, b - h * 0.86), (x + w * 0.2, b - 2), 6, 2.6, int(x * 7 + h))
        f.fill((line(f, z, 0.7) > 0) & whole, ICE[0])
        for q in (0.3, 0.62):
            f.fill((line(f, [(x - w * 0.5 + lean * q, b - h * q), (x + w * 0.5 + lean * q, b - h * q - 5)], 0.6) > 0) & whole, ICE[0])


def splinter(f: Fx, x: float, y: float, r: float, turn: float) -> None:
    """얼음 조각"""
    a, b, c, d = polar(x, y, r, turn), polar(x, y, r * 0.45, turn + 80), polar(x, y, r * 0.8, turn + 180), polar(x, y, r * 0.45, turn - 80)
    whole = poly(f, [a, b, c, d])
    f.fill(rim(whole), ICE[0])
    f.fill(whole, ICE[3])
    lit = b if b[0] + b[1] < d[0] + d[1] else d
    f.fill(poly(f, [a, lit, c]) & whole, ICE[5])


def frost() -> list[Fx]:
    fs = [Fx(72, 80) for _ in range(10)]
    CX, G = 35.5, 70.0
    # (x, 높이, 굵기, 기울기), 뒤에서 앞으로
    cs = [(22, 44, 11, -8), (50, 46, 11, 8), (36, 64, 16, 1), (12, 24, 9, -7), (59, 25, 9, 6), (28, 36, 11, -4), (45, 33, 11, 5), (36, 22, 10, -1)]

    def floor(f: Fx, r: float, w: float) -> None:
        arc_ring(f, CX, G, r, r * 0.2, w, ICE, T6)
        for i in range(10):
            a = i * 36 + 8
            f.put(line(f, [polar(CX, G, r * 0.8, a, 0.2), polar(CX, G, r * 1.08, a + 5, 0.22)], lambda t: 2 * (1 - t) + 0.4), ICE[1:], T5)

    grow = [0.42, 1.0, 1.05, 1.0, 1.0, 1.0]
    for k, q in enumerate(grow):
        f = fs[k]
        floor(f, (24, 29, 30, 30, 30, 30)[k], (5, 4, 3.4, 3, 3, 3)[k])
        if k == 0:
            f.put(flames(f, CX, G - 4, [(-90, 56, 5), (-66, 42, 4), (-114, 42, 4), (-40, 38, 4), (-140, 38, 4), (-12, 32, 3), (-168, 32, 3)], 0, 11), ICE[1:], [0, 0.14, 0.28, 0.44, 0.6])
        for i, (x, h, w, lean) in enumerate(cs):
            crystal(f, x, G + (4 if i > 4 else 2 if i in (3, 4) else 0), h * q, w * (0.8 + 0.2 * min(q, 1)), lean * q, {3: 0.25, 4: 0.65}.get(k, 0) if i in (2, 5, 1) else 0, k == 5)
    dots(fs[2], ((8, 30, 3), (63, 22, 4), (26, 9, 3), (54, 8, 2)), ICE[1:])
    dots(fs[3], ((14, 18, 4), (58, 32, 3), (47, 6, 3), (6, 44, 2)), ICE[1:])
    dots(fs[4], ((20, 12, 3), (64, 40, 3), (8, 26, 4), (52, 16, 2)), ICE[1:])
    fs[5].put(flames(fs[5], CX, 42, [(d + 10, 30 if d % 90 == 0 else 19, 3.6) for d in range(0, 360, 45)], 0, 7), ICE[1:], [0, 0.16, 0.34, 0.5, 0.66])
    # 깨진 조각이 사방으로 튄다
    g = np.random.default_rng(470)
    bits = [(float(g.uniform(16, 56)), float(g.uniform(14, 62)), float(g.uniform(4.5, 8.5)), float(g.uniform(0, 360))) for _ in range(20)]
    for k in (6, 7, 8, 9):
        t = k - 5
        floor(fs[k], 30, (2.6, 2, 1.5, 1)[t - 1])
        if t > 1:
            tear(fs[k], 471, 5, (0, 0.3, 0.45, 0.6)[t - 1], 3)
        for i, (x, y, r, a) in enumerate(bits):
            px = CX + (x - CX) * (1.05 + 0.24 * t)
            py = y - 5 * t + 2.6 * t * t - 3
            s = r * (1.05 - 0.2 * t)
            if 5 + s < px < 67 - s and s + 3 < py < G + 4 and s > 1.6:
                splinter(fs[k], px, py, s, a + t * 40 * (1 if i % 2 else -1))
            elif 5 < px < 66 and 5 < py < G + 5:
                fs[k].spark(px, py, 1 + i % 2, ICE[2:])
    return fs


def tongue(f: Fx, x: float, y: float, h: float, w: float, sway: float, lean: float = 0) -> np.ndarray:
    """작은 불꽃 하나"""
    pts = [(x + sway * sin(t * 4.2) * t + lean * t, y - h * t) for t in np.linspace(0, 1, 40)]
    return tube(f, pts, ws(40, lambda t: w * min(1, 0.72 + t * 1.6) * (1 - t) ** 0.72))


def ember() -> list[Fx]:
    fs = [Fx(56, 64) for _ in range(10)]
    CX = 27.5
    # 몸에 붙는 자리: (x, y, 크기), 뒤에서 앞으로
    spots = [(27, 20, 0.8), (16, 29, 0.85), (39, 27, 0.9), (28, 40, 1.05), (11, 44, 0.75), (45, 43, 0.8), (19, 56, 1.0), (36, 56, 0.9)]
    size = [1.0, 1.25, 0.94, 1.04, 0.9, 1.0, 0.9, 0.74, 0.5, 0.0]
    f = fs[0]
    f.put(flames(f, CX, 33, [(d, 27 if d % 90 == 0 else 20, 6) for d in range(0, 360, 45)], 26, 15), FIRE, [0, 0.1, 0.22, 0.34, 0.46, 0.58, 0.7])
    for k, q in enumerate(size):
        f = fs[k]
        for i, (x, y, s) in enumerate(spots):
            if q == 0 or (k == 0 and i in (3, 0)) or (k == 8 and i % 3 == 1):
                continue
            beat = 0.84 + 0.3 * sin(k * 2.2 + i * 1.7)
            h = min(21 * s * q * beat, y - 4)
            sway = 3.2 * sin(k * 1.4 + i * 2.1)
            v = tongue(f, x, y, h, 5.8 * s * q, sway)
            v = np.maximum(v, tongue(f, x - 4.4 * s * q, y + 1, h * 0.5, 3.4 * s * q, -sway * 0.7, -2))
            v = np.maximum(v, tongue(f, x + 4.6 * s * q, y + 1, h * 0.58, 3.4 * s * q, sway * 0.7, 2))
            f.put(v, FIRE if k < 8 else FIRE[:5], [0, 0.16, 0.34, 0.52, 0.7, 0.84, 0.94])
        motes(f, 484, k, 8, (5, 6, 50, 58), [EMBER[1:]], 3 if k < 8 else 2, 6)
    # 꺼진 자리에 남는 연기 한 줄기씩
    for k, r in ((8, 2.6), (9, 2.2)):
        for i, (x, y, _) in enumerate(spots):
            if i % 3 == 1:
                top = y - 8 - (k - 8) * 7
                fs[k].put(line(fs[k], [(x, top + 9), (x + 2, top + 5), (x, top)], lambda t: r * (1 - t * 0.5)), SMOKE, [0, 0.3, 0.6])
    for x, y, _ in spots:
        fs[9].spark(x, y - 1, 2, EMBER[1:])
    return fs


def star5(f: Fx, x: float, y: float, r: float, rot: float) -> None:
    """다섯 모 별"""
    pts = [polar(x, y, r * (1 if i % 2 == 0 else 0.46), rot - 90 + i * 36) for i in range(10)]
    on = poly(f, pts)
    f.fill(rim(on), P["brass"][1])
    f.fill(on, P["fire"][4])
    f.fill(on & ((f.X - x) + (f.Y - y) > r * 0.35), P["fire"][3])
    f.fill(on & (np.hypot(f.X - x + 1, f.Y - y + 1) < r * 0.42), WHITE)


def meteor() -> list[Fx]:
    fs = [Fx(144, 144) for _ in range(12)]
    CX, G = 71.5, 130.0
    # 왼쪽 위에서 오른쪽 아래로 떨어진다
    for k, (x, y, r) in enumerate(((40, 50, 17), (57, 90, 20))):
        f = fs[k]
        X, Y = warped(f, 490 + k * 2, 8, 7)
        ux, uy = -0.42, -0.907
        v = np.full(f.X.shape, NONE)
        for off, ln, w in ((0, 1.0, 1.0), (-0.75, 0.62, 0.42), (0.75, 0.68, 0.42), (-0.45, 0.85, 0.4), (0.42, 0.9, 0.4)):
            sx, sy = x - uy * off * r, y + ux * off * r
            far = min(ln * (54 if k == 0 else 96), (sy - 5) / -uy, (sx - 5) / -ux)
            v = np.maximum(v, tube(f, dense([(sx, sy), (sx + ux * far, sy + uy * far)]), ws(len(dense([(sx, sy), (sx + ux * far, sy + uy * far)])), lambda t: r * 1.15 * w * (1 - t) ** 0.75), X, Y))
        v[(f.Y < 2) | (f.X < 2)] = NONE
        f.put(v, FIRE, [0, 0.1, 0.24, 0.4, 0.56, 0.72, 0.9])
        star5(f, x, y, r * 0.98, 14 + k * 40)
        for i in range(9):
            q = 16 + i * (5 if k == 0 else 8)
            sx, sy = x + ux * q + (15 + i % 3 * 4) * (1 if i % 2 else -1), y + uy * q + 4 * sin(i)
            if sx > 5 and sy > 5:
                f.spark(sx, sy, (3, 2, 1, 4)[i % 4], GOLD if i % 2 else FIRE[2:])
    # 부딪는 순간
    f = fs[2]
    arc_ring(f, CX, G - 1, 58, 8.4, 5.4, FIRE[1:], T6)
    f.put(flames(f, CX, G - 4, [(-90, 118, 13), (-62, 84, 10), (-118, 96, 11), (-36, 74, 10), (-144, 74, 10), (-10, 68, 8), (-170, 68, 8)], 0, 38, None, np.where(f.Y > G - 4, G - 4 + (f.Y - G + 4) * 3.2, f.Y)),
          FIRE[1:], [0, 0.12, 0.24, 0.36, 0.47, 0.58])

    def floor_cut(v: np.ndarray, R: float) -> np.ndarray:
        v[f.Y > G + 8 * np.sqrt(np.clip(1 - ((f.X - CX) / R) ** 2, 0, 1))] = NONE
        return v

    def dome(f: Fx, R: float, H: float, seed: int, th: Sequence[float], ramp: Sequence[str]) -> None:
        """땅에서 부푸는 불덩이. 몽글몽글한 테와 뜨거운 속"""
        g = np.random.default_rng(496)
        X, Y = warped(f, seed, 9, 8)
        U, W = (X - CX) / (R / 50), (Y - G) / (H / 50)
        v = np.full(f.X.shape, NONE)
        for i in range(17):
            a = 180 + i * 180 / 16
            rr, q = 13 * g.uniform(0.85, 1.3), 36 * g.uniform(0.92, 1.06)
            v = np.maximum(v, (1 - np.hypot(U - q * cos(radians(a)), W - q * sin(radians(a))) / rr) * 0.72)
        v = np.maximum(v, 1.1 - np.hypot(U, W) / 40) + (noise(f, seed + 5, 7) - 0.5) * 0.22
        f.put(floor_cut(v, R), ramp, th)

    def crown(f: Fx, start: float, w: float, seed: int, ramp: Sequence[str], th: Sequence[float], gone: float) -> None:
        """부채꼴로 찢겨 나가는 불길"""
        X = (f.X - CX) / 0.62 + CX + (noise(f, seed, 9) - 0.5) * 12
        Y = f.Y + (noise(f, seed + 1, 9) - 0.5) * 9
        v = floor_cut(flames(f, CX, G - 12, [(-184 + i * 188 / 12, 104 * (1 if i % 2 == 0 else 0.84), w) for i in range(13)], 0, 1, X, Y, start), 69)
        if gone:
            v[holes(f, 499, 9) < gone] = NONE
        f.put(v, ramp, th)

    dome(fs[3], 56, 84, 500, [0, 0.1, 0.24, 0.42, 0.62, 0.84], FIRE[:6])
    fs[3].put(flames(fs[3], CX, G - 18, [(d, 60 if i % 2 else 40, 9) for i, d in enumerate(range(-180, 1, 20))], 0, 27, None, np.where(fs[3].Y > G - 18, G - 18 + (fs[3].Y - G + 18) * 1.4, fs[3].Y)), FIRE[3:], [0, 0.14, 0.3, 0.48])
    soot = [P["hair"][1], P["rock"][2], P["ivory"][0], P["ivory"][1]]

    def smoke(f: Fx, R: float, up: float, r: float) -> None:
        """불길 뒤에서 부풀어 오르는 연기"""
        ps = [(CX + R * dx, G - up * dy - r * 0.4, r * q) for dx, dy, q in ((-0.3, 1, 0.9), (0.34, 0.94, 0.86), (0, 0.84, 1.1), (-0.66, 0.56, 0.86), (0.68, 0.52, 0.9), (-0.26, 0.46, 1.1), (0.3, 0.42, 1.06), (-0.94, 0.08, 0.74), (0.96, 0.06, 0.7), (-0.5, 0.04, 0.96), (0.52, 0.04, 0.92), (0, 0.02, 1))]
        billow(f, ps, soot, 530, 2)

    dome(fs[4], 66, 112, 502, [0, 0.14, 0.32, 0.6, 1.0], FIRE[:5])
    crown(fs[4], 0.1, 13, 512, FIRE[2:], [0.1, 0.3, 0.52, 0.76, 0.95], 0)
    crown(fs[5], 0.26, 19, 514, FIRE[:6], [0, 0.12, 0.28, 0.48, 0.68, 0.88], 0.06)
    smoke(fs[5], 42, 36, 14)
    smoke(fs[6], 44, 50, 16)
    crown(fs[6], 0.46, 15, 514, FIRE[:5], [0, 0.16, 0.36, 0.6, 0.84], 0.26)
    smoke(fs[7], 48, 58, 14.5)
    crown(fs[7], 0.62, 11, 514, FIRE[:4], [0, 0.22, 0.5, 0.8], 0.4)
    # 튀는 파편과 뒤따르는 연기
    for k, (R, up, r) in {8: (46, 62, 14), 9: (50, 72, 10.5), 10: (53, 82, 6)}.items():
        smoke(fs[k], R, up, r)
    g = np.random.default_rng(510)
    for i in range(16):
        a = -170 + i * 160 / 15 + float(g.uniform(-5, 5))
        sp = float(g.uniform(14, 23))
        for k in range(5, 11):
            t = k - 1.6
            x = CX + sp * 0.62 * t * cos(radians(a))
            y = G - 8 + sp * t * sin(radians(a)) * 0.95 + 1.35 * t * t
            if not (8 < x < 136 and 8 < y < G + 2):
                continue
            if i % 2 and k < 9:
                rock(fs[k], x, y, 5 - t * 0.35, i * 40 + k * 50, 520 + i)
                fs[k].spark(x - 1, y - 1, 2, FIRE[2:])
            else:
                fs[k].spark(x, y, (4, 3, 2, 1)[min(3, int(t / 2))], GOLD if i % 4 == 0 else FIRE[2:])
    # 바닥에 남는 불
    low = [((i - 5) * 11.5 + float(g.uniform(-4, 4)), float(g.uniform(0.6, 1.3)), float(g.uniform(0, 6)) - abs(i - 5) * 0.6) for i in range(11)]
    for k, h in ((6, 20), (7, 26), (8, 22), (9, 15), (10, 9)):
        for i, (dx, q, dy) in enumerate(low):
            if i % 3 or k < 9:
                hh = h * q * (0.85 + 0.25 * sin(i * 2 + k * 2))
                v = np.maximum(tongue(fs[k], CX + dx, G + dy, hh, hh * 0.24 + 1.4, 3 * sin(k + i)), tongue(fs[k], CX + dx + 4, G + dy + 1, hh * 0.55, hh * 0.15 + 1, 2 * sin(k + i * 3)))
                fs[k].put(v, FIRE[:6], T6)
    for k in range(5, 12):
        motes(fs[k], 535, k, 14 if k < 11 else 18, (8, 14, 134, G - 2), [EMBER[1:], GOLD], 3 if k < 10 else 2, 8)
    return fs


# ---------- 도사 ----------

def purify() -> list[Fx]:
    fs = [Fx(64, 80) for _ in range(9)]
    CX, G = 31.5, 70.0
    aqua = [P["water"][1], P["water"][2], P["water"][3], P["water"][4], WHITE]

    def drop(f: Fx, x: float, y: float, r: float, long: float = 1.0) -> None:
        """맑은 물방울. 위가 뾰족하고 왼쪽 위에 빛이 맺힌다"""
        v = line(f, [(x, y), (x, y - r * (1 + long))], lambda t: r * (1 - t) ** 0.8)
        f.fill(v > 0, aqua[0])
        f.fill(v > 0.22, aqua[2])
        f.fill((v > 0.22) & (f.X + f.Y < x + y), aqua[3])
        f.fill(np.hypot(f.X - x + r * 0.3, f.Y - y + r * 0.3) < max(0.8, r * 0.36), WHITE)

    def hoop(f: Fx, y: float, rx: float, h: float, k: int, front: bool) -> None:
        """출렁이며 도는 물 띠. 윗물결이 희게 부서진다"""
        ry = rx * 0.26
        u = np.clip((f.X - CX) / rx, -1, 1)
        arc = ry * np.sqrt(1 - u**2) * (1 if front else -1)
        a = np.arctan2(arc / ry, u)
        crest = h * (0.72 + 0.26 * np.sin(a * 3 + k * 1.5) + 0.16 * np.sin(a * 7 - k * 2.1))
        up = (y + arc - f.Y) / np.maximum(crest * (1 if front else 0.75), 0.5)
        on = (np.abs(f.X - CX) <= rx) & (up >= 0) & (up <= 1)
        tone = aqua if front else [aqua[0], aqua[0], aqua[1], aqua[2], aqua[3]]
        f.fill(rim(on), aqua[0])
        f.fill(on, tone[1])
        f.fill(on & (up > 0.24 + 0.12 * np.sin(a * 5 + k)), tone[2])
        f.fill(on & (up > 0.56 + 0.12 * np.sin(a * 4 - k * 1.3)), tone[3])
        f.fill(on & (up > 1 - 1.5 / np.maximum(crest, 2)), tone[4])

    # 위에서 아래로 씻어 내리는 물 고리: (높이, 반지름, 물결 높이)
    rings = [[(20, 17, 8)], [(29, 22, 11)], [(42, 25, 12), (21, 17, 7)], [(56, 27, 11), (33, 22, 9)], [(68, 27.5, 9), (47, 25, 9)], [(63, 27.5, 9)], [(69, 28, 5)], [], []]
    for k in range(9):
        f = fs[k]
        for y, rx, h in rings[k]:
            hoop(f, y, rx, h, k, False)
        # 고리 가운데로 솟는 연두 빛
        if 3 <= k <= 7:
            hgt = (30, 54, 62, 64, 62)[k - 3]
            lo = (0, 0, 0, 16, 38)[k - 3]
            v = np.full(f.X.shape, NONE)
            for i, (dx, q, w) in enumerate(((-19, 0.55, 2.4), (19, 0.62, 2.4), (-10, 0.86, 3.6), (10, 0.78, 3.6), (0, 1.0, 5))):
                a, b = G + 2 - lo * q, G + 2 - hgt * q * (1 + 0.06 * sin(k * 2 + i * 2))
                v = np.maximum(v, line(f, [(CX + dx, a), (CX + dx, b)], (lambda t, w=w: w * (1 - t) ** 0.6) if not lo else spindle(w * 0.8, 0.4)))
            f.put(v, HEAL, T5)
        for y, rx, h in sorted(rings[k]):
            hoop(f, y, rx, h, k, True)
        # 물결에서 튀고 떨어지는 방울
        for j, (y, rx, h) in enumerate(rings[k][:1] if k < 6 else []):
            for i in range(6):
                a = i * 1.05 + k * 0.7
                x = CX + rx * 0.94 * cos(a)
                yy = y + rx * 0.24 * sin(a) + (6 + (i * 5 + k * 3) % 9 if i % 2 else -h - 3 - (i * 3 + k * 2) % 6)
                if 8 < yy < G + 5 and 5 < x < 59:
                    drop(f, x, yy, 2.6 if i % 3 else 3.4)
    fs[0].put(flames(fs[0], CX, 16, [(d, 28 if d in (0, 180) else 13, 4) for d in range(0, 360, 45)], 0, 9), aqua[2:], [0, 0.2, 0.4])
    for k, (r, w) in {4: (22, 4), 5: (27, 4), 6: (28, 2.8), 7: (28, 1.8)}.items():
        arc_ring(fs[k], CX, G, r, r * 0.2, w, HEAL, T5, 0, 180 if k < 6 else 360)
    tear(fs[7], 545, 5, 0.42, 3)
    # 바닥에서 튀는 물방울
    for k in range(5, 8):
        t = k - 4.4
        for i in range(8):
            x, y = CX + (i - 3.5) * (4.2 + 1.3 * t), G - 6 - (8 + i * 5 % 6) * t + 2.6 * t * t
            if 5 < x < 59 and y < G + 4:
                drop(fs[k], x, y, 2.8 if k < 7 else 2.2)
    for k in range(1, 9):
        motes(fs[k], 547, k, 7 if k < 8 else 12, (5, 7, 57, 68), [HEAL, HEAL, aqua], 4 if k < 7 else 2, 6)
    return fs


def feather(f: Fx, x: float, y: float, ln: float, deg: float, bend: float) -> None:
    """깃털. (x, y)는 가운데, deg는 깃끝이 향하는 쪽"""
    c, s = cos(radians(deg)), sin(radians(deg))
    u = ((f.X - x) * c + (f.Y - y) * s) / ln + 0.5
    p = -(f.X - x) * s + (f.Y - y) * c - bend * np.sin(np.clip(u, 0, 1) * pi)
    uu = np.clip((u - 0.16) / 0.84, 0, 1)
    hw = ln * 0.2 * np.sin(pi * uu**0.8) ** 0.62
    vane = (u > 0.16) & (u <= 1) & (np.abs(p) < hw)
    # 깃가지 사이 벌어진 틈
    vane &= ~((((u * ln - np.abs(p) * 0.9) % 6) < 1) & (np.abs(p) > hw * 0.45) & (uu < 0.75))
    quill = (np.abs(p) < 0.6) & (u > 0) & (u < 0.92)
    f.fill(rim(vane | quill), P["brass"][1])
    f.fill(vane, WHITE)
    f.fill(vane & (p * (1 if c >= 0 else -1) > 0.5), P["ivory"][3])
    f.fill(vane & (p * (1 if c >= 0 else -1) > hw * 0.6), P["brass"][3])
    f.fill(quill, P["brass"][2])


def revive() -> list[Fx]:
    fs = [Fx(72, 112) for _ in range(12)]
    CX, G = 35.5, 100.0
    th = [0, 0.14, 0.3, 0.5, 0.74, 0.98]
    hws = (7, 15, 21, 22, 22, 21, 17, 11, 6)
    for k, hw in enumerate(hws):
        f = fs[k]
        r = (14, 25, 30, 31, 31, 31, 31, 31, 30)[k]
        arc_ring(f, CX, G, r, r * 0.21, 4 if k < 6 else 2.8, GOLD, T6, 180, 360)
        beams(f, CX, 2, G, hw, GOLD, th, 550, k)
        if k >= 7:
            fray(f, 553, 0.36 if k == 7 else 0.52, 6)
        arc_ring(f, CX, G, r, r * 0.21, (6, 6, 5, 4.6, 4.4, 4.2, 3.6, 2.8, 2)[k], GOLD, T6, 0, 180)
    splash_up(fs[0], CX, G - 1, 40, 6, GOLD, 13)
    splash_up(fs[1], CX, G - 1, 44, 6, GOLD, 16)
    arc_ring(fs[9], CX, G, 30, 6, 1.4, GOLD[:4], [0, 0.3, 0.55, 0.8])
    tear(fs[9], 555, 5, 0.45, 3)
    # 흔들리며 내려오는 깃털: (x, 처음 높이, 길이, 위상, 나타나는 때)
    for i, (x, y0, ln, ph, born) in enumerate(((19, 16, 19, 0.0, 1), (53, 27, 20, 1.8, 1), (36, 10, 18, 3.4, 3), (14, 50, 16, 4.4, 2), (58, 62, 16, 5.6, 3))):
        for k in range(born, 11):
            a = ph + k * 0.8
            y = y0 + (k - born) * 6.6
            size = ln * (1 if k < 9 else 0.8 if k == 9 else 0.6)
            px = x + 4 * sin(a)
            if y < G - 6 and 11 < px < 61 and y > 10:
                feather(fs[k], px, y, size, 62 * cos(a) + (0 if i % 2 else 180), 2.2 * sin(a))
    for k in range(1, 12):
        motes(fs[k], 557, k, 9 if k < 10 else 14, (5, 8, 65, G - 4), [GOLD[1:]], 4 if k < 9 else 2, -6)
    return fs


def might() -> list[Fx]:
    fs = [Fx(72, 88) for _ in range(10)]
    CX, G = 35.5, 77.0
    hot = [P["lacquer"][0], P["red"][1], P["red"][2], P["fire"][2], P["fire"][3], P["fire"][4]]

    def slip(f: Fx, x: float, y: float, face: float, s: float, back: bool) -> None:
        """부적 한 장. face는 보이는 너비 비율"""
        w, h = max(1.6, 6.6 * s * abs(face)), 10.5 * s
        sk = 1.8 * face * (-1 if back else 1)
        on = poly(f, [(x - w, y - h - sk), (x + w, y - h + sk), (x + w, y + h + sk), (x - w, y + h - sk)])
        f.fill(rim(on), P["lacquer"][0])
        f.fill(on, P["brass"][2] if back else P["fire"][4])
        if back:
            f.fill(on & (f.X > x), P["brass"][1])
            return
        f.fill(on & (f.X - x > w * 0.55), P["brass"][3])
        if w > 3:
            m = (np.abs(f.X - x) < 0.6) & (np.abs(f.Y - y) < h * 0.72)
            for dy, q in ((-0.62, 0.62), (-0.2, 0.4), (0.2, 0.62), (0.62, 0.42)):
                m |= (np.abs(f.Y - y - dy * h - sk * (f.X - x) / w) < 0.6) & (np.abs(f.X - x) < w * q)
            f.fill(m & on, P["red"][1])

    # 바닥 고리, 불길 높이, 부적 높이, 도는 반지름
    keys = [(18, 26, 60, 14), (26, 46, 58, 21), (28, 58, 53, 25), (29, 66, 47, 26), (29, 68, 41, 26), (29, 62, 35, 25), (29, 46, 30, 21), (28, 26, 25, 13)]
    for k, (r, H, y, R) in enumerate(keys):
        f = fs[k]
        arc_ring(f, CX, G, r, r * 0.2, 4, hot, T6, 180, 360)
        aura(f, CX, G + 1, H * 0.74, 23 if k < 6 else 18, k, hot, T6, 0.6)
        if k > 5:
            tear(f, 563, 7, 0.24 + 0.2 * (k - 6), 8)
        for back in (True, False):
            if k < 7:
                for i in range(4):
                    a = k * 0.62 + i * pi / 2 + 0.35
                    if (sin(a) < 0) == back:
                        slip(f, CX + R * cos(a), y + R * 0.2 * sin(a) + (3 if i % 2 else -3), sin(a), 0.74 if back else 0.95, back)
            if back and 1 <= k <= 5:
                # 가운데 떠오르는 인장
                cy = 44 - k * 4
                d = np.hypot(f.X - CX, f.Y - cy)
                f.fill(d < 13.2, P["lacquer"][0])
                f.fill(d < 12.2, P["fire"][3])
                f.fill(d < 10.6, P["red"][1])
                f.fill((d < 10.6) & (f.X + f.Y < CX + cy - 5), P["red"][2])
                glyph(f, "king", CX + 0.5, cy + 0.5, P["fire"][4], P["lacquer"][0])
        arc_ring(f, CX, G, r, r * 0.2, 4.6 if k < 6 else 3, hot, T6, 0, 180)
    splash_up(fs[0], CX, G - 1, 60, 7, [*hot[1:], WHITE], 15)
    f = fs[6]
    f.put(flames(f, CX, 33, [(d, 31 if d % 90 == 0 else 22, 6) for d in range(0, 360, 45)], 0, 14), hot[1:] + [WHITE], [0, 0.12, 0.25, 0.38, 0.5, 0.62])
    # 터진 빛이 가는 가닥으로 흩어진다
    for k, r0, r1, w in ((7, 13, 33, 3.4), (8, 23, 34, 2.2)):
        for i in range(12):
            d = i * 30 + 6
            q = 1 if i % 2 == 0 else 0.8
            fs[k].put(line(fs[k], [polar(CX, 36, r0 * q, d), polar(CX, 36, r1 * q, d + 4)], spindle(w, 0.7)), hot[1:], T5)
    arc_ring(fs[8], CX, G, 28, 5.6, 1.7, hot[:5], T5)
    tear(fs[8], 569, 5, 0.3, 4)
    for k in range(1, 10):
        motes(fs[k], 571, k, 9 if k < 9 else 14, (5, 6, 65, G - 6), [GOLD, hot[1:]], 4 if k < 8 else 2, 7)
    return fs


def judgement() -> list[Fx]:
    fs = [Fx(96, 144) for _ in range(11)]
    CX, G, SKY = 47.5, 129.0, 13.0
    gold = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], WHITE]
    th = [0, 0.16, 0.34, 0.54, 0.78]

    def disc(f: Fx, r: float, k: int, hw: float) -> None:
        """하늘에 뜬 문양 원반. 기둥이 나오는 가운데는 희게 비어 있다"""
        d = np.hypot((f.X - CX) / r, (f.Y - SKY) / (r * 0.24))
        f.fill(d < 1, gold[0])
        f.fill(d < 0.95, gold[1])
        seal_floor(f, CX, SKY, r * 0.97, r * 0.23, -k * 9, 2.4, gold)
        f.fill(np.hypot((f.X - CX) / (hw + 2.5), (f.Y - SKY) / (hw * 0.24 + 1.5)) < 1, gold[3])
        f.fill(np.hypot((f.X - CX) / (hw + 0.6), (f.Y - SKY) / (hw * 0.24 + 0.5)) < 1, WHITE)

    for k, hw in enumerate((6, 19, 25, 26, 25, 22, 16, 10, 5)):
        f = fs[k]
        r = (24, 38, 42, 43, 43, 43, 43, 43, 42)[k]
        seal_floor(f, CX, G, r, r * 0.21, k * 9, 3.4 if k < 7 else 2.2, gold)
        if k >= 7:
            tear(f, 585, 6, 0.2 if k == 7 else 0.45, 4)
        if k < 8:
            disc(f, (30, 40, 43, 43, 43, 42, 38, 32)[k], k, hw)
        beams(f, CX, SKY, G, hw, HOLY, th, 580, k, False)
        if k >= 6:
            fray(f, 586, (0.3, 0.46, 0.56)[k - 6], 7)
        if k < 7:
            arc_ring(f, CX, G, r, r * 0.21, 3.6, gold, T5, 0, 180)
        # 기둥 속을 내려오는 글자
        if 1 <= k <= 5:
            glyph(f, "sky", CX + 0.5, 30 + k * 14, P["brass"][1], P["brass"][3], 2)
    for k, h in ((0, 38), (1, 56), (2, 48)):
        splash_up(fs[k], CX, G - 1, h, 8, HOLY, 14 if k == 0 else 20)
    arc_ring(fs[9], CX, G, 41, 8.6, 1.6, gold[:4], [0, 0.3, 0.55, 0.8])
    tear(fs[9], 588, 5, 0.52, 3)
    g = np.random.default_rng(590)
    shards = [(float(g.uniform(10, 86)), float(g.uniform(14, 100)), float(g.uniform(9, 17))) for _ in range(12)]
    for k in (6, 7, 8, 9):
        for x, y, ln in shards[: 6 + 2 * (k - 6)]:
            yy = min(y + (k - 6) * 4, G - 24)
            fs[k].put(line(fs[k], [(x, yy), (x, yy + ln - (k - 6) * 2)], spindle(2.6 - 0.4 * (k - 6), 0.4)), HOLY, T5)
    for k in range(1, 11):
        motes(fs[k], 591, k, 11 if k < 10 else 16, (6, 10, 88, G - 6), [HOLY, gold], 4 if k < 9 else 2, 8)
    return fs


# ---------- 합격기 ----------

def combo_cross() -> list[Fx]:
    fs = [Fx(160, 128) for _ in range(11)]
    CX, CY = 79.5, 63.5
    hot = [P["red"][0], P["red"][2], P["fire"][2], P["fire"][4], WHITE]
    cold = [P["blue"][1], P["blue"][3], P["blue"][4], P["steel"][4], WHITE]
    pale = [P["fire"][3], P["fire"][4], WHITE]
    # 전사의 칼은 왼쪽 위에서, 도적의 칼은 오른쪽 위에서 내리긋는다
    A = ((8, 8), (98, 44), (152, 118))
    B = ((151, 8), (61, 44), (7, 118))

    def cut(f: Fx, path: tuple[Pt, Pt, Pt], w: float, ramp: Sequence[str], hi: float = 1, peak: float = 0.6, streak: bool = True) -> None:
        pts = bez(*path, 260)[: int(hi * 259) + 1]
        n = len(pts)
        v = tube(f, pts, ws(n, spindle(w, peak)))
        if streak:
            for off, a, b, q in ((1.05, 0.1, 0.62, 0.2), (-1.05, 0.3, 0.85, 0.2), (1.5, 0.4, 0.8, 0.13), (-1.4, 0.24, 0.55, 0.13)):
                seg = [(x, y + off * w) for x, y in pts[int(a * n) : int(b * n)]]
                v = np.maximum(v, tube(f, seg, ws(len(seg), spindle(max(1.3, w * q), 0.7))))
        f.put(v, ramp, T5)

    def chips(f: Fx, k: int, n: int) -> None:
        """바깥으로 날아가는 불티와 쇠 조각"""
        for i in range(n):
            a = i * 360 / n + k * 9
            r = min(26 + k * 5 + (i * 13) % 14, 57)
            x, y = CX + r * 1.25 * cos(radians(a)), CY + r * sin(radians(a))
            ramp = hot if i % 2 else cold
            if k <= 9 and i % 3 == 0:
                q = 11 - k * 0.6
                f.put(line(f, [polar(x, y, q, a + 180), polar(x, y, q * 0.5, a)], spindle(2.2, 0.7)), ramp, T5)
            else:
                f.spark(x, y, (3, 2, 4, 1)[(i + k) % 4] if k < 9 else 1 + i % 2, ramp)

    def core(f: Fx, r: float, w: float, c: float) -> None:
        """교차한 자리의 섬광"""
        f.put(flames(f, CX, CY - 2, [(d + 0.0, r * (1 if d % 90 == 0 else 0.5 if d % 45 == 0 else 0.62), w) for d in np.arange(0, 360, 22.5)], 0, c), pale, [0, 0.12, 0.26])

    def burst(f: Fx, R: float, w: float, start: float, seed: int, th: Sequence[float], cross: float) -> None:
        """붉은 불길과 푸른 불길이 번갈아 터진다"""
        X = (f.X - CX) / 1.24 + CX + (noise(f, seed, 9) - 0.5) * 7
        Y = f.Y + (noise(f, seed + 1, 9) - 0.5) * 7
        arms = [flames(f, CX, CY, [(i * 45 + off, R * (1 if i % 2 else 0.86), w) for i in range(8)], 22, 1 if start else R * 0.3, X, Y, start) for off in (0, 22.5)]
        for ramp, mine, other in ((cold, arms[0], arms[1]), (hot, arms[1], arms[0])):
            f.put(np.where(mine >= other, mine, NONE), ramp, th)
        if cross:
            cut(f, A, cross, hot, streak=False)
            cut(f, B, cross, cold, streak=False)

    cut(fs[0], A, 13, hot, 0.88, 0.78)
    fs[0].put(flames(fs[0], 128, 88, [(d, 24 if d % 90 == 0 else 13, 3.6) for d in range(0, 360, 45)], 0, 7), pale, [0, 0.2, 0.4])
    cut(fs[1], A, 10, hot)
    cut(fs[1], B, 14, cold, 0.92, 0.78)
    fs[1].put(flames(fs[1], CX, 50, [(d, 26 if d % 90 == 0 else 15, 4) for d in range(0, 360, 45)], 0, 8), pale, [0, 0.2, 0.4])
    cut(fs[2], A, 14, hot, streak=False)
    cut(fs[2], B, 14, cold, streak=False)
    core(fs[2], 62, 8, 22)
    for k, (R, w, start, th, cross) in {3: (56, 15, 0, [0, 0.12, 0.32, 0.58, 0.9], 13), 4: (59, 15, 0.22, [0, 0.12, 0.32, 0.56, 0.84], 9), 5: (60, 12, 0.42, [0, 0.16, 0.36, 0.6, 0.86], 5.5), 6: (60, 9, 0.58, [0, 0.2, 0.44, 0.7, 0.92], 0),
                                        7: (60, 6.5, 0.7, [0, 0.25, 0.5, 0.8, 0.95], 0), 8: (60, 4.6, 0.8, [0, 0.3, 0.6, 0.9, 2], 0)}.items():
        chips(fs[k], k, 12)
        burst(fs[k], R, w, start, 600, th, cross)
        if k > 5:
            tear(fs[k], 603, 14 - k, (0.26, 0.42, 0.52)[k - 6], 6)
    core(fs[3], 44, 9, 23)
    core(fs[4], 27, 7, 13)
    core(fs[5], 15, 4, 6)
    cut(fs[6], A, 3, hot[:4], streak=False)
    cut(fs[6], B, 3, cold[:4], streak=False)
    for k in (6, 7, 8, 9, 10):
        chips(fs[k], k, 14 if k < 10 else 11)
    return fs


def firewall(f: Fx, k: int, base: float, x0: float, x1: float, hmax: float, ramp: Sequence[str], th: Sequence[float], seed: int, gone: float = 0) -> None:
    """가로로 길게 타오르는 불. 양 끝은 낮아지고 밑은 둥글게 물결친다"""
    q = np.clip((f.X - x0) / (x1 - x0), 0, 1)
    crest = 0.62 + 0.38 * np.sin(f.X / 7.5 + k * 1.7) * np.sin(f.X / 17 - k * 0.8 + 1)
    lean = (base - f.Y) * 0.35
    n = noise(f, seed, 7, 17, ox=-lean, oy=k * 15) * 0.7 + noise(f, seed + 1, 4, 9, ox=-lean, oy=k * 21) * 0.3
    ends = np.sin(q * pi) ** 0.45
    H = np.maximum(hmax * (0.18 + 0.82 * ends) * crest, 0.5)
    s = (base - f.Y) / H
    v = 1.02 - s + (n - 0.5) * 1.15
    # 밑동은 덩어리마다 둥글게 내려온다
    foot = base - 3 + 7 * ends * (0.45 + 0.55 * np.abs(np.sin(f.X / 9.5 + k * 0.5)))
    v = np.minimum(v, (foot - f.Y) / 7)
    v = np.minimum(v, np.minimum(f.X - x0, x1 - f.X) / 14)
    # 구멍 둘레부터 식어 가며 꺼진다
    v -= np.clip(gone - holes(f, 625, 9), 0, 1) * 5
    v[(f.X < x0) | (f.X > x1) | (f.Y < 3)] = NONE
    f.put(v, ramp, th)
    f.clean(60)


def combo_flame() -> list[Fx]:
    fs = [Fx(192, 96) for _ in range(12)]
    G = 84.0
    th = [0, 0.13, 0.28, 0.45, 0.64, 0.82, 0.97]

    def sword(f: Fx, tip: float, y: float, ln: float) -> None:
        """달아오른 큰 칼. 칼끝이 오른쪽"""
        x0 = tip - ln
        blade = poly(f, [(x0, y - 5), (tip - 17, y - 6), (tip, y + 1), (tip - 12, y + 6), (x0, y + 5)])
        f.fill(rim(rim(blade) | blade), P["fire"][1])
        f.fill(rim(blade), P["fire"][3])
        f.fill(blade, P["steel"][4])
        f.fill(blade & (f.Y > y + 1), P["fire"][4])
        f.fill(blade & (f.Y > y + 3), P["fire"][3])
        f.fill(blade & (f.Y < y - 1), WHITE)
        f.fill(blade & (np.abs(f.Y - y) < 1) & (f.X < tip - 16), P["steel"][3])
        guard = poly(f, [(x0 - 4, y - 11), (x0 + 1, y - 11), (x0 + 1, y + 11), (x0 - 4, y + 11)])
        grip = poly(f, [(x0 - 22, y - 2), (x0 - 5, y - 2), (x0 - 5, y + 2), (x0 - 22, y + 2)])
        knob = np.hypot(f.X - (x0 - 24), f.Y - y) < 4
        for m, c, hi in ((grip, P["lacquer"][2], P["lacquer"][4]), (guard, P["brass"][2], P["brass"][3]), (knob, P["brass"][2], P["brass"][3])):
            f.fill(rim(m), P["lacquer"][0])
            f.fill(m, c)
            f.fill(m & (f.Y < y - 1), hi)

    def trail(f: Fx, k: int, tip: float, tail: float, y: float, w: float) -> None:
        """칼 뒤로 눕는 불길"""
        X, Y = warped(f, 610 + k, 10, 9)
        v = np.full(f.X.shape, NONE)
        for dy, a, b, q in ((0, 0, 1, 1.0), (-0.75, 0.05, 0.92, 0.55), (0.7, 0.12, 0.9, 0.5), (-1.25, 0.25, 0.85, 0.36), (1.1, 0.3, 0.8, 0.32), (-1.7, 0.45, 0.8, 0.24)):
            p0 = tail + (tip - tail) * a
            p1 = tail + (tip - tail) * b
            if p1 - p0 < 8:
                continue
            pts = bez((p0, y + dy * w * 1.15), ((p0 + p1) / 2, y + dy * w * 1.0), (p1, y + dy * w * 0.55), 130)
            v = np.maximum(v, tube(f, pts, ws(130, spindle(w * q, 0.82)), X, Y))
        v[(f.X < 2) | (f.Y < 2) | (f.Y > G + 6) | (f.X > 189)] = NONE
        f.put(v, FIRE, th)

    for k in range(12):
        lim = (96, 150, 184)[k] if k < 3 else 184
        motes(fs[k], 627, k, 14 if k < 11 else 18, (6, 8, lim, 78), [EMBER[1:], FIRE[2:]], 3 if k < 10 else 2, 8)
    trail(fs[0], 0, 84, 4, 50, 19)
    fs[0].put(flames(fs[0], 24, 50, [(180, 20, 5), (-120, 36, 6), (120, 30, 6), (-70, 34, 5), (70, 26, 5)], 0, 13), FIRE[3:], [0, 0.18, 0.36, 0.54])
    sword(fs[0], 96, 50, 52)
    firewall(fs[1], 1, G, 4, 126, 50, FIRE, th, 620)
    trail(fs[1], 1, 140, 8, 48, 22)
    sword(fs[1], 150, 48, 54)
    firewall(fs[2], 2, G, 4, 180, 66, FIRE, th, 620)
    trail(fs[2], 2, 178, 54, 46, 20)
    sword(fs[2], 187, 46, 54)
    # 휩쓴 자리에 불의 벽이 일어선다
    for k, h, ramp in ((3, 80, FIRE), (4, 84, FIRE), (5, 82, FIRE), (6, 74, FIRE), (7, 62, FIRE[:6]), (8, 50, FIRE[:6]), (9, 32, FIRE[:5])):
        firewall(fs[k], k, G, 3, 189, h, ramp, th, 620, {6: 0.12, 7: 0.16, 8: 0.2, 9: 0.26}.get(k, 0))
    fs[3].put(flames(fs[3], 158, 46, [(0, 28, 5), (-50, 36, 6), (50, 32, 6), (-110, 38, 5), (110, 34, 5), (180, 60, 5)], 0, 13), FIRE[3:], [0, 0.16, 0.34, 0.5])
    # 끝까지 남아 타는 불
    g = np.random.default_rng(626)
    low = [(12 + i * 14 + float(g.uniform(-4, 4)), float(g.uniform(0.55, 1.15)), float(g.uniform(-4, 2))) for i in range(13)]
    for k, h in ((9, 21), (10, 15)):
        for i, (x, q, dy) in enumerate(low):
            if k == 10 and i % 3 == 1:
                continue
            hh = h * q * (0.9 + 0.2 * sin(i * 2 + k * 2))
            v = np.maximum(tongue(fs[k], x, G + 2 + dy, hh, hh * 0.24 + 1.4, 3 * sin(i * 2 + k), 2), tongue(fs[k], x + 4, G + 3 + dy, hh * 0.55, hh * 0.15 + 1, 2 * sin(i + k), 2))
            fs[k].put(v, FIRE[:6], T6)
    # 띠 너비가 2048을 넘지 않도록 비슷한 두 장을 뺀다
    return [f for k, f in enumerate(fs) if k not in (5, 7)]


def combo_ward() -> list[Fx]:
    fs = [Fx(128, 112) for _ in range(12)]
    CX, G, RX, RY = 63.5, 94.0, 57.0, 80.0
    # 반구 겉면: 좌우 비율, 높이 비율, 성돌의 줄과 칸, 줄눈, 안쪽 여부
    f0 = fs[0]
    u = np.clip((f0.X - CX) / RX, -1, 1)
    belly = 12 * np.sqrt(1 - u**2)
    h = np.clip((G + belly - f0.Y) / (RY + belly), 0, 1)
    dome = (np.abs(f0.X - CX) <= RX) & (f0.Y <= G + belly) & (u**2 + h**2 <= 1)
    lat = np.degrees(np.arcsin(h))
    lon = np.degrees(np.arcsin(np.clip(u / np.maximum(np.sqrt(1 - h**2), 1e-3), -1, 1)))
    row = np.floor(lat / 11).astype(int)
    size = np.where(row > 6, 60, np.where(row > 4, 36, 24))
    brick = (lon + 90 + np.where(row % 2 == 0, 0, size / 2)) / size
    col = np.floor(brick).astype(int)
    code = row * 40 + col
    seam = np.zeros(dome.shape, bool)
    seam[1:] |= code[1:] != code[:-1]
    seam[:, 1:] |= code[:, 1:] != code[:, :-1]
    seam &= dome
    r = np.hypot(u, h)
    lit = 1 - ((u + 0.38) ** 2 + (h - 0.6) ** 2 * 0.9) * 0.9
    dice = np.random.default_rng(630).random(1000)[np.clip(code, 0, 999)]

    def shell(f: Fx, rise: float, filled: float, wave: float | None = None) -> None:
        """줄눈만 빛나는 성벽 반구. filled만큼의 성돌이 금빛으로 찬다. wave는 훑고 지나가는 빛의 자리"""
        # 다 솟기 전에는 앞이 처진 둥근 테두리로 잘린다
        lid = sin(rise * pi / 2) - 0.1 * np.sqrt(np.clip(1 - (u / max(cos(rise * pi / 2), 0.05)) ** 2, 0, 1)) - h if rise < 1 else np.ones(h.shape)
        up = dome & (lid >= 0)
        stone = up & ~seam & (dice < filled)
        for c, t in ((GOLD[1], NONE), (GOLD[2], 0.35), (GOLD[3], 0.72), (GOLD[4], 0.93)):
            f.fill(stone & (lit > t), c)
        f.fill(up & seam, GOLD[1])
        f.fill(up & seam & (lit > 0.5), GOLD[2])
        edge = up & (r > 0.955)
        f.fill(up & (r > 0.93), GOLD[1])
        f.fill(edge, GOLD[3])
        f.fill(edge & (u < 0.35) & (r > 0.97), GOLD[4])
        f.fill(edge & (u < 0) & (r > 0.982), WHITE)
        if wave is not None:
            d = np.abs(u * 0.8 + h * 0.6 - wave)
            f.fill(stone & (d < 0.16), GOLD[4])
            f.fill(up & seam & (d < 0.3), GOLD[3])
            f.fill(up & seam & (d < 0.16), WHITE)
        if rise < 1:
            f.fill(up & (lid < 0.045), GOLD[4])
            f.fill(up & (lid < 0.025), WHITE)

    def wall(f: Fx, hgt: float) -> None:
        """앞자락을 두른 성가퀴"""
        rx = RX + 2
        q = np.clip((f.X - CX) / rx, -1, 1)
        d = G + 12.5 * np.sqrt(1 - q**2) - f.Y
        w = (np.degrees(np.arcsin(q)) + 97) / 14
        cell = np.floor(w).astype(int)
        fr = w - cell
        tooth = cell % 2 == 0
        tall = hgt * np.where(tooth, 1.0, 0.66)
        body = (np.abs(f.X - CX) <= rx) & (d >= 0) & (d < tall)
        glow = 1 - np.abs(q + 0.4)
        f.fill(rim(body), GOLD[0])
        f.fill(body, GOLD[1])
        f.fill(body & (glow > 0.2), GOLD[2])
        f.fill(body & (glow > 0.7), GOLD[3])
        f.fill(body & (d > tall - 2.2), GOLD[4])
        f.fill(body & (d > tall - 1.2) & (glow > 0.2), WHITE)
        f.fill(body & (np.abs(d - hgt * 0.36) < 0.6), GOLD[0])
        f.fill(body & (d < hgt * 0.36) & (np.abs(fr - 0.5) < 0.05), GOLD[0])
        f.fill(body & tooth & (np.abs(d - hgt * 0.66) < hgt * 0.12) & (np.abs(fr - 0.5) < 0.13), GOLD[0])

    def crown(f: Fx, n: float) -> None:
        """꼭대기에 맺히는 빛"""
        f.put(flames(f, CX, 18, [(d, n * (1 if d % 90 == 0 else 0.5), 3.4) for d in range(0, 360, 45)], 0, 6), GOLD[2:], [0, 0.16, 0.34, 0.54])

    # 프레임마다 (솟은 정도, 찬 성돌, 빛의 자리, 성가퀴 높이, 꼭대기 빛)
    keys = [(0.16, 1, None, 9, 0), (0.55, 0.9, None, 17, 0), (1, 1, 0.3, 21, 15), (1, 0.62, 0.62, 19, 11), (1, 0.34, 0.95, 18, 0), (1, 0.2, -0.6, 18, 0), (1, 0.2, -0.1, 18, 0),
            (1, 0.2, 0.4, 18, 13), (1, 0.16, 0.9, 18, 9), (1, 0.4, None, 17, 0), (1, 0.25, None, 14, 0)]
    for k, (rise, filled, wave, hgt, star) in enumerate(keys):
        f = fs[k]
        shell(f, rise, filled, wave)
        if k > 8:
            # 성돌이 하나씩 빠지며 스러진다
            f.cut(dome & (dice > (0.6, 0.3)[k - 9]))
            f.clean(5)
        wall(f, hgt)
        if k > 8:
            tear(f, 636, 9, (0.2, 0.46)[k - 9], 6)
        if star:
            crown(f, star)
    splash_up(fs[0], CX, G + 4, 86, 8, GOLD[1:], 24)
    splash_up(fs[1], CX, G + 8, 40, 5, GOLD[1:], 12)
    for k in range(1, 12):
        motes(fs[k], 637, k, 9 if k < 9 else 18, (4, 8, 122, G), [GOLD], 4 if k < 10 else 2, 6)
    return fs


def combo_spark() -> list[Fx]:
    fs = [Fx(80, 80) for _ in range(9)]
    C = 39.5
    hues = [
        [P["red"][0], P["red"][2], P["red"][3], P["fire"][4], WHITE],
        [P["brass"][0], P["fire"][2], P["fire"][3], P["fire"][4], WHITE],
        [P["blue"][1], P["blue"][3], P["blue"][4], P["steel"][4], WHITE],
        [P["heal"][0], P["heal"][1], P["heal"][2], P["heal"][3], WHITE],
        [P["purple"][1], P["purple"][2], P["void"][4], P["purple"][4], WHITE],
    ]
    n = 20

    def rays(f: Fx, r0: float, r1: float, w: float, sag: float, gap: float = 0) -> None:
        """꼬리를 끌며 퍼지는 불꽃 가닥. 안쪽 짧은 가닥은 한 빛깔 어긋난다"""
        for i in sorted(range(n), key=lambda j: -(j % 2)):
            q = 1.0 if i % 2 == 0 else 0.68
            a = i * 360 / n + 5
            pts = []
            for t in np.linspace(r0, r1, 60):
                x, y = polar(C, C - 1, 35.5 * q * t, a)
                pts.append((x, y + sag * t * t))
            wd = ws(60, lambda t: w * (0.22 + 0.78 * t**1.6) * (1 if i % 2 == 0 else 0.86))
            if gap:
                # 꼬리가 점점이 끊긴다
                wd = [0 if t < 0.78 and int(t * 60) % 9 < gap else z for t, z in zip(np.linspace(0, 1, 60), wd)]
            f.put(tube(f, pts, wd), hues[(i // 2 + (i % 2) * 2) % 5], [0, 0.2, 0.4, 0.58, 0.76])

    f = fs[0]
    f.put(flames(f, C, C, [(d, 35 if d % 90 == 0 else 24, 6) for d in range(0, 360, 45)], 0, 16), [P["fire"][2], P["fire"][3], P["fire"][4], WHITE], [0, 0.14, 0.28, 0.44])
    rays(fs[1], 0.1, 0.72, 4.4, 0)
    fs[1].put(flames(fs[1], C, C, [(d + 22, 22, 4) for d in range(0, 360, 45)], 0, 13), [P["fire"][3], P["fire"][4], WHITE], [0, 0.2, 0.4])
    rays(fs[2], 0.16, 0.95, 4.2, 0.5)
    fs[2].put(tube(fs[2], [(C, C)], [7]), [P["fire"][3], P["fire"][4], WHITE], [0, 0.3, 0.6])
    rays(fs[3], 0.36, 0.99, 3.7, 1.2)
    rays(fs[4], 0.52, 1.0, 3.1, 2.4, 3)
    rays(fs[5], 0.66, 1.0, 2.5, 3.6, 5)
    # 끝에서 다시 한 번 터지는 잔불꽃
    for k in (4, 5, 6, 7):
        for i in range(n):
            if k == 7 and i % 3 == 0:
                continue
            q = (1.0 if i % 2 == 0 else 0.68) * (1 if k > 4 else 0.62)
            x, y = polar(C, C - 1, 35 * q, i * 360 / n + (5 if k > 4 else 14))
            y = min(y + (k - 4) * 1.7 + 2, 75)
            fs[k].spark(x, y, (4, 3, 2)[(i + k) % 3] if k < 7 else 2 - i % 2, hues[(i // 2 + k) % 5])
    g = np.random.default_rng(640)
    for i in range(16):
        a, r = float(g.uniform(0, 360)), float(g.uniform(10, 30))
        fs[8].spark(*polar(C, C + 5, r, a), 1 + i % 2, hues[i % 5])
        fs[7].spark(*polar(C, C + 3, r * 0.8, a), 1 + i % 3, hues[i % 5])
    return fs


def combo_life() -> list[Fx]:
    fs = [Fx(128, 112) for _ in range(12)]
    CX, CY = 63.5, 56.0
    red = [P["lacquer"][0], P["red"][1], P["red"][2], P["red"][3], P["fire"][4]]
    blue = [P["blue"][0], P["blue"][2], P["blue"][3], P["blue"][4], WHITE]
    LOOP = 21.0

    def strand(f: Fx, x0: float, x1: float, phase: float, amp: float, w: float, dim: bool = False, hole: float = 0) -> None:
        """두 실이 서로 위아래로 넘나들며 꼬인다"""
        xs = np.arange(min(x0, x1), max(x0, x1) + 0.01, 0.5)
        if len(xs) < 2:
            return
        parts = []
        for ramp, off in ((red, 0.0), (blue, pi)):
            pts = [(x, CY + amp * sin(x / 8.2 + phase + off) * min(1, abs(x - CX) / 26 + 0.12)) for x in xs]
            over = [cos(x / 8.2 + phase + off) > 0 for x in xs]
            parts.append((ramp, pts, over))
        for want in (False, True):
            for ramp, pts, over in parts:
                sel = [p for p, o in zip(pts, over) if o == want and abs(p[0] - CX) >= hole]
                f.put(tube(f, sel, [w * (1 if want else 0.82) * min(1, 0.2 + (60.5 - abs(x - CX)) / 12) for x, _ in sel]), ramp[:4] if dim or not want else ramp, [0, 0.3, 0.55, 0.75] if dim or not want else [0, 0.24, 0.46, 0.66, 0.84])

    def knot(f: Fx, s: float, w: float) -> None:
        """붉은 고리와 푸른 고리가 엇걸린 매듭"""
        def loop(tilt: float, a0: float, a1: float) -> list[Pt]:
            res = []
            for a in np.linspace(a0, a1, 160):
                x, y = LOOP * s * cos(radians(a)), LOOP * 0.46 * s * sin(radians(a))
                c, d = cos(radians(tilt)), sin(radians(tilt))
                res.append((CX + x * c - y * d, CY + x * d + y * c))
            return res

        lim = [0, 0.24, 0.46, 0.66, 0.84]
        for tilt, ramp, a0, a1 in ((45, red, 0, 360), (-45, blue, 0, 360), (45, red, 20, 90), (45, red, 200, 270)):
            pts = loop(tilt, a0, a1)
            f.put(tube(f, pts, [w] * len(pts)), ramp, lim)

    def glow(f: Fx, r: float, w: float, core: float) -> None:
        f.put(flames(f, CX, CY, [(i * 30, r * (1 if i % 3 == 0 else 0.66), w) for i in range(12)], 0, core), GOLD, [0, 0.1, 0.22, 0.36, 0.5, 0.66])

    # 양쪽에서 날아드는 실
    for k, reach in ((0, 34), (1, 58)):
        f = fs[k]
        for ramp, side, ph in ((red, -1, 0.0), (blue, 1, 2.0)):
            pts = [(CX + side * (60 - q), CY + 13 * sin(q / 9 + ph + k) * (1 - q / 74)) for q in np.arange(0, reach, 0.5)]
            f.put(tube(f, pts, ws(len(pts), lambda t: 1.4 + 2.4 * t**0.5)), ramp, [0, 0.24, 0.46, 0.66, 0.84])
            hx, hy = pts[-1]
            f.put(flames(f, hx, hy, [(d, 17 if d % 90 == 0 else 10, 3.4) for d in range(0, 360, 45)], 0, 7), ramp[1:] + [WHITE], [0, 0.18, 0.36, 0.52, 0.68])
    f = fs[2]
    glow(f, 52, 9, 24)
    strand(f, 4, 124, 0.5, 12, 3.6)
    f.put(flames(f, CX, CY, [(d, 34 if d % 90 == 0 else 22, 6) for d in range(0, 360, 45)], 0, 14), [P["fire"][4], WHITE], [0, 0.2])
    for k, (r, w, core, s) in {3: (46, 8, 26, 0.86), 4: (42, 7, 24, 1.12), 5: (46, 8, 26, 1.0), 6: (42, 7, 24, 1.06), 7: (48, 8, 27, 1.0)}.items():
        f = fs[k]
        glow(f, r, w, core)
        strand(f, 4, 124, 0.5 + (k - 2) * 0.9, 13, 3.4, hole=17)
        knot(f, s, 3.6)
        # 실을 타고 흐르는 빛
        for side in (-1, 1):
            q = 58 - (k - 3) * 9
            f.spark(CX + side * q, CY, 4, GOLD)
    # 빛이 가는 가닥으로 풀려 나간다
    for k, r0, r1, w, loop_, tk in ((8, 22, 52, 4.6, 1.1, 3), (9, 36, 54, 3.2, 1.2, 2.2)):
        f = fs[k]
        for i in range(16):
            q = 1 if i % 2 == 0 else 0.76
            f.put(line(f, [polar(CX, CY, r0 * q, i * 22.5), polar(CX, CY, r1 * q, i * 22.5)], spindle(w * (1 if i % 2 == 0 else 0.8), 0.4)), GOLD, T6)
        strand(f, 4, 124, 0.5 + (k - 2) * 0.9, 21 - k, tk - 0.2, hole=10 + k)
        knot(f, loop_, tk)
    tear(fs[9], 653, 7, 0.3, 5)
    strand(fs[10], 4, 124, 0.5 + 7.2, 11, 1.7, True)
    tear(fs[10], 654, 6, 0.56, 4)
    # 떠오르는 붉고 푸른 빛
    for k in range(3, 12):
        motes(fs[k], 655, k, 14 if k < 10 else 22, (6, 8, 120, 104), [red, blue, GOLD], 4 if k < 10 else 2, 7)
    return fs


def combo_storm() -> list[Fx]:
    fs = [Fx(160, 144) for _ in range(12)]
    G = 131.0
    volt = [P["blue"][1], P["blue"][3], P["blue"][4], P["steel"][4], WHITE]
    # (x, y, 반지름): 앞의 여덟은 어두운 바탕 덩이, 뒤는 빛을 받는 덩이
    puffs = [(24, 27, 15), (44, 31, 16), (66, 28, 17), (90, 31, 17), (112, 28, 16), (134, 28, 14), (54, 19, 14), (104, 19, 14)]
    puffs += [(78, 19, 16), (38, 20, 12), (124, 21, 12), (57, 32, 12), (99, 34, 11), (16, 30, 9), (145, 31, 9), (80, 36, 9)]

    def sky(f: Fx, k: int, lit: bool, scale: float, drop: int = 0, spread: float = 0) -> None:
        ps = []
        for i, (x, y, r) in enumerate(puffs):
            if (i * 5 + 1) % 8 < drop:
                continue
            q = r * scale * (1 + 0.06 * sin(k * 1.3 + i))
            xx = 79.5 + (x - 79.5) * (0.72 + 0.28 * min(1, scale) + spread) + 2 * sin(k * 0.6 + i)
            ps.append((min(max(xx, q + 4), 155 - q), max(y - spread * 20, q * 1.2 + 4), q))
        ramp = STORM_LIT if lit else STORM
        billow(f, ps, ramp, 661, 3)

    def hit(f: Fx, x0: float, x1: float, w: float, seed: int, big: bool = True) -> None:
        path = bolt_path((x0, 36), (x1, G - (x1 % 7)), 3, 9 if w < 12 else 13, seed)
        strike(f, path, w, volt, [(2, 15 if x1 < 80 else -15, 20), (4, -13 if x1 < 80 else 13, 18)] if big else [], seed + 1)
        if big:
            splash_up(f, x1, G - (x1 % 7) - 2, 22, 5, AURA, 11)
            crawl(f, x1, G - (x1 % 7), 22, 2, volt, seed + 5, 6)

    # 프레임마다 (구름에서의 x, 땅에서의 x, 굵기, 큰 벼락인지)
    bolts = {
        0: [(84, 80, 8, True)],
        1: [(84, 80, 10, True), (36, 30, 6, True)],
        2: [(36, 30, 9.5, True), (124, 126, 8, True), (84, 80, 3, False)],
        3: [(124, 126, 9.5, True), (60, 56, 8, True), (36, 30, 3, False)],
        4: [(60, 56, 9.5, True), (102, 106, 8.5, True), (124, 126, 3, False)],
        5: [(102, 106, 9, True), (22, 24, 7.5, True), (60, 56, 3, False), (132, 131, 7, True)],
        6: [(80, 80, 13, True), (22, 24, 3, False), (132, 131, 3, False)],
        7: [(80, 80, 6, False)],
        8: [(80, 80, 3, False)],
    }
    for k in range(9):
        f = fs[k]
        for x0, x1, w, big in sorted(bolts[k], key=lambda b: b[2]):
            hit(f, x0, x1, w, 670 + x1, big)
        if k in (7, 8):
            tear(f, 667, 7, 0.34 if k == 7 else 0.5, 5)
        sky(f, k, k in (0, 1, 3, 5, 6), (0.88, 1, 1, 1, 1, 1, 1, 0.94, 0.8)[k], 0 if k < 8 else 1)
        # 구름 속에서 번쩍이는 줄기
        if k in (1, 2, 4, 6):
            x = (112, 58, 130, 40)[(1, 2, 4, 6).index(k)]
            strike(f, zigzag((x - 18, 22), (x + 18, 27), 6, 4, 690 + k), 2.6, volt, thin=0.8)
    sky(fs[9], 9, False, 0.6, 3, 0.03)
    sky(fs[10], 10, False, 0.36, 4, 0.06)
    for k, x, r in ((7, 80, 40), (8, 80, 44), (9, 80, 40)):
        crawl(fs[k], x, G - 3, r, 2.2 if k == 7 else 1.5 if k == 8 else 1, volt[: 5 if k < 9 else 4], 700 + k + x, 7)
    arc_ring(fs[6], 79.5, G - 3, 50, 9, 4, AURA, T6)
    arc_ring(fs[7], 79.5, G - 3, 64, 11, 2.6, AURA[:5], T5)
    for k in range(1, 12):
        motes(fs[k], 666, k, 12 if k < 9 else 20, (6, 56 if k < 9 else 40, 152, G - 2), [volt], 4 if k < 9 else 2, 9)
    for i in range(8):
        fs[11].spark(16 + i * 18, 14 + (i * 11) % 26, 2, STORM[1:])
    return fs


# ---------- 내보내기 ----------

EFFECTS: list[tuple[str, Callable[[], list[Fx]], int]] = [
    ("roar", roar, 13), ("quake", quake, 13), ("blood", blood, 11), ("skysplit", skysplit, 13),
    ("venom", venom, 12), ("smokescreen", smokescreen, 11), ("vital", vital, 14), ("shadow", shadow, 11),
    ("thunder", thunder, 14), ("frost", frost, 13), ("ember", ember, 12), ("meteor", meteor, 13),
    ("purify", purify, 11), ("revive", revive, 11), ("might", might, 11), ("judgement", judgement, 12),
    ("combo_cross", combo_cross, 13), ("combo_flame", combo_flame, 13), ("combo_ward", combo_ward, 11),
    ("combo_spark", combo_spark, 15), ("combo_life", combo_life, 11), ("combo_storm", combo_storm, 12),
]


def build(only: Sequence[str] = ()) -> tuple[Image.Image, dict[str, dict[str, int]], dict[str, list[int]]]:
    rows, meta, lost, y = [], {}, {}, 0
    for name, fn, fps in EFFECTS:
        if only and name not in only:
            continue
        frames = [f.out() for f in fn()]
        w, h = frames[0][0].size
        assert 8 <= len(frames) <= 12, f"프레임 수: {name} {len(frames)}"
        strip = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
        for i, (im, _) in enumerate(frames):
            assert im.size == (w, h) and im.getbbox(), f"빈 프레임이거나 크기가 다름: {name} {i}"
            strip.paste(im, (i * w, 0))
        rows.append(strip)
        meta[name] = {"x": 0, "y": y, "w": w, "h": h, "frames": len(frames), "fps": fps}
        lost[name] = [n for _, n in frames]
        y += h
    im = Image.new("RGBA", (max(r.width for r in rows), y), (0, 0, 0, 0))
    for r, m in zip(rows, meta.values()):
        im.paste(r, (0, m["y"]))
    return im, meta, lost


def check(im: Image.Image, meta: dict[str, dict[str, int]], lost: dict[str, list[int]]) -> None:
    assert not off_palette(im), f"공용 색이 아님: {off_palette(im)}"
    assert {a for _, a in im.getchannel("A").getcolors()} <= {0, 255}, "반투명 픽셀이 있음"
    clipped = {k: v for k, v in lost.items() if any(v)}
    assert not clipped, f"프레임 밖으로 잘림: {clipped}"
    assert im.width <= 2048 and im.height <= 4096, f"그림이 너무 큼: {im.size}"
    for name, m in meta.items():
        assert m["x"] + m["w"] * m["frames"] <= im.width and m["y"] + m["h"] <= im.height, f"좌표 어긋남: {name}"


def main() -> None:
    im, meta, lost = build()
    check(im, meta, lost)
    save(im, "fx2.png", meta)
    print(f"fx2.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
