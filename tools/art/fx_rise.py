"""셋째 승급의 새 기술 효과 → public/assets/fx19.png, sheets/fx19.json

실행: python3 tools/art/fx_rise.py

- 형식과 화판은 fx.py와 같다. 효과 하나가 가로 띠 하나.
- 외곽선 없음, 반투명 없음. 사라질 때는 조각과 점으로 흩어진다.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
"""
from __future__ import annotations

import sys
from math import cos, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, GOLD, P, WHITE, Fx, Pt, bez, dense, flames, noise, polar, spindle, ws  # noqa: E402
from fx_foes import n2, strip  # noqa: E402
from fx_heroes import (T5, arc_ring, beams, bolt_path, dots, fray, line, motes, poly, rim, splash_up,  # noqa: E402
                       strike, tear, tube, zigzag)
from fx_heroes import check as check_sheet  # noqa: E402
from fx_vale import spin  # noqa: E402
from fx_zodiac import smooth  # noqa: E402
from pix import save  # noqa: E402
from PIL import Image  # noqa: E402

# 대나무: 겉껍질과 쪼개진 속살
SKIN = [P["leaf"][1], P["leaf"][3], P["heal"][1], P["heal"][2], P["heal"][3]]
PITH = [P["leaf"][2], P["leaf"][4], P["paper"][3], P["fire"][4], WHITE]
EDGE = [P["heal"][0], P["heal"][1], P["heal"][2], P["heal"][3], WHITE]
SHADOW = [P["night"][0], P["night"][1], P["blue"][0], P["blue"][1], P["blue"][2]]
STEEL = [P["blue"][2], P["blue"][3], P["blue"][4], P["steel"][4], WHITE]
# 다섯 빛깔 먹. 어두운 색부터
INKS = [
    [P["red"][0], P["red"][1], P["red"][2], P["red"][3]],
    [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3]],
    [P["teal"][0], P["teal"][1], P["teal"][2], P["teal"][3]],
    [P["blue"][0], P["blue"][2], P["blue"][3], P["blue"][4]],
    [P["ivory"][0], P["ivory"][1], P["ivory"][2], P["ivory"][3]],
]
# 노란 벼락. 흰 심지가 굵으면 thunder와 구별되지 않는다
AMBER = [P["fox"][0], P["fire"][2], P["fire"][3], P["fire"][3], P["fire"][4]]


# ---------- 전사: 파죽지세 ----------

def splint(f: Fx, x: float, y: float, ln: float, deg: float, w: float = 1.8) -> None:
    """쪼개져 튀는 댓조각. 한쪽은 푸른 껍질, 한쪽은 흰 속살"""
    a, b = polar(x, y, ln / 2, deg), polar(x, y, ln / 2, deg + 180)
    q = polar(0, 0, w * 0.5, deg + 90)
    f.put(line(f, [(a[0] + q[0], a[1] + q[1]), (b[0] + q[0], b[1] + q[1])], spindle(w, 0.4)), SKIN[1:4], [0, 0.3, 0.6])
    f.put(line(f, [(a[0] - q[0], a[1] - q[1]), (b[0] - q[0], b[1] - q[1])], spindle(w * 0.8, 0.4)), PITH[2:4], [0.05, 0.5])


