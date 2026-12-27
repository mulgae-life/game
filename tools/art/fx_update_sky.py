"""하늘문 둘레 사냥터의 효과 애니메이션. 눈 벌판, 모래 언덕, 구름 바다의 열 → fx_update.py가 fx11.png로 묶는다

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 물건(눈덩이, 거울, 모래 공, 조개, 고래의 턱, 북, 별)에만 외곽선을 두른다. 눈보라, 입김, 비, 번개, 빛은 외곽선이 없다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, WHITE, Fx, Pt, bez, dense, noise, polar, spindle, ws  # noqa: E402
from fx_foes import frames, lay, n2, puff, rock, shade, strip, tube, turn  # noqa: E402
from fx_pass import loop, over  # noqa: E402
from fx_vale import fan  # noqa: E402
from pix import INK, PAL as P  # noqa: E402

SNOW = [P["night"][4], P["blue"][4], P["steel"][4], WHITE]
SLAB = [P["night"][3], P["night"][4], P["blue"][4], P["steel"][4], WHITE, WHITE]
RIME = [P["blue"][2], P["blue"][3], P["foxfire"][2], P["foxfire"][3], WHITE]
SAND = [P["dirt"][2], P["dirt"][3], P["dirt"][4], P["dirt"][5], P["paper"][3]]
SAND_PUFF = [P["dirt"][3], P["dirt"][4], P["dirt"][5], P["paper"][3]]
SAND_ROCK = [P["dirt"][1], P["dirt"][2], P["dirt"][3], P["dirt"][4], P["dirt"][5], P["paper"][3]]
GILT = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
HAZE = [P["fox"][2], P["fox"][3], P["glow"][0], WHITE]
WHALE = [P["night"][1], P["steel"][0], P["night"][3], P["steel"][1], P["night"][4]]
PLEAT = [P["ivory"][0], P["ivory"][1], P["ivory"][2], P["ivory"][3]]
STORM = [P["night"][1], P["night"][2], P["night"][3], P["night"][4]]
CLEAR = [P["night"][4], P["steel"][3], P["steel"][4], WHITE]
RAIN = [P["blue"][2], P["blue"][3], P["blue"][4], P["foxfire"][3]]
JOLT = [P["purple"][0], P["purple"][2], P["fire"][3], P["fire"][4], WHITE]
COMET = [P["blue"][1], P["blue"][2], P["blue"][3], P["foxfire"][3], WHITE]


# ---------- 도구 ----------

def heap(f: Fx, x0: float, x1: float, gy: float, high: float, peak: float, seed: int, ramp: Sequence[str], rough: float = 0.24,
         plump_: float = 1.15) -> None:
    """바닥에 쌓인 더미. peak는 마루의 자리(0~1), rough는 등성이가 울퉁불퉁한 정도, plump_가 작을수록 둥글고 불룩하다"""
    if high < 0.8:
        return
    x = f.X[0]
    t = np.clip((x - x0) / (x1 - x0), 0, 1)
    t = np.where(t < peak, t / peak / 2, 0.5 + (t - peak) / (1 - peak) / 2)
    base = high * np.sin(pi * t) ** plump_
    h = base * (1 - rough / 2 + rough * n2(seed, x / 7, x * 0) + rough * 0.5 * n2(seed + 1, x / 3, x * 0))
    d = np.gradient(base)  # 울퉁불퉁한 등성이의 기울기를 쓰면 세로줄이 선다
    up = gy - f.Y
    on = (up >= 0) & (up < h[None, :]) & (x[None, :] > x0) & (x[None, :] < x1)
    # 흘러내린 결은 비탈을 따라 옆으로 벌어진다
    lean = (f.X - x0 - (x1 - x0) * peak) * 0.32
    grain = n2(seed + 2, f.X / 8, (f.Y - np.abs(lean)) / 3.4) - 0.5
    lit = 0.16 + 0.42 * d[None, :] + 0.5 * up / max(high, 6) + 0.62 * grain
    shade(f, on, lit, ramp, [0.05 + 0.3 * i for i in range(len(ramp) - 1)])
    f.fill(on & ~np.roll(on, 1, 0) & (d[None, :] > -0.5), ramp[-1])


def streams(f: Fx, rows: Sequence[tuple[Pt, Pt, Pt, float]], ramp: Sequence[str], peak: float = 0.7) -> None:
    """휘어 부는 바람 결. (시작, 휘는 점, 끝, 굵기)"""
    for a, m, b, w in rows:
        p = bez(a, m, b, 90)
        f.put(tube(f, p, ws(90, spindle(w, peak))), ramp, [i / len(ramp) * 0.92 for i in range(len(ramp))])


def gust(f: Fx, x0: float, x1: float, y: float, r: float, w: float, phase: float, ramp: Sequence[str]) -> None:
    """옆으로 부는 바람 한 결. 앞머리가 위로 말린다. r은 말린 고리의 반지름"""
    p = [(x, y + 2.2 * sin(x / 13 + phase) * min(1, (x1 - x) / 14)) for x in np.linspace(x0, x1, 90)]
    p += [polar(x1, y - r, r * (1 - 0.62 * q), 90 - 400 * q) for q in np.linspace(0.01, 1, 80)]
    f.put(tube(f, p, ws(len(p), spindle(w, 0.42))), ramp, [0, 0.24, 0.46, 0.68])


def flake(f: Fx, x: float, y: float, r: float, deg: float = 0, ramp: Sequence[str] = RIME) -> None:
    """여섯 갈래 눈꽃. 갈래마다 곁가지가 둘 달린다"""
    k = Fx(f.w, f.h)
    on = np.zeros(f.X.shape, bool)
    for i in range(6):
        a = deg + 90 + 60 * i
        on |= tube(k, dense([(x, y), polar(x, y, r, a)], 0.3), [0.72] * 999) > 0
        if r > 7:  # 곁가지는 끝 쪽에만 둔다. 가운데가 비어야 눈꽃의 갈래가 보이고, 작은 눈꽃은 곁가지가 붙으면 바둑판으로 뭉친다
            b = polar(x, y, r * 0.58, a)
            for s in (-60, 60):
                on |= tube(k, dense([b, polar(*b, r * 0.4, a + s)], 0.3), [0.66] * 999) > 0
    k.fill(on, WHITE)
    k.fill(on & (f.X + f.Y > x + y + r * 0.7), ramp[3])
    lay(f, k, ramp[0])


def glint(f: Fx, x: float, y: float, r: float, ramp: Sequence[str]) -> None:
    """네 갈래로 반짝이는 빛"""
    fan(f, x, y, [(a, r) for a in (0, 90, 180, 270)], max(1.3, r * 0.26), ramp, r * 0.22)


# ---------- 눈사태 ----------

def avalanche() -> list[Fx]:
    n = 12
    fs = frames(112, 96, n)
    gy = 90
    slope = bez((9, 15), (44, 36), (100, 80), 201)
    # (꼬리, 머리, 머리의 굵기). 비탈을 타고 내려오는 동안
    runs = {0: (0.0, 0.1, 9), 1: (0.0, 0.34, 13), 2: (0.0, 0.62, 16), 3: (0.05, 0.9, 18), 4: (0.34, 0.96, 16)}
    # (왼쪽, 오른쪽, 높이, 마루). 바닥에 쌓인 뒤
    piles = {3: (52, 106, 20, 0.6), 4: (16, 109, 33, 0.52), 5: (7, 107, 38, 0.46), 6: (6, 106, 33, 0.46), 7: (7, 105, 26, 0.45), 8: (9, 102, 18, 0.45), 9: (13, 96, 11, 0.45), 10: (18, 88, 6, 0.45)}
    for k, f in enumerate(fs):
        if k in piles:
            x0, x1, h, peak = piles[k]
            heap(f, x0, x1, gy, h, peak, 1401, SNOW, 0.3, 0.72)
            if k > 4:  # 더미 위에 얹힌 뭉치. 매끈하면 산으로 보인다
                m = h / 38
                puff(f, [(x0 + (x1 - x0) * a, gy - h * b, c * (0.4 + 0.6 * m)) for a, b, c in ((0.1, 0.12, 6), (0.24, 0.5, 7), (0.42, 0.78, 8), (0.6, 0.72, 7), (0.78, 0.42, 7.5), (0.9, 0.12, 6), (0.5, 0.2, 6))], SNOW, 1402, 2.4)
        if k in runs:
            lo, hi, big = runs[k]
            p = slope[int(lo * 200) : int(hi * 200) + 1]
            m = len(p)
            r = np.random.default_rng(1405 + k)
            hx, hy = p[-1]
            for i, off in enumerate((-1.15, -0.72, 1.0)):  # 비탈을 따라 쓸려 내리는 바람 결
                a, b = p[0], p[int(0.86 * (m - 1))]
                if m > 60:
                    dx, dy = off * big * 0.62, -off * big * 0.86
                    streams(f, [((max(a[0] + dx, 3), max(a[1] - dy * 0.5, 4)), ((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 - dy * 0.9), (b[0] + dx, min(b[1] - dy, gy - 2)), 1.7)], SNOW, 0.6)
            # 몸통은 크고 작은 덩이가 층층이 겹쳐 구른다. 매끈한 띠로 그리면 통나무로 보인다
            ps = []
            count = max(5, int((hi - lo) * 26))
            r = np.random.default_rng(1408)
            for i in range(count):  # 줄을 맞추면 애벌레로 보여 자리와 크기를 흩는다
                q = 0.96 * (1 - ((i * 0.618 + 0.13 * k) % 1) ** 1.25)
                x, y = p[int(q * (m - 1))]
                w = big * (0.3 + 0.7 * q)
                off = r.uniform(-0.75, 0.75)
                z = w * (0.9 - 0.45 * abs(off)) * r.choice([0.5, 0.72, 0.95])
                xx, yy = x - off * w * 0.7, y + off * w * 0.85
                ps.append((max(xx, z * 1.3 + 2), min(max(yy, z * 1.3 + 2), gy - z), z))
            for a, d, z in ((-66, 0.86, 0.44), (-24, 1.0, 0.5), (18, 0.94, 0.46), (58, 0.84, 0.42), (96, 0.82, 0.34)):  # 앞머리
                x, y = polar(hx, hy, big * d, a + (k % 2) * 9)
                ps.append((min(x, 108 - big * z * 1.1 - 9 * abs(sin(radians(a)))), min(y, gy - big * z), big * z))
            ps.append((min(hx, 86), min(hy, gy - big * 0.7), big * 0.7))  # 앞머리 한가운데가 비면 고리로 보인다
            puff(f, ps, SNOW, 1406 + k, 2.4)
            for i, (a, d, s_) in enumerate(((-52, 1.55, 3.6), (-14, 1.62, 4.4), (24, 1.5, 3.4), (62, 1.5, 3.0), (-84, 1.5, 2.8))):  # 앞서 튀는 눈덩이
                x, y = polar(hx, hy, big * d + (k + i) % 3, a)
                z = s_ * (0.7 + big / 40)
                if 4 + z < x < 107 - z and 4 + z < y < gy - z:
                    rock(f, x, y, z, i * 40 + k * 35, 1420 + i, SLAB)
        if k == 0:  # 처마처럼 얹힌 눈이 갈라진다
            for x, y, s_ in ((32, 30, 2.8), (24, 37, 2.2)):
                rock(f, x, y, s_, 20 + x, 1431, SLAB)
        if k in (4, 5, 6):  # 바닥을 치고 양옆과 위로 솟는 눈보라
            t = k - 4
            ps = [(10 + 1 * t, gy - 8 - 3 * t, 6 - t), (18, gy - 15 - 5 * t, 5 - t), (101 - t, gy - 9 - 6 * t, 7.5 - t), (94, gy - 22 - 6 * t, 6 - t), (84, gy - 32 - 6 * t, 4.6 - t * 0.8), (103, gy - 27 - 7 * t, 3.4 - t * 0.6)]
            puff(f, ps, SNOW, 1440 + k, 2.4)
            for i, (x, y, vx, vy, s_) in enumerate(((80, 44, 5, -7, 4), (96, 50, 3, -5, 3.4), (22, 56, -5, -6, 3.4), (66, 36, 3, -9, 3))):
                xx, yy = x + vx * t, y + vy * t + 3.4 * t * t
                if yy < gy - 5 and 5 < xx < 106:
                    rock(f, xx, yy, s_, i * 50 + 40 * t, 1450 + i, SLAB)
        if 6 <= k:  # 바람이 더미를 깎아 오른쪽으로 말아 간다
            t = k - 6
            # 옆으로 부는 눈보라. 끝이 말린 긴 결 셋이 눈 뭉치를 싣고 간다. 짧게 토막 내면 조각구름이나 종이비행기로 보인다
            for i, (x, y, ln, w, rc, far, born) in enumerate(((-2, 57, 54, 3.4, 7, 78, 0), (36, 39, 46, 2.8, 5.5, 98, 1), (4, 74, 62, 3.2, 6.5, 95, 2))):
                s = t - born
                if s < 0:
                    continue
                z = (0.75, 1, 1, 0.85, 0.65, 0.45)[s]
                head = min(x + ln + 8 * s, far)
                tail = max(x + 12 * s, 5)
                if head - tail < 6:
                    continue
                yy = y - 0.8 * s
                gust(f, tail, head, yy, rc * (0.8 + 0.2 * z), w * z, i * 2.1 + s * 0.5, SNOW)
                q = tail + (head - tail) * 0.55
                puff(f, [(q, yy - 2, 3.4 * z), (q - 5.5, yy - 0.4, 2.5 * z), (q + 5, yy - 0.6, 2.5 * z)], SNOW, 1462 + i, 1.4)
    return fs


# ---------- 찬 입김 ----------

def frostbreath() -> list[Fx]:
    n = 11
    fs = frames(72, 48, n)
    cy = 24
    head = (15, 32, 48, 58, 61, 62, 62, 62, 62, 0, 0)
    tail = (0, 0, 0, 0, 0, 5, 18, 32, 45, 0, 0)
    # 눈꽃: (x, y, 크기, 맺히는 프레임, 기울기)
    blooms = [(37, 15, 9, 4, 0), (58, 28, 10, 5, 0), (35, 37, 7, 5, 0), (59, 9, 4, 5, 0), (22, 26, 4, 6, 0)]
    mist = [RIME[1], P["blue"][4], P["foxfire"][3], WHITE]
    for k, f in enumerate(fs):
        if head[k]:
            # 입에서 부채꼴로 벌어지며 밀려 나가는 김. 바깥으로 갈수록 결이 갈라진다
            r = np.hypot(f.X - 1, f.Y - cy)
            a = np.degrees(np.arctan2(f.Y - cy, f.X - 1)) + 3 * np.sin(r / 9 - k * 1.3)
            g = Fx(72, 48)
            for i, (deg, ln, w) in enumerate(((-19, 0.92, 7.4), (-6, 1.0, 8.2), (7, 0.99, 8.2), (19, 0.92, 7.4))):
                d = a - deg
                half = w * (0.62 + 0.38 * np.clip(1 - r / 40, 0, 1)) + 1.3 * np.sin(r / 6 - k * 1.7 + i * 2)  # 멀어질수록 혀 사이가 벌어져 몸이 비친다
                back = tail[k] + (4 * i % 7 if tail[k] else 0)
                if tail[k]:  # 끊긴 토막은 양 끝이 가늘어지며 스러진다. 뭉툭하면 종이 띠로 보인다
                    half = half * np.sqrt(np.clip((r - back) / 12, 0, 1)) * (np.sqrt(np.clip((head[k] * ln - r) / 14, 0, 1)) if k > 6 else 1)
                q = np.abs(d) / np.maximum(half, 0.5)
                wisp = n2(1471 + i, r / 13 - k * 0.7, d / 3.4) - 0.5
                on = (q < 1) & (r < head[k] * ln) & (r > back) & (f.X > 1)
                on &= (f.Y > 1) & (f.Y < 46)
                shade(g, on, 0.95 - 0.7 * q + 0.8 * wisp - 0.25 * (r / 62), [RIME[1], P["blue"][4], P["foxfire"][3], WHITE], [0.16, 0.42, 0.72])
            g.clean(10)
            over(f, g)
            if k < 7:  # 뭉게뭉게한 앞머리
                z = (0.35 + 0.65 * head[k] / 62) * (0.75 if k == 6 else 1)
                puff(f, [(1 + (head[k] - 3) * cos(radians(d)) * m, cy + (head[k] - 3) * sin(radians(d)) * m, s * z) for d, m, s in ((-18, 0.92, 4.4), (-22, 0.8, 3.2), (-12, 0.94, 3.6), (-6, 1.0, 5.0), (1, 0.93, 3.4), (7, 0.99, 4.8), (13, 0.93, 3.4), (17.4, 0.92, 4.1), (21, 0.8, 3.2))], mist, 1474 + k % 3, 2)
        for x, y, r, born, deg in blooms:
            t = k - born
            if t < 0 or (k == 10 and r < 5):
                continue
            z = (0.55, 1, 1, 1, 1, 0.9, 0.7, 0.5)[min(t, 7)] if k < 9 else (0.8, 0.55)[k - 9]
            dx, dy = max(0, k - 6) * 1.2, max(0, k - 6) * 1.0
            rr = round(r * z)
            flake(f, min(round(x + dx), 69 - rr), min(round(y + dy), 46 - rr), rr, deg)
            if t == 0:
                glint(f, x, y, r * 0.9, RIME[2:])
    return fs


# ---------- 배썰매 ----------

def bellyslide() -> list[Fx]:
    n = 10
    fs = frames(80, 40, n)
    cy = 23
    # (꼬리 x, 머리 x)
    keys = [(3, 19), (3, 42), (4, 63), (6, 75), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0)]
    # 날개가 갈라져 나간 뒤: (꼬리 자리, 코 자리, 굵기, 벌어진 정도)
    parted = {4: (0.96, 0.1, 1.0, 1.0), 5: (0.9, 0.17, 0.92, 1.1), 6: (0.8, 0.22, 0.8, 1.18), 7: (0.68, 0.24, 0.66, 1.24), 8: (0.56, 0.25, 0.5, 1.28), 9: (0.45, 0.26, 0.36, 1.3)}
    for k, f in enumerate(fs):
        lo, hi = keys[k]
        # 미끄러진 자국 두 줄
        a, b = ((3, 14), (3, 36), (3, 58), (4, 70), (6, 72), (12, 73), (20, 73), (32, 72), (44, 70), (56, 68))[k]
        for dy in (-3.4, 3.4):
            p = dense([(a, cy + dy), (b, cy + dy)])
            f.put(tube(f, p, ws(len(p), spindle(1.6 if k < 8 else 1.2, 0.5))), [P["blue"][3], P["blue"][4], WHITE], [0, 0.36, 0.7])
        if hi:
            ln = hi - lo
            for side, high in ((-1, 14.5), (1, 11.5)):  # 양옆으로 갈라져 물러나는 눈의 날개. 물살을 가르는 배의 자국과 같은 꼴이다
                g = Fx(80, 40)
                grow = min(1, ln / 42)
                a = (hi - 2, cy + side * 1.5)
                e = (max(lo + 1, 5), cy + side * high * (0.45 + 0.55 * grow))
                p = bez(a, (hi - ln * 0.36, e[1]), e, 121)
                w = 4.6 * (0.55 + 0.45 * grow)
                inner = [(x - 1, cy + (y - cy) * 0.62) for x, y in p[8:92]]  # 안쪽에서 따라붙는 얇은 결
                g.put(tube(g, inner, ws(len(inner), spindle(1.8, 0.4))), SNOW, [0, 0.3, 0.55, 0.8])
                g.put(tube(g, p, ws(121, spindle(w, 0.42))), SNOW, [0, 0.2, 0.42, 0.62])
                # 날개 위에 이는 눈보라. 뒤로 갈수록 뭉게뭉게 커진다
                r = np.random.default_rng(1483 + side)
                ps = []
                for i, t in enumerate(np.linspace(0.16, 0.95, 4 + int(ln / 9))):
                    x, y = p[int(t * 120)]
                    z = w * (0.42 + 0.5 * sin(pi * min(1, t * 1.15)) ** 0.8) * (0.72 if (i + k) % 2 else 1.0)
                    y = y + side * z * r.uniform(0.0, 0.5)
                    ps.append((max(x - (k + i) % 3, z * 1.25 + 2), min(max(y, z * 1.25 + 2), 38 - z * 1.25), z))
                puff(g, ps, SNOW, 1484 + k, 1.8)
                g.clean(8)
                over(f, g)
            # 앞에서 밀려 솟는 눈
            puff(f, [(hi - 6, cy - 3.6, 3.0), (hi - 6, cy + 3.4, 2.8), (hi - 4, cy, 3.6)], SNOW, 1480 + k, 1.6)
            for i, (d, a) in enumerate(((13, -44), (16, -70), (13, 48), (17, 74))):  # 앞으로 튀는 눈
                x, y = polar(hi - 11, cy, d + (k + i) % 3, a)
                if x < 75 and 4 < y < 36:
                    puff(f, [(x, y, 1.9), (x - 1.8, y + 1, 1.3)], SNOW, 1488 + i, 1)
        if k in parted:  # 배썰매는 지나갔고 두 날개만 위아래로 벌어지며 가늘어진다
            back, nose, z, far = parted[k]
            for side, high in ((-1, 14.5), (1, 11.5)):
                p = bez((74, cy + side * 1.5 * far), (48, cy + side * high * far * 0.94), (6, cy + side * high), 201)
                p = [(min(x + 1.5 * (k - 4), 76), y + side * 12 * (far - 1) * (1 - abs(i / 100 - 1))) for i, (x, y) in enumerate(p)]
                p = [(x, min(max(y, 5), 35)) for x, y in p][int(nose * 200) : int(back * 200) + 1]
                m = len(p)
                f.put(tube(f, p, ws(m, spindle(4.4 * z, 0.4))), SNOW, [0, 0.2, 0.42, 0.62])
                ps = []
                for i, t in enumerate(np.linspace(0.12, 0.86, max(3, round(7 * (back - nose) / 0.86)))):
                    x, y = p[int(t * (m - 1))]
                    r = 4.6 * z * (0.45 + 0.5 * sin(pi * t)) * (0.74 if i % 2 else 1)
                    ps.append((max(x, r * 1.25 + 2), min(max(y + side * r * 0.3, r * 1.25 + 2), 38 - r * 1.25), r))
                puff(f, ps, SNOW, 1484 + side, 1.6)
    return fs


# ---------- 거울 둘 ----------

def mirror(f: Fx, x: float, y: float, face: float, deg: float, side: int, r: float = 10) -> None:
    """금테 두른 손거울. side는 거울이 보는 쪽(1 오른쪽), face는 보이는 폭 비율"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    a = max(face, 0.2)
    grip = (np.abs(u) < 1.7) & (v > r - 1) & (v < r + 10)
    knob = np.hypot(u, v - r - 10) < 2.6
    k.fill(grip | knob, GILT[1])
    k.fill((grip | knob) & (u < 0), GILT[2])
    back = np.hypot((u + side * 2.4) / (r * a), v / r) < 1  # 옆으로 돌수록 두께가 보인다
    k.fill(back, GILT[0])
    e = np.hypot(u / (r * a), v / r)
    k.fill(e < 1, GILT[2])
    k.fill((e < 1) & (u + v < -r * 0.3), GILT[4])
    k.fill((e < 1) & (u + v > r * 0.6), GILT[1])
    g = np.hypot(u / max(r * a - 2.2, 0.8), v / (r - 2.2)) < 1
    k.fill(g, P["steel"][3])
    k.fill(g & (v > r * 0.2), P["steel"][2])
    band = u / a + v
    k.fill(g & (band > -r * 0.75) & (band < -r * 0.1), WHITE)
    k.fill(g & (band > r * 0.25) & (band < r * 0.5), P["steel"][4])
    lay(f, k)


