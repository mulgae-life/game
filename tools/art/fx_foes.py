"""몹과 보스의 효과 애니메이션 → public/assets/fx3.png, fx3.json

- 형식과 화풍은 fx.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다. 아군에게 쓸 때는 좌우를 뒤집는다.
- 물건(돌, 엽전, 종이, 밧줄, 비늘 몸통)에만 INK 외곽선을 두른다. 바람, 불, 물은 외곽선이 없다.
- 감정 표시(heart, alert, dots, note)는 마지막 프레임에서 멈춰도 그림이 온전하다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import (EMBER, FIRE, FOX, GOLD, HEAL, M, WHITE, Fx, Pt, bez, dense, flames, holes, noise, polar, ring,  # noqa: E402
                spindle, ws)
from pix import INK, PAL as P, off_palette, rgba, save  # noqa: E402

WATER = [*P["water"], WHITE]
WIND = [P["steel"][1], P["steel"][2], P["steel"][3], P["steel"][4], WHITE]
ASH = [P["rock"][0], P["steel"][1], P["ivory"][0], P["ivory"][1], P["ivory"][2]]
PALE = [P["night"][3], P["night"][4], P["steel"][3], P["steel"][4], WHITE]
MUD = [P["dirt"][1], P["dirt"][3], P["dirt"][4], P["paper"][3]]
GRIT = [P["rock"][1], P["rock"][3], P["rock"][4], P["ivory"][2]]
FOAM = [P["water"][3], P["water"][4], P["steel"][4], WHITE]
ROPE = [P["red"][0], P["red"][1], P["red"][2], P["red"][3]]
GLOOM = [P["purple"][1], P["purple"][2], P["purple"][3], P["purple"][4]]
IRON = [P["steel"][0], P["steel"][1], P["steel"][2], P["steel"][3], P["steel"][4]]
# 접동새의 긴 깃
PLUME = [P["night"][1], P["blue"][0], P["blue"][1], P["blue"][2], P["blue"][3]]
BREATH = [P["lacquer"][0], P["red"][0], P["red"][1], P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4], WHITE]


# ---------- 도구 ----------

def frames(w: int, h: int, n: int) -> list[Fx]:
    return [Fx(w, h) for _ in range(n)]


def lay(f: Fx, g: Fx, edge: str | None = INK) -> None:
    """g를 f 위에 얹는다. edge가 있으면 g에 외곽선을 두른다"""
    on = g.a[..., 3] > 0
    if edge:
        near = np.zeros_like(on)
        near[1:] |= on[:-1]
        near[:-1] |= on[1:]
        near[:, 1:] |= on[:, :-1]
        near[:, :-1] |= on[:, 1:]
        f.fill(near & ~on, edge)
    f.a[on] = g.a[on]


def tube(f: Fx, pts: Sequence[Pt], wid: Sequence[float], X: np.ndarray | None = None, Y: np.ndarray | None = None) -> np.ndarray:
    """fx.tube와 같은 값을 점 둘레만 계산해 빠르게 낸다"""
    X = f.X if X is None else X
    Y = f.Y if Y is None else Y
    v = np.full(X.shape, -9.0)
    pad = 2 + max(float(np.abs(X - f.X).max()), float(np.abs(Y - f.Y).max())) if X is not f.X or Y is not f.Y else 2
    flat = abs(float(f.Y[1, 0] - f.Y[0, 0])) != 1  # 눌러 그리는 창은 줄 번호와 좌표가 다르다
    for (x, y), w in zip(pts, wid):
        if w <= 0.25:
            continue
        r = w + pad
        rows = slice(None) if flat else slice(max(0, int(y - r) + M), max(0, int(y + r) + M + 2))
        cut = (rows, slice(max(0, int(x - r) + M), max(0, int(x + r) + M + 2)))
        v[cut] = np.maximum(v[cut], 1 - np.hypot(X[cut] - x, Y[cut] - y) / w)
    return v


def squash(f: Fx, gy: float, q: float) -> Fx:
    """땅에 눕힌 모양을 그릴 때 쓰는 창. 같은 화판에 세로만 q배로 눌러 찍는다"""
    g = Fx.__new__(Fx)
    g.w, g.h, g.a, g.X, g.Y = f.w, f.h, f.a, f.X, (f.Y - gy) / q + gy
    return g


def n2(seed: int, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """임의 좌표의 0~1 값 노이즈"""
    g = np.random.default_rng(seed).random((64, 64))
    u, v = u + 100, v + 100
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    p = lambda x, y: g[(j + y) % 64, (i + x) % 64]  # noqa: E731
    return (p(0, 0) * (1 - a) + p(1, 0) * a) * (1 - b) + (p(0, 1) * (1 - a) + p(1, 1) * a) * b


def scatter(seed: int, n: int) -> list[Pt]:
    """0~1 네모 안에 고르게 흩은 점. 줄이 서지 않게 가장 먼 후보를 고른다"""
    g = np.random.default_rng(seed)
    pts = [tuple(g.random(2))]
    while len(pts) < n:
        cand = g.random((24, 2))
        far = np.min(np.hypot(cand[:, None, 0] - np.array(pts)[None, :, 0], cand[:, None, 1] - np.array(pts)[None, :, 1]), axis=1)
        pts.append(tuple(cand[int(np.argmax(far))]))
    order = g.permutation(n)
    return [(float(pts[i][0]), float(pts[i][1])) for i in order]


def turn(f: Fx, x: float, y: float, deg: float) -> tuple[np.ndarray, np.ndarray]:
    """(x, y)를 원점으로 deg만큼 돌린 좌표"""
    c, s = cos(radians(deg)), sin(radians(deg))
    dx, dy = f.X - x, f.Y - y
    return dx * c + dy * s, dy * c - dx * s


def strip(f: Fx, pts: Sequence[Pt], wid: Sequence[float]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """둥근 띠. (안쪽인지, 폭 방향 -1~1, 길이 방향 거리, 왼쪽 위 빛의 밝기)"""
    p = np.array(pts, float)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-6)[:, None]
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    best = np.zeros(f.X.shape)
    u, s, nx, ny = (np.zeros(f.X.shape) for _ in range(4))
    for i, (x, y) in enumerate(p):
        if wid[i] <= 0.25:
            continue
        r = wid[i] + 2
        cut = (slice(max(0, int(y - r) + M), max(0, int(y + r) + M + 2)), slice(max(0, int(x - r) + M), max(0, int(x + r) + M + 2)))
        dx, dy = f.X[cut] - x, f.Y[cut] - y
        v = 1 - np.hypot(dx, dy) / wid[i]
        m = v > best[cut]
        best[cut][m] = v[m]
        u[cut][m] = ((t[i, 0] * dy - t[i, 1] * dx) / wid[i])[m]
        s[cut][m], nx[cut][m], ny[cut][m] = d[i], -t[i, 1], t[i, 0]
    u = np.clip(u, -1, 1)
    return best > 0, u, s, -(0.5 * nx + 0.66 * ny) * u + 0.56 * np.sqrt(1 - u * u)


def shade(f: Fx, on: np.ndarray, v: np.ndarray, ramp: Sequence[str], th: Sequence[float]) -> None:
    f.fill(on, ramp[0])
    for c, t in zip(ramp[1:], th):
        f.fill(on & (v > t), c)


def puff(f: Fx, puffs: Sequence[tuple[float, float, float]], ramp: Sequence[str], seed: int, warp: float = 3) -> None:
    """뭉게뭉게한 먼지와 거품. 가장 앞에 나온 덩이의 둥근 면으로 빛을 받아 덩이 사이가 골로 갈린다"""
    X = f.X + (noise(f, seed, 5) - 0.5) * warp * 0.6
    Y = f.Y + (noise(f, seed + 1, 5) - 0.5) * warp * 0.6
    H, lit = np.full(f.X.shape, -1.0), np.zeros(f.X.shape)
    for i, (x, y, r) in enumerate(puffs):
        g = np.random.default_rng(seed * 50 + i)
        parts = [(x, y, r, 0.0)]
        if r > 3.4:  # 둘레에 돋는 작은 덩이
            parts += [(*polar(x, y, r * g.uniform(0.6, 0.8), a + g.uniform(-20, 20)), r * g.uniform(0.3, 0.6), r * 0.22) for a in (-165, -125, -85, -45, -5, 178, 60, 120)]
        for px, py, pr, up in parts:
            dx, dy = (X - px) / pr, (Y - py) / pr
            d2 = 1 - dx * dx - dy * dy
            z = np.where(d2 > 0, np.sqrt(np.maximum(d2, 0)) * pr + up, -1)
            top = z > H
            H[top] = z[top]
            own = -(0.42 * (f.X - px) + 0.62 * (f.Y - py)) / pr + 0.52 * np.sqrt(np.maximum(d2, 0))
            whole = -(0.42 * (f.X - x) + 0.62 * (f.Y - y)) / (r * 1.5)  # 큰 덩이의 위아래 밝기
            lit[top] = (own * 0.84 + whole * 0.24 + 0.02)[top]
    # 덩이 사이의 거친 경계를 한 번 고른다
    on = H > 0
    sm, cnt = np.zeros(lit.shape), np.zeros(lit.shape)
    for j, i in ((0, 0), (0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        sm += np.roll(np.where(on, lit, 0), (j, i), (0, 1))
        cnt += np.roll(on, (j, i), (0, 1))
    shade(f, on, sm / np.maximum(cnt, 1), ramp, [0.02, 0.36, 0.7])


def helix(cx: float, y0: float, y1: float, rx: float, ry: float, turns: float, a0: float, lo: float, hi: float) -> list[tuple[bool, list[Pt], list[float]]]:
    """몸을 감아 오르는 길을 앞뒤 토막으로 나눈다. (앞인지, 점, 진행 비율)"""
    out: list[tuple[bool, list[Pt], list[float]]] = []
    n = max(8, int((hi - lo) * turns * 170))
    for t in np.linspace(lo, hi, n):
        a = a0 + 2 * pi * turns * t
        front = sin(a) > 0
        q = (cx + rx * cos(a), y0 + (y1 - y0) * t + ry * sin(a))
        if not out or out[-1][0] != front:
            if out:  # 이음매가 벌어지지 않게 한 점을 겹친다
                out[-1][1].append(q)
                out[-1][2].append(float(t))
            out.append((front, [], []))
        out[-1][1].append(q)
        out[-1][2].append(float(t))
    return sorted((o for o in out if len(o[1]) > 1), key=lambda o: o[0])


def jet(f: Fx, x: float, y: float, vx: float, vy: float, g: float, t: float, span: float, w: float) -> np.ndarray:
    """솟구쳤다 떨어지는 물줄기. 먼저 뿜은 물이 앞서 가고, 머리는 방울로 뭉친다"""
    ages = np.linspace(max(0.0, t - span), t, 150)
    pts = [(x + vx * a, y + vy * a + g * a * a / 2) for a in ages]
    pts = [q for q in pts if q[1] <= y]
    if len(pts) < 2:
        return np.full(f.X.shape, -9.0)
    head = lambda q: 0.36 * float(np.exp(-(((q - 0.9) / 0.08) ** 2)))  # noqa: E731
    fn = (lambda q: w * max(0.95 * (1 - q) ** 0.8 + 0.12, head(q))) if t <= span else (lambda q: w * 0.62 * q**1.4 * (1 if q < 0.9 else 1 - (q - 0.9) * 6))
    return tube(f, pts, ws(len(pts), fn))


# ---------- 물건 ----------

def rock(f: Fx, x: float, y: float, s: float, rot: float, seed: int, ramp: Sequence[str] = P["rock"]) -> None:
    """면이 깎인 돌"""
    g = np.random.default_rng(seed)
    n = 5 if s < 4 else 6
    ang = [rot + i * 360 / n + g.uniform(-16, 16) for i in range(n)]
    pts = [polar(x, y, s * g.uniform(0.78, 1.08), a, 0.86) for a in ang]
    on = np.ones(f.X.shape, bool)
    lit = np.zeros(f.X.shape)
    here = np.degrees(np.arctan2(f.Y - y, f.X - x))
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        nx, ny = y1 - y0, x0 - x1
        ln = max(0.1, float(np.hypot(nx, ny)))
        on &= ((f.X - x0) * nx + (f.Y - y0) * ny) / ln <= 0
        width = (ang[(i + 1) % n] - ang[i]) % 360
        lit[((here - ang[i]) % 360) < width] = -(0.55 * nx + 0.83 * ny) / ln
    lit += -((f.X - x) + (f.Y - y)) / (s * 5)
    k = Fx(f.w, f.h)
    shade(k, on, lit, ramp[1:], [-0.55, 0.0, 0.5, 0.95])
    lay(f, k)


def feather(f: Fx, x: float, y: float, ln: float, wd: float, deg: float, ramp: Sequence[str], bend: float = 2.0) -> None:
    """깃털. 맨 깃대가 길게 나오고 끝은 뭉툭하며 가로줄 무늬가 있다"""
    u, v = turn(f, x, y, deg)
    t = (u + ln / 2) / ln
    tc = np.clip(t, 0, 1)
    v = v - bend * (4 * (tc - 0.5) ** 2 - 0.5)
    q = np.clip((tc - 0.3) / 0.7, 0, 1)
    half = wd * np.minimum(1, q * 2.4) ** 0.7 * np.sqrt(np.clip(1 - q**5, 0, 1)) * np.where(v < 0, 0.75, 1.15)
    k = Fx(f.w, f.h)
    vane = (t > 0.3) & (t < 1) & (np.abs(v) < half)
    along = (u - np.abs(v) * 0.9) / ln + 0.5
    torn = (v > 0) & (np.abs(along - 0.58) < 0.035) & (np.abs(v) > half * 0.3)  # 갈라진 깃가지
    k.fill(vane, ramp[1])
    k.fill(vane & (v < 0), ramp[2])
    for a in (0.46, 0.68, 0.9):
        k.fill(vane & (np.abs(along - a) < 0.045), ramp[0])
    k.cut(torn)
    k.fill((t >= 0) & (t < 0.9) & (np.abs(v) < 0.55), ramp[3])
    lay(f, k)


def coin(f: Fx, x: float, y: float, r: float, face: float, deg: float = 0) -> None:
    """네모 구멍이 뚫린 엽전. face는 보이는 폭 비율(1이면 정면)"""
    u, v = turn(f, x, y, deg)
    a = max(abs(face), 0.22)
    k = Fx(f.w, f.h)
    e = np.hypot(u / (r * a), v / r)
    k.fill(np.hypot((u - 1) / (r * a), v / r) < 1, P["brass"][0])
    on = e < 1
    k.fill(on, P["brass"][1])
    k.fill(on & (u * 0.6 + v * 0.8 < r * 0.42), P["brass"][2])
    k.fill(on & (e > 0.62) & (u * 0.6 + v * 0.8 < -r * 0.2), P["brass"][3])
    if a > 0.45:
        q = r * 0.3
        k.fill((np.abs(u) < q * a + 0.45) & (np.abs(v) < q + 0.35), P["brass"][0])
        k.fill((np.abs(u) < q * a) & (np.abs(v) < q), INK)
        k.fill(on & (e < 0.62) & (e > 0.5) & (u + v > 0.5), P["brass"][3])
    lay(f, k)


def scrap(f: Fx, x: float, y: float, w: float, h: float, deg: float, flat: float, seed: int, ink: str = INK, mark: bool = True) -> None:
    """찢긴 종잇조각. flat은 기울어 보이는 정도, 글은 세로로 흘려 쓴 줄로만 보인다"""
    u, v = turn(f, x, y, deg)
    curl = np.sin(u / w * 2.6)
    v = v / max(flat, 0.45) + h * 0.16 * curl
    n = n2(seed, u / 3, v / 3)
    on = (np.abs(u) < w / 2 - (n > 0.7)) & (np.abs(v) < h / 2 - (n > 0.64) * 1.2)
    k = Fx(f.w, f.h)
    k.fill(on, P["paper"][3])
    k.fill(on & (curl > 0.45), P["paper"][2])
    k.fill(on & (curl < -0.35), P["ivory"][3])
    if mark and w > 7:
        col = np.floor((u + w) / 2.9)
        line = ((u + w) % 2.9) < 1
        k.fill(on & line & (np.abs(u) < w / 2 - 1.6) & (v > -h / 2 + 1.6) & (v < h / 2 - 1.8 - (col * 5 % 3) * 1.7), ink)
    lay(f, k)


def rope(f: Fx, pts: Sequence[Pt], w: float | Sequence[float], ramp: Sequence[str] = ROPE) -> None:
    """꼬인 밧줄"""
    wid = [w] * len(pts) if isinstance(w, (int, float)) else list(w)
    big = max(wid)
    on, u, s, lit = strip(f, pts, wid)
    tw = ((s + u * big * 1.2) / (big * 1.7)) % 1
    k = Fx(f.w, f.h)
    shade(k, on, lit - (tw < 0.3) * 0.6 + (tw > 0.62) * 0.15, ramp, [-0.1, 0.3, 0.72])
    lay(f, k)


def body(f: Fx, pts: Sequence[Pt], wid: Sequence[float], phase: float = 0, fins: bool = True) -> None:
    """비늘 덮인 이무기 몸통. 등에 지느러미가 서고 아래쪽에 배가 보인다"""
    on, u, s, lit = strip(f, pts, wid)
    if fins:
        d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(pts), axis=0).T))])
        g = Fx(f.w, f.h)
        for at in np.arange(6 - phase % 9, d[-1] - 3, 9):
            i = int(np.searchsorted(d, max(at, 0)))
            if at < 0 or i >= len(pts) or wid[i] < 2.4:
                continue
            x, y = pts[i][0], pts[i][1] - wid[i] * 0.8
            seg = dense([(x, y), (x + 4.4, y - 4.6)])
            g.put(tube(g, seg, ws(len(seg), lambda t: 2.2 * (1 - t) ** 0.7)), [P["teal"][1], P["teal"][2], P["teal"][3]], [0, 0.35, 0.7])
        lay(f, g)
    k = Fx(f.w, f.h)
    shade(k, on, lit, [P["blue"][0], P["blue"][1], P["blue"][2], P["blue"][3]], [-0.12, 0.42, 0.86])
    r = np.arcsin(np.clip(u, -1, 1)) * 0.95
    a, b = ((s + phase) / 6.2 + r) % 1, ((s + phase) / 6.2 - r) % 1
    seam = on & ((a < 0.17) | (b < 0.17))
    k.fill(seam, P["blue"][0])
    k.fill(seam & (lit > 0.3), P["blue"][1])
    k.fill(seam & (lit > 0.86), P["blue"][2])
    low = on & (lit < -0.3)
    k.fill(low, P["water"][3])
    k.fill(low & (((s + phase) % 4) < 1.1), P["water"][2])
    lay(f, k)


def lock(f: Fx, pts: Sequence[Pt], wid: Sequence[float], seed: int, sheen: float = 0.5) -> None:
    """긴 깃 한 타래. 올을 한 가닥씩 그어 결을 낸다. sheen은 윤기가 맺히는 자리(0~1)"""
    p = np.array(pts, float)
    w = np.array(wid, float)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-6)[:, None]
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    f.fill(tube(f, pts, [q + 0.5 if q > 0.4 else 0 for q in wid]) > 0, INK)
    g = np.random.default_rng(seed)
    n = max(2, int(max(wid) * 2.6))
    q = np.linspace(0, 1, len(p))
    for j in range(n):
        side = -1 + 2 * (j + 0.5) / n
        off = side + 0.34 * np.sin(s / g.uniform(11, 19) + g.uniform(0, 6))
        base = g.choice([0, 1, 1, 2, 2]) - (side > 0.5)
        stop = g.uniform(0.86, 1.0)
        spot = np.exp(-(((q - sheen - g.uniform(-0.1, 0.1)) / 0.14) ** 2)) * (1.7 - abs(side + 0.3) * 1.5)
        lv = np.clip(np.round(base + spot), 0, 4).astype(int)
        for i in range(len(p)):
            if w[i] > 0.3 and q[i] <= stop:
                f.px(p[i, 0] - t[i, 1] * off[i] * w[i], p[i, 1] + t[i, 0] * off[i] * w[i], PLUME[lv[i]])


def needle(f: Fx, x: float, y: float, ln: float, deg: float, w: float = 0.7) -> None:
    """(x, y)가 끝인 쇠바늘. deg는 날아가는 쪽. 끝은 길게 뾰족하고 꼬리도 가늘다"""
    tail = polar(x, y, ln, deg + 180)
    pts = dense([(x, y), tail])
    on, u, _, _ = strip(f, pts, ws(len(pts), lambda t: 0.45 + (w + 0.35) * min(1.0, t * 2.2) * (1 if t < 0.55 else 1 - (t - 0.55) * 1.5)))
    k = Fx(f.w, f.h)
    # 아래로 꽂히는 바늘이라 폭 방향으로만 밝기를 나눈다
    side = -u if cos(radians(deg)) >= 0 and sin(radians(deg)) >= 0 else u
    k.fill(on, P["steel"][3])
    k.fill(on & (side < -0.1), WHITE)
    k.fill(on & (side > 0.45), P["steel"][1])
    lay(f, k, P["steel"][0])


def sword(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """작은 칼. s는 길이"""
    u, v = turn(f, x, y, deg)
    u, v = u / s, v / s
    k = Fx(f.w, f.h)
    blade = (u > -0.14) & (u < 0.5) & (np.abs(v) < 0.105 * np.clip((0.52 - u) * 7, 0, 1))
    k.fill(blade, P["steel"][2])
    k.fill(blade & (v < 0.02), P["steel"][4])
    k.fill((u > -0.44) & (u < -0.2) & (np.abs(v) < 0.055), P["lacquer"][3])
    k.fill((u > -0.23) & (u < -0.13) & (np.abs(v) < 0.2), P["brass"][2])
    k.fill((u > -0.5) & (u < -0.42) & (np.abs(v) < 0.08), P["brass"][3])
    lay(f, k)


def plate(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """갑옷 비늘 한 조각"""
    u, v = turn(f, x, y, deg)
    on = (np.abs(u) < s * 0.42) & (v > -s * 0.5) & (v < s * 0.5 * np.sqrt(np.clip(1 - (u / (s * 0.46)) ** 2, 0, 1)))
    k = Fx(f.w, f.h)
    shade(k, on, -(u + v) / s, [P["steel"][1], P["steel"][2], P["steel"][3], P["steel"][4]], [-0.35, 0.05, 0.42])
    k.fill(on & (np.abs(v + s * 0.28) < 0.6) & (np.abs(u) < s * 0.16), P["red"][2])
    lay(f, k)


STAR = [(0, -1.0), (0.26, -0.34), (0.98, -0.3), (0.42, 0.14), (0.62, 0.84), (0, 0.44), (-0.62, 0.84), (-0.42, 0.14), (-0.98, -0.3), (-0.26, -0.34)]


def star(f: Fx, x: float, y: float, r: float) -> None:
    """다섯모 별. 갈피마다 밝은 면과 어두운 면이 갈린다"""
    ang = np.degrees(np.arctan2(f.Y - y, f.X - x))
    on, lit = np.zeros(f.X.shape, bool), np.zeros(f.X.shape, bool)
    for i in range(10):
        (ax, ay), (bx, by) = STAR[i], STAR[(i + 1) % 10]
        a0, a1 = np.degrees(np.arctan2(ay, ax)), np.degrees(np.arctan2(by, bx))
        sec = ((ang - a0) % 360) < ((a1 - a0) % 360)
        nx, ny = by - ay, ax - bx
        d = ((f.X - x) / r - ax) * nx + ((f.Y - y) / r - ay) * ny
        on |= sec & (d <= 0)
        if i in (0, 2, 7, 8, 9):
            lit |= sec
    k = Fx(f.w, f.h)
    k.fill(on, P["brass"][2])
    k.fill(on & lit, P["brass"][3])
    k.fill(on & (np.hypot(f.X - x + r * 0.12, f.Y - y + r * 0.12) < r * 0.34), P["fire"][4])
    lay(f, k, P["brass"][0])


# ---------- 바람 ----------

def whirl(x0: float, y0: float, x1: float, y1: float, r: float, side: int, turns: float = 1.25, wave: float = 2.0) -> list[Pt]:
    """곧게 불다가 끝에서 말리는 바람 길. side는 말리는 쪽(1 아래, -1 위)"""
    pts = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + wave * sin(t * pi * 1.6)) for t in np.linspace(0, 1, 90)]
    ex, ey = pts[-1]
    for t in np.linspace(0, 1, 80)[1:]:
        a = -pi / 2 + 2 * pi * turns * t
        rr = r * (1 - 0.72 * t)
        pts.append((ex + rr * cos(a) + (r - rr) * 0.1, ey + side * (r + rr * sin(a))))
    return pts


def gale(f: Fx, path: Sequence[Pt], lo: float, hi: float, w: float, ramp: Sequence[str], th: Sequence[float] = (0, 0.24, 0.46, 0.66, 0.84)) -> None:
    n = len(path)
    seg = path[int(max(0, lo) * n) : int(max(0, min(1, hi)) * n)]
    if len(seg) > 6:
        f.put(tube(f, seg, ws(len(seg), spindle(w, 0.68))), ramp, th)


PHEASANT = [
    [P["hair"][0], P["fox"][0], P["fox"][1], P["fox"][3]],
    [P["teal"][0], P["teal"][1], P["teal"][2], P["teal"][3]],
    [P["lacquer"][0], P["red"][1], P["red"][2], P["red"][3]],
    [P["dirt"][0], P["dirt"][2], P["dirt"][4], P["paper"][3]],
]


def gust() -> list[Fx]:
    fs = frames(80, 64, 9)
    # (길, 굵기, 시작 시각)
    lines = [
        (whirl(3, 35, 54, 27, 9, 1, 1.3, -5), 4.6, 0.04),
        (whirl(4, 23, 44, 19, 6, -1, 1.2, 3), 3.4, 0.1),
        (whirl(5, 47, 60, 49, 7, -1, 1.25, 4), 4.0, 0.08),
        (whirl(8, 57, 44, 59, 3.2, -1, 1.1, 1), 2.4, 0.2),
        (whirl(16, 12, 66, 15, 5, 1, 1.2, -3), 2.8, 0.26),
        (whirl(14, 41, 66, 40, 5, 1, 1.1, 3), 2.4, 0.34),
    ]
    # 날개가 공기를 때려 밀려 나가는 바람 날: (가운데 x, 반지름, 굵기, 벌어진 각도)
    beats = [((-14, 32, 7.5, 58), (-9, 20, 4.5, 56)), ((-10, 52, 8.5, 34),), ((-6, 74, 4.2, 20),)]
    for k, f in enumerate(fs):
        for path, w, late in lines:
            t = (k + 1.6) / 7.4 - late
            hi, lo = min(1, t * 1.55), (t - 0.5) * 1.3
            fade = 1 if k < 7 else (0.8, 0.6)[k - 7]
            gale(f, path, lo, hi, w * fade, WIND if k < 8 else WIND[:4])
        if k < len(beats):
            for x, r, w, a in beats[k]:
                arc = [polar(x, 33, r, d) for d in np.linspace(-a, a, 150)]
                f.put(tube(f, arc, ws(150, spindle(w, 0.5)), f.X + (n2(303, f.Y / 7, f.X * 0 + k) - 0.5) * 2), WIND, [0, 0.16, 0.34, 0.54, 0.72])
        if k == 8:
            f.cut(holes(f, 301, 4) < 0.42)
            f.clean(4)
    # 깃털: (시작, 끝, 봉우리, 길이, 색, 처음 각도, 도는 속도, 나오는 프레임)
    plumes = [
        ((20, 34), (67, 22), -12, 25, 0, -30, 31, 0), ((14, 48), (62, 50), -8, 22, 1, 24, -33, 1), ((20, 22), (45, 13), -3, 20, 2, -50, 37, 1),
        ((14, 40), (32, 42), -14, 21, 3, 10, 43, 3), ((16, 50), (68, 37), 8, 18, 0, 40, -44, 4),
    ]
    for a, b, arc, ln, c, d0, dv, born in plumes:
        for k in range(born, 9):
            t = min(1.0, (k - born + 0.6) / (8.6 - born)) ** 0.72
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + arc * sin(pi * t)
            size = ln * (0.75 if k == born else 1 if k < 7 else 0.85 if k == 7 else 0.65)
            x, y = min(max(x, size / 2 + 2), 77 - size / 2), min(max(y, size / 2 + 1), 62 - size / 2)
            feather(fs[k], x, y, size, max(1.7, size * 0.125), d0 + dv * (k - born), PHEASANT[c], 2.8)
    return fs


def deathwind() -> list[Fx]:
    n = 12
    fs = frames(144, 80, n)
    lines = [
        (whirl(4, 38, 100, 30, 12, 1, 1.3, -9), 6.0, 0.0), (whirl(4, 22, 84, 27, 7.5, -1, 1.2, 6), 4.2, 0.1), (whirl(4, 56, 112, 58, 9, -1, 1.25, 8), 5.2, 0.05),
        (whirl(12, 70, 80, 70, 4.5, -1, 1.1, -4), 2.8, 0.16), (whirl(24, 10, 118, 13, 6, 1, 1.15, 5), 3.0, 0.18), (whirl(30, 46, 124, 44, 6, 1, 1.1, -6), 3.2, 0.24),
    ]
    dim = [P["rock"][0], P["steel"][0], P["steel"][1], P["ivory"][0]]
    for k, f in enumerate(fs):
        t0 = (k + 1.5) / 8.6
        # 뒤에 깔리는 어두운 바람
        for i, (path, w, late) in enumerate(lines):
            t = t0 - late - 0.05
            back = [(x, max(5, min(75, y + (5 if i % 2 else -5)))) for x, y in path[:88]]
            if k < 10:
                gale(f, back, (t - 0.5) * 1.3, t * 1.5, w * 0.62, dim, (0, 0.3, 0.56, 0.8))
        for path, w, late in lines:
            t = t0 - late
            fade = 1 if k < 8 else (0.85, 0.7, 0.55, 0.4)[k - 8]
            gale(f, path, (t - 0.5) * 1.25, min(1, t * 1.5), w * fade, ASH if k < 10 else ASH[:4])
        if k >= 9:
            f.cut(holes(f, 311, 5) < (0.3, 0.42, 0.55)[k - 9])
            f.clean(5)
    # 바람을 타는 넋: (y, 크기, 시작 프레임, 흔들림)
    for y0, s, born, ph in ((36, 1.0, 0, 0.0), (18, 0.78, 2, 2.0), (58, 0.86, 1, 4.0)):
        for k in range(born, 9):
            t = (k - born) / (8 - born)
            x, y = 26 + 94 * t**0.9, y0 + 5 * sin(t * 6 + ph)
            f = fs[k]
            r = 7.6 * s * (0.8 if k == born else 1)
            g = Fx(f.w, f.h)
            tail = [(x - q * 21 * s, y + 3.4 * sin(q * 5 + k * 1.1 + ph) * q) for q in np.linspace(0, 1, 50)]
            v = tube(g, tail, ws(50, lambda q: r * (1 - q) ** 0.75))
            g.put(v, [P["ivory"][0], P["ivory"][1], P["ivory"][2], P["ivory"][3]], (0, 0.14, 0.32, 0.5))
            if k == 8:
                g.cut(holes(g, 316, 4) < 0.5)
                g.clean(4)
            lay(f, g, P["rock"][0])
            if k < 8:  # 퀭한 눈과 벌린 입
                for ex in (-0.12, 0.5):
                    f.fill(np.hypot((f.X - x - ex * r) / (0.21 * r), (f.Y - y + 0.16 * r) / (0.32 * r)) < 1, INK)
                f.fill(np.hypot((f.X - x - 0.24 * r) / (0.18 * r), (f.Y - y - 0.52 * r) / (0.27 * r)) < 1, INK)
    papers = [((13, 26), (120, 15), 13, 10, 20, 37, 0), ((12, 50), (130, 54), 14, 11, -20, -31, 0), ((13, 62), (102, 66), 12, 9, 50, 43, 2), ((12, 16), (80, 32), 13, 10, -40, 33, 2),
              ((13, 40), (131, 34), 11, 9, 10, -47, 4), ((14, 60), (62, 50), 12, 9, 80, 29, 4)]
    for i, (a, b, w, h, d0, dv, born) in enumerate(papers):
        for k in range(born, n):
            t = min(1.0, (k - born + 0.4) / (11.4 - born)) ** 0.85
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + 6 * sin(t * 7 + i)
            q = 1 if k < 9 else (0.85, 0.66, 0.45)[k - 9]
            scrap(fs[k], x, min(max(y, 11), 68), w * q, h * q, d0 + dv * (k - born), 0.6 + 0.4 * abs(cos(k * 0.8 + i)), 320 + i)
    return fs


# ---------- 비 ----------

def healrain() -> list[Fx]:
    n = 11
    fs = frames(96, 80, n)
    g = np.random.default_rng(331)
    for i, (px, py) in enumerate(scatter(332, 46)):
        x0, land = 2 + 80 * px, 56 + 19 * py
        born = i * 0.16 - 2.2 + g.uniform(-0.3, 0.3)
        big = i % 3 == 0
        for k in range(n):
            t = (k - born) / 2.6
            y = 4 + (land - 4) * t
            x = x0 + 0.16 * (y - 4)
            f = fs[k]
            if 0 <= t < 0.97:
                ln = min(y - 1.5, 19 if big else 12)
                if ln > 2:
                    seg = dense([(x, y), (x - 0.16 * ln, y - ln)])
                    f.put(tube(f, seg, ws(len(seg), lambda q, w=(2.7 if big else 1.9): w * (1 - q) ** 0.7)), FOX, [0, 0.22, 0.44, 0.66, 0.86])
            elif 0.97 <= t < 1.8:  # 땅에 닿아 번지는 동그라미
                q = (t - 0.97) / 0.83
                x = x0 + 0.16 * (land - 4)
                r = 2.5 + 4 * q
                if 7 < x < 89:
                    ring(f, x, land, r, r * 0.34, 0.9, FOX[1:4] if q < 0.6 else FOX[1:3], [0, 0.3, 0.6])
                    if q < 0.5:
                        for sx in (-1, 1):
                            f.spark(x + sx * 3, land - (5 if big else 3), 1, FOX[1:])
    # 빗방울이 초록 빛방울이 되어 떠오른다
    for i, (px, py) in enumerate(scatter(333, 26)):
        born = 1.6 + (i * 0.569 % 1) * 4.6
        x0, y0 = 11 + 73 * px, 70 - 26 * py
        for k in range(n):
            t = k - born
            if t < 0 or t > 5.2:
                continue
            x, y = x0 + 2.4 * sin(t * 1.1 + i), y0 - 8.5 * t + 0.4 * t * t
            f = fs[k]
            if i % 2 == 0 and t < 4.2:
                r = (2.6 + 2.2 * min(1.0, t / 1.4)) * (1 if t < 3 and k < 10 else 0.72)
                if r > 4:
                    for d in (0, 90, 180, 270):  # 네 갈래 빛살
                        seg = dense([polar(x, y, 2, d), polar(x, y, r + 3.2, d)])
                        f.put(tube(f, seg, ws(len(seg), lambda q: 1.6 * (1 - q) + 0.3)), HEAL[2:4], [0, 0.4])
                f.put(tube(f, [(x, y)], [r]), HEAL, [0, 0.2, 0.4, 0.58, 0.74])
            else:
                f.spark(x, y, 4 if t < 3 and i % 4 == 1 else 3 if t < 3.6 else 2 if t < 4.6 else 1, HEAL)
    return fs


def ironrain() -> list[Fx]:
    n = 12
    fs = frames(144, 112, n)
    deg = 68
    slope = 1 / np.tan(radians(deg))
    # (꽂히는 자리, 꽂히는 시각, 길이)
    g = np.random.default_rng(335)
    spots = [(16 + 118 * px, 78 + 28 * py, 0.6 + i * 0.19 + g.uniform(-0.3, 0.3), g.uniform(28, 40)) for i, (px, py) in enumerate(scatter(336, 34))]
    for x, y, at, ln in sorted(spots, key=lambda s: s[1]):
        for k in range(n):
            f = fs[k]
            t = k - at
            if t < 0:
                d = -t * 42  # 한 프레임에 나아가는 거리
                ty = y - d
                tx = x - d * slope
                top = ty - ln * 0.93
                if ty < 10 or tx < 4:
                    continue
                size = min(ln, (ty - 3) / 0.93, (tx - 3) / 0.375)
                if size < 7:
                    continue
                if top > 14 and tx > 26:  # 꼬리에 남는 빛줄기
                    room = min(30, (top - 3) / 0.93, (tx - ln * 0.375 - 3) / 0.375)
                    if room > 3:
                        p0 = polar(tx, ty, ln * 0.9, deg + 180)
                        seg = dense([p0, polar(*p0, room, deg + 180)])
                        f.put(tube(f, seg, ws(len(seg), lambda q: 1.5 * (1 - q) + 0.3)), WIND[1:4], [0, 0.3, 0.7])
                needle(f, tx, ty, size, deg)
            elif k < 9 or (k < 11 and int(x * 7 + y) % 5 > k - 8):
                shake = (3 if t < 1 else -2 if t < 2 else 0) * (1 if int(x) % 2 else -1)
                q = ln * (0.68 if k < 10 else 0.42)
                needle(f, x, y, q, deg + shake + (int(x * 3) % 17 - 8))
                m = (np.hypot((f.X - x) / 3.8, (f.Y - y) / 1.7) < 1) & (f.Y >= y - 1)
                f.fill(m, P["rock"][1])
                f.fill(m & (f.Y < y + 0.5), P["rock"][3])
            if 0 <= t < 1:  # 꽂히는 순간의 불꽃
                rays = [(-150, 9, 2), (-115, 13, 2.2), (-70, 13, 2.2), (-32, 9, 2)]
                f.put(flames(f, x, y, rays, 0, 3), FIRE[2:], [0, 0.2, 0.4, 0.58, 0.76])
            elif 1 <= t < 2:
                for a, r in ((-155, 9), (-118, 14), (-66, 15), (-28, 10)):
                    f.spark(*polar(x, y, r, a), 2, EMBER[1:])
            elif 2 <= t < 3:
                for a, r in ((-140, 12), (-52, 13)):
                    f.spark(*polar(x, y, r, a), 1, EMBER[1:])
    for i, (x, y, _, _) in enumerate(spots):  # 쇳가루로 부서진다
        for k in (9, 10, 11):
            if (i + k) % 2:
                for j in range(3):
                    fs[k].spark(x - j * 3 + g.uniform(-4, 4), y - 5 - j * 6 - (k - 9) * 3 + g.uniform(-3, 3), 2 if k < 11 and j == 1 else 1, WIND[1:])
    return fs


# ---------- 먼지와 돌 ----------

def broomdust() -> list[Fx]:
    n = 10
    fs = frames(112, 56, n)
    heads = [34, 62, 88, 101, 103, 104, 105, 106, 106, 106]
    g = np.random.default_rng(343)
    # 빗살 한 묶음이 땅을 긁고 휘어 올라간 자국: (높이, 뒤처짐, 굵기)
    tines = [(-23, 15, 1.6), (-17, 6, 2.2), (-11, 1, 2.6), (-5, 0, 2.6), (1, 3, 2.2), (6, 9, 1.6)]
    # 앞머리에 몰려 구르다 뒤로 처지는 먼지: (앞머리에서 떨어진 거리, 높이, 반지름)
    rolls = [(-4, 47, 5.2), (-11, 42, 6.6), (-17, 48, 4.4), (-25, 44, 6.2), (-31, 49, 3.8), (-40, 46, 5.6), (-49, 49, 3.6), (-57, 47, 4.6), (-68, 49, 3.6)]
    for k, f in enumerate(fs):
        grow = (0.42, 0.8, 1.05, 1.15, 1.12, 1.0, 0.85, 0.66, 0.46, 0)[k]
        if k < 6:  # 빗자루 살이 쓸고 간 결
            reach = (28, 50, 62, 48, 30, 16)[k]
            for i, (dy, late, w) in enumerate(tines):
                x1 = heads[k] + 4 - late
                x0 = max(4, x1 - reach + (i * 37 % 13))
                if x1 - x0 < 6:
                    continue
                pts = bez((x0, 45 + dy * 0.18), ((x0 + x1) / 2 + 6, 49 + dy * 0.45), (x1, 34 + dy), 190)
                f.put(tube(f, pts, ws(190, spindle(w * (1, 1.1, 1, 0.8, 0.62, 0.5)[k], 0.72))), [P["dirt"][1], P["dirt"][4], P["paper"][3], WHITE] if i % 2 else [P["dirt"][1], P["dirt"][3], P["dirt"][5], P["ivory"][3]], [0, 0.24, 0.5, 0.78])
        puffs = []
        for i, (dx, y, r) in enumerate(rolls):
            x = heads[k] + dx * min(1.0, 0.5 + k * 0.1)
            rr = r * grow
            yy = y - max(0, k - 3) * (0.8 + (i * 5 % 4) * 0.9)
            if x - rr * 1.4 > 3 and rr > 1.2 and yy - rr * 1.4 > 2 and not (k > 6 and i % 3 == k % 3):
                puffs.append((min(x, 107 - rr * 1.4), min(yy, 53 - rr * 1.1), rr))
        if puffs:
            puff(f, puffs, MUD, 341, 3 if k < 7 else 1.5)
    for i in range(20):  # 지푸라기
        born = (i * 0.618 % 1) * 3.2
        x0, y0 = 12 + born * 26 + g.uniform(-4, 4), g.uniform(34, 44)
        vx, vy = g.uniform(3, 10), -g.uniform(6, 12.5)
        spin, a0, ln = g.uniform(-50, 50), g.uniform(0, 180), g.uniform(7, 12)
        for k in range(n):
            t = k - born + 0.4
            if t < 0:
                continue
            x, y = x0 + vx * t * (1 - 0.04 * t), min(y0 + vy * t + 1.05 * t * t, 51)
            if not 8 < x < 103 or y < 7 or (k > 7 and i % 3 != k - 8) or (k == 9 and i % 2):
                continue
            a = (a0 + spin * t) if y < 50 else (i * 23) % 24 - 12
            seg = dense([polar(x, y, ln / 2, a), polar(x, y, ln / 2, a + 180)])
            f = fs[k]
            for px, py in seg:
                f.px(px, py + 1, P["dirt"][0])
            for j, (px, py) in enumerate(seg):
                f.px(px, py, P["fox"][2] if j < len(seg) * 0.3 else P["fox"][3] if j < len(seg) * 0.6 else P["paper"][3])
    for x, y in ((40, 20), (62, 14), (84, 22), (98, 30), (74, 34), (52, 40)):
        fs[9].spark(x, y, 2 if x % 4 else 1, MUD)
    return fs


def slam() -> list[Fx]:
    n = 11
    fs = frames(112, 80, n)
    cx, gy = 56, 66
    f = fs[0]  # 내리꽂히는 기세
    for x, y0, y1, w in ((56, 4, 66, 9), (43, 14, 60, 3.4), (69, 10, 60, 3.4), (35, 26, 58, 2), (77, 24, 58, 2)):
        seg = dense([(x, y0), (x, y1)])
        f.put(tube(f, seg, ws(len(seg), spindle(w, 0.86))), [P["rock"][1], P["rock"][3], P["ivory"][2], P["ivory"][3], WHITE], [0, 0.18, 0.4, 0.6, 0.78])
    f.put(flames(f, cx, gy, [(180, 24, 4), (0, 24, 4), (205, 18, 4), (-25, 18, 4)], 0, 7), FIRE[2:], [0, 0.18, 0.36, 0.54, 0.7])

    def split(f: Fx, r: float, w: float, hot: bool) -> None:
        """땅이 갈라진 금"""
        g = np.random.default_rng(351)
        v = np.full(f.X.shape, -9.0)
        for i in range(8):
            d = 18 + i * 45 + g.uniform(-9, 9)
            ln = r * (1 if i % 2 else 0.74)
            pts = [(cx, gy)] + [polar(cx, gy, ln * t, d + g.uniform(9, 16) * (1 if j % 2 else -1)) for j, t in enumerate((0.25, 0.5, 0.75, 1.0))]
            seg = dense(pts)
            fork = dense([pts[2], polar(cx, gy, ln * 0.86, d + 26 * (1 if i % 2 else -1))])
            for dy in (-0.34, 0, 0.34):  # 누운 가는 금이 줄 사이로 빠지지 않게 세 번 훑는다
                Y = (f.Y + dy - gy) / 0.27 + gy
                v = np.maximum(v, tube(f, seg, ws(len(seg), lambda t: w * (1 - t) ** 0.7 + 0.6), f.X, Y))
                v = np.maximum(v, tube(f, fork, ws(len(fork), lambda t: w * 0.4 * (1 - t) + 0.5), f.X, Y))
        f.put(v, [P["fire"][0], P["fire"][2], P["fire"][4]] if hot else [P["rock"][1], INK, INK], [0, 0.3, 0.7])

    def dust(f: Fx, spread: float, rise: float, r: float, seed: int, keep: Callable[[int], bool]) -> None:
        """옆으로 밀려나는 먼지. 뒤 → 앞"""
        for y, m, off in ((gy - 4, 0.86, 0.5), (gy + 2, 1.0, 0.0)):
            ps = []
            for i in range(11):
                a = -1 + 2 * (i + off) / 10.5
                if abs(a) > 1.02 or not keep(i):
                    continue
                x = cx + spread * np.sign(a) * abs(a) ** 0.7
                h = rise * (0.2 + 0.8 * abs(cos(i * 1.9 + off * 3))) * (0.35 + 0.65 * abs(a))
                rr = 0.72 * r * m * (0.66 + 0.5 * abs(sin(i * 2.3 + off)))
                ps.append((min(max(x, rr * 1.4 + 3), 108 - rr * 1.4), min(y - h, 75 - rr * 1.3), rr))
            puff(f, ps, GRIT, seed, 3 if r > 4 else 1.5)

    keys = {1: (30, 6, 8), 2: (39, 13, 10.5), 3: (44, 18, 11.5), 4: (47, 22, 11), 5: (49, 26, 9.4), 6: (50, 30, 7.6), 7: (51, 34, 5.4), 8: (51, 38, 3.6), 9: (51, 42, 2.2)}
    for k, (sp, ri, r) in keys.items():
        dust(fs[k], sp, ri, r, 353, (lambda i: True) if k < 6 else (lambda i, k=k: i % 3 != k % 3))
    for k in range(1, 9):  # 금은 먼지 앞에 보인다
        split(fs[k], (34, 44, 46, 46, 46, 44, 38, 28)[k - 1], (4, 5.4, 5, 4.6, 4, 3.2, 2.2, 1.2)[k - 1], k < 3)
    f = fs[1]
    f.put(flames(f, cx, gy - 5, [(d, r, w) for d, r, w in ((-90, 56, 10), (-62, 42, 7), (-118, 42, 7), (-32, 43, 7), (-148, 43, 7), (-6, 47, 7), (-174, 47, 7))], 0, 15), FIRE[2:],
          [0, 0.12, 0.26, 0.4, 0.54])
    f = fs[2]
    f.put(flames(f, cx, gy - 6, [(d, r, 3.6) for d, r in ((-90, 56), (-64, 48), (-116, 48), (-38, 46), (-142, 46))], 0, 0, None, None, 0.5), FIRE[2:], [0, 0.2, 0.42, 0.62, 0.8])
    # 튀는 돌: (vx, vy, 크기). 처음에 확 벌어지고 차츰 느려진다
    stones = [(-6.0, -12, 5.6), (5.6, -13.6, 6.4), (-3.4, -16.6, 4.6), (3.0, -17.4, 3.6), (7.0, -9.6, 4.4), (-7.2, -8.6, 4.8), (-4.8, -14.6, 2.6), (4.4, -10.5, 2.8), (0.8, -14.4, 5), (-1.8, -10, 2.4)]
    for i, (vx, vy, s) in enumerate(stones):
        for k in range(2, n):
            t = k - 0.4
            x = cx + vx * 7.2 * (1 - 0.66 ** min(t, 6))
            y = min(gy - 4 + vy * t + 1.75 * t * t, gy + 4 - s)
            if k >= 9 and s < 4:
                continue
            q = s * (1 if k < 9 else 0.78 if k == 9 else 0.5)
            rock(fs[k], min(max(x, s + 3), 108 - s), max(y, s + 3), q, i * 40 + k * 38 * (1 if vx > 0 else -1), 360 + i)
    for k, ps in {2: ((20, 30), (92, 26), (40, 12), (74, 10)), 3: ((12, 26), (100, 20), (48, 8), (84, 34)), 4: ((8, 34), (104, 32), (30, 16), (66, 6)),
                  9: ((22, 28), (88, 24), (54, 20), (70, 40), (36, 44)), 10: ((18, 24), (92, 20), (52, 12), (72, 32), (34, 36), (60, 48))}.items():
        for j, (x, y) in enumerate(ps):
            fs[k].spark(x, y, 2 if j % 2 else 1, GRIT)
    return fs


# ---------- 접동새와 귀뚜라미 ----------

def wail() -> list[Fx]:
    n = 12
    fs = frames(96, 96, n)
    c = 47.5

    def sound(f: Fx, r: float, k: int, i: int) -> None:
        """떨리며 번지는 소리. 좌우로 굵고 위아래로는 가늘다"""
        pts, wid = [], []
        for a in np.linspace(0, 2 * pi, 700):
            rr = min(r + (1.0 + r / 26) * sin(a * 11 + k * 2.1 + i * 2), 44.4)
            pts.append((c + rr * cos(a), 46 + rr * sin(a) * 0.98))
            wid.append((4.6 - r / 20) * (0.26 + 0.9 * abs(cos(a)) ** 1.4))
        f.put(tube(f, pts, wid), PALE, [0, 0.18, 0.38, 0.58, 0.8])

    for k, f in enumerate(fs):
        for i in range(4):  # 두 프레임마다 새 파문
            r = 20 + (k - 0.6 - i * 2.4) * 7
            if 18 < r < 45:
                sound(f, r, k, i)
        if k > 9:
            f.cut(holes(f, 372, 6) < (0.34, 0.54)[k - 10])
            f.clean(5)
        if k > 10:
            continue
        g = Fx(f.w, f.h)  # 깃과 얼굴. 끝에서는 함께 흩어진다
        op = (0.5, 0.85, 1.0, 1.0, 0.9, 1.0, 0.9, 1.0, 0.85, 0.7, 0.6)[k]
        x0, y0 = c + (0, 0, 1, -1, 1, -1, 1, -1, 0, 0, 0)[k], 42.0 - max(0, k - 8) * 2
        thin = 1 if k < 9 else (0.8, 0.55)[k - 9]
        for s in (-1, 1):  # 얼굴 뒤로 흘러내리는 긴 깃
            for j in range(5):
                sway = (2.4 + j * 0.7) * sin(k * 1.25 + j * 0.8 + (s > 0)) + s * max(0, k - 7) * 1.6
                a = (x0 + s * (3 + j * 2.6), y0 - 15 + j * 1.6)
                pts = bez(a, (x0 + s * (17 + j * 2.4), y0 - 6 + j * 2), (x0 + s * (11 + j * 3.6) + sway, y0 + 34 - j * 3.4), 90)
                lock(g, pts, ws(90, lambda t: 3.1 * thin * (1 - t * 0.8) * min(1, 0.4 + t * 3)), 371 + j + 9 * (s > 0), 0.3)
        h = Fx(f.w, f.h)
        u, v = f.X - x0, f.Y - y0
        e = np.hypot(u / 13.6, v / 15.4)
        on = e < 1
        shade(h, on, 0.95 - e * 0.55 - (u * 0.55 + v * 0.3) / 20, [P["night"][3], P["night"][4], P["steel"][3], P["steel"][4], WHITE], [0.1, 0.3, 0.48, 0.74])
        for s in (-1, 1):
            ex, ey = u - s * 6.8, v + 2.5 - s * (u - s * 6.8) * 0.42
            h.fill(np.hypot(ex / 4.4, ey / (3.2 + 1.6 * op)) < 1, P["night"][2])  # 꺼진 눈두덩
            h.fill(np.hypot(ex / 3.4, ey / (2.2 + 1.5 * op)) < 1, INK)
            h.fill((np.abs(ex + 0.4) < 0.7) & (np.abs(ey - 0.4) < 0.7), P["foxfire"][2])
            h.fill(on & (np.abs(v + 9 - s * ex * 0.5) < 0.7) & (np.abs(ex) < 3.6), P["steel"][1])
        top, gape = 0.5 - 1.5 * op, 9.5 * op  # 벌린 부리. 위 부리, 목구멍, 아래 부리의 차례로 내려간다
        low = np.hypot(u / (5.4 + op), (v - top - 5 - gape * 0.5) / (3.4 + gape * 0.62))
        h.fill(low < 1.2, INK)
        h.fill(low < 1, P["brass"][1])
        h.fill((low < 1) & (u < -1.5), P["brass"][2])
        throat = np.hypot(u / (3.6 + op), (v - top - 4 - gape * 0.42) / (1.6 + gape * 0.52))
        h.fill(throat < 1, P["red"][0])
        h.fill((throat < 1) & (np.hypot(u / 3, (v - top - 4 - gape * 0.8) / (0.6 + gape * 0.26)) < 1), P["red"][2])
        bill = np.abs(u) / 6.6 + np.clip(v - top, 0, None) / 7.6
        h.fill((bill < 1.22) & (v > top - 1.4), INK)
        h.fill((bill < 1) & (v > top - 0.4), P["brass"][2])
        h.fill((bill < 1) & (v > top - 0.4) & (u < -0.5) & (bill > 0.3), P["brass"][3])
        h.fill((bill < 1) & (v > top - 0.4) & (u > 2.2), P["brass"][1])
        lay(g, h)
        for s in (-1, 1):  # 이마를 덮는 앞깃
            for j in range(3):
                pts = bez((x0 + s * 0.5, y0 - 16 + j * 0.5), (x0 + s * (8 + j * 2.4), y0 - 17 + j * 2), (x0 + s * (12.6 + j * 0.6), y0 - 1 + j * 7), 60)
                lock(g, pts, ws(60, lambda t: 2.6 * thin * (1 - t * 0.75)), 378 + j + 5 * (s > 0), 0.34)
        if k >= 9:
            g.cut(holes(g, 371, 6) < (0.36, 0.6)[k - 9])
            g.clean(9)
        lay(f, g, None)
    # 눈물
    for i in range(16):
        s = -1 if i % 2 else 1
        born = 1 + (i // 2) * 0.95
        for k in range(n):
            t = k - born
            if t < 0:
                continue
            x, y = c + s * (5.8 + 1.6 * t + (i % 3)), 45 + 4 * t + 2.2 * t * t
            if y > 88 or (k > 9 and t < 1.6):
                continue
            seg = dense([(x, y), (x - s * 0.8, y - 6)])
            fs[k].put(tube(fs[k], seg, ws(len(seg), lambda q: 2.7 * (1 - q) ** 0.8)), FOX, [0, 0.24, 0.46, 0.68, 0.86])
    return fs


def hairbind() -> list[Fx]:
    n = 11
    fs = frames(72, 80, n)
    c = 36

    # 감는 다발: (시작 높이, 끝 높이, 감는 수, 처음 각도, 굵기, 늦음)
    locks = [(71, 55, 1.35, pi * 0.95, 4.0, 0.0), (60, 42, 1.35, pi * 1.9, 4.2, 0.1), (47, 28, 1.35, pi * 0.9, 4.2, 0.22), (33, 16, 1.3, pi * 1.95, 3.8, 0.34)]
    # (감는 비율, 폭, 굵기 배율)
    keys = [(0, 23, 1), (0.68, 22.5, 0.95), (1.0, 22, 1), (1.34, 20, 1), (1.34, 17, 1.06), (1.34, 13.5, 1.14), (1.34, 15, 1.1), (1.34, 13, 1.16), (1.34, 18, 0.88)]
    for k, (go, rx, m) in enumerate(keys):
        f = fs[k]
        if k in (5, 7):  # 조이는 순간
            f.put(flames(f, c, 42, [(a, r, 2.6) for a, r in ((-150, 31), (-30, 31), (180, 32), (0, 32), (150, 31), (30, 31), (-112, 37), (-68, 37))], 0, 0, None, None, 0.7), GLOOM, [0, 0.25, 0.5, 0.75])
        parts = []
        for j, (y0, y1, tn, a0, w, late) in enumerate(locks):
            hi = min(1.0, go - late)
            if hi <= 0.12:
                continue
            for i, (front, pts, ts) in enumerate(helix(c, y0, y1, rx, 4.6, tn, a0, 0, hi)):
                parts.append((front, pts, [w * m * min(1.0, 0.12 + t * 5) * min(1.0, 0.12 + (hi - t) * 3.4) * (1 if front else 0.86) for t in ts], 381 + j * 3 + i))
            for end, at in ((0, a0), (1, a0 + 2 * pi * tn * hi)):  # 풀려나와 나부끼는 두 끝
                x, y = c + rx * cos(at), (y0 + (y1 - y0) * hi * end) + 4.6 * sin(at)
                s = 1 if cos(at) > 0 else -1
                sway = 2.4 * sin(k * 1.3 + j * 1.9 + end * 2)
                if y > 63:  # 땅에 닿은 끝은 늘어질 자리가 없다
                    continue
                for z, (far, drop) in enumerate(((9, 19), (5, 14))):  # 어깨너머로 늘어지는 깃 끝
                    tip = (min(max(x + s * far + sway, 4), 67), min(y + drop, 75))
                    path = bez((x - s * 3, y), (x + s * (far + 5), y - 3 + z * 2), tip, 70)
                    path = [(min(max(px, 4), 67), py) for px, py in path]
                    parts.append((False, path, ws(70, lambda t, q=w * m: q * 0.62 * (1 - t) ** 0.7), 396 + j * 4 + end * 2 + z))
        for front, pts, wid, seed in sorted(parts, key=lambda q: q[0]):
            lock(f, pts, wid, seed, 0.62 if front else 0.4)
    # 첫 프레임: 땅을 기어 와 발치에서 고개를 드는 깃
    for a, b, d, w, seed in (((4, 73), (26, 60), (46, 71), 3.4, 421), ((67, 74), (52, 62), (28, 73), 3.2, 422), ((8, 75), (44, 76), (58, 54), 3.0, 423), ((64, 70), (22, 74), (15, 50), 3.0, 424)):
        lock(fs[0], bez(a, b, d, 90), ws(90, lambda t: w * min(1.0, 0.25 + t * 3) * (1 - t) ** 0.6), seed, 0.45)
    fs[8].cut(holes(fs[8], 388, 8) < 0.33)
    fs[8].clean(8)
    # 풀려 떨어지는 가닥
    g = np.random.default_rng(389)
    for i, (px, py) in enumerate(scatter(390, 13)):
        x, y, a, ln = 13 + 46 * px, 20 + 38 * py, g.uniform(-50, 50), g.uniform(15, 24)
        for k in (9, 10):
            t = k - 8
            if k == 10 and i % 3 == 0:
                continue
            b, l2, yy = a + t * 22, ln * (1 if k == 9 else 0.62), min(y + 5 * t, 66)
            e0, e1 = polar(x, yy, l2 / 2, b), polar(x, yy, l2 / 2, b + 180)
            for z in range(3 if k == 9 else 2):  # 몇 올이 함께 떨어진다
                for q in np.linspace(0, 1, 50):
                    f = fs[k]
                    hx, hy = e0[0] + (e1[0] - e0[0]) * q, e0[1] + (e1[1] - e0[1]) * q + (4 if i % 2 else -4) * sin(q * pi) * (1 + z * 0.35) + z * (q - 0.3) * 2
                    if 2 <= hx <= 69 and 2 <= hy <= 77:
                        f.px(hx, hy, (INK, PLUME[2], PLUME[0])[z] if 0.3 > q or q > 0.6 else (PLUME[1], PLUME[4], PLUME[2])[z])
    return fs


def melody() -> list[Fx]:
    """몸을 감고 도는 가락. 오선 위에서 음표가 춤춘다"""
    n = 10
    fs = frames(96, 72, n)
    cx, cy = 47.5, 36.0
    marks = [(NOTE_A, BL), (NOTE_B, YL), (NOTE_A, YL), (NOTE_B, BL), (NOTE_A, BL)]
    for k, f in enumerate(fs):
        grow = min(1.0, 0.42 + k * 0.24)
        fade = max(0, k - 6) / 4
        for j in range(3):  # 나란히 가는 세 줄. 끝으로 갈수록 토막 난다
            pts, wid = [], []
            for a in np.linspace(0, 2 * pi, 500):
                r = 34 * grow + 5 * fade
                pts.append((cx + r * cos(a), cy + (j - 1) * 5 + 0.62 * r * sin(a) + 3 * sin(a * 3 + k * 0.9)))
                wid.append((1.5 - 0.5 * abs(j - 1)) * (0 if sin(a * 4 + k * 0.9 + j) < fade * 2.2 - 1 else 1) * (0.5 + 0.5 * (sin(a) + 1) / 2 + 0.4))
            f.put(tube(f, pts, wid), [P["blue"][2], P["blue"][3], P["blue"][4], WHITE], [0, 0.3, 0.55, 0.8])
        for i, (rows, pal) in enumerate(marks):
            a = k * 0.42 + i * 2 * pi / len(marks)
            if k > 7 and i % 3 == k % 3:
                continue
            r = 33 * grow + 5 * fade
            x, y = cx + r * cos(a), cy + 0.62 * r * sin(a) + 3 * sin(a * 3 + k * 0.9) - 2 - 5 * fade
            wide, tall = max(len(q) for q in rows), len(rows)
            stamp(f, int(round(min(max(x - wide / 2, 1), 94 - wide))), int(round(min(max(y - tall / 2 - 3, 1), 70 - tall))), rows, pal)
        if k >= 5:
            for i, (px, py) in enumerate(scatter(431, 9)):
                f.spark(6 + 84 * px, 6 + 58 * py - (k - 5) * 1.5, 2 if (i + k) % 3 == 0 else 1, GOLD[2:] if i % 2 else WATER[3:])
    return fs


def darkclaw() -> list[Fx]:
    n = 9
    fs = frames(72, 72, n)
    # 밝은 테 안에 어둠이 벌어진다
    ramp = [P["purple"][1], P["purple"][3], P["purple"][4], P["purple"][2], P["void"][1], P["void"][0]]
    marks = [((31, 4), (52, 21), (66, 50)), ((13, 5), (42, 28), (57, 65)), ((5, 21), (24, 40), (36, 67))]
    keys = [(0, 0.5, 5.5), (0, 0.92, 7.6), (0, 1, 8.6), (0, 1, 8.2), (0, 1, 7.0), (0.04, 1, 5.4), (0.1, 1, 4), (0.2, 0.98, 2.8)]
    for k, (t0, t1, w) in enumerate(keys):
        f = fs[k]
        for i, mk in enumerate(marks):
            late = 0.12 * abs(i - 1) if k < 2 else 0
            pts = bez(*mk, 140)[int(t0 * 140) : int((t1 - late) * 140)]
            m = w * (1 if i == 1 else 0.86)
            X, Y = f.X + (n2(391, f.X / 4, f.Y / 4) - 0.5) * 2.6, f.Y + (n2(392, f.X / 4, f.Y / 4) - 0.5) * 2.6
            v = tube(f, pts, ws(len(pts), spindle(m, 0.82 if k < 2 else 0.5)), X, Y)
            e = 1 / max(m, 1)  # 테 굵기를 px로 고정
            f.put(v, ramp, [0, 1.0 * e, 1.9 * e, 2.7 * e, 3.4 * e, 4.6 * e] if k < 6 else [0, 0.24, 0.5, 0.7])
        if k == 1:  # 앞머리의 날카로운 빛
            for i, mk in enumerate(marks):
                x, y = bez(*mk, 140)[int((0.9 - 0.12 * abs(i - 1)) * 140)]
                f.spark(x, y, 4, [P["purple"][3], P["purple"][4], P["purple"][4], WHITE, WHITE])
        if k >= 5:
            f.cut(holes(f, 393, 5) < (0.24, 0.42, 0.56)[k - 5])
            f.clean(5)
    # 상처에서 피어오르는 어둠
    g = np.random.default_rng(394)
    for i in range(15):
        mk = marks[i % 3]
        x0, y0 = bez(*mk, 100)[int(g.uniform(15, 92))]
        vx, vy, born = g.uniform(-1.6, 1.6), -g.uniform(1.6, 3.6), 3 + i % 4
        for k in range(born, n):
            t = k - born
            x, y = x0 + vx * t * 1.4, y0 + vy * t
            r = (2.2, 3, 2.8, 2.2, 1.6, 1.1, 0.8)[min(t, 6)]
            if not (6 < x < 66 and y > 11):
                continue
            if r > 1.5:
                seg = bez((x, y), (x + 1.4, y - r), (x, y - r * 2.3), 18)
                fs[k].put(tube(fs[k], seg, ws(18, lambda q: r * (1 - q) ** 0.8)), [P["purple"][2], P["purple"][0], P["void"][0]], [0, 0.34, 0.62])
            else:
                fs[k].spark(x, y, 2 if i % 2 else 1, GLOOM[:3])
    return fs


# ---------- 물 ----------

WTH = (0, 0.16, 0.34, 0.54, 0.74, 0.9)


def splash() -> list[Fx]:
    n = 11
    fs = frames(80, 72, n)
    cx, gy = 40, 61
    # 물줄기 (vx, vy, 굵기, 시작 x, 뒤쪽인지)
    jets = [(-2.2, -14.6, 5, -5, 1), (1.6, -16.6, 5.2, 5, 1), (-3.6, -12.6, 5, -8, 0), (3.9, -11.4, 4.8, 8, 0), (0.2, -18.4, 7, 0, 0), (-4.6, -8.8, 4.2, -10, 0), (4.6, -9.6, 4.4, 10, 0),
            (-1.4, -12.4, 5, -4, 0), (2.4, -13.4, 5, 4, 0)]
    grav = 3.1
    for k, f in enumerate(fs):
        t = (k + 0.9) * 0.98
        r = min(34.5, 13 + 5.4 * k)
        if k < 9:  # 수면
            w = 2.6 if k < 6 else 1.7
            ring(f, cx, gy, r, r * 0.2, w, WATER if k < 7 else WATER[:4], WTH, 180, 360)
            if k > 2:
                ring(f, cx, gy, r * 0.55, r * 0.11, w * 0.7, WATER[1:5], WTH)
        for back in (1, 0):
            v = np.full(f.X.shape, -9.0)
            for vx, vy, w, ox, bk in jets:
                if bk == back:
                    v = np.maximum(v, jet(f, cx + ox, gy, vx * 0.92, vy, grav, t, 4.2 if k < 4 else max(1.2, 5.2 - (k - 4) * 0.9), w * (1 if k < 6 else 0.86)))
            v[f.Y > gy] = -9
            f.put(v, WATER if not back else WATER[:5], WTH)
        if k < 7:  # 밑동의 물거품
            m = (0.8, 1.05, 1.15, 1.1, 1, 0.85, 0.6)[k]
            puff(f, [(cx + dx * (0.7 + k * 0.1), gy - 2 - dy, rr * m) for dx, dy, rr in ((-17, -1, 3.6), (16, -1, 3.8), (-9, 1, 5), (9, 1, 4.8), (0, 0, 5.4), (4, -2, 4), (-4, -2, 3.8))], FOAM, 401, 2)
        if k < 9:
            ring(f, cx, gy, r, r * 0.2, 2.8 if k < 6 else 1.7, WATER if k < 7 else WATER[:4], WTH, 0, 180)
    # 물줄기 바깥으로 튀는 물방울
    g = np.random.default_rng(403)
    for i in range(16):
        vx, vy, x0 = g.uniform(1.0, 4.4) * (1 if i % 2 else -1), -g.uniform(9, 18), g.uniform(6, 16)
        for k in range(2 + i % 3, n):
            t = k + 0.4
            x, y = cx + np.sign(vx) * x0 + vx * t * 0.7, gy - 4 + vy * t + grav * t * t / 2
            if not (4 < x < 75 and 5 < y < gy + 4):
                continue
            r = 2.4 if i % 3 == 0 else 1.7
            dx, dy = vx * 0.3, (vy + grav * t) * 0.34
            ln = float(np.hypot(dx, dy)) or 1
            seg = dense([(x, y), (x - dx / ln * 3.4, y - dy / ln * 3.4)])
            fs[k].put(tube(fs[k], seg, ws(len(seg), lambda q: r * (1 - q) ** 0.7)), WATER[2:], [0, 0.3, 0.55, 0.78])
    f = fs[10]
    ring(f, cx, gy, 33, 6, 1.2, WATER[2:5], [0, 0.3, 0.6])
    f.cut(holes(f, 405, 6) < 0.5)
    f.clean(3)
    for x, y in ((26, 58), (48, 60), (38, 54), (56, 57), (16, 60)):
        f.spark(x, y, 2 if x % 4 == 0 else 1, WATER[2:])
    return fs


def breaker(f: Fx, bx: float, crest: Pt, tip: Pt, toe: float, base: float, k: int) -> None:
    """앞으로 말리는 파도. 물결이 등에서 물마루를 넘어 끝까지 흐르도록 휜 그물에 색을 입힌다"""
    cx, cy = crest

    def cubic(a: Pt, b: Pt, c: Pt, d: Pt, n: int) -> np.ndarray:
        t = np.linspace(0, 1, n)[:, None]
        return (1 - t) ** 3 * np.array(a) + 3 * t * (1 - t) ** 2 * np.array(b) + 3 * t * t * (1 - t) * np.array(c) + t**3 * np.array(d)

    def even(p: np.ndarray, n: int) -> np.ndarray:
        d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        s = np.linspace(0, d[-1], n)
        return np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], 1)

    n = 700
    ov = tip[0] - cx
    outer = np.concatenate([cubic((bx, base), (bx + (cx - bx) * 0.5, base - 4), (cx - (cx - bx) * 0.42, cy), crest, 300),
                            cubic(crest, (cx + ov * 0.55, cy), (tip[0], cy + (tip[1] - cy) * 0.35), tip, 200)[1:]])
    inner = cubic((toe, base), (cx - 10, base - 6), (cx - 4, cy + (tip[1] - cy) * 0.12 + 8), tip, 400)
    o, i = even(outer, n), even(inner, n)
    q = np.linspace(0, 1, 260)[:, None]
    t = np.linspace(0, 1, n)[None, :]
    x = o[None, :, 0] * (1 - q) + i[None, :, 0] * q
    y = o[None, :, 1] * (1 - q) + i[None, :, 1] * q
    streak = n2(411, np.repeat(q, n, 1) * 15, np.repeat(t, 260, 0) * 3.2 - k * 0.5) * 0.75 + n2(412, np.repeat(q, n, 1) * 34, np.repeat(t, 260, 0) * 5 - k * 0.8) * 0.25
    v = 2.5 - 2.6 * np.clip((q - 0.3) / 0.7, 0, 1) ** 0.7 + t**3 * 1.4 + (streak - 0.5) * 3.6
    v = np.where(q < 0.05, 3.6 + t * 1.2, v)
    v = np.where((q < 0.16) & (t > 0.45), 4.2 + (streak - 0.5) * 3, v)
    v = np.where(q > 0.965, 3 + t, v)
    lv = np.clip(np.round(v), 0, 5).astype(int)
    cols = np.array([rgba(c) for c in WATER], np.uint8)
    yi, xi = np.round(y).astype(int) + M, np.round(x).astype(int) + M
    f.a[yi.ravel(), xi.ravel()] = cols[lv.ravel()]


def lather(f: Fx, pts: Sequence[tuple[float, float, float]], seed: int) -> None:
    puff(f, pts, FOAM, seed, 3)


def tidal() -> list[Fx]:
    n = 10
    fs = frames(192, 112, n)
    base = 105
    # (등이 시작하는 x, 물마루, 물머리, 밑동 앞 x). 4번은 물머리가 땅을 덮치는 순간
    waves = [(3, (40, 56), (62, 72), 70), (3, (58, 28), (90, 52), 92), (6, (80, 11), (124, 42), 110), (18, (102, 13), (156, 62), 134), (34, (118, 34), (174, 92), 146)]
    g = np.random.default_rng(415)
    for k, (bx, crest, tip, toe) in enumerate(waves):
        f = fs[k]
        breaker(f, bx, crest, tip, toe, base, k)
        s = (0.6, 0.8, 1.0, 1.05, 1.1)[k]
        ps = []  # 물마루를 따라 부서지는 거품. 끝으로 갈수록 굵다
        for j, t in enumerate(np.linspace(0, 1, 9)):
            a = bez(crest, (tip[0] - (tip[0] - crest[0]) * 0.12, crest[1]), tip, 101)[int(t * 100)]
            r = s * (3.0 + 4.0 * t) * (1 if j % 2 else 0.74)
            ps.append((a[0] + (1 if j % 2 else -1), max(a[1] + (0.5 if j % 2 else 2), r * 1.4 + 4), r))
        lather(f, ps, 416 + k)
        if k < 4:  # 물머리에서 갈고리처럼 떨어지는 물
            for j in range(5):
                x0, y0 = tip[0] - 14 * s + j * 5 * s, tip[1] - 6 * s + abs(j - 3) * -2 * s + 3
                pts = bez((x0, y0), (x0 + 6 * s, y0 + 3 * s), (x0 + 5 * s, y0 + (9 + 3 * (j % 2)) * s), 30)
                f.put(tube(f, pts, ws(30, lambda t: 3.4 * s * (1 - t) ** 0.7)), WATER[2:], [0, 0.22, 0.46, 0.7])
        else:  # 땅을 때려 양옆으로 튀는 물
            v = np.full(f.X.shape, -9.0)
            for vx, vy, w in ((-6.5, -9, 6), (-3.6, -13.5, 7), (0.4, -15, 7), (2.2, -11, 6), (-9, -5.5, 5)):
                v = np.maximum(v, jet(f, 168, base - 3, vx, vy, 3.2, 2.6, 3, w))
            f.put(v, WATER[1:], WTH[:5])
            lather(f, [(168 + dx, base - 6 + dy, r) for dx, dy, r in ((-24, 1, 5), (-13, -2, 7.5), (0, -4, 8.6), (9, 0, 6.5))], 429)
        for j in range(5 + k * 4):
            x, y = tip[0] - 30 * s + g.uniform(0, 48) * s, crest[1] + g.uniform(-9, 34) * s
            if x > crest[0] + 6 and 5 < y and x < 184:
                f.spark(x, y, (2, 1, 2, 3)[j % 4], WATER[3:])
        # 밑에서 밀려 나가는 물거품. 등 뒤쪽 바닥에도 얇게 깔려 밑선을 지운다
        reach = min(toe + 26 * s, 178)
        lather(f, [(reach - j * 9 * s, base - (2 + 2 * (j % 2)) * s, (4.0 + 1.6 * (j % 3)) * s) for j in range(6)], 422 + k)
        skirt = np.arange(bx + 9, toe - 14 * s, 4.6)
        lather(f, [(x, base + 1.4 - r * 0.5, r) for x, r in zip(skirt, 1.9 + 1.7 * np.abs(np.sin(np.arange(len(skirt)) * 2.3 + k)))], 460 + k)

    def flood(f: Fx, k: int, x0: float, x1: float, h: float, amp: float) -> None:
        """밀려와 깔리는 물. 윗면이 출렁인다"""
        u = np.clip((f.X - x0) / (x1 - x0), 0, 1)
        top = base - h * np.sin(pi * np.clip(u, 0, 1)) ** 0.6 * (0.72 + 0.28 * np.sin(u * 9 - k * 1.7)) + amp * (n2(431, f.X / 9 - k, f.X * 0) - 0.5)
        on = (f.X > x0) & (f.X < x1) & (f.Y > top) & (f.Y <= base + 1.5 * np.sin(pi * u))
        d = f.Y - top
        s = n2(432, f.X / 20 - k * 0.7, f.Y / 2.8 + 0.12 * f.X / 9)
        shade(f, on, s * 1.1 - d / max(h, 6) * 0.35, WATER[:5], [0.06, 0.3, 0.56, 0.78])
        f.fill(on & (d < 2.6), WATER[4])
        f.fill(on & (d < 1.4), WHITE)

    # 부서지며 솟는 물기둥. 화면을 채울 만큼 높고 넓다
    spray = [(-13, -13, 7), (-9.4, -19, 9), (-5.4, -25, 10.5), (-1.4, -29, 12), (2.6, -26, 10.5), (5.6, -19.5, 9), (-7.4, -12.5, 8), (3.6, -13, 8), (-3.4, -18, 9)]
    for k, (x0, x1, h, amp) in {5: (24, 186, 30, 8), 6: (12, 187, 26, 8), 7: (6, 188, 17, 6), 8: (5, 188, 8, 4)}.items():
        f = fs[k]
        if k < 8:
            v = np.full(f.X.shape, -9.0)
            for i, (vx, vy, w) in enumerate(spray):
                t = (k - 5) * 1.25 + 3.4
                v = np.maximum(v, jet(f, 146 + i * 1.5 - 6, base - 10, vx * 0.9, vy * 1.06, 5.4, t, (4.2, 2.8, 1.6)[k - 5], w * (1, 0.84, 0.6)[k - 5]))
                v = np.maximum(v, jet(f, 82 - i * 2, base - 12, -vx * 0.8, vy * 0.72, 4.0, t, (4, 2.6, 1.4)[k - 5], w * (0.72, 0.6, 0.44)[k - 5]))
            v[(f.Y < 4) | (f.X > 186)] = -9
            f.put(v, WATER[1:], WTH[:5])
        flood(f, k, x0, x1, h, amp)
        m = (1.0, 0.8, 0.55, 0.3)[k - 5]
        ps = [(x0 + 12 + (x1 - x0 - 24) * j / 13, base - h * (0.8 + 0.2 * sin(j * 2.1 + k)), (4.6 + 4.4 * abs(sin(j * 1.7))) * m) for j in range(14)]
        lather(f, [p for j, p in enumerate(ps) if k < 7 or j % 2 == k % 2], 435 + k)
        if k == 5:
            lather(f, [(144 + dx, base - 22 + dy, r) for dx, dy, r in ((-30, 8, 7), (24, 8, 8), (-16, 0, 9), (12, -2, 9.5), (-2, -3, 11), (34, 14, 5), (4, 8, 8))], 441)
    f = fs[8]
    f.cut((holes(f, 443, 9) < 0.4) & (f.Y > base - 14))
    f.clean(8)
    for i in range(40):
        vx, vy, x0 = g.uniform(-10, 9), -g.uniform(13, 27), g.choice([86, 142])
        for k in range(6, n):
            t = (k - 5) * 1.35 + 1.9
            x, y = x0 + vx * t * 0.9, base - 14 + vy * t + 2.5 * t * t
            if 5 < x < 186 and 5 < y < base - 2:
                r = 2.7 if i % 3 == 0 else 1.9
                seg = dense([(x, y), (x - vx * 0.2, y - (vy + 5 * t) * 0.28)])
                fs[k].put(tube(fs[k], seg, ws(len(seg), lambda q: r * (1 - q) ** 0.7)), WATER[2:], [0, 0.3, 0.55, 0.78])
    f = fs[9]
    for x, w in ((26, 9), (52, 14), (88, 18), (124, 12), (150, 17), (174, 7)):  # 남은 웅덩이
        y = base - 1 - (x % 3) * 2
        e = np.hypot((f.X - x) / w, (f.Y - y) / 2.3)
        f.fill(e < 1, WATER[2])
        f.fill((e < 0.8) & (f.Y < y + 0.5), WATER[3])
        f.fill((np.abs(f.Y - y + 1) < 0.6) & (np.abs(f.X - x + w * 0.2) < w * 0.4), WATER[4])
    return fs


# ---------- 묶고 조이기 ----------

def chain() -> list[Fx]:
    n = 11
    fs = frames(96, 64, n)
    cx = 48

    def lasso(f: Fx, x: float, y: float, r: float, sq: float, tilt: float) -> None:
        pts = []
        for a in np.linspace(0, 2 * pi, 90):
            px, py = r * cos(a), r * sq * sin(a)
            pts.append((x + px * cos(tilt) - py * sin(tilt), y + px * sin(tilt) + py * cos(tilt)))
        rope(f, pts, 2.4)

    def lead(f: Fx, end: Pt, sag: float, phase: float, w: float = 2.5) -> None:
        pts = [(4 + (end[0] - 4) * t, 38 + (end[1] - 38) * t + sag * sin(pi * 2 * t + phase) * (1 - t * 0.5)) for t in np.linspace(0, 1, 80)]
        rope(f, pts, w)

    lead(fs[0], (18, 28), 5, 0.4)
    lasso(fs[0], 29, 24, 11.5, 0.62, -0.35)
    lead(fs[1], (38, 24), 7, 1.4)
    lasso(fs[1], 52, 19, 15, 0.58, -0.2)
    lead(fs[2], (30, 28), 5, 2.6)
    lasso(fs[2], 49, 25, 20, 0.36, 0.05)

    def wrap(f: Fx, rx: float, hi: float, w: float, y0: float = 50, y1: float = 18, front_only: bool = False) -> None:
        for front, pts, _ in helix(cx, y0, y1, rx, 4.4, 4, pi, 0, hi):
            if front or not front_only:
                rope(f, pts, w if front else w * 0.86)

    def knot(f: Fx, x: float, y: float) -> None:
        """고 하나를 낸 매듭과 늘어진 두 끝. 감긴 줄에 묻히지 않게 한 단계 밝다"""
        hi = [P["red"][1], P["red"][2], P["red"][3], P["fox"][3]]
        rope(f, bez((x, y), (x - 5, y + 6), (x - 9, y + 14), 40), ws(40, lambda t: 2.0 - t * 0.3), hi)
        rope(f, bez((x, y), (x + 5, y + 3), (x + 5, y + 10), 30), ws(30, lambda t: 2.0 - t * 0.3), hi)
        rope(f, [(x + 6.5 + 6 * cos(a), y - 5 + 3.8 * sin(a) - 2.6 * cos(a)) for a in np.linspace(0, 2 * pi, 90)], 1.6, hi)
        rope(f, dense([(x - 2, y - 2.4), (x + 1.6, y + 2)]), 3.0, hi)

    lead(fs[3], (27, 48), 4, 3.4)
    wrap(fs[3], 21, 0.52, 2.5)
    lead(fs[4], (29, 49), 2, 4)
    wrap(fs[4], 19, 1, 2.6)
    # 바짝 조인다
    for k, rx in ((5, 13.5), (6, 14.5), (7, 13.5)):
        f = fs[k]
        if k != 6:
            f.put(flames(f, cx, 34, [(a, r, 3.4) for a, r in ((-152, 34), (-28, 34), (180, 38), (0, 38), (152, 32), (28, 32))], 0, 1, None, None, 0.62), FIRE[2:], [0, 0.22, 0.44, 0.64, 0.82])
        lead(f, (35, 48), 0.6 if k != 6 else 1.8, 1)
        wrap(f, rx, 1, 2.8, 49, 19)
        knot(f, cx - 1, 35)
    f = fs[8]
    wrap(f, 19, 1, 2.3, 53, 24)
    f.cut(holes(f, 451, 8) < 0.3)
    f.clean(14)
    # 끊어져 흩어지는 토막
    bits = [(24, 26, 20, 11), (70, 24, -30, 12), (38, 40, 70, 10), (60, 42, 10, 12), (48, 20, -10, 9), (30, 50, -20, 10), (68, 52, 35, 9)]
    for i, (x, y, a, ln) in enumerate(bits):
        for k in (9, 10):
            t = k - 8
            if k == 10 and i % 2:
                continue
            l2 = ln * (1 if k == 9 else 0.6)
            yy = min(y + 4 * t, 56)
            pts = bez(polar(x, yy, l2 / 2, a + 20 * t), polar(x, yy, 3, a + 90), polar(x, yy, l2 / 2, a + 180 + 20 * t), 24)
            rope(fs[k], pts, 2.1 if k == 9 else 1.6)
    for k, ps in {5: ((16, 16), (80, 16), (82, 52)), 7: ((14, 20), (82, 20), (48, 6)), 8: ((18, 14), (78, 18), (48, 10)), 9: ((14, 18), (82, 34), (50, 34)), 10: ((36, 24), (62, 28), (78, 46))}.items():
        for j, (x, y) in enumerate(ps):
            fs[k].spark(x, y, 3 if k in (5, 7) else 1 + j % 2, FIRE[2:6])
    return fs


def coil() -> list[Fx]:
    n = 11
    fs = frames(88, 80, n)
    c, y0, y1, tn, a0 = 44, 67, 25, 2.5, pi * 1.0
    # (시작, 끝, 폭, 굵기)
    keys = [(0, 0.3, 28, 5.6), (0, 0.62, 28, 6), (0, 0.94, 27, 6.2), (0, 1, 24, 6.4), (0, 1, 17.5, 7), (0, 1, 20, 6.7), (0, 1, 16.5, 7.1), (0, 1, 23, 6.4), (0.34, 1, 27, 6), (0.68, 1, 28, 5)]
    for k, (lo, hi, rx, w) in enumerate(keys):
        f = fs[k]
        if k in (4, 6):  # 죄는 힘
            f.put(flames(f, c, 44, [(a, r, 2.7) for a, r in ((-152, 42), (-28, 42), (180, 41), (0, 41), (30, 42))], 0, 0, None, None, 0.66), FOX, [0, 0.24, 0.44, 0.62, 0.8])
        slide = k * 5.0
        thick = lambda t: w * (min(1.0, 0.36 + (hi - t) * 2.0)) * min(1.0, 0.2 + (t - lo) * 6 if lo else 1.0)  # noqa: E731
        parts = [(front, pts, [thick(t) for t in ts]) for front, pts, ts in helix(c, y0, y1, rx, 5.6, tn, a0, lo, hi)]
        if lo == 0:  # 왼쪽 땅에서 뻗어 온 몸통. 첫 바퀴와 한 줄로 이어 마디가 지지 않게 한다
            i = next(i for i, q in enumerate(parts) if q[0])
            foot = bez((16, 78 - w), (c - rx - 1, 77 - w), parts[i][1][0], 60)[:-1]
            parts[i] = (True, foot + parts[i][1], [w] * len(foot) + parts[i][2])
        a = a0 + 2 * pi * tn * hi
        x, y = c + rx * cos(a), y0 + (y1 - y0) * hi + 5.6 * sin(a)
        # 감고 남은 꼬리는 바깥으로 들려 끝에 지느러미가 펼쳐진다
        d = 1 if cos(a) > 0 else -1
        ex, ey = min(max(x + d * 7, 12), 76), max(y - 9 + 1.5 * sin(k * 1.7), 15)
        tail = bez((x, y), (x + d * 11, y - 1), (ex, ey), 50)
        parts.insert(0, (False, tail, ws(50, lambda t: w * 0.36 * (1 - t * 0.45))))
        g = Fx(f.w, f.h)
        for deg, ln in ((-158, 9), (-22, 9), (-132, 12), (-48, 12), (-106, 13), (-76, 13)):
            g = Fx(f.w, f.h)
            seg = dense([(ex, ey + 2), polar(ex, ey + 2, ln, deg)])
            g.put(tube(g, seg, ws(len(seg), spindle(2.1, 0.5))), [P["teal"][1], P["teal"][2], P["teal"][3]], [0, 0.3, 0.66])
            lay(f, g)
        for front, pts, wid in sorted(parts, key=lambda q: q[0]):
            body(f, pts, wid, slide, front and len(pts) > 50)
        if k < 9:  # 몸통이 솟아 나온 물웅덩이
            px, wide = 18, (14 if lo == 0 else 9)
            dive = np.hypot((f.X - 14) / 14, (f.Y - 73) / 13)
            if lo == 0:
                f.cut((dive < 1) & (f.Y > 73) & (f.X < 26))  # 물에 잠긴 부분
            e = np.hypot((f.X - px) / wide, (f.Y - 73.5) / 3.8)
            low = (e < 1) & ((f.Y > 72) | (np.abs(f.X - px) > wide * 0.62) | (lo > 0))
            f.fill(low, WATER[1])
            f.fill(low & (e < 0.84), WATER[2])
            f.fill(low & (np.abs(f.Y - 75.4) < 0.6) & (np.abs(f.X - px - 2) < wide * 0.45), WATER[3])
            if lo == 0:
                f.fill((np.abs(f.X - px + 2) < 10) & (np.abs(f.Y - 72.4 - 0.9 * np.sin(f.X * 1.1 + k * 2)) < 0.8), FOAM[2])
    for x, y in ((14, 24), (72, 28), (24, 58), (66, 60), (44, 40), (34, 28), (56, 48), (10, 44), (78, 42)):
        seg = dense([(x, y + 3), (x, y - 2)])
        for k in (9, 10):
            fs[k].put(tube(fs[k], [(px, py + (k - 9) * 6) for px, py in seg], ws(len(seg), lambda q: (2.3 if k == 9 else 1.7) * (1 - q) ** 0.8)), WATER[2:], [0, 0.3, 0.55, 0.78])
    return fs


# ---------- 물건이 나오는 효과 ----------

def coins() -> list[Fx]:
    n = 12
    fs = frames(96, 80, n)
    g = np.random.default_rng(461)
    items = []
    for i, (px, py) in enumerate(scatter(462, 32)):
        side = px * 2 - 1
        gx = 48 + 37 * side
        gy = 70.6 - 20 * py * (1 - abs(side) ** 1.5)
        items.append((gx, gy, i * 0.19 - 1.4 + g.uniform(-0.2, 0.2), 5.4 + (i % 3) * 0.7, g.uniform(0, pi), g.uniform(0.9, 1.6) * (1 if i % 2 else -1), g.uniform(-2.5, 2.5)))
    for gx, gy, at, r, ph, spin, drift in sorted(items, key=lambda q: q[1]):
        fall = 2.0
        for k in range(n):
            t = k - at
            f = fs[k]
            if t < 0:
                continue
            if t < fall:  # 떨어진다
                q = (t / fall) ** 1.6
                x, y = gx - drift * (1 - q) * 2, 9 + (gy - 9) * q
                if q > 0.12 and y > 22:
                    seg = dense([(x, y - r), (x, max(3, y - r - 12))])
                    f.put(tube(f, seg, ws(len(seg), lambda z: 1.7 * (1 - z))), GOLD[1:4], [0, 0.35, 0.7])
                coin(f, x, y, r, cos(ph + t * spin * 1.6), 20 * sin(ph + t))
            elif t < fall + 2.4:  # 한 번 튄다
                q = (t - fall) / 2.4
                coin(f, gx + drift * q, gy - 13 * 4 * q * (1 - q), r, cos(ph + t * spin * 2), 35 * sin(t * 2 + ph))
                if q < 0.4:
                    for a in (-160, -110, -65, -20):
                        f.spark(*polar(gx, gy + 1, 5 + 5 * q, a), 2, GOLD[2:])
            else:  # 납작하게 눕는다
                left = k - 8 - (gx % 7) / 3
                x = gx + drift
                if left < 1:
                    low = squash(f, gy + 2, 0.5)
                    flat = Fx(f.w, f.h)
                    flat.X, flat.Y = low.X, low.Y
                    u, v = flat.X - x, flat.Y - gy - 2
                    e = np.hypot(u, v) / r
                    flat.fill(np.hypot(u, v - 2.4) < r, P["brass"][0])
                    flat.fill(e < 1, P["brass"][1])
                    flat.fill((e < 1) & (u * 0.6 + v * 0.8 < r * 0.5), P["brass"][2])
                    flat.fill((e < 1) & (e > 0.55) & (u + v < -r * 0.3), P["brass"][3])
                    flat.fill((np.abs(u) < 1.6) & (np.abs(v) < 1.9), INK)
                    lay(f, flat)
                    if (k + int(gx)) % 5 == 0:
                        f.spark(x - 2, gy - 1, 4, GOLD)
                elif left < 2:
                    f.spark(x, gy, 4, GOLD)
                elif left < 3:
                    f.spark(x, gy - 5, 2, GOLD)
    return fs


def brush(f: Fx, x: float, y: float, deg: float, ln: float = 34) -> None:
    """붓. (x, y)는 붓끝"""
    end = polar(x, y, ln, deg)
    hair = dense([(x, y), polar(x, y, 10, deg)])
    stick = dense([polar(x, y, 9, deg), end])
    g = Fx(f.w, f.h)
    on, _, _, lit = strip(g, stick, [1.9] * len(stick))
    shade(g, on, lit, [P["lacquer"][1], P["lacquer"][3], P["lacquer"][4]], [0.05, 0.6])
    on, _, _, lit = strip(g, hair, ws(len(hair), lambda t: 0.6 + 2.9 * sin(min(1.0, t * 1.25) * pi * 0.62)))
    shade(g, on, lit, [P["hair"][0], P["hair"][1], P["hair"][3]], [0.2, 0.72])
    cap = strip(g, dense([polar(x, y, 9, deg), polar(x, y, 11.5, deg)]), [2.4] * 6)[0]
    g.fill(cap, P["brass"][2])
    lay(f, g)


def ledger() -> list[Fx]:
    n = 12
    fs = frames(72, 72, n)
    cx, cy = 36, 40

    def book(f: Fx, spread: float, lift: float, ink: float) -> None:
        """펼친 명부. spread는 책장이 펴진 정도"""
        W, H = 29 * spread, 20
        g = Fx(f.w, f.h)
        for s in (-1, 1):
            u = (f.X - cx) * s / max(W, 1)
            uc = np.clip(u, 0, 1)
            wave = -4.6 * np.sin(pi * np.clip(uc * 1.05, 0, 1)) ** 0.8 + 2.0 * uc - lift * uc
            v = f.Y - cy - wave
            cover = (u >= 0) & (u <= 1.04) & (v > -H + 1) & (v < H + 2.6)
            g.fill(cover, P["night"][1])
            g.fill(cover & (v > H + 1.2), P["night"][2])
            leaf = (u >= 0) & (u <= 0.985) & (v > -H) & (v < H)
            tone = uc * 0.9 + (0.16 if s < 0 else -0.06) - (uc > 0.86) * 0.22
            shade(g, leaf, tone, P["paper"], [0.1, 0.22, 0.42])
            g.fill(leaf & (v > H - 1.2), P["paper"][0])
            # 이름이 적힌 세로줄. 읽을 수 있는 글자는 쓰지 않는다
            if spread > 0.55:
                col = u * 29
                for j in range(4):
                    c0 = 5.2 + j * 6
                    if s > 0 and j == 1:
                        continue
                    row = np.floor((v + H - 4) / 5.4)
                    inrow = (v + H - 4) % 5.4
                    mark = (np.abs(col - c0) < 1.7) & (row >= 0) & (row < 5 + (j * 3 + (s > 0)) % 3) & (inrow < 3.8)
                    bitmap = n2(471 + j + (10 if s > 0 else 0), np.round(col - c0) * 1.7 + 3, np.round(inrow) * 1.3 + row * 7) > 0.4
                    g.fill(leaf & mark & bitmap, P["hair"][1])
                    g.fill(leaf & (np.abs(col - c0 - 3) < 0.5) & (np.abs(v) < H - 2.4), P["paper"][1])
        g.fill((np.abs(f.X - cx) < 0.8) & (np.abs(f.Y - cy - 0.5) < H), P["dirt"][1])
        lay(f, g)
        if spread > 0.95:  # 오늘 불린 이름
            x0 = cx + 11.2
            for j in range(4):
                yy = cy - 15 + j * 7.4
                bits = n2(480, np.round(f.X - x0) * 1.9 + 5, np.round(f.Y - yy) * 1.5 + j * 9) > 0.36
                f.fill((np.abs(f.X - x0) < 2.7) & (np.abs(f.Y - yy - 2) < 2.7) & bits, INK)
        if ink > 0:
            stroke(f, ink)

    def stroke(f: Fx, ink: float) -> None:
        """한 획. 눌렀다 끌고 뺀 자국"""
        pts = bez((cx + 12.5, cy - 20), (cx + 9.6, cy - 4), (cx + 11.6, cy + 15), 90)[: max(3, int(90 * ink))]
        X = f.X + (n2(485, f.X / 2, f.Y / 4) - 0.5) * 1.6
        v = tube(f, pts, [2.9 + 1.4 * max(0.0, 1 - i / 14) - 1.4 * i / 90 for i in range(len(pts))], X)
        f.put(v, [P["red"][0], P["red"][1], P["red"][2]], [0, 0.22, 0.5])

    # 덮인 책이 펼쳐진다
    f = fs[0]
    g = Fx(f.w, f.h)
    on = (np.abs(f.X - cx) < 14) & (np.abs(f.Y - cy) < 20)
    shade(g, on, -(f.X - cx) / 28 - (f.Y - cy) / 60, [P["night"][1], P["night"][2], P["night"][3]], [-0.3, 0.36])
    g.fill(on & (f.X > cx + 10.5), P["paper"][1])
    g.fill(on & (f.X > cx + 10.5) & (f.X % 2 < 1), P["paper"][3])
    g.fill((np.abs(f.X - cx + 5) < 3) & (np.abs(f.Y - cy + 5) < 10), P["paper"][3])
    for j in range(3):
        g.fill((np.abs(f.X - cx + 5) < 1.6) & (np.abs(f.Y - cy + 11 - j * 6) < 1.9) & ((f.X + f.Y * 2) % 3 > 0), INK)
    for y in (-15, -5, 5, 15):
        g.fill((f.X < cx - 10) & on & (np.abs(f.Y - cy - y) < 0.6), P["red"][2])
    lay(f, g)
    book(fs[1], 0.45, 13, 0)
    book(fs[2], 0.8, 5, 0)
    book(fs[3], 1, 0, 0)
    brush(fs[3], cx + 13, cy - 24 + 4, -58, 15)
    path = bez((cx + 12.5, cy - 20), (cx + 9.6, cy - 4), (cx + 11.6, cy + 15), 90)
    for k, q, a, ln in ((4, 0.2, -62, 22), (5, 0.62, -56, 30), (6, 1.0, -50, 32)):
        book(fs[k], 1, 0, q)
        x, y = path[int(89 * q)]
        brush(fs[k], x, y, a, ln)
    # 획이 달아오른다
    for k in (7, 8):
        book(fs[k], 1, 0, 1)
        f = fs[k]
        pts = path if k == 7 else path[4:86]
        f.put(tube(f, pts, ws(len(pts), spindle(6.4 if k == 7 else 4.4, 0.4))), [P["red"][1], P["red"][2], P["fire"][2], P["fire"][4], WHITE] if k == 7 else [P["red"][0], P["red"][1], P["red"][2], P["fire"][2]], [0, 0.24, 0.48, 0.68, 0.86])
        if k == 7:
            f.put(flames(f, cx + 11, cy - 2, [(0, 21, 3), (180, 24, 3), (-90, 32, 4), (90, 26, 4)], 0, 7), [P["red"][2], P["fire"][2], P["fire"][4], WHITE], [0, 0.26, 0.5, 0.7])
    book(fs[9], 1, 0, 1)
    fs[9].cut(holes(fs[9], 488, 8) < 0.42)
    fs[9].clean(12)
    g2 = np.random.default_rng(489)
    for i in range(13):
        x, y, a = g2.uniform(10, 62), g2.uniform(24, 58), g2.uniform(0, 180)
        for k in (8, 9, 10, 11):
            t = k - 8
            if (k == 8 and i > 3) or (k == 9 and i > 8) or (k == 11 and i % 2):
                continue
            q = (1, 1, 0.9, 0.6)[t]
            scrap(fs[k], x + 3 * sin(i + t), max(9, y - 7 * t), 9 * q, 7 * q, a + 40 * t, 0.6 + 0.4 * abs(cos(i + t)), 490 + i, INK if i % 3 else P["red"][2], k < 11)
    return fs


# ---------- 빛과 불 ----------

def orbglow() -> list[Fx]:
    n = 12
    fs = frames(64, 64, n)
    c = 31.5
    deep = [P["water"][1], P["water"][2], P["water"][3], P["fire"][3], P["fire"][4], WHITE]
    # 안으로 감겨 드는 빛줄기
    for k in range(8):
        f = fs[k]
        v = np.full(f.X.shape, -9.0)
        for i in range(10):
            head = 1 - ((k * 0.17 + i * 0.37) % 1.0)
            if head > 0.35 + k * 0.4 and k < 2:
                continue
            tail = min(1.0, head + 0.42)
            pts = []
            for t in np.linspace(head, tail, 44):
                r = 7 + 23 * t
                pts.append(polar(c, c, r, i * 36 + 115 * (1 - t) ** 1.2 + k * 5))
            v = np.maximum(v, tube(f, pts, ws(44, lambda q: (3.4 if i % 2 else 2.5) * (1 - q) ** 0.8)))
        f.put(v, deep, [0, 0.2, 0.4, 0.56, 0.72, 0.88])
    # 차오르는 구슬
    radius = (5, 6.4, 8, 9.4, 10.6, 12, 13.2, 14.4)
    for k, r in enumerate(radius):
        f = fs[k]
        if k >= 5:  # 불꽃 갈기
            X = f.X + (noise(f, 501 + k, 5) - 0.5) * 4
            f.put(flames(f, c, c, [(d + k * 13, r + 9 + 3 * (j % 2), 5.4) for j, d in enumerate(range(0, 360, 36))], 26, r + 1, X), [P["brass"][0], *P["fire"][1:], WHITE], [0, 0.1, 0.22, 0.36, 0.5, 0.7])
        e = np.hypot(f.X - c, f.Y - c) / r
        on = e < 1
        lit = 1 - np.hypot(f.X - c + r * 0.28, f.Y - c + r * 0.34) / (r * 1.3)
        level = (k + 1) / 8
        shade(f, on, lit + level * 0.62 - 0.36, [P["water"][1], P["water"][2], P["water"][3], P["brass"][3], P["fire"][4], WHITE], [0.02, 0.2, 0.4, 0.58, 0.86])
        f.fill(on & (e > 1 - 1.3 / r) & (f.X + f.Y > 2 * c), P["water"][1] if k < 5 else P["brass"][1])
        f.spark(c - r * 0.4, c - r * 0.45, 2 if k < 3 else 3, [P["water"][4], WHITE, WHITE])
    f = fs[8]
    f.put(flames(f, c, c, [(d, 30.5 if d % 90 == 0 else 20, 7) for d in range(0, 360, 45)], 0, 19), GOLD, [0, 0.1, 0.22, 0.34, 0.46, 0.6])
    for d in range(22, 382, 45):
        f.spark(*polar(c, c, 25, d), 3, GOLD)
    f = fs[9]
    ring(f, c, c, 23, 23, 4.2, GOLD, [0, 0.18, 0.36, 0.54, 0.72, 0.88])
    f.put(flames(f, c, c, [(d, 19 if d % 90 == 0 else 11, 4) for d in range(0, 360, 45)], 0, 8), GOLD[2:], [0, 0.2, 0.42, 0.62])
    f = fs[10]
    ring(f, c, c, 28, 28, 2.4, GOLD[:5], [0, 0.24, 0.46, 0.66, 0.84])
    f.cut(holes(f, 505, 6) < 0.42)
    f.clean(5)
    for k, rr, s in ((9, 13, 3), (10, 17, 3), (11, 24, 2)):
        for i in range(8):
            fs[k].spark(*polar(c, c, rr + (i % 3) * 3, i * 45 + k * 21), s if i % 2 else max(1, s - 1), GOLD if i % 3 else deep[2:])
    return fs


def devour() -> list[Fx]:
    n = 11
    fs = frames(88, 72, n)
    cx, cy = 44, 36
    steel = [P["void"][0], P["night"][1], P["steel"][0], P["steel"][1], P["steel"][2], P["steel"][3]]
    hole = (6, 9, 11.5, 13, 14, 14.5, 14, 12, 7.5)

    def maw(f: Fx, r: float, k: int) -> None:
        """쇠를 빨아들이는 아가리. 안쪽이 벌겋다"""
        u, v = (f.X - cx) / 1.12, f.Y - cy
        e = np.hypot(u, v) / r
        ang = np.arctan2(v, u)
        f.fill(e < 1.16, P["void"][0])
        f.fill(e < 1, P["fire"][0])
        f.fill((e < 1) & (np.sin(ang * 2 - e * 7 + k * 1.3) > 0.1), P["fire"][1])
        f.fill((e < 0.95) & (np.sin(ang * 2 - e * 7 + k * 1.3) > 0.82), P["fire"][2])
        f.fill(e < 0.62, P["lacquer"][0])
        f.fill(e < 0.48, INK)

    for k in range(9):  # 소용돌이. 끝으로 갈수록 가운데로 졸아든다
        f = fs[k]
        ro = (40, 41, 41, 40, 38, 35, 30, 25, 20)[k]
        v = np.full(f.X.shape, -9.0)
        ri = hole[k] * 0.9
        for i in range(5):
            a0 = i * 72 + k * 44
            pts = [polar(cx, cy, ro + (ri - ro) * t**0.8, a0 + 150 * t, 0.82) for t in np.linspace(0, 1, 110)]
            v = np.maximum(v, tube(f, pts, ws(110, spindle((4.6 if i % 2 else 3.4) * (1 if k < 7 else 0.8), 0.6))))
        f.put(v, steel, [0, 0.16, 0.32, 0.5, 0.68, 0.86])
        maw(f, hole[k], k)
    # 끌려드는 쇠붙이: (종류, 처음 각도, 처음 거리, 크기, 늦게 나오는 정도)
    things = [(0, -160, 1.0, 21, 0.0), (1, -35, 0.98, 10, 0.0), (2, 95, 0.96, 15, 0.1), (3, 20, 1.0, 10, 0.25), (1, 200, 0.98, 9, 0.35), (0, 60, 1.0, 19, 0.45), (2, -90, 0.96, 14, 0.4), (3, 150, 1.0, 9, 0.6), (1, -120, 1.0, 9, 0.7), (2, -10, 1.0, 13, 0.75)]
    for kind, a0, far, s, late in things:
        for k in range(8):
            t = k / 6.2 - late * 0.55
            if not 0 <= t < 0.98:
                continue
            q = t**1.5
            a = a0 + 210 * q
            r = 34 * far * (1 - q) + 4
            x, y = cx + r * cos(radians(a)) * 1.02, cy + r * sin(radians(a)) * 0.78
            z = s * (1 - 0.62 * q)
            f = fs[k]
            x, y = min(max(x, z * 0.5 + 3), 85 - z * 0.5), min(max(y, z * 0.5 + 2), 69 - z * 0.5)
            aim = a + 180 - 40 + k * 14
            if kind == 0:
                sword(f, x, y, z, aim)
            elif kind == 1:
                plate(f, x, y, z, aim)
            elif kind == 2:
                needle(f, *polar(x, y, z / 2, aim), z, aim, 1.1)
            else:
                coin(f, x, y, z * 0.5, 0.9 - 0.3 * (k % 2), aim)
    # 꿀꺽. 빛줄기가 안쪽으로 뾰족하게 몰리고, 다문 자리만 벌겋게 남는다
    for k, r0, r1, w in ((8, 37, 13, 1.9), (9, 22, 9, 1.6)):
        v = np.full(fs[k].X.shape, -9.0)
        for i in range(9 if k == 8 else 6):
            a = i * (40 if k == 8 else 60) + k * 12
            far = r0 * (1 if i % 2 else 0.8)
            seg = bez(polar(cx, cy, far, a, 0.84), polar(cx, cy, far * 0.7, a + 34, 0.84), polar(cx, cy, r1, a + 62, 0.84), 60)
            v = np.maximum(v, tube(fs[k], seg, ws(60, spindle(w, 0.8))))
        fs[k].put(v, FIRE[1:6] if k == 8 else EMBER, [0, 0.2, 0.4, 0.6, 0.8])
    f = fs[9]
    e = np.hypot((f.X - cx) / 1.12, f.Y - cy)
    for c, r in ((P["void"][0], 6.6), (P["fire"][1], 5.4), (P["fire"][3], 3.8), (WHITE, 2.2)):
        f.fill(e < r, c)
    f = fs[10]
    f.spark(cx, cy, 4, FIRE[2:6])
    for i in range(9):  # 다물며 새어 나온 불티와 쇳가루
        f.spark(*polar(cx, cy, 9 + i % 3 * 4, i * 40 + 24, 0.8), 2 if i % 2 else 1, FIRE[2:6] if i % 3 else IRON)
    return fs


def inferno() -> list[Fx]:
    n = 11
    fs = frames(176, 112, n)
    cy = 56.0
    # (앞머리 x, 꼬리 x, 굵기)
    keys = [(60, 0, 0.7), (102, 0, 0.84), (138, 0, 0.92), (158, 0, 0.94), (163, 0, 0.96), (163, 0, 0.93), (163, 24, 0.93), (163, 66, 0.9), (163, 112, 0.8)]
    spread = lambda x, m: m * (4 + 38 * (np.clip(x, 0, 172) / 172) ** 0.8)  # noqa: E731
    g = np.random.default_rng(525)
    for k, (head, tail, m) in enumerate(keys):
        f = fs[k]
        x = np.clip(f.X - 3, 0, 200)
        sc = k * 25
        # 불의 결이 앞으로 흐르며 위아래로 굽이친다
        warp = (n2(520, (f.X - sc) / 19, f.Y / 15) - 0.5) * 12 * np.clip(x / 70, 0, 1)
        yy = f.Y + warp
        # 길게 뻗은 결 두 겹. 둥근 얼룩이 지지 않게 가로로 늘인다
        nz = n2(521, (f.X - sc) / 30, (yy - cy) / (3.4 + x * 0.016) + 9) * 0.55 + n2(522, (f.X - sc * 1.4) / 15, (yy - cy) / (2.2 + x * 0.008) + 5) * 0.45
        mid = cy - 6 * np.sin(x / 176 * pi) + 3.6 * np.sin(x / 26 - k * 1.5) * (x / 176)
        half = spread(x, m)
        v = 1.0 - np.abs(yy - mid) / half
        # 앞머리에서 구르는 불덩이들이 끝선을 만든다
        r0 = float(spread(head, m))
        edge = head - r0 * 0.95
        v = v - np.clip((f.X - edge) / (r0 * 0.55), 0, 9) * 1.1
        for i, (ox, oy, rr) in enumerate(((-0.66, 0.0, 0.7), (-0.5, -0.56, 0.5), (-0.56, 0.5, 0.52), (-0.95, -0.72, 0.42), (-1.0, 0.62, 0.42), (-0.36, -0.2, 0.36), (-0.38, 0.28, 0.38), (-1.1, 0.0, 0.7))):
            wob = 1 + 0.08 * sin(k * 2.0 + i * 2.3)
            bx, by, br = head + ox * r0, cy - 6 * sin(head / 176 * pi) + oy * r0 * wob, rr * r0 * wob
            v = np.maximum(v, np.minimum((1.0 - np.hypot(f.X - bx, f.Y + warp * 0.35 - by) / br) * 0.92, 0.6))  # 덩이는 겉모양만 만들고 속은 결이 채운다
        v = np.where(v > -1.2, v + (nz - 0.5) * 1.35, v)
        if tail:
            v = np.minimum(v, (f.X - tail) / 26 + (nz - 0.5) * 3.2 - 0.2)
        # 결을 따라 갈라져 나오는 불꽃 혀
        for i in range(15):
            bx = (i * 47 + sc * 0.8) % 158 + 6
            if not tail + 12 < bx < head - 4:
                continue
            up = -1 if i % 5 not in (1, 3) else 1
            y0 = cy - 6 * sin(bx / 176 * pi) + up * float(spread(bx, m)) * 0.62
            ln = (9 + 13 * (bx / 176)) * (0.8 + 0.4 * abs(sin(i * 2.4 + k)))
            tip = (min(bx + ln * 1.2, 169), min(max(y0 + up * ln * 0.9, 6), 104))
            v = np.maximum(v, tube(f, bez((bx - 6, y0), (bx + ln * 0.9, y0 + up * ln * 0.1), tip, 60), ws(60, lambda t: (4.4 + bx / 24) * (1 - t) ** 0.8)) * 0.6)
        # 가장자리로 갈수록 불길이 사그라들어 반듯한 끝선이 생기지 않는다
        wild = (n2(523, (f.X - sc) / 7, f.Y / 7) - 0.5) * 9
        rim = np.minimum(np.minimum(f.Y - 3 + wild * 0.7, 107 - f.Y + wild * 0.7), 172 - f.X + wild)
        v = np.minimum(v, rim / 9)
        v = np.where((f.X < 3) | (f.Y < 3) | (f.Y > 108) | (f.X > 172), -9, v)
        f.put(v, BREATH, [0, 0.1, 0.24, 0.42, 0.66, 0.88, 1.08, 1.28])
        f.clean(12)
    # 바닥에 남아 타는 불
    for k, h, q in ((6, 15, 1), (7, 20, 1), (8, 18, 0.95), (9, 11, 0.7)):
        f = fs[k]
        end = (66, 104, 172, 172)[k - 6]
        v = np.full(f.X.shape, -9.0)
        for i in range(24):
            bx = 9 + i * 7 + g.uniform(-2, 2)
            if bx > end - 5 or (k == 9 and i % 4 in (1, 2)):
                continue
            hh = h * (0.45 + 0.7 * abs(sin(i * 1.9 + k)))
            lean = (3, -2, 4, -3)[(i + k) % 4]
            y0 = 102 + (i % 3)
            v = np.maximum(v, tube(f, bez((bx, y0), (bx + lean, y0 - hh * 0.5), (bx - lean * 0.5, y0 - hh), 40), ws(40, lambda t: 5.8 * q * (1 - t) ** 0.65)))
        v[f.Y > 105 + (f.X % 7 < 3)] = -9
        f.put(v, BREATH[:7], [0, 0.14, 0.28, 0.46, 0.62, 0.78, 0.92])
    f = fs[9]  # 흩어지는 불덩이
    for i, (px, py) in enumerate(scatter(526, 13)):
        x, y, ln = 70 + 88 * px, 16 + 66 * py, g.uniform(7, 14)
        f.put(tube(f, bez((x, y), (x + ln * 0.6, y - ln * 0.1), (min(x + ln, 171), y - ln * 0.7), 40), ws(40, lambda t: (4.6 if i % 2 else 3.2) * (1 - t) ** 0.8)), BREATH[:6], [0, 0.18, 0.36, 0.54, 0.72, 0.88])
    for i in range(34):  # 불티
        x0, y0, born = g.uniform(20, 160), g.uniform(24, 96), 1 + i % 8
        for k in range(born, n):
            t = k - born
            x, y = x0 + 8 * t, y0 - 5.5 * t - (i % 3) * t
            if t < 5 and 4 < x < 170 and y > 5 and x < keys[min(k, 8)][0] + 8:
                fs[k].spark(x, y, (3, 2, 2, 1, 1)[t] if i % 2 else (2, 2, 1, 1, 1)[t], EMBER[2:])
    for i, (px, py) in enumerate(scatter(527, 26)):
        fs[10].spark(12 + 152 * px, 10 + 88 * py, 2 if i % 3 else 3, EMBER)
    return fs


# ---------- 사라짐과 자람 ----------

def delete() -> list[Fx]:
    """몹이 네모 조각으로 바뀌어 흩어진다. 0~2번에서 조각이 몸을 덮으므로 원래 그림은 3번부터 감춘다"""
    n = 11
    fs = frames(64, 64, n)
    g = np.random.default_rng(531)
    tone = [P["void"][1], P["void"][2], P["purple"][2], P["steel"][2], P["steel"][3]]
    cells = []
    for j in range(11):
        for i in range(11):
            x, y = 8 + i * 4 + 2, 17 + j * 4 + 2
            e = np.hypot((x - 30) / 21, (y - 41) / 22) + g.uniform(-0.1, 0.1)
            if e < 1 and y < 62:
                cells.append((x, y, g.random(), g.random(), g.random()))

    def square(f: Fx, x: float, y: float, s: int, c: str, hi: str, lo: str) -> None:
        x0, y0 = int(round(x - s / 2)), int(round(y - s / 2))
        if not (0 <= x0 and x0 + s <= 64 and 0 <= y0 and y0 + s <= 64):
            return
        for a in range(s):
            for b in range(s):
                f.px(x0 + a, y0 + b, hi if s > 2 and (a == 0 or b == 0) and a + b < s else lo if s > 2 and (a == s - 1 or b == s - 1) else c)

    for x, y, r1, r2, r3 in cells:
        # 오른쪽 위부터 떨어져 나간다
        born = 2.6 + (1 - ((x - 8) / 44 * 0.45 + (60 - y) / 44 * 0.55)) * 3.6 + r1 * 1.4
        shown = 0 if r2 < 0.34 else 1 if r2 < 0.68 else 2
        lit = -(x - 30) / 42 - (y - 40) / 48 + (r1 - 0.5) * 0.4
        base = int(np.clip(2 + lit * 2.6, 0, 4))
        for k, f in enumerate(fs):
            if k < shown:
                continue
            t = k - born
            c, hi, lo = tone[base], tone[min(base + 1, 4)], tone[max(base - 1, 0)]
            if r3 < 0.12 and k % 3 != 1:  # 잘못된 색
                c = P["void"][3] if r2 < 0.5 else P["void"][4]
            if t < 0:
                row = int(y // 4)
                slip = (6, -5, 4, -6)[k] if k < 4 and (row * 5 + k * 3) % 7 < 2 else 0  # 줄이 어긋난다
                if k == shown:
                    c, hi, lo = (WHITE, WHITE, P["steel"][4]) if r3 < 0.6 else (P["void"][3], WHITE, P["foxfire"][1])
                square(f, x + slip, y, 4, c, hi, lo)
            elif t < 5:
                s = 4 if t < 1 else 3 if t < 2.4 else 2 if t < 3.8 else 1
                px, py = x + (1.4 + r1 * 3.2 + (x - 30) * 0.09) * t, y + (-1.8 - r2 * 4.0) * t
                if t < 0.8:
                    c, hi, lo = (WHITE, WHITE, P["void"][3]) if r3 < 0.6 else (P["void"][4], WHITE, P["rose"][0])
                elif r3 < 0.3:
                    c = hi = P["void"][3]
                elif r3 < 0.42:
                    c = hi = P["void"][4]
                elif base < 3:
                    c, hi = P["purple"][3], P["purple"][4]
                square(f, px, py, s, c, hi, lo)
    return fs


def levelup() -> list[Fx]:
    n = 12
    fs = frames(80, 112, n)
    cx, gy = 40, 98
    rth = [0, 0.18, 0.36, 0.54, 0.7, 0.85]
    # (고리 반지름, 굵기, 기둥 아래, 기둥 위, 기둥 폭 배율)
    keys = [(14, 3.6, 0, 0.12, 0.7), (24, 4.2, 0, 0.42, 0.9), (31, 4.4, 0, 0.78, 1), (34, 4.4, 0, 1, 1.1), (34, 4.2, 0, 1, 1.2), (34, 4, 0, 1, 1.12), (34, 3.8, 0, 1, 1.0), (35, 3.2, 0.14, 1, 0.9), (35.5, 2.6, 0.4, 1, 0.7), (36, 1.8, 0.68, 1, 0.5)]
    beams = [(-30, 46, 2.2), (-25, 76, 3), (-18, 92, 4), (-10, 66, 1.8), (10, 70, 1.8), (18, 90, 4), (25, 72, 3), (30, 50, 2.2)]
    for k, (r, w, lo, hi, m) in enumerate(keys):
        f = fs[k]
        ring(f, cx, gy, r, r * 0.2, w * 0.8, GOLD[:5], rth, 180, 360)
        for i, (dx, h, bw) in enumerate(beams):
            if abs(dx) > r - 1:
                continue
            h = h * (0.93 + 0.07 * sin(k * 2.1 + i * 1.7))
            yb = gy + (6.0 if abs(dx) < 25 else 3) * np.sqrt(max(0, 1 - (dx / 35) ** 2)) - 2
            y0, y1 = yb - h * lo, yb - h * hi
            seg = dense([(cx + dx, y0), (cx + dx, y1)])
            fn = (lambda t, q=bw * m: q * (1 - t) ** 0.45) if lo == 0 else spindle(bw * m, 0.45)
            f.put(tube(f, seg, ws(len(seg), fn)), GOLD, [0, 0.16, 0.34, 0.52, 0.7, 0.86])
        ring(f, cx, gy, r, r * 0.2, w, GOLD, rth, 0, 180)
        if k < 3:  # 터져 나오는 첫 빛
            f.put(flames(f, cx, gy, [(a, (26, 34, 26)[k], 5) for a in (-90, -58, -122, -28, -152)], 0, (9, 10, 7)[k]), GOLD[2:], [0, 0.22, 0.44, 0.64])
        if k >= 7:
            f.cut(holes(f, 541, 6) < (0.2, 0.36, 0.5)[k - 7])
            f.clean(5)
    # 솟는 별: (x, 크기, 시작 프레임, 빠르기)
    for i, (x, r, born, sp) in enumerate(((40, 9.5, 2, 15), (20, 6.6, 3, 13), (60, 6.6, 3, 14), (30, 5.6, 5, 13), (52, 5.6, 5, 14.5), (13, 5, 4, 10), (67, 5, 4, 11), (42, 5.6, 7, 14))):
        for k in range(born, n):
            t = k - born
            y = 92 - sp * t * (1 - 0.045 * t)
            if y < r + 3:
                y = r + 3
                if t > 6 or k > 9:
                    continue
            q = r * (0.6 if t == 0 else 1 if k < 9 else 0.8 if k == 9 else 0.62 if k == 10 else 0.45)
            xx = x + 2.6 * sin(t * 1.2 + i)
            if q > 2.8:
                star(fs[k], xx, y, q)
            else:
                fs[k].spark(xx, y, 4, GOLD)
    sp = {0: ((24, 80, 3), (56, 78, 3)), 1: ((14, 66, 3), (66, 62, 4), (32, 50, 2)), 2: ((10, 48, 4), (70, 44, 4), (28, 24, 3), (54, 20, 3)), 3: ((8, 34, 4), (72, 28, 4), (30, 10, 3), (52, 8, 3)),
          4: ((7, 22, 4), (73, 50, 3), (24, 6, 3)), 5: ((6, 60, 3), (74, 18, 4), (56, 5, 2)), 6: ((8, 40, 4), (72, 38, 4)), 7: ((6, 28, 3), (74, 58, 3), (36, 6, 3)),
          8: ((10, 16, 4), (70, 24, 4), (44, 40, 2), (22, 60, 2)), 9: ((12, 30, 3), (68, 12, 3), (30, 44, 2), (54, 52, 2), (40, 70, 2)),
          10: ((16, 20, 3), (64, 26, 3), (36, 34, 2), (50, 44, 1), (26, 56, 1), (58, 66, 2)), 11: ((18, 12, 2), (62, 18, 2), (38, 24, 3), (48, 34, 1), (30, 40, 1), (54, 54, 1))}
    for k, ps in sp.items():
        for p in ps:
            fs[k].spark(*p, GOLD)
    return fs


# ---------- 감정 표시 ----------

RD = {"d": P["red"][0], "m": P["red"][1], "r": P["red"][2], "l": P["red"][3], "w": P["ivory"][3]}
YL = {"d": P["fire"][1], "m": P["fire"][2], "r": P["fire"][3], "l": P["fire"][4], "w": WHITE}
BL = {"d": P["blue"][1], "m": P["blue"][2], "r": P["blue"][3], "l": P["blue"][4], "w": WHITE}
BB = {"d": P["ivory"][1], "m": P["ivory"][2], "r": P["ivory"][3], "w": WHITE, "k": P["hair"][1], "g": P["ivory"][0]}

HEART_S = [".rr.rr.", "rlrrrrm", "rrrrrmm", ".rrrmm.", "..rmm..", "...m..."]
HEART_M = [".rrr..rrm.", "rlwrrrrrrm", "rwlrrrrrrm", "rlrrrrrrmm", "rrrrrrrrmm", ".rrrrrrmm.", "..rrrrmm..", "...rrmm...", "....mm...."]
HEART_L = [".rrrr..rrrm.", "rrllrrrrrrrm", "rlwwlrrrrrrm", "rlwlrrrrrrmm", "rrlrrrrrrrmm", "rrrrrrrrrrmm", ".rrrrrrrrmm.", "..rrrrrrmm..", "...rrrrmm...", "....rrmm....", ".....mm....."]
HEART_W = [".rrr.....rrm.", "rrlwr...rrrrm", "rlwwlrrrrrrmm", "rrllrrrrrrrmm", ".rrrrrrrrrmm.", "...rrrrrmm...", ".....rmm....."]
BANG_S = ["lrr", "lrr", "lrm", ".m.", "...", "lrm", "rmm"]
BANG_M = ["wlrrm", "wlrrm", "wlrrm", "llrrm", ".lrm.", ".lrm.", ".rmm.", "..m..", ".....", ".lrm.", "llrmm", ".rmm."]
BANG_L = ["wwlrrm", "wwlrrm", "wllrrm", "wllrrm", "llrrrm", ".lrrm.", ".lrrm.", ".lrrm.", ".rrmm.", "..mm..", "......", ".llrm.", "wlrrmm", "llrrmm", ".rrmm."]
BANG_W = ["wwlrrrmm", "wllrrrmm", "wllrrrmm", ".lrrrmm.", ".lrrmm..", "..rmm...", "........", ".wlrrmm.", ".lrrrmm.", "..rrmm.."]
NOTE_A = [".....llrr..", ".....l..rrm", ".....l...rm", ".....l...m.", ".....l..m..", ".....l.....", ".....l.....", "..lrrr.....", ".lwrrrm....", ".lrrrmm....", ".rrrmmd....", "..mmdd....."]
NOTE_B = ["...llllrrrr", "...llrrrrrm", "...l......m", "...l......m", "...l......m", "...l......m", ".lrr....lrr", "lwrrm..lwrm", "lrrmm..lrmm", ".mmd....md."]
BUBBLE = ["..rrrrrrrrrrrrrr..", ".rwwwwwwwwwwwwwwm.", "rwwwwwwwwwwwwwwwwm", "rwwwwwwwwwwwwwwwwm", "rwwwwwwwwwwwwwwwwm", "rwwwwwwwwwwwwwwwwm", "rwwwwwwwwwwwwwwwwm", ".rwwwwwwwwwwwwwmm.", "..mmmwwwmmmmmmmm..", "....rwwm..........", "....rwm...........", "....mm............"]
BUBBLE_S = [".rrrrrrrr.", "rwwwwwwwwm", "rwwwwwwwwm", "rwwwwwwwwm", ".mmwwmmmm.", "...rm.....", "...m......"]


def stamp(f: Fx, x: int, y: int, rows: Sequence[str], pal: dict[str, str]) -> None:
    g = Fx(f.w, f.h)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in pal:
                g.px(x + i, y + j, pal[ch])
    lay(f, g)


def heart() -> list[Fx]:
    fs = frames(24, 24, 6)
    for f, rows, x, y in ((fs[0], HEART_S, 8, 14), (fs[1], HEART_W, 5, 9), (fs[2], HEART_L, 6, 4), (fs[3], HEART_M, 7, 6), (fs[4], HEART_L, 6, 5), (fs[5], HEART_M, 7, 6)):
        stamp(f, x, y, rows, RD)
    for k, ps in {2: ((2, 6, 2), (20, 4, 2), (3, 16, 1), (20, 15, 1)), 3: ((2, 3, 1), (21, 2, 1)), 4: ((3, 4, 1), (20, 18, 1))}.items():
        for p in ps:
            fs[k].spark(*p, [P["rose"][1], P["red"][3], P["rose"][2], P["skin"][3]])
    return fs


def mound() -> list[Fx]:
    """땅속에 숨은 것이 들썩이는 흙더미. 되풀이해서 튼다"""
    n = 8
    fs = frames(48, 24, n)
    cx, gy = 24, 19
    for k, f in enumerate(fs):
        up = (0, 1, 2, 1, 0, 0, 1, 0)[k]
        g = Fx(48, 24)
        tall = 8 + up
        dx, dy = (g.X - cx) / 16, (gy - g.Y) / tall
        heap = 1 - np.abs(dx) ** 1.7 - np.abs(dy) ** 1.5
        foot = 1 - ((g.X - cx) / 18) ** 2 - ((g.Y - gy) / 2.6) ** 2
        on = ((heap > 0) & (g.Y <= gy)) | (foot > 0)
        lit = 0.42 - dx * 0.34 + dy * 0.42 + (noise(g, 611, 4.2, 3) - 0.5) * 0.7
        for c, th in zip([P["dirt"][1], P["dirt"][2], P["dirt"][3], P["dirt"][4], P["dirt"][5]], (-9, 0.18, 0.42, 0.68, 0.94)):
            g.fill(on & (lit > th), c)
        lay(f, g)
        # 갈라진 금. 들썩일 때 벌어진다
        top = gy - tall + 2
        for x, y in ((0, 0), (-1, 1), (-1, 2), (0, 3), (1, 4), (0, 5), (3, 2), (4, 3), (-5, 3), (-6, 4)):
            f.px(cx + x, top + y, P["lacquer"][0])
            if up == 2 and y < 4:
                f.px(cx + x + 1, top + y, P["dirt"][0])
    # 튀어 오르는 흙 부스러기 (시작하는 때, 처음 자리, 빠르기)
    for born, x0, vx, vy in ((0, -4, -1.7, -4.2), (1, 5, 1.5, -4.8), (1, 1, 0.5, -5.4), (5, -7, -1.4, -3.6), (5, 8, 1.8, -3.8)):
        for i in range(5):
            x, y = cx + x0 + vx * i, gy - 9 + vy * i + 1.25 * i * i
            if y > gy + 1:
                break
            f = fs[(born + i) % n]
            f.px(x, y, P["dirt"][4])
            f.px(x + 1, y, P["dirt"][3])
            f.px(x, y + 1, P["dirt"][1])
            f.px(x + 1, y + 1, P["dirt"][0])
    return fs


def ripple() -> list[Fx]:
    """물속에 숨은 것이 일으키는 물결. 되풀이해서 튼다"""
    n = 8
    fs = frames(128, 32, n)
    for k, f in enumerate(fs):
        for i in range(3):
            u = (k / n + i / 3) % 1
            r = 12 + 46 * u
            v = 2.6 * (1 - u * 0.55)
            ring(f, 64, 17, r, r * 0.21, v, WATER[: 6 - int(u * 3)], WTH)
        # 떠오르는 거품
        for j, (x, late) in enumerate(((-9, 0), (4, 3), (13, 5), (-2, 6))):
            u = ((k + late) % n) / n
            if u < 0.62:
                f.spark(64 + x, 18 - u * 9, 2 if j % 2 else 1, WATER[2:])
    return fs


def alert() -> list[Fx]:
    fs = frames(24, 24, 6)
    for f, rows, x, y in ((fs[0], BANG_S, 10, 15), (fs[1], BANG_L, 9, 3), (fs[2], BANG_L, 9, 1), (fs[3], BANG_M, 9, 6), (fs[4], BANG_W, 8, 12), (fs[5], BANG_M, 9, 10)):
        stamp(f, x, y, rows, YL)
    for k, r0, r1 in ((1, 8, 11), (2, 9, 11.4)):  # 놀란 빛살
        for a in (-150, -30, 180, 0, 150, 30):
            seg = dense([polar(11.5, 11, r0, a), polar(11.5, 11, r1 - (0.6 if a in (0, 180) else 0), a)])
            for x, y in seg:
                fs[k].px(x, y, P["fire"][4] if k == 1 else P["fire"][3])
    return fs


def dots() -> list[Fx]:
    fs = frames(24, 16, 6)
    stamp(fs[0], 5, 6, BUBBLE_S, BB)
    for k, cnt in ((1, 0), (2, 1), (3, 2), (4, 3), (5, 3)):
        stamp(fs[k], 3, 2, BUBBLE, BB)
        for i in range(cnt):
            up = 1 if k < 5 and i == cnt - 1 else 0
            x, y = 6 + i * 5, 5 - up
            for a in range(2):
                for b in range(2):
                    fs[k].px(x + a, y + b, BB["k"])
            if up:
                fs[k].px(x, y + 3, BB["m"])
                fs[k].px(x + 1, y + 3, BB["m"])
    return fs


def note() -> list[Fx]:
    fs = frames(24, 24, 6)
    small = ["..lr", "..lm", "..l.", ".rl.", "lrm.", ".m.."]
    stamp(fs[0], 10, 15, small, BL)
    stamp(fs[1], 6, 9, NOTE_A, BL)
    stamp(fs[2], 8, 5, NOTE_A, BL)
    stamp(fs[3], 6, 4, NOTE_B, BL)
    stamp(fs[4], 5, 6, NOTE_B, BL)
    stamp(fs[5], 6, 5, NOTE_B, BL)
    stamp(fs[2], 2, 15, small, YL)
    stamp(fs[3], 18, 14, small, YL)
    stamp(fs[4], 18, 9, small, YL)
    stamp(fs[5], 18, 3, small, YL)
    return fs


# ---------- 내보내기 ----------

EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("gust", gust, 14, (80, 64)), ("healrain", healrain, 12, (96, 80)), ("broomdust", broomdust, 14, (112, 56)), ("slam", slam, 14, (112, 80)),
    ("wail", wail, 12, (96, 96)), ("hairbind", hairbind, 12, (72, 80)), ("darkclaw", darkclaw, 15, (72, 72)), ("splash", splash, 14, (80, 72)),
    ("coins", coins, 13, (96, 80)), ("chain", chain, 13, (96, 64)), ("deathwind", deathwind, 13, (144, 80)), ("ledger", ledger, 11, (72, 72)),
    ("coil", coil, 12, (88, 80)), ("tidal", tidal, 11, (192, 112)), ("orbglow", orbglow, 12, (64, 64)), ("devour", devour, 13, (88, 72)),
    ("ironrain", ironrain, 14, (144, 112)), ("inferno", inferno, 13, (176, 112)), ("delete", delete, 12, (64, 64)), ("levelup", levelup, 12, (80, 112)),
    ("heart", heart, 8, (24, 24)), ("alert", alert, 10, (24, 24)), ("dots", dots, 6, (24, 16)), ("note", note, 8, (24, 24)),
    ("mound", mound, 7, (48, 24)), ("ripple", ripple, 7, (128, 32)), ("melody", melody, 12, (96, 72)),
]
EMOTES = {"heart", "alert", "dots", "note"}


def build(only: Sequence[str] = ()) -> tuple[Image.Image, dict[str, dict[str, int]]]:
    strips, meta, y = [], {}, 0
    for name, fn, fps, (w, h) in EFFECTS:
        if only and name not in only:
            continue
        fs = fn()
        assert len(fs) == 6 if name in EMOTES else 8 <= len(fs) <= 12, f"프레임 수가 다름: {name} {len(fs)}"
        row = Image.new("RGBA", (w * len(fs), h), (0, 0, 0, 0))
        for i, f in enumerate(fs):
            im, lost = f.out()
            assert im.size == (w, h), f"크기가 다름: {name} {im.size}"
            assert lost == 0, f"프레임 밖으로 잘림: {name} {i}번 {lost}px"
            assert im.getbbox(), f"빈 프레임: {name} {i}"
            row.paste(im, (i * w, 0))
        strips.append(row)
        meta[name] = {"x": 0, "y": y, "w": w, "h": h, "frames": len(fs), "fps": fps}
        y += h
    im = Image.new("RGBA", (max(r.width for r in strips), y), (0, 0, 0, 0))
    for r, m in zip(strips, meta.values()):
        im.paste(r, (0, m["y"]))
    return im, meta


def main() -> None:
    im, meta = build()
    bad = off_palette(im)
    assert not bad, f"공용 색이 아님: {bad}"
    alpha = {a for a, n in enumerate(im.getchannel("A").histogram()) if n}
    assert alpha <= {0, 255}, f"반투명 픽셀: {alpha}"
    assert im.width <= 2048 and im.height <= 2048, f"휴대폰 텍스처 한도를 넘음: {im.size}"
    save(im, "fx3.png", meta)
    print(f"fx3.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