def rout() -> list[Fx]:
    W, H = 128, 56
    fs = [Fx(W, H) for _ in range(8)]
    Y0, slope = 34.0, -0.08
    axis = lambda x: Y0 + slope * x  # noqa: E731

    def half(f: Fx, side: int, x0: float, x1: float, gap: float, w: float, gone: float = 0, seed: int = 0) -> None:
        """반으로 쪼개진 대. x1에서는 아직 붙어 있고 x0 쪽이 벌어진다. 속살이 갈라진 쪽을 본다"""
        n = max(20, int((x1 - x0) * 2))
        pts, wid = [], []
        for t in np.linspace(0, 1, n):
            x = x0 + (x1 - x0) * t
            pts.append((x, axis(x) + side * (1.5 + gap * (1 - t) ** 1.7)))
            wid.append(w * min(1, 0.25 + (1 - t) * 6))
        on, u, s, _ = strip(f, pts, wid)
        out = u * side  # 1이면 껍질 쪽
        # 벌어진 끝은 결대로 찢겨 들쭉날쭉하다. 뾰족하게 좁히면 부리로 보인다
        on &= s > 2 + 7 * n2(901 + side, u * 2.6, s * 0)
        g = Fx(f.w, f.h)
        g.fill(on, SKIN[1])
        g.fill(on & (out < 0.72), SKIN[2])
        g.fill(on & (out < 0.42), SKIN[3])
        g.fill(on & (out < 0.02), PITH[2])
        g.fill(on & (out < -0.45), PITH[3])
        # 마디. 겉에서 도드라지고 속에는 막이 남는다
        node = (s + 9) % 24
        g.fill(on & (node < 1.4), SKIN[0])
        g.fill(on & (node >= 1.4) & (node < 2.8) & (out > 0), SKIN[4])
        if gone:
            g.cut(n2(seed, s / 9, u * 1.4) < gone)
            g.clean(6)
        m = g.a[..., 3] > 0
        f.a[m] = g.a[m]

    def blade(f: Fx, hx: float, tx: float, w: float, head: float) -> None:
        """앞서 달리는 칼끝. 희고 굵은 심지와 반달 검기"""
        ln = hx - tx
        pts = [(tx + ln * t, axis(tx + ln * t)) for t in np.linspace(0, 1, 150)]
        v = tube(f, pts, ws(150, spindle(w, 0.82)))
        if head:
            arc = [polar(hx - head * 1.35, axis(hx), head * 1.35, a - 6) for a in np.linspace(-66, 66, 70)]
            v = np.maximum(v, tube(f, arc, ws(70, spindle(head * 0.36, 0.5))))
        f.put(v, EDGE, [0, 0.18, 0.36, 0.52, 0.66])

    half(fs[0], -1, 5, 44, 7, 3.4)
    half(fs[0], 1, 5, 44, 7, 3.4)
    blade(fs[0], 54, 14, 6.5, 13)
    half(fs[1], -1, 4, 92, 13, 4.6)
    half(fs[1], 1, 4, 92, 13, 4.6)
    blade(fs[1], 100, 36, 9.5, 17)
    half(fs[2], -1, 8, 114, 16, 4.6)
    half(fs[2], 1, 8, 114, 16, 4.6)
    blade(fs[2], 119, 58, 8, 16.5)
    half(fs[3], -1, 14, 120, 18, 4.2, 0.36, 903)
    half(fs[3], 1, 14, 120, 18, 4.2, 0.36, 905)
    blade(fs[3], 124, 84, 4.4, 0)
    half(fs[4], -1, 20, 122, 20, 3.6, 0.6, 903)
    half(fs[4], 1, 20, 122, 20, 3.6, 0.6, 905)
    # 튀는 댓조각: (떠나는 자리 x, 위아래, 옆 빠르기, 솟는 빠르기, 길이, 처음 각도, 도는 빠르기, 나오는 때)
    chips = [(30, -1, 4, 7.4, 11, 10, 34, 1), (52, 1, 5, 4.6, 9, 60, -40, 1), (66, -1, 6, 8.4, 13, -30, 38, 2), (84, 1, 4.4, 5.4, 11, 20, 46, 2),
             (98, -1, 3.4, 7, 9, 80, -36, 2), (44, -1, 2.4, 5, 8, 130, 40, 2), (72, 1, 2, 3.2, 8, -10, 50, 3), (108, 1, 2, 4.4, 8, 45, -44, 3)]
    for k in range(1, 8):
        for x, s, vx, vy, ln, d, r, born in chips:
            t = k - born + 0.5
            if t < 0:
                continue
            px, py = x + vx * t, axis(x) + s * (4 + vy * t * (1 - 0.07 * t)) + 0.34 * t * t
            z = (ln + 3) * (1 if k < 5 else 1 - 0.2 * (k - 4))
            if z / 2 + 2 < px < W - z / 2 - 2 and z / 2 + 2 < py < H - z / 2 - 2:
                splint(fs[k], px, py, z, d + r * t, 1.6 if k < 6 else 1.2)
    # 벤 자리에 남는 가는 빛
    for k, segs in {4: ((20, 58, 1.8), (66, 116, 2.4)), 5: ((74, 112, 1.6), (34, 52, 1.1))}.items():
        for a, b, w in segs:
            fs[k].put(line(fs[k], [(a, axis(a)), (b, axis(b))], spindle(w, 0.7)), EDGE[1:], [0, 0.3, 0.55, 0.75])
    dots(fs[2], [(100, 8, 2), (112, 44, 2), (60, 50, 1)], EDGE)
    dots(fs[3], [(110, 10, 3), (92, 48, 2), (40, 6, 1)], EDGE)
    dots(fs[6], [(36, 14, 1), (88, 44, 2), (117, 16, 1)], EDGE[1:4])
    dots(fs[7], [(28, 40, 1), (62, 10, 1), (102, 12, 2), (118, 36, 1)], EDGE[1:4])
    return fs


# ---------- 도적: 신출귀몰 ----------