def ripple_rows(f: Fx, g: Fx, k: int, amp: float, skip: int) -> None:
    """g를 줄마다 물결치게 밀고 한 줄씩 비워 얹는다. 신기루가 비쳐 보이는 꼴이다"""
    out = Fx(f.w, f.h)
    for j in range(g.a.shape[0]):
        if j % 3 < skip:
            continue
        out.a[j] = np.roll(g.a[j], int(round(amp * sin(j / 2.6 + k * 1.4))), 0)
    over(f, out)


def mirrorflash() -> list[Fx]:
    n = 11
    fs = frames(64, 56, n)
    cx, cy = 32, 25
    # (가운데에서 떨어진 거리, 보이는 폭, 기울기)
    keys = [(19, 0.95, 14), (16, 0.72, 8), (5.2, 0.32, 0), (5.6, 0.3, 0), (10, 0.5, -8), (15, 0.75, -14), (17.5, 0.9, -16), (18.5, 0.9, -16), (19, 0.9, -16)]
    for k, f in enumerate(fs):
        if k == 3:
            fan(f, cx, cy, [(a, (27, 24)[a % 180 == 90] if a % 90 == 0 else 21) for a in range(0, 360, 45)] + [(a, 15) for a in range(22, 360, 45)], 6, FIRE[3:], 9)
        if k == 4:
            fan(f, cx, cy, [(a, 25 if a % 90 == 0 else 17) for a in range(0, 360, 45)], 4.4, FIRE[3:], 5)
        if 4 <= k:  # 아지랑이. 나란한 네 가닥이 같은 박자로 일렁이며 오른다
            t = k - 4
            for i, (dx, w, top, low) in enumerate(((-21, 2.4, 13, 47), (-7.4, 3.0, 3, 52), (7, 3.0, 5, 53), (20.6, 2.4, 11, 45))):
                if i in (0, 3) and t < 4:  # 거울이 있는 동안은 가운데 둘만 둔다
                    continue
                w = w * (0.7, 1, 1.1, 1.1, 1.0, 0.85, 0.7)[t]
                top, low = top + (12, 4, 0, 0, 0, 0, 0)[t], low - (4, 0, 0, 3, 8, 15, 24)[t]
                p = [(cx + dx + 2.9 * sin((y + t * 4.6) / 4.6 + 0.5 * i), y) for y in np.linspace(top, low, 110)]
                f.put(tube(f, p, ws(110, spindle(w, 0.5))), HAZE, [0, 0.3, 0.5, 0.72])
        if k < len(keys):
            d, face, deg = keys[k]
            g = Fx(64, 56)
            mirror(g, cx - d, cy, face, -deg, 1)
            mirror(g, cx + d, cy, face, deg, -1)
            if k < 6:
                over(f, g)
            else:  # 거울도 신기루였다. 줄줄이 비며 일렁이다 사라진다
                ripple_rows(f, g, k, (1.0, 1.4, 1.6)[k - 6], (1, 1, 2)[k - 6])
        if k == 2:
            fan(f, cx, cy, [(a, 13) for a in (-90, 90, -60, -120, 60, 120)], 2.6, FIRE[3:], 0, 0.5)
        if k == 0:
            glint(f, cx - 23, 20, 5, FIRE[4:])
        if k == 1:
            glint(f, cx + 19, 19, 5, FIRE[4:])
    return fs


