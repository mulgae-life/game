"""여우 골짜기 둘레 사냥터의 효과 애니메이션 → public/assets/fx7.png, fx7.json

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 물건(꽃잎, 깃, 가시, 송곳, 발굽)에만 INK 외곽선을 두른다. 바람, 향기, 빛은 외곽선이 없다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, M, WHITE, Fx, Pt, bez, dense, flames, holes, noise, polar, spindle, ws  # noqa: E402
from fx_foes import MUD, WIND, frames, gale, helix, lay, puff, scatter, shade, strip, tube, turn  # noqa: E402
from pix import INK, PAL as P, off_palette, save  # noqa: E402

SILK = [P["steel"][1], P["steel"][3], P["steel"][4], WHITE]
ROSE = [P["red"][0], P["rose"][1], P["rose"][2], P["skin"][3], WHITE]
SCENT = [P["rose"][0], P["rose"][1], P["rose"][2], P["purple"][4], WHITE]
BUR = [P["dirt"][1], P["dirt"][3], P["dirt"][5], P["ivory"][3]]
POLLEN = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
DEW = [P["teal"][1], P["teal"][2], P["foxfire"][2], P["foxfire"][3], WHITE]
FLUFF = [P["ivory"][0], P["ivory"][2], P["ivory"][3], WHITE]
RED_PETAL = [P["red"][0], P["red"][1], P["red"][2], P["red"][3]]
WHITE_PETAL = [P["rose"][1], P["rose"][2], P["ivory"][3], WHITE]
GOLD_PETAL = [P["fox"][0], P["fox"][2], P["fire"][3], P["fire"][4]]


# ---------- 도구 ----------

def shape(f: Fx, pts: Sequence[Pt]) -> np.ndarray:
    """다각형 안쪽. 4배로 그려 반 넘게 찬 칸만 고른다"""
    q = 4
    im = Image.new("L", ((f.w + 2 * M) * q, (f.h + 2 * M) * q))
    ImageDraw.Draw(im).polygon([((x + M + 0.5) * q, (y + M + 0.5) * q) for x, y in pts], fill=1)
    a = np.array(im, float).reshape(f.h + 2 * M, q, f.w + 2 * M, q)
    return a.mean((1, 3)) > 0.5


def spin(pts: Sequence[Pt], c: Pt, deg: float) -> list[Pt]:
    a, b = cos(radians(deg)), sin(radians(deg))
    return [(c[0] + (x - c[0]) * a - (y - c[1]) * b, c[1] + (x - c[0]) * b + (y - c[1]) * a) for x, y in pts]


def leaflet(f: Fx, x: float, y: float, ln: float, wd: float, deg: float, prof: Callable[[np.ndarray], np.ndarray],
            ramp: Sequence[str], bend: float = 0, vein: bool = False) -> None:
    """(x, y)에서 deg로 뻗는 꽃잎 한 장. 가장자리는 ramp[0]으로 갈라 겹친 꽃잎이 구분된다"""
    u, v = turn(f, x, y, deg)
    t = u / ln
    tc = np.clip(t, 0, 1)
    v = v - bend * tc**2
    half = np.maximum(wd * prof(tc), 0.01)
    on = (t >= 0) & (t <= 1) & (np.abs(v) <= half)
    side = np.clip(v / half, -1, 1)
    # 폭 방향의 어느 쪽이 왼쪽 위를 보는지
    up = 0.55 * sin(radians(deg)) - 0.83 * cos(radians(deg))
    lit = 0.2 + 0.55 * tc + 0.42 * side * up
    core = (t >= 0) & (u <= ln - 0.9) & (np.abs(v) <= half - 0.8)
    f.fill(on, ramp[0])
    f.fill(on & core, ramp[1])
    f.fill(on & core & (lit > 0.42), ramp[2])
    f.fill(on & core & (lit > 0.74), ramp[3])
    if vein:
        f.fill(on & core & (np.abs(v) < 0.5) & (tc < 0.7), ramp[1])


def petal(f: Fx, x: float, y: float, s: float, deg: float, face: float, ramp: Sequence[str], wd: float = 0.34) -> None:
    """날리는 꽃잎. 밑은 뾰족하고 끝은 둥글다. face는 보이는 폭 비율(1이면 정면)"""
    k = Fx(f.w, f.h)
    u, v = turn(f, x, y, deg)
    t = u / s + 0.5
    tc = np.clip(t, 0, 1)
    v = v - s * 0.1 * np.sin(pi * tc)
    cap = np.where(tc < 0.62, np.sin(pi / 2 * tc / 0.62) ** 1.1, np.sqrt(np.clip(1 - ((tc - 0.62) / 0.4) ** 2, 0, 1)))
    half = s * wd * max(face, 0.55) * (cap if wd > 0.28 else np.sin(pi * tc**1.35) ** 0.85) + 0.3
    on = (t > 0) & (t < 1) & (np.abs(v) < half)
    if wd > 0.28 and face > 0.6 and s > 8:  # 끝이 살짝 패여야 조각이 아니라 꽃잎으로 읽힌다
        on &= ~((t > 0.86) & (np.abs(v) < 0.75))
    up = 0.55 * sin(radians(deg)) - 0.83 * cos(radians(deg))
    lit = np.clip(v / half, -1, 1) * up + tc * 0.7
    k.fill(on, ramp[1])
    k.fill(on & (lit > 0.2), ramp[2])
    k.fill(on & (lit > 0.85), ramp[3])
    lay(f, k)


def curl(x: float, y: float, r: float, deg: float, turns: float = 1.3, tail: float = 0) -> list[Pt]:
    """돌돌 말린 부스러기나 실 끝의 길"""
    a = [polar(x, y, r * (1 - 0.72 * t), deg + 360 * turns * t) for t in np.linspace(0, 1, 60)]
    return dense([polar(*a[0], tail, deg - 90), a[0]]) + a if tail else a


def fan(f: Fx, x: float, y: float, rays: Sequence[tuple[float, float]], w: float, ramp: Sequence[str], core: float = 0, gap: float = 0) -> None:
    """한 점에서 뻗는 빛살"""
    th = [i / len(ramp) * 0.9 for i in range(len(ramp))]
    f.put(flames(f, x, y, [(a, r, w) for a, r in rays], 0, core, None, None, gap), ramp, th)


# ---------- 거미줄 ----------

def thread(f: Fx, a: Pt, b: Pt, sag: float = 0, w: float = 1.35, ramp: Sequence[str] = SILK) -> None:
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + sag)
    f.put(tube(f, bez(a, c, b, 90), [w] * 90), ramp, [0, 0.2, 0.45, 0.7])


def web() -> list[Fx]:
    n = 11
    fs = frames(72, 72, n)
    cx, cy = 36, 37
    ends = [(3, 14), (18, 3), (43, 3), (66, 9), (69, 33), (66, 62), (44, 69), (20, 69), (3, 50)]
    at = lambda i, q: (cx + (ends[i % 9][0] - cx) * q, cy + (ends[i % 9][1] - cy) * q)  # noqa: E731
    # 감는 실타래: (높이, 기울기, 나오는 프레임)
    bands = [(56, 5, 3), (31, -5, 3), (45, 6, 3), (50, -6, 4), (20, 4, 4), (38, -5, 5), (61, -3, 5)]
    waist = (0, 0, 0, 22, 20, 18, 13.5, 16, 12.5, 17, 0)
    for k, f in enumerate(fs):
        if k < 2:  # 날아드는 실. 머리에 끈끈한 방울이 맺힌다
            for i in range(9):
                q = (0.5, 0.16)[k] + (i * 5 % 9) * (0.022 if k == 0 else 0.012)
                a, b = ends[i], at(i, q)
                path = bez(a, ((a[0] + b[0]) / 2 + (i % 3 - 1) * 3, (a[1] + b[1]) / 2 + (i % 2 * 2 - 1) * 2), b, 80)
                f.put(tube(f, path, ws(80, lambda t: 1.1 + 0.5 * t)), SILK, [0, 0.2, 0.45, 0.7])
                f.put(tube(f, path[-10:], ws(10, lambda t: 1.0 + 1.5 * t)), SILK, [0, 0.2, 0.42, 0.62])
            continue
        if k < 10:
            for i in range(9):  # 바깥에 매인 실은 몸 가장자리까지 팽팽하다
                x, y = at(i, 0.12 if k == 2 else 0.4)
                if k > 2:
                    r = waist[k] * (1 - ((y - 39) / 34) ** 2 * 0.6)
                    x = cx + np.clip(x - cx, -r, r)
                thread(f, ends[i], (x, y))
            for q in {2: (0.92, 0.68, 0.42), 3: (0.86, 0.64), 4: (0.84,), 5: (0.82,), 6: (0.74,), 7: (0.8,), 8: (0.72,), 9: (0.84,)}[k]:
                for i in range(9):
                    a, b = at(i, q), at(i + 1, q)
                    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                    c = (m[0] + (cx - m[0]) * 0.2, m[1] + (cy - m[1]) * 0.2)
                    f.put(tube(f, bez(a, c, b, 60), [1.2] * 60), SILK, [0, 0.25, 0.5, 0.75])
        if k in (6, 8):  # 조이는 순간
            fan(f, cx, 40, [(a, r) for a, r in ((180, 33), (0, 33), (-148, 33), (-32, 33), (148, 32), (32, 32))], 2.8, SILK, 0, 0.6)
        for y, tilt, born in sorted(bands, key=lambda b: (b[2], b[0])):
            if k < born or k > 9:
                continue
            r = waist[k] * (1 - ((y - 40) / 34) ** 2 * 0.75)
            grow = 1.0 if k > born else 0.76
            seg = [(cx + r * cos(a), y + tilt * cos(a) + 3.6 * sin(a)) for a in np.linspace(pi + 0.3, pi + 0.3 - (pi + 0.6) * grow, 110)]
            g = Fx(72, 72)
            on, u, _, _ = strip(g, seg, ws(110, lambda t: 2.1 * min(1, 0.3 + t * 3.4) * min(1, 0.3 + (1 - t) * 3.4)))
            g.fill(on, P["steel"][4])  # 나란한 세 올
            g.fill(on & (np.abs(u + 0.62) < 0.24), WHITE)
            g.fill(on & (np.abs(u + 0.2) < 0.2), P["steel"][2])
            g.fill(on & (np.abs(u - 0.6) < 0.22), P["steel"][2])
            lay(f, g, P["steel"][0])
        if k == 9:
            f.cut(holes(f, 702, 9) < 0.42)
            f.clean(10)
    # 끊겨 나부끼는 실
    for i, (px, py) in enumerate(scatter(706, 8)):
        for k in (9, 10):
            if k == 9 and i % 3:
                continue
            x, y = 12 + 48 * px, 14 + 42 * py + (k - 9) * 4
            r = (5.4, 3.6, 4.4)[i % 3]
            path = curl(x, y, r if k == 9 else r * 0.85, i * 77 + k * 30, (0.95, 0.5, 0.75)[i % 3], (5, 9, 7)[i % 3])
            path = [(min(max(a, 3), 68), min(max(b, 3), 68)) for a, b in path]
            fs[k].put(tube(fs[k], path, ws(len(path), lambda t: 1.5 - 0.5 * t)), SILK, [0, 0.25, 0.5, 0.75])
    return fs


# ---------- 꽃잎 회오리 ----------

def petals() -> list[Fx]:
    n = 10
    fs = frames(72, 72, n)
    cx = 36
    # 회오리의 층: (높이, 반지름, 기울기, 처음 각도, 나오는 프레임)
    tiers = [(60, 14, 1, 175, 0), (48, 20, -3, 70, 0), (35, 25, 3, 320, 1), (21, 28, -3, 200, 2)]
    # 베는 선: (프레임, 시작, 끝)
    cuts = [(3, (8, 58), (64, 14)), (4, (8, 58), (64, 14)), (5, (9, 12), (63, 60)), (6, (9, 12), (63, 60)), (6, (4, 40), (68, 32))]
    g = np.random.default_rng(711)
    ride = [[(g.uniform(-2, 2), g.uniform(-3, 3), g.uniform(8.5, 11), g.uniform(-24, 24), g.uniform(0, 3)) for _ in range(4)] for _ in tiers]
    for k, f in enumerate(fs):
        blow = max(0, k - 6)
        loose = []
        for j, (y, r, tilt, a0, born) in enumerate(tiers):
            if k < born:
                continue
            r2 = r + blow * 1.4
            head = a0 - (k - born) * 82
            span = min(1.0, 0.6 + (k - born) * 0.3)
            pos = lambda a: (cx + r2 * cos(radians(a)), y + tilt * cos(radians(a)) + (3 + r2 * 0.2) * sin(radians(a)))  # noqa: E731
            if k < 9:
                fade = (1, 1, 1, 1, 1, 1, 1, 0.7, 0.45)[k]
                for back in (True, False):
                    for a1, ln, w in ((head, 260, 5.4), (head + 160, 170, 3.6)):
                        run = [(pos(a1 + ln * span * t), w * fade * (1 - t) ** 0.8 * min(1, t * 9 + 0.2), sin(radians(a1 + ln * span * t)) < 0) for t in np.linspace(0, 1, 170)]
                        f.put(tube(f, [q for q, _, _ in run], [w * (0.6 if b else 1) if b == back else 0 for _, w, b in run]), ROSE[:4] if back else ROSE, [0, 0.2, 0.42, 0.6, 0.76])
            for i, (dx, dy, s, d, ph) in enumerate(ride[j]):
                if k >= 7 and (i + j) % 5 < k - 7:
                    continue
                a = head + (4, 40, 118, 190)[i] * span
                x, y3 = pos(a)
                ahead = pos(a - 4)
                fly = np.degrees(np.arctan2(ahead[1] - y3, ahead[0] - x))  # 도는 쪽으로 눕는다
                s = s * (1 if k < 8 else 0.92 if k == 8 else 0.8)
                m = s / 2 + 2
                loose.append((sin(radians(a)), min(max(x + dx, m), 71 - m), min(max(y3 + dy + blow * blow * 1.2, m), 71 - m), s, fly + d + blow * 35, 0.5 + 0.5 * abs(cos(ph + k * 0.9)), i % 2 == j % 2))
        for kk, a, b in cuts:
            if kk == k:
                old = kk in (4, 6) and a[0] > 4
                mid = ((a[0] + b[0]) / 2 - 4, (a[1] + b[1]) / 2 - 5)
                f.put(tube(f, bez(a, mid, b, 140), ws(140, spindle(1.5 if old else 4.4, 0.6))), [P["red"][1], P["red"][2], P["rose"][2], WHITE], [0, 0.18, 0.36, 0.5])
        for _, x, y, s, d, face, red in sorted(loose):
            petal(f, x, y, s, d, face, RED_PETAL if red else WHITE_PETAL, 0.3)
    return fs


# ---------- 향기 ----------

def scent() -> list[Fx]:
    n = 12
    fs = frames(64, 64, n)
    cx, cy = 32, 24
    # 피어오르는 줄기: (발치 x, 꼭대기 x, 꼭대기 y, 흔들림, 위상, 굵기, 늦음, 말리는 쪽)
    wisps = [(33, 32, 33, 6, 0.4, 3.6, 0.0, 1), (20, 11, 40, -4, 1.0, 3.1, 0.3, -1), (45, 54, 42, 4, 1.6, 3.1, 0.7, 1)]
    size = (0, 0, 0, 9, 14, 18, 20, 20.5, 20, 20.5, 21, 21)
    for k, f in enumerate(fs):
        for x0, x1, y1, amp, ph, w, late, side in wisps:
            t = k + 1.6 - late
            hi, lo = min(1.0, t * 0.3), max(0.0, (k - 3.4) * 0.2)
            if hi - lo < 0.1 or (x1 == cx and k > 4):  # 가운데 줄기는 꽃이 된다
                continue
            path = [(x0 + (x1 - x0) * q + amp * sin(q * 5.4 + ph - k * 0.55) * sin(pi * min(1, q + 0.12)), 60 + (y1 - 60) * q) for q in np.linspace(lo, hi, 130)]
            x, y = path[-1]
            r = 4.6 * min(1, hi * 1.2)
            path += [(x + side * r * (1 - (1 - 0.62 * a) * cos(a * 5.4)), y - r * (1 - 0.62 * a) * sin(a * 5.4)) for a in np.linspace(0, 1, 70)]  # 끝이 또르르 말린다
            f.put(tube(f, path, ws(len(path), lambda q: w * (0.3 + 0.7 * sin(pi * min(1, q * 0.9 + 0.06)) ** 0.8))), SCENT, [0, 0.22, 0.42, 0.62, 0.8])
        if size[k]:
            R, rot = size[k], -90 + (k - 6) * 12
            for i in range(5):  # 꽃잎마다 향기 한 줄기가 휘어 돌아 만든다
                a = rot + i * 72
                if k == 3 and i in (1, 3):
                    continue
                gone = max(0, k - 8)
                if gone and (i * 2 + k) % 5 < gone - 1:
                    continue
                full = {3: 0.7, 4: 0.9}.get(k, 1.0)
                path = []
                for q in np.linspace(0.1 * gone, full * 1.16, 170):
                    # 안쪽에서 나와 꽃잎 끝을 돌고, 꼬리는 안으로 말려 든다
                    c = min(q, 1)
                    over = max(0, q - 0.86) / 0.3
                    rho = R * (0.4 + 0.6 * sin(pi * c) ** 0.72) + R * 0.16 * over
                    path.append(polar(cx, cy, rho, a - 33 * cos(pi * c) * (1 - 0.12 * sin(pi * c)) - 26 * over**1.4))
                f.put(tube(f, path, ws(len(path), lambda q: 3.3 * (1 if not gone else 0.8 - gone * 0.1) * (0.22 + 0.78 * sin(pi * q) ** 0.9))), SCENT, [0, 0.24, 0.45, 0.64, 0.82])
        if 5 <= k <= 11:  # 꽃 둘레에 도는 향기 방울
            for i in range(5):
                x, y = polar(cx, cy + 2, 25 if k < 9 else 26, i * 72 + 54 + k * 12, 0.88)
                f.spark(x, min(max(y, 3), 60), (3 if (i + k) % 2 else 2) if k < 11 else 1 + i % 2, SCENT[1:])
    return fs


# ---------- 밤 가시 ----------

def spine(f: Fx, x: float, y: float, ln: float, deg: float, w: float, bend: float = 0, ramp: Sequence[str] = BUR) -> None:
    """(x, y)에서 deg로 돋는 가시. 뿌리는 어둡고 끝은 밝다"""
    tip, mid = polar(x, y, ln, deg), polar(*polar(x, y, ln * 0.5, deg), bend, deg + 90)
    pts = bez((x, y), mid, tip, max(20, int(ln * 2.5)))
    k = Fx(f.w, f.h)
    on, u, s, _ = strip(k, pts, ws(len(pts), lambda t: 0.5 + w * (1 - t) ** 0.9))
    up = -0.55 * sin(radians(deg)) + 0.83 * cos(radians(deg))
    lit = -u * up
    k.fill(on, ramp[1])
    k.fill(on & (lit > -0.1), ramp[2])
    k.fill(on & (s < ln * 0.22) & (lit <= 0.3), ramp[0])
    k.fill(on & ((s > ln * 0.84) | ((lit > 0.5) & (s > ln * 0.35))), ramp[3])
    lay(f, k)


def spines() -> list[Fx]:
    n = 9
    fs = frames(64, 56, n)
    # 밤송이: (가운데, 속의 반지름, 찌르는 쪽, 긴 가시의 (각도, 길이))
    # 끝이 한 점에 모이면 시렁처럼 보여 길이와 각도를 어긋나게 둔다
    burs = [(10, 15, 5, 10, ((-24, 14), (34, 16), (4, 24))), (54, 21, 5, 170, ((206, 14), (146, 14), (177, 20))),
            (11, 51, 6.5, -64, ((-84, 25), (-32, 20), (-59, 31))), (53, 51, 6.5, -116, ((-98, 19), (-150, 19), (-123, 28)))]
    lone = [(24, -106, 13), (40, -74, 16), (32, -94, 27)]  # 땅에서 바로 돋는 가시: (x, 각도, 길이)
    grow = (0.4, 0.85, 1.0, 0.96, 1.0, 0.46, 0.42, 0.3)
    for k in range(8):
        f = fs[k]
        if k >= 6:  # 밤송이가 먼저 사그라든다
            burs = [(x, y + 1.5, r * 0.75, aim, long) for x, y, r, aim, long in burs]
        for x, a, ln in lone:
            spine(f, x, 56, ln * grow[k], a, 2.5)
        for x, y, r, aim, long in burs:
            for a, ln in long:
                spine(f, x, y, r + (ln - r) * grow[k], a, 3.0 if k < 6 else 1.8)
            g = Fx(64, 56)
            for ring_, cnt, c in ((1.0, 13, 0), (0.62, 9, 1), (0.26, 5, 2)):  # 겹겹이 선 잔가시. 안쪽 것이 앞에 온다
                for i in range(cnt):
                    a = aim + (i + 0.5) * 360 / cnt
                    pts = dense([polar(x, y, r * ring_ * 0.4, a), polar(x, y, r * ring_ + 2.8, a)])
                    on, _, s, _ = strip(g, pts, ws(len(pts), lambda t: 0.45 + 1.7 * (1 - t)))
                    g.fill(on, P["grass"][(1, 2, 3)[c]])
                    g.fill(on & (s > r * ring_ * 0.6 + 0.9), P["grass"][(3, 4, 5)[c]] if sin(radians(a)) > 0.3 else P["grass"][5])
            lay(f, g)
        if k in (1, 2):  # 찌르는 순간
            fan(f, 32, 23, [(a, q) for a, q in ((-90, 20), (-24, 13), (28, 14), (90, 10), (152, 14), (204, 13))] if k == 2 else [(a, 9) for a in range(0, 360, 60)], 3.2, FIRE[3:], 4)
        if 1 <= k <= 3:  # 밀려 올라온 흙
            h = (0, 3.6, 3, 2.2)[k]
            puff(f, [(x, 53 - h * 0.6, h * q) for x, q in ((5, 0.9), (20, 1), (25, 0.7), (40, 0.8), (44, 1), (58, 0.9))], MUD, 730, 1)
    # 부러져 튀는 가시: (튀는 각도, 처음 거리, 길이)
    for m, (a, far, ln) in enumerate(((-156, 15, 14), (-116, 15, 12), (-62, 16, 13), (-22, 15, 14), (32, 15, 12), (150, 16, 12))):
        for k in range(5, n):
            t = k - 5
            if k == 8 and m % 3 == 1:
                continue
            x, y = polar(32, 29, far + t * 6, a, 0.85)
            s = ln * (1, 0.95, 0.85, 0.65)[t]
            q = s / 2 + 2
            x, y = min(max(x, q), 63 - q), min(max(y + 0.9 * t * t, q), 55 - q)
            b = a + 20 + (1 if m % 2 else -1) * t * 48
            spine(fs[k], *polar(x, y, s / 2, b + 180), s, b, 1.3)
    for f in fs:  # 바닥에 묻힌 쪽은 땅에서 끊는다
        f.cut(f.Y > 55)
    return fs


# ---------- 홀씨 ----------

def seed(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """민들레 홀씨. (x, y)는 솜털의 가운데, deg는 씨가 매달린 쪽"""
    k = Fx(f.w, f.h)
    nut = polar(x, y, s * 1.35, deg)
    for px, py in dense([(x, y), nut], 0.7):
        k.px(px, py, P["ivory"][2])
    for a in (-100, -66, -33, 0, 33, 66, 100):
        e = polar(x, y, s * (1 if abs(a) < 90 else 0.82), deg + 180 + a)
        for px, py in dense([(x, y), e], 0.7):
            k.px(px, py, P["ivory"][3])
        k.px(*e, WHITE)
        k.px(*polar(*e, 1, deg + 180 + a + 60), WHITE)
        k.px(*polar(*e, 1, deg + 180 + a - 60), WHITE)
    lay(f, k, P["ivory"][0])
    b = Fx(f.w, f.h)
    pts = dense([nut, polar(*nut, 2.4, deg)])
    b.fill(tube(b, pts, ws(len(pts), lambda t: 1.05 - 0.4 * t)) > 0, P["dirt"][3])
    lay(f, b)


def seeds() -> list[Fx]:
    n = 11
    fs = frames(72, 56, n)
    # (멈추는 자리, 터지는 프레임, 처음 x)
    spots = [(17, 14, 4, 9), (45, 12, 5, 10), (31, 26, 4, 22), (60, 22, 6, 14), (13, 35, 5, 8), (46, 36, 6, 20), (29, 43, 6, 10), (60, 42, 7, 12)]
    winds = [([(3, 24), (26, 12), (50, 24), (69, 14)], 2.8, 0.0), ([(3, 38), (24, 46), (46, 32), (69, 38)], 3.1, 0.1), ([(4, 50), (26, 54), (44, 46), (66, 51)], 2.2, 0.2), ([(4, 12), (20, 3), (40, 8), (62, 5)], 2.0, 0.26)]
    for k, f in enumerate(fs):
        for (a, b, c, d), w, late in winds:
            path = [tuple((1 - t) ** 3 * np.array(a) + 3 * t * (1 - t) ** 2 * np.array(b) + 3 * t * t * (1 - t) * np.array(c) + t**3 * np.array(d)) for t in np.linspace(0, 1, 160)]
            t = (k + 1.8) / 6 - late
            gale(f, path, (t - 0.5) * 1.25, t * 1.5, w, WIND[1:], (0, 0.3, 0.55, 0.8))
        late_draw = []
        for i, (x, y, pop, x0) in enumerate(spots):
            t = min(1.0, (k + 0.45 + (i % 3) * 0.3) / 3.4) ** 0.8
            px, py = x0 + (x - x0) * t, y + 5 * sin(t * 5 + i) * (1 - t) + (1 if (k + i) % 2 else 0)
            age = k - pop
            if k == 0 and i % 5 > 2:
                continue
            if age < 0:
                seed(f, px, min(max(py, 8), 44), 5 if k else 4.6, 118 - 40 * (1 - t) - 12 * sin(k * 1.4 + i))
            else:
                late_draw.append((age, i, x, y))
        for age, i, x, y in late_draw:
            if age == 0:
                x, y = min(max(x, 12), 59), min(max(y, 12), 43)
                fan(f, x, y, [(a + i * 11, 9.5 if a % 90 == 0 else 6.5) for a in range(0, 360, 45)], 2.5, [P["ivory"][0], P["fire"][3], P["fire"][4], WHITE], 4)
            elif age == 1:  # 솜털이 둥글게 터져 나간다
                for a in range(0, 360, 45):
                    seg = dense([polar(x, y, 5, a + i * 23, 0.9), polar(x, y, 9.5, a + i * 23, 0.9)])
                    seg = [(min(max(p, 2), 69), min(max(q, 2), 53)) for p, q in seg]
                    f.put(tube(f, seg, ws(len(seg), lambda t: 0.8 + 0.7 * t)), FLUFF, [0, 0.25, 0.5, 0.75])
            elif age <= 4 + i % 2:  # 남은 솜털 두 술이 바람을 따라 오른쪽으로 떠간다
                for j in range(2 if age < 4 else 1):
                    px = x + (-5, 6)[j] + (age - 2) * 3.4
                    py = y + (-3, 4)[j] - (age - 2) * 1.2 + 1.5 * sin(age * 1.7 + i + j * 2)
                    if px > 65:
                        continue
                    py = min(max(py, 6), 49)
                    c = Fx(72, 56)
                    tilt = 24 + 14 * sin(age * 1.3 + i)
                    for a in (-62, -22, 22, 62):
                        for q in dense([(px, py), polar(px, py, 3.6 if age < 5 else 2.6, a - 90 + tilt)], 0.7):
                            c.px(*q, WHITE)
                    for q in dense([(px, py), polar(px, py, 2.6, 90 + tilt)], 0.7):
                        c.px(*q, P["ivory"][2])
                    lay(f, c, P["ivory"][0])
    return fs


# ---------- 깃 ----------

def plume(f: Fx, x: float, y: float, ln: float, deg: float, wd: float, pale: bool = False) -> None:
    """수리의 큰 깃. (x, y)는 깃대 끝, deg는 깃 끝이 뻗는 쪽"""
    k = Fx(f.w, f.h)
    u, v = turn(f, x, y, deg)
    t = u / ln
    tc = np.clip(t, 0, 1)
    v = v - 1.5 * np.sin(pi * tc)
    q = np.clip((tc - 0.2) / 0.8, 0, 1)
    half = wd * np.minimum(1, 0.35 + q * 1.8) * np.clip((1 - q) * 2.9, 0, 1) ** 0.66 * np.where(v < 0, 0.75, 1.1)
    half = half - 0.9 * ((u - np.abs(v) * 0.9) % 5 < 1.2) * (half > 2)  # 깃가지 사이의 틈
    vane = (t > 0.2) & (t < 1) & (np.abs(v) < half)
    along = (u - np.abs(v) * 0.9) / ln
    up = 0.55 * sin(radians(deg)) - 0.83 * cos(radians(deg))
    k.fill(vane, P["dirt"][2 if not pale else 3])
    k.fill(vane & (v * up > 0), P["dirt"][3 if not pale else 4])
    for a in (0.36, 0.53, 0.7):  # 가로줄 무늬
        band = vane & (np.abs(along - a) < 0.042)
        k.fill(band, P["dirt"][0])
        k.fill(band & (v * up > 0), P["dirt"][1])
    k.fill(vane & (along > 0.84), P["ivory"][3])
    k.fill(vane & (along > 0.84) & (v * up < 0), P["ivory"][2])
    k.cut(vane & (np.abs(along - 0.46) < 0.022) & (v > half * 0.45))
    k.fill((t >= 0) & (t < 0.9) & (np.abs(v) < 0.55), P["paper"][3])
    lay(f, k)


def feathers() -> list[Fx]:
    n = 11
    fs = frames(64, 72, n)
    # 꽂히는 깃: (자리, 꽂히는 시각, 길이, 각도, 폭, 부러지는 프레임)
    darts = [(18, 60, 0.5, 34, -106, 4.4, 6), (46, 67, 1.5, 38, -106, 4.6, 7), (58, 58, 2.6, 34, -106, 4.4, 7), (30, 67, 3.7, 42, -106, 5.2, 8)]
    for x, y, at, ln, deg, wd, snap in sorted(darts, key=lambda d: d[1]):
        for k, f in enumerate(fs):
            t = k - at
            if t < -1.2:
                continue
            if t < 0:
                tip = polar(x, y, min(-t * 26, 30), deg)
                room = min(ln, (tip[1] - 5) / -sin(radians(deg)), (tip[0] - 7) / max(0.05, -cos(radians(deg))))
                if room < 14:
                    continue
                trail = dense([polar(*tip, room * 0.9, deg), tip])
                for off, w in ((-7, 1.5), (7, 1.7)):  # 가르고 내려온 바람
                    ox, oy = polar(0, 0, off, deg + 90)
                    seg = [(min(max(a + ox, 3), 60), max(b + oy, 3)) for a, b in trail]
                    f.put(tube(f, seg, ws(len(seg), spindle(w, 0.75))), WIND[1:], [0, 0.3, 0.55, 0.8])
                plume(f, *tip, room, deg, wd * min(1, room / ln + 0.2))
                continue
            if t < 1:
                q = min(1.0, (62 - x) / 14)
                fan(f, x, y - 1, [(-168, 12), (-140, 15), (-40, 15 * q), (-12, 12 * q)], 2.8, [P["steel"][1], P["steel"][3], P["fire"][4], WHITE], 4)
            if k <= snap:
                sway = (7, -5, 2)[int(t)] if t < 3 else 0
                g = Fx(64, 72)
                plume(g, x, y, ln, deg + sway, wd)
                if k == snap:  # 윗동이 부러져 나가고 밑동만 남는다
                    u, v = turn(g, x, y, deg + sway)
                    g.cut(u > ln * 0.5 + 2.2 * np.abs((v + 1) % 4 - 2))
                f.a[g.a[..., 3] > 0] = g.a[g.a[..., 3] > 0]
                m = (np.hypot((f.X - x) / 4.2, (f.Y - y) / 1.8) < 1) & (f.Y >= y - 1)
                f.fill(m, P["dirt"][0])
                f.fill(m & (f.Y < y + 0.5), P["dirt"][3])
    # 빙글 떨어지는 깃: (시작 x, 시작 y, 흔들림, 길이, 나오는 프레임)
    for x, y, amp, ln, born in ((13, 13, 5, 20, 4), (50, 12, -5, 21, 5), (28, 16, 5, 18, 8)):
        for k in range(born, n):
            t = k - born
            a = sin(t * 0.95) * amp
            size = ln * (1 if k < 10 else 0.8)
            deg = -20 + 62 * cos(t * 0.95) * (1 if amp > 0 else -1) + (0 if amp > 0 else 180)
            px, py = min(max(x + a, size / 2 + 3), 60 - size / 2), min(max(y + t * 8, size / 2 + 3), 68 - size / 2)
            plume(fs[k], *polar(px, py, size / 2, deg + 180), size, deg, 3.4 if k < 10 else 2.8, True)
    return fs


# ---------- 옻 ----------

def goo(f: Fx, blobs: Sequence[tuple[float, float, float]], necks: Sequence[tuple[Pt, Pt, float, float]] = ()) -> None:
    """윤이 나는 끈끈한 덩이. 가까운 방울끼리 서로 붙는다"""
    v = np.zeros(f.X.shape)
    for x, y, r in blobs:
        v += np.clip(1 - ((f.X - x) ** 2 + (f.Y - y) ** 2) / (r * 1.65) ** 2, 0, None) ** 2
    for (ax, ay), (bx, by), wa, wb in necks:
        d = np.array([bx - ax, by - ay])
        t = np.clip(((f.X - ax) * d[0] + (f.Y - ay) * d[1]) / max(1e-6, float(d @ d)), 0, 1)
        w = (wa + (wb - wa) * t) * 1.65
        v += np.clip(1 - ((f.X - ax - d[0] * t) ** 2 + (f.Y - ay - d[1] * t) ** 2) / w**2, 0, None) ** 2
    on = v > 0.4
    h = np.sqrt(np.clip(v - 0.4, 0, 1.1))
    gy, gx = np.gradient(h)
    lit = 0.62 * gx + 0.78 * gy
    k = Fx(f.w, f.h)
    # 피로 보이지 않게 속은 검은 밤빛, 얇은 가장자리만 호박빛으로 비친다
    k.fill(on, P["lacquer"][1])
    k.fill(on & (h > 0.45), P["lacquer"][0])
    k.fill(on & (h > 0.8), P["hair"][0])
    k.fill(on & (lit < -0.24) & (h < 0.5), P["lacquer"][3])
    k.fill(on & (lit > 0.16), P["lacquer"][2])
    k.fill(on & (lit > 0.2) & (h > 0.42) & (h < 0.72), P["glow"][0])  # 옻의 윤기
    for x, y, r in blobs:
        if r > 3.4:  # 두껍게 고인 데에 길게 비치는 빛
            for a in np.linspace(-165, -75, 24):
                px, py = polar(x, y, r * 0.62, a, 0.8)
                k.px(px, py, P["rock"][3])
                if a < -100:
                    k.px(px, py, P["glow"][0])
    lay(f, k)


def lacquer() -> list[Fx]:
    n = 11
    fs = frames(64, 56, n)
    cx, cy = 33, 26
    goo(fs[0], [(20, 25, 6.2), (13, 27, 4.2), (25, 16, 2.3), (9, 17, 1.8)], [((19, 25), (4, 29), 4.6, 1.3)])
    # 튀는 갈래: (각도, 길이, 끝 방울)
    arms = [(-158, 25, 3.0), (-122, 16, 2.4), (-84, 17, 2.6), (-48, 19, 2.4), (-16, 26, 3.4), (18, 22, 2.6), (52, 18, 2.6), (96, 14, 2.6), (134, 20, 2.8), (170, 22, 2.4)]
    # 흘러내리는 줄기: (x, 뿌리 y, 늦음, 빠르기, 굵기)
    runs = [(13, 29, 1.0, 3.9, 2.2), (24, 32, 0.2, 4.4, 2.6), (34, 33, 0.9, 3.6, 2.3), (43, 31, 0.0, 4.8, 2.7), (54, 27, 1.4, 4.2, 2.1)]
    for k in range(1, n):
        f = fs[k]
        reach = (0, 0.66, 1, 1.04, 1.04, 1.0, 0.8, 0.55)[k] if k < 8 else 0
        thin = (1, 1, 1, 0.97, 0.92, 0.84, 0.72, 0.56, 0, 0, 0)[k]
        slide = max(0, k - 4) * 1.6
        blobs, necks = [], []
        if thin:
            for i, (a, r, e) in enumerate(arms):
                if k == 7 and i % 3:
                    continue
                tip = polar(cx, cy + slide, r * reach, a, 0.78)
                necks.append(((cx, cy + slide), tip, 3.6 * thin, 1.4 * thin))
                blobs.append((*tip, e * thin))
                if k in (2, 3) and i % 2 == 0:  # 떨어져 나간 방울
                    far = polar(cx, cy, r * reach + 6 + (k - 2) * 2, a + (i % 3 - 1) * 6, 0.8)
                    if 4 < far[0] < 59 and far[1] > 4:
                        goo(f, [(*far, 1.7 if k == 2 else 1.3)])
            core = 6 * thin
            blobs += [(cx - 9, cy + 1 + slide, core * 0.8), (cx + 9, cy + 2 + slide, core * 0.85), (cx, cy - 2 + slide, core * 0.62)]
        for i, (x, y, late, sp, w) in enumerate(runs):
            t = k - 2 - late
            if t <= 0 or (k == 10 and i in (0, 3)):
                continue
            y1 = min(50, y + sp * t)
            y0 = y - 6 + slide if k < 7 else min(y1, y + 2 + (k - 6) * 8)
            fat = 1 if k < 9 else 0.72
            if y1 - y0 > 1:
                necks.append(((x, y0), (x, y1), 1.6 * fat, w * 0.85 * fat))
            if k < 10:
                blobs.append((x, y1, w * 1.1 * fat))
            if y1 >= 50:  # 바닥에 고인다
                q = min((3, 5, 3.4, 5.6, 2.4)[i], (k - 5) * 1.5) if k < 10 else (0, 3.4, 1.2, 0, 1.6)[i]
                necks.append(((x - q, 51), (x + q, 51), 1.8 * fat, 1.8 * fat))
        goo(f, blobs, necks)
    return fs


# ---------- 늑대 울음 ----------

BODY = [(18, 15), (25, 15), (28, 19), (27, 22), (29, 25), (27, 28), (27, 34), (28, 40), (31, 42), (31, 44), (23, 44), (23, 36), (20, 37), (21, 41), (24, 42), (24, 44),
        (9, 44), (4, 44), (-3, 42), (-7, 37), (-6, 34), (-1, 38), (5, 39), (5, 33), (8, 26), (12, 20)]
HEAD = [(17, 19), (15, 15), (14, 12), (6, 11), (13, 7), (18, 6), (23, 3), (27, -3), (30, -4), (31, -2), (28, 5), (33, 1), (34, 3), (31, 9), (28, 13), (27, 20)]


def wolf(f: Fx, x: float, y: float, nod: float, lean: float = 0, q: float = 0.82) -> None:
    """앉아서 우는 늑대 그림자. nod는 고개를 숙인 각도, q는 크기"""
    put = lambda pts: [(x + a * q, y + b * q) for a, b in spin(pts, (14, 44), lean)]  # noqa: E731
    on = shape(f, put(BODY)) | shape(f, put(spin(HEAD, (21, 16), nod)))
    k = Fx(f.w, f.h)
    k.fill(on, P["night"][1])
    up = np.roll(on, 1, 0) & np.roll(on, 1, 1)
    k.fill(on & ~up, P["night"][4])  # 달빛이 닿은 등과 이마
    up2 = up & np.roll(np.roll(up, 1, 0), 1, 1)
    k.fill(on & up & ~up2, P["night"][2])
    lay(f, k)


def howl() -> list[Fx]:
    n = 11
    fs = frames(80, 72, n)
    cx, cy = 40, 34
    nods = (62, 40, 12, 0, -5, 0, -5, 0, 4)
    for k, f in enumerate(fs):
        for born in (1, 3, 5, 7):  # 울음을 따라 퍼지는 고리. 멀어질수록 가늘다
            r = 18.5 + (k - born) * 3.4
            if k < born or r > 33.5:
                continue
            m = int(r * 11)
            path = [(cx + r * 1.09 * cos(a), cy + r * 0.97 * sin(a)) for a in np.linspace(0, 2 * pi, m)]
            f.put(tube(f, path, [2.4 - (r - 18.5) * 0.06] * m), [P["night"][3], P["night"][4], P["steel"][4], WHITE], [0, 0.26, 0.48, 0.66])
        R = (12, 15.5, 15.5, 15.5, 15.5, 15.5, 15.5, 15.5, 15.5, 0, 0)[k]
        if R:  # 늑대 뒤의 둥근 달
            d = np.hypot(f.X - cx, f.Y - cy)
            disk = (d < R) & (holes(f, 762, 7) > (0 if k < 7 else 0.3 if k == 7 else 0.5))
            f.fill(disk, P["fire"][4])
            f.fill(disk & (np.hypot(f.X - cx + 4, f.Y - cy + 5) > R - 1), P["brass"][3])
            for a, b, r in ((-7, -7, 2.6), (10, -3, 2.1), (-11, 4, 2.1), (11, 8, 2.1)):
                f.fill(disk & (np.hypot(f.X - cx - a, f.Y - cy - b) < r), P["brass"][3])
            f.fill(disk & (d > R - 1.2), WHITE)
        if k >= 9:
            f.cut(holes(f, 763, 7) < (0.42 if k == 9 else 0.6))
            f.clean(5)
        if k < 8:
            wolf(f, 28 - (1 if k >= 3 else 0), 22, nods[k], -2 if k >= 3 else 0)
        elif k == 8:  # 그림자가 달빛으로 풀린다
            g = Fx(80, 72)
            wolf(g, 28, 22, nods[k])
            g.cut(holes(g, 766, 6) < 0.16 + 0.42 * np.clip((g.Y - 28) / 30, 0, 1))
            g.clean(14)
            f.a[g.a[..., 3] > 0] = g.a[g.a[..., 3] > 0]
    for k, pts in ((9, ((20, 40, 3), (33, 24, 2), (46, 46, 3), (57, 30, 2), (38, 54, 2))), (10, ((22, 34, 2), (47, 40, 3), (35, 20, 1), (58, 24, 1)))):
        for x, y, s in pts:
            fs[k].spark(x, y, s, [P["brass"][3], P["fire"][4], WHITE])
    return fs


# ---------- 나사송곳 ----------

def auger(f: Fx, x: float, y: float, ln: float, r: float, phase: float, deg: float = 0) -> None:
    """(x, y)가 끝인 나사송곳. 나선 홈이 phase만큼 돌아간다"""
    k = Fx(f.w, f.h)
    u, v = turn(f, x, y, deg)
    s = -u
    pitch = 7.5
    taper = r * np.clip(s / (ln * 0.8), 0, 1) ** 0.75
    wave = ((s - v * 0.5) / pitch + phase) % 1
    half = taper * (0.74 + 0.3 * np.where(wave < 0.62, wave / 0.62, (1 - wave) / 0.38))
    on = (s >= 0) & (s < ln) & (np.abs(v) < half + 0.5)
    side = v / np.maximum(half, 0.6)
    k.fill(on, P["steel"][2])
    k.fill(on & (side < 0.25), P["steel"][3])
    k.fill(on & (side < -0.25), P["steel"][4])
    k.fill(on & (side > 0.68), P["steel"][1])
    k.fill(on & (wave < 0.26), P["steel"][0])
    k.fill(on & (wave > 0.86) & (side < 0.4), WHITE)
    # 물린 쇠테와 나무 자루
    ring = (s >= ln) & (s < ln + 5) & (np.abs(v) < r + 1.3)
    k.fill(ring, P["brass"][1])
    k.fill(ring & (v < r * 0.35), P["brass"][2])
    k.fill(ring & (v < -r * 0.3), P["brass"][3])
    k.fill(ring & (s >= ln + 4), P["brass"][0])
    haft = (s >= ln + 5) & (s < ln + 13) & (np.abs(v) < r * (0.6 + 0.3 * (s > ln + 10)))
    k.fill(haft, P["lacquer"][2])
    k.fill(haft & (v < -r * 0.1), P["lacquer"][3])
    k.fill(haft & (v < -r * 0.38), P["lacquer"][4])
    lay(f, k)


def shaving(f: Fx, x: float, y: float, r: float, deg: float, turns: float) -> None:
    """돌돌 말린 대팻밥"""
    k = Fx(f.w, f.h)
    path = [polar(x, y, r * (1.15 - 0.62 * t), deg + 360 * turns * t) for t in np.linspace(0, 1, 70)]
    on, u, s, _ = strip(k, path, ws(70, lambda t: 1.25 - 0.45 * t))
    k.fill(on, P["paper"][3])
    k.fill(on & (u > 0.1), P["dirt"][4])
    k.fill(on & (s < r * 1.3) & (u > 0.1), P["dirt"][3])
    lay(f, k)


def drill() -> list[Fx]:
    n = 10
    fs = frames(56, 48, n)
    cy, hit = 25, 38
    tips = (34, 36, 38, 40, 42, 44, 45, 37)
    # 튀는 부스러기: (나오는 프레임, 튀는 각도, 크기, 대팻밥인지). 잇달아 나오는 것끼리 다른 쪽으로 튄다
    bits = [(2, -128, 3.8, True), (2, 62, 3.4, True), (3, -72, 3.2, False), (4, -150, 3.4, True), (4, 118, 3.4, False), (5, -98, 3.8, True), (5, 48, 3.2, False),
            (6, -58, 3.6, True), (6, 140, 3.4, True), (7, -135, 3.4, False), (7, 74, 3.6, True)]
    for k, f in enumerate(fs):
        if 2 <= k <= 8:  # 뚫린 자리의 터진 금
            r = (0, 0, 5, 7, 8, 9, 9, 8, 5)[k]
            fan(f, hit, cy, [(a, r * (1.9 if i % 2 else 1.5)) for i, a in enumerate((-100, -45, -8, 34, 98))], 3.0, [P["dirt"][0], P["dirt"][1], P["dirt"][3]], r * 0.9)
            f.fill(np.hypot((f.X - hit) / 0.75, f.Y - cy) < r * 0.74, INK)
        for i, (born, a, s, rolled) in enumerate(bits):
            t = k - born
            if t < 0 or t > 4:
                continue
            x, y = polar(hit - 2, cy, 11 + 5.5 * t, a)
            y += 1.3 * t * t
            if not (6 < x < 50 and 6 < y < 42):
                continue
            s = s * (0.8 if k == 9 else 1)
            if rolled:
                shaving(f, x, y, s, i * 71 + k * 48, (0.62, 0.85, 0.55)[i % 3])
            else:
                spine(f, x - 2, y, s * 1.9, i * 53 + k * 61, 1.1, 0, [P["dirt"][1], P["dirt"][3], P["dirt"][4], P["paper"][3]])
        if k < 8:
            auger(f, tips[k], cy + (0, 0, 0, 1, -1, 1, 0, 0)[k], 19, 6.2, k * 0.36)
        if k < 2:  # 찔러 들어오는 바람
            for dy, w, x1 in ((-11, 1.7, 30), (11, 1.7, 27)):
                seg = dense([(3 + k * 4, cy + dy), (x1 + k * 4, cy + dy)])
                f.put(tube(f, seg, ws(len(seg), spindle(w, 0.75))), WIND[1:], [0, 0.3, 0.55, 0.8])
        if 2 <= k <= 6:  # 쇠가 나무를 무는 불꽃
            long = (0, 0, 15, 8, 10, 8, 9)[k]
            fan(f, tips[k] - 1, cy, [(a + k * 17 % 30, long * (1 if i % 2 else 0.66)) for i, a in enumerate((-75, -45, -15, 15, 45, 70))], 2.4, FIRE[3:], 2.4, 0.3)
    return fs


# ---------- 발굽 ----------

def hoof(f: Fx, x: float, y: float, ln: float, deg: float) -> None:
    """비스듬히 앞에서 본 짐승 발. (x, y)는 굽 바닥의 가운데, 다리 끝은 풀려 속도의 결만 남는다"""
    put = lambda pts: spin([(x + a, y - b) for a, b in pts], (x, y), deg)  # noqa: E731
    k = Fx(f.w, f.h)
    # 다리: 굽 위의 가는 발목이 뒤로 꺾이고, 마디를 지나 곧게 오른다
    leg = shape(f, put([(-4, 7), (3.5, 8), (1.2, 13), (0.6, 17), (1.6, ln), (0.2, ln - 5), (-1.2, ln + 1), (-2.8, ln - 6), (-4.2, ln - 1), (-5.4, ln - 8), (-6.0, 19), (-7.2, 15), (-6.2, 11)]))
    k.fill(leg, P["dirt"][3])
    k.fill(leg & ~np.roll(leg, (1, 1), (0, 1)), P["dirt"][5])
    k.fill(leg & np.roll(leg, 1, 1) & ~np.roll(leg, -2, 1), P["dirt"][2])
    k.fill(shape(f, put([(-4.6, 7), (3.8, 7.6), (3, 10.4), (-5.4, 10)])), P["paper"][3])
    k.fill(shape(f, put([(-6.4, 15), (-9, 12.4), (-6, 12)])), P["hair"][1])  # 며느리발톱
    lay(f, k)
    # 갈라진 두 굽. 뒤쪽 것이 앞으로 비어져 나온다
    for dx, dy, base in ((4.4, 0.8, 0), (0, 0, 1)):
        k = Fx(f.w, f.h)
        toe = [(-6 + dx, dy), (6.4 + dx, dy), (6.8 + dx, 1.4 + dy), (3.4 + dx * 0.4, 8 + dy * 0.4), (-4.6 + dx * 0.6, 7.4)]
        on = shape(f, put(toe))
        k.fill(on, P["hair"][base])
        k.fill(on & ~np.roll(on, (1, 1), (0, 1)), P["hair"][base + 2])
        if base:
            k.fill(shape(f, put([(-2.6, 2), (0.2, 2), (0.4, 6.4), (-2.6, 6.4)])), P["hair"][2])
            k.fill(shape(f, put([(-2.6, 2.6), (-1.2, 2.6), (-1.2, 6), (-2.4, 6)])), P["hair"][3])
        lay(f, k)


def hoofprint(f: Fx, x: float, y: float, s: float, fade: bool) -> None:
    """눌린 자국. 쪽이 둘로 갈라져 있다"""
    for c, grow, drop in ((P["dirt"][4 if not fade else 3], 1.0, 1.2), (P["dirt"][0 if not fade else 1], 0.0, 0)):
        for q in (-1, 1):
            u, v = turn(f, x, y + q * s * 0.25 + drop, q * 7)
            t = np.clip((u + s) / (2 * s), 0, 1)
            f.fill((np.abs(u) < s) & (np.abs(v) < s * 0.24 * np.sin(pi * t**0.75) ** 0.6 + grow * 0.3), c)


def hooves() -> list[Fx]:
    n = 11
    fs = frames(64, 56, n)
    stomps = [(19, 45, 1, -14), (42, 48, 4, -11)]
    g = np.random.default_rng(781)
    for x, y, at, deg in stomps:
        clods = [(side * g.uniform(1.2, 5.2), -g.uniform(4, 11.5), g.uniform(1.5, 3.3)) for side in (-1, 1, -1, 1, 1, -1, 1)]
        for k, f in enumerate(fs):
            t = k - at
            if t < -1:
                continue
            if t == -1:
                for dx in (-10, 8):  # 내리꽂는 바람
                    seg = [q for q in spin(dense([(x + dx, y - 40), (x + dx, y - 14)]), (x, y - 12), deg) if q[1] > 3 and q[0] > 3]
                    f.put(tube(f, seg, ws(len(seg), spindle(1.8, 0.7))), WIND[1:], [0, 0.3, 0.55, 0.8])
                hoof(f, x - 1, y - 13, 26 if at == 1 else 28, deg)
                continue
            if t >= 1 and k < 10:
                hoofprint(f, x + 1, y + 2, 7.5, k > 7)
            if t <= 5:  # 옆으로 밀려나는 흙먼지
                out = (6, 11, 13, 14.5, 15.5, 16)[t]
                size = (4, 6, 5.2, 4.2, 3, 1.8)[t]
                ps = []
                for side in (-1, 1):
                    ps += [(x + 1 + side * out, y + 1 - size * 0.3, size), (x + 1 + side * out * 0.62, y + 3 - size * 0.2, size * 0.7)]
                ps = [(min(max(a, r + 3), 60 - r), min(b, 52 - r), r) for a, b, r in ps]
                puff(f, ps, MUD, 783 + at * 7, 1.5)
            if t == 0:
                fan(f, x + 1, y, [(-174, 17), (-154, 21), (-132, 20), (-48, 20), (-26, 21), (-6, 18)], 3.8, FIRE[3:], 5)
            if t <= 2:
                hoof(f, x - (0, 0, 2)[t], y - (0, 1, 14)[t], (33, 33, 24)[t], deg)
            for i, (vx, vy, r) in enumerate(clods):
                if t < 1:
                    break
                q = t - 0.1
                px, py = x + vx * 1.5 * q + (7 if vx > 0 else -6), y - 2 + vy * q + 1.6 * q * q
                if py > 51 or not 4 < px < 60:
                    continue
                py = max(py, 5)
                c = Fx(64, 56)
                e = np.hypot((c.X - px) + (noise(c, 790 + i, 2.5) - 0.5) * 2, (c.Y - py) * 1.15)
                c.fill(e < r, P["dirt"][1])
                c.fill((e < r) & (c.X - px + c.Y - py < 0.4), P["dirt"][3])
                c.fill((e < r) & (c.X - px + c.Y - py < -1.6), P["dirt"][4])
                lay(f, c)
    f = fs[10]  # 가라앉는 먼지
    puff(f, [(11, 47, 1.9), (31, 50, 2.2), (54, 49, 2.0), (37, 47, 1.4)], MUD, 797, 1.5)
    dust = [P["dirt"][1], P["dirt"][3], P["dirt"][4]]
    for x, y, s in ((18, 43, 2), (26, 47, 1), (45, 43, 2), (58, 42, 1), (6, 43, 1), (48, 50, 1)):
        f.spark(x, y, s, dust)
    return fs


# ---------- 꽃 ----------

ROUND = lambda t: np.sin(pi * np.clip(t, 0, 1) ** 1.25) ** 0.62  # noqa: E731
BLADE = lambda t: np.sin(pi * np.clip(t, 0, 1) ** 0.9) ** 0.8  # noqa: E731


def halo(f: Fx, x: float, y: float, r: float, lobes: int, rot: float, ramp: Sequence[str]) -> None:
    """꽃 둘레에 번지는 물결 모양 빛무리. 바깥에서 안으로 밝아진다"""
    a = np.degrees(np.arctan2(f.Y - y, f.X - x)) + rot
    d = np.hypot(f.X - x, f.Y - y) - 1.1 * np.abs(np.cos(np.radians(a * lobes / 2)))
    for i, c in enumerate(ramp):
        f.fill(d < r - i * 1.5, c)


def camellia(f: Fx, x: float, y: float, r: float, go: float, rot: float = 0) -> None:
    """붉은 동백. 넓고 둥근 꽃잎 두 겹과 노란 술"""
    k = Fx(f.w, f.h)
    for i in (0, 2, 4, 1, 3):
        leaflet(k, x, y, r, r * 0.46, rot - 90 + i * 72, ROUND, RED_PETAL)
    lay(f, k)
    k = Fx(f.w, f.h)
    for i in (0, 2, 4, 1, 3):
        leaflet(k, x, y, r * (0.8 - 0.16 * go), r * (0.38 - 0.08 * go), rot - 54 + i * 72, ROUND, RED_PETAL)
    lay(f, k, P["red"][0])
    if go > 0.4:
        c = Fx(f.w, f.h)
        q = r * 0.2 * go
        d = np.hypot(c.X - x, c.Y - y)
        c.fill(d < q + 0.6, P["brass"][1])
        c.fill((d < q + 0.6) & (c.X - x + c.Y - y < 1), P["brass"][3])
        for i in range(10):  # 둘러선 술
            c.px(*polar(x, y, q + 1.4, i * 36 + rot), P["fire"][4] if i % 2 else P["brass"][2])
        c.px(x, y, P["brass"][1])
        c.px(x + 1, y + 1, P["brass"][1])
        lay(f, c, P["red"][0])


def peony(f: Fx, x: float, y: float, r: float, go: float, rot: float = 0) -> None:
    """흰 작약. 둥근 꽃잎이 세 겹으로 겹친 소담한 꽃"""
    for cnt, ln, w, off, edge in ((8, 1.0, 0.38, 0, INK), (7, 0.76, 0.34, 22, P["ivory"][0]), (5, 0.54, 0.3, 40, P["ivory"][0])):
        k = Fx(f.w, f.h)
        for i in range(cnt):
            leaflet(k, x, y, r * ln, r * w, rot + off - 90 + i * 360 / cnt, ROUND, [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE])
        lay(f, k, edge)
    c = Fx(f.w, f.h)
    for i in range(4):
        leaflet(c, x, y, r * (0.36 - 0.06 * go), r * 0.2, rot + 45 + i * 90, ROUND, [P["rose"][1], P["rose"][2], P["skin"][3], P["ivory"][3]])
    c.fill(np.hypot(c.X - x, c.Y - y) < r * 0.1, P["brass"][2])
    lay(f, c, P["ivory"][0])


def daylily(f: Fx, x: float, y: float, r: float, go: float, rot: float = 0) -> None:
    """노란 원추리. 길쭉하게 젖혀진 꽃잎 여섯과 긴 술"""
    k = Fx(f.w, f.h)
    for i in (0, 2, 4, 1, 3, 5):
        leaflet(k, x, y, r * (1.0 if i % 2 else 0.94), r * (0.2 if i % 2 else 0.25), rot - 90 + i * 60, BLADE, GOLD_PETAL, r * 0.16 * go, True)
    lay(f, k)
    k = Fx(f.w, f.h)
    k.fill(np.hypot(k.X - x, k.Y - y) < r * 0.16, P["leaf"][4])
    for i in range(5):
        a = rot - 60 + i * 72
        path = bez((x, y), polar(x, y, r * 0.3, a), polar(x, y, r * 0.46, a + 14), 20)
        for q in path:
            k.px(*q, P["fire"][4])
        k.px(*path[-1], P["lacquer"][1])
        k.px(path[-1][0] + 1, path[-1][1], P["lacquer"][1])
    f.a[k.a[..., 3] > 0] = k.a[k.a[..., 3] > 0]


def bud(f: Fx, x: float, y: float, h: float, w: float, ramp: Sequence[str], pointed: float) -> None:
    """옆에서 본 봉오리. (x, y)는 꽃받침 바닥"""
    k = Fx(f.w, f.h)
    prof = lambda t: np.sin(pi * np.clip(t, 0, 1) ** pointed) ** 0.75  # noqa: E731
    for d, q in ((-24, 0.9), (24, 0.9), (0, 1.0)):
        leaflet(k, x, y - 1, h * q, w * (0.8 if d else 0.72), -90 + d, prof, ramp)
    for d in (-52, 0, 52):
        leaflet(k, x, y, h * 0.42, w * 0.34, -90 + d, BLADE, [P["leaf"][0], P["leaf"][2], P["leaf"][3], P["leaf"][4]])
    lay(f, k)


def falling(f: Fx, x: float, y: float, r: float, k: int, cnt: int, ramp: Sequence[str], s: float, seed_: int, wd: float = 0.38) -> None:
    """진 꽃잎이 둘레로 흩어져 내린다. k는 흩어진 뒤의 시각"""
    g = np.random.default_rng(seed_)
    for i in range(cnt):
        a, d, sp = i * 360 / cnt + g.uniform(-12, 12), g.uniform(-40, 40), g.uniform(20, 50)
        q = r * (0.62 + 0.24 * k)
        px, py = polar(x, y, q, a)
        s2 = s * (1 if k < 3 else 0.8)
        m = s2 / 2 + 2
        petal(f, min(max(px, m), f.w - 1 - m), min(max(py + k * k * 0.9, m), f.h - 1 - m), s2, a + d + k * sp, 0.6 + 0.4 * abs(cos(k + i)), ramp, wd)


def redbloom() -> list[Fx]:
    n = 10
    fs = frames(56, 56, n)
    c = 28
    glare = [P["red"][0], P["red"][2], P["fire"][2], P["fire"][3], P["fire"][4]]
    bud(fs[0], c, 41, 23, 9, RED_PETAL, 0.72)
    # (꽃 반지름, 벌어짐, 빛무리, 빛살 길이)
    keys = [None, (11, 0.1, 0, 18), (13.5, 0.5, 15, 23), (16, 1, 19, 27.5), (15.5, 1, 17.5, 25.5), (16, 1, 19, 27.5), (15.5, 1, 17.5, 25.5), (13, 1, 0, 27), (0, 0, 0, 27)]
    for k in range(1, 9):
        r, go, glow, ray = keys[k]
        if k < 7:
            # 굵으면 가시로 보인다. 길고 가는 빛살이 번갈아 뻗는다
            fan(fs[k], c, c, [((i * 22.5 + k * 11.25) % 360, ray if i % 2 else ray * 0.84) for i in range(16)], 2.9, glare[1:], 0, 0.45)
        else:  # 빛살이 떨어져 나간다
            fan(fs[k], c, c, [(i * 30 + k * 8, 26.5 if i % 2 else 24) for i in range(12)], 2.4, glare if k == 7 else glare[:4], 0, 0.72 if k == 7 else 0.84)
        if glow:
            halo(fs[k], c, c, glow, 10, k * 8, glare[1:])
        if r:
            camellia(fs[k], c, c, r, go, k * 2)
    for k in (7, 8, 9):
        falling(fs[k], c, c, 17, k - 6, 7 if k < 9 else 5, RED_PETAL, 10, 791)
    return fs


def drop(f: Fx, x: float, y: float, r: float) -> None:
    """위로 오르는 이슬방울. 꼬리가 아래로 처진다"""
    pts = dense([(x, y), (x, y + r * 1.9)])
    f.put(tube(f, pts, ws(len(pts), lambda t: r * (1 - t) ** 0.8 + 0.3)), DEW, [0, 0.2, 0.42, 0.62, 0.8])
    if r >= 2:
        f.px(x - r * 0.35, y - r * 0.35, WHITE)


def whitebloom() -> list[Fx]:
    n = 11
    fs = frames(56, 56, n)
    cx, cy = 28, 36
    bud(fs[0], cx, 50, 20, 10, [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE], 0.95)
    keys = [None, (11.5, 0.1), (13.5, 0.5), (16, 1), (15.5, 1), (16, 1), (15.5, 1), (16, 1), (12.5, 1)]
    g = np.random.default_rng(801)
    # 방울: (x, 오르기 시작하는 프레임, 크기, 빠르기)
    drops = [(7 + 42 * px, 0.6 + i * 0.5, 2.0 + 1.5 * float(g.random()), 5.4 + 2.2 * float(g.random())) for i, (px, _) in enumerate(scatter(803, 15))]
    for k, f in enumerate(fs):
        if 1 <= k <= 7:
            halo(f, cx, cy, (0, 13, 15.5, 18.5, 17.2, 18.5, 17.2, 18)[k], 8, k * 9, DEW[:4])
        for x, born, r, sp in drops:
            t = k - born
            y = 31 - sp * t if k else 50
            if t < 0 or y < 7:
                continue
            q = min(1, (y - 4) / 12)  # 높이 오를수록 잦아든다
            drop(f, x + 1.6 * sin(t * 1.1 + x), y, r * (0.6 + 0.4 * q) * (1 if k < 9 else 0.85 if k == 9 else 0.7))
        if 0 < k < 9:
            peony(f, cx, cy, *keys[k], k * 2)
        if 3 <= k <= 8:  # 꽃잎에 맺힌 반짝임
            for i in range(2):
                f.spark(*polar(cx, cy, 12, k * 97 + i * 170, 0.9), 3, [P["foxfire"][1], P["foxfire"][2], WHITE])
    for k in (9, 10):
        falling(fs[k], cx, cy - 1, 15, k - 8, 6 if k == 9 else 4, WHITE_PETAL, 10, 805)
    return fs


def goldbloom() -> list[Fx]:
    n = 11
    fs = frames(72, 56, n)
    cx, cy = 36, 28
    bud(fs[0], cx, 45, 29, 7, GOLD_PETAL, 0.85)
    keys = [None, (11, 0.1), (14, 0.5), (17.5, 1), (17, 1), (17.5, 1), (17, 1), (16.5, 1), (12, 1)]
    g = np.random.default_rng(811)
    # 떨어지는 가루: (x, 처음 y, 크기)
    grains = [(cx + side * g.uniform(12, 31), g.uniform(6, 30), 2 + i % 2) for i, side in enumerate([1, -1] * 9)]
    lanes = [(1, -13, 0), (-1, -13, 0.8), (1, 12, 2.6), (-1, 12, 3.4)]
    for k, f in enumerate(fs):
        # 양옆으로 굽이쳐 퍼지는 가루 띠
        hi, lo = min(1.0, (k - 0.6) / 3.4), max(0.0, (k - 6) * 0.24)
        if hi > lo + 0.1 and k < 9:
            v = np.full(f.X.shape, -9.0)
            for side, dy, ph in lanes:  # 끝이 느릿하게 말려 졸음처럼 감긴다
                curly = 1 if dy < 0 else -1
                road = [(cx + side * (8 + 16 * q), cy + dy * (0.4 + 0.75 * q) + 2.2 * sin(q * 5 + ph - k * 0.6) * min(1, q * 1.6)) for q in np.linspace(0, 1, 60)]
                ex, ey = road[-1]
                road += [(ex + side * (8 * t + 4.6 * sin(5.6 * t)) * (1 - 0.35 * t), ey + curly * 5.4 * (1 - cos(5.6 * t)) * 0.8 * (1 - 0.3 * t)) for t in np.linspace(0.02, 1, 90)]
                seg = road[int(lo * 150) : int(hi * 150)]
                if len(seg) > 8:
                    v = np.maximum(v, tube(f, seg, ws(len(seg), lambda q: 3.9 * (0.35 + 0.65 * sin(pi * min(1, 0.12 + q * 0.88)) ** 0.8))))
            v = v - 0.7 * np.maximum(0, holes(f, 812 + k, 2.2) - 0.5)  # 가장자리가 알갱이로 부서진 가루
            f.put(v, POLLEN[1:], [0, 0.18, 0.42, 0.66])
            f.clean(5)
        for i, (x, y, s) in enumerate(grains):
            t = k - 4 - i % 3
            if t < 0 or (k == 10 and i % 3 == 0):
                continue
            f.spark(x + 1.5 * sin(t + i), min(y + 3.4 * t, 51), s if k < 10 else 2, POLLEN[1:])
        if 0 < k < 9:
            daylily(f, cx, cy, *keys[k], -8 + k * 3)
    for k in (9, 10):
        falling(fs[k], cx, cy, 17, k - 8, 6 if k == 9 else 4, GOLD_PETAL, 14, 815, 0.24)
    return fs


# ---------- 내보내기 ----------

# ---------- 잔뿌리 ----------

ROOT = [P["dirt"][1], P["dirt"][3], P["dirt"][4], P["dirt"][5]]


def root(f: Fx, pts: Sequence[Pt], wid: Sequence[float]) -> None:
    """뿌리 한 가닥. 산삼처럼 마디마다 가는 금이 간다"""
    k = Fx(f.w, f.h)
    on, u, s, lit = strip(k, pts, wid)
    shade(k, on, lit, ROOT, [-0.05, 0.42, 0.8])
    k.fill(on & (s % 8 < 1.1) & (np.abs(u) < 0.7) & (lit > 0.1), ROOT[1])
    lay(f, k)


def roots() -> list[Fx]:
    n = 11
    fs = frames(64, 72, n)
    # 감는 뿌리: (처음 각도, 감는 수, 끝 높이, 굵기, 늦음)
    arms = [(pi * 1.04, 1.6, 17, 4.6, 0.0), (pi * 0.06, 1.35, 31, 4.2, 0.1), (pi * 0.62, 0.95, 46, 3.4, 0.22)]
    # (뻗은 비율, 감는 폭)
    keys = [(0.2, 23), (0.46, 23), (0.78, 22), (1.08, 20.5), (1.24, 15), (1.24, 13), (1.24, 14.5), (1.24, 13), (0.84, 18), (0.46, 22), (0.2, 23)]
    for k, (go, rx) in enumerate(keys):
        f = fs[k]
        if k in (5, 7):  # 조이는 순간
            fan(f, 32, 40, [(a, 29) for a in (-158, -130, -50, -22, 22, 158)], 2.6, FIRE[3:], 0, 0.72)
        parts = []
        for a0, tn, y1, w, late in arms:
            hi = min(1.0, go - late)
            if hi <= 0.05:
                continue
            for front, pts, ts in helix(32, 66, y1, rx, 4.6, tn, a0, 0, hi):
                parts.append((front, pts, [w * (1 - 0.6 * t) * min(1.0, 0.3 + (hi - t) * 4) * (1 if front else 0.85) for t in ts]))
        for front, pts, wid in sorted(parts, key=lambda q: q[0]):
            for i in range(14, len(pts) - 8, 34):  # 곁가지로 돋은 실뿌리
                x, y = pts[i]
                side = 1 if x > 32 else -1
                spine(f, x, y, min(9.0, (62 - x if side > 0 else x - 2)), -90 + side * (52 if i % 68 == 14 else 100), 1.0, side * 1.5, ROOT)
            root(f, pts, wid)
        h = (4.4, 4, 3.2, 2.4, 2, 2, 2, 2, 3, 3.6, 3)[k]
        puff(f, [(x, 69.5 - h * 0.5, h * q) for x, q in ((9, 1), (15, 0.7), (49, 0.7), (55, 1), (30, 0.8), (37, 0.6))], MUD, 760, 1)
        f.cut(f.Y > 71)
    return fs


# ---------- 비명 ----------

def scream() -> list[Fx]:
    n = 10
    fs = frames(96, 80, n)
    tri = lambda q: 1 - 4 * abs(q % 1 - 0.5)  # noqa: E731
    for k, f in enumerate(fs):
        for i in range(4):  # 잇달아 뻗는 톱니 소리. 멀어질수록 크게 벌어지고 가늘어진다
            r = 12 + (k - i * 1.7) * 13.5
            if not 11 < r < 83:
                continue
            half, teeth = min(0.72, 32 / r), 3 + int(r / 17)
            m = int(r * half * 9)
            path, wid = [], []
            for t in np.linspace(-1, 1, m):
                rr = r + (3.2 + r / 26) * tri(t * teeth / 2 + 0.25 + (k + i) % 2 * 0.5)
                path.append((2 + rr * cos(t * half), 40 + rr * sin(t * half)))
                wid.append((3.7 - r / 46) * (1 - 0.72 * abs(t) ** 2.2))
            f.put(tube(f, path, wid), [P["brass"][1], P["brass"][3], P["fire"][4], WHITE] if i % 2 == 0 else [P["water"][2], P["water"][4], P["steel"][4], WHITE], [0, 0.2, 0.42, 0.64])
        if k < 2:  # 목청이 터지는 자리
            fan(f, 5, 40, [(a, 19 - 5 * k) for a in (-52, -18, 18, 52)], 3.4, FIRE[3:], 3)
        if k >= 7:
            f.cut(holes(f, 770, 6) < (0.2, 0.4, 0.58)[k - 7])
            f.clean(5)
    for x, y, born in ((44, 14, 2), (62, 64, 3), (78, 20, 4), (52, 66, 5), (86, 52, 6)):  # 귀청을 찌르는 반짝임
        for t, s in enumerate((2, 4, 3, 1)):
            if born + t < n:
                fs[born + t].spark(x + t, y, s, [P["brass"][3], P["fire"][4], WHITE])
    return fs


EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("web", web, 12, (72, 72)), ("petals", petals, 14, (72, 72)), ("scent", scent, 11, (64, 64)), ("spines", spines, 14, (64, 56)),
    ("seeds", seeds, 12, (72, 56)), ("feathers", feathers, 13, (64, 72)), ("lacquer", lacquer, 12, (64, 56)), ("howl", howl, 11, (80, 72)),
    ("drill", drill, 15, (56, 48)), ("hooves", hooves, 14, (64, 56)), ("redbloom", redbloom, 11, (56, 56)), ("whitebloom", whitebloom, 11, (56, 56)),
    ("goldbloom", goldbloom, 11, (72, 56)), ("roots", roots, 12, (64, 72)),
    ("scream", scream, 14, (96, 80)),
]


def build(only: Sequence[str] = ()) -> tuple[Image.Image, dict[str, dict[str, int]]]:
    strips, meta, y = [], {}, 0
    for name, fn, fps, (w, h) in EFFECTS:
        if only and name not in only:
            continue
        fs = fn()
        assert 8 <= len(fs) <= 12, f"프레임 수가 다름: {name} {len(fs)}"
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
    save(im, "fx7.png", meta)
    print(f"fx7.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