def phantom() -> list[Fx]:
    W, H = 72, 64
    fs = [Fx(W, H) for _ in range(8)]
    one = bez((4, 53), (38, 38), (66, 7), 200)
    two = bez((8, 15), (40, 25), (65, 55), 200)

    def cutline(f: Fx, path: Sequence[Pt], t0: float, t1: float, w: float, peak: float = 0.7) -> None:
        f.put(line(f, path[int(t0 * 199) : int(t1 * 199) + 1], spindle(w, peak)), STEEL, [0, 0.2, 0.36, 0.52, 0.66])

    def wisp(f: Fx, path: Sequence[Pt], t0: float, t1: float, w: float, side: float, gone: float, seed: int) -> None:
        """칼 뒤로 끌리는 남색 그림자. 길이 방향으로 찢어진다"""
        seg = [(x + side * 0.7, y + side) for x, y in path[int(t0 * 199) : int(t1 * 199) + 1]]
        if len(seg) < 8:
            return
        on, u, s, _ = strip(f, seg, ws(len(seg), spindle(w, 0.6)))
        # 길게 찢긴 가닥 사이로 몸이 비친다. 통으로 칠하면 표창으로 보인다
        rag = 0.62 * n2(seed, s / 17, u * 4.2) + 0.38 * n2(seed + 1, s / 6, u * 2.6)
        on &= rag > gone + 0.12 * np.abs(u)
        g = Fx(f.w, f.h)
        g.fill(on, SHADOW[3])
        g.fill(on & (rag > gone + 0.12 * np.abs(u) + 0.05), SHADOW[1])
        g.fill(on & (rag > gone + 0.12 * np.abs(u) + 0.16), SHADOW[0])
        if gone < 0.46:
            g.fill(on & ~np.roll(on, 1, 0), SHADOW[4])
        g.clean(9)
        m = g.a[..., 3] > 0
        f.a[m] = g.a[m]

    def glint(f: Fx, p: Pt, r: float, w: float) -> None:
        f.put(np.maximum.reduce([line(f, [p, polar(*p, r, d)], lambda t: w * (1 - t) ** 0.8) for d in range(0, 360, 90)]), STEEL[1:], [0, 0.25, 0.45, 0.62])

    # (첫 칼자국의 앞뒤 끝과 굵기, 둘째 칼자국, 그림자의 앞뒤 끝과 굵기와 찢어진 정도)
    keys = [((0, 0.8, 2.6), None, (0, 0.72, 7, 0.36)), ((0, 1, 3), (0, 0.62, 2.6), (0, 0.96, 10, 0.4)), ((0.26, 1, 2.2), (0, 1, 3), (0.04, 0.98, 12, 0.44)),
            ((0.56, 1, 1.5), (0.28, 1, 2.2), (0.1, 0.96, 13, 0.46)), (None, (0.58, 1, 1.5), (0.16, 0.94, 14, 0.48)), (None, None, (0.24, 0.92, 14, 0.52)), (None, None, (0.34, 0.9, 13, 0.56))]
    for k, (a, b, sh) in enumerate(keys):
        t0, t1, w, gone = sh
        wisp(fs[k], one, t0, t1, w, 2 + k * 0.5, gone, 911)
        if k > 0:
            wisp(fs[k], two, t0, t1 * (0.66 if k == 1 else 1), w * 0.9, -2 - k * 0.5, gone, 913)
        for path, c in ((one, a), (two, b)):
            if c:
                cutline(fs[k], path, *c)
    glint(fs[1], one[-6], 6.5, 2.6)
    glint(fs[2], two[-6], 7.5, 2.8)
    glint(fs[3], two[-6], 4.4, 1.8)
    for k in range(3, 8):
        for i in range(9):
            d = 40 * i + 14 * k
            r = 15 + (k - 3) * 4 + (i * 7) % 9
            x, y = polar(36, 32, r, d, 0.82)
            fs[k].spark(x, y, (2, 1, 3)[(i + k) % 3] if k < 6 else 1 + (i % 3 == 0), STEEL[:4] if i % 3 == 0 else SHADOW[2:])
    return fs


# ---------- 주술사: 화룡점정 ----------

def blot(f: Fx, x: float, y: float, r: float, ramp: Sequence[str], seed: int, ring: float = 0, core: bool = True) -> None:
    """터진 먹물. 일그러진 웅덩이에서 길이가 제각각인 혀와 떨어져 나간 방울이 튄다. 고르게 뻗으면 톱니바퀴로 보인다.
    ring이 있으면 가운데가 비어 가고, core가 아니면 튄 방울만 남는다"""
    g = np.random.default_rng(seed)
    a = np.arctan2(f.Y - y, f.X - x)
    ph = g.uniform(0, 6.28, 3)
    edge = r * (0.58 + 0.09 * np.sin(2 * a + ph[0]) + 0.07 * np.sin(3 * a + ph[1]) + 0.05 * np.sin(5 * a + ph[2]))
    on = np.hypot(f.X - x, f.Y - y) < edge if core else np.zeros(f.X.shape, bool)
    d = float(g.uniform(0, 360))
    while d < 720:
        ln, q = r * g.uniform(0.7, 1.24), g.uniform(0.1, 0.2)
        b = polar(x, y, ln, d)
        if core:
            on |= line(f, [polar(x, y, r * 0.34, d), polar(x, y, ln * 0.86, d)], lambda t, q=q: r * q * (1 - t) ** 1.2 + 0.3) > 0
        # 방울은 혀끝에서 떨어져 있고 나아가는 쪽이 둥글다
        k = min(3.2, r * g.uniform(0.07, 0.14) * (1 if core else 1.25))
        tail = polar(*b, -k * 2.4, d)
        if 6 < b[0] < f.w - 7 and 6 < b[1] < f.h - 7:
            on |= line(f, [tail, b], lambda t, k=k: max(0.5, k * (0.2 + 0.8 * t))) > 0
        d += g.uniform(34, 74)
        if d > 360 + g.uniform(0, 20):
            break
    if ring:
        on &= np.hypot(f.X - x, f.Y - y) > r * ring * (0.85 + 0.4 * noise(f, seed + 7, 5))
    # 왼쪽 위의 둘레가 젖어 빛나고 오른쪽 아래가 어둡다
    up = lambda n: np.roll(on, (n, n), (0, 1))  # noqa: E731
    f.fill(on, ramp[2])
    f.fill(on & ~up(-2), ramp[1])
    f.fill(on & ~up(-1), ramp[0])
    f.fill(on & up(1) & ~up(3) & up(-3), ramp[3])