# ---------- 모래 공 ----------

SHELLS: dict[str, tuple[list[str], dict[str, str]]] = {
    "fan": ([
        "..wpw..",
        ".pwpwp.",
        "wpwpwpw",
        "rpwpwpr",
        ".rprpr.",
        "..rrr..",
    ], {"w": WHITE, "p": P["rose"][2], "r": P["rose"][1]}),
    "star": ([
        "...o...",
        "...y...",
        "ooyyyoo",
        ".oyyyr.",
        "..yor..",
        ".oo.rr.",
        ".o...r.",
    ], {"y": P["fire"][3], "o": P["fire"][2], "r": P["fire"][1]}),
    "horn": ([
        "ww.....",
        "wbww...",
        ".wbwww.",
        "..wbwwb",
        "...bbb.",
    ], {"w": P["ivory"][3], "b": P["fox"][2]}),
}


def shell(f: Fx, kind: str, x: float, y: float) -> None:
    rows, dye = SHELLS[kind]
    k = Fx(f.w, f.h)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in dye:
                k.px(round(x) + i - 3, round(y) + j - len(rows) // 2, dye[ch])
    lay(f, k)


def ball(f: Fx, x: float, y: float, r: float, roll: float, flat: float = 1.0) -> None:
    """조개가 박힌 모래 공. roll만큼 굴러 무늬와 조개가 함께 돈다"""
    k = Fx(f.w, f.h)
    dx, dy = (f.X - x) / (r * flat), (f.Y - y) / (r / flat)
    d2 = dx * dx + dy * dy
    on = d2 < 1
    u, v = turn(k, x, y, roll)
    z = np.sqrt(np.maximum(1 - d2, 0))
    grain = n2(1501, u / 3.2, v / 3.2) - 0.5
    seam = np.abs(np.sin((v + 2.2 * np.sin(u / 4)) / 3.1)) < 0.2  # 굴러다니며 감긴 모래 결
    lit = -(0.5 * dx + 0.62 * dy) + 0.5 * z + grain * 0.45 - seam * 0.22
    shade(k, on, lit, SAND, [-0.12, 0.2, 0.55, 0.92])
    lay(f, k)
    for kind, a, d in (("fan", 20, 0.55), ("star", 140, 0.52), ("horn", 255, 0.6)):
        shell(f, kind, *polar(x, y, r * d, a + roll))


def sandball() -> list[Fx]:
    n = 11
    fs = frames(80, 64, n)
    gy = 58
    keys = [(17, 12, 0, 1), (21, 14, 60, 1), (26, 15.5, 130, 1), (30, 16, 190, 0.9)]
    g = np.random.default_rng(1510)
    chunks = [(37 + g.uniform(-9, 9), 42 + g.uniform(-9, 9), g.uniform(3.2, 6.2)) for _ in range(9)]
    for k, f in enumerate(fs):
        if k < 4:
            x, r, roll, flat = keys[k]
            if k:  # 굴러온 자국과 튀는 모래
                puff(f, [(max(x - r - 1, 5), gy - 3, 3.4), (max(x - r - 6, 5), gy - 2, 2.6), (x - r + 4, gy - 2, 2.8)][: 1 + k], SAND_PUFF, 1511 + k, 1.6)
            if k == 3:
                fan(f, x + r - 2, gy - r, [(a, d) for a, d in ((-75, 21), (-45, 24), (-15, 27), (15, 27), (45, 23), (75, 19))], 5, FIRE[2:], 0, 0.25)
            ball(f, x, gy - r / flat, r, roll, flat)
        else:
            t = k - 4
            # 부서진 모래가 흘러내려 쌓인다
            h, x0, x1 = ((9, 22, 60), (13, 14, 68), (15, 9, 72), (12, 7, 74), (9, 7, 74), (6, 10, 71), (3.4, 16, 66))[t]
            heap(f, x0, x1, gy, h, 0.52, 1512, SAND_PUFF)
            if t < 3:
                z = (1.0, 0.8, 0.5)[t]
                puff(f, [(39 + dx * (1 + 0.45 * t), 40 + dy * (1 + 0.4 * t) + 4 * t, r * z) for dx, dy, r in ((-10, -6, 6), (9, -8, 6.5), (0, 3, 7), (-13, 7, 5), (14, 6, 5.4), (0, -14, 5))], SAND_PUFF, 1513 + t, 2.4)
            for i, (x, y, s) in enumerate(chunks):  # 덩어리째 튀는 조각
                vx, vy = (x - 35) * 0.42 + 0.8, (y - 48) * 0.45 - 2.6
                xx, yy = x + vx * (t + 1), y + vy * (t + 1) + 1.5 * (t + 1) ** 2
                s = s * (1 - 0.13 * t)
                if yy < gy - s and 4 + s < xx < 76 - s and yy > 4 + s and t < 5:
                    rock(f, xx, yy, s, i * 40 + t * 40, 1520 + i, SAND_ROCK)
            for i, (kind, vx, vy, rest) in enumerate((("fan", 5.2, -9, 64), ("star", -5.4, -8, 17), ("horn", 0.8, -11.5, 42))):
                xx = 38 + vx * (t + 1) if t < 4 else rest
                yy = 38 + vy * (t + 1) + 2.5 * (t + 1) ** 2
                floor = gy - (4 if t < 5 else 3 if t < 6 else 1) - (h * 0.6 if i == 2 else 1)
                xx = xx if yy < floor else rest
                shell(f, kind, min(max(xx, 6), 74), min(max(yy, 6), floor))
            if t >= 5:  # 조개도 모래에 묻혀 간다
                heap(f, 10 + 2 * t, 26 + t, gy, 11 - t, 0.5, 1514, SAND_PUFF)
                heap(f, 55, 72 - t, gy, 11 - t, 0.5, 1515, SAND_PUFF)
                heap(f, 32, 53, gy, 14 - t * 1.2, 0.5, 1516, SAND_PUFF)
        f.cut(f.Y > gy + 1)
    return fs


# ---------- 모래 고래 ----------

def pit(f: Fx, cx: float, gy: float, rx: float, deep: float, phase: float) -> None:
    """모래가 둥글게 꺼진 자리. 안으로 갈수록 어둡고, 흘러드는 결이 감긴다"""
    ry = rx * 0.25
    d = np.hypot((f.X - cx) / rx, (f.Y - gy) / ry)
    a = np.arctan2((f.Y - gy) / ry, (f.X - cx) / rx)
    on = d < 1
    swirl = ((a / (2 * pi) * 4 + d * 1.1 + phase) % 1) < 0.4
    v = d - 0.2 + 0.36 * swirl - 0.1 * np.sin(a)  # 뒤쪽 벽이 빛을 더 받는다
    shade(f, on, v + (1 - deep) * 0.5, [P["dirt"][0], P["dirt"][1], P["dirt"][2], P["dirt"][3], P["dirt"][4]], [0.42, 0.6, 0.78, 0.96])
    f.fill(d < 0.34 * deep, INK)
    f.fill(on & (d > 1 - 1.7 / rx) & (np.sin(a) < 0.2), SAND[3])
    f.fill(on & (d > 1 - 2.2 / rx) & (np.sin(a) >= 0.2), SAND[4])


def jaws(f: Fx, cx: float, gy: float, high: float, shut: float, wide: float = 1.0) -> None:
    """모래에서 곧게 솟는 고래의 입. 왼쪽이 등 쪽 턱, 오른쪽이 주름진 배 쪽 턱이다. shut이 1이면 다물었다"""
    t = (gy - f.Y) / high
    tc = np.clip(t, 0, 1)
    dome = 23 * np.sqrt(np.clip(1 - tc**2.6, 0, 1)) + 0.4
    flare = 21 + 13 * tc**0.9 - 3 * tc**6
    out = ((1 - shut) * flare + shut * dome) * wide
    thick = 3 + 10 * np.sqrt(np.clip(1 - tc**2, 0, 1))
    # 반쯤 다물었을 때 끝이 뭉툭하면 책 두 권으로 보인다. 끝은 늘 가늘게 둔다
    inn = np.maximum(out - ((1 - shut) * thick + shut * dome) * wide, 0)
    x = f.X - cx
    d = np.abs(x)
    ok = (t >= 0) & (t < 1)
    half = ok & (d >= inn) & (d < out)
    q = (d - inn) / np.maximum(out - inn, 1)
    if shut < 0.9:  # 입 안. 바닥에만 혀가 보여 선 몸을 가리지 않는다
        g = Fx(f.w, f.h)
        cave = ok & (d < inn + 1) & (f.Y > gy - high * 0.2 + 3 * np.cos(x / 5))
        shade(g, cave, 0.5 - x / 40 - tc, [P["red"][0], P["red"][1], P["rose"][1]], [0.2, 0.5])
        lay(f, g)
    g = Fx(f.w, f.h)
    left = half & (x < 0)
    shade(g, left, q * 0.9 + tc * 0.35 + (noise(f, 1541, 5) - 0.5) * 0.3, WHALE, [0.22, 0.5, 0.86, 1.05])
    right = half & (x >= 0)
    fold = (q * 5.2) % 1
    shade(g, right, 1.0 - q * 0.55 - (fold < 0.3) * 0.7, PLEAT, [0.2, 0.44, 0.72])
    lip = half & (q < 0.24) & (shut < 0.9)
    g.fill(lip & (x >= 0), P["rose"][1])
    if shut < 0.9:  # 등 쪽 턱 안에 늘어선 수염
        comb = ok & (x < 0) & (d < inn + 1) & (d > inn - 5 * (1 - tc)) & (t > 0.16) & (t < 0.94)
        g.fill(comb, P["ivory"][3])
        g.fill(comb & (np.floor(f.Y + d * 0.5) % 3 == 0), P["ivory"][1])
    if shut >= 0.9:
        seam = ok & (np.abs(x - 1.5 * np.sin(tc * 4)) < 0.8)
        g.fill(seam, INK)
    lay(f, g)
    ey, ex = gy - high * 0.36, cx - ((1 - shut) * 21.2 + shut * 14) * wide
    if high > 26:  # 순한 눈
        f.fill(np.hypot(f.X - ex, f.Y - ey) < 2.6, INK)
        f.fill(np.hypot(f.X - ex, f.Y - ey + 0.2) < 1.7, P["ivory"][3])
        f.fill(np.hypot(f.X - ex - 0.6, f.Y - ey) < 1.1, INK)


def sandgulp() -> list[Fx]:
    n = 12
    fs = frames(96, 88, n)
    cx, gy = 48, 76
    hole = [(16, 0.2), (26, 0.65), (34, 1.0), (37, 1.0), (39, 1.0), (39, 1.0), (38, 1.0), (36, 1.0), (35, 0.9), (32, 0.6), (0, 0), (0, 0)]
    # (솟은 높이, 다문 정도)
    mouths = {3: (34, 0.0), 4: (60, 0.0), 5: (66, 0.0), 6: (65, 0.55), 7: (56, 1.0), 8: (38, 1.0), 9: (19, 1.0)}
    for k, f in enumerate(fs):
        rx, deep = hole[k]
        if rx:
            pit(f, cx, gy, rx, deep, k * 0.27)
        if k in mouths:
            high, shut = mouths[k]
            floor = gy + 6
            g = Fx(96, 88)
            jaws(g, cx, floor, high + 6, shut, 0.86 if k in (3, 9) else 1.0)
            g.cut(f.Y > gy + 3)
            over(f, g)
            if k == 7:  # 텁 하고 다문다
                fan(f, cx, gy - high, [(a, r) for a, r in ((-90, 12), (-50, 15), (-130, 15), (-15, 17), (-165, 17))], 3.4, FIRE[3:], 0, 0.4)
            m = {3: 1.0, 4: 1.15, 5: 0.9, 6: 0.85, 7: 0.9, 8: 1.05, 9: 1.2}[k]
            ps = [(cx + d * (0.8 + 0.2 * m), gy + 10.4 - 5 * m - h * m, r * m) for d, h, r in ((-36, 2, 4), (-28, 5, 5), (-19, 2, 4.8), (-10, 0.6, 4.6), (0, 0.4, 4.8), (10, 0.6, 4.6), (18, 2, 4.8), (26, 5, 5.2), (35, 2, 4.2))]
            puff(f, ps, SAND_PUFF, 1550 + k % 2, 2.4)
            for i, (dx, top, ln) in enumerate(((-30, 0.62, 17), (31, 0.7, 19), (-24, 0.98, 12), (27, 1.0, 14))):  # 턱에서 흘러내리는 모래
                if k in (4, 5, 6) and (i + k) % 4:
                    x = cx + dx * (1 - shut * 0.5)
                    y = gy - high * top + (k - 4) * 9
                    p = dense([(x, y), (x + np.sign(dx) * 2, y + ln)])
                    f.put(tube(f, p, ws(len(p), spindle(1.9, 0.3))), SAND[2:], [0, 0.4, 0.7])
        if k in (3, 4, 9):  # 솟구치며 튀는 모래 덩이
            for i, (a, d, s) in enumerate(((-158, 37, 3.4), (-134, 40, 2.8), (-46, 40, 3.0), (-20, 38, 3.6), (-112, 36, 2.6), (-68, 37, 2.6))):
                x, y = polar(cx, gy - 2, d * (1 if k != 9 else 0.9), a)
                rock(f, x, y, s, i * 50 + k * 30, 1560 + i, SAND_ROCK)
        if k == 2:  # 가장자리에서 굴러 떨어진다
            for i, a in enumerate((200, 250, 320, 20)):
                rock(f, *polar(cx, gy, 25, a, 0.25), 2.4, i * 50, 1570 + i, SAND_ROCK)
        if k == 10:
            heap(f, cx - 36, cx + 36, gy + 5, 13, 0.5, 1580, SAND_PUFF)
            puff(f, [(cx + d, gy + 3 - h, r) for d, h, r in ((-32, 6, 3.6), (31, 7, 3.8), (-24, 14, 2.6), (23, 16, 2.8))], SAND_PUFF, 1581, 2)
        if k == 11:
            for x0, x1, h in ((18, 42, 4.5), (38, 64, 6), (62, 82, 3.6)):
                heap(f, x0, x1, gy + 5, h, 0.45, 1582, SAND_PUFF)
    return fs


# ---------- 먹구름 ----------

def raincloud() -> list[Fx]:
    n = 11
    fs = frames(80, 72, n)
    gy = 67
    # 납작하고 넓게 깔린다. 두꺼우면 비 맞는 얼굴을 가린다
    lumps = [(-22, 3, 5.6), (21, 3, 6.0), (-13, -1, 7.0), (13, -1.5, 7.4), (0, -2, 8.0), (-6, 4, 5.8), (7, 4, 5.8), (-30, 5, 3.6), (30, 5, 3.8)]
    keys = [(20, 0.5), (30, 0.78), (37, 0.95), (40, 1), (40, 1.03), (40, 1), (40, 1.03), (40, 1), (40, 1), (40, 1), (40, 1)]
    g = np.random.default_rng(1601)
    drops = [(6 + 62 * ((i * 0.618) % 1), g.uniform(0, 1), g.uniform(10, 16)) for i in range(22)]
    for k, f in enumerate(fs):
        cx, z = keys[k]
        if 3 <= k <= 9:  # 비스듬히 쏟아지는 굵은 비
            for i, (x0, ph, ln) in enumerate(drops):
                if k in (3, 8) and i % 2 or k == 9 and i % 4:
                    continue
                q = (ph + k * 0.37) % 1
                y = 18 + (gy - 18) * q
                top = max(y - ln, 15)
                if k == 3:
                    y = min(y, 48)
                if k == 9:
                    top = max(top, 40)
                if y - top < 4:
                    continue
                x = x0 + 0.26 * (y - 24)
                p = dense([(x, y), (x - 0.26 * (y - top), top)])
                if x < 76:
                    f.put(tube(f, p, ws(len(p), lambda t: 1.75 * (1 - t) ** 0.6 + 0.2)), RAIN, [0, 0.2, 0.42, 0.66])
            for i, (x0, ph, ln) in enumerate(drops):  # 바닥에서 튀는 물
                q = (ph + k * 0.37) % 1
                x = x0 + 0.26 * (gy - 24)
                if k > 3 and q < 0.36 and 8 < x < 72 and (k < 8 or i % 2):
                    s = 2.4 if q < 0.18 else 4.0
                    if i % 2:  # 납작한 고리가 번지고 그 위로 방울이 튄다
                        loop(f, x, gy - 1 - i % 3, s, s * 0.36, 0.9, RAIN[1:], [0, 0.3, 0.6])
                        f.spark(x + (2 if i % 4 == 1 else -3), gy - 5 - s, 2, RAIN[1:])
        ramp = STORM if k < 8 else [P["night"][3], P["night"][4], P["steel"][3], P["steel"][4]] if k == 8 else CLEAR
        ps = []
        for i, (dx, dy, r) in enumerate(lumps):
            part = k == 9  # 가장자리부터 낱낱이 떨어진다
            r = r * z * (0.76 if part else 1) * (1 + 0.05 * sin(k * 2 + i))
            x = cx + dx * z * (1 + 0.06 * part)
            ps.append((min(max(x, r * 1.25 + 1), 79 - r * 1.25), 13 + dy * z - part, r))
        if k == 10:  # 둘로 갈라진 엷은 구름
            ps = [(cx + dx, 11 + dy, r) for dx, dy, r in ((-27, 1, 2.6), (-22, -0.6, 4.0), (-16, 0.6, 3.2), (-11, 1.6, 2.0), (13, 2.4, 2.2), (18, 0.8, 3.6), (24, 1.8, 2.8))]
        puff(f, ps, ramp, 1605, 2.4)
    return fs


# ---------- 북과 벼락 ----------

def drum(f: Fx, x: float, y: float, r: float, hit: float = 0) -> None:
    """붉은 테에 놋못을 박은 북. hit만큼 가죽이 눌려 울린다"""
    k = Fx(f.w, f.h)
    d = np.hypot(f.X - x, f.Y - y)
    body = np.hypot((f.X - x) / (r + 0.5), (f.Y - y - r * 0.24) / r) < 1
    k.fill(body, P["lacquer"][1])
    on = d < r
    k.fill(on, P["red"][1])
    k.fill(on & (f.X + f.Y < x + y - r * 0.2), P["red"][2])
    hide = d < r * 0.74
    shade(k, hide, -(f.X - x + f.Y - y) / r, [P["paper"][1], P["paper"][2], P["paper"][3]], [-0.7, 0.1])
    if r > 7:
        k.fill(np.abs(d - r * (0.36 + 0.12 * hit)) < 0.6, P["paper"][0] if not hit else WHITE)
        k.fill(d < r * 0.18, P["red"][2])
        for i in range(10):
            k.px(*polar(x, y, r * 0.88, i * 36 + 18), P["brass"][3])
    lay(f, k)


def stick(f: Fx, tip: Pt, deg: float, ln: float = 15) -> None:
    k = Fx(f.w, f.h)
    p = dense([tip, polar(*tip, ln, deg)])
    on, _, _, lit = strip(k, p, [1.2] * len(p))
    shade(k, on, lit, [P["dirt"][1], P["dirt"][3], P["dirt"][5]], [0, 0.6])
    e = np.hypot(f.X - tip[0], f.Y - tip[1])
    k.fill(e < 2.6, P["red"][1])
    k.fill(np.hypot(f.X - tip[0] + 0.6, f.Y - tip[1] + 0.6) < 1.5, P["red"][3])
    lay(f, k)


def bolt(f: Fx, pts: Sequence[Pt], w: float, ramp: Sequence[str], lo: float = 0, hi: float = 1) -> None:
    """위가 굵고 끝이 송곳처럼 가는 벼락 한 줄기"""
    p = dense(pts, 0.4)
    m = len(p)
    p, a = p[int(lo * m) : max(int(hi * m), 2)], ws(m, lambda t: w * (1 - 0.86 * t**1.3))[int(lo * m) : max(int(hi * m), 2)]
    f.put(tube(f, p, a), ramp, [0, 0.2, 0.36, 0.52, 0.7])


def drumbolt() -> list[Fx]:
    n = 11
    fs = frames(64, 88, n)
    cx, dy, gy = 32, 20, 83
    path = [(33, 30), (21, 48), (35, 50), (24, 66), (34, 67), (31, gy)]
    beats = (1, 3, 5)
    for k, f in enumerate(fs):
        for b in beats:  # 북소리 고리
            t = k - b
            if 0 <= t < 5:
                rx, ry, w = ((17, 13, 2.4), (22, 15, 2.2), (26, 16.5, 1.9), (28.5, 17.4, 1.6), (29.5, 17.6, 1.3))[t]
                spans = [(0, 360)] if t < 2 else [(-52, 52), (128, 232)] if t < 4 else [(-34, 34), (146, 214)]
                for a0, a1 in spans:
                    m = 90
                    p = [polar(cx, dy, rx, a, ry / rx) for a in np.linspace(a0, a1, m)]
                    f.put(tube(f, p, [w] * m if t < 2 else ws(m, spindle(w + 0.4, 0.5))), GILT[1:], [0, 0.26, 0.5, 0.74])
        if k in (4, 5, 6, 7):
            if k < 7:  # 바닥에 꽂혀 갈라지는 빛
                r = (15, 24, 19)[k - 4]
                fan(f, 31, gy, [(a, r * q) for a, q in ((-172, 1), (-8, 1), (-150, 0.85), (-30, 0.85), (-122, 0.7), (-58, 0.7))], 4.6, JOLT[1:], 3)
            if k == 5:
                for a, m_, e in (((22, 48), (14, 52), (9, 61)), ((34, 50), (43, 54), (47, 64)), ((25, 66), (18, 68), (14, 76))):
                    bolt(f, [a, m_, e], 2.4, JOLT)
            bolt(f, path, (5.2, 7.0, 5.4, 3.4)[k - 4], JOLT)
        if k == 3:
            bolt(f, path, 5.4, JOLT, 0, 0.55)
        if k == 8:  # 토막 나 스러진다
            for lo, hi in ((0.04, 0.2), (0.3, 0.46), (0.56, 0.7), (0.8, 0.94)):
                bolt(f, path, 3.4, JOLT, lo, hi)
        if k == 9:
            for lo, hi in ((0.34, 0.42), (0.62, 0.7), (0.86, 0.96)):
                bolt(f, path, 2.8, JOLT[1:], lo, hi)
        if 6 <= k:  # 그을린 자리에 퍼지는 고리
            t = k - 6
            r = (15, 20, 24, 26, 27)[t]
            for a0, a1 in ((0, 360),) if t < 2 else ((8, 78), (102, 172), (188, 258), (282, 352)) if t < 4 else ((14, 56), (124, 166), (204, 246), (294, 336)):
                loop(f, 31, gy - 2.4, r, r * 0.17, (1.8, 1.7, 1.5, 1.4, 1.2)[t], [JOLT[1], JOLT[2], JOLT[4]], [0, 0.34, 0.66], a0, a1)
        hit = k in beats
        if k < 10:  # 더 작게 줄이면 붉은 구슬로 보여, 북은 무늬가 남는 크기에서 사라진다
            drum(f, cx, dy - (0, 0, 0, 0, 0, 0, 0, 0, 1, 4)[k], (9.5, 11, 11, 11, 11, 11, 11, 11, 10, 7.6)[k], hit)
        if k < 9:
            down = hit
            stick(f, (cx - 4, dy - 1) if down else (cx - 13, dy - 10), -152 if down else -128, 15 if down else 7)
            stick(f, (cx + 5, dy + 1) if down else (cx + 13, dy - 9), -28 if down else -52, 15 if down else 7)
    return fs


# ---------- 별 ----------

def plump(f: Fx, x: float, y: float, r: float, deg: float, ramp: Sequence[str] = (P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4], WHITE)) -> None:
    """모서리가 둥근 도톰한 별"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    a = np.arctan2(u, -v)
    d = np.hypot(u, v)
    w = np.abs(((a / (2 * pi) * 5) % 1) - 0.5) * 2  # 뾰족한 끝에서 1
    edge = r * (0.52 + 0.48 * w**1.5)
    on = d < edge
    lit = -(0.5 * (f.X - x) + 0.7 * (f.Y - y)) / r + 0.3 * (1 - d / r)
    shade(k, on, lit, ramp[:4], [-0.35, 0.1, 0.5])
    k.fill(d < r * 0.26, ramp[4])
    lay(f, k, P["brass"][0])


def starfall() -> list[Fx]:
    n = 12
    fs = frames(112, 96, n)
    # (꽂히는 x, y, 꽂히는 프레임, 크기, 기울기)
    spots = [(44, 80, 1.7, 8, -14), (78, 84, 2.4, 9, 12), (22, 86, 3.1, 7, -20), (98, 78, 3.7, 7, 18), (58, 88, 4.4, 9.5, 8), (34, 74, 5.0, 7, -8), (86, 88, 5.7, 8, -12)]
    for x, y, at, r, tilt in sorted(spots, key=lambda s: s[1]):
        for k, f in enumerate(fs):
            t = k - at
            if -2.7 < t < 0:  # 꼬리를 끌며 떨어진다
                far = -t * 27
                hx, hy = polar(x, y - r * 0.6, far, -118)
                ln = 38 * min(1, (t + 2.9) / 1.3)
                back = polar(hx, hy, ln, -122)
                k0 = [q for q in bez((hx, hy), polar(hx, hy, ln * 0.5, -114), back, 90) if q[1] > 3 and 3 < q[0] < 108]
                if hy < r + 2 or not r + 2 < hx < 110 - r:
                    continue
                f.put(tube(f, k0, ws(len(k0), lambda q: r * 0.86 * (1 - q) ** 0.9 + 0.2)), COMET, [0, 0.2, 0.4, 0.6, 0.78])
                plump(f, hx, hy, r, k * 50 + tilt)
            elif 0 <= t < 3.6:  # 꽂힌다
                if t < 1:  # 빛살은 별 위로만 뻗는다. 옆으로 누이면 게의 집게로 보인다
                    fan(f, x, y - 2, [(a, r * q) for a, q in ((-152, 2.0), (-28, 2.0), (-122, 2.2), (-58, 2.2), (-90, 2.4))], r * 0.4, FIRE[3:], 0, 0.3)
                if t < 2:  # 땅에 번지는 빛 고리
                    q = r * (1.35 if t < 1 else 1.8)
                    loop(f, x, y, q, q * 0.24, 1.5 if t < 1 else 1.2, GILT[2:], [0, 0.3, 0.6])
                sink = 0.55 * r
                g = Fx(112, 96)
                plump(g, x, y - sink, r * (1 if t < 2.6 else 0.86), tilt)
                g.cut(f.Y > y + 1)
                over(f, g)
            elif 3.6 <= t:  # 별마다 빛 하나로 풀려 살짝 떠오르며 진다. 가루를 따로 뿌리면 점이 흩어져 어지럽다
                s = int(t - 3.6)
                if s > 3:
                    continue
                q = r * (1.5, 1.1, 0.8, 0.55)[s]
                fan(f, x, min(y - 0.6 * r - (0, 2, 5, 9)[s], 93 - q), [(a, q) for a in (0, 90, 180, 270)], max(1.5, q * 0.36), [GILT[1], GILT[2], GILT[3], WHITE], q * 0.36)
    return fs


def onestar() -> list[Fx]:
    n = 11
    fs = frames(48, 48, n)
    a, b, c = (15, 32), (33, 17), (39, 36)
    line = [P["blue"][2], P["blue"][4], WHITE]

    def link(f: Fx, p: Pt, q: Pt, lo: float, hi: float) -> None:
        s = dense([p, q])
        m = len(s)
        s = s[int(lo * m) : max(2, int(hi * m))]
        f.put(tube(f, s, [1.45] * len(s)), line, [0, 0.32, 0.66])

    for k, f in enumerate(fs):
        if 4 <= k:  # 옆 별로 이어지는 선
            hi = (0.4, 0.8)[k - 4] if k < 6 else 1
            if k < 9:
                link(f, a, b, 0, hi)
            else:
                for lo, up in ((0.24, 0.42), (0.58, 0.76)) if k == 9 else ((0.44, 0.56),):
                    link(f, a, b, lo, up)
        if k in (7, 8):
            link(f, b, c, 0, 0.5 if k == 7 else 1)
        if k == 9:
            link(f, b, c, 0.4, 0.62)
        if k == 0:
            glint(f, *a, 5, FIRE[3:])
        if k == 1:
            fan(f, *a, [(d, 12 if d % 90 == 0 else 7) for d in range(0, 360, 45)], 3.2, FIRE[3:], 3)
        if k == 2:
            fan(f, *a, [(d, 13) for d in range(18, 378, 72)], 3, FIRE[3:], 0, 0.62)
        if k >= 2:
            plump(f, *a, (9.5, 8, 7.5, 7.5, 7.5, 7.5, 7, 5.6, 4)[k - 2], 0)
        if k == 6:
            fan(f, *b, [(d, 13) for d in range(18, 378, 72)], 2.8, FIRE[3:], 0, 0.62)
        if 3 <= k < 6:
            glint(f, *b, 2.4 + (k - 3) * 0.8, [P["blue"][3], P["blue"][4], WHITE])
        if k >= 6:
            plump(f, *b, (8, 6.6, 6.6, 5, 3.6)[k - 6], 14)
        if k >= 8:
            plump(f, *c, (5.6, 4.6, 3.4)[k - 8], -10)
        elif k >= 6:
            glint(f, *c, 2.6, [P["blue"][3], P["blue"][4], WHITE])
    return fs


EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("avalanche", avalanche, 13, (112, 96)),
    ("frostbreath", frostbreath, 12, (72, 48)),
    ("bellyslide", bellyslide, 14, (80, 40)),
    ("mirrorflash", mirrorflash, 12, (64, 56)),
    ("sandball", sandball, 13, (80, 64)),
    ("sandgulp", sandgulp, 13, (96, 88)),
    ("raincloud", raincloud, 12, (80, 72)),
    ("drumbolt", drumbolt, 13, (64, 88)),
    ("starfall", starfall, 13, (112, 96)),
    ("onestar", onestar, 11, (48, 48)),
]