def dragoneye() -> list[Fx]:
    W, H = 184, 120
    fs = [Fx(W, H) for _ in range(11)]
    # 왼쪽 아래에서 들어와 무리를 한 바퀴 감고 오른쪽 위에서 돌아본다
    road = smooth([(6, 96), (30, 74), (62, 40), (96, 26), (126, 44), (120, 78), (88, 92), (62, 76), (70, 52), (98, 48), (128, 58), (150, 46)], 40)
    p = np.array(dense(road, 0.5))
    dist = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    whole = float(dist[-1])

    def at(t: float) -> int:
        return int(np.clip(np.searchsorted(dist, t * whole), 0, len(p) - 1))

    def girth(t: float, lo: float, hi: float) -> float:
        """꼬리는 가늘고 목은 조금 잘록하다"""
        q = (t - lo) / max(1e-6, hi - lo)
        return 8.2 * min(1, 0.12 + q * 2.1) * (1 if q < 0.86 else 1 - (q - 0.86) * 1.5)

    def body(f: Fx, lo: float, hi: float, thick: float = 1, gone: float = 0) -> None:
        """먹으로 한 붓에 그은 몸. 다섯 빛깔이 차례로 이어지고 이음매는 붓결로 갈라진다. 뒤에서 앞으로 토막 내어 얹어야 겹친 곳이 갈린다"""
        step = 0.045
        cuts = np.arange(lo, hi, step)
        for c0 in cuts:
            c1 = min(hi, c0 + step)
            i0, i1 = at(max(lo, c0 - 0.006)), at(c1)
            if i1 - i0 < 4:
                continue
            seg = p[i0 : i1 + 1]
            wid = [thick * girth(dist[i] / whole, lo, hi) for i in range(i0, i1 + 1)]
            on, u, s, lit = strip(f, [tuple(q) for q in seg], wid)
            s = s + dist[i0]
            g = Fx(W, H)
            # 붓결을 따라 들쭉날쭉한 빛깔의 이음매
            frayed = s + 16 * (n2(921, u * 5, s * 0) - 0.5) + 5 * (n2(922, u * 9, s / 5) - 0.5)
            band = np.floor(frayed / 27).astype(int) % 5
            scale = (np.abs(((s / 6.4 + np.abs(u) * 0.75) % 1) - 0.5) < 0.13) & (np.abs(u) < 0.72)
            for j, ramp in enumerate(INKS):
                b = on & (band == j)
                g.fill(b, ramp[0])
                g.fill(b & (np.abs(u) < 0.84), ramp[1])
                g.fill(b & (np.abs(u) < 0.84) & (lit > 0.02), ramp[2])
                g.fill(b & (np.abs(u) < 0.8) & (lit > 0.62), ramp[3])
                g.fill(b & scale & (lit > -0.1), ramp[1])
            if gone:
                g.cut(n2(923, s / 10, u * 2.4) < gone)
                g.clean(8)
            m = g.a[..., 3] > 0
            f.a[m] = g.a[m]
        # 등지느러미는 몸을 다 얹은 뒤에 세운다
        for t in np.arange(lo + 0.05, hi - 0.05, 0.026):
            i = at(t)
            r = thick * girth(t, lo, hi)
            if r < 3 or (gone and n2(923, np.array(dist[i] / 10), np.array(0.0)) < gone + 0.1):
                continue
            tx, ty = p[min(i + 4, len(p) - 1)] - p[max(i - 4, 0)]
            ln = float(np.hypot(tx, ty)) or 1
            nx, ny = ty / ln, -tx / ln
            x, y = p[i][0] + nx * r * 0.8, p[i][1] + ny * r * 0.8
            tip = (x + nx * 5 - tx / ln * 4, y + ny * 5 - ty / ln * 4)
            f.put(line(f, [(x, y), tip], lambda q: 2 * (1 - q) ** 0.7 + 0.2), [INKS[0][1], INKS[0][2], INKS[0][3]], [0, 0.34, 0.66])

    def leg(f: Fx, t: float, z: float = 1) -> None:
        """먹 한 획으로 그은 다리와 세 발톱. 등지느러미의 반대쪽에 난다"""
        i = at(t)
        tx, ty = p[min(i + 6, len(p) - 1)] - p[max(i - 6, 0)]
        d = np.degrees(np.arctan2(ty, tx)) + 90
        a = polar(p[i][0], p[i][1], 6 * z, d)
        b = polar(*a, 7 * z, d + 40)
        c = polar(*b, 7 * z, d - 44)
        f.put(line(f, [a, b, c], lambda q: 3.6 * z * (1 - 0.4 * q)), INKS[2], [0, 0.24, 0.5, 0.74])
        for e in (-52, 0, 52):
            f.put(line(f, [c, polar(*c, 6 * z, d - 44 + e)], lambda q: 1.7 * (1 - q) + 0.4), INKS[1][1:], [0, 0.4, 0.7])

    def head(f: Fx, x: float, y: float, z: float, deg: float, roar: float, eye: int) -> None:
        """용의 옆얼굴. (x, y)는 목이 붙는 자리, roar는 턱을 벌린 정도, eye는 0 빈 눈, 1 점 찍힌 눈, 2 번쩍이는 눈"""
        up = 1 if abs(deg) < 90 else -1  # 왼쪽을 볼 때 뿔이 아래로 가지 않게 뒤집는다
        go = lambda pts: spin([(x + u * z, y + v * z * up) for u, v in pts], (x, y), deg)  # noqa: E731
        # 갈기: 다섯 빛깔 붓자국
        for (a, b, c, w), ramp in zip((((0, 5), (-9, 13), (-19, 12), 3.6), ((-1, -4), (-11, -13), (-24, -11), 3.8), ((-2, 3), (-13, 7), (-25, 3.4), 3.8), ((-2, 0), (-14, -3), (-27, -4), 4)),
                                      (INKS[3], INKS[1], INKS[2], INKS[0])):
            q = go(bez(a, b, c, 50))
            f.put(tube(f, q, ws(50, lambda t: w * z * (1 - t) ** 0.75 + 0.3)), ramp, [0, 0.2, 0.44, 0.72])
        for a, b, c, w in (((3, -8), (-3, -17), (-15, -19), 2.3), ((-4, -14.6), (-8, -21), (-7, -25), 1.7)):
            q = go(bez(a, b, c, 50))
            f.put(tube(f, q, ws(50, lambda t: w * z * (1 - 0.62 * t))), INKS[1], [0, 0.22, 0.46, 0.72])
        jaw = lambda pts: spin([(4 + (u - 4), v) for u, v in pts], (3, 5), 20 * roar)  # noqa: E731
        low = poly(f, go(jaw([(-4, 4), (4, 5), (12, 7), (19, 8), (22, 6.4), (23, 9), (19, 12.6), (9, 12.4), (0, 10)])))
        maw = poly(f, go([(2, 1), (21, 1), *jaw([(20, 9), (6, 8)])]))
        skull = poly(f, go([(-6, -7), (0, -10.6), (6, -10.4), (10.6, -7), (17, -6.4), (20.6, -9), (25, -6.6), (25, -1), (21, 1.6), (12, 2), (7, 5), (-1, 9), (-6, 7)]))
        f.fill(rim(maw | low | skull), INKS[2][0])
        f.fill(maw, P["red"][0])
        tongue = line(f, go([(6, 6), *jaw([(13, 7), (18, 5.4)])]), 1.9 * z)
        f.fill(maw & (tongue > 0), P["red"][2])
        f.fill(low, INKS[2][1])
        f.fill(low & ~np.roll(low, 2, 0), INKS[2][3])
        f.fill(skull, INKS[2][2])
        c, s = cos(radians(deg)), sin(radians(deg))
        v = ((f.Y - y) * c - (f.X - x) * s) / z * up
        f.fill(skull & (v < -3.6), INKS[2][3])
        f.fill(skull & ~np.roll(skull, 1, 0), P["heal"][3])
        f.fill(skull & (~np.roll(skull, -1, 0) | ~np.roll(skull, -2, 0)), INKS[2][1])
        for u in (12.6, 16.4, 20.6):  # 위아래 이빨
            f.fill(poly(f, go([(u - 1.4, 1), (u + 1.6, 1), (u, 5)])), WHITE)
        f.fill(poly(f, go(jaw([(15.6, 8), (18.4, 8), (17.4, 4.4)]))), WHITE)
        f.fill(tube(f, go([(22.2, -5)]), [1.3 * z]) > 0, INKS[2][0])
        # 눈썹과 눈
        f.put(line(f, go([(1, -5.4), (6, -9), (12, -7.4)]), 1.9 * z), INKS[0], [0, 0.2, 0.42, 0.7])
        ex, ey = go([(7.4, -3.6)])[0]
        f.fill(tube(f, [(ex, ey)], [3.7 * z]) > 0, INKS[2][0])
        f.fill(tube(f, [(ex, ey)], [2.9 * z]) > 0, WHITE if eye < 2 else FIRE[5])
        if eye:
            f.fill(tube(f, [(ex + 0.4, ey)], [1.5 * z]) > 0, P["mono"][1])
        for a, b, e in (((23, 0), (32, 2), (30, 14)), ((10, 12), (8, 19), (14, 22))):  # 수염
            q = go(bez(a, jaw([b])[0] if a[1] > 5 else b, e, 40))
            f.put(tube(f, q, ws(40, lambda t: 1.3 * (1 - 0.5 * t))), INKS[1][1:], [0, 0.4, 0.7])
        if eye == 2:  # 점이 찍힌 눈에서 터지는 빛
            f.put(np.maximum.reduce([line(f, [(ex, ey), polar(ex, ey, r * z, d)], lambda t: 3.4 * (1 - t) ** 0.8) for d, r in ((0, 21), (180, 17), (90, 15), (270, 19), (45, 9), (135, 9), (225, 9), (315, 9))]),
                  GOLD[2:], [0, 0.22, 0.42, 0.6])

    def drips(f: Fx, k: int, reach: float) -> None:
        """용이 지나간 길에 떨어지는 먹 방울"""
        g = np.random.default_rng(927)
        for i in range(26):
            t, vx, vy = g.uniform(0.02, 0.98), g.uniform(-3, 3), g.uniform(-4, 1)
            age = k - 5.2 * t
            if age < 0 or t > reach:
                continue
            q = p[at(t)]
            x, y = q[0] + vx * age, q[1] + vy * age + 0.8 * age * age + 7
            if 4 < x < W - 5 and 4 < y < H - 5:
                f.spark(x, y, (3, 2, 2, 1)[(i + k) % 4] if k < 8 else 1 + i % 2, INKS[i % 5])

    tilt = lambda i: float(np.degrees(np.arctan2(*(p[i] - p[max(0, i - 14)])[::-1])))  # noqa: E731
    # 먹이 번지며 용이 빠져나온다: (꼬리, 머리, 굵기)
    keys = [(0, 0.12, 0.8), (0, 0.36, 0.94), (0.03, 0.66, 1), (0.1, 1, 1), (0.12, 1, 1)]
    blot(fs[0], 26, 84, 21, INKS[3], 931)
    blot(fs[0], 14, 100, 10, INKS[0], 932)
    blot(fs[1], 26, 84, 21, INKS[3], 931, 0.5)
    blot(fs[2], 26, 87, 20, INKS[3], 931, 0, False)
    for k, (lo, hi, th) in enumerate(keys):
        f = fs[k]
        drips(f, k, hi)
        late = [t for t in (0.3, 0.56, 0.8) if lo + 0.08 < t < hi - 0.08]
        for t in late:
            leg(f, t, th)
        body(f, lo, hi, th)
        i = at(hi)
        deg = tilt(i)
        if hi == 1:
            deg = (-6, -12)[k - 3]
        head(f, min(p[i][0], W - 38), p[i][1], (0.8, 0.94, 1, 1.06, 1.12)[k], deg, (0.2, 0.5, 0.4, 0.5, 1)[k], (0, 0, 0, 1, 2)[k])
    # 몸이 다섯 빛깔 먹으로 터진다: (x, y, 반지름, 빛깔). 뒤의 것은 한 장 늦다
    bursts = [(96, 58, 33, 0), (52, 60, 25, 3), (134, 72, 27, 1), (84, 90, 20, 2), (134, 32, 21, 4), (72, 28, 19, 1), (110, 94, 18, 3), (30, 84, 16, 2), (158, 52, 17, 0)]
    # (커지는 정도, 가운데가 비는 정도). 여덟째 장부터는 튄 방울만 남아 떨어진다
    grow = {5: (0.72, 0), 6: (1, 0), 7: (1.08, 0.42), 8: (1.12, 0), 9: (1.16, 0)}
    for k, (z, ring) in grow.items():
        f = fs[k]
        if k == 5:
            body(f, 0.14, 0.96, 1.06, 0.3)
        for i, (x, y, r, c) in reversed(list(enumerate(bursts))):
            late = i > 4
            if late and k == 5:
                continue
            if k == 9 and i % 2:
                continue
            blot(f, x, y + (0, 2, 7)[max(0, k - 7)], r * (z if not late else z * 0.86), INKS[c], 960 + i, ring if not late else ring * 0.7, k < 8)
        if k in (5, 6):  # 가운데의 흰 섬광
            f.put(flames(f, 96, 58, [(d, (40, 30)[k - 5] * (1 if d % 90 == 0 else 0.6), 7 - k + 5) for d in range(0, 360, 45)], 0, (13, 8)[k - 5]), GOLD[2:], [0, 0.14, 0.3, 0.46])
    g = np.random.default_rng(957)
    for i in range(34):
        d, v, c = g.uniform(0, 360), g.uniform(26, 74), i % 5
        for k in range(6, 11):
            q = 1 - 0.55 ** (k - 5)
            x, y = 94 + v * 1.16 * q * cos(radians(d)), 60 + v * 0.7 * q * sin(radians(d)) + 0.7 * (k - 6) ** 2
            if 4 < x < W - 5 and 4 < y < H - 5 and (k < 10 or i % 2) and (k > 6 or v > 56):
                f = fs[k]
                if k < 9 and i % 3 == 0:  # 큰 방울은 뒤로 꼬리를 끈다
                    f.put(line(f, [(x, y), (x - 5 * cos(radians(d)), y - 4 * sin(radians(d)) - 1)], lambda t: 2.3 * (1 - t) + 0.3), INKS[c], [0, 0.25, 0.5, 0.75])
                else:
                    f.spark(x, y, (3, 2, 2, 1)[(i + k) % 4] if k < 9 else 1 + (i % 4 == 0), INKS[c])
    return fs


# ---------- 도사: 천우신조 ----------

def paper(f: Fx, x: float, top: float, w: float, h: float, glow: bool = False, mark: float = 1, lean: float = 0) -> None:
    """노란 부적. 도장과 번개 획을 붉게 적었다. mark는 적힌 만큼"""
    q = lambda u, v: (x + u * w + lean * (v - 0.5), top + v * h)  # noqa: E731
    on = poly(f, [q(-1, 0), q(1, 0), q(1, 1), q(-1, 1)])
    f.fill(rim(on), P["fire"][2] if glow else P["brass"][0])
    f.fill(on, P["fire"][4] if glow else P["fire"][3])
    if not glow:
        f.fill(on & (f.X - x - lean * ((f.Y - top) / h - 0.5) > w * 0.62), P["brass"][2])
        f.fill(on & (f.X - x - lean * ((f.Y - top) / h - 0.5) < -w * 0.66), P["fire"][4])
    if w < 4:
        return
    red = [P["red"][1]] if not glow else [P["red"][2]]
    strokes = [[(-0.55, 0.12), (0.55, 0.12)], [(-0.55, 0.12), (-0.55, 0.3)], [(0.55, 0.12), (0.55, 0.3)], [(-0.2, 0.22), (0.2, 0.22)],
               [(0.3, 0.36), (-0.4, 0.58), (0.36, 0.6), (-0.3, 0.88)]]
    for i, st in enumerate(strokes):
        if (i + 1) / len(strokes) <= mark:
            f.put(np.where(on, line(f, [q(*s) for s in st], 1.15 if i < 4 else 1.5), -9), red, [0])


def favor() -> list[Fx]:
    W, H = 72, 100
    fs = [Fx(W, H) for _ in range(11)]
    CX, G = 35.5, 89.0  # 부적이 얼굴을 가리지 않게 머리 위에 자리를 둔다
    lit = [P["brass"][1], P["brass"][2], P["fire"][3], P["fire"][4], WHITE]

    def rays(f: Fx, cy: float, r0: float, r1: float, w: float, turn: float) -> None:
        v = np.maximum.reduce([line(f, [polar(CX, cy, r0, d + turn), polar(CX, cy, r1 * (1 if i % 2 else 0.76), d + turn)], spindle(w, 0.35)) for i, d in enumerate(range(0, 360, 30))])
        f.put(v, lit, T5)

    # 접힌 부적이 돌며 내려와 머리 위에서 펼쳐진다: (위 끝, 반너비, 길이, 기울기, 적힌 만큼)
    f = fs[0]
    f.put(np.maximum.reduce([line(f, [(CX, 13), polar(CX, 13, r, d)], lambda t: 3 * (1 - t) ** 0.8) for d, r in ((0, 13), (180, 13), (90, 12), (270, 10))]), lit, [0, 0.16, 0.32, 0.48, 0.64])
    paper(f, CX, 9, 6, 7, mark=0)
    paper(fs[1], CX, 6, 8, 17, lean=2, mark=0.4)
    rays(fs[2], 24, 14, 29, 2.4, 0)
    fs[2].cut(fs[2].Y < 2)
    paper(fs[2], CX, 9, 9, 30, mark=1)
    # 펼쳐진 부적에 번개 획이 달아오른다
    rays(fs[3], 24, 13, 32, 3.6, 12)
    fs[3].cut(fs[3].Y < 1)
    paper(fs[3], CX, 9, 9, 30, True)
    for s, seed in ((-1, 961), (1, 963)):
        f = fs[3]
        f.put(line(f, zigzag((CX + s * 9, 14), (CX + s * 27, 34), 4, 3.4, seed), lambda t: 1.9 * (1 - t) + 0.6), AMBER[1:], [0, 0.3, 0.5, 0.7])
    # 부적이 빛기둥으로 풀려 몸으로 쏟아진다
    beams(fs[4], CX, 20, G, 12, lit, [0.3, 0.44, 0.58, 0.72, 0.9], 966, 4)
    fray(fs[4], 967, 0.24, 5)
    paper(fs[4], CX, 14, 7.4, 20, True)
    # 빛의 고리가 몸을 훑고 내려가고 부적 조각이 함께 감긴다. 가운데를 비워 몸이 보이게 한다
    def shreds(f: Fx, t: int, back: bool) -> None:
        for i in range(6):
            a = radians(60 * i + 48 * t)
            x, y = CX + (17 + 3 * min(t, 2)) * cos(a), 26 + t * 16 + (i % 3) * 5 + 3 * sin(a)
            if (sin(a) < 0) != back or y > G - 3:
                continue
            on = poly(f, spin([(x + u, y + v) for u, v in ((-3.6, -1.8), (3.6, -1.8), (3.6, 1.8), (-3.6, 1.8))], (x, y), 36 * sin(i * 2.1 + t * 1.3)))
            f.fill(on, P["brass"][2] if back else P["fire"][3])
            f.fill(on & ~np.roll(on, 1, 0), P["fire"][4])
            if not back:
                f.fill(on & (np.abs(f.X - x) < 0.8), P["red"][1])

    for k, y, r in ((4, 36, 15), (5, 53, 22), (6, 71, 26)):
        f = fs[k]
        shreds(f, k - 4, True)
        arc_ring(f, CX, y, r, r * 0.24, 2.4, lit[:4], T5[:4], 180, 360)
        if k > 4:  # 고리가 지나온 자리에 끌리는 가는 빛살
            for i, d in enumerate(range(0, 360, 30)):
                x0, y0 = CX + r * cos(radians(d + 9)), y + r * 0.24 * sin(radians(d + 9))
                if abs(x0 - CX) > r * 0.45:
                    f.put(line(f, [(x0, y0), (x0, y0 - (17, 24, 13)[i % 3])], lambda t: 1.6 * (1 - t) + 0.3), lit[1:], [0, 0.3, 0.6, 0.85])
        arc_ring(f, CX, y, r, r * 0.24, 3, lit, T5, 0, 180)
        shreds(f, k - 4, False)
    # 발밑에 고이는 빛의 고리와 몸 둘레에 남는 잔번개
    for k, r in {4: 17, 7: 28, 8: 29, 9: 28}.items():
        f = fs[k]
        arc_ring(f, CX, G, r, r * 0.2, {4: 3, 7: 3.6, 8: 2.4, 9: 1.6}[k], lit if k < 8 else lit[:4], T5 if k < 8 else T5[:4])
        if k == 9:
            tear(f, 971, 5, 0.42, 4)
    for k, spots in {6: ((-24, 44, -20, 60),), 7: ((23, 34, 26, 52), (-20, 56, -26, 70)), 8: ((-25, 36, -21, 52), (22, 54, 27, 68)), 9: ((20, 36, 25, 48),)}.items():
        for i, (x0, y0, x1, y1) in enumerate(spots):
            fs[k].put(line(fs[k], zigzag((CX + x0, y0 + 10), (CX + x1, y1 + 10), 4, 3.2, 975 + k * 3 + i), 1.35), AMBER[1:], [0, 0.3, 0.45, 0.6])
    for k in range(1, 11):
        motes(fs[k], 981, k, 8 if k < 9 else 13, (5, 6, 65, G - 5), [lit[1:]], 4 if k < 9 else 2, -5 if k < 7 else 5)
    return fs


# ---------- 부적에서 튄 벼락 ----------

def smite() -> list[Fx]:
    W, H = 48, 104
    fs = [Fx(W, H) for _ in range(8)]
    CX, G = 23.5, 90.0
    main = bolt_path((CX + 1, 20), (CX, G), 3, 9, 1003)
    ramp = AMBER

    def scraps(f: Fx, k: int) -> None:
        """제 벼락에 찢겨 타는 부적"""
        for i, (d, v) in enumerate(((-150, 5), (-28, 5.4), (165, 3.6), (18, 4), (-95, 4.4))):
            t = k - 1.4
            x, y = polar(CX, 13, 3 + v * t, d)
            y += 0.7 * t * t
            s = 3.6 - 0.45 * k
            if s < 0.8 or not (s + 1 < x < W - s - 2 and s + 1 < y):
                continue
            on = poly(f, [polar(x, y, s * q, 40 * i + 38 * k + e) for e, q in ((20, 1), (105, 0.65), (200, 1), (285, 0.7))])
            f.fill(rim(on), P["fire"][1] if i % 2 else P["brass"][0])
            f.fill(on, P["fire"][3] if k < 5 else P["brass"][2])
            f.fill(on & (f.X + f.Y < x + y), P["fire"][4])

    # 부적이 먼저 번쩍이고 벼락이 튀어나온다
    paper(fs[0], CX, 4, 6.4, 20, True)
    strike(fs[0], [q for q in main if q[1] < 62], 3.4, ramp, seed=1005)
    for k, w in ((1, 5.8), (2, 4.6)):
        if k == 1:
            paper(fs[1], CX, 4, 6.4, 20, True, lean=-3)
        strike(fs[k], main, w, ramp, [(2, 13, 18), (3, -13, 20)] if k == 1 else [(2, 11, 15)], 1011, 0.7)
    splash_up(fs[1], CX, G - 1, 27, 5, [*AMBER[:3], AMBER[4], WHITE], 11)
    arc_ring(fs[2], CX, G, 15, 3.4, 2.4, [*AMBER[1:3], AMBER[4]], [0, 0.35, 0.7])
    splash_up(fs[2], CX, G - 1, 22, 4.4, [*AMBER[:3], AMBER[4], WHITE], 8)
    strike(fs[3], main, 3, ramp, seed=1011)
    tear(fs[3], 1015, 6, 0.3, 4)
    arc_ring(fs[3], CX, G, 18, 4, 2.2, [*AMBER[1:3], AMBER[4]], [0, 0.35, 0.7])
    strike(fs[4], main, 2.2, ramp[1:])
    tear(fs[4], 1017, 5, 0.52, 3)
    arc_ring(fs[4], CX, G, 20, 4.2, 1.5, AMBER[1:3], [0, 0.4])
    arc_ring(fs[5], CX, G, 20.5, 4.4, 1.2, AMBER[1:3], [0, 0.4])
    tear(fs[5], 1021, 5, 0.5, 3)
    for k in range(2, 7):
        scraps(fs[k], k)
    for k in range(1, 8):
        for i in range(7):
            t = k - 1 + 0.5 * (i % 2) + 0.4
            x, y = CX + (i - 3) * 1.9 * t, G - 4 - (7.4 + (i * 3) % 5) * t + 1.5 * t * t
            if 3 < x < W - 4 and 4 < y < G + 4:
                fs[k].spark(x, y, (3, 2, 1)[(i + k) % 3] if k < 5 else 1 + i % 2, ramp[1:])
    return fs


# ---------- 내보내기 ----------

EFFECTS: list[tuple[str, Callable[[], list[Fx]], int]] = [
    ("rout", rout, 20), ("phantom", phantom, 24), ("dragoneye", dragoneye, 12), ("favor", favor, 13), ("smite", smite, 18),
]


def build() -> tuple[Image.Image, dict[str, dict[str, int]], dict[str, list[int]]]:
    rows, meta, lost, y = [], {}, {}, 0
    for name, fn, fps in EFFECTS:
        frames = [f.out() for f in fn()]
        w, h = frames[0][0].size
        assert 8 <= len(frames) <= 12, f"프레임 수: {name} {len(frames)}"
        row = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
        for i, (im, _) in enumerate(frames):
            assert im.size == (w, h) and im.getbbox(), f"빈 프레임이거나 크기가 다름: {name} {i}"
            row.paste(im, (i * w, 0))
        rows.append(row)
        meta[name] = {"x": 0, "y": y, "w": w, "h": h, "frames": len(frames), "fps": fps}
        lost[name] = [n for _, n in frames]
        y += h
    im = Image.new("RGBA", (max(r.width for r in rows), y), (0, 0, 0, 0))
    for r, m in zip(rows, meta.values()):
        im.paste(r, (0, m["y"]))
    return im, meta, lost


def main() -> None:
    im, meta, lost = build()
    check_sheet(im, meta, lost)
    assert im.height <= 2048, f"휴대폰 텍스처 한도를 넘음: {im.size}"
    save(im, "fx19.png", meta)
    print(f"fx19.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
